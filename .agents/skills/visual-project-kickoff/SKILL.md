---
name: visual-project-kickoff
description: >-
  Structured kickoff interview and project scaffolder for visual recreation, Blender/CGI scenes,
  POV films, VFX lookdev, and reference-matched visual projects. Walks the user through a proven
  4-round specification interview to deterministically generate CONTRACT.md, core/world.py,
  fidelity/locks.{md,json}, visual-hill-climb configs (fidelity.yaml, pairs.json), and a
  self-contained Step 2 Gold Reference generation brief (docs/references/GOLD_BRIEF.md) for
  GPT-6.3-Astra, then executes Step 2 Gold Reference generation & approval so the project hands
  off seamlessly to visual-hill-climb (Step 3). Use whenever starting a new Blender/CGI film,
  3D scene, VFX lookdev, or visual recreation project from scratch.
---

# Visual Project Kickoff (Step 1 → Step 2 Handoff)

Turns a blank creative idea into a locked, machine-validated project contract and Gold Reference
suite without starting from scratch—plugging directly into **`visual-hill-climb`** for Step 3.

## The 3-Step Visual Creation Pipeline

1. **Step 1 — Spec & Scaffold *(This Skill, Phases 1–2)*:** 4-round structured interview →
   `kickoff_spec.json` → deterministic generation of `CONTRACT.md`, `core/world.py`,
   `fidelity/{fidelity.yaml,locks.md,locks.json,pairs.json,ledger.jsonl}`, and
   `docs/references/GOLD_BRIEF.md`.
2. **Step 2 — Gold Reference Suite *(This Skill, Phase 3 — Zero Extra User Setup)*:** Immediately
   dispatch `docs/references/GOLD_BRIEF.md` to `GPT-6.3-Astra` (`medium`/`high` built-in
   `image_gen`), run director QA + localized edit passes until `>= 9.0/10`, and stop at **one
   approval gate** for the user to inspect and lock the Gold contact sheet.
3. **Step 3 — Build & Converge *(`visual-hill-climb`)*:** Wire locked Gold PNGs + verified Region
   Atlas boxes into `fidelity/pairs.json`, run the clean-sheet R0 build (`Claude Opus 5.6 XHigh`),
   and hand off to **`visual-hill-climb`**.

---

## Core Principles

1. **Harvest first, ask only what is missing.** If the user opens with a prompt, rough notes, or a
   seed repository, extract every answered field silently and skip redundant questions.
2. **Four compact rounds — never a 30-question wall.** Group questions into the 4 focused rounds in
   [references/interview-guide.md](./references/interview-guide.md). Use multiple-choice questions
   for bounded technical axes and short open prompts for creative specifics. Offer smart production
   defaults so the user can fast-track boilerplate and spend energy on authenticity.
3. **Front-load concrete real-world specificity.** Vague aesthetics (*"neon city"*, *"cozy room"*)
   produce generic AI output and painful mid-project pivots. Lock down exact place/era/weather,
   photographic stock, *"NEVER look like..."* anti-patterns, recurring hero assets, and exact
   verbatim text/Easter eggs *before* generating a single Gold image.
4. **Zero-friction Step 1 → Step 2 handoff.** Step 1 MUST capture enough detail (preamble, shared
   hero-asset blocks, shot list, multi-view conditioning order, hard negative rules) that Step 2
   launches immediately from `docs/references/GOLD_BRIEF.md` with zero extra user interrogation.
5. **One physical world + machine-checked locks from Day 1.** Default to static physically
   consistent architecture (zero flown set-piece swaps), real-world metric coordinates (`Z`-up),
   a single pure-Python `core/world.py`, physical lighting, and `fidelity/locks.json` matching
   `visual-hill-climb`'s validator schema.

---

## Workflow

### Phase 1: Structured Kickoff Interview

Read [references/interview-guide.md](./references/interview-guide.md) and walk the user through
**4 crisp rounds** (skipping anything already answered in the user's opening message):

1. **Round 1 — Concept, Format & Camera Grammar:** Domain (`blender`, `video`, `ui`, `photo-grade`),
   deliverable (resolution, FPS/frames or still set, shutter angle), alignment tier (`Tier C`
   equivalent scene vs `Tier A/B` registered), POV/camera rules, and narrative beat arc.
2. **Round 2 — World, Era, Atmosphere & Anti-Clichés:** Specific real-world location/era/weather,
   photographic medium & color palette, explicit *"NEVER look like..."* negative list, surface wear
   & scale cues, and crowd/steam/rain/life density.
3. **Round 3 — Shot List, Spatial Blueprint & Recurring Hero Assets:** Exact Gold Reference shots
   (typically 4–10 hero beats + holdout frames), coordinate origin/axes & key dimensions, recurring
   hero assets (vehicles, architecture, wardrobe, stalls), **exact verbatim text/signage & Easter
   eggs**, and cross-shot continuity dependencies.
4. **Round 4 — Hard Invariants, Locks, Audio/VO & Compute/Judge Policy:** Non-negotiable rules
   (`locks.json`), audio/SFX/voiceover spec, target engine & module breakdown, builder/judge panel
   (`Claude Opus 5.6 XHigh` builder + blind 3-family XHigh judges), release gates, and GPU/render
   policy.

Before writing files, present a concise **1-screen Spec Summary** (shot table, hero assets, hard
locks, and Step 2 reference plan) and confirm the user is ready to scaffold (unless they already
asked to proceed straight through).

---

### Phase 2: Generate & Validate Step 1 Artifacts

1. Write `kickoff_spec.json` matching the schema in
   [references/templates.md](./references/templates.md) (or inspect a complete starter JSON via
   `python3 <skill_dir>/scripts/init_project.py --example`).
2. Run the deterministic scaffolder:
   ```bash
   python3 <skill_dir>/scripts/init_project.py kickoff_spec.json --out <project_root>
   ```
   This creates and validates:
   - `CONTRACT.md` — Master team contract (format, hard rules, coordinates, modules, budgets, audio,
     de-risking gates).
   - `core/world.py` — Pure-Python (`0 bpy`) spatial, timeline, lens, and ground-height single
     source of truth.
   - `fidelity/fidelity.yaml` — Ready-to-run `visual-hill-climb` configuration (roles, XHigh panel,
     gates, holdouts).
   - `fidelity/locks.md` & `fidelity/locks.json` — Human-readable and machine-checked locks
     compatible with `visual-hill-climb/scripts/validate_findings.py`.
   - `fidelity/pairs.json` & `fidelity/ledger.jsonl` — Shot registry pre-wired to
     `docs/references/gold/<NN>_<slug>.png` with starter region names ready for atlas boxing.
   - `docs/references/GOLD_BRIEF.md` — Complete, self-contained Step 2 `GPT-6.3-Astra` delegation
     brief (shared photographic preamble, repeated hero-asset blocks, multi-view conditioning
     order, per-shot specs, negative constraints, and deliverables).
   - `fidelity/kickoff_spec.json` — Archived machine-readable source spec.
3. Verify the generated artifacts before moving to Step 2:
   ```bash
   python3 <skill_dir>/scripts/init_project.py --validate <project_root>/fidelity/kickoff_spec.json
   python3 -m py_compile <project_root>/core/world.py
   ```

---

### Phase 3: Automatic Step 2 Handoff — Gold Reference Generation & Lock

Read [references/gold-ref-handoff.md](./references/gold-ref-handoff.md) and execute Step 2 directly
using `docs/references/GOLD_BRIEF.md` — **do not ask the user to re-specify anything**:

1. **Dispatch `GPT-6.3-Astra` (`codex`, `reasoningEffort: "medium"` or `"high"`):** Pass the full
   contents of `docs/references/GOLD_BRIEF.md` as the `delegate_task` prompt (`role: "design"`).
2. **Require 4 deliverables in `docs/references/gold/`:**
   - Full-resolution borderless PNGs (`<NN>_<slug>.png`),
   - A clean borderless stitched contact sheet (`contact_sheet.jpg`),
   - `PROMPTS.md` (verbatim `image_gen` prompts + edit passes executed),
   - `BLENDER_NOTES.md` (material, scale, lighting, and reconstruction cues for 3D builders).
3. **Director QA to `>= 9.0/10` before user review:** Open every generated PNG directly (`read_file`)
   and audit against the 7-point defect checklist in
   [references/gold-ref-handoff.md](./references/gold-ref-handoff.md) (elevation/layout continuity,
   readable text/no AI gibberish, zero rule-breaking limbs/artifacts, era/asset accuracy, palette
   fidelity). Fix defects with **targeted localized photo-edit passes** rather than regenerating
   good compositions from scratch.
4. **Gold Lock Approval Gate (User Review):** Present `contact_sheet.jpg` (plus individual links)
   to the user for approval. If they request adjustments, run a targeted `gold_v2` pass incorporating
   every critique.
5. **Hand Off to Step 3 (`visual-hill-climb`):** Once the user approves Gold:
   - Lock `docs/references/gold/` as immutable,
   - Verify/finalize normalized `[x0, y0, x1, y1]` Gold region boxes in `fidelity/pairs.json`,
   - Run the early de-risk checks from `CONTRACT.md` (tool/GPU/denoiser/EXR + quick greybox camera
     check) and launch the R0 clean-sheet build, then enter **`visual-hill-climb`**.

---

## Reference Index (Read On Demand)

- [references/interview-guide.md](./references/interview-guide.md) — The 4-round question bank,
  fast-track defaults, domain adaptations, and anti-cliché prompts.
- [references/gold-ref-handoff.md](./references/gold-ref-handoff.md) — Step 2 `GPT-6.3-Astra`
  delegation template, multi-view conditioning order, 7-point director QA rubric, localized edit
  pass protocol, and Gold Lock → `visual-hill-climb` handoff checklist.
- [references/templates.md](./references/templates.md) — Full `kickoff_spec.json` schema and field
  guide for every generated artifact.
- [scripts/init_project.py](./scripts/init_project.py) — Deterministic scaffolder & spec validator
  (`--example`, `--validate`, `--out`, `--force`).
