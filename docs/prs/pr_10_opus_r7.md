# Stage 10: `Opus-R7` — Three-Quarter Taxi Droplet Fan, Stained Concrete Facades, Cream Wallpaper & Light-Continuity Audits

- **Historical Window:** `2026-12-26 06:47 +1100` → `08:50 +1100`
- **Round Timing (Measured Wall-Clock):** **123.2 min total** (`~112 min` build + **`299 s` (`5.0 min`)** `final.sh r7 --fast` [incl. `43 s` new `bounce.py` light-continuity proof & `84.0 s` 1,800f sweep] + `11 min` parallel 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `fb4d110`, `77d7f38`

---

## Summary of Changes Made

1. **Three-Quarter Crown Comfort Taxi & Street Realism (`01`, `04`, `05`, `06`):**
   - Staged `KF 3627` at a bold 3/4 angle in `01`/`i04` with a translucent water-droplet spray fan, rectangular multi-chamber ribbed tail lamps on `LD 7281`, recessed corner lenses, and 4-sided `TAXI` roof lettering.
   - Shifted facades from uniform orange-brown to rain-stained grey-cream concrete with denser cages, plants, laundry, and AC units; restored the curbside yellow-plate scooter in `05` and narrow 1-door porch in `06`.
   - Restored separate amber, crimson, and emerald reflections on Shot 02 asphalt (`4.7%` bright pixels) and boosted Shot 06 wet pavement reflections **`0.8% → 14.4%`** (Gold `17.8%`).
2. **Oriental `#408` Interior & Proactive Axis B Remediation (`80/80` checks PASS):**
   - Added brass-bracketed rosewood coffee table + crochet antimacassar + rain-beaded window (`i01`), canister shelf + striped kitchen towel + wok/skimmer (`i02`), aged cream wallpaper (`Crop #9: 0.89`), and **8 of 9** 1:1 surface crops clearing `≥ 0.88`.
   - Proactively caught and fixed an off-camera stair-footing bug (`26 cm` boot intrusion into `#408` steps) and added steps to `sweep.py`.
   - Added `render/bounce.py` light-continuity checks and strict `100%` (`533/533` rays) hero-sign visibility checks across all 4 shots (`01`, `03`, `04`, `i04`).

---

## Judge Panel & Scorecard (`Opus-R7` — First Individual `9.0+` Shots Under Lower-Tier Panel!)

| Judge (Reasoning Tier) | Exterior (6) | Interior `#408` (4) | Combined Visual (10) | Axis B Technical | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (low)`** | `8.80` (`+0.18`) | `8.70` (`+0.20`) | **`8.76`** (`+0.19`) | **`9.70` PASS** (`-0.05`) | Axis A FAIL · Axis B PASS |
| **Judge #2 — `Claude Opus 5.6 (high)`** *(blind)* | `8.48` (`+0.19`) | `8.47` (`+0.06`) | **`8.48`** (`+0.14`) | **`9.60` PASS** (`+0.02`) | Axis A FAIL · Axis B PASS |
| **Judge #3 — `Gemini Neon (High)`** | `8.70` (`+0.30`) | `8.56` (`+0.33`) | **`8.65`** (`+0.32`) | **`9.50` PASS** | Axis A FAIL · Axis B PASS |
| **3-Judge Mean (`R6 → R7`)** | **`8.66`** (**`+0.22`**) | **`8.58`** (**`+0.20`**) | **`8.63`** (**`+0.22`**) | **`9.60` (3–0 PASS)** | **Axis A FAIL · Axis B PASS** |

- **Peak Shots:** Shot 03 (`9.05` Astra / `8.90` Neon) & Shot 02 (`9.00` Astra / `8.95` Neon / `8.60` Opus).

---

## Key Judge Recommendations Carried Into `Opus-R8`

1. **Fix 4 Concrete Bugs Caught in R7:** Double `TAXI TAXI` roof-box lettering & duplicate `5 SEATS` badge; 4 mm stone landing-slab poke-through on Shot 06's false front; `HALL_steps_right` collected but unused in `bounce.py`'s toggle loop; and `CRATE_*` flown crates omitted from moving-piece visibility checks.
2. **Shot 05 Queue & Shot 03 Warmth:** Separate the 3 stall customers with the khaki-tan middle PVC cape + visible hawker face, warm Shot 03 back from cool `R:B 2.11 → ~2.55`, engrave `永興大押` onto the pawn coin, and restore Shot 06's left kerb guardrail.
3. **Revert `i03` Interior Regressions:** Restore continuous botanical vines on smooth cream paper, dark bottle-green door with edge-only chipping, visible diamond-wire mesh, and tame `i04`'s hot sconce (`p90 162 → ~132`).

---

## Screenshots

### `Opus-R7` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R7 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r7/contact_sheet.jpg)
![Opus-R7 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r7/interior_contact_sheet.jpg)
![Opus-R7 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r7/surface_crops_1to1.jpg)
