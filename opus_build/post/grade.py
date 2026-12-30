"""Stage 4 (Blender's bundled Python: numpy + OpenImageIO): one filmic grade for
every frame. Same constants for all shots; the only adaptive term is a damped
exposure meter that behaves like the eye settling as the walker moves.

  python post/grade.py OUTDIR in.exr [in2.exr ...] [--live-meter] [--no-sharpen]

--no-sharpen leaves the acutance term out: what is measured then is texture the render has, not texture the grade drew.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import OpenImageIO as oiio

_oiio_t = int(os.environ.get("OIIO_THREADS", 8))              # prevent xargs workers from each spawning 256-thread OIIO pools
oiio.attribute("threads", _oiio_t)
oiio.attribute("exr_threads", _oiio_t)

METER_TARGET, METER_GAIN = .121, .55
EV = .12
GRAIN = .0085                                                 # display units at the lower mids
# colour timing: (frame, exposure trim in stops, shadow lift 0..1, lamplight warmth 0..1), eased between keys; PUNCH is print contrast on its own keys
PUNCH = [(1, .60), (330, .15), (362, .15), (416, .68), (482, .28), (540, .40), (744, .30), (906, .40), (1060, .65), (1150, .40), (1260, .35), (1500, .4), (1800, .5)]

TIMING = [(1, -.82, .9, .7), (100, -.84, .9, .7), (240, -.60, .9, 1.4), (330, -.88, 1.0, 1.3), (362, -.88, 1.0, 1.3), (405, -1.04, .60, 1.05), (430, -1.04, .60, 1.05), (470, -.20, .68, .5), (520, -.27, .85, .05), (560, -.27, .85, 0),
          (700, -.28, .95, 0), (760, -.28, .95, 0), (880, .14, .45, 2.2), (930, .14, .45, 2.2), (1040, .34, .00, .12), (1080, .34, .00, .12), (1140, -.09, .90, .1), (1210, .02, .60, .4), (1270, -.02, .35, 1.0), (1470, -.15, .2, .8), (1530, -1.0, .8, 1.4),
          (1600, -.80, .9, 1.4), (1660, -.66, .9, 1.4), (1800, -.98, .9, 1.2)]


def print_punch(f):
    """Print contrast at a frame. Every stretch between two keys is eased, so neither the value nor its slope ever snaps
    (checks/audit.py: at most .035 a frame, and .003 a frame of change in that)."""
    k = np.asarray(PUNCH, float)
    i = int(np.clip(np.searchsorted(k[:, 0], f, side="right") - 1, 0, len(k) - 2))
    t = float(np.clip((f - k[i, 0]) / (k[i + 1, 0] - k[i, 0]), 0, 1))
    return float(k[i, 1] + (k[i + 1, 1] - k[i, 1]) * t * t * (3 - 2 * t))


def read(path):
    """Decode combined RGB + depth; raises on corrupt/NaN/short files."""
    f = oiio.ImageInput.open(path)
    if f is None:
        raise IOError(f"{path}: {oiio.geterror()}")
    ch = {}
    try:
        n = 0
        while f.seek_subimage(n, 0):                          # Blender writes one part per pass
            sp = f.spec()
            if not all("Noisy" in q for q in sp.channelnames):
                a = f.read_image(n, 0, 0, sp.nchannels, oiio.FLOAT)
                if a is None:
                    raise IOError(f"{path}: {f.geterror()}")
                ch.update({q: a[..., k] for k, q in enumerate(sp.channelnames)})
            n += 1
    finally:
        f.close()
    pick = lambda *sfx: next((ch[q] for q in ch if any(q.endswith(x) for x in sfx)), None)
    rgb = np.stack([pick(f"Combined.{c}") for c in "RGB"], -1)
    z = pick("Depth.Z", "Depth.V", "Depth.R")
    if not np.isfinite(rgb).all() or (z is not None and np.isnan(z).any()):      # a GPU hiccup can spoil the depth pass alone: the renderer must do that frame again
        raise IOError(f"{path}: non-finite pixels")
    return rgb.astype(np.float32), z


def read_image(path):
    """Any 8-bit image as float 0..1 display values (used by the audit)."""
    c = oiio.ImageSpec(); c.attribute("oiio:UnassociatedAlpha", 1)       # sign art packs a stroke map in alpha
    f = oiio.ImageInput.open(path, c)
    a = f.read_image(0, 0, 0, f.spec().nchannels, oiio.FLOAT)
    f.close()
    return a


def _kernel(s):
    r = max(1, int(3 * s + .5))
    g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return (g / g.sum()).astype(np.float32)


def blur(a, s):
    """Gaussian blur in OpenImageIO's threaded C++: decimate, two 1D convolutions, bilinear back up."""
    h, w, _ = a.shape
    k = max(1, int(s / 2.5))
    if k > 1:
        a = np.pad(a, ((0, (k - h % k) % k), (0, (k - w % k) % k), (0, 0)), "edge")
        a = a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, 3).mean((1, 3))
    g = _kernel(s / k)
    n = len(g)
    e = n // 2
    b = oiio.ImageBuf(np.ascontiguousarray(np.pad(a, ((e, e), (e, e), (0, 0)), "edge"), np.float32))
    for kw, kh in ((n, 1), (1, n)):
        sp = oiio.ImageSpec(kw, kh, 1, oiio.FLOAT)
        sp.x, sp.y = -(kw // 2), -(kh // 2)
        q = oiio.ImageBuf(sp)
        q.set_pixels(sp.roi, g.reshape(kh, kw, 1))
        b = oiio.ImageBufAlgo.convolve(b, q)
    out = b.get_pixels(oiio.FLOAT)[e:-e, e:-e]
    if k == 1:
        return out[:h, :w]
    H, W_ = out.shape[:2]
    yi, xi = (np.arange(h) + .5) / k - .5, (np.arange(w) + .5) / k - .5
    y0, x0 = np.clip(np.floor(yi).astype(int), 0, H - 1), np.clip(np.floor(xi).astype(int), 0, W_ - 1)
    y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W_ - 1)
    fy, fx = np.clip(yi - y0, 0, 1).astype(np.float32)[:, None, None], np.clip(xi - x0, 0, 1).astype(np.float32)[None, :, None]
    rows = out[:, x0] * (1 - fx) + out[:, x1] * fx
    return rows[y0] * (1 - fy) + rows[y1] * fy


LUM = np.array([.2126, .7152, .0722], np.float32)


def curve(x):
    """Soft toe, long photographic shoulder; 1.0 is reached around 14x mid grey."""
    x = np.maximum(x, 0)
    a, b, c, d, e = 1.94, .010, 1.76, .60, .160
    return np.clip(x * (a * x + b) / (x * (c * x + d) + e), 0, 1)


EXPOSURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exposure.json")
_curve = _blink = None
W_FOCAL, W_SENSOR = 26.7, 36.0                                # same eye as core/world.py


def meter_ev(m):
    return float(np.clip(METER_GAIN * np.log2(METER_TARGET / max(m, 1e-4)) + EV, -2.5, 3.5))


def log_mean(rgb):
    return float(np.exp(np.mean(np.log(np.clip(rgb @ LUM, 1e-3, 4)))))


def timeline_ev(frame):
    """Exposure from the pre-metered, temporally smoothed film curve (render/meter.py)."""
    global _curve
    if _curve is None:
        d = json.load(open(EXPOSURE))
        _curve = np.array(d["frames"], float), np.array(d["log_mean"], float)
    return meter_ev(float(2 ** np.interp(frame, _curve[0], np.log2(_curve[1])))) + timing(frame)[0]


def timing(frame):
    """Colourist's trims at a frame: exposure offset (stops), shadow lift, warmth."""
    i = max(0, min(len(TIMING) - 2, sum(k[0] <= frame for k in TIMING) - 1))
    (a, *p), (b, *q) = TIMING[i], TIMING[i + 1]
    t = min(1.0, max(0.0, (frame - a) / (b - a)))
    t = t * t * (3 - 2 * t)
    return tuple(u + (v - u) * t for u, v in zip(p, q))


def lids(h, w, b):
    """Occlusion mask of out-of-focus eyelids at closure b (0..1), in degrees of view:
    the upper lid does most of the travel, its edge bowed, the lower rises a little."""
    if b <= 0:
        return None
    f = (W_FOCAL / W_SENSOR) * w
    az = np.degrees(np.arctan((np.arange(w) + .5 - w / 2) / f))[None, :]
    el = np.degrees(np.arctan((h / 2 - np.arange(h) - .5) / f))[:, None]
    up = 31.0 - 53.0 * b - .0075 * (az - 3.0) ** 2 * (.5 + .5 * b)
    lo = -33.0 + 21.0 * b + .0050 * (az + 2.0) ** 2
    m = 1 / (1 + np.exp(np.clip((up - el) / 2.6, -30, 30)))
    m = 1 - (1 - m) * (1 - 1 / (1 + np.exp(np.clip((el - lo) / 3.0, -30, 30))))
    k = np.clip((b - .82) / .18, 0, 1)
    return (m + (1 - m) * k * k * (3 - 2 * k)).astype(np.float32)[..., None]


def blink_at(frame):
    global _blink
    if _blink is None:
        from core.gait import blink_curve
        _blink = blink_curve()
    return float(_blink[frame - 1]) if 1 <= frame <= len(_blink) else 0.0


AIR = (52.0, 60.0, .70)                                       # clear distance (m), fall-off (m), how much of the far image is scattered


def aerial(x, z, u):
    """What a couple of hundred metres of rain does to an image besides dimming it (the volumes do that): forward
    scatter spreads every point into a small halo, so contrast and edges fade with distance."""
    b = oiio.ImageBuf(np.ascontiguousarray(np.minimum(z, 400.0)[..., None], np.float32))
    m = max(5, int(9 * u) | 1)
    z = oiio.ImageBufAlgo.median_filter(b, m, m).get_pixels(oiio.FLOAT).reshape(z.shape)      # raindrops leave single-pixel holes and spikes in the depth
    w = (1 - np.exp(-np.maximum(z - AIR[0], 0) / AIR[1])).astype(np.float32)[..., None]
    w = blur(np.repeat(w, 3, 2), 1.6 * u)[..., :1]
    soft_ = .72 * blur(x, .95 * u) + .28 * blur(x, 4.5 * u)
    x = x + (soft_ - x) * AIR[2] * w
    return x + (blur(x, 42 * u) - x) * .045 * w


RINGS = ((2.5, (.0320, .0167, .0147)), (9, (.0112, .0061, .0052)), (60, (.0096, .0064, .0048)))      # sigma in pixels at 1440 wide, share of the light over the threshold


def halation(x, u, rings=RINGS):
    """Light spread in the emulsion: a thin red ring round its source, then almost nothing: a lamp stops where it stops. The strength follows what
    Blender's Fog Glow leaves round a neon tube, which is closer to Gold than the fuller rings of R11 were (checks/optics_ab.py measures all of them)."""
    hot = np.maximum(x - .55, 0)
    hot = hot / (1 + .12 * hot)
    g = hot[..., 1:2]                                         # green tubes spread green light: the red ring belongs to red and white sources only
    w = np.clip((g - np.maximum(hot[..., 0:1], hot[..., 2:3])) / np.maximum(g, 1e-6) * 2.5, 0, 1)
    for s, k in rings:
        k_ = np.array((k[1] * .30, k[0] * .95, k[2] * .45), np.float32)
        x = x + blur(hot * (1 - w), s * u) * np.array(k, np.float32) + blur(hot * w, s * u) * k_
    return x


def grade(rgb, seed=0, ev=None, blink=0.0, soft=0.0, warm=0.0, z=None, punch=0.0, spread=halation, grain=GRAIN, sharpen=True):
    h, w, _ = rgb.shape
    u = w / 1440
    meter = log_mean(rgb)
    ev = meter_ev(meter) if ev is None else ev
    x = np.minimum(rgb * 2.0 ** ev, 24) * np.array((1 + .070 * warm, 1 - .072 * warm, 1 - .135 * warm), np.float32)
    if z is not None:
        x = aerial(x, z, u)
    mean = x.mean((0, 1))
    x = spread(x, u)
    m = lids(h, w, blink)
    if m is not None:                                         # light through closed lids is dim and blood-warm, never a black wipe
        x = x * (1 - m) + m * (.045 * mean + .0018) * np.array((1.9, .50, .28), np.float32)
    # colour film: warm sepia bias in the low/mid tones, slate left in the cools
    l = (x @ LUM)[..., None]
    t = l / (l + .10)                                         # split tone: wet-slate shadows, tungsten highlights
    x = x * (np.array((.885, 1.00, 1.265), np.float32) * (1 - t) + np.array((.97, 1.00, 1.125), np.float32) * t)
    l = (x @ LUM)[..., None]
    sat = 1.02 - .10 * np.clip(1 - l / .10, 0, 1)
    x = np.maximum(l + (x - l) * sat, 0)
    # tone: per-channel curve blended with a hue-holding one so neon stays crimson
    pc = curve(x)
    mx = x.max(-1, keepdims=True)
    hh = x / np.maximum(mx, 1e-6) * curve(mx)
    y = .52 * pc + .48 * hh
    y = np.clip(y, 0, 1)
    s = y ** (1 / 2.2)
    w_ = min(1.0, warm)
    lift = np.array((.012 + .004 * w_, .008 - .001 * w_, .007 - .008 * w_), np.float32)      # smoky black point, umber under lamplight
    s = lift + s * (1 - lift)
    s = s * (s + .029 + .045 * soft) / (s + .104)             # paper-black toe, opened up for lamplit rooms
    s = s + .024 * np.exp(-((s - .22) / .11) ** 2) - .022 * np.exp(-((s - .64) / .13) ** 2)      # fuller mids, softer lightbox shoulder
    q = np.clip((s @ LUM)[..., None], 1e-4, 1)
    k_ = 2 * q - .62                                          # harder paper: pivots a little under mid grey, gentle in the shadows, hue untouched
    s = s * np.clip(1 + punch * (1 - q) * np.where(k_ < 0, .45 * k_, k_), .2, 2)
    # gentle local contrast; the lens keeps what acutance the render really has: .12 at a pixel, no halo, the same in every shot
    fine = .12 * (s - blur(s, .9 * u)) if sharpen else 0.0
    s = s + .24 * (s - blur(s, 22 * u)) * (1 - np.abs(2 * s - 1)) + fine
    # vignette, then high-ISO grain: clumped silver, mostly shared between the layers, strongest in the lower mids
    yy, xx = np.mgrid[0:h, 0:w]
    r2 = ((xx / w - .5) ** 2 + ((yy / h - .5) * h / w) ** 2) / .33
    s = s * (1 - .13 * r2[..., None])
    rng = np.random.default_rng(seed)
    n = .80 * rng.standard_normal((h, w, 1), np.float32) + .45 * rng.standard_normal((h, w, 3), np.float32)
    clump = blur(n, .80 * max(u, .7))
    g = .80 * clump / clump.std() + .40 * n
    L = s.mean(-1, keepdims=True)
    s = s + g * grain * (.42 + .75 * np.exp(-((L - .27) / .24) ** 2))
    return np.clip(s, 0, 1), dict(meter=meter, ev=float(ev))


def write(path, a, q=94):
    b = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    o = oiio.ImageOutput.create(path)
    sp = oiio.ImageSpec(b.shape[1], b.shape[0], 3, oiio.UINT8)
    sp.attribute("Compression", f"jpeg:{q}")
    sp.attribute("jpeg:subsampling", "4:4:4")                 # a neon tube is two pixels wide: at 4:2:0 its pale core takes the colour of the red beside it
    sp.attribute("oiio:ColorSpace", "sRGB")
    if not (o.open(path, sp) and o.write_image(np.ascontiguousarray(b)) and o.close()):
        raise IOError(o.geterror())


if __name__ == "__main__":
    live = "--live-meter" in sys.argv                         # look-dev only: meter each frame on its own
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0]
    os.makedirs(out, exist_ok=True)
    for p in args[1:]:
        rgb, z = read(p)
        n = os.path.splitext(os.path.basename(p))[0]
        if z is None:
            raise IOError(f"{p}: no depth pass, the distance haze needs it")
        f = int(n[1:]) if n[:1] == "f" and n[1:].isdigit() else None
        img, info = grade(rgb, f or 0, (None if f is None else meter_ev(log_mean(rgb)) + timing(f)[0]) if live or f is None else timeline_ev(f), blink_at(f) if f else 0.0, *(timing(f)[1:] if f else (0.0, 0.0)), z=z if f else None, punch=print_punch(f) if f else 0.0, sharpen="--no-sharpen" not in sys.argv)
        write(f"{out}/{n}_dev.jpg", img)
        g = np.round((img * 255) @ np.array((.299, .587, .114)))
        print(n, {k: round(v, 3) for k, v in info.items()}, "med", np.median(g), "p90", np.percentile(g, 90), "R:B", round(float(img[..., 0].mean() / img[..., 2].mean()), 2))
