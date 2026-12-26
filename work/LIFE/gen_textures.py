"""Generate photographic vapor/steam wisps AND subtle Kowloon night rain streaks for LIFE using numpy + PIL.
Produces:
- assets/tex/steam_wisp.png       (512x512 RGBA, soft wispy billowing cloud with 0 alpha at all borders)
- assets/tex/steam_wisp_2.png     (512x512 RGBA, rising curled plume variation)
- assets/tex/hk_rain_streaks.png  (512x1024 RGBA, delicate sparse thin diagonal falling rain streaks)
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)


def _value_noise(grid_n, size, rng):
    """Smooth bicubic/bilinear interpolated 2D value noise array in [0, 1]."""
    g = rng.random((grid_n, grid_n)).astype(np.float32)
    im = Image.fromarray((g * 255.0).astype(np.uint8), mode="L")
    im = im.resize((size, size), resample=Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _fbm(size, rng, octaves=(4, 8, 16, 32, 64), weights=(0.38, 0.28, 0.18, 0.10, 0.06)):
    acc = np.zeros((size, size), dtype=np.float32)
    for n, w in zip(octaves, weights):
        acc += w * _value_noise(n, size, rng)
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    return acc


def _generate_wisp(out_path, seed=101, elongated=False):
    S = 512
    rng = np.random.default_rng(seed)

    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    nx = (xs / (S - 1)) * 2.0 - 1.0
    ny = (ys / (S - 1)) * 2.0 - 1.0

    warp_x = (_fbm(S, rng, (4, 8, 16), (0.5, 0.32, 0.18)) - 0.5) * 0.55
    warp_y = (_fbm(S, rng, (4, 8, 16), (0.5, 0.32, 0.18)) - 0.5) * 0.55
    base_n = _fbm(S, rng, (5, 10, 20, 40, 80), (0.34, 0.28, 0.20, 0.12, 0.06))

    wx = np.clip((xs + warp_x * S * 0.32).astype(np.int32), 0, S - 1)
    wy = np.clip((ys + warp_y * S * 0.32).astype(np.int32), 0, S - 1)
    swirl = base_n[wy, wx]

    fine = _fbm(S, rng, (12, 24, 48), (0.45, 0.35, 0.20))
    tendril = np.clip(0.68 * swirl + 0.32 * fine, 0.0, 1.0)
    tendril = np.clip((tendril - 0.24) / 0.72, 0.0, 1.0) ** 1.35

    if elongated:
        spine_x = 0.12 * np.sin(ny * 3.1 + 0.6)
        width = 0.58 + 0.22 * (-ny)
        r2 = ((nx - spine_x) / np.clip(width, 0.35, 0.95)) ** 2 + (ny / 0.88) ** 2
    else:
        r2 = (nx / 0.84) ** 2 + (ny / 0.84) ** 2

    rad = np.clip(1.0 - r2, 0.0, 1.0)
    rad = rad * rad * (3.0 - 2.0 * rad)
    bx = np.clip(1.0 - np.abs(nx), 0.0, 0.14) / 0.14
    by = np.clip(1.0 - np.abs(ny), 0.0, 0.14) / 0.14
    border = bx * by

    alpha = np.clip(tendril * rad * border * 0.92, 0.0, 1.0)
    rgb = np.zeros((S, S, 4), dtype=np.uint8)
    lum = np.clip(226 + 26 * tendril, 0, 255).astype(np.uint8)
    rgb[..., 0] = lum
    rgb[..., 1] = np.clip(lum.astype(np.int32) + 2, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(lum.astype(np.int32) + 6, 0, 255).astype(np.uint8)
    rgb[..., 3] = (alpha * 255.0).astype(np.uint8)

    Image.fromarray(rgb, mode="RGBA").save(out_path, "PNG")
    print("WROTE", out_path)


def _generate_rain_streaks(out_path, seed=408):
    """Crisp, fine glinting hairline diagonal falling Kowloon night rain streaks (1024x1024 RGBA).
    Every streak tapers sharply at head & tail with specular bright drop-head glints; all borders fade smoothly to 0 alpha."""
    W, H = 1024, 1024
    rng = np.random.default_rng(seed)
    alpha_f = np.zeros((H, W), dtype=np.float32)

    # Stratified jittered grid of ~310 crisp hairline streaks (0.55..1.00 px radius in 1024px)
    gx, gy = 18, 17
    for ix in range(gx):
        for iy in range(gy):
            if rng.random() < 0.16:
                continue  # organic spacing
            cx = 52 + (ix + rng.uniform(0.08, 0.92)) * (W - 104) / gx
            cy = 52 + (iy + rng.uniform(0.08, 0.92)) * (H - 104) / gy
            length = rng.uniform(52.0, 128.0)
            tilt = math.radians(rng.uniform(4.5, 6.4))
            dx = math.sin(tilt) * length * 0.5
            dy = math.cos(tilt) * length * 0.5
            width_px = rng.uniform(0.62, 0.98)
            peak = rng.uniform(0.48, 1.00)

            x0 = max(0, int(min(cx - dx, cx + dx) - 3))
            x1 = min(W - 1, int(max(cx - dx, cx + dx) + 3))
            y0 = max(0, int(min(cy - dy, cy + dy) - 3))
            y1 = min(H - 1, int(max(cy - dy, cy + dy) + 3))
            if x1 <= x0 or y1 <= y0:
                continue

            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32)
            ax, ay = math.sin(tilt), math.cos(tilt)
            rx = xx - cx
            ry = yy - cy
            along = (rx * ax + ry * ay) / (length * 0.5)
            perp = np.abs(rx * ay - ry * ax)

            cross = np.exp(-0.5 * (perp / width_px) ** 2)
            long_env = np.clip(1.0 - along * along, 0.0, 1.0) ** 1.30
            # Crisp glinting drop-head highlight toward bottom of streak
            tip_boost = 0.65 + 0.55 * np.clip(0.5 * (along + 1.0), 0.0, 1.0) ** 1.4
            val = peak * cross * long_env * tip_boost
            alpha_f[y0:y1 + 1, x0:x1 + 1] = np.maximum(alpha_f[y0:y1 + 1, x0:x1 + 1], val)

    # Wide smooth radial/edge vignette to strictly 0 at all 4 edges (zero visible rectangular card!)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs / (W - 1)) * 2.0 - 1.0
    ny = (ys / (H - 1)) * 2.0 - 1.0
    rad = np.clip(1.0 - (nx * nx * 0.94 + ny * ny * 0.94), 0.0, 1.0)
    rad = rad * rad * (3.0 - 2.0 * rad)
    alpha_f = np.clip(alpha_f * rad, 0.0, 1.0)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[..., 0] = 248
    rgba[..., 1] = 250
    rgba[..., 2] = 255
    rgba[..., 3] = (alpha_f * 255.0).astype(np.uint8)

    img = Image.fromarray(rgba, mode="RGBA")
    img.save(out_path, "PNG")
    print("WROTE", out_path)


if __name__ == "__main__":
    _generate_wisp(os.path.join(TEX_DIR, "steam_wisp.png"), seed=101, elongated=False)
    _generate_wisp(os.path.join(TEX_DIR, "steam_wisp_2.png"), seed=209, elongated=True)
    _generate_rain_streaks(os.path.join(TEX_DIR, "hk_rain_streaks.png"), seed=408)
