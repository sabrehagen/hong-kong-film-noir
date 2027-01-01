# Architecture reference

The full engineering detail behind the [README](../README.md): how the build is layered, why it is built that way, and what every file does. Counts and figures are as of round Opus-R26 (`c0b805d`). The simplified figures live in the README; the dependency graphs below are the complete versions.

## Build flow (`opus_build/`)

After a 12-round Neon track (`v2-R1` → `v2-R12`) established modern Blender 5.2.6 engineering practices (slashing `20,990 → 2,327` objects via Geometry Nodes, Zstd compression, and `0` raytraced shader AO), we ran a clean-sheet benchmark where **`Claude Opus 5.6 (xhigh)`** built a fresh modular generator under [`opus_build/`](../opus_build/) from scratch. After 2 hill-climb rounds (`Opus-R2`), the clean-sheet architecture beat 12-round Neon **unanimously 3–0** (`7.94` vs `7.39` Visual; `9.43` vs `9.25` Technical) and became the sole production codebase (**58 Python files + 4 Bash orchestrators = 27,437 LOC**, plus **931 LOC** in [`audio/build_noir_audio.py`](../audio/build_noir_audio.py)).

### Diagram 1 — Deterministic 6-Layer Python-to-Film Build & Render Pipeline

Every build runs headlessly through [`opus_build/render/final.sh`](../opus_build/render/final.sh) with zero manual Blender GUI state. Once `publish/master.blend` is assembled (with permanent static `#408` geometry — `2,413` static architecture objects and `0` flown set-piece rigs), GPU rendering, **hardened overlapped CPU exposure pre-metering (`exposure_metered_on = CPU`, 1s early-abort watch)**, sign-rear proof, and the 24-slice 1,800-frame CPU BVH collision audit all execute **concurrently**. The GPUs are released as soon as the rear proof is done; grading, the optics A/B and the executable owner locks then run on the CPUs alone:

```mermaid
flowchart TB
    subgraph L1["Layer 1: Shared Contracts, Pure-NumPy Kinematics & 2D Art (Host Python)"]
        direction LR
        C_SPEC["core/world.py · core/paths.py · core/signs_data.py · core/vendor.py"]
        C_KIN["core/gait.py · core/drive.py · core/geo.py · core/kit.py · core/nt.py"]
        C_ASSET["core/heads.py · core/cloth.py · core/fluid.py · core/props.py"]
        C_ART["Stage 0 Parallel 2D Art: core/art.py + core/art_home.py -> assets/tex/*"]
    end

    subgraph L2["Layer 2: Shared PBR Material Library & Physical Light Rig"]
        direction LR
        MATS["core/mats.py (2,942 LOC) -> publish/lib_materials.blend (396 materials, all in scene, Zstd)"]
        RIG["core/rig.py (201 LOC) -> EYE Camera, World & 64 Physical Lights"]
    end

    subgraph L3["Layer 3: Parallel Headless Blender Module Builders (render/build.py, 12 Workers)"]
        direction LR
        M_ARCH["Static Architecture (2,413 obs, 0 flown): home · interior · ground · nearside · farside · distance"]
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
        SHOOT["render/shoot.sh + render/shoot.py (10x 1080p 768/256 spp Multilayer EXR + .tx policy_digest + hkFrameSHA256 via core/pass_schema.py)"]
        METER["render/meter.sh + meter.py (Overlapped CPU, 1s abort watch) + proof_rear.py"]
        GRADE["post/grade.py (32-way OIIO Linear Grade, 4:4:4 JPEG & Honest 0.12 Acutance)"]
    end

    subgraph L6["Layer 6: Automated 101-Check QA, 24 Pinned Gates, Owner Locks, Motion & Spatial Noir Audio"]
        direction LR
        AUDIT["checks/audit.py + checks/sweep.py (101 Checks, 2,413 Static Obs, 24-Slice 1800f BVH & cos>0.06 Relief)"]
        REPORT["checks/report.py + crops.py (--presharp) + motion.py (INTER_CUBIC 322/322) + record.py"]
        LOCKS["checks/lock_verify.py (8/8 Owner Locks vs fidelity/lock_pins.json) + checks/compare_local.py (round against round)"]
        AUDIO["core/timeline.py -> camera_timeline.json -> audio/build_noir_audio.py (-16 LUFS)"]
        DELIVERY["checks/delivery.py (Finished Mix & Film Proof, 28/28 Self-Tests)"]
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
    REPORT -->|"Graded stills"| LOCKS
    ASM -->|"master.blend"| LOCKS
    C_KIN --> AUDIO
    REPORT --> AUDIO
    AUDIO --> DELIVERY
```

### Diagram 2 — Multi-Model Hill-Climbing, Blind Tri-Judge & PR Release Loop

No model grades its own work in isolation. Every round runs through automated geometric/pixel verification first, then faces three independent model families running strictly blind at maximum reasoning tier before the next engineering spec is synthesized:

```mermaid
flowchart LR
    GOLD["Gold References (GPT-6.3-Astra): hk_v2 Exterior & hk_interior_v1 #408"] --> SPEC
    HUMAN["Human-Eye Reviews & Whole-Scene Systemic Audits"] --> SPEC
    SCOUT["Open-Source Ecosystem Scout (OpenDRT, Camera Shakify, CC0)"] --> SPEC

    SPEC["Unified Round Engineering Spec"] --> BUILDER["Dedicated Builder: Claude Opus 5.6 (xhigh) edits opus_build/"]
    BUILDER --> FAST["Automated Gate: final.sh --fast (10x 1080p 4:4:4 Stills + presharp + 101 Checks / 24 Gates / 8 Executable Locks)"]
    FAST -->|"Audit FAIL"| BUILDER

    FAST -->|"101/101 PASS"| J1["Blind Judge 1: GPT-6.3-Astra (XHigh) + Blind A/B + Cross-Review"]
    FAST -->|"101/101 PASS"| J2["Blind Judge 2: Claude Opus 5.6 (XHigh) + Blind A/B + Cross-Review"]
    FAST -->|"101/101 PASS"| J3["Blind Judge 3: Gemini Neon (XHigh) + Blind A/B + Cross-Review"]

    J1 --> GATE{"Dual-Axis Gate (fidelity/ visual-hill-climb): Visual >= 9.50 AND Tech >= 9.50?"}
    J2 --> GATE
    J3 --> GATE

    GATE -->|"FAIL: Immediately branch next round from sealed prod SHA"| SPEC
    GATE -->|"Async (Isolated Worktree, CPU-only, Non-Blocking)"| ARCHIVE["Async Archive Coordinator: Sealed Stills, Scorecards, GIFs, Ledger + Astra XHigh Glossary/Website + Astra High README/PR"]
    ARCHIVE --> PR["FIFO-Serialized True-Merge GitHub PR (scripts/create_round_pr.sh --auto-merge)"]
    GATE -->|"PASS (Visual >= 9.50 AND Tech >= 9.50)"| FULLGATE["Release Verification: final.sh --gate (1,800f INTER_CUBIC Motion & Blink QA)"]
    FULLGATE --> ARCHIVE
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
- **Parallel 12-Worker Headless Library Builds (`render/build.py`):** Splitting the scene into `lib_materials.blend` (`396` materials, all used in the scene) + 12 independent `mod_*.blend` Zstd libraries lets `BUILD_WORKERS=12` (`-t 16` per worker) build all 12 modules concurrently (scheduling slowest modules `people`, `interior`, `ground`, `canopy`, `vehicles`, `home`, `body`, `farside` first) while keeping `master.blend` assembly down to `7.24 s` (`438.68 MB` Zstd total across `3,352` objects).
- **Hardened Static `#408` Architecture (`Opus-R19` → `Opus-R26`, Lock #8, `2,413` Static Objects / `0` Flown):** Starting in `Opus-R19` and hardened across the entire built city in `Opus-R20` (`53e6384`), `#408` is one permanent, physically solid single-door apartment corridor and facade with **zero flown set-piece rigs** (`flown_set_pieces = 0`). `checks/audit.py`'s `flown()` check inspects every non-mover object across the entire scene (`2,413` static architecture objects — `HOME_*`, `INT_*`, `GUARDRAIL`, `STALL_*`, `FAR_*`, `NEAR_*`, `DIST_*`, etc.), verifying zero actions, NLA tracks, drivers, constraints, shape-key animations, and moving parents across all `1,800` frames (only `DOOR_main_hinge`/`DOOR_main`/`DOOR_paint`/`DOOR_glass` may rotate on the door hinge using `home.py:swing()`'s monotone-cubic `45 kg` hinge physics). The real Hong Kong street refracts directly through the frosted pebbled wired door glass (`DOOR_glass` split with `visible_shadow = False`; `o.visible_transmission = False` on the 4 bare helper alley lamps in `core/rig.py`, zero dispersion, zero proxy lorry; `door glass 96/64/27.54/86`, `hall glass 123/55/19.19`).
- **Hardened Overlapped CPU Metering, `--fast` Policy & `1,800`-Frame Motion Proof (`render/final.sh`, `checks/motion.py`):** Standard hill-climbing rounds (including `Opus-R26`) run `final.sh --fast` (10 `1920×1080` stills at `768 spp` indoors / `256 spp` exteriors, sign-rear proof, parallel OIIO grading, 1:1 native-grid crops, and concurrent 1,800-frame CPU BVH audit). `HK_METER_OVERLAP=1` (`METER_DEVICE=CPU`, 2×64 `nice` threads) overlaps exposure metering with GPU stills, stamps `"device": "CPU"` into `post/exposure.json` (`metrics.json`: `exposure_metered_on = CPU`), hashes `render/shoot.py` inside `manifest.metering()`, polls `$METER_PID` every 1 second to abort immediately on failure, cleans temporary files in `meter.sh`'s `EXIT` trap, and synchronizes strictly before `gradeall`. In `Opus-R20`, `checks/motion.py` upgraded its head-pose warp to `cv2.INTER_CUBIC` (`056b98e`) to eliminate bilinear highlight bleed into dark medians on `-4/6` neighbors, passing the full 1,800-frame motion proof (`322/322` / `100%` synthetic `+3%` blink injections caught, `max_global_flicker_pct = 1.583% < 1.8%`, all `4/4` exterior beats `ok: true`, published as `v0.11-opus-r20-motion-gate`). Per `AGENTS.md`, future `--gate` runs are reserved for release-candidate sign-off (both panel means `≥ 9.50`) or explicit owner request.
- **Deterministic AST-Closure Provenance (`core/manifest.py`):** Every `.blend` library, EXR frame stamp, exposure schedule (`manifest.metering()`), and round scorecard is bound by SHA-256 digests under `fcntl` file locks — preventing silent stale-cache reuse even when a helper module like `modules/taxi.py` or `modules/home.py` is imported by another builder.
- **Zero-GUI Reproducibility & 101-Check Architectural Hygiene (`checks/audit.py`, `core/patches.py`):** Every mesh, shader, procedural sign, fitted garment, Hair Curves scalp (`43` heads / `1,143,054` strands including hero taxi drivers), Mantaflow OpenVDB sequence, `RasterizePoints` tyre mist, cloth drape, Cut 7 gait curve, and vehicle trajectory lives in git-tracked Python. `audit.py` splits the 1,800-frame BVH sweep across `AUDIT_WORKERS=24` slices (`-t 4`, `194.2 s`), precomputes expected micropolygon relief rays (`want_relief`) while the GPUs render before the `--ready` handshake, and enforces `101/101` checks plus `24/24` pinned-by-name photometric gates (including `hero sign crimson g/r = 0.330` in `[0.27, 0.36]` across `33,888` px, `road 540 = 15.34` under a `17.50` ceiling, `english_to_tube_gap_mm = 141.2`, and `f1150_hot = 34.2% / 13` vs Gold `31.1% / 16`): zero flown set pieces across all `2,413` static architecture objects, zero raytraced `ShaderNodeAmbientOcclusion`, zero `ShaderNodeLightPath` tricks, zero drivers, zero coincident Z-fighting faces, zero taxi wheel-arch gaps (`0°`), `driver_hands_on_wheel = 2` & driver hair rooted `7.4 mm`, zero kerb look-down void patches, deceleration-only brake lamp physics, `<= 6` diffuse-only fills (`64` total lights), locked CC0 asset hashes (`core/assets.lock.json`), SHA-256 hybrid `.tx` texture cache parity + `texcache.policy_digest()` provenance bound into every EXR `frame_key()` and `manifest.metering()`, zero stray `.tx` copies of the `11` whole-read displacement/detail scans (`core/texcache.py WHOLE`), end-to-end OIIO decode of every texture, `core/patches.py` EXR pass-index & depth rendered-coverage verification (`99%–100%`) with `cos > 0.06` grazing (`< 3.4°`) and shutter-aware door-swing sliver guards on all 5 Cycles micropolygon relief sheets, `SIGN_SEAFOOD` `533/533` face & `75/75` English rays clear at `f470/f540/f906/f1060`, and `0` collisions/pokes/hits/voids across all 1,800 frames.
- **Honest Micro-Texture Pipeline & `4:4:4` Grading (`post/grade.py` + `checks/crops.py --presharp`):** `post/grade.py` writes `4:4:4` chroma-full JPEGs (preserving thin neon tube cores without `4:2:0` colour bleed) with an honest `0.12` acutance pass. `render/final.sh presharp` grades the same EXRs with `--no-sharpen` and writes `presharp_micro.json` via `checks/crops.py --presharp`, which `checks/report.py` embeds into `photometrics.json` (`micro_texture_presharp` and `drawn_by_grade`) so judges see raw render micro-texture separately from grading acutance.
- **Visual Hill-Climb Harness (`fidelity/`):** Round verification runs under the `visual-hill-climb` harness stored in [`fidelity/`](../fidelity/): [`fidelity/locks.md`](../fidelity/locks.md) and [`fidelity/locks.json`](../fidelity/locks.json) encode the **10 mandatory project locks** (including Lock #8 `static_408_architecture`, Lock #9 `cinema_walking_motion_blur` and Lock #10 hawker steam), eight of which are executable through [`fidelity/lock_pins.json`](../fidelity/lock_pins.json), [`fidelity/pairs.json`](../fidelity/pairs.json) defines the verified 10-shot Region Atlas for deterministic per-region luminance/colour/micro-texture telemetry, and [`fidelity/ledger.jsonl`](../fidelity/ledger.jsonl) records accepted round scores (`9.39` Visual / `9.71` Tech in R26 with `10/10` shots improved and a `24–5–1` win–loss–tie blind A/B against R25), human-caught defects that passed the judges (`human_escapes`), Phase 2 cross-family adversarial cross-review verdicts (unanimous `0/0/0` P0s), and parameter deltas (intermediate per-round evidence packs live in gitignored `fidelity/rounds/`).
- **`Opus-R26` Scene and Check Changes:**
  - **Water as a sheet:** the pools in front of `#408` are a single layer, but the shader treated them as the face of a solid block of glass. Light coming back up from the bricks met the inside of that block and was trapped, so the bricks showed as black rectangles. The `water` material in [`core/mats.py`](../opus_build/core/mats.py) now uses `1 / ior` on the back face. With lighter wet brick, the Shot 05 footway moved from `-0.81` to `-0.28 EV` against Gold, and the Shot 06 one from `-0.61` to `-0.01 EV`.
  - **Rain as lenses:** each drop on the living-room window was an open shell. Seen at a slant it reflected the warm room, which put red and orange flecks on the glass. `soles()` in [`core/water.py`](../opus_build/core/water.py) closes every drop and run with a flat underside. The pane starts from `5,500` drops per square metre, before the runs clear their own paths. Red-orange points fell from `31.6` to `2.2` per 10,000 px, the same as Gold.
  - **Taxi roof:** the raised rail that ran all round the roof in R24 and R25 is gone. `doorway()` and `seated()` in [`modules/taxi.py`](../opus_build/modules/taxi.py) press a low drip channel into the skin over the doors, and nothing crosses the front or rear glass. R25's rear pillar is unchanged.
  - **Tail lamps and splash:** `lamp_well()` and `lamp_lens()` build stepped reflectors and ribbed lenses for each lamp. The front wheel in Shot 01 now throws a low fan of separate drops. An earlier trial that read as haze was rejected.
  - **Overhead signs:** `well()` in [`modules/canopy.py`](../opus_build/modules/canopy.py) cuts the coin's square hole with a bevelled lip, and the bat's ribs are thicker glass (`13 mm` to `18 mm`). `shoe()` and `wall_plate()` close the `22` loose ends in Shot 03 (`20` girder ends and two guy rods). `transformers()` bolts the two cases to the back of `海鮮酒家`.
  - **People:** `sculpt()` in [`core/heads.py`](../opus_build/core/heads.py) shapes the jaw, temples and neck. In [`modules/people.py`](../opus_build/modules/people.py), `feathered()` and `burns()` thin the hairline, `cowl()` lays a thrown-back hood on the cape, and `hemmed()` gives the hems a loose edge. The scene now has `1,143,054` hairs, from `942,876`.
  - **Grade:** the Shot 01 timing was lifted by about a quarter of a stop, which also moved the front of the taxi from `+0.07` to `+0.30 EV`.
  - **Two renders:** the first `--fast` run passed the audit and every gate but failed Lock #7, because two pixels clipped to white on the bare aluminium bolts behind `海鮮酒家`. The bolts became weathered steel in `52feb49`, and the whole set was rendered again.
  - **Owner locks:** `8/8` PASS with no pin changes, and the self-test caught and restored `33/33` damaged scenes. That report is still saved outside the sealed `lock_report.json`. The sign's standoff and rim still have no executable check.
  - **Region plan:** `compare_local` passed `10/10` for the first time, but `plan_local.json` declares every shot global, so an undeclared change cannot fail it. `compare_rounds` uses real regions and passes only Shot 04 and i02, with `150` changed tiles outside the plan (from `238`). It also flags the Shot 05 road, where the ochre patch lost fine detail. Both plans were again written after the render.
  - **Run time (same dual-4090 host):** `--fast` took `1,746 s`, against `1,509 s` in R25, and the collision sweep `194.2 s`, against `127.6 s`.
- **`Opus-R25` Scene and Check Changes:**
  - **Shadow cast, not painted:** `海鮮酒家` has R22's sign shader again. Cycles casts the shadow on the wet board, and `letter_light()` in [`core/mats.py`](../opus_build/core/mats.py) only adds a faint crimson rim (`aura .48`, `reach .061`). `kit.FLOAT` is `(.046, .099)`, `17%` closer to the board than R22. Only the black pawn gourd keeps a painted shade, at `80%` strength with a blurred edge, because a cast shadow cannot show inside its glow.
  - **Taxi rear pillar:** R24's gutter was not the cause, and the silver skin is the same mesh in R23 and R24. Most of the dents were broad noise in the `taxi_silver` shader, which is now almost flat. [`modules/taxi.py`](../opus_build/modules/taxi.py) also smooths the tight turn, doubles the mesh density and reseats the window trim.
  - **Shops with depth:** `stock()` and `carton()` in [`core/kit.py`](../opus_build/core/kit.py) fill shelves with blocks, piles and gaps, and `display()` in [`modules/farside.py`](../opus_build/modules/farside.py) loads the Wing On counters. `bird()` and `strips()` hang ducks, geese, chickens and char siu in the roast shop.
  - **Broken tiles in relief:** `NICKS` in [`modules/home.py`](../opus_build/modules/home.py) draws four small breaks tile by tile with brick set behind them, in place of painted patches. `foot()` lays cement along the wall base, and `tee()` and `pipe_clamp()` add fittings where pipes meet.
  - **Far windows and necks:** `bay()` in [`modules/distance.py`](../opus_build/modules/distance.py) builds eleven lit flats with frames and blinds. `own_neck()` in [`modules/people.py`](../opus_build/modules/people.py) keeps the skin continuous from jaw to collar, where the near vendor had a pale band across the throat.
  - **Lights:** the alley-mouth lamp is now a hooded spot at `420 W` (was a `325 W` point), the far alley lamp drops from `450 W` to `260 W`, and the pharmacy light is warmer and lower (`135 W` to `95 W`). The total is still `64`, with `6` diffuse-only fills.
  - **Sealed before judging:** `post/exposure.json`, `fidelity/pairs.json` and the lock text were committed in `4699b7b` before any judge started. Astra regraded all eleven images from the published EXRs with the sealed files and matched every pixel.
  - **Owner locks:** `8/8` PASS with no pin changes, and the self-test caught and restored `33/33` damaged scenes. That report is still saved outside the sealed `lock_report.json`. No executable check covers the sign's new standoff or rim yet.
  - **Region plan:** `plan.json` was written after the render this time and quotes finished results, so it cannot show what was intended. `compare_rounds` still fails nine of ten shots (`238` changed tiles outside the plan, from `448`), and `plan_local.json` still declares every shot global.
  - **Run time (same dual-4090 host):** `--fast` took `1,509 s`, against `1,429 s` in R24.
- **`Opus-R24` Scene and Check Changes:**
  - **Corner fretwork in neon:** a sign border marked `fret` in [`core/signs_data.py`](../opus_build/core/signs_data.py) is drawn by `fret()` in [`core/kit.py`](../opus_build/core/kit.py) on its own lattice, with an interlocking knot in every corner. Where two tubes cross, one dips behind the other. `fret_border()` bends the glass round the corners and gives it real ends and joints. `金龍酒家 / GOLDEN DRAGON` is the first sign to use it.
  - **Floating letters and their shadow:** `kit.FLOAT` moves the red letters of `海鮮酒家` about a fifth closer to the board and `kit.SINK` hangs them `30 mm` lower, without touching the pinned artwork. `letter_light()` in [`core/mats.py`](../opus_build/core/mats.py) works out where the letters' shadow falls and keeps their red glow out of it. The owner preferred R22's softer shadow, so R25 took this part back.
  - **Steam that rises:** the simulated plume is unchanged. `lifting()` in [`modules/atmos.py`](../opus_build/modules/atmos.py) reshapes it in Geometry Nodes so it billows and thins out upward, and thins it along the line from the cook's face to the lens.
  - **Seated roof gutter:** `perimeter()` and `seated()` in [`modules/taxi.py`](../opus_build/modules/taxi.py) find one closed line round the roof and rest every point of the gutter on the bodywork. The owner has asked for a check of the C-pillar in R25.
  - **Lights:** the porch lamp became a downward spot. The alley lamp went from `230 W` to `325 W`, the hall sconce from `14 W` to `20 W`, and the facade fill over the signs from `560 W` to `350 W`. The total is still `64`, with `6` diffuse-only fills.
  - **Owner locks:** `8/8` PASS on the sealed master, with two pins renewed under owner authority: the kitchen mesh (two smoother clay pots) and the door mesh (a stepped glazing bead). The self-test caught and restored `33/33` damaged scenes. Its report is now saved with the round's local evidence, while `self_test` in the sealed `lock_report.json` is still `null`.
  - **Region plan:** `plan.json` names `37` regions and was written before the render, so `compare_rounds` can fail and does (`448` changed tiles outside the plan). `plan_local.json` still declares every shot global.
  - **Exposure curve:** the sealed commit carried R23's `post/exposure.json`. The curve the R24 stills were graded with is in `23336be`. Nothing yet stops a round from being sealed with uncommitted changes, which is an R25 item.
  - **Run time (same dual-4090 host):** `--fast` took `1,429 s`, against `986 s` in R23.
- **`Opus-R23` Scene and Check Changes:**
  - **Bent-glass sign lettering:** a sign row marked `bent` in [`core/signs_data.py`](../opus_build/core/signs_data.py) is no longer painted. [`core/art.py`](../opus_build/core/art.py) writes it as single strokes, and `bent_letters()` in [`core/kit.py`](../opus_build/core/kit.py) sweeps each length as one thin glass tube, turns both ends back into the board, dips them in black and rests the glass on pegs. `JENEY LOBSTER SEAFOOD` is the first line to use it (`neon_green_english`, `28` lengths of glass).
  - **Checks that follow the glass:** the English-to-border gap is now measured from glass to glass in both [`checks/audit.py`](../opus_build/checks/audit.py) and [`checks/lock_verify.py`](../opus_build/checks/lock_verify.py) (`141.2 mm`). Before, both read it off the painted artwork (`141.8 mm`). The Shot 02 cloth measurement no longer includes paving.
  - **Material cap removed (owner directive):** the audit's two cap checks became one sanity check, which is why the total went from `102` to `101`. Lock #6 no longer sets a ceiling and `render/build.py` no longer stops at `396`. Every material must still come from `lib_materials.blend`.
  - **Owner locks:** `8/8` PASS on the sealed master. The separate `--self-test` run reported `33/33` damaged scenes caught and restored. That result is not stored in the sealed `lock_report.json`, where `self_test` is `null`. Saving it there is an R24 item.
  - **Run time (same dual-4090 host):** `--fast` took `986 s`, against `1,133 s` in R22.
- **`Opus-R22` Hardening, Waves 0–2:**
  - **Wave 0, executable locks and round comparison:** [`checks/lock_verify.py`](../opus_build/checks/lock_verify.py) opens `master.blend` and measures owner locks 1–8 again from the scene, the files on disk and the pixels, imports nothing else of the project, and compares against the pinned reference in `fidelity/lock_pins.json`. It fails closed, and its `--self-test` damages the scene in memory to prove each lock can fail (`8/8` PASS in R22, `58 s`). Locks 9 and 10 are judging instructions and have no executable check. [`checks/compare_local.py`](../opus_build/checks/compare_local.py) compares two rounds on a 12×12 tile grid against a plan written before the render, and always checks locked Crop #8. R22's plan declared every shot as a global change, so its `0` undeclared tiles carry little weight; its one regional flag is Shot 03's board, which the owner asked to be dark.
  - **Wave 1, provenance and speed without changing a pixel:** [`core/pass_schema.py`](../opus_build/core/pass_schema.py) fixes the meaning of the render passes and writes `hkFrameSHA256`, the hash of the complete frame key, into every part of every EXR (`11` keyed, `0` without). The relief probe in `core/patches.py` culls by bounding box first (`140.3 s → 11.1 s`, `12.6×`), `core/art.py` encodes in parallel (`7.4×`), and `checks/optics_ab.py` runs on the CPUs after the GPUs are released.
  - **Wave 2, motion, sound and delivery:** the built-in Cut 7 plan in [`audio/build_noir_audio.py`](../audio/build_noir_audio.py) now carries all `70` footfalls and `4` pass-bys, so a mix made without `--timeline` is bit-identical to one made with it (`SHA-256 985d9808…`). [`checks/delivery.py`](../opus_build/checks/delivery.py) reads the finished mix or film and checks length, loudness, stereo, dropouts, timeline sync and picture-to-mix agreement (`28/28` self-tests in `42.25 s`, `52/52` synthetic dropouts found, `0` false positives).
  - **Run time (same dual-4090 host):** `--fast` went from `1,192 s` in R21 to `1,133 s` with warm caches (`1,171 s` cold), and the GPU lease from about `868 s` to `706 s`, with the owner-lock check included.

### Complete Python & Orchestrator Architecture Reference (`58` Python Files + `4` Bash Scripts, `28,368 LOC` incl. audio)

#### Core Contracts, Kinematics, Art & Libraries (`opus_build/core/` — 26 files, `9,651 LOC`)
| File | LOC | Inputs -> Outputs | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`core/world.py`](../opus_build/core/world.py) | 508 | Pure data (no `bpy`) -> Coordinate contract | Single source of truth for street geometry, permanent static `#408` footprint (`1.36 m` opening, `1.03 m` single door, `1.48 m` corridor), seated knee splay angles, shot frame indices (`1..1800`), curb/lane coordinates, and resolution (`1920×1080 @ 30 fps`). |
| [`core/paths.py`](../opus_build/core/paths.py) | 20 | Filesystem roots -> Constants | Confines all generated outputs strictly inside `opus_build/` (`publish/`, `assets/tex/`, `stills/`) using repo-relative portable resolution. |
| [`core/signs_data.py`](../opus_build/core/signs_data.py) | 140 | Pure data -> Sign specs | Declarative registry of every readable exterior sign, lightbox, printed card, and neon tube (`海鮮酒家 / JENEY LOBSTER SEAFOOD`, `金龍酒家`, `永興大押`, shops), including which lines are written in bent glass and which borders have corner fretwork. |
| [`core/vendor.py`](../opus_build/core/vendor.py) | 118 | Vendored CC0 directories -> File list | Inventories read-only Poly Haven, AmbientCG, grime, MakeHuman (`mpfb`), and OpenVDB inputs for provenance hashing. |
| [`core/manifest.py`](../opus_build/core/manifest.py) | 355 | Python AST + assets -> `publish/manifest.json` | Transitive AST import-closure (`closure()`), SHA-256 tree hashing, `fcntl` stage locks, `texcache.policy_digest()` + `render/shoot.py` binding in `metering()` & `frame_key()`, and EXR/grade invalidation (`RENDER_CODE` vs `GRADE_CODE`). |
| [`core/texcache.py`](../opus_build/core/texcache.py) | 222 | Master textures -> `publish/.tx/*.tx` | Builds and SHA-256-verifies Blender 5.3.1 hybrid tiled mipmapped `.tx` texture caches (`maketx`, `2,856 MB` across `259` cached pictures; active on every hero still), keeps a content-addressed read-only store, enforces `WHOLE` scan exclusions (`strays()` = `0` across `11` whole-read scans), and computes `policy_digest()` provenance. |
| [`core/water.py`](../opus_build/core/water.py) | 112 | Pure `numpy` -> Sessile drops & runs | Unified physical 3D raindrop and vertical run mesh generator (no `bpy`), with closed lenses for water seen through glass (`lens`, `soles()`), shared across neon sign faces, `#408` window panes, and vehicles. |
| [`core/gait.py`](../opus_build/core/gait.py) | 401 | Pure `numpy` -> Camera & foot curves | Computes 1,800-frame Cut 7 POV camera path with monotone-cubic (`_pchip`) and clamped-spline (`_spline`) channels, CMU heavy-walk micro-motion, seated footstool lift & knee splay, vestibulo-ocular stabilization, 12 physiological blinks, and zero-slide footstep planner. |
| [`core/shake.py`](../opus_build/core/shake.py) | 58 | `assets/shake/walk.json` -> Micro-motion | Applies CC0 `camera_shakify` hand-held walking optical micro-motion onto the POV camera trajectory while preserving hero-shot framing. |
| [`core/drive.py`](../opus_build/core/drive.py) | 268 | Pure `numpy` -> Vehicle kinematics | `C2`-smooth rear-axle trajectory solver & body yaw/pitch kinematics (including smooth `KF 3627` pull-away and `TX3` double-pass `pull()` speed law) ensuring `< 0.1°` max rear-axle slip (`0.062°`) for moving street traffic. |
| [`core/timeline.py`](../opus_build/core/timeline.py) | 95 | `core/gait.py` -> `camera_timeline.json` | Exports frame-accurate beats, door swing, indoor/outdoor transition, all `70` footsteps, the four audible pass-bys, and look-down timestamps for `audio/build_noir_audio.py`. |
| [`core/geo.py`](../opus_build/core/geo.py) | 503 | `numpy` arrays -> `bpy` mesh datablocks | High-speed vectorized vertex/face/UV/normal accumulator and F-curve animation helpers (zero slow `bpy.ops` mesh edits). |
| [`core/nt.py`](../opus_build/core/nt.py) | 107 | Node specs -> Shader & GeoNodes trees | Terse deterministic builder for Blender 5.3 / 5.2 shader graphs and Geometry Nodes trees. |
| [`core/pass_schema.py`](../opus_build/core/pass_schema.py) | 149 | Frame key -> EXR header | Fixes what the render passes and the five relief object indices mean (`PASS_SCHEMA_VERSION`), hashes the complete frame key, and writes and reads it as `hkFrameSHA256` in every OpenEXR part. |
| [`core/patches.py`](../opus_build/core/patches.py) | 220 | EXR `IndexOB` + `Depth` -> Rendered coverage | Culls instances by bounding box before ray tests (`12.6×` faster in R22) and verifies that all 5 Cycles micropolygon relief sheets (`ROAD_asphalt`, `KERB_hero`, `HOME_spall`, `INT_tabletop`, `DOOR_paint`) appear at expected pixel depths in rendered EXRs (`99%–100%`), with `cos > 0.06` grazing (`< 3.4°`) and shutter-aware door-swing sliver guards (`cos > 0.24`, `≤ 2.5 px` drift) for static `±1 px` index probes. |
| [`core/kit.py`](../opus_build/core/kit.py) | 858 | `signs_data` + stroke JSONs -> Street meshes | Shared procedural kit for slim 12-sided joined-length neon tubes, single-stroke bent-glass lettering on pegs (`bent_letters()`), corner fretwork borders (`fret()`, `fret_border()`), letter standoff and drop (`FLOAT`, `SINK`), shop shelves stocked with cartons (`stock()`, `carton()`), struck brass coin (`coin.otf`), rear glass standoffs, steel trusses, opaque rear casings, shopfronts, windows, shutters, five variants of each AC unit, and window cages for seven different households. |
| [`core/art.py`](../opus_build/core/art.py) | 535 | `signs_data` + fonts -> `assets/tex/*.png, *.json` | Stage 0 host Python (`PIL`/`cv2`) generator painting exterior weathered sign artwork, single-stroke paths for bent-glass lettering, `sg_cards` printed-card atlas, decals, and neon tube centerline stroke maps. |
| [`core/art_home.py`](../opus_build/core/art_home.py) | 683 | Fonts + procedural brushes -> `assets/tex/home_*.png` | Stage 0 host Python painter for `#408` interior textures: connected hand-brushed plum-bough (`梅花`) wallpaper with non-overlapping petal layout, ink-wash scrolls, blue-and-white porcelain, tear-off calendar, `福` plaque, and weathered tiles. |
| [`core/mats.py`](../opus_build/core/mats.py) | 2,942 | `assets/tex/*` + CC0 packs -> `lib_materials.blend` | Single source of truth for every PBR shader in the film (`396`, all used in the scene): Hero Taxi Driver `cab_driver_*` skin/cloth/hair shaders, `trim_edge` corner/rail wallpaper grime tide, tunable `door_paint` brushwork/soil, zero-dispersion frosted pebbled `door_glass` & `door_green`, passive `gold_leaf`, emerald `neon_green_english` glass, `letter_light()` faint crimson rim behind floating letters, near-black `gourd_enamel`, weathered `cab_red` taxi lacquer + road grime, calmed eastern road/water confetti & `paver` kerb wet film, unified `chop()` wet-tarmac ribbons & open gutter mirrors, wet cast-iron DSD drain grate with worn `iron_worn` lettering, `6 mm` raked spall mortar & Shot 06 mosaic, satin `brass_bright` hardware, translucent wet `HERO` rain capes, heavy-cotton canvas `twill`, frosted `shade_flute` sconce glass, dark oxblood lacquer, and `shade_silk` pleat recovery. |
| [`core/rig.py`](../opus_build/core/rig.py) | 201 | `world` + `gait` -> Scene camera, world & lights | Centralized `EYE` camera, night sky/haze world shader, and the sole physical light rig (`64` lights aligned to static `#408`, MIS enabled for unshadowed `HOME_gooseneck` `36 W` (now a downward spot) & `INT_nook_bulb` `11 W`, `0.8 W` taxi cabin interior fill, re-aimed `facade_far` `z=7.0` / `350 W`, `o.visible_transmission = False` on the 4 bare helper alley lamps, `6` diffuse-only fills, `0.215 m` min light gap, zero per-shot light animation). |
| [`core/heads.py`](../opus_build/core/heads.py) | 194 | CC0 MakeHuman (`mpfb`) -> Heads & Hair Curves | Cuts anatomically grounded street & taxi-driver heads from CC0 MakeHuman geometry, shapes the jaw, temples and neck (`sculpt()`) and roots `43` native Blender Hair Curves heads (`1,143,054` strands, driver hair rooted `7.4 mm`). |
| [`core/garments.py`](../opus_build/core/garments.py) | 221 | MakeHuman CC0 `.mhclo` -> Fitted clothes | Fits real MakeHuman Community CC0 garments (cargo jeans, work shirts, canvas coats) in pure NumPy onto posed street figures and POV legs. |
| [`core/cloth.py`](../opus_build/core/cloth.py) | 235 | Blender cloth solver -> `assets/cloth/*.npz` | Pre-simulates self-colliding physical PVC rain ponchos and draped cloth hoods without interpenetration or hair pokes. |
| [`core/fluid.py`](../opus_build/core/fluid.py) | 204 | Zero-`bpy.ops` Mantaflow -> OpenVDB sequences | Bakes looping multi-frame Mantaflow OpenVDB hawker steam (with wavelet turbulence) and taxi exhaust plumes via `cache_type='REPLAY'` (`8` volumes). |
| [`core/fetch.py`](../opus_build/core/fetch.py) | 214 | `core/assets.lock.json` -> Verified CC0 maps | Deterministically fetches and SHA-256-verifies locked 4K CC0 Poly Haven, AmbientCG, Cleveland Museum, and MakeHuman assets over plain HTTP. |
| [`core/props.py`](../opus_build/core/props.py) | 88 | CC0 Poly Haven scans -> Linked meshes | Imports scanned heritage furniture and street props with local transforms while overriding all shaders from `lib_materials.blend`. |

#### Scene Module Builders (`opus_build/modules/` — 14 files, `11,232 LOC` -> 12 Published `mod_*.blend` Libraries)
| File | LOC | Published Library / Role | Scene Ownership |
| :--- | ---: | :--- | :--- |
| [`modules/home.py`](../opus_build/modules/home.py) | 795 | `mod_home.blend` | Permanent static `#408` building shell (`0` flown rigs): deeper-skirted unshadowed `HOME_gooseneck` bulb, stepped inner architrave beads on frontage windows, single `408` plaque, tile-snapped broken-brick `HOME_spall` (`6 mm` mortar rake), four small recessed breaks (`NICKS`), cement along the wall foot, wet plinth & mosaic tiles, cast pipe tees and clamps, 3D window-pane raindrops, permanent tiled hallway & sealed jambs, single `1.03 m` bottle-green door leaf with split `DOOR_glass` (`visible_shadow=False`), a stepped glazing bead and monotone-cubic `45 kg` hinge `swing()`, stepped `14.5 mm` lower-door moulding, finer `0.725 mm`-radius pane wire, cable sleeves and saddle clips & satin `brass_bright` hardware, permanent 12-mailbox porch, chipped wet stone steps + seated twin pipe handrails, and 10° frontage interface. |
| [`modules/interior.py`](../opus_build/modules/interior.py) | 1,733 | `mod_interior.blend` | Permanent `#408` Oriental heritage dressing (`0` flown rigs): `trim_edge` corner/rail grime vertex attribute across papered walls, unshadowed `INT_nook_bulb` (`visible_diffuse=False` + MIS), continuous solid right hallway wall with mounted `福` plaque, dark oxblood lacquered rosewood wainscoting, darkened Chinese lattice fretwork arch, translucent ten-flute frosted glass sconces on `224 mm` aged-brass wall plates, turned brass table lamps, translucent `shade_silk` lamp glow on an arched palm, porcelain umbrella stand, compact 1960s bentwood armchair with satin arms rubbed at the edges, a celadon teapot with a new round handle (`round_handled()`), small lobed dining-nook lantern over a sparse plum spray, piped cushion & cloth-simulated corduroy pillow, repeating connected plum-bough wallpaper, locked ink-wash scrolls, blue-and-white porcelain, curled coffee-table paperback & tea props, furniture-clear crocheted lace, herringbone teak, frozen kitchenette (Lock #2), and scanned furniture. |
| [`modules/ground.py`](../opus_build/modules/ground.py) | 464 | `mod_ground.blend` | Dark wet Mong Kok bitumen road with unified `chop()` wet-tarmac ribbons (`f1150_hot 34.2% / 13` vs Gold `31.1% / 16`, `road 540 = 15.34`), reflective wet forecourt + `THRESH` puddles before `#408`, open gutter mirrors in gold, red & emerald (`36.9%` connected, `3.42%` emerald), zero kerb holes, stone kerbs, Geometry-Nodes-instanced `200×100 mm` Eco-Pavers, wet dark cast-iron `渠務署 DSD` storm drains (nine bars cast into the frame, `2.6 mm` raised lettering with rounded shoulders), permanent non-blocking pedestrian kerb guardrail in `64/58/46 mm` tube west of `#408`'s steps, and painted lane markings. |
| [`modules/farside.py`](../opus_build/modules/farside.py) | 510 | `mod_farside.blend` | Far side of the street: furnished `GOLDEN DRAGON` & street shops (Kam Wah Cafe, siu mei roast shop with modelled ducks, geese, chickens and char siu, pawn alley, Wing On pharmacy with stocked counters, lit dispensary shelves & staff), stained grey-cream tong lau upper facades, recessed rooms behind far windows, and AC banks. |
| [`modules/nearside.py`](../opus_build/modules/nearside.py) | 59 | `mod_nearside.blend` | Near-side shop corridor extending past `#408` along the walking path (reusing `farside` facade builders). |
| [`modules/distance.py`](../opus_build/modules/distance.py) | 299 | `mod_distance.blend` | Deep `285 m` Mong Kok urban canyon running a quarter-kilometre in both directions for Shot 05 (Street Corridor & Hawker Stalls) depth and atmospheric perspective, and framed, curtained window bays on the tower at the end of the alley. |
| [`modules/canopy.py`](../opus_build/modules/canopy.py) | 605 | `mod_canopy.blend` | Overhead Hong Kong neon canopy solved from hero sightlines: plumb `海鮮酒家 / JENEY LOBSTER SEAFOOD` unified incandescent crimson 12-sided channel neon (`g/r 0.330`, `33,888` px, `english_to_tube_gap_mm = 141.2`) in shielded channels that stand off a dark wet oxblood board with a faint crimson rim and a soft cast shadow, with the English line in bent emerald glass, slim weathered green borders & 3D water runs, `金龍酒家` with corner fretwork in double green neon, passive `永興大押` coin in hand-beaten gold leaf with a bevelled square hole (`well()`) and a redrawn, spill-shielded bat & isolated double-loop gourd neon, sign-top fluorescent lamps, trusses with welded ends and wall plates (`shoe()`, `wall_plate()`), and cables anchored at both ends. |
| [`modules/stalls.py`](../opus_build/modules/stalls.py) | 563 | `mod_stalls.blend` | Bustling sidewalk hawker stalls: stainless steel carts with seated chocks, sagging striped PVC tarps, bare hanging eave bulbs, steaming pots, 180° front-facing egg-waffle racks, backlit menu boards, permanent kerbside seafood crates from `f1`, and street clutter. |
| [`modules/vehicles.py`](../opus_build/modules/vehicles.py) | 421 | `mod_vehicles.blend` | Street traffic orchestrator placing moving & parked taxis (`47` vehicles + `5` parked scooters, including `TX3` double-pass & drivers at the wheel with braking spray and 3D rain drops/runs), buses, and scooters along `core/drive.py` trajectories. |
| [`modules/taxi.py`](../opus_build/modules/taxi.py) | 2,082 | *(imported by `vehicles`, `people`)* | Subdivision-surface **Toyota Crown Comfort YXS10** Hong Kong red taxi + folded-in photorealistic **Hero Taxi Driver** (`9.43` unanimous `3/3` lookdev sign-off): articulated fingers gripping the steering wheel at ten-and-two (`driver_hands_on_wheel = 2`), dedicated `cab_driver_*` skin/cloth/hair shaders, rooted Hair Curves (`7.4 mm`), `0.8 W` cabin fill, wet cherry lacquer with lower-door road grime, wheel-arch wrap-around bumpers, whole `0°`-gap wheel arches, blazing square lamps, ruby tails, panel shut lines, GN rain beads, straight C-pillar and smooth roof dome with one closed rain gutter seated round it, raised twin-ridge bonnet with a proud lip over a chrome grille header and lower foot bar, tapering fender mirrors on rubber boots, convex boot lid, flush pillar beltline, silver hubcaps with brake dust, and wiper arc. |
| [`modules/buses.py`](../opus_build/modules/buses.py) | 342 | *(imported by `vehicles`)* | Subdivision-surface red-top Hong Kong public light bus and KMB-style double-decker bus (with upper-deck interior details) populating the Shot 05 (Street Corridor & Hawker Stalls) canyon. |
| [`modules/people.py`](../opus_build/modules/people.py) | 1,945 | `mod_people.blend` | Pedestrians (`129`), cab drivers, separated hawker queues & natural 1–3 person alley clumps leaving `2.5–4.5 m` bare wet setts between groups (`Shot 04` `3–0` A/B sweep), working street vendors (`VENDOR_near` damp forelocks), varied stride/head poses, `HERO` wet translucent rain capes with broad soft folds & hoods seated on the shoulders, trainers with contrasting soles, fitted canvas coats, swaying umbrellas (`38`), and carried crates (all collision-checked across 1,800 frames). |
| [`modules/body.py`](../opus_build/modules/body.py) | 800 | `mod_body.blend` | First-person POV body: remodelled lugged trail boots (`322 mm` last, toe guard, lace stays & tongue mesh, wider toe-out stance) and heavy charcoal cotton-canvas cargo trousers with flat-plane folds, two-ply hems and stitched flaps **ONLY** (relaxed outward-splayed seated knees `2.09%/2.13%` at `f78`, `0.000 mm` look-down foot slide; strictly zero torso/arms/hands). |
| [`modules/atmos.py`](../opus_build/modules/atmos.py) | 614 | `mod_atmos.blend` | Instanced physical raindrops, slimmed upper-canyon sky rain & doorway rain/splashes (`6` splash scatters), Geometry Nodes `RasterizePoints` OpenVDB tyre mist (`mod_atmos` `9.17 MB`), `0.55 m/s` tread-kick wheel spray that starts as a low thin fan, layered wavelet-turbulence hawker steam plumes that billow and thin out upward (`lifting()`), wispy vehicle exhaust, and street haze. |

#### Build, Render, Post-Processing, QA & Audio (`opus_build/{render,post,checks}/` & `audio/` — 23 files, `7,485 LOC`)
| File | LOC | Pipeline Stage | Architectural Responsibility |
| :--- | ---: | :--- | :--- |
| [`render/final.sh`](../opus_build/render/final.sh) | 183 | End-to-End Orchestrator | Single entry point (`final.sh <round> [--fast \| --gate \| --cpu]`). Holds `flock` lock, claims named GPU reservations via `vram.sh`, runs Stage 0 art, Stage 1 12-worker parallel build, Stage 2 master assembly + hybrid `.tx` cache, overlaps GPU shooting & rear-proof with **hardened overlapped CPU metering (`1s` early-abort watch)** and 24-slice CPU audit, releases the GPUs after the last GPU stage, grades EXRs + `presharp` pass, runs the CPU optics A/B, and verifies the owner locks before sealing. |
| [`render/build.py`](../opus_build/render/build.py) | 95 | Stage 1 (Library Build) | Checks `manifest.stale()`, builds `lib_materials.blend` first, then spawns up to `BUILD_WORKERS=12` (`-t 16`) headless Blender processes to build dirty `mod_*.blend` Zstd libraries atomically. |
| [`render/assemble.py`](../opus_build/render/assemble.py) | 121 | Stage 2 (Master Assembly) | Links all 12 `//mod_*.blend` collections + `core/rig.py` into `publish/master.blend` (`7.24 s`) with Cycles OptiX, Blackman-Harris `1.0 px`, GPU OIDN `ACCURATE`, and 16-bit multilayer EXR settings. |
| [`render/shoot.sh`](../opus_build/render/shoot.sh) / [`shoot.py`](../opus_build/render/shoot.py) | 28 / 170 | Stage 3 (GPU Render) | Dynamic shared-queue RTX 4090 OptiX shooter (`vram.sh`-aware, hybrid `.tx` cache + `policy_digest()` active on every still) rendering frames to EXR (`768 spp` interiors / `256 spp` exteriors), checking `core/patches.py` relief coverage per frame, and skipping unchanged frames whose manifest + render-code + `.tx` policy stamp already matches. |
| [`render/meter.sh`](../opus_build/render/meter.sh) / [`meter.py`](../opus_build/render/meter.py) | 34 / 73 | Stage 3 (Pre-Metering) | Multi-worker tiny-render pass (`.tx`-cached, `policy_digest()` & `render/shoot.py`-stamped, `EXIT` trap cleanup) running overlapped on CPU (`HK_METER_OVERLAP=1`, `exposure_metered_on = CPU`) across the timeline to build the smooth indoor-to-outdoor `post/exposure.json` schedule before grading. |
| [`render/vram.sh`](../opus_build/render/vram.sh) | 448 | GPU Scheduler Helper | Reserves GPUs cleanly by name through `llmctl gpu reserve --force --nest` / `release` (evicting and restoring local LLMs safely across gateway restarts) and selects the card with most free VRAM. |
| [`render/proof_rear.py`](../opus_build/render/proof_rear.py) | 100 | Stage 3 (Sign Proof) | Renders a well-lit inspection still (`proof_seafood_rear.exr`) of the rear of the hero seafood neon sign directly from `master.blend` to prove opaque corroded steel backing. |
| [`post/grade.py`](../opus_build/post/grade.py) | 281 | Stage 4 (Linear Grade) | Blender-bundled `OpenImageIO` + `numpy` linear-EXR filmic grader (zero-NaN assertion, timeline exposure curve, subtle physiological blink darkening, `4:4:4` chroma-full JPEG output, honest `0.12` acutance, and `--no-sharpen` mode for `presharp_micro.json`) run parallel via `xargs`. |
| [`checks/audit.py`](../opus_build/checks/audit.py) | 991 | Stage 5 (101-Check Gate) | Opens `master.blend` directly, launches a 24-slice sweep (`AUDIT_WORKERS=24`, `-t 4`), precomputes expected micropolygon relief rays before the `--ready` handshake, and fails non-zero on any flown set piece (hardened `flown()` verifying all `2,413` static architecture objects across `1,800` frames), driver skin/hair grounding (`cab_driver_*`, `7.4 mm`), shader AO/light-path/driver/Z-fighting/wheel-arch-gap/kerb-void/light-budget/asset-lock/OCIO/hybrid-`.tx`-cache/`WHOLE`-scan-strays/`RasterizePoints`/lace-clearance/micropolygon-coverage/pinned-photometric-gate/no-hands/EXR-stamp violation. |
| [`checks/lock_verify.py`](../opus_build/checks/lock_verify.py) | 1,840 | Stage 5 (Owner Locks) | Layer 0: measures owner locks 1–8 again from the finished scene, files and pixels against `fidelity/lock_pins.json`, fail-closed, independent of the audit and the builders, and writes `lock_report.json` (`8/8` PASS). `--self-test` damages the scene in memory to prove each lock can fail (`33` controls). |
| [`checks/compare_local.py`](../opus_build/checks/compare_local.py) | 517 | Round Comparison | Layer 0: compares two rounds tile by tile against a plan written before the render, flags regions that moved away from Gold, and always checks locked Crop #8. |
| [`checks/delivery.py`](../opus_build/checks/delivery.py) | 426 | Delivery Proof | Reads the finished mix or film itself: duration, `-16 LUFS` loudness and true peak, stereo balance, dropouts, door and footfall sync, clean 1/30 s frame grid, and picture-to-mix agreement. |
| [`checks/sweep.py`](../opus_build/checks/sweep.py) | 425 | Stage 5 (1,800f BVH) | Single stride-1 pass over all 1,800 frames (sharded across 24 slices, `194.2 s`) checking vehicle/pedestrian/umbrella/crate/door/POV BVH collisions, `0.000 mm` look-down foot slide, rear-axle slip (`0.062°`), camera clearance (`0.198 m`), and `533/533` hero-sign visibility rays across all 4 frames (`f470/f540/f906/f1060`). |
| [`checks/report.py`](../opus_build/checks/report.py) / [`crops.py`](../opus_build/checks/crops.py) | 157 / 122 | Stage 5 (Visual QA) | Validates EXRs, enforces `24/24` pinned Gold-vs-render photometric gates (`photometrics.json`, incl. `hero sign crimson g/r = 0.330`, `road 540 = 15.34`, real-street `door glass 96/64/27.54/86` & `hall glass 123/55/19.19`), composites exterior & interior contact sheets, embeds honest `presharp_micro.json` (`--presharp` + `drawn_by_grade`), and cuts 12 native-grid 1:1 surface crops (`surface_crops_1to1.png`/`.jpg`). |
| [`checks/optics_ab.py`](../opus_build/checks/optics_ab.py) / [`road.py`](../opus_build/checks/road.py) | 161 / 29 | Stage 5 (Optics A/B & Road Mask) | Runs labeled head-to-head glare/grain A/B benchmarks on the CPUs only, after the GPUs are released, (`Fog Glow`, `Film Grain 35 mm Portra 400`, thinned OIIO) and extracts true depth-pass carriageway masks for road reflection gates. |
| [`checks/motion.py`](../opus_build/checks/motion.py) / [`record.py`](../opus_build/checks/record.py) | 287 / 66 | Stage 5 (`--gate` & Provenance) | Verifies temporal flicker (`< 1.8%`) and synthetic `+3%` blink detection across 1,800 graded frames using `cv2.INTER_CUBIC` head-pose warps (`322/322` caught, `1.583%` max global flicker, `4/4` exterior beats `ok: true` on R20 `056b98e`), follows every film frame back to its render, and stamps final SHA-256 hashes of stills, clips, audit and lock results into `publish/manifest.json`. |
| [`audio/build_noir_audio.py`](../audio/build_noir_audio.py) | 931 | Spatial Audio Mastering | Generates `Qwen3-TTS-12Hz-1.7B` (VoiceDesign + Base; Kokoro fallback; approved ElevenLabs `"Stern 2"` takes via `--vo-engine elevenlabs`) Film Noir VO (Hungarian `Jeney`), mixes 36 CC0/PD Hong Kong field recordings synced 1:1 to `camera_timeline.json` (or, bit-identically, to the built-in 70-footfall Cut 7 plan), and masters via two-pass `ffmpeg` EBU R128 (`-16.0 LUFS`). |

---

## Rendering, Color Grading & Spatial Film Noir Audio Pipeline

### Cycles GPU Rendering & Color Management
- **Engine & Hardware:** **Blender 5.3.1 Cycles** *(upgraded from Blender 5.2.6 LTS; unlocks Cycles Glass Dispersion, Rough Anisotropic Glass, improved thin-triangle baking, and the Compositor Effects Stack)* running on Dual NVIDIA RTX 4090 (48 GiB VRAM each) with Cycles **OptiX** + GPU **OpenImageDenoise (`ACCURATE`)**, scheduled via a dynamic lock-file worker queue (`opus_build/render/shoot.sh`).
- **Color Pipeline Evaluation (`OpenDRT` vs. `AgX`):** Benchmarking MIT-licensed [`jedypod/open-display-transform`](https://github.com/jedypod/open-display-transform) (`OpenDRT v1.0.0 Umbra Rec.1886`) against Blender's built-in `AgX Punchy` and `R10 Custom` via `PyOpenColorIO` confirmed `OpenDRT Umbra` preserves crisp high-dynamic-range night neon without milky bloom veils or `#408` wood shadow crush (`i03 p10 = 14` vs Gold `12`).

### Spatial Film Noir Voiceover & CC0/PD Hong Kong Soundscape ([`audio/build_noir_audio.py`](../audio/build_noir_audio.py))
- **Voiceover (`--vo-engine qwen3` default, PR #18 & PR #20):** Local **`Qwen3-TTS-12Hz-1.7B-VoiceDesign` + `1.7B-Base`** locked to **Cast A (`Marlowe Smoky`)** natural-paced gravelly Film Noir detective delivery synced to the `14.40 s` door timeline, with 24 kHz studio ribbon-mic EQ, dark-room plate reverb, gentle sidechain ducking, and smooth Hungarian pronunciation of `"Jeney"` (retaining Kokoro ONNX `0.78 * am_onyx + 0.22 * bm_george` as `--vo-engine kokoro` fallback).
- **36 Ear-Verified CC0 / Public Domain Field Recordings ([`audio/cc0_library/SOURCES_LICENSE.json`](../audio/cc0_library/SOURCES_LICENSE.json)):** Real Hong Kong / Tai Kok Tsui / Asian rain, storm drain, wet tyre pass-bys, Kowloon horns, Cantonese street chatter (stereo-panned passing trajectories), hawker ambience, indoor-to-outdoor rain transitions, wooden door latch/creak foley, and frame-locked footsteps synced 1:1 to `camera_timeline.json`.
- **Mastering:** Two-pass `ffmpeg` EBU R128 loudness normalization to **`-16.0 LUFS` / `-1.5 dBTP`** (`48 kHz`, 24-bit stereo).
