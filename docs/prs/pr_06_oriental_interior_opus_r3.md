# Stage 06: Oriental Heritage `#408` Interior Gold References, `backyard-pov` Human Eye & `Opus-R3` (10-Shot `1080p @ 128 spp`)

- **Historical Window:** `2026-12-25 14:49 +1100` → `20:32 +1100`
- **Round Timing (Measured Wall-Clock):** **267.1 min total** (`--gate` mode: `~252 min` major structural rebuild + `1080p @ 128 spp` 10-shot render + doorway/lookdown motion clips + `15 min` parallel 3-judge audit; Astra interior Gold generation: `6.8 min`)
- **Builder:** `Claude Opus 5.6 (xhigh)` · **Interior Gold Generator:** `GPT-6.3-Astra (medium)`
- **Source Commits Preserved:** `b2bce30`, `e769d78`, `e2c932f` + `docs/references/hk_interior_v1/` + CC0 Poly Haven/AmbientCG manifests

---

## Summary of User Direction & Structural Breakthroughs

1. **Oriental Heritage `#408` Interior Gold References (`14:49–14:56`):**
   - Reviewing early interior stills, the user requested: *"regenerate using Astra 6.3 on medium the internal houses and specify that it needs to be more oriental, particularly in the wallpaper... and more traditional timber finishes and oriental detail."*
   - `GPT-6.3-Astra (medium)` generated 4 cohesive `1664×936` PNGs + `2048×1152` contact sheet (`docs/references/hk_interior_v1/`): aged ivory plum-blossom (`梅花`) wallpaper, `900 mm` lacquered rosewood wainscoting, stepped Chinese lattice fretwork divider & archway, herringbone teak flooring, sea-green tiled HK kitchenette with clay kettle, cream/green octagonal foyer tile, scalloped brass sconce, red-and-gold `福` diamond plaque, and chipped bottle-green frosted diamond-wire entrance door aligned seamlessly into exterior Gold Shot 01.
2. **User Question — Jumping `+1.0` Point Instead of Incremental Tweaks (`17:07–17:17`):**
   - Installed **18 CC0 2K scanned PBR texture packs** (14 Poly Haven + 4 AmbientCG, `assets/cc0_polyhaven/READY.json` & `assets/cc0_ambientcg/READY.json`), **16 Poly Haven photoscanned CC0 `.blend` models**, and Blender 5.2 extensions (`mpfb`, `camera_shakify`, `autonomic`, `clothdrop_reborn`) for judge-verified evaluation.
   - Ported authentic **`backyard-pov`** stylistic rules into `opus_build/`: full `60.0 s` (`1,800 frames @ 30 fps`) timeline, **11 natural + 1 slow closing physiological blinks** (kept open on all 10 hero stills), vestibulo-ocular stabilized walking gait, seated opening with visible knees, and **`0.000 mm` look-down foot slide** over `f678–813` (`lookdown_motion.mp4`).
3. **`Opus-R3` Build & 62-Check Audit (`e2c932f`):**
   - Built `modules/interior.py`, `core/art_home.py`, `core/gait.py`, `core/drive.py`, `core/cloth.py`, `core/heads.py`, `core/timeline.py`.
   - Upgraded stills to full **`1920×1080 @ 128 spp`, OIDN `ACCURATE`** across **all 10 shots (6 exterior + 4 `#408` interior)**!
   - Achieved `0` collisions at **stride 1** across all 1,800 frames, `0.051°` max rear-axle slip, `13` unique license plates, `75/75` clear hero-sign rays across `f0540/f0906/f1060`, `1.00 M` unique polygons, `42` lights (`0` AO / `0` drivers), `36.31 MB` Zstd.
   - Re-synced & ear-verified `audio/mix_noir_opus_r3.wav` (`60.00 s`, `-16.0 LUFS`, `-1.5 dBTP`) against `camera_timeline.json`.

---

## Judge Panel & Scorecard (`Opus-R3` — Technical Architecture First Clears `≥ 9.50` Mean!)

| Judge (Reasoning Tier) | Exterior (6) | Interior `#408` (4) | Combined Visual (10) | Axis B Technical | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (low)`** | `8.13` (`+0.36`) | `7.60` *(1st)* | `7.92` | **`9.60` PASS** (`+0.30`) | Axis A FAIL · Axis B PASS |
| **Judge #2 — `Claude Opus 5.6 (high)`** | `7.78` (`+0.21`) | `7.10` *(1st)* | `7.51` | `9.35` (`+0.10`) | FAIL |
| **Judge #3 — `Gemini Neon (High)`** | `8.82` (`+0.34`) | `8.13` *(1st)* | `8.54` | **`9.85` PASS** (`+0.10`) | Axis A FAIL · Axis B PASS |
| **3-Judge Mean (`Opus-R3`)** | **`8.24`** (**`+0.30`**) | **`7.61`** *(1st pass)* | **`7.99`** | **`9.60` PASS** (`+0.17`) | **Axis A FAIL · Axis B PASS** |

- **Unanimous 3-Judge CC0 Resource Verdict:** Kept Poly Haven crates, `Asphalt033`/`Concrete034`/`Rust009`/`herringbone_parquet`/`american_walnut_veneer`, `MPFB` anatomical heads, and native Cloth-sim ponchos; promoted `tea_set_01`, `ArmChair_01`, `calathea_orbifolia_01`, `concrete_pavers_02`, `brick_pavement`, `brick_wall_04`, `Asphalt031` for R4.

---

## Key Judge Recommendations Carried Into `Opus-R4`

1. **Doorway & Threshold Continuity (`i04`, `01`, `06`):** Restore the open bottle-green door leaf (replaced by a dark slab in `01`), turn `KF 3627` toward the doorway, and restore Shot 06's glowing amber `#408` corridor.
2. **True Subdivision-Surface Crown Comfort Taxi + Wet Road Micro-Contrast:** Move beyond angular boxy taxi silhouette; lift Shot 04 road (`45 → ~60`) and calm Shot 01 (`95 → ~66`) & Shot 06 glare (`26.7% → ~18%`).
3. **Oriental `#408` Interior Polish:** Lift crushed interior shadows, add translucent lamp shades + downward sconce, fix seated knees visibility in `i01`, adopt scanned `ArmChair_01` & `tea_set_01`.
4. **Close Judge #2's 4 Axis B Deductions:** Enforce off-camera hip-to-leg reach (`≤ 10 mm`), chassis-derived independent steering check (`≤ 1.5°`), `≥ 25 mm` umbrella clearance + POV/door furniture checks, and full 1,800-frame motion verification.

---

## Screenshots

### Locked Oriental Heritage `#408` Interior Gold Reference Suite (`hk_interior_v1`)
![Oriental Interior Gold Reference Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/references/hk_interior_v1/contact_sheet.jpg)

### `Opus-R3` Exterior 6-Shot Contact Sheet (`1920×1080 @ 128 spp`)
![Opus-R3 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r3/contact_sheet.jpg)

### `Opus-R3` Oriental `#408` Interior 2×2 Contact Sheet (`1920×1080 @ 128 spp`)
![Opus-R3 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r3/interior_contact_sheet.jpg)

### Hero Seafood Rear Casing Proof (`Opus-R3`)
![Opus-R3 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r3/proof_seafood_rear.jpg)
