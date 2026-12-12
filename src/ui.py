from typing import Any, Optional, Tuple

from ui_config import DEFAULT_CONFIG, UIConfig
from ui_components import (
    Button,
    ButtonStyle,
    Panel,
    PanelStyle,
)

from audio import MusicPlayer
from db import GameDatabase
from icons import (
    draw_dashed_rect,
    draw_fort_badge,
    draw_icon,
    draw_ornament,
    draw_terrain_glyph,
    draw_unit_piece,
)

import pygame

class TerritoryWarsApp:
    def __init__(self, db: GameDatabase, config: UIConfig = DEFAULT_CONFIG) -> None:
        self.db = db
        self.config = config

        # Window settings
        window = self.config.window
        self.width = window.width
        self.height = window.height
        self.fullscreen = window.fullscreen

        # Palette
        self.palette = self.config.palette
        self.TONES = self.palette.tones
        self.INK = self.palette.ink
        self.INK2 = self.palette.ink_secondary
        self.CRIMSON = self.palette.crimson
        self.GOLD = self.palette.gold
        self.PLAYER_COLORS = self.palette.player_colors
        self.TERRAIN_FILLS = self.palette.terrain_fills
        self.ACTION_OUTLINE_COLORS = self.palette.action_outline_colors
        self.PLAYER_HINTS = self.palette.player_hints

        # Initialize Pygame
        pygame.init()
        pygame.display.set_caption(window.title)
        self.screen = pygame.display.set_mode((self.width, self.height), 0 if not self.fullscreen else pygame.FULLSCREEN)
        self.clock = pygame.time.Clock()
        self.running = True

        # Hitboxes
        self._hitboxes: list[tuple[pygame.Rect, Any]] = []

        # Fonts
        fonts = self.config.fonts
        self.f_h1 = self._create_font(fonts.heading)
        self.f_h2 = self._create_font(fonts.subheading)
        self.f_sub = self._create_font(fonts.subtitle, italic=True)
        self.f_btn = self._create_font(fonts.button)
        self.f_btn_sm = self._create_font(fonts.small_button)
        self.f_lbl = self._create_font(fonts.label, bold=True)
        self.f_body = self._create_font(fonts.body)
        self.f_body_i = self._create_font(fonts.italic_body, italic=True)
        self.f_small = self._create_font(fonts.small)
        self.f_small_b = self._create_font(fonts.small_bold, bold=True)
        self.f_code = self._create_font(fonts.code, bold=True)
        self.f_num = self._create_font(fonts.number)
        self.f_dice = self._create_font(fonts.dice, bold=True)

        # Load saved settings
        self.settings = self.db.load_settings()
        self.audio = MusicPlayer(volume_pct=int(self.settings.get("vol", 60)))

        # UI components
        self.button = Button(
            ButtonStyle(
                foreground=self.INK,
                hover_background=self.INK,
                hover_foreground=self.TONES["Parchment"],
                disabled_foreground=self.INK2,
                underline_width=2,
                radius=0,
            )
        )

        self.panel = Panel(
            PanelStyle(
                fill_color=(255, 251, 238, 130),
                shadow_color=(*self.INK, 42),
                border_color=self.INK,
                shadow_offset=(5, 6),
                border_width=2,
            )
        )

    def _create_font(self,size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
        return pygame.font.SysFont("georgia", size, bold=bold, italic=italic)

    def _draw_button(
        self,
        rect: pygame.Rect,
        label: str,
        action: Any,
        small: bool = False,
        disabled: bool = False,
        icon_name: Optional[str] = None,
    ) -> None:

        mouse = pygame.mouse.get_pos()
        hovered = rect.collidepoint(mouse) and not disabled
        paper_col = self.TONES.get(str(self.settings.get("tone", "Parchment")),self.TONES["Parchment"])
        font = self.f_btn_sm if small else self.f_btn
        self.button.draw(
            surface=self.screen,
            rect=rect,
            text=label,
            font=font,
            hovered=hovered,
            disabled=disabled,
            hover_foreground=paper_col,
            icon_name=icon_name,
            icon_drawer=draw_icon,
        )

        if not disabled:
            self._hitboxes.append((rect, action))

    def _draw_sheet(self, rect: pygame.Rect) -> None:
        self.panel.draw(self.screen, rect)