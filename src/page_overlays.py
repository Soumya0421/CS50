import time
import pygame
import game_rules as rules
from icons import draw_icon
from ui_utils import wrap_text

def render_dice_overlay(app):
    if not app.dice_popup or not app.game: return
    elapsed = time.time() - app.dice_started_at
    if elapsed > app.config.timing.dice_animation: app.dice_popup = None; return
    dc, atk_p, def_p = app.dice_popup, app.game["ps"][app.dice_popup["by"]], app.game["ps"][app.dice_popup["to"]]
    box = pygame.Rect(app.width // 2 - 190, int(app.height * 0.30), 380, 140)
    sh = pygame.Surface(box.size, pygame.SRCALPHA); sh.fill((*app.INK, 72))
    app.screen.blit(sh, (box.x + 5, box.y + 6))
    pygame.draw.rect(app.screen, app._paper_color(), box)
    pygame.draw.rect(app.screen, app.INK, box, 2)
    rot_dur = app.config.timing.dice_rotation
    angle = -540.0 * ((1.0 - elapsed / rot_dur) ** 2) if (not app.settings.get("still") and elapsed < rot_dur) else 0.0
    ac, ax, ay = app.PLAYER_COLORS[dc["by"]], box.left + 95, box.top + 52
    draw_icon(app.screen, "d20", ax, ay, 64, ac, angle_deg=angle)
    at, an = app.f_dice.render(str(dc["a"]), True, app.INK), app.f_small.render(atk_p["name"], True, ac)
    app.screen.blit(at, at.get_rect(center=(ax, ay))); app.screen.blit(an, an.get_rect(center=(ax, ay + 42)))
    vs = app.f_body_i.render("vs", True, app.INK2)
    app.screen.blit(vs, vs.get_rect(center=(box.centerx, ay)))
    dc_col, dx, dy = app.PLAYER_COLORS[dc["to"]], box.right - 95, box.top + 52
    draw_icon(app.screen, "d20", dx, dy, 64, dc_col, angle_deg=-angle)
    dt, dn = app.f_dice.render(str(dc["d"]), True, app.INK), app.f_small.render(def_p["name"], True, dc_col)
    app.screen.blit(dt, dt.get_rect(center=(dx, dy))); app.screen.blit(dn, dn.get_rect(center=(dx, dy + 42)))
    vt = app.f_btn_sm.render("The line breaks!" if dc["A"] > dc["D"] else "The line holds!", True, app.INK)
    app.screen.blit(vt, vt.get_rect(center=(box.centerx, box.bottom - 20)))

def render_chat_drawer(app):
    if not app.chat_open or app.view != "game": return
    drawer = pygame.Rect(0, 0, min(app.config.layout.drawer_max_w, app.width - 40), app.height)
    pygame.draw.rect(app.screen, app._paper_color(), drawer)
    pygame.draw.line(app.screen, app.INK, (drawer.right, 0), (drawer.right, drawer.bottom), 2)
    app.screen.blit(app.f_lbl.render("COUNCIL CHAT", True, app.INK2), (16, 18))
    app._draw_link(drawer.right - 40, 26, "close", ("toggle_chat", None))
    app.screen.blit(app.f_lbl.render("SEND TO (click to switch)", True, app.INK2), (16, 52))
    to_name = "Everyone (global)"
    if app.chat_to != "all" and app.game:
        for p in app.game["ps"]:
            if p["id"] == app.chat_to: to_name = f"Whisper: {p['name']}"; break
    to_rect = pygame.Rect(16, 74, drawer.width - 32, 32)
    pygame.draw.line(app.screen, app.INK, (to_rect.left, to_rect.bottom), (to_rect.right, to_rect.bottom), 2)
    app.screen.blit(app.f_body.render(to_name, True, app.INK), (to_rect.left + 4, to_rect.top + 4))
    app._hitboxes.append((to_rect, ("cycle_chat_to", None)))
    msg_area, clip_prev = pygame.Rect(16, 118, drawer.width - 32, app.height - 186), app.screen.get_clip()
    app.screen.set_clip(msg_area)
    lines = []
    for m in app.chat_msgs:
        tag = "" if m["to"] == "all" else (" (whisper sent)" if m["f"] == app.me["id"] else " (whisper)")
        lines.extend(wrap_text(f"{m['n']}{tag}: {m['x']}", app.f_small, msg_area.width - 6))
    y = msg_area.top
    for line_txt in lines[-max(1, msg_area.height // 19):]:
        app.screen.blit(app.f_small.render(line_txt, True, app.INK), (msg_area.left, y)); y += 19
    app.screen.set_clip(clip_prev)
    app._draw_text_input(pygame.Rect(16, app.height - 54, drawer.width - 32, 36), app.chat_input, "Speak… (Enter)", "chat", centered=False, font=app.f_body)

def render_help_overlay(app):
    if not app.help_open: return
    dim = pygame.Surface((app.width, app.height), pygame.SRCALPHA); dim.fill(app.palette.dim_fill)
    app.screen.blit(dim, (0, 0))
    sheet = pygame.Rect(app.width // 2 - 290, app.height // 2 - 210, 580, 420)
    pygame.draw.rect(app.screen, app._paper_color(), sheet)
    pygame.draw.rect(app.screen, app.INK, sheet, 2)
    h2 = app.f_h2.render("How to Play", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(sheet.centerx, sheet.top + 38)))
    paragraphs = ["Click one of your armies, then a neighbouring square: empty land is claimed, your own square is marched to, an enemy square is attacked.", "Each turn you gain energy: 4 + floor(sqrt(lands)) + floor(forests / 2), max 14. March 1, claim 2 (forest +1, mountain +2), attack 3, muster 3, fortify 2.", "Battles: both sides roll a d20 and add troops × 3, terrain (+2 forest, +4 mountain) and forts (+3 each). Water and walls cannot be crossed.", "One realm left standing wins, or the most land after round 25.", "Keys: E end turn · M music · C chat · H help · Esc clear · F full screen."]
    y = sheet.top + 78
    for idx_p, para in enumerate(paragraphs):
        font = app.f_body_i if idx_p == len(paragraphs) - 1 else app.f_body
        for line in wrap_text(para, font, sheet.width - 48):
            app.screen.blit(font.render(line, True, app.INK), (sheet.left + 24, y)); y += 22
        y += 10
    app._draw_button(pygame.Rect(sheet.centerx - 80, sheet.bottom - 56, 160, 38), "Close", ("close_help", None), small=True)

def render_victory_overlay(app):
    if app.view != "game" or not app.game or app.game.get("over") is None: return
    g = app.game
    dim = pygame.Surface((app.width, app.height), pygame.SRCALPHA); dim.fill(app.palette.dim_fill)
    app.screen.blit(dim, (0, 0))
    sheet = pygame.Rect(app.width // 2 - 270, app.height // 2 - 210, 540, 420)
    pygame.draw.rect(app.screen, app._paper_color(), sheet)
    pygame.draw.rect(app.screen, app.INK, sheet, 2)
    h2 = app.f_h2.render("The War Is Won", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(sheet.centerx, sheet.top + 38)))
    sub = app.f_body_i.render(f"{g['ps'][g['over']]['name']} rules the realm after {min(g['round'], rules.MAX_ROUNDS)} rounds.", True, app.INK2)
    app.screen.blit(sub, sub.get_rect(center=(sheet.centerx, sheet.top + 76)))
    rows = sorted([(sum(1 for c in g["cells"] if c["o"] == i), sum(c["u"] for c in g["cells"] if c["o"] == i), i, p) for i, p in enumerate(g["ps"])], key=lambda r: r[0], reverse=True)
    y = sheet.top + 106
    for lands, troops, idx_p, p in rows:
        rrect, pcol = pygame.Rect(sheet.left + 28, y, sheet.width - 56, 46), app.PLAYER_COLORS[idx_p]
        pygame.draw.rect(app.screen, app.INK, rrect, 2)
        draw_icon(app.screen, "crown" if idx_p == g["over"] else "helm", rrect.left + 22, rrect.centery, 20, pcol)
        nt, st = app.f_body.render(p["name"], True, pcol), app.f_body.render(f"{lands} lands · {troops} troops", True, app.INK)
        app.screen.blit(nt, (rrect.left + 42, rrect.centery - nt.get_height() // 2))
        app.screen.blit(st, (rrect.right - st.get_width() - 14, rrect.centery - st.get_height() // 2)); y += 56
    app._draw_button(pygame.Rect(sheet.centerx - 185, sheet.bottom - 58, 165, 40), "Rematch", ("rematch", None), small=True, disabled=not app.is_host())
    app._draw_button(pygame.Rect(sheet.centerx + 20, sheet.bottom - 58, 165, 40), "Back to menu", ("leave", None), small=True)