#!/usr/bin/env python3
"""Fail-closed inter-round blast-radius, native-shift & regression auditor (Round N-1 vs Round N).

Key safety guarantees (v2.0):
  - Fails closed (`status: INCOMPLETE`, exit 1) if `--plan` is missing (unless `--allow-no-plan`).
  - Rejects unknown regions or malformed boxes in `plan.json` (NEVER silently expands to full-frame!).
    Full-frame scope requires explicit `{"scope": "global", "reason": "..."}`.
  - Keeps per-shot declared boxes strictly scoped to their shot (never leaks shot A's box to shot B).
  - Applies valid overlap mask after Tier B homography warp AND computes an unwarped native-space
    shift check so registration cannot conceal layout movement.
  - Marks Tier C inter-round pairs as `NOT_COMPARABLE` (never runs invalid pixel diffs on unregistered shots).
  - Checks regional `d_ev`, `dE00`, AND `micro_ratio` regressions against Gold.
  - Reports changed hero `geometry_digest` entries when `--prev-assets` and `--curr-assets` are given.

Usage:
  compare_rounds.py --pairs pairs.json --plan plan.json --out OUT_DIR \
    [--prev-dir DIR] [--curr-dir DIR] [--gold-dir DIR] \
    [--prev-assets prev_assets.json] [--curr-assets curr_assets.json] \
    [--de-thresh 2.0] [--ev-thresh 0.25] [--micro-thresh 0.12] [--allow-no-plan]
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import fidelity_pack as fp


def box_valid(b):
    return (
        isinstance(b, list)
        and len(b) == 4
        and all(isinstance(v, (int, float)) and 0.0 <= float(v) <= 1.0 for v in b)
        and b[2] > b[0]
        and b[3] > b[1]
    )


def tiles_covered_by_boxes(boxes, grid=12):
    covered = set()
    for b in boxes:
        c0 = max(0, min(grid - 1, int(np.floor(b[0] * grid))))
        r0 = max(0, min(grid - 1, int(np.floor(b[1] * grid))))
        c1 = max(0, min(grid - 1, int(np.ceil(b[2] * grid)) - 1))
        r1 = max(0, min(grid - 1, int(np.ceil(b[3] * grid)) - 1))
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                covered.add((r, c))
    return covered


def load_declared_boxes(plan, shot_id, regions):
    """Strictly parse declared blast-radius boxes for `shot_id`. Returns (boxes, errors)."""
    items = plan if isinstance(plan, list) else plan.get("fixes", plan.get("findings", []))
    reg_map = {r["name"]: r["render"] for r in regions}
    boxes = []
    errors = []
    shot_global = False

    for idx, it in enumerate(items):
        fix = it.get("fix", it)
        item_shot = it.get("shot")
        br = fix.get("blast_radius", it.get("blast_radius", []))

        # 1. Direct target shot match
        if item_shot == shot_id:
            if it.get("scope") == "global" or fix.get("scope") == "global":
                if not (it.get("reason") or fix.get("reason")):
                    errors.append(f"plan item #{idx} declares scope='global' for {shot_id} without `reason`.")
                else:
                    shot_global = True
            elif it.get("render_box") is not None:
                if not box_valid(it["render_box"]):
                    errors.append(f"plan item #{idx} has invalid render_box for {shot_id}: {it['render_box']}")
                else:
                    boxes.append(it["render_box"])
            elif it.get("region") in reg_map:
                boxes.append(reg_map[it["region"]])
            elif it.get("region"):
                errors.append(
                    f"plan item #{idx} references unknown region '{it['region']}' for {shot_id} (supply explicit `render_box` or `scope='global'` with `reason`)."
                )
            else:
                errors.append(f"plan item #{idx} for {shot_id} lacks `render_box`, known `region`, or explicit `scope='global'`.")

        # 2. Secondary blast-radius declarations targeting `shot_id` (NEVER reuse originating shot's box!)
        for entry in (br or []):
            if isinstance(entry, dict) and entry.get("shot") == shot_id:
                if entry.get("scope") == "global":
                    if not entry.get("reason"):
                        errors.append(f"plan item #{idx} blast_radius global entry for {shot_id} missing `reason`.")
                    else:
                        shot_global = True
                elif entry.get("render_box") is not None:
                    if not box_valid(entry["render_box"]):
                        errors.append(f"plan item #{idx} blast_radius invalid render_box for {shot_id}.")
                    else:
                        boxes.append(entry["render_box"])
                elif entry.get("region") in reg_map:
                    boxes.append(reg_map[entry["region"]])
                else:
                    errors.append(f"plan item #{idx} blast_radius entry for {shot_id} has unknown region / missing box.")
            elif isinstance(entry, str) and entry == shot_id and item_shot != shot_id:
                # Plain string blast_radius entry: resolve against THIS shot's matching region if named, else error
                if it.get("region") in reg_map:
                    boxes.append(reg_map[it["region"]])
                else:
                    errors.append(
                        f"plan item #{idx} lists '{shot_id}' in blast_radius without a per-shot box or matching region in {shot_id}."
                    )

    if shot_global:
        return [[0.0, 0.0, 1.0, 1.0]], errors
    return boxes, errors


def _override_path(orig_path, override_dir):
    if not override_dir or not orig_path:
        return orig_path
    return os.path.join(override_dir, os.path.basename(orig_path))


def audit_shot(pair, out_dir, plan=None, allow_no_plan=False, grid=12, de_thresh=2.0, ev_thresh=0.25, micro_thresh=0.12,
               prev_dir=None, curr_dir=None, gold_dir=None):
    sid = pair["id"]
    prev_path = _override_path(pair.get("prev"), prev_dir)
    curr_path = _override_path(pair.get("render"), curr_dir)
    gold_path = _override_path(pair.get("gold"), gold_dir)

    if not prev_path or not os.path.isfile(prev_path):
        return dict(id=sid, status="INCOMPLETE", pass_audit=False, reason=f"missing prev render: {prev_path}")
    if not curr_path or not os.path.isfile(curr_path):
        return dict(id=sid, status="INCOMPLETE", pass_audit=False, reason=f"missing curr render: {curr_path}")

    P_nat = fp.load_rgb(prev_path)
    C_nat = fp.load_rgb(curr_path)
    p = fp.fit_height(P_nat)
    c = fp.fit_height(C_nat, target_w=p.shape[1])

    tier, M, reg_info = fp.register_pair(p, c)

    # Native (unwarped) shift audit so Tier B warping can never hide real layout movement
    native_de_map = fp.de2000(fp.to_lab(p), fp.to_lab(c))
    native_changed_tiles = 0
    h, w = native_de_map.shape
    for r in range(grid):
        for col in range(grid):
            y0, y1 = r * h // grid, (r + 1) * h // grid
            x0, x1 = col * w // grid, (col + 1) * w // grid
            if float(native_de_map[y0:y1, x0:x1].mean()) > de_thresh:
                native_changed_tiles += 1

    # Fail-closed on Tier C inter-round (shots are unregistered — pixel diff is invalid!)
    if tier == "C":
        return dict(
            id=sid,
            status="NOT_COMPARABLE",
            inter_round_tier="C",
            registration=reg_info,
            native_tiles_changed=native_changed_tiles,
            pass_audit=False,
            reason="Inter-round registration fell back to Tier C (camera/framing shifted); pixel blast-radius comparison suppressed.",
        )

    if tier == "B" and M is not None:
        c_aligned = cv2.warpPerspective(c, M, (p.shape[1], p.shape[0]))
        valid_mask = cv2.warpPerspective(np.ones(c.shape[:2], np.uint8), M, (p.shape[1], p.shape[0])) > 0
    else:
        c_aligned = c
        valid_mask = np.ones(p.shape[:2], bool)

    de_map = fp.de2000(fp.to_lab(p), fp.to_lab(c_aligned))
    ev_diff = fp.ev_map(c_aligned) - fp.ev_map(p)

    regions = pair.get("regions", [])
    plan_errors = []
    if plan is not None:
        declared_boxes, plan_errors = load_declared_boxes(plan, sid, regions)
        declared_tiles = tiles_covered_by_boxes(declared_boxes, grid)
    else:
        declared_boxes = None
        declared_tiles = None

    changed_tiles = []
    undeclared_tiles = []
    for r in range(grid):
        for col in range(grid):
            y0, y1 = r * h // grid, (r + 1) * h // grid
            x0, x1 = col * w // grid, (col + 1) * w // grid
            tmask = valid_mask[y0:y1, x0:x1]
            if float(tmask.mean()) < 0.25:
                continue
            t_de = float(de_map[y0:y1, x0:x1][tmask].mean())
            t_ev = float(np.median(ev_diff[y0:y1, x0:x1][tmask]))
            if t_de > de_thresh or abs(t_ev) > ev_thresh:
                entry = dict(tile=[r, col], mean_dE00=round(t_de, 2), median_dEV=round(t_ev, 3))
                changed_tiles.append(entry)
                if declared_tiles is not None and (r, col) not in declared_tiles:
                    undeclared_tiles.append(entry)

    # Gold-relative region regression check (d_ev, dE00, AND micro_ratio!)
    region_progress = []
    regressions = []
    if gold_path and os.path.isfile(gold_path) and regions:
        G_nat = fp.load_rgb(gold_path)
        for reg in regions:
            m_prev = fp.measure_region(G_nat, P_nat, reg)
            m_curr = fp.measure_region(G_nat, C_nat, reg)
            d_abs_ev = abs(m_curr["d_ev"]) - abs(m_prev["d_ev"])
            d_de = m_curr["dE00"] - m_prev["dE00"]
            pm, cm = m_prev["micro_ratio"], m_curr["micro_ratio"]
            micro_reg = (pm is not None and cm is not None and (abs(cm - 1.0) - abs(pm - 1.0) > micro_thresh))
            regressed = (d_abs_ev > ev_thresh) or (d_de > de_thresh) or micro_reg
            improved = (not regressed) and ((d_abs_ev < -0.15) or (d_de < -1.0))
            st = "regressed" if regressed else ("improved" if improved else "unchanged")
            rec = dict(
                region=reg["name"],
                status=st,
                prev_d_ev=m_prev["d_ev"],
                curr_d_ev=m_curr["d_ev"],
                prev_dE00=m_prev["dE00"],
                curr_dE00=m_curr["dE00"],
                prev_micro_ratio=pm,
                curr_micro_ratio=cm,
                micro_regressed=bool(micro_reg),
            )
            region_progress.append(rec)
            if regressed:
                regressions.append(rec)

    # Visual blast-radius heatmap
    vis_de = fp.heatmap_bgr(np.where(valid_mask, de_map, 0.0), 12.0)
    for r in range(grid):
        for col in range(grid):
            y0, y1 = r * h // grid, (r + 1) * h // grid
            x0, x1 = col * w // grid, (col + 1) * w // grid
            cv2.rectangle(vis_de, (x0, y0), (x1, y1), (40, 40, 40), 1)
    for ent in undeclared_tiles:
        r, col = ent["tile"]
        y0, y1 = r * h // grid, (r + 1) * h // grid
        x0, x1 = col * w // grid, (col + 1) * w // grid
        cv2.rectangle(vis_de, (x0 + 1, y0 + 1), (x1 - 1, y1 - 1), (0, 0, 255), 2)

    half = lambda im: cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    undecl_str = "NO-PLAN" if declared_tiles is None else str(len(undeclared_tiles))
    panel = fp.hstack_pad(
        fp.header_tag(half(fp.to_bgr8(p)), f"{sid} PREV"),
        fp.header_tag(half(fp.to_bgr8(c)), f"{sid} CURR"),
        fp.header_tag(half(vis_de), f"dE2000 12x12 ({len(changed_tiles)}/144 chg, {undecl_str} undecl RED)"),
    )
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, f"blast_radius_{sid}.png"), panel)

    if plan is None and not allow_no_plan:
        status = "INCOMPLETE"
        pass_audit = False
        undecl_out = None
    elif plan_errors:
        status = "FAIL"
        pass_audit = False
        undecl_out = len(undeclared_tiles) if declared_tiles is not None else None
    else:
        undecl_out = len(undeclared_tiles) if declared_tiles is not None else None
        has_undecl = (undecl_out is not None and undecl_out > 0)
        pass_audit = (not has_undecl) and (len(regressions) == 0)
        status = "PASS" if pass_audit else "FAIL"

    return dict(
        id=sid,
        status=status,
        inter_round_tier=tier,
        registration=reg_info,
        native_tiles_changed=native_changed_tiles,
        tiles_total=grid * grid,
        tiles_declared=(len(declared_tiles) if declared_tiles is not None else None),
        tiles_changed=len(changed_tiles),
        tiles_undeclared=undecl_out,
        undeclared_tiles=undeclared_tiles[:24],
        plan_errors=plan_errors,
        region_progress=region_progress,
        regressions=regressions,
        pass_audit=pass_audit,
    )


def diff_asset_digests(prev_assets_path, curr_assets_path):
    if not prev_assets_path or not curr_assets_path:
        return []
    with open(prev_assets_path) as fh:
        pa = {a["id"]: a.get("geometry_digest") for a in json.load(fh).get("assets", [])}
    with open(curr_assets_path) as fh:
        ca = {a["id"]: a.get("geometry_digest") for a in json.load(fh).get("assets", [])}
    changed = []
    for aid, dig in ca.items():
        if pa.get(aid) != dig:
            changed.append(dict(asset=aid, prev_digest=pa.get(aid), curr_digest=dig, signoff_invalidated=True))
    return changed


def main():
    ap = argparse.ArgumentParser(description="Fail-closed inter-round blast-radius and regression auditor.")
    ap.add_argument("--pairs", required=True, help="Path to pairs.json containing prev, render, and optional gold")
    ap.add_argument("--out", required=True, help="Output directory for round_diff.json and heatmaps")
    ap.add_argument("--plan", help="Pre-render change plan JSON (required for PASS unless --allow-no-plan)")
    ap.add_argument("--allow-no-plan", action="store_true", help="Non-gating exploratory mode when no plan.json exists")
    ap.add_argument("--prev-dir", help="Optional directory override for prev renders (matched by basename)")
    ap.add_argument("--curr-dir", help="Optional directory override for current renders (matched by basename)")
    ap.add_argument("--gold-dir", help="Optional directory override for gold images (matched by basename)")
    ap.add_argument("--prev-assets", help="Optional previous assets.json to detect changed geometry_digests")
    ap.add_argument("--curr-assets", help="Optional current assets.json to detect changed geometry_digests")
    ap.add_argument("--grid", type=int, default=12, help="Tile grid size per axis (default 12 => 144 tiles)")
    ap.add_argument("--de-thresh", type=float, default=2.0, help="Tile mean dE2000 change threshold")
    ap.add_argument("--ev-thresh", type=float, default=0.25, help="Tile median dEV change threshold")
    ap.add_argument("--micro-thresh", type=float, default=0.12, help="Regional micro_ratio regression threshold")
    args = ap.parse_args()

    with open(args.pairs) as fh:
        pairs = json.load(fh)["pairs"]

    plan = None
    if args.plan:
        if not os.path.isfile(args.plan):
            print(f"ERROR: --plan file not found: {args.plan}", file=sys.stderr)
            sys.exit(1)
        with open(args.plan) as fh:
            plan = json.load(fh)
    elif not args.allow_no_plan:
        print("WARN:  No --plan supplied: running fail-closed (status=INCOMPLETE). Pass --plan plan.json for gating.")

    reports = [
        audit_shot(
            p, args.out, plan=plan, allow_no_plan=args.allow_no_plan,
            grid=args.grid, de_thresh=args.de_thresh, ev_thresh=args.ev_thresh,
            micro_thresh=args.micro_thresh, prev_dir=args.prev_dir,
            curr_dir=args.curr_dir, gold_dir=args.gold_dir,
        )
        for p in pairs
    ]
    changed_digests = diff_asset_digests(args.prev_assets, args.curr_assets)

    os.makedirs(args.out, exist_ok=True)
    payload = dict(
        plan_provided=bool(plan is not None),
        changed_asset_digests=changed_digests,
        shots=reports,
    )
    with open(os.path.join(args.out, "round_diff.json"), "w") as fh:
        json.dump(payload, fh, indent=2)

    failed = False
    for r in reports:
        st = r["status"]
        if not r["pass_audit"]:
            failed = True
        print(
            f"{r['id']:12s} [{st:14s}] tier={r.get('inter_round_tier','-')} "
            f"decl={str(r.get('tiles_declared')):>4s} chg={str(r.get('tiles_changed')):>4s}/{r.get('tiles_total', 144)} "
            f"undecl={str(r.get('tiles_undeclared')):>4s} native_chg={str(r.get('native_tiles_changed')):>4s} "
            f"reg={len(r.get('regressions', []))} plan_err={len(r.get('plan_errors', []))}"
        )
        for pe in r.get("plan_errors", []):
            print(f"  PLAN_ERROR: {pe}")
    if changed_digests:
        print(f"Invalidated asset sign-offs ({len(changed_digests)}): {[c['asset'] for c in changed_digests]}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
