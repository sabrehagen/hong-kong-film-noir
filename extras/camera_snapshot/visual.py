#!/usr/bin/env python3
"""Zero-Loss Freeze-Frame Pushed Tri-X 1600 B&W Snapshot — Linear EXR Visual Compositor.

Runs under Blender's bundled Python (numpy + OpenImageIO), importing `opus_build/post/grade.py`
read-only so live frames match the exact main-film grade while the optional detective snapshot at
source `f0906` (30.167 s, right after looking down at his boots and tilting up to
`海鮮酒家 / JENEY LOBSTER SEAFOOD`) is developed directly in linear HDR light:

Timeline mapping (default: +22 inserted freeze frames -> 1,822 total frames / 60.733 s @ 30 fps):
  - Source f0001..f0905 -> Output f0001..f0905 (905 frames, live full-colour cinema grade)
  - Frozen source f0906 -> Output f0906..f0928 (23 frames total = +22 inserted frames):
      * Output f0906..f0908 (3 frames, 0.10 s): full-frame depth-weighted 5600K xenon strobe burst
      * Output f0909..f0928 (20 frames, 0.67 s): frozen Pushed Tri-X 1600 B&W silver-gelatin still
  - Source f0907..f0928 -> Output f0929..f0950 (22 frames, 0.73 s):
      * Direct memory dissolve from frozen Tri-X 1600 B&W back into live full-colour footage on
        the same settled neon-canyon composition (zero misaligned double-vision)
  - Source f0929..f1800 -> Output f0951..f1822 (872 frames, 100% live colour):
      * Entire downward tilt to the street, WING ON DISPENSARY, KAM WAH CAFE, umbrellas, and red
        Hong Kong taxi plays completely intact — zero frames lost.

Zero edits to `opus_build/` — completely separate from the main 60.0 s (1,800-frame) pipeline.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
OPUS_BUILD = REPO / "opus_build"
if str(OPUS_BUILD) not in sys.path:
    sys.path.insert(0, str(OPUS_BUILD))

import OpenImageIO as oiio  # noqa: E402
from post import grade  # noqa: E402

LUM = grade.LUM


@dataclass(frozen=True)
class FreezeTriX1600Spec:
    """Parameters for the Zero-Loss Freeze-Frame Pushed Tri-X 1600 B&W snapshot."""

    snap_frame: int = 906          # Source frame captured & frozen (30.167 s)
    flash_frames: int = 3          # Output f0906..f0908 (0.10 s xenon strobe burst on frozen f0906)
    hold_frames: int = 20          # Output f0909..f0928 (0.67 s frozen Pushed Tri-X 1600 B&W hold)
    dissolve_frames: int = 22      # Output f0929..f0950 = Source f0907..f0928 (0.73 s colour return)
    grain_strength: float = 0.048  # Base grain amplitude (scaled 1.20x for pushed Tri-X 1600 B&W)
    flash_strength: float = 1.0    # Depth-weighted 5600K xenon strobe intensity
    memory_softness: float = 1.4   # Subtle optical breath as frozen B&W dissolves into live colour
    grain_seed: int = 19940906     # Fixed emulsion seed so silver grain stays locked inside the print

    def __post_init__(self):
        if self.snap_frame < 1:
            raise ValueError(f"snap_frame must be >= 1, got {self.snap_frame}")
        if self.flash_frames < 1:
            raise ValueError(f"flash_frames must be >= 1, got {self.flash_frames}")
        if self.hold_frames < 0:
            raise ValueError(f"hold_frames must be >= 0, got {self.hold_frames}")
        if self.dissolve_frames < 0:
            raise ValueError(f"dissolve_frames must be >= 0, got {self.dissolve_frames}")

    @property
    def inserted_frames(self) -> int:
        """Net timeline extension: source f0906 expands from 1 frame to flash+hold frames (+22)."""
        return (self.flash_frames + self.hold_frames) - 1

    @property
    def hold_start_out(self) -> int:
        return self.snap_frame + self.flash_frames

    @property
    def resume_out(self) -> int:
        return self.snap_frame + self.flash_frames + self.hold_frames

    @property
    def dissolve_end_out(self) -> int:
        return self.resume_out + self.dissolve_frames - 1

    def map_output_frame(self, out_f: int) -> tuple[str, int, int]:
        """Classify an output frame index.

        Returns `(phase, src_f, phase_index)`:
          - `("live_pre", src_f, 0)`       for `out_f < snap_frame`
          - `("flash", snap_frame, idx)`   for `snap_frame <= out_f < hold_start_out`
          - `("hold", snap_frame, idx)`    for `hold_start_out <= out_f < resume_out`
          - `("dissolve", src_f, idx)`     for `resume_out <= out_f <= dissolve_end_out`
          - `("live_post", src_f, 0)`      for `out_f > dissolve_end_out`
        """
        if out_f < self.snap_frame:
            return ("live_pre", out_f, 0)
        if out_f < self.hold_start_out:
            return ("flash", self.snap_frame, out_f - self.snap_frame)
        if out_f < self.resume_out:
            return ("hold", self.snap_frame, out_f - self.hold_start_out)
        src_f = out_f - self.inserted_frames
        if self.dissolve_frames > 0 and out_f <= self.dissolve_end_out:
            return ("dissolve", src_f, out_f - self.resume_out)
        return ("live_post", src_f, 0)


def smootherstep(t: float) -> float:
    t = float(np.clip(t, 0.0, 1.0))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def flash_weights(n_frames: int) -> list[float]:
    """Crisp xenon strobe peak on frame 0 decaying exponentially to 0."""
    if n_frames <= 1:
        return [1.0]
    base = [1.00, 0.48, 0.16, 0.03]
    if n_frames <= len(base):
        return base[:n_frames]
    return [float(np.exp(-1.15 * i)) for i in range(n_frames)]


def depth_flash_mask(z: np.ndarray, u: float) -> tuple[np.ndarray, np.ndarray]:
    """Physical strobe falloff masks from the Cycles Depth.Z pass (metres).

    Returns:
      rain_kick: intense xenon glints on near raindrops (1..6.5 m) right in front of the lens.
      scene_fill: inverse-square strobe illumination across foreground signs/facades (5..18 m),
                  falling gently toward zero in the deep alley and sky (>30 m).
    """
    z_clean = np.where(np.isfinite(z) & (z > 0.1), np.minimum(z, 400.0), 400.0).astype(np.float32)
    rain_kick = np.exp(-np.maximum(z_clean - 1.2, 0.0) / 3.0).astype(np.float32)
    rain_kick = np.where(z_clean < 6.5, rain_kick, 0.0)[..., None]

    # Median-filter depth for broad architectural flash bounce so rain holes don't punch dark dots
    b = oiio.ImageBuf(np.ascontiguousarray(z_clean[..., None], np.float32))
    m = max(5, int(7 * u) | 1)
    z_med = oiio.ImageBufAlgo.median_filter(b, m, m).get_pixels(oiio.FLOAT).reshape(z.shape)
    scene_fill = (1.0 / (1.0 + (np.maximum(z_med - 5.0, 0.0) / 9.5) ** 2)).astype(np.float32)[..., None]
    scene_fill = grade.blur(np.repeat(scene_fill, 3, 2), 2.5 * u)[..., :1]
    return rain_kick, scene_fill


def add_35mm_grain(
    s: np.ndarray,
    u: float,
    strength: float,
    seed: int,
    monochrome: bool = True,
) -> np.ndarray:
    """Multi-scale pushed 35mm silver-halide film grain locked to a fixed emulsion seed.

    Peaks organically in shadows and lower midtones (H&D density response), tapers in dense
    blacks (no grey digital noise floor) and bright specular neon cores.
    """
    h, w, _ = s.shape
    rng = np.random.default_rng(seed)
    n_luma = rng.standard_normal((h, w, 1), np.float32)
    if monochrome:
        n_raw = np.repeat(n_luma, 3, axis=2)
    else:
        n_dye = rng.standard_normal((h, w, 3), np.float32)
        n_raw = 0.84 * n_luma + 0.34 * n_dye

    u_eff = max(u, 0.65)
    coarse = grade.blur(n_raw, 1.30 * u_eff)
    coarse = coarse / max(float(coarse.std()), 1e-6)
    med = grade.blur(n_raw, 0.58 * u_eff)
    med = med / max(float(med.std()), 1e-6)
    fine = n_raw / max(float(n_raw.std()), 1e-6)

    g = 0.44 * coarse + 0.38 * med + 0.18 * fine
    g = g / max(float(g.std()), 1e-6)

    L = (s @ LUM)[..., None]
    toe = np.clip(L / 0.06, 0.0, 1.0)
    hd_weight = (
        (0.18 + 0.92 * np.exp(-((L - 0.28) / 0.24) ** 2))
        * (0.28 + 0.72 * toe)
        * (1.0 - 0.55 * np.clip((L - 0.72) / 0.28, 0.0, 1.0))
    )
    return np.clip(s + g * strength * hd_weight, 0.0, 1.0)


def develop_trix1600_still(
    rgb: np.ndarray,
    z: np.ndarray,
    ev: float,
    soft: float,
    warm: float,
    punch: float,
    spec: FreezeTriX1600Spec,
    flash_w: float = 0.0,
) -> np.ndarray:
    """Develop a linear HDR Cycles EXR into the Pushed Tri-X 1600 B&W silver-gelatin photograph.

    When `flash_w > 0`, applies depth-weighted 5600K xenon strobe bounce, raindrop specular pop,
    and optical emulsion highlight flare before panchromatic Tri-X development.
    """
    del soft  # kept in signature to mirror grade.timing(f) unpack
    h, w, _ = rgb.shape
    u = w / 1440.0
    rain_kick, scene_fill = depth_flash_mask(z, u)

    # 1. Base linear exposure matching the scene's metered timeline EV
    x = np.minimum(rgb * (2.0 ** ev), 32.0) * np.array(
        (1.0 + 0.070 * warm, 1.0 - 0.072 * warm, 1.0 - 0.135 * warm), np.float32
    )

    # 2. Physical xenon strobe illumination (5600K daylight balance)
    xenon = np.array((0.93, 0.98, 1.09), np.float32)
    residual = 0.18 * spec.flash_strength
    strobe_mult = (
        1.0
        + (0.28 * residual + 3.25 * flash_w * spec.flash_strength)
        * (0.22 + 0.78 * scene_fill)
        * xenon
    )
    luma_lin = np.maximum(x @ LUM, 0.0)[..., None]
    rain_sparkle = (
        (0.045 * residual + 0.85 * flash_w * spec.flash_strength)
        * rain_kick
        * (0.40 + 2.2 * luma_lin)
        * xenon
    )
    veil_bounce = (
        (0.005 * residual + 0.032 * flash_w * spec.flash_strength)
        * (0.15 + 0.85 * scene_fill)
        * xenon
    )
    x = x * strobe_mult + rain_sparkle + veil_bounce

    # 3. Aerial scatter + enhanced 35mm pushed-film halation
    x = grade.aerial(x, z, u)
    still_rings = (
        (2.8, (0.046, 0.021, 0.018)),
        (11.0, (0.017, 0.0088, 0.0072)),
        (68.0, (0.014, 0.0088, 0.0064)),
    )
    x = grade.halation(x, u, rings=still_rings)

    if flash_w > 0.01:
        flare_amt = flash_w * spec.flash_strength
        bloom_tight = grade.blur(np.maximum(x - 0.50, 0.0), 12.0 * u)
        bloom_wide = grade.blur(np.maximum(x - 0.35, 0.0), 46.0 * u)
        x = x + flare_amt * (0.44 * bloom_tight + 0.16 * bloom_wide) * xenon
        x = x * (1.0 + 0.85 * flare_amt) + 0.018 * flare_amt * xenon

    # 4. Panchromatic Kodak Tri-X 400 -> 1600 pushed silver-gelatin B&W development
    l = (x @ LUM)[..., None]
    t = l / (l + 0.10)
    x = x * (
        np.array((0.86, 1.00, 1.29), np.float32) * (1.0 - t)
        + np.array((0.99, 1.00, 1.10), np.float32) * t
    )

    mono = (0.35 * x[..., 0] + 0.52 * x[..., 1] + 0.13 * x[..., 2])[..., None]
    y = grade.curve(mono * 1.12)
    s = np.clip(y, 0.0, 1.0) ** (1.0 / 2.2)
    # Selenium-toned silver-gelatin print: deep charcoal blacks, luminous ivory-silver highlights
    s = 0.016 + s * (1.0 - 0.016)
    s = s * (s + 0.022) / (s + 0.098)
    q = np.clip(s, 1e-4, 1.0)
    k_ = 2.0 * q - 0.56
    s = np.clip(
        s * np.clip(1.0 + (punch + 0.34) * (1.0 - q) * np.where(k_ < 0, 0.50 * k_, k_), 0.2, 2.0),
        0.0,
        1.0,
    )
    tone_hi = np.array((1.035, 1.005, 0.945), np.float32)
    tone_lo = np.array((0.955, 0.975, 1.015), np.float32)
    s = np.clip(s * (tone_lo * (1.0 - s) + tone_hi * s), 0.0, 1.0)

    # 5. Crisp photographic micro-acutance (35mm prime lens bite on neon & rain streaks)
    fine = 0.16 * (s - grade.blur(s, 0.85 * u))
    s = np.clip(s + 0.28 * (s - grade.blur(s, 20.0 * u)) * (1.0 - np.abs(2.0 * s - 1.0)) + fine, 0.0, 1.0)

    # 6. Authentic 35mm optical lens vignette + subtle perimeter gate falloff (full-frame, zero borders)
    yy, xx = np.mgrid[0:h, 0:w]
    nx = xx / w - 0.5
    ny = (yy / h - 0.5) * (h / w)
    r2 = (nx ** 2 + ny ** 2) / 0.30
    vign = 1.0 - 0.26 * np.clip(r2, 0.0, 1.5)
    ex = np.minimum(xx, w - 1 - xx) / max(w * 0.012, 1.0)
    ey = np.minimum(yy, h - 1 - yy) / max(h * 0.016, 1.0)
    gate = 0.82 + 0.18 * np.clip(np.minimum(ex, ey), 0.0, 1.0)
    s = np.clip(s * (vign * gate)[..., None], 0.0, 1.0)

    # 7. Frozen pushed Tri-X 1600 monochrome silver-halide grain (1.20x B&W grain weight)
    s = add_35mm_grain(s, u, spec.grain_strength * 1.20, spec.grain_seed, monochrome=True)
    return np.clip(s, 0.0, 1.0).astype(np.float32)


def memory_dissolve(
    bw_still: np.ndarray,
    live: np.ndarray,
    frac_gone: float,
    u: float,
    spec: FreezeTriX1600Spec,
) -> np.ndarray:
    """Smooth photographic dissolve from frozen Pushed Tri-X 1600 B&W straight back into live colour."""
    t = smootherstep(frac_gone)
    if t <= 1e-5:
        return bw_still
    if t >= 1.0 - 1e-5:
        return live
    sigma = spec.memory_softness * (t ** 1.15) * max(u, 0.65)
    ghost = grade.blur(bw_still, sigma) if sigma > 0.35 else bw_still
    alpha_snap = 1.0 - t
    lin_mix = ghost * alpha_snap + live * t
    mem_kiss = 0.10 * (4.0 * t * (1.0 - t))
    screen_mix = 1.0 - (1.0 - ghost * alpha_snap) * (1.0 - live * t)
    return np.clip(lin_mix * (1.0 - mem_kiss) + screen_mix * mem_kiss, 0.0, 1.0).astype(np.float32)


def load_exposure_curve(exp_json_path: str | Path) -> Callable[[int], float]:
    d = json.loads(Path(exp_json_path).read_text())
    frames = np.array(d["frames"], float)
    lm = np.array(d["log_mean"], float)

    def ev_at(frame: int) -> float:
        return grade.meter_ev(float(2.0 ** np.interp(frame, frames, np.log2(lm)))) + grade.timing(frame)[0]

    return ev_at


def render_still_study(
    exr_path: str | Path,
    out_dir: str | Path,
    spec: FreezeTriX1600Spec | None = None,
    exp_json: str | Path | None = None,
) -> dict[str, str]:
    """Render full-resolution inspection stills (live, xenon flash peak, Tri-X 1600 B&W, 1:1 grain crop)."""
    spec = spec or FreezeTriX1600Spec()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rgb, z = grade.read(str(exr_path))
    if z is None:
        raise IOError(f"{exr_path}: missing Depth.Z pass required for depth-weighted xenon flash")
    ev_fn = load_exposure_curve(exp_json) if exp_json else grade.timeline_ev
    f = spec.snap_frame
    ev = ev_fn(f)
    _, soft, warm = grade.timing(f)
    punch = grade.print_punch(f)

    live, _ = grade.grade(rgb, f, ev, 0.0, soft, warm, z=z, punch=punch)
    flash_peak = develop_trix1600_still(rgb, z, ev, soft, warm, punch, spec, flash_w=1.0)
    bw_still = develop_trix1600_still(rgb, z, ev, soft, warm, punch, spec, flash_w=0.0)
    u = bw_still.shape[1] / 1440.0
    mid_dissolve = memory_dissolve(bw_still, live, 0.50, u, spec)

    paths = {
        "live": str(out_dir / f"study_01_live_f{f:04d}.jpg"),
        "flash_peak": str(out_dir / f"study_02_flash_peak_f{f:04d}.jpg"),
        "trix1600_bw": str(out_dir / f"study_03_trix1600_bw_f{f:04d}.jpg"),
        "dissolve_mid": str(out_dir / f"study_04_dissolve_mid_f{f:04d}.jpg"),
        "crop_1to1": str(out_dir / "study_05_1to1_live_flash_trix1600.jpg"),
    }
    grade.write(paths["live"], live, q=95)
    grade.write(paths["flash_peak"], flash_peak, q=95)
    grade.write(paths["trix1600_bw"], bw_still, q=95)
    grade.write(paths["dissolve_mid"], mid_dissolve, q=95)

    h, w, _ = live.shape
    y0, x0 = int(h * 0.50), int(w * 0.48)
    ch, cw = min(540, h - y0), min(540, (w - x0))
    crop_strip = np.concatenate(
        [
            live[y0 : y0 + ch, x0 : x0 + cw],
            flash_peak[y0 : y0 + ch, x0 : x0 + cw],
            bw_still[y0 : y0 + ch, x0 : x0 + cw],
        ],
        axis=1,
    )
    grade.write(paths["crop_1to1"], crop_strip, q=96)
    print(f"[snapshot-still] Wrote Tri-X 1600 study stills to {out_dir}")
    return paths


def render_sequence(
    exr_dir: str | Path,
    out_frames_dir: str | Path,
    src_start: int = 1,
    src_end: int = 1800,
    spec: FreezeTriX1600Spec | None = None,
    exp_json: str | Path | None = None,
    workers: int = 16,
    jpeg_quality: int = 95,
) -> dict[str, int | float | str]:
    """Render time-frozen sequence mapping source [src_start..src_end] -> output [src_start..src_end + ins]."""
    spec = spec or FreezeTriX1600Spec()
    if not (src_start <= spec.snap_frame <= src_end):
        raise ValueError(
            f"snap_frame={spec.snap_frame} must lie inside source range [{src_start}..{src_end}]"
        )

    exr_dir = Path(exr_dir)
    out_frames_dir = Path(out_frames_dir)
    out_frames_dir.mkdir(parents=True, exist_ok=True)
    ev_fn = load_exposure_curve(exp_json) if exp_json else grade.timeline_ev

    snap_exr = exr_dir / f"f{spec.snap_frame:04d}.exr"
    if not snap_exr.exists():
        raise FileNotFoundError(f"Missing snapshot EXR: {snap_exr}")

    s_rgb, s_z = grade.read(str(snap_exr))
    if s_z is None:
        raise IOError(f"{snap_exr}: missing Depth.Z pass required for depth-weighted xenon flash")
    s_ev = ev_fn(spec.snap_frame)
    _, s_soft, s_warm = grade.timing(spec.snap_frame)
    s_punch = grade.print_punch(spec.snap_frame)

    fw = flash_weights(spec.flash_frames)
    flash_imgs = [
        develop_trix1600_still(s_rgb, s_z, s_ev, s_soft, s_warm, s_punch, spec, flash_w=w)
        for w in fw
    ]
    bw_still = develop_trix1600_still(s_rgb, s_z, s_ev, s_soft, s_warm, s_punch, spec, flash_w=0.0)
    u = bw_still.shape[1] / 1440.0

    ins = spec.inserted_frames
    out_end = src_end + ins
    t0 = time.time()

    def process_out_frame(out_f: int) -> int:
        out_p = str(out_frames_dir / f"f{out_f:04d}.jpg")
        phase, src_f, idx = spec.map_output_frame(out_f)

        if phase == "flash":
            grade.write(out_p, flash_imgs[idx], q=jpeg_quality)
            return out_f
        if phase == "hold":
            grade.write(out_p, bw_still, q=jpeg_quality)
            return out_f

        rgb, z = grade.read(str(exr_dir / f"f{src_f:04d}.exr"))
        live, _ = grade.grade(
            rgb,
            src_f,
            ev_fn(src_f),
            grade.blink_at(src_f),
            *grade.timing(src_f)[1:],
            z=z,
            punch=grade.print_punch(src_f),
        )
        if phase == "dissolve":
            frac = (idx + 1) / (spec.dissolve_frames + 1)
            img = memory_dissolve(bw_still, live, frac, u, spec)
            grade.write(out_p, img, q=jpeg_quality)
            return out_f

        grade.write(out_p, live, q=jpeg_quality)
        return out_f

    oiio.attribute("threads", 2)
    oiio.attribute("exr_threads", 2)
    out_frames = list(range(src_start, out_end + 1))
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(process_out_frame, out_frames))

    elapsed = time.time() - t0
    print(
        f"[snapshot-visual] Rendered {len(out_frames)} output frames "
        f"(src {src_start}..{src_end} + {ins} freeze frames -> out {src_start}..{out_end}, "
        f"Pushed Tri-X 1600 B&W, zero lost frames) to {out_frames_dir} in {elapsed:.1f}s"
    )
    return {
        "src_start": src_start,
        "src_end": src_end,
        "out_start": src_start,
        "out_end": out_end,
        "out_count": len(out_frames),
        "inserted_frames": ins,
        "elapsed_s": round(elapsed, 2),
        "out_dir": str(out_frames_dir),
    }


def main():
    ap = argparse.ArgumentParser(
        description="Zero-Loss Freeze-Frame Pushed Tri-X 1600 B&W Snapshot linear EXR compositor"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_still = sub.add_parser("still", help="Render full-res Tri-X 1600 B&W inspection stills from one f0906.exr")
    p_still.add_argument("--exr", required=True, help="Path to f0906.exr")
    p_still.add_argument("--out-dir", required=True, help="Output directory for study JPEGs")
    p_still.add_argument("--exposure", default=None, help="Optional exposure.json (defaults to opus_build/post/exposure.json)")
    p_still.add_argument("--snap-frame", type=int, default=906)

    p_seq = sub.add_parser("sequence", help="Render time-frozen EXR sequence with Pushed Tri-X 1600 B&W snapshot")
    p_seq.add_argument("--exr-dir", required=True, help="Directory of linear EXRs (f0001.exr..f1800.exr)")
    p_seq.add_argument("--out-dir", required=True, help="Output directory for graded JPEGs")
    p_seq.add_argument("--src-start", type=int, default=1)
    p_seq.add_argument("--src-end", type=int, default=1800)
    p_seq.add_argument("--exposure", default=None, help="Optional exposure.json (defaults to opus_build/post/exposure.json)")
    p_seq.add_argument("--snap-frame", type=int, default=906)
    p_seq.add_argument("--flash-frames", type=int, default=3)
    p_seq.add_argument("--hold-frames", type=int, default=20)
    p_seq.add_argument("--dissolve-frames", type=int, default=22)
    p_seq.add_argument("--grain", type=float, default=0.048)
    p_seq.add_argument("--flash-strength", type=float, default=1.0)
    p_seq.add_argument("--workers", type=int, default=16)

    args = ap.parse_args()
    if args.cmd == "still":
        spec = FreezeTriX1600Spec(snap_frame=args.snap_frame)
        render_still_study(args.exr, args.out_dir, spec=spec, exp_json=args.exposure)
    else:
        spec = FreezeTriX1600Spec(
            snap_frame=args.snap_frame,
            flash_frames=args.flash_frames,
            hold_frames=args.hold_frames,
            dissolve_frames=args.dissolve_frames,
            grain_strength=args.grain,
            flash_strength=args.flash_strength,
        )
        render_sequence(
            args.exr_dir,
            args.out_dir,
            src_start=args.src_start,
            src_end=args.src_end,
            spec=spec,
            exp_json=args.exposure,
            workers=args.workers,
        )


if __name__ == "__main__":
    main()
