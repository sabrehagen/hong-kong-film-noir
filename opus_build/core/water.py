"""Standing rain on upright flat things (sign faces, window panes): sessile drops and the runs they leave. Pure numpy, no bpy: one law for the
hero signs (modules/canopy.py, modules/home.py) and for the panes of #408. Local frame: X right, Y up (gravity is -Y), +Z out of the surface."""
import math
import numpy as np

#        drops/m2  r p50  r max   h/r (tan(contact/2))  runs/m   run half width      wake
SURF = {"enamel": dict(n=1500, r50=.0040, rmax=.0082, dome=.62, runs=15.0, rw=(.0017, .0040), z=.0026),      # old vitreous enamel and paint: contact angle about 70 degrees
        "glass": dict(n=5600, r50=.0021, rmax=.0048, dome=.48, runs=40.0, rw=(.0012, .0026), z=.0004)}      # window glass, wetted: about 51 degrees
# A surface may ask for `lens`: water on glass is looked THROUGH, and from across a room at a slant. Then every drop and run is a closed body: a flat underside where it wets the pane, and over it the cap of a sphere, `dome` (lo, hi) drawn for
# each. Without the underside a look that arrives more than 48.6 degrees off the normal never gets out of the water again, and the drop shows the lamps of the room instead of the street


def on_face(coll, name, w, h, surf, seed, M_, mat, margin=.05, k=1.0):
    """Rain standing on a w x h face at matrix M_, as an object of its own: it never hides what it lies on from the audit's rays and throws no shadow."""
    from .geo import Geo
    v, f, info = rain_mesh(w, h, surf, seed, margin, k)
    g = Geo(); g.add(v, f, mat, None, True)
    if "under" in info:
        g.add(*info["under"], mat, None, True)
    o = g.obj("RAIN_" + name, coll, M_, crease=180)
    o.visible_shadow = False
    return o


def rain_mesh(w, h, surf, seed, margin=.03, k=1.0):
    """(verts, faces): drops and runs over a w x h face centred on the origin. k = scale the object is later placed at (drop sizes are real millimetres)."""
    S = SURF[surf]
    r = np.random.default_rng(seed)
    W, H = w - 2 * margin, h - 2 * margin
    V, F, o, under = [], [], 0, []
    # --- runs: a big drop lets go, swallows what it meets, wanders, leaves a thin tail and stops as a heavy head
    runs = []
    for _ in range(int(S["runs"] * W * k)):
        x, y0 = r.uniform(-W / 2, W / 2), H * (.5 - .75 * r.random() ** 1.4)
        L = min((.10 + r.exponential(.22)) / k, y0 + H / 2)
        if L < .05 / k:
            continue
        n = max(8, int(L * k / .006))
        t = np.linspace(0, 1, n)                              # 0 = tail (top), 1 = head
        walk = np.cumsum(r.normal(0, .00035, n)) + .0016 * np.sin(np.cumsum(r.normal(0, .25, n)))
        px, py = x + (walk - walk[0]) / k, y0 - L * t
        b = r.uniform(*S["rw"]) / k
        half = b * (.35 + .65 * t ** 1.5) * (1 + .30 * np.interp(t, np.linspace(0, 1, n // 4 + 2), r.normal(0, 1, n // 4 + 2)).clip(-1, 1.6))
        head = np.exp(-((1 - t) * L * k / .0045) ** 2)        # the drop at the foot of the run
        half = np.maximum(half, 0) + head * 1.25 * b
        broken = np.interp(t, np.linspace(0, 1, max(3, int(L * k / .030))), r.random(max(3, int(L * k / .030))))      # the tail tears into beads
        half = np.where((broken < .30) & (t < .85), half * .12, half)
        half[0] = half[-1] = 1e-5 / k
        runs.append((px, py, half))
        a, dome_ = np.linspace(0, math.pi, 7), np.mean(S["dome"])
        ring = np.stack([px[:, None] + half[:, None] * np.cos(a), np.repeat(py[:, None], 7, 1), S["z"] + half[:, None] * dome_ * .75 * np.sin(a)], -1)
        V.append(ring.reshape(-1, 3))
        if "lens" in S:
            under.append(ring[:, (0, 6)])
        i, j = np.meshgrid(np.arange(n - 1), np.arange(6), indexing="ij")
        q = (i * 7 + j).ravel()
        F.append(np.stack([q, q + 1, q + 8, q + 7], 1) + o); o += n * 7
    # --- drops: dropwise-condensation size law (many small, few big), pinned upright so the foot is full and the head thin
    n = int(S["n"] * W * H * k * k)
    x, y = r.uniform(-W / 2, W / 2, n), r.uniform(-H / 2, H / 2, n)
    rad = np.minimum(S["r50"] * np.exp(r.normal(0, .42, n)), S["rmax"]) / k
    keep = np.ones(n, bool)
    for px, py, half in runs:                                 # a run wipes its own path clean
        c = np.interp(-y, -py, px, left=9e9, right=9e9)
        wv = np.interp(-y, -py, half)
        keep &= ~(np.abs(x - c) < 2.2 * wv.max() + rad)
    big = np.argsort(-rad)                                    # nothing overlaps: the larger drop has drunk the smaller
    cell = 2 * S["rmax"] / k; grid = {}
    for i in big:
        if not keep[i]:
            continue
        g = (int(x[i] // cell), int(y[i] // cell))
        if any((x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2 < (rad[i] + rad[j]) ** 2 for a in (-1, 0, 1) for c in (-1, 0, 1) for j in grid.get((g[0] + a, g[1] + c), ())):
            keep[i] = False
            continue
        grid.setdefault(g, []).append(i)
    x, y, rad = x[keep], y[keep], rad[keep]; n = len(x)
    bond = np.clip((rad * k / .0040) ** 2, 0, 1)              # how far gravity pulls it out of round
    m = 8
    a = np.linspace(0, 2 * math.pi, m, endpoint=False); cs, sn = np.cos(a), np.sin(a)
    prof = [(math.cos(q), math.sin(q)) for q in np.radians((0, 34, 66))]
    dome = S["dome"]
    if "lens" in S:                                           # the cap of a sphere that meets the glass at its contact angle, each drop at its own
        dome = r.uniform(*S["dome"], n); edge = 2 * np.arctan(dome)[:, None]
        prof = [(1.0, 0.0), *((np.sin(edge * q) / np.sin(edge), (np.cos(edge * q) - np.cos(edge)) / (1 - np.cos(edge))) for q in (.70, .36))]
    tall = 1 + bond * r.uniform(.25, 1.1, n)
    wob = 1 + .10 * r.normal(0, 1, (n, 3))
    rim = 1 + .06 * (wob[:, :1] - 1) * 10 * np.cos(2 * a + wob[:, 1:2] * 9)
    lay = [np.stack([x[:, None] + rad[:, None] * p * cs * rim * (1 - .28 * bond[:, None] * (sn > 0) * sn), y[:, None] + rad[:, None] * p * sn * rim * np.where(sn > 0, tall[:, None], 1), np.repeat((S["z"] + rad * dome * np.ravel(z))[:, None], m, 1)], -1) for p, z in prof]
    lay = [l - np.array((0, 1, 0)) * (bond * rad * .22 * q)[:, None, None] for l, q in zip(lay, (0, .55, 1.0))]      # the belly hangs low
    top = np.stack([x, y - bond * rad * .22, S["z"] + rad * dome], -1)[:, None]
    P = np.concatenate(lay + [top], 1)
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(2) for i in range(m)]
    tri = [(2 * m + i, 2 * m + (i + 1) % m, 3 * m) for i in range(m)]
    V.append(P.reshape(-1, 3))
    base = np.arange(n)[:, None, None] * (3 * m + 1) + o
    Q = (np.array(f)[None] + base).reshape(-1, 4); T3 = (np.array(tri)[None] + base).reshape(-1, 3)
    info = dict(drops=n, runs=len(runs), rad=rad * k)
    if "lens" in S:
        info["under"] = soles(under, P[:, :m])
    return np.concatenate(V), [tuple(q) for q in np.concatenate(F + [Q])] + [tuple(q) for q in T3], info


def soles(strips, rims):
    """(verts, faces) of the flat undersides: of ribbons, [n x 2 x 3 edges], and of round drops, n x m x 3 rims. They face the glass and have points of their own, so that the shading of a cap never runs on round its edge."""
    V, F, o = [], [], 0
    for e in strips:
        V.append(e.reshape(-1, 3)); F += [(o + 2 * i, o + 2 * i + 2, o + 2 * i + 3, o + 2 * i + 1) for i in range(len(e) - 1)]; o += 2 * len(e)
    n, m = rims.shape[:2]
    V.append(rims.reshape(-1, 3)); F += [tuple(range(o + (i + 1) * m - 1, o + i * m - 1, -1)) for i in range(n)]
    return np.concatenate(V), F

