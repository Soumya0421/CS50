import math
import pygame

ICON_COLORS = {"ink": (43, 33, 24), "terrain_ink": (75, 62, 46), "forest": (58, 92, 45), "mtn_dark": (105, 95, 84), "mtn_light": (125, 114, 100), "water": (44, 88, 128), "brick": (195, 178, 148)}

def draw_dashed_rect(surf, color, rect, width=2, dash_len=6, gap_len=4):
    x1, y1, x2, y2, step = rect.left, rect.top, rect.right - 1, rect.bottom - 1, dash_len + gap_len
    for (sx, sy), (ex, ey) in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        dx, dy = ex - sx, ey - sy
        dist = math.hypot(dx, dy)
        if dist == 0: continue
        ux, uy, pos = dx / dist, dy / dist, 0.0
        while pos < dist:
            end_pos = min(dist, pos + dash_len)
            pygame.draw.line(surf, color, (int(sx + ux * pos), int(sy + uy * pos)), (int(sx + ux * end_pos), int(sy + uy * end_pos)), width)
            pos += step

def draw_ornament(surf, cx, cy, width, color, gap=34, diamond_r=7, pip_offset=22, pip_r=3, line_w=2):
    half = width // 2
    pygame.draw.line(surf, color, (cx - half, cy), (cx - gap, cy), line_w)
    pygame.draw.line(surf, color, (cx + gap, cy), (cx + half, cy), line_w)
    pygame.draw.polygon(surf, color, [(cx, cy - diamond_r), (cx + diamond_r, cy), (cx, cy + diamond_r), (cx - diamond_r, cy)], line_w)
    pygame.draw.circle(surf, color, (cx - pip_offset, cy), pip_r, line_w)
    pygame.draw.circle(surf, color, (cx + pip_offset, cy), pip_r, line_w)

def draw_icon(surf, name, cx, cy, size, color, angle_deg=0.0):
    r, w = max(4, size // 2), max(1, round(size / 14))
    if angle_deg != 0.0:
        tmp = pygame.Surface((size + 8, size + 8), pygame.SRCALPHA)
        draw_icon(tmp, name, (size + 8) // 2, (size + 8) // 2, size, color, 0.0)
        rot = pygame.transform.rotozoom(tmp, angle_deg, 1.0)
        surf.blit(rot, rot.get_rect(center=(cx, cy))); return
    if name == "d20":
        pts = [(cx + int(r * math.cos(math.radians(a))), cy + int(r * math.sin(math.radians(a)))) for a in (-90, -30, 30, 90, 150, 210)]
        inner = [(cx, cy - int(r * 0.55)), (cx + int(r * 0.52), cy + int(r * 0.35)), (cx - int(r * 0.52), cy + int(r * 0.35))]
        pygame.draw.polygon(surf, color, pts, w); pygame.draw.polygon(surf, color, inner, w)
        for p, q in ((pts[0], inner[0]), (pts[1], inner[1]), (pts[5], inner[2]), (pts[3], inner[1]), (pts[3], inner[2])): pygame.draw.line(surf, color, p, q, w)
    elif name == "hour":
        ty, by, lx, rx = cy - r + 2, cy + r - 2, cx - int(r * 0.65), cx + int(r * 0.65)
        pygame.draw.line(surf, color, (lx, ty), (rx, ty), w + 1); pygame.draw.line(surf, color, (lx, by), (rx, by), w + 1)
        pygame.draw.lines(surf, color, False, [(lx + 2, ty), (cx, cy), (lx + 2, by)], w)
        pygame.draw.lines(surf, color, False, [(rx - 2, ty), (cx, cy), (rx - 2, by)], w)
    elif name == "gem":
        pts = [(cx - int(r * 0.55), cy - int(r * 0.7)), (cx + int(r * 0.55), cy - int(r * 0.7)), (cx + int(r * 0.9), cy - int(r * 0.15)), (cx, cy + int(r * 0.85)), (cx - int(r * 0.9), cy - int(r * 0.15))]
        ml, mr = (cx - int(r * 0.3), cy - int(r * 0.15)), (cx + int(r * 0.3), cy - int(r * 0.15))
        pygame.draw.polygon(surf, color, pts, w)
        for p, q in ((pts[4], pts[2]), (pts[0], ml), (pts[1], mr), (ml, pts[3]), (mr, pts[3])): pygame.draw.line(surf, color, p, q, w)
    elif name == "helm":
        rect = pygame.Rect(cx - int(r * 0.7), cy - int(r * 0.75), int(r * 1.4), int(r * 1.35))
        pygame.draw.arc(surf, color, rect, 0, math.pi, w + 1)
        pygame.draw.line(surf, color, (rect.left, cy), (rect.left, cy + int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (rect.right, cy), (rect.right, cy + int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (cx, cy - int(r * 0.85)), (cx, cy + int(r * 0.1)), w)
        pygame.draw.line(surf, color, (cx - int(r * 0.45), cy + int(r * 0.15)), (cx + int(r * 0.45), cy + int(r * 0.15)), w + 1)
    elif name == "crown":
        pts = [(cx - int(r * 0.8), cy + int(r * 0.55)), (cx - int(r * 0.9), cy - int(r * 0.45)), (cx - int(r * 0.35), cy + int(r * 0.05)), (cx, cy - int(r * 0.7)), (cx + int(r * 0.35), cy + int(r * 0.05)), (cx + int(r * 0.9), cy - int(r * 0.45)), (cx + int(r * 0.8), cy + int(r * 0.55))]
        pygame.draw.polygon(surf, color, pts, w)
        pygame.draw.line(surf, color, (cx - int(r * 0.8), cy + int(r * 0.8)), (cx + int(r * 0.8), cy + int(r * 0.8)), w + 1)
    elif name == "scroll":
        rect = pygame.Rect(cx - int(r * 0.65), cy - int(r * 0.8), int(r * 1.3), int(r * 1.6))
        pygame.draw.rect(surf, color, rect, w, border_radius=3)
        for dy in (-0.35, 0.0, 0.35): pygame.draw.line(surf, color, (rect.left + 4, cy + int(r * dy)), (rect.right - 4, cy + int(r * dy)), w)
    elif name in ("horn", "horn_off"):
        pts = [(cx - int(r * 0.8), cy + int(r * 0.15)), (cx + int(r * 0.6), cy - int(r * 0.65)), (cx + int(r * 0.8), cy - int(r * 0.4)), (cx + int(r * 0.8), cy + int(r * 0.4)), (cx + int(r * 0.6), cy + int(r * 0.65)), (cx - int(r * 0.8), cy + int(r * 0.35))]
        pygame.draw.polygon(surf, color, pts, w)
        if name == "horn_off": pygame.draw.line(surf, color, (cx - r, cy - r), (cx + r, cy + r), w + 1)
    elif name == "book":
        pygame.draw.rect(surf, color, pygame.Rect(cx - int(r * 0.85), cy - int(r * 0.7), int(r * 0.85), int(r * 1.4)), w, border_radius=2)
        pygame.draw.rect(surf, color, pygame.Rect(cx, cy - int(r * 0.7), int(r * 0.85), int(r * 1.4)), w, border_radius=2)
    elif name == "sword":
        pygame.draw.line(surf, color, (cx - int(r * 0.65), cy + int(r * 0.65)), (cx + int(r * 0.75), cy - int(r * 0.75)), w + 1)
        pygame.draw.line(surf, color, (cx - int(r * 0.55), cy + int(r * 0.1)), (cx - int(r * 0.1), cy + int(r * 0.55)), w + 1)
    elif name == "shield":
        pts = [(cx, cy - int(r * 0.85)), (cx + int(r * 0.75), cy - int(r * 0.5)), (cx + int(r * 0.65), cy + int(r * 0.25)), (cx, cy + int(r * 0.85)), (cx - int(r * 0.65), cy + int(r * 0.25)), (cx - int(r * 0.75), cy - int(r * 0.5))]
        pygame.draw.polygon(surf, color, pts, w)
    elif name == "banner":
        px = cx - int(r * 0.55)
        pygame.draw.line(surf, color, (px, cy - int(r * 0.85)), (px, cy + int(r * 0.85)), w + 1)
        pygame.draw.polygon(surf, color, [(px, cy - int(r * 0.8)), (cx + int(r * 0.75), cy - int(r * 0.8)), (cx + int(r * 0.45), cy - int(r * 0.35)), (cx + int(r * 0.75), cy + int(r * 0.1)), (px, cy + int(r * 0.1))], w)
    elif name == "boot":
        pts = [(cx - int(r * 0.45), cy - int(r * 0.75)), (cx + int(r * 0.1), cy - int(r * 0.75)), (cx + int(r * 0.1), cy + int(r * 0.15)), (cx + int(r * 0.75), cy + int(r * 0.35)), (cx + int(r * 0.75), cy + int(r * 0.75)), (cx - int(r * 0.65), cy + int(r * 0.75)), (cx - int(r * 0.65), cy + int(r * 0.2)), (cx - int(r * 0.45), cy)]
        pygame.draw.polygon(surf, color, pts, w)
    elif name == "eye":
        pygame.draw.ellipse(surf, color, pygame.Rect(cx - int(r * 0.9), cy - int(r * 0.55), int(r * 1.8), int(r * 1.1)), w)
        pygame.draw.circle(surf, color, (cx, cy), max(2, int(r * 0.3)), w)

def draw_terrain_glyph(surf, terrain, rect, colors=ICON_COLORS):
    cx, cy, s, ink = rect.centerx, rect.centery, rect.width, colors["terrain_ink"]
    if terrain == 1:
        r = max(3, s // 7)
        for pos in ((cx, cy - r), (cx - r, cy), (cx + r, cy)): pygame.draw.circle(surf, colors["forest"], pos, r)
        pygame.draw.line(surf, ink, (cx, cy + 2), (cx, cy + r + 4), 2)
    elif terrain == 2:
        pts1 = [(cx - s // 4, cy + s // 5), (cx - s // 12, cy - s // 5), (cx + s // 8, cy + s // 5)]
        pts2 = [(cx, cy + s // 5), (cx + s // 6, cy - s // 7), (cx + s // 3, cy + s // 5)]
        pygame.draw.polygon(surf, colors["mtn_dark"], pts1); pygame.draw.polygon(surf, ink, pts1, 1)
        pygame.draw.polygon(surf, colors["mtn_light"], pts2); pygame.draw.polygon(surf, ink, pts2, 1)
    elif terrain == 3:
        for dy in (-4, 4): pygame.draw.lines(surf, colors["water"], False, [(cx + int(k * s * 0.09), cy + dy + (2 if k % 2 == 0 else -2)) for k in range(-3, 4)], 2)
    elif terrain == 4:
        brick, pad = colors["brick"], max(4, s // 6)
        inner = rect.inflate(-pad * 2, -pad * 2)
        pygame.draw.rect(surf, brick, inner, 1)
        pygame.draw.line(surf, brick, (inner.left, inner.centery), (inner.right, inner.centery), 1)
        pygame.draw.line(surf, brick, (inner.centerx, inner.top), (inner.centerx, inner.centery), 1)
        pygame.draw.line(surf, brick, (inner.left + inner.width // 3, inner.centery), (inner.left + inner.width // 3, inner.bottom), 1)
        pygame.draw.line(surf, brick, (inner.left + 2 * inner.width // 3, inner.centery), (inner.left + 2 * inner.width // 3, inner.bottom), 1)

def draw_unit_piece(surf, troops, rect, color, outline=ICON_COLORS["ink"]):
    cx, cy, r = rect.centerx, rect.centery + 1, max(6, rect.width // 4)
    if troops >= 8: pts = [(cx, cy - r), (cx + r + 2, cy - r // 2), (cx + r // 2, cy), (cx + r, cy + r), (cx, cy + r // 2), (cx - r, cy + r), (cx - r // 2, cy), (cx - r - 2, cy - r // 2)]
    elif troops >= 5: pts = [(cx - r, cy + r), (cx - r, cy - r // 2), (cx - r // 3, cy), (cx, cy - r - 1), (cx + r // 3, cy), (cx + r, cy - r // 2), (cx + r, cy + r)]
    elif troops >= 3: pts = [(cx - r + 1, cy + r), (cx - r + 2, cy - r // 3), (cx - 1, cy - r), (cx + r, cy - r // 3), (cx + r // 3, cy + r // 5), (cx + r - 1, cy + r)]
    else:
        pygame.draw.circle(surf, color, (cx, cy - r // 2), max(3, r // 2))
        pygame.draw.circle(surf, outline, (cx, cy - r // 2), max(3, r // 2), 1)
        pts = [(cx - r + 2, cy + r), (cx, cy - 1), (cx + r - 2, cy + r)]
    pygame.draw.polygon(surf, color, pts); pygame.draw.polygon(surf, outline, pts, 1)

def draw_fort_badge(surf, level, rect, font, color=ICON_COLORS["ink"], offset=4):
    x, y = rect.left + offset, rect.top + offset
    pygame.draw.rect(surf, color, (x, y + 3, 7, 6))
    pygame.draw.rect(surf, color, (x, y, 2, 3))
    pygame.draw.rect(surf, color, (x + 5, y, 2, 3))
    if level > 1: surf.blit(font.render(str(level), True, color), (x + 9, y - 2))