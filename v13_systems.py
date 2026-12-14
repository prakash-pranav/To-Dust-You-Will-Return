#!/usr/bin/python3
# coding=utf-8
"""
v13_systems.py — "TO DUST YOU WILL RETURN (Demo)" Core Progression, Debate & Polish Systems:
  - Strict Sequential 8-Chapter Story & 7 Required Temple Artifacts (+ [F9] Demo Unlock)
  - 4-Round Philosophical "Battle of Wits" against AI Francis Bacon inside the Apex Sanctuary
    (with dodge waves, full reset back to Canaan with 0/7 Artifacts + Fall cutscene on defeat!)
  - Zero-overflow clamped speech bubbles & robust word-wrapping
  - Persistent settings.json, inspectable world props, shop signs & dash stamina pips
"""

import json
import math
import os
import pygame
from ui_theme import (
    WOOD_DARK, WOOD_MID, WOOD_LIGHT, SLATE_PANEL, PARCHMENT, CREAM,
    BRASS, BRASS_BRIGHT, TERRACOTTA, SAGE, TURQUOISE, CRIMSON, MUTED_WARM,
    draw_rpg_panel, draw_pixel_heart, draw_pixel_bar,
)

GAME_TITLE = "TO DUST YOU WILL RETURN"
GAME_SUBTITLE = "From Dust We Rise · Carry the Ladder as Responsibility"

REGION_ORDER = [
    "canaan",       # Ch 1 -> Shmittah Hourglass
    "india",        # Ch 2 -> Lotus Bell of Ahimsa
    "china",        # Ch 3 -> Jade Wu-Wei Fan
    "canada",       # Ch 4 -> Cree Reciprocity Charm
    "australia",    # Ch 5 -> Songline Compass
    "arabia",       # Ch 6 -> Astrolabe of Mizan
    "christianity", # Ch 7 -> Franciscan Avad Seed
    "spire",        # Ch 8 -> Final Battle of Wits vs AI Francis Bacon (requires all 7!)
]

REGION_INDEX = {wid: i for i, wid in enumerate(REGION_ORDER)}

REQUIRED_RELIC_BY_REGION = {
    "canaan": "relic_canaan",
    "india": "relic_india",
    "china": "relic_china",
    "canada": "relic_canada",
    "australia": "relic_australia",
    "arabia": "relic_arabia",
    "christianity": "relic_christianity",
}

SHORT_REGION_INTROS = {
    "canaan": "Chapter 1 — Canaan. The Spire climbs to outrun mortality. Claim the Shmittah Hourglass to learn the earth's rhythm of rest.",
    "india": "Chapter 2 — Ancient India. Hubris forgets what breathes below. Claim the Lotus Bell of Ahimsa.",
    "china": "Chapter 3 — Ancient China. Force breaks what balance sustains. Claim the Jade Wu-Wei Fan at the mountain pavilion.",
    "canada": "Chapter 4 — Canadian Boreal. Every river and stag is kin, never empty fuel. Claim the Cree Reciprocity Charm.",
    "australia": "Chapter 5 — Aboriginal Australia. Songlines remember that we belong to Country, not above it. Claim the Songline Compass.",
    "arabia": "Chapter 6 — Deserts of Arabia. Power without Mizan (balance) drains the oasis. Claim the Astrolabe of Mizan.",
    "christianity": "Chapter 7 — Abbey Courtyard. We were placed in the garden to serve (avad), not conquer. Claim the 7th Artifact to unseal the Spire!",
    "spire": "Final Chapter — The Ladder Spire. Defeat or convince the Apex Sovereign for the gate key, then challenge AI Francis Bacon inside the Apex!",
}


def is_region_unlocked(target_wid, mantle_relics, demo_unlock=False):
    if demo_unlock:
        return True, ""
    idx = REGION_INDEX.get(target_wid, 0)
    if idx == 0:
        return True, ""
    if target_wid == "spire":
        missing = [r for r in REGION_ORDER[:7] if REQUIRED_RELIC_BY_REGION[r] not in mantle_relics]
        if missing:
            return False, f"The Ladder Spire is sealed! Collect all 7 Temple Artifacts first ({len(mantle_relics)}/7 claimed)."
        return True, ""
    prev_wid = REGION_ORDER[idx - 1]
    req_rid = REQUIRED_RELIC_BY_REGION[prev_wid]
    if req_rid not in mantle_relics:
        return False, f"Road sealed! Claim the Temple Artifact in {prev_wid.title()} first ({len(mantle_relics)}/7 Artifacts)."
    return True, ""


def load_settings(base_dir):
    p = os.path.join(base_dir, "settings.json")
    defaults = {
        "music_muted": False, "music_volume": 0.28, "sfx_volume": 0.75,
        "hi_res_sprites": False, "fullscreen": False, "window_scale": 1.4,
    }
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            defaults.update({k: d[k] for k in defaults if k in d})
        except Exception:
            pass
    return defaults


def save_settings(base_dir, music_muted, music_volume, sfx_volume, hi_res_sprites, fullscreen=False, window_scale=1.4):
    p = os.path.join(base_dir, "settings.json")
    try:
        with open(p, "w", encoding="utf-8") as f:
            json.dump({
                "music_muted": bool(music_muted),
                "music_volume": round(float(music_volume), 2),
                "sfx_volume": round(float(sfx_volume), 2),
                "hi_res_sprites": bool(hi_res_sprites),
                "fullscreen": bool(fullscreen),
                "window_scale": round(float(window_scale), 2),
            }, f, indent=2)
    except Exception:
        pass


BOSS_BUBBLES = {
    "talk": [
        "Stay in the dirt? We were made to climb!",
        "Wait... if we leave the soil, what feeds us?",
        "Dust remembers what steel tries to erase...",
    ],
    "strike": [
        "Steel meets clay! Is force your only answer?",
        "Careful—you swing like the Ladder itself!",
        "My armor cracks, yet the earth still shakes!",
    ],
    "phase2": [
        "ENOUGH! Watch us rise beyond this fragile plane!",
        "NO LIMIT HOLDS THE LADDER! PHASE II!",
    ],
}


def fit_text(text, font, max_w):
    """Strictly clamp a single line of text to fit inside max_w pixels with clean ellipsis."""
    s = str(text)
    if max_w <= 12 or font.size(s)[0] <= max_w:
        return s
    ell = "..."
    ell_w = font.size(ell)[0]
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if font.size(s[:mid])[0] + ell_w <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return s[:lo].rstrip(" .,;:-") + ell


def safe_wrap_lines(text, font, max_w):
    """Strict pixel-width text wrapper with long-word splitting so text NEVER runs off any box."""
    lines = []
    for para in str(text).split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            if not w:
                continue
            cand = (cur + " " + w).strip() if cur else w
            if font.size(cand)[0] <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                    cur = ""
                if font.size(w)[0] <= max_w:
                    cur = w
                else:
                    # Split overly long token cleanly by characters
                    chunk = ""
                    for ch in w:
                        if font.size(chunk + ch)[0] <= max_w:
                            chunk += ch
                        else:
                            if chunk:
                                lines.append(chunk)
                            chunk = ch
                    cur = chunk
        if cur:
            lines.append(cur)
    return lines or [""]


def draw_speech_bubble(screen, font, cx, cy, text, accent=BRASS_BRIGHT, max_w=240):
    """Zero-overflow clamped RPG speech bubble that always fits cleanly inside 800x560."""
    if not text:
        return
    lines = safe_wrap_lines(text, font, max_w)
    if len(lines) > 5:
        lines = lines[:5]
        while len(lines[-1]) > 3 and font.size(lines[-1] + "...")[0] > max_w:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip(" .,;:-") + "..."
    line_h = max(15, font.get_linesize())
    bw = max(130, max(font.size(l)[0] for l in lines) + 22)
    bh = 16 + len(lines) * line_h
    bx = max(16, min(800 - bw - 14, int(cx)))
    by = max(72, min(236 - bh, int(cy)))
    rect = pygame.Rect(bx, by, bw, bh)
    pygame.draw.rect(screen, (248, 242, 224), rect, border_radius=6)
    pygame.draw.rect(screen, accent, rect, 2, border_radius=6)
    py_tip = max(rect.top + 12, min(rect.bottom - 12, rect.top + 22))
    pygame.draw.polygon(screen, (248, 242, 224), [(bx, py_tip - 6), (bx - 12, py_tip), (bx, py_tip + 6)])
    pygame.draw.line(screen, accent, (bx, py_tip - 6), (bx - 12, py_tip), 2)
    pygame.draw.line(screen, accent, (bx - 12, py_tip), (bx, py_tip + 6), 2)
    for i, ln in enumerate(lines):
        screen.blit(font.render(ln, True, (28, 20, 16)), (bx + 11, by + 8 + i * line_h))


WORLD_INSPECTABLES = {
    "canaan": [
        (360, 955, "Stone Cistern", "A shared rainwater cistern. Nobody has bolted a meter onto it."),
        (1170, 310, "Ancient Olive Tree", "Seven centuries of roots holding the terrace together. From dust, olives grow."),
    ],
    "india": [
        (428, 365, "Village Banyan", "Aerial roots drop back into the earth to hold up the canopy. Growth anchored in soil."),
    ],
    "china": [
        (955, 1018, "Bamboo Waterwheel", "Turns effortlessly with the river's flow—Wu-Wei instead of damming the stream."),
    ],
    "canada": [
        (874, 616, "Village Campfire", "Warm spruce embers shared by the whole lodge. Kinship keeps the winter at bay."),
    ],
    "australia": [
        (1122, 194, "Songline Hearth", "Stories of waterholes and seasons are sung here so Country is never forgotten."),
    ],
    "arabia": [
        (1245, 760, "Oasis Basin", "Every drop is measured by Mizan—balance between thirst today and life tomorrow."),
    ],
    "christianity": [
        (726, 1035, "Cloister Well", "Brother Francis called water 'Sister Water'—useful, humble, precious, and clean."),
        (1062, 332, "Abbey Fountain", "Clear spring water feeding the garden we were asked to tend (avad), never conquer."),
    ],
    "spire": [
        (350, 615, "Spire Conduit", "Humming with cold energy trying to leave the planet behind. Yet its base still rests on clay."),
    ],
}


def draw_shop_sign(screen, font_xs, sx, sy, tick):
    sway = int(math.sin(tick * 0.07) * 2)
    pygame.draw.line(screen, WOOD_DARK, (sx, sy - 26), (sx, sy - 6), 3)
    pygame.draw.line(screen, WOOD_LIGHT, (sx, sy - 24), (sx + 20, sy - 24), 2)
    board = pygame.Rect(sx + 4 + sway, sy - 22, 34, 15)
    pygame.draw.rect(screen, (68, 42, 24), board, border_radius=3)
    pygame.draw.rect(screen, BRASS_BRIGHT, board, 1, border_radius=3)
    s = font_xs.render("SHOP", True, BRASS_BRIGHT)
    screen.blit(s, (board.centerx - s.get_width() // 2, board.top + 2))


def draw_dash_pips(screen, x, y, dash_cd, max_cd=0.52):
    ready = max(0.0, min(1.0, 1.0 - (dash_cd / max(0.05, max_cd))))
    for i in range(3):
        filled = ready >= (i + 1) / 3.0 - 0.02
        col = TURQUOISE if filled else (42, 46, 54)
        pygame.draw.rect(screen, WOOD_DARK, (x + i * 11, y, 9, 7))
        pygame.draw.rect(screen, col, (x + i * 11 + 1, y + 1, 7, 5))


# ---------------------------------------------------------------------------
# 4-ROUND PHILOSOPHICAL "BATTLE OF WITS" VS AI FRANCIS BACON (CYBORG ARCHITECT)
# ---------------------------------------------------------------------------
WITS_ROUNDS = [
    {
        "short_title": "ROUND 1/4: ESCAPE VS. GROUNDING",
        "artifact_hint": "Invoking Canaan (Shmittah) & Genesis",
        "bubble": "Shed this clay! Upload the mind and leave this mortal plane behind!",
        "prompt": "Why stay trapped in fragile clay? Upload the mind and escape this decaying plane of existence!",
        "choices": [
            {
                "label": "[1] GROUNDED: 'From dust we came, to dust we return—heal suffering here without fleeing life.'",
                "grounded": True,
                "reply": "You call mortality a gift?! Let my New Atlantis circuits test that conviction!",
                "score": 1,
                "stats": {"humus": 8, "mantle": 10},
                "charter": "R1 (vs AI Francis Bacon): Rejected escaping this plane of existence; grounded tech in care.",
            },
            {
                "label": "[2] ESCAPE: 'You're right—outgrow biology completely and leave the earth behind.'",
                "grounded": False,
                "reply": "Hah! Even clay longs to abandon the soil—yet you surrender your own case!",
                "score": 0,
                "stats": {"ascent": 12, "humus": -12},
                "charter": "R1 (vs AI Francis Bacon): Conceded to detached transhumanist escape.",
            },
            {
                "label": "[3] REFUSE: 'Destroy every tool and freeze humanity in fear of change.'",
                "grounded": False,
                "reply": "Stagnation solves nothing! Fear cannot answer suffering!",
                "score": 0,
                "stats": {"ascent": -10, "mantle": -6},
                "charter": "R1 (vs AI Francis Bacon): Retreated into stagnation instead of responsible craft.",
            },
        ],
    },
    {
        "short_title": "ROUND 2/4: FACTORY OR LIVING KIN?",
        "artifact_hint": "Invoking China (Wu-Wei) & Canada (Cree Kinship)",
        "bubble": "Nature is a giant factory! Strip-mine the peak to fuel our ascent!",
        "prompt": "Unengineered nature is raw waste! Put nature on the rack and turn creation into an engine for ascent!",
        "choices": [
            {
                "label": "[1] FACTORY: 'Treat forests and rivers as fuel until we build orbital domes.'",
                "grounded": False,
                "reply": "Spoken like my true pupil—yet your roots wither beneath your own feet!",
                "score": 0,
                "stats": {"ascent": 10, "humus": -12},
                "charter": "R2 (vs AI Francis Bacon): Defended Baconian factory extraction over limits.",
            },
            {
                "label": "[2] GROUNDED: 'Shmittah rest, Wu-Wei flow & Cree kinship sustain life—never call living earth waste!'",
                "grounded": True,
                "reply": "The Shmittah Hourglass and Jade Fan resonate... Your words shake my furnace!",
                "score": 1,
                "stats": {"humus": 10, "commons": 8},
                "charter": "R2 (vs AI Francis Bacon): Refuted Bacon's factory model with Shmittah, Wu-Wei & Cree Kinship.",
            },
            {
                "label": "[3] ISOLATE: 'Wall off nature forever so humans never touch it again.'",
                "grounded": False,
                "reply": "Walls still sever you from the earth! You cannot hide from reciprocity!",
                "score": 0,
                "stats": {"ascent": -8, "commons": -6},
                "charter": "R2 (vs AI Francis Bacon): Chose rigid isolation over reciprocal stewardship.",
            },
        ],
    },
    {
        "short_title": "ROUND 3/4: CHOSEN FEW OR WHOLE WEB?",
        "artifact_hint": "Invoking India (Ahimsa), Australia (Songlines) & Arabia (Mizan)",
        "bubble": "Pioneers belong in the Dome! Let sacrifice zones absorb the cost!",
        "prompt": "Only pioneers deserve the New Atlantis Dome. Let sacrifice zones below carry the cost of progress!",
        "choices": [
            {
                "label": "[1] GROUNDED: 'Ahimsa, Songlines & Mizan prove harm to one harms the whole—no sacrifice zones!'",
                "grounded": True,
                "reply": "The Lotus Bell, Songline Compass & Astrolabe blaze! My dome's walls are cracking!",
                "score": 1,
                "stats": {"commons": 12, "mantle": 10},
                "charter": "R3 (vs AI Francis Bacon): Upheld Ahimsa, Songlines & Mizan against sacrifice zones.",
            },
            {
                "label": "[2] ELITE: 'Protect the vanguard in the Dome first; let the rest catch up later.'",
                "grounded": False,
                "reply": "Then the smog rises to choke us all! You have surrendered justice!",
                "score": 0,
                "stats": {"commons": -14, "mantle": -10},
                "charter": "R3 (vs AI Francis Bacon): Accepted gated privilege over shared commons.",
            },
            {
                "label": "[3] APATHY: 'Suffering is inevitable—let no one build anything at all.'",
                "grounded": False,
                "reply": "Abandoning the sick is not compassion—it is cowardice!",
                "score": 0,
                "stats": {"ascent": -8, "mantle": -8},
                "charter": "R3 (vs AI Francis Bacon): Refused repair out of apathy.",
            },
        ],
    },
    {
        "short_title": "ROUND 4/4: RIGHT OR RESPONSIBILITY?",
        "artifact_hint": "Invoking Abbey (Avad) — All 7 Artifacts Aligned!",
        "bubble": "Knowledge is power! Why should gods bow to dirt or limits?",
        "prompt": "Knowledge is power! We stand like gods atop the Ladder—why bow to dirt, mortality, or limits?",
        "choices": [
            {
                "label": "[1] RIGHT: 'Power is our birthright—sever the Earth block and ascend alone!'",
                "grounded": False,
                "reply": "Then you choose cold mastery—able to grasp, yet never to touch or feel!",
                "score": 0,
                "stats": {"ascent": 18, "humus": -20, "mantle": -18},
                "charter": "R4 (vs AI Francis Bacon): Claimed technological power as an unchecked right.",
            },
            {
                "label": "[2] FEAR: 'Shatter the Ladder completely—humanity cannot be trusted with fire.'",
                "grounded": False,
                "reply": "Breaking the tools leaves the world in darkness! Fear is not wisdom!",
                "score": 0,
                "stats": {"ascent": -18, "mantle": -10},
                "charter": "R4 (vs AI Francis Bacon): Abandoned technological care out of fear.",
            },
            {
                "label": "[3] GROUNDED: 'Carry the Ladder as responsibility (avad), not escape—for to dust we will return!'",
                "grounded": True,
                "reply": "All 7 Artifacts... anchoring the Spire back into living soil. You win, little clay.",
                "score": 1,
                "stats": {"humus": 14, "mantle": 16, "commons": 10},
                "charter": "R4 (vs AI Francis Bacon): Carried progress as accountable responsibility—bolting the Ladder into humus.",
            },
        ],
    },
]
