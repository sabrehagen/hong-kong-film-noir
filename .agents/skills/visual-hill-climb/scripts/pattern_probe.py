#!/usr/bin/env python3
"""Deterministic flat-swatch pattern grammar & preservation probe (zero extra deps beyond OpenCV + NumPy).

Run on FLAT source textures/swatches (NEVER perspective-distorted lit walls, where lighting
gradients and foreshortening drown out autocorrelation repeat peaks!).

Measures and compares against a previous baseline swatch:
  - `repeat_period`: horizontal & vertical repeat period (px) + normalized 2D autocorrelation peak
    strength (handles both straight `periodic` and half-drop `staggered_periodic` tiles!)
  - `coverage_pct`: foreground motif pixel coverage (%)
  - `motif_diameter_median_px` & `motif_diameter_p75_px`: equivalent circular diameter of motifs
  - `stroke_width_median_px` & `stroke_width_p90_px`: local feature/stem stroke width via Euclidean
    distance transform ridge sampling
  - `connectivity_ratio`: share of motif area inside the largest connected clusters (catches broken
    climbing stems/lines chopped into floating sprigs!)
  - `nn_spacing_median_px` & `nn_spacing_cv`: nearest-neighbor spacing & clustering regularity

Usage:
  pattern_probe.py curr_swatch.png [--prev prev_swatch.png] \
    [--pattern-type periodic|staggered_periodic|quasi_periodic|stochastic|unique] \
    [--preserve motif_diameter,stroke_width,connectivity,repeat_period,coverage] \
    [--tol 0.15] [--out pattern.json]
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


def _load_gray(path, max_side=1024):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    h, w = gray.shape
    scale = 1.0
    if max(h, w) > max_side:
        scale = max_side / float(max(h, w))
        gray = cv2.resize(gray, (max(32, round(w * scale)), max(32, round(h * scale))), interpolation=cv2.INTER_AREA)
    return gray, scale


def _autocorr_periods(gray):
    """FFT-based normalized 2D autocorrelation detecting straight & half-drop repeat peaks."""
    h, w = gray.shape
    z = gray - float(gray.mean())
    var = float(np.mean(z * z))
    if var < 1e-7:
        return dict(period_x_px=None, period_y_px=None, peak_strength=0.0, periodic_detected=False)

    # Zero-padded linear autocorrelation (avoids circular wrap false peaks on non-tiling murals)
    ph = 1 << (2 * h - 1).bit_length()
    pw = 1 << (2 * w - 1).bit_length()
    F = np.fft.rfft2(z, s=(ph, pw))
    ac_full = np.fft.irfft2(F * np.conj(F), s=(ph, pw))
    # Overlap pixel count for unbiased normalization
    ones = np.ones((h, w), np.float32)
    Fo = np.fft.rfft2(ones, s=(ph, pw))
    overlap = np.maximum(np.fft.irfft2(Fo * np.conj(Fo), s=(ph, pw)), 1.0)
    ac = ac_full / (overlap * var)

    # Inspect positive shifts in [min_shift .. 0.75 * dim] where overlap >= 25% of area
    min_dx = max(12, int(0.05 * w))
    max_dx = int(0.72 * w)
    min_dy = max(12, int(0.05 * h))
    max_dy = int(0.72 * h)

    # Search 2D shift quadrant (dy >= 0, dx >= 0) excluding origin neighborhood
    sub = ac[:max_dy, :max_dx].astype(np.float32).copy()
    sub[:min_dy, :min_dx] = -1.0
    # Mask low-overlap outer corner
    ov_sub = overlap[:max_dy, :max_dx] / float(h * w)
    sub[ov_sub < 0.20] = -1.0

    # Local-maximum 2D peak detection (float32 on both sides!)
    dil = cv2.dilate(sub, np.ones((9, 9), np.uint8))
    peaks_mask = (sub >= dil - 1e-5) & (sub > 0.22)
    py_idx, px_idx = np.where(peaks_mask)
    if len(px_idx) == 0:
        return dict(period_x_px=None, period_y_px=None, peak_strength=round(float(sub.max()), 3), periodic_detected=False)

    vals = sub[py_idx, px_idx]
    best_val = float(vals.max())
    # Choose fundamental (smallest distance) peak among strong peaks (>= 85% of max)
    strong = vals >= (0.85 * best_val)
    dists = np.hypot(px_idx[strong], py_idx[strong])
    s_indices = np.where(strong)[0]
    best = int(s_indices[int(np.argmin(dists))])
    best_dx, best_dy = int(px_idx[best]), int(py_idx[best])

    # Find smallest strong axial repeat along X (near dy=0) and Y (near dx=0)
    px_best = None
    x_cands = [int(px_idx[i]) for i in range(len(px_idx)) if py_idx[i] < max(6, int(0.06 * h)) and px_idx[i] >= min_dx and vals[i] >= max(0.22, 0.70 * best_val)]
    if x_cands:
        px_best = min(x_cands)

    py_best = None
    y_cands = [int(py_idx[i]) for i in range(len(py_idx)) if px_idx[i] < max(6, int(0.06 * w)) and py_idx[i] >= min_dy and vals[i] >= max(0.22, 0.70 * best_val)]
    if y_cands:
        py_best = min(y_cands)

    # For half-drop staggered repeats, fundamental strong peak has BOTH dx > 0 and dy > 0
    is_staggered = (best_dx >= min_dx and best_dy >= min_dy and best_val > 0.25)
    eff_px = px_best if px_best is not None else (best_dx if best_dx >= min_dx else None)
    eff_py = py_best if py_best is not None else (best_dy if best_dy >= min_dy else None)

    return dict(
        period_x_px=eff_px,
        period_y_px=eff_py,
        strongest_shift_px=[best_dx, best_dy],
        peak_strength=round(best_val, 3),
        staggered_peak_detected=bool(is_staggered),
        periodic_detected=bool(best_val >= 0.25),
    )


def _segment_motifs(gray):
    """Segment foreground printed motifs against dominant ground/paper tone."""
    g8 = np.clip(gray * 255.0, 0, 255).astype(np.uint8)
    # Remove gentle lighting/aging gradient via large blur so grime doesn't corrupt motif mask
    bg = cv2.GaussianBlur(gray, (0, 0), max(9.0, min(gray.shape) * 0.06))
    diff = np.abs(gray - bg)
    d8 = np.clip(diff * 255.0 * 2.5, 0, 255).astype(np.uint8)
    thr, mask = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Fallback guard if image is flat
    if thr < 6:
        mask = np.zeros_like(g8)
    # Remove 1-2px noise speckles
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def analyze_swatch(path):
    gray, scale = _load_gray(path)
    inv_scale = 1.0 / scale
    ac = _autocorr_periods(gray)
    # Rescale periods back to native swatch pixels
    if ac["period_x_px"] is not None:
        ac["period_x_px"] = round(ac["period_x_px"] * inv_scale, 1)
    if ac["period_y_px"] is not None:
        ac["period_y_px"] = round(ac["period_y_px"] * inv_scale, 1)

    mask = _segment_motifs(gray)
    coverage_pct = float((mask > 0).mean() * 100.0)

    n_labels, _, stats, centroids = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA] if n_labels > 1 else np.array([], np.float64)
    # Filter tiny specks (< 6 px)
    keep = areas >= 6
    areas = areas[keep]
    ctrs = centroids[1:][keep] if n_labels > 1 else np.zeros((0, 2))

    if len(areas) > 0:
        diams = 2.0 * np.sqrt(areas / math.pi) * inv_scale
        motif_diam_med = float(np.median(diams))
        motif_diam_p75 = float(np.percentile(diams, 75))
        # Connectivity: share of total motif area contained in the top 5 largest connected components
        sorted_areas = np.sort(areas)[::-1]
        top_k = min(5, len(sorted_areas))
        connectivity_ratio = float(sorted_areas[:top_k].sum() / max(sorted_areas.sum(), 1.0))
    else:
        motif_diam_med = 0.0
        motif_diam_p75 = 0.0
        connectivity_ratio = 0.0

    # Stroke width via Euclidean distance transform along skeleton/ridge pixels
    dist = cv2.distanceTransform((mask > 0).astype(np.uint8), cv2.DIST_L2, 5)
    # Local ridge pixels (distance == local 3x3 max and > 0) estimate true half-stroke width
    dil_d = cv2.dilate(dist, np.ones((3, 3), np.uint8))
    ridge = dist[(dist > 0.5) & (dist >= dil_d - 1e-4)]
    if len(ridge) > 0:
        stroke_med = float(np.median(ridge) * 2.0 * inv_scale)
        stroke_p90 = float(np.percentile(ridge, 90) * 2.0 * inv_scale)
    else:
        stroke_med = 0.0
        stroke_p90 = 0.0

    # Nearest-neighbor spacing among motif centroids (clustering proxy)
    if len(ctrs) >= 3:
        # Subsample if huge (>500 components) for O(N^2) speed
        pts = ctrs[:500]
        dmat = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=-1)
        np.fill_diagonal(dmat, np.inf)
        nns = dmat.min(axis=1) * inv_scale
        nn_med = float(np.median(nns))
        nn_cv = float(nns.std() / max(float(nns.mean()), 1e-6))
    else:
        nn_med = None
        nn_cv = None

    return dict(
        path=path,
        repeat=ac,
        coverage_pct=round(coverage_pct, 2),
        component_count=int(len(areas)),
        connectivity_ratio=round(connectivity_ratio, 4),
        motif_diameter_median_px=round(motif_diam_med, 2),
        motif_diameter_p75_px=round(motif_diam_p75, 2),
        stroke_width_median_px=round(stroke_med, 2),
        stroke_width_p90_px=round(stroke_p90, 2),
        nn_spacing_median_px=round(nn_med, 2) if nn_med is not None else None,
        nn_spacing_cv=round(nn_cv, 3) if nn_cv is not None else None,
    )


def compare_preservation(curr, prev, preserve_keys, tol=0.15):
    """Verify preserved pattern attributes stayed within +-tol relative to baseline swatch."""
    key_map = {
        "motif_diameter": ("motif_diameter_p75_px", "motif_diameter_median_px"),
        "motif_size": ("motif_diameter_p75_px", "motif_diameter_median_px"),
        "stroke_width": ("stroke_width_median_px", "stroke_width_p90_px"),
        "stroke": ("stroke_width_median_px",),
        "connectivity": ("connectivity_ratio",),
        "branch_connectivity": ("connectivity_ratio",),
        "coverage": ("coverage_pct",),
        "nn_spacing": ("nn_spacing_median_px",),
    }
    checks = []
    for k in preserve_keys:
        if k in ("repeat_period", "period"):
            for axis in ("period_x_px", "period_y_px"):
                pv = prev["repeat"].get(axis)
                cv = curr["repeat"].get(axis)
                if pv is None and cv is None:
                    continue
                if pv is not None and cv is None:
                    checks.append(dict(attribute=f"{k}:{axis}", prev=pv, curr=cv, rel_delta_pct=None, status="FAIL_repeat_lost"))
                elif pv is not None and cv is not None:
                    rel = (cv - pv) / max(abs(pv), 1e-6)
                    checks.append(dict(
                        attribute=f"{k}:{axis}", prev=pv, curr=cv,
                        rel_delta_pct=round(rel * 100.0, 2),
                        status="PASS" if abs(rel) <= tol else "FAIL",
                    ))
            continue
        fields = key_map.get(k, (k,))
        for fld in fields:
            pv = prev.get(fld)
            cv = curr.get(fld)
            if pv is None or cv is None or abs(float(pv)) < 1e-6:
                continue
            rel = (float(cv) - float(pv)) / abs(float(pv))
            checks.append(dict(
                attribute=f"{k}:{fld}", prev=pv, curr=cv,
                rel_delta_pct=round(rel * 100.0, 2),
                status="PASS" if abs(rel) <= tol else "FAIL",
            ))
    return checks


def main():
    ap = argparse.ArgumentParser(description="Deterministic flat-swatch pattern grammar & preservation probe.")
    ap.add_argument("curr", help="Path to current flat texture swatch image")
    ap.add_argument("--prev", help="Optional baseline/previous flat texture swatch for preservation diff")
    ap.add_argument("--pattern-type", default="unknown",
                    choices=["periodic", "staggered_periodic", "quasi_periodic", "stochastic", "unique", "unknown"])
    ap.add_argument("--preserve", default="", help="Comma-separated attributes to preserve vs --prev")
    ap.add_argument("--tol", type=float, default=0.15, help="Allowed relative drift for preserved attributes (default 0.15 = 15%%)")
    ap.add_argument("--out", help="Optional output JSON path")
    args = ap.parse_args()

    curr = analyze_swatch(args.curr)
    prev = analyze_swatch(args.prev) if args.prev else None

    type_issues = []
    if args.pattern_type in ("periodic", "staggered_periodic") and not curr["repeat"]["periodic_detected"]:
        type_issues.append(f"Declared pattern_type='{args.pattern_type}' but no repeat peak detected (peak={curr['repeat']['peak_strength']}).")
    if args.pattern_type in ("stochastic", "unique") and curr["repeat"]["periodic_detected"] and curr["repeat"]["peak_strength"] > 0.45:
        type_issues.append(f"Declared pattern_type='{args.pattern_type}' but strong unintended tiling repeat detected (peak={curr['repeat']['peak_strength']}).")

    preserve_keys = [x.strip() for x in args.preserve.split(",") if x.strip()]
    preserve_checks = compare_preservation(curr, prev, preserve_keys, tol=args.tol) if (prev and preserve_keys) else []
    failed_preserve = [c for c in preserve_checks if c["status"] != "PASS"]

    result = dict(
        schema_version="2.0",
        pattern_type=args.pattern_type,
        current=curr,
        previous=prev,
        pattern_type_issues=type_issues,
        preservation_checks=preserve_checks,
        passed=(len(type_issues) == 0 and len(failed_preserve) == 0),
    )

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as fh:
            json.dump(result, fh, indent=2)
    else:
        print(json.dumps(result, indent=2))

    print(
        f"pattern_probe: type={args.pattern_type} periodic={curr['repeat']['periodic_detected']} "
        f"period=({curr['repeat']['period_x_px']},{curr['repeat']['period_y_px']}) "
        f"cov={curr['coverage_pct']}% conn={curr['connectivity_ratio']} "
        f"diam={curr['motif_diameter_median_px']}px stroke={curr['stroke_width_median_px']}px "
        f"passed={result['passed']}",
        file=sys.stderr,
    )
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
