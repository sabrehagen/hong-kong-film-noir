"""THE NIGHT EYE — Post-processing pipeline for Night Apartment to Neon City POV.
Transforms scene-linear Rec.709 half-float EXRs into candid, dark-adapted human night vision / 35mm night footage:
- Physically motivated CIE disability glare & rich neon halation around emissive neon tubes & warm streetlamps
- Smooth dark-adapted exposure & local tone compression (keeps warm dim apartment readable while preserving glowing neon saturation!)
- Subtle peripheral softening away from gaze, lateral chromatic micro-fringing, realistic blinking eyelids, and fine low-light film grain.
"""
import math, functools, json
from pathlib import Path
import numpy as np, cv2, scipy.fft as sfft

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

P = dict(
    glare=0.32, glare_warm=(1.00, 1.00, 1.00),
    bloom_thresh=2.3, bloom_strength=0.055,
    halation_thresh=1.8, halation_strength=0.015,
    halation_core_tint=(1.12, 0.98, 0.84), halation_air_tint=(1.00, 1.00, 1.00),
    vignette=0.115, fringe=0.00022,
    blur0=18.0, blur1=48.0, blur=1.12,
    la_hi=0.61, la_lo=0.413, la_a=1.28, la_b=-1.78,
    n=1.135, mid=0.446, black=0.002, white=0.982,
    inset=0.038, sat=1.075, warm=(0.990, 1.000, 1.025), hi_prot=0.35, hue_mix=0.70,
    colour_adapt=0.42,                             # Partial white-balance adaptation indoors so warm amber stays genuinely cozy
    sharp=0.14, detail=0.36, noise=0.0074, chroma=0.30, lid_k=0.22,
)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@functools.lru_cache(1)
def illuminant_curve():
    """Per-frame R/B gains from the light rig, interpolated in exposure stops.

    This is independent of render order and uses the same clock as adapt.py.
    Ease between practicals with zero slope at each transition. Older light
    rigs and standalone stills retain the original neutral response.
    """
    path = Path(__file__).resolve().parents[1] / "core" / "luminance.json"
    if not path.is_file():
        return None
    with path.open() as fp:
        rig = json.load(fp)
    knots = rig.get("white_balance_ev")
    if not knots:
        return None
    f, red, blue = np.asarray(knots, dtype=np.float32).T
    timeline = np.arange(1, rig["frame_count"] + 1)
    i = np.clip(np.searchsorted(f, timeline) - 1, 0, len(f) - 2)
    t = ss(f[i], f[i+1], timeline)
    def gain(stops):
        return np.exp2(stops[i] + t * (stops[i+1] - stops[i]))
    return np.column_stack((gain(red), np.ones_like(t), gain(blue))).astype(np.float32)


def lum(a):
    return cv2.transform(a, LUMA.reshape(1, 3))


def gb(a, s):
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE) if s > 0.05 else a


def focal(w, hfov):
    return w / 2.0 / math.tan(math.radians(hfov / 2.0))


@functools.lru_cache(8)
def grid(w, h, hfov):
    f = focal(w, hfov)
    x, y = np.meshgrid(
        (np.arange(w, dtype=np.float32) + 0.5 - w / 2.0) / f,
        -(np.arange(h, dtype=np.float32) + 0.5 - h / 2.0) / f,
    )
    n = 1.0 / np.sqrt(x * x + y * y + 1.0)
    return x * n, y * n, n


def cie(t):
    return 10.0 / t ** 3 + 5.0 / t ** 2 + 0.05 / t


@functools.lru_cache(4)
def glare_fft(w, h, hfov, pw, ph):
    f = focal(w, hfov)
    y, x = np.meshgrid(np.fft.fftfreq(ph, 1 / ph), np.fft.fftfreq(pw, 1 / pw), indexing="ij")
    r = np.degrees(np.arctan(np.hypot(x, y) / f))
    px = math.degrees(1.0 / f)
    k = cie(np.maximum(r, px * 0.8)) / f ** 2 * (0.18 + 0.82 * ss(0.4, 2.8, r))
    k[0, 0] = 0.0
    k *= 1.0 - ss(36.0, 58.0, r)
    return sfft.rfft2(k.astype(np.float32), workers=4), float(k.sum())


def scatter(img, hfov, strength):
    h, w = img.shape[:2]
    q = max(1, round(w / 480))
    s = cv2.resize(img, (w // q, h // q), interpolation=cv2.INTER_AREA)
    lh, lw = s.shape[:2]
    m = lw // 4
    s = cv2.copyMakeBorder(s, m, m, m, m, cv2.BORDER_REFLECT)
    ph, pw = sfft.next_fast_len(s.shape[0] + m, True), sfft.next_fast_len(s.shape[1] + m, True)
    F, tot = glare_fft(lw, lh, hfov, pw, ph)
    out = np.empty((lh, lw, 3), np.float32)
    for c in range(3):
        out[:, :, c] = sfft.irfft2(sfft.rfft2(s[:, :, c], (ph, pw), workers=4) * F, (ph, pw), workers=4)[m:m + lh, m:m + lw]
    return cv2.resize(out * strength * np.float32(P["glare_warm"]), (w, h), interpolation=cv2.INTER_CUBIC), tot * strength


def neon_halation(img):
    """Multi-scale photographic bloom + physically grounded multi-radius optical wet-air halation
    (1.2-1.8% warm red/green/amber soft glow around bright emissive peaks > 1.8 linear)."""
    h, w = img.shape[:2]
    halo = np.zeros_like(img)

    # 1. Crisp multi-scale emissive neon bloom (> 2.3 linear)
    bright = np.minimum(np.maximum(img - P["bloom_thresh"], 0.0), 32.0)
    if float(bright.max()) >= 1e-4:
        s1 = cv2.resize(bright, (max(4, w // 4), max(4, h // 4)), interpolation=cv2.INTER_AREA)
        b1 = gb(s1, max(1.2, w / 615.0))
        b2 = gb(s1, max(3.6, w / 212.0))
        s2 = cv2.resize(s1, (max(4, w // 12), max(4, h // 12)), interpolation=cv2.INTER_AREA)
        b3 = gb(s2, max(2.8, w / 368.0))
        halo += (
            0.69 * cv2.resize(b1, (w, h), interpolation=cv2.INTER_CUBIC)
            + 0.23 * cv2.resize(b2, (w, h), interpolation=cv2.INTER_CUBIC)
            + 0.08 * cv2.resize(b3, (w, h), interpolation=cv2.INTER_CUBIC)
        ) * P["bloom_strength"]

    # 2. Multi-radius optical wet-air & 35mm emulsion halation around peaks > 1.8 linear (1.6% energy)
    peak = np.minimum(np.maximum(img - P["halation_thresh"], 0.0), 24.0)
    if float(peak.max()) >= 1e-4:
        q1 = cv2.resize(peak, (max(4, w // 4), max(4, h // 4)), interpolation=cv2.INTER_AREA)
        h_tight = gb(q1, max(1.8, w / 340.0))
        h_mid = gb(q1, max(4.8, w / 135.0))
        q2 = cv2.resize(q1, (max(4, w // 12), max(4, h // 12)), interpolation=cv2.INTER_AREA)
        h_wide = gb(q2, max(4.2, w / 185.0))
        core_tint = np.float32(P["halation_core_tint"]).reshape(1, 1, 3)
        air_tint = np.float32(P["halation_air_tint"]).reshape(1, 1, 3)
        wet_halo = (
            0.46 * cv2.resize(h_tight, (w, h), interpolation=cv2.INTER_CUBIC) * core_tint
            + 0.34 * cv2.resize(h_mid, (w, h), interpolation=cv2.INTER_CUBIC) * (0.5 * core_tint + 0.5 * air_tint)
            + 0.20 * cv2.resize(h_wide, (w, h), interpolation=cv2.INTER_CUBIC) * air_tint
        )
        halo += wet_halo * P["halation_strength"]

    return halo


def guided_base(l, r=0.075, eps=0.60):
    h0, w0 = l.shape
    q = max(1, round(w0 / 480))
    s = cv2.resize(l, (w0 // q, h0 // q), interpolation=cv2.INTER_AREA)
    k = max(3, int(r * s.shape[1]) | 1)
    B = lambda a: cv2.blur(cv2.blur(a, (k, k), borderType=cv2.BORDER_REFLECT), (k, k), borderType=cv2.BORDER_REFLECT)
    m = B(s)
    v = B(s * s) - m * m
    a = v / (v + eps)
    b = m - a * m
    a, b = B(a), B(b)
    return cv2.resize(a, (w0, h0), interpolation=cv2.INTER_LINEAR) * l + cv2.resize(b, (w0, h0), interpolation=cv2.INTER_LINEAR)


def soft_knee(x, a, s, k=0.85):
    return x - (1.0 - s) * k * np.logaddexp(0.0, (x - a) / k)


def local_adapt(v, over=0.0):
    l = np.log2(np.maximum(lum(v), 1e-5) / 0.18)
    l = np.clip(l, -11.0, 8.0)
    b = guided_base(l)
    r = 1.0 - 0.55 * float(np.clip(over / 2.2, 0.0, 1.0))
    hi = 1.0 - (1.0 - P["la_hi"]) * r
    lo = P["la_lo"]
    c = soft_knee(b, P["la_a"], hi)
    c = -soft_knee(-c, -P["la_b"], lo)
    return np.exp2(c - b).astype(np.float32)[:, :, None], b


def tone(v, desat=0.0, balance=None):
    """Naka-Rushton response with neutral 35mm documentary balance (highlight-safe so white pharmacy signs stay crisp white!)
    and neon-safe chroma retention (bright neon cores desaturate gracefully to white while halos stay vivid!)."""
    d = P["inset"]
    M = (1.0 - d) * np.eye(3, dtype=np.float32) + d * np.float32([[0.33, 0.50, 0.17]] * 3)
    # Ease the small slate correction out of bright lightbox cores.
    w_vec = np.float32(P["warm"])
    if balance is not None:
        w_vec = w_vec * balance
    l_raw = lum(v)
    hi_prot = (P["hi_prot"] * ss(0.95, 2.8, l_raw))[:, :, None]
    w_eff = w_vec * (1.0 - hi_prot) + hi_prot
    a = cv2.transform(v * w_eff, M)
    n = P["n"]
    s = 0.18 * ((1.0 - P["mid"]) / P["mid"]) ** (1.0 / n)
    R = lambda x: 1.0 / (1.0 + cv2.pow(s / np.maximum(x, 1e-6), n))
    y = R(a)
    L = lum(a)
    yl = R(L)
    k = np.maximum(a / np.maximum(L, 1e-6)[:, :, None], 0.0)
    e = yl[:, :, None] * cv2.pow(k, 0.52)
    w = P["hue_mix"] * (1.0 - ss(0.75, 0.97, yl))[:, :, None]
    y = y * (1.0 - w) + e * w
    y = (y - P["black"]) / (P["white"] - P["black"])
    g = lum(y.astype(np.float32))[:, :, None]
    S = P["sat"] * (1.0 - 0.45 * desat) * (1.0 - 0.22 * ss(0.84, 1.0, g))
    c = (y - g) * S
    return np.clip(g + c, 0.0, 1.0).astype(np.float32)


def lids(w, h, hfov, b):
    if b <= 0.002:
        return None
    X, Y, Z = grid(w, h, hfov)
    el = np.degrees(np.arcsin(Y))
    az = np.degrees(np.arctan2(X, Z))
    up = 43.0 - 60.0 * b - 0.0085 * (az - 4.0) ** 2 * (0.55 + 0.45 * b)
    lo = -44.0 + 27.0 * b + 0.006 * (az + 3.0) ** 2
    e = up - el
    T = 1.0 / (1.0 + np.exp(-np.clip(e / 3.6, -40.0, 40.0)))
    T = T / (1.0 + np.exp(-np.clip((el - lo) / 3.8, -40.0, 40.0)))
    return (T * (1.0 - ss(0.80, 1.0, b))).astype(np.float32)


def grain(w, h, frame, y, gain=0.0):
    """Fine organic ISO 800 35mm photographic luminance grain (sigma ~0.008-0.012 in display/log midtones,
    deterministic per-frame seed)."""
    r = np.random.Generator(np.random.SFC64([20261223, int(frame)]))
    k = w / 1920.0
    n_raw = r.standard_normal((h, w), np.float32)
    # Two-scale silver-halide clump structure normalized cleanly to unit variance
    n = 0.72 * n_raw + 0.64 * gb(n_raw, 0.70 * max(k, 0.55))
    n *= 1.0 / (float(np.std(n)) + 1e-6)
    c = r.standard_normal((max(2, h // 2), max(2, w // 2), 3), np.float32)
    c = cv2.resize(gb(c, 0.85), (w, h), interpolation=cv2.INTER_LINEAR)
    c -= lum(c)[:, :, None]
    c *= 1.0 / (float(np.std(c)) + 1e-6)
    yy = np.clip(lum(y), 0.0, 1.0)
    # Midtone-peaked ISO 800 photographic density curve: ~0.0102 sigma at yy=0.28, ~0.0084 at yy=0.45, gentle shadow/highlight roll-off
    mid_bell = 0.38 + 1.02 * np.exp(-((yy - 0.28) / 0.30) ** 2)
    a = P["noise"] * mid_bell * (0.28 + 0.72 * ss(0.015, 0.08, yy)) * (1.0 - 0.72 * ss(0.76, 1.0, yy)) * np.clip(np.exp2(0.22 * gain), 0.82, 1.85)
    return a[:, :, None] * (n[:, :, None] + P["chroma"] * c)


def finish(rgb, state):
    """Apply full night eye/camera development to scene-linear float32 RGB image."""
    h, w = rgb.shape[:2]
    hfov = float(state.get("hfov", 72.0))
    ev = float(state.get("ev", 0.0))
    blink = float(state.get("blink", 0.0))
    frame = int(state.get("frame", 1))
    over = float(state.get("over", 0.0))

    # 1. Optical scatter (CIE disability glare) + soft neon halation in scene-linear space
    veil, tot = scatter(rgb, hfov, P["glare"])
    halo = neon_halation(rgb)
    v = (rgb * max(0.0, 1.0 - tot) + veil + halo) * (2.0 ** ev)

    # 2. Subtle vignette
    X, Y, Z = grid(w, h, hfov)
    ecc = np.degrees(np.arccos(np.clip(Z, -1.0, 1.0)))
    vig = np.exp2(-P["vignette"] * (ecc / 44.0) ** 2).astype(np.float32)
    v = v * vig[:, :, None]

    # 3. Local adaptation (prevents crushing dark wet shadows while taming bright neon cores)
    gain_map, _ = local_adapt(v, over=over)
    v = v * gain_map

    # Let true black pass through without a constant ambient pedestal.
    v = np.maximum(v, 0.0)

    # 4. Blinking eyelids (in linear light!)
    lid_mask = lids(w, h, hfov, blink)
    if lid_mask is not None:
        v = v * lid_mask[:, :, None]

    # 5. Cone / filmic tone curve (preserving neon color!)
    curve = illuminant_curve()
    balance = curve[frame - 1] if curve is not None and 1 <= frame <= len(curve) else None
    y = tone(v, desat=max(0.0, min(0.5, over * 0.15)), balance=balance)

    # 6. Light unsharp mask + realistic low-light grain
    if P["sharp"] > 0:
        # Restore small midtone edges softened by spatial denoising. Fade
        # the extra gain in deep shadows and around bright sign faces.
        base = gb(y, max(0.8, w / 1200.0))
        level = lum(base)
        detail = ss(.035, .16, level) * (1.0 - ss(.38, .75, level))
        amount = P["sharp"] + P["detail"] * detail
        y = np.clip(y + amount[:, :, None] * (y - base), 0.0, 1.0)
    y = np.clip(y + grain(w, h, frame, y, gain=max(0.0, ev)), 0.0, 1.0)
    return y
