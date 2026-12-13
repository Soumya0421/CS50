class Config:
    DEFAULTS = {}
    def __init__(self, **kw): self.__dict__.update({k: (v() if callable(v) else v) for k, v in self.DEFAULTS.items()}); self.__dict__.update(kw)
    def replace(self, **kw): return type(self)(**{**self.__dict__, **kw})
    def __hash__(self): return hash(tuple((k, tuple(v.items()) if isinstance(v, dict) else v) for k, v in sorted(self.__dict__.items())))
    def __eq__(self, other): return isinstance(other, type(self)) and self.__dict__ == other.__dict__

class WindowConfig(Config):
    DEFAULTS = {"title": "Territory Wars: Conquest", "width": 1200, "height": 820, "min_width": 960, "min_height": 700, "resizable": True, "fullscreen": False, "fps": 60}

class LayoutConfig(Config):
    DEFAULTS = {"button_width": 280, "button_height": 46, "small_button_height": 40, "panel_padding": 24, "element_gap": 12, "sidebar_width": 300, "board_gap": 26, "input_height": 44, "board_min": 360, "board_max": 552, "top_bar_y": 26, "board_y": 62, "drawer_max_w": 340, "icon_box_size": 40, "chat_btn_size": 42}

class FontConfig(Config):
    DEFAULTS = {"family": "georgia", "heading": 64, "subheading": 38, "subtitle": 22, "button": 24, "small_button": 19, "label": 15, "body": 17, "italic_body": 16, "small": 14, "small_bold": 13, "code": 48, "number": 32, "dice": 24}

class TimingConfig(Config):
    DEFAULTS = {"database_poll": 0.45, "dice_animation": 2.2, "dice_rotation": 0.8, "copy_feedback": 1.5, "ai_minimum_delay": 0.15, "default_turn_limit": 75, "default_ai_pace": 750}

class Palette(Config):
    DEFAULTS = {"ink": (43, 33, 24), "ink_secondary": (106, 88, 66), "crimson": (140, 47, 35), "gold": (217, 164, 0), "placeholder": (135, 118, 96), "grid_line": (120, 102, 82), "selection": (192, 38, 26), "sheet_fill": (255, 251, 238, 130), "board_fill": (255, 251, 238, 100), "oracle_fill": (255, 251, 238, 120), "card_fill": (255, 251, 238, 150), "dim_fill": (60, 40, 20, 145), "tones": lambda: {"Parchment": (239, 228, 204), "Ivory": (244, 239, 224), "Aged": (220, 203, 166), "Grey": (227, 222, 210)}, "player_colors": ((140, 47, 35), (39, 80, 122), (63, 107, 52), (176, 122, 28)), "terrain_fills": (None, (70, 110, 50, 76), (90, 80, 70, 96), (60, 110, 160, 102), (40, 30, 20, 210)), "action_outline_colors": lambda: {"claim": (47, 107, 47), "move": (39, 80, 122), "attack": (140, 47, 35)}, "player_hints": ("A solitary campaign — you against the map.", "A duel of two crowns.", "Three banners on the field.", "Four rivals, one map.")}

class UIConfig(Config):
    DEFAULTS = {"window": WindowConfig, "layout": LayoutConfig, "fonts": FontConfig, "timing": TimingConfig, "palette": Palette}

DEFAULT_CONFIG = UIConfig()