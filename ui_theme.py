#!/usr/bin/python3
# coding=utf-8
"""ui_theme.py — Cohesive 16-Bit Carved-Wood, Parchment & Antique-Brass RPG UI Toolkit."""
import math, pygame

WOOD_DARK    = (42, 26, 18)
WOOD_MID     = (86, 54, 34)
WOOD_LIGHT   = (136, 90, 54)
SLATE_PANEL  = (32, 26, 26)
PARCHMENT    = (242, 228, 198)
CREAM        = (248, 240, 220)
BRASS        = (224, 178, 72)
BRASS_BRIGHT = (252, 218, 108)
TERRACOTTA   = (218, 114, 62)
SAGE         = (114, 212, 128)
TURQUOISE    = (92, 220, 226)
CRIMSON      = (232, 68, 82)
MUTED_WARM   = (176, 162, 144)

def draw_rpg_panel(surf, rect, alpha=232, accent=BRASS, fill=SLATE_PANEL, rivets=True):
    r = pygame.Rect(rect)
    sh = pygame.Surface((r.width + 4, r.height + 4), pygame.SRCALPHA)
    pygame.draw.rect(sh, (0, 0, 0, min(140, alpha // 2)), (0, 0, r.width + 4, r.height + 4), border_radius=8)
    surf.blit(sh, (r.left - 1, r.top + 2))
    panel = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*fill, alpha), (0, 0, r.width, r.height), border_radius=7)
    pygame.draw.line(panel, (*WOOD_LIGHT, min(255, alpha)), (6, 3), (r.width - 7, 3), 1)
    pygame.draw.rect(panel, (*WOOD_DARK, min(255, alpha + 20)), (0, 0, r.width, r.height), 4, border_radius=7)
    pygame.draw.rect(panel, (*WOOD_MID, min(255, alpha + 20)), (2, 2, r.width - 4, r.height - 4), 2, border_radius=6)
    pygame.draw.rect(panel, (*accent, min(255, alpha + 20)), (4, 4, r.width - 8, r.height - 8), 1, border_radius=5)
    if rivets and r.width >= 60 and r.height >= 34:
        for (rx, ry) in ((8, 8), (r.width - 9, 8), (8, r.height - 9), (r.width - 9, r.height - 9)):
            pygame.draw.circle(panel, (*WOOD_DARK, 240), (rx, ry), 3)
            pygame.draw.circle(panel, (*accent, 255), (rx, ry), 2)
    surf.blit(panel, r.topleft)

def draw_ribbon_header(surf, font, text, cx, y, accent=BRASS):
    ts = font.render(text, True, CREAM)
    w, h = ts.get_width() + 48, ts.get_height() + 12
    x = cx - w // 2
    pygame.draw.polygon(surf, WOOD_MID, [(x - 12, y + 4), (x + 2, y + 4), (x + 2, y + h - 4), (x - 12, y + h - 4), (x - 5, y + h // 2)])
    pygame.draw.polygon(surf, WOOD_MID, [(x + w + 12, y + 4), (x + w - 2, y + 4), (x + w - 2, y + h - 4), (x + w + 12, y + h - 4), (x + w + 5, y + h // 2)])
    draw_rpg_panel(surf, (x, y, w, h), alpha=245, accent=accent, fill=(46, 30, 22), rivets=True)
    surf.blit(ts, (cx - ts.get_width() // 2, y + 6))

def draw_pixel_heart(surf, x, y, size=6, col=CRIMSON):
    pts = [(x, y + size), (x - size, y - size // 4), (x - size // 2, y - size), (x, y - size // 2), (x + size // 2, y - size), (x + size, y - size // 4)]
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, WOOD_DARK, pts, 1)

def draw_pixel_fig(surf, x, y):
    pygame.draw.circle(surf, (132, 74, 118), (x, y + 2), 5)
    pygame.draw.circle(surf, (176, 110, 152), (x - 1, y + 1), 2)
    pygame.draw.line(surf, SAGE, (x, y - 3), (x + 2, y - 6), 2)

def draw_pixel_essence(surf, x, y):
    pts = [(x, y - 6), (x + 5, y), (x, y + 6), (x - 5, y)]
    pygame.draw.polygon(surf, TURQUOISE, pts)
    pygame.draw.polygon(surf, CREAM, pts, 1)

def draw_pixel_bar(surf, x, y, w, h, ratio, fill_col, bg_col=(24, 18, 16)):
    ratio = max(0.0, min(1.0, float(ratio)))
    pygame.draw.rect(surf, bg_col, (x, y, w, h), border_radius=3)
    fw = int((w - 2) * ratio)
    if fw > 0:
        pygame.draw.rect(surf, fill_col, (x + 1, y + 1, fw, h - 2), border_radius=2)
        hi = (min(255, fill_col[0] + 35), min(255, fill_col[1] + 35), min(255, fill_col[2] + 35))
        pygame.draw.line(surf, hi, (x + 2, y + 2), (x + fw - 1, y + 2), 1)
    pygame.draw.rect(surf, WOOD_LIGHT, (x, y, w, h), 1, border_radius=3)

def draw_compass_rose(surf, cx, cy, rad, angle, arrow_col):
    pygame.draw.circle(surf, WOOD_DARK, (cx, cy), rad + 2)
    pygame.draw.circle(surf, (26, 22, 20), (cx, cy), rad)
    pygame.draw.circle(surf, BRASS, (cx, cy), rad, 2)
    for a in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        pygame.draw.line(surf, WOOD_LIGHT, (cx + int(math.cos(a) * (rad - 5)), cy + int(math.sin(a) * (rad - 5))),
                         (cx + int(math.cos(a) * (rad - 2)), cy + int(math.sin(a) * (rad - 2))), 1)
    pygame.draw.line(surf, arrow_col, (cx - int(math.cos(angle) * 4), cy - int(math.sin(angle) * 4)),
                     (cx + int(math.cos(angle) * (rad - 4)), cy + int(math.sin(angle) * (rad - 4))), 3)
    pygame.draw.circle(surf, BRASS_BRIGHT, (cx, cy), 3)
