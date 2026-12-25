# Stage 09: `Opus-R6` — Narrow Symmetrical `#408` Hall, Stroke-Breaking Wet Road Film, Lit Taxi Cab & Depth-Haze Fix

- **Historical Window:** `2026-12-26 04:55 +1100` → `06:47 +1100`
- **Round Timing (Measured Wall-Clock):** **111.6 min total** (`~99 min` build + **`274 s` (`4.5 min`)** `final.sh r6 --fast`, `81.0 s` 1,800f sweep + `12 min` parallel 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `eb3ad49`, `e27602f`

---

## Summary of Changes Made

1. **Narrow Symmetrical `#408` Hallway & Under-Cabinet Kitchen Light (`i01`–`i04`):**
   - Rebuilt the foyer into Gold's narrow symmetrical corridor with an off-camera lifting hallway partition (audited never visible while moving) so both `i03` symmetry and `i04`'s wide `JENEY LOBSTER SEAFOOD` reveal work cleanly.
   - Added warm under-cabinet strip lighting in `i02` (exact Gold median `48`), floral brocade armchair, visible rosewood coffee-table grain, and rainy neon/bus depth outside the `i01` window.
2. **Hero Taxi, Turning Hoods & Depth-Pass Bugfix:**
   - Straightened Crown Comfort beltline, closed the under-sill light gap with chassis rails, built chrome lamp wells behind ribbed lenses, added a dimly-lit cab with driver, and fixed head-following poncho hoods (`0` hair pokes, verified by new hood audit check).
   - Fixed a latent bug in `post/grade.py` where the depth pass had never been wired to distance haze — immediately dropping `Street canyon` over-busy micro-texture from `1.71 → 1.08` and adding authentic humid aerial depth!
   - Halved grain to `0.0060`, bringing **6 of 9** 1:1 surface crops to `≥ 0.88` (`Wall 1.12`, `Sign backing 0.90`, `Pants/boots 0.98`, `Pavers/kerb 1.03`, `Street canyon 1.08`, `Kitchen benchtop 0.91`), `78/78` audit checks PASS.

---

## Judge Panel & Scorecard (`Opus-R6` — `+0.33` Combined Visual, `+0.47` Interior Jump!)

| Judge (Reasoning Tier) | Exterior (6) | Interior `#408` (4) | Combined Visual (10) | Axis B Technical | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (low)`** | `8.62` (`+0.29`) | `8.50` (`+0.35`) | **`8.57`** (`+0.31`) | **`9.75` PASS** | Axis A FAIL · Axis B PASS |
| **Judge #2 — `Claude Opus 5.6 (high)`** *(blind)* | `8.29` (`+0.17`) | `8.41` (`+0.41`) | **`8.34`** (`+0.27`) | **`9.58` PASS** (`+0.03`) | Axis A FAIL · Axis B PASS |
| **Judge #3 — `Gemini Neon (High)`** | `8.40` (`+0.29`) | `8.23` (`+0.65`) | **`8.33`** (`+0.43`) | **`9.50` PASS** | Axis A FAIL · Axis B PASS |
| **3-Judge Mean (`R5 → R6`)** | **`8.44`** (**`+0.25`**) | **`8.38`** (**`+0.47`**) | **`8.41`** (**`+0.33`**) | **`9.61` (3–0 PASS)** | **Axis A FAIL · Axis B PASS** |

---

## Key Judge Recommendations Carried Into `Opus-R7`

1. **Three-Quarter Foreground Taxi & Ribbed Tail Lamps:** Stage `KF 3627` at a bold three-quarter angle with a real water-droplet spray fan in `01`/`i04`, replace `LD 7281`'s round red tail discs with rectangular ribbed lenses, and letter all four sides of the `TAXI` roof box.
2. **Color-Separated Wet Reflections & Shot 06 Brightness:** Replace R6's crumpled-foil single red asphalt blotch in Shot 02 with separate amber/crimson/emerald streaks, remove paver white speckle, and lift Shot 06 wet pavement highlights (`0.8% → 12–18%`).
3. **Stained Grey-Cream Facades, Scooter & Cream Wallpaper:** Shift orange-brown facades to grey-cream rain-stained concrete with denser AC units & cages, restore the curbside delivery scooter in Shot 05, upgrade `#408`'s coffee table & aged cream wallpaper, and add **light-continuity (`bounce.py`) & shut-door strip audits** for the flown hallway set piece.

---

## Screenshots

### `Opus-R6` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R6 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r6/contact_sheet.jpg)
![Opus-R6 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r6/interior_contact_sheet.jpg)
![Opus-R6 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r6/surface_crops_1to1.jpg)
