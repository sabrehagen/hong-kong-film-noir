# Fast Parallel Cross-Model Orchestration

Empirical timing from multi-shot CGI hill-climb rounds shows ~63% of wall-clock time is spent in
implementation edits, ~20% in test renders, ~13% in judging, and ~4% in final renders — while
**missed structural defects cost entire extra rounds of human back-and-forth**. Separating Form
(`Lens F`) from Photometry (`Lens P`), caching unchanged hero assets by digest, running Preview
Gates on hero geometry before full renders, and trimming redundant cross-reviews catch far more
defects in **fewer total judge jobs and less wall-clock time**.

---

## 1. Risk-Based Model Roles & Lean Routine Budget (6–8 Jobs vs 12-Job Bloat)

Call `orchestrator_capabilities` once per thread before delegating to confirm available models,
effort options, and auth status.

| Phase | Role | Recommended Model & Effort | Parallelism & Cost Control |
|---|---|---|---|
| **0** | Split Evidence Pack & Probes | Deterministic Python (`fidelity_pack.py`, `structure_probe.py`, `pattern_probe.py`) | Multiprocessing (`--jobs 8`, ~1–2 s/shot CPU) |
| **0.5** | Conditional Hero Asset Gate | 1–2 **Lens F** reviewers (XHigh) | **Digest-cached:** runs ONLY for new/modified/high-risk hero assets (`geometry_digest` changed); unchanged assets reuse prior sign-off |
| **1A** | **Lens F** (Form & Plausibility — Telemetry-Free) | **Routine:** 2 distinct families at XHigh (e.g. `Opus 5.6 XHigh` + `Neon XHigh` or `Astra XHigh`, rotating).<br>**Milestone:** Full 3-family XHigh. | Scope routine rounds to **changed assets + 2 unchanged hero assets in rotation** + off-hero strip (1–2 shots/shard) |
| **1B** | **Lens P** (Photometry & Surface) | **Routine:** 1–2 XHigh families (e.g. `Neon XHigh` + `Opus 5.6 XHigh`, or 1 lean `Lens P` on geometry-heavy rounds).<br>**Milestone:** Full 3-family XHigh. | Separate blind context from `Lens F` (never mix telemetry into `Lens F`) |
| **2** | Independent-First Cross-Review | Cross-family XHigh (**never self-review**) | **2 targeted streaming reviews** on routine rounds (instead of 6 redundant full reviews); Cold-Look Omission Search FIRST! |
| **3** | Synthesis & Preservation Plan | Coordinator (parent agent) | Component/interface merge + conflict-graph coloring + mandatory `plan.json` |
| **4** | Implementer Swarm | **Claude Opus 5.6 (XHigh)** | 1 worker per conflict-free owner group (2–6 parallel workers) with explicit `preserve[]` contracts |
| **4.5** | Preview Gate *(hero/layout/pattern edits)* | 1 fresh blind **Lens F** reviewer (XHigh, e.g. `Astra XHigh` or `Opus XHigh`) | Withhold implementer self-metrics; gate BEFORE full-round GPU render |
| **4b** | Integrator & Render | Single Integrator | Serial merge, deterministic audits, render Round `N+1` |
| **5a–b** | Fail-Closed Diff & Blind A/B | `compare_rounds.py --plan plan.json` + **3-family odd-numbered XHigh panel** (`Neon`, `Opus`, `Astra`) | Sanitized blind packs (`shutil.copyfile` + uniform `os.utime` + stripped EXIF); skip A/B if Axis F has an open P0 |
| **5c** | Milestone Sign-Off *(release/gate only)* | **3-family XHigh** (`Astra`, `Opus`, `Neon`) | Parallel read-only Axis B provenance/delivery + Axis F 100% coverage + Holistic check |
| **5d** | **Async Round Archiving** *(non-blocking)* | Independent Archive Coordinator (`isolation: "worktree"`) + project-required doc/web models | Runs completely in background after judging; zero GPU usage; disjoint docs/web/ledger ownership; FIFO-serialized per round while Round `N+1` starts immediately |

### Routine Job Budget Comparison
| Stage | Legacy Heavy Round (All-In-One) | Upgraded Risk-Based Routine Round |
|---|---:|---:|
| Phase 1 Judges | 3 full (10 shots each — diluted attention!) | 2 `Lens F` (telemetry-free) + 1–2 `Lens P` |
| Phase 2 Cross-Reviews | 6 full cross-reviews (mostly rewriting fixes) | 2 targeted independent-first cross-reviews |
| Phase 5b Blind A/B | 3 voters | 3 voters *(skipped if Axis F P0 open)* |
| **Total Judge Jobs** | **12** | **6–8** *(higher structural recall, lower latency!)* |

### Critical Caveat on Multi-Model Agreement
Never assume two agreeing photometric judges capture 95%+ of defects — **agreement within a panel
measures inter-rater reliability, NOT recall against shared blind spots** (as empirical R20–R21
audits proved when all 3 photometric judges missed concave dents, impossible mounts, and stretched
overhangs). True recall requires **orthogonal evidence** (`Lens F` clean/clay/matched-scale views +
real-world references + deterministic probes + `human_escapes[]` tracking).

### Effort-Level & Quota Discipline
- Keep **all three** participating families strictly effort-matched at **XHigh** (`gemini-4-neon`
  `thought_level: "xhigh"`, `claude-opus-5-6` `effort: "xhigh"`, `gpt-6.3-astra` `reasoningEffort:
  "xhigh"`) for calibrated gating trajectories.
- **Auth / quota failover:** Report exact provider errors or quota limits; NEVER silently substitute
  another model or effort level. If the owner explicitly authorizes a temporary quota-saving effort
  change (e.g., High on one provider), record `effort_policy` in the report and ledger and separate
  mixed-effort composites from matched-XHigh trajectories.

---

## 2. Preflight Checklist & Durable Resume State

Before spawning any swarm:
1. **Provider auth ping:** Confirm every planned provider/model/effort via `orchestrator_capabilities`.
2. **Resource & shell hygiene:** Verify free disk, GPU reservations/policies, clean git status, and
   deterministic seeds. Respect project-local execution policies (e.g., fast vs full-motion render
   modes, safe non-aliased shells) without hardcoding them into the visual rubric.
3. **Freeze round snapshot:** Record exact base commit SHA, view transform / OCIO config, exposure
   mode, `pairs.json`, `assets.json`, `locks.json`, `directives.json`, and `policy_hash`.
   - If the working tree holds edits newer than rendered stills, pass the exact render commit SHA
     and require `git show <SHA>:<file>`.
4. **Hard technical gate:** Run existing build/budget/collision/integrity checks first. Never burn
   judge tokens on a broken render or missing texture.

---

## 3. Streaming Cross-Review & Omission Discipline

Do **not** wait for a hard barrier between Phase 1 and Phase 2:
- Validate every `Lens F` and `Lens P` JSON immediately with `validate_findings.py` (bounce schema,
  telemetry-mismatch, photometric-vouching, or missing-attestation errors back before reviewing).
- Launch each cross-reviewer the instant its peer shard lands, instructing **Step 0 Cold-Look
  Omission Search BEFORE opening the peer report**.
- **Time-box stragglers:** If one review exceeds `1.5×` median duration, mark unresolved disputes
  `needs_test` and continue to synthesis rather than stalling the round.
- **Owner Intent Batching:** When an apparently intentional creative or physical trade-off (e.g.,
  motion blur, volumetric steam, stylistic choice) is penalized across **two consecutive rounds**,
  bundle it into a **single batched owner question with side-by-side images** rather than silently
  reverting or deleting it.

---

## 4. Synthesis, Component Merge, Preservation Contracts & Conflict Coloring

### Step 4.1 — Component-Level Merging & Namespaced IDs
- Merge findings by **`(asset_id, part_or_interface, defect_class, affected_views)`** — NOT coarse
  `(shot, region, dimension)` (which merges distinct mechanical failures into one vague item!).
- Namespace all finding IDs by judge (`<judge>:<shot>-<dim>-<nn>`) to prevent ID collisions.
- **Dispute Resolution (Never Vote, Never Average):**
  - Pixels beat code on whether a visual defect exists.
  - On `Lens P` causal disputes (`material` vs `light`), run the confirming test from
    [dimensions.md](./dimensions.md) (AOV check, solo light group, CPU EXR re-grade).
  - Never average two incompatible fixes (`+1 EV light` + `+1 EV albedo` → `+0.5 each` breaks both).

### Step 4.2 — Causal Phase Splitting
```text
1. Camera & Lens  ──►  2. Hero Proportions, Geometry & Joins (Asset/Preview Gate)
   ──►  3. Global Exposure / Tone Curve  ──►  4. Lighting
   ──►  5. Materials, Texture & Pattern Grammar  ──►  6. Detail & Containment
   ──►  7. Atmosphere  ──►  8. Final Color Grade
```
- **Foundation-First Rule:** If any confirmed P0/P1 changes **Camera framing**, **major hero
  silhouette/geometry**, or **Global Exposure / View Transform**, run and verify that foundation
  change FIRST before tuning downstream lighting or shaders.

### Step 4.3 — Preservation Contracts & `plan.json`
For every confirmed fix, attach:
- `change`: exact property/geometry/parameter to change
- `preserve[]`: explicit invariants that MUST NOT regress (drawn from `directives.json` & baseline)
- `sibling_sweep[]`: sibling panels/generators sharing the same formula
- `neighbor_interfaces[]`: adjacent seams/objects & potentially exposed background areas
- `verification_views[]`: required before/after & multi-angle crops

Write **`fidelity/rounds/rN/plan.json`** BEFORE rendering Round `N+1` with explicit per-shot
declared boxes (or explicit `scope: "global"` with `reason`) so `compare_rounds.py` enforces
fail-closed blast-radius checks.

### Step 4.4 — Conflict Graph Coloring for Parallel Opus 5.6 XHigh Swarm
1. Add an undirected conflict edge between Fix A and Fix B if they touch ANY shared source file,
   shared material/light/post config, binary asset (`.blend`, texture atlas), or overlapping gated
   region with non-linear interaction.
2. Partition into balanced conflict-free owner groups and publish a concise **Interface Contract**
   naming any new materials/helpers/assets and their single owner.

---

## 5. Checkout, Worktree, Preview Gate & Candidate Chain

| Scenario | Recommended Isolation | Why |
|---|---|---|
| Disjoint Python/code/shader/CSS source files, central build at end | `isolation: "shared"` with strict exclusive file lists | Zero merge overhead; fast iteration |
| Concurrent headless builds, publishes, or preview renders | `isolation: "worktree"` (one per worker) | Prevents temp-file/lock-file races |
| Binary assets (`.blend`, `.psd`, `.png`) | **Strictly 1 owner per binary file** | Git cannot 3-way merge binaries |
| Post-round archiving, scorecards, docs, website, PRs | Dedicated async Archive Coordinator (`isolation: "worktree"`) | Decouples archiving from Round `N+1`; zero file or GPU contention |

### Asynchronous Non-Blocking Round Archiving (Zero-Wait Cutover)
Never block Round `N+1` waiting for Round `N`'s scorecards, ledger, docs, website, or PR merge:
1. **Seal & freeze:** Commit Round `N`'s production files (`<R_N_PROD_SHA>`) and keep Round `N`'s local renders, judging outputs, and working studies in immutable round-numbered directories until Round `N`'s archive PR merges.
2. **Dispatch asynchronously:** Launch an independent Archive Coordinator (`mode: "async"`, `isolation: "worktree"` from `<R_N_PROD_SHA>`) carrying a self-contained handoff brief (sealed SHA, read-only local artifact paths, scores, blind A/B tallies, cross-review summary, owner directives, and active-thread cutoff). Authorize it to run any project-mandated doc/web subagents with `isolation: "shared"` inside its own archive worktree.
3. **Launch Round `N+1` immediately:** Branch Round `N+1` from `<R_N_PROD_SHA>` (or the last accepted base if rejected) in the production checkout and begin Wave 1 right away.
4. **Disjoint ownership & FIFO archive queue:** Production edits ONLY scene/code/lock/pair files and writes ONLY to `r<N+1>` paths; Archiving uses ZERO GPUs, reads Round `N` artifacts read-only, edits ONLY archive/docs/web/ledger files, serializes strictly behind any earlier in-flight archive PR (`origin/main` merge before editing), and merges into `main` with a true merge commit (`--merge`) so `<R_N_PROD_SHA>` stays a common Git ancestor for conflict-free future rounds.

### Candidate Verification Chain (With Selective Invalidation)
```text
approved baseline ─► implementation preview ─► blind Lens F Preview Gate (Phase 4.5)
  ─► atomic per-owner commit ─► full integrated render ─► fail-closed compare_rounds + integrated revalidation
```
- **Late-Edit Invalidation:** Bind every preview approval to exact artifact/geometry digests. If a
  subsequent edit modifies one asset, invalidate **only** the approvals and views affected by that
  asset's digest; reuse all unaffected cached sign-offs.
- **Granular Revert:** Because each owner records one atomic commit, revert ONLY the regressing
  owner's commit if Phase 5 flags an undeclared regression or newly introduced Form P1.

---

## 6. Blind A/B Pack Sanitization (Prevent Metadata Leaks!)

Never build blind A/B packs with `shutil.copy2` (which preserves file modification timestamps and
leaks older vs newer rounds to observant judges!). Always:
1. Copy candidate images with `shutil.copyfile` (or re-encode cleanly without source comments/EXIF).
2. Normalize `atime`/`mtime` across ALL candidate files in the pack via `os.utime(path, (T, T))`.
3. Strip round numbers, commit SHAs, and filenames from headers and paths (`shot05_A.png`,
   `shot05_B.png`), and randomize A/B assignment independently across Pack 1 and inverted Pack 2.
4. Keep the hidden mapping key outside the judges' inspected directory until all votes land.

---

## 7. Handling Agent / Tool Failures Cleanly

- **Auth / quota failure:** Report exact error; never silently mix models or effort levels.
- **Timeout / payload bloat:** Cancel via `task_cancel`, salvage verified partial outputs, and
  re-dispatch with narrower shards (e.g., 1–2 shots/turn; avoid dumping 100+ raw PNGs into one
  prompt — prefer compact multi-view asset sheets and demand-driven crops).
- **Invalid judge JSON:** Re-run `validate_findings.py`; bounce schema, telemetry-mismatch,
  photometric-vouching, or missing-attestation errors back immediately.
