"""#408: living room, tiled hallway, peeling-green double door, porch, stone
steps and the celadon mosaic corner frontage under the Ming Wah neon.

Module space is the frontage frame: +X = viewer's right when looking at the
door from the street (-u), +Y = into the building (-v), Z up.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import paths, world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst, key
from core.kit import Parts, cable, sign, tenement
from core.mats import M

HM = frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))
HZ, DH, DW, PD = W.HALL_Z, W.DOOR_H, W.DOOR_W / 2, W.PORCH
SK = Matrix(((1, -W.HALL_SKEW, 0, W.HALL_SKEW * (W.PORCH + .09)), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
WIN = (1.42, 1.32, 3.00, 2.74)


def leaf(w, h, glazed, lock_side=1):
    """Timber door leaf, hinge edge at x=0, face -Y outward."""
    g = Geo()
    d, fr = M("door_green"), M("frame_green")
    t = .045
    st = .095 if w > .5 else .070
    for x in (st / 2, w - st / 2):
        g.box((x, 0, h / 2), (st, t, h), d, bev=.004)
    rails = [(0, .20), (.86, .14), (1.22, .05), (h - .13, .13)]
    for z, k in rails:
        g.box((w / 2, 0, z + k / 2), (w - 2 * st + .004, t * .96, k), d, bev=.003)
    x0, x1 = st, w - st
    for z0, z1 in ((.20, .86), (1.0, 1.22)):                 # raised-and-fielded panels
        g.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, .016, z1 - z0), d)
        g.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0 - .07, .034, z1 - z0 - .07), d, bev=.009)
        for zz in (z0, z1):
            g.box(((x0 + x1) / 2, 0, zz), (x1 - x0, t * 1.1, .016), fr, bev=.004)
    z0, z1 = 1.27, h - .13
    if glazed:
        g.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, .006, z1 - z0), M("win_wire"))
        for i in range(int((x1 - x0) / .022) + 1):           # georgian wire
            g.cyl((x0 + i * .022, .0, z0), (x0 + i * .022, .0, z1), .0006, M("alu"), 3, caps=False)
        for i in range(int((z1 - z0) / .022) + 1):
            g.cyl((x0, .0, z0 + i * .022), (x1, .0, z0 + i * .022), .0006, M("alu"), 3, caps=False)
        nb, nh = (3, 4) if w > .5 else (2, 5)
        for i in range(nb + 1):
            g.box((x0 + (x1 - x0) * i / nb, 0, (z0 + z1) / 2), (.018, t * .9, z1 - z0), d, bev=.003)
        for i in range(nh + 1):
            g.box(((x0 + x1) / 2, 0, z0 + (z1 - z0) * i / nh), (x1 - x0, t * .9, .018), d, bev=.003)
    br = M("brass")
    xl = w - st * .5
    for s in (-1, 1):                                        # rim lock and escutcheon; no lever or knob
        g.box((xl, s * (t / 2 + .012), 1.06), (.062, .026, .15), M("mail_brown"), bev=.005)
        g.lathe([(.013, 0), (.012, .006), (.0001, .007)], br, 14, T(xl, s * (t / 2 + .025), 1.085) @ Rx(90 * s))
        g.box((xl, s * (t / 2 + .026), 1.035), (.004, .003, .018), M("trim_black"))
        g.box((w / 2, s * (t / 2 + .001), .10), (w - .03, .003, .17), M("mail_brown"))
    for z in (.28, 1.10, h - .28):
        g.cyl((-.004, -.026, z - .055), (-.004, -.026, z + .055), .0085, br, 10)
    return g.mesh(f"door_leaf_{int(w * 100)}", 30)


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


def lantern():
    """Caged bulkhead porch lantern; backplate at y=0, projects -Y."""
    g = Geo()
    m = M("steel_dark")
    g.lathe([(.070, 0), (.072, .018), (.055, .030)], m, 28, Rx(90))
    g.lathe([(.040, .165), (.052, .155), (.055, .10), (.052, .04), (.045, .025)], M("lantern"), 24, T(0, 0, 0) @ Rx(90))
    g.lathe([(.0001, .168), (.040, .165)], M("lantern"), 24, Rx(90))
    for z in (.045, .10, .15):
        g.tube([(.060 * math.cos(a), -z, .060 * math.sin(a)) for a in np.linspace(0, 6.283, 28, endpoint=False)], .0036, m, 6, closed=True)
    for i in range(6):
        a = i * math.pi / 3
        g.tube([(.060 * math.cos(a), -.02, .060 * math.sin(a)), (.060 * math.cos(a), -.150, .060 * math.sin(a)), (.045 * math.cos(a), -.176, .045 * math.sin(a)), (0, -.183, 0)], .0036, m, 6)
    return g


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
SPALL = (1.17, .18, 2.475, 1.215)                             # on the 22.5 mm tile grid


def spall_panel(g):
    """Facade patch where the mosaic has blown: tiles are kept or lost one by one,
    broken render shows its thickness, and real bricks sit 24 mm behind."""
    from mathutils import noise
    x0, z0, x1, z1 = SPALL
    nx, nz = round((x1 - x0) / TILE), round((z1 - z0) / TILE)
    ms, ed, bk = M("mosaic"), M("spall_edge"), M("brick_solid")
    def lost(i, j):
        if min(i, j, nx - 1 - i, nz - 1 - j) < 1:
            return False
        x, z = x0 + (i + .5) * TILE, z0 + (j + .5) * TILE
        d = min(math.hypot((x - a) / rx, (z - b) / rz) for a, b, rx, rz in ((1.58, .86, .30, .23), (1.93, .58, .34, .19), (1.80, .74, .20, .20)))
        return d + .42 * noise.noise(Vector((x * 6.5, z * 6.5, 3.1))) + .20 * noise.noise(Vector((x * 21, z * 21, 8.7))) < .93
    L = [[lost(i, j) for j in range(nz)] for i in range(nx)]
    dp = .024
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * TILE, x0 + (i + 1) * TILE, z0 + j * TILE, z0 + (j + 1) * TILE
            if not L[i][j]:
                g.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), ms, ((a, c), (b, c), (b, d), (a, d)))
                continue
            for di, dj, p, q in ((-1, 0, (a, c), (a, d)), (1, 0, (b, d), (b, c)), (0, -1, (b, c), (a, c)), (0, 1, (a, d), (b, d))):
                if not L[i + di][j + dj]:                     # broken render edge, slightly undercut
                    g.quad((p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], dp + .012, q[1]), (p[0], dp + .012, p[1]), ed)
    r = random.Random(12)
    g.quad((x0, dp + .010, z0), (x1, dp + .010, z0), (x1, dp + .010, z1), (x0, dp + .010, z1), ed, ((x0, z0), (x1, z0), (x1, z1), (x0, z1)))
    for row in range(int((z1 - z0) / .072) + 1):
        z = z0 + .036 + row * .072
        x = x0 + .1 - (.1075 if row % 2 else 0)
        while x < x1:
            a, b = max(x, x0), min(x + .205, x1)
            if b - a > .02 and z + .031 < z1:
                g.box(((a + b) / 2, dp + .030 + r.uniform(-.004, .005), z), (b - a, .055, .062), bk, bev=.006)
            x += .215


def frontage(coll, parts):
    x0, x1 = -W.CORNER_U, 6.0
    H0 = 3.9
    g = Geo()
    hole_d = (-DW - x0, 0, DW - x0, HZ + DH)
    hole_w = tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(WIN))
    ms = M("mosaic")
    hole_s = tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(SPALL))
    g.rect_wall(x1 - x0, H0, [hole_d, hole_w, hole_s], ms, T(x0, 0, 0))
    spall_panel(g)
    # porch reveal: mosaic both cheeks, rendered soffit
    p5 = .02
    g.quad((-DW, -p5, 0), (-DW, PD, 0), (-DW, PD, HZ + DH), (-DW, -p5, HZ + DH), ms)
    g.quad((DW, PD, 0), (DW, 0, 0), (DW, 0, HZ + DH), (DW, PD, HZ + DH), ms)
    g.quad((-DW, 0, HZ + DH), (-DW, PD, HZ + DH), (DW, PD, HZ + DH), (DW, 0, HZ + DH), M("render_a"))
    g.box((-DW - .14, -p5 / 2 + .001, (HZ + DH) / 2), (.279, p5, HZ + DH), ms)      # proud pier on the 408 side
    # cement edges round the opening
    for x in (-DW - .010, DW + .035):
        g.box((x, -p5 - .004 if x < 0 else -.012, (HZ + DH) / 2 + .02), (.022 if x < 0 else .07, .02, HZ + DH + .04), M("render_a"), bev=.004)
    g.box((0, -.018, HZ + DH + .04), (2 * DW + .16, .05, .09), M("render_a"), bev=.006)
    # window: stone cill, aluminium frame, venetian blind
    a, z0, b, z1 = WIN
    for q in (((a, 0, z0), (b, 0, z0), (b, .16, z0), (a, .16, z0)), ((a, .16, z1), (b, .16, z1), (b, 0, z1), (a, 0, z1)), ((a, .16, z0), (a, .16, z1), (a, 0, z1), (a, 0, z0)), ((b, 0, z0), (b, 0, z1), (b, .16, z1), (b, .16, z0))):
        g.quad(*q, M("render_a"))
    g.box(((a + b) / 2, -.03, z0 - .04), (b - a + .16, .18, .08), M("step_stone"), bev=.01)
    al = M("window_frame")
    for x in (a, (a + b) / 2, b):
        g.box((min(b - .025, max(a + .025, x)), .08, (z0 + z1) / 2), (.05, .06, z1 - z0), al, bev=.004)
    for z in (z0 + .025, z1 - .025):
        g.box(((a + b) / 2, .08, z), (b - a, .06, .05), al, bev=.004)
    g.quad((a, .085, z0), (b, .085, z0), (b, .085, z1), (a, .085, z1), M("win_clear"))
    for i in range(17):                                      # raised blind
        z = z1 - .06 - i * .036
        g.box(((a + b) / 2, .155, z), (b - a - .06, .034, .0022), M("wood_dark"), T(0, .155, z) @ Rx(-32) @ T(0, -.155, -z))
    for x in (a + .25, (a + b) / 2, b - .25):
        g.cyl((x, .155, z1 - .05), (x, .155, z1 - .68), .0012, M("food_white"), 4)
    g.obj("HOME_frontage", coll, HM)
    # corner return and upper floors
    tenement("HOME_up", coll, parts, HM @ T(x0, 0, 0), x1 - x0, 6, M("mosaic_plain"), 5, H0, 3.05, .3, 1.95, True)
    # stone steps
    g = Geo()
    st = M("step_stone")
    xa, xb = -1.18, .86
    for i in range(3):
        z = HZ * (3 - i) / 3
        d = .30 * (i + 1)
        g.box(((xa + xb) / 2, -d / 2 + .02, z / 2 - .004), (xb - xa + .02 * i, d + .04, z), st, bev=.012)
        g.box(((xa + xb) / 2, -d + .010, z - .018), (xb - xa + .02 * i + .012, .05, .036), st, bev=.012)
    g.box((0, PD / 2, HZ - .06), (2 * DW, PD + .1, .12), st, bev=.004)
    g.obj("HOME_steps", coll, HM)
    # tube handrails
    g = Geo()
    rb = M("rail_black")
    for x in (-1.08, .76):
        p = [(x, .0, 1.34), (x, -.10, 1.34), (x, -.20, 1.32), (x, -.82, 1.02), (x, -.90, .97), (x, -.93, .90), (x, -.93, 0)]
        g.tube(p, .021, rb, 12)
        g.cyl((x, -.22, 1.31), (x, -.22, HZ), .014, rb, 10); g.cyl((x, -.56, 1.145), (x, -.56, .13), .014, rb, 10)
        g.lathe([(.05, 0), (.045, .012), (.02, .018)], rb, 16, T(x, -.93, 0))
    g.obj("HOME_handrails", coll, HM)
    # downpipes, conduits
    g = Geo()
    pc, pr = M("pipe_cream"), M("steel_rust")
    for x, rr, top in ((1.03, .058, 9), (1.24, .034, 9), (-2.12, .062, 9)):
        g.cyl((x, -.10, 0), (x, -.10, top), rr, pc, 18)
        for z in (.35, 1.55, 2.55, 3.7, 5.0):
            g.cyl((x, -.10, z), (x, -.10, z + .13), rr * 1.26, pc, 18); g.cyl((x, -.10, z + .13), (x, -.10, z + .15), rr * 1.36, pr, 18)
            g.box((x, -.04, z + .06), (rr * 3.2, .012, .05), pr)
        for z in (.36, 1.6):
            g.lathe([(rr * 1.01, 0), (rr * 1.02, .22), (rr, .23)], pr, 18, T(x, -.10, z - .25))
    g.tube([(1.24, -.10, 3.10), (1.6, -.10, 3.10), (3.6, -.10, 3.12), (6, -.10, 3.12)], .022, pc, 10)
    g.tube([(1.03, -.10, 3.42), (3.4, -.10, 3.45), (6, -.10, 3.45)], .034, pc, 12)
    for z, s in ((3.3, .3), (2.95, .22), (3.6, .4)):
        cable(g, (-2.2, -.05, z), (-.2, -.04, z + .1), s * .3); cable(g, (-.2, -.04, z + .1), (1.0, -.05, z), s * .4)
    g.obj("HOME_pipes", coll, HM, crease=35)
    inst(parts.ac(True), "HOME_ac", coll, HM @ T(2.62, -.02, 2.98))
    # number, lamp, porch furniture
    digits("408", .165, .016, M("brass")).obj("HOME_no408_facade", coll, HM @ T(-1.08, 0, 1.98) @ S(1.1))
    g = Geo()                                                 # balcony batten that carries L_balcony
    b0, b1 = HM.inverted() @ Vector((-1.85, 1.54, 5.38)), HM.inverted() @ Vector((-.25, 1.70, 5.38))
    g.tube([b0, b1], .045, M("plaster_white"), 8)
    for q in (b0.lerp(b1, .2), b0.lerp(b1, .8)):
        g.cyl(q, (q.x, 0, q.z + .1), .012, M("steel_dark"), 6)
    g.obj("HOME_balcony_batten", coll, HM)
    gooseneck().obj("HOME_gooseneck", coll, HM @ T(-1.12, 0, 2.34) @ S(1.35))
    R = HM @ T(-DW, 0, 0) @ Rz(90)                            # plane of the 408-side cheek: local -Y = into the porch
    g = Geo()
    g.box((.055, -.005, 2.150), (.125, .010, .075), M("mail_brown"), bev=.003)
    g.obj("HOME_no408_plate", coll, R)
    digits("408", .046, .013, M("brass")).obj("HOME_no408_porch", coll, R @ T(.055, 0, 2.150))
    lantern().obj("HOME_lantern", coll, R @ T(.055, 0, 2.325) @ S(.62))
    for i, x in enumerate((.004, .115, .226)):
        for j, z in enumerate((1.955, 1.765, 1.575, 1.385)):
            inst(parts.get(("mb", i * 4 + j), mailbox, .108, .182, i * 4 + j), "HOME_mailbox", coll, R @ T(x + .012, 0, z) @ S(1, .40, 1))
    # Ming Wah neon on its raking bracket
    sg = sign("mingwah", .22)
    c = Vector((-.42, -.92, 3.10))
    k = .50
    n = Vector((math.sin(math.radians(30)), -math.cos(math.radians(30)), 0))
    x = Vector((0, 0, 1)).cross(n)
    m = frame(c, x, Vector((0, 0, 1)), n)
    sg.obj("SIGN_mingwah", coll, HM @ m @ S(k), crease=35)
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
    g.obj("HOME_sign_bracket", coll, HM)


def doors(coll):
    fr = Geo()
    f = M("frame_green")
    h = DH - .02
    for x in (-DW + .015, DW - .015):
        fr.box((x, PD + .045, HZ + h / 2), (.05, .10, h), f, bev=.004)
    fr.box((0, PD + .045, HZ + h - .02), (2 * DW, .10, .06), f, bev=.004)
    fr.obj("HOME_doorframe", coll, HM)
    for nm, w, x, rot, amt in (("DOOR_main", W.LEAF_MAIN, -DW + .02, 0, 104), ("DOOR_side", W.LEAF_SIDE, DW - .02, 180, 87)):
        root = bpy.data.objects.new(nm + "_hinge", None)
        root.matrix_world = HM @ T(x, PD, HZ + .012)
        coll.objects.link(root)
        o = bpy.data.objects.new(nm, leaf(w, h - .04, True))
        coll.objects.link(o)
        o.parent = root
        a = lambda d: (0, 0, math.radians(rot + d))
        # the wind and the spring hinge do the work: nobody touches it
        seq = [(1, a(0)), (286, a(0)), (318, a(amt * .30)), (352, a(amt * .92)), (376, a(amt * 1.03)), (400, a(amt))]
        if nm == "DOOR_side":                                 # double-acting: rebounds through to the inside
            amt = -97
            seq += [(470, a(88)), (560, a(amt)), (600, a(amt))]
        else:
            seq += [(520, a(amt)), (640, a(95))]; amt = 95
        key(o, "rotation_euler", seq + [(1500, a(amt)), (1570, a(amt * .55)), (1622, a(0)), (1800, a(0))])


def hallway(coll, parts):
    g = Geo(); g.M = SK                                       # shear is baked into the mesh, never the object
    hw, L, H = W.HALL_HW, W.HALL_L, 2.62
    y0 = PD + .09
    wl = M("hall_wall")
    rd = (3.12, 4.08)                                         # opening to the flat, on +X side
    g.quad((-hw, y0 - .1, HZ), (hw, y0 - .1, HZ), (hw, y0 + L, HZ), (-hw, y0 + L, HZ), M("hall_floor"))
    g.quad((-hw, y0, HZ + H), (-hw, y0 + L, HZ + H), (hw, y0 + L, HZ + H), (hw, y0, HZ + H), M("ceiling"))
    g.quad((-hw, y0, HZ), (-hw, y0 + L, HZ), (-hw, y0 + L, HZ + H), (-hw, y0, HZ + H), wl)
    for a, b, z0, z1 in ((y0, rd[0], 0, H), (rd[1], y0 + L, 0, H), (rd[0], rd[1], 2.08, H)):
        g.quad((hw, b, HZ + z0), (hw, a, HZ + z0), (hw, a, HZ + z1), (hw, b, HZ + z1), wl)
    g.quad((-hw, y0 + L, HZ), (hw, y0 + L, HZ), (hw, y0 + L, HZ + H), (-hw, y0 + L, HZ + H), wl)
    for x0, x1 in ((-hw, -DW), (DW, hw)):                    # inside of the front wall
        g.quad((x1, y0, HZ), (x0, y0, HZ), (x0, y0, HZ + H), (x1, y0, HZ + H), wl)
    g.quad((DW, y0, HZ + DH - .02), (-DW, y0, HZ + DH - .02), (-DW, y0, HZ + H), (DW, y0, HZ + H), wl)
    dk = M("wood_dark")
    for s in (-1, 1):                                        # skirting + dado
        segs = [(y0, y0 + L)] if s < 0 else [(y0, rd[0]), (rd[1], y0 + L)]
        for a, b in segs:
            g.box((s * (hw - .009), (a + b) / 2, HZ + .06), (.018, b - a, .12), dk, bev=.004); g.box((s * (hw - .008), (a + b) / 2, HZ + 1.02), (.016, b - a, .030), dk, bev=.004)
    for y in (2.27, 5.95, 9.55):                             # ceiling battens, conduit
        g.box((0, y, HZ + H - .035), (.13, 1.15, .05), M("plaster_white"), bev=.008); g.box((0, y, HZ + H - .070), (.045, 1.05, .035), M("tube_warm"), bev=.01)
    for x, r in ((-hw + .09, .026), (-hw + .16, .016), (hw - .10, .020)):
        g.cyl((x, y0, HZ + H - .08), (x, y0 + L, HZ + H - .08), r, M("pipe_cream"), 10)
    for y, s in ((2.6, -1), (4.9, -1), (6.9, -1), (9.3, -1), (8.0, 1), (10.4, 1)):              # neighbours' doors
        g.box((s * (hw - .012), y, HZ + 1.02), (.05, .92, 2.06), M("frame_green"), bev=.006); g.box((s * (hw - .022), y, HZ + 1.0), (.05, .78, 1.96), M("door_green"), bev=.006)
        for i in range(9):
            g.cyl((s * (hw - .055), y - .34 + i * .085, HZ + .1), (s * (hw - .055), y - .34 + i * .085, HZ + 1.92), .0065, M("steel_dark"), 6)
    g.box((-hw + .006, 1.55, HZ + 1.55), (.006, .20, .28), M("taxi_red"), bev=.001)
    g.box((-.05, y0 + .42, HZ + .008), (.98, .62, .014), M("wood_dark"), bev=.004)
    # end of the passage: half-glazed back door, transom, meter cupboard
    ye = y0 + L
    g.box((-.12, ye - .02, HZ + 1.05), (1.02, .06, 2.12), M("frame_green"), bev=.006); g.box((-.12, ye - .05, HZ + 1.02), (.86, .05, 2.02), M("door_green"), bev=.006)
    g.box((-.12, ye - .078, HZ + 1.45), (.58, .012, .74), M("win_dim")); g.box((-.12, ye - .085, HZ + 1.45), (.03, .02, .76), M("door_green"))
    g.box((-.12, ye - .03, HZ + 2.30), (.92, .04, .26), M("win_dim")); g.box((.60, ye - .09, HZ + 1.55), (.34, .18, .52), M("metal_box"), bev=.01)
    for y, s, w, h_ in ((4.52, 1, .26, .36), (7.05, 1, .20, .30), (5.9, -1, .24, .34)):       # lai see red papers and a framed notice
        g.box((s * (hw - .006), y, HZ + 1.62), (.008, w, h_), M("taxi_red" if s > 0 else "food_white"), bev=.001)
    # timber lining of the flat doorway
    for y in rd:
        g.box((hw + .06, y, HZ + 1.04), (.16, .05, 2.08), dk, bev=.004)
    g.box((hw + .06, sum(rd) / 2, HZ + 2.09), (.16, 1.0, .05), dk, bev=.004)
    g.obj("HALL", coll, HM)
    # lobby link between the skewed hall and the flat door
    g = Geo()
    xa, xb = hw - W.HALL_SKEW * (rd[1] - y0) - .1, hw + .13
    zt = HZ + 2.08
    g.quad((xa, rd[0], HZ + .001), (xb, rd[0], HZ + .001), (xb, rd[1], HZ + .001), (xa, rd[1], HZ + .001), M("hall_floor"))
    g.quad((xa, rd[0], zt), (xa, rd[1], zt), (xb, rd[1], zt), (xb, rd[0], zt), M("ceiling"))
    e = lambda y: hw - W.HALL_SKEW * (y - y0) + .002
    g.quad((e(rd[0]), rd[0], HZ), (e(rd[0]), rd[0], zt), (xb, rd[0], zt), (xb, rd[0], HZ), wl)
    g.quad((e(rd[1]), rd[1], HZ), (xb, rd[1], HZ), (xb, rd[1], zt), (e(rd[1]), rd[1], zt), wl)
    g.obj("HALL_lobby", coll, HM)
    turn = -90 + math.degrees(math.atan(W.HALL_SKEW))
    slots = [(1.72 + i * .27, 1.32 + j * .215) for i in range(5) for j in range(3)] + [(5.02 + i * .27, 1.10 + j * .215) for i in range(8) for j in range(4)]
    for n, (y, z) in enumerate(slots):                        # two banks of tenants' mailboxes down the right-hand wall
        i, j = n // 3, n % 3
        inst(parts.get(("mbh", (i + j) % 5), mailbox, .27, .20, 20 + (i + j) % 5), "HALL_mailbox", coll, HM @ Matrix.Translation(SK @ Vector((hw, y, HZ + z))) @ Rz(turn))


def ph_model(name, coll, m, tag, h=None, first=False):
    """Append a Poly Haven prop (local copy) and seat it on z=0, optional height."""
    with bpy.data.libraries.load(f"{paths.PH}/{name}/{name}_2k.blend", link=False) as (src, dst):
        dst.objects = list(src.objects)
        names = list(src.materials)
        dst.materials = list(names)
    lib = {m: M(f"ph_{name}_{n}") for n, m in enumerate(dst.materials)}      # shading lives in the one material library
    ob = [o for o in dst.objects if o is not None and o.type == "MESH" and not o.name.lower().endswith(("_lod1", "_lod2"))]
    if first:                                                 # asset packs several plants: keep one
        ob = sorted(ob, key=lambda o: -len(o.data.polygons))[:1]
    def world(o):
        k = o.matrix_basis.copy()
        while o.parent:
            k = o.parent.matrix_basis @ o.matrix_parent_inverse @ k
            o = o.parent
        return k
    ws = [(o, world(o)) for o in ob]
    P = np.array([w @ Vector(c) for o, w in ws for c in o.bound_box])
    lo, hi = P.min(0), P.max(0)
    s = (h / (hi[2] - lo[2])) if h else 1.0
    base = S(s) @ T(-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    for o in ob:
        for i, m_ in enumerate(o.data.materials):
            o.data.materials[i] = lib[m_]
    for i, (o, w) in enumerate(ws):
        inst(o.data, f"PROP_{tag}_{i}", coll, HM @ m @ base @ w)
    for o in list(dst.objects):
        if o is not None:
            bpy.data.objects.remove(o)
    for m_ in lib:
        bpy.data.materials.remove(m_)


def flat(coll, parts):
    hw = W.HALL_HW + .12
    x1, y0, y1, H = 5.3, .30, 4.75, 2.62
    a, z0, b, z1 = WIN
    g = Geo()
    rw = M("room_wall")
    g.quad((hw, y0, HZ), (x1, y0, HZ), (x1, y1, HZ), (hw, y1, HZ), M("wood_floor"), ((0, 0), (x1 - hw, 0), (x1 - hw, y1 - y0), (0, y1 - y0)))
    g.quad((hw, y0, HZ + H), (hw, y1, HZ + H), (x1, y1, HZ + H), (x1, y0, HZ + H), M("ceiling"))
    g.quad((hw, y1, HZ), (x1, y1, HZ), (x1, y1, HZ + H), (hw, y1, HZ + H), rw)
    g.quad((x1, y1, HZ), (x1, y0, HZ), (x1, y0, HZ + H), (x1, y1, HZ + H), rw)
    for p, q, r, s in ((y0, 3.12, 0, H), (4.08, y1, 0, H), (3.12, 4.08, 2.08, H)):
        g.quad((hw, p, HZ + r), (hw, q, HZ + r), (hw, q, HZ + s), (hw, p, HZ + s), rw)
    for p, q, r, s in ((hw, a, HZ, HZ + H), (b, x1, HZ, HZ + H), (a, b, HZ, z0), (a, b, z1, HZ + H)):       # window wall
        g.quad((q, y0, r), (p, y0, r), (p, y0, s), (q, y0, s), rw)
    for q in (((a, .16, z0), (b, .16, z0), (b, y0, z0), (a, y0, z0)), ((a, y0, z1), (b, y0, z1), (b, .16, z1), (a, .16, z1)), ((a, y0, z0), (a, y0, z1), (a, .16, z1), (a, .16, z0)), ((b, .16, z0), (b, .16, z1), (b, y0, z1), (b, y0, z0))):
        g.quad(*q, rw)
    # side table and pleated lamp in the window
    lx, ly = 1.98, .66
    wd = M("wood_dark")
    g.box((lx, ly, 1.36), (.52, .40, .03), wd, bev=.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box((lx + sx * .22, ly + sy * .16, .88), (.04, .04, .94), wd)
    g.box((lx, ly, 1.27), (.48, .36, .13), wd, bev=.005)
    g.lathe([(.065, 0), (.07, .015), (.03, .03), (.022, .06), (.048, .11), (.050, .15), (.020, .20), (.012, .28)], M("brass"), 24, T(lx, ly, 1.375))
    n = 64
    P = [[((.105 + .075 * (1 - t)) * (1 + .018 * math.cos(i * math.pi)) * math.cos(2 * math.pi * i / n), (.105 + .075 * (1 - t)) * (1 + .018 * math.cos(i * math.pi)) * math.sin(2 * math.pi * i / n), .235 + .20 * t) for t in np.linspace(0, 1, 5)] for i in range(n)]
    g.grid(P, M("lamp_shade"), closed_u=True, M=T(lx, ly, 1.375))
    # lace-backed settee under the window, curtains, framed prints
    P = [[(2.25 + .85 * t, .72 + .05 * math.sin(s * 3), 1.10 + .30 * math.sin(min(1, s * 1.4) * math.pi / 2) + .012 * math.sin(t * 40)) for s in np.linspace(0, 1, 6)] for t in np.linspace(0, 1, 30)]
    g.box((2.75, .98, .95), (1.25, .5, .62), M("cardboard"), bev=.08); g.box((2.75, .78, 1.12), (1.25, .18, .62), M("cardboard"), bev=.07)
    g.box((2.75, .77, 1.34), (.8, .21, .22), M("food_white"), bev=.03)
    for x, w in ((a - .02, .22), (b - .16, .26)):
        Q = [[(x + w * t, y0 + .06 + .022 * math.sin(t * 38), z) for z in np.linspace(HZ + .3, z1 + .12, 4)] for t in np.linspace(0, 1, 40)]
        g.grid(Q, M("cardboard"))
    for x, z, w, h in ((2.2, 1.9, .5, .62), (3.1, 2.0, .42, .34), (4.2, 1.95, .7, .5)):
        g.box((x, y1 - .015, z), (w, .03, h), wd, bev=.006); g.box((x, y1 - .034, z), (w - .08, .006, h - .08), M("render_b"))
    g.box((5.24, 2.4, 2.02), (.03, .6, .8), wd, bev=.006)
    g.lathe([(.22, 0), (.26, .10), (.10, .16), (.02, .18)], M("lamp_shade"), 24, T(3.0, 2.6, HZ + H - .30))
    g.obj("FLAT", coll, HM)
    ph_model("calathea_orbifolia_01", coll, T(2.86, .62, 1.20), "plant", .62, True)
    ph_model("sofa_02", coll, T(4.72, 2.35, HZ) @ Rz(-90), "sofa")
    ph_model("WoodenTable_01", coll, T(3.5, 2.3, HZ) @ Rz(90), "table", .42)
    ph_model("wooden_bookshelf_worn", coll, T(3.0, y1 - .24, HZ) @ Rz(180), "shelf")
    ph_model("television_02", coll, T(1.30, 1.55, HZ + .52) @ Rz(100), "tv")
    ph_model("WoodenTable_01", coll, T(1.32, 1.55, HZ) @ Rz(90), "tvstand", .50)


def build(coll):
    parts = Parts()
    frontage(coll, parts)
    doors(coll)
    hallway(coll, parts)
    flat(coll, parts)
