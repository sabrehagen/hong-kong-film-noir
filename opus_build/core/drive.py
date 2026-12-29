"""Vehicle kinematics (pure numpy). The rear axle follows a C2 curve and the body
heading is that curve's tangent (Ackermann bicycle model), so there is no side
slip by construction; front wheels steer by atan(wheelbase * curvature). Speed
comes from arc-length keys, smoothed so braking and cornering stay comfortable."""
import math
import numpy as np
from . import world as W
from .gait import _hermite

N = W.FRAMES
CAR_REAR, WHEELBASE, WR, HALF = -1.385, 2.785, .326, .760      # as in modules/taxi.py


def spline(k, v, x):
    """Natural cubic spline (C2)."""
    k, v = np.asarray(k, float), np.asarray(v, float)
    n, h = len(k), np.diff(k)
    A, b = np.eye(n), np.zeros(n)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b)
    i = np.clip(np.searchsorted(k, x, "right") - 1, 0, n - 2)
    t, u, d = x - k[i], k[i + 1] - x, h[i]
    return (m[i] * u**3 + m[i + 1] * t**3) / (6 * d) + (v[i] / d - m[i] * d / 6) * u + (v[i + 1] / d - m[i + 1] * d / 6) * t


def gauss(a, s):
    r = int(4 * s)
    g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    e = np.r_[a[0] + (a[1] - a[0]) * np.arange(-r, 0), a, a[-1] + (a[-1] - a[-2]) * np.arange(1, r + 1)]     # extrapolate at speed
    return np.convolve(e, g / g.sum(), "valid")


# name -> way points of the REAR AXLE (x, y), then (frame, x of the rear axle) time keys, smoothing sigma in frames
NEAR, FAR = 5.33, 8.9


def arcs(x, y, h0, segs, step=.35):
    """Way points along successive circular arcs: segs = (radius, turn in degrees)."""
    out, h = [], math.radians(h0)
    for R, deg in segs:
        n = max(2, int(R * math.radians(abs(deg)) / step))
        for _ in range(n):
            d = math.radians(deg) / n
            h += d / 2
            c = 2 * R * math.sin(abs(d) / 2)
            x, y = x + c * math.cos(h), y + c * math.sin(h)
            h += d / 2
            out.append((x, y))
    return out


def pull(fr, at=1324, x_at=.35, x_first=118.0):
    """TX3's speed law, as x of its chassis on every frame. It idles far up the road, comes down it, slows to a roll at 3.2 m/s for the man on the kerb, and at f1190 the driver puts his foot down: the pull
    builds in .7 s and dies away as the engine runs out of torque, 3.2 to 8.8 m/s, so that its nose comes into the edge of the view at f1324. Long past, it eases off behind the traffic."""
    up = lambda a, b: (lambda t: t ** 3 * (10 + t * (6 * t - 15)))(np.clip((fr - a) / (b - a), 0, 1))
    t = np.maximum(fr - 1190, 0) / W.FPS
    a = np.clip(t / .72, 0, 1); a = a ** 3 * (10 + a * (6 * a - 15)) * np.exp(-t / 1.42)
    v = 3.2 + 5.6 * np.cumsum(a) / a.sum()
    v = v + (.5 - v) * up(1470, 1710)
    run = lambda v: np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)] / W.FPS
    way = lambda top: np.where(fr < 1190, .2 + (top - .2) * up(700, 850) + (3.2 - top) * up(1090, 1185), v)
    went = [run(way(q))[at - 1] for q in (0.0, 1.0)]
    top = (x_first - x_at - went[0]) / (went[1] - went[0])      # the cruise that brings it from there to here in time
    s = run(way(top))
    return x_at + s[at - 1] - s


# KF 3627 pulls out round the waiting traffic, noses in towards #408 (33 degrees off the kerb line) and
# creeps there while the walker comes down the hall, then straightens up and leaves along the near lane
WEAVE = [(96, NEAR), (60, NEAR), (40, NEAR), (24, NEAR), (20, NEAR), (17.55, NEAR)] + arcs(17.55, NEAR, 180, ((9.9, -34), (9.9, 34)))[::3] + arcs(6.2, 8.716, 180, ((5.2, 40), (5.2, -40)))[1::3] + [(-6.6, 5.6), (-10.5, 5.45), (-17, NEAR), (-30, NEAR), (-60, NEAR), (-140, NEAR)]
DRIFT = [(96, NEAR), (40, NEAR), (20, NEAR), (13, 5.55), (8, 6.10), (4.6, 6.24), (1.4, 6.04), (-2.2, 5.76), (-6, 5.52), (-12, 5.38), (-20, NEAR), (-40, NEAR), (-140, NEAR)]
CARS = {
    "TX5": dict(way=DRIFT, keys=[(1, 58), (150, 40), (240, 23), (300, 9), (350, -4), (410, -21), (470, -41), (560, -70), (680, -98), (800, -112), (1800, -116)], sig=9),
    "KF3627": dict(way=WEAVE, keys=[(1, 86), (120, 58), (230, 34.5), (305, 20.6), (345, 14.4), (385, 9.0), (406, 6.8), (424, 5.2), (441, 3.70), (456, 3.01), (475, 2.923), (504, 2.910), (510, 2.910), (516, 2.890), (522, 2.838), (528, 2.757), (534, 2.651), (540, 2.523),
                                    (546, 2.363), (552, 2.156), (558, 1.882), (564, 1.518), (570, 1.048), (576, .459), (582, -.243), (588, -1.039), (594, -1.907), (600, -2.828), (606, -3.777), (620, -6.1), (646, -11.5), (684, -22), (742, -42), (830, -80), (937, -99), (1800, -102)], sig=4),      # one pull of the throttle from a stand at f506 to the bend at f606, least jerk between: .88 m/s and still gathering at f540, never easing off on the way
    "TX3": dict(way=[(x, NEAR) for x in (130, 60, 20, 0, -30, -120)], law=pull),
    "LD7281": dict(way=[(-60, FAR), (-40, FAR), (-24, 8.86), (-10, 8.56), (-5, 8.42), (-.9, 8.40)] + arcs(-.9, 8.40, 0, ((7, -21), (7, 21)))[::3] + [(5.6, 7.42)] + arcs(5.6, 7.42, 0, ((13, 14), (13, -14)))[::4] + [(14.5, 8.26), (19, 8.50), (26, 8.62), (50, 8.70)],
                   keys=[(1, -42), (725, -38), (860, -31), (948, -17), (1004, -5.9), (1022, -3.00), (1036, -1.45), (1048, -1.08), (1060, -.90), (1072, -.72), (1084, -.24), (1103, 1.45), (1119, 2.95), (1131, 3.52), (1142, 3.70), (1150, 3.81), (1160, 3.95), (1174, 4.42), (1210, 6.7), (1260, 9.66), (1375, 13.4), (1500, 16.6), (1800, 28)], sig=8),
    "TX4": dict(way=[(0, 7.33), (30, 7.33), (90, 7.37)], keys=[(1, 20.0), (629, 20.6), (1014, 21.0), (1150, 21.9), (1260, 25.6), (1500, 34.2), (1800, 47)], sig=16),
    "TX7": dict(way=[(0, 7.38), (30, 7.38), (90, 7.42)], keys=[(1, 25.8), (629, 26.3), (1014, 27.1), (1150, 28.4), (1260, 32.6), (1500, 41.2), (1800, 54)], sig=16),
}
HEAVY = {"MINIBUS": (8.92, [(1, -30), (530, -30), (572, -29.1), (620, -24.5), (680, -10), (740, 5), (795, 12.3), (850, 13.9), (1014, 14.0), (1150, 14.3), (1260, 17.5), (1500, 27.0), (1800, 40)]),
         "DECKER": (8.98, [(1, 36.8), (1014, 38.4), (1150, 39.4), (1260, 43.8), (1500, 51.6), (1800, 65)])}
_c = {}


def track(name):
    """Per-frame dict: root x, y, heading (rad), steer (rad), travel (m), speed, accel."""
    if name in _c:
        return _c[name]
    fr = np.arange(1, N + 1, dtype=float)
    if name in HEAVY:
        y, keys = HEAVY[name]
        x = gauss(np.maximum.accumulate(_hermite(fr, *np.array(keys, float).T)), 16)      # a bus in a queue waits, it never rolls back
        o = dict(x=x, y=np.full(N, y), h=np.zeros(N), steer=np.zeros(N), travel=x - x[0], rear=np.stack([x, np.full(N, y)], 1))
    else:
        c = CARS[name]
        P = np.array(c["way"], float)
        ch = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        u = np.linspace(0, ch[-1], 40000)
        X, Y = spline(ch, P[:, 0], u), spline(ch, P[:, 1], u)
        s = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
        sg = np.sign(P[-1, 0] - P[0, 0])
        if "law" in c:                                        # x of the chassis is given; its rear axle trails it by CAR_REAR on a straight road
            st = np.interp(sg * (c["law"](fr) - sg * -CAR_REAR), sg * X, s)
        else:
            ks = np.interp([sg * k[1] for k in c["keys"]], sg * X, s)
            kf = np.array([k[0] for k in c["keys"]], float)   # run the keys out past both ends so nothing starts from rest on camera
            kf, ks = np.r_[kf[0] - 200, kf, kf[-1] + 200], np.r_[ks[0] - 200 * (ks[1] - ks[0]) / (kf[1] - kf[0]), ks, ks[-1] + 200 * (ks[-1] - ks[-2]) / (kf[-1] - kf[-2])]
            st = gauss(np.maximum.accumulate(_hermite(fr, kf, ks)), c["sig"])
        dX, dY = np.gradient(X, s), np.gradient(Y, s)
        hd = np.unwrap(np.arctan2(dY, dX))
        kap = np.gradient(hd, s)
        kap = np.convolve(np.pad(kap, 10, "edge"), np.ones(21) / 21, "valid")
        for _ in range(400):                                  # comfort limiter: relax the speed law only where it is too brisk
            x, y = np.interp(st, s, X), np.interp(st, s, Y)
            v_ = np.gradient(np.stack([x, y], 1), axis=0) * W.FPS
            a_ = np.hypot(*(np.gradient(v_, axis=0) * W.FPS).T)
            if a_.max() < 3.4:
                break
            w = np.clip(gauss((a_ > 3.2).astype(float), 9) * 2.5, 0, 1)
            st = st * (1 - w) + gauss(st, 7) * w
        x, y, h, k = (np.interp(st, s, v) for v in (X, Y, hd, kap))
        o = dict(x=x - CAR_REAR * np.cos(h), y=y - CAR_REAR * np.sin(h), h=h, steer=np.arctan(WHEELBASE * k), travel=st - st[0], rear=np.stack([x, y], 1))
    v = np.gradient(o["rear"], axis=0) * W.FPS
    o["speed"] = np.hypot(*v.T)
    o["accel"] = np.hypot(*(np.gradient(v, axis=0) * W.FPS).T)
    _c[name] = o
    return o


AXLES = {"MINIBUS": (2.02, -1.86, 1.0), "DECKER": (2.95, -3.30, 1.2)}      # front and rear axle, half track; taxis below


def stand(name):
    """Pose of a chassis on its own four tyres: height of the root and roll and pitch per frame, from the road under each contact."""
    t = track(name)
    a, b, w = AXLES.get(name, (CAR_REAR + WHEELBASE, CAR_REAR, HALF))
    c, s = np.cos(t["h"]), np.sin(t["h"])
    z = {(p, q): gauss(W.road_z(t["x"] + c * p - s * q * w, t["y"] + s * p + c * q * w), 1.2) for p in (a, b) for q in (1, -1)}
    zf, zr = (z[a, 1] + z[a, -1]) / 2, (z[b, 1] + z[b, -1]) / 2
    return zr + (zf - zr) * (-b) / (a - b) + .001, np.arctan((z[a, 1] + z[b, 1] - z[a, -1] - z[b, -1]) / (4 * w)), -np.arctan((zf - zr) / (a - b))


def hub(name, ax, y):
    """How far one wheel's hub moves against the body (m, up positive) so that its tyre stands on the road it is really over: the springs
    take up what a rigid chassis on four points cannot."""
    t = track(name)
    z, roll, pitch = stand(name)
    c, s = np.cos(t["h"]), np.sin(t["h"])
    want = gauss(W.road_z(t["x"] + c * ax - s * y, t["y"] + s * ax + c * y), .8)
    return np.clip(want - (z - .001 - np.sin(pitch) * ax + np.cos(pitch) * np.sin(roll) * y), -.045, .045)


def braking(name):
    """0..1 per frame: the pedal. Only longitudinal slowing counts, never the pull of a bend; the light comes on when the car
    loses more than a foot off the throttle would, and stays on while it is held at a stand or creeps up a standing queue."""
    t = track(name)
    v = t["speed"]
    k = np.ones(5) / 5
    dec = -np.convolve(np.pad(np.gradient(v) * W.FPS, 2, "edge"), k, "valid")
    p = np.clip((dec - .28) / .45, 0, 1)
    held, on = 0.0, np.empty(N)
    for i in range(N):                                        # creeping to a stop: the foot stays down until the car pulls away again
        held = 1.0 if p[i] > .5 or v[i] < .34 else held if v[i] < .55 and dec[i] > -.20 else 0.0
        on[i] = max(p[i], held)
    e = on.copy()                                             # filament: up in two frames, down in four
    for i in range(1, N):
        e[i] = e[i - 1] + (on[i] - e[i - 1]) * (.62 if on[i] > e[i - 1] else .34)
    return e


if __name__ == "__main__":
    for n in list(CARS) + list(HEAVY):
        t = track(n)
        print(f"{n:8s} vmax {t['speed'].max():5.2f} amax {t['accel'].max():4.2f} @f{int(t['accel'].argmax()) + 1} steer {np.degrees(np.abs(t['steer']).max()):4.1f} @f{int(np.abs(t['steer']).argmax()) + 1}")
    for n, f in (("TX5", 300), ("KF3627", 440), ("KF3627", 470), ("KF3627", 540), ("LD7281", 1060), ("LD7281", 1150), ("LD7281", 1260), ("TX3", 1260), ("MINIBUS", 530)):
        t = track(n); i = f - 1
        print(n, f, "root %.2f %.2f heading %.1f v %.1f" % (t["x"][i], t["y"][i], math.degrees(t["h"][i]) % 360, t["speed"][i]))
