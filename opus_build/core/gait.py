"""The walker: base camera path, footstep plan and gait, as pure numpy.

One plan feeds everything: the POV camera (bob/sway/roll locked to the footfalls),
the boots in modules/body.py and the audio timeline export. A planted foot is a
constant in the plan, so it cannot slide. The walk itself is Cut 7, as approved: long
heavy steps, level gaze, no pauses for the stills.
"""
import json, math
import numpy as np
from . import shake, world as W

N = W.FRAMES
PACE, LATERAL = (.50, .24, 17, .74, .48), .098               # step length standing (m), what each m/s adds, longest swing (frames), share of it left when walking backwards, part of a step the boot lands ahead; half stance width
TREADS = (.10, .44, .74, 1.15), (1.20, .88, .58, .25)         # where the hips pass over a boot on the stairs, metres out of the wall: down, up
STOOL = (0, .86, 0, .82, .042), (0, .66, .24, .76, .042)      # a boot coming off the footstool, and going up on it: when it travels and when it rises (start and length, shares of the swing), and the arc over the edge (m)
EYE_FWD = .06                                                 # upright eye ahead of the ankles


def _hermite(fr, k, v):
    """Cubic Hermite through keys; tangents vanish where neighbouring keys repeat (dwells)."""
    k, v = np.asarray(k, float), np.asarray(v, float)
    d = np.diff(v) / np.diff(k)
    m = np.r_[0, np.where(np.abs(d[:-1]) * np.abs(d[1:]) < 1e-9, 0, (d[:-1] * np.diff(k)[1:] + d[1:] * np.diff(k)[:-1]) / (k[2:] - k[:-2])), 0]
    i = np.clip(np.searchsorted(k, fr, "right") - 1, 0, len(k) - 2)
    h = (k[i + 1] - k[i])
    t = np.clip((fr - k[i]) / h, 0, 1)
    return (2 * t**3 - 3 * t**2 + 1) * v[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (-2 * t**3 + 3 * t**2) * v[i + 1] + (t**3 - t**2) * h * m[i + 1]


def _smooth(a, s):
    r = int(4 * s)
    g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.convolve(np.pad(a, r, "edge"), g / g.sum(), "valid")


def _ramp(t):
    """0 to 1 with neither speed nor acceleration at either end."""
    t = np.clip(t, 0, 1)
    return t ** 3 * (10 + t * (6 * t - 15))


def _pchip(fr, k, v):
    """Monotone cubic through keys (Fritsch and Carlson): it never swings past a key."""
    k, v = np.asarray(k, float), np.asarray(v, float)
    h, d = np.diff(k), np.diff(v) / np.diff(k)
    a, b, same = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1], d[:-1] * d[1:] > 0
    m = np.zeros(len(k))
    m[1:-1][same] = (a + b)[same] / (a[same] / d[:-1][same] + b[same] / d[1:][same])
    i = np.clip(np.searchsorted(k, fr, "right") - 1, 0, len(h) - 1)
    t = (fr - k[i]) / h[i]
    return (2 * t**3 - 3 * t**2 + 1) * v[i] + (t**3 - 2 * t**2 + t) * h[i] * m[i] + (3 * t**2 - 2 * t**3) * v[i + 1] + (t**3 - t**2) * h[i] * m[i + 1]


def _spline(fr, k, v):
    """Cubic spline through keys, at rest at both ends: a head that turns without corners."""
    k, v = np.asarray(k, float), np.asarray(v, float)
    n, h, d = len(k), np.diff(k), np.diff(v) / np.diff(k)
    A, b = np.eye(n), np.zeros(n)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        b[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = np.linalg.solve(A, b)
    i = np.clip(np.searchsorted(k, fr, "right") - 1, 0, n - 2)
    t = (fr - k[i]) / h[i]
    return (2 * t**3 - 3 * t**2 + 1) * v[i] + (t**3 - 2 * t**2 + t) * h[i] * m[i] + (3 * t**2 - 2 * t**3) * v[i + 1] + (t**3 - t**2) * h[i] * m[i + 1]


def _through(fr, curve, keys, col, s, mark=None):
    """One channel of the walk: `curve` through the keys, smoothed by s frames. Smoothing cuts corners, so the keys that are hero marks are
    pushed out until the smoothed curve goes through the marks themselves."""
    k, v = np.array([r[0] for r in keys], float), np.array([r[col] for r in keys], float)
    at = [(i, int(r[0]) - 1, W.MARKS[r[0]][col - 1 if mark is None else mark]) for i, r in enumerate(keys) if r[0] in W.MARKS]
    for _ in range(12):
        out = _smooth(curve(fr, k, v), s)
        for i, f, want in at:
            v[i] += want - out[f]
    return _smooth(curve(fr, k, v), s)


def _shaken(n):
    """What a formula cannot have, in metres and degrees: (walking, standing), each (n, 6): right, up, back, pitch, yaw, roll."""
    d = json.load(open(shake.LOCAL))
    walk = np.zeros((n, 6))
    for q in range(6):
        v = np.array(d["channels"].get(f"{shake.AXES[q // 3]}_{q % 3}", [0.0, 0.0]), float)
        m = int(round(len(v) / d["fps"] * W.FPS))
        v = np.interp(np.arange(m) / W.FPS * d["fps"], np.arange(len(v)), v)
        v = _smooth(v - _smooth(v, .95 * W.FPS), 2.4)
        x, w = 24, np.linspace(0, 1, 24)                      # looped with a cross-fade
        v = np.r_[v[-x:] * (1 - w) + v[:x] * w, v[x:-x]]
        walk[:, q] = np.tile(v, n // len(v) + 1)[:n] * (1 if q < 3 else np.degrees(1))
    t = np.array(CLOSEUP, float) * np.array([1e-5] * 3 + [1e-3] * 3)[:, None]
    still = np.stack([_hermite(np.arange(n) % (7 * t.shape[1]), np.arange(t.shape[1] + 1) * 7, np.r_[c, c[0]]) for c in t], 1)
    return walk * (.08, .08, .07, .10, .10, .12), still * (.65, .65, .55, .35, .35, .28)


def blink_curve():
    """Lid closure 0..1 per frame: quick to close, slower to open."""
    b = np.zeros(N)
    for f0, c, h, o in W.BLINKS:
        for i in range(c + h + o + 1):
            f = f0 - 1 + i
            if f < N:
                b[f] = max(b[f], math.sin(min(1, (i + 1) / c) * math.pi / 2) ** 1.4 if i < c + h else .5 + .5 * math.cos(math.pi * (i - c - h + 1) / (o + 1)) if o else 1)
        if not o:
            b[f0 - 1 + c:] = 1
    return b


def ground_z(x, y):
    """Floor height under a boot: footstool, hall, three stone steps, then the street as core/world.py defines it."""
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if abs(-u - W.SEAT["feet"][0]) < .19 and abs(-v - W.SEAT["hip"][1]) < .22:
        return W.HALL_Z + W.SEAT["stool"]
    if v < .02:
        return W.HALL_Z
    if W.STEPS[0] < u < W.STEPS[1] and v < .90:
        return W.HALL_Z * (1 - math.floor(v / .30) / 3)      # treads of 30 cm: landing, two thirds, one third
    return float(W.ground(x, y))


STAIR = [.200, .513, .126, .326, .070]                          # swing up: forward starts, height reached; swing down: the same, mirrored; clearance
HEEL, TOE = .062, .226


def tread(q):
    """Set a foot fall squarely on one stair tread: the whole boot in front of the riser above it, whichever way he walks."""
    x, y, yaw = q
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if not (W.STEPS[0] < u < W.STEPS[1] and -.2 < v < 1.3):
        return q
    c = math.cos(yaw) * W.V[0] + math.sin(yaw) * W.V[1]
    k = min(3, max(0, math.floor((v + .5 * (TOE - HEEL) * c) / .30)))
    if k == 0:
        v = min(v, .27)
    else:
        lo = .30 * k + .044 + max(HEEL * c, -TOE * c)
        v = max(v, lo) if k == 3 else min(max(v, lo), max(lo, .30 * k + .297))
    return (*W.door(u, v)[:2], yaw)


# One slow step of a tired man, foot to foot, off the CMU motion capture database (subjects walking heavily; free to use): how far his head runs ahead of an even pace (mm, 13 even
# samples) and how it rises and falls (mm, 13 more). One row a recorded step, left and right foot apart
TRUDGE = {-1: ((0, 13, 17, 13, 6, -4, -16, -23, -30, -33, -29, -15, 0, 0, 10, 21, 30, 36, 34, 27, 25, 23, 19, 9, 2, 0),
          (0, 8, 10, 4, -4, -14, -22, -29, -34, -35, -30, -16, 0, 0, 7, 22, 34, 39, 35, 29, 32, 34, 28, 16, 3, 0),
          (0, -16, -30, -36, -43, -42, -40, -36, -30, -25, -18, -7, 0, 0, 18, 20, 25, 27, 32, 36, 38, 33, 30, 22, 11, 0),
          (0, -22, -35, -41, -43, -40, -42, -49, -51, -43, -35, -21, 0, 0, -3, -3, -4, -2, -3, -12, -23, -20, -5, 5, 6, 0),
          (0, 13, 39, 74, 104, 130, 152, 154, 143, 121, 86, 54, 0, 0, -5, -7, -12, -14, -13, -9, -3, 4, 10, 13, 8, 0),
          (0, 78, 156, 223, 270, 295, 289, 288, 256, 213, 157, 85, 0, 0, -11, -15, -15, -7, 4, 14, 22, 27, 27, 21, 11, 0),
          (0, 114, 239, 339, 401, 434, 430, 402, 353, 285, 208, 113, 0, 0, -13, -14, -2, 9, 18, 24, 26, 23, 18, 13, 7, 0),
          (0, -6, -2, 6, 5, -3, -10, -14, -13, -13, -13, -10, 0, 0, -7, -10, -5, 3, 9, 15, 19, 24, 24, 21, 11, 0)),
          1: ((0, -11, -24, -35, -46, -54, -61, -63, -61, -54, -41, -21, 0, 0, 1, -2, -3, -1, 1, 3, 4, 3, 1, -4, -2, 0),
          (0, 11, 16, 16, 10, 2, -6, -14, -21, -24, -23, -15, 0, 0, 8, 20, 30, 33, 29, 23, 24, 23, 15, 8, 0, 0),
          (0, 10, 15, 15, 9, 0, -8, -13, -19, -26, -21, -20, 0, 0, 3, 15, 26, 31, 29, 26, 27, 22, 17, 6, -3, 0),
          (0, 79, 156, 230, 280, 312, 324, 318, 311, 234, 181, 94, 0, 0, -6, -6, 4, 13, 21, 28, 28, 27, 25, 18, 8, 0),
          (0, -79, -140, -191, -221, -242, -251, -249, -231, -197, -150, -86, 0, 0, 3, 6, 15, 30, 40, 48, 53, 50, 44, 30, 12, 0))}
# A man trying to hold a camera still: "The Closeup" of Ian Hubert / Nathan Vegdahl's Camera Shakify (CC0), slow drift and sensor jitter filtered out. A sample every 7 film frames, looped:
# right, up, back (0.01 mm), then pitch, yaw, roll (0.001 degree)
CLOSEUP = ((118, 82, -56, -244, -266, -177, -103, -25, 43, 69, 124, 183, 191, 119, -68, -271, -320, -316, -250, -108, 44, 138, 207, 300, 289, 210, 139, 45, -76, -168, -155, -116, -33, 1, 58, 35, -9, -77, -131, -131, -43, 49, 58, 75, 107, 82, 46, 9, -35, -45, -59, -37, 22, 73, 118, 142, 204, 204, 89, -42, -91, -108, -118, -148, -195, -249, -267, -272, -220, -106, 28, 106, 171, 202, 141),
          (19, 29, 36, -4, -98, -161, -99, -55, -14, 61, 24, 29, 32, 8, 7, 62, 71, 58, 38, -17, -67, -45, -62, -113, -75, -19, -75, -81, -13, 54, 122, 157, 127, 95, 95, 120, 28, -73, -48, -71, -66, -42, -7, 33, 14, 4, -1, 27, 66, 92, 70, 41, 20, -40, -78, -85, -122, -206, -183, -70, 33, 90, 126, 134, 103, 83, -3, -64, -63, -32, -36, -1, -9, -49, -15),
          (-132, -4, 112, 30, -185, -421, -479, -486, -303, -21, 227, 363, 418, 385, 320, 268, 177, 39, -153, -278, -322, -341, -369, -325, -209, -84, -24, 27, 62, 100, 171, 157, 149, 17, -11, -4, -11, -15, -37, -95, -124, -95, 31, 205, 339, 369, 275, 149, 30, -51, -93, -118, -150, -160, -138, -94, -76, -102, -85, -54, 3, 89, 24, -21, 31, 78, 51, 27, 52, 66, 20, -34, -126, -212, -165),
          (11, -33, -33, -136, -127, -95, 108, 287, 307, 292, 209, 81, -28, -119, -183, -166, -151, -130, -85, -65, -56, -47, -48, -87, -96, -65, -108, -132, -95, 54, 208, 436, 450, 386, 273, 218, 100, -99, -148, -131, -74, -16, 5, -5, -50, -84, -95, -58, 37, 99, 71, 34, 20, 3, -36, -51, -81, -138, -155, -79, 17, 81, 114, 136, 112, 85, 11, -56, -74, -59, -19, 25, 83, 91, 75),
          (55, 72, 72, 94, 122, 117, 125, 125, 118, 50, -22, -40, -6, 31, 52, 59, 36, 5, -30, -82, -140, -159, -142, -94, -17, 50, 84, 122, 139, 148, 136, 141, 163, 158, 129, 93, 66, 32, 2, -27, -34, -36, -30, -36, -39, -30, -18, -14, -2, -34, -53, -87, -109, -92, -50, -50, -44, -31, -41, -16, 20, 13, -8, -30, -47, -86, -109, -101, -88, -69, -53, -47, -58, -55, -22),
          (101, 159, 0, -43, 0, -23, 9, 37, 108, 190, 239, 204, 130, 57, 25, 23, 13, 17, 10, -23, -48, -43, -38, -59, -75, -95, -103, -100, -83, -50, -19, -36, -20, -23, -25, -21, 19, 104, 141, 111, 23, -63, -67, -58, -61, -45, -33, -26, -18, 14, 86, 107, 63, 8, -18, -14, -31, -66, -76, -73, -62, -51, -57, -43, 18, 70, 102, 96, 82, 21, -64, -129, -203, -228, -117))


def surface(x, y):
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if v < -W.FOYER[1] or (-u > W.HALL_X[1] and v < 0):
        return "wood"
    if v < .02:
        return "tile"
    if W.STEPS[0] < u < W.STEPS[1] and v < .90:
        return "stairs"
    return "puddle" if y > 3.55 and x > -2.6 else "stone"


REACH, HIP_HW = .8820, .092                                   # hip to ankle with a soft knee; half pelvis


def heel(track, hip, hs):
    """Boot pitch about the ball of the foot (degrees). A trailing boot peels off the ground
    exactly as far as the leg needs, so hip and thigh never part. Returns the pitch and
    whatever gap is left, per side."""
    pit, gap = {}, {}
    grid = np.radians(np.arange(0, 66, 1.0))
    ay, az = .138 - .138 * np.cos(grid) + .09 * np.sin(grid), .138 * np.sin(grid) + .09 * np.cos(grid)
    for sd, F in track.items():
        h = hip + np.stack([np.sin(hs) * HIP_HW * sd, -np.cos(hs) * HIP_HW * sd, 0 * hs], 1)
        t = F[:, 4]
        base = np.where(t > 0, 20 * np.sin(np.pi * t) * (1 - .6 * t), 0)
        A = np.stack([F[:, 0:1] + np.cos(F[:, 3:4]) * ay, F[:, 1:2] + np.sin(F[:, 3:4]) * ay, F[:, 2:3] + .004 + az], 2)
        D = np.linalg.norm(A - h[:, None], axis=2)
        ok = D <= REACH
        need = np.where(ok.any(1), np.degrees(grid[ok.argmax(1)]), np.degrees(grid[D.argmin(1)]))
        w = np.maximum(need, base)
        soft = _smooth(np.max([np.roll(w, q) for q in (-2, -1, 0, 1, 2)], 0), 1.2)      # ease in and out of the peel
        pit[sd] = np.where(w > .5, np.maximum(w, soft), np.where(F[:, 4] > 0, soft, np.where(soft > 1.5, soft, 0)))
        pit[sd][W.PLANTED[0] - 1:W.PLANTED[1]] = 0
        pit[sd][:W.SEAT["draw"][sd < 0][1]] = pit[sd][W.SEAT["lift"][sd][0] - 1:] = 0      # soles flat on the stool, and on the way off it and on to it
        g = np.radians(pit[sd])
        a = np.stack([F[:, 0] + np.cos(F[:, 3]) * (.138 - .138 * np.cos(g) + .09 * np.sin(g)), F[:, 1] + np.sin(F[:, 3]) * (.138 - .138 * np.cos(g) + .09 * np.sin(g)), F[:, 2] + .004 + .138 * np.sin(g) + .09 * np.cos(g)], 1)
        gap[sd] = np.maximum(np.linalg.norm(a - h, axis=1) - .886, 0)
    return pit, gap


def plan():
    fr = np.arange(1, N + 1, dtype=float)
    x, y, z = (_through(fr, _pchip, W.CAM, i, s) for i, s in ((1, 5.0), (2, 5.0), (3, 4.0)))
    hd, pt, ro = _through(fr, _spline, W.HEADING, 1, 6.5, 3), _through(fr, _pchip, W.PITCH, 1, 5.0, 4), _through(fr, _pchip, W.ROLL, 1, 4.0, 5)
    for f, r in W.MARKS.items():                              # he never stops for a still, but his eyes do: for a beat they rest on what is in front of them while the walk goes on (except f355, which glides uninterrupted out of the kitchenette turn into the hallway)
        if f == 355:
            continue
        w = _ramp(1 - np.maximum(np.abs(fr - f) - 2, 0) / W.GAZE)
        hd, pt = hd + w * (r[3] - hd), pt + w * (r[4] - pt)
    # pelvis/ankle line: under the eye, except that a bowing or leaning head travels while the body stays
    Q, (a, b), (k0, k1) = W.SEAT, W.LOOKDOWN, W.PLANTED
    k0, k1 = k0 - 1, k1 - 1
    kerb = _ramp((fr - k0 + 13) / 14) * (1 - _ramp((fr - k1 - 1) / 14))
    kerb[k0:k1 + 1] = 1
    k, lx, ly = zip(*W.LEAN)
    lx, ly = _pchip(fr, k, lx), _pchip(fr, k, ly)
    lx, ly = W.U[0] * lx - W.V[0] * ly, W.U[1] * lx - W.V[1] * ly
    under = lambda x, y, h: ((x - np.cos(np.radians(h)) * EYE_FWD + lx) * (1 - kerb) + W.STANCE[0] * kerb, (y - np.sin(np.radians(h)) * EYE_FWD + ly) * (1 - kerb) + W.STANCE[1] * kerb)
    bx, by = under(x, y, hd)
    spd = np.hypot(np.gradient(bx), np.gradient(by)) * W.FPS
    rise = np.clip((fr - Q["rise"][0]) / (Q["rise"][1] - Q["rise"][0]), 0, 1)
    sit = np.clip((fr - Q["sit"][0]) / (Q["sit"][1] - Q["sit"][0]), 0, 1)
    seated = np.maximum(1 - rise ** 2 * (3 - 2 * rise), sit ** 2 * (3 - 2 * sit))
    spd = np.where((fr < Q["rise"][1]) | (fr > Q["sit"][0] - 8), 0, spd)

    def seat_foot(side, which):
        px, off, toe = (Q["rest"][side], Q["feet"][1], Q["toe"][side]) if which == "feet" else (*Q["back"], 6 if side < 0 else -8)
        q = W.home(px, Q["hip"][1] - side * off)              # facing +X: right boot is at -Y
        return q[0], q[1], W.THETA + math.radians(180 + toe)
    hs = np.radians(_smooth(hd, 4))
    for w, h in ((kerb, math.radians(450.0)), (1 - _ramp((fr - Q["draw"][1][1] + 8) / 28), W.THETA + math.pi), (_ramp((fr - Q["sit"][0] - 2) / 22), W.THETA + math.pi)):      # square to the kerb, square in the chair
        hs = hs * (1 - w) + h * w

    def ideal(side, f):
        f = int(np.clip(f, 0, N - 1))
        if f + 1 >= Q["sit"][0] + 2:
            return seat_foot(side, "back")
        lat, stag, toe = LATERAL * side, 0.0, (-4 if side > 0 else 6)
        if k0 - 14 <= f <= k1:                                # relaxed uneven stance at the kerb, feet as far apart as in Gold Shot 02 and toes a little out (the last of the boot itself curves a few degrees in)
            lat, stag, toe = (.150, .045, -12.0) if side > 0 else (-.188, -.045, 10.5)
        h, toe = hs[f], math.radians(toe)
        return bx[f] + math.sin(h) * lat + math.cos(h) * stag, by[f] - math.cos(h) * lat + math.sin(h) * stag, h + toe

    # Footsteps come off the distance walked, not the clock: one step is one unit of phase, its boot stands under the hip at the whole number and lands a little
    # under half a step before that, so every leg swings evenly fore and aft. On the stairs the whole numbers are the treads themselves.
    stand = _smooth(np.clip((.42 - spd) / .34, 0, 1), 7.0)     # hips ride low while walking, full height at rest
    crouch = .734 - .066 * stand
    go_ = np.stack([np.gradient(bx), np.gradient(by)], 1)
    onward = (go_[:, 0] * np.cos(hs) + go_[:, 1] * np.sin(hs)) / np.maximum(np.hypot(*go_.T), 1e-6)      # 1 = walking the way he faces, -1 = backing away
    L = _smooth((PACE[0] + PACE[1] * np.minimum(spd, 1.6)) * (PACE[3] + (1 - PACE[3]) * np.clip(onward, 0, 1)), 6)
    walked = np.r_[0, np.cumsum(np.hypot(np.diff(bx), np.diff(by)))]
    out = bx * W.V[0] + by * W.V[1]                            # how far out of the wall his hips are
    foot = {sd: [(-99, seat_foot(sd, "feet")), (Q["draw"][n_][1] - 1, seat_foot(sd, "back"))] for n_, sd in enumerate((1, -1))}      # (contact frame, (x, y, yaw))
    swing = {sd: [0, Q["draw"][n_][1] - Q["draw"][n_][0]] for n_, sd in enumerate((1, -1))}
    stops = [f for f, g in zip(W.CAM, W.CAM[1:]) if f[1:3] == g[1:3] and k1 < f[0] < Q["sit"][0]]
    legs, last = [(Q["rise"][1] - 6, W.WAIT[0] - 1, ()), (W.WAIT[1] - 1, k0, TREADS[0]), (k1, stops[0][0] - 1, ()), (stops[-1][0] + 9, Q["sit"][0] + 1, TREADS[1])], -1      # from standing to standing: first frame, last, stairs on the way
    for i0, i1, stairs in legs:
        raw = np.r_[0, np.cumsum(np.diff(walked[i0:i1 + 1]) / L[i0 + 1:i1 + 1])]
        at, no = [0.0], [0]
        for q in stairs:                                      # the frame his hips pass over each tread
            i = int(np.argmax((out[i0:i1 + 1] >= q) if stairs[-1] > stairs[0] else (out[i0:i1 + 1] <= q)))
            no.append(max(1, round(raw[i])) if len(no) == 1 else no[-1] + 1); at.append(raw[i])
        left = raw[-1] - at[-1]
        need_left = i1 in (W.WAIT[0] - 1, Q["sit"][0] + 1)    # left boot arrives last at the door wait (so the step out begins on the right) and at the armchair (first back up on the stool)
        no.append(no[-1] + min((q for q in range(1, 40) if not need_left or (no[-1] + q) % 2 == (last < 0)), key=lambda q: abs(q - left))); at.append(raw[-1])
        ph = np.interp(raw, at, no) + np.arange(len(raw)) * 1e-9
        n_ = no[-1]
        when = lambda q: i0 + float(np.interp(q, ph, np.arange(len(ph))))
        sd0 = -last                                           # left, right, left: a stop does not make him change feet
        c_ = i0
        for q in range(1, n_ + 2):                            # the last step only brings the other boot alongside
            sd = sd0 * (1 if q % 2 else -1)
            c0 = int(round(when(q - PACE[4]))) if q <= n_ else min(i1, max(c_ + 12, int(round(when(n_ - .02)))))
            c0 = max(c0, c_ + 9)
            d = min(max(PACE[2], round(.8 * (c0 - c_))) if c0 - c_ < 34 else PACE[2], c0 - c_ + (-2 if q > 1 else 4))
            foot[sd].append((c0, tread(ideal(sd, when(min(q, n_)) if q < n_ else i1)))); swing[sd].append(max(7, d))
            c_, last = c0, sd
    falls = sorted((c0, sd, *q[:2], ground_z(*q[:2])) for sd in foot for c0, q in foot[sd][1:])
    for sd, (u, v) in Q["lift"].items():                      # and in the end the feet go back up on the stool, left and then right
        foot[sd].append((v - 1, seat_foot(sd, "feet"))); swing[sd].append(v - u)
    track = {sd: np.zeros((N, 5)) for sd in (-1, 1)}          # x, y, z, yaw, swing phase
    stool = W.HALL_Z + Q["stool"]
    for sd in (-1, 1):
        L = foot[sd]
        for n_, (c0, q) in enumerate(L):
            z1 = ground_z(*q[:2])
            c1 = L[n_ + 1][0] if n_ + 1 < len(L) else N + 99
            d = swing[sd][n_ + 1] if n_ + 1 < len(L) else 0
            track[sd][max(0, c0):max(0, min(N, c1 - d))] = (*q[:2], z1, q[2], 0)
            if n_ + 1 < len(L):
                p1 = L[n_ + 1][1]
                z2, st = ground_z(*p1[:2]), math.dist(q[:2], p1[:2])
                for f in range(max(0, c1 - d), min(N, c1)):
                    t = (f - (c1 - d)) / d
                    e = t * t * (3 - 2 * t)
                    turn = e
                    if stool in (z1, z2):                     # on to the stool it rises before it travels, off it it travels before it drops
                        up_ = z2 > z1
                        a_, b_, c_, d_, h_ = STOOL[up_]
                        e, z_f = _ramp((t - a_) / b_), z1 + (z2 - z1) * _ramp((t - c_) / d_) + h_ * math.sin(math.pi * t)
                    elif abs(z1 - z2) > .02:                  # stairs: up first and then forward, or forward first and then down
                        ease_ = lambda a: min(1.0, max(0.0, a)) ** 2 * (3 - 2 * min(1.0, max(0.0, a)))
                        up_, z_lo, z_hi = (t, z1, z2) if z2 > z1 else (1 - t, z2, z1)
                        c_, r_ = STAIR[:2] if z2 > z1 else STAIR[2:4]      # coming down, the heel must be past the nosing before it drops
                        e = ease_((up_ - c_) / (1 - c_)) if z2 > z1 else 1 - ease_((up_ - c_) / (1 - c_))
                        turn = e
                        over_ = STAIR[4] + .08 * max(0, st - .7)      # the further the step carries, the higher it goes over the edge
                        z_f = z_lo + (z_hi - z_lo + over_) * ease_(up_ / r_) - over_ * ease_((up_ - .62) / .38)
                    else:
                        z_f = z1 + (.045 + .055 * min(1, st)) * math.sin(math.pi * t)
                    track[sd][f] = (*(q[i] * (1 - e) + p1[i] * e for i in range(2)), z_f, q[2] * (1 - turn) + p1[2] * turn, max(t, 1e-3))
    # --- gait layer, phase-locked to the contacts and gated by speed --------------------
    gate = _smooth(np.clip((spd - .14) / .40, 0, 1), 5.0) * (1 - seated)
    gate[k0:k1 + 1] = 0
    near = np.max([_ramp(1 - np.abs(fr - f) / 16) for f in W.MARKS], 0)      # 1 on a hero beat
    ahead, bob, sway, dip, roll, sweep = (np.zeros(N) for _ in range(6))
    seen = {-1: 0, 1: 0}
    walk = [q for q in falls if q[0] >= Q["rise"][1] - 6]
    for q, r in zip(walk, walk[1:]):
        a_, b_, sd = q[0], r[0], q[1]                         # from this boot taking the weight to the other one landing
        if not 8 <= b_ - a_ <= 38:
            continue
        rec = np.array(TRUDGE[sd][seen[sd] % len(TRUDGE[sd])]) / 1000
        seen[sd] += 1
        n_ = b_ - a_
        p, g_, st = np.arange(n_ + 1) / n_, 1.06 if sd > 0 else .96, 1.28 if surface(*q[2:4]) == "stairs" else 1.0      # he favours one leg, and stairs cost more
        k_ = np.linspace(0, 1, 13)
        hold = -.22 * g_ * np.cos(2 * np.pi * (p - .15))      # the pace sags as each boot takes the weight and is made up over the straight leg
        hold = np.cumsum(hold - hold.mean()) / n_
        hold -= hold[0] + (hold[-1] - hold[0]) * p
        ahead[a_:b_] = (n_ * np.clip(.25 * np.interp(p, k_, rec[:13]) + .75 * hold, -.055, .055))[:-1]
        bob[a_:b_] = (st * (.20 * np.interp(p, k_, rec[13:]) - .85 * (.0098 * g_ * np.cos(2 * np.pi * (p - .18)) + .0020 * np.sin(4 * np.pi * (p - .18)))))[:-1]
        nod = -.18 * g_ * st * (.5 + .5 * np.cos(2 * np.pi * (p - .18)))
        dip[a_:b_] = (nod - nod.mean())[:-1]
        over = sd * g_ * np.sin(np.pi * p)[:-1]               # hips drift over the loaded foot, and the head tips and swings a little after them
        sway[a_:b_], roll[a_:b_], sweep[a_:b_] = .013 * over, .32 * over, -.26 * over
    ahead = _smooth(ahead * gate, 2.5) * (1 - near)
    bob, dip = _smooth(bob * gate, 2.8), _smooth(dip * gate, 3.2)
    sway, roll, sweep = (_smooth(v * gate, 3.4) for v in (sway, roll, sweep))
    x, y, z, pt = (np.interp(fr + ahead, fr, v) for v in (x, y, z, pt))      # strides surge the body along the path, while head yaw turns smoothly without heel-strike lurches
    bx, by = under(x, y, hd)
    bow = _ramp((1.62 - z) / .157) * ((fr >= a) & (fr <= b))      # who bends over his own feet puts his seat back and stands on straight legs: the knees go behind the ankles and leave boots and hems in sight
    hip = np.stack([bx - np.cos(hs) * .26 * bow, by - np.sin(hs) * .26 * bow, z * (1 - kerb) + 1.62 * kerb - crouch + bob - .005 * bow], 1)
    hs = hs + math.radians(12) * bow                          # the right boot stands ahead, so the right hip does too, or the left knee would have to bend for it
    chair = np.array(W.home(*Q["hip"][:2], W.HALL_Z + Q["hip"][2]))
    hip = hip * (1 - seated[:, None]) + chair * seated[:, None]
    for _ in range(9):                                        # a long stride lets the pelvis down as far as the legs ask, and no further
        pitch, gap = heel(track, hip, hs)
        short = np.maximum(gap[-1], gap[1])
        if short.max() < 1e-6:
            break
        hip[:, 2] -= _smooth(np.max([np.roll(short, q) for q in range(-4, 5)], 0) * 1.3 + 2e-4 * (short > 0), 2.0)
    # the cab goes by and his head goes after it, faster than his body would; 24 degrees either side of a look down the road is as far as it follows
    from . import drive
    cab = drive.track("TX3")
    to = np.degrees(np.unwrap(np.arctan2(cab["y"] - y, cab["x"] - x))) + 360
    w0, w1, w2, w3 = W.WHIP
    whip = _smooth(np.where(fr < w2, _ramp((fr - w0) / (w1 - w0)), 1 - _ramp((fr - w2) / (w3 - w2))), 1.3)
    hd = hd + whip * (394 + 24 * np.tanh((to - 394) / 24) - hd)
    turn = np.gradient(hd)                                    # big turns arc: the head dips and tips into them
    calm = _ramp((fr - a + 16) / 14) * (1 - _ramp((fr - b + 9) / 14))      # bowed over the water he holds his breath
    go, rest = _shaken(N)
    T = go * gate[:, None] + rest * (1 - gate[:, None])
    q = fr / W.FPS
    br = .0024 * (np.sin(2 * np.pi * q * .22) + .22 * np.sin(2 * np.pi * q * .44 + .5))
    c, s = np.cos(np.radians(hd)), np.sin(np.radians(hd))
    lat, fwd = (sway + T[:, 0]) * (1 - kerb), T[:, 2] * (1 - kerb)
    cam = np.stack([x + s * lat + c * fwd, y - c * lat + s * fwd, z + bob + br + T[:, 1] * (1 - calm), hd + sweep + T[:, 4] * (1 - .8 * calm),
                    pt - 2 * whip + dip - _smooth(.14 * np.clip(np.abs(turn) / 6, 0, 1), 3) + T[:, 3] * (1 - .8 * calm), ro + roll - _smooth(.24 * np.clip(turn, -8.5, 8.5), 3) + T[:, 5] * (1 - .8 * calm)], 1)
    for f, r in W.MARKS.items():                              # what the footfall adds (millimetres) is eased out over half a second either side of a hero beat
        cam = cam + _ramp(1 - np.abs(fr - f) / 18)[:, None] * (np.array(r) - cam[f - 1])
    splay = {sd: np.maximum(1 - _ramp((fr - u) / (v - u + 14)), _ramp((fr - m + 4) / (n_ - m + 6))) for sd, (u, v) in ((1, Q["draw"][0]), (-1, Q["draw"][1])) for m, n_ in (Q["lift"][sd],)}      # knees fall outward only while the feet are up
    return dict(pitch=pitch, hip_gap=gap, cam=cam, base=np.stack([x, y, z, hd, pt, ro], 1), pelvis=np.stack([bx, by, hs], 1), hip=hip, seated=seated, splay=splay, speed=spd, feet=track, falls=falls, gate=gate, bob=bob, blink=blink_curve())


_plan = None


def get():
    global _plan
    if _plan is None:
        _plan = plan()
    return _plan


if __name__ == "__main__":
    p = get()
    for nm, (a, b) in (("look-down", W.LOOKDOWN), ("planted", W.PLANTED)):
        for sd in (-1, 1):
            t = p["feet"][sd][a - 1:b]
            print(nm, "slide mm", sd, round(float(np.ptp(t[:, 0]).max() + np.ptp(t[:, 1]).max()) * 1000, 4), "ankle", np.round(t[0, :2], 3))
    print("falls", len(p["falls"]), "max speed %.2f" % p["speed"].max(), "at", int(p["speed"].argmax()) + 1, "cadence frames", np.diff([f for f, *_ in p["falls"]]))
    print("bob mm +-%.1f" % (np.abs(p["bob"]).max() * 1000), "hip gap mm %.3f" % (max(g.max() for g in p["hip_gap"].values()) * 1000))
    for f, r in W.MARKS.items():
        d = p["cam"][f - 1] - np.array(r)
        print(f, "hero error mm/deg", np.round(d[:3] * 1000, 1), np.round(d[3:], 2), "gate %.2f" % p["gate"][f - 1])
    st = [math.dist(q[2:4], r[2:4]) for q, r in zip(p["falls"], p["falls"][2:])]
    print("stride max %.2f" % max(st))
