"""The walker: base camera path, footstep plan and gait, as pure numpy.

One plan feeds everything: the POV camera (bob/sway/roll locked to the footfalls),
the boots in modules/body.py and the audio timeline export. A planted foot is a
constant in the plan, so it cannot slide.
"""
import math
import numpy as np
from . import world as W

N = W.FRAMES
STEP_T, LATERAL = 15, .098                                    # swing frames, half stance width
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


def _gaze(fr, k, v, thresh=6.0):
    """Head/eye angle through keys: every sizeable shift is a gaze-led turn that starts a
    touch early, peaks fast, overshoots ~3 % and settles, blended with the smooth
    pursuit curve so chained turns still flow. Exact at the keys."""
    base = _hermite(fr, k, v)
    out = base.copy()
    for a, b, p, q in zip(k[:-1], k[1:], v[:-1], v[1:]):
        if abs(q - p) < thresh or b - a < 8:
            continue
        m = (fr >= a) & (fr <= b)
        t = (fr[m] - a) / (b - a)
        u = np.clip((t - .02) / .66, 0, 1)
        e = u ** 3 * (10 - 15 * u + 6 * u * u)
        e = e + .032 * np.sin(np.pi * np.clip((t - .60) / .40, 0, 1)) ** 2 - .012 * np.sin(np.pi * np.clip(t / .16, 0, 1)) ** 2
        out[m] = .45 * base[m] + .55 * (p + (q - p) * e)
    return out


def _pink(n, seed, lo=.05, hi=1.6):
    """Slow 1/f drift, unit variance."""
    r = np.random.default_rng(seed)
    f = np.fft.rfftfreq(n, 1 / W.FPS)
    a = np.where((f > lo) & (f < hi), 1 / np.maximum(f, lo), 0) * np.exp(2j * np.pi * r.random(len(f)))
    x = np.fft.irfft(a, n)
    return x / x.std()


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
    """Floor height under a boot: footstool, hall, three stone steps, pavement."""
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if abs(-u - W.SEAT["feet"][0]) < .19 and abs(-v - W.SEAT["hip"][1]) < .22:
        return W.HALL_Z + W.SEAT["stool"]
    if v < .02:
        return W.HALL_Z
    if W.STEPS[0] < u < W.STEPS[1] and v < .90:
        return W.HALL_Z * (1 - (math.floor(v / .30) + 1) / 3) if v >= .30 else W.HALL_Z * 2 / 3 if v > .28 else W.HALL_Z
    return 0.0


def surface(x, y):
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if v < -W.FOYER[1] or (-u > W.HALL_HW and v < 0):
        return "wood"
    if v < .02:
        return "tile"
    if W.STEPS[0] < u < W.STEPS[1] and v < .90:
        return "stairs"
    return "puddle" if y > 3.55 and x > -2.6 else "stone"


def plan():
    fr = np.arange(1, N + 1, dtype=float)
    K = W.cam_keys()
    k = [r[0] for r in K]
    x, y, z, ro = (_smooth(_hermite(fr, k, [r[i] for r in K]), 2.4) for i in (1, 2, 3, 6))
    hd, pt = (_smooth(_gaze(fr, k, [r[i] for r in K]), 1.7) for i in (4, 5))
    turn = np.gradient(hd)                                   # big turns arc: the head dips and tips into them
    pt = pt - 1.1 * np.clip(np.abs(turn) / 4, 0, 1) * (np.abs(turn) > .4)
    ro = ro - .7 * np.clip(turn / 4, -1, 1)
    pt, ro = _smooth(pt, 3), _smooth(ro, 4)
    # pelvis/ankle line: under the eye, except that a bowing head travels while the body stays
    c, s = np.cos(np.radians(hd)), np.sin(np.radians(hd))
    bx, by = x - c * EYE_FWD, y - s * EYE_FWD
    a, b = W.LOOKDOWN
    f0, f1 = a - 1, b - 1
    w = np.clip(np.minimum((fr - (a - 14)) / 14, ((b + 14) - fr) / 14), 0, 1)
    w = w * w * (3 - 2 * w)
    bx, by = bx * (1 - w) + W.STANCE[0] * w, by * (1 - w) + W.STANCE[1] * w
    bx, by = _smooth(bx, 2.0), _smooth(by, 2.0)
    bx[f0:f1 + 1], by[f0:f1 + 1] = W.STANCE
    spd = np.hypot(np.gradient(bx), np.gradient(by)) * W.FPS
    Q = W.SEAT
    rise = np.clip((fr - Q["rise"][0]) / (Q["rise"][1] - Q["rise"][0]), 0, 1)
    sit = np.clip((fr - Q["sit"][0]) / (Q["sit"][1] - Q["sit"][0]), 0, 1)
    seated = np.maximum(1 - rise ** 2 * (3 - 2 * rise), sit ** 2 * (3 - 2 * sit))
    spd = np.where((fr < Q["rise"][1]) | (fr > Q["sit"][0] - 8), 0, spd)

    def seat_foot(side, which):
        px, off = Q[which]
        q = W.home(px, Q["hip"][1] - side * off)              # facing +X: right boot is at -Y
        return q[0], q[1], W.THETA + math.radians(180 + (5 if side < 0 else -7))
    hs = np.radians(_smooth(hd, 4))
    hs[f0:f1 + 1] = np.radians(450.0)

    def ideal(side, f):
        f = int(np.clip(f, 0, N - 1))
        if f + 1 >= Q["sit"][0] - 10:
            return seat_foot(side, "back")
        lat, stag = LATERAL * side, 0.0
        if f0 - 26 <= f <= f1 + 10:                           # relaxed uneven stance at the kerb
            lat, stag = (.115 if side > 0 else -.135), (.045 if side > 0 else -.045)
        h = hs[f]
        toe = math.radians(-4 if side > 0 else 6)
        return bx[f] + math.sin(h) * lat + math.cos(h) * stag, by[f] - math.cos(h) * lat + math.sin(h) * stag, h + toe

    # contacts fall on whole steps of travelled phase; step length grows with pace
    turn = np.abs(np.gradient(hs))
    phase = np.cumsum(spd / W.FPS / (.40 + .24 * spd) + .55 * turn * (spd < .6))
    halt = spd < .14
    stops, f = [], 0                                          # sustained standstills
    while f < N:
        if halt[f]:
            e = f
            while e < N and halt[e]:
                e += 1
            if e - f > 20:
                stops.append((f, e))
            f = e
        f += 1
    con, side = [], 1
    for k in range(1, int(phase[-1]) + 1):
        c0 = int(np.searchsorted(phase, k))
        c1 = int(min(N - 1, np.searchsorted(phase, k + 1)))
        if any(a_ - 5 <= c0 <= b_ + 6 for a_, b_ in stops):
            continue
        con.append((c0, min(14, .5 * (c1 - c0))))
    foot = {sd: [(-99, seat_foot(sd, "feet")), (Q["draw"][n_][1], seat_foot(sd, "back"))] for n_, sd in enumerate((1, -1))}      # (contact frame, (x, y, yaw))
    marks = sorted([(c0, h_, "walk") for c0, h_ in con] + [(a_ + 3 + 11 * q, 0, "settle") for a_, _ in stops if a_ > 0 for q in (0, 1)])
    for c0, h_, tag in marks:
        c0 = min(N - 1, c0)
        tgt = {sd: ideal(sd, c0 + h_ + (6 if tag == "settle" else 0)) for sd in (-1, 1)}
        side = -side
        if tag == "settle":
            if math.dist(foot[side][-1][1][:2], tgt[side][:2]) < .02:
                side = -side
            if math.dist(foot[side][-1][1][:2], tgt[side][:2]) < .02:
                continue
        elif c0 - foot[side][-1][0] < 9:                      # that boot has only just landed
            side = -side
            continue
        foot[side].append((c0, tgt[side]))
    track = {sd: np.zeros((N, 5)) for sd in (-1, 1)}          # x, y, z, yaw, swing phase
    falls = sorted((c0, sd, *q[:2], ground_z(*q[:2])) for sd in foot for c0, q in foot[sd][1:])
    for sd in (-1, 1):
        L = foot[sd]
        for n_, (c0, q) in enumerate(L):
            z1 = ground_z(*q[:2])
            c1 = L[n_ + 1][0] if n_ + 1 < len(L) else N + 99
            d = min(STEP_T, c1 - max(c0, -30) - 3) if n_ + 1 < len(L) else 0
            track[sd][max(0, c0):max(0, min(N, c1 - d))] = (*q[:2], z1, q[2], 0)
            if n_ + 1 < len(L):
                p1 = L[n_ + 1][1]
                z2, st = ground_z(*p1[:2]), math.dist(q[:2], p1[:2])
                for f in range(max(0, c1 - d), min(N, c1)):
                    t = (f - (c1 - d)) / d
                    e = t * t * (3 - 2 * t)
                    lift = max(z1, z2) - (z1 * (1 - e) + z2 * e) + .075 if abs(z1 - z2) > .02 else .045 + .055 * min(1, st)
                    track[sd][f] = (*(q[i] * (1 - e) + p1[i] * e for i in range(2)), z1 * (1 - e) + z2 * e + lift * math.sin(math.pi * t), q[2] * (1 - e) + p1[2] * e, max(t, 1e-3))
    # --- gait layer, phase-locked to the contacts and gated by speed --------------------
    gate = _smooth(np.clip((spd - .15) / .45, 0, 1), 4.0)
    bob, sway, roll, dip = (np.zeros(N) for _ in range(4))
    C = [0] + [q[0] for q in falls] + [N - 1]
    S_ = [-falls[0][1]] + [q[1] for q in falls] + [-falls[-1][1]]
    for i in range(len(C) - 1):
        a_, b_ = C[i], max(C[i] + 1, C[i + 1])
        if b_ - a_ > 34:
            continue
        p = (np.arange(a_, b_) - a_) / (b_ - a_)
        bob[a_:b_] = -.018 * np.cos(2 * np.pi * p)            # low in double support, high over the stance leg
        sway[a_:b_] = .008 * S_[i] * np.sin(np.pi * p)        # hips drift over the loaded foot
        roll[a_:b_] = .38 * S_[i] * np.sin(np.pi * p)
        dip[a_:b_] = -.42 * np.exp(-((p - .10) / .10) ** 2)   # heel-strike nod
    bob, sway, roll, dip = (_smooth(v, 1.1) * gate for v in (bob, sway, roll, dip))
    # the vestibulo-ocular reflex cancels most rotation: the body bobs, the gaze holds
    roll, dip = .42 * roll, .36 * dip
    q = fr / W.FPS
    br = np.sin(2 * np.pi * q * .25) + .25 * np.sin(2 * np.pi * q * .5 + .6)
    n1, n2, n3, n4, n5 = (_pink(N, s_) for s_ in (3, 5, 7, 11, 13))
    still = 1 - .6 * gate                                     # weight shifts show when standing or seated
    lat = sway + .0034 * n1 * still
    fwd = .0030 * n2 * still
    x2, y2 = x + s * lat + c * fwd, y - c * lat + s * fwd
    z2 = z + bob + .0032 * br
    bow = np.zeros(N)
    eye = z.copy()                                            # hips ignore the bow of the head
    eye[f0:f1 + 1] = np.interp(np.arange(f0, f1 + 1), (f0 - 1, f1 + 1), (z[f0 - 1], z[f1 + 1]))
    bow[f0:f1 + 1] = np.clip((eye[f0:f1 + 1] - z[f0:f1 + 1]) / .12, 0, 1)
    hip = np.stack([bx - np.cos(hs) * .105 * bow, by - np.sin(hs) * .105 * bow, eye - .655], 1)
    chair = np.array(W.home(*Q["hip"][:2], W.HALL_Z + Q["hip"][2]))
    hip = hip * (1 - seated[:, None]) + chair * seated[:, None]
    return dict(cam=np.stack([x2, y2, z2, hd + .11 * n3 * still, pt + dip + .10 * n4 * still, ro + roll + .07 * n5], 1), base=np.stack([x, y, z, hd, pt, ro], 1),
                pelvis=np.stack([bx, by, hs], 1), hip=hip, seated=seated, speed=spd, feet=track, falls=falls, gate=gate, bob=bob, blink=blink_curve())


_plan = None


def get():
    global _plan
    if _plan is None:
        _plan = plan()
    return _plan


if __name__ == "__main__":
    p = get()
    a, b = W.LOOKDOWN
    for sd in (-1, 1):
        t = p["feet"][sd][a - 1:b]
        print("lookdown slide mm", sd, round(float(np.ptp(t[:, 0]).max() + np.ptp(t[:, 1]).max()) * 1000, 4), "ankle", np.round(t[0, :2], 3))
    print("falls", len(p["falls"]), "max speed %.2f" % p["speed"].max(), "at", int(p["speed"].argmax()) + 1, "cadence frames", np.diff([f for f, *_ in p["falls"]])[:30])
    print("bob mm +-%.1f" % (np.abs(p["bob"]).max() * 1000))
    for f in W.SHOTS + W.INTERIOR[1:]:
        r = np.array(W.cam_at(f)); d = p["cam"][f - 1] - r
        print(f, "hero error mm/deg", np.round(d[:3] * 1000, 1), np.round(d[3:], 2), "gate %.2f" % p["gate"][f - 1])
    st = [math.dist(q[2:4], r[2:4]) for q, r in zip(p["falls"], p["falls"][2:])]
    print("stride max %.2f" % max(st))
