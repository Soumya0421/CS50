import time
import pygame
from db import format_code
from icons import draw_dashed_rect

def render_lobby(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("The War Council", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 255)))
    sub = app.f_sub.render("Share this code with your fellow commanders", True, app.INK2)
    app.screen.blit(sub, sub.get_rect(center=(cx, cy - 210)))
    code_txt = format_code(app.cur_code or "------")
    c_surf = app.f_code.render(code_txt, True, app.CRIMSON)
    c_rect = c_surf.get_rect(center=(cx, cy - 148)).inflate(36, 18)
    pygame.draw.rect(app.screen, app.CRIMSON, c_rect, 2)
    pygame.draw.rect(app.screen, app.CRIMSON, c_rect.inflate(-8, -8), 1)
    app.screen.blit(c_surf, c_surf.get_rect(center=c_rect.center))
    app._draw_link(cx, cy - 92, "copied ✓" if time.time() < app.copy_feedback_until else "copy code", ("copy_code", code_txt))
    sheet = pygame.Rect(cx - 290, cy - 62, 580, 260)
    app._draw_sheet(sheet)
    data = app.match_data or {"size": 4, "players": [], "host": app.me["id"]}
    size, players, slot_w, slot_h = int(data["size"]), data["players"], 250, 52
    for i in range(size):
        srect = pygame.Rect(sheet.left + 28 + (i % 2) * (slot_w + 24), sheet.top + 24 + (i // 2) * (slot_h + 16), slot_w, slot_h)
        if i < len(players):
            p = players[i]
            pygame.draw.rect(app.screen, app.INK, srect, 2)
            pygame.draw.circle(app.screen, app.PLAYER_COLORS[i], (srect.left + 20, srect.centery), 8)
            suffix = (" (you)" if p["id"] == app.me["id"] else "") + (" ★" if p["id"] == data["host"] else "")
            ptxt = app.f_body.render(f"{p['name']}{suffix}", True, app.INK)
            app.screen.blit(ptxt, (srect.left + 38, srect.centery - ptxt.get_height() // 2))
        else:
            draw_dashed_rect(app.screen, app.INK2, srect, width=1, dash_len=5, gap_len=4)
            ptxt = app.f_body_i.render("awaiting a commander…", True, app.INK2)
            app.screen.blit(ptxt, ptxt.get_rect(center=srect.center))
    full = len(players) >= size
    st_surf = app.f_body_i.render("The council is complete." if full else f"{len(players)} of {size} seated", True, app.INK2)
    app.screen.blit(st_surf, st_surf.get_rect(center=(cx, sheet.top + 168)))
    if app.is_host():
        btn_lbl = "Begin the war" if full else f"Begin with {len(players)} {'commanders' if len(players) > 1 else 'commander'}"
        app._draw_button(pygame.Rect(cx - 140, sheet.top + 196, 280, 42), btn_lbl, ("start_game", None), small=True)
    app._draw_link(cx, sheet.bottom + 34, "← leave the table", ("leave", None))