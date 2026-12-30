# Hong Kong Film Noir

A 60-second first-person film of a rainy night in Mong Kok, built entirely from Python scripts and rendered in Blender Cycles. There is no camera footage, no AI video model, and nothing was edited by hand in the Blender interface.

<img src="docs/rounds/opus-r21/f0540_dev.jpg" alt="A wet Mong Kok street at night seen from the permanent doorway of apartment 408: a red taxi with wheel-arch wrap-around bumpers and a photorealistic seated driver gripping the steering wheel, a red and emerald-green neon seafood restaurant sign, lit dispensary shelves, hawker stalls and people in wet translucent rain capes" width="880">

<sub>Frame 540 of 1,800 from the latest round (Opus-R21, <code>d089e55</code>, Blender 5.3.1 — audit clean: 99/99 checks, 24/24 gates, 0 flown set pieces / 2,408 static architecture objects, <code>--fast</code> owner-directed; last 1,800-frame motion proof @ R20 <code>056b98e</code>, 0 P0s across all 3 labs), looking out from the permanent single-door entrance of apartment 408.</sub>

A private detective gets up from his armchair in an old Kowloon flat, walks down the hall and opens the door onto a wet neon street full of red taxis, hawker stalls and umbrellas. He looks down at his boots, up at the signs, and goes back inside. It is one unbroken shot through his eyes.

The project is also an experiment in how far AI models can push a 3D scene when they work in a loop. One model writes the code, three others judge the renders, and what they find becomes the brief for the next round. The current codebase has been through 22 rounds so far, R0 to R21.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scorecard_r21-dark.png">
  <img src="docs/diagrams/scorecard_r21-light.png" alt="Opus-R21 calibrated 3-family judge scorecard: 9.10 visual (+0.00 vs R20; new all-time Exterior high of 9.15 with all 6/6 exterior shots improved and Shot 03 at 9.26 all-time high; Interior #408 9.02 with 9/10 shots >= 9.00), 9.59 technical (−0.01, PASS >= 9.50), unanimous 3/3 Hero Taxi Driver lookdev sign-off at 9.43 folded in, 99/99 automated audit checks (2,408 static architecture objects, 0 flown set pieces, 0 P0s across all 3 labs, 9/9 locks PASS), 24/24 photometric gates, 387/400 materials, R8 to R21 trajectory, and per-shot breakdown across all 10 shots" width="840">
</picture>

**Jump to:** [Watch it](#watch-it) · [What it is](#what-it-is) · [How it got better](#how-it-got-better) · [How it works](#how-it-works) · [How a round is judged](#how-a-round-is-judged) · [Run it yourself](#run-it-yourself) · [More detail](#more-detail)

## Watch it

[Open the interactive production archive](https://jacksondelahunt.com/hong-kong-film-noir/) to compare the ten hero references with successive renders, hear the voice auditions and watch the motion proofs. The [archive media release](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.12-production-archive) and [local setup guide](web/README.md) let you run the same collection offline.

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

The latest full 1,800-frame Cycles motion proof ([`v0.11-opus-r20-motion-gate`](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.11-opus-r20-motion-gate)) was rendered at 480p30 on `Opus-R20` commit `056b98e` (prior to `9b30914`'s taxi bumper update), catching `322/322` (`100%`) synthetic `+3%` blink injections with `1.583%` max global flicker (`< 1.8%`) and `4/4` exterior beats passing. Standard hill-climbing rounds run `--fast` on ten native 1080p stills until both panel means reach `9.50` for final release-candidate verification. Every release is listed in [docs/HISTORY.md](docs/HISTORY.md#video-releases).

## What it is

- **The film:** 60 seconds, 1,800 frames at 30 fps, 1920×1080, with a stereo street soundscape and a detective voiceover.
- **The renderer:** Blender 5.3.1 Cycles on two RTX 4090s. Rounds before R11 used Blender 5.2.6 LTS.
- **The code:** 54 Python files and 4 shell scripts, about 18,500 lines, all in [`opus_build/`](opus_build/). The soundtrack builder is one more file in [`audio/`](audio/).
- **The scene at R21:** 3,335 objects (`2,408` static architecture objects, `0` flown set pieces), 387 materials, 62 lights (`6` diffuse-only), 129 pedestrians, 47 vehicles and 35 umbrellas.
- **The assets:** CC0 scans and models from Poly Haven, ambientCG, MakeHuman and the Cleveland Museum of Art, downloaded by a script and pinned by checksum.

The idea comes from the [`backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) prompt in RezAIT00's agent-demos, which walks a man through his own house and garden. This is the same single-take idea moved to Hong Kong at night.

### The rules

Every round has to keep four things true. The original team contract is in [CONTRACT.md](CONTRACT.md).

1. **First person only.** Every frame is seen through the one `EYE` camera, with a natural walking gait, eye-led head turns and twelve blinks.
2. **No hands.** Hands, wrists, sleeves and the door handle never appear, including in reflections. Knees and boots do.
3. **The seafood sign stays put.** The 海鮮酒家 / JENEY LOBSTER SEAFOOD neon hangs upright and unclipped on one side of the street, with a solid steel back.
4. **References are a benchmark, not a tracing.** The reference images set the bar for realism. The build is not meant to copy them pixel for pixel.

## How it got better

Each round is rendered from the same camera positions, so the rounds can be stacked into a flipbook. This is the doorway shot from R0 to R21:

<img src="docs/diagrams/evolution_01_doorway_reveal.gif" alt="Animation stepping through the doorway shot from round R0 to round R21" width="880">

And the street corridor and hawker stalls shot from R0 to R21:

<img src="docs/diagrams/evolution_05_street_corridor.gif" alt="Animation stepping through the street corridor and hawker stalls shot from round R0 to round R21" width="880">

| `Opus-R21` Exterior Contact Sheet (6 Hero Shots — New `9.15` High) | `Opus-R21` Apartment `#408` Interior Contact Sheet (4 Hero Shots) |
| :---: | :---: |
| <img src="docs/rounds/opus-r21/contact_sheet.jpg" alt="Opus-R21 exterior contact sheet showing six 1080p Mong Kok shots" width="430"> | <img src="docs/rounds/opus-r21/interior_contact_sheet.jpg" alt="Opus-R21 interior contact sheet showing four 1080p Apartment 408 shots" width="430"> |

More animations, reference-against-build comparisons and 1:1 crops are in the [gallery](docs/GALLERY.md).

Every round is scored out of 10 on two things: how real the frames look, and how sound the Blender build underneath them is.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/scores-dark.svg">
  <img src="docs/diagrams/scores-light.svg" alt="Line chart of visual and technical scores by round. Both rise until R8, drop when the same build is re-scored by stricter judges, then climb to 9.10 visual (new 9.15 exterior high) and 9.59 technical at R21. The release gate is 9.50." width="880">
</picture>

The drop in the middle is not a worse build. After R8 the same commit was scored again by the same three model families running at their highest reasoning setting, and they were much harder on it. See [the judging section](#how-a-round-is-judged). The dip at R4 has a similar cause: that round introduced a stricter rubric that caps a shot's score by how it holds up at 100% zoom.

As of **Opus-R21** (`d089e55`, Blender `5.3.1 6dba84d904e6`, `--fast` owner-directed, **`AUDIT CLEAN: 99/99 checks, 24/24 photometric gates`**, **`0` flown set pieces / `2,408` static architecture objects** verified across `1,800` frames, **`387/400` materials**, **`3,335` objects**, **`62` lights / `6` diffuse-only**, **`exposure_metered_on = CPU`**, **`0` undeclared blast tiles**, **`driver_hands_on_wheel = 2`**), **all 6 of 6 exterior shots improved to a new all-time Exterior mean high of `9.15`** (`+0.03` vs R20 `9.12`) — led by **Shot 03 at `9.26` (`+0.05`, new all-time high shot)**, **Shot 05 at `9.20` (`+0.05`, `f1150_hot = 32.2% / 16` vs Gold `31.1% / 16`)**, **Shot 01 at `9.19` (`+0.05`)**, and a **unanimous `3–0` blind A/B sweep on Shot 04 (`9.15`)** — while **Combined Visual held at `9.10`** (`9.101`, `+0.00` vs R20 `9.10`, `9/10` shots `≥ 9.00`, HOLD — `--fast` for R22) and **Axis B Technical cleared the `≥ 9.50` bar at `9.59`** (`−0.01` vs R20 `9.60`, with the sole remaining dip from a 45-vs-70 footstep fallback mismatch in `audio/build_noir_audio.py`). Prior to fold-in, the dedicated **Hero Taxi Driver Lookdev Pass 2** earned a unanimous **3-for-3 `SIGN-OFF FOR OPUS-R21 FOLD-IN` at `9.43 / 10`** (`0.8 W` cabin: Astra `9.56`, Opus `9.10`, Neon `9.64`; `0 P0 / 0 P1`) with ten-and-two steering-wheel grip, rooted native Hair Curves (`7.4 mm`), and realistic cloth/skin shading, joined by Cut 7 continuous walking kinematics + relaxed splayed seated POV knees, Reebok ZigTech hourglass-last chunky-lug boots (`Shot 02` `+0.04` to `9.10`), `TX3` double-pass traffic & clumped alley crowds, deeper gooseneck skirt + stepped architrave + `THRESH` puddles (`Shot 06` `+0.03` to `9.03`), and connected hand-brushed plum-bough wallpaper with `trim_edge` corner grime. **Interior `#408` scored `9.02`** (`−0.03` vs R20 `9.05`, with `i02` `9.09`, `i04` `9.01`, `i01` `9.00`, and `i03` `8.99`), isolating the remaining non-motion R22 interior recovery targets (`i04` grade timing, calmer wallpaper ground/seams, and `i03` axial door & `foyer_tile` sharpness) while preserving Cut 7's locked cinema motion blur (Lock #9) and the 6/6 exterior breakthrough.

| Blind Judge (Calibrated Top Tier) | Visual (`Δ` vs R20) | Technical (`Δ` vs R20) | Strict VHC · Findings |
| :--- | :---: | :---: | :---: |
| **Judge #1 (`GPT-6.3-Astra high`)** | **9.27** (`9.270`, `+0.04`) | **9.46** (`−0.03`) | `7.83` · `0 P0 / 18 P1 / 11 P2` |
| **Judge #2 (`Claude Opus 5.6 XHigh`)** | **8.79** (`8.787`, `+0.01`) | **9.47** (`−0.01`) | `8.02` · `0 P0 / 18 P1 / 27 P2` |
| **Judge #3 (`Gemini Neon XHigh`)** | **9.25** (`9.245`, `−0.03`) | **9.83** (`−0.01`) | `8.36` · `0 P0 / 24 P1 / 22 P2` |
| **3-Family Panel Mean** | **9.10 (`+0.00`; Ext `9.15`↑)** | **9.59 (`−0.01`, PASS)** | **`8.07` · `0/0/0 P0` · 9/9 Locks** |

<sub><strong>Per-shot 3-judge means (R21 — 6/6 exterior shots improved to new 9.15 high, 9/10 shots ≥ 9.00):</strong> Shot 03 (Overhead Neon Canopy) 9.26 (+0.05, new all-time high shot) · Shot 05 (Street Corridor &amp; Hawker Stalls) 9.20 (+0.05) · Shot 01 (Doorway Reveal) 9.19 (+0.05) · Shot 04 (Street Panorama) 9.15 (+0.01, 3–0 A/B sweep) · Shot 02 (Pavement &amp; Boots Look-Down) 9.10 (+0.04) · i02 (Apartment #408 Kitchenette) 9.09 (−0.03) · Shot 06 (Apartment #408 Lookback) 9.03 (+0.03) · i04 (Apartment #408 Doorway Threshold) 9.01 (−0.07) · i01 (Apartment #408 Living Room) 9.00 (−0.01) · i03 (Apartment #408 Hallway) 8.99 (−0.03). <strong>Hero Taxi Driver Lookdev Pass 2 (pre-fold-in):</strong> unanimous 3/3 sign-off at 9.43 (Astra 9.56, Opus 9.10, Neon 9.64; 0 P0 / 0 P1).</sub>

## How it works

One command, [`opus_build/render/final.sh`](opus_build/render/final.sh), runs the whole build.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/pipeline-dark.svg">
  <img src="docs/diagrams/pipeline-light.svg" alt="Flow diagram of the six build stages: paint the artwork, build the libraries, assemble the master scene, render on the GPUs while auditing on the CPUs, grade and report, mix the soundtrack" width="880">
</picture>

A few decisions shape everything else:

- **The scene is split into libraries.** Materials (`387/400`) live in one `.blend` file and each part of the street (the permanent static `#408` flat with `0` flown set pieces across `2,408` static architecture objects, the road, the far shops, the taxis, the people, the rain) lives in its own. Twelve headless Blender workers (`BUILD_WORKERS=12`) build them concurrently, and the master scene just links them together (`5.80 s`).
- **Metering and audit run alongside the GPU render.** While the GPUs render ten hero stills (`768 spp` indoors / `256 spp` exteriors, using a hybrid tiled `.tx` texture cache with `policy_digest()` provenance across every still) and the sign-rear proof, the CPUs run overlapped exposure metering (`exposure_metered_on = CPU`, 1s early-abort watch + `render/shoot.py` hashed in `manifest.metering()` + trap cleanup) and 99 checks (including hardened Lock #8 `flown()` verification across all `2,408` static architecture objects, driver hair/wheel-grip provenance, and `patches.py` `cos > 0.06` grazing relief coverage) with a 24-slice (`AUDIT_WORKERS=24`) collision sweep across all 1,800 frames: no flown set pieces, no faked ambient occlusion, no overlapping faces, no stray `.tx` copies of whole-read scans, no cars or pedestrians passing through each other, no hands in view.
- **Pictures are checked with numbers too.** 24 pinned photometric gates compare measured values in the renders, such as how red the neon is (owner-approved crimson g/r ceiling `[0.27, 0.36]`, measured `0.3057` across `36,477` px), how much the wet road reflects (`road 540 = 16.28`), and real-street frosted door-glass refraction (`door glass 90/76/25.94/84`, `hall glass 116/69/19.29`), against the reference images, alongside `presharp_micro.json` honest pre-sharpen texture telemetry and `4:4:4` chroma-full JPEGs.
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

The builder is Claude Opus 5.6. The judges are GPT-6.3-Astra, Claude Opus 5.6 and Gemini Neon — running at their top calibrated tiers (`high`/`XHigh`). Each judge works read-only and never sees the others' scores. The panel scores two axes using all ten full-resolution stills, 1:1 crops beside the references, measurements and source code.

- **Visual:** would this pass for a photograph when you zoom in to 100%?
- **Technical:** is the Blender scene built honestly, with no shortcuts that would fall apart in motion?

A round can be released only when both averages reach 9.50 and a full 1,800-frame render then passes the motion checks.

### How visual-hill-climb works

The panel has used `visual-hill-climb` since R17. The skill is versioned in [`.agents/skills/visual-hill-climb/SKILL.md`](.agents/skills/visual-hill-climb/SKILL.md). [`AGENTS.md`](AGENTS.md) points agents there, and Claude Code finds it automatically through the `.claude/skills/visual-hill-climb` symlink.

- **Two independent blind reviews.** Lens F checks form, construction and real-world plausibility without telemetry or code. Judges first look at the render alone, then open the references and record what they saw for each required part and join (`F1–F12`). An uninspected required part leaves the shot `provisional`. Lens P uses photometry and code to trace problems with lighting, colour, material response and micro-texture. Matching the taxi's red paint can't tell you whether its bumper fits.
- **Which reference wins?** The owner's references take priority, followed by real-world photos and plans for geometry, joins and mounting. The Gold stills set composition, lighting, colour and mood.
- **Before a full render.** The Hero Asset Gate uses sheets showing each isolated model from several angles, in neutral clay and under raking light. It caches sign-off by asset, geometry digest and reference digest. The builder lists what must stay unchanged (`preserve[]`) and checks sibling panels and newly exposed surfaces. A fresh Lens F reviewer checks the before and after views at the Preview Gate.
- **Adversarial cross-review.** From R18 to R21 the panel expanded cross-review until each model family reviewed the other two. Reviewers look for omissions before reading a peer's report, then try to disprove each finding. The pixels overrule the code. Even P2 structural defects on hero assets stay open until resolved.
- **Blind A/B.** Judges compare successive rounds in both orders, with round IDs and EXIF removed and identical file timestamps (`mtime`). They score reference agreement and object plausibility separately.

Five [Python scripts](.agents/skills/visual-hill-climb/scripts/) run deterministic checks with OpenCV and NumPy. `fidelity_pack.py` separates clean plates and matched-scale whole-object crops in `form/` from the telemetry. `structure_probe.py` checks proportions and clearances, `pattern_probe.py` measures repeats and `validate_findings.py` checks judge reports. `compare_rounds.py` fails closed by default if the change plan is missing or names an unknown region. The film's [nine locks](fidelity/locks.md), [10-shot Region Atlas](fidelity/pairs.json) and [round ledger](fidelity/ledger.jsonl) live in `fidelity/`.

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

That split is from rounds R5 to R10. Since R12 the stills are rendered with more samples (`768 spp` indoors / `256 spp` exteriors) and heavier geometry; with overlapped CPU metering (hardened with a 1s early-abort watch in R19), a 12-worker build pool and a 24-slice audit sweep (`121.6 s` sweep & `5.80 s` assemble in R21; `24m 43s` full `--fast` benchmark at R18), GPU rendering stays tightly overlapped with CPU verification.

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
opus_build/render/final.sh r21 --cpu

# Build, render ten 1080p stills, grade them and run every check
opus_build/render/final.sh r21 --fast

# Everything above, plus all 1,800 frames and the motion checks
opus_build/render/final.sh r21 --gate
```

Output goes to `opus_build/stills/r21/`. A second run reuses whatever is still up to date.

To build the soundtrack from a round's camera timeline (after `scripts/fetch_assets.py` downloads the 36 field recordings into `audio/cc0_library/`):

```bash
python3 audio/build_noir_audio.py \
  --timeline docs/rounds/opus-r21/camera_timeline.json \
  --out audio/mix_noir_opus_r21.wav
```

The approved voiceover is the ElevenLabs "Stern 2" read. [`audio/voice_reference/`](audio/voice_reference/README.md) has the target voice, how to match it for new dialogue, and the mix command. Without those options the builder's default voice is Qwen3-TTS running locally (`NOIR_AUDIO_CACHE` / `QWEN_PY` / `QWEN_VO_DIR` env overrides; pass `--vo-engine kokoro` for the lighter fallback voice). The 36 street recordings are downloaded on demand by `scripts/fetch_assets.py` from their public-domain sources in [`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json).

## Repository layout

```text
opus_build/       The current build
  core/           Shared data, camera and walking motion, materials, asset fetching, build hashing
  modules/        One builder per part of the scene: the flat, the road, shops, taxis, people, rain
  render/         final.sh and the build, assemble and render stages
  post/           Colour grading
  checks/         The audit, the collision sweep, photometric gates, crops, motion checks
audio/            Soundtrack builder and the list of sound sources
.agents/skills/visual-hill-climb/   Judging skill, reference guides and verification scripts
.claude/skills/visual-hill-climb    Symlink to the same skill for Claude Code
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
- [Pull requests #1 to #38](https://github.com/sabrehagen/hong-kong-film-noir/pulls?q=is%3Apr): one per round, with its scorecard and screenshots

Each new round is archived the same way, with [`scripts/create_round_pr.sh`](scripts/create_round_pr.sh). The figures on this page are drawn by [`scripts/generate_diagrams.py`](scripts/generate_diagrams.py) and the animations by [`scripts/generate_progression_gif.py`](scripts/generate_progression_gif.py).

## Credits

- The single-take first-person idea is from [RezAIT00/agent-demos](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov).
- Textures and models are CC0 from [Poly Haven](https://polyhaven.com), [ambientCG](https://ambientcg.com), [MakeHuman](http://www.makehumancommunity.org) and the [Cleveland Museum of Art](https://www.clevelandart.org/open-access). The exact files are pinned in [`opus_build/core/assets.lock.json`](opus_build/core/assets.lock.json).
- Walking camera shake is from the CC0 Camera Shakify data, and the display transform comparison uses [OpenDRT](https://github.com/jedypod/open-display-transform).
- The reference images were generated with GPT-6.3-Astra.
