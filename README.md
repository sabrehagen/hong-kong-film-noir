# Hong Kong Film Noir

A 60-second first-person film of a rainy night in Mong Kok, built entirely from Python scripts and rendered in Blender Cycles. There is no camera footage, no AI video model, and nothing was edited by hand in the Blender interface.

<img src="docs/rounds/opus-r25/f0540_dev.jpg" alt="A red taxi passes the glowing seafood sign on a rain-soaked street in Mong Kok." width="880">

<sub>Frame 540 of 1,800 from the latest round (R25), looking out from the doorway of apartment 408.</sub>

A private detective gets up from his armchair in an old Kowloon flat, walks down the hall and opens the door onto a wet neon street full of red taxis, hawker stalls and umbrellas. He looks down at his boots, up at the signs, and goes back inside. It is one unbroken shot through his eyes.

The project tests how far AI models can improve a 3D scene together. One writes the code and three others judge the renders. Their findings become the brief for the next round. There have been 26 rounds so far, R0 to R25.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scorecard_r25-dark.png">
  <img src="docs/diagrams/scorecard_r25-light.png" alt="R25 scored 9.35 for visual realism and 9.68 for technical quality. All ten shots improved." width="840">
</picture>

**Jump to:** [Watch it](#watch-it) · [What it is](#what-it-is) · [How it got better](#how-it-got-better) · [How it works](#how-it-works) · [How a round is judged](#how-a-round-is-judged) · [Run it yourself](#run-it-yourself) · [Start your own project](#start-your-own-project) · [More detail](#more-detail)

## Watch it

[Open the interactive production archive](https://jacksondelahunt.com/hong-kong-film-noir/) to compare the ten hero references with successive renders, hear the voice auditions and watch the motion proofs. The [archive media release](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.12-production-archive) and [local setup guide](web/README.md) let you run the same collection offline.

[Explore the Side Quests](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests) or [download the illustrated studies](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.14-side-quest-iterations) to follow the decisions behind the film.

The videos are too large for the repository, so they are attached to [GitHub Releases](https://github.com/sabrehagen/hong-kong-film-noir/releases).

| Video | Round | Release |
| :--- | :--- | :--- |
| Full film, 480p30 + Stern 2 VO & doorway/look-down clips | R20 (`056b98e`, 1,800-frame motion proof) | [`v0.11-opus-r20-motion-gate`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.11-opus-r20-motion-gate) |
| Locked Cut 7 walking & camera-motion reference, 60s 720p | R20 (HUD + Stern 2 mix) | [`v0.10-walking-motion-cut7-reference`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.10-walking-motion-cut7-reference) |
| Opening sequence Cycles preview, 15s 480p (`f0001–f0452`) | R20 | [`v0.9-opus-r20-opening-cycles-preview`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.9-opus-r20-opening-cycles-preview) |
| Walking & camera-motion continuity tests, 720p HUD (Cuts 1–6 & whip options) | R18–R20 | [`v0.8-walking-motion-tests`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.8-walking-motion-tests) |
| Six-second walking test, 480p | R10 | [`v0.7-opus-r10-walk-preview`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.7-opus-r10-walk-preview) |
| Full film, 360p (earlier motion proof) | R4 | [`v0.6-opus-r4-motion-gate`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.6-opus-r4-motion-gate) |
| Full film, 1080p with sound | R0, the first build of the current codebase | [`v0.3-opus-r0-clean-sheet`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.3-opus-r0-clean-sheet) |

The [latest full motion test](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.11-opus-r20-motion-gate) shows all 1,800 frames from R20. You can find [every video release](docs/HISTORY.md#video-releases) in the project history.

## What it is

- **The film** runs for a minute at 30 frames per second in 1080p, with street sounds in stereo and a detective’s voiceover.
- **The renderer** is Blender 5.3.1 Cycles running on two RTX 4090s.
- **The code** lives in [`opus_build/`](opus_build/), with the soundtrack builder in [`audio/`](audio/).
- **The street** is busy with pedestrians, taxis and umbrellas in the rain.
- **The assets** include public-domain scans and models from Poly Haven, ambientCG, MakeHuman and the Cleveland Museum of Art.

The idea comes from the [`backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) prompt in RezAIT00's agent-demos, which walks a man through his own house and garden. This is the same single-take idea moved to Hong Kong at night.

### The rules

Every round has to keep four things true. The original team contract is in [CONTRACT.md](CONTRACT.md).

1. **First person only.** Every frame is seen through the one `EYE` camera, with a natural walking gait, eye-led head turns and twelve blinks.
2. **No hands.** Hands, wrists, sleeves and the door handle never appear, including in reflections. Knees and boots do.
3. **The seafood sign stays put.** The 海鮮酒家 / JENEY LOBSTER SEAFOOD neon hangs upright and unclipped on one side of the street, with a solid steel back.
4. **References are a benchmark, not a tracing.** The reference images set the bar for realism. The build is not meant to copy them pixel for pixel.

## How it got better

We render each round from the same camera positions. Watch the view from the doorway change from R0 to R25.

<img src="docs/diagrams/evolution_01_doorway_reveal.gif" alt="Animation stepping through the doorway shot from round R0 to round R25" width="880">

Here’s how the street and hawker stalls changed from R0 to R25.

<img src="docs/diagrams/evolution_05_street_corridor.gif" alt="Animation stepping through the street corridor and hawker stalls shot from round R0 to round R25" width="880">

| R25 · Six views of Mong Kok | R25 · Four views inside apartment 408 |
| :---: | :---: |
| <img src="docs/rounds/opus-r25/contact_sheet.jpg" alt="Opus-R25 exterior contact sheet showing six 1080p Mong Kok shots" width="430"> | <img src="docs/rounds/opus-r25/interior_contact_sheet.jpg" alt="Opus-R25 interior contact sheet showing four 1080p Apartment 408 shots" width="430"> |

More animations, reference-against-build comparisons and 1:1 crops are in the [gallery](docs/GALLERY.md).

Every round is scored out of 10 on two things: how real the frames look, and how sound the Blender build underneath them is.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scores-dark.svg">
  <img src="docs/diagrams/scores-light.svg" alt="Scores dip when the judges get stricter at R4 and after R8, then climb to 9.35 visual and 9.68 technical at R25." width="880">
</picture>

The dips in the chart came when the judging got stricter. From R4, the judges looked at each shot at full size. After R8, the same three model families [scored the same build again](#cheaper-judges-were-too-kind) at higher reasoning settings.

| R25 judges (all XHigh) | Visual | Technical | Blind A/B (wins–losses–ties) |
| :--- | :---: | :---: | :---: |
| GPT-6.3-Astra | 9.49 | 9.59 | 9–1–0 |
| Claude Opus 5.6 | 8.99 | 9.52 | 9–1–0 |
| Gemini Neon | 9.56 | 9.92 | 8–2–0 |
| **Panel** | **9.35 (+0.045)** | **9.68** | **26–4–0** |

[Compare all ten shots with R24](docs/prs/pr_65_opus_r25.md) and see how each judge scored them.

## How it works

One command, [`opus_build/render/final.sh`](opus_build/render/final.sh), runs the whole build.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/pipeline-dark.svg">
  <img src="docs/diagrams/pipeline-light.svg" alt="Flow diagram of the six build stages: paint the artwork, build the libraries, assemble the master scene, render on the GPUs while auditing on the CPUs, grade and report, mix the soundtrack" width="880">
</picture>

A few decisions shape everything else:

- **Built in separate pieces.** Each part of the world — the flat, the road, the shops, the taxis, the people and the rain — is built on its own and linked together into one scene in a few seconds.
- **Checked while it renders.** While the GPUs render the frames, the CPUs check the whole 60-second film for mistakes like overlapping faces, colliding cars or pedestrians, and stray hands creeping into view.
- **Measured against the references.** Automated checks compare measured details in the render — like how bright the neon glows or how much the wet road reflects — directly against the reference photos.
- **Everything is traceable.** Every file, frame and scorecard is stamped with the code and assets that built it, so nothing stale can slip in by accident.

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

The builder is Claude Opus 5.6. The judges are GPT-6.3-Astra, Claude Opus 5.6 and Gemini Neon — all running at their highest reasoning setting (`XHigh`). Each judge works read-only and never sees the others' scores. The panel scores two axes using all ten full-resolution stills, 1:1 crops beside the references, measurements and source code.

- **Visual:** would this pass for a photograph when you zoom in to 100%?
- **Technical:** is the Blender scene built honestly, with no shortcuts that would fall apart in motion?

A round can be released only when both averages reach 9.50 and a full 1,800-frame render then passes the motion checks.

### What the judges look for

The [`visual-hill-climb` skill](.agents/skills/visual-hill-climb/SKILL.md) guides each review.

- The judges check shape and fit separately from lighting and colour.
- A photo of a real taxi beats concept art for judging how the bumper fits.
- The builder checks models on their own and in quick previews before a full render.
- Judges look for problems independently, then check each other's findings.
- In a blind A/B test, they pick the more convincing render without knowing which came first.

### Cheaper judges were too kind

At R8 the panel scored the build 8.78 visual and 9.64 technical, a pass on the technical axis. The judges were running at lower reasoning settings at the time. Re-scoring the identical commit at each model's highest setting gave a very different answer:

| Judge | Lower setting (visual / technical) | Highest setting (visual / technical) | Change |
| :--- | :---: | :---: | :---: |
| GPT-6.3-Astra | 8.93 / 9.75 | 7.87 / 8.90 | −1.06 / −0.85 |
| Claude Opus 5.6 | 8.55 / 9.62 | 7.80 / 8.80 | −0.75 / −0.82 |
| Gemini Neon | 8.87 / 9.55 | 7.51 / 8.65 | −1.36 / −0.90 |
| **Panel average** | **8.78 / 9.64** | **7.73 / 8.78** | **−1.06 / −0.86** |

The stricter judges caught problems the others had missed. Red neon washed out towards white, a hidden contrast adjustment made the hallway too dark, and the safety wire in the door glass was thinner than a pixel. Read the [full calibration study](docs/reports/r8_3family_calibration.md).

People looked at it too. Human review after R4 and R9 caught things the averages hid, such as surfaces that were too smooth to be real. Those notes are in [docs/reports/r9_human_eye_and_systemic_audit.md](docs/reports/r9_human_eye_and_systemic_audit.md).

### Where the time goes

Rendering was a small part of a round for most of the project. Most of the time went on the builder thinking and editing code.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/round_time-dark.svg">
  <img src="docs/diagrams/round_time-light.svg" alt="Bar showing the share of time in a typical round: builder reasoning and edits 63%, test and audit reruns 20%, blind judge panel 13%, GPU rendering 4%" width="880">
</picture>

The chart covers R5 to R10. Since then, the scenes have grown more detailed. The build now checks the whole walk while the ten stills render.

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
opus_build/render/final.sh r25 --cpu

# Build, render ten 1080p stills, grade them and run every check
opus_build/render/final.sh r25 --fast

# Everything above, plus all 1,800 frames and the motion checks
opus_build/render/final.sh r25 --gate
```

Output goes to `opus_build/stills/r25/`. A second run reuses whatever is still up to date.

To build the soundtrack from a round's camera timeline (after `scripts/fetch_assets.py` downloads the 36 field recordings into `audio/cc0_library/`):

```bash
python3 audio/build_noir_audio.py \
  --timeline docs/rounds/opus-r25/camera_timeline.json \
  --out audio/mix_noir_opus_r25.wav
```

The approved voiceover is the ElevenLabs “Stern 2” reading. The voice reference stays local in `audio/voice_reference/`. By default, the soundtrack builder uses Qwen3-TTS on your machine. Use `--vo-engine kokoro` for a lighter option. The [recording credits](audio/cc0_library/SOURCES_LICENSE.json) list the sources of all 36 street sounds.

## Start your own project

Open a new thread in your project folder and give the [`visual-project-kickoff` skill](.agents/skills/visual-project-kickoff/SKILL.md) this prompt.

```text
Use the visual-project-kickoff skill to kick off a new Blender POV project for <your 1–2 sentence idea>.
```

In four short rounds of questions, you choose the look, the shots and the rules. The skill writes the project contract and scene layout files from your answers.

GPT-6.3-Astra generates a contact sheet of reference images and pauses once for you to approve and lock it. The [`visual-hill-climb` skill](.agents/skills/visual-hill-climb/SKILL.md) then takes over to build and judge the scene round by round.

## Repository layout

```text
opus_build/       The current build
  core/           Shared data, camera and walking motion, materials, asset fetching, build hashing
  modules/        One builder per part of the scene: the flat, the road, shops, taxis, people, rain
  render/         final.sh and the build, assemble and render stages
  post/           Colour grading
  checks/         The audit, the collision sweep, photometric gates, crops, motion checks
audio/            Soundtrack builder and the list of sound sources
.agents/skills/
  visual-project-kickoff/   How to start a new project
  visual-hill-climb/        How the judges review each round
fidelity/         Project locks, 10-shot Region Atlas (pairs.json) and round ledger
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
- [Expand the glossary](docs/GLOSSARY.md) with new vocabulary from production discussions, reviews and later rounds.
- [docs/reports/](docs/reports/): the calibration study, the human review, and the plan that shaped R12 onward
- [Pull requests #1 to #65](https://github.com/sabrehagen/hong-kong-film-noir/pulls?q=is%3Apr) include the round scorecards and screenshots.

Each new round is archived the same way, with [`scripts/create_round_pr.sh`](scripts/create_round_pr.sh). The figures on this page are drawn by [`scripts/generate_diagrams.py`](scripts/generate_diagrams.py) and the animations by [`scripts/generate_progression_gif.py`](scripts/generate_progression_gif.py).

## Credits

- The single-take first-person idea is from [RezAIT00/agent-demos](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov).
- Textures and models are CC0 from [Poly Haven](https://polyhaven.com), [ambientCG](https://ambientcg.com), [MakeHuman](http://www.makehumancommunity.org) and the [Cleveland Museum of Art](https://www.clevelandart.org/open-access). The exact files are pinned in [`opus_build/core/assets.lock.json`](opus_build/core/assets.lock.json).
- Walking camera shake is from the CC0 Camera Shakify data, and the display transform comparison uses [OpenDRT](https://github.com/jedypod/open-display-transform).
- The reference images were generated with GPT-6.3-Astra.
