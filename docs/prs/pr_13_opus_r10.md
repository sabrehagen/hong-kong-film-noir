# Stage 13: `Opus-R10` — Wet-Road Crimson Reflections, Physically Lit `#408` Glass Sconces, Plum-Bough Wallpaper & AST Provenance (`8.08` Vis / `9.18` Tech)

- **Historical Window:** `2026-12-26 14:25 +1100` → `16:48 +1100`
- **Round Timing (Measured Wall-Clock):** **142.6 min total** (`~121 min` build + **`297 s` (`5.0 min`)** final pass / `363 s` full 10-still render, `130.2 s` 1,800f sweep + **`21 min`** parallel top-tier 3-judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)` · **Top-Tier Blind Panel:** `GPT-6.3-Astra (high)` + `Claude Opus 5.6 (xhigh)` + `Gemini Neon (XHigh)`
- **Source Commits Preserved:** `d387f5b`, `7e7d179` *(Pre-human-eye & Blueprint A/B pass)*

---

## Summary of `Opus-R10` Changes (`7e7d179`)

1. **Wet-Road Crimson & Amber Reflections Restored:** Re-enabled glossy visibility on `neon_seafood` (keeping R9's deep crimson faces) and restored `neon_mingwah`, lifting red wet-ground coverage across `01 / 04 / 05 / 06 / i04` from `4.9 / 0.1 / 1.5 / 3.9 / 0.5` → **`8.5 / 3.7 / 13.9 / 7.1 / 8.9`** (`road_pct128` `04 / 05`: `7.6 / 7.2`). *(3 temporary overhead red signs — `大押`, `茶樓`, `酒店` — supplied red road bounce while capped at `50/50` lights, queued for replacement by real vehicle taillights in R11.)*
2. **Physically Lit `#408` Interior:** Retired `grade.py`'s `i03` contrast/exposure override so `i03` is lit natively by its lamps (`p90 = 117`, `R:B = 3.39`, max frame exposure jump halved **`0.066 → 0.029` stops**). Rebuilt sconces as real translucent frosted glass with visible bulb cores, restored dark pebbled wired door glass in `i02` (`luma/std 119/12 → 86/30` vs Gold `77/34`), calmed oxblood rosewood lacquer, and repainted organic branching plum-bough wallpaper.
3. **All 5 R9 Axis B Audit Gaps Closed (`82/82` Checks PASS):** Included moving `CRATE_*` children in dynamic leg collision checks, fixed `fly_z` slice-seam accounting (`328/328`), added umbrella-sway & hopping rain-splash verification, evaluated **both endpoints** of every set-piece move in `bounce.json` (worst tile `0.108 < 0.12` stop), switched `crops.py` to native `1664×936` Gold grid, and upgraded `manifest.py` `closure()` to Python `ast` + font hashing.

---

## Calibrated Top-Tier 3-Judge Scorecard (`Opus-R8 → R9 → R10`, Strictly Blind)

| Top-Tier Judge | R8 Vis | R9 Vis | **R10 Vis (`Δ`)** | R10 Ext / Int | R8 → R9 → **R10 Tech** | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Judge #1 — `GPT-6.3-Astra (high)`** | `7.87` | `8.14` | **`8.32`** (`+0.18`) | `8.34` / `8.28` | `8.90 → 9.10 →` **`9.18`** (`+0.08`) | FAIL |
| **Judge #2 — `Claude Opus 5.6 (xhigh)`** | `7.80` | `7.95` | **`8.09`** (`+0.14`) | `8.13` / `8.01` | `8.80 → 8.90 →` **`9.10`** (`+0.20`) | FAIL |
| **Judge #3 — `Gemini Neon (XHigh)`** | `7.51` | `7.69` | **`7.83`** (`+0.14`) | `7.93` / `7.68` | `8.65 → 8.90 →` **`9.25`** (`+0.35`) | FAIL |
| **3-Judge Top-Tier Mean** | **`7.73`** | **`7.93`** | **`8.08` (`+0.15`)** | **`8.13` / `7.99`** | **`8.78 → 8.97 → 9.18` (`+0.21`)** | **FAIL** |

- **Per-Shot Means (R10):** `01: 8.15`, `02: 8.12`, `03: 8.36` *(best)*, `04: 7.95`, `05: 8.18`, `06: 8.05` | `i01: 7.91`, `i02: 8.14` *(best interior)*, `i03: 7.93`, `i04: 7.97`.
- **Easter Egg (`海鮮酒家 / JENEY LOBSTER SEAFOOD`):** Unanimous **3/3 PASS** (`533/533` rays clear in `01/03/04/i04`, `141.8 mm` lower gap, plumb vertical, opaque steel rear, distinct `GOLDEN DRAGON` in `05`).

---

## Key Top-Tier Judge Recommendations Carried Into `Opus-R11`

- Undo temporary R10 side-effects: remove the 3 non-Gold overhead red signs (`大押` clipped `Man Lee` in `04`) once real parented vehicle taillight/brake emitters are added; tone down `i03`'s `54 W` sconce wall burn (`206` vs Gold `145`); remove flat red `neon_seafood` reflection slab on `i04` landing; restore wet PVC sheen on Shot 05 capes; and include the 50 `FARCAR_*` background taxis (`vehicles.py:134`) in `sweep.py`.

---

## Screenshots

### `Opus-R10` Exterior, Oriental `#408` Interior & 1:1 Surface Crops (`1920×1080 @ 128 spp`)
![Opus-R10 Exterior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/contact_sheet.jpg)
![Opus-R10 Interior Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/interior_contact_sheet.jpg)
![Opus-R10 1:1 Surface Realism Crops](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/surface_crops_1to1.jpg)

### Single-Sided Hero Seafood Rear Casing Proof (`Opus-R10`)
![Opus-R10 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r10/proof_seafood_rear.jpg)
