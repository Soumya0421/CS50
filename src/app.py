import time
import uuid
from typing import Any, Dict, List, Tuple

import pygame

from audio import MusicPlayer
from db import GameDatabase
from game_controller import GameController
from game_view import render_game
from oracle import Oracle
from overlays import (
    render_chat_drawer,
    render_dice_overlay,
    render_help_overlay,
    render_victory_overlay,
)
from screens import (
    render_bye,
    render_create,
    render_join,
    render_lobby,
    render_menu,
    render_name,
    render_settings,
)
from theme import INK2, ParchmentBackground
from ui_widgets import UIWidgets

# Default player hints
DEFAULT_PLAYER_HINTS = [
    "1 human, 3 AI",
    "2 humans, 2 AI",
    "3 humans, 1 AI",
    "4 humans, no AI",
]

class TerritoryWarsApp:
    """Top-level Pygame application coordinating views, state, and the main loop."""

    def __init__(self, db: GameDatabase) -> None:
        self.db = db

        # Load configuration from SQLite
        self.config = self.db.load_config()
        self.width = self.config["width"]
        self.height = self.config["height"]
        self.fullscreen = bool(self.config.get("fullscreen", False))
        self.player_hints: List[str] = self.config.get("player_hints", DEFAULT_PLAYER_HINTS)

        # Pygame initialization
        pygame.init()
        pygame.display.set_caption(self.config.get("title", "Territory Wars"))
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Fonts
        font_family = self.config.get("font_family", "georgia")
        for name, (size, bold, italic) in self.config["font"].items():
            font = pygame.font.SysFont(font_family, size, bold=bold, italic=italic)
            setattr(self, name, font)

        # Settings & audio
        self.settings = self.db.load_settings()
        self.audio = MusicPlayer(volume_pct=int(self.settings.get("vol", 60)))

        # Cached background & UI/controller helpers
        self.bg = ParchmentBackground()
        self.ui = UIWidgets(self)
        self.controller = GameController(self)

        # Identity & navigation
        self.me: Dict[str, str] = {"id": uuid.uuid4().hex[:10], "name": ""}
        self.view: str = "menu"

        # Screen inputs & errors
        screen_state = {
            "name_input": "",
            "name_err": "",
            "create_count": 4,
            "create_style": "Mixed",
            "create_iq": 2,
            "create_map": "Random",
            "create_err": "",
            "join_input": "",
            "join_err": "",
            "active_input": None,
        }
        for name, value in screen_state.items():
            setattr(self, name, value)

        # Match & game state
        self.oracle = Oracle()
        match_state = {
            "cur_code": None,
            "match_data": None,
            "game": None,
            "selected_cell": None,
            "oracle_hint": None,
            "note_text": "",
        }
        for name, value in match_state.items():
            setattr(self, name, value)

        # Overlays & animations
        overlay_state = {
            "help_open": False,
            "chat_open": False,
            "chat_input": "",
            "chat_to": "all",
            "chat_msgs": [],
            "copy_feedback_until": 0.0,
            "shown_dice_id": "",
            "dice_popup": None,
            "dice_started_at": 0.0,
        }
        for name, value in overlay_state.items():
            setattr(self, name, value)

        # Timers for SQL polling & AI pacing
        timer_state = {
            "_last_poll": 0.0,
            "_next_ai_at": 0.0,
            "_dragging_slider": None,
        }
        for name, value in timer_state.items():
            setattr(self, name, value)

        # Per-frame interactive hitboxes populated during render
        self._hitboxes: List[Tuple[pygame.Rect, Any]] = []
        self._board_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self._cell_size: int = 40
        self._slider_rects: Dict[str, pygame.Rect] = {}

    def my_idx(self) -> int:
        """Return the index of current player in the game state."""
        if not self.game:
            return -1
        for i, p in enumerate(self.game["ps"]):
            if p["id"] == self.me["id"]:
                return i
        return -1

    def is_host(self) -> bool:
        """Return True if the current player is the host of the match."""
        return bool(self.match_data and self.match_data.get("host") == self.me["id"])

    def go(self, view_name: str) -> None:
        """Switch to a different view."""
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
        """Toggle fullscreen mode."""
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            default_w = self.config.get("width", 1200)
            default_h = self.config.get("height", 820)
            self.screen = pygame.display.set_mode((default_w, default_h), pygame.RESIZABLE)
        self.width, self.height = self.screen.get_size()
        self.bg.invalidate()

    def run(self) -> None:
        """Execute the main Pygame event, update, and render loop."""
        min_w = self.config.get("min_width", 960)
        min_h = self.config.get("min_height", 700)
        fps = self.config.get("fps", 60)
        views = {
            "menu": render_menu,
            "name": render_name,
            "create": render_create,
            "join": render_join,
            "lobby": render_lobby,
            "game": render_game,
            "settings": render_settings,
            "bye": render_bye,
        }

        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.width = max(min_w, event.w)
                    self.height = max(min_h, event.h)
                    self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
                    self.bg.invalidate()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.audio.start()
                    pos = event.pos
                    clicked_any = False
                    for rect, action in reversed(self._hitboxes):
                        if rect.collidepoint(pos):
                            self.controller.handle_action(action)
                            clicked_any = True
                            break
                    if not clicked_any:
                        self.active_input = None
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self._dragging_slider = None
                elif event.type == pygame.MOUSEMOTION and self._dragging_slider:
                    self.controller.update_slider_from_mouse(self._dragging_slider, event.pos[0])
                elif event.type == pygame.KEYDOWN:
                    self.controller.handle_key(event)

            # Background SQL polling, AI stepping, and turn timer expiration
            self.controller.sync_from_db()
            if self.view == "game" and self.game and self.game.get("over") is None:
                if self._next_ai_at > 0.0 and time.time() >= self._next_ai_at:
                    self.controller.step_ai()
                else:
                    p = self.game["ps"][self.game["turn"]]
                    tl = int(self.settings.get("tl", 75))
                    left = tl - int(time.time() - float(self.game.get("ts", time.time())))
                    if left <= 0 and not p.get("ai") and self.game["turn"] == self.my_idx():
                        self.controller.do_end_turn()

            # Render frame
            self._hitboxes.clear()
            tone = str(self.settings.get("tone", "Parchment"))
            grain = int(self.settings.get("grain", 50))
            self.screen.blit(self.bg.get(self.width, self.height, tone, grain), (0, 0))
            render_fn = views.get(self.view)
            if render_fn: render_fn(self)

            # Top-left Mute & Help buttons + top-right Fullscreen toggle
            self.ui.draw_icon_box(
                pygame.Rect(14, 10, 40, 40),
                "horn_off" if self.audio.muted else "horn",
                ("mute", None),
            )
            self.ui.draw_icon_box(pygame.Rect(64, 10, 40, 40), "book", ("help", None))
            fs_rect = pygame.Rect(self.width - 46, 10, 36, 36)
            fs_txt = self.f_btn.render("⛶", True, INK2)
            self.screen.blit(fs_txt, fs_txt.get_rect(center=fs_rect.center))
            self._hitboxes.append((fs_rect, ("fullscreen", None)))

            # Overlays
            render_dice_overlay(self)
            render_chat_drawer(self)
            render_victory_overlay(self)
            render_help_overlay(self)

            pygame.display.flip()
            self.clock.tick(fps)

        self.audio.stop()
        pygame.quit()