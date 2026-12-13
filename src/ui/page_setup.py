import pygame

def render_name(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("Sign the Muster Roll", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 155)))
    sheet = pygame.Rect(cx - 270, cy - 110, 540, 220)
    app._draw_sheet(sheet)
    lbl = app.f_lbl.render("YOUR NAME", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, sheet.top + 32)))
    app._draw_text_input(pygame.Rect(cx - 190, sheet.top + 56, 380, app.config.layout.input_height), app.name_input, "Commander…", "name")
    if app.name_err:
        err = app.f_body_i.render(app.name_err, True, app.CRIMSON)
        app.screen.blit(err, err.get_rect(center=(cx, sheet.top + 122)))
    bh = app.config.layout.small_button_height
    app._draw_button(pygame.Rect(cx - 220, sheet.top + 148, 200, bh), "Create a match", ("name_next", "create"), small=True)
    app._draw_button(pygame.Rect(cx + 20, sheet.top + 148, 200, bh), "Join with a code", ("name_next", "join"), small=True)
    app._draw_link(cx, sheet.bottom + 36, "← back to the map", ("go", "menu"))

def render_create(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("Raise a Campaign", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 295)))
    sheet = pygame.Rect(cx - 310, cy - 255, 620, 515)
    app._draw_sheet(sheet)
    y = sheet.top + 24
    lbl = app.f_lbl.render("HUMAN COMMANDERS · AI FILLS THE REST", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, y))); y += 22
    paper_col, sx = app._paper_color(), cx - (4 * 62 + 3 * 18) // 2
    for i in range(1, 5):
        r, sel = pygame.Rect(sx + (i - 1) * 80, y, 62, 62), app.create_count == i
        if sel: pygame.draw.circle(app.screen, app.INK, r.center, 31)
        else: pygame.draw.circle(app.screen, app.INK, r.center, 31, 2)
        t = app.f_num.render(str(i), True, paper_col if sel else app.INK)
        app.screen.blit(t, t.get_rect(center=r.center))
        app._hitboxes.append((r, ("set_count", i)))
    y += 78
    hint = app.f_body_i.render(app.PLAYER_HINTS[app.create_count - 1], True, app.INK2)
    app.screen.blit(hint, hint.get_rect(center=(cx, y))); y += 32
    app.screen.blit(app.f_lbl.render("AI WARBAND STYLE", True, app.INK2), app.f_lbl.render("AI WARBAND STYLE", True, app.INK2).get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [(s, s) for s in ("Aggressive", "Defensive", "Economic", "Mixed")], app.create_style, "set_style") + 22
    app.screen.blit(app.f_lbl.render("AI CUNNING", True, app.INK2), app.f_lbl.render("AI CUNNING", True, app.INK2).get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [("Novice", 1), ("Skilled", 2), ("Cunning", 3)], app.create_iq, "set_iq") + 22
    app.screen.blit(app.f_lbl.render("MAP GENERATOR", True, app.INK2), app.f_lbl.render("MAP GENERATOR", True, app.INK2).get_rect(center=(cx, y))); y += 20
    y = app._draw_segments(cx, y, [(m, m) for m in ("Random", "Highlands", "Archipelago", "Fortress", "Wildwood")], app.create_map, "set_map") + 26
    app._draw_button(pygame.Rect(cx - 115, y, 230, 42), "Create match", ("create_match", None), small=True)
    if app.create_err:
        err = app.f_body_i.render(app.create_err, True, app.CRIMSON)
        app.screen.blit(err, err.get_rect(center=(cx, y + 58)))
    app._draw_link(cx, sheet.bottom + 30, "← back", ("go", "name"))

def render_join(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("Join a Campaign", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 155)))
    sheet = pygame.Rect(cx - 260, cy - 110, 520, 225)
    app._draw_sheet(sheet)
    lbl = app.f_lbl.render("ENTER THE MATCH CODE", True, app.INK2)
    app.screen.blit(lbl, lbl.get_rect(center=(cx, sheet.top + 32)))
    app._draw_text_input(pygame.Rect(cx - 160, sheet.top + 56, 320, 46), app.join_input, "ABC-123", "join", font=app.f_h2)
    app._draw_button(pygame.Rect(cx - 105, sheet.top + 124, 210, 42), "Join match", ("join_match", None), small=True)
    if app.join_err:
        err = app.f_body_i.render(app.join_err, True, app.CRIMSON)
        app.screen.blit(err, err.get_rect(center=(cx, sheet.top + 188)))
    app._draw_link(cx, sheet.bottom + 36, "← back", ("go", "name"))