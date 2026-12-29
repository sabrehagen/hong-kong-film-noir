# Hong Kong Film Noir

A 60-second first-person film of a rainy night in Mong Kok, built entirely from Python scripts and rendered in Blender Cycles. There is no camera footage, no AI video model, and nothing was edited by hand in the Blender interface.

<img src="docs/rounds/opus-r19/f0540_dev.jpg" alt="A wet Mong Kok street at night seen from the permanent doorway of apartment 408: a red taxi, a red and emerald-green neon seafood restaurant sign, lit dispensary shelves, hawker stalls and people in wet translucent rain capes" width="880">

<sub>Frame 540 of 1,800 from the latest round (Opus-R19, <code>2be896b</code>, Blender 5.3.1 — audit clean: 99/99 checks, 24/24 gates, 0 flown set pieces / static #408, 0 P0s across all 3 labs), looking out from the permanent single-door entrance of apartment 408.</sub>

A private detective gets up from his armchair in an old Kowloon flat, walks down the hall and opens the door onto a wet neon street full of red taxis, hawker stalls and umbrellas. He looks down at his boots, up at the signs, and goes back inside. It is one unbroken shot through his eyes.

The project is also an experiment in how far AI models can push a 3D scene when they work in a loop. One model writes the code, three others judge the renders, and what they find becomes the brief for the next round. The current codebase has been through 20 rounds so far, R0 to R19.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scorecard_r19-dark.svg">
  <img src="docs/diagrams/scorecard_r19-light.svg" alt="Opus-R19 calibrated 3-family XHigh judge scorecard: 9.04 visual (+0.04), 9.57 technical (+0.10, clears 9.50 pending --gate), 75.0% (22–7–1) blind order-swapped A/B win rate across 30 votes (75.0% strictly blind), unanimous 0 P0s across all 3 labs, Static #408 3/3 PASS under Lock #8, 99/99 automated audit checks, 24/24 photometric gates, 380/400 materials, R8 to R19 trajectory, and per-shot breakdown across all 10 shots" width="840">
</picture>

**Jump to:** [Watch it](#watch-it) · [What it is](#what-it-is) · [How it got better](#how-it-got-better) · [How it works](#how-it-works) · [How a round is judged](#how-a-round-is-judged) · [Run it yourself](#run-it-yourself) · [More detail](#more-detail)

## Watch it

[Open the interactive production archive](https://jacksondelahunt.com/hong-kong-film-noir/) to compare the ten hero references with successive renders, hear the voice auditions and watch the motion proofs. The [archive media release](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.12-production-archive) and [local setup guide](web/README.md) let you run the same collection offline.

The videos are too large for the repository, so they are attached to [GitHub Releases](https://github.com/sabrehagen/hong-kong-film-noir/releases).

| Video | Round | Release |
| :--- | :--- | :--- |
| Full film, 1080p with sound | R0, the first build of the current codebase | [`v0.3-opus-r0-clean-sheet`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.3-opus-r0-clean-sheet) |
| Full film, 360p | R4, the most recent full-length render | [`v0.6-opus-r4-motion-gate`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.6-opus-r4-motion-gate) |
| Six-second walking test | R10 | [`v0.7-opus-r10-walk-preview`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.7-opus-r10-walk-preview) |

Rounds after R4 have been judged on ten 1080p stills, not on a full render, so the pictures on this page are well ahead of the videos. The `--gate` 1,800-frame motion proof remains pending before release (last full film pass: R4). Every release is listed in [docs/HISTORY.md](docs/HISTORY.md#video-releases).

## What it is

- **The film:** 60 seconds, 1,800 frames at 30 fps, 1920×1080, with a stereo street soundscape and a detective voiceover.
- **The renderer:** Blender 5.3.1 Cycles on two RTX 4090s. Rounds before R11 used Blender 5.2.6 LTS.
- **The code:** 54 Python files and 4 shell scripts, about 17,100 lines, all in [`opus_build/`](opus_build/). The soundtrack builder is one more file in [`audio/`](audio/).
- **The scene at R19:** 3,420 objects, 380 materials (`-10` vs R18; 6 proxy mats deleted), 62 lights, 0 flown set pieces (static `#408`), 143 pedestrians, 58 vehicles and 46 umbrellas.
- **The assets:** CC0 scans and models from Poly Haven, ambientCG, MakeHuman and the Cleveland Museum of Art, downloaded by a script and pinned by checksum.

The idea comes from the [`backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) prompt in RezAIT00's agent-demos, which walks a man through his own house and garden. This is the same single-take idea moved to Hong Kong at night.

### The rules

Every round has to keep four things true. The original team contract is in [CONTRACT.md](CONTRACT.md).

1. **First person only.** Every frame is seen through the one `EYE` camera, with a natural walking gait, eye-led head turns and twelve blinks.
2. **No hands.** Hands, wrists, sleeves and the door handle never appear, including in reflections. Knees and boots do.
3. **The seafood sign stays put.** The 海鮮酒家 / JENEY LOBSTER SEAFOOD neon hangs upright and unclipped on one side of the street, with a solid steel back.
4. **References are a benchmark, not a tracing.** The reference images set the bar for realism. The build is not meant to copy them pixel for pixel.

## How it got better

Each round is rendered from the same camera positions, so the rounds can be stacked into a flipbook. This is the doorway shot from R0 to R19:

<img src="docs/diagrams/evolution_01_doorway_reveal.gif" alt="Animation stepping through the doorway shot from round R0 to round R19" width="880">

And the street corridor and hawker stalls shot from R0 to R19:

<img src="docs/diagrams/evolution_05_street_corridor.gif" alt="Animation stepping through the street corridor and hawker stalls shot from round R0 to round R19" width="880">

| `Opus-R19` Exterior Contact Sheet (6 Hero Shots) | `Opus-R19` Apartment `#408` Interior Contact Sheet (4 Hero Shots) |
| :---: | :---: |
| <img src="docs/rounds/opus-r19/contact_sheet.jpg" alt="Opus-R19 exterior contact sheet showing six 1080p Mong Kok shots" width="430"> | <img src="docs/rounds/opus-r19/interior_contact_sheet.jpg" alt="Opus-R19 interior contact sheet showing four 1080p Apartment 408 shots" width="430"> |

More animations, reference-against-build comparisons and 1:1 crops are in the [gallery](docs/GALLERY.md).

Every round is scored out of 10 on two things: how real the frames look, and how sound the Blender build underneath them is.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scores-dark.svg">
  <img src="docs/diagrams/scores-light.svg" alt="Line chart of visual and technical scores by round. Both rise until R8, drop when the same build is re-scored by stricter judges, then climb again to 9.04 visual and 9.57 technical at R19. The release gate is 9.50." width="880">
</picture>

The drop in the middle is not a worse build. After R8 the same commit was scored again by the same three model families running at their highest reasoning setting, and they were much harder on it. See [the judging section](#how-a-round-is-judged). The dip at R4 has a similar cause: that round introduced a stricter rubric that caps a shot's score by how it holds up at 100% zoom.

As of **Opus-R19** (`2be896b`, Blender 5.3.1, **`AUDIT CLEAN: 99/99 checks, 24/24 gates`**, **`0` flown set pieces / `0 HALL_*`**, **`380/400` materials**, **`exposure_metered_on = CPU`**), `#408` was rebuilt as one physically consistent permanent single-door apartment corridor and facade — eliminating all 4 flown set-piece rigs (`HALL_partition`, `HALL_street_neon`, `HALL_porch_*`/`HALL_steps_right`/`HALL_crates`, `HALL_guardrail`), deleting `render/bounce.py`, and refracting the real Hong Kong street directly through frosted pebbled wired door glass (`visible_transmission = False` on helper alley lamps, zero dispersion, zero proxy lorry; **User Lock #8**). Scored by an **effort-matched 3-family XHigh judge panel** (all 3 labs at `xhigh`, `0 errors, 0 warnings`, `8/8` locks), the panel mean reaches **9.04 visual (`+0.04` vs R18 `9.00`; Exterior `9.07`, Interior `8.99`)** and **9.57 technical (`+0.10` vs R18 `9.47` — clears `≥ 9.50`**, pending the mandatory 1,800-frame `--gate` motion proof last run at R4), with a strict `visual-hill-climb` mean of **`8.28` (`+0.60` vs R18 `7.69`)**, **unanimous `0` P0s across all 3 labs (`0/0/0`)**, and **3/3 unanimous PASS on Static `#408` under Lock #8**. In strictly blind order-swapped A/B judging (`R19` vs `R18`, uniform `mtime`, 30 votes across all three XHigh labs), R19 won **`22–7–1` (`75.0%` win rate; strictly blind `Astra+Neon` subtotal `15–5–0` / `75.0%`)**, taking 8 of 10 shots with four `3–0` sweeps (`shot01`, `shot05`, `i01`, `i02`). Visual remains below the `9.50` release gate and `--gate` remains pending; Phase 2 adversarial cross-review (5 cross-family XHigh reviews across all 64 P1s) maps the top R20 wins (`HOME_gooseneck` bulb self-shadowing, `i04` open-leaf shadow pocket, `shot06` duplicate `408` & bright hall wall, `shot02` trouser lift, `i03` door moulding, `shot05`/`shot06` road confetti & wet paver sheen, `shot03` upper facade re-aim, plus `--gate` motion proof).

| Blind Judge (Effort-Matched XHigh) | Visual (`Δ` vs R18) | Technical (`Δ` vs R18) | Strict VHC · Static `#408` |
| :--- | :---: | :---: | :---: |
| **Judge #1 (`GPT-6.3-Astra XHigh`)** | **9.19** (`9.191`, `+0.04`) | **9.47** (`+0.03`) | `8.15` · `0 P0` · **PASS** |
| **Judge #2 (`Claude Opus 5.6 XHigh`)** | **8.75** (`+0.02`) | **9.46** (`+0.06`) | `8.21` · `0 P0` · **PASS** |
| **Judge #3 (`Gemini Neon XHigh`)** | **9.17** (`+0.06`) | **9.78** (`+0.20`, `PASS*`) | `8.49` · `0 P0` · **PASS** |
| **3-Family Panel Mean** | **9.04 (`+0.04`)** | **9.57 (`+0.10`, `PASS*`)** | **`8.28` · `0/0/0 P0` · 3/3 PASS** |

<sub><strong>Per-shot 3-judge means (R19):</strong> Shot 03 (Overhead Neon Canopy) 9.18 · Shot 01 (Doorway Reveal) 9.13 · i02 (Apartment #408 Kitchenette) 9.12 · Shot 05 (Street Corridor &amp; Hawker Stalls) 9.10 · Shot 04 (Street Panorama) 9.01 · Shot 02 (Pavement &amp; Boots Look-Down) 9.00 · Shot 06 (Apartment #408 Lookback) 8.99 · i01 (Apartment #408 Living Room) 8.97 · i04 (Apartment #408 Doorway Threshold) 8.96 · i03 (Apartment #408 Hallway) 8.93. <strong>Strictly blind order-swapped A/B (R19 vs R18, 30 votes):</strong> 22–7–1 (75.0% win; Astra XHigh 9–1–0, Opus XHigh 7–2–1, Neon XHigh 6–4–0; strictly blind Astra+Neon 15–5–0 / 75.0%; 8/10 shots won). <strong>Phase 2 cross-review:</strong> 5 cross-family XHigh reviews across all 64 P1s; unanimous 0 P0s across all 3 labs. (<code>PASS*</code>: technical score ≥ 9.50 pending fresh 1,800-frame <code>--gate</code> motion proof.)</sub>

## How it works

One command, [`opus_build/render/final.sh`](opus_build/render/final.sh), runs the whole build.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/pipeline-dark.svg">
  <img src="docs/diagrams/pipeline-light.svg" alt="Flow diagram of the six build stages: paint the artwork, build the libraries, assemble the master scene, render on the GPUs while auditing on the CPUs, grade and report, mix the soundtrack" width="880">
</picture>

A few decisions shape everything else:

- **The scene is split into libraries.** Materials (`380/400`, `-10` vs R18) live in one `.blend` file and each part of the street (the permanent static `#408` flat with `0` flown set pieces, the road, the far shops, the taxis, the people, the rain) lives in its own. Twelve headless Blender workers (`BUILD_WORKERS=12`) build them concurrently, and the master scene just links them together (`8.17 s`).
- **Metering and audit run alongside the GPU render.** While the GPUs render ten hero stills (`768 spp` indoors / `256 spp` exteriors, using a hybrid tiled `.tx` texture cache with `policy_digest()` provenance across every still) and the sign-rear proof, the CPUs run overlapped exposure metering (`exposure_metered_on = CPU`, 1s early-abort watch + `render/shoot.py` hashed in `manifest.metering()` + trap cleanup) and 99 checks (including `0 HALL_*` static `#408` verification) with a 24-slice (`AUDIT_WORKERS=24`) collision sweep across all 1,800 frames: no flown set pieces, no faked ambient occlusion, no overlapping faces, no stray `.tx` copies of whole-read scans, no cars or pedestrians passing through each other, no hands in view.
- **Pictures are checked with numbers too.** 24 pinned photometric gates compare measured values in the renders, such as how red the neon is (owner-approved crimson g/r ceiling `[0.27, 0.36]`, measured `0.3093` across `35,785` px), how much the wet road reflects (`road 540 = 16.55`), and real-street frosted door-glass refraction (`door glass 99/69/29.44/88`, `hall glass 104/57/17.34`), against the reference images, alongside `presharp_micro.json` honest pre-sharpen texture telemetry and `4:4:4` chroma-full JPEGs.
- **Everything is traceable.** Each library, frame and scorecard is stamped with a hash of the code and assets that produced it, so a stale file can't be reused by accident.

Every file is described in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Rebuilds are incremental

The build reads each script's imports to work out what an edit can affect, and reruns only that. Changing the colour grade takes about three seconds, because nothing is rendered again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/rebuild_matrix-dark.svg">
  <img src="docs/diagrams/rebuild_matrix-light.svg" alt="Matrix showing which build stages run again after four kinds of edit. A grade edit reruns only the grade. A shader edit reruns materials, master, render and grade. One scene module reruns one of twelve libraries. Shared code reruns everything." width="880">
</picture>

## How a round is judged

One model builds and other models judge, because a model marking its own work is too generous.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/judge_loop-dark.svg">
  <img src="docs/diagrams/judge_loop-light.svg" alt="Loop diagram: round spec, builder, automated checks, three blind judges, release gate. A failed check returns to the builder. A score under 9.50 turns the judges' findings into the next spec. A pass leads to a full render and a release." width="880">
</picture>

The builder is Claude Opus 5.6. The judges are GPT-6.3-Astra, Claude Opus 5.6 and Gemini Neon — effort-matched at `XHigh` across all three model families from R19 onward. Each judge works read-only and never sees the others' scores. Starting in R17 (expanded in R18–R19 to 5-way cross-family XHigh adversarial cross-review), the panel runs under the `visual-hill-climb` harness (`fidelity/`): deterministic Region Atlas telemetry, uniform-`mtime` order-swapped blind A/B comparisons against the previous round, 8 mandatory project locks, and adversarial cross-review to reject false positives and verify safe fixes. They inspect all ten full-resolution stills, 1:1 crops beside the references, the measured numbers and the source code, and score two axes:

- **Visual:** would this pass for a photograph when you zoom in to 100%?
- **Technical:** is the Blender scene built honestly, with no shortcuts that would fall apart in motion?

A round can be released only when both averages reach 9.50 and a full 1,800-frame render then passes the motion checks.

### Cheaper judges were too kind

At R8 the panel scored the build 8.78 visual and 9.64 technical, a pass on the technical axis. The judges were running at lower reasoning settings at the time. Re-scoring the identical commit at each model's highest setting gave a very different answer:

| Judge | Lower setting (visual / technical) | Highest setting (visual / technical) | Change |
| :--- | :---: | :---: | :---: |
| GPT-6.3-Astra | 8.93 / 9.75 | 7.87 / 8.90 | −1.06 / −0.85 |
| Claude Opus 5.6 | 8.55 / 9.62 | 7.80 / 8.80 | −0.75 / −0.82 |
| Gemini Neon | 8.87 / 9.55 | 7.51 / 8.65 | −1.36 / −0.90 |
| **Panel average** | **8.78 / 9.64** | **7.73 / 8.78** | **−1.06 / −0.86** |

The stricter judges also found real bugs the others had missed: the red neon was washing out toward white, a hidden contrast curve was crushing the hallway shot, and the safety wire in the door glass was thinner than a pixel. All three judges have run at their highest setting since R9. The full write-up is in [docs/reports/r8_3family_calibration.md](docs/reports/r8_3family_calibration.md).

People looked at it too. Human review after R4 and R9 caught things the averages hid, such as surfaces that were too smooth to be real. Those notes are in [docs/reports/r9_human_eye_and_systemic_audit.md](docs/reports/r9_human_eye_and_systemic_audit.md).

### Where the time goes

Rendering was a small part of a round for most of the project. Most of the time went on the builder thinking and editing code.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/round_time-dark.svg">
  <img src="docs/diagrams/round_time-light.svg" alt="Bar showing the share of time in a typical round: builder reasoning and edits 63%, test and audit reruns 20%, blind judge panel 13%, GPU rendering 4%" width="880">
</picture>

That split is from rounds R5 to R10. Since R12 the stills are rendered with more samples (`768 spp` indoors / `256 spp` exteriors) and heavier geometry; with overlapped CPU metering (hardened with a 1s early-abort watch in R19), a 12-worker build pool and a 24-slice audit sweep (`135.3 s` sweep & `8.17 s` assemble in R19; `24m 43s` full `--fast` benchmark at R18), GPU rendering stays tightly overlapped with CPU verification.

## Run it yourself

You need:

- Blender 5.3.1 (plus the free [MPFB2](https://extensions.blender.org/add-ons/mpfb/) Blender extension for the CC0 MakeHuman head mesh)
- An NVIDIA GPU with about 14 GB of free memory for rendering. The `--cpu` mode needs no GPU.
- Python 3.12 or newer with `numpy`, `Pillow`, `opencv-python`, `scipy` and `soundfile`
- `ffmpeg`, for the full-film mode and the soundtrack

The scripts resolve paths relative to the repository root and auto-detect `blender` and `python3` from `PATH` (override with `BLENDER_BIN` / `HOST_PY` if needed):

```bash
# Optional overrides if Blender 5.3.1 or Python live outside PATH
export BLENDER_BIN=/path/to/blender-5.3.1/blender
export HOST_PY=python3

# Download all external CC0 textures, models, HDRI, R12+ packs, and all 36 audio recordings (SHA-256 verified)
python3 scripts/fetch_assets.py

# Build the scene and run the audit, without rendering
opus_build/render/final.sh r19 --cpu

# Build, render ten 1080p stills, grade them and run every check
opus_build/render/final.sh r19 --fast

# Everything above, plus all 1,800 frames and the motion checks
opus_build/render/final.sh r19 --gate
```

Output goes to `opus_build/stills/r19/`. A second run reuses whatever is still up to date.

To build the soundtrack from a round's camera timeline (after `scripts/fetch_assets.py` downloads the 36 field recordings into `audio/cc0_library/`):

```bash
python3 audio/build_noir_audio.py \
  --timeline docs/rounds/opus-r19/camera_timeline.json \
  --out audio/mix_noir_opus_r19.wav
```

The voiceover uses Qwen3-TTS running locally (`NOIR_AUDIO_CACHE` / `QWEN_PY` / `QWEN_VO_DIR` env overrides; pass `--vo-engine kokoro` for the lighter fallback voice). The 36 street recordings are downloaded on demand by `scripts/fetch_assets.py` from their public-domain sources in [`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json).

## Repository layout

```text
opus_build/       The current build
  core/           Shared data, camera and walking motion, materials, asset fetching, build hashing
  modules/        One builder per part of the scene: the flat, the road, shops, taxis, people, rain
  render/         final.sh and the build, assemble and render stages
  post/           Colour grading
  checks/         The audit, the collision sweep, photometric gates, crops, motion checks
audio/            Soundtrack builder and the list of sound sources
fidelity/         visual-hill-climb locks, 10-shot Region Atlas (pairs.json) and round ledger
docs/
  rounds/         Stills, contact sheets and metrics for each round
  references/     The reference images the build is judged against
  reports/        The judge calibration study, human review notes and the R12 plan
  prs/            The pull request write-up for every round
  diagrams/       Figures and animations used on this page
scripts/          Figure and GIF generators, and the helper that opens a round's pull request
core/ work/ post/ render/   The earlier Neon-track build, kept for history
```

## More detail

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the full build graph, the reasoning behind it, and a line on every file
- [docs/HISTORY.md](docs/HISTORY.md): how the references were made, every round's scores and timings, and all the video releases
- [docs/GALLERY.md](docs/GALLERY.md): more animations, reference comparisons and 1:1 crops
- [docs/reports/](docs/reports/): the calibration study, the human review, and the plan that shaped R12 onward
- [Pull requests #1 to #35](https://github.com/sabrehagen/hong-kong-film-noir/pulls?q=is%3Apr): one per round, with its scorecard and screenshots

Each new round is archived the same way, with [`scripts/create_round_pr.sh`](scripts/create_round_pr.sh). The figures on this page are drawn by [`scripts/generate_diagrams.py`](scripts/generate_diagrams.py) and the animations by [`scripts/generate_progression_gif.py`](scripts/generate_progression_gif.py).

## Credits

- The single-take first-person idea is from [RezAIT00/agent-demos](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov).
- Textures and models are CC0 from [Poly Haven](https://polyhaven.com), [ambientCG](https://ambientcg.com), [MakeHuman](http://www.makehumancommunity.org) and the [Cleveland Museum of Art](https://www.clevelandart.org/open-access). The exact files are pinned in [`opus_build/core/assets.lock.json`](opus_build/core/assets.lock.json).
- Walking camera shake is from the CC0 Camera Shakify data, and the display transform comparison uses [OpenDRT](https://github.com/jedypod/open-display-transform).
- The reference images were generated with GPT-6.3-Astra.
