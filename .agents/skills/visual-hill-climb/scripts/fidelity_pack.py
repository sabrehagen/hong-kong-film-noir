#!/usr/bin/env python3
"""Deterministic telemetry + split visual evidence pack for visual-hill-climb (v2.0).

Produces TWO strictly separated bundles per shot:
  1. `<OUT_DIR>/<shot>/form/` — TELEMETRY-FREE visual pack for Lens F (Form & Plausibility):
       - `0a_gold_clean.png`, `0b_render_clean.png`: separate unannotated native-aspect plates
         (prevents VLM downscaling of wide side-by-side composites and eliminates numeric priming)
       - `region_<idx>_<name>.png`: matched-scale WHOLE-OBJECT crops (eliminating 420px center
         clipping and cross-resolution 1.15x scale distortion)
       - `tiles_<idx>_<name>.png`: overlapping native 1:1 tiles whenever a region exceeds tile_size
       - `asset_<id>.png` & `interface_<asset>_<part>.png`: hero-asset & join close-ups (when --assets)
       - `frame_3x3_render.png`: optional 3x3 native frame grid (when --tiles)
  2. `<OUT_DIR>/<shot>/` — Quantitative photometric pack for Lens P:
       - `telemetry.json`, `coverage.json`, `0_atlas_boxes.png`, `1_side_by_side.png`,
         `2_zones_1stop.png`, `3_scopes.png`, `4_*.png`, `5_edges*.png`, `6_texture_energy.png`,
         `7_squint_hierarchy.png`, matched-scale `loupe_<idx>_<name>.png`

Zero extra dependencies beyond numpy + OpenCV (auto-enables optional flip_evaluator,
DISTS/pyiqa, and lpips when installed and --deep is passed).

Usage:
  fidelity_pack.py pairs.json OUT_DIR [--assets assets.json] [--tiles] [--jobs 8] [--deep] [--hdr]
"""
import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

WORK_H = 936                              # working height for maps; loupes & micro-texture use native pixels
TILE_MAX = 640                            # regions exceeding this in native pixels auto-generate overlapping tiles
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)
EPS = 2.0 ** -9                           # flare floor: 9 stops under white, avoids black-floor log blowup

# Bjorn Ottosson OKLab matrices (linear sRGB -> LMS -> OKLab)
M1_OK = np.array([
    [0.4122214708, 0.5363325363, 0.0514459929],
    [0.2119034982, 0.6806995451, 0.1073969566],
    [0.0883024619, 0.2817188376, 0.6299787005],
], np.float32)
M2_OK = np.array([
    [0.2104542553,  0.7936177850, -0.0040720468],
    [1.9779984951, -2.4285922050,  0.4505937099],
    [0.0259040371,  0.7827717662, -0.8086757660],
], np.float32)

# Linear BT.709 -> BT.2020 -> ICtCp LMS (ITU-R BT.2100 / BT.2124)
M_709_TO_2020 = np.array([
    [0.6274040, 0.3292820, 0.0433136],
    [0.0690970, 0.9195400, 0.0113612],
    [0.0163916, 0.0880132, 0.8955950],
], np.float32)
M_2020_TO_LMS = np.array([
    [1688.0 / 4096.0, 2146.0 / 4096.0,  262.0 / 4096.0],
    [ 683.0 / 4096.0, 2951.0 / 4096.0,  462.0 / 4096.0],
    [  99.0 / 4096.0,  309.0 / 4096.0, 3688.0 / 4096.0],
], np.float32)
M_LMS_TO_ICTCP = np.array([
    [ 0.5,         0.5,         0.0],
    [ 1.61376953, -3.32348633,  1.70971680],
    [ 4.37817383, -4.24560547, -0.13256836],
], np.float32)

# Ansel Adams 1-stop Zone palette (BGR): Zone 0..X where Zone V (index 5) = 18% linear grey
ZONE_BGR = np.array([
    [ 40,   0,  60], [ 90,   0, 140], [160,  40,  20], [200, 120,   0],
    [170, 170,   0], [ 60, 150,  40], [120, 120, 120], [150, 160, 240],
    [  0, 220, 255], [  0, 120, 255], [  0,   0, 255],
], np.uint8)


def safe_div(num, den, default=None):
    if num is None or den is None or abs(float(den)) < 1e-8:
        return default
    return float(num) / float(den)


def load_rgb(path, hdr=False):
    if hdr or path.lower().endswith(".exr"):
        os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is None:
            raise FileNotFoundError(path)
        if im.ndim == 2:
            im = np.stack([im, im, im], axis=-1)
        im = cv2.cvtColor(im[..., :3].astype(np.float32), cv2.COLOR_BGR2RGB)
        if not path.lower().endswith(".exr") and im.max() > 1.5:
            im = im / (65535.0 if im.max() > 255.0 else 255.0)
        return im
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def fit_height(im, target_w=None, target_h=WORK_H):
    w = target_w or max(16, round(im.shape[1] * target_h / im.shape[0]))
    interp = cv2.INTER_AREA if im.shape[0] > target_h else cv2.INTER_CUBIC
    return np.clip(cv2.resize(im, (w, target_h), interpolation=interp), 0.0, 1.0)


def srgb_to_lin(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * (x ** (1.0 / 2.4)) - 0.055).astype(np.float32)


def luma_display(x):
    return np.clip(x, 0.0, 1.0) @ LUM


def ev_map(x):
    return np.log2(np.maximum(srgb_to_lin(x) @ LUM, 0.0) + EPS)


def to_oklab(x):
    lms = np.maximum(srgb_to_lin(x) @ M1_OK.T, 0.0)
    return np.cbrt(lms) @ M2_OK.T


def to_lab(x):
    return cv2.cvtColor(np.clip(x, 0.0, 1.0).astype(np.float32), cv2.COLOR_RGB2LAB)


def to_ictcp(rgb_lin, ref_white_nits=100.0):
    """Linear BT.709 RGB -> ITU-R BT.2100 PQ ICtCp (10000 nits peak)."""
    rgb2020 = np.maximum(rgb_lin @ M_709_TO_2020.T, 0.0) * (ref_white_nits / 10000.0)
    lms = np.clip(rgb2020 @ M_2020_TO_LMS.T, 0.0, 1.0)
    m1 = 2610.0 / 16384.0
    m2 = 2523.0 / 32.0
    c1 = 3424.0 / 4096.0
    c2 = 2413.0 / 128.0
    c3 = 2392.0 / 128.0
    lm = np.power(lms, m1)
    lms_pq = np.power((c1 + c2 * lm) / (1.0 + c3 * lm), m2)
    return lms_pq @ M_LMS_TO_ICTCP.T


def delta_e_itp(rgb_lin_a, rgb_lin_b, ref_white_nits=100.0):
    """ITU-R BT.2124 Delta E_ITP (~1.0 = 1 JND across SDR/HDR)."""
    a = to_ictcp(rgb_lin_a, ref_white_nits)
    b = to_ictcp(rgb_lin_b, ref_white_nits)
    di = b[..., 0] - a[..., 0]
    dt = 0.5 * (b[..., 1] - a[..., 1])
    dp = b[..., 2] - a[..., 2]
    return 720.0 * np.sqrt(di * di + dt * dt + dp * dp)


def lowpass(x, frac):
    return cv2.GaussianBlur(x, (0, 0), max(0.5, frac * x.shape[0]))


def de2000(a, b):
    """CIEDE2000 (ISO/CIE 11664-6; Sharma-Wu-Dalal 2005), kL=kC=kH=1."""
    L1, a1, b1 = np.moveaxis(a.astype(np.float64), -1, 0)
    L2, a2, b2 = np.moveaxis(b.astype(np.float64), -1, 0)
    C = 0.5 * (np.hypot(a1, b1) + np.hypot(a2, b2))
    C7 = C ** 7
    G = 0.5 * (1.0 - np.sqrt(C7 / (C7 + 25.0 ** 7)))
    a1p, a2p = (1.0 + G) * a1, (1.0 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0
    zero = (C1p * C2p) == 0.0
    dhp = h2p - h1p
    dhp = np.where(dhp > 180.0, dhp - 360.0, np.where(dhp < -180.0, dhp + 360.0, dhp))
    dhp = np.where(zero, 0.0, dhp)
    dHp = 2.0 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp) * 0.5)
    Lmp = 0.5 * (L1 + L2)
    Cmp = 0.5 * (C1p + C2p)
    hs = h1p + h2p
    hmp = np.where(np.abs(h1p - h2p) <= 180.0, 0.5 * hs, np.where(hs < 360.0, 0.5 * hs + 180.0, 0.5 * hs - 180.0))
    hmp = np.where(zero, hs, hmp)
    T = (
        1.0
        - 0.17 * np.cos(np.radians(hmp - 30.0))
        + 0.24 * np.cos(np.radians(2.0 * hmp))
        + 0.32 * np.cos(np.radians(3.0 * hmp + 6.0))
        - 0.20 * np.cos(np.radians(4.0 * hmp - 63.0))
    )
    L50 = (Lmp - 50.0) ** 2
    SL = 1.0 + (0.015 * L50) / np.sqrt(20.0 + L50)
    SC = 1.0 + 0.045 * Cmp
    SH = 1.0 + 0.015 * Cmp * T
    Cmp7 = Cmp ** 7
    RT = -np.sin(np.radians(60.0 * np.exp(-(((hmp - 275.0) / 25.0) ** 2)))) * 2.0 * np.sqrt(Cmp7 / (Cmp7 + 25.0 ** 7))
    tL = (L2 - L1) / SL
    tC = (C2p - C1p) / SC
    tH = dHp / SH
    return np.sqrt(np.maximum(tL * tL + tC * tC + tH * tH + RT * tC * tH, 0.0))


def flat_micro_rms(x):
    """RMS (8-bit levels) of detail finer than 5 px strictly away from strong edges."""
    g = luma_display(x) * 255.0
    m = cv2.blur(g, (5, 5))
    gx = cv2.Sobel(m, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(m, cv2.CV_32F, 0, 1)
    edge = np.hypot(gx, gy) / 8.0
    mask = (edge < 5.0) & (m > 14.0) & (m < 236.0)
    if int(mask.sum()) <= 200:
        return None
    return float(np.sqrt(np.mean((g - m)[mask] ** 2)))


def radial_fft_profile(x, n_bins=24, max_cycles=None):
    """Hann-windowed 2D FFT radial log-power profile in matched cycles-per-frame-height on native pixels."""
    y = luma_display(x).astype(np.float32)
    h, w = y.shape
    side = min(h, w)
    y0, x0 = (h - side) // 2, (w - side) // 2
    patch = y[y0:y0 + side, x0:x0 + side]
    patch = patch - float(patch.mean())
    win = np.outer(np.hanning(side), np.hanning(side)).astype(np.float32)
    mag = np.abs(np.fft.fftshift(np.fft.fft2(patch * win))) / max(float(side * side), 1.0)
    log_p = np.log1p((mag * 1e4) ** 2)
    cy, cx = side // 2, side // 2
    yy, xx = np.ogrid[:side, :side]
    rad = np.hypot(yy - cy, xx - cx)
    max_r = min(side * 0.45, max_cycles) if max_cycles else side * 0.45
    edges = np.geomspace(1.0, max(2.0, max_r), n_bins + 1)
    prof = []
    for i in range(n_bins):
        m = (rad >= edges[i]) & (rad < edges[i + 1])
        prof.append(float(log_p[m].mean()) if np.any(m) else 0.0)
    return np.array(prof, np.float32)


def fft_metrics(G_nat, R_nat):
    """Compare radial 2D FFT on NATIVE unresampled images up to their shared Nyquist frequency."""
    shared_nyquist = 0.45 * min(min(G_nat.shape[:2]), min(R_nat.shape[:2]))
    pg = radial_fft_profile(G_nat, max_cycles=shared_nyquist)
    pr = radial_fft_profile(R_nat, max_cycles=shared_nyquist)
    n = len(pg)
    b1, b2 = n // 3, (2 * n) // 3
    return dict(
        radial_l1=round(float(np.mean(np.abs(pr - pg))), 4),
        low_band_diff=round(float(np.mean(pr[:b1] - pg[:b1])), 4),
        mid_band_diff=round(float(np.mean(pr[b1:b2] - pg[b1:b2])), 4),
        high_band_diff=round(float(np.mean(pr[b2:] - pg[b2:])), 4),
    )


def compute_gmsd(g, r, mask=None):
    """Gradient Magnitude Similarity Deviation (Xue et al., 2014). Tier A/B only."""
    G = luma_display(g).astype(np.float32) * 255.0
    R = luma_display(r).astype(np.float32) * 255.0
    kx = np.array([[1, 0, -1], [1, 0, -1], [1, 0, -1]], np.float32) / 3.0
    ky = kx.T
    mg = np.hypot(cv2.filter2D(G, cv2.CV_32F, kx), cv2.filter2D(G, cv2.CV_32F, ky))
    mr = np.hypot(cv2.filter2D(R, cv2.CV_32F, kx), cv2.filter2D(R, cv2.CV_32F, ky))
    T = 170.0
    gms = (2.0 * mg * mr + T) / (mg * mg + mr * mr + T)
    vals = gms[mask] if mask is not None else gms.ravel()
    return round(float(np.std(vals)), 4)


def compute_ssim(g, r, mask=None):
    """Single-scale luminance SSIM (Wang et al., 2004). Tier A/B only."""
    G = luma_display(g).astype(np.float64) * 255.0
    R = luma_display(r).astype(np.float64) * 255.0
    C1, C2 = (0.01 * 255.0) ** 2, (0.03 * 255.0) ** 2
    mu1 = cv2.GaussianBlur(G, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(R, (11, 11), 1.5)
    s1 = cv2.GaussianBlur(G * G, (11, 11), 1.5) - mu1 * mu1
    s2 = cv2.GaussianBlur(R * R, (11, 11), 1.5) - mu2 * mu2
    s12 = cv2.GaussianBlur(G * R, (11, 11), 1.5) - mu1 * mu2
    num = (2.0 * mu1 * mu2 + C1) * (2.0 * s12 + C2)
    den = (mu1 * mu1 + mu2 * mu2 + C1) * (s1 + s2 + C2)
    smap = num / np.maximum(den, 1e-12)
    vals = smap[mask] if mask is not None else smap.ravel()
    return round(float(np.mean(vals)), 4)


def register_pair(g, r):
    """Classify alignment tier via SIFT + USAC_MAGSAC homography render -> gold."""
    sift = cv2.SIFT_create(6000)
    G8 = (luma_display(g) * 255.0).astype(np.uint8)
    R8 = (luma_display(r) * 255.0).astype(np.uint8)
    kg, dg = sift.detectAndCompute(G8, None)
    kr, dr = sift.detectAndCompute(R8, None)
    if dg is None or dr is None or len(kg) < 12 or len(kr) < 12:
        return "C", None, dict(matches=0, inliers=0)
    raw = cv2.BFMatcher().knnMatch(dr, dg, k=2)
    good_m = [a for pair in raw if len(pair) == 2 for a, b in [pair] if a.distance < 0.75 * b.distance]
    if len(good_m) < 12:
        return "C", None, dict(matches=len(good_m), inliers=0)
    A = np.float32([kr[m.queryIdx].pt for m in good_m])
    B = np.float32([kg[m.trainIdx].pt for m in good_m])
    M, inl = cv2.findHomography(A, B, cv2.USAC_MAGSAC, 3.0)
    if M is None or inl is None:
        return "C", None, dict(matches=len(good_m), inliers=0)
    k = inl.ravel().astype(bool)
    n = int(k.sum())
    if n < 4:
        return "C", None, dict(matches=len(good_m), inliers=n)
    P = cv2.perspectiveTransform(A[k][None], M)[0]
    res = float(np.median(np.linalg.norm(P - B[k], axis=1)))
    disp = float(np.median(np.linalg.norm(A[k] - B[k], axis=1)))
    hull = float(cv2.contourArea(cv2.convexHull(B[k])) / G8.size)
    valid = (n >= 60) and (n / len(good_m) > 0.30) and (hull > 0.25)
    tier = "A" if (valid and disp < 1.0) else ("B" if valid else "C")
    info = dict(
        matches=len(good_m),
        inliers=n,
        inlier_ratio=round(n / len(good_m), 3),
        hull=round(hull, 3),
        median_shift_px=round(disp, 2),
        residual_px=round(res, 2),
    )
    return tier, (M if valid else None), info


def hot_distribution(x, thresh=0.5):
    """Spatial distribution of bright pixels: guards against scalar highlight-count traps."""
    m = (luma_display(x) >= thresh).astype(np.uint8)
    stats_cc = cv2.connectedComponentsWithStats(m, connectivity=8)[2]
    areas = stats_cc[1:, 4] if len(stats_cc) > 1 else np.array([], np.int32)
    h, w = m.shape
    cells = 0
    for i in range(8):
        for j in range(8):
            if m[i * h // 8:(i + 1) * h // 8, j * w // 8:(j + 1) * w // 8].mean() > 0.02:
                cells += 1
    return dict(
        area_pct=round(float(m.mean() * 100.0), 2),
        largest_blob_share=round(float(areas.max() / areas.sum()), 3) if len(areas) and areas.sum() > 0 else 0.0,
        cells_lit_of_64=int(cells),
    )


def global_stats(x):
    e = ev_map(x)
    ok = to_oklab(x)
    y_ire = luma_display(x) * 100.0
    p = np.percentile(e, [1, 10, 25, 50, 75, 90, 99])
    q_curve = [round(float(v), 3) for v in np.percentile(e, np.linspace(5, 95, 19))]
    C = np.hypot(ok[..., 1], ok[..., 2])
    sh_mask = e <= p[2]
    hi_mask = e >= p[4]
    sh_ab = ok[sh_mask][:, 1:].mean(axis=0) if np.any(sh_mask) else np.zeros(2)
    hi_ab = ok[hi_mask][:, 1:].mean(axis=0) if np.any(hi_mask) else np.zeros(2)
    r4 = lambda v: round(float(v), 4)
    r103_out = float(((x < (5.0 / 255.0)) | (x > (246.0 / 255.0))).any(axis=-1).mean() * 100.0)
    return dict(
        ev_p=[r4(v) for v in p],
        ev_quantiles_5_95=q_curve,
        ire_p1_50_99=[round(float(v), 1) for v in np.percentile(y_ire, [1, 50, 99])],
        range_p10_p90_ev=r4(p[5] - p[1]),
        clip_hi_pct=r4((x.max(axis=-1) >= 0.996).mean() * 100.0),
        crush_pct=r4((y_ire < 2.0).mean() * 100.0),
        ebu_r103_out_pct=round(r103_out, 2),
        L=r4(ok[..., 0].mean()),
        a=r4(ok[..., 1].mean()),
        b=r4(ok[..., 2].mean()),
        C_mean=r4(C.mean()),
        C_p95=r4(np.percentile(C, 95)),
        split_tone=dict(shadow_ab=[r4(v) for v in sh_ab], high_ab=[r4(v) for v in hi_ab]),
        micro=None,
        hot=hot_distribution(x),
    )


def oklab_swd(a, b, n_proj=64):
    """Translation-invariant Sliced Wasserstein Distance in OKLab (x100)."""
    dirs = np.random.default_rng(0).normal(size=(n_proj, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    qs = np.linspace(0.0, 1.0, 512)
    pa = to_oklab(a).reshape(-1, 3)[::7] @ dirs.T
    pb = to_oklab(b).reshape(-1, 3)[::7] @ dirs.T
    return float(np.mean(np.abs(np.quantile(pa, qs, axis=0) - np.quantile(pb, qs, axis=0))) * 100.0)


def box_px(im, box, pad_frac=0.0):
    h, w = im.shape[:2]
    bw = box[2] - box[0]
    bh = box[3] - box[1]
    px0 = int(np.clip(round((box[0] - pad_frac * bw) * w), 0, max(w - 2, 0)))
    py0 = int(np.clip(round((box[1] - pad_frac * bh) * h), 0, max(h - 2, 0)))
    px1 = int(np.clip(round((box[2] + pad_frac * bw) * w), px0 + 2, w))
    py1 = int(np.clip(round((box[3] + pad_frac * bh) * h), py0 + 2, h))
    return px0, py0, px1, py1


def cut_box(x, box, pad_frac=0.0):
    x0, y0, x1, y1 = box_px(x, box, pad_frac=pad_frac)
    return x[y0:y1, x0:x1]


def measure_region(G, R, reg):
    """Matched-region stats with 8% box-jitter registration noise (sigma_ev) & local crease contrast."""
    rng = np.random.default_rng(0)

    def one(im, box):
        crop = cut_box(im, box)
        ev_c = ev_map(crop)
        lab_c = to_lab(crop).reshape(-1, 3)
        ok_c = to_oklab(crop).reshape(-1, 3)
        y_c = luma_display(crop)
        y255 = y_c * 255.0
        p10, p90 = np.percentile(y255, [10, 90])
        s = dict(
            ev=float(np.median(ev_c)),
            lab=np.median(lab_c, axis=0),
            ok=np.median(ok_c, axis=0),
            sd=float(y255.std()),
            p10_p90_ratio=float(p90 / max(p10, 1.0)),
            micro=flat_micro_rms(crop),
            clip_hi_pct=float((crop.max(axis=-1) >= 0.996).mean() * 100.0),
            crush_pct=float((y_c * 100.0 < 2.0).mean() * 100.0),
            px_wh=[int(crop.shape[1]), int(crop.shape[0])],
        )
        bw, bh = box[2] - box[0], box[3] - box[1]
        jit = []
        for _ in range(16):
            d = rng.uniform(-0.08, 0.08, 2) * np.array([bw, bh])
            jb = np.clip([box[0] + d[0], box[1] + d[1], box[2] + d[0], box[3] + d[1]], 0.0, 1.0)
            if jb[2] > jb[0] + 0.005 and jb[3] > jb[1] + 0.005:
                jit.append(float(np.median(ev_map(cut_box(im, jb)))))
        return s, (float(np.std(jit)) if jit else 0.0)

    (a, ja), (b, jb) = one(G, reg["gold"]), one(R, reg["render"])
    sigma = float(np.hypot(ja, jb))
    d_ev = b["ev"] - a["ev"]
    chroma = lambda o: float(np.hypot(o[1], o[2]))
    hue = lambda o: float(np.degrees(np.arctan2(o[2], o[1])))
    r3 = lambda v: round(float(v), 3) if v is not None else None
    dh = ((hue(b["ok"]) - hue(a["ok"]) + 180.0) % 360.0) - 180.0 if min(chroma(a["ok"]), chroma(b["ok"])) > 0.02 else None
    return dict(
        name=reg["name"],
        role=reg.get("role", "standard"),
        gold_box=reg["gold"],
        render_box=reg["render"],
        gold_px_wh=a["px_wh"],
        render_px_wh=b["px_wh"],
        d_ev=r3(d_ev),
        sigma_ev=r3(sigma),
        significant=bool(abs(d_ev) > max(2.0 * sigma, 0.15)),
        dE00=r3(de2000(a["lab"], b["lab"])),
        dL=r3(b["ok"][0] - a["ok"][0]),
        dC=r3(chroma(b["ok"]) - chroma(a["ok"])),
        dh_deg=r3(dh),
        std_ratio=r3(b["sd"] / max(a["sd"], 0.5)),
        p10_p90_ratio_gold=round(a["p10_p90_ratio"], 2),
        p10_p90_ratio_render=round(b["p10_p90_ratio"], 2),
        micro_ratio=r3(safe_div(b["micro"], a["micro"])),
        clip_hi_pct_render=round(b["clip_hi_pct"], 2),
        crush_pct_render=round(b["crush_pct"], 2),
    )


def optional_deep_metrics(g, w, tier):
    """Best-effort optional NVIDIA FLIP, DISTS, and LPIPS metrics when installed."""
    out = {}
    if tier != "C":
        try:
            import flip_evaluator
            _, mean_flip, _ = flip_evaluator.evaluate(g.astype(np.float32), w.astype(np.float32), "LDR")
            out["flip_ldr_mean"] = round(float(mean_flip), 4)
        except Exception:
            pass
    try:
        import torch
        gt = torch.from_numpy(g.transpose(2, 0, 1)[None].astype(np.float32))
        rt = torch.from_numpy(w.transpose(2, 0, 1)[None].astype(np.float32))
        try:
            import pyiqa
            m_dists = pyiqa.create_metric("dists", device="cpu")
            out["dists"] = round(float(m_dists(rt, gt).item()), 4)
        except Exception:
            try:
                from DISTS_pytorch import DISTS
                m_dists = DISTS()
                out["dists"] = round(float(m_dists(gt, rt).item()), 4)
            except Exception:
                pass
        try:
            import lpips
            loss_fn = lpips.LPIPS(net="alex", verbose=False)
            out["lpips_alex"] = round(float(loss_fn(gt * 2.0 - 1.0, rt * 2.0 - 1.0).item()), 4)
        except Exception:
            pass
    except Exception:
        pass
    return out


# --- Visual Diagnostic Rendering Helpers ---

def to_bgr8(x):
    return cv2.cvtColor((np.clip(x, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)


def header_tag(im, text, bg=(22, 22, 22)):
    bar = np.full((30, im.shape[1], 3), bg, np.uint8)
    cv2.putText(bar, text, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (240, 240, 240), 1, cv2.LINE_AA)
    return np.vstack([bar, im])


def hstack_pad(*imgs):
    h = max(i.shape[0] for i in imgs)
    return np.hstack([cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 6, cv2.BORDER_CONSTANT, value=(20, 20, 20)) for i in imgs])


def vstack_pad(*imgs):
    w = max(i.shape[1] for i in imgs)
    return np.vstack([cv2.copyMakeBorder(i, 0, 6, 0, w - i.shape[1], cv2.BORDER_CONSTANT, value=(20, 20, 20)) for i in imgs])


def matched_scale_pair(G_nat, R_nat, gold_box, render_box, pad_frac=0.06, max_side=720):
    """Whole-object crop resampled to matched object scale (eliminates center-clipping & 1.15x drift)."""
    gc = cut_box(G_nat, gold_box, pad_frac=pad_frac)
    rc = cut_box(R_nat, render_box, pad_frac=pad_frac)
    # Resample both crops to identical target display height so cross-resolution native sizes
    # (e.g. 936p Gold vs 1080p Render) never distort perceived size or proportion!
    target_h = int(np.clip(max(gc.shape[0], rc.shape[0]), 220, max_side))
    gw = max(32, round(gc.shape[1] * target_h / max(gc.shape[0], 1)))
    rw = max(32, round(rc.shape[1] * target_h / max(rc.shape[0], 1)))
    # If aspect ratio is very wide, cap width uniformly across both crops
    max_w = max(gw, rw)
    if max_w > max_side:
        s = max_side / float(max_w)
        target_h = max(48, round(target_h * s))
        gw = max(32, round(gw * s))
        rw = max(32, round(rw * s))
    ig = cv2.INTER_AREA if gc.shape[0] > target_h else cv2.INTER_CUBIC
    ir = cv2.INTER_AREA if rc.shape[0] > target_h else cv2.INTER_CUBIC
    g_out = to_bgr8(np.clip(cv2.resize(gc, (gw, target_h), interpolation=ig), 0.0, 1.0))
    r_out = to_bgr8(np.clip(cv2.resize(rc, (rw, target_h), interpolation=ir), 0.0, 1.0))
    return g_out, r_out, (gc.shape[1], gc.shape[0]), (rc.shape[1], rc.shape[0])


def make_overlapping_tiles(im_nat, box, tile_size=TILE_MAX, overlap=0.18):
    """Split an oversized native region into overlapping native 1:1 tiles covering 100% of the box."""
    crop = cut_box(im_nat, box, pad_frac=0.04)
    h, w = crop.shape[:2]
    if w <= tile_size and h <= tile_size:
        return None
    step = max(64, int(tile_size * (1.0 - overlap)))
    xs = list(range(0, max(1, w - tile_size + 1), step))
    if not xs or xs[-1] + tile_size < w:
        xs.append(max(0, w - tile_size))
    ys = list(range(0, max(1, h - tile_size + 1), step))
    if not ys or ys[-1] + tile_size < h:
        ys.append(max(0, h - tile_size))
    # Cap grid density to keep sheet readable
    xs = xs[:4]
    ys = ys[:3]
    rows = []
    idx = 0
    for y0 in ys:
        row_imgs = []
        for x0 in xs:
            idx += 1
            sub = crop[y0:min(h, y0 + tile_size), x0:min(w, x0 + tile_size)]
            row_imgs.append(header_tag(to_bgr8(sub), f"NATIVE TILE {idx} ({x0},{y0})"))
        rows.append(hstack_pad(*row_imgs))
    return vstack_pad(*rows)


def make_3x3_grid(im_nat, tag_prefix="RENDER"):
    """Full-frame 3x3 native-resolution inspection tiles (downscaled per tile only if >720px)."""
    h, w = im_nat.shape[:2]
    rows = []
    for r in range(3):
        cols = []
        for c in range(3):
            y0, y1 = r * h // 3, (r + 1) * h // 3
            x0, x1 = c * w // 3, (c + 1) * w // 3
            tile = to_bgr8(im_nat[y0:y1, x0:x1])
            cols.append(header_tag(tile, f"{tag_prefix} T[{r},{c}]"))
        rows.append(hstack_pad(*cols))
    return vstack_pad(*rows)


def zone_map(x):
    z = np.clip(np.round(np.log2(np.maximum(srgb_to_lin(x) @ LUM, 0.0) / 0.18 + 1e-6) + 5.0), 0, 10).astype(int)
    return ZONE_BGR[z]


def diverging_rgb(d, lim):
    t = np.clip(d / lim, -1.0, 1.0)[..., None]
    mid = np.array([0.94, 0.94, 0.94], np.float32)
    pos = np.array([0.80, 0.06, 0.08], np.float32)
    neg = np.array([0.05, 0.22, 0.80], np.float32)
    return np.where(t > 0.0, mid + t * (pos - mid), mid - t * (neg - mid))


def heatmap_bgr(d, hi):
    return cv2.applyColorMap((np.clip(d / max(hi, 1e-6), 0.0, 1.0) * 255.0).astype(np.uint8), cv2.COLORMAP_MAGMA)


def waveform_bgr(x, ch=None, h=256, w=480):
    y = luma_display(x) if ch is None else np.clip(x[..., ch], 0.0, 1.0)
    s = cv2.resize(y, (w, 400), interpolation=cv2.INTER_AREA)
    acc = np.zeros((h, w), np.float32)
    rows = np.clip(((1.0 - s) * (h - 1)).astype(int), 0, h - 1)
    cols = np.tile(np.arange(w), (400, 1))
    np.add.at(acc, (rows, cols), 1.0)
    acc = np.clip(np.sqrt(acc / 12.0), 0.0, 1.0)
    tint = np.ones(3, np.float32) if ch is None else (np.eye(3, dtype=np.float32)[ch] * 0.8 + 0.2)
    im = to_bgr8(acc[..., None] * tint)
    for q in (0.0, 0.25, 0.5, 0.75, 1.0):
        yy = int((1.0 - q) * (h - 1))
        cv2.line(im, (0, yy), (w, yy), (70, 70, 70), 1)
    return im


def vectorscope_bgr(x, n=256):
    y = luma_display(x)
    u = (x[..., 2] - y) / 1.8556
    v = (x[..., 0] - y) / 1.5748
    acc = np.zeros((n, n), np.float32)
    rr = np.clip((n / 2.0 - v * n).astype(int), 0, n - 1).ravel()
    cc = np.clip((n / 2.0 + u * n).astype(int), 0, n - 1).ravel()
    np.add.at(acc, (rr, cc), 1.0)
    im = to_bgr8(np.clip(np.log1p(acc) / 6.0, 0.0, 1.0)[..., None] * np.array([0.45, 1.0, 0.55], np.float32))
    ang = np.radians(123.0)
    cv2.line(im, (n // 2, n // 2), (int(n / 2 + n * 0.48 * np.cos(ang)), int(n / 2 - n * 0.48 * np.sin(ang))), (120, 165, 255), 1)
    cv2.circle(im, (n // 2, n // 2), int(n * 0.25), (75, 75, 75), 1)
    cv2.circle(im, (n // 2, n // 2), int(n * 0.45), (55, 55, 55), 1)
    return im


def quantile_curve_bgr(qg, qr, size=468):
    """Plot Render EV vs Gold EV across P5..P95 quantiles with Toe/Mid/Shoulder guide bands."""
    canvas = np.full((size, size, 3), 24, np.uint8)
    pad = 42
    span = size - 2 * pad
    lo, hi = -9.0, 0.5
    to_px = lambda ev: int(np.clip((ev - lo) / (hi - lo), 0.0, 1.0) * span)
    p20_x = pad + to_px(qg[3])
    p80_x = pad + to_px(qg[15])
    cv2.rectangle(canvas, (pad, pad), (p20_x, size - pad), (38, 30, 30), -1)
    cv2.rectangle(canvas, (p80_x, pad), (size - pad, size - pad), (30, 38, 38), -1)
    for st in range(-8, 1, 2):
        p = to_px(st)
        cv2.line(canvas, (pad + p, pad), (pad + p, size - pad), (55, 55, 55), 1)
        cv2.line(canvas, (pad, size - pad - p), (size - pad, size - pad - p), (55, 55, 55), 1)
        cv2.putText(canvas, f"{st}", (pad + p - 10, size - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (160, 160, 160), 1)
        cv2.putText(canvas, f"{st}", (6, size - pad - p + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (160, 160, 160), 1)
    cv2.line(canvas, (pad, size - pad), (size - pad, pad), (110, 110, 110), 1, cv2.LINE_AA)
    pts = np.array([[pad + to_px(x), size - pad - to_px(y)] for x, y in zip(qg, qr)], np.int32)
    cv2.polylines(canvas, [pts], False, (0, 220, 255), 2, cv2.LINE_AA)
    for pt in pts:
        cv2.circle(canvas, tuple(pt), 3, (255, 255, 255), -1)
    cv2.putText(canvas, "TOE", (pad + 4, pad + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 140, 140), 1)
    cv2.putText(canvas, "MID", (max(p20_x + 4, pad + 40), pad + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1)
    cv2.putText(canvas, "SHOULDER", (max(p80_x - 45, pad + 120), pad + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (140, 190, 190), 1)
    cv2.putText(canvas, "X=Gold EV  Y=Render EV", (pad, size - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 200, 200), 1)
    return canvas


def canny_edges(x):
    y = (cv2.GaussianBlur(luma_display(x), (0, 0), 1.6) * 255.0).astype(np.uint8)
    grad = np.hypot(cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1))
    thr = max(12.0, float(np.percentile(grad, 92)))
    return cv2.Canny(y, thr * 0.5, thr) > 0


def hp_energy(x):
    y = luma_display(x) * 255.0
    return np.sqrt(cv2.GaussianBlur((y - cv2.GaussianBlur(y, (0, 0), 1.6)) ** 2, (0, 0), 12.0))


def draw_atlas_boxes(im_bgr, regions, side_key):
    vis = im_bgr.copy()
    h, w = vis.shape[:2]
    colors = [(0, 255, 255), (255, 180, 0), (80, 255, 80), (255, 80, 255), (80, 160, 255), (255, 255, 120)]
    for i, reg in enumerate(regions):
        b = reg[side_key]
        p0 = (int(b[0] * w), int(b[1] * h))
        p1 = (int(b[2] * w), int(b[3] * h))
        c = colors[i % len(colors)]
        cv2.rectangle(vis, p0, p1, c, 2)
        label = f"{i:02d}:{reg['name']}"
        cv2.putText(vis, label, (p0[0] + 3, max(p0[1] - 5, 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(vis, label, (p0[0] + 3, max(p0[1] - 5, 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 1, cv2.LINE_AA)
    return vis


def _box_area_coverage(boxes, h, w):
    if not boxes:
        return 0.0
    mask = np.zeros((h, w), np.uint8)
    for b in boxes:
        x0, y0 = int(np.clip(round(b[0] * w), 0, w)), int(np.clip(round(b[1] * h), 0, h))
        x1, y1 = int(np.clip(round(b[2] * w), 0, w)), int(np.clip(round(b[3] * h), 0, h))
        if x1 > x0 and y1 > y0:
            mask[y0:y1, x0:x1] = 1
    return round(float(mask.mean() * 100.0), 2)


def process_pair(job):
    pair, out_dir, deep, hdr, assets_cfg, emit_tiles = job
    t0 = time.time()
    cv2.setNumThreads(4)
    sid = pair["id"]
    d = os.path.join(out_dir, sid)
    form_dir = os.path.join(d, "form")
    os.makedirs(form_dir, exist_ok=True)

    G = load_rgb(pair["gold"], hdr=hdr)
    R = load_rgb(pair["render"], hdr=hdr)
    g = fit_height(G)
    r = fit_height(R, target_w=g.shape[1])

    T = dict(
        id=sid,
        frame=pair.get("frame"),
        native=dict(gold=[int(G.shape[1]), int(G.shape[0])], render=[int(R.shape[1]), int(R.shape[0])]),
    )
    if abs((G.shape[1] / G.shape[0]) - (R.shape[1] / R.shape[0])) > 0.01:
        T["warning"] = "Aspect ratios differ by >1%: fix camera/framing before trusting downstream metrics."

    tier, M, reg_info = register_pair(g, r)
    T["tier"] = tier
    T["registration"] = reg_info
    if tier == "B" and M is not None:
        w = cv2.warpPerspective(r, M, (g.shape[1], WORK_H))
        ok = cv2.warpPerspective(np.ones(r.shape[:2], np.uint8), M, (g.shape[1], WORK_H)) > 0
    else:
        w = r
        ok = np.ones(g.shape[:2], bool)

    T["gold"] = global_stats(g)
    T["render"] = global_stats(r)
    gm = flat_micro_rms(G)
    rm = flat_micro_rms(R)
    T["gold"]["micro"] = round(gm, 4) if gm is not None else None
    T["render"]["micro"] = round(rm, 4) if rm is not None else None
    a, b = T["gold"], T["render"]

    T["delta"] = dict(
        ev_percentiles_1_10_25_50_75_90_99=[round(y - x, 3) for x, y in zip(a["ev_p"], b["ev_p"])],
        contrast_ratio=round(safe_div(b["range_p10_p90_ev"], a["range_p10_p90_ev"], 1.0), 3),
        chroma_ratio=round(safe_div(b["C_mean"], a["C_mean"], 1.0), 3),
        cast_ab=[round(b["a"] - a["a"], 4), round(b["b"] - a["b"], 4)],
        oklab_swd=round(oklab_swd(g, r), 3),
        micro_ratio=round(safe_div(b["micro"], a["micro"]), 3) if safe_div(b["micro"], a["micro"]) is not None else None,
        fft=fft_metrics(G, R),
    )

    lo_g = to_lab(lin_to_srgb(lowpass(srgb_to_lin(g), 0.04)))
    lo_w = to_lab(lin_to_srgb(lowpass(srgb_to_lin(w), 0.04)))
    lo_de = de2000(lo_g, lo_w)
    T["layout_dE00"] = dict(mean=round(float(lo_de[ok].mean()), 2), p95=round(float(np.percentile(lo_de[ok], 95)), 2))

    if tier != "C":
        px_de = de2000(to_lab(lowpass(g, 0.0015)), to_lab(lowpass(w, 0.0015)))
        itp = delta_e_itp(srgb_to_lin(g), srgb_to_lin(w))
        T["pixel_dE00"] = dict(mean=round(float(px_de[ok].mean()), 2), p95=round(float(np.percentile(px_de[ok], 95)), 2))
        T["pixel_dE_ITP"] = dict(mean=round(float(itp[ok].mean()), 2), p95=round(float(np.percentile(itp[ok], 95)), 2))
        T["gmsd"] = compute_gmsd(g, w, ok)
        T["ssim"] = compute_ssim(g, w, ok)
    else:
        px_de = None
        T["pixel_metrics_suppressed"] = "Tier C (unregistered composition): pixel_dE00, SSIM, GMSD, and aligned edge overlays are intentionally omitted."

    if deep:
        opt = optional_deep_metrics(g, w, tier)
        if opt:
            T["optional_deep"] = opt

    regions = pair.get("regions", [])
    T["regions"] = [measure_region(G, R, reg) for reg in regions]

    # --- Write Visual Evidence Packs ---
    half = lambda im: cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    save = lambda name, im: cv2.imwrite(os.path.join(d, f"{name}.png"), im)
    save_form = lambda name, im: cv2.imwrite(os.path.join(form_dir, f"{name}.png"), im)

    # 0. TELEMETRY-FREE FORM BUNDLE (separate un-shrunk plates — zero telemetry priming!)
    save_form("0a_gold_clean", to_bgr8(G))
    save_form("0b_render_clean", to_bgr8(R))
    if emit_tiles:
        save_form("frame_3x3_render", make_3x3_grid(R, "RENDER"))

    if regions:
        save("0_atlas_boxes", hstack_pad(
            header_tag(half(draw_atlas_boxes(to_bgr8(g), regions, "gold")), "GOLD - ATLAS BOXES (VERIFY PLACEMENT)"),
            header_tag(half(draw_atlas_boxes(to_bgr8(r), regions, "render")), "RENDER - ATLAS BOXES (VERIFY PLACEMENT)"),
        ))

    save("1_side_by_side", hstack_pad(header_tag(to_bgr8(g), "GOLD"), header_tag(to_bgr8(r), "RENDER")))

    # 2. 1-stop Ansel Adams Zone System false-color + legend
    seg_w = max(40, (g.shape[1] + 12) // 11)
    leg = np.hstack([np.full((24, seg_w, 3), c, np.uint8) for c in ZONE_BGR])
    for i in range(11):
        cv2.putText(leg, f"{i - 5:+d}EV", (i * seg_w + 5, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 255, 255), 1, cv2.LINE_AA)
    save("2_zones_1stop", vstack_pad(
        hstack_pad(
            header_tag(half(zone_map(g)), "GOLD - 1-stop Zones (0 = 18% grey)"),
            header_tag(half(zone_map(r)), "RENDER - 1-stop Zones"),
        ),
        leg,
    ))

    # 3. Broadcast Scopes (Waveform + RGB Parade + Vectorscope w/ 123-deg skin line)
    save("3_scopes", vstack_pad(
        hstack_pad(*[header_tag(waveform_bgr(g, c), f"GOLD {'LUMA' if c is None else 'RGB'[c]}") for c in (None, 0, 1, 2)],
                   header_tag(vectorscope_bgr(g), "GOLD VECTORSCOPE (123deg skin)")),
        hstack_pad(*[header_tag(waveform_bgr(r, c), f"RENDER {'LUMA' if c is None else 'RGB'[c]}") for c in (None, 0, 1, 2)],
                   header_tag(vectorscope_bgr(r), "RENDER VECTORSCOPE")),
    ))

    # 4. Tier-aware EV / dE2000 + Quantile Tone Curve
    q_plot = header_tag(quantile_curve_bgr(a["ev_quantiles_5_95"], b["ev_quantiles_5_95"], size=half(g).shape[0]), "QUANTILE TONE CURVE (P5..P95)")
    if tier != "C":
        ev_diff = ev_map(w) - ev_map(g)
        ev_diff[~ok] = 0.0
        save("4_ev_dE_and_tone", hstack_pad(
            header_tag(half(to_bgr8(diverging_rgb(ev_diff, 2.0))), f"TIER {tier} EV DIFF: RED brighter / BLUE darker (+-2EV)"),
            header_tag(half(heatmap_bgr(px_de, 20.0)), f"TIER {tier} PIXEL dE2000 (0..20)"),
            q_plot,
        ))
    else:
        ev_macro = lowpass(ev_map(w), 0.04) - lowpass(ev_map(g), 0.04)
        save("4_macro_layout_and_tone", hstack_pad(
            header_tag(half(to_bgr8(diverging_rgb(ev_macro, 2.0))), "TIER C MACRO 4% EV DIFF (NOT PIXEL-ALIGNED)"),
            header_tag(half(heatmap_bgr(lo_de, 20.0)), "TIER C MACRO 4% LAYOUT dE2000 (0..20)"),
            q_plot,
        ))

    # 5. Tier-aware Structural Edges (overlay ONLY in Tier A/B; side-by-side in Tier C!)
    eg, ew = canny_edges(g), canny_edges(w)
    if tier != "C":
        ov = np.full(g.shape, 0.06, np.float32)
        ov[eg] = (0.0, 1.0, 1.0)
        ov[ew] = (1.0, 0.0, 1.0)
        ov[eg & ew] = (1.0, 1.0, 1.0)
        save("5_edges_overlay", header_tag(to_bgr8(ov), f"TIER {tier} EDGES: CYAN gold / MAGENTA render / WHITE match"))
    else:
        eg_im = np.where(eg[..., None], 240, 18).astype(np.uint8)
        ew_im = np.where(ew[..., None], 240, 18).astype(np.uint8)
        save("5_edges_side_by_side", hstack_pad(
            header_tag(half(np.repeat(eg_im, 3, axis=-1)), "TIER C GOLD EDGES (UNREGISTERED - DO NOT OVERLAY)"),
            header_tag(half(np.repeat(ew_im, 3, axis=-1)), "TIER C RENDER EDGES (COMPARE STRUCTURE SIDE-BY-SIDE)"),
        ))

    # 6. Texture / Fine-Detail Energy + High-pass x3
    hp_g = np.clip(0.5 + 3.0 * (g - cv2.GaussianBlur(g, (0, 0), 2.0)), 0.0, 1.0)
    hp_r = np.clip(0.5 + 3.0 * (r - cv2.GaussianBlur(r, (0, 0), 2.0)), 0.0, 1.0)
    if tier != "C":
        tex_div = np.log2((hp_energy(w) + 0.5) / (hp_energy(g) + 0.5))
        save("6_texture_energy", hstack_pad(
            header_tag(half(to_bgr8(diverging_rgb(tex_div, 2.0))), "FINE-DETAIL RATIO: BLUE smoother / RED busier (+-2 oct)"),
            header_tag(half(to_bgr8(hp_g)), "GOLD high-pass x3"),
            header_tag(half(to_bgr8(hp_r)), "RENDER high-pass x3"),
        ))
    else:
        save("6_texture_energy", hstack_pad(
            header_tag(half(to_bgr8(hp_g)), f"GOLD high-pass x3  (micro={a['micro']})"),
            header_tag(half(to_bgr8(hp_r)), f"RENDER high-pass x3  (micro={b['micro']}, ratio={T['delta']['micro_ratio']})"),
        ))

    # 7. Squint / Visual Hierarchy Strip (Greyscale + 4% Blurred)
    gray_g = np.repeat(luma_display(g)[..., None], 3, axis=-1)
    gray_r = np.repeat(luma_display(r)[..., None], 3, axis=-1)
    blur_g = lin_to_srgb(lowpass(srgb_to_lin(g), 0.04))
    blur_r = lin_to_srgb(lowpass(srgb_to_lin(r), 0.04))
    squint = vstack_pad(
        hstack_pad(header_tag(half(to_bgr8(gray_g)), "GOLD GREYSCALE (VALUE HIERARCHY)"),
                   header_tag(half(to_bgr8(gray_r)), "RENDER GREYSCALE (VALUE HIERARCHY)")),
        hstack_pad(header_tag(half(to_bgr8(blur_g)), "GOLD 4% BLUR (COLOR MASSING)"),
                   header_tag(half(to_bgr8(blur_r)), "RENDER 4% BLUR (COLOR MASSING)")),
    )
    save("7_squint_hierarchy", squint)
    save_form("7_squint_hierarchy", squint)

    # 8. Whole-Object Matched-Scale Crops (BOTH clean form/ + photometric loupe_) + Overlapping Native Tiles
    tiled_regions = []
    for i, reg in enumerate(regions):
        tm = T["regions"][i]
        slug = reg["name"].replace(" ", "_").replace("/", "_")
        g_crop, r_crop, g_wh, r_wh = matched_scale_pair(G, R, reg["gold"], reg["render"], pad_frac=0.06, max_side=720)
        # Telemetry-free clean crop for Lens F
        save_form(f"region_{i:02d}_{slug}", hstack_pad(
            header_tag(g_crop, f"GOLD  {reg['name']}"),
            header_tag(r_crop, f"RENDER  {reg['name']}"),
        ))
        # Photometric loupe for Lens P (whole matched-scale crop — never clips off half the object!)
        save(f"loupe_{i:02d}_{slug}", hstack_pad(
            header_tag(g_crop, f"GOLD matched  {reg['name']} ({g_wh[0]}x{g_wh[1]})"),
            header_tag(r_crop, f"RENDER  dEV {tm['d_ev']:+.2f}(+-{tm['sigma_ev']:.2f}) dE {tm['dE00']:.1f} micro {tm['micro_ratio']}"),
        ))
        # Overlapping native 1:1 tiles when native box exceeds TILE_MAX
        tile_im = make_overlapping_tiles(R, reg["render"], tile_size=TILE_MAX)
        if tile_im is not None:
            save_form(f"tiles_{i:02d}_{slug}", tile_im)
            tiled_regions.append(reg["name"])

    # 9. Hero-Asset Whole-Object & Interface Crops (from --assets assets.json)
    asset_boxes_rendered = []
    interface_crops_rendered = []
    if assets_cfg:
        for asset in assets_cfg.get("assets", []):
            aid = asset["id"]
            smap = (asset.get("shots") or {}).get(sid)
            if smap and smap.get("render_box"):
                rbox = smap["render_box"]
                gbox = smap.get("gold_box")
                asset_boxes_rendered.append(rbox)
                if gbox:
                    gc_im, rc_im, _, _ = matched_scale_pair(G, R, gbox, rbox, pad_frac=0.08, max_side=820)
                    save_form(f"asset_{aid}", hstack_pad(
                        header_tag(gc_im, f"GOLD ASSET: {aid}"),
                        header_tag(rc_im, f"RENDER ASSET: {aid}"),
                    ))
                else:
                    rc_solo = to_bgr8(cut_box(R, rbox, pad_frac=0.08))
                    save_form(f"asset_{aid}", header_tag(rc_solo, f"RENDER ASSET: {aid}"))
                atiles = make_overlapping_tiles(R, rbox, tile_size=TILE_MAX)
                if atiles is not None:
                    save_form(f"asset_tiles_{aid}", atiles)
            for part in asset.get("parts", []):
                ib = (part.get("interface_boxes") or {}).get(sid)
                if ib:
                    # Include generous +20% context around both sides of the seam/join
                    icrop = to_bgr8(cut_box(R, ib, pad_frac=0.20))
                    # Upscale tiny join macros cleanly (nearest/cubic 2x) if <220px for inspection legibility
                    if min(icrop.shape[:2]) < 220:
                        sf = min(3.0, 260.0 / max(min(icrop.shape[:2]), 1))
                        icrop = cv2.resize(icrop, (round(icrop.shape[1] * sf), round(icrop.shape[0] * sf)), interpolation=cv2.INTER_CUBIC)
                    save_form(f"interface_{aid}_{part['id']}", header_tag(icrop, f"JOIN / INTERFACE: {aid}:{part['id']}"))
                    interface_crops_rendered.append(f"{aid}:{part['id']}")

    coverage = dict(
        id=sid,
        atlas_region_count=len(regions),
        atlas_render_coverage_pct=_box_area_coverage([reg["render"] for reg in regions], R.shape[0], R.shape[1]),
        asset_render_coverage_pct=_box_area_coverage(asset_boxes_rendered, R.shape[0], R.shape[1]),
        tiled_oversized_regions=tiled_regions,
        interface_crops=interface_crops_rendered,
        clean_plates=["form/0a_gold_clean.png", "form/0b_render_clean.png"],
        full_frame_3x3_tiles=bool(emit_tiles),
    )
    with open(os.path.join(d, "coverage.json"), "w") as fh:
        json.dump(coverage, fh, indent=2)
    T["coverage"] = coverage

    if pair.get("prev") and os.path.isfile(pair["prev"]):
        P_im = load_rgb(pair["prev"], hdr=hdr)
        p_fit = fit_height(P_im, target_w=g.shape[1])
        T["vs_prev"] = dict(
            prev_oklab_swd=round(oklab_swd(g, p_fit), 3),
            curr_oklab_swd=T["delta"]["oklab_swd"],
            prev_micro_ratio=round(safe_div(flat_micro_rms(P_im), a["micro"]), 3) if safe_div(flat_micro_rms(P_im), a["micro"]) is not None else None,
            curr_micro_ratio=T["delta"]["micro_ratio"],
        )

    T["seconds"] = round(time.time() - t0, 2)
    with open(os.path.join(d, "telemetry.json"), "w") as fh:
        json.dump(T, fh, indent=2)
    return T


def main():
    ap = argparse.ArgumentParser(description="Generate split telemetry-free form/ + quantitative visual fidelity packs.")
    ap.add_argument("pairs", help="Path to pairs.json")
    ap.add_argument("out_dir", help="Output directory for evidence pack")
    ap.add_argument("--assets", help="Optional assets.json for hero-asset whole crops and join/interface macros")
    ap.add_argument("--tiles", action="store_true", help="Also emit full-frame 3x3 native inspection tiles in form/")
    ap.add_argument("--jobs", type=int, default=8, help="Parallel worker processes")
    ap.add_argument("--deep", action="store_true", help="Run optional FLIP/DISTS/LPIPS if installed")
    ap.add_argument("--hdr", action="store_true", help="Enable linear EXR / HDR loading")
    args = ap.parse_args()

    with open(args.pairs) as fh:
        pairs = json.load(fh)["pairs"]
    assets_cfg = None
    if args.assets:
        with open(args.assets) as fh:
            assets_cfg = json.load(fh)
    os.makedirs(args.out_dir, exist_ok=True)

    t0 = time.time()
    jobs = [(p, args.out_dir, args.deep, args.hdr, assets_cfg, args.tiles) for p in pairs]
    if args.jobs <= 1 or len(jobs) == 1:
        results = [process_pair(j) for j in jobs]
    else:
        with Pool(min(args.jobs, len(jobs))) as pool:
            results = pool.map(process_pair, jobs, chunksize=1)

    with open(os.path.join(args.out_dir, "telemetry_all.json"), "w") as fh:
        json.dump(results, fh, indent=2)

    for s in results:
        cov = s.get("coverage", {})
        print(
            f"{s['id']:12s} tier={s['tier']} swd={s['delta']['oklab_swd']:5.2f} "
            f"layout_dE={s['layout_dE00']['mean']:5.2f} micro={str(s['delta']['micro_ratio']):>5s} "
            f"fft={s['delta']['fft']['radial_l1']:.4f} tiled={len(cov.get('tiled_oversized_regions', []))} "
            f"ifaces={len(cov.get('interface_crops', []))} ({s['seconds']}s)"
        )
    print(f"Processed {len(results)} pair(s) in {time.time() - t0:.1f}s -> {args.out_dir}")


if __name__ == "__main__":
    main()
