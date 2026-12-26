# PR #16: HiDPI PNG Engineering Architecture Diagrams & Blender 5.3.1 Upgrade Docs

- **Date:** `2026-12-26` (`+1100`)
- **Author:** Jackson Delahunt (`sabrehagen`)
- **Type:** Mobile-Proof Architecture Diagrams & Engine Documentation Upgrade

## Summary of Changes

### 1. Mobile-Proof 2400px HiDPI PNG Architecture Diagrams (Zero `viewscreen` JS Failures)
GitHub Mobile intermittently fails to load rich Mermaid iframe chunks (`viewscreen.githubusercontent.com/static/assets/9227-...js`). To guarantee **100% reliable, razor-sharp rendering on GitHub Mobile, Desktop, Light Mode, and Dark Mode**, this PR introduces a deterministic 2x-supersampled Python diagram generator ([`scripts/generate_diagrams.py`](https://github.com/sabrehagen/hong-kong-film-noir/blob/main/scripts/generate_diagrams.py)) and replaces all top-level inline Mermaid blocks in `README.md` with three visually inspected 2400px HiDPI PNG diagrams (while keeping clean, `<br/>`-free copyable Mermaid source tucked inside collapsible `<details>` blocks):

- **`docs/diagrams/engineering_pipeline.png`** (`2400x1860`) — Deterministic 6-layer Python-to-Film build, library linking, dual-RTX-4090 rendering, linear OIIO grading, 82-check CPU audit & spatial Film Noir audio pipeline.
- **`docs/diagrams/hillclimb_judge_loop.png`** (`2400x1450`) — Multi-model hill-climbing loop, R8 reasoning-tier calibration, strictly blind 3-family top-tier judging, dual-axis `>= 9.50` gate, wall-clock timing bar (`4%` GPU / `63%` builder / `13%` 3-judge blind), and auto-merged PR artifacts.
- **`docs/diagrams/ast_cache_matrix.png`** (`2400x960`) — Incremental AST import-closure provenance matrix illustrating why linked `.blend` libraries deliver 18x faster iteration (`~3s` re-grades, zero geometry rebuilds on shader edits).

### 2. Blender 5.3.1 Active Engine References (Preserving 5.2.6 LTS Historical Provenance)
- Updated active engine overview, rendering pipeline, prerequisites, and diagram headers in `README.md` to **Blender 5.3.1** (noting the upgrade from **Blender 5.2.6 LTS** to unlock **Cycles Glass Dispersion**, **Rough Anisotropic Glass**, **improved thin-triangle baking**, and the **Compositor Effects Stack**).
- Preserved exact **Blender 5.2.6 LTS** attribution on all historical round logs (`Neon R9.5-R12` and `Opus-R0` through `Opus-R10`) for 100% factual provenance.

---

## Rendered Architecture Diagrams

### 1. Deterministic 6-Layer Python-to-Film Pipeline
![Engineering Pipeline](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/engineering_pipeline.png)

### 2. Multi-Model Hill-Climbing & Calibrated 3-Family Blind Judging Loop
![Hill-Climbing & Blind Judge Loop](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/hillclimb_judge_loop.png)

### 3. Incremental AST-Closure Provenance & Selective Rebuild Matrix
![AST Cache Matrix](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/ast_cache_matrix.png)

---

## Verification
- Visually inspected all 3 rendered PNGs at full resolution (`0` text overlaps, `0` clipping, `0` missing Unicode glyphs).
- Confirmed **0 top-level `mermaid` blocks** and **0 `<br/>` tags** in `README.md`, with **76/76** links resolving cleanly.
- Verified `HTTP 200` on all 3 live `raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/*.png` URLs after merge.
