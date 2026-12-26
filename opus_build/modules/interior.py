"""#408 inside: tiled foyer behind the green door, fretwork arch, rear room with
kitchenette, window room and the dining nook behind a stepped lattice screen.

Frontage space (see modules/home.py): +X = interior left when facing the street,
+Y = into the building; z is measured from the finished floor.
"""
import math, random
import numpy as np
from mathutils import Vector
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame
from core.mats import M
from core.props import prop
from modules.home import HM, HZ, DW

FL = T(0, 0, HZ)
CL, RAIL = W.CEIL, .90


def geo():
    g = Geo()
    g.M = FL
    return g


def wall(g, a, b, holes=(), h=CL, wains=True, red=False):
    """Papered wall over panelled dado, room on the right hand of a->b.
    holes: (s0, z0, s1, z1) along the wall."""
    A, B = Vector((*a, 0)), Vector((*b, 0))
    d = (B - A).normalized()
    Mw, w = frame(A, d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1))), (B - A).length
    rw = M("rosewood_red")
    g.rect_wall(w, h, list(holes), M("wallpaper") if wains else M("ceiling"), Mw)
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
        g.box((c, -.009, RAIL / 2), (L, .018, RAIL), rw, Mw)
        for z, k, t in ((.075, .15, .036), (RAIL - .085, .10, .030)):
            g.box((c, -t / 2, z), (L, t, k), rw, Mw, bev=.004)
        n = max(1, round(L / .47))
        for i in range(n + 1):
            g.box((x0 + L * i / n + (.032 if i == 0 else -.032 if i == n else 0), -.015, .48), (.064, .030, .68), rw, Mw, bev=.003)
        for i in range(n):                                    # moulded field inside every bay
            p0, p1 = x0 + L * i / n + .058, x0 + L * (i + 1) / n - .058
            if p1 - p0 > .06:
                g.tube([(p0, -.022, .185), (p1, -.022, .185), (p1, -.022, .735), (p0, -.022, .735)], .010, rw, 6, closed=True, M=Mw)
        for z, k, t in ((RAIL - .018, .026, .034), (RAIL + .006, .030, .056), (RAIL + .028, .014, .036)):     # chair rail
            g.box((c, -t / 2, z), (L, t, k), rw, Mw, bev=.005)
    g.box((w / 2, -.022, h - .035), (w, .044, .07), M("ceiling"), Mw, bev=.012); g.box((w / 2, -.012, h - .095), (w, .024, .026), rw if wains else M("ceiling"), Mw, bev=.004)


def lattice(g, m, w, h, nx, nz, solid, r=.0105, mat="rosewood"):
    """Chinese stepped lattice in local XZ (origin lower left). solid(i, j) marks cells
    that carry pattern; bars run where the pinwheel tiling changes piece."""
    cx, cz, mt = w / nx, h / nz, M(mat)
    PIN = ((1, 1, 2), (4, 0, 2), (4, 3, 3))

    def pid(i, j):
        if not (0 <= i < nx and 0 <= j < nz):
            return ("edge",)
        if not solid(i, j):
            return ("open",)
        ii = i if i < nx / 2 else nx - 1 - i                  # mirrored about the centre line
        a, b = divmod(ii, 3), divmod(j, 3)
        return (i < nx / 2, a[0], b[0], PIN[b[1]][a[1]] if (a[0] + b[0]) % 2 == 0 else PIN[a[1]][b[1]] + 9)
    for i in range(nx + 1):
        for j in range(nz + 1):
            for hor in (0, 1):
                p, q = (pid(i, j), pid(i, j - 1)) if hor else (pid(i, j), pid(i - 1, j))
                if p == q or (("open",) in (p, q) and ("edge",) in (p, q)) or (hor and i == nx) or (not hor and j == nz):
                    continue
                k = 1.45 if ("open",) in (p, q) or ("edge",) in (p, q) else 1.0
                c = ((i + .5) * cx, 0, j * cz) if hor else (i * cx, 0, (j + .5) * cz)
                g.box(c, (cx + 2 * r * k, .034 * k, 2 * r * k) if hor else (2 * r * k, .034 * k - .0016, cz - 2 * r * k), mt, m, bev=.003)


def casing(g, x0, x1, y, h, t=.16, w=.12, ax="x"):
    """Moulded lining round an opening through a partition centred on y."""
    f = M("rosewood")
    box = (lambda c, s: g.box(c, s, f, bev=.008)) if ax == "x" else (lambda c, s: g.box((c[1], c[0], c[2]), (s[1], s[0], s[2]), f, bev=.008))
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
    f = M(mat)
    g.box((0, 0, (h + legs) / 2), (w - .02, d - .02, h - legs - .001), f, m, bev=.004)
    g.box((0, 0, h - top / 2 + .001), (w + .03, d + .03, top), f, m, bev=.008)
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
                g.tube([(x - cw / 2 + .032, y - .017, z - .030), (x + cw / 2 - .032, y - .017, z - .030), (x + cw / 2 - .032, y - .017, z - k + .030), (x - cw / 2 + .032, y - .017, z - k + .030)], .0048, f, 6, closed=True, M=m)
            if cups:
                g.lathe([(.030, 0), (.028, .010), (.018, .019), (.0001, .022)], M("brass"), 16, m @ T(x, y - .016, z - k / 2 + .01) @ Rx(90) @ S(1.1, .62, 1), a0=0, a1=180)
            else:
                px = x if c == "d" else x + (cw / 2 - .045) * (1 if i % 2 == 0 else -1)
                ring_pull(g, m @ T(px, y - .016, z - (k * .42 if c != "d" else k / 2 - .012)), .020 if c == "d" else .030)
        z -= k


def jar(g, x, y, z, h=.30, stand=True):
    p = M("porcelain")
    r = h * .36
    if stand:
        g.lathe([(r * .70, 0), (r * .78, .008), (r * .74, .022), (r * .80, .030), (.0001, .030)], M("rosewood"), 24, T(x, y, z)); z += .030
    g.lathe([(.0001, 0), (r * .60, 0), (r * .62, h * .05), (r * .80, h * .20), (r * 1.0, h * .48), (r * .98, h * .60), (r * .74, h * .76), (r * .50, h * .80), (r * .48, h * .84)], p, 40, T(x, y, z))
    g.lathe([(r * .56, h * .82), (r * .60, h * .86), (r * .52, h * .93), (r * .20, h * .97), (r * .10, h * .99), (r * .14, h * 1.03), (.0001, h * 1.07)], p, 30, T(x, y, z))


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
    g.grid(P, M("shade_milk"), M=m @ T(0, -.205, 0))


def table_lamp(g, x, y, z):
    br = M("brass")
    g.box((x, y, z + .022), (.125, .125, .044), br, bev=.008)
    g.lathe([(.040, .044), (.046, .055), (.022, .072), (.018, .10), (.040, .15), (.052, .20), (.040, .255), (.018, .285), (.014, .30), (.022, .315), (.012, .335), (.010, .42)], br, 30, T(x, y, z))
    n = 132
    P = [[((.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.cos(2 * math.pi * i / n), (.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.sin(2 * math.pi * i / n), .375 + .225 * t) for t in np.linspace(0, 1, 7)] for i in range(n)]
    g.grid(P, M("shade_silk"), closed_u=True, M=T(x, y, z), smooth=False)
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


def palm(g, x, y, z, seed=4):
    r = random.Random(seed)
    m = M("palm_leaf")
    for i in range(17):
        a, L, u = i * 2.4 + r.uniform(-.3, .3), r.uniform(.52, .88), r.uniform(1.4, 2.2)
        if math.sin(a) < -.35:                                # window side: grow up, not through the glass
            L, u = L * .55, 2.1
        st = np.array([(x + math.cos(a) * L * .72 * t ** 1.35, y + math.sin(a) * L * .72 * t ** 1.35, z + L * (u * t - .85 * t ** 2.4)) for t in np.linspace(0, 1, 22)])
        g.tube(st, [.0055 * (1 - .7 * t) for t in np.linspace(0, 1, 22)], M("leaf_green"), 5)
        for k in range(7, 22):
            tn = st[min(21, k + 1)] - st[k - 1]
            tn /= np.linalg.norm(tn)
            sd = np.cross(tn, (0, 0, 1)); sd /= max(np.linalg.norm(sd), 1e-6)
            l = .235 * math.sin(math.pi * (k - 5.5) / 18) ** .7 * (L / .85)
            for s in (-1, 1):
                d = sd * s * .80 + tn * .62
                p1, p2 = st[k] + d * l * .55 + np.array((0, 0, -.004)), st[k] + d * l + np.array((0, 0, -.20 * l - .02))
                w = np.cross(d, (0, 0, 1)); w = w / np.linalg.norm(w) * .0085
                g.add([st[k], p1 - w, p2, p1 + w], [(0, 1, 2, 3)], m)


def pot(g, x, y, z, r, h):
    g.lathe([(.0001, 0), (r * .66, 0), (r * .70, h * .08), (r * .94, h * .55), (r * .98, h * .86), (r * 1.10, h * .90), (r * 1.10, h), (r * .96, h), (r * .94, h * .84), (.0001, h * .82)], M("porcelain"), 40, T(x, y, z))


def twigs(g, x, y, z, seed, n=9, L=.34):
    r = random.Random(seed)
    for i in range(n):
        a, b = r.uniform(0, 6.283), r.uniform(.15, .55)
        P = [(x + math.cos(a) * b * L * t + r.uniform(-.008, .008), y + math.sin(a) * b * L * t + r.uniform(-.008, .008), z + L * t * r.uniform(.94, 1.06)) for t in np.linspace(0, 1, 7)]
        g.tube(P, .0016, M("twig"), 4)
        for p in P[2:]:
            for _ in range(2):
                k = r.uniform(.005, .009)
                g.lathe([(.0001, -k), (k, 0), (.0001, k)], M("blossom_dry"), 7, T(p[0] + r.uniform(-.012, .012), p[1] + r.uniform(-.012, .012), p[2] + r.uniform(-.008, .008)))


def radio(g, m):
    """Bakelite-and-walnut table set, front -Y."""
    g.box((0, 0, .105), (.40, .17, .21), M("rosewood"), m, bev=.030); g.box((0, -.086, .122), (.335, .006, .105), M("radio_cloth"), m, bev=.003)
    for i in range(11):
        g.box((0, -.090, .076 + i * .0093), (.335, .004, .0018), M("brass"), m)
    g.box((0, -.087, .048), (.20, .006, .030), M("dial"), m, bev=.002); g.box((.01, -.0915, .048), (.0016, .003, .026), M("taxi_red"), m)
    for x in (-.145, .145):
        g.lathe([(.020, 0), (.020, .012), (.017, .018), (.0001, .018)], M("brass"), 20, m @ T(x, -.086, .048) @ Rx(90))
    g.box((0, 0, .006), (.38, .15, .012), M("trim_black"), m)


def armchair(g, m):
    """Show-wood easy chair: bent arms, tapestry seat and back, lace antimacassar, cushion. Front -Y."""
    f, c = M("rosewood"), M("fabric")
    for sx in (-1, 1):
        x = sx * .335
        g.tube([(x, -.36, 0), (x, -.37, .30), (x, -.375, .50), (x, -.33, .575), (x, -.22, .600), (x, .10, .585), (x, .30, .555), (x, .36, .45), (x, .40, .02)], [.022, .024, .028, .034, .036, .034, .030, .026, .022], f, 10, M=m)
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
    P = [[(x, y, .1365 + .004 * math.sin(x * 40) * (y < .36)) for y in np.linspace(.22, .575, 9)] for x in np.linspace(-.235, .235, 13)]
    g.grid(P, M("lacework"), M=bk, uv=[[(i / 12, .30 + .70 * j / 8) for j in range(9)] for i in range(13)])
    P, uv = [], []
    for i in range(15):
        u = -1 + i / 7
        P.append([(u * .205, v * .205, .062 * max(0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** .55) for v in np.linspace(-1, 1, 15)]); uv.append([(u * .205, v * .205) for v in np.linspace(-1, 1, 15)])
    cm = m @ T(.10, .16, .565) @ Rz(12) @ Rx(62)
    g.grid(P, M("cushion"), uv=uv, M=cm); g.grid(P, M("cushion"), uv=uv, M=cm @ S(1, 1, -.6), flip=False)


def bent_chair(g, m):
    f = M("teak_bent")
    g.lathe([(.0001, .455), (.185, .455), (.195, .447), (.195, .430), (.0001, .428)], f, 28, m)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g.tube([(c * .15, s * .15, .43), (c * .19, s * .19, 0)], .0125, f, 8, M=m)
    g.tube([(-.17, .10, .45), (-.185, .17, .70), (-.13, .20, .88), (0, .21, .93), (.13, .20, .88), (.185, .17, .70), (.17, .10, .45)], .0135, f, 8, M=m); g.tube([(-.10, .14, .45), (-.11, .18, .68), (0, .195, .80), (.11, .18, .68), (.10, .14, .45)], .0095, f, 8, M=m)
    g.tube([(.155 * math.cos(a), .155 * math.sin(a), .24) for a in np.linspace(0, 6.283, 24, endpoint=False)], .008, f, 6, closed=True, M=m)


def coffee_table(g, m, w, l, h):
    f, br = M("rosewood"), M("brass")
    g.box((0, 0, h - .022), (w, l, .044), f, m, bev=.008); g.box((0, 0, h - .075), (w - .05, l - .05, .075), f, m, bev=.006); g.box((0, 0, .11), (w - .12, l - .12, .022), f, m, bev=.005)
    g.tube([(-w / 2 + .06, -l / 2 + .06, h), (w / 2 - .06, -l / 2 + .06, h), (w / 2 - .06, l / 2 - .06, h), (-w / 2 + .06, l / 2 - .06, h)], .0026, f, 6, closed=True, M=m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box((sx * (w / 2 - .045), sy * (l / 2 - .045), h / 2 - .03), (.062, .062, h - .06), f, m, bev=.008)
            x, y = sx * (w / 2 - .030), sy * (l / 2 - .030)       # brass campaign corners
            g.box((x, y, h + .0012), (.066, .066, .003), br, m, bev=.001); g.box((sx * (w / 2 + .0012), y, h - .022), (.003, .066, .040), br, m); g.box((x, sy * (l / 2 + .0012), h - .022), (.066, .003, .040), br, m)
            for q in ((.018, .018), (-.018, .018), (.018, -.018)):
                g.lathe([(.0035, .0025), (.0001, .0042)], br, 8, m @ T(x + sx * q[0], y + sy * q[1], h))


def tea_set(g, x, y, z):
    c, f = M("celadon"), M("rosewood")
    g.lathe([(.0001, 0), (.165, 0), (.178, .010), (.182, .030), (.174, .031), (.168, .013), (.0001, .010)], f, 48, T(x, y, z))
    p = (x + .035, y - .045, z + .012)
    g.lathe([(.0001, 0), (.040, 0), (.044, .006), (.070, .028), (.080, .055), (.072, .082), (.046, .098), (.040, .100)], c, 40, T(*p)); g.lathe([(.042, .099), (.040, .106), (.020, .113), (.008, .116), (.011, .124), (.0001, .131)], c, 28, T(*p))
    d = Rz(118)
    g.tube([(.068, 0, .040), (.100, 0, .052), (.118, 0, .078), (.132, 0, .098)], [.017, .013, .0095, .0080], c, 12, M=T(*p) @ d, caps=False); g.tube([(-.066, 0, .080), (-.105, 0, .092), (-.128, 0, .066), (-.108, 0, .034), (-.072, 0, .030)], .0075, c, 10, M=T(*p) @ d)
    for q in ((x - .098, y + .070), (x - .115, y - .020)):
        g.lathe([(.0001, .004), (.020, .004), (.021, 0), (.025, 0), (.030, .016), (.034, .046), (.0365, .050), (.032, .048), (.027, .014), (.0001, .010)], c, 30, T(*q, z + .012)); g.lathe([(.0001, .036), (.0305, .036)], M("curry"), 20, T(*q, z + .012))


def novel(g, m):
    g.box((0, 0, .014), (.128, .182, .024), M("food_white"), m, bev=.002); g.box((0, 0, .0265), (.134, .188, .0014), M("cardboard"), m); g.box((-.067, 0, .014), (.0014, .188, .026), M("cardboard"), m)
    g.quad((-.067, -.094, .0276), (.067, -.094, .0276), (.067, .094, .0276), (-.067, .094, .0276), M("book"), M=m)


def shell(coll):
    fy0, fy1 = W.FOYER
    lx0, ly0, lx1, ly1 = W.LIVING
    rx0, ry0, rx1, ry1 = W.REAR
    nx0, ny0, nx1, ny1 = W.NOOK
    ox0, ox1 = W.OPENING
    hw = W.HALL_HW
    win = lambda x: [(x - b, z0 - HZ, x - a, z1 - HZ) for a, z0, b, z1 in W.WINDOWS]
    SC = (1.96, 3.50, .42, 2.12)                              # lattice screen: y0, y1, z0, z1
    g = geo()
    wall(g, (hw, fy1), (hw, fy0)); wall(g, (-hw, fy0), (-hw, fy1))
    wall(g, (hw, fy0), (-hw, fy0), [(hw - DW, 0, hw + DW, W.DOOR_H - .02)])
    wall(g, (rx1, ry0), (rx0, ry0), [(rx1 - ox1, 0, rx1 - ox0, 2.35), (rx1 - hw, 0, rx1 + hw, 2.32)])
    wall(g, (lx0, ly1), (lx1, ly1), [(ox0 - lx0, 0, ox1 - lx0, 2.35)])
    wall(g, (lx1, ly0), (lx0, ly0), win(lx1))
    wall(g, (lx0, ly0), (lx0, ly1))
    wall(g, (lx1, ly1), (lx1, ly0), [(ly1 - SC[1], SC[2], ly1 - SC[0], SC[3])])
    wall(g, (nx0, ny0), (nx0, ny1), [(SC[0] - ny0, SC[2], SC[1] - ny0, SC[3])])
    wall(g, (nx0, ny1), (nx1, ny1)); wall(g, (nx1, ny1), (nx1, ny0)); wall(g, (nx1, ny0), (nx0, ny0))
    wall(g, (rx0, ry0), (rx0, ry1)); wall(g, (rx0, ry1), (rx1, ry1)); wall(g, (rx1, ry1), (rx1, ry0))
    g.obj("INT_walls", coll, HM)
    g = geo()
    ce, pq = M("ceiling"), M("parquet")
    for x0, y0, x1, y1 in ((-hw, fy0, hw, ry0), W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0)):
        g.quad((x0, y0, CL), (x0, y1, CL), (x1, y1, CL), (x1, y0, CL), ce)
    for x0, y0, x1, y1 in (W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0), (lx1, SC[0], nx0, SC[1])):
        g.quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), pq)
    g.quad((-hw, fy0 - .10, 0), (hw, fy0 - .10, 0), (hw, ry0, 0), (-hw, ry0, 0), M("foyer_tile"))
    oc, dg = M("border_ochre"), M("rosewood")
    for i, (a, w) in enumerate(((.075, .035), (.150, .020))):    # ochre border courses, a hair proud
        for x in (-hw + a, hw - a):
            g.box((x, (fy0 + fy1) / 2, .0008), (w, fy1 - fy0 - 2 * a, .0016 + .0002 * i), oc)
        for y in (fy0 + a, fy1 - a):
            g.box((0, y, .0008), (2 * hw - 2 * a + w, w, .0018 + .0002 * i), oc)
    g.box((0, ry0 + .01, .004), (2 * hw, .07, .010), M("brass"), bev=.003)
    g.box((0, .98, .006), (.76, .44, .011), M("coir"), bev=.004)
    g.obj("INT_floors", coll, HM)
    g = geo()                                                 # joinery
    casing(g, -hw + .02, hw - .02, (fy1 + ry0) / 2, 2.30); casing(g, ox0, ox1, (ly1 + ry0) / 2, 2.33); casing(g, SC[0], SC[1], (lx1 + nx0) / 2, SC[3] + .02, .14, .09, "y")
    w = 2 * hw - .16                                          # stepped fretwork hanging in the foyer arch
    nx, nz = 14, 5
    lattice(g, T(-w / 2, (fy1 + ry0) / 2, 2.24 - .098 * nz), w, .098 * nz, nx, nz, lambda i, j: (nz - 1 - j) < 2 or (min(i, nx - 1 - i) < 1) or (min(i, nx - 1 - i) < 3 and (nz - 1 - j) < 3), .0095)
    n2, m2 = 12, 15                                           # the lattice screen with its stepped picture opening

    def screen(i, j):
        a, b = min(i, n2 - 1 - i), min(j, m2 - 1 - j)
        return not (a >= 2 and b >= 2 and (a - 2) + (b - 2) >= 2)
    lattice(g, frame(Vector(((lx1 + nx0) / 2, SC[1] - .03, SC[2] + .02)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), SC[1] - SC[0] - .06, SC[3] - SC[2] - .03, n2, m2, screen, .0095)
    for x in (lx1 - .012, nx0 + .012):
        g.box((x, (SC[0] + SC[1]) / 2, .21), (.024, SC[1] - SC[0], .42), M("rosewood_red"), bev=.004)
        for q in range(3):
            y0 = SC[0] + .06 + q * .49
            sx = -1 if x < 5.45 else 1
            g.tube([(x + sx * .014, y0, .07), (x + sx * .014, y0 + .42, .07), (x + sx * .014, y0 + .42, .36), (x + sx * .014, y0, .36)], .009, M("rosewood_red"), 6, closed=True)
    lattice(g, T(5.03, ly1 - .03, .98), .32, 1.36, 3, 12, lambda i, j: True, .008); g.box((5.19, ly1 - .015, 1.66), (.38, .016, 1.44), dg, bev=.004)
    g.obj("INT_joinery", coll, HM)


def window_room(coll):
    lx0, ly0, lx1, ly1 = W.LIVING
    g = geo()
    coffee_table(g, T(3.36, 1.40, 0), .88, 1.06, .42)
    tea_set(g, 3.52, 1.30, .421)
    novel(g, T(3.22, 1.64, .4215) @ Rz(-72))
    P = [[(1.95 + 2.05 * i / 40, 1.10 + 1.50 * j / 30, .006 + .003 * math.sin(i * .7 + j * .4)) for j in range(31)] for i in range(41)]
    g.grid(P, M("rug"), uv=[[(i / 40, j / 30) for j in range(31)] for i in range(41)])
    g.obj("INT_table_rug", coll, HM)
    g = geo()
    F = lambda x, y, a: T(x, y, 0) @ Rz(a)                    # furniture fronts face local -Y
    cabinet(g, F(5.19, 1.28, -90), 1.14, .38, .84, [(.24, "ddd"), (.76, "cccc")], legs=.10)
    cabinet(g, F(4.14, 3.27, 0), .56, .42, 1.12, [(.22, "d"), (.25, "d"), (.25, "d"), (.28, "cc")], legs=.05)
    prop("antique_ceramic_vase_01", "INT_vase_sideboard", coll, HM @ FL @ T(5.18, 1.71, .842), h=.34)
    for i, (w, h, c) in enumerate(((.030, .20, "cardboard"), (.026, .21, "mail_brown"), (.034, .19, "cardboard"), (.022, .20, "border_ochre"))):
        g.box((5.18, 1.52 - i * .034, .842 + h / 2), (.14, w, h), M(c), bev=.002)
    g.lathe([(.0001, 0), (.058, 0), (.060, .024), (.056, .028), (.0001, .030)], M("brass"), 28, T(5.12, 1.345, .842))
    radio(g, F(5.19, 1.10, -90) @ T(0, 0, .842))
    pot(g, 4.05, 3.27, 1.122, .085, .14); leafy(g, 4.05, 3.27, 1.24, 15, .25, 3)
    g.box((4.28, 3.27, 1.155), (.17, .13, .066), M("mail_brown"), bev=.006); g.box((4.28, 3.27, 1.176), (.174, .134, .008), M("brass"))
    scroll(g, frame(Vector((lx1 - .004, 1.22, 1.55)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), .56, 1.02, "scroll")
    sconce(g, T(4.80, ly1, 1.72))
    g.obj("INT_window_room", coll, HM)
    g = geo()
    for x, y, w, d, h in ((3.86, .52, .44, .40, .56), (2.02, .56, .56, .42, .84)):
        g.box((x, y, h - .012), (w, d, .024), M("rosewood"), bev=.006); g.box((x, y, h - .075), (w - .05, d - .05, .10), M("rosewood"), bev=.004); g.box((x, y, .18), (w - .08, d - .08, .018), M("rosewood"), bev=.004)
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.box((x + sx * (w / 2 - .03), y + sy * (d / 2 - .03), h / 2 - .02), (.034, .034, h - .03), M("rosewood"), bev=.005)
        ring_pull(g, T(x, y + d / 2 - .024, h - .068) @ Rz(180), .018)
        table_lamp(g, x + .02, y, h)
    g.lathe([(.0001, 0), (.045, 0), (.058, .020), (.056, .040), (.030, .054), (.008, .058), (.010, .066), (.0001, .070)], M("porcelain"), 28, T(3.74, .62, .56))
    armchair(g, T(2.86, .70, 0) @ Rz(171))
    g.lathe([(.0001, .34), (.17, .34), (.18, .33), (.17, .31), (.0001, .305)], M("rosewood"), 30, T(4.98, .62, 0))
    for a in range(4):
        c, s = math.cos(a * 1.571 + .78), math.sin(a * 1.571 + .78)
        g.tube([(4.98 + c * .13, .62 + s * .13, .31), (4.98 + c * .155, .62 + s * .155, .16), (4.98 + c * .13, .62 + s * .13, 0)], .014, M("rosewood"), 8)
    pot(g, 4.98, .62, .34, .150, .23); palm(g, 4.98, .62, .53)
    g.obj("INT_easychair_plant", coll, HM)
    g = geo()                                                 # the seat the film opens in
    armchair(g, T(*W.SEAT["centre"], 0) @ Rz(90))
    g.obj("INT_viewer_chair", coll, HM)
    # seen through the street window in Shot 06: framed landscape on the far wall
    g = geo()
    scroll(g, frame(Vector((1.50, ly1 - .004, 1.72)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), .74, .50, "landscape")
    g.obj("INT_window_view", coll, HM)
    g = geo()                                                 # dining nook
    x, y = 6.30, 2.74
    f = M("rosewood")
    g.lathe([(.0001, .745), (.43, .745), (.44, .735), (.43, .720), (.0001, .715)], f, 44, T(x, y, 0)); g.lathe([(.045, .72), (.035, .50), (.055, .30), (.04, .12), (.17, .03), (.18, 0)], f, 24, T(x, y, 0))
    bent_chair(g, T(x - .02, y + .52, 0) @ Rz(0)); bent_chair(g, T(x - .02, y - .52, 0) @ Rz(180))
    prop("antique_ceramic_vase_01", "INT_vase_nook", coll, HM @ FL @ T(x, y, .746), h=.20); twigs(g, x, y, .90, 5, 11, .30)
    scroll(g, frame(Vector((7.346, y, 1.52)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), 1.24, .66, "landscape")
    g.cyl((x, y, 1.92), (x, y, CL), .004, M("cable"), 6); g.lathe([(.05, CL - .03), (.045, CL)], M("brass"), 20, T(x, y, 0)); g.lathe([(.016, 1.92), (.034, 1.89), (.030, 1.86)], M("brass"), 20, T(x, y, 0))
    n = 56
    P = [[((.034 + .125 * math.sin(math.pi * min(1, t * .62 + .02)) ** .8) * (1 + .03 * math.cos(14 * 2 * math.pi * i / n)) * math.cos(2 * math.pi * i / n), (.034 + .125 * math.sin(math.pi * min(1, t * .62 + .02)) ** .8) * (1 + .03 * math.cos(14 * 2 * math.pi * i / n)) * math.sin(2 * math.pi * i / n), 1.86 - .16 * t) for t in np.linspace(0, 1, 10)] for i in range(n)]
    g.grid(P, M("shade_milk"), closed_u=True, M=T(x, y, 0))
    g.obj("INT_nook", coll, HM)


def foyer(coll):
    hw = W.HALL_HW
    g = geo()
    cabinet(g, T(hw - .150, 2.37, 0) @ Rz(-90), .58, .27, .82, [(.22, "d"), (.25, "d"), (.26, "d"), (.27, "d")], legs=.03, cups=True)
    x, y, z = hw - .155, 2.44, .822                            # key dish, tin, jade ashtray, lace runner
    P = [[(hw - .30 + .30 * i / 6 - .008, 2.10 + .54 * j / 10, z + .002 - (.05 if i == 0 else 0)) for j in range(11)] for i in range(7)]
    g.grid(P, M("lacework"), uv=[[(j / 10, .35 + .65 * (1 - i / 6)) for j in range(11)] for i in range(7)])
    g.lathe([(.0001, .004), (.045, .004), (.080, .020), (.086, .026), (.080, .023), (.044, .009), (.0001, .008)], M("porcelain"), 36, T(x, y - .20, z + .002))
    for a in (20, 75, 160):
        k = T(x + .01, y - .20, z + .014) @ Rz(a)
        g.tube([(.010 * math.cos(q), .010 * math.sin(q), 0) for q in np.linspace(0, 6.283, 14, endpoint=False)], .0018, M("brass"), 5, closed=True, M=k @ T(-.02, 0, 0)); g.box((.012, 0, 0), (.045, .004, .0025), M("brass"), k); g.box((.030, .004, 0), (.008, .006, .0022), M("brass"), k)
    g.lathe([(.0001, 0), (.058, 0), (.060, .004), (.060, .108), (.062, .110), (.062, .128), (.055, .134), (.008, .136), (.010, .146), (.0001, .148)], M("porcelain"), 32, T(x, y + .02, z + .003))
    g.lathe([(.0001, .006), (.040, .006), (.056, .026), (.060, .030), (.052, .030), (.038, .012), (.0001, .011)], M("jade_glass"), 24, T(x - .01, y - .06, z + .003))
    ux, uy = hw - .355, 1.990                                  # umbrella stand
    prop("antique_ceramic_vase_01", "INT_umbrella_stand", coll, HM @ FL @ T(ux, uy, 0), h=.56)
    g.tube([(ux - .02, uy + .02, .04), (ux + .02, uy + .01, .60), (ux + .030, uy + .005, .78)], .006, M("lamp_black"), 8); g.tube([(ux + .030, uy + .005, .78), (ux + .032, uy + .004, .87), (ux + .020, uy - .020, .905), (ux, uy - .045, .895), (ux - .006, uy - .052, .86)], .0095, M("lamp_black"), 10)
    P = []
    for i in range(33):
        a = 2 * math.pi * i / 32
        P.append([(ux - .018 + .046 * t + (.014 + .030 * math.sin(math.pi * min(1, .25 + .72 * (1 - t))) + .007 * math.cos(8 * a) * (1 - t)) * math.cos(a), uy + .018 - .012 * t + (.014 + .030 * math.sin(math.pi * min(1, .25 + .72 * (1 - t))) + .007 * math.cos(8 * a) * (1 - t)) * math.sin(a), .10 + .62 * t) for t in np.linspace(0, 1, 9)])
    g.grid(P, M("umb_black"))
    g.obj("INT_foyer_console", coll, HM)
    g = geo()
    sconce(g, T(hw, 1.98, 1.58) @ Rz(-90) @ S(.88))
    q = .30                                                    # fu, hung on its corner
    m = T(-hw + .012, 1.28, 1.60) @ Rz(90) @ Ry(45)
    g.box((0, -.004, 0), (2 * q * .72, .010, 2 * q * .72), M("taxi_red"), m); g.quad((-q * .715, -.0095, -q * .715), (q * .715, -.0095, -q * .715), (q * .715, -.0095, q * .715), (-q * .715, -.0095, q * .715), M("fu"), M=m)
    g.lathe([(.075, CL), (.080, CL - .02), (.072, CL - .035)], M("brass"), 32, T(0, 2.75, 0)); g.lathe([(.125, CL - .035), (.120, CL - .075), (.085, CL - .115), (.030, CL - .135), (.0001, CL - .138)], M("shade_milk"), 36, T(0, 2.75, 0)); g.lathe([(.13, CL - .030), (.134, CL - .040), (.125, CL - .045)], M("brass"), 36, T(0, 2.75, 0))
    g.obj("INT_foyer_lights", coll, HM)


def rear_room(coll):
    rx0, ry0, rx1, ry1 = W.REAR
    g = geo()                                                 # radio cabinet and landscape left of the arch
    cabinet(g, T(1.45, 3.87, 0) @ Rz(180), .86, .36, .78, [(1.0, "cc")], legs=.16)
    P = [[(1.10 + .70 * i / 12, 3.70 + .36 * j / 8, .7825 - (.12 * max(0, (j - 7)) if j > 7 else 0)) for j in range(9)] for i in range(13)]
    g.grid(P, M("lacework"), uv=[[(i / 12, 1 - .7 * j / 8) for j in range(9)] for i in range(13)])
    prop("antique_ceramic_vase_01", "INT_vase_radio", coll, HM @ FL @ T(1.74, 3.86, .784) @ Rz(70), h=.31); radio(g, T(1.28, 3.87, .784) @ Rz(180))
    scroll(g, frame(Vector((1.46, ry0 + .004, 1.60)), Vector((-1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))), .80, .48, "landscape")
    m = T(1.35, 5.35, 0) @ Rz(200)                             # cane chair with a floral cushion
    bent_chair(g, m)
    pts = [[(x, y, .47 + .045 * max(0, (1 - abs(x / .18) ** 3) * (1 - abs(y / .18) ** 3)) ** .5) for y in np.linspace(-.18, .18, 9)] for x in np.linspace(-.18, .18, 9)]
    g.grid(pts, M("fabric"), uv=[[(p[0], p[1]) for p in r] for r in pts], M=m)
    P = [[(.75 + 1.4 * i / 20, 4.25 + 1.0 * j / 16, .005 + .002 * math.sin(i + j)) for j in range(17)] for i in range(21)]
    g.grid(P, M("rug"), uv=[[(i / 20, j / 16) for j in range(17)] for i in range(21)])
    g.lathe([(.075, CL), (.080, CL - .02), (.072, CL - .035)], M("brass"), 32, T(.9, 5.2, 0)); g.lathe([(.125, CL - .035), (.120, CL - .075), (.085, CL - .115), (.030, CL - .135), (.0001, CL - .138)], M("shade_milk"), 36, T(.9, 5.2, 0))
    g.obj("INT_rear_left", coll, HM)
    # antiques round the rear room, passed on the walk from the armchair to the arch
    prop("chinese_cabinet", "INT_cabinet", coll, HM @ FL @ T(2.30, 7.10, 0), h=2.08)
    prop("chinese_commode", "INT_commode", coll, HM @ FL @ T(4.13, 5.75, 0) @ Rz(-90), w=1.75)
    prop("ceramic_vase_01", "INT_vase_white", coll, HM @ FL @ T(4.13, 5.35, .79), h=.36)
    prop("chinese_tea_table", "INT_tea_table", coll, HM @ FL @ T(3.25, 6.55, 0) @ Rz(20), h=.46)
    # --- kitchenette along the -X wall
    g = geo()
    y0, y1, xf = ry0 + .02, 6.25, -1.03
    rw, br, st = M("rosewood"), M("brass"), M("stainless")
    U = T((rx0 + xf) / 2, (y0 + y1) / 2, 0) @ Rz(90)
    cabinet(g, U, y1 - y0, xf - rx0, .86, [(.24, "ddddd"), (.76, "cccccccccc"[:6])], legs=.02, top=.010)
    g.box(((rx0 + xf) / 2 + .012, (y0 + y1) / 2, .882), (xf - rx0 + .035, y1 - y0 + .01, .044), M("terrazzo"), bev=.008)
    g.quad((rx0 + .006, y0 - .02, .904), (rx0 + .006, y1, .904), (rx0 + .006, y1, 1.47), (rx0 + .006, y0 - .02, 1.47), M("mosaic_green"), ((0, 0), (y1 - y0, 0), (y1 - y0, .566), (0, .566)))
    g.quad((xf - .02, y0 - .014, .904), (rx0, y0 - .014, .904), (rx0, y0 - .014, 1.47), (xf - .02, y0 - .014, 1.47), M("mosaic_green"), ((0, 0), (.6, 0), (.6, .566), (0, .566)))
    V = T(rx0 + .175, y0 + .80, 1.47) @ Rz(90)                # wall units: reeded glass doors, then an open shelf
    cabinet(g, V, 1.60, .35, .86, [(1.0, "gggg")], legs=0.0, top=.012)
    for z in (1.50, 1.83, 2.30):
        g.box((rx0 + .165, y0 + 2.05, z), (.33, .86, .026), rw, bev=.004)
    g.box((rx0 + .165, y0 + 2.48, 1.90), (.33, .026, .82), rw, bev=.004)
    for q, (yy, r, h, c) in enumerate(((1.76, .062, .17, "stainless"), (1.92, .056, .15, "enamel_cream"), (2.30, .06, .16, "stainless"))):
        g.lathe([(.0001, 0), (r, 0), (r, h), (r * 1.04, h + .006), (r * 1.04, h + .026), (.0001, h + .032)], M(c), 28, T(rx0 + .17, y0 + yy, 1.514))
    g.box((rx0 + .17, y0 + 2.11, 1.60), (.16, .20, .165), M("porcelain"), bev=.012); g.box((rx0 + .17, y0 + 2.11, 1.690), (.166, .206, .02), M("brass"), bev=.004)
    g.box((rx0 + .285, y0 + 1.62, 1.452), (.050, 1.30, .026), M("enamel_cream"), bev=.004); g.box((rx0 + .285, y0 + 1.62, 1.436), (.030, 1.22, .010), M("tube_kitchen"))
    # rail: pan, skimmer, towel
    zr, xr = 1.385, rx0 + .055
    g.cyl((xr, y0 + .10, zr), (xr, y0 + 1.75, zr), .0075, br, 10)
    for yy in (.12, .92, 1.72):
        g.cyl((rx0, y0 + yy, zr), (xr, y0 + yy, zr), .008, br, 8)

    def hook(yy):
        g.tube([(xr, y0 + yy, zr + .008), (xr + .008, y0 + yy, zr), (xr + .004, y0 + yy, zr - .03), (xr + .014, y0 + yy, zr - .038), (xr + .018, y0 + yy, zr - .028)], .0024, br, 6)
    for yy in (.34, .58, .78, 1.02):
        hook(yy)
    prop("brass_pan_01", "INT_pan", coll, HM @ FL @ T(xr + .004, y0 + .34, zr - .05) @ Rz(90) @ Rx(90) @ T(0, -.225, 0), w=.21)
    g.lathe([(.0001, .022), (.030, .018), (.050, .004), (.053, .002), (.050, .0), (.028, .013), (.0001, .017)], st, 28, T(xr + .004, y0 + .58, zr - .28) @ Ry(90)); g.cyl((xr + .006, y0 + .58, zr - .235), (xr + .010, y0 + .58, zr - .036), .0042, st, 8)
    for i in range(9):
        a = i * .7
        g.lathe([(.0036, .0), (.0001, .0004)], M("trim_black"), 6, T(xr + .0215 - .010 * (i % 3) / 2, y0 + .58 + .026 * math.cos(a), zr - .28 + .026 * math.sin(a)) @ Ry(90))
    P = [[(xr + .012 + .010 * math.sin(i * .9), y0 + .76 + .15 * i / 12, zr - .035 - (.30 + .02 * math.sin(i)) * j / 12) for j in range(13)] for i in range(13)]
    g.grid(P, M("cotton_towel"))
    for j in (9, 10):
        g.tube([(p[j][0] + .002, p[j][1], p[j][2]) for p in P], .0022, M("taxi_red"), 4)
    # counter: stock pots, chopsticks, soy crock, rice bowl
    zc = .904
    cx = -1.30
    prop("brass_pot_01", "INT_pot", coll, HM @ FL @ T(cx - .04, y0 + .22, zc), h=.20)
    r_ = random.Random(3)
    g.lathe([(.0001, 0), (.056, 0), (.058, .006), (.056, .012), (.056, .178), (.059, .186), (.054, .186), (.052, .012), (.0001, .010)], M("porcelain"), 32, T(cx + .06, y0 + .46, zc))
    for i in range(17):
        a, k = r_.uniform(0, 6.283), r_.uniform(.012, .044)
        g.cyl((cx + .06 + k * .6 * math.cos(a), y0 + .46 + k * .6 * math.sin(a), zc + .02), (cx + .06 + k * 1.35 * math.cos(a), y0 + .46 + k * 1.35 * math.sin(a), zc + .27 + r_.uniform(-.01, .02)), .0036, M("bamboo"), 6)
    g.lathe([(.0001, 0), (.040, 0), (.052, .030), (.050, .066), (.034, .082), (.040, .086), (.036, .094), (.010, .100), (.012, .110), (.0001, .114)], M("clay_pot"), 28, T(cx - .02, y0 + .60, zc))
    g.lathe([(.0001, .010), (.034, .010), (.034, 0), (.038, 0), (.070, .034), (.090, .070), (.092, .074), (.086, .072), (.064, .036), (.0001, .018)], M("porcelain"), 36, T(cx + .10, y0 + .72, zc))
    # twin-knob gas ring, blue flame, clay kettle
    m = T(cx + .02, y0 + .98, zc) @ Rz(90)
    en = M("enamel_cream")
    g.box((0, 0, .052), (.33, .28, .080), en, m, bev=.012); g.box((0, 0, .094), (.29, .24, .006), st, m, bev=.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.lathe([(.014, 0), (.012, .014)], M("trim_black"), 12, m @ T(sx * .14, sy * .115, 0))
        g.lathe([(.024, 0), (.024, .010), (.019, .024), (.0001, .025)], M("lamp_black"), 20, m @ T(sx * .075, -.141, .052) @ Rx(90)); g.box((sx * .075, -.172, .052), (.007, .016, .036), M("lamp_black"), m, bev=.002)
    g.lathe([(.056, .097), (.056, .110), (.046, .113), (.0001, .113)], M("cast_iron"), 28, m)
    for i in range(4):
        g.box((0, 0, .121), (.21, .010, .010), M("cast_iron"), m @ Rz(45 * i + 22), bev=.002)
    for i in range(22):
        a = 2 * math.pi * i / 22
        g.lathe([(.0045, 0), (.0040, .008), (.0001, .021)], M("flame_blue"), 7, m @ T(.055 * math.cos(a), .055 * math.sin(a), .108) @ Rz(math.degrees(a)) @ Ry(42))
    k = m @ T(0, 0, .127)
    cp = M("clay_pot")
    g.lathe([(.0001, 0), (.070, 0), (.098, .024), (.112, .062), (.100, .100), (.062, .122), (.050, .124)], cp, 40, k); g.lathe([(.054, .122), (.050, .132), (.018, .142), (.009, .146), (.014, .158), (.0001, .164)], cp, 28, k)
    g.tube([(.094, 0, .062), (.132, 0, .078), (.158, 0, .112)], [.020, .014, .009], cp, 12, M=k @ Rz(150), caps=False); g.tube([(-.086, 0, .100), (-.092, 0, .165), (-.045, 0, .222), (.045, 0, .222), (.092, 0, .165), (.086, 0, .100)], .0068, M("bamboo"), 8, M=k @ Rz(60))
    g.obj("INT_kitchenette", coll, HM)


def build(coll):
    shell(coll)
    foyer(coll)
    rear_room(coll)
    window_room(coll)
