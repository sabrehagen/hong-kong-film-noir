# Opus-R16 on Blender 5.3.1 — Whole Wheel Arches, Struck Brass Coin, Open Gutter Mirrors, Hybrid `.tx` Cache & 101/101 Audit (8.83 Visual / 9.49 Technical)

- **Commit Archived:** `5c3f7f1eaa6d4cda1226fcb7e85f41fb8cc5d9af` (`2026-12-28 16:44:15 +1100`)
- **Engine:** **Blender `5.3.1` (`6dba84d904e6`)** (Cycles OptiX, Glass Dispersion + Rough Anisotropic Glass, Geometry Nodes `RasterizePoints` OpenVDB, Adaptive Micropolygon Displacement, Native Hair Curves, Hybrid `.tx` Mipmapped Texture Cache active on every still)
- **Automated Gate:** **`AUDIT CLEAN: 101/101 checks, 24/24 photometric gates`** (`+2` checks: `0°` taxi wheel-arch gap & `0` look-down kerb void patches; `+2` gates: `gutter reflections connected 744 = 41.9%` & `gutter emerald 744 = 3.51%`), `390/400` materials, `273` images (`2,748 MB` `.tx` cache on disk), `4.64M` unique polys (`4,637,376`), `3,391` objects, `28,454` instances, `38` Hair Curves heads (`705k` strands), `143` pedestrians, `58` vehicles, `46` umbrellas, `220.44 MB` Zstd libraries (`atmos_mb 5.33 MB`), `123.3 s` 1,800-frame CPU BVH sweep (`0` collisions, `0.000 mm` look-down boot slide, `0` forbidden limbs), **`porch_in 0.006` stop** (`0.0058`, worst bounce continuity `0.103 < 0.12` stop).
- **Intermediate Pass (`Opus-R15`, `d6f1210`):** Rebuilt the red taxi nose-to-tail in wet cherry lacquer, fixed floating tiles on the broken brick, restored the `#408` ink-wash scrolls, added vinyl capes, struck gilt coin, and hybrid `.tx` caching, and underwent an **8-judge + 8-cross-reviewer swarm diagnostic pass** whose cross-verified fixes landed cleanly in **`Opus-R16`**.
- **Release Gate Note:** `--gate` 1,800-frame motion proof remains pending before release (last full film pass: `R4`).

---

## Calibrated Top-Tier Strictly Blind 3-Judge Scorecard (`Opus-R14` → `Opus-R16`)

| Judge (Model Family & Tier) | **Combined Visual (`R14 → R16`, `Δ`)** | **Axis B Tech (`R14 → R16`, `Δ`)** | Dual-Axis Gate |
| :--- | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | **`8.77 → 9.01`** (**`+0.24`**, first `>9.00`!) | **`9.46 → 9.49`** (`+0.03`) | FAIL / FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | **`8.38 → 8.59`** (`+0.21`) | **`9.31 → 9.38`** (`+0.07`) | FAIL / FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | **`8.46 → 8.90`** (**`+0.44`**) | **`9.49 → 9.60`** (**`+0.11`**, PASS\*) | FAIL / PASS\* |
| **3-Family Panel Mean** | **`8.54 → 8.83`** (**`+0.30`**) | **`9.42 → 9.49`** (**`+0.07`**) | **Exterior `8.85` · Interior `8.82`** |

<sub>(<code>PASS*</code>: Axis B technical score ≥ 9.50; final release still requires Visual ≥ 9.50 and a fresh 1,800-frame <code>--gate</code> motion proof.)</sub>

---

## Per-Shot 3-Judge Means (All 10 Native `1920×1080` Hero Stills)

| Hero Shot | **R16 Panel Mean** |
| :--- | :---: |
| **Shot 03 (Overhead Neon Canopy)** | **`8.99`** |
| **i02 (Apartment #408 Kitchenette)** | **`8.92`** |
| **Shot 01 (Doorway Reveal)** | **`8.92`** |
| **Shot 02 (Pavement & Boots Look-Down)** | **`8.91`** |
| **i04 (Apartment #408 Doorway Threshold)** | **`8.85`** |
| **Shot 05 (Street Corridor & Hawker Stalls)** | **`8.83`** |
| **i01 (Apartment #408 Living Room)** | **`8.76`** |
| **Shot 04 (Street Panorama)** | **`8.76`** |
| **i03 (Apartment #408 Hallway)** | **`8.72`** |
| **Shot 06 (Apartment #408 Lookback)** | **`8.66`** |

---

## Key Verified Fixes Landed in `Opus-R16`

- **Red Taxi Rebuild, Whole Wheel Arches & Braking Spray (`modules/taxi.py`, `modules/vehicles.py`, `core/mats.py`, `checks/audit.py`):** Wet cherry lacquer, blazing square halogen lamps, ruby tails, real beads on glass and paint, closed wheel-arch lips (`taxi_arch_gap_degrees = 0` across all 4 arches), and braking wheel spray.
- **Struck Brass Coin & Double-Loop Gourd Neon (`modules/canopy.py`, `core/kit.py`, `assets/fonts/coin.otf`):** Crisp struck brass `永興大押` coin lettering and double-loop emerald gourd silhouette (`Shot 03` `8.99`).
- **Open Gutter Mirrors & Zero Kerb Voids (`modules/ground.py`, `core/mats.py`, `checks/report.py`, `checks/audit.py`):** Coherent gold, crimson, and emerald gutter reflections (`gutter reflections connected 744 = 41.9%`, `gutter emerald 744 = 3.51%`, `gutter glitter 744 = 25.0`) and `0` kerb void patches (`Shot 02` `8.91`).
- **Street Craft & `#408` Heritage Polish (`modules/people.py`, `modules/home.py`, `modules/interior.py`, `core/art_home.py`):** Longer glossy vinyl capes, zero floating tiles on `HOME_spall`, restored ink-wash scrolls, connected Chinese lattice, blue-and-white porcelain, and wider door glass wire.
- **Hybrid `.tx` Cache & Light Continuity (`core/texcache.py`, `render/shoot.py`, `render/bounce.py`, `render/vram.sh`):** Hybrid `.tx` cache active on every hero still (`2,748 MB`), named `llmctl` GPU reservations, and `porch_in_f874-894` light continuity tightened to **`0.0058` (`0.006`) stop** (worst move `0.103 < 0.12` stop).

---

## Visual Evidence (`Opus-R16`, Blender 5.3.1, `1920×1080`)

### Exterior Contact Sheet — `Shot 01 (Doorway Reveal)` through `Shot 06 (Apartment #408 Lookback)`
![Opus-R16 Exterior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/contact_sheet.jpg)

### Oriental Heritage `#408` Interior Contact Sheet — `i01 (Apartment #408 Living Room)` through `i04 (Apartment #408 Doorway Threshold)`
![Opus-R16 Interior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/interior_contact_sheet.jpg)

### Top Stills — `Shot 03 (Overhead Neon Canopy)` (`8.99`) & `Shot 01 (Doorway Reveal)` (`8.92`)
| `Shot 03 (Overhead Neon Canopy)` (`f0906_dev.jpg`) | `Shot 01 (Doorway Reveal)` (`f0540_dev.jpg`) |
| :---: | :---: |
| ![Opus-R16 Shot 03 Overhead Neon Canopy](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/f0906_dev.jpg) | ![Opus-R16 Shot 01 Doorway Reveal](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/f0540_dev.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (12 Panels: `Gold` Left vs. `Opus-R16` Right)
![Opus-R16 1:1 Surface Realism Crops](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/surface_crops_1to1.jpg)

### Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) & Opaque Rear Neon Steel Proof
| Labeled Glare & Film Grain A/B (`ab_optics_glare_grain.jpg`) | Hero Neon Corroded Rear Steel Proof (`proof_seafood_rear.jpg`) |
| :---: | :---: |
| ![Opus-R16 Optics A/B](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/ab_optics_glare_grain.jpg) | ![Opus-R16 Rear Neon Steel Proof](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r16/proof_seafood_rear.jpg) |

---

## Files Included in This PR
- **`opus_build/` snapshot (`5c3f7f1`):** 35 tracked source/config/font files updated/added (including `assets/fonts/coin.otf`), zero binaries/caches.
- **`docs/rounds/opus-r16/`:** 21 files matching `docs/rounds/opus-r14/` (10 hero stills, exterior/interior contact sheets, 1:1 crops JPG+PNG, optics A/B, rear sign proof, and 5 telemetry JSONs; max file `5.2 MiB`).
- **Evolution GIFs & Diagrams:** All 5 locked-camera evolution GIFs regenerated through `Opus-R16` (all `< 5.4 MB`), plus updated `docs/diagrams/*.svg`, `docs/diagrams/hillclimb_judge_loop.png` (`FIG. 02`), and `docs/diagrams/engineering_pipeline.png` (`FIG. 01`).
- **Docs:** Updated `README.md`, `docs/GALLERY.md`, `docs/HISTORY.md`, `docs/ARCHITECTURE.md`, and `docs/prs/pr_30_opus_r16.md`.
