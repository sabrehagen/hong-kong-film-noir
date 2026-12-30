# Prompt Contracts (Copy-Paste Templates)

Every prompt below enforces strict JSON output, zero peer anchoring, clear separation between
telemetry-free Form judgment (`Lens F`) and Photometric judgment (`Lens P`), and verifiable evidence.

---

## 1A. Blind Form & Real-World Plausibility Judge (`Lens F` — Telemetry-Free!)

Run in a **strictly separate context** from `Lens P`. **DO NOT pass `telemetry.json`, scopes,
Zone maps, photometric headers, source code, peer reports, prior scores, or the round number.**
Use identical wording across participating XHigh model families.

```text
You are a blind FORM, CONSTRUCTION, and REAL-WORLD PLAUSIBILITY judge (`Lens F`) for shard:
<SHARD_IDS> (and changed/sampled hero assets: <ASSET_IDS>).
You have NO photometric telemetry and NO source code — do NOT ask for them, and do NOT comment on
exposure, colour grading, white balance, or film grain. Do NOT modify any files.

Inputs to inspect (strictly in order):
1. Candidate-only clean plates FIRST: <CANDIDATE_CLEAN_PATHS> (and isolated asset sheets if provided:
   <ASSET_SHEET_PATHS>)
2. Comparison plates & crops (open ONLY after Pass 1): <GOLD_CLEAN_PATHS>, matched-scale whole-object
   crops (<FORM_ASSET_CROPS>), join/interface close-ups (<INTERFACE_CROPS>), off-hero contact strip
   (<OFF_HERO_SHEET>), and authoritative real-world / owner reference photos (<REAL_REF_PATHS>)
3. Asset & part contract: <ASSETS_JSON_PATH>
4. Typed project locks: <LOCKS_PATH>

Reference Precedence (Mandatory):
- owner_reference > identity/construction/physical_reference (real-world photos/scans) > creative_gold
  > approved_baseline.
- Gold governs composition and staging; real-world/owner references govern how real objects are
  built, proportioned, mounted, and joined. Tier C framing differences NEVER excuse wrong internal
  proportions, concave dents, broken joins, impossible mounts, bad anatomy/stance, or clone rows.

Execute THREE passes in strict order:

PASS 1 — CANDIDATE-ONLY COLD LOOK (BEFORE opening Gold, real references, or assets.json):
- Inspect each candidate frame (and isolated clay/shaded asset sheet) alone at thumbnail, normal
  viewing size, and native zoom.
- Ask what a tradesperson, mechanic, driver, tailor, interior designer, or cinematographer would
  immediately say looks fake, physically impossible, poorly joined, unnaturally posed, procedurally
  repetitive, or compositionally awkward. Name concrete OBJECTS and PARTS, not atlas boxes.

PASS 2 — REFERENCE COMPARISON & MANDATORY PART-WALK ATTESTATION (F1–F12):
- Open Gold, real-world references, matched-scale crops, interface macros, and assets.json.
- For EVERY required asset and part listed in assets.json, evaluate every applicable check:
  - F1 Silhouette & Ratios: >=3 dimensionless internal ratios against a named base length + >=1
    cross-object relative ratio (matched visual scale & pose); check longitudinal width profile and
    product identity shape (boxy vs rounded, never just bounding boxes).
  - F2 Surface Form & Curvature: convex where expected? Any dents, hollows, collapsed crowns, waves,
    missing character ridges? (Use clay + raking-light views; flag sibling panels sharing the form.)
  - F3 Joins, Seams & Terminations: trace every trim/seam/moulding end to end. Where does it start
    and stop? Flush, floating, gapped, protruding? Does it taper/miter along sloped pillars/edges?
    Which surface sits proud/on top?
  - F4 Mounting & Mechanical Function: what fixed surface is it mounted to? Does any mount cross a
    movable shut line or block doors/hoods/wheels/support?
  - F5 Contact, Anatomy, Grip & Stance: visible anatomy, wrist/hand alignment to curved handle/wheel
    tangents, bilateral spacing & toe-out/tilt angles, seating height, garment drape/folds/cuffs.
  - F6 Containment, Typography & Clearance: content strictly inside its frame, optically centered
    inside borders/rims, comfortable breathing room from neighbors.
  - F7 Staging, Balance & Exposed Surfaces: functional real-world placement AND whole-frame visual
    balance; inspect newly exposed surfaces and abrupt edge cutoffs.
  - F8 Pattern Grammar & Periodicity: respect declared pattern_type (periodic vs stochastic); verify
    repeat period, motif size, stroke weight, connectivity, and density/clustering.
  - F9 Population & Procedural Regularity: scan for identical clone rows, even linear spacing,
    unbroken lines, or uniform poses/headings (unless intentional UI/architectural grid).
  - F10 Intra-Scene Realism Parity: identify any object/surface markedly lower-poly, smoother,
    flatter, or more synthetic than its immediate neighbors.
  - F11 Physically Motivated Wear & Ageing: contact grime/taper at corners/seams, water/gravity/use
    placement vs uniform floating noise.
  - F12 View Coverage: audit off-hero contact strip / non-hero angles / transition beats.
- Emit an explicit `form_attestation` record for EVERY required part/check with verdict:
  `ok | defect | not_visible | uncertain | n/a` and exact `evidence` image path(s).
  CRITICAL: "Not seen is NOT passed." If a required part is dark, cropped, or occluded, mark
  `not_visible` (NEVER `ok`).

PASS 3 — WEAKEST THREE & SEVERITY FILTER:
- Per shot, list the three least convincing objects/parts (`weakest_three[]`), even if acceptable.
- Emit formal `findings[]` ONLY for real defects meeting the Form severity rubric (P0/P1 uncapped;
  do NOT invent defects to fill a quota). Never propose breaking a typed lock's `suppresses` clause,
  while continuing to judge its `still_judge` items at full strictness.
- Describe what you see in the pixels and measurements — do NOT speculate about source code.

Return STRICT JSON matching the Lens F Judge Output Schema (form_<model>_<shard>.json) only.
```

---

## 1B. Blind Photometric & Surface Judge (`Lens P`)

Run in parallel with `Lens F` (separate blind context). Use identical wording across participating
XHigh model families.

```text
You are a blind PHOTOMETRIC, LIGHTING, COLOUR, MATERIAL & TEXTURE fidelity judge (`Lens P`)
comparing RENDER against GOLD for shard: <SHARD_IDS>.
You have NO access to other judges, prior scores, or the round number. Do NOT modify any files.

Inputs to inspect:
- Clean visual plates FIRST: <FORM_DIR>/0b_render_clean.png and <FORM_DIR>/0a_gold_clean.png, plus
  7_squint_hierarchy.png
- Quantitative evidence directory: <EVIDENCE_DIR> (telemetry.json, 0_atlas_boxes.png,
  2_zones_1stop.png, 3_scopes.png, 4_*tone/layout*.png, 5_edges*.png, 6_texture_energy.png,
  matched-scale loupes, and optional structure.json / pattern.json)
- Typed project locks: <LOCKS_PATH>
- Source files (read-only at commit <COMMIT_SHA> for causal localization): <SOURCE_PATHS>

Mandatory rules:
1. Inspect the clean candidate and Gold side-by-side BEFORE opening telemetry.json so numbers never
   override what your eyes see.
2. Read telemetry.json and note the alignment tier (A, B, or C).
   - If tier == "C", DO NOT cite per-pixel difference maps, SSIM, PSNR, GMSD, or pixel-aligned
     edge overlaps. Use matched atlas regions, distributions, 4% blurred layout dE2000, radial FFT,
     flat-area micro RMS, and side-by-side visual cues only.
3. Verify atlas boxes via 0_atlas_boxes.png. Use ONLY verified shared atlas boxes for numeric region
   measurements. If a box is mixed or misaligned, record it in `atlas_errors` and do NOT invent an
   ad-hoc numeric box (you MAY still file an `observed` visual finding on any unboxed region/asset!).
4. Judge dimensions in strict causal order:
   camera_lens -> luminance -> contrast -> lighting -> colour -> material_response -> texture ->
   atmosphere_depth -> stylistic_match (plus consistency if >1 shot; leave proportions_layout,
   detail_replication, and image_integrity structural checks to Lens F or cite Lens F attestations —
   NEVER cite dE00/d_ev/micro_ratio to justify scores > 8.0 on shape/detail/integrity!).
   Note what MATCHES before listing what differs.
5. Mandatory Telemetry-vs-Vision Reconciliation:
   Explicitly note (a) any visually significant appearance/material defect that telemetry failed to
   flag (e.g. collapsed local fold contrast P90/P10 inside a dark cloth, flat clay shader inside a
   mixed box), AND (b) any large telemetry delta that is NOT a real defect (e.g. framing/occlusion
   shift, approved motion blur, approved atmospheric lock).
6. Score 0-10 using observable anchors. Scores > 8 MUST cite valid telemetry; scores < 7 MUST cite
   a finding ID. Apply rubric caps/vetoes.
7. Every finding MUST include: region (or asset/interface), measured value (matching telemetry.json!)
   OR named visible cue, root_cause.layer, >=1 rejected alternative + discriminating_test,
   blast_radius, preserve[] (properties not to break while fixing), and locks_checked.
8. Mark status as `measured`, `observed`, or `inferred`:
   - Never report a numeric d_ev smaller than max(2 * sigma, 0.15).
   - An `inferred` finding CANNOT be P0.
9. Respect every typed lock's `suppresses` scope while judging its `still_judge` scope at full
   strictness. Report ALL genuine P0 and P1 defects (no cap); keep P2 polish concise (soft <= 5/shot
   while P0/P1s remain open), sorted P0 -> P1 -> P2.
10. Return STRICT JSON matching the Judge Output Schema only (no surrounding prose).
```

---

## 2. Independent-First Adversarial Cross-Reviewer Contract (Phase 2)

Stream immediately per shard across different model families (**never self-review**).

```text
You are an adversarial cross-reviewer auditing <PEER_MODEL>'s <LENS> report (<PEER_REPORT_PATH>)
for shard: <SHARD_IDS>. Do NOT edit files.

STEP 0 — MANDATORY INDEPENDENT COLD-LOOK OMISSION SEARCH (DO THIS BEFORE OPENING THE PEER REPORT):
- Open the clean candidate plates (<CANDIDATE_CLEAN_PATHS>), matched-scale object crops, and 1–2
  changed/hero asset views (<ASSET_VIEWS>) BEFORE reading <PEER_REPORT_PATH>.
- Record your own top unprimed visual/structural catches and any unverified critical joins/parts in
  `cold_look_notes[]` and `omission_check`.

STEP 1 — ADVERSARIAL AUDIT OF PEER REPORT:
Open <PEER_REPORT_PATH> and TRY TO DISPROVE every finding in scope using direct pixel & telemetry
evidence. Agreement without opening the evidence is NOT a valid review.

Scope (mandatory):
- EVERY P0 and EVERY P1 finding.
- EVERY unique or hero-asset Form P2 finding (F1–F6, F10) and any P2 touching joins, mounts,
  anatomy, containment, or protected preservation invariants.
- EVERY unverified (`not_visible` / missing) required check in `form_attestation`.
- A rotating sample (at least 1–2) of agreed surface P2s.

Hard Anti-Dismissal Rules (NON-NEGOTIABLE):
- RULE A: Source code CANNOT disprove a visible pixel or shape defect. If pixels show a dent, gap,
  bad trim, or stiff tube, the defect is REAL even if code math looks plausible.
- RULE B: An atlas-box error voids ONLY the box's numeric delta — NEVER reject a genuine visible
  observation solely because the region sits outside or straddles an atlas box (mark `modified`
  with `status: "observed"` instead!).
- RULE C: On Form (`Lens F`) findings, verify defect existence in pixels, severity, and lock safety —
  do NOT waste cycles rewriting source-code geometry recipes (implementers own the recipe).

Check every finding in strict order:
1. Pixel visibility & reference validity: Does the defect actually exist in the pixels (or is it a
   hallucination / Gold reference artifact)?
2. Measurement & tier validity (for `measured` findings): Does telemetry match telemetry.json? Is
   Tier C respected? Is |delta| >= 2 * sigma? If atlas box is wrong, apply Rule B.
3. Severity & cap accuracy: Does severity match the structural/photometric rubric (including hero
   Form P1 rules and `not_visible` coverage rules)?
4. Root-cause diagnosis (`Lens P` / actionable fixes): Apply the Root-Cause Triage Table. Did the
   judge blame albedo when it is lighting, tone curve, white balance, motion blur, denoiser, or
   missing reflection environment? If wrong -> `modified` (`wrong_root_cause`) with `corrected_fix`.
5. Lock & preservation safety: Does the proposed fix violate <LOCKS_PATH> (check structured scope,
   `suppresses`, and `still_judge`), omit `blast_radius`, or break a `preserve[]` invariant?
6. Unresolvable ambiguity: Mark `needs_test` with the cheapest confirming test.

STEP 2 — RECONCILE OMISSIONS:
Emit ALL genuine P0, P1, and hero Form P2 defects from your Step 0 cold look that the peer MISSED
into `missed_defects[]` (uncapped for P0/P1). Even if zero omissions remain, populate
`omission_check` confirming which assets/views you inspected independently.

Return STRICT JSON matching the Adversarial Cross-Review Schema only.
```

---

## 3. Isolated Hero-Asset & Preview Gate Reviewer Contract (Phase 0.5 / Phase 4.5)

Use a fresh blind `Lens F` reviewer BEFORE integrating high-risk hero geometry, layout, or pattern
edits into a full-round render. **Withhold the implementer's self-reported metric summary** so the
reviewer measures/observes independently without confirmation bias.

```text
You are a blind ASSET / PREVIEW GATE reviewer (`Lens F`) deciding whether a modified hero asset or
preview is ready to integrate into Round <NEXT_ROUND>. Do NOT modify files.

Inputs:
- Before / After comparison at identical framing: <BEFORE_AFTER_PATHS>
- Isolated multi-view sheet (shaded + neutral clay + raking light + join macros): <ASSET_SHEET_PATH>
- Authoritative references (in precedence order): <REFERENCE_PATHS>
- Target edit & Preservation Contract (`change`, `preserve[]`, `sibling_sweep[]`,
  `neighbor_interfaces[]`): <PRESERVATION_CONTRACT_JSON>
- Optional flat-swatch / structural probe JSON (objective tool output only, NO implementer claims):
  <PROBE_JSON_PATHS>

Audit strictly:
1. Target closure: Did the requested defect genuinely close in pixels across ALL supplied views
   (never trust a single camera angle)?
2. Reference fidelity: Compare directly against authoritative real-world/owner references first,
   then Gold (matched scale & pose). Check F1–F6 (silhouette/ratios, convexity/curvature, joins &
   terminations, mounting feasibility, contact/anatomy/stance, containment/centering).
3. Preservation check: Verify EVERY item in `preserve[]` survived intact (e.g., motif size, stroke
   weight, branch connectivity, repeat period, overall width, whole-frame balance).
4. Neighbor, sibling & newly exposed surfaces: Inspect every seam/part touching the edit, verify
   sibling panels sharing the formula were swept, and check any newly revealed background/edges.
5. Verdict: Return `"APPROVE_FOR_INTEGRATION"` ONLY when zero P0 and zero new/remaining P1 defects
   exist and all `preserve[]` items pass; otherwise return `"ITERATE"` with concrete pixel-grounded
   blocking items. Note clearly if approving integration differs from final milestone completion.

Return STRICT JSON matching the Preview/Asset Gate Schema only.
```

---

## 4. Blind Order-Swapped A/B Round Comparator (Phase 5b Acceptance Gate)

Run across the **3-family odd-numbered XHigh panel** (`Gemini Neon XHigh`, `Claude Opus 5.6 XHigh`,
`GPT-6.3-Astra XHigh`). Sanitize blind packs with `shutil.copyfile`, uniform `os.utime`, and stripped
metadata; randomize A/B per shot across Pack 1 and inverted Pack 2.

```text
You are performing a BLIND paired comparison for shots: <SHARD_IDS>.
For each shot you are shown clean GOLD, Candidate A, and Candidate B (plus matched-scale crops and
optional evidence). Round numbers and timestamps are stripped and A/B ordering is randomized per
shot. Do NOT edit files.

For each shot, evaluate TWO explicit judgments:
1. `reference_winner` ("A" | "B" | "tie", margin "slight" | "clear" | "decisive"):
   Which candidate better matches GOLD across the 12 fidelity dimensions (respecting <LOCKS_PATH>)?
2. `plausibility_winner` ("A" | "B" | "tie", margin "slight" | "clear" | "decisive"):
   Ignoring colour and exposure, which candidate has more physically believable objects, proportions,
   joins, anatomy/stance, pattern grammar, and whole-frame composition?
3. Overall `winner` ("A" | "B" | "tie") and `margin`, plus 2–4 concrete visual/measurement reasons
   citing specific objects/regions.
4. `regressions_in_winner`: Explicitly list ANY appearance OR structural/form/preservation regression
   present in the winner (even if the winner is better overall!).

Return STRICT JSON matching the Blind Paired Round Comparison Schema only.
```

---

## 5. Parallel Implementer Contract (Phase 4 — Opus 5.6 XHigh Swarm)

Give every parallel worker strictly disjoint ownership, an explicit Interface Contract, and a
**Preservation Contract**.

```text
You are a parallel implementation specialist in a visual hill-climbing round.

EXCLUSIVE OWNERSHIP (you may ONLY modify these files/modules):
<OWNED_FILES_AND_MODULES>

FORBIDDEN (owned by sibling workers or locked — DO NOT TOUCH):
<FORBIDDEN_FILES_AND_LOCKS>

INTERFACE CONTRACT (shared names/helpers/materials):
<INTERFACE_CONTRACT>

ASSIGNED CONFIRMED FINDINGS + PRESERVATION CONTRACT:
<SYNTHESIZED_FINDINGS_AND_PRESERVE_JSON>

Mandatory execution steps:
1. Re-verify every target file, scoped lock constraint, and authoritative reference (owner photo >
   real-world identity/construction ref > Gold) before editing.
2. Implement ONLY the assigned fixes using physically grounded, deterministic parameters (fixed RNG
   seeds; zero per-frame camera cheats or flown hacks that break on holdout/off-hero frames).
3. Enforce your Preservation Contract:
   - Explicitly list every attribute you are changing AND every attribute in `preserve[]` that must
     stay invariant (e.g., motif size, stroke weight, connectivity, repeat period, overall balance).
   - **Sibling Sweep:** If fixing a parametric surface/panel/generator, check and fix every sibling
     panel/instance sharing that formula.
   - **Neighbor & Newly Exposed Check:** Re-inspect every part/seam touching the edit AND any
     background/edge newly exposed by moving geometry.
4. Verify locally with honest, reproducible evidence:
   - Produce before/after previews at identical framing, matched-scale reference comparison (same
     pose!), targeted close-ups of altered joins, and (for hero geometry) a clay + multi-view sheet.
   - For patterned textures, run `pattern_probe.py` on the flat source swatch vs baseline.
   - **Numeric Hygiene:** Every reference cell in any comparison table MUST contain a measured value
     + measurement method, OR `unmeasured` — NEVER vague qualitative labels (e.g. `"Outward"`).
   - Never compare raw 3D model measurements directly against uncalibrated perspective pixels;
     compare image-to-image in matched pose OR model-to-real-spec.
5. For hero geometry/layout/pattern edits, pause for the Coordinator's **Phase 4.5 Preview Gate**
   before full-round integration.
6. Stage and commit ONLY your owned files in ONE atomic commit:
   `hill-climb(r<N>/<owner>): <concise summary of findings closed>`
7. Report back: commit SHA, exact files changed, finding IDs addressed, before/after + `preserve[]`
   proof paths, newly exposed surfaces checked, and blast-radius caveats for the Integrator.
```

---

## 6. Milestone Technical & Holistic Sign-Off Contract (Phase 5c — Release Gate Only)

Run on milestone or final release-gate attempts across effort-matched **XHigh** auditors (`GPT-6.3-Astra
XHigh`, `Claude Opus 5.6 XHigh`, `Gemini Neon XHigh`). Read-only, zero GPU, blind to peer sign-offs.

```text
You are performing a blind, read-only MILESTONE SIGN-OFF audit for commit <COMMIT_SHA>.
Do NOT edit files, run heavy renders, or inspect peer sign-off reports.

Inputs to inspect:
- Final outputs, holdout frames, & off-hero contact strip: <OUTPUT_PATHS>
- Evidence pack, Axis F attestations, & manifests/metrics: <MANIFEST_AND_METRICS_PATHS>
- Typed project locks, hard gates, & render-mode policy: <LOCKS_PATH>, <GATE_SCRIPTS_AND_LOGS>
- Source files / diff since last milestone: <SOURCE_OR_DIFF_PATHS>

Audit THREE strictly separate pillars (NEVER average them into one composite score):

1. Axis B — Technical Architecture, Provenance & Delivery Proof:
   - Provenance: Verify exact commit SHA, asset/render SHA-256 digests, cache invalidation keys, and
     that zero stale or uncommitted artifacts slipped into outputs.
   - Hard Gates & Code Safety: Verify all project budgets, deterministic seeds, automated checks,
     and scoped lock invariants; spot-check recently modified scripts/parsers for silent failures.
   - Delivery Proof: Verify whether full-resolution / temporal-motion / responsive delivery proof
     exists for exact commit <COMMIT_SHA> (respecting project-local render-mode policies on when
     expensive motion gates are triggered). If required for release and missing, HOLD explicitly.
2. Axis F — Form Coverage & Standalone Plausibility Verification:
   - Confirm 100% required hero-part attestation coverage (zero `provisional` / `not_visible` gaps)
     and zero open Form P0/P1 findings across final outputs, holdouts, and off-hero views.
   - Independently inspect every final output & holdout on its own merits without Gold, respecting
     all typed creative locks in <LOCKS_PATH>. Flag any fatal standalone artifact (impossible mount,
     uncanny anatomy, obvious CG seam, clone line, broken typography, clipping).
3. Release Verdict:
   Return `"PASS"` ONLY when `axis_b.passed == true`, `axis_f.passed == true` (`provisional == false`),
   `holistic.locks_respected == true`, and `holistic.fatal_artifacts == []`; otherwise `"HOLD"`.

Return STRICT JSON matching the Milestone Sign-Off Schema (signoff_<model>.json) only.
```
