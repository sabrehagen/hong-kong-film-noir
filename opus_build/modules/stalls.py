"""Hawker stalls: stainless carts, sagging striped tarps, bulbs, pots, waffle
rack, menu boards, vendors' shelves, foam boxes and crates."""
import math, random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, inst
from core.kit import Parts, place, sign
from core.mats import M, printed
from core.props import _load
from modules.home import HM, flown

HM_INV = HM.inverted()

COLL = [None]


def tarp(g, x0, x1, y0, y1, ze, zr, rise, mat="tarp_green", pair=.30, seed=0, drop=.17):
    """Hipped tarp: open to +Y and both X ends, eave height ze, ridge height zr.
    Stripes run eave to ridge and wrap the hips."""
    r = random.Random(seed)
    outer = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    inner = [(x0 + rise, y0), (x0 + rise * 1.05, y1 - rise * 1.05), (x1 - rise * 1.05, y1 - rise * 1.05), (x1 - rise, y0)]
    seg = [math.dist(outer[i], outer[i + 1]) for i in range(3)]
    L = sum(seg)
    n, m = int(L / .035), 16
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
        for j in range(m + 1):
            f = j / m
            z = eave + (zr - eave) * f - .115 * math.sin(math.pi * f) + .016 * math.sin(s * 13 + f * 5 + ph) * math.sin(math.pi * f)
            row.append((o[0] + (q_[0] - o[0]) * f, o[1] + (q_[1] - o[1]) * f, z)); ur.append((s / pair, f))
        P.append(row); uv.append(ur)
    P = np.array(P)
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
                    px, py = i * .042 + lv * .02, j * .042
                    if math.hypot(px, py) < r * .86 - lv * .05:
                        k = .019
                        g.lathe([(.0001, 0), (k * .86, 0), (k * 1.04, .012), (k * 1.08, .022), (k * .98, .032), (k * .80, .0355), (k * .55, .034), (.0001, .036)], M("siumai"), 16, T(x + px, y + py, z + h * .74 + lv * .036))
                        g.lathe([(.0001, .0055), (.0045, .0035), (.0060, 0), (.0001, -.002)], M("charsiu"), 10, T(x + px, y + py, z + h * .74 + lv * .036 + .036))      # a dab of crab roe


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
    x1, zc = (.5 - .955) * L, L * .012
    for s in (1, -1):                                         # forked tail, first dorsal, pelvic fin
        P = [[(x1 - L * (.02 + .16 * u) + L * .030 * v * (1 - u), sp(1) + s * L * (.006 + .115 * u ** .9) - s * L * .050 * v * (1 - .3 * u), zc + L * .004 * math.sin(9 * v + 3 * u)) for v in np.linspace(0, 1, 5)] for u in np.linspace(0, 1, 7)]
        g.grid(P, fm, M=m, uv=[[(.99, .06)] * 5 for _ in range(7)]); g.grid(P, fm, M=m @ T(0, 0, -.0012), uv=[[(.99, .06)] * 5 for _ in range(7)], flip=True)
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


def foam(g, x, y, z, L, D, H, rz=0, label=None, lid=True, seed=0, tilt=0):
    """Expanded-polystyrene seafood box with proud lid, straps and stencil."""
    # tilt props the back edge up so the catch faces the customer (local +Y is the low side)
    m = T(x, y, z) @ Rz(rz) @ T(0, D / 2, 0) @ Rx(-tilt) @ T(0, -D / 2, 0)
    c = M("styrofoam")
    r = random.Random(seed)
    lm, lu = printed(label) if label else (None, None)
    if tilt:
        g.box((0, -D / 2 + .05, -math.tan(math.radians(tilt)) * D * .45), (L * .8, .08, .06), M("wood_dark"), m, bev=.006)
    g.box((0, 0, H * .42), (L, D, H * .84), c, m, bev=.014)
    if lid:
        g.box((0, 0, H * .90), (L + .024, D + .024, H * .20), c, m, bev=.016)
    else:
        for sx in (-1, 1):
            g.box((sx * (L / 2 - .02), 0, H * .90), (.04, D, H * .16), c, m, bev=.01)
        for sy in (-1, 1):
            g.box((0, sy * (D / 2 - .02), H * .90), (L, .04, H * .16), c, m, bev=.01)
        g.box((0, 0, H * .87), (L - .08, D - .08, .03), M("ice"), m, bev=.01)
        for i in range(210):                                  # crushed ice: sharp little shards, heaped at the edges
            a, b = r.uniform(-.44, .44) * L, r.uniform(-.42, .42) * D
            k = r.uniform(.008, .021)
            Q = T(a, b, H * .90 + r.uniform(0, .022) + .018 * max(abs(a) / L, abs(b) / D)) @ Rz(r.uniform(0, 360)) @ Rx(r.uniform(-60, 60))
            g.add([(k, 0, 0), (-k * .5, k * .8, 0), (-k * .6, -k * .7, 0), (0, 0, k), (0, 0, -k * .7)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)], M("ice"), M=m @ Q)
        n1 = 6
        for i in range(n1 + 3):                               # whole fish, side by side on their flanks, three more thrown over them
            top_ = i >= n1
            yy = (-.34 + .68 * i / (n1 - 1)) * D if not top_ else (-.22 + .22 * (i - n1)) * D
            q = T(r.uniform(-.03, .03) * L, yy, H * .955 + (.006 if not top_ else .034)) @ Rz((180 if i % 5 == 3 else 0) + r.uniform(-7, 7) + (16 * (-1) ** i if top_ else 0)) @ Rx(r.uniform(-5, 5))
            mackerel(g, m @ q, L * r.uniform(.70, .80), r.uniform(-.05, .05))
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
    g.cyl((x, y, z + .05), (x + .01, y, top), .0045, M("cable"), 5)
    g.cyl((x, y, z + .035), (x, y, z + .10), .019, M("black_plastic"), 12)
    g.lathe([(.013, .04), (.016, .024), (.025, .002), (.028, -.016), (.022, -.036), (.009, -.045), (.0001, -.046)], M(mat), 18, T(x, y, z))


def cart(g, L=2.35, D=.68, H=.92, seed=0, posts=(-1, 1)):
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
                g.cyl((sx * (L / 2 - .02), sy * (D / 2 - .02), H), (sx * (L / 2 - .02), sy * (D / 2 - .02), 2.28), .013, al, 8)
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
    st, r = M("stainless"), random.Random(seed)
    for q in range(3):                                        # three tins of bamboo skewers, side by side
        cx = x + (q - 1) * .098
        g.lathe([(.0001, 0), (.044, 0), (.044, .11), (.042, .11), (.042, .01)], st, 16, T(cx, y, H))
        for a in range(7):
            t = r.uniform(0, 6.283)
            g.cyl((cx + .008 * math.cos(t), y + .008 * math.sin(t), H + .02), (cx + .034 * math.cos(t), y + .034 * math.sin(t), H + .21 + .04 * r.random()), .0022, M("cardboard"), 4)


def waffle_rack(g, m, n=8):
    """Open wire rack of golden egg waffles, a third smaller than the pans beside it."""
    m = m @ S(.65)
    al = M("alu")
    for x in (-.21, .21):                                     # two hoops and rails: nothing solid behind the food
        g.tube([(x, .05, -.02), (x, .05, .42), (x, -.05, .42), (x, -.05, -.02)], .006, al, 6, M=m)
    for z in (-.012, .188, .40):
        for y in (-.028, .050):
            g.cyl((-.21, y, z), (.21, y, z), .0045, al, 6, M=m)
    for i in range(n):
        for j in range(n):
            k = .0245
            g.lathe([(.0001, k), (k * .7, k * .75), (k, .1 * k), (k * .85, -k * .4), (.0001, -k * .5)], M("waffle"), 10, m @ T(-.172 + i * .049, .020, .018 + j * .049) @ Rx(-90))


def pans(g, seed, mir=1, near=False):
    """Counter dressing. `near` puts the food at the kerb end, open to the approaching walker."""
    H = .925
    if near:
        waffle_rack(g, T(-.93, -.02, H + .02) @ Rz(58) @ Rx(-22))
        pot(g, -.56, .15, H, .165, .080, "siumai", seed + 1)
        pot(g, -.10, .10, H, .235, .110, "ball", seed, 130, 1.5)
        pot(g, -.42, -.20, H, .120, .120, "lid", seed + 2)
        pot(g, .36, -.06, H, .200, .185, "lid", seed + 3)
        pot(g, .62, .20, H, .120, .080, "ball", seed + 4, 36, .8)
        skewers(g, .28, .27, H, seed)
        return
    pot(g, -.78 * mir, .10, H, .225, .105, "ball", seed, 120, 1.4)
    pot(g, -.36 * mir, .16, H, .165, .075, "siumai", seed + 1)
    pot(g, -.28 * mir, -.16, H, .150, .150, "lid", seed + 2)
    pot(g, .08 * mir, -.10, H, .200, .185, "lid", seed + 3)
    pot(g, .16 * mir, .20, H, .120, .080, "ball", seed + 4, 36, .8)
    skewers(g, -.02 * mir, .28, H, seed)
    waffle_rack(g, T(.72 * mir, .10, H + .02) @ Rz(16 * mir) @ Rx(-24))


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
            if q < .45:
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
    tarp(g, cx - 1.26, cx + 1.75, W.WALL_N + .34, Y1, 2.32, 2.64, .92, "tarp_green", .30, 3, .13)
    al = M("alu")
    for x in (cx - 1.22, cx + 1.70):
        for y in (W.WALL_N + .40, Y1 - .06):                  # held off the wall: the lamp over the #408 plate hangs in the gap
            if x < cx:
                continue                                       # guyed to the wall and the kerb: counter and menu stay open
            g.cyl((x, y, 0), (x, y, 2.30), .016, al, 8)
        g.cyl((x, W.WALL_N + .40, 2.29), (x, Y1 - .06, 2.29), .014, al, 8)
    g.cyl((cx - 1.22, Y1 - .06, 2.29), (cx + 1.70, Y1 - .06, 2.29), .014, al, 8); g.cyl((cx - .7, Y1 - 1.0, 2.60), (cx + .8, Y1 - 1.0, 2.60), .014, al, 8)
    g.cyl((cx - 1.22, Y1 - .06, 2.29), (cx - .7, Y1 - 1.0, 2.60), .012, al, 8)
    g.obj("STALL_near_tarp", coll)
    g = Geo()                                                 # three bare filament bulbs along the open eave, two over the hob
    for x, y, z in ((1.97, 3.05, 2.12), (1.98, 2.74, 2.10), (2.02, 2.64, 2.12)):      # close under the eave, all of them left of the menu board from both cameras
        bulb(g, x, y, z, 2.32, "bulb_eave")
    for x, y, z in ((cx + .15, cy + .1, 1.98), (cx + .95, cy + .1, 1.96)):
        bulb(g, x, y, z, 2.32)
    bulb(g, -.28, 1.69, 4.88, 5.36)                           # naked bulb on the end of the balcony batten (L_kerb_bulb)
    for x, k in ((-3.0, 1.0), (-1.05, .8), (1.7, 1.0)):       # opal-bottomed fittings on a catenary across the pavement, above every frame line
        g.box((x, 4.05, 4.87), (.62, 1.9 * k, .07), M("enamel_cream"), bev=.010)
        g.quad((x - .28, 4.05 - .90 * k, 4.832), (x - .28, 4.05 + .90 * k, 4.832), (x + .28, 4.05 + .90 * k, 4.832), (x + .28, 4.05 - .90 * k, 4.832), M("lamp_diffuser"))
        g.cyl((x, 4.05 - .8 * k, 4.88), (x, 4.05 - .8 * k, 5.32), .004, M("cable"), 5); g.cyl((x, 4.05 + .8 * k, 4.88), (x, 4.05 + .8 * k, 5.32), .004, M("cable"), 5)
    for y in (3.35, 4.75):
        g.tube([(-7.0, y, 5.46), (-3.0, y, 5.32), (1.7, y, 5.32), (6.0, y, 5.46)], .005, M("cable"), 5)
    g.obj("STALL_near_bulbs", coll)
    me = parts.get("menu", lambda: sign("menu", .03, casing="wood_dark", back=False).mesh("sign_menu", 35))
    o = place(me, "SIGN_menu_near", coll, (2.30, 2.13, 2.00), 166); o.matrix_world = o.matrix_world @ S(.52)
    g = Geo()
    for sx in (-.26, .26):                                    # wires to the ridge pole
        g.cyl((2.30 + .02, 2.13 + sx * .9, 2.22), (2.30 + .02, 2.13 + sx * .9, 2.44), .003, al, 4)
    # foam boxes and crates by the steps: right foreground of Shot 05, centre of Shot 06
    q = Geo(); q.M = HM_INV                                    # the catch by the steps arrives with the porch set, so the doorway shots stay clear
    n0 = len(COLL[0].objects); w_ = Geo()
    crate(w_, 1.77, 2.36, 0, .56, .37, .30, "crate_green", 88); crate(w_, 1.77, 1.74, 0, .56, .37, .30, "crate_red", 91)
    CR = list(COLL[0].objects)[n0:]
    foam(q, 1.74, 2.34, .305, .66, .44, .33, 94, "seafood_box", seed=1)
    foam(q, 1.76, 1.73, .305, .60, .40, .30, 88, "lobster_box", seed=2)
    foam(q, 1.75, 2.32, .640, .58, .40, .27, 86, "lobster_box", seed=7)
    o = flown(q, "HALL_crates", coll, -1.6, crease=40)
    for c in CR:
        b = HM_INV @ c.matrix_world; c.parent = o; c.matrix_basis = b
    crate(g, 1.94, 1.16, 0, .58, .40, .28, "crate_blue", 74)
    foam(g, 1.94, 1.16, .285, .66, .46, .24, 72, "seafood_box", lid=False, seed=4, tilt=16)      # open catch on its crate, tipped to the walker
    foam(g, 2.44, .78, 0, .56, .40, .32, 4, "lobster_box", seed=5); foam(g, 2.46, .78, .325, .54, .40, .30, -5, "seafood_box", seed=6)
    crate(g, 2.62, 1.24, 0, .52, .36, .28, "crate_green", 5); crate(g, 2.62, 1.24, .29, .52, .36, .28, "crate_red", -4); foam(g, 2.62, 1.24, .58, .54, .38, .28, 3, "lobster_box", seed=8)
    g.lathe([(.0001, .0), (.13, 0), (.155, .30), (.165, .30), (.165, .31), (.148, .31), (.125, .02)], M("bucket_red"), 26, T(4.72, 2.62, 0))
    g.obj("STALL_near_boxes", coll)


def far_stall(coll, parts):
    cx, cy = W.CART_F
    L = T(cx, cy, 0) @ Rz(180)
    g = Geo(); g.M = L
    cart(g, seed=9); pans(g, 30, -1)
    steamers(g, -.08, -.10, .925 + .185 + .055, .150, 3, False)
    tarp(g, -1.95, 1.75, -.95, .92, 2.25, 2.50, .80, "tarp_green", .30, 8, .10)
    for x in (-1.90, 1.70):
        for y in (-.9, .88):
            if x > 0 or y < 0:                                # queue corner is guyed, not posted
                g.cyl((x, y, 0), (x, y, 2.2), .016, M("alu"), 8)
    for x, y, z in ((-1.2, .42, 2.0), (-.45, .50, 1.97), (.35, .45, 2.0), (1.15, .42, 1.96)):
        bulb(g, x, y, z, 2.32)
    g.obj("STALL_far", coll)
    me = parts.c["menu"]
    o = place(me, "SIGN_menu_far", coll, (cx - 1.30, cy - .72, 1.72), -88); o.matrix_world = o.matrix_world @ S(.86)
    g = Geo()
    x0 = cx + 2.12
    foam(g, x0, cy - 0.20, 0, .60, .42, .34, 4, "lobster_box", seed=21); foam(g, x0 + .02, cy - 0.20, .345, .58, .42, .32, -3, "seafood_box", seed=22); foam(g, x0 - .01, cy - 0.20, .67, .54, .40, .27, 2, "lobster_box", seed=23)
    foam(g, cx - 1.75, cy - 0.27, 0, .60, .42, .33, -6, "seafood_box", seed=24); foam(g, cx - 1.73, cy - 0.27, .335, .60, .42, .31, 3, "seafood_box", seed=25)
    foam(g, cx - 1.15, cy - 0.33, 0, .56, .40, .30, 6, None, seed=26)
    g.lathe([(.0001, .0), (.13, 0), (.155, .30), (.165, .30), (.165, .31), (.148, .31), (.125, .02)], M("bucket_red"), 26, T(cx - .72, cy - 0.45, 0))
    crate(g, x0 + .75, cy - 0.05, 0, .52, .36, .28, "crate_blue", 5); crate(g, x0 + .75, cy - 0.05, .29, .52, .36, .28, "crate_green", -5)
    g.obj("STALL_far_boxes", coll)


def chestnut(coll, parts):
    cx, cy = 11.6, 2.22
    g = Geo(); g.M = T(cx, cy, 0)
    cart(g, 1.5, .62, .90, 14)
    g.lathe([(.0001, 0), (.26, .03), (.34, .14), (.35, .15), (.33, .14), (.25, .06)], M("steel_dark"), 28, T(-.35, .02, .92))
    r = random.Random(6)
    for i in range(120):
        a, q = r.uniform(0, 6.283), .29 * math.sqrt(r.random())
        g.lathe([(.0001, .016), (.016, .006), (.0001, -.012)], M("waffle" if i % 3 else "fishball"), 7, T(-.35 + q * math.cos(a), .02 + q * math.sin(a), 1.04 + .06 * (1 - (q / .3) ** 2)))
    pot(g, .30, .05, .92, .18, .08, "ball", 44, 50)
    tarp(g, -1.05, 1.0, -.95, .85, 2.10, 2.45, .55, "tarp_green", .30, 15, .12)
    for x in (-.98, .95):
        g.cyl((x, .80, 0), (x, .80, 2.1), .014, M("alu"), 8)
    for x in (-.55, .1, .6):
        bulb(g, x, .35, 1.92, 2.3)
    g.obj("STALL_chestnut", coll)
    o = place(parts.get("cn", lambda: sign("chestnut", .10, double=True).mesh("sign_chestnut", 35)), "SIGN_chestnut", coll, (cx - 1.02, cy + .92, 2.78), 180); o.matrix_world = o.matrix_world @ S(.95)


def build(coll):
    COLL[0] = coll
    parts = Parts()
    near_stall(coll, parts); back_wall(coll); far_stall(coll, parts); chestnut(coll, parts)
