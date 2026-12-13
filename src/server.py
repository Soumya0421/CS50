import json, socket, sqlite3, threading, time, uuid
from pathlib import Path
from fastapi import FastAPI, Request
import uvicorn

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
SCHEMA_SQL = "CREATE TABLE IF NOT EXISTS matches (code TEXT PRIMARY KEY, size INTEGER NOT NULL, host_id TEXT NOT NULL, style TEXT NOT NULL DEFAULT 'Mixed', iq INTEGER NOT NULL DEFAULT 2, map_type TEXT NOT NULL DEFAULT 'Random', started INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 0, state_json TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL); CREATE TABLE IF NOT EXISTS match_players (match_code TEXT NOT NULL, seat_index INTEGER NOT NULL, player_id TEXT NOT NULL, name TEXT NOT NULL, joined_at REAL NOT NULL, PRIMARY KEY (match_code, player_id), FOREIGN KEY (match_code) REFERENCES matches(code) ON DELETE CASCADE); CREATE TABLE IF NOT EXISTS chat_messages (id TEXT PRIMARY KEY, match_code TEXT NOT NULL, sender_id TEXT NOT NULL, sender_name TEXT NOT NULL, recipient_id TEXT NOT NULL, message TEXT NOT NULL, created_at REAL NOT NULL, FOREIGN KEY (match_code) REFERENCES matches(code) ON DELETE CASCADE); CREATE INDEX IF NOT EXISTS idx_chat_match_time ON chat_messages(match_code, created_at); CREATE TABLE IF NOT EXISTS match_history (id INTEGER PRIMARY KEY AUTOINCREMENT, match_code TEXT NOT NULL, map_kind TEXT NOT NULL, winner_name TEXT NOT NULL, rounds INTEGER NOT NULL, finished_at REAL NOT NULL);"

class LocalStore:
    def __init__(self, db_path="territory_wars.db"):
        self.lock = threading.Lock()
        self.conn = sqlite3.connect(str(Path(db_path).expanduser()), timeout=10.0, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        for p in ("PRAGMA journal_mode=WAL;", "PRAGMA synchronous=NORMAL;", "PRAGMA busy_timeout=5000;", "PRAGMA foreign_keys=ON;"): self.conn.execute(p)
        self.conn.executescript(SCHEMA_SQL); self.conn.commit()

    def has_match(self, code):
        with self.lock: return self.conn.execute("SELECT 1 FROM matches WHERE code = ?", (code,)).fetchone() is not None

    def create_match(self, d):
        import random
        now = time.time()
        with self.lock:
            for _ in range(20):
                code = "".join(random.choice(CODE_ALPHABET) for _ in range(6))
                if not self.conn.execute("SELECT 1 FROM matches WHERE code = ?", (code,)).fetchone():
                    with self.conn:
                        self.conn.execute("INSERT INTO matches(code, size, host_id, style, iq, map_type, started, version, state_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, 0, 0, NULL, ?, ?)", (code, d["size"], d["host_id"], d.get("style", "Mixed"), d.get("iq", 2), d.get("map_type", "Random"), now, now))
                        self.conn.execute("INSERT INTO match_players(match_code, seat_index, player_id, name, joined_at) VALUES (?, 0, ?, ?, ?)", (code, d["host_id"], d["host_name"], now))
                    return {"code": code}
        return {"error": "Could not allocate a unique match code."}

    def join_match(self, code, d):
        clean, pid, pname = code.replace("-", "").upper().strip(), d["player_id"], d["player_name"]
        if len(clean) < 6: return {"ok": False, "err": "Codes have six characters."}
        with self.lock:
            row = self.conn.execute("SELECT code, size, started FROM matches WHERE code = ?", (clean,)).fetchone()
            if not row: return {"ok": False, "err": "No campaign bears that code."}
            if self.conn.execute("SELECT 1 FROM match_players WHERE match_code = ? AND player_id = ?", (clean, pid)).fetchone(): return {"ok": True, "err": ""}
            if row["started"]: return {"ok": False, "err": "That war has already begun."}
            players = self.conn.execute("SELECT seat_index FROM match_players WHERE match_code = ? ORDER BY seat_index", (clean,)).fetchall()
            if len(players) >= row["size"]: return {"ok": False, "err": "That table is full."}
            used = {p["seat_index"] for p in players}
            seat, now = next(i for i in range(row["size"]) if i not in used), time.time()
            with self.conn:
                self.conn.execute("INSERT INTO match_players(match_code, seat_index, player_id, name, joined_at) VALUES (?, ?, ?, ?, ?)", (clean, seat, pid, pname, now))
                self.conn.execute("UPDATE matches SET updated_at = ? WHERE code = ?", (now, clean))
            return {"ok": True, "err": ""}

    def leave_match(self, code, pid):
        with self.lock:
            row = self.conn.execute("SELECT host_id, started FROM matches WHERE code = ?", (code,)).fetchone()
            if row and not row["started"] and row["host_id"] != pid:
                with self.conn:
                    self.conn.execute("DELETE FROM match_players WHERE match_code = ? AND player_id = ?", (code, pid))
                    self.conn.execute("UPDATE matches SET updated_at = ? WHERE code = ?", (time.time(), code))
        return {"ok": True}

    def get_match(self, code):
        with self.lock:
            row = self.conn.execute("SELECT code, size, host_id, style, iq, map_type, started, version, state_json FROM matches WHERE code = ?", (code,)).fetchone()
            if not row: return None
            prows = self.conn.execute("SELECT player_id, name FROM match_players WHERE match_code = ? ORDER BY seat_index ASC", (code,)).fetchall()
            return {"code": row["code"], "size": row["size"], "host": row["host_id"], "style": row["style"], "iq": row["iq"], "map": row["map_type"], "started": bool(row["started"]), "version": row["version"], "g": row["state_json"], "players": [{"id": p["player_id"], "name": p["name"]} for p in prows]}

    def start_match(self, code, state):
        with self.lock, self.conn:
            self.conn.execute("UPDATE matches SET started = 1, version = ?, state_json = ?, updated_at = ? WHERE code = ?", (state["v"], json.dumps(state), time.time(), code))
        return {"ok": True}

    def save_state(self, code, state):
        state["v"] = int(state.get("v", 1)) + 1
        now = time.time()
        with self.lock, self.conn:
            self.conn.execute("UPDATE matches SET version = ?, state_json = ?, updated_at = ? WHERE code = ?", (state["v"], json.dumps(state), now, code))
            if state.get("over") is not None and not self.conn.execute("SELECT 1 FROM match_history WHERE match_code = ? AND finished_at > ?", (code, now - 5.0)).fetchone():
                self.conn.execute("INSERT INTO match_history(match_code, map_kind, winner_name, rounds, finished_at) VALUES (?, ?, ?, ?, ?)", (code, state.get("map", "Unknown"), state["ps"][state["over"]]["name"], min(int(state["round"]), 25), now))
        return {"v": state["v"]}

    def post_chat(self, code, d):
        if not d.get("message", "").strip(): return {"ok": True}
        with self.lock, self.conn:
            self.conn.execute("INSERT INTO chat_messages(id, match_code, sender_id, sender_name, recipient_id, message, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (uuid.uuid4().hex[:12], code, d["sender_id"], d["sender_name"], d["recipient_id"], d["message"][:200], time.time()))
        return {"ok": True}

    def get_chat(self, code, viewer_id, limit=80):
        with self.lock:
            rows = self.conn.execute("SELECT id, sender_id, sender_name, recipient_id, message, created_at FROM (SELECT id, sender_id, sender_name, recipient_id, message, created_at FROM chat_messages WHERE match_code = ? AND (recipient_id = 'all' OR recipient_id = ? OR sender_id = ?) ORDER BY created_at DESC LIMIT ?) sub ORDER BY created_at ASC", (code, viewer_id, viewer_id, limit)).fetchall()
            return [{"id": r["id"], "f": r["sender_id"], "n": r["sender_name"], "to": r["recipient_id"], "x": r["message"], "t": r["created_at"]} for r in rows]

class EmbeddedHostServer:
    def __init__(self, db_path="territory_wars.db", http_port=8765, udp_port=8766):
        self.store, self.http_port, self.udp_port, self._started, self._stop = LocalStore(db_path), http_port, udp_port, False, threading.Event()
        self.app = FastAPI()
        @self.app.post("/match")
        async def _create(req: Request): return self.store.create_match(await req.json())
        @self.app.post("/match/{code}/join")
        async def _join(code: str, req: Request): return self.store.join_match(code, await req.json())
        @self.app.post("/match/{code}/leave")
        async def _leave(code: str, req: Request): return self.store.leave_match(code, (await req.json())["player_id"])
        @self.app.get("/match/{code}")
        async def _get(code: str): return self.store.get_match(code)
        @self.app.post("/match/{code}/start")
        async def _start(code: str, req: Request): return self.store.start_match(code, await req.json())
        @self.app.post("/match/{code}/state")
        async def _state(code: str, req: Request): return self.store.save_state(code, await req.json())
        @self.app.post("/match/{code}/chat")
        async def _pchat(code: str, req: Request): return self.store.post_chat(code, await req.json())
        @self.app.get("/match/{code}/chat")
        async def _gchat(code: str, viewer_id: str, limit: int = 80): return self.store.get_chat(code, viewer_id, limit)

    def _udp_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(1.0)
        try: sock.bind(("", self.udp_port))
        except OSError: return
        while not self._stop.is_set():
            try: data, addr = sock.recvfrom(256)
            except socket.timeout: continue
            except OSError: break
            msg = data.decode("utf-8", errors="ignore").strip()
            if msg.startswith("TW_FIND:") and self.store.has_match(msg.split(":", 1)[1]):
                sock.sendto(f"TW_HERE:{self.http_port}".encode("utf-8"), addr)
        sock.close()

    def start(self):
        if self._started: return
        self._started = True
        threading.Thread(target=self._udp_loop, daemon=True).start()
        cfg = uvicorn.Config(self.app, host="0.0.0.0", port=self.http_port, log_level="error")
        threading.Thread(target=uvicorn.Server(cfg).run, daemon=True).start()