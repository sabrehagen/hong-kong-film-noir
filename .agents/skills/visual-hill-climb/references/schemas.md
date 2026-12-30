# JSON Schemas & Data Contracts

All judge reports (`Lens F` & `Lens P`), cross-review verdicts, preview gates, blind A/B votes,
sign-offs, asset/atlas definitions, owner directives, and ledger entries are **strict JSON**
validated by [validate_findings.py](../scripts/validate_findings.py). No narrative essays.

---

## 1. Pairs & Shared Region Atlas (`fidelity/pairs.json`)

Boxes are normalized `[x0, y0, x1, y1]` fractions in `[0.0, 1.0]` (origin top-left). In Tier A/B,
`render` may match `gold`; in Tier C, `gold` and `render` boxes isolate the **same semantic material
surface** at each image's own framing. **Keep `pairs.json` regions focused on clean photometric
surfaces** — define hero objects, joins, ratios, containment, and patterns in `assets.json` (below)
so surface boxes never get forced to mix unrelated components.

```json
{
  "project": "my-scene",
  "framing": "equivalent",
  "pairs": [
    {
      "id": "shot05",
      "frame": 1150,
      "gold": "references/05_gold.png",
      "render": "stills/r15/f1150.jpg",
      "prev": "stills/r14/f1150.jpg",
      "regions": [
        {
          "name": "near_paving",
          "role": "hero",
          "gold": [0.54, 0.79, 0.71, 0.96],
          "render": [0.58, 0.83, 0.74, 0.98]
        },
        {
          "name": "vehicle_roof",
          "role": "hero",
          "gold": [0.31, 0.48, 0.44, 0.56],
          "render": [0.33, 0.49, 0.46, 0.57]
        }
      ]
    }
  ]
}
```

---

## 2. Hero Asset, Part, Interface & Reference Manifest (`fidelity/assets.json`)

Powers **Phase 0.5 (Digest-Cached Asset Gate)**, **`Lens F` Part-Walk Attestations**,
**`fidelity_pack.py --assets` whole-object & interface crops**, **`structure_probe.py`**, and
**`validate_findings.py --assets` coverage enforcement**.

```json
{
  "schema_version": "2.0",
  "assets": [
    {
      "id": "hero_vehicle",
      "role": "hero",
      "real_world_identity": "1995-2010 compact sedan (optional; null if fictional)",
      "geometry_digest": "sha256:9a4f...c812",
      "references": [
        {
          "id": "ref_front34",
          "path": "references/real/sedan_front34.jpg",
          "kind": "construction_reference",
          "view": "front_3q",
          "authoritative_for": ["F1", "F2", "F3", "F4"]
        },
        {
          "id": "gold_shot04",
          "path": "references/gold/04_profile.png",
          "kind": "creative_gold",
          "view": "side_profile",
          "authoritative_for": ["composition", "lighting", "colour"]
        }
      ],
      "shots": {
        "shot04": {
          "gold_box": [0.43, 0.50, 0.96, 0.86],
          "render_box": [0.40, 0.54, 0.97, 0.88]
        }
      },
      "parts": [
        {
          "id": "hood_panel",
          "required": true,
          "checks": ["F1", "F2"],
          "expected_curvature": "convex",
          "sibling_parts": ["trunk_lid"],
          "views": ["shot01", "shot04", "asset_sheet:front_3q", "asset_sheet:clay_raking"]
        },
        {
          "id": "side_beltline_trim",
          "required": true,
          "checks": ["F3"],
          "starts_at": "front_pillar_slope",
          "ends_at": "rear_window_edge",
          "must_be_flush": true,
          "interface_boxes": {
            "shot04": [0.58, 0.62, 0.72, 0.70]
          }
        },
        {
          "id": "wing_mirror_mount",
          "required": true,
          "checks": ["F1", "F4"],
          "mounted_to": "fixed_fender",
          "must_not_cross": ["hood_shut_line"],
          "interface_boxes": {
            "shot01": [0.54, 0.62, 0.63, 0.70]
          }
        }
      ],
      "ratios": [
        {
          "name": "front_overhang_to_wheelbase",
          "shot": "shot04",
          "base_label": "wheelbase",
          "gold_pts": { "num": [[0.44, 0.74], [0.55, 0.74]], "den": [[0.55, 0.74], [0.85, 0.74]] },
          "render_pts": { "num": [[0.41, 0.76], [0.53, 0.76]], "den": [[0.53, 0.76], [0.84, 0.76]] },
          "tol": 0.03
        }
      ],
      "containment": [
        {
          "id": "windscreen_sign_text",
          "shot": "shot01",
          "frame_box": [0.640, 0.632, 0.690, 0.654],
          "content_box": [0.643, 0.635, 0.687, 0.651],
          "min_margin_frac": 0.05,
          "max_center_offset_frac": 0.08
        }
      ],
      "patterns": [
        {
          "id": "interior_wallpaper",
          "pattern_type": "staggered_periodic",
          "swatch": "textures/wallpaper_curr.png",
          "prev_swatch": "textures/wallpaper_prev.png",
          "preserve": ["motif_diameter", "stroke_width", "connectivity", "repeat_period"]
        }
      ]
    }
  ]
}
```

- `references[].kind`: `owner_reference | identity_reference | construction_reference | physical_reference | creative_gold | approved_baseline | negative_reference`
- `patterns[].pattern_type`: `periodic | staggered_periodic | quasi_periodic | stochastic | unique | unknown`

---

## 3. Typed & Scoped Locks File (`fidelity/locks.json`)

Machine-checked by `validate_findings.py`. Supports **structured scoped locks** (preferred — avoids
whole-file or generic-keyword false positives) alongside backward-compatible `forbidden_keywords`,
`protected_regions`, and `protected_files`.

```json
{
  "locks": [
    {
      "id": "no_pov_hands",
      "class": "invariant",
      "description": "First-person POV hands/wrists/sleeves never enter frame; non-POV driver hands on wheel ARE required",
      "scope": {
        "subject": "pov_camera_rig",
        "property": "hands_wrists_sleeves",
        "action": "forbid_addition"
      },
      "suppresses": ["adding POV hands on door or props"],
      "still_judge": ["non-POV character anatomy and wheel-rim grip alignment"],
      "forbidden_keywords": ["add pov hand", "show pov wrist", "hand on door handle"]
    },
    {
      "id": "cinema_walking_motion_blur",
      "class": "physics_tradeoff",
      "description": "Physically accurate cinema shutter blur on continuous walking frames",
      "scope": {
        "subject": "walking_frames",
        "property": "peripheral_motion_blur",
        "action": "suppress_penalty"
      },
      "suppresses": ["peripheral motion blur and walking-frame micro_ratio drops vs static Gold"],
      "still_judge": ["stationary on-axis sharpness", "material fidelity", "stationary frames"],
      "forbidden_keywords": ["disable motion blur", "shorten shutter", "add walk pause"]
    },
    {
      "id": "locked_wall_paintings",
      "class": "invariant",
      "description": "Three specific paintings are SHA-256 frozen (do NOT lock unrelated wallpaper in the same module!)",
      "scope": {
        "subject": "wall_paintings_01_02_03",
        "property": "image_pixels",
        "action": "freeze"
      },
      "suppresses": ["regenerating or replacing the 3 locked paintings"],
      "still_judge": ["frame spacing, breathing room above furniture, surrounding wallpaper"],
      "protected_regions": ["i01:painting_scroll"],
      "forbidden_keywords": ["replace painting", "regenerate painting"]
    }
  ]
}
```

- `locks[].class`: `invariant | preference | physics_tradeoff | reference_override`

---

## 4. Owner Directive & Preservation Ledger (`fidelity/directives.json`)

Prevents repeated regressions when fixing one attribute (e.g. density) accidentally breaks others
(connectivity, motif size, stroke weight, repeat period, room balance).

```json
{
  "directives": [
    {
      "id": "DIR-014",
      "quote": "Make the wallpaper less clumped without losing connected stems, flower size, stem weight, or repeating blocks",
      "asset": "interior_wallpaper",
      "attribute": "cluster_density",
      "direction": "decrease",
      "target": "airy vintage half-drop repeat",
      "preserve": ["branch_connectivity", "motif_diameter", "stroke_width", "repeat_period", "palette"],
      "status": "active",
      "superseded_by": null
    }
  ]
}
```

---

## 5. Lens F Output Schema (`form_<model>_<shard>.json`)

Telemetry-free Form & Real-World Plausibility report. **Zero photometric citations allowed.**
All genuine P0 and P1 findings are uncapped; hero Form P2s are tracked to closure.

```json
{
  "schema_version": "2.0",
  "lens": "form",
  "judge_model": "claude-opus-5-6",
  "effort": "xhigh",
  "shard": "shot04",
  "cold_look_notes": [
    "Vehicle front overhang reads visibly stretched relative to wheelbase; beltline trim stops abruptly on rear pillar"
  ],
  "shots": [
    {
      "shot": "shot04",
      "frame": 1060,
      "provisional": false,
      "axis_f_passed": false,
      "form_attestation": [
        {
          "asset": "hero_vehicle",
          "part": "hood_panel",
          "check": "F2",
          "verdict": "defect",
          "evidence": ["asset_sheets/hero_vehicle_clay_raking.png"],
          "reference": "ref_front34",
          "finding_ids": ["opus:shot04-F2-01"]
        },
        {
          "asset": "hero_vehicle",
          "part": "wing_mirror_mount",
          "check": "F4",
          "verdict": "ok",
          "evidence": ["form/interface_wing_mirror_mount_shot01.png"],
          "reference": "ref_front34"
        }
      ],
      "weakest_three": [
        {"asset": "hero_vehicle", "part": "hood_panel", "note": "Front nose profile dips concave before grille"},
        {"asset": "hero_vehicle", "part": "side_beltline_trim", "note": "Beltline floats 14mm with divider poking below"},
        {"asset": "street_crowd", "part": "left_queue", "note": "Four umbrellas align in an unbroken straight row"}
      ],
      "findings": [
        {
          "id": "opus:shot04-F2-01",
          "lens": "form",
          "shot": "shot04",
          "frame": 1060,
          "dimension": "image_integrity",
          "defect_class": "curvature",
          "check": "F2",
          "severity": "P1",
          "origin": "asset",
          "asset": "hero_vehicle",
          "part": "hood_panel",
          "region": "hero_vehicle:hood_panel",
          "asset_importance": "hero",
          "visibility": "normal_view",
          "evidence_kind": "visual",
          "observation": "Front 25cm of hood slopes concave inward before the grille instead of holding a convex crown",
          "evidence": ["asset_sheets/hero_vehicle_clay_raking.png", "form/asset_hero_vehicle_shot04.png"],
          "reference_ids": ["ref_front34", "gold_shot04"],
          "root_cause": {
            "layer": "geometry",
            "location": "unassigned_to_lens_f",
            "alternatives": ["lighting_reflection"],
            "discriminating_test": "Hollow persists identically in neutral clay + raking-light view"
          },
          "fix": {
            "change": "Restore strictly convex longitudinal crown profile to the hood center and front lip",
            "sibling_sweep": ["trunk_lid"],
            "preserve": ["overall_height", "fender_shut_line_gap"],
            "verification_views": ["asset_sheet:clay_raking", "shot01", "shot04"],
            "blast_radius": ["shot01", "shot04", "i04"],
            "locks_checked": ["no_pov_hands"]
          },
          "intent_status": "required",
          "disposition": "needs_fix",
          "confidence": 0.92,
          "status": "observed"
        }
      ]
    }
  ]
}
```

---

## 6. Lens P / Combined Judge Output Schema (`judge_<model>_<shard>.json`)

Backward-compatible with existing `judge_*.json` reports, extended with `schema_version`, `lens`,
`provisional`, `reconciliation`, `preserve[]`, and strict finding namespacing (`<judge>:<shot>-<dim>-<nn>`).

```json
{
  "schema_version": "2.0",
  "lens": "photometry",
  "judge_model": "gemini-4-neon",
  "effort": "xhigh",
  "effort_policy": "matched_xhigh",
  "shard": "shot05",
  "shots": [
    {
      "shot": "shot05",
      "frame": 1150,
      "tier": "C",
      "provisional": false,
      "atlas_errors": [],
      "dimension_scores": {
        "camera_lens": 8.5,
        "proportions_layout": 8.5,
        "luminance": 6.5,
        "contrast": 7.5,
        "lighting": 7.0,
        "colour": 8.0,
        "material_response": 7.5,
        "texture": 8.5,
        "detail_replication": 8.0,
        "atmosphere_depth": 8.0,
        "image_integrity": 9.0,
        "stylistic_match": 7.5
      },
      "weighted_score": 7.80,
      "applied_cap": 7.0,
      "final_score": 7.0,
      "reconciliation": {
        "visible_not_in_telemetry": ["Dark trouser crease P90/P10 contrast collapses inside mixed clothing box"],
        "telemetry_not_visible": ["door_glass micro_ratio drop caused by locked Cut 7 walking motion blur"]
      },
      "matches_summary": [
        "Macro neon hue palette matches Gold (oklab_swd 1.42)",
        "Flat-area micro_ratio (0.96) inside 0.88-1.15 tolerance"
      ],
      "findings": [
        {
          "id": "neon:shot05-LUM-01",
          "lens": "photometry",
          "shot": "shot05",
          "frame": 1150,
          "dimension": "luminance",
          "defect_class": "lighting",
          "severity": "P0",
          "origin": "registered_region",
          "region": "near_paving",
          "gold_box": [0.54, 0.79, 0.71, 0.96],
          "render_box": [0.58, 0.83, 0.74, 0.98],
          "observation": "Near wet paving is ~2.1 stops darker than Gold, crushing mid-shadow puddle bounce",
          "telemetry": { "metric": "d_ev", "value": -2.12, "sigma": 0.03, "tolerance": 0.25 },
          "evidence": ["shot05/2_zones_1stop.png", "shot05/loupe_00_near_paving.png"],
          "root_cause": {
            "layer": "material",
            "location": "work/STREET/build.py:214",
            "alternatives": ["light", "post"],
            "discriminating_test": "Adjacent curb and tires under the same lamp sit within 0.2 EV; inspect DiffCol AOV"
          },
          "fix": {
            "change": "Raise wet paver base albedo factor from 0.045 to 0.12 while preserving puddle clearcoat roughness 0.07",
            "preserve": ["puddle_specular_sharpness", "grout_seam_spacing"],
            "predicted": {"d_ev": -0.20, "dE00": 2.4},
            "blast_radius": ["shot02", "shot05", "shot06"],
            "locks_checked": ["no_pov_hands"]
          },
          "confidence": 0.85,
          "status": "measured"
        }
      ]
    }
  ],
  "set_consistency": { "score": 8.5, "findings": [] }
}
```

### Allowed Enumerations
- `lens`: `form | photometry | combined`
- `dimension`: `camera_lens | proportions_layout | luminance | contrast | lighting | colour | material_response | texture | detail_replication | atmosphere_depth | image_integrity | stylistic_match | consistency`
- `defect_class`: `proportion | silhouette | curvature | assembly | joint | mount | contact | anatomy | pose | drape | spacing | containment | balance | pattern | repetition | parity | wear | material | lighting | luminance | colour | contrast | atmosphere | temporal | typography | integrity`
- `check` (`Lens F`): `F1 | F2 | F3 | F4 | F5 | F6 | F7 | F8 | F9 | F10 | F11 | F12`
- `verdict` (`form_attestation`): `ok | defect | not_visible | uncertain | n/a`
- `severity`: `P0 | P1 | P2`
- `origin`: `registered_region | newly_observed_region | asset | interface | full_frame | sequence`
- `evidence_kind`: `visual | telemetry | geometry | source | temporal | reference | combined`
- `root_cause.layer`: `camera | geometry | layout | light | material | texture | detail | atmosphere | post | asset | reference`
- `status`: `measured | observed | inferred` *(Rule: `inferred` CANNOT be `P0`, including in `set_consistency.findings`!)*
- `intent_status`: `required | approved_deviation | unspecified | conflicting | reference_artifact`
- `disposition`: `needs_fix | needs_test | needs_intent_resolution | accepted_deviation | resolved | rejected`

---

## 7. Adversarial Cross-Review Schema (`review_<reviewer>_of_<judge>.json`)

```json
{
  "schema_version": "2.0",
  "reviewer_model": "claude-opus-5-6",
  "effort": "xhigh",
  "reviewed_report": "judge_neon_shot05.json",
  "cold_look_notes": [
    "Independent check of hero_vehicle and shot05 clean plate before opening peer report: rear trim sits flush, left lane queue well broken up"
  ],
  "omission_check": {
    "assets_inspected": ["hero_vehicle", "foreground_paving"],
    "views_inspected": ["form/0b_render_clean.png", "form/asset_hero_vehicle_shot05.png"],
    "missed_count": 1
  },
  "verdicts": [
    {
      "finding_id": "neon:shot05-LUM-01",
      "verdict": "modified",
      "error_type": "wrong_root_cause",
      "evidence": "Soloing streetlamp bounce shows both paving AND curb drop -1.6 EV at y>18m",
      "corrected_fix": {
        "layer": "light",
        "change": "Increase overhead bounce fill +1.2 EV, nudge paver albedo +0.5 EV only",
        "preserve": ["puddle_specular_sharpness"],
        "blast_radius": ["shot04", "shot05", "shot06"],
        "locks_checked": ["no_pov_hands"]
      }
    }
  ],
  "missed_defects": []
}
```

- `verdict`: `confirmed | modified | rejected | needs_test`
- `error_type`: `atlas_error | measurement_noise | hallucination | tier_violation | wrong_root_cause | unsafe_fix | lock_violation | duplicate | reference_artifact | photometric_vouching | incomplete_coverage`

---

## 8. Preview / Asset Gate Schema (`gate_<asset>_<model>.json`)

```json
{
  "schema_version": "2.0",
  "reviewer_model": "gpt-6.3-astra",
  "effort": "xhigh",
  "asset": "hero_vehicle",
  "geometry_digest": "sha256:9a4f...c812",
  "verdict": "ITERATE",
  "target_closed": false,
  "preserve_results": [
    {"attribute": "fender_mount_clearance", "status": "pass", "evidence": "preview/panel_02.jpg"},
    {"attribute": "bonnet_above_chrome_lip", "status": "fail", "evidence": "preview/panel_03.jpg"}
  ],
  "neighbor_and_sibling_check": "Trunk lid sibling checked and convex; A-pillar miter clean",
  "newly_exposed_surfaces": ["lower_grille_surround"],
  "blocking_findings": []
}
```
- `verdict`: `APPROVE_FOR_INTEGRATION | ITERATE`

---

## 9. Blind Paired Round Comparison (`ab_vote_<model>.json`)

```json
{
  "schema_version": "2.0",
  "judge_model": "claude-opus-5-6",
  "effort": "xhigh",
  "comparisons": [
    {
      "shot": "shot05",
      "reference_winner": "B",
      "plausibility_winner": "B",
      "winner": "B",
      "margin": "clear",
      "reasons": [
        "B restores wet paving mid-shadow bounce without lifting black floor",
        "B fixes vehicle overhang silhouette and flush trim joins"
      ],
      "regressions_in_winner": []
    }
  ]
}
```
- `winner` / `reference_winner` / `plausibility_winner`: `A | B | tie`; `margin`: `slight | clear | decisive`.

---

## 10. Pre-Render Change Plan (`fidelity/rounds/rN/plan.json` — Required by `compare_rounds.py`)

```json
{
  "round": 22,
  "fixes": [
    {
      "id": "FIX-01",
      "shot": "shot04",
      "region": "taxi_side_profile",
      "asset": "hero_vehicle",
      "render_box": [0.40, 0.54, 0.97, 0.88],
      "blast_radius": [
        {"shot": "shot01", "render_box": [0.54, 0.60, 0.79, 0.90]},
        {"shot": "i04", "render_box": [0.45, 0.35, 0.89, 0.79]}
      ],
      "preserve": ["overall_height", "fender_mount_clearance"]
    },
    {
      "id": "FIX-02",
      "shot": "i04",
      "scope": "global",
      "reason": "Exposure timing lift +0.25 EV across full frame"
    }
  ]
}
```

---

## 11. Append-Only Round & Human-Escape Ledger (`fidelity/ledger.jsonl`)

Separates integration acceptance, blind A/B outcome, Axis F gate, owner overrides, effort policy,
and human-caught defect escapes cleanly:

```json
{"round": 22, "commit": "abc1234", "policy_hash": "sha256:...", "effort_policy": "matched_xhigh", "panel": ["claude-opus-5-6:xhigh", "gemini-4-neon:xhigh", "gpt-6.3-astra:xhigh"], "worst_shot": {"id": "shot05", "score": 8.6}, "mean_score": 8.95, "open_p0": 0, "open_p1": 2, "open_form_p0": 0, "open_form_p1": 0, "provisional_shots": [], "closed_p0_p1": 6, "new_p0_p1": 0, "blind_ab_win_rate": 0.87, "undeclared_blast_tiles": 0, "form_gate_passed": true, "blind_ab_passed": true, "integration_accepted": true, "owner_override": false, "override_scope": null, "milestone_ready": false, "axis_b_passed": null, "reverted_commits": [], "human_escapes": [{"id": "ESC-01", "asset": "hero_vehicle", "defect_class": "mount", "stage_failed": "preview_introduced", "fix_applied": "added wing_mirror_mount interface check"}], "param_deltas": [{"region": "shot05:near_paving", "dimension": "luminance", "param": "paver_albedo", "sign": "+"}]}
```

---

## 12. Milestone Technical & Holistic Sign-Off (`signoff_<model>.json`)

Keeps **Axis B**, **Axis F**, and **Holistic Standalone Plausibility** strictly separate:

```json
{
  "schema_version": "2.0",
  "auditor_model": "gpt-6.3-astra",
  "effort": "xhigh",
  "commit": "abc1234",
  "release_verdict": "HOLD",
  "axis_b": {
    "score": 9.55,
    "passed": false,
    "provenance_verified": true,
    "gates_verified": true,
    "delivery_proof_verified": false,
    "blocking_gaps": ["Full sequence delivery proof pending release-candidate criteria"]
  },
  "axis_f": {
    "passed": true,
    "required_coverage_pct": 100.0,
    "provisional_shots": [],
    "open_form_p0": 0,
    "open_form_p1": 0
  },
  "holistic": {
    "score": 9.25,
    "locks_respected": true,
    "fatal_artifacts": [],
    "notes": ["All hero shots and off-hero views hold up as physically plausible photographs"]
  }
}
```
- `release_verdict`: `PASS | HOLD` (`PASS` requires `axis_b.passed == true`, `axis_f.passed == true`,
  `holistic.locks_respected == true`, and `holistic.fatal_artifacts == []`).
