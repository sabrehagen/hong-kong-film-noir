"""Pedestrians, customers and vendors. Rain ponchos drape over everything from
shoulder to shin: no hand, arm, wrist or sleeve geometry is modelled at all."""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, inst, key
from core.mats import M


def hairline(a, style):
    """Lower edge of the hair (unit sphere height) at angle a from the nose."""
    t = abs((a + math.pi) % (2 * math.pi) - math.pi) / math.pi
    lo = {"short": -.55, "bob": -.80, "long": -1.7}[style]
    f = lambda x, p, q: max(0, min(1, (x - p) / (q - p))) ** 2 * (3 - 2 * max(0, min(1, (x - p) / (q - p))))
    side = .02 if style == "short" else lo * .75
    return .50 + (side - .50) * f(t, .27, .37) + (lo - side) * f(t, .47, .60)


def head(g, z, hair="short", face=True, tilt=0.0):
    """Head facing +X, chin near height z: sculpted skull, painted face map, hair cap."""
    m = T(.012, 0, z) @ Ry(tilt)
    nu, nv = 40, 28
    P, uv = [], []
    for i in range(nu + 1):
        a = 2 * math.pi * i / nu
        row, ur = [], []
        for j in range(nv):
            t = math.pi * j / (nv - 1)
            x, y, zz = math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), -math.cos(t)
            r = np.array((x * .094, y * .073, zz * .116))
            if zz < 0:                                       # cheeks narrow smoothly into the jaw
                r[1] *= 1 + .30 * zz; r[0] *= 1 + .10 * zz * (1 if x < 0 else .2)
            if face and x > .2:
                r[0] += .020 * math.exp(-((y / .15) ** 2 + ((zz + .12) / .20) ** 2)) - .007 * math.exp(-(((abs(y) - .37) / .16) ** 2 + ((zz - .10) / .09) ** 2)) + .005 * math.exp(-((y / .26) ** 2 + ((zz + .48) / .07) ** 2)) + .004 * math.exp(-(((abs(y) - .37) / .22) ** 2 + ((zz - .24) / .07) ** 2))
            row.append(r)
            ur.append(((r[1] + .085) / .17, (r[2] + .10 + .02) / .25) if x > 0 else (.03, .5))
        P.append(row); uv.append(ur)
    g.grid(P, M("face"), M=m @ T(0, 0, .10), uv=uv)
    g.cyl((-.012, 0, z - .07), (0, 0, z + .04), .050, M("skin"), 14, r2=.048)
    for s in (-1, 1):
        g.lathe([(.0001, .010), (.016, .005), (.020, -.004), (.0001, -.008)], M("skin"), 10, m @ T(-.004, s * .071, .10) @ Rx(-90 * s) @ S(1.0, 1.5, 1))
    H = []
    for i in range(nu + 1):
        a = 2 * math.pi * i / nu
        lim = hairline(a, hair)
        row = []
        for j in range(14):
            q = 1 - (1 - lim) * j / 13
            r = math.sqrt(max(0, 1 - max(q, -.42) ** 2))
            k = 1.10 + .020 * math.sin(a * 9 + j * .7) + .014 * math.sin(a * 23)
            row.append((r * math.cos(a) * .097 * k - .006, r * math.sin(a) * .077 * k, .10 + max(q, -1) * .121 * 1.04 + (0 if q > -1 else (q + 1) * .13)))
        H.append(row)
    g.grid(H, M("hair"), M=m)


def figure(seed, mat, pack=None, hood=False, hair="short", shoes="shoe_dark", trousers="trouser", hem=.42, stride=0.0):
    """Standing/walking poncho figure facing +X, ~1.70 m tall."""
    r = random.Random(seed)
    g = Geo()
    ph = [r.uniform(0, 6.283) for _ in range(6)]
    nu, nv = 120, 44
    top = 1.455
    P = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        row = []
        for j in range(nv):
            t = j / (nv - 1)                                 # 0 neck -> 1 hem
            z = top - .02 * (t < .02) - (top - hem) * (t ** 1.10)
            sh = min(1, t / .16)
            sh = math.sin(sh * math.pi / 2)
            rx = .062 + (.118 + .055 * t) * sh               # depth
            ry = .062 + (.185 + .040 * t) * sh               # shoulder breadth
            if t < .16:
                z = top - .125 * (t / .16) ** 2.0
            f = t ** 1.15
            fold = (.024 * (1 - 2 * abs(math.sin(4.5 * a + ph[1] + .9 * math.sin(2.4 * t + ph[4])))) + .030 * math.sin(6 * a + ph[0] + 1.1 * math.sin(3.2 * t + ph[1])) + .021 * math.sin(11 * a + ph[2] + 2.0 * t) + .009 * math.sin(19 * a + ph[3] - 3 * t) + .012 * math.sin(3 * a + ph[4])) * f
            fold += .0065 * math.sin(14 * t + 4 * a + ph[5]) * sh
            if pack and math.cos(a) < -.25:
                fold += .035 * math.exp(-((t - .42) / .22) ** 2) * (-math.cos(a) - .25)
            # weight hangs from the shoulders: pinch at mid-back/front
            pin = -.020 * abs(math.cos(a)) ** 3 * math.sin(math.pi * min(1, t * 1.6))
            zz = z + (.022 * math.sin(5 * a + ph[0]) + .012 * math.sin(9 * a + ph[2])) * (t > .97)
            row.append(((rx + fold + pin) * math.cos(a) + stride * .05 * t, (ry + fold) * math.sin(a), zz))
        P.append(row)
    mt = M(mat)
    g.grid(P, mt, closed_u=True, flip=True)
    H = .0
    if hood:
        Q = []
        for i in range(25):
            a = math.radians(38 + (322 - 38) * i / 24)
            row = []
            for t in np.linspace(0, 1, 14):
                zz = math.sin(t * math.pi / 2)
                k = math.cos(t * math.pi / 2) ** .7
                row.append((.128 * k * math.cos(a) - .012 + .035 * (1 - t) * (math.cos(a) > .5) + .006 * math.sin(7 * a + t * 6), .108 * k * math.sin(a) + .004 * math.sin(9 * a), 1.45 + .30 * zz))
            Q.append(row)
        g.grid(Q, mt)
        g.lathe([(.0001, .30), (.06, .285), (.105, .23), (.118, .14), (.10, .03)], mt, 24, T(-.022, 0, 1.46))
        g.tube([Q[0][j] for j in range(14)] + [Q[-1][j] for j in range(13, -1, -1)], .007, mt, 6)
        head(g, 1.475, hair, True)
    else:                                                    # hood pooled behind the neck
        Q = []
        for i in range(29):
            a = math.radians(60 + 240 * i / 28)
            Q.append([((.070 + .060 * math.sin(t * math.pi) + .030 * t) * math.cos(a) * 1.15 - .015, (.074 + .050 * math.sin(t * math.pi) + .018 * t) * math.sin(a), 1.500 - .115 * t + .040 * math.sin(t * math.pi) * (1 + .4 * math.sin(5 * a + ph[1]))) for t in np.linspace(0, 1, 9)])
        g.grid(Q, mt)
        head(g, 1.485, hair, True)
    # trousers and shoes
    tm, sm = M(trousers), M(shoes)
    for s in (-1, 1):
        dx = stride * .20 * s
        pth = [(0, s * .075, .86), (dx * .45, s * .080, .52), (dx, s * .085, .06)]
        ts = np.linspace(0, 1, 14)
        C = np.array([np.array(pth[0]) * (1 - t) ** 2 + 2 * np.array(pth[1]) * t * (1 - t) + np.array(pth[2]) * t * t for t in ts])
        g.tube(C, [.088 - .022 * t + .006 * math.sin(t * 21 + s) * t for t in ts], tm, 16)
        lift = 14 if stride and s < 0 else 0
        m = T(dx, s * .085, .012 + (.03 if lift else 0)) @ Ry(lift) @ Rz(r.uniform(-9, 9))
        L = []
        for t in np.linspace(0, 1, 13):
            w = .046 * math.sqrt(max(0, 1 - (2 * abs(t - .52)) ** 4)) + .001
            h = .085 - .040 * t if t > .35 else .092
            L.append([(-.085 + .265 * t, w * math.cos(b), max(.0, h * .5 + h * .5 * math.sin(b))) for b in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
        g.grid(L, sm, closed_v=True, M=m, flip=True)
        g.box((.045, 0, .006), (.235, .074, .018), M("food_white" if shoes == "shoe_white" else "trim_black"), m, bev=.009)
    if pack:                                                 # daypack over the poncho
        b = M(pack)
        m = T(-.205, 0, 1.115) @ Ry(-4)
        g.box((-.045, 0, 0), (.165, .285, .43), b, m, bev=.055, smooth=False)
        g.box((-.130, 0, -.080), (.06, .225, .205), b, m, bev=.025); g.box((-.118, 0, .105), (.045, .205, .10), b, m, bev=.02)
        g.tube([(-.128, .10, .155), (-.146, 0, .165), (-.128, -.10, .155)], .004, M("alu"), 6, M=m)
        g.tube([(-.160, -.095, .012), (-.163, 0, .018), (-.160, .095, .012)], .0035, M("alu"), 6, M=m)
        g.tube([(-.03, .05, .215), (-.05, .03, .265), (-.05, -.03, .265), (-.03, -.05, .215)], .009, b, 6, M=m)
        for s in (-1, 1):
            W_ = [(-.13, s * .095, 1.33), (-.06, s * .120, 1.448), (.06, s * .125, 1.425), (.150, s * .130, 1.28), (.120, s * .165, 1.08), (-.05, s * .215, .96), (-.17, s * .13, .95)]
            Pn = []
            for i in range(len(W_) - 1):
                for t in np.linspace(0, 1, 5, endpoint=False):
                    Pn.append(tuple(np.array(W_[i]) * (1 - t) + np.array(W_[i + 1]) * t))
            g.tube(Pn, .016, b, 8)
    return g


def umbrella(mat, R=.56, seed=0):
    """Eight-gore canopy, scalloped hem, steel ribs, shaft tucked into the poncho."""
    r = random.Random(seed)
    g = Geo()
    n, m = 64, 14
    P = []
    for i in range(n):
        a = 2 * math.pi * i / n
        gore = abs(math.sin(4 * a))
        P.append([(R * t * (1 - .075 * gore * t ** 2) * math.cos(a), R * t * (1 - .075 * gore * t ** 2) * math.sin(a), .245 * (1 - t ** 2.1) - .028 * gore * t ** 1.4 * (1 - .5 * t)) for t in np.linspace(.001, 1, m)])
    c = M(mat)
    g.grid(P, c, closed_u=True)
    al = M("alu")
    for q in range(8):
        a = q * math.pi / 4
        g.tube([(R * t * math.cos(a), R * t * math.sin(a), .245 * (1 - t ** 2.1) - .004) for t in np.linspace(.02, 1.0, 10)], .0024, al, 5)
        g.tube([(.012 * math.cos(a), .012 * math.sin(a), -.06), (R * .52 * math.cos(a), R * .52 * math.sin(a), .245 * (1 - .52 ** 2.1) - .008)], .0018, al, 4)
        g.lathe([(.004, -.006), (.004, .008), (.0001, .012)], al, 6, T(R * math.cos(a), R * math.sin(a), -.002))
    g.cyl((0, 0, -.62), (0, 0, .25), .0055, al, 8)
    g.lathe([(.010, .235), (.008, .27), (.0035, .30), (.0001, .305)], al, 10)
    return g.mesh("umbrella_" + mat, 60)


def vendor():
    """Aproned hawker; torso sinks behind the pans and steam."""
    g = Geo()
    P = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        P.append([((.062 + (.10 + .02 * t) * math.sin(min(1, t / .22) * math.pi / 2)) * math.cos(a), (.062 + (.165 - .02 * t) * math.sin(min(1, t / .22) * math.pi / 2)) * math.sin(a) + .004 * math.sin(9 * a), 1.46 - .10 * min(1, t / .22) ** 2 - .62 * max(0, t - .1)) for t in np.linspace(0, 1, 16)])
    g.grid(P, M("trouser_b"), closed_u=True, flip=True)
    Q = [[((.125 + .02 * (1 - abs(u))) + .012, u * .135 * (1 if t > .25 else .8), 1.33 - .60 * t) for t in np.linspace(0, 1, 6)] for u in np.linspace(-1, 1, 9)]
    g.grid(Q, M("apron"))
    for s in (-1, 1):
        g.tube([(.13, s * .10, 1.33), (.05, s * .07, 1.47), (-.05, s * .05, 1.475)], .008, M("apron"), 6)
    g.cyl((0, 0, .0), (0, 0, .85), .14, M("trouser"), 16)
    head(g, 1.485, "short", True, 14)
    return g


def build(coll):
    r = random.Random(8)
    F = {
        "dark_pack": figure(1, "pon_dark", "bag_black", False, "bob", "shoe_white", hem=.40),
        "olive": figure(2, "pon_olive", None, False, "short", "shoe_white", "trouser", .36),
        "black_pack": figure(3, "pon_black", "bag_black", True, "short", "shoe_dark", hem=.44),
        "clear": figure(4, "pon_clear", None, True, "long", "shoe_dark", "trouser_b", .40),
        "clear_pack": figure(5, "pon_clear", "bag_black", False, "long", "shoe_white", hem=.34),
        "navy_walk": figure(6, "pon_navy", None, True, "short", "shoe_dark", "trouser", .48, 1.0),
        "olive_walk": figure(7, "pon_olive", "bag_grey", True, "bob", "shoe_dark", "trouser", .46, 1.0),
        "clear_walk": figure(8, "pon_clear", None, True, "bob", "shoe_white", "trouser", .44, 1.0),
        "black_walk": figure(9, "pon_black", "bag_grey", False, "short", "shoe_white", "trouser_b", .46, 1.0),
        "dark_walk": figure(10, "pon_dark", None, False, "long", "shoe_dark", "trouser", .42, .8),
    }
    F = {k: g.mesh("person_" + k, 50) for k, g in F.items()}
    U = {m: umbrella(m) for m in ("umb_black", "umb_clear", "umb_plaid", "umb_plaid_b")}
    n, fixed = [0], []

    def person(kind, x, y, h, umb=None, s=1.0, z=0.0, walk=0.0, tilt=None):
        i = n[0]; n[0] += 1
        if not walk:
            fixed.append((x, y))
        root = bpy.data.objects.new(f"PED_{i:03d}", None)
        coll.objects.link(root)
        o = inst(F[kind], f"PED_{i:03d}_{kind}", coll, S(s)); o.parent = root
        if umb:
            lx, ly = tilt or (r.uniform(-.14, .14), r.uniform(-.16, .16))      # canopy lean in world axes
            q = Rz(-h) @ Vector((lx, ly, 1)).normalized()
            u = inst(U[umb], f"PED_{i:03d}_umbrella", coll, T(.05 * s, .03, 1.775 * s) @ q.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Rz(r.uniform(0, 45))); u.parent = root
        root.location = (x, y, z)
        root.rotation_euler = (0, 0, math.radians(h))
        if walk:
            a = math.radians(h)
            t0 = W.SHOTS[3] if y > 7 else W.SHOTS[4]
            key(root, "location", [(1, (x - math.cos(a) * walk * t0 / 30, y - math.sin(a) * walk * t0 / 30, z)), (1800, (x + math.cos(a) * walk * (1800 - t0) / 30, y + math.sin(a) * walk * (1800 - t0) / 30, z))], "LINEAR")
        return root
    # near stall queue: the Shot 05 trio, seen from the front three-quarter in Shot 06
    person("dark_pack", 3.06, 2.92, -78, "umb_plaid", 1.0, tilt=(-.20, .06))
    person("olive", 3.62, 3.10, -96, None, .99)
    person("black_pack", 4.24, 3.16, -100, "umb_black", 1.0, tilt=(-.18, .08))
    fixed += [(4.04, 1.42), (-5.68, 12.43), (11.75, 1.52)]
    vm = vendor().mesh("vendor", 50)
    inst(vm, "VENDOR_near", coll, T(4.04, 1.42, .0) @ Rz(148))
    inst(vm, "VENDOR_far", coll, T(-5.68, 12.43, .02) @ Rz(-96))
    inst(vm, "VENDOR_chestnut", coll, T(11.75, 1.52, .02) @ Rz(120))
    person("clear", 11.1, 2.98, -70, None); person("dark_walk", 11.85, 3.05, -100, "umb_clear", .97)
    # far stall queue (backs to camera)
    person("black_pack", -4.52, 10.90, 95, "umb_black", 1.0, -.0, tilt=(.05, -.26)); person("dark_pack", -5.05, 10.88, 84, "umb_clear", .97, tilt=(-.08, -.24)); person("olive", -3.99, 10.94, 104, "umb_plaid_b", .98, tilt=(.12, -.24))
    # Everyone else is placed by rejection against solids, scooters and each other's
    # whole 60 s trajectory: overlap-free by construction, re-proved by checks/audit.py.
    from modules.vehicles import SCOOTERS
    R_BODY, GAP = .29, .60
    ts = np.linspace(1, W.FRAMES, 46)
    tracks = [np.repeat(np.array([[x, y]]), len(ts), 0) for x, y in fixed]

    def track(x, y, h, walk):
        a, t0 = math.radians(h), W.SHOTS[3] if y > 7 else W.SHOTS[4]
        d = walk * (ts - t0) / 30
        return np.stack([x + math.cos(a) * d, y + math.sin(a) * d], 1)

    def clear(p):
        for x0, y0, x1, y1 in W.SOLIDS.values():
            dx, dy = np.maximum(np.maximum(x0 - p[:, 0], p[:, 0] - x1), 0), np.maximum(np.maximum(y0 - p[:, 1], p[:, 1] - y1), 0)
            if (np.hypot(dx, dy) < R_BODY).any():
                return False
        for sx, sy, _, sh in SCOOTERS:
            c, q = math.cos(math.radians(sh)), math.sin(math.radians(sh))
            u, v = (p[:, 0] - sx) * c + (p[:, 1] - sy) * q, -(p[:, 0] - sx) * q + (p[:, 1] - sy) * c
            if ((np.abs(u) < 1.0 + R_BODY) & (np.abs(v) < .46 + R_BODY)).any():
                return False
        far = p[:, 1] > W.LANE_Y
        if (np.where(far, W.KERB_F + .15 + R_BODY - p[:, 1], p[:, 1] - (W.KERB_N - .15 - R_BODY)) > 0).any():
            return False
        return all((np.hypot(*(p - q).T) > GAP).all() for q in tracks)

    ks = ("navy_walk", "olive_walk", "clear_walk", "black_walk", "dark_walk", "clear", "black_pack")
    us = ("umb_black", "umb_clear", "umb_plaid_b", "umb_black", None, "umb_clear", "umb_plaid")

    def crowd(k, x, y, h, u, walk, jx=.5, jy=.35):
        for n_ in range(400):
            s_ = min(1, n_ / 60)
            px, py = x + r.uniform(-jx, jx) * s_, y + r.uniform(-jy, jy) * s_
            w_ = walk * (1 if n_ < 200 else .35)
            t = track(px, py, h, w_)
            if clear(t):
                tracks.append(t)
                return person(k, px, py, h, u, r.uniform(.94, 1.04), walk=w_)
    # far pavement, both directions
    for i, (x, y, h) in enumerate(((.75, 11.55, 178), (2.1, 12.3, 6), (3.0, 11.8, 182), (4.1, 12.6, 4), (4.9, 11.7, 176), (5.7, 12.5, 2), (6.6, 11.9, 184), (7.4, 12.6, -4), (1.4, 12.9, 200), (2.4, 11.2, 4), (3.6, 13.0, 90), (4.6, 13.1, 84), (5.9, 11.3, 178), (6.3, 13.0, 95), (.9, 12.6, 30),
                                   (-7.9, 12.6, 6), (-8.6, 11.8, 182), (-9.6, 12.5, 6), (-10.8, 11.6, 178), (-12.4, 12.4, 3))):
        crowd(ks[i % 7], x, y, h + r.uniform(-4, 4), us[(i * 3 + 1) % 7], .12)
    for i in range(22):                                      # alley crowd in two files, layered with depth
        out = i % 2
        crowd(ks[r.randrange(7)], -1.85 if out else -.75, 15.6 + i * 1.02, 270 if out else 90, us[r.randrange(7)], .10, .28, .6)
    for i in range(46):                                      # Golden Dragon side and beyond
        east = i % 2
        crowd(ks[r.randrange(7)], 7.6 + i * .62, 11.25 if east else 12.45, 0 if east else 180, us[r.randrange(7)], .10, .5, .38)
    for x, y, h, k, u in ((8.0, 3.35, 0, "black_walk", None), (9.3, 3.2, 0, "navy_walk", None), (14.6, 3.1, 0, "dark_walk", "umb_clear"), (15.6, 2.2, 180, "olive_walk", "umb_black"), (17.0, 3.2, 180, "clear_walk", "umb_plaid_b"),
                          (18.5, 2.2, 0, "black_walk", "umb_black"), (22.4, 3.0, 180, "navy_walk", "umb_clear"), (24, 2.2, 0, "clear_walk", None), (28, 3.0, 180, "dark_walk", "umb_black"), (33, 2.4, 0, "olive_walk", "umb_clear")):
        crowd(k, x, y, h, u, .12)
