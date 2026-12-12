"""Complete Pygame UI for Territory Wars: Conquest — hand-inked parchment aesthetic."""

from __future__ import annotations

import json
import math
import random
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import pygame

import ai as tw_ai
import game_rules as rules
from audio import AmbientMusicPlayer
from db import GameDatabase, format_code
from icons import (
    draw_dashed_rect,
    draw_fort_badge,
    draw_icon,
    draw_ornament,
    draw_terrain_glyph,
    draw_unit_piece,
)
from oracle import ICONS as ORACLE_ICONS
from oracle import VERBS as ORACLE_VERBS
from oracle import Oracle

# Palette matching territory-wars.html
TONES: Dict[str, Tuple[int, int, int]] = {
    "Parchment": (239, 228, 204),
    "Ivory": (244, 239, 224),
    "Aged": (220, 203, 166),
    "Grey": (227, 222, 210),
}
INK = (43, 33, 24)
INK2 = (106, 88, 66)
CRIMSON = (140, 47, 35)
GOLD = (217, 164, 0)
PLAYER_COLORS: List[Tuple[int, int, int]] = [
    (140, 47, 35),   # Crimson
    (39, 80, 122),   # Navy
    (63, 107, 52),   # Forest
    (176, 122, 28),  # Ochre
]
TERRAIN_FILLS: List[Optional[Tuple[int, int, int, int]]] = [
    None,
    (70, 110, 50, 76),   # Forest
    (90, 80, 70, 96),    # Mountain
    (60, 110, 160, 102), # Water
    (40, 30, 20, 210),   # Wall
]
ACTION_OUTLINE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "claim": (47, 107, 47),
    "move": (39, 80, 122),
    "attack": (140, 47, 35),
}
PLAYER_HINTS = [
    "A solitary campaign — you against the map.",
    "A duel of two crowns.",
    "Three banners on the field.",
    "Four rivals, one map.",
]


def _copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard using pygame.scrap or tkinter fallback."""
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        pygame.scrap.put(pygame.SCRAP_TEXT, text.encode("utf-8"))
        return True
    except Exception:
        pass
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        return True
    except Exception:
        return False


def _load_serif_font(size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
    """Pick the best installed classical serif font with graceful fallback."""
    candidates = [
        "georgia",
        "garamond",
        "palatinolinotype",
        "bookantiqua",
        "dejavuserif",
        "liberationserif",
        "timesnewroman",
        "serif",
    ]
    for name in candidates:
        path = pygame.font.match_font(name, bold=bold, italic=italic)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont("serif", size, bold=bold, italic=italic)


def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> List[str]:
    """Word-wrap a string to fit within `max_width` pixels."""
    words = text.split(" ")
    lines: List[str] = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if font.size(trial)[0] <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


class TerritoryWarsApp:
    """Main Pygame application controller and renderer."""

    def __init__(self, db: GameDatabase, width: int = 1200, height: int = 820) -> None:
        self.db = db
        self.width = max(960, width)
        self.height = max(700, height)
        self.fullscreen = False

        pygame.init()
        pygame.display.set_caption("Territory Wars: Conquest")
        self.screen = pygame.display.set_mode(
            (self.width, self.height), pygame.RESIZABLE
        )
        self.clock = pygame.time.Clock()
        self.running = True

        # Fonts
        self.f_h1 = _load_serif_font(64, bold=False)
        self.f_h2 = _load_serif_font(38, bold=False)
        self.f_sub = _load_serif_font(22, italic=True)
        self.f_btn = _load_serif_font(24)
        self.f_btn_sm = _load_serif_font(19)
        self.f_lbl = _load_serif_font(15, bold=True)
        self.f_body = _load_serif_font(17)
        self.f_body_i = _load_serif_font(16, italic=True)
        self.f_small = _load_serif_font(14)
        self.f_small_b = _load_serif_font(13, bold=True)
        self.f_code = _load_serif_font(48, bold=True)
        self.f_num = _load_serif_font(32)
        self.f_dice = _load_serif_font(24, bold=True)

        # Settings persisted in SQLite
        self.settings = self.db.load_settings()
        self.audio = AmbientMusicPlayer(volume_pct=int(self.settings.get("vol", 60)))

        # Parchment texture cache
        self._bg_key: Optional[Tuple[int, int, str, int]] = None
        self._bg_surface: Optional[pygame.Surface] = None

        # Identity & navigation
        self.me: Dict[str, str] = {"id": uuid.uuid4().hex[:10], "name": ""}
        self.view: str = "menu"  # menu, name, create, join, lobby, game, settings, bye

        # Screen inputs & errors
        self.name_input: str = ""
        self.name_err: str = ""
        self.create_count: int = 4
        self.create_style: str = "Mixed"
        self.create_iq: int = 2
        self.create_map: str = "Random"
        self.create_err: str = ""
        self.join_input: str = ""
        self.join_err: str = ""
        self.active_input: Optional[str] = None  # 'name', 'join', 'chat'

        # Match & game state
        self.cur_code: Optional[str] = None
        self.match_data: Optional[Dict[str, Any]] = None
        self.game: Optional[Dict[str, Any]] = None
        self.selected_cell: Optional[int] = None
        self.oracle_hint: Optional[Dict[str, Any]] = None
        self.note_text: str = ""
        self.oracle = Oracle()

        # Overlays & animations
        self.help_open: bool = False
        self.chat_open: bool = False
        self.chat_input: str = ""
        self.chat_to: str = "all"
        self.chat_msgs: List[Dict[str, Any]] = []
        self.copy_feedback_until: float = 0.0

        self.shown_dice_id: str = ""
        self.dice_popup: Optional[Dict[str, Any]] = None
        self.dice_started_at: float = 0.0

        # Timers for SQL polling & AI pacing
        self._last_poll: float = 0.0
        self._next_ai_at: float = 0.0
        self._dragging_slider: Optional[str] = None

        # Per-frame interactive hitboxes populated during render
        self._hitboxes: List[Tuple[pygame.Rect, Any]] = []
        self._board_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self._cell_size: int = 40
        self._slider_rects: Dict[str, pygame.Rect] = {}

    # ------------------------------------------------------------------
    # Parchment procedural background
    # ------------------------------------------------------------------

    def _get_parchment_bg(self) -> pygame.Surface:
        tone = str(self.settings.get("tone", "Parchment"))
        grain = int(self.settings.get("grain", 50))
        key = (self.width, self.height, tone, grain)
        if self._bg_key == key and self._bg_surface is not None:
            return self._bg_surface

        base_col = TONES.get(tone, TONES["Parchment"])
        surf = pygame.Surface((self.width, self.height))
        surf.fill(base_col)

        # Tea-stain radial washes
        stain = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        for cx, cy, rx, ry, alpha in [
            (int(self.width * 0.18), int(self.height * 0.82), 240, 170, 26),
            (int(self.width * 0.88), int(self.height * 0.12), 260, 180, 20),
        ]:
            for step in range(6, 0, -1):
                frac = step / 6.0
                a = int(alpha * (1.0 - frac * 0.85))
                r = pygame.Rect(
                    cx - int(rx * frac),
                    cy - int(ry * frac),
                    int(rx * 2 * frac),
                    int(ry * 2 * frac),
                )
                pygame.draw.ellipse(stain, (120, 80, 30, a), r)
        surf.blit(stain, (0, 0))

        # Paper grain speckles & subtle fiber lines
        if grain > 0:
            grain_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            rng = random.Random(42)
            dot_count = int((self.width * self.height) / 140 * (grain / 50.0))
            dot_alpha = max(6, min(42, int(grain * 0.4)))
            for _ in range(min(dot_count, 14000)):
                x = rng.randrange(self.width)
                y = rng.randrange(self.height)
                grain_surf.set_at((x, y), (96, 71, 41, dot_alpha))
            fiber_count = int(60 * (grain / 50.0))
            for _ in range(fiber_count):
                x = rng.randrange(self.width)
                y = rng.randrange(self.height)
                ln = rng.randint(12, 48)
                pygame.draw.line(
                    grain_surf,
                    (115, 84, 51, max(4, dot_alpha // 2)),
                    (x, y),
                    (x + ln, y + rng.randint(-3, 3)),
                    1,
                )
            surf.blit(grain_surf, (0, 0))

        # Center paper fold lines
        fold = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        pygame.draw.line(
            fold, (60, 40, 20, 18), (self.width // 2, 0), (self.width // 2, self.height), 4
        )
        pygame.draw.line(
            fold, (60, 40, 20, 14), (0, self.height // 2), (self.width, self.height // 2), 4
        )
        surf.blit(fold, (0, 0))

        # Warm edge vignette
        vig = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        layers = 18
        for i in range(layers):
            t = 1.0 - (i / layers)
            alpha = int(52 * (t ** 2))
            rect = pygame.Rect(i * 4, i * 4, self.width - i * 8, self.height - i * 8)
            if rect.width > 0 and rect.height > 0:
                pygame.draw.rect(vig, (65, 42, 18, alpha), rect, 5)
        surf.blit(vig, (0, 0))

        self._bg_key = key
        self._bg_surface = surf
        return surf

    # ------------------------------------------------------------------
    # Game & SQL actions
    # ------------------------------------------------------------------

    def my_idx(self) -> int:
        if not self.game:
            return -1
        for i, p in enumerate(self.game["ps"]):
            if p["id"] == self.me["id"]:
                return i
        return -1

    def is_host(self) -> bool:
        return bool(self.match_data and self.match_data.get("host") == self.me["id"])

    def go(self, view_name: str) -> None:
        self.view = view_name
        self.active_input = None
        if view_name == "name":
            self.active_input = "name"
        elif view_name == "join":
            self.active_input = "join"
        if view_name != "game":
            self.chat_open = False
            self.help_open = False

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((1200, 820), pygame.RESIZABLE)
        self.width, self.height = self.screen.get_size()
        self._bg_key = None

    def _create_match(self) -> None:
        self.create_err = ""
        try:
            code = self.db.create_match(
                size=self.create_count,
                host_id=self.me["id"],
                host_name=self.me["name"],
                style=self.create_style,
                iq=self.create_iq,
                map_type=self.create_map,
            )
            self._open_lobby(code)
        except Exception:
            self.create_err = "The couriers could not deliver your match. Try again."

    def _join_match(self) -> None:
        self.join_err = ""
        ok, err = self.db.join_match(self.join_input, self.me["id"], self.me["name"])
        if not ok:
            self.join_err = err
            return
        clean = self.join_input.replace("-", "").upper().strip()
        self._open_lobby(clean)

    def _open_lobby(self, code: str) -> None:
        self.cur_code = code
        self.match_data = self.db.get_match(code)
        self.chat_msgs = []
        self.chat_to = "all"
        self.go("lobby")
        self._sync_from_db(force=True)

    def _leave_match(self) -> None:
        if self.cur_code:
            self.db.leave_match(self.cur_code, self.me["id"])
        self.cur_code = None
        self.match_data = None
        self.game = None
        self.selected_cell = None
        self.oracle_hint = None
        self.note_text = ""
        self.dice_popup = None
        self.help_open = False
        self.chat_open = False
        self.go("menu")

    def _start_game(self) -> None:
        if not self.cur_code or not self.match_data:
            return
        salt = str(int(time.time() * 1000)) if self.match_data.get("g") else ""
        self.game = rules.new_game(self.match_data, self.cur_code, rematch_salt=salt)
        self.selected_cell = None
        self.oracle_hint = None
        self.note_text = ""
        self.oracle.reset()
        self.db.start_match(self.cur_code, self.game)
        self.match_data = self.db.get_match(self.cur_code)
        self.go("game")
        self._schedule_ai_if_needed()

    def _persist_game(self) -> None:
        if self.cur_code and self.game:
            self.db.save_game_state(self.cur_code, self.game)

    def _schedule_ai_if_needed(self) -> None:
        if (
            self.game
            and self.game.get("over") is None
            and self.game["ps"][self.game["turn"]].get("ai")
            and self.is_host()
        ):
            pace_sec = max(0.15, int(self.settings.get("pace", 750)) / 1000.0)
            self._next_ai_at = time.time() + pace_sec
        else:
            self._next_ai_at = 0.0

    def _step_ai(self) -> None:
        if not self.game or self.game.get("over") is not None or not self.is_host():
            self._next_ai_at = 0.0
            return
        turn_idx = self.game["turn"]
        player = self.game["ps"][turn_idx]
        if not player.get("ai"):
            self._next_ai_at = 0.0
            return

        moves = rules.legal_actions(self.game, turn_idx)
        chosen = tw_ai.choose_action(self.game, turn_idx, moves, player)
        if chosen is None:
            rules.end_turn(self.game)
        else:
            rules.apply_action(self.game, chosen)
            if chosen["k"] == "attack" and random.random() < 0.25 and self.cur_code:
                self.db.post_chat(
                    self.cur_code, player["id"], player["name"], "all", tw_ai.random_taunt()
                )
        self._persist_game()
        self._check_dice_popup()
        self._schedule_ai_if_needed()

    def _sync_from_db(self, force: bool = False) -> None:
        if not self.cur_code or self.view not in ("lobby", "game"):
            return
        now = time.time()
        if not force and (now - self._last_poll) < 0.45:
            return
        self._last_poll = now

        data = self.db.get_match(self.cur_code)
        if not data:
            return
        self.match_data = data

        if data["started"]:
            if self.view == "lobby":
                self.go("game")
            if data.get("g"):
                remote = json.loads(data["g"])
                if (
                    self.game is None
                    or self.game["id"] != remote["id"]
                    or remote["v"] > self.game["v"]
                ):
                    self.game = remote
                    self.selected_cell = None
                    self.oracle_hint = None
                    self._check_dice_popup()
                    if self._next_ai_at == 0.0:
                        self._schedule_ai_if_needed()

        if self.view == "game":
            self.chat_msgs = self.db.get_chat(self.cur_code, self.me["id"])

    def _check_dice_popup(self) -> None:
        if not self.game:
            return
        dc = self.game.get("dice")
        if dc and dc.get("id") and dc["id"] != self.shown_dice_id:
            self.shown_dice_id = dc["id"]
            self.dice_popup = dc
            self.dice_started_at = time.time()

    def _do_self_action(self, kind: str) -> None:
        if not self.game or self.selected_cell is None:
            return
        m = self.my_idx()
        if self.game["over"] is not None or self.game["turn"] != m:
            return
        legal = rules.legal_actions(self.game, m)
        if not any(a["k"] == kind and a["a"] == self.selected_cell for a in legal):
            return
        self.oracle_hint = None
        self.note_text = ""
        rules.apply_action(self.game, {"k": kind, "a": self.selected_cell})
        self._persist_game()
        self._check_dice_popup()

    def _do_end_turn(self) -> None:
        if not self.game:
            return
        m = self.my_idx()
        if self.game["over"] is not None or self.game["turn"] != m:
            return
        rules.end_turn(self.game)
        self.selected_cell = None
        self.oracle_hint = None
        self.note_text = ""
        self._persist_game()
        self._schedule_ai_if_needed()

    def _click_board_cell(self, idx: int) -> None:
        if not self.game:
            return
        m = self.my_idx()
        if self.game["over"] is not None or self.game["turn"] != m:
            return
        cell = self.game["cells"][idx]
        self.note_text = ""
        self.oracle_hint = None

        if idx == self.selected_cell:
            self.selected_cell = None
            return

        if self.selected_cell is None:
            self.selected_cell = idx if cell["o"] == m else None
            return

        sr, sc = divmod(self.selected_cell, rules.GRID_SIZE)
        is_adj = any(nr * rules.GRID_SIZE + nc == idx for nr, nc in rules.neighbors(sr, sc))
        if cell["o"] == m and not is_adj:
            self.selected_cell = idx
            return

        kind = "claim" if cell["o"] == -1 else ("move" if cell["o"] == m else "attack")
        legal = rules.legal_actions(self.game, m)
        if cell["t"] >= 3 or not any(
            a["k"] == kind and a["a"] == self.selected_cell and a.get("b") == idx
            for a in legal
        ):
            self.note_text = "Not possible — check energy and your troops."
            return

        rules.apply_action(self.game, {"k": kind, "a": self.selected_cell, "b": idx})
        if (
            self.game["cells"][self.selected_cell]["o"] != m
            or self.game["cells"][self.selected_cell]["u"] < 2
        ):
            self.selected_cell = None
        self._persist_game()
        self._check_dice_popup()

    def _post_chat_input(self) -> None:
        msg = self.chat_input.strip()
        if not msg or not self.cur_code:
            return
        self.db.post_chat(
            self.cur_code,
            self.me["id"],
            self.me["name"] or "Commander",
            self.chat_to,
            msg,
        )
        self.chat_input = ""
        self.chat_msgs = self.db.get_chat(self.cur_code, self.me["id"])

    # ------------------------------------------------------------------
    # UI Drawing Primitives
    # ------------------------------------------------------------------

    def _draw_sheet(self, rect: pygame.Rect) -> None:
        shadow = rect.move(5, 6)
        sh_surf = pygame.Surface((shadow.width, shadow.height), pygame.SRCALPHA)
        sh_surf.fill((43, 33, 24, 42))
        self.screen.blit(sh_surf, shadow.topleft)

        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        panel.fill((255, 251, 238, 130))
        self.screen.blit(panel, rect.topleft)
        pygame.draw.rect(self.screen, INK, rect, 2)

    def _draw_button(
        self,
        rect: pygame.Rect,
        label: str,
        action: Any,
        small: bool = False,
        disabled: bool = False,
        icon_name: Optional[str] = None,
    ) -> None:
        mouse = pygame.mouse.get_pos()
        hovered = (not disabled) and rect.collidepoint(mouse)
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])

        if hovered:
            pygame.draw.rect(self.screen, INK, rect)
            fg = paper_col
        else:
            fg = INK2 if disabled else INK
            pygame.draw.line(self.screen, fg, (rect.left, rect.bottom - 1), (rect.right, rect.bottom - 1), 2)

        font = self.f_btn_sm if small else self.f_btn
        txt = font.render(label, True, fg)
        total_w = txt.get_width() + (24 if icon_name else 0)
        start_x = rect.centerx - total_w // 2
        if icon_name:
            draw_icon(self.screen, icon_name, start_x + 9, rect.centery, 18, fg)
            self.screen.blit(txt, (start_x + 24, rect.centery - txt.get_height() // 2))
        else:
            self.screen.blit(txt, txt.get_rect(center=rect.center))

        if not disabled:
            self._hitboxes.append((rect, action))

    def _draw_link(self, cx: int, cy: int, label: str, action: Any) -> pygame.Rect:
        mouse = pygame.mouse.get_pos()
        txt_probe = self.f_body_i.render(label, True, INK2)
        rect = txt_probe.get_rect(center=(cx, cy)).inflate(12, 8)
        hovered = rect.collidepoint(mouse)
        col = CRIMSON if hovered else INK2
        txt = self.f_body_i.render(label, True, col)
        trect = txt.get_rect(center=(cx, cy))
        self.screen.blit(txt, trect)
        pygame.draw.line(self.screen, col, (trect.left, trect.bottom + 1), (trect.right, trect.bottom + 1), 1)
        self._hitboxes.append((rect, action))
        return rect

    def _draw_icon_box(self, rect: pygame.Rect, icon_name: str, action: Any) -> None:
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        sh = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        sh.fill((43, 33, 24, 48))
        self.screen.blit(sh, (rect.x + 2, rect.y + 3))
        pygame.draw.rect(self.screen, INK if hovered else paper_col, rect)
        pygame.draw.rect(self.screen, INK, rect, 2)
        draw_icon(self.screen, icon_name, rect.centerx, rect.centery, 22, paper_col if hovered else INK)
        self._hitboxes.append((rect, action))

    def _draw_text_input(
        self,
        rect: pygame.Rect,
        value: str,
        placeholder: str,
        input_id: str,
        centered: bool = True,
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        focused = self.active_input == input_id
        f = font or self.f_btn
        line_col = CRIMSON if focused else INK
        pygame.draw.line(self.screen, line_col, (rect.left, rect.bottom - 2), (rect.right, rect.bottom - 2), 2)

        if value:
            display = value
            col = INK
        else:
            display = placeholder
            col = (135, 118, 96)

        txt = f.render(display, True, col)
        if centered:
            trect = txt.get_rect(center=(rect.centerx, rect.centery - 2))
        else:
            trect = txt.get_rect(midleft=(rect.left + 4, rect.centery - 2))

        clip_prev = self.screen.get_clip()
        self.screen.set_clip(rect)
        self.screen.blit(txt, trect)
        if focused and int(time.time() * 2) % 2 == 0:
            cursor_x = trect.right + 2 if value else (rect.centerx if centered else rect.left + 4)
            pygame.draw.line(self.screen, CRIMSON, (cursor_x, rect.top + 6), (cursor_x, rect.bottom - 8), 2)
        self.screen.set_clip(clip_prev)
        self._hitboxes.append((rect, ("focus", input_id)))

    def _draw_segments(
        self,
        cx: int,
        y: int,
        options: List[Tuple[str, Any]],
        current_val: Any,
        tag: str,
    ) -> int:
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        pad_x = 14
        gap = 8
        h = 34
        widths = [self.f_body.size(label)[0] + pad_x * 2 for label, _ in options]
        total_w = sum(widths) + gap * (len(options) - 1)
        x = cx - total_w // 2
        for (label, val), w in zip(options, widths):
            rect = pygame.Rect(x, y, w, h)
            sel = val == current_val
            if sel:
                pygame.draw.rect(self.screen, INK, rect)
                fg = paper_col
            else:
                pygame.draw.rect(self.screen, INK, rect, 2)
                fg = INK
            txt = self.f_body.render(label, True, fg)
            self.screen.blit(txt, txt.get_rect(center=rect.center))
            self._hitboxes.append((rect, (tag, val)))
            x += w + gap
        return y + h

    def _draw_slider(self, cx: int, y: int, width: int, value: int, name: str) -> int:
        rect = pygame.Rect(cx - width // 2, y, width, 24)
        self._slider_rects[name] = rect
        pygame.draw.line(self.screen, INK2, (rect.left, rect.centery), (rect.right, rect.centery), 3)
        ratio = max(0.0, min(1.0, value / 100.0))
        kx = rect.left + int(ratio * rect.width)
        pygame.draw.line(self.screen, INK, (rect.left, rect.centery), (kx, rect.centery), 4)
        pygame.draw.circle(self.screen, INK, (kx, rect.centery), 8)
        self._hitboxes.append((rect.inflate(16, 12), ("slider", name)))
        return y + 26

    # ------------------------------------------------------------------
    # Screens
    # ------------------------------------------------------------------

    def _render_menu(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        draw_ornament(self.screen, cx, cy - 210, min(420, self.width - 120), INK)

        t1 = self.f_h1.render("Territory", True, INK)
        t2 = self.f_h1.render("Wars", True, INK)
        self.screen.blit(t1, t1.get_rect(center=(cx, cy - 140)))
        self.screen.blit(t2, t2.get_rect(center=(cx, cy - 78)))

        sub = self.f_sub.render("— Conquest —", True, INK2)
        self.screen.blit(sub, sub.get_rect(center=(cx, cy - 20)))

        bw, bh = 280, 46
        self._draw_button(pygame.Rect(cx - bw // 2, cy + 28, bw, bh), "Play", ("go", "name"))
        self._draw_button(pygame.Rect(cx - bw // 2, cy + 88, bw, bh), "Settings", ("go", "settings"))
        self._draw_button(pygame.Rect(cx - bw // 2, cy + 148, bw, bh), "Quit", ("go", "bye"))

        draw_ornament(self.screen, cx, cy + 225, min(420, self.width - 120), INK)

    def _render_name(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("Sign the Muster Roll", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 155)))

        sheet = pygame.Rect(cx - 270, cy - 110, 540, 220)
        self._draw_sheet(sheet)

        lbl = self.f_lbl.render("YOUR NAME", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, sheet.top + 32)))

        inp_rect = pygame.Rect(cx - 190, sheet.top + 56, 380, 44)
        self._draw_text_input(inp_rect, self.name_input, "Commander…", "name")

        if self.name_err:
            err = self.f_body_i.render(self.name_err, True, CRIMSON)
            self.screen.blit(err, err.get_rect(center=(cx, sheet.top + 122)))

        self._draw_button(
            pygame.Rect(cx - 220, sheet.top + 148, 200, 40),
            "Create a match",
            ("name_next", "create"),
            small=True,
        )
        self._draw_button(
            pygame.Rect(cx + 20, sheet.top + 148, 200, 40),
            "Join with a code",
            ("name_next", "join"),
            small=True,
        )

        self._draw_link(cx, sheet.bottom + 36, "← back to the map", ("go", "menu"))

    def _render_create(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("Raise a Campaign", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 295)))

        sheet = pygame.Rect(cx - 310, cy - 255, 620, 515)
        self._draw_sheet(sheet)
        y = sheet.top + 24

        lbl = self.f_lbl.render("HUMAN COMMANDERS · AI FILLS THE REST", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 22

        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        total_w = 4 * 62 + 3 * 18
        sx = cx - total_w // 2
        for i in range(1, 5):
            r = pygame.Rect(sx + (i - 1) * 80, y, 62, 62)
            sel = self.create_count == i
            if sel:
                pygame.draw.circle(self.screen, INK, r.center, 31)
            else:
                pygame.draw.circle(self.screen, INK, r.center, 31, 2)
            t = self.f_num.render(str(i), True, paper_col if sel else INK)
            self.screen.blit(t, t.get_rect(center=r.center))
            self._hitboxes.append((r, ("set_count", i)))
        y += 78

        hint = self.f_body_i.render(PLAYER_HINTS[self.create_count - 1], True, INK2)
        self.screen.blit(hint, hint.get_rect(center=(cx, y)))
        y += 32

        lbl = self.f_lbl.render("AI WARBAND STYLE", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx,
            y,
            [(s, s) for s in ("Aggressive", "Defensive", "Economic", "Mixed")],
            self.create_style,
            "set_style",
        ) + 22

        lbl = self.f_lbl.render("AI CUNNING", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx, y, [("Novice", 1), ("Skilled", 2), ("Cunning", 3)], self.create_iq, "set_iq"
        ) + 22

        lbl = self.f_lbl.render("MAP GENERATOR", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx,
            y,
            [(m, m) for m in ("Random", "Highlands", "Archipelago", "Fortress", "Wildwood")],
            self.create_map,
            "set_map",
        ) + 26

        self._draw_button(
            pygame.Rect(cx - 115, y, 230, 42), "Create match", ("create_match", None), small=True
        )
        if self.create_err:
            err = self.f_body_i.render(self.create_err, True, CRIMSON)
            self.screen.blit(err, err.get_rect(center=(cx, y + 58)))

        self._draw_link(cx, sheet.bottom + 30, "← back", ("go", "name"))

    def _render_join(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("Join a Campaign", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 155)))

        sheet = pygame.Rect(cx - 260, cy - 110, 520, 225)
        self._draw_sheet(sheet)

        lbl = self.f_lbl.render("ENTER THE MATCH CODE", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, sheet.top + 32)))

        inp_rect = pygame.Rect(cx - 160, sheet.top + 56, 320, 46)
        self._draw_text_input(inp_rect, self.join_input, "ABC-123", "join", font=self.f_h2)

        self._draw_button(
            pygame.Rect(cx - 105, sheet.top + 124, 210, 42), "Join match", ("join_match", None), small=True
        )
        if self.join_err:
            err = self.f_body_i.render(self.join_err, True, CRIMSON)
            self.screen.blit(err, err.get_rect(center=(cx, sheet.top + 188)))

        self._draw_link(cx, sheet.bottom + 36, "← back", ("go", "name"))

    def _render_lobby(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("The War Council", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 255)))

        sub = self.f_sub.render("Share this code with your fellow commanders", True, INK2)
        self.screen.blit(sub, sub.get_rect(center=(cx, cy - 210)))

        code_txt = format_code(self.cur_code or "------")
        c_surf = self.f_code.render(code_txt, True, CRIMSON)
        c_rect = c_surf.get_rect(center=(cx, cy - 148)).inflate(36, 18)
        pygame.draw.rect(self.screen, CRIMSON, c_rect, 2)
        pygame.draw.rect(self.screen, CRIMSON, c_rect.inflate(-8, -8), 1)
        self.screen.blit(c_surf, c_surf.get_rect(center=c_rect.center))

        copy_lbl = "copied ✓" if time.time() < self.copy_feedback_until else "copy code"
        self._draw_link(cx, cy - 92, copy_lbl, ("copy_code", code_txt))

        sheet = pygame.Rect(cx - 290, cy - 62, 580, 260)
        self._draw_sheet(sheet)

        data = self.match_data or {"size": 4, "players": [], "host": self.me["id"]}
        size = int(data["size"])
        players = data["players"]

        slot_w, slot_h = 250, 52
        for i in range(size):
            col = i % 2
            row = i // 2
            sx = sheet.left + 28 + col * (slot_w + 24)
            sy = sheet.top + 24 + row * (slot_h + 16)
            srect = pygame.Rect(sx, sy, slot_w, slot_h)
            if i < len(players):
                p = players[i]
                pygame.draw.rect(self.screen, INK, srect, 2)
                pygame.draw.circle(self.screen, PLAYER_COLORS[i], (srect.left + 20, srect.centery), 8)
                suffix = (" (you)" if p["id"] == self.me["id"] else "") + (
                    " ★" if p["id"] == data["host"] else ""
                )
                ptxt = self.f_body.render(f"{p['name']}{suffix}", True, INK)
                self.screen.blit(ptxt, (srect.left + 38, srect.centery - ptxt.get_height() // 2))
            else:
                draw_dashed_rect(self.screen, INK2, srect, width=1, dash_len=5, gap_len=4)
                ptxt = self.f_body_i.render("awaiting a commander…", True, INK2)
                self.screen.blit(ptxt, ptxt.get_rect(center=srect.center))

        full = len(players) >= size
        status = "The council is complete." if full else f"{len(players)} of {size} seated"
        st_surf = self.f_body_i.render(status, True, INK2)
        self.screen.blit(st_surf, st_surf.get_rect(center=(cx, sheet.top + 168)))

        if self.is_host():
            btn_lbl = (
                "Begin the war"
                if full
                else f"Begin with {len(players)} {'commanders' if len(players) > 1 else 'commander'}"
            )
            self._draw_button(
                pygame.Rect(cx - 140, sheet.top + 196, 280, 42),
                btn_lbl,
                ("start_game", None),
                small=True,
            )

        self._draw_link(cx, sheet.bottom + 34, "← leave the table", ("leave", None))

    def _render_game(self) -> None:
        if not self.game:
            return
        g = self.game
        m = self.my_idx()
        mine = g["turn"] == m and g["over"] is None
        legal = rules.legal_actions(g, m) if mine else []
        oi = g["over"] if g["over"] is not None else g["turn"]
        active_p = g["ps"][oi]

        # ---- Top Status Bar ----
        top_y = 26
        top_bar = pygame.Rect(118, 8, self.width - 180, 38)
        pygame.draw.line(self.screen, INK, (top_bar.left, top_bar.bottom), (top_bar.right, top_bar.bottom), 2)

        # Round
        rx = top_bar.left + 16
        draw_icon(self.screen, "d20", rx, top_y, 20, INK)
        rd_surf = self.f_btn_sm.render(f"Round {min(g['round'], rules.MAX_ROUNDS)} / {rules.MAX_ROUNDS}", True, INK)
        self.screen.blit(rd_surf, (rx + 16, top_y - rd_surf.get_height() // 2))

        # Turn timer
        tl = int(self.settings.get("tl", 75))
        left = max(0, tl - int(time.time() - float(g.get("ts", time.time()))))
        if g["over"] is not None:
            tm_str = "—"
        elif active_p.get("ai"):
            tm_str = "pondering…"
        else:
            tm_str = f"{left // 60}:{left % 60:02d}"
        tx = rx + 190
        draw_icon(self.screen, "hour", tx, top_y, 20, INK)
        tm_surf = self.f_btn_sm.render(tm_str, True, INK)
        self.screen.blit(tm_surf, (tx + 16, top_y - tm_surf.get_height() // 2))

        # Active player
        px = tx + 150
        pcol = PLAYER_COLORS[oi]
        draw_icon(self.screen, "crown" if g["over"] is not None else "helm", px, top_y, 22, pcol)
        p_label = active_p["name"]
        if g["over"] is not None:
            p_label += " wins"
        elif active_p.get("ai"):
            p_label += " (AI)"
        if mine:
            p_label += " — your turn"
        pl_surf = self.f_btn_sm.render(p_label, True, pcol)
        self.screen.blit(pl_surf, (px + 18, top_y - pl_surf.get_height() // 2))

        # Energy
        ex = top_bar.right - 95
        draw_icon(self.screen, "gem", ex, top_y, 20, INK)
        en_surf = self.f_btn_sm.render(f"{g['en']} / {g['em']}", True, INK)
        self.screen.blit(en_surf, (ex + 16, top_y - en_surf.get_height() // 2))

        # ---- Board & Sidebar Layout ----
        side_w = 300
        gap = 26
        avail_h = self.height - 235
        avail_w = self.width - side_w - gap - 90
        board_px = max(360, min(552, avail_h, avail_w))
        cell_px = board_px // rules.GRID_SIZE
        board_px = cell_px * rules.GRID_SIZE
        self._cell_size = cell_px

        total_w = board_px + gap + side_w
        left_x = max(56, (self.width - total_w) // 2)
        board_y = 62
        self._board_rect = pygame.Rect(left_x, board_y, board_px, board_px)

        # Board drop shadow & parchment fill
        sh = pygame.Surface((board_px, board_px), pygame.SRCALPHA)
        sh.fill((43, 33, 24, 48))
        self.screen.blit(sh, (left_x + 5, board_y + 6))
        bg_b = pygame.Surface((board_px, board_px), pygame.SRCALPHA)
        bg_b.fill((255, 251, 238, 100))
        self.screen.blit(bg_b, (left_x, board_y))

        # Valid target cells for currently selected unit
        targets: Dict[int, str] = {}
        if self.selected_cell is not None and mine:
            for act in legal:
                if act["a"] == self.selected_cell and act.get("b") is not None:
                    targets[act["b"]] = act["k"]

        pulse_alpha = int(80 + 60 * math.sin(time.time() * 4.0)) if not self.settings.get("still") else 100

        # Draw 12x12 cells
        for idx, cell in enumerate(g["cells"]):
            r, c = divmod(idx, rules.GRID_SIZE)
            crect = pygame.Rect(left_x + c * cell_px, board_y + r * cell_px, cell_px, cell_px)

            # Terrain tint
            tfill = TERRAIN_FILLS[cell["t"]]
            if tfill:
                ts = pygame.Surface((cell_px, cell_px), pygame.SRCALPHA)
                ts.fill(tfill)
                self.screen.blit(ts, crect.topleft)

            # Grid line
            pygame.draw.rect(self.screen, (120, 102, 82), crect, 1)

            # Owner fill + fort-scaled border
            if cell["o"] >= 0:
                ocol = PLAYER_COLORS[cell["o"]]
                inner = crect.inflate(-4, -4)
                osurf = pygame.Surface((inner.width, inner.height), pygame.SRCALPHA)
                osurf.fill((*ocol, 76))
                self.screen.blit(osurf, inner.topleft)
                pygame.draw.rect(self.screen, ocol, inner, 1 + cell["f"])

            # Terrain glyph if unoccupied
            if cell["t"] > 0 and cell["u"] == 0:
                draw_terrain_glyph(self.screen, cell["t"], crect)

            # Unit silhouette + count
            if cell["u"] > 0 and cell["o"] >= 0:
                draw_unit_piece(self.screen, cell["u"], crect, PLAYER_COLORS[cell["o"]])
                u_txt = self.f_small_b.render(str(cell["u"]), True, INK)
                self.screen.blit(u_txt, (crect.right - u_txt.get_width() - 3, crect.bottom - u_txt.get_height() - 1))

            # Fort badge
            if cell["f"] > 0:
                draw_fort_badge(self.screen, cell["f"], crect, self.f_small_b)

            # Dashed target highlight
            if idx in targets:
                draw_dashed_rect(
                    self.screen,
                    ACTION_OUTLINE_COLORS[targets[idx]],
                    crect.inflate(-3, -3),
                    width=3,
                    dash_len=5,
                    gap_len=3,
                )

            # Selection crimson border
            if idx == self.selected_cell:
                pygame.draw.rect(self.screen, (192, 38, 26), crect.inflate(-3, -3), 3)

            # Oracle pulsing gold highlight
            if self.oracle_hint and (idx == self.oracle_hint.get("a") or idx == self.oracle_hint.get("b")):
                hs = pygame.Surface((cell_px, cell_px), pygame.SRCALPHA)
                hs.fill((*GOLD, pulse_alpha))
                self.screen.blit(hs, crect.topleft)

            self._hitboxes.append((crect, ("cell", idx)))

        pygame.draw.rect(self.screen, INK, self._board_rect, 2)

        # ---- The Oracle's Ideas Panel (below board) ----
        adv_y = board_y + board_px + 12
        adv_h = max(128, self.height - adv_y - 16)
        adv_rect = pygame.Rect(left_x, adv_y, board_px, adv_h)
        panel_s = pygame.Surface((adv_rect.width, adv_rect.height), pygame.SRCALPHA)
        panel_s.fill((255, 251, 238, 120))
        self.screen.blit(panel_s, adv_rect.topleft)
        pygame.draw.rect(self.screen, INK, adv_rect, 2)
        pygame.draw.rect(self.screen, INK, adv_rect.inflate(-6, -6), 1)

        draw_icon(self.screen, "eye", adv_rect.left + 22, adv_rect.top + 20, 20, INK)
        oh = self.f_btn_sm.render("The Oracle’s Ideas", True, INK)
        self.screen.blit(oh, (adv_rect.left + 38, adv_rect.top + 9))

        ideas = (
            self.oracle.ideas(g, m, tw_ai.extract_features, rules.legal_actions)
            if mine
            else []
        )
        card_top = adv_rect.top + 38
        card_h = max(52, adv_rect.height - 68)
        if not ideas:
            msg = "The Oracle has nothing to say." if mine else "The Oracle sleeps until your turn."
            mt = self.f_body_i.render(msg, True, INK2)
            self.screen.blit(mt, (adv_rect.left + 16, card_top + 12))
        else:
            n = len(ideas)
            cgap = 8
            cw = (adv_rect.width - 24 - cgap * (n - 1)) // n
            for idx_i, idea in enumerate(ideas):
                cx_card = adv_rect.left + 12 + idx_i * (cw + cgap)
                card_r = pygame.Rect(cx_card, card_top, cw, card_h)
                cs = pygame.Surface((card_r.width, card_r.height), pygame.SRCALPHA)
                cs.fill((255, 251, 238, 150))
                self.screen.blit(cs, card_r.topleft)
                pygame.draw.rect(
                    self.screen,
                    CRIMSON if card_r.collidepoint(pygame.mouse.get_pos()) else INK2,
                    card_r,
                    1,
                )
                act = idea["x"]
                target_idx = act["b"] if act.get("b") is not None else act["a"]
                draw_icon(self.screen, ORACLE_ICONS[act["k"]], card_r.left + 14, card_r.top + 15, 15, INK)
                head = f"{ORACLE_VERBS[act['k']]} {rules.cell_name(target_idx)} · {idea['shown']}"
                ht = self.f_small_b.render(head, True, INK)
                self.screen.blit(ht, (card_r.left + 26, card_r.top + 7))

                why_lines = _wrap_text(f"because: {idea['why']}", self.f_small, card_r.width - 12)
                for li, line in enumerate(why_lines[:2]):
                    wt = self.f_small.render(line, True, INK2)
                    self.screen.blit(wt, (card_r.left + 6, card_r.top + 26 + li * 16))
                self._hitboxes.append((card_r, ("oracle", act)))

        warn = self.f_small.render(
            "The Oracle is ever deceptive — some counsel is false or ruinous. Trust your own judgement.",
            True,
            CRIMSON,
        )
        self.screen.blit(warn, (adv_rect.left + 12, adv_rect.bottom - 22))

        # ---- Right Sidebar ----
        sx = left_x + board_px + gap
        sy = board_y
        has_rec = any(a["k"] == "recruit" and a["a"] == self.selected_cell for a in legal)
        has_frt = any(a["k"] == "fort" and a["a"] == self.selected_cell for a in legal)

        self._draw_button(
            pygame.Rect(sx, sy, side_w, 40),
            "Muster +2 · 3",
            ("self_act", "recruit"),
            small=True,
            disabled=not has_rec,
            icon_name="banner",
        )
        self._draw_button(
            pygame.Rect(sx, sy + 48, side_w, 40),
            "Fortify · 2",
            ("self_act", "fort"),
            small=True,
            disabled=not has_frt,
            icon_name="shield",
        )
        self._draw_button(
            pygame.Rect(sx, sy + 96, side_w, 40),
            "End turn",
            ("end_turn", None),
            small=True,
            disabled=not mine,
            icon_name="hour",
        )

        # Note / error
        if self.note_text:
            for li, line in enumerate(_wrap_text(self.note_text, self.f_body_i, side_w)):
                nt = self.f_body_i.render(line, True, CRIMSON)
                self.screen.blit(nt, (sx, sy + 148 + li * 20))

        # Battle log
        log_y = sy + 190
        log_lbl = self.f_lbl.render("CHRONICLE", True, INK2)
        self.screen.blit(log_lbl, (sx, log_y))
        ly = log_y + 24
        for entry in g.get("log", [])[:8]:
            for line in _wrap_text(entry, self.f_small, side_w):
                if ly > board_y + board_px - 36:
                    break
                lt = self.f_small.render(line, True, INK2)
                self.screen.blit(lt, (sx, ly))
                ly += 18
            ly += 4

        self._draw_link(sx + 68, board_y + board_px - 10, "← leave the war", ("leave", None))

        # Floating Chat button bottom-left
        self._draw_icon_box(pygame.Rect(14, self.height - 56, 42, 42), "scroll", ("toggle_chat", None))

    def _render_settings(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("Settings", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 305)))

        sheet = pygame.Rect(cx - 290, cy - 265, 580, 535)
        self._draw_sheet(sheet)
        y = sheet.top + 22

        lbl = self.f_lbl.render("PAPER STOCK", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx, y, [(t, t) for t in TONES.keys()], self.settings["tone"], "set_tone"
        ) + 22

        lbl = self.f_lbl.render(f"GRAIN & FIBRE ({self.settings['grain']}%)", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 18
        y = self._draw_slider(cx, y, 260, int(self.settings["grain"]), "grain") + 18

        lbl = self.f_lbl.render("MOTION", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx, y, [("Gentle", False), ("Still", True)], bool(self.settings["still"]), "set_still"
        ) + 22

        lbl = self.f_lbl.render(f"MUSIC VOLUME ({self.settings['vol']}%)", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 18
        y = self._draw_slider(cx, y, 260, int(self.settings["vol"]), "vol") + 18

        lbl = self.f_lbl.render("TURN TIMER", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx, y, [("45 s", 45), ("75 s", 75), ("2 min", 120)], int(self.settings["tl"]), "set_tl"
        ) + 22

        lbl = self.f_lbl.render("AI PACE", True, INK2)
        self.screen.blit(lbl, lbl.get_rect(center=(cx, y)))
        y += 20
        y = self._draw_segments(
            cx,
            y,
            [("Brisk", 400), ("Measured", 750), ("Slow", 1300)],
            int(self.settings["pace"]),
            "set_pace",
        ) + 24

        self._draw_button(
            pygame.Rect(cx - 125, y, 250, 38), "Toggle full screen", ("fullscreen", None), small=True
        )

        self._draw_link(cx, sheet.bottom + 30, "← back", ("go", "menu"))

    def _render_bye(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        h2 = self.f_h2.render("Until the next campaign", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(cx, cy - 55)))
        sub = self.f_sub.render("The map is rolled up and the ink is drying.", True, INK2)
        self.screen.blit(sub, sub.get_rect(center=(cx, cy - 8)))
        self._draw_button(
            pygame.Rect(cx - 125, cy + 36, 250, 44), "Unroll the map", ("go", "menu"), small=True
        )
        self._draw_link(cx, cy + 108, "close application", ("quit_app", None))

    # ------------------------------------------------------------------
    # Overlays (Dice, Chat Drawer, Help, Victory)
    # ------------------------------------------------------------------

    def _render_dice_overlay(self) -> None:
        if not self.dice_popup or not self.game:
            return
        elapsed = time.time() - self.dice_started_at
        if elapsed > 2.2:
            self.dice_popup = None
            return

        dc = self.dice_popup
        atk_p = self.game["ps"][dc["by"]]
        def_p = self.game["ps"][dc["to"]]
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])

        box = pygame.Rect(self.width // 2 - 190, int(self.height * 0.30), 380, 140)
        sh = pygame.Surface((box.width, box.height), pygame.SRCALPHA)
        sh.fill((43, 33, 24, 72))
        self.screen.blit(sh, (box.x + 5, box.y + 6))
        pygame.draw.rect(self.screen, paper_col, box)
        pygame.draw.rect(self.screen, INK, box, 2)

        angle = 0.0
        if not self.settings.get("still") and elapsed < 0.8:
            t = 1.0 - (elapsed / 0.8)
            angle = -540.0 * (t ** 2)

        # Attacker d20
        ac = PLAYER_COLORS[dc["by"]]
        ax, ay = box.left + 95, box.top + 52
        draw_icon(self.screen, "d20", ax, ay, 64, ac, angle_deg=angle)
        at = self.f_dice.render(str(dc["a"]), True, INK)
        self.screen.blit(at, at.get_rect(center=(ax, ay)))
        an = self.f_small.render(atk_p["name"], True, ac)
        self.screen.blit(an, an.get_rect(center=(ax, ay + 42)))

        # vs
        vs = self.f_body_i.render("vs", True, INK2)
        self.screen.blit(vs, vs.get_rect(center=(box.centerx, ay)))

        # Defender d20
        dc_col = PLAYER_COLORS[dc["to"]]
        dx, dy = box.right - 95, box.top + 52
        draw_icon(self.screen, "d20", dx, dy, 64, dc_col, angle_deg=-angle)
        dt = self.f_dice.render(str(dc["d"]), True, INK)
        self.screen.blit(dt, dt.get_rect(center=(dx, dy)))
        dn = self.f_small.render(def_p["name"], True, dc_col)
        self.screen.blit(dn, dn.get_rect(center=(dx, dy + 42)))

        verdict = "The line breaks!" if dc["A"] > dc["D"] else "The line holds!"
        vt = self.f_btn_sm.render(verdict, True, INK)
        self.screen.blit(vt, vt.get_rect(center=(box.centerx, box.bottom - 20)))

    def _render_chat_drawer(self) -> None:
        if not self.chat_open or self.view != "game":
            return
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        drawer = pygame.Rect(0, 0, min(340, self.width - 40), self.height)
        pygame.draw.rect(self.screen, paper_col, drawer)
        pygame.draw.line(self.screen, INK, (drawer.right, 0), (drawer.right, drawer.bottom), 2)

        lbl = self.f_lbl.render("COUNCIL CHAT", True, INK2)
        self.screen.blit(lbl, (16, 18))
        self._draw_link(drawer.right - 40, 26, "close", ("toggle_chat", None))

        # Recipient selector
        to_lbl = self.f_lbl.render("SEND TO (click to switch)", True, INK2)
        self.screen.blit(to_lbl, (16, 52))
        to_name = "Everyone (global)"
        if self.chat_to != "all" and self.game:
            for p in self.game["ps"]:
                if p["id"] == self.chat_to:
                    to_name = f"Whisper: {p['name']}"
                    break
        to_rect = pygame.Rect(16, 74, drawer.width - 32, 32)
        pygame.draw.line(self.screen, INK, (to_rect.left, to_rect.bottom), (to_rect.right, to_rect.bottom), 2)
        tt = self.f_body.render(to_name, True, INK)
        self.screen.blit(tt, (to_rect.left + 4, to_rect.top + 4))
        self._hitboxes.append((to_rect, ("cycle_chat_to", None)))

        # Message list
        msg_area = pygame.Rect(16, 118, drawer.width - 32, self.height - 186)
        clip_prev = self.screen.get_clip()
        self.screen.set_clip(msg_area)
        lines_to_draw: List[Tuple[str, str]] = []
        for m in self.chat_msgs:
            tag = ""
            if m["to"] != "all":
                tag = " (whisper sent)" if m["f"] == self.me["id"] else " (whisper)"
            prefix = f"{m['n']}{tag}: "
            wrapped = _wrap_text(prefix + m["x"], self.f_small, msg_area.width - 6)
            for idx_w, wline in enumerate(wrapped):
                lines_to_draw.append((wline, "first" if idx_w == 0 else "cont"))

        max_vis = max(1, msg_area.height // 19)
        y = msg_area.top
        for line_txt, _ in lines_to_draw[-max_vis:]:
            s = self.f_small.render(line_txt, True, INK)
            self.screen.blit(s, (msg_area.left, y))
            y += 19
        self.screen.set_clip(clip_prev)

        # Input box
        cin_rect = pygame.Rect(16, self.height - 54, drawer.width - 32, 36)
        self._draw_text_input(cin_rect, self.chat_input, "Speak… (Enter)", "chat", centered=False, font=self.f_body)

    def _render_help_overlay(self) -> None:
        if not self.help_open:
            return
        dim = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        dim.fill((60, 40, 20, 140))
        self.screen.blit(dim, (0, 0))

        sheet = pygame.Rect(self.width // 2 - 290, self.height // 2 - 210, 580, 420)
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        pygame.draw.rect(self.screen, paper_col, sheet)
        pygame.draw.rect(self.screen, INK, sheet, 2)

        h2 = self.f_h2.render("How to Play", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(sheet.centerx, sheet.top + 38)))

        paragraphs = [
            "Click one of your armies, then a neighbouring square: empty land is claimed, your own square is marched to, an enemy square is attacked.",
            "Each turn you gain energy: 4 + floor(sqrt(lands)) + floor(forests / 2), max 14. March 1, claim 2 (forest +1, mountain +2), attack 3, muster 3, fortify 2.",
            "Battles: both sides roll a d20 and add troops × 3, terrain (+2 forest, +4 mountain) and forts (+3 each). Water and walls cannot be crossed.",
            "One realm left standing wins, or the most land after round 25.",
            "Keys: E end turn · M music · C chat · H help · Esc clear · F full screen.",
        ]
        y = sheet.top + 78
        for idx_p, para in enumerate(paragraphs):
            font = self.f_body_i if idx_p == len(paragraphs) - 1 else self.f_body
            for line in _wrap_text(para, font, sheet.width - 48):
                s = font.render(line, True, INK)
                self.screen.blit(s, (sheet.left + 24, y))
                y += 22
            y += 10

        self._draw_button(
            pygame.Rect(sheet.centerx - 80, sheet.bottom - 56, 160, 38),
            "Close",
            ("close_help", None),
            small=True,
        )

    def _render_victory_overlay(self) -> None:
        if self.view != "game" or not self.game or self.game.get("over") is None:
            return
        g = self.game
        dim = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        dim.fill((60, 40, 20, 145))
        self.screen.blit(dim, (0, 0))

        sheet = pygame.Rect(self.width // 2 - 270, self.height // 2 - 210, 540, 420)
        paper_col = TONES.get(str(self.settings.get("tone", "Parchment")), TONES["Parchment"])
        pygame.draw.rect(self.screen, paper_col, sheet)
        pygame.draw.rect(self.screen, INK, sheet, 2)

        h2 = self.f_h2.render("The War Is Won", True, INK)
        self.screen.blit(h2, h2.get_rect(center=(sheet.centerx, sheet.top + 38)))

        winner_name = g["ps"][g["over"]]["name"]
        sub = self.f_body_i.render(
            f"{winner_name} rules the realm after {min(g['round'], rules.MAX_ROUNDS)} rounds.",
            True,
            INK2,
        )
        self.screen.blit(sub, sub.get_rect(center=(sheet.centerx, sheet.top + 76)))

        rows = []
        for i, p in enumerate(g["ps"]):
            owned = [c for c in g["cells"] if c["o"] == i]
            rows.append((len(owned), sum(c["u"] for c in owned), i, p))
        rows.sort(key=lambda r: r[0], reverse=True)

        y = sheet.top + 106
        for lands, troops, idx_p, p in rows:
            rrect = pygame.Rect(sheet.left + 28, y, sheet.width - 56, 46)
            pygame.draw.rect(self.screen, INK, rrect, 2)
            pcol = PLAYER_COLORS[idx_p]
            draw_icon(self.screen, "crown" if idx_p == g["over"] else "helm", rrect.left + 22, rrect.centery, 20, pcol)
            nt = self.f_body.render(p["name"], True, pcol)
            self.screen.blit(nt, (rrect.left + 42, rrect.centery - nt.get_height() // 2))
            st = self.f_body.render(f"{lands} lands · {troops} troops", True, INK)
            self.screen.blit(st, (rrect.right - st.get_width() - 14, rrect.centery - st.get_height() // 2))
            y += 56

        self._draw_button(
            pygame.Rect(sheet.centerx - 185, sheet.bottom - 58, 165, 40),
            "Rematch",
            ("rematch", None),
            small=True,
            disabled=not self.is_host(),
        )
        self._draw_button(
            pygame.Rect(sheet.centerx + 20, sheet.bottom - 58, 165, 40),
            "Back to menu",
            ("leave", None),
            small=True,
        )

    # ------------------------------------------------------------------
    # Event Handling
    # ------------------------------------------------------------------

    def _update_slider_from_mouse(self, slider_name: str, mx: int) -> None:
        rect = self._slider_rects.get(slider_name)
        if not rect:
            return
        val = int(round(max(0.0, min(1.0, (mx - rect.left) / max(1, rect.width))) * 100))
        if slider_name == "grain":
            self.settings["grain"] = val
            self._bg_key = None
        elif slider_name == "vol":
            self.settings["vol"] = val
            self.audio.set_volume(val)
        self.db.save_settings(self.settings)

    def _handle_action(self, action: Tuple[str, Any]) -> None:
        kind, payload = action
        if kind == "go":
            self.go(payload)
        elif kind == "quit_app":
            self.running = False
        elif kind == "fullscreen":
            self.toggle_fullscreen()
        elif kind == "mute":
            self.audio.toggle_mute()
        elif kind == "help":
            self.help_open = not self.help_open
        elif kind == "close_help":
            self.help_open = False
        elif kind == "toggle_chat":
            self.chat_open = not self.chat_open
            if self.chat_open:
                self.active_input = "chat"
                self._sync_from_db(force=True)
            else:
                self.active_input = None
        elif kind == "cycle_chat_to":
            if self.game:
                humans = ["all"] + [
                    p["id"] for p in self.game["ps"] if not p.get("ai") and p["id"] != self.me["id"]
                ]
                idx = (humans.index(self.chat_to) + 1) % len(humans) if self.chat_to in humans else 0
                self.chat_to = humans[idx]
        elif kind == "focus":
            self.active_input = payload
        elif kind == "name_next":
            v = self.name_input.strip()
            if not v:
                self.name_err = "Every commander needs a name."
            else:
                self.name_err = ""
                self.me["name"] = v
                self.go(payload)
        elif kind == "set_count":
            self.create_count = payload
        elif kind == "set_style":
            self.create_style = payload
        elif kind == "set_iq":
            self.create_iq = payload
        elif kind == "set_map":
            self.create_map = payload
        elif kind == "create_match":
            self._create_match()
        elif kind == "join_match":
            self._join_match()
        elif kind == "copy_code":
            if _copy_to_clipboard(payload):
                self.copy_feedback_until = time.time() + 1.5
        elif kind == "start_game":
            self._start_game()
        elif kind == "rematch":
            if self.is_host():
                self._start_game()
        elif kind == "leave":
            self._leave_match()
        elif kind == "cell":
            self._click_board_cell(payload)
        elif kind == "self_act":
            self._do_self_action(payload)
        elif kind == "end_turn":
            self._do_end_turn()
        elif kind == "oracle":
            self.oracle_hint = {"a": payload["a"], "b": payload.get("b")}
            self.selected_cell = payload["a"]
        elif kind == "set_tone":
            self.settings["tone"] = payload
            self._bg_key = None
            self.db.save_settings(self.settings)
        elif kind == "set_still":
            self.settings["still"] = payload
            self.db.save_settings(self.settings)
        elif kind == "set_tl":
            self.settings["tl"] = payload
            self.db.save_settings(self.settings)
        elif kind == "set_pace":
            self.settings["pace"] = payload
            self.db.save_settings(self.settings)
        elif kind == "slider":
            self._dragging_slider = payload
            self._update_slider_from_mouse(payload, pygame.mouse.get_pos()[0])

    def _handle_key(self, event: pygame.event.Event) -> None:
        # Text input mode
        if self.active_input is not None:
            if event.key == pygame.K_ESCAPE:
                self.active_input = None
                return
            if event.key == pygame.K_RETURN:
                if self.active_input == "name":
                    self._handle_action(("name_next", "create"))
                elif self.active_input == "join":
                    self._join_match()
                elif self.active_input == "chat":
                    self._post_chat_input()
                return
            if event.key == pygame.K_BACKSPACE:
                if self.active_input == "name":
                    self.name_input = self.name_input[:-1]
                elif self.active_input == "join":
                    raw = self.join_input.replace("-", "")[:-1]
                    self.join_input = format_code(raw)
                elif self.active_input == "chat":
                    self.chat_input = self.chat_input[:-1]
                return
            ch = event.unicode
            if ch and ch.isprintable():
                if self.active_input == "name" and len(self.name_input) < 16:
                    self.name_input += ch
                elif self.active_input == "join":
                    raw = (self.join_input.replace("-", "") + ch.upper())
                    raw = "".join(c for c in raw if c.isalnum())[:6]
                    self.join_input = format_code(raw)
                elif self.active_input == "chat" and len(self.chat_input) < 200:
                    self.chat_input += ch
            return

        # Global hotkeys
        if event.key == pygame.K_f:
            self.toggle_fullscreen()
        elif event.key == pygame.K_m:
            self.audio.toggle_mute()
        elif event.key == pygame.K_h:
            self.help_open = not self.help_open
        elif event.key == pygame.K_c and self.view == "game":
            self._handle_action(("toggle_chat", None))
        elif event.key == pygame.K_e and self.view == "game":
            self._do_end_turn()
        elif event.key == pygame.K_ESCAPE:
            self.selected_cell = None
            self.oracle_hint = None
            self.help_open = False
            self.chat_open = False

    # ------------------------------------------------------------------
    # Main Loop
    # ------------------------------------------------------------------

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.width = max(960, event.w)
                    self.height = max(700, event.h)
                    self.screen = pygame.display.set_mode(
                        (self.width, self.height), pygame.RESIZABLE
                    )
                    self._bg_key = None
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.audio.start()
                    pos = event.pos
                    clicked_any = False
                    # Reverse iterate so top-most overlays intercept clicks first
                    for rect, action in reversed(self._hitboxes):
                        if rect.collidepoint(pos):
                            self._handle_action(action)
                            clicked_any = True
                            break
                    if not clicked_any:
                        self.active_input = None
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self._dragging_slider = None
                elif event.type == pygame.MOUSEMOTION and self._dragging_slider:
                    self._update_slider_from_mouse(self._dragging_slider, event.pos[0])
                elif event.type == pygame.KEYDOWN:
                    self._handle_key(event)

            # Background SQL polling, AI stepping, and turn timer expiration
            self._sync_from_db()
            if self.view == "game" and self.game and self.game.get("over") is None:
                if self._next_ai_at > 0.0 and time.time() >= self._next_ai_at:
                    self._step_ai()
                else:
                    p = self.game["ps"][self.game["turn"]]
                    tl = int(self.settings.get("tl", 75))
                    left = tl - int(time.time() - float(self.game.get("ts", time.time())))
                    if left <= 0 and not p.get("ai") and self.game["turn"] == self.my_idx():
                        self._do_end_turn()

            # Render frame
            self._hitboxes.clear()
            self.screen.blit(self._get_parchment_bg(), (0, 0))

            if self.view == "menu":
                self._render_menu()
            elif self.view == "name":
                self._render_name()
            elif self.view == "create":
                self._render_create()
            elif self.view == "join":
                self._render_join()
            elif self.view == "lobby":
                self._render_lobby()
            elif self.view == "game":
                self._render_game()
            elif self.view == "settings":
                self._render_settings()
            elif self.view == "bye":
                self._render_bye()

            # Always-visible top-left Mute & Help buttons + top-right Fullscreen toggle
            self._draw_icon_box(
                pygame.Rect(14, 10, 40, 40),
                "horn_off" if self.audio.muted else "horn",
                ("mute", None),
            )
            self._draw_icon_box(pygame.Rect(64, 10, 40, 40), "book", ("help", None))
            fs_rect = pygame.Rect(self.width - 46, 10, 36, 36)
            fs_txt = self.f_btn.render("⛶", True, INK2)
            self.screen.blit(fs_txt, fs_txt.get_rect(center=fs_rect.center))
            self._hitboxes.append((fs_rect, ("fullscreen", None)))

            # Overlays drawn on top (order matters for click interception)
            self._render_dice_overlay()
            self._render_chat_drawer()
            self._render_victory_overlay()
            self._render_help_overlay()

            pygame.display.flip()
            self.clock.tick(60)

        self.audio.stop()
        pygame.quit()
