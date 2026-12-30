## Summary

**`Opus-R22`** (sealed render commit `1bca7ce`, Blender `5.3.1 6dba84d904e6`, owner-directed `--fast`) lifts **Combined Visual to `9.16`** (`+0.06`, new all-time high) and **Axis B Technical to `9.66`** (`+0.07`, PASS). All ten shots improved, all three judges clear `9.50` Technical individually for the first time, and the round won the blind A/B against R21 `29–0–1` (win–tie–loss).

- **Release status: HOLD.** Visual `9.16` is under the `9.50` bar, so the 1,800-frame `--gate` proof was not run.
- **Automated checks:** `AUDIT CLEAN: 102/102`, `24/24` photometric gates, `8/8` executable owner locks (of `10` locks in total), `0` P0s from any judge.
- **Largest gain:** the `#408` living room (`i01`), `+0.17` to `9.17`. **Best shot:** Shot 03 at `9.31`.
- **Weakest new element:** the Shot 02 trousers. All three judges and the owner agree they still read as fleece more than canvas. That is the first R23 target.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/diagrams/scorecard_r22-dark.png">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/diagrams/scorecard_r22-light.png" alt="Opus-R22 calibrated 3-family XHigh judge scorecard: 9.16 visual (+0.06), 9.66 technical (+0.07, PASS), 29-0-1 blind A/B, 102/102 audit checks, 8/8 executable owner locks, R8 to R22 trajectory and per-shot breakdown" width="840">
</picture>

---

## §5.1 R21 → R22 Run Timing & Wall-Clock ROI

Same dual RTX 4090 host, no contention. Stage rows are seconds since the start of the run unless marked as a duration.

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

**Return:** the final run is 59 s shorter than R21 even though it does 58 s of owner-lock verification that R21 did not have, and it gives the cards back to the local models 162 s sooner.

| Sound and delivery | Result |
| :--- | :--- |
| Mix with `--timeline` (ElevenLabs `"Stern 2"`) | `16.72 s` |
| Mix without it, built-in 70-footfall plan | `14.59 s`, **bit-identical** (`SHA-256 985d9808df2e3f22cadcaa6f0548e9b2f71956ebffa372fcfaebb49f91c90491`) |
| Content and loudness | `70` footfalls, `4` pass-bys, `−16.0 LUFS`, `LRA 8.0 LU`, `−1.6 dBTP` |
| `checks/delivery.py --self-test` | **`28/28` PASS** in `42.25 s`; `52/52` synthetic 50/100/400 ms dropouts found, `0` false positives |

**`--fast` policy.** `AGENTS.md` reserves `--gate` for a round where both panel means reach `9.50`, or for an explicit owner request. Neither applies here (`9.16 < 9.50`), so the skipped proof is deliberate and is not a reason to run it next round. The last full 1,800-frame motion proof is R20 (`056b98e`).

---

## §5.2 R21 → R22 Effort-Matched XHigh Judges & Order-Swapped Blind A/B

| Judge (all at XHigh in R22) | Exterior (6) | Interior `#408` (4) | **Combined Visual** | **Axis B Technical** | Strict VHC v2.0 · findings |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **#1 `GPT-6.3-Astra`** | `9.355` (`+0.060`) | `9.305` (`+0.073`) | `9.270 →` **`9.335`** (`+0.065`) | `9.46 →` **`9.55`** (`+0.09`, PASS) | `8.62` · `0 P0 / 6 P1 / 13 P2` |
| **#2 `Claude Opus 5.6`** | `8.892` (`+0.025`) | `8.745` (`+0.078`) | `8.787 →` **`8.833`** (`+0.046`) | `9.47 →` **`9.52`** (`+0.05`, PASS) | `8.68` · `0 P0 / 10 P1 / 22 P2` |
| **#3 `Gemini Neon`** | `9.342` (`+0.042`) | `9.300` (`+0.137`) | `9.245 →` **`9.325`** (`+0.080`) | `9.83 →` **`9.90`** (`+0.07`, PASS) | `9.22` · `0 P0 / 5 P1 / 25 P2` |
| **3-family mean** | **`9.20`** (`+0.04`) | **`9.12`** (`+0.10`) | `9.10 →` **`9.16`** (`+0.06`) | `9.59 →` **`9.66`** (`+0.07`, PASS) | `8.84` · `0/0/0` P0 |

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

| Blind A/B, 30 votes (win–tie–loss for R22) | Overall | Reference agreement | Physical plausibility |
| :--- | :---: | :---: | :---: |
| **All three families** | **`29–0–1` (`96.7%`)** | `28–2–0` | `28–1–1` |
| Astra (pack 1) | `10–0–0` | | |
| Opus (pack 2, order inverted) | `10–0–0` | | |
| Neon (pack 1) | `9–0–1` (only Shot 05, slight) | | |
| Astra + Neon only, no repository context | `19–0–1` (`95.0%`) | | |

**Cross-reviews (`6/6`, all XHigh, `0` validator errors or warnings).** Each of the `83` findings was audited by both other families: `166` verdicts, of which `67` confirmed, `87` modified, `9` needs test and `3` rejected. The reviewers' cold looks added `25` omissions for R23.

**What to read with care**

- **Effort change for Judge #1.** Astra scored R21 at `high` and R22 at `XHigh`, so its delta is not a pure like-for-like. The blind A/B is the better evidence of improvement.
- **Git context in the Opus vote.** The Claude Code harness injected recent commit subjects into that voter's context, and the voter disclosed it. It also voted `4–0` for R22 on the four shots those subjects do not mention. The Astra + Neon row above is the clean subset.
- **Opus judge saw older scores.** It disclosed that it printed R21-and-earlier panel scores while looking for timing records, before setting its calibrated numbers. It saw no R22 peer output.
- **Strict VHC v2.0 is a new rubric version** and is not comparable with R21's `8.07`.
- **The blast-radius count is weak this round.** There are `0` undeclared tiles, but the plan declared all ten shots as global changes, so nothing could have been undeclared. Locked Crop #8 was checked separately and holds (`0.398` max dE00 against its pin).
- **Both image comparisons end in FAIL.** `compare_local` flags Shot 03's sign board, which moved away from Gold because the owner asked for a dark board. `compare_rounds` flags that board plus Shot 01's sign, Shot 02's trousers and boots, and i04's sign through the door. No waiver is recorded yet.

---

## Visual Inspection Gallery

### Exterior & Interior Contact Sheets
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/contact_sheet.jpg" alt="Opus-R22 exterior contact sheet, six hero shots" width="840"><br>
  <em>Exterior, six hero shots: 9.20 mean (+0.04), new all-time high</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/interior_contact_sheet.jpg" alt="Opus-R22 apartment 408 interior contact sheet, four hero shots" width="840"><br>
  <em>Apartment #408, four hero shots: 9.12 mean (+0.10), new all-time high; Crop #8 locked</em>
</p>

### Hero Sign `海鮮酒家 / JENEY LOBSTER SEAFOOD`: Front Views & Rear Opacity Proof (Lock #1)
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/f0906_dev.jpg" alt="Shot 03 front view of the seafood sign" width="415">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/f0540_dev.jpg" alt="Shot 01 front view of the seafood sign from the doorway" width="415"><br>
  <em>Front views: Shot 03 (9.31) and Shot 01 (9.25). Crimson g/r 0.322, 533/533 face and 75/75 English rays clear</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/proof_seafood_rear.jpg" alt="Rear of the seafood sign, opaque corroded steel" width="600"><br>
  <em>Rear opacity proof: corroded steel casing, 0 rear emitters, 141.8 mm English-to-tube gap</em>
</p>

### Owner-Note Spotlights (Gold · R21 · R22)

Every R22 pixel in these plates comes from the sealed `1bca7ce` stills.

<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_taxi_front.jpg" alt="Taxi front end: Gold, R21, R22" width="840"><br>
  <em>1. Crown Comfort front end: bonnet, lip, grille header and foot bar, fender mirrors, FOR HIRE card</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_i01_armchair.jpg" alt="Living room armchair and wallpaper: Gold, R21, R22" width="840"><br>
  <em>2. i01 armchair, table gap, corduroy pillow and wallpaper repeat. The damask is still brighter than Gold</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_shot02_boots.jpg" alt="Trail boots and canvas trousers: Gold, R21, R22" width="840"><br>
  <em>3. Shot 02 boots, spacing and toe-out. The canvas is still too soft, first in the R23 queue</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/spotlight_shot03_neon.jpg" alt="Neon channel letters on the dark board: Gold, R21, R22" width="840"><br>
  <em>4. Shot 03 channel letters, separated drop shadows and rain on the dark oxblood board</em>
</p>

### 1:1 Surface Crops & Optics A/B
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/surface_crops_1to1.jpg" alt="Twelve 1:1 surface crops, Gold against R22" width="840"><br>
  <em>1:1 native crops across the 12 benchmark surfaces</em>
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/4e6c3f305a4cd6ea76d56d7ba6a644110f620215/docs/rounds/opus-r22/ab_optics_glare_grain.jpg" alt="Optics A/B of halation and film grain" width="840"><br>
  <em>Optics A/B, now CPU only: the approved thinned OIIO halation and non-blurring grain are kept (Lock #6)</em>
</p>

---

## What Changed

### Owner visual tracks

1. **Crown Comfort taxi:** raised twin-ridge bonnet, proud lip over a chrome grille header, lower foot bar, tapering fender mirrors on rubber boots clear of the bonnet seam, flush beltline at both pillars, convex boot lid, contained `FOR HIRE / 空車` card.
2. **`i01` living room:** compact 1960s bentwood armchair clear of the coffee table, deep piped cushion, golden damask, centred cloth-simulated corduroy pillow, repeating half-drop plum-bough wallpaper, raised scroll, darker blinds.
3. **Shot 02 pavement:** larger trail boots with toe guards and lace stays, wider stance and toe-out, solid matte charcoal canvas, `0.000 mm` boot slide.
4. **Shot 03 neon:** shielded red channels that stand off a dark wet oxblood board, separated dark drop shadows, rain beads and runs crossing them.

Lock #10 also joined the owner locks this round: the hawker stall steam is approved atmosphere.

### Architectural hardening

- **Wave 0 (`2454f12`):** `checks/lock_verify.py` makes owner locks 1–8 executable and fail-closed against `fidelity/lock_pins.json`; `checks/compare_local.py` compares rounds against a plan written before the render; simulation inputs are pinned.
- **Wave 1 (`15d15ec`):** `core/pass_schema.py` writes the frame-key hash into every EXR part (`11` keyed, `0` without); `12.6×` faster relief probe; `7.4×` faster `core/art.py`; CPU-only optics A/B; content-addressed texture store; self-renewing GPU lease in `vram.sh`.
- **Wave 2 (`bfae4ad`) and owner polish (`81c27eb`):** steering, splash and wheel-spray checks; the 45-versus-70 footfall fallback mismatch from R21 is closed; `checks/delivery.py` proves the finished mix and film.

Scene totals: `3,342` objects, `2,411` static architecture objects with `0` flown, `389/400` materials in the scene (`396/396` in the library), `64` lights (`6` diffuse-only), `129` pedestrians, `47` vehicles, `35` umbrellas, `58` Python files and `4` shell scripts.

### `Opus-R23` priority queue

| # | Target | Raised as P1 by |
| :-: | :--- | :--- |
| 1 | **Shot 02 canvas trousers:** crisp creases, cuff compression rings, real pocket-flap thickness, weave restored in the relief. Keep the solid charcoal | Astra, Opus, Neon, and the owner |
| 2 | **Wet footway in Shots 05 and 06:** standing film and warm returns on the exposed bricks | Astra, Opus |
| 3 | **i03 lower green door:** moulding depth and paint edges, judged on the still axis of the walk | Astra, Opus |
| 4 | **Shot 06 green mosaic:** darker, wetter, less tile-to-tile noise | Opus, Neon |
| 5 | **Queue capes (Shot 05) and repeated stall patrons (Shot 04)**, leaving the steam alone | Opus, Astra |
| 6 | **i04 open door glass and wire, and the street beyond it** | Opus |
| 7 | **i01 coffee-table left rail glare**, then calmer damask | Neon |
| 8 | **Shot 02 gutter reflections and Shot 03 pawn coin.** More rain glints on the hero board without lifting it | Neon |
| 9 | **Checks:** move the trouser measuring box off the paving (it reads `2.67×` Gold while the cloth is softer than Gold), declare real tile areas, record waivers for owner-directed flags, require the exact footfall and pass-by list in `delivery.py`, free library material slots | Technical reviews |

---

## Mandatory Checklist (`AGENTS.md`)

- [x] Scorecard PNGs (`docs/diagrams/scorecard_r22-{dark,light}.png` + `.html`) generated, embedded above and near the top of `README.md`
- [x] `24/24` photometric gates and `8/8` executable owner locks PASS; Locks #9 and #10 honoured by all three judges
- [x] Contact sheets, front and rear sign views, spotlights, 1:1 crops and Optics A/B embedded
- [x] All embedded raw GitHub image URLs verified `HTTP 200` (all 13 URLs verified `200 OK` against `4e6c3f3`)
- [x] No new non-git binary, video or audio release asset in this `--fast` round, so no new GitHub Release is due

🤖 Generated with [Claude Code](https://claude.com/claude-code)
