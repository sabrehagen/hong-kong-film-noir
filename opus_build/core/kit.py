"""Shared street kit: signs (lightbox + bent-tube neon), trusses, windows, AC
units, pipework, cages and shopfronts. Repeated parts are returned as meshes so
callers place them as linked duplicates."""
import json, math, random
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from . import paths
from .geo import Geo, T, Rx, Ry, Rz, frame, inst
from .mats import M
from .signs_data import ART_K                                # artwork quad inside its tray

_signs = None
FLOAT = {"seafood": (.056, .119)}                             # signs whose letters float: (back, face) over the enamel, in metres of the sign. The hero hangs at .87: 45 mm of air, then 55 of acrylic, as in R22, where the owner wants them: from the kerb the standoff is part of where the letters are seen to hang
SINK = {}                                                     # {sign: metres} its red glass hangs lower than the artwork behind it was drawn. The hero's hung .030 low from R24 to R27 and crowded the English line: it is back where R22 had it. core/mats.py FLOATS must say the same (face, sink). The painting, the English line and the border never move (sealed: fidelity/lock_pins.json)


def spec(name):
    global _signs
    if _signs is None:
        _signs = json.load(open(f"{paths.TEX}/signs.json"))
        for n, dy in SINK.items():
            for q in (*(t["p"] for t in _signs[n]["tubes"]), *_signs[n]["tray"]):
                q[:] = [(x, y - dy) for x, y in q]
    return _signs[name]


def octagon(w, h, step, inset):
    """Neon border: rectangle, or HK stepped fret corners when step > 0."""
    x, y = w / 2 - inset, h / 2 - inset
    if step <= 0:
        r = min(.10, h * .1)
        P = []
        for cx, cy, a in ((x - r, y - r, 0), (-x + r, y - r, 90), (-x + r, -y + r, 180), (x - r, -y + r, 270)):
            P += [(cx + r * math.cos(math.radians(a + q * 22.5)), cy + r * math.sin(math.radians(a + q * 22.5))) for q in range(5)]
        return P
    s, t = step, step * .5
    q = [(x, y - s), (x - t, y - s), (x - t, y - t), (x - s, y - t), (x - s, y)]
    P = []
    for sx, sy, rev in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)):
        c = [(a * sx, b * sy) for a, b in q]
        P += c[::-1] if rev else c
    return P


def tube_supports(g, pts, z, m, r=.009, step=.95):
    """Clear glass stand-offs behind a tube, one about every metre: a post on a small steel foot. They end at its back; nothing goes round the lit front."""
    P = np.array(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
    for s in np.arange(step * .5, L[-1], step):
        x, y = np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])
        g.cyl((x, y, .0), (x, y, z - r), .0046, m, 6, caps=False)
        g.lathe([(.013, .0), (.012, .005), (.006, .008)], M("alu"), 8, T(x, y, .001))


def border_runs(P, run=4.5, gap=.017, start=.37):
    """Cut a closed border into the few long lengths it was bent in, as on the Gold signs: the lit lengths, and the two or three joints between the end of one and
    the start of the next. No joint within 40 mm of a bend: it slides along the straight. `start` shifts them round the loop, so a pair of loops never breaks in the same place."""
    Q = np.array([*P, P[0]], float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n, L = max(2, round(s[-1] / run)), s[-1]
    at = lambda q: (float(np.interp(q % L, s, Q[:, 0])), float(np.interp(q % L, s, Q[:, 1])))
    cuts, K = (np.arange(n) + start) * L / n, np.r_[s[:-1], s[:-1] + L]
    for i in range(n):
        c = K[np.argmin(np.abs(K - cuts[i]))]
        if abs(c - cuts[i]) < .040:
            cuts[i] = c + .060
    lit = [[at(a), *(at(q) for q in K if a + .004 < q < b - .004), at(b)] for a, b in ((cuts[i] + gap / 2, (cuts[i + 1] if i + 1 < n else cuts[0] + L) - gap / 2) for i in range(n))]
    return lit, [(l[-1], m[0]) for l, m in zip(lit, lit[1:] + lit[:1])]


def fret(w, h, inset, p, z, tip=.041, dip=.0215, reach=.042, joint=(.56, .42)):
    """A double border with a Huiwen knot in every corner, as on the seafood sign of Gold, drawn on a lattice of its own pitch p. Returns (outer, inner, held): the lengths of glass as (x, y, z) with square corners, and
    the straights inside the knots that rest on a stand-off. The inner line steps in two pitches, runs on into the corner, goes once round a small square, crosses itself and steps back out to the next side: four
    lengths, one knot each, that meet on the straights at `joint`. The outer line is a length a side; both its ends turn in beside a knot and stop `tip` short of it, where the electrodes go through the board. No tube
    runs through another: at the crossing the upright leg dips `dip` behind the level one, within `reach` of it either way."""
    X, Y = w / 2 - inset, h / 2 - inset
    a, c, o = .5 * p, 2.5 * p, 4.5 * p                        # the square runs from a to c in from the outer line, the step from c to o
    under = [(c, c + t * reach, z - dip * (1 + math.cos(math.pi * t)) / 2) for t in np.linspace(-1, 1, 13)]
    knot = [(o, p, z), (o, c, z), (a, c, z), (a, a, z), (c, a, z), *under, (c, o, z), (p, o, z)]      # from the top or bottom line round to the upright one
    turn = ((1, 1, 1), (1, -1, -1), (-1, -1, 1), (-1, 1, -1))      # the corners clockwise from the top right, and which way round each knot is met
    put = lambda i, q: [np.array((turn[i][0] * (X - u), turn[i][1] * (Y - v), z_)) for u, v, z_ in q]
    K = [put(i, knot[::turn[i][2]]) for i in range(4)]
    J = [K[i][-1] + (K[(i + 1) % 4][0] - K[i][-1]) * joint[(i + 1) % 2] for i in range(4)]
    end = lambda q, to: q + (to - q) / np.linalg.norm(to - q) * .0085      # half the gap between two electrodes
    hook = [(c + p, c - tip, z), (c + p, 0, z)], [(c - tip, c + p, z), (0, c + p, z)]      # how a level line, and an upright one, ends beside a knot
    outer = [put(i, hook[(i + 1) % 2]) + put((i + 1) % 4, hook[(i + 1) % 2][::-1]) for i in range(4)]
    inner = [[end(J[i - 1], K[i][0]), *K[i], end(J[i], K[i][-1])] for i in range(4)]
    return outer, inner, [put(i, q) for i in range(4) for q in (knot[:2], knot[2:4], knot[3:5], knot[-2:])]


def bent(P, R=.0135, n=4):
    """The same length with its square corners bent over the flame: quarter turns of radius R in n steps."""
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        d, e = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        out += [b] if d @ e > .5 else [b - d * R * (1 - math.sin(t)) + e * R * (1 - math.cos(t)) for t in np.linspace(0, math.pi / 2, n + 1)]
    return [*out, P[-1]]


def fret_border(g, w, h, b, z=.040):
    """The glass of fret() on its board: the outer lengths end like those of bent_letters(), the inner ones meet in silicone boots."""
    r, glass, boot, post = b["r"], M("neon_" + b["c"]), M("silicone"), M("glass_post")
    outer, inner, held = fret(w, h, b["inset"], b["pitch"], z)
    bent_letters(g, dict(c=b["c"], r=r, e=.011, p=[[q[:2] for q in bent(P)] for P in outer]), z, step=.62)
    for P, N in zip(inner, inner[1:] + inner[:1]):
        g.tube(bent(P), r, glass, 12)
        x, y = P[-1], N[0]
        d = (y - x) / np.linalg.norm(y - x) * .007
        g.tube([x - d, x, y, y + d], [r * 1.06, r * 1.12, r * 1.12, r * 1.06], boot, 12)
    for q in [*held, *(P[:2] for P in inner), *(P[-2:] for P in inner)]:
        tube_supports(g, q, z, post, r, min(.95, np.linalg.norm(q[1] - q[0])))


TUBE_R = .0118                                              # border tube radius


def shapes(L):
    """What the closed outlines in L (n x 2 arrays) enclose, one at a time: (index of the outline, its loops: outline counter-clockwise, holes clockwise; their points in one row; triangles, counter-clockwise)."""
    def inside(p, q):
        x, y = q[:, 0], q[:, 1]
        x1, y1 = np.roll(x, -1), np.roll(y, -1)
        c = ((y > p[1]) != (y1 > p[1])) & (p[0] < (x1 - x) * (p[1] - y) / np.where(y1 == y, 1e-9, y1 - y) + x)
        return c.sum() % 2 == 1
    area = [float((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()) / 2 for q in L]
    par = [[j for j in range(len(L)) if j != i and abs(area[j]) > abs(area[i]) and inside(q[0], L[j])] for i, q in enumerate(L)]
    ccw = lambda a, s=1: [tuple(v) for v in (a if (a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]).sum() * s > 0 else a[::-1])]
    for i, q in enumerate(L):
        if len(par[i]) % 2:
            continue
        loops = [ccw(q)] + [ccw(L[j], -1) for j in range(len(L)) if i in par[j] and len(par[j]) == len(par[i]) + 1]
        pts = [p for l in loops for p in l]
        yield i, loops, pts, [tuple(t if (Vector(pts[t[1]]) - Vector(pts[t[0]])).cross(Vector(pts[t[2]]) - Vector(pts[t[0]])) > 0 else t[::-1]) for t in tessellate_polygon([[Vector((*p, 0)) for p in l] for l in loops])]


def returns(g, loops, z0, z1, mat, v0, v1, M_):
    """The walls of a letter from z0 up to z1; v0 to v1 is how near the tube the shader takes them to be."""
    for l in loops:
        n = len(l)
        g.add([(*p, z0) for p in l] + [(*p, z1) for p in l], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, [[(0, v0), (1, v0), (1, v1), (0, v1)]] * n, False, M_)


def channel_letters(g, name, z0, d, k=1.0, at=(0, 0), M_=None, slim=False, lift=0.0):
    """Red-flashed acrylic channel letters: every stroke is a shallow lit tray standing off the board, closed at the face,
    with the bent tube run round its rim. Holes come from the nesting of the contours. `slim`: the 14 mm glass of
    old, for the signs over the gutter, whose mirror images at f0744 sit close under the ceiling of their gate.
    `lift`: the letters float, their backs that far off the board. Such a tray is wider than its tube (`tray` in signs.json): the ledge of red acrylic round the glass keeps its light, and its mirror image, off the wet
    enamel below, so that what lies there is the shadow of the letter. letter_backs() closes it."""
    s = spec(name)
    tubes, uv_of = s["tubes"], lambda a: ((np.asarray(a, float) - np.array(at)) / k + (0, SINK.get(name, 0))) / (s["w"], s["h"]) + .5      # the face reads its own sign's distance map, where the artwork has it
    L = [np.array(t["p"], float) * k + np.array(at) for t in tubes]
    mm = (M_ or Matrix()) @ T(0, 0, z0)
    for i, loops, pts, tri in shapes(L):
        U = uv_of(pts)
        g.add([(*p, d) for p in pts], tri, M("letter_" + name), [[tuple(U[i]) for i in t] for t in tri], False, mm)
        if not lift:
            returns(g, loops, 0, d, M(f"letter_{tubes[i]['c']}_side"), 0, d, mm)
    if lift:
        side = M(f"letter_{tubes[0]['c']}_side")
        for _, loops, pts, tri in shapes([np.array(q, float) * k + np.array(at) for q in s["tray"]]):
            g.add([(*p, d - .001) for p in pts], tri, side, [[(0, .05)] * 3] * len(tri), False, mm)      # the ledge, a millimetre behind the face
            returns(g, loops, lift, d - .001, side, 0, .05, mm)
    for t, q in zip(tubes, L):
        rad = t["r"] * min(1, k * 1.05)
        rad, n = (max(.0042, rad * .82), 7) if slim else (max(.0060, rad * .94), 12)      # never under 12 mm of glass: less is thinner than a pixel at Shot 04. Twelve sides turn 30 degrees each, under the 35 at which mesh() cuts facets
        up = .0075 if slim else max(.0075, rad + .0006)       # its back clears the acrylic
        g.tube([(x, y, z0 + d + up) for x, y in q], rad, M("neon_" + t["c"]), n, closed=True, M=M_)


def letter_backs(g, name, z0, lift, floor, k=1.0, at=(0, 0), step=.26):
    """What closes floating letters behind and carries them: black sheet over the back of every tray, no light through it, and glass pegs on steel feet from the board (at z = floor) up to it, all of them under the
    strokes. Apart from channel_letters() because its materials come after those of the border: the order of the slots on the hero sign is sealed (fidelity/lock_pins.json)."""
    s = spec(name)
    trays = [np.array(q, float) * k + np.array(at) for q in s["tray"]]
    bk, post, foot = M("silicone"), M("glass_post"), M("alu")
    for _, _, pts, tri in shapes(trays):
        g.add([(*p, z0 + lift) for p in pts], [t[::-1] for t in tri], bk)
    for _, loops, pts, tri in shapes([np.array(t["p"], float) * k + np.array(at) for t in s["tubes"]]):
        P = np.array(pts)
        rim = np.concatenate([np.stack([np.linspace(a, b, 5)[:-1] for a, b in zip(np.array(l), np.roll(l, -1, 0))]).reshape(-1, 2) for l in loops])
        c = np.concatenate([[(P[list(t)] * w).sum(0) for w in np.array(((1, 1, 1), (3, 1, 1), (1, 3, 1), (1, 1, 3), (0, 1, 1), (1, 0, 1), (1, 1, 0)), float)[:, :, None] / np.array((3, 5, 5, 5, 2, 2, 2))[:, None, None]] for t in tri])      # places inside the strokes
        room = np.linalg.norm(c[:, None] - rim[None], axis=-1).min(1)
        c = c[room > min(.016, room.max() * .8)]
        got = [c[np.argmax(c[:, 1])]]
        while len(got) < 12:                                  # always the one farthest from those that are there
            far = np.linalg.norm(c[:, None] - np.array(got)[None], axis=-1).min(1)
            if far.max() < step * k and len(got) > 1:
                break
            got.append(c[np.argmax(far)])
        for x, y in got:
            g.cyl((x, y, floor), (x, y, z0 + lift), .0046, post, 6, caps=False)
            g.lathe([(.013, .0), (.012, .005), (.006, .008)], foot, 8, T(x, y, floor - .001))


def bent_letters(g, q, z=.040, floor=.002, lit_to=58, step=.17):
    """A line written in single tubes on the open board (`bent` in signs.json, core/art.py bent_line), in one plane with the glass of the border. Every length comes up out of the board, turns, follows its strokes, turns
    and goes back in; from part of the way round the bend down to its grommet it has been dipped in black. It rests in small glass saddles on pegs with steel feet. Nothing is behind it but wet enamel."""
    glass, dark, post, foot = M("neon_" + q["c"]), M("silicone"), M("glass_post"), M("alu")
    r, e = q["r"], q["e"]
    for p in q["p"]:
        P = np.array(p, float)
        ends = [(P[i], (P[i] - P[j]) / np.hypot(*(P[i] - P[j]))) for i, j in ((0, 1), (-1, -2))]
        bend = lambda c, u, a: [(*(c + u * e * math.sin(t)), z - e + e * math.cos(t)) for t in np.radians(a)]
        a = np.linspace(0, lit_to, 6)
        g.tube(bend(*ends[0], a[::-1]) + [(x, y, z) for x, y in P[1:-1]] + bend(*ends[1], a), r, glass, 14)
        for c, u in ends:
            b = bend(c, u, np.linspace(lit_to - 6, 90, 5))
            x, y, _ = b[-1]
            g.tube(b + [(x, y, floor + .004)], [r * 1.03] + [r * 1.10] * len(b), dark, 12)
            g.lathe([(r * 1.9, .0), (r * 1.8, .004), (r * 1.25, .009), (r * 1.05, .010)], dark, 12, T(x, y, floor))
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        n = max(1, round(s[-1] / step))
        for t in (np.arange(n) + .4) * s[-1] / n:
            x, y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
            g.cyl((x, y, floor), (x, y, z - r), .0036, post, 6, caps=False)
            g.lathe([(.0095, .0), (.0088, .004), (.0045, .006)], foot, 8, T(x, y, floor - .001))
            g.lathe([(.0036, -.004), (r * .85, .0), (r * .95, r * .45)], post, 8, T(x, y, z - r))


def sign(name, depth=.26, double=False, casing="steel_case", tubes=True, back=True, slim=False):
    """Sign in local XY (face towards +Z). Opaque casing; the artwork face sits
    at z=0 and neon tubes stand off in front. Rear is bare corroded steel."""
    s = spec(name)
    w, h = s["w"], s["h"]
    g = Geo()
    ca, fr = M(casing), M("steel_rust")
    g.box((0, 0, -depth / 2 - .004), (w, h, depth), ca, bev=.012)
    q = lambda z, sx: [(a * sx * w / 2 * ART_K[0], b * h / 2 * ART_K[1], z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g.quad(*q(.002, 1), M("sg_" + name))
    if double:
        g.quad(*q(-depth - .010, -1), M("sg_" + name))
    e = .032 if h > .7 else .022
    for zz in ((.004,) if not double else (.004, -depth - .012)):
        for y in (-1, 1):
            g.box((0, y * (h / 2 - e / 2), zz), (w + .01, e, .030), fr, bev=.006)
        for x in (-1, 1):
            g.box((x * (w / 2 - e / 2), 0, zz), (e, h, .030), fr, bev=.006)
    if back and not double:                                  # rear stiffeners, conduit, transformer boxes
        zb = -depth - .006
        n = max(2, int(w / .7))
        for i in range(n + 1):
            g.box((-w / 2 + .03 + (w - .06) * i / n, 0, zb - .02), (.045, h * .98, .04), fr, bev=.004)
        for y in (-.36, 0, .36):
            g.box((0, y * h, zb - .035), (w * .98, .045, .03), fr, bev=.004)
        for x in (-.22, .27):
            g.box((x * w, -.18 * h, zb - .09), (.34, .22, .11), M("metal_box"), bev=.01)
            g.tube([(x * w, -.18 * h - .1, zb - .09), (x * w + .05, -.45 * h, zb - .06), (x * w + .2, -.52 * h, zb - .02)], .009, M("cable"), 6)
    lift, tray_d = FLOAT.get(name, (0, .050 if h > .8 else .030))
    if tubes and (s["tubes"] or s["border"]):
        for sd in ((1,) if not double else (1, -1)):
            Mx = Matrix() if sd > 0 else T(0, 0, -depth - .008) @ Ry(180)
            if s["tubes"]:
                channel_letters(g, name, -.002, tray_d, M_=Mx, slim=slim, lift=lift)
            b = s["border"]
            if b and b.get("fret"):                           # single sided boards only
                fret_border(g, w, h, b)
            elif b:
                rt = b.get("r", TUBE_R)
                for i in range(b["n"]):
                    P = octagon(w, h, b["step"], b["inset"] + i * b.get("pitch", .042))
                    if w < 3:
                        g.tube([(x, y, .040) for x, y in P], rt, M("neon_" + b["c"]), 7, closed=True, M=Mx)
                    else:                                     # the big ones are built up from lengths, end to end, silicone boots over the electrodes
                        lit, joints = border_runs(P, start=.37 + .48 * i)
                        for l in lit:
                            g.tube([(x, y, .040) for x, y in l], rt, M("neon_" + b["c"]), 10, M=Mx)
                        for (x0, y0), (x1, y1) in joints:
                            d = np.array((x1 - x0, y1 - y0)); d = d / np.linalg.norm(d) * .007
                            g.tube([(x0 - d[0], y0 - d[1], .040), (x0, y0, .040), (x1, y1, .040), (x1 + d[0], y1 + d[1], .040)], [rt * 1.06, rt * 1.12, rt * 1.12, rt * 1.06], M("silicone"), 10, M=Mx)
                    tube_supports(g, P + P[:1], .04, M("glass_post"), rt)
            if sd > 0:                                        # pop rivets round the tray and down its seams
                rv = M("rivet")
                nx, ny = max(2, int(w / .19)), max(2, int(h / .19))
                pts = [(-w / 2 + .055 + (w - .11) * i / nx, s_ * (h / 2 - .052)) for i in range(nx + 1) for s_ in (-1, 1)] + [(s_ * (w / 2 - .052), -h / 2 + .055 + (h - .11) * i / ny) for i in range(1, ny) for s_ in (-1, 1)]
                pts += [(w * q_, -h / 2 + .055 + (h - .11) * i / ny) for q_ in ((-.25, 0, .25) if w > 2.5 else ()) for i in range(1, ny)]
                for x, y in pts:
                    g.lathe([(.0085, .0), (.0072, .0035), (.0035, .0052), (.0001, .0056)], rv, 8, T(x, y, .003))
        if lift:
            letter_backs(g, name, -.002, lift, .002)
        if name in ("seafood", "gdragon", "mingwah"):
            glasswork(g, s, w, h, lift or .050)
        for q in s.get("bent", ()):                           # last: the glass of the English line is the last of the hero's materials, the order of those before it is sealed (fidelity/lock_pins.json)
            bent_letters(g, q)
    return g


def glasswork(g, s, w, h, up=.050):
    """What a glass bender leaves on a sign: silicone boots over the electrodes, high-tension jumpers looping from one letter to the
    next, porcelain knobs that carry them, painted-out bends. `up`: how far off the board the backs of the letters are; the boots reach from the enamel into them."""
    bk, wh, cb = M("silicone"), M("porcelain_knob"), M("ht_cable")
    r = np.random.default_rng(len(s["tubes"]))
    ends = []
    for t in s["tubes"]:
        q = np.array(t["p"], float)
        if np.ptp(q[:, 0]) + np.ptp(q[:, 1]) < .16:
            continue
        i = int(np.argmin(q[:, 1] + .15 * q[:, 0]))           # the tube starts and ends low in the letter
        a, b = q[i], q[(i + max(1, len(q) // 40)) % len(q)]
        d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        for e, sg in ((a, -1), (a + d * .030, 1)):
            g.lathe([(.0062, .0), (.0105, .004), (.0112, up - .020), (.0085, up - .006), (.0040, up)], bk, 12, T(e[0], e[1], up + .002) @ Rx(180))
        ends.append((a[0] + d[0] * .015, a[1] + d[1] * .015))
    ends.sort()
    for (x0, y0), (x1, y1) in zip(ends[:-1], ends[1:]):       # daisy chain
        if math.dist((x0, y0), (x1, y1)) > .85:
            continue
        sag = -.030 - .05 * r.random()
        g.tube([(x0, y0 - .004, .010), (x0 + (x1 - x0) * .25, (y0 + y1) / 2 + sag * .8, .016), ((x0 + x1) / 2, (y0 + y1) / 2 + sag, .020), (x0 + (x1 - x0) * .75, (y0 + y1) / 2 + sag * .8, .016), (x1, y1 - .004, .010)], .0042, cb, 6)
        g.lathe([(.0001, .0), (.011, .0), (.012, .006), (.008, .010), (.008, .014), (.012, .018), (.010, .026), (.0001, .028)], wh, 12, T((x0 + x1) / 2, (y0 + y1) / 2 + sag + .009, .003))
    b = s["border"]
    if b and not b.get("fret"):                               # a fret has its own electrodes, at the ends of its outer lengths
        for sx in (-1, 1):                                    # border tube leaves through the tray at both lower corners
            x, y = sx * (w / 2 - b["inset"] - b["step"] * 2.4), -h / 2 + b["inset"]
            g.lathe([(.0065, .0), (.0120, .005), (.0128, .034), (.0060, .046)], bk, 12, T(x, y, .048) @ Rx(180))


REGAS = {"neon_red": "neon_red_new", "neon_green": "neon_green_new", "neon_green_gourd": "neon_green_new", "neon_gold": "neon_gold_new"}


def regas(me, name, swap=None):
    """Copy of a sign mesh with its tubes swapped for new, bright ones. `swap` = {material: material} re-colours it first."""
    c = me.copy(); c.name = name
    for i, q in enumerate(c.materials):
        if q:
            n = (swap or {}).get(q.name, q.name)
            n = REGAS.get(n, n)
            if n != q.name:
                c.materials[i] = M(n)
    return c


def truss(g, a, b, d=.34, n=None, m="steel_rust", r=.022, up=(0, 0, 1)):
    """Lattice girder between two points: four chords plus X bracing."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    x = (b - a).normalized()
    y = Vector(up).cross(x)
    y = (y if y.length > .05 else Vector((0, 1, 0)).cross(x)).normalized()
    z = x.cross(y)
    n = n or max(1, round(L / (d * 1.25)))
    mt = M(m)
    P = lambda t, i, j: a + x * (L * t) + y * (d / 2 * i) + z * (d / 2 * j)
    for i in (-1, 1):
        for j in (-1, 1):
            g.cyl(P(0, i, j), P(1, i, j), r, mt, 6, smooth=False)
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        for i in (-1, 1):
            g.cyl(P(t0, i, -1), P(t1, i, 1), r * .62, mt, 5, smooth=False, caps=False)
            g.cyl(P(t0, i, 1), P(t1, i, -1), r * .62, mt, 5, smooth=False, caps=False)
            g.cyl(P(t0, -1, i), P(t1, 1, i), r * .5, mt, 4, smooth=False, caps=False)
        for q in ((-1, -1, -1, 1), (1, -1, 1, 1), (-1, -1, 1, -1), (-1, 1, 1, 1)):
            g.cyl(P(t0, q[0], q[1]), P(t0, q[2], q[3]), r * .6, mt, 4, smooth=False, caps=False)
    return g


def cable(g, a, b, sag, r=.007, m="cable", n=14):
    a, b = np.array(a, float), np.array(b, float)
    g.tube([tuple(a + (b - a) * t - np.array((0, 0, sag * 4 * t * (1 - t)))) for t in np.linspace(0, 1, n)], r, M(m), 5)


# ---- repeated facade parts ------------------------------------------------------
AC_KINDS = 5                                                  # so many of each air conditioner, no two alike: which one a bay gets, tenement() counts out
def ac_shift(v): return T(-3.7 * v, 0, 2.9 * v)               # rust and grime are drawn in the space of the mesh: every kind is built round a point of its own, and hung back by as much


def ac_window(v=0):
    """Through-window room air conditioner. Local: outward -Y, origin at the wall (less ac_shift(v)). `v`: the way its drain runs, and where the paint has gone."""
    g = Geo(); g.M = ac_shift(v).inverted()
    mb, bk = M("metal_box"), M("trim_black")
    g.box((0, -.20, 0), (.66, .46, .42), mb, bev=.018)
    for i in range(15):
        g.box((0, -.432, -.15 + i * .0215), (.56, .012, .010), mb, T(0, -.432, -.15 + i * .0215) @ Rx(28) @ T(0, .432, .15 - i * .0215))
    g.box((0, -.424, 0), (.58, .008, .35), bk)
    for sx in (-1, 1):
        for i in range(9):
            g.box((sx * .331, -.18, -.13 + i * .030), (.005, .30, .010), bk)
        g.cyl((sx * .27, 0, -.24), (sx * .27, -.42, -.235), .013, M("steel_rust"), 6)
        g.cyl((sx * .27, 0, -.52), (sx * .27, -.40, -.24), .011, M("steel_rust"), 6)
    way = ([(.20, -.38, -.21), (.21, -.38, -.35), (.20, -.10, -.42), (.20, -.03, -1.0)], [(-.16, -.36, -.21), (-.17, -.36, -.29), (-.13, -.33, -.40), (-.15, -.31, -.56)],
           [(.24, -.30, -.21), (.25, -.24, -.30), (.05, -.05, -.38), (-.36, -.03, -.47), (-.40, -.03, -1.25)], [(.05, -.37, -.21), (.05, -.37, -.27), (.09, -.12, -.33), (.10, -.03, -.72)],
           [(-.23, -.38, -.21), (-.24, -.39, -.33), (-.30, -.14, -.41), (-.41, -.03, -.52), (-.42, -.03, -.84)])[v]
    g.tube(way, .008, M("cable"), 5)
    return g.mesh("ac_window", 35)


AC_PANEL = (None, ((.705, .10), (.680, -.39), True), ((.115, .112), (.327, .070), False), None, ((.285, .205), (.155, .060), False))      # blank steel elsewhere on the scan's sheet for the plate beside the grille: its own with a rust hole at the top, one rusted all round its edge, a clean one, a scuffed one


def ac_split(drain=None, v=0):
    """Scanned outdoor unit on its bracket (CC0), rusted at the seams, its drain run down the wall. Local: outward -Y, origin at the wall.
    `drain` = another way for the drain (points in local space). That unit also gets the scan's loose hose, all there is below z = 0, cut
    short from 36 to 14 cm, so nothing dangles in front of what lies under it.
    `v`: one of AC_KINDS. Three of them are left-handed; the plate beside the grille, the loose hose and the run of the drain are each unit's own."""
    from .props import baked
    from .geo import S
    me = baked("exterior_aircon_unit", "ac_split_scan", T(0, -.235, -.36) @ S(1.10), only=("rusted",))
    sx = (1, -1, 1, -1, -1)[v]
    if drain or v:
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        cut, bow, out = (.38, 0, 0) if drain else ((1, 0, 0), (.42, .9, .10), (.74, -.55, -.12), (.30, 0, .30), (.88, .42, .22))[v]      # how much of the hose is left, how it bows sideways and out from the wall (1/m)
        z = np.where(co[:, 2] < -.009, co[:, 2] * cut, co[:, 2]) if cut < 1 else co[:, 2]
        low = np.where(co[:, 2] < -.009, z, 0)
        co[:, 0] = (co[:, 0] + bow * low * low * 2.2 + (.10 * low if bow else 0)) * sx; co[:, 1] += out * low; co[:, 2] = z
        me.vertices.foreach_set("co", co.ravel())
        if sx < 0:
            me.flip_normals()
        if AC_PANEL[v]:
            (u0, du), (v0, dv), turn = AC_PANEL[v]
            uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.uv.foreach_get("vector", uv); uv = uv.reshape(-1, 2)
            front = np.concatenate([np.full(p.loop_total, p.material_index == 0 and -.40 < p.center.y < -.38) for p in me.polygons])
            a, b = (uv[:, 0] - .031) / .197, (uv[:, 1] - .327) / .070      # down the plate, and across it
            on = front & (a > -.03) & (a < 1.03) & (b > -.20) & (b < 1.10)
            a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
            uv[on] = np.stack([u0 + du * (b if turn else a), v0 + dv * (a if turn else b)], 1)[on]
            me.uv_layers.active.uv.foreach_set("vector", uv.ravel())
        me.update()
    g = Geo()
    way = drain or ([(.36, -.24, -.02), (.42, -.18, -.05), (.44, -.05, -.16), (.44, -.045, -1.4)], [(.34, -.26, -.02), (.35, -.24, -.10), (.30, -.10, -.20), (.12, -.045, -.27), (.09, -.045, -.92)],
                    [(.36, -.24, -.02), (.39, -.12, -.09), (.28, -.05, -.17), (-.42, -.045, -.26), (-.47, -.045, -.36), (-.47, -.045, -1.15)], [(.30, -.30, -.02), (.31, -.32, -.09), (.29, -.31, -.22), (.31, -.29, -.40)],
                    [(.20, -.22, -.02), (.20, -.10, -.08), (.21, -.05, -.18), (.20, -.045, -.62)])[v]
    g.tube([(x * sx, y, z) for x, y, z in way], (.016, .012, .016, .011, .013)[v], M("pipe_grey" if v != 3 else "cable"), 7)
    g.tube([(x * sx, y, z) for x, y, z in ((.30, -.20, .10), (.47, -.12, .06), (.48, -.03, .20), (.48, -.02, .75))], .011, M("cable"), 6)
    return merged("ac_split_run" if drain else "ac_split", me, g)


def merged(name, me, g):
    """A scanned mesh and what was built round it, in one datablock."""
    import bpy
    add = g.mesh(name + "_kit", 35)
    n, V, F, UV, mi = 0, [], [], [], []
    out = bpy.data.meshes.new(name)
    for m in (me, add):
        co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", co); V.append(co.reshape(-1, 3))
        u = np.empty(len(m.loops) * 2, np.float32); m.uv_layers.active.uv.foreach_get("vector", u); UV.append(u)
        F += [[n + i for i in p.vertices] for p in m.polygons]; mi += [len(out.materials) + p.material_index for p in m.polygons]; n += len(m.vertices)
        for q in m.materials:
            out.materials.append(q)
    out.from_pydata(np.concatenate(V).tolist(), [], F)
    out.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.concatenate(UV))
    out.polygons.foreach_set("material_index", mi); out.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); out.set_sharp_from_angle(angle=.7); out.update()
    bpy.data.meshes.remove(me); bpy.data.meshes.remove(add)
    return out


def window(w, h, kind, seed):
    """Recessed steel casement. Local XZ, wall plane y=0, glass at y=+.10."""
    r = random.Random(seed)
    g = Geo()
    f, gl = M("window_frame"), M("win_dark" if kind != "lit" else "win_clear")
    y = .10
    for x in (0, w):
        g.box((x + (.025 if x == 0 else -.025), y, h / 2), (.05, .06, h), f, bev=.005)
    for z in (0, h):
        g.box((w / 2, y, z + (.025 if z == 0 else -.025)), (w, .06, .05), f, bev=.005)
    nb = 2 if w < 1.3 else 3
    tr = h * .72
    g.box((w / 2, y, tr), (w, .05, .035), f)
    for i in range(1, nb):
        g.box((w * i / nb, y, h / 2), (.036, .052, h), f)
    for i in range(nb):
        a = r.choice((0, 0, 0, 14, 32)) if kind != "lit" else r.choice((0, 0, 24))
        x0, x1 = w * i / nb + .02, w * (i + 1) / nb - .02
        m = T(x0, y, 0) @ Rz(-a) @ T(-x0, -y, 0)
        g.quad((x0, y, .04), (x1, y, .04), (x1, y, tr - .02), (x0, y, tr - .02), gl, M=m)
        if a:
            for q in ((x0, x0 + .03), (x1 - .03, x1)):
                g.box(((q[0] + q[1]) / 2, y, tr / 2), (.03, .03, tr - .06), f, m)
        g.quad((x0, y, tr + .02), (x1, y, tr + .02), (x1, y, h - .04), (x0, y, h - .04), gl)
    if kind != "dark":
        e = M("win_warm" if kind == "lit" else "win_dim")
        u, v = r.randrange(4) / 4, r.randrange(4) / 4
        g.quad((0, y + .16, 0), (w, y + .16, 0), (w, y + .16, h), (0, y + .16, h), e, ((u, v), (u + .25, v), (u + .25, v + .25), (u, v + .25)))
    else:
        g.quad((0, y + .16, 0), (w, y + .16, 0), (w, y + .16, h), (0, y + .16, h), M("render_dark"), ((0, 0), (w, 0), (w, h), (0, h)))
    g.box((w / 2, -.035, -.035), (w + .16, .19, .07), M("render_dark"), bev=.01)
    if r.random() < .5:
        g.box((w / 2, -.15, h + .10), (w + .22, .36, .055), M("render_dark"), bev=.01)
    return g.mesh(f"window_{kind}_{seed}", 35)


def hung(g, kind, x, y, z, r):
    """One piece of washing on the pole of a cage: x its left edge, y the pole, z the crown of it. Returns how much of the pole it takes."""
    cloth, w, front, back = {"towel": ("cotton_towel", .34, .62, .38), "sheet": ("apron", .62, .78, .60), "check": ("shirt_check", .46, .58, 0), "work": ("shirt_work", .48, .64, 0), "vest": ("coat_white", .36, .52, 0),
                             "slacks": ("trouser_b", .34, .84, 0), "jeans": ("trouser", .36, .74, 0), "rag": ("neck_towel", .22, .30, .22), "apron": ("apron", .40, .46, 0)}[kind]
    w, front, a0 = w * r.uniform(.92, 1.06), front * r.uniform(.86, 1.08), r.uniform(0, 6.28)
    m, n = M(cloth), 12
    wave = lambda a, t: .016 * math.sin(a * 8.5 + a0 + t * 2.1) * min(1, t * 4) + .008 * math.sin(a * 19 + a0 * 2)      # shallow pleats that open towards the hem
    if back:                                                  # over the pole: the long half to the street, one corner of it turned up
        c, side, drop = w * r.uniform(.24, .42), r.choice((-1, 1)), r.uniform(-.05, .05)
        P = []
        for a in np.linspace(0, 1, n + 1):
            row = [(x + w * a, y + .016 + .5 * wave(a, .5), z - back * (1 + drop * (a - .5) * 2) * t) for t in np.linspace(1, .06, 6)] + [(x + w * a, y, z + .004)]
            for t in np.linspace(.05, 1, n + 3):
                u, up, yy = a * w if side < 0 else (1 - a) * w, front * (1 + drop * (.5 - a) * 2) * (1 - t), y - .016 - wave(a, t)      # from the corner along the hem, and up from it
                e = c - u - up
                if e > 0:
                    u, up, yy = u + e, up + e, yy - .010
                row.append((x + (u if side < 0 else w - u), yy, z - front * (1 + drop * (.5 - a) * 2) + up))
            P.append(row)
        g.grid(P, m)
        return w
    if kind in ("slacks", "jeans"):                          # pegged by the waistband, the legs apart and one a little shorter as it hangs
        for q in (0, 1):
            P = [[(x + w * (q * .5 + a * .5) + (q - .5) * .07 * t * t + .012 * math.sin(t * 5 + a0 + q), y - .012 - .030 * math.sin(math.pi * a) - .6 * wave(a, t), z - .012 - (front - .05 * q * math.sin(a0)) * t) for t in np.linspace(0, 1, 9)] for a in np.linspace(0, 1, 7)]
            g.grid(P, m)
    elif kind == "apron":                                     # by two corners, sagging between them
        g.grid([[(x + w * (.5 + (a - .5) * (.92 + .10 * t)), y - .012 - wave(a, t), z - .012 - .05 * math.sin(math.pi * a) * (1 - t) - front * t * (1 + .06 * math.sin(a * 3 + a0))) for t in np.linspace(0, 1, 9)] for a in np.linspace(0, 1, n + 1)], m)
    else:                                                     # a shirt or a vest on a wire hanger: sloping shoulders, short sleeves out of them
        cx, top = x + w / 2, z - .085
        g.tube([(cx, y, z + .010), (cx + .012, y, z - .010), (cx, y, z - .045), (cx, y, top + .014)], .0025, M("alu"), 4)
        body = w * (.74 if kind != "vest" else .92)
        for yy in (-.030, .018):
            g.grid([[(cx + body * (a - .5) * (1 + .10 * t), y + yy * math.sin(math.pi * min(max(a, .06), .94)) - .7 * wave(a, t), top - .075 * abs(2 * a - 1) ** 1.3 - (.045 * (1 - abs(2 * a - 1) * 2.6) if yy < 0 and abs(2 * a - 1) < .385 else 0) * (1 - t) - front * t * (1 + .03 * math.sin(a * 5 + a0))) for t in np.linspace(0, 1, 9)] for a in np.linspace(0, 1, n + 1)], m)
        if kind != "vest":
            for sx in (-1, 1):
                u, l = math.radians(r.uniform(58, 74)), r.uniform(.17, .24)
                a, b = np.array((cx + sx * body * .5, y, top - .075)), np.array((sx * math.cos(u), 0, -math.sin(u)))
                g.grid([[tuple(a + b * l * t + np.array((-sx * .13 * q * math.sin(u) * .8, -.022 * math.sin(math.pi * q) - .004, -.13 * q)) ) for t in np.linspace(0, 1, 4)] for q in np.linspace(0, 1, 5)], m)
    for q in (.12, .88) if kind in ("slacks", "jeans", "apron") else ():      # pegs
        g.box((x + w * q, y - .004, z - .006), (.010, .030, .052), M("bamboo"))
    return w


CAGE_KINDS = 7                                                # households, no two alike: what hangs on the pole, and how many pots stand along the rail
WASH = (("towel", "work"), (), ("slacks", "rag", "check"), ("sheet",), ("vest", "jeans"), (), ("rag", "apron", "towel"))
POTS = (3, 5, 2, 4, 1, 2, 3)


CAGE_D = .55                                                  # how far an ordinary one stands out from the wall


def cage(w, h, d=CAGE_D, v=0):
    """Illegal-structure window cage and what its household keeps in it. `v`: one of CAGE_KINDS. Everything stands on the floor of the cage or hangs from the pole under its roof, inside the bars.
    One deeper than the ordinary is a room won from the street: boards on its floor, a tin roof, longer stays, and a second pole of washing out in front."""
    g = Geo()
    m = M("steel_dark")
    far = d > CAGE_D
    for i in range(int(w / .13) + 1):
        x = w * i / int(w / .13)
        g.cyl((x, -d, 0), (x, -d, h), .0075, m, 4, smooth=False); g.cyl((x, -d, h), (x, 0, h), .0075, m, 4, smooth=False)
        g.cyl((x, -d, 0), (x, 0, 0), .0075, m, 4, smooth=False)
    for i in range(1, int(d / .13) + 1):
        for x in (0, w):
            g.cyl((x, -i * .13, 0), (x, -i * .13, h), .0075, m, 4, smooth=False)
    for z in (0, h * .5, h):
        g.tube([(0, 0, z), (0, -d, z), (w, -d, z), (w, 0, z)], .016, m, 5, smooth=False)
    for x in (.05, w - .05):
        g.cyl((x, -d + .03, 0), (x, 0, -.80 * d if far else -.45), .020 if far else .015, m, 5, smooth=False)
    if far:
        c = random.Random(int(d * 1000) + 31 * v)             # dice of its own: what every cage of this kind keeps stays where it is
        for y in (-d * .36, -d * .70):                        # angle irons under the boards
            g.box((w / 2, y, -.020), (w, .030, .026), M("steel_rust"))
        y = -.06                                              # a hand off the wall, where the pipes go down
        while y - .15 > -d + .02:                             # scaffold boards from cheek to cheek, one of them gone and none quite square
            if abs(y + d * .52) > .075:
                g.box((w / 2, y - .065, .0095), (w - .05 - c.uniform(0, .05), .130, .004), M("wood_dark"), T(w / 2, y, 0) @ Rz(c.uniform(-.35, .35)) @ T(-w / 2, -y, 0))
            y -= .15
        n, top = 72, h + .030                                  # corrugated iron on two battens, falling to the street
        tin = [[(-.05 + (w + .10) * i / n, .0 - (d + .10) * t, top + .075 * (1 - t) + .011 * math.cos(i * math.pi / 2)) for t in (0, .5, 1)] for i in range(n + 1)]
        g.grid(tin, M("steel_rust")); g.grid([[(x, y, z - .0015) for x, y, z in row] for row in tin], M("steel_rust"), flip=True)
        for y in (-.04, -d * .55):
            g.box((w / 2, y, h + .020 + .035 * (1 + y / d)), (w, .035, .035), m)
        y, x = -d * .84, .10 + c.uniform(0, .10)               # the front pole
        g.cyl((.03, y, h - .060), (w - .03, y, h - .060), .013, M("bamboo"), 7)
        for q in c.sample(("vest", "towel", "check", "rag", "slacks"), 3):
            if x + .42 > w - .05:
                break
            x += hung(g, q, x, y, h - .047, c) + c.choice((.06, .12, .18))
    r = random.Random(int(w * 100) + 7919 * v)
    x = r.uniform(.06, .24)                                   # boxes and buckets against the wall, side by side
    for q in r.sample(("cardboard", "crate_blue", "bin_grey", "bucket_red", "styrofoam", "stainless", "tarp_green"), r.choice((2, 3, 3, 4))):
        a = r.uniform(.15, .28)
        if q in ("bucket_red", "bin_grey", "stainless"):
            if x + a > w - .06:
                break
            g.lathe([(.0001, 0), (a * .38, 0), (a * .50, a * 1.05), (a * .53, a * 1.05), (a * .53, a * 1.11), (a * .46, a * 1.09), (a * .36, .02), (.0001, .02)], M(q), 14, T(x + a * .53, -r.uniform(.17, .24), .012)); x += a * 1.06
        else:
            b = a * r.uniform(1.15, 1.7)
            if x + b > w - .06:
                break
            g.box((x + b / 2, -r.uniform(a / 2 + .04, .24), a * r.uniform(.36, .52) + .012), (b, a, a * .72), M(q), bev=.01); x += b
        x += r.choice((.03, .06, .16, .30))
    n = POTS[v]
    for i in range(n):                                       # greenery along the rail: tufts of blades and bushy pots, tall and low, never at one spacing
        x, y, k = .12 + (w - .24) * min(.99, max(.01, (i + r.uniform(.12, .88)) / n)), -d + r.uniform(.09, .15), r.uniform(.72, 1.35)
        g.lathe([(.0001, 0), (.05 * k, 0), (.07 * k, .11 * k), (.062 * k, .11 * k), (.05 * k, .09 * k)], M(r.choice(("pot_clay", "pot_clay", "porcelain_b", "bin_grey"))), 12, T(x, y, .012))
        bushy = r.random() < .45
        for q in range(26 if bushy else r.randrange(9, 17)):
            a, l, u = r.uniform(0, 6.283), r.uniform(.03, .13) if bushy else r.uniform(.05, .20), (r.uniform(.05, .26) if bushy else r.uniform(.14, .34)) * k
            tip = (min(w - .02, max(.02, x + l * math.cos(a))), min(-.03, max(-d + .010, y + l * math.sin(a))), .12 * k + u)
            wd = .034 if bushy else .020
            n_ = (-math.sin(a) * wd, math.cos(a) * wd, 0)
            mid = ((x + tip[0]) / 2, (y + tip[1]) / 2, .12 * k + u * .75) if not bushy else ((x + 2 * tip[0]) / 3, (y + 2 * tip[1]) / 3, .12 * k + u * .60)
            root = (x, y, .11 * k) if not bushy else ((2 * x + tip[0]) / 3, (2 * y + tip[1]) / 3, .11 * k + u * .35)
            g.add([root, (mid[0] + n_[0], mid[1] + n_[1], mid[2]), tip, (mid[0] - n_[0], mid[1] - n_[1], mid[2])], [(0, 1, 2, 3)], M("leaf_green"))
    y, z = -d * r.uniform(.46, .66), h - .024                 # a bamboo pole tied up under the roof bars
    if WASH[v] or r.random() < .5:
        g.cyl((.03, y, z), (w - .03, y, z), .013, M("bamboo"), 7)
    wash = list(WASH[v]); r.shuffle(wash)
    x = r.uniform(.08, .20)
    for i, q in enumerate(wash):
        x += hung(g, q, x, y, z + .013, r) + r.choice((.05, .11, .20)) * (1 if len(wash) > 2 else 1.7)
    return g.mesh("window_cage", 35)


class Parts:
    """Lazily built shared meshes for one module."""

    def __init__(self):
        self.c = {}

    def get(self, key, fn, *a):
        if key not in self.c:
            self.c[key] = fn(*a)
        return self.c[key]

    def ac(self, split=False, v=0):
        return self.get(("ac", split, v), lambda: ac_split(v=v) if split else ac_window(v))

    def win(self, w, h, kind, seed):
        return self.get(("w", w, h, kind, seed), window, w, h, kind, seed)

    def cage(self, w, h, v=0, d=CAGE_D):
        return self.get(("c", w, h, v, d), lambda: cage(w, h, d, v))


def leak(g, r, x, z, w, h, y=-.006, mat="leak_soot", cell=None):
    """Hang a stain of width w and length h from (x, z) on a local XZ wall. `cell`: which stain, if the dice for it have been thrown."""
    u, v = cell or (r.randrange(40), r.randrange(40))
    e = 1e-3
    g.quad((x - w / 2, y, z - h), (x + w / 2, y, z - h), (x + w / 2, y, z), (x - w / 2, y, z), M(mat), ((u + e, v + e), (u + 1 - e, v + e), (u + 1 - e, v + 1 - e), (u + e, v + 1 - e)))


SPLIT_TOP = .665                                              # the crown of a split unit over the origin of ac_split()


def tenement(name, coll, parts, Mw, width, floors, mat, seed, z0=3.55, fh=3.05, lit=.28, bay=1.95, balcony=False, ground=None, deep={}):
    """Tong-lau elevation above a shopfront. Mw maps local XZ (outward -Y). `deep`: {(floor, bay): how far its cage stands out}, for a few that do so further than CAGE_D; a bay the dice gave no cage gets none by it."""
    r = random.Random(seed)
    H = z0 + floors * fh + .8
    nb = max(1, int((width - .5) / bay))
    ww, wh = min(1.45, bay - .42), 1.42
    off = (width - nb * bay) / 2
    holes, spots = [], []
    for f in range(floors):
        for b in range(nb):
            x, z = off + b * bay + (bay - ww) / 2, z0 + f * fh + .85
            holes.append((x, z, x + ww, z + wh))
            spots.append((x, z, f, b))
    g = Geo()
    gz = z0 - .02
    g.rect_wall(width, H - gz, [(a, b - gz, c, d - gz) for a, b, c, d in holes], mat, T(0, 0, gz), .12, M("render_dark"))
    for f in range(floors + 1):                              # floor bands, drip edge
        g.box((width / 2, -.05, z0 + f * fh + .02), (width, .16, .16), M("render_dark"), bev=.015)
    for x in np.arange(0, width + .1, bay * 2):              # pilasters
        g.box((min(width - .12, max(.12, x)), -.06, (H + gz) / 2), (.24, .14, H - gz), mat, bev=.012)
    taken = []
    for _ in range(int(nb * 1.9) + 2):                       # vertical services
        x = r.uniform(.15, width - .15)
        x = off + round((x - off) / bay) * bay + r.uniform(-.12, .12)
        x = min(width - .12, max(.12, x))
        if any(abs(x - q) < .13 for q in taken):              # one stack per slot: no coincident pipes
            continue
        taken.append(x)
        rad = r.choice((.055, .038, .028, .055))
        m = M(r.choice(("pipe_cream", "pipe_grey", "steel_rust")))
        top = z0 + r.uniform(.5, 1) * floors * fh
        g.cyl((x, -.18, z0 - .5), (x, -.18, top), rad, m, 10)
        for z in np.arange(z0, top, 1.5):
            g.cyl((x, -.18, z), (x, -.18, z + .07), rad * 1.28, m, 10); g.box((x, -.09, z + .035), (.03, .2, .03), m)
        if r.random() < .6:
            z = z0 + r.randrange(floors) * fh + .35
            g.tube([(x, -.18, z), (x + r.choice((-1, 1)) * r.uniform(.8, 2.0), -.17, z + .1)], rad * .8, m, 8)
    for _ in range(nb):
        x0, z = r.uniform(0, width * .7), z0 + r.uniform(0, floors * fh)
        cable(g, (x0, -.16, z), (min(width, x0 + r.uniform(1, 4)), -.16, z + r.uniform(-.4, .4)), r.uniform(.05, .3), .009)
    for f in range(floors + 1):                              # every ledge weeps
        for _ in range(int(width / 1.1)):
            if r.random() < .8:
                leak(g, r, r.uniform(.3, width - .3), z0 + f * fh - .06, r.uniform(.25, 1.1), r.uniform(.45, .78), -.007, "leak_soot" if r.random() < .8 else "leak_rust")
    st = Geo()
    for x, z, f, b in spots:
        va, vc = (seed + b + 2 * f) % AC_KINDS, (seed + 3 * b + 2 * f) % CAGE_KINDS      # counted out, not thrown: the neighbours to the left and right, above and below always have another
        q = r.random()
        kind = "lit" if q < lit else ("dim" if q < lit + .22 else "dark")
        inst(parts.win(ww, wh, kind, r.randrange(4)), f"{name}_win", coll, Mw @ T(x, 0, z))
        q, split = r.random(), None
        if q < .46:
            xa = x + r.choice((.38, ww - .38))
            inst(parts.ac(False, va), f"{name}_ac", coll, Mw @ T(xa, -.02, z - .32) @ ac_shift(va))
            leak(st, r, xa, z - .30, r.uniform(.5, .8), r.uniform(.75, 1.15), -.009, "leak_rust" if r.random() < .5 else "leak_soot"); leak(st, r, xa + r.uniform(-.1, .1), z - .34, .9, r.uniform(.6, 1.1), -.011)
        elif q < .66:
            split = r.uniform(.45, .8), r.uniform(.8, 1.1), "leak_rust" if r.random() < .6 else "leak_soot", (r.randrange(40), r.randrange(40))
        caged = r.random() < (.56 if balcony else .30) and f > 0
        if split:                                             # where the household has a cage too, its unit hangs under the floor of it, between the stays: never up through the bars and the flower pots
            xa, za = (x + ww / 2 + .05, z - .1 - .05 - SPLIT_TOP) if caged else (x + ww + .30 if b < nb - 1 else x + .4, z - .45)
            inst(parts.ac(True, va), f"{name}_ac", coll, Mw @ T(xa, 0, za))
            leak(st, r, xa, za + .01, *split[:2], -.009, *split[2:])
        if caged:
            inst(parts.cage(ww + .3, 1.6, vc, deep.get((f, b), CAGE_D)), f"{name}_cage", coll, Mw @ T(x - .15, 0, z - .1))
        for _ in range(2):                                    # and every sill
            leak(st, r, x + r.uniform(.1, ww - .1), z - .05, r.uniform(.2, .7), r.uniform(.5, 1.1), -.013 - .001 * _)
    g.obj(name + "_wall", coll, Mw)
    st.obj(name + "_stains", coll, Mw)
    return H


PRINTS = ((1, 2), (9, 1), (11, 2), (6, 2), (12, 3), (1, 4), (3, 4), (7, 7), (8, 7), (7, 1), (0, 1), (6, 3))      # cells of the goods sheet that read as printed cards: column, row from the top


def cha_wall(g, m, L, r):
    """Side wall of a cha chaan teng, L deep: dark panelled dado, framed prints either side of a mirror, menu slips above them.
    m = frame of the wall: X to the viewer's right, -Y into the room."""
    wd, gd = M("wood_dark"), M("goods_lit")
    s0, s1 = .12, L - .14                                     # clear of the glazing bar and of the back wall
    n, mid = s1 - s0, (s0 + s1) / 2

    def card(x, z, w, h, y):
        u, v = r.choice(PRINTS)
        u, v, e = u / 16, 1 - (v + 1) / 8, .001
        g.quad((x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2), gd, ((u + e, v + e), (u + 1 / 16 - e, v + e), (u + 1 / 16 - e, v + 1 / 8 - e), (u + e, v + 1 / 8 - e)), m)
    g.box((mid, -.012, .555), (n, .032, 1.07), wd, m)         # panelling to 1.1 m, its skirting, stiles and rail
    g.box((mid, -.020, .100), (n, .052, .16), wd, m); g.box((mid, -.026, 1.110), (n + .01, .064, .036), wd, m)
    k = max(3, round(n / .46))
    for i in range(k + 1):
        g.box((s0 + .03 + (n - .06) * i / k, -.030, .635), (.055, .022, .87), wd, m)
    g.box((mid, -.010, 1.635), (.76, .034, .89), wd, m)       # the mirror
    g.quad((mid - .33, -.0285, 1.24), (mid + .33, -.0285, 1.24), (mid + .33, -.0285, 2.03), (mid - .33, -.0285, 2.03), M("mirror"), M=m)
    side = (n - .76) / 2
    k = max(1, int(side / .42))
    for a in (s0, mid + .38):
        for i in range(k):
            x, w = a + side * (i + .5) / k, min(.30, side / k - .05)
            g.box((x, -.010, 1.45), (w, .034, .40), wd, m); card(x, 1.45, w - .05, .35, -.0285)
            for q in (-.5, .5):
                card(x + q * w * .56, 1.90 + r.uniform(-.02, .02), w * .42, .30, -.004)


# the goods sheet, cell by cell: d a deep ground (red, green, navy, brown), m a middling one, p pale card, b a bottle on black
SHEET = ("dppmmdbdbddbddpd", "pbdpdddpdpdpbdmd", "bpdbddppbddpmpbp", "pbppdpmpbdbdpmdm", "dpbpdmmmmmpppdpb", "dpppdmbdmmbdddmb", "dddddddmdpddpbdb", "mbddmdmppbbdpdbd")
CELLS = {q: [(i, j) for j, row in enumerate(SHEET) for i, c in enumerate(row) if c == q] for q in "dmpb"}


def carton(g, x, y, z, w, d, h, turn, cell, flat=False):
    """A printed box standing at z, x and y the middle of its foot, turned about the plumb line. Its ends and its lid have the colour of its card, not the white of the board it is folded from. `flat`: it lies on its side, and so does its lettering."""
    e, (u, v) = .0012, (cell[0] / 16, 1 - (cell[1] + 1) / 8)
    at = lambda a, b: (u + e + a * (1 / 16 - 2 * e), v + e + b * (1 / 8 - 2 * e))
    front = [at(0, 1), at(0, 0), at(1, 0), at(1, 1)] if flat else [at(0, 0), at(1, 0), at(1, 1), at(0, 1)]
    end, lid = [at(.10, 0), at(.24, 0), at(.24, 1), at(.10, 1)], [at(.30, .88), at(.70, .88), at(.70, .94), at(.30, .94)]
    a, b = w / 2, d / 2
    P = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)]
    g.add(P, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)], M("goods_lit"), [front, end, end, lid, end], M=T(x, y, z) @ Rz(turn))


def stock(g, r, xa, xb, y, z, room, deep=.27):
    """Loads one board from xa to xb: y its front edge, z its top, `room` the air over it, `deep` how far back it goes. As in any crowded dispensary each brand has a block of its own height, some pushed in and some out over the edge, a few
    facings already sold; between them lie piles of flat packets, and here and there a display box stands askew. Most of the cards are dark ones: two pale blocks never meet."""
    x, last = xa + r.uniform(0, .02), "p"
    pick = lambda q: r.choice(CELLS[q])
    while xb - x > .045:
        kind = r.random()
        if kind < .05:                                        # somebody bought the last one
            x += r.uniform(.03, .08); continue
        q = r.choices("dmpb", (.60, .20, 0 if last == "p" else .09, .11))[0]
        cell, last = pick(q), q
        if kind < .33 and q != "b":                           # a pile of flat packets
            w, h, d = min(xb - x, r.uniform(.10, .19)), r.uniform(.026, .056), r.uniform(.11, .17)
            e = min(w + .012, xb - x)
            yy, n = y + d / 2 + r.choice((-.012, .010, .045, .080)), r.randrange(2, 8)
            for i in range(n):
                if (i + 1) * (h + .0008) > room:
                    break
                c = cell if r.random() < .72 else pick("dm"[r.random() < .35])
                k = 1 if c == cell else r.uniform(.80, .97)
                carton(g, x + e / 2 + r.uniform(-.004, .004), yy + r.uniform(-.008, .012), z + i * (h + .0008), (w - .010) * k, d * k, h, r.uniform(-4, 4), c, True)
            x += e + r.uniform(.002, .014)
        elif kind < .47:                                      # one big box askew, its corner out over the edge
            t = r.choice((-1, 1)) * r.uniform(11, 27)
            w, d, h = r.uniform(.07, .15), r.uniform(.05, .10), min(room, r.uniform(.12, .30))
            c_, s_ = math.cos(math.radians(t)), abs(math.sin(math.radians(t)))
            e = w * c_ + d * s_
            if e > xb - x:
                w, d, e = w * (xb - x) / e, d * (xb - x) / e, xb - x
            carton(g, x + e / 2, y + (w * s_ + d * c_) / 2 + r.uniform(-.026, .030), z, w, d, h, t, cell)
            x += e + r.uniform(.002, .012)
        else:                                                 # a block of one brand
            w, h = r.uniform(.030, .058) if r.random() < .45 else r.uniform(.055, .115), min(room, r.uniform(.07, .30))
            d, n = min(deep - .02, r.uniform(.07, .16)), r.choice((1, 2, 2, 3, 3, 4, 5))
            yy = y + d / 2 + min(deep - d, r.choice((-.014, .004, .022, .050, .085, .120)))
            up = max(1, min(int(room / (h + .001)), r.choice((1, 1, 2, 3)))) if h < .14 else 1
            x0_ = x
            for i in range(n):
                if x + w > xb:
                    break
                for j in range(up - (r.random() < .30 and up > 1)):
                    if i and n > 2 and up == 1 and r.random() < .10:
                        continue
                    carton(g, x + w / 2, yy + r.uniform(-.004, .010), z + j * (h + .0008), w, d, h, r.uniform(-2.2, 2.2), cell)
                x += w + r.uniform(.0015, .006)
            left, wide = room - up * (h + .0008), x - x0_
            if left > .035 and wide > .09 and up == 1 and n > 1 and r.random() < .55:      # what did not fit in front lies on top
                hh = min(left, r.uniform(.028, .055))
                carton(g, x0_ + wide / 2, yy + .006, z + h + .0008, min(wide * .92, r.uniform(.09, .19)), min(d, .13), hh, r.uniform(-6, 6), pick("dm"[r.random() < .35]), True)
            x += r.uniform(.002, .016)


def shopfront(name, coll, Mw, w, h=2.75, depth=2.2, style="goods", seed=0, wall="win_warm", glazed=True, fill=1.0, loads=stock):
    """Lit ground-floor unit: recessed interior, shelving stocked from the goods
    atlas, steel-framed glazing. Local: opening spans x 0..w at y=0. `loads`: who fills its boards, for a shop with a trade of its own (arguments of stock)."""
    r = random.Random(seed)
    g = Geo()
    cw = M("plaster_white")
    g.quad((0, 0, .02), (w, 0, .02), (w, depth, .02), (0, depth, .02), M("wood_dark") if style == "cafe" else cw, ((0, 0), (w, 0), (w, depth), (0, depth)))
    g.quad((0, 0, h), (0, depth, h), (w, depth, h), (w, 0, h), cw)
    g.quad((0, depth, 0), (w, depth, 0), (w, depth, h), (0, depth, h), M("room_wall") if style == "cafe" else cw, ((0, 0), (w, 0), (w, h), (0, h)))
    for x in (0, w):
        q = [(x, 0, 0), (x, depth, 0), (x, depth, h), (x, 0, h)]
        g.quad(*(q if x else q[::-1]), M("room_wall") if style == "cafe" else cw)
    if style == "cafe":
        for m in (Rz(90), T(w, depth, 0) @ Rz(-90)):
            cha_wall(g, m, depth, random.Random(seed * 2 + 900 + int(m[0][3] > 0)))      # its own dice: the bills on the glass stay where they were
    n = max(1, int(w / 1.6))
    for i in range(n):                                       # ceiling tubes / pendant rows
        x = w * (i + .5) / n
        g.box((x, depth * .45, h - .06), (1.1, .07, .05), M("tube_cool" if style in ("goods", "phone") else "tube_warm"))
    if style in ("goods", "phone"):
        y0 = depth - .32
        edges = [.02]
        while edges[-1] < w - .6:                             # bays of different width, each shelved to its own heights
            edges.append(edges[-1] + r.choice((.72, .84, .96, 1.10)))
        edges[-1] = w - .02
        s = random.Random(seed * 31 + 4)                      # the hand that fills the shelves
        for xa, xb in zip(edges, edges[1:]):
            g.box((xa, y0 + .11, h / 2), (.028, .30, h), M("alu"))
            g.quad((xa, y0 + .274, .02), (xb, y0 + .274, .02), (xb, y0 + .274, h - .02), (xa, y0 + .274, h - .02), M("cardboard"))      # hardboard closes the case behind: what shows between two boxes is brown shade, not a white wall
            z = r.uniform(.12, .30)
            while z < h - .30:
                gap = r.choice((.24, .28, .33, .38, .46))
                g.box(((xa + xb) / 2, y0 + .12, z), (xb - xa - .006, .30, .022), M("alu"))
                for q in range(int((xb - xa) / .16)):         # price tickets, not a white stripe
                    if r.random() < .7:
                        tx = xa + .05 + q * .16 + r.uniform(0, .05)
                        g.box((tx + .02, y0 - .034, z - .002), (.045, .004, .026), M("food_white"))
                loads(g, s, xa + .018, xb - .018, y0 - .03, z + .0112, gap - .036)
                z += gap
        for k in range(int(w / 1.4)):                        # low gondolas behind the glass: a closed back, two open boards and a top, all of them loaded
            x0 = .15 + k * 1.4
            g.box((x0 + .55, .735, .45), (1.1, .19, .86), M("alu"), bev=.01); g.box((x0 + .55, .52, .06), (1.1, .24, .08), M("trim_black")); g.box((x0 + .55, .615, .885), (1.12, .43, .022), M("alu"))
            for x in (x0 + .008, x0 + 1.092):
                g.box((x, .52, .48), (.016, .24, .80), M("alu"))
            for z, room in ((.108, .24), (.375, .22), (.622, .22), (.8962, .26)):
                if .3 < z < .8:
                    g.box((x0 + .55, .52, z - .009), (1.068, .24, .016), M("alu"))
                loads(g, s, x0 + .03, x0 + 1.07, .405, z, room, .20)
    else:
        for k in range(int(w / 1.5)):                        # booths, framed prints, menu slips
            x = .75 + k * 1.5
            g.box((x, depth - .5, .74), (.95, .6, .04), M("wood_dark"), bev=.01); g.cyl((x, depth - .5, 0), (x, depth - .5, .72), .035, M("alu"), 8)
            g.box((x, depth - .06, 1.12), (1.15, .10, .9), M("wood_dark"), bev=.02)
            u, v = r.randrange(16) / 16, r.randrange(8) / 8
            for q in range(3):
                g.quad((x - .45 + q * .32, depth - .012, 1.75), (x - .19 + q * .32, depth - .012, 1.75), (x - .19 + q * .32, depth - .012, 2.12), (x - .45 + q * .32, depth - .012, 2.12), M("goods_lit"),
                       ((u + q / 16, v), (u + (q + 1) / 16, v), (u + (q + 1) / 16, v + 1 / 8), (u + q / 16, v + 1 / 8)))
            g.lathe([(.02, .30), (.12, .16), (.17, 0)], M("lamp_shade"), 16, T(x, depth * .55, 1.95)); g.cyl((x, depth * .55, 2.2), (x, depth * .55, h), .005, M("cable"), 5)
    if glazed:
        nf = max(2, int(w / 1.15))
        fr = M("alu")
        for i in range(nf + 1):
            g.box((w * i / nf, .03, h / 2), (.05, .06, h), fr, bev=.005)
        g.box((w / 2, .03, h - .03), (w, .06, .06), fr); g.box((w / 2, .03, .10), (w, .07, .2), fr); g.box((w / 2, .03, 2.12), (w, .05, .045), fr)
        g.quad((0, .035, .2), (w, .035, .2), (w, .035, h), (0, .035, h), M("win_shop"))
        for _ in range(int(w * 1.3)):                        # bills stuck on the glass
            x, z = r.uniform(.1, w - .4), r.choice((r.uniform(.3, .7), r.uniform(1.6, 2.2)))
            s = r.uniform(.12, .20) if style == "goods" else r.uniform(.16, .30)      # a dispensary has cards in its window, not posters: they must not hide the shelves
            u, v = r.randrange(16) / 16, r.randrange(8) / 8
            g.quad((x, .028, z), (x + s, .028, z), (x + s, .028, z + s * 1.3), (x, .028, z + s * 1.3), M("goods_lit"), ((u, v), (u + 1 / 16, v), (u + 1 / 16, v + 1 / 8), (u, v + 1 / 8)))
    g.obj(name, coll, Mw)


def facing(loc, face):
    """Matrix for a sign: plumb vertical, face direction given as heading (deg)."""
    a = math.radians(face)
    n = Vector((math.cos(a), math.sin(a), 0))
    return frame(Vector(loc), Vector((0, 0, 1)).cross(n), Vector((0, 0, 1)), n)


def place(o_mesh, name, coll, loc, face, w=0):
    return inst(o_mesh, name, coll, facing(loc, face))
