"""Overhead neon canopy. Signs are solved from the hero compositions (Gold
pixel -> world plane) so one physical set serves every shot. All plumb: only a
heading is ever given, never pitch or roll.

海鮮酒家 / JENEY LOBSTER SEAFOOD exists exactly once, far side, single-sided.
"""
import math, random
import numpy as np
from mathutils import Matrix, Vector
from core import world as W
from core.geo import Geo, T, Rz, S, frame
from core.kit import Parts, cable, channel_letters, place, regas, sign, spec, truss
from core.mats import M

SEAFOOD = dict(loc=(2.25, 12.20, 4.36), face=-113.0, k=.87)


def bat(s=1.0):
    """Symmetric bat outline in XY, wingspan 2*s."""
    h = [(0, .13), (.045, .25), (.080, .15), (.12, .09), (.20, .13), (.31, .26), (.46, .31), (.64, .27), (.82, .14), (.95, -.02), (1.03, -.24), (.91, -.12), (.80, -.09), (.72, -.26), (.60, -.12), (.50, -.10), (.41, -.28), (.31, -.13), (.20, -.11), (.10, -.24), (.0, -.35)]
    return [(x * s, y * s) for x, y in h] + [(-x * s, y * s) for x, y in h[::-1][1:-1]]


def smooth(P, n=6):
    """Closed Catmull-Rom."""
    P = np.array(P); k = len(P); out = []
    for i in range(k):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % k], P[(i + 2) % k]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def ring(r, n=48):
    return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def ngaap_tubes(g, x, y, k):
    channel_letters(g, "ngaap", -.002, .040, k, (x, y))


def coin():
    """Hammered gilt coin, cash-coin boss and a red bent-tube bat."""
    g = Geo()
    gl = M("gold_leaf")
    R = .82
    from mathutils import noise
    g.lathe([(R - .05, .010), (R - .01, .014), (R + .02, 0), (R + .02, -.16), (.0001, -.16)], gl, 96)
    bt = np.array([(x, y + .34) for x, y in smooth(bat(.66), 5)])
    e0, e1 = bt, np.roll(bt, -1, 0)
    na, nr = 560, 150                                          # beaten disc: dents, a raised bat and the cash-coin boss, all one skin
    A, Q = np.meshgrid(np.linspace(0, 2 * math.pi, na + 1), np.linspace(.002, 1, nr) ** .75 * (R - .05), indexing="ij")
    X, Y = Q * np.cos(A), Q * np.sin(A)
    p = np.stack([X, Y], -1)[..., None, :]
    d = e1 - e0
    t = np.clip(((p - e0) * d).sum(-1) / (d * d).sum(-1), 0, 1)
    dist = np.sqrt((((p - e0) - t[..., None] * d) ** 2).sum(-1)).min(-1)
    y0, y1 = e0[:, 1], e1[:, 1]
    cr = ((y0 > p[..., 1]) != (y1 > p[..., 1])) & (p[..., 0] < (e1[:, 0] - e0[:, 0]) * (p[..., 1] - y0) / np.where(y1 == y0, 1e-9, y1 - y0) + e0[:, 0])
    ins = (cr.sum(-1) % 2 == 1) & (dist > .004)              # enamel stops under the glass
    rise = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    def beaten(x, y):                                          # planishing-hammer facets: shallow bowls meeting in soft ridges
        s = 7.5
        w = Vector((x * s + .35 * noise.noise(Vector((x * 5, y * 5, 2))), y * s, 1.3))
        d1, d2 = noise.voronoi(w)[0][:2]
        return .017 * min(1, d1 / .75) ** 2 - .006 * math.exp(-((d2 - d1) / .10) ** 2) + .010 * noise.noise(Vector((x * 3, y * 3, 7)))
    Z = np.array([[beaten(x, y) for x, y in zip(u, v)] for u, v in zip(X, Y)])
    Z += .012 * rise(Q / (R - .05) * 16 - 15)                   # a low struck rim: it is a flat medallion, not a dish
    ribs = .006 * np.abs(np.sin(np.arctan2(Y - .62, np.abs(X) + 1e-6) * 9))
    Z += np.where(ins, .026 * rise(dist / .040) - ribs * rise(dist / .05), 0)
    qc = np.hypot(X, Y + .34)
    Z += .012 * rise((.375 - qc) / .010) + .014 * rise((qc - .300) / .012) * rise((.362 - qc) / .012)
    cell = ins[:-1, :-1] & ins[1:, 1:]
    g.grid(np.stack([X, Y, Z], -1), gl, mask=~cell); g.grid(np.stack([X, Y, Z], -1), M("bat_red"), mask=cell)      # the bat is enamelled over the gilt
    g.tube([(x, y, .07) for x, y in ring(R - .015, 64)], .010, M("neon_coin"), 7, closed=True)
    cy = -.34
    g.box((0, cy, .028), (.20, .20, .05), M("trim_black")); 
    for q in range(4):
        g.box((0, .116, .040), (.262, .032, .045), gl, T(0, cy, 0) @ Rz(90 * q))
    g.quad((-.37, cy - .37, .040), (.37, cy - .37, .040), (.37, cy + .37, .040), (-.37, cy + .37, .040), M("sg_coin_face"))      # 永興大押 chased round the hole (top, bottom, right, left)
    B = [tuple(q) for q in bt]
    g.tube([(x, y, .074) for x, y in B], .0120, M("neon_bat"), 8, closed=True)
    q = lambda x, y: (x * .66, y * .66 + .34, .076)
    for sx in (-1, 1):                                       # finger bones run from the wrist to every point of the wing
        for tip in ((.99, -.17), (.72, -.23), (.41, -.25)):
            a, b = np.array(q(sx * .30, .28)), np.array(q(sx * tip[0], tip[1]))
            g.tube([a * (1 - t) + b * t + np.array((0, .030 * math.sin(math.pi * t), .010 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 7)], .0072, M("neon_bat"), 6)
        g.tube([q(sx * .06, .10), q(sx * .16, .20), q(sx * .30, .28)], .0072, M("neon_bat"), 6)
    return g


def gourd(k=1.0):
    """押 inside the pawnbroker's gourd: green double border on a dark board."""
    g = Geo()
    out = [(0, .86), (.13, .83), (.17, .72), (.10, .62), (.13, .55), (.34, .54), (.60, .50), (.66, .34), (.58, .20), (.60, -.05), (.56, -.36), (.40, -.60), (.18, -.72), (0, -.75)]
    P = smooth([(x * k, y * k) for x, y in out] + [(-x * k, y * k) for x, y in out[::-1][1:-1]], 6)
    A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    P = P if A > 0 else P[::-1]
    big = [(x * 1.07, y * 1.06) for x, y in P]
    g.prism(big, .16, M("steel_case"), T(0, 0, -.16))
    g.prism([(x * 1.03, y * 1.03) for x, y in P], .006, M("board_paint"))
    for q in (1.0, .93):
        g.tube([(x * q, y * q, .055) for x, y in P], .0095, M("neon_green"), 7, closed=True)
    ngaap_tubes(g, 0, -.12 * k, .92 * k)
    return g


def bat_ring(wing=.72, r=.44, col="gold", bcol="red"):
    """Bat over a ringed 押: the alley-mouth and corridor pawn signs."""
    g = Geo()
    g.lathe([(.0001, 0), (r + .05, 0), (r + .06, -.03), (r + .06, -.13), (.0001, -.13)], M("board_paint"), 48)
    for q in (r, r - .045):
        g.tube([(x, y, .05) for x, y in ring(q, 56)], .0088, M("neon_" + col), 7, closed=True)
    ngaap_tubes(g, 0, 0, r * 1.32)
    B = [(x, y + r + .26 * wing / .72) for x, y in smooth(bat(wing), 5)]
    A = sum(B[i][0] * B[(i + 1) % len(B)][1] - B[(i + 1) % len(B)][0] * B[i][1] for i in range(len(B)))
    g.prism(B if A > 0 else B[::-1], .05, M("board_paint"), T(0, 0, -.06))
    g.tube([(x, y, .05) for x, y in B], .0095, M("neon_" + bcol), 7, closed=True)
    for sx in (-1, 1):
        for dx, dy, ex, ey in ((.18, .14, .58, .05), (.22, .08, .38, .0)):
            y0 = r + .26 * wing / .72
            g.tube([(sx * .10 * wing, y0 + .14 * wing, .05), (sx * (dx + ex) / 2 * wing, y0 + (.30) * wing, .05), (sx * ex * wing, y0 + ey * wing, .05)], .006, M("neon_" + bcol), 5)
    return g


def hang(coll, name, me, loc, face, wall_y=None, w=1.0, h=1.0, dbl=True, k=1.0, slim=False):
    """Place a sign and carry it on lattice arms back to its own building."""
    o = place(me, "SIGN_" + name, coll, loc, face)
    o.matrix_world = o.matrix_world @ S(k)
    if wall_y is None:
        return o
    g = Geo()
    m = o.matrix_world
    if slim:                                                  # single outrigger pipe and a stay, for small signs
        a = m @ Vector((0, h * .5, -.10))
        g.cyl(a, (a.x + .02, wall_y, a.z + .02), .024, M("steel_rust"), 10); g.cyl((a.x, a.y, a.z), (a.x, wall_y, a.z + .9), .008, M("steel_dark"), 6)
        for xx in (-.12, .12):
            q = m @ Vector((xx / k, h * .42, -.10)); g.cyl(q, (q.x, q.y, a.z), .010, M("steel_rust"), 6)
        g.obj("TRUSS_" + name, coll)
        return o
    for zz in ((h * .42, -h * .42) if dbl else (h * .5 + .12,)):
        for xx in (-w * .38, w * .38):
            a = m @ Vector((xx, zz, -.30))
            if abs(wall_y - a.y) > .25:
                truss(g, a, (a.x, wall_y, a.z), .22, None, "steel_rust", .017)
    a, b = m @ Vector((-w * .5, h * .5 + .10, -.16)), m @ Vector((w * .5, h * .5 + .10, -.16))
    truss(g, a, b, .18, None, "steel_rust", .015)
    for xx in (-w * .45, w * .45):                           # guy rods to the wall above
        a = m @ Vector((xx, h * .5, -.16))
        g.cyl(a, (a.x + .3 * (1 if xx < 0 else -1), wall_y, a.z + abs(wall_y - a.y) * .8 + .4), .009, M("steel_dark"), 6)
        c = m @ Vector((xx, -h * .5, -.16))
        g.cyl(a, c, .02, M("steel_rust"), 6)
    g.obj("TRUSS_" + name, coll)
    return o


FACES = []                                                    # lettered faces the Shot 03 look-up has to read


def lettered(o, w, h):
    q = [W.project(906, o.matrix_world @ Vector((x * w / 2, y * h / 2, .03))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    FACES.append((np.array([p[:2] for p in q]), max(p[2] for p in q)))
    return o


def crosses(a, b, pad=10):
    """Does steel from a to b pass in front of a lettered face in the look-up?"""
    for t in np.linspace(0, 1, 40):
        x, y, d = W.project(906, [p + (q - p) * t for p, q in zip(a, b)])
        for q, near in FACES:
            e = np.roll(q, -1, 0) - q
            s = e[:, 0] * (y - q[:, 1]) - e[:, 1] * (x - q[:, 0])
            n = np.hypot(*e.T) * pad
            if 0 < d < near and ((s > -n).all() or (s < n).all()):
                return True
    return False


def solve(frame_no, px, py, axis, v):
    return W.unproject(frame_no, px, py, axis, v)[0]


def build(coll):
    parts = Parts()
    YF = W.WALL_F
    me = lambda n, d=.26, **k: parts.get(("s", n), lambda: sign(n, d, **k).mesh("sign_" + n, 35))
    # --- the hero, once -----------------------------------------------------
    hang(coll, "SEAFOOD_JENEY_LOBSTER", me("seafood", .34), SEAFOOD["loc"], SEAFOOD["face"], YF, 4.6, 1.95, k=SEAFOOD["k"])
    # --- Shot 03 canyon, far side buildings -------------------------------------
    for n, px, py, y, face, dy in (("kamwah_big", 270, 300, 11.6, -55, 0), ("siumei_v", 455, 112, 12.3, -50, 0), ("wingon_v", 588, 366, 12.0, -66, 0),
                                   ("bank_v", 1165, 285, 12.2, -124, 0), ("mingwah_l", 1435, 175, 12.3, -120, 0), ("clock_l", 1115, 520, 12.0, -106, 0)):
        p = solve(906, px, py, 1, y)
        s = spec(n)
        k = .88 if n == "kamwah_big" else 1
        lettered(hang(coll, n, me(n, .30), p, face, YF, s["w"], s["h"], dbl=s["h"] < 1.5, k=k), s["w"], s["h"])
    hang(coll, "ice_l", me("ice_l", .28), (-4.45, 12.5, 6.68), -68, YF, 1.75, 1.0)      # above the Shot 01/04 frame line
    p = solve(906, 760, 268, 1, 11.9)
    lettered(hang(coll, "pawn_coin", coin().mesh("pawn_coin", 35), p, -92, YF, 1.5, 1.5), 1.4, 1.4)
    q = (p[0], p[1], p[2] - 1.68)
    lettered(place(gourd(.86).mesh("pawn_gourd", 35), "SIGN_pawn_gourd", coll, q, -96), 1.2, 1.3)
    g = Geo()
    for sx in (-.3, .3):
        g.cyl((p[0] + sx, p[1] + .1, p[2] - .6), (p[0] + sx, p[1] + .1, p[2] - 1.3), .012, M("steel_dark"), 6)
    # --- the big pawn sign strung across the alley: Shots 01 and 04. It hangs 8 m in, so the
    # Shot 03 look-up (which has its own coin and gourd) passes clean over it.
    px, py, pz, pk = -1.32, 22.0, 3.66, 1.42
    o = place(bat_ring(.66, .40).mesh("pawn_alley", 35), "SIGN_pawn_alley", coll, (px, py, pz), -90)
    o.matrix_world = o.matrix_world @ S(pk)
    for zz in (pz + .15, pz + 1.02):
        g.cyl((W.ALLEY[0], py + .22, zz), (W.ALLEY[1], py + .22, zz), .026, M("steel_rust"), 8)
    for q in range(6):
        x0_, w_ = W.ALLEY[0], (W.ALLEY[1] - W.ALLEY[0]) / 6
        g.cyl((x0_ + w_ * q, py + .22, pz + (.15 if q % 2 else 1.02)), (x0_ + w_ * (q + 1), py + .22, pz + (1.02 if q % 2 else .15)), .014, M("steel_rust"), 5)
    g.obj("CANOPY_frames", coll)
    # --- corridor: Shots 05 and 06 ----------------------------------------------------
    for n, fr, px, py, x, face, wy, k in (("gdragon", 1150, 250, 158, 9.6, -145, YF, .90), ("kamwah05", 1150, 706, 226, 18.0, 180, YF, 1), ("wingon05", 1150, 968, 128, 22.0, 180, W.WALL_N, 1),
                                          ("ice05", 1150, 1186, 104, 12.0, 180, W.WALL_N, .67), ("siumei05", 1150, 1127, 214, 13.6, 180, W.WALL_N, 1), ("clock05", 1150, 1506, 62, 3.4, 178, W.WALL_N, .52)):
        p = solve(fr, px, py, 0, x)
        s = spec(n)
        hang(coll, n, me(n, .24), p, face, wy, s["w"], s["h"], k=k)
    p = solve(1150, 553, 146, 0, 13.0)
    hang(coll, "pawn_corridor", bat_ring(.78, .60, "gold", "gold").mesh("pawn_corridor", 35), p, 180, YF, 1.0, .6)
    # low cantilever just past the Shot 05 camera: frames Shot 06, stays above Shot 05 and behind the Shot 01 pillar
    hang(coll, "pawn_shield", gourd(1.0).mesh("pawn_shield", 35), (3.00, 3.80, 4.18), 180, W.WALL_N, 1.0, 1.72, k=.37, slim=True)
    # the watchmaker's lightbox of Shot 06 hangs where Shot 05 must stay dark: it comes in with the guard rail while he looks round at #408
    from modules.home import flown
    g = sign("clock06", .20, double=False)
    m = frame(Vector((7.6, 4.02, 3.46)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    X = np.array(m @ S(.68))
    g.v = [np.asarray(a, float) @ X[:3, :3].T + X[:3, 3] for a in g.v]
    for zz in (3.66, 3.28):
        g.cyl((7.7, 4.02 - .55, zz), (7.7, W.WALL_N, zz), .022, M("steel_rust"), 8)
    flown(g, "HALL_clock", coll, -5.2, base=Matrix(), crease=35)
    # --- west end: what the living-room window looks out on
    for n, px, py, x, k in (("clock05", 1560, 196, -9.6, .50), ("ice_n", 1385, 226, -9.6, .40)):      # one whole sign per pane
        o = place(me(n, .24), "SIGN_west_" + n, coll, solve(92, px, py, 0, x), 0)
        o.matrix_world = o.matrix_world @ S(k)
    from modules.farside import awning
    g = Geo()
    g.M = Rz(90)                                              # hawker canvas square to the window: local x = world y, local y = -world x
    awning(g, -1.6, 3.7, 2.10, 10.9, 1.66, 9.2, "tarp_green", 13, .16, .07, 5, .03)
    for i in range(6):
        x = -1.2 + i * .88
        g.cyl((x, 9.45, 1.72), (x, 9.45, 1.50), .004, M("cable"), 5); g.lathe([(.012, .03), (.026, .0), (.024, -.02), (.0001, -.045)], M("bulb"), 12, T(x, 9.45, 1.47) @ S(1.6))
    for x in (-1.5, 3.6):
        g.cyl((x, 9.25, 0), (x, 9.25, 1.66), .018, M("alu"), 8)
    g.M = T()
    g.obj("WEST_street", coll)
    # --- cross-street signs slung over the near lane; the kerb look-down catches them in the film
    g = Geo()
    truss(g, (-4.1, 8.40, 10.05), (4.9, 8.40, 10.05), .26, None, "steel_rust", .018)
    for x in (-3.9, .35, 4.7):
        g.cyl((x, 8.40, 10.15), (x, YF, 12.4), .012, M("steel_dark"), 6); truss(g, (x, 8.40, 10.05), (x, YF, 10.05), .24, None, "steel_rust", .015)
    g.obj("GANTRY", coll)
    for n, x, z, k in (("kamwah05", -2.10, 9.30, .46), ("siumei05", 1.35, 9.20, .74)):
        o = place(regas(me(n, .24), f"sign_{n}_new"), "SIGN_gantry_" + n, coll, (x, 8.25, z), -90); o.matrix_world = o.matrix_world @ S(k)
    place(regas(parts.get("gourd_g", lambda: gourd(1.0).mesh("pawn_gantry", 35)), "pawn_gantry_new"), "SIGN_gantry_pawn", coll, (3.55, 8.10, 9.15), -90)
    # --- receding corridor and lane signage (shared meshes): depth sparkle and wet-road streaks
    r = random.Random(41)
    pool = {0: ("far_hotel", "far_sauna", "far_noodle"), 1: ("far_mahjong", "far_tea", "far_salon")}
    x = 48.0                                                 # all of it behind the 296C: nothing hangs in front of the bus
    for i in range(5):                                       # each business stays on its own side of the road
        side = i % 2
        n = pool[side][(i // 2) % 3]
        y = r.uniform(10.2, 12.4) if side else r.uniform(1.5, 2.6)
        o = place(me(n, .24), "SIGN_" + n, coll, (x, y, (4.4, 6.6, 8.2, 5.6)[(i // 2) % 4] + r.uniform(-.3, .3)), 180)
        o.matrix_world = o.matrix_world @ S(r.uniform(.95, 1.2))
        x += r.uniform(5.0, 7.0)
    # --- bracing and cable tangle ------------------------------------------------------
    g = Geo()
    r = random.Random(12)
    for x, z, y1 in ((-5.4, 7.6, 11.4), (-4.0, 9.0, 11.7), (.62, 8.5, 11.9), (1.5, 6.55, 11.6), (3.9, 7.35, 11.7), (5.3, 8.7, 11.8), (.62, 10.6, 11.9)):      # storey-high bays of the canopy steelwork
        while y1 < YF - .4 and any(crosses((x + e, YF, z + q), (x + e, y1, z + q)) for q in (-.15, 0, .85, 1.0) for e in (-.13, .13)):
            y1 += .1                                         # cut back until every sign it passes reads clean
        if y1 >= YF - .4:
            continue
        for zz in (z, z + .85):
            truss(g, (x, YF, zz), (x, y1, zz), .24, None, "steel_rust", .017)
        for q in range(4):
            ya, yb = YF + (y1 - YF) * q / 4, YF + (y1 - YF) * (q + 1) / 4
            g.cyl((x, ya, z), (x, yb, z + .85), .013, M("steel_rust"), 5); g.cyl((x, ya, z + .85), (x, yb, z), .013, M("steel_rust"), 5)
        g.cyl((x, y1, z - .15), (x, y1, z + 1.0), .024, M("steel_rust"), 6)
    for i in range(11):
        z = r.uniform(5.2, 12.5)
        x = r.uniform(-4.5, 6)
        dx, run = r.uniform(-.6, .6), r.uniform(1.2, 2.6)
        while run > .5 and any(crosses((x + e, YF, z), (x + dx + e, YF - run, z)) for e in (-.11, .11)):
            dx, run = dx * .9, run * .9
        if run > .5:
            truss(g, (x, YF, z), (x + dx, YF - run, z), .20, None, "steel_rust", .015)
    for i in range(44):
        x, z = r.uniform(-8, 9), r.uniform(5.0, 13)
        a = (x, YF - r.uniform(.1, 1.8), z)
        b = (x + r.uniform(-5, 5), YF - r.uniform(.1, 1.8), z + r.uniform(-1.4, 1.4))
        cable(g, a, b, r.uniform(.1, .8), r.choice((.007, .010, .014)))
    for i in range(16):                                      # across the road
        x, z = r.uniform(-7, 40), r.uniform(8.0, 13)
        cable(g, (x, YF, z), (x + r.uniform(-4, 4), W.WALL_N, z + r.uniform(-1, 1)), r.uniform(.5, 1.4), .010, n=22)
    for i in range(16):
        x, z = r.uniform(3, 40), r.uniform(4.6, 9)
        cable(g, (x, W.WALL_N + r.uniform(.1, 1.4), z), (x + r.uniform(2, 7), W.WALL_N + r.uniform(.1, 1.4), z + r.uniform(-.8, .8)), r.uniform(.1, .5), .010)
    # bamboo scaffold poles by the corridor flank
    for i in range(7):
        x = 7.2 + i * 1.15
        g.cyl((x, W.WALL_N + .5, 3.4), (x + .1, W.WALL_N + .5, 11), .022, M("steel_dark"), 6)
    for z in np.arange(3.6, 11, 1.1):
        g.cyl((6.8, W.WALL_N + .53, z), (14.6, W.WALL_N + .53, z + .05), .020, M("steel_dark"), 6)
    from core.rig import LIGHTS                               # catenary lamps: a fixture for every street light in the rig
    for nm_, _, (lx, ly, lz), *_r in LIGHTS:
        if nm_.startswith("street_"):
            cable(g, (lx, YF, lz + .55), (lx, W.WALL_N, lz + .55), .42, .010, n=20)
            g.box((lx, ly, lz + .16), (.62, .26, .10), M("pipe_grey"), bev=.03); g.box((lx, ly, lz + .095), (.50, .18, .035), M("lantern"), bev=.01)
    g.obj("CANOPY_steel_cables", coll)
