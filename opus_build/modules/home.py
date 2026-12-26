"""#408: living room, tiled hallway, peeling-green double door, porch, stone
steps and the celadon mosaic corner frontage under the Ming Wah neon.

Module space is the frontage frame: +X = viewer's right when looking at the
door from the street (-u), +Y = into the building (-v), Z up.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst, key
from core.kit import Parts, cable, sign, tenement
from core.mats import M
from core.props import prop

HM = frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))
HZ, DH, (XR, XL), PD = W.HALL_Z, W.DOOR_H, W.DOOR_X, W.PORCH      # XR, XL: right and left jamb seen from inside
WIN = W.WINDOWS[0]


def mailbox(w, h, seed):
    g = Geo()
    m = M("mail_brown")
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
        g.quad((-w * .2, 0, -h * .16), (w * .2, 0, -h * .16), (w * .2, 0, h * .16), (-w * .2, 0, h * .16), M("cardboard") if r.random() < .5 else M("food_white"), M=m2)
    return g.mesh(f"mailbox_{int(w * 100)}_{seed}", 30)


def digits(text, h, t, mat):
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
            g.tube(dense, h * .078, mat, 9)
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
    LOBES = ((.41, .68, .30, .23), (.76, .40, .34, .19), (.63, .56, .20, .20))

    def field(x, z):                                          # < 1 inside the blown area
        d = min(math.hypot((x - x0 - a) / rx, (z - z0 - b + .18) / rz) for a, b, rx, rz in LOBES)
        return d + .40 * nn(x, z, 6.5, 3.1) + .20 * nn(x, z, 19, 8.7) + .07 * nn(x, z, 60, 1.7)

    def lost(i, j):
        if min(i, j, nx - 1 - i, nz - 1 - j) < 1:
            return 0
        x, z = x0 + (i + .5) * TILE, z0 + (j + .5) * TILE
        f_, h = field(x, z), noise.cell(Vector((i * 1.7 + .3, j * 1.3 + .7, 5)))
        return 1 if f_ < .93 + .10 * h or (f_ < 1.42 and h > .93) else 2 if f_ < 1.10 and h > .35 else 0
    L = [[lost(i, j) for j in range(nz)] for i in range(nx)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * TILE, x0 + (i + 1) * TILE, z0 + j * TILE, z0 + (j + 1) * TILE
            if L[i][j] == 0:
                g.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), ms, ((a, c), (b, c), (b, d), (a, d)))
            elif L[i][j] == 2:                                # snapped tile: one corner holds on
                P = [(a, c), (b, c), (b, d), (a, d)]
                k = (i * 7 + j * 3) % 4
                Q = [P[k], tuple(np.array(P[k]) * .35 + np.array(P[(k + 1) % 4]) * .65), tuple(np.array(P[k]) * .55 + np.array(P[(k + 3) % 4]) * .45)]
                g.add([(q[0], 0, q[1]) for q in Q], [(0, 1, 2)], ms, [Q]); g.add([(q[0], y, q[1]) for q in (Q[1], Q[2]) for y in (0, .014)], [(0, 1, 3, 2)], ed)
            if L[i][j]:
                for di, dj, p, q in ((-1, 0, (a, c), (a, d)), (1, 0, (b, d), (b, c)), (0, -1, (b, c), (a, c)), (0, 1, (a, d), (b, d))):
                    if L[i + di][j + dj] == 0:                # broken tile edge
                        g.quad((p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], .009, q[1]), (p[0], .009, p[1]), ed)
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
            smear = min(1, max(0, (nn(x, z, 11, 13) - .10) / .16))      # cement still clinging to the bricks
            y_b = .030 - .0065 * brick - .004 * (idn - .5) + .0014 * nn(x, z, 55, 5) * (1 + brick)
            y_r = .0095 + .0035 * nn(x, z, 26, 8) + .0014 * nn(x, z, 90, 9)
            t = min(1, max(0, (.90 + .16 * nn(x, z, 24, 21) - F[i, j]) / .13))      # ragged render line
            t = t * t * (3 - 2 * t) * (1 - .55 * smear)
            Y[i, j], B[i, j] = y_r * (1 - t) + y_b * t, brick * (t > .62)
    P = np.stack([np.repeat(np.array(X)[:, None], mz + 1, 1), Y, np.repeat(np.array(Z)[None], mx + 1, 0)], 2)
    uv = [[(x, z) for z in Z] for x in X]
    need = F[:-1, :-1] < 1.75
    mk = (B[:-1, :-1] + B[1:, 1:] + B[1:, :-1] + B[:-1, 1:]) > 2.4
    g.grid(P, bk, uv=uv, mask=need & mk, flip=True, smooth=False); g.grid(P, ed, uv=uv, mask=need & ~mk, flip=True, smooth=False)


def frontage(coll, parts):
    x0, x1 = -W.CORNER_U, 7.7
    H0 = 3.9
    g = Geo()
    hole_d = (XR - x0, 0, XL - x0, HZ + DH)
    holes_w = [tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(q)) for q in W.WINDOWS]
    ms = M("mosaic")
    hole_s = tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(SPALL))
    g.rect_wall(x1 - x0, H0, [hole_d, *holes_w, hole_s], ms, T(x0, 0, 0))
    spall_panel(g)
    # porch reveal: mosaic both cheeks, rendered soffit
    p5 = .02
    g.quad((XR, -p5, 0), (XR, PD, 0), (XR, PD, HZ + DH), (XR, -p5, HZ + DH), ms)
    g.quad((XL, PD, 0), (XL, 0, 0), (XL, 0, HZ + DH), (XL, PD, HZ + DH), ms)
    g.quad((XR, 0, HZ + DH), (XR, PD, HZ + DH), (XL, PD, HZ + DH), (XL, 0, HZ + DH), M("render_a"))
    for x in (XR - .10, XL + .10):                           # proud piers either side
        g.box((x, -p5 / 2 + .001, (HZ + DH) / 2), (.199, p5, HZ + DH), ms)
    # cement edges round the opening
    for x in (XR - .010, XL + .010):
        g.box((x, -p5 - .004, (HZ + DH) / 2 + .02), (.026, .02, HZ + DH + .04), M("render_a"), bev=.004)
    g.box(((XL + XR) / 2, -.018, HZ + DH + .04), (XL - XR + .16, .05, .09), M("render_a"), bev=.006)
    # windows: stone cill, steel frame, dark timber venetian blind part-raised
    for (a, z0, b, z1), drop in zip(W.WINDOWS, (.27, .58)):
        for q in (((a, 0, z0), (b, 0, z0), (b, .16, z0), (a, .16, z0)), ((a, .16, z1), (b, .16, z1), (b, 0, z1), (a, 0, z1)), ((a, .16, z0), (a, .16, z1), (a, 0, z1), (a, 0, z0)), ((b, 0, z0), (b, 0, z1), (b, .16, z1), (b, .16, z0))):
            g.quad(*q, M("render_a"))
        g.box(((a + b) / 2, -.03, z0 - .04), (b - a + .16, .18, .08), M("step_stone"), bev=.01)
        al = M("window_frame")
        for x in (a, (a + b) / 2, b):
            g.box((min(b - .025, max(a + .025, x)), .08, (z0 + z1) / 2), (.05, .06, z1 - z0), al, bev=.004)
        for z in (z0 + .025, z1 - .025):
            g.box(((a + b) / 2, .08, z), (b - a, .06, .05), al, bev=.004)
        g.quad((a, .085, z0), (b, .085, z0), (b, .085, z1), (a, .085, z1), M("win_rain"))
        for i in range(int((z1 - z0) / .038 * drop)):           # raised blind
            z = z1 - .06 - i * .038
            g.box(((a + b) / 2, .155, z), (b - a - .06, .050, .0042), M("rosewood"), T(0, .155, z) @ Rx(-32) @ T(0, -.155, -z))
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
    # stone steps
    g = Geo()
    st = M("step_stone")
    xa, xb = -W.STEPS[1], -W.STEPS[0]
    for i in range(3):
        z = HZ * (3 - i) / 3
        d = .30 * (i + 1)
        g.box(((xa + xb) / 2, -d / 2 + .02, z / 2 - .004), (xb - xa + .02 * i, d + .04, z), st, bev=.012)
        g.box(((xa + xb) / 2, -d + .010, z - .018), (xb - xa + .02 * i + .012, .05, .036), st, bev=.012)
    g.box(((XL + XR) / 2, PD / 2, HZ - .06), (XL - XR, PD + .1, .12), st, bev=.004)
    g.obj("HOME_steps", coll, HM)
    # tube handrails
    g = Geo()
    rb = M("rail_black")
    for x in (xa + .075, xb - .075):
        p = [(x, .0, 1.34), (x, -.10, 1.34), (x, -.20, 1.32), (x, -.82, 1.02), (x, -.90, .97), (x, -.93, .90), (x, -.93, 0)]
        g.tube(p, .021, rb, 12)
        g.cyl((x, -.22, 1.31), (x, -.22, HZ), .014, rb, 10); g.cyl((x, -.56, 1.145), (x, -.56, .13), .014, rb, 10)
        g.lathe([(.05, 0), (.045, .012), (.02, .018)], rb, 16, T(x, -.93, 0))
    g.obj("HOME_handrails", coll, HM)
    # downpipes, conduits
    g = Geo()
    pc, pr = M("pipe_cream"), M("steel_rust")
    for x, rr, top in ((1.40, .058, 9), (1.60, .034, 9), (-2.225, .055, 9)):
        g.cyl((x, -.10, 0), (x, -.10, top), rr, pc, 18)
        for z in (.35, 1.55, 2.55, 3.7, 5.0):
            g.cyl((x, -.10, z), (x, -.10, z + .13), rr * 1.26, pc, 18); g.cyl((x, -.10, z + .13), (x, -.10, z + .15), rr * 1.36, pr, 18)
            g.box((x, -.04, z + .06), (rr * 3.2, .012, .05), pr)
        for z in (.36, 1.6):
            g.lathe([(rr * 1.01, 0), (rr * 1.02, .22), (rr, .23)], pr, 18, T(x, -.10, z - .25))
    g.tube([(1.60, -.10, 3.10), (2.0, -.10, 3.10), (3.6, -.10, 3.12), (6, -.10, 3.12)], .022, pc, 10)
    g.tube([(1.40, -.10, 3.42), (3.4, -.10, 3.45), (6, -.10, 3.45)], .034, pc, 12)
    for z, s in ((3.3, .3), (2.95, .22), (3.6, .4)):
        cable(g, (-2.2, -.05, z), (-.2, -.04, z + .1), s * .3); cable(g, (-.2, -.04, z + .1), (1.0, -.05, z), s * .4)
    g.obj("HOME_pipes", coll, HM, crease=35)
    inst(parts.ac(True), "HOME_ac", coll, HM @ T(2.86, -.02, 2.98))
    # number, lamp, porch furniture
    digits("408", .165, .016, M("brass_dull")).obj("HOME_no408_facade", coll, HM @ T(-1.92, 0, 1.98) @ S(1.0))
    g = Geo()                                                 # balcony batten that carries L_balcony
    b0, b1 = HM.inverted() @ Vector((-1.85, 1.54, 5.38)), HM.inverted() @ Vector((-.25, 1.70, 5.38))
    g.tube([b0, b1], .045, M("plaster_white"), 8)
    for q in (b0.lerp(b1, .2), b0.lerp(b1, .8)):
        g.cyl(q, (q.x, 0, q.z + .1), .012, M("steel_dark"), 6)
    g.obj("HOME_balcony_batten", coll, HM)
    gooseneck().obj("HOME_gooseneck", coll, HM @ T(-1.93, 0, 2.34) @ S(1.35))
    R = HM @ T(XR, 0, 0) @ Rz(90)                            # plane of the 408-side cheek: local -Y = into the porch
    g = Geo()
    g.box((.150, -.005, 2.100), (.150, .010, .080), M("mail_brown"), bev=.003)
    g.obj("HOME_no408_plate", coll, R)
    digits("408", .046, .013, M("brass_dull")).obj("HOME_no408_porch", coll, R @ T(.150, 0, 2.100) @ S(1.15))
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
    d, fr, br = M("door_green"), M("frame_green"), M("brass")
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
    g.box(((a + b) / 2, 0, (z0 + z1) / 2), (b - a, .007, z1 - z0), M("door_glass"))
    for s_ in (-1, 1):
        g.box((w - .062, s_ * (t / 2 + .010), 1.02), (.070, .020, .135), br, bev=.004); g.lathe([(.017, 0), (.015, .007), (.0001, .009)], br, 16, T(w - .062, s_ * (t / 2 + .020), 1.045) @ Rx(90 * s_))
        g.box((w - .062, s_ * (t / 2 + .021), .985), (.004, .003, .018), M("trim_black"))
    for z in (.26, 1.08, h - .24):
        g.cyl((-.006, -.030, z - .06), (-.006, -.030, z + .06), .0095, br, 12); g.box((.035, -t / 2 - .002, z), (.07, .004, .11), br)
    return g.mesh(f"door_leaf_408_{round(w * 1000)}", 30)


def screen_panel(name, u0, lead):
    """One papered leaf of the sliding screen, rosewood framed: wainscot below, blossom paper above, so shut it
    reads as the wall beside the door. Local X 0..SLIDE, room side +Y, 28 mm thick."""
    g = Geo()
    w, h, t = W.SLIDE, DH - .06, .028
    rw, rl = M("rosewood"), .90
    g.box((w / 2, 0, h / 2), (w, t - .010, h), rw)
    g.quad((w - .022, t / 2 - .004, rl), (.022, t / 2 - .004, rl), (.022, t / 2 - .004, h - .03), (w - .022, t / 2 - .004, h - .03), M("wallpaper"), ((u0, rl), (u0 + w - .044, rl), (u0 + w - .044, h - .03), (u0, h - .03)))
    for x in (.013, w - .013):
        g.box((x, 0, h / 2), (.026, t, h), rw, bev=.003)
    for z, k in ((h - .02, .04), (rl, .055), (.075, .15)):
        g.box((w / 2, 0, z), (w - .052, t, k), rw, bev=.003)
    g.box((w / 2, t / 2 - .006, .50), (w - .10, .010, .60), M("rosewood_red"), bev=.004)
    g.tube([(.10, t / 2 - .001, .24), (w - .10, t / 2 - .001, .24), (w - .10, t / 2 - .001, .76), (.10, t / 2 - .001, .76)], .007, M("rosewood_red"), 6, closed=True)
    g.box((w / 2, 0, -.004), (w - .004, .016, .010), M("bag_black"))      # brush seal: no street light under the panel
    if lead:                                                  # the leading leaf carries the door's right-hand casing
        g.box((w - .050, t / 2 + .006, h / 2), (.100, .016, h), rw, bev=.004); g.box((w - .050, t / 2 + .009, h / 2), (.060, .017, h), rw, bev=.004)
    return g.mesh(name, 30)


def doors(coll):
    """The green leaf on the interior-left jamb and the sliding screen beside it, all moving by themselves."""
    fr = Geo()
    f = M("rosewood")
    h, mid, span_ = DH - .02, (XL + XR) / 2, XL - XR
    fr.box((XL - .012, PD + .045, HZ + h / 2), (.045, .10, h), M("frame_green"), bev=.004)
    fr.box((mid, PD + .045, HZ + h - .015), (span_, .10, .05), M("frame_green"), bev=.004)
    fr.box((XR - .010, PD + .004, HZ + h / 2), (.024, .012, h), f, bev=.002)      # lip of the pocket
    y = PD + .095
    for x in (XR - .055, XL + .055):                          # moulded architrave on the room side
        for o_, w_, t_ in ((0, .13, .022), (0, .09, .034), (0, .03, .044)):
            fr.box((x, y + t_ / 2, HZ + h / 2 + .03), (w_, t_, h + .06), f, bev=.005)
    for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
        fr.box((mid, y + t_ / 2, HZ + h + .055), (span_ + .24, t_, w_), f, bev=.005)
    fr.obj("HOME_doorframe", coll, HM)
    D = W.DOOR
    k0, k1, c0, c1 = D["open_start"], D["open_peak"], D["close_start"], D["close_end"]
    span = lambda p, q, t: round(p + (q - p) * t)
    root = bpy.data.objects.new("DOOR_main_hinge", None)
    root.matrix_world = HM @ T(XL - .032, PD + .060, HZ + .016) @ Rz(180)
    coll.objects.link(root)
    o = bpy.data.objects.new("DOOR_main", leaf_mesh(W.LEAF))
    coll.objects.link(o)
    o.parent = root
    a = lambda d: (0, 0, -math.radians(d))
    top = W.SWING
    key(o, "rotation_euler", [(1, a(0)), (k0, a(0)), (span(k0, k1, .35), a(.25 * top)), (span(k0, k1, .75), a(.86 * top)), (k1, a(top + 1.5)), (k1 + 16, a(top)), (c0, a(top)), (span(c0, c1, .5), a(.48 * top)), (c1, a(0)), (W.FRAMES, a(0))])
    edge = XL - .032 - W.LEAF - .006                          # where the shut leaf ends and the screen begins
    for nm, x0, y, go, lead, u0 in (("a", edge - W.SLIDE, PD + .056, XR - .02 - edge, True, .30), ("b", edge - 2 * W.SLIDE + .035, PD + .024, XR - .02 - (edge - W.SLIDE + .035), False, 1.02)):
        o = bpy.data.objects.new(f"DOOR_slide_{nm}", screen_panel(f"door_slide_{nm}", u0, lead))
        root = bpy.data.objects.new(f"DOOR_slide_{nm}_track", None)
        root.matrix_world = HM @ T(x0, y, HZ + .010)
        coll.objects.link(root); coll.objects.link(o)
        o.parent = root
        key(o, "location", [(1, (0, 0, 0)), (k0 - 2, (0, 0, 0)), (span(k0, k1, .5), (.55 * go, 0, 0)), (k1, (go, 0, 0)), (c0 + 4, (go, 0, 0)), (span(c0, c1, .55), (.5 * go, 0, 0)), (c1 + 4, (0, 0, 0)), (W.FRAMES, (0, 0, 0))])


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
