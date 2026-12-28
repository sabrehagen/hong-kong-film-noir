# Architecture reference

The full engineering detail behind the [README](../README.md): how the build is layered, why it is built that way, and what every file does. Counts and figures are as of round Opus-R18 (`769fccd` / `ee98ac6`). The simplified figures live in the README; the dependency graphs below are the complete versions.

## Build flow (`opus_build/`)

After a 12-round Neon track (`v2-R1` → `v2-R12`) established modern Blender 5.2.6 engineering practices (slashing `20,990 → 2,327` objects via Geometry Nodes, Zstd compression, and `0` raytraced shader AO), we ran a clean-sheet benchmark where **`Claude Opus 5.6 (xhigh)`** built a fresh modular generator under [`opus_build/`](../opus_build/) from scratch. After 2 hill-climb rounds (`Opus-R2`), the clean-sheet architecture beat 12-round Neon **unanimously 3–0** (`7.94` vs `7.39` Visual; `9.43` vs `9.25` Technical) and became the sole production codebase (**55 Python files + 4 Bash orchestrators = 17,431 LOC**, plus **756 LOC** in [`audio/build_noir_audio.py`](../audio/build_noir_audio.py)).

### Diagram 1 — Deterministic 6-Layer Python-to-Film Build & Render Pipeline

Every build runs headlessly through [`opus_build/render/final.sh`](../opus_build/render/final.sh) with zero manual Blender GUI state. Once `publish/master.blend` is assembled, GPU rendering, **overlapped CPU exposure pre-metering (`0s` wall-time overhead)**, sign-rear proof, bounce continuity proofs, and the 24-slice 1,800-frame CPU BVH collision audit all execute **concurrently** (`24m 43s` total `--fast` wall time at R18):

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
        MATS["core/mats.py (2,400 LOC) -> publish/lib_materials.blend (390/400 mats, Zstd)"]
        RIG["core/rig.py (192 LOC) -> EYE Camera, World & 66 Physical Lights"]
    end

    subgraph L3["Layer 3: Parallel Headless Blender Module Builders (render/build.py, 12 Workers)"]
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

    subgraph L5["Layer 5: Dual RTX 4090 OptiX Rendering, Overlapped CPU Metering & Grading"]
        direction LR
        SHOOT["render/shoot.sh + render/shoot.py (10x 1080p 768/256 spp Multilayer EXR + .tx policy_digest)"]
        METER["render/meter.sh + meter.py (Overlapped CPU, 0s wait) + proof_rear.py + bounce.py"]
        GRADE["post/grade.py (8-way OIIO Linear Grade, 4:4:4 JPEG & Honest 0.12 Acutance)"]
    end

    subgraph L6["Layer 6: Automated 102-Check QA, 24 Gates, Motion & Spatial Noir Audio"]
        direction LR
        AUDIT["checks/audit.py + checks/sweep.py (102 Checks, 24-Slice 1800f BVH & Precomputed Relief Rays)"]
        REPORT["checks/report.py + crops.py (--presharp) + motion.py (--gate) + record.py"]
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
    BUILDER --> FAST["Automated Gate: final.sh --fast (10x 1080p 4:4:4 Stills + presharp + 102 Checks / 24 Gates)"]
    FAST -->|"Audit FAIL"| BUILDER

    FAST -->|"102/102 PASS"| J1["Blind Judge 1: GPT-6.3-Astra (high) + Blind A/B + XHigh Cross-Review"]
    FAST -->|"102/102 PASS"| J2["Blind Judge 2: Claude Opus 5.6 (XHigh) + Full-Mesh Cross-Review & Meta-Audit"]
    FAST -->|"102/102 PASS"| J3["Blind Judge 3: Gemini Neon (XHigh) + Full-Mesh Cross-Review & Meta-Audit"]

    J1 --> GATE{"Dual-Axis Gate (fidelity/ visual-hill-climb): Visual >= 9.50 AND Tech >= 9.50?"}
    J2 --> GATE
    J3 --> GATE

    GATE -->|"FAIL: Synthesize Ranked Visual + Axis B Deficits"| SPEC
    GATE -->|"PASS"| FULLGATE["Release Verification: final.sh --gate (1,800f Motion & Blink QA)"]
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
- **Parallel 12-Worker Headless Library Builds (`render/build.py`, `ee98ac6`):** Splitting the scene into `lib_materials.blend` (`390/400` materials) + 12 independent `mod_*.blend` Zstd libraries lets `BUILD_WORKERS=12` (`-t 16` per worker) build all 12 modules concurrently (scheduling slowest modules `people`, `interior`, `ground`, `canopy`, `vehicles`, `home`, `body`, `farside` first) while keeping `master.blend` assembly down to `~8.6 s`.
- **Overlapped CPU Metering & Fast `--fast` Iteration (`render/final.sh`, `2813950` / `ee98ac6`):** Look-dev rounds run `final.sh --fast` (`24m 43s` total wall time at R18 for all 10 `1920×1080` stills at `768 spp` indoors / `256 spp` exteriors, sign-rear proof, bounce proofs, parallel OIIO grading, 1:1 native-grid crops, and concurrent 1,800-frame CPU BVH audit). `HK_METER_OVERLAP=1` (`METER_DEVICE=CPU`, 2×64 `nice` threads) runs exposure metering concurrently with GPU stills for `0s` wall-time overhead and synchronizes via `wait "$METER_PID"` strictly before `gradeall`, while full 1,800-frame `854×480` motion-clip rendering (`~66 min`) is reserved for `--gate` release candidates.
- **Deterministic AST-Closure Provenance (`core/manifest.py`):** Every `.blend` library, EXR frame stamp, and round scorecard is bound by SHA-256 digests under `fcntl` file locks — preventing silent stale-cache reuse even when a helper module like `modules/taxi.py` or `modules/home.py` is imported by another builder.
- **Zero-GUI Reproducibility & 102-Check Architectural Hygiene (`checks/audit.py`, `ee98ac6`):** Every mesh, shader, procedural sign, fitted garment, Hair Curves scalp, Mantaflow OpenVDB sequence, `RasterizePoints` tyre mist, cloth drape, gait curve, and vehicle trajectory lives in git-tracked Python. `audit.py` splits the 1,800-frame BVH sweep across `AUDIT_WORKERS=24` slices (`-t 4`, `97.8 s`), precomputes expected micropolygon relief rays (`want_relief`) while the GPUs render before the `--ready` handshake, and enforces `102/102` checks plus `24/24` automated photometric gates (including the owner-approved crimson g/r ceiling `[0.27, 0.36]`, measured `0.3105`): zero raytraced `ShaderNodeAmbientOcclusion`, zero `ShaderNodeLightPath` tricks, zero drivers, zero coincident Z-fighting faces, zero taxi wheel-arch gaps (`0°`), zero kerb look-down void patches, deceleration-only brake lamp physics, `<= 6` diffuse-only fills, locked CC0 asset hashes (`core/assets.lock.json`), SHA-256 hybrid `.tx` texture cache parity + `texcache.policy_digest()` provenance bound into every EXR `frame_key()`, `manifest.metering()`, and `render/bounce.py` `proof_key()`, zero stray `.tx` copies of the `11` whole-read displacement/detail scans (`core/texcache.py WHOLE`, Check #102), end-to-end OIIO decode of every texture, `core/patches.py` EXR pass-index & depth rendered-coverage verification (`100%`) on all 5 Cycles micropolygon relief sheets, `< 0.12` stop dual-endpoint light continuity (`bounce.py`, `porch_in 0.0053` stop, `partition_up 0.1073` stop), and `0` collisions across all 1,800 frames.
- **Honest Micro-Texture Pipeline & `4:4:4` Grading (`post/grade.py` + `checks/crops.py --presharp`):** `post/grade.py` writes `4:4:4` chroma-full JPEGs (preserving thin neon tube cores without `4:2:0` colour bleed) with an honest `0.12` acutance pass. `render/final.sh presharp` grades the same EXRs with `--no-sharpen` and writes `presharp_micro.json` via `checks/crops.py --presharp`, which `checks/report.py` embeds into `photometrics.json` (`micro_texture_presharp` and `drawn_by_grade`) so judges see raw render micro-texture separately from grading acutance.
- **Visual Hill-Climb Full-Mesh XHigh Harness (`fidelity/`):** Starting with `Opus-R17` and expanded in `Opus-R18`, round verification runs under the `visual-hill-climb` harness stored in [`fidelity/`](../fidelity/): [`fidelity/locks.md`](../fidelity/locks.md) and [`fidelity/locks.json`](../fidelity/locks.json) encode the 7 mandatory project locks (including the owner-approved `[0.27, 0.36]` crimson g/r ceiling), [`fidelity/pairs.json`](../fidelity/pairs.json) defines the verified 10-shot Region Atlas for deterministic per-region luminance/colour/micro-texture telemetry, and [`fidelity/ledger.jsonl`](../fidelity/ledger.jsonl) records accepted round scores, 30-vote order-swapped blind A/B tallies, full-mesh XHigh adversarial cross-review + Stage B meta-audit verdicts (`0` open confirmed P0s in R18; `88%–94%` upheld on `GPT-6.3-Astra XHigh`'s review with `0` unsafe fixes), and parameter deltas (intermediate per-round evidence packs live in gitignored `fidelity/rounds/`).
- **Planned `Opus-R19` Static `#408` Shell Refactor:** Currently `#408` uses flown doorway/hallway set pieces (`HALL_partition`, `HALL_porch_*`, `HALL_steps_right`, `268` off-camera moves) verified by `render/bounce.py` (where `partition_up` sits at `0.1073` vs the `0.12` stop limit). `Opus-R19` plans to unify `#408` into a single physically static architectural shell, removing set-piece swaps and `partition_up` bounce ceiling pressure entirely, while hardening overlapped CPU metering provenance (`device` stamp, `shoot.py` in `manifest.metering()`, and early-fail detection) ahead of a fresh `--gate` 1,800-frame motion pass.

### Complete Python & Orchestrator Architecture Reference (`55` Python Files + `4` Bash Scripts, `18,187 LOC` incl. audio)

#### Core Contracts, Kinematics, Art & Libraries (`opus_build/core/` — 25 files, `7,381 LOC`)
| File | LOC | Inputs -> Outputs | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`core/world.py`](../opus_build/core/world.py) | 338 | Pure data (no `bpy`) -> Coordinate contract | Single source of truth for street geometry, `#408` footprint, shot frame indices (`1..1800`), curb/lane coordinates, and resolution (`1920×1080 @ 30 fps`). |
| [`core/paths.py`](../opus_build/core/paths.py) | 23 | Filesystem roots -> Constants | Confines all generated outputs strictly inside `opus_build/` (`publish/`, `assets/tex/`, `stills/`) using repo-relative portable resolution. |
| [`core/signs_data.py`](../opus_build/core/signs_data.py) | 140 | Pure data -> Sign specs | Declarative registry of every readable exterior sign, lightbox, printed card, and neon tube (`海鮮酒家 / JENEY LOBSTER SEAFOOD`, `金龍酒家`, `永興大押`, shops). |
| [`core/vendor.py`](../opus_build/core/vendor.py) | 37 | Vendored CC0 directories -> File list | Inventories read-only Poly Haven, AmbientCG, grime, MakeHuman (`mpfb`), and OpenVDB inputs for provenance hashing. |
| [`core/manifest.py`](../opus_build/core/manifest.py) | 223 | Python AST + assets -> `publish/manifest.json` | Transitive AST import-closure (`closure()`), SHA-256 tree hashing, `fcntl` stage locks, `texcache.policy_digest()` binding in `frame_key()` & `metering()`, and EXR/grade invalidation (`RENDER_CODE` vs `GRADE_CODE`). |
| [`core/texcache.py`](../opus_build/core/texcache.py) | 97 | Master textures -> `publish/.tx/*.tx` | Builds and SHA-256-verifies Blender 5.3.1 hybrid tiled mipmapped `.tx` texture caches (`maketx`, `2,748 MB` across `273` images; active on every hero still), enforces `WHOLE` scan exclusions (`strays()` = `0` across `11` whole-read scans), and computes `policy_digest()` provenance. |
| [`core/water.py`](../opus_build/core/water.py) | 89 | Pure `numpy` -> Sessile drops & runs | Unified physical 3D raindrop and vertical run mesh generator (no `bpy`) shared across neon sign faces, `#408` window panes, and vehicles. |
| [`core/gait.py`](../opus_build/core/gait.py) | 340 | Pure `numpy` -> Camera & foot curves | Computes 1,800-frame POV camera path, vestibulo-ocular stabilization, gaze-led saccadic turns, seated-to-standing curve, 12 physiological blinks, and zero-slide footstep planner. |
| [`core/shake.py`](../opus_build/core/shake.py) | 58 | `assets/shake/walk.json` -> Micro-motion | Applies CC0 `camera_shakify` hand-held walking optical micro-motion onto the POV camera trajectory while preserving hero-shot framing. |
| [`core/drive.py`](../opus_build/core/drive.py) | 162 | Pure `numpy` -> Vehicle kinematics | `C2`-smooth rear-axle trajectory solver & body yaw/pitch kinematics (including smooth `KF 3627` pull-away) ensuring `< 0.1°` max rear-axle slip for moving street traffic. |
| [`core/timeline.py`](../opus_build/core/timeline.py) | 50 | `core/gait.py` -> `camera_timeline.json` | Exports frame-accurate beats, door swing, indoor/outdoor transition, footsteps, and look-down timestamps for `audio/build_noir_audio.py`. |
| [`core/geo.py`](../opus_build/core/geo.py) | 503 | `numpy` arrays -> `bpy` mesh datablocks | High-speed vectorized vertex/face/UV/normal accumulator and F-curve animation helpers (zero slow `bpy.ops` mesh edits). |
| [`core/nt.py`](../opus_build/core/nt.py) | 107 | Node specs -> Shader & GeoNodes trees | Terse deterministic builder for Blender 5.3 / 5.2 shader graphs and Geometry Nodes trees. |
| [`core/patches.py`](../opus_build/core/patches.py) | 86 | EXR `IndexOB` + `Depth` -> Rendered coverage | Verifies that all 5 Cycles micropolygon relief sheets (`ROAD_asphalt`, `KERB_hero`, `HOME_spall`, `INT_tabletop`, `DOOR_paint`) actually appear at expected pixel depths in rendered EXRs. |
| [`core/kit.py`](../opus_build/core/kit.py) | 589 | `signs_data` + stroke JSONs -> Street meshes | Shared procedural kit for slim 12-sided joined-length neon tubes, struck brass coin (`coin.otf`), rear glass standoffs, steel trusses, opaque rear casings, shopfronts, windows, shutters, and instanced AC units. |
| [`core/art.py`](../opus_build/core/art.py) | 348 | `signs_data` + fonts -> `assets/tex/*.png, *.json` | Stage 0 host Python (`PIL`/`cv2`) generator painting exterior weathered sign artwork, flush emerald subtitle alpha mask, `sg_cards` printed-card atlas, decals, and neon tube centerline stroke maps. |
| [`core/art_home.py`](../opus_build/core/art_home.py) | 631 | Fonts + procedural brushes -> `assets/tex/home_*.png` | Stage 0 host Python painter for `#408` interior textures: aged ivory plum-blossom (`梅花`) wallpaper, ink-wash scrolls, blue-and-white porcelain, tear-off calendar, `福` plaque, and weathered tiles. |
| [`core/mats.py`](../opus_build/core/mats.py) | 2,400 | `assets/tex/*` + CC0 packs -> `lib_materials.blend` | Single source of truth for every PBR shader in the film (`390/400` materials, `-1` slot reclaimed via unified incandescent `neon_red`: passive `gold_leaf`, flush backlit emerald `JENEY LOBSTER SEAFOOD` neon, wet cherry taxi lacquer + lower-door road grime, unified `chop()` wet-tarmac ribbons & open gutter mirrors, `6 mm` raked spall mortar & glistening Shot 06 mosaic, edge-worn door paint, satin `brass_bright` hardware, rolled Dispersion/Anisotropic wired glass, translucent wet `HERO` rain capes, 4K washed twill, dark oxblood lacquer). |
| [`core/rig.py`](../opus_build/core/rig.py) | 192 | `world` + `gait` -> Scene camera, world & lights | Centralized `EYE` camera, night sky/haze world shader, and the sole physical light rig (`66` lights incl. `115 W` `pawn_spot`, focused `facade_near`, sign-top `LAMP_bank_v`/`LAMP_mingwah_l`, `6` diffuse-only fills, `0.215 m` min light gap, zero per-shot light animation). |
| [`core/heads.py`](../opus_build/core/heads.py) | 100 | CC0 MakeHuman (`mpfb`) -> Heads & Hair Curves | Cuts anatomically grounded street heads from CC0 MakeHuman geometry and roots `38` native Blender Hair Curves heads (`717k` strands). |
| [`core/garments.py`](../opus_build/core/garments.py) | 221 | MakeHuman CC0 `.mhclo` -> Fitted clothes | Fits real MakeHuman Community CC0 garments (cargo jeans, work shirts, canvas coats) in pure NumPy onto posed street figures and POV legs. |
| [`core/cloth.py`](../opus_build/core/cloth.py) | 227 | Blender cloth solver -> `assets/cloth/*.npz` | Pre-simulates self-colliding physical PVC rain ponchos and draped cloth hoods without interpenetration or hair pokes. |
| [`core/fluid.py`](../opus_build/core/fluid.py) | 200 | Zero-`bpy.ops` Mantaflow -> OpenVDB sequences | Bakes looping multi-frame Mantaflow OpenVDB hawker steam (with wavelet turbulence) and taxi exhaust plumes via `cache_type='REPLAY'` (`8` volumes). |
| [`core/fetch.py`](../opus_build/core/fetch.py) | 132 | `core/assets.lock.json` -> Verified CC0 maps | Deterministically fetches and SHA-256-verifies locked 4K CC0 Poly Haven, AmbientCG, Cleveland Museum, and MakeHuman assets over plain HTTP. |
| [`core/props.py`](../opus_build/core/props.py) | 88 | CC0 Poly Haven scans -> Linked meshes | Imports scanned heritage furniture and street props with local transforms while overriding all shaders from `lib_materials.blend`. |

#### Scene Module Builders (`opus_build/modules/` — 14 files, `6,977 LOC` -> 12 Published `mod_*.blend` Libraries)
| File | LOC | Published Library / Role | Scene Ownership |
| :--- | ---: | :--- | :--- |
| [`modules/home.py`](../opus_build/modules/home.py) | 604 | `mod_home.blend` | `#408` building shell: living room walls, tile-snapped broken-brick `HOME_spall` (`6 mm` mortar rake, `-1.67 → +0.29 EV`) + wet plinth & mosaic tiles, 3D window-pane raindrops, tiled hallway, `1.15 mm` door-wire chipped bottle-green frosted diamond-wire double door with satin `brass_bright` hardware, clean wet threshold (zero `worn_top` water cutouts), porch, feathered wet steps (`-0.01 EV`), and 10° frontage interface. |
| [`modules/interior.py`](../opus_build/modules/interior.py) | 1,177 | `mod_interior.blend` | `#408` Oriental heritage dressing: narrow symmetrical foyer, dark oxblood lacquered rosewood wainscoting, connected Chinese lattice fretwork arch, scalloped glass sconces, translucent silk lamp glow on palm, plum wallpaper, restored ink-wash scrolls, blue-and-white porcelain, curled coffee-table paperback & tea props, furniture-clear crocheted lace, herringbone teak, kitchenette, and scanned furniture. |
| [`modules/ground.py`](../opus_build/modules/ground.py) | 471 | `mod_ground.blend` | Dark wet Mong Kok bitumen road with unified `chop()` wet-tarmac ribbons (`f1150_hot 15/24`, `Shot 05 dEV -0.81 → -0.27`), open gutter mirrors in gold, red & emerald, zero kerb holes, stone kerbs, Geometry-Nodes-instanced `200×100 mm` Eco-Pavers, `渠務署 DSD` storm drains, pedestrian kerb railings, and painted lane markings. |
| [`modules/farside.py`](../opus_build/modules/farside.py) | 309 | `mod_farside.blend` | Far side of the street: furnished `GOLDEN DRAGON` & street shops (Kam Wah Cafe, siu mei roast shop, pawn alley, Wing On pharmacy with lit dispensary shelves & staff), stained grey-cream tong lau upper facades, recessed rooms behind far windows, and AC banks. |
| [`modules/nearside.py`](../opus_build/modules/nearside.py) | 59 | `mod_nearside.blend` | Near-side shop corridor extending past `#408` along the walking path (reusing `farside` facade builders). |
| [`modules/distance.py`](../opus_build/modules/distance.py) | 244 | `mod_distance.blend` | Deep `285 m` Mong Kok urban canyon running a quarter-kilometre in both directions for Shot 05 (Street Corridor & Hawker Stalls) depth and atmospheric perspective. |
| [`modules/canopy.py`](../opus_build/modules/canopy.py) | 373 | `mod_canopy.blend` | Overhead Hong Kong neon canopy solved from hero sightlines: plumb `海鮮酒家 / JENEY LOBSTER SEAFOOD` unified incandescent crimson 12-sided channel neon (`g/r 0.3105`) with flush backlit emerald subtitle, slim weathered green borders & 3D water runs, `金龍酒家`, passive struck brass `永興大押` coin & double-loop gourd, sign-top fluorescent lamps (`LAMP_bank_v`, `LAMP_mingwah_l`), trusses, and conduit. |
| [`modules/stalls.py`](../opus_build/modules/stalls.py) | 528 | `mod_stalls.blend` | Bustling sidewalk hawker stalls: stainless steel carts, sagging striped PVC tarps, brighter bare hanging eave bulbs, steaming pots, 180° front-facing egg-waffle racks, backlit menu boards, and street clutter. |
| [`modules/vehicles.py`](../opus_build/modules/vehicles.py) | 258 | `mod_vehicles.blend` | Street traffic orchestrator placing moving & parked taxis (with drivers at the wheel, braking spray & 3D rain drops/runs), buses, and scooters along `core/drive.py` trajectories. |
| [`modules/taxi.py`](../opus_build/modules/taxi.py) | 776 | *(imported by `vehicles`, `people`)* | Subdivision-surface **Toyota Crown Comfort YXS10** Hong Kong red taxi rebuilt nose-to-tail: wet cherry lacquer with lower-door road grime, shoulder crease & moulded rubbing strips, whole `0°`-gap wheel arches, blazing square lamps, ruby tails, human driver at the wheel, panel shut lines, GN rain beads, chrome fender mirrors, lit interior cab, silver hubcaps, and wiper arc. |
| [`modules/buses.py`](../opus_build/modules/buses.py) | 342 | *(imported by `vehicles`)* | Subdivision-surface red-top Hong Kong public light bus and KMB-style double-decker bus (with upper-deck interior details) populating the Shot 05 (Street Corridor & Hawker Stalls) canyon. |
| [`modules/people.py`](../opus_build/modules/people.py) | 977 | `mod_people.blend` | Pedestrians (`143`), cab drivers, separated hawker queues, working street vendors, varied stride/head poses, `HERO` wet translucent rain capes & cloth hoods, fitted canvas coats, swaying umbrellas (`46`), and carried crates (all collision-checked across 1,800 frames). |
| [`modules/body.py`](../opus_build/modules/body.py) | 432 | `mod_body.blend` | First-person POV body: stitched trail boots and washed 4K twill cargo trousers **ONLY** (raised seated knees, wet cuff taper + zero-slide look-down boots; strictly zero torso/arms/hands). |
| [`modules/atmos.py`](../opus_build/modules/atmos.py) | 427 | `mod_atmos.blend` | Instanced physical raindrops & splashes, Geometry Nodes `RasterizePoints` OpenVDB tyre mist (`mod_atmos` `5.66 MB`), `0.55 m/s` tread-kick wheel spray, layered wavelet-turbulence hawker steam plumes, wispy vehicle exhaust, and street haze. |

#### Build, Render, Post-Processing, QA & Audio (`opus_build/{render,post,checks}/` & `audio/` — 21 files, `3,829 LOC`)
| File | LOC | Pipeline Stage | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`render/final.sh`](../opus_build/render/final.sh) | 165 | End-to-End Orchestrator | Single entry point (`final.sh <round> [--fast \| --gate \| presharp]`). Holds `flock` lock, claims named GPU reservations via `vram.sh`, runs Stage 0 art, Stage 1 12-worker parallel build, Stage 2 master assembly + hybrid `.tx` cache, overlaps GPU shooting/rear-proof/bounce with **overlapped CPU metering (`0s` overhead)** and 24-slice CPU audit (`24m 43s` `--fast`), grades EXRs + `presharp` pass, and releases GPUs on exit. |
| [`render/build.py`](../opus_build/render/build.py) | 90 | Stage 1 (Library Build) | Checks `manifest.stale()`, builds `lib_materials.blend` first, then spawns up to `BUILD_WORKERS=12` (`-t 16`) headless Blender processes to build dirty `mod_*.blend` Zstd libraries atomically. |
| [`render/assemble.py`](../opus_build/render/assemble.py) | 110 | Stage 2 (Master Assembly) | Links all 12 `//mod_*.blend` collections + `core/rig.py` into `publish/master.blend` with Cycles OptiX, Blackman-Harris `1.0 px`, GPU OIDN `ACCURATE`, and 16-bit multilayer EXR settings. |
| [`render/shoot.sh`](../opus_build/render/shoot.sh) / [`shoot.py`](../opus_build/render/shoot.py) | 34 / 133 | Stage 3 (GPU Render) | Dynamic shared-queue RTX 4090 OptiX shooter (`vram.sh`-aware, hybrid `.tx` cache + `policy_digest()` active on every still) rendering frames to EXR (`768 spp` interiors / `256 spp` exteriors), checking `core/patches.py` relief coverage per frame, and skipping unchanged frames whose manifest + render-code + `.tx` policy stamp already matches. |
| [`render/meter.sh`](../opus_build/render/meter.sh) / [`meter.py`](../opus_build/render/meter.py) | 26 / 70 | Stage 3 (Pre-Metering) | Multi-worker tiny-render pass (`.tx`-cached, `policy_digest()`-stamped) running overlapped on CPU (`HK_METER_OVERLAP=1`, `2×64` `nice` threads, `0s` wall-time overhead) across the timeline to build the smooth indoor-to-outdoor `post/exposure.json` schedule before grading. |
| [`render/vram.sh`](../opus_build/render/vram.sh) | 88 | GPU Scheduler Helper | Reserves GPUs cleanly by name through `llmctl gpu reserve` / `release` (evicting and restoring local LLMs safely across gateway restarts) and selects the card with most free VRAM. |
| [`render/proof_rear.py`](../opus_build/render/proof_rear.py) | 55 | Stage 3 (Sign Proof) | Renders a well-lit inspection still (`proof_seafood_rear.exr`) of the rear of the hero seafood neon sign directly from `master.blend` to prove opaque corroded steel backing. |
| [`render/bounce.py`](../opus_build/render/bounce.py) | 197 | Stage 3 (Light Continuity) | Renders `.tx`-cached dual-endpoint frame pairs (`proof_key()` binding scene, code & `texcache.policy_digest()`, with strict shard `part_faults()` validation) across every off-camera set-piece transition to verify `< 0.12` stop max tile luminance jump (`bounce.json`; `porch_in 0.0053` stop, `guardrail_in 0.0115` stop, `partition_up 0.1073` stop). |
| [`post/grade.py`](../opus_build/post/grade.py) | 281 | Stage 4 (Linear Grade) | Blender-bundled `OpenImageIO` + `numpy` linear-EXR filmic grader (zero-NaN assertion, timeline exposure curve, subtle physiological blink darkening, `4:4:4` chroma-full JPEG output, honest `0.12` acutance, and `--no-sharpen` mode for `presharp_micro.json`) run 8-way parallel via `xargs`. |
| [`checks/audit.py`](../opus_build/checks/audit.py) | 891 | Stage 5 (102-Check Gate) | Opens `master.blend` directly, launches a 24-slice sweep (`AUDIT_WORKERS=24`, `-t 4`), precomputes expected micropolygon relief rays before the `--ready` handshake, and fails non-zero on any shader AO/light-path/driver/Z-fighting/wheel-arch-gap/kerb-void/light-budget/asset-lock/OCIO/hybrid-`.tx`-cache/`WHOLE`-scan-strays/`RasterizePoints`/lace-clearance/micropolygon-coverage/photometric-gate/continuity/no-hands/EXR-stamp violation. |
| [`checks/sweep.py`](../opus_build/checks/sweep.py) | 368 | Stage 5 (1,800f BVH) | Single stride-1 pass over all 1,800 frames (sharded across 24 slices, `97.8 s`) checking vehicle/pedestrian/umbrella/crate/door/POV BVH collisions, `0.000 mm` look-down foot slide, rear-axle slip, camera clearance, and `533/533` hero-sign visibility rays. |
| [`checks/report.py`](../opus_build/checks/report.py) / [`crops.py`](../opus_build/checks/crops.py) | 157 / 122 | Stage 5 (Visual QA) | Validates EXRs, enforces `24/24` Gold-vs-render photometric gates (`photometrics.json`, incl. owner-approved `[0.27, 0.36]` crimson g/r ceiling, connected gutter mirrors, emerald flux & Shot 05 `f1150_hot`), composites exterior & interior contact sheets, embeds honest `presharp_micro.json` (`--presharp` + `drawn_by_grade`), and cuts 12 native-grid 1:1 surface crops (`surface_crops_1to1.png`/`.jpg`). |
| [`checks/optics_ab.py`](../opus_build/checks/optics_ab.py) / [`road.py`](../opus_build/checks/road.py) | 131 / 29 | Stage 5 (Optics A/B & Road Mask) | Runs labeled head-to-head glare/grain A/B benchmarks (`Fog Glow`, `Film Grain 35 mm Portra 400`, thinned OIIO) and extracts true depth-pass carriageway masks for road reflection gates. |
| [`checks/motion.py`](../opus_build/checks/motion.py) / [`record.py`](../opus_build/checks/record.py) | 102 / 24 | Stage 5 (`--gate` & Provenance) | Verifies temporal flicker (`< 2%`) and blink timing across 1,800 graded frames in `--gate` mode, and stamps final SHA-256 hashes of stills, clips, and audit results into `publish/manifest.json`. |
| [`audio/build_noir_audio.py`](../audio/build_noir_audio.py) | 756 | Spatial Audio Mastering | Generates `Qwen3-TTS-12Hz-1.7B` (VoiceDesign + Base; Kokoro fallback) Film Noir VO (Hungarian `Jeney`), mixes 36 CC0/PD Hong Kong field recordings synced 1:1 to `camera_timeline.json`, and masters via two-pass `ffmpeg` EBU R128 (`-16.0 LUFS`). |

---

## Rendering, Color Grading & Spatial Film Noir Audio Pipeline

### Cycles GPU Rendering & Color Management
- **Engine & Hardware:** **Blender 5.3.1 Cycles** *(upgraded from Blender 5.2.6 LTS; unlocks Cycles Glass Dispersion, Rough Anisotropic Glass, improved thin-triangle baking, and the Compositor Effects Stack)* running on Dual NVIDIA RTX 4090 (48 GiB VRAM each) with Cycles **OptiX** + GPU **OpenImageDenoise (`ACCURATE`)**, scheduled via a dynamic lock-file worker queue (`opus_build/render/shoot.sh`).
- **Color Pipeline Evaluation (`OpenDRT` vs. `AgX`):** Benchmarking MIT-licensed [`jedypod/open-display-transform`](https://github.com/jedypod/open-display-transform) (`OpenDRT v1.0.0 Umbra Rec.1886`) against Blender's built-in `AgX Punchy` and `R10 Custom` via `PyOpenColorIO` confirmed `OpenDRT Umbra` preserves crisp high-dynamic-range night neon without milky bloom veils or `#408` wood shadow crush (`i03 p10 = 14` vs Gold `12`).

### Spatial Film Noir Voiceover & CC0/PD Hong Kong Soundscape ([`audio/build_noir_audio.py`](../audio/build_noir_audio.py))
- **Voiceover (`--vo-engine qwen3` default, PR #18 & PR #20):** Local **`Qwen3-TTS-12Hz-1.7B-VoiceDesign` + `1.7B-Base`** locked to **Cast A (`Marlowe Smoky`)** natural-paced gravelly Film Noir detective delivery synced to the `14.40 s` door timeline, with 24 kHz studio ribbon-mic EQ, dark-room plate reverb, gentle sidechain ducking, and smooth Hungarian pronunciation of `"Jeney"` (retaining Kokoro ONNX `0.78 * am_onyx + 0.22 * bm_george` as `--vo-engine kokoro` fallback).
- **36 Ear-Verified CC0 / Public Domain Field Recordings ([`audio/cc0_library/SOURCES_LICENSE.json`](../audio/cc0_library/SOURCES_LICENSE.json)):** Real Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet tyre pass-bys, Kowloon horns, Cantonese street chatter (stereo-panned passing trajectories), hawker ambience, indoor-to-outdoor rain transitions, wooden door latch/creak foley, and frame-locked footsteps synced 1:1 to `camera_timeline.json`.
- **Mastering:** Two-pass `ffmpeg` EBU R128 loudness normalization to **`-16.0 LUFS` / `-1.5 dBTP`** (`48 kHz`, 24-bit stereo).
