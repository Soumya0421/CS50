from dataclasses import dataclass
from typing import Optional

import pygame

@dataclass(frozen=True)
class ButtonStyle:
    background: Optional[tuple[int, int, int]] = None
    foreground: tuple[int, int, int] = (43, 33, 24)
    hover_background: tuple[int, int, int] = (43, 33, 24)
    hover_foreground: tuple[int, int, int] = (239, 228, 204)
    disabled_foreground: tuple[int, int, int] = (106, 88, 66)
    border_color: tuple[int, int, int] = (43, 33, 24)
    border_width: int = 0
    radius: int = 0
    underline_width: int = 2
    icon_gap: int = 6

@dataclass(frozen=True)
class PanelStyle:
    fill_color: tuple[int, int, int, int] = (255, 251, 238, 130)
    shadow_color: tuple[int, int, int, int] = (43, 33, 24, 42)
    border_color: tuple[int, int, int] = (43, 33, 24)
    shadow_offset: tuple[int, int] = (5, 6)
    border_width: int = 2

class Button:
    def __init__(self, style: Optional[ButtonStyle] = None):
        self.style = style or ButtonStyle()

    def draw(
            self, 
            surface: pygame.Surface, 
            rect: pygame.Rect, 
            text: str,
            font: pygame.font.Font,
            *, 
            hovered: bool = False, 
            hover_foreground: Optional[tuple[int, int, int]] = None,
            disabled: bool = False, 
            icon_name: Optional[str] = None, 
            icon_drawer=None
        ) -> None:
        
        style = self.style

        # Disabled buttons cannot be hovered.
        hovered = hovered and not disabled

        # Determine text colour.
        if disabled:
            foreground = style.disabled_foreground
        elif hovered:
            foreground = (hover_foreground if hover_foreground is not None else style.hover_foreground)
        else:
            foreground = style.foreground

        # Draw background.
        if hovered:
             pygame.draw.rect(surface, style.hover_background, rect, border_radius=style.radius)
        elif style.background is not None:
             pygame.draw.rect(surface, style.background, rect, border_radius=style.radius)

        # Draw border.
        if style.border_width > 0:
            pygame.draw.rect(surface, style.border_color, rect, width=style.border_width, border_radius=style.radius)

        # Render label.
        rendered_text = font.render(text, True, foreground)

        # Include optional icon in horizontal centering.
        icon_width = 18 if icon_name and icon_drawer else 0
        gap = style.icon_gap if icon_width else 0
        total_width = rendered_text.get_width() + icon_width + gap
        start_x = rect.centerx - total_width // 2
        if icon_width:
            icon_drawer(surface, icon_name, start_x + icon_width // 2, rect.centery, icon_width, foreground)
            text_rect = rendered_text.get_rect(midleft=(start_x + icon_width + gap, rect.centery))
        else:
            text_rect = rendered_text.get_rect(center=rect.center)
        surface.blit(rendered_text, text_rect)

        # Preserve the original underline appearance.
        if not hovered and style.underline_width > 0:
            pygame.draw.line(surface, foreground, (rect.left, rect.bottom - 1), (rect.right, rect.bottom - 1), style.underline_width)

class Panel:
    """Reusable translucent panel with a shadow and border."""
    def __init__(self, style: Optional[PanelStyle] = None):
        self.style = style or PanelStyle()
        self._cache = {}

    def _get_surfaces(self, size: tuple[int, int]):
        key = (size, self.style)
        if key not in self._cache:
            width, height = size

            # Create shadow surface.
            shadow = pygame.Surface((width, height), pygame.SRCALPHA)
            shadow.fill(self.style.shadow_color)

            # Create panel surface.
            panel = pygame.Surface((width, height), pygame.SRCALPHA)
            panel.fill(self.style.fill_color)

            self._cache[key] = (shadow, panel)

        return self._cache[key]

    def draw(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        shadow, panel = self._get_surfaces(rect.size)
        dx, dy = self.style.shadow_offset
        shadow_rect = rect.move(dx, dy)

        # Draw shadow.
        surface.blit(shadow, shadow_rect.topleft)

        # Draw parchment panel.
        surface.blit(panel, rect.topleft)

        # Draw border.
        if self.style.border_width > 0:
            pygame.draw.rect(surface, self.style.border_color, rect, width=self.style.border_width)