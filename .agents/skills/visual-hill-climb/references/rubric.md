# Scoring Rubric, Axis F Gate, Vetoes, and Convergence Rules

## 1. Observable 0–10 Scale (Uniform Across All 12 + 1 Scored Dimensions)

Every judge (regardless of model family) MUST calibrate to the same observable inspection thresholds
grounded in viewing distance and verifiable evidence, not adjectives:

| Score | Observable Criterion | Telemetry / Evidence Requirement |
|---:|---|---|
| **10** | Blind viewer cannot distinguish Render from Gold at **1:1 native zoom**, with flawless real-world construction | All dimension telemetry & `form_attestation` checks pass; 0 open findings |
| **9** | Differences visible **only at 1:1 loupe inspection**; indistinguishable at full-frame | No open P0 or P1 in this dimension; MUST cite telemetry (Photometry) or `form_attestation` (Form dims) |
| **8** | Visible at full-frame **only when rapidly flipping/flickering** between Gold and Render | Minor P1/P2 only; scores `> 8.0` MUST cite valid domain-appropriate evidence |
| **7** | Visible **side-by-side at full-frame within a few seconds** | Moderate P1s present |
| **5–6** | **Obvious at first glance** in one major region, asset, or material | Must cite at least one concrete finding (scores `< 7.0` require finding IDs) |
| **3–4** | **Several major regions/assets wrong**, but scene identity/layout still recognizable | Multiple P0/P1 findings |
| **1–2** | **Key hero elements missing or fundamentally broken** | Blocking P0 findings |
| **0** | **Broken, blank, corrupted, or unusable** | Automatic integrity veto |

### No-Photometric-Vouching Rule (Enforced by `validate_findings.py`)
- Scores **`> 8.0`** in **`proportions_layout`**, **`detail_replication`**, or **`image_integrity`**
  MUST be supported by passing **`form_attestation`** entries (or verified `structure.json` ratios /
  containment metrics).
- Citing photometric metrics (`dE00`, `d_ev`, `micro_ratio`, `oklab_swd`) as justification for shape,
  proportions, trim, mounting, or structural integrity is a **validation error**.

### Effort-Level Calibration & Policy Rule
- Reasoning effort materially shifts scoring strictness (empirically ~0.7–1.4 points stricter at
  XHigh than High on identical images).
- **Never silently average, compare, or track deltas across mixed effort levels.** Use **XHigh**
  across every participating model family (`gemini-4-neon` `thought_level: "xhigh"`,
  `claude-opus-5-6` `effort: "xhigh"`, `gpt-6.3-astra` `reasoningEffort: "xhigh"`) for every score
  that gates a milestone or enters calibrated trajectories.
- If the owner explicitly authorizes a temporary quota-saving effort downgrade (e.g., High on one
  provider), record `effort_policy` explicitly in the report and ledger and **separate mixed-effort
  summaries from matched-XHigh calibrated trajectories**.

---

## 2. Severity Tiers (Photometric AND Structural / Form Definitions)

Severity accounts for **subject importance (hero vs background), real-world plausibility/function,
recurrence, and intended viewing conditions** — native-only visibility does NOT automatically excuse
a mechanically impossible or structurally broken hero part!

| Severity | Photometric / Surface Definition (`Lens P`) | Form, Construction & Plausibility Definition (`Lens F`) | Required Action |
|---|---|---|---|
| **P0 (Blocker)** | Wrong at first glance, violates a hard lock/gate, or exceeds P0 telemetry (`> 1.0 EV` hero luminance, `> 10 ΔE00` hero color, `> 2%` hero landmark shift, or render Integrity failure). **Cannot have `status: "inferred"`.** | Hero part missing, detached, or **mechanically/anatomically impossible at first glance** (e.g. hardware straddling a movable shut line, missing required anatomy/hands, severe collision/hole, violated hard lock). **Cannot be `inferred`.** | Fix immediately; caps shot at **`<= 7.0`** (`<= 5.0` for gross integrity failure); blocks acceptance & skips A/B. |
| **P1 (Major)** | Clearly visible side-by-side at full-frame (`0.5–1.0 EV` luminance, `6–10 ΔE00` color, obvious roughness/shadow/flatness/detail miss). | Clearly visible at full-frame without zoom, OR **hero internal/cross-object ratio error `> 8%`**, OR **panel curving the wrong way** (concave dent on convex body), OR **visibly broken/floating/un-mitered join**, OR **function-blocking mount**, OR **content overflowing frame / visibly off-center glyph**, OR **implausible anatomical grip/stance/spacing**, OR **lost intentional pattern repeat / broken motif grammar**, OR **conspicuous procedural clone row**, OR **stark intra-scene realism cliff (`F10`)**, OR **consequential whole-frame compositional regression**. | Prioritize immediately; **1 hero Form P1 caps shot `<= 8.5`**; **2+ hero Form P1s (or 3+ total P1s) cap shot `<= 8.0`**; newly introduced confirmed Form P1 blocks automatic acceptance of that commit. |
| **P2 (Polish)** | Visible only at 1:1 loupe inspection or subtle A/B flip (`0.25–0.5 EV`, `3–6 ΔE00`, minor wear/micro-texture polish). | Ratio error `3–8%`, or subtle craft/join/margin/wear refinement visible mainly at 1:1 with minor functional/identity impact. **CRITICAL:** Every unique or hero-asset Form P2 (`F1–F6`, `F10`) MUST be audited in cross-review and **tracked in the open-defect backlog to closure** (never silently dropped!). | Track hero Form P2s across rounds; batch surface P2s during polish rounds. |

*(Numeric thresholds such as `8%` ratio error and `8.5` hero Form P1 cap are calibrated starting
defaults — validate and adjust per project against a historical escape benchmark.)*

---

## 3. Orthogonal Axis F Gate, Weights, Caps, and Hard Vetoes

### Orthogonal Gate: Axis F (Form, Construction & Real-World Plausibility)
**NEVER average Axis F into the weighted visual mean.** Axis F is evaluated as an independent gate:
- **`axis_f.passed == true`** requires:
  1. `open_form_p0 == 0`
  2. `open_form_p1 == 0` (for milestone/release gates; routine rounds require `new_form_p1 == 0`)
  3. **`required_coverage == 100%`** — every required asset/part/check in `assets.json` has a valid
     evidence-backed `ok` or `n/a` verdict (zero `not_visible` or missing entries!).
- If any required hero part is `not_visible` or omitted from `form_attestation`, the shot score is
  automatically flagged **`provisional: true`** and **withholds milestone/release sign-off** until
  the missing view/asset sheet is generated and inspected.

### Default Per-Shot Weights (Sum = 100)
`Camera & Lens (8)` + `Proportions & Layout (12)` + `Luminance (10)` + `Contrast (8)` +
`Lighting (12)` + `Colour (10)` + `Material Response (10)` + `Texture (8)` +
`Detail Replication (8)` + `Atmosphere & Depth (5)` + `Image Integrity (4)` +
`Stylistic Match (5)` = **100**.
*(Domain packs in [domains.md](./domains.md) adjust weights for UI or photo-grading tasks.)*

### Cap & Veto Cascade (Recomputed Deterministically by `validate_findings.py`)
Compute the weighted mean across the 12 per-shot dimensions, then apply the **lowest** matching cap
(avoid double-counting one underlying defect across multiple dimensions):

| Trigger Condition | Score Effect / Gate Action |
|---|---|
| **Severe Image Integrity failure** (geometry hole, NaN/black frame, missing hero asset, gross clipping/artifact) | **FAIL** — Cap shot at **`5.0`** |
| **Violated project Lock** (`locks.json` constraint broken) | **FAIL** — Mandatory revert of the offending commit |
| **Any single dimension `< 5.0`** | Cap shot at **`6.0`** |
| **Camera & Lens `< 6.0` OR Proportions & Layout `< 6.0`** | Cap shot at **`6.5`** (fix foundation before lookdev!) |
| **Any confirmed P0 finding (Form or Photometric)** | Cap shot at **`7.0`** + block round acceptance |
| **Two or more confirmed hero Form P1s (`F1–F11`) OR three or more total confirmed P1s** | Cap shot at **`8.0`** |
| **One confirmed hero Form P1 (`F1–F11`)** | Cap shot at **`8.5`** *(and cap affected craft dimension at `<= 8.0`)* |
| **Unverified (`not_visible` / missing) required hero part in `assets.json`** | Mark shot **`provisional: true`**; withhold milestone/gate sign-off |
| **Newly introduced confirmed Form P1** (regression created by this round's edit) | Block automatic acceptance of that owner's commit |
| **Cross-shot / World Permanence / Holdout Consistency failure** | Blocks milestone acceptance until reconciled |

### Gate on the Worst Shot
- **Primary milestone gate:** `min(shot_scores) >= target_gate` (e.g., `9.0`), `axis_f.passed == true`
  (`provisional == false`), `open_P0 == 0`, and `open_P1 == 0`.
- Report `mean(shot_scores)` strictly as a secondary progress indicator alongside `worst_shot`.

---

## 4. Typed Creative Locks, Scoped Enforcement & Intent Resolution

Not every difference from Gold is a defect. Classify every lock in `locks.json` into one of four
classes with explicit **`suppresses`** (what NOT to penalize) and **`still_judge`** (what REMAINS
judged at full strictness):

| Lock Class | Meaning | Example `suppresses` vs `still_judge` |
|---|---|---|
| `invariant` | Hard project rule or non-negotiable asset spec | Suppresses removing/altering locked hero prop; **still judges** surrounding lighting, cleanliness, and adjacent joins |
| `preference` | Explicit owner aesthetic/directing choice overriding Gold | Suppresses reverting an approved color/pose/atmosphere; **still judges** physical craft, shading, and zero artifacts |
| `physics_tradeoff` | Physical realism intentionally deviating from static/stylized Gold (e.g. walking shutter motion blur, permanent static architecture, volumetric steam) | Suppresses penalizing peripheral walking blur or approved atmospheric occlusion; **still judges** stationary on-axis sharpness, denoising quality, and simulation artifacts |
| `reference_override` | Real-world / owner reference superseding ambiguous or flawed Gold | Suppresses copying flawed Gold silhouette/trim; **still judges** fidelity to the authoritative real-world reference |

### Structured Lock Scope (Avoid Over-Broad File/Keyword False Positives!)
- Prefer structured `scope: {subject, property, action}` over blunt whole-file or generic keyword
  locks (e.g., locking `art_home.py` wholesale wrongly blocks wallpaper fixes in the same file; a
  blanket `"add hand"` keyword wrongly flags approved non-POV character hands!). Keep
  `forbidden_keywords` only as tightly phrased supplementary guards.
- **Intent-Resolution Protocol:** If an apparently intentional artistic or physical element (e.g.
  atmosphere, camera blur, creative framing) is penalized across **two consecutive rounds**, DO NOT
  silently "fix" it away — **escalate once per round in a batched owner question with side-by-side
  images** to either fix it or codify a typed lock.
- **Scoped Re-Scoring & Chronology Integrity:** When a new lock is added *after* a round was judged,
  allow a **scoped re-score** touching ONLY the dimensions/findings affected by the new lock,
  recording a new `policy_hash` linking back to the original sealed judgment (preserving full audit
  chronology while updating live scorecards cleanly).

---

## 5. Round Acceptance, Partial Revert & Stopping Criteria

Absolute VLM scores carry `±0.25–0.35` run-to-run variance — larger than a typical `+0.13`
single-round gain. **Never accept or reject a round on raw absolute mean score alone.**

### 5.1 Four-Part Round Acceptance Protocol (Fail-Closed)
Accept Round `N+1` over Round `N` when **all five** hold:
1. **Zero Vetoes & Clean Axis F Delta:** Zero Integrity failures, zero Lock violations, zero open
   Form P0s, zero **newly introduced** confirmed Form P1s, and zero regressions on declared
   `preserve[]` invariants.
2. **Predicted Target Movement & Integrated Revalidation:** Targeted P0/P1 findings moved in the
   predicted direction (confirmed in `telemetry.json` / `structure.json` / `pattern_probe.py` AND
   re-verified inside the **delivered camera, lighting, and surrounding composition** — preview
   approval alone never auto-approves full integration!).
3. **Fail-Closed Blast-Radius Audit (`compare_rounds.py --plan plan.json`):** Comparing Round `N+1`
   vs Round `N` across 12×12 tiles shows `status == "PASS"` with zero undeclared tiles shifting
   `> ΔE2000 2.0` or `> 0.25 EV`, zero unverified native-space layout shifts, and zero regional
   `d_ev`/`dE00`/`micro_ratio` regressions. Missing plans fail closed (`INCOMPLETE`).
4. **Blind Order-Swapped Paired Preference (`3-family XHigh panel`):** Present sanitized blind packs
   (`shutil.copyfile`, uniform `os.utime`, stripped metadata) with randomized A/B order across Pack 1
   and inverted Pack 2. Score BOTH **Reference Agreement** AND **Object/Form Plausibility**. Majority
   preference favors Round `N+1` (or tied with P0/P1 closed and zero regressions).
   - **No Silent Override:** A shot or round that loses blind A/B is **rejected** (`blind_ab_passed:
     false`) unless an explicit owner directive names the exact attribute voters disliked — in which
     case the ledger records `integration_accepted: true, blind_ab_passed: false, owner_override: true`
     with `override_scope`!
5. **Preserve Granular Rollback:** Revert ONLY a regressing owner's atomic commit, keeping clean wins.

### 5.2 Anti-Oscillation, Holdouts & Plateau Rules
- **Anti-Oscillation Guard:** Track `(asset_or_region, dimension, parameter, sign)` in
  `fidelity/ledger.jsonl`. If the same `(region, dimension)` flips sign twice across consecutive
  rounds, **freeze that parameter immediately** and decouple the root cause (clone material, isolate
  light, or reconcile a Gold conflict in `locks.json`).
- **Anti-Overfitting & Off-Hero Guard:** Reserve **2–4 holdout frames/angles** never shown during
  Phase 4 implementation PLUS an **off-hero contact sheet** (8–12 draft frames/views covering assets,
  rear walls, queues, and closing bookends absent from hero stills). Evaluate holdouts every 2–3
  rounds and on every gate attempt.
- **Plateau & Strategy-Pivot Rule:** If **two consecutive rounds** produce `new_P0_P1 >= closed_P0_P1`
  OR blind A/B win rate stays `< 60%` OR structural/telemetry metrics flatten despite parameter tweaks,
  **stop tweaking numbers** and escalate to a **structural change** (remodel geometry against
  real-world refs, replace swatch/texture generator, overhaul rig/AOVs, or revise post-grade).

### 5.3 Done / Convergence Condition & Milestone Sign-Off (Phase 5c)
Stop hill-climbing when every shot (plus holdout/off-hero frames and Consistency gate) clears:
- **Axis A (Gold-Agreement Fidelity):** `min(shot_scores) >= target_gate`, `open_P0 == 0`,
  `open_P1 == 0`, 3-family blind A/B saturated.
- **Axis F (Form & Standalone Plausibility):** `axis_f.passed == true` with **`100%` required hero
  part coverage** (`provisional == false`), zero fatal standalone artifacts, and zero open hero Form
  P0/P1.
- **Axis B (Technical Architecture, Provenance & Delivery Proof — Phase 5c):** Independently verify
  commit SHA, manifest/output SHA-256 digests, cache invalidation keys, hard project gates/budgets,
  scoped locks, and full-resolution / temporal-motion / responsive delivery proof *(strictly obeying
  project-local render-mode policies — never auto-trigger expensive motion gates before both Visual
  and Technical release criteria or explicit owner authorization!)*.

Keep **Axis A, Axis F, and Axis B strictly separate** — never collapse them into one composite number.

---

## 6. Continuous Skill Calibration: Human-Escape Ledger & Historical Benchmark

Whenever a human reviewer catches a defect that passed a judged round or approved preview, append an
entry to `human_escapes[]` in `fidelity/ledger.jsonl` tagging the **exact failure stage**:
`not_rendered | not_in_crop | not_asked | missed_by_judge | dismissed_in_review | dropped_as_p2 |
preview_introduced | intent_conflict`.

- **Immediate corrective rule:**
  - `not_rendered` → add view to off-hero contact sheet or asset sheet.
  - `not_in_crop` → add asset/interface box to `assets.json` (never widen a mixed photometric box!).
  - `not_asked` → add part/check to `assets.json` or `preserve[]` contract.
  - `dropped_as_p2` → promote check class to mandatory Form cross-review & backlog tracking.
- **Benchmark verification:** Periodically replay a project-private hidden benchmark of historical
  escaped defects (dented panels, excessive overhangs, bad trim joins, seam-crossing mounts, wrong
  grip/stance, lost pattern repeat, clone rows, clipped text, PLUS clean controls and intentional
  locked deviations) through `Lens F` without hints. Target `>= 90%` recall on confirmed structural
  P0/P1 defects, `0` false positives against typed locks, and `100%` required coverage.
