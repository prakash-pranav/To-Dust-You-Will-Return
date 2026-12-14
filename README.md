# To Dust You Will Return

> *"What would technological progress be if it was carried as responsibility and not claimed as a right?"*

**To Dust You Will Return** is a 16-bit 2.5D ecological & philosophical RPG built in Python/Pygame (playable both natively on desktop and directly in the browser via WebAssembly / GitHub Pages). Grounded in a 36-page Commonplace Book translated into structured machine-readable data (`cpb_knowledge.json`), the game explores the tension between transhumanist ascent (**The Ladder**) and mortal earth-creatureliness (**The Humus** / *ha'adamah*).

## Play in Browser (GitHub Pages)
Once GitHub Pages is enabled in **Settings -> Pages -> Source: GitHub Actions**, the live playable build publishes automatically to:
`https://<your-username>.github.io/<your-repo-name>/`

*(Click inside the game window once it loads to enable audio and keyboard input.)*

## Play Locally (Mac / Windows / Linux)
Requires **Python 3** and `pygame`:

```bash
pip install -r requirements.txt
python3 to_dust_you_will_return.py
```

*(On Windows, use `python to_dust_you_will_return.py`.)*

## What's Inside
- **8 Ecological Regions & 16 Custom 16-Bit Interiors:** Land of Canaan (*Shmittah*), Ancient India (*Ahimsa*), Ancient China (*Wu-Wei*), Canadian Boreal (*Cree Kinship*), Aboriginal Australia (*Songlines*), Deserts of Arabia (*Mizan & Khalifa*), Abbey Courtyard (*Franciscan Avad*), and The Ladder Spire (*Transhumanism*).
- **Custom 2.5D Physics Engine (`rpg_physics.py`):** Sub-pixel foot hitboxes, corner auto-nudging, water-mask detection, flying enemy hover physics, and Y-sorted overhead archway cutouts.
- **Sequential 7-Artifact Quest & 24 Side Quests:** Temple brazier puzzles, Commonplace Book riddles, circular lockpicking minigames, Provisioner shops, Essence upgrades, and 3 multi-phase Sovereign Bosses.
- **4-Round Final Battle of Wits & 4 In-Engine Cutscenes:** Confront **AI Francis Bacon** inside the Apex Sanctuary to defend grounded responsibility—exporting a personalized `my_responsibility_charter.txt` and unlocking *The Field of Reeds* finale (or triggering *The Fall* reset on defeat).
- **Machine-Readable Commonplace Book (`cpb_knowledge.json`):** Viewable anytime in-game via `[C]` (Philosophy Codex).

## Controls
| Key | Action |
| --- | --- |
| **WASD / Arrow Keys** | Move (`Shift` to sprint) |
| **E** | Dash |
| **Z / Enter** | Talk, inspect, open doors & chests, advance cutscenes |
| **Space** | Humus Wave (stun machines, clear briars, light braziers) |
| **J** | Objectives, 24 Side Quests, Artifacts & Field Guide |
| **TAB / M** | Region Map / Continent Map (Fast Travel) |
| **I / U / C** | Satchel / Essence Upgrades / Philosophy Codex (`cpb_knowledge.json`) |
| **F11** *(or Alt+Enter)* | Toggle Fullscreen (desktop) |
| **B** | Mute / Unmute Soundtrack |
| **Esc** | Pause & 3-Slot Save / Load |
| **F9** | Toggle **Demo Unlock** (opens all 8 regions & final battle immediately) |

## Project Documentation
- See [`DEVELOPERS_LOG.md`](DEVELOPERS_LOG.md) for the complete milestone-by-milestone design and engineering log.
- See [`cpb_knowledge.json`](cpb_knowledge.json) for the structured Commonplace Book dataset powering the Codex, dialogue, and endings.
