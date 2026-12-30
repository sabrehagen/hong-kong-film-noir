#!/usr/bin/env python3
"""Deterministic structural probe for visual-hill-climb Lens F (zero extra deps beyond OpenCV + NumPy).

Computes camera-invariant geometric and relational measurements from `assets.json` (plus optional
`pairs.json` for image-backed boundary wear / mask checks):
  1. Normalized internal & cross-object landmark ratios (`ratios[]`) — dimensionless, scale-invariant
  2. Bilateral stance angles, left/right asymmetry, and center-to-center spacing (`bilateral[]`)
  3. Frame containment margins, overflow flags, and optical-center offsets (`containment[]`)
  4. Longitudinal sectional width profiles from silhouette masks (`width_profiles[]`)
  5. Boundary-wear luminance taper vs distance from architectural seam (`boundary_wear[]`)
  6. Population spacing regularity / collinearity / clone-line detector (`populations[]`)

Usage:
  structure_probe.py assets.json [--pairs pairs.json] [--out structure.json]
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


def _seg_len(pts):
    p0, p1 = np.asarray(pts[0], dtype=np.float64), np.asarray(pts[1], dtype=np.float64)
    return float(np.linalg.norm(p1 - p0))


def _seg_angle_deg(pts):
    """Signed angle in degrees relative to vertical downward axis (+Y in image coords)."""
    p0, p1 = np.asarray(pts[0], dtype=np.float64), np.asarray(pts[1], dtype=np.float64)
    dx, dy = float(p1[0] - p0[0]), float(p1[1] - p0[1])
    return float(math.degrees(math.atan2(dx, dy)))


def eval_ratios(asset):
    out = []
    for r in asset.get("ratios", []):
        gp = r.get("gold_pts") or {}
        rp = r.get("render_pts") or {}
        if not (gp.get("num") and gp.get("den") and rp.get("num") and rp.get("den")):
            continue
        g_den = _seg_len(gp["den"])
        r_den = _seg_len(rp["den"])
        if g_den <= 1e-9 or r_den <= 1e-9:
            continue
        g_val = _seg_len(gp["num"]) / g_den
        r_val = _seg_len(rp["num"]) / r_den
        rel_err = (r_val - g_val) / max(abs(g_val), 1e-9)
        tol = float(r.get("tol", 0.03))
        p1_tol = float(r.get("p1_tol", 0.08))
        severity = "ok" if abs(rel_err) <= tol else ("P1" if abs(rel_err) > p1_tol else "P2")
        out.append(dict(
            asset=asset["id"],
            shot=r.get("shot"),
            name=r["name"],
            base_label=r.get("base_label", "denominator"),
            gold_ratio=round(g_val, 4),
            render_ratio=round(r_val, 4),
            rel_error_pct=round(rel_err * 100.0, 2),
            tol_pct=round(tol * 100.0, 2),
            status=severity,
            method="normalized_landmark_segment_ratio",
        ))
    return out


def eval_bilateral(asset):
    out = []
    for b in asset.get("bilateral", []):
        def _side_stats(side):
            la, ra = side["left_axis"], side["right_axis"]
            l_ang = _seg_angle_deg(la)
            r_ang = _seg_angle_deg(ra)
            l_ctr = 0.5 * (np.asarray(la[0], float) + np.asarray(la[1], float))
            r_ctr = 0.5 * (np.asarray(ra[0], float) + np.asarray(ra[1], float))
            spacing = float(np.linalg.norm(r_ctr - l_ctr))
            return dict(left_deg=round(l_ang, 2), right_deg=round(r_ang, 2), splay_deg=round(r_ang - l_ang, 2),
                        center_spacing=round(spacing, 4))

        if not (b.get("gold") and b.get("render")):
            continue
        gs = _side_stats(b["gold"])
        rs = _side_stats(b["render"])
        ang_tol = float(b.get("angle_tol_deg", 4.0))
        sp_tol = float(b.get("spacing_tol_pct", 0.10))
        sp_err = (rs["center_spacing"] - gs["center_spacing"]) / max(gs["center_spacing"], 1e-6)
        l_err = rs["left_deg"] - gs["left_deg"]
        r_err = rs["right_deg"] - gs["right_deg"]
        ok = (abs(l_err) <= ang_tol and abs(r_err) <= ang_tol and abs(sp_err) <= sp_tol)
        out.append(dict(
            asset=asset["id"],
            shot=b.get("shot"),
            name=b.get("name", "bilateral_stance"),
            gold=gs,
            render=rs,
            delta_left_deg=round(l_err, 2),
            delta_right_deg=round(r_err, 2),
            spacing_error_pct=round(sp_err * 100.0, 2),
            status="ok" if ok else "defect",
            method="bilateral_axis_angle_and_center_spacing",
        ))
    return out


def eval_containment(asset):
    out = []
    for c in asset.get("containment", []):
        fb = c.get("frame_box")
        cb = c.get("content_box")
        if not (fb and cb and len(fb) == 4 and len(cb) == 4):
            continue
        fw = max(float(fb[2] - fb[0]), 1e-9)
        fh = max(float(fb[3] - fb[1]), 1e-9)
        ml = (float(cb[0]) - float(fb[0])) / fw
        mr = (float(fb[2]) - float(cb[2])) / fw
        mt = (float(cb[1]) - float(fb[1])) / fh
        mb = (float(fb[3]) - float(cb[3])) / fh
        cx_off = (0.5 * (cb[0] + cb[2]) - 0.5 * (fb[0] + fb[2])) / fw
        cy_off = (0.5 * (cb[1] + cb[3]) - 0.5 * (fb[1] + fb[3])) / fh
        min_m = float(c.get("min_margin_frac", 0.05))
        max_off = float(c.get("max_center_offset_frac", 0.08))
        overflow = any(m < 0.0 for m in (ml, mr, mt, mb))
        tight = any(m < min_m for m in (ml, mr, mt, mb))
        off_center = (abs(cx_off) > max_off) or (abs(cy_off) > max_off)
        status = "P1_overflow" if overflow else ("P1_off_center" if off_center else ("P2_tight_margin" if tight else "ok"))
        out.append(dict(
            asset=asset["id"],
            shot=c.get("shot"),
            id=c.get("id", "containment"),
            margins_frac=dict(left=round(ml, 4), right=round(mr, 4), top=round(mt, 4), bottom=round(mb, 4)),
            center_offset_frac=dict(dx=round(cx_off, 4), dy=round(cy_off, 4)),
            overflow=overflow,
            off_center=off_center,
            status=status,
            method="frame_content_margin_and_optical_center",
        ))
    return out


def eval_width_profiles(asset):
    """Sample sectional widths along the major axis of binary silhouette masks (catches pill vs hourglass)."""
    out = []
    for wp in asset.get("width_profiles", []):
        g_path = wp.get("gold_mask")
        r_path = wp.get("render_mask")
        fracs = wp.get("fractions", [0.18, 0.42, 0.68])
        if not (g_path and r_path and os.path.isfile(g_path) and os.path.isfile(r_path)):
            continue

        def _profile(mpath):
            m = cv2.imread(mpath, cv2.IMREAD_GRAYSCALE)
            if m is None:
                return None
            ys, xs = np.where(m > 127)
            if len(xs) < 20:
                return None
            pts = np.column_stack([xs.astype(np.float64), ys.astype(np.float64)])
            ctr = pts.mean(axis=0)
            _, _, vt = np.linalg.svd(pts - ctr, full_matrices=False)
            proj_long = (pts - ctr) @ vt[0]
            proj_lat = (pts - ctr) @ vt[1]
            lo, hi = float(proj_long.min()), float(proj_long.max())
            span = max(hi - lo, 1.0)
            widths = []
            for f in fracs:
                center = lo + f * span
                band = np.abs(proj_long - center) <= 0.04 * span
                w = float(proj_lat[band].max() - proj_lat[band].min()) if np.any(band) else 0.0
                widths.append(w)
            max_w = max(max(widths), 1e-6)
            return dict(
                length_px=round(span, 1),
                max_width_px=round(max_w, 1),
                aspect_w_over_l=round(max_w / span, 4),
                norm_widths=[round(w / max_w, 4) for w in widths],
            )

        gp, rp = _profile(g_path), _profile(r_path)
        if not gp or not rp:
            continue
        diffs = [round((r - g) * 100.0, 2) for g, r in zip(gp["norm_widths"], rp["norm_widths"])]
        max_diff = max(abs(d) for d in diffs)
        tol = float(wp.get("tol_pct", 8.0))
        out.append(dict(
            asset=asset["id"],
            name=wp.get("name", "silhouette_profile"),
            fractions=fracs,
            gold=gp,
            render=rp,
            section_diff_pct=diffs,
            status="ok" if max_diff <= tol else "P1_silhouette_mismatch",
            method="pca_major_axis_sectional_width_profile",
        ))
    return out


def eval_boundary_wear(asset, shot_images):
    """Measure luminance darkening profile vs distance from an architectural junction/seam edge."""
    out = []
    for bw in asset.get("boundary_wear", []):
        sid = bw.get("shot")
        box = bw.get("render_box")
        edge = bw.get("edge", "left")
        img_path = bw.get("image") or shot_images.get(sid)
        if not (img_path and os.path.isfile(img_path) and box and len(box) == 4):
            continue
        im = cv2.imread(img_path, cv2.IMREAD_COLOR)
        if im is None:
            continue
        h, w = im.shape[:2]
        x0, y0 = int(np.clip(round(box[0] * w), 0, w - 2)), int(np.clip(round(box[1] * h), 0, h - 2))
        x1, y1 = int(np.clip(round(box[2] * w), x0 + 2, w)), int(np.clip(round(box[3] * h), y0 + 2, h))
        crop = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        ch, cw = crop.shape
        yy, xx = np.mgrid[0:ch, 0:cw]
        if edge == "left":
            dist = xx / max(float(cw), 1.0)
        elif edge == "right":
            dist = (cw - 1 - xx) / max(float(cw), 1.0)
        elif edge == "top":
            dist = yy / max(float(ch), 1.0)
        elif edge == "bottom":
            dist = (ch - 1 - yy) / max(float(ch), 1.0)
        else:  # corners / perimeter
            dist = np.minimum(np.minimum(xx / max(cw, 1.0), (cw - 1 - xx) / max(cw, 1.0)),
                              np.minimum(yy / max(ch, 1.0), (ch - 1 - yy) / max(ch, 1.0)))
        near = float(np.median(crop[dist <= 0.08])) if np.any(dist <= 0.08) else None
        mid = float(np.median(crop[(dist > 0.08) & (dist <= 0.22)])) if np.any((dist > 0.08) & (dist <= 0.22)) else None
        far = float(np.median(crop[dist > 0.22])) if np.any(dist > 0.22) else None
        taper = (far - near) if (near is not None and far is not None) else None
        min_taper = float(bw.get("min_darkening_taper", 0.02))
        out.append(dict(
            asset=asset["id"],
            shot=sid,
            id=bw.get("id", "boundary_wear"),
            edge=edge,
            luma_near=round(near, 4) if near is not None else None,
            luma_mid=round(mid, 4) if mid is not None else None,
            luma_far=round(far, 4) if far is not None else None,
            darkening_taper=round(taper, 4) if taper is not None else None,
            status="ok" if (taper is not None and taper >= min_taper) else "flat_or_missing_taper",
            method="seam_distance_stratified_median_luma",
        ))
    return out


def eval_populations(cfg):
    """Detect procedural clone lines / rigid spacing regularity across organic/traffic instance centroids."""
    out = []
    for pop in cfg.get("populations", []):
        pts = np.asarray(pop.get("centroids", []), dtype=np.float64)
        if pts.ndim != 2 or len(pts) < 3:
            continue
        if pop.get("intentional_grid"):
            out.append(dict(id=pop.get("id", "population"), count=len(pts), status="exempt_intentional_grid"))
            continue
        # Sort along principal axis to measure sequential spacing and linearity
        ctr = pts.mean(axis=0)
        centered = pts - ctr
        _, svals, vt = np.linalg.svd(centered, full_matrices=False)
        proj = centered @ vt[0]
        order = np.argsort(proj)
        ordered = pts[order]
        steps = np.linalg.norm(np.diff(ordered, axis=0), axis=1)
        mean_step = float(steps.mean())
        cv_step = float(steps.std() / max(mean_step, 1e-9))
        # Linearity ratio: minor singular value / major singular value
        collinearity_ratio = float(svals[1] / max(svals[0], 1e-9)) if len(svals) > 1 else 0.0
        max_n = int(pop.get("max_unbroken_line", 4))
        min_cv = float(pop.get("min_spacing_cv", 0.12))
        min_lat = float(pop.get("min_lateral_ratio", 0.04))
        too_regular = (len(pts) >= max_n) and (cv_step < min_cv) and (collinearity_ratio < min_lat)
        out.append(dict(
            id=pop.get("id", "population"),
            count=len(pts),
            mean_step=round(mean_step, 4),
            spacing_cv=round(cv_step, 4),
            lateral_spread_ratio=round(collinearity_ratio, 4),
            status="P1_procedural_line" if too_regular else "ok",
            method="pca_sequence_spacing_cv_and_collinearity",
        ))
    return out


def main():
    ap = argparse.ArgumentParser(description="Deterministic structural ratio, containment, stance & population probe.")
    ap.add_argument("assets", help="Path to assets.json")
    ap.add_argument("--pairs", help="Optional pairs.json to resolve render image paths for boundary_wear checks")
    ap.add_argument("--out", help="Optional output path for structure.json")
    args = ap.parse_args()

    with open(args.assets) as fh:
        cfg = json.load(fh)
    shot_images = {}
    if args.pairs and os.path.isfile(args.pairs):
        with open(args.pairs) as fh:
            for p in json.load(fh).get("pairs", []):
                if p.get("render"):
                    shot_images[p["id"]] = p["render"]

    ratios, bilateral, containment, width_profiles, boundary_wear = [], [], [], [], []
    for asset in cfg.get("assets", []):
        ratios.extend(eval_ratios(asset))
        bilateral.extend(eval_bilateral(asset))
        containment.extend(eval_containment(asset))
        width_profiles.extend(eval_width_profiles(asset))
        boundary_wear.extend(eval_boundary_wear(asset, shot_images))
    populations = eval_populations(cfg)

    defects = []
    for group in (ratios, bilateral, containment, width_profiles, boundary_wear, populations):
        for item in group:
            st = str(item.get("status", "ok"))
            if st not in ("ok", "exempt_intentional_grid"):
                defects.append(item)

    result = dict(
        schema_version="2.0",
        ratios=ratios,
        bilateral=bilateral,
        containment=containment,
        width_profiles=width_profiles,
        boundary_wear=boundary_wear,
        populations=populations,
        defect_count=len(defects),
        passed=(len(defects) == 0),
    )

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as fh:
            json.dump(result, fh, indent=2)
    else:
        print(json.dumps(result, indent=2))

    print(
        f"structure_probe: ratios={len(ratios)} bilateral={len(bilateral)} containment={len(containment)} "
        f"profiles={len(width_profiles)} wear={len(boundary_wear)} pops={len(populations)} defects={len(defects)}",
        file=sys.stderr,
    )
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
