# Stage 25: Opus-R14 on Blender 5.3.1 — Slim Dirty Green Neon, Wet Lettering & 3D Rain Runs, Rolled Dispersion Door Glass, `RasterizePoints` Tyre Mist & 99/99 Audit

- **Commit Archived:** `8f153b989dc0b3e4021def52ea124d05f624872e` (`2026-12-27 22:37:18 +1100`)
- **Engine:** **Blender `5.3.1` (`6dba84d904e6`)** (Cycles OptiX, Cycles Glass Dispersion + Rough Anisotropic Glass, Geometry Nodes `RasterizePoints` OpenVDB, Adaptive Micropolygon Displacement, Native Hair Curves, `.tx` Mipmapped Texture Cache)
- **Automated Gate:** **`99/99` checks PASS** (`+4`: OCIO `interop_id`, `.tx` SHA-256 cache freshness, `RasterizePoints` tyre mist, BVH lace clearance), **`22/22` photometric gates PASS** (`+4`: hallway door-glass spread/median/fine & Shot 04 road median), `372/400` materials, `274` images, `4.45M` unique polys (`4,445,281`), `3,378` objects, `28,334` instances (instanced rain, zero `RealizeInstances`), `214.68 MB` Zstd libraries with **`mod_atmos` slashed `14.75 → 4.38 MB`** (`8` volumes, `8` `RasterizePoints` mist wheels, `0.4%` frame-to-frame stability), `0` collisions over 1,800 frames, `0.000 mm` look-down boot slide, `0` forbidden hands/limbs, `0.0921` stop worst bounce continuity
- **Timing & `.tx` VRAM Telemetry (`final.sh --fast`):**
  - **Active Render Wall-Clock:** **`3,161 s` (`52.7 min`)** on single GPU 0 (an external session outside the gateway occupied GPU 1 and was left untouched); prior dual-GPU R14 pass completed in **`2,059 s` (`34.3 min`)**, with the 1,800-frame CPU BVH sweep running concurrently in **`131.7 s`**.
  - **`.tx` Texture Cache Telemetry (`core/texcache.py`, `2,929 MB` on disk across 274 images):** Drops Shot 06 (`Apartment #408 Lookback`) frame VRAM from **`13.9 GB → 9.8 GB` (`-4.1 GB`)**. Used on metering & bounce passes; final hero stills rendered with native textures (`14.0 GB` peak) after A/B testing exposed a `6–9%` fine-texture drop on Crop #3 (`denim_fabric_06`) — diagnosed by all 3 judges for a zero-loss hybrid `.tx` fix in `Opus-R15`.
  - **GPU Reservation (`render/vram.sh`):** Integrated `llmctl gpu reserve` / `release` with retry handling across gateway restarts so local LLMs unload cleanly before renders and restore automatically on exit.

---

## Calibrated Top-Tier Strictly Blind 3-Judge Scorecard (`Opus-R13` → `Opus-R14`)

*(All 3 independent model families audited strictly read-only and strictly blind to sibling judges at maximum reasoning tier against the `≥ 9.50 / 10` Dual-Axis DSLR Release Gate.)*

| Judge (Model Family & Tier) | Exterior (`R14`) | Interior (`R14`) | **Combined Visual (`R13 → R14`, `Δ`)** | **Axis B Tech (`R13 → R14`, `Δ`)** | Dual-Axis Gate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `8.74` | `8.80` | **`8.66 → 8.77`** (`+0.11`) | **`9.44 → 9.46`** (`+0.02`) | FAIL / FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `8.36` | `8.42` | **`8.27 → 8.38`** (`+0.11`) | **`9.26 → 9.31`** (`+0.05`) | FAIL / FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `8.43` | `8.51` | **`8.19 → 8.46`** (`+0.27`) | **`9.48 → 9.49`** (`+0.01`) | FAIL / FAIL |
| **Top-Tier 3-Judge Panel Mean** | **`8.51`** (`+0.14`) | **`8.58`** (`+0.19`) | **`8.37 → 8.54`** (**`+0.16`**) | **`9.39 → 9.42`** (**`+0.03`**) | **FAIL** (`< 9.50`; `--gate` motion proof still R4) |

> **Milestone Result:** **Third consecutive unanimous dual-axis climb** (**`+0.16` Combined Visual**, largest calibrated jump since R9; **`+0.03` Axis B** with `Gemini Neon XHigh` at `9.49` and `GPT-6.3-Astra high` at `9.46`, capped below `9.50` pending a fresh 1,800-frame `--gate` motion proof). `Shot 03 (Overhead Neon Canopy)` broke **`9.04`** on Judge #1 (`8.86` panel mean, **`+0.35`**) and `i03 (Apartment #408 Hallway)` jumped **`+0.30`** to `8.56`.

---

## Per-Shot 3-Judge Breakdown (All 10 Native `1920×1080` Hero Stills)

| Hero Shot | Judge #1 (`Astra hi`) | Judge #2 (`Opus xhi`) | Judge #3 (`Neon XHi`) | **R14 Panel Mean** | `R13 → R14 Δ` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Shot 01 (Doorway Reveal)** | `8.74` | `8.38` | `8.20` | **`8.44`** | `+0.09` |
| **Shot 02 (Pavement & Boots Look-Down)** | `8.79` | `8.30` | `8.40` | **`8.50`** | `+0.18` |
| **Shot 03 (Overhead Neon Canopy)** | `9.04` | `8.68` | `8.85` | **`8.86`** | **`+0.35`** |
| **Shot 04 (Street Panorama)** | `8.64` | `8.35` | `8.25` | **`8.41`** | `+0.24` |
| **Shot 05 (Street Corridor & Hawker Stalls)** | `8.67` | `8.38` | `8.45` | **`8.50`** | `+0.07` |
| **Shot 06 (Apartment #408 Lookback)** | `8.58` | `8.08` | `8.40` | **`8.35`** | `-0.07` |
| **i01 (Apartment #408 Living Room)** | `8.65` | `8.30` | `8.35` | **`8.43`** | `-0.03` |
| **i02 (Apartment #408 Kitchenette)** | `8.99` | `8.55` | `8.65` | **`8.73`** | `+0.19` |
| **i03 (Apartment #408 Hallway)** | `8.74` | `8.40` | `8.55` | **`8.56`** | **`+0.30`** |
| **i04 (Apartment #408 Doorway Threshold)** | `8.82` | `8.42` | `8.50` | **`8.58`** | **`+0.29`** |

---

## Verified Breakthroughs in `Opus-R14`

- **Slim Weathered Green Neon & Wet Lettering + 3D Rain Runs (`core/kit.py`, `core/water.py`, `core/mats.py`, `modules/canopy.py`):** Replaced thick mint-pastel border tubes with slim `17 mm` joined-length neon glass, rear-only glass standoffs, sparse staggered silicone sleeves, and a dark enamel inter-tube gap (**gap luminance `207 → 76/255`**), while layering physical 3D sessile drops & vertical water runs (`core/water.py`) and wet clearcoat directly over `JENEY LOBSTER SEAFOOD` and `GOLDEN DRAGON` lettering — propelling **`Shot 03 (Overhead Neon Canopy)` `+0.35` to `8.86`** (`Crop #2 1.02 → 1.11`).
- **Rolled Dispersion & Anisotropic Wired Door Glass (`core/mats.py`, `checks/report.py`):** Eliminated R13's crinkled foil-confetti glare using Blender 5.3.1 `ShaderNodeBsdfGlass` Dispersion + Rough Anisotropic vertical rolling, producing soft upright neon transmission bloom in **`i03 (Apartment #408 Hallway)` (`+0.30` to `8.56`)** and **`i02 (Apartment #408 Kitchenette)` (`+0.19` to `8.73`, `median 66` vs Gold `67`, `soft_std 24.97` vs Gold `25.33`)**, backed by 3 new hallway glass photometric gates.
- **Physical 3D Raindrops on `#408` Panes & Taxis + Instanced Rain (`core/water.py`, `modules/home.py`, `modules/vehicles.py`, `modules/atmos.py`):** Applied unified `core/water.py` droplets and vertical runs across `#408` living-room panes (`RAIN_pane_L/R`), neon faces, and cab glass, while replacing realized rain geometry with true instances (`115,188 → 28,334` instances, zero `RealizeInstances`).
- **Geometry Nodes `RasterizePoints` OpenVDB Tyre Mist & Wispy Exhaust (`modules/atmos.py`, `core/mats.py`):** Replaced heavy static tyre-spray grids with street-space `RasterizePoints` OpenVDB mist behind all 8 hero wheels (`0.4%` frame-to-frame stability, slashing **`mod_atmos.blend` `14.75 → 4.38 MB`**) and corrected taxi exhaust from heavy salmon-brown to realistic wispy cool-grey rain vapour (`Shot 05`, `dens 20 → 6`).
- **Furnished Shops, Calmer Cab Dome, Clean Lace & `llmctl` GPU Reservations (`modules/farside.py`, `modules/interior.py`, `core/rig.py`, `render/vram.sh`):** Populated Wing On pharmacy with white-coated staff (`Shot 01`), toned down taxi interior dome light (`5.5 → 3.4 W`), cleared console/chest lace from all furniture geometry (`4` BVH-checked lace cloths), and added resilient `llmctl` GPU claim/release hygiene.

---

## Unanimous `Opus-R15` Breakout Priorities

All three blind judges independently converged on the same root causes holding visual scores in the mid-`8.5` range and capping Axis B below `9.50`:

1. **Hero Red Taxi Rebuild (`#1 P0` across Shots `01`, `04`, `05`, `i04`, Crop #11):** Fix `4.3–4.6 px` motion smear on `KF 3627` at `f0540` (`core/drive.py:60` departure timing), restore deep wet cherry-crimson clearcoat + merged `6–10 mm` hood/boot rain droplets (`core/mats.py:1238-1244`, `modules/vehicles.py:140`), remove frosted beige diffuse from `lamp_glass` for blazing crystal-clear fluted halogen headlamps (`median 202 → ~243`) + forward road beam + brighter ruby tail lamps, and sharpen Crown Comfort nose geometry (twin bonnet creases, mirror-chrome grille over black throat, corrected bumper split with lower intake, compact rectangular fender mirrors, wider wheel track).
2. **Shot 06 (`Apartment #408 Lookback`) Floating Tile-Shard Bug (`modules/home.py:93, 98`) & `i01` Wall Paintings:** Fix the `near` boundary predicate placing floating tile triangles inside the exposed brick hole (`+0.15` on Shot 06 / Crop #10), upgrade exposed brick to craggy wet relief with recessed dark mortar, weather the kerbside fish boxes, and restore the user-locked `Opus-R12` ink-wash (`shanshui`) vertical scroll & dining-nook painting in `i01` (keeping the `Opus-R13` museum painting in `i02`).
3. **Shot 02 (`Pavement & Boots Look-Down`) Coherent Liquid Gutter & Road Sheen (`core/mats.py:109, 627-655`):** Cut high-frequency `meniscus`/noise chatter in pooled gutter water by `~60–75%` so broad liquid crimson/emerald reflection ribbons cohere cleanly (recovering largest connected reflection component from `9.3% → ~35%` and emerald flux), and lift `Shot 04` near-lane road median (`43 → ~56–60`, Gold `60`).
4. **Hawker Stall, Wet PVC Ponchos & Layered Steam (`Shot 05`, Crop #5 `0.61 → ≥ 0.85`):** Rebuild rain ponchos as glossy wet translucent thin-wall PVC with crisp specular folds (`core/mats.py:509`), vary patron poses/footwear, orient the vendor toward the pans, glaze the food/tins, and layer neon-lit warm steam around the cart.
5. **Hybrid Selective `.tx` Texture Cache & Armchair Lace Audit Tightening (`core/texcache.py`, `render/shoot.py:126`, `modules/interior.py:470`, `checks/audit.py:708`):** Pre-bake nonlinear `twill` weave/flecks + switch to normal map, exclude the `~6–12` close-up foreground maps (`< 450 MB`) from `.tx` generation (with `lanczos3` mips for the remaining ~264 textures), and re-enable `use_texture_cache = True` on final stills to keep **`~3.8–4.0 GB` VRAM savings with `< 1%` Crop #3 loss**; settle the `12 mm` hovering armchair lace crest and remove the `INT_armchair` audit exemption.
6. **Fresh 1,800-Frame `--gate` Motion Proof (`render/final.sh`, `render/vram.sh`):** Run chunked `--gate` verification across all 1,800 frames on the current Blender 5.3.1 master (updating the stale R4 proof) to unlock **`Axis B ≥ 9.50`**.

---

## Visual Evidence (`Opus-R14`, Blender 5.3.1, `1920×1080`)

### Exterior Contact Sheet — `Shot 01 (Doorway Reveal)` through `Shot 06 (Apartment #408 Lookback)`
![Opus-R14 Exterior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/contact_sheet.jpg)

### Oriental Heritage `#408` Interior Contact Sheet — `i01 (Apartment #408 Living Room)` through `i04 (Apartment #408 Doorway Threshold)`
![Opus-R14 Interior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/interior_contact_sheet.jpg)

### Top Breakout Stills — `Shot 03 (Overhead Neon Canopy)` (`8.86`, `+0.35`) & `i03 (Apartment #408 Hallway)` (`8.56`, `+0.30`)
| `Shot 03 (Overhead Neon Canopy)` (`f0906_dev.jpg`) | `i03 (Apartment #408 Hallway)` (`i03_hallway.jpg`) |
| :---: | :---: |
| ![Opus-R14 Shot 03 Overhead Neon Canopy](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/f0906_dev.jpg) | ![Opus-R14 i03 Apartment 408 Hallway](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/i03_hallway.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (12 Panels: `Gold` Left vs. `Opus-R14` Right)
![Opus-R14 1:1 Surface Realism Crops](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/surface_crops_1to1.jpg)

*(Lossless native PNG also archived at [`docs/rounds/opus-r14/surface_crops_1to1.png`](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/surface_crops_1to1.png).)*

### Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) & Opaque Rear Neon Steel Proof
| Labeled Glare & Film Grain A/B (`ab_optics_glare_grain.jpg`) | Hero Neon Corroded Rear Steel Proof (`proof_seafood_rear.jpg`) |
| :---: | :---: |
| ![Opus-R14 Optics A/B](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/ab_optics_glare_grain.jpg) | ![Opus-R14 Rear Neon Steel Proof](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r14/proof_seafood_rear.jpg) |

---

## Key Files Updated in This PR
- **`opus_build/` snapshot from `8f153b98`:** `38` tracked source/config files updated/added across `core/`, `modules/`, `checks/`, `post/`, `render/` — including new [`core/texcache.py`](opus_build/core/texcache.py), [`core/water.py`](opus_build/core/water.py), and `llmctl`-guarded [`render/vram.sh`](opus_build/render/vram.sh).
- **`docs/rounds/opus-r14/`:** All 10 native `1920×1080` hero stills (`f0540_dev.jpg`, `f0744_dev.jpg`, `f0906_dev.jpg`, `f1060_dev.jpg`, `f1150_dev.jpg`, `f1260_dev.jpg`, `i01_living.jpg`, `i02_kitchenette.jpg`, `i03_hallway.jpg`, `i04_threshold.jpg`), `contact_sheet.jpg`, `interior_contact_sheet.jpg`, 12-panel `surface_crops_1to1.jpg` & lossless `surface_crops_1to1.png`, `ab_optics_glare_grain.jpg`, `proof_seafood_rear.jpg`, plus `metrics.json`, `photometrics.json`, `bounce.json`, `ab_optics.json`, and `camera_timeline.json`.
- **Evolution GIFs, `FIG. 02` & `README.md`:** Appended `Opus-R14 (Latest)` to [`scripts/generate_progression_gif.py`](scripts/generate_progression_gif.py) and regenerated all 5 locked-camera GIFs (`0.70 s` cadence, `1.4 s` / `2.8 s` bookends, all `< 8.0 MB`), updated [`scripts/generate_diagrams.py`](scripts/generate_diagrams.py) & `docs/diagrams/hillclimb_judge_loop.png` (`8.54 / 9.42`, `+0.16 / +0.03`), and refreshed `README.md` showcase, architecture map (`55` Python files + `4` Bash scripts = `16,320 LOC`, `99/99` checks, `22/22` gates), and Section 5 history table.
