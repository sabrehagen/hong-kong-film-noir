# Stage 11: `Opus-R8` & Landmark 3-Family Reasoning-Tier Judge Calibration Study (`−1.06` Vis / `−0.86` Tech)

- **Historical Window:** `2026-12-26 08:50 +1100` → `12:35 +1100`
- **Round Timing (Measured Wall-Clock):**
  - `Opus-R8` Build + Render + Lower-Tier Audit: **160.7 min** (`~149 min` build + **`334 s` (`5.6 min`)** `final.sh r8 --fast`, `87.9 s` sweep + `12 min` lower-tier audit)
  - 3-Family Blind Top-Tier Calibration Study (run sequentially per user direction): **61.0 min** (`GPT-6.3-Astra high: 6.3 min`, `Claude Opus 5.6 xhigh: 7.1 min`, `Gemini Neon XHigh: 17.5 min`)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `90e0c9b`, `714c83f` + `docs/reports/r8_3family_calibration.md`

---

## Summary of `Opus-R8` Scene Changes (`714c83f`)

1. **Separated Queue, Engraved Pawn Coin & Exterior Polish:** Separated Shot 05's 3 foreground customers with the khaki middle PVC poncho and visible hawker face, fixed single `TAXI` & `5 SEATS` per side on `KF 3627`, restored Shot 03 warmth (`R:B 2.11 → 2.48`) with engraved `永興大押` coin (adding a missing-glyph build stop), eliminated Shot 06's 4 mm stone poke-through + wall seams, and restored the left yellow/black kerb guardrail.
2. **Oriental `#408` Interior & Audit Expansion (`81/81` checks PASS):** Lifted `Crop #7` coffee table (`0.59 → 0.81`) with worn satin lacquer & brass corners, dressed `Crop #8` kitchenette (`1.06`) with bowls/teapot/canister, restored flowing vines on smooth cream paper (`Crop #9: 0.96`), bottle-green door with edge wear, exact `i03` sconce target (`p90 = 116`), tamed `i04` sconce (`162 → 142`), wired `HALL_steps_right` into `bounce.json` (`0.15 ≤ 0.18` stop), and added false-front & full set-piece audits.

---

## Landmark Discovery: 3-Family Reasoning-Tier Blind Calibration Study

When the lower-tier panel (`Astra low`, `Opus high`, `Neon High`) reported `8.78 / 10` Visual and `9.64 / 10` Technical (with `Astra low` just `0.07` below `9.0`!), the user asked a pivotal scientific question (`11:32`, `11:55`, `12:15`): **how does judge reasoning tier affect scoring accuracy and code-bug detection?**

We ran **strictly blind re-audits** on the exact immutable `Opus-R8` commit (`714c83f`) across all three model families at their maximum reasoning tier — with **zero visibility** into the lower-tier scores or sibling judges.

### Complete 3-Family Calibration Matrix (`Opus-R8`, Commit `714c83f`)

| Model Family | Lower Tier (`Vis / Tech`) | **Top Tier Blind (`Vis / Tech`)** | Visual Shift (`Δ`) | Tech Shift (`Δ`) | Gate Flip |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`GPT-6.3-Astra`** (`low → high`) | `8.93` / `9.75` PASS | **`7.87`** (`Ext 7.95 / Int 7.75`) / **`8.90`** FAIL | **`−1.06`** | **`−0.85`** | **PASS → FAIL** |
| **`Claude Opus 5.6`** (`high → xhigh`) | `8.55` / `9.62` PASS | **`7.80`** (`Ext 7.90 / Int 7.65`) / **`8.80`** FAIL | **`−0.75`** | **`−0.82`** | **PASS → FAIL** |
| **`Gemini Neon`** (`High → XHigh`) | `8.87` / `9.55` PASS | **`7.51`** (`Ext 7.66 / Int 7.29`) / **`8.65`** FAIL | **`−1.36`** | **`−0.90`** | **PASS → FAIL** |
| **3-Judge Panel Mean** | **`8.78` / `9.64` PASS** | **`7.73` (`Ext 7.84 / Int 7.56`) / `8.78` FAIL** | **`−1.06`** | **`−0.86`** | **3–0 PASS → 3–0 FAIL** |

### Why Top-Tier Judges Dropped Scores — Concrete Root-Cause Bugs Lower Tiers Missed

Top-tier judges did not merely "grade harsher" — they ran **raw pixel forensics and deep AST/source inspection** that caught real bugs all three lower-tier judges missed:

1. **Confirmed User's `海鮮酒家` Red-Neon Washout (`Astra high` + `Opus xhigh` + `Neon XHigh`):** Gold Chinese neon characters measure median `G/R = 0.30–0.31` (deep crimson); `Opus-R8` measured **`0.67–0.69`** (>2× green/white washout).
2. **Traced Hidden `post/grade.py` Contrast Swings (`Opus xhigh` + `Neon XHigh`):** `i03` crushed **`33.3%`** of pixels below luma 16 (Gold `15.7%`, lower door panel luma `6` vs Gold `21`) due to 24 hand-keyed `TIMING` beats and `PUNCH` swinging from `+1.7` (`f428`) to `-0.35` (`f470`), directly contradicting `grade.py`'s uniform-constants claim.
3. **Sub-Pixel Wire-Mesh Aliasing Math (`Neon XHigh`):** `mats.py:822–825` modeled `0.69 mm` safety wires — aliasing below 1 pixel at camera distance so the diamond wire disappeared in `i02`–`i04`!
4. **10+ Genuine Axis B Audit Blind Spots Across All Three Top-Tier Judges:**
   - `crops.py` upsampled `1664×936` Gold stills to `1920×1080` before measuring micro-texture (artificially inflating R8 ratios).
   - Missing cross-module cache dependencies in `manifest.py`; moving `CRATE_*` props baked into static `FURN` BVH in `sweep.py`; un-collided `HALL_street_neon` slab at `y=10.98`; `bounce.py` only testing the easy endpoint `f438` (door 19% open) while skipping `f448` (50% open); sign-clearance formula drift (`126.7 mm` reported vs `141.8 mm` actual); and a grey pipe terminating in mid-air across Shot 06's window.

**Permanent Policy Upgrade Locked:** From `Opus-R9` onward, ALL THREE judges run permanently at their calibrated top reasoning tier: **`GPT-6.3-Astra (high)` + `Claude Opus 5.6 (xhigh)` + `Gemini Neon (XHigh)`**, strictly blind! See [`docs/reports/r8_3family_calibration.md`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/docs/reports/r8_3family_calibration.md) for the complete per-shot calibration breakdown.

---

## Screenshots

### `Opus-R8` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R8 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r8/contact_sheet.jpg)
![Opus-R8 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r8/interior_contact_sheet.jpg)
![Opus-R8 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r8/surface_crops_1to1.jpg)
