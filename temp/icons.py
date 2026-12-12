"""Hand-inked vector icons, terrain glyphs, and unit silhouettes drawn with Pygame."""

from __future__ import annotations

import math
from typing import Tuple

import pygame

Color = Tuple[int, int, int]


def draw_dashed_rect(
    surf: pygame.Surface,
    color: Color,
    rect: pygame.Rect,
    width: int = 2,
    dash_len: int = 6,
    gap_len: int = 4,
) -> None:
    """Draw a dashed rectangle outline."""
    x1, y1 = rect.left, rect.top
    x2, y2 = rect.right - 1, rect.bottom - 1
    edges = [
        ((x1, y1), (x2, y1)),
        ((x2, y1), (x2, y2)),
        ((x2, y2), (x1, y2)),
        ((x1, y2), (x1, y1)),
    ]
    step = dash_len + gap_len
    for (sx, sy), (ex, ey) in edges:
        dx, dy = ex - sx, ey - sy
        dist = math.hypot(dx, dy)
        if dist == 0:
            continue
        ux, uy = dx / dist, dy / dist
        pos = 0.0
        while pos < dist:
            end_pos = min(dist, pos + dash_len)
            p1 = (int(sx + ux * pos), int(sy + uy * pos))
            p2 = (int(sx + ux * end_pos), int(sy + uy * end_pos))
            pygame.draw.line(surf, color, p1, p2, width)
            pos += step


def draw_ornament(surf: pygame.Surface, cx: int, cy: int, width: int, color: Color) -> None:
    """Draw the parchment ornamental rule with center diamond and flanking pips."""
    half = width // 2
    gap = 34
    pygame.draw.line(surf, color, (cx - half, cy), (cx - gap, cy), 2)
    pygame.draw.line(surf, color, (cx + gap, cy), (cx + half, cy), 2)
    diamond = [(cx, cy - 7), (cx + 7, cy), (cx, cy + 7), (cx - 7, cy)]
    pygame.draw.polygon(surf, color, diamond, 2)
    pygame.draw.circle(surf, color, (cx - 22, cy), 3, 2)
    pygame.draw.circle(surf, color, (cx + 22, cy), 3, 2)


def draw_icon(
    surf: pygame.Surface,
    name: str,
    cx: int,
    cy: int,
    size: int,
    color: Color,
    angle_deg: float = 0.0,
) -> None:
    """Draw a named vector icon centered at (cx, cy) scaled to `size`."""
    r = max(4, size // 2)
    w = max(1, round(size / 14))

    if angle_deg != 0.0:
        tmp = pygame.Surface((size + 8, size + 8), pygame.SRCALPHA)
        draw_icon(tmp, name, (size + 8) // 2, (size + 8) // 2, size, color, 0.0)
        rot = pygame.transform.rotozoom(tmp, angle_deg, 1.0)
        rect = rot.get_rect(center=(cx, cy))
        surf.blit(rot, rect)
        return

    if name == "d20":
        pts = [
            (cx + int(r * math.cos(math.radians(a))), cy + int(r * math.sin(math.radians(a))))
            for a in (-90, -30, 30, 90, 150, 210)
        ]
        pygame.draw.polygon(surf, color, pts, w)
        inner = [
            (cx, cy - int(r * 0.55)),
            (cx + int(r * 0.52), cy + int(r * 0.35)),
            (cx - int(r * 0.52), cy + int(r * 0.35)),
        ]
        pygame.draw.polygon(surf, color, inner, w)
        pygame.draw.line(surf, color, pts[0], inner[0], w)
        pygame.draw.line(surf, color, pts[1], inner[1], w)
        pygame.draw.line(surf, color, pts[5], inner[2], w)
        pygame.draw.line(surf, color, pts[3], inner[1], w)
        pygame.draw.line(surf, color, pts[3], inner[2], w)

    elif name == "hour":
        top_y, bot_y = cy - r + 2, cy + r - 2
        left_x, right_x = cx - int(r * 0.65), cx + int(r * 0.65)
        pygame.draw.line(surf, color, (left_x, top_y), (right_x, top_y), w + 1)
        pygame.draw.line(surf, color, (left_x, bot_y), (right_x, bot_y), w + 1)
        pygame.draw.lines(
            surf,
            color,
            False,
            [(left_x + 2, top_y), (cx, cy), (left_x + 2, bot_y)],
            w,
        )
        pygame.draw.lines(
            surf,
            color,
            False,
            [(right_x - 2, top_y), (cx, cy), (right_x - 2, bot_y)],
            w,
        )

    elif name == "gem":
        pts = [
            (cx - int(r * 0.55), cy - int(r * 0.7)),
            (cx + int(r * 0.55), cy - int(r * 0.7)),
            (cx + int(r * 0.9), cy - int(r * 0.15)),
            (cx, cy + int(r * 0.85)),
            (cx - int(r * 0.9), cy - int(r * 0.15)),
        ]
        pygame.draw.polygon(surf, color, pts, w)
        pygame.draw.line(surf, color, pts[4], pts[2], w)
        pygame.draw.line(surf, color, pts[0], (cx - int(r * 0.3), cy - int(r * 0.15)), w)
        pygame.draw.line(surf, color, pts[1], (cx + int(r * 0.3), cy - int(r * 0.15)), w)
        pygame.draw.line(surf, color, (cx - int(r * 0.3), cy - int(r * 0.15)), pts[3], w)
        pygame.draw.line(surf, color, (cx + int(r * 0.3), cy - int(r * 0.15)), pts[3], w)

    elif name == "helm":
        rect = pygame.Rect(cx - int(r * 0.7), cy - int(r * 0.75), int(r * 1.4), int(r * 1.35))
        pygame.draw.arc(surf, color, rect, 0, math.pi, w + 1)
        pygame.draw.line(surf, color, (rect.left, cy), (rect.left, cy + int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (rect.right, cy), (rect.right, cy + int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (cx, cy - int(r * 0.85)), (cx, cy + int(r * 0.1)), w)
        pygame.draw.line(surf, color, (cx - int(r * 0.45), cy + int(r * 0.15)), (cx + int(r * 0.45), cy + int(r * 0.15)), w + 1)

    elif name == "crown":
        pts = [
            (cx - int(r * 0.8), cy + int(r * 0.55)),
            (cx - int(r * 0.9), cy - int(r * 0.45)),
            (cx - int(r * 0.35), cy + int(r * 0.05)),
            (cx, cy - int(r * 0.7)),
            (cx + int(r * 0.35), cy + int(r * 0.05)),
            (cx + int(r * 0.9), cy - int(r * 0.45)),
            (cx + int(r * 0.8), cy + int(r * 0.55)),
        ]
        pygame.draw.polygon(surf, color, pts, w)
        pygame.draw.line(surf, color, (cx - int(r * 0.8), cy + int(r * 0.8)), (cx + int(r * 0.8), cy + int(r * 0.8)), w + 1)

    elif name == "scroll":
        rect = pygame.Rect(cx - int(r * 0.65), cy - int(r * 0.8), int(r * 1.3), int(r * 1.6))
        pygame.draw.rect(surf, color, rect, w, border_radius=3)
        for dy in (-0.35, 0.0, 0.35):
            y = cy + int(r * dy)
            pygame.draw.line(surf, color, (rect.left + 4, y), (rect.right - 4, y), w)

    elif name in ("horn", "horn_off"):
        pts = [
            (cx - int(r * 0.8), cy + int(r * 0.15)),
            (cx + int(r * 0.6), cy - int(r * 0.65)),
            (cx + int(r * 0.8), cy - int(r * 0.4)),
            (cx + int(r * 0.8), cy + int(r * 0.4)),
            (cx + int(r * 0.6), cy + int(r * 0.65)),
            (cx - int(r * 0.8), cy + int(r * 0.35)),
        ]
        pygame.draw.polygon(surf, color, pts, w)
        if name == "horn_off":
            pygame.draw.line(surf, color, (cx - r, cy - r), (cx + r, cy + r), w + 1)

    elif name == "book":
        left_rect = pygame.Rect(cx - int(r * 0.85), cy - int(r * 0.7), int(r * 0.85), int(r * 1.4))
        right_rect = pygame.Rect(cx, cy - int(r * 0.7), int(r * 0.85), int(r * 1.4))
        pygame.draw.rect(surf, color, left_rect, w, border_radius=2)
        pygame.draw.rect(surf, color, right_rect, w, border_radius=2)

    elif name == "sword":
        pygame.draw.line(surf, color, (cx - int(r * 0.65), cy + int(r * 0.65)), (cx + int(r * 0.75), cy - int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (cx - int(r * 0.55), cy + int(r * 0.1)), (cx - int(r * 0.1), cy + int(r * 0.55)), w + 1)

    elif name == "shield":
        pts = [
            (cx, cy - int(r * 0.85)),
            (cx + int(r * 0.75), cy - int(r * 0.5)),
            (cx + int(r * 0.65), cy + int(r * 0.25)),
            (cx, cy + int(r * 0.85)),
            (cx - int(r * 0.65), cy + int(r * 0.25)),
            (cx - int(r * 0.75), cy - int(r * 0.5)),
        ]
        pygame.draw.polygon(surf, color, pts, w)

    elif name == "banner":
        px = cx - int(r * 0.55)
        pygame.draw.line(surf, color, (px, cy - int(r * 0.85)), (px, cy + int(r * 0.85)), w + 1)
        flag = [
            (px, cy - int(r * 0.8)),
            (cx + int(r * 0.75), cy - int(r * 0.8)),
            (cx + int(r * 0.45), cy - int(r * 0.35)),
            (cx + int(r * 0.75), cy + int(r * 0.1)),
            (px, cy + int(r * 0.1)),
        ]
        pygame.draw.polygon(surf, color, flag, w)

    elif name == "boot":
        pts = [
            (cx - int(r * 0.45), cy - int(r * 0.75)),
            (cx + int(r * 0.1), cy - int(r * 0.75)),
            (cx + int(r * 0.1), cy + int(r * 0.15)),
            (cx + int(r * 0.75), cy + int(r * 0.35)),
            (cx + int(r * 0.75), cy + int(r * 0.75)),
            (cx - int(r * 0.65), cy + int(r * 0.75)),
            (cx - int(r * 0.65), cy + int(r * 0.2)),
            (cx - int(r * 0.45), cy),
        ]
        pygame.draw.polygon(surf, color, pts, w)

    elif name == "eye":
        rect = pygame.Rect(cx - int(r * 0.9), cy - int(r * 0.55), int(r * 1.8), int(r * 1.1))
        pygame.draw.ellipse(surf, color, rect, w)
        pygame.draw.circle(surf, color, (cx, cy), max(2, int(r * 0.3)), w)


def draw_terrain_glyph(surf: pygame.Surface, terrain: int, rect: pygame.Rect) -> None:
    """Draw hand-inked terrain icon on an unoccupied tile."""
    cx, cy = rect.centerx, rect.centery
    s = rect.width
    ink = (75, 62, 46)

    if terrain == 1:  # Forest (stylized tree cluster)
        r = max(3, s // 7)
        pygame.draw.circle(surf, (58, 92, 45), (cx, cy - r), r)
        pygame.draw.circle(surf, (58, 92, 45), (cx - r, cy), r)
        pygame.draw.circle(surf, (58, 92, 45), (cx + r, cy), r)
        pygame.draw.line(surf, ink, (cx, cy + 2), (cx, cy + r + 4), 2)
    elif terrain == 2:  # Mountain (twin peaks)
        pts = [(cx - s // 4, cy + s // 5), (cx - s // 12, cy - s // 5), (cx + s // 8, cy + s // 5)]
        pygame.draw.polygon(surf, (105, 95, 84), pts)
        pygame.draw.polygon(surf, ink, pts, 1)
        pts2 = [(cx, cy + s // 5), (cx + s // 6, cy - s // 7), (cx + s // 3, cy + s // 5)]
        pygame.draw.polygon(surf, (125, 114, 100), pts2)
        pygame.draw.polygon(surf, ink, pts2, 1)
    elif terrain == 3:  # Water (two wavy lines)
        col = (44, 88, 128)
        for dy in (-4, 4):
            pts = []
            for k in range(-3, 4):
                x = cx + int(k * s * 0.09)
                y = cy + dy + (2 if k % 2 == 0 else -2)
                pts.append((x, y))
            pygame.draw.lines(surf, col, False, pts, 2)
    elif terrain == 4:  # Wall (masonry grid)
        brick = (195, 178, 148)
        pad = max(4, s // 6)
        inner = rect.inflate(-pad * 2, -pad * 2)
        pygame.draw.rect(surf, brick, inner, 1)
        pygame.draw.line(surf, brick, (inner.left, inner.centery), (inner.right, inner.centery), 1)
        pygame.draw.line(surf, brick, (inner.centerx, inner.top), (inner.centerx, inner.centery), 1)
        pygame.draw.line(surf, brick, (inner.left + inner.width // 3, inner.centery), (inner.left + inner.width // 3, inner.bottom), 1)
        pygame.draw.line(surf, brick, (inner.left + 2 * inner.width // 3, inner.centery), (inner.left + 2 * inner.width // 3, inner.bottom), 1)


def draw_unit_piece(surf: pygame.Surface, troops: int, rect: pygame.Rect, color: Color) -> None:
    """Draw a chess/warband silhouette scaled by troop tier: pawn(1-2), knight(3-4), queen(5-7), dragon(8+)."""
    cx, cy = rect.centerx, rect.centery + 1
    r = max(6, rect.width // 4)
    outline = (43, 33, 24)

    if troops >= 8:  # Dragon / winged crest
        pts = [
            (cx, cy - r),
            (cx + r + 2, cy - r // 2),
            (cx + r // 2, cy),
            (cx + r, cy + r),
            (cx, cy + r // 2),
            (cx - r, cy + r),
            (cx - r // 2, cy),
            (cx - r - 2, cy - r // 2),
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, outline, pts, 1)
    elif troops >= 5:  # Crowned Queen
        pts = [
            (cx - r, cy + r),
            (cx - r, cy - r // 2),
            (cx - r // 3, cy),
            (cx, cy - r - 1),
            (cx + r // 3, cy),
            (cx + r, cy - r // 2),
            (cx + r, cy + r),
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, outline, pts, 1)
    elif troops >= 3:  # Knight / Warhorse crest
        pts = [
            (cx - r + 1, cy + r),
            (cx - r + 2, cy - r // 3),
            (cx - 1, cy - r),
            (cx + r, cy - r // 3),
            (cx + r // 3, cy + r // 5),
            (cx + r - 1, cy + r),
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, outline, pts, 1)
    else:  # Pawn / Foot soldier
        pygame.draw.circle(surf, color, (cx, cy - r // 2), max(3, r // 2))
        pygame.draw.circle(surf, outline, (cx, cy - r // 2), max(3, r // 2), 1)
        body = [(cx - r + 2, cy + r), (cx, cy - 1), (cx + r - 2, cy + r)]
        pygame.draw.polygon(surf, color, body)
        pygame.draw.polygon(surf, outline, body, 1)


def draw_fort_badge(surf: pygame.Surface, level: int, rect: pygame.Rect, font: pygame.font.Font) -> None:
    """Draw a tiny rook turret icon + optional level number in the top-left of a cell."""
    x = rect.left + 4
    y = rect.top + 4
    ink = (43, 33, 24)
    # Tiny battlement rook
    pygame.draw.rect(surf, ink, (x, y + 3, 7, 6))
    pygame.draw.rect(surf, ink, (x, y, 2, 3))
    pygame.draw.rect(surf, ink, (x + 5, y, 2, 3))
    if level > 1:
        txt = font.render(str(level), True, ink)
        surf.blit(txt, (x + 9, y - 2))
