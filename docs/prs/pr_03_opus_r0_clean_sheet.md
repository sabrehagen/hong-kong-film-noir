# Stage 03: `Opus-R0` — Clean-Sheet Modular Blender 5.2.6 Recreation (`Claude Opus 5.6 xhigh`)

- **Historical Window:** `2026-12-25 09:35 +1100` → `12:41 +1100` (with an OAuth token pause between `09:52` and `11:26`)
- **Round Timing (Measured Active Wall-Clock):** **~89 min total** (`16 min` pre-auth core/art build + `63 min` post-resume scene/look/audit build + `41.5 s` 6-shot Dual-RTX-4090 render + `10 min` Dual-Judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)` (isolated clean-sheet `opus_build/` architecture)
- **Source Commits Preserved:** `1ddee44`, `339736e`, `b746ae3`, `5948f80`

---

## Summary of User Direction & Architecture Built

Following the user's benchmark mandate (*"have a subagent opus 5.6 on xhigh recreate the blender scene from scratch and compare the rankings with the judges"*), `Claude Opus 5.6 (xhigh)` authored a brand-new, deterministic, modular Python scene generator under `opus_build/` from scratch:

- **Core Package (`opus_build/core/`):** Unified coordinate & camera rig (`world.py`, `rig.py`), procedural geometry & sign kit (`geo.py`, `kit.py`, `signs_data.py`), 44 generated Hong Kong signage/decal artworks (`art.py`), PBR shader library (`mats.py`, `nt.py`), and incremental SHA-256 build manifest (`manifest.py`).
- **Scene Modules (`opus_build/modules/`):** `ground.py`, `home.py`, `farside.py`, `nearside.py`, `canopy.py`, `stalls.py`, `vehicles.py`, `people.py`, `atmos.py`, `body.py`.
- **Render, Post & Automated QA (`opus_build/{render,post,checks}/`):** One-command reproducible pipeline (`render/final.sh`), dual-GPU OptiX shooter (`shoot.sh`/`shoot.py`), per-frame metering (`meter.py`), OIIO linear EXR grading (`post/grade.py`), rear-casing sign proof (`proof_rear.py`), and geometric no-hands + camera-clearance audit (`checks/audit.py`).

### Head-to-Head Architecture Snapshot (`Neon R12` vs `Opus-R0`)

| Metric | Neon R12 (12 rounds) | **`Opus-R0` (Round 0)** |
| :--- | :---: | :---: |
| Assembly Time | `2.71 s` | **`1.29 s`** |
| Objects / Unique Meshes | `3,500 / 2,007` | **`2,223 / 266`** (`+28,243` instances) |
| Materials / Images | `444 / 344` | **`193 / 103`** |
| Lights / Diffuse-Only | `44 / 5` | **`34 / 5`** |
| Shader AO / Drivers | `0 / 0` | **`0 / 0`** |
| Total Zstd `.blend` Footprint | `48.20 MB` | **`26.69 MB`** |
| 6-Shot 64 spp Dual-4090 Render | `50.3 s` | **`41.5 s`** |

---

## Judge Panel & Scorecard (`Opus-R0` vs `Neon R12`)

*(Per user instruction at `11:47`, `GPT-6.3-Astra` was temporarily skipped while Codex credits replenished; evaluated on the 2-judge apples-to-apples panel.)*

| Build | Judge #1 (`Claude Opus 5.6 high`) Vis / Tech | Judge #2 (`Gemini Neon High`) Vis / Tech | **2-Judge Visual Mean** | **2-Judge Tech Mean** | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Neon R12** (`96dab6d`, 12 rounds) | `6.83` / `8.80` | `7.80` / `9.55` | `7.32` | `9.18` | FAIL |
| **`Opus-R0`** (`5948f80`, Round 0) | **`7.08`** (`+0.25`) / `8.60` | `7.56` / `9.45` | **`7.32`** *(tied on R0!)* | **`9.03`** | **FAIL** |

- **Opus-R0 Per-Shot (Claude Opus 5.6 high):** `01: 7.0`, `02: 6.4`, `03: 7.3`, `04: 7.1`, `05: 7.4`, `06: 7.3` (**Mean `7.08`**).
- **Locked Rules:** `海鮮酒家 / JENEY LOBSTER SEAFOOD` plumb/unclipped/single-sided + opaque rear steel **PASS**; `金龍酒家 / GOLDEN DRAGON` distinct in Shot 05 **PASS**; geometric no-hands (`0` forbidden limb frames, `0` handle frames, min camera clearance `0.165 m`) **PASS**.

---

## Key Judge Recommendations Carried Into `Opus-R1`

1. **Drench Wet Surfaces & Cut Over-Sharpening:** Shot 02 asphalt read like dry paint (`road_adjP90 = 15` vs Gold `28`), and aggressive post-sharpening (`0.95`) gave a crunchy game-engine look across 5 of 6 shots.
2. **Fix Clipped/Duplicate Signage & Relight Canopy:** Unclip `WING ON DISPENSARY` in Shot 01, remove duplicate `燒味 燒味` in Shot 04 and intrusive extra `押` in Shot 03, cut Shot 03's `1,600 W` floodlight, and add Ming Wah crimson wall spill in Shot 06.
3. **Open Hawker Stall & Upgrade Hero Foreground:** Expose food, bare bulbs, waffle rack, and vendor in Shot 05; darken charcoal trousers, remove white boot piping, add silver taxi hubcaps, and deepen `#408` hallway.
4. **Architecture Hardening:** Judge #1's headless Blender probe caught colliding vehicles & pedestrians across the 1,800-frame timeline — add an automated 1,800-frame collision sweep, render directly from portable relative-path `publish/master.blend`, close manifest gaps, and enforce atomic EXR writes.

---

## Screenshots

### `Opus-R0` 6-Shot Contact Sheet (`1440×810 @ 64 spp`)
![Opus-R0 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r0/contact_sheet.jpg)

### Single-Sided Hero Seafood Rear Casing Proof (`Opus-R0`)
![Opus-R0 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r0/proof_seafood_rear.jpg)
