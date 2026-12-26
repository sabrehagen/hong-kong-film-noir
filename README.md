# Hong Kong Film Noir — Deterministic Blender 5.2.6 POV Film & Multi-Model Hill Climbing

An unbroken **60-second (`1,800 frames`, `30 fps`, `1920×1080`) first-person POV film** built **100% programmatically in Python for Blender 5.2.6 LTS Cycles** — following a private detective leaving a dimly lit Oriental heritage Kowloon apartment (`#408`) at night, stepping out into a rain-drenched Mong Kok neon street bustling with Crown Comfort taxis, hawker stalls, and umbrella crowds, and walking back indoors.

Every stage of this project — from the original [`backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) adaptation and `GPT-6.3-Astra` Gold References through 12 rounds of the Neon track, a clean-sheet rebuild by `Claude Opus 5.6 (xhigh)`, a **3-family reasoning-tier judge calibration study**, human-eye & whole-scene systemic audits, spatial Film Noir audio, and open-source rendering evaluations (`OpenDRT`, `Camera Shakify`) — is archived chronologically as inspectable Pull Requests (**PR #1 → PR #14**).

---

## Visual Showcase — Gold References vs. Latest Build (`Opus-R10`)

### Exterior Mong Kok Street (6 Hero Shots)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R10`, `1920×1080 @ 128 spp`) |
| :---: | :---: |
| ![Exterior Gold Reference](docs/references/hk_v2/contact_sheet.jpg) | ![Opus-R10 Exterior Contact Sheet](docs/rounds/opus-r10/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R10`, `1920×1080 @ 128 spp`) |
| :---: | :---: |
| ![Interior Gold Reference](docs/references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R10 Interior Contact Sheet](docs/rounds/opus-r10/interior_contact_sheet.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R10` Right)
![Opus-R10 1:1 Surface Realism Crops](docs/rounds/opus-r10/surface_crops_1to1.jpg)

### 6-Second Pedestrian Walking GPU Preview (`f1030–f1209`) & `OpenDRT v1.0.0` vs. `AgX` A/B Test
| 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) | `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` |
| :---: | :---: |
| ![6s Walking Stride Strip](docs/rounds/opus-r10/walk_stride_strip.jpg) | ![OpenDRT vs AgX A/B](docs/rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) |

---

## 1. Origin, Concept & Film Rules

Inspired by [`RezAIT00/agent-demos/prompts/backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov), we set out to recreate the entire single-take first-person POV concept locally in **Blender 5.2.6 LTS Cycles** — transformed into a rain-soaked nighttime **Hong Kong Film Noir** walk:

- **Format:** Unbroken 60.0-second single-camera shot (`1,800 frames`, `30 fps`, `1920×1080`, `48 kHz` stereo spatial soundscape + Film Noir private-detective voiceover).
- **Hard Continuity Rules ([CONTRACT.md](CONTRACT.md)):**
  1. **First-Person Only:** Every frame (`1..1800`) is filmed strictly through the `EYE` camera with natural vestibulo-ocular stabilized walking gait, gaze-led saccadic turns, seated knees on opening (`f1–f220`), planted zero-slide look-down boots (`0.000 mm` slide over `f678–f813`), and 11 natural + 1 slow closing physiological eye blinks (kept open on all 10 hero frames).
  2. **Zero Hands in Frame:** Hands, wrists, forearms, sleeves, and the turning door handle are strictly excluded from all 1,800 frames (and reflections), verified geometrically across the entire timeline.
  3. **Locked Easter Egg (`海鮮酒家 / JENEY LOBSTER SEAFOOD`):** Plumb vertical (`up.z = 1.0`), 100% unclipped (`533/533` rays clear in Shots `01`, `03`, `04`, and `i04`), mounted on one side of the street only, backed by an opaque corroded dark-steel rear casing (verified visually every round via `proof_seafood_rear.jpg`), with distinct `金龍酒家 / GOLDEN DRAGON` signage down the corridor in Shot `05`.
  4. **Gold References Are Stylistic & Photorealism Benchmarks:** Used to ground wet-surface optics, micro-texture, lighting, and Hong Kong vernacular craft — not as rigid pixel-clone cutouts.

---

## 2. Gold Reference Generation (`GPT-6.3-Astra`)

Before writing scene geometry, we generated and iteratively critiqued photorealistic visual reference suites using `GPT-6.3-Astra`'s built-in image generation:

1. **Initial Generic Night Neon (`references/approved`, Dec 23):** 6 `1672×941` PNGs establishing the apartment → neon street narrative (`v1 → v2`, reviewed to `9.5/10`).
2. **Downtown Hong Kong Pivot (`docs/references/hk_v1/`, Dec 23):** Following user critique that generic cyberpunk lacked authenticity, `GPT-6.3-Astra (high)` generated 6 Hong Kong street references + reconstruction notes (`BLENDER_NOTES.md`), driving 7 hill-climbing rounds (`4.9 → 7.8 / 10`).
3. **Locked Exterior Gold Suite — Busy Mong Kok (`docs/references/hk_v2/`, Dec 24):** Incorporating user feedback on authentic `200×100 mm` Hong Kong Eco-Pavers, `渠務署 DSD` drains, dark utility cargo trousers & trail boots, **Toyota Crown Comfort YXS10** taxis with chrome fender mirrors, and bustling steaming hawker stalls with wet-poncho crowds (`6 × 1664×936` PNGs + `2400×900` contact sheet + `BLENDER_NOTES.md` + `PROMPTS.md`).
4. **Locked Oriental Heritage `#408` Interior Gold Suite (`docs/references/hk_interior_v1/`, Dec 25):** `GPT-6.3-Astra (medium)` generated 4 cohesive `1664×936` interior views (seated living room, kitchenette, entrance hallway, doorway threshold) featuring aged ivory plum-blossom (`梅花`) wallpaper, `900 mm` lacquered rosewood wainscoting, stepped Chinese lattice fretwork, herringbone teak flooring, octagonal foyer tiles, scalloped brass sconces, red-and-gold `福` plaque, and a chipped bottle-green frosted diamond-wire door seamlessly aligned into exterior Shot `01`.

---

## 3. Deterministic Clean-Sheet Blender Architecture (`opus_build/`)

After a 12-round Neon track (`v2-R1` → `v2-R12`) established modern Blender 5.2.6 engineering practices (slashing `20,990 → 2,327` objects via Geometry Nodes, Zstd compression, and `0` raytraced shader AO), we ran a clean-sheet benchmark where **`Claude Opus 5.6 (xhigh)`** built a fresh modular generator under [`opus_build/`](opus_build/) from scratch. After 2 hill-climb rounds (`Opus-R2`), the clean-sheet architecture beat 12-round Neon **unanimously 3–0** (`7.94` vs `7.39` Visual; `9.43` vs `9.25` Technical) and became the sole production codebase.

```mermaid
flowchart LR
    A["Core Spec & Provenance<br/>world.py · rig.py · manifest.py"] --> B["Procedural Art & Assets<br/>art.py · art_home.py · vendor.py"]
    B --> C["Parallel Module Builders<br/>home · interior · ground · canopy ·<br/>farside · stalls · taxi · buses · people · atmos · body"]
    C --> D["Linked Master Assembly<br/>render/assemble.py → master.blend (Zstd)"]
    D --> E["Dual RTX 4090 OptiX<br/>shoot.sh (10x 1080p 128 spp EXRs)"]
    D --> F["82-Check Automated Audit<br/>audit.py + sweep.py (1800f BVH) + bounce.py"]
    E --> G["Linear Grading & Crops<br/>post/grade.py + checks/crops.py + report.py"]
    F --> H["3-Family Top-Tier Blind Judges<br/>Astra (high) · Opus (xhigh) · Neon (XHigh)"]
    G --> H
    H -->|"Ranked Visual & Axis B Spec"| C
```

### Key Architectural Principles (Enforced by `opus_build/checks/audit.py` — 82 Checks at `Opus-R10`)
- **Zero Manual GUI Edits:** Every mesh, shader, procedural artwork, gait curve, vehicle trajectory, cloth drape, and Cycles setting is generated deterministically in Python (`opus_build/render/final.sh`).
- **AST Import-Closure Provenance (`core/manifest.py`):** Computes SHA-256 hashes over every module, its transitive Python AST imports, fonts, vendored CC0 textures, `master.blend`, and render/grade scripts — preventing stale `.blend` or EXR reuse across rounds.
- **Physical Lighting & Material Hygiene:** Zero raytraced `ShaderNodeAmbientOcclusion`, zero drivers, zero coincident faces, `≤ 6` diffuse-only fills, real physical neon tubes & shop interiors driving wet-asphalt speculars, and dual-endpoint `bounce.py` light-continuity checks (`< 0.12` stop max tile delta across off-camera set-piece transitions).
- **1,800-Frame Stride-1 Geometric & Kinematic Verification (`checks/sweep.py`):** Sweeps every vehicle, parked scooter, pedestrian, carried crate, swaying umbrella canopy, POV leg/boot, door swing, and camera clearance across all 1,800 frames in `~76–130 s` (`0` collisions, `0.000 mm` look-down foot slide, `0.062°` max rear-axle slip, `0.198 m` min camera clearance, `533/533` hero-sign rays clear).
- **18× Faster `--fast` vs. `--gate` Pipeline (`Opus-R5+`):** Look-dev rounds run `--fast` (`~4–6 min` for all 10 `1920×1080 @ 128 spp` stills + parallel grading + concurrent 1,800-frame geometry sweep + 1:1 native-grid surface crops), reserving full 1,800-frame motion-stability rendering (`checks/motion.py`) for `--gate` release candidates.

---

## 4. Multi-Model Hill-Climbing Methodology & Strict Blind Tri-Judge Strategy

### Dedicated Builder vs. Strictly Blind 3-Family Panel
- **Single Dedicated Builder:** `Claude Opus 5.6 (xhigh)` owns all Blender scene engineering inside `opus_build/`, receiving unified, evidence-backed specifications synthesized after each judging cycle.
- **Three Independent Model-Family Judges:** Every round is audited in parallel by three separate model families — strictly read-only, strictly blind to sibling judges, inspecting all 10 full-resolution `1920×1080` renders, native-grid 1:1 surface crops (`surface_crops_1to1.jpg`), `proof_seafood_rear.jpg`, metrics/photometrics, and source code:
  1. **Judge #1:** `GPT-6.3-Astra (high)`
  2. **Judge #2:** `Claude Opus 5.6 (xhigh)`
  3. **Judge #3:** `Gemini Neon (XHigh)`
- **Dual-Axis `≥ 9.50 / 10` Release Gate:** Both **Axis A (DSLR-at-100%-Zoom Photographic Fidelity)** and **Axis B (Technical Blender Architecture & Provenance)** must clear `≥ 9.50 / 10`, followed by a clean `--gate` 1,800-frame motion verification pass.

### Landmark Discovery: Reasoning-Tier Judge Calibration (`Opus-R8`, [Full Report](docs/reports/r8_3family_calibration.md))

When lower-tier judges (`Astra low`, `Opus high`, `Neon High`) scored `Opus-R8` at **`8.78` Visual / `9.64` Technical (3–0 PASS)**, we ran a controlled **strictly blind re-audit** of the exact same immutable commit (`714c83f`) at each family's maximum reasoning tier. Every single model family dropped sharply — proving lower-tier judges systematically inflated scores by **`+1.06` Visual / `+0.86` Technical** and missed 10+ concrete pixel and code bugs:

| Model Family | Lower Tier (`Vis / Tech`) | **Top Tier Blind (`Vis / Tech`)** | Visual Δ | Tech Δ | Axis B Gate Flip |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`GPT-6.3-Astra`** (`low → high`) | `8.93` / `9.75` PASS | **`7.87` / `8.90` FAIL** | `−1.06` | `−0.85` | **PASS → FAIL** |
| **`Claude Opus 5.6`** (`high → xhigh`) | `8.55` / `9.62` PASS | **`7.80` / `8.80` FAIL** | `−0.75` | `−0.82` | **PASS → FAIL** |
| **`Gemini Neon`** (`High → XHigh`) | `8.87` / `9.55` PASS | **`7.51` / `8.65` FAIL** | `−1.36` | `−0.90` | **PASS → FAIL** |
| **3-Judge Panel Mean** | **`8.78` / `9.64` PASS** | **`7.73` / `8.78` FAIL** | **`−1.06`** | **`−0.86`** | **3–0 PASS → 3–0 FAIL** |

Top-tier judges uncovered raw pixel proof of `海鮮酒家` red-neon green-channel washout (`G/R 0.68` vs Gold `0.30`), hidden `post/grade.py` contrast swings crushing `i03` (`33.3%` `< luma 16`), sub-pixel `0.69 mm` safety-wire aliasing, `crops.py` Gold upsampling inflation, un-collided moving props, and single-endpoint bounce checks. From `Opus-R9` onward, **all three judges run permanently at their calibrated top tier**.

### Human-in-the-Loop Audits & Systemic Sweeps ([Full Report](docs/reports/r9_human_eye_and_systemic_audit.md))
Human-eye review caught structural realism gaps that aggregate metrics masked:
- **After `Opus-R4`:** Flagging CG-smooth flat surfaces prompted the automated flat-surface micro-texture detector, the 9-panel 1:1 surface crop sheet, 34 new CC0 grime/4K-fabric packs, OpenVDB steam, and the `285 m` street canyon.
- **After `Opus-R9`:** 8 detailed human-eye observations were independently audited across all 3 top-tier judges with **24/24 verified (`0` Disagree)**, expanded into a **Whole-Scene Systemic Audit (Classes 1–5)** across all 10 shots, and paired with `GPT-6.3-Astra (high)`'s **Exterior & Interior Blender 5.2.6 Photorealism Blueprints (A & B)**.

---

## 5. Complete Hill-Climbing History, Scores & Timings

### Track A — Early HK v1 Climb & Neon Track (`v2-R1` → `v2-R12`)

| Stage / Round | Date (`+1100`) | Wall-Clock Time | Render / Pipeline | Judge Panel | Visual Mean (`Δ`) | Tech Mean (`Δ`) | Key Breakthroughs | PR |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- | :---: |
| **Initial POV** | Dec 23 `12:03–16:08` | `244.6 min` | 1,800f 1080p | Astra `light` (refs) | *(baseline)* | — | `backyard-pov` adaptation, NUMA OOM fix, dual-4090 unlock | PR #1 |
| **HK v1 R1→R7** | Dec 23 `16:26–20:03` | `217.1 min` | 6-shot stills | Astra `high` | `4.9 → 7.8` (`+2.9`) | — | Authentic HK neon canopy, rough/dirty road pass | PR #1 |
| **Gold `hk_v2`** | Dec 24 `09:07–09:20` | `13.3 min` | 6 × `1664×936` | Astra `medium` | *(locked Gold)* | — | Eco-Pavers, trail boots, Crown Comfort taxis, hawkers, `JENEY LOBSTER SEAFOOD` | PR #1 |
| **`v2-R1 → R9`** | Dec 24 `10:09–18:28` | `~499 min` | CPU & Dual-4090 | Neon `High` (+Astra/Opus) | `4.90 → 7.63` | — | 13 linked areas, Shot 05 crop, plumb unclipped hero sign | PR #2 |
| **`v2-R9.5`** | Dec 24 `23:13–23:34` | `~21 min` | `103.7 s` (6-shot) | Tri-Judge *(lower)* | `7.16` | `6.63` | Phase 10A pure-`bmesh` `bkit`, manifest, Cycles tuning | PR #2 |
| **`v2-R10`** | Dec 24 `23:34–00:35` | `60.2 min` | `42.5 s` (`2.4×`↑) | Tri-Judge *(lower)* | `7.35` (`+0.19`) | `8.37` (`+1.74`) | Objects `20,990→2,327` (`-89%`), GN EcoPavers, `44` physical lights | PR #2 |
| **`v2-R11`** | Dec 25 `00:35–01:30` | `55.3 min` | `49.1 s` | Tri-Judge *(lower)* | `7.26` (`-0.09`) | `9.02` (`+0.65`) | Zstd (`56.7 MB`), `shader_ao = 0`, 435 instanced ACs, rear proof | PR #2 |
| **`v2-R12`** | Dec 25 `01:30–02:20` | `50.5 min` | `50.3 s` | Tri-Judge *(lower)* | **`7.39`** (`+0.13`) | **`9.25`** (`+0.23`) | `44` lights (`5` diff-only), `444` mats, `48.2 MB` Zstd (Benchmark Baseline) | PR #2 |

### Track B — Clean-Sheet `Claude Opus 5.6 (xhigh)` Track (`Opus-R0` → `Opus-R10`)

| Round | Date (`+1100`) | Wall-Clock Time | `final.sh` / Sweep | Judge Panel & Rubric | Exterior / Interior / **Combined Vis (`Δ`)** | **Axis B Tech (`Δ`)** | Key Breakthroughs | PR |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- | :---: |
| **`Opus-R0`** | Dec 25 `09:35–12:41` | `~89 min` *(active)* | `41.5 s` (64 spp) | 2-Judge *(Opus hi, Neon Hi)* | `7.32` / — / **`7.32`** | **`9.03`** | Clean-sheet `opus_build/`, `1.29 s` assemble, `26.7 MB` Zstd; tied Neon R12 on R0 | PR #3 |
| **`Opus-R1`** | Dec 25 `12:41–13:46` | `64.7 min` | `90.3 s` (64 spp) | 2-Judge *(Opus hi, Neon Hi)* | `7.60` / — / **`7.60`** (`+0.28`) | **`9.38`** (`+0.35`) | Wet bitumen/film shaders, `0` collisions (1,800f), overtakes Neon R12 on both axes | PR #4 |
| **`Opus-R2`** | Dec 25 `13:46–16:05` | `138.8 min` | `50.0 s` + motion | 3-Judge *(lower)* | `7.94` / — / **`7.94`** (`+0.55` vs R12) | **`9.43`** (`+0.18` vs R12) | **3–0 Benchmark Victory**, umbrella mesh sweep, Film Noir + 36 CC0 audio stack | PR #5 |
| **`Opus-R3`** | Dec 25 `16:05–20:32` | `267.1 min` | `--gate` `1080p` 128spp | 3-Judge *(lower, 10-shot)* | `8.24` / `7.61` / **`7.99`** | **`9.60` PASS** | Oriental `#408` interior Gold & rebuild, `backyard-pov` blinks/knees, `0.000 mm` slide | PR #6 |
| **`Opus-R4`** | Dec 25 `20:32–02:05` | `333.2 min` | `--gate` (`~66m`, 1800f) | 3-Judge *(lower, **strict 1:1 cap**)* | `7.80` / `7.45` / **`7.66`** *(reset)* | **`9.55` PASS** | Subdiv Crown Comfort, 10° frontage, 1,800f motion proof (`1.05%`), Hungarian `Jeney` | PR #7 |
| **`Opus-R5`** | Dec 26 `02:05–04:55` | `170.0 min` | `--fast` **`217 s`** / `76.5 s` | 3-Judge *(lower, strict 1:1)* | `8.19` / `7.91` / **`8.08`** (`+0.42`) | **`9.67` PASS** (`+0.12`) | **18× faster `--fast`**, 285 m canyon, subdiv buses, 34 CC0 packs, 4K twill, OpenVDB steam | PR #8 |
| **`Opus-R6`** | Dec 26 `04:55–06:47` | `111.6 min` | `--fast` **`274 s`** / `81.0 s` | 3-Judge *(lower, strict 1:1)* | `8.44` / `8.38` / **`8.41`** (`+0.33`) | **`9.61` PASS** (`-0.06`) | Narrow `#408` hall, wet stroke-breaking road, lit taxi cab, depth-haze bugfix | PR #9 |
| **`Opus-R7`** | Dec 26 `06:47–08:50` | `123.2 min` | `--fast` **`299 s`** / `84.0 s` | 3-Judge *(lower, strict 1:1)* | `8.66` / `8.58` / **`8.63`** (`+0.22`) | **`9.60` PASS** (`-0.01`) | 3/4 taxi droplet fan, stained grey-cream facades, cream wallpaper, `bounce.py` | PR #10 |
| **`Opus-R8`** | Dec 26 `08:50–11:30` | `160.7 min` | `--fast` **`334 s`** / `87.9 s` | 3-Judge *(lower, strict 1:1)* | `8.81` / `8.75` / **`8.78`** (`+0.15`) | **`9.64` PASS** (`+0.04`) | Separated queue + khaki cape, `永興大押` coin, wired glass, kerb rail (`81/81` checks) | PR #11 |
| **`Opus-R8` Calib.** | Dec 26 `11:32–12:35` | `61.0 min` | *(blind audit only)* | **Top-Tier Blind (`hi/xhi/XHi`)** | `7.84` / `7.56` / **`7.73`** (`−1.06`) | **`8.78` FAIL** (`−0.86`) | **3-Family Calibration Study:** exposed lower-tier inflation & 10+ root-cause bugs | PR #11 |
| **`Opus-R9`** | Dec 26 `11:30–14:25` | `174.2 min` | `--fast` **`402 s`** / `101.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | `8.00` / `7.80` / **`7.93`** (`+0.20`) | **`8.97`** (`+0.19`) | Crimson channel neon (`G/R 0.25–0.32`), shadow rescue, stitched boots, working hawker | PR #12 |
| **`Opus-R10`** | Dec 26 `14:25–16:48` | `142.6 min` | `--fast` **`297 s`** / `130.2 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.13`** / **`7.99`** / **`8.08`** (`+0.15`) | **`9.18`** (`+0.21`) | Wet crimson road reflections, real glass sconces, plum wallpaper, AST closure (`82/82`) | PR #13 |
| **Audits & Ecosystem** | Dec 26 `15:55–17:30` | `~95 min` | 6s GPU clip + OCIO A/B | **Top-Tier Blind (`24/24`)** | `24/24` verified *(0 disagree)* | `Blueprints A/B` | Human-eye & Classes 1–5 systemic audits, 6s walking clip, `OpenDRT Umbra` & `Camera Shakify` | PR #14 |

> **Where time goes in a modern `--fast` round (`~135–160 min`):** GPU rendering is *not* the bottleneck! `final.sh --fast` takes just **4–7 min (~4%)** on dual RTX 4090s; ~63% is `Claude Opus 5.6 (xhigh)` deep reasoning & 20-file edits, ~20% is internal WIP test/audit reruns, and ~13% (`~18–24 min`) is the parallel 3-family top-tier blind judge panel (governed by `Gemini Neon XHigh`).

---

## 6. Rendering, Color Grading & Spatial Film Noir Audio Pipeline

### Cycles GPU Rendering & Color Management
- **Hardware:** Dual NVIDIA RTX 4090 (48 GiB VRAM each) using Cycles **OptiX** + GPU **OpenImageDenoise (`ACCURATE`)**, scheduled via a dynamic lock-file worker queue (`opus_build/render/shoot.sh`).
- **Color Pipeline Evaluation (`OpenDRT` vs. `AgX`):** Benchmarking MIT-licensed [`jedypod/open-display-transform`](https://github.com/jedypod/open-display-transform) (`OpenDRT v1.0.0 Umbra Rec.1886`) against Blender 5.2's built-in `AgX Punchy` and `R10 Custom` via `PyOpenColorIO` confirmed `OpenDRT Umbra` preserves crisp high-dynamic-range night neon without milky bloom veils or `#408` wood shadow crush (`i03 p10 = 14` vs Gold `12`).

### Spatial Film Noir Voiceover & CC0/PD Hong Kong Soundscape ([`audio/build_noir_audio.py`](audio/build_noir_audio.py))
- **Voiceover:** Local Kokoro ONNX neural TTS blending **`0.78 * am_onyx + 0.22 * bm_george`** with vintage ribbon-mic EQ, dark-room plate reverb, gentle sidechain ducking, and the user-refined smooth Hungarian pronunciation **`{"Jeney": "jˈɛnɛiː"}`** (*Ye-ne-ii*, evenly stressed).
- **36 Ear-Verified CC0 / Public Domain Field Recordings ([`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json)):** Real Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet tyre pass-bys, Kowloon horns, Cantonese street chatter (stereo-panned passing trajectories), hawker ambience, indoor-to-outdoor rain transitions, wooden door latch/creak foley, and frame-locked footsteps synced 1:1 to `camera_timeline.json`.
- **Mastering:** Two-pass `ffmpeg` EBU R128 loudness normalization to **`-16.0 LUFS` / `-1.5 dBTP`** (`48 kHz`, 24-bit stereo).

---

## 7. How to Reproduce Locally

### Prerequisites
- **Blender `5.2.6 LTS`** (`tools/blender/blender` or on `PATH`)
- **Python 3.12+** with `numpy`, `Pillow`, `scipy`, `soundfile`, and Blender's bundled `OpenImageIO` / `PyOpenColorIO`
- **External CC0 Assets (excluded from git to keep the repo lightweight `< 100 MB`):**
  - CC0 Poly Haven & AmbientCG PBR texture / model manifests are checked into `assets/cc0_polyhaven/READY.json`, `assets/cc0_ambientcg/READY.json`, and `assets/cc0_grime_v2/READY.json` (plus `opus_build/core/vendor.py`).
  - OpenVDB fluid plumes (`smoke.vdb`, `smoke2.vdb`) are freely downloadable from [OpenVDB.org](https://www.openvdb.org/download/) into `assets/vdb_steam/openvdb_aswf/`.
  - All 36 CC0 / Public Domain audio URLs and licenses are recorded in [`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json).

### Rebuild, Audit & Render Hero Stills (`opus_build/`)
```bash
# Fast look-dev pass (10x 1920x1080 @ 128 spp stills + rear proof + 1:1 crops + 82-check 1800f audit, ~5 min on dual 4090s)
opus_build/render/final.sh r10 --fast

# Full release gate pass (adds 1,800-frame motion stability & blink detection checks)
opus_build/render/final.sh r10 --gate

# Build the 60-second spatial Film Noir + CC0 Hong Kong stereo soundtrack synced to camera_timeline.json
python3 audio/build_noir_audio.py \
  --timeline docs/rounds/opus-r10/camera_timeline.json \
  --out audio/mix_noir_opus_r10.wav
```

---

## 8. Ongoing Pull Request Workflow (`Opus-R11+`)

Every future hill-climbing round (`Opus-R11`, `Opus-R12`, ...) follows a standardized, auditable PR workflow using [`scripts/create_round_pr.sh`](scripts/create_round_pr.sh):

```bash
# Example: archive, open, and auto-merge Opus-R11 once its 3 top-tier blind judges finish
./scripts/create_round_pr.sh \
  --round opus-r11 \
  --title "Stage 15: Opus-R11 — Undulating Ground, Deceleration Brake Lights, OpenDRT & Blueprints A/B" \
  --body-file docs/prs/pr_15_opus_r11.md \
  --auto-merge
```

This keeps every round's code snapshot, timestamps, round duration, calibrated 3-judge scorecard, recommendations, and screenshots permanently tracked as a clean GitHub Pull Request artifact.

---

## Repository Structure

```text
hong-kong-film-noir/
├── CONTRACT.md                    # Core POV film rules & coordinate contract
├── README.md                      # Methodology, calibration study, full history & reproduction guide
├── opus_build/                    # Clean-sheet modular Blender 5.2.6 Python pipeline (Opus-R0 → R10)
│   ├── core/                      # World, camera rig, gait, vehicle drive, shaders, art, AST manifest
│   ├── modules/                   # Linked scene builders (home, interior, ground, canopy, taxi, buses, people, atmos, body...)
│   ├── checks/                    # 82-check audit, 1,800f BVH sweep, native-grid 1:1 crops, motion QA
│   ├── post/                      # OIIO linear EXR grading & exposure schedule
│   └── render/                    # final.sh (--fast/--gate), dual-GPU OptiX shooter, metering, bounce proofs
├── audio/
│   ├── build_noir_audio.py        # Kokoro Noir VO (Hungarian Jeney) + 36 CC0/PD spatial HK soundscape builder
│   └── cc0_library/SOURCES_LICENSE.json
├── assets/                        # CC0 Poly Haven / AmbientCG provenance READY.json manifests (binaries gitignored)
├── core/, work/, post/, render/   # Historical Neon track scripts (v2-R9.5 → v2-R12)
├── docs/
│   ├── references/                # Astra Gold References (hk_v2 exterior, hk_interior_v1 #408, hk_v1, approved)
│   ├── rounds/                    # Contact sheets, interior sheets, 1:1 crops, rear proofs, metrics & walking strip
│   ├── reports/                   # R8 3-Family Calibration Study & R9 Human-Eye / Systemic / Blueprints Report
│   └── prs/                       # Full markdown PR bodies (PR #1 → PR #14) + manifest.json
└── scripts/
    ├── publish_prs.sh             # Account-guarded sequential historical PR publisher
    └── create_round_pr.sh         # Standardized auto-merge PR helper for Opus-R11+
```
