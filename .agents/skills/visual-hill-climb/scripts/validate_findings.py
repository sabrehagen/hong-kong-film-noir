#!/usr/bin/env python3
"""Deterministic schema, telemetry-truth, cap-recomputation, attestation-coverage, and scoped-lock validator.

Validates Lens P (`judge`), Lens F (`form`), Adversarial Cross-Review (`review`), Blind A/B (`ab`),
Preview/Asset Gate (`gate`), and Milestone Sign-Off (`signoff`) JSON reports.

Usage:
  validate_findings.py report.json [--mode auto|judge|form|review|ab|signoff|gate] \
    [--telemetry telemetry_all.json] [--atlas pairs.json] [--assets assets.json] \
    [--locks locks.json] [--strict-effort]
"""
import argparse
import json
import re
import sys

DIMENSIONS = {
    "camera_lens", "proportions_layout", "luminance", "contrast", "lighting",
    "colour", "material_response", "texture", "detail_replication",
    "atmosphere_depth", "image_integrity", "stylistic_match", "consistency",
}
PER_SHOT_DIMS = DIMENSIONS - {"consistency"}
DEFAULT_WEIGHTS = {
    "camera_lens": 8, "proportions_layout": 12, "luminance": 10, "contrast": 8,
    "lighting": 12, "colour": 10, "material_response": 10, "texture": 8,
    "detail_replication": 8, "atmosphere_depth": 5, "image_integrity": 4,
    "stylistic_match": 5,
}
FORM_GATED_DIMS = {"proportions_layout", "detail_replication", "image_integrity"}
FORM_CHECKS = {f"F{i}" for i in range(1, 13)}
FORM_DEFECT_CLASSES = {
    "proportion", "silhouette", "curvature", "assembly", "joint", "mount",
    "contact", "anatomy", "pose", "drape", "spacing", "containment",
    "balance", "pattern", "repetition", "parity", "wear", "typography", "integrity",
}
ATTESTATION_VERDICTS = {"ok", "defect", "not_visible", "uncertain", "n/a"}
SEVERITIES = {"P0", "P1", "P2"}
LAYERS = {
    "camera", "geometry", "layout", "light", "material", "texture",
    "detail", "atmosphere", "post", "asset", "reference",
}
STATUSES = {"measured", "observed", "inferred"}
TIER_C_FORBIDDEN = (
    "pixel_de00", "pixel_de_itp", "ssim", "ms-ssim", "ms_ssim", "psnr", "gmsd", "5_edges_overlay",
)
PHOTOMETRIC_ONLY_RE = re.compile(
    r"\b(de00|de2000|delta\s*e|d_ev|dev|ev\b|micro_ratio|oklab_swd|swd|ire|luma|chroma)\b",
    re.IGNORECASE,
)


def load_optional(path):
    if not path:
        return None
    with open(path) as fh:
        return json.load(fh)


def box_valid(b):
    return (
        isinstance(b, list)
        and len(b) == 4
        and all(isinstance(v, (int, float)) and 0.0 <= float(v) <= 1.0 for v in b)
        and b[2] > b[0]
        and b[3] > b[1]
    )


def box_close(a, b, tol=0.015):
    return all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b))


def detect_mode(report):
    if report.get("lens") == "form" or (
        isinstance(report.get("shots"), list)
        and report["shots"]
        and "form_attestation" in report["shots"][0]
        and "dimension_scores" not in report["shots"][0]
    ):
        return "form"
    if "verdicts" in report and "reviewed_report" in report:
        return "review"
    if "comparisons" in report:
        return "ab"
    if "release_verdict" in report and "axis_b" in report:
        return "signoff"
    if "verdict" in report and "preserve_results" in report:
        return "gate"
    return "judge"


def _is_hero_form_finding(f):
    if f.get("lens") == "form" or f.get("check") in FORM_CHECKS or f.get("defect_class") in FORM_DEFECT_CLASSES:
        return f.get("asset_importance", "hero") == "hero"
    return f.get("dimension") in ("proportions_layout", "image_integrity")


def _lookup_telemetry_metric(tel_shot, region_name, metric_name):
    if not tel_shot:
        return None
    for reg in tel_shot.get("regions", []):
        if reg.get("name") == region_name and metric_name in reg:
            return reg.get(metric_name)
    # Also allow global delta lookups on full_frame
    if region_name in ("full_frame", "global"):
        delta = tel_shot.get("delta") or {}
        if metric_name in delta:
            return delta.get(metric_name)
    return None


def _check_locks(f, sid, locks, errors, warnings):
    if not locks:
        return
    fid = f.get("id", "<no-id>")
    fix = f.get("fix") or {}
    rc = f.get("root_cause") or {}
    fix_txt = json.dumps(fix).lower()
    rc_loc = str(rc.get("location", "")).lower()
    reg_key = f"{sid}:{f.get('region', '')}".lower()
    asset_name = str(f.get("asset", "")).lower()
    part_name = str(f.get("part", "")).lower()

    for lk in locks.get("locks", []):
        lid = lk.get("id", "unknown_lock")
        scope = lk.get("scope") or {}
        subj = str(scope.get("subject", "")).lower()
        prop = str(scope.get("property", "")).lower()

        # Structured scope check when declared
        if subj and prop and (subj in asset_name or subj in part_name or subj in reg_key):
            if prop in fix_txt and scope.get("action") in ("freeze", "forbid_addition", "suppress_penalty"):
                errors.append(f"[{fid}] Scoped lock violation ({lid}): targets locked {subj}.{prop}.")

        for kw in lk.get("forbidden_keywords", []):
            if kw.lower() in fix_txt:
                errors.append(f"[{fid}] Lock violation ({lid}): fix mentions forbidden keyword '{kw}'.")

        for pr in lk.get("protected_regions", []):
            if pr.lower() == reg_key:
                warnings.append(f"[{fid}] Touches protected region '{pr}' (lock {lid}): verify lock compliance.")

        for pf in lk.get("protected_files", []):
            if pf.lower() in rc_loc or pf.lower() in fix_txt:
                # If the lock also defines a narrower structured scope/region that does NOT match, warn instead of false-blocking
                if (subj or lk.get("protected_regions")) and not (
                    (subj and (subj in asset_name or subj in reg_key))
                    or any(pr.lower() == reg_key for pr in lk.get("protected_regions", []))
                ):
                    warnings.append(
                        f"[{fid}] Touches file '{pf}' shared with lock '{lid}' (narrow scope '{subj or lk.get('protected_regions')}'): verify locked items remain untouched."
                    )
                else:
                    errors.append(f"[{fid}] Lock violation ({lid}): targets protected file '{pf}'.")


def _validate_finding(f, sid, tier, is_form_lens, tel_shot, atlas_shot, locks, seen_ids, errors, warnings):
    fid = f.get("id", "<no-id>")
    if fid in seen_ids:
        errors.append(f"[{fid}] Duplicate finding ID in report.")
    seen_ids.add(fid)
    if ":" not in str(fid):
        warnings.append(f"[{fid}] Finding ID lacks judge namespace prefix (recommended '<judge>:<shot>-<dim>-<nn>').")

    for req in ("id", "shot", "dimension", "severity", "region", "observation", "root_cause", "fix", "confidence", "status"):
        if req not in f:
            errors.append(f"[{fid}] Missing required finding field: {req}")

    dim = f.get("dimension")
    sev = f.get("severity")
    status = f.get("status")
    if dim not in DIMENSIONS:
        errors.append(f"[{fid}] Invalid dimension: {dim}")
    if sev not in SEVERITIES:
        errors.append(f"[{fid}] Invalid severity: {sev}")
    if status not in STATUSES:
        errors.append(f"[{fid}] Invalid status: {status}")
    if status == "inferred" and sev == "P0":
        errors.append(f"[{fid}] Inferred finding cannot be P0; measure or observe directly.")

    # Evidence mandatory on P0 and P1
    ev = f.get("evidence")
    if sev in ("P0", "P1") and (not isinstance(ev, list) or len(ev) == 0):
        errors.append(f"[{fid}] {sev} finding must cite at least one evidence image/file in `evidence[]`.")

    # Root-cause contract
    rc = f.get("root_cause") or {}
    if rc.get("layer") not in LAYERS:
        errors.append(f"[{fid}] Invalid root_cause.layer: {rc.get('layer')}")
    if not rc.get("alternatives"):
        errors.append(f"[{fid}] root_cause.alternatives must list at least 1 rejected alternative.")
    if sev in ("P0", "P1") and not is_form_lens and not rc.get("discriminating_test"):
        errors.append(f"[{fid}] Actionable {sev} finding must include `root_cause.discriminating_test`.")

    # Fix contract
    fix = f.get("fix") or {}
    if "blast_radius" not in fix or not isinstance(fix.get("blast_radius"), list):
        errors.append(f"[{fid}] fix.blast_radius must be a list of affected shots.")
    if "locks_checked" not in fix or not isinstance(fix.get("locks_checked"), list):
        errors.append(f"[{fid}] fix.locks_checked must be a list.")

    # Form-lens purity: no photometric citations in Lens F
    if is_form_lens:
        if f.get("telemetry"):
            errors.append(f"[{fid}] Lens F (Form) finding must not include photometric `telemetry` block.")
        if f.get("check") and f["check"] not in FORM_CHECKS:
            errors.append(f"[{fid}] Invalid Form check code: {f['check']} (expected F1..F12).")
        if f.get("origin") not in ("asset", "interface", "full_frame", "sequence", "newly_observed_region", "registered_region", None):
            errors.append(f"[{fid}] Unknown finding origin: {f.get('origin')}.")

    # Telemetry noise floor & truth verification against telemetry.json
    tel = f.get("telemetry") or {}
    if tel and "value" in tel and tel["value"] is not None:
        if "sigma" in tel and tel["sigma"] is not None:
            val_abs = abs(float(tel["value"]))
            floor = max(2.0 * float(tel["sigma"]), 0.15 if tel.get("metric") == "d_ev" else 0.0)
            if val_abs < floor:
                errors.append(f"[{fid}] Telemetry delta |{tel['value']}| < noise floor {floor:.3f} (2*sigma).")
        if tel_shot is not None:
            mname = tel.get("metric")
            reg_name = f.get("region")
            actual = _lookup_telemetry_metric(tel_shot, reg_name, mname)
            if actual is None and status == "measured" and atlas_shot is not None and reg_name not in atlas_shot and reg_name not in ("full_frame", "global"):
                if f.get("evidence_kind") not in ("geometry", "reference"):
                    errors.append(
                        f"[{fid}] status='measured' cites unknown atlas region '{reg_name}' not in telemetry/atlas (use status='observed' for unboxed visual catches or supply structure probe)."
                    )
            elif actual is not None and isinstance(actual, (int, float)):
                tol = max(0.06, 0.05 * abs(float(actual)))
                if abs(float(tel["value"]) - float(actual)) > tol:
                    errors.append(
                        f"[{fid}] Reported telemetry {mname}={tel['value']} contradicts evidence pack ({actual}) for '{reg_name}'."
                    )

    # Tier C compliance
    if tier == "C":
        blob = json.dumps(f).lower()
        for bad in TIER_C_FORBIDDEN:
            if bad in blob:
                errors.append(f"[{fid}] Tier C violation: finding references forbidden pixel metric/overlay '{bad}'.")

    # Atlas box compliance (off-atlas observations allowed if asset/interface/full_frame!)
    for bk in ("gold_box", "render_box"):
        if bk in f and f[bk] is not None and not box_valid(f[bk]):
            errors.append(f"[{fid}] Invalid normalized box {bk}: {f[bk]}")
    if atlas_shot is not None:
        reg_name = f.get("region")
        if reg_name in atlas_shot:
            ref_reg = atlas_shot[reg_name]
            if f.get("gold_box") and not box_close(f["gold_box"], ref_reg["gold"]):
                errors.append(f"[{fid}] gold_box does not match shared atlas region '{reg_name}'.")
            if f.get("render_box") and not box_close(f["render_box"], ref_reg["render"]):
                errors.append(f"[{fid}] render_box does not match shared atlas region '{reg_name}'.")
        elif reg_name not in ("full_frame", "global", "SET") and not f.get("asset") and f.get("origin") not in ("asset", "interface", "newly_observed_region"):
            warnings.append(
                f"[{fid}] Off-atlas region '{reg_name}' has no `asset` or `origin` tag; set `asset` and `origin='asset'|'interface'|'newly_observed_region'`."
            )

    _check_locks(f, sid, locks, errors, warnings)


def _required_parts_for_shot(assets_cfg, sid):
    req = []
    if not assets_cfg:
        return req
    for asset in assets_cfg.get("assets", []):
        aid = asset["id"]
        shots_map = asset.get("shots") or {}
        if sid not in shots_map:
            continue
        for part in asset.get("parts", []):
            if part.get("required", True):
                for chk in part.get("checks", []):
                    req.append((aid, part["id"], chk))
    return req


def validate_judge_or_form(report, mode, telemetry_map=None, atlas_map=None, assets_cfg=None, locks=None, max_p2=5, strict_effort=False):
    errors, warnings = [], []
    is_form = (mode == "form")
    seen_ids = set()

    for req in ("judge_model", "effort", "shots"):
        if req not in report:
            errors.append(f"Missing top-level field: {req}")
    if report.get("effort") and str(report["effort"]).lower() != "xhigh":
        msg = f"Non-XHigh effort '{report['effort']}': do NOT mix into XHigh gating averages."
        (errors if strict_effort else warnings).append(msg)

    shots = report.get("shots")
    if not isinstance(shots, list) or len(shots) == 0:
        errors.append("`shots` must be a non-empty list.")
        return errors, warnings

    for shot_obj in shots:
        sid = shot_obj.get("shot", "<unknown>")
        tel_shot = telemetry_map.get(sid) if telemetry_map else None
        atlas_shot = atlas_map.get(sid) if atlas_map else None
        tier = (tel_shot.get("tier") if tel_shot else None) or shot_obj.get("tier")

        findings = shot_obj.get("findings", [])
        dims_with_findings = set()
        for f in findings:
            _validate_finding(f, sid, tier, is_form, tel_shot, atlas_shot, locks, seen_ids, errors, warnings)
            if f.get("dimension") in DIMENSIONS:
                dims_with_findings.add(f["dimension"])

        # Form attestation validation (mandatory for Lens F, or when form_attestation present / --assets given)
        attestations = shot_obj.get("form_attestation")
        att_map = {}
        has_not_visible = False
        if attestations is not None:
            if not isinstance(attestations, list):
                errors.append(f"[{sid}] `form_attestation` must be a list.")
            else:
                for a in attestations:
                    key = (a.get("asset"), a.get("part"), a.get("check"))
                    att_map[key] = a
                    v = a.get("verdict")
                    if v not in ATTESTATION_VERDICTS:
                        errors.append(f"[{sid}] Invalid form_attestation verdict '{v}' for {key}.")
                    if v in ("ok", "defect") and not a.get("evidence"):
                        errors.append(f"[{sid}] form_attestation {key} with verdict '{v}' must cite `evidence`.")
                    if v == "not_visible":
                        has_not_visible = True
        elif is_form:
            errors.append(f"[{sid}] Lens F report must include `form_attestation[]`.")

        # Coverage check against assets.json
        req_parts = _required_parts_for_shot(assets_cfg, sid)
        missing_req = [k for k in req_parts if k not in att_map]
        not_vis_req = [k for k in req_parts if k in att_map and att_map[k].get("verdict") == "not_visible"]
        if is_form and missing_req:
            errors.append(f"[{sid}] Missing required form_attestation entries: {missing_req[:6]}.")
        if (missing_req or not_vis_req or has_not_visible):
            if shot_obj.get("axis_f_passed") is True:
                errors.append(f"[{sid}] `axis_f_passed` cannot be true when required parts are missing or `not_visible`.")
            if is_form and shot_obj.get("provisional") is not True:
                errors.append(f"[{sid}] Unverified (`not_visible`/missing) required parts must mark shot `provisional: true`.")

        if is_form:
            p0_cnt = sum(1 for f in findings if f.get("severity") == "P0")
            p1_cnt = sum(1 for f in findings if f.get("severity") == "P1")
            if shot_obj.get("axis_f_passed") is True and (p0_cnt > 0 or p1_cnt > 0):
                errors.append(f"[{sid}] `axis_f_passed` cannot be true with {p0_cnt} P0 / {p1_cnt} P1 Form findings.")
            continue

        # --- Lens P / Combined scoring validation ---
        scores = shot_obj.get("dimension_scores")
        if not isinstance(scores, dict):
            errors.append(f"[{sid}] Missing `dimension_scores`.")
            continue
        missing_dims = PER_SHOT_DIMS - set(scores.keys())
        if missing_dims:
            errors.append(f"[{sid}] Missing dimension_scores: {sorted(missing_dims)}")
        for dim, val in scores.items():
            if dim not in PER_SHOT_DIMS:
                errors.append(f"[{sid}] Unknown dimension in dimension_scores: {dim}")
            elif not isinstance(val, (int, float)) or not (0.0 <= float(val) <= 10.0):
                errors.append(f"[{sid}] Out-of-range score for {dim}: {val}")

        p2_cnt = sum(1 for f in findings if f.get("severity") == "P2" and not _is_hero_form_finding(f))
        if p2_cnt > max_p2:
            warnings.append(f"[{sid}] {p2_cnt} surface P2 findings (soft budget <= {max_p2}); keep P0/P1 & hero Form P2s uncapped.")

        # Recompute weighted score when all 12 standard dimensions exist
        if not missing_dims and all(isinstance(scores[k], (int, float)) for k in PER_SHOT_DIMS):
            calc_wt = sum(float(scores[k]) * DEFAULT_WEIGHTS[k] for k in PER_SHOT_DIMS) / 100.0
            rep_wt = shot_obj.get("weighted_score")
            if isinstance(rep_wt, (int, float)) and abs(float(rep_wt) - calc_wt) > 0.08:
                errors.append(f"[{sid}] weighted_score={rep_wt} disagrees with default weighted mean {calc_wt:.2f}.")

        # No-Photometric-Vouching check on proportions/detail/integrity > 8.0
        matches_txt = " ".join(shot_obj.get("matches_summary") or [])
        for fdim in FORM_GATED_DIMS:
            val = scores.get(fdim)
            if isinstance(val, (int, float)) and float(val) > 8.0:
                if attestations is None and PHOTOMETRIC_ONLY_RE.search(matches_txt) and not any(
                    a.get("verdict") == "ok" for a in (attestations or [])
                ):
                    if assets_cfg is not None:
                        errors.append(
                            f"[{sid}] {fdim}={val} (>8.0) lacks passing `form_attestation` (photometric metrics cannot vouch for shape/detail/integrity)."
                        )

        # Rubric consistency: any dimension < 7.0 must cite at least one finding
        for dim, val in scores.items():
            if isinstance(val, (int, float)) and float(val) < 7.0 and dim not in dims_with_findings:
                warnings.append(f"[{sid}] Dimension '{dim}' scored {val} (<7.0) with zero cited findings.")

        # Mandatory final_score & deterministic cap cascade
        fin = shot_obj.get("final_score")
        if not isinstance(fin, (int, float)):
            errors.append(f"[{sid}] Missing numeric `final_score`.")
        else:
            p0_cnt = sum(1 for f in findings if f.get("severity") == "P0")
            p1_cnt = sum(1 for f in findings if f.get("severity") == "P1")
            hero_form_p1 = sum(1 for f in findings if f.get("severity") == "P1" and _is_hero_form_finding(f))
            min_dim = min((float(v) for v in scores.values() if isinstance(v, (int, float))), default=10.0)
            if float(scores.get("image_integrity", 10.0)) < 5.0 and float(fin) > 5.0:
                errors.append(f"[{sid}] Cap violation: image_integrity < 5.0, final_score={fin} must be <= 5.0.")
            if min_dim < 5.0 and float(fin) > 6.0:
                errors.append(f"[{sid}] Cap violation: single dimension {min_dim} < 5.0, final_score={fin} must be <= 6.0.")
            if (float(scores.get("camera_lens", 10.0)) < 6.0 or float(scores.get("proportions_layout", 10.0)) < 6.0) and float(fin) > 6.5:
                errors.append(f"[{sid}] Cap violation: camera/proportions < 6.0, final_score={fin} must be <= 6.5.")
            if p0_cnt > 0 and float(fin) > 7.0:
                errors.append(f"[{sid}] Cap violation: {p0_cnt} P0 finding(s) present, final_score={fin} must be <= 7.0.")
            if (p1_cnt >= 3 or hero_form_p1 >= 2) and float(fin) > 8.0:
                errors.append(f"[{sid}] Cap violation: {p1_cnt} P1 ({hero_form_p1} hero Form P1), final_score={fin} must be <= 8.0.")
            if hero_form_p1 >= 1 and float(fin) > 8.5:
                errors.append(f"[{sid}] Cap violation: hero Form P1 present, final_score={fin} must be <= 8.5.")

    # Validate set_consistency findings too!
    sc = report.get("set_consistency")
    if isinstance(sc, dict):
        for f in sc.get("findings", []):
            _validate_finding(f, f.get("shot", "SET"), "C", is_form, None, None, locks, seen_ids, errors, warnings)

    return errors, warnings


def validate_review(report, locks=None, strict_effort=False):
    errors, warnings = [], []
    for req in ("reviewer_model", "effort", "reviewed_report", "verdicts", "missed_defects"):
        if req not in report:
            errors.append(f"Missing review field: {req}")
    if strict_effort and str(report.get("effort", "")).lower() != "xhigh":
        errors.append(f"Non-XHigh review effort '{report.get('effort')}'.")
    if "omission_check" not in report:
        warnings.append("Review missing `omission_check` record confirming independent Step 0 cold-look assets/views.")
    valid_v = {"confirmed", "modified", "rejected", "needs_test"}
    for v in report.get("verdicts", []):
        if v.get("verdict") not in valid_v:
            errors.append(f"[{v.get('finding_id')}] Invalid verdict: {v.get('verdict')}")
        if v.get("verdict") != "confirmed" and not v.get("error_type"):
            warnings.append(f"[{v.get('finding_id')}] Non-confirmed verdict missing `error_type`.")
    seen_ids = set()
    for m in report.get("missed_defects", []):
        _validate_finding(m, m.get("shot", "<unknown>"), None, False, None, None, locks, seen_ids, errors, warnings)
    return errors, warnings


def validate_ab(report, strict_effort=False):
    errors, warnings = [], []
    for req in ("judge_model", "effort", "comparisons"):
        if req not in report:
            errors.append(f"Missing A/B field: {req}")
    if strict_effort and str(report.get("effort", "")).lower() != "xhigh":
        errors.append(f"Non-XHigh A/B effort '{report.get('effort')}'.")
    comps = report.get("comparisons") or []
    if not comps:
        errors.append("A/B `comparisons` must be non-empty.")
    for c in comps:
        sid = c.get("shot", "<unknown>")
        if c.get("winner") not in ("A", "B", "tie"):
            errors.append(f"[{sid}] Invalid winner: {c.get('winner')}")
        if c.get("margin") not in ("slight", "clear", "decisive"):
            errors.append(f"[{sid}] Invalid margin: {c.get('margin')}")
        if "plausibility_winner" not in c:
            warnings.append(f"[{sid}] Missing `plausibility_winner` (recommended alongside `reference_winner`).")
        if not c.get("reasons"):
            errors.append(f"[{sid}] A/B comparison must list concrete `reasons`.")
    return errors, warnings


def validate_gate(report):
    errors, warnings = [], []
    for req in ("reviewer_model", "effort", "asset", "verdict", "preserve_results"):
        if req not in report:
            errors.append(f"Missing preview/asset gate field: {req}")
    if report.get("verdict") not in ("APPROVE_FOR_INTEGRATION", "ITERATE"):
        errors.append(f"Invalid gate verdict: {report.get('verdict')}")
    failed_pres = [p for p in (report.get("preserve_results") or []) if p.get("status") != "pass"]
    if report.get("verdict") == "APPROVE_FOR_INTEGRATION" and (failed_pres or report.get("blocking_findings")):
        errors.append("Cannot return APPROVE_FOR_INTEGRATION with failed preserve_results or non-empty blocking_findings.")
    return errors, warnings


def validate_signoff(report, strict_effort=False):
    errors, warnings = [], []
    for req in ("auditor_model", "effort", "commit", "release_verdict", "axis_b", "holistic"):
        if req not in report:
            errors.append(f"Missing sign-off field: {req}")
    if strict_effort and str(report.get("effort", "")).lower() != "xhigh":
        errors.append(f"Non-XHigh sign-off effort '{report.get('effort')}'.")
    rv = report.get("release_verdict")
    if rv not in ("PASS", "HOLD"):
        errors.append(f"Invalid release_verdict: {rv}")
    axb = report.get("axis_b") or {}
    axf = report.get("axis_f") or {}
    hol = report.get("holistic") or {}
    if rv == "PASS":
        if axb.get("passed") is not True:
            errors.append("release_verdict=PASS contradicts axis_b.passed != true.")
        if axf and axf.get("passed") is not True:
            errors.append("release_verdict=PASS contradicts axis_f.passed != true.")
        if axf and axf.get("provisional_shots"):
            errors.append("release_verdict=PASS forbidden while provisional_shots exist.")
        if hol.get("locks_respected") is not True or hol.get("fatal_artifacts"):
            errors.append("release_verdict=PASS contradicts holistic locks_respected or non-empty fatal_artifacts.")
    return errors, warnings


def validate(report, telemetry_map=None, atlas_map=None, locks=None, max_p2=5, assets_cfg=None, mode="auto", strict_effort=False):
    eff_mode = detect_mode(report) if mode == "auto" else mode
    if eff_mode in ("judge", "form"):
        return validate_judge_or_form(report, eff_mode, telemetry_map, atlas_map, assets_cfg, locks, max_p2, strict_effort)
    if eff_mode == "review":
        return validate_review(report, locks, strict_effort)
    if eff_mode == "ab":
        return validate_ab(report, strict_effort)
    if eff_mode == "gate":
        return validate_gate(report)
    if eff_mode == "signoff":
        return validate_signoff(report, strict_effort)
    return [f"Unknown validation mode: {eff_mode}"], []


def main():
    ap = argparse.ArgumentParser(description="Strict validator for visual-hill-climb v2.0 JSON contracts.")
    ap.add_argument("report", help="Path to JSON report")
    ap.add_argument("--mode", default="auto", choices=["auto", "judge", "form", "review", "ab", "gate", "signoff"])
    ap.add_argument("--telemetry", help="Optional telemetry.json or telemetry_all.json")
    ap.add_argument("--atlas", help="Optional pairs.json (shared region atlas)")
    ap.add_argument("--assets", help="Optional assets.json (required hero parts & form coverage)")
    ap.add_argument("--locks", help="Optional locks.json (typed & scoped locks)")
    ap.add_argument("--max-p2", type=int, default=5, help="Soft warning threshold for surface P2 findings per shot")
    ap.add_argument("--strict-effort", action="store_true", help="Fail (instead of warn) on non-XHigh effort")
    args = ap.parse_args()

    report = load_optional(args.report)
    tel_raw = load_optional(args.telemetry)
    telemetry_map = None
    if isinstance(tel_raw, list):
        telemetry_map = {t["id"]: t for t in tel_raw}
    elif isinstance(tel_raw, dict) and "id" in tel_raw:
        telemetry_map = {tel_raw["id"]: tel_raw}

    atlas_raw = load_optional(args.atlas)
    atlas_map = None
    if atlas_raw:
        atlas_map = {p["id"]: {r["name"]: r for r in p.get("regions", [])} for p in atlas_raw.get("pairs", [])}

    assets_cfg = load_optional(args.assets)
    locks = load_optional(args.locks)
    eff_mode = detect_mode(report) if args.mode == "auto" else args.mode
    errors, warnings = validate(
        report, telemetry_map, atlas_map, locks, args.max_p2, assets_cfg=assets_cfg, mode=eff_mode, strict_effort=args.strict_effort,
    )

    for w in warnings:
        print(f"WARN:  {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"VALIDATION FAILED ({eff_mode}): {len(errors)} error(s), {len(warnings)} warning(s)")
        sys.exit(1)
    print(f"VALIDATION PASSED ({eff_mode}): 0 errors, {len(warnings)} warning(s)")


if __name__ == "__main__":
    main()
