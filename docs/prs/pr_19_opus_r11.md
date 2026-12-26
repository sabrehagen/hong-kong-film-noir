# Stage 19: Opus-R11 on Blender 5.3.1 — Calibrated 3-Judge Audit & Open-Source Ecosystem Blueprint

- **Commit Archived:** `36f5a979e3d87347f2e63e18f8621b3b525cbd29` (`2026-12-26 19:45:03 +1100`)
- **Engine Cutover:** **Blender `5.3.1` (`6dba84d904e6`)** — first full native build, audit, and dual-RTX-4090 OptiX render on Blender 5.3.1 (upgraded from 5.2.6 LTS)
- **Automated Gate:** **`83/83` checks PASS** (`0` collisions over 1,800 frames, `0.000 mm` look-down boot slide, `0` forbidden hands/limbs, `60` legal physical lights incl. `10` deceleration-driven brake lamps, `0.0979` stop worst bounce continuity, `533/533` hero seafood neon rays clear, `sweep_s = 99.3 s`)
- **Round Timing:** **`~185 min` total wall-clock** (includes Blender 5.3.1 cutover, natural boot proportion fix, and wet gravel asphalt pass; final `final.sh --fast` took **`528 s`** rendering 10× `1920×1080 @ 256 spp` hero EXRs; parallel 3-family top-tier blind panel + Open-Source Ecosystem Scout took **`~34 min`**)

---

## Calibrated Top-Tier Strictly Blind 3-Judge Scorecard (`Opus-R10` → `Opus-R11`)

*(All 3 independent model families audited strictly read-only and strictly blind to sibling judges at maximum reasoning tier against the `≥ 9.50 / 10` Dual-Axis DSLR Release Gate.)*

| Judge (Model Family & Tier) | Exterior (`R10 → R11`) | Interior (`R10 → R11`) | **Combined Visual (`Δ`)** | **Axis B Tech (`Δ`)** | Dual-Axis Gate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `8.38 → 8.43` (`+0.05`, Shot `03` **`8.83`**) | `8.23 → 8.40` (`+0.17`, `i01` **`8.50`** `+0.36`) | **`8.32 → 8.42`** (`+0.10`) | **`9.18 → 9.24`** (`+0.06`) | FAIL / FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `8.13 → 8.09` (`−0.04`) | `8.01 → 8.07` (`+0.06`) | **`8.09 → 8.08`** (`−0.01`) | **`9.10 → 9.15`** (`+0.05`) | FAIL / FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `7.93 → 7.77` (`−0.16`) | `7.69 → 7.85` (`+0.16`, `i01` **`8.15`** `+0.55`) | **`7.83 → 7.80`** (`−0.03`) | **`9.25 → 9.35`** (`+0.10`) | FAIL / FAIL |
| **Top-Tier 3-Judge Panel Mean** | `8.15 → 8.10` (`−0.05`) | **`7.98 → 8.11`** (`+0.13`) | **`8.08 → 8.10`** (`+0.02`, flat) | **`9.18 → 9.25`** (`+0.07`) | **FAIL / FAIL** |

> **Strategic Diagnostic:** `Opus-R11` delivered solid **Interior (`+0.13`)** and **Axis B (`+0.07`)** advances, yet combined visual movement plateaued (`+0.02`) because 3 exterior regressions wiped out the street gains — proving a classic **procedural local maximum** around `8.0–8.4 / 10`. This directly triggered the unanimous 4-agent **Open-Source Ecosystem Breakout Blueprint** ([`docs/reports/r12_ecosystem_blueprint.md`](https://github.com/sabrehagen/hong-kong-film-noir/blob/main/docs/reports/r12_ecosystem_blueprint.md)) for `Opus-R12`.

---

## Verified Wins in `Opus-R11`

- **Blender 5.3.1 Native Cutover (`83/83` Clean):** Full clean build, assembly (`6.2 s`, `3,172` objects, `28,026` instances, `5.50M` unique polys), dual-4090 `256 spp` OptiX rendering, and zero-regression 1,800-frame BVH sweep (`99.3 s`).
- **`#408` Interior Heritage Leap (`+0.13` mean; `i01` `+0.15` to `+0.55`):** Dining nook dressing, aligned grain direction across timber/wainscoting (`modules/interior.py`), and plum wallpaper refinement drove every judge higher on interiors (Astra `i01 = 8.50`, Neon `i01 = 8.15`).
- **Natural Boot Proportions (`f0744_dev.jpg`):** Shortened, fuller, naturally proportioned work boots under a lowered cargo trouser hem (`modules/body.py`), maintaining `0.000 mm` look-down foot slide.
- **Hero Neon & Pawn Craft (Shot `03` up to `8.83`):** Physical tube-distance neon falloff over dark enamel backings (`core/mats.py`, `modules/canopy.py`) plus hammered gilt detailing on the `永興大押` pawn coin.
- **Wet Street Craft & Motion Realism:** Undulating street surface (`modules/ground.py`), deceleration-driven physical vehicle brake lamps (`10` lamps verified against vehicle kinematics in `checks/audit.py`), merged headlamps, sewn ribbed umbrellas & wet PVC capes (`modules/people.py`), non-repeating rain, and CC0 `camera_shakify` hand-held micro-motion (`opus_build/core/shake.py` + `assets/shake/walk.json`).

---

## Three Regressions That Cancelled Exterior Gains

1. **Wet Road Reflection Collapse (`core/mats.py` `asphalt`):** `facets()` tilted the distant coat normal by up to **±36°** (`24° + 12°`) on a `0.006–0.024` mirror coat while draining `coat = 0.16` and dropping base `IOR = 1.22` (`F0 < 1%`), wiping out **77–86%** of Shot `04/05` neon reflections (`road_pct128` fell to `1.73%` vs Gold `9.21%` in `f1060` and `1.00%` vs `7.48%` in `f1150`).
2. **Static 4-Phase Wheel Spray Flipbook (`modules/atmos.py`):** The 74 MB static 4-phase triangle spray mesh exhibited a `31.5%` (`7.5 Hz`) drop-count pulse and excessive opacity/speed in Shots `04/05` while vanishing at Shot `01`.
3. **Over-Frosted Interior Door Glass (`door_glass`):** Excess roughness/frosting smeared `i02_kitchenette`'s center pane compared to the crisp frosted diamond-wire readability in Gold `hk_interior_v1`.

---

## Unanimous 4-Agent Open-Source Ecosystem Breakout Blueprint (`Opus-R12`)

Archived in full at [`docs/reports/r12_ecosystem_blueprint.md`](https://github.com/sabrehagen/hong-kong-film-noir/blob/main/docs/reports/r12_ecosystem_blueprint.md), targeting a decisive breakout from the `8.1` procedural plateau into `9.0+` 1:1 DSLR photorealism:

1. **Separated Flat Meshed Water Puddles + Blender 5.3.1 Adaptive Micropolygon Displacement:** Pair true flat/gently-rippled water sheets with Cycles 5.3.1 non-experimental Adaptive Subsurf + 4K/8K EXR/PNG CC0 asphalt, paver, concrete, wood, fabric, and leather maps (`Poly Haven` + `AmbientCG`) and oil-film `Thin Film Thickness`.
2. **Zero-`bpy.ops` Mantaflow Multi-Frame OpenVDB Steam & Lightweight Spray:** Bake real turbulent looping 90-frame OpenVDB sequences (`hawker_wok_steam`, `tyre_mist_wake`, `taxi_exhaust_plume`) via `cache_type='REPLAY'` + `frame_set()` (verified 100% `audit.py`-compliant) replacing static `smoke`/`smoke2` and the 74 MB flipbook.
3. **MakeHuman / MPFB2 CC0 Garments, Hair Curves & High-Res Self-Colliding Cloth:** Pure-NumPy `.mhclo` fitting (`pants01_cc0` `cortu_cargo_pants`, `shoes01_cc0`, `suits01/02_cc0`), Blender 5.3 Hair Curves, and crisp self-colliding cloth folds without Laplacian crease erasure.
4. **15–21 Poly Haven 4K CC0 Street & `#408` Heritage Models:** Drop real photogrammetry props (`propane_tank`, `fire_hydrant`, `korean_public_payphone_01`, `plastic_monobloc_chair_01`, `metal_stool_01`, `chinese_armchair/stool/screen_panels`, `vintage_radio_transceiver`, `old_tyre`, `rusted_wheel_rim_01`, `rubber_boots`) + `BAM_Decalit` / `texture_mixer` node groups.
5. **3D Neon Standoffs, GN Wet Beads & Blender 5.3.1 Native Optical Compositor:** Replace hand-rolled Gaussian halation with Blender 5.3.1's physically based Spencer `Fog Glow`, built-in `Film Grain` (`35 mm Portra 400`) + `.Halation 3.021` + Cycles `Transmission Dispersion` + `OpenDRT v1.0.0 Umbra`.

---

## Visual Evidence (`Opus-R11`, Blender 5.3.1, `1920×1080 @ 256 spp`)

### Exterior Contact Sheet (6 Hero Shots)
![Opus-R11 Exterior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r11/contact_sheet.jpg)

### Oriental Heritage `#408` Interior Contact Sheet (4 Hero Shots)
![Opus-R11 Interior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r11/interior_contact_sheet.jpg)

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R11` Right)
![Opus-R11 1:1 Surface Realism Crops](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r11/surface_crops_1to1.jpg)

### Natural Boot Proportion Fix (`f0744_dev.jpg`) & Opaque Rear Neon Steel Proof (`proof_seafood_rear.jpg`)
| Look-Down Boot Proportion Fix (`f0744_dev.jpg`) | Hero Neon Corroded Rear Steel Proof (`proof_seafood_rear.jpg`) |
| :---: | :---: |
| ![Opus-R11 Look-Down Boots](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r11/f0744_dev.jpg) | ![Opus-R11 Rear Neon Steel Proof](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r11/proof_seafood_rear.jpg) |

---

## Key Files Updated in This PR
- **`opus_build/` snapshot from `36f5a979`:** `33` source/config files updated across `core/`, `modules/`, `checks/`, `post/`, `render/` (including new `opus_build/core/shake.py` + `opus_build/assets/shake/walk.json`).
- **`docs/rounds/opus-r11/`:** `contact_sheet.jpg`, `interior_contact_sheet.jpg`, `surface_crops_1to1.jpg`, `f0744_dev.jpg`, `proof_seafood_rear.jpg`, `metrics.json`, `photometrics.json`, `bounce.json`.
- **`docs/reports/r12_ecosystem_blueprint.md`:** Full verified Open-Source Blender 5.3.1 Photorealism Breakout Blueprint for `Opus-R12`.
- **`README.md` & `docs/diagrams/hillclimb_judge_loop.png` (`FIG. 02`):** Updated showcase to `Opus-R11`, appended PRs `#15`–`#19` to the history table, linked the `Opus-R12` blueprint, and refreshed `FIG. 02` scores to `R11` (`8.42/9.24`, `8.08/9.15`, `7.80/9.35`, mean `8.10 / 9.25`).
