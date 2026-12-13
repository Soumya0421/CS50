import time
from dataclasses import dataclass
import pygame

@dataclass(frozen=True)
class ButtonStyle:
    background = None
    foreground = (43, 33, 24)
    hover_background = (43, 33, 24)
    hover_foreground = (239, 228, 204)
    disabled_foreground = (106, 88, 66)
    border_color = (43, 33, 24)
    border_width = 0
    radius = 0
    underline_width = 2
    icon_gap = 6

@dataclass(frozen=True)
class PanelStyle:
    fill_color = (255, 251, 238, 130)
    shadow_color = (43, 33, 24, 42)
    border_color = (43, 33, 24)
    shadow_offset = (5, 6)
    border_width = 2

@dataclass(frozen=True)
class LinkStyle:
    foreground = (106, 88, 66)
    hover_foreground = (140, 47, 35)
    underline_width = 1
    hit_inflate = (12, 8)

@dataclass(frozen=True)
class IconBoxStyle:
    foreground = (43, 33, 24)
    border_color = (43, 33, 24)
    shadow_color = (43, 33, 24, 48)
    shadow_offset = (2, 3)
    border_width = 2
    icon_size = 22

@dataclass(frozen=True)
class TextInputStyle:
    foreground = (43, 33, 24)
    placeholder_color = (135, 118, 96)
    underline_color = (43, 33, 24)
    focus_color = (140, 47, 35)
    underline_width = 2

@dataclass(frozen=True)
class SegmentStyle:
    foreground = (43, 33, 24)
    border_color = (43, 33, 24)
    selected_background = (43, 33, 24)
    border_width = 2
    pad_x = 14
    gap = 8
    height = 34

@dataclass(frozen=True)
class SliderStyle:
    track_color = (106, 88, 66)
    fill_color = (43, 33, 24)
    knob_color = (43, 33, 24)
    track_width = 3
    fill_width = 4
    knob_radius = 8
    height = 24

class Button:
    def __init__(self, style=None):
        self.style = style or ButtonStyle()

    def draw(self, surface, rect, text, font, hovered=False, hover_foreground=None, disabled=False, icon_name=None, icon_drawer=None):
        s, hovered = self.style, hovered and not disabled
        fg = s.disabled_foreground if disabled else ((hover_foreground if hover_foreground is not None else s.hover_foreground) if hovered else s.foreground)
        if hovered: pygame.draw.rect(surface, s.hover_background, rect, border_radius=s.radius)
        elif s.background is not None: pygame.draw.rect(surface, s.background, rect, border_radius=s.radius)
        if s.border_width > 0: pygame.draw.rect(surface, s.border_color, rect, width=s.border_width, border_radius=s.radius)
        txt = font.render(text, True, fg)
        iw = 18 if icon_name and icon_drawer else 0
        gap = s.icon_gap if iw else 0
        start_x = rect.centerx - (txt.get_width() + iw + gap) // 2
        if iw:
            icon_drawer(surface, icon_name, start_x + iw // 2, rect.centery, iw, fg)
            surface.blit(txt, txt.get_rect(midleft=(start_x + iw + gap, rect.centery)))
        else:
            surface.blit(txt, txt.get_rect(center=rect.center))
        if not hovered and s.underline_width > 0: pygame.draw.line(surface, fg, (rect.left, rect.bottom - 1), (rect.right, rect.bottom - 1), s.underline_width)

class Panel:
    def __init__(self, style=None):
        self.style, self._cache = style or PanelStyle(), {}

    def _get_surfaces(self, size):
        key = (size, self.style)
        if key not in self._cache:
            sh = pygame.Surface(size, pygame.SRCALPHA); sh.fill(self.style.shadow_color)
            pn = pygame.Surface(size, pygame.SRCALPHA); pn.fill(self.style.fill_color)
            self._cache[key] = (sh, pn)
        return self._cache[key]

    def draw(self, surface, rect):
        sh, pn = self._get_surfaces(rect.size)
        surface.blit(sh, rect.move(*self.style.shadow_offset).topleft)
        surface.blit(pn, rect.topleft)
        if self.style.border_width > 0: pygame.draw.rect(surface, self.style.border_color, rect, width=self.style.border_width)

class Link:
    def __init__(self, style=None):
        self.style = style or LinkStyle()

    def draw(self, surface, cx, cy, label, font, mouse_pos):
        rect = font.render(label, True, self.style.foreground).get_rect(center=(cx, cy)).inflate(*self.style.hit_inflate)
        col = self.style.hover_foreground if rect.collidepoint(mouse_pos) else self.style.foreground
        txt = font.render(label, True, col)
        trect = txt.get_rect(center=(cx, cy))
        surface.blit(txt, trect)
        pygame.draw.line(surface, col, (trect.left, trect.bottom + 1), (trect.right, trect.bottom + 1), self.style.underline_width)
        return rect

class IconBox:
    def __init__(self, style=None):
        self.style = style or IconBoxStyle()

    def draw(self, surface, rect, icon_name, icon_drawer, paper_color, hovered=False):
        sh = pygame.Surface(rect.size, pygame.SRCALPHA); sh.fill(self.style.shadow_color)
        surface.blit(sh, (rect.x + self.style.shadow_offset[0], rect.y + self.style.shadow_offset[1]))
        bg, fg = (self.style.foreground, paper_color) if hovered else (paper_color, self.style.foreground)
        pygame.draw.rect(surface, bg, rect)
        pygame.draw.rect(surface, self.style.border_color, rect, self.style.border_width)
        icon_drawer(surface, icon_name, rect.centerx, rect.centery, self.style.icon_size, fg)

class TextInput:
    def __init__(self, style=None):
        self.style = style or TextInputStyle()

    def draw(self, surface, rect, value, placeholder, font, focused=False, centered=True):
        s = self.style
        pygame.draw.line(surface, s.focus_color if focused else s.underline_color, (rect.left, rect.bottom - 2), (rect.right, rect.bottom - 2), s.underline_width)
        txt = font.render(value if value else placeholder, True, s.foreground if value else s.placeholder_color)
        trect = txt.get_rect(center=(rect.centerx, rect.centery - 2)) if centered else txt.get_rect(midleft=(rect.left + 4, rect.centery - 2))
        clip_prev = surface.get_clip()
        surface.set_clip(rect)
        surface.blit(txt, trect)
        if focused and int(time.time() * 2) % 2 == 0:
            cx = trect.right + 2 if value else (rect.centerx if centered else rect.left + 4)
            pygame.draw.line(surface, s.focus_color, (cx, rect.top + 6), (cx, rect.bottom - 8), 2)
        surface.set_clip(clip_prev)

class SegmentedControl:
    def __init__(self, style=None):
        self.style = style or SegmentStyle()

    def draw(self, surface, cx, y, options, current_val, font, paper_color):
        s = self.style
        widths = [font.size(lbl)[0] + s.pad_x * 2 for lbl, _ in options]
        x, rects = cx - (sum(widths) + s.gap * (len(options) - 1)) // 2, []
        for (lbl, val), w in zip(options, widths):
            rect, sel = pygame.Rect(x, y, w, s.height), val == current_val
            if sel: pygame.draw.rect(surface, s.selected_background, rect)
            else: pygame.draw.rect(surface, s.border_color, rect, s.border_width)
            txt = font.render(lbl, True, paper_color if sel else s.foreground)
            surface.blit(txt, txt.get_rect(center=rect.center))
            rects.append((rect, val)); x += w + s.gap
        return y + s.height, rects

class Slider:
    def __init__(self, style=None):
        self.style = style or SliderStyle()

    def draw(self, surface, cx, y, width, value):
        s, rect = self.style, pygame.Rect(cx - width // 2, y, width, self.style.height)
        pygame.draw.line(surface, s.track_color, (rect.left, rect.centery), (rect.right, rect.centery), s.track_width)
        kx = rect.left + int(max(0.0, min(1.0, value / 100.0)) * rect.width)
        pygame.draw.line(surface, s.fill_color, (rect.left, rect.centery), (kx, rect.centery), s.fill_width)
        pygame.draw.circle(surface, s.knob_color, (kx, rect.centery), s.knob_radius)
        return y + s.height + 2, rect