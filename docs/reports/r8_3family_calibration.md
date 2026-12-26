# 3-Family Reasoning-Tier Judge Calibration Study (`Opus-R8`, Commit `714c83f`)

**Date:** `2026-12-26 11:32 → 12:35 +1100` (61.0 min total across 3 sequential blind runs)  
**Target Under Audit:** Immutable `Opus-R8` stills (`opus_build/stills/r8/`, 10 full-resolution `1920×1080` renders + 1:1 surface crops + rear sign proof + `metrics.json` + `bounce.json`) and exact `git show 714c83f` source code.  
**Protocol:** Strictly read-only, strictly blind (zero exposure to lower-tier verdicts, sibling judges, or live `Opus-R9` files), identical DSLR-at-100%-zoom `≥ 9.50 / 10` dual-axis gate.

---

## 1. Executive Finding

Upgrading all three judge families from their lower/standard reasoning tiers to their maximum reasoning tiers exposed a **systematic `+1.06` Visual / `+0.86` Technical score inflation** on lower tiers — and flipped the Axis B Technical Architecture gate from a unanimous **3–0 PASS (`9.64`)** to a unanimous **3–0 FAIL (`8.78`)**.

| Model Family | Lower Tier (`Vis / Tech`) | Top Tier Blind (`Vis / Tech`) | Visual Shift (`Δ`) | Tech Shift (`Δ`) | Axis B Gate Flip | Audit Time |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`GPT-6.3-Astra`** (`low → high`) | `8.93` / `9.75` | **`7.87`** (`Ext 7.95 / Int 7.75`) / **`8.90`** | **`−1.06`** | **`−0.85`** | PASS → FAIL | `6.3 min` |
| **`Claude Opus 5.6`** (`high → xhigh`) | `8.55` / `9.62` | **`7.80`** (`Ext 7.90 / Int 7.65`) / **`8.80`** | **`−0.75`** | **`−0.82`** | PASS → FAIL | `7.1 min` |
| **`Gemini Neon`** (`High → XHigh`) | `8.87` / `9.55` | **`7.51`** (`Ext 7.66 / Int 7.29`) / **`8.65`** | **`−1.36`** | **`−0.90`** | PASS → FAIL | `17.5 min` |
| **3-Judge Panel Mean** | **`8.78` / `9.64`** | **`7.73` (`Ext 7.84 / Int 7.56`) / `8.78`** | **`−1.06`** | **`−0.86`** | **3–0 PASS → 3–0 FAIL** | `~18 min` parallel |

Notably, cross-family convergence tightened dramatically at the top tier: `GPT-6.3-Astra (high)` (`7.87 / 8.90`) and `Claude Opus 5.6 (xhigh)` (`7.80 / 8.80`) landed within **`0.07` Visual / `0.10` Tech** of each other independently, and all three top-tier judges independently ranked `03 Canopy` highest and `i03 Hallway` worst.

---

## 2. Per-Shot Reasoning-Tier Shifts (`Top − Lower`)

| Shot | `Astra` (`hi − lo`) | `Opus` (`xhi − hi`) | `Neon` (`xhi − hi`) | Mean Shift |
| :--- | :---: | :---: | :---: | :---: |
| `01 Doorway` | `−1.00` | `−0.85` | `−1.25` | `−1.03` |
| `02 Pavement` | `−0.75` | `−0.52` | `−1.15` | `−0.81` |
| `03 Canopy` | `−0.90` | `−0.30` | `−1.00` | `−0.73` |
| `04 Panorama` | `−1.20` | `−0.93` | `−1.40` | `−1.18` |
| `05 Corridor` | `−1.25` | `−0.72` | `−1.25` | `−1.07` |
| `06 Lookback` | `−1.00` | `−0.58` | `−1.40` | `−0.99` |
| `i01 Living` | `−0.90` | `−0.80` | `−1.20` | `−0.97` |
| `i02 Kitchenette` | `−0.95` | `−1.04` | `−1.45` | `−1.15` |
| `i03 Hallway` | **`−1.50`** | **`−1.12`** | **`−2.05`** | **`−1.56`** |
| `i04 Threshold` | `−1.15` | `−0.64` | `−1.45` | `−1.08` |

---

## 3. Concrete Root-Cause Bugs Only Top-Tier Judges Caught

1. **Raw Pixel Proof of `海鮮酒家` Red-Neon Washout (`Astra high`, `Opus xhigh`, `Neon XHigh`):** Gold measures median `G/R = 0.30–0.31`; `Opus-R8` measured `0.67–0.69` (>2× green/white channel washout), independently confirming the user's naked-eye observation.
2. **Hidden `post/grade.py` Contrast Swings (`Opus xhigh`, `Neon XHigh`):** `TIMING` (`-1.52 stops`) and `PUNCH` (`+1.7` at `f428` → `-0.35` at `f470`) across 24/14 hand-keyed beats contradicted `grade.py`'s uniform-constants docstring and crushed `i03` (`33.3%` `< luma 16` vs Gold `15.7%`; lower door panel luma `6` vs Gold `21`) while softening `i04` (`PUNCH = -0.35, soft = 0.9`).
3. **Sub-Pixel Wire-Mesh Aliasing (`Neon XHigh`):** `core/mats.py:822–825` modeled `0.69 mm` safety wires (`2 * 0.020 / 58.0 m`), aliasing below 1 pixel at camera distance so diamond safety wire vanished across `i02`–`i04`.
4. **Gold Upsampling Inflation in `checks/crops.py` (`Astra high`, `Opus xhigh`):** Upsampling `1664×936` Gold references to `1920×1080` before computing micro-texture ratios artificially inflated `f0906` (`0.94 → 1.08`), `f0540` (`0.76 → 0.88`), and `i04` (`0.61 → 0.70`).
5. **Hidden Axis B Audit Blind Spots (`Astra high`, `Opus xhigh`, `Neon XHigh`):**
   - Missing cross-module cache dependencies in `manifest.py` (`ground`/`stalls` → `home.flown`, `canopy` → `farside.awning`).
   - Moving `CRATE_*` props baked into static `FURN` BVH in `sweep.py`; `HALL_street_neon` slab (`5.4×3.4 m` at `y = 10.98`) omitted from pedestrian collision checks during `f1–438`.
   - `render/bounce.py:48` only checked `partition_up` at easy frame `f438` (door 19% open), skipping `f448` (door 50% open).
   - Sign-clearance math drift between `audit.py` and `kit.py` (`126.7 mm` vs `141.8 mm`), and a grey pipe terminating in mid-air across Shot 06's window.

---

## 4. Policy Change Enacted

Starting with **`Opus-R9`**, all three judges were permanently upgraded to their calibrated top reasoning tier (**`GPT-6.3-Astra (high)`**, **`Claude Opus 5.6 (xhigh)`**, and **`Gemini Neon (XHigh)`**) and kept strictly blind on every round.
