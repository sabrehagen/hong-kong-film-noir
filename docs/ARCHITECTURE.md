# Architecture reference

The full engineering detail behind the [README](../README.md): how the build is layered, why it is built that way, and what every file does. Counts and figures are as of round Opus-R21 (`d089e55`). The simplified figures live in the README; the dependency graphs below are the complete versions.

## Build flow (`opus_build/`)

After a 12-round Neon track (`v2-R1` → `v2-R12`) established modern Blender 5.2.6 engineering practices (slashing `20,990 → 2,327` objects via Geometry Nodes, Zstd compression, and `0` raytraced shader AO), we ran a clean-sheet benchmark where **`Claude Opus 5.6 (xhigh)`** built a fresh modular generator under [`opus_build/`](../opus_build/) from scratch. After 2 hill-climb rounds (`Opus-R2`), the clean-sheet architecture beat 12-round Neon **unanimously 3–0** (`7.94` vs `7.39` Visual; `9.43` vs `9.25` Technical) and became the sole production codebase (**54 Python files + 4 Bash orchestrators = 18,504 LOC**, plus **851 LOC** in [`audio/build_noir_audio.py`](../audio/build_noir_audio.py)).

### Diagram 1 — Deterministic 6-Layer Python-to-Film Build & Render Pipeline

Every build runs headlessly through [`opus_build/render/final.sh`](../opus_build/render/final.sh) with zero manual Blender GUI state. Once `publish/master.blend` is assembled (with permanent static `#408` geometry — `2,408` static architecture objects and `0` flown set-piece rigs), GPU rendering, **hardened overlapped CPU exposure pre-metering (`exposure_metered_on = CPU`, 1s early-abort watch)**, sign-rear proof, and the 24-slice 1,800-frame CPU BVH collision audit all execute **concurrently**:

```mermaid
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
        MATS["core/mats.py (2,537 LOC) -> publish/lib_materials.blend (387/400 mats, Zstd)"]
        RIG["core/rig.py (194 LOC) -> EYE Camera, World & 62 Physical Lights"]
    end

    subgraph L3["Layer 3: Parallel Headless Blender Module Builders (render/build.py, 12 Workers)"]
        direction LR
        M_ARCH["Static Architecture (2,408 obs, 0 flown): home · interior · ground · nearside · farside · distance"]
        M_STREET["Street Craft: canopy · stalls"]
        M_VEH["Subdiv Traffic: vehicles (+ taxi.py, buses.py)"]
        M_LIFE["Cast & Atmosphere: people · body (boots/trousers only) · atmos (OpenVDB)"]
    end

    subgraph L4["Layer 4: Library-Linked Assembly & AST Provenance"]
        direction LR
        ASM["render/assemble.py -> publish/master.blend (12 //mod_*.blend + lib_materials)"]
        MAN["core/manifest.py -> publish/manifest.json (AST Import-Closure SHA-256)"]
    end

    subgraph L5["Layer 5: Dual RTX 4090 OptiX Rendering, Overlapped CPU Metering & Grading"]
        direction LR
        SHOOT["render/shoot.sh + render/shoot.py (10x 1080p 768/256 spp Multilayer EXR + .tx policy_digest)"]
        METER["render/meter.sh + meter.py (Overlapped CPU, 1s abort watch) + proof_rear.py"]
        GRADE["post/grade.py (32-way OIIO Linear Grade, 4:4:4 JPEG & Honest 0.12 Acutance)"]
    end

    subgraph L6["Layer 6: Automated 99-Check QA, 24 Pinned Gates, Motion & Spatial Noir Audio"]
        direction LR
        AUDIT["checks/audit.py + checks/sweep.py (99 Checks, 2,408 Static Obs, 24-Slice 1800f BVH & cos>0.06 Relief)"]
        REPORT["checks/report.py + crops.py (--presharp) + motion.py (INTER_CUBIC 322/322) + record.py"]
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

### Diagram 2 — Multi-Model Hill-Climbing, Blind Tri-Judge & PR Release Loop

No model grades its own work in isolation. Every round runs through automated geometric/pixel verification first, then faces three independent model families running strictly blind at maximum reasoning tier before the next engineering spec is synthesized:

```mermaid
flowchart LR
    GOLD["Gold References (GPT-6.3-Astra): hk_v2 Exterior & hk_interior_v1 #408"] --> SPEC
    HUMAN["Human-Eye Reviews & Whole-Scene Systemic Audits"] --> SPEC
    SCOUT["Open-Source Ecosystem Scout (OpenDRT, Camera Shakify, CC0)"] --> SPEC

    SPEC["Unified Round Engineering Spec"] --> BUILDER["Dedicated Builder: Claude Opus 5.6 (xhigh) edits opus_build/"]
    BUILDER --> FAST["Automated Gate: final.sh --fast (10x 1080p 4:4:4 Stills + presharp + 99 Checks / 24 Gates)"]
    FAST -->|"Audit FAIL"| BUILDER

    FAST -->|"99/99 PASS"| J1["Blind Judge 1: GPT-6.3-Astra (high/XHigh) + Blind A/B + Cross-Review"]
    FAST -->|"99/99 PASS"| J2["Blind Judge 2: Claude Opus 5.6 (XHigh) + Blind A/B + Cross-Review"]
    FAST -->|"99/99 PASS"| J3["Blind Judge 3: Gemini Neon (XHigh) + Blind A/B + Cross-Review"]

    J1 --> GATE{"Dual-Axis Gate (fidelity/ visual-hill-climb): Visual >= 9.50 AND Tech >= 9.50?"}
    J2 --> GATE
    J3 --> GATE

    GATE -->|"FAIL: Synthesize Ranked Visual + Axis B Deficits"| SPEC
    GATE -->|"PASS"| FULLGATE["Release Verification: final.sh --gate (1,800f INTER_CUBIC Motion & Blink QA)"]
    FULLGATE --> PR["Auto-Merged GitHub PR Artifact (scripts/create_round_pr.sh)"]
```

### Diagram 3 — Why Linked `.blend` Libraries & AST Provenance Make Iteration 18x Faster

Instead of one monolithic Blender script that rebuilds 100% of the city on every tweak, [`core/manifest.py`](../opus_build/core/manifest.py) parses the real Python AST (`ast.parse`) of every stage, hashes transitive project imports plus fonts/textures/vendored CC0 files, and **intentionally stops AST traversal at `core/mats.py`** (because geometry libraries link materials by name rather than baking them in). The result is surgical incremental invalidation:

```mermaid
flowchart TD
    E1["Edit post/grade.py or exposure.json"] --> R1["Skip Build & Cycles Render -> Re-grade Cached EXRs Only (~3s)"]
    E2["Edit core/mats.py or core/art*.py"] --> R2["Rebuild lib_materials.blend + master.blend Only (0 Geometry Modules Rebuilt)"]
    E3["Edit One modules/{name}.py"] --> R3["Rebuild Only mod_{name}.blend (+ AST Importers) + master.blend"]
    E4["Edit SHARED_SRC (world.py, geo.py, kit.py)"] --> R4["Parallel Rebuild of All 12 mod_*.blend via 12 Headless Blender Workers"]

    R2 --> REN["Dual-4090 OptiX Shoot (Stale-Stamped EXR Reuse) + Overlapped CPU Metering & 24-Slice Audit"]
    R3 --> REN
    R4 --> REN
    REN --> OUT["Graded Stills, 1:1 Crops, Photometrics & Recorded Provenance"]
    R1 --> OUT
```

### Engine Upgrade: Blender 5.2.6 LTS → Blender 5.3.1 (`Opus-R11+`)
Historical tracks (`Neon R9.5–R12` and `Opus-R0`–`Opus-R10`) were built and audited on **Blender 5.2.6 LTS**. Starting with **`Opus-R11`** (`36f5a979`, `83/83` audit clean), the active production pipeline runs natively on **Blender 5.3.1 (`6dba84d904e6`)**, unlocking the full [`Opus-R12` Open-Source Ecosystem Breakout Blueprint](reports/r12_ecosystem_blueprint.md):
- **Cycles Adaptive Micropolygon Displacement, Glass Dispersion & Rough Anisotropic Glass:** True 4K/8K EXR/PNG height displacement on wet asphalt, Eco-Pavers, and timber plus chromatic light refraction through rain-streaked taxi windshields, wet shopfront vitrines, frosted `#408` wired door glass, and scalloped brass wall sconces.
- **Zero-`bpy.ops` Mantaflow OpenVDB Sequences & Improved Thin-Triangle Baking:** Multi-frame turbulent hawker steam and tyre mist plumes plus cleaner tangent-space normal fidelity on weathered facades and channel-letter returns.
- **Native Optical Compositor Effects Stack:** Physically based Spencer `Fog Glow`, built-in `35 mm Portra 400` `Film Grain`, and `.Halation 3.021` alongside `OpenDRT v1.0.0 Umbra`.

### Why the Pipeline Is Engineered This Way
- **Parallel 12-Worker Headless Library Builds (`render/build.py`):** Splitting the scene into `lib_materials.blend` (`387/400` materials) + 12 independent `mod_*.blend` Zstd libraries lets `BUILD_WORKERS=12` (`-t 16` per worker) build all 12 modules concurrently (scheduling slowest modules `people`, `interior`, `ground`, `canopy`, `vehicles`, `home`, `body`, `farside` first) while keeping `master.blend` assembly down to `5.80 s` (`264.13 MB` Zstd total across `3,335` objects).
- **Hardened Static `#408` Architecture (`Opus-R19` → `Opus-R21`, Lock #8, `2,408` Static Objects / `0` Flown):** Starting in `Opus-R19` and hardened across the entire built city in `Opus-R20` (`53e6384`), `#408` is one permanent, physically solid single-door apartment corridor and facade with **zero flown set-piece rigs** (`flown_set_pieces = 0`). `checks/audit.py`'s `flown()` check inspects every non-mover object across the entire scene (`2,408` static architecture objects — `HOME_*`, `INT_*`, `GUARDRAIL`, `STALL_*`, `FAR_*`, `NEAR_*`, `DIST_*`, etc.), verifying zero actions, NLA tracks, drivers, constraints, shape-key animations, and moving parents across all `1,800` frames (only `DOOR_main_hinge`/`DOOR_main`/`DOOR_paint`/`DOOR_glass` may rotate on the door hinge using `home.py:swing()`'s monotone-cubic `45 kg` hinge physics). The real Hong Kong street refracts directly through the frosted pebbled wired door glass (`DOOR_glass` split with `visible_shadow = False`; `o.visible_transmission = False` on the 4 bare helper alley lamps in `core/rig.py`, zero dispersion, zero proxy lorry; `door glass 90/76/25.94/84`, `hall glass 116/69/19.29`).
- **Hardened Overlapped CPU Metering, `--fast` Policy & `1,800`-Frame Motion Proof (`render/final.sh`, `checks/motion.py`):** Standard hill-climbing rounds (including `Opus-R21`) run `final.sh --fast` (10 `1920×1080` stills at `768 spp` indoors / `256 spp` exteriors, sign-rear proof, parallel OIIO grading, 1:1 native-grid crops, and concurrent 1,800-frame CPU BVH audit). `HK_METER_OVERLAP=1` (`METER_DEVICE=CPU`, 2×64 `nice` threads) overlaps exposure metering with GPU stills, stamps `"device": "CPU"` into `post/exposure.json` (`metrics.json`: `exposure_metered_on = CPU`), hashes `render/shoot.py` inside `manifest.metering()`, polls `$METER_PID` every 1 second to abort immediately on failure, cleans temporary files in `meter.sh`'s `EXIT` trap, and synchronizes strictly before `gradeall`. In `Opus-R20`, `checks/motion.py` upgraded its head-pose warp to `cv2.INTER_CUBIC` (`056b98e`) to eliminate bilinear highlight bleed into dark medians on `-4/6` neighbors, passing the full 1,800-frame motion proof (`322/322` / `100%` synthetic `+3%` blink injections caught, `max_global_flicker_pct = 1.583% < 1.8%`, all `4/4` exterior beats `ok: true`, published as `v0.11-opus-r20-motion-gate`). Per `AGENTS.md`, future `--gate` runs are reserved for release-candidate sign-off (both panel means `≥ 9.50`) or explicit owner request.
- **Deterministic AST-Closure Provenance (`core/manifest.py`):** Every `.blend` library, EXR frame stamp, exposure schedule (`manifest.metering()`), and round scorecard is bound by SHA-256 digests under `fcntl` file locks — preventing silent stale-cache reuse even when a helper module like `modules/taxi.py` or `modules/home.py` is imported by another builder.
- **Zero-GUI Reproducibility & 99-Check Architectural Hygiene (`checks/audit.py`, `core/patches.py`):** Every mesh, shader, procedural sign, fitted garment, Hair Curves scalp (`38` heads / `847,886` strands including hero taxi drivers), Mantaflow OpenVDB sequence, `RasterizePoints` tyre mist, cloth drape, Cut 7 gait curve, and vehicle trajectory lives in git-tracked Python. `audit.py` splits the 1,800-frame BVH sweep across `AUDIT_WORKERS=24` slices (`-t 4`, `121.6 s`), precomputes expected micropolygon relief rays (`want_relief`) while the GPUs render before the `--ready` handshake, and enforces `99/99` checks plus `24/24` pinned-by-name photometric gates (including `hero sign crimson g/r = 0.3057` in `[0.27, 0.36]` across `36,477` px, `road 540 = 16.28`, `english_to_tube_gap_mm = 141.8`, and `f1150_hot = 32.2% / 16` vs Gold `31.1% / 16`): zero flown set pieces across all `2,408` static architecture objects, zero raytraced `ShaderNodeAmbientOcclusion`, zero `ShaderNodeLightPath` tricks, zero drivers, zero coincident Z-fighting faces, zero taxi wheel-arch gaps (`0°`), `driver_hands_on_wheel = 2` & driver hair rooted `7.4 mm`, zero kerb look-down void patches, deceleration-only brake lamp physics, `<= 6` diffuse-only fills (`62` total lights), locked CC0 asset hashes (`core/assets.lock.json`), SHA-256 hybrid `.tx` texture cache parity + `texcache.policy_digest()` provenance bound into every EXR `frame_key()` and `manifest.metering()`, zero stray `.tx` copies of the `11` whole-read displacement/detail scans (`core/texcache.py WHOLE`), end-to-end OIIO decode of every texture, `core/patches.py` EXR pass-index & depth rendered-coverage verification (`99%–100%`) with `cos > 0.06` grazing (`< 3.4°`) and shutter-aware door-swing sliver guards on all 5 Cycles micropolygon relief sheets, `SIGN_SEAFOOD` `533/533` face & `75/75` English rays clear at `f470/f540/f906/f1060`, and `0` collisions/pokes/hits/voids across all 1,800 frames.
- **Honest Micro-Texture Pipeline & `4:4:4` Grading (`post/grade.py` + `checks/crops.py --presharp`):** `post/grade.py` writes `4:4:4` chroma-full JPEGs (preserving thin neon tube cores without `4:2:0` colour bleed) with an honest `0.12` acutance pass. `render/final.sh presharp` grades the same EXRs with `--no-sharpen` and writes `presharp_micro.json` via `checks/crops.py --presharp`, which `checks/report.py` embeds into `photometrics.json` (`micro_texture_presharp` and `drawn_by_grade`) so judges see raw render micro-texture separately from grading acutance.
- **Visual Hill-Climb Harness (`fidelity/`):** Round verification runs under the `visual-hill-climb` harness stored in [`fidelity/`](../fidelity/): [`fidelity/locks.md`](../fidelity/locks.md) and [`fidelity/locks.json`](../fidelity/locks.json) encode the **8 mandatory project locks** (including Lock #8 `static_408_architecture`), [`fidelity/pairs.json`](../fidelity/pairs.json) defines the verified 10-shot Region Atlas for deterministic per-region luminance/colour/micro-texture telemetry, and [`fidelity/ledger.jsonl`](../fidelity/ledger.jsonl) records accepted round scores, 30-vote uniform-`mtime` order-swapped blind A/B tallies (`R21 8 / R20 19 / tie 3` in R21 with `shot04` `3–0` sweep and `6/6` exterior improvements to `9.15` all-time high; dedicated Hero Taxi Driver Lookdev Pass 2 unanimous `3/3` sign-off at `9.43`), Phase 2 cross-family adversarial cross-review verdicts (unanimous `0/0/0` P0s), and parameter deltas (intermediate per-round evidence packs live in gitignored `fidelity/rounds/`).

### Complete Python & Orchestrator Architecture Reference (`54` Python Files + `4` Bash Scripts, `19,355 LOC` incl. audio)

#### Core Contracts, Kinematics, Art & Libraries (`opus_build/core/` — 25 files, `7,718 LOC`)
| File | LOC | Inputs -> Outputs | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`core/world.py`](../opus_build/core/world.py) | 337 | Pure data (no `bpy`) -> Coordinate contract | Single source of truth for street geometry, permanent static `#408` footprint (`1.36 m` opening, `1.03 m` single door, `1.48 m` corridor), seated knee splay angles, shot frame indices (`1..1800`), curb/lane coordinates, and resolution (`1920×1080 @ 30 fps`). |
| [`core/paths.py`](../opus_build/core/paths.py) | 23 | Filesystem roots -> Constants | Confines all generated outputs strictly inside `opus_build/` (`publish/`, `assets/tex/`, `stills/`) using repo-relative portable resolution. |
| [`core/signs_data.py`](../opus_build/core/signs_data.py) | 140 | Pure data -> Sign specs | Declarative registry of every readable exterior sign, lightbox, printed card, and neon tube (`海鮮酒家 / JENEY LOBSTER SEAFOOD`, `金龍酒家`, `永興大押`, shops). |
| [`core/vendor.py`](../opus_build/core/vendor.py) | 37 | Vendored CC0 directories -> File list | Inventories read-only Poly Haven, AmbientCG, grime, MakeHuman (`mpfb`), and OpenVDB inputs for provenance hashing. |
| [`core/manifest.py`](../opus_build/core/manifest.py) | 223 | Python AST + assets -> `publish/manifest.json` | Transitive AST import-closure (`closure()`), SHA-256 tree hashing, `fcntl` stage locks, `texcache.policy_digest()` + `render/shoot.py` binding in `metering()` & `frame_key()`, and EXR/grade invalidation (`RENDER_CODE` vs `GRADE_CODE`). |
| [`core/texcache.py`](../opus_build/core/texcache.py) | 97 | Master textures -> `publish/.tx/*.tx` | Builds and SHA-256-verifies Blender 5.3.1 hybrid tiled mipmapped `.tx` texture caches (`maketx`, `2,749 MB` across `273` images; active on every hero still), enforces `WHOLE` scan exclusions (`strays()` = `0` across `11` whole-read scans), and computes `policy_digest()` provenance. |
| [`core/water.py`](../opus_build/core/water.py) | 89 | Pure `numpy` -> Sessile drops & runs | Unified physical 3D raindrop and vertical run mesh generator (no `bpy`) shared across neon sign faces, `#408` window panes, and vehicles. |
| [`core/gait.py`](../opus_build/core/gait.py) | 401 | Pure `numpy` -> Camera & foot curves | Computes 1,800-frame Cut 7 POV camera path with monotone-cubic (`_pchip`) and clamped-spline (`_spline`) channels, CMU heavy-walk micro-motion, seated footstool lift & knee splay, vestibulo-ocular stabilization, 12 physiological blinks, and zero-slide footstep planner. |
| [`core/shake.py`](../opus_build/core/shake.py) | 58 | `assets/shake/walk.json` -> Micro-motion | Applies CC0 `camera_shakify` hand-held walking optical micro-motion onto the POV camera trajectory while preserving hero-shot framing. |
| [`core/drive.py`](../opus_build/core/drive.py) | 181 | Pure `numpy` -> Vehicle kinematics | `C2`-smooth rear-axle trajectory solver & body yaw/pitch kinematics (including smooth `KF 3627` pull-away and `TX3` double-pass `pull()` speed law) ensuring `< 0.1°` max rear-axle slip (`0.062°`) for moving street traffic. |
| [`core/timeline.py`](../opus_build/core/timeline.py) | 50 | `core/gait.py` -> `camera_timeline.json` | Exports frame-accurate beats, door swing, indoor/outdoor transition, footsteps, and look-down timestamps for `audio/build_noir_audio.py`. |
| [`core/geo.py`](../opus_build/core/geo.py) | 503 | `numpy` arrays -> `bpy` mesh datablocks | High-speed vectorized vertex/face/UV/normal accumulator and F-curve animation helpers (zero slow `bpy.ops` mesh edits). |
| [`core/nt.py`](../opus_build/core/nt.py) | 107 | Node specs -> Shader & GeoNodes trees | Terse deterministic builder for Blender 5.3 / 5.2 shader graphs and Geometry Nodes trees. |
| [`core/patches.py`](../opus_build/core/patches.py) | 102 | EXR `IndexOB` + `Depth` -> Rendered coverage | Verifies that all 5 Cycles micropolygon relief sheets (`ROAD_asphalt`, `KERB_hero`, `HOME_spall`, `INT_tabletop`, `DOOR_paint`) appear at expected pixel depths in rendered EXRs (`99%–100%`), with `cos > 0.06` grazing (`< 3.4°`) and shutter-aware door-swing sliver guards (`cos > 0.24`, `≤ 2.5 px` drift) for static `±1 px` index probes. |
| [`core/kit.py`](../opus_build/core/kit.py) | 589 | `signs_data` + stroke JSONs -> Street meshes | Shared procedural kit for slim 12-sided joined-length neon tubes, struck brass coin (`coin.otf`), rear glass standoffs, steel trusses, opaque rear casings, shopfronts, windows, shutters, and instanced AC units. |
| [`core/art.py`](../opus_build/core/art.py) | 348 | `signs_data` + fonts -> `assets/tex/*.png, *.json` | Stage 0 host Python (`PIL`/`cv2`) generator painting exterior weathered sign artwork, flush emerald subtitle alpha mask, `sg_cards` printed-card atlas, decals, and neon tube centerline stroke maps. |
| [`core/art_home.py`](../opus_build/core/art_home.py) | 683 | Fonts + procedural brushes -> `assets/tex/home_*.png` | Stage 0 host Python painter for `#408` interior textures: connected hand-brushed plum-bough (`梅花`) wallpaper with non-overlapping petal layout, ink-wash scrolls, blue-and-white porcelain, tear-off calendar, `福` plaque, and weathered tiles. |
| [`core/mats.py`](../opus_build/core/mats.py) | 2,537 | `assets/tex/*` + CC0 packs -> `lib_materials.blend` | Single source of truth for every PBR shader in the film (`387/400` materials): Hero Taxi Driver `cab_driver_*` skin/cloth/hair shaders, `trim_edge` corner/rail wallpaper grime tide, tunable `door_paint` brushwork/soil, zero-dispersion frosted pebbled `door_glass` & `door_green`, passive `gold_leaf`, flush backlit emerald `JENEY LOBSTER SEAFOOD` neon, wet cherry taxi lacquer + road grime, calmed eastern road/water confetti & `paver` kerb wet film, unified `chop()` wet-tarmac ribbons & open gutter mirrors, wet cast-iron DSD drain grate, `6 mm` raked spall mortar & Shot 06 mosaic, satin `brass_bright` hardware, translucent wet `HERO` rain capes (boosted sheet/crease bump), 4K washed `twill` (`hgt > .44`), dark oxblood lacquer, and `shade_silk` pleat recovery. |
| [`core/rig.py`](../opus_build/core/rig.py) | 194 | `world` + `gait` -> Scene camera, world & lights | Centralized `EYE` camera, night sky/haze world shader, and the sole physical light rig (`62` lights aligned to static `#408`, MIS enabled for unshadowed `HOME_gooseneck` `36 W` & `INT_nook_bulb` `13 W`, `0.8 W` taxi cabin interior fill, re-aimed `facade_far` `z=7.0` / `560 W`, `o.visible_transmission = False` on the 4 bare helper alley lamps, `6` diffuse-only fills, `0.215 m` min light gap, zero per-shot light animation). |
| [`core/heads.py`](../opus_build/core/heads.py) | 151 | CC0 MakeHuman (`mpfb`) -> Heads & Hair Curves | Cuts anatomically grounded street & taxi-driver heads from CC0 MakeHuman geometry and roots `38` native Blender Hair Curves heads (`847,886` strands, driver hair rooted `7.4 mm`). |
| [`core/garments.py`](../opus_build/core/garments.py) | 221 | MakeHuman CC0 `.mhclo` -> Fitted clothes | Fits real MakeHuman Community CC0 garments (cargo jeans, work shirts, canvas coats) in pure NumPy onto posed street figures and POV legs. |
| [`core/cloth.py`](../opus_build/core/cloth.py) | 227 | Blender cloth solver -> `assets/cloth/*.npz` | Pre-simulates self-colliding physical PVC rain ponchos and draped cloth hoods without interpenetration or hair pokes. |
| [`core/fluid.py`](../opus_build/core/fluid.py) | 200 | Zero-`bpy.ops` Mantaflow -> OpenVDB sequences | Bakes looping multi-frame Mantaflow OpenVDB hawker steam (with wavelet turbulence) and taxi exhaust plumes via `cache_type='REPLAY'` (`8` volumes). |
| [`core/fetch.py`](../opus_build/core/fetch.py) | 132 | `core/assets.lock.json` -> Verified CC0 maps | Deterministically fetches and SHA-256-verifies locked 4K CC0 Poly Haven, AmbientCG, Cleveland Museum, and MakeHuman assets over plain HTTP. |
| [`core/props.py`](../opus_build/core/props.py) | 88 | CC0 Poly Haven scans -> Linked meshes | Imports scanned heritage furniture and street props with local transforms while overriding all shaders from `lib_materials.blend`. |

#### Scene Module Builders (`opus_build/modules/` — 14 files, `7,948 LOC` -> 12 Published `mod_*.blend` Libraries)
| File | LOC | Published Library / Role | Scene Ownership |
| :--- | ---: | :--- | :--- |
| [`modules/home.py`](../opus_build/modules/home.py) | 597 | `mod_home.blend` | Permanent static `#408` building shell (`0` flown rigs): deeper-skirted unshadowed `HOME_gooseneck` bulb, stepped inner architrave beads on frontage windows, single `408` plaque, tile-snapped broken-brick `HOME_spall` (`6 mm` mortar rake) + wet plinth & mosaic tiles, 3D window-pane raindrops, permanent tiled hallway & sealed jambs, single `1.03 m` bottle-green door leaf with split `DOOR_glass` (`visible_shadow=False`) and monotone-cubic `45 kg` hinge `swing()`, smoothed `12`-sided lower `door_green` moulding & satin `brass_bright` hardware, permanent 12-mailbox porch, chipped wet stone steps + seated twin pipe handrails, and 10° frontage interface. |
| [`modules/interior.py`](../opus_build/modules/interior.py) | 1,151 | `mod_interior.blend` | Permanent `#408` Oriental heritage dressing (`0` flown rigs): `trim_edge` corner/rail grime vertex attribute across papered walls, unshadowed `INT_nook_bulb` (`visible_diffuse=False` + MIS), continuous solid right hallway wall with mounted `福` plaque, dark oxblood lacquered rosewood wainscoting, darkened Chinese lattice fretwork arch, scalloped glass sconces, translucent `shade_silk` lamp glow on palm, connected plum-bough wallpaper, locked ink-wash scrolls, blue-and-white porcelain, curled coffee-table paperback & tea props, furniture-clear crocheted lace, herringbone teak, frozen kitchenette (Lock #2), and scanned furniture. |
| [`modules/ground.py`](../opus_build/modules/ground.py) | 468 | `mod_ground.blend` | Dark wet Mong Kok bitumen road with unified `chop()` wet-tarmac ribbons (`f1150_hot 32.2% / 16` vs Gold `31.1% / 16`, `road 540 = 16.28`), courtyard + `THRESH` puddles before `#408`, open gutter mirrors in gold, red & emerald (`41.5%` connected, `3.49%` emerald), zero kerb holes, stone kerbs, Geometry-Nodes-instanced `200×100 mm` Eco-Pavers, wet dark cast-iron `渠務署 DSD` storm drains, permanent non-blocking pedestrian kerb guardrail west of `#408`'s steps, and painted lane markings. |
| [`modules/farside.py`](../opus_build/modules/farside.py) | 309 | `mod_farside.blend` | Far side of the street: furnished `GOLDEN DRAGON` & street shops (Kam Wah Cafe, siu mei roast shop, pawn alley, Wing On pharmacy with lit dispensary shelves & staff), stained grey-cream tong lau upper facades, recessed rooms behind far windows, and AC banks. |
| [`modules/nearside.py`](../opus_build/modules/nearside.py) | 59 | `mod_nearside.blend` | Near-side shop corridor extending past `#408` along the walking path (reusing `farside` facade builders). |
| [`modules/distance.py`](../opus_build/modules/distance.py) | 244 | `mod_distance.blend` | Deep `285 m` Mong Kok urban canyon running a quarter-kilometre in both directions for Shot 05 (Street Corridor & Hawker Stalls) depth and atmospheric perspective. |
| [`modules/canopy.py`](../opus_build/modules/canopy.py) | 374 | `mod_canopy.blend` | Overhead Hong Kong neon canopy solved from hero sightlines: plumb `海鮮酒家 / JENEY LOBSTER SEAFOOD` unified incandescent crimson 12-sided channel neon (`g/r 0.3057`, `36,477` px, `english_to_tube_gap_mm = 141.8`) with flush backlit emerald subtitle, slim weathered green borders & 3D water runs, `金龍酒家`, passive struck brass `永興大押` coin & isolated double-loop gourd neon, sign-top fluorescent lamps, trusses, and conduit. |
| [`modules/stalls.py`](../opus_build/modules/stalls.py) | 525 | `mod_stalls.blend` | Bustling sidewalk hawker stalls: stainless steel carts with seated chocks, sagging striped PVC tarps, bare hanging eave bulbs, steaming pots, 180° front-facing egg-waffle racks, backlit menu boards, permanent kerbside seafood crates from `f1`, and street clutter. |
| [`modules/vehicles.py`](../opus_build/modules/vehicles.py) | 261 | `mod_vehicles.blend` | Street traffic orchestrator placing moving & parked taxis (`47` vehicles + `5` parked scooters, including `TX3` double-pass & drivers at the wheel with braking spray and 3D rain drops/runs), buses, and scooters along `core/drive.py` trajectories. |
| [`modules/taxi.py`](../opus_build/modules/taxi.py) | 1,645 | *(imported by `vehicles`, `people`)* | Subdivision-surface **Toyota Crown Comfort YXS10** Hong Kong red taxi + folded-in photorealistic **Hero Taxi Driver** (`9.43` unanimous `3/3` lookdev sign-off): articulated fingers gripping the steering wheel at ten-and-two (`driver_hands_on_wheel = 2`), dedicated `cab_driver_*` skin/cloth/hair shaders, rooted Hair Curves (`7.4 mm`), `0.8 W` cabin fill, wet cherry lacquer with lower-door road grime, wheel-arch wrap-around bumpers, whole `0°`-gap wheel arches, blazing square lamps, ruby tails, panel shut lines, GN rain beads, chrome fender mirrors, silver hubcaps, and wiper arc. |
| [`modules/buses.py`](../opus_build/modules/buses.py) | 342 | *(imported by `vehicles`)* | Subdivision-surface red-top Hong Kong public light bus and KMB-style double-decker bus (with upper-deck interior details) populating the Shot 05 (Street Corridor & Hawker Stalls) canyon. |
| [`modules/people.py`](../opus_build/modules/people.py) | 1,030 | `mod_people.blend` | Pedestrians (`129`), cab drivers, separated hawker queues & natural 1–3 person alley clumps leaving `2.5–4.5 m` bare wet setts between groups (`Shot 04` `3–0` A/B sweep), working street vendors (`VENDOR_near` damp forelocks), varied stride/head poses, `HERO` wet translucent rain capes & cloth hoods, fitted canvas coats, swaying umbrellas (`35`), and carried crates (all collision-checked across 1,800 frames). |
| [`modules/body.py`](../opus_build/modules/body.py) | 466 | `mod_body.blend` | First-person POV body: Reebok ZigTech hourglass-last chunky-lug trail boots (`12 mm` lug / `10 mm` notch, raised cuff showing laces, tongue & arch waist) and washed 4K twill cargo trousers **ONLY** (relaxed outward-splayed seated knees `2.10%/2.13%` at `f78`, `0.000 mm` look-down foot slide; strictly zero torso/arms/hands). |
| [`modules/atmos.py`](../opus_build/modules/atmos.py) | 477 | `mod_atmos.blend` | Instanced physical raindrops, slimmed upper-canyon sky rain & doorway rain/splashes (`6` splash scatters), Geometry Nodes `RasterizePoints` OpenVDB tyre mist (`mod_atmos` `8.23 MB`), `0.55 m/s` tread-kick wheel spray, layered wavelet-turbulence hawker steam plumes, wispy vehicle exhaust, and street haze. |

#### Build, Render, Post-Processing, QA & Audio (`opus_build/{render,post,checks}/` & `audio/` — 20 files, `3,689 LOC`)
| File | LOC | Pipeline Stage | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`render/final.sh`](../opus_build/render/final.sh) | 142 | End-to-End Orchestrator | Single entry point (`final.sh <round> [--fast \| --gate \| --cpu]`). Holds `flock` lock, claims named GPU reservations via `vram.sh`, runs Stage 0 art, Stage 1 12-worker parallel build, Stage 2 master assembly + hybrid `.tx` cache, overlaps GPU shooting & rear-proof with **hardened overlapped CPU metering (`1s` early-abort watch)** and 24-slice CPU audit, grades EXRs + `presharp` pass, and releases GPUs on exit. |
| [`render/build.py`](../opus_build/render/build.py) | 90 | Stage 1 (Library Build) | Checks `manifest.stale()`, builds `lib_materials.blend` first, then spawns up to `BUILD_WORKERS=12` (`-t 16`) headless Blender processes to build dirty `mod_*.blend` Zstd libraries atomically. |
| [`render/assemble.py`](../opus_build/render/assemble.py) | 110 | Stage 2 (Master Assembly) | Links all 12 `//mod_*.blend` collections + `core/rig.py` into `publish/master.blend` (`5.80 s`) with Cycles OptiX, Blackman-Harris `1.0 px`, GPU OIDN `ACCURATE`, and 16-bit multilayer EXR settings. |
| [`render/shoot.sh`](../opus_build/render/shoot.sh) / [`shoot.py`](../opus_build/render/shoot.py) | 34 / 133 | Stage 3 (GPU Render) | Dynamic shared-queue RTX 4090 OptiX shooter (`vram.sh`-aware, hybrid `.tx` cache + `policy_digest()` active on every still) rendering frames to EXR (`768 spp` interiors / `256 spp` exteriors), checking `core/patches.py` relief coverage per frame, and skipping unchanged frames whose manifest + render-code + `.tx` policy stamp already matches. |
| [`render/meter.sh`](../opus_build/render/meter.sh) / [`meter.py`](../opus_build/render/meter.py) | 41 / 71 | Stage 3 (Pre-Metering) | Multi-worker tiny-render pass (`.tx`-cached, `policy_digest()` & `render/shoot.py`-stamped, `EXIT` trap cleanup) running overlapped on CPU (`HK_METER_OVERLAP=1`, `exposure_metered_on = CPU`) across the timeline to build the smooth indoor-to-outdoor `post/exposure.json` schedule before grading. |
| [`render/vram.sh`](../opus_build/render/vram.sh) | 88 | GPU Scheduler Helper | Reserves GPUs cleanly by name through `llmctl gpu reserve --force --nest` / `release` (evicting and restoring local LLMs safely across gateway restarts) and selects the card with most free VRAM. |
| [`render/proof_rear.py`](../opus_build/render/proof_rear.py) | 55 | Stage 3 (Sign Proof) | Renders a well-lit inspection still (`proof_seafood_rear.exr`) of the rear of the hero seafood neon sign directly from `master.blend` to prove opaque corroded steel backing. |
| [`post/grade.py`](../opus_build/post/grade.py) | 281 | Stage 4 (Linear Grade) | Blender-bundled `OpenImageIO` + `numpy` linear-EXR filmic grader (zero-NaN assertion, timeline exposure curve, subtle physiological blink darkening, `4:4:4` chroma-full JPEG output, honest `0.12` acutance, and `--no-sharpen` mode for `presharp_micro.json`) run parallel via `xargs`. |
| [`checks/audit.py`](../opus_build/checks/audit.py) | 899 | Stage 5 (99-Check Gate) | Opens `master.blend` directly, launches a 24-slice sweep (`AUDIT_WORKERS=24`, `-t 4`), precomputes expected micropolygon relief rays before the `--ready` handshake, and fails non-zero on any flown set piece (hardened `flown()` verifying all `2,408` static architecture objects across `1,800` frames), driver skin/hair grounding (`cab_driver_*`, `7.4 mm`), shader AO/light-path/driver/Z-fighting/wheel-arch-gap/kerb-void/light-budget/asset-lock/OCIO/hybrid-`.tx`-cache/`WHOLE`-scan-strays/`RasterizePoints`/lace-clearance/micropolygon-coverage/pinned-photometric-gate/no-hands/EXR-stamp violation. |
| [`checks/sweep.py`](../opus_build/checks/sweep.py) | 329 | Stage 5 (1,800f BVH) | Single stride-1 pass over all 1,800 frames (sharded across 24 slices, `121.6 s`) checking vehicle/pedestrian/umbrella/crate/door/POV BVH collisions, `0.000 mm` look-down foot slide, rear-axle slip (`0.062°`), camera clearance (`0.198 m`), and `533/533` hero-sign visibility rays across all 4 frames (`f470/f540/f906/f1060`). |
| [`checks/report.py`](../opus_build/checks/report.py) / [`crops.py`](../opus_build/checks/crops.py) | 157 / 122 | Stage 5 (Visual QA) | Validates EXRs, enforces `24/24` pinned Gold-vs-render photometric gates (`photometrics.json`, incl. `hero sign crimson g/r = 0.3057`, `road 540 = 16.28`, `f1150_hot = 32.2% / 16`, real-street `door glass 90/76/25.94/84` & `hall glass 116/69/19.29`), composites exterior & interior contact sheets, embeds honest `presharp_micro.json` (`--presharp` + `drawn_by_grade`), and cuts 12 native-grid 1:1 surface crops (`surface_crops_1to1.png`/`.jpg`). |
| [`checks/optics_ab.py`](../opus_build/checks/optics_ab.py) / [`road.py`](../opus_build/checks/road.py) | 131 / 29 | Stage 5 (Optics A/B & Road Mask) | Runs labeled head-to-head glare/grain A/B benchmarks (`Fog Glow`, `Film Grain 35 mm Portra 400`, thinned OIIO) and extracts true depth-pass carriageway masks for road reflection gates. |
| [`checks/motion.py`](../opus_build/checks/motion.py) / [`record.py`](../opus_build/checks/record.py) | 102 / 24 | Stage 5 (`--gate` & Provenance) | Verifies temporal flicker (`< 1.8%`) and synthetic `+3%` blink detection across 1,800 graded frames using `cv2.INTER_CUBIC` head-pose warps (`322/322` caught, `1.583%` max global flicker, `4/4` exterior beats `ok: true` on R20 `056b98e`), and stamps final SHA-256 hashes of stills, clips, and audit results into `publish/manifest.json`. |
| [`audio/build_noir_audio.py`](../audio/build_noir_audio.py) | 851 | Spatial Audio Mastering | Generates `Qwen3-TTS-12Hz-1.7B` (VoiceDesign + Base; Kokoro fallback; ElevenLabs `"Stern 2"` approved reference read) Film Noir VO (Hungarian `Jeney`), mixes 36 CC0/PD Hong Kong field recordings synced 1:1 to `camera_timeline.json`, and masters via two-pass `ffmpeg` EBU R128 (`-16.0 LUFS`). |

---

## Rendering, Color Grading & Spatial Film Noir Audio Pipeline

### Cycles GPU Rendering & Color Management
- **Engine & Hardware:** **Blender 5.3.1 Cycles** *(upgraded from Blender 5.2.6 LTS; unlocks Cycles Glass Dispersion, Rough Anisotropic Glass, improved thin-triangle baking, and the Compositor Effects Stack)* running on Dual NVIDIA RTX 4090 (48 GiB VRAM each) with Cycles **OptiX** + GPU **OpenImageDenoise (`ACCURATE`)**, scheduled via a dynamic lock-file worker queue (`opus_build/render/shoot.sh`).
- **Color Pipeline Evaluation (`OpenDRT` vs. `AgX`):** Benchmarking MIT-licensed [`jedypod/open-display-transform`](https://github.com/jedypod/open-display-transform) (`OpenDRT v1.0.0 Umbra Rec.1886`) against Blender's built-in `AgX Punchy` and `R10 Custom` via `PyOpenColorIO` confirmed `OpenDRT Umbra` preserves crisp high-dynamic-range night neon without milky bloom veils or `#408` wood shadow crush (`i03 p10 = 14` vs Gold `12`).

### Spatial Film Noir Voiceover & CC0/PD Hong Kong Soundscape ([`audio/build_noir_audio.py`](../audio/build_noir_audio.py))
- **Voiceover (`--vo-engine qwen3` default, PR #18 & PR #20):** Local **`Qwen3-TTS-12Hz-1.7B-VoiceDesign` + `1.7B-Base`** locked to **Cast A (`Marlowe Smoky`)** natural-paced gravelly Film Noir detective delivery synced to the `14.40 s` door timeline, with 24 kHz studio ribbon-mic EQ, dark-room plate reverb, gentle sidechain ducking, and smooth Hungarian pronunciation of `"Jeney"` (retaining Kokoro ONNX `0.78 * am_onyx + 0.22 * bm_george` as `--vo-engine kokoro` fallback).
- **36 Ear-Verified CC0 / Public Domain Field Recordings ([`audio/cc0_library/SOURCES_LICENSE.json`](../audio/cc0_library/SOURCES_LICENSE.json)):** Real Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet tyre pass-bys, Kowloon horns, Cantonese street chatter (stereo-panned passing trajectories), hawker ambience, indoor-to-outdoor rain transitions, wooden door latch/creak foley, and frame-locked footsteps synced 1:1 to `camera_timeline.json`.
- **Mastering:** Two-pass `ffmpeg` EBU R128 loudness normalization to **`-16.0 LUFS` / `-1.5 dBTP`** (`48 kHz`, 24-bit stereo).
