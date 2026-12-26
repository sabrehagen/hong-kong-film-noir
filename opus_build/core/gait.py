"""The walker: base camera path, footstep plan and gait, as pure numpy.

One plan feeds everything: the POV camera (bob/sway/roll locked to the footfalls),
the boots in modules/body.py and the audio timeline export. A planted foot is a
constant in the plan, so it cannot slide.
"""
import math
import numpy as np
from . import shake, world as W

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
    """Floor height under a boot: footstool, hall, three stone steps, then the street as core/world.py defines it."""
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if abs(-u - W.SEAT["feet"][0]) < .19 and abs(-v - W.SEAT["hip"][1]) < .22:
        return W.HALL_Z + W.SEAT["stool"]
    if v < .02:
        return W.HALL_Z
    if W.STEPS[0] < u < W.STEPS[1] and v < .90:
        return W.HALL_Z * (1 - math.floor(v / .30) / 3)      # treads of 30 cm: landing, two thirds, one third
    return float(W.ground(x, y))


STAIR = [.200, .513, .126, .326, .070, 15]                      # swing up: forward starts, height reached; swing down: the same, mirrored; clearance; frames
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
        pit[sd][W.LOOKDOWN[0] - 1:W.LOOKDOWN[1]] = 0
        g = np.radians(pit[sd])
        a = np.stack([F[:, 0] + np.cos(F[:, 3]) * (.138 - .138 * np.cos(g) + .09 * np.sin(g)), F[:, 1] + np.sin(F[:, 3]) * (.138 - .138 * np.cos(g) + .09 * np.sin(g)), F[:, 2] + .004 + .138 * np.sin(g) + .09 * np.cos(g)], 1)
        gap[sd] = np.maximum(np.linalg.norm(a - h, axis=1) - .886, 0)
    return pit, gap


def plan():
    fr = np.arange(1, N + 1, dtype=float)
    K = W.cam_keys()
    k = [r[0] for r in K]
    x, y, z, ro = (_smooth(_hermite(fr, k, [r[i] for r in K]), 2.4) for i in (1, 2, 3, 6))
    glance = lambda v, G: np.where((fr >= G[0][0]) & (fr <= G[-1][0]), _smooth(np.interp(fr, *zip(*G)), 1.2), v)
    hd, pt = (_smooth(glance(_gaze(fr, k, [r[i] for r in K]), W.GLANCE[n]), 1.7) for i, n in ((4, "heading"), (5, "pitch")))
    turn = np.gradient(hd)                                   # big turns arc: the head dips and tips into them
    pt = pt - .35 * np.clip(np.abs(turn) / 4, 0, 1) * (np.abs(turn) > .4)
    ro = ro - .25 * np.clip(turn / 4, -1, 1)
    q = W.GLANCE["pitch"]
    pt = np.where((fr >= q[0][0]) & (fr <= q[-1][0]), _smooth(pt, 1.0), _smooth(pt, 3))      # the glance is smooth already: more would smear into the stills either side of it
    ro = _smooth(ro, 4)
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
        if f + 1 >= Q["sit"][0] + 2:
            return seat_foot(side, "back")
        lat, stag = LATERAL * side, 0.0
        if f0 - 26 <= f <= f1 + 10:                           # relaxed uneven stance at the kerb
            lat, stag = (.115 if side > 0 else -.135), (.045 if side > 0 else -.045)
        h = hs[f]
        toe = math.radians(-4 if side > 0 else 6)
        return bx[f] + math.sin(h) * lat + math.cos(h) * stag, by[f] - math.cos(h) * lat + math.sin(h) * stag, h + toe

    # Footsteps are planned event by event. The trailing boot leaves the ground when the pelvis
    # has carried far enough past it for the pace, or just before the leg would run out of reach;
    # it lands half a step ahead of where the body will be. Standing still, stray boots step in.
    stand = _smooth(np.clip((.42 - spd) / .34, 0, 1), 7.0)     # hips ride low while walking, full height at rest
    crouch = .734 - .066 * stand
    hipz = z - crouch
    trav = np.r_[0, np.cumsum(np.hypot(np.diff(bx), np.diff(by)))]
    foot = {sd: [(-99, seat_foot(sd, "feet")), (Q["draw"][n_][1], seat_foot(sd, "back"))] for n_, sd in enumerate((1, -1))}      # (contact frame, (x, y, yaw))
    swing = {sd: [0, Q["draw"][n_][1] - Q["draw"][n_][0]] for n_, sd in enumerate((1, -1))}
    busy, last = Q["rise"][1] - 6, 1                           # frame of the latest landing, side that landed

    def off(sd, f):                                           # drift of a planted boot from where that foot belongs now
        a, b = foot[sd][-1][1], ideal(sd, f)
        return math.hypot(a[0] - b[0], a[1] - b[1]) + .16 * abs(math.remainder(a[2] - b[2], 2 * math.pi))

    def stretch(sd, f):                                       # straight-line hip to ankle, heel peeled 42 degrees when trailing
        a, h = foot[sd][-1][1], hs[min(f, N - 1)]
        k = min(f, N - 1)
        lead = (a[0] - bx[k]) * math.cos(a[2]) + (a[1] - by[k]) * math.sin(a[2]) > 0
        fw, up = (0, .094) if lead else (.096, .163)
        return math.dist((a[0] + math.cos(a[2]) * fw, a[1] + math.sin(a[2]) * fw, ground_z(a[0], a[1]) + up), (bx[k] + math.sin(h) * HIP_HW * sd, by[k] - math.cos(h) * HIP_HW * sd, hipz[k]))
    f = busy
    while f < N - 18:
        f += 1
        if f0 - 2 <= f <= f1 + 1:                             # nothing moves during the look-down
            continue
        v = spd[f]
        L = .40 + .24 * v
        d = int(round(np.clip(.8 * L / max(v, .2) * W.FPS, 9, 15)))
        moving = v > .16 or trav[min(N - 1, f + 10)] - trav[f] > .05
        m, m2 = {sd: off(sd, f) for sd in (-1, 1)}, {sd: off(sd, f + 2) for sd in (-1, 1)}
        lim = {sd: next((q for q in range(1, 34) if stretch(sd, f + q) > REACH - .004), 34) for sd in (-1, 1)}      # frames of reach each boot has left
        first = min(lim, key=lambda q: (lim[q], -stretch(q, f + 2)))
        urgent = lim[first] <= 4 or (max(lim.values()) <= d + 3 and lim[first] <= 5)
        fresh = all(m2[sd] > m[sd] and m[sd] > .12 * L for sd in (-1, 1))                # nobody leads: setting off
        due = [sd for sd in (-1, 1) if m[sd] >= (.46 * L if moving else .045) and (m2[sd] > m[sd] or not moving)]
        if not (urgent or due or (fresh and moving)) or f < busy + (1 if urgent else 3):
            continue
        if urgent and (first != last or not moving or lim[-last] > 14):
            sd, d = first, min(d, 10 if v > .9 else 13)
        elif urgent:
            sd, d = -last, min(d, 10 if v > .9 else 13)
        elif -last in due or not due:                         # walk left, right, left
            sd = -last
        else:
            sd = max(due, key=lambda q: m[q])
        if -.2 < by[f] * W.V[1] + bx[f] * W.V[0] < 1.1:         # stairs are taken at full swing length
            d = max(d, STAIR[5])
        if lim[-sd] < d + 4:                                  # the standing leg must last the whole swing
            d = max(8, lim[-sd] - 4)
        c0 = f + d
        if f < f0 and c0 > f0 - 1:
            c0 = f0 - 1
            d = c0 - f
        if d < 6:
            continue
        ahead = int(np.searchsorted(trav, trav[min(c0, N - 1)] + .46 * L)) - c0
        tgt = ideal(sd, min(N - 1, c0 + int(np.clip(ahead, 0, 15)) if moving else c0 + 4))
        tgt = tread(tgt)
        if math.dist(tgt[:2], foot[sd][-1][1][:2]) < .02 and abs(math.remainder(tgt[2] - foot[sd][-1][1][2], 2 * math.pi)) < .1:
            continue
        foot[sd].append((c0, tgt)); swing[sd].append(d)
        busy, last = c0, sd
        f = c0
    track = {sd: np.zeros((N, 5)) for sd in (-1, 1)}          # x, y, z, yaw, swing phase
    falls = sorted((c0, sd, *q[:2], ground_z(*q[:2])) for sd in foot for c0, q in foot[sd][1:])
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
                    if abs(z1 - z2) > .02:                    # stairs: up first and then forward, or forward first and then down
                        ease_ = lambda a: min(1.0, max(0.0, a)) ** 2 * (3 - 2 * min(1.0, max(0.0, a)))
                        up_, z_lo, z_hi = (t, z1, z2) if z2 > z1 else (1 - t, z2, z1)
                        k0, k1 = STAIR[:2] if z2 > z1 else STAIR[2:4]      # coming down, the heel must be past the nosing before it drops
                        e = ease_((up_ - k0) / (1 - k0)) if z2 > z1 else 1 - ease_((up_ - k0) / (1 - k0))
                        z_f = z_lo + (z_hi - z_lo + STAIR[4]) * ease_(up_ / k1) - STAIR[4] * ease_((up_ - .62) / .38)
                    else:
                        z_f = z1 + (.045 + .055 * min(1, st)) * math.sin(math.pi * t)
                    track[sd][f] = (*(q[i] * (1 - e) + p1[i] * e for i in range(2)), z_f, q[2] * (1 - e) + p1[2] * e, max(t, 1e-3))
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
        bob[a_:b_] = -.0082 * np.cos(2 * np.pi * p)            # low in double support, high over the stance leg
        sway[a_:b_] = .0045 * S_[i] * np.sin(np.pi * p)        # hips drift over the loaded foot
        roll[a_:b_] = .16 * S_[i] * np.sin(np.pi * p)
        dip[a_:b_] = -.14 * np.exp(-((p - .10) / .10) ** 2)   # heel-strike nod
    bob, sway, roll, dip = (_smooth(v, 1.1) * gate for v in (bob, sway, roll, dip))
    # the vestibulo-ocular reflex cancels most rotation: the body bobs, the gaze holds
    roll, dip = .42 * roll, .36 * dip
    M_ = shake.micro(N) * gate[:, None]                       # and what no formula has: a tracked walk (core/shake.py), only while he is walking
    q = fr / W.FPS
    br = np.sin(2 * np.pi * q * .25) + .25 * np.sin(2 * np.pi * q * .5 + .6)
    n1, n2, n3, n4, n5 = (_pink(N, s_) for s_ in (3, 5, 7, 11, 13))
    still = 1 - .6 * gate                                     # weight shifts show when standing or seated
    lat = sway + .0034 * n1 * still + M_[:, 0]
    fwd = .0030 * n2 * still - M_[:, 2]
    x2, y2 = x + s * lat + c * fwd, y - c * lat + s * fwd
    z2 = z + bob + .0032 * br + M_[:, 1]
    bow = np.zeros(N)
    eye = z.copy()                                            # hips ignore the bow of the head
    eye[f0:f1 + 1] = np.interp(np.arange(f0, f1 + 1), (f0 - 1, f1 + 1), (z[f0 - 1], z[f1 + 1]))
    bow[f0:f1 + 1] = np.clip((eye[f0:f1 + 1] - z[f0:f1 + 1]) / .12, 0, 1)
    hip = np.stack([bx - np.cos(hs) * .105 * bow, by - np.sin(hs) * .105 * bow, eye - crouch + bob], 1)
    chair = np.array(W.home(*Q["hip"][:2], W.HALL_Z + Q["hip"][2]))
    hip = hip * (1 - seated[:, None]) + chair * seated[:, None]
    pitch, gap = heel(track, hip, hs)
    return dict(pitch=pitch, hip_gap=gap, cam=np.stack([x2, y2, z2, hd + .11 * n3 * still + M_[:, 4], pt + dip + .10 * n4 * still + M_[:, 3], ro + roll + .07 * n5 + M_[:, 5]], 1), base=np.stack([x, y, z, hd, pt, ro], 1),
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
