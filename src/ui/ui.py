import json, random, time, uuid, pygame
import ai as tw_ai
import game_rules as rules
from db import format_code
from icons import draw_icon
from oracle import Oracle
from ui_config import DEFAULT_CONFIG
from ui_utils import ParchmentRenderer, copy_to_clipboard, load_georgia_font
from ui_components import Button, ButtonStyle, IconBox, IconBoxStyle, Link, LinkStyle, Panel, PanelStyle, SegmentedControl, SegmentStyle, Slider, SliderStyle, TextInput, TextInputStyle
from page_menu import render_bye, render_menu
from page_setup import render_create, render_join, render_name
from page_lobby import render_lobby
from page_game import render_game
from page_settings import render_settings
from page_overlays import render_chat_drawer, render_dice_overlay, render_help_overlay, render_victory_overlay
from audio import MusicPlayer

class TerritoryWarsApp:
    def __init__(self, db, config=DEFAULT_CONFIG):
        self.db, self.config = db, config
        w, p, f = config.window, config.palette, config.fonts
        self.width, self.height, self.fullscreen = max(w.min_width, w.width), max(w.min_height, w.height), w.fullscreen
        self.palette, self.TONES, self.INK, self.INK2, self.CRIMSON, self.GOLD = p, p.tones, p.ink, p.ink_secondary, p.crimson, p.gold
        self.PLAYER_COLORS, self.TERRAIN_FILLS, self.ACTION_OUTLINE_COLORS, self.PLAYER_HINTS = p.player_colors, p.terrain_fills, p.action_outline_colors, p.player_hints
        pygame.init()
        pygame.display.set_caption(w.title)
        flags = pygame.FULLSCREEN if self.fullscreen else (pygame.RESIZABLE if w.resizable else 0)
        self.screen, self.clock, self.running = pygame.display.set_mode((self.width, self.height), flags), pygame.time.Clock(), True
        self.f_h1, self.f_h2, self.f_sub = load_georgia_font(f.heading), load_georgia_font(f.subheading), load_georgia_font(f.subtitle, italic=True)
        self.f_btn, self.f_btn_sm, self.f_lbl = load_georgia_font(f.button), load_georgia_font(f.small_button), load_georgia_font(f.label, bold=True)
        self.f_body, self.f_body_i = load_georgia_font(f.body), load_georgia_font(f.italic_body, italic=True)
        self.f_small, self.f_small_b = load_georgia_font(f.small), load_georgia_font(f.small_bold, bold=True)
        self.f_code, self.f_num, self.f_dice = load_georgia_font(f.code, bold=True), load_georgia_font(f.number), load_georgia_font(f.dice, bold=True)
        self.settings = self.db.load_settings()
        self.audio = MusicPlayer(volume_pct=int(self.settings.get("vol", 60)))
        self.parchment = ParchmentRenderer(self.TONES)
        self.button = Button(ButtonStyle(foreground=self.INK, hover_background=self.INK, hover_foreground=self.TONES["Parchment"], disabled_foreground=self.INK2))
        self.panel = Panel(PanelStyle(fill_color=p.sheet_fill, shadow_color=(*self.INK, 42), border_color=self.INK))
        self.link = Link(LinkStyle(foreground=self.INK2, hover_foreground=self.CRIMSON))
        self.icon_box = IconBox(IconBoxStyle(foreground=self.INK, border_color=self.INK, shadow_color=(*self.INK, 48)))
        self.text_input = TextInput(TextInputStyle(foreground=self.INK, placeholder_color=p.placeholder, underline_color=self.INK, focus_color=self.CRIMSON))
        self.segments = SegmentedControl(SegmentStyle(foreground=self.INK, border_color=self.INK, selected_background=self.INK))
        self.slider = Slider(SliderStyle(track_color=self.INK2, fill_color=self.INK, knob_color=self.INK))
        self.me, self.view = {"id": uuid.uuid4().hex[:10], "name": ""}, "menu"
        self.name_input, self.name_err, self.create_count, self.create_style, self.create_iq, self.create_map, self.create_err = "", "", 4, "Mixed", 2, "Random", ""
        self.join_input, self.join_err, self.active_input = "", "", None
        self.cur_code, self.match_data, self.game, self.selected_cell, self.oracle_hint, self.note_text, self.oracle = None, None, None, None, None, "", Oracle()
        self.help_open, self.chat_open, self.chat_input, self.chat_to, self.chat_msgs, self.copy_feedback_until = False, False, "", "all", [], 0.0
        self.shown_dice_id, self.dice_popup, self.dice_started_at = "", None, 0.0
        self._last_poll, self._next_ai_at, self._dragging_slider = 0.0, 0.0, None
        self._hitboxes, self._board_rect, self._cell_size, self._slider_rects = [], pygame.Rect(0, 0, 0, 0), 40, {}
        self._pages = {"menu": render_menu, "name": render_name, "create": render_create, "join": render_join, "lobby": render_lobby, "game": render_game, "settings": render_settings, "bye": render_bye}

    def _paper_color(self):
        return self.TONES.get(str(self.settings.get("tone", "Parchment")), self.TONES["Parchment"])

    def my_idx(self):
        return next((i for i, p in enumerate(self.game["ps"]) if p["id"] == self.me["id"]), -1) if self.game else -1

    def is_host(self):
        return bool(self.match_data and self.match_data.get("host") == self.me["id"])

    def go(self, view_name):
        self.view, self.active_input = view_name, ("name" if view_name == "name" else ("join" if view_name == "join" else None))
        if view_name != "game": self.chat_open, self.help_open = False, False

    def toggle_fullscreen(self):
        self.fullscreen, w = not self.fullscreen, self.config.window
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if self.fullscreen else pygame.display.set_mode((w.width, w.height), pygame.RESIZABLE if w.resizable else 0)
        self.width, self.height = self.screen.get_size()
        self.parchment.invalidate()

    def _create_match(self):
        self.create_err = ""
        try:
            self._open_lobby(self.db.create_match(size=self.create_count, host_id=self.me["id"], host_name=self.me["name"], style=self.create_style, iq=self.create_iq, map_type=self.create_map))
        except Exception:
            self.create_err = "The couriers could not deliver your match. Try again."

    def _join_match(self):
        self.join_err = ""
        ok, err = self.db.join_match(self.join_input, self.me["id"], self.me["name"])
        if not ok: self.join_err = err; return
        self._open_lobby(self.join_input.replace("-", "").upper().strip())

    def _open_lobby(self, code):
        self.cur_code, self.match_data, self.chat_msgs, self.chat_to = code, self.db.get_match(code), [], "all"
        self.go("lobby"); self._sync_from_db(force=True)

    def _leave_match(self):
        if self.cur_code: self.db.leave_match(self.cur_code, self.me["id"])
        self.cur_code, self.match_data, self.game, self.selected_cell, self.oracle_hint, self.note_text, self.dice_popup, self.help_open, self.chat_open = None, None, None, None, None, "", None, False, False
        self.go("menu")

    def _start_game(self):
        if not self.cur_code or not self.match_data: return
        salt = str(int(time.time() * 1000)) if self.match_data.get("g") else ""
        self.game, self.selected_cell, self.oracle_hint, self.note_text = rules.new_game(self.match_data, self.cur_code, rematch_salt=salt), None, None, ""
        self.oracle.reset(); self.db.start_match(self.cur_code, self.game)
        self.match_data = self.db.get_match(self.cur_code)
        self.go("game"); self._schedule_ai_if_needed()

    def _persist_game(self):
        if self.cur_code and self.game: self.db.save_game_state(self.cur_code, self.game)

    def _schedule_ai_if_needed(self):
        if self.game and self.game.get("over") is None and self.game["ps"][self.game["turn"]].get("ai") and self.is_host():
            self._next_ai_at = time.time() + max(self.config.timing.ai_minimum_delay, int(self.settings.get("pace", self.config.timing.default_ai_pace)) / 1000.0)
        else:
            self._next_ai_at = 0.0

    def _step_ai(self):
        if not self.game or self.game.get("over") is not None or not self.is_host(): self._next_ai_at = 0.0; return
        turn_idx, player = self.game["turn"], self.game["ps"][self.game["turn"]]
        if not player.get("ai"): self._next_ai_at = 0.0; return
        chosen = tw_ai.choose_action(self.game, turn_idx, rules.legal_actions(self.game, turn_idx), player)
        if chosen is None: rules.end_turn(self.game)
        else:
            rules.apply_action(self.game, chosen)
            if chosen["k"] == "attack" and random.random() < 0.25 and self.cur_code: self.db.post_chat(self.cur_code, player["id"], player["name"], "all", tw_ai.random_taunt())
        self._persist_game(); self._check_dice_popup(); self._schedule_ai_if_needed()

    def _sync_from_db(self, force=False):
        if not self.cur_code or self.view not in ("lobby", "game"): return
        now = time.time()
        if not force and (now - self._last_poll) < self.config.timing.database_poll: return
        self._last_poll, data = now, self.db.get_match(self.cur_code)
        if not data: return
        self.match_data = data
        if data["started"]:
            if self.view == "lobby": self.go("game")
            if data.get("g"):
                remote = json.loads(data["g"])
                if self.game is None or self.game["id"] != remote["id"] or remote["v"] > self.game["v"]:
                    self.game, self.selected_cell, self.oracle_hint = remote, None, None
                    self._check_dice_popup()
                    if self._next_ai_at == 0.0: self._schedule_ai_if_needed()
        if self.view == "game": self.chat_msgs = self.db.get_chat(self.cur_code, self.me["id"])

    def _check_dice_popup(self):
        dc = self.game.get("dice") if self.game else None
        if dc and dc.get("id") and dc["id"] != self.shown_dice_id: self.shown_dice_id, self.dice_popup, self.dice_started_at = dc["id"], dc, time.time()

    def _do_self_action(self, kind):
        if not self.game or self.selected_cell is None: return
        m = self.my_idx()
        if self.game["over"] is not None or self.game["turn"] != m: return
        if not any(a["k"] == kind and a["a"] == self.selected_cell for a in rules.legal_actions(self.game, m)): return
        self.oracle_hint, self.note_text = None, ""
        rules.apply_action(self.game, {"k": kind, "a": self.selected_cell}); self._persist_game(); self._check_dice_popup()

    def _do_end_turn(self):
        if not self.game or self.game["over"] is not None or self.game["turn"] != self.my_idx(): return
        rules.end_turn(self.game); self.selected_cell, self.oracle_hint, self.note_text = None, None, ""
        self._persist_game(); self._schedule_ai_if_needed()

    def _click_board_cell(self, idx):
        if not self.game or self.game["over"] is not None or self.game["turn"] != self.my_idx(): return
        m, cell, self.note_text, self.oracle_hint = self.my_idx(), self.game["cells"][idx], "", None
        if idx == self.selected_cell: self.selected_cell = None; return
        if self.selected_cell is None: self.selected_cell = idx if cell["o"] == m else None; return
        sr, sc = divmod(self.selected_cell, rules.GRID_SIZE)
        if cell["o"] == m and not any(nr * rules.GRID_SIZE + nc == idx for nr, nc in rules.neighbors(sr, sc)): self.selected_cell = idx; return
        kind = "claim" if cell["o"] == -1 else ("move" if cell["o"] == m else "attack")
        if cell["t"] >= 3 or not any(a["k"] == kind and a["a"] == self.selected_cell and a.get("b") == idx for a in rules.legal_actions(self.game, m)):
            self.note_text = "Not possible — check energy and your troops."; return
        rules.apply_action(self.game, {"k": kind, "a": self.selected_cell, "b": idx})
        if self.game["cells"][self.selected_cell]["o"] != m or self.game["cells"][self.selected_cell]["u"] < 2: self.selected_cell = None
        self._persist_game(); self._check_dice_popup()

    def _post_chat_input(self):
        msg = self.chat_input.strip()
        if not msg or not self.cur_code: return
        self.db.post_chat(self.cur_code, self.me["id"], self.me["name"] or "Commander", self.chat_to, msg)
        self.chat_input, self.chat_msgs = "", self.db.get_chat(self.cur_code, self.me["id"])

    def _draw_sheet(self, rect):
        self.panel.draw(self.screen, rect)

    def _draw_button(self, rect, label, action, small=False, disabled=False, icon_name=None):
        self.button.draw(self.screen, rect, label, self.f_btn_sm if small else self.f_btn, hovered=(not disabled and rect.collidepoint(pygame.mouse.get_pos())), hover_foreground=self._paper_color(), disabled=disabled, icon_name=icon_name, icon_drawer=draw_icon)
        if not disabled: self._hitboxes.append((rect, action))

    def _draw_link(self, cx, cy, label, action):
        rect = self.link.draw(self.screen, cx, cy, label, self.f_body_i, mouse_pos=pygame.mouse.get_pos())
        self._hitboxes.append((rect, action)); return rect

    def _draw_icon_box(self, rect, icon_name, action):
        self.icon_box.draw(self.screen, rect, icon_name, draw_icon, paper_color=self._paper_color(), hovered=rect.collidepoint(pygame.mouse.get_pos()))
        self._hitboxes.append((rect, action))

    def _draw_text_input(self, rect, value, placeholder, input_id, centered=True, font=None):
        self.text_input.draw(self.screen, rect, value, placeholder, font or self.f_btn, focused=(self.active_input == input_id), centered=centered)
        self._hitboxes.append((rect, ("focus", input_id)))

    def _draw_segments(self, cx, y, options, current_val, tag):
        next_y, rects = self.segments.draw(self.screen, cx, y, options, current_val, self.f_body, paper_color=self._paper_color())
        for rect, val in rects: self._hitboxes.append((rect, (tag, val)))
        return next_y

    def _draw_slider(self, cx, y, width, value, name):
        next_y, rect = self.slider.draw(self.screen, cx, y, width, value)
        self._slider_rects[name] = rect; self._hitboxes.append((rect.inflate(16, 12), ("slider", name)))
        return next_y

    def _update_slider_from_mouse(self, slider_name, mx):
        rect = self._slider_rects.get(slider_name)
        if not rect: return
        val = int(round(max(0.0, min(1.0, (mx - rect.left) / max(1, rect.width))) * 100))
        if slider_name == "grain": self.settings["grain"] = val; self.parchment.invalidate()
        elif slider_name == "vol": self.settings["vol"] = val; self.audio.set_volume(val)
        self.db.save_settings(self.settings)

    def _handle_action(self, action):
        kind, payload = action
        if kind == "go": self.go(payload)
        elif kind == "quit_app": self.running = False
        elif kind == "fullscreen": self.toggle_fullscreen()
        elif kind == "mute": self.audio.toggle_mute()
        elif kind == "help": self.help_open = not self.help_open
        elif kind == "close_help": self.help_open = False
        elif kind == "toggle_chat":
            self.chat_open = not self.chat_open
            if self.chat_open: self.active_input = "chat"; self._sync_from_db(force=True)
            else: self.active_input = None
        elif kind == "cycle_chat_to" and self.game:
            humans = ["all"] + [p["id"] for p in self.game["ps"] if not p.get("ai") and p["id"] != self.me["id"]]
            self.chat_to = humans[(humans.index(self.chat_to) + 1) % len(humans)] if self.chat_to in humans else humans[0]
        elif kind == "focus": self.active_input = payload
        elif kind == "name_next":
            v = self.name_input.strip()
            if not v: self.name_err = "Every commander needs a name."
            else: self.name_err, self.me["name"] = "", v; self.go(payload)
        elif kind == "set_count": self.create_count = payload
        elif kind == "set_style": self.create_style = payload
        elif kind == "set_iq": self.create_iq = payload
        elif kind == "set_map": self.create_map = payload
        elif kind == "create_match": self._create_match()
        elif kind == "join_match": self._join_match()
        elif kind == "copy_code":
            if copy_to_clipboard(payload): self.copy_feedback_until = time.time() + self.config.timing.copy_feedback
        elif kind == "start_game": self._start_game()
        elif kind == "rematch" and self.is_host(): self._start_game()
        elif kind == "leave": self._leave_match()
        elif kind == "cell": self._click_board_cell(payload)
        elif kind == "self_act": self._do_self_action(payload)
        elif kind == "end_turn": self._do_end_turn()
        elif kind == "oracle": self.oracle_hint, self.selected_cell = {"a": payload["a"], "b": payload.get("b")}, payload["a"]
        elif kind == "set_tone": self.settings["tone"] = payload; self.parchment.invalidate(); self.db.save_settings(self.settings)
        elif kind in ("set_still", "set_tl", "set_pace"): self.settings[kind[4:]] = payload; self.db.save_settings(self.settings)
        elif kind == "slider": self._dragging_slider = payload; self._update_slider_from_mouse(payload, pygame.mouse.get_pos()[0])

    def _handle_key(self, event):
        if self.active_input is not None:
            if event.key == pygame.K_ESCAPE: self.active_input = None; return
            if event.key == pygame.K_RETURN:
                if self.active_input == "name": self._handle_action(("name_next", "create"))
                elif self.active_input == "join": self._join_match()
                elif self.active_input == "chat": self._post_chat_input()
                return
            if event.key == pygame.K_BACKSPACE:
                if self.active_input == "name": self.name_input = self.name_input[:-1]
                elif self.active_input == "join": self.join_input = format_code(self.join_input.replace("-", "")[:-1])
                elif self.active_input == "chat": self.chat_input = self.chat_input[:-1]
                return
            ch = event.unicode
            if ch and ch.isprintable():
                if self.active_input == "name" and len(self.name_input) < 16: self.name_input += ch
                elif self.active_input == "join": self.join_input = format_code("".join(c for c in (self.join_input.replace("-", "") + ch.upper()) if c.isalnum())[:6])
                elif self.active_input == "chat" and len(self.chat_input) < 200: self.chat_input += ch
            return
        if event.key == pygame.K_f: self.toggle_fullscreen()
        elif event.key == pygame.K_m: self.audio.toggle_mute()
        elif event.key == pygame.K_h: self.help_open = not self.help_open
        elif event.key == pygame.K_c and self.view == "game": self._handle_action(("toggle_chat", None))
        elif event.key == pygame.K_e and self.view == "game": self._do_end_turn()
        elif event.key == pygame.K_ESCAPE: self.selected_cell, self.oracle_hint, self.help_open, self.chat_open = None, None, False, False

    def run(self):
        w, bs = self.config.window, self.config.layout.icon_box_size
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: self.running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.width, self.height = max(w.min_width, event.w), max(w.min_height, event.h)
                    self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE); self.parchment.invalidate()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.audio.start(); clicked = False
                    for rect, action in reversed(self._hitboxes):
                        if rect.collidepoint(event.pos): self._handle_action(action); clicked = True; break
                    if not clicked: self.active_input = None
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1: self._dragging_slider = None
                elif event.type == pygame.MOUSEMOTION and self._dragging_slider: self._update_slider_from_mouse(self._dragging_slider, event.pos[0])
                elif event.type == pygame.KEYDOWN: self._handle_key(event)
            self._sync_from_db()
            if self.view == "game" and self.game and self.game.get("over") is None:
                if self._next_ai_at > 0.0 and time.time() >= self._next_ai_at: self._step_ai()
                else:
                    p, tl = self.game["ps"][self.game["turn"]], int(self.settings.get("tl", self.config.timing.default_turn_limit))
                    if tl - int(time.time() - float(self.game.get("ts", time.time()))) <= 0 and not p.get("ai") and self.game["turn"] == self.my_idx(): self._do_end_turn()
            self._hitboxes.clear()
            self.screen.blit(self.parchment.get(self.width, self.height, str(self.settings.get("tone", "Parchment")), int(self.settings.get("grain", 50))), (0, 0))
            if self.view in self._pages: self._pages[self.view](self)
            self._draw_icon_box(pygame.Rect(14, 10, bs, bs), "horn_off" if self.audio.muted else "horn", ("mute", None))
            self._draw_icon_box(pygame.Rect(64, 10, bs, bs), "book", ("help", None))
            fs_rect = pygame.Rect(self.width - 46, 10, 36, 36)
            fs_txt = self.f_btn.render("⛶", True, self.INK2)
            self.screen.blit(fs_txt, fs_txt.get_rect(center=fs_rect.center)); self._hitboxes.append((fs_rect, ("fullscreen", None)))
            render_dice_overlay(self); render_chat_drawer(self); render_victory_overlay(self); render_help_overlay(self)
            pygame.display.flip(); self.clock.tick(w.fps)
        self.audio.stop(); pygame.quit()