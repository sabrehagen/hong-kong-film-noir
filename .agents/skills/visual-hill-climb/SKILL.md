---
name: visual-hill-climb
description: >-
  Iteratively matches rendered, generated, or designed images and video frames to gold-standard and
  real-world references using telemetry-free Form & Real-World Plausibility inspection (Lens F),
  deterministic image telemetry (Lens P), digest-cached hero-asset and preview gates, blind
  cross-model judges (Gemini Neon XHigh, Claude Opus 5.6 XHigh, and GPT-6.3-Astra XHigh),
  adversarial cross-review, parallel implementers with preservation contracts, and milestone
  technical/holistic sign-off. Use for Blender/CGI scene reproduction, VFX lookdev, video frames,
  UI/design parity, colour-grade matching, or whenever asked to hill-climb, judge, critique, or
  score visual fidelity against reference imagery.
---

# Visual Hill Climb

Formalized, fast, cross-model hill-climbing loop for driving candidate imagery (Blender/CGI renders,
video frames, UI screenshots, graded stills, generated assets) toward gold-standard and real-world
references with **independent form & real-world plausibility verification**, objective telemetry,
adversarial cross-review, preservation-guarded implementation, and fail-closed regression gating.

## Core Principles (Non-Negotiable)

1. **Form & real-world plausibility BEFORE photometry (never let colour vouch for shape).**
   Surface appearance metrics (`dE00`, `d_ev`, `micro_ratio`, `oklab_swd`) cannot establish valid
   silhouettes, panel curvature, joins, mounting feasibility, anatomy, stance, containment, or
   pattern repeat. Always run a **telemetry-free Form & Plausibility pass (`Lens F`)** starting from
   the candidate alone before introducing numerical appearance telemetry (`Lens P`).
2. **Not seen is not passed.** Every required hero asset, critical join, and interaction in
   `assets.json` must be explicitly attested (`ok | defect | not_visible | uncertain | n/a`) with a
   visual evidence file. Fixed center crops that clip off object ends are invalid; use whole-object,
   matched-scale crops, interface close-ups, and isolated neutral/clay views when scene lighting or
   occlusion hides geometry.
3. **Classify alignment BEFORE choosing metrics.** Never quote per-pixel metrics (PSNR, SSIM,
   MS-SSIM, pixelwise ΔE2000, unwarped ꟻLIP) on unregistered compositions (Tier C) — SSIM and
   MS-SSIM anti-correlate with human fidelity on Tier C scenes. Conversely, **never let Tier C
   framing tolerance excuse camera-invariant defects** (internal object ratios, panel curvature,
   mechanical joins, anatomical stance, typography containment, or procedural clone lines).
4. **Typed Reference Precedence (Look Reference ≠ Construction Reference).** Follow strict
   precedence: **`owner_reference` > `identity`/`construction`/`physical_reference` (real-world
   photos/blueprints/scans) > `creative_gold` > `approved_baseline`**. Gold governs composition,
   lighting, colour, and mood; real-world/owner references govern how real objects are constructed,
   mounted, and proportioned.
5. **Evidence pack split: clean visual bundle vs measurement bundle.** Always run
   [fidelity_pack.py](./scripts/fidelity_pack.py) first to generate BOTH a **telemetry-free `form/`
   bundle** (separate clean Gold/Render plates at un-shrunk resolution, matched-scale whole-object
   crops, native tiles, interface crops) for `Lens F`, AND the **quantitative measurement bundle**
   (`telemetry.json`, scopes, 1-stop Zone maps, `structure.json`) for `Lens P`.
6. **One shared, verified Region Atlas — without blinding judges to unboxed defects.** Numeric
   region deltas MUST use verified shared boxes in `pairs.json` (`0_atlas_boxes.png`), suppressing
   deltas smaller than `max(2 * sigma_ev, 0.15)`. However, judges MUST report visual/structural
   defects anywhere in the frame via `asset` / `interface` / `full_frame` origins; an atlas-box
   error voids a numeric delta, never a visible defect!
7. **Blind, effort-matched judging; fail-closed paired acceptance.** Never silently mix reasoning
   effort levels (e.g., High into XHigh gating averages). Emit strict validated JSON, separate
   **Axis F (Form & Plausibility Gate)** from the weighted visual score, run **independent cold-look
   omission searches** before peer cross-review, and accept rounds via **fail-closed blast-radius
   audit (`compare_rounds.py` with a change plan) + blind order-swapped A/B (appearance AND
   plausibility) + zero open Form P0 / new Form P1**.
8. **Gate on the worst shot with hard vetoes & honest ledgers.** Never let a high average hide a
   broken shot, impossible mount, unverified required hero asset (`provisional`), or violated lock.
   Record integration acceptance, blind A/B outcome, Form gate status, and any owner override
   separately in `fidelity/ledger.jsonl`, and log every human-caught defect in `human_escapes[]`.
9. **Causal fix order, preservation contracts, & disjoint implementer ownership.** Fix
   Camera/Proportions/Construction before Exposure, Lights, Materials/Texture, Detail, Atmosphere,
   and Post-Grade. Every implementer work package carries an explicit **`preserve[]` contract**,
   sweeps sibling generators/panels, passes a **Preview Gate** on hero/structural edits before full
   renders, and owns strictly disjoint files/modules/binary assets.

## Alignment Tiers

| Tier | Detection (`fidelity_pack.py`) | Valid Metrics & Visuals |
|---|---|---|
| **A (Registered)** | SIFT+MAGSAC homography found, median shift `< 1 px` | All pixel metrics (`pixel_dE00`, NVIDIA ꟻLIP/HDR-FLIP, GMSD, MS-SSIM, signed EV map, cyan/magenta edge overlay) + distribution/region/structural metrics. Ideal for UI parity, photo grading, and **Round N vs N−1 regression audits**. |
| **B (Warpable)** | Valid homography, shift `>= 1 px` | Per-pixel metrics and overlays **after perspective warp**, evaluated strictly inside the valid overlap mask (plus a separate unwarped native-space shift check in `compare_rounds.py`). |
| **C (Equivalent Scene)** | No valid homography (e.g., Blender render vs concept art/photo Gold) | Matched atlas regions (`d_ev`, `dE00`, OKLab `dL/dC/dh`, `micro_ratio`), distributions (`oklab_swd`, quantile tone curve, highlight blob spread), **Layout ΔE2000 (4% blur)**, **Radial 2D FFT**, **DISTS/LPIPS**, side-by-side edges, AND **camera-invariant structural metrics** (internal landmark ratios, sectional profiles, containment margins, flat-swatch pattern grammar). **Suppress all pixel-aligned diff/edge overlays.** |

## Verification Architecture: Axis F (Gate) + 12 + 1 Dimensions

Evaluate **Axis F (Form, Construction & Real-World Plausibility — F1–F12)** as an independent,
telemetry-free gate **first** (never averaged into the photometric score), then judge the **12
per-shot dimensions in strict causal order** plus **Dimension 13 (Consistency)**. See
[dimensions.md](./references/dimensions.md) for full `F1–F12` checklists, formulas, tolerances,
scopes, and the expanded Root-Cause Triage Table.

### Orthogonal Gate: Axis F — Form, Construction & Real-World Plausibility (`Lens F`)

| Code | Check Class | What It Catches (Zero Telemetry Allowed) |
|---|---|---|
| **F1** | **Silhouette & Ratios** | Stretched/shrunk overhangs, wrong internal ratios (`> 3%` / `> 8%`), cross-object scale mismatches (e.g. shoe:pant), pill/box contour mismatch vs real-world identity |
| **F2** | **Surface Form & Curvature** | Unintended dents, hollows, concave panels where convex is expected, missing character ridges, repeated math errors on sibling panels (e.g. hood & trunk) |
| **F3** | **Joins, Seams & Terminations** | Floating trim, un-mitered/untapered joins against sloped pillars, wrong vertical stacking/overlap order, trim stopping too early/late, protruding dividers |
| **F4** | **Mounting & Mechanical Function** | Hardware mounted across movable panel seams (shut lines), non-functional clearance blocking doors/hoods/wheels, impossible structural support |
| **F5** | **Contact, Anatomy, Grip & Stance** | Missing/occluded anatomy, flat grips misaligned with sloped handle/wheel tangents, unnatural bilateral foot spacing/toe-out, seating height, stiff garment drape/cuffs |
| **F6** | **Containment, Typography & Clearance** | Text overflowing its frame, glyphs optically off-center inside rims/borders, objects crowding neighbors with inadequate breathing room |
| **F7** | **Staging, Balance & Exposed Surfaces** | Unnatural furniture/prop placement vs whole-frame compositional balance, abrupt edge cutoffs, newly revealed untextured/broken surfaces after moving geometry |
| **F8** | **Pattern Grammar & Periodicity** | Intentional repeat period lost (mural vs repeating pattern), motif shrinkage, thinned stroke weights, broken connectivity, density clumping (`pattern_probe.py`) |
| **F9** | **Population & Procedural Regularity** | Identical clone rows, laser-straight uniform spacing, unbroken pedestrian/vehicle lines, repeated silhouettes/headings (distinguished from intentional grids) |
| **F10** | **Intra-Scene Realism Parity** | Sharp quality cliff between adjacent hero assets (e.g. smooth clay figure inside photorealistic vehicle, synthetic shader next to lived-in surroundings) |
| **F11** | **Physically Motivated Wear & Ageing** | Missing contact grime/taper at architectural junctions, rain/gravity/use-driven wear vs uniform procedural noise |
| **F12** | **View & Temporal Coverage** | Off-hero angles, rear/side faces, transition/closing frames, and sequence beats omitted from hero stills |

### The 12 + 1 Scored Dimensions (Causal Order)

| # | Dimension | Weight | Primary Evidence & Guardrail |
|---|---|---:|---|
| 1 | **Camera & Lens** *(optics, FoV, DoF, bloom, grain)* | 8 | Horizon/roll, vanishing points, landmark error, blur/grain (respecting motion-blur locks) |
| 2 | **Proportions & Layout** *(scale, silhouette, composition)* | 12 | **Requires `form_attestation` for `> 8.0`!** Internal ratios (`<= 3%`), cross-object scale, margins |
| 3 | **Luminance** *(linear exposure & Zone placement)* | 10 | Linear BT.709 `d_ev` (stops), 1-stop Zone map, P1–P99 percentiles |
| 4 | **Contrast** *(dynamic range, tone curve, local RMS)* | 8 | `P90−P10` stop range (`0.92–1.08`), quantile curve (toe/mid/shoulder), local fold/crease contrast |
| 5 | **Lighting** *(sources, key:fill, shadows, highlight spread)* | 12 | Key:fill stops, shadow angle, `largest_blob_share`, `cells_lit_of_64`, contact shadows |
| 6 | **Colour** *(albedo, white balance, split-tone, gamut)* | 10 | Region CIEDE2000 (`<= 3`), OKLab `dL/dC/dh`, `oklab_swd`, ΔE_ITP (HDR) |
| 7 | **Material Response** *(BRDF, roughness, specular, Fresnel)* | 10 | Highlight width/peak, Fresnel rise, wet continuity, glossy AOV, intra-scene parity |
| 8 | **Texture** *(micro-detail, spatial frequency, pattern grammar)* | 8 | Flat-area `micro_ratio` (`0.88–1.15`), radial 2D FFT, DISTS, flat-swatch `pattern_probe.py` |
| 9 | **Detail Replication** *(inventory, typography, joins/craft)* | 8 | **Requires `form_attestation` for `> 8.0`!** Fixed Gold inventory, OCR + containment/centering, 3D craft |
| 10 | **Atmosphere & Depth** *(haze, steam, rain, aerial lift)* | 5 | Near/mid/far black-level & chroma lift vs depth (respecting approved atmospheric locks) |
| 11 | **Image Integrity** *(construction, holes, smear, clipping)* | 4 *(veto)* | **Requires `form_attestation` for `> 8.0`!** Curvature/join/mount integrity, EBU R103, denoiser smear |
| 12 | **Stylistic Match** *(visual hierarchy, medium authenticity)* | 5 | Thumbnail/greyscale/blur hierarchy, 3 concrete CG tells, whole-shot balance |
| +1 | **Consistency** *(cross-shot, world permanence, temporal)* | Gate | Same-asset cross-shot parity, static world permanence, optical-flow error, holdout & off-hero views |

## Fast Parallel Hill-Climb Workflow

Read [orchestration.md](./references/orchestration.md) for risk-based sharding, digest caching,
conflict-graph coloring, worktree rules, and token/latency budgets; read
[prompts.md](./references/prompts.md) for verbatim prompt contracts.

### Phase 0: Preflight, Intent Freeze & Split Evidence Pack
1. **Preflight & freeze provenance:** Confirm provider health (`orchestrator_capabilities`), verify
   exact render commit SHA (pass `git show <SHA>:<file>` if working tree has newer edits), freeze
   view transform, `pairs.json`, `assets.json`, `locks.json`, and `directives.json`.
2. **Generate split visual (`form/`) + quantitative evidence packs:**
   ```bash
   python3 <skill_dir>/scripts/fidelity_pack.py fidelity/pairs.json fidelity/rounds/rN/evidence \
     --assets fidelity/assets.json --jobs 8
   ```
   Optional deterministic probes when applicable:
   - `python3 <skill_dir>/scripts/structure_probe.py fidelity/assets.json --out fidelity/rounds/rN/evidence/structure.json`
   - `python3 <skill_dir>/scripts/pattern_probe.py <curr_swatch.png> --prev <prev_swatch.png> --pattern-type staggered_periodic --out fidelity/rounds/rN/evidence/pattern.json`
3. **Verify `0_atlas_boxes.png` and `form/` crops** (confirm whole hero objects & joins are visible at
   matched scale, never clipped by fixed center boxes).
4. **Run hard technical gates** (broken frames, missing assets, scene/budget/collision audits) before
   spending judge tokens.

### Phase 0.5: Conditional Digest-Cached Hero Asset Gate (Zero Cost on Unchanged Assets)
- Trigger **only** for hero assets that are new, geometrically modified (`geometry_digest` changed
  since last sign-off), mechanically/anatomically interactive, obscured by dark/rain/motion in
  delivery views, or flagged by repeated findings / owner feedback.
- Render/assemble a compact **Isolated Asset Sheet** (domain equivalents in [domains.md](./references/domains.md):
  for CGI, 6-view shaded + neutral clay + raking-light + join close-ups alongside real-world
  reference photos) plus an **off-hero contact strip** (8–12 draft angles/timestamps covering views
  missed by hero stills).
- Cache sign-off by `(asset_id, geometry_digest, reference_digest)`. Unchanged assets skip re-review.

### Phase 1: Parallel Blind Dual-Lens Cross-Model Judge Swarm (`Lens F` + `Lens P`)
Split form/plausibility from photometry into **separate blind contexts** so numerical telemetry
cannot anchor structural judgment:
- **Lens F (Form & Real-World Plausibility — Telemetry-Free):**
  - **Inputs:** ONLY `form/` clean plates (`0a_gold_clean.png`, `0b_render_clean.png`), matched-scale
    whole-object crops, interface close-ups, isolated asset sheets, off-hero contact strip, real-world
    references, `assets.json`, and `locks.md`. **NEVER pass `telemetry.json`, scopes, or source code.**
  - **Three mandatory passes:** (1) **Candidate-Only Cold Look** (before opening Gold or `assets.json`),
    (2) **Reference & Part-Walk Attestation (`F1–F12`)** (`ok | defect | not_visible | uncertain | n/a`),
    (3) **Weakest Three & Parity Scan**.
  - **Scope on routine rounds:** Changed assets + 2 unchanged hero assets in rotation (full inventory
    on milestone/gate rounds).
- **Lens P (Photometry, Surface & Causal Diagnosis):**
  - **Inputs:** Full evidence pack (`telemetry.json`, Zone maps, scopes, tone curve, texture energy,
    loupes), `locks.md`, and read-only source paths at `<COMMIT_SHA>`.
  - Includes explicit **Telemetry-vs-Vision Reconciliation** (flagging visible defects telemetry
    missed and large telemetry deltas without visible defects).
- **Panel composition (strictly effort-matched XHigh for gating):**
  - **Routine rounds (fast 6–8 total jobs):** 2 `Lens F` judges (two distinct model families at XHigh)
    + 1–2 `Lens P` judges (rotating families across rounds).
  - **Milestone / gate rounds:** Full 3-family effort-matched XHigh panel (`Gemini Neon XHigh`,
    `Claude Opus 5.6 XHigh`, `GPT-6.3-Astra XHigh`).
- **Validate every report immediately:**
  ```bash
  python3 <skill_dir>/scripts/validate_findings.py judge_report.json \
    --telemetry fidelity/rounds/rN/evidence/telemetry_all.json \
    --atlas fidelity/pairs.json --assets fidelity/assets.json --locks fidelity/locks.json
  ```

### Phase 2: Streaming Independent-First Adversarial Cross-Review
- Stream per shard across different model families (**never self-review**).
- **Mandatory Cold-Look Omission Search FIRST:** Before opening the peer report, open the clean
  candidate + 1–2 changed/hero assets and record the most consequential defects & unverified joins.
  Then open the peer report, reconcile, and try to disprove each finding.
- **Scope:** Audit **every P0, every P1, every unique/hero Form P2 (`F1–F6`, `F10`), every unverified
  required check**, and a rotating sample of agreed P2s.
- **Hard Anti-Dismissal Rules:**
  - *Source code cannot disprove a visible pixel/shape defect.*
  - *An atlas-box error voids the box's numeric delta, NEVER the visual observation.*
  - *Do not debate source-code fixes on Form findings* (verify visibility, severity, and lock safety;
    the implementer solves the geometry).
- Emit a structured `omission_check` record even when no missed defects are found. Unresolved root-cause
  disputes are marked `needs_test` (settled by measurement/test, never voting or averaging).

### Phase 3: Coordinator Synthesis, Preservation Contracts & Conflict-Free Partitioning
1. Merge findings by **`(asset_id, part_or_interface, defect_class, affected_views)`** (not coarse
   `(shot, region, dimension)` which blurs distinct mechanical defects together). Namespace all
   finding IDs (`<judge>:<shot>-<dim>-<nn>`).
2. Sort fixes in strict **causal order**: Camera → Proportions/Geometry/Joins → Global Exposure/Tone
   → Lighting → Materials/Texture/Pattern → Detail → Atmosphere → Post-Grade.
   - **Isolation rule:** Execute Camera framing, Global Exposure/Tone-Map, or major hero geometry
     rebuilds before tuning downstream lights/albedos.
3. Attach a **Preservation Contract** to every work package: `{change, preserve[], sibling_sweep[],
   neighbor_interfaces[], verification_views[]}` + write **`fidelity/rounds/rN/plan.json`** (required
   by fail-closed `compare_rounds.py`!).
4. Graph-color conflicting fixes into **disjoint implementer work packages** with an **Interface Contract**.

### Phase 4 & Phase 4.5: Parallel Opus 5.6 XHigh Implementers + Preview Gate
- Launch parallel **Claude Opus 5.6 (XHigh)** implementers with strictly disjoint file/asset
  ownership (shared checkout for disjoint code; isolated `worktree` for concurrent builds/renders;
  1 owner per binary file).
- Every implementer verifies: (a) before/after at identical framing, (b) reference comparison in
  matched pose/scale, (c) all `preserve[]` invariants (e.g., `pattern_probe.py` on swatches),
  (d) sibling sweep of shared formulas/panels, (e) adjacent/newly exposed surfaces, and (f) exact
  numeric measurements with method (never qualitative labels like `"Outward"` for reference values).
- **Phase 4.5 Preview Gate (Mandatory for Hero Geometry / Layout / Pattern Changes):** Before
  spending GPU hours on a full-round render, send the before/after + reference + clay/macro preview
  (withholding implementer self-metrics to prevent anchoring!) to a fresh **Lens F** reviewer. Iterate
  until clean, then commit atomically per owner.
- A single **Integrator** merges commits, runs full pipeline/budget/collision audits, and renders Round `N+1`.

### Phase 5: Fail-Closed Blast-Radius Audit, Integrated Revalidation, Blind A/B & Ledger
1. Re-run `fidelity_pack.py` on Round `N+1` **and** run the **fail-closed** Tier-A/B inter-round
   regression auditor with the pre-render `plan.json`:
   ```bash
   python3 <skill_dir>/scripts/compare_rounds.py \
     --pairs fidelity/pairs.json --plan fidelity/rounds/rN/plan.json \
     --out fidelity/rounds/rN+1/round_diff
   ```
   *(Pass `--prev-assets` / `--curr-assets` when tracking asset digest invalidation; `compare_rounds.py`
   fails closed if `--plan` is omitted or an unknown region is declared.)*
2. **Integrated Revalidation:** Re-check every Preview-Gate-approved change in the delivered camera,
   lighting, and surrounding composition (verifying whole-shot balance and newly exposed surfaces).
3. **Blind Order-Swapped A/B (`3-family XHigh panel`):** Strip round IDs, copy with `shutil.copyfile`,
   normalize `mtime` uniformly (`os.utime`), and strip EXIF metadata so blind packs never leak order.
   Score BOTH **Reference Agreement** AND **Object/Form Plausibility** (skip A/B if Axis F has an
   open P0).
4. **Milestone / Release-Gate Sign-Off (Phase 5c):** Run independent read-only **Axis B Technical &
   Provenance Audit** + **100% Axis F Coverage Verification** + **Holistic Plausibility & Delivery
   Proof** (strictly honoring project-local render-mode policies — e.g., never auto-triggering full
   motion gates before release-candidate criteria or explicit owner request).
5. **Honest Ledger & Human-Escape Tracking:** Append to `fidelity/ledger.jsonl` recording
   `integration_accepted`, `blind_ab_passed`, `form_gate_passed`, `owner_override`, `policy_hash`,
   and any `human_escapes[]` (with failed stage) so the skill continuously self-corrects.
6. **Non-Blocking Asynchronous Archiving (Phase 5d):** Never let post-round archiving (sealed
   stills, scorecards, diagrams, `fidelity/ledger.jsonl`, docs/glossary/website updates, or PR
   publication) stall Round `N+1`. Once judging, cross-review, and acceptance decisions finish,
   freeze Round `N`'s sealed production commit and immutable round-scoped artifacts, dispatch an
   independent asynchronous Archive Coordinator in an **isolated git worktree** (strictly disjoint
   archive/docs/web file ownership, zero GPU usage, FIFO-serialized behind any earlier open archive
   PR), and **immediately launch Round `N+1`** from the sealed production commit.

## Reference & Script Index (Read On Demand)

- [references/dimensions.md](./references/dimensions.md) — **Axis F (`F1–F12`)** checklists, Typed
  Reference Precedence, all 12 + 1 dimensions, tolerances, scopes, and expanded Root-Cause Triage Table.
- [references/rubric.md](./references/rubric.md) — Observable 0–10 anchors, **Axis F gate & structural
  severity/caps**, No-Photometric-Vouching rule, typed/scoped locks, intent-resolution protocol,
  strict acceptance separation, and skill calibration benchmark.
- [references/schemas.md](./references/schemas.md) — Strict JSON schemas for `pairs.json`,
  `assets.json`, `directives.json`, typed `locks.json`, `Lens F` / `Lens P` reports, cross-reviews,
  blind A/B, milestone sign-off, and the round/escape ledger.
- [references/prompts.md](./references/prompts.md) — Drop-in prompt contracts for **Lens F**,
  **Lens P**, **Independent-First Cross-Reviewers**, **Preview Gate Reviewers**, **Blind A/B
  Comparators**, **Parallel Implementers (with Preservation Contracts)**, and **Milestone Sign-Off**.
- [references/orchestration.md](./references/orchestration.md) — Risk-based sharding, digest-cached
  Asset Gate, 6–8 job routine budgets, effort-policy hygiene, blind-pack sanitization, and conflict
  graph partitioning.
- [references/domains.md](./references/domains.md) — Domain specialization packs: **Blender/CGI**
  (isolated asset-sheet & mesh `form_probe` recipes, AOV rebuild, light groups, clay), **Character
  Lookdev**, **Video/Sequences**, **UI/Design Parity**, **VFX**, and **Photo/Color Grading**.
- [scripts/fidelity_pack.py](./scripts/fidelity_pack.py) — Generates split `form/` (telemetry-free
  clean plates, matched-scale whole-object crops, overlapping native tiles, interface crops) +
  quantitative `telemetry.json`, scopes, Zone maps, and optional `structure.json`.
- [scripts/validate_findings.py](./scripts/validate_findings.py) — Strict deterministic validator
  enforcing schema completeness, telemetry cross-checks, weighted score & cap recomputation,
  `form_attestation` coverage, No-Photometric-Vouching, and typed/scoped locks.
- [scripts/compare_rounds.py](./scripts/compare_rounds.py) — Fail-closed inter-round blast-radius,
  native-shift, overlap-masked Tier B, micro-texture, and asset-digest regression auditor.
- [scripts/structure_probe.py](./scripts/structure_probe.py) — Deterministic landmark ratio, width
  profile, bilateral stance/spacing, containment/centering, boundary-wear, and clone-regularity probe.
- [scripts/pattern_probe.py](./scripts/pattern_probe.py) — Deterministic flat-swatch pattern grammar
  probe (repeat period, motif size, stroke width, connectivity, clustering, coverage vs baseline).
- [assets/fidelity.example.yaml](./assets/fidelity.example.yaml),
  [assets/pairs.example.json](./assets/pairs.example.json), &
  [assets/assets.example.json](./assets/assets.example.json) — Starter project config templates.
