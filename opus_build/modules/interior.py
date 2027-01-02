"""#408 inside: tiled hallway behind the green door, fretwork arch, rear room with
kitchenette, window room and the dining nook behind a stepped lattice screen.

Frontage space (see modules/home.py): +X = interior left when facing the street,
+Y = into the building; z is measured from the finished floor.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import world as W
from core import props
from core.geo import ARRIS, TIMBER, Geo, T, Rx, Ry, Rz, S, frame, inst, relief
from core.mats import M
from core.props import prop
from modules.home import HM, HZ, TIP

FL = T(0, 0, HZ)
CL, RAIL = W.CEIL, .90
TIMBER.add("screen_fret"); ARRIS.add("screen_fret")           # the old screen to the nook has a lacquer of its own; it is cut and rubbed like every other member (core/geo.py)


def sp(P, n=8):
    """Open Catmull-Rom through the points: no visible polygon corners in bent wood or wire."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    seg = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:])]
    return np.vstack([*seg, P[-1:]])


def own(name, common):
    """The material a piece has to itself, as soon as the library holds one of that name; until then the `common` one it is a variety of."""
    return M(name if name in bpy.data.materials else common)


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


GRIME = .14                                                   # m of paper beside every timber and in every corner that dusters never reach
SILT = (0, .04, .09, GRIME)                                   # where that tide is sampled: it is a curve, and these four chords follow it


def trim_edge(x, z, w, h, holes):
    """0 to 1: how close a point of the paper lies to a corner of the room, a casing, the chair rail or the picture rail. .72 beside one of them, 1 in the angle between two,
    0 from GRIME on. Measured from the edge one sees: what a casing covers counts as touching it. The shaders read it as the vertex attribute of the same name (core/mats.py wallpaper)."""
    d = [x, w - x, np.maximum(z - RAIL_PROF[-1][1], 0), np.maximum(h - .108 - z, 0)]
    for s0, z0, s1, z1, side, top in holes:
        d.append(np.hypot(np.maximum(np.maximum(s0 - side - x, x - s1 - side), 0), np.maximum(np.maximum(z0 - z, z - z1 - top), 0)))
    v = np.sort((1 - np.clip(np.stack(d) / GRIME, 0, 1)) ** 1.5, 0)
    return np.minimum(1.0, .72 * v[-1] + .38 * v[-2])


def paper_wall(g, w, h, holes, mat, Mw, slip=0.0):
    """The papered face in one sheet, cut into strips beside everything grime gathers against. Every strip runs the whole wall, so no seam ends in the middle of another edge, and
    the pattern is laid in metres straight across all of them (`slip`: how far before the wall's own beginning its first length was hung)."""
    def lines(hard, soft, top):
        out = sorted({0.0, top, *(q for q in hard if 0 < q < top)})
        for q in sorted(soft):
            if 0 < q < top and min(abs(q - k) for k in out) > .004:      # no slivers
                out.append(q)
        return np.array(sorted(out))
    X = lines([q[k] for q in holes for k in (0, 2)], [e for k in SILT for e in (k, w - k, *(v for q in holes for v in (q[0] - q[4] - k, q[2] + q[4] + k)))], w)
    Z = lines([q[k] for q in holes for k in (1, 3)] + [RAIL], [e for k in SILT for e in (RAIL_PROF[-1][1] + k, h - .108 - k, *(q[3] + q[5] + k for q in holes))] + [h - .095], h)
    cx, cz = np.meshgrid((X[:-1] + X[1:]) / 2, (Z[:-1] + Z[1:]) / 2, indexing="ij")
    open_ = np.ones(cx.shape, bool)
    for q in holes:
        open_ &= ~((q[0] < cx) & (cx < q[2]) & (q[1] < cz) & (cz < q[3]))
    x, z = np.meshgrid(X, Z, indexing="ij")
    q = np.pad(open_, 1)
    used = (q[1:, 1:] | q[:-1, 1:] | q[1:, :-1] | q[:-1, :-1]).ravel()      # no loose points in the doorways
    at, n = np.cumsum(used) - 1, len(Z)
    uv = np.stack([x + slip, z], -1).reshape(-1, 2)
    fs = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i, j in zip(*np.nonzero(open_))]
    g.tide.append((g.nv, trim_edge(x, z, w, h, holes).ravel()[used]))
    g.add(np.stack([x, np.zeros_like(x), z], -1).reshape(-1, 3)[used], [[int(at[i]) for i in f] for f in fs], mat, [[tuple(uv[i]) for i in f] for f in fs], M=Mw)


def wall(g, a, b, holes=(), h=CL, wains=True, red=False, paper="wallpaper", trim=(0, 0), slip=0.0, strip=False):
    """Papered wall over panelled dado, room on the right hand of a->b.
    holes: (s0, z0, s1, z1, and how far its casing laps over the paper beside it and above it) along the wall. The dado stops `trim` short of either side of a hole, where the architrave stands; `slip`: how far (m)
    before the wall's own beginning its first strip of paper was hung; `strip`: what is left of the dado between a casing and a corner is one plain stile."""
    A, B = Vector((*a, 0)), Vector((*b, 0))
    d = (B - A).normalized()
    Mw, w = frame(A, d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1))), (B - A).length
    rw = M("rosewood_red")
    if wains:
        paper_wall(g, w, h, holes, M(paper), Mw, slip)
    else:
        g.rect_wall(w, h, [q[:4] for q in holes], M("ceiling"), Mw)
    cuts = sorted((max(0, q[0] - trim[0]), min(w, q[2] + trim[1])) for q in holes if q[1] < RAIL - .02)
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
        if strip and L < .13:
            g.box((c, -.0145, .48), (L, .029, .68), rw, Mw, bev=.003)
            chair_rail(g, x0, x1, Mw, int(abs(A.x * 31 + A.y * 17 + x0 * 7) * 10) % 9973)
            continue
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
    """The lattice of an old flat (screen_bars) in local XZ, origin lower left, with a strip of rice paper behind the middle course of its head. A bar is one stick from end to end, however many cells it passes: laid cell by cell the
    pieces overlapped face in face, and every joint was a dark square in a lit bar. Its arrises are rounded over, so that the lamps of the room run along them as hairlines."""
    cx, cz, mt, n0 = w / nx, h / nz, M(mat), g.boards
    bars, _ = screen_bars(nx, nz)
    for i, j, hor in sorted(bars):
        rim, step = bars[i, j, hor], (1, 0) if hor else (0, 1)
        if bars.get((i - step[0], j - step[1], hor)) is rim:
            continue                                          # not the first cell of its stick
        n = 1
        while bars.get((i + n * step[0], j + n * step[1], hor)) is rim:
            n += 1
        k = 1.5 if rim else 1.0
        c = ((i + n / 2) * cx, 0, j * cz) if hor else (i * cx, 0, (j + n / 2) * cz)
        g.box(c, (n * cx + 2 * r * k, .036 * k, 2 * r * k) if hor else (2 * r * k, .036 * k - .0016, n * cz + 2 * r * k), mt, m, bev=.0058 if rim else .0044, seg=3)
    g.boards = n0 + len(bars)                                 # every other board of the room is cut where it always was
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


def turned_pull(g, m, r=.026, turn=-17.0, lean=6.0):
    """The same pull, heavier, for a chest that stands side on to the lamp: a domed rose big enough to find it, and a ring that hangs as the last hand left it, swung `turn` degrees about its eye and `lean` degrees
    off the wood. Square to the front, thin and flat, it had nothing but the dark end of the room to mirror."""
    br, r = M("brass"), min(r, .026)                          # side by side on a pair of doors two bigger ones would cross from where he sits
    g.lathe([(.0185, 0), (.0185, .0014), (.0172, .0026), (.0158, .0028), (.0140, .0042), (.0105, .0060), (.0060, .0071), (.0001, .0075)], br, 28, m @ Rx(90))
    g.tube([(0, -.005, 0), (0, -.0118, 0)], .0036, br, 10, M=m)
    e = m @ T(0, -.0118, 0) @ Rz(turn) @ Rx(-lean)
    g.tube([(r * math.sin(a), 0, -r + r * math.cos(a)) for a in np.linspace(0, 6.283, 32, endpoint=False)], .0038, br, 10, closed=True, M=e)


def cabinet(g, m, w, d, h, rows, legs=.10, top=.03, mat="rosewood", cups=False, pull=ring_pull):
    """Carcass with fronts on local -Y. rows: (height fraction, [kinds]) top to bottom;
    kind d = drawer, c = cupboard door, g = reeded glass door. `pull`: what they are opened by, where they have no cups."""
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
                pull(g, m @ T(px, y - .016, z - (k * .42 if c != "d" else k / 2 - .012)), .020 if c == "d" else .030)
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


# Gold i03, read off its own bell: the plate is one and a half times as tall as the glass is wide and a hand's breadth across. Two plinth steps, a thick rolled rim, a bead, a broad shallow dish and a stepped boss
ROSE = ((.1105, 0), (.1118, .0025), (.1118, .0082), (.1108, .0104), (.1086, .0112), (.1066, .0114), (.1056, .0124), (.1056, .0196), (.1050, .0232), (.1032, .0264), (.1004, .0284), (.0972, .0288), (.0944, .0276), (.0926, .0252), (.0918, .0226), (.0908, .0214),
        (.0894, .0216), (.0880, .0230), (.0862, .0238), (.0844, .0230), (.0832, .0212), (.0824, .0194), (.0800, .0180), (.0740, .0164), (.0650, .0152), (.0550, .0148), (.0470, .0152), (.0420, .0162), (.0402, .0170),
        (.0396, .0196), (.0380, .0216), (.0354, .0224), (.0330, .0220), (.0318, .0226), (.0312, .0254), (.0298, .0276), (.0276, .0286), (.0262, .0300), (.0246, .0336), (.0218, .0376), (.0176, .0406), (.0120, .0422), (.0060, .0428), (.0001, .0430))
GALLERY = ((.0440, .0350), (.0500, .0338), (.0522, .0360), (.0520, .0400), (.0492, .0430), (.0474, .0438), (.0480, .0470), (.0474, .0512), (.0450, .0536), (.0436, .0560), (.0404, .0632),
           (.0340, .0700), (.0258, .0752), (.0190, .0782), (.0152, .0808), (.0150, .0834), (.0182, .0856), (.0196, .0890), (.0184, .0924), (.0142, .0946), (.0118, .0976), (.0098, .0984))      # what holds the glass: a rolled lip, a second ring, the dome, the collar the arm screws into
BELL = ((.0460, .0290), (.0530, .0318), (.0595, .0296), (.0640, .0232), (.0656, .0140), (.0652, .0020), (.0638, -.0140), (.0622, -.0320), (.0612, -.0500), (.0612, -.0660), (.0624, -.0810),
        (.0652, -.0940), (.0694, -.1042), (.0742, -.1112), (.0778, -.1146))      # outside of the glass, neck to mouth: full shoulder, gentle waist, a mouth that opens again


def bell_shade(flutes=10, wall=.0036, n=24):
    """Pressed glass bell: `flutes` broad round flutes with a narrow groove between them, humped over the shoulder and let out in soft scallops at the mouth. It has two sides, `wall` apart, and a rolled lip: closed
    glass, facing out. UV: once round it, neck to mouth on either side; the middle of a flute is where cos(2 pi flutes u) is 1."""
    out = sp(BELL, 5)
    d = np.gradient(out, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    inn = out + np.stack([d[:, 1], -d[:, 0]], 1) * wall
    c, e = (out[-1] + inn[-1]) / 2, (out[-1] - inn[-1]) / 2
    lip = [c + e * math.cos(q) + np.array((e[1], -e[0])) * math.sin(q) for q in np.linspace(0, math.pi, 7)[1:-1]]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; L /= L[-1]
    prof, v = np.vstack([out, lip, inn[::-1], out[:1]])[::-1], np.r_[L, np.ones(5), L[::-1], 0][::-1]      # taken backwards, so that its faces look out of the glass
    P, uv = [], []
    for i in range(flutes * n + 1):
        u = (i / n - .5) / flutes                             # the seam lies in a groove
        a, f, row = 2 * math.pi * u, abs(math.cos(math.pi * flutes * u)) ** .75, []      # f: 1 on the back of a flute, 0 in the groove
        for (r, z), t in zip(prof, v):
            top, foot = max(0, 1 - t / .20) * min(1, t / .05), max(0, (t - .72) / .28)
            rr = r * (1 + (.064 + .040 * foot - .030 * max(0, 1 - t / .06)) * (f - .74))
            row.append((rr * math.cos(a), rr * math.sin(a), z + .0110 * (f - .60) * top - .0080 * (f - .45) * foot ** 1.6))
        P.append(row); uv.append([(u, t) for t in v])
    return P, uv


def sconce_down(g, m):
    """Swan neck rising off a turned brass rose and turning over; under a stepped gallery the fluted bell hangs mouth down."""
    br = own("brass_sconce", "brass")
    g.lathe(ROSE, br, 96, m @ Rx(90) @ S(1, 1.08, 1))
    g.tube(sp([(0, -.030, -.001), (0, -.054, .004), (0, -.076, .031), (0, -.095, .079), (0, -.119, .122), (0, -.153, .143), (0, -.184, .134), (0, -.2015, .112), (0, -.205, .090)]), .0094, br, 16, M=m)
    BULBS.append(m @ T(0, -.205, -.052))                      # the lamp itself: visible through the glass, never in the way of its own light
    g.lathe(GALLERY, br, 48, m @ T(0, -.205, 0))
    P, uv = bell_shade()
    SHADES.append((P, m @ T(0, -.205, 0), uv))


def drop_bowl(g, x, y, rim=2.32):
    """Opal glass bowl in a brass rim, a hand and a half below the ceiling: from the kitchen it hangs framed between the fretwork of the arch and the head of the door."""
    br, m = M("brass"), T(x, y, 0)
    g.lathe([(.060, CL), (.062, CL - .014), (.030, CL - .026), (.012, CL - .034)], br, 28, m); g.cyl((x, y, CL - .02), (x, y, rim + .030), .0075, br, 10)
    g.lathe([(.0070, rim + .044), (.018, rim + .042), (.027, rim + .032), (.034, rim + .024), (.080, rim + .020), (.128, rim + .013), (.150, rim + .008), (.1575, rim + .002), (.1585, rim - .004), (.1575, rim - .010), (.1530, rim - .013)], br, 56, m)
    g.lathe([(.1525 * math.cos(q), rim - .006 - .094 * math.sin(q)) for q in np.linspace(0, math.pi / 2 - .0006, 22)], M("shade_globe"), 56, m)


def thrown(*parts, n=8):
    """Profile of a small covered pot as the wheel leaves it: body, lid, knob, each one unbroken curve; the only corners are where one sits on the next."""
    return [(.0001, 0)] + [tuple(q) for p in parts for q in sp(p, n)]


def ginger_jar(g, x, y, z, h=.33, glaze="porcelain"):
    """Lidded blue-and-white ginger jar on a carved stand."""
    p, f = M(glaze), M("rosewood")
    g.lathe([(.0001, 0), (.074, 0), (.080, .008), (.070, .020), (.082, .034), (.0001, .034)], f, 32, T(x, y, z)); z += .034
    R = h * .335
    g.lathe([(.0001, 0), (R * .60, 0), (R * .62, h * .03), (R * .70, h * .10), (R * .92, h * .32), (R * 1.0, h * .50), (R * .95, h * .62), (R * .72, h * .74), (R * .50, h * .775), (R * .48, h * .81)], p, 56, T(x, y, z))
    g.lathe([(R * .60, h * .775), (R * .63, h * .81), (R * .60, h * .87), (R * .40, h * .925), (R * .14, h * .945), (R * .10, h * .955), (R * .16, h * .985), (R * .13, h * 1.02), (.0001, h * 1.035)], p, 40, T(x, y, z))


# The foot of a table lamp, turned from the bar (Gold i01): bell foot, collar, a sharp round knop, collar, the urn with its two fillets under the shoulder, ring, cup and the plain tube up into the shade
URN = [(.0440, .0435)] + [tuple(q) for part in (
    [(.0440, .0440), (.0452, .0462), (.0446, .0492), (.0420, .0508)], [(.0400, .0514), (.0330, .0560), (.0250, .0640), (.0196, .0740), (.0172, .0815)],      # foot
    [(.0178, .0820), (.0218, .0836), (.0226, .0862), (.0208, .0888), (.0170, .0902)], [(.0158, .0910), (.0150, .0945), (.0164, .0985)],
    [(.0190, .1000), (.0262, .1030), (.0300, .1062), (.0306, .1085), (.0292, .1112), (.0240, .1150), (.0180, .1180)], [(.0156, .1195), (.0146, .1230), (.0158, .1262)],      # knop
    [(.0172, .1268), (.0208, .1280), (.0216, .1302), (.0202, .1324), (.0172, .1334)],
    [(.0190, .1350), (.0270, .1410), (.0360, .1520), (.0436, .1680), (.0484, .1870), (.0506, .2050), (.0512, .2160)],      # the urn
    [(.0528, .2168), (.0548, .2184), (.0554, .2208), (.0546, .2232), (.0524, .2248)], [(.0504, .2256), (.0470, .2290), (.0400, .2340), (.0320, .2384), (.0262, .2430), (.0236, .2480)],      # its rim, and the shoulder drawn in to the neck
    [(.0244, .2484), (.0282, .2500), (.0290, .2526), (.0276, .2552), (.0236, .2564)], [(.0204, .2580), (.0194, .2640), (.0212, .2710), (.0272, .2790), (.0350, .2850), (.0394, .2876)],
    [(.0410, .2884), (.0424, .2904), (.0418, .2930), (.0390, .2948)], [(.0360, .2956), (.0260, .2990), (.0190, .3030), (.0150, .3080), (.0136, .3140), (.0132, .3300)]) for q in sp(part, 4)] + [(.0132, .372), (.0160, .374), (.0160, .384), (.0110, .387), (.0100, .420)]


def table_lamp(g, x, y, z, silk="shade_silk"):
    br = own("brass_lamp", "brass")
    g.box((x, y, z + .017), (.125, .125, .034), br, bev=.003, seg=3); g.box((x, y, z + .038), (.106, .106, .012), br, bev=.003, seg=3)
    g.lathe(URN, br, 72, T(x, y, z))
    n = 132
    P = [[((.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.cos(2 * math.pi * i / n), (.088 + .097 * (1 - t) ** 1.12) * (1 + .020 * (-1) ** i) * math.sin(2 * math.pi * i / n), .375 + .225 * t) for t in np.linspace(0, 1, 7)] for i in range(n)]
    g.grid(P, M(silk), closed_u=True, M=T(x, y, z), smooth=False)
    for t in (0, 1):
        g.tube([(q[0 if t == 0 else -1][0], q[0 if t == 0 else -1][1], q[0 if t == 0 else -1][2]) for q in P], .0035, br, 5, closed=True, M=T(x, y, z))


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


def leaflet(root, d, l, roll, fold=17.0, sag=1.0, twist=0.0, slim=1.0, taper=1.0, lop=0.0, curl=0.0):
    """One leaflet of a kentia: a narrow blade that arches over and hangs at the tip, folded along its midrib and rolled `roll` degrees about it, its leading edge down; `sag`: how limp it is. Dead level, as they were, they showed
    an eye at their own height nothing but an edge. Two halves, [12 stations][midrib, edge], so the crease stays a crease and the rest is smooth: with five stations a limp one broke at the elbow and ended in a flat triangle.
    `twist`: how many degrees further it has rolled by its tip; `slim`: its width against that of a leaflet of the tall frond.
    `taper`: above 1 it is broadest nearer its foot and runs out long and thin, below 1 it keeps its breadth and comes to its point late; `lop`: how much broader one half is than the other; `curl`: degrees the last third
    rolls over on itself, and bows its point with it."""
    s = np.array((0, .07, .15, .24, .35, .47, .59, .70, .80, .89, .96, 1.0))
    tip = np.clip((s - .55) / .45, 0, 1) ** 2
    P = root + d * (l * s * (1 - .05 * s))[:, None] - np.array((0, 0, 1)) * (sag * (.20 * l + .02) * s ** 1.8 + abs(curl) / 60 * .15 * l * tip)[:, None]
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t, (0, 0, 1)); side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, t)
    a, f = np.radians(roll + twist * s ** 1.5 + curl * tip)[:, None], math.radians(fold)
    out, nrm = side * np.cos(a) + up * np.sin(a), up * np.cos(a) - side * np.sin(a)
    w = (.013 * slim * np.interp(s ** (1 / taper), s, (.18, .40, .63, .83, .96, 1.0, .96, .84, .65, .41, .17, 0)))[:, None]
    return [np.stack([P, P + w * (1 + q * lop) * (q * out * math.cos(f) + nrm * math.sin(f))], 1) for q in (-1, 1)]


TALL = 5                                                      # the frond of the palm (seed 4) that has outgrown the others
CROWN = (TALL, 22, 26, 27)                                    # and with it those that stand clear of the bush: they are seen blade by blade, so no two of their blades are cut alike
MID = ((238.0, .80, 2.30, 1.30), (36.0, .87, 2.30, 1.30))     # and two of its own year, half as high above the crowd as it is: bearing (degrees), length, climb, sag
AIRY = {9: {(13, 1), (14, 1), (17, -1)}, 17: {(12, -1), (13, -1), (17, 1)}}      # leaflets (station, side) a duster has broken out of the two fronds that lean towards the armchair: two narrow gaps through either fan


def palm(g, x, y, z, seed=4, room=(.62, .43, .36, .26), shun=(0, 0, 0, 0, 0), jamb=(.36, -.23), sill=(-.19, .445), blind=-.38):
    """Kentia palm in its corner. `room`: how far a frond may lean towards -X (the lamp), +X (the wall), -Y (the glass) and +Y (the wireless, the scroll above
    it). A frond that would reach further stands straighter instead, and so does one that would brush what is stood beside it: `shun`, an upright cylinder (x, y, radius, foot, head).
    `jamb`: further along +X than this the window has ended and its casing stands there, this far over in Y: a leaflet that would run into it has stayed shorter,
    and so has one that would lie on the `sill` and its rail: nearer to the glass than this and lower than that. `blind`: its slats begin a little beyond this, and no blade of the crown touches them."""
    r = random.Random(seed)
    m = M("palm_leaf")
    for i in range(26 + len(MID)):
        a, L, u = i * 2.4 + r.uniform(-.3, .3), r.uniform(.62, 1.00), r.uniform(1.4, 2.2)
        if math.sin(a) < -.35:                                # window side: grow up, not through the glass
            L, u = L * .55, 2.1
        sag = .85
        if i >= 26:
            a, L, u, sag = math.radians(MID[i - 26][0]), *MID[i - 26][1:]
        elif L * (u - sag) > 1:                               # the one that has outgrown the others: bolt upright it stood against the paper like a ladder. It has leant over to the light and hangs its tip
            a, u, sag = -1.18, 2.48, 1.50
        ca, sa = math.cos(a), math.sin(a)
        far = min(L * .72, room[ca > 0] / max(abs(ca), 1e-3), room[2 + (sa > 0)] / max(abs(sa), 1e-3)) * (1 if sag < 1 else .72)      # and what hangs over stops well short of the slats of the blind
        for _ in range(12):
            st = np.array([(x + ca * far * t ** 1.35, y + sa * far * t ** 1.35, z + L * (u * t - sag * t ** 2.4)) for t in np.linspace(0, 1, 22)])
            leaf, sway, vary = [], random.Random(seed * 100 + i), random.Random(seed * 1000 + i)    # streams of their own: the fronds stand where they always stood
            cut = random.Random(seed * 10000 + i)
            for k in range(7, 22):
                tn = st[min(21, k + 1)] - st[k - 1]
                tn /= np.linalg.norm(tn)
                sd = np.cross(tn, (0, 0, 1)); sd /= max(np.linalg.norm(sd), 1e-6)
                l = .235 * math.sin(math.pi * (k - 5.5) / 18) ** .7 * (L / .85)
                for s in (-1, 1):                             # never quite in pairs: each blade leaves the rib a little before or after the one across from it, has its own length and its own weight
                    roll, m_ = s * (29 + 12 * (k - 7) / 14 + sway.gauss(0, 6)), l * sway.uniform(.84, 1.10) * (.72 if sway.random() < .07 else 1)
                    t_ = min(21, max(6, k + .24 * s + sway.uniform(-.30, .30)))
                    root = np.array([np.interp(t_, range(22), st[:, q]) for q in range(3)])
                    ahead, fold, limp = sway.uniform(.50, .76), sway.uniform(12, 24), sway.uniform(.65, 1.85)
                    twist, slim = 0, 1
                    if i != TALL:                             # the lower ones are not combed: tips end at different depths, some have turned over on the way
                        m_, twist, slim, limp = m_ * vary.uniform(.76, 1.10), s * vary.uniform(-34, 30), vary.uniform(.74, .94), min(limp, 1.45)
                        if (k, s) in AIRY.get(i, ()):
                            continue
                    taper, lop, curl = 1, 0, 0
                    if i in CROWN:                            # a short blade is a narrow one, and the narrower the nearer the end of the rib; some run out long and thin; most have let go of their tips, which roll over and hang
                        e = 1 if i == TALL else .5
                        slim *= 1 - e * (.10 + .26 * ((k - 7) / 14) ** 1.5 - cut.uniform(-.12, .14))
                        taper, lop = 1 + e * cut.uniform(.05, .85), e * cut.uniform(-.24, .24)
                        twist += e * s * cut.uniform(-14, 30)
                        curl = e * s * cut.uniform(12, 70) * (1 if cut.random() < .8 else -.6)
                    while True:
                        q = leaflet(root, sd * s * .80 + tn * ahead, m_, roll, fold, limp, twist, slim, taper, lop, curl)
                        c = np.reshape(q, (-1, 3))
                        if m_ < .3 * l or not ((c[:, 0] > x + jamb[0]) & (c[:, 1] < y + jamb[1]) | (c[:, 1] < y + sill[0]) & (c[:, 2] < z + sill[1]) | (c[:, 0] > x + .54) | (i in CROWN) & (c[:, 1] < y + blind)).any():
                            break
                        m_, limp = m_ * .9, limp * .9
                    leaf += q                                 # about 29 degrees at the foot of the frond, 41 at its tip, the two rows mirrored: they turn their faces to the room
            q = np.concatenate([st, np.reshape(leaf, (-1, 3))])
            if not ((np.hypot(q[:, 0] - shun[0], q[:, 1] - shun[1]) < shun[2]) & (q[:, 2] > shun[3]) & (q[:, 2] < shun[4])).any():
                break
            far *= .85
        g.tube(st, [.0055 * (1 - .7 * t) for t in np.linspace(0, 1, 22)], M("leaf_green"), 5)
        for q in leaf:
            g.grid(q, m)


def pot(g, x, y, z, r, h):
    g.lathe([(.0001, 0), (r * .66, 0), (r * .70, h * .08), (r * .94, h * .55), (r * .98, h * .86), (r * 1.10, h * .90), (r * 1.10, h), (r * .96, h), (r * .94, h * .84), (.0001, h * .82)], M("porcelain"), 40, T(x, y, z))


def spray(g, x, y, z, seed, stems=10, L=.250, spread=.215):
    """Winter plum in a narrow neck: a few crooked stems that fan out and fork, thinner at every fork, with buds sitting singly on the wood and here and there one that has opened. The wood and the air between
    them are what one sees across a room; the flowers are points on it, and the further out the smaller."""
    r = random.Random(seed)
    tw = M("twig")

    def bloom(p, k, lit):
        m = T(*p) @ Rz(r.uniform(0, 360)) @ Rx(r.uniform(-75, 75)) @ S(1, 1, 1.18)
        mt = M("blossom_dry" if lit else "cotton_towel")      # some have dried a shade darker than their neighbours
        g.lathe([(.0001, -k), (k * .70, -k * .70), (k, 0), (k * .74, k * .66), (.0001, k)], mt, 8, m)
        if k > .0028 and r.random() < .38:                    # open: five cupped petals
            e = k * 1.85
            for q in range(5):
                c_, s_ = math.cos(q * 1.2566), math.sin(q * 1.2566)
                g.grid([[(e * u * (.95 * math.cos(w) * c_ - math.sin(w) * s_), e * u * (.95 * math.cos(w) * s_ + math.sin(w) * c_), k * .6 + e * .42 * u * u) for w in (-.52, -.26, 0, .26, .52)] for u in (.15, .5, .82, 1.0)], mt, M=m)

    def shoot(p, d, l, r0, r1, gap, bare):
        """One length of wood from p along d: it changes its mind at every node, and always turns up again towards the light."""
        p, d, P = Vector(p), Vector(d).normalized(), [Vector(p)]
        n = max(4, round(l / .020))
        for i in range(n):
            d = (d + Vector((r.uniform(-.24, .24), r.uniform(-.24, .24), r.uniform(-.06, .16)))).normalized()
            p = p + d * (l / n); P.append(p.copy())
        Q = sp(P, 3)
        g.tube(Q, np.linspace(r0, r1, len(Q)), tw, 5)
        s_ = l * bare + r.uniform(0, gap)
        while s_ < l:
            t = s_ / l
            q = Vector(Q[min(len(Q) - 1, int(t * (len(Q) - 1)))])
            k = r.uniform(.0024, .0046) * (1.12 - .40 * t)
            o = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * (k * .9 + r0 * .5)
            bloom(q + o, k, r.random() < .68)
            s_ += gap * r.uniform(.55, 1.6)
        bloom(Q[-1], .0021, True)
        return P, d
    for i in range(stems):
        a = 2 * math.pi * (i + r.uniform(-.32, .32)) / stems
        out = spread * r.uniform(.30, 1.0)
        l = L * r.uniform(.72, 1.0)
        P, d = shoot((x + .006 * math.cos(a), y + .006 * math.sin(a), z), (out * math.cos(a), out * math.sin(a), l), math.hypot(out, l), .0026, .0012, .018, .44)
        for j in range(r.choice((1, 2, 2, 3))):               # forks, by turns to either side
            k = min(len(P) - 2, max(3, int(len(P) * r.uniform(.38, .82))))
            b = a + (1 if j % 2 else -1) * r.uniform(.5, 1.3)
            shoot(P[k], Vector((math.cos(b), math.sin(b), r.uniform(.5, 1.3))), r.uniform(.035, .078), .0015, .0009, .014, .18)


def radio(g, m, variant=0):
    """Walnut valve set, front -Y: rolled case, brass bezel, speaker cloth behind three slim brass bars, a lit tuning scale with
    its needle, two ribbed Bakelite knobs and a push-button between them.
    `variant` 1: the same case from another maker. Upright walnut louvres over the cloth in a brass frame, and beside them, off centre, a lit oval dial over two knobs."""
    w, br, bk = M("rosewood_red"), M("brass"), M("trim_black")
    g.box((0, .006, .112), (.420, .172, .208), w, m, bev=.034)
    g.box((0, 0, .006), (.36, .14, .012), bk, m)
    g.box((0, -.0795, .114), (.372, .008, .164), w, m, bev=.004)
    if variant:
        return radio_louvred(g, m)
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


def radio_louvred(g, m):
    """The front of the second wireless, on the board of radio(): nothing stands further out than the knobs of the first."""
    w, br, bk, cream, cut = M("rosewood_red"), M("brass"), M("trim_black"), M("dial"), g.boards
    x0, x1, z0, z1 = -.171, .060, .048, .183                  # the grille: two thirds of the front
    xm, zm, n = (x0 + x1) / 2, (z0 + z1) / 2, 13
    g.box((xm, -.0850, zm), (x1 - x0, .004, z1 - z0), M("radio_cloth"), m, bev=.001)
    for i in range(n):                                        # louvres: rounded ribs, the cloth between them
        x = x0 + (x1 - x0) * (i + .5) / n
        g.grid([[(x + .0046 * math.sin(a), -.0868 - .0066 * math.cos(a), z) for z in (z0, z1)] for a in np.linspace(-math.pi / 2, math.pi / 2, 9)], w, M=m)
    g.boards = cut + 2                                        # as many boards as the two uprights of the first: what is built after it, the frame of the landscape above all, keeps the grain it has
    r = .010                                                  # its frame is one length of brass wire, bent round the corners
    g.tube([(x + r * math.cos(a), -.0880, z + r * math.sin(a)) for x, z, q in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 1), (x0 + r, z0 + r, 2), (x1 - r, z0 + r, 3)) for a in np.linspace(q, q + 1, 7) * math.pi / 2], .0040, br, 10, closed=True, M=m)
    cx, cz, rx, rz = .1200, .1420, .0455, .0340               # the dial: a lying oval
    at = lambda a, k, y: (cx + rx * k * math.cos(math.radians(a)), y, cz + rz * k * math.sin(math.radians(a)))
    ring = np.linspace(0, 360, 65)
    g.grid([[at(a, k, -.0845 - .0022 * (1 - k * k)) for a in ring] for k in (.001, .35, .7, .9, 1.0)], cream, M=m)
    g.tube([at(a, 1.0, -.0862) for a in ring[:-1]], .0036, br, 10, closed=True, M=m)
    for k in (.80, .52):                                      # two wavebands over the top of it, short strokes on the outer one
        g.tube([at(a, k, -.0866 + .0016 * k * k) for a in np.linspace(-14, 194, 40)], .0006, bk, 5, M=m)
    for i in range(27):
        a = -14 + 8 * i
        g.tube([at(a, .80, -.0857), at(a, .66 if i % 4 == 1 else .73, -.0860)], .0007 if i % 4 == 1 else .0005, bk, 5, M=m)
    foot = (cx, -.0874, cz - rz * .46)
    g.tube([foot, at(57, .80, -.0872)], .0010, M("taxi_red"), 6, M=m)
    g.lathe([(.0068, 0), (.0066, .0024), (.0046, .0038), (.0001, .0042)], br, 24, m @ T(foot[0], -.0858, foot[2]) @ Rx(90))
    for x in (.0955, .1445):                                  # tuning and volume, brass in the middle of black
        k = m @ T(x, -.083, .0725) @ Rx(90)
        g.lathe([(.0200, 0), (.0200, .003), (.0175, .005)], br, 32, k)
        g.lathe([(.0166, .004), (.0162, .010), (.0150, .0165), (.0130, .0185), (.0086, .0190)], bk, 32, k)
        g.lathe([(.0088, .0186), (.0084, .0198), (.0060, .0206), (.0001, .0209)], br, 24, k)
        g.box((0, .0115, .0190), (.0016, .0045, .0010), M("food_white"), k)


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


def bend(P, R, step=.006, arc=14):
    """A polyline in the (y, z) plane with every inner corner turned to its radius, walked in even steps: the centre line of a steamed and bent stave."""
    P, out = [np.array(p, float) for p in P], []
    out.append(P[0])
    for a, b, c, r in zip(P, P[1:], P[2:], R):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        h = math.acos(float(u @ v)) / 2                       # half the angle between the two staves
        o = b + (u + v) / np.linalg.norm(u + v) * r / math.sin(h)
        p, q = b + u * r / math.tan(h) - o, b + v * r / math.tan(h) - o
        w = math.acos(float(np.clip(p @ q / r ** 2, -1, 1)))
        out += [o + (p * math.sin(w * (1 - t)) + q * math.sin(w * t)) / math.sin(w) for t in np.linspace(0, 1, arc)]
    out = np.array([*out, P[-1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    t = np.linspace(0, L[-1], int(L[-1] / step) + 1)
    return np.stack([np.interp(t, L, out[:, k]) for k in (0, 1)], 1), t / L[-1]


def stave(g, mat, x, P, w, t, r=.0100, crown=.0010, lot=0.0):
    """One bent member at `x`, its centre line P in the (y, z) plane, `w` wide across and `t` thick at every station: a rectangle with its arrises rounded over and its outer face a little crowned. The grain runs
    with it round every bend: U is metres along the stave, V metres round it. What is rounded wears like the arris of any board (core/geo.py board), the broad faces keep their lacquer; a lacquer that is never rubbed through goes all the way round."""
    n = len(P)
    tn = np.gradient(P, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    out = np.stack([-tn[:, 1], tn[:, 0]], 1)                  # away from the seat
    a = np.linspace(0, math.pi / 2, 9)
    ring = []                                                 # (across: which side, how far into the rounding; out: the same)
    for q, (sx, sn) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        ring += [(sx, sn, *((math.cos(k), math.sin(k)) if q % 2 == 0 else (math.sin(k), math.cos(k)))) for k in a]
        ring += [(sx * f, sn, 0, 1) for f in (.85, .5, 0, -.5, -.85)] if q % 2 == 0 else [(sx, sn * f, 1, 0) for f in (.7, 0, -.7)]      # stations across the faces: the crown needs them, and so does the wear
    V, k = np.empty((n, len(ring), 3)), len(ring)
    for j, (sx, sn, cx, cn) in enumerate(ring):
        u = sx * (w / 2 - r) + math.copysign(1, sx) * r * cx if abs(sx) == 1 else sx * (w / 2 - r)
        h = sn * (t / 2 - r) + math.copysign(1, sn) * r * cn + (crown * (1 - (2 * u / w) ** 2) if sn > 0 else 0)
        V[:, j, 0], V[:, j, 1:] = x + u, P + out * np.broadcast_to(h, (n,))[:, None]
    for i in (0, -1):                                         # sawn off level: it stands on the floor with its whole foot
        V[i, :, 1:] -= V[i, :, 2:] / tn[i, 1] * tn[i]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] + 3.1 * lot
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[n // 2], axis=0, append=V[n // 2][:1]), axis=1))] + 1.7 * lot
    fs, uv = [], []
    for i in range(n - 1):
        for j in range(k):
            q = (j + 1) % k
            fs.append((i * k + j, (i + 1) * k + j, (i + 1) * k + q, i * k + q)); uv.append([(L[i], c[j]), (L[i + 1], c[j]), (L[i + 1], c[j + 1]), (L[i], c[j + 1])])
    for e, i in ((1, 0), (-1, n - 1)):
        f = [i * k + j for j in range(k)][::e]
        fs.append(f); uv.append([(L[i] + V[i, j % k, 0], c[0] + float(V[i, j % k, 1])) for j in f])
    at, k0 = len(g.uv), len(g.m)
    g.add(V.reshape(-1, 3), fs, mat, uv, True)
    g.uv[at:] = [q for f in uv for q in f]                    # geo.py would lay the board straight through the bends
    flat = [abs(ring[j][0]) < .9 and abs(ring[(j + 1) % k][0]) < .9 or abs(ring[j][1]) < .8 and abs(ring[(j + 1) % k][1]) < .8 for j in range(k)]
    worn = g.slot(M(f"{mat.name}_arris") if mat.name in ARRIS else mat)
    g.m[k0:] = [m_ if i < (n - 1) * k and flat[i % k] else worn for i, m_ in enumerate(g.m[k0:])]


def outline(w, l, r0, r1, bow=.0025, arc=10, sides=None):
    """A tailor's pattern, seen flat: w wide, l long, the corners at -l/2 turned to r0 and those at +l/2 to r1, the sides eased out by `bow` as a filled cover eases them. Points anticlockwise, `arc` to a corner, a centimetre apart or less or as many as `sides` says to a side."""
    turn = lambda q, sx, sy, r: [np.array((sx * (w / 2 - r) + r * math.cos(k), sy * (l / 2 - r) + r * math.sin(k))) for k in np.linspace(q * math.pi / 2, (q + 1) * math.pi / 2, arc)]
    arcs, out = [turn(0, 1, 1, r1), turn(1, -1, 1, r1), turn(2, -1, -1, r0), turn(3, 1, -1, r0)], []
    for i, (p, q) in enumerate(zip(arcs, arcs[1:] + arcs[:1])):
        k = sides[i] if sides else max(2, int(np.linalg.norm(q[0] - p[-1]) / .009))
        out += p + [p[-1] * (1 - t) + q[0] * t for t in np.linspace(0, 1, k + 1)[1:-1]]
    P = np.array(out)
    k = np.clip(1 - (2 * P / (w, l)) ** 2, 0, 1)
    return P + np.stack([np.sign(P[:, 0]) * bow * k[:, 1] * (np.abs(P[:, 0]) > w / 2 - 1e-6), np.sign(P[:, 1]) * bow * k[:, 0] * (np.abs(P[:, 1]) > l / 2 - 1e-6)], 1)


def welt(g, mat, path, r, closed=False, n=8, plain=False):
    """Piping: a cord in its own strip of the cover, the weave at its true size. `plain`: the strip was cut where the silk is all straw-coloured, every facet a fresh piece of STRAW laid across the cord."""
    at, m = len(g.uv), len(path)
    g.tube(path, r, mat, n, closed=closed)
    if plain:
        (u, v), du, dv = *STRAW, 2 * math.pi * r / n
        g.uv[at:at + 4 * m * n] = [(u + du * ((i + a) % 2), v + dv * ((q + b) % 2)) for i in range(m) for q in range(n) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))]
    else:
        g.uv[at:] = [(2 * math.pi * r * u, v) for u, v in g.uv[at:]]


STRAW = (.12795, .14386), .0050                               # a petal in the brocade (assets/tex/home_fabric.png) and how far along the cloth it is one colour, metres


def seam(rim):
    """Which way is out at every point of a pattern, and how far round it lies."""
    d = np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    return np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True), np.r_[0, np.cumsum(np.linalg.norm(np.roll(rim, -1, 0) - rim, axis=1))]


def squab(g, mat, rim, lo, hi, crown, under, belly, seed, bed=-9.0, cord=.0054):
    """A boxed cushion: two panels cut to `rim`, a boxing strip between them (z from `lo` to `hi`), piped along both seams. The filling lifts the panels by `crown` and `under` and the
    strip by `belly`; `bed` is the level the lower one lies flat on. The seams pull: small puckers run in from the cord, no two alike."""
    from mathutils import noise
    n, off = len(rim), Vector((seed * 3.7, seed * 1.9, seed * 5.3))
    nz = lambda *p: noise.noise(Vector((*p, 0)[:3]) + off)
    a, b = np.abs(rim).max(0)
    nrm, L = seam(rim)
    s = np.r_[1, .992, .980, .962, .940, .912, np.linspace(.87, .06, 19)]
    for z, up, lift in ((hi, 1, crown), (lo, -1, under)):
        P = np.empty((n, len(s), 3))
        for i, j in np.ndindex(n, len(s)):
            x, y = rim[i] * s[j]
            full = max(0.0, (1 - abs(x / a) ** 3.2) * (1 - abs(y / b) ** 3.2)) ** .55
            h = lift * (.42 * (1 - s[j] ** 9) + .58 * full * (1 - s[j] ** 22))
            h += (.0030 * nz(x * 6, y * 6) + .0012 * nz(x * 17, y * 17, 3)) * (1 - s[j] ** 8)
            h -= .0016 * (.5 + .9 * nz(L[i] * 34, 7)) * math.exp(-((s[j] - .955) / .030) ** 2)
            P[i, j] = x, y, z + h if up > 0 else max(z - h, bed)
        g.grid(P, mat, closed_u=True, uv=[[(p[0], p[1] * up) for p in P[i % n]] for i in range(n + 1)], flip=up < 0)
        ring = [tuple(P[i, -1]) for i in range(n)][::up]
        g.add(ring, [tuple(range(n))], mat, [[(p[0], p[1] * up) for p in ring]], True)
    t = np.linspace(0, 1, 11)
    box = np.empty((n, len(t), 3))
    for i, j in np.ndindex(n, len(t)):
        q = 4 * t[j] * (1 - t[j])
        k = belly * q ** .7 + (.0011 * nz(L[i] * 30, 1, t[j] * 1.4) + .0016 * nz(L[i] * 8, 5, t[j])) * q
        box[i, j] = *(rim[i] + nrm[i] * k), lo + (hi - lo) * t[j]
    first = len(g.f)
    g.grid(box, mat, closed_u=True, uv=[[(L[i], z) for z in lo + (hi - lo) * t] for i in range(n + 1)])
    strip = slice(first, len(g.f))
    for z in (lo, hi):
        welt(g, mat, np.c_[rim + nrm * cord * .45, np.full(n, z)], cord, True)
    return strip


def seat_squab(g, mat, w, l, r, lo, hi, roll, crown, under, seed, cord=.0028):
    """The cushion one sits on, `w` by `l`, corners of radius `r`: at `hi` a fine corded seam, from which the upper panel turns over in a fillet `roll` high and goes on rising a little to the middle (`crown`); under the cord the front
    swells, and turns in again to a second seam out of sight on the deck, `lo`, on which it lies flat. Stitching draws the cover in on either side of the cord. `under(y)`: how high the seat may come where the back stands on it."""
    from mathutils import noise
    ring = lambda e: outline(w - 2 * e, l - 2 * e, r + .6 * e, r + .6 * e, arc=13, sides=(100, 90, 100, 90))      # the pattern `e` further in, its corners rounder as the filling takes over
    rim = ring(0)
    n, off = len(rim), Vector((seed * 3.7, seed * 1.9, seed * 5.3))
    nz = lambda *p: noise.noise(Vector((*p, 0)[:3]) + off)
    a, b = np.abs(rim).max(0)
    nrm, L = seam(rim)
    e, s = np.array((0, .0010, .0019, .0027, .0035, .0045, .0058, .0075, .0096, .0122, .0153, .0190, .0232, .0280, .0330)), np.linspace(.97, .06, 21)
    P = np.empty((n, len(e) + len(s), 3)); uv = P[..., :2].copy()
    P[..., :2] = np.concatenate([np.stack([ring(d) for d in e], 1), ring(e[-1])[:, None] * s[:, None]], 1)
    for i in range(n):
        full = roll * (1 + .06 * nz(L[i] * 5, 2))
        for j, (x, y, _) in enumerate(P[i]):
            d = e[min(j, len(e) - 1)]
            u = min(1, max(0, (d - .0026) / .0290))
            h = full * (1 - (1 - u) ** 2) ** .5 - .0014 * math.exp(-((d - .0027) / .0010) ** 2)
            h += u * u * (crown * max(0, 1 - abs(x / a) ** 2.6) * max(0, 1 - abs(y / b) ** 2.6) + .0026 * nz(x * 6, y * 6) + .0010 * nz(x * 17, y * 17, 3) - .0050 * math.exp(-(x / .17) ** 2 - ((y + .04) / .13) ** 2))
            h -= .0008 * (.5 + .9 * nz(L[i] * 34, 7)) * math.exp(-((d - .0085) / .0045) ** 2)
            z = hi + h
            P[i, j, 2] = -math.log(math.exp(-700 * (z - .4)) + math.exp(-700 * (under(y) - .4))) / 700 + .4      # pressed, not cut off
        uv[i] = P[i, :, :2]
        for j in range(len(e) - 2, -1, -1):                   # measured over the fillet: the pattern goes round it unstretched
            q = P[i, j] - P[i, j + 1]
            uv[i, j] = uv[i, j + 1] + q[:2] / np.linalg.norm(q[:2]) * np.linalg.norm(q)
    g.grid(P, mat, closed_u=True, uv=[*uv.tolist(), uv[0].tolist()])
    g.add(P[:, -1], [tuple(range(n))], mat, [uv[:, -1].tolist()], True)
    side = sp([(-.0060, lo + .0035), (-.0020, lo + .0045), (.0025, lo + .0070), (.0057, lo + .0120), (.0076, lo + .0210), (.0085, lo + .0380), (.0088, lo + .0640), (.0080, hi - .0320), (.0054, hi - .0130), (.0010, hi - .0042), (0, hi)], 4)
    t, way = (side[:, 1] - lo) / (hi - lo), np.r_[0, np.cumsum(np.linalg.norm(np.diff(side, axis=0), axis=1))]
    box = np.empty((n, len(side), 3))
    for i, j in np.ndindex(n, len(side)):
        k = side[j, 0] + (.0012 * nz(L[i] * 30, 1, t[j] * 1.4) + .0018 * nz(L[i] * 8, 5, t[j])) * 4 * t[j] * (1 - t[j]) - .0008 * (.5 + .9 * nz(L[i] * 34, 11)) * math.exp(-((hi - .0095 - side[j, 1]) / .0045) ** 2)
        box[i, j] = *(rim[i] + nrm[i] * k), side[j, 1]
    first = len(g.f)
    g.grid(box, mat, closed_u=True, uv=[[(l, v) for v in way] for l in L])
    strip = slice(first, len(g.f))
    e = np.array((0, .0020, .0045, .0070, .0100, .0140))
    P = np.concatenate([np.stack([ring(.0060 + d) for d in e], 1), ring(.0200)[:, None] * s[:, None]], 1)
    P = np.dstack([P, np.broadcast_to(np.r_[lo + .0035 * np.clip(1 - e / .0100, 0, 1) ** 2, np.full(len(s), lo)], P.shape[:2])])
    g.grid(P, mat, closed_u=True, uv=[[(p[0], -p[1]) for p in P[i % n]] for i in range(n + 1)], flip=True)
    g.add(P[::-1, -1], [tuple(range(n))], mat, [[(p[0], -p[1]) for p in P[::-1, -1]]], True)
    slack = np.array([(.0012 + .0006 * nz(q * 8, 21), hi + .0008 + .0007 * nz(q * 7, 23)) for q in L[:n]])      # sewn by hand and eye: the cord wanders by half its own thickness at most
    welt(g, mat, np.c_[rim + nrm * slack[:, :1], slack[:, 1]], cord, True, 14, True); welt(g, mat, np.c_[ring(.0060), np.full(n, lo + .0035)], .0026, True, 14, True)
    return strip


def marked(o, strip=None, g=None):
    """Says on the mesh itself that this is the easy chair, for the shaders it shares with other furniture: `chair_tint` is 1 at every point of it (0 on anything else that wears them), and on the cushions `chair_boxing` is 1 on the
    faces of the strip between the panels."""
    me = o.data
    me.attributes.new("chair_tint", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(me.vertices), np.float32))
    if strip is not None:
        assert len(me.polygons) == len(g.f), "faces were lost on the way: the strip is no longer where it was"
        k = np.zeros(len(me.polygons), np.float32); k[strip] = 1
        me.attributes.new("chair_boxing", "FLOAT", "FACE").data.foreach_set("value", k)
    return o


FLUTES = (-.52, .34, .0120, -.10), (.12, .40, .0190, .08), (.74, .36, .0150, .06)      # the folds of the cloth on the easy chair: where across it (-1, 1), how wide, how deep at the hem (m), how far they wander on the way down. No two alike


def antimacassar(tree, w=.436, tuck=.100, drop=.158, fan=.046, n=6, a=97, k=46, b=62, flutes=FLUTES, askew=.0080):
    """A crocheted cloth laid over the crest of a chair back (`tree`, front -Y): caught behind it, stretched over whatever stands proud there, hanging down the front in a few soft `flutes` that begin in the slack on the crest and open
    towards the hem, one end `askew` metres lower than the middle and the other as much higher. Two panels side by side, and along the foot a border of `n` rounded fans joined on at row k, a rosette in each. Worked out, not simulated:
    the same cloth on every machine. Returns points[a][b], k, UVs above and below the join."""
    ray, m, hang = lambda o, d: tree.ray_cast(Vector(o), Vector(d))[0], 121, np.linspace(-tuck - .016, drop + fan + .024, 121)
    P, x = np.empty((a, m, 3)), np.linspace(-1, 1, a)
    for i, u in enumerate(x):
        x_ = u * w / 2
        zc = max(h.z for y in np.linspace(.10, .30, 41) if (h := ray((x_, y, 2), (0, 0, -1))) is not None)
        prof = [ray((x_, 1, z), (0, -1, 0)) for z in np.linspace(zc - tuck, zc - .002, 40)]
        prof += [ray((x_, y, 2), (0, 0, -1)) for y in np.linspace(.30, .10, 41)] + [ray((x_, -1, z), (0, 1, 0)) for z in np.linspace(zc - .002, zc - drop - fan - .05, 90)]
        prof = [(h.y, h.z) for h in prof if h is not None and h.z > zc - drop - fan - .06]
        c, hull = (max(p[0] for p in prof if p[1] < zc - tuck + .01) - .045, zc - tuck - .01), []      # taut: it bridges the hollows. Their upper hull, walked from behind over the crest to the front
        for p in sorted(set(prof), key=lambda p: math.atan2(p[1] - c[1], p[0] - c[0]) % (2 * math.pi)):
            while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]) <= 0:
                hull.pop()
            hull.append(p)
        H = np.array(hull)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
        P[i] = np.c_[np.full(m, x_), np.stack([np.interp(L[int(np.argmax(H[:, 1]))] + hang, L, H[:, q]) for q in (0, 1)], 1)]
    for _ in range(8):                                        # thread is stiffer than a polygon
        P[1:-1, 1:-1] = .5 * P[1:-1, 1:-1] + .125 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=2, keepdims=True)
    N *= -np.sign(N[..., 1].mean())
    f, x = np.clip((hang + .012) / (drop + fan + .012), 0, 1)[None], x[:, None]
    fold = np.zeros(P.shape[:2])
    for c, wide, deep, off in flutes:                         # a round back and a slack flank to one side of it; on the crest itself it is no more than a pucker
        q = (x - c - off * f) / (wide * (.72 + .28 * f)); q = np.where(q < 0, q / 1.28, q / .72)
        fold += deep * (.20 + .80 * f ** .85) * np.clip(np.cos(np.pi / 2 * np.clip(q, -1, 1)), 0, 1) ** 1.7
    fold *= np.clip((hang + .030) / .030, 0, 1)[None]
    d = w / (a - 1); give = np.sqrt(np.maximum(d * d - .6 * np.diff(fold, axis=0) ** 2, (.6 * d) ** 2))      # what goes into the folds is missing from the width; the mesh of the crochet makes up for some of it
    u = np.concatenate([np.zeros((1, m)), np.cumsum(give, 0)]); u -= u[a // 2]
    at = np.linspace(-w / 2, w / 2, a)
    for j in range(m):
        P[:, j], N[:, j] = (np.stack([np.interp(u[:, j], at, X[:, j, c]) for c in range(3)], -1) for X in (P, N))
    P += N * (.0025 + fold + .0014 * f * (.5 + .5 * np.sin(23 * x + 2.6 * f + 1.1 * np.sin(5 * x))))[..., None]
    P[..., 0] += .0030 * f * np.sin(7 * x + .8) - .004 * f    # nobody has straightened it lately
    t = x[:, 0] / 2 + .5
    q = n * t + .16 * np.sin(5.1 * t + .7)                    # which fan, and how far across it: the measure scalloped() draws the hem out by
    deep, r = .44 + .56 * (1 - np.abs(2 * (q % 1) - 1) ** 2.3) ** .62, np.linspace(0, 1, b - k)
    q = .5 - np.abs(q / n % 1 - .5)                           # the photograph has three rosettes side by side: there and back again
    S_ = np.concatenate([np.tile(np.linspace(-tuck, drop, k + 1), (a, 1)), drop + fan * r[None, 1:] * deep[:, None]], 1)
    low = askew * x[:, 0] + .0030 * np.sin(4.3 * x[:, 0] + 1.9)      # it was thrown over the back, not measured
    Q = np.stack([np.stack([np.interp(S_[i] + low[i], hang, P[i, :, c]) for c in range(3)], -1) for i in range(a)])
    over = [[(.012 + .953 * (1 - abs(2 * u - 1)), .965 - .68 * abs(s) / drop) for s in S_[i, :k + 1]] for i, u in enumerate(t)]
    return Q, k, over, [[(.045 + 1.85 * q[i], .752 + .222 * v * deep[i]) for v in r] for i in range(a)]


WALES = (.59387, .49841), (.79309, .49060), (.51282, .97180), (.97131, .01672)      # where the cloth of the scanned cushions (cc_throw_pillows_01) lies near flat and is all one terracotta, from the light tips of the pile down to the ground it stands on


def stuffed(w, h, litres, seed, solid, sink, toe, gap, a=69, b=53, rounds=900):
    """Two panels of cloth, `w` by `h`, sewn face to face, stuffed and set down: springs along, across and on the bias that hardly give when pulled but gather when pushed, a seam drawn in by its cord, `litres` of filling that lies in
    lumps and sinks, and `solid(points)` -> (nearest points, normals) to lean on, no nearer than `gap` (cloth, seam), the whole of it sinking in by `sink`, its lower seam drawn out along the seat by `toe`. In its own frame, Y up it and Z out of its face. Returns the two sheets (a, b, 3) with a common rim."""
    from mathutils import noise
    off = Vector((seed * 3.7, seed * 1.9, seed * 5.3))
    nz = lambda f, k: np.array([[noise.noise(Vector((u * f * w / h, v * f, k)) + off) for v in np.linspace(-1, 1, b)] for u in np.linspace(-1, 1, a)])
    u, v = np.meshgrid(np.linspace(-1, 1, a), np.linspace(-1, 1, b), indexing="ij")
    k = 1 - .026 * (u * v) ** 16
    flat = np.stack([u * w / 2 * k, v * h / 2 * k, np.zeros_like(u)], -1)
    rim = np.ones((a, b), bool); rim[1:-1, 1:-1] = False
    F = np.arange(a * b).reshape(a, b); B = F.copy(); B[~rim] = a * b + np.arange((~rim).sum())
    dome = .045 * ((1 - np.abs(u) ** 2.3) * (1 - np.abs(v) ** 2.3)) ** .56
    X = np.concatenate([(flat + np.dstack([0 * u, 0 * u, dome + .002 * nz(3, 1) * ~rim])).reshape(-1, 3), (flat - np.dstack([0 * u, 0 * u, dome + .002 * nz(3, 2) * ~rim]))[~rim]])
    links = []
    for G in (F, B):                                          # every group of springs touches a point once
        for di, dj, pull, push in ((1, 0, 1, .30), (0, 1, 1, .30), (1, 1, .5, .12), (1, -1, .5, .12), (2, 0, 0, .16), (0, 2, 0, .16), (4, 0, 0, .05), (0, 4, 0, .05)):
            i, j = np.meshgrid(np.arange(a - di), np.arange(max(0, -dj), b - max(0, dj)), indexing="ij"); i, j = i.ravel(), j.ravel()
            for odd in (0, 1):
                q = ((i // di if di else j // dj) % 2) == odd
                p0, p1 = G[i[q], j[q]], G[i[q] + di, j[q] + dj]
                links.append((p0, p1, np.linalg.norm(flat[i[q], j[q]] - flat[i[q] + di, j[q] + dj], axis=1), pull, push))
    loop = np.r_[F[:-1, 0], F[-1, :-1], F[:0:-1, -1], F[0, :0:-1]]; m = len(loop); Lf = flat.reshape(-1, 3)[loop]
    for d, pull, push in ((1, 1, .9), (2, .1, .6), (4, .1, .5), (9, 0, .35)):      # the cord: shorter than the cloth it is sewn to, and loth to bend
        for c in range(2 * d + 1):
            s = np.arange(c, m - d, 2 * d + 1)
            links.append((loop[s], loop[s + d], np.linalg.norm(Lf[s] - Lf[s + d], axis=1) * .970, pull, push))
        s = np.arange(m - d, m)
        links += [(loop[[q]], loop[[(q + d) % m]], np.linalg.norm(Lf[[q]] - Lf[[(q + d) % m]], axis=1) * .970, pull, push) for q in s]
    quads = np.concatenate([np.stack([F[:-1, :-1], F[1:, :-1], F[1:, 1:], F[:-1, 1:]], -1).reshape(-1, 4), np.stack([B[:-1, :-1], B[:-1, 1:], B[1:, 1:], B[1:, :-1]], -1).reshape(-1, 4)])
    tri = np.concatenate([quads[:, :3], quads[:, [0, 2, 3]]])
    fill = np.concatenate([(1 + 1.1 * nz(2.6, 5) + 1.3 * nz(6.5, 7)).ravel(), (1 + 1.1 * nz(2.6, 6) + 1.3 * nz(6.5, 8))[~rim]]).clip(.1) * (1 - .35 * X[:, 1] / (h / 2))      # kapok: it balls, and it goes to the bottom
    keep = np.full(len(X), gap[0]); keep[F[rim]] = gap[1]
    X0, was, V0 = X.copy(), X.copy(), litres / 1000
    c0, at = X0.mean(0), None
    for r in range(rounds):
        settle = r > rounds - 50
        X, was = X + (X - was) * (.5 if settle else .93), X.copy()
        p, q, o = X[tri[:, 0]], X[tri[:, 1]], X[tri[:, 2]]
        area = np.cross(q - p, o - p) / 6
        n = np.stack([np.bincount(tri.ravel("F"), np.tile(area[:, c], 3), len(X)) for c in range(3)], -1)
        push = V0 - (p * area).sum()
        X = X + n * (fill * .30 * push / max(1e-12, (n * n * fill[:, None]).sum()))[:, None]
        for i, j, L, pull, push in links:
            d = X[j] - X[i]; l = np.linalg.norm(d, axis=1)
            d *= (.5 * np.where(l > L, pull, push) * (l - L) / np.maximum(l, 1e-9))[:, None]
            X[i] += d; X[j] -= d
        if not settle:                                        # it stays where it was put
            c = X.mean(0); U, _, Vt = np.linalg.svd((X0 - c0).T @ (X - c)); R = U @ np.diag((1, 1, np.linalg.det(U @ Vt))) @ Vt
            c1 = c0 + sink * min(1, max(0, r / rounds * 2 - .6)); X, was = (X - c) @ R.T + c1, (was - c) @ R.T + c1
        if r > rounds // 5:
            if at is None or r % 6 == 0 or settle:
                at, up = solid(X)
            s = ((X - at) * up).sum(1); X += up * np.maximum(0, keep - s)[:, None]
    E = X[loop]; d = np.roll(E, -1, 0) - np.roll(E, 1, 0); d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True); out = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1)
    over = np.array([((X - e) @ o_)[np.abs((X - e) @ d_) < .015].max() for e, d_, o_ in zip(E, d, out)]).clip(0, .012) + .0015      # last, the seam is pulled out between finger and thumb until its piping stands clear of the stuffing all the way round
    for _ in range(10):
        over = .5 * over + .25 * (np.roll(over, 1) + np.roll(over, -1))
    i, j = np.meshgrid(np.arange(a), np.arange(b), indexing="ij"); hop = np.minimum(np.minimum(i, a - 1 - i), np.minimum(j, b - 1 - j)); near = np.linalg.norm(flat.reshape(-1, 1, 3) - Lf[None], axis=2).argmin(1)
    D = np.interp(hop.ravel(), range(7), (1, .85, .60, .35, .16, .05, 0))[:, None] * (over[:, None] * out)[near]
    D += (np.interp(j.ravel(), (0, 1, 2, 4, 6, 8, 11), (1, .97, .90, .62, .33, .12, 0)) * (1 - .45 * u.ravel() ** 6))[:, None] * toe
    X[:a * b] += D; X[a * b:] += D[~rim.ravel()]
    for _ in range(6):
        at, up = solid(X); s = ((X - at) * up).sum(1); X += up * np.maximum(0, keep - s)[:, None]
    return X[F], X[B]


def corduroy(g, mat, w, h, litres, seed, solid, sink, toe, pitch=.0079, deep=.0018, cord=.0024):
    """A throw cushion in jumbo cord, soft and much leant on, cut `w` by `h` and piped all round. The ribs go up it (Y) and are really there, each a round of pile about `deep` high with a narrow furrow either side: they follow the cloth
    over every dent, no two quite of a width, trodden down in the hollows and standing on the crowns."""
    from mathutils import noise
    off = Vector((seed * 3.7, seed * 1.9, seed * 5.3))
    nz = lambda *p: noise.noise(Vector((*p, 0)[:3]) + off)
    a, b = 69, 53
    sheets = stuffed(w, h, litres, seed, solid, sink, toe, (deep + .0011, cord * 2 + .0009), a=a, b=b)

    def spline(n, t):
        """Catmull-Rom weights: `n` points a unit apart, read at `t`."""
        W, i = np.zeros((len(t), n + 2)), np.clip(t.astype(int), 0, n - 2); f = t - i
        for d, c in enumerate((-f + 2 * f ** 2 - f ** 3, 2 - 5 * f ** 2 + 3 * f ** 3, f + 4 * f ** 2 - 3 * f ** 3, f ** 3 - f ** 2)):
            W[np.arange(len(t)), i + d] = c / 2
        W[:, 1] += 2 * W[:, 0]; W[:, 2] -= W[:, 0]; W[:, n] += 2 * W[:, n + 1]; W[:, n - 1] -= W[:, n + 1]
        return W[:, 1:n + 1]

    ribs = 2 * round(w / pitch / 2)
    edge = np.arange(ribs + 1) + np.r_[0, [.22 * nz(i * 1.7, 31) for i in range(1, ribs)], 0]      # where one rib ends and the next begins
    across = np.array((0, .09, .21, .34, .50, .66, .79, .91))
    s = np.r_[(np.arange(ribs)[:, None] + across).ravel(), ribs]
    U = np.interp(s, np.arange(ribs + 1), edge) / ribs
    y = np.linspace(-1, 1, 97); V = (1 + np.sign(y) * (1 - (1 - np.abs(y)) ** 1.35)) / 2
    Wu, Wv = spline(a, U * (a - 1)), spline(b, V * (b - 1))
    pile = np.sin(np.pi * (s % 1)) ** 1.15
    tall = np.array([1 + .30 * nz(i * 2.3, 47) for i in range(ribs + 1)])[np.minimum(s.astype(int), ribs)]
    hem = np.minimum(np.minimum(U, 1 - U)[:, None] * w, np.minimum(V, 1 - V)[None] * h)
    hem = np.clip(hem / .009, 0, 1); hem = hem * hem * (3 - 2 * hem)
    for up, X in zip((1, -1), sheets):
        n = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); n *= up / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        E = np.pad(X, ((1, 1), (1, 1), (0, 0)), "reflect", reflect_type="odd"); bow = -((E[2:, 1:-1] + E[:-2, 1:-1] + E[1:-1, 2:] + E[1:-1, :-2] - 4 * X) * n).sum(-1) / .005 ** 2      # crown or hollow, 1/m
        soft = np.clip(.98 + .30 * np.tanh(bow / 45) + .22 * np.array([[nz(i * .13, j * .13, 60 + up) for j in range(b)] for i in range(a)]), .35, 1.2)
        stray, lump = (np.array([[nz(i * q, j * q * .8, z + up) for j in range(b)] for i in range(a)]) for q, z in ((.150, 71), (.17, 81)))      # wales wander on worn cloth, and what is under it is not smooth
        P, soft, stray, lump = np.einsum("ik,klc,jl->ijc", Wu, X, Wv), Wu @ soft @ Wv.T, Wu @ stray @ Wv.T, Wu @ lump @ Wv.T
        t = np.einsum("ik,klc,jl->ijc", Wu, np.gradient(X, w / (a - 1), axis=0), Wv)
        P += t * (.0026 * stray * hem)[..., None]
        n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n *= up / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        P += n * ((deep * (pile * tall)[:, None] * soft - .0045 * np.clip(.15 + lump, 0, 1)) * hem)[..., None]
        if up > 0:                                            # the filling has gone to the bottom: the face stands fullest just above the lower cord and rolls over it
            q = np.clip(V / .28, 0, 1)
            sag = .006 * (1 - (2 * U[:, None] - 1) ** 6) * (12.207 * q * (1 - q) ** 4)[None]
            P[..., 2] += sag; P[..., 1] -= .40 * sag
        at, m = len(g.uv), len(V) - 1
        g.grid(P, mat, flip=up < 0)
        for i in range(len(U) - 1):
            nap = WALES[int(np.searchsorted((-1.78, -1.40, -.62), -pile[i] - pile[i + 1]))]
            g.uv[at + 4 * i * m:at + 4 * (i + 1) * m] = [(nap[0] + .0006 * (x - .5), nap[1] + .0006 * (z - .5)) for x, z in ((0, 0), (1, 0), (1, 1), (0, 1))][::up] * m
    X = sheets[0]; p, q = np.linspace(0, 1, 86)[:-1], np.linspace(0, 1, 66)[:-1]
    Wp, Wq = spline(a, p * (a - 1)), spline(b, q * (b - 1)); Wr, Ws = spline(a, (1 - p) * (a - 1)), spline(b, (1 - q) * (b - 1))
    path = np.concatenate([Wp @ X[:, 0], Wq @ X[-1], Wr @ X[:, -1], Ws @ X[0]])
    for _ in range(3):
        path = .5 * path + .25 * (np.roll(path, 1, 0) + np.roll(path, -1, 0))
    d = np.roll(path, -1, 0) - np.roll(path, 1, 0)
    out = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1); path += out / np.linalg.norm(out, axis=1, keepdims=True) * cord * .9
    at = len(g.uv)
    g.tube(path, cord, mat, 14, closed=True)
    cu, cv = WALES[0]
    g.uv[at:] = [(cu + .0006 * (x % 1 - .5), cv + .0006 * (z % 1 - .5)) for x, z in g.uv[at:]]


PILLOW = T(0, .0256, .5446) @ Rz(3) @ Rx(61)      # where the cushion has been set: upright on the seat, against the back


def easy_chair(coll, m):
    """The chair by the window: a compact show-wood easy chair of about 1960, as the joiners of Wan Chai made them for small flats. Two bent rosewood loops, each one stave from the front foot over the arm and down the back leg; between
    them a stuffed seat squab, corded round its edge, and a raked back in the same tapestry, a crocheted cloth over the crest, a cushion. Front -Y, 0.69 wide, 0.52 deep, 0.85 high."""
    from mathutils.bvhtree import BVHTree
    f, c, at = M("rosewood"), M("fabric"), HM @ FL @ m
    g = Geo()
    P, t = bend([(-.202, 0), (-.225, .536), (.196, .503), (.243, 0)], (.074, .072))
    ease = np.exp(-.5 * (np.arange(-7, 8) / 2.2) ** 2)        # steamed wood goes into a bend and out of it by degrees: no lamp may break where the straight meets the arc
    P[7:-7] = np.stack([np.convolve(q, ease / ease.sum(), "valid") for q in P.T], 1)
    way = lambda *k: np.convolve(np.pad(np.interp(t, [q for q, _ in k], [v for _, v in k]), 12, "edge"), np.ones(25) / 25, "valid")
    P[:, 1] -= .0045 * np.sin(np.pi * np.clip((P[:, 0] + .19) / .32, 0, 1)) ** 2 * (P[:, 1] > .45)      # the arm dips a little under the hand
    foot = np.clip(np.minimum(t, 1 - t) * len(t) / 1.5, 0, 1)
    wide = way((0, .035), (.28, .052), (.37, .060), (.48, .060), (.62, .048), (.70, .040), (1, .033)) - .005 * (1 - foot)
    thick = way((0, .029), (.30, .046), (.39, .046), (.50, .038), (.62, .031), (.70, .033), (1, .027)) - .005 * (1 - foot)
    for i, sx in enumerate((-1, 1)):
        stave(g, M("rosewood_mould"), sx * .3140, P, wide, thick, lot=i + 1)
        g.box((sx * .3140, .011, .234), (.024, .424, .046), f, bev=.005, seg=3)      # seat rail, let into both legs
    g.box((0, -.208, .2337), (.604, .036, .0594), f, bev=.005, seg=3); g.box((0, .208, .232), (.604, .022, .050), f, bev=.005, seg=3)
    g.box((0, .002, .2525), (.536, .404, .022), f, bev=.002)      # the deck the squab lies on, let into both cross rails and just inside the piping
    rake, base = 13.0, (0, .1455, .4765)                      # the back: its own plane, X across, Y up the back, Z out of its front
    bk = T(*base) @ Rx(90 - rake)
    g.box((0, .000, -.0505), (.524, .034, .028), f, bk, bev=.005, seg=3); g.box((0, .000, -.0540), (.604, .031, .018), f, bk, bev=.004, seg=3)      # the bar it leans on, shouldered down to pass behind the piping on its way into the arms
    for sx in (-1, 1):
        g.box((sx * .205, .142, -.0470), (.034, .315, .021), f, bk, bev=.004, seg=3)
    marked(g.obj("INT_easychair_frame", coll, at))
    g = Geo(); g.M = T(0, .0035, 0)
    strip = seat_squab(g, c, .542, .469, .020, .26355, .4142, .0135, .0110, lambda y: .4260 + .2305 * max(0, .1612 - y), 3)
    marked(g.obj("INT_easychair_seat", coll, at), strip, g); seat = g
    g = Geo(); g.M = bk @ T(0, .164, 0)
    strip = squab(g, c, outline(.546, .392, .024, .076), -.0370, .0290, .0230, .0010, .0065, 8, bed=-.0362)
    marked(g.obj("INT_easychair_back", coll, at), strip, g); back = g
    V = np.concatenate(g.v)
    tree = BVHTree.FromPolygons(V.tolist(), [tuple(q) for q in g.f])
    Q, k, over, under = antimacassar(tree, w=.400, drop=.142)
    Q, lace, g = unpierced(clear_of(scalloped(Q, 6, .0090), tree, .0022, 12), tree), M("lacework"), Geo()
    a, b = Q.shape[:2]
    off = np.array([[np.array(tree.find_nearest(Vector(p))[1]) for p in row] for row in Q])      # away from the chair
    hem = np.minimum(np.minimum(np.arange(a), a - 1 - np.arange(a))[:, None], (b - 1 - np.arange(b))[None]).clip(0, 5) / 5
    for sheet in (Q, Q + off * (.0008 + .0007 * (1 - hem))[..., None]):      # crochet cotton is a millimetre thick, and thicker where the edging was worked: a second face to every thread
        g.grid(sheet[:, :k + 1], lace, uv=over); g.grid(sheet[:, k:], lace, uv=under)
    n_ = len(g.uv)
    for path, o_, r_, lift, picot in ((np.concatenate([Q[0, 8:], Q[1:, -1], Q[-1, -2:7:-1]]), np.concatenate([off[0, 8:], off[1:, -1], off[-1, -2:7:-1]]), .00055, .0008, .0062), (Q[1:-1, k], off[1:-1, k], .0006, .0010, 0)):
        l_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]      # the edging, a fine thread thrown out into a small knotted loop every 6 mm, and the row of chain stitch the border hangs from
        t_ = np.linspace(0, l_[-1], int(l_[-1] / .00075))
        cord, o_ = (np.stack([np.interp(t_, l_, X[:, q]) for q in range(3)], -1) for X in (path + lift * o_, o_))
        knot = np.sin(np.pi * t_ / picot + .9 * np.sin(t_ * 31)) ** 4 if picot else np.zeros(len(t_))
        out = np.cross(np.gradient(cord, axis=0), o_); out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
        out *= np.sign(((cord - cord.mean(0)) * out).sum(1).mean())
        g.tube(cord + out * (.0013 * knot)[:, None], r_ * (1 + 1.1 * knot + (0 if picot else .5 * np.abs(np.sin(t_ * 900)))), lace, 6)
    g.uv[n_:] = [LACE_SOLID] * (len(g.uv) - n_)
    g.obj("INT_easychair_lace", coll, at)
    v_ = [np.concatenate(q.v) for q in (seat, back)]; inv = PILLOW.inverted()
    tree = BVHTree.FromPolygons([tuple(inv @ Vector(p)) for p in np.concatenate(v_)], [tuple(q) for q in seat.f] + [tuple(i + len(v_[0]) for i in q) for q in back.f])

    def solid(P):
        near = [tree.find_nearest(Vector(p))[:2] for p in P]
        return np.array([p for p, _ in near]), np.array([n for _, n in near])

    g = Geo(); corduroy(g, M("cc_throw_pillows_01_0"), .345, .262, 4.5, 4, solid, *(np.array(inv.to_3x3() @ Vector(q)) for q in ((0, .014, -.006), (0, -.016, 0))))
    g.obj("INT_cushion", coll, at @ PILLOW)


def bent_chair(g, m):
    f = M("teak_bent")
    g.lathe([(.0001, .455), (.185, .455), (.195, .447), (.195, .430), (.0001, .428)], f, 28, m)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g.tube([(c * .15, s * .15, .43), (c * .19, s * .19, 0)], .0125, f, 8, M=m)
    g.tube(sp([(-.17, .10, .45), (-.185, .17, .70), (-.13, .20, .88), (0, .21, .93), (.13, .20, .88), (.185, .17, .70), (.17, .10, .45)], 12), .0135, f, 18, M=m); g.tube(sp([(-.10, .14, .45), (-.11, .18, .68), (0, .195, .80), (.11, .18, .68), (.10, .14, .45)], 12), .0095, f, 14, M=m)      # the two hoops of the back, turned round enough for a lamp to run along them unbroken
    g.tube([(.155 * math.cos(a), .155 * math.sin(a), .24) for a in np.linspace(0, 6.283, 24, endpoint=False)], .008, f, 6, closed=True, M=m)


def table_relief(coll, m, w, l, h, M_=None):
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
    relief("INT_tabletop", coll, G, 1.6, M_ or HM, FL @ m)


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


EAR = ((.0560, .0870), (.0690, .0950), (.0815, .1040), (.0955, .1095), (.1095, .1072), (.1200, .0975), (.1245, .0840), (.1222, .0690), (.1140, .0558), (.1010, .0458), (.0865, .0400), (.0720, .0380), (.0560, .0392))      # middle line of the handle in the pot's own frame (out, up), metres: both ends well inside the clay
PLAIN = (.262, .360)                                          # a place in the photograph of the set (tea_set_01_diff) that is bare glaze for a hand's breadth all round


def round_handled(me):
    """The scanned teapot without the scrolled and spurred handle of its English pattern: that is cut away where it leaves the belly, the belly closed over, and a pulled porcelain ear put in its place, one even strap of
    clay thumbed on at the shoulder and again low down. Returns the verts, faces and corner UVs of the pot, and those of the ear."""
    v = np.array([p.co for p in me.vertices]); uv = np.array([q.vector for q in me.uv_layers.active.uv])
    F = [(list(p.vertices), uv[p.loop_start:p.loop_start + len(p.vertices)].tolist()) for p in me.polygons]
    z, side = v[:, 2], np.abs(v[:, 1]) < .05
    w = side & (z > .045) & (z < .080)                        # the belly is thrown: one axis, and one radius to a course of the mesh, both read off its flanks
    axis = np.linalg.lstsq(np.stack([2 * v[w, 1], *(z[w] ** k for k in range(4))], 1), v[w, 0] ** 2 + v[w, 1] ** 2, rcond=None)[0][0]
    r, row = np.hypot(v[:, 0], v[:, 1] - axis), {}
    for i in np.nonzero(side & (z > .018) & (z < .110))[0]:
        row.setdefault(round(float(z[i]), 3), []).append(r[i])
    hs = np.array(sorted(row)); R = np.array([max(row[h]) for h in hs])
    belly = lambda q: np.interp(q, hs, R)
    off = (v[:, 1] > .0845) | (v[:, 1] > .045) & (np.abs(v[:, 0]) < .0180) & (z > .022) & (r > np.where(z < .106, belly(z) + .0012, .0780))
    F = [(f, u) for f, u in F if not off[f].any()]
    near = {}                                                 # crumbs of its roots that lie against the belly go with it
    for n, (f, _) in enumerate(F):
        for i in f:
            near.setdefault(i, []).append(n)
    keep, todo = set(), [0]
    while todo:
        n = todo.pop()
        if n not in keep:
            keep.add(n); todo += [q for i in F[n][0] for q in near[i] if q not in keep]
    F = [q for n, q in enumerate(F) if n in keep]
    one = {}                                                  # edges that have lost the face on their other side, in the sense in which that face ran along them
    for f, u in F:
        for a, b, p in zip(f, f[1:] + f[:1], u[1:] + u[:1]):
            one[a, b] = p
    rim = {b: (a, p) for (a, b), p in one.items() if (b, a) not in one and v[a, 1] > .045 and v[b, 1] > .045 and .020 < v[a, 2] < .108}      # each hole, walked round the way its filling will lie
    V = v.tolist()
    while rim:                                                # each hole is drawn together in three courses that lie on the belly
        a = next(iter(rim)); loop = []
        while a in rim:
            b, p = rim.pop(a); loop.append((a, p)); a = b
        ids, us = [i for i, _ in loop], np.array([p for _, p in loop])
        P = v[ids]; c, n = P.mean(0), len(ids)
        for t in (.34, .68):
            q = P * (1 - t) + c * t
            q[:, :2] = (0, axis) + (q[:, :2] - (0, axis)) * (belly(q[:, 2]) / np.hypot(q[:, 0], q[:, 1] - axis))[:, None]
            new = list(range(len(V), len(V) + n)); V += q.tolist()
            F += [([ids[j], ids[(j + 1) % n], new[(j + 1) % n], new[j]], [us[j].tolist()] * 4) for j in range(n)]
            ids = new
        c[:2] = (0, axis) + (c[:2] - (0, axis)) * belly(c[2]) / np.hypot(c[0], c[1] - axis); V.append(c.tolist())
        F += [([ids[j], ids[(j + 1) % n], len(V) - 1], [us[j].tolist()] * 3) for j in range(n)]
    L = sp([(0, y, h) for y, h in EAR], 9)
    k, n = len(L), 28
    tn = np.gradient(L, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    root = np.exp(-((s - .0140) / .0085) ** 2) * (s > .0140) + (s <= .0140); root = np.maximum(root, np.exp(-((s[-1] - s - .0155) / .0085) ** 2) * (s[-1] - s > .0155) + (s[-1] - s <= .0155))      # thumbed on: it broadens into the belly
    wide, thick = .0064 - .0007 * s / s[-1] + .0030 * root, .0050 - .0007 * s / s[-1] + .0023 * root
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    out = np.cross(tn, (1.0, 0, 0))
    E = L[:, None] + (wide[:, None] * np.cos(a))[..., None] * np.array((1.0, 0, 0)) + (thick[:, None] * np.sin(a))[..., None] * out[:, None]
    at = lambda i, j: (PLAIN[0] - s[-1] / 2 + s[i], PLAIN[1] + .034 * (j / n - .5))
    H = [([i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n], [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]) for i in range(k - 1) for j in range(n)]
    return (np.array(V), F), (E.reshape(-1, 3), H)


def teapot(coll, m, h):
    """The scanned pot and its lid at m, h high, their facets turned round (a 32-sided belly shows its corners against the dark wood) and the handle made new."""
    parts, dim = props._load("tea_set_01", ("teapot",))
    for i, (me, q) in enumerate(parts):
        body = len(me.vertices) > 3000
        (V, F), ear = round_handled(me) if body else ((np.array([p.co for p in me.vertices]), [(list(p.vertices), [me.uv_layers.active.uv[c].vector[:] for c in p.loop_indices]) for p in me.polygons]), None)

        def mesh(name, V, F):
            new = bpy.data.meshes.new(name)
            new.from_pydata(V.tolist(), [], [f for f, _ in F])
            new.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.array([p for _, u in F for p in u], np.float32).ravel())
            new.materials.append(me.materials[0])
            return new
        o = bpy.data.objects.new("pot", mesh("pot", V, F)); bpy.context.scene.collection.objects.link(o)
        sm = o.modifiers.new("Round", "SUBSURF"); sm.levels = sm.render_levels = 2
        bpy.context.view_layer.update()
        fine = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        old = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(old)
        V = np.array([p.co for p in fine.vertices]); uv = np.array([p.vector for p in fine.uv_layers[0].uv]).tolist()
        F = [(list(p.vertices), uv[p.loop_start:p.loop_start + len(p.vertices)]) for p in fine.polygons]
        bpy.data.meshes.remove(fine)
        if ear:
            F += [([len(V) + j for j in f], u) for f, u in ear[1]]; V = np.concatenate([V, ear[0]])
        done = mesh("cc_teapot_ear" if body else "cc_teapot_lid", V, F)
        done.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); done.update()
        inst(done, f"INT_teapot_{i}", coll, m @ S(h / dim[2]) @ q)


def tea_tray(g, coll, x, y, z, M_=None):
    """Turned rosewood tray carrying the scanned tea set, glazed celadon."""
    f = M("rosewood")
    g.lathe([(.0001, 0), (.200, 0), (.218, .010), (.224, .034), (.215, .035), (.206, .013), (.0001, .010)], f, 64, T(x, y, z))
    B = (M_ or HM) @ FL @ T(x, y, z + .0115)
    teapot(coll, B @ T(.040, -.050, 0) @ Rz(200), .190)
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


OCT = .104                                                    # side of an octagon in the hall (core/mats.py foyer_tile); its joints lie at whole multiples of it from the origin


def foyer_floor(g, x0, x1, y0, y1):
    """The tiled floor of the hallway from x0, y0 to x1, y1: whole octagons only, cut off along their joints with half a diamond at every one, and round them the border it was laid with: an ochre course two bricks wide and
    a plain cream one out to the wall and, at the arch, to the brass. No stripe lies over the pattern any more, and no sliver of it comes up again beyond."""
    a0, a1, b0, b1 = OCT * math.ceil((x0 + .12) / OCT), OCT * math.floor((x1 - .12) / OCT), OCT * math.ceil((y0 + .20) / OCT), OCT * math.floor((y1 - .20) / OCT)
    g.quad((a0, b0, 0), (a1, b0, 0), (a1, b1, 0), (a0, b1, 0), M("foyer_tile"))
    grout, oc, cream, j = M("joint_silt"), M("border_ochre"), own("foyer_cream", "enamel_cream"), .0022      # j: a joint
    for p, q in (((x0, y0), (a0, y1)), ((a1, y0), (x1, y1)), ((a0, y0), (a1, b0)), ((a0, b1), (a1, y1))):
        g.quad((p[0], p[1], -.0006), (q[0], p[1], -.0006), (q[0], q[1], -.0006), (p[0], q[1], -.0006), grout)

    def tile(xa, ya, xb, yb, m):
        if xb - xa > .006 and yb - ya > .006:
            g.box(((xa + xb) / 2, (ya + yb) / 2, -.0015), (xb - xa - j, yb - ya - j, .0040), m, bev=.0007)

    def course(e0, e1, step, m, slip=0.0):
        """One ring of tiles, e0 to e1 outside the field, each `step` long, mitred nowhere: the sides run through, the ends butt against them."""
        for xa, xb in ((a0 - e1, a0 - e0), (a1 + e0, a1 + e1)):
            Y = [b0 - e1, *np.arange(b0 - e1 + slip + step * .5, b1 + e1 - step * .3, step), b1 + e1]
            for ya, yb in zip(Y, Y[1:]):
                tile(max(xa, x0), max(ya, y0), min(xb, x1), min(yb, y1), m)
        for ya, yb in ((b0 - e1, b0 - e0), (b1 + e0, b1 + e1)):
            X = [a0 - e0, *np.arange(a0 - e0 + slip + step * .5, a1 + e0 - step * .3, step), a1 + e0]
            for xa, xb in zip(X, X[1:]):
                tile(xa, max(ya, y0), xb, min(yb, y1), m)
    course(0, .030, OCT / 2, oc); course(.030, .060, OCT / 2, oc, OCT / 4)
    course(.060, .125, OCT, cream); course(.125, .32, OCT, cream, OCT / 2)


def shell(coll):
    fy0, fy1 = W.FOYER
    lx0, ly0, lx1, ly1 = W.LIVING
    rx0, ry0, rx1, ry1 = W.REAR
    nx0, ny0, nx1, ny1 = W.NOOK
    ox0, ox1 = W.OPENING
    (hr, hl), (ar, al_) = W.HALL_X, W.ARCH_X                  # foyer and arch: right and left ends (interior left is +X)
    win = lambda x: [(x - b, z0 - HZ, x - a, z1 - HZ, .07, .07) for a, z0, b, z1 in W.WINDOWS]
    SC = (1.96, 3.50, .58, 2.12)                              # lattice screen: y0, y1, z0, z1
    ARCH, WIDE, LATT = (.04, .076), (.06, .076), (.045, .092)      # what the casings of the arch, the broad opening and the screen cover of the paper: beside the hole, above it
    g = geo()
    g.tide = []                                               # (first vertex, trim_edge of the vertices from there on), one entry a papered wall
    wall(g, (hl, fy1), (hl, fy0)); wall(g, (hr, fy0), (hr, fy1), slip=fy0 - .45)      # the long right-hand wall of the hallway: papered and panelled from the door to the arch, not one opening in it
    wall(g, (hl, fy0), (hr, fy0), [(hl - W.JAMB - .027, 0, hl - TIP + .003, W.DOOR_H - .02, .133, .12)], trim=(.136, .130), strip=True); wall(g, (hr, fy1), (hl, fy1), [(ar - hr, 0, al_ - hr, 2.32, *ARCH)], strip=True)      # round the door the paper runs in under the architrave and the dado stops at it
    g.box((hr - .05, (fy0 + fy1) / 2, CL / 2), (.09, fy1 - fy0 + .10, CL), M("trim_black"))      # the brickwork behind that wall: no street light comes through it
    g.boards = 71                                             # every board from here on is cut where it always was: the grain of the rooms is signed off
    wall(g, (rx1, ry0), (rx0, ry0), [(rx1 - ox1, 0, rx1 - ox0, 2.35, *WIDE), (rx1 - al_, 0, rx1 - ar, 2.32, *ARCH)])
    wall(g, (lx0, ly1), (lx1, ly1), [(ox0 - lx0, 0, ox1 - lx0, 2.35, *WIDE)])
    wall(g, (lx1, ly0), (lx0, ly0), win(lx1))
    wall(g, (lx0, ly0), (lx0, ly1))
    wall(g, (lx1, ly1), (lx1, ly0), [(ly1 - SC[1], SC[2], ly1 - SC[0], SC[3], *LATT)], slip=.46)      # frames the scroll between two climbing boughs in i01
    wall(g, (nx0, ny0), (nx0, ny1), [(SC[0] - ny0, SC[2], SC[1] - ny0, SC[3], *LATT)])
    wall(g, (nx0, ny1), (nx1, ny1), paper="wallpaper_nook"); wall(g, (nx1, ny1), (nx1, ny0), paper="wallpaper_nook"); wall(g, (nx1, ny0), (nx0, ny0), paper="wallpaper_nook")
    wall(g, (rx0, ry0), (rx0, ry1)); wall(g, (rx0, ry1), (rx1, ry1)); wall(g, (rx1, ry1), (rx1, ry0))
    o = g.obj("INT_walls", coll, HM)
    t = np.zeros(g.nv, np.float32)
    for i, v in g.tide:
        t[i:i + len(v)] = v
    if len(o.data.vertices) != len(t):
        raise RuntimeError("INT_walls lost vertices")
    o.data.attributes.new("trim_edge", "FLOAT", "POINT").data.foreach_set("value", t)
    g = geo()
    ce, pq = M("ceiling"), M("parquet")
    for x0, y0, x1, y1 in ((hr, fy0, hl, ry0), W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0)):
        g.quad((x0, y0, CL), (x0, y1, CL), (x1, y1, CL), (x1, y0, CL), ce)
    for x0, y0, x1, y1 in (W.LIVING, W.REAR, W.NOOK, (ox0, ly1, ox1, ry0), (lx1, SC[0], nx0, SC[1])):
        g.quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), pq)
    foyer_floor(g, hr, hl, fy0 - .10, ry0)
    dg = M("rosewood")
    g.box(((ar + al_) / 2, ry0 + .01, .004), (al_ - ar, .07, .010), M("brass"), bev=.003)
    mx, my, nx_, ny_ = .86, .30, 116, 40                       # coir mat with a real, trodden pile
    rr, mc = random.Random(8), .36
    pile = [[(mc - mx / 2 + mx * i / nx_, fy0 + .02 + my * j / ny_, .009 + (0 if min(i, j, nx_ - i, ny_ - j) == 0 else rr.uniform(.0, .006) - .003 * math.exp(-((i / nx_ - .5) / .22) ** 2))) for j in range(ny_ + 1)] for i in range(nx_ + 1)]
    g.grid(pile, M("coir"), smooth=False); g.box((mc, fy0 + .02 + my / 2, .0045), (mx, my, .008), M("coir"))
    g.obj("INT_floors", coll, HM)
    g = geo()                                                 # joinery
    casing(g, ar + .02, al_ - .02, (fy1 + ry0) / 2, 2.30); casing(g, ox0, ox1, (ly1 + ry0) / 2, 2.33); casing(g, SC[0], SC[1], (lx1 + nx0) / 2, SC[3] + .02, .14, .09, "y")
    meander_arch(g, (ar + al_) / 2, (fy1 + ry0) / 2, al_ - ar - .16, 2.270)      # stepped fretwork hanging in the foyer arch, its top rail let into the head
    keyed_screen(g, frame(Vector(((lx1 + nx0) / 2, SC[1] - .03, SC[2] + .02)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), SC[1] - SC[0] - .06, SC[3] - SC[2] - .03, 16, 17, mat="screen_fret")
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


def window_room(coll):
    lx0, ly0, lx1, ly1 = W.LIVING
    g = geo()
    coffee_table(g, T(3.62, 1.52, 0), .88, 1.10, .42)
    table_relief(coll, T(3.62, 1.52, 0), .88, 1.10, .42)
    tea_tray(g, coll, 3.70, 1.36, .421)
    novel(g, T(3.36, 1.76, .4215) @ Rz(-66) @ S(1.32))
    g.obj("INT_table", coll, HM)
    g = geo()
    P = [[(2.30 + 2.05 * i / 40, .56 + 2.10 * j / 42, .006 + .003 * math.sin(i * .7 + j * .4)) for j in range(43)] for i in range(41)]
    g.grid(P, M("rug"), uv=[[(i / 40, j / 42) for j in range(43)] for i in range(41)])
    g.obj("INT_rug", coll, HM)
    g = geo()
    F = lambda x, y, a: T(x, y, 0) @ Rz(a)                    # furniture fronts face local -Y
    cabinet(g, F(5.19, 1.28, -90), 1.14, .38, .84, [(.24, "ddd"), (.76, "cccc")], legs=.10)
    cabinet(g, F(4.14, 3.27, 0), .56, .42, 1.12, [(.22, "d"), (.25, "d"), (.25, "d"), (.28, "cc")], legs=.05, pull=turned_pull)
    ginger_jar(g, 5.18, 1.71, .842, .32, "porcelain")
    for i, (c, y_, a, h) in enumerate((("23", 1.535, 0, .215), ("41", 1.500, 0, .205), ("15", 1.468, 1, .225), ("47", 1.434, 0, .200), ("62", 1.395, -9, .210))):      # scanned cloth-bound books, the last one leaning
        prop("decorative_book_set_01", f"INT_book_{i}", coll, HM @ FL @ T(5.18, y_, .842) @ Rz(-90) @ Ry(-a), h=h, only=(f"book_hardcover_01_cover{c}",))
    g.lathe([(.0001, 0), (.058, 0), (.060, .024), (.056, .028), (.0001, .030)], M("brass"), 28, T(5.12, 1.345, .842))
    radio(g, F(5.19, 1.10, -90) @ T(0, 0, .842))
    pot(g, 4.05, 3.27, 1.122, .085, .14); prop("calathea_orbifolia_01", "INT_calathea_chest", coll, HM @ FL @ T(4.05, 3.27, 1.235) @ Rz(40), h=.27, only=("_a",))
    g.box((4.28, 3.27, 1.155), (.17, .13, .066), M("mail_brown"), bev=.006); g.box((4.28, 3.27, 1.176), (.174, .134, .008), M("brass"))
    scroll(g, frame(Vector((lx1 - .004, 1.24, 1.545)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), .368, .630, "scroll")      # from the armchair: wire and tack in the picture, wallpaper over them, and under its foot ten centimetres of bare wall before the wireless begins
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
    easy_chair(coll, T(3.100, .6145, 0) @ Rz(180.5))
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
    vase(g, x, y, .746, .20); spray(g, x, y, .900, 11)
    scroll(g, frame(Vector((7.346, 3.32, 1.38)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), .88, .40, "landscape_nook", hung=False)
    zl, kl = 1.585, .83                                      # the lamp hangs low over the table. A small one for a small nook: cap and cord stand free under the lintel of the screen, and less of the painting is behind it. Its middle is that of L_nook_pendant (core/rig.py) and stays so: a centimetre off, and the walls take a third of a stop more light
    LM = T(x, y, zl) @ S(kl)
    g.cyl((x, y, zl + .168 * kl), (x, y, CL), .0036, M("cable"), 6); g.lathe([(.05, CL - .03), (.045, CL)], M("brass"), 20, T(x, y, 0))
    g.lathe([(.0480, .074), (.0600, .078), (.0625, .084), (.0600, .090), (.0535, .093), (.0520, .104), (.0500, .110), (.0405, .114), (.0385, .127), (.0365, .133), (.0245, .137), (.0225, .153), (.0200, .159), (.0085, .162), (.0070, .168), (.0050, .171), (.0001, .172)], M("brass_sconce"), 48, LM)      # the gallery: three steps of old brass gone brown, a finger wider than the neck of the globe
    for r_, z_, k_ in ((.0618, .084, .0022), (.0512, .110, .0017), (.0375, .133, .0014)):      # each with a bead turned on its edge, rubbed bright
        g.lathe([(r_ + k_ * math.cos(a), z_ + k_ * math.sin(a)) for a in np.linspace(-2.2, 2.2, 9)], M("brass_dull"), 40, LM)
    d_ = geo(); d_.lathe([(.0001, -.056), (.020, -.058), (.022, -.062), (.020, -.066), (.012, -.072), (.009, -.082), (.004, -.088), (.0001, -.096)], M("brass_dull"), 32, LM)
    d_.obj("INT_nook_finial", coll, HM).visible_shadow = False      # a finial under the globe, small: the lamplight falls past it onto the blossom and the table
    lamp_ = geo(); lamp_.lathe([(.0001, -.030), (.022, -.022), (.029, .004), (.022, .032), (.012, .050)], M("lamp_core"), 20, LM)
    o_nb = lamp_.obj("INT_nook_bulb", coll, HM)
    o_nb.visible_shadow = o_nb.visible_diffuse = False        # L_nook_pendant sits in the middle of it: the lamp must not stand in its own light
    n = 224                                                  # fourteen-lobed blown globe, amber glass, squat as a pumpkin, the lobes drawn in sharply where the ribs of the mould stood
    P = []
    for i in range(n):
        a, row = 2 * math.pi * i / n, []
        for t in np.linspace(0, 1, 26):
            b_ = math.sin(math.pi * t)
            rr = (.050 + .056 * max(b_, 0) ** .62 - .036 * t ** 5) * (1 + .085 * abs(math.sin(7 * a)) ** .7 * b_ - .025 * b_)
            row.append((rr * math.cos(a), rr * math.sin(a), .086 - .150 * t))
        P.append(row)
    q_ = geo(); q_.grid(P, M("shade_amber"), closed_u=True, M=LM, uv=[[(i / n, t) for t in np.linspace(0, 1, 26)] for i in range(n + 1)])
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
    ux, uy = hw - .244, 1.505                                   # straight porcelain cylinder for the umbrella, stood off from the chest towards the door so that half of it shows past the drawers: 30 mm outside the sweep of the leaf (y 1.367 at its tip), 15 mm beside his trousers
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
    plaque(g, T(hr + .003, 1.98, 1.56) @ Rz(90), "fu", .285)      # on the right-hand wall, across from the lamp
    drop_bowl(g, .36, 1.95)
    g.obj("INT_foyer_lights", coll, HM)
    lamp_bulbs(coll, "INT_foyer_lamp")


def rear_room(coll):
    rx0, ry0, rx1, ry1 = W.REAR
    g = geo()                                                 # radio cabinet and landscape left of the arch
    cabinet(g, T(1.58, 3.87, 0) @ Rz(180), .80, .36, .78, [(1.0, "cc")], legs=.16)
    runner(g, T(1.58, 4.065, .781) @ Rz(180), .70, .36, .095)
    ginger_jar(g, 1.82, 3.86, .784, .30); radio(g, T(1.43, 3.87, .784) @ Rz(180), variant=1)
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
    for x, w, h, art in ((-.28, .46, .92, "scroll"), (.97, .92, .54, "landscape")):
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
    g.lathe(thrown([(.0400, 0), (.0441, .010), (.0485, .022), (.0514, .035), (.0518, .048), (.0488, .061), (.0412, .0735), (.0340, .082)], [(.0352, .0835), (.0394, .0848), (.0400, .0872), (.0388, .0908), (.0340, .0945), (.0220, .0982), (.0110, .0998)],
                   [(.0100, .1012), (.0102, .1050), (.0118, .1085), (.0120, .1110), (.0104, .1130), (.0060, .1139), (.0001, .1140)]), M("clay_pot"), 96, T(cx - .06, y0 + .37, zc))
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
    g.lathe(thrown([(.0500, 0), (.0567, .010), (.0632, .022), (.0683, .038), (.0700, .054), (.0679, .070), (.0618, .085), (.0531, .0965), (.0460, .104)], [(.0466, .1052), (.0494, .1064), (.0500, .1084), (.0492, .1120), (.0460, .1152), (.0360, .1192), (.0240, .1222), (.0150, .1238)],
                   [(.0128, .1254), (.0119, .1300), (.0122, .1340), (.0148, .1376), (.0169, .1404), (.0168, .1428), (.0138, .1450), (.0070, .1459), (.0001, .1460)]), M("clay_pot"), 96, T(cx + .12, W.STOVE_Y + .60, zc))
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
    foyer(coll)
    rear_room(coll)
    window_room(coll)
