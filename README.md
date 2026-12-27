# Hong Kong Film Noir — Deterministic Blender 5.3.1 POV Film & Multi-Model Hill Climbing

An unbroken **60-second (`1,800 frames`, `30 fps`, `1920×1080`) first-person POV film** built **100% programmatically in Python for Blender 5.3.1 Cycles** *(historical `Neon R9.5–R12` and `Opus-R0`–`Opus-R10` rounds ran on Blender 5.2.6 LTS; starting with `Opus-R11`, the active production pipeline runs natively on **Blender 5.3.1 `6dba84d904e6`**, unlocking Cycles Glass Dispersion, Rough Anisotropic Glass, Adaptive Micropolygon Displacement, and the Compositor Effects Stack)* — following a private detective leaving a dimly lit Oriental heritage Kowloon apartment (`#408`) at night, stepping out into a rain-drenched Mong Kok neon street bustling with Crown Comfort taxis, hawker stalls, and umbrella crowds, and walking back indoors.

Every stage of this project — from the original [`backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) adaptation and `GPT-6.3-Astra` Gold References through 12 rounds of the Neon track, a clean-sheet rebuild by `Claude Opus 5.6 (xhigh)`, a **3-family reasoning-tier judge calibration study**, human-eye & whole-scene systemic audits, Qwen3-TTS spatial Film Noir audio, `Opus-R11` native on Blender 5.3.1, `Opus-R12` (displaced 4K wet asphalt, Mantaflow steam, fitted CC0 people), `Opus-R13` (watertight broken-brick `HOME_spall`, taxi drivers, dark oxblood `#408` lacquer + lace), and `Opus-R14` (slim weathered green neon, wet lettering + 3D drops/runs, rolled Dispersion/Anisotropic door glass, `RasterizePoints` tyre mist, `.tx` cache, `99/99` checks & `22/22` photometric gates) — is archived chronologically as inspectable Pull Requests (**PR #1 → PR #25**, continuing with auto-merged PRs for `Opus-R15+` and tagged GitHub Releases for rendered H.264 videos).

---

## Hill-Climb Evolution — Locked Camera, Round by Round

Same camera framing across each hill-climbing round (`Opus-R0` → `Opus-R14`), generated via [`scripts/generate_progression_gif.py`](scripts/generate_progression_gif.py):

<p align="center">
  <img src="docs/diagrams/evolution_01_doorway_reveal.gif" alt="Shot 01 (Doorway Reveal) Evolution Opus-R0 to Opus-R14" width="880" />
</p>

| **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `R14`) | **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `R14`) |
| :---: | :---: |
| ![Shot 03 Overhead Neon Canopy Evolution](docs/diagrams/evolution_03_overhead_canopy.gif) | ![Shot 05 Street Corridor Evolution](docs/diagrams/evolution_05_street_corridor.gif) |

| **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `R14`) | **i01 (Apartment #408 Living Room)** (`Opus-R4` → `R14`) |
| :---: | :---: |
| ![Shot 02 Pavement and Boots Evolution](docs/diagrams/evolution_02_pavement_boots.gif) | ![i01 Apartment 408 Living Room Evolution](docs/diagrams/evolution_i01_living_room.gif) |

---

## Rendered H.264 Videos ([GitHub Releases](https://github.com/sabrehagen/hong-kong-film-noir/releases))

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

## Visual Showcase — Gold References vs. Latest Build (`Opus-R14`, Blender 5.3.1)

### Exterior Mong Kok Street (6 Hero Shots)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R14`, Blender 5.3.1, `1920×1080`) |
| :---: | :---: |
| ![Exterior Gold Reference](docs/references/hk_v2/contact_sheet.jpg) | ![Opus-R14 Exterior Contact Sheet](docs/rounds/opus-r14/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R14`, Blender 5.3.1, `1920×1080`) |
| :---: | :---: |
| ![Interior Gold Reference](docs/references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R14 Interior Contact Sheet](docs/rounds/opus-r14/interior_contact_sheet.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R14` Right)
![Opus-R14 1:1 Surface Realism Crops](docs/rounds/opus-r14/surface_crops_1to1.jpg)

### Optics & Motion Benchmarks (`Opus-R14` Glare/Grain A/B & `Opus-R10` 6s Walking Stride + `OpenDRT` A/B)
| `Opus-R14` Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) | 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) |
| :---: | :---: |
| ![Opus-R14 Optics A/B](docs/rounds/opus-r14/ab_optics_glare_grain.jpg) | ![6s Walking Stride Strip](docs/rounds/opus-r10/walk_stride_strip.jpg) |

| `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` | `Opus-R14` Rear Neon Corroded Steel Proof |
| :---: | :---: |
| ![OpenDRT vs AgX A/B](docs/rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) | ![Opus-R14 Rear Neon Steel Proof](docs/rounds/opus-r14/proof_seafood_rear.jpg) |

---

## 1. Origin, Concept & Film Rules

Inspired by [`RezAIT00/agent-demos/prompts/backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov), we set out to recreate the entire single-take first-person POV concept locally in **Blender Cycles** *(started on Blender 5.2.6 LTS and upgraded to **Blender 5.3.1** for active production)* — transformed into a rain-soaked nighttime **Hong Kong Film Noir** walk:

- **Format:** Unbroken 60.0-second single-camera shot (`1,800 frames`, `30 fps`, `1920×1080`, `48 kHz` stereo spatial soundscape + Film Noir private-detective voiceover).
- **Hard Continuity Rules ([CONTRACT.md](CONTRACT.md)):**
  1. **First-Person Only:** Every frame (`1..1800`) is filmed strictly through the `EYE` camera with natural vestibulo-ocular stabilized walking gait, gaze-led saccadic turns, seated knees on opening (`f1–f220`), planted zero-slide look-down boots (`0.000 mm` slide over `f678–f813`), and 11 natural + 1 slow closing physiological eye blinks (kept open on all 10 hero frames).
  2. **Zero Hands in Frame:** Hands, wrists, forearms, sleeves, and the turning door handle are strictly excluded from all 1,800 frames (and reflections), verified geometrically across the entire timeline.
  3. **Locked Easter Egg (`海鮮酒家 / JENEY LOBSTER SEAFOOD`):** Plumb vertical (`up.z = 1.0`), 100% unclipped (`533/533` rays clear in Shots `01`, `03`, `04`, and `i04`), mounted on one side of the street only, backed by an opaque corroded dark-steel rear casing (verified visually every round via `proof_seafood_rear.jpg`), with distinct `金龍酒家 / GOLDEN DRAGON` signage down the corridor in Shot `05`.
  4. **Gold References Are Stylistic & Photorealism Benchmarks:** Used to ground wet-surface optics, micro-texture, lighting, and Hong Kong vernacular craft — not as rigid pixel-clone cutouts.

---

## 2. Gold Reference Generation (`GPT-6.3-Astra`)

Before writing scene geometry, we generated and iteratively critiqued photorealistic visual reference suites using `GPT-6.3-Astra`'s built-in image generation:

1. **Initial Generic Night Neon (`references/approved`, Dec 23):** 6 `1672×941` PNGs establishing the apartment → neon street narrative (`v1 → v2`, reviewed to `9.5/10`).
2. **Downtown Hong Kong Pivot (`docs/references/hk_v1/`, Dec 23):** Following user critique that generic cyberpunk lacked authenticity, `GPT-6.3-Astra (high)` generated 6 Hong Kong street references + reconstruction notes (`BLENDER_NOTES.md`), driving 7 hill-climbing rounds (`4.9 → 7.8 / 10`).
3. **Locked Exterior Gold Suite — Busy Mong Kok (`docs/references/hk_v2/`, Dec 24):** Incorporating user feedback on authentic `200×100 mm` Hong Kong Eco-Pavers, `渠務署 DSD` drains, dark utility cargo trousers & trail boots, **Toyota Crown Comfort YXS10** taxis with chrome fender mirrors, and bustling steaming hawker stalls with wet-poncho crowds (`6 × 1664×936` PNGs + `2400×900` contact sheet + `BLENDER_NOTES.md` + `PROMPTS.md`).
4. **Locked Oriental Heritage `#408` Interior Gold Suite (`docs/references/hk_interior_v1/`, Dec 25):** `GPT-6.3-Astra (medium)` generated 4 cohesive `1664×936` interior views (seated living room, kitchenette, entrance hallway, doorway threshold) featuring aged ivory plum-blossom (`梅花`) wallpaper, `900 mm` lacquered rosewood wainscoting, stepped Chinese lattice fretwork, herringbone teak flooring, octagonal foyer tiles, scalloped brass sconces, red-and-gold `福` plaque, and a chipped bottle-green frosted diamond-wire door seamlessly aligned into exterior Shot `01`.

---

## 3. Engineering Architecture & Build Flow (`opus_build/`)

After a 12-round Neon track (`v2-R1` → `v2-R12`) established modern Blender 5.2.6 engineering practices (slashing `20,990 → 2,327` objects via Geometry Nodes, Zstd compression, and `0` raytraced shader AO), we ran a clean-sheet benchmark where **`Claude Opus 5.6 (xhigh)`** built a fresh modular generator under [`opus_build/`](opus_build/) from scratch. After 2 hill-climb rounds (`Opus-R2`), the clean-sheet architecture beat 12-round Neon **unanimously 3–0** (`7.94` vs `7.39` Visual; `9.43` vs `9.25` Technical) and became the sole production codebase (**54 Python modules + 4 Bash orchestrators = 15,560 LOC**, plus **760 LOC** in [`audio/build_noir_audio.py`](audio/build_noir_audio.py)).

### Diagram 1 — Deterministic 6-Layer Python-to-Film Build & Render Pipeline

Every build runs headlessly through [`opus_build/render/final.sh`](opus_build/render/final.sh) with zero manual Blender GUI state. Once `publish/master.blend` is assembled, GPU rendering, exposure pre-metering, sign-rear proof, and the 1,800-frame CPU BVH collision audit all execute **concurrently** *(diagrams are rendered deterministically to 2200px HiDPI PNGs by [`scripts/generate_diagrams.py`](scripts/generate_diagrams.py) for guaranteed crisp display on GitHub Mobile, Desktop, Light Mode, and Dark Mode)*:

![Deterministic 6-Layer Python-to-Film Engineering Pipeline](docs/diagrams/engineering_pipeline.png)

<details>
<summary>View copyable Mermaid source (Diagram 1)</summary>

```text
flowchart TB
    subgraph L1["Layer 1: Shared Contracts, Pure-NumPy Kinematics & 2D Art (Host Python)"]
        direction LR
        C_SPEC["core/world.py · core/paths.py · core/signs_data.py · core/vendor.py"]
        C_KIN["core/gait.py · core/drive.py · core/geo.py · core/kit.py · core/nt.py"]
        C_ASSET["core/heads.py · core/cloth.py · core/plumes.py · core/props.py"]
        C_ART["Stage 0 Parallel 2D Art: core/art.py + core/art_home.py -> assets/tex/*"]
    end

    subgraph L2["Layer 2: Shared PBR Material Library & Physical Light Rig"]
        direction LR
        MATS["core/mats.py (1,907 LOC) -> publish/lib_materials.blend (Zstd)"]
        RIG["core/rig.py (152 LOC) -> EYE Camera, World & max 50 Physical Lights"]
    end

    subgraph L3["Layer 3: Parallel Headless Blender Module Builders (render/build.py, 6 Workers)"]
        direction LR
        M_ARCH["Architecture: home · interior · ground · nearside · farside · distance"]
        M_STREET["Street Craft: canopy · stalls"]
        M_VEH["Subdiv Traffic: vehicles (+ taxi.py, buses.py)"]
        M_LIFE["Cast & Atmosphere: people · body (boots/trousers only) · atmos (OpenVDB)"]
    end

    subgraph L4["Layer 4: Library-Linked Assembly & AST Provenance"]
        direction LR
        ASM["render/assemble.py -> publish/master.blend (12 //mod_*.blend + lib_materials)"]
        MAN["core/manifest.py -> publish/manifest.json (AST Import-Closure SHA-256)"]
    end

    subgraph L5["Layer 5: Dual RTX 4090 Cycles OptiX Rendering & Linear Grading"]
        direction LR
        SHOOT["render/shoot.sh + render/shoot.py (10x 1080p 128 spp Multilayer EXR)"]
        METER["render/meter.sh + meter.py + proof_rear.py + bounce.py (vram.sh queue)"]
        GRADE["post/grade.py (8-way OpenImageIO Linear Grade + Exposure Curve)"]
    end

    subgraph L6["Layer 6: Automated 82-Check QA, Motion Gates & Spatial Noir Audio"]
        direction LR
        AUDIT["checks/audit.py + checks/sweep.py (82 Checks & Stride-1 1800f BVH)"]
        REPORT["checks/report.py + checks/crops.py + checks/motion.py (--gate) + record.py"]
        AUDIO["core/timeline.py -> camera_timeline.json -> audio/build_noir_audio.py (-16 LUFS)"]
    end

    C_SPEC --> C_ART
    C_ART -->|"PNG paint + JSON strokes"| MATS
    C_SPEC --> MATS
    C_KIN --> M_ARCH
    C_KIN --> M_STREET
    C_KIN --> M_VEH
    C_KIN --> M_LIFE
    C_ASSET --> M_ARCH
    C_ASSET --> M_LIFE
    MATS -->|"Linked by name"| M_ARCH
    MATS -->|"Linked by name"| M_STREET
    MATS -->|"Linked by name"| M_VEH
    MATS -->|"Linked by name"| M_LIFE
    M_ARCH -->|"mod_*.blend"| ASM
    M_STREET -->|"mod_*.blend"| ASM
    M_VEH -->|"mod_*.blend"| ASM
    M_LIFE -->|"mod_*.blend"| ASM
    RIG --> ASM
    MAN -.->|"Stale check & fcntl lock"| MATS
    MAN -.->|"Stale check & fcntl lock"| M_ARCH
    MAN -.->|"Library digest"| ASM
    ASM -->|"master.blend (parallel)"| SHOOT
    ASM -->|"master.blend (parallel)"| METER
    ASM -->|"master.blend (parallel)"| AUDIT
    METER -->|"post/exposure.json"| GRADE
    SHOOT -->|"Linear 16-bit EXR"| GRADE
    GRADE -->|"Graded JPGs + Crops"| REPORT
    GRADE -->|"Handshake .ready"| AUDIT
    REPORT -->|"Manifest & EXR stamps"| AUDIT
    C_KIN --> AUDIO
    REPORT --> AUDIO
```

</details>

### Diagram 2 — Multi-Model Hill-Climbing, Blind Tri-Judge & PR Release Loop

No model grades its own work in isolation. Every round runs through automated geometric/pixel verification first, then faces three independent model families running strictly blind at maximum reasoning tier before the next engineering spec is synthesized:

![Multi-Model Hill-Climbing and Calibrated 3-Family Blind Judging Loop](docs/diagrams/hillclimb_judge_loop.png)

<details>
<summary>View copyable Mermaid source (Diagram 2)</summary>

```text
flowchart LR
    GOLD["Gold References (GPT-6.3-Astra): hk_v2 Exterior & hk_interior_v1 #408"] --> SPEC
    HUMAN["Human-Eye Reviews & Whole-Scene Systemic Audits"] --> SPEC
    SCOUT["Open-Source Ecosystem Scout (OpenDRT, Camera Shakify, CC0)"] --> SPEC

    SPEC["Unified Round Engineering Spec"] --> BUILDER["Dedicated Builder: Claude Opus 5.6 (xhigh) edits opus_build/"]
    BUILDER --> FAST["Automated Gate: final.sh --fast (10x 1080p Stills + 1:1 Crops + 82 Checks)"]
    FAST -->|"Audit FAIL"| BUILDER

    FAST -->|"82/82 PASS"| J1["Blind Judge 1: GPT-6.3-Astra (high)"]
    FAST -->|"82/82 PASS"| J2["Blind Judge 2: Claude Opus 5.6 (xhigh)"]
    FAST -->|"82/82 PASS"| J3["Blind Judge 3: Gemini Neon (XHigh)"]

    J1 --> GATE{"Dual-Axis Gate: Visual >= 9.50 AND Tech >= 9.50?"}
    J2 --> GATE
    J3 --> GATE

    GATE -->|"FAIL: Synthesize Ranked Visual + Axis B Deficits"| SPEC
    GATE -->|"PASS"| FULLGATE["Release Verification: final.sh --gate (1,800f Motion & Blink QA)"]
    FULLGATE --> PR["Auto-Merged GitHub PR Artifact (scripts/create_round_pr.sh)"]
```

</details>

### Diagram 3 — Why Linked `.blend` Libraries & AST Provenance Make Iteration 18x Faster

Instead of one monolithic Blender script that rebuilds 100% of the city on every tweak, [`core/manifest.py`](opus_build/core/manifest.py) parses the real Python AST (`ast.parse`) of every stage, hashes transitive project imports plus fonts/textures/vendored CC0 files, and **intentionally stops AST traversal at `core/mats.py`** (because geometry libraries link materials by name rather than baking them in). The result is surgical incremental invalidation:

![Incremental AST-Closure Provenance and Selective Rebuild Matrix](docs/diagrams/ast_cache_matrix.png)

<details>
<summary>View copyable Mermaid source (Diagram 3)</summary>

```text
flowchart TD
    E1["Edit post/grade.py or exposure.json"] --> R1["Skip Build & Cycles Render -> Re-grade Cached EXRs Only (~3s)"]
    E2["Edit core/mats.py or core/art*.py"] --> R2["Rebuild lib_materials.blend + master.blend Only (0 Geometry Modules Rebuilt)"]
    E3["Edit One modules/{name}.py"] --> R3["Rebuild Only mod_{name}.blend (+ AST Importers) + master.blend"]
    E4["Edit SHARED_SRC (world.py, geo.py, kit.py)"] --> R4["Parallel Rebuild of All 12 mod_*.blend via 6 Headless Blender Workers"]

    R2 --> REN["Dual-4090 OptiX Shoot (Stale-Stamped EXR Reuse) + Concurrent 1800f CPU Audit"]
    R3 --> REN
    R4 --> REN
    REN --> OUT["Graded Stills, 1:1 Crops, Photometrics & Recorded Provenance"]
    R1 --> OUT
```

</details>

### Engine Upgrade: Blender 5.2.6 LTS → Blender 5.3.1 (`Opus-R11+`)
Historical tracks (`Neon R9.5–R12` and `Opus-R0`–`Opus-R10`) were built and audited on **Blender 5.2.6 LTS**. Starting with **`Opus-R11`** (`36f5a979`, `83/83` audit clean), the active production pipeline runs natively on **Blender 5.3.1 (`6dba84d904e6`)**, unlocking the full [`Opus-R12` Open-Source Ecosystem Breakout Blueprint](docs/reports/r12_ecosystem_blueprint.md):
- **Cycles Adaptive Micropolygon Displacement, Glass Dispersion & Rough Anisotropic Glass:** True 4K/8K EXR/PNG height displacement on wet asphalt, Eco-Pavers, and timber plus chromatic light refraction through rain-streaked taxi windshields, wet shopfront vitrines, frosted `#408` wired door glass, and scalloped brass wall sconces.
- **Zero-`bpy.ops` Mantaflow OpenVDB Sequences & Improved Thin-Triangle Baking:** Multi-frame turbulent hawker steam and tyre mist plumes plus cleaner tangent-space normal fidelity on weathered facades and channel-letter returns.
- **Native Optical Compositor Effects Stack:** Physically based Spencer `Fog Glow`, built-in `35 mm Portra 400` `Film Grain`, and `.Halation 3.021` alongside `OpenDRT v1.0.0 Umbra`.

### Why the Pipeline Is Engineered This Way
- **Parallel Headless Library Builds (`render/build.py`):** Splitting the scene into `lib_materials.blend` + 12 independent `mod_*.blend` Zstd libraries lets `BUILD_WORKERS=6` headless Blender processes build concurrently (scheduling slowest modules `people`, `canopy`, `atmos`, `nearside`, `farside` first) while keeping `master.blend` assembly down to `~1.3–6.2 s`.
- **18× Faster `--fast` vs. `--gate` Iteration (`Opus-R5+`):** Look-dev rounds run `final.sh --fast` (`~4–9 min` for all 10 `1920×1080 @ 128–256 spp` stills, sign-rear proof, bounce proof, parallel OIIO grading, 1:1 native-grid crops, and concurrent 1,800-frame CPU BVH audit), reserving full 1,800-frame `854×480` motion-clip rendering (`~66 min`) for `--gate` release candidates.
- **Deterministic AST-Closure Provenance (`core/manifest.py`):** Every `.blend` library, EXR frame stamp, and round scorecard is bound by SHA-256 digests under `fcntl` file locks — preventing silent stale-cache reuse even when a helper module like `modules/taxi.py` or `modules/home.py` is imported by another builder.
- **Zero-GUI Reproducibility & 99-Check Architectural Hygiene (`checks/audit.py`):** Every mesh, shader, procedural sign, fitted garment, Hair Curves scalp, Mantaflow OpenVDB sequence, `RasterizePoints` tyre mist, cloth drape, gait curve, and vehicle trajectory lives in git-tracked Python. `audit.py` enforces `99/99` checks plus `22/22` automated photometric gates: zero raytraced `ShaderNodeAmbientOcclusion`, zero `ShaderNodeLightPath` tricks, zero drivers, zero coincident Z-fighting faces, deceleration-only brake lamp physics, `<= 6` diffuse-only fills, locked CC0 asset hashes (`core/assets.lock.json`), SHA-256 `.tx` texture cache parity (`core/texcache.py`), end-to-end OIIO decode of every texture, `core/patches.py` EXR pass-index & depth rendered-coverage verification on all 5 Cycles micropolygon relief sheets, `< 0.12` stop dual-endpoint light continuity (`bounce.py`), and `0` collisions across all 1,800 frames (`checks/sweep.py`).

### Complete Python & Orchestrator Architecture Reference (`55` Python Files + `4` Bash Scripts, `16,320 LOC`)

#### 1. Core Contracts, Kinematics, Art & Libraries (`opus_build/core/` — 25 files, `6,763 LOC`)
| File | LOC | Inputs -> Outputs | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`core/world.py`](opus_build/core/world.py) | 338 | Pure data (no `bpy`) -> Coordinate contract | Single source of truth for street geometry, `#408` footprint, shot frame indices (`1..1800`), curb/lane coordinates, and resolution (`1920×1080 @ 30 fps`). |
| [`core/paths.py`](opus_build/core/paths.py) | 15 | Filesystem roots -> Constants | Confines all generated outputs strictly inside `opus_build/` (`publish/`, `assets/tex/`, `stills/`). |
| [`core/signs_data.py`](opus_build/core/signs_data.py) | 139 | Pure data -> Sign specs | Declarative registry of every readable exterior sign, lightbox, printed card, and neon tube (`海鮮酒家 / JENEY LOBSTER SEAFOOD`, `金龍酒家`, `永興大押`, shops). |
| [`core/vendor.py`](opus_build/core/vendor.py) | 37 | Vendored CC0 directories -> File list | Inventories read-only Poly Haven, AmbientCG, grime, MakeHuman (`mpfb`), and OpenVDB inputs for provenance hashing. |
| [`core/manifest.py`](opus_build/core/manifest.py) | 221 | Python AST + assets -> `publish/manifest.json` | Transitive AST import-closure (`closure()`), SHA-256 tree hashing, `fcntl` stage locks, and EXR/grade invalidation (`RENDER_CODE` vs `GRADE_CODE`). |
| [`core/texcache.py`](opus_build/core/texcache.py) | 66 | Master textures -> `publish/.tx/*.tx` | Builds and SHA-256-verifies Blender 5.3.1 tiled mipmapped `.tx` texture caches (`maketx`, `2.93 GB` on disk; cuts frame VRAM `13.9 → 9.8 GB`). |
| [`core/water.py`](opus_build/core/water.py) | 89 | Pure `numpy` -> Sessile drops & runs | Unified physical 3D raindrop and vertical run mesh generator (no `bpy`) shared across neon sign faces, `#408` window panes, and vehicles. |
| [`core/gait.py`](opus_build/core/gait.py) | 340 | Pure `numpy` -> Camera & foot curves | Computes 1,800-frame POV camera path, vestibulo-ocular stabilization, gaze-led saccadic turns, seated-to-standing curve, 12 physiological blinks, and zero-slide footstep planner. |
| [`core/shake.py`](opus_build/core/shake.py) | 58 | `assets/shake/walk.json` -> Micro-motion | Applies CC0 `camera_shakify` hand-held walking optical micro-motion onto the POV camera trajectory while preserving hero-shot framing. |
| [`core/drive.py`](opus_build/core/drive.py) | 161 | Pure `numpy` -> Vehicle kinematics | `C2`-smooth rear-axle trajectory solver & body yaw/pitch kinematics ensuring `< 0.1°` max rear-axle slip for moving street traffic. |
| [`core/timeline.py`](opus_build/core/timeline.py) | 50 | `core/gait.py` -> `camera_timeline.json` | Exports frame-accurate beats, door swing, indoor/outdoor transition, footsteps, and look-down timestamps for `audio/build_noir_audio.py`. |
| [`core/geo.py`](opus_build/core/geo.py) | 447 | `numpy` arrays -> `bpy` mesh datablocks | High-speed vectorized vertex/face/UV/normal accumulator and F-curve animation helpers (zero slow `bpy.ops` mesh edits). |
| [`core/nt.py`](opus_build/core/nt.py) | 107 | Node specs -> Shader & GeoNodes trees | Terse deterministic builder for Blender 5.3 / 5.2 shader graphs and Geometry Nodes trees. |
| [`core/patches.py`](opus_build/core/patches.py) | 86 | EXR `IndexOB` + `Depth` -> Rendered coverage | Verifies that all 5 Cycles micropolygon relief sheets (`ROAD_asphalt`, `KERB_hero`, `HOME_spall`, `INT_tabletop`, `DOOR_paint`) actually appear at expected pixel depths in rendered EXRs. |
| [`core/kit.py`](opus_build/core/kit.py) | 539 | `signs_data` + stroke JSONs -> Street meshes | Shared procedural kit for slim joined-length neon tubes, rear glass standoffs, steel trusses, opaque rear casings, shopfronts, windows, shutters, and instanced AC units. |
| [`core/art.py`](opus_build/core/art.py) | 342 | `signs_data` + fonts -> `assets/tex/*.png, *.json` | Stage 0 host Python (`PIL`/`cv2`) generator painting exterior weathered sign artwork, `sg_cards` printed-card atlas, decals, and neon tube centerline stroke maps. |
| [`core/art_home.py`](opus_build/core/art_home.py) | 387 | Fonts + procedural brushes -> `assets/tex/home_*.png` | Stage 0 host Python painter for `#408` interior textures: aged ivory plum-blossom (`梅花`) wallpaper, Cleveland Museum CC0 scrolls, tear-off calendar, `福` plaque, and weathered tiles. |
| [`core/mats.py`](opus_build/core/mats.py) | 2,184 | `assets/tex/*` + CC0 packs -> `lib_materials.blend` | Single source of truth for every PBR shader in the film (`372/400` materials: wet asphalt film, wet sign lettering, rolled Dispersion/Anisotropic wired glass, corroded steel, 4K washed twill, dark oxblood lacquer, wispy exhaust, skin). |
| [`core/rig.py`](opus_build/core/rig.py) | 189 | `world` + `gait` -> Scene camera, world & lights | Centralized `EYE` camera, night sky/haze world shader, and the sole physical light rig (`<= 6` diffuse-only fills, zero per-shot light animation). |
| [`core/heads.py`](opus_build/core/heads.py) | 100 | CC0 MakeHuman (`mpfb`) -> Heads & Hair Curves | Cuts anatomically grounded street heads from CC0 MakeHuman geometry and roots `36` native Blender Hair Curves heads (`672k` strands). |
| [`core/garments.py`](opus_build/core/garments.py) | 221 | MakeHuman CC0 `.mhclo` -> Fitted clothes | Fits real MakeHuman Community CC0 garments (cargo jeans, work shirts, canvas coats) in pure NumPy onto posed street figures and POV legs. |
| [`core/cloth.py`](opus_build/core/cloth.py) | 227 | Blender cloth solver -> `assets/cloth/*.npz` | Pre-simulates self-colliding physical PVC rain ponchos and draped cloth hoods without interpenetration or hair pokes. |
| [`core/fluid.py`](opus_build/core/fluid.py) | 200 | Zero-`bpy.ops` Mantaflow -> OpenVDB sequences | Bakes looping multi-frame Mantaflow OpenVDB hawker steam (with wavelet turbulence) and taxi exhaust plumes via `cache_type='REPLAY'` (`8` volumes). |
| [`core/fetch.py`](opus_build/core/fetch.py) | 132 | `core/assets.lock.json` -> Verified CC0 maps | Deterministically fetches and SHA-256-verifies locked 4K CC0 Poly Haven, AmbientCG, Cleveland Museum, and MakeHuman assets over plain HTTP. |
| [`core/props.py`](opus_build/core/props.py) | 88 | CC0 Poly Haven scans -> Linked meshes | Imports scanned heritage furniture and street props with local transforms while overriding all shaders from `lib_materials.blend`. |

#### 2. Scene Module Builders (`opus_build/modules/` — 14 files, `6,117 LOC` -> 12 Published `mod_*.blend` Libraries)
| File | LOC | Published Library / Role | Scene Ownership |
| :--- | ---: | :--- | :--- |
| [`modules/home.py`](opus_build/modules/home.py) | 448 | `mod_home.blend` | `#408` building shell: living room walls, tile-snapped broken-brick `HOME_spall`, 3D window-pane raindrops, tiled hallway, chipped bottle-green frosted diamond-wire double door, porch, stone steps, and 10° frontage interface. |
| [`modules/interior.py`](opus_build/modules/interior.py) | 1,038 | `mod_interior.blend` | `#408` Oriental heritage dressing: narrow symmetrical foyer, dark oxblood lacquered rosewood wainscoting, Chinese lattice fretwork arch, scalloped glass sconces, plum wallpaper, scrolls, furniture-clear crocheted lace, herringbone teak, kitchenette, and scanned furniture. |
| [`modules/ground.py`](opus_build/modules/ground.py) | 353 | `mod_ground.blend` | Dark wet Mong Kok bitumen road with soaked shores and gutter grit, stone kerbs, Geometry-Nodes-instanced `200×100 mm` Eco-Pavers, `渠務署 DSD` storm drains, pedestrian kerb railings, and painted lane markings. |
| [`modules/farside.py`](opus_build/modules/farside.py) | 303 | `mod_farside.blend` | Far side of the street: furnished `GOLDEN DRAGON` & street shops (Kam Wah Cafe, siu mei roast shop, pawn alley, Wing On pharmacy with staff), stained grey-cream tong lau upper facades, recessed rooms behind far windows, and AC banks. |
| [`modules/nearside.py`](opus_build/modules/nearside.py) | 59 | `mod_nearside.blend` | Near-side shop corridor extending past `#408` along the walking path (reusing `farside` facade builders). |
| [`modules/distance.py`](opus_build/modules/distance.py) | 239 | `mod_distance.blend` | Deep `285 m` Mong Kok urban canyon running a quarter-kilometre in both directions for Shot 05 (Street Corridor & Hawker Stalls) depth and atmospheric perspective. |
| [`modules/canopy.py`](opus_build/modules/canopy.py) | 306 | `mod_canopy.blend` | Overhead Hong Kong neon canopy solved from hero sightlines: plumb `海鮮酒家 / JENEY LOBSTER SEAFOOD` crimson channel neon with slim weathered green borders & 3D water runs, `金龍酒家`, `永興大押` coin, trusses, and conduit. |
| [`modules/stalls.py`](opus_build/modules/stalls.py) | 388 | `mod_stalls.blend` | Bustling sidewalk hawker stalls: stainless steel carts, sagging striped PVC tarps, warm bare hanging bulbs, steaming pots, waffle irons, and street clutter. |
| [`modules/vehicles.py`](opus_build/modules/vehicles.py) | 250 | `mod_vehicles.blend` | Street traffic orchestrator placing moving & parked taxis (with drivers at the wheel & 3D rain drops/runs), buses, and scooters along `core/drive.py` trajectories. |
| [`modules/taxi.py`](opus_build/modules/taxi.py) | 715 | *(imported by `vehicles`, `people`)* | Subdivision-surface **Toyota Crown Comfort YXS10** Hong Kong red taxi: human driver at the wheel, panel shut lines, GN rain beads, chrome fender mirrors, lit interior cab, silver hubcaps, wiper arc, and three-quarter droplet fan. |
| [`modules/buses.py`](opus_build/modules/buses.py) | 332 | *(imported by `vehicles`)* | Subdivision-surface red-top Hong Kong public light bus and KMB-style double-decker bus populating the Shot 05 (Street Corridor & Hawker Stalls) canyon. |
| [`modules/people.py`](opus_build/modules/people.py) | 862 | `mod_people.blend` | Pedestrians, cab drivers, separated hawker queues, working street vendors, cloth-draped PVC rain ponchos & cloth hoods, fitted canvas coats, swaying umbrellas, and carried crates (all collision-checked across 1,800 frames). |
| [`modules/body.py`](opus_build/modules/body.py) | 423 | `mod_body.blend` | First-person POV body: stitched trail boots and washed 4K twill cargo trousers **ONLY** (raised seated knees + zero-slide look-down boots; strictly zero torso/arms/hands). |
| [`modules/atmos.py`](opus_build/modules/atmos.py) | 401 | `mod_atmos.blend` | Instanced physical raindrops & splashes, Geometry Nodes `RasterizePoints` OpenVDB tyre mist (`mod_atmos` `4.38 MB`), wavelet-turbulence hawker steam plumes, wispy vehicle exhaust, and street haze. |

#### 3. Build, Render, Post-Processing, QA & Audio (`opus_build/{render,post,checks}/` & `audio/` — 20 files, `3,440 LOC`)
| File | LOC | Pipeline Stage | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`render/final.sh`](opus_build/render/final.sh) | 83 | End-to-End Orchestrator | Single entry point (`final.sh <round> [--fast \| --gate]`). Holds `flock` lock, claims GPUs via `vram.sh`, runs Stage 0 art, Stage 1 parallel build, Stage 2 master assembly + `.tx` cache, overlaps GPU shooting/metering/rear-proof with CPU audit, grades EXRs, and releases GPUs on exit. |
| [`render/build.py`](opus_build/render/build.py) | 90 | Stage 1 (Library Build) | Checks `manifest.stale()`, builds `lib_materials.blend` first, then spawns up to `BUILD_WORKERS=6` headless Blender processes to build dirty `mod_*.blend` Zstd libraries atomically. |
| [`render/assemble.py`](opus_build/render/assemble.py) | 110 | Stage 2 (Master Assembly) | Links all 12 `//mod_*.blend` collections + `core/rig.py` into `publish/master.blend` with Cycles OptiX, Blackman-Harris `1.0 px`, GPU OIDN `ACCURATE`, and 16-bit multilayer EXR settings. |
| [`render/shoot.sh`](opus_build/render/shoot.sh) / [`shoot.py`](opus_build/render/shoot.py) | 27 / 133 | Stage 3 (GPU Render) | Dynamic shared-queue RTX 4090 OptiX shooter (`vram.sh`-aware) rendering frames to EXR (`512 spp` interiors / `256 spp` exteriors), checking `core/patches.py` relief coverage per frame, and skipping unchanged frames whose manifest + render-code stamp already matches. |
| [`render/meter.sh`](opus_build/render/meter.sh) / [`meter.py`](opus_build/render/meter.py) | 17 / 66 | Stage 3 (Pre-Metering) | Multi-worker GPU tiny-render pass (`.tx`-cached) across the timeline computing log-mean luminance to build the smooth indoor-to-outdoor `post/exposure.json` schedule. |
| [`render/vram.sh`](opus_build/render/vram.sh) | 46 | GPU Scheduler Helper | Reserves GPUs cleanly through `llmctl gpu reserve` / `release` (evicting and restoring local LLMs safely across gateway restarts) and selects the card with most free VRAM. |
| [`render/proof_rear.py`](opus_build/render/proof_rear.py) | 55 | Stage 3 (Sign Proof) | Renders a well-lit inspection still (`proof_seafood_rear.exr`) of the rear of the hero seafood neon sign directly from `master.blend` to prove opaque corroded steel backing. |
| [`render/bounce.py`](opus_build/render/bounce.py) | 68 | Stage 3 (Light Continuity) | Renders `.tx`-cached dual-endpoint frame pairs across every off-camera set-piece transition to verify `< 0.12` stop max tile luminance jump (`bounce.json`). |
| [`post/grade.py`](opus_build/post/grade.py) | 273 | Stage 4 (Linear Grade) | Blender-bundled `OpenImageIO` + `numpy` linear-EXR filmic grader (zero-NaN assertion, timeline exposure curve, subtle physiological blink darkening) run 8-way parallel via `xargs`. |
| [`checks/audit.py`](opus_build/checks/audit.py) | 843 | Stage 5 (99-Check Gate) | Opens `master.blend` directly and fails non-zero on any shader AO/light-path/driver/Z-fighting/light-budget/asset-lock/OCIO/`.tx`-cache/`RasterizePoints`/lace-clearance/micropolygon-coverage/photometric-gate/continuity/no-hands/EXR-stamp violation. |
| [`checks/sweep.py`](opus_build/checks/sweep.py) | 368 | Stage 5 (1,800f BVH) | Single stride-1 pass over all 1,800 frames checking vehicle/pedestrian/umbrella/crate/door/POV BVH collisions, `0.000 mm` look-down foot slide, rear-axle slip, camera clearance, and `533/533` hero-sign visibility rays. |
| [`checks/report.py`](opus_build/checks/report.py) / [`crops.py`](opus_build/checks/crops.py) | 115 / 100 | Stage 5 (Visual QA) | Validates EXRs, enforces `22/22` Gold-vs-render photometric gates (`photometrics.json`), composites exterior & interior contact sheets, and cuts 12 native-grid 1:1 surface crops (`surface_crops_1to1.png`/`.jpg`). |
| [`checks/optics_ab.py`](opus_build/checks/optics_ab.py) / [`road.py`](opus_build/checks/road.py) | 131 / 29 | Stage 5 (Optics A/B & Road Mask) | Runs labeled head-to-head glare/grain A/B benchmarks (`Fog Glow`, `Film Grain 35 mm Portra 400`, thinned OIIO) and extracts true depth-pass carriageway masks for road reflection gates. |
| [`checks/motion.py`](opus_build/checks/motion.py) / [`record.py`](opus_build/checks/record.py) | 102 / 24 | Stage 5 (`--gate` & Provenance) | Verifies temporal flicker (`< 2%`) and blink timing across 1,800 graded frames in `--gate` mode, and stamps final SHA-256 hashes of stills, clips, and audit results into `publish/manifest.json`. |
| [`audio/build_noir_audio.py`](audio/build_noir_audio.py) | 760 | Spatial Audio Mastering | Generates `Qwen3-TTS-12Hz-1.7B` (VoiceDesign + Base; Kokoro fallback) Film Noir VO (Hungarian `Jeney`), mixes 36 CC0/PD Hong Kong field recordings synced 1:1 to `camera_timeline.json`, and masters via two-pass `ffmpeg` EBU R128 (`-16.0 LUFS`). |

---

## 4. Multi-Model Hill-Climbing Methodology & Strict Blind Tri-Judge Strategy

### Dedicated Builder vs. Strictly Blind 3-Family Panel
- **Single Dedicated Builder:** `Claude Opus 5.6 (xhigh)` owns all Blender scene engineering inside `opus_build/`, receiving unified, evidence-backed specifications synthesized after each judging cycle.
- **Three Independent Model-Family Judges:** Every round is audited in parallel by three separate model families — strictly read-only, strictly blind to sibling judges, inspecting all 10 full-resolution `1920×1080` renders, native-grid 1:1 surface crops (`surface_crops_1to1.jpg`), `proof_seafood_rear.jpg`, metrics/photometrics, and source code:
  1. **Judge #1:** `GPT-6.3-Astra (high)`
  2. **Judge #2:** `Claude Opus 5.6 (xhigh)`
  3. **Judge #3:** `Gemini Neon (XHigh)`
- **Dual-Axis `≥ 9.50 / 10` Release Gate:** Both **Axis A (DSLR-at-100%-Zoom Photographic Fidelity)** and **Axis B (Technical Blender Architecture & Provenance)** must clear `≥ 9.50 / 10`, followed by a clean `--gate` 1,800-frame motion verification pass.

### Landmark Discovery: Reasoning-Tier Judge Calibration (`Opus-R8`, [Full Report](docs/reports/r8_3family_calibration.md))

When lower-tier judges (`Astra low`, `Opus high`, `Neon High`) scored `Opus-R8` at **`8.78` Visual / `9.64` Technical (3–0 PASS)**, we ran a controlled **strictly blind re-audit** of the exact same immutable commit (`714c83f`) at each family's maximum reasoning tier. Every single model family dropped sharply — proving lower-tier judges systematically inflated scores by **`+1.06` Visual / `+0.86` Technical** and missed 10+ concrete pixel and code bugs:

| Model Family | Lower Tier (`Vis / Tech`) | **Top Tier Blind (`Vis / Tech`)** | Visual Δ | Tech Δ | Axis B Gate Flip |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`GPT-6.3-Astra`** (`low → high`) | `8.93` / `9.75` PASS | **`7.87` / `8.90` FAIL** | `−1.06` | `−0.85` | **PASS → FAIL** |
| **`Claude Opus 5.6`** (`high → xhigh`) | `8.55` / `9.62` PASS | **`7.80` / `8.80` FAIL** | `−0.75` | `−0.82` | **PASS → FAIL** |
| **`Gemini Neon`** (`High → XHigh`) | `8.87` / `9.55` PASS | **`7.51` / `8.65` FAIL** | `−1.36` | `−0.90` | **PASS → FAIL** |
| **3-Judge Panel Mean** | **`8.78` / `9.64` PASS** | **`7.73` / `8.78` FAIL** | **`−1.06`** | **`−0.86`** | **3–0 PASS → 3–0 FAIL** |

Top-tier judges uncovered raw pixel proof of `海鮮酒家` red-neon green-channel washout (`G/R 0.68` vs Gold `0.30`), hidden `post/grade.py` contrast swings crushing `i03` (`33.3%` `< luma 16`), sub-pixel `0.69 mm` safety-wire aliasing, `crops.py` Gold upsampling inflation, un-collided moving props, and single-endpoint bounce checks. From `Opus-R9` onward, **all three judges run permanently at their calibrated top tier**.

### Human-in-the-Loop Audits & Systemic Sweeps ([Full Report](docs/reports/r9_human_eye_and_systemic_audit.md))
Human-eye review caught structural realism gaps that aggregate metrics masked:
- **After `Opus-R4`:** Flagging CG-smooth flat surfaces prompted the automated flat-surface micro-texture detector, the 9-panel 1:1 surface crop sheet, 34 new CC0 grime/4K-fabric packs, OpenVDB steam, and the `285 m` street canyon.
- **After `Opus-R9`:** 8 detailed human-eye observations were independently audited across all 3 top-tier judges with **24/24 verified (`0` Disagree)**, expanded into a **Whole-Scene Systemic Audit (Classes 1–5)** across all 10 shots, and paired with `GPT-6.3-Astra (high)`'s **Exterior & Interior Blender 5.2.6 Photorealism Blueprints (A & B)**.
- **After `Opus-R11` ([`Opus-R12` Open-Source Ecosystem Breakout Blueprint](docs/reports/r12_ecosystem_blueprint.md)):** When `Opus-R11` achieved strong `#408` Interior (`+0.13`) and Axis B (`+0.07`) gains on Blender 5.3.1 but plateaued at `8.08 → 8.10` combined visual due to wet-road reflection collapse and static spray flipbooks, all 3 top-tier judges + the Open-Source Ecosystem Scout unanimously converged on a 5-pillar breakout plan: flat meshed puddles + Cycles 5.3.1 Adaptive Micropolygon Displacement (4K/8K CC0 EXR/PNG), zero-`bpy.ops` Mantaflow multi-frame OpenVDB steam/spray, MPFB2/MakeHuman CC0 `.mhclo` garments + crisp self-colliding cloth, 15–21 Poly Haven 4K CC0 street/`#408` models, and Blender 5.3.1's native optical compositor (`Fog Glow` + `35 mm Portra 400`).

---

## 5. Complete Hill-Climbing History, Scores & Timings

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
| **`Opus-R11` (5.3.1)** | Dec 26 `17:24–20:20` | `~185 min` | `--fast` **`528 s`** (`256 spp`) / `99.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | `8.10` / **`8.11`** (`+0.13`) / **`8.10`** (`+0.02`) | **`9.25`** (`+0.07`) | **Native Blender 5.3.1 (`83/83` clean):** `#408` nook (`i01` `8.50`), boot fix (`f0744`), Shot `03` `8.83`, `camera_shakify`, brake lamps + [`Opus-R12` Ecosystem Blueprint](docs/reports/r12_ecosystem_blueprint.md) | [PR #19](https://github.com/sabrehagen/hong-kong-film-noir/pull/19) |
| **Cast A Noir VO** | Dec 26 `21:00` | `—` | *(audio lock)* | — | — | — | Locked Cast A (`Marlowe Smoky`) natural-paced Qwen3-TTS 1.7B voiceover & `14.40 s` door timeline | [PR #20](https://github.com/sabrehagen/hong-kong-film-noir/pull/20) |
| **`Opus-R12` (5.3.1)** | Dec 26 `22:01` → Dec 27 `09:16` | `30.2 min` *(single GPU 1)* | `--fast` **`1,809 s`** / `111.3 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.20`** / **`8.28`** / **`8.23`** (`+0.13`) | **`9.31`** (`+0.06`) | **94/94 checks & 12/12 photometric gates:** displaced 4K wet asphalt (`04: 8.11%`, `05: 8.77%`), Mantaflow steam + GN wheel spray (`mod_atmos` `74→14.7 MB`), MakeHuman jeans (`Crop #3 1.00`), `36` Hair Curves (`618k`), `GN_WetCaps` (`Crop #2 1.02`), `i02/i03` wired glass (`Crop #9 1.06`), Optics A/B | [PR #21](https://github.com/sabrehagen/hong-kong-film-noir/pull/21) |
| **`Opus-R13` (5.3.1)** | Dec 27 `09:16–14:51` | `47.9 min` *(single GPU 1)* | `--fast` **`2,876 s`** (`512/256 spp`) / `187.1 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.37`** / **`8.39`** / **`8.37`** (`+0.14`) | **`9.39`** (`+0.08`) | **95/95 checks & 18/18 photometric gates:** watertight broken-brick `HOME_spall` restored in Shot 06 (Apartment #408 Lookback) (`+0.74`, `100%` EXR coverage via `core/patches.py`), taxi drivers across all cabs, raised seated POV knees (`2.58%/2.62%`) + dark oxblood lacquer + CC0 Cleveland Museum scrolls + crocheted lace in i01 (Apartment #408 Living Room), Shot 02 (Pavement & Boots Look-Down) gutter glitter (`14→29`), i02 (Apartment #408 Kitchenette) door-glass glint (`69→121`), wavelet steam, cloth hoods, furnished `GOLDEN DRAGON` & far windows, `370/400` mats (`-20` via `sg_cards`) | [PR #22](https://github.com/sabrehagen/hong-kong-film-noir/pull/22) |
| **Evolution GIFs & Releases** | Dec 27 `21:18` | `—` | *(GIFs + 7 Releases)* | — | — | — | Added 5 locked-camera hill-climb evolution GIFs (`0.70 s` blink-comparator cadence, `1.4 s` / `2.8 s` bookends) at top of `README.md` ([`generate_progression_gif.py`](scripts/generate_progression_gif.py)) and backfilled all 11 existing H.264 videos (`5` full 60 s films + `6` motion-QA clips) as GitHub Releases (`v0.1` → `v0.7`) | [PR #23](https://github.com/sabrehagen/hong-kong-film-noir/pull/23) |
| **`Opus-R14` (5.3.1)** | Dec 27 `14:51–22:37` | `52.7 min` *(GPU 0)* | `--fast` **`3,161 s`** *(prior dual-GPU `2,059 s`)* / `131.7 s` | **Top-Tier Blind (`hi/xhi/XHi`)** | **`8.51`** / **`8.58`** / **`8.54`** (`+0.16`) | **`9.42`** (`+0.03`) | **99/99 checks & 22/22 photometric gates:** slim weathered green neon (gap `207→76/255`, Shot 03 `8.86/+0.35`), wet lettering + 3D drops/runs on signs/cabs/panes, rolled Dispersion/Anisotropic door glass (`i03` `8.56/+0.30`), `RasterizePoints` tyre mist (`mod_atmos` `14.7→4.38 MB`), `.tx` cache `13.9→9.8 GB`, wispy exhaust, lace clear of furniture, `llmctl` GPU reservation | [PR #25](https://github.com/sabrehagen/hong-kong-film-noir/pull/25) |

> **Where time goes in a modern `--fast` round (`~135–160 min`):** GPU rendering is *not* the bottleneck! `final.sh --fast` takes just **4–7 min (~4%)** on dual RTX 4090s; ~63% is `Claude Opus 5.6 (xhigh)` deep reasoning & 20-file edits, ~20% is internal WIP test/audit reruns, and ~13% (`~18–24 min`) is the parallel 3-family top-tier blind judge panel (governed by `Gemini Neon XHigh`).

---

## 6. Rendering, Color Grading & Spatial Film Noir Audio Pipeline

### Cycles GPU Rendering & Color Management
- **Engine & Hardware:** **Blender 5.3.1 Cycles** *(upgraded from Blender 5.2.6 LTS; unlocks Cycles Glass Dispersion, Rough Anisotropic Glass, improved thin-triangle baking, and the Compositor Effects Stack)* running on Dual NVIDIA RTX 4090 (48 GiB VRAM each) with Cycles **OptiX** + GPU **OpenImageDenoise (`ACCURATE`)**, scheduled via a dynamic lock-file worker queue (`opus_build/render/shoot.sh`).
- **Color Pipeline Evaluation (`OpenDRT` vs. `AgX`):** Benchmarking MIT-licensed [`jedypod/open-display-transform`](https://github.com/jedypod/open-display-transform) (`OpenDRT v1.0.0 Umbra Rec.1886`) against Blender's built-in `AgX Punchy` and `R10 Custom` via `PyOpenColorIO` confirmed `OpenDRT Umbra` preserves crisp high-dynamic-range night neon without milky bloom veils or `#408` wood shadow crush (`i03 p10 = 14` vs Gold `12`).

### Spatial Film Noir Voiceover & CC0/PD Hong Kong Soundscape ([`audio/build_noir_audio.py`](audio/build_noir_audio.py))
- **Voiceover (`--vo-engine qwen3` default, PR #18 & PR #20):** Local **`Qwen3-TTS-12Hz-1.7B-VoiceDesign` + `1.7B-Base`** locked to **Cast A (`Marlowe Smoky`)** natural-paced gravelly Film Noir detective delivery synced to the `14.40 s` door timeline, with 24 kHz studio ribbon-mic EQ, dark-room plate reverb, gentle sidechain ducking, and smooth Hungarian pronunciation of `"Jeney"` (retaining Kokoro ONNX `0.78 * am_onyx + 0.22 * bm_george` as `--vo-engine kokoro` fallback).
- **36 Ear-Verified CC0 / Public Domain Field Recordings ([`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json)):** Real Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet tyre pass-bys, Kowloon horns, Cantonese street chatter (stereo-panned passing trajectories), hawker ambience, indoor-to-outdoor rain transitions, wooden door latch/creak foley, and frame-locked footsteps synced 1:1 to `camera_timeline.json`.
- **Mastering:** Two-pass `ffmpeg` EBU R128 loudness normalization to **`-16.0 LUFS` / `-1.5 dBTP`** (`48 kHz`, 24-bit stereo).

---

## 7. How to Reproduce Locally

### Prerequisites
- **Blender `5.3.1`** *(active engine; historical `Neon R9.5–R12` and `Opus-R0`–`Opus-R10` snapshots were built on `Blender 5.2.6 LTS`)* (`tools/blender/blender` or on `PATH`)
- **Python 3.12+** with `numpy`, `Pillow`, `scipy`, `soundfile`, and Blender's bundled `OpenImageIO` / `PyOpenColorIO`
- **External CC0 Assets (excluded from git to keep the repo lightweight `< 100 MB`):**
  - CC0 Poly Haven & AmbientCG PBR texture / model manifests are checked into `assets/cc0_polyhaven/READY.json`, `assets/cc0_ambientcg/READY.json`, and `assets/cc0_grime_v2/READY.json` (plus `opus_build/core/vendor.py`).
  - OpenVDB fluid plumes (`smoke.vdb`, `smoke2.vdb`) are freely downloadable from [OpenVDB.org](https://www.openvdb.org/download/) into `assets/vdb_steam/openvdb_aswf/`.
  - All 36 CC0 / Public Domain audio URLs and licenses are recorded in [`audio/cc0_library/SOURCES_LICENSE.json`](audio/cc0_library/SOURCES_LICENSE.json).

### Rebuild, Audit & Render Hero Stills (`opus_build/`)
```bash
# Fast look-dev pass (10x 1920x1080 stills + rear proof + optics A/B + 12 1:1 crops + 99-check 1800f audit + 22 photometric gates)
opus_build/render/final.sh r14 --fast

# Full release gate pass (adds 1,800-frame motion stability & blink detection checks)
opus_build/render/final.sh r14 --gate

# Build the 60-second spatial Film Noir + CC0 Hong Kong stereo soundtrack synced to camera_timeline.json
python3 audio/build_noir_audio.py \
  --timeline docs/rounds/opus-r14/camera_timeline.json \
  --out audio/mix_noir_opus_r14.wav
```

---

## 8. Ongoing Pull Request Workflow (`Opus-R15+`)

Every future hill-climbing round (`Opus-R15`, `Opus-R16`, ...) follows a standardized, auditable PR workflow using [`scripts/create_round_pr.sh`](scripts/create_round_pr.sh):

```bash
# Example: archive, open, and auto-merge Opus-R15 once its 3 top-tier blind judges finish
./scripts/create_round_pr.sh \
  --round opus-r15 \
  --title "Stage 26: Opus-R15 on Blender 5.3.1 — ..." \
  --body-file docs/prs/pr_26_opus_r15.md \
  --auto-merge
```

This keeps every round's code snapshot, timestamps, round duration, calibrated 3-judge scorecard, recommendations, and screenshots permanently tracked as a clean GitHub Pull Request artifact.

---

## Repository Structure

```text
hong-kong-film-noir/
├── CONTRACT.md                    # Core POV film rules & coordinate contract
├── README.md                      # Methodology, calibration study, full history & reproduction guide
├── opus_build/                    # Clean-sheet modular Blender 5.3.1 / 5.2.6 LTS Python pipeline
│   ├── core/                      # World, camera rig, gait, shake, drive, fluid, garments, fetch, patches, texcache, water, shaders, AST manifest
│   ├── modules/                   # Linked scene builders (home, interior, ground, canopy, taxi, buses, people, atmos, body...)
│   ├── checks/                    # 99-check audit, 1,800f BVH sweep, 22 photometric gates, optics A/B, 12 1:1 crops, motion QA
│   ├── post/                      # OIIO linear EXR grading & exposure schedule
│   └── render/                    # final.sh (--fast/--gate), RTX 4090 OptiX shooter, llmctl vram.sh, metering, bounce proofs
├── audio/
│   ├── build_noir_audio.py        # Qwen3-TTS Cast A (Kokoro fallback) Noir VO + 36 CC0/PD spatial HK soundscape builder
│   └── cc0_library/SOURCES_LICENSE.json
├── assets/                        # CC0 Poly Haven / AmbientCG provenance READY.json manifests (binaries gitignored)
├── core/, work/, post/, render/   # Historical Neon track scripts (v2-R9.5 → v2-R12, Blender 5.2.6 LTS)
├── docs/
│   ├── diagrams/                  # Deterministic HiDPI PNG architecture diagrams & locked-camera evolution GIFs
│   ├── references/                # Astra Gold References (hk_v2 exterior, hk_interior_v1 #408, hk_v1, approved)
│   ├── rounds/                    # Contact sheets, interior sheets, 1:1 crops, optics A/B, rear proofs, metrics (Opus-R0 → R14)
│   ├── reports/                   # R8 Calibration Study, R9 Human-Eye/Systemic Report, R12 Ecosystem Breakout Blueprint
│   └── prs/                       # Full markdown PR bodies (PR #1 → PR #25+) + manifest.json
└── scripts/
    ├── generate_diagrams.py       # Deterministic 2x-supersampled HiDPI PNG editorial diagram generator
    ├── generate_progression_gif.py # Reproducible 0.70 s/frame locked-camera hill-climb evolution GIF generator
    ├── publish_prs.sh             # Account-guarded sequential historical PR publisher
    └── create_round_pr.sh         # Standardized auto-merge PR helper for Opus-R15+
```
