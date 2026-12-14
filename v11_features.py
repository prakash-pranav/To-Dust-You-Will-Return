#!/usr/bin/python3
# coding=utf-8
"""
v11_features.py — Modular Pokémon / Zelda / Undertale Polish Systems (#2–#6):
  #2 Speaker-matched dialogue portraits & Undertale-style character voice pitches
  #3 Living biome weather particles + Pokémon-style slide-in region banners
  #4 Local Provisioner Shop items + Boss Phase 2 quotes + Battle entrance wipe FX
  #5 Field Guide / Bestiary metadata & renderer
  #6 Zelda-style Sanctuary Brazier Puzzle inside Sacred Temples (light 3 braziers to awaken Altar!)
"""

import math
import random
import pygame
from ui_theme import (
    WOOD_DARK, WOOD_MID, WOOD_LIGHT, SLATE_PANEL, PARCHMENT, CREAM,
    BRASS, BRASS_BRIGHT, TERRACOTTA, SAGE, TURQUOISE, CRIMSON, MUTED_WARM,
    draw_rpg_panel, draw_ribbon_header,
)

# ---------------------------------------------------------------------------
# #2. SPEAKER PORTRAIT MATCHING & UNDERTALE VOICE PITCHES
# ---------------------------------------------------------------------------
def classify_speaker(speaker_name):
    """Map any dialogue speaker string to (portrait_key, voice_sound_key)."""
    s = (speaker_name or "").lower()
    if "bacon" in s:        return ("boss_francis_bacon", "voice_boss")
    if "mother nature" in s or "ecology" in s: return ("mother_nature", "voice_soft")
    if "cartographer" in s: return ("boss_cartographer", "voice_boss")
    if "behemoth" in s:     return ("boss_behemoth", "voice_boss")
    if "sovereign" in s:    return ("boss_apex_sovereign", "voice_boss")
    if "nefesh" in s or "clay" in s: return ("clayman", "voice_clay")
    if "fox" in s or "stag" in s:    return ("fox", "voice_soft")
    if any(k in s for k in ("astronomer", "astrolabe", "imam", "mizan")): return ("astronomer", "voice_scholar")
    if any(k in s for k in ("ethicist", "archivist", "golem engineer", "kardashev", "coder")): return ("ethicist", "voice_scholar")
    if any(k in s for k in ("tracker", "scout", "canoe", "berry", "watershed", "bush", "ochre", "firekeeper")): return ("tracker", "voice_villager")
    if any(k in s for k in ("guardian", "elder", "monk", "francis", "sage", "cantor", "altar", "save star")): return ("wizard", "voice_elder")
    if any(k in s for k in ("scribe", "scholar", "tutor", "chronicler", "calligrapher", "keeper")): return ("scholar", "voice_scholar")
    if any(k in s for k in ("drone", "sentinel", "warden", "siphon", "harvester", "mine", "loom", "dam")): return ("mech", "voice_boss")
    return ("villager", "voice_villager")


def make_framed_portrait(sprite_surf, bg_col=(44, 34, 28), size=(74, 74)):
    """Place any character sprite nicely framed inside a warm 74x74 RPG portrait tile."""
    out = pygame.Surface(size)
    out.fill(bg_col)
    if sprite_surf is not None:
        iw, ih = sprite_surf.get_size()
        scale = min((size[0] - 10) / max(1, iw), (size[1] - 10) / max(1, ih))
        tw, th = max(8, int(iw * scale)), max(8, int(ih * scale))
        sp = pygame.transform.smoothscale(sprite_surf, (tw, th))
        out.blit(sp, ((size[0] - tw) // 2, (size[1] - th) // 2 + 2))
    return out


# ---------------------------------------------------------------------------
# #3. LIVING BIOME WEATHER & POKEMON-STYLE SLIDE-IN REGION BANNERS
# ---------------------------------------------------------------------------
BIOME_WEATHER = {
    "canaan":       {"kind": "mote",   "col": (245, 224, 148), "count": 26, "vx": (6, 18),    "vy": (8, 22),   "sz": (2, 3)},
    "india":        {"kind": "petal",  "col": (252, 168, 198), "count": 32, "vx": (14, 30),   "vy": (16, 32),  "sz": (3, 5)},
    "china":        {"kind": "leaf",   "col": (118, 206, 114), "count": 30, "vx": (-22, -8),  "vy": (14, 28),  "sz": (3, 5)},
    "canada":       {"kind": "snow",   "col": (235, 246, 255), "count": 46, "vx": (-12, 10),  "vy": (22, 42),  "sz": (2, 4)},
    "australia":    {"kind": "dust",   "col": (236, 148, 84),  "count": 34, "vx": (24, 48),   "vy": (4, 14),   "sz": (2, 3)},
    "arabia":       {"kind": "sand",   "col": (248, 214, 134), "count": 36, "vx": (26, 54),   "vy": (5, 16),   "sz": (2, 3)},
    "christianity": {"kind": "glow",   "col": (252, 232, 132), "count": 28, "vx": (-10, 10),  "vy": (-14, -4), "sz": (2, 4)},
    "spire":        {"kind": "spark",  "col": (118, 236, 248), "count": 32, "vx": (-8, 8),    "vy": (-22, -8), "sz": (2, 3)},
}


class BiomeWeatherSystem:
    def __init__(self, width=800, height=560):
        self.w, self.h = width, height
        self.wid = None
        self.motes = []
        self.banner_title = ""
        self.banner_sub = ""
        self.banner_timer = 0.0

    def set_biome(self, wid, title, subtitle):
        self.wid = wid
        cfg = BIOME_WEATHER.get(wid, BIOME_WEATHER["canaan"])
        self.motes = []
        for _ in range(cfg["count"]):
            self.motes.append({
                "x": random.uniform(0, self.w),
                "y": random.uniform(0, self.h),
                "vx": random.uniform(*cfg["vx"]),
                "vy": random.uniform(*cfg["vy"]),
                "sz": random.randint(*cfg["sz"]),
                "ph": random.uniform(0, math.tau),
            })
        self.banner_title = title
        self.banner_sub = subtitle
        self.banner_timer = 3.4

    def update(self, dt):
        if self.banner_timer > 0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        for m in self.motes:
            m["ph"] += dt * 2.2
            m["x"] = (m["x"] + (m["vx"] + math.sin(m["ph"]) * 9.0) * dt) % self.w
            m["y"] = (m["y"] + m["vy"] * dt) % self.h

    def draw_weather(self, screen):
        cfg = BIOME_WEATHER.get(self.wid, BIOME_WEATHER["canaan"])
        col = cfg["col"]
        kind = cfg["kind"]
        for m in self.motes:
            x, y, sz = int(m["x"]), int(m["y"]), m["sz"]
            if kind in ("leaf", "petal"):
                pygame.draw.ellipse(screen, col, (x, y, sz + 2, max(2, sz - 1)))
            elif kind in ("glow", "spark"):
                r = max(1, int(sz * (0.65 + 0.35 * math.sin(m["ph"] * 2.0))))
                pygame.draw.circle(screen, col, (x, y), r)
            else:
                pygame.draw.circle(screen, col, (x, y), sz)

    def draw_banner(self, screen, font_md, font_xs):
        if self.banner_timer <= 0:
            return
        # Smooth Pokémon-style slide-in from top-left, hold, then slide out!
        t = self.banner_timer
        if t > 2.9:
            prog = (3.4 - t) / 0.5
        elif t < 0.5:
            prog = t / 0.5
        else:
            prog = 1.0
        prog = max(0.0, min(1.0, prog))
        bw, bh = 310, 48
        bx = int(-bw + (bw + 16) * (1.0 - (1.0 - prog) ** 3))
        by = 58
        draw_rpg_panel(screen, (bx, by, bw, bh), alpha=232, accent=BRASS_BRIGHT, fill=(36, 24, 18), rivets=True)
        screen.blit(font_md.render(self.banner_title, True, BRASS_BRIGHT), (bx + 14, by + 7))
        screen.blit(font_xs.render(self.banner_sub[:42], True, PARCHMENT), (bx + 14, by + 28))


# ---------------------------------------------------------------------------
# #4. LOCAL PROVISIONER SHOP & BOSS PHASE 2 DATA
# ---------------------------------------------------------------------------
SHOP_ITEMS = [
    {"id": "fig",     "name": "Humus Fig",     "cost": 20, "col": SAGE,      "desc": "Restores +12 HP during battle or exploration."},
    {"id": "tea",     "name": "Wu-Wei Tea",    "cost": 35, "col": TURQUOISE, "desc": "Grants +2 Shield for 2 battle turns (calms impact)."},
    {"id": "incense", "name": "Lotus Incense", "cost": 45, "col": BRASS_BRIGHT, "desc": "Instantly adds +1 Convince progress in battle!"},
    {"id": "elixir",  "name": "Ochre Elixir",  "cost": 50, "col": TERRACOTTA, "desc": "Restores 100% Max HP in any crisis."},
]

BOSS_PHASE2_QUOTES = {
    "cartographer": "PHASE II — The Iron Cartographer's red grid intensifies! 'No frontier escapes my survey!'",
    "behemoth":     "PHASE II — The Extraction Behemoth's furnace roars! 'Unstoppable output! Feed the fire!'",
    "apex_sovereign": "PHASE II — The Apex Sovereign ascends above the clouds! 'Behold the severed Ladder!'",
}


# ---------------------------------------------------------------------------
# #6. ZELDA-STYLE SANCTUARY ALTAR BRAZIER PUZZLE (3 BRAZIERS PER TEMPLE)
# ---------------------------------------------------------------------------
def build_temple_braziers(wid, altar_pos):
    """Place 3 unlit sanctuary braziers cleanly flanking each temple's Sacred Altar."""
    if not altar_pos or wid == "spire":
        return []
    ax, ay = altar_pos
    return [
        {"x": ax - 84, "y": ay + 54, "lit": False},
        {"x": ax + 84, "y": ay + 54, "lit": False},
        {"x": ax,      "y": ay + 96, "lit": False},
    ]


def draw_temple_braziers(screen, braziers, tick):
    for b in braziers:
        bx, by = int(b["x"]), int(b["y"])
        # Carved stone pedestal bowl
        pygame.draw.ellipse(screen, (62, 54, 48), (bx - 13, by - 5, 26, 12))
        pygame.draw.ellipse(screen, BRASS if b["lit"] else WOOD_LIGHT, (bx - 13, by - 5, 26, 12), 2)
        if b["lit"]:
            fl = int(math.sin(tick * 0.25 + bx) * 2)
            pygame.draw.circle(screen, (255, 138, 38), (bx, by - 6), 8 + fl // 2)
            pygame.draw.circle(screen, (255, 238, 128), (bx, by - 9), 4)
        else:
            pygame.draw.circle(screen, (28, 24, 22), (bx, by - 1), 6)
