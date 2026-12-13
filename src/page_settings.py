import pygame

def render_settings(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("Settings", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 305)))
    sheet = pygame.Rect(cx - 290, cy - 265, 580, 535)
    app._draw_sheet(sheet)
    y = sheet.top + 22
    lbl = app.f_lbl.render("PAPER STOCK", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [(t, t) for t in app.TONES.keys()], app.settings["tone"], "set_tone") + 22
    lbl = app.f_lbl.render(f"GRAIN & FIBRE ({app.settings['grain']}%)", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 18
    y = app._draw_slider(cx, y, 260, int(app.settings["grain"]), "grain") + 18
    lbl = app.f_lbl.render("MOTION", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [("Gentle", False), ("Still", True)], bool(app.settings["still"]), "set_still") + 22
    lbl = app.f_lbl.render(f"MUSIC VOLUME ({app.settings['vol']}%)", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 18
    y = app._draw_slider(cx, y, 260, int(app.settings["vol"]), "vol") + 18
    lbl = app.f_lbl.render("TURN TIMER", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [("45 s", 45), ("75 s", 75), ("2 min", 120)], int(app.settings["tl"]), "set_tl") + 22
    lbl = app.f_lbl.render("AI PACE", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [("Brisk", 400), ("Measured", 750), ("Slow", 1300)], int(app.settings["pace"]), "set_pace") + 24
    app._draw_button(pygame.Rect(cx - 125, y, 250, 38), "Toggle full screen", ("fullscreen", None), small=True)
    app._draw_link(cx, sheet.bottom + 30, "← back", ("go", "menu"))