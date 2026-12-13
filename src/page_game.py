import math
import time
import pygame
import ai as tw_ai
import game_rules as rules
from icons import draw_dashed_rect, draw_fort_badge, draw_icon, draw_terrain_glyph, draw_unit_piece
from oracle import ICONS as ORACLE_ICONS, VERBS as ORACLE_VERBS
from ui_utils import wrap_text

def render_game(app):
    if not app.game: return
    g, m = app.game, app.my_idx()
    mine = g["turn"] == m and g["over"] is None
    legal = rules.legal_actions(g, m) if mine else []
    oi = g["over"] if g["over"] is not None else g["turn"]
    active_p = g["ps"][oi]
    top_y = app.config.layout.top_bar_y
    top_bar = pygame.Rect(118, 8, app.width - 180, 38)
    pygame.draw.line(app.screen, app.INK, (top_bar.left, top_bar.bottom), (top_bar.right, top_bar.bottom), 2)
    rx = top_bar.left + 16
    draw_icon(app.screen, "d20", rx, top_y, 20, app.INK)
    rd_surf = app.f_btn_sm.render(f"Round {min(g['round'], rules.MAX_ROUNDS)} / {rules.MAX_ROUNDS}", True, app.INK)
    app.screen.blit(rd_surf, (rx + 16, top_y - rd_surf.get_height() // 2))
    tl = int(app.settings.get("tl", app.config.timing.default_turn_limit))
    left = max(0, tl - int(time.time() - float(g.get("ts", time.time()))))
    tm_str = "—" if g["over"] is not None else ("pondering…" if active_p.get("ai") else f"{left // 60}:{left % 60:02d}")
    tx = rx + 190
    draw_icon(app.screen, "hour", tx, top_y, 20, app.INK)
    tm_surf = app.f_btn_sm.render(tm_str, True, app.INK)
    app.screen.blit(tm_surf, (tx + 16, top_y - tm_surf.get_height() // 2))
    px, pcol = tx + 150, app.PLAYER_COLORS[oi]
    draw_icon(app.screen, "crown" if g["over"] is not None else "helm", px, top_y, 22, pcol)
    p_label = active_p["name"] + (" wins" if g["over"] is not None else (" (AI)" if active_p.get("ai") else "")) + (" — your turn" if mine else "")
    pl_surf = app.f_btn_sm.render(p_label, True, pcol)
    app.screen.blit(pl_surf, (px + 18, top_y - pl_surf.get_height() // 2))
    ex = top_bar.right - 95
    draw_icon(app.screen, "gem", ex, top_y, 20, app.INK)
    en_surf = app.f_btn_sm.render(f"{g['en']} / {g['em']}", True, app.INK)
    app.screen.blit(en_surf, (ex + 16, top_y - en_surf.get_height() // 2))
    side_w, gap = app.config.layout.sidebar_width, app.config.layout.board_gap
    board_px = max(app.config.layout.board_min, min(app.config.layout.board_max, app.height - 235, app.width - side_w - gap - 90))
    cell_px = board_px // rules.GRID_SIZE
    board_px, app._cell_size = cell_px * rules.GRID_SIZE, cell_px
    left_x, board_y = max(56, (app.width - (board_px + gap + side_w)) // 2), app.config.layout.board_y
    app._board_rect = pygame.Rect(left_x, board_y, board_px, board_px)
    sh = pygame.Surface((board_px, board_px), pygame.SRCALPHA); sh.fill((*app.INK, 48))
    app.screen.blit(sh, (left_x + 5, board_y + 6))
    bg_b = pygame.Surface((board_px, board_px), pygame.SRCALPHA); bg_b.fill(app.palette.board_fill)
    app.screen.blit(bg_b, (left_x, board_y))
    targets = {act["b"]: act["k"] for act in legal if app.selected_cell is not None and mine and act["a"] == app.selected_cell and act.get("b") is not None}
    pulse_alpha = int(80 + 60 * math.sin(time.time() * 4.0)) if not app.settings.get("still") else 100
    for idx, cell in enumerate(g["cells"]):
        r, c = divmod(idx, rules.GRID_SIZE)
        crect = pygame.Rect(left_x + c * cell_px, board_y + r * cell_px, cell_px, cell_px)
        tfill = app.TERRAIN_FILLS[cell["t"]]
        if tfill:
            ts = pygame.Surface((cell_px, cell_px), pygame.SRCALPHA); ts.fill(tfill)
            app.screen.blit(ts, crect.topleft)
        pygame.draw.rect(app.screen, app.palette.grid_line, crect, 1)
        if cell["o"] >= 0:
            ocol, inner = app.PLAYER_COLORS[cell["o"]], crect.inflate(-4, -4)
            osurf = pygame.Surface(inner.size, pygame.SRCALPHA); osurf.fill((*ocol, 76))
            app.screen.blit(osurf, inner.topleft)
            pygame.draw.rect(app.screen, ocol, inner, 1 + cell["f"])
        if cell["t"] > 0 and cell["u"] == 0: draw_terrain_glyph(app.screen, cell["t"], crect)
        if cell["u"] > 0 and cell["o"] >= 0:
            draw_unit_piece(app.screen, cell["u"], crect, app.PLAYER_COLORS[cell["o"]])
            u_txt = app.f_small_b.render(str(cell["u"]), True, app.INK)
            app.screen.blit(u_txt, (crect.right - u_txt.get_width() - 3, crect.bottom - u_txt.get_height() - 1))
        if cell["f"] > 0: draw_fort_badge(app.screen, cell["f"], crect, app.f_small_b)
        if idx in targets: draw_dashed_rect(app.screen, app.ACTION_OUTLINE_COLORS[targets[idx]], crect.inflate(-3, -3), width=3, dash_len=5, gap_len=3)
        if idx == app.selected_cell: pygame.draw.rect(app.screen, app.palette.selection, crect.inflate(-3, -3), 3)
        if app.oracle_hint and (idx == app.oracle_hint.get("a") or idx == app.oracle_hint.get("b")):
            hs = pygame.Surface((cell_px, cell_px), pygame.SRCALPHA); hs.fill((*app.GOLD, pulse_alpha))
            app.screen.blit(hs, crect.topleft)
        app._hitboxes.append((crect, ("cell", idx)))
    pygame.draw.rect(app.screen, app.INK, app._board_rect, 2)
    adv_y = board_y + board_px + 12
    adv_rect = pygame.Rect(left_x, adv_y, board_px, max(128, app.height - adv_y - 16))
    panel_s = pygame.Surface(adv_rect.size, pygame.SRCALPHA); panel_s.fill(app.palette.oracle_fill)
    app.screen.blit(panel_s, adv_rect.topleft)
    pygame.draw.rect(app.screen, app.INK, adv_rect, 2)
    pygame.draw.rect(app.screen, app.INK, adv_rect.inflate(-6, -6), 1)
    draw_icon(app.screen, "eye", adv_rect.left + 22, adv_rect.top + 20, 20, app.INK)
    app.screen.blit(app.f_btn_sm.render("The Oracle’s Ideas", True, app.INK), (adv_rect.left + 38, adv_rect.top + 9))
    ideas = app.oracle.ideas(g, m, tw_ai.extract_features, rules.legal_actions) if mine else []
    card_top, card_h = adv_rect.top + 38, max(52, adv_rect.height - 68)
    if not ideas:
        msg = "The Oracle has nothing to say." if mine else "The Oracle sleeps until your turn."
        app.screen.blit(app.f_body_i.render(msg, True, app.INK2), (adv_rect.left + 16, card_top + 12))
    else:
        n, cgap = len(ideas), 8
        cw = (adv_rect.width - 24 - cgap * (n - 1)) // n
        for idx_i, idea in enumerate(ideas):
            card_r = pygame.Rect(adv_rect.left + 12 + idx_i * (cw + cgap), card_top, cw, card_h)
            cs = pygame.Surface(card_r.size, pygame.SRCALPHA); cs.fill(app.palette.card_fill)
            app.screen.blit(cs, card_r.topleft)
            pygame.draw.rect(app.screen, app.CRIMSON if card_r.collidepoint(pygame.mouse.get_pos()) else app.INK2, card_r, 1)
            act = idea["x"]
            target_idx = act["b"] if act.get("b") is not None else act["a"]
            draw_icon(app.screen, ORACLE_ICONS[act["k"]], card_r.left + 14, card_r.top + 15, 15, app.INK)
            ht = app.f_small_b.render(f"{ORACLE_VERBS[act['k']]} {rules.cell_name(target_idx)} · {idea['shown']}", True, app.INK)
            app.screen.blit(ht, (card_r.left + 26, card_r.top + 7))
            for li, line in enumerate(wrap_text(f"because: {idea['why']}", app.f_small, card_r.width - 12)[:2]):
                app.screen.blit(app.f_small.render(line, True, app.INK2), (card_r.left + 6, card_r.top + 26 + li * 16))
            app._hitboxes.append((card_r, ("oracle", act)))
    warn = app.f_small.render("The Oracle is ever deceptive — some counsel is false or ruinous. Trust your own judgement.", True, app.CRIMSON)
    app.screen.blit(warn, (adv_rect.left + 12, adv_rect.bottom - 22))
    sx, sy = left_x + board_px + gap, board_y
    has_rec = any(a["k"] == "recruit" and a["a"] == app.selected_cell for a in legal)
    has_frt = any(a["k"] == "fort" and a["a"] == app.selected_cell for a in legal)
    app._draw_button(pygame.Rect(sx, sy, side_w, 40), "Muster +2 · 3", ("self_act", "recruit"), small=True, disabled=not has_rec, icon_name="banner")
    app._draw_button(pygame.Rect(sx, sy + 48, side_w, 40), "Fortify · 2", ("self_act", "fort"), small=True, disabled=not has_frt, icon_name="shield")
    app._draw_button(pygame.Rect(sx, sy + 96, side_w, 40), "End turn", ("end_turn", None), small=True, disabled=not mine, icon_name="hour")
    if app.note_text:
        for li, line in enumerate(wrap_text(app.note_text, app.f_body_i, side_w)):
            app.screen.blit(app.f_body_i.render(line, True, app.CRIMSON), (sx, sy + 148 + li * 20))
    log_y = sy + 190
    app.screen.blit(app.f_lbl.render("CHRONICLE", True, app.INK2), (sx, log_y))
    ly = log_y + 24
    for entry in g.get("log", [])[:8]:
        for line in wrap_text(entry, app.f_small, side_w):
            if ly > board_y + board_px - 36: break
            app.screen.blit(app.f_small.render(line, True, app.INK2), (sx, ly)); ly += 18
        ly += 4
    app._draw_link(sx + 68, board_y + board_px - 10, "← leave the war", ("leave", None))
    cs = app.config.layout.chat_btn_size
    app._draw_icon_box(pygame.Rect(14, app.height - cs - 14, cs, cs), "scroll", ("toggle_chat", None))