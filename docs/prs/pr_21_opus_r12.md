# Stage 21: Opus-R12 on Blender 5.3.1 — Displaced Wet Asphalt, Mantaflow Steam, Fitted CC0 People & 94/94 Audit

- **Commit Archived:** `c3b24759048b2089d807bcd7f9ce4cf9a626ab3e` (`2026-12-27 09:16:10 +1100`)
- **Engine:** **Blender `5.3.1` (`6dba84d904e6`)** (Cycles OptiX, Adaptive Micropolygon Displacement, Native Hair Curves, Zero-`bpy.ops` Mantaflow OpenVDB)
- **Automated Gate:** **`94/94` checks PASS**, **`12/12` photometric gates PASS** (`390/400` materials, `4.12M` unique polys, `3,358` objects, `28,326` instances, `191.42 MB` Zstd libraries with `mod_atmos` slashed **`74 MB → 14.74 MB`**, `0` collisions over 1,800 frames, `0.000 mm` look-down boot slide, `0` forbidden hands/limbs, `0.083` stop worst bounce continuity)
- **Single-GPU Telemetry (`final.sh --fast`, GPU 1 only — GPU 0 left untouched for live LLM inference):**
  - **Total Wall-Clock:** **`1,809 s` (`30.2 min`)** · Peak VRAM: **`13,222 MiB`**
  - **Stage Breakdown:** Metering `894 s` · 10 Hero Stills `622 s` · Sign Rear Proof `9 s` · Bounce Continuity `184 s` · OIIO Grade `6 s` · Optics A/B (`Fog Glow` / `Film Grain`) `71 s` · Report & Photometric Gates `20 s` (1,800f BVH sweep `111.3 s` concurrent)

---

## Calibrated Top-Tier Strictly Blind 3-Judge Scorecard (`Opus-R11` → `Opus-R12`)

*(All 3 independent model families audited strictly read-only and strictly blind to sibling judges at maximum reasoning tier against the `≥ 9.50 / 10` Dual-Axis DSLR Release Gate.)*

| Judge (Model Family & Tier) | Exterior (`R12`) | Interior (`R12`) | **Combined Visual (`R11 → R12`, `Δ`)** | **Axis B Tech (`R11 → R12`, `Δ`)** | Dual-Axis Gate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `8.52` | `8.57` | **`8.42 → 8.54`** (`+0.12`) | **`9.24 → 9.36`** (`+0.12`) | FAIL / FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `8.16` | `8.21` | **`8.08 → 8.18`** (`+0.10`) | **`9.15 → 9.18`** (`+0.03`) | FAIL / FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `7.91` | `8.06` | **`7.80 → 7.97`** (`+0.17`) | **`9.35 → 9.40`** (`+0.05`) | FAIL / FAIL |
| **Top-Tier 3-Judge Panel Mean** | **`8.20`** (`+0.10`) | **`8.28`** (`+0.17`) | **`8.10 → 8.23`** (**`+0.13`**) | **`9.25 → 9.31`** (**`+0.06`**) | **FAIL** (`< 9.50`; `--gate` from R4) |

> **Milestone Result:** Every single top-tier blind judge scored **both** axes cleanly higher — breaking out of `Opus-R11`'s flat plateau (`+0.02`) with a unanimous **`+0.13` Visual** and **`+0.06` Axis B** leap despite catching a single Shot `06` geometry regression (`HOME_spall`) that cost ~`0.07` combined visual and ~`0.09` Axis B.

---

## Verified Breakthroughs in `Opus-R12`

- **Wet Road Reflection Rescue (`12/12` Photometric Gates PASS):** Displaced 4K CC0 asphalt (`AdaptiveSubsurf`) paired with separate flooded water hollows restored continuous vertical neon reflections across the entire street — Shot `04` (`f1060`): **`1.73% → 8.11%`** (Gold `9.21%`), Shot `05` (`f1150`): **`1.00% → 8.77%`** (Gold `7.48%`), Shot `06` (`f1260`): **`7.53% → 21.04%`** (Gold `17.82%`).
- **Zero-`bpy.ops` Mantaflow OpenVDB Steam & Drop-by-Drop GN Wheel Spray (`core/fluid.py`, `modules/atmos.py`):** Replaced static `smoke`/`smoke2` and the 74 MB flipbook with looping Mantaflow gas simulations (`16` volumes) and per-drop Geometry Nodes wheel spray (`1.8–4.3%` population swing across two full cycles, `0.991` speed ratio), cutting `mod_atmos.blend` from **`74 MB → 14.74 MB`** (`-80%`).
- **Photographed People in Fitted CC0 Garments & Native Hair Curves (`core/garments.py`, `modules/people.py`, `modules/body.py`):** Pure-NumPy MakeHuman CC0 `.mhclo` garment fitting (fitted cargo jeans, work shirts, coats; **Crop #3 micro-texture `0.67 → 1.00`**) + **`36` native Blender Hair Curves heads (`618,000` strands)** rooted strictly in each scalp with `0` hood pokes.
- **Refractive Neon Droplets & Wired Door-Glass Rescue:** Geometry Nodes `GN_WetCaps` refractive water beads on hero neon tubes (**Crop #2 micro-texture `0.69 → 1.02`**) and calibrated frosted diamond-wire glass in `i02`/`i03` (**`i03` micro-texture `1.02`**, **Crop #9 `0.64 → 1.06`**, all 4 door-glass photometric gates PASS).
- **Glowing Amber `#408` Dining-Nook Pendant (`PASS` 3/3 Judges):** Warm wall-throw illumination in `i01_living` with the ceramic vase cleanly unblown.
- **Evidence-Based Optics A/B (`checks/optics_ab.py`, `ab_optics_glare_grain.jpg`):** Benchmarked thinned linear OIIO halation (`0.259` Gold distance) head-to-head against Blender 5.3.1 `Fog Glow` (`0.246` matched / `0.254` neutral) and `Film Grain 35 mm Portra 400` (`1.218` — rejected for destroying texture detail `7.20 → 3.06`), locking thinned OIIO halation with full EXR/library provenance stamps (`core/assets.lock.json`, `94/94` checks).

---

## Caught Regression & Top 5 `Opus-R13` Priorities

### Unanimous EXR-Depth Catch (`HOME_spall` Regression)
All three blind judges independently caught via EXR depth/render inspection that `HOME_spall`'s adaptive-subdivision split left `~47k` loose vertices and caused the spalled plaster patch to vanish in Shot `06` (`-0.32` to `-0.36` on Shot `06`, costing ~`0.07` combined visual and ~`0.09` Axis B).

### Top 5 Priorities Carried Forward into `Opus-R13`
1. **Single-Manifold `HOME_spall` + Rendered-Coverage Gate:** Rebuild `HOME_spall` as a single watertight manifold mesh and add a rendered-coverage check in `checks/audit.py` so displaced hero overlays can never vanish silently.
2. **Unified Wet-Ground Film, Ripples, Gritty Kerb & Doorway Rain Curtain:** Blend dry/wet asphalt seams smoothly, add subtle raindrop ring ripples, boost kerbstone aggregate grit (`Crop #4` `0.786 → 0.88+`), and sharpen the exterior doorway rain curtain.
3. **Hero Hawker Skin, Cloth-Sim Hoods & Wavelet Steam:** Upgrade close-up hawker skin shading & draped cloth-simulated hoods alongside higher-definition wavelet turbulence on Mantaflow wok steam (`Crop #5` `0.648 → 0.88+`).
4. **Hero Taxi Resurfacing, GN Rain Beads & Shot `01` Plate Crispness:** Refine Crown Comfort bodywork shading, add Geometry Nodes rain beads on bonnet/roof/glass, and sharpen Shot `01` license-plate legibility.
5. **Dark Oxblood `#408` Lacquer, CC0 Museum Scans, Nook Polish & Parallax Canyon Windows:** Deepen `#408` rosewood/oxblood lacquer grain (`Crop #7` `0.485 → 0.88+`), integrate additional scanned Poly Haven heritage props, polish the dining nook, and add parallax-interior depth behind distant canyon windows.

---

## Visual Evidence (`Opus-R12`, Blender 5.3.1, `1920×1080`)

### Exterior Contact Sheet (6 Hero Shots)
![Opus-R12 Exterior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/contact_sheet.jpg)

### Oriental Heritage `#408` Interior Contact Sheet (4 Hero Shots)
![Opus-R12 Interior Contact Sheet](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/interior_contact_sheet.jpg)

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R12` Right)
![Opus-R12 1:1 Surface Realism Crops](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/surface_crops_1to1.jpg)

*(Lossless native PNG also archived at [`docs/rounds/opus-r12/surface_crops_1to1.png`](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/surface_crops_1to1.png).)*

### Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) & Opaque Rear Neon Steel Proof
| Labeled Glare & Film Grain A/B (`ab_optics_glare_grain.jpg`) | Hero Neon Corroded Rear Steel Proof (`proof_seafood_rear.jpg`) |
| :---: | :---: |
| ![Opus-R12 Optics A/B](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/ab_optics_glare_grain.jpg) | ![Opus-R12 Rear Neon Steel Proof](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/rounds/opus-r12/proof_seafood_rear.jpg) |

---

## Key Files Updated in This PR
- **`opus_build/` snapshot from `c3b24759`:** `49` source/config files updated/added/removed across `core/`, `modules/`, `checks/`, `post/`, `render/` — including new `core/fluid.py` (replacing `core/plumes.py`), `core/fetch.py`, `core/garments.py`, `core/assets.lock.json`, `checks/optics_ab.py`, and `checks/road.py`.
- **`docs/rounds/opus-r12/`:** All 10 hero stills (`f0540_dev`..`f1260_dev`, `i01_living`..`i04_threshold`), `contact_sheet.jpg`, `interior_contact_sheet.jpg`, `surface_crops_1to1.jpg` & lossless `surface_crops_1to1.png`, `ab_optics_glare_grain.jpg`, `proof_seafood_rear.jpg`, plus `metrics.json`, `photometrics.json`, `bounce.json`, `ab_optics.json`, and `camera_timeline.json`.
- **`README.md` & `docs/diagrams/hillclimb_judge_loop.png` (`FIG. 02`):** Updated visual showcase to `Opus-R12`, refreshed architecture module map (`52` Python files + `4` Bash scripts = `15,170 LOC`, `94/94` checks), added PRs `#20` & `#21` to the history table, and updated `FIG. 02` scores to `R12` (`8.54/9.36`, `8.18/9.18`, `7.97/9.40`, mean `8.23 / 9.31`).
