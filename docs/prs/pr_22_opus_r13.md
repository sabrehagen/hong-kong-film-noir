# Stage 22: Opus-R13 on Blender 5.3.1 — Watertight Broken Brick, Cab Drivers, Dark Oxblood `#408` & 95/95 Audit

- **Commit Archived:** `992269eed9849266109447239561ba85e231c392` (`2026-12-27 14:51:05 +1100`)
- **Engine:** **Blender `5.3.1` (`6dba84d904e6`)** (Cycles OptiX, Adaptive Micropolygon Displacement, Native Hair Curves, Zero-`bpy.ops` Mantaflow OpenVDB with Wavelet Turbulence)
- **Automated Gate:** **`95/95` checks PASS**, **`18/18` photometric gates PASS** (`370/400` materials — `-20` via printed-card atlas `sg_cards`, `274` images, `4.41M` unique polys [`4,407,136`], `3,366` objects, `115,188` instances, `204.08 MB` Zstd libraries with `mod_atmos` at `14.75 MB`, `0` collisions over 1,800 frames, `0.000 mm` look-down boot slide, `0` forbidden hands/limbs, `0.1112` stop worst bounce continuity)
- **Single-GPU Telemetry (`final.sh --fast`, GPU 1 only — GPU 0 left untouched for LLM inference):**
  - **Total Wall-Clock:** **`2,876 s` (`47.9 min`)** · Peak VRAM: **`13,766 MiB`**
  - **Stage Breakdown:** Metering `1,111 s` · 10 Hero Stills `1,117 s` (`512 spp` interiors, `256 spp` exteriors) · Sign Rear Proof `10 s` · Bounce Continuity `199 s` · OIIO Grade `5 s` · Optics A/B (`Fog Glow` / `Film Grain`) `71 s` · Report & Photometric Gates `22 s` (1,800f BVH sweep `187.1 s` concurrent)

---

## Calibrated Top-Tier Strictly Blind 3-Judge Scorecard (`Opus-R12` → `Opus-R13`)

*(All 3 independent model families audited strictly read-only and strictly blind to sibling judges at maximum reasoning tier against the `≥ 9.50 / 10` Dual-Axis DSLR Release Gate.)*

| Judge (Model Family & Tier) | Exterior (`R13`) | Interior (`R13`) | **Combined Visual (`R12 → R13`, `Δ`)** | **Axis B Tech (`R12 → R13`, `Δ`)** | Dual-Axis Gate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `8.66` | `8.66` | **`8.54 → 8.66`** (`+0.12`) | **`9.36 → 9.44`** (`+0.08`) | FAIL / FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `8.27` | `8.28` | **`8.18 → 8.27`** (`+0.09`) | **`9.18 → 9.26`** (`+0.08`) | FAIL / FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `8.17` | `8.23` | **`7.97 → 8.19`** (`+0.22`) | **`9.40 → 9.48`** (`+0.08`) | FAIL / FAIL |
| **Top-Tier 3-Judge Panel Mean** | **`8.37`** (`+0.17`) | **`8.39`** (`+0.11`) | **`8.23 → 8.37`** (**`+0.14`**) | **`9.31 → 9.39`** (**`+0.08`**) | **FAIL** (`< 9.50`; `--gate` motion proof still R4) |

> **Milestone Result:** All three top-tier blind judges posted a **second consecutive unanimous dual-axis climb** (**`+0.14` Visual** and **`+0.08` Axis B**), with every judge now clearing **`≥ 9.26` Axis B** (and `Gemini Neon XHigh` reaching `9.48`) while recovering `Shot 06 (Apartment #408 Lookback)` by **`+0.74`** and pushing both exteriors (`8.37`) and `#408` interiors (`8.39`) to new calibrated highs.

---

## Verified Breakthroughs in `Opus-R13`

- **Watertight Broken-Brick `HOME_spall` Restored & Proved in the Picture (`core/patches.py`, `modules/home.py`):** Rebuilt `HOME_spall` as a single watertight manifold sheet and added an automated EXR `IndexOB` + `Depth` rendered-coverage gate across all 5 micropolygon relief sheets (`ROAD_asphalt`, `KERB_hero`, `HOME_spall`, `INT_tabletop`, `DOOR_paint`) — recovering **`+0.74`** on `Shot 06 (Apartment #408 Lookback)` with **`34,452` EXR pixels** and **`100%` rendered coverage**.
- **Human Taxi Driver at the Wheel Across Every Cab (`modules/taxi.py`, `modules/vehicles.py`, `modules/people.py`):** Seated a hands-on-wheel driver inside every Toyota Crown Comfort taxi (`driver_hands_on_wheel = 2`) alongside crisp body panel shut lines and Geometry Nodes rain beads across taxi roofs, bonnets, and windshields.
- **Oriental Heritage `#408` Interior Elevation (`modules/interior.py`, `core/art_home.py`, `core/mats.py`):** In `i01 (Apartment #408 Living Room)`, raised the seated POV knees into natural framing (**`1.20% / 1.18% → 2.58% / 2.62%`** at `f78`), deepened the rosewood wainscoting to rich dark oxblood lacquer, mounted CC0 Cleveland Museum scrolls, and added crocheted table/console lace. In `i02 (Apartment #408 Kitchenette)`, frosted diamond-wire door-glass glint climbed **`69 → 121`** (Gold `117.98`) with all 4 door-glass photometric gates PASS.
- **Dark Wet Asphalt, Soaked Shores, Gutter Grit & `18/18` Photometric Gates PASS (`modules/ground.py`, `checks/report.py`):** Expanded photometric validation from `12` to `18` automated gates — doubling gutter glitter in `Shot 02 (Pavement & Boots Look-Down)` (**`14 → 29`**, Gold `28`) while holding continuous wet reflections in `Shot 01 (Doorway Reveal)` (`14.98%`), `Shot 04 (Street Panorama)` (`8.03%`), `Shot 05 (Street Corridor & Hawker Stalls)` (`7.95%`), and `Shot 06 (Apartment #408 Lookback)` (`18.26%`).
- **Wavelet Mantaflow Steam, Cloth Hoods, Furnished Shops & Far-Window Rooms (`core/fluid.py`, `core/cloth.py`, `modules/farside.py`):** Added high-definition wavelet turbulence to looping Mantaflow hawker steam (`16` volumes, `mod_atmos` `14.75 MB`), draped self-colliding cloth hoods and canvas coats (`7` hooded figures, `0` hair pokes, `12.3 mm` min cover), furnished `GOLDEN DRAGON` and street-level shops, and added recessed interior rooms behind distant tong lau windows.
- **Material Budget Consolidation & 12-Panel 1:1 Inspection (`core/art.py`, `core/mats.py`, `checks/crops.py`):** Consolidated printed signs into the `sg_cards` atlas, dropping total materials **`390 → 370/400`** (`-20`) while expanding the native-grid 1:1 surface crop sheet from 9 to **12** diagnostic crops (adding broken brick, taxi nose/plate, and dining nook).

---

## Identified `Opus-R14` Targets

1. **Console Lace Clipping (`modules/interior.py:804, 844`):** Eliminate the lace overhang intersection on the `#408` console table in `i01 (Apartment #408 Living Room)`.
2. **Exhaust Shading (`core/mats.py:1623`):** Correct the salmon-red cast on taxi exhaust plumes to neutral warm-grey rain vapour.
3. **Taxi Roof Dome & Cab Glass Calibration:** Tone down the overly bright taxi roof dome and reduce mirror-flat clarity on cab glass across `Shot 01 (Doorway Reveal)`, `Shot 04 (Street Panorama)`, and `Shot 05 (Street Corridor & Hawker Stalls)`.
4. **Door-Glass & Pavement Specular Refinement:** Soften harsh door-glass glitter in `i03 (Apartment #408 Hallway)` and replace Voronoi confetti glitter on wet pavement in `Shot 02 (Pavement & Boots Look-Down)` with organic aggregate micro-specular breakup.
5. **Green-Neon, Grimy-Tube, Wet-Lettering & Unified-Raindrops Overhaul:** Upgrade neon glass tube grime, wet channel lettering, green-neon balance, and unified raindrop optics across `Shot 01 (Doorway Reveal)`, `Shot 03 (Overhead Neon Canopy)`, `Shot 04 (Street Panorama)`, and `Shot 05 (Street Corridor & Hawker Stalls)`.
6. **3-Judge Blender 5.3.1 Adoption Pack:** Adopt Blender 5.3.1's `.tx` mipmapped texture cache, Cycles Glass Dispersion, Rough Anisotropic Glass, `RasterizePoints`, `Miter Scale`, and OCIO `interop_id`.

---

## Visual Evidence (`Opus-R13`, Blender 5.3.1, `1920×1080`)

### Exterior Contact Sheet — `Shot 01 (Doorway Reveal)` through `Shot 06 (Apartment #408 Lookback)`
![Opus-R13 Exterior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/contact_sheet.jpg)

### Oriental Heritage `#408` Interior Contact Sheet — `i01 (Apartment #408 Living Room)` through `i04 (Apartment #408 Doorway Threshold)`
![Opus-R13 Interior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/interior_contact_sheet.jpg)

### 1:1 100%-Zoom Surface Realism Crops (12 Panels: `Gold` Left vs. `Opus-R13` Right)
![Opus-R13 1:1 Surface Realism Crops](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/surface_crops_1to1.jpg)

*(Lossless native PNG also archived at [`docs/rounds/opus-r13/surface_crops_1to1.png`](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/surface_crops_1to1.png).)*

### Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) & Opaque Rear Neon Steel Proof
| Labeled Glare & Film Grain A/B (`ab_optics_glare_grain.jpg`) | Hero Neon Corroded Rear Steel Proof (`proof_seafood_rear.jpg`) |
| :---: | :---: |
| ![Opus-R13 Optics A/B](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/ab_optics_glare_grain.jpg) | ![Opus-R13 Rear Neon Steel Proof](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r13/proof_seafood_rear.jpg) |

---

## Key Files Updated in This PR
- **`opus_build/` snapshot from `992269ee`:** `34` source/config files updated/added across `core/`, `modules/`, `checks/`, `post/`, `render/` — including new [`core/patches.py`](opus_build/core/patches.py) (EXR pass-index & depth rendered-coverage verification for all 5 micropolygon relief sheets).
- **`docs/rounds/opus-r13/`:** All 10 native `1920×1080` hero stills (`Shot 01 (Doorway Reveal)` `f0540_dev.jpg`, `Shot 02 (Pavement & Boots Look-Down)` `f0744_dev.jpg`, `Shot 03 (Overhead Neon Canopy)` `f0906_dev.jpg`, `Shot 04 (Street Panorama)` `f1060_dev.jpg`, `Shot 05 (Street Corridor & Hawker Stalls)` `f1150_dev.jpg`, `Shot 06 (Apartment #408 Lookback)` `f1260_dev.jpg`, `i01 (Apartment #408 Living Room)` `i01_living.jpg`, `i02 (Apartment #408 Kitchenette)` `i02_kitchenette.jpg`, `i03 (Apartment #408 Hallway)` `i03_hallway.jpg`, `i04 (Apartment #408 Doorway Threshold)` `i04_threshold.jpg`), `contact_sheet.jpg`, `interior_contact_sheet.jpg`, 12-panel `surface_crops_1to1.jpg` & lossless `surface_crops_1to1.png`, `ab_optics_glare_grain.jpg`, `proof_seafood_rear.jpg`, plus `metrics.json`, `photometrics.json`, `bounce.json`, `ab_optics.json`, and `camera_timeline.json`.
- **`README.md` & `docs/diagrams/hillclimb_judge_loop.png` (`FIG. 02`):** Updated visual showcase to `Opus-R13`, refreshed architecture module map (`53` Python files + `4` Bash scripts = `15,856 LOC`, `95/95` checks, `18/18` photometric gates), added PR `#22` to the history table, and updated `FIG. 02` scores to `R13` (`8.66/9.44`, `8.27/9.26`, `8.19/9.48`, mean `8.37 / 9.39`).
