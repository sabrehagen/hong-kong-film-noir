## Summary

**Opus-R22 improved all ten shots.** The panel gave it **9.16 for Visual** (+0.06), a new high, and **9.66 for Technical** (+0.07, PASS). For the first time, all three judges scored Technical at or above 9.50. In the blind comparison with R21, R22 won 29 votes, tied none and lost one.

The biggest change is in apartment 408. The smaller armchair now leaves a gap beside the coffee table, and the living room gained 0.17 to reach 9.17. The view up at the neon canopy scored highest at 9.31. Look down at the boots and the next problem is easy to see. The filmmaker and all three judges thought the new canvas trousers looked more like fleece.

**Release status remains HOLD.** Visual is below 9.50. The owner chose `--fast` for this round, so the review covers stills. The full 1,800-frame motion proof stays with R20.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/diagrams/scorecard_r22-dark.png">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/diagrams/scorecard_r22-light.png" alt="Opus-R22 calibrated 3-family XHigh judge scorecard: 9.16 visual (+0.06), 9.66 technical (+0.07, PASS), 29-0-1 blind A/B, 102/102 audit checks, 8/8 executable owner locks, R8 to R22 trajectory and per-shot breakdown" width="840">
</picture>

The sealed render used commit `1bca7ce` and Blender `5.3.1 6dba84d904e6`. It passed **102/102 audit checks**, **24/24 photometric gates** and **8/8 executable owner locks** out of ten locks in total. No judge reported a P0. Two separate image comparisons flagged changes that still need review.

## §5.1 R21 → R22 Run Timing & Wall-Clock ROI

With cold caches, R22 finished 21 seconds ahead of R21. The final run with a warm cache beat cold R21 by **59 seconds**, even with **58 seconds** of new owner-lock checks. It returned the GPUs to local models about **162 seconds sooner**.

All three runs had the same two RTX 4090s to themselves. Times below show when a stage finished, measured from the start of the run, unless marked as a duration.

| Stage | R21 cold `--fast` | R22 cold `--fast` | R22 final, warm cache (`1bca7ce`) | Warm R22 vs R21 |
| :--- | ---: | ---: | ---: | ---: |
| **Total wall clock** | **`1,192 s`** (`19m 52s`) | **`1,171 s`** (`19m 31s`) | **`1,133 s`** (`18m 53s`) | **`−59 s`** |
| **GPU lease held** (duration) | `~868 s` (`14m 28s`) | `718 s` (`11m 58s`) | **`706 s`** (`11m 46s`) | **`−162 s`** (`−18.7%`) |
| Artwork | `101 s` | `49 s` | `49 s` | `2.1×` faster |
| Simulations | — | — | `83 s` (`0` solves) | — |
| Libraries built | — | — | `209 s` | — |
| Master assembled | `5.80 s` (duration) | — | `218 s` (`6.17 s` duration) | `+0.37 s` |
| Texture cache (`259` pictures, `2.86 GB`) | — | — | `246 s` (`1` converted) | — |
| Relief probe, ten hero frames (duration) | `140.3 s` | `11.1 s` | — | `12.6×` faster |
| Ten stills + sign rear | — | — | `952 s` | — |
| Overlapped CPU metering / grade / pre-sharpen | — | — | `953 s` / `958 s` / `966 s` | — |
| Optics A/B (duration) | on the GPUs | `96 s`, CPU only | `95 s`, CPU only | `0` GPU handles |
| Audit finished | `1,192 s` | `1,117 s` | `1,074 s` | `−118 s` |
| 1,800-frame collision sweep (duration) | `121.6 s` | `115.6 s` | `92.3 s` | `−29.3 s` |
| Executable owner locks (duration) | did not exist | `54 s` | `58 s` | new work |

| Sound and delivery | Result |
| :--- | :--- |
| Mix with `--timeline` (ElevenLabs `"Stern 2"`) | `16.72 s` |
| Mix without it, built-in 70-footfall plan | `14.59 s`, **`BIT_IDENTICAL`** (`SHA-256 985d9808df2e3f22cadcaa6f0548e9b2f71956ebffa372fcfaebb49f91c90491`) |
| Content and loudness | `70` footfalls, `4` pass-bys, `−16.0 LUFS`, `LRA 8.0 LU`, `−1.6 dBTP` |
| `checks/delivery.py --self-test` | **`28/28` PASS** in `42.25 s`. `52/52` synthetic 50/100/400 ms dropouts found, `0` false positives |

**Why this was a `--fast` run.** The owner uses ten native 1080p stills to keep iteration rounds short. Under `AGENTS.md`, the full 1,800-frame `--gate` run is reserved for final release-candidate verification once both panel means reach 9.50, or for an explicit owner request. Neither applied here. Visual was 9.16 and the last full proof was R20 (`056b98e`). Skipping the proof this round does not trigger one next round.

## §5.2 R21 → R22 Effort-Matched XHigh Judges & Order-Swapped Blind A/B

| Judge (all at XHigh in R22) | Exterior (6) | Interior `#408` (4) | **Combined Visual** | **Axis B Technical** | Strict VHC v2.0 · findings |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **#1 `GPT-6.3-Astra`** | `9.355` (`+0.060`) | `9.305` (`+0.073`) | `9.270 →` **`9.335`** (`+0.065`) | `9.46 →` **`9.55`** (`+0.09`, PASS) | `8.62` · `0 P0 / 6 P1 / 13 P2` |
| **#2 `Claude Opus 5.6`** | `8.892` (`+0.025`) | `8.745` (`+0.078`) | `8.787 →` **`8.833`** (`+0.046`) | `9.47 →` **`9.52`** (`+0.05`, PASS) | `8.68` · `0 P0 / 10 P1 / 22 P2` |
| **#3 `Gemini Neon`** | `9.342` (`+0.042`) | `9.300` (`+0.137`) | `9.245 →` **`9.325`** (`+0.080`) | `9.83 →` **`9.90`** (`+0.07`, PASS) | `9.22` · `0 P0 / 5 P1 / 25 P2` |
| **3-family mean** | **`9.20`** (`+0.04`) | **`9.12`** (`+0.10`) | `9.10 →` **`9.16`** (`+0.06`) | `9.59 →` **`9.66`** (`+0.07`, PASS) | `8.84` · `0/0/0` P0 |

Opus reported 22 P2 findings on individual shots and two more about the set as a whole. The table counts the 22 shot-level findings.

### Scores by shot

The R21 and R22 columns show the panel means. The final column counts wins, ties and losses for R22.

| Shot | Astra | Opus | Neon | R21 | **R22** | Δ | Blind A/B (W–T–L) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Shot 03 · Overhead Neon Canopy | `9.42` | `9.01` | **`9.50`** | `9.26` | **`9.31`** | `+0.05` | `3–0–0` |
| Shot 01 · Doorway Reveal | `9.38` | `9.03` | `9.35` | `9.19` | **`9.25`** | `+0.06` | `3–0–0` |
| Shot 05 · Street Corridor & Hawker Stalls | `9.41` | `8.88` | `9.40` | `9.20` | **`9.23`** | `+0.03` | `2–0–1` |
| Shot 04 · Street Panorama | `9.39` | `8.87` | `9.40` | `9.15` | **`9.22`** | `+0.07` | `3–0–0` |
| i01 · Apartment #408 Living Room | `9.34` | `8.81` | `9.35` | `9.00` | **`9.17`** | **`+0.17`** | `3–0–0` (all decisive) |
| i02 · Apartment #408 Kitchenette | `9.28` | `8.79` | `9.35` | `9.09` | **`9.14`** | `+0.05` | `3–0–0` |
| Shot 02 · Pavement & Boots Look-Down | `9.28` | `8.82` | `9.25` | `9.10` | **`9.12`** | `+0.02` | `3–0–0` |
| i04 · Apartment #408 Doorway Threshold | `9.33` | `8.73` | `9.30` | `9.01` | **`9.12`** | `+0.11` | `3–0–0` |
| Shot 06 · Apartment #408 Lookback | `9.25` | `8.74` | `9.15` | `9.03` | **`9.05`** | `+0.02` | `3–0–0` |
| i03 · Apartment #408 Hallway | `9.27` | `8.65` | `9.20` | `8.99` | **`9.04`** | `+0.05` | `3–0–0` |

### What the judges preferred

R22 won all three votes on nine shots. The exception was the street corridor, where Neon slightly preferred R21. Opus saw the versions in reverse order and preferred R22 on all ten shots.

| Blind A/B, 30 votes (win–tie–loss for R22) | Overall | Reference agreement | Physical plausibility |
| :--- | :---: | :---: | :---: |
| **All three families** | **`29–0–1` (`96.7%`)** | `28–2–0` | `28–1–1` |
| Astra (pack 1) | `10–0–0` | | |
| Opus (pack 2, order inverted) | `10–0–0` | | |
| Neon (pack 1) | `9–0–1` (only Shot 05, slight) | | |
| Astra + Neon only, no repository context | `19–0–1` (`95.0%`) | | |

### Cross-reviews and limits of the comparison

All **6/6 XHigh cross-reviews** passed validation with zero errors or warnings. Both other families reviewed each of the 83 findings. Of **166 verdicts**, 67 confirmed the finding, 87 modified it, 9 called for a test and 3 rejected it. Reviewers also spotted **25 omissions** on their first independent look and added them to the R23 list.

- **Astra changed settings.** It scored R21 at `high` and R22 at `XHigh`. The blind comparison gives a better measure of improvement than its score change alone.
- **Opus disclosed Git context in the A/B test.** The Claude Code harness showed the voter recent commit subjects. Opus also voted 4–0 for R22 on the four shots those subjects never mentioned. Astra and Neon had no repository context and voted **19–0–1 (95.0%)** together.
- **Opus saw older scores in Stage 2.** While looking up timing records, the judge printed panel scores through R21 before setting its own calibrated scores. It saw no other judge’s R22 results.
- **The strict rubric changed.** VHC v2.0 starts a new series. R21’s strict mean of 8.07 belongs to the previous version.
- **The blast-radius plan covered every shot.** It declared global changes to all ten, so the check could only report zero undeclared tiles. A separate check confirmed that locked Crop #8 held, with a maximum ΔE00 of 0.398 against its pin.
- **Both image comparisons returned FAIL.** `compare_local` flagged the Shot 03 sign board. The filmmaker asked for a darker board, which took it further from the Gold reference. `compare_rounds` flagged that board, the Shot 01 sign, the Shot 02 trousers and boots, and the sign through the door in i04. No waiver has been recorded.

## Visual Inspection Gallery

### Exterior & Interior Contact Sheets

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/contact_sheet.jpg" alt="Opus-R22 exterior contact sheet, six hero shots" width="840"><br>
  <em>The six exteriors averaged 9.20 (+0.04), a new high.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/interior_contact_sheet.jpg" alt="Opus-R22 apartment 408 interior contact sheet, four hero shots" width="840"><br>
  <em>The four views inside apartment 408 averaged 9.12 (+0.10), also a new high. Crop #8 stayed locked.</em>
</p>

### Hero Sign `海鮮酒家 / JENEY LOBSTER SEAFOOD` · Front Views & Rear Opacity Proof (Lock #1)

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/f0906_dev.jpg" alt="Shot 03 front view of the seafood sign" width="415">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/f0540_dev.jpg" alt="Shot 01 front view of the seafood sign from the doorway" width="415"><br>
  <em>Shot 03 (9.31) is on the left and Shot 01 (9.25) on the right. The green-to-red ratio in the crimson neon was 0.322. All 533/533 face rays and 75/75 English lettering rays were clear.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/proof_seafood_rear.jpg" alt="Rear of the seafood sign, opaque corroded steel" width="600"><br>
  <em>The corroded steel casing is opaque, with zero rear emitters. The gap between the English lettering and the tube measures 141.8 mm.</em>
</p>

### Owner-Note Spotlights (Gold · R21 · R22)

Read each comparison from left to right, starting with the Gold reference, then R21 and finally R22. Every R22 pixel comes from the sealed `1bca7ce` stills.

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_taxi_front.jpg" alt="Taxi front end: Gold, R21, R22" width="840"><br>
  <em>Compare the Crown Comfort’s bonnet lip, grille header and foot bar, fender mirrors and FOR HIRE card.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_i01_armchair.jpg" alt="Living room armchair and wallpaper: Gold, R21, R22" width="840"><br>
  <em>The smaller armchair clears the table. Look for the corduroy pillow and the wallpaper repeat. The damask is still brighter than Gold.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_shot02_boots.jpg" alt="Trail boots and canvas trousers: Gold, R21, R22" width="840"><br>
  <em>The trail boots sit further apart and turn outwards. The canvas still looks too soft. It comes first in R23.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_shot03_neon.jpg" alt="Neon channel letters on the dark board: Gold, R21, R22" width="840"><br>
  <em>The raised channel letters cast separate shadows. Rain catches the light against the dark oxblood board.</em>
</p>

### 1:1 Surface Crops & Optics A/B

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/surface_crops_1to1.jpg" alt="Twelve 1:1 surface crops, Gold against R22" width="840"><br>
  <em>All 12 benchmark surfaces at native scale, with Gold beside R22.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/ab_optics_glare_grain.jpg" alt="Optics A/B of halation and film grain" width="840"><br>
  <em>The CPU-only optics A/B preserves the approved thinner OIIO halation and grain that leaves detail sharp (Lock #6).</em>
</p>

## What Changed

### Four visual changes requested by the filmmaker

1. **Crown Comfort taxi.** The raised twin ridges on the bonnet end in a lip that projects over the chrome grille header. A lower bar finishes the grille. The tapered fender mirrors sit on rubber boots clear of the bonnet seam. The beltline now sits flush at both pillars, the boot lid curves outwards and the `FOR HIRE / 空車` card fits within its frame.
2. **Living room (i01).** The compact 1960s bentwood armchair clears the coffee table. It has a deep cushion with piping, golden damask and a centred corduroy pillow shaped by cloth simulation. The plum boughs repeat in a half-drop pattern on the wallpaper. The scroll sits higher and the blinds are darker.
3. **Pavement and boots (Shot 02).** The larger trail boots have toe guards and lace stays. The feet sit further apart and turn outwards, with `0.000 mm` of boot slide. The trousers are solid matte charcoal canvas, though the folds still look soft.
4. **Neon canopy (Shot 03).** Shielded red channels stand away from the wet oxblood board. Their shadows now fall clear of the letters, with beads and streaks of rain crossing the dark areas.

The filmmaker approved the hawker stall steam as part of the atmosphere. Lock #10 preserves it.

### Build and verification changes

- **Wave 0 (`2454f12`).** `checks/lock_verify.py` checks owner locks 1–8 against `fidelity/lock_pins.json` and fails closed. `checks/compare_local.py` tests changes against a plan written before rendering. The simulation inputs are pinned.
- **Wave 1 (`15d15ec`).** `core/pass_schema.py` wrote the frame-key hash into every EXR part (11 keyed, 0 missing). The relief probe ran 12.6× faster and `core/art.py` ran 7.4× faster. The optics comparison moved to the CPU. Textures are stored by content hash and `vram.sh` renews the GPU lease automatically.
- **Wave 2 (`bfae4ad`) and final refinements (`81c27eb`).** New checks cover steering, splashes and wheel spray. The fallback soundtrack now uses the same 70 footfalls as the timeline, fixing R21’s 45-versus-70 mismatch. `checks/delivery.py` checks the finished mix and film.

| Scene and build | R22 totals |
| :--- | :--- |
| Objects | 3,342, including 2,411 static architecture objects and 0 flown set pieces |
| Materials | 389/400 in the scene and 396/396 in the library |
| Lights | 64, including 6 diffuse-only lights |
| Street | 129 pedestrians, 47 vehicles and 35 umbrellas |
| Build scripts | 58 Python files and 4 shell scripts |

### R23 priority queue

| # | What to work on next | Raised as P1 by |
| :-: | :--- | :--- |
| 1 | **Shot 02 canvas trousers.** Keep the solid charcoal. Sharpen the creases and compression rings at the cuffs, give the pocket flaps real thickness and bring the weave back into the surface relief. | Astra, Opus, Neon and the filmmaker |
| 2 | **Wet footway in Shots 05 and 06.** Bring out the film of standing water and warm reflections on the exposed bricks. | Astra, Opus |
| 3 | **Lower green door in i03.** Check the depth of the moulding and the paint edges from the still camera position along the walk. | Astra, Opus |
| 4 | **Green mosaic in Shot 06.** Darken the tiles, make them look wetter and reduce the variation between them. | Opus, Neon |
| 5 | **People at the stalls.** Rework the rain capes in the Shot 05 queue and the repeated patrons in Shot 04. Keep the steam. | Opus, Astra |
| 6 | **Open door in i04.** Review the glass, its wire mesh and the street seen through it. | Opus |
| 7 | **Living room in i01.** Reduce glare on the coffee table’s left rail, then soften the brightness of the damask. | Neon |
| 8 | **Street reflections and signs.** Revisit the Shot 02 gutter reflections and Shot 03 pawn coin. Add glints of rain without brightening the seafood sign board. | Neon |
| 9 | **Verification.** Move the trouser sample off the paving. It reads 2.67× Gold even though the fabric looks softer. Declare the actual tiles affected, record waivers for owner-directed changes, require the exact footfall and pass-by list in `delivery.py`, and free material slots in the library. | Technical reviews |

## Production Website, Glossary & Taxonomy Update

GPT-6.3-Astra at XHigh reviewed the production archive and vocabulary together.

### Production website

The [production archive](https://jacksondelahunt.com/hong-kong-film-noir/) has a new chapter for the sealed R22 result. It records **9.16 Visual**, **9.66 Technical**, the **29–0–1** blind vote, **102/102** audit checks and **8/8** executable locks. All ten current stills, the front and rear sign views and the scorecard now use R22.

Ten existing [Side Quests](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests) now follow the work through R22. A new story, **Rain in the shadow of a letter**, follows the droplets across the shadows cast by the raised neon letters. The archive now has **21 quests and 156 studies**, including eight new verified study images and zero repeats. The retired steam story stays out.

Five covers now use the newest clear comparison panels. Wallpaper keeps the print sheet because it shows the repeating pattern more clearly than the narrow strip of wall beside the scroll.

### Glossary and taxonomy

The review added **21 verified terms across nine sections**, revised 15 definitions and updated 13 sets of aliases. The taxonomy still has 19 sections and 127 branches.

| Measure | Before | After |
| :--- | ---: | ---: |
| Headwords | 846 | 867 |
| Classifications | 1,081 | 1,122 |
| Distinct connections | 1,069 | 1,153 |

| Section | New headwords |
| :--- | :--- |
| Seating | Knife-edge cushion |
| Signage | Letter back |
| Textiles | Corduroy, Pile, Plain weave, Seam puckering, Slub, Wale, Warp, Weft |
| Footwear | Rand, Throat, Trail boot |
| Taxi | Contact patch, Grille foot bar, Rubber boot |
| Lighting | Cast shadow, Colour rendering index |
| Movement | Stance width |
| Optics | High-pass filter |
| Modelling | Axis-aligned bounding box |

### Coverage and open questions

The review covered **460 discussions and 4,649 messages**, including **361 newly reviewed messages across 31 discussions**. The production review advanced from position **9166 → 9620**. Six gaps in older discussions remain marked for retry in `docs/glossary-sources.json`.

The follow-ups in `docs/WEBSITE.md` and `docs/GLOSSARY.md` include the R23 canvas work and two questions the stills leave open. The images show drops catching light in the shadow, but they cannot establish whether rain rebounds from the board. The evidence also leaves the rear chair’s cane construction unconfirmed. The live Pages links and downloads still need a check after merge.

### Website and glossary tests

| Command | Result |
| :--- | :--- |
| `node --test scripts/glossary-review.test.mjs` | 3/3 passed |
| `ARCHIVE_DOCS_ONLY=1 npm test` | 29 passed, 1 playback test skipped |
| `npm test` | 30/30 passed |
| `ARCHIVE_PAGES=1 npm test` | 30/30 passed. The local and Pages builds matched byte for byte on 331 assets. All 74 comparison panels retained their original pixels. |
| `node scripts/check-studies.mjs` | 156 images, 0 repeats, 25 near matches reviewed |

## Mandatory Checklist (`AGENTS.md`)

- [x] Generated `docs/diagrams/scorecard_r22.html` and both `scorecard_r22-{dark,light}.png` images. Embedded the theme-aware scorecard here and near the top of `README.md`.
- [x] Updated the README hero, round count, comparisons and judge table. Kept the existing video releases.
- [x] Reported the run times, three judges’ scores, blind A/B, cross-reviews and both outstanding image comparison failures.
- [x] Passed 102/102 audit checks, 24/24 photometric gates and 8/8 executable owner locks. All three judges honoured Locks #9 and #10.
- [x] Included both contact sheets, two front sign views, the rear opacity proof, four spotlights, 1:1 crops and the optics A/B.
- [x] Verified **13/13 raw GitHub image URLs** pinned to `4e6c3f3` returned **HTTP 200**.
- [x] Updated the production website, glossary, taxonomy and source ledger. Recorded test results, six retry gaps and the post-merge Pages check.
- [x] Confirmed this `--fast` round produced no new non-git binary, video or audio asset requiring a GitHub Release.
