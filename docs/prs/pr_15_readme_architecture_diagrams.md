# PR #15: Python Architecture & Mermaid Engineering Build-Flow Diagrams in `README.md`

- **Date:** `2026-12-26` (`+1100`)
- **Author:** Jackson Delahunt (`sabrehagen`)
- **Type:** Engineering Documentation & Visual Architecture Diagrams

## Summary of Changes

Expanded [`README.md`](https://github.com/sabrehagen/hong-kong-film-noir/blob/main/README.md) with a complete, code-grounded **Engineering Architecture & Build Flow** section documenting all **47 Python modules + 4 Bash orchestrators (`12,988 LOC`)** across `opus_build/` and `audio/`:

1. **Mermaid Diagram 1 (`flowchart TB` — Deterministic 6-Layer Python-to-Film Build & Render Pipeline):**
   - **Layer 1:** Shared contracts, pure-NumPy kinematics (`world.py`, `gait.py`, `drive.py`, `geo.py`, `kit.py`, `heads.py`, `cloth.py`, `plumes.py`, `props.py`), and parallel Stage 0 2D artwork (`art.py`, `art_home.py`).
   - **Layer 2:** Centralized PBR material library (`core/mats.py` -> `lib_materials.blend`) and physical camera/world/light rig (`core/rig.py`).
   - **Layer 3:** Parallel 6-worker headless Blender builders (`render/build.py`) emitting 12 independent compressed Zstd `mod_*.blend` libraries (`home`, `interior`, `ground`, `nearside`, `farside`, `distance`, `canopy`, `stalls`, `vehicles` + `taxi.py`/`buses.py`, `people`, `body`, `atmos`).
   - **Layer 4:** Library-linked master scene assembly (`render/assemble.py` -> `publish/master.blend`) and transitive AST import-closure provenance (`core/manifest.py` -> `publish/manifest.json`).
   - **Layer 5:** Concurrent dual-RTX-4090 Cycles OptiX rendering (`shoot.sh`, `meter.sh`, `proof_rear.py`, `bounce.py`) and 8-way OpenImageIO linear grading (`post/grade.py`).
   - **Layer 6:** Automated 82-check architecture/continuity/EXR gate + 1,800-frame CPU BVH collision sweep (`checks/audit.py`, `checks/sweep.py`, `report.py`, `crops.py`, `motion.py`, `record.py`) + frame-locked spatial Film Noir audio (`core/timeline.py` -> `audio/build_noir_audio.py`).
2. **Mermaid Diagram 2 (`flowchart LR` — Multi-Model Hill-Climbing, Blind Tri-Judge & PR Release Loop):**
   - Visualizes Gold References (`GPT-6.3-Astra`), User Human-Eye Reviews, and Open-Source Ecosystem Scouting feeding the Dedicated Builder (`Claude Opus 5.6 xhigh`), the 82-check automated gate, the strictly blind 3-family top-tier judge panel (`GPT-6.3-Astra high`, `Claude Opus 5.6 xhigh`, `Gemini Neon XHigh`), the `>= 9.50` dual-axis release gate, `--gate` 1,800-frame motion QA, and auto-merged PR artifacts.
3. **Mermaid Diagram 3 (`flowchart TD` — Incremental AST-Closure Cache & Selective Rebuild Matrix):**
   - Explains visually why linked `.blend` libraries + AST import-closure invalidation deliver **18x faster iteration** (re-grading EXRs in `~3s`, editing shaders without rebuilding any geometry library, and surgical single-module rebuilds).
4. **Complete Grounded Module Reference Tables (`47` Python files + `4` Bash scripts, `12,988 LOC`):**
   - Maps every single file in `opus_build/core/` (19 files, `5,204 LOC`), `opus_build/modules/` (14 files, `5,127 LOC`), `opus_build/render/` (10 files, `586 LOC`), `opus_build/post/` (1 file, `250 LOC`), `opus_build/checks/` (6 files, `1,136 LOC`), and `audio/build_noir_audio.py` (`685 LOC`) with clickable repo links, exact LOC, inputs/outputs, and responsibilities.

## Verification
- Verified all **73** markdown links in `README.md` resolve cleanly with **0 broken local links**.
- Verified all **3** Mermaid diagrams have balanced `subgraph`/`end` blocks, properly quoted labels, zero raw HTML tags, and zero unescaped `<`/`>` angle brackets inside quoted strings.
- Established continuous auto-merged PR workflow for PR #15 and all upcoming rounds (`Opus-R11+`).
