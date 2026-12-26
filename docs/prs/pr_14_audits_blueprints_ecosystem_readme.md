# Stage 14: 24/24 Human-Eye Audit, Whole-Scene Systemic Audit, Astra Blueprints A/B, 6s Walking Preview, `OpenDRT`/`Camera Shakify` & Public PR Workflow

- **Historical Window:** `2026-12-26 15:55 +1100` → `17:30 +1100`
- **Elapsed Duration:** **~95 min** of parallel user-directed audits, Blueprint engineering, Dual-RTX-4090 6-second walking preview rendering, OCIO display-transform A/B benchmarking, and public repo/PR workflow setup
- **Auditors & Contributors:** User human-eye review + Top-Tier Blind Panel (`GPT-6.3-Astra high`, `Claude Opus 5.6 xhigh`, `Gemini Neon XHigh`) + Dedicated Side GPU Render Thread

---

## 1. User Human-Eye Audit (`24/24` Verified, `0` Disagree) & Systemic Audit (Classes 1–5)

Detailed in full in [`docs/reports/r9_human_eye_and_systemic_audit.md`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/docs/reports/r9_human_eye_and_systemic_audit.md):

1. **Batch 1 — 8 User Human-Eye Findings Audited Independently by All 3 Top-Tier Judges (`24/24` Agree/Partial, `0` Disagree):**
   - Global **tube-distance neon falloff** (`Gold 238→203` vs `R9 flat 218–228`), **boot toe taper & 3 lace crossovers** (`body.py:109–160`), **4 umbrella bugs** (inverted normals, `80 W` light collision, `57 cm` plaid, shaft piercing head), **canyon black-floor haze & dim taillights**, **4× over-lit dining nook (`98` vs `24`)**, **unanimous freeze on Crop #8 kitchen**, **wallpaper rail grime & dented horizontal-grain rail**, and **in-house coprime rain upgrade** (rejecting paid Simulation-Zone `RainFX`).
2. **Batch 2 — Whole-Scene Systemic Audit (Classes 1–5 Across All 10 Shots, `3/3` Confirmed):**
   - **Class 1 (Wall-Art Margins):** `i04` `福` overlaps doorway casing by `24 mm`; `i02` painting `18 mm` vs `138 mm`; `06` window painting pokes `117 mm` past wall corner; `i01` palm stool intersects sideboard.
   - **Class 2 (Wet-Surface Red Streak Reach):** Inverted road-groove anisotropy (`mats.py:540`), dry-zone hack outside `#408`, missing vehicle taillight emitters, `sample_clamp_indirect=9`.
   - **Class 3 (Local Albedo Contrast):** `296C` bus contrast collapsed `10.7:1 → 2.2:1`; `taxi_red` mixed `62%` pale peach dots; `i01` radio/ginger jar/lace crushed.
   - **Class 4 (Sign Backing Audit):** `kamwah05` green backing buried under `80%` rust (`0%` green vs Gold `82.8%`).
   - **Class 5 (Dining Nook):** Closed ginger-jar lid pierced by twigs; right chair hidden behind lattice column.
3. **Batch 3 — `GPT-6.3-Astra (high)` Blender 5.2.6 Photorealism Playbooks (Blueprints A & B):**
   - Caught **`Asphalt Coat IOR = 3.70`** (33% reflectance) instead of water **`1.333`** (2%), `Geo.box(bev>0)` writing `(0,0)` UVs (forcing vertical grain onto horizontal rails), `lv()` dividing already-linear wood scans by `255`, protruding `±4 mm` door wire on a `7 mm` pane, non-rotating bus wheels, and 5 unused 4K CC0 packs on disk.

---

## 2. 6-Second Pedestrian Walking GPU Preview & Open-Source Ecosystem Evaluations

1. **6-Second Pedestrian Walking Preview (`f1030–f1209`, 180 frames @ 30 fps on Dual RTX 4090s):**
   - Rendered from `Opus-R10` (`walk_stride_strip.jpg`) in an independent side thread.
   - User confirmed street walking reads naturally at scene speed, while spotting **weak tyre water spray** (`atmos.py` had tiny static rear-only spray on `LD 7281`) and **over-strong camera walk shake** (`±18 mm` bob + `-1.1°` pitch dips in `gait.py`).
2. **`OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` A/B Test (`opendrt_vs_agx_r10_ab.jpg`):**
   - Benchmarked MIT-licensed **`jedypod/open-display-transform`** (`OpenDRT v1.0.0 Umbra Rec.1886`) via `PyOpenColorIO` on 4 `Opus-R10` linear EXRs.
   - **`OpenDRT Umbra`** won cleanly: crisp high-dynamic-range night-neon highlight roll-off without `R10 Custom`'s milky `60px`/`190px` bloom veil or `AgX Punchy`'s pastel salmon shift and crushed `#408` wood shadows (`i03 p10 = 14` vs Gold `12`, while `AgX` crushed to `4`).
3. **Natural Walking Camera Shake & Breaking the Local Maximum (Steered Live Into `Opus-R11+`):**
   - Cloned Blender Studio's CC0 **`EatTheFuture/camera_shakify`** (`WALK_TO_THE_STORE` optical curve) to calm walking bob (`±18 mm → ±7.5–9 mm`).
   - Removed arbitrary numeric light caps in `audit.py` (keeping physical hygiene + deceleration-driven `BRAKE_*` lights), added real macroscopic road/footpath undulation (`ground_z(x, y)`), and established an **ecosystem-aware judging + web scout protocol** (`mpfb2`, Mantaflow FLIP tyre splashes, scanned `.glb` hero vehicles, `Saffron` Oklab glare, Cycles adaptive displacement) for `Opus-R12+`.
4. **Public Repository & Ongoing Auto-Merge PR Workflow:**
   - Authored comprehensive public [`README.md`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/README.md), [`scripts/publish_prs.sh`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/scripts/publish_prs.sh), and [`scripts/create_round_pr.sh`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/scripts/create_round_pr.sh) for `Opus-R11+`.

---

## Visual Verification Artifacts

### 6-Second Dual-RTX-4090 Pedestrian Walking Stride Strip (`f1030–f1209`, `Opus-R10`)
![6s Pedestrian Walking Stride Strip](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/walk_stride_strip.jpg)

### `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` Linear EXR A/B Test
![OpenDRT vs AgX A/B Comparison](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg)
