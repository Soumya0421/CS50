"""SQLite persistence & multiplayer synchronization layer for Territory Wars: Conquest.

Uses SQLite in WAL (Write-Ahead Logging) mode so multiple local or shared-file Pygame
clients can create matches, join via 6-character codes, synchronize turns and chat in
real time, and persist user settings and match history.
"""

from __future__ import annotations

import json
import random
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "tone": "Parchment",
    "grain": 50,
    "still": False,
    "vol": 60,
    "tl": 75,
    "pace": 750,
}


def generate_match_code() -> str:
    """Generate a 6-character unambiguous match code."""
    return "".join(random.choice(CODE_ALPHABET) for _ in range(6))


def format_code(code: str) -> str:
    """Format ABC123 as ABC-123."""
    clean = code.replace("-", "").upper()[:6]
    return f"{clean[:3]}-{clean[3:]}" if len(clean) > 3 else clean


class GameDatabase:
    """SQLite database wrapper managing matches, players, chat, settings, and history."""

    def __init__(self, db_path: str = "territory_wars.db") -> None:
        self.db_path = str(Path(db_path).expanduser())
        self.conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._configure()
        self._init_schema()

    def _configure(self) -> None:
        cur = self.conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.execute("PRAGMA synchronous=NORMAL;")
        cur.execute("PRAGMA busy_timeout=5000;")
        cur.execute("PRAGMA foreign_keys=ON;")
        self.conn.commit()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS matches (
                code TEXT PRIMARY KEY,
                size INTEGER NOT NULL,
                host_id TEXT NOT NULL,
                style TEXT NOT NULL DEFAULT 'Mixed',
                iq INTEGER NOT NULL DEFAULT 2,
                map_type TEXT NOT NULL DEFAULT 'Random',
                started INTEGER NOT NULL DEFAULT 0,
                version INTEGER NOT NULL DEFAULT 0,
                state_json TEXT,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS match_players (
                match_code TEXT NOT NULL,
                seat_index INTEGER NOT NULL,
                player_id TEXT NOT NULL,
                name TEXT NOT NULL,
                joined_at REAL NOT NULL,
                PRIMARY KEY (match_code, player_id),
                FOREIGN KEY (match_code) REFERENCES matches(code) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                match_code TEXT NOT NULL,
                sender_id TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                recipient_id TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at REAL NOT NULL,
                FOREIGN KEY (match_code) REFERENCES matches(code) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chat_match_time
                ON chat_messages(match_code, created_at);

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS match_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_code TEXT NOT NULL,
                map_kind TEXT NOT NULL,
                winner_name TEXT NOT NULL,
                rounds INTEGER NOT NULL,
                finished_at REAL NOT NULL
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    # ----- Settings -----

    def load_settings(self) -> Dict[str, Any]:
        settings = dict(DEFAULT_SETTINGS)
        rows = self.conn.execute("SELECT key, value FROM settings").fetchall()
        for row in rows:
            try:
                settings[row["key"]] = json.loads(row["value"])
            except json.JSONDecodeError:
                pass
        return settings

    def save_settings(self, settings: Dict[str, Any]) -> None:
        with self.conn:
            for k, v in settings.items():
                self.conn.execute(
                    "INSERT INTO settings(key, value) VALUES(?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                    (k, json.dumps(v)),
                )

    # ----- Matches & Lobby -----

    def create_match(
        self,
        size: int,
        host_id: str,
        host_name: str,
        style: str = "Mixed",
        iq: int = 2,
        map_type: str = "Random",
    ) -> str:
        now = time.time()
        for _ in range(20):
            code = generate_match_code()
            exists = self.conn.execute(
                "SELECT 1 FROM matches WHERE code = ?", (code,)
            ).fetchone()
            if not exists:
                with self.conn:
                    self.conn.execute(
                        """
                        INSERT INTO matches(
                            code, size, host_id, style, iq, map_type,
                            started, version, state_json, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, NULL, ?, ?)
                        """,
                        (code, size, host_id, style, iq, map_type, now, now),
                    )
                    self.conn.execute(
                        """
                        INSERT INTO match_players(match_code, seat_index, player_id, name, joined_at)
                        VALUES (?, 0, ?, ?, ?)
                        """,
                        (code, host_id, host_name, now),
                    )
                return code
        raise RuntimeError("Could not allocate a unique match code.")

    def join_match(self, code: str, player_id: str, player_name: str) -> Tuple[bool, str]:
        clean = code.replace("-", "").upper().strip()
        if len(clean) < 6:
            return False, "Codes have six characters."

        try:
            with self.conn:
                row = self.conn.execute(
                    "SELECT code, size, started FROM matches WHERE code = ?", (clean,)
                ).fetchone()
                if not row:
                    return False, "No campaign bears that code."

                existing = self.conn.execute(
                    "SELECT 1 FROM match_players WHERE match_code = ? AND player_id = ?",
                    (clean, player_id),
                ).fetchone()
                if existing:
                    return True, ""

                if row["started"]:
                    return False, "That war has already begun."

                players = self.conn.execute(
                    "SELECT seat_index FROM match_players WHERE match_code = ? ORDER BY seat_index",
                    (clean,),
                ).fetchall()
                if len(players) >= row["size"]:
                    return False, "That table is full."

                used_seats = {p["seat_index"] for p in players}
                next_seat = next(i for i in range(row["size"]) if i not in used_seats)
                now = time.time()
                self.conn.execute(
                    """
                    INSERT INTO match_players(match_code, seat_index, player_id, name, joined_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (clean, next_seat, player_id, player_name, now),
                )
                self.conn.execute(
                    "UPDATE matches SET updated_at = ? WHERE code = ?", (now, clean)
                )
            return True, ""
        except sqlite3.Error:
            return False, "The couriers lost the way. Try again."

    def leave_match(self, code: str, player_id: str) -> None:
        if not code:
            return
        try:
            with self.conn:
                row = self.conn.execute(
                    "SELECT host_id, started FROM matches WHERE code = ?", (code,)
                ).fetchone()
                if row and not row["started"] and row["host_id"] != player_id:
                    self.conn.execute(
                        "DELETE FROM match_players WHERE match_code = ? AND player_id = ?",
                        (code, player_id),
                    )
                    self.conn.execute(
                        "UPDATE matches SET updated_at = ? WHERE code = ?",
                        (time.time(), code),
                    )
        except sqlite3.Error:
            pass

    def get_match(self, code: str) -> Optional[Dict[str, Any]]:
        if not code:
            return None
        row = self.conn.execute(
            """
            SELECT code, size, host_id, style, iq, map_type, started, version, state_json
            FROM matches WHERE code = ?
            """,
            (code,),
        ).fetchone()
        if not row:
            return None

        player_rows = self.conn.execute(
            """
            SELECT player_id, name, seat_index
            FROM match_players
            WHERE match_code = ?
            ORDER BY seat_index ASC
            """,
            (code,),
        ).fetchall()

        return {
            "code": row["code"],
            "size": row["size"],
            "host": row["host_id"],
            "style": row["style"],
            "iq": row["iq"],
            "map": row["map_type"],
            "started": bool(row["started"]),
            "version": row["version"],
            "g": row["state_json"],
            "players": [{"id": p["player_id"], "name": p["name"]} for p in player_rows],
        }

    def start_match(self, code: str, game_state: Dict[str, Any]) -> None:
        now = time.time()
        payload = json.dumps(game_state)
        with self.conn:
            self.conn.execute(
                """
                UPDATE matches
                SET started = 1, version = ?, state_json = ?, updated_at = ?
                WHERE code = ?
                """,
                (game_state["v"], payload, now, code),
            )

    def save_game_state(self, code: str, game_state: Dict[str, Any]) -> None:
        game_state["v"] = int(game_state.get("v", 1)) + 1
        now = time.time()
        payload = json.dumps(game_state)
        with self.conn:
            self.conn.execute(
                """
                UPDATE matches
                SET version = ?, state_json = ?, updated_at = ?
                WHERE code = ?
                """,
                (game_state["v"], payload, now, code),
            )
            if game_state.get("over") is not None:
                winner = game_state["ps"][game_state["over"]]["name"]
                rounds = min(int(game_state["round"]), 25)
                already = self.conn.execute(
                    "SELECT 1 FROM match_history WHERE match_code = ? AND finished_at > ?",
                    (code, now - 5.0),
                ).fetchone()
                if not already:
                    self.conn.execute(
                        """
                        INSERT INTO match_history(match_code, map_kind, winner_name, rounds, finished_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (code, game_state.get("map", "Unknown"), winner, rounds, now),
                    )

    # ----- Chat -----

    def post_chat(
        self,
        code: str,
        sender_id: str,
        sender_name: str,
        recipient_id: str,
        message: str,
    ) -> None:
        if not code or not message.strip():
            return
        msg_id = uuid.uuid4().hex[:12]
        now = time.time()
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO chat_messages(
                    id, match_code, sender_id, sender_name, recipient_id, message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (msg_id, code, sender_id, sender_name, recipient_id, message[:200], now),
            )

    def get_chat(self, code: str, viewer_id: str, limit: int = 80) -> List[Dict[str, Any]]:
        if not code:
            return []
        rows = self.conn.execute(
            """
            SELECT id, sender_id, sender_name, recipient_id, message, created_at
            FROM (
                SELECT id, sender_id, sender_name, recipient_id, message, created_at
                FROM chat_messages
                WHERE match_code = ?
                  AND (recipient_id = 'all' OR recipient_id = ? OR sender_id = ?)
                ORDER BY created_at DESC
                LIMIT ?
            ) sub
            ORDER BY created_at ASC
            """,
            (code, viewer_id, viewer_id, limit),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "f": r["sender_id"],
                "n": r["sender_name"],
                "to": r["recipient_id"],
                "x": r["message"],
                "t": r["created_at"],
            }
            for r in rows
        ]
