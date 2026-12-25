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

HM = frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))
HZ, DH, DW, PD = W.HALL_Z, W.DOOR_H, W.DOOR_W / 2, W.PORCH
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
    holes_w = [tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(q)) for q in W.WINDOWS]
    ms = M("mosaic")
    hole_s = tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(SPALL))
    g.rect_wall(x1 - x0, H0, [hole_d, *holes_w, hole_s], ms, T(x0, 0, 0))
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
        for x in (a + .25, (a + b) / 2, b - .25):
            g.cyl((x, .155, z1 - .05), (x, .155, z1 - .06 - (z1 - z0) * drop), .0022, M("cardboard"), 4)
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
    g.box((.090, -.005, 2.150), (.125, .010, .075), M("mail_brown"), bev=.003)
    g.obj("HOME_no408_plate", coll, R)
    digits("408", .046, .013, M("brass")).obj("HOME_no408_porch", coll, R @ T(.090, 0, 2.150))
    lantern().obj("HOME_lantern", coll, R @ T(.118, 0, 2.325) @ S(.62))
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


def leaf_mesh():
    """Bottle-green ledged door: frosted diamond-wire light over a fielded panel.
    Hinge edge at x=0, leaf runs along +X, outside face -Y. No handle or knob:
    only the rim lock plate and hinges (the camera never shows anyone touching it)."""
    g = Geo()
    w, h, t = W.LEAF, DH - .06, .046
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
    p = .052                                                  # diamond wire cast inside the glass
    n = int((b - a + z1 - z0) / p) + 1
    for q in range(n):
        for sg in (1, -1):
            c = q * p
            pts = []
            for x, z in ((max(0, c - (z1 - z0)), min(c, z1 - z0)), (min(c, b - a), max(0, c - (b - a)))):
                pts.append((a + (x if sg > 0 else (b - a) - x), 0, z0 + z))
            if math.dist(*pts) > .02:
                g.cyl(*pts, .00085, M("alu"), 4, caps=False)
    for s_ in (-1, 1):
        g.box((w - .062, s_ * (t / 2 + .010), 1.02), (.070, .020, .135), br, bev=.004); g.lathe([(.017, 0), (.015, .007), (.0001, .009)], br, 16, T(w - .062, s_ * (t / 2 + .020), 1.045) @ Rx(90 * s_))
        g.box((w - .062, s_ * (t / 2 + .021), .985), (.004, .003, .018), M("trim_black"))
    for z in (.26, 1.08, h - .24):
        g.cyl((-.006, -.030, z - .06), (-.006, -.030, z + .06), .0095, br, 12); g.box((.035, -t / 2 - .002, z), (.07, .004, .11), br)
    return g.mesh("door_leaf_408", 30)


def doors(coll):
    """One leaf on the interior-left jamb, swinging into the foyer by itself."""
    fr = Geo()
    f = M("rosewood")
    h = DH - .02
    for x in (-DW + .012, DW - .012):
        fr.box((x, PD + .045, HZ + h / 2), (.045, .10, h), M("frame_green"), bev=.004)
    fr.box((0, PD + .045, HZ + h - .015), (2 * DW, .10, .05), M("frame_green"), bev=.004)
    y = PD + .095
    for x in (-DW - .055, DW + .055):                         # moulded architrave on the room side
        for o_, w_, t_ in ((0, .13, .022), (0, .09, .034), (0, .03, .044)):
            fr.box((x, y + t_ / 2, HZ + h / 2 + .03), (w_, t_, h + .06), f, bev=.005)
    for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
        fr.box((0, y + t_ / 2, HZ + h + .055), (2 * DW + .24, t_, w_), f, bev=.005)
    fr.obj("HOME_doorframe", coll, HM)
    root = bpy.data.objects.new("DOOR_main_hinge", None)
    root.matrix_world = HM @ T(DW - .032, PD + .060, HZ + .016) @ Rz(180)       # leaf closes towards -X
    coll.objects.link(root)
    o = bpy.data.objects.new("DOOR_main", leaf_mesh())
    coll.objects.link(o)
    o.parent = root
    D, a = W.DOOR, lambda d: (0, 0, -math.radians(d))
    k0, k1, c0, c1 = D["open_start"], D["open_peak"], D["close_start"], D["close_end"]
    span = lambda p, q, t: round(p + (q - p) * t)
    key(o, "rotation_euler", [(1, a(0)), (k0, a(0)), (span(k0, k1, .35), a(24)), (span(k0, k1, .75), a(82)), (k1, a(99)), (k1 + 14, a(97)), (420, a(97)), (700, a(52)), (1030, a(52)), (1130, a(96)), (c0, a(96)), (span(c0, c1, .5), a(47)), (c1, a(0)), (W.FRAMES, a(0))])


def build(coll):
    parts = Parts()
    frontage(coll, parts)
    doors(coll)
