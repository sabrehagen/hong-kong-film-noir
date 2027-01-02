"""Hawker stalls: stainless carts, sagging striped tarps, bulbs, pots, waffle
rack, menu boards, vendors' shelves, foam boxes and crates."""
import math, random
import numpy as np
from mathutils import Matrix, Vector
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst
from core.kit import Parts, place, sign
from core.mats import M, printed
from core.props import _load
from modules.home import filament_bulb

COLL = [None]


def over_rails(P, rails, pitch=.95, air=.0035, soft=.0035):
    """Canvas lies on what carries it. `P`: points of the sheet; `rails`: (from, to, radius) of every pole under it. Over a pole the sheet rides its crown with a hair of air; to either side it leaves it at a slope of `pitch` and is free again
    where it hangs lower than that of its own accord. So a pole can stretch the sheet and never come through it, and a hand's breadth away the sag is what it was."""
    for a, b, r in rails:
        a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a)[:2]; l = np.hypot(*d); t = ((P[..., :2] - a[:2]) @ d) / l ** 2
        q = np.clip(t, 0, 1); off = np.hypot(*np.moveaxis(P[..., :2] - a[:2] - q[..., None] * d, -1, 0)); R = r + air
        need = a[2] + (b - a)[2] * q + np.minimum(R + .0015, R * math.hypot(1, pitch) - pitch * off)
        u = (need - P[..., 2]) / soft; P[..., 2] += soft * np.where(u > 30, u, np.log1p(np.exp(np.minimum(u, 30))))
    return P


def tarp(g, x0, x1, y0, y1, ze, zr, rise, mat="tarp_green", pair=.30, seed=0, drop=.17, rails=()):
    """Hipped tarp: open to +Y and both X ends, eave height ze, ridge height zr.
    Stripes run eave to ridge and wrap the hips. `rails`: the poles it lies on (over_rails)."""
    r = random.Random(seed)
    outer = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    inner = [(x0 + rise, y0), (x0 + rise * 1.05, y1 - rise * 1.05), (x1 - rise * 1.05, y1 - rise * 1.05), (x1 - rise, y0)]
    seg = [math.dist(outer[i], outer[i + 1]) for i in range(3)]
    L = sum(seg)
    n = int(L / .035)
    F_ = np.linspace(0, 1, 17) if not rails else np.unique(np.r_[np.linspace(0, .16, 15), np.linspace(.16, 1, 29)])      # where a pole runs just inside the hem the sheet is finer: it bends round it there
    m = len(F_) - 1
    ph = r.uniform(0, 6)
    P, uv = [], []
    for i in range(n + 1):
        s = L * i / n
        k = 0
        while k < 2 and s > sum(seg[:k + 1]):
            k += 1
        t = (s - sum(seg[:k])) / seg[k]
        o = [outer[k][q] + (outer[k + 1][q] - outer[k][q]) * t for q in (0, 1)]
        q_ = [inner[k][q] + (inner[k + 1][q] - inner[k][q]) * t for q in (0, 1)]
        eave = ze - .050 * math.sin(math.pi * ((t * max(1, round(seg[k] / 1.0))) % 1)) - .012 * math.sin(s * 21 + ph)
        row, ur = [], []
        for f in F_:
            f = float(f)
            z = eave + (zr - eave) * f - .115 * math.sin(math.pi * f) + .016 * math.sin(s * 13 + f * 5 + ph) * math.sin(math.pi * f)
            row.append((o[0] + (q_[0] - o[0]) * f, o[1] + (q_[1] - o[1]) * f, z)); ur.append((s / pair, f))
        P.append(row); uv.append(ur)
    P = np.array(P)
    if rails:
        P = over_rails(P, rails)
    g.grid(P, M(mat), uv=uv)
    V, uv = [], []                                            # scalloped, wind-ruffled valance
    for i in range(n + 1):
        s = L * i / n
        a, b = P[max(0, i - 1), 0], P[min(n, i + 1), 0]
        nr = np.array((-(b - a)[1], (b - a)[0], 0)); nr /= max(np.linalg.norm(nr), 1e-6)
        sc = .035 * abs(math.sin(math.pi * s / pair * 2))
        V.append([P[i, 0] + nr * (.020 * math.sin(s * 24 + ph) * f + .008) - np.array((0, 0, (drop - .035 + sc) * f)) for f in np.linspace(0, 1, 5)])
        uv.append([(s / pair, f * .3) for f in np.linspace(0, 1, 5)])
    g.grid(V, M(mat), uv=uv)
    a, b, c, d = inner                                        # ridge panel to the wall
    g.quad((*a, zr), (*b, zr), (*c, zr), (*d, zr), M(mat), ((0, 0), (0, 1), (8, 1), (8, 0)))
    return P


def canvas(P):
    """A tarp as something to hang things from: its points as a tree of faces (core: tarp returns them)."""
    from mathutils.bvhtree import BVHTree
    n, m = P.shape[:2]
    return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)])


def ceiling(tree, x, y, top):
    """Where a flex that hangs at x, y begins: `top`, or the underside of the canvas if that is lower. Nothing is hung from a point over the roof."""
    h = [q[0].z for q in (tree.ray_cast(Vector((x + d, y, 1.9)), Vector((0, 0, 1))) for d in (-.004, .010, .015)) if q[0]]
    return min([top] + [z - .004 for z in h])


def pot(g, x, y, z, r, h, fill, seed, n=60, spread=1.0):
    st = M("stainless")
    g.lathe([(.0001, 0), (r * .92, 0), (r * .97, .015), (r, h), (r + .010, h + .006), (r + .010, h - .004), (r - .006, h - .006), (r - .012, .02)], st, 36, T(x, y, z))
    rr = random.Random(seed)
    if fill == "lid":
        g.lathe([(r + .008, h + .006), (r * .7, h + .035), (.02, h + .045), (.018, h + .07), (.0001, h + .075)], st, 32, T(x, y, z))
        return
    g.lathe([(.0001, h * .72), (r - .01, h * .72)], M("curry"), 24, T(x, y, z))
    if fill == "ball":
        for i in range(n):
            a, q = rr.uniform(0, 6.283), r * .86 * math.sqrt(rr.random())
            k = .021 * rr.uniform(.9, 1.12)
            zz = z + h * .74 + .055 * spread * (1 - (q / r) ** 2) * rr.uniform(.3, 1.0) + .010
            g.lathe([(k * math.sin(t) + .0001, k * math.cos(t)) for t in np.linspace(0, math.pi, 9)], M("fishball"), 16, T(x + q * math.cos(a), y + q * math.sin(a), zz))
    else:
        for lv in range(2 if fill == "siumai" else 1):
            for i in range(-4, 5):
                for j in range(-4, 5):
                    px, py = i * .042 + lv * .02 + .010 * (j % 2), j * .040
                    if math.hypot(px, py) < r * .86 - lv * .05:
                        k = .019 * rr.uniform(.90, 1.07)
                        m = T(x + px + rr.uniform(-.0035, .0035), y + py + rr.uniform(-.0035, .0035), z + h * .74 + lv * .036 + rr.uniform(-.003, .003)) @ Rz(rr.uniform(0, 360)) @ Rx(rr.uniform(-11, 11))
                        if lv and (py < -.35 * r or rr.random() < .12):      # sold, from the hawker's side inwards
                            continue
                        P = [[(q * k * (1 + .07 * w * math.sin(7 * a + 1.3 * i)) * math.cos(a), q * k * (1 + .07 * w * math.sin(7 * a + 1.3 * i)) * math.sin(a), zz) for q, zz, w in ((.0001, 0, 0), (.86, 0, .2), (1.04, .012, .5), (1.08, .022, 1), (1.00, .0315, 1), (.82, .0350, .7), (.55, .0335, .3), (.0001, .036, 0))] for a in np.linspace(0, 2 * math.pi, 19)]
                        g.grid(P, M("siumai"), M=m, flip=True)      # pleated by hand, no two pinched alike
                        g.lathe([(.0001, .0055), (.0045, .0035), (.0060, 0), (.0001, -.002)], M("charsiu"), 10, m @ T(rr.uniform(-.003, .003), rr.uniform(-.003, .003), .036))      # a dab of crab roe


KIND = {"crate_red": "plastic_crate_02", "crate_green": "plastic_crate_03", "crate_blue": "plastic_crate_03"}
_n = [0]


def crate(g, x, y, z, L, D, H, mat, rz=0):
    """Scanned plastic crate standing where the old lattice box stood."""
    _n[0] += 1
    m = g.M @ T(x, y, z) @ Rz(rz)
    _, dim = _load(KIND[mat])
    k = S(L / dim[0], D / dim[1], H / dim[2])
    for i, (me, q) in enumerate(_load(KIND[mat])[0]):
        inst(me, f"CRATE_{_n[0]:02d}_{i}", COLL[0], m @ k @ q)


def mackerel(g, m, L, bend=0.0):
    """One whole fish lying on its flank: snout to +X, back to +Y, resting on z = 0 of m."""
    fm = M("fish")
    T_ = (0, .03, .08, .15, .24, .36, .50, .64, .76, .86, .93, .97)
    H_ = (.006, .042, .082, .118, .144, .158, .154, .128, .088, .046, .026, .030)
    P, uv = [], []
    sp = lambda t: bend * L * math.sin(math.pi * t) - .25 * bend * L
    for t in np.linspace(0, .97, 30):
        hh = L * float(np.interp(t, T_, H_)) / 2 * 1.25
        wd = hh * (.62 if t < .8 else .62 - .40 * (t - .8) / .17)
        P.append([((.5 - t) * L, sp(t) + hh * math.cos(a), wd * (1 + math.sin(a)) * .98) for a in np.linspace(0, 2 * math.pi, 19)]); uv.append([(t, a / (2 * math.pi)) for a in np.linspace(0, 2 * math.pi, 19)])
    g.grid(P, fm, M=m, uv=uv)
    zc = L * .020
    for s in (1, -1):                                         # the tail: two stiff blades off the wrist, swept back into a fork, each a closed section thick at the root and fine at the tip
        P, uv_ = [], []
        for u in np.linspace(0, 1, 11):
            x = (.5 - .945 - .150 * u ** .82) * L
            y = sp(1) + s * L * (.004 + .118 * u ** 1.15)
            ch, th = L * (.034 * (1 - u) ** .8 + .0045), L * (.0085 * (1 - u) + .0022)
            P.append([(x + ch * math.cos(a), y - s * .35 * ch * math.cos(a), zc + .006 * L * u + th * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)]); uv_.append([(.97, .10 + .05 * u)] * 13)
        g.grid(P, fm, M=m, uv=uv_, flip=s > 0)
        g.add(P[-1][:-1], [tuple(range(12))[::1 if s > 0 else -1]], fm, [[(.97, .15)] * 12], M=m)
    for t0, t1, s, hf in ((.34, .50, 1, .055), (.62, .74, 1, .040), (.62, .74, -1, .040), (.28, .36, -1, .045)):
        P = []
        for u in np.linspace(0, 1, 7):
            t = t0 + (t1 - t0) * u
            hh = L * float(np.interp(t, T_, H_)) / 2 * 1.22
            P.append([((.5 - t - .05 * v) * L, sp(t) + s * (hh * .96 + L * hf * v * (1 - u) ** .8), L * .036 + .0015 * math.sin(20 * u)) for v in (0, .5, 1)])
        g.grid(P, fm, M=m, uv=[[(.5, .06)] * 3 for _ in range(7)])
    hh = L * .055
    e = m @ T((.5 - .072) * L, sp(.07) + L * .012, L * .0385 + L * .0105)
    g.lathe([(.0135 * L, -.004 * L), (.0130 * L, .004 * L), (.0080 * L, .0068 * L)], M("eye_white"), 16, e); g.lathe([(.0082 * L, .0064 * L), (.0060 * L, .0080 * L), (.0001, .0086 * L)], M("iris"), 14, e)


def foam(g, x, y, z, L, D, H, rz=0, label=None, lid=True, seed=0, tilt=0, bed=0.0):
    """Expanded-polystyrene seafood box with proud lid, straps and stencil."""
    # tilt props the back edge up so the catch faces the customer (local +Y is the low side); bed: how far above z the chock under it finds something to stand on
    m = T(x, y, z) @ Rz(rz) @ T(0, D / 2, 0) @ Rx(-tilt) @ T(0, -D / 2, 0)
    c = M("styrofoam")
    r = random.Random(seed)
    lm, lu = printed(label) if label else (None, None)
    if tilt:
        co, ta = math.cos(math.radians(tilt)), math.tan(math.radians(tilt))      # a length of timber on edge, upright on the back rim of the crate, its top sawn to the slope of the box
        under = lambda q: (D / 2 - q) * ta + .010 / co        # the underside of the box and a centimetre more: its rubbed arris comes down over the wood
        c_, y1 = .004, D / 2 - D * co + .010
        y2 = y1 + .045
        P = [(y1 + c_, bed), (y2 - c_, bed), (y2, bed + c_), (y2, under(y2) - c_), (y2 - c_, under(y2 - c_)), (y1 + c_, under(y1 + c_)), (y1, under(y1) - c_), (y1, bed + c_)]
        g.prism(P, L * .8, M("wood_dark"), T(x, y, z) @ Rz(rz) @ frame(Vector((-L * .4, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
    def eps(at, size, r0, r1, s_):
        """A block of beads that has been thrown about the market for years: arrises rubbed round, bites out of the rim."""
        for P, fl in Geo.worn_faces(at, size, seed * 7 + s_, r0, r1, .021):
            g.grid(P, c, M=m, flip=fl)
    eps((0, 0, H * .42), (L, D, H * .84), .009, .022, 1)
    if lid:
        eps((0, 0, H * .90), (L + .024, D + .024, H * .20), .010, .036, 2)
    else:
        for sx in (-1, 1):
            eps((sx * (L / 2 - .02), 0, H * .90), (.04, D - .001, H * .16), .006, .020, 3 + sx)
        for sy in (-1, 1):
            eps((0, sy * (D / 2 - .02), H * .90), (L - .001, .04, H * .16), .006, .020, 6 + sy)
        g.box((0, 0, H * .87), (L - .08, D - .08, .03), M("ice"), m, bev=.01)
        q_ = np.random.default_rng(seed + 60)
        lat, lon = np.linspace(-math.pi / 2, math.pi / 2, 6), np.linspace(0, 2 * math.pi, 9)
        def lump(a, b, h, k):                                 # a lump of tube ice half melted: six faces and no edge left on them
            e = lambda v, p: np.sign(v) * np.abs(v) ** p
            C, S_, U, V_ = np.cos(lat)[:, None], np.sin(lat)[:, None], np.cos(lon)[None], np.sin(lon)[None]
            f = 1 + q_.uniform(-.16, .16, (6, 9)); f[:, -1] = f[:, 0]; f[0], f[-1] = f[0, 0], f[-1, 0]
            sx, sy, sz = k * q_.uniform(.8, 1.25), k * q_.uniform(.7, 1.0), k * q_.uniform(.55, .85)
            P = np.stack([sx * f * e(C, .62) * e(U, .62), sy * f * e(C, .62) * e(V_, .62), sz * f * e(S_, .62) * np.ones_like(U)], -1)
            g.grid(P, M("ice"), M=m @ T(a, b, h) @ Rz(q_.uniform(0, 360)) @ Rx(q_.uniform(-35, 35)), flip=True)
        wx, wy = L / 2 - .040, D / 2 - .040                   # inside of the walls: nothing in the box reaches over them
        for i in range(150):
            k = q_.uniform(.012, .024); a, b = q_.uniform(-1, 1) * (wx - k * 1.35), q_.uniform(-1, 1) * (wy - k * 1.35)
            lump(a, b, H * .895 + q_.uniform(0, .010) + .016 * max(abs(a) / wx, abs(b) / wy) ** 3, k)
        n1 = 5
        for i in range(n1 + 2):                               # whole fish, side by side on their flanks, two more thrown over them
            top_ = i >= n1
            yy = (-.31 + .62 * i / (n1 - 1)) * D if not top_ else (-.15 + .28 * (i - n1)) * D
            lf = L * r.uniform(.66, .72)
            turn = r.uniform(-4, 4) + (11 * (-1) ** i if top_ else 0)
            q = T((.055 if i % 5 != 3 else -.055) * lf + r.uniform(-.008, .008) * L, yy, H * .955 + (.004 if not top_ else .031)) @ Rz((180 if i % 5 == 3 else 0) + turn) @ Rx(r.uniform(-5, 5))
            mackerel(g, m @ q, lf, r.uniform(-.04, .04))
        for i in range(26):                                   # and a few lumps that have slid down between them
            k = q_.uniform(.010, .016); lump(q_.uniform(-1, 1) * (wx - k * 1.4), (-.232 + .155 * (i % 4)) * D + q_.uniform(-.006, .006), H * .955 + .010, k)
    if r.random() < .6 and lid:
        x_ = r.choice((-.2, .22)) * L                         # packing tape, pulled flat: round the box, and round the lid where it stands out
        g.box((x_, 0, H * .5), (.012, D + .004, H + .004), M("tape"), m, bev=.002); g.box((x_, 0, H * .90), (.012, D + .028, H * .20 + .005), M("tape"), m, bev=.002)
    if label:                                                 # one small stencil, the same on all four sides
        w, h = L * .42, L * .42 * .26 / .50
        for sy in (-1, 1):
            q = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
            g.add([(sy * -a if sy > 0 else a, sy * (D / 2 + .0018), H * .20 + b) for a, b in q], [(0, 1, 2, 3)], lm, [lu], M=m)
        w = min(D * .80, L * .42); h = w * .52
        for sx in (-1, 1):
            g.add([(sx * (L / 2 + .0018), sx * a, H * .20 + b) for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [(0, 1, 2, 3)], lm, [lu], M=m)


def bulb(g, x, y, z, top, mat="bulb"):
    q = math.sin(37 * x + 11 * y)                             # none of them hangs quite plumb, nor on a straight wire
    g.tube([(x, y, z + .105), (x + .003 * q, y + .002, z + .105 + (top - z - .105) * .4), (x + .010, y, top)], .0042, M("cable"), 6)
    filament_bulb(g, T(x, y, z) @ Rx(3.5 * q) @ Ry(2.5 * math.cos(29 * x + 7 * y)), mat)


def cart(g, L=2.35, D=.68, H=.92, seed=0, posts=(-1, 1), head=2.28):
    """Stainless hawker cart on castors: folded worktop with a drip lip, drawers over doors in dished panels, an open
    tray underneath for the gas. Local: centred on x, counter y -D/2..D/2, customers on +Y side."""
    st, al, bk = M("stainless"), M("alu"), M("steel_dark")
    z0 = .335
    g.box((0, 0, (z0 + H - .03) / 2), (L - .02, D - .02, H - .03 - z0), st, bev=.006)
    g.box((0, .01, H - .010), (L + .10, D + .14, .020), st, bev=.004)
    for sy in (-1, 1):                                        # hemmed edge of the worktop
        g.box((0, .01 + sy * (D / 2 + .068), H - .030), (L + .10, .006, .050), st, bev=.002); g.tube([(-L / 2 - .05, .01 + sy * (D / 2 + .068), H - .056), (L / 2 + .05, .01 + sy * (D / 2 + .068), H - .056)], .006, st, 8)
    for sx in (-1, 1):
        g.box((sx * (L / 2 + .048), .01, H - .030), (.006, D + .14, .050), st, bev=.002)
        g.tube([(sx * (L / 2 + .02), -D * .30, H - .13), (sx * (L / 2 + .085), -D * .30, H - .10), (sx * (L / 2 + .085), D * .30, H - .10), (sx * (L / 2 + .02), D * .30, H - .13)], .012, al, 10)      # push bar
        g.box((sx * (L / 2 - .006), 0, (z0 + H) / 2 - .06), (.006, D - .10, H - z0 - .20), st, bev=.002)
        for sy in (-1, 1):                                    # corner angle, leg, castor
            x, y = sx * (L / 2 - .035), sy * (D / 2 - .035)
            g.box((x, y, (H + .16) / 2), (.045, .045, H - .20), al, bev=.003)
            g.lathe([(.03, .022), (.066, .022), (.075, .012), (.075, -.012), (.066, -.022), (.03, -.022)], M("tyre"), 24, T(x, y, .076) @ Rx(90)); g.lathe([(.032, .024), (.030, .027), (.0001, .028)], al, 16, T(x, y, .076) @ Rx(90 * -sy))
            for q in (-.030, .030):
                g.box((x, y + q, .105), (.040, .004, .10), bk)
            g.box((x, y, .155), (.07, .07, .008), bk)
            if sy < 0 and sx in posts:
                g.cyl((sx * (L / 2 - .02), sy * (D / 2 - .02), H), (sx * (L / 2 - .02), sy * (D / 2 - .02), head), .013, al, 8)
    g.box((0, 0, .185), (L - .06, D - .06, .016), al, bev=.003)
    n = max(2, round(L / .58))
    for i in range(n):                                        # drawer over door in every bay, both long sides
        w = (L - .10) / n
        x = -L / 2 + .05 + w * (i + .5)
        for sy in (-1, 1):
            for za, zb in ((H - .19, H - .065), (z0 + .02, H - .205)):
                yy = sy * (D / 2 + .001)
                g.box((x, yy, (za + zb) / 2), (w - .016, .016, zb - za), st, bev=.004)
                g.tube([(x - w / 2 + .035, yy + sy * .009, za + .022), (x + w / 2 - .035, yy + sy * .009, za + .022), (x + w / 2 - .035, yy + sy * .009, zb - .022), (x - w / 2 + .035, yy + sy * .009, zb - .022)], .0032, st, 6, closed=True)
                g.box((x, yy + sy * .009, zb - .030), (.105, .010, .018), bk, bev=.003); g.box((x, yy + sy * .015, zb - .021), (.115, .010, .004), al, bev=.001)
                for q in (-1, 1):
                    g.lathe([(.005, 0), (.004, .002), (.0001, .0028)], al, 8, T(x + q * (w / 2 - .018), yy + sy * .008, za + .014) @ Rx(-90 * sy))
    for i, (x, c) in enumerate(((-L * .24, "bucket_red"), (L * .10, "steel_rust"))):      # gas bottles lying in the tray
        g.lathe([(.0001, -.20), (.07, -.19), (.095, -.15), (.095, .15), (.07, .19), (.022, .205), (.022, .24), (.0001, .245)], M(c), 24, T(x, .05, .262) @ Ry(90) @ S(.68))
    r = random.Random(seed)                                   # condiments grouped at the far end of the counter
    for i in range(7):
        x, y = L / 2 - .12 - .085 * (i % 4), -D / 2 + .10 + .10 * (i // 4)
        if i % 3:
            g.lathe([(.0001, 0), (.034, 0), (.034, .11), (.013, .15), (.013, .175), (.0001, .175)], M(r.choice(("curry", "bucket_red", "food_white"))), 14, T(x, y, H))
        else:
            g.box((x, y, H + .06), (.07, .07, .12), M(r.choice(("cardboard", "stainless"))), bev=.006)


def steamers(g, x, y, z, r, n, drum=True):
    """Stack of split-bamboo dim sum baskets under a woven lid; with `drum` it stands on its own water pan and burner."""
    m, rim = M("steamer"), M("steamer_rim")
    if drum:
        g.lathe([(.0001, 0), (r + .012, 0), (r + .012, .02), (r + .004, .03), (r + .004, .37), (r + .014, .38), (r + .014, .40), (r + .004, .41), (r + .004, .76), (r + .014, .77), (r + .014, z - .13)], M("steel_rust"), 36, T(x, y, 0))
        g.lathe([(r + .020, z - .13), (r + .024, z - .02), (r + .030, z - .012), (.0001, z - .012)], M("stainless"), 40, T(x, y, 0))
    for i in range(n):
        q, zz = r * (1 - .012 * ((i * 7) % 3)), z - .012 + i * .072
        dx, dy = .006 * math.sin(i * 2.3), .006 * math.cos(i * 3.1)
        g.lathe([(q - .012, 0), (q, .001), (q, .066), (q - .010, .067), (q - .012, .03)], m, 44, T(x + dx, y + dy, zz))
        for h in (.0105, .0555):
            g.lathe([(q - .001, h - .0095), (q + .0045, h - .0075), (q + .0045, h + .0075), (q - .001, h + .0095)], rim, 44, T(x + dx, y + dy, zz))
        for a in range(5):                                    # cane lashings
            t = a * 1.2566 + i
            g.box((q + .004, 0, .033), (.004, .012, .058), rim, T(x + dx, y + dy, zz) @ Rz(math.degrees(t)))
    zt = z - .012 + n * .072
    g.lathe([(r + .006, 0), (r + .006, .020), (r * .80, .040), (r * .40, .053), (.0001, .056)], m, 44, T(x, y, zt)); g.lathe([(r + .001, 0), (r + .010, .002), (r + .010, .018), (r + .001, .020)], rim, 44, T(x, y, zt))
    for a in range(12):                                       # radial splits of the lid
        g.tube([(r * .98, 0, .024), (r * .80, 0, .0415), (r * .40, 0, .0545), (.02, 0, .0575)], .0022, rim, 4, M=T(x, y, zt) @ Rz(a * 30))
    g.box((0, 0, .062), (.075, .016, .014), rim, T(x, y, zt) @ Rz(24), bev=.003)


def skewers(g, x, y, H, seed):
    """Three tins that were never a set, bamboo sticks of every length in them, a few already threaded with fish balls."""
    st, r = M("stainless"), random.Random(seed)
    for q, (rr, hh, mt) in enumerate(((.044, .105, st), (.037, .128, M("steel_rust")), (.049, .088, M("enamel_cream")))):
        cx, cy = x + (q - 1) * .098, y + (.010, -.012, .004)[q]
        g.lathe([(.0001, 0), (rr, 0), (rr * 1.01, hh * .5), (rr, hh), (rr + .0022, hh + .0015), (rr - .002, hh), (rr - .002, .01)], mt, 20, T(cx, cy, H) @ Rx(r.uniform(-1.5, 1.5)))
        for a in range((8, 6, 11)[q]):
            t, l, w = r.uniform(0, 6.283), r.uniform(.165, .285), r.uniform(.55, .97)
            f0, f1 = Vector((cx + .30 * rr * math.cos(t + 2), cy + .30 * rr * math.sin(t + 2), H + .012)), Vector((cx + (rr * w + .035 * (l - .15)) * math.cos(t), cy + (rr * w + .035 * (l - .15)) * math.sin(t), H + hh))
            d = (f1 - f0).normalized()
            g.cyl(f0, f0 + d * l, .0019, M("bamboo"), 5)
            if (a + q) % 4 == 1:                              # three balls to a stick, pushed on any old how
                k = r.uniform(.0125, .0160)
                for n in range(2 + (a + q) % 3 % 2):
                    e = f0 + d * (l - .012 - n * k * 1.75)
                    g.lathe([(k * math.sin(v) + .0001, k * math.cos(v) * r.uniform(.90, 1.04)) for v in np.linspace(0, math.pi, 8)], M("fishball"), 12, T(*e))


def egg_waffle(g, m, nx, nz, seed, curl=.0):
    """One sheet of egg waffle as it comes out of the irons: hollow bubbles packed like a honeycomb, every row set into the gaps of the one before, blown up as the batter happened to run, so no two are as round or as high. A crisp thin web joins
    them and the sheet ends where its last bubbles do, in scallops. Some have burst, some never filled. Lifted out hot it has bent: about Z by `curl` (1/m), and its upper half has flopped over a little. Local XZ, bubbles towards -Y."""
    r = np.random.default_rng(seed)
    pc, sub = .0318, 13
    W_, H_ = nx * pc, nz * pc
    rows = int(H_ / (pc * .866) + .30); dz = (H_ - pc - .0052) / max(rows - 1, 1)
    B = []
    for j in range(rows):
        for i in range(nx - j % 2):
            if (j in (0, rows - 1)) and i in (0, nx - j % 2 - 1) and r.random() < .45:      # a corner stays in the iron
                continue
            B.append(((i + .5 + .5 * (j % 2)) * pc, pc / 2 + .0052 + j * dz))
    B = np.array(B); p = r.uniform(0, 6.28, 4)
    B = B + np.stack([.0021 * np.sin(31 * B[:, 1] + p[0]) + .0012 * np.sin(57 * B[:, 0] + p[1]), .0017 * np.sin(36 * B[:, 0] + p[2])], 1) + r.uniform(-.0011, .0011, B.shape)
    n_ = len(B); rad = np.clip(r.normal(.0151, .0011, n_), .0122, .0172); puff = np.clip(r.normal(1.20, .17, n_), .78, 1.55)
    flat, burst = r.random(n_) < .07, r.random(n_) < .06
    lop, way, off = r.uniform(.0, .15, n_), r.uniform(0, math.pi, n_), r.uniform(-.28, .28, (n_, 2))      # longer one way than the other, and its crown to one side
    n, k = nx * sub + 1, int(nz * sub) + 1
    X, Z = np.meshgrid(np.linspace(0, W_, n), np.linspace(0, H_, k), indexing="ij")
    H = .0011 + .0004 * np.sin(210 * X + p[3]) * np.sin(190 * Z) + .0003 * np.sin(430 * X + 260 * Z); on = np.zeros_like(X)
    for (x0, z0), rr, h, fl, bu, l, a, (ox, oz) in zip(B, rad, puff, flat, burst, lop, way, off):
        x, z = X - x0, Z - z0; u, v = (x * math.cos(a) + z * math.sin(a)) / (1 + l), (-x * math.sin(a) + z * math.cos(a)) / (1 - .6 * l)
        d = np.hypot(u, v) / rr; on += np.exp(-(np.hypot(x, z) / (.62 * pc)) ** 2)
        q = np.sqrt(np.clip(1 - d ** 2.5, 0, 1)) * (1 + .13 * (ox * x + oz * z) / rr) * (1 + .030 * np.sin(5 * np.arctan2(v, u) + 9 * d + 7 * l) * d)
        if bu:
            q = q * (1 - .72 * np.exp(-(np.hypot(u - .25 * rr, v) / (.50 * rr)) ** 4))
        H = np.maximum(H, (.26 if fl else 1.0) * rr * h * q)
    brim = .60 + .11 * np.sin(95 * X + seed) * np.sin(83 * Z + 2 * seed) + .05 * np.sin(260 * (X + Z) + p[1])      # round its edge the web has run a little way out, or torn
    f = on - brim; keep = (f[1:, 1:] + f[:-1, :-1] + f[1:, :-1] + f[:-1, 1:] > 0) & (Z[:-1, :-1] > .0044)
    at = np.pad(keep, 1).astype(int); at = at[1:, 1:] + at[:-1, :-1] + at[1:, :-1] + at[:-1, 1:]; fx, fz = np.gradient(f, pc / sub)
    step = np.where((at > 0) & (at < 4) & (Z > .006), -f / np.maximum(fx ** 2 + fz ** 2, 1.0), 0); X, Z = X + np.clip(step * fx, -.0022, .0022), Z + np.clip(step * fz, -.0022, .0022)      # and what is left follows that line, not the grid
    t = np.clip((Z / H_ - .42) / .58, 0, 1); flop = (-1 if seed % 2 else 1) * .0085 * min(1.0, curl) * t * t * (1 + .35 * np.sin(2 * math.pi * X / W_ + p[0])) + .0042 * min(1.0, curl) * np.abs(2 * X / W_ - 1) ** 3      # and its two long edges have turned up, away from the iron
    a = (X - W_ / 2) * curl
    R = 1 / curl if curl else 0
    place_ = lambda h: np.stack([(R + h) * np.sin(a), (R + h) * np.cos(a) - R, Z], -1) @ np.diag((1, -1, 1)) + np.stack([0 * X, flop, 0 * X], -1) if curl else np.stack([X - W_ / 2, -h, Z], -1)
    g.grid(place_(H), M("waffle"), M=m, mask=keep); g.grid(place_(-H * .30), M("waffle"), M=m, mask=keep, flip=True)


def waffle_rack(g, m, lean=22):
    """Open wire rack of golden egg waffles, a third smaller than the pans beside it. It stands on the steel at m with its face (local -Y) to the customers and leans back from them by `lean` degrees.
    One whole sheet is in full view; a second stands clear behind it and shows over what is left of a third. Each has its own wire to stand on: none touches another."""
    al, f = M("alu"), m @ T(0, 0, .029) @ Rx(-lean)
    hw, hd, a = .1365, .046, math.radians(lean)
    foot_ = lambda y: (.0001 - .029 + (y + .0039) * math.sin(a)) / math.cos(a)      # where a leg meets the steel: the front pair is the longer
    for x in (-hw, hw):                                       # two hoops and rails: nothing solid behind the food
        g.tube([(x, hd, foot_(hd)), (x, hd, .273), (x, -hd, .273), (x, -hd, foot_(-hd))], .0039, al, 8, M=f)
    for y, z in ((-hd, -.0078), (hd, -.0078), (hd, .122), (-hd, .260), (hd, .260), (-.020, -.0078), (.014, -.0078)):
        g.cyl((-hw, y, z), (hw, y, z), .0029, al, 8, M=f)
    egg_waffle(g, f @ T(-.047, -.0205, -.009) @ Ry(-1.2) @ Rx(-2), 5, 7, 3, 1.2)
    egg_waffle(g, f @ T(.066, .0150, -.0065) @ Ry(1.6) @ Rx(-3), 4, 6, 8, 1.8)
    egg_waffle(g, f @ T(.086, -.0205, -.0065) @ Ry(-1.8) @ Rx(-3), 3, 4, 15, 2.2)
    for q in (-.105, .012, .094):                             # bulldog clips waiting on the top rail
        g.box((q, -hd, .262), (.017, .011, .013), M("steel_dark"), f, bev=.002)


def sizzler(g, m, seed):
    """Cast-iron sizzling plate on its scorched board: strips of char siu and squid balls spitting in their own sauce."""
    r, ir = random.Random(seed), M("cast_iron")
    oval = lambda k, z: [(k * .118 * math.cos(a), k * .074 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 37)]
    g.box((0, 0, .008), (.285, .172, .016), M("wood_dark"), m, bev=.006)
    g.grid(np.array([oval(.84, .016), oval(.90, .020), oval(1.05, .036), oval(1.09, .038), oval(1.08, .034), oval(.98, .026), oval(.02, .0255)]), ir, M=m)
    for s_ in (-1, 1):
        g.box((s_ * .136, 0, .0345), (.040, .036, .006), ir, m, bev=.0025)
    g.grid(np.array([oval(.90, .0282), oval(.60, .0292), oval(.02, .0296)]), M("curry"), M=m)      # the glaze it swims in
    for i in range(13):
        a, q = r.uniform(0, 6.283), .82 * math.sqrt(r.random())
        x, y = q * .092 * math.cos(a), q * .056 * math.sin(a)
        if i % 3:
            t = m @ T(x, y, .034 + .004 * (i % 2)) @ Rz(r.uniform(-60, 60)) @ Rx(r.uniform(-14, 14))
            g.grid([[(u * .026, .0085 * math.cos(b) * (1 - .35 * u * u), .0055 * math.sin(b) + .003 * math.sin(3 * u + i)) for b in np.linspace(0, 2 * math.pi, 9)] for u in np.linspace(-1, 1, 7)], M("charsiu"), M=t)
        else:
            k = r.uniform(.011, .015)
            g.lathe([(k * math.sin(v) + .0001, k * math.cos(v)) for v in np.linspace(0, math.pi, 8)], M("fishball"), 12, m @ T(x, y, .030 + k))


def bowl(g, x, y, z, r, mat, fill=None, tilt=0):
    """A bowl of whatever set was left, `fill`: what stands in it."""
    m = T(x, y, z) @ Rx(tilt)
    g.lathe([(.0001, .004), (r * .48, .004), (r * .50, 0), (r * .55, 0), (r * .62, r * .10), (r * .90, r * .42), (r, r * .72), (r * 1.02, r * .75), (r * .97, r * .74), (r * .85, r * .44), (r * .50, r * .14), (.0001, r * .12)], M(mat), 26, m)
    if fill:
        g.lathe([(r * .86, r * .47), (r * .40, r * .50), (.0001, r * .51)], M(fill), 22, m)


def pans(g, seed, mir=1, near=False):
    """Counter dressing. `near` puts the food at the kerb end, open to the approaching walker."""
    H = .925
    if near:
        waffle_rack(g, T(-.93, -.02, H - .005) @ Rz(238))      # faces whoever comes along the kerb: Shot 05 and Shot 06 both look into it
        pot(g, -.56, .15, H, .165, .080, "siumai", seed + 1)
        pot(g, -.10, .10, H, .235, .110, "ball", seed, 130, 1.5)
        pot(g, -.42, -.20, H, .120, .120, "lid", seed + 2)
        pot(g, .36, -.06, H, .200, .185, "lid", seed + 3)
        pot(g, .62, .20, H, .120, .080, "ball", seed + 4, 36, .8)
        skewers(g, .28, .27, H, seed)
        sizzler(g, T(-.735, .262, H) @ Rz(17), 5)             # what is ordered now, in front; nothing on this counter was bought together
        g.box((-.745, -.225, H + .004), (.215, .145, .008), M("alu"), T(-.745, -.225, 0) @ Rz(-9) @ T(.745, .225, 0), bev=.003)
        for i in range(9):
            t = T(-.745, -.225, 0) @ Rz(-9) @ T(-.070 + .0175 * i + .004 * math.sin(5 * i), .012 * math.sin(3 * i), H + .016 + .003 * math.cos(4 * i)) @ Rz(78 + 9 * math.sin(7 * i)) @ Rx(12)
            g.grid([[(u * .046, .0095 * math.cos(b), .0062 * math.sin(b) + .002 * math.sin(4 * u + i)) for b in np.linspace(0, 2 * math.pi, 9)] for u in np.linspace(-1, 1, 6)], M("charsiu" if i % 4 else "roast"), M=t)
        for i, (r_, mt) in enumerate(((.056, "porcelain_c"), (.053, "food_white"), (.055, "enamel_cream"), (.050, "porcelain_c"))):      # clean bowls, one inside the other, each a different one
            bowl(g, -.345 + .002 * math.sin(3 * i), .292 + .002 * math.cos(5 * i), H + .0125 * i, r_, mt, tilt=2.0 * math.sin(2 * i + 1))
        bowl(g, .118, .292, H, .042, "porcelain_c", "curry"); bowl(g, .452, .300, H, .033, "food_white", "bucket_red"); bowl(g, .800, .270, H, .046, "enamel_cream", "curry")
        g.lathe([(.0001, 0), (.062, 0), (.078, .010), (.080, .012), (.062, .004), (.0001, .003)], M("stainless"), 28, T(.800, .270, H - .001))      # saucer under the last one
        return
    pot(g, -.78 * mir, .10, H, .225, .105, "ball", seed, 120, 1.4)
    pot(g, -.36 * mir, .16, H, .165, .075, "siumai", seed + 1)
    pot(g, -.28 * mir, -.16, H, .150, .150, "lid", seed + 2)
    pot(g, .08 * mir, -.10, H, .200, .185, "lid", seed + 3)
    pot(g, .16 * mir, .20, H, .120, .080, "ball", seed + 4, 36, .8)
    skewers(g, -.02 * mir, .28, H, seed)
    waffle_rack(g, T(.72 * mir, .10, H - .005) @ Rz(180 + 16 * mir), 24)


def back_wall(coll):
    """The wall behind the near hawker: two weathered corrugated sheets on angle iron, a ledge of tins and bottles, ladles and strainers on a rail.
    Nothing stands more than 17 cm off the wall. Shot 06 looks past him at the first sheet, Shot 05 at the second."""
    g, r, y0 = Geo(), random.Random(23), W.WALL_N
    st, al = M("stainless"), M("alu")
    for xa, xb, za, m, ph in ((3.62, 5.28, .32, "shutter", .0), (5.31, 6.92, 1.18, "pipe_grey", 1.3)):      # the second hangs clear above the meter box and the cartons
        xs, zs = np.linspace(xa, xb, int((xb - xa) / .0095) + 1), np.linspace(za, 1.92, 12)
        g.grid([[(x, y0 + .040 + .008 * math.sin(x * 82.7 + ph) + .004 * math.sin(x * 7 + 3 * z + ph) * math.sin(5 * z + 1), z) for z in zs] for x in xs], M(m), flip=True)
        for z in (za + .03, 1.90):
            g.box(((xa + xb) / 2, y0 + .066, z), (xb - xa + .02, .026, .034), M("steel_dark"), bev=.004)
        g.box(((xa + xb) / 2, y0 + .085, 1.330), (xb - xa - .06, .150, .014), M("steel_dark"), bev=.003)
        x = xa + .09
        while x < xb - .10:                                   # sauces, tins, stacked bowls
            q, h = r.random(), r.uniform(.09, .15)
            if x > 6.7:                                       # the last bottle stood exactly on the line of the cook's shoulder in Shot 05, as if it leant on him: that place is empty, whoever had it put it down on the counter
                r.choice(range(4))
            elif q < .45:
                g.lathe([(.0001, 0), (.032, 0), (.032, h), (.012, h + .035), (.012, h + .06), (.0001, h + .06)], M(r.choice(("curry", "bucket_red", "food_white", "black_plastic"))), 14, T(x, y0 + .095, 1.337))
            elif q < .75:
                g.lathe([(.0001, 0), (.042, 0), (.042, h), (.044, h + .004), (.040, h + .008), (.0001, h + .008)], st if q < .60 else M("steel_rust"), 18, T(x, y0 + .095, 1.337))
            else:
                for i in range(5):
                    g.lathe([(.022, 0), (.040, .020), (.052, .034), (.050, .035), (.036, .022), (.0001, .006)], M("food_white"), 18, T(x, y0 + .098, 1.337 + .011 * i))
            x += r.uniform(.10, .19)
    for xa, xb in ((3.70, 5.20), (5.38, 6.86)):
        g.cyl((xa, y0 + .095, 1.80), (xb, y0 + .095, 1.80), .006, al, 8)
        for x in (xa + .03, xb - .03):
            g.cyl((x, y0 + .060, 1.80), (x, y0 + .095, 1.80), .005, al, 6)
        x, i = xa + .10, 0
        while x < xb - .08:                                   # ladle, strainer, slice, cleaver
            m, l = T(x, y0 + .105, 1.795) @ Ry(r.uniform(-4, 4)), r.uniform(.22, .30)
            if i % 4 < 3:
                g.tube([(0, -.008, .012), (0, .003, .010), (0, .003, -.02), (0, 0, -l)], .0042, st if i % 2 else al, 6, M=m)
            if i % 4 == 0:
                g.lathe([(.0001, -.022), (.026, -.016), (.040, .002), (.043, .014), (.041, .014), (.036, .002), (.0001, -.018)], st, 18, m @ T(0, .006, -l - .012) @ Rx(-62))
            elif i % 4 == 1:
                g.tube([(.055 * math.cos(a), 0, .055 * math.sin(a) - l - .050) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .0032, st, 6, closed=True, M=m)
                for k in range(-3, 4):
                    c = math.sqrt(.053 ** 2 - (.0145 * k) ** 2)
                    g.cyl((.0145 * k, .001, -l - .050 - c), (.0145 * k, .001, -l - .050 + c), .0011, st, 4, M=m); g.cyl((-c, -.001, .0145 * k - l - .050), (c, -.001, .0145 * k - l - .050), .0011, st, 4, M=m)
            elif i % 4 == 2:
                g.box((0, 0, -l - .045), (.078, .003, .105), st, m, bev=.001)
            else:
                g.cyl((0, .004, .0), (0, .004, -.115), .012, M("wood_dark"), 10, M=m); g.box((.022, .004, -.205), (.088, .0035, .185), st, m, bev=.001)
            x += r.uniform(.13, .19); i += 1
    g.obj("STALL_near_back", coll)


def near_stall(coll, parts):
    cx, cy = W.CART_N
    Y1 = cy + 1.08                                            # eave line over the customers
    g = Geo(); g.M = T(cx, cy, 0)
    cart(g, seed=4, posts=(1,)); pans(g, 10, near=True)
    steamers(g, 4.62 - cx, 1.78 - cy, .925 + .012, .150, 3, False)      # dim sum at the far end, clear of the hawker
    g.obj("STALL_near_cart", coll)
    g = Geo()
    al = M("alu")
    xa, xb, yb, yf, zp, rp = cx - 1.20, cx + 1.69, W.WALL_N + .40, Y1 - .065, 2.268, .014      # the frame: a hand's thickness inside the hem and under it, so that the canvas lies on it and hides it from the street
    hip, top = (cx - .282, Y1 - .992, 2.606), (cx + .775, Y1 - .992, 2.606)      # the ridge pole, no longer than the flat of the roof over it
    poles = [((xa, yb, zp), (xa, yf, zp), rp), ((xb, yb, zp), (xb, yf, zp), rp), ((xa, yf, zp), (xb, yf, zp), rp), (hip, top, .014), ((xa, yf, zp), hip, .012)]
    roof = tarp(g, cx - 1.26, cx + 1.75, W.WALL_N + .34, Y1, 2.32, 2.64, .92, "tarp_green", .30, 3, .13, rails=poles)
    for y in (yb, yf):                                        # two posts at the far end, held off the wall: the lamp over the #408 plate hangs in the gap. The near end is guyed to the wall and the kerb: counter and menu stay open
        g.cyl((xb, y, 0), (xb, y, zp), .016, al, 8)
    sheet = canvas(roof)
    for a, b, r_ in poles:
        g.cyl(a, b, r_, al, 10)
    for x in (xa, xb):                                        # elbows at the two front corners: no pole ends in the open
        g.lathe([(.0001, -.016), (.012, -.011), (.0155, 0), (.012, .011), (.0001, .016)], al, 12, T(x, yf, zp))
    g.obj("STALL_near_tarp", coll)
    g = Geo()                                                 # three bare filament bulbs along the open eave, two over the hob
    for x, y, z in ((1.97, 3.05, 2.12), (1.98, 2.74, 2.10), (2.02, 2.64, 2.12)):      # close under the eave, all of them left of the menu board from both cameras
        bulb(g, x, y, z, ceiling(sheet, x, y, 2.32), "bulb_eave")
    for x, y, z in ((cx + .15, cy + .1, 1.98), (cx + .95, cy + .1, 1.96)):
        bulb(g, x, y, z, ceiling(sheet, x, y, 2.32))
    bulb(g, -.28, 1.69, 4.88, 5.36)                           # naked bulb on the end of the balcony batten (L_kerb_bulb)
    for x, k in ((-3.0, 1.0), (-1.05, .8), (1.7, 1.0)):       # opal-bottomed fittings on a catenary across the pavement, above every frame line
        g.box((x, 4.05, 4.87), (.62, 1.9 * k, .07), M("enamel_cream"), bev=.010)
        g.quad((x - .28, 4.05 - .90 * k, 4.832), (x - .28, 4.05 + .90 * k, 4.832), (x + .28, 4.05 + .90 * k, 4.832), (x + .28, 4.05 - .90 * k, 4.832), M("lamp_diffuser"))
        if x > 1:                                             # this one has kept its louvre: black blades across it. Without them it lay, cut to grey rags by the rain, in the side window of the cab across the road, exactly over the driver's hair (f1060); on the pavement below nothing changes
            for q in np.linspace(-.88, .88, 19) * k:
                g.box((x, 4.05 + q, 4.776), (.60, .003, .108), M("steel_dark"))
            for sx in (-1, 1):
                g.box((x + sx * .302, 4.05, 4.776), (.004, 1.80 * k, .112), M("steel_dark"))
        g.cyl((x, 4.05 - .8 * k, 4.88), (x, 4.05 - .8 * k, 5.32), .004, M("cable"), 5); g.cyl((x, 4.05 + .8 * k, 4.88), (x, 4.05 + .8 * k, 5.32), .004, M("cable"), 5)
    for y in (3.35, 4.75):
        g.tube([(-7.0, y, 5.46), (-3.0, y, 5.32), (1.7, y, 5.32), (6.0, y, 5.46)], .005, M("cable"), 5)
    g.obj("STALL_near_bulbs", coll)
    me = parts.get("menu", lambda: sign("menu", .03, casing="wood_dark", back=False).mesh("sign_menu", 35))
    o = place(me, "SIGN_menu_near", coll, (2.30, 2.13, 2.00), 166); o.matrix_world = o.matrix_world @ Rz(-1.5) @ Rx(1.8) @ S(.52)      # one of its wires has stretched
    g = Geo()
    top_ = o.matrix_world @ Vector((0, .212 / .52, 0))
    ax_ = (o.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    for sx in (-.26, .26):                                    # hung from eyelets in the canvas: one end on wire, twisted off at the eye, the other on a doubled length of red string
        a, b = top_ + ax_ * sx * .9, Vector((2.32, 2.13 + sx * .84, 2.44))
        up = sheet.ray_cast(a, (b - a).normalized(), (b - a).length)
        if up[0]:                                             # the same line as ever, but it ends where it is tied: under the roof, not over it
            b = up[0] - (b - a).normalized() * .004
            g.lathe([(.0045, -.0016), (.0100, -.0016), (.0105, 0), (.0100, .0016), (.0045, .0016), (.0045, -.0016)], al, 14, Matrix.Translation(b) @ up[1].to_track_quat("Z", "Y").to_matrix().to_4x4())
        a.z -= .010
        g.lathe([(.0075, -.002), (.0085, 0), (.0075, .002), (.0045, .002), (.0045, -.002), (.0075, -.002)], M("steel_rust"), 12, T(*a) @ Rx(90))
        if sx < 0:
            g.tube([a, a.lerp(b, .5) + Vector((.003, .002, 0)), b], .0018, al, 5); g.tube([a + Vector((.0042 * math.cos(t), .0042 * math.sin(t), .010 + .0024 * t)) for t in np.linspace(0, 12, 26)], .0011, al, 4)
        else:
            for q in (-.0035, .0035):
                g.tube([a, a.lerp(b, .5) + Vector((q, -q, 0)), b], .0016, M("taxi_red"), 5)
            g.lathe([(.0001, -.006), (.0055, -.003), (.0060, .002), (.0001, .007)], M("taxi_red"), 8, T(*(a + Vector((0, 0, .016)))))
    # foam boxes and crates by the steps: right foreground of Shot 05, centre of Shot 06
    crate(g, 1.77, 2.36, 0, .56, .37, .30, "crate_green", 88); crate(g, 1.77, 1.74, 0, .56, .37, .30, "crate_red", 91)      # tonight's catch at the end of the counter: it stands there from the first frame
    foam(g, 1.74, 2.34, .305, .66, .44, .33, 94, "seafood_box", seed=1)
    foam(g, 1.76, 1.73, .305, .60, .40, .30, 88, "lobster_box", seed=2)
    foam(g, 1.75, 2.32, .640, .58, .40, .27, 86, "lobster_box", seed=7)
    crate(g, 1.94, 1.16, 0, .58, .40, .28, "crate_blue", 74)
    foam(g, 1.94, 1.16, .285, .66, .46, .24, 72, "seafood_box", lid=False, seed=4, tilt=16, bed=-.0055)      # open catch on its crate, tipped to the walker
    foam(g, 2.44, .78, 0, .56, .40, .32, 4, "lobster_box", seed=5); foam(g, 2.46, .78, .325, .54, .40, .30, -5, "seafood_box", seed=6)
    crate(g, 2.62, 1.24, 0, .52, .36, .28, "crate_green", 5); crate(g, 2.62, 1.24, .29, .52, .36, .28, "crate_red", -4); foam(g, 2.62, 1.24, .58, .54, .38, .28, 3, "lobster_box", seed=8)
    g.lathe([(.0001, .0), (.13, 0), (.155, .30), (.165, .30), (.165, .31), (.148, .31), (.125, .02)], M("bucket_red"), 26, T(4.72, 2.62, 0))
    g.obj("STALL_near_boxes", coll)


TUB = (-5.16, 11.16)                                           # the washing-up tub in front of the far cart


def tub(g, x, y, z, turn):
    """A red plastic washing-up tub: a flared wall with two hoops pressed into it, a rolled rim one sees all round, two lugs to carry it by, and grey water with a bowl in it."""
    rd, m = M("bucket_red"), T(x, y, z) @ Rz(turn)
    g.lathe([(.0001, .006), (.128, .006), (.132, 0), (.140, .004), (.1475, .070), (.1515, .074), (.1525, .084), (.1495, .088), (.1580, .165), (.1620, .169), (.1630, .179), (.1600, .183), (.1665, .238), (.1770, .240), (.1800, .246), (.1775, .252), (.1690, .253), (.1610, .246), (.1520, .150), (.1400, .020), (.0001, .014)], rd, 48, m)
    g.lathe([(.1590, .196), (.0001, .196)], M("water"), 40, m)
    g.lathe([(.0001, .150), (.030, .150), (.056, .176), (.064, .206), (.061, .206), (.052, .178), (.0001, .158)], M("food_white"), 26, m @ T(.052, -.030, 0) @ Rx(9))
    for s_ in (1, -1):
        g.tube([(s_ * .170, -.052, .240), (s_ * .198, -.040, .239), (s_ * .206, 0, .238), (s_ * .198, .040, .239), (s_ * .170, .052, .240)], .0075, rd, 8, M=m)


def far_stall(coll, parts):
    cx, cy = W.CART_F
    L = T(cx, cy, 0) @ Rz(180)
    g = Geo(); g.M = L
    cart(g, seed=9); pans(g, 30, -1)
    steamers(g, -.08, -.10, .925 + .185 + .055, .150, 3, False)
    sheet = canvas(tarp(g, -1.95, 1.75, -.95, .92, 2.25, 2.50, .80, "tarp_green", .30, 8, .10))
    for x in (-1.90, 1.70):
        for y in (-.9, .88):
            if x > 0 or y < 0:                                # queue corner is guyed, not posted
                g.cyl((x, y, 0), (x, y, 2.2), .016, M("alu"), 8)
    for x, y, z in ((-1.2, .42, 2.0), (-.45, .50, 1.97), (.35, .45, 2.0), (1.15, .42, 1.96)):
        bulb(g, x, y, z, ceiling(sheet, x, y, 2.32))
    g.obj("STALL_far", coll)
    me = parts.c["menu"]
    o = place(me, "SIGN_menu_far", coll, (cx - 1.30, cy - .72, 1.72), -88); o.matrix_world = o.matrix_world @ S(.86)
    g = Geo()
    x0 = cx + 2.12
    foam(g, x0, cy - 0.20, 0, .60, .42, .34, 4, "lobster_box", seed=21); foam(g, x0 + .02, cy - 0.20, .345, .58, .42, .32, -3, "seafood_box", seed=22); foam(g, x0 - .01, cy - 0.20, .67, .54, .40, .27, 2, "lobster_box", seed=23)
    foam(g, cx - 1.75, cy - 0.27, 0, .60, .42, .33, -6, "seafood_box", seed=24); foam(g, cx - 1.73, cy - 0.27, .335, .60, .42, .31, 3, "seafood_box", seed=25)
    foam(g, cx - 1.15, cy - 0.33, 0, .56, .40, .30, 6, None, seed=26)
    tub(g, TUB[0], TUB[1], 0, 24)                             # in the open between two customers, whichever of the two shots across the road one looks from
    crate(g, x0 + .75, cy - 0.05, 0, .52, .36, .28, "crate_blue", 5); crate(g, x0 + .75, cy - 0.05, .29, .52, .36, .28, "crate_green", -5)
    g.obj("STALL_far_boxes", coll)


def chestnut(coll, parts):
    cx, cy = 11.6, 2.22
    g = Geo(); g.M = T(cx, cy, 0)
    cart(g, 1.5, .62, .90, 14, head=2.10)
    g.lathe([(.0001, 0), (.26, .03), (.34, .14), (.35, .15), (.33, .14), (.25, .06)], M("steel_dark"), 28, T(-.35, .02, .92))
    r = random.Random(6)
    for i in range(120):
        a, q = r.uniform(0, 6.283), .29 * math.sqrt(r.random())
        g.lathe([(.0001, .016), (.016, .006), (.0001, -.012)], M("waffle" if i % 3 else "fishball"), 7, T(-.35 + q * math.cos(a), .02 + q * math.sin(a), 1.04 + .06 * (1 - (q / .3) ** 2)))
    pot(g, .30, .05, .92, .18, .08, "ball", 44, 50)
    sheet = canvas(tarp(g, -1.05, 1.0, -.95, .85, 2.10, 2.45, .55, "tarp_green", .30, 15, .12))
    for x in (-.98, .95):
        g.cyl((x, .80, 0), (x, .80, 2.03), .014, M("alu"), 8)
    for x in (-.55, .1, .6):
        bulb(g, x, .35, 1.92, ceiling(sheet, x, .35, 2.3))
    g.obj("STALL_chestnut", coll)
    o = place(parts.get("cn", lambda: sign("chestnut", .10, double=True).mesh("sign_chestnut", 35)), "SIGN_chestnut", coll, (cx - 1.02, cy + .92, 2.78), 180); o.matrix_world = o.matrix_world @ S(.95)


def build(coll):
    COLL[0] = coll
    parts = Parts()
    near_stall(coll, parts); back_wall(coll); far_stall(coll, parts); chestnut(coll, parts)
