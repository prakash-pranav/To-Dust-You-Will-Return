#!/usr/bin/python3
# coding=utf-8
"""
TO DUST YOU WILL RETURN — Demo
- Verified 2.5D Pokemon/Zelda/Undertale physics (angled house polygons, continuous cliffs, solid bridge railings)
- Full 16-bit carved-wood, parchment & antique-brass RPG UI overhaul (ui_theme.py)
- Full Homepage Menu (Continue, New Journey, 3-Slot Load Menu, Controls & Audio, Credits) + [Esc] Pause Menu
- Full 3-Slot Save & Load Progress (savegame_slot1..3.json) + Auto-Save at every Sanctuary SAVE Star
- [J] Objectives & Missions Hub (3 Tabs: Main Story / 24 Side Quests / Mantle Relics) + Compass Quest Pinning
- 24 Regional Side Quests (3 per region across all 8 worlds) with live ! / ... / ★ NPC markers
- Procedural 16-bit Music Engine (music_engine.py): 8 unique region ambient themes + Title, Battle & Boss songs ([B] mute)
"""

import asyncio
import json
import math
import os
import random
import struct
import sys
import time
import pygame
from pygame.locals import *

from rpg_physics import (
    TileType, TileCollisionMap, PhysicsBody, RPGCamera,
    find_path_astar, resolve_entity_separation, draw_physics_debug,
)
from world_geometry import (
    SRC_W, SRC_H, WORLD_SCALE, WORLD_W, WORLD_H, GRID_COLS, GRID_ROWS, TILE_PX,
    WORLD_GEOMETRY, s2w, s2w_rect, build_region_physics, get_interior_spec,
)
from world_lore import WORLDS, WORLD_BY_ID, CUSTOM_BOSSES, CPB_RIDDLES
from quests_data import SIDE_QUESTS, QUESTS_BY_ID
from music_engine import MusicManager
from v11_features import (
    classify_speaker, make_framed_portrait, BiomeWeatherSystem,
    SHOP_ITEMS, BOSS_PHASE2_QUOTES, build_temple_braziers, draw_temple_braziers,
)
from cutscenes import CutscenePlayer
from v13_systems import (
    GAME_TITLE, GAME_SUBTITLE, REGION_ORDER, REGION_INDEX, REQUIRED_RELIC_BY_REGION,
    SHORT_REGION_INTROS, is_region_unlocked, load_settings, save_settings,
    BOSS_BUBBLES, draw_speech_bubble, WORLD_INSPECTABLES, draw_shop_sign,
    draw_dash_pips, WITS_ROUNDS, safe_wrap_lines, fit_text,
)
from ui_theme import (
    WOOD_DARK, WOOD_MID, WOOD_LIGHT, SLATE_PANEL, PARCHMENT, CREAM,
    BRASS, BRASS_BRIGHT, TERRACOTTA, SAGE, TURQUOISE, CRIMSON, MUTED_WARM,
    draw_rpg_panel, draw_ribbon_header, draw_pixel_heart, draw_pixel_fig,
    draw_pixel_essence, draw_pixel_bar, draw_compass_rose,
)

IS_WEB = (sys.platform == 'emscripten')
WIDTH, HEIGHT = 800, 560
FPS = 60

BLACK = (0, 0, 0)
WHITE = CREAM
YELLOW = BRASS_BRIGHT
ORANGE = TERRACOTTA
CYAN = TURQUOISE
GREEN = SAGE
RED = CRIMSON
GOLD = BRASS
PURPLE = (186, 126, 248)
MUTED = MUTED_WARM
DARK_UI = SLATE_PANEL

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ART_DIRS = [
    os.path.join(BASE_DIR, "art"),
    os.path.join(BASE_DIR, "art", "sheets"),
    os.path.join(BASE_DIR, "art", "overheads"),
    os.path.join(BASE_DIR, "assets"),
    BASE_DIR,
]

PROLOGUE_SCENES = [
    ("PROLOGUE I — THE LEDGE OF HALF DOME (CPB p. 1)", [
        "You wake as CLAY (Ha'adam) — shaped from dark fertile topsoil, wearing a worn traveler's cloak.",
        "Below you breathes the HUMUS: living watersheds, roots, wild kin, and mortal limits.",
        "Above you rises THE LADDER: a gleaming spire of conduits promising to conquer disease, scarcity, and death."
    ], CYAN),
    ("PROLOGUE II — NEFESH, THE CLAY GOLEM (CPB p. 34)", [
        "A small cracking clay automaton steps beside you, glowing script pulsing across its chest: NEFESH.",
        "'Remember what your Commonplace Book asks,' Nefesh whispers:",
        "'What would technological progress be if it was carried as RESPONSIBILITY and not claimed as a RIGHT?'"
    ], GOLD),
    ("PROLOGUE III — THE SEVEN WISDOM TRADITIONS", [
        "Across the continent, extraction machines are severing the Ladder from the living earth.",
        "Walk the 7 ecological traditions — Canaan, India, China, Canada, Australia, Arabia, and the Abbey.",
        "Unlock Sacred Temples, claim their Mantle Relics, aid villagers in 24 side quests, and face 3 Sovereign Bosses."
    ], GREEN),
    ("PROLOGUE IV — CARRYING THE MANTLE", [
        "Every boss you convince or confront, every quest you finish, and every relic you claim shapes your Charter.",
        "Press [J] anytime for your Objectives & Missions Hub, [TAB] for Region Map, [I] for Bag, and [Esc] to Save.",
        "Your journey begins in the terraced olive hills of the Land of Canaan..."
    ], YELLOW),
]

_OLD_REGION_INTROS = {
    "canaan": "Nefesh: 'Olive Terrace Town! Judaism teaches Shmittah (CPB p. 22)—even the soil gets a seventh-year Sabbath rest. Look for [!] villagers for side quests, or press [J] for Objectives!'",
    "india": "Nefesh: 'Ancient India! Beneath these banyan roots, Ahimsa teaches that harm to one being ripples through the whole web. Unlock the Temple of Ahimsa in the SE!'",
    "china": "Nefesh: 'Shan Shui peaks & jade waters! Taoism calls this Wu-Wei—flowing with living Chi instead of forcing nature like Bacon's factory (CPB p. 30).'",
    "canada": "Nefesh: 'The Mistassini Cree boreal forest! Never call living watershed \"empty wasteland\" (CPB p. 7)—every stag and river is a WHO, not raw inventory.'",
    "australia": "Nefesh: 'Red Ochre Country! Aboriginal Songlines bind people, waterholes, and earth into one memory (CPB p. 34). Find the rock-art Songline Cavern in the SW!'",
    "arabia": "Nefesh: 'Starlit Oasis Town! Islamic ecology calls us Khalifa—accountable stewards entrusted with Mizan (balance). Waste not a drop of the oasis!'",
    "christianity": "Nefesh: 'Cloister Garden Town! Brother Francis read Genesis 2 \"avad\" as serving the garden—the opposite of Baconian domination (CPB p. 25). East lies the Spire!'",
    "spire": "Nefesh: 'The Ladder Spire! Everything in your Commonplace Book leads to the Apex Sanctuary (CPB p. 36). Confront the Apex Sovereign, then enter the Apex to seal your Charter!'",
}


def find_art(names):
    if isinstance(names, str):
        names = [names]
    for folder in ART_DIRS:
        if not os.path.isdir(folder):
            continue
        for name in names:
            p = os.path.join(folder, name)
            if os.path.exists(p):
                return p
            stem, ext = os.path.splitext(name)
            if not ext:
                for e in (".png", ".jpg", ".jpeg", ".webp"):
                    p2 = os.path.join(folder, stem + e)
                    if os.path.exists(p2):
                        return p2
    return None


def strip_white_bg(surf, thresh=238):
    surf = surf.convert_alpha()
    w, h = surf.get_size()
    corners = [surf.get_at((0, 0)), surf.get_at((w - 1, 0)), surf.get_at((0, h - 1)), surf.get_at((w - 1, h - 1))]
    if all(c.a > 200 and c.r >= thresh and c.g >= thresh and c.b >= thresh for c in corners):
        px = pygame.PixelArray(surf)
        for y in range(h):
            for x in range(w):
                r, g, b, a = surf.unmap_rgb(px[x, y])
                if r >= thresh and g >= thresh and b >= thresh:
                    px[x, y] = (0, 0, 0, 0)
        del px
    return surf


def crop_to_content(surf):
    try:
        rect = surf.get_bounding_rect(min_alpha=18)
        if rect.width > 4 and rect.height > 4:
            return surf.subsurface(rect).copy()
    except Exception:
        pass
    return surf


def load_sprite(names, size, tint=None, crisp=False):
    path = find_art(names)
    if not path:
        return None
    try:
        img = crop_to_content(strip_white_bg(pygame.image.load(path)))
        iw, ih = img.get_size()
        scale = min(size[0] / max(1, iw), size[1] / max(1, ih))
        tw, th = max(8, int(iw * scale)), max(8, int(ih * scale))
        img = pygame.transform.scale(img, (tw, th)) if crisp else pygame.transform.smoothscale(img, (tw, th))
        if tint and tint != (255, 255, 255):
            tinted = img.copy()
            tinted.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
            return tinted
        return img
    except Exception:
        return None


def tint_copy(surf, tint):
    if not tint or tint == (255, 255, 255):
        return surf
    out = surf.copy()
    out.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def load_image(names, size, crisp=False):
    path = find_art(names)
    if not path:
        return None
    try:
        img = pygame.image.load(path).convert()
        return pygame.transform.scale(img, size) if crisp else pygame.transform.smoothscale(img, size)
    except Exception:
        return None


def load_font(size):
    for p in [
        os.path.join(BASE_DIR, "determinationmono.ttf"),
        os.path.join(BASE_DIR, "fonts", "determinationmono.ttf"),
        os.path.join(BASE_DIR, "fonts", "LiberationMono-Bold.ttf"),
        os.path.join(BASE_DIR, "..", "determinationmono.ttf"),
        os.path.join(BASE_DIR, "..", "fonts", "determinationmono.ttf"),
    ]:
        if os.path.exists(p):
            try:
                return pygame.font.Font(p, size)
            except OSError:
                pass
    try:
        return pygame.font.SysFont("Courier New", size, bold=True)
    except Exception:
        return pygame.font.Font(None, size + 4)


def load_cpb():
    p = os.path.join(BASE_DIR, "cpb_knowledge.json")
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"entries": []}


def make_fallback_sprite(kind, size=(34, 42), color=(180, 140, 100)):
    s = pygame.Surface(size, pygame.SRCALPHA)
    w, h = size
    pygame.draw.circle(s, color, (w // 2, h // 2), min(w, h) // 3)
    return s


def make_white_flash(surf):
    try:
        return pygame.mask.from_surface(surf).to_surface(setcolor=(255, 255, 255, 235), unsetcolor=(0, 0, 0, 0)).convert_alpha()
    except Exception:
        out = surf.copy()
        out.fill((255, 255, 255, 180), special_flags=pygame.BLEND_RGBA_ADD)
        return out


def slice_sprite_sheet(sheet_surf, target_size=(38, 46), tint=None):
    sw, sh = sheet_surf.get_size()
    cw, ch = sw // 4, sh // 5
    dirs = ["down", "left", "right", "up"]
    out = {d: [] for d in dirs}
    out["action"] = {}
    for row, dname in enumerate(dirs):
        for col in range(4):
            frame = pygame.transform.scale(sheet_surf.subsurface((col * cw, row * ch, cw, ch)).copy(), target_size)
            out[dname].append(tint_copy(frame, tint) if (tint and tint != (255, 255, 255)) else frame)
    for col, dname in enumerate(dirs):
        frame = pygame.transform.scale(sheet_surf.subsurface((col * cw, 4 * ch, cw, ch)).copy(), target_size)
        out["action"][dname] = tint_copy(frame, tint) if (tint and tint != (255, 255, 255)) else frame
    return out


def make_hi_res_anim(single_surf, tint=None):
    base = tint_copy(single_surf, tint) if tint else single_surf
    w, h = base.get_size()
    flipped = pygame.transform.flip(base, True, False)
    step_a = pygame.transform.rotate(pygame.transform.smoothscale(base, (w, max(8, int(h * 0.94)))), 4)
    step_b = pygame.transform.rotate(pygame.transform.smoothscale(base, (w, max(8, int(h * 0.94)))), -4)
    fstep_a, fstep_b = pygame.transform.flip(step_a, True, False), pygame.transform.flip(step_b, True, False)
    return {
        "down": [base, step_a, base, step_b], "up": [base, step_a, base, step_b],
        "right": [base, step_a, base, step_b], "left": [flipped, fstep_a, flipped, fstep_b],
        "action": {"down": step_b, "up": step_b, "right": step_b, "left": fstep_b},
    }


def pick_sheet_frame(sheet, facing, walk_phase, moving, tick, on_stairs=False, action_timer=0.0):
    if action_timer > 0 and "action" in sheet:
        return sheet["action"].get(facing, sheet["down"][0]), -2
    frames = sheet.get(facing, sheet["down"])
    if moving:
        idx = int(walk_phase * 8.0) % 4
        return frames[idx], -int(abs(math.sin(walk_phase * math.pi * 2.0)) * (5 if on_stairs else 2))
    return frames[2 if ((tick // 36) % 2 == 1) else 0], 0


class SoundBank:
    def __init__(self):
        self.sounds = {}
        self.volume = 0.75
        try:
            if not pygame.mixer.get_init():
                if IS_WEB:
                    pygame.mixer.init()
                else:
                    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            for name, freq, dur, vol in [
                ("blip", 440, 0.035, 0.13), ("select", 660, 0.05, 0.15), ("save", 880, 0.14, 0.18),
                ("hit", 160, 0.12, 0.22), ("crit", 980, 0.14, 0.24), ("calm", 740, 0.18, 0.18),
                ("alert", 520, 0.10, 0.20), ("door", 240, 0.11, 0.18), ("chest", 780, 0.22, 0.22),
                ("wave", 360, 0.14, 0.20), ("dash", 510, 0.07, 0.15), ("briar", 520, 0.08, 0.16),
                ("upgrade", 920, 0.18, 0.22), ("lock_hit", 840, 0.08, 0.20), ("lock_miss", 150, 0.12, 0.22),
                ("unlock", 1040, 0.26, 0.24), ("key_get", 980, 0.24, 0.24), ("map_open", 580, 0.08, 0.16),
                ("quest", 820, 0.20, 0.22),
                ("voice_elder", 310, 0.032, 0.11), ("voice_scholar", 385, 0.030, 0.11),
                ("voice_villager", 460, 0.028, 0.11), ("voice_soft", 640, 0.028, 0.10),
                ("voice_clay", 350, 0.032, 0.11), ("voice_boss", 145, 0.045, 0.16), ("brazier", 720, 0.16, 0.18),
            ]:
                self._gen(name, freq, dur, vol)
        except Exception:
            pass

    def _gen(self, name, freq, dur, vol):
        mi = pygame.mixer.get_init()
        if not mi:
            return
        sr, fmt, ch = mi
        if fmt != -16:
            return
        n = int(sr * dur)
        buf = bytearray()
        for i in range(n):
            val = 1.0 if math.sin(2 * math.pi * freq * i / sr) >= 0 else -1.0
            s = int(val * max(0.0, 1.0 - (i / n)) * vol * 32767)
            if ch >= 2:
                buf += struct.pack("<hh", s, s)
            else:
                buf += struct.pack("<h", s)
        try:
            self.sounds[name] = pygame.mixer.Sound(buffer=bytes(buf))
        except Exception:
            pass

    def play(self, name):
        snd = self.sounds.get(name)
        if snd and self.volume > 0.01:
            try:
                snd.set_volume(self.volume)
                snd.play()
            except Exception:
                pass


def wrap_text(text, font, max_w):
    return safe_wrap_lines(text, font, max_w)


class Particle:
    def __init__(self, x, y, vx, vy, color, size=4, life=0.55, gravity=0.0):
        self.x, self.y, self.vx, self.vy = float(x), float(y), float(vx), float(vy)
        self.color, self.size, self.life, self.max_life, self.gravity = color, size, life, life, gravity

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.life -= dt

    def draw(self, surf, ox=0, oy=0):
        if self.life > 0:
            r = max(1, int(self.size * (self.life / max(0.01, self.max_life))))
            pygame.draw.circle(surf, self.color, (int(self.x - ox), int(self.y - oy)), r)


class FloatingText:
    def __init__(self, x, y, text, color, life=1.0):
        self.x, self.y, self.text, self.color, self.life = float(x), float(y), text, color, life

    def update(self, dt):
        self.y -= 34.0 * dt
        self.life -= dt


class WildBriar:
    def __init__(self, x, y):
        self.x, self.y, self.alive, self.respawn_timer = float(x), float(y), True, 0.0

    def cut(self):
        self.alive = False
        self.respawn_timer = 45.0

    def update(self, dt):
        if not self.alive:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.alive = True


class TreasureChest:
    def __init__(self, cid, x, y, reward_type, reward_val, label, pins=3, guarded=False, painted_in_bg=False):
        self.id = cid
        self.body = PhysicsBody(x, y, half_w=12.0, half_h=9.0, inv_mass=0.0)
        self.reward_type, self.reward_val, self.label = reward_type, reward_val, label
        self.pins, self.locked, self.guarded, self.painted_in_bg = pins, pins > 0, guarded, painted_in_bg
        self.opened, self.open_anim = False, 0.0

    @property
    def x(self): return self.body.x
    @property
    def y(self): return self.body.y

    def trigger_open(self):
        if self.opened: return False
        self.opened, self.open_anim = True, 0.05
        return True

    def update(self, dt):
        if self.opened and self.open_anim < 1.0:
            self.open_anim = min(1.0, self.open_anim + dt * 2.4)

    def stage_index(self):
        return 0 if not self.opened else (1 if self.open_anim < 0.55 else 2)


class NPC:
    def __init__(self, name, x, y, lines, anim_sheet, hi_anim, wander=True, is_guardian=False):
        self.name = name
        self.body = PhysicsBody(x, y, half_w=8.5, half_h=5.5, max_speed=64.0, inv_mass=0.0 if is_guardian else 0.78, corner_nudge=8.0)
        self.home_x, self.home_y = float(x), float(y)
        self.lines = lines if isinstance(lines, list) else [lines]
        self.anim_sheet, self.hi_anim, self.wander, self.is_guardian = anim_sheet, hi_anim, wander, is_guardian
        self.walk_phase = random.uniform(0.0, 4.0)
        self.path, self.pause_timer, self.stuck_timer = [], random.uniform(1.0, 3.0), 0.0
        self.last_pos = (float(x), float(y))

    @property
    def x(self): return self.body.x
    @property
    def y(self): return self.body.y

    def face_towards(self, tx, ty):
        dx, dy = tx - self.body.x, ty - self.body.y
        self.body.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")

    def update_overworld(self, dt, cmap, player_pos):
        if not self.wander:
            self.body.moving = False
            if math.hypot(self.body.x - player_pos[0], self.body.y - player_pos[1]) < 110:
                self.face_towards(player_pos[0], player_pos[1])
            return
        if math.hypot(self.body.x - player_pos[0], self.body.y - player_pos[1]) < 42:
            self.path.clear(); self.body.update(dt, cmap, 0.0, 0.0)
            self.face_towards(player_pos[0], player_pos[1]); self.pause_timer = 0.8; return
        if not self.path:
            self.body.update(dt, cmap, 0.0, 0.0); self.pause_timer -= dt
            if self.pause_timer <= 0:
                self.pause_timer = random.uniform(1.5, 3.8)
                tx, ty = cmap.find_nearest_walkable(self.home_x + random.uniform(-160, 160), self.home_y + random.uniform(-130, 130), max_rad=8, margin=1)
                self.path = find_path_astar(cmap, self.body.x, self.body.y, tx, ty, can_fly=False, max_nodes=240)
            return
        tx, ty = self.path[0]
        dx, dy = tx - self.body.x, ty - self.body.y
        dist = math.hypot(dx, dy)
        if dist < 9.0:
            self.path.pop(0); self.stuck_timer = 0.0; return
        self.body.update(dt, cmap, dx / dist, dy / dist)
        if self.body.moving: self.walk_phase += dt * 1.45
        if math.hypot(self.body.x - self.last_pos[0], self.body.y - self.last_pos[1]) < 4.0 * dt:
            self.stuck_timer += dt
            if self.stuck_timer > 0.55:
                self.path.clear(); self.stuck_timer = 0.0; self.pause_timer = 0.7
        else:
            self.stuck_timer = 0.0
        self.last_pos = (self.body.x, self.body.y)

    def update_interior(self, dt, is_blocked_fn, player_pos):
        if not self.wander:
            self.body.moving = False
            if math.hypot(self.body.x - player_pos[0], self.body.y - player_pos[1]) < 95:
                self.face_towards(player_pos[0], player_pos[1])
            return
        if math.hypot(self.body.x - player_pos[0], self.body.y - player_pos[1]) < 42:
            self.path.clear(); self.body.moving = False; self.face_towards(player_pos[0], player_pos[1]); return
        if not self.path:
            self.body.moving = False; self.pause_timer -= dt
            if self.pause_timer <= 0:
                self.pause_timer = random.uniform(1.6, 3.6)
                tx, ty = self.home_x + random.uniform(-68, 68), self.home_y + random.uniform(-48, 48)
                if not is_blocked_fn(tx, ty): self.path = [(tx, ty)]
            return
        tx, ty = self.path[0]
        dx, dy = tx - self.body.x, ty - self.body.y
        d = math.hypot(dx, dy)
        if d < 6.0: self.path.pop(0); return
        nx, ny = self.body.x + (dx / d) * 52.0 * dt, self.body.y + (dy / d) * 52.0 * dt
        moved = False
        if not is_blocked_fn(nx, self.body.y): self.body.x = nx; moved = True
        if not is_blocked_fn(self.body.x, ny): self.body.y = ny; moved = True
        if moved: self.body.moving = True; self.face_towards(tx, ty); self.walk_phase += dt * 1.4
        else: self.path.clear(); self.body.moving = False


class RoamingEnemy:
    def __init__(self, edef, x, y, anim_sheet, hi_anim, battle_img, can_fly=False, is_lair_boss=False, boss_id=None, boss_key_info=None):
        self.name, self.kind, self.boss_id = edef["name"], edef.get("kind", "mech"), boss_id
        self.max_hp = self.hp = edef["hp"]
        self.talk_desc, self.calm_line = edef["talk"], edef["calm_line"]
        self.defeat_line = edef.get("defeat_line", f"You dismantled {edef['name']}!")
        self.intro_lines = edef.get("intro", [])
        self.body = PhysicsBody(x, y, half_w=11.0 if self.kind == "mech" else 9.0, half_h=6.5,
                                max_speed=108.0 if can_fly else 92.0, inv_mass=0.20 if (is_lair_boss or self.kind == "mech") else 0.55,
                                can_fly=can_fly, corner_nudge=8.0)
        self.home_x, self.home_y = float(x), float(y)
        self.anim_sheet, self.hi_anim, self.battle_img = anim_sheet, hi_anim, battle_img
        self.battle_img_flash = make_white_flash(battle_img) if battle_img else None
        self.is_lair_boss, self.boss_key_info = is_lair_boss, boss_key_info
        self.state, self.angle, self.alert = "active", random.uniform(0, math.tau), False
        self.notice_timer = self.stun_timer = self.hit_flash = 0.0
        self.walk_phase = random.uniform(0.0, 4.0)
        self.leash_radius = 180.0 if is_lair_boss else 210.0

    @property
    def x(self): return self.body.x
    @property
    def y(self): return self.body.y

    def apply_knockback(self, from_x, from_y):
        self.body.apply_knockback(from_x, from_y, force=240.0 if self.is_lair_boss else 320.0)
        self.stun_timer, self.hit_flash = 1.45, 0.30

    def update(self, dt, px, py, cmap, snd=None, pacified_region=False):
        if self.hit_flash > 0: self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.state != "active": self.alert = False; self.body.moving = False; return
        if self.stun_timer > 0: self.stun_timer -= dt; self.body.update(dt, cmap, 0.0, 0.0); return

        sight = 140.0 if pacified_region else 210.0
        dist = math.hypot(px - self.body.x, py - self.body.y)
        can_see = (math.hypot(px - self.home_x, py - self.home_y) < self.leash_radius + 75.0) and (dist < sight) and cmap.has_line_of_sight(self.body.x, self.body.y, px, py)

        if can_see:
            if not self.alert:
                self.alert, self.notice_timer = True, 0.40
                if snd: snd.play("alert")
            if self.notice_timer > 0:
                self.notice_timer -= dt; self.body.update(dt, cmap, 0.0, 0.0)
                dx, dy = px - self.body.x, py - self.body.y
                self.body.facing = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("down" if dy > 0 else "up")
                return
            self.body.update(dt, cmap, (px - self.body.x) / max(1.0, dist), (py - self.body.y) / max(1.0, dist), speed_mult=0.88 if pacified_region else 1.0)
        else:
            self.alert = False
            self.angle += dt * (0.62 if self.is_lair_boss else 0.78)
            rad = 54.0 if self.is_lair_boss else 78.0
            tx, ty = self.home_x + math.cos(self.angle) * rad, self.home_y + math.sin(self.angle * 0.85) * (rad * 0.7)
            dx, dy = tx - self.body.x, ty - self.body.y
            d = math.hypot(dx, dy)
            self.body.update(dt, cmap, dx / d if d > 8.0 else 0.0, dy / d if d > 8.0 else 0.0, speed_mult=0.68)
        if self.body.moving: self.walk_phase += dt * 1.75


def build_briar_sprite():
    s = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (38, 86, 42), (3, 7, 26, 20))
    pygame.draw.ellipse(s, (62, 134, 58), (5, 5, 22, 16))
    pygame.draw.ellipse(s, (96, 178, 76), (9, 7, 12, 8))
    for bx, by in ((10, 12), (20, 14), (15, 20)):
        pygame.draw.circle(s, (245, 212, 86), (bx, by), 2)
    pygame.draw.ellipse(s, (24, 48, 26), (3, 7, 26, 20), 2)
    return s


def build_chest_sprites():
    frames = []
    for stage in range(3):
        s = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.rect(s, (112, 68, 32), (4, 14, 26, 16), border_radius=2)
        pygame.draw.rect(s, (74, 42, 18), (4, 14, 26, 16), 2, border_radius=2)
        pygame.draw.rect(s, (225, 185, 65), (9, 14, 3, 16))
        pygame.draw.rect(s, (225, 185, 65), (22, 14, 3, 16))
        if stage == 0:
            pygame.draw.rect(s, (148, 92, 44), (3, 7, 28, 9), border_radius=3)
            pygame.draw.rect(s, (74, 42, 18), (3, 7, 28, 9), 2, border_radius=3)
            pygame.draw.rect(s, (245, 210, 80), (14, 13, 6, 5))
        elif stage == 1:
            pygame.draw.rect(s, (255, 240, 140), (6, 11, 22, 6))
            pygame.draw.rect(s, (148, 92, 44), (3, 4, 28, 8), border_radius=3)
            pygame.draw.rect(s, (74, 42, 18), (3, 4, 28, 8), 2, border_radius=3)
        else:
            pygame.draw.rect(s, (55, 34, 16), (6, 12, 22, 5))
            pygame.draw.rect(s, (148, 92, 44), (3, 1, 28, 7), border_radius=2)
            pygame.draw.rect(s, (74, 42, 18), (3, 1, 28, 7), 2, border_radius=2)
        frames.append(s)
    return frames


def draw_key_icon(surf, x, y, col, scale=1.0):
    r, w = int(8 * scale), max(2, int(3 * scale))
    pygame.draw.circle(surf, col, (x, y), r, w)
    pygame.draw.line(surf, col, (x + r - 1, y), (x + int(24 * scale), y), w)
    pygame.draw.line(surf, col, (x + int(17 * scale), y), (x + int(17 * scale), y + int(6 * scale)), w)
    pygame.draw.line(surf, col, (x + int(22 * scale), y), (x + int(22 * scale), y + int(7 * scale)), w)


def draw_clipped_door_animation(surf, rect, style, prog):
    p = max(0.0, min(1.0, prog))
    x0, y0, w, h = rect.x, rect.y, rect.width, rect.height
    prev_clip = surf.get_clip(); surf.set_clip(rect)
    inner_col = (120, 238, 255) if style == "airlock" else ((255, 232, 138) if style == "temple_gate" else (255, 198, 96))
    pygame.draw.rect(surf, (18, 16, 24), rect)
    glow_h = max(2, int(h * (0.25 + 0.75 * p)))
    pygame.draw.rect(surf, inner_col, (x0 + 2, y0 + h - glow_h, max(2, w - 4), max(2, glow_h - 2)))
    if style == "swing_wood":
        lw = max(2, int((w - 2) * (1.0 - 0.86 * p)))
        pygame.draw.rect(surf, (118, 72, 36), (x0 + 1, y0 + 1, lw, h - 2))
        pygame.draw.rect(surf, (58, 34, 16), (x0 + 1, y0 + 1, lw, h - 2), 2)
    elif style in ("slide_shoji", "airlock"):
        half, off = w // 2, int((w // 2) * p)
        col = (232, 224, 200) if style == "slide_shoji" else (186, 198, 214)
        trim = (78, 52, 32) if style == "slide_shoji" else CYAN
        pygame.draw.rect(surf, col, (x0 - off, y0, half, h)); pygame.draw.rect(surf, trim, (x0 - off, y0, half, h), 2)
        pygame.draw.rect(surf, col, (x0 + half + off, y0, half, h)); pygame.draw.rect(surf, trim, (x0 + half + off, y0, half, h), 2)
    elif style == "curtain":
        sh = max(2, int((w // 2) * (1.0 - 0.84 * p)))
        pygame.draw.rect(surf, (176, 62, 52), (x0, y0, sh, h))
        pygame.draw.rect(surf, (176, 62, 52), (x0 + w - sh, y0, sh, h))
    elif style == "cavern":
        pygame.draw.circle(surf, (255, 218, 128), rect.center, int(max(w, h) * (0.3 + 0.6 * p)), 3)
    else:
        sh = max(3, int((w // 2) * (1.0 - 0.86 * p)))
        pygame.draw.rect(surf, (142, 102, 48), (x0, y0, sh, h)); pygame.draw.rect(surf, GOLD, (x0, y0, sh, h), 2)
        pygame.draw.rect(surf, (142, 102, 48), (x0 + w - sh, y0, sh, h)); pygame.draw.rect(surf, GOLD, (x0 + w - sh, y0, sh, h), 2)
    surf.set_clip(prev_clip); pygame.draw.rect(surf, WOOD_DARK, rect, 2)


def build_feathered_waterfall_strip(map_surf, rect, style):
    rr = rect.clip(pygame.Rect(0, 0, map_surf.get_width(), map_surf.get_height()))
    if rr.width < 6 or rr.height < 6: return None
    raw = map_surf.subsurface(rr).convert_alpha()
    w, h = raw.get_size()
    if IS_WEB or (w * h > 16000):
        out = raw.copy()
        out.set_alpha(128 if style == "canal" else 148)
        return out
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    px_in, px_out = pygame.PixelArray(raw), pygame.PixelArray(out)
    for y in range(h):
        v_fade = min(1.0, math.sin(math.pi * (y + 0.5) / h) * 2.2)
        for x in range(w):
            h_fade = min(1.0, math.sin(math.pi * (x + 0.5) / w) * 2.6)
            r, g, b, _ = raw.unmap_rgb(px_in[x, y])
            if (b >= r + 10 and b > 95) or (r > 180 and g > 200 and b > 205):
                a = int((135 if style == "canal" else 155) * v_fade * h_fade)
                px_out[x, y] = out.map_rgb((min(255, int(r * 1.08 + 10)), min(255, int(g * 1.08 + 12)), min(255, int(b * 1.06 + 14)), a))
            else:
                px_out[x, y] = out.map_rgb((0, 0, 0, 0))
    del px_in, px_out
    return out


def build_soft_mist_sprite(rad, col=(230, 248, 255), alpha=62):
    s = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
    pygame.draw.circle(s, (*col, alpha // 2), (rad, rad), rad)
    pygame.draw.circle(s, (*col, alpha), (rad, rad), max(2, int(rad * 0.6)))
    return s


def draw_animated_water_and_fx(screen, wst, cam_x, cam_y, tick, mist_spr, glint_spr):
    view_rect = pygame.Rect(cam_x - 32, cam_y - 32, WIDTH + 64, HEIGHT + 64)
    phase = tick * 0.055
    for (c, r) in wst["water_shimmer"]:
        wx, wy = c * TILE_PX + 7, r * TILE_PX + 7
        if not view_rect.collidepoint(wx, wy): continue
        pulse = math.sin(phase + c * 0.65 + r * 0.85)
        if pulse > 0.58:
            glint_spr.set_alpha(int(45 + (pulse - 0.58) * 145))
            screen.blit(glint_spr, (int(wx - cam_x + math.sin(phase * 0.7 + r) * 3) - 4, int(wy - cam_y) - 1))

    for wf in wst["waterfalls"]:
        wr, strip = wf["rect"], wf["strip"]
        if strip is None or not wr.colliderect(view_rect): continue
        sr, style, h = wr.move(-cam_x, -cam_y), wf["style"], strip.get_height()
        prev_clip = screen.get_clip(); screen.set_clip(sr)
        if style == "rapids":
            ox, oy = int((tick * 0.55) % max(1, strip.get_width())), int((tick * 0.45) % max(1, h))
            for dx in (-strip.get_width(), 0):
                for dy in (-h, 0):
                    screen.blit(strip, (sr.left + ox + dx, sr.top + oy + dy))
        else:
            oy = int((tick * (1.45 if style == "canal" else 1.25)) % max(1, h))
            screen.blit(strip, (sr.left, sr.top + oy - h))
            screen.blit(strip, (sr.left, sr.top + oy))
        screen.set_clip(prev_clip)
        if style == "waterfall":
            for i in range(4):
                p = ((tick * 0.025) + i * 0.25) % 1.0
                mx = sr.left + int(((i + 0.5) / 4.0) * sr.width + math.sin(tick * 0.06 + i * 2.1) * 4)
                my = sr.bottom - 4 - int(p * 11)
                mist_spr.set_alpha(int(math.sin(p * math.pi) * 78))
                screen.blit(mist_spr, (mx - mist_spr.get_width() // 2, my - mist_spr.get_height() // 2))

    for kind, wx, wy, rad in wst["fx"]:
        if not view_rect.collidepoint(wx, wy): continue
        sx, sy = int(wx - cam_x), int(wy - cam_y)
        if kind == "campfire":
            f = int(math.sin(tick * 0.25 + wx) * 2)
            pygame.draw.circle(screen, (255, 130, 32), (sx, sy - 4), max(4, rad // 2 + f // 2))
            pygame.draw.circle(screen, (255, 232, 92), (sx, sy - 6), max(2, rad // 4))
            pygame.draw.circle(screen, (255, 185, 65), (sx + int(math.sin(tick * 0.14 + wx) * 4), sy - 10 - ((tick * 2 + int(wx)) % 26)), 2)
        elif kind == "waterwheel":
            for i in range(6):
                a = tick * 0.045 + i * (math.tau / 6)
                pygame.draw.line(screen, (158, 112, 62), (sx, sy), (sx + int(math.cos(a) * rad * 0.76), sy + int(math.sin(a) * rad * 0.76)), 3)
        elif kind == "fountain":
            r1 = 5 + ((tick // 3) % 14)
            f_s = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(f_s, (195, 242, 255, max(20, 120 - r1 * 6)), (20, 20), r1, 2)
            screen.blit(f_s, (sx - 20, sy - 20))
        elif kind == "crystal":
            c_s = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(c_s, (145, 238, 255, 85), (45, 45), min(42, rad + int(abs(math.sin(tick * 0.07)) * 7)), 2)
            screen.blit(c_s, (sx - 45, sy - 45))


def draw_interior_fx(screen, fx_list, tick):
    for kind, sx, sy, rad in fx_list:
        if kind == "fire":
            f = int(math.sin(tick * 0.25 + sx) * 2)
            pygame.draw.circle(screen, (255, 135, 35), (sx, sy), max(4, rad // 2 + f // 2))
            pygame.draw.circle(screen, (255, 238, 105), (sx, sy - 3), max(2, rad // 4))
        elif kind == "candle":
            pygame.draw.circle(screen, (255, 210, 88), (sx, sy), max(2, rad // 2 + int(math.sin(tick * 0.30 + sx) * 2) // 2))
        elif kind == "fountain":
            r1 = 5 + ((tick // 3) % 16)
            f_s = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(f_s, (185, 242, 255, max(20, 110 - r1 * 5)), (22, 22), r1, 2)
            screen.blit(f_s, (sx - 22, sy - 22))
        elif kind == "water_pool":
            drift = int(math.sin(tick * 0.08) * 4)
            w_s = pygame.Surface((60, 30), pygame.SRCALPHA)
            pygame.draw.line(w_s, (205, 246, 255, 85), (12 + drift, 9), (24 + drift, 9), 2)
            pygame.draw.line(w_s, (205, 246, 255, 85), (34 - drift, 22), (46 - drift, 22), 2)
            screen.blit(w_s, (sx - 30, sy - 15))
        elif kind == "hologram":
            r1 = rad + int(math.sin(tick * 0.08) * 4)
            pygame.draw.circle(screen, GOLD, (sx, sy), r1, 2)
            a = tick * 0.05
            pygame.draw.line(screen, (255, 238, 145), (sx + int(math.cos(a) * r1), sy + int(math.sin(a) * r1 * 0.5)),
                             (sx - int(math.cos(a) * r1), sy - int(math.sin(a) * r1 * 0.5)), 2)


# ---------------------------------------------------------------------------
# MAIN GAME CLASS (v10 — DEFINITIVE EDITION)
# ---------------------------------------------------------------------------
class LadderHumusRPG:
    def __init__(self, defer_init=False):
        pygame.init()
        if IS_WEB:
            self.desk_w, self.desk_h = WIDTH, HEIGHT
        else:
            info = pygame.display.Info()
            self.desk_w = info.current_w if info.current_w > 320 else 1440
            self.desk_h = info.current_h if info.current_h > 240 else 900
        cfg = load_settings(BASE_DIR)
        self.fullscreen = False if IS_WEB else bool(cfg.get("fullscreen", False))
        self.window_scale = 1.0 if IS_WEB else float(cfg.get("window_scale", 1.4))
        self._view_rect = pygame.Rect(0, 0, WIDTH, HEIGHT)
        if IS_WEB:
            self.window = pygame.display.set_mode((WIDTH, HEIGHT))
            self.screen = self.window
        else:
            self.screen = pygame.Surface((WIDTH, HEIGHT))
            self.window = None
            self._apply_display_mode()
        pygame.display.set_caption("To Dust You Will Return — Demo")
        self.clock = pygame.time.Clock()
        self.snd = SoundBank()
        self.snd.volume = cfg["sfx_volume"]
        self.music = MusicManager(BASE_DIR, volume=cfg["music_volume"])
        if cfg["music_muted"]: self.music.muted = True
        self.weather = BiomeWeatherSystem(WIDTH, HEIGHT)

        self.font_xl = load_font(26)
        self.font_lg = load_font(19)
        self.font_md = load_font(15)
        self.font_sm = load_font(12)
        self.font_xs = load_font(11)

        self.cpb = load_cpb()
        self.use_hi_res_sprites = cfg["hi_res_sprites"]
        self.debug_physics = False
        self.demo_unlock = False
        self.dash_ghosts = []
        self.battle_bubble_text = ""
        self.battle_bubble_timer = 0.0
        self.battle_floats = []
        self.battle_shake = 0.0
        self.wits_round = 0
        self.wits_cursor = 0
        self.wits_score = 0
        self.wits_phase = "CHOICE"
        self.wits_reply = ""
        self.show_hud = True
        self.active_save_slot = 1

        self.title_cursor = 0
        self.load_cursor = 0
        self.pause_cursor = 0
        self.options_cursor = 0
        self.obj_tab = 0       # 0 = Main Story, 1 = Side Quests, 2 = Mantle Relics, 3 = Field Guide
        self.bestiary_cursor = 0
        self.shop_cursor = 0
        self.battle_intro_timer = 0.0
        self.battle_intro_enemy = None
        self.item_sub_cursor = 0
        self.obj_q_cursor = 0
        self.tracked_quest_id = None

        if not defer_init:
            self.load_all_art()
            self.reset_game()
            self._init_cutscene_player()

    def load_all_art(self):
        self.sp_player = load_sprite(["clayman.png"], (38, 46)) or make_fallback_sprite("player")
        self.sp_guide = load_sprite(["wizard.png"], (42, 50)) or make_fallback_sprite("npc")
        self.sp_villager = load_sprite(["villager.png"], (40, 48)) or make_fallback_sprite("npc")
        self.sp_scholar = load_sprite(["scholar.png"], (40, 48)) or make_fallback_sprite("npc")
        self.sp_fox = load_sprite(["fox.png"], (36, 36)) or make_fallback_sprite("fox")
        self.sp_astronomer = load_sprite(["astronomer.png"], (42, 50)) or self.sp_scholar
        self.sp_tracker = load_sprite(["tracker.png"], (42, 50)) or self.sp_villager
        self.sp_ethicist = load_sprite(["ethicist.png"], (42, 50)) or self.sp_scholar
        self.sp_drone = load_sprite(["drone.png"], (42, 42)) or make_fallback_sprite("drone")
        self.sp_mech = load_sprite(["mech.png"], (52, 52)) or make_fallback_sprite("mech")
        self.sp_sentinel = load_sprite(["sentinel.png"], (48, 52)) or self.sp_drone
        self.sp_sovereign = load_sprite(["sovereign.png"], (48, 58)) or self.sp_mech
        self.sp_spiderbot = load_sprite(["spiderbot.png"], (52, 46)) or self.sp_mech

        self.sheet_cache, self.hi_cache = {}, {}
        self.anim_player_sheet = self._load_sheet("clayman", self.sp_player, size=(38, 46))
        self.anim_player_hi = make_hi_res_anim(self.sp_player)
        self.anim_guide_sheet = self._load_sheet("wizard", self.sp_guide, size=(38, 46))
        self.anim_guide_hi = make_hi_res_anim(self.sp_guide)

        self.battle_sprites = {
            "drone":     load_sprite(["drone.png"], (156, 156)) or make_fallback_sprite("drone", (120, 120)),
            "mech":      load_sprite(["mech.png"], (164, 164)) or make_fallback_sprite("mech", (120, 120)),
            "sentinel":  load_sprite(["sentinel.png"], (164, 164)) or make_fallback_sprite("drone", (120, 120)),
            "spiderbot": load_sprite(["spiderbot.png"], (168, 152)) or make_fallback_sprite("mech", (120, 120)),
            "sovereign": load_sprite(["sovereign.png"], (156, 168)) or make_fallback_sprite("mech", (120, 120)),
            "loom":          load_image(["boss_loom.jpg", "boss_loom.png"], (156, 156)),
            "francis_bacon": load_sprite(["boss_francis_bacon.png"], (166, 166)) or make_fallback_sprite("mech", (120, 120)),
        }
        self.custom_boss_hi_anims = {}
        for bid, bdef in CUSTOM_BOSSES.items():
            self.battle_sprites[bid] = load_sprite([bdef["boss_img"]], (168, 168))
            self.custom_boss_hi_anims[bid] = make_hi_res_anim(load_sprite([bdef["boss_img"]], (58, 64)) or self.sp_mech)

        self.chest_frames = build_chest_sprites()
        self.briar_sprite = build_briar_sprite()
        self.mist_spr = build_soft_mist_sprite(11, (228, 248, 255), 68)
        self.glint_spr = pygame.Surface((9, 2), pygame.SRCALPHA)
        pygame.draw.line(self.glint_spr, (215, 248, 255, 220), (1, 0), (7, 0), 2)

        self.interior_imgs = {}
        if not IS_WEB:
            for wdef in WORLDS:
                wid = wdef["id"]
                self.interior_imgs[(wid, "house")] = load_image([f"interior_{wid}_house.jpg", "interior_canaan_house.jpg"], (WIDTH, HEIGHT))
                self.interior_imgs[(wid, "temple")] = load_image([f"interior_{wid}_temple.jpg", "interior_canaan_temple.jpg"], (WIDTH, HEIGHT))

        self.portrait_elder = load_image(["oldman.jpeg", "portrait_elder.png"], (74, 74))
        self.portraits = {
            "wizard": self.portrait_elder or make_framed_portrait(self.sp_guide, (48, 36, 28)),
            "clayman": make_framed_portrait(self.sp_player, (54, 34, 24)),
            "villager": make_framed_portrait(self.sp_villager, (42, 36, 28)),
            "scholar": make_framed_portrait(self.sp_scholar, (32, 36, 48)),
            "astronomer": make_framed_portrait(self.sp_astronomer, (28, 32, 52)),
            "tracker": make_framed_portrait(self.sp_tracker, (34, 44, 32)),
            "ethicist": make_framed_portrait(self.sp_ethicist, (30, 42, 48)),
            "fox": make_framed_portrait(self.sp_fox, (48, 36, 24)),
            "mech": make_framed_portrait(self.sp_mech, (42, 26, 24)),
            "boss_cartographer": make_framed_portrait(self.battle_sprites.get("cartographer") or self.sp_mech, (52, 24, 24)),
            "boss_behemoth": make_framed_portrait(self.battle_sprites.get("behemoth") or self.sp_mech, (54, 28, 18)),
            "boss_apex_sovereign": make_framed_portrait(self.battle_sprites.get("apex_sovereign") or self.sp_sovereign, (38, 22, 54)),
        }
        self.world_map_img = load_image(["world_map.jpg", "world_map.png"], (WIDTH - 60, HEIGHT - 120))
        self.title_bg_img = load_image(["world_map.jpg", "world_map.png"], (WIDTH, HEIGHT))
        self.reeds_map_img = None if IS_WEB else load_image(["map_reeds.jpg", "map_reeds.png"], (1408, 768))
        self.world_map_full = None if IS_WEB else load_image(["world_map.jpg", "world_map.png"], (1024, 768))
        self.anim_ecology_sheet = self._load_sheet("ecology", self.sp_guide, size=(38, 46))
        self.anim_sovereign_sheet = self._load_sheet("apex_sovereign", self.sp_sovereign, size=(48, 56))
        self.anim_bacon_sheet = self._load_sheet("francis_bacon", self.battle_sprites["francis_bacon"], size=(48, 56))
        self.portraits["boss_francis_bacon"] = make_framed_portrait(self.battle_sprites["francis_bacon"], (24, 38, 46))
        self.portraits["mother_nature"] = make_framed_portrait(self.anim_ecology_sheet["down"][0], (26, 48, 32))

    def _load_sheet(self, sheet_name, fallback_surf, tint=None, size=(38, 46)):
        key = (sheet_name, tint, size)
        if key in self.sheet_cache: return self.sheet_cache[key]
        path = find_art([f"sheet_{sheet_name}.png", f"{sheet_name}_sheet.png"])
        if path:
            try:
                res = slice_sprite_sheet(pygame.image.load(path).convert_alpha(), target_size=size, tint=tint)
                self.sheet_cache[key] = res
                return res
            except Exception:
                pass
        res = make_hi_res_anim(fallback_surf, tint=tint)
        self.sheet_cache[key] = res
        return res

    def get_npc_anims(self, kind, idx, wid):
        tints = [(255, 255, 255), (255, 238, 218), (226, 246, 255), (236, 255, 228), (255, 232, 244), (248, 244, 214)]
        t = tints[idx % len(tints)]
        if kind == "guide": sname, fb = "wizard", self.sp_guide
        elif kind == "fox": sname, fb = "fox", self.sp_fox
        elif kind == "scholar":
            sname, fb = ("astronomer", self.sp_astronomer) if (wid in ("arabia", "canaan") and idx % 2 == 1) else (("ethicist", self.sp_ethicist) if wid == "spire" else ("scholar", self.sp_scholar))
        else:
            if wid in ("canada", "australia") and idx % 2 == 0: sname, fb = "tracker", self.sp_tracker
            elif wid in ("arabia", "canaan") and idx % 3 == 0: sname, fb = "astronomer", self.sp_astronomer
            elif wid in ("spire", "china") and idx % 3 == 0: sname, fb = "ethicist", self.sp_ethicist
            else: sname, fb = "villager", self.sp_villager
        sh = self._load_sheet(sname, fb, tint=t, size=(36, 44) if sname != "fox" else (34, 34))
        if (sname, t) not in self.hi_cache:
            self.hi_cache[(sname, t)] = make_hi_res_anim(fb, tint=t)
        return sh, self.hi_cache[(sname, t)]

    def get_enemy_assets(self, edef, wid, eidx, boss_id=None):
        if boss_id:
            sh = self._load_sheet(edef["sheet"], self.sp_mech, size=(48, 56))
            return sh, self.custom_boss_hi_anims.get(boss_id, make_hi_res_anim(self.sp_mech)), self.battle_sprites.get(boss_id) or self.battle_sprites["mech"], (boss_id == "apex_sovereign")
        ename = edef["name"].lower()
        if "sovereign" in ename: sname, fb, bkey, fly = "sovereign", self.sp_sovereign, "sovereign", True
        elif "loom" in ename: sname, fb, bkey, fly = ("mech", self.sp_mech, "loom", False) if edef["kind"] == "mech" else ("drone", self.sp_drone, "loom", True)
        elif any(k in ename for k in ("sentinel", "warden", "purifier")): sname, fb, bkey, fly = "sentinel", self.sp_sentinel, "sentinel", True
        elif any(k in ename for k in ("siphon", "strip-mine", "hydro-dam", "harvester")): sname, fb, bkey, fly = "spiderbot", self.sp_spiderbot, "spiderbot", False
        elif edef["kind"] == "drone": sname, fb, bkey, fly = "drone", self.sp_drone, "drone", True
        else: sname, fb, bkey, fly = "mech", self.sp_mech, "mech", False
        sh = self._load_sheet(sname, fb, size=(44, 50))
        if ("enemy_hi", sname) not in self.hi_cache:
            self.hi_cache[("enemy_hi", sname)] = make_hi_res_anim(fb)
        return sh, self.hi_cache[("enemy_hi", sname)], self.battle_sprites.get(bkey, self.battle_sprites["mech"]), fly

    def build_interior_state(self, door, wdef):
        wid, kind = wdef["id"], door["kind"]
        spec = get_interior_spec(wid, kind)
        x0, y0, x1, y1 = spec["bounds"]
        chests = [TreasureChest(f"{door['id']}_c{idx}", cx, cy, rt, rv, lbl, pins=pins, guarded=False, painted_in_bg=painted)
                  for idx, (cx, cy, rt, rv, lbl, painted, pins) in enumerate(spec["chests"])]
        seed = abs(hash(door["id"])) % 10
        bounds_r = pygame.Rect(x0, y0, x1 - x0, y1 - y0)
        obs_r = [pygame.Rect(*r) for r in spec["obstacles"]]
        oval_s = spec["oval"]
        def _safe_int_spot(tx, ty):
            def _blk(px, py):
                if px < bounds_r.left + 16 or px > bounds_r.right - 16 or py < bounds_r.top + 12 or py > bounds_r.bottom - 12:
                    return True
                if oval_s:
                    ocx, ocy, rx, ry = oval_s
                    if ((px - ocx) / rx) ** 2 + ((py - ocy) / ry) ** 2 > 0.94:
                        return True
                pb = pygame.Rect(int(px - 10), int(py - 5), 20, 12)
                return any(pb.colliderect(o) for o in obs_r)
            if not _blk(tx, ty):
                return tx, ty
            for rad in range(10, 180, 10):
                for ang_i in range(16):
                    a = ang_i * (math.tau / 16.0)
                    cx, cy = int(tx + math.cos(a) * rad), int(ty + math.sin(a) * rad)
                    if not _blk(cx, cy):
                        return cx, cy
            return tx, ty

        if kind == "house":
            sh1, hi1 = self.get_npc_anims("villager", seed + 1, wid)
            sh2, hi2 = self.get_npc_anims("scholar", seed + 2, wid)
            is_shop = door["id"].endswith("_h1")
            h_name = f"{wdef['name']} Provisioner (Shop)" if is_shop else f"{door['label']} Host"
            hx1, hy1 = _safe_int_spot(282, 326)
            hx2, hy2 = _safe_int_spot(524, 358)
            npcs = [
                NPC(h_name, hx1, hy1, [f"Welcome inside {door['label']}! Try picking our locked chest—and check [J] Objectives for regional side quests."], sh1, hi1, wander=not is_shop),
                NPC(f"{wdef['name']} Neighbor", hx2, hy2, ["Rest at any Sanctuary SAVE Star or press [Esc] anytime to save your progress!"], sh2, hi2, wander=True),
            ]
        else:
            gname, glines = wdef["guide"]
            sh1, hi1 = self.get_npc_anims("scholar", 3, wid)
            sh2, hi2 = self.get_npc_anims("villager", 4, wid)
            ay = spec["altar_pos"][1] + 10 if spec["altar_pos"] else 220
            tx1, ty1 = _safe_int_spot(316, 330)
            tx2, ty2 = _safe_int_spot(484, 330)
            npcs = [
                NPC(f"{gname} (Sanctuary)", WIDTH // 2, ay, glines, self.anim_guide_sheet, self.anim_guide_hi, wander=False, is_guardian=True),
                NPC(f"{wdef['temple_name']} Keeper", tx1, ty1, [f"Step up to the Sacred Altar inside {wdef['temple_name']} and press [Z] to claim this region's Mantle Relic!"], sh1, hi1, wander=True),
                NPC("Visiting Pilgrim", tx2, ty2, ["Each tradition's relic grants a permanent perk for your journey to the Apex Spire."], sh2, hi2, wander=True),
            ]
        return {
            "door": door, "kind": kind, "region": wid,
            "bounds": pygame.Rect(x0, y0, x1 - x0, y1 - y0),
            "obstacles": [pygame.Rect(*r) for r in spec["obstacles"]],
            "oval": spec["oval"], "exit_rect": pygame.Rect(*spec["exit_rect"]),
            "npcs": npcs, "chests": chests, "altar_pos": spec["altar_pos"], "fx": spec.get("fx", []),
            "is_shop": (kind == "house" and door["id"].endswith("_h1")),
            "braziers": build_temple_braziers(wid, spec["altar_pos"]) if kind == "temple" else [],
        }

    # -----------------------------------------------------------------------
    # 3-SLOT SAVE & LOAD SYSTEM (savegame_slot1..3.json)
    # -----------------------------------------------------------------------
    def save_path(self, slot):
        return os.path.join(BASE_DIR, f"savegame_slot{slot}.json")

    def get_slot_summary(self, slot):
        p = self.save_path(slot)
        if not os.path.exists(p):
            return None
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            return {
                "world": WORLD_BY_ID.get(d.get("cur_world_id", "canaan"), WORLDS[0])["name"],
                "relics": len(d.get("mantle_relics", {})),
                "quests": sum(1 for v in d.get("quest_state", {}).values() if v.get("status") == "completed"),
                "hp": f"{d.get('hp', 24)}/{d.get('max_hp', 24)}",
                "ts": d.get("timestamp", ""),
            }
        except Exception:
            return None

    def has_any_save(self):
        return any(self.get_slot_summary(s) is not None for s in (1, 2, 3))

    def save_game(self, slot=None, silent=False):
        slot = slot or self.active_save_slot
        self.active_save_slot = slot
        worlds_dump = {}
        for wid, st in self.world_states.items():
            opened_chests = [c.id for c in st["chests"] if c.opened]
            for ist in st["interiors"].values():
                opened_chests.extend([c.id for c in ist["chests"] if c.opened])
            t_int = st["interiors"].get(f"{wid}_temple")
            braz_lit = [b["lit"] for b in t_int["braziers"]] if t_int else []
            worlds_dump[wid] = {
                "temple_unlocked": st["guardian_data"]["unlocked"],
                "enemies": {e.name: e.state for e in st["enemies"]},
                "opened_chests": opened_chests, "braziers": braz_lit,
            }
        payload = {
            "version": 10,
            "timestamp": time.strftime("%Y-%m-%d %H:%M"),
            "cur_world_id": self.cur_world_id,
            "px": self.player.x, "py": self.player.y,
            "stats": self.stats, "hp": self.hp, "max_hp": self.max_hp,
            "heals": self.heals, "essence": self.essence, "relics_found": self.relics_found,
            "inventory_keys": self.inventory_keys, "mantle_relics": self.mantle_relics,
            "charter": self.charter, "visited": list(self.visited),
            "nefesh_seen": list(self.nefesh_seen), "final_choice": self.final_choice,
            "upgrades": self.upgrades, "quest_state": self.quest_state,
            "tracked_quest_id": self.tracked_quest_id, "bag_items": self.bag_items, "bestiary": self.bestiary, "worlds": worlds_dump,
        }
        try:
            with open(self.save_path(slot), "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            if not silent:
                self.snd.play("save")
                self.show_popup(f"Progress Saved to Slot {slot}!")
            return True
        except Exception:
            return False

    def load_game(self, slot):
        p = self.save_path(slot)
        if not os.path.exists(p):
            return False
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            self.reset_game()
            self.active_save_slot = slot
            self.stats = dict(d.get("stats", self.stats))
            self.hp = int(d.get("hp", 24))
            self.max_hp = int(d.get("max_hp", 24))
            self.heals = int(d.get("heals", 5))
            self.essence = int(d.get("essence", 60))
            self.relics_found = int(d.get("relics_found", 0))
            self.inventory_keys = d.get("inventory_keys", {})
            self.mantle_relics = d.get("mantle_relics", {})
            self.charter = list(d.get("charter", []))
            self.visited = set(d.get("visited", ["canaan"]))
            self.nefesh_seen = set(d.get("nefesh_seen", []))
            self.final_choice = d.get("final_choice")
            if d.get("upgrades"):
                self.upgrades = d["upgrades"]
            for qid, qd in d.get("quest_state", {}).items():
                if qid in self.quest_state:
                    self.quest_state[qid].update(qd)
            self.tracked_quest_id = d.get("tracked_quest_id")
            if d.get("bag_items"): self.bag_items.update(d["bag_items"])
            if d.get("bestiary"): self.bestiary.update(d["bestiary"])

            for wid, wd in d.get("worlds", {}).items():
                if wid not in self.world_states:
                    continue
                st = self.world_states[wid]
                st["guardian_data"]["unlocked"] = bool(wd.get("temple_unlocked", False))
                emap = wd.get("enemies", {})
                for e in st["enemies"]:
                    if e.name in emap:
                        e.state = emap[e.name]
                oc = set(wd.get("opened_chests", []))
                for c in st["chests"]:
                    if c.id in oc: c.opened = True; c.locked = False; c.open_anim = 1.0
                for ist in st["interiors"].values():
                    for c in ist["chests"]:
                        if c.id in oc: c.opened = True; c.locked = False; c.open_anim = 1.0
                t_int = st["interiors"].get(f"{wid}_temple")
                if t_int and wd.get("braziers"):
                    for b, lit in zip(t_int["braziers"], wd["braziers"]): b["lit"] = bool(lit)

            wid = d.get("cur_world_id", "canaan")
            self.enter_world(wid, spawn=(float(d.get("px", 435)), float(d.get("py", 1400))), quiet=True)
            self.mode = "OVERWORLD"
            self.sync_music()
            self.show_popup(f"Loaded Slot {slot} — {self.wstate['def']['name']}")
            return True
        except Exception:
            return False

    # -----------------------------------------------------------------------
    # SIDE QUEST ENGINE (24 QUESTS — 3 PER REGION)
    # -----------------------------------------------------------------------
    def get_npc_quest_marker(self, npc_name, wid):
        """Return (symbol, color, quest_id, action) if this NPC has a side-quest role."""
        # 1. Check ready-to-turn-in quests first (★ gold)
        for q in SIDE_QUESTS:
            if q["region"] != wid: continue
            qs = self.quest_state[q["id"]]
            if q["giver"] == npc_name and qs["status"] == "active" and qs["progress"] >= q["target"]:
                return ("★", GOLD, q["id"], "complete")
        # 2. Check delivery targets (! cyan)
        for q in SIDE_QUESTS:
            if q["region"] != wid or q["kind"] != "deliver": continue
            qs = self.quest_state[q["id"]]
            if q.get("target_npc") == npc_name and qs["status"] == "active" and qs["progress"] < q["target"]:
                return ("!", CYAN, q["id"], "deliver")
        # 3. Check available quests to offer (! yellow)
        for q in SIDE_QUESTS:
            if q["region"] != wid: continue
            qs = self.quest_state[q["id"]]
            if q["giver"] == npc_name and qs["status"] == "available":
                return ("!", YELLOW, q["id"], "offer")
        # 4. Active quest reminder (... muted)
        for q in SIDE_QUESTS:
            if q["region"] != wid: continue
            qs = self.quest_state[q["id"]]
            if q["giver"] == npc_name and qs["status"] == "active":
                return ("..", MUTED, q["id"], "remind")
        return None

    def advance_region_quests(self, kind, amount=1):
        wid = self.cur_world_id
        for q in SIDE_QUESTS:
            if q["region"] == wid and q["kind"] == kind:
                qs = self.quest_state[q["id"]]
                if qs["status"] == "active" and qs["progress"] < q["target"]:
                    qs["progress"] = min(q["target"], qs["progress"] + amount)
                    if qs["progress"] >= q["target"]:
                        self.snd.play("quest")
                        self.show_popup(f"Quest Ready! Return to {q['giver']} ({q['title']})")
                    else:
                        self.show_popup(f"Quest Update: {q['title']} ({qs['progress']}/{q['target']})")

    def handle_npc_quest_interaction(self, npc):
        info = self.get_npc_quest_marker(npc.name, self.cur_world_id)
        if not info:
            return False
        _, _, qid, action = info
        q = QUESTS_BY_ID[qid]
        qs = self.quest_state[qid]

        if action == "offer":
            qs["status"] = "active"
            qs["progress"] = 0
            if self.tracked_quest_id is None:
                self.tracked_quest_id = qid
            self.snd.play("quest")
            self.show_popup(f"Mission Accepted: {q['title']} ([J] Objectives)")
            self.start_dialogue(f"{npc.name} [SIDE QUEST]", q["offer_lines"] + [f"* Objective added: {q['desc']}"])
            return True
        elif action == "deliver":
            qs["progress"] = q["target"]
            self.snd.play("quest")
            self.show_popup(f"Quest Ready! Return to {q['giver']}")
            self.start_dialogue(npc.name, [f"* {q['deliver_line']}", f"* Return to {q['giver']} to complete [{q['title']}]!"])
            return True
        elif action == "complete":
            qs["status"] = "completed"
            rew = q["reward"]
            self.essence += rew.get("essence", 0)
            self.heals += rew.get("heals", 0)
            for k in ("ascent", "humus", "mantle", "commons"):
                self.stats[k] = max(0, min(100, self.stats[k] + rew.get(k, 0)))
            if q.get("charter"):
                self.charter.append(q["charter"])
            if self.tracked_quest_id == qid:
                self.tracked_quest_id = None
            self.snd.play("unlock")
            self.spawn_particles(npc.x, npc.y - 10, GOLD, count=20, speed=110, size=5, life=0.7)
            self.show_popup(f"Mission Complete: {q['title']}! (+{rew.get('essence',0)} Ess)")
            self.start_dialogue(f"{npc.name} [QUEST COMPLETE]", q["complete_lines"] + [f"* Reward: +{rew.get('essence',0)} Essence & +{rew.get('heals',0)} Figs!"])
            return True
        elif action == "remind":
            msg = q["progress_line"].format(cur=qs["progress"], target=q["target"])
            self.start_dialogue(npc.name, [f"* {msg}"])
            return True
        return False

    def has_relic(self, rid):
        return rid in self.mantle_relics

    def sync_music(self):
        if self.mode == "CUTSCENE": return
        if self.mode == "WITS": self.music.play("boss_p2"); return
        if self.mode in ("TITLE", "LOAD_MENU", "OPTIONS", "CREDITS", "PROLOGUE"):
            self.music.play("title")
        elif self.mode in ("BATTLE", "BATTLE_INTRO"):
            en = self.battle_enemy or self.battle_intro_enemy
            if en and en.is_lair_boss:
                self.music.play("boss_p2" if self.battle_phase2 else "boss")
            else:
                self.music.play("battle")
        else:
            self.music.play(self.cur_world_id)

    def get_interior_img(self, wid, kind):
        key = (wid, kind)
        img = self.interior_imgs.get(key)
        if img is None:
            if IS_WEB and len(self.interior_imgs) >= 2:
                self.interior_imgs.clear()
            img = load_image([f"interior_{wid}_{kind}.jpg", f"interior_canaan_{kind}.jpg"], (WIDTH, HEIGHT))
            self.interior_imgs[key] = img
        return img

    def ensure_world_surface(self, wid):
        st = self.world_states[wid]
        if st.get("surf") is not None:
            return st["surf"]
        if IS_WEB:
            for owid, ost in self.world_states.items():
                if owid != wid and ost.get("surf") is not None:
                    ost["surf"] = None
                    for wf in ost.get("waterfalls", []):
                        wf["strip"] = None
        wdef, spec = st["def"], st["spec"]
        map_img = load_image([f"map_{wid}.jpg", f"map_{wid}.png"], (WORLD_W, WORLD_H))
        if map_img is None:
            map_img = pygame.Surface((WORLD_W, WORLD_H)); map_img.fill(wdef["palette"]["ground"])
        st["surf"] = map_img
        st["waterfalls"] = [{"rect": pygame.Rect(*s2w_rect(x, y, x + w, y + h)), "style": s_t,
                             "strip": build_feathered_waterfall_strip(map_img, pygame.Rect(*s2w_rect(x, y, x + w, y + h)), s_t)}
                            for (x, y, w, h, s_t) in spec.get("waterfalls", [])]
        return map_img

    def _init_cutscene_player(self):
        assets = {
            "map_canaan": self.world_states["canaan"].get("surf"),
            "map_spire": self.world_states["spire"].get("surf"),
            "map_reeds": self.reeds_map_img,
            "interior_spire_temple": self.interior_imgs.get(("spire", "temple")),
            "world_map": self.world_map_full,
            "sheet_clayman": self.anim_player_sheet,
            "sheet_sovereign": self.anim_sovereign_sheet,
            "sheet_bacon": self.anim_bacon_sheet,
            "sheet_ecology": self.anim_ecology_sheet,
        }
        fonts = {"xl": self.font_xl, "lg": self.font_lg, "md": self.font_md, "sm": self.font_sm, "xs": self.font_xs}
        self.cutscene = CutscenePlayer(assets, fonts, snd=self.snd)

    def _compute_window_size(self):
        max_w = max(WIDTH, int(self.desk_w * 0.90))
        max_h = max(HEIGHT, int(self.desk_h * 0.86))
        sc = min(self.window_scale, max_w / WIDTH, max_h / HEIGHT)
        sc = max(1.0, sc)
        return int(round(WIDTH * sc)), int(round(HEIGHT * sc))

    def _apply_display_mode(self):
        if IS_WEB:
            self.window = pygame.display.set_mode((WIDTH, HEIGHT))
            self.screen = self.window
            return
        try:
            if self.fullscreen:
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                ww, wh = self._compute_window_size()
                self.window = pygame.display.set_mode((ww, wh), pygame.RESIZABLE)
        except Exception:
            self.fullscreen = False
            self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

    def toggle_fullscreen(self):
        if IS_WEB:
            self.show_popup("Use the bottom-right Fullscreen button in the browser!")
            return
        self.fullscreen = not self.fullscreen
        self._apply_display_mode()
        self.persist_settings()
        self.show_popup("Display: FULLSCREEN ([F11] to exit)" if self.fullscreen else "Display: WINDOWED (Drag corner to resize)")

    def cycle_window_size(self):
        if IS_WEB:
            self.show_popup("Browser auto-scales! Use the Fullscreen button.")
            return
        if self.fullscreen:
            self.fullscreen = False
            self.window_scale = 1.4
        elif self.window_scale < 1.2:
            self.window_scale = 1.4
        elif self.window_scale < 1.55:
            self.window_scale = 1.65
        else:
            self.fullscreen = True
        self._apply_display_mode()
        self.persist_settings()

    def _window_to_canvas(self, pos):
        vr = self._view_rect
        if vr.width <= 0 or vr.height <= 0:
            return pos
        cx = int((pos[0] - vr.x) * WIDTH / vr.width)
        cy = int((pos[1] - vr.y) * HEIGHT / vr.height)
        return (max(0, min(WIDTH - 1, cx)), max(0, min(HEIGHT - 1, cy)))

    def _present(self):
        if IS_WEB:
            self._view_rect = pygame.Rect(0, 0, WIDTH, HEIGHT)
            pygame.display.flip()
            return
        ww, wh = self.window.get_size()
        scale = min(ww / WIDTH, wh / HEIGHT)
        dw = max(1, int(round(WIDTH * scale)))
        dh = max(1, int(round(HEIGHT * scale)))
        dx = (ww - dw) // 2
        dy = (wh - dh) // 2
        self._view_rect = pygame.Rect(dx, dy, dw, dh)
        self.window.fill((10, 8, 8))
        if (dw, dh) == (WIDTH, HEIGHT):
            self.window.blit(self.screen, (dx, dy))
        else:
            scaled = pygame.transform.smoothscale(self.screen, (dw, dh))
            self.window.blit(scaled, (dx, dy))
        pygame.display.flip()

    def persist_settings(self):
        save_settings(BASE_DIR, self.music.muted, self.music.volume, self.snd.volume, self.use_hi_res_sprites, self.fullscreen, self.window_scale)

    def start_cutscene(self, kind, on_finish):
        if kind in ("creation", "fall"):
            self.cutscene.assets["map_canaan"] = self.ensure_world_surface("canaan")
        if kind == "creation":
            self.cutscene.assets["map_spire"] = self.world_states["spire"].get("surf") or load_image(["map_spire.jpg", "map_spire.png"], (WORLD_W, WORLD_H))
        if kind in ("bacon_challenge", "fall", "ending"):
            self.cutscene.assets["interior_spire_temple"] = self.get_interior_img("spire", "temple")
        if kind == "fall":
            self.cutscene.assets["world_map"] = self.world_map_full or load_image(["world_map.jpg", "world_map.png"], (1024, 768))
        if kind == "ending":
            self.cutscene.assets["map_reeds"] = self.reeds_map_img or load_image(["map_reeds.jpg", "map_reeds.png"], (1408, 768))
        self.mode = "CUTSCENE"
        if kind in ("fall", "bacon_challenge"): self.music.play("boss")
        elif kind == "ending": self.music.play("title")
        else: self.music.play("canaan")
        self.cutscene.start(kind, on_finish=on_finish)

    def reset_to_canaan_after_fall(self):
        """Lost the Battle of Wits: scatter all 7 Artifacts, reseal temples, wake back in Canaan!"""
        self.mantle_relics.clear()
        self.inventory_keys.clear()
        self.final_choice = None
        self.hp = self.max_hp
        self.heals = max(self.heals, 5)
        for wid, st in self.world_states.items():
            st["guardian_data"]["unlocked"] = False
            st["lair_boss"].state = "active"
            st["lair_boss"].hp = st["lair_boss"].max_hp
            t_int = st["interiors"].get(f"{wid}_temple")
            if t_int:
                for b in t_int.get("braziers", []):
                    b["lit"] = False
        self.enter_world("canaan", quiet=True)
        self.mode = "OVERWORLD"
        self.sync_music()
        self.show_popup("Cast back to Canaan! Recollect all 7 Temple Artifacts.")

    def start_wits_battle(self):
        self.mode = "WITS"
        self.wits_round = 0
        self.wits_cursor = 0
        self.wits_score = 0
        self.wits_phase = "CHOICE"
        self.wits_reply = ""
        self.battle_phase2 = True
        self.music.play("boss_p2")
        self.snd.play("alert")

    def submit_wits_choice(self, idx):
        rd = WITS_ROUNDS[self.wits_round]
        ch = rd["choices"][idx]
        self.wits_score += ch["score"]
        for k, v in ch["stats"].items():
            self.stats[k] = max(0, min(100, self.stats[k] + v))
        self.charter.append(ch["charter"])
        self.wits_reply = ch["reply"]
        if ch["grounded"]:
            self.snd.play("calm")
            self.battle_boss_flash = 0.25
            self.spawn_particles(WIDTH // 2, 130, GREEN, count=18, speed=110, size=5, life=0.6)
        else:
            self.snd.play("hit")
            self.battle_shake = 0.22
        self.wits_phase = "REPLY"

    def start_wits_dodge(self):
        self.wits_phase = "DODGE"
        self.dodge_timer = 2.0
        a = self.battle_arena
        self.soul_pos = [float(a.centerx), float(a.centery)]
        self.bullets = []
        n = 5 + self.wits_round
        slow = 0.80 if self.has_relic("relic_canaan") else 1.0
        for i in range(n):
            ang = (i / n) * math.tau + self.wits_round * 0.4
            spd = (95 + self.wits_round * 14) * slow
            self.bullets.append({
                "x": a.left + 16 if i % 2 == 0 else a.right - 16,
                "y": a.top + 16 if i < n // 2 else a.bottom - 16,
                "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "col": PURPLE if i % 2 == 0 else CYAN,
            })

    def finish_wits_round(self):
        if self.wits_round + 1 < len(WITS_ROUNDS):
            self.wits_round += 1
            self.wits_cursor = 0
            self.wits_phase = "CHOICE"
        else:
            if self.wits_score >= 3:
                self.final_choice = 0
                self.export_charter_file()
                self.save_game(silent=True)
                self.start_cutscene("ending", on_finish=lambda: setattr(self, "mode", "ENDING"))
            else:
                self.start_cutscene("fall", on_finish=self.reset_to_canaan_after_fall)

    def _build_single_world(self, wdef):
        wid = wdef["id"]
        spec = WORLD_GEOMETRY[wid]
        if IS_WEB:
            raw_p = find_art([f"map_{wid}.jpg", f"map_{wid}.png"])
            small_src = pygame.image.load(raw_p).convert() if raw_p else None
            if small_src is None:
                small_src = pygame.Surface((660, 440)); small_src.fill(wdef["palette"]["ground"])
            sample_surf = pygame.transform.scale(small_src, (GRID_COLS, GRID_ROWS))
            cmap, water_cells = build_region_physics(wid, lambda c, r, s=sample_surf: s.get_at((c, r))[:3])
            water_shimmer = [cell for cell in water_cells if (cell[0] * 3 + cell[1] * 5) % 7 == 0]
            region_map_preview = pygame.transform.smoothscale(small_src, (660, 440))
            map_img = None
        else:
            map_img = load_image([f"map_{wid}.jpg", f"map_{wid}.png"], (WORLD_W, WORLD_H))
            if map_img is None:
                map_img = pygame.Surface((WORLD_W, WORLD_H)); map_img.fill(wdef["palette"]["ground"])
            sample_surf = pygame.transform.smoothscale(map_img, (GRID_COLS, GRID_ROWS))
            cmap, water_cells = build_region_physics(wid, lambda c, r, s=sample_surf: s.get_at((c, r))[:3])
            water_shimmer = [cell for cell in water_cells if (cell[0] * 3 + cell[1] * 5) % 7 == 0]
            region_map_preview = pygame.transform.smoothscale(map_img, (660, 440))

        overheads = []
        for (oid, x0, y0, x1, y1, sort_y_src) in spec.get("overheads", []):
            rr = pygame.Rect(*s2w_rect(x0, y0, x1, y1)).clip(pygame.Rect(0, 0, WORLD_W, WORLD_H))
            opath = find_art([f"{oid}.png"])
            if opath and rr.width > 4 and rr.height > 4:
                try:
                    ov_surf = pygame.image.load(opath).convert_alpha()
                    if ov_surf.get_size() != (rr.width, rr.height):
                        ov_surf = pygame.transform.smoothscale(ov_surf, (rr.width, rr.height))
                    overheads.append({"rect": rr, "sort_y": sort_y_src * WORLD_SCALE, "surf": ov_surf})
                except Exception:
                    pass

        doors = []
        for d in spec["doors"]:
            ar = pygame.Rect(*s2w_rect(*d["rect"]))
            ex, ey = cmap.find_nearest_walkable(*s2w(*d["exit"]), max_rad=6, margin=0)
            doors.append({"id": d["id"], "kind": d["kind"], "style": d["style"], "region": wid, "label": d["label"],
                          "anim_rect": ar, "x": float(ar.centerx), "y": float(ar.bottom), "exit_x": ex, "exit_y": ey})

        portals = [{"edge": p["edge"], "rect": pygame.Rect(*s2w_rect(*p["rect"])), "target": p["target"],
                    "spawn": s2w(*p["spawn"]), "label": p["label"]} for p in spec["portals"]]
        waterfalls = [] if map_img is None else [{"rect": pygame.Rect(*s2w_rect(x, y, x + w, y + h)), "style": st,
                       "strip": build_feathered_waterfall_strip(map_img, pygame.Rect(*s2w_rect(x, y, x + w, y + h)), st)}
                      for (x, y, w, h, st) in spec.get("waterfalls", [])]
        fx = [(k, x * WORLD_SCALE, y * WORLD_SCALE, int(r * WORLD_SCALE)) for (k, x, y, r) in spec.get("fx", [])]

        sp_wx, sp_wy = cmap.find_nearest_walkable(*s2w(*spec["spawn"]), margin=1)
        lair_spec = spec["lair"]
        lair_wx, lair_wy = cmap.find_nearest_walkable(*s2w(*lair_spec["pos"]), margin=1)
        tdoor = [d for d in doors if d["kind"] == "temple"][0]

        rng = random.Random(hash(wid) & 0xFFFFFFFF)
        npcs = []
        gd = dict(spec["guardian"]); gd["unlocked"] = False
        gx, gy = cmap.find_nearest_walkable(*s2w(*gd["pos"]), margin=1)
        guardian_npc = NPC(gd["name"], gx, gy, [gd["lair_hint"]], self.anim_guide_sheet, self.anim_guide_hi, wander=False, is_guardian=True)
        npcs.append(guardian_npc)

        for idx, (n_name, n_kind, n_line) in enumerate(wdef["npcs_extra"][:12], start=1):
            if idx <= 8:
                ang = (idx / 8.0) * math.tau
                tx, ty = sp_wx + math.cos(ang) * 190.0, sp_wy + math.sin(ang) * 155.0
            else:
                ang = ((idx - 8) / 4.0) * math.tau
                tx, ty = tdoor["exit_x"] + math.cos(ang) * 145.0, tdoor["exit_y"] + math.sin(ang) * 115.0
            nx, ny = cmap.find_nearest_walkable(tx, ty, max_rad=16, margin=1)
            if math.hypot(nx - lair_wx, ny - lair_wy) < 260.0:
                nx, ny = cmap.find_nearest_walkable(sp_wx + rng.uniform(-110, 110), sp_wy + rng.uniform(-100, 100), margin=1)
            sh, hi = self.get_npc_anims(n_kind, idx, wid)
            npcs.append(NPC(n_name, nx, ny, n_line, sh, hi, wander=True))

        enemies = []
        bdef = CUSTOM_BOSSES[lair_spec["boss_id"]]
        key_info = {"key_id": lair_spec["key_id"], "key_name": lair_spec["key_name"], "key_col": lair_spec["key_col"],
                    "region_name": wdef["name"], "temple_name": wdef["temple_name"], "boss_name": bdef["name"]}
        bsh, bhi, bbattle, bfly = self.get_enemy_assets(bdef, wid, 99, boss_id=lair_spec["boss_id"])
        lair_boss = RoamingEnemy(bdef, lair_wx, lair_wy, bsh, bhi, bbattle, can_fly=bfly, is_lair_boss=True, boss_id=lair_spec["boss_id"], boss_key_info=key_info)
        enemies.append(lair_boss)

        for eidx, (edef, (ex_s, ey_s)) in enumerate(zip(wdef["enemies"], spec["wild_enemies"])):
            esh, ehi, ebattle, efly = self.get_enemy_assets(edef, wid, eidx)
            ex, ey = cmap.find_nearest_walkable(*s2w(ex_s, ey_s), can_fly=efly, margin=1)
            enemies.append(RoamingEnemy(edef, ex, ey, esh, ehi, ebattle, can_fly=efly))

        chests = []
        for cidx, (cx_s, cy_s, rtype, rval, clbl, pins, guarded) in enumerate(spec["chests"]):
            cx, cy = cmap.find_nearest_walkable(*s2w(cx_s, cy_s), margin=1)
            chests.append(TreasureChest(f"{wid}_ow_{cidx}", cx, cy, rtype, rval, clbl, pins=pins, guarded=guarded))

        briars, attempts = [], 0
        while len(briars) < 9 and attempts < 180:
            attempts += 1
            bx, by = rng.uniform(220, WORLD_W - 220), rng.uniform(220, WORLD_H - 220)
            cc, rr = int(bx // TILE_PX), int(by // TILE_PX)
            if not (3 <= cc < GRID_COLS - 3 and 3 <= rr < GRID_ROWS - 3): continue
            if any(cmap.grid[rr + dr][cc + dc] != TileType.EMPTY for dr in range(-2, 3) for dc in range(-2, 3)): continue
            if math.hypot(bx - sp_wx, by - sp_wy) < 220.0: continue
            if any(math.hypot(bx - d["exit_x"], by - d["exit_y"]) < 110.0 for d in doors): continue
            briars.append(WildBriar(bx, by))

        interiors = {d["id"]: self.build_interior_state(d, wdef) for d in doors}
        svx, svy = cmap.find_nearest_walkable(*s2w(*spec["save_pos"]), margin=1)

        self.world_states[wid] = {
            "def": wdef, "spec": spec, "cmap": cmap, "surf": map_img, "region_map": region_map_preview,
            "water_shimmer": water_shimmer, "overheads": overheads, "waterfalls": waterfalls, "fx": fx,
            "npcs": npcs, "guardian_npc": guardian_npc, "guardian_data": gd, "lair": lair_spec, "lair_boss": lair_boss,
            "enemies": enemies, "doors": doors, "portals": portals, "chests": chests, "briars": briars,
            "interiors": interiors, "save_pos": (svx, svy),
        }
    def reset_game(self, skip_worlds=False):
        self.stats = {"ascent": 50, "humus": 50, "mantle": 50, "commons": 50}
        self.hp = self.max_hp = 24
        self.heals = 5
        self.essence = 60
        self.relics_found = 0
        self.inventory_keys = {}
        self.mantle_relics = {}
        self.charter = []
        self.visited = set()
        self.nefesh_seen = set()
        self.final_choice = None
        self.regen_timer = 0.0
        self.tracked_quest_id = None
        self.quest_state = {q["id"]: {"status": "available", "progress": 0} for q in SIDE_QUESTS}
        self.bag_items = {"tea": 1, "incense": 1, "elixir": 0}
        self.bestiary = {}
        self.battle_phase2 = False
        self.battle_tea_turns = 0

        self.upgrades = [
            {"key": "max_hp", "name": "Max HP", "val": 24, "max": 60, "step": 6, "cost": 40, "col": RED},
            {"key": "calm", "name": "Calm Power", "val": 1, "max": 5, "step": 1, "cost": 50, "col": GREEN},
            {"key": "strike", "name": "Strike", "val": 14, "max": 38, "step": 6, "cost": 45, "col": ORANGE},
            {"key": "speed", "name": "Move Speed", "val": 215, "max": 295, "step": 20, "cost": 40, "col": CYAN},
            {"key": "shield", "name": "Shield", "val": 0, "max": 4, "step": 1, "cost": 55, "col": GOLD},
        ]
        self.upgrade_cursor = 0
        self.particles, self.float_texts = [], []
        self.camera = RPGCamera(WIDTH, HEIGHT, smooth=9.5, lookahead=20.0)
        self.player = PhysicsBody(400, 400, half_w=8.5, half_h=5.5, max_speed=215.0, inv_mass=0.5, corner_nudge=13.0)

        self.world_states = {}
        if not skip_worlds:
            for wdef in WORLDS:
                self._build_single_world(wdef)

        self.mode = "TITLE"
        self.prev_mode = "OVERWORLD"
        self.prologue_idx = 0
        self.cur_world_id = "canaan"
        self.cur_interior_id = None
        self.player_walk_phase = self.player_hop = self.action_timer = self.hitstop_timer = 0.0
        self.wave_rings, self.step_dust_cd = [], 0.0
        self.popup_banner, self.popup_timer = "", 0.0
        self.door_cooldown = self.portal_cooldown = 0.0
        self.door_anim_door, self.door_anim_timer, self.door_anim_dur = None, 0.0, 0.42
        self.fade_alpha, self.transition_mode, self.transition_cb = 0, "NONE", None

        self.lp_title, self.lp_pins, self.lp_done, self.lp_angle, self.lp_dir, self.lp_speed = "", [], [], 0.0, 1, 1.90
        self.lp_flash, self.lp_flash_col, self.lp_on_success = 0.0, GREEN, None
        self.riddle_data, self.riddle_cursor, self.riddle_msg, self.riddle_on_success = None, 0, "", None
        self.apex_cursor = 0

        self.tick = 0
        self.dlg_speaker, self.dlg_lines, self.dlg_idx, self.dlg_chars, self.dlg_timer, self.dlg_after_cb = "", [], 0, 0, 0.0, None
        self.map_cursor = self.codex_idx = 0
        self.battle_enemy, self.battle_calm, self.battle_phase, self.battle_cursor = None, 0, "CHOICE", 0
        self.talk_sub_cursor, self.strike_bar_x, self.strike_bar_dir, self.battle_msg, self.battle_boss_flash = 0, 0.0, 1, "", 0.0
        self.battle_arena = pygame.Rect(WIDTH // 2 - 120, 260, 240, 140)
        self.soul_pos, self.bullets, self.dodge_timer, self.invuln = [float(WIDTH // 2), 330.0], [], 0.0, 0
        if not skip_worlds:
            self.enter_world("canaan", quiet=True)
            self.sync_music()

    @property
    def wstate(self): return self.world_states[self.cur_world_id]
    @property
    def istate(self): return self.wstate["interiors"][self.cur_interior_id]

    def get_upg(self, key):
        for u in self.upgrades:
            if u["key"] == key: return u["val"]
        return 0

    def spawn_particles(self, x, y, color, count=10, speed=75, size=4, life=0.55, gravity=0.0):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.35, speed)
            self.particles.append(Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd, color, size, life, gravity))

    def trigger_transition(self, callback):
        if self.transition_mode == "NONE":
            self.transition_mode, self.transition_cb = "FADE_OUT", callback

    def enter_world(self, wid, spawn=None, quiet=False):
        self.cur_world_id, self.cur_interior_id = wid, None
        self.ensure_world_surface(wid)
        self.visited.add(wid)
        cmap = self.wstate["cmap"]
        sx, sy = cmap.find_nearest_walkable(spawn[0], spawn[1], max_rad=10, margin=0) if spawn else cmap.find_nearest_walkable(*s2w(*WORLD_GEOMETRY[wid]["spawn"]), margin=1)
        self.player.x, self.player.y = sx, sy
        self.player.vx = self.player.vy = self.player.kvx = self.player.kvy = 0.0
        self.camera.snap(self.player.x, self.player.y, WORLD_W, WORLD_H)
        self.fade_alpha, self.transition_mode = 210, "FADE_IN"
        self.door_cooldown, self.portal_cooldown, self.door_anim_door = 0.55, 0.85, None
        self.particles.clear(); self.wave_rings.clear()
        self.map_cursor = [w["id"] for w in WORLDS].index(wid)
        self.weather.set_biome(wid, self.wstate["def"]["name"], self.wstate["def"]["tradition"])
        if not quiet:
            self.sync_music()
            if wid not in self.nefesh_seen and wid in SHORT_REGION_INTROS:
                self.nefesh_seen.add(wid)
                self.start_dialogue("CLAY (Journal)", [SHORT_REGION_INTROS[wid]])

    def _do_enter_interior(self, door):
        self.cur_interior_id, self.mode = door["id"], "INTERIOR"
        er = self.istate["exit_rect"]
        self.ix, self.iy, self.player.facing, self.door_cooldown = float(er.centerx), float(er.top - 12), "up", 0.65
        self.particles.clear(); self.show_popup(f"Entered {door['label']}")

    def enter_interior(self, door):
        if self.door_anim_door is not None: return
        if door["kind"] == "temple" and not self.wstate["guardian_data"]["unlocked"]:
            self.talk_to_temple_guardian(); return
        self.door_anim_door, self.door_anim_timer = door, 0.0
        self.snd.play("door")

    def _do_exit_interior(self):
        door = self.istate["door"]
        ex, ey = self.wstate["cmap"].find_nearest_walkable(door["exit_x"], door["exit_y"] + 8, max_rad=6, margin=0)
        self.player.x, self.player.y = ex, ey
        self.player.vx = self.player.vy = 0.0
        self.player.facing, self.cur_interior_id, self.mode = "down", None, "OVERWORLD"
        self.camera.snap(self.player.x, self.player.y, WORLD_W, WORLD_H)
        self.door_cooldown = 0.75; self.particles.clear()

    def exit_interior(self):
        self.snd.play("door"); self.trigger_transition(self._do_exit_interior)

    def show_popup(self, text):
        self.popup_banner, self.popup_timer = text, 2.8

    def is_interior_blocked(self, ix, iy):
        ist = self.istate
        if ist["exit_rect"].collidepoint(ix, iy + 8): return False
        b = ist["bounds"]
        if ix < b.left + 12 or ix > b.right - 12 or iy < b.top + 8 or iy > b.bottom - 6: return True
        if ist["oval"]:
            ocx, ocy, rx, ry = ist["oval"]
            if ((ix - ocx) / rx) ** 2 + ((iy - ocy) / ry) ** 2 > 1.0: return True
        pbox = pygame.Rect(int(ix - 9), int(iy - 4), 18, 10)
        return any(pbox.colliderect(obs) for obs in ist["obstacles"])

    # -----------------------------------------------------------------------
    # GUARDIANS, LOCKPICK, RIDDLES, RELICS, WAVE, CHESTS & BATTLES
    # -----------------------------------------------------------------------
    def talk_to_temple_guardian(self):
        gd, gnpc = self.wstate["guardian_data"], self.wstate["guardian_npc"]
        gnpc.face_towards(self.player.x, self.player.y)
        if gd["unlocked"]:
            self.start_dialogue(gd["name"], f"* The {self.wstate['def']['temple_name']} is open! Walk inside and pray at the Altar to claim its Mantle Relic.")
            return
        trial = gd["trial"]
        if trial == "key":
            if gd["key_id"] in self.inventory_keys:
                gd["unlocked"] = True; self.snd.play("unlock"); self.essence += 35
                self.stats["mantle"] = min(100, self.stats["mantle"] + 5)
                self.spawn_particles(gnpc.x, gnpc.y, YELLOW, count=24, speed=110, size=5, life=0.7)
                self.show_popup(f"Used {gd['key_name']}! Temple Unlocked!")
                self.start_dialogue(gd["name"], [f"* You hold the {gd['key_name']}!", f"* {self.wstate['def']['temple_name']} unseals before you! Step inside and visit the Altar. (+35 Essence)"])
            else:
                self.start_dialogue(gd["name"], [f"* {gd['lair_hint']}", "* Tip: Press [TAB] for your Region Map or [J] for Objectives!"])
        elif trial == "riddle":
            self.start_dialogue(gd["name"], [f"* Before entering {self.wstate['def']['temple_name']}, answer my Commonplace Book question!"],
                                after_cb=lambda: self.start_riddle(gd["riddle_id"], lambda: self._unlock_guardian_temple("Your CPB wisdom opened the sanctuary doors!")))
        elif trial == "lockpick":
            self.start_dialogue(gd["name"], [f"* The sanctuary latch is sealed. Pick the {gd['label']} to open {self.wstate['def']['temple_name']}!"],
                                after_cb=lambda: self.start_lockpick(gd["label"], gd["pins"], lambda: self._unlock_guardian_temple("You picked the sanctuary seal! Step inside.")))

    def _unlock_guardian_temple(self, msg):
        gd = self.wstate["guardian_data"]; gd["unlocked"] = True
        self.essence += 35; self.stats["humus"] = min(100, self.stats["humus"] + 4); self.stats["mantle"] = min(100, self.stats["mantle"] + 4)
        self.show_popup(f"{self.wstate['def']['temple_name']} UNLOCKED!")
        self.start_dialogue(gd["name"], f"* {msg} Visit the Sacred Altar inside to claim this tradition's Mantle Relic! (+35 Essence)")

    def start_lockpick(self, title, num_pins, on_success):
        self.prev_mode, self.mode, self.lp_title = self.mode, "LOCKPICK", title
        base = random.uniform(0.3, 1.0)
        self.lp_pins = [(base + i * (math.tau / num_pins) + random.uniform(-0.14, 0.14)) % math.tau for i in range(num_pins)]
        self.lp_done, self.lp_angle, self.lp_dir, self.lp_speed = [False] * num_pins, (self.lp_pins[0] - 1.35) % math.tau, 1, 1.90
        self.lp_flash, self.lp_flash_col, self.lp_on_success = 0.0, GREEN, on_success
        self.snd.play("select")

    def attempt_lockpick_pin(self):
        tol = 0.30 if self.has_relic("relic_australia") else 0.24
        hit_idx = next((i for i, (ang, done) in enumerate(zip(self.lp_pins, self.lp_done))
                        if not done and abs((self.lp_angle - ang + math.pi) % math.tau - math.pi) < tol), None)
        if hit_idx is not None:
            self.lp_done[hit_idx] = True; self.lp_dir *= -1; self.lp_speed = min(3.3, self.lp_speed + 0.25)
            self.lp_flash, self.lp_flash_col = 0.25, GREEN; self.snd.play("lock_hit")
            self.spawn_particles(WIDTH // 2 + math.cos(self.lp_pins[hit_idx]) * 126, HEIGHT // 2 + 12 + math.sin(self.lp_pins[hit_idx]) * 126, YELLOW, count=14, speed=110, size=4, life=0.45)
            if all(self.lp_done):
                self.snd.play("unlock"); self.mode = self.prev_mode
                cb, self.lp_on_success = self.lp_on_success, None
                if cb: cb()
        else:
            self.lp_flash, self.lp_flash_col = 0.30, RED; self.snd.play("lock_miss")
            for i in range(len(self.lp_done) - 1, -1, -1):
                if self.lp_done[i]: self.lp_done[i] = False; break

    def start_riddle(self, riddle_id, on_success):
        self.prev_mode, self.mode, self.riddle_data, self.riddle_cursor = self.mode, "RIDDLE", CPB_RIDDLES[riddle_id], 0
        self.riddle_msg = "Choose the answer that honors the Commonplace Book ([Up/Down] + [Z] or [1/2/3]):"
        self.riddle_on_success = on_success; self.snd.play("select")

    def submit_riddle_choice(self, idx):
        if idx == self.riddle_data["correct"]:
            self.snd.play("unlock"); self.mode = self.prev_mode
            cb, self.riddle_on_success = self.riddle_on_success, None
            if cb: cb()
        else:
            self.snd.play("lock_miss"); self.riddle_msg = f"Not quite! {self.riddle_data['hint']}"

    def cast_humus_wave(self):
        if self.action_timer > 0: return
        self.action_timer = 0.30; self.snd.play("wave")
        ox, oy = {"down": (0, 26), "up": (0, -26), "left": (-26, 0), "right": (26, 0)}.get(self.player.facing, (0, 26))
        wx, wy = self.player.x + ox, self.player.y + oy
        self.wave_rings.append({"x": wx, "y": wy, "r": 10.0, "max_r": 68.0, "life": 0.34})
        self.spawn_particles(wx, wy, GREEN, count=14, speed=110, size=5, life=0.45)

        ess_bonus = 1.3 if self.has_relic("relic_canada") else 1.0
        for br in self.wstate["briars"]:
            if br.alive and math.hypot(br.x - wx, br.y - wy) < 62:
                br.cut(); self.snd.play("briar")
                gain = int(15 * ess_bonus); self.essence += gain
                self.advance_region_quests("briars", 1)
                self.spawn_particles(br.x, br.y, (86, 188, 74), count=14, speed=95, size=5, life=0.65, gravity=65)
                if random.random() < 0.30:
                    self.heals += 1; self.float_texts.append(FloatingText(br.x, br.y - 16, f"+{gain} Ess +1 Fig!", YELLOW))
                else:
                    self.float_texts.append(FloatingText(br.x, br.y - 16, f"+{gain} Essence", GREEN))

        hit_any = False
        for en in self.wstate["enemies"]:
            if en.state == "active" and math.hypot(en.x - wx, en.y - wy) < 76:
                en.apply_knockback(self.player.x, self.player.y); hit_any = True; self.snd.play("calm")
                self.spawn_particles(en.x, en.y, CYAN, count=14, speed=130, size=4, life=0.5)
                self.float_texts.append(FloatingText(en.x, en.y - 24, "STUNNED!", CYAN))
        if hit_any:
            self.hitstop_timer = 0.055; self.camera.add_trauma(0.35)

    def find_guard_for_chest(self, chest):
        if not chest.guarded or self.mode != "OVERWORLD": return None
        return next((en for en in self.wstate["enemies"] if en.state == "active" and en.stun_timer <= 0 and math.hypot(en.x - chest.x, en.y - chest.y) < 195.0), None)

    def apply_chest_reward(self, chest):
        guard = self.find_guard_for_chest(chest)
        if guard is not None:
            self.snd.play("alert")
            self.start_dialogue("GUARDED CHEST", f"* {guard.name} guards this chest! Convince, defeat, or stun them with [Space] before picking its {chest.pins}-pin lock!")
            return
        if chest.locked:
            def _open_after_lock():
                chest.locked = False; self.apply_chest_reward(chest)
            self.start_lockpick(f"Chest Lock ({chest.pins}-Pin)", chest.pins, _open_after_lock); return
        if not chest.trigger_open(): return
        self.snd.play("chest"); self.player_hop = 1.0
        self.spawn_particles(chest.x, chest.y - 10, YELLOW, count=18, speed=95, size=5, life=0.75)
        self.advance_region_quests("chest", 1)
        if chest.reward_type == "heals": self.heals += chest.reward_val; self.essence += 35 if chest.guarded else 25
        elif chest.reward_type == "full_heal": self.hp = self.max_hp; self.essence += 25
        elif chest.reward_type == "max_hp": self.max_hp += chest.reward_val; self.hp = self.max_hp; self.essence += 35
        elif chest.reward_type == "relic":
            self.relics_found += 1; self.heals += 2; self.essence += 55
            self.stats["humus"] = min(100, self.stats["humus"] + 4); self.stats["mantle"] = min(100, self.stats["mantle"] + 4)
        self.show_popup(f"Unlocked: {chest.label}!")
        self.start_dialogue("TREASURE CHEST", f"* You picked the lock and found {chest.label}!")

    def claim_temple_relic(self, wid):
        braz = self.istate.get("braziers", [])
        if braz and not all(b["lit"] for b in braz):
            lit_n = sum(1 for b in braz if b["lit"])
            self.snd.play("alert")
            self.start_dialogue("SACRED ALTAR (SEALED)", f"* Light all 3 Sanctuary Braziers around the Altar with [Z] or [Space] Humus Wave to awaken this relic! ({lit_n}/3 lit)")
            return
        rinfo = WORLD_GEOMETRY[wid]["relic_info"]
        rid = rinfo["id"]
        if wid == "spire":
            if len(self.mantle_relics) < 7 and not self.demo_unlock:
                self.snd.play("alert")
                self.start_dialogue("APEX HOLOGRAM (SEALED)", f"* All 7 Wisdom Artifacts are required to challenge AI Francis Bacon! ({len(self.mantle_relics)}/7 claimed)")
                return
            self.start_cutscene("bacon_challenge", on_finish=self.start_wits_battle); return
        if rid not in self.mantle_relics:
            self.mantle_relics[rid] = dict(rinfo)
            if rid == "relic_christianity": self.max_hp += 6
            self.hp, self.heals = self.max_hp, max(self.heals, 5)
            self.stats["mantle"] = min(100, self.stats["mantle"] + 6); self.stats["humus"] = min(100, self.stats["humus"] + 4)
            self.charter.append(f"[MANTLE RELIC] {rinfo['name']} ({rinfo['tradition']})")
            self.save_game(silent=True)
            self.snd.play("key_get"); self.show_popup(f"Relic Claimed: {rinfo['name']}!")
            self.start_dialogue("SACRED ALTAR — MANTLE RELIC", [
                f"* The sanctuary light restores full HP ({self.max_hp}/{self.max_hp}) & auto-saves your journey!",
                f"* You received [{rinfo['name']}] ({rinfo['tradition']})!",
                f"* Passive Perk Active: {rinfo['perk']} (View in [J] Objectives & [I] Bag)"
            ])
        else:
            self.hp, self.heals = self.max_hp, max(self.heals, 5); self.save_game(silent=True); self.snd.play("save")
            self.start_dialogue("SACRED ALTAR", f"* Restored full HP ({self.max_hp}/{self.max_hp}), refilled Figs & saved progress to Slot {self.active_save_slot}!")

    def start_dialogue(self, speaker, lines, after_cb=None):
        if self.mode in ("OVERWORLD", "INTERIOR"): self.prev_mode = self.mode
        self.mode, self.dlg_speaker = "DIALOGUE", speaker
        raw_list = lines if isinstance(lines, list) else [lines]
        max_w = WIDTH - 48 - 108 - 22
        paged = []
        for raw in raw_list:
            wrapped = safe_wrap_lines(raw, self.font_md, max_w)
            for i in range(0, max(1, len(wrapped)), 3):
                paged.append(" ".join(wrapped[i:i + 3]))
        self.dlg_lines = paged or [""]
        self.dlg_idx = self.dlg_chars = 0; self.dlg_timer = 0.0; self.dlg_after_cb = after_cb
        self.snd.play("select")

    def log_bestiary(self, enemy, status="SEEN"):
        cur = self.bestiary.get(enemy.name, {"region": self.wstate["def"]["name"], "hp": enemy.max_hp, "boss": enemy.is_lair_boss, "lore": enemy.talk_desc, "status": "SEEN"})
        if status in ("CALMED", "DEFEATED") or cur["status"] == "SEEN": cur["status"] = status
        self.bestiary[enemy.name] = cur

    def _begin_battle_now(self, enemy):
        self.log_bestiary(enemy, "SEEN")
        self.battle_enemy, self.battle_intro_enemy = enemy, enemy
        self.battle_calm, self.battle_phase2, self.battle_tea_turns = 0, False, 0
        self.battle_phase, self.battle_cursor, self.talk_sub_cursor, self.item_sub_cursor, self.battle_boss_flash = "CHOICE", 0, 0, 0, 0.0
        self.battle_msg = f"{enemy.name} confronts you! Pick TALK (2x = {'Key & Peace!' if enemy.is_lair_boss else 'Calm Win'}) or STRIKE."
        self.mode, self.battle_intro_timer = "BATTLE_INTRO", 0.55
        self.snd.play("alert"); self.sync_music()

    def check_boss_phase2(self):
        en = self.battle_enemy
        if en and en.is_lair_boss and not self.battle_phase2 and (en.hp <= en.max_hp * 0.55 or self.battle_calm >= 1):
            self.battle_phase2 = True
            self.sync_music()
            self.snd.play("crit")
            self.battle_msg = BOSS_PHASE2_QUOTES.get(en.boss_id, "PHASE II — The Sovereign unleashes its full power!")
            self.battle_bubble_text = random.choice(BOSS_BUBBLES["phase2"]); self.battle_bubble_timer = 3.0; self.battle_shake = 0.25

    def start_battle(self, enemy):
        if enemy.is_lair_boss and enemy.intro_lines:
            self.start_dialogue(enemy.name, enemy.intro_lines, after_cb=lambda: self._begin_battle_now(enemy))
        else:
            self._begin_battle_now(enemy)

    def award_boss_key(self, enemy, method):
        if not enemy.boss_key_info: return []
        ki = enemy.boss_key_info; kid = ki["key_id"]
        if kid not in self.inventory_keys:
            self.inventory_keys[kid] = dict(ki, method=method)
            self.snd.play("key_get"); self.show_popup(f"Obtained {ki['key_name']}! (Inventory [I])")
            return [f"* Obtained [{ki['key_name']}]! Bring it to the Temple Guardian!"]
        return []

    def get_compass_target(self):
        # 1. If the player pinned an active Side Quest in this region, point directly to its NPC!
        if self.tracked_quest_id and self.tracked_quest_id in QUESTS_BY_ID:
            q = QUESTS_BY_ID[self.tracked_quest_id]
            qs = self.quest_state[q["id"]]
            if q["region"] == self.cur_world_id and qs["status"] == "active":
                target_name = q["giver"] if (qs["progress"] >= q["target"] or q["kind"] != "deliver") else q.get("target_npc", q["giver"])
                for npc in self.wstate["npcs"]:
                    if npc.name == target_name:
                        return npc.x, npc.y, f"Quest: {q['title']}", CYAN
        # 2. Otherwise guide Main Story (Boss -> Temple -> Relic -> East Road)
        gd = self.wstate["guardian_data"]
        if not gd["unlocked"]:
            if gd["trial"] == "key" and gd["key_id"] not in self.inventory_keys:
                lb = self.wstate["lair_boss"]
                return lb.x, lb.y, lb.name, RED
            gn = self.wstate["guardian_npc"]
            return gn.x, gn.y, self.wstate["def"]["temple_name"], GOLD
        rid = WORLD_GEOMETRY[self.cur_world_id]["relic_info"]["id"]
        if self.cur_world_id != "spire" and rid not in self.mantle_relics:
            td = [d for d in self.wstate["doors"] if d["kind"] == "temple"][0]
            return td["x"], td["y"], f"Claim {WORLD_GEOMETRY[self.cur_world_id]['relic_info']['name']}", GOLD
        for p in self.wstate["portals"]:
            if p["edge"] == "E": return float(p["rect"].centerx), float(p["rect"].centery), p["label"], CYAN
        gn = self.wstate["guardian_npc"]
        return gn.x, gn.y, self.wstate["def"]["temple_name"], GOLD

    def clamp_stats(self):
        for k in self.stats: self.stats[k] = max(0, min(100, self.stats[k]))

    def compute_ending_verdict(self):
        calmed = sum(1 for st in self.world_states.values() for e in st["enemies"] if e.state == "calmed")
        defeated = sum(1 for st in self.world_states.values() for e in st["enemies"] if e.state == "defeated")
        if self.final_choice == 1 or (self.stats["ascent"] >= 65 and self.stats["humus"] < 46):
            return ("THE SEVERED LADDER (Top-Hat Sovereign — CPB p. 36)", "High Ascent severed from living soil: power soared above the food web, leaving empathy behind.", RED)
        if self.final_choice == 2 or (self.stats["ascent"] <= 38 and self.stats["humus"] >= 58):
            return ("THE FROZEN CLIFF (Trap of Stagnation — CPB p. 13)", "Fear of hubris froze every tool in place, leaving preventable suffering unaddressed.", YELLOW)
        if self.stats["commons"] <= 38:
            return ("THE GATED DOME (Sacrifice Zone Fallout — CPB p. 4)", "Progress insulated a privileged few while outsourcing ecological costs.", ORANGE)
        if self.final_choice == 0 or (self.stats["humus"] >= 56 and calmed >= defeated):
            return ("THE GROUNDED STEWARD (Responsible Transhumanism)", "You bolted the Ladder into living Humus—carrying capability as accountable responsibility.", GREEN)
        return ("THE UNRESOLVED THRESHOLD (Walk More Biomes & Claim Relics)", "Unlock more Sacred Temples, complete regional missions, and return to the Apex Spire!", CYAN)

    def export_charter_file(self):
        try:
            outcome, desc, _ = self.compute_ending_verdict()
            q_done = sum(1 for v in self.quest_state.values() if v["status"] == "completed")
            lines = [
                "TO DUST YOU WILL RETURN (DEMO) — COMPOSTED RESPONSIBILITY CHARTER",
                "===============================================================",
                f"Outcome: {outcome}", desc, "",
                f"Stats: Ascent={self.stats['ascent']} | Humus={self.stats['humus']} | Mantle={self.stats['mantle']} | Commons={self.stats['commons']}",
                f"Regions: {len(self.visited)}/8 | Mantle Relics: {len(self.mantle_relics)}/7 | Side Quests: {q_done}/{len(SIDE_QUESTS)}", "",
                "Mantle Relics Claimed:",
            ] + [f"  * {r['name']} ({r['tradition']}) — {r['perk']}" for r in self.mantle_relics.values()] + [
                "", "Journey Decisions & Commitments:"
            ] + [f"  - {c}" for c in (self.charter or ["(No major commitments logged yet)"])]
            with open(os.path.join(BASE_DIR, "my_responsibility_charter.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except Exception:
            pass

    # -----------------------------------------------------------------------
    # UPDATE LOOP
    # -----------------------------------------------------------------------
    def update(self, dt):
        self.tick += 1
        if self.hitstop_timer > 0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - dt); return
        if self.transition_mode == "FADE_OUT":
            self.fade_alpha = min(255, self.fade_alpha + int(780 * dt))
            if self.fade_alpha >= 255:
                cb, self.transition_cb = self.transition_cb, None
                if cb: cb()
                self.transition_mode = "FADE_IN"
            return
        elif self.transition_mode == "FADE_IN":
            self.fade_alpha = max(0, self.fade_alpha - int(660 * dt))
            if self.fade_alpha <= 0: self.transition_mode = "NONE"

        for attr in ("door_cooldown", "portal_cooldown", "popup_timer", "action_timer", "battle_boss_flash", "lp_flash"):
            val = getattr(self, attr)
            if val > 0: setattr(self, attr, max(0.0, val - dt))
        if self.player_hop > 0: self.player_hop = max(0.0, self.player_hop - dt * 3.0)

        for p in self.particles: p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for ft in self.float_texts: ft.update(dt)
        self.float_texts = [ft for ft in self.float_texts if ft.life > 0]
        for wr in self.wave_rings:
            wr["r"] += (wr["max_r"] - wr["r"]) * min(1.0, dt * 11.0); wr["life"] -= dt
        self.wave_rings = [wr for wr in self.wave_rings if wr["life"] > 0]

        if self.battle_bubble_timer > 0: self.battle_bubble_timer = max(0.0, self.battle_bubble_timer - dt)
        if self.battle_shake > 0: self.battle_shake = max(0.0, self.battle_shake - dt)
        for bf in self.battle_floats: bf.update(dt)
        self.battle_floats = [bf for bf in self.battle_floats if bf.life > 0]
        for dg in self.dash_ghosts: dg["life"] -= dt
        self.dash_ghosts = [dg for dg in self.dash_ghosts if dg["life"] > 0]
        if self.mode == "CUTSCENE":
            self.cutscene.update(dt); return
        if self.mode == "WITS":
            if self.wits_phase == "DODGE":
                self.dodge_timer -= dt
                if self.invuln > 0: self.invuln -= 1
                keys = pygame.key.get_pressed(); spd = 215.0 * dt
                if keys[K_LEFT] or keys[K_a]: self.soul_pos[0] -= spd
                if keys[K_RIGHT] or keys[K_d]: self.soul_pos[0] += spd
                if keys[K_UP] or keys[K_w]: self.soul_pos[1] -= spd
                if keys[K_DOWN] or keys[K_s]: self.soul_pos[1] += spd
                a = self.battle_arena
                self.soul_pos[0] = max(a.left + 10, min(a.right - 10, self.soul_pos[0]))
                self.soul_pos[1] = max(a.top + 10, min(a.bottom - 10, self.soul_pos[1]))
                sh = self.get_upg("shield") + (1 if self.has_relic("relic_arabia") else 0)
                for b in self.bullets:
                    b["x"] += b["vx"] * dt; b["y"] += b["vy"] * dt
                    if b["x"] <= a.left + 6 or b["x"] >= a.right - 6: b["vx"] *= -1
                    if b["y"] <= a.top + 6 or b["y"] >= a.bottom - 6: b["vy"] *= -1
                    if self.invuln == 0 and math.hypot(b["x"] - self.soul_pos[0], b["y"] - self.soul_pos[1]) < 11:
                        self.hp = max(0, self.hp - max(1, 5 - sh)); self.invuln = 34; self.snd.play("hit"); self.battle_shake = 0.16
                        if self.hp <= 0:
                            self.start_cutscene("fall", on_finish=self.reset_to_canaan_after_fall); return
                if self.dodge_timer <= 0: self.finish_wits_round()
            return
        if self.mode == "LOCKPICK":
            self.lp_angle = (self.lp_angle + self.lp_dir * self.lp_speed * dt) % math.tau; return

        if self.mode == "BATTLE_INTRO":
            self.battle_intro_timer -= dt
            if self.battle_intro_timer <= 0: self.mode = "BATTLE"
            return

        if self.mode == "OVERWORLD":
            self.weather.update(dt)
            if self.has_relic("relic_christianity") and self.hp < self.max_hp:
                self.regen_timer += dt
                if self.regen_timer >= 4.0: self.regen_timer = 0.0; self.hp = min(self.max_hp, self.hp + 1)

            if self.door_anim_door is not None:
                self.door_anim_timer += dt
                if self.door_anim_timer >= self.door_anim_dur:
                    d, self.door_anim_door = self.door_anim_door, None
                    self.trigger_transition(lambda: self._do_enter_interior(d))
                return

            wst, cmap = self.wstate, self.wstate["cmap"]
            keys = pygame.key.get_pressed()
            ix = (1 if (keys[K_RIGHT] or keys[K_d]) else 0) - (1 if (keys[K_LEFT] or keys[K_a]) else 0)
            iy = (1 if (keys[K_DOWN] or keys[K_s]) else 0) - (1 if (keys[K_UP] or keys[K_w]) else 0)
            if self.action_timer > 0: ix = iy = 0

            self.player.max_speed = float(self.get_upg("speed"))
            sprinting = bool(keys[K_LSHIFT] or keys[K_RSHIFT])
            self.player.update(dt, cmap, ix, iy, speed_mult=1.28 if sprinting else 1.0)
            if self.player.dash_timer > 0 and self.tick % 2 == 0:
                ps, _ = pick_sheet_frame(self.anim_player_hi if self.use_hi_res_sprites else self.anim_player_sheet, self.player.facing, self.player_walk_phase, True, self.tick)
                self.dash_ghosts.append({"x": self.player.x, "y": self.player.y, "surf": ps, "life": 0.22})
            if self.player.moving or self.player.dash_timer > 0:
                self.player_walk_phase += dt * (2.05 if sprinting else 1.55)
                self.step_dust_cd -= dt
                if self.step_dust_cd <= 0:
                    self.step_dust_cd = 0.08 if self.player.dash_timer > 0 else (0.14 if sprinting else 0.24)
                    self.particles.append(Particle(self.player.x + random.uniform(-5, 5), self.player.y + 4, -self.player.vx * 0.12, -self.player.vy * 0.12 - 6, (218, 206, 184), 3, 0.30))

            pacified = (wst["lair_boss"].state == "calmed")
            for ch in wst["chests"]: ch.update(dt)
            for br in wst["briars"]: br.update(dt)
            for npc in wst["npcs"]: npc.update_overworld(dt, cmap, (self.player.x, self.player.y))
            for en in wst["enemies"]:
                en.update(dt, self.player.x, self.player.y, cmap, self.snd, pacified_region=pacified)
                if en.body.wall_bonked: self.camera.add_trauma(0.25)

            resolve_entity_separation([self.player] + [n.body for n in wst["npcs"]] + [c.body for c in wst["chests"]], cmap)
            self.camera.update(dt, self.player, WORLD_W, WORLD_H)

            if self.door_cooldown <= 0 and iy < 0:
                for d in wst["doors"]:
                    if math.hypot(self.player.x - d["x"], self.player.y - d["y"]) < 24:
                        self.enter_interior(d); return

            if self.portal_cooldown <= 0:
                pbox = self.player.foot_rect
                for p in wst["portals"]:
                    if pbox.colliderect(p["rect"]):
                        ok, msg = is_region_unlocked(p["target"], self.mantle_relics, self.demo_unlock)
                        if not ok:
                            self.portal_cooldown = 1.1; self.snd.play("alert")
                            self.player.apply_knockback(p["rect"].centerx, p["rect"].centery, force=240.0)
                            self.show_popup(msg); return
                        tgt, sp = p["target"], p["spawn"]
                        self.trigger_transition(lambda t=tgt, s=sp: self.enter_world(t, spawn=s)); return

            for en in wst["enemies"]:
                if en.state == "active" and en.stun_timer <= 0 and math.hypot(en.x - self.player.x, en.y - self.player.y) < 30:
                    self.start_battle(en); return

        elif self.mode == "INTERIOR":
            keys = pygame.key.get_pressed()
            ix = (1 if (keys[K_RIGHT] or keys[K_d]) else 0) - (1 if (keys[K_LEFT] or keys[K_a]) else 0)
            iy = (1 if (keys[K_DOWN] or keys[K_s]) else 0) - (1 if (keys[K_UP] or keys[K_w]) else 0)
            self.player.moving = (ix != 0 or iy != 0)
            if self.player.moving:
                self.player.facing = ("right" if ix > 0 else "left") if abs(ix) >= abs(iy) else ("down" if iy > 0 else "up")
                d = math.hypot(ix, iy); vx, vy = (ix / d) * 182.0, (iy / d) * 182.0
                nx = self.ix + vx * dt
                if not self.is_interior_blocked(nx, self.iy): self.ix = nx
                elif iy == 0:
                    for sgn in (-1, 1):
                        if not self.is_interior_blocked(nx, self.iy + sgn * 10): self.iy += sgn * 110.0 * dt; break
                ny = self.iy + vy * dt
                if not self.is_interior_blocked(self.ix, ny): self.iy = ny
                elif ix == 0:
                    for sgn in (-1, 1):
                        if not self.is_interior_blocked(self.ix + sgn * 10, ny): self.ix += sgn * 110.0 * dt; break
                self.player_walk_phase += dt * 1.55
            if self.door_cooldown <= 0 and self.istate["exit_rect"].collidepoint(self.ix, self.iy + 8) and iy > 0:
                self.exit_interior(); return
            for ch in self.istate["chests"]: ch.update(dt)
            for npc in self.istate["npcs"]: npc.update_interior(dt, self.is_interior_blocked, (self.ix, self.iy))

        elif self.mode == "DIALOGUE":
            if self.dlg_chars < len(self.dlg_lines[self.dlg_idx]):
                self.dlg_timer += dt
                if self.dlg_timer >= 0.016:
                    self.dlg_timer = 0.0; self.dlg_chars += 2
                    if self.dlg_chars % 6 == 0:
                        _, vkey = classify_speaker(self.dlg_speaker)
                        self.snd.play(vkey)

        elif self.mode == "BATTLE":
            if self.battle_phase == "STRIKE_BAR":
                self.strike_bar_x += self.strike_bar_dir * 2.55 * dt
                if self.strike_bar_x >= 1.0: self.strike_bar_x = 1.0; self.strike_bar_dir = -1
                elif self.strike_bar_x <= -1.0: self.strike_bar_x = -1.0; self.strike_bar_dir = 1
                return
            if self.battle_phase == "DODGE":
                self.dodge_timer -= dt
                if self.invuln > 0: self.invuln -= 1
                keys = pygame.key.get_pressed(); spd = 210.0 * dt
                if keys[K_LEFT] or keys[K_a]: self.soul_pos[0] -= spd
                if keys[K_RIGHT] or keys[K_d]: self.soul_pos[0] += spd
                if keys[K_UP] or keys[K_w]: self.soul_pos[1] -= spd
                if keys[K_DOWN] or keys[K_s]: self.soul_pos[1] += spd
                a = self.battle_arena
                self.soul_pos[0] = max(a.left + 10, min(a.right - 10, self.soul_pos[0]))
                self.soul_pos[1] = max(a.top + 10, min(a.bottom - 10, self.soul_pos[1]))
                shield_tot = self.get_upg("shield") + (1 if self.has_relic("relic_arabia") else 0) + (2 if self.battle_tea_turns > 0 else 0)
                for b in self.bullets:
                    b["x"] += b["vx"] * dt; b["y"] += b["vy"] * dt
                    if b.get("wrap"):
                        if b["y"] > a.bottom + 8: b["y"] = a.top - 6; b["x"] = random.uniform(a.left + 12, a.right - 12)
                    else:
                        if b["x"] <= a.left + 6 or b["x"] >= a.right - 6: b["vx"] *= -1
                        if b["y"] <= a.top + 6 or b["y"] >= a.bottom - 6: b["vy"] *= -1
                    if self.invuln == 0 and math.hypot(b["x"] - self.soul_pos[0], b["y"] - self.soul_pos[1]) < 11:
                        self.hp = max(0, self.hp - max(1, 4 - shield_tot)); self.invuln = 36; self.snd.play("hit")
                        self.spawn_particles(self.soul_pos[0], self.soul_pos[1], RED, count=10, speed=90, size=4, life=0.4)
                        if self.hp <= 0:
                            self.hp = self.max_hp; self.player.x, self.player.y = self.wstate["save_pos"]
                            self.camera.snap(self.player.x, self.player.y, WORLD_W, WORLD_H)
                            self.mode = "OVERWORLD"; self.sync_music()
                            self.start_dialogue("SAVE STAR", f"You rested at the Sanctuary and recovered full HP ({self.max_hp}/{self.max_hp}).")
                            return
                if self.dodge_timer <= 0:
                    if self.battle_tea_turns > 0: self.battle_tea_turns -= 1
                    self.battle_phase = "CHOICE"; self.battle_msg = f"Your turn! TALK ({self.battle_calm}/2), STRIKE, HEAL, or RUN."

    def start_dodge(self, soft=True):
        self.battle_phase, self.dodge_timer = "DODGE", 2.15
        a = self.battle_arena; self.soul_pos = [float(a.centerx), float(a.centery)]; self.bullets = []
        slow = (0.80 if self.has_relic("relic_canaan") else 1.0) * (1.22 if self.battle_phase2 else 1.0)
        bid = self.battle_enemy.boss_id if self.battle_enemy else None
        if bid == "cartographer":
            for i in range(4 if soft else 6):
                h = (i % 2 == 0); spd = (115 if soft else 148) * slow
                self.bullets.append({"x": a.left + 12 if h else random.uniform(a.left + 18, a.right - 18), "y": random.uniform(a.top + 16, a.bottom - 16) if h else a.top + 12, "vx": spd if h else 0.0, "vy": 0.0 if h else spd, "col": RED})
        elif bid == "behemoth":
            n = 6 if soft else 9
            for i in range(n):
                self.bullets.append({"x": a.left + 16 + i * (a.width - 32) / max(1, n - 1), "y": a.top - random.uniform(6, 75), "vx": random.uniform(-18, 18) * slow, "vy": random.uniform(92, 138) * slow, "col": ORANGE, "wrap": True})
        elif bid == "apex_sovereign":
            n = 6 if soft else 8
            for i in range(n):
                ang = (i / n) * math.tau + 0.3; spd = (95 if soft else 130) * slow
                self.bullets.append({"x": a.left + 14 if i % 2 == 0 else a.right - 14, "y": a.top + 14 if i < n // 2 else a.bottom - 14, "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "col": PURPLE})
        else:
            for _ in range(4 if soft else 6):
                ang = random.uniform(0, math.tau); spd = (random.uniform(75, 118) if soft else random.uniform(100, 145)) * slow
                self.bullets.append({"x": random.choice([a.left + 12, a.right - 12]), "y": random.uniform(a.top + 14, a.bottom - 14), "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd, "col": YELLOW})

    def execute_talk_posture(self, posture_idx):
        en, calm_pow = self.battle_enemy, self.get_upg("calm")
        self.battle_calm += 1
        if posture_idx == 0: self.stats["mantle"] += 5; self.stats["commons"] += 5; tag = "COMPOST & REASON"
        else: self.stats["humus"] += 6; self.stats["mantle"] += 3; tag = "REST & RECIPROCATE"
        self.clamp_stats()
        heal_amt = (3 if self.has_relic("relic_india") else 0) + (calm_pow if calm_pow >= 2 else 0)
        if heal_amt > 0: self.hp = min(self.max_hp, self.hp + heal_amt)
        self.snd.play("calm"); self.battle_boss_flash = 0.22
        self.battle_floats.append(FloatingText(WIDTH // 2, 115, "+1 CONVINCED!", GREEN, life=1.0))
        self.battle_bubble_text = random.choice(BOSS_BUBBLES["talk"]); self.battle_bubble_timer = 2.6
        self.spawn_particles(WIDTH // 2, 145, GREEN, count=16, speed=110, size=5, life=0.6)
        if self.battle_calm >= 2 or (calm_pow >= 4 and self.battle_calm >= 1):
            en.state = "calmed"; self.log_bestiary(en, "CALMED")
            ess_gain = int((60 if en.is_lair_boss else 45) * (1.3 if self.has_relic("relic_canada") else 1.0))
            self.essence += ess_gain; self.advance_region_quests("enemy", 1)
            self.charter.append(f"[CONVINCED · {tag}] {en.name} ({self.wstate['def']['name']}): {en.calm_line}")
            self.mode = "OVERWORLD"; self.sync_music()
            extra = self.award_boss_key(en, "Convinced via Dialogue")
            if en.is_lair_boss: extra.append(f"Nefesh: 'Convincing {en.name} calmed the region and opened their guarded Lair Relic Chest!'")
            self.start_dialogue(en.name, [f"* {en.calm_line}"] + extra + [f"* +{ess_gain} Humus Essence!"]); return
        self.battle_msg = f"[{tag}] {en.talk_desc} (Convince {self.battle_calm}/2 — TALK once more!)"
        self.check_boss_phase2()
        self.battle_phase = "RESULT"

    def execute_timed_strike(self):
        en = self.battle_enemy; acc = max(0.0, 1.0 - abs(self.strike_bar_x)); base_s = self.get_upg("strike")
        if acc >= 0.82: dmg, verdict = int(base_s * 1.65), "CRITICAL STRIKE!"; self.snd.play("crit")
        elif acc >= 0.45: dmg, verdict = int(base_s * 1.05), "Solid hit!"; self.snd.play("hit")
        else: dmg, verdict = max(4, int(base_s * 0.65)), "Glancing blow..."; self.snd.play("hit")
        en.hp = max(0, en.hp - dmg); self.stats["ascent"] += 5; self.stats["humus"] -= 3; self.clamp_stats()
        self.battle_boss_flash = 0.25; self.spawn_particles(WIDTH // 2, 145, ORANGE, count=18, speed=130, size=5, life=0.5)
        self.battle_floats.append(FloatingText(WIDTH // 2, 115, f"-{dmg} CRIT!" if acc >= 0.82 else f"-{dmg}", YELLOW if acc >= 0.82 else ORANGE, life=0.95))
        if acc >= 0.82: self.battle_shake = 0.22
        self.battle_bubble_text = random.choice(BOSS_BUBBLES["strike"]); self.battle_bubble_timer = 2.4
        if en.hp <= 0:
            en.state = "defeated"; self.log_bestiary(en, "DEFEATED"); self.essence += 40 if en.is_lair_boss else 25; self.advance_region_quests("enemy", 1)
            self.charter.append(f"[DEFEATED] {en.name} ({self.wstate['def']['name']}): Overpowered in battle.")
            self.mode = "OVERWORLD"; self.sync_music()
            extra = self.award_boss_key(en, "Won in Battle")
            if en.is_lair_boss: extra.append("Nefesh: 'We won by force—Ascent rises, yet Humus thins.'")
            self.start_dialogue(en.name, [f"* {en.defeat_line}"] + extra); return
        self.battle_msg = f"{verdict} Dealt {dmg} damage to {en.name}! ({en.hp}/{en.max_hp} HP left)"
        self.check_boss_phase2()
        self.battle_phase = "RESULT"

    def do_battle_action(self, idx):
        en = self.battle_enemy
        if idx == 0: self.battle_phase, self.talk_sub_cursor = "TALK_SUB", 0; self.snd.play("select")
        elif idx == 1: self.battle_phase, self.strike_bar_x, self.strike_bar_dir = "STRIKE_BAR", -0.95, 1; self.snd.play("select")
        elif idx == 2:
            self.battle_phase, self.item_sub_cursor = "ITEM_SUB", 0; self.snd.play("select")
        elif idx == 3:
            self.snd.play("select"); self.player.apply_knockback(en.x, en.y, force=260.0)
            en.stun_timer = 1.25; self.mode = "OVERWORLD"; self.sync_music()

    def execute_battle_item(self, idx):
        en = self.battle_enemy
        if idx == 0:
            if self.heals > 0:
                self.heals -= 1; self.hp = min(self.max_hp, self.hp + 12); self.snd.play("save")
                self.battle_msg = f"Ate a Humus Fig! +12 HP ({self.hp}/{self.max_hp})."
            else: self.battle_msg = "Out of Humus Figs! Buy more at any village Provisioner Shop."
        elif idx == 1:
            if self.bag_items.get("tea", 0) > 0:
                self.bag_items["tea"] -= 1; self.battle_tea_turns = 2; self.snd.play("calm")
                self.battle_msg = "Sipped Wu-Wei Tea! +2 extra Shield for the next 2 enemy attacks!"
            else: self.battle_msg = "No Wu-Wei Tea left! Buy some at any village Provisioner Shop."
        elif idx == 2:
            if self.bag_items.get("incense", 0) > 0:
                self.bag_items["incense"] -= 1; self.execute_talk_posture(1); return
            else: self.battle_msg = "No Lotus Incense left! Buy some at any village Provisioner Shop."
        elif idx == 3:
            if self.bag_items.get("elixir", 0) > 0:
                self.bag_items["elixir"] -= 1; self.hp = self.max_hp; self.snd.play("unlock")
                self.battle_msg = f"Drank Ochre Elixir! Restored FULL HP ({self.hp}/{self.max_hp})!"
            else: self.battle_msg = "No Ochre Elixir left! Buy one at any village Provisioner Shop."
        self.battle_phase = "RESULT"

    def interact_overworld(self):
        px, py = self.player.x, self.player.y
        for d in self.wstate["doors"]:
            if math.hypot(px - d["x"], py - d["y"]) < 46: self.enter_interior(d); return
        for ch in self.wstate["chests"]:
            if not ch.opened and math.hypot(px - ch.x, py - ch.y) < 50: self.apply_chest_reward(ch); return
        sx, sy = self.wstate["save_pos"]
        if math.hypot(px - sx, py - sy) < 48:
            self.hp, self.heals = self.max_hp, max(self.heals, 5)
            self.save_game(silent=True); self.snd.play("save")
            self.spawn_particles(sx, sy, YELLOW, count=16, speed=85, size=4, life=0.6)
            self.start_dialogue(f"{self.wstate['def']['temple_name']} SAVE STAR",
                                f"* Standing between clay and stars fills you with RESPONSIBILITY. HP restored ({self.max_hp}/{self.max_hp}), 5 Figs refilled & progress saved to Slot {self.active_save_slot}!")
            return
        nearest = min((n for n in self.wstate["npcs"] if math.hypot(px - n.x, py - n.y) < 62), key=lambda n: math.hypot(px - n.x, py - n.y), default=None)
        if not nearest:
            for (ix_s, iy_s, iname, iline) in WORLD_INSPECTABLES.get(self.cur_world_id, []):
                wx, wy = s2w(ix_s, iy_s)
                if math.hypot(px - wx, py - wy) < 62:
                    self.start_dialogue(iname, f"* {iline}"); return
        if nearest:
            if nearest.is_guardian: self.talk_to_temple_guardian()
            else:
                nearest.face_towards(px, py)
                if not self.handle_npc_quest_interaction(nearest):
                    lines = list(nearest.lines)
                    if self.wstate["lair_boss"].state == "calmed":
                        lines.append(f"* Word spread fast—thank you for calming {self.wstate['lair_boss'].name} peacefully!")
                    self.start_dialogue(nearest.name, lines)

    def interact_interior(self):
        ist = self.istate
        for b in ist.get("braziers", []):
            if not b["lit"] and math.hypot(self.ix - b["x"], self.iy - b["y"]) < 52:
                b["lit"] = True; self.snd.play("brazier")
                self.spawn_particles(b["x"], b["y"] - 8, GOLD, count=18, speed=90, size=5, life=0.6)
                lit_n = sum(1 for x in ist["braziers"] if x["lit"])
                if lit_n == len(ist["braziers"]):
                    self.snd.play("unlock"); self.show_popup("All 3 Braziers Lit! Sacred Altar Awakened!")
                else:
                    self.show_popup(f"Sanctuary Brazier Lit! ({lit_n}/3)")
                return
        for ch in ist["chests"]:
            if not ch.opened and math.hypot(self.ix - ch.x, self.iy - ch.y) < 56: self.apply_chest_reward(ch); return
        if ist["altar_pos"] and math.hypot(self.ix - ist["altar_pos"][0], self.iy - ist["altar_pos"][1]) < 68:
            self.spawn_particles(ist["altar_pos"][0], ist["altar_pos"][1], CYAN, count=18, speed=90, size=5, life=0.65)
            self.claim_temple_relic(ist["region"]); return
        nearest = min((n for n in ist["npcs"] if math.hypot(self.ix - n.x, self.iy - n.y) < 60), key=lambda n: math.hypot(self.ix - n.x, self.iy - n.y), default=None)
        if nearest:
            nearest.face_towards(self.ix, self.iy)
            if "Provisioner (Shop)" in nearest.name:
                self.prev_mode, self.mode, self.shop_cursor = "INTERIOR", "SHOP", 0; self.snd.play("select"); return
            self.start_dialogue(nearest.name, nearest.lines)

    def purchase_upgrade(self):
        u = self.upgrades[self.upgrade_cursor]
        if u["val"] >= u["max"]: self.show_popup(f"{u['name']} is already MAXED!"); return
        if self.essence < u["cost"]: self.show_popup(f"Need {u['cost']} Essence (have {self.essence})!"); return
        self.essence -= u["cost"]; u["val"] = min(u["max"], u["val"] + u["step"]); u["cost"] = int(u["cost"] * 1.4)
        if u["key"] == "max_hp": self.max_hp = u["val"] + (6 if self.has_relic("relic_christianity") else 0); self.hp = self.max_hp
        self.snd.play("upgrade"); self.show_popup(f"Upgraded {u['name']} to {u['val']}!")

    # -----------------------------------------------------------------------
    # INPUT HANDLING (HOMEPAGE, PAUSE, OBJECTIVES, AUDIO & GAMEPLAY)
    # -----------------------------------------------------------------------
    def title_menu_items(self):
        items = []
        if self.has_any_save():
            items.append(("continue", "Continue Journey"))
        items.extend([
            ("new", "New Journey"),
            ("load", "Load Save Slot"),
            ("options", "Audio & Controls"),
            ("credits", "Credits & Philosophy"),
        ])
        return items

    def current_region_quests(self):
        return [q for q in SIDE_QUESTS if q["region"] == self.cur_world_id] + [q for q in SIDE_QUESTS if q["region"] != self.cur_world_id]

    def handle_key(self, key):
        if self.transition_mode == "FADE_OUT": return
        mods = pygame.key.get_mods()
        if key == K_F11 or (key == K_RETURN and (mods & KMOD_ALT)):
            self.toggle_fullscreen(); return
        if self.mode == "CUTSCENE":
            self.cutscene.handle_key(key); return
        if key == K_F1: self.debug_physics = not self.debug_physics; self.show_popup(f"Physics Debug: {'ON' if self.debug_physics else 'OFF'}"); return
        if key == K_F9:
            self.demo_unlock = not self.demo_unlock; self.snd.play("unlock")
            self.show_popup("DEMO UNLOCK ON — All 8 Regions & Spire Open!" if self.demo_unlock else "Demo Unlock OFF (Sequential Mode)"); return
        if key == K_b:
            m = self.music.toggle_mute(); self.persist_settings(); self.show_popup("Music: MUTED" if m else "Music: ON"); return
        if key == K_h and self.mode in ("OVERWORLD", "INTERIOR"): self.show_hud = not self.show_hud; return
        if key == K_v and self.mode in ("OVERWORLD", "INTERIOR"):
            self.use_hi_res_sprites = not self.use_hi_res_sprites; self.snd.play("select")
            self.show_popup(f"Sprites: {'Static 16-Bit' if self.use_hi_res_sprites else 'Animated 4-Dir Sheets'}"); return

        # --- HOMEPAGE TITLE MENU ---
        if self.mode == "TITLE":
            items = self.title_menu_items()
            self.title_cursor %= len(items)
            if key in (K_UP, K_w): self.title_cursor = (self.title_cursor - 1) % len(items); self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.title_cursor = (self.title_cursor + 1) % len(items); self.snd.play("blip")
            elif key in (K_RETURN, K_z, K_SPACE):
                act = items[self.title_cursor][0]; self.snd.play("select")
                if act == "continue":
                    for s in (1, 2, 3):
                        if self.get_slot_summary(s): self.load_game(s); return
                elif act == "new":
                    self.reset_game()
                    def _after_creation():
                        self.mode = "OVERWORLD"; self.nefesh_seen.add("canaan"); self.sync_music()
                        self.show_popup("Chapter 1: Land of Canaan — Claim the Shmittah Hourglass!")
                    self.start_cutscene("creation", on_finish=_after_creation)
                elif act == "load":
                    self.prev_mode, self.mode, self.load_cursor = "TITLE", "LOAD_MENU", 0
                elif act == "options":
                    self.prev_mode, self.mode, self.options_cursor = "TITLE", "OPTIONS", 0
                elif act == "credits":
                    self.mode = "CREDITS"
            return

        if self.mode == "LOAD_MENU":
            if key in (K_UP, K_w): self.load_cursor = (self.load_cursor - 1) % 3; self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.load_cursor = (self.load_cursor + 1) % 3; self.snd.play("blip")
            elif key in (K_x, K_ESCAPE): self.mode = self.prev_mode
            elif key in (K_RETURN, K_z, K_SPACE):
                slot = self.load_cursor + 1
                if self.prev_mode == "PAUSE":
                    self.save_game(slot=slot); self.mode = "OVERWORLD"
                else:
                    if not self.load_game(slot):
                        self.snd.play("lock_miss"); self.show_popup(f"Slot {slot} is empty!")
            return

        if self.mode == "OPTIONS":
            if key in (K_UP, K_w): self.options_cursor = (self.options_cursor - 1) % 5; self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.options_cursor = (self.options_cursor + 1) % 5; self.snd.play("blip")
            elif key in (K_LEFT, K_a, K_RIGHT, K_d, K_z, K_RETURN, K_SPACE):
                delta = -0.10 if key in (K_LEFT, K_a) else 0.10
                if self.options_cursor == 0: self.cycle_window_size()
                elif self.options_cursor == 1: self.music.toggle_mute()
                elif self.options_cursor == 2: self.music.set_volume(self.music.volume + delta)
                elif self.options_cursor == 3: self.snd.volume = max(0.0, min(1.0, self.snd.volume + delta)); self.snd.play("blip")
                elif self.options_cursor == 4: self.use_hi_res_sprites = not self.use_hi_res_sprites
                self.persist_settings(); self.snd.play("select")
            elif key in (K_x, K_ESCAPE): self.mode = self.prev_mode
            return

        if self.mode == "CREDITS":
            if key in (K_x, K_ESCAPE, K_RETURN, K_z, K_SPACE): self.mode = "TITLE"
            return

        if self.mode == "PAUSE":
            p_opts = ["Resume Journey", "Save Progress (Slot Menu)", "Objectives & Missions [J]", "Audio & Controls", "Return to Homepage"]
            if key in (K_UP, K_w): self.pause_cursor = (self.pause_cursor - 1) % len(p_opts); self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.pause_cursor = (self.pause_cursor + 1) % len(p_opts); self.snd.play("blip")
            elif key in (K_ESCAPE, K_x): self.mode = "OVERWORLD"
            elif key in (K_RETURN, K_z, K_SPACE):
                self.snd.play("select")
                if self.pause_cursor == 0: self.mode = "OVERWORLD"
                elif self.pause_cursor == 1: self.prev_mode, self.mode, self.load_cursor = "PAUSE", "LOAD_MENU", self.active_save_slot - 1
                elif self.pause_cursor == 2: self.prev_mode, self.mode = "OVERWORLD", "JOURNAL"
                elif self.pause_cursor == 3: self.prev_mode, self.mode, self.options_cursor = "PAUSE", "OPTIONS", 0
                elif self.pause_cursor == 4: self.mode = "TITLE"; self.sync_music()
            return

        if self.mode == "PROLOGUE":
            if key in (K_x, K_ESCAPE):
                self.mode = "OVERWORLD"; self.nefesh_seen.add("canaan"); self.sync_music()
                self.show_popup("Land of Canaan — Press [J] for Objectives & Side Quests!"); return
            if key in (K_z, K_RETURN, K_SPACE, K_RIGHT, K_d):
                if self.prologue_idx + 1 < len(PROLOGUE_SCENES): self.prologue_idx += 1; self.snd.play("blip")
                else:
                    self.mode = "OVERWORLD"; self.nefesh_seen.add("canaan"); self.sync_music(); self.snd.play("save")
                    self.show_popup("Chapter I: Land of Canaan — Press [J] for Objectives!")
            return

        if self.mode == "SHOP":
            if key in (K_x, K_ESCAPE): self.mode = "INTERIOR"
            elif key in (K_UP, K_w): self.shop_cursor = (self.shop_cursor - 1) % len(SHOP_ITEMS); self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.shop_cursor = (self.shop_cursor + 1) % len(SHOP_ITEMS); self.snd.play("blip")
            elif key in (K_z, K_RETURN, K_SPACE):
                it = SHOP_ITEMS[self.shop_cursor]
                if self.essence >= it["cost"]:
                    self.essence -= it["cost"]
                    if it["id"] == "fig": self.heals += 1
                    else: self.bag_items[it["id"]] = self.bag_items.get(it["id"], 0) + 1
                    self.snd.play("upgrade"); self.show_popup(f"Bought {it['name']}!")
                else:
                    self.snd.play("lock_miss"); self.show_popup(f"Need {it['cost']} Essence!")
            return

        if self.mode == "JOURNAL":
            if key in (K_j, K_x, K_ESCAPE): self.mode = self.prev_mode
            elif key in (K_LEFT, K_a): self.obj_tab = (self.obj_tab - 1) % 4; self.snd.play("blip")
            elif key in (K_RIGHT, K_d): self.obj_tab = (self.obj_tab + 1) % 4; self.snd.play("blip")
            elif self.obj_tab == 3 and self.bestiary:
                if key in (K_UP, K_w): self.bestiary_cursor = (self.bestiary_cursor - 1) % len(self.bestiary); self.snd.play("blip")
                elif key in (K_DOWN, K_s): self.bestiary_cursor = (self.bestiary_cursor + 1) % len(self.bestiary); self.snd.play("blip")
            elif self.obj_tab == 1:
                qlist = self.current_region_quests()
                if key in (K_UP, K_w): self.obj_q_cursor = (self.obj_q_cursor - 1) % len(qlist); self.snd.play("blip")
                elif key in (K_DOWN, K_s): self.obj_q_cursor = (self.obj_q_cursor + 1) % len(qlist); self.snd.play("blip")
                elif key in (K_z, K_RETURN, K_SPACE):
                    q = qlist[self.obj_q_cursor]
                    if self.quest_state[q["id"]]["status"] == "active":
                        self.tracked_quest_id = None if self.tracked_quest_id == q["id"] else q["id"]
                        self.snd.play("select"); self.show_popup(f"Compass Pinned: {q['title']}" if self.tracked_quest_id else "Compass Reset to Main Story")
                    else:
                        self.show_popup(f"Talk to {q['giver']} in {WORLD_BY_ID[q['region']]['name']} to accept!")
            return

        if self.mode == "WITS":
            if self.wits_phase == "CHOICE":
                if key in (K_UP, K_w): self.wits_cursor = (self.wits_cursor - 1) % 3; self.snd.play("blip")
                elif key in (K_DOWN, K_s): self.wits_cursor = (self.wits_cursor + 1) % 3; self.snd.play("blip")
                elif key in (K_1, K_2, K_3): self.submit_wits_choice({K_1: 0, K_2: 1, K_3: 2}[key])
                elif key in (K_z, K_RETURN, K_SPACE): self.submit_wits_choice(self.wits_cursor)
            elif self.wits_phase == "REPLY":
                if key in (K_z, K_RETURN, K_SPACE): self.start_wits_dodge()
            return

        if self.mode == "APEX_CLIMAX":
            if key in (K_UP, K_w): self.apex_cursor = (self.apex_cursor - 1) % 3; self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.apex_cursor = (self.apex_cursor + 1) % 3; self.snd.play("blip")
            elif key in (K_1, K_2, K_3): self.apex_cursor = {K_1: 0, K_2: 1, K_3: 2}[key]; self._commit_apex_choice()
            elif key in (K_z, K_RETURN, K_SPACE): self._commit_apex_choice()
            elif key in (K_x, K_ESCAPE): self.mode = "INTERIOR"
            return

        if self.mode == "REGION_MAP":
            if key in (K_TAB, K_x, K_ESCAPE): self.mode = "OVERWORLD"; self.snd.play("map_open")
            elif key == K_m: self.mode = "WORLD_MAP"; self.snd.play("select")
            return

        if self.mode == "INVENTORY":
            if key in (K_i, K_x, K_ESCAPE): self.mode = self.prev_mode
            return

        if self.mode == "LOCKPICK":
            if key in (K_SPACE, K_z, K_RETURN): self.attempt_lockpick_pin()
            elif key == K_r: self.lp_done = [False] * len(self.lp_pins); self.lp_speed = 1.90; self.snd.play("select")
            elif key in (K_x, K_ESCAPE): self.mode = self.prev_mode
            return

        if self.mode == "RIDDLE":
            if key in (K_UP, K_w): self.riddle_cursor = (self.riddle_cursor - 1) % 3; self.snd.play("blip")
            elif key in (K_DOWN, K_s): self.riddle_cursor = (self.riddle_cursor + 1) % 3; self.snd.play("blip")
            elif key in (K_1, K_2, K_3): self.submit_riddle_choice({K_1: 0, K_2: 1, K_3: 2}[key])
            elif key in (K_z, K_RETURN, K_SPACE): self.submit_riddle_choice(self.riddle_cursor)
            elif key in (K_x, K_ESCAPE): self.mode = self.prev_mode
            return

        if self.mode == "OVERWORLD":
            if key == K_ESCAPE: self.mode, self.pause_cursor = "PAUSE", 0; self.snd.play("select")
            elif key in (K_z, K_RETURN): self.interact_overworld()
            elif key == K_SPACE: self.cast_humus_wave()
            elif key == K_e:
                keys = pygame.key.get_pressed()
                dx = (1 if (keys[K_RIGHT] or keys[K_d]) else 0) - (1 if (keys[K_LEFT] or keys[K_a]) else 0)
                dy = (1 if (keys[K_DOWN] or keys[K_s]) else 0) - (1 if (keys[K_UP] or keys[K_w]) else 0)
                if self.player.trigger_dash(dx, dy, cooldown=0.30 if self.has_relic("relic_china") else 0.52):
                    self.snd.play("dash"); self.spawn_particles(self.player.x, self.player.y + 4, CYAN, count=8, speed=75, size=3, life=0.35)
            elif key == K_TAB: self.mode = "REGION_MAP"; self.snd.play("map_open")
            elif key == K_j: self.prev_mode, self.mode = "OVERWORLD", "JOURNAL"; self.snd.play("select")
            elif key == K_i: self.prev_mode, self.mode = "OVERWORLD", "INVENTORY"; self.snd.play("select")
            elif key == K_u: self.prev_mode, self.mode = "OVERWORLD", "UPGRADE"; self.snd.play("select")
            elif key == K_m: self.mode = "WORLD_MAP"; self.snd.play("select")
            elif key == K_c: self.prev_mode, self.mode = "OVERWORLD", "CODEX"; self.snd.play("select")
            elif key == K_f: self.export_charter_file(); self.mode = "ENDING"; self.snd.play("save")
            return

        if self.mode == "INTERIOR":
            if key in (K_z, K_RETURN, K_SPACE): self.interact_interior()
            elif key in (K_x, K_ESCAPE): self.exit_interior()
            elif key == K_j: self.prev_mode, self.mode = "INTERIOR", "JOURNAL"; self.snd.play("select")
            elif key == K_i: self.prev_mode, self.mode = "INTERIOR", "INVENTORY"; self.snd.play("select")
            elif key == K_u: self.prev_mode, self.mode = "INTERIOR", "UPGRADE"; self.snd.play("select")
            elif key == K_c: self.prev_mode, self.mode = "INTERIOR", "CODEX"; self.snd.play("select")
            return

        if self.mode == "UPGRADE":
            if key in (K_u, K_x, K_ESCAPE): self.mode = self.prev_mode
            elif key in (K_LEFT, K_a): self.upgrade_cursor = (self.upgrade_cursor - 1) % len(self.upgrades); self.snd.play("blip")
            elif key in (K_RIGHT, K_d): self.upgrade_cursor = (self.upgrade_cursor + 1) % len(self.upgrades); self.snd.play("blip")
            elif key in (K_z, K_RETURN, K_SPACE): self.purchase_upgrade()
            return

        if self.mode == "DIALOGUE":
            if key in (K_z, K_RETURN, K_SPACE, K_x, K_ESCAPE):
                if self.dlg_chars < len(self.dlg_lines[self.dlg_idx]): self.dlg_chars = len(self.dlg_lines[self.dlg_idx])
                elif self.dlg_idx + 1 < len(self.dlg_lines): self.dlg_idx += 1; self.dlg_chars = 0
                else:
                    self.mode = self.prev_mode
                    cb, self.dlg_after_cb = self.dlg_after_cb, None
                    if cb: cb()
            return

        if self.mode == "WORLD_MAP":
            if key in (K_m, K_x, K_ESCAPE): self.mode = "OVERWORLD"
            elif key == K_TAB: self.mode = "REGION_MAP"; self.snd.play("map_open")
            elif key in (K_LEFT, K_a, K_UP, K_w): self.map_cursor = (self.map_cursor - 1) % len(WORLDS); self.snd.play("blip")
            elif key in (K_RIGHT, K_d, K_DOWN, K_s): self.map_cursor = (self.map_cursor + 1) % len(WORLDS); self.snd.play("blip")
            elif key in (K_z, K_RETURN, K_SPACE):
                twid = WORLDS[self.map_cursor]["id"]
                ok, msg = is_region_unlocked(twid, self.mantle_relics, self.demo_unlock)
                if not ok: self.snd.play("lock_miss"); self.show_popup(msg)
                else: self.enter_world(twid); self.mode = "OVERWORLD"; self.snd.play("save")
            return

        if self.mode == "CODEX":
            entries = self.cpb.get("entries", [])
            if key in (K_c, K_x, K_ESCAPE): self.mode = self.prev_mode if self.cur_interior_id else "OVERWORLD"
            elif entries and key in (K_LEFT, K_a): self.codex_idx = (self.codex_idx - 1) % len(entries)
            elif entries and key in (K_RIGHT, K_d): self.codex_idx = (self.codex_idx + 1) % len(entries)
            return

        if self.mode == "ENDING":
            if key in (K_x, K_ESCAPE): self.mode = "INTERIOR" if self.cur_interior_id else "OVERWORLD"
            elif key == K_r: self.reset_game()
            return

        if self.mode == "BATTLE":
            if self.battle_phase == "CHOICE":
                if key in (K_LEFT, K_a): self.battle_cursor = (self.battle_cursor - 1) % 4; self.snd.play("blip")
                elif key in (K_RIGHT, K_d): self.battle_cursor = (self.battle_cursor + 1) % 4; self.snd.play("blip")
                elif key in (K_1, K_2, K_3): self.do_battle_action({K_1: 0, K_2: 1, K_3: 2}[key])
                elif key in (K_4, K_ESCAPE): self.do_battle_action(3)
                elif key in (K_z, K_RETURN, K_SPACE): self.do_battle_action(self.battle_cursor)
            elif self.battle_phase == "TALK_SUB":
                if key in (K_UP, K_w, K_DOWN, K_s, K_LEFT, K_a, K_RIGHT, K_d): self.talk_sub_cursor = 1 - self.talk_sub_cursor; self.snd.play("blip")
                elif key == K_1: self.execute_talk_posture(0)
                elif key == K_2: self.execute_talk_posture(1)
                elif key in (K_z, K_RETURN, K_SPACE): self.execute_talk_posture(self.talk_sub_cursor)
                elif key in (K_x, K_ESCAPE): self.battle_phase = "CHOICE"
            elif self.battle_phase == "ITEM_SUB":
                if key in (K_UP, K_w, K_LEFT, K_a): self.item_sub_cursor = (self.item_sub_cursor - 1) % 4; self.snd.play("blip")
                elif key in (K_DOWN, K_s, K_RIGHT, K_d): self.item_sub_cursor = (self.item_sub_cursor + 1) % 4; self.snd.play("blip")
                elif key in (K_1, K_2, K_3, K_4): self.execute_battle_item({K_1: 0, K_2: 1, K_3: 2, K_4: 3}[key])
                elif key in (K_z, K_RETURN, K_SPACE): self.execute_battle_item(self.item_sub_cursor)
                elif key in (K_x, K_ESCAPE): self.battle_phase = "CHOICE"
            elif self.battle_phase == "STRIKE_BAR":
                if key in (K_z, K_RETURN, K_SPACE): self.execute_timed_strike()
            elif self.battle_phase == "RESULT":
                if key in (K_z, K_RETURN, K_SPACE): self.start_dodge(soft=(self.battle_cursor == 0))

    def _commit_apex_choice(self):
        self.final_choice = self.apex_cursor
        if self.apex_cursor == 0:
            self.stats["humus"] += 12; self.stats["mantle"] += 15; self.charter.append("[APEX CHOICE] Bolted the Ladder into Living Humus (CPB p. 36).")
        elif self.apex_cursor == 1:
            self.stats["ascent"] += 20; self.stats["humus"] -= 25; self.charter.append("[APEX CHOICE] Claimed the Top Hat & Severed Block of Earth (CPB p. 36).")
        else:
            self.stats["ascent"] -= 20; self.stats["humus"] += 12; self.charter.append("[APEX CHOICE] Sealed the Spire in Stillness (CPB p. 13).")
        self.clamp_stats(); self.export_charter_file(); self.save_game(silent=True)
        self.mode = "ENDING"; self.snd.play("unlock")

    def handle_click(self, pos):
        if self.mode == "WITS":
            if self.wits_phase == "CHOICE":
                for i in range(3):
                    if pygame.Rect(46, 318 + i * 68, WIDTH - 92, 60).collidepoint(pos):
                        self.wits_cursor = i; self.submit_wits_choice(i); return
            elif self.wits_phase == "REPLY":
                self.start_wits_dodge(); return
        if self.mode == "LOCKPICK": self.attempt_lockpick_pin(); return
        if self.mode == "RIDDLE":
            for i in range(3):
                if pygame.Rect(74, 240 + i * 74, WIDTH - 148, 60).collidepoint(pos): self.riddle_cursor = i; self.submit_riddle_choice(i); return
        if self.mode == "APEX_CLIMAX":
            for i in range(3):
                if pygame.Rect(74, 224 + i * 82, WIDTH - 148, 68).collidepoint(pos): self.apex_cursor = i; self._commit_apex_choice(); return
        if self.mode == "JOURNAL":
            for i in range(4):
                if pygame.Rect(50 + i * 176, 72, 168, 28).collidepoint(pos): self.obj_tab = i; self.snd.play("blip"); return
        if self.mode == "WORLD_MAP":
            map_rect = pygame.Rect(30, 56, WIDTH - 60, HEIGHT - 120)
            for w in WORLDS:
                px, py = map_rect.left + int(w["map_pos"][0] * map_rect.width), map_rect.top + int(w["map_pos"][1] * map_rect.height)
                if math.hypot(pos[0] - px, pos[1] - py) < 28:
                    ok, msg = is_region_unlocked(w["id"], self.mantle_relics, self.demo_unlock)
                    if not ok: self.snd.play("lock_miss"); self.show_popup(msg); return
                    self.enter_world(w["id"]); self.mode = "OVERWORLD"; self.snd.play("save"); return
        elif self.mode == "BATTLE":
            if self.battle_phase == "CHOICE":
                for i in range(4):
                    if pygame.Rect(42 + i * 192, HEIGHT - 82, 174, 54).collidepoint(pos): self.battle_cursor = i; self.do_battle_action(i); return
            elif self.battle_phase == "STRIKE_BAR": self.execute_timed_strike()

    # -----------------------------------------------------------------------
    # 16-BIT CARVED WOOD & BRASS RENDERING
    # -----------------------------------------------------------------------
    def draw_shadow(self, dx, dy, rad_x=11, rad_y=5):
        sh = pygame.Surface((rad_x * 2, rad_y * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 105), (0, 0, rad_x * 2, rad_y * 2))
        self.screen.blit(sh, (dx - rad_x, dy - rad_y + 3))

    def draw_title(self):
        if self.title_bg_img:
            self.screen.blit(self.title_bg_img, (0, 0))
        else:
            self.screen.fill((22, 18, 16))
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((16, 12, 10, 168))
        self.screen.blit(ov, (0, 0))

        # Ornate carved wooden title crest
        draw_ribbon_header(self.screen, self.font_xl, GAME_TITLE, WIDTH // 2, 42, accent=BRASS_BRIGHT)
        sub = self.font_sm.render(GAME_SUBTITLE + "  ·  Demo", True, PARCHMENT)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 98))

        # Animated Clayman & Spirit Fox companions standing beside the title menu
        p_f, _ = pick_sheet_frame(self.anim_player_sheet, "down", self.tick * 0.015, True, self.tick)
        self.screen.blit(pygame.transform.scale(p_f, (64, 78)), (112, 232))
        if self.sp_fox:
            self.screen.blit(pygame.transform.scale(self.sp_fox, (54, 54)), (634, 256 + int(math.sin(self.tick * 0.08) * 3)))

        # Menu Panel
        items = self.title_menu_items()
        self.title_cursor %= len(items)
        mh = 36 + len(items) * 44
        mrect = pygame.Rect(WIDTH // 2 - 170, 152, 340, mh)
        draw_rpg_panel(self.screen, mrect, alpha=238, accent=BRASS, fill=(30, 22, 18))

        for idx, (_, label) in enumerate(items):
            sel = (idx == self.title_cursor)
            ry = mrect.top + 20 + idx * 44
            btn = pygame.Rect(mrect.left + 22, ry, mrect.width - 44, 34)
            if sel:
                pygame.draw.rect(self.screen, (72, 46, 28), btn, border_radius=5)
                pygame.draw.rect(self.screen, BRASS_BRIGHT, btn, 2, border_radius=5)
                draw_pixel_heart(self.screen, btn.left + 16, btn.centery, size=5)
            txt = self.font_md.render(label, True, BRASS_BRIGHT if sel else PARCHMENT)
            self.screen.blit(txt, (btn.centerx - txt.get_width() // 2 + (8 if sel else 0), btn.top + 8))

        # Bottom Controls Ribbon
        foot = "[Up/Down] Select · [Enter/Z] Confirm · [F11] Fullscreen · [B] Mute"
        draw_rpg_panel(self.screen, (WIDTH // 2 - 275, HEIGHT - 48, 550, 32), alpha=210, accent=WOOD_LIGHT, rivets=False)
        fs = self.font_xs.render(foot, True, PARCHMENT)
        self.screen.blit(fs, (WIDTH // 2 - fs.get_width() // 2, HEIGHT - 38))
        self.draw_popup_and_fade()

    def draw_load_menu(self):
        if self.prev_mode == "PAUSE": self.draw_overworld()
        else: self.draw_title()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 215)); self.screen.blit(ov, (0, 0))
        is_saving = (self.prev_mode == "PAUSE")
        draw_ribbon_header(self.screen, self.font_lg, "SAVE JOURNEY — PICK A SLOT" if is_saving else "LOAD SAVED JOURNEY", WIDTH // 2, 42)
        draw_rpg_panel(self.screen, (74, 108, WIDTH - 148, 344), alpha=242, accent=BRASS)

        for i in range(3):
            slot = i + 1
            sel = (i == self.load_cursor)
            info = self.get_slot_summary(slot)
            card = pygame.Rect(102, 134 + i * 96, WIDTH - 204, 80)
            pygame.draw.rect(self.screen, (62, 42, 26) if sel else (38, 28, 22), card, border_radius=6)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_LIGHT, card, 3 if sel else 1, border_radius=6)
            hdr = fit_text(f"SLOT {slot}" + ("  (Active)" if slot == self.active_save_slot else ""), self.font_md, card.width - 32)
            self.screen.blit(self.font_md.render(hdr, True, BRASS_BRIGHT if sel else GOLD), (card.left + 16, card.top + 10))
            if info:
                sline = fit_text(f"{info['world']} · Artifacts {info['relics']}/7 · Quests {info['quests']}/24 · HP {info['hp']}", self.font_sm, card.width - 32)
                self.screen.blit(self.font_sm.render(sline, True, CREAM), (card.left + 16, card.top + 35))
                self.screen.blit(self.font_xs.render(fit_text(f"Saved: {info['ts']}", self.font_xs, card.width - 32), True, MUTED_WARM), (card.left + 16, card.top + 56))
            else:
                self.screen.blit(self.font_sm.render("— Empty Save Slot —", True, MUTED_WARM), (card.left + 16, card.top + 38))

        foot_s = fit_text("[Up/Down] Choose Slot  ·  [Z/Enter] " + ("Save Here" if is_saving else "Load") + "  ·  [Esc] Back", self.font_xs, WIDTH - 80)
        foot = self.font_xs.render(foot_s, True, PARCHMENT)
        self.screen.blit(foot, (WIDTH // 2 - foot.get_width() // 2, 468))
        self.draw_popup_and_fade()

    def draw_options(self):
        if self.prev_mode == "PAUSE": self.draw_overworld()
        else: self.draw_title()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 215)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_lg, "DISPLAY, AUDIO & CONTROLS", WIDTH // 2, 22)
        panel = pygame.Rect(52, 74, WIDTH - 104, 456)
        draw_rpg_panel(self.screen, panel, alpha=244, accent=BRASS)

        disp_lbl = "FULLSCREEN" if self.fullscreen else f"Windowed ({int(round(self.window_scale * 100))}%)"
        rows = [
            ("Display Mode ([F11] / Alt+Enter)", disp_lbl, None),
            ("Mute Background Music ([B])", "MUTED" if self.music.muted else "ON (Calm)", None),
            ("Music Volume (Calm Default 28%)", f"{int(self.music.volume * 100)}%", self.music.volume),
            ("Sound Effects Volume", f"{int(self.snd.volume * 100)}%", self.snd.volume),
            ("Overworld Sprite Style ([V])", "Static 16-Bit" if self.use_hi_res_sprites else "Animated 4-Dir", None),
        ]
        for i, (lbl, val, ratio) in enumerate(rows):
            sel = (i == self.options_cursor)
            ry = panel.top + 18 + i * 44
            rr = pygame.Rect(panel.left + 22, ry, panel.width - 44, 36)
            pygame.draw.rect(self.screen, (62, 42, 26) if sel else (38, 28, 22), rr, border_radius=5)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_LIGHT, rr, 2 if sel else 1, border_radius=5)
            lbl_fit = fit_text(lbl, self.font_sm, rr.width - 210)
            self.screen.blit(self.font_sm.render(lbl_fit, True, BRASS_BRIGHT if sel else CREAM), (rr.left + 12, rr.top + 10))
            if ratio is not None:
                draw_pixel_bar(self.screen, rr.right - 178, rr.top + 11, 112, 14, ratio, TURQUOISE)
                vs = self.font_sm.render(val, True, GOLD)
                self.screen.blit(vs, (rr.right - vs.get_width() - 12, rr.top + 10))
            else:
                vs = self.font_sm.render(fit_text(val, self.font_sm, 180), True, GOLD)
                self.screen.blit(vs, (rr.right - vs.get_width() - 12, rr.top + 10))

        # Clean 2-column Controls Reference (guaranteed well inside panel borders!)
        cy0 = panel.top + 248
        pygame.draw.line(self.screen, WOOD_LIGHT, (panel.left + 22, cy0), (panel.right - 22, cy0), 1)
        self.screen.blit(self.font_sm.render("CONTROLS:", True, GOLD), (panel.left + 24, cy0 + 10))
        left_ctrls = [
            "Move: WASD / Arrows  (Shift: Sprint)",
            "Interact / Talk / Doors: [Z] / [Enter]",
            "Objectives & Quests: [J]",
            "Satchel / Bag: [I]  ·  Upgrades: [U]",
            "Fullscreen: [F11] or [Alt+Enter]",
        ]
        right_ctrls = [
            "Dash: [E]   ·   Humus Wave: [Space]",
            "Region Map: [TAB]  ·  World Map: [M]",
            "Philosophy Codex: [C]",
            "Mute Music: [B]  ·  Pause/Save: [Esc]",
            "Demo Unlock All Regions: [F9]",
        ]
        col_w = (panel.width - 64) // 2
        col2_x = panel.left + 32 + col_w + 16
        for j in range(len(left_ctrls)):
            yy = cy0 + 34 + j * 24
            self.screen.blit(self.font_xs.render(fit_text(left_ctrls[j], self.font_xs, col_w), True, PARCHMENT), (panel.left + 24, yy))
            self.screen.blit(self.font_xs.render(fit_text(right_ctrls[j], self.font_xs, col_w), True, PARCHMENT), (col2_x, yy))
        ft = self.font_xs.render("[Up/Down] Select  ·  [Left/Right/Enter] Adjust  ·  [Esc] Return", True, MUTED_WARM)
        self.screen.blit(ft, (WIDTH // 2 - ft.get_width() // 2, panel.bottom - 26))

    def draw_credits(self):
        self.draw_title()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 225)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_lg, "TO DUST YOU WILL RETURN — CREDITS", WIDTH // 2, 42)
        box = pygame.Rect(52, 104, WIDTH - 104, 376)
        draw_rpg_panel(self.screen, box, alpha=244, accent=BRASS)
        lines = [
            ("Core Inquiry (Commonplace Book):", GOLD),
            ('"What would technological progress be if carried as responsibility', CYAN),
            ('and not claimed as a right?"', CYAN),
            ("", PARCHMENT),
            ("8 Ecological Traditions Explored:", GOLD),
            ("Judaism (Shmittah) · Hinduism/Buddhism (Ahimsa) · Taoism (Wu-Wei)", PARCHMENT),
            ("Mistassini Cree (Kinship) · Aboriginal Dreaming (Songlines)", PARCHMENT),
            ("Islam (Khalifa & Mizan) · Christianity (Avad) · Transhumanism", PARCHMENT),
            ("", PARCHMENT),
            ("Demo: 8 Regions, 16 Interiors, 7 Artifacts, 24 Side Quests,", PARCHMENT),
            ("AI Francis Bacon Battle of Wits & Field of Reeds Finale.", PARCHMENT),
        ]
        for i, (ln, col) in enumerate(lines):
            if ln:
                self.screen.blit(self.font_sm.render(fit_text(ln, self.font_sm, box.width - 48), True, col), (box.left + 24, box.top + 24 + i * 26))
        ft = self.font_xs.render("Press [Esc] or [Enter] to Return", True, YELLOW)
        self.screen.blit(ft, (WIDTH // 2 - ft.get_width() // 2, box.bottom - 30))

    def draw_pause(self):
        self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 195)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_lg, "JOURNEY PAUSED", WIDTH // 2, 86)
        p_opts = ["Resume Journey", "Save Progress (Slot Menu)", "Objectives & Missions [J]", "Audio & Controls", "Return to Homepage"]
        draw_rpg_panel(self.screen, (WIDTH // 2 - 175, 148, 350, 272), alpha=244, accent=BRASS)
        for i, lbl in enumerate(p_opts):
            sel = (i == self.pause_cursor)
            rr = pygame.Rect(WIDTH // 2 - 148, 174 + i * 44, 296, 34)
            if sel:
                pygame.draw.rect(self.screen, (68, 44, 26), rr, border_radius=5)
                pygame.draw.rect(self.screen, BRASS_BRIGHT, rr, 2, border_radius=5)
                draw_pixel_heart(self.screen, rr.left + 16, rr.centery, size=5)
            t = self.font_md.render(lbl, True, BRASS_BRIGHT if sel else PARCHMENT)
            self.screen.blit(t, (rr.centerx - t.get_width() // 2 + (8 if sel else 0), rr.top + 8))

    def draw_prologue(self):
        self.screen.fill((16, 12, 10))
        title, lines, col = PROLOGUE_SCENES[self.prologue_idx]
        draw_rpg_panel(self.screen, (34, 34, WIDTH - 68, HEIGHT - 68), alpha=245, accent=col)
        self.screen.blit(self.font_lg.render(title, True, col), (64, 72))
        if self.sp_player: self.screen.blit(self.sp_player, (WIDTH - 130, 62))
        y = 148
        for para in lines:
            for ln in wrap_text(para, self.font_md, WIDTH - 140):
                self.screen.blit(self.font_md.render(ln, True, WHITE), (64, y)); y += 26
            y += 18
        step_str = f"Scene {self.prologue_idx + 1}/{len(PROLOGUE_SCENES)}   ·   [Z / Enter] Continue   ·   [Esc] Skip"
        self.screen.blit(self.font_sm.render(step_str, True, YELLOW), (WIDTH // 2 - self.font_sm.size(step_str)[0] // 2, HEIGHT - 66))

    def draw_journal(self):
        """Dedicated [J] Objectives & Missions Hub (4 Tabs, Zero-Overflow Layout)."""
        if self.prev_mode == "INTERIOR" and self.cur_interior_id: self.draw_interior()
        else: self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((10, 8, 8, 224)); self.screen.blit(ov, (0, 0))
        draw_rpg_panel(self.screen, (24, 18, WIDTH - 48, HEIGHT - 36), alpha=246, accent=BRASS)
        draw_ribbon_header(self.screen, self.font_lg, "OBJECTIVES & MISSIONS HUB", WIDTH // 2, 24)

        q_done = sum(1 for v in self.quest_state.values() if v["status"] == "completed")
        tabs = [f"1. STORY ({len(self.visited)}/8)", f"2. QUESTS ({q_done}/24)", f"3. RELICS ({len(self.mantle_relics)}/7)", f"4. GUIDE ({len(self.bestiary)})"]
        for i, tlbl in enumerate(tabs):
            sel = (i == self.obj_tab)
            tr = pygame.Rect(46 + i * 178, 70, 170, 28)
            pygame.draw.rect(self.screen, (72, 48, 28) if sel else (38, 28, 22), tr, border_radius=5)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_LIGHT, tr, 2 if sel else 1, border_radius=5)
            ts = self.font_xs.render(fit_text(tlbl, self.font_xs, tr.width - 10), True, BRASS_BRIGHT if sel else MUTED_WARM)
            self.screen.blit(ts, (tr.centerx - ts.get_width() // 2, tr.top + 8))

        if self.obj_tab == 0:
            _, _, cur_goal, _ = self.get_compass_target()
            grect = pygame.Rect(46, 106, WIDTH - 92, 30)
            pygame.draw.rect(self.screen, (52, 36, 22), grect, border_radius=5)
            pygame.draw.rect(self.screen, BRASS_BRIGHT, grect, 2, border_radius=5)
            gtxt = fit_text(f"CURRENT GOAL: {cur_goal}  (Artifacts: {len(self.mantle_relics)}/7)", self.font_sm, grect.width - 20)
            self.screen.blit(self.font_sm.render(gtxt, True, BRASS_BRIGHT), (grect.left + 10, grect.top + 8))

            y = 144
            for idx, w in enumerate(WORLDS):
                wid = w["id"]; st = self.world_states[wid]
                here = (wid == self.cur_world_id)
                rr = pygame.Rect(46, y, WIDTH - 92, 34)
                pygame.draw.rect(self.screen, (58, 40, 26) if here else (30, 24, 22), rr, border_radius=4)
                pygame.draw.rect(self.screen, BRASS_BRIGHT if here else WOOD_MID, rr, 1, border_radius=4)
                name_s = fit_text(f"{idx+1}. {w['name']} — {w['temple_name']}", self.font_sm, 362)
                self.screen.blit(self.font_sm.render(name_s, True, BRASS_BRIGHT if here else CREAM), (rr.left + 10, y + 9))
                bst = st["lair_boss"].state
                self.screen.blit(self.font_xs.render(f"Boss:{bst.upper()}", True, GREEN if bst == "calmed" else (ORANGE if bst == "defeated" else RED)), (rr.left + 382, y + 10))
                self.screen.blit(self.font_xs.render("Temple:OPEN" if st["guardian_data"]["unlocked"] else "Temple:SEALED", True, GREEN if st["guardian_data"]["unlocked"] else MUTED), (rr.left + 492, y + 10))
                has_r = (WORLD_GEOMETRY[wid]["relic_info"]["id"] in self.mantle_relics) or (wid == "spire" and self.final_choice is not None)
                self.screen.blit(self.font_xs.render("Art:OK" if has_r else ("Apex" if wid == "spire" else "Art:--"), True, CYAN if has_r else MUTED), (rr.right - 76, y + 10))
                y += 38
            outcome, _, ocol = self.compute_ending_verdict()
            self.screen.blit(self.font_sm.render(fit_text(f"Trajectory: {outcome}", self.font_sm, WIDTH - 104), True, ocol), (48, HEIGHT - 76))

        elif self.obj_tab == 1:
            # TAB 2: 24 REGIONAL SIDE QUESTS (5 spacious 2-line cards so ZERO text ever bleeds!)
            qlist = self.current_region_quests()
            self.obj_q_cursor %= len(qlist)
            vis_n = 5
            page_start = max(0, min(len(qlist) - vis_n, self.obj_q_cursor - 2))
            y = 108
            for idx in range(page_start, min(len(qlist), page_start + vis_n)):
                q = qlist[idx]; qs = self.quest_state[q["id"]]
                sel = (idx == self.obj_q_cursor)
                pinned = (self.tracked_quest_id == q["id"])
                rr = pygame.Rect(46, y, WIDTH - 92, 68)
                pygame.draw.rect(self.screen, (62, 44, 28) if sel else (30, 24, 22), rr, border_radius=5)
                pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_MID, rr, 2 if sel else 1, border_radius=5)
                st_str = "DONE" if qs["status"] == "completed" else (f"READY ({qs['progress']}/{q['target']})" if (qs["status"] == "active" and qs["progress"] >= q["target"]) else (f"ACTIVE {qs['progress']}/{q['target']}" if qs["status"] == "active" else "AVAILABLE"))
                st_col = GREEN if qs["status"] == "completed" else (GOLD if "READY" in st_str else (CYAN if qs["status"] == "active" else MUTED_WARM))
                st_s = self.font_xs.render(st_str, True, st_col)
                tag = ("★ [PIN] " if pinned else "") + f"{q['title']} ({WORLD_BY_ID[q['region']]['name']})"
                tag_fit = fit_text(tag, self.font_sm, rr.width - st_s.get_width() - 32)
                self.screen.blit(self.font_sm.render(tag_fit, True, BRASS_BRIGHT if sel else CREAM), (rr.left + 10, rr.top + 6))
                self.screen.blit(st_s, (rr.right - st_s.get_width() - 12, rr.top + 8))
                # Wrap giver + full description cleanly across 2 lines inside rr.width - 20!
                dlines = safe_wrap_lines(f"Giver: {q['giver']} · {q['desc']}", self.font_xs, rr.width - 22)
                for di, dln in enumerate(dlines[:2]):
                    if di == 1 and len(dlines) > 2:
                        dln = fit_text(dln + " ...", self.font_xs, rr.width - 22)
                    self.screen.blit(self.font_xs.render(dln, True, PARCHMENT), (rr.left + 10, rr.top + 27 + di * 18))
                y += 74
            hint_s = fit_text(f"[Up/Down] Browse ({self.obj_q_cursor+1}/{len(qlist)})  ·  [Z/Enter] Pin Active Mission to Compass", self.font_xs, WIDTH - 104)
            self.screen.blit(self.font_xs.render(hint_s, True, YELLOW), (48, HEIGHT - 70))

        elif self.obj_tab == 2:
            y = 112
            for w in WORLDS[:7]:
                rinfo = WORLD_GEOMETRY[w["id"]]["relic_info"]
                owned = rinfo["id"] in self.mantle_relics
                rr = pygame.Rect(46, y, WIDTH - 92, 48)
                pygame.draw.rect(self.screen, (34, 46, 36) if owned else (30, 24, 22), rr, border_radius=5)
                pygame.draw.rect(self.screen, SAGE if owned else WOOD_MID, rr, 2 if owned else 1, border_radius=5)
                t_fit = fit_text(("★ " if owned else "○ ") + f"{rinfo['name']}  ({w['temple_name']})", self.font_sm, rr.width - 24)
                p_fit = fit_text(f"Perk: {rinfo['perk']} · {rinfo['tradition']}", self.font_xs, rr.width - 24)
                self.screen.blit(self.font_sm.render(t_fit, True, BRASS_BRIGHT if owned else MUTED_WARM), (rr.left + 12, rr.top + 6))
                self.screen.blit(self.font_xs.render(p_fit, True, CYAN if owned else (130, 120, 110)), (rr.left + 12, rr.top + 27))
                y += 54

        else:
            if not self.bestiary:
                msg = fit_text("Encounter roaming machines or Lair Bosses to log them in your Field Guide!", self.font_md, WIDTH - 120)
                self.screen.blit(self.font_md.render(msg, True, MUTED_WARM), (60, 210))
            else:
                entries = list(self.bestiary.items())
                self.bestiary_cursor %= len(entries)
                vis_n = 5
                start_i = max(0, min(len(entries) - vis_n, self.bestiary_cursor - 2))
                y = 108
                for idx in range(start_i, min(len(entries), start_i + vis_n)):
                    ename, info = entries[idx]; sel = (idx == self.bestiary_cursor)
                    rr = pygame.Rect(46, y, WIDTH - 92, 66)
                    pygame.draw.rect(self.screen, (62, 44, 28) if sel else (30, 24, 22), rr, border_radius=5)
                    pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_MID, rr, 2 if sel else 1, border_radius=5)
                    st_c = GREEN if info["status"] == "CALMED" else (ORANGE if info["status"] == "DEFEATED" else CYAN)
                    st_s = self.font_xs.render(info["status"], True, st_c)
                    tag = ("★ BOSS: " if info["boss"] else "• ") + f"{ename} ({info['region']} · HP {info['hp']})"
                    self.screen.blit(self.font_sm.render(fit_text(tag, self.font_sm, rr.width - st_s.get_width() - 32), True, BRASS_BRIGHT if sel else CREAM), (rr.left + 12, rr.top + 6))
                    self.screen.blit(st_s, (rr.right - st_s.get_width() - 12, rr.top + 8))
                    llines = safe_wrap_lines(info["lore"], self.font_xs, rr.width - 24)
                    for li, lln in enumerate(llines[:2]):
                        self.screen.blit(self.font_xs.render(lln, True, PARCHMENT), (rr.left + 12, rr.top + 27 + li * 17))
                    y += 72
        ft = self.font_xs.render("[Left/Right] Switch Tab   ·   [J / Esc] Close Hub", True, MUTED_WARM)
        self.screen.blit(ft, (WIDTH // 2 - ft.get_width() // 2, HEIGHT - 44))

    def draw_apex_climax(self):
        self.draw_interior()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((10, 8, 8, 228)); self.screen.blit(ov, (0, 0))
        draw_rpg_panel(self.screen, (46, 40, WIDTH - 92, HEIGHT - 80), alpha=246, accent=BRASS_BRIGHT)
        self.screen.blit(self.font_lg.render("THE APEX DILEMMA — CPB p. 36 FINAL CHOICE", True, GOLD), (74, 62))
        y = 104
        for ln in wrap_text("What would technological progress be if carried as RESPONSIBILITY and not claimed as a RIGHT? Choose the fate of The Ladder & The Humus:", self.font_md, WIDTH - 148):
            self.screen.blit(self.font_md.render(ln, True, WHITE), (74, y)); y += 24
        self.screen.blit(self.font_xs.render(f"Mantle Relics: {len(self.mantle_relics)}/7  ·  Ascent:{self.stats['ascent']}  Humus:{self.stats['humus']}  Mantle:{self.stats['mantle']}  Commons:{self.stats['commons']}", True, CYAN), (74, 188))
        opts = [
            ("[1] BOLT THE LADDER INTO LIVING HUMUS (Responsible Transhumanism)", "Keep technology tethered to soil, Shmittah rest, justice, and mortal limits.", GREEN),
            ("[2] CLAIM THE TOP HAT & SEVER THE EARTH BLOCK (Detached Ascent)", "Lift the Spire above biology and vulnerability—boundless power detached from living humus.", RED),
            ("[3] SEAL THE SPIRE FOREVER IN STILLNESS (Refuse the Ladder)", "Shut down every tool out of fear of hubris—leaving preventable suffering unhealed.", YELLOW),
        ]
        for i, (ttl, sub, col) in enumerate(opts):
            sel = (i == self.apex_cursor)
            rr = pygame.Rect(74, 224 + i * 82, WIDTH - 148, 68)
            pygame.draw.rect(self.screen, (62, 42, 26) if sel else (30, 24, 22), rr, border_radius=6)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else col, rr, 3 if sel else 1, border_radius=6)
            self.screen.blit(self.font_sm.render(ttl, True, BRASS_BRIGHT if sel else col), (rr.left + 12, rr.top + 8))
            for j, ln in enumerate(wrap_text(sub, self.font_xs, rr.width - 24)[:2]):
                self.screen.blit(self.font_xs.render(ln, True, PARCHMENT), (rr.left + 12, rr.top + 30 + j * 16))

    def draw_overworld(self):
        wst, wdef, spec = self.wstate, self.wstate["def"], self.wstate["spec"]
        cam_x, cam_y = self.camera.offset
        surf = wst.get("surf") or self.ensure_world_surface(self.cur_world_id)
        self.screen.blit(surf, (-cam_x, -cam_y))
        draw_animated_water_and_fx(self.screen, wst, cam_x, cam_y, self.tick, self.mist_spr, self.glint_spr)
        if self.door_anim_door is not None:
            d = self.door_anim_door
            draw_clipped_door_animation(self.screen, d["anim_rect"].move(-cam_x, -cam_y), d["style"], self.door_anim_timer / max(0.01, self.door_anim_dur))

        for wr in self.wave_rings:
            pygame.draw.circle(self.screen, GREEN, (int(wr["x"] - cam_x), int(wr["y"] - cam_y)), int(wr["r"]), 3)
            pygame.draw.circle(self.screen, YELLOW, (int(wr["x"] - cam_x), int(wr["y"] - cam_y)), max(2, int(wr["r"] * 0.72)), 2)

        sx, sy = wst["save_pos"]; ssx, ssy = int(sx - cam_x), int(sy - cam_y)
        r = 10 + int(math.sin(self.tick * 0.12) * 2)
        pts = [(ssx, ssy - r), (ssx + 4, ssy - 4), (ssx + r, ssy), (ssx + 4, ssy + 4), (ssx, ssy + r), (ssx - 4, ssy + 4), (ssx - r, ssy), (ssx - 4, ssy - 4)]
        pygame.draw.polygon(self.screen, YELLOW, pts); pygame.draw.polygon(self.screen, WHITE, pts, 1)

        drawables = []
        p_surf, p_lift = pick_sheet_frame(self.anim_player_hi if self.use_hi_res_sprites else self.anim_player_sheet, self.player.facing, self.player_walk_phase, self.player.moving, self.tick, self.player.on_stairs, self.action_timer)
        hop_px = -int(math.sin(self.player_hop * math.pi) * 14) if self.player_hop > 0 else 0
        drawables.append(("player", self.player.y, self.player.x, p_surf, p_lift + hop_px - int(self.player.z), None))
        for br in wst["briars"]:
            if br.alive: drawables.append(("briar", br.y, br.x, self.briar_sprite, 0, br))
        for ch in wst["chests"]:
            drawables.append(("chest", ch.y, ch.x, self.chest_frames[ch.stage_index()], 0, ch))
        for npc in wst["npcs"]:
            nsurf, nlift = pick_sheet_frame(npc.hi_anim if self.use_hi_res_sprites else npc.anim_sheet, npc.body.facing, npc.walk_phase, npc.body.moving, self.tick, npc.body.on_stairs)
            drawables.append(("npc", npc.y, npc.x, nsurf, nlift, npc))
        for en in wst["enemies"]:
            if en.state != "defeated":
                esurf, elift = pick_sheet_frame(en.hi_anim if self.use_hi_res_sprites else en.anim_sheet, en.body.facing, en.walk_phase, en.body.moving, self.tick, en.body.on_stairs)
                if en.body.can_fly: elift -= 7 + int(math.sin(self.tick * 0.14 + en.x) * 3)
                drawables.append(("enemy", en.y, en.x, esurf, elift, en))
        view_world = pygame.Rect(cam_x - 64, cam_y - 64, WIDTH + 128, HEIGHT + 128)
        for ov in wst["overheads"]:
            if ov["rect"].colliderect(view_world): drawables.append(("overhead", ov["sort_y"], ov["rect"].left, ov["surf"], 0, ov["rect"]))
        drawables.sort(key=lambda item: item[1])

        for dg in self.dash_ghosts:
            gs = dg["surf"].copy(); gs.set_alpha(int(120 * (dg["life"] / 0.22)))
            self.screen.blit(gs, (int(dg["x"] - cam_x) - gs.get_width() // 2, int(dg["y"] - cam_y) - gs.get_height() + 6))
        for d in wst["doors"]:
            if d["id"].endswith("_h1"):
                draw_shop_sign(self.screen, self.font_xs, int(d["anim_rect"].right - cam_x) + 4, int(d["anim_rect"].bottom - cam_y), self.tick)
        for kind, ey, ex, sp, lift, obj in drawables:
            if kind == "overhead": self.screen.blit(sp, (obj.left - cam_x, obj.top - cam_y)); continue
            dx, dy = int(ex - cam_x), int(ey - cam_y)
            if not (-72 < dx < WIDTH + 72 and -72 < dy < HEIGHT + 72): continue
            if kind == "briar": self.screen.blit(sp, (dx - sp.get_width() // 2, dy - sp.get_height() + 8))
            elif kind == "chest":
                self.draw_shadow(dx, dy, 12, 5); self.screen.blit(sp, (dx - sp.get_width() // 2, dy - sp.get_height() + 8))
                if obj.locked and not obj.opened:
                    pygame.draw.circle(self.screen, RED if self.find_guard_for_chest(obj) else CYAN, (dx, dy - 18), 4)
            else:
                self.draw_shadow(dx, dy, 12 if kind != "enemy" else 14, 5)
                if kind == "enemy" and obj.hit_flash > 0: sp = make_white_flash(sp)
                self.screen.blit(sp, (dx - sp.get_width() // 2, dy - sp.get_height() + 6 + lift))

        # World-space prompt & quest-marker pass (ALWAYS ABOVE 2.5D ARCHES!)
        def draw_world_tag(cx, cy, txt, col):
            ts = self.font_xs.render(txt, True, col)
            bg = pygame.Rect(cx - ts.get_width() // 2 - 6, cy, ts.get_width() + 12, 18)
            pygame.draw.rect(self.screen, (28, 20, 16), bg, border_radius=4)
            pygame.draw.rect(self.screen, col, bg, 1, border_radius=4)
            self.screen.blit(ts, (bg.left + 6, bg.top + 3))

        for ch in wst["chests"]:
            if not ch.opened and math.hypot(self.player.x - ch.x, self.player.y - ch.y) < 52:
                g = self.find_guard_for_chest(ch)
                draw_world_tag(int(ch.x - cam_x), int(ch.y - cam_y) - 42, f"Guarded by {g.name}!" if g else f"[Z] Pick {ch.pins}-Pin Chest Lock", RED if g else CYAN)

        for npc in wst["npcs"]:
            dx, dy = int(npc.x - cam_x), int(npc.y - cam_y)
            if not (-72 < dx < WIDTH + 72 and -72 < dy < HEIGHT + 72): continue
            bob = int(math.sin(self.tick * 0.1) * 3)
            if npc.is_guardian and not wst["guardian_data"]["unlocked"]:
                pygame.draw.circle(self.screen, WOOD_DARK, (dx, dy - 56 + bob), 10); pygame.draw.circle(self.screen, GOLD, (dx, dy - 56 + bob), 10, 2)
                q = self.font_md.render("?", True, GOLD); self.screen.blit(q, (dx - q.get_width() // 2, dy - 64 + bob))
            else:
                qm = self.get_npc_quest_marker(npc.name, self.cur_world_id)
                if qm:
                    sym, qcol, _, _ = qm
                    pygame.draw.circle(self.screen, WOOD_DARK, (dx, dy - 54 + bob), 9); pygame.draw.circle(self.screen, qcol, (dx, dy - 54 + bob), 9, 2)
                    qt = self.font_sm.render(sym, True, qcol); self.screen.blit(qt, (dx - qt.get_width() // 2, dy - 60 + bob))
            if math.hypot(self.player.x - npc.x, self.player.y - npc.y) < 62:
                draw_world_tag(dx, dy - 56, f"[Z] {npc.name}", GOLD if npc.is_guardian else YELLOW)

        for en in wst["enemies"]:
            if en.state == "defeated": continue
            dx, dy = int(en.x - cam_x), int(en.y - cam_y)
            if not (-72 < dx < WIDTH + 72 and -72 < dy < HEIGHT + 72): continue
            if en.state == "calmed": draw_world_tag(dx, dy - 54, "CALM", GREEN)
            elif en.stun_timer > 0: draw_world_tag(dx, dy - 54, "STUN", CYAN)
            elif en.alert:
                pygame.draw.circle(self.screen, CREAM, (dx, dy - 60), 10); pygame.draw.circle(self.screen, RED, (dx, dy - 60), 10, 2)
                t = self.font_md.render("!", True, RED); self.screen.blit(t, (dx - t.get_width() // 2, dy - 68))
            elif en.is_lair_boss: draw_world_tag(dx, dy - 60, en.name, ORANGE)

        for p in self.particles: p.draw(self.screen, cam_x, cam_y)
        for ft in self.float_texts:
            ts = self.font_sm.render(ft.text, True, ft.color)
            self.screen.blit(ts, (int(ft.x - cam_x - ts.get_width() // 2), int(ft.y - cam_y)))

        labels = [(*s2w(*spec["town_label"]), wdef["town_name"], PARCHMENT), (*s2w(*spec["temple_label"]), wdef["temple_name"], GOLD),
                  (spec["lair"]["pos"][0] * WORLD_SCALE, (spec["lair"]["pos"][1] - 45) * WORLD_SCALE, spec["lair"]["name"], RED)]
        for p in wst["portals"]:
            pr = p["rect"]
            labels.append((pr.centerx + (68 if p["edge"] == "W" else (-68 if p["edge"] == "E" else 0)),
                           pr.centery + (32 if p["edge"] == "N" else (-32 if p["edge"] == "S" else 0)), p["label"], CYAN))
        for lx, ly, txt, col in labels:
            lsx, lsy = int(lx - cam_x), int(ly - cam_y)
            if -160 < lsx < WIDTH + 160 and -40 < lsy < HEIGHT + 40: draw_world_tag(lsx, lsy, txt, col)

        for d in wst["doors"]:
            if math.hypot(self.player.x - d["x"], self.player.y - d["y"]) < 48:
                draw_world_tag(int(d["x"] - cam_x), int(d["y"] - cam_y) - 46, f"[Z / Up] Enter {d['label']}", YELLOW)
        if math.hypot(self.player.x - sx, self.player.y - sy) < 48:
            draw_world_tag(ssx, ssy - 32, "[Z] Save & Heal", YELLOW)

        if self.debug_physics:
            bodies = [self.player] + [n.body for n in wst["npcs"]] + [e.body for e in wst["enemies"] if e.state != "defeated"]
            draw_physics_debug(self.screen, wst["cmap"], bodies, (cam_x, cam_y), wst["doors"], wst["portals"], wst["overheads"])

        self.weather.draw_weather(self.screen)
        if self.show_hud: self.draw_hud_and_compass()
        self.weather.draw_banner(self.screen, self.font_md, self.font_xs)
        self.draw_popup_and_fade()

    def draw_interior(self):
        ist = self.istate
        bg = self.get_interior_img(ist["region"], ist["kind"])
        if bg: self.screen.blit(bg, (0, 0))
        else: self.screen.fill((20, 18, 24))
        draw_interior_fx(self.screen, ist["fx"], self.tick)
        if ist.get("braziers"):
            draw_temple_braziers(self.screen, ist["braziers"], self.tick)
            for b in ist["braziers"]:
                if not b["lit"] and math.hypot(self.ix - b["x"], self.iy - b["y"]) < 52:
                    p = self.font_xs.render("[Z / Space] Light Brazier", True, GOLD)
                    pygame.draw.rect(self.screen, WOOD_DARK, (int(b["x"]) - p.get_width() // 2 - 5, int(b["y"]) - 36, p.get_width() + 10, 18), border_radius=4)
                    self.screen.blit(p, (int(b["x"]) - p.get_width() // 2, int(b["y"]) - 33))

        draw_rpg_panel(self.screen, (WIDTH // 2 - 190, 6, 380, 26), alpha=215, accent=BRASS, rivets=False)
        lbl = self.font_xs.render(f"{ist['door']['label']}  ·  Walk to Exit Mat or [X]", True, BRASS_BRIGHT)
        self.screen.blit(lbl, (WIDTH // 2 - lbl.get_width() // 2, 13))

        drawables = []
        p_surf, p_lift = pick_sheet_frame(self.anim_player_hi if self.use_hi_res_sprites else self.anim_player_sheet, self.player.facing, self.player_walk_phase, self.player.moving, self.tick, False)
        drawables.append(("player", self.iy, self.ix, p_surf, p_lift + (-int(math.sin(self.player_hop * math.pi) * 14) if self.player_hop > 0 else 0), None))
        for ch in ist["chests"]: drawables.append(("chest", ch.y, ch.x, self.chest_frames[ch.stage_index()], 0, ch))
        for npc in ist["npcs"]:
            nsurf, nlift = pick_sheet_frame(npc.hi_anim if self.use_hi_res_sprites else npc.anim_sheet, npc.body.facing, npc.walk_phase, npc.body.moving, self.tick, False)
            drawables.append(("npc", npc.y, npc.x, nsurf, nlift, npc))
        drawables.sort(key=lambda item: item[1])

        for kind, ey, ex, sp, lift, obj in drawables:
            dx, dy = int(ex), int(ey)
            if kind == "chest":
                if not obj.painted_in_bg:
                    self.draw_shadow(dx, dy, 12, 5); self.screen.blit(sp, (dx - sp.get_width() // 2, dy - sp.get_height() + 8))
                if not obj.opened and math.hypot(self.ix - ex, self.iy - ey) < 56:
                    p = self.font_xs.render(f"[Z] Pick {obj.pins}-Pin Chest Lock", True, CYAN)
                    pygame.draw.rect(self.screen, WOOD_DARK, (dx - p.get_width() // 2 - 5, dy - 42, p.get_width() + 10, 18), border_radius=4)
                    self.screen.blit(p, (dx - p.get_width() // 2, dy - 39))
            else:
                self.draw_shadow(dx, dy, 12, 5); self.screen.blit(sp, (dx - sp.get_width() // 2, dy - sp.get_height() + 6 + lift))
                if kind == "npc" and math.hypot(self.ix - ex, self.iy - ey) < 58:
                    p = self.font_xs.render(f"[Z] {obj.name}", True, YELLOW)
                    pygame.draw.rect(self.screen, WOOD_DARK, (dx - p.get_width() // 2 - 5, dy - 56, p.get_width() + 10, 18), border_radius=4)
                    self.screen.blit(p, (dx - p.get_width() // 2, dy - 53))

        for p in self.particles: p.draw(self.screen, 0, 0)
        if ist["altar_pos"] and math.hypot(self.ix - ist["altar_pos"][0], self.iy - ist["altar_pos"][1]) < 68:
            ax, ay = ist["altar_pos"]; rinfo = WORLD_GEOMETRY[ist["region"]]["relic_info"]
            albl = "[Z] Challenge AI Francis Bacon" if ist["region"] == "spire" else (f"[Z] Claim {rinfo['name']}" if rinfo["id"] not in self.mantle_relics else "[Z] Pray, Heal & Save")
            p = self.font_xs.render(albl, True, GOLD)
            pygame.draw.rect(self.screen, WOOD_DARK, (ax - p.get_width() // 2 - 6, ay - 48, p.get_width() + 12, 18), border_radius=4)
            self.screen.blit(p, (ax - p.get_width() // 2, ay - 45))

        if self.show_hud:
            bar = pygame.Surface((WIDTH, 22), pygame.SRCALPHA); bar.fill((24, 16, 12, 200)); self.screen.blit(bar, (0, HEIGHT - 22))
            self.screen.blit(self.font_xs.render(f"HP {self.hp}/{self.max_hp} · Figs {self.heals} · Relics {len(self.mantle_relics)}/7  |  [Z] Act [J] Objectives [I] Bag [X] Exit", True, PARCHMENT), (10, HEIGHT - 17))
        self.draw_popup_and_fade()

    def draw_hud_and_compass(self):
        """Decluttered Demo RPG HUD — zero bottom hotkey wall, clean stats + stamina pips + Goal Compass!"""
        wdef = self.wstate["def"]
        draw_rpg_panel(self.screen, (8, 8, 286, 46), alpha=208, accent=BRASS, fill=(28, 20, 16), rivets=False)
        self.screen.blit(self.font_sm.render(f"{wdef['name']}  ·  Artifacts {len(self.mantle_relics)}/7", True, BRASS_BRIGHT), (18, 13))
        draw_pixel_heart(self.screen, 24, 39, size=5)
        draw_pixel_bar(self.screen, 34, 34, 62, 10, self.hp / max(1, self.max_hp), CRIMSON)
        self.screen.blit(self.font_xs.render(f"{self.hp}/{self.max_hp}", True, CREAM), (100, 33))
        draw_pixel_fig(self.screen, 144, 38); self.screen.blit(self.font_xs.render(f"x{self.heals}", True, PARCHMENT), (152, 33))
        draw_pixel_essence(self.screen, 186, 38); self.screen.blit(self.font_xs.render(f"{self.essence}", True, CYAN), (196, 33))
        draw_dash_pips(self.screen, 236, 35, self.player.dash_cd, 0.30 if self.has_relic("relic_china") else 0.52)

        tx, ty, label, col = self.get_compass_target()
        ang = math.atan2(ty - self.player.y, tx - self.player.x)
        short_lbl = label if len(label) <= 22 else label[:20] + ".."
        lbl_s = self.font_xs.render(short_lbl, True, col)
        cw = lbl_s.get_width() + 50
        draw_rpg_panel(self.screen, (WIDTH - cw - 8, 8, cw, 38), alpha=204, accent=col, fill=(28, 20, 16), rivets=False)
        self.screen.blit(lbl_s, (WIDTH - cw + 2, 21))
        draw_compass_rose(self.screen, WIDTH - 27, 27, 13, ang, col)
        by = 50
        if self.music.muted:
            draw_rpg_panel(self.screen, (WIDTH - 86, by, 78, 20), alpha=205, accent=RED, fill=(36, 18, 18), rivets=False)
            self.screen.blit(self.font_xs.render("MUTE [B]", True, RED), (WIDTH - 78, by + 4)); by += 24
        if self.demo_unlock:
            draw_rpg_panel(self.screen, (WIDTH - 96, by, 88, 20), alpha=205, accent=CYAN, fill=(18, 32, 38), rivets=False)
            self.screen.blit(self.font_xs.render("DEMO [F9]", True, CYAN), (WIDTH - 88, by + 4))
        pill = self.font_xs.render("[J] Goals · [TAB] Map · [Esc] Menu", True, MUTED_WARM)
        self.screen.blit(pill, (WIDTH - pill.get_width() - 10, HEIGHT - 18))

    def draw_region_map(self):
        self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 222)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_md, f"REGION MAP: {self.wstate['def']['name'].upper()}  ([TAB] Close · [M] World)", WIDTH // 2, 10)
        mx, my, mw, mh = 70, 52, 660, 440
        draw_rpg_panel(self.screen, (mx - 8, my - 8, mw + 16, mh + 16), alpha=245, accent=BRASS)
        self.screen.blit(self.wstate["region_map"], (mx, my))
        def to_map(wx, wy): return mx + int(wx / WORLD_W * mw), my + int(wy / WORLD_H * mh)
        tx, ty, obj_lbl, obj_col = self.get_compass_target()
        px_m, py_m = to_map(self.player.x, self.player.y)
        pygame.draw.line(self.screen, obj_col, (px_m, py_m), to_map(tx, ty), 2)
        for d in self.wstate["doors"]:
            dx, dy = to_map(d["x"], d["y"])
            if d["kind"] == "temple": pygame.draw.circle(self.screen, GOLD, (dx, dy), 9); pygame.draw.circle(self.screen, WOOD_DARK, (dx, dy), 9, 2)
            else: pygame.draw.rect(self.screen, CYAN, (dx - 4, dy - 4, 8, 8))
        lb = self.wstate["lair_boss"]
        if lb.state == "active":
            lx, ly = to_map(lb.x, lb.y); r = 9 + int(math.sin(self.tick * 0.14) * 2)
            pygame.draw.polygon(self.screen, RED, [(lx, ly - r), (lx + r, ly), (lx, ly + r), (lx - r, ly)])
        pygame.draw.circle(self.screen, WHITE, (px_m, py_m), 8); pygame.draw.circle(self.screen, RED, (px_m, py_m), 5)
        ls = self.font_xs.render(fit_text(f"You [Red] · Houses [Cyan] · Temple [Gold] · Boss [Diamond] | Next: {obj_lbl}", self.font_xs, WIDTH - 28), True, PARCHMENT)
        self.screen.blit(ls, (WIDTH // 2 - ls.get_width() // 2, HEIGHT - 32))

    def draw_inventory(self):
        if self.prev_mode == "INTERIOR" and self.cur_interior_id: self.draw_interior()
        else: self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 224)); self.screen.blit(ov, (0, 0))
        draw_rpg_panel(self.screen, (40, 28, WIDTH - 80, HEIGHT - 56), alpha=246, accent=BRASS)
        draw_ribbon_header(self.screen, self.font_lg, "TRAVELER'S SATCHEL — KEYS & RELICS", WIDTH // 2, 34)
        sup = f"HP {self.hp}/{self.max_hp}  ·  Humus Figs: {self.heals}  ·  Essence: {self.essence}  ·  Lair Relics: {self.relics_found}"
        self.screen.blit(self.font_sm.render(sup, True, CYAN), (WIDTH // 2 - self.font_sm.size(sup)[0] // 2, 82))

        self.screen.blit(self.font_md.render(f"TEMPLE KEYS ({len(self.inventory_keys)}):", True, YELLOW), (62, 114))
        y = 140
        if not self.inventory_keys:
            for ln in wrap_text("Defeat or convince Lair Bosses ([TAB] red diamond) to earn Temple Keys.", self.font_xs, 315):
                self.screen.blit(self.font_xs.render(ln, True, MUTED_WARM), (62, y)); y += 18
        else:
            for info in self.inventory_keys.values():
                card = pygame.Rect(62, y, 320, 44)
                pygame.draw.rect(self.screen, (42, 30, 22), card, border_radius=5)
                pygame.draw.rect(self.screen, info["key_col"], card, 1, border_radius=5)
                draw_key_icon(self.screen, card.left + 16, card.centery, info["key_col"], scale=0.8)
                self.screen.blit(self.font_xs.render(fit_text(info["key_name"], self.font_xs, card.width - 52), True, CREAM), (card.left + 44, card.top + 6))
                self.screen.blit(self.font_xs.render(fit_text(f"Unlocks {info['temple_name']}", self.font_xs, card.width - 52), True, GREEN), (card.left + 44, card.top + 23))
                y += 50

        self.screen.blit(self.font_md.render(f"MANTLE RELICS ({len(self.mantle_relics)}/7):", True, GREEN), (410, 114))
        ry = 140
        if not self.mantle_relics:
            for ln in wrap_text("Unlock Sacred Temples and pray at their Altars to claim passive Mantle Relics!", self.font_xs, 320):
                self.screen.blit(self.font_xs.render(ln, True, MUTED_WARM), (410, ry)); ry += 18
        else:
            for rinfo in self.mantle_relics.values():
                card = pygame.Rect(410, ry, 330, 44)
                pygame.draw.rect(self.screen, (30, 40, 32), card, border_radius=5)
                pygame.draw.rect(self.screen, SAGE, card, 1, border_radius=5)
                self.screen.blit(self.font_xs.render(fit_text(f"★ {rinfo['name']}", self.font_xs, card.width - 16), True, GOLD), (card.left + 8, card.top + 6))
                self.screen.blit(self.font_xs.render(fit_text(rinfo["perk"], self.font_xs, card.width - 16), True, CYAN), (card.left + 8, card.top + 23))
                ry += 50
        self.screen.blit(self.font_xs.render("[I / Esc] Close Satchel  ·  [J] Open Objectives Hub", True, MUTED_WARM), (WIDTH // 2 - 140, HEIGHT - 50))

    def draw_lockpick(self):
        if self.prev_mode == "INTERIOR" and self.cur_interior_id: self.draw_interior()
        else: self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 224)); self.screen.blit(ov, (0, 0))
        cx, cy, rad = WIDTH // 2, HEIGHT // 2 + 12, 126
        box = pygame.Rect(cx - 175, cy - 115, 350, 230)
        pygame.draw.rect(self.screen, (116, 86, 42), box, border_radius=8); pygame.draw.rect(self.screen, WOOD_DARK, box, 6, border_radius=8)
        pygame.draw.rect(self.screen, (176, 138, 48), (box.left + 8, box.top + 14, box.width - 16, 38))
        pygame.draw.rect(self.screen, (32, 28, 26), (cx - 28, cy - 36, 56, 72), border_radius=4)
        pygame.draw.circle(self.screen, (14, 12, 12), (cx, cy - 6), 8)
        pygame.draw.polygon(self.screen, (14, 12, 12), [(cx - 5, cy - 2), (cx + 5, cy - 2), (cx + 8, cy + 20), (cx - 8, cy + 20)])
        pygame.draw.circle(self.screen, self.lp_flash_col if self.lp_flash > 0 else CREAM, (cx, cy), rad, 5)
        ring_r = 21 if self.has_relic("relic_australia") else 18
        for ang, done in zip(self.lp_pins, self.lp_done):
            tx, ty = int(cx + math.cos(ang) * rad), int(cy + math.sin(ang) * rad)
            pygame.draw.circle(self.screen, GREEN if done else (24, 18, 16), (tx, ty), ring_r)
            pygame.draw.circle(self.screen, CREAM, (tx, ty), ring_r, 3 if done else 5)
        dx, dy = int(cx + math.cos(self.lp_angle) * rad), int(cy + math.sin(self.lp_angle) * rad)
        pygame.draw.circle(self.screen, CREAM, (dx, dy), 11); pygame.draw.circle(self.screen, YELLOW, (dx, dy), 5)
        for p in self.particles: p.draw(self.screen, 0, 0)
        draw_ribbon_header(self.screen, self.font_lg, self.lp_title, WIDTH // 2, 24)
        sub = self.font_sm.render(fit_text(f"Pins: {sum(1 for d in self.lp_done if d)}/{len(self.lp_pins)} · [SPACE/Z/CLICK] inside ring · [R] Reset · [Esc] Back", self.font_sm, WIDTH - 28), True, CYAN)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT - 42))

    def draw_riddle(self):
        self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 224)); self.screen.blit(ov, (0, 0))
        rd = self.riddle_data
        draw_rpg_panel(self.screen, (48, 48, WIDTH - 96, HEIGHT - 96), alpha=246, accent=BRASS)
        self.screen.blit(self.font_lg.render(rd["speaker"], True, GOLD), (74, 72))
        y = 112
        for ln in wrap_text(rd["question"], self.font_md, WIDTH - 148):
            self.screen.blit(self.font_md.render(ln, True, CREAM), (74, y)); y += 24
        for ri, rln in enumerate(safe_wrap_lines(self.riddle_msg, self.font_sm, WIDTH - 148)[:2]):
            self.screen.blit(self.font_sm.render(rln, True, CYAN), (74, 194 + ri * 18))
        for i, ch in enumerate(rd["choices"]):
            sel = (i == self.riddle_cursor); rect = pygame.Rect(74, 240 + i * 74, WIDTH - 148, 60)
            pygame.draw.rect(self.screen, (64, 44, 26) if sel else (32, 24, 20), rect, border_radius=6)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_LIGHT, rect, 3 if sel else 1, border_radius=6)
            for j, ln in enumerate(wrap_text(f"[{i+1}] {ch}", self.font_sm, rect.width - 24)[:2]):
                self.screen.blit(self.font_sm.render(ln, True, BRASS_BRIGHT if sel else CREAM), (rect.left + 12, rect.top + 10 + j * 20))

    def draw_upgrade_menu(self):
        if self.prev_mode == "INTERIOR" and self.cur_interior_id: self.draw_interior()
        else: self.draw_overworld()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 218)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_lg, f"HUMUS ESSENCE UPGRADES  (Essence: {self.essence})", WIDTH // 2, 24)
        card_w, card_h, gap = 136, 350, 16; start_x = (WIDTH - (card_w * 5 + gap * 4)) // 2
        for idx, u in enumerate(self.upgrades):
            sel = (idx == self.upgrade_cursor); rect = pygame.Rect(start_x + idx * (card_w + gap), 106, card_w, card_h)
            draw_rpg_panel(self.screen, rect, alpha=242, accent=BRASS_BRIGHT if sel else u["col"], fill=(56, 38, 26) if sel else SLATE_PANEL, rivets=False)
            nm = self.font_md.render(u["name"], True, BRASS_BRIGHT if sel else CREAM)
            self.screen.blit(nm, (rect.centerx - nm.get_width() // 2, rect.top + 18))
            top_y, bot_y = rect.top + 66, rect.bottom - 92
            pygame.draw.line(self.screen, WOOD_MID, (rect.centerx, top_y), (rect.centerx, bot_y), 6)
            fill_y = int(bot_y - min(1.0, u["val"] / max(1, u["max"])) * (bot_y - top_y))
            pygame.draw.line(self.screen, u["col"], (rect.centerx, bot_y), (rect.centerx, fill_y), 6)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else CREAM, (rect.centerx - 16, fill_y - 5, 32, 10), border_radius=3)
            vl = self.font_md.render(f"{u['val']} / {u['max']}", True, CREAM)
            self.screen.blit(vl, (rect.centerx - vl.get_width() // 2, rect.bottom - 68))
            cost_txt = "MAXED" if u["val"] >= u["max"] else f"Cost: {u['cost']}"
            cs = self.font_sm.render(cost_txt, True, GREEN if u["val"] >= u["max"] else (YELLOW if self.essence >= u["cost"] else RED))
            self.screen.blit(cs, (rect.centerx - cs.get_width() // 2, rect.bottom - 36))
        self.draw_popup_and_fade()

    def draw_popup_and_fade(self):
        if self.popup_timer > 0 and self.popup_banner:
            ps = self.font_sm.render(fit_text(self.popup_banner, self.font_sm, WIDTH - 64), True, BRASS_BRIGHT)
            bw = ps.get_width() + 28
            draw_rpg_panel(self.screen, (WIDTH // 2 - bw // 2, 54, bw, 28), alpha=225, accent=BRASS, fill=(36, 24, 18), rivets=False)
            self.screen.blit(ps, (WIDTH // 2 - ps.get_width() // 2, 61))
        if self.fade_alpha > 0:
            f = pygame.Surface((WIDTH, HEIGHT)); f.fill(BLACK); f.set_alpha(self.fade_alpha); self.screen.blit(f, (0, 0))

    def draw_dialogue(self):
        if self.prev_mode == "INTERIOR" and self.cur_interior_id: self.draw_interior()
        else: self.draw_overworld()
        box = pygame.Rect(24, HEIGHT - 154, WIDTH - 48, 122)
        draw_rpg_panel(self.screen, box, alpha=244, accent=BRASS, fill=(24, 18, 16))
        tx = box.left + 20
        pkey, _ = classify_speaker(self.dlg_speaker)
        port = self.portraits.get(pkey, self.portrait_elder)
        if port:
            pygame.draw.rect(self.screen, BRASS, (box.left + 16, box.top + 22, 78, 78), 2)
            self.screen.blit(port, (box.left + 18, box.top + 24))
            tx = box.left + 108
        spk_txt = self.dlg_speaker
        while len(spk_txt) > 8 and self.font_md.size(spk_txt)[0] > (box.right - tx - 18): spk_txt = spk_txt[:-1]
        self.screen.blit(self.font_md.render(spk_txt, True, BRASS_BRIGHT), (tx, box.top + 14))
        shown = self.dlg_lines[self.dlg_idx][:self.dlg_chars]
        for i, ln in enumerate(wrap_text(shown, self.font_md, box.right - tx - 20)[:3]):
            self.screen.blit(self.font_md.render(ln, True, CREAM), (tx, box.top + 40 + i * 22))
        self.screen.blit(self.font_xs.render("[Z] Next" if self.dlg_idx + 1 < len(self.dlg_lines) else "[Z] Close", True, CYAN), (box.right - 84, box.bottom - 22))

    def draw_world_map(self):
        self.screen.fill((20, 16, 14))
        draw_ribbon_header(self.screen, self.font_md, "CONTINENT MAP — Select Region to Fast Travel ([Z/Click] · [TAB] Region)", WIDTH // 2, 10)
        map_rect = pygame.Rect(30, 56, WIDTH - 60, HEIGHT - 120)
        draw_rpg_panel(self.screen, map_rect.inflate(10, 10), alpha=245, accent=BRASS)
        if self.world_map_img: self.screen.blit(self.world_map_img, map_rect.topleft)
        pos_map = {w["id"]: (map_rect.left + int(w["map_pos"][0] * map_rect.width), map_rect.top + int(w["map_pos"][1] * map_rect.height)) for w in WORLDS}
        for w in WORLDS:
            for nid in w["neighbors"].values(): pygame.draw.line(self.screen, PARCHMENT, pos_map[w["id"]], pos_map[nid], 3)
        for idx, w in enumerate(WORLDS):
            px, py = pos_map[w["id"]]
            unlocked, _ = is_region_unlocked(w["id"], self.mantle_relics, self.demo_unlock)
            has_art = (WORLD_GEOMETRY[w["id"]]["relic_info"]["id"] in self.mantle_relics)
            q_cnt = sum(1 for q in SIDE_QUESTS if q["region"] == w["id"] and self.quest_state[q["id"]]["status"] == "completed")
            col = (90, 82, 78) if not unlocked else (GREEN if has_art else (CYAN if w["id"] in self.visited else ORANGE))
            pygame.draw.circle(self.screen, WOOD_DARK, (px, py), 14); pygame.draw.circle(self.screen, col, (px, py), 11)
            if has_art: self.screen.blit(self.font_xs.render("★", True, YELLOW), (px - 4, py - 6))
            elif not unlocked: self.screen.blit(self.font_xs.render("X", True, RED), (px - 4, py - 6))
            if w["id"] == self.cur_world_id: pygame.draw.circle(self.screen, RED, (px, py), 17, 3)
            if idx == self.map_cursor: pygame.draw.circle(self.screen, BRASS_BRIGHT, (px, py), 21, 3)
            tag = self.font_xs.render(f"{w['name']} (Q {q_cnt}/3)" if unlocked else f"{w['name']} [LOCKED]", True, CREAM if unlocked else MUTED_WARM)
            pygame.draw.rect(self.screen, WOOD_DARK, (px - tag.get_width() // 2 - 4, py + 15, tag.get_width() + 8, 16), border_radius=3)
            self.screen.blit(tag, (px - tag.get_width() // 2, py + 17))
        sel = WORLDS[self.map_cursor]
        foot = self.font_sm.render(fit_text(f"{sel['name']} ({sel['tradition']}) · [Z/Click] Travel · [M/Esc] Back", self.font_sm, WIDTH - 28), True, BRASS_BRIGHT)
        self.screen.blit(foot, (WIDTH // 2 - foot.get_width() // 2, HEIGHT - 38))

    def draw_battle(self):
        self.screen.fill((14, 11, 10))
        en = self.battle_enemy
        draw_rpg_panel(self.screen, (24, 12, WIDTH - 48, 56), alpha=244, accent=BRASS_BRIGHT if en.is_lair_boss else BRASS)
        btitle = en.name + (" [P2]" if self.battle_phase2 else "")
        bfnt = self.font_lg if self.font_lg.size(btitle)[0] <= 316 else self.font_md
        self.screen.blit(bfnt.render(fit_text(btitle, bfnt, 316), True, RED if self.battle_phase2 else (BRASS_BRIGHT if en.is_lair_boss else CREAM)), (42, 28))
        self.screen.blit(self.font_xs.render(f"HP {en.hp}/{en.max_hp}", True, GREEN), (368, 20))
        draw_pixel_bar(self.screen, 368, 38, 160, 14, en.hp / max(1, en.max_hp), GREEN)
        conv_lbl = fit_text(f"CONVINCE {self.battle_calm}/2 (2 = {'Key!' if en.is_lair_boss else 'Calm!'})", self.font_xs, 220)
        self.screen.blit(self.font_xs.render(conv_lbl, True, YELLOW), (542, 20))
        draw_pixel_bar(self.screen, 542, 38, 218, 14, min(2, self.battle_calm) / 2.0, YELLOW)

        shx = random.randint(-5, 5) if self.battle_shake > 0 else 0
        shy = random.randint(-4, 4) if self.battle_shake > 0 else 0
        if en.battle_img:
            img = en.battle_img_flash if (self.battle_boss_flash > 0 and en.battle_img_flash) else en.battle_img
            self.screen.blit(img, (WIDTH // 2 - img.get_width() // 2 + shx, 76 + int(math.sin(self.tick * 0.08) * 6) + shy))
        if self.battle_bubble_timer > 0 and self.battle_bubble_text:
            draw_speech_bubble(self.screen, self.font_xs, WIDTH // 2 + 88, 92, self.battle_bubble_text, RED if self.battle_phase2 else BRASS_BRIGHT)
        for bf in self.battle_floats:
            ts = self.font_md.render(bf.text, True, bf.color)
            self.screen.blit(ts, (int(bf.x - ts.get_width() // 2), int(bf.y)))
        for p in self.particles: p.draw(self.screen, 0, 0)

        if self.battle_phase == "DODGE":
            a = self.battle_arena
            pygame.draw.rect(self.screen, BLACK, a); pygame.draw.rect(self.screen, BRASS_BRIGHT, a, 4)
            if self.invuln % 6 < 3: draw_pixel_heart(self.screen, int(self.soul_pos[0]), int(self.soul_pos[1]), size=7)
            for b in self.bullets: pygame.draw.circle(self.screen, b.get("col", YELLOW), (int(b["x"]), int(b["y"])), 6)
            t = self.font_md.render(f"DODGE! Move Red Heart with Arrows/WASD  ({self.dodge_timer:.1f}s)", True, CYAN)
            self.screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 234))
        elif self.battle_phase == "ITEM_SUB":
            box = pygame.Rect(42, 252, WIDTH - 84, 150); draw_rpg_panel(self.screen, box, alpha=244, accent=CYAN)
            self.screen.blit(self.font_md.render("Choose an Item from Your Satchel ([1-4] or [Z]):", True, GOLD), (box.left + 18, box.top + 14))
            inv_opts = [
                (f"[1] Humus Fig (x{self.heals})", "+12 HP"),
                (f"[2] Wu-Wei Tea (x{self.bag_items.get('tea',0)})", "+2 Shield for 2 turns"),
                (f"[3] Lotus Incense (x{self.bag_items.get('incense',0)})", "+1 Convince progress"),
                (f"[4] Ochre Elixir (x{self.bag_items.get('elixir',0)})", "Restore 100% Full HP"),
            ]
            for i, (nm, ds) in enumerate(inv_opts):
                sel = (i == self.item_sub_cursor); yy = box.top + 44 + i * 24
                self.screen.blit(self.font_sm.render(("♥ " if sel else "  ") + nm + "  —  " + ds, True, BRASS_BRIGHT if sel else CREAM), (box.left + 20, yy))
        elif self.battle_phase == "STRIKE_BAR":
            box = pygame.Rect(42, 252, WIDTH - 84, 150); draw_rpg_panel(self.screen, box, alpha=244, accent=ORANGE)
            hdr = self.font_md.render("TIMED STRIKE! Press [Z] or [SPACE] near the golden center!", True, YELLOW)
            self.screen.blit(hdr, (WIDTH // 2 - hdr.get_width() // 2, box.top + 20))
            bar = pygame.Rect(box.left + 44, box.centery + 4, box.width - 88, 34)
            pygame.draw.rect(self.screen, (45, 22, 22), bar); pygame.draw.rect(self.screen, ORANGE, (bar.centerx - 95, bar.top, 190, bar.height))
            pygame.draw.rect(self.screen, GOLD, (bar.centerx - 32, bar.top, 64, bar.height)); pygame.draw.rect(self.screen, CREAM, bar, 2)
            cur_x = int(bar.centerx + self.strike_bar_x * (bar.width // 2 - 4))
            pygame.draw.rect(self.screen, CREAM, (cur_x - 4, bar.top - 8, 8, bar.height + 16))
        elif self.battle_phase == "TALK_SUB":
            box = pygame.Rect(42, 252, WIDTH - 84, 150); draw_rpg_panel(self.screen, box, alpha=244, accent=SAGE)
            self.screen.blit(self.font_md.render("Choose Your Commonplace Book Dialogue Posture ([1/2] or [Z]):", True, GOLD), (box.left + 18, box.top + 16))
            for i, (pt, ps) in enumerate([("[1] COMPOST / REASON (+Mantle, +Commons)", "Challenge extractive myths & factory logic directly."),
                                          ("[2] REST / RECIPROCATE (+Humus)", "Invoke Shmittah limits, shared vulnerability & kinship.")]):
                sel = (i == self.talk_sub_cursor); yy = box.top + 54 + i * 44
                self.screen.blit(self.font_md.render(("♥ " if sel else "  ") + pt, True, BRASS_BRIGHT if sel else CREAM), (box.left + 20, yy))
                self.screen.blit(self.font_xs.render("    " + ps, True, CYAN if sel else MUTED_WARM), (box.left + 20, yy + 20))
        else:
            box = pygame.Rect(42, 252, WIDTH - 84, 150); draw_rpg_panel(self.screen, box, alpha=244, accent=BRASS)
            for i, ln in enumerate(wrap_text(self.battle_msg, self.font_md, box.width - 36)[:4]):
                self.screen.blit(self.font_md.render(ln, True, CREAM), (box.left + 18, box.top + 22 + i * 26))
            if self.battle_phase == "RESULT":
                self.screen.blit(self.font_md.render("Press [Z] or [ENTER] to Dodge Enemy Attack ->", True, YELLOW), (box.left + 18, box.bottom - 34))

        sh_tot = self.get_upg("shield") + (1 if self.has_relic("relic_arabia") else 0)
        self.screen.blit(self.font_sm.render(f"CLAYMAN HP {self.hp}/{self.max_hp}   ·   Figs: {self.heals}   ·   Shield: {sh_tot}", True, PARCHMENT), (44, HEIGHT - 108))
        for i, (title, sub, col) in enumerate([("[1] TALK", "Compost/Rest", GREEN), ("[2] STRIKE", f"Timed ({self.get_upg('strike')})", ORANGE),
                                               ("[3] ITEM", f"Satchel ({self.heals}F)", CYAN), ("[4] RUN", "Leave Fight", MUTED_WARM)]):
            rect = pygame.Rect(42 + i * 192, HEIGHT - 82, 174, 54)
            sel = (self.battle_phase == "CHOICE" and i == self.battle_cursor)
            draw_rpg_panel(self.screen, rect, alpha=244, accent=BRASS_BRIGHT if sel else col, fill=(58, 38, 24) if sel else (26, 20, 18), rivets=False)
            self.screen.blit(self.font_md.render(title, True, BRASS_BRIGHT if sel else col), (rect.left + 16, rect.top + 8))
            self.screen.blit(self.font_xs.render(sub, True, PARCHMENT), (rect.left + 16, rect.top + 31))

    def draw_codex(self):
        self.screen.fill((18, 14, 12))
        entries = self.cpb.get("entries", [])
        draw_ribbon_header(self.screen, self.font_md, "COMMONPLACE BOOK CODEX  ([Left/Right] Page · [C/Esc] Back)", WIDTH // 2, 16)
        if entries:
            e = entries[self.codex_idx % len(entries)]
            box = pygame.Rect(32, 66, WIDTH - 64, HEIGHT - 104)
            draw_rpg_panel(self.screen, box, alpha=246, accent=CYAN)
            chdr = fit_text(f"Page {e.get('page', '?')} [{e.get('index_symbol', '')}]: {e.get('voice', 'CPB Entry')}", self.font_md, box.width - 44)
            self.screen.blit(self.font_md.render(chdr, True, BRASS_BRIGHT), (54, 90))
            y = 132
            for ln in wrap_text(e.get("summary", e.get("text", "")), self.font_md, box.width - 44)[:14]:
                self.screen.blit(self.font_md.render(ln, True, CREAM), (54, y)); y += 24

    def draw_ending(self):
        self.screen.fill((16, 12, 10))
        outcome, desc, col = self.compute_ending_verdict()
        q_done = sum(1 for v in self.quest_state.values() if v["status"] == "completed")
        draw_ribbon_header(self.screen, self.font_lg, "TRANSHUMANIST OUTCOME", WIDTH // 2, 18)
        ofnt = self.font_lg if self.font_lg.size(outcome)[0] <= WIDTH - 48 else self.font_md
        osurf = ofnt.render(fit_text(outcome, ofnt, WIDTH - 48), True, col)
        self.screen.blit(osurf, (WIDTH // 2 - osurf.get_width() // 2, 66))
        y_d = 98
        for ln in wrap_text(desc, self.font_sm, WIDTH - 100)[:2]:
            self.screen.blit(self.font_sm.render(ln, True, CREAM), (WIDTH // 2 - self.font_sm.size(ln)[0] // 2, y_d)); y_d += 18
        st = fit_text(f"Regions: {len(self.visited)}/8  ·  Artifacts: {len(self.mantle_relics)}/7  ·  Side Quests: {q_done}/{len(SIDE_QUESTS)}", self.font_sm, WIDTH - 64)
        self.screen.blit(self.font_sm.render(st, True, CYAN), (WIDTH // 2 - self.font_sm.size(st)[0] // 2, 138))
        box = pygame.Rect(38, 168, WIDTH - 76, 316)
        draw_rpg_panel(self.screen, box, alpha=246, accent=BRASS)
        ch_hdr = fit_text("COMPOSTED RESPONSIBILITY CHARTER (saved: my_responsibility_charter.txt)", self.font_sm, box.width - 32)
        self.screen.blit(self.font_sm.render(ch_hdr, True, GOLD), (box.left + 16, 184))
        y = 212
        for item in (self.charter[-9:] or ["Visit Boss Lairs, complete regional missions, claim Artifacts, and face AI Francis Bacon!"]):
            for ln in wrap_text(item, self.font_xs, box.width - 36)[:2]:
                if y + 17 > box.bottom - 12: break
                self.screen.blit(self.font_xs.render(ln, True, PARCHMENT), (box.left + 16, y)); y += 17
        self.screen.blit(self.font_md.render("[Esc] Return to World   ·   [R] New Journey", True, CYAN), (WIDTH // 2 - 175, HEIGHT - 40))

    def draw_battle_intro(self):
        self.draw_overworld()
        prog = max(0.0, min(1.0, 1.0 - self.battle_intro_timer / 0.55))
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash = 180 if (self.tick % 6 < 3 and prog < 0.45) else int(255 * prog)
        ov.fill((12, 8, 8, min(255, flash))); self.screen.blit(ov, (0, 0))
        rad = int((1.0 - prog) * 320)
        if rad > 10: pygame.draw.circle(self.screen, BRASS_BRIGHT, (WIDTH // 2, HEIGHT // 2), rad, 4)
        draw_pixel_heart(self.screen, WIDTH // 2, HEIGHT // 2, size=10)

    def draw_shop(self):
        self.draw_interior()
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); ov.fill((12, 10, 8, 224)); self.screen.blit(ov, (0, 0))
        draw_ribbon_header(self.screen, self.font_lg, f"{self.wstate['def']['name'].upper()} PROVISIONER  (Essence: {self.essence})", WIDTH // 2, 34)
        draw_rpg_panel(self.screen, (74, 96, WIDTH - 148, 366), alpha=246, accent=BRASS)
        for i, it in enumerate(SHOP_ITEMS):
            sel = (i == self.shop_cursor); rr = pygame.Rect(102, 126 + i * 76, WIDTH - 204, 62)
            pygame.draw.rect(self.screen, (64, 44, 26) if sel else (32, 24, 20), rr, border_radius=6)
            pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else it["col"], rr, 2 if sel else 1, border_radius=6)
            owned = self.heals if it["id"] == "fig" else self.bag_items.get(it["id"], 0)
            self.screen.blit(self.font_md.render(f"{it['name']}  (Owned: {owned})", True, BRASS_BRIGHT if sel else it["col"]), (rr.left + 14, rr.top + 8))
            self.screen.blit(self.font_md.render(f"{it['cost']} Ess", True, YELLOW if self.essence >= it["cost"] else RED), (rr.right - 92, rr.top + 8))
            self.screen.blit(self.font_xs.render(fit_text(it["desc"], self.font_xs, rr.width - 28), True, PARCHMENT), (rr.left + 14, rr.top + 36))
        self.screen.blit(self.font_xs.render("[Up/Down] Select   ·   [Z / Enter] Buy   ·   [Esc] Leave Shop", True, MUTED_WARM), (WIDTH // 2 - 175, 434))
        self.draw_popup_and_fade()

    def draw_cutscene(self):
        self.cutscene.draw(self.screen)

    def draw_wits(self):
        """4-Round Philosophical Battle of Wits against AI Francis Bacon (Zero-Overflow Layout!)."""
        self.screen.fill((12, 16, 22))
        rd = WITS_ROUNDS[self.wits_round]
        shx = random.randint(-5, 5) if self.battle_shake > 0 else 0
        draw_rpg_panel(self.screen, (20, 10, WIDTH - 40, 54), alpha=244, accent=BRASS_BRIGHT)
        self.screen.blit(self.font_md.render(f"AI FRANCIS BACON — {rd['short_title']}", True, BRASS_BRIGHT), (36, 17))
        self.screen.blit(self.font_xs.render(f"Grounded Arguments: {self.wits_score}/4 (Need 3 to Win)  ·  HP {self.hp}/{self.max_hp}", True, CYAN), (36, 40))
        for i in range(7):
            cx = WIDTH - 178 + i * 22
            lit = (i < len(self.mantle_relics)) or self.demo_unlock
            pygame.draw.circle(self.screen, GOLD if lit else (55, 50, 50), (cx, 36), 6)
            if lit: pygame.draw.circle(self.screen, WHITE, (cx, 36), 2)

        bacon_img = self.battle_sprites.get("francis_bacon") or self.battle_sprites.get("mech")
        if bacon_img:
            if self.battle_boss_flash > 0:
                bacon_img = make_white_flash(bacon_img)
            self.screen.blit(bacon_img, (WIDTH // 2 - bacon_img.get_width() // 2 + shx, 68 + int(math.sin(self.tick * 0.08) * 4)))
        for p in self.particles: p.draw(self.screen, 0, 0)
        bub = self.wits_reply if self.wits_phase == "REPLY" else rd["bubble"]
        draw_speech_bubble(self.screen, self.font_xs, WIDTH // 2 + 92, 84, bub, CYAN if self.wits_phase == "CHOICE" else BRASS_BRIGHT, max_w=228)

        if self.wits_phase == "DODGE":
            a = self.battle_arena
            pygame.draw.rect(self.screen, BLACK, a); pygame.draw.rect(self.screen, CYAN, a, 4)
            if self.invuln % 6 < 3: draw_pixel_heart(self.screen, int(self.soul_pos[0]), int(self.soul_pos[1]), size=7)
            for b in self.bullets: pygame.draw.circle(self.screen, b.get("col", CYAN), (int(b["x"]), int(b["y"])), 6)
            t = self.font_md.render(f"HOLD YOUR GROUND! Dodge Bacon's Logic Wave ({self.dodge_timer:.1f}s)", True, CYAN)
            self.screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 232))
        elif self.wits_phase == "REPLY":
            box = pygame.Rect(30, 248, WIDTH - 60, 290); draw_rpg_panel(self.screen, box, alpha=246, accent=BRASS_BRIGHT)
            self.screen.blit(self.font_md.render("AI FRANCIS BACON:", True, RED), (box.left + 20, box.top + 20))
            for i, ln in enumerate(safe_wrap_lines(self.wits_reply, self.font_md, box.width - 40)[:5]):
                self.screen.blit(self.font_md.render(ln, True, CREAM), (box.left + 20, box.top + 54 + i * 24))
            self.screen.blit(self.font_md.render("[Z / Enter / Click] Brace for Bacon's Counter-Wave ->", True, YELLOW), (box.left + 20, box.bottom - 40))
        else:
            box = pygame.Rect(30, 246, WIDTH - 60, 296); draw_rpg_panel(self.screen, box, alpha=246, accent=BRASS)
            prompt_lines = safe_wrap_lines(f'BACON: "{rd["prompt"]}"', self.font_sm, box.width - 34)
            for pi, pln in enumerate(prompt_lines[:2]):
                self.screen.blit(self.font_sm.render(pln, True, PARCHMENT), (box.left + 16, box.top + 12 + pi * 17))
            self.screen.blit(self.font_xs.render(rd["artifact_hint"], True, SAGE), (box.left + 16, box.top + 50))
            for i, ch in enumerate(rd["choices"]):
                sel = (i == self.wits_cursor)
                rr = pygame.Rect(box.left + 16, box.top + 72 + i * 68, box.width - 32, 60)
                pygame.draw.rect(self.screen, (62, 44, 26) if sel else (28, 22, 24), rr, border_radius=6)
                pygame.draw.rect(self.screen, BRASS_BRIGHT if sel else WOOD_LIGHT, rr, 3 if sel else 1, border_radius=6)
                clines = safe_wrap_lines(ch["label"], self.font_sm, rr.width - 24)
                y_off = 19 if len(clines) == 1 else 10
                for j, ln in enumerate(clines[:2]):
                    self.screen.blit(self.font_sm.render(ln, True, BRASS_BRIGHT if sel else CREAM), (rr.left + 12, rr.top + y_off + j * 19))

    def draw_loading_screen(self, pct, label):
        self.screen.fill((16, 12, 10))
        draw_ribbon_header(self.screen, self.font_xl, GAME_TITLE, WIDTH // 2, 110, accent=BRASS_BRIGHT)
        sub = self.font_sm.render("Demo Edition — Loading Worlds & Cutscenes...", True, PARCHMENT)
        self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 178))
        bar_rect = pygame.Rect(WIDTH // 2 - 220, 260, 440, 26)
        draw_rpg_panel(self.screen, bar_rect.inflate(14, 14), alpha=240, accent=BRASS, rivets=False)
        draw_pixel_bar(self.screen, bar_rect.x, bar_rect.y, bar_rect.width, bar_rect.height, max(0.0, min(1.0, pct)), SAGE)
        lbl = self.font_sm.render(f"{label}  ({int(pct * 100)}%)", True, BRASS_BRIGHT)
        self.screen.blit(lbl, (WIDTH // 2 - lbl.get_width() // 2, 308))
        self._present()

    async def init_async(self):
        self.draw_loading_screen(0.06, "Loading Sprites & Portraits...")
        await asyncio.sleep(0)
        self.load_all_art()
        self.draw_loading_screen(0.16, "Initializing RPG Systems...")
        await asyncio.sleep(0)
        self.reset_game(skip_worlds=True)
        for idx, wdef in enumerate(WORLDS):
            pct = 0.20 + (idx / len(WORLDS)) * 0.68
            self.draw_loading_screen(pct, f"Building {wdef['name']} ({idx+1}/{len(WORLDS)})...")
            await asyncio.sleep(0)
            self._build_single_world(wdef)
            await asyncio.sleep(0)
        self.draw_loading_screen(0.92, "Entering Land of Canaan...")
        await asyncio.sleep(0)
        self.enter_world("canaan", quiet=True)
        self._init_cutscene_player()
        self.sync_music()
        self.draw_loading_screen(1.0, "Ready!")
        await asyncio.sleep(0)

    async def run_async(self):
        running = True
        while running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == QUIT: running = False
                elif ev.type == VIDEORESIZE and not self.fullscreen and not IS_WEB:
                    self.window = pygame.display.set_mode((max(640, ev.w), max(448, ev.h)), pygame.RESIZABLE)
                elif ev.type == KEYDOWN: self.handle_key(ev.key)
                elif ev.type == MOUSEBUTTONDOWN and ev.button == 1: self.handle_click(self._window_to_canvas(ev.pos))

            self.update(dt)
            draw_map = {
                "TITLE": self.draw_title, "LOAD_MENU": self.draw_load_menu, "OPTIONS": self.draw_options,
                "CREDITS": self.draw_credits, "PAUSE": self.draw_pause, "PROLOGUE": self.draw_prologue,
                "OVERWORLD": self.draw_overworld, "JOURNAL": self.draw_journal, "APEX_CLIMAX": self.draw_apex_climax,
                "REGION_MAP": self.draw_region_map, "INVENTORY": self.draw_inventory, "INTERIOR": self.draw_interior,
                "LOCKPICK": self.draw_lockpick, "RIDDLE": self.draw_riddle, "UPGRADE": self.draw_upgrade_menu,
                "DIALOGUE": self.draw_dialogue, "WORLD_MAP": self.draw_world_map, "BATTLE": self.draw_battle,
                "BATTLE_INTRO": self.draw_battle_intro, "SHOP": self.draw_shop,
                "CUTSCENE": self.draw_cutscene, "WITS": self.draw_wits,
                "CODEX": self.draw_codex, "ENDING": self.draw_ending,
            }
            draw_map.get(self.mode, self.draw_overworld)()
            self._present()
            await asyncio.sleep(0)
        if not IS_WEB:
            pygame.quit()

    def run(self):
        running = True
        while running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == QUIT: running = False
                elif ev.type == VIDEORESIZE and not self.fullscreen:
                    self.window = pygame.display.set_mode((max(640, ev.w), max(448, ev.h)), pygame.RESIZABLE)
                elif ev.type == KEYDOWN: self.handle_key(ev.key)
                elif ev.type == MOUSEBUTTONDOWN and ev.button == 1: self.handle_click(self._window_to_canvas(ev.pos))

            self.update(dt)
            draw_map = {
                "TITLE": self.draw_title, "LOAD_MENU": self.draw_load_menu, "OPTIONS": self.draw_options,
                "CREDITS": self.draw_credits, "PAUSE": self.draw_pause, "PROLOGUE": self.draw_prologue,
                "OVERWORLD": self.draw_overworld, "JOURNAL": self.draw_journal, "APEX_CLIMAX": self.draw_apex_climax,
                "REGION_MAP": self.draw_region_map, "INVENTORY": self.draw_inventory, "INTERIOR": self.draw_interior,
                "LOCKPICK": self.draw_lockpick, "RIDDLE": self.draw_riddle, "UPGRADE": self.draw_upgrade_menu,
                "DIALOGUE": self.draw_dialogue, "WORLD_MAP": self.draw_world_map, "BATTLE": self.draw_battle,
                "BATTLE_INTRO": self.draw_battle_intro, "SHOP": self.draw_shop,
                "CUTSCENE": self.draw_cutscene, "WITS": self.draw_wits,
                "CODEX": self.draw_codex, "ENDING": self.draw_ending,
            }
            draw_map.get(self.mode, self.draw_overworld)()
            self._present()
        pygame.quit()


if __name__ == "__main__":
    LadderHumusRPG().run()
