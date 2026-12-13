import pygame
from icons import draw_ornament

def render_menu(app):
    cx, cy = app.width // 2, app.height // 2
    draw_ornament(app.screen, cx, cy - 210, min(420, app.width - 120), app.INK)
    t1, t2 = app.f_h1.render("Territory", True, app.INK), app.f_h1.render("Wars", True, app.INK)
    app.screen.blit(t1, t1.get_rect(center=(cx, cy - 140)))
    app.screen.blit(t2, t2.get_rect(center=(cx, cy - 78)))
    sub = app.f_sub.render("— Conquest —", True, app.INK2)
    app.screen.blit(sub, sub.get_rect(center=(cx, cy - 20)))
    bw, bh = app.config.layout.button_width, app.config.layout.button_height
    app._draw_button(pygame.Rect(cx - bw // 2, cy + 28, bw, bh), "Play", ("go", "name"))
    app._draw_button(pygame.Rect(cx - bw // 2, cy + 88, bw, bh), "Settings", ("go", "settings"))
    app._draw_button(pygame.Rect(cx - bw // 2, cy + 148, bw, bh), "Quit", ("go", "bye"))
    draw_ornament(app.screen, cx, cy + 225, min(420, app.width - 120), app.INK)

def render_bye(app):
    cx, cy = app.width // 2, app.height // 2
    h2 = app.f_h2.render("Until the next campaign", True, app.INK)
    app.screen.blit(h2, h2.get_rect(center=(cx, cy - 55)))
    sub = app.f_sub.render("The map is rolled up and the ink is drying.", True, app.INK2)
    app.screen.blit(sub, sub.get_rect(center=(cx, cy - 8)))
    app._draw_button(pygame.Rect(cx - 125, cy + 36, 250, 44), "Unroll the map", ("go", "menu"), small=True)
    app._draw_link(cx, cy + 108, "close application", ("quit_app", None))