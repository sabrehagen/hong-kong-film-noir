"""Pedestrians, customers and vendors. Rain ponchos drape over everything from shoulder to shin; the hawkers wear long
sleeves and stand with their arms behind their backs. No hand or bare skin below the neck is modelled at all."""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import cloth, heads, world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, fcurves, inst, key
from core.mats import M


def hairline(a, style):
    """Lower edge of the hair (unit sphere height) at angle a from the nose."""
    t = abs((a + math.pi) % (2 * math.pi) - math.pi) / math.pi
    lo = {"short": -.55, "bob": -.80, "long": -1.7}[style]
    f = lambda x, p, q: max(0, min(1, (x - p) / (q - p))) ** 2 * (3 - 2 * max(0, min(1, (x - p) / (q - p))))
    side = .02 if style == "short" else lo * .75
    return .50 + (side - .50) * f(t, .27, .37) + (lo - side) * f(t, .47, .60)


MIX = ({"asian-male-young": .9}, {"asian-female-young": 1.0}, {"asian-male-old": .55, "asian-male-young": .45}, {"asian-female-old": .5, "asian-female-young": .5},
       {"asian-male-young": .5, "asian-female-young": .5}, {"asian-male-old": .85})


def head_frame(z, tilt=0.0, turn=0.0, lean=0.0):
    return T(.004, 0, z) @ Rz(turn) @ Ry(tilt) @ Rx(lean)


def head(g, z, hair="short", who=0, tilt=0.0, turn=0.0, lean=0.0, locks=True, neat=False):
    """MakeHuman head facing +X, chin near height z, with brows, lips, eyes and a hair cap. Returns the cap (head space)."""
    m = head_frame(z, tilt, turn, lean)
    (v, f, _), (ev, ef, _) = heads.head(MIX[who % len(MIX)])
    c = np.array([v[list(q)].mean(0) for q in f])
    lips = (np.abs(c[:, 1]) < .0245) & (np.abs(c[:, 2] - .0445) < .0088 - .12 * np.abs(c[:, 1])) & (c[:, 0] > .068)
    for mk, mt in ((~lips, "skin"), (lips, "lip")):
        g.add(v, [q for q, k in zip(f, mk) if k], M(mt), None, True, M=m)
    ec = np.array([ev[list(q)].mean(0) for q in ef])
    side = np.sign(ec[:, 1])
    pole = np.array([[ev[ev[:, 1] * s_ > 0].max(0)[0], np.mean(ev[ev[:, 1] * s_ > 0][:, 1]), np.mean(ev[ev[:, 1] * s_ > 0][:, 2])] for s_ in side])
    iris = np.linalg.norm(ec - pole, axis=1) < .0078
    for mk, mt in ((~iris, "eye_white"), (iris, "iris")):
        g.add(ev, [q for q, k in zip(ef, mk) if k], M(mt), None, True, M=m)
    for s in (-1, 1):                                        # brows laid on the skin
        P = []
        for t in np.linspace(0, 1, 9):
            y, zb = s * (.0145 + .0345 * t), .1335 + .0055 * math.sin(math.pi * (.15 + .7 * t)) - .004 * t
            near = v[np.argsort(np.abs(v[:, 1] - y) + np.abs(v[:, 2] - zb) + 9 * (v[:, 0] < .03))[:4]]
            P.append((near[:, 0].mean() - .0008, y, zb))
        g.tube(P, [.0009 + .0014 * math.sin(math.pi * min(1, .2 + .8 * t)) for t in np.linspace(0, 1, 9)], M("hair"), 6, M=m)
    H = []
    c0 = np.array((-.010, 0, .104))                          # the cap rides on the real skull, never inside it
    sk = v[(v[:, 2] > .035) & ((np.abs(v[:, 1]) < .079) | (v[:, 2] > .150))] - c0
    rs = np.linalg.norm(sk, axis=1)
    us = sk / rs[:, None]
    nu = 44
    for i in range(nu + 1):
        a = 2 * math.pi * i / nu
        lim = hairline(a, hair) + .035 * math.sin(a * 31) * math.sin(a * 7 + 1)      # uneven wet ends
        row = []
        for j in range(16):
            q = 1 - (1 - lim) * j / 15
            r = math.sqrt(max(0, 1 - max(q, -.42) ** 2))
            k = 1.075 + .018 * math.sin(a * 9 + j * .7) + .014 * math.sin(a * 27) + .06 * max(0, -math.cos(a)) * (1 - abs(q)) * (hair != "short")
            row.append((r * math.cos(a) * .101 * k - .010, r * math.sin(a) * .082 * k, .104 + max(q, -1) * .121 * 1.04 + (0 if q > -1 else (q + 1) * .13)))
        H.append(row)
    H = np.array(H) - c0
    rh = np.linalg.norm(H, axis=2)
    need = np.array([[rs[np.argsort(-(us @ (h / r)))[:6]].max() + .0065 for h, r in zip(a, b)] for a, b in zip(H, rh)])
    cap = H * (np.maximum(rh, need) / rh)[..., None]
    g.grid(cap + c0, M("hair"), M=m)
    rr = random.Random(who * 31 + 7)                         # rain-soaked locks lying over the cap, some escaping the hairline
    n_u, n_v = cap.shape[:2]
    lk = M("hair")
    for q in range(0 if not locks else 760 if hair != "short" else 620):      # none under a hood
        i0, dr = rr.uniform(0, n_u - 1), rr.uniform(-2.2, 2.2)
        j0, j1 = rr.uniform(0, 5), n_v - 1 + rr.uniform(-3, .0)
        out_, ph = rr.choice((.0012, .003, .005, .008, .011)) * rr.uniform(.7, 1.2), rr.uniform(0, 6.28)
        if neat:                                              # cropped: lies close and stops at the hairline
            out_, j1 = out_ * .45, min(j1, n_v - 1.4)
        L = []
        for t in np.linspace(0, 1, 9):
            u, v_ = (i0 + dr * t * t + .35 * math.sin(4 * t + ph)) % (n_u - 1), j0 + (j1 - j0) * t
            a_, b_ = int(u), min(n_v - 2, int(v_))
            fu, fv = u - a_, v_ - b_
            p_ = (cap[a_, b_] * (1 - fu) + cap[a_ + 1, b_] * fu) * (1 - fv) + (cap[a_, b_ + 1] * (1 - fu) + cap[a_ + 1, b_ + 1] * fu) * fv
            L.append(p_ * (1 + out_ / np.linalg.norm(p_)) + c0)
        if rr.random() < .55 and not neat:                    # tip drips past the hem and clings to skin or collar
            d_ = L[-1] - L[-2]
            L += [L[-1] + d_ * .8 + np.array((0, 0, -.006)), L[-1] + d_ * 1.3 + np.array((0, 0, -.018))]
        w_ = rr.choice((.0005, .0007, .0010, .0014, .0020))
        g.tube(L, [w_ * (.55 + .45 * math.sin(math.pi * min(1, .15 + .8 * t))) * (1 - .75 * max(0, t - .7) / .3) for t in np.linspace(0, 1, len(L))], lk, 5, M=m)
    return (cap + c0).reshape(-1, 3)


def hood(g, mt, cap, look, seed):
    """Hood worn up: it is cut round the hair (14 mm of air everywhere) in the head's own frame, so it turns, nods and
    tips with the head; only its hem stays with the collar. The face opening is hemmed with a drawcord."""
    m = head_frame(1.490, *look)
    c0 = np.array((-.010, 0, .104))
    d = cap - c0
    rc = np.linalg.norm(d, axis=1)
    uc = d / rc[:, None]
    r = random.Random(seed * 17 + 3)
    p1, p2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
    Q = []
    for i in range(41):
        a = math.radians(47 + (313 - 47) * i / 40)            # opening faces +X
        row = []
        for t in np.linspace(0, 1, 26):
            el = math.radians(-46 + 134 * t)                  # from the collar up and over the crown
            u = np.array((math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)))
            front = max(0, math.cos(a)) * (1 - max(0, t - .75) / .25)
            rr = .122 + .012 * (1 - t) + .034 * front + .010 * math.exp(-((el - .5) / .5) ** 2) * (math.cos(a) < -.2)
            near = uc @ u > .955
            if near.any():
                rr = max(rr, float(rc[near].max()) + .014)
            rr += .0040 * math.sin(6 * a + 5 * t + p1) + .0030 * math.sin(11 * a - 7 * t + p2) + .0045 * math.sin(3 * a + 13 * t) * (1 - t)
            row.append(c0 + u * rr * np.array((1.0, .96, 1.0)))
        Q.append(row)
    Q = np.array(Q)
    k = np.ones(3) / 3
    for _ in range(2):                                        # cloth bridges, it does not trace
        P_ = np.concatenate([Q[:1], Q, Q[-1:]])
        Q = np.maximum(np.linalg.norm(Q - c0, axis=2), np.linalg.norm((P_[:-2] + P_[1:-1] + P_[2:]) / 3 - c0, axis=2))[..., None] * ((Q - c0) / np.linalg.norm(Q - c0, axis=2, keepdims=True)) + c0
    X = np.array(m)
    W_ = Q @ X[:3, :3].T + X[:3, 3]
    ts = np.linspace(0, 1, 26)
    for j in range(5):                                        # the lowest rows settle onto the shoulders
        q = (1 - ts[j] / ts[5]) ** 1.5
        for i in range(41):
            a = math.radians(47 + (313 - 47) * i / 40)
            base = np.array((.128 * math.cos(a) - .012, .118 * math.sin(a), 1.425 + .010 * math.sin(5 * a + p1)))
            W_[i, j] = W_[i, j] * (1 - q) + base * q
    g.grid(W_, mt)
    rim = [tuple(p) for p in W_[0]] + [tuple(p) for p in W_[-1][::-1]]
    g.tube(rim, .0042, mt, 6)
    for s, e in ((-1, W_[0][3]), (1, W_[-1][3])):             # drawcord ends
        g.tube([tuple(e), (e[0] + .012, e[1] * .9, e[2] - .035), (e[0] + .016, e[1] * .86, e[2] - .085)], .0019, M("lace"), 5)


GAIT, SPEED, POSES = 30, .84, 6                               # frames per cycle, m/s, shape keys


def leg_pose(phase, stride):
    """Foot offset, lift and pitch for one leg of a walk cycle (phase in turns)."""
    if not stride:
        return 0.0, 0.0, 0.0
    t = phase % 1.0
    if t < .58:                                              # planted, carried back under the body
        return stride * (.2436 - .4872 * t / .58), 0.0, 0.0
    q = (t - .58) / .42
    e = q * q * (3 - 2 * q)
    return stride * (-.2436 + .4872 * e), .085 * math.sin(math.pi * q), 22 * math.sin(math.pi * q) * (1 - q)


def stance(seed, stride, phase):
    """Feet of a figure: {side: (dx, lift)}; standing people rest on one leg."""
    if stride:
        return {s: leg_pose(phase + (.5 if s > 0 else 0), stride)[:2] for s in (-1, 1)}
    r = random.Random(seed * 7 + 1)
    return {-1: (r.uniform(-.05, .09), 0.0), 1: (r.uniform(-.07, .06), 0.0)}


def drapes(seed, hem, pack, stride=0.0):
    """Simulated poncho grids for a figure: one, or POSES of them round the stride."""
    r = random.Random(seed * 13 + 5)
    poses = [stance(seed, stride, q / GAIT) for q in range(GAIT)] if stride else [stance(seed, 0, 0)]
    return cloth.drape(poses, hem, r.uniform(-.9, .9), r.uniform(-9, 9), r.uniform(-.022, .022), bool(pack), r.uniform(.35, .9), GAIT // POSES)


def crisp(P, seed, pack, amp=.55):
    """A closer look at a simulated sheet: twice the grid, then what the solver was too coarse for. Folds fan out under
    tension from the shoulder points, the lifted elbow and the pack straps, and the film keeps the creases it was packed with."""
    def fine(A, closed):                                      # Catmull-Rom midpoints along axis 0
        a, b, c, d = (np.roll(A, 1, 0), A, np.roll(A, -1, 0), np.roll(A, -2, 0))
        mid = (-a + 9 * b + 9 * c - d) / 16
        if not closed:
            mid[0], mid[-2], mid = (A[0] + A[1]) / 2, (A[-2] + A[-1]) / 2, mid[:-1]
        out = np.empty((len(A) + len(mid), *A.shape[1:]))
        out[::2], out[1::2] = A, mid
        return out
    P = fine(P.astype(float), True); P = fine(P.transpose(1, 0, 2), False).transpose(1, 0, 2)
    tu, tv = np.roll(P, -1, 0) - np.roll(P, 1, 0), np.gradient(P, axis=1)
    N = np.cross(tu, tv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    N *= np.sign((N[..., :2] * P[..., :2]).sum(-1, keepdims=True) + 1e-9)
    r = random.Random(seed * 5 + 2)
    d = np.zeros(P.shape[:2])
    pts = [(.02, s * .185, 1.375, r.randint(9, 12), 1.0, .30) for s in (-1, 1)] + [(.09, r.choice((-1, 1)) * .235, 1.09, 11, .9, .22)]
    if pack:
        pts += [(x, s * .108, z, 13, .75, .15) for s in (-1, 1) for x, z in ((.13, 1.32), (-.11, 1.41))] + [(-.20, s * .15, .94, 10, .9, .20) for s in (-1, 1)]
    a_ = np.arctan2(P[..., 1], P[..., 0])
    for x, y, z, n, k, L in pts:
        du = np.remainder(a_ - math.atan2(y, x) + math.pi, 2 * math.pi) - math.pi
        u, v = du * .24, P[..., 2] - z
        q = np.hypot(u, v); th = np.arctan2(v, u)
        fan = np.sin(n * th + r.uniform(0, 6.3) + 1.2 * np.sin(2 * th + r.uniform(0, 6.3)))
        d += k * .0062 * (np.maximum(fan, -.35) ** 3 + .30 * fan) * np.minimum(q / .05, 1) * np.exp(-(q / L) ** 1.6)
    s1, s2 = r.uniform(0, 50), r.uniform(0, 50)
    from mathutils import noise
    for i in range(P.shape[0]):
        for j in range(4, P.shape[1]):
            x, y, z = P[i, j]
            n1 = noise.noise(Vector((x * 7 + s1, y * 7, z * 1.7 + 2.1 * math.sin(x * 4 + s2))))
            n2 = noise.noise(Vector((x * 13 + 1.3 * z, y * 13 + s2, z * 5.5 + s1)))
            d[i, j] += .0060 * (.32 - abs(n1) * 1.7) + .0032 * (.30 - abs(n2) * 1.7)
    d *= amp * np.clip((np.arange(P.shape[1]) - 3) / 8, 0, 1)
    return P + N * d[..., None]


def figure(seed, mat, pack=None, hood_up=False, hair="short", shoes="shoe_dark", trousers="trouser", hem=.42, stride=0.0, phase=0.0, sheet=None, look=None):
    """Poncho figure facing +X, ~1.70 m tall: cloth-simulated PVC over real clothes.
    Topology is identical for every phase, so walk poses stack as shape keys."""
    r = random.Random(seed)
    g = Geo()
    ph = [r.uniform(0, 6.283) for _ in range(6)]
    pose = stance(seed, stride, phase)
    legs = {s: (*pose[s], leg_pose(phase + (.5 if s > 0 else 0), stride)[2]) for s in (-1, 1)}
    bob = -.012 * math.cos(4 * math.pi * phase) if stride else 0.0
    g.M = T(0, 0, bob)
    P = sheet if sheet is not None else crisp(drapes(seed, hem, pack, stride)[0], seed, bool(pack))
    look = look or (r.uniform(-3, 13), r.uniform(-24, 24) * (not stride), r.uniform(-6, 6))      # chin down against the rain, heads turned
    mt = M(mat)
    g.grid(P, mt, closed_u=True, flip=True)
    # clothes under the sheet: seen through the wet PVC
    from mathutils.bvhtree import BVHTree
    nu, nv = P.shape[:2]
    tree = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * nv + j, (i + 1) % nu * nv + j, (i + 1) % nu * nv + j + 1, i * nv + j + 1) for i in range(nu) for j in range(nv - 1)])
    J_ = []
    for a in np.linspace(0, 2 * math.pi, 41):                 # jumper: always 14 mm inside the sheet, whatever fold lies against it
        row = []
        for z in np.linspace(1.455, .74, 30):
            zs = (.74, .80, .92, 1.10, 1.30, 1.36, 1.40, 1.46)      # shoulders close in to a crew neck that stays inside the lowered hood
            rr = 1.0
            d = Vector((np.interp(z, zs, (.086, .100, .092, .098, .098, .080, .050, .044)) * math.cos(a), np.interp(z, zs, (.143, .166, .152, .163, .160, .110, .054, .048)) * math.sin(a), 0))
            u = d.normalized()
            hit = min((h[3] for h in (tree.ray_cast(Vector((0, 0, z + dz)), Matrix.Rotation(t, 3, "Z") @ u) for t in (-.10, 0, .10) for dz in (-.012, 0, .012)) if h[0]), default=9)
            row.append(tuple(u * max(.020, min(rr * d.length, hit - .014)) + Vector((0, 0, z))))
        J_.append(row)
    g.grid(J_, M("jumper"))
    if hood_up:
        hood(g, mt, head(g, 1.490, "short", seed, *look, locks=False), look, seed)      # long hair is tucked down the collar
    else:                                                    # hood thrown back: a soft roll round the neck that hangs down between the shoulders
        Q = []
        for i in range(73):
            a = math.radians(48 + 264 * i / 72)
            bk_ = max(0, -math.cos(a)) ** 1.4
            row = []
            for t in np.linspace(0, 1, 25):
                dn = (.040 + .135 * bk_) * t ** 1.25
                rr = .064 + .046 * math.sin(min(1, t * 1.9) * math.pi / 2) + .030 * math.sin(t * math.pi) * (.4 + bk_) + .020 * t * bk_
                rr += .0050 * math.sin(4 * a + ph[1] + 3 * t) * t + .0035 * math.sin(9 * a - 5 * t + ph[2]) * t * (1 - .5 * t)
                row.append((rr * math.cos(a) * 1.12 - .014, rr * math.sin(a), 1.490 + .020 * math.sin(min(1, t * 3) * math.pi) - dn + .004 * math.sin(6 * a + ph[3]) * t))
            Q.append(row)
        g.grid(Q, mt)
        g.tube([p_[-1] for p_ in Q], .0036, mt, 6)
        head(g, 1.500, hair, seed, *look)
    # trousers and shoes
    tm, sm = M(trousers), M(shoes)
    for s in (-1, 1):
        dx, lift, pit = legs[s]
        toe = r.uniform(-9, 9)
        knee = (dx * .45 + (.05 + .7 * lift if stride else 0), s * .080, .50 + .5 * lift)
        ankle = (dx - .02 * (lift > 0), s * .085, .075 + lift)
        ts = np.linspace(0, 1, 14)
        C = np.array([np.array((0, s * .075, .86)) * (1 - t) ** 2 + 2 * np.array(knee) * t * (1 - t) + np.array(ankle) * t * t for t in ts])
        g.tube(C, [.088 - .022 * t + .006 * math.sin(t * 21 + s) * t for t in ts], tm, 16)
        m = T(dx, s * .085, .012 + lift - bob) @ Ry(pit) @ Rz(toe)
        def last(t, inner):                                   # half width of the sole, heel to toe, straighter on the inside
            h_ = .033 * math.sqrt(max(0, 1 - max(0, (.12 - t) / .12) ** 2)) + (.0150 - .006 * inner) * math.sin(math.pi * min(1, max(0, (t - .22) / .88)) ** .9)
            return max(.0008, h_ * math.sqrt(max(0, 1 - max(0, (t - .80) / .20) ** 2.4)))
        top_ = lambda t: float(np.interp(t, (0, .06, .22, .34, .50, .66, .82, .94, 1), (.040, .060, .078, .080, .066, .052, .044, .034, .020)))
        L, X_ = [], lambda t: -.088 + .272 * t
        ts_ = np.r_[np.linspace(0, .12, 6), np.linspace(.18, .80, 12), np.linspace(.84, 1, 8)]
        for t in ts_:
            a_, b_ = last(t, s < 0), last(t, s > 0)          # +Y side, -Y side
            L.append([(X_(t), (a_ if math.cos(b) > 0 else b_) * math.copysign(abs(math.cos(b)) ** .62, math.cos(b)) * (1 if math.sin(b) < 0 else 1 - .42 * math.sin(b) ** 2), .016 + (top_(t) - .016) * max(0, math.sin(b)) ** .80) for b in np.linspace(-.35, math.pi + .35, 17)])
        g.grid(L, sm, M=m, flip=False)
        rim_ = [(X_(t), last(t, s < 0) + .0035) for t in ts_] + [(X_(t), -last(t, s > 0) - .0035) for t in ts_[::-1]]
        g.prism([p_ for q_, p_ in enumerate(rim_) if q_ == 0 or math.dist(p_, rim_[q_ - 1]) > .0015][::-1], .026, M("food_white" if shoes == "shoe_white" else "trim_black"), m @ T(0, 0, -.004))
        for q_ in range(5):                                   # laces over the tongue
            x_ = .012 + q_ * .017
            z_ = top_((x_ + .088) / .272) + .002
            g.tube([(x_ - .004, -.024, z_ - .010), (x_, 0, z_), (x_ + .004, .024, z_ - .010)], .0022, M("food_white" if shoes == "shoe_white" else "lace"), 5, M=m)
    if pack:                                                 # daypack over the poncho
        b = M(pack)
        m = T(-.205, 0, 1.115) @ Ry(-4)

        def pillow(c, s_, e=.42, sag=0.0):                    # stuffed fabric volume: superellipsoid with a little slump
            P_ = []
            for i in range(41):
                a = 2 * math.pi * i / 40
                row = []
                for t in np.linspace(-1, 1, 21):
                    b_ = t * math.pi / 2
                    pw = lambda v, k: math.copysign(abs(v) ** k, v)
                    cx, cy, cz = pw(math.cos(b_), e) * pw(math.cos(a), e), pw(math.cos(b_), e) * pw(math.sin(a), e), pw(math.sin(b_), e)
                    k = 1 + sag * (-cz) * .12
                    row.append((c[0] + s_[0] / 2 * cx * k + .004 * math.sin(9 * a + 5 * t), c[1] + s_[1] / 2 * cy * k, c[2] + s_[2] / 2 * cz))
                P_.append(row)
            g.grid(P_, b, M=m)
        pillow((-.050, 0, 0), (.185, .295, .44), .46, 1); pillow((-.135, 0, -.085), (.075, .235, .20), .40, 1); pillow((-.122, 0, .100), (.060, .210, .105), .40)
        for z0_, w0 in ((.205, .13), (-.005, .11)):           # welted zips
            g.tube([(-.05 - (.098 if z0_ < .1 else .088) * math.cos(a), w0 * 1.02 * math.sin(a), z0_ - .02) for a in np.linspace(-1.35, 1.35, 17)], .0036, M("trim_black"), 6, M=m)
        g.tube([(-.128, .10, .155), (-.146, 0, .165), (-.128, -.10, .155)], .004, M("alu"), 6, M=m)
        g.tube([(-.160, -.095, .012), (-.163, 0, .018), (-.160, .095, .012)], .0035, M("alu"), 6, M=m)
        g.tube([(-.03, .05, .215), (-.05, .03, .265), (-.05, -.03, .265), (-.03, -.05, .215)], .009, b, 6, M=m)
        for s in (-1, 1):
            W_ = [(-.13, s * .095, 1.33), (-.06, s * .110, 1.448), (.06, s * .112, 1.425), (.150, s * .112, 1.30), (.166, s * .108, 1.22)]
            Pn = []
            for i in range(len(W_) - 1):
                for t in np.linspace(0, 1, 5, endpoint=False):
                    Pn.append(tuple(np.array(W_[i]) * (1 - t) + np.array(W_[i + 1]) * t))
            Pn = np.array(Pn); tn = np.gradient(Pn, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)      # flat padded webbing, tucked under the cape's arm fold
            nn = Pn - np.array((-.02, 0, 0)); nn[:, 2] = 0; nn /= np.linalg.norm(nn, axis=1, keepdims=True); sd = np.cross(tn, nn)
            g.grid([[p + n_ * .006 + q * w for w in (-.021, -.018, .018, .021)] for p, n_, q in zip(Pn, nn, sd)], b); g.tube(Pn + nn * .0062 + sd * .017, .0016, M("trim_black"), 4); g.tube(Pn + nn * .0062 - sd * .017, .0016, M("trim_black"), 4)
    return g




def walker(name, *args, offset=0, **kw):
    """Walking figure: POSES phases as shape keys driven by plain cyclic keyframes."""
    sheets = drapes(args[0], args[7], args[2], 1.0)
    me = figure(*args, stride=1.0, phase=0.0, sheet=sheets[0], **kw).mesh(name, 50)
    o = bpy.data.objects.new(name + "_tmp", me)
    o.shape_key_add(name="phase_0")
    n = len(me.vertices)
    for q in range(1, POSES):
        co = np.concatenate(figure(*args, stride=1.0, phase=q / POSES, sheet=sheets[q], **kw).v).astype(np.float32)
        assert len(co) == n, name
        o.shape_key_add(name=f"phase_{q}").data.foreach_set("co", co.ravel())
    sk = me.shape_keys
    for q in range(1, POSES):
        kb = sk.key_blocks[q]
        for d, v in ((q - 1, 0.0), (q, 1.0), (q + 1, 0.0), (q - 1 + POSES, 0.0)):
            kb.value = v
            kb.keyframe_insert("value", frame=1 + offset + d * GAIT / POSES)
    for fc in fcurves(sk.animation_data):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")
    bpy.data.objects.remove(o)
    return me


SHAFT = (.130, .090)                                         # the pole stands before the shoulder, never through the head


def umbrella(mat, R=.56, seed=0):
    """Eight gores cut and sewn: every panel is stretched straight between its two ribs and dished between hub and hem, the
    seams stand up a little, the hem is folded over and scallops inwards between the tips. Origin on the canopy's axis."""
    g = Geo()
    c, al, bk = M(mat), M("alu"), M("trim_black")
    nu, nv = 17, 25
    rib = lambda t: (R * math.sin(1.18 * t) / math.sin(1.18), .262 * (1 - t ** 2.05) - .012 * t)      # fibreglass rib bent into its bow
    ts = np.linspace(.0, 1, nv) ** .92
    for q in range(8):
        a0, a1 = q * math.pi / 4, (q + 1) * math.pi / 4
        P, uv = [], []
        run = np.r_[0, np.cumsum([math.dist(rib(a), rib(b)) for a, b in zip(ts[:-1], ts[1:])])]
        for i in range(nu):
            s = i / (nu - 1)
            row, ur = [], []
            for t, l in zip(ts, run):
                x, z = rib(max(t, .012))
                A, B_ = np.array((x * math.cos(a0), x * math.sin(a0))), np.array((x * math.cos(a1), x * math.sin(a1)))
                b = 4 * s * (1 - s)
                xy = (A * (1 - s) + B_ * s) * (1 - .045 * b * t ** 5)      # chord between the ribs, hem cut hollow
                z_ = z - .017 * b * math.sin(math.pi * min(1, t * .93)) - .004 * b * t ** 6 + .0022 * (1 - min(1, min(s, 1 - s) * 22)) * (t > .05)
                row.append((*xy, z_)); ur.append(((s - .5) * 2 * x * math.sin(math.pi / 8) + .31 * q, l + .07 * q))
            P.append(row); uv.append(ur)
        g.grid(P, c, uv=uv)
        g.tube([p[-1] for p in P], .0026, c, 6)               # folded hem
    for q in range(8):
        a = q * math.pi / 4
        at = lambda t, dz=0.0: (rib(t)[0] * math.cos(a), rib(t)[0] * math.sin(a), rib(t)[1] + dz)
        g.tube([at(t, -.0045) for t in np.linspace(.03, 1.0, 14)], .0021, al, 6)
        k = .50
        g.tube([(.013 * math.cos(a), .013 * math.sin(a), -.075), at(k, -.010)], .0019, al, 5); g.lathe([(.0036, -.004), (.0036, .004)], al, 8, T(*at(k, -.008)))
        e = np.array(at(1.0)); u = np.array((math.cos(a), math.sin(a), -.42)); u /= np.linalg.norm(u)
        g.tube([e - u * .006, e + u * .010, e + u * .017], [.0030, .0030, .0040], bk, 8)      # rib tips
    g.lathe([(.0135, -.100), (.0135, -.060), (.0165, -.056), (.0165, -.048), (.007, -.044)], bk, 16)      # runner
    g.lathe([(.020, .246), (.024, .254), (.016, .262), (.0075, .266), (.0060, .292), (.0040, .322), (.0001, .324)], bk, 16)      # crown cap and ferrule
    g.cyl((0, 0, -.60), (0, 0, .255), .0052, al, 10)
    return g.mesh("umbrella_" + mat, 60)


def vendor(seed=5, look=(24, -14, 5), arms=(((-.16, .20, -.97), (-.42, -.66, -.62)), ((-.20, -.17, -.97), (-.44, .62, -.65))), shirt="smock", hair="short", lean=7):
    """Hawker at work: a trunk and two arms cut from the body mesh, dressed in a washed-out long-sleeved top that is a finger
    looser than he is, a canvas apron tied over it and a towel round the neck; chin down, watching the pans, one shoulder
    dropped, arms folded behind the back while the pans simmer. The sleeves end there, out of every view, and nothing is modelled past them."""
    from mathutils import noise
    from mathutils.bvhtree import BVHTree
    from modules.taxi import subd_mesh
    g = Geo()
    Z = 1.500
    up, fo = [a[0] for a in arms], [a[1] for a in arms]
    V, F, cuffs = heads.garment(MIX[seed % len(MIX)], up, fo, cuff=.97)
    def normals(V, F):
        n = np.zeros_like(V)
        for q in F:
            c = np.cross(V[q[2]] - V[q[0]], V[q[-1]] - V[q[1]])
            for i in q:
                n[i] += c
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    nb = [set() for _ in V]
    for q in F:
        for a, b in zip(q, q[1:] + q[:1]):
            nb[a].add(b); nb[b].add(a)
    nb = [list(s) for s in nb]
    V = V + normals(V, F) * .013
    for _ in range(9):                                        # jersey spans what the body would show
        V = V + .5 * (np.array([V[s].mean(0) for s in nb]) - V)
    V = V + normals(V, F) * .008
    trunk = np.abs(V[:, 1]) < .20
    z0 = V[:, 2]
    k = 1 + trunk * (.02 + .16 * np.clip((-.26 - z0) / .26, 0, 1))      # it hangs from the chest, it does not follow the waist
    V[:, 0] = (V[:, 0] - .01) * k + .01; V[:, 1] *= 1 + (k - 1) * .55
    v, f = subd_mesh(V, F, 2)
    n = normals(v, f)
    s_ = seed * 3.7
    d = np.empty(len(v))
    for i, p in enumerate(v):
        side = abs(p[1]) > .185
        w = Vector((p[0] * 9 + s_, p[1] * 9, p[2] * (15 if side else 7) + (9 * p[0] + 7 * abs(p[1])) * 2))      # rings on the sleeves, long slants on the trunk
        a, b = noise.noise(w), noise.noise(w * 2.3 + Vector((4, 1, 7)))
        d[i] = (.0088 if side else .0100) * (.42 - 1.9 * abs(a) ** .8) + .0046 * (.32 - 1.7 * abs(b) ** .85)      # creases meet in sharp valleys, cloth stays round between them
    v = v + n * d[:, None]
    me = T(0, 0, Z)
    g.add(v, f, M(shirt), None, True, M=me)
    for s, sg in zip((0, 1), (1, -1)):                        # sleeve ends: a ribbed cuff, closed
        c, a = cuffs[s], np.array(fo[s], float); a /= np.linalg.norm(a)
        m = me @ Matrix.Translation(c - a * .012) @ Vector(a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        g.lathe([(.047, -.030), (.050, .0), (.047, .020), (.040, .026), (.0001, .026)], M(shirt), 26, m)
    g.lathe([(.108, -.092), (.092, -.062), (.074, -.040), (.069, -.034), (.065, -.038), (.066, -.080)], M(shirt), 36, me @ T(-.014, 0, 0) @ Ry(9) @ S(.94, 1, 1))      # ribbed crew neck
    tree = BVHTree.FromPolygons((v + (0, 0, Z)).tolist(), f)

    def on(y, z, off=.010):                                   # lay a point on the front of the cloth
        h = [tree.ray_cast(Vector((.9, y + a, z + b)), Vector((-1, 0, 0)))[0] for a in (-.02, 0, .02) for b in (-.02, 0, .02)]
        return max([q.x for q in h if q and .02 < q.x < .26] or [.120]) + off
    ap = M("apron_dark")
    Q = np.array([[(0, u * (.098 + .115 * min(1, max(0, t - .16) * 3.2) ** .8), 1.315 - .66 * t) for t in np.linspace(0, 1, 30)] for u in np.linspace(-1, 1, 41)])
    X = np.array([[on(y * .92, max(z, .97), .014) for _, y, z in row] for row in Q])
    for _ in range(10):                                       # stiff canvas spans the folds underneath, then falls straight from the belly
        X[1:-1] = np.maximum(X[1:-1], (X[:-2] + X[2:]) / 2); X[:, 1:-1] = np.maximum(X[:, 1:-1], (X[:, :-2] + X[:, 2:]) / 2)
    u_, t_ = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 30), indexing="ij")
    X += .010 * np.clip((t_ - .45) / .5, 0, 1) * np.sin(u_ * 7.5 + s_) + .0035 * np.sin(u_ * 3 + t_ * 9 + s_) - .024 * np.abs(u_) ** 3 + .075 * np.clip((t_ - .52) / .48, 0, 1)
    Q[..., 0] = X
    g.grid(Q, ap)
    for e in (Q[:, 0], Q[0], Q[-1]):
        g.tube([tuple(p) for p in e], .0036, ap, 6)
    pk = Q[11:30, 13:20] + np.array((.007, 0, 0))
    g.grid(pk, ap); g.tube([tuple(p) for p in pk[:, 0]], .0028, ap, 5)
    for sg in (-1, 1):
        L = [(on(sg * (.096 - .022 * t), 1.315 + .10 * t, .009), sg * (.096 - .022 * t), 1.315 + .10 * t) for t in np.linspace(0, 1, 7)]
        g.tube(L + [(.012, sg * .074, 1.445), (-.055, sg * .050, 1.452), (-.085, 0, 1.450)], .0072, ap, 6)
        w = [(on(sg * y, 1.045, .008), sg * y, 1.045 - .1 * (y - .16)) for y in np.linspace(.17, .20, 3)]
        g.tube(w + [(.02, sg * .205, 1.035), (-.08, sg * .165, 1.035)], .0060, ap, 6)      # waist ties
    P = []                                                    # a wrung-out towel round the neck, one end hanging down the chest
    for i in range(61):
        a = math.radians(-178 + 336 * min(1, i / 44))
        e = max(0, (i - 44) / 16)
        c = np.array((-.012 + .080 * math.cos(a + math.pi), .084 * math.sin(a + math.pi), 1.448 - .024 * math.cos(a))) if not e else np.array((0, -.046 - .008 * e, 1.462 - .215 * e ** 1.1))
        if e:
            c[0] = on(c[1], c[2], .016)
        P.append(c)
    P = np.array(P)
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    out_ = P - np.array((-.012, 0, 0)); out_[:, 2] = 0; out_ /= np.linalg.norm(out_, axis=1, keepdims=True); bi = np.cross(tg, out_)
    g.grid([[tuple(p + (o * math.cos(q) * (1 - .35 * max(0, (i - 44) / 16)) + b * math.sin(q) * (1 + .7 * max(0, (i - 44) / 16))) * (.0150 + .0030 * math.sin(5 * q + i * .55))) for q in np.linspace(0, 2 * math.pi, 16, endpoint=False)] for i, (p, o, b) in enumerate(zip(P, out_, bi))], M("neck_towel"), closed_v=True)
    g.lathe([(.056, 1.425), (.060, 1.485), (.054, 1.535)], M("skin"), 24)
    head(g, Z, hair, seed, *look, neat=True)
    bend = T(0, 0, .95) @ Rx(3.5) @ Ry(lean) @ T(0, 0, -.95)      # bowed over the counter from the waist
    X = np.array(bend)
    g.v = [np.asarray(a, float) @ X[:3, :3].T + X[:3, 3] for a in g.v]
    tm = M("trouser")
    for sg in (-1, 1):                                        # legs behind the cart
        g.tube([(-.045, sg * .078, .93), (-.015, sg * .086, .50), (-.03, sg * .092, .06)], [.086, .072, .060], tm, 16)
        g.box((.03, sg * .092, .035), (.26, .088, .070), M("trim_black"), bev=.022)
    return g


def lane_y(x):
    """Far-side walking line: behind the hawker by the shopfronts, clear of the tanks beyond."""
    t = min(1, max(0, (x + 3.2) / 2.6))
    return 13.11 - .59 * t * t * (3 - 2 * t)


def build(coll):
    r = random.Random(8)
    F = {
        "dark_pack": figure(1, "pon_dark", "bag_black", False, "long", "shoe_white", hem=.40, look=(9, -20, -5)),
        "olive": figure(2, "pon_olive", None, False, "short", "shoe_white", "trouser", .36, look=(15, 14, 7)),
        "black_pack": figure(3, "pon_black", "bag_black", True, "short", "shoe_dark", hem=.44),
        "clear": figure(4, "pon_clear", None, True, "long", "shoe_dark", "trouser_b", .40),
        "clear_pack": figure(5, "pon_clear", "bag_black", False, "long", "shoe_white", hem=.34),
        "navy": figure(6, "pon_navy", None, True, "short", "shoe_dark", "trouser", .46),
        "olive_pack": figure(7, "pon_olive", "bag_grey", True, "bob", "shoe_dark", "trouser", .42),
        "dark": figure(10, "pon_dark", None, False, "long", "shoe_dark", "trouser", .40),
    }
    F = {k: g.mesh("person_" + k, 50) for k, g in F.items()}
    HOODED = {"black_pack": 3, "clear": 4, "navy": 6, "olive_pack": 7}
    for k in HOODED:
        F[k]["hood_up"] = 1                                   # checks/audit.py tests these for hair outside the hood
    F["walk_navy"] = walker("person_walk_navy", 16, "pon_navy", None, True, "short", "shoe_dark", "trouser", .50)
    F["walk_clear"] = walker("person_walk_clear", 18, "pon_clear", None, True, "bob", "shoe_white", "trouser", .48, offset=6)
    F["walk_black"] = walker("person_walk_black", 19, "pon_black", "bag_grey", False, "short", "shoe_white", "trouser_b", .50, offset=13)
    F["walk_olive"] = walker("person_walk_olive", 20, "pon_olive", None, True, "long", "shoe_dark", "trouser", .47, offset=18)
    for k in ("walk_navy", "walk_clear", "walk_olive"):
        F[k]["hood_up"] = 1
    U = {m: umbrella(m) for m in ("umb_black", "umb_clear", "umb_plaid", "umb_plaid_b")}
    n = [0]
    placed = []                                              # (track, has umbrella)

    def person(kind, x, y, h, umb=None, s=1.0, path=None, tilt=None, lift=.07, hand=1):
        i = n[0]; n[0] += 1
        root = bpy.data.objects.new(f"PED_{i:03d}", None)
        coll.objects.link(root)
        sway = Ry(r.uniform(-1.5, 4.5)) @ Rx(r.uniform(-2.5, 2.5)) if path is None else Ry(2.0)
        o = inst(F[kind], f"PED_{i:03d}_{kind}", coll, S(s) @ sway); o.parent = root
        if umb:
            lx, ly = tilt or (r.uniform(-.11, .11), r.uniform(-.12, .12))      # canopy lean in world axes
            q = Rz(-h) @ Vector((lx, ly, 1)).normalized()
            u = inst(U[umb], f"PED_{i:03d}_umbrella", coll, T(SHAFT[0] * s, SHAFT[1] * s * hand, (1.775 + lift) * s) @ q.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Rz(r.uniform(0, 45))); u.parent = root
        root.location = (x, y, float(W.ground(x, y)))
        root.rotation_euler = (0, 0, math.radians(h))
        if path is not None:
            key(root, "location", [(f, (px, py, float(W.ground(px, py)))) for f, px, py, _ in path], "LINEAR")
            key(root, "rotation_euler", [(f, (0, 0, math.radians(a))) for f, _, _, a in path], "LINEAR")
        else:                                                # weight shifting, not a statue
            root.keyframe_insert("rotation_euler", frame=1)
            for fc in fcurves(root.animation_data):
                m = fc.modifiers.new("NOISE")
                m.scale, m.strength, m.phase = 95 + 7 * (i % 5), (.022 if fc.array_index < 2 else .07), i * 7.7 + 31 * fc.array_index
        return root

    ts = np.linspace(1, W.FRAMES, 61)
    still = lambda x, y: np.repeat(np.array([[x, y]], float), len(ts), 0)

    def fixed(kind, x, y, h, umb=None, s=1.0, **k):
        placed.append((still(x, y), bool(umb)))
        person(kind, x, y, h, umb, s, **k)
    # near stall queue: the Shot 05 trio, seen from the front three-quarter in Shot 06
    fixed("dark_pack", 2.90, 2.78, -44, "umb_plaid", 1.0, tilt=(-.16, .10), lift=-.03, hand=-1)
    fixed("olive", 3.52, 3.09, -58, None, .97)
    fixed("black_pack", 4.42, 3.46, -74, "umb_black", 1.02, tilt=(-.06, .16), lift=-.05, hand=-1)
    vms = {"near": vendor(5, shirt="shirt_work").mesh("vendor_near", 50), "far": vendor(1, (21, -18, 4), shirt="shirt_work").mesh("vendor_far", 50), "chestnut": vendor(3, (18, 10, -4), shirt="shirt_check").mesh("vendor_chestnut", 50)}
    for nm, x, y, h in (("near", 4.30, 1.13, 152), ("far", -5.62, 12.45, -96), ("chestnut", 11.75, 1.40, 120)):
        vm = vms[nm]
        placed.append((still(x, y), False))
        inst(vm, "VENDOR_" + nm, coll, T(x, y, .0) @ Rz(h))
    fixed("clear", 11.08, 3.08, -80); fixed("dark", 12.18, 3.10, -104)
    # far stall queue: umbrella, hood, umbrella, so no two canopies meet
    fixed("dark_pack", -5.28, 10.80, 66, "umb_clear", .97, tilt=(-.04, -.10), lift=-.05); fixed("black_pack", -4.26, 10.76, 118); fixed("olive", -3.28, 10.84, 134, "umb_plaid_b", .98, tilt=(.07, -.09), lift=-.05)
    fixed("navy", -8.32, 11.02, 38, None, 1.02)
    # far-side foot traffic: one file at one pace, so spacing never changes
    x = -30.0
    kinds = ("walk_navy", "walk_clear", "walk_black", "walk_olive")
    i = 0
    while x < 86:
        fr = list(range(1, W.FRAMES, GAIT)) + [W.FRAMES]
        px = [x - SPEED * (f - 1) / 30 for f in fr]
        path = [(f, q, lane_y(q), 180 + math.degrees(math.atan2(-(lane_y(q + .2) - lane_y(q - .2)), .4)) * -1) for f, q in zip(fr, px)]
        u = (None, "umb_black", None, "umb_clear", None, "umb_plaid")[i % 6] if px[-1] > .4 else None      # no room for a canopy behind the hawker
        xs = x - SPEED * (ts - 1) / 30
        placed.append((np.stack([xs, [lane_y(q) for q in xs]], 1), bool(u)))
        person(kinds[i % 4], x, lane_y(x), 180, u, r.uniform(.95, 1.03), path)
        x += r.choice((1.75, 2.1, 2.6, 3.4)); i += 1
    # Everyone else waits. Rejection against solids, scooters and every other track,
    # with room for both bodies and canopies; checks/audit.py re-proves it on the meshes.
    from modules.vehicles import SCOOTERS
    R_BODY, R_UMB, R_HEAD = .50, .785, .16                    # canopies are held off the shoulder: their reach counts from the person

    TARPS = ((1.45, .9, 5.0, 3.35), (10.45, 1.2, 12.75, 3.15), (-7.35, 10.65, -3.4, 12.75))      # low canvas: hoods only

    def clear(p, umb):
        if umb and any(((p[:, 0] > a - R_UMB) & (p[:, 0] < c + R_UMB) & (p[:, 1] > b - R_UMB) & (p[:, 1] < d + R_UMB)).any() for a, b, c, d in TARPS):
            return False
        for x0, y0, x1, y1 in W.SOLIDS.values():
            dx, dy = np.maximum(np.maximum(x0 - p[:, 0], p[:, 0] - x1), 0), np.maximum(np.maximum(y0 - p[:, 1], p[:, 1] - y1), 0)
            if (np.hypot(dx, dy) < (R_UMB if umb else R_BODY)).any():
                return False
        for sx, sy, _, sh in SCOOTERS:
            c, q = math.cos(math.radians(sh)), math.sin(math.radians(sh))
            u, v = (p[:, 0] - sx) * c + (p[:, 1] - sy) * q, -(p[:, 0] - sx) * q + (p[:, 1] - sy) * c
            if ((np.abs(u) < 1.05 + R_BODY) & (np.abs(v) < .50 + R_BODY)).any():
                return False
        far = p[:, 1] > W.LANE_Y
        if (np.where(far, W.KERB_F + .15 + R_BODY - p[:, 1], p[:, 1] - (W.KERB_N - .15 - R_BODY)) > 0).any():
            return False
        for q, u in placed:
            need = 2 * R_UMB if umb and u else R_UMB + R_HEAD if umb or u else 2 * R_BODY
            if (np.hypot(*(p - q).T) < max(need, 2 * R_BODY)).any():
                return False
        return True

    ks = ("navy", "olive_pack", "clear", "clear_pack", "dark", "olive", "black_pack")
    us = ("umb_black", None, "umb_clear", None, "umb_plaid_b", None, "umb_plaid")

    def crowd(x, y, h, jx=.5, jy=.35):
        k, u = ks[r.randrange(7)], us[r.randrange(7)]
        for n_ in range(500):
            s_ = min(1.6, n_ / 60)
            px, py = x + r.uniform(-jx, jx) * s_, y + r.uniform(-jy, jy) * s_
            if n_ == 250:
                u = None
            if clear(still(px, py), bool(u)):
                return fixed(k, px, py, h + r.uniform(-14, 14), u, r.uniform(.94, 1.04))
    for i in range(9):                                       # waiting along the far kerb and at the dispensary
        crowd(1.2 + i * .85, 11.35, r.choice((86, 94, 170, 10)), .4, .30)
    for x, y, h in ((-7.9, 11.3, 60), (-9.0, 11.6, 100), (-10.3, 11.4, 84), (-12.0, 11.6, 95), (-13.6, 11.5, 90)):
        crowd(x, y, h)
    for i in range(36):                                      # the alley, layered with depth
        crowd(-1.9 if i % 2 else -.7, 14.9 + i * .74, 270 if i % 2 else 90, .30, .6)
    for i in range(14):                                      # shoulder to shoulder outside the Golden Dragon: Shot 05's left edge
        crowd(5.3 + i * .55, 11.4 if i % 3 else 12.4, r.choice((80, 100, 60, 250, 180, 6)), .35, .25)
    for i in range(44):                                      # Golden Dragon side and beyond
        crowd(8.4 + i * .66, 11.45, r.choice((92, 84, 176, 4, 268)), .5, .40)
    for x, y, h in ((8.2, 3.1, 0), (9.5, 2.6, 6), (14.8, 3.1, 0), (15.7, 2.1, 180), (17.1, 3.1, 170), (18.5, 2.1, 0), (22.4, 3.0, 180), (24, 2.2, 0), (26, 3.1, 0), (28, 2.6, 180), (31, 2.8, 0), (33, 2.4, 0)):
        crowd(x, y, h)
    cloth.prune()
