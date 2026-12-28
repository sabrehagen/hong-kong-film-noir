"""#408: living room, tiled hallway, peeling-green double door, porch, stone
steps and the celadon mosaic corner frontage under the Ming Wah neon.

Module space is the frontage frame: +X = viewer's right when looking at the
door from the street (-u), +Y = into the building (-v), Z up.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import water, world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst, key, relief
from core.kit import Parts, ac_split, cable, sign, tenement
from core.mats import M
from core.props import prop

HM = frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))
HZ, DH, (XR, XL), PD = W.HALL_Z, W.DOOR_H, W.DOOR_X, W.PORCH      # XR, XL: right and left jamb seen from inside
WIN = W.WINDOWS[0]


def mailbox(w, h, seed):
    g = Geo()
    m = M("mail_porch")
    g.box((0, -.045, 0), (w, .09, h), m, bev=.005)
    g.box((0, -.093, 0), (w * .93, .008, h * .93), m, bev=.003)
    g.box((0, -.098, h * .30), (w * .66, .004, h * .085), M("trim_black"))
    g.box((0, -.101, h * .36), (w * .72, .012, .006), m, Rx(0))
    for i in range(3):
        for j in range(4):
            g.box(((j - 1.5) * w * .075, -.0975, -h * .28 + i * h * .055), (w * .045, .003, h * .020), M("trim_black"))
    g.lathe([(.007, 0), (.006, .004), (.0001, .005)], M("brass"), 10, T(w * .36, -.097, .0) @ Rx(90))
    r = random.Random(seed)
    if r.random() < .75:
        a, b = r.uniform(-.2, .1) * w, r.uniform(-.1, .05) * h
        m2 = T(a, -.0985, b) @ Ry(r.uniform(-9, 9))
        q = ((-w * .2, 0, -h * .16), (w * .2, 0, -h * .16), (w * .2, 0, h * .16), (-w * .2, 0, h * .16))
        if r.random() < .6:                                   # a printed slip: one of the bordered labels of the goods sheet (column, row from the top)
            u, v = r.choice(((1, 2), (9, 1), (11, 2), (6, 2), (12, 3), (1, 4), (3, 4), (7, 7), (8, 7)))
            u, v, e = u / 16, 1 - (v + 1) / 8, .002
            g.quad(*q, M("goods_lit"), ((u + e, v + e), (u + 1 / 16 - e, v + e), (u + 1 / 16 - e, v + 1 / 8 - e), (u + e, v + 1 / 8 - e)), M=m2)
        else:                                                 # an old typed notice, gone the colour of tea
            g.quad(*q, M("cardboard"), M=m2)
            for i in range(5):
                l = w * (.24 if i == 0 else r.uniform(.17, .32))
                g.box((0 if i == 0 else l / 2 - w * .16, -.0006, h * (.115 - .055 * i)), (l, .0006, h * (.022 if i == 0 else .011)), M("trim_black"), m2)
    return g.mesh(f"mailbox_{int(w * 100)}_{seed}", 30)


def digits(text, h, t, mat, pen=.078):
    """Cast numerals built from strokes (no font needed at this scale)."""
    g = Geo()
    w = h * .56
    G = {"4": [[(.70, 0), (.70, 1.0), (.05, .34), (.98, .34)]],
         "0": [[(.5 + .40 * math.cos(a), .5 + .5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)]],
         "8": [[(.5 + .33 * math.cos(a), .745 + .255 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)], [(.5 + .42 * math.cos(a), .255 + .27 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)]]}
    x0 = -(len(text) * w * 1.32 - w * .32) / 2
    for i, c in enumerate(text):
        for s in G[c]:
            P = [(x0 + i * w * 1.32 + x * w, -t, (y - .5) * h) for x, y in s]
            dense = [tuple(np.array(P[k]) + (np.array(P[k + 1]) - np.array(P[k])) * q) for k in range(len(P) - 1) for q in (np.linspace(0, 1, 6, endpoint=False) if len(P) < 8 else (0,))] + [P[-1]]
            g.tube(dense, h * pen, mat, 9)
    return g


def gooseneck():
    g = Geo()
    m = M("bronze_dark")
    g.lathe([(.05, 0), (.045, .014), (.02, .02)], m, 18, T(0, 0, .16) @ Rx(90))
    g.tube([(0, 0, .16), (0, -.12, .20), (0, -.22, .18), (0, -.26, .10), (0, -.26, .05)], .010, m, 8)
    g.lathe([(.020, .07), (.035, .055), (.05, .030), (.115, -.012), (.120, -.022), (.112, -.018), (.045, .020)], m, 30, T(0, -.26, 0))
    g.lathe([(.0001, -.105), (.022, -.098), (.036, -.070), (.034, -.040), (.020, -.012), (.018, .01)], M("bulb"), 20, T(0, -.26, 0))
    return g


TILE = .0225
SPALL = (1.665, .18, 2.97, 1.215)                             # on the 22.5 mm tile grid


def spall_panel(g):
    """Facade patch where the mosaic has blown. Tiles go one by one, some only in
    half; a crumbling skirt of render and mortar slopes back to the brickwork, which
    is a 6 mm height field: worn bricks, raked joints, smeared cement."""
    from mathutils import noise
    x0, z0, x1, z1 = SPALL
    nx, nz = round((x1 - x0) / TILE), round((z1 - z0) / TILE)
    ms, ed, bk = M("mosaic"), M("spall_edge"), M("brick_solid")
    nn = lambda x, z, k, s: noise.noise(Vector((x * k, z * k, s)))
    LOBES = tuple((a, b, .74 * rx, .74 * rz) for a, b, rx, rz in ((.41, .68, .30, .23), (.76, .40, .34, .19), (.63, .56, .20, .20)))      # about one per cent of the Shot 06 frame

    def field(x, z):                                          # < 1 inside the blown area
        d = min(math.hypot((x - x0 - a) / rx, (z - z0 - b + .18) / rz) for a, b, rx, rz in LOBES)
        return d + .40 * nn(x, z, 6.5, 3.1) + .20 * nn(x, z, 19, 8.7) + .07 * nn(x, z, 60, 1.7)

    C = np.array([[field(x0 + i * TILE, z0 + j * TILE) for j in range(nz + 1)] for i in range(nx + 1)])
    dice = lambda i, j, q: .5 + .5 * noise.cell(Vector((i * 1.7 + .3, j * 1.3 + .7, q)))      # 0 to 1
    edge = lambda i, j: min(i, j, nx - 1 - i, nz - 1 - j) < 1
    on = lambda i, j: edge(i, j) if not (0 <= i < nx and 0 <= j < nz) else edge(i, j) or (C[i:i + 2, j:j + 2].mean() >= 1.0 + .16 * (dice(i, j, 5) - .5) and not (C[i, j] < 1.45 and dice(i, j, 8) < .035))
    K = np.array([[on(i, j) for j in range(nz)] for i in range(nx)])      # mosaic lets go tile by tile, at its joints
    held, todo = np.zeros_like(K), [(i, j) for i in range(nx) for j in range(nz) if edge(i, j)]      # what no longer hangs on to the wall round the hole has fallen: nothing floats on the bricks
    while todo:
        i, j = todo.pop()
        if 0 <= i < nx and 0 <= j < nz and K[i, j] and not held[i, j]:
            held[i, j] = True; todo += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    K = held
    gone = lambda i, j: 0 <= i < nx and 0 <= j < nz and not K[i, j]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * TILE, x0 + (i + 1) * TILE, z0 + j * TILE, z0 + (j + 1) * TILE
            grip = [q for q, (p_, r_) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))) if not K[i, j] and 0 <= i + p_ < nx and 0 <= j + r_ < nz and K[i + p_, j + r_]]      # sides on which a whole tile still stands
            if K[i, j]:
                g.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), ms, ((a, c), (b, c), (b, d), (a, d)))
                sides = [((b, c), (b, d)) if gone(i + 1, j) else None, ((a, d), (a, c)) if gone(i - 1, j) else None, ((b, d), (a, d)) if gone(i, j + 1) else None, ((a, c), (b, c)) if gone(i, j - 1) else None]
                T_ = [q for q in sides if q]
            elif grip and dice(i, j, 11) < .10:               # one in ten along the rim is snapped across instead: a triangle of it, its whole long side still bedded against the tile next door
                s_ = grip[int(dice(i, j, 12) * len(grip)) % len(grip)]
                P_ = [(a, c), (b, c), (b, d), (a, d)]
                P_ = [P_[s_], P_[(s_ + 1) % 4], P_[(s_ + 3) % 4]]
                g.add([(q[0], .0004, q[1]) for q in P_], [(0, 1, 2)], ms, [P_])
                T_ = [(P_[1], P_[2])]
            else:
                continue
            for p, q in T_:                                   # its thickness: biscuit-coloured clay
                g.quad((p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], .010, q[1]), (p[0], .010, p[1]), ed); g.quad((q[0], .0002, q[1]), (p[0], .0002, p[1]), (p[0], .010, p[1]), (q[0], .010, q[1]), ed)
    st = .0060
    mx, mz = int((x1 - x0) / st), int((z1 - z0) / st)
    X, Z = [x0 + (x1 - x0) * i / mx for i in range(mx + 1)], [z0 + (z1 - z0) * j / mz for j in range(mz + 1)]
    F = np.array([[field(x, z) for z in Z] for x in X])
    Y, B = np.zeros_like(F), np.zeros_like(F)
    for i, x in enumerate(X):
        for j, z in enumerate(Z):
            row = math.floor((z - z0) / .072)
            u = ((x - x0 + (.1075 if row % 2 else 0) + .006 * nn(x, z, 9, 2)) / .215) % 1
            v = ((z - z0 + .004 * nn(x, z, 8, 6)) / .072) % 1
            e = min(u * .215, (1 - u) * .215, v * .072, (1 - v) * .072) + .0022 * nn(x, z, 70, 4)
            brick = min(1, max(0, (e - .0048) / .0035))
            idn = noise.cell(Vector((math.floor((x - x0 + (.1075 if row % 2 else 0)) / .215) + .5, row + .5, 9)))
            smear = min(1, max(0, (nn(x, z, 11, 13) - .30) / .14))      # cement still clinging to the bricks
            y_b = .026 - .0075 * brick - .0045 * (idn - .5) + (.0021 * nn(x, z, 42, 5) + .0013 * abs(nn(x, z, 95, 17))) * (1 + brick)
            y_r = .0095 + .0035 * nn(x, z, 26, 8) + .0014 * nn(x, z, 90, 9)
            t = min(1, max(0, (.90 + .16 * nn(x, z, 24, 21) - F[i, j]) / .13))      # ragged render line
            t = t * t * (3 - 2 * t) * (1 - .55 * smear)
            Y[i, j], B[i, j] = y_r * (1 - t) + y_b * t, brick * (t > .62)
    P = np.stack([np.repeat(np.array(X)[:, None], mz + 1, 1), Y, np.repeat(np.array(Z)[None], mx + 1, 0)], 2)
    uv = [[(x, z) for z in Z] for x in X]
    need = F[:-1, :-1] < 1.75
    mk = (B[:-1, :-1] + B[1:, 1:] + B[1:, :-1] + B[:-1, 1:]) > 2.4
    return [(P, (bk, ed, ~mk), uv, False, need)]              # one unbroken sheet facing the street, laid as micropolygon relief by frontage()


def flown(g, name, coll, dz, stowed_first=True, crease=30, me=None, base=None):
    """Set piece that waits dz below its place and changes over inside its own windows (W.FLOWN, else W.SETS), while the
    camera cannot see it. checks/sweep.py proves that on every frame, render/bounce.py proves the light does not jump."""
    o = g.obj(name, coll, crease=crease) if g is not None else bpy.data.objects.new(name, me)
    if g is None:
        coll.objects.link(o)
    root = bpy.data.objects.new(name + "_line", None)
    root.matrix_world = HM if base is None else base
    coll.objects.link(root)
    o.parent = root
    a, b = ((0, 0, dz), (0, 0, 0)) if stowed_first else ((0, 0, 0), (0, 0, dz))
    K = [(1, a)]
    for f0, f1 in W.FLOWN.get(name, W.SETS):
        K += [(f0, a), (f1, b)]
        a, b = b, a
    key(o, "location", K + [(W.FRAMES, a)])
    return o


def street_neon(coll):
    """What the pebbled glass of the shut door glows with: a high-sided lorry parked across the street, its dark flank under a
    crimson restaurant sign and an emerald one. It drives off (W.FLOWN) before anyone can look out through the open door."""
    from mathutils import Matrix
    g = Geo()
    y = 10.98
    g.box((-2.4, y, 1.88), (5.4, .10, 3.26), M("street_haze"), bev=.03)      # the chamfered door looks down the street at x -3.9 .. -0.9
    # what is left of two shop signs across the road once pebbled glass has had them: stacked strokes of unequal strength, a loose
    # smear of each colour and a little lamp amber low down, never one round spot
    rr = random.Random(17)
    for cx, cz, w, h_, n, hot, dim in ((-1.38, 2.94, .30, .54, 9, "pane_red", "pane_red_dim"), (-2.91, 1.50, .24, .40, 6, "pane_green", "pane_green_dim")):
        for i in range(n):
            z = cz + h_ * ((i + .5) / n - .5) + rr.uniform(-.03, .03)
            l, x_, tl = w * rr.uniform(.18, .52), cx + rr.uniform(-.34, .34) * w, rr.uniform(-.35, .35)
            g.tube([(x_ - l / 2, y - .09, z - tl * l / 2), (x_ + l / 2, y - .09, z + tl * l / 2)], .045, M(hot if i % 3 != 0 else dim), 7)      # already as soft as the pane makes them: fat and dim, so few rays are wasted
        g.tube([(cx + w * .55, y - .09, cz - h_ * .7), (cx + w * .50, y - .09, cz + h_ * .5)], .007, M(dim), 7)
    for x_, z in ((-2.35, .62), (-1.95, .80), (-2.75, .70)):
        g.tube([(x_, y - .09, z), (x_ + .16, y - .09, z + .02)], .035, M("pane_amber"), 6)
    flown(g, "HALL_street_neon", coll, -3.56, stowed_first=False, base=Matrix())


def porch_front(coll, rail, xr):
    """The street door of Shot 06: tiled wall, cement edge and green timber frame round an opening one door wide, the old
    leaf standing open in it. On the same tile grid as the facade behind."""
    a, b = W.PORCH_X
    ms, gr, ce = M("mosaic"), M("frame_green"), M("render_dark")
    zt, y = 2.50, -.046
    g = Geo()
    x0, x1, zc = XR - .035, 1.385, HZ + DH + .100              # right edge tucked behind the downpipe
    for q in (((b + .07, y, 0), (x1, y, 0), (x1, y, zc), (b + .07, y, zc)), ((x0, y, zt + .07), (b + .07, y, zt + .07), (b + .07, y, zc), (x0, y, zc)), ((x0, y, 0), (a - .07, y, 0), (a - .07, y, zt + .07), (x0, y, zt + .07))):
        g.quad(*q, ms)
    for q in (((x1, y, 0), (x1, .0, 0), (x1, .0, zc), (x1, y, zc)), ((x0, .0, 0), (x0, y, 0), (x0, y, zc), (x0, .0, zc)), ((x0, y, zc), (x1, y, zc), (x1, .0, zc), (x0, .0, zc))):
        g.quad(*q, ce)
    g.box(((b + .06 + XL - .02) / 2, .14, (HZ + zt) / 2), (XL - .02 - b - .06, .27, zt - HZ - .02), M("plaster_white"))      # back of the wall
    for x, s in ((a, -1), (b, 1)):                            # cement reveal, then the frame
        g.box((x + s * .055, y + .010, (zt + HZ) / 2), (.060, .055, zt - HZ + .10), ce, bev=.008); g.box((x + s * .012, .07, (zt + HZ) / 2), (.050, .16, zt - HZ), gr, bev=.004); g.box((x - s * .010, .115, (zt + HZ) / 2), (.030, .05, zt - HZ), gr, bev=.003)
    g.box(((a + b) / 2, y + .010, zt + .055), (b - a + .17, .055, .060), ce, bev=.008); g.box(((a + b) / 2, .07, zt + .012), (b - a + .07, .16, .050), gr, bev=.004)
    g.box(((a + b) / 2, .20, zt + .16), (b - a + .5, .30, .26), M("plaster_white"))
    rail(g, xr)
    flown(g, "HALL_porch_front", coll, -3.7)
    street_neon(coll)
    flown(None, "HALL_porch_leaf", coll, -3.7, me=leaf_mesh(.88), base=HM @ T(a + .004, .045, HZ + .030) @ Rz(109))      # its own axes, so the paint knows where the joinery is


def frontage(coll, parts):
    x0, x1 = -W.CORNER_U, 7.7
    H0 = 3.9
    g = Geo()
    hole_d = (XR - x0, 0, XL - x0, HZ + DH)
    holes_w = [tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(q)) for q in W.WINDOWS]
    ms = M("mosaic")
    hole_s = tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(SPALL))
    g.rect_wall(x1 - x0, H0, [hole_d, *holes_w, hole_s], ms, T(x0, 0, 0))
    relief("HOME_spall", coll, spall_panel(g), 1.8, HM)
    # porch reveal: mosaic both cheeks, rendered soffit
    p5 = .02
    g.quad((XR, -p5, 0), (XR, PD, 0), (XR, PD, HZ + DH), (XR, -p5, HZ + DH), M("mosaic_porch"))
    g.quad((XL, PD, 0), (XL, 0, 0), (XL, 0, HZ + DH), (XL, PD, HZ + DH), ms)
    g.quad((XR, 0, HZ + DH), (XR, PD, HZ + DH), (XL, PD, HZ + DH), (XL, 0, HZ + DH), M("render_a"))
    for x in (XR - .10, XL + .10):                           # proud piers either side
        g.box((x, -p5 / 2 + .001, (HZ + DH) / 2), (.199, p5, HZ + DH), ms)
    # cement edges round the opening
    for x in (XR - .010, XL + .010):
        g.box((x, -p5 - .004, (HZ + DH) / 2 + .02), (.026, .02, HZ + DH + .04), M("render_a"), bev=.004)
    g.box(((XL + XR) / 2, -.018, HZ + DH + .04), (XL - XR + .16, .05, .09), M("render_a"), bev=.006)
    # windows: stone cill, steel frame, dark timber venetian blind part-raised
    for (a, z0, b, z1), drop in zip(W.WINDOWS, (.52, .58)):
        for q in (((a, 0, z0), (b, 0, z0), (b, .16, z0), (a, .16, z0)), ((a, .16, z1), (b, .16, z1), (b, 0, z1), (a, 0, z1)), ((a, .16, z0), (a, .16, z1), (a, 0, z1), (a, 0, z0)), ((b, 0, z0), (b, 0, z1), (b, .16, z1), (b, .16, z0))):
            g.quad(*q, M("render_a"))
        g.box(((a + b) / 2, -.03, z0 - .04), (b - a + .16, .18, .08), M("step_stone"), bev=.01)
        al = M("window_frame")
        for x in (a, (a + b) / 2, b):
            g.box((min(b - .025, max(a + .025, x)), .08, (z0 + z1) / 2), (.05, .06, z1 - z0), al, bev=.004)
        for z in (z0 + .025, z1 - .025):
            g.box(((a + b) / 2, .08, z), (b - a, .06, .05), al, bev=.004)
        g.quad((a, .085, z0), (b, .085, z0), (b, .085, z1), (a, .085, z1), M("win_rain"))
        water.on_face(coll, f"pane_{'L' if a < 3 else 'R'}", b - a, z1 - z0, "glass", 17 + int(a * 10), HM @ T((a + b) / 2, .085, (z0 + z1) / 2) @ Rx(90), M("rain_on_glass"))      # what he sees the street through
        for i in range(int((z1 - z0) / .042 * drop)):           # raised blind, tilted shut towards the room: the street sees the dark tops of the slats and slivers of lamplight between them
            z = z1 - .06 - i * .042
            g.box(((a + b) / 2, .155, z), (b - a - .06, .050, .0042), M("rosewood"), T(0, .155, z) @ Rx(43) @ T(0, -.155, -z))
        ln = M("rosewood")                                      # room side: timber lining from the steel frame to the wallpaper, and its casing
        for x in (a + .010, b - .010):
            g.box((x, .236, (z0 + z1) / 2), (.020, .148, z1 - z0), ln)
        for z in (z0 + .010, z1 - .010):
            g.box(((a + b) / 2, .236, z), (b - a, .148, .020), ln)
        for x in (a - .030, b + .030):
            g.box((x, .309, (z0 + z1) / 2), (.080, .018, z1 - z0 + .14), ln, bev=.004)
        g.box(((a + b) / 2, .309, z1 + .030), (b - a + .14, .020, .080), ln, bev=.004); g.box(((a + b) / 2, .322, z0 - .012), (b - a + .16, .046, .026), ln, bev=.005)
        for x in (a + .25, (a + b) / 2, b - .25):
            g.cyl((x, .155, z1 - .05), (x, .155, z1 - .06 - (z1 - z0) * drop), .0022, M("cardboard"), 4)
    g.obj("HOME_frontage", coll, HM)
    # corner return and upper floors
    tenement("HOME_up", coll, parts, HM @ T(x0, 0, 0), x1 - x0, 6, M("mosaic_plain"), 5, H0, 3.05, .3, 1.95, True)
    # stone steps, in two lengths: the right-hand one is a set piece (W.SETS)
    st = M("step_stone")
    xa, xs, xb = -W.STEPS[1], W.PORCH_X[1] + .16, -W.STEPS[0]

    def flight(g, a, b):
        for i in range(3):
            z, d = HZ * (3 - i) / 3, .30 * (i + 1)
            g.box(((a + b) / 2, -d / 2 + .02, z / 2 - .004), (b - a, d + .04, z), st, bev=.012)
            g.worn_block(((a + b) / 2, -d + .010, z - .024), (b - a + .008, .06, .048), st, seed=i + int(a * 10), r0=.007, r1=.022, step=.012)

    def rail(g, x):                                           # tube handrail
        rb = M("rail_black")
        p = [(x, .0, 1.34), (x, -.10, 1.34), (x, -.20, 1.32), (x, -.82, 1.02), (x, -.90, .97), (x, -.93, .90), (x, -.93, 0)]
        g.tube(p, .021, rb, 12)
        g.cyl((x, -.22, 1.31), (x, -.22, HZ), .014, rb, 10); g.cyl((x, -.56, 1.145), (x, -.56, .13), .014, rb, 10)
        g.lathe([(.05, 0), (.045, .012), (.02, .018)], rb, 16, T(x, -.93, 0))
    g = Geo()
    flight(g, xa, xs)
    g.box(((XL + XR) / 2, (PD + .05 - .030) / 2, HZ - .06), (XL - XR, PD + .08, .12), st, bev=.004)
    g.obj("HOME_steps", coll, HM)
    g = Geo(); rail(g, xa + .075); g.obj("HOME_handrails", coll, HM)
    g = Geo(); flight(g, xs, xb); rail(g, xb - .075)
    flown(g, "HALL_steps_right", coll, -1.6, stowed_first=False)
    porch_front(coll, rail, xs - .075)
    # downpipes, conduits
    g = Geo()
    pc, pr = M("pipe_cream"), M("steel_rust")
    for x, rr, top in ((1.40, .058, 9), (1.60, .034, 9), (-2.225, .055, 9)):
        g.cyl((x, -.10, 0), (x, -.10, top), rr, pc, 18)
        for z in (.35, 1.55, 2.55, 3.7, 5.0):
            g.cyl((x, -.10, z), (x, -.10, z + .13), rr * 1.26, pc, 18); g.cyl((x, -.10, z + .13), (x, -.10, z + .15), rr * 1.36, pr, 18)
            g.box((x, -.04, z + .06), (rr * 3.2, .012, .05), pr)
        for z in (.35, 1.55):                                 # rust just under the two lower sockets
            g.lathe([(rr * 1.01, 0), (rr * 1.02, .07), (rr, .08)], pr, 18, T(x, -.10, z - .075))
    g.tube([(1.60, -.10, 3.10), (2.0, -.10, 3.10), (3.6, -.10, 3.12), (6, -.10, 3.12)], .022, pc, 10)
    g.tube([(1.40, -.10, 3.42), (3.4, -.10, 3.45), (6, -.10, 3.45)], .034, pc, 12)
    for z, s in ((3.3, .3), (2.95, .22), (3.6, .4)):
        cable(g, (-2.2, -.05, z), (-.2, -.04, z + .1), s * .3); cable(g, (-.2, -.04, z + .1), (1.0, -.05, z), s * .4)
    g.obj("HOME_pipes", coll, HM, crease=35)
    run = ((.36, -.24, .12), (.36, -.24, -.02), (.42, -.18, -.05), (.44, -.05, -.10), (-.74, -.05, -.13))      # its drain hugs the wall over the window head (z 2.74) and empties into the downpipe at x 1.60
    inst(parts.get("ac_home", ac_split, run), "HOME_ac", coll, HM @ T(2.36, -.02, 2.98))
    # number, lamp, porch furniture
    digits("408", .215, .020, M("brass_bright"), .058).obj("HOME_no408_facade", coll, HM @ T(-1.70, -.004, 1.97) @ S(1.0))
    g = Geo()                                                 # balcony batten that carries L_balcony
    b0, b1 = HM.inverted() @ Vector((-1.85, 1.54, 5.38)), HM.inverted() @ Vector((-.25, 1.70, 5.38))
    g.tube([b0, b1], .045, M("plaster_white"), 8)
    for q in (b0.lerp(b1, .2), b0.lerp(b1, .8)):
        g.cyl(q, (q.x, 0, q.z + .1), .012, M("steel_dark"), 6)
    g.obj("HOME_balcony_batten", coll, HM)
    gooseneck().obj("HOME_gooseneck", coll, HM @ T(-1.70, 0, 2.34) @ S(1.35))
    R = HM @ T(XR, 0, 0) @ Rz(90)                            # plane of the 408-side cheek: local -Y = into the porch
    g = Geo()
    g.box((.150, -.005, 2.100), (.150, .010, .080), M("mail_brown"), bev=.003)
    g.obj("HOME_no408_plate", coll, R)
    digits("408", .046, .013, M("brass_bright")).obj("HOME_no408_porch", coll, R @ T(.150, 0, 2.100) @ S(1.15))
    prop("industrial_wall_lamp", "HOME_lantern", coll, R @ T(.165, -.052, 2.165), h=.32)
    for i, x in enumerate((.004, .115, .226)):
        for j, z in enumerate((1.955, 1.765, 1.575, 1.385)):
            inst(parts.get(("mb", i * 4 + j), mailbox, .108, .182, i * 4 + j), "HOME_mailbox", coll, R @ T(x + .012, 0, z) @ S(1, .40, 1))
    # Ming Wah neon on its raking bracket
    sg = sign("mingwah", .22)
    c = Vector((-.66, -.92, 3.10))
    k = .50
    n = Vector((math.sin(math.radians(30)), -math.cos(math.radians(30)), 0))
    x = Vector((0, 0, 1)).cross(n)
    m = frame(c, x, Vector((0, 0, 1)), n)
    UP = HM @ T(0, 0, .075)                                   # hung high enough to leave the whole seafood sign open from the foyer
    sg.obj("SIGN_mingwah", coll, UP @ m @ S(k), crease=35)
    water.on_face(coll, "mingwah", 2.75, 1.12, "enamel", 13, UP @ m @ S(k), M("rain_bead"), k=k)
    g = Geo()
    e = c + x * (2.75 * k / 2) - n * .06
    w0 = Vector((e.x + .28, -.02, 0))
    for z in (2.86, 3.34):
        g.box(((e.x + w0.x) / 2, (e.y + w0.y) / 2, z), (.045, (Vector((e.x, e.y)) - Vector((w0.x, w0.y))).length, .045), M("steel_dark"), T((e.x + w0.x) / 2, (e.y + w0.y) / 2, 0) @ Rz(math.degrees(math.atan2(w0.y - e.y, w0.x - e.x)) - 90) @ T(-(e.x + w0.x) / 2, -(e.y + w0.y) / 2, 0))
    for za, zb in ((2.86, 3.34), (3.34, 2.86)):
        g.cyl((e.x, e.y, za), (w0.x, w0.y, zb), .012, M("steel_dark"), 8)
    b = c - x * (2.75 * k / 2) - n * .06
    g.cyl((b.x + .1, b.y, 3.36), (b.x - .25, 0, 3.95), .010, M("steel_dark"), 6); g.cyl((e.x - .2, e.y, 3.36), (e.x, 0, 3.98), .010, M("steel_dark"), 6)
    g.box((w0.x, -.012, 3.10), (.12, .024, .64), M("steel_rust"), bev=.004)
    g.obj("HOME_sign_bracket", coll, UP)


def leaf_mesh(w):
    """Bottle-green ledged door: hammered, diamond-rolled frosted light over a fielded panel.
    Hinge edge at x=0, leaf runs along +X, outside face -Y. No handle or knob:
    only the rim lock plate and hinges (the camera never shows anyone touching it)."""
    g = Geo()
    h, t = DH - .06, .046
    d, fr, br = M("door_green" if w > 1 else "door_green_p"), M("frame_green"), M("brass_bright")
    st, z0, z1 = .125, 1.16, h - .16
    for x in (st / 2, w - st / 2):
        g.box((x, 0, h / 2), (st, t, h), d, bev=.004)
    for z, k in ((0, .24), (.92, .24), (h - .16, .16)):
        g.box((w / 2, 0, z + k / 2), (w - 2 * st + .004, t * .97, k), d, bev=.003)
    a, b = st, w - st
    g.box(((a + b) / 2, 0, .58), (b - a, .016, .68), d); g.box(((a + b) / 2, 0, .58), (b - a - .12, .034, .56), d, bev=.012)
    for za, zb in ((.24, .92), (z0, z1)):                     # bolection mouldings, both faces
        for s_ in (-1, 1):
            y = s_ * (t / 2 + .003)
            g.tube([(a, y, za), (b, y, za), (b, y, zb), (a, y, zb)], .0105, fr, 6, closed=True)
    g.box((w / 2, 0, -.004), (w - .012, .014, .014), M("bag_black"))      # brush seal
    g.box(((a + b) / 2, 0, (z0 + z1) / 2), (b - a, .007, z1 - z0), M("door_glass"))
    wi = M("wire_steel")                                      # welded safety wire: tall diamonds, a dozen across the pane, each strand crimped over the next, one net rolled into the pane just under its room face
    for sl in (.74, -.74):
        lo, hi = a - max(0, sl) * z1 + min(0, sl) * 0, b + max(0, -sl) * z1
        c_ = min(x_ - sl * z_ for x_ in (a, b) for z_ in (z0, z1)); c1 = max(x_ - sl * z_ for x_ in (a, b) for z_ in (z0, z1))
        n_ = 0
        while c_ < c1:
            zz = np.linspace(z0, z1, int((z1 - z0) / .018) + 1)
            xx = c_ + sl * zz + .0011 * np.where(np.arange(len(zz)) % 2, 1, -1) + .0012 * np.sin(zz * 21 + n_ * 1.7)
            ok = (xx > a + .001) & (xx < b - .001)
            if ok.sum() > 2:
                g.tube([(x_, .0022 if sl > 0 else .0011, z_) for x_, z_ in zip(xx[ok], zz[ok])], .00085, wi, 5, caps=False)
            c_ += .062; n_ += 1
    for s_ in (-1, 1):
        g.box((w - .062, s_ * (t / 2 + .010), 1.02), (.070, .020, .135), br, bev=.004); g.lathe([(.017, 0), (.015, .007), (.0001, .009)], br, 16, T(w - .062, s_ * (t / 2 + .020), 1.045) @ Rx(90 * s_))
        g.box((w - .062, s_ * (t / 2 + .021), .985), (.004, .003, .018), M("trim_black"))
    for z in (.26, 1.08, h - .24):
        g.cyl((-.006, -.030, z - .06), (-.006, -.030, z + .06), .0095, br, 12); g.box((.011, -t / 2 - .002, z), (.022, .004, .11), br)
    return g.mesh(f"door_leaf_408_{round(w * 1000)}", 30)


def leaf_paint(name, coll, w):
    """The painted wood of the leaf only, both faces, a third of a millimetre proud of it: stiles, rails, fielded panel. Glass, wire, mouldings and brass are not touched."""
    h, t, st, d, G = DH - .06, .046, .125, M("door_green"), []
    z1 = h - .16
    parts = [(0, st, 0, h, t / 2), (w - st, w, 0, h, t / 2), (st, w - st, 0, .24, t * .485), (st, w - st, .92, 1.16, t * .485), (st, w - st, z1, h, t * .485), (st + .060, w - st - .060, .30, .86, .017)]
    for sg in (-1, 1):
        for x0, x1, za, zb, y in parts:
            x, z = np.linspace(x0 + .006, x1 - .006, max(6, int((x1 - x0) / .02))), np.linspace(za + .006, zb - .006, max(6, int((zb - za) / .02)))
            X, Z = np.meshgrid(x, z, indexing="ij")
            skip = np.zeros((len(x) - 1, len(z) - 1), bool)   # lock plate and hinge flaps are screwed to bare wood
            mx, mz = (x[1:] + x[:-1]) / 2, (z[1:] + z[:-1]) / 2
            skip |= (np.abs(mx[:, None] - (w - .062)) < .055) & (np.abs(mz[None] - 1.02) < .090)
            for q in (.26, 1.08, h - .24):
                skip |= (mx[:, None] < .030) & (np.abs(mz[None] - q) < .080)
            G.append((np.stack([X, np.full_like(X, sg * (y + .00033)), Z], -1), d, None, sg > 0, ~skip))
    return relief(name, coll, G, 1.8)


def doors(coll):
    """The green leaf on the interior-left jamb, opening by itself. Inside, the opening is wider than the leaf:
    modules/interior.py `partition` closes the difference and frames the door while the hall is narrow."""
    fr = Geo()
    f = M("rosewood")
    h, mid, span_, xj = DH - .02, (XL + XR) / 2, XL - XR, W.JAMB + .030
    x0 = W.JAMB + .003
    fr.box(((x0 + XL) / 2 + .004, PD + .045, HZ + h / 2), (XL - x0 + .008, .10, h), M("frame_green"), bev=.004); fr.box((x0 - .006, PD + .021, HZ + h / 2), (.046, .022, h), M("frame_green"), bev=.002)      # jamb and its stop bead
    fr.box((W.JAMB - W.LEAF / 2, PD + .021, HZ + h - .040), (W.LEAF, .022, .050), M("frame_green"), bev=.002)
    fr.box((mid, PD + .045, HZ + h - .015), (span_, .10, .05), M("frame_green"), bev=.004)
    fr.box((XR - .010, PD + .004, HZ + h / 2), (.024, .012, h), f, bev=.002)
    y = PD + .095
    for x in (XR - .055, xj + .068):                          # moulded architrave on the room side; each layer butts under the same layer of the head, so no two faces share a plane
        for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
            top = h + .056 - w_ / 2
            fr.box((x, y + t_ / 2, HZ + top / 2), (w_, t_, top), f, bev=.005)
    for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
        fr.box(((xj + .133 + XR - .12) / 2, y + t_ / 2, HZ + h + .055), (xj + .133 - XR + .12, t_, w_), f, bev=.005)
    fr.obj("HOME_doorframe", coll, HM)
    D = W.DOOR
    k0, k1, c0, c1 = D["open_start"], D["open_peak"], D["close_start"], D["close_end"]
    span = lambda p, q, t: round(p + (q - p) * t)
    root = bpy.data.objects.new("DOOR_main_hinge", None)
    root.matrix_world = HM @ T(W.JAMB, PD + .060, HZ + .016) @ Rz(180)
    coll.objects.link(root)
    o = bpy.data.objects.new("DOOR_main", leaf_mesh(W.LEAF))
    coll.objects.link(o)
    o.parent = root
    leaf_paint("DOOR_paint", coll, W.LEAF).parent = o
    a = lambda d: (0, 0, -math.radians(d))
    top = W.SWING
    key(o, "rotation_euler", [(1, a(0)), (k0, a(0)), (span(k0, k1, .35), a(.25 * top)), (span(k0, k1, .75), a(.86 * top)), (k1, a(top + 1.5)), (k1 + 16, a(top)), (c0, a(top)), (span(c0, c1, .5), a(.48 * top)), (c1, a(0)), (W.FRAMES, a(0))])


def storm_panel(coll):
    """Glazed green lining on the left cheek: the old outer leaf, folded back and screwed shut."""
    g = Geo()
    d, fr = M("door_green_b"), M("frame_green")
    w, h, t = PD + .035, DH - .03, .040                       # local: X along the cheek from the street edge, -Y into the porch
    st, z0, z1 = .055, 1.08, h - .12
    for x in (st / 2, w - st / 2):
        g.box((x, -t / 2, h / 2), (st, t, h), d, bev=.004)
    for z, k in ((0, .20), (.88, .20), (h - .12, .12)):
        g.box((w / 2, -t / 2, z + k / 2), (w - 2 * st + .004, t * .96, k), d, bev=.003)
    g.box((w / 2, -t * .35, .54), (w - 2 * st, .016, .70), d); g.box((w / 2, -t * .35 - .010, .54), (w - 2 * st - .07, .018, .58), d, bev=.008)
    g.box((w / 2, -t * .5, (z0 + z1) / 2), (w - 2 * st, .006, z1 - z0), M("door_glass"))
    g.box((w / 2, -t * .62, (z0 + z1) / 2), (.020, .022, z1 - z0), fr, bev=.004)
    for i in range(1, 5):
        g.box((w / 2, -t * .62, z0 + (z1 - z0) * i / 5), (w - 2 * st, .022, .020), fr, bev=.004)
    for za, zb in ((.20, .88), (z0, z1)):
        g.tube([(st, -t, za), (w - st, -t, za), (w - st, -t, zb), (st, -t, zb)], .0085, fr, 6, closed=True)
    for z in (.30, 1.05, h - .26):
        g.box((w - .016, -t - .002, z), (.030, .005, .10), M("brass"), bev=.001); g.cyl((w - .001, -t - .004, z - .05), (w - .001, -t - .004, z + .05), .007, M("brass"), 10)
    m = HM @ T(XL - .002, -.030, HZ + .012) @ Rz(90) @ S(1, -1, 1)
    g.obj("HOME_storm_panel", coll, m)


def build(coll):
    parts = Parts()
    frontage(coll, parts)
    doors(coll)
    storm_panel(coll)
