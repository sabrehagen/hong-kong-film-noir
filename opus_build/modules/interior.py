"""#408 inside: tiled foyer behind the green door, fretwork arch, rear room with
kitchenette, window room and the dining nook behind a stepped lattice screen.

Frontage space (see modules/home.py): +X = interior left when facing the street,
+Y = into the building; z is measured from the finished floor.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import cloth, world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst, key, relief
from core.mats import M
from core.props import baked, prop
from modules.home import HM, HZ, XL, XR

FL = T(0, 0, HZ)
CORR_LAMPS = (1.9, 4.2, 7.6)                              # metres down the common corridor
CL, RAIL = W.CEIL, .90


def sp(P, n=8):
    """Open Catmull-Rom through the points: no visible polygon corners in bent wood or wire."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    seg = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:])]
    return np.vstack([*seg, P[-1:]])


def geo():
    g = Geo()
    g.M = FL
    return g


RAIL_PROF = [(.000, RAIL - .034), (.030, RAIL - .034), (.034, RAIL - .028), (.034, RAIL - .012), (.027, RAIL - .007), (.026, RAIL - .001), (.034, RAIL + .004), (.046, RAIL + .008), (.054, RAIL + .015), (.056, RAIL + .024), (.050, RAIL + .031), (.036, RAIL + .034), (.030, RAIL + .040), (.014, RAIL + .044), (.000, RAIL + .044)]


def chair_rail(g, x0, x1, Mw, seed):
    """One moulding run in a single length: torus, cove and cap, knocked about by sixty years of chair backs (two to four dents a
    metre along the nosing, each with its crushed lip)."""
    r = random.Random(seed)
    L = x1 - x0
    n = max(2, int(L / .009))
    pr = np.array(RAIL_PROF)
    X = np.linspace(x0, x1, n + 1)
    D = np.tile(pr[None], (n + 1, 1, 1))
    nose = np.exp(-((pr[:, 1] - RAIL - .018) / .013) ** 2) * (pr[:, 0] > .03)
    for _ in range(int(L * r.uniform(2.2, 4.0)) + (r.random() < .5)):
        c, w, dp = r.uniform(x0 + .02, x1 - .02), r.uniform(.006, .020), r.uniform(.0014, .0048)
        k = np.exp(-((X - c) / w) ** 2) - .30 * np.exp(-((np.abs(X - c) - 1.7 * w) / (.6 * w)) ** 2)
        lift = r.choice((-1, 1)) * .3
        D[..., 0] -= k[:, None] * nose[None] * dp; D[..., 1] += k[:, None] * nose[None] * dp * lift
    D[..., 0] += (.0006 * np.sin(X * 9 + seed) + .0004 * np.sin(X * 23))[:, None] * nose[None]
    P = np.stack([np.repeat(X[:, None], len(pr), 1), -D[..., 0], D[..., 1]], -1)
    g.grid(P, M("rail_wood"), M=Mw, flip=True)


def wall(g, a, b, holes=(), h=CL, wains=True, red=False, paper="wallpaper"):
    """Papered wall over panelled dado, room on the right hand of a->b.
    holes: (s0, z0, s1, z1) along the wall."""
    A, B = Vector((*a, 0)), Vector((*b, 0))
    d = (B - A).normalized()
    Mw, w = frame(A, d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1))), (B - A).length
    rw = M("rosewood_red")
    g.rect_wall(w, h, list(holes), M(paper) if wains else M("ceiling"), Mw)
    cuts = sorted((max(0, q[0]), min(w, q[2])) for q in holes if q[1] < RAIL - .02)
    segs, x = [], 0
    for c0, c1 in cuts:
        segs.append((x, c0)); x = c1
    segs.append((x, w))
    for x0, x1 in segs:
        L = x1 - x0
        if L < .02 or not wains:
            continue
        c = (x0 + x1) / 2
        g.grain = 2; g.box((c, -.009, RAIL / 2), (L, .018, RAIL), rw, Mw); g.grain = None      # boards stand upright behind the frame
        for z, k, t in ((.075, .15, .036), (RAIL - .085, .10, .030)):
            g.box((c, -t / 2, z), (L, t, k), rw, Mw, bev=.004)
        n = max(1, round(L / .47))
        for i in range(n + 1):
            g.box((x0 + L * i / n + (.032 if i == 0 else -.032 if i == n else 0), -.015, .48), (.064, .030, .68), rw, Mw, bev=.003)
        for i in range(n):                                    # moulded field inside every bay
            p0, p1 = x0 + L * i / n + .058, x0 + L * (i + 1) / n - .058
            if p1 - p0 > .06:
                g.tube([(p0, -.022, .185), (p1, -.022, .185), (p1, -.022, .735), (p0, -.022, .735)], .010, M("rosewood_mould"), 6, closed=True, M=Mw)
        chair_rail(g, x0, x1, Mw, int(abs(A.x * 31 + A.y * 17 + x0 * 7) * 10) % 9973)
    g.box((w / 2, -.022, h - .035), (w, .044, .07), M("ceiling"), Mw, bev=.012); g.box((w / 2, -.012, h - .095), (w, .024, .026), rw if wains else M("ceiling"), Mw, bev=.004)


def lattice(g, m, w, h, nx, nz, solid, r=.0105, mat="rosewood"):
    """Stepped "bu bu jin" lattice in local XZ (origin lower left). solid(i, j) marks the cells that carry
    pattern. Bars follow the contours of the distance to the opening, one inside the other, and short struts
    tie each contour to the next: every bar is mortised into another bar or into the frame at both ends."""
    cx, cz, mt = w / nx, h / nz, M(mat)
    D = {(i, j): None if solid(i, j) else 0 for i in range(nx) for j in range(nz)}
    open_ = [c for c, v in D.items() if v == 0]
    q = list(open_)
    while q:                                                  # city-block distance to the opening
        i, j = q.pop(0)
        for c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if c in D and D[c] is None:
                D[c] = D[i, j] + 1; q.append(c)
    at = lambda i, j: D.get((i, j), -1)
    for i in range(nx + 1):
        for j in range(nz + 1):
            for hor in (0, 1):
                if (hor and i == nx) or (not hor and j == nz):
                    continue
                a, b = (at(i, j), at(i, j - 1)) if hor else (at(i, j), at(i - 1, j))
                if (a in (0, -1) and b in (0, -1)):
                    continue
                rim = 0 in (a, b) or -1 in (a, b)
                if a == b and open_ and (min(i, nx - i) + 2 * min(j, nz - j)) % 3:      # a strut only here and there
                    continue
                if not open_ and not rim and (i + j) % 2:     # solid panel: broken-joint grid
                    if hor and 0 < i < nx - 1 and (i + j) % 4 == 1:
                        continue
                k = 1.45 if rim else 1.0
                c = ((i + .5) * cx, 0, j * cz) if hor else (i * cx, 0, (j + .5) * cz)
                g.box(c, (cx + 2 * r * k, .034 * k, 2 * r * k) if hor else (2 * r * k, .034 * k - .0016, cz + 2 * r * k), mt, m, bev=.003)


def screen_bars(nx, nz):
    """The bars of the old screen as {(i, j, lies flat): is it a rim}, on a grid of nx by nz cells: a frame three cells deep down both sides and across the top, stepping in
    at the corners round one big opening, over a sill course two cells deep (three where it meets the sides). Long bars run through, the short ones break
    joint from bay to bay. Every one is mortised at both ends: whatever the pattern leaves hanging runs on, a cell at a time, until it meets another."""
    def solid(i, j):
        a, t = min(i, nx - 1 - i), nz - 1 - j
        return 0 <= i < nx and 0 <= j < nz and (a < 3 or t < 3 or j < 2 or (a == 3 and (t < 6 or j < 3)) or (a in (4, 5) and t < 4))
    side = lambda i, j: min(i, nx - 1 - i) < 3 and nz - 1 - j >= 3
    bars = {}
    for i in range(nx + 1):
        for j in range(nz + 1):
            for hor in (0, 1):
                if (hor and i == nx) or (not hor and j == nz):
                    continue
                a, b = (solid(i, j), solid(i, j - 1)) if hor else (solid(i, j), solid(i - 1, j))
                if not (a or b):
                    continue
                if a == b:
                    q = side(i, j)
                    if (hor and q and (j + 2 * i) % 3) or (not hor and not q and (i + 2 * (nz - j)) % 4):
                        continue
                    if (not hor and q and min(i, nx - i) == 2 and j % 7 in (3, 4)):
                        continue
                bars[i, j, hor] = a != b
    for i in (3, nx - 3):                                     # the two muntins the rice paper ends in
        bars.setdefault((i, nz - 2, 0), False)
    while True:
        at = {}
        for i, j, hor in bars:
            for n in ((i, j), (i + hor, j + 1 - hor)):
                at.setdefault(n, []).append((i, j, hor))
        loose = min((n for n, b in at.items() if len(b) == 1), default=None)
        if loose is None:
            return bars, solid
        (i, j), (i0, j0, hor) = loose, at[loose][0]
        bars[(i, j, hor) if (i0, j0) != loose else (i - hor, j - 1 + hor, hor)] = False


def keyed_screen(g, m, w, h, nx, nz, r=.0095, mat="fretwork"):
    """The lattice of an old flat (screen_bars) in local XZ, origin lower left, with a strip of rice paper behind the middle course of its head."""
    cx, cz, mt = w / nx, h / nz, M(mat)
    bars, _ = screen_bars(nx, nz)
    for i, j, hor in sorted(bars):
        k = 1.5 if bars[i, j, hor] else 1.0
        c = ((i + .5) * cx, 0, j * cz) if hor else (i * cx, 0, (j + .5) * cz)
        g.box(c, (cx + 2 * r * k, .036 * k, 2 * r * k) if hor else (2 * r * k, .036 * k - .0016, cz + 2 * r * k), mt, m, bev=.003)
    g.box((w / 2, .004, (nz - 1.5) * cz), ((nx - 6) * cx, .002, cz), M("rice_paper"), m)      # one sheet, its four edges let into the bars: no light comes round it


def meander_arch(g, xc, y, w, top, r=.0095, mat="fretwork"):
    """Fretwork under the head of an arch: a single key-pattern course across the middle, so that the lamp beyond hangs clear of it, stepping down in three
    stages to a carved foot at either jamb. Drawn in units of w / 22 for the left half and mirrored; every bar ends in another one."""
    u, mt = w / 22, M(mat)
    Z = [top - d for d in (0, .084, .144, .204, .264)]
    hor = [(0, 22, 0), (5.75, 16.25, 1)] + [q for a, b, l in ((0, 3.5, 1), (0, 1, 2), (2.5, 7, 2), (1, 3.5, 3), (0, 1.8, 4)) for q in ((a, b, l), (22 - b, 22 - a, l))]
    ver = [(11, 0, 1)] + [q for a, l0, l1 in ((0, 0, 4), (1, 0, 4), (1.8, 1, 4), (2.5, 1, 2), (3.5, 0, 1), (3.5, 2, 3), (4.6, 0, 2), (5.75, 0, 1), (7, 0, 2), (8.4, 0, 1), (9.7, 0, 1)) for q in ((a, l0, l1), (22 - a, l0, l1))]
    m = T(xc - w / 2, y, 0)
    for a, b, l in hor:
        g.box(((a + b) / 2 * u, 0, Z[l]), ((b - a) * u + 2 * r, .036, 2 * r), mt, m, bev=.003)
    for a, l0, l1 in ver:                                     # a hair slimmer and shorter: no face of theirs lies in a face of the rails
        g.box((a * u, 0, (Z[l0] + Z[l1]) / 2), (2 * r - .0008, .0344, Z[l0] - Z[l1] + 2 * r - .0012), mt, m, bev=.003)
    foot = [(0, .003), (.060, .003)] + [tuple(q) for q in sp([(.060, -.004), (.057, -.012), (.046, -.0155), (.035, -.018), (.0295, -.026), (.0275, -.038), (.021, -.048), (.010, -.053), (0, -.054)], 3)]
    for s, x in ((1, -.003), (-1, w + .003)):
        g.prism(foot[::-1], .030, mt, m @ frame(Vector((x, .015, Z[4] - r)), Vector((s, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0))))


def casing(g, x0, x1, y, h, t=.16, w=.12, ax="x"):
    """Moulded lining round an opening through a partition centred on y."""
    f = M("rosewood")
    box = (lambda c, s: g.box(c, s, f, bev=.008, seg=3)) if ax == "x" else (lambda c, s: g.box((c[1], c[0], c[2]), (s[1], s[0], s[2]), f, bev=.008, seg=3))
    for x in (x0, x1):
        box((x, y, h / 2), (w * .72, t + .05, h)); box((x, y, h / 2), (w, t, h)); box((x, y, .12), (w + .03, t + .07, .24))
    box(((x0 + x1) / 2, y, h + w * .3), (x1 - x0 + w, t, w)); box(((x0 + x1) / 2, y, h + w * .3), (x1 - x0 + w, t + .05, w * .66))


# ---- furniture --------------------------------------------------------------------
def ring_pull(g, m, r=.026):
    br = M("brass")
    g.lathe([(.013, 0), (.012, .004), (.005, .008), (.0001, .009)], br, 14, m @ Rx(90))
    g.tube([(r * math.sin(a), -.012, -r + r * math.cos(a)) for a in np.linspace(0, 6.283, 20, endpoint=False)], .0030, br, 6, closed=True, M=m)


def cabinet(g, m, w, d, h, rows, legs=.10, top=.03, mat="rosewood", cups=False):
    """Carcass with fronts on local -Y. rows: (height fraction, [kinds]) top to bottom;
    kind d = drawer, c = cupboard door, g = reeded glass door."""
    f, k_ = M(mat), mat == "rosewood_k"                       # the kitchen counter stays exactly as it was signed off: square chamfer, plain mouldings
    g.box((0, 0, (h + legs) / 2), (w - .02, d - .02, h - legs - .001), f, m, bev=.004)
    g.box((0, 0, h - top / 2 + .001), (w + .03, d + .03, top), f, m, bev=.008, seg=1 if k_ else 3)
    if legs > .03:
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.box((sx * (w / 2 - .035), sy * (d / 2 - .035), legs / 2), (.05, .05, legs), f, m, bev=.006)
        g.box((0, -d / 2 + .02, legs + .01), (w - .10, .02, .05), f, m, bev=.004)
    z, H = h - top - .012, h - top - legs - .03
    for fr, kinds in rows:
        k = fr * H
        for i, c in enumerate(kinds):
            cw = (w - .04) / len(kinds)
            x = -w / 2 + .02 + cw * (i + .5)
            y = -d / 2 + .004
            if c == "g":
                for q, s_ in (((x - cw / 2 + .035, y - .006, z - k / 2), (.055, .02, k - .012)), ((x + cw / 2 - .035, y - .006, z - k / 2), (.055, .02, k - .012)), ((x, y - .006, z - .038), (cw - .02, .02, .055)), ((x, y - .006, z - k + .038), (cw - .02, .02, .055))):
                    g.box(q, s_, f, m, bev=.003)
                g.box((x, y - .008, z - k / 2), (cw - .10, .004, k - .10), M("win_wire"), m)
            else:
                g.box((x, y - .006, z - k / 2), (cw - .012, .020, k - .012), f, m, bev=.004)
                g.tube([(x - cw / 2 + .032, y - .017, z - .030), (x + cw / 2 - .032, y - .017, z - .030), (x + cw / 2 - .032, y - .017, z - k + .030), (x - cw / 2 + .032, y - .017, z - k + .030)], .0048, f if k_ else M("rosewood_mould"), 6, closed=True, M=m)
            if cups:
                g.lathe([(.030, 0), (.028, .010), (.018, .019), (.0001, .022)], M("brass"), 16, m @ T(x, y - .016, z - k / 2 + .01) @ Rx(90) @ S(1.1, .62, 1), a0=0, a1=180)
            else:
                px = x if c == "d" else x + (cw / 2 - .045) * (1 if i % 2 == 0 else -1)
                ring_pull(g, m @ T(px, y - .016, z - (k * .42 if c != "d" else k / 2 - .012)), .020 if c == "d" else .030)
        z -= k


def vase(g, x, y, z, h=.20):
    """Blue-and-white meiping with its neck open: shoulders, a short throat, a rolled lip and the dark inside."""
    r = h * .34
    g.lathe([(.0001, 0), (r * .56, 0), (r * .60, h * .03), (r * .66, h * .16), (r * .86, h * .40), (r * 1.0, h * .60), (r * .97, h * .71), (r * .74, h * .81), (r * .42, h * .865), (r * .36, h * .90), (r * .37, h * .95), (r * .50, h * .985), (r * .52, h), (r * .44, h * 1.0), (r * .31, h * .955), (r * .29, h * .90), (r * .30, h * .84), (.0001, h * .80)], M("porcelain"), 48, T(x, y, z))


def sconce(g, m):
    """Swan-neck brass wall light with a fluted milk-glass bell; plate at y=0, room -Y."""
    br = M("brass")
    g.lathe([(.058, 0), (.056, .010), (.040, .016), (.030, .026), (.0001, .028)], br, 28, m @ Rx(90) @ S(1, 1.9, 1))
    g.tube([(0, -.02, -.02), (0, -.07, -.09), (0, -.15, -.10), (0, -.20, -.045), (0, -.205, .0)], .0085, br, 9, M=m); g.lathe([(.012, -.01), (.026, .0), (.030, .020), (.026, .034)], br, 20, m @ T(0, -.205, 0))
    P = []
    for i in range(49):
        a = 2 * math.pi * i / 48
        row = []
        for t in np.linspace(0, 1, 9):
            r = .030 + .045 * t ** .55 + .018 * max(0, t - .7) * 3.3
            row.append((r * (1 + .045 * t * math.cos(8 * a)) * math.cos(a), r * (1 + .045 * t * math.cos(8 * a)) * math.sin(a), .020 + .125 * t + .006 * t * math.cos(8 * a)))
        P.append(row)
    g.grid(P, M("shade_flute"), M=m @ T(0, -.205, 0), uv=[[(i / 48, j / 8) for j in range(9)] for i in range(49)])


BULBS, SHADES = [], []


def lamp_bulbs(coll, name):
    """Glass shades and frosted bulbs of the sconces drawn since the last call. The light itself is core/rig.py's, and thin
    glass does not stop it: neither casts a shadow, so the wall glows around the fixture and not only under its mouth."""
    g = geo()
    for P, m, uv in SHADES:
        g.grid(P, M("shade_flute"), M=m, uv=uv)
    SHADES.clear()
    for m in BULBS:
        g.lathe([(.0001, -.036), (.016, -.031), (.0255, -.015), (.0275, .002), (.022, .020), (.013, .036), (.012, .050)], M("lamp_core"), 24, m)
    BULBS.clear()
    o = g.obj(name, coll, HM)
    o.visible_shadow = o.visible_diffuse = False


def sconce_down(g, m):
    """Swan neck rising off an oval plate and turning over; the scalloped bell hangs mouth down."""
    br = M("brass")
    g.lathe([(.056, 0), (.056, .006), (.050, .012), (.036, .016), (.026, .028), (.0001, .030)], br, 32, m @ Rx(90) @ S(1, 1.75, 1))
    g.tube(sp([(0, -.022, 0), (0, -.060, .010), (0, -.085, .060), (0, -.115, .118), (0, -.160, .132), (0, -.198, .108), (0, -.205, .060)]), .0088, br, 10, M=m)
    BULBS.append(m @ T(0, -.205, -.052))                      # the lamp itself: visible through the glass, never in the way of its own light
    g.lathe([(.0001, .072), (.015, .070), (.022, .056), (.030, .046), (.034, .030), (.030, .022)], br, 24, m @ T(0, -.205, 0))
    P = []
    for i in range(121):
        a = 2 * math.pi * i / 120
        row = []
        for t in np.linspace(0, 1, 16):
            rr = .030 + .034 * math.sin(min(1, t * 1.7) * math.pi / 2) + .012 * t + .016 * max(0, t - .82) / .18
            fl = 1 + (.050 + .050 * max(0, t - .7) / .3) * math.cos(10 * a) * min(1, t * 4)
            row.append((rr * fl * math.cos(a), rr * fl * math.sin(a), .034 - .150 * t - .008 * max(0, t - .8) / .2 * math.cos(10 * a)))
        P.append(row)
    SHADES.append((P, m @ T(0, -.205, 0), [[(i / 120, j / 15) for j in range(16)] for i in range(121)]))


def drop_bowl(g, x, y, rim=2.32):
    """Opal glass bowl in a brass rim, a hand and a half below the ceiling: from the kitchen it hangs framed between the fretwork of the arch and the head of the door."""
    br, m = M("brass"), T(x, y, 0)
    g.lathe([(.060, CL), (.062, CL - .014), (.030, CL - .026), (.012, CL - .034)], br, 28, m); g.cyl((x, y, CL - .02), (x, y, rim + .030), .0075, br, 10)
    g.lathe([(.0070, rim + .044), (.018, rim + .042), (.027, rim + .032), (.034, rim + .024), (.080, rim + .020), (.128, rim + .013), (.150, rim + .008), (.1575, rim + .002), (.1585, rim - .004), (.1575, rim - .010), (.1530, rim - .013)], br, 56, m)
    g.lathe([(.1525 * math.cos(q), rim - .006 - .094 * math.sin(q)) for q in np.linspace(0, math.pi / 2 - .0006, 22)], M("shade_globe"), 56, m)


def ginger_jar(g, x, y, z, h=.33, glaze="porcelain"):
    """Lidded blue-and-white ginger jar on a carved stand."""
    p, f = M(glaze), M("rosewood")
    g.lathe([(.0001, 0), (.074, 0), (.080, .008), (.070, .020), (.082, .034), (.0001, .034)], f, 32, T(x, y, z)); z += .034
    R = h * .335
    g.lathe([(.0001, 0), (R * .60, 0), (R * .62, h * .03), (R * .70, h * .10), (R * .92, h * .32), (R * 1.0, h * .50), (R * .95, h * .62), (R * .72, h * .74), (R * .50, h * .775), (R * .48, h * .81)], p, 56, T(x, y, z))
    g.lathe([(R * .60, h * .775), (R * .63, h * .81), (R * .60, h * .87), (R * .40, h * .925), (R * .14, h * .945), (R * .10, h * .955), (R * .16, h * .985), (R * .13, h * 1.02), (.0001, h * 1.035)], p, 40, T(x, y, z))


def table_lamp(g, x, y, z, silk="shade_silk"):
    br = M("brass")
    g.box((x, y, z + .022), (.125, .125, .044), br, bev=.008)
    g.lathe([(.040, .044), (.046, .055), (.022, .072), (.018, .10), (.040, .15), (.052, .20), (.040, .255), (.018, .285), (.014, .30), (.022, .315), (.012, .335), (.010, .42)], br, 30, T(x, y, z))
    n = 132
    P = [[((.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.cos(2 * math.pi * i / n), (.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.sin(2 * math.pi * i / n), .375 + .225 * t) for t in np.linspace(0, 1, 7)] for i in range(n)]
    g.grid(P, M(silk), closed_u=True, M=T(x, y, z), smooth=False)
    for t in (0, 1):
        g.tube([(q[0 if t == 0 else -1][0], q[0 if t == 0 else -1][1], q[0 if t == 0 else -1][2]) for q in P], .0035, M("brass"), 5, closed=True, M=T(x, y, z))


def scroll(g, m, w, h, art, hung=True):
    f = M("rosewood")
    g.quad((-w / 2, -.012, -h / 2), (w / 2, -.012, -h / 2), (w / 2, -.012, h / 2), (-w / 2, -.012, h / 2), M(art), M=m)
    mt = .055 * min(w, h) / .6
    g.box((0, -.006, 0), (w + .10, .010, h + .10), M("food_white"), m)
    for x in (-1, 1):
        g.box((x * (w / 2 + .055), -.014, 0), (.034, .030, h + .144), f, m, bev=.006)
    for z in (-1, 1):
        g.box((0, -.014, z * (h / 2 + .055)), (w + .144, .030, .034), f, m, bev=.006)
    if hung:
        g.tube([(-w * .25, -.012, h / 2 + .07), (0, -.008, h / 2 + .07 + w * .16), (w * .25, -.012, h / 2 + .07)], .0018, M("brass"), 5, M=m); g.lathe([(.008, 0), (.0001, .012)], M("brass"), 10, m @ T(0, -.004, h / 2 + .07 + w * .16) @ Rx(90))
    return mt


def leafy(g, x, y, z, n, L, seed, mat="palm_leaf", droop=1.0):
    """Broad-leaved pot plant."""
    r = random.Random(seed)
    for i in range(n):
        a, l, u = r.uniform(0, 6.283), L * r.uniform(.6, 1.1), r.uniform(.5, 1.25)
        P = []
        for t in np.linspace(0, 1, 9):
            rr, zz = l * t, l * (u * t - droop * .75 * t * t)
            w = l * .19 * math.sin(math.pi * min(1, .06 + t * .97)) ** .8 * (t > .18)
            P.append([(x + math.cos(a) * rr - math.sin(a) * w * q, y + math.sin(a) * rr + math.cos(a) * w * q, z + zz - .25 * w * abs(q)) for q in (-1, -.5, 0, .5, 1)])
        g.grid(P, M(mat))


def palm(g, x, y, z, seed=4, room=(.62, .43, .36, .26)):
    """Kentia palm in its corner. `room`: how far a frond may lean towards -X (the lamp), +X (the wall), -Y (the glass) and +Y (the wireless, the scroll above
    it). A frond that would reach further stands straighter instead."""
    r = random.Random(seed)
    m = M("palm_leaf")
    for i in range(26):
        a, L, u = i * 2.4 + r.uniform(-.3, .3), r.uniform(.62, 1.00), r.uniform(1.4, 2.2)
        if math.sin(a) < -.35:                                # window side: grow up, not through the glass
            L, u = L * .55, 2.1
        ca, sa = math.cos(a), math.sin(a)
        far = min(L * .72, room[ca > 0] / max(abs(ca), 1e-3), room[2 + (sa > 0)] / max(abs(sa), 1e-3))
        st = np.array([(x + ca * far * t ** 1.35, y + sa * far * t ** 1.35, z + L * (u * t - .85 * t ** 2.4)) for t in np.linspace(0, 1, 22)])
        g.tube(st, [.0055 * (1 - .7 * t) for t in np.linspace(0, 1, 22)], M("leaf_green"), 5)
        for k in range(7, 22):
            tn = st[min(21, k + 1)] - st[k - 1]
            tn /= np.linalg.norm(tn)
            sd = np.cross(tn, (0, 0, 1)); sd /= max(np.linalg.norm(sd), 1e-6)
            l = .235 * math.sin(math.pi * (k - 5.5) / 18) ** .7 * (L / .85)
            for s in (-1, 1):
                d = sd * s * .80 + tn * .62
                p1, p2 = st[k] + d * l * .55 + np.array((0, 0, -.004)), st[k] + d * l + np.array((0, 0, -.20 * l - .02))
                w = np.cross(d, (0, 0, 1)); w = w / np.linalg.norm(w) * .013
                g.add([st[k], p1 - w, p2, p1 + w], [(0, 1, 2, 3)], m)


def pot(g, x, y, z, r, h):
    g.lathe([(.0001, 0), (r * .66, 0), (r * .70, h * .08), (r * .94, h * .55), (r * .98, h * .86), (r * 1.10, h * .90), (r * 1.10, h), (r * .96, h), (r * .94, h * .84), (.0001, h * .82)], M("porcelain"), 40, T(x, y, z))


def twigs(g, x, y, z, seed, n=9, L=.34, wide=1.0):
    r = random.Random(seed)
    for i in range(n):
        a, b = r.uniform(0, 6.283), r.uniform(.15, .62) * wide
        P = [(x + math.cos(a) * b * L * t + r.uniform(-.008, .008), y + math.sin(a) * b * L * t + r.uniform(-.008, .008), z + L * t * r.uniform(.94, 1.06)) for t in np.linspace(0, 1, 7)]
        g.tube(P, .0016, M("twig"), 4)
        for p in P[2:]:
            for _ in range(3):
                k = r.uniform(.0028, .0062)                   # plum blossom: mostly round buds, some of them open into five cupped petals
                m = T(p[0] + r.uniform(-.012, .012), p[1] + r.uniform(-.012, .012), p[2] + r.uniform(-.008, .008)) @ Rz(r.uniform(0, 360)) @ Rx(r.uniform(-70, 70)) @ S(1, 1, 1.15)
                g.lathe([(.0001, -k), (k * .70, -k * .70), (k, 0), (k * .74, k * .66), (.0001, k)], M("blossom_dry"), 8, m)
                if r.random() < .42:
                    e = k * 1.9
                    for q in range(5):
                        t_ = q * 1.2566
                        g.grid([[((e * u * math.cos(w) * .95) * math.cos(t_) - (e * u * math.sin(w)) * math.sin(t_), (e * u * math.cos(w) * .95) * math.sin(t_) + (e * u * math.sin(w)) * math.cos(t_), k * .6 + e * .42 * u * u) for w in (-.55, -.28, 0, .28, .55)] for u in (.15, .5, .82, 1.0)], M("blossom_dry"), M=m)


def radio(g, m):
    """Walnut valve set, front -Y: rolled case, brass bezel, speaker cloth behind three slim brass bars, a lit tuning scale with
    its needle, two ribbed Bakelite knobs and a push-button between them."""
    w, br, bk = M("rosewood_red"), M("brass"), M("trim_black")
    g.box((0, .006, .112), (.420, .172, .208), w, m, bev=.034)
    g.box((0, 0, .006), (.36, .14, .012), bk, m)
    g.box((0, -.0795, .114), (.372, .008, .164), w, m, bev=.004)
    g.box((0, -.0865, .134), (.340, .006, .106), M("radio_cloth"), m, bev=.002)
    for x in (-.1725, .1725):
        g.box((x, -.0870, .134), (.0060, .008, .112), br, m, bev=.001)
    for z in (.0785, .1895):
        g.box((0, -.0870, z), (.351, .008, .0055), br, m, bev=.001)
    for i in (-1, 0, 1):                                      # bars across the cloth
        g.box((0, -.0900, .134 + i * .0265), (.339, .0070, .0036), br, m, bev=.0012)
    for x in (-.058, .058):
        g.box((x, -.0905, .134), (.0050, .006, .106), w, m, bev=.001)
    g.box((0, -.0845, .0535), (.196, .006, .034), M("dial"), m, bev=.001)
    for z in (.0355, .0715):
        g.box((0, -.0870, z), (.204, .007, .0030), br, m, bev=.0008)
    for x in (-.1005, .1005):
        g.box((x, -.0870, .0535), (.0030, .007, .039), br, m, bev=.0008)
    for i in range(37):                                       # engraved scale
        g.box((-.090 + i * .005, -.0880, .0480 if i % 4 else .0505), (.0008, .0012, .0060 if i % 4 else .0110), bk, m)
    for i in range(9):
        g.box((-.080 + i * .020, -.0880, .0635), (.0085 if i % 2 else .0060, .0012, .0034), bk, m)
    g.box((.022, -.0892, .0535), (.0014, .0014, .031), M("taxi_red"), m)
    for x in (-.142, .142):
        k = m @ T(x, -.083, .0535) @ Rx(90)
        g.lathe([(.0245, 0), (.0245, .003), (.0215, .005)], br, 32, k)
        g.grid([[((q + (.0008 * math.cos(24 * a) if n in (1, 2) else 0)) * math.cos(a), (q + (.0008 * math.cos(24 * a) if n in (1, 2) else 0)) * math.sin(a), h) for n, (q, h) in enumerate(((.0205, .004), (.0200, .008), (.0185, .020), (.0165, .0225), (.0001, .0230)))] for a in np.linspace(0, 2 * math.pi, 97)], bk, M=k)
        g.box((0, .010, .0232), (.0018, .012, .0010), M("food_white"), k)


def armchair(g, m):
    """Show-wood easy chair: bent arms, tapestry seat and back, lace antimacassar, cushion. Front -Y."""
    f, c = M("rosewood"), M("fabric")
    for sx in (-1, 1):
        x = sx * .335
        g.tube(sp([(x, -.36, 0), (x, -.37, .30), (x, -.375, .50), (x, -.33, .575), (x, -.22, .600), (x, .10, .585), (x, .30, .555), (x, .36, .45), (x, .40, .02)]), np.interp(np.linspace(0, 8, 65), range(9), [.022, .024, .028, .034, .036, .034, .030, .026, .022]), f, 16, M=m)
        g.box((x, 0, .27), (.030, .68, .05), f, m, bev=.008)
    for y in (-.33, .30):
        g.box((0, y, .27), (.66, .035, .055), f, m, bev=.008)

    def pad(w, l, t, mm, k=5):                                # crowned cushion with real UVs in metres
        P, uv = [], []
        for i in range(17):
            u = -1 + i / 8
            e = (1 - abs(u) ** k)
            row = []
            for j in range(17):
                v = -1 + j / 8
                row.append((u * w / 2, v * l / 2, t * (.32 + .68 * max(0, e * (1 - abs(v) ** k)) ** .45)))
            P.append(row); uv.append([(p[0], p[1]) for p in row])
        g.grid(P, c, uv=uv, M=mm)
        rim = [P[i][0] for i in range(17)] + [P[-1][j] for j in range(1, 17)] + [P[i][-1] for i in range(15, -1, -1)] + [P[0][j] for j in range(15, 0, -1)]
        g.tube(rim, .009, c, 6, closed=True, M=mm)
        g.grid([[(p[0], p[1], q) for q in (0, p[2])] for p in rim + rim[:1]], c, M=mm)
    pad(.60, .62, .155, m @ T(0, -.03, .285) @ Rx(-4))
    bk = m @ T(0, .285, .40) @ Rx(74)
    pad(.60, .60, .130, bk @ T(0, .27, 0))
    P = [[(x, y, .1430 + .004 * math.sin(x * 40) * (y < .36)) for y in np.linspace(.375, .540, 9)] for x in np.linspace(-.235, .235, 13)]      # it ends above the cushion
    g.grid(P, M("lacework"), M=bk, uv=[[(i / 12, .85 * (1 - j / 8)) for j in range(9)] for i in range(13)])
    P, uv = [], []
    for i in range(15):
        u = -1 + i / 7
        P.append([(u * .205, v * .205, .062 * max(0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** .55) for v in np.linspace(-1, 1, 15)]); uv.append([(u * .205, v * .205) for v in np.linspace(-1, 1, 15)])
    cm = m @ T(.10, .16, .565) @ Rz(12) @ Rx(62)
    g.grid(P, M("cushion"), uv=uv, M=cm); g.grid(P, M("cushion"), uv=uv, M=cm @ S(1, 1, -.6), flip=False)


LACE_SOLID = (.8411, .9529)                                   # a place in the photograph of the lace (assets/tex/home_lace.png) that is all thread


def scalloped(Q, n=11, deep=.0105):
    """The edging of a crocheted cloth: its hem and both sides drawn out into shallow fans, no two quite the same, each hanging a little forward of the notch beside it. The sheet is only stretched
    along itself: rows near an edge follow it, the middle does not know."""
    Q, (a, b) = np.array(Q, float), Q.shape[:2]
    fan = lambda t, k, s_: np.abs(np.sin(np.pi * (k * t + .16 * np.sin(5.1 * t + s_)))) ** .62 * (1 + .22 * np.sin(17 * t + s_)) - .55
    down = Q[:, -1] - Q[:, -4]; down /= np.linalg.norm(down, axis=1, keepdims=True)
    left, right = Q[0] - Q[3], Q[-1] - Q[-4]
    left /= np.linalg.norm(left, axis=1, keepdims=True); right /= np.linalg.norm(right, axis=1, keepdims=True)
    wj, wi = (np.clip((np.arange(b) - (b - 11)) / 10, 0, 1) ** 1.6)[None, :, None], np.clip((9 - np.arange(a)) / 9, 0, 1) ** 1.6
    low = (np.clip((np.arange(b) - 12) / 14, 0, 1))[:, None]      # behind the crest it is plain
    x = np.linspace(0, 1, a)
    out = down[:, None] * (deep * fan(x, n, .7))[:, None, None] * wj
    y = np.linspace(0, 1, b)
    out = out + (left * (deep * .72 * fan(y, 9, 2.1))[:, None] * low)[None] * wi[:, None, None] + (right * (deep * .72 * fan(y, 9, 4.4))[:, None] * low)[None] * wi[::-1][:, None, None]
    return Q + out


def easy_chair(g, coll, m):
    """The scanned bergere, tapestry-covered, with a crochet antimacassar over its crest and a cushion. Front -Y."""
    from mathutils.bvhtree import BVHTree
    from core.props import _load
    parts, dim = _load("ArmChair_01")
    k = 1.02 / dim[2]
    prop("ArmChair_01", "INT_bergere", coll, HM @ FL @ m, h=1.02)
    V, F = [], []
    for me, q in parts:
        b0 = len(V)
        V += [S(k) @ q @ v.co for v in me.vertices]; F += [tuple(b0 + i for i in p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(V, F)
    P, uv = [], []                                            # lace draped on the real crest: behind, over, down the front
    for i in range(41):
        x = (-1 + i / 20) * .235
        prof = [(y, tree.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0]) for y in np.linspace(.12, .36, 25)]
        prof = [(y, h.z) for y, h in prof if h is not None]
        zc, yc = max((z, y) for y, z in prof)
        path = []
        for z in np.linspace(zc - .022, zc - .012, 5):      # a hand of it tucked behind the crest: the chair stands against the wall
            h = tree.ray_cast(Vector((x, 1, z)), Vector((0, -1, 0)))[0]
            path.append((h.y + .007 if h else yc + .05, z))
        path.append((yc, zc + .007))
        for z in np.linspace(zc - .012, zc - .34 - .02 * math.cos(x * 40), 20):
            h = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))[0]
            path.append(((h.y if h else yc) - .007, z))
        for j in range(1, len(path)):                         # cloth bridges the hollows instead of following them
            if j > 6:
                path[j] = (min(path[j][0], path[j - 1][0] + .004), path[j][1])
        P.append([(x, y - .003 * math.sin(x * 55) * (n / 26), z) for n, (y, z) in enumerate(path)]); uv.append([(i / 40, 1 - n / 25) for n in range(len(path))])      # heading behind the crest, scalloped hem down the front
    P = np.array(P, float)                                    # then let go: it sinks into the buttoned back, hangs free under the crest and puckers along its hem
    n0, n1 = P.shape[:2]
    Q = np.stack([np.stack([np.interp(np.linspace(0, n0 - 1, 81), range(n0), P[:, j, q]) for q in range(3)], -1) for j in range(n1)], 1)
    Q = np.stack([np.stack([np.interp(np.linspace(0, n1 - 1, 76), range(n1), Q[i, :, q]) for q in range(3)], -1) for i in range(81)])
    pins = np.full(Q.shape[:2], .050); pins[:, 8:22] = .30; pins[:, 60:] = .012     # it is caught on the crest by its own tack stitches
    lo_, hi_ = Q.reshape(-1, 3).min(0) - .06, Q.reshape(-1, 3).max(0) + .06
    near = [f_ for f_ in F if all(((np.array(V[i]) > lo_) & (np.array(V[i]) < hi_)).all() for i in f_)]
    ids = sorted({i for f_ in near for i in f_}); at_ = {v: i for i, v in enumerate(ids)}
    Q = cloth.settle(Q, pins, [(np.array([V[i] for i in ids]), [tuple(at_[i] for i in f_) for f_ in near])], .12, 40, False, .004, True)
    Mr = np.array(m); back = Q @ Mr[:3, :3].T + Mr[:3, 3]
    back[..., 1] = np.maximum(back[..., 1], .3345)            # the window casing is right behind it
    Q = (back - Mr[:3, 3]) @ Mr[:3, :3]
    Q = scalloped(Q)
    Q = unpierced(clear_of(Q, tree, .0026, 12), tree)         # the solver leaves a thread or two in the carving: lifted out, and no higher than that takes
    lace_uv = [[(i / 80, 1 - j / 75) for j in range(76)] for i in range(81)]
    g.grid(Q, M("lacework"), M=m, uv=lace_uv)
    off = np.array([[np.array(tree.find_nearest(Vector(p))[1]) for p in row] for row in Q])      # away from the chair
    rim = np.minimum(np.minimum(np.arange(81), 80 - np.arange(81))[:, None], (75 - np.arange(76))[None]).clip(0, 5) / 5
    g.grid(Q + off * (.0008 + .0007 * (1 - rim))[..., None], M("lacework"), M=m, uv=lace_uv)      # crochet cotton is a millimetre thick, and thicker where the edging was worked: a second face to every thread
    edge = np.concatenate([Q[0, 8:], Q[1:, -1], Q[-1, -2:7:-1]]) + .0016 * np.concatenate([off[0, 8:], off[1:, -1], off[-1, -2:7:-1]])
    t_ = np.linspace(0, len(edge) - 1, 3 * len(edge))
    cord = np.stack([np.interp(t_, range(len(edge)), edge[:, q]) for q in range(3)], -1)
    n_ = len(g.uv)
    g.tube(cord, .0011 + .0005 * np.abs(np.sin(t_ * 1.9)), M("lacework"), 6, M=m)      # and the picot round it, loop by loop
    g.uv[n_:] = [LACE_SOLID] * (len(g.uv) - n_)
    me = baked("throw_pillows_01", "INT_cushion", only=("pillow02",), mat=M("cushion"))      # a real cushion, scanned with its dents and pulled corners, in his needlecord
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    co -= co.mean(0)
    _, _, ax = np.linalg.svd(co[::7] - co[::7].mean(0), full_matrices=False)      # its own plane: the thin way is up
    if np.linalg.det(ax) < 0:
        ax[2] *= -1
    co = co @ ax.T
    a_ = math.radians(0)                                      # square to its edges: turn until the outline is tightest
    a_ = min(np.radians(np.arange(0, 90, 1.0)), key=lambda t: np.ptp(co[:, 0] * math.cos(t) - co[:, 1] * math.sin(t)))
    co = co @ np.array(((math.cos(a_), math.sin(a_), 0), (-math.sin(a_), math.cos(a_), 0), (0, 0, 1)))
    co *= .37 / np.ptp(co[:, 0])
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    me.uv_layers.active.uv.foreach_set("vector", co[li, :2].astype(np.float32).ravel()); me.update()
    inst(me, "INT_cushion", coll, HM @ FL @ m @ T(.105, .050, .600) @ Rz(16) @ Rx(66))


def bent_chair(g, m):
    f = M("teak_bent")
    g.lathe([(.0001, .455), (.185, .455), (.195, .447), (.195, .430), (.0001, .428)], f, 28, m)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g.tube([(c * .15, s * .15, .43), (c * .19, s * .19, 0)], .0125, f, 8, M=m)
    g.tube(sp([(-.17, .10, .45), (-.185, .17, .70), (-.13, .20, .88), (0, .21, .93), (.13, .20, .88), (.185, .17, .70), (.17, .10, .45)]), .0135, f, 8, M=m); g.tube(sp([(-.10, .14, .45), (-.11, .18, .68), (0, .195, .80), (.11, .18, .68), (.10, .14, .45)]), .0095, f, 8, M=m)
    g.tube([(.155 * math.cos(a), .155 * math.sin(a), .24) for a in np.linspace(0, 6.283, 24, endpoint=False)], .008, f, 6, closed=True, M=m)


def table_relief(coll, m, w, l, h):
    """The top of that table again, board by board, a quarter of a millimetre proud of it: the only part of it that is really displaced."""
    b, tp, tx, G = .090, M("tabletop"), M("tabletop_x"), []
    for cx, cy, sx, sy, mt in ((-(w - b) / 2, 0, b, l, tp), ((w - b) / 2, 0, b, l, tp), (0, -(l - b) / 2, w - 2 * b, b, tx), (0, (l - b) / 2, w - 2 * b, b, tx), (0, 0, w - 2 * b, l - 2 * b, tp)):
        sx, sy = sx - .010, sy - .010
        x, y = np.linspace(cx - sx / 2, cx + sx / 2, max(6, int(sx / .02))), np.linspace(cy - sy / 2, cy + sy / 2, max(6, int(sy / .02)))
        X, Y = np.meshgrid(x, y, indexing="ij")
        P = np.stack([X, Y, np.full_like(X, h + .00025)], -1)
        corner = (np.abs(X) > w / 2 - .080) & (np.abs(Y) > l / 2 - .080)      # not under the brass
        c = corner[1:, 1:] | corner[:-1, 1:] | corner[1:, :-1] | corner[:-1, :-1]
        G.append((P, mt, None, False, ~c))
    relief("INT_tabletop", coll, G, 1.6, HM, FL @ m)


def coffee_table(g, m, w, l, h):
    """Campaign table: five rosewood planks in a mitred frame, brass corners. The grain runs with every board."""
    f, br, tp, tx = M("rosewood"), M("brass_aged"), M("tabletop"), M("tabletop_x")
    b = .090
    g.box((0, 0, h - .030), (w - .004, l - .004, .028), f, m, bev=.004); g.box((0, 0, h - .075), (w - .05, l - .05, .075), f, m, bev=.006)
    for s in (-1, 1):
        g.box((s * (w - b) / 2, 0, h - .011), (b, l, .022), tp, m, bev=.0038, seg=3); g.box((0, s * (l - b) / 2, h - .011), (w - 2 * b - .0016, b, .022), tx, m, bev=.0026, seg=3)      # edges turned, not planed: a lamp runs along them as a hairline
    g.box((0, 0, h - .0112), (w - 2 * b - .0016, l - 2 * b - .0016, .0216), tp, m, bev=.0012)      # one bookmatched field, scratched flush with its frame
    q = [(-w / 2 + .052, -l / 2 + .052), (w / 2 - .052, -l / 2 + .052), (w / 2 - .052, l / 2 - .052), (-w / 2 + .052, l / 2 - .052)]
    g.tube([(x, y, h + .0001) for x, y in q], .0011, M("trim_black"), 5, closed=True, M=m)      # string line round the edge
    for z, r_ in ((h - .0262, .0030), (h - .0425, .0022)):    # a bead and a reed scratched along the edge under the boards
        g.tube([(sx * (w / 2 - .0026), sy * (l / 2 - .0026), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], r_, M("rosewood_mould"), 8, closed=True, M=m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box((sx * (w / 2 - .045), sy * (l / 2 - .045), h / 2 - .03), (.062, .062, h - .06), f, m, bev=.008)
            campaign_corner(g, m @ T(sx * w / 2, sy * l / 2, h) @ S(sx, sy, 1), br)


def campaign_corner(g, m, br):
    """Cast corner strap, origin on the corner of the top, the table in -X -Y: a stepped plate let on to the boards, two returns down the edge, the knuckle between them, slotted screws drawn down into their countersinks."""
    k = -.0385
    g.box((k, k, .0010), (.0790, .0790, .0026), br, m, bev=.0009); g.box((k - .0010, k - .0010, .0027), (.0660, .0660, .0014), br, m, bev=.0006)
    g.box((.0014, k, -.0202), (.0036, .0790, .0430), br, m, bev=.0009); g.box((k, .0014, -.0202), (.0790, .0036, .0430), br, m, bev=.0009)
    g.box((.0036, k - .0010, -.0215), (.0014, .0660, .0290), br, m, bev=.0005); g.box((k - .0010, .0036, -.0215), (.0660, .0014, .0290), br, m, bev=.0005)
    g.lathe([(.0001, -.0428), (.0026, -.0424), (.0030, -.0412), (.0030, .0008), (.0024, .0020), (.0001, .0024)], br, 14, m @ T(.0012, .0012, 0))
    screws = [(T(k + a, k + b, .0034), 23 * i + 11) for i, (a, b) in enumerate(((.0225, .0225), (-.0245, .0225), (.0225, -.0245), (-.0245, -.0245)))]
    screws += [(T(.0043, k + a, -.0215) @ Ry(90), 40 * i + 30) for i, a in enumerate((-.022, .020))] + [(T(k + a, .0043, -.0215) @ Rx(-90), 40 * i + 8) for i, a in enumerate((-.022, .020))]
    for q, a in screws:
        g.lathe([(.0054, -.0001), (.0056, .0003), (.0050, .0004), (.0044, -.0004), (.0041, -.0002), (.0038, .0005), (.0024, .0009), (.0001, .0010)], br, 18, m @ q); g.box((0, 0, .0009), (.0070, .0009, .0004), M("trim_black"), m @ q @ Rz(a))


def tea_tray(g, coll, x, y, z):
    """Turned rosewood tray carrying the scanned tea set, glazed celadon."""
    f = M("rosewood")
    g.lathe([(.0001, 0), (.200, 0), (.218, .010), (.224, .034), (.215, .035), (.206, .013), (.0001, .010)], f, 64, T(x, y, z))
    B = HM @ FL @ T(x, y, z + .0115)
    prop("tea_set_01", "INT_teapot", coll, B @ T(.040, -.050, 0) @ Rz(200), h=.190, only=("teapot",))
    for i, (dx, dy, a) in enumerate(((-.115, .090, 40), (-.138, -.026, 150))):
        prop("tea_set_01", f"INT_teacup{i}", coll, B @ T(dx, dy, 0) @ Rz(a), h=.064, only=("cup_small_01",))
        g.lathe([(.0001, .0), (.029, .0)], M("curry"), 24, T(x + dx, y + dy, z + .0115 + .049))


def novel(g, m):
    """A paperback that has been round the building: its glued back rolled and cracked by reading, the cover sprung open at one corner with a dog-ear in it, the pages under it fanned and soft."""
    lift = lambda x, y: .013 * max(0, (x + .02) / .087) ** 2.2 * max(0, (.02 - y) / .11) ** 1.6 + .004 * max(0, x / .067) ** 3
    ear = lambda x, y: .42 * max(0, .021 - (.067 - x) * .9 - (y + .094) * 1.1)      # turned down once and pressed flat again, more or less
    crack = lambda x: sum(d * math.exp(-((x - c) / .0011) ** 2) for c, d in ((-.0590, .0011), (-.0525, .0006), (-.0470, .0004)))      # where it has been bent back
    curl = lambda x, y: .0272 + .0007 * math.sin(x * 60 + 5 * y) + .0005 * math.sin(y * 48 + 1) + lift(x, y) + ear(x, y) - crack(x + .0008 * math.sin(y * 70))
    EDGE = 1 - 96 / 1800                                      # core/art_home.py book: over this V the picture is the cut edge of the pages, under it the cover
    r = np.random.default_rng(12)
    top = lambda x, y: .0258 + .66 * lift(x, y)               # the last page: it follows the cover a good part of the way
    R, n = 27, 13                                             # leaves in bundles, each a little proud or shy of the next, and never level
    out, wave = r.normal(0, .00055, (R, 4)), r.uniform(0, 6.28, (R, 4))
    out[r.random((R, 4)) < .10] += .0011                      # a loose one here and there
    c4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    P, uv = [], []
    for q, (u0, u1) in enumerate(((0, .206), (.206, .5), (.5, .706), (.706, 1))):
        (ax, ay), (bx, by) = c4[q], c4[(q + 1) % 4]
        for i in range(n):
            t = i / n
            row, ur = [], []
            for j in range(R):
                f, e, o = j / (R - 1), .0635, .0905
                x, y = (ax + (bx - ax) * t) * e, (ay + (by - ay) * t) * o
                k = out[j, q] * (1 - t) + out[j, (q + 1) % 4] * t if i else (out[j, q] + out[j, q - 1]) / 2
                k += .00035 * math.sin(40 * (x + y) + wave[j, q])
                x, y = x * (1 + k / e) - .0022 * (f - .5), y * (1 + k / o)      # the block leans with its rolled back
                row.append((x, y, .0013 + (top(x, y) - .0013) * f + .00022 * math.sin(55 * (x - y) + wave[j, 0]) * (0 < j < R - 1))); ur.append((u0 + (u1 - u0) * t, EDGE + (1 - EDGE) * (.04 + .92 * f)))
            P.append(row); uv.append(ur)
    uv.append([(1.0, v) for _, v in uv[0]])
    g.grid(P, M("book"), smooth=False, closed_u=True, uv=uv, M=m)
    xs, ys = np.linspace(-.0640, .0620, 15), np.linspace(-.0902, .0902, 19)
    g.grid([[(x, y, top(x, y) + .0001) for y in ys] for x in xs], M("book"), uv=[[(.30 + .03 * i / 14, EDGE + (1 - EDGE) * .5) for _ in ys] for i in range(15)], M=m, flip=True)      # the top page, where the cover lifts
    xs, ys = np.unique(np.r_[np.linspace(-.0660, .0670, 24), np.linspace(-.0625, -.0445, 16)]), np.linspace(-.0940, .0940, 33)
    nick = lambda x, y: .0010 * max(0, math.sin(61 * y + 2)) ** 6 + .0006 * math.sin(150 * y)      # fore-edge gone soft
    C = [[(x - (nick(x, y) if i == len(xs) - 1 else 0), y - (.0007 * math.sin(83 * x) if abs(y) > .0935 else 0), curl(x, y)) for y in ys] for i, x in enumerate(xs)]
    low = [[(p[0], p[1], p[2] - .0006) for p in row] for row in C]
    g.grid(C, M("book"), uv=[[((x + .066) / .133, EDGE * (y + .094) / .188) for y in ys] for x in xs], M=m, flip=True)
    g.grid(low, M("cardboard"), M=m)
    ring = lambda G: [G[i][0] for i in range(len(xs))] + G[-1][1:] + [G[i][-1] for i in range(len(xs) - 2, -1, -1)] + G[0][-2:0:-1]
    g.grid([ring(low), ring(C)], M("cardboard"), M=m, closed_v=True, flip=True)      # raw edge of the card
    sp_ = []
    for i in range(23):                                       # the back: flat once, now bellied, with the long cracks of a book that has been read lying open
        t = i / 22
        z = .0002 + (curl(-.066, 0) - .0002) * t
        belly = .0034 * math.sin(math.pi * t) ** .75 + .0009 * (t - .5) - .00050 * max(math.exp(-((t - c) / .022) ** 2) for c in (.20, .37, .52, .69, .83))
        sp_.append([(-.0660 - belly * (1 - .28 * (abs(y) / .094) ** 6) + .0003 * math.sin(90 * y + 9 * t), y - math.copysign(.0011 * math.sin(math.pi * t) ** 2, y) * (abs(y) > .093), z + (curl(-.066, y) - curl(-.066, 0)) * t) for y in ys])
    g.grid(sp_, M("book"), uv=[[(.003 + .019 * i / 22, EDGE * (y + .094) / .188) for y in ys] for i in range(23)], M=m, flip=True)      # it is one sheet with the cover: the bare paper outside the printed frame
    for e_ in (0, -1):                                        # glue and mull at head and tail
        g.grid([[row[e_] for row in sp_], [(-.0625, row[e_][1] * .985, row[e_][2]) for row in sp_]], M("cardboard"), M=m, flip=e_ == 0)
    g.box((-.0004, 0, .0006), (.1332, .188, .0010), M("cardboard"), m)


def shell(coll):
    fy0, fy1 = W.FOYER
    lx0, ly0, lx1, ly1 = W.LIVING
    rx0, ry0, rx1, ry1 = W.REAR
    nx0, ny0, nx1, ny1 = W.NOOK
    ox0, ox1 = W.OPENING
    (hr, hl), (ar, al_) = W.HALL_X, W.ARCH_X                  # foyer and arch: right and left ends (interior left is +X)
    win = lambda x: [(x - b, z0 - HZ, x - a, z1 - HZ) for a, z0, b, z1 in W.WINDOWS]
    SC = (1.96, 3.50, .58, 2.12)                              # lattice screen: y0, y1, z0, z1
    g = geo()
    wall(g, (hl, fy1), (hl, fy0)); wall(g, (hr, fy0), (hr, fy1), [(1.05 - fy0, 0, 2.45 - fy0, 2.26)])
    wall(g, (hl, fy0), (hr, fy0), [(hl - XL, 0, hl - XR, W.DOOR_H - .02)]); wall(g, (hr, fy1), (hl, fy1), [(ar - hr, 0, al_ - hr, 2.32)])
    wall(g, (rx1, ry0), (rx0, ry0), [(rx1 - ox1, 0, rx1 - ox0, 2.35), (rx1 - al_, 0, rx1 - ar, 2.32)])
    wall(g, (lx0, ly1), (lx1, ly1), [(ox0 - lx0, 0, ox1 - lx0, 2.35)])
    wall(g, (lx1, ly0), (lx0, ly0), win(lx1))
    wall(g, (lx0, ly0), (lx0, ly1))
    wall(g, (lx1, ly1), (lx1, ly0), [(ly1 - SC[1], SC[2], ly1 - SC[0], SC[3])])
    wall(g, (nx0, ny0), (nx0, ny1), [(SC[0] - ny0, SC[2], SC[1] - ny0, SC[3])])
    wall(g, (nx0, ny1), (nx1, ny1), paper="wallpaper_nook"); wall(g, (nx1, ny1), (nx1, ny0), paper="wallpaper_nook"); wall(g, (nx1, ny0), (nx0, ny0), paper="wallpaper_nook")
    wall(g, (rx0, ry0), (rx0, ry1)); wall(g, (rx0, ry1), (rx1, ry1)); wall(g, (rx1, ry1), (rx1, ry0))
    g.obj("INT_walls", coll, HM)
    g = geo()
    ce, pq = M("ceiling"), M("parquet")
    for x0, y0, x1, y1 in ((hr, fy0, hl, ry0), W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0)):
        g.quad((x0, y0, CL), (x0, y1, CL), (x1, y1, CL), (x1, y0, CL), ce)
    for x0, y0, x1, y1 in (W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0), (lx1, SC[0], nx0, SC[1])):
        g.quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), pq)
    g.quad((hr, fy0 - .10, 0), (hl, fy0 - .10, 0), (hl, ry0, 0), (hr, ry0, 0), M("foyer_tile"))
    oc, dg = M("border_ochre"), M("rosewood")
    for i, (a, w) in enumerate(((.075, .035), (.150, .020))):    # ochre border courses, a hair proud
        for x in (hr + a, hl - a):
            g.box((x, (fy0 + fy1) / 2, .0008), (w, fy1 - fy0 - 2 * a, .0016 + .0002 * i), oc)
        for y in (fy0 + a, fy1 - a):
            g.box(((hr + hl) / 2, y, .0008), (hl - hr - 2 * a + w, w, .0018 + .0002 * i), oc)
    g.box(((ar + al_) / 2, ry0 + .01, .004), (al_ - ar, .07, .010), M("brass"), bev=.003)
    mx, my, nx_, ny_ = .86, .30, 116, 40                       # coir mat with a real, trodden pile
    rr, mc = random.Random(8), .36
    pile = [[(mc - mx / 2 + mx * i / nx_, .47 + my * j / ny_, .009 + (0 if min(i, j, nx_ - i, ny_ - j) == 0 else rr.uniform(.0, .006) - .003 * math.exp(-((i / nx_ - .5) / .22) ** 2))) for j in range(ny_ + 1)] for i in range(nx_ + 1)]
    g.grid(pile, M("coir"), smooth=False); g.box((mc, .47 + my / 2, .0045), (mx, my, .008), M("coir"))
    g.obj("INT_floors", coll, HM)
    g = geo()                                                 # joinery
    casing(g, ar + .02, al_ - .02, (fy1 + ry0) / 2, 2.30); casing(g, ox0, ox1, (ly1 + ry0) / 2, 2.33); casing(g, SC[0], SC[1], (lx1 + nx0) / 2, SC[3] + .02, .14, .09, "y")
    meander_arch(g, (ar + al_) / 2, (fy1 + ry0) / 2, al_ - ar - .16, 2.270)      # stepped fretwork hanging in the foyer arch, its top rail let into the head
    keyed_screen(g, frame(Vector(((lx1 + nx0) / 2, SC[1] - .03, SC[2] + .02)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), SC[1] - SC[0] - .06, SC[3] - SC[2] - .03, 16, 17)
    for x, sx in ((lx1 - .012, -1), (nx0 + .012, 1)):          # base of the screen: three sunk panels between stiles, a bolection round each
        ya, yb, zb = SC[0], SC[1], SC[2]
        rr = M("rosewood")
        g.grain = 2; g.box((x - sx * .006, (ya + yb) / 2, zb / 2), (.014, yb - ya, zb), rr); g.grain = None
        for z, k in ((.045, .09), (zb - .030, .060)):
            g.box((x + sx * .006, (ya + yb) / 2, z), (.034, yb - ya, k), rr, bev=.004)
        w3 = (yb - ya - .060) / 3
        for q in range(4):
            g.box((x + sx * .006, ya + .030 + q * w3, zb / 2 + .015), (.034, .060, zb - .15), rr, bev=.004)
        for q in range(3):
            y0, y1 = ya + .060 + q * w3 + .008, ya + (q + 1) * w3 - .008
            g.tube([(x + sx * .008, y0, .102), (x + sx * .008, y1, .102), (x + sx * .008, y1, zb - .072), (x + sx * .008, y0, zb - .072)], .0085, M("rosewood_mould"), 8, closed=True)
            g.box((x + sx * .001, (y0 + y1) / 2, (zb + .03) / 2), (.010, y1 - y0 - .07, zb - .26), rr, bev=.004)      # raised field
        g.box((x + sx * .012, (ya + yb) / 2, zb + .004), (.052, yb - ya, .022), rr, bev=.005)
    lattice(g, T(5.03, ly1 - .03, .98), .32, 1.36, 3, 12, lambda i, j: True, .008); g.box((5.19, ly1 - .015, 1.66), (.38, .016, 1.44), dg, bev=.004)
    g.obj("INT_joinery", coll, HM)


def partition(coll):
    """The papered right-hand wall of the narrow hall with the door's right casing: a flown set wall (W.FLY)."""
    fy0, fy1 = W.FOYER
    hn, tip = W.HALL_N, W.JAMB - W.LEAF - .006                # wall plane, free edge of the shut leaf
    g = geo()
    wall(g, (hn, fy0), (hn, fy1 - .004)); wall(g, (tip - .10, fy0 + .003), (hn, fy0 + .003))
    f, h = M("rosewood"), W.DOOR_H - .02
    g.box((tip - .026, .407, h / 2 - .02), (.050, .096, h - .05), M("frame_green"), bev=.004); g.box((tip + .008, W.PORCH + .021, h / 2 - .02), (.040, .022, h - .05), M("frame_green"), bev=.002)
    for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):    # moulded architrave, twin of the one on the hinge side
        g.box((tip - .068, fy0 + .006 + t_ / 2, h / 2 + .03), (w_, t_, h + .06), f, bev=.005)
    g.box((hn - .05, (fy0 + fy1) / 2, CL / 2), (.09, fy1 - fy0 - .02, CL), M("trim_black"))      # carcass: lets no street light through
    for i, (a, w) in enumerate(((.075, .035), (.150, .020))):
        g.box((hn + a, (fy0 + fy1) / 2, .0012), (w, fy1 - fy0 - 2 * a, .0018 + .0002 * i), M("border_ochre"))
    plaque(g, T(hn + .003, 1.98, 1.56) @ Rz(90), "fu", .285)
    o = g.obj("HALL_partition", coll)
    root = bpy.data.objects.new("HALL_partition_line", None)
    root.matrix_world = HM
    coll.objects.link(root)
    o.parent = root
    (u0, u1), (d0, d1), h = W.FLY
    key(o, "location", [(1, (0, 0, 0)), (u0, (0, 0, 0)), (u1, (0, 0, h)), (d0, (0, 0, h)), (d1, (0, 0, 0)), (W.FRAMES, (0, 0, 0))])


CORR = W.CORR                                                 # like the chamfered corner outside; turned so the street looks along the letter-box wall


def corridor(coll):
    """The common corridor of the block, running off the right of the foyer on the diagonal: Shot 06 looks straight
    down it from the street."""
    hr = W.HALL_X[0]
    ya, yb, h, S_ = 1.05, 2.45, 2.46, 9.6
    c, s = math.cos(math.radians(CORR)), math.sin(math.radians(CORR))
    A = Vector((hr - .10, ya, 0))
    X_, Y_ = Vector((-s, c, 0)), Vector((c, s, 0))            # along the corridor; across it, left wall to right wall
    wd, s1 = (yb - ya) * s, (yb - ya) * c
    m = frame(A, X_, Y_, Vector((0, 0, 1)))
    g = geo()
    up, dado, sk = M("hall_wall"), M("corridor_dado"), M("rosewood")
    for t, sa in ((0, 0), (wd, s1)):
        o = 1 if t == 0 else -1
        for z0, z1, mt in ((0, 1.18, dado), (1.18, h, up)):
            q = [(sa, t, z0), (S_, t, z0), (S_, t, z1), (sa, t, z1)]
            uv = [(sa, z0), (S_, z0), (S_, z1), (sa, z1)]
            g.quad(*(q if t else q[::-1]), mt, uv if t else uv[::-1], M=m)
        g.box(((sa + S_) / 2, t + o * .006, 1.18), (S_ - sa, .012, .035), M("border_ochre"), m); g.box(((sa + S_) / 2, t + o * .010, .07), (S_ - sa, .020, .14), sk, m, bev=.004)
    g.quad((S_, 0, 0), (S_, wd, 0), (S_, wd, h), (S_, 0, h), up, ((0, 0), (1.4, 0), (1.4, h), (0, h)), M=m)
    g.quad((0, 0, 0), (S_, 0, 0), (S_, wd, 0), (s1, wd, 0), M("foyer_tile"), M=m); g.quad((s1, wd, h), (S_, wd, h), (S_, 0, h), (0, 0, h), M("ceiling"), M=m)
    casing(g, ya + .02, yb - .02, hr - .05, 2.24, .12, .10, "y")

    def flat(x, t, w=.82):                                    # flat door: panelled, chipped green, couplets either side
        o = 1 if t == 0 else -1
        g.box((x, t + o * .010, 1.06), (w + .16, .05, 2.14), sk, m, bev=.006); g.box((x, t + o * .030, 1.03), (w, .03, 2.04), M("door_green_b"), m, bev=.004)
        for z, k in ((.52, .70), (1.48, .86)):
            g.tube([(x - w * .34, t + o * .048, z - k / 2), (x + w * .34, t + o * .048, z - k / 2), (x + w * .34, t + o * .048, z + k / 2), (x - w * .34, t + o * .048, z + k / 2)], .011, M("frame_green"), 6, closed=True, M=m)
        q = [(x + a, t + o * .056, 1.72 + b) for a, b in ((-.075, -.075), (.075, -.075), (.075, .075), (-.075, .075))]
        g.quad(*(q if t else q[::-1]), M("fu"), M=m)
        for s_ in (-1, 1):
            g.box((x + s_ * (w / 2 + .16), t + o * .010, 1.42), (.11, .006, 1.05), M("taxi_red"), m)
    for x, t in ((5.9, wd), (8.1, wd), (3.4, 0), (6.3, 0)):
        flat(x, t)
    g.box((S_ - .015, wd / 2, 1.06), (.05, 1.02, 2.14), sk, m, bev=.006); g.box((S_ - .035, wd / 2, 1.03), (.03, .84, 2.04), M("door_green_b"), m, bev=.004)      # the door at the far end
    for z, k in ((.52, .70), (1.48, .86)):
        g.tube([(S_ - .053, wd / 2 + a, z + b) for a, b in ((-.28, -k / 2), (.28, -k / 2), (.28, k / 2), (-.28, k / 2))], .011, M("frame_green"), 6, closed=True, M=m)
    for i in range(16):                                       # three ranks of letter boxes on the wall the street sees
        x = s1 + .95 + i * .145
        for z in (1.72, 1.485, 1.25):
            g.box((x, wd - .055, z), (.138, .10, .226), M("trim_black"), m, bev=.003); g.box((x, wd - .104, z), (.124, .012, .208), M("mail_brown"), m, bev=.005); g.box((x, wd - .111, z + .066), (.086, .005, .017), M("trim_black"), m); g.box((x, wd - .1125, z + .080), (.092, .009, .005), M("brass"), m, bev=.001); g.box((x, wd - .1110, z + .034), (.046, .003, .020), M("food_white"), m); g.lathe([(.007, 0), (.0001, .005)], M("brass"), 8, m @ T(x + .04, wd - .106, z) @ Rx(90))
        if i % 3 != 1:
            g.quad((x - .032, wd - .1065, 1.20), (x + .030, wd - .1065, 1.20), (x + .030, wd - .1065, 1.29), (x - .032, wd - .1065, 1.29), M("food_white"), M=m)
    g.box((s1 + 3.25, wd - .006, 1.66), (.52, .010, .40), M("cardboard"), m)      # management notices, half torn off
    for i, (dx, dz, w, q) in enumerate(((-.12, .05, .17, .23), (.11, .02, .19, .26), (.02, -.13, .12, .09))):
        g.box((s1 + 3.25 + dx, wd - .012, 1.66 + dz), (w, .002, q), M("food_white"), m @ T(s1 + 3.25 + dx, 0, 1.66 + dz) @ Ry((-3, 4, -7)[i]) @ T(-s1 - 3.25 - dx, 0, -1.66 - dz))
    for z, r_ in ((2.30, .018), (2.24, .011)):
        g.tube([(s1 + .1, wd - .03, z), (S_ - .1, wd - .03, z)], r_, M("pipe_cream"), 8, M=m)
    for x in CORR_LAMPS:                                      # opal bulkheads down the middle
        g.lathe([(.150, h), (.152, h - .018), (.140, h - .026)], M("brass"), 28, m @ T(x, wd / 2, 0)); g.lathe([(.138, h - .020), (.130, h - .060), (.085, h - .092), (.0001, h - .102)], M("shade_corridor"), 28, m @ T(x, wd / 2, 0))
    g.obj("INT_corridor", coll, HM)
    from modules.home import flown
    g = Geo()                                                 # the corridor's own door: shut until the porch set of Shot 06 opens it
    x, yc, w = hr - .10, (ya + yb) / 2, yb - ya - .10
    dg_, fr_ = M("door_green_b"), M("frame_green")
    g.box((x, yc, 1.105), (.040, w, 2.20), dg_, bev=.004)
    for z, k in ((.55, .78), (1.52, .92)):
        for q in (-1, 1):
            g.tube([(x + .022, yc + q * w / 4 - w * .19, z - k / 2), (x + .022, yc + q * w / 4 + w * .19, z - k / 2), (x + .022, yc + q * w / 4 + w * .19, z + k / 2), (x + .022, yc + q * w / 4 - w * .19, z + k / 2)], .011, fr_, 6, closed=True)
    g.box((x + .021, yc, 1.105), (.006, .030, 2.20), fr_, bev=.002)
    flown(g, "HALL_corridor_door", coll, -2.9, stowed_first=False, base=HM @ FL)


def window_room(coll):
    lx0, ly0, lx1, ly1 = W.LIVING
    g = geo()
    coffee_table(g, T(3.62, 1.52, 0), .88, 1.10, .42)
    table_relief(coll, T(3.62, 1.52, 0), .88, 1.10, .42)
    tea_tray(g, coll, 3.70, 1.36, .421)
    novel(g, T(3.36, 1.76, .4215) @ Rz(-66) @ S(1.32))
    g.obj("INT_table", coll, HM)
    g = geo()
    P = [[(2.30 + 2.05 * i / 40, 1.16 + 1.50 * j / 30, .006 + .003 * math.sin(i * .7 + j * .4)) for j in range(31)] for i in range(41)]
    g.grid(P, M("rug"), uv=[[(i / 40, j / 30) for j in range(31)] for i in range(41)])
    g.obj("INT_rug", coll, HM)
    g = geo()
    F = lambda x, y, a: T(x, y, 0) @ Rz(a)                    # furniture fronts face local -Y
    cabinet(g, F(5.19, 1.28, -90), 1.14, .38, .84, [(.24, "ddd"), (.76, "cccc")], legs=.10)
    cabinet(g, F(4.14, 3.27, 0), .56, .42, 1.12, [(.22, "d"), (.25, "d"), (.25, "d"), (.28, "cc")], legs=.05)
    ginger_jar(g, 5.18, 1.71, .842, .32, "porcelain")
    for i, (c, y_, a, h) in enumerate((("23", 1.535, 0, .215), ("41", 1.500, 0, .205), ("15", 1.468, 1, .225), ("47", 1.434, 0, .200), ("62", 1.395, -9, .210))):      # scanned cloth-bound books, the last one leaning
        prop("decorative_book_set_01", f"INT_book_{i}", coll, HM @ FL @ T(5.18, y_, .842) @ Rz(-90) @ Ry(-a), h=h, only=(f"book_hardcover_01_cover{c}",))
    g.lathe([(.0001, 0), (.058, 0), (.060, .024), (.056, .028), (.0001, .030)], M("brass"), 28, T(5.12, 1.345, .842))
    radio(g, F(5.19, 1.10, -90) @ T(0, 0, .842))
    pot(g, 4.05, 3.27, 1.122, .085, .14); prop("calathea_orbifolia_01", "INT_calathea_chest", coll, HM @ FL @ T(4.05, 3.27, 1.235) @ Rz(40), h=.27, only=("_a",))
    g.box((4.28, 3.27, 1.155), (.17, .13, .066), M("mail_brown"), bev=.006); g.box((4.28, 3.27, 1.176), (.174, .134, .008), M("brass"))
    scroll(g, frame(Vector((lx1 - .004, 1.24, 1.52)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), .368, .630, "scroll")      # from the armchair: wire and tack in the picture, wallpaper over them, and 24 pixels of air between its foot and the tallest book
    sconce_down(g, T(4.80, ly1, 1.64))
    g.obj("INT_window_room", coll, HM)
    if BULBS:
        lamp_bulbs(coll, "INT_living_lamp")
    g = geo()
    for x, y, w, d, h in ((3.86, .52, .44, .40, .56), (1.88, .56, .52, .42, .84)):
        g.box((x, y, h - .012), (w, d, .024), M("rosewood"), bev=.006); g.box((x, y, h - .075), (w - .05, d - .05, .10), M("rosewood"), bev=.004); g.box((x, y, .18), (w - .08, d - .08, .018), M("rosewood"), bev=.004)
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.box((x + sx * (w / 2 - .03), y + sy * (d / 2 - .03), h / 2 - .02), (.034, .034, h - .03), M("rosewood"), bev=.005)
        ring_pull(g, T(x, y + d / 2 - .024, h - .068) @ Rz(180), .018)
        table_lamp(g, x + .02, y, h, "shade_silk" if x > 3 else "shade_silk_win")      # the one by the armchair; the one in the window, which the street sees
    sweet = [(.0001, 0)] + [tuple(q) for part in ([(.043, 0), (.0475, .0035), (.0545, .012), (.0580, .022), (.0578, .032), (.0560, .0395)], [(.0565, .0410), (.0560, .0430), (.0500, .0470), (.0400, .0510), (.0290, .0541), (.0180, .0562), (.0095, .0573)], [(.0078, .0582), (.0078, .0598), (.0098, .0630), (.0102, .0660), (.0084, .0688), (.0045, .0700), (.0002, .0702)]) for q in sp(part, 6)]
    g.lathe(sweet, M("porcelain_c"), 96, T(3.74, .62, .56))      # sweet bowl: belly, lid and knob each turned in one smooth curve, so the edge of the lamp's shadow runs round it unbroken
    easy_chair(g, coll, T(2.80, .715, 0) @ Rz(194))
    prop("chinese_stool", "INT_plant_stool", coll, HM @ FL @ T(4.84, .56, 0) @ Rz(6), h=.34)
    pot(g, 4.84, .56, .34, .150, .23); palm(g, 4.84, .56, .53)
    for i, (dx, dy, a, k) in enumerate(((.07, .02, 20, .30), (-.06, .06, 170, .27), (.0, -.07, 280, .24))):
        prop("calathea_orbifolia_01", f"INT_calathea_{i}", coll, HM @ FL @ T(4.84 + dx, .56 + dy, .525) @ Rz(a), h=k, only=(("_a",), ("_b",), ("_c",))[i])
    g.obj("INT_easychair_plant", coll, HM)
    g = geo()                                                 # the seat the film opens in
    g.lathe([(.150, CL), (.152, CL - .018), (.140, CL - .026)], M("brass"), 28, T(3.25, 1.95, 0)); g.lathe([(.138, CL - .020), (.130, CL - .062), (.085, CL - .094), (.0001, CL - .104)], M("shade_globe"), 28, T(3.25, 1.95, 0))
    armchair(g, T(*W.SEAT["centre"], 0) @ Rz(90))
    g.obj("INT_viewer_chair", coll, HM)
    g = geo()
    fx, fy, fh = W.SEAT["feet"][0] + .03, W.SEAT["hip"][1], W.SEAT["stool"]   # low footstool under his boots
    g.box((fx, fy, fh - .014), (.30, .46, .028), M("rosewood"), bev=.008); g.box((fx, fy, fh - .045), (.25, .41, .036), M("rosewood"), bev=.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box((fx + sx * .115, fy + sy * .19, (fh - .03) / 2), (.034, .034, fh - .03), M("rosewood"), bev=.005)
    g.obj("INT_footstool", coll, HM)
    # seen through the street window in Shot 06: framed landscape on the far wall
    g = geo()
    scroll(g, frame(Vector((1.63, ly1 - .004, 1.70)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), .60, .42, "landscape")      # centred on its strip of wall: the opening to the kitchen starts at 2.15
    g.obj("INT_window_view", coll, HM)
    g = geo()                                                 # dining nook
    x, y = 6.57, 3.08                                        # on the line from the armchair through the opening of the screen
    f = M("rosewood")
    g.lathe([(.0001, .745), (.40, .745), (.41, .735), (.40, .720), (.0001, .715)], f, 44, T(x, y, 0)); g.lathe([(.045, .72), (.035, .50), (.055, .30), (.04, .12), (.17, .03), (.18, 0)], f, 24, T(x, y, 0))
    for by, a in ((3.32, -38), (2.68, 38)):                   # two bentwood chairs, bows towards whoever looks in, seats turned 38 degrees to the table
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        bent_chair(g, T(6.02 + .2 * c, by + .2 * s, 0) @ Rz(a + 90) @ S(.93))
    vase(g, x, y, .746, .20); twigs(g, x, y, .905, 5, 19, .24, 1.35)
    scroll(g, frame(Vector((7.346, 3.32, 1.38)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), .88, .40, "landscape_nook", hung=False)
    zl = 1.585                                               # the lamp hangs low over the table, in front of the top of the painting
    g.cyl((x, y, zl + .16), (x, y, CL), .0036, M("cable"), 6); g.lathe([(.05, CL - .03), (.045, CL)], M("brass"), 20, T(x, y, 0))
    g.lathe([(.0001, .172), (.010, .170), (.013, .140), (.024, .134), (.026, .116), (.036, .110), (.052, .092), (.054, .084), (.050, .080)], M("brass_dull"), 32, T(x, y, zl)); d_ = geo(); d_.lathe([(.0001, -.056), (.020, -.058), (.022, -.062), (.020, -.066), (.012, -.072), (.009, -.082), (.004, -.088), (.0001, -.096)], M("brass_dull"), 32, T(x, y, zl))
    d_.obj("INT_nook_finial", coll, HM).visible_shadow = False      # a finial under the globe, small: the lamplight falls past it onto the blossom and the table
    g.lathe([(.0001, -.030), (.022, -.022), (.029, .004), (.022, .032), (.012, .050)], M("lamp_core"), 20, T(x, y, zl))
    n = 168                                                  # fourteen-lobed blown globe, amber glass, squat as a pumpkin
    P = []
    for i in range(n):
        a, row = 2 * math.pi * i / n, []
        for t in np.linspace(0, 1, 26):
            b_ = math.sin(math.pi * t)
            rr = (.050 + .056 * max(b_, 0) ** .62 - .036 * t ** 5) * (1 + .055 * abs(math.sin(7 * a)) ** .8 * b_)
            row.append((rr * math.cos(a), rr * math.sin(a), .086 - .150 * t))
        P.append(row)
    q_ = geo(); q_.grid(P, M("shade_amber"), closed_u=True, M=T(x, y, zl), uv=[[(i / n, t) for t in np.linspace(0, 1, 26)] for i in range(n + 1)])
    q_.obj("INT_nook_shade", coll, HM).visible_shadow = False      # thin glass: it glows, it does not hold the light back
    yp, zp = 3.315, 1.742                                    # picture lamp: a short half-round brass trough tucked against the wall over the frame, where the pendant hides it from the armchair
    g.lathe([(.013, 0), (.011, .006), (.0001, .007)], M("brass"), 16, T(7.349, yp, zp + .008) @ Ry(-90)); g.cyl((7.346, yp, zp + .008), (7.334, yp, zp + .008), .0045, M("brass"), 8)
    g.grid([[(7.322 + .014 * math.cos(a), yp + .056 * q, zp + .014 * math.sin(a)) for a in np.linspace(-.35, 3.6, 12)] for q in np.linspace(-1, 1, 5)], M("brass"))
    g.obj("INT_nook", coll, HM)


def plaque(g, m, art, q=.27):
    """Red diamond New Year paper on a card three millimetres thick, hung on its corner."""
    m = m @ Ry(45)
    g.box((0, -.0015, 0), (2 * q * .72, .003, 2 * q * .72), M("taxi_red"), m)
    g.quad((-q * .715, -.0036, -q * .715), (q * .715, -.0036, -q * .715), (q * .715, -.0036, q * .715), (-q * .715, -.0036, q * .715), M(art), M=m)


def clear_of(P, tree, gap=.004, rounds=6):
    """A sheet (grid of points) lifted off a solid wherever it lies in it or closer than `gap`, along the solid's own surface, then smoothed so the lift leaves no dents."""
    P = np.array(P, float)
    for _ in range(rounds):
        lift = np.zeros_like(P)
        for i, j in np.ndindex(P.shape[:2]):
            at, n, _, d = tree.find_nearest(Vector(P[i, j]))
            s = (Vector(P[i, j]) - at).dot(n)
            if s < gap:
                lift[i, j] = np.array(n) * (gap * 1.15 - s)
        if not lift.any():
            break
        P += lift
    return P


def unpierced(P, tree, step=.0008, rounds=40):
    """The same sheet once more, square by square: wherever a square of it still cuts the solid between its corners, those corners go up by a hair, until none does."""
    from mathutils.bvhtree import BVHTree
    P = np.array(P, float)
    a, b = P.shape[:2]
    fs = [(i * b + j, (i + 1) * b + j, (i + 1) * b + j + 1, i * b + j + 1) for i in range(a - 1) for j in range(b - 1)]
    for _ in range(rounds):
        hit = {q for q, _ in BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), fs).overlap(tree)}
        if not hit:
            return P
        V = P.reshape(-1, 3)
        for i in {i for q in hit for i in fs[q]}:
            V[i] += np.array(tree.find_nearest(Vector(V[i]))[1]) * step
    raise RuntimeError(f"{len(hit)} squares of lace still in the wood")


def runner(g, m, w, d, over):
    """A lace cloth on a chest: flat over the top, round its front edge, then hanging `over` metres down outside it. Local: X along the front edge, Y from that edge
    to the back, Z up from the wood. The scalloped hem is what hangs."""
    L0 = d - .010
    P, uv, L = [], [], L0 + .018 + over
    for i in range(49):
        x = -1 + i / 24
        row, ur = [], []
        for s in np.r_[np.linspace(0, L0, 22), np.linspace(L0 + .003, L0 + .018, 6), np.linspace(L0 + .024, L, 12)]:
            if s <= L0:
                y, z = d - s, .0019
            elif s <= L0 + .018:
                a = (s - L0) / .018 * math.pi / 2
                y, z = .010 - .0145 * math.sin(a), .0019 - .0145 * (1 - math.cos(a))
            else:
                t = (s - L0 - .018) / over
                y, z = -.0045 - t * (.0010 + .0016 * math.sin(x * w * 48) + .0010 * math.sin(x * w * 21 + 1)), -.0126 - (s - L0 - .018)      # wet-blocked cotton: it hangs close, with hardly a ripple
            row.append((x * w / 2, min(y, -.0040) if s > L0 + .018 else y, z)); ur.append((i / 48, .92 * (1 - s / L)))
        P.append(row); uv.append(ur)
    g.grid(P, M("lacework"), M=m, uv=uv)


def foyer(coll):
    hr, hw = W.HALL_X
    g = geo()
    yc = 2.05
    cabinet(g, T(hw - .150, yc, 0) @ Rz(-90), .54, .27, .86, [(.22, "d"), (.25, "d"), (.26, "d"), (.27, "d")], legs=.03, cups=True)
    x, y, z = hw - .155, yc + .07, .862                        # key dish, tin, jade ashtray, lace runner
    runner(g, T(hw - .300, yc + .05, .861) @ Rz(-90), .36, .27, .055)
    g.lathe([(.0001, .004), (.045, .004), (.080, .020), (.086, .026), (.080, .023), (.044, .009), (.0001, .008)], M("porcelain"), 36, T(x - .02, y + .12, z + .002))
    for a in (20, 75, 160):
        k = T(x - .01, y + .12, z + .014) @ Rz(a)
        g.tube([(.010 * math.cos(q), .010 * math.sin(q), 0) for q in np.linspace(0, 6.283, 14, endpoint=False)], .0018, M("brass"), 5, closed=True, M=k @ T(-.02, 0, 0)); g.box((.012, 0, 0), (.045, .004, .0025), M("brass"), k); g.box((.030, .004, 0), (.008, .006, .0022), M("brass"), k)
    g.lathe([(.0001, 0), (.058, 0), (.060, .004), (.060, .108), (.062, .110), (.062, .128), (.055, .134), (.008, .136), (.010, .146), (.0001, .148)], M("porcelain_b"), 48, T(x + .055, y - .19, z + .003) @ S(.86))
    gl_ = T(x - .045, y - .10, z + .003)                       # heavy pressed-glass ashtray, fluted, three rests in the rim
    A_ = [[((r_ + (.0016 * math.cos(18 * a) if 1 < k_ < 5 else 0)) * math.cos(a), (r_ + (.0016 * math.cos(18 * a) if 1 < k_ < 5 else 0)) * math.sin(a), h_ - (.008 * max(0, math.cos(3 * a) - .93) / .07 if k_ in (4, 5) else 0)) for k_, (r_, h_) in enumerate(((.0001, 0), (.040, 0), (.046, .004), (.053, .022), (.055, .030), (.048, .031), (.039, .014), (.034, .010), (.0001, .010)))] for a in np.linspace(0, 2 * math.pi, 145)]
    g.grid(A_, M("jade_glass"), M=gl_)
    g.tube([(.006, .004, .0125), (.030, .020, .0155), (.047, .031, .0300)], .0038, M("food_white"), 10, M=gl_); g.tube([(.0465, .0307, .0298), (.056, .037, .0355)], .0039, M("cardboard"), 10, M=gl_)
    ux, uy = hw - .355, 1.605                                   # straight porcelain cylinder for the umbrella
    g.lathe([(.0001, .02), (.092, .02), (.098, 0), (.104, .004), (.104, .030), (.101, .040), (.101, .515), (.107, .525), (.107, .545), (.098, .548), (.094, .53), (.094, .05), (.0001, .04)], M("porcelain_stand"), 56, T(ux, uy, 0))
    g.tube([(ux - .02, uy + .02, .04), (ux + .02, uy + .01, .60), (ux + .030, uy + .005, .78)], .006, M("alu"), 10); g.tube(sp([(ux + .030, uy + .005, .74), (ux + .032, uy + .004, .86), (ux + .026, uy - .012, .900), (ux + .010, uy - .036, .915), (ux - .006, uy - .058, .900), (ux - .012, uy - .068, .868)]), .0105, M("bakelite"), 14); g.lathe([(.0125, 0), (.0130, .004), (.0130, .022), (.0118, .026)], M("brass"), 16, T(ux + .030, uy + .005, .735))
    P = []                                                    # eight gores furled round the shaft, held by their strap: drawn tight at the ferrule in the stand, loose in deep pleats at the hem under the crook
    for i in range(97):
        a = 2 * math.pi * i / 96
        row = []
        for t in np.linspace(0, 1, 22):
            tw = a + 1.5 * t
            belly = .012 + .034 * math.sin(math.pi * min(1, .22 + .74 * (1 - t))) * (1 - .38 * math.exp(-((t - .60) / .05) ** 2))
            rr = belly * (1 + .22 * abs(math.sin(4 * tw)) ** .7 * t ** .5) + .0022 * math.sin(11 * a + 9 * t)
            row.append((ux - .018 + .046 * t + rr * math.cos(a), uy + .018 - .012 * t + rr * math.sin(a), .10 + .62 * t + .010 * math.cos(8 * tw) * t ** 3))
        P.append(row)
    g.tube([(ux - .018 + .046 * .6 + .0265 * math.cos(q), uy + .018 - .012 * .6 + .0265 * math.sin(q), .472) for q in np.linspace(0, 2 * math.pi, 28, endpoint=False)], .0036, M("trim_black"), 6, closed=True)
    g.grid(P, M("umb_foyer"))
    g.obj("INT_foyer_console", coll, HM)
    g = geo()
    sconce_down(g, T(hw, 1.81, 1.66) @ Rz(-90))
    g.lathe([(.150, CL), (.152, CL - .018), (.140, CL - .026)], M("brass"), 28, T(-1.36, 1.35, 0)); g.lathe([(.138, CL - .020), (.130, CL - .060), (.085, CL - .092), (.0001, CL - .102)], M("shade_corridor"), 28, T(-1.36, 1.35, 0))
    plaque(g, T(-1.745, W.FOYER[0] + .003, 1.56) @ Rz(180) @ S(1, 1, 1.20), "fu", .195)      # beside the wide opening: 2.6 cm of wallpaper left between its points and the architrave (x -1.52) on one side, the corner on the other
    drop_bowl(g, .36, 1.95)
    g.obj("INT_foyer_lights", coll, HM)
    lamp_bulbs(coll, "INT_foyer_lamp")


def rear_room(coll):
    rx0, ry0, rx1, ry1 = W.REAR
    g = geo()                                                 # radio cabinet and landscape left of the arch
    cabinet(g, T(1.58, 3.87, 0) @ Rz(180), .80, .36, .78, [(1.0, "cc")], legs=.16)
    runner(g, T(1.58, 4.065, .781) @ Rz(180), .70, .36, .095)
    ginger_jar(g, 1.82, 3.86, .784, .30); radio(g, T(1.43, 3.87, .784) @ Rz(180))
    scroll(g, frame(Vector((1.58, ry0 + .004, 1.60)), Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))), .62, .46, "landscape", hung=False)
    m = T(1.46, 5.56, -.035) @ Rz(222)                             # cane chair with a floral cushion
    prop("chinese_armchair", "INT_yoke_chair", coll, HM @ FL @ T(1.46, 5.56, 0) @ Rz(222), h=1.13)      # Ming yoke-back armchair, scanned; the floral cushion is his
    pts = [[(x, y, .47 + .045 * max(0, (1 - abs(x / .18) ** 3) * (1 - abs(y / .18) ** 3)) ** .5) for y in np.linspace(-.18, .18, 9)] for x in np.linspace(-.18, .18, 9)]
    g.grid(pts, M("fabric"), uv=[[(p[0], p[1]) for p in r] for r in pts], M=m)
    g.obj("INT_rear_left", coll, HM)
    g = geo()
    P = [[(.90 + 1.4 * i / 20, 4.20 + 1.0 * j / 16, .005 + .002 * math.sin(i + j)) for j in range(17)] for i in range(21)]
    g.grid(P, M("rug"), uv=[[(i / 20, j / 16) for j in range(17)] for i in range(21)])
    g.obj("INT_rug_rear", coll, HM)
    g = geo()
    g.lathe([(.075, CL), (.080, CL - .02), (.072, CL - .035)], M("brass"), 32, T(.9, 5.2, 0)); g.lathe([(.125, CL - .035), (.120, CL - .075), (.085, CL - .115), (.030, CL - .135), (.0001, CL - .138)], M("shade_milk"), 36, T(.9, 5.2, 0))
    g.obj("INT_rear_bowl", coll, HM)
    g = geo()                                                 # the long back wall, passed on the way out and home
    X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    for x, w, h, art in ((.42, .46, .92, "scroll"), (1.32, .92, .54, "landscape")):
        scroll(g, frame(Vector((x, ry1 - .004, 1.66)), X_, Y_, Z_), w, h, art)
    g.obj("INT_rear_scrolls", coll, HM)
    # antiques round the rear room, passed on the walk from the armchair to the arch
    prop("chinese_cabinet", "INT_cabinet", coll, HM @ FL @ T(2.60, 7.70, 0), h=2.08)
    prop("chinese_commode", "INT_commode", coll, HM @ FL @ T(4.13, 5.75, 0) @ Rz(-90), w=1.75)
    prop("chinese_screen_panels", "INT_screen", coll, HM @ FL @ T(3.62, 7.62, 0) @ Rz(8), h=1.66)
    prop("potted_plant_01", "INT_rear_plant", coll, HM @ FL @ T(4.13, 6.10, .79) @ Rz(70), h=.62, only=("stem", "pot_01_pot", "plant_01_pot", "leaves"))
    prop("ceramic_vase_01", "INT_vase_white", coll, HM @ FL @ T(4.13, 5.35, .79), h=.36)
    prop("chinese_tea_table", "INT_tea_table", coll, HM @ FL @ T(3.45, 6.75, 0) @ Rz(20), h=.46)
    # --- kitchenette along the -X wall
    g = geo()
    y0, y1, xf = ry0 + .02, 7.30, rx0 + .62
    rw, br, st = M("rosewood"), M("brass"), M("stainless")
    U = T((rx0 + xf) / 2, (y0 + y1) / 2, 0) @ Rz(90)
    cabinet(g, U, y1 - y0, xf - rx0, .86, [(.24, "ddddddd"), (.76, "cccccccc")], legs=.02, top=.010, mat="rosewood_k")
    g.box(((rx0 + xf) / 2 + .012, (y0 + y1) / 2, .882), (xf - rx0 + .035, y1 - y0 + .01, .044), M("terrazzo"), bev=.019)
    ZW = 1.68                                                 # underside of the wall units
    hb = ZW + .02 - .904
    g.quad((rx0 + .006, y0 - .02, .904), (rx0 + .006, y1, .904), (rx0 + .006, y1, ZW + .02), (rx0 + .006, y0 - .02, ZW + .02), M("mosaic_green"), ((0, 0), (y1 - y0, 0), (y1 - y0, hb), (0, hb)))
    g.quad((xf - .02, y0 - .014, .904), (rx0, y0 - .014, .904), (rx0, y0 - .014, ZW + .02), (xf - .02, y0 - .014, ZW + .02), M("mosaic_green"), ((0, 0), (.6, 0), (.6, hb), (0, hb)))
    V = T(rx0 + .175, y0 + .38, ZW) @ Rz(90)                  # wall units: reeded glass doors, then an open shelf of tins
    cabinet(g, V, .76, .35, .80, [(1.0, "gg")], legs=0.0, top=.012)
    for z in (ZW + .03, ZW + .36, ZW + .78):
        g.box((rx0 + .165, y0 + 1.72, z), (.33, 1.88, .026), rw, bev=.004)
    g.box((rx0 + .165, y0 + 2.66, ZW + .41), (.33, .026, .78), rw, bev=.004)
    for q_, (yy, r, h, c) in enumerate(((.88, .064, .18, "stainless"), (1.30, .056, .15, "enamel_cream"), (1.62, .06, .16, "stainless"))):
        g.lathe([(.0001, 0), (r, 0), (r, h), (r * 1.04, h + .006), (r * 1.04, h + .026), (.0001, h + .032)], M(c), 28, T(rx0 + .17, y0 + yy, ZW + .044))
    prop("brass_pot_02", "INT_shelf_pot", coll, HM @ FL @ T(rx0 + .17, y0 + 2.30, ZW + .044) @ Rz(80), h=.125)      # the preserving pan
    for yy, w_, h_ in ((1.09, .22, .17), (1.94, .24, .17)):
        q_ = T(rx0 + .18, y0 + yy, ZW + .044) @ Rz(45)         # square tea caddies with round lids, lithographed tin rubbed bright on the arrises
        a_ = w_ * .60
        g.lathe([(.0001, 0), (a_, 0), (a_ + .002, .004), (a_, .008), (a_, h_ - .016), (a_ - .006, h_ - .006), (.050, h_)], M("tin_floral"), 4, q_, smooth=False)
        g.lathe([(.050, h_), (.052, h_ + .003), (.052, h_ + .020), (.047, h_ + .025), (.0001, h_ + .027)], M("brass_dull"), 36, q_)
        for z_ in (.006, h_ - .012):
            g.lathe([(a_ + .0012, z_ - .003), (a_ + .0026, z_), (a_ + .0012, z_ + .003)], M("brass_dull"), 4, q_, smooth=False)
    for q_, yy in enumerate((.92, .92, .92, 1.52, 1.52, 2.14, 2.14, 2.14)):      # upper shelf: nested bowls and a row of jars standing back in the shadow
        g.lathe([(.0001, .010), (.032, .010), (.032, 0), (.036, 0), (.064, .030), (.082, .064), (.078, .064), (.058, .034), (.0001, .018)], M("porcelain" if yy == 1.52 else "porcelain_c"), 40, T(rx0 + .19, y0 + yy, ZW + .374 + .026 * (q_ if q_ < 3 else q_ - 3 if q_ < 5 else q_ - 5)))
    for yy, h_, c_ in ((1.16, .19, "porcelain_b"), (1.32, .15, "clay_pot"), (1.78, .21, "porcelain"), (1.95, .16, "stainless"), (2.42, .18, "porcelain_b")):
        g.lathe([(.0001, 0), (.052, 0), (.058, h_ * .15), (.060, h_ * .7), (.046, h_ * .86), (.048, h_ * .90), (.044, h_), (.0001, h_ * 1.05)], M(c_), 36, T(rx0 + .15, y0 + yy, ZW + .374))
    g.box((rx0 + .270, y0 + .74, ZW - .012), (.062, 1.26, .024), M("enamel_cream"), bev=.004); g.box((rx0 + .270, y0 + .74, ZW - .028), (.040, 1.18, .012), M("tube_kitchen"))      # strip lamp under the wall units (L_kitchen_strip)
    # hanging rail: pans, skimmer, ladle, towel
    zr, xr = 1.545, rx0 + .055
    g.cyl((xr, y0 + .10, zr), (xr, y0 + 2.45, zr), .0075, br, 10)
    for yy in (.12, .86, 1.62, 2.42):
        g.cyl((rx0, y0 + yy, zr), (xr, y0 + yy, zr), .008, br, 8)

    def hook(yy):
        g.tube([(xr, y0 + yy, zr + .008), (xr + .008, y0 + yy, zr), (xr + .004, y0 + yy, zr - .03), (xr + .014, y0 + yy, zr - .038), (xr + .018, y0 + yy, zr - .028)], .0024, br, 6)
    for yy in (.17, .40, .66, .885, 1.30):
        hook(yy)
    ir = M("cast_iron")                                       # iron wok, black with seasoning, hung by its loop with the hollow to the room
    w = T(xr + .012, y0 + .40, zr - .205) @ Ry(90)
    g.lathe([(.0001, -.052), (.045, -.047), (.090, -.030), (.125, -.004), (.146, .024), (.150, .026), (.149, .021), (.128, -.009), (.092, -.036), (.046, -.053), (.0001, -.058)], ir, 56, w)
    g.tube(sp([(xr + .036, y0 + .40 - .022, zr - .060), (xr + .036, y0 + .40 - .020, zr - .036), (xr + .034, y0 + .40, zr - .028), (xr + .036, y0 + .40 + .020, zr - .036), (xr + .036, y0 + .40 + .022, zr - .060)]), .0050, ir, 8)
    g.lathe([(.0001, 0), (.016, 0), (.017, .010), (.010, .030), (.008, .13), (.011, .20), (.0001, .204)], M("bamboo"), 14, T(xr + .010, y0 + .17, zr - .26)); g.box((xr + .010, y0 + .17, zr - .30), (.012, .060, .10), M("bamboo"), bev=.004)      # rice paddle
    y_ = y0 + .66                                             # perforated skimmer
    k_ = T(xr + .010, y_, zr - .345) @ Ry(90)
    g.lathe([(.0001, -.016), (.030, -.012), (.055, .000), (.064, .010), (.067, .010), (.064, .006), (.056, -.004), (.030, -.0165), (.0001, -.020)], st, 40, k_)
    for q, n in ((0, 1), (.017, 7), (.034, 13), (.050, 19)):
        for a in range(n):
            t = a * 2 * math.pi / n
            g.lathe([(.0040, .0), (.0001, .0003)], M("trim_black"), 8, k_ @ T(q * math.cos(t), q * math.sin(t), -.0150 + .0145 * (q / .055) ** 2 + .0010))
    g.tube([(xr + .018, y_, zr - .282), (xr + .012, y_, zr - .20), (xr + .008, y_, zr - .035)], [.0050, .0042, .0036], st, 10)
    for off, len_, sh in ((.0, .385, 0), (.014, .330, 1.7)):      # tea towel caught up by its loop on one hook: gathered at the top, falling open in deep soft folds, front lap longer than the back
        P, uv = [], []
        for i in range(61):
            u = -1 + i / 30
            row = []
            for t in np.linspace(0, 1, 34):
                hw_ = .010 + .076 * min(1, t * 1.25) ** .62 + .006 * t
                fold = (.0165 * math.sin(u * 7.6 + sh + .9 * t) + .0075 * math.sin(u * 15 + 2 * sh - 1.6 * t)) * (.40 + .60 * min(1, t * 2.2)) * (1 - .30 * t)
                row.append((xr + .026 - off + fold, y0 + .885 + u * hw_ + .012 * t * t, zr - .034 - len_ * t * (1 - .055 * u * u) - .020 * t * math.sin(u * 2.2 + sh) - .012 * (1 - t) * abs(u)))
            P.append(row)
        g.grid(P, M("cotton_towel"))
        for t0 in (.72, .765, .81, .855):                     # woven stripes, carried round every fold
            n_ = lambda t: int(round(t * 33))
            j_ = n_(t0)
            nm_ = lambda i: np.array((1, 0, 0))
            for sd in (.0012, -.0012):
                g.grid([[(p[j_][0] + sd, p[j_][1], p[j_][2] + d) for d in ((.0042, -.0042) if t0 != .765 else (.0020, -.0020))] for p in P], M("taxi_red"))
    g.tube([(xr + .020, y0 + .877, zr - .046), (xr + .016, y0 + .880, zr - .020), (xr + .020, y0 + .891, zr - .044)], .0018, M("cotton_towel"), 6)
    # counter: stock pots, chopsticks, soy crock, rice bowl
    zc = .904
    cx = rx0 + .35
    prop("brass_pot_01", "INT_pot", coll, HM @ FL @ T(cx - .05, y0 + .12, zc), h=.21)
    r_ = random.Random(3)
    g.lathe([(.0001, 0), (.056, 0), (.058, .006), (.056, .012), (.056, .178), (.059, .186), (.054, .186), (.052, .012), (.0001, .010)], M("porcelain_b"), 48, T(cx + .13, y0 + .24, zc))
    for i in range(17):
        a, k = r_.uniform(0, 6.283), r_.uniform(.012, .044)
        g.cyl((cx + .13 + k * .6 * math.cos(a), y0 + .24 + k * .6 * math.sin(a), zc + .02), (cx + .13 + k * 1.35 * math.cos(a), y0 + .24 + k * 1.35 * math.sin(a), zc + .27 + r_.uniform(-.01, .02)), .0036, M("bamboo"), 6)
    g.lathe([(.0001, 0), (.040, 0), (.052, .030), (.050, .066), (.034, .082), (.040, .086), (.036, .094), (.010, .100), (.012, .110), (.0001, .114)], M("clay_pot"), 28, T(cx - .06, y0 + .37, zc))
    g.lathe([(.0001, .010), (.034, .010), (.034, 0), (.038, 0), (.070, .034), (.090, .070), (.092, .074), (.086, .072), (.064, .036), (.0001, .018)], M("porcelain_c"), 64, T(cx + .14, y0 + .435, zc))
    # twin-knob gas ring, blue flame, clay kettle
    m = T(cx + .06, W.STOVE_Y, zc) @ Rz(90)
    en = M("stove_enamel")
    g.box((0, 0, .052), (.33, .28, .080), en, m, bev=.012); g.box((0, -.139, .092), (.334, .006, .010), M("steel_rust"), m, bev=.002); g.box((0, 0, .094), (.29, .24, .006), st, m, bev=.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.lathe([(.014, 0), (.012, .014)], M("trim_black"), 12, m @ T(sx * .14, sy * .115, 0))
        g.lathe([(.034, 0), (.034, .004), (.030, .006), (.029, .024), (.025, .030), (.0001, .031)], M("bakelite"), 32, m @ T(sx * .080, -.141, .052) @ Rx(90)); g.box((sx * .080, -.180, .052), (.013, .026, .056), M("bakelite"), m, bev=.005); g.box((sx * .080, -.1935, .072), (.003, .002, .012), M("food_white"), m)
    g.lathe([(.056, .097), (.056, .110), (.046, .113), (.0001, .113)], M("cast_iron"), 28, m)
    for i in range(4):
        g.box((0, 0, .121), (.21, .010, .010), M("cast_iron"), m @ Rz(45 * i + 22), bev=.002)
    for q_, (r0, r1, h_) in enumerate(((.055, .069, .024), (.048, .058, .018))):      # two soft skirts of flame
        P = [[((r0 + (r1 - r0) * t ** .7) * math.cos(a), (r0 + (r1 - r0) * t ** .7) * math.sin(a), .108 + h_ * t) for t in np.linspace(0, 1, 10)] for a in np.linspace(0, 2 * math.pi, 145)]
        g.grid(P, M("flame_blue"), M=m, uv=[[(i / 144 + .13 * q_, t) for t in np.linspace(0, 1, 10)] for i in range(145)])
    pb, pc_ = M("porcelain_b"), M("porcelain_c")
    for q_, (dy, rr) in enumerate(((0, 1.0), (.0, .97))):      # rice bowls stacked by the ring
        g.lathe([(.0001, .010), (.036, .010), (.036, 0), (.041, 0), (.074, .036), (.094, .076), (.0965, .080), (.090, .078), (.068, .038), (.0001, .018)], pc_, 72, T(cx + .10, W.STOVE_Y + .345, zc + .034 * q_) @ S(rr))
    g.lathe([(.0001, 0), (.070, 0), (.074, .006), (.078, .05), (.080, .13), (.077, .170), (.070, .180), (.070, .184), (.0001, .184)], pb, 64, T(cx - .05, W.STOVE_Y + .54, zc)); g.lathe([(.074, .182), (.076, .190), (.070, .206), (.040, .216), (.012, .219), (.010, .226), (.017, .236), (.010, .245), (.0001, .247)], pb, 56, T(cx - .05, W.STOVE_Y + .54, zc))
    g.lathe([(.0001, 0), (.050, 0), (.066, .024), (.070, .060), (.060, .092), (.046, .104), (.050, .108), (.046, .116), (.014, .124), (.012, .134), (.017, .141), (.0001, .146)], M("clay_pot"), 48, T(cx + .12, W.STOVE_Y + .60, zc))
    g.lathe([(.0001, 0), (.056, 0), (.058, .004), (.058, .150), (.061, .152), (.061, .176), (.055, .182), (.0001, .184)], M("tin_floral"), 44, T(cx - .10, W.STOVE_Y + .74, zc))
    g.lathe([(.0001, .004), (.060, .004), (.098, .016), (.112, .022), (.110, .025), (.060, .010), (.0001, .010)], pc_, 64, T(cx + .13, W.STOVE_Y + .82, zc))
    k = m @ T(0, 0, .127)
    cp = M("clay_pot")
    g.lathe([(.0001, 0), (.066, 0), (.070, .003)] + [tuple(q) for q in sp([(.070, .003), (.092, .017), (.108, .042), (.1125, .066), (.106, .090), (.088, .110), (.064, .1205), (.052, .1225)], 9)] + [(.050, .1200)], cp, 112, k)
    g.lathe([(.0565, .1215), (.0570, .1245)] + [tuple(q) for q in sp([(.0555, .1275), (.046, .1340), (.030, .1405), (.0135, .1445), (.0085, .1475), (.0105, .1535), (.0145, .1590), (.0130, .1650), (.0070, .1685), (.0004, .1692)], 7)], cp, 80, k)
    g.tube(sp([(.088, 0, .050), (.106, 0, .058), (.124, 0, .071), (.140, 0, .090), (.153, 0, .112), (.160, 0, .118)], 8), np.interp(np.linspace(0, 1, 41), (0, .3, .6, .88, 1), (.0250, .0190, .0135, .0098, .0108)), cp, 28, M=k @ Rz(150), caps=False)
    for sx in (-1, 1):
        g.lathe([(.012, 0), (.013, .012), (.008, .018), (.0001, .019)], cp, 12, k @ Rz(60) @ T(sx * .080, 0, .104) @ Ry(sx * 40))
    hd = [(-.088 * math.cos(q_) * (1 + .10 * math.sin(q_)), 0, .112 + .118 * math.sin(q_)) for q_ in np.linspace(0, math.pi, 25)]      # smooth bail, cane-wrapped over the crown
    g.tube(hd, .0042, br, 10, M=k @ Rz(60)); g.tube(hd[6:19], .0085, M("bamboo"), 12, M=k @ Rz(60))
    for q_ in range(6, 19):
        g.lathe([(.0088, -.0016), (.0096, 0), (.0088, .0016)], M("bamboo"), 12, k @ Rz(60) @ T(*hd[q_]) @ Ry(90 - math.degrees(math.pi * q_ / 24)))
    g.obj("INT_kitchenette", coll, HM)


def build(coll):
    shell(coll)
    partition(coll)
    corridor(coll)
    foyer(coll)
    rear_room(coll)
    window_room(coll)
