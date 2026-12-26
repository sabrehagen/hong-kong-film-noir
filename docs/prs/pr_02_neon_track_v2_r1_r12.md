# Stage 02: Neon Track Hill Climbing (`v2-R1` → `v2-R12`) & Blender 5.2.6 Architecture Overhaul

- **Historical Window:** `2026-12-24 10:09 +1100` → `2026-12-25 02:13 +1100` (with Opus Judge #2 baseline finalized `2026-12-25 09:40 +1100`)
- **Round Timings (Measured Wall-Clock):**
  - `v2-R1` → `v2-R9.5` (including CPU-only rounds R6–R8 & paused 594-frame production render): **802.8 min** across Dec 24
  - **`v2-R10`** (`d68b90a`, build + `42.5 s` dual-4090 render + 3-judge audit): **60.2 min**
  - **`v2-R11`** (`4d188c9`, build + `49.1 s` dual-4090 render + 3-judge audit): **55.3 min**
  - **`v2-R12`** (`96dab6d`, build + `50.3 s` dual-4090 render + 2 available judges): **50.5 min** *(Judge #2 added after Claude re-auth)*
- **Source Commits Preserved:** `a9edae9` / `4c17003` (`v2-R9.5`), `d68b90a` (`v2-R10`), `4d188c9` (`v2-R11`), `96dab6d` (`v2-R12`)

---

## Summary of User Direction & Changes Made

1. **Strict `9.5 / 10` Reference-Match Hill Climb (`v2-R1` → `v2-R9`):**
   - User halted an early render (`10:09`) to enforce rigorous visual hill-climbing against `hk_v2` Gold References.
   - User caught key spatial and atmospheric issues mid-climb: unclipping `JENEY LOBSTER SEAFOOD` (`11:55`), removing duplicate signage on the opposite side of the road (`12:29`), and supplying a dedicated **Shot 05 atmospheric color-balance reference crop** (`12:31`) while introducing `GPT-6.3-Astra` as a co-judge and direct builder (`v2-R5` / `R7` / `R8`), followed by `Claude Opus 5.6 (high)` when Codex credits temporarily paused.
   - Rebuilt all 13 linked `.blend` areas (`SHELL`, `DOOR`, `LIVING`, `KITCHEN`, `PROPS`, `FACADE`, `STREET`, `NEON_SHOPS`, `SKYLINE`, `STREET_PROPS`, `LIFE`, `BODY`, `LIGHT`), climbing `Gemini Neon (High)` from **`4.9` (`R0`) → `7.63` (`R9`)**.
2. **Dual-Axis Tri-Judge Architecture Overhaul (`v2-R9.5` → `v2-R12`):**
   - User upgraded the gate (`23:13`) to require **`9.5 / 10` on BOTH Photographic Fidelity AND Technical Blender Architecture**, scored by a 3-family panel (`GPT-6.3-Astra low`, `Claude Opus 5.6 high`, `Gemini Neon High`).
   - **`v2-R9.5` (`4c17003`):** Introduced pure-`bmesh` `core/bkit.py`, colorspace/material caching, `core/manifest.py` provenance, and Cycles glossy/volume tuning.
   - **`v2-R10` (`d68b90a`):** Slashed objects **`20,990 → 2,327` (`-88.9%`)**, unique meshes **`14,075 → 1,304` (`-90.7%`)**, assembly **`9.12 s → 2.73 s`**, and 6-shot dual-4090 render time **`103.7 s → 42.5 s` (`2.4×` faster)** via Geometry Nodes EcoPavers, shared Crown Comfort taxi & umbrella instancing, unified physical lighting (`44` lights, `0` fake glossy strips), and baked vertex-color `BODY` crease AO.
   - **`v2-R11` (`4d188c9`):** Zstd `.blend` compression (`93 MB → 56.7 MB`), `shader_ao = 0` enforced scene-wide, `435` instanced AC units (`NEON_SHOPS.blend` `46.66 MB → 4.47 MB`), unified SHA-256 `core/manifest.py` + POSIX-atomic locks + OpenImageIO EXR verification, and `proof_seafood_rear.jpg` rear-casing verification.
   - **`v2-R12` (`96dab6d`):** Consolidated to **`44` lights (`5` diffuse-only)**, **`444` materials**, **`48.20 MB` Zstd**, unified Blender 5.2.6 version/asset manifest + `--scene` gate (`tools/test_pipeline.py` PASS), restored deep crimson neon, fixed `LD 7281` glass static & Shot 02 boot sheen, and tightened Shot 03/06 framing.

---

## Judge Panel & Scorecard Progression (`v2-R0` → `v2-R12`)

### Early Visual Climb (`v2-R0` → `v2-R9`)
| Round | `Gemini Neon (High)` | `GPT-6.3-Astra (high)` | `Claude Opus 5.6 (high)` | Milestone |
| :--- | :---: | :---: | :---: | :--- |
| `v2-R0` | `4.90` | — | — | Baseline against locked `hk_v2` Gold |
| `v2-R1` | `5.90` (`+1.00`) | — | — | 5 parallel builders; `62°` documentary lens |
| `v2-R2` | `6.50` (`+0.60`) | — | — | Uncropped `JENEY LOBSTER SEAFOOD`, tactile strip |
| `v2-R3` | `6.70` (`+0.20`) | — | — | Mirror wet bitumen + 24 splash ripples |
| `v2-R4` | `6.80` (`+0.10`) | `6.10` | — | Astra process review & dual-judge introduced |
| `v2-R5` | `6.90` (`+0.10`) | *(builder)* | `5.80` | Astra direct rebuild; single-side hero sign |
| `v2-R6` | `7.10` (`+0.20`) | `6.22` (`+0.12`) | *(auth err)* | Plumb vertical 45/45 signs; cow-hide road fixed |
| `v2-R7` | `6.70` (`-0.40`) | `6.12` (`-0.10`) | — | Regressed dry roads & trouser crease step |
| `v2-R8` | `7.40` (`+0.70`) | *(rate limit)* | — | Restored wet reflections, glass, & menu margin |
| `v2-R9` | `7.63` (`+0.23`) | — | — | Open Shot 03 sky canyon, fish crates, audio sync |

### Tri-Judge Dual-Axis Overhaul (`v2-R9.5` → `v2-R12`, Gate `≥ 9.50`)
| Round | Judge #1 (`Astra low`) Vis / Tech | Judge #2 (`Opus 5.6 high`) Vis / Tech | Judge #3 (`Neon High`) Vis / Tech | **Tri-Judge Mean Vis** | **Tri-Judge Mean Tech** | Gate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`v2-R9.5`** (`4c17003`) | `7.15` / `7.40` | `6.60` / `6.50` | `7.73` / `6.00` | **`7.16`** | **`6.63`** | FAIL |
| **`v2-R10`** (`d68b90a`) | `7.33` / `8.90` | `6.63` / `7.80` | `8.08` / `8.40` | **`7.35`** (`+0.19`) | **`8.37`** (`+1.74`) | FAIL |
| **`v2-R11`** (`4d188c9`) | `7.45` / `9.20` | `6.77` / `8.50` | `7.55` / `9.35` | **`7.26`** (`-0.09`) | **`9.02`** (`+0.65`) | FAIL |
| **`v2-R12`** (`96dab6d`) | **`7.55`** / **`9.40`** | **`6.83`** / **`8.80`** | **`7.80`** / **`9.55` PASS** | **`7.39`** (`+0.13`) | **`9.25`** (`+0.23`) | **FAIL** *(Benchmark Baseline)* |

---

## Key Judge Recommendations & Next Pivot

- All 3 judges confirmed **Technical Architecture surged `+2.62` (`6.63 → 9.25`)**, while **Photographic Fidelity plateaued around `7.39`** (too dark & overly amber across Shots 02/05/06, smooth wet roads at ~50% of Gold `adjP90`, boxy taxis, mannequin crowds, and tight Shot 06 framing).
- **User Pivot (`2026-12-25 01:51 +1100`):** Commissioned **`Claude Opus 5.6 (xhigh)`** to build a **clean-sheet from-scratch Blender 5.2.6 scene** in an isolated git worktree (`opus_build/`), run 2 hill-climb rounds (`Opus-R0` → `Opus-R2`), and benchmark it head-to-head against Neon R12 (`7.39` Vis / `9.25` Tech).

---

## Screenshots

### `v2-R9.5` Baseline → `v2-R10` → `v2-R11` → `v2-R12`
![v2-R9.5 Baseline Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/neon-v2/r9_5_contact_sheet.jpg)
![v2-R10 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/neon-v2/r10_contact_sheet.jpg)
![v2-R11 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/neon-v2/r11_contact_sheet.jpg)
![v2-R12 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/neon-v2/r12_contact_sheet.jpg)

### Single-Sided `海鮮酒家 / JENEY LOBSTER SEAFOOD` Rear Casing Proof (`v2-R12`)
![v2-R12 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/neon-v2/r12_proof_seafood_rear.jpg)
