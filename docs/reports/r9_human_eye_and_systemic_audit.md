# `Opus-R9` User Human-Eye Audit, Whole-Scene Systemic Audit & `GPT-6.3-Astra (high)` Photorealism Blueprints (A & B)

**Date:** `2026-12-26 15:55 → 16:32 +1100`  
**Audited Baseline:** `Opus-R9` (`b6e3deca`)  
**Auditors:** Strictly independent top-tier panel (`GPT-6.3-Astra high`, `Claude Opus 5.6 xhigh`, `Gemini Neon XHigh`)

---

## 1. Batch 1 — 3-Judge Verification of 8 User Human-Eye Observations (`24/24`, `0` Disagree)

| # | User Observation | `Astra (high)` | `Opus (xhigh)` | `Neon (XHigh)` | Verified Code Root Cause (`b6e3deca`) & Remediation |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **1** | **Neon rim-glow falloff** *(all neon signs)* | Agree | Partial | Agree | `kit.py:70` + `mats.py:895` caps letters with uniform `2.1`-emission slab covering `art.py:161`'s falloff (`Gold 238→203` vs `R9 flat 218–228`). Drive emission by signed distance to tube globally across all neon signs. |
| **2** | **Boot toe taper & 3 lace crossovers** | Agree | Partial | Agree | `body.py:109` hardcodes 6 eyelet rows (5 crossovers) and `body.py:157–160` bloats boot width `+15–27%` in X with late taper (`t=0.74`). Cut to 4 rows (3 X's), lengthen last (`~0.328 m`), taper from `t=0.65–0.68`, raise left hem `45–50 mm`. |
| **3** | **Umbrella realism** | Agree | Agree | Agree | `people.py:346–365` & `mats.py:1310` have 4 literal bugs: inverted canopy normals, canopy colliding with `80 W` stall light height (`p90 217` vs Gold `131`), `57 cm` plaid (Gold `7–8 cm`), and shaft passing through head. Rebuild as 8 sewn tensioned gores + ferrule/tips + Fresnel PVC. |
| **4** | **Street canyon contrast & luminous red taillights** | Partial | Agree | Agree | Overlapping `MIST_street` + `MIST_canyon` (`0.0076/m`) + `grade.py` `aerial()` lift canyon black floor `+46` grey levels (`p10=74` vs `28`); `sample_clamp_indirect=9` & weak `bus_tail` cut red lamp pixels `2.6×–4.2×`. |
| **5** | **Living-room geometric timber fretwork & nook** | Partial | Partial | Agree | Dining-nook back wall is **4× too bright (`luma 98` vs Gold `24`)**, drowning the screen; base dado `0.25 m` vs `~0.58 m`; `12×16` bars slice across nook painting; horizontal bars carry cross-grain stripes. |
| **6** | **Kitchen benchtop & cooker** | Agree | Agree | Agree | **3/3 UNANIMOUS FREEZE** — lock Crop #8 layout, benchtop, cooker, and lighting. |
| **7** | **Wallpaper dirt/stains & timber rail dents** | Agree | Agree | Agree | `mats.py:1565` lacks lower chair-rail grime (`z=0.90–1.35 m`) and hides leaks above cornice; `interior.py:65` chair rail is 3 straight cross-grain boxes with zero dents/scuffs. Sweep molded horizontal-grain profile + physical dents/coat breakup. |
| **8** | **Rain (`atmos.py` vs paid `RainFX`)** | Partial | Agree | Partial | **3/3 UNANIMOUS: Upgrade in-house, reject `RainFX`** (Simulation Zones break random-access dual-GPU rendering). Cut rain opacity (`46%→10–18%`), make splashes glassy (currently `100%` opaque white), stop stacking `300–600 mm` mesh streaks on top of `137 mm` shutter blur, split 48-frame loop into 8 coprime speeds. |

---

## 2. Batch 2 — Whole-Scene Systemic Audit (Classes 1–5 Across All 10 Shots)

1. **Class 1 — Wall-Hanging Margins & Architectural Clearance (`3/3 Confirmed`):**
   - `i02` mountain painting sits `18 mm` left vs `138 mm` right (`7.7:1` asymmetry).
   - `i04` `福` plaque overlaps doorway casing by `24 mm` and clips past `X=1925 px`.
   - Bonus geometry bugs uncovered: Shot `06` window painting extends **`117 mm` past the wall corner** (`84%` hidden); `i01` palm stool physically intersects sideboard (`16×9 cm`); `i01` scroll sits `9 cm` behind radio; `i03`/`i04` sconce overlaps open door leaf.
2. **Class 2 — Vertical Wet-Surface Light-Streak Reach (`3/3 Confirmed`):**
   - Colored/red reflections fell `2.5×–27×` short (`0/184` red rows in `01`, `0/188` in `04`, `0/227` in `05` minibus corridor) due to **inverted road-groove anisotropy** (`mats.py:540`: `(7.5,34,1)` instead of `(34,7.5,1)`), an explicit dry-zone hack outside `#408`, missing vehicle taillight/brake emitters, and `sample_clamp_indirect = 9`.
3. **Class 3 — Model Local Albedo Contrast (`3/3 Confirmed`):**
   - `296C` bus body/window contrast collapsed **`10.7:1 → 2.2:1`** (missing black window fascia + `AIR` blur starting at `30 m` ahead of bus at `41.5 m`).
   - `mats.py:1053` mixes `62%` pale peach dots into `taxi_red` & `78%` diffuse drops into `car_glass`.
   - Minibus `3.6×` dark cream, scooter painted black instead of silver fairings, `i01` radio grille `7–10×` dark, ginger jar dark navy instead of white-ground porcelain, crochet lace `5×` dark.
4. **Class 4 — Complete Signage Backing & Border Audit (`3/3 Confirmed`):**
   - `kamwah05` declares `board_green` but `sign_board()` (`mats.py:349–369`) buries it under `52%` steel + `80%` rust (`0%` green vs Gold `82.8%`).
   - Invented `SIUMEI_neon` green border on `燒味`, 36 blinding bulbs hiding `押` on `pawn_alley`, `clock06` unplaced in `06`, `far_*` signs sitting in front of `296C` bus.
5. **Class 5 — Living-Room Dining Nook (`3/3 Confirmed`):**
   - Back wall `2.2×–7×` too bright (`L=96–99` vs Gold `25–44`), collapsing vase contrast (`0.9:1` vs Gold `4.2:1`); `jar()` builds a closed lid pierced by twigs; right bentwood chair hidden behind lattice column.

---

## 3. Batch 3 — `GPT-6.3-Astra (high)` Blender 5.2.6 Photorealism Blueprints (A & B)

- **Blueprint A (Exterior Photorealism Playbook):**
  - Caught **`Asphalt Coat IOR = 3.70`** (33% reflectance) instead of real rainwater **`1.333`** (2%).
  - Flagged `post/grade.py` using a hand-coded tone curve instead of true OCIO display transforms (`AgX` / `OpenDRT`).
  - Caught non-rotating bus wheels (`buses.py` bakes wheels into body mesh), `car_glass` mixing `78%` diffuse onto droplets, and **5 unused 4K/2K CC0 packs on disk** (`rusty_painted_metal`, `metal_plate_02`, `square_tiles`, 4K `Fabric061`, 4K `Fabric087`).
  - Specified kinematics-driven **deceleration brake lights** (`np.gradient(speed) * FPS`) with paired rear red area-light proxies.
- **Blueprint B (Interior `#408` Photorealism Playbook):**
  - Caught **`Geo.box(bev > 0)` writing `(0,0)` UVs** — forcing vertical grain onto every beveled horizontal chair rail & lattice bar.
  - Caught **`lv()` dividing already-linear wood scans by `255`** — discarding almost all dynamic range of `wood_table_worn`.
  - Caught door wire grids at `Y = ±4 mm` protruding outside the `7 mm` glass pane, emerald neon source falling outside `i02`'s glass UV, and supplied a 25-point swept horizontal-grain chair-rail profile + 12 calibrated scanned PBR channels.
