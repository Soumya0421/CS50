from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Color = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]

@dataclass(frozen=True)
class WindowConfig:
    title: str = "Territory Wars: Conquest"
    width: int = 1200
    height: int = 820
    min_width: int = 960
    min_height: int = 700
    resizable: bool = True
    fullscreen: bool = False
    fps: int = 60

@dataclass(frozen=True)
class LayoutConfig:
    button_width: int = 280
    button_height: int = 46
    small_button_height: int = 40
    panel_padding: int = 24
    element_gap: int = 12
    sidebar_width: int = 300
    board_gap: int = 26
    input_height: int = 44

@dataclass(frozen=True)
class FontConfig:
    heading: int = 64
    subheading: int = 38
    subtitle: int = 22
    button: int = 24
    small_button: int = 19
    label: int = 15
    body: int = 17
    italic_body: int = 16
    small: int = 14
    small_bold: int = 13
    code: int = 48
    number: int = 32
    dice: int = 24

@dataclass(frozen=True)
class TimingConfig:
    database_poll: float = 0.45
    dice_animation: float = 2.2
    dice_rotation: float = 0.8
    copy_feedback: float = 1.5
    ai_minimum_delay: float = 0.15

@dataclass(frozen=True)
class Palette:
    ink: tuple = (43, 33, 24)
    ink_secondary: tuple = (106, 88, 66)
    crimson: tuple = (140, 47, 35)
    gold: tuple = (217, 164, 0)
    tones: Dict[str, Color] = field(default_factory=lambda: {
        "Parchment": (239, 228, 204),
        "Ivory": (244, 239, 224),
        "Aged": (220, 203, 166),
        "Grey": (227, 222, 210),
    })
    player_colors: Tuple[Color, ...] = (
        (140, 47, 35),   # Crimson
        (39, 80, 122),   # Navy
        (63, 107, 52),   # Forest
        (176, 122, 28),  # Ochre
    )
    terrain_fills: Tuple[Optional[RGBA], ...] = (
        None,
        (70, 110, 50, 76),    # Forest
        (90, 80, 70, 96),     # Mountain
        (60, 110, 160, 102),  # Water
        (40, 30, 20, 210),    # Wall
    )
    action_outline_colors: Dict[str, Color] = field(default_factory=lambda: {
        "claim": (47, 107, 47),
        "move": (39, 80, 122),
        "attack": (140, 47, 35),
    })
    player_hints: Tuple[str, ...] = (
        "A solitary campaign — you against the map.",
        "A duel of two crowns.",
        "Three banners on the field.",
        "Four rivals, one map.",
    )

@dataclass(frozen=True)
class UIConfig:
    window: WindowConfig = field(default_factory=WindowConfig)
    layout: LayoutConfig = field(default_factory=LayoutConfig)
    fonts: FontConfig = field(default_factory=FontConfig)
    timing: TimingConfig = field(default_factory=TimingConfig)
    palette: Palette = field(default_factory=Palette)

DEFAULT_CONFIG = UIConfig()