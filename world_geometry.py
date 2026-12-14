#!/usr/bin/python3
# coding=utf-8
"""
world_geometry.py (v9) — Surgically Verified 2.5D Physics Geometry for All 8 Regions & 16 Interiors
- Visually audited against 8 collision-overlay grids: ZERO invisible walls on roads, stairs, bridges, or landings!
- Oriented bridges with SOLID side railings (add_bridge_src) so you can never step off into water
- Chests placed ONLY in enemy-guarded lairs/camps, houses, and temples (ALL use lockpicking minigame!)
"""

import math
from rpg_physics import TileType, TileCollisionMap

SRC_W, SRC_H = 1600, 1200
WORLD_SCALE = 1.5
WORLD_W, WORLD_H = int(SRC_W * WORLD_SCALE), int(SRC_H * WORLD_SCALE)  # 2400 x 1800
GRID_COLS, GRID_ROWS = 160, 120
TILE_PX = 15  # 160 * 15 = 2400, 120 * 15 = 1800


def s2w(x, y):
    return x * WORLD_SCALE, y * WORLD_SCALE


def s2w_rect(x0, y0, x1, y1):
    return (
        int(round(x0 * WORLD_SCALE)),
        int(round(y0 * WORLD_SCALE)),
        max(1, int(round((x1 - x0) * WORLD_SCALE))),
        max(1, int(round((y1 - y0) * WORLD_SCALE))),
    )


# ---------------------------------------------------------------------------
# 8 OVERWORLD REGIONS — SURGICALLY AUDITED 1600x1200 GEOMETRY (v9)
# Chests tuple: (src_x, src_y, reward_type, reward_val, label, pins, guarded)
#   ONLY placed inside Boss Lairs & Enemy-Guarded Wilderness Camps!
# ---------------------------------------------------------------------------
WORLD_GEOMETRY = {
    # =========================================================================
    # 1. LAND OF CANAAN (map_canaan.jpg — 1600x1200)
    # =========================================================================
    "canaan": {
        "spawn": (290, 935),
        "save_pos": (1185, 360),
        "town_label": (345, 815),
        "temple_label": (1270, 55),
        "relic_info": {
            "id": "relic_canaan", "name": "Shmittah Hourglass",
            "perk": "Slows enemy battle bullets by 20%",
            "tradition": "Judaism · Shmittah Sabbath Rest (CPB p. 22)",
        },
        "lair": {
            "name": "Cartographer's Ridge Lair",
            "pos": (260, 230),
            "boss_id": "cartographer",
            "key_id": "key_canaan",
            "key_name": "Bronze Boundary Key",
            "key_col": (224, 168, 72),
        },
        "guardian": {
            "name": "Shmittah Gate Guardian",
            "pos": (1325, 428),
            "trial": "key",
            "key_id": "key_canaan",
            "key_name": "Bronze Boundary Key",
            "lair_hint": "The Iron Cartographer seized the Bronze Boundary Key in the northwest ridge lair. Defeat or convince them, then bring the key here!",
        },
        "wild_enemies": [(745, 490), (960, 1020)],
        # ONLY enemy-guarded chests outdoors! (Boss Lair Relic Chest + Guarded Wilderness Supply Chest)
        "chests": [
            (225, 215, "relic", 1, "Canaan Shmittah Relic (+55 Essence & +2 Figs)", 4, True),
            (995, 1030, "heals", 2, "+2 Guarded Highland Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Outer dense forest borders (road gates open N, S, E)
            (0, 0, 748, 128), (840, 0, 1600, 128),
            (0, 0, 118, 575), (0, 650, 118, 1200),
            (1485, 0, 1600, 565), (1485, 650, 1600, 1200),
            (0, 1125, 758, 1200), (842, 1125, 1600, 1200),
            # Northern upper cliff ridge
            (120, 128, 742, 190), (848, 128, 1018, 190),
            # Western ridge cliff faces (stairs cut cleanly at y=430..490 & y=700..760)
            (118, 442, 165, 478), (222, 442, 305, 478),
            (118, 712, 165, 750), (222, 712, 355, 750),
            # Central lake north & west cliff rims — OPEN at y=605..705 for West Bridge path! (Screenshot 3 fix!)
            (255, 280, 610, 334), (670, 280, 912, 334),
            (255, 325, 308, 545), (308, 515, 398, 565), (355, 558, 396, 602),
            # East-central lake bluff cliff — STRICTLY right of open path! (Screenshot 2 fix!)
            (938, 325, 986, 400), (938, 470, 988, 518),
            (960, 485, 1232, 532), (1178, 520, 1240, 765),
            # East road cliffs (stairs cut cleanly at x=1326..1390, y=698..855 — ZERO mid-stair wall!)
            (1240, 708, 1326, 752), (1390, 708, 1485, 752),
            (1240, 812, 1326, 852), (1390, 812, 1485, 852),
            # South-central rocky bluff above south road (trimmed off beach)
            (902, 900, 1078, 980),
            # Temple plateau retaining cliffs (ONLY enterable via South & West stairs!)
            (1012, 128, 1480, 158), (1012, 155, 1052, 208), (1012, 276, 1052, 425),
            (1448, 155, 1480, 425), (1045, 400, 1298, 434), (1366, 400, 1455, 434),
            # Temple building solid base (top-right)
            (1140, 105, 1248, 188), (1282, 90, 1435, 182),
            # 10 Village cottage footprints (snug to actual cottages)
            (190, 822, 262, 876), (344, 840, 418, 906), (428, 872, 495, 926),
            (144, 920, 240, 982), (298, 928, 376, 986), (386, 928, 452, 986),
            (498, 928, 568, 986), (138, 1018, 200, 1082), (268, 1030, 388, 1094),
            (462, 1038, 536, 1100),
            # Village eastern terrace cliff rim (stopped above south street y=978!)
            (580, 872, 616, 976),
        ],
        "solid_polys": [],
        "stairs": [
            (1298, 385, 1366, 450),  # Grand temple front stairs
            (1000, 208, 1060, 276),  # Temple west stairs
            (610, 272, 670, 342),    # North lake stairs
            (165, 430, 222, 490),    # West ridge north stairs
            (165, 700, 222, 760),    # West ridge south stairs
            (932, 400, 992, 470),    # East lake bluff stairs
            (1326, 698, 1390, 860),  # Far-east road stairs (single unbroken ramp!)
        ],
        "bridges": [
            (402, 668, 486, 668, 16, 12),
            (504, 560, 504, 646, 15, 12),
            (730, 492, 822, 492, 16, 12),
            (953, 558, 953, 662, 15, 12),
            (764, 793, 868, 793, 16, 12),
        ],
        "walk_overrides": [
            (748, 0, 840, 275), (758, 1015, 842, 1200),
            (0, 575, 230, 650), (1375, 565, 1600, 650),
            (180, 195, 1005, 255), (1055, 250, 1442, 395),
            (1318, 182, 1402, 270),
            (320, 612, 400, 702),    # Guaranteed wide-open West Bridge approach!
            (890, 395, 940, 475),    # Guaranteed wide-open East Bluff Stair approach!
        ],
        "overheads": [],
        "doors": [
            {"id": "canaan_h1",  "kind": "house",  "style": "swing_wood",  "label": "Olive Terrace Cottage", "rect": (204, 856, 224, 882), "exit": (214, 892)},
            {"id": "canaan_h2",  "kind": "house",  "style": "swing_wood",  "label": "Olive Press Hall",      "rect": (365, 884, 386, 912), "exit": (375, 922)},
            {"id": "canaan_h3",  "kind": "house",  "style": "swing_wood",  "label": "Terrace Bakery",        "rect": (446, 904, 466, 930), "exit": (456, 940)},
            {"id": "canaan_h4",  "kind": "house",  "style": "swing_wood",  "label": "Potter's Workshop",     "rect": (177, 962, 198, 988), "exit": (187, 998)},
            {"id": "canaan_h5",  "kind": "house",  "style": "swing_wood",  "label": "Scribe's House",        "rect": (318, 966, 338, 992), "exit": (328, 1002)},
            {"id": "canaan_h6",  "kind": "house",  "style": "swing_wood",  "label": "Cistern Mason's Home",  "rect": (398, 968, 418, 994), "exit": (408, 1004)},
            {"id": "canaan_h7",  "kind": "house",  "style": "swing_wood",  "label": "Shepherd's Cottage",    "rect": (540, 960, 560, 988), "exit": (550, 998)},
            {"id": "canaan_h8",  "kind": "house",  "style": "swing_wood",  "label": "South Gate House",      "rect": (172, 1058, 192, 1086), "exit": (182, 1096)},
            {"id": "canaan_h9",  "kind": "house",  "style": "swing_wood",  "label": "Herb Weaver's Home",    "rect": (304, 1068, 326, 1096), "exit": (315, 1106)},
            {"id": "canaan_h10", "kind": "house",  "style": "swing_wood",  "label": "Caravan Rest House",    "rect": (480, 1076, 502, 1104), "exit": (491, 1114)},
            {"id": "canaan_temple", "kind": "temple", "style": "temple_gate", "label": "Shmittah Sanctuary", "rect": (1338, 122, 1380, 174), "exit": (1359, 195)},
        ],
        "portals": [
            {"edge": "N", "rect": (748, 0, 840, 26),     "target": "canada", "spawn": (660, 1135), "label": "^ Canadian Boreal"},
            {"edge": "S", "rect": (758, 1174, 842, 1200),"target": "india",  "spawn": (385, 65),   "label": "v Ancient India"},
            {"edge": "E", "rect": (1574, 565, 1600, 650),"target": "china",  "spawn": (70, 1028),  "label": "Ancient China ->"},
        ],
        "waterfalls": [
            (400, 304, 30, 40, "waterfall"),
        ],
        "fx": [],
    },

    # =========================================================================
    # 2. ANCIENT INDIA (map_india.jpg — 1600x1200)
    # =========================================================================
    "india": {
        "spawn": (385, 255),
        "save_pos": (1110, 960),
        "town_label": (395, 76),
        "temple_label": (1310, 505),
        "relic_info": {
            "id": "relic_india", "name": "Lotus Bell of Ahimsa",
            "perk": "TALK in battle heals +3 HP per turn",
            "tradition": "Hinduism & Buddhism · Ahimsa & Samsara",
        },
        "lair": {
            "name": "Monsoon Waterfall Lair",
            "pos": (1110, 175),
            "boss_id": "behemoth",
            "key_id": "key_india",
            "key_name": "Lotus Furnace Key",
            "key_col": (245, 138, 62),
        },
        "guardian": {
            "name": "Ahimsa Gate Keeper",
            "pos": (875, 1035),
            "trial": "lockpick",
            "pins": 3,
            "label": "Lotus Seal Gate (3-Pin Lock)",
            "lair_hint": "Attune the 3-Pin Lotus Seal to enter the Temple of Ahimsa—and visit the Extraction Behemoth at the northeast waterfall ridge!",
        },
        "wild_enemies": [(290, 1020), (1035, 310)],
        "chests": [
            (1165, 128, "relic", 1, "India Ahimsa Relic (+55 Essence & +2 Figs)", 4, True),
            (325, 1035, "heals", 2, "+2 Guarded Monsoon Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Dense jungle border
            (0, 0, 335, 95), (430, 0, 1600, 95),
            (0, 0, 88, 535), (0, 628, 88, 1200),
            (1525, 0, 1600, 1200),
            (0, 1135, 335, 1200), (435, 1135, 1600, 1200),
            # NE waterfall cliff ridge (trimmed tightly to brown rock wall, leaving dirt path wide open!)
            (775, 162, 948, 240), (1042, 180, 1228, 250), (1355, 200, 1520, 275),
            (848, 346, 1212, 412), (1312, 332, 1525, 396),
            # 7 Terracotta Village houses (snug footprints, clean alleys)
            (124, 128, 250, 230), (432, 116, 558, 202), (628, 130, 745, 220),
            (94, 320, 196, 432), (482, 308, 600, 410), (664, 358, 784, 488),
            (314, 464, 426, 560), (450, 462, 578, 558),
            # Central Village Banyan Tree Trunk & Orange Village Shrine
            (396, 330, 462, 400), (310, 322, 376, 410),
            # Major standalone jungle tree trunks
            (118, 618, 192, 692), (568, 870, 642, 952), (1122, 128, 1206, 206),
            # Temple of Ahimsa raised stone terrace walls
            (792, 912, 875, 1018), (972, 1025, 1278, 1142),
            (1205, 538, 1466, 742), (982, 908, 1136, 1026), (1356, 818, 1446, 920),
            # Torana archway pillars
            (886, 828, 916, 888), (948, 800, 976, 855),
            (884, 965, 916, 1015), (955, 935, 984, 985),
        ],
        "solid_polys": [
            [(786, 918), (885, 1028), (860, 1055), (768, 945)],
            [(974, 1045), (1265, 1152), (1492, 985), (1468, 956), (1250, 1108), (988, 1016)],
        ],
        "stairs": [
            (948, 152, 1042, 260),
            (875, 995, 972, 1098),
            (1135, 765, 1242, 868),
            (1392, 982, 1485, 1085),
        ],
        "bridges": [
            (254, 745, 254, 952, 25, 10),
            (695, 592, 886, 702, 25, 10),
            (1210, 294, 1324, 282, 22, 10),
        ],
        "walk_overrides": [
            (335, 0, 430, 165), (335, 1030, 435, 1200), (0, 535, 150, 628),
            (916, 815, 954, 1052), (1165, 748, 1355, 995),
        ],
        "overheads": [
            ("india_torana1", 878, 728, 984, 830, 876),
            ("india_torana2", 876, 892, 978, 972, 1006),
        ],
        "doors": [
            {"id": "india_h1", "kind": "house", "style": "swing_wood", "label": "Banyan Cottage",        "rect": (200, 200, 224, 232), "exit": (212, 248)},
            {"id": "india_h2", "kind": "house", "style": "swing_wood", "label": "Lotus Weaver's Home",   "rect": (480, 172, 504, 204), "exit": (492, 218)},
            {"id": "india_h3", "kind": "house", "style": "swing_wood", "label": "Spice Merchant's Hall", "rect": (654, 192, 678, 222), "exit": (666, 238)},
            {"id": "india_h4", "kind": "house", "style": "swing_wood", "label": "Western Grove House",   "rect": (128, 400, 154, 434), "exit": (141, 448)},
            {"id": "india_h5", "kind": "house", "style": "swing_wood", "label": "Banyan Herb Hall",      "rect": (522, 372, 550, 406), "exit": (536, 422)},
            {"id": "india_h6", "kind": "house", "style": "swing_wood", "label": "Ayurvedic Clinic",      "rect": (342, 526, 368, 560), "exit": (355, 575)},
            {"id": "india_h7", "kind": "house", "style": "swing_wood", "label": "Village Healer's Home", "rect": (486, 520, 512, 556), "exit": (499, 572)},
            {"id": "india_temple", "kind": "temple", "style": "temple_gate", "label": "Temple of Ahimsa","rect": (1292, 700, 1340, 754), "exit": (1316, 775)},
        ],
        "portals": [
            {"edge": "N", "rect": (335, 0, 430, 26),     "target": "canaan",    "spawn": (800, 1130), "label": "^ Land of Canaan"},
            {"edge": "S", "rect": (335, 1174, 435, 1200),"target": "australia", "spawn": (245, 70),   "label": "v Aboriginal Australia"},
            {"edge": "W", "rect": (0, 535, 26, 628),     "target": "australia", "spawn": (1520, 600), "label": "<- Australia Coast"},
        ],
        "waterfalls": [
            (1306, 128, 44, 96, "waterfall"),
            (1222, 308, 68, 86, "waterfall"),
            (46, 706, 44, 88, "waterfall"),
        ],
        "fx": [],
    },

    # =========================================================================
    # 3. ANCIENT CHINA (map_china.jpg — 1600x1200)
    # =========================================================================
    "china": {
        "spawn": (1275, 780),
        "save_pos": (525, 365),
        "town_label": (1290, 525),
        "temple_label": (285, 50),
        "relic_info": {
            "id": "relic_china", "name": "Jade Wu-Wei Fan",
            "perk": "Reduces [E] Dash cooldown by 40%",
            "tradition": "Taoism & Confucianism · Wu-Wei & Chi",
        },
        "lair": {
            "name": "Bamboo Ravine Lair",
            "pos": (1325, 195),
            "boss_id": "behemoth",
            "key_id": "key_china",
            "key_name": "Iron Furnace Key",
            "key_col": (245, 138, 62),
        },
        "guardian": {
            "name": "Shan Shui Archway Monk",
            "pos": (460, 455),
            "trial": "key",
            "key_id": "key_china",
            "key_name": "Iron Furnace Key",
            "lair_hint": "The Extraction Behemoth holds the Iron Furnace Key in the northern bamboo ravine trail. Beat or convince it, then bring the key here!",
        },
        "wild_enemies": [(1195, 370), (350, 955)],
        "chests": [
            (1310, 140, "relic", 1, "China Wu-Wei Relic (+55 Essence & +2 Figs)", 4, True),
            (1165, 345, "heals", 2, "+2 Guarded Bamboo Figs & +35 Essence", 3, True),
        ],
        "solids": [
            (0, 0, 1285, 70), (1375, 0, 1600, 70),
            (0, 0, 48, 985), (0, 1068, 48, 1200),
            (1558, 0, 1600, 315), (1558, 405, 1600, 1200),
            (0, 1155, 1268, 1200), (1362, 1155, 1600, 1200),
            (135, 75, 485, 272), (38, 255, 198, 385),
            (358, 315, 392, 395), (475, 275, 508, 348),
            (1062, 1086, 1265, 1126), (1358, 1106, 1560, 1140),
            (964, 748, 1086, 820), (1066, 888, 1188, 972),
            (1456, 872, 1546, 956), (1396, 984, 1528, 1074),
        ],
        "solid_polys": [
            # Continuous Pagoda sheer rock cliff walls (impossible to walk up cliffs!)
            [(0, 385), (395, 442), (395, 492), (0, 465)],
            [(532, 325), (618, 325), (628, 520), (636, 588), (585, 650), (542, 695), (538, 785), (484, 785), (484, 670), (558, 578), (588, 515), (552, 412)],
            [(188, 540), (355, 540), (345, 622), (188, 622)],
            [(192, 682), (326, 682), (322, 765), (192, 765)],
            # Exact angled polygons for diagonal village houses (zero street invisible walls!)
            [(1100, 610), (1216, 540), (1256, 586), (1250, 646), (1142, 668)],
            [(1110, 742), (1208, 678), (1252, 718), (1250, 774), (1152, 796)],
            [(1324, 772), (1436, 834), (1418, 916), (1358, 918), (1266, 858), (1278, 818)],
            [(1384, 616), (1492, 668), (1462, 728), (1362, 694), (1362, 646)],
            [(1472, 692), (1580, 738), (1565, 792), (1462, 766), (1458, 720)],
            [(950, 948), (1070, 1004), (1055, 1064), (942, 1028)],
        ],
        "stairs": [
            (402, 372, 546, 520),
            (352, 534, 492, 678),
            (324, 678, 468, 820),
        ],
        "bridges": [
            (788, 368, 1088, 368, 26, 10),
            (646, 868, 950, 868, 26, 10),
            (1272, 458, 1304, 544, 26, 10),
            (295, 978, 418, 926, 22, 10),
        ],
        "walk_overrides": [
            (1285, 0, 1375, 185), (1266, 1065, 1360, 1200),
            (0, 985, 220, 1068), (1425, 315, 1600, 405),
            (394, 285, 472, 415), (220, 272, 495, 365),
            (750, 345, 845, 412), (1035, 345, 1135, 412),
            (615, 848, 705, 912), (898, 848, 995, 912),
            (1250, 720, 1318, 815),
        ],
        "overheads": [
            ("china_paifang", 350, 224, 514, 336, 376),
            ("china_sgate",   1256, 1018, 1368, 1102, 1134),
            ("china_bridge1", 804, 272, 1074, 348, 384),
            ("china_bridge2", 658, 774, 938, 852, 888),
        ],
        "doors": [
            {"id": "china_h1", "kind": "house", "style": "slide_shoji", "label": "Bamboo Tea House",     "rect": (1185, 626, 1212, 656), "exit": (1198, 670)},
            {"id": "china_h2", "kind": "house", "style": "slide_shoji", "label": "East Orchard House",   "rect": (1402, 690, 1430, 722), "exit": (1416, 738)},
            {"id": "china_h3", "kind": "house", "style": "slide_shoji", "label": "Bamboo Craftsman",     "rect": (1522, 740, 1550, 772), "exit": (1536, 788)},
            {"id": "china_h4", "kind": "house", "style": "slide_shoji", "label": "Ink Maker's Home",     "rect": (1192, 754, 1218, 784), "exit": (1205, 798)},
            {"id": "china_h5", "kind": "house", "style": "slide_shoji", "label": "Lantern Shop",         "rect": (1018, 786, 1044, 818), "exit": (1031, 834)},
            {"id": "china_h6", "kind": "house", "style": "slide_shoji", "label": "Calligrapher's Studio","rect": (1320, 870, 1348, 904), "exit": (1334, 920)},
            {"id": "china_h7", "kind": "house", "style": "slide_shoji", "label": "Silk Weaver's Home",   "rect": (1112, 944, 1138, 976), "exit": (1125, 992)},
            {"id": "china_h8", "kind": "house", "style": "slide_shoji", "label": "South Gate Lodge",     "rect": (1470, 1044, 1498, 1076), "exit": (1484, 1090)},
            {"id": "china_temple", "kind": "temple", "style": "slide_shoji", "label": "Shan Shui Pavilion", "rect": (268, 242, 312, 286), "exit": (290, 304)},
        ],
        "portals": [
            {"edge": "W", "rect": (0, 985, 26, 1068),     "target": "canaan",       "spawn": (1520, 608), "label": "<- Land of Canaan"},
            {"edge": "N", "rect": (1285, 0, 1375, 26),    "target": "canada",       "spawn": (815, 70),   "label": "^ Canadian Boreal"},
            {"edge": "S", "rect": (1268, 1174, 1362, 1200),"target": "australia",   "spawn": (245, 70),   "label": "v Aboriginal Australia"},
            {"edge": "E", "rect": (1574, 315, 1600, 405), "target": "christianity", "spawn": (65, 1050),  "label": "Abbey Courtyard ->"},
        ],
        "waterfalls": [
            (66, 72, 54, 152, "waterfall"),
            (92, 448, 48, 106, "waterfall"),
            (158, 566, 46, 112, "waterfall"),
            (166, 686, 60, 118, "waterfall"),
            (480, 1085, 72, 82, "waterfall"),
        ],
        "fx": [
            ("waterwheel", 955, 1018, 32),
        ],
    },

    # =========================================================================
    # 4. CANADIAN BOREAL (map_canada.jpg — 1600x1200)
    # =========================================================================
    "canada": {
        "spawn": (795, 705),
        "save_pos": (325, 610),
        "town_label": (870, 310),
        "temple_label": (235, 190),
        "relic_info": {
            "id": "relic_canada", "name": "Cree Reciprocity Charm",
            "perk": "+30% Essence from calming enemies & briars",
            "tradition": "Mistassini Cree · Kinship & Reciprocity (CPB p. 7)",
        },
        "lair": {
            "name": "Glacial Crossing Lair",
            "pos": (1465, 265),
            "boss_id": "cartographer",
            "key_id": "key_canada",
            "key_name": "Cedar Kinship Key",
            "key_col": (122, 212, 132),
        },
        "guardian": {
            "name": "Cree Lodge Guardian",
            "pos": (225, 650),
            "trial": "riddle",
            "riddle_id": "canada",
            "lair_hint": "Answer the Cree Kinship Riddle to enter the Lodge—and visit the Iron Cartographer across the eastern river bridge!",
        },
        "wild_enemies": [(795, 100), (1465, 920)],
        "chests": [
            (1475, 215, "relic", 1, "Cree Kinship Relic (+55 Essence & +2 Figs)", 4, True),
            (1455, 975, "heals", 2, "+2 Guarded Spruce Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Outer pine forest walls
            (0, 0, 750, 75), (850, 0, 1600, 75),
            (0, 0, 68, 1200),
            (1542, 0, 1600, 385), (1542, 480, 1600, 1200),
            (0, 1132, 600, 1200), (725, 1132, 1600, 1200),
            # Western Rocky Bluff Cliff Walls (trimmed off upper pine grass!)
            (0, 692, 166, 842), (284, 692, 474, 838),
            (0, 888, 355, 1045), (418, 415, 476, 825),
            # Lodge of the Stag footprint
            (52, 226, 408, 516),
            # 6 Log cabins (inset top 12px off back trails!) + central campfire
            (635, 374, 785, 520), (888, 336, 1030, 476),
            (545, 526, 685, 668), (1048, 514, 1208, 656),
            (625, 716, 780, 846), (900, 726, 1065, 862),
            (832, 576, 916, 656),
        ],
        "solid_polys": [
            [(468, 828), (562, 972), (516, 1016), (420, 868)],
        ],
        "stairs": [
            (162, 675, 285, 848),
            (350, 828, 535, 1038),
        ],
        "bridges": [
            (796, 125, 796, 310, 32, 16),
            (1235, 418, 1455, 418, 32, 16),
            (1235, 772, 1455, 772, 32, 16),
        ],
        "walk_overrides": [
            (750, 0, 850, 140), (600, 1045, 725, 1200), (1440, 385, 1600, 480),
            (145, 522, 395, 688),
        ],
        "overheads": [],
        "doors": [
            {"id": "canada_h1", "kind": "house", "style": "swing_wood", "label": "North Pine Cabin",      "rect": (740, 488, 768, 522), "exit": (754, 536)},
            {"id": "canada_h2", "kind": "house", "style": "swing_wood", "label": "Watershed Hall",        "rect": (966, 434, 994, 470), "exit": (980, 484)},
            {"id": "canada_h3", "kind": "house", "style": "swing_wood", "label": "West Timber Cabin",     "rect": (606, 632, 634, 668), "exit": (620, 682)},
            {"id": "canada_h4", "kind": "house", "style": "swing_wood", "label": "River Fisher's Cabin",  "rect": (1122, 616, 1152, 650), "exit": (1137, 664)},
            {"id": "canada_h5", "kind": "house", "style": "swing_wood", "label": "Snowshoe Maker's Home", "rect": (726, 790, 756, 826), "exit": (741, 842)},
            {"id": "canada_h6", "kind": "house", "style": "swing_wood", "label": "Canoe Maker's Cabin",   "rect": (968, 822, 998, 858), "exit": (983, 874)},
            {"id": "canada_temple", "kind": "temple", "style": "temple_gate", "label": "Lodge of the Stag", "rect": (214, 474, 266, 526), "exit": (240, 546)},
        ],
        "portals": [
            {"edge": "N", "rect": (750, 0, 850, 26),     "target": "china",        "spawn": (1330, 68),   "label": "^ Ancient China"},
            {"edge": "S", "rect": (600, 1174, 725, 1200),"target": "canaan",       "spawn": (795, 68),    "label": "v Land of Canaan"},
            {"edge": "E", "rect": (1574, 385, 1600, 480),"target": "christianity", "spawn": (195, 68),    "label": "Abbey Courtyard ->"},
        ],
        "waterfalls": [
            (282, 58, 128, 92, "rapids"),
        ],
        "fx": [
            ("campfire", 874, 616, 20),
        ],
    },

    # =========================================================================
    # 5. ABORIGINAL AUSTRALIA (map_australia.jpg — 1600x1200)
    # =========================================================================
    "australia": {
        "spawn": (1150, 245),
        "save_pos": (460, 1045),
        "town_label": (1185, 35),
        "temple_label": (300, 705),
        "relic_info": {
            "id": "relic_australia", "name": "Songline Compass",
            "perk": "Widens lockpicking hit rings by +25%",
            "tradition": "Aboriginal Dreaming · Songlines & Country (CPB p. 34)",
        },
        "lair": {
            "name": "Red Canyon Lair",
            "pos": (225, 290),
            "boss_id": "behemoth",
            "key_id": "key_australia",
            "key_name": "Ochre Songline Key",
            "key_col": (240, 152, 74),
        },
        "guardian": {
            "name": "Songline Cavern Elder",
            "pos": (298, 1020),
            "trial": "lockpick",
            "pins": 4,
            "label": "Songline Ochre Seal (4-Pin Lock)",
            "lair_hint": "Attune the 4-Pin Songline Seal to enter the Cavern Sanctuary—and watch for the Extraction Behemoth in the northwest canyon!",
        },
        "wild_enemies": [(970, 1015), (610, 710)],
        "chests": [
            (230, 225, "relic", 1, "Dreaming Songline Relic (+55 Essence & +2 Figs)", 4, True),
            (635, 745, "heals", 2, "+2 Guarded Bush Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Outer canyon borders
            (0, 0, 195, 65), (295, 0, 1600, 50),
            (0, 0, 48, 445), (0, 535, 48, 1200),
            (1552, 0, 1600, 555), (1552, 655, 1600, 1200),
            (0, 1148, 245, 1200), (355, 1148, 1600, 1200),
            # North canyon mesas (trimmed off dirt trail!)
            (625, 0, 902, 196),
            # Far-SE canyon cliffs
            (1478, 725, 1600, 1012),
            # 5 Bark camp huts + 2 campfires
            (908, 140, 1030, 230), (984, 56, 1106, 146), (1144, 22, 1256, 104),
            (1302, 38, 1418, 126), (1386, 102, 1508, 194),
            (1098, 176, 1144, 214), (1274, 162, 1320, 200),
        ],
        "solid_polys": [
            # Snug West-Central Mesa & Cliff Rim (leaves curving dirt road 100% open!)
            [(345, 258), (540, 258), (558, 520), (545, 598), (390, 545), (342, 465)],
            # Snug Songline Cavern West & East Cliff Walls (trimmed off sandy path!)
            [(30, 745), (242, 722), (242, 1055), (30, 1055)],
            [(356, 725), (495, 745), (620, 845), (618, 1048), (356, 1055)],
            # East-Central Red Canyon Mesa & Sheer Cliff Face
            [(855, 622), (955, 595), (1135, 555), (1255, 610), (1278, 868), (1185, 922), (985, 905), (905, 795), (842, 712)],
        ],
        "stairs": [
            (555, 522, 665, 628),
            (230, 895, 365, 1065),
        ],
        "bridges": [
            (646, 362, 812, 318, 24, 10),
            (748, 580, 918, 594, 28, 10),
            (900, 998, 1035, 998, 24, 10),
        ],
        "walk_overrides": [
            (195, 0, 295, 145), (245, 1060, 355, 1200),
            (0, 445, 140, 535), (1440, 555, 1600, 655),
            (245, 795, 352, 1065),
        ],
        "overheads": [
            ("australia_cave", 236, 718, 362, 816, 852),
        ],
        "doors": [
            {"id": "australia_h1", "kind": "house", "style": "curtain", "label": "Wayfinder's Camp",    "rect": (982, 182, 1010, 218), "exit": (996, 236)},
            {"id": "australia_h2", "kind": "house", "style": "curtain", "label": "Red Ochre Shelter",   "rect": (1056, 98, 1084, 134), "exit": (1070, 154)},
            {"id": "australia_h3", "kind": "house", "style": "curtain", "label": "Elder's Bark Hut",    "rect": (1190, 64, 1218, 98),  "exit": (1204, 118)},
            {"id": "australia_h4", "kind": "house", "style": "curtain", "label": "Songline Weaver Hut", "rect": (1320, 80, 1348, 114), "exit": (1334, 134)},
            {"id": "australia_h5", "kind": "house", "style": "curtain", "label": "Billabong Shelter",   "rect": (1408, 142, 1436, 178),"exit": (1422, 198)},
            {"id": "australia_temple", "kind": "temple", "style": "cavern", "label": "Songline Sanctuary", "rect": (268, 782, 326, 856), "exit": (297, 885)},
        ],
        "portals": [
            {"edge": "N", "rect": (195, 0, 295, 26),     "target": "china",  "spawn": (1315, 1125), "label": "^ Ancient China"},
            {"edge": "W", "rect": (0, 445, 26, 535),     "target": "india",  "spawn": (385, 1125),  "label": "<- Ancient India"},
            {"edge": "S", "rect": (245, 1174, 355, 1200),"target": "india",  "spawn": (70, 580),    "label": "v India Trail"},
            {"edge": "E", "rect": (1574, 555, 1600, 655),"target": "arabia", "spawn": (1280, 1125), "label": "Deserts of Arabia ->"},
        ],
        "waterfalls": [],
        "fx": [
            ("campfire", 1122, 194, 16),
            ("campfire", 1296, 180, 16),
            ("campfire", 190, 1086, 14),
            ("campfire", 442, 956, 14),
        ],
    },

    # =========================================================================
    # 6. DESERTS OF ARABIA (map_arabia.jpg — 1600x1200)
    # =========================================================================
    "arabia": {
        "spawn": (1285, 795),
        "save_pos": (465, 520),
        "town_label": (1265, 480),
        "temple_label": (300, 35),
        "relic_info": {
            "id": "relic_arabia", "name": "Astrolabe of Mizan",
            "perk": "+1 Passive Shield against all enemy attacks",
            "tradition": "Islam · Khalifa (Stewardship) & Mizan (Balance)",
        },
        "lair": {
            "name": "Dune Expanse Lair",
            "pos": (775, 175),
            "boss_id": "cartographer",
            "key_id": "key_arabia",
            "key_name": "Starlit Mizan Key",
            "key_col": (92, 225, 230),
        },
        "guardian": {
            "name": "Mizan Sanctuary Imam",
            "pos": (285, 535),
            "trial": "riddle",
            "riddle_id": "arabia",
            "lair_hint": "Answer the Mizan & Khalifa Riddle to enter the Sanctuary—and visit the Iron Cartographer in the northern dunes!",
        },
        "wild_enemies": [(215, 740), (430, 1060)],
        "chests": [
            (745, 115, "relic", 1, "Arabia Mizan Relic (+55 Essence & +2 Figs)", 4, True),
            (185, 710, "heals", 2, "+2 Guarded Oasis Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Map perimeter borders
            (0, 0, 1025, 45), (1135, 0, 1600, 45),
            (0, 0, 42, 1200), (1562, 0, 1600, 1200),
            (0, 1158, 1220, 1200), (1340, 1158, 1600, 1200),
            # Mosque plateau cliffs (east side trimmed off sand road!)
            (38, 535, 245, 616), (335, 535, 595, 612),
            (565, 75, 622, 282), (562, 392, 612, 588),
            (38, 45, 615, 110), (38, 105, 98, 588),
            # Mosque main building base
            (100, 88, 575, 315),
            # Outer courtyard stone walls (center arch x=260..310 open!)
            (115, 428, 258, 505), (312, 428, 495, 505),
            # 8 Mudbrick Bazaar houses (top of NE house trimmed off road!)
            (1134, 512, 1276, 614), (1022, 608, 1140, 714),
            (1344, 534, 1486, 632), (1464, 632, 1560, 726),
            (1022, 792, 1134, 890), (1460, 756, 1560, 844),
            (1034, 946, 1234, 1016), (1364, 898, 1530, 960),
        ],
        "solid_polys": [],
        "stairs": [
            (242, 522, 338, 638),
            (562, 280, 658, 392),
        ],
        "bridges": [
            (1288, 162, 1402, 232, 26, 10),
            (885, 444, 1060, 444, 28, 10),
            (830, 766, 992, 766, 28, 10),
            (630, 868, 630, 992, 28, 10),
            (134, 1006, 234, 1074, 24, 10),
        ],
        "walk_overrides": [
            (1025, 0, 1135, 130), (1220, 1045, 1340, 1200),
            (260, 315, 310, 535), (130, 330, 560, 426),
        ],
        "overheads": [
            ("arabia_arch", 246, 396, 324, 474, 502),
        ],
        "doors": [
            {"id": "arabia_h1", "kind": "house", "style": "curtain", "label": "Oasis Spice House",  "rect": (1182, 582, 1212, 618), "exit": (1197, 634)},
            {"id": "arabia_h2", "kind": "house", "style": "curtain", "label": "Silk Bazaar Home",   "rect": (1072, 682, 1102, 718), "exit": (1087, 734)},
            {"id": "arabia_h3", "kind": "house", "style": "curtain", "label": "Caravan Rest Hall",  "rect": (1360, 602, 1388, 636), "exit": (1374, 652)},
            {"id": "arabia_h4", "kind": "house", "style": "curtain", "label": "Lantern Workshop",   "rect": (1482, 700, 1510, 730), "exit": (1440, 742)},
            {"id": "arabia_h5", "kind": "house", "style": "curtain", "label": "Mosaic Workshop",    "rect": (1060, 864, 1090, 896), "exit": (1075, 918)},
            {"id": "arabia_h6", "kind": "house", "style": "curtain", "label": "Date Merchant Home", "rect": (1488, 818, 1518, 848), "exit": (1440, 868)},
            {"id": "arabia_h7", "kind": "house", "style": "curtain", "label": "Astrolabe Workshop", "rect": (1104, 984, 1134, 1018), "exit": (1119, 1034)},
            {"id": "arabia_h8", "kind": "house", "style": "curtain", "label": "Mint Tea House",     "rect": (1472, 938, 1502, 972), "exit": (1487, 988)},
            {"id": "arabia_temple", "kind": "temple", "style": "temple_gate", "label": "Sanctuary of Mizan", "rect": (262, 268, 308, 326), "exit": (285, 348)},
        ],
        "portals": [
            {"edge": "N", "rect": (1025, 0, 1135, 26),     "target": "christianity", "spawn": (726, 1125), "label": "^ Abbey Courtyard"},
            {"edge": "S", "rect": (1220, 1174, 1340, 1200),"target": "australia",    "spawn": (1520, 600), "label": "v Aboriginal Australia"},
        ],
        "waterfalls": [],
        "fx": [],
    },

    # =========================================================================
    # 7. ABBEY COURTYARD (map_christianity.jpg — 1600x1200)
    # =========================================================================
    "christianity": {
        "spawn": (726, 985),
        "save_pos": (545, 585),
        "town_label": (726, 800),
        "temple_label": (726, 35),
        "relic_info": {
            "id": "relic_christianity", "name": "Franciscan Avad Seed",
            "perk": "+6 Max HP & gentle outdoor HP regeneration",
            "tradition": "Christianity · Franciscan Avad vs. Bacon (CPB p. 25)",
        },
        "lair": {
            "name": "Eastern Orchard Outskirts Lair",
            "pos": (1450, 325),
            "boss_id": "behemoth",
            "key_id": "key_abbey",
            "key_name": "Cloister Abbey Key",
            "key_col": (245, 212, 86),
        },
        "guardian": {
            "name": "Brother Francis Gatekeeper",
            "pos": (726, 610),
            "trial": "lockpick",
            "pins": 4,
            "label": "Cloister Iron Gate (4-Pin Lock)",
            "lair_hint": "Unlock the 4-Pin Cloister Gate to enter the Franciscan Abbey—and explore the open Cloister Garden through the stone archway on the right!",
        },
        "wild_enemies": [(210, 275), (1410, 955)],
        "chests": [
            (1435, 268, "relic", 1, "Franciscan Avad Relic (+55 Essence & +2 Figs)", 4, True),
            (255, 315, "heals", 2, "+2 Guarded Orchard Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Outer borders
            (0, 0, 150, 65), (250, 0, 1600, 65),
            (0, 0, 42, 1005), (0, 1100, 42, 1200),
            (1558, 0, 1600, 335), (1558, 425, 1600, 1010), (1558, 1100, 1600, 1200),
            (0, 1162, 675, 1200), (780, 1162, 1600, 1200),
            # NW & NE cliff hills
            (0, 65, 125, 228), (242, 65, 392, 168), (1328, 65, 1558, 195), (1498, 195, 1600, 335),
            # Franciscan Abbey cathedral building base
            (538, 25, 898, 422),
            # Cloister perimeter walls (center archway x=1030..1085 OPEN!)
            (895, 155, 1245, 248), (1218, 165, 1260, 520), (905, 455, 1028, 525), (1088, 455, 1260, 525),
            (395, 85, 428, 505), (1322, 85, 1358, 515),
            # Abbey terrace retaining wall (trimmed cleanly off west orchard grass!)
            (402, 474, 525, 508), (525, 488, 652, 550), (798, 488, 936, 550), (1122, 488, 1346, 545),
            # Village cottages (split cleanly so grass above left cottage is walkable!)
            (406, 874, 520, 984), (520, 834, 655, 984),
            (784, 804, 936, 954), (960, 868, 1106, 1004),
            (472, 1064, 652, 1166), (790, 1084, 966, 1176),
            # Central village well
            (696, 1004, 756, 1066),
        ],
        "solid_polys": [],
        "stairs": [
            (650, 445, 800, 612),
        ],
        "bridges": [
            (285, 648, 285, 772, 26, 10),
            (726, 738, 726, 852, 32, 10),
            (1410, 582, 1410, 708, 28, 10),
        ],
        "walk_overrides": [
            (150, 0, 250, 165), (675, 1070, 780, 1200),
            (0, 1005, 145, 1100), (1440, 335, 1600, 425), (1440, 1010, 1600, 1100),
            (1030, 445, 1086, 545), (925, 255, 1210, 445),
        ],
        "overheads": [
            ("chr_cloister_arch", 1016, 424, 1100, 500, 524),
        ],
        "doors": [
            {"id": "chr_h1", "kind": "house", "style": "swing_wood", "label": "Cloister Bakery",    "rect": (474, 962, 504, 994), "exit": (489, 1010)},
            {"id": "chr_h2", "kind": "house", "style": "swing_wood", "label": "Village Inn",        "rect": (538, 942, 568, 976), "exit": (553, 994)},
            {"id": "chr_h3", "kind": "house", "style": "swing_wood", "label": "Herbalist Cottage",  "rect": (840, 920, 870, 954), "exit": (855, 972)},
            {"id": "chr_h4", "kind": "house", "style": "swing_wood", "label": "Abbey Guest House",  "rect": (978, 970, 1008, 1004), "exit": (993, 1020)},
            {"id": "christianity_temple", "kind": "temple", "style": "temple_gate", "label": "Franciscan Abbey", "rect": (688, 364, 756, 434), "exit": (722, 456)},
        ],
        "portals": [
            {"edge": "N", "rect": (150, 0, 250, 26),     "target": "canada", "spawn": (1510, 430), "label": "^ Canadian Boreal"},
            {"edge": "W", "rect": (0, 1005, 26, 1100),   "target": "china",  "spawn": (1520, 360), "label": "<- Ancient China"},
            {"edge": "S", "rect": (675, 1174, 780, 1200),"target": "arabia", "spawn": (1080, 68),  "label": "v Deserts of Arabia"},
            {"edge": "E", "rect": (1574, 335, 1600, 425),"target": "spire",  "spawn": (72, 615),   "label": "The Ladder Spire ->"},
            {"edge": "E", "rect": (1574, 1010, 1600, 1100),"target": "spire","spawn": (72, 615),   "label": "The Ladder Spire ->"},
        ],
        "waterfalls": [],
        "fx": [
            ("fountain", 1062, 332, 22),
        ],
    },

    # =========================================================================
    # 8. THE LADDER SPIRE (map_spire.jpg — 1600x1200)
    # =========================================================================
    "spire": {
        "spawn": (348, 615),
        "save_pos": (1115, 755),
        "town_label": (350, 55),
        "temple_label": (1320, 35),
        "relic_info": {
            "id": "relic_spire", "name": "Mantle of Responsibility Seal",
            "perk": "Unlocks the Apex Charter Finale",
            "tradition": "Transhumanism · Responsibility Over Right (CPB p. 36)",
        },
        "lair": {
            "name": "Apex Sovereign's Crystal Lair",
            "pos": (1150, 960),
            "boss_id": "apex_sovereign",
            "key_id": "key_spire",
            "key_name": "Golden Apex Key",
            "key_col": (245, 197, 66),
        },
        "guardian": {
            "name": "Charter Archivist Guardian",
            "pos": (1320, 495),
            "trial": "key",
            "key_id": "key_spire",
            "key_name": "Golden Apex Key",
            "lair_hint": "The Apex Sovereign guards the Golden Apex Key in the southeastern crystal terrace below. Convince or defeat them, then bring the key here!",
        },
        "wild_enemies": [(1045, 305), (1045, 585)],
        "chests": [
            (1190, 975, "relic", 1, "Apex Humus Charter Relic (+55 Essence & +2 Figs)", 4, True),
            (1035, 265, "heals", 2, "+2 Guarded Hydro-Figs & +35 Essence", 3, True),
        ],
        "solids": [
            # Outer borders
            (0, 0, 300, 58), (400, 0, 1600, 58),
            (0, 0, 48, 565), (0, 665, 48, 1200),
            (1558, 0, 1600, 1200),
            (0, 1152, 300, 1200), (400, 1152, 1600, 1200),
            # Central canyon vertical walls bordering the cyan canal
            (662, 0, 748, 255), (662, 365, 748, 535), (662, 685, 748, 925), (662, 1035, 748, 1200),
            (852, 0, 968, 255), (852, 365, 968, 535), (852, 685, 968, 925), (852, 1035, 968, 1200),
            # Western Eco-Dome tier cliffs
            (55, 118, 308, 166), (396, 118, 662, 166),
            (55, 374, 308, 424), (396, 374, 662, 424),
            (55, 684, 308, 734), (396, 684, 662, 734),
            # Eastern Spire tier cliffs — OPEN along the winding stone path x=980..1150! (Major invisible-wall fix!)
            (1152, 462, 1258, 518), (1388, 462, 1558, 518),
            (1158, 628, 1258, 688), (1388, 628, 1558, 688),
            (1085, 816, 1258, 878), (1388, 816, 1558, 878),
            # 3 Glass Bio-Domes + 4 White Station Pods (trimmed cleanly off grey tile walkways!)
            (114, 158, 296, 310), (454, 124, 592, 256),
            (154, 436, 294, 570), (404, 404, 590, 560),
            (110, 704, 292, 862), (500, 784, 636, 926), (62, 916, 194, 1060),
            # Crystal Apex Temple base
            (1102, 72, 1538, 338),
        ],
        "solid_polys": [],
        "stairs": [
            (310, 112, 395, 205),
            (310, 365, 395, 452),
            (310, 675, 395, 765),
            (1260, 440, 1385, 560),
            (1260, 615, 1385, 735),
            (1260, 800, 1385, 925),
        ],
        "bridges": [
            (652, 296, 972, 296, 26, 10),
            (645, 605, 980, 605, 40, 10),
            (652, 972, 972, 972, 26, 10),
        ],
        "walk_overrides": [
            (0, 565, 310, 665), (300, 0, 400, 140), (300, 1055, 400, 1200),
            (1265, 338, 1380, 455),
            (980, 300, 1148, 795),   # Guaranteed wide-open Eastern winding canyon path!
        ],
        "overheads": [],
        "doors": [
            {"id": "spire_h1", "kind": "house", "style": "airlock", "label": "North Hydro-Dome",    "rect": (188, 268, 224, 314), "exit": (206, 332)},
            {"id": "spire_h2", "kind": "house", "style": "airlock", "label": "Bio-Ethicist Lab",    "rect": (505, 212, 540, 258), "exit": (522, 276)},
            {"id": "spire_h3", "kind": "house", "style": "airlock", "label": "Comm Relay Pod",      "rect": (208, 526, 242, 572), "exit": (225, 590)},
            {"id": "spire_h4", "kind": "house", "style": "airlock", "label": "Humus Hydro-Dome",    "rect": (474, 514, 512, 562), "exit": (493, 580)},
            {"id": "spire_h5", "kind": "house", "style": "airlock", "label": "South Bio-Dome",      "rect": (182, 816, 218, 864), "exit": (200, 882)},
            {"id": "spire_h6", "kind": "house", "style": "airlock", "label": "Charter Archive Pod", "rect": (548, 880, 582, 926), "exit": (565, 944)},
            {"id": "spire_h7", "kind": "house", "style": "airlock", "label": "Solar Outpost",       "rect": (122, 1018, 156, 1062), "exit": (139, 1080)},
            {"id": "spire_temple", "kind": "temple", "style": "airlock", "label": "Apex of the Ladder", "rect": (1292, 264, 1348, 344), "exit": (1320, 372)},
        ],
        "portals": [
            {"edge": "W", "rect": (0, 565, 26, 665),     "target": "christianity", "spawn": (1515, 380), "label": "<- Abbey Courtyard"},
            {"edge": "N", "rect": (300, 0, 400, 26),     "target": "canada",       "spawn": (1510, 430), "label": "^ Northern Ridge"},
            {"edge": "S", "rect": (300, 1174, 400, 1200),"target": "arabia",       "spawn": (1080, 68),  "label": "v Desert Caravan"},
        ],
        "waterfalls": [
            (758, 0, 84, 1200, "canal"),
        ],
        "fx": [
            ("crystal", 1320, 304, 24),
        ],
    },
}


def is_water_pixel(wid, col_idx, row_idx, r, g, b):
    if wid == "spire":
        return (74 <= col_idx <= 85) and (b > r + 22) and (b > 110)
    elif wid == "china":
        return (b > r + 18) and (g > r + 22) and (b > 115) and (r < 115)
    elif wid == "arabia":
        if col_idx < 60 and row_idx < 44:
            return False
        return (b > r + 24) and (b > 110) and (r < 110)
    elif wid == "christianity":
        if row_idx < 52:
            return (102 <= col_idx <= 111) and (28 <= row_idx <= 37)
        return (b > r + 24) and (b > 115) and (r < 115)
    else:
        return (b > r + 22) and (b > 105) and (r < 120)


def build_region_physics(wid, sample_rgb_fn):
    spec = WORLD_GEOMETRY[wid]
    cmap = TileCollisionMap(GRID_COLS, GRID_ROWS, TILE_PX)

    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            red, grn, blu = sample_rgb_fn(c, r)
            if is_water_pixel(wid, c, r, red, grn, blu):
                cmap.grid[r][c] = TileType.WATER_DEEP

    cmap.fill_border(1, TileType.SOLID)

    for (x0, y0, x1, y1) in spec["solids"]:
        cmap.fill_rect_src(x0, y0, x1, y1, TileType.SOLID, SRC_W, SRC_H)
    for poly in spec.get("solid_polys", []):
        cmap.fill_poly_src(poly, TileType.SOLID, SRC_W, SRC_H)

    for (x0, y0, x1, y1) in spec.get("walk_overrides", []):
        cmap.fill_rect_src(x0, y0, x1, y1, TileType.EMPTY, SRC_W, SRC_H)

    for (x0, y0, x1, y1) in spec["stairs"]:
        cmap.fill_rect_src(x0, y0, x1, y1, TileType.STAIRS, SRC_W, SRC_H)
    for (x1, y1, x2, y2, dhw, rw) in spec["bridges"]:
        cmap.add_bridge_src(x1, y1, x2, y2, deck_half_w=dhw, rail_w=rw, src_w=SRC_W, src_h=SRC_H)

    for p in spec["portals"]:
        x0, y0, x1, y1 = p["rect"]
        ex0 = max(0, x0 - (40 if p["edge"] == "E" else 0))
        ex1 = min(SRC_W, x1 + (40 if p["edge"] == "W" else 0))
        ey0 = max(0, y0 - (40 if p["edge"] == "S" else 0))
        ey1 = min(SRC_H, y1 + (40 if p["edge"] == "N" else 0))
        cmap.fill_rect_src(ex0, ey0, ex1, ey1, TileType.EMPTY, SRC_W, SRC_H)

    for d in spec["doors"]:
        ex, ey = d["exit"]
        cmap.fill_rect_src(ex - 20, ey - 16, ex + 20, ey + 20, TileType.EMPTY, SRC_W, SRC_H)

    water_cells = []
    for r in range(2, GRID_ROWS - 2):
        for c in range(2, GRID_COLS - 2):
            if (
                cmap.grid[r][c] == TileType.WATER_DEEP
                and cmap.grid[r - 1][c] == TileType.WATER_DEEP
                and cmap.grid[r + 1][c] == TileType.WATER_DEEP
                and cmap.grid[r][c - 1] == TileType.WATER_DEEP
                and cmap.grid[r][c + 1] == TileType.WATER_DEEP
            ):
                water_cells.append((c, r))

    return cmap, water_cells


# ---------------------------------------------------------------------------
# EXACT PER-ROOM INTERIORS — ALL HOUSE & TEMPLE CHESTS HAVE LOCKPICK MINIGAME!
# Chest tuple: (x, y, reward_type, reward_val, label, painted_in_bg, pins)
# ---------------------------------------------------------------------------
def get_interior_spec(wid, kind):
    if kind == "house":
        if wid == "canaan":
            return {
                "bounds": (132, 185, 668, 444), "exit_rect": (356, 434, 88, 62),
                "obstacles": [
                    (312, 275, 176, 84), (600, 176, 72, 102), (634, 290, 38, 92),
                    (176, 174, 62, 42), (244, 170, 74, 48), (350, 168, 102, 50), (486, 170, 72, 48),
                ],
                "chests": [
                    (207, 198, "heals", 2, "+2 Humus Figs & +25 Essence", True, 2),
                ],
                "fx": [("fire", 400, 184, 14)], "altar_pos": None, "oval": None,
            }
        elif wid == "canada":
            return {
                "bounds": (108, 198, 692, 456), "exit_rect": (354, 444, 92, 62),
                "obstacles": [
                    (320, 272, 172, 92), (598, 188, 92, 106), (86, 265, 64, 108),
                    (656, 318, 52, 128), (210, 182, 68, 42), (144, 418, 68, 42), (335, 162, 130, 56),
                ],
                "chests": [
                    (244, 206, "heals", 2, "+2 Spruce Figs & +25 Essence", True, 2),
                    (178, 438, "full_heal", 1, "Warm Hearth Tonic & +25 Essence", True, 2),
                ],
                "fx": [("fire", 400, 186, 15)], "altar_pos": None, "oval": None,
            }
        elif wid == "china":
            return {
                "bounds": (148, 194, 652, 438), "exit_rect": (356, 428, 88, 60),
                "obstacles": [
                    (350, 274, 100, 62), (145, 245, 118, 120), (578, 190, 74, 102),
                    (618, 308, 38, 44), (230, 168, 255, 42),
                ],
                "chests": [
                    (636, 330, "heals", 2, "+2 Bamboo Tea Figs & +25 Essence", True, 2),
                ],
                "fx": [("candle", 558, 182, 8)], "altar_pos": None, "oval": None,
            }
        elif wid == "india":
            return {
                "bounds": (138, 204, 662, 442), "exit_rect": (356, 434, 88, 58),
                "obstacles": [
                    (332, 286, 136, 74), (558, 192, 112, 132), (112, 240, 56, 126),
                    (104, 385, 56, 56), (148, 168, 345, 48),
                ],
                "chests": [
                    (132, 412, "heals", 2, "+2 Spice Figs & +25 Essence", True, 2),
                ],
                "fx": [("candle", 258, 126, 8), ("candle", 580, 128, 8)], "altar_pos": None, "oval": None,
            }
        elif wid == "arabia":
            return {
                "bounds": (148, 196, 652, 438), "exit_rect": (356, 432, 88, 64),
                "obstacles": [
                    (358, 268, 84, 64), (572, 184, 76, 120),
                    (166, 182, 52, 42), (142, 228, 54, 76),
                ],
                "chests": [
                    (192, 206, "heals", 2, "+2 Oasis Date Figs & +25 Essence", True, 2),
                ],
                "fx": [("candle", 276, 134, 9), ("candle", 506, 134, 9)],
                "altar_pos": None, "oval": None,
            }
        elif wid == "australia":
            return {
                "bounds": (114, 196, 684, 430), "exit_rect": (356, 426, 88, 68),
                "obstacles": [
                    (324, 282, 152, 72), (352, 178, 96, 66), (592, 194, 82, 138),
                    (114, 184, 102, 114), (208, 182, 74, 48),
                ],
                "chests": [
                    (245, 210, "heals", 2, "+2 Bush Ochre Figs & +25 Essence", True, 2),
                ],
                "fx": [("fire", 400, 196, 16)],
                "altar_pos": None, "oval": None,
            }
        elif wid == "christianity":
            return {
                "bounds": (116, 212, 684, 430), "exit_rect": (356, 426, 88, 68),
                "obstacles": [
                    (316, 288, 168, 78), (326, 180, 148, 68), (116, 176, 128, 76),
                    (116, 246, 42, 46), (116, 296, 48, 64),
                    (538, 184, 134, 130), (632, 316, 52, 80),
                ],
                "chests": [
                    (140, 328, "heals", 2, "+2 Cloister Herb Figs & +25 Essence", True, 2),
                ],
                "fx": [("fire", 400, 206, 15), ("candle", 442, 136, 7), ("candle", 564, 196, 7)],
                "altar_pos": None, "oval": None,
            }
        else:  # spire house
            return {
                "bounds": (126, 196, 674, 434), "exit_rect": (356, 430, 88, 66),
                "obstacles": [
                    (322, 268, 156, 86), (162, 156, 82, 48), (318, 152, 42, 50),
                    (452, 148, 86, 56), (562, 194, 106, 152),
                    (118, 250, 48, 148), (508, 396, 62, 42),
                ],
                "chests": [
                    (203, 188, "heals", 2, "+2 Hydro-Sprout Figs & +25 Essence", True, 2),
                ],
                "fx": [("hologram", 400, 264, 18)],
                "altar_pos": None, "oval": None,
            }

    # --- TEMPLE INTERIORS (3-PIN LOCKED SANCTUARY CHESTS!) ---
    if wid == "arabia":
        return {
            "bounds": (118, 198, 682, 482), "exit_rect": (356, 466, 88, 68),
            "obstacles": [(352, 294, 96, 82), (322, 148, 156, 82), (104, 240, 44, 88), (652, 240, 44, 88), (562, 136, 62, 68)],
            "chests": [(205, 224, "heals", 3, "+3 Oasis Figs & +35 Essence", False, 3), (595, 224, "max_hp", 4, "+4 Max HP Mizan Blessing", False, 3)],
            "fx": [("fountain", 400, 326, 24), ("candle", 374, 124, 9), ("candle", 426, 124, 9)],
            "altar_pos": (400, 236), "oval": None,
        }
    elif wid == "australia":
        return {
            "bounds": (132, 196, 668, 468), "exit_rect": (356, 456, 88, 60),
            "obstacles": [(128, 274, 162, 122), (532, 260, 148, 118), (312, 132, 176, 88)],
            "chests": [(245, 212, "heals", 3, "+3 Songline Figs & +35 Essence", False, 3), (545, 212, "max_hp", 4, "+4 Max HP Dreaming Blessing", False, 3)],
            "fx": [("fire", 180, 134, 11), ("fire", 622, 136, 11), ("water_pool", 210, 335, 42)],
            "altar_pos": (400, 226), "oval": (400, 322, 286, 168),
        }
    elif wid == "canaan":
        return {
            "bounds": (132, 168, 668, 462), "exit_rect": (356, 448, 88, 68),
            "obstacles": [
                (314, 112, 172, 102),
                (200, 216, 42, 46), (200, 312, 42, 46), (200, 408, 42, 46),
                (558, 216, 42, 46), (558, 312, 42, 46), (558, 408, 42, 46),
                (124, 212, 64, 52), (124, 344, 64, 52), (612, 212, 64, 52), (612, 344, 64, 52),
            ],
            "chests": [(275, 206, "heals", 3, "+3 Shmittah Figs & +35 Essence", False, 3), (525, 206, "max_hp", 4, "+4 Max HP Sanctuary Blessing", False, 3)],
            "fx": [("candle", 272, 120, 8), ("candle", 528, 120, 8)], "altar_pos": (400, 224), "oval": None,
        }
    elif wid == "canada":
        return {
            "bounds": (118, 186, 682, 458), "exit_rect": (356, 448, 88, 62),
            "obstacles": [
                (334, 266, 132, 96), (312, 118, 176, 86),
                (206, 212, 34, 52), (560, 212, 34, 52), (206, 378, 34, 52), (560, 378, 34, 52),
                (118, 202, 76, 68), (606, 202, 76, 68),
            ],
            "chests": [(165, 165, "heals", 3, "+3 Lodge Figs & +35 Essence", True, 3), (635, 165, "max_hp", 4, "+4 Max HP Stag Blessing", True, 3)],
            "fx": [("fire", 400, 300, 20)], "altar_pos": (400, 216), "oval": None,
        }
    elif wid == "china":
        return {
            "bounds": (146, 186, 654, 444), "exit_rect": (356, 434, 88, 64),
            "obstacles": [
                (316, 138, 168, 72), (176, 206, 64, 42), (176, 362, 64, 42),
                (560, 206, 64, 42), (560, 362, 64, 42), (164, 294, 74, 42), (562, 294, 74, 42),
            ],
            "chests": [(285, 224, "heals", 3, "+3 Wu-Wei Tea Figs & +35 Essence", False, 3), (515, 224, "max_hp", 4, "+4 Max HP Chi Blessing", False, 3)],
            "fx": [("candle", 366, 136, 8), ("candle", 434, 136, 8)], "altar_pos": (400, 224), "oval": None,
        }
    elif wid == "christianity":
        return {
            "bounds": (118, 176, 682, 422), "exit_rect": (358, 412, 84, 76),
            "obstacles": [
                (308, 140, 184, 84),
                (240, 266, 118, 22), (240, 304, 118, 22), (240, 342, 118, 22), (240, 380, 118, 22),
                (442, 266, 118, 22), (442, 304, 118, 22), (442, 342, 118, 22), (442, 380, 118, 22),
                (182, 256, 38, 46), (182, 356, 38, 46), (580, 256, 38, 46), (580, 356, 38, 46),
            ],
            "chests": [(255, 226, "heals", 3, "+3 Abbey Herb Figs & +35 Essence", False, 3), (545, 226, "max_hp", 4, "+4 Max HP Avad Blessing", False, 3)],
            "fx": [("candle", 374, 144, 7), ("candle", 426, 144, 7)], "altar_pos": (400, 232), "oval": None,
        }
    elif wid == "india":
        return {
            "bounds": (132, 180, 668, 464), "exit_rect": (356, 452, 88, 64),
            "obstacles": [
                (322, 256, 156, 114), (312, 108, 176, 86),
                (182, 172, 40, 52), (182, 278, 40, 52), (182, 388, 40, 52),
                (578, 172, 40, 52), (578, 278, 40, 52), (578, 388, 40, 52),
            ],
            "chests": [(270, 212, "heals", 3, "+3 Lotus Figs & +35 Essence", False, 3), (530, 212, "max_hp", 4, "+4 Max HP Ahimsa Blessing", False, 3)],
            "fx": [("water_pool", 400, 314, 48), ("candle", 338, 464, 9), ("candle", 462, 464, 9)],
            "altar_pos": (400, 208), "oval": None,
        }
    else:  # spire temple
        return {
            "bounds": (108, 166, 692, 464), "exit_rect": (354, 448, 92, 68),
            "obstacles": [
                (356, 146, 88, 56),
                (118, 178, 44, 58), (118, 288, 44, 58), (118, 398, 44, 58),
                (638, 178, 44, 58), (638, 288, 44, 58), (638, 398, 44, 58),
                (220, 318, 42, 54), (538, 318, 42, 54),
                (284, 376, 76, 86), (440, 376, 76, 86),
            ],
            "chests": [(282, 245, "heals", 3, "+3 Apex Bio-Figs & +35 Essence", False, 3), (518, 245, "max_hp", 4, "+4 Max HP Humus Anchor", False, 3)],
            "fx": [("hologram", 400, 134, 34)], "altar_pos": (400, 212), "oval": None,
        }
