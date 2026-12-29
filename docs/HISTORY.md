# Project history

The complete record behind the [README](../README.md): how the reference images were made, how rounds are judged, every round's scores and timings, and the video releases. Rounds are archived as pull requests #1 to #35; the bodies are in [`prs/`](prs/).

## Gold Reference Generation (`GPT-6.3-Astra`)

Before writing scene geometry, we generated and iteratively critiqued photorealistic visual reference suites using `GPT-6.3-Astra`'s built-in image generation:

1. **Initial Generic Night Neon (`references/approved`, Dec 23):** 6 `1672×941` PNGs establishing the apartment → neon street narrative (`v1 → v2`, reviewed to `9.5/10`).
2. **Downtown Hong Kong Pivot (`docs/references/hk_v1/`, Dec 23):** Following user critique that generic cyberpunk lacked authenticity, `GPT-6.3-Astra (high)` generated 6 Hong Kong street references + reconstruction notes (`BLENDER_NOTES.md`), driving 7 hill-climbing rounds (`4.9 → 7.8 / 10`).
3. **Locked Exterior Gold Suite — Busy Mong Kok (`docs/references/hk_v2/`, Dec 24):** Incorporating user feedback on authentic `200×100 mm` Hong Kong Eco-Pavers, `渠務署 DSD` drains, dark utility cargo trousers & trail boots, **Toyota Crown Comfort YXS10** taxis with chrome fender mirrors, and bustling steaming hawker stalls with wet-poncho crowds (`6 × 1664×936` PNGs + `2400×900` contact sheet + `BLENDER_NOTES.md` + `PROMPTS.md`).
4. **Locked Oriental Heritage `#408` Interior Gold Suite (`docs/references/hk_interior_v1/`, Dec 25):** `GPT-6.3-Astra (medium)` generated 4 cohesive `1664×936` interior views (seated living room, kitchenette, entrance hallway, doorway threshold) featuring aged ivory plum-blossom (`梅花`) wallpaper, `900 mm` lacquered rosewood wainscoting, stepped Chinese lattice fretwork, herringbone teak flooring, octagonal foyer tiles, scalloped brass sconces, red-and-gold `福` plaque, and a chipped bottle-green frosted diamond-wire door seamlessly aligned into exterior Shot `01`.

---

## Multi-Model Hill-Climbing Methodology & Strict Blind Tri-Judge Strategy

### Dedicated Builder vs. Strictly Blind 3-Family Panel
- **Single Dedicated Builder:** `Claude Opus 5.6 (xhigh)` owns all Blender scene engineering inside `opus_build/`, receiving unified, evidence-backed specifications synthesized after each judging cycle.
- **Three Independent Model-Family Judges:** Every round is audited in parallel by three separate model families — strictly read-only, strictly blind to sibling judges, inspecting all 10 full-resolution `1920×1080` renders, native-grid 1:1 surface crops (`surface_crops_1to1.jpg`), `proof_seafood_rear.jpg`, metrics/photometrics, and source code:
  1. **Judge #1:** `GPT-6.3-Astra` (`high` in R8–R18; upgraded to **`XHigh`** in R19 for an effort-matched 3-family XHigh panel)
  2. **Judge #2:** `Claude Opus 5.6 (XHigh)`
  3. **Judge #3:** `Gemini Neon (XHigh)`
- **Dual-Axis `≥ 9.50 / 10` Release Gate:** Both **Axis A (DSLR-at-100%-Zoom Photographic Fidelity)** and **Axis B (Technical Blender Architecture & Provenance)** must clear `≥ 9.50 / 10`, followed by a clean `--gate` 1,800-frame motion verification pass.

### Landmark Discovery: Reasoning-Tier Judge Calibration (`Opus-R8`, [Full Report](reports/r8_3family_calibration.md))

When lower-tier judges (`Astra low`, `Opus high`, `Neon High`) scored `Opus-R8` at **`8.78` Visual / `9.64` Technical (3–0 PASS)**, we ran a controlled **strictly blind re-audit** of the exact same immutable commit (`714c83f`) at each family's maximum reasoning tier. Every single model family dropped sharply — proving lower-tier judges systematically inflated scores by **`+1.06` Visual / `+0.86` Technical** and missed 10+ concrete pixel and code bugs:

| Model Family | Lower Tier (`Vis / Tech`) | **Top Tier Blind (`Vis / Tech`)** | Visual Δ | Tech Δ | Axis B Gate Flip |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`GPT-6.3-Astra`** (`low → high`) | `8.93` / `9.75` PASS | **`7.87` / `8.90` FAIL** | `−1.06` | `−0.85` | **PASS → FAIL** |
| **`Claude Opus 5.6`** (`high → xhigh`) | `8.55` / `9.62` PASS | **`7.80` / `8.80` FAIL** | `−0.75` | `−0.82` | **PASS → FAIL** |
| **`Gemini Neon`** (`High → XHigh`) | `8.87` / `9.55` PASS | **`7.51` / `8.65` FAIL** | `−1.36` | `−0.90` | **PASS → FAIL** |
| **3-Judge Panel Mean** | **`8.78` / `9.64` PASS** | **`7.73` / `8.78` FAIL** | **`−1.06`** | **`−0.86`** | **3–0 PASS → 3–0 FAIL** |

Top-tier judges uncovered raw pixel proof of `海鮮酒家` red-neon green-channel washout (`G/R 0.68` vs Gold `0.30`), hidden `post/grade.py` contrast swings crushing `i03` (`33.3%` `< luma 16`), sub-pixel `0.69 mm` safety-wire aliasing, `crops.py` Gold upsampling inflation, un-collided moving props, and single-endpoint bounce checks. From `Opus-R9` onward, **all three judges run permanently at their calibrated top tier**.

### Human-in-the-Loop Audits & Systemic Sweeps ([Full Report](reports/r9_human_eye_and_systemic_audit.md))
Human-eye review caught structural realism gaps that aggregate metrics masked:
- **After `Opus-R4`:** Flagging CG-smooth flat surfaces prompted the automated flat-surface micro-texture detector, the 9-panel 1:1 surface crop sheet, 34 new CC0 grime/4K-fabric packs, OpenVDB steam, and the `285 m` street canyon.
- **After `Opus-R9`:** 8 detailed human-eye observations were independently audited across all 3 top-tier judges with **24/24 verified (`0` Disagree)**, expanded into a **Whole-Scene Systemic Audit (Classes 1–5)** across all 10 shots, and paired with `GPT-6.3-Astra (high)`'s **Exterior & Interior Blender 5.2.6 Photorealism Blueprints (A & B)**.
- **After `Opus-R11` ([`Opus-R12` Open-Source Ecosystem Breakout Blueprint](reports/r12_ecosystem_blueprint.md)):** When `Opus-R11` achieved strong `#408` Interior (`+0.13`) and Axis B (`+0.07`) gains on Blender 5.3.1 but plateaued at `8.08 → 8.10` combined visual due to wet-road reflection collapse and static spray flipbooks, all 3 top-tier judges + the Open-Source Ecosystem Scout unanimously converged on a 5-pillar breakout plan: flat meshed puddles + Cycles 5.3.1 Adaptive Micropolygon Displacement (4K/8K CC0 EXR/PNG), zero-`bpy.ops` Mantaflow multi-frame OpenVDB steam/spray, MPFB2/MakeHuman CC0 `.mhclo` garments + crisp self-colliding cloth, 15–21 Poly Haven 4K CC0 street/`#408` models, and Blender 5.3.1's native optical compositor (`Fog Glow` + `35 mm Portra 400`).

---

## Complete Hill-Climbing History, Scores & Timings

### Track A — Early HK v1 Climb & Neon Track (`v2-R1` → `v2-R12`, Blender 5.2.6 LTS)

| Stage / Round | Date (`+1100`) | Wall-Clock Time | Render / Pipeline | Judge Panel | Visual Mean (`Δ`) | Tech Mean (`Δ`) | Key Breakthroughs | PR |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- | :---: |
| **Initial POV** | Dec 23 `12:03–16:08` | `244.6 min` | 1,800f 1080p | Astra `light` (refs) | *(baseline)* | — | `backyard-pov` adaptation, NUMA OOM fix, dual-4090 unlock | PR #1 |
| **HK v1 R1→R7** | Dec 23 `16:26–20:03` | `217.1 min` | 6-shot stills | Astra `high` | `4.9 → 7.8` (`+2.9`) | — | Authentic HK neon canopy, rough/dirty road pass | PR #1 |
| **Gold `hk_v2`** | Dec 24 `09:07–09:20` | `13.3 min` | 6 × `1664×936` | Astra `medium` | *(locked Gold)* | — | Eco-Pavers, trail boots, Crown Comfort taxis, hawkers, `JENEY LOBSTER SEAFOOD` | PR #1 |
| **`v2-R1 → R9`** | Dec 24 `10:09–18:28` | `~499 min` | CPU & Dual-4090 | Neon `High` (+Astra/Opus) | `4.90 → 7.63` | — | 13 linked areas, Shot 05 crop, plumb unclipped hero sign | PR #2 |
| **`v2-R9.5`** | Dec 24 `23:13–23:34` | `~21 min` | `103.7 s` (6-shot) | Tri-Judge *(lower)* | `7.16` | `6.63` | Phase 10A pure-`bmesh` `bkit`, manifest, Cycles tuning | PR #2 |
| **`v2-R10`** | Dec 24 `23:34–00:35` | `60.2 min` | `42.5 s` (`2.4×`↑) | Tri-Judge *(lower)* | `7.35` (`+0.19`) | `8.37` (`+1.74`) | Objects `20,990→2,327` (`-89%`), GN EcoPavers, `44` physical lights | PR #2 |
| **`v2-R11`** | Dec 25 `00:35–01:30` | `55.3 min` | `49.1 s` | Tri-Judge *(lower)* | `7.26` (`-0.09`) | `9.02` (`+0.65`) | Zstd (`56.7 MB`), `shader_ao = 0`, 435 instanced ACs, rear proof | PR #2 |
| **`v2-R12`** | Dec 25 `01:30–02:20` | `50.5 min` | `50.3 s` | Tri-Judge *(lower)* | **`7.39`** (`+0.13`) | **`9.25`** (`+0.23`) | `44` lights (`5` diff-only), `444` mats, `48.2 MB` Zstd (Benchmark Baseline) | PR #2 |

### Track B — Clean-Sheet `Claude Opus 5.6 (xhigh)` Track (`Opus-R0` → `Opus-R10` on Blender 5.2.6 LTS; `Opus-R11+` Native on Blender 5.3.1)

| Round | Date (`+1100`) | Wall-Clock Time | `final.sh` / Sweep | Judge Panel & Rubric | Exterior / Interior / **Combined Vis (`Δ`)** | **Axis B Tech (`Δ`)** | Key Breakthroughs | PR |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :--- | :---: |
| **`Opus-R0`** | Dec 25 `09:35–12:41` | `~89 min` *(active)* | `41.5 s` (64 spp) | 2-Judge *(Opus hi, Neon Hi)* | `7.32` / — / **`7.32`** | **`9.03`** | Clean-sheet `opus_build/`, `1.29 s` assemble, `26.7 MB` Zstd; tied Neon R12 on R0 | PR #3 |
| **`Opus-R1`** | Dec 25 `12:41–13:46` | `64.7 min` | `90.3 s` (64 spp) | 2-Judge *(Opus hi, Neon Hi)* | `7.60` / — / **`7.60`** (`+0.28`) | **`9.38`** (`+0.35`) | Wet bitumen/film shaders, `0` collisions (1,800f), overtakes Neon R12 on both axes | PR #4 |
| **`Opus-R2`** | Dec 25 `13:46–16:05` | `138.8 min` | `50.0 s` + motion | 3-Judge *(lower)* | `7.94` / — / **`7.94`** (`+0.55` vs R12) | **`9.43`** (`+0.18` vs R12) | **3–0 Benchmark Victory**, umbrella mesh sweep, Film Noir + 36 CC0 audio stack | PR #5 |
| **`Opus-R3`** | Dec 25 `16:05–20:32` | `267.1 min` | `--gate` `1080p` 128spp | 3-Judge *(lower, 10-shot)* | `8.24` / `7.61` / **`7.99`** | **`9.60` PASS** | Oriental `#408` interior Gold & rebuild, `backyard-pov` blinks/knees, `0.000 mm` slide | PR #6 |
| **`Opus-R4`** | Dec 25 `20:32–02:05` | `333.2 min` | `--gate` (`~66m`, 1800f) | 3-Judge *(lower, **strict 1:1 cap**)* | `7.80` / `7.45` / **`7.66`** *(reset)* | **`9.55` PASS** | Subdiv Crown Comfort, 10° frontage, 1,800f motion proof (`1.05%`), Hungarian `Jeney` | PR #7 |
| **`Opus-R5`** | Dec 26 `02:05–04:55` | `170.0 min` | `--fast` **`217 s`** / `76.5 s` | 3-Judge *(lower, strict 1:1)* | `8.19` / `7.91` / **`8.08`** (`+0.42`) | **`9.67` PASS** (`+0.12`) | **18× faster `--fast`**, 285 m canyon, subdiv buses, 34 CC0 packs, 4K twill, OpenVDB steam | PR #8 |
| **`Opus-R6`** | Dec 26 `04:55–06:47` | `111.6 min` | `--fast` **`274 s`** / `81.0 s` | 3-Judge *(lower, strict 1:1)* | `8.44` / `8.38` / **`8.41`** (`+0.33`) | **`9.61` PASS** (`-0.06`) | Narrow `#408` hall, wet stroke-breaking road, lit taxi cab, depth-haze bugfix | PR #9 |
| **`Opus-R7`** | Dec 26 `06:47–08:50` | `123.2 min` | `--fast` **`299 s`** / `84.0 s` | 3-Judge *(lower, strict 1:1)* | `8.66` / `8.58` / **`8.63`** (`+0.22`) | **`9.60` PASS** (`-0.01`) | 3/4 taxi droplet fan, stained grey-cream facades, cream wallpaper, `bounce.py` | PR #10 |
| **`Opus-R8`** | Dec 26 `08:50–11:30` | `160.7 min` | `--fast` **`334 s`** / `87.9 s` | 3-Judge *(lower, strict 1:1)* | `8.81` / `8.75` / **`8.78`** (`+0.15`) | **`9.64` PASS** (`+0.04`) | Separated queue + khaki cape, `永興大押` coin, wired glass, kerb rail (`81/81` checks) | PR #11 |
| **`Opus-R8` Calib.** | Dec 26 `11:32–12:35` | `61.0 min` | *(blind audit only)* | **Top-Tier Blind (`hi/xhi/XHi`)** | `7.84` / `7.56` / **`7.73`** (`−1.06`) | **`8.78` FAIL** (`−0.86`) | **3-Family Calibration Study:** exposed lower-tier inflation & 10+ root-cause bugs | PR #11 |
| **`Opus-R9`** | Dec 26 `11:30–14:25` | `174.2 min` | `--fast` **`402 s`** / `101.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | `8.00` / `7.80` / **`7.93`** (`+0.20`) | **`8.97`** (`+0.19`) | Crimson channel neon (`G/R 0.25–0.32`), shadow rescue, stitched boots, working hawker | PR #12 |
| **`Opus-R10`** | Dec 26 `14:25–16:48` | `142.6 min` | `--fast` **`297 s`** / `130.2 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.13`** / **`7.99`** / **`8.08`** (`+0.15`) | **`9.18`** (`+0.21`) | Wet crimson road reflections, real glass sconces, plum wallpaper, AST closure (`82/82`) | PR #13 |
| **Audits & Ecosystem** | Dec 26 `15:55–17:30` | `~95 min` | 6s GPU clip + OCIO A/B | **Top-Tier Blind (`24/24`)** | `24/24` verified *(0 disagree)* | `Blueprints A/B` | Human-eye & Classes 1–5 systemic audits, 6s walking clip, `OpenDRT Umbra` & `Camera Shakify` | PR #14 |
| **Architecture Docs** | Dec 26 `17:56` | `—` | *(documentation)* | — | — | — | Full Python module architecture (`12,988 LOC`) & engineering build-flow reference in `README.md` | [PR #15](https://github.com/sabrehagen/hong-kong-film-noir/pull/15) |
| **HiDPI Diagrams & 5.3.1** | Dec 26 `18:06` | `—` | *(diagrams + docs)* | — | — | — | Replaced inline Mermaid with 3 deterministic HiDPI PNG diagrams (`docs/diagrams/`) & Blender 5.3.1 engine docs | [PR #16](https://github.com/sabrehagen/hong-kong-film-noir/pull/16) |
| **Editorial Diagrams** | Dec 26 `19:11` | `—` | *(diagrams)* | — | — | — | Human-friendly light-editorial redesign of `FIG. 01–03` architecture diagrams (`GPT-6.3-Astra medium`) | [PR #17](https://github.com/sabrehagen/hong-kong-film-noir/pull/17) |
| **Qwen3-TTS Noir VO** | Dec 26 `19:18` | `—` | *(audio upgrade)* | — | — | — | Upgraded detective voiceover to `Qwen3-TTS-12Hz-1.7B` (`VoiceDesign` + `Base` speaker-locked clone) | [PR #18](https://github.com/sabrehagen/hong-kong-film-noir/pull/18) |
| **`Opus-R11` (5.3.1)** | Dec 26 `17:24–20:20` | `~185 min` | `--fast` **`528 s`** (`256 spp`) / `99.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | `8.10` / **`8.11`** (`+0.13`) / **`8.10`** (`+0.02`) | **`9.25`** (`+0.07`) | **Native Blender 5.3.1 (`83/83` clean):** `#408` nook (`i01` `8.50`), boot fix (`f0744`), Shot `03` `8.83`, `camera_shakify`, brake lamps + [`Opus-R12` Ecosystem Blueprint](reports/r12_ecosystem_blueprint.md) | [PR #19](https://github.com/sabrehagen/hong-kong-film-noir/pull/19) |
| **Cast A Noir VO** | Dec 26 `21:00` | `—` | *(audio lock)* | — | — | — | Locked Cast A (`Marlowe Smoky`) natural-paced Qwen3-TTS 1.7B voiceover & `14.40 s` door timeline | [PR #20](https://github.com/sabrehagen/hong-kong-film-noir/pull/20) |
| **`Opus-R12` (5.3.1)** | Dec 26 `22:01` → Dec 27 `09:16` | `30.2 min` *(single GPU 1)* | `--fast` **`1,809 s`** / `111.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.20`** / **`8.28`** / **`8.23`** (`+0.13`) | **`9.31`** (`+0.06`) | **94/94 checks & 12/12 photometric gates:** displaced 4K wet asphalt (`04: 8.11%`, `05: 8.77%`), Mantaflow steam + GN wheel spray (`mod_atmos` `74→14.7 MB`), MakeHuman jeans (`Crop #3 1.00`), `36` Hair Curves (`618k`), `GN_WetCaps` (`Crop #2 1.02`), `i02/i03` wired glass (`Crop #9 1.06`), Optics A/B | [PR #21](https://github.com/sabrehagen/hong-kong-film-noir/pull/21) |
| **`Opus-R13` (5.3.1)** | Dec 27 `09:16–14:51` | `47.9 min` *(single GPU 1)* | `--fast` **`2,876 s`** (`512/256 spp`) / `187.1 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.37`** / **`8.39`** / **`8.37`** (`+0.14`) | **`9.39`** (`+0.08`) | **95/95 checks & 18/18 photometric gates:** watertight broken-brick `HOME_spall` restored in Shot 06 (Apartment #408 Lookback) (`+0.74`, `100%` EXR coverage via `core/patches.py`), taxi drivers across all cabs, raised seated POV knees (`2.58%/2.62%`) + dark oxblood lacquer + CC0 Cleveland Museum scrolls + crocheted lace in i01 (Apartment #408 Living Room), Shot 02 (Pavement & Boots Look-Down) gutter glitter (`14→29`), i02 (Apartment #408 Kitchenette) door-glass glint (`69→121`), wavelet steam, cloth hoods, furnished `GOLDEN DRAGON` & far windows, `370/400` mats (`-20` via `sg_cards`) | [PR #22](https://github.com/sabrehagen/hong-kong-film-noir/pull/22) |
| **Evolution GIFs & Releases** | Dec 27 `21:18` | `—` | *(GIFs + 7 Releases)* | — | — | — | Added 5 locked-camera hill-climb evolution GIFs (`0.70 s` blink-comparator cadence, `1.4 s` / `2.8 s` bookends) at top of `README.md` ([`generate_progression_gif.py`](../scripts/generate_progression_gif.py)) and backfilled all 11 existing H.264 videos (`5` full 60 s films + `6` motion-QA clips) as GitHub Releases (`v0.1` → `v0.7`) | [PR #23](https://github.com/sabrehagen/hong-kong-film-noir/pull/23) |
| **`Opus-R14` (5.3.1)** | Dec 27 `14:51–22:37` | `52.7 min` *(GPU 0)* | `--fast` **`3,161 s`** *(prior dual-GPU `2,059 s`)* / `131.7 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.51`** / **`8.58`** / **`8.54`** (`+0.16`) | **`9.42`** (`+0.03`) | **99/99 checks & 22/22 photometric gates:** slim weathered green neon (gap `207→76/255`, Shot 03 `8.86/+0.35`), wet lettering + 3D drops/runs on signs/cabs/panes, rolled Dispersion/Anisotropic door glass (`i03` `8.56/+0.30`), `RasterizePoints` tyre mist (`mod_atmos` `14.7→4.38 MB`), `.tx` cache `13.9→9.8 GB`, wispy exhaust, lace clear of furniture, `llmctl` GPU reservation | [PR #25](https://github.com/sabrehagen/hong-kong-film-noir/pull/25) |
| **Docs & SVG Figures** | Dec 28 `12:17–16:47` | `—` | *(docs + SVGs)* | — | — | — | Rewrote `README.md` for readers, moved deep reference into `docs/{ARCHITECTURE,HISTORY,GALLERY}.md`, redrew figures as light/dark SVGs | [PR #26](https://github.com/sabrehagen/hong-kong-film-noir/pull/26)–[#29](https://github.com/sabrehagen/hong-kong-film-noir/pull/29) |
| **`Opus-R15` (WIP Swarm)** | Dec 28 `01:16` | *(WIP pass)* | `--fast` / `122.4 s` | **8-Judge + 8-Cross-Reviewer Swarm** | *(diagnostic pass)* | `97/99` *(2 fails)* | Rebuilt red taxi nose-to-tail in wet cherry lacquer, blazing square lamps, ruby tails, fixed floating brick tiles, restored `#408` ink-wash scrolls, gutter mirror ribbons, vinyl capes, struck gilt coin, hybrid `.tx` cache on every still; swarm cross-verified fixes for R16 | *(in PR #30)* |
| **`Opus-R16` (5.3.1)** | Dec 28 `16:44` | *(swarm + build)* | `--fast` / `123.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.85`** / **`8.82`** / **`8.83`** (`+0.30`) | **`9.49`** (`+0.07`) | **101/101 checks & 24/24 photometric gates (`porch_in 0.006` stop):** whole wheel arches (`0°` gap) & braking spray on red cabs, struck brass coin (`coin.otf`) & double-loop gourd, open gutter mirrors (`41.9%` connected, `3.51%` emerald), zero kerb holes, longer vinyl capes, connected lattice, blue-and-white porcelain, wider door wire, hybrid `.tx` cache on every still; Astra broke **`9.01`** visual (first `>9.00`) and Neon hit **`9.60`** tech (`PASS*`, pending `--gate` 1,800f motion proof) | [PR #30](https://github.com/sabrehagen/hong-kong-film-noir/pull/30) |
| **Scorecard & Portable Bootstrap** | Dec 28 `17:28–17:44` | `—` | *(tooling + docs)* | — | — | — | Added theme-aware `Opus-R16` scorecard graphic to `README.md` and fresh-clone SHA-256 asset bootstrap (`scripts/fetch_assets.py`) with repo-relative portable paths | [PR #31](https://github.com/sabrehagen/hong-kong-film-noir/pull/31)–[#32](https://github.com/sabrehagen/hong-kong-film-noir/pull/32) |
| **`Opus-R17` (5.3.1)** | Dec 28 `20:54–23:31` | *(hill-climb + 3-family A/B)* | `--fast` / `118.6 s` | **Top-Tier Blind + `visual-hill-climb` A/B** | **`8.96`** / **`8.91`** / **`8.94`** (`+0.11`) | **`9.55` PASS\*** (`+0.06`) | **102/102 checks & 24/24 gates (`672df29`), `25–4–1` (`85.0%`) blind order-swapped A/B win rate:** flush emerald `JENEY LOBSTER SEAFOOD` neon + 12-sided crimson strokes (`g/r 0.2999`), Shot 05 wet-road reflection basins (`f1150_hot` `70.6% / 7/24 → 36.9% / 16/24`), `4:4:4` JPEG + honest `0.12` acutance + `micro_texture_presharp` (`presharp_micro.json`), `.tx` `policy_digest()` provenance (`0` strays across `11` whole-read scans), edge door wear, curled paperback & tarnished brass; first calibrated panel tech mean `> 9.50` (`PASS*`, `--gate` 1,800f motion proof pending since R4) | [PR #33](https://github.com/sabrehagen/hong-kong-film-noir/pull/33) |
| **`Opus-R18` (5.3.1)** | Dec 29 `04:12–07:09` | `24m 43s` `--fast` + full-mesh XHigh eval | `--fast` **`24m 43s`** / `97.8 s` | **Top-Tier Blind + Full-Mesh XHigh Cross-Review & Meta-Audit** | **`9.03`** / **`8.95`** / **`9.00`** (`+0.06`) | **`9.47`** (`-0.08`) | **First round to reach `9.00` visual (`0` open confirmed P0s across all 10 shots), `23–7–0` (`76.7%`) blind A/B (`70.0%` strict), `102/102` checks & `24/24` gates (`769fccd` / `ee98ac6`):** Shot 06 spall P0 closed (`-1.67 → +0.29 EV`, `Crop #10 0.573 → 0.843`), passive `gold_leaf` + `115 W` `pawn_spot` + sign-top lamps + unified incandescent `neon_red` (`390/400` mats, owner-approved `[0.27, 0.36]` crimson gate, `0.3105`), unified `chop()` tarmac ribbons (`Shot 05 dEV -0.81 → -0.27`), `768 spp` indoors + `brass_bright` hardware + `1.15 mm` door wire (`i02` median `66` vs Gold `67`), overlapped CPU metering (`0s` overhead), 12-worker build pool + 24-slice audit sweep | [PR #34](https://github.com/sabrehagen/hong-kong-film-noir/pull/34) |
| **`Opus-R19` (5.3.1)** | Dec 29 `07:36–12:06` | `~4.5 h` static `#408` rebuild + effort-matched XHigh eval | `--fast` / `135.3 s` (`8.17 s` assemble) | **Effort-Matched 3-Family XHigh + Blind A/B + 5-Way Cross-Review** | **`9.07`** / **`8.99`** / **`9.04`** (`+0.04`) | **`9.57` PASS\*** (`+0.10`) | **Static `#408` Milestone (`0 HALL_*`, `3/3 PASS` Lock #8), `9.57` Tech PASS\*, Unanimous `0/0/0` P0s, `22–7–1` (`75.0%`) blind A/B (`75.0%` strict), `99/99` checks & `24/24` pinned gates (`2be896b`):** eliminated ALL 4 flown set-piece rigs (`HALL_partition`, `HALL_street_neon`, `HALL_porch_*`/`HALL_steps_right`/`HALL_crates`, `HALL_guardrail`), deleted `render/bounce.py` + 4 flown-set audits; permanent single-door `#408` with real Hong Kong street refracting through frosted wired door glass (`visible_transmission=False` on alley lamps, `0` dispersion, `0` proxy lorry, `0 / 758,160` shut-door light-leak rays); `380/400` mats (`-10`, 6 proxy mats deleted), `62` lights; hardened overlapped CPU metering (`exposure_metered_on = CPU`, 1s abort watch, `shoot.py` in `manifest.metering()`, trap cleanup); strict VHC mean `8.28` (`+0.60`); `--gate` 1,800f motion proof still pending since R4 | [PR #35](https://github.com/sabrehagen/hong-kong-film-noir/pull/35) |

### `Opus-R19` (`2be896b`, Blender 5.3.1) — Static `#408` Architecture (`0 HALL_*`), Axis B `9.57` PASS\*, Effort-Matched 3-Family XHigh & Unanimous `0` P0s

`Opus-R19` retires every flown doorway/hallway set-piece swap in the project, rebuilding `#408` as one physically consistent permanent single-door apartment corridor and facade (codified as **User Lock #8**, `static_408_architecture`), lifting **Axis B Technical back over the `9.50` bar to a new all-time panel high (`9.57`)** and advancing **Combined Photographic Visual to `9.04`** under an **effort-matched 3-family XHigh judge panel** (all three labs at `xhigh`, `0 errors, 0 warnings`, `8/8` locks respected):

- **Effort-Matched 3-Family XHigh Scores (`R18 → R19`):**
  - **Judge #1 (`GPT-6.3-Astra XHigh`):** Visual **`9.19`** (`9.191`, `+0.04` vs R18 `9.152`; Ext `9.21`, Int `9.17`) · Technical **`9.47`** (`+0.03`) · Strict VHC `8.15` · `0 P0 / 9 P1` · Static `#408`: **PASS**
  - **Judge #2 (`Claude Opus 5.6 XHigh`):** Visual **`8.75`** (`+0.02` vs R18 `8.73`; Ext `8.81`, Int `8.67`) · Technical **`9.46`** (`+0.06`) · Strict VHC `8.21` · `0 P0 / 16 P1` · Static `#408`: **PASS**
  - **Judge #3 (`Gemini Neon XHigh`):** Visual **`9.17`** (`+0.06` vs R18 `9.11`; Ext `9.18`, Int `9.15`) · Technical **`9.78`** (`+0.20`, `PASS*`) · Strict VHC `8.49` · `0 P0 / 14 P1` · Static `#408`: **PASS**
  - **3-Family Panel Mean:** Visual **`9.04`** (`+0.04` vs R18 `9.00`; Exterior **`9.07`**, Interior **`8.99`**) · Technical **`9.57`** (`+0.10` vs R18 `9.47` — **clears `≥ 9.50`**, with the mandatory release caveat that the 1,800-frame `--gate` motion proof remains pending since `R4`) · Strict `visual-hill-climb` Mean **`8.28`** (`+0.60` vs R18 `7.69`) · **Unanimous `0` P0s across all 3 labs (`0/0/0`)** · **3/3 Unanimous PASS on Static `#408` under Lock #8**.
- **Per-Shot 3-Judge Means (all 10 shots — 8 shots improved vs R18, 6 shots `≥ 9.00`, 4 shots `≥ 9.10`):** Shot 03 `9.18` (`+0.09`) · Shot 01 `9.13` (`+0.04`) · i02 `9.12` (`+0.11`) · Shot 05 `9.10` (`+0.06`) · Shot 04 `9.01` (`-0.01`) · Shot 02 `9.00` (`+0.02`) · Shot 06 `8.99` (`+0.03`) · i01 `8.97` (`+0.03`) · i04 `8.96` (`-0.04`) · i03 `8.93` (`+0.07`).
- **Strictly Blind Order-Swapped A/B (`R19` vs `R18`, uniform `mtime`, all 3 labs at XHigh, 30 votes):** **`22–7–1` (`75.0%` win rate)** — `Astra XHigh 9–1–0 (90%)`, `Opus XHigh 7–2–1 (75%)`, `Neon XHigh 6–4–0 (60%)`; strictly blind `Astra + Neon` subtotal (20 votes): **`15–5–0` (`75.0%`)**. R19 won **8 of 10 shots** (`shot01`, `shot05`, `i01`, `i02` `3–0` sweeps; `i03` `2–0–1`; `shot02`, `shot03`, `i04` `2–1`).
- **Core Architectural Milestone — Static `#408` (`0 HALL_*`) & Real-Street Glass Refraction:**
  - Eliminated ALL 4 flown set-piece rigs (`HALL_partition`, `HALL_street_neon`, `HALL_porch_*`/`HALL_steps_right`/`HALL_crates`, `HALL_guardrail`) and deleted `opus_build/render/bounce.py` plus 4 flown-set audit checks, adding an explicit `0 HALL_*` static-architecture check (`99/99` checks PASS, `24/24` photometric gates pinned by name).
  - Rebuilt `#408` as one permanent solid single-door apartment corridor and facade (`0 / 758,160` shut-door light-leak rays), with the real Hong Kong street refracting directly through frosted pebbled wired door glass (`o.visible_transmission = False` on helper alley lamps, zero dispersion, zero proxy lorry; `door glass 99/69/29.44/88`, `hall glass 104/57/17.34`, driving `i02` `+0.11` to `9.12` with `0 P0 / 0 P1` across Astra & Neon).
  - Reclaimed 10 material slots (`380 / 400` in-scene materials, 6 proxy mats deleted) and trimmed lights `66 → 62`; verified `SIGN_SEAFOOD` `533/533` face & `75/75` English rays clear across all 4 frames (`f470/f540/f906/f1060`), `road 540 = 16.55`, `hero sign crimson g/r = 0.3093` (`35,785` px), and `0` pokes/hits/voids.
  - Hardened overlapped CPU metering (`exposure_metered_on = CPU` stamped in `post/exposure.json` & `metrics.json`, 1s early-abort polling in `final.sh`, `render/shoot.py` hashed into `manifest.metering()`, and temp-file `EXIT` trap cleanup in `render/meter.sh`).
- **Phase 2 Adversarial Cross-Review & `Opus-R20` Top Wins:** Five cross-family XHigh reviews (`Astra→Opus`, `Neon→Opus`, `Opus→Astra`, `Neon→Astra`, `Opus→Neon`) audited all 64 P1s and converged on the highest-leverage `R20` targets:
  - Fix `HOME_gooseneck` opaque bulb self-shadowing, remove `shot06`'s duplicate `408` plaque & over-bright hallway wall panel, and fix `DOOR_main.visible_shadow=True` + `caustics_refractive=False` causing `i04`'s open-leaf shadow pocket.
  - Lift `shot02`'s lower trouser `twill` via its `hgt` mask, restore `i03`'s `frame_green` bevel moulding contrast and frosted-glass transmission body, smooth `shot05`/`shot06` `ROAD_water` confetti & unify the `paver` kerb-strip wet sheen, and re-aim `shot03`'s `facade_far` upward with fuller sky rain density.
  - Execute the full **1,800-frame `--gate` motion proof** (last run at `R4`) to retire the sole remaining Axis B release blocker.

### `Opus-R18` (`769fccd` / `ee98ac6`, Blender 5.3.1) — First `9.00` Milestone, `0` Open P0s & Full-Mesh XHigh Evaluation

`Opus-R18` is the first round on the calibrated top-tier scale to hit **`9.00` Combined Photographic Visual**, closing every confirmed P0 across all 10 shots (`0` open confirmed P0s) and expanding the `visual-hill-climb` harness into a **full-mesh XHigh adversarial cross-review** plus a **Stage B meta-audit** of `GPT-6.3-Astra XHigh`'s cross-review (`88%–94%` upheld: `29/33` by Opus XHigh, `31/33` by Neon XHigh, `0` unsafe fixes):

- **Calibrated 3-Family Scores (`R17 → R18`):**
  - **Judge #1 (`GPT-6.3-Astra high`):** Visual **`9.152`** (`+0.049` vs R17 `9.103`) · Technical **`9.44`** (`-0.05` vs R17 `9.49`)
  - **Judge #2 (`Claude Opus 5.6 XHigh`):** Visual **`8.73`** (`+0.05` vs R17 `8.68`) · Technical **`9.40`** (`-0.04` vs R17 `9.44`)
  - **Judge #3 (`Gemini Neon XHigh`):** Visual **`9.11`** (`+0.07` vs R17 `9.04`) · Technical **`9.58`** (`-0.14` vs R17 `9.72`, `PASS*`)
  - **3-Family Panel Mean:** Visual **`9.00`** (`+0.06` vs R17 `8.94`; Exterior **`9.03`**, Interior **`8.95`**; XHigh-only mean `8.92`) · Technical **`9.47`** (`-0.08` vs R17 `9.55` due to pre-PR uncommitted `build.py`/`audit.py` perf diffs now aligned in `ee98ac6`, plus `--gate` 1,800-frame motion proof still pending since R4).
- **Per-Shot 3-Judge Means (all 10 shots — 6 shots `≥ 9.00`):** Shot 01 `9.09` (`+0.04`) · Shot 03 `9.09` (`+0.08`) · Shot 05 `9.04` (`-0.01`) · Shot 04 `9.02` (`+0.11`) · i02 `9.01` (`+0.07`) · i04 `9.00` (`+0.05`) · Shot 02 `8.98` (`+0.01`) · Shot 06 `8.96` (`+0.19`) · i01 `8.94` (`+0.01`) · i03 `8.86` (`+0.02`).
- **Blind Order-Swapped A/B (`R18` vs `R17`, 30 votes):** **`23–7–0` (`76.7%` win rate)** (`Astra 7–3`, `Opus 9–1*`, `Neon 7–3`; strictly blind `Astra+Neon` subset: **`14–6–0` / `70.0%`**; 8/10 shots won by R18 with five `3–0` sweeps: `shot01`, `shot04`, `shot05`, `i02`, `i04`).
- **Adversarial Cross-Review Milestone (`0` Open Confirmed P0s):**
  - `Shot 06` broken-brick spall P0 decisively closed (`-1.67 → +0.29 EV`, `Crop #10 micro 0.573 → 0.843`, `presharp 0.784`).
  - `shot03:pawn_coin_gourd` unanimously downgraded **4-for-4** in full-mesh XHigh cross-review as a Gold atlas-framing artifact rather than a confirmed P0 defect.
  - Stage B meta-audit of `GPT-6.3-Astra XHigh`'s cross-review upheld **`88%–94%`** of its verdicts with **`0` unsafe fixes** proposed.
- **Headline Visual & Pipeline Upgrades:**
  - **Shot 06 Spall & Steps:** `6 mm` raked mortar relief + focused `facade_near` closed the spall P0 (`-1.67 → +0.29 EV`) while feathered wet steps reached `-0.01 EV` with `0` water cutouts.
  - **Shot 03 Passive Coin, Sign Lamps & Incandescent Crimson:** Replaced self-emissive `gold_leaf` with passive gilt + `115 W` `pawn_spot`, added sign-top fluorescent tubes (`LAMP_bank_v`, `LAMP_mingwah_l`), and unified `neon_red` incandescent core (`-1` material slot reclaimed → `390/400`; owner-approved crimson g/r gate `[0.27, 0.36]`, measured `0.3105`).
  - **Shot 05 & Street Corridor:** Unified `chop()` wet-tarmac ribbons (`f1150_hot 15/24`, road `dEV -0.81 → -0.27`), 180° front-facing egg-waffle racks, brighter eave bulbs, lit dispensary shelves in Shot 01/04, lower-door taxi road grime, and `HERO` wet translucent rain capes.
  - **Apartment `#408` (`768 spp` Indoors):** Upgraded interior sampling to `768 spp` (`256 spp` exteriors), satin `brass_bright` door hardware, `1.15 mm` door wire (`i02` door glass median `66` vs Gold `67`; `i03` `hall glass fine 14.9`), translucent silk lamp glow on palm, and clean wet threshold in `i04`.
  - **Pipeline Performance (`24m 43s` `--fast`):** Overlapped CPU metering in `final.sh` (`0s` wall-time overhead, `2813950`), `BUILD_WORKERS=12` (`-t 16`) build pool, `AUDIT_WORKERS=24` (`-t 4`) 24-slice collision sweep (`118.6 s → 97.8 s`), and precomputed relief rays before render handshake (`ee98ac6`).
- **Next Round (`Opus-R19`) Plan — Static `#408` Architecture:** Replace `#408`'s flown doorway/hallway set-piece swaps (`HALL_partition`, `HALL_porch_*`, `HALL_steps_right`, `268` hidden moves) with a single physically static `#408` architectural shell — eliminating the tight `partition_up` (`0.1073` vs `0.12` stop) bounce headroom bottleneck, hardening overlapped CPU metering provenance (`device` stamp + `shoot.py` in `manifest.metering()` + early-fail check), refining shared wet footway/step reflections (`shot05`/`shot06`/`i04`) and symmetric `i02`/`i03` door wire depths, and executing a fresh `--gate` 1,800-frame motion proof.

### `Opus-R17` (`672df29`, Blender 5.3.1) — Calibrated 3-Family & Blind A/B Summary

`Opus-R17` introduced the `visual-hill-climb` evaluation loop (`fidelity/locks.{md,json}`, 10-shot Region Atlas `fidelity/pairs.json`, `fidelity/ledger.jsonl`), pairing our calibrated 3-family top-tier panel with order-swapped blind A/B voting (30 votes across all 10 shots) and adversarial cross-review:

- **Calibrated 3-Family Scores (`R16 → R17`):**
  - **Judge #1 (`GPT-6.3-Astra high`):** Visual **`9.10`** (`9.103`, `+0.09` vs R16 `9.01`) · Technical **`9.49`** (`0.00` vs R16 `9.49`)
  - **Judge #2 (`Claude Opus 5.6 xhigh`):** Visual **`8.68`** (`8.678`, `+0.09` vs R16 `8.59`) · Technical **`9.44`** (`+0.06` vs R16 `9.38`)
  - **Judge #3 (`Gemini Neon XHigh`):** Visual **`9.04`** (`+0.14` vs R16 `8.90`) · Technical **`9.72`** (`+0.12` vs R16 `9.60`, `PASS*`)
  - **3-Family Panel Mean:** Visual **`8.94`** (`+0.11` vs R16 `8.83`; Exterior `8.96`, Interior `8.91`) · Technical **`9.55`** (`+0.06` vs R16 `9.49`, first calibrated panel mean `> 9.50`; `--gate` 1,800-frame motion proof still pending since R4).
- **Per-Shot 3-Judge Means (all 10 shots):** Shot 01 `9.05` (`+0.13`) · Shot 05 `9.05` (`+0.22`) · Shot 03 `9.01` (`+0.02`) · Shot 02 `8.97` (`+0.06`) · i04 `8.95` (`+0.10`) · i02 `8.94` (`+0.02`) · i01 `8.93` (`+0.17`) · Shot 04 `8.91` (`+0.15`) · i03 `8.84` (`+0.12`) · Shot 06 `8.77` (`+0.11`).
- **Blind Order-Swapped A/B (`R17` vs `R16`, 30 votes):** **`25–4–1` (`85.0%` win rate for R17)** with `0` undeclared blast tiles and 2 confirmed open P0 regressions tracked for R18 (`gold_leaf` self-emission overshoot in Shot 03; lower-wall & rail-side lighting balance in Shot 06).
- **Headline Engineering & Visual Wins:**
  - **Shot 05 Wet-Road Basins:** Multi-basin carriageway height sculpting & east-lane facet tuning dropped `f1150_hot` clustering from `70.6% / 7/24` to **`36.9% / 16/24`** (matching Gold's `16/24` lit cells), lifting Shot 05 by `+0.22` to `9.05`.
  - **Flush Emerald `JENEY LOBSTER SEAFOOD` & 12-Sided Neon:** Owner-approved flush backlit emerald subtitle under wet enamel and physical 3D `RAIN_SEAFOOD` beads/runs, 12-sided crimson tube geometry (`g/r 0.2999`), and `4:4:4` chroma-full JPEGs eliminating subsampled thin-stroke fringe.
  - **Honest Texture & `.tx` Provenance (`102/102` checks, `24/24` gates):** Lowered post-grade acutance to an honest `0.12` and added `presharp_micro.json` (`micro_texture_presharp` + `drawn_by_grade`) so unsharpened render micro-texture is audited alongside finished stills; bound `texcache.policy_digest()` into EXR `frame_key()`, `manifest.metering()`, and `bounce.proof_key()`, with Check #102 guaranteeing `0` stray `.tx` copies for the `11` whole-read displacement/detail scans (`3,438` objects, `391` materials, `sweep_s 118.6 s`, `porch_in 0.0062` stop, `partition_up 0.1015` stop).
  - **Interior, Crowd & Vehicle Polish:** Edge-focused `#408` door wear, curled coffee-table paperback & warmer interior balance (`i01` `+0.17`, `i03` `+0.12`), tarnished brass hardware, smooth `KF 3627` pull-away (`0.55 m/s` spray threshold), layered steam/rain, and glistening tilted Shot 06 mosaic tiles + spall plinth.

> **Where time goes in a modern `--fast` round (`~135–160 min`):** GPU rendering is *not* the bottleneck! `final.sh --fast` takes just **4–7 min (~4%)** on dual RTX 4090s; ~63% is `Claude Opus 5.6 (xhigh)` deep reasoning & 20-file edits, ~20% is internal WIP test/audit reruns, and ~13% (`~18–24 min`) is the parallel 3-family top-tier blind judge panel (governed by `Gemini Neon XHigh`).

---

## Video releases

[The production archive](https://jacksondelahunt.com/hong-kong-film-noir/) uses the [v0.12 media snapshot](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.12-production-archive). It contains ten generated references, 198 comparison frames across R0–R20, production studies, 83 recordings and nine motion proofs. The R20 images in this edition come from the 480p proof at `056b98e`.

Full 60-second H.264 renders and motion-QA clips are available in [GitHub Releases](https://github.com/sabrehagen/hong-kong-film-noir/releases):

| Release Tag | Stage / Milestone | Format & Duration | Included H.264 Assets |
| :--- | :--- | :---: | :--- |
| [`v0.7-opus-r10-walk-preview`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.7-opus-r10-walk-preview) | **Opus-R10** Pedestrian Gait Check (PR #13–#14) | `480p30` · `6.0 s` | `opus-r10-pedestrian-walk-6s-480p-h264.mp4` (`6.9 MB`) |
| [`v0.6-opus-r4-motion-gate`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.6-opus-r4-motion-gate) | **Opus-R4** Full 1,800f `--gate` Motion Proof (PR #7) | `360p/480p` · `60.0 s` | `opus-r4-full-film-60s-360p-h264.mp4` (`30 MB`) + doorway & look-down clips |
| [`v0.5-opus-r3-interior-motion`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.5-opus-r3-interior-motion) | **Opus-R3** Interior & Boot-Lock Motion QA (PR #6) | `480p30` · `5–8 s` | `opus-r3-doorway-motion-480p-h264.mp4`, `opus-r3-lookdown-motion-480p-h264.mp4` |
| [`v0.4-opus-r2-benchmark`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.4-opus-r2-benchmark) | **Opus-R2** Doorway & Clean-Sheet Benchmark (PR #5) | `480p` & `1080p` · `60.0 s` | `opus-r2-doorway-motion-480p-h264.mp4` + `astra-clean-sheet-benchmark-60s-1080p-h264.mp4` (`94 MB`) |
| [`v0.3-opus-r0-clean-sheet`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.3-opus-r0-clean-sheet) | **Opus-R0** Clean-Sheet Baseline (PR #3) | `1080p30` + AAC · `60.0 s` | `opus-r0-clean-sheet-60s-1080p-h264.mp4` (`646 MB`) |
| [`v0.2-neon-v2-r12`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.2-neon-v2-r12) | **Neon Track v2-R12** Final Baseline (PR #2) | `1080p30` + AAC · `60.0 s` | `neon-v2-r12-60s-1080p-h264.mp4` (`394 MB`) |
| [`v0.1-initial-neon-pov`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.1-initial-neon-pov) | **Initial Neon POV** Adaptation (PR #1) | `1080p30` + AAC · `60.0 s` | `initial-neon-pov-60s-1080p-h264.mp4` (`250 MB`) |

---

## Ongoing Pull Request Workflow (`Opus-R20+`)

Every future hill-climbing round (`Opus-R20`, `Opus-R21`, ...) follows a standardized, auditable PR workflow using [`scripts/create_round_pr.sh`](../scripts/create_round_pr.sh):

```bash
# Example: archive, open, and auto-merge Opus-R20 once its 3 XHigh blind judges finish
./scripts/create_round_pr.sh \
  --round opus-r20 \
  --title "Stage 30: Opus-R20 on Blender 5.3.1 — ..." \
  --body-file docs/prs/pr_36_opus_r20.md \
  --auto-merge
```

This keeps every round's code snapshot, timestamps, round duration, calibrated 3-judge scorecard, recommendations, and screenshots permanently tracked as a clean GitHub Pull Request artifact.
