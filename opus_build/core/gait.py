"""The walker: base camera path, footstep plan and gait, as pure numpy.

One plan feeds everything: the POV camera (bob/sway/roll locked to the footfalls),
the boots in modules/body.py and the audio timeline export. A planted foot is a
constant in the plan, so it cannot slide.
"""
import math
import numpy as np
from . import world as W

N = W.FRAMES
STEP_T, LATERAL = 13, .098                                    # swing frames, half stance width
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


def ground_z(x, y):
    """Floor height under a boot: hall, three stone steps, pavement."""
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if v < .02:
        return W.HALL_Z
    if -.86 < u < 1.18 and v < .90:
        return W.HALL_Z * (1 - (math.floor(v / .30) + 1) / 3) if v >= .30 else W.HALL_Z * 2 / 3 if v > .28 else W.HALL_Z
    return 0.0


def surface(x, y):
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if v < -W.FOYER[1]:
        return "wood"
    if v < .02:
        return "tile"
    if -.86 < u < 1.18 and v < .90:
        return "stairs"
    return "puddle" if y > 3.55 and x > -2.6 else "stone"


def plan():
    fr = np.arange(1, N + 1, dtype=float)
    K = W.cam_keys()
    k = [r[0] for r in K]
    P = [_smooth(_hermite(fr, k, [r[i] for r in K]), 2.4) for i in range(1, 7)]
    x, y, z, hd, pt, ro = P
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
    hs = np.radians(_smooth(hd, 4))
    hs[f0:f1 + 1] = np.radians(450.0)

    def ideal(side, f):
        f = int(np.clip(f, 0, N - 1))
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
    foot = {sd: [(-99, ideal(sd, 0))] for sd in (-1, 1)}      # (contact frame, x, y, yaw)
    marks = sorted([(c0, h_, "walk") for c0, h_ in con] + [(a_ + 3 + 11 * q, 0, "settle") for a_, _ in stops for q in (0, 1)])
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
    q = fr / W.FPS
    calm = np.sin(2 * np.pi * q * .24), np.sin(2 * np.pi * q * .17 + 1.3), np.sin(2 * np.pi * q * .31 + .7)
    x2 = x + s * sway + .0022 * calm[1] * s
    y2 = y - c * sway - .0022 * calm[1] * c
    return dict(cam=np.stack([x2, y2, z + bob + .0030 * calm[0], hd + .10 * calm[1], pt + dip + .12 * calm[2], ro + roll], 1), base=np.stack([x, y, z, hd, pt, ro], 1),
                pelvis=np.stack([bx, by, hs], 1), speed=spd, feet=track, falls=falls, gate=gate, bob=bob)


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
    for f in W.SHOTS + W.INTERIOR:
        r = np.array(W.cam_at(f)); d = p["cam"][f - 1] - r
        print(f, "hero error mm/deg", np.round(d[:3] * 1000, 1), np.round(d[3:], 2), "gate %.2f" % p["gate"][f - 1])
    st = [math.dist(q[2:4], r[2:4]) for q, r in zip(p["falls"], p["falls"][2:])]
    print("stride max %.2f" % max(st))
