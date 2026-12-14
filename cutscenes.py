#!/usr/bin/python3
# coding=utf-8
"""
cutscenes.py (Demo) — True In-Engine 16-Bit Pixel-Art Cutscenes for:
  "TO DUST YOU WILL RETURN — DEMO"

1. "creation"        — Opening: Creation of the Humus Man (Ha'adam from fertile dust/soil)
2. "bacon_challenge" — Final Temple Intro: Clayman confronts AI Francis Bacon inside Apex
                       Sanctuary and Bacon issues the 4-Round Battle of Wits!
3. "fall"            — Defeat in Battle of Wits: AI Francis Bacon casts Clayman down from
                       the Spire (Lucifer Fall motif), scattering all 7 Artifacts back to Canaan.
4. "ending"          — Victory Ending: Bacon concedes -> a glowing Portal of Light opens in
                       the Apex Sanctuary -> Mother Nature steps out and invites Clayman ->
                       they step through into the AC Origins-inspired golden wheat Field of Reeds
                       -> Clayman peacefully returns to the dirt -> Title Card:
                       "TO DUST YOU WILL RETURN".
"""

import math
import random
import pygame
from ui_theme import (
    WOOD_DARK, WOOD_MID, WOOD_LIGHT, SLATE_PANEL, PARCHMENT, CREAM,
    BRASS, BRASS_BRIGHT, TERRACOTTA, SAGE, TURQUOISE, CRIMSON, MUTED_WARM,
    draw_rpg_panel, draw_pixel_heart,
)
from v13_systems import safe_wrap_lines

WIDTH, HEIGHT = 800, 560

ARTIFACT_COLORS = [
    (245, 197, 66),   # 1. Canaan — Shmittah Hourglass
    (246, 138, 178),  # 2. India — Lotus Bell
    (102, 224, 148),  # 3. China — Jade Wu-Wei Fan
    (128, 212, 245),  # 4. Canada — Cree Reciprocity Charm
    (238, 136, 68),   # 5. Australia — Songline Compass
    (92, 226, 228),   # 6. Arabia — Astrolabe of Mizan
    (168, 232, 118),  # 7. Abbey — Franciscan Avad Seed
]

CUTSCENE_SCRIPTS = {
    "creation": {
        "title": "PROLOGUE — FROM THE DUST",
        "beats": [
            {
                "dur": 4.8,
                "speaker": "NARRATOR",
                "text": "We did not begin in the heavens. Before the towers, there was living soil—ha'adamah.",
            },
            {
                "dur": 5.2,
                "speaker": "NARRATOR",
                "text": "From fertile dust, God shaped ha'adam—not an owner above the earth, but an earth-creature made of it.",
            },
            {
                "dur": 5.2,
                "speaker": "NARRATOR",
                "text": "One shared breath—nefesh—awoke his heart: from dust we rise, to avad—to tend and serve.",
            },
            {
                "dur": 5.4,
                "speaker": "NARRATOR",
                "text": "Now the Spire climbs to escape this plane of existence. Gather the 7 Temple Artifacts and remind them to stay grounded.",
            },
        ],
    },
    "bacon_challenge": {
        "title": "THE ARCHITECT OF NEW ATLANTIS",
        "beats": [
            {
                "dur": 4.4,
                "speaker": "AI FRANCIS BACON",
                "text": "Ah... a little clay golem carrying seven relics of ancient dirt into my Apex Sanctuary.",
            },
            {
                "dur": 4.8,
                "speaker": "CLAYMAN",
                "text": "Francis Bacon! Your Ladder drains the living earth just to flee this plane of existence. We belong to the soil!",
            },
            {
                "dur": 5.2,
                "speaker": "AI FRANCIS BACON",
                "text": "Nonsense! Nature is a giant factory—humanity was meant to conquer decay, outgrow biology, and reign above the dust!",
            },
            {
                "dur": 4.8,
                "speaker": "AI FRANCIS BACON",
                "text": "You think humble humus can outreason the New Atlantis? Step forward—let us settle this in a Battle of Wits!",
            },
        ],
    },
    "fall": {
        "title": "THE FALL FROM THE SPIRE",
        "beats": [
            {
                "dur": 4.4,
                "speaker": "AI FRANCIS BACON",
                "text": "Unworthy of the New Atlantis! We rise beyond this plane of decay—if you cling to dust, return to the dirt!",
            },
            {
                "dur": 5.2,
                "speaker": "NARRATOR",
                "text": "Cast down from the Spire, the seven locks tear loose and scatter back across the living world.",
            },
            {
                "dur": 4.8,
                "speaker": "NARRATOR",
                "text": "You wake in the soil of Canaan—bruised, grounded, and ready to walk the path again.",
            },
        ],
    },
    "ending": {
        "title": "THE FIELD OF REEDS",
        "beats": [
            {
                "dur": 4.8,
                "speaker": "AI FRANCIS BACON",
                "text": "My circuits... anchored back to clay. Perhaps power that flees the earth is not triumph—only exile.",
            },
            {
                "dur": 4.6,
                "speaker": "NARRATOR",
                "text": "Warm sunlight pierces the Spire's dome. A radiant portal of light opens before you—and Mother Nature steps through.",
            },
            {
                "dur": 5.2,
                "speaker": "MOTHER NATURE",
                "text": "Your work here is finished, little clay. You reminded them to stay grounded. Come—walk through the light with me.",
            },
            {
                "dur": 4.2,
                "speaker": "NARRATOR",
                "text": "Hand in hand, Clayman and Mother Nature step through the portal into a quiet sea of golden wheat.",
            },
            {
                "dur": 5.2,
                "speaker": "MOTHER NATURE",
                "text": "They built the Ladder to flee this plane of existence—forgetting that meaning lives in the soil beneath their feet.",
            },
            {
                "dur": 5.8,
                "speaker": "MOTHER NATURE",
                "text": "Your mission is done, little clay. Rest now in the Field of Reeds—from dust you were shaped, and to dust you will return.",
            },
            {
                "dur": 6.5,
                "speaker": "TITLE_CARD",
                "text": "TO DUST YOU WILL RETURN",
            },
        ],
    },
}


def _draw_pixel_mound(surf, cx, cy, scale=1.0):
    w, h = int(92 * scale), int(34 * scale)
    pygame.draw.ellipse(surf, (28, 18, 12), (cx - w // 2 - 2, cy - h // 2 - 2, w + 4, h + 4))
    pygame.draw.ellipse(surf, (72, 44, 26), (cx - w // 2, cy - h // 2, w, h))
    pygame.draw.ellipse(surf, (98, 62, 36), (cx - int(w * 0.38), cy - int(h * 0.38), int(w * 0.76), int(h * 0.62)))
    for dx, dy in ((-28, 4), (-14, -4), (10, 6), (24, -2), (0, 8), (-6, 2)):
        pygame.draw.rect(surf, (46, 28, 16), (cx + int(dx * scale), cy + int(dy * scale), 4, 3))


def _draw_pixel_hand(surf, cx, cy, mirror=False, alpha=230):
    hand_grid = [
        "....OOOOOO....", "...OYYYYYYO...", "...OYWWWWYO...", "...OYYYYYYO...",
        "..OYYYYYYYYO..", "..OYWWWWWYYO..", "..OYYYYYYYYO..", ".OYYOYYOYYOYY.",
        ".OYYOYYOYYOYY.", ".OYYOYYOYYOYY.", ".OYYOYYOYYOYY.", ".OYYOYYOYYOYY.",
        "..OO.OYYOYYOO.", ".....OYYOYY...", "......OO.OO...",
    ]
    ps = 4
    w, h = len(hand_grid[0]) * ps, len(hand_grid) * ps
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cmap = {"O": (92, 58, 16, alpha), "Y": (246, 206, 86, alpha), "W": (255, 244, 186, alpha)}
    for r, row in enumerate(hand_grid):
        for c, ch in enumerate(row):
            if ch in cmap:
                cc = (len(row) - 1 - c) if mirror else c
                pygame.draw.rect(s, cmap[ch], (cc * ps, r * ps, ps, ps))
    surf.blit(s, (int(cx - w // 2), int(cy - h // 2)))


def _draw_pixel_flower(surf, x, y, petal_col, scale=1.0):
    if scale <= 0.05:
        return
    p = max(2, int(3 * scale))
    ix, iy = int(x), int(y)
    pygame.draw.rect(surf, (46, 134, 54), (ix, iy, p, p * 2))
    pygame.draw.rect(surf, (88, 188, 76), (ix - p, iy + p, p, p))
    pygame.draw.rect(surf, (88, 188, 76), (ix + p, iy + p, p, p))
    for dx, dy in ((0, -p), (0, p), (-p, 0), (p, 0)):
        pygame.draw.rect(surf, petal_col, (ix + dx, iy - p + dy, p, p))
    pygame.draw.rect(surf, (255, 232, 92), (ix, iy - p, p, p))


def _draw_pixel_lightning(surf, x1, y1, x2, y2, col=(145, 242, 255), seed=0):
    rng = random.Random(seed)
    pts = [(x1, y1)]
    for i in range(1, 7):
        t = i / 7.0
        pts.append((int(x1 + (x2 - x1) * t + rng.randint(-22, 22)), int(y1 + (y2 - y1) * t + rng.randint(-6, 6))))
    pts.append((x2, y2))
    pygame.draw.lines(surf, (60, 170, 235), False, pts, 7)
    pygame.draw.lines(surf, col, False, pts, 4)
    pygame.draw.lines(surf, (255, 255, 255), False, pts, 2)


def _draw_pixel_artifact(surf, x, y, col, pulse=0.0):
    ix, iy = int(x), int(y)
    r = 7 + int(math.sin(pulse) * 2)
    pygame.draw.polygon(surf, (20, 18, 24), [(ix, iy - r - 2), (ix + r + 2, iy), (ix, iy + r + 2), (ix - r - 2, iy)])
    pygame.draw.polygon(surf, col, [(ix, iy - r), (ix + r, iy), (ix, iy + r), (ix - r, iy)])
    pygame.draw.rect(surf, (255, 255, 255), (ix - 2, iy - 2, 4, 4))


def _draw_pixel_cloud(surf, cx, cy, w, h, col):
    ix, iy = int(cx), int(cy)
    pygame.draw.rect(surf, col, (ix - w // 2, iy - h // 4, w, h // 2))
    pygame.draw.rect(surf, col, (ix - int(w * 0.34), iy - h // 2, int(w * 0.68), h))
    pygame.draw.rect(surf, col, (ix - int(w * 0.44), iy - int(h * 0.35), int(w * 0.88), int(h * 0.7)))


def _draw_portal_of_light(surf, cx, cy, scale, t):
    """Radiant golden-emerald pixel Portal of Light inside the Apex Sanctuary."""
    if scale <= 0.04:
        return
    rw, rh = int(58 * scale), int(94 * scale)
    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    # Soft outer golden-emerald halos
    for mul, col in ((1.45, (148, 238, 168, 52)), (1.18, (255, 226, 122, 92)), (0.96, (255, 246, 198, 165)), (0.68, (255, 255, 245, 225))):
        w2, h2 = max(4, int(rw * mul)), max(6, int(rh * mul))
        pygame.draw.ellipse(ov, col, (cx - w2, cy - h2, w2 * 2, h2 * 2))
    # Orbiting light petals/sparks around portal rim
    for i in range(10):
        ang = t * 2.2 + i * (math.tau / 10)
        px = cx + int(math.cos(ang) * rw * 1.15)
        py = cy + int(math.sin(ang) * rh * 1.05)
        pygame.draw.rect(ov, (255, 244, 166, 220) if i % 2 == 0 else (142, 236, 152, 220), (px - 3, py - 3, 6, 6))
    surf.blit(ov, (0, 0))


class CutscenePlayer:
    def __init__(self, assets, fonts, snd=None):
        self.assets = assets
        self.fonts = fonts
        self.snd = snd

        self.active = False
        self.kind = None
        self.beat_idx = 0
        self.beat_t = 0.0
        self.total_t = 0.0
        self.char_count = 0
        self.char_timer = 0.0
        self.on_finish = None
        self.tick = 0

        rng = random.Random(1337)
        self.motes = [
            {"x": rng.uniform(0, WIDTH), "y": rng.uniform(0, HEIGHT - 130), "vx": rng.uniform(-10, 14), "vy": rng.uniform(-18, -5), "sz": rng.randint(2, 4), "ph": rng.uniform(0, math.tau)}
            for _ in range(52)
        ]
        self.clouds = [
            {"x": rng.uniform(40, WIDTH - 40), "y": rng.uniform(0, HEIGHT), "w": rng.randint(110, 190), "h": rng.randint(36, 58), "spd": rng.uniform(190, 320)}
            for _ in range(11)
        ]
        self.return_dust = [
            {"dx": rng.uniform(-24, 24), "dy": rng.uniform(-76, -6), "vx": rng.uniform(-26, 26), "vy": rng.uniform(-48, -14), "col": rng.choice([(176, 108, 68), (138, 84, 48), (248, 218, 106), (255, 242, 168)]), "sz": rng.randint(3, 5)}
            for _ in range(38)
        ]

    def start(self, kind, on_finish=None):
        self.kind = kind
        self.active = True
        self.beat_idx = 0
        self.beat_t = 0.0
        self.total_t = 0.0
        self.char_count = 0
        self.char_timer = 0.0
        self.on_finish = on_finish
        if self.snd:
            self.snd.play("alert" if kind in ("fall", "bacon_challenge") else "save")

    def _current_beat(self):
        return CUTSCENE_SCRIPTS[self.kind]["beats"][self.beat_idx]

    def finish(self):
        self.active = False
        cb, self.on_finish = self.on_finish, None
        if cb:
            cb()

    def handle_key(self, key):
        if not self.active:
            return
        if key in (pygame.K_ESCAPE, pygame.K_x):
            self.finish()
            return
        if key in (pygame.K_z, pygame.K_RETURN, pygame.K_SPACE, pygame.K_RIGHT):
            beat = self._current_beat()
            if beat["speaker"] == "TITLE_CARD":
                if self.beat_t > 1.2:
                    self.finish()
                return
            if self.char_count < len(beat["text"]):
                self.char_count = len(beat["text"])
            else:
                self._next_beat()

    def _next_beat(self):
        beats = CUTSCENE_SCRIPTS[self.kind]["beats"]
        if self.beat_idx + 1 < len(beats):
            self.beat_idx += 1
            self.beat_t = 0.0
            self.char_count = 0
            self.char_timer = 0.0
            if self.snd:
                if self.kind == "fall" and self.beat_idx == 2:
                    self.snd.play("hit")
                elif self.kind == "ending" and self.beat_idx in (1, 3, 6):
                    self.snd.play("save")
                else:
                    self.snd.play("blip")
        else:
            self.finish()

    def update(self, dt):
        if not self.active:
            return
        self.tick += 1
        self.beat_t += dt
        self.total_t += dt

        beat = self._current_beat()
        if beat["speaker"] != "TITLE_CARD" and self.char_count < len(beat["text"]):
            self.char_timer += dt
            if self.char_timer >= 0.020:
                self.char_timer = 0.0
                self.char_count += 2
                if self.snd and self.char_count % 8 == 0:
                    spk = beat["speaker"]
                    if "BACON" in spk or "SOVEREIGN" in spk:
                        self.snd.play("voice_boss")
                    elif "MOTHER NATURE" in spk:
                        self.snd.play("voice_soft")
                    elif "CLAY" in spk:
                        self.snd.play("voice_clay")
                    else:
                        self.snd.play("voice_elder")

        for m in self.motes:
            m["ph"] += dt * 2.5
            m["x"] = (m["x"] + (m["vx"] + math.sin(m["ph"]) * 8.0) * dt) % WIDTH
            m["y"] = (m["y"] + m["vy"] * dt) % (HEIGHT - 120)
        for c in self.clouds:
            c["y"] -= c["spd"] * dt
            if c["y"] < -60:
                c["y"] = HEIGHT + 40
                c["x"] = random.uniform(40, WIDTH - 40)

        if beat["speaker"] != "TITLE_CARD":
            if self.beat_t >= beat["dur"] + 2.0 and self.char_count >= len(beat["text"]):
                self._next_beat()

    def _get_sprite_frame(self, sheet_key, facing="down", frame=0, action=False, scale=1.5):
        sh = self.assets.get(sheet_key)
        if not sh:
            return None
        sp = sh["action"][facing] if action else sh[facing][frame % 4]
        if abs(scale - 1.0) > 0.01:
            w, h = sp.get_size()
            return pygame.transform.scale(sp, (int(w * scale), int(h * scale)))
        return sp

    def _blit_map_crop(self, screen, map_key, cx, cy, zoom=1.0, shake=(0, 0)):
        mp = self.assets.get(map_key)
        if mp is None:
            screen.fill((28, 36, 28))
            return
        mw, mh = mp.get_size()
        vw, vh = min(mw, int(WIDTH / zoom)), min(mh, int(HEIGHT / zoom))
        x0 = max(0, min(mw - vw, int(cx - vw // 2) + shake[0]))
        y0 = max(0, min(mh - vh, int(cy - vh // 2) + shake[1]))
        sub = mp.subsurface((x0, y0, min(vw, mw - x0), min(vh, mh - y0)))
        if sub.get_size() != (WIDTH, HEIGHT):
            sub = pygame.transform.scale(sub, (WIDTH, HEIGHT))
        screen.blit(sub, (0, 0))

    def _draw_sun_rays(self, screen, cx, top_y, col=(255, 232, 138), alpha=42):
        ray_s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for ang_deg in (-36, -18, 0, 18, 36):
            rad = math.radians(ang_deg + math.sin(self.total_t * 0.5) * 2.5)
            dx = math.sin(rad) * 460
            pts = [(cx - 22, top_y), (cx + 22, top_y), (cx + dx + 68, HEIGHT - 100), (cx + dx - 68, HEIGHT - 100)]
            pygame.draw.polygon(ray_s, (*col, alpha), pts)
        screen.blit(ray_s, (0, 0))

    # -----------------------------------------------------------------------
    # 1. OPENING CUTSCENE: CREATION OF THE HUMUS MAN
    # -----------------------------------------------------------------------
    def _draw_creation(self, screen):
        b = self.beat_idx
        p = min(1.0, self.beat_t / max(0.1, self._current_beat()["dur"]))

        if b == 0:
            self._blit_map_crop(screen, "map_canaan", 1160, 1480 + p * 90, zoom=1.30)
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); tint.fill((255, 205, 110, 46)); screen.blit(tint, (0, 0))
            self._draw_sun_rays(screen, WIDTH // 2, 0, alpha=48)
            _draw_pixel_mound(screen, WIDTH // 2, 290, scale=1.1)

        elif b == 1:
            self._blit_map_crop(screen, "map_canaan", 1160, 1570, zoom=1.30)
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); tint.fill((255, 212, 120, 42)); screen.blit(tint, (0, 0))
            self._draw_sun_rays(screen, WIDTH // 2, 0, alpha=56)
            _draw_pixel_mound(screen, WIDTH // 2, 304, scale=1.25)

            rise = min(1.0, p * 1.4)
            sp = self._get_sprite_frame("sheet_clayman", "down", 0, scale=2.1)
            if sp:
                clip_h = max(4, int(sp.get_height() * rise))
                sub = sp.subsurface((0, 0, sp.get_width(), clip_h))
                screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 304 - clip_h + 6))

            hy = int(84 + math.sin(min(1.0, p * 1.2) * math.pi * 0.5) * 116)
            hx_off = int(96 - min(1.0, p * 1.2) * 24)
            _draw_pixel_hand(screen, WIDTH // 2 - hx_off, hy, mirror=False, alpha=235)
            _draw_pixel_hand(screen, WIDTH // 2 + hx_off, hy, mirror=True, alpha=235)

            for i in range(14):
                ang = self.total_t * 2.8 + i * (math.tau / 14)
                rad = max(16, (1.0 - rise) * 95 + 28)
                pygame.draw.rect(screen, BRASS_BRIGHT if i % 2 == 0 else TERRACOTTA,
                                 (WIDTH // 2 + int(math.cos(ang) * rad), 268 + int(math.sin(ang) * rad * 0.45), 4, 4))

        elif b == 2:
            self._blit_map_crop(screen, "map_canaan", 1160, 1570, zoom=1.30)
            self._draw_sun_rays(screen, WIDTH // 2, 0, alpha=60)
            _draw_pixel_mound(screen, WIDTH // 2, 304, scale=1.25)

            for idx, (fx, fy, fcol) in enumerate(((-95, 16, CRIMSON), (-68, 28, BRASS_BRIGHT), (-34, 34, (132, 182, 255)),
                                                  (36, 32, CRIMSON), (72, 26, (255, 184, 212)), (98, 14, BRASS_BRIGHT))):
                _draw_pixel_flower(screen, WIDTH // 2 + fx, 300 + fy, fcol, scale=max(0.0, min(1.0, (p - idx * 0.08) * 3.0)))

            sp = self._get_sprite_frame("sheet_clayman", "down", 0, action=(p > 0.55), scale=2.1)
            if sp:
                screen.blit(sp, (WIDTH // 2 - sp.get_width() // 2, 304 - sp.get_height() + 6))

            for i in range(28):
                t = i / 28.0
                if t > min(1.0, p * 1.45): continue
                bx = WIDTH // 2 + int(math.sin(t * 9.0 - self.total_t * 5.0) * (1.0 - t) * 44)
                by = int(24 + t * 238)
                sz = 4 if i % 2 == 0 else 6
                pygame.draw.rect(screen, (255, 248, 188) if i % 3 == 0 else BRASS_BRIGHT, (bx - sz // 2, by - sz // 2, sz, sz))

            if p > 0.45:
                hp_p = (p - 0.45) / 0.55
                ring_s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                pygame.draw.circle(ring_s, (255, 110, 120, max(0, int(190 * (1.0 - hp_p)))), (WIDTH // 2, 264), int(12 + hp_p * 54), 3)
                screen.blit(ring_s, (0, 0))
                draw_pixel_heart(screen, WIDTH // 2, 264, size=8 + int(math.sin(self.total_t * 8.0) * 2))

        else:
            # Exact Crystal Apex Spire axis is wx=1986; track its glowing crystal core smoothly as we pan up!
            zoom = 1.12
            cam_cx = 1986
            cam_cy = 440 - p * 110
            self._blit_map_crop(screen, "map_spire", cam_cx, cam_cy, zoom=zoom)
            tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); tint.fill((14, 24, 42, 68)); screen.blit(tint, (0, 0))

            # Compute exact screen position of the Spire's central cyan crystal core (wx=1986, wy=265)
            vw, vh = int(WIDTH / zoom), int(HEIGHT / zoom)
            y0 = max(0, min(1800 - vh, int(cam_cy - vh // 2)))
            core_x = WIDTH // 2
            core_y = max(72, min(330, int((265 - y0) * (HEIGHT / max(1, vh)))))

            # Smooth tapered sky-beam rising straight UP from the Spire's crystal core (zero hard cutoff!)
            beam_w = 22 + int(math.sin(self.total_t * 6.0) * 4)
            bs = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.polygon(bs, (92, 235, 248, 72), [
                (core_x - beam_w - 8, 0), (core_x + beam_w + 8, 0),
                (core_x + beam_w - 4, core_y), (core_x - beam_w + 4, core_y),
            ])
            pygame.draw.polygon(bs, (165, 248, 255, 118), [
                (core_x - beam_w // 2 - 2, 0), (core_x + beam_w // 2 + 2, 0),
                (core_x + 7, core_y), (core_x - 7, core_y),
            ])
            pygame.draw.line(bs, (235, 255, 255, 190), (core_x, 0), (core_x, core_y), 4)
            # Soft radial crystal flare anchoring the base of the beam right on the Spire core!
            for rad, alp in ((46, 48), (30, 92), (16, 155), (8, 220)):
                pygame.draw.circle(bs, (150, 244, 255, alp), (core_x, core_y), rad)
            screen.blit(bs, (0, 0))

            # 7 Wisdom Artifacts orbiting symmetrically around the aligned Spire crystal core!
            for i, col in enumerate(ARTIFACT_COLORS):
                ang = self.total_t * 1.4 + i * (math.tau / 7)
                _draw_pixel_artifact(screen, core_x + int(math.cos(ang) * 118), core_y - 26 + int(math.sin(ang) * 40), col, self.total_t * 5.0 + i)

        for m in self.motes:
            pygame.draw.rect(screen, (255, 238, 156), (int(m["x"]), int(m["y"]), m["sz"], m["sz"]))

    # -----------------------------------------------------------------------
    # 2. NEW CUTSCENE: CHALLENGING AI FRANCIS BACON -> BATTLE OF WITS!
    # -----------------------------------------------------------------------
    def _draw_bacon_challenge(self, screen):
        b = self.beat_idx
        p = min(1.0, self.beat_t / max(0.1, self._current_beat()["dur"]))
        self._blit_map_crop(screen, "interior_spire_temple", 400, 280, zoom=1.0)
        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill((12, 18, 30, 88))
        screen.blit(dark, (0, 0))

        # Cyan-gold holographic energy beam behind the altar platform
        beam_w = 34 + int(math.sin(self.total_t * 5.0) * 5)
        bs = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(bs, (82, 206, 224, 70), (WIDTH // 2 - beam_w, 34, beam_w * 2, 195))
        screen.blit(bs, (0, 0))

        # AI Francis Bacon materializes in Beat 0, then looms authoritatively on the upper dais!
        bacon = self._get_sprite_frame("sheet_bacon", "down", 0, action=(b in (2, 3)), scale=2.55)
        by = 68 + int(math.sin(self.total_t * 3.0) * 3)
        if bacon:
            if b == 0:
                mat = min(1.0, p * 1.45)
                b_copy = bacon.copy()
                b_copy.set_alpha(int(255 * mat))
                screen.blit(b_copy, (WIDTH // 2 - b_copy.get_width() // 2, by))
                # Hologram scanlines sweeping down as he materializes
                scan_y = int(by + mat * bacon.get_height())
                if mat < 0.98:
                    pygame.draw.line(screen, TURQUOISE, (WIDTH // 2 - 58, scan_y), (WIDTH // 2 + 58, scan_y), 3)
            else:
                screen.blit(bacon, (WIDTH // 2 - bacon.get_width() // 2, by))

        # Clayman walks forward in Beat 1 to challenge Bacon face-to-face!
        wf = (self.tick // 8) % 4 if (b == 1 and p < 0.55) else 0
        cy = int(312 - (min(1.0, p * 1.8) * 36 if b == 1 else (36 if b >= 2 else 0)))
        clay = self._get_sprite_frame("sheet_clayman", "up", wf, action=(b == 1 and p >= 0.55), scale=2.0)
        if clay:
            screen.blit(clay, (WIDTH // 2 - clay.get_width() // 2, cy))

        # 7 Wisdom Artifacts gently orbiting Clayman in defiance!
        for i, col in enumerate(ARTIFACT_COLORS):
            ang = self.total_t * 1.8 + i * (math.tau / 7)
            ax = WIDTH // 2 + int(math.cos(ang) * 92)
            ay = cy + 36 + int(math.sin(ang) * 24)
            _draw_pixel_artifact(screen, ax, ay, col, self.total_t * 6.0 + i)

        # Beat 3 dramatic challenge flash before Battle of Wits starts
        if b == 3 and p > 0.72:
            fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fl.fill((120, 235, 255, int((p - 0.72) / 0.28 * 190)))
            screen.blit(fl, (0, 0))

    # -----------------------------------------------------------------------
    # 3. DEFEAT CUTSCENE: THE FALL FROM THE SPIRE (AI FRANCIS BACON CASTS YOU OUT)
    # -----------------------------------------------------------------------
    def _draw_fall(self, screen):
        b = self.beat_idx
        p = min(1.0, self.beat_t / max(0.1, self._current_beat()["dur"]))

        if b == 0:
            shake = (random.randint(-6, 6), random.randint(-5, 5)) if p > 0.35 else (0, 0)
            self._blit_map_crop(screen, "interior_spire_temple", 400, 280, zoom=1.0, shake=shake)
            dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); dark.fill((12, 10, 28, 105)); screen.blit(dark, (0, 0))

            bacon = self._get_sprite_frame("sheet_bacon", "down", 0, action=(p > 0.3), scale=2.55)
            sy = 78 + int(math.sin(self.total_t * 5.0) * 4)
            aura = pygame.Surface((160, 160), pygame.SRCALPHA)
            pygame.draw.circle(aura, (125, 225, 240, 95), (80, 80), 66)
            pygame.draw.circle(aura, (255, 226, 120, 130), (80, 80), 42)
            screen.blit(aura, (WIDTH // 2 - 80, sy - 16))
            if bacon:
                screen.blit(bacon, (WIDTH // 2 - bacon.get_width() // 2, sy))

            clay = self._get_sprite_frame("sheet_clayman", "up", 0, scale=1.9)
            if clay:
                screen.blit(clay, (WIDTH // 2 - clay.get_width() // 2 + shake[0], 270 + shake[1]))

            if p > 0.32:
                _draw_pixel_lightning(screen, WIDTH // 2, sy + 76, WIDTH // 2 + shake[0], 305, seed=self.tick // 3)
                if p > 0.80:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((230, 250, 255, int((p - 0.80) / 0.20 * 240)))
                    screen.blit(fl, (0, 0))

        elif b == 1:
            self._blit_map_crop(screen, "world_map", 512, 384, zoom=1.0 + p * 0.45)
            storm = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); storm.fill((16, 20, 44, 178)); screen.blit(storm, (0, 0))
            self._draw_sun_rays(screen, WIDTH // 2, -20, col=(165, 232, 255), alpha=46)

            bacon_far = self._get_sprite_frame("sheet_bacon", "down", 0, action=True, scale=1.2)
            if bacon_far:
                screen.blit(bacon_far, (WIDTH // 2 - bacon_far.get_width() // 2, 18))

            for c in self.clouds:
                _draw_pixel_cloud(screen, c["x"], c["y"], c["w"], c["h"], (34, 40, 68))
                _draw_pixel_cloud(screen, c["x"], c["y"] + 8, int(c["w"] * 0.82), int(c["h"] * 0.6), (52, 58, 92))

            if (self.tick // 12) % 3 == 0:
                _draw_pixel_lightning(screen, 130, 0, 85, 360, col=(255, 242, 140), seed=self.tick // 6)
            if (self.tick // 14) % 3 == 1:
                _draw_pixel_lightning(screen, WIDTH - 140, 0, WIDTH - 95, 350, col=(145, 240, 255), seed=self.tick // 5 + 9)

            for i in range(18):
                lx = (i * 47 + 20) % WIDTH
                ly = int((self.total_t * 580 + i * 73) % (HEIGHT - 90))
                pygame.draw.line(screen, (180, 210, 245), (lx, ly), (lx, ly + 28), 2)

            clay = self._get_sprite_frame("sheet_clayman", "down", (self.tick // 6) % 4, scale=2.1)
            cy = int(115 + p * 165)
            if clay:
                rot = pygame.transform.rotate(clay, 155 + math.sin(self.total_t * 9.0) * 18)
                screen.blit(rot, (WIDTH // 2 - rot.get_width() // 2, cy - rot.get_height() // 2))

            for i, col in enumerate(ARTIFACT_COLORS):
                ang = -math.pi * 0.85 + (i / 6.0) * (math.pi * 1.7)
                dist = 34 + (p ** 0.85) * 330
                ax, ay = WIDTH // 2 + int(math.cos(ang) * dist), cy + int(math.sin(ang) * dist * 0.58)
                tx, ty = WIDTH // 2 + int(math.cos(ang) * max(10, dist - 55)), cy + int(math.sin(ang) * max(10, dist - 55) * 0.58)
                pygame.draw.line(screen, col, (tx, ty), (ax, ay), 3)
                _draw_pixel_artifact(screen, ax, ay, col, self.total_t * 9.0 + i)

        else:
            shake = (random.randint(-9, 9), random.randint(-7, 7)) if p < 0.22 else (0, 0)
            self._blit_map_crop(screen, "map_canaan", 1160, 1570, zoom=1.30, shake=shake)
            _draw_pixel_mound(screen, WIDTH // 2, 294, scale=1.2)
            clay = self._get_sprite_frame("sheet_clayman", "down", 0, scale=2.0)
            if p < 0.35:
                if clay:
                    flat = pygame.transform.rotate(clay, 90)
                    screen.blit(flat, (WIDTH // 2 - flat.get_width() // 2, 286 - flat.get_height() // 2))
                for i in range(12):
                    ang = i * (math.tau / 12); dr = 18 + (p / 0.35) * 85
                    pygame.draw.circle(screen, (176, 148, 114), (WIDTH // 2 + int(math.cos(ang) * dr), 290 + int(math.sin(ang) * dr * 0.45)), max(2, int(9 * (1.0 - p / 0.35))))
            elif clay:
                screen.blit(clay, (WIDTH // 2 - clay.get_width() // 2, 294 - clay.get_height() + 8))

            if p < 0.16:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((255, 255, 255, int((1.0 - p / 0.16) * 245)))
                screen.blit(fl, (0, 0))

    # -----------------------------------------------------------------------
    # 4. VICTORY ENDING: PORTAL OF LIGHT IN APEX SANCTUARY -> MOTHER NATURE
    #    INVITES CLAYMAN -> FIELD OF REEDS -> RETURN TO DIRT -> TITLE CARD!
    # -----------------------------------------------------------------------
    def _draw_ending(self, screen):
        b = self.beat_idx
        p = min(1.0, self.beat_t / max(0.1, self._current_beat()["dur"]))

        # --- PART A (Beats 0–3): Seamless Portal of Light transition inside Apex Sanctuary! ---
        if b <= 3:
            self._blit_map_crop(screen, "interior_spire_temple", 400, 280, zoom=1.0)
            warm = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            warm.fill((255, 224, 138, int(25 + b * 18 + p * 20)))
            screen.blit(warm, (0, 0))

            if b == 0:
                # Beat 0: Bacon concedes on the altar dais as the 7 Artifacts glow warm gold
                bacon = self._get_sprite_frame("sheet_bacon", "down", 0, action=False, scale=2.4)
                if bacon:
                    screen.blit(bacon, (WIDTH // 2 - bacon.get_width() // 2, 82))
                clay = self._get_sprite_frame("sheet_clayman", "up", 0, scale=1.95)
                if clay:
                    screen.blit(clay, (WIDTH // 2 - clay.get_width() // 2, 276))
                for i, col in enumerate(ARTIFACT_COLORS):
                    ang = self.total_t * 1.5 + i * (math.tau / 7)
                    _draw_pixel_artifact(screen, WIDTH // 2 + int(math.cos(ang) * 105), 220 + int(math.sin(ang) * 32), col, self.total_t * 5.0 + i)

            elif b == 1:
                # Beat 1: A radiant Portal of Light blooms open in the center; Mother Nature steps out!
                self._draw_sun_rays(screen, WIDTH // 2, 40, col=(255, 240, 165), alpha=48)
                port_sc = min(1.0, p * 1.6)
                _draw_portal_of_light(screen, WIDTH // 2, 168, port_sc, self.total_t)

                # Mother Nature steps gracefully out of the portal downward toward Clayman
                if p > 0.35:
                    step_p = (p - 0.35) / 0.65
                    wf = (self.tick // 9) % 4
                    my = int(146 + step_p * 74)
                    mnat = self._get_sprite_frame("sheet_ecology", "down", wf, scale=2.0)
                    if mnat:
                        mcopy = mnat.copy(); mcopy.set_alpha(int(255 * min(1.0, step_p * 2.2)))
                        screen.blit(mcopy, (WIDTH // 2 - mcopy.get_width() // 2, my))

                clay = self._get_sprite_frame("sheet_clayman", "up", 0, scale=1.95)
                if clay:
                    screen.blit(clay, (WIDTH // 2 - clay.get_width() // 2, 286))

            elif b == 2:
                # Beat 2: Mother Nature stands beside Clayman and invites him to come with her!
                self._draw_sun_rays(screen, WIDTH // 2, 40, col=(255, 240, 165), alpha=52)
                _draw_portal_of_light(screen, WIDTH // 2, 152, 1.0, self.total_t)

                mnat = self._get_sprite_frame("sheet_ecology", "left", 0, action=True, scale=2.0)
                clay = self._get_sprite_frame("sheet_clayman", "right", 0, action=(p > 0.55), scale=2.0)
                if mnat:
                    screen.blit(mnat, (446 - mnat.get_width() // 2, 250))
                if clay:
                    screen.blit(clay, (356 - clay.get_width() // 2, 254))
                draw_pixel_heart(screen, WIDTH // 2, 232 + int(math.sin(self.total_t * 5.0) * 3), size=6, col=SAGE)

            else:
                # Beat 3: Clayman takes Mother Nature's hand & they walk together into the Portal of Light!
                self._draw_sun_rays(screen, WIDTH // 2, 40, col=(255, 244, 178), alpha=64)
                _draw_portal_of_light(screen, WIDTH // 2, 156, 1.0 + p * 0.45, self.total_t)

                wf = (self.tick // 9) % 4
                wy = int(260 - p * 102)
                fade_chars = int(255 * max(0.0, 1.0 - max(0.0, (p - 0.55) / 0.35)))
                clay = self._get_sprite_frame("sheet_clayman", "up", wf, scale=1.95)
                mnat = self._get_sprite_frame("sheet_ecology", "up", wf, scale=1.95)
                if clay and fade_chars > 5:
                    cc = clay.copy(); cc.set_alpha(fade_chars)
                    screen.blit(cc, (376 - cc.get_width() // 2, wy))
                if mnat and fade_chars > 5:
                    mc = mnat.copy(); mc.set_alpha(fade_chars)
                    screen.blit(mc, (424 - mc.get_width() // 2, wy - 4))
                # Warm golden light bloom engulfing the screen to transition cleanly into the Field of Reeds!
                if p > 0.55:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((255, 246, 206, int(min(1.0, (p - 0.55) / 0.45) * 255)))
                    screen.blit(fl, (0, 0))
            return

        # --- PART B (Beats 4–6): AC Origins-Inspired Golden Field of Reeds + Return to Dirt + Title Card! ---
        map_key = "map_reeds" if self.assets.get("map_reeds") is not None else "map_canaan"
        mp = self.assets.get(map_key)
        mw, mh = mp.get_size() if mp else (1408, 768)
        road_y = int(mh * 0.53)

        if b == 4:
            cam_x = int(mw * (0.30 + 0.38 * p))
        else:
            cam_x = int(mw * 0.72)

        self._blit_map_crop(screen, map_key, cam_x, road_y, zoom=1.18)

        warm = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        warm.fill((255, 218, 128, 30 + (16 if b >= 5 else 0)))
        screen.blit(warm, (0, 0))
        self._draw_sun_rays(screen, WIDTH // 2 + 120, 0, col=(255, 238, 158), alpha=32)

        walk_y = 268
        if b == 4:
            wf = (self.tick // 9) % 4
            bob = -2 if wf in (1, 3) else 0
            walk_x = int(305 + p * 110)
            clay = self._get_sprite_frame("sheet_clayman", "right", wf, scale=1.95)
            mnat = self._get_sprite_frame("sheet_ecology", "right", wf, scale=1.95)
            if mnat:
                screen.blit(mnat, (walk_x + 25 - mnat.get_width() // 2, walk_y - mnat.get_height() + 4 + bob))
            if clay:
                screen.blit(clay, (walk_x - 24 - clay.get_width() // 2, walk_y - clay.get_height() + 10 + bob))
            hx, hy = walk_x + 1, walk_y - 32 + bob
            pygame.draw.rect(screen, (24, 18, 16), (hx - 8, hy - 4, 16, 9))
            pygame.draw.rect(screen, (176, 104, 68), (hx - 6, hy - 2, 6, 5))
            pygame.draw.rect(screen, (176, 226, 174), (hx, hy - 2, 6, 5))
            pygame.draw.circle(screen, BRASS_BRIGHT, (hx, hy), 2)
            # Soft fade-in from the golden Portal of Light!
            if p < 0.25:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((255, 246, 206, int((1.0 - p / 0.25) * 245)))
                screen.blit(fl, (0, 0))
        else:
            # Beat 5 & 6: Clayman returns peacefully to the dirt clearing as his mission ends!
            dissolve = p if b == 5 else 1.0
            cx, cy = 415, 274

            mnat_x = int(455 + min(1.0, dissolve * 1.4) * 34)
            mnat = self._get_sprite_frame("sheet_ecology", "left", 0, action=(dissolve > 0.25), scale=1.95)
            if mnat:
                screen.blit(mnat, (mnat_x - mnat.get_width() // 2, cy - mnat.get_height() + 6))

            mound_sc = 0.25 + min(1.0, dissolve * 1.2) * 0.95
            _draw_pixel_mound(screen, cx, cy + 4, scale=mound_sc)

            clay = self._get_sprite_frame("sheet_clayman", "down", 0, scale=1.95)
            if clay and dissolve < 0.88:
                rem = max(0.0, 1.0 - (dissolve / 0.88))
                vis_h = max(4, int(clay.get_height() * rem))
                sub = clay.subsurface((0, 0, clay.get_width(), vis_h)).copy()
                sub.set_alpha(int(255 * min(1.0, rem * 1.35)))
                screen.blit(sub, (cx - sub.get_width() // 2, cy + 4 - vis_h))

            if dissolve > 0.08:
                dp = min(1.3, (dissolve - 0.08) / 0.92)
                for rd in self.return_dust:
                    px = cx + rd["dx"] + rd["vx"] * dp * 1.6
                    py = cy + rd["dy"] * (1.0 - 0.5 * dp) + rd["vy"] * dp * 1.8
                    sz = max(2, int(rd["sz"] * max(0.25, 1.0 - dp * 0.55)))
                    pygame.draw.rect(screen, rd["col"], (int(px), int(py), sz, sz))

            if dissolve > 0.65:
                sp_grow = min(1.0, (dissolve - 0.65) / 0.30)
                sh = max(3, int(14 * sp_grow))
                pygame.draw.rect(screen, (52, 148, 58), (cx - 2, cy - sh, 4, sh))
                if sp_grow > 0.45:
                    lw = max(3, int(9 * sp_grow))
                    pygame.draw.rect(screen, (118, 214, 102), (cx - lw - 1, cy - sh - 4, lw, 5))
                    pygame.draw.rect(screen, (118, 214, 102), (cx + 1, cy - sh - 4, lw, 5))

        for m in self.motes:
            pulse = 0.6 + 0.4 * math.sin(m["ph"] * 1.8)
            sz = max(2, int(m["sz"] * pulse))
            pygame.draw.rect(screen, (255, 248, 196), (int(m["x"]), int(m["y"]), sz, sz))

        if b == 6:
            fade = min(1.0, self.beat_t / 1.8)
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((16, 12, 10, int(fade * 222)))
            screen.blit(veil, (0, 0))

            if self.beat_t > 0.45:
                ta = min(255, int(((self.beat_t - 0.45) / 1.35) * 255))
                line_w = int(min(1.0, (self.beat_t - 0.45) / 1.0) * 460)
                if line_w > 4:
                    pygame.draw.line(screen, BRASS, (WIDTH // 2 - line_w // 2, 224), (WIDTH // 2 + line_w // 2, 224), 2)
                    pygame.draw.line(screen, BRASS, (WIDTH // 2 - line_w // 2, 304), (WIDTH // 2 + line_w // 2, 304), 2)

                sx, sy = WIDTH // 2, 198
                pygame.draw.rect(screen, (72, 178, 76), (sx - 2, sy - 6, 4, 14))
                pygame.draw.rect(screen, (124, 222, 106), (sx - 10, sy - 10, 8, 5))
                pygame.draw.rect(screen, (124, 222, 106), (sx + 2, sy - 10, 8, 5))

                t_surf = self.fonts["xl"].render("TO DUST YOU WILL RETURN", True, BRASS_BRIGHT)
                t_surf.set_alpha(ta)
                screen.blit(t_surf, (WIDTH // 2 - t_surf.get_width() // 2, 248))

                if self.beat_t > 1.35:
                    sa = min(255, int(((self.beat_t - 1.35) / 1.1) * 255))
                    sub_s = self.fonts["sm"].render("Carry the Ladder as responsibility — never forget the soil.", True, PARCHMENT)
                    sub_s.set_alpha(sa)
                    screen.blit(sub_s, (WIDTH // 2 - sub_s.get_width() // 2, 326))

                    cont_s = self.fonts["xs"].render("[Z / Enter] View Responsibility Charter & Epilogue", True, MUTED_WARM)
                    cont_s.set_alpha(sa)
                    screen.blit(cont_s, (WIDTH // 2 - cont_s.get_width() // 2, HEIGHT - 48))

    def draw(self, screen):
        if not self.active:
            return
        screen.fill((12, 10, 10))
        if self.kind == "creation":
            self._draw_creation(screen)
        elif self.kind == "bacon_challenge":
            self._draw_bacon_challenge(screen)
        elif self.kind == "fall":
            self._draw_fall(screen)
        else:
            self._draw_ending(screen)

        beat = self._current_beat()
        if beat["speaker"] == "TITLE_CARD":
            return

        pygame.draw.rect(screen, (14, 10, 8), (0, 0, WIDTH, 34))
        pygame.draw.line(screen, BRASS, (0, 34), (WIDTH, 34), 2)
        ttl = CUTSCENE_SCRIPTS[self.kind]["title"]
        screen.blit(self.fonts["sm"].render(ttl, True, BRASS_BRIGHT), (16, 10))
        total_dialogue_beats = sum(1 for bt in CUTSCENE_SCRIPTS[self.kind]["beats"] if bt["speaker"] != "TITLE_CARD")
        skip_s = self.fonts["xs"].render(f"Scene {self.beat_idx + 1}/{total_dialogue_beats}  ·  [Z] Next  ·  [Esc] Skip", True, MUTED_WARM)
        screen.blit(skip_s, (WIDTH - skip_s.get_width() - 16, 11))

        box = pygame.Rect(28, HEIGHT - 138, WIDTH - 56, 118)
        spk = beat["speaker"]
        accent = CRIMSON if ("BACON" in spk or "SOVEREIGN" in spk) else (SAGE if "MOTHER" in spk else BRASS)
        draw_rpg_panel(screen, box, alpha=244, accent=accent, fill=(24, 18, 16))
        spk_col = CRIMSON if ("BACON" in spk or "SOVEREIGN" in spk) else (SAGE if "MOTHER" in spk else (TURQUOISE if "CLAY" in spk else BRASS_BRIGHT))
        screen.blit(self.fonts["sm"].render(spk, True, spk_col), (box.left + 20, box.top + 12))
        shown = beat["text"][:self.char_count]
        wrapped = safe_wrap_lines(shown, self.fonts["md"], box.width - 42)
        for i, ln in enumerate(wrapped[:4]):
            screen.blit(self.fonts["md"].render(ln, True, CREAM), (box.left + 20, box.top + 34 + i * 20))
        if self.char_count >= len(beat["text"]):
            bob = int(math.sin(self.total_t * 7.0) * 2)
            nx = self.fonts["xs"].render("▼ [Z / Enter]", True, TURQUOISE)
            screen.blit(nx, (box.right - nx.get_width() - 16, box.bottom - 20 + bob))
