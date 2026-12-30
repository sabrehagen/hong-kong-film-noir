# Step 2 Runbook: Gold Reference Generation, QA & Handoff to `visual-hill-climb`

Once `scripts/init_project.py` has created `docs/references/GOLD_BRIEF.md` and validated all Step 1
files, execute Step 2 **immediately without asking the user to re-specify requirements**. Pause for
user input ONLY at the **Gold Lock Approval Gate** (Step 4 below).

---

## 1. Dispatch `GPT-6.3-Astra` (`codex`) with `GOLD_BRIEF.md`

First call `orchestrator_capabilities` (if not already called in this thread) to confirm the `codex`
provider and `gpt-6.3-astra` model are healthy. Then call `delegate_task`:

```json
{
  "title": "Generate Gold Reference Suite (<project_slug>) via GPT-6.3-Astra",
  "role": "design",
  "mode": "async",
  "isolation": "shared",
  "target": {
    "providerInstanceId": "codex",
    "model": "gpt-6.3-astra",
    "options": { "reasoningEffort": "medium" }
  },
  "task": "<PASTE COMPLETE VERBATIM CONTENTS OF docs/references/GOLD_BRIEF.md>"
}
```

- Use `reasoningEffort: "medium"` by default (fast, high adherence to dense prompts); upgrade to
  `"high"` for complex multi-building architectural canopies or strict cross-view geometry.
- Wait reactively for completion — do not poll `task_status`.

---

## 2. What `GOLD_BRIEF.md` Enforces (Why It Works in One Shot)

`scripts/init_project.py` automatically compiles `GOLD_BRIEF.md` with four proven mechanisms that
prevent cross-shot drift and AI artifacts:

1. **Identical Photographic & Negative Preamble:** Prepended verbatim to every single `image_gen`
   prompt so grain, lens character, shadow depth, color neutrality, and hard negative rules (e.g.,
   zero POV hands, zero cyberpunk/HDR casts, zero watermarks/captions) stay uniform across the set.
2. **Repeated Hero-Asset Continuity Blocks:** Every recurring hero asset (vehicle spec, facade
   material, wardrobe/footwear, signature stall, exact verbatim signage) is pasted identically into
   every shot prompt where it appears.
3. **Multi-View Image Conditioning Order:** Shots are ordered topologically:
   - **Anchor shots** (establishing wide / hero lookup / ground macro) generate first.
   - **Dependent shots** (e.g., doorway reveal, look-back, interior rooms) explicitly receive their
     `continuity_sources` PNGs as input images to `image_gen`, instructing the generator to match
     door color/hinge side, window blinds/lamp, tile pattern, and exterior sightlines verbatim.
4. **4 Mandatory Deliverables in `docs/references/gold/`:**
   - Individual full-resolution borderless PNGs (`<NN>_<slug>.png`, uniform resolution e.g. `1664×936`),
   - A clean, borderless, caption-free stitched `contact_sheet.jpg`,
   - `PROMPTS.md` — verbatim `image_gen` prompts + any localized edit passes executed,
   - `BLENDER_NOTES.md` — concise material, scale, lighting, and spatial cues extracted for 3D builders.

---

## 3. Director QA Audit (Target `>= 9.0 / 10` Before User Review)

When the design subagent finishes, **open every single generated PNG individually with `read_file`**
(never judge from thumbnails alone) and audit all 7 failure modes:

| # | Check | Reject / Edit Trigger |
|---|---|---|
| 1 | **Spatial & Elevation Continuity** | Steps go UP instead of DOWN, door hinges flip left↔right across views, interior rooms flip sides relative to exterior windows/doorways. |
| 2 | **Readable Text & Signage** | AI gibberish glyphs, garbled characters, wrong language/script, or unintended invented text on hero signs/menus/plates. |
| 3 | **Hard Rule Compliance** | Any stray POV hand/wrist/arm/handle, unwanted bystander hands/faces, captions, borders, or watermarks. |
| 4 | **Physical Landmark Uniqueness** | Same signature business/sign duplicated on both sides of a street or teleporting between shots. |
| 5 | **Hero Asset & Era Authenticity** | Wrong vehicle silhouette/mirror placement, anachronistic modern props, wrong paving pattern/tile material, wrong wardrobe/footwear. |
| 6 | **Atmosphere & Color Neutrality** | Artificial magenta/cyan cyberpunk wash, blown digital HDR glow, sterile clean archviz surfaces, or inconsistent day/night lighting across shots. |
| 7 | **Resolution & Framing Hygiene** | Non-uniform image dimensions, cropped borders, split-screen montage inside one frame, or broken perspective. |

### Targeted Revision Protocol (Localized Edits, Not Blind Restarts)
- If a shot already scores **`>= 9.0 / 10`**, **KEEP IT byte-for-byte**.
- If a shot has a strong composition (`7.5–8.5 / 10`) with 1–3 localized defects (e.g., a stray hand,
  a misplaced mirror, readable text accidentally mirrored in a puddle, one garbled sign), send a
  follow-up revision to `gpt-6.3-astra` instructing a **localized photo-edit pass** using that exact
  PNG as input (*"Keep framing, lighting, architecture, and all other details unchanged; edit ONLY..."*).
- Only regenerate a shot from scratch if its fundamental camera angle, elevation, or room layout is
  broken (passing an approved sibling shot as the continuity input).
- Record every revision pass at the bottom of `docs/references/gold/PROMPTS.md`.

---

## 4. User Gold Lock Approval Gate

Once every shot passes Director QA at `>= 9.0 / 10`:

1. Present `docs/references/gold/contact_sheet.jpg` (and links to each individual PNG, `PROMPTS.md`,
   and `BLENDER_NOTES.md`) to the user with a brief per-shot quality & continuity summary.
2. Ask one clear question: **"Approve and lock these as our immutable Gold References, or list any
   adjustments you want before we start the 3D/visual build?"**
3. If the user requests changes:
   - Archive the previous pass (`docs/references/gold_v1/`),
   - Run one targeted `gpt-6.3-astra` revision pass incorporating every user note verbatim,
   - Re-verify and present the updated contact sheet until the user gives explicit **Gold Lock**.
4. **Apply any post-Gold Easter eggs cleanly:** If the user asks for a deliberate text/prop change
   after Gold is locked (e.g. changing a sign's text without regenerating the whole Gold suite),
   immediately add it to `fidelity/locks.md` AND `fidelity/locks.json` (with `forbidden_keywords`)
   so judges in Step 3 never penalize it against Gold.

---

## 5. Handoff to Step 3 (`visual-hill-climb`)

Immediately after User Gold Lock:

1. **Freeze Gold paths** in `docs/references/gold/` (never overwrite locked Gold files).
2. **Complete `fidelity/pairs.json` Region Atlas:**
   - Confirm every pair's `"gold"` path points to its locked PNG in `docs/references/gold/`.
   - Populate normalized `[x0, y0, x1, y1]` `"gold"` boxes for each shot's 3–5 hero/anchor regions
     (and once Round 0 renders exist, populate `"render"` boxes and inspect `0_atlas_boxes.png`).
3. **Run `CONTRACT.md` Early De-Risk Checks** (tooling/Blender/GPU/OIDN/EXR I/O + fast camera
   greybox across hero shot frames) before spending full compute.
4. **Launch Round 0 Clean-Sheet Build** (`Claude Opus 5.6 XHigh`) against `CONTRACT.md`,
   `core/world.py`, `docs/references/gold/`, `BLENDER_NOTES.md`, and `fidelity/locks.md`.
5. **Activate `visual-hill-climb`** on Round 0 renders (`fidelity_pack.py` → Blind XHigh Judges →
   Adversarial Cross-Review → Conflict-Free Parallel Implementers → Blast-Radius & Blind A/B Gate).
