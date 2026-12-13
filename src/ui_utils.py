import random
import pygame
import pyperclip

def copy_to_clipboard(text):
    try:
        pyperclip.copy(text)
        return True
    except Exception:
        return False

def load_georgia_font(size, bold=False, italic=False):
    return pygame.font.SysFont("georgia", size, bold=bold, italic=italic)

def wrap_text(text, font, max_width):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = f"{cur} {word}".strip()
        if font.size(trial)[0] <= max_width or not cur: cur = trial
        else: lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines or [""]

class ParchmentRenderer:
    def __init__(self, tones):
        self.tones, self._cache_key, self._surface = tones, None, None

    def invalidate(self):
        self._cache_key = None

    def get(self, width, height, tone, grain):
        key = (width, height, tone, grain)
        if self._cache_key == key and self._surface is not None: return self._surface
        surf = pygame.Surface((width, height))
        surf.fill(self.tones.get(tone, self.tones["Parchment"]))
        stain = pygame.Surface((width, height), pygame.SRCALPHA)
        for cx, cy, rx, ry, alpha in [(int(width * 0.18), int(height * 0.82), 240, 170, 26), (int(width * 0.88), int(height * 0.12), 260, 180, 20)]:
            for step in range(6, 0, -1):
                frac = step / 6.0
                r = pygame.Rect(cx - int(rx * frac), cy - int(ry * frac), int(rx * 2 * frac), int(ry * 2 * frac))
                pygame.draw.ellipse(stain, (120, 80, 30, int(alpha * (1.0 - frac * 0.85))), r)
        surf.blit(stain, (0, 0))
        if grain > 0:
            grain_surf, rng = pygame.Surface((width, height), pygame.SRCALPHA), random.Random(42)
            dot_alpha = max(6, min(42, int(grain * 0.4)))
            for _ in range(min(int((width * height) / 140 * (grain / 50.0)), 14000)):
                grain_surf.set_at((rng.randrange(width), rng.randrange(height)), (96, 71, 41, dot_alpha))
            for _ in range(int(60 * (grain / 50.0))):
                x, y, ln = rng.randrange(width), rng.randrange(height), rng.randint(12, 48)
                pygame.draw.line(grain_surf, (115, 84, 51, max(4, dot_alpha // 2)), (x, y), (x + ln, y + rng.randint(-3, 3)), 1)
            surf.blit(grain_surf, (0, 0))
        fold = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.line(fold, (60, 40, 20, 18), (width // 2, 0), (width // 2, height), 4)
        pygame.draw.line(fold, (60, 40, 20, 14), (0, height // 2), (width, height // 2), 4)
        surf.blit(fold, (0, 0))
        vig = pygame.Surface((width, height), pygame.SRCALPHA)
        for i in range(18):
            rect = pygame.Rect(i * 4, i * 4, width - i * 8, height - i * 8)
            if rect.width > 0 and rect.height > 0: pygame.draw.rect(vig, (65, 42, 18, int(52 * ((1.0 - i / 18.0) ** 2))), rect, 5)
        surf.blit(vig, (0, 0))
        self._cache_key, self._surface = key, surf
        return surf