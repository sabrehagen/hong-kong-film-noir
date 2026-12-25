# Stage 07: `Opus-R4` — Ten-Degree Frontage, Subdivision Crown Comfort, 1,800-Frame Whole-Film Proof & Tightened 1:1 DSLR Rubric

- **Historical Window:** `2026-12-25 20:32 +1100` → `2026-12-26 02:05 +1100`
- **Round Timing (Measured Wall-Clock):** **333.2 min total** (`--gate` including full 1,800-frame motion pass: `~320 min` build + `~66 min` `final.sh r4` + `13 min` parallel tightened 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `5a1f7b3`, `9943971`, `341585f`, `843cfee`, `2c68320`, `2ecfc45`, `fc0a39a` + `assets/cc0_grime_v2/READY.json`

---

## Summary of Changes Made & Pivotal User Feedback

1. **`Opus-R4` Geometry, Staging & 70-Check Whole-Film Verification (`fc0a39a`):**
   - **Subdivision-Surface Crown Comfort Taxi:** Rebuilt from Catmull-Clark subdivision surfaces with lit `TAXI` roof box, red `FOR HIRE` flag, visible driver silhouette, and ballistic tyre splash.
   - **Ten-Degree `#408` Frontage & Oriental Interior:** Rotated frontage `22° → 10°`, adopted scanned `ArmChair_01` & `tea_set_01`, added translucent lamp shades, downward hallway sconce, muted wallpaper, rear-room scrolls, whole `冰室`/`鐘錶` neon in the window, embossed gold bat-and-coin emblem, and visible seated knees (`≥ 1.0%` of frame across all 4 opening beats).
   - **Whole-Film 1,800-Frame Motion Proof (`70/70` checks PASS):** Hip gap `3.4 mm` (`≤ 10 mm`), chassis-derived steering error `0.83°` (`≤ 1.5°`), umbrella clearance `68 mm` (`≥ 25 mm`), `0` POV leg/door furniture hits, `0.000 mm` look-down foot slide, head-motion-compensated full-film worst flicker **`1.05%` (`< 1.8%`)**, `322/322` injected 3% test blinks caught.
2. **Pivotal User Human-Eye Discovery — CG Surface Smoothness, Draw Distance, Steam, Pants & Hungarian `"Jeney"` (`22:25–02:22`):**
   - User inspected `Opus-R4` stills with the naked eye and nailed the exact realism barrier: *"the biggest difference between the reference shots and what's being produced in the blender scene is the detail of the texture on surfaces. Right now the surfaces look quite smooth..."* — calling out pavers, `#408` door, benchtop, coffee table, walls behind neon, black sign backing, wallpaper, early street canyon drop-off, low-fidelity buses, procedural steam, and cargo trousers.
   - Built an **automated flat-surface micro-texture detector** (`145/254` materials lacked scanned roughness/normal maps; `i04` measured only `56.9%` of Gold micro-texture!) and introduced the **9-panel 1:1 100%-Zoom Surface Realism Crop Sheet (`surface_crops_1to1.jpg`)**.
   - **Tightened Anti-Inflation Judge Rubric:** Imposed a hard **`≤ 8.2 / 10` anti-CG ceiling** on any shot with CG-smooth flat surfaces at 1:1 zoom, recalibrating Judge #3 (`Gemini Neon High`) downward by `−1.20` points to eliminate inflation.
   - **Asset & Audio Prep for R5:** Downloaded **34 new CC0 grime/roughness/leak/4K-fabric packs** (`assets/cc0_grime_v2/READY.json`) + ASWF **OpenVDB** fluid plumes (`smoke.vdb`, `smoke2.vdb`), diagnosed the `~66 min` R4 bottleneck for an **18× faster `--fast` pipeline**, and finalized smooth Hungarian **`"Jeney"` (`jˈɛnɛiː`, evenly stressed "Ye-ne-ii")** in `audio/build_noir_audio.py`.

---

## Judge Panel & Scorecard (`Opus-R4` — Recalibrated 1:1 Anti-CG Rubric)

*(Note: Scores intentionally reset downward compared to R3 because all 3 judges enforced the new 1:1 100%-zoom `≤ 8.2` anti-CG surface cap.)*

| Judge (Reasoning Tier) | Exterior (6) | Interior `#408` (4) | Combined Visual (10) | Axis B Technical | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (low)`** | `7.98` | `7.70` | **`7.87`** | **`9.70` PASS** (`+0.10`) | Axis A FAIL · Axis B PASS |
| **Judge #2 — `Claude Opus 5.6 (high)`** | `7.87` (`+0.09`) | `7.63` (`+0.53`) | **`7.77`** (`+0.26`) | `9.45` (`+0.10`) | FAIL |
| **Judge #3 — `Gemini Neon (High)`** *(recalibrated)* | `7.55` | `7.03` | **`7.34`** | **`9.50` PASS** | Axis A FAIL · Axis B PASS |
| **3-Judge Mean (`Opus-R4`)** | **`7.80`** | **`7.45`** | **`7.66`** *(new strict baseline)* | **`9.55` PASS** | **Axis A FAIL · Axis B PASS** |

---

## Key Recommendations Carried Into `Opus-R5`

1. **18× Pipeline Speedup (`--fast` vs `--gate`):** Separate look-dev iterations (`--fast`: 10 full `1080p` stills + fused single-pass vectorized `audit.py` + parallel `build.py`/`grade.py` + dynamic dual-GPU `shoot.sh`) from full 1,800-frame motion verification (`--gate`).
2. **Subdivision Buses & 285 m Extended Kowloon Canyon:** Rebuild `296C` double-decker & `MK 3318` minibus with subdivision geometry; extend street canyon to `285 m`, alley to `110 m`, and 3-tier skyline to `450 m`.
3. **Wire 34 CC0 Grime/Fabric Packs & OpenVDB Steam:** Kill `grade.py`'s harsh `+1.15` unsharp mask, wire 4K `denim_fabric_06` + folds into cargo pants, dirty concrete/leak decals onto walls behind neon, corroded dark steel behind `JENEY LOBSTER SEAFOOD`, and OpenVDB fluid steam (`volume_bounces = 4`).
4. **Fix R4 Regressions:** Eliminate mirrored Rorschach door chipping (`home.py:306–308`), restore narrow single green door, fix floating `i01` lattice bars, and close Judge #2's last `0.05` Axis B gap (`motion.json` master hash + `cloth.py` cache key).

---

## Screenshots

### `Opus-R4` Exterior & Oriental `#408` Interior Contact Sheets (`1920×1080 @ 128 spp`)
![Opus-R4 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r4/contact_sheet.jpg)
![Opus-R4 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r4/interior_contact_sheet.jpg)

### NEW: 1:1 100%-Zoom Surface Realism Comparison (`Gold` Left vs `Opus-R4` Right)
![Opus-R4 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r4/surface_crops_1to1.jpg)
