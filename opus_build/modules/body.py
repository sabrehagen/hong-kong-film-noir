"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from core import gait, world as W
from core.geo import Geo, T, Rz, Rx, S, fcurves, frame
from core.mats import M


def nz(a, z, s):
    return (math.sin(a * 3 + z * 17 + s) * .5 + math.sin(a * 5 - z * 31 + 2.1 * s) * .3 + math.sin(a * 2 + z * 47 + s * 3.3) * .35)


def boot(side):
    g = Geo()
    B, Rb, Ms, Lc = M("boot"), M("boot_rubber"), M("boot_mesh"), M("lace")      # low trail shoe: stitched nubuck over mesh
    L = .290
    def half(t, inner):                                     # sole outline half width, heel t=0 -> toe t=1
        heel = .0445 * math.sqrt(max(0, 1 - ((t - .13) / .13) ** 2)) if t < .13 else .0445
        ball = .0445 + .0150 * math.sin(min(1, max(0, (t - .16) / .46)) * math.pi / 2) if t > .13 else heel
        if t > .65:                                           # one long taper from the ball to a rounded toe
            ball = .0595 * max(0, 1 - ((t - .65) / .352) ** 2.35) ** .56
        waist = -.0015 * math.exp(-((t - .40) / .14) ** 2) if inner else .0012 * math.exp(-((t - .45) / .16) ** 2)
        return max(.0015, ball + waist)
    ts = np.r_[np.linspace(0, .13, 18), np.linspace(.15, .74, 34), np.linspace(.76, 1, 28)]
    rim = [(half(t, side < 0), t * L) for t in ts] + [(-half(t, side > 0), t * L) for t in ts[::-1][1:-1]]
    n = len(rim)
    def ring(k, z, dy=0):
        return [(p[0] * k, L * .5 + (p[1] - L * .5) * (1 + (k - 1) * .55) + dy, z(p) if callable(z) else z) for p in rim]
    toe = lambda p: .012 * max(0, (p[1] / L - .72) / .28) ** 2
    st, wb, ey = M("stitch"), M("webbing"), M("eyelet")
    # outsole: a low cupped rubber unit; from above only a rim of small, even lugs shows round its edge
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(rim), axis=0).T))]
    def lug(k, z, amp, cut=0.0):
        r = np.array(ring(k, z)); d = r - np.array((0, L * .5, 0)); d[:, 2] = 0
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        w = np.clip(np.sin(arc / .0215 * 2 * math.pi) * 6 + 1.5, -1, 1)      # lug 12 mm, gap 9 mm
        return r + d * (amp * w)[:, None]
    P = [lug(.97, lambda p: toe(p), .0), lug(1.030, lambda p: .001 + toe(p), .0030), lug(1.052, lambda p: .010 + toe(p), .0036), lug(1.050, lambda p: .0175 + toe(p), .0030), lug(1.040, lambda p: .0195 + toe(p), .0),
         lug(1.050, lambda p: .0215 + toe(p), .0), lug(1.052, lambda p: .0300 + toe(p), .0), lug(1.030, lambda p: .0345 + toe(p), .0), lug(.98, lambda p: .0350 + toe(p), .0), lug(.86, lambda p: .0365 + toe(p), .0)]
    g.grid(np.array(P).transpose(1, 0, 2), Rb, closed_u=True)
    # upper: one analytic skin over the last, t from heel to toe, q across it from the outer welt to the inner
    HT = ((0, .30, .38, .46, .54, .62, .70, .78, .86, .93, 1.0), (.150, .149, .138, .1215, .1060, .0915, .0800, .0720, .0670, .0620, .0560))
    def skin(t, q, off=0.0):
        def raw(t, q):
            t = min(max(t, 0), 1)
            a, b = half(t, side < 0), half(t, side > 0)
            f = q * math.pi / 2
            end = math.sqrt(max(0, 1 - (max(0, t - .80) / .205) ** 2.5))
            z0 = .0335 + toe((0, t * L))
            h = z0 + (float(np.interp(t, *HT)) - .0335) * max(.02, end)
            w = (a if q > 0 else b) * 1.005 + (.0045 + .0040 * math.exp(-((t - .45) / .20) ** 2)) * math.sin(abs(q) * math.pi) * (1 if t < .8 else end)      # the foot fills it out above the welt
            z = z0 + (h - z0) * max(0, math.cos(f)) ** .78
            fl = math.exp(-((t - .665) / .055) ** 2) * math.cos(f)
            z += fl * (.0016 * math.sin(t * 175 + 2.0 * math.sin(q * 3)) + .0008 * math.sin(t * 380 + q * 6))
            return np.array((w * math.copysign(abs(math.sin(f)) ** .86, q), t * L * .985 + .002, z))
        p = raw(t, q)
        if off:
            e = .004
            a_, b_ = raw(t + e, q) - raw(t - e, q), raw(t, q + e) - raw(t, q - e)
            nn = np.cross(a_, b_); l_ = np.linalg.norm(nn)
            nn = nn / l_ if l_ > 1e-12 else np.array((0, 0, 1.))
            c_ = p - np.array((0, L * .45, .02))
            p = p + nn * off * (1 if nn @ c_ > 0 else -1)
        return p
    def flipped(P):                                           # make every panel face away from the foot
        P = np.array(P); a, b = P[len(P) // 2, len(P[0]) // 2], P[len(P) // 2 + 1, len(P[0]) // 2]
        c = P[len(P) // 2, len(P[0]) // 2 + 1]
        return bool(np.cross(b - a, c - a) @ (a - np.array((0, L * .45, .02))) < 0)
    def lay(fn, nu, nv, off, m, edge=.0011, sew=(), rims=(0, 1, 2, 3)):
        """Panel (u, v) -> (t, q) laid on the skin with a turned edge; `sew` = seam lines as (axis, value) in uv, sewn stitch by stitch."""
        P = [[skin(*fn(u, v), off * (.35 + .65 * min(1, min(u, 1 - u) * nu * .8 + .0, min(v, 1 - v) * nv * .8))) for v in np.linspace(0, 1, nv)] for u in np.linspace(0, 1, nu)]
        g.grid(P, m, flip=flipped(P))
        P = np.array(P)
        E = (P[0], P[-1], P[:, 0], P[:, -1])
        for k in rims:
            if edge:
                g.tube([tuple(p) for p in E[k]], edge, m, 5)
        for ax, val in sew:
            Lp = [skin(*(fn(val, s) if ax == 0 else fn(s, val)), off + .0006) for s in np.linspace(0, 1, 2 * (nv if ax == 0 else nu))]
            ln = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(Lp[:-1], Lp[1:])])]
            Lp = np.array(Lp)
            for q in np.arange(.001, ln[-1] - .0024, .0036):
                g.tube([[np.interp(q + d, ln, Lp[:, k]) for k in range(3)] for d in (0, .0012, .0024)], .00066, st, 4)
    ts_ = np.r_[np.linspace(0, .80, 66), .80 + .20 * np.sin(np.linspace(0, math.pi / 2, 24)[1:])]
    U = [[skin(t, q) for q in np.linspace(-1, 1, 61)] for t in ts_]
    g.grid(U, B, flip=flipped(U))
    # toe cap with a waving hem, mudguards running back from it, heel counter
    hem_ = lambda q: .800 - .110 * abs(q) ** 2.2 + .016 * math.cos(q * 9.5) * (1 - abs(q) ** 3)
    lay(lambda u, v: (hem_(2 * u - 1) + (.992 - hem_(2 * u - 1)) * v ** .8, 2 * u - 1), 61, 20, .0019, B, sew=((1, .085), (1, .17)), rims=(2,))
    for s in (-1, 1):
        lay(lambda u, v: (.12 + .60 * u, s * (1 - v * (.27 + .055 * math.cos(u * 15 + 1) - .05 * u))), 44, 9, .0024, B, sew=((1, .86), (1, .72)), rims=(3,))
        lay(lambda u, v: (.405 + .345 * u, s * (.455 + .27 * v)), 34, 12, .0007, Ms, 0)      # open mesh in the flank
        lay(lambda u, v: (.350 + .400 * u + .012 * math.sin(v * 3), s * (.245 + .215 * v)), 34, 8, .0030, B, .0013, sew=((1, .16), (1, .84)))      # eyestay
        lay(lambda u, v: (.02 + .20 * u, s * (.995 - .55 * v)), 14, 10, .0030, B, sew=((0, .9),), rims=(1, 3))
    lay(lambda u, v: (.350 + .385 * u, -.255 + .51 * v), 34, 14, .0012, Ms, 0)      # knitted tongue between the stays
    lay(lambda u, v: (.735 + .030 * u, -.30 + .60 * v), 6, 16, .0036, B, .0012, sew=((0, .5),))
    lay(lambda u, v: (.722 + .030 * u, -.075 + .15 * v), 5, 6, .0062, wb, .0010)      # webbing keeper with its little metal tag
    a, b, c, d = (skin(t, q, .0078) for t, q in ((.728, -.045), (.728, .045), (.746, .045), (.746, -.045)))
    g.quad(a, b, c, d, ey) if np.cross(b - a, d - a)[2] > 0 else g.quad(a, d, c, b, ey)
    lay(lambda u, v: (.945 + .052 * v, -.70 + 1.40 * u), 34, 8, .0030, Rb, .0016)      # rubber bumper folded up over the toe
    rows = [.706, .610, .514, .418]
    def ribbon(p0, p1, w, off, m, k=9):
        P = []
        for x in np.linspace(0, 1, k):
            t, q = p0[0] + (p1[0] - p0[0]) * x, p0[1] + (p1[1] - p0[1]) * x
            P.append([skin(t + dw, q, off) for dw in (-w / 2 / L, -w / 5 / L, w / 5 / L, w / 2 / L)])
        g.grid(P, m, flip=flipped(P))
        for e in (0, 3):
            g.tube([tuple(p[e]) for p in P], .0007, m, 4)
    for i, t in enumerate(rows):
        for s in (-1, 1):
            for dt in (-.036, .030):                          # each lace loop is anchored by two straps splayed down to the welt
                ribbon((t, s * .42), (t + dt, s * .80), .0065, .0034, B)
            ribbon((t, s * .20), (t, s * .40), .0085, .0052, wb, 7)      # webbing tab folded round a steel D-ring
            c = skin(t, s * .205, .0060); e = skin(t, s * .29, .0062) - c; e /= np.linalg.norm(e)
            g.tube([tuple(c + e * (-.0036 * math.cos(x)) + np.array((0, .0052 * math.sin(x), 0))) for x in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .00095, ey, 6, closed=True)
            g.lathe([(.0021, 0), (.0017, .0008), (.0001, .0010)], ey, 10, Matrix.Translation(skin(t, s * .36, .0060)))
    def cord(P):                                              # round braided lace
        P = np.array(P); Q = np.array([(1 - x) ** 3 * P[0] + 3 * (1 - x) ** 2 * x * P[1] + 3 * (1 - x) * x * x * P[2] + x ** 3 * P[3] for x in np.linspace(0, 1, 15)])
        g.tube(Q, .00215, Lc, 8)
    up = np.array((0, 0, 1.))
    A = lambda i, s, o=.0072: skin(rows[i], s * .205, o)
    cord((A(0, -1), skin(rows[0], -.08, .0120), skin(rows[0], .08, .0120), A(0, 1)))
    for i in range(len(rows) - 1):
        for s in (-1, 1):                                     # criss-cross, one side always riding over the other
            o = .0118 + .0034 * (s > 0)
            t0, t1 = rows[i], rows[i + 1]
            cord((A(i, s), skin(t0 * .66 + t1 * .34, s * .075, o), skin(t0 * .34 + t1 * .66, -s * .075, o), A(i + 1, -s)))
    sh = []                                                   # padded ankle collar
    for i in range(44):
        a = 2 * math.pi * i / 44
        row = []
        for t in np.linspace(0, 1, 13):
            pad_ = .0034 * abs(math.sin(t * 2.5 * math.pi)) * (t > .2)
            row.append(((.0385 + .0025 * t + pad_) * math.cos(a), .076 - .004 * t + (.048 - .002 * t + pad_) * math.sin(a), .098 + .088 * t + .012 * t * math.sin(a)))
        sh.append(row)
    g.grid(sh, B, closed_u=True)
    g.tube([(p[-1][0] * .97, p[-1][1], p[-1][2]) for p in sh], .0062, Ms, 8, closed=True)
    g.lathe([(.034, .150), (.0345, .188), (.0340, .215), (.031, .232), (.0001, .236)], M("sock"), 28, T(0, .070, 0) @ S(1, 1.06, 1))      # dark ribbed sock filling the collar
    r_ = random.Random(77 + side)                             # rain standing on the leather: real drops, 1 to 5 mm, a few run together
    for i in range(230):
        t, q = r_.uniform(.36, .985), r_.uniform(-.86, .86)
        if .36 < t < .73 and abs(q) < .24:
            continue
        k = r_.choice((.0006, .0007, .0009, .0011, .0014, .0019))
        p, p2 = skin(t, q, .0030), skin(t, q, .0050)
        nn = (p2 - p) / np.linalg.norm(p2 - p)
        m_ = Matrix.Translation(p) @ Vector(nn).to_track_quat("Z", "Y").to_matrix().to_4x4()
        g.lathe([(k * 1.02, -.0010), (k, .0002), (k * .80, k * .42), (k * .42, k * .62), (.0001, k * .68)], M("rain_drop"), 9, m_)
    return g


NA, NZ = 132, 224                                         # columns round the leg, rows up it
CUFF = {-1: .214, 1: .170}                                # hem height at rest: both boots show laces, tongue and collar
KNEE = .52                                                # rest-pose knee height above the sole


def creases(seed, n=58):
    """Folds a heavy twill leg really takes: drag lines fanning from the knee, breaks behind and before
    it, a concertina above the boot. Each is (angle, height, tilt, length, width, depth) on the unrolled leg."""
    r = random.Random(int(seed * 100))
    F = []
    for _ in range(int(n * .40)):                             # stacked on the boot, never quite level, never all the way round
        F.append((r.uniform(0, 6.283), r.uniform(.160, .36) ** 1.0, r.gauss(0, .30), r.uniform(.05, .13), r.uniform(.0085, .0150), r.uniform(.0050, .0120)))
    for _ in range(int(n * .32)):                             # drag lines, steep, spiralling off the knee
        up = r.random() < .55
        F.append((r.uniform(0, 6.283), r.uniform(.58, .84) if up else r.uniform(.30, .47), r.choice((-1, 1)) * r.uniform(.55, 1.25), r.uniform(.09, .22), r.uniform(.0130, .0260), r.uniform(.0050, .0115)))
    for _ in range(int(n * .28)):                             # knee break
        F.append((r.uniform(0, 6.283), KNEE + r.gauss(0, .040), r.gauss(0, .28), r.uniform(.05, .12), r.uniform(.0090, .0160), r.uniform(.0045, .0110)))
    return F


def leg_cloth(side, seed):
    """One continuous baggy trouser leg in rest pose: drape, creases, seams, stacked cuff."""
    n, m = NA, NZ
    z0, z1 = CUFF[side], .99
    F = np.array(creases(seed))
    A, Z = np.meshgrid(2 * np.pi * np.arange(n) / n, z0 + (z1 - z0) * np.arange(m) / (m - 1), indexing="ij")
    R0 = .078
    fold = np.zeros_like(A)
    for a0, zc, tilt, ln, w, dep in F:
        du = np.remainder(A - a0 + np.pi, 2 * np.pi) - np.pi
        x, y = du * R0, Z - zc
        c, s = math.cos(tilt), math.sin(tilt)
        l, q = x * c + y * s, -x * s + y * c
        q = q + .22 * l * l / ln * math.copysign(1, dep * math.sin(a0 * 7))               # folds bow
        win = np.exp(-(l / ln) ** 4) * (.75 + .25 * np.sin(l * 55 + a0))
        fold += dep * win * (np.exp(-(q / w) ** 2) - .72 * np.exp(-((q - 1.75 * w) / (1.15 * w)) ** 2))      # a ridge leaning over its own valley
    fold = np.tanh(fold / .015) * .015
    P = np.empty((n, m, 3))
    for i in range(n):
        a = 2 * math.pi * i / n
        c_, s_ = math.cos(a), math.sin(a)
        for j in range(m):
            t = j / (m - 1)
            z = Z[i, j]
            r = .0555 + .007 * math.exp(-((z - z0) / .07) ** 2) + .017 * min(1, (z - z0) / .22) + .010 * max(0, (z - .30) / .7) + .0105 * math.exp(-((z - KNEE) / .12) ** 2)
            tw = .55 * math.sin(a + seed)
            n1 = noise.noise(Vector((c_ * 1.15 + seed, s_ * 1.15, z * 4.6 + tw)))
            n2 = noise.noise(Vector((c_ * 2.3 - seed, s_ * 2.3 + 4, z * 9 + 1.6 * tw)))
            f = .0120 * (.42 - abs(n1) * 1.9) + .0030 * (.40 - abs(n2) * 1.8) + fold[i, j]
            hem = math.exp(-((z - z0) / .012) ** 2)
            f = f * (1 - .5 * hem) + .0025 * hem             # double-turned hem stands a little proud
            yc = .050 + .018 * t - (.040 if side < 0 else .010) * math.exp(-((z - z0) / .10) ** 2)      # the hem rides back on the ankle, clear of the laces
            P[i, j] = c_ * (r + f), yc + s_ * (r + f) * 1.10, z + .007 * math.sin(a * 2 + seed) * (1 - t) ** 4
    uv = [[(i / n * .44, z0 + (z1 - z0) * j / (m - 1)) for j in range(m)] for i in range(n + 1)]
    return P, uv


def cloth_geo(g, P, uv):
    top = P[:, -1]                                           # waistband closes the tube: never an open cylinder from above
    c = top.mean(0)
    g.grid([[tuple(p), tuple(c + (p - c) * .6 + np.array((0, 0, .02))), tuple(c + np.array((0, 0, .03)))] for p in np.concatenate([top, top[:1]])], M("twill"), flip=True)
    n = len(P)
    tw = M("twill")
    g.grid(np.concatenate([P, P[:1]]), tw, uv=uv)
    for a0, off in ((0, 0), (n // 2, 0)):                    # double-needle outseam / inseam
        for d in (-1, 0, 1):
            c = np.array(P[(a0 + d) % n])
            ctr = P.mean(0)
            dv = c - ctr
            dv /= np.linalg.norm(dv, axis=1, keepdims=True)
            g.tube(c + dv * (.0008 if d else .0002), .0008 if d else .0026, M("stitch") if d else tw, 5)


def pocket(g, P, side, z0_, z1_, seed):
    """Bellows cargo pocket on the outseam: pleated bag with a box pleat, bartacks, and a square flap whose
    corners curl. Everything is laid on the cloth, so it takes the leg's own folds."""
    n, m = P.shape[:2]
    J = lambda z: int(round((z - CUFF[side]) / (.99 - CUFF[side]) * (m - 1)))
    c = int(round((.085 if side > 0 else .5 - .085) * n))     # a hand above the knee, on the outseam
    tw, st = M("twill"), M("stitch")
    ctr = P.mean(0)

    def surf(u, v):                                           # smooth sample of the cloth: column u (float), row v (float)
        i0, j0 = int(math.floor(u)), int(min(m - 2, max(0, math.floor(v))))
        fu, fv = u - i0, v - j0
        q = lambda a, b: P[a % n, b]
        p = (q(i0, j0) * (1 - fu) + q(i0 + 1, j0) * fu) * (1 - fv) + (q(i0, j0 + 1) * (1 - fu) + q(i0 + 1, j0 + 1) * fu) * fv
        k = ctr[j0] * (1 - fv) + ctr[j0 + 1] * fv
        d = p - k
        return p, d / np.linalg.norm(d)

    def patch(hw, za, zb, prof, nu=34, nv=30, curl=0.0, inset=.006):
        """Sheet hw metres either side of the outseam between heights za..zb, standing prof(s, t) off the cloth."""
        cols = hw / .44 * n * 1.02
        Q, uv = [], []
        for i in range(nu + 1):
            s = -1 + 2 * i / nu
            row, ur = [], []
            for j in range(nv + 1):
                t = j / nv
                p, d = surf(c + s * cols, J(za) + (J(zb) - J(za)) * t)
                k = prof(s, t) + curl * max(0, abs(s) - .72) / .28 * max(0, .35 - t) / .35
                row.append(p + d * k); ur.append((.17 + s * hw + seed, za + (zb - za) * t))
            Q.append(row); uv.append(ur)
        Q = np.array(Q)
        g.grid(Q, tw, uv=uv)
        rim = [Q[i, 0] for i in range(nu + 1)] + [Q[-1, j] for j in range(1, nv + 1)] + [Q[i, -1] for i in range(nu - 1, -1, -1)] + [Q[0, j] for j in range(nv - 1, 0, -1)]
        g.tube(rim, .0019, tw, 6, closed=True)                # turned edge
        base = [surf(c + (-1 + 2 * i / nu) * cols, J(za))[0] for i in range(nu + 1)]
        for a_, b_ in ((Q[:, 0], np.array(base)),):
            g.grid(np.stack([a_, b_], 1), tw)
        for off in (inset, inset + .005):                     # twin-needle stitching, thread by thread
            ku, kv = off / hw, off / (zb - za)
            path = [(s, kv) for s in np.linspace(-1 + ku, 1 - ku, 40)] + [(1 - ku, t) for t in np.linspace(kv, 1 - kv, 30)] + [(-1 + ku, t) for t in np.linspace(1 - kv, kv, 30)]
            pts = []
            for s, t in path:
                i, j = (s + 1) / 2 * nu, t * nv
                a, b = min(nu - 1, int(i)), min(nv - 1, int(j))
                fu, fv = i - a, j - b
                q = (Q[a, b] * (1 - fu) + Q[a + 1, b] * fu) * (1 - fv) + (Q[a, b + 1] * (1 - fu) + Q[a + 1, b + 1] * fu) * fv
                pts.append(q + (q - ctr[min(m - 1, J(za + (zb - za) * t))]) * .010)
            for a, b in zip(pts[:-1], pts[1:]):
                if np.linalg.norm(b - a) < .02:
                    g.tube([a, a * .3 + b * .7], .00075, st, 4)
    bag = lambda s, t: .0015 + .0085 * (1 - abs(s) ** 7) ** .5 * min(1, t / .10) ** .5 * (1 - .30 * t) + .0022 * math.sin(s * 9 + t * 5 + seed) + .0035 * math.exp(-((abs(s) - .30) / .05) ** 2) * (abs(s) < .5)
    patch(.067, z0_, z1_, bag)
    zf = z1_ - .066
    flap = lambda s, t: .0118 * (1 - .26 * t) + .0036 * math.sin(s * 4.2 + seed * 2) * (1 - t) ** .7 + .0016 * math.sin(s * 11 + t * 5) + .0010
    patch(.072, zf, z1_ + .010, flap, 44, 16, curl=.0035)
    for s in (-.52, .52):                                     # hidden press studs show as dimples and a washer
        p, d = surf(c + s * .072 / .44 * n, J(zf + .014))
        q = p + d * .0150
        g.lathe([(.0058, 0), (.0050, .0012), (.0001, .0014)], M("rivet"), 12, frame(Vector(q), Vector((0, 0, 1)).cross(Vector(d)).normalized(), Vector(d).cross(Vector((0, 0, 1)).cross(Vector(d)).normalized()), Vector(d)))


def skin_nodes(shin, thigh):
    """Two-bone linear blend skinning in Geometry Nodes (weight attribute `w`)."""
    from core.nt import NT
    ng = bpy.data.node_groups.new("GN_LegSkin", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput"), k.n("NodeGroupOutput")
    p = k.n("GeometryNodeInputPosition").outputs[0]
    w = k.n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); w.inputs["Name"].default_value = "w"
    wv = next(o for o in w.outputs if o.enabled and o.name == "Attribute")
    out = []
    for ob, off in ((shin, 0.0), (thigh, -KNEE)):
        oi = k.n("GeometryNodeObjectInfo", {"Object": ob}, transform_space="RELATIVE")
        q = k.n("ShaderNodeVectorMath", {0: p, 1: (0, 0, off)}, operation="ADD").outputs[0]
        tp = k.n("FunctionNodeTransformPoint")
        k.set(tp.inputs[0], q); k.set(tp.inputs[1], oi.outputs["Transform"])
        out.append(tp.outputs[0])
    mx = k.n("ShaderNodeMix", data_type="VECTOR")
    k.set(mx.inputs[0], wv); k.set(mx.inputs[4], out[0]); k.set(mx.inputs[5], out[1])
    sp = k.n("GeometryNodeSetPosition")
    k.set(sp.inputs["Geometry"], gi.outputs[0]); k.set(sp.inputs["Position"], mx.outputs[1])
    k.set(go.inputs[0], sp.outputs[0])
    return ng


def build(coll):
    for side, nm in ((-1, "L"), (1, "R")):
        boot(side).obj(f"BODY_boot_{nm}", coll, crease=42)
        bones = []
        for b in ("shin", "thigh"):
            e = bpy.data.objects.new(f"BODY_{b}_{nm}", None)
            e.empty_display_size = .1
            coll.objects.link(e); bones.append(e)
        g = Geo()
        P, uv = leg_cloth(side, 1.3 if side > 0 else 4.4)
        cloth_geo(g, P, uv)
        pocket(g, P, side, .590, .770, side * 2)
        o = g.obj(f"BODY_trouser_{nm}", coll, crease=60)
        z = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", z)
        t = np.clip((z[2::3] - (KNEE - .10)) / .20, 0, 1)
        o.data.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", t * t * (3 - 2 * t))
        o.modifiers.new("Skin", "NODES").node_group = skin_nodes(*bones)
    animate(coll)


def animate(coll):
    """Pose the legs from core/gait.py. Boots are written straight from the footstep
    plan; shins and thighs follow by two-bone IK to a standing pelvis."""
    p = gait.get()
    B, a, b = p["pelvis"], *W.LOOKDOWN
    obs = {o.name: o for o in coll.objects}
    for side, nm in ((-1, "L"), (1, "R")):
        keys = {k: [] for k in ("boot", "shin", "thigh")}
        F = p["feet"][side]
        boots = [Matrix.Translation((x, y, z + .004)) @ Rz(math.degrees(h) - 90) @ T(0, -.062, 0) for x, y, z, h, t in F]
        boots = [m @ T(0, .20, 0) @ Rx(-float(q)) @ T(0, -.20, 0) for m, q in zip(boots, p["pitch"][side])]
        for i, m in enumerate(boots):                         # rolling over the ball of the foot must not press toe or heel through the floor
            up = 0.0
            for pt in ((0, .288, .011), (0, .262, .0045), (0, .0, .0), (.052, .222, .0), (-.052, .222, .0)):
                q = m @ Vector(pt)
                d_ = gait.ground_z(q.x, q.y) + .0025 - q.z
                up = max(up, d_ if d_ < .035 else 0.0)
            if up:
                boots[i] = Matrix.Translation((0, 0, up)) @ m
        ank = np.array([m @ Vector((0, .062, .09)) for m in boots])
        hd = B[:, 2]
        hip = p["hip"] + np.stack([np.sin(hd) * gait.HIP_HW * side, -np.cos(hd) * gait.HIP_HW * side, 0 * hd], 1)
        yaw = gait._smooth((np.unwrap(F[:, 3]) + hd) / 2, 3.0)      # knees point between toes and pelvis, and never snap
        yaw[a - 1:b] = (F[a - 1:b, 3] + hd[a - 1:b]) / 2
        l1, l2 = .43, .46
        for f in range(W.FRAMES):
            kd = np.array((math.cos(yaw[f]), math.sin(yaw[f]), 0))
            d = hip[f] - ank[f]
            D = min(np.linalg.norm(d), .886)
            ca = max(-1, min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)))
            dn = d / np.linalg.norm(d)
            q = kd - dn * (kd @ dn)
            q /= np.linalg.norm(q)
            knee = ank[f] + (dn * ca + q * math.sqrt(1 - ca * ca)) * l1

            def aim(o, tip, base_z):
                zz = tip - o
                zz = zz / np.linalg.norm(zz)
                yy = np.cross(zz, (kd[1], -kd[0], 0))         # hinge axis fixed to the walker's right: valid standing or seated
                yy /= np.linalg.norm(yy)
                R = Matrix((np.cross(yy, zz), yy, zz)).transposed().to_4x4()
                R.translation = o
                return R @ T(0, 0, -base_z)
            keys["boot"].append(boots[f])
            keys["shin"].append(aim(ank[f], knee, .09) @ T(0, -.050, 0))
            keys["thigh"].append(aim(knee, hip[f], 0) @ T(0, -.068, 0))
        for part, ms in keys.items():
            o = obs[f"BODY_{part}_{nm}"]
            o.rotation_mode = "QUATERNION"
            loc = np.array([m.translation for m in ms])
            qu = np.array([m.to_quaternion() for m in ms])
            for i in range(1, len(qu)):
                if qu[i] @ qu[i - 1] < 0:
                    qu[i] = -qu[i]
            o.keyframe_insert("location", frame=1)
            o.keyframe_insert("rotation_quaternion", frame=1)
            for fc in fcurves(o.animation_data):
                v = (loc if fc.data_path == "location" else qu)[:, fc.array_index].astype(np.float32)
                keep = np.ones(len(v), bool)                  # drop keys inside constant (planted) runs
                keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > 1e-7) | (np.abs(v[2:] - v[1:-1]) > 1e-7)
                i = np.where(keep)[0]
                fc.keyframe_points.clear()
                fc.keyframe_points.add(len(i))
                fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel())
                fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32))
                fc.update()
