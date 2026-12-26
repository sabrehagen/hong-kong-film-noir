# Stage 05: `Opus-R2` — Mirror Wet Film, Motion Proof, Film Noir CC0 Audio Stack & Unanimous 3–0 Benchmark Victory Over Neon R12

- **Historical Window:** `2026-12-25 13:46 +1100` → `16:05 +1100`
- **Round Timing (Measured Wall-Clock):** **138.8 min total** (`117 min` build + `50.0 s` 6-shot render + `181`-frame doorway motion proof + `21 min` 3-judge benchmark audit)
- **Builder:** `Claude Opus 5.6 (xhigh)` (visuals/Blender) + Coordinator CPU audio pipeline (`audio/build_noir_audio.py`)
- **Source Commit Preserved:** `58d1d8f` + `audio/build_noir_audio.py` & `audio/cc0_library/SOURCES_LICENSE.json`

---

## Summary of User Direction & Changes Made

1. **Reinstated 3-Judge Panel & Official 2-Round Benchmark (`14:28`):**
   - User reinstated `GPT-6.3-Astra` alongside `Claude Opus 5.6 (high)` and `Gemini Neon (High)` for the official 2-round benchmark (`Opus-R2` vs `Neon R12`) to select the winning production codebase.
2. **`Opus-R2` Visual & Technical Breakthroughs (`58d1d8f`):**
   - **Mirror Wet Film & Puddle Basins:** Restored Shot 06 wet pavement highlights (`2.1% → 19.3%`, Gold `17.8%`), nailed Shot 02 `road_med = 27` / `adjP90 = 28` (Gold `28 / 28`), rotated Shot 05 corridor Eco-Pavers `90°`, cooled `R:B` (`04: 1.89`, `05: 1.96`), and built recessed brick spalls in Shot 06.
   - **Vehicles, Crowds & Motion Proof:** Upgraded Crown Comfort halogen headlamps & segmented tail lamps, added pedestrian walk cycles and PVC ponchos, upgraded `checks/audit.py` to **true mesh footprints including 55 umbrella canopies** (`0` overlaps across all 1,800 frames, `0` coincident faces, `0` visibility keys), locked smoothed exposure (`≤ 0.043` stops/frame), and verified a 181-frame doorway motion proof (`35/35` injected blinks caught, max flicker `0.50 < 0.60`).
3. **Cinema-Grade Film Noir Voiceover & CC0/PD Hong Kong Spatial Audio Overhaul (`14:50–15:04`):**
   - Responding to the user's critique of harsh synthetic rain static and missing street/foley realism, built [`audio/build_noir_audio.py`](https://github.com/__OWNER__/hong-kong-film-noir/blob/main/audio/build_noir_audio.py) sourcing **36 ear-verified CC0 / Public Domain recordings** (`audio/cc0_library/SOURCES_LICENSE.json` — USC SSE/Red Library/Gold Tape studio foley + real Radio Aporee Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet traffic, and street chatter field recordings).
   - Synthesized a gravelly hardboiled private-eye **Film Noir detective voiceover** via local Kokoro ONNX (`0.78*am_onyx + 0.22*bm_george`, ribbon-mic EQ, dark-room plate, gentle sidechain ducking, two-pass EBU R128 mastering to **`-16.0 LUFS / -1.5 dBTP`**).
   - *(Note: The script committed here captures the finalized Hungarian pronunciation **`{"Jeney": "jˈɛnɛiː"}`** — smooth evenly stressed "Ye-ne-ii" refined across user ear checks in Stages 06–07.)*

---

## Official 3-Judge 2-Round Benchmark Scorecard (`Opus-R2` Wins Unanimously 3–0!)

| Build | Judge #1 (`GPT-6.3-Astra low`) Vis / Tech | Judge #2 (`Claude Opus 5.6 high`) Vis / Tech | Judge #3 (`Gemini Neon High`) Vis / Tech | **3-Judge Visual Mean** | **3-Judge Tech Mean** | **Composite** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Neon R12 (`96dab6d`, 12 rounds) | `7.55` / `9.40` | `6.83` / `8.80` | `7.80` / `9.55` | `7.39` | `9.25` | `8.32` |
| **`Opus-R2`** (`58d1d8f`, 2 rounds) | **`7.77`** / `9.30` | **`7.57`** / **`9.25`** | **`8.48`** / **`9.75` PASS** | **`7.94` (`+0.55`)** | **`9.43` (`+0.18`)** | **`8.69` (`+0.37`)** |

- **Opus-R2 Per-Shot:**
  - `Astra low`: `01: 7.35`, `02: 8.20`, `03: 8.05`, `04: 7.30`, `05: 7.70`, `06: 8.00` (**`7.77`**)
  - `Opus high`: `01: 7.50`, `02: 7.70`, `03: 7.60`, `04: 7.10`, `05: 7.70`, `06: 7.80` (**`7.57`**)
- **Decision Locked:** Per the user's benchmark rule, `opus_build/` officially became the sole production hill-climbing branch going forward.

---

## Key Recommendations Carried Into `Opus-R3`

- **Break the Procedural CG Ceiling (`~7.9 → 9.0+`):** Adopt real **CC0 scanned PBR textures** (Poly Haven & AmbientCG), scanned CC0 3D furniture/props, Blender Cloth-simulated PVC ponchos, `MPFB` anatomical human heads, and native **`1920×1080 @ 128 spp`** OIDN `ACCURATE` stills.
- **Integrate User Directives:** Rebuild the `#408` interior against Astra's new **Oriental Heritage** references (`hk_interior_v1`), port `backyard-pov` human eye blinks/seated knees/gait, fix look-down foot sliding (`0.000 mm` planted boots), add Ackermann vehicle steering, and expand collision & motion proofs.

---

## Screenshots

### `Opus-R2` 6-Shot Contact Sheet (`1440×810 @ 64 spp`)
![Opus-R2 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r2/contact_sheet.jpg)

### Single-Sided Hero Seafood Rear Casing Proof (`Opus-R2`)
![Opus-R2 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r2/proof_seafood_rear.jpg)
