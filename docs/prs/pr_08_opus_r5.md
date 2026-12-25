# Stage 08: `Opus-R5` — 18× Faster `--fast` Pipeline (`217 s`), 285 m Kowloon Canyon, Subdivision Buses, 4K Twill & OpenVDB Steam

- **Historical Window:** `2026-12-26 02:05 +1100` → `04:55 +1100`
- **Round Timing (Measured Wall-Clock):** **170.0 min total** (`~161 min` 7-pillar overhaul + **`217 s` (`3.6 min`)** warm `final.sh r5 --fast` [vs `~66 min` in R4 = **18× faster!**], `76.5 s` fused 1,800f geometry sweep [vs `~17 min` = **13× faster**] + `9 min` parallel 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `3e60c55`, `c17e7e6`, `9335644`, `bb13716`, `db707e5`, `22cc0c5`, `ad3865c` *(Note: >25 MB external OpenVDB/CC0 binaries excluded via `.gitignore`; reproducible via `assets/cc0_grime_v2/READY.json` & `opus_build/core/vendor.py`)*

---

## Summary of Changes Made (7 Major Pillars)

1. **`--fast` / `--gate` Pipeline Split & Single-Pass Vectorized Audit:**
   - Split `render/final.sh` into `--fast` (10 full `1920×1080 @ 128 spp` hero stills + parallel `build.py`/`grade.py` + dynamic shared GPU queue + concurrent single-pass `checks/sweep.py`) and `--gate` (full motion proof).
   - Achieved **`74/74` checks PASS**, `28 mm` min pedestrian clearance, `198 mm` min camera clearance, `100%` hero sign face clearance across `01`, `03`, `04`, **and** `i04`.
2. **Subdivision Buses & 285 m Extended Draw Distance:**
   - Rebuilt `296C` KMB double-decker & `MK 3318` HK minibus (`modules/buses.py`), extended street canyon to **`285 m`**, side lane to **`110 m`**, and added a 3-tier Kowloon skyline (`modules/distance.py`) with receding traffic bokeh.
3. **OpenVDB Fluid Steam (`volume_bounces = 4`) & Soft PVC Ponchos:**
   - Replaced procedural noise cubes with genuine fluid-simulated OpenVDB density volumes (`core/plumes.py`), softened crinkled-foil ponchos, dressed hawkers, and replaced white confetti dots with streaked tyre spray.
4. **1:1 Surface Grime, 4K Cargo Twill & Single `#408` Door:**
   - Eliminated `grade.py`'s harsh `+1.15` sharpening halos; wired 34 CC0 grime/roughness/leak/4K-fabric packs into walls behind neon (`Wall micro = 1.04`), corroded sign backings, glazed pavers, matte heritage interior, folded 4K `denim_fabric_06` cargo pants (`Pants micro = 1.16`), and restored `#408`'s single peeling bottle-green door (eliminating mirrored Rorschach chips).

---

## Judge Panel & Scorecard (`Opus-R5` — Unanimous 3–0 Axis B PASS & `+0.42` Visual Surge!)

| Judge (Reasoning Tier) | Exterior (6) | Interior `#408` (4) | Combined Visual (10) | Axis B Technical | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (low)`** | `8.33` (`+0.35`) | `8.15` (`+0.45`) | **`8.26`** (`+0.39`) | **`9.80` PASS** (`+0.10`) | Axis A FAIL · Axis B PASS |
| **Judge #2 — `Claude Opus 5.6 (high)`** | `8.12` (`+0.25`) | `8.00` (`+0.37`) | **`8.07`** (`+0.30`) | **`9.55` PASS** (`+0.10`) | Axis A FAIL · Axis B PASS |
| **Judge #3 — `Gemini Neon (High)`** | `8.11` (`+0.56`) | `7.58` (`+0.55`) | **`7.90`** (`+0.56`) | **`9.65` PASS** (`+0.15`) | Axis A FAIL · Axis B PASS |
| **3-Judge Mean (`R4 → R5`)** | **`8.19`** (**`+0.39`**) | **`7.91`** (**`+0.46`**) | **`8.08`** (**`+0.42`**) | **`9.67` (3–0 PASS)** | **Axis A FAIL · Axis B PASS** *(RC needs `--gate`)* |

---

## Key Judge Recommendations Carried Into `Opus-R6`

1. **Wet Rainwater Clearcoat & Vertical Neon Streaks:** Lift wet road reflections in `02` (`0.81% → 3.7%`), `04` (`road_med 46 → 60`), and `06` (`0.23% → Gold`), and restore glistening wet yellow tactile domes.
2. **Hero Taxi Refinement:** Straighten Shot 04's wavy beltline, close Shot 01's floating under-sill light gap with chassis rails, build recessed fluted lamps, and add a lit cabin interior with driver.
3. **Hood Rotation, Glossy PVC & Drifting Steam:** Rotate poncho hoods with pedestrian heads (fixing black hair poking through pale hoods in Shot 04 + new audit check), shift ponchos back to translucent wet PVC, and thin OpenVDB steam ~45–60% laterally under the awning.
4. **Narrow Symmetrical `#408` Hall & Distance Haze:** Remove the wide right infill wall in `i02`/`i03` so the door centers cleanly, add `i02` under-cabinet strip light, fix the depth pass in `grade.py` so distant canyon haze softens `Crop #6` (`1.71 → ~1.05`), and shrink cargo twill weave `3–4×`.

---

## Screenshots

### `Opus-R5` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R5 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r5/contact_sheet.jpg)
![Opus-R5 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r5/interior_contact_sheet.jpg)
![Opus-R5 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r5/surface_crops_1to1.jpg)
