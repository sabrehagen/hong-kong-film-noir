# Stage 12: `Opus-R9` — First Calibrated Top-Tier Round (Crimson Channel Neon, Shadow Rescue, Stitched Boots & Working Hawker)

- **Historical Window:** `2026-12-26 11:30 +1100` → `14:25 +1100`
- **Round Timing (Measured Wall-Clock):** **174.2 min total** (`~150 min` build/retune + **`402 s` (`6.7 min`)** `final.sh r9 --fast`, `101.3 s` sweep + **`24 min`** parallel top-tier 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)` · **Top-Tier Blind Panel:** `GPT-6.3-Astra (high)` + `Claude Opus 5.6 (xhigh)` + `Gemini Neon (XHigh)`
- **Source Commits Preserved:** `3066880`, `b6e3dec`

---

## Summary of `Opus-R9` Changes (`b6e3dec`)

1. **Crimson Channel-Letter Neon & Shadow Rescue:** Rebuilt `海鮮酒家` (plus `金龍酒家`, `明華賓館`, `押`) as deep crimson channel letters matching Gold's `G/R` ratio (`0.32 / 0.25 / 0.31` vs Gold `0.35 / 0.27 / 0.26`). Removed R8's dark-toe contrast crush (`i03` `< 0.03` dark pixels dropped **`20.3% → 1.7%`**, lower door luma **`5.9 → 18.2`**, Shot 02 median **`44 → 56`**), rebuilt fluted amber sconces, and modeled real welded diamond wire mesh inside pebbled door glass.
2. **Hero Craft & Axis B Upgrades (`81/81` checks PASS):** Sculpted clothed working hawker looking down at steaming pans, stitched & laced Shot 02 trail boots, lifted `Crop #5` PVC ponchos (`0.79 → 1.07`), gave taxi slatted grille + layered tail lamps + rear `5 SEATS`, turned Shot 06 hallway to reveal mailboxes, implemented import-closure `manifest.py`, ground-mesh occlusion for stowed set pieces, removed moving `CRATE_*` from static `FURN` BVH, synced sign clearance (`141.8 mm`), and smoothed glance (`4.23°/f`).

---

## Calibrated Top-Tier 3-Judge Scorecard (`Opus-R8 → Opus-R9`, Strictly Blind)

| Top-Tier Judge | R8 Vis | **R9 Vis (`Δ`)** | R9 Ext / Int | R8 Tech | **R9 Tech (`Δ`)** | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `7.87` | **`8.14`** (`+0.27`) | `8.20` / `8.05` | `8.90` | **`9.10`** (`+0.20`) | FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `7.80` | **`7.95`** (`+0.15`) | `8.03` / `7.81` | `8.80` | **`8.90`** (`+0.10`) | FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `7.51` | **`7.69`** (`+0.18`) | `7.78` / `7.54` | `8.65` | **`8.90`** (`+0.25`) | FAIL |
| **3-Judge Top-Tier Mean** | **`7.73`** | **`7.93` (`+0.20`)** | **`8.00` / `7.80`** | **`8.78`** | **`8.97` (`+0.19`)** | **FAIL** |

- **Per-Shot Means (R9):** `01: 7.97`, `02: 8.20`, `03: 8.25` *(best)*, `04: 7.77`, `05: 7.92`, `06: 7.93` | `i01: 7.85`, `i02: 7.82`, `i03: 7.82`, `i04: 7.72`.
- **Easter Egg (`海鮮酒家 / JENEY LOBSTER SEAFOOD`):** Unanimous **3/3 PASS**.

---

## Key Top-Tier Judge Recommendations Carried Into `Opus-R10`

1. **Restore Wet-Road Crimson Speculars & `#408` Frontage Glow:** Re-enable glossy visibility on `neon_seafood` (`rig.py:45`, cut to `46 W` diffuse-only in R9, which dropped Shot 05 red streaks `7.3% → 1.5%`) and restore `neon_mingwah` (`0.3 W → 2–3 W`) for Shot `06` red bounce & brass `408`.
2. **Retire `grade.py` Interior Band-Aids & Fix Materials Natively:** Remove `ev=-2.16 / soft=2.9` override on `i03`, cut unsharp mask (`0.20 → 0.11`), rebuild opaque orange sconces as real translucent frosted glass with visible bulbs, clear milky lavender `i02` door glass (`119/12 → ~77/34`), replace zebra-striped rosewood lacquer, and repaint organic branching plum-blossom wallpaper.
3. **Close All 5 Remaining Axis B Gaps:** Include moving `CRATE_*` in dynamic leg checks, fix `fly_z` slice seam (`328/328`), retest swaying umbrellas & splashes, evaluate **both endpoints** in `bounce.py`, measure micro-texture on native `1664×936` Gold grid, and upgrade `manifest.py` `closure()` to Python `ast` + font hashing.

---

## Screenshots

### `Opus-R9` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R9 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r9/contact_sheet.jpg)
![Opus-R9 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r9/interior_contact_sheet.jpg)
![Opus-R9 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r9/surface_crops_1to1.jpg)
