"""#408 from the street: one peeling-green door in a tiled porch, a flight of stone
steps and the celadon mosaic corner frontage under the Ming Wah neon. All of it is
one solid building: the leaf of the door is the only thing here that ever moves.

Module space is the frontage frame: +X = viewer's right when looking at the
door from the street (-u), +Y = into the building (-v), Z up.
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import water, world as W
from core.geo import TIMBER, Geo, T, Rx, Ry, Rz, S, frame, inst, key, relief
from core.kit import Parts, ac_split, cable, sign, tenement
from core.mats import M
from core.props import prop

HM = frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))
HZ, DH, (XR, XL), PD = W.HALL_Z, W.DOOR_H, W.DOOR_X, W.PORCH      # XR, XL: right and left jamb seen from inside
TIMBER.add("blind_wood")                                      # slats are cut like every other member (core/geo.py): their grain runs along them, and each still counts as a board, so no other board on the front changes its figure
TIP = W.JAMB - W.LEAF - .006                                   # where the right-hand jamb begins: 6 mm of air beside the free edge of the shut leaf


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


def filament_bulb(g, m, mat="bulb"):
    """A clear tungsten lamp, 56 mm across, hanging cap up at m: the filament burns out to a white heart that stops short of the glass, its light runs down the pinch in amber, and the envelope is only a rim
    and two glints. A solid lit pear reads as a hole cut in the picture."""
    g.lathe([(.0132, .038), (.0134, .030), (.0168, .018), (.0228, .005), (.0270, -.008), (.0284, -.019), (.0266, -.031), (.0208, -.041), (.0115, -.0465), (.0001, -.0480)], M("win_clear"), 28, m)
    g.lathe([(.0001, .0055), (.0098, .0040), (.0189, -.0045), (.0235, -.0160), (.0216, -.0270), (.0134, -.0345), (.0001, -.0370)], M(mat), 24, m)      # 47 mm of glare inside 57 mm of glass: more than 4 mm of clear rim all round
    g.lathe([(.0040, .0370), (.0046, .0200), (.0074, .0085), (.0050, .0050)], M("shade_globe"), 14, m)
    g.lathe([(.0138, .0350), (.0146, .0385), (.0138, .0415), (.0146, .0450), (.0138, .0480), (.0144, .0520)], M("brass_dull"), 18, m)
    g.lathe([(.0212, .0490), (.0222, .0520), (.0196, .0580), (.0188, .0880), (.0130, .0945), (.0102, .1060), (.0001, .1070)], M("black_plastic"), 18, m)


def gooseneck():
    """(arm, rose and shade; the lamp). Two meshes: the shade holds the light back and throws the cone, the lamp is L_goose itself (core/rig.py) and must not stand in its own light."""
    g, lamp = Geo(), Geo()
    m = M("bronze_dark")
    g.lathe([(.05, 0), (.045, .014), (.02, .02)], m, 18, T(0, 0, .16) @ Rx(90))
    t = np.linspace(0, 1, 41)[:, None]                         # the arm: one length of tube drawn cold round a former, never tighter than 82 mm, from the rose straight down into the neck of the shade
    arm = (1 - t) ** 3 * (0, 0, .160) + 3 * t * (1 - t) ** 2 * (0, -.110, .215) + 3 * t ** 2 * (1 - t) * (0, -.260, .235) + t ** 3 * (0, -.260, .088)
    g.tube([*arm, (0, -.26, .05)], .010, m, 16)
    g.lathe([(.0088, .0835), (.020, .078), (.035, .063), (.05, .040), (.112, .003), (.119, -.008), (.121, -.019), (.1225, -.032), (.1155, -.0295), (.113, -.016), (.108, -.004), (.045, .031)], m, 30, T(0, -.26, 0))      # its skirt comes down just far enough to keep the lamp off the tiles over it: the light runs down over the number and pools on the wall and the steps under it
    filament_bulb(lamp, T(0, -.26, -.0435) @ S(1.26))
    return g, lamp


TILE = .0225
SPALL = (1.665, .18, 2.97, 1.215)                             # on the 22.5 mm tile grid
BLOWN = tuple((a, b, .74 * rx, .74 * rz) for a, b, rx, rz in ((.41, .68, .30, .23), (.76, .40, .34, .19), (.63, .56, .20, .20)))      # about one per cent of the Shot 06 frame
# the small reveals, a brick or two each, drawn as they broke: one letter a tile, x where it has gone, the corner of the drawing in tiles from the door's own zero
NICKS = ((-66, 56, ("....xxxx....",      # left of the number, at the height of a man's chest
                    "..xxxxxxx...",
                    "..xxxxxxxxx.",
                    ".xxxxxxxxxxx",
                    "xxxxxxxxxxxx",
                    "xxxxxxxxxx..",
                    ".xxxxxxxxx..",
                    "...xxxxx....",
                    "...xxx......")),
         (-90, 31, ("..xxxx....",        # by the downpipe at the corner
                    ".xxxxxxx..",
                    ".xxxxxxxx.",
                    "xxxxxxxxx.",
                    "xxxxxxxxxx",
                    "..xxxxxxxx",
                    "..xxxxxxxx",
                    "....xxxxx.",
                    ".....xxx..")),
         (-73, 22, ("......xxxx...",     # low down behind the handrail
                    "..xxxxxxxxx..",
                    "xxxxxxxxxxxx.",
                    "xxxxxxxxxxxxx",
                    ".xxxxxxxxxxxx",
                    ".xxxxxxxx....",
                    "...xxxxx.....")),
         (51, 81, ("..xxx....",          # between the door and the pipes
                   ".xxxxxx..",
                   "xxxxxxxx.",
                   "xxxxxxxxx",
                   "..xxxxxxx",
                   "..xxxxx..",
                   "...xx....")))


def nick_box(q):
    """Such a patch as SPALL is written: x0, z0, x1, z1. The drawing and one course of sound tiles all round it."""
    i, j, rows = q
    return (i - 1) * TILE, (j - 1) * TILE, (i + len(rows[0]) + 1) * TILE, (j + len(rows) + 1) * TILE


def rubble(g, X, Z, Y, gone, seed):
    """What has come off the wall and not fallen all the way: crumbs of render and mortar, a splinter of brick among them, on the two kinds of ledge such a hole has: the upper edges of the tiles that still stand along its foot, and the
    arris of a course under a joint the rain has raked out. X, Z: the lines of the sheet behind, Y: how deep it lies, gone(i, j): where a tile is missing. Every piece is let down until it bites into the sheet or stands on a tile with its
    back to the sheet; what would hang over the edge by more than it stands on is left out, and nothing comes out past the glaze. Returns how many lie there."""
    import bmesh
    r = random.Random(seed); n, dx, dz = 0, X[1] - X[0], Z[1] - Z[0]

    def at(x, z):                                             # how deep the sheet lies there
        u, v = min(len(X) - 1.001, max(0, (x - X[0]) / dx)), min(len(Z) - 1.001, max(0, (z - Z[0]) / dz)); i, j = int(u), int(v); u -= i; v -= j
        return float((Y[i, j] * (1 - u) + Y[i + 1, j] * u) * (1 - v) + (Y[i, j + 1] * (1 - u) + Y[i + 1, j + 1] * u) * v)
    col = lambda x: math.floor((x - X[0]) / TILE)

    def piece(a, b, c, turn):                                 # broken, not rolled: the hull of a dozen points, longer than it is thick
        q = []
        for _ in range(r.randrange(9, 14)):
            v = Vector([r.gauss(0, 1) for _ in range(3)]).normalized() * r.uniform(.82, 1)
            q.append(Ry(turn) @ Rx(r.uniform(-9, 9)) @ Vector((v.x * a, v.y * b, v.z * c)))
        return q

    def lay(q, x, y, z, mat):
        bm = bmesh.new()
        for v in q:
            bm.verts.new((x + v.x, y + v.y, z + v.z))
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.index_update()
        P, f = [v.co.to_tuple() for v in bm.verts], [[v.index for v in t.verts] for t in bm.faces]
        bm.free()
        g.add(P, f, M(mat), [[(P[i][0], P[i][2]) for i in t] for t in f])

    nx, nz = round((X[-1] - X[0]) / TILE), round((Z[-1] - Z[0]) / TILE)
    for i in range(nx):                                       # along the foot: most in the corners of the steps, where the wind and the water leave them, here and there none for a hand's width
        for j in range(nz):
            if gone(i, j) or not gone(i, j + 1):
                continue
            z, step = Z[0] + (j + 1) * TILE, (not gone(i - 1, j + 1)) + (not gone(i + 1, j + 1))
            for _ in range(r.choices((0, 1, 2, 3), (.46, .30, .17, .07) if not step else (.20, .30, .30, .20))[0]):
                k, mat = r.choices((.0030, .0060, .0115), (.36, .34, .30))[0] * r.uniform(.8, 1.2), r.choices(("spall_edge", "brick_solid", "plaster_white"), (.26, .42, .32))[0]      # mortar, brick, and the white skim that lay under the tiles
                x = X[0] + (i + r.random()) * TILE
                for _ in range(6):                            # smaller and smaller, until it has room between the glaze and the wall
                    q = piece(k * r.uniform(1.0, 1.8), min(.0042, k * r.uniform(.6, .9)), k * r.uniform(.6, 1.0), r.uniform(-24, 24))      # the big ones are flakes of the coat of render, no thicker than it was
                    lo = min(v.z for v in q); h = z - .0010 - lo
                    y = min(at(x + v.x, h + v.z) - v.y for v in q) + min(.0018, .30 * k)
                    if all(gone(col(x + v.x), j + 1) and not gone(col(x + v.x), j) for v in q) and min(y + v.y for v in q) > .0012:
                        lay(q, x, y, h, mat); n += 1; break
                    k *= .8
                    if k < .0022:                             # dust: nobody would see it
                        break
    shelf = [(i, j) for i in range(2, len(X) - 2) for j in range(2, len(Z) - 4) if gone(col(X[i]), math.floor((Z[j] - Z[0]) / TILE)) and gone(col(X[i]), math.floor((Z[j + 3] - Z[0]) / TILE)) and Y[i, j + 2] - Y[i, j] > .0040 and Y[i, j] > .0115]
    for i, j in r.sample(shelf, min(len(shelf), round(len(shelf) * .045))):      # on the courses: small, and few
        mat = r.choices(("spall_edge", "brick_solid", "plaster_white"), (.44, .24, .32))[0]
        k = r.choice((.0030, .0045, .0065, .0065 if mat == "plaster_white" else .0090)) * r.uniform(.85, 1.2); q = piece(k * r.uniform(1.0, 1.9), min(.0044, k * .8), k * r.uniform(.6, .9), r.uniform(-20, 20))
        y, h = Y[i, j] + .50 * (Y[i, j + 2] - Y[i, j]), Z[j + 3]
        while h > Z[j - 1] and max(y + v.y - at(X[i] + v.x, h + v.z) for v in q) < .0012:
            h -= .0004
        if h > Z[j - 1] and all(gone(col(X[i] + v.x), math.floor((h + v.z - Z[0]) / TILE)) for v in q) and min(y + v.y for v in q) > .0015:
            lay(q, X[i], y, h, mat); n += 1
    return n


def spall_panel(g, box=SPALL, rows=None, loose=None):
    """Facade patch where the mosaic has blown. Tiles go one by one and whole, the way
    they come off their paper; a crumbling skirt of render and mortar slopes back to the brickwork, which
    is a 3.5 mm height field: worn bricks each set at its own depth and tilt, some with the face
    blown off, joints raked half a dozen millimetres deep, smeared cement. `rows`: the drawing of a small one (NICKS):
    none missing on its own, and the render broken back to a rim a finger wide along its steps. `loose`: takes the crumbs that lie on its ledges (rubble)."""
    from mathutils import noise
    x0, z0, x1, z1 = box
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
    if rows:
        K = np.pad(np.array([[c != "x" for c in q] for q in rows[::-1]]).T, 1, constant_values=True)
    gone = lambda i, j: 0 <= i < nx and 0 <= j < nz and not K[i, j]
    for i in range(nx):
        for j in range(nz):
            if not K[i, j]:
                continue
            a, b, c, d = x0 + i * TILE, x0 + (i + 1) * TILE, z0 + j * TILE, z0 + (j + 1) * TILE
            g.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), ms, ((a, c), (b, c), (b, d), (a, d)))
            for p, q in [((b, c), (b, d))] * gone(i + 1, j) + [((a, d), (a, c))] * gone(i - 1, j) + [((b, d), (a, d))] * gone(i, j + 1) + [((a, c), (b, c))] * gone(i, j - 1):                                   # its thickness: biscuit-coloured clay
                g.quad((p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], .010, q[1]), (p[0], .010, p[1]), ed); g.quad((q[0], .0002, q[1]), (p[0], .0002, p[1]), (p[0], .010, p[1]), (q[0], .010, q[1]), ed)
    st = .0035
    mx, mz = int((x1 - x0) / st), int((z1 - z0) / st)
    X, Z = [x0 + (x1 - x0) * i / mx for i in range(mx + 1)], [z0 + (z1 - z0) * j / mz for j in range(mz + 1)]
    if rows:                                                  # how far one is from the nearest tile that stands, written as field() would have it
        a, b = np.nonzero(K)
        out = lambda q, lo: np.maximum(np.maximum(lo - q[..., None], q[..., None] - lo - TILE), 0)
        F = np.array([np.hypot(out(np.full(len(Z), x), x0 + a * TILE), out(np.array(Z), z0 + b * TILE)).min(1) for x in X])
        F = np.where(F > 0, .95 - 13.0 * F, 1.2)
    else:
        F = np.array([[field(x, z) for z in Z] for x in X])
    Y, B = np.zeros_like(F), np.zeros_like(F)
    for i, x in enumerate(X):
        for j, z in enumerate(Z):
            if F[i, j] > 1.8:                                 # behind sound mosaic: never drawn
                Y[i, j] = .0095
                continue
            row = math.floor((z - z0) / .072)
            q_ = (x - x0 + (.1075 if row % 2 else 0) + .006 * nn(x, z, 9, 2)) / .215
            u, v = q_ % 1, ((z - z0 + .004 * nn(x, z, 8, 6)) / .072) % 1
            e = min(u * .215, (1 - u) * .215, v * .072, (1 - v) * .072) + .0024 * nn(x, z, 70, 4) + .0030 * min(0, nn(x, z, 31, 12) + .12)      # arrises nibbled all along, bitten here and there
            brick = min(1, max(0, (e - .0050) / .0022))
            brick = brick * brick * (3 - 2 * brick)
            die = [.5 + .5 * noise.cell(Vector((math.floor(q_) + .5, row + .5, 9 + 4 * k))) for k in range(4)]      # 0 to 1, four throws a brick
            smear = min(1, max(0, (nn(x, z, 11, 13) - .34) / .12))      # cement still clinging to the bricks
            face = .0175 + .0085 * (die[0] - .5) + .0070 * (die[1] - .5) * (u - .5) + .0045 * (die[2] - .5) * (v - .5) + .0021 * nn(x, z, 42, 5) + .0026 * abs(nn(x, z, 95, 17))
            if die[3] > .66:                                  # this one has lost its face to the frost: a ragged step down into the soft red inside
                face += .0065 * min(1, max(0, (nn(x, z, 17, 40 + row) + .30) / .10)) + .0016 * nn(x, z, 60, 23)
            rake = .0235 + .0032 * nn(x, z, 28, 5) + .0018 * nn(x, z, 88, 7)      # pointing washed out, sand in what is left of it
            y_b = rake + (face - rake) * brick
            y_r = .0095 + .0035 * nn(x, z, 26, 8) + .0014 * nn(x, z, 90, 9)
            t = min(1, max(0, (.90 + .16 * nn(x, z, 24, 21) - F[i, j]) / .13))      # ragged render line
            t = t * t * (3 - 2 * t) * (1 - (.25 if rows else .55) * smear)
            Y[i, j], B[i, j] = y_r * (1 - t) + y_b * t, brick * (t > .62)
    if loose is not None:
        print(f"[home] {rubble(loose, X, Z, Y, gone, 408 + nx)} crumbs on the ledges of the patch at {x0:.2f}")
    P = np.stack([np.repeat(np.array(X)[:, None], mz + 1, 1), Y, np.repeat(np.array(Z)[None], mx + 1, 0)], 2)
    uv = [[(x, z) for z in Z] for x in X]
    need = F[:-1, :-1] < 1.75
    mk = (B[:-1, :-1] + B[1:, 1:] + B[1:, :-1] + B[:-1, 1:]) > 2.4
    return [(P, (bk, ed, ~mk), uv, False, need)]              # one unbroken sheet facing the street, laid as micropolygon relief by frontage()


def fillet(x, h, seed):
    """How high the cement at the foot of a face reaches, x metres along it."""
    from mathutils import noise
    nn = lambda k, s_: noise.noise(Vector((x * k + seed * 3.7, s_ * 5.3, seed)))
    return h * min(2.1, max(.30, 1 + 1.15 * nn(1.9, 1) + .75 * nn(7.3, 3) + .40 * nn(31, 5)))


FEET = ((1.388, 4.10, .034, .024, 3, 4), (1.18, .208, .034, .024, 6, 0), (-2.298, 1.798, .030, .020, 5, 7))      # the three stretches where the mosaic itself stands on the pavement: from x, metres, height and width of the fillet, its seed and that of the tiles lost over it


def courses(g, beds, x0, run, h, seed, luck, rows=6):
    """The lowest courses of the mosaic along one of FEET, down to the ground. Here and there a cluster that climbs from the cement tile by tile has let go, and there one looks into the beds: nine
    millimetres back, sodden mortar with the edge of the clay all round it. No tile is missing on its own, and nothing stands in front of the glaze. Returns the tiled rectangle, a hole to be left in the wall."""
    from mathutils import noise
    ms, ed = M("mosaic"), M("spall_edge")
    i0, i1 = math.ceil(x0 / TILE - 1e-6), math.floor((x0 + run) / TILE + 1e-6)
    nn = lambda x, k, s_: noise.noise(Vector((x * k + luck * 1.9 + .7, s_ * 3.1, luck + .5)))
    n = [min(3, round(-1.15 + 4.6 * nn(i * TILE, 2.6, 1) + 2.6 * nn(i * TILE, 9.0, 2) + 1.3 * nn(i * TILE, 27, 3))) for i in range(i0, i1)]      # courses gone over the cement
    n = [min(rows - 1, q + math.ceil(fillet(min(run, max(0, (i0 + k + .5) * TILE - x0)), h, seed) / TILE)) if q > 0 else 0 for k, q in enumerate(n)]
    gone = lambda i, j: i0 <= i < i1 and j < n[i - i0]
    for j in range(rows):
        i = i0
        while i < i1:                                         # what still stands, in runs: one quad each, in the plane of the wall
            if gone(i, j):
                i += 1; continue
            k = i
            while k < i1 and not gone(k, j):
                k += 1
            a, b, c, d = i * TILE, k * TILE, j * TILE, (j + 1) * TILE
            g.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), ms, ((a, c), (b, c), (b, d), (a, d)))
            i = k
    for i in range(i0, i1):                                   # the broken edge: ten millimetres of biscuit
        for j in range(n[i - i0]):
            a, b, c, d = i * TILE, (i + 1) * TILE, j * TILE, (j + 1) * TILE
            for p, q in [((b, c), (b, d))] * (not gone(i + 1, j)) + [((a, d), (a, c))] * (not gone(i - 1, j)) + [((b, d), (a, d))] * (not gone(i, j + 1)):
                g.quad((p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], .010, q[1]), (p[0], .010, p[1]), ed); g.quad((q[0], .0002, q[1]), (p[0], .0002, p[1]), (p[0], .010, p[1]), (q[0], .010, q[1]), ed)
    X, Z = np.arange((i1 - i0) * 5 + 1) * TILE / 5 + i0 * TILE, np.arange(rows * 5 + 1) * TILE / 5
    P = np.empty((len(X), len(Z), 3))
    for a, x in enumerate(X):
        top = fillet(min(run, max(0, x - x0)), h, seed)
        for b, z in enumerate(Z):
            y = .0088 + .0022 * noise.noise(Vector((x * 34, z * 34, seed))) + .0013 * noise.noise(Vector((x * 105, z * 105, seed + 4)))
            t = min(1, max(0, (z - .72 * top) / .014))
            P[a, b] = x, .0042 + (y - .0042) * t * t * (3 - 2 * t), z      # and shelves out to the cement at its foot
    open_ = np.array([[gone(i0 + a // 5, b // 5) for b in range(len(Z) - 1)] for a in range(len(X) - 1)])
    beds.grid(P, M("step_stone"), mask=open_)
    return i0 * TILE, 0, i1 * TILE, rows * TILE


def foot(g, run, h, w, seed, M_=None, z0=0.0, wall=False, cement=True):
    """Where an upright face stands on the ground, `run` metres along local X, outside -Y: a trowelled cement fillet of no constant height, black silt and moss washed up against it. `wall`: under the mosaic,
    where the fillet starts behind the face of the tiles and what lies against it is dull crumbled dirt: a wet lip a finger wide, lying at one slope for metres, mirrors every sign in the street as one white line."""
    from mathutils import noise
    nn = lambda x, k, s_: noise.noise(Vector((x * k + seed * 3.7, s_ * 5.3, seed)))
    X = np.linspace(0, run, max(3, int(run / (.0055 if wall else .011))))
    T_ = np.linspace(0, 1, 11 if wall else 7)
    M_ = T() if M_ is None else M_
    H = [fillet(x, h, seed) for x in X]
    W_ = [w * min(1.9, max(.25, 1 + .95 * nn(x, 2.7, 7) + .60 * nn(x, 13, 9))) for x in X]
    if wall:
        crumb = lambda x, t, k: .0020 * noise.noise(Vector((x * 95, t * 5.5, seed + k))) + .0013 * noise.noise(Vector((x * 210, t * 11, seed + k + 7)))
        g.grid([[(x, .0042 - (min(ww, .70 * hh) + .005) * t ** 1.3, hh * (1 - t) ** 1.3 - .014 * t + (.06 * hh * noise.noise(Vector((x * 45, t * 3 + 1, seed))) + .35 * crumb(x, t, 0)) * (t > 0)) for t in T_] for x, hh, ww in zip(X, H, W_)], M("step_stone"), M=M_, flip=True)
        out = [1.22 + .34 * nn(x, 11, 21) + .30 * nn(x, 43, 23) for x in X]      # how far it has been washed out, never twice the same
        g.grid([[(x, -.0022 - min(ww, .70 * hh) * o_ * t ** 1.1, max(.009, hh * (.30 + .14 * nn(x, 17, 25))) * (1 - t) ** 1.1 - .012 * t + crumb(x, t, 3)) for t in T_] for x, hh, ww, o_ in zip(X, H, W_, out)], M("throat"), M=M_, flip=True)      # `throat`: any flat black
        return
    for mat, up, out in (("step_stone", 1.0, 1.0), ("joint_silt", .74, 1.42)):      # the silt lies on the lower half of the fillet, a little further out
        if cement or mat == "joint_silt":
            g.grid([[(x, -.0008 - ww * out * t ** 1.5, z0 + hh * up * (1 - t) ** 1.8 - .010 * t + .06 * hh * noise.noise(Vector((x * 45, t * 3 + up, seed)))) for t in T_] for x, hh, ww in zip(X, H, W_)], M(mat), M=M_, flip=True)


def worn_top(g, x0, x1, y0, y1, z, seed, deep, step=.012, tracks=(), cracks=()):
    """The upper face of a stone that has been walked on for sixty years, laid over its square core: hollowed along `tracks` (x, half width), pitted, cracked. Nothing of it rises above z. The rain standing
    on it is a coat of the stone's own shader (core/mats.py step_stone): a separate sheet of water throws a hard black shadow of its outline on what lies under it."""
    from mathutils import noise
    nn = lambda x, y, k, s_: noise.noise(Vector((x * k, y * k, seed * 1.9 + s_)))
    xs, ys = np.linspace(x0, x1, int((x1 - x0) / step) + 1), np.linspace(y0, y1, max(3, int((y1 - y0) / step) + 1))
    H = np.empty((len(xs), len(ys)))
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            h = .26 + .22 * nn(x, y, 5.5, 0) + .13 * nn(x, y, 19, 3) + .08 * nn(x, y, 62, 6)
            h += sum(.42 * math.exp(-((x - c) / k) ** 2) for c, k in tracks)
            h += .40 * min(1, max(0, (nn(x, y, 13, 9) - .36) / .07))      # pits where a chip has come away
            for pts in cracks:
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    l = math.hypot(bx - ax, by - ay)
                    t = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l ** 2))
                    d = math.hypot(x - ax - (bx - ax) * t + .006 * nn(x, y, 40, 12), y - ay - (by - ay) * t + .006 * nn(x, y, 40, 14))
                    h += .85 * max(0, 1 - d / (step * .9))
            H[i, j] = z - deep * min(1.0, max(.0, h))
    X_, Y_ = np.meshgrid(xs, ys, indexing="ij")
    g.grid(np.stack([X_, Y_, H], -1), M("step_stone"))


def riser(g, x0, x1, y, z0, z1, seed, step=.0075):
    """The upright face of a step, as sixty years of boots, crates and hand trucks have left it: rough-dressed stone, whole flakes knocked out along the foot and under
    the nosing, a few deep bites with paler broken stone in the bottom of them, both ends rounded off. y is the plane it was dressed to; nothing stands further out, the deepest bite goes back 18 mm."""
    from mathutils import noise
    nn = lambda x, z, k, s_: noise.noise(Vector((x * k, z * k, seed * 2.3 + s_)))
    e = np.array((0, .0025, .006, .011))                      # the ends turn back to the core within a finger's width
    xs, zs = np.r_[x0 + e, np.linspace(x0, x1, int((x1 - x0) / step) + 1)[3:-3], x1 - e[::-1]], np.linspace(z0, z1, int((z1 - z0) / step) + 1)
    P, D = np.empty((len(xs), len(zs), 3)), np.empty((len(xs), len(zs)))
    for i, x in enumerate(xs):
        end = max(0, 1 - min(x - x0, x1 - x) / .011)
        for j, z in enumerate(zs):
            h = .0018 + .0012 * nn(x, z, 9, 0) + .0010 * nn(x, z, 41, 3) + .0006 * nn(x, z, 110, 5)      # the mason's chisel
            rim = max(0, 1 - (z - z0) / .045, 1 - (z1 - z) / .040)      # flakes start at an edge
            h += .0085 * min(1, max(0, (nn(x, z * 1.3, 10, 9) + .34 * rim - .27) / .045)) + .0070 * min(1, max(0, (nn(x, z * 1.6, 25, 14) + .28 * rim - .36) / .05))
            P[i, j], D[i, j] = (x, y + min(.0180, max(.0004, h)) * (1 - end) + .036 * end ** 2, z), h * (end == 0)
    raw = np.minimum(np.minimum(D[1:, 1:], D[:-1, :-1]), np.minimum(D[1:, :-1], D[:-1, 1:])) > .0125
    g.grid(P, M("step_stone"), mask=~raw); g.grid(P, M("spall_edge"), mask=raw)


def pipe_foot(g, x, rr):
    """The bottom of a downpipe: a cast shoe rusted through at its lip, bedded in cement, and round it the mud each cloudburst leaves behind."""
    from mathutils import noise
    pr = M("steel_rust")
    g.lathe([(rr * 1.46, -.004), (rr * 1.50, .010), (rr * 1.30, .020), (rr * 1.22, .030), (rr * 1.19, .078), (rr * 1.33, .084), (rr * 1.36, .096), (rr * 1.30, .104), (rr * 1.02, .108)], pr, 26, T(x, -.10, 0))
    for a in (40, 160, 280):                                  # its bolts
        g.lathe([(.0075, 0), (.0070, .006), (.0001, .0072)], pr, 6, T(x, -.10, 0) @ Rz(a) @ T(rr * 1.30, 0, .018), smooth=False)
    for r0, r1, h, mat, s_ in ((1.18, 2.35, .026, "spall_edge", 1), (1.16, 3.05, .016, "joint_silt", 2)):
        P = []
        for i in range(61):
            a = 2 * math.pi * (i % 60) / 60
            q = r1 + .55 * noise.noise(Vector((2.1 * math.cos(a) + x * 9, 2.1 * math.sin(a), s_))) + .22 * noise.noise(Vector((6 * math.cos(a) + x * 9, 6 * math.sin(a), s_ + 3)))
            P.append([(x + rr * (r0 + (q - r0) * t) * math.cos(a), -.10 + rr * (r0 + (q - r0) * t) * math.sin(a), h * (1 - t) ** 1.4 * (1 + .5 * noise.noise(Vector((3 * math.cos(a) + x, 3 * math.sin(a), t * 2 + s_)))) - .008 * t) for t in np.linspace(0, 1, 7)])
        g.grid(P, M(mat))


def tee(g, x, z, rr, br, ways):
    """Where a branch of radius br leaves an upright pipe of radius rr: a cast tee (or a cross, `ways` (-1, 1)) with the collars and the rust of the sockets on the uprights, leaded on at every mouth."""
    pc, pr = M("pipe_cream"), M("steel_rust")
    up, l = max(br * 1.42 + .016, .050), rr * 1.26 + .024
    g.cyl((x, -.10, z - up), (x, -.10, z + up), rr * 1.26, pc, 24)
    for s_ in (-1, 1):
        g.lathe([(rr * 1.02, -.004), (rr * 1.30, -.002), (rr * 1.36, .003), (rr * 1.36, .013), (rr * 1.30, .018), (rr * 1.01, .021)], pr, 24, T(x, -.10, z + s_ * up) @ (Rx(0) if s_ > 0 else Rx(180)))
    for w_ in ways:
        q = T(x, -.10, z) @ Ry(90 * w_)
        g.lathe([(br * 1.62, rr * .70), (br * 1.44, rr * 1.12), (br * 1.32, rr * 1.40), (br * 1.32, l)], pc, 22, q)      # the boss, swelling into the body it was cast with
        g.lathe([(br * 1.30, l - .002), (br * 1.44, l), (br * 1.46, l + .003), (br * 1.46, l + .011), (br * 1.38, l + .015), (br * 1.01, l + .018)], pr, 22, q)


def pipe_clamp(g, x, z, br):
    """What carries a branch: a two-part strap round it, bolted through its ears, on a stud from a plate on the tiles."""
    pr = M("steel_rust")
    g.lathe([(br * 1.01, -.0125), (br + .0045, -.0115), (br + .0045, .0115), (br * 1.01, .0125)], pr, 22, T(x, -.10, z) @ Ry(90))
    for s_ in (-1, 1):
        g.box((x, -.10, z + s_ * (br + .011)), (.020, .010, .020), pr, bev=.0015); g.cyl((x, -.112, z + s_ * (br + .012)), (x, -.088, z + s_ * (br + .012)), .0042, pr, 6, smooth=False)
    g.cyl((x, -.10 + br, z), (x, -.004, z), .0065, pr, 10)
    g.box((x, -.0030, z), (.046, .006, .080), pr, bev=.0015)
    for s_ in (-1, 1):
        g.lathe([(.0062, 0), (.0056, .0032), (.0001, .0042)], pr, 8, T(x, -.006, z + s_ * .028) @ Rx(90))


def cable_ends(g, z, m):
    """What holds one of the three service cables over the door: a saddle on a stud where its two arcs meet (x -.2) and, where it goes indoors (x 1.0), a bent steel sleeve with a gland at its mouth and a flange screwed to the tiles."""
    g.box((-.2, -.0025, z + .1), (.030, .005, .062), m, bev=.0012)
    g.cyl((-.2, -.002, z + .1), (-.2, -.033, z + .1), .0050, m, 8)
    g.cyl((-.213, -.040, z + .0975), (-.187, -.040, z + .0975), .0105, m, 12)      # the strap round the cable
    for q in (-.022, .022):
        g.lathe([(.0052, 0), (.0046, .0028), (.0001, .0036)], m, 8, T(-.2, -.005, z + .1 + q) @ Rx(90))
    e = Vector((1.054, 0, z + .0125))
    g.tube([(e.x, .004, e.z), (e.x, -.022, e.z), (e.x - .003, -.037, e.z - .0005), (e.x - .013, -.0475, e.z - .003), (e.x - .028, -.0505, e.z - .0075), (e.x - .062, -.0500, e.z - .0170)], .0110, m, 12)
    g.lathe([(.0110, -.014), (.0152, -.013), (.0152, .004), (.0124, .008), (.0074, .009)], m, 12, T(e.x - .062, -.0500, e.z - .0170) @ Rz(180) @ Ry(90) @ Rx(0) @ Ry(16))
    g.lathe([(.0290, 0), (.0290, .0036), (.0272, .0050), (.0150, .0056), (.0150, .0100), (.0112, .0110)], m, 20, T(e.x, 0, e.z) @ Rx(90))
    for a in (40, 160, 280):
        g.lathe([(.0044, 0), (.0040, .0024), (.0001, .0030)], m, 8, T(e.x, -.0046, e.z) @ Rx(90) @ Rz(a) @ T(.0215, 0, 0))


def frontage(coll, parts):
    x0, x1 = -W.CORNER_U, 7.7
    H0 = 3.9
    g = Geo()
    hole_d = (XR - x0, 0, XL - x0, HZ + DH)
    holes_w = [tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(q)) for q in W.WINDOWS]
    ms = M("mosaic")
    small = Geo()                                             # what one sees in the small reveals and in the empty beds along the pavement: close-grained as it is, it needs no micropolygons
    shy = [SPALL, *map(nick_box, NICKS), *(courses(g, small, x, run, h, seed, luck) for x, run, h, _, seed, luck in FEET)]
    g.rect_wall(x1 - x0, H0, [hole_d, *holes_w, *(tuple(a - (x0 if i % 2 == 0 else 0) for i, a in enumerate(q)) for q in shy)], ms, T(x0, 0, 0))
    relief("HOME_spall", coll, spall_panel(g, loose=small), 1.8, HM)
    for q in NICKS:
        for P, (bk, ed, raw), uv, _, need in spall_panel(g, nick_box(q), q[2], small):
            small.grid(P, bk, uv=uv, mask=need & ~raw); small.grid(P, ed, uv=uv, mask=need & raw)
    small.compact().obj("HOME_reveals", coll, HM)
    # porch reveal: mosaic both cheeks, rendered soffit
    p5, pw = .02, 5 * TILE                                   # how proud the piers stand, and their width: five courses, so the number beside the door clears them
    g.quad((XR, -p5, 0), (XR, PD, 0), (XR, PD, HZ + DH), (XR, -p5, HZ + DH), M("mosaic_porch"))
    g.quad((XL, PD, 0), (XL, 0, 0), (XL, 0, HZ + DH), (XL, PD, HZ + DH), ms)
    g.quad((XR, 0, HZ + DH), (XR, PD, HZ + DH), (XL, PD, HZ + DH), (XL, 0, HZ + DH), M("render_a"))
    for x in (XR - pw / 2, XL + pw / 2):                      # proud piers either side
        g.box((x, -p5 / 2 + .001, (HZ + DH) / 2), (pw - .001, p5, HZ + DH), ms)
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
        water.on_face(coll, f"pane_{'L' if a < 3 else 'R'}", b - a, z1 - z0, "pane", 17 + int(a * 10), HM @ T((a + b) / 2, .085, (z0 + z1) / 2) @ Rx(90), M("rain_on_glass"))      # what he sees the street through
        pane_beads(coll, "L" if a < 3 else "R", b - a, z1 - z0, 17 + int(a * 10), HM @ T((a + b) / 2, .085, (z0 + z1) / 2) @ Rx(90))
        slat = M("blind_wood" if "blind_wood" in bpy.data.materials else "rosewood")      # a square-edged slat is all edge: rosewood's rubbed arrises wore it orange from end to end
        for i in range(int((z1 - z0) / .042 * drop)):           # raised blind, tilted shut towards the room: the street sees the dark tops of the slats and slivers of lamplight between them
            z = z1 - .06 - i * .042
            g.box(((a + b) / 2, .155, z), (b - a - .06, .050, .0042), slat, T(0, .155, z) @ Rx(43) @ T(0, -.155, -z))
        ln = M("rosewood")                                      # room side: timber lining from the steel frame to the wallpaper, and its casing
        for x in (a + .010, b - .010):
            g.box((x, .236, (z0 + z1) / 2), (.020, .148, z1 - z0), ln)
        for z in (z0 + .010, z1 - .010):
            g.box(((a + b) / 2, .236, z), (b - a, .148, .020), ln)
        for x, sx in ((a - .030, -1), (b + .030, 1)):
            g.box((x, .309, (z0 + z1) / 2), (.080, .018, z1 - z0 + .14), ln, bev=.004)
            g.box((x - sx * .022, .317, (z0 + z1) / 2), (.024, .010, z1 - z0 + .08), ln, bev=.003)      # stepped inner architrave bead: catches grain and shadow along the jamb instead of one flat specular bar
        g.box(((a + b) / 2, .309, z1 + .030), (b - a + .14, .020, .080), ln, bev=.004); g.box(((a + b) / 2, .317, z1 + .018), (b - a + .08, .010, .024), ln, bev=.003); g.box(((a + b) / 2, .322, z0 - .012), (b - a + .16, .046, .026), ln, bev=.005)
        for x in (a + .25, (a + b) / 2, b - .25):
            g.cyl((x, .155, z1 - .05), (x, .155, z1 - .06 - (z1 - z0) * drop), .0022, M("cardboard"), 4)
    g.obj("HOME_frontage", coll, HM)
    # corner return and upper floors
    tenement("HOME_up", coll, parts, HM @ T(x0, 0, 0), x1 - x0, 6, M("mosaic_plain"), 5, H0, 3.05, .3, 1.95, True)
    # three stone steps the whole width of the porch, a rail at either end
    st = M("step_stone")
    xa, xb = -W.STEPS[1], -W.STEPS[0]

    def flight(g, a, b):
        for i in range(3):
            z, d, q = HZ * (3 - i) / 3, .30 * (i + 1), .002 * (2 - i)      # each block 2 mm narrower than the one it stands on: no two cheeks in one plane
            g.box(((a + b) / 2, -d / 2 + .031, z / 2 - .004), (b - a - 2 * q, d + .018, z), st, bev=.012)      # the core stands 22 mm behind the face the street sees
            riser(g, a + q, b - q, -d, z - HZ / 3 - .012 if i < 2 else -.012, z - .030, 71 + i)
            g.worn_block(((a + b) / 2, -d + .010, z - .024), (b - a + .008, .06, .048), st, seed=i + int(a * 10), r0=.007, r1=.050, step=.012)
            worn_top(g, a + q + .003, b - q - .003, -d + .036, -d + .317 if i == 0 else -d + .279, z - .0014, 31 + i + int(a * 10), .0024, tracks=[(t, .16) for t in (-.24, .12, .44, .82)])      # the nosing stands a hair proud of the tread behind it and keeps the rain there

    def rail(g, x):                                           # tube handrail
        rb = M("rail_black")
        p = [(x, .0, 1.34), (x, -.10, 1.34), (x, -.20, 1.32), (x, -.82, 1.02), (x, -.92, .97), (x, -.955, .90), (x, -.955, 0)]      # comes down 14 mm clear of the nosing of the bottom step (y -.92)
        g.tube(p, .021, rb, 12)
        g.cyl((x, -.22, 1.31), (x, -.22, HZ - .012), .014, rb, 10); g.cyl((x, -.56, 1.145), (x, -.56, .13), .014, rb, 10)      # both let into the stone: the treads are worn hollow
        g.lathe([(.05, 0), (.045, .012), (.02, .018)], rb, 16, T(x, -.955, 0))
        g.lathe([(.05, -.001), (.05, .0205), (.045, .0325), (.02, .0385)], rb, 24, T(x, .0, 1.34) @ Rx(90))      # its rose, half on the pier and half beside it: deep enough to reach the wall behind (the pier stands 19 mm proud)
    g = Geo()
    flight(g, xa, xb)
    g.box(((XL + XR) / 2, (PD + .05 - .030) / 2, HZ - .0630), (XL - XR, PD + .08, .1140), st, bev=.004)
    worn_top(g, XR + .001, XL - .001, -.029, PD + .040, HZ - .0006, 7, .0052, .008, ((.36, .24), (.10, .15)), (((-.34, .15), (-.22, .10), (-.10, .14), (.02, .05), (.09, .07), (.17, -.03)), ((.47, .28), (.43, .16), (.56, .07), (.61, -.03))))      # the threshold: sixty years of soles, cracked across twice
    g.obj("HOME_steps", coll, HM)
    g = Geo(); rail(g, xa + .075); rail(g, xb - .075); g.obj("HOME_handrails", coll, HM)
    g = Geo()                                                 # where stone and mosaic meet the pavement, and every step the next: nowhere a ruled line
    for x, run, h, w, seed, _ in FEET:
        foot(g, run, h, w, seed, T(x, 0, 0), wall=True)
    foot(g, xb - xa, .012, .016, 11, T(xa, -.894, 0)); foot(g, xb - xa, .007, .010, 12, T(xa, -.594, 0), HZ / 3 - .004, cement=False); foot(g, xb - xa, .007, .010, 13, T(xa, -.294, 0), HZ * 2 / 3 - .004, cement=False)
    foot(g, .92, .014, .016, 14, T(xa, .0, 0) @ Rz(-90)); foot(g, .870, .026, .020, 26, T(xb, -.920, 0) @ Rz(90))
    g.obj("HOME_foot", coll, HM)
    # downpipes, conduits
    g = Geo()
    pc, pr = M("pipe_cream"), M("steel_rust")
    for P, fl in Geo.worn_faces((0, 0, -.004), (.355, .205, .034), 41, .007, .026, .009):      # splash stone under the two pipes by the window, trodden half into the paving
        g.grid(P, M("step_stone"), M=T(1.500, -.165, 0) @ Rz(-3.5) @ Rx(1.2), flip=fl)
    for x, rr, top in ((1.40, .058, 9), (1.60, .034, 9), (-2.225, .055, 9)):
        g.cyl((x, -.10, 0), (x, -.10, top), rr, pc, 18)
        for z in (.35, 1.55, 2.55, 3.7, 5.0):
            g.cyl((x, -.10, z), (x, -.10, z + .13), rr * 1.26, pc, 18); g.cyl((x, -.10, z + .13), (x, -.10, z + .15), rr * 1.36, pr, 18)
            g.box((x, -.04, z + .06), (rr * 3.2, .012, .05), pr)
        pipe_foot(g, x, rr)
        for z in (.35, 1.55):                                 # rust just under the two lower sockets
            g.lathe([(rr * 1.01, 0), (rr * 1.02, .07), (rr, .08)], pr, 18, T(x, -.10, z - .075))
    g.tube([(1.60, -.10, 3.10), (2.0, -.10, 3.10), (3.6, -.10, 3.12), (6, -.10, 3.12)], .022, pc, 10)
    g.tube([(1.40, -.10, 3.42), (3.4, -.10, 3.45), (6, -.10, 3.45)], .034, pc, 12)
    tee(g, 1.40, 3.42, .058, .034, (1,)); tee(g, 1.60, 3.423, .034, .034, (-1, 1)); tee(g, 1.60, 3.10, .034, .022, (1,))      # both branches come off the uprights by the window
    g.lathe([(.0345, -.022), (.0385, -.020), (.0385, .020), (.0345, .022)], pr, 22, T(1.60, -.10, 2.85)); g.cyl((1.600, -.074, 2.8495), (1.664, -.070, 2.8511), .0185, pr, 16)      # and a strapped saddle takes the drain of the air conditioner into the narrow one
    for x in (1.722, 3.05, 4.30, 5.50):
        pipe_clamp(g, x, 3.42 + .015 * min(2.0, x - 1.40), .034); pipe_clamp(g, x + .058, 3.10 + .0125 * min(1.6, max(0, x + .058 - 2.0)), .022)
    for z, s in ((3.3, .3), (2.95, .22), (3.6, .4)):
        cable(g, (-2.2, -.05, z), (-.2, -.04, z + .1), s * .3); cable(g, (-.2, -.04, z + .1), (1.0, -.05, z), s * .4)
        cable_ends(g, z, pr)
    g.obj("HOME_pipes", coll, HM, crease=35)
    run = ((.36, -.24, .12), (.36, -.24, -.02), (.42, -.18, -.05), (.44, -.05, -.10), (-.74, -.05, -.13))      # its drain hugs the wall over the window head (z 2.74) and empties into the downpipe at x 1.60
    inst(parts.get("ac_home", ac_split, run), "HOME_ac", coll, HM @ T(2.36, -.02, 2.98))
    # number, lamp, porch furniture
    digits("408", .215, .020, M("brass_bright"), .058).obj("HOME_no408_facade", coll, HM @ T(-.68, -.004, 1.97) @ S(.96))
    g = Geo()                                                 # balcony batten that carries L_balcony
    b0, b1 = HM.inverted() @ Vector((-1.85, 1.54, 5.38)), HM.inverted() @ Vector((-.25, 1.70, 5.38))
    g.tube([b0, b1], .045, M("plaster_white"), 8)
    for q in (b0.lerp(b1, .2), b0.lerp(b1, .8)):
        g.cyl(q, (q.x, 0, q.z + .1), .012, M("steel_dark"), 6)
    g.obj("HOME_balcony_batten", coll, HM)
    for g, n in zip(gooseneck(), ("HOME_gooseneck", "HOME_gooseneck_bulb")):
        o_ = g.obj(n, coll, HM @ T(-.68, 0, 2.34) @ S(1.35))
        o_.visible_shadow = o_.visible_diffuse = (n == "HOME_gooseneck")
    R = HM @ T(XR, 0, 0) @ Rz(90)                            # plane of the 408-side cheek: local -Y = into the porch
    ym = PD / 2                                               # everything on it hangs on the middle line of the cheek
    prop("industrial_wall_lamp", "HOME_lantern", coll, R @ T(ym, -.052, 2.165), h=.32)
    for i in range(2):                                        # twelve flats, two columns of six between the street edge of the tiles and the door frame
        for j in range(6):
            inst(parts.get(("mb", i * 6 + j), mailbox, .108, .182, i * 6 + j), "HOME_mailbox", coll, R @ T(ym + (i - .5) * .110, 0, 1.955 - .190 * j) @ S(1, .40, 1))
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


# How rain stands on the two windows of the front room (core/water.py SURF, a surface of its own): an hour of it, driven at the glass, beads all over it, small and close, and here and there lets go and runs. From the armchair
# one looks through it 57 to 70 degrees off the square, so every drop is a whole lens (`lens`): what sparkles in it is the street
water.SURF["pane"] = dict(water.SURF["glass"], n=5500, r50=.00135, rmax=.0032, dome=(.55, .68), runs=72.0, rw=(.0007, .0017), lens=True)


THREADS = 130                                                 # rivulets to the metre of pane


def pane_beads(coll, side, w, h, seed, M_):
    """The finer rain between the drops of core/water.py: pinheads that drift into loose swarms, none of them in a drop or a run that is already there, and the threads the last runs have left: hair-thin
    rivulets down the pane, torn here and there. Rather more than one in four ends in a tear a couple of millimetres across, and beads no bigger than a pinhead are strung along some of them: that is where the neon catches."""
    r = np.random.default_rng(seed + 400)
    v, _, info = water.rain_mesh(w, h, "pane", seed)          # the very mesh on_face has just laid: 25 points a drop, crown last
    n = info["drops"]
    D, R_ = v[-25 * n:].reshape(n, 25, 3)[:, 24, :2], info["rad"]
    runs_ = v[:-25 * n, :2]
    m = int(3000 * w * h)
    x, y = r.uniform(-w / 2 + .055, w / 2 - .055, m), r.uniform(-h / 2 + .055, h / 2 - .055, m)
    rad = np.clip(.00100 * np.exp(r.normal(0, .42, m)), .0006, .0022)
    swarm = np.sin(9.1 * x + 2.3 * np.sin(5.3 * y + seed)) * np.sin(7.7 * y + 1.9 * np.sin(6.1 * x)) + r.normal(0, .55, m)
    keep, cell, grid = swarm > -.35, .012, {}
    put = lambda px, py, q: grid.setdefault((int(px // cell), int(py // cell)), []).append((px, py, q))
    for (px, py), q in zip(D, R_):
        put(px, py, q)
    for px, py in runs_[::3]:
        put(px, py, .0018)
    P, F, o, rims, strips = [], [], 0, {6: [], 8: []}, []
    a = np.linspace(0, 2 * math.pi, 6, endpoint=False)
    for i in np.argsort(-rad):
        if not keep[i]:
            continue
        c = int(x[i] // cell), int(y[i] // cell)
        if any((x[i] - u) ** 2 + (y[i] - t) ** 2 < (rad[i] + q) ** 2 for g0 in (-1, 0, 1) for g1 in (-1, 0, 1) for u, t, q in grid.get((c[0] + g0, c[1] + g1), ())):
            continue
        put(x[i], y[i], rad[i])
        dome, sag_ = r.uniform(.42, .60), min(1.0, rad[i] / .0020) ** 2 * r.uniform(.4, 1.3)      # the big ones hang
        for k, z in ((1.0, .0), (.66, .64)):
            P.append(np.stack([x[i] + rad[i] * k * np.cos(a), y[i] + rad[i] * k * np.sin(a) * (1 + sag_ * (np.sin(a) > 0)) - rad[i] * sag_ * .3 * z, np.full(6, .0004 + rad[i] * dome * z)], -1))
        rims[6].append(P[-2]); P.append(np.array([(x[i], y[i] - rad[i] * sag_ * .3, .0004 + rad[i] * dome)]))
        F += [(o + j, o + (j + 1) % 6, o + 6 + (j + 1) % 6, o + 6 + j) for j in range(6)] + [(o + 6 + j, o + 6 + (j + 1) % 6, o + 12) for j in range(6)]
        o += 13
    ring = np.linspace(0, 2 * math.pi, 9)[:-1]

    def lens(px, py, q, dome, tall):
        """One standing drop: round below, drawn out `tall` times as far above, its belly low."""
        nonlocal o
        cs, sn = np.cos(ring), np.sin(ring)
        for k, z in ((1.0, .0), (.77, .49), (.43, .86)):
            P.append(np.stack([px + q * k * cs * (1 - .16 * (tall - 1) * np.maximum(sn, 0) ** 2), py + q * k * sn * np.where(sn > 0, tall, 1) - q * .16 * z * (tall > 1.2), np.full(8, .0004 + q * dome * z)], -1))
        rims[8].append(P[-3]); P.append(np.array([(px, py - q * .16 * (tall > 1.2), .0004 + q * dome)]))
        F.extend([(o + 8 * l + j, o + 8 * l + (j + 1) % 8, o + 8 * l + 8 + (j + 1) % 8, o + 8 * l + 8 + j) for l in (0, 1) for j in range(8)] + [(o + 16 + j, o + 16 + (j + 1) % 8, o + 24) for j in range(8)])
        o += 25
    r = np.random.default_rng(seed + 900)
    foot_, tall_ = -h / 2 + .055, h - .11
    for _ in range(int(THREADS * w)):                          # threads: no two of a length, and hardly two that stop at one height
        x0, top, u = r.uniform(-w / 2 + .055, w / 2 - .055), foot_ + tall_ * r.uniform(.10, 1.0), r.random()
        l = r.uniform(.05, .15) if u < .30 else .10 + r.exponential(.22) if u < .84 else r.uniform(.45, .95)
        if l > top - foot_:
            l = (top - foot_) * r.uniform(.45, 1.0)
        n_ = max(6, int(l / .008))
        t = np.linspace(0, 1, n_)
        fat = r.uniform(.00095, .00125) if r.random() < .20 else r.uniform(.00034, .00085)      # one in five still carries water
        half = fat * (.62 + .38 * t) * np.clip(1 + .45 * np.interp(t, np.linspace(0, 1, n_ // 4 + 2), r.normal(0, 1, n_ // 4 + 2)), .15, 1.7) * np.minimum(1, np.minimum(t * 5, (1 - t) * 14) + .02)
        c = x0 + np.cumsum(r.normal(0, .00024, n_)) + .0011 * np.sin(np.cumsum(r.normal(0, .22, n_)))
        P.append(np.stack([c[:, None] + half[:, None] * np.array((-1, -.55, .55, 1)), np.repeat((top - l * t)[:, None], 4, 1), .0003 + half[:, None] * np.array((0, .46, .46, 0))], -1))
        strips.append(P[-1][:, (3, 0)]); P[-1] = P[-1].reshape(-1, 3)
        F += [(o + 4 * i + k, o + 4 * i + k + 4, o + 4 * i + k + 5, o + 4 * i + k + 1) for i in range(n_ - 1) for k in range(3)]
        o += 4 * n_
        if r.random() < .28:                                  # it has stopped, and hangs there as a small heavy tear
            lens(c[-1], top - l, r.uniform(.0011, .0018), r.uniform(.46, .60), r.uniform(1.7, 2.5))
        if r.random() < .50:                                  # and what it left behind has drawn together into beads, a hand's breadth apart
            z = r.exponential(.05)
            while z < l - .012:
                lens(np.interp(z / l, t, c) + r.normal(0, .0002), top - z, r.uniform(.0006, .0010), r.uniform(.40, .56), r.uniform(1.0, 1.35)); z += .012 + r.exponential(.048)
    line = runs_[3::7]                                        # the middle of every run of core/water.py, top to bottom
    for i in np.nonzero(r.random(len(line)) < .020)[0]:
        lens(*line[i], r.uniform(.0007, .0010), r.uniform(.55, .75), r.uniform(1.0, 1.3))
    g = Geo(); g.add(np.concatenate(P), F, M("rain_on_glass"), None, True)
    for m_, q in rims.items():                                # and under every one of them, where it wets the pane, its flat side
        g.add(*water.soles(strips if m_ == 8 else [], np.array(q)), M("rain_on_glass"), None, True)
    q = g.obj(f"RAIN_beads_{side}", coll, M_, crease=180)
    q.visible_shadow = False
    return q


BOLECTION = ((-.0150, .0212), (-.0150, .0326), (-.0142, .0334), (-.0092, .0334), (-.0085, .0327), (-.0085, .0292),                      # foot let into the paint of the stile, square outer fillet, the step down off it
             (-.0072, .0268), (-.0052, .0253), (-.0028, .0247), (-.0004, .0251), (.0016, .0264), (.0030, .0285),                               # the cove, 9 mm under the fillet: what the hall lamps cannot reach
             (.0030, .0340), (.0040, .0364), (.0056, .0374), (.0078, .0375), (.0098, .0367), (.0118, .0350),                                   # a sharp arris, then the crown: 14.5 mm proud of the leaf
             (.0144, .0312), (.0172, .0268), (.0200, .0234), (.0226, .0215), (.0250, .0208),                                                   # and its long ogee down towards the panel
             (.0288, .0208), (.0294, .0202), (.0294, .0126), (.0318, .0126), (.0318, .0070))                                                   # inner fillet, quirk, and the last edge bedded in the panel


GLAZING = ((-.0120, .0212), (-.0120, .0252), (-.0114, .0259), (-.0080, .0259), (-.0073, .0252), (-.0073, .0240),      # what holds the pane, section as above: a flat fillet lapped over the stile
           (-.0060, .0240), (-.0055, .0258), (-.0040, .0275), (-.0014, .0283), (.0010, .0276), (.0027, .0259), (.0034, .0240), (.0034, .0208),      # a quirk, a round bead, and a square step down from it
           (.0064, .0208), (.0070, .0216), (.0086, .0216), (.0110, .0190), (.0136, .0143), (.0152, .0103), (.0156, .0072))      # the splayed bead itself: a narrow flat, then the bevel down to the glass
PUTTY = ((.0148, .0112), (.0166, .0084), (.0184, .0058), (.0196, .0042), (.0200, .0024))      # four millimetres of old putty between the paint and the glass


def bolection(g, a, b, za, zb, side, mat, prof=BOLECTION):
    """A planted panel moulding, mitred at its four corners, on the face `side` (-1, 1) of the leaf. `prof` is its section: how far in from the edge of the opening (negative: lapped over stile and rail), how far
    out from the middle of the leaf. Every step in it is a real one, so the lamps of the hall draw the fillet and the crown as two bright lines and leave the cove between them black."""
    P = [[(x + sx * u, side * y, z + sz * u) for u, y in prof] for x, sx, z, sz in ((a, 1, za, 1), (b, -1, za, 1), (b, -1, zb, -1), (a, 1, zb, -1))]
    g.grid(P, mat, closed_u=True, flip=side < 0)


def leaf_mesh(w):
    """Bottle-green ledged door: hammered, diamond-rolled frosted light over a fielded panel.
    Hinge edge at x=0, leaf runs along +X, outside face -Y. No handle or knob:
    only the rim lock plate and hinges (the camera never shows anyone touching it)."""
    g = Geo()
    h, t = DH - .06, .046
    d, br = M("door_green"), M("brass_bright")
    st, z0, z1 = .125, 1.16, h - .16
    for x in (st / 2, w - st / 2):
        g.box((x, 0, h / 2), (st, t, h), d, bev=.004)
    for z, k in ((0, .24), (.92, .24), (h - .16, .16)):
        g.box((w / 2, 0, z + k / 2), (w - 2 * st + .004, t * .97, k), d, bev=.003)
    a, b = st, w - st
    g.box(((a + b) / 2, 0, .58), (b - a, .016, .68), d); g.box(((a + b) / 2, 0, .58), (b - a - .12, .034, .56), d, bev=.012)
    for s_ in (-1, 1):                                        # both faces: a stepped bolection round the panel, and round the pane a stepped and bevelled glazing bead, both painted with the leaf; only the putty is dark (`seat_dark`: any flat brown-black)
        bolection(g, a, b, .24, .92, s_, d); bolection(g, a, b, z0, z1, s_, d, GLAZING); bolection(g, a, b, z0, z1, s_, M("seat_dark"), PUTTY)
    g.box((w / 2, 0, -.004), (w - .012, .014, .014), M("bag_black"))      # brush seal
    wi = M("wire_steel")                                      # welded safety wire, 1.45 mm thick: tall diamonds, a dozen across the pane, drawn taut and welded where they cross, one net rolled into the pane just under its face
    for sl in (.74, -.74):
        lo, hi = a - max(0, sl) * z1 + min(0, sl) * 0, b + max(0, -sl) * z1
        c_ = min(x_ - sl * z_ for x_ in (a, b) for z_ in (z0, z1)); c1 = max(x_ - sl * z_ for x_ in (a, b) for z_ in (z0, z1))
        n_ = 0
        while c_ < c1:
            zz = np.linspace(z0, z1, int((z1 - z0) / .018) + 1)
            xx = c_ + sl * zz + .00045 * np.sin(zz * 21 + n_ * 1.7)      # as true as wire stays between the rollers: half a millimetre either way
            ok = (xx > a + .001) & (xx < b - .001)
            if ok.sum() > 2:
                g.tube([(x_, .0015 if sl > 0 else .0010, z_) for x_, z_ in zip(xx[ok], zz[ok])], .000725, wi, 6, caps=False)      # both ways of the net at very nearly one depth, 1.3 mm of glass left over the outer strand
            c_ += .062; n_ += 1
    for s_ in (-1, 1):                                        # rim lock: a cast case gone brown, a pressed plate let into it, four slotted screws, the keyhole and the night latch worn bright by sixty years of keys
        x, y, rb = w - .062, s_ * t / 2, M("brass")
        turn = lambda px, py, pz: T(px, py, pz) @ Rx(-90 * s_)
        g.box((x, y + s_ * .0085, 1.02), (.070, .017, .135), br, bev=.0032, seg=3); g.box((x, y + s_ * .0178, 1.02), (.054, .0026, .117), br, bev=.0009)
        for sx in (-1, 1):
            for sz in (-1, 1):
                q = turn(x + sx * .0205, y + s_ * .0190, 1.02 + sz * .0515)
                g.lathe([(.0043, 0), (.0040, .0010), (.0030, .0015), (.0001, .0017)], rb, 12, q); g.box((0, 0, .0017), (.0070, .0009, .0005), M("trim_black"), q @ Rz(37 * sx + 20 * sz))
        g.lathe([(.0135, 0), (.0130, .0018), (.0108, .0022), (.0104, .0016), (.0001, .0016)], rb, 24, turn(x, y + s_ * .0190, 1.045)); g.box((x, y + s_ * .0206, 1.045), (.0013, .0006, .0085), M("trim_black"))      # the cylinder of the night latch: flush, a slit in a disc
        g.lathe([(.0085, 0), (.0080, .0016), (.0052, .0020)], rb, 18, turn(x, y + s_ * .0190, .988) @ S(1, 1.55, 1)); g.box((x, y + s_ * .0194, .985), (.0034, .0012, .0125), M("trim_black")); g.lathe([(.0032, 0), (.0001, .0002)], M("trim_black"), 12, turn(x, y + s_ * .0200, .9925))
    for z in (.26, 1.08, h - .24):
        g.cyl((-.006, -.030, z - .06), (-.006, -.030, z + .06), .0095, br, 12); g.box((.011, -t / 2 - .002, z), (.022, .004, .11), br)
    return g.mesh(f"door_leaf_408_{round(w * 1000)}", 30)


def leaf_glass(name, coll, w):
    """The frosted pane of the leaf, an object of its own: it hangs in the leaf and turns with it, but it does not hold the light back. The wood, the beads and the wire net do."""
    a, b, z0, z1 = .125, w - .125, 1.16, DH - .22             # the daylight opening of leaf_mesh()
    g = Geo()
    g.box(((a + b) / 2, 0, (z0 + z1) / 2), (b - a, .007, z1 - z0), M("door_glass"))
    o = g.obj(name, coll)
    o.visible_shadow = False
    return o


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


def swing():
    """Degrees the leaf stands open on every frame: 45 kg of timber on dry hinges. The latch gives and it hangs there a moment, gathers way, runs a little past its rest and settles back; going home
    it starts by itself, is let fall the last of the way, and knocks once against its stop."""
    OPEN = ((421, 0), (422, 0), (424, .9), (427, 1.5), (432, 6.2), (438, 25.0), (445, 56.0), (452, 83.5), (457, 94.4), (460, W.SWING + 1.8), (464, W.SWING - .3), (467, W.SWING), (1547, W.SWING))
    SHUT = ((1547, W.SWING), (1555, 92.5), (1565, 84), (1580, 58), (1595, 22), (1605, 1.2), (1607, 0), (1609, .65), (1612, 0), (1800, 0))

    def through(keys, f):                                     # monotone cubic (Fritsch and Carlson): it passes every key and overshoots none
        x, y = np.array(keys, float).T
        h, d = np.diff(x), np.diff(y) / np.diff(x)
        w0, w1 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        same = d[:-1] * d[1:] > 0
        k = np.zeros(len(x))
        k[1:-1][same] = ((w0 + w1)[same] / (w0[same] / d[:-1][same] + w1[same] / d[1:][same]))
        i = np.clip(np.searchsorted(x, f, side="right") - 1, 0, len(h) - 1)
        t = (f - x[i]) / h[i]
        return y[i] * (1 + 2 * t) * (1 - t) ** 2 + k[i] * h[i] * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + k[i + 1] * h[i] * t * t * (t - 1)
    f = np.arange(1., W.FRAMES + 1)
    a = np.where(f < 421, 0, np.where(f < 1547, through(OPEN, f), through(SHUT, f)))
    g = np.exp(-.5 * (np.arange(-3, 4) / .7) ** 2)
    a = np.convolve(np.pad(a, 3, mode="edge"), g / g.sum(), mode="valid")
    a[:421] = a[1612:] = 0                                    # shut is shut; open settled dead-still before f470 (i04)
    return a


def doors(coll):
    """The green leaf on the interior-left jamb, opening by itself, and the frame it shuts into: two jambs that fill the reveal from cheek to cheek, a stop
    all round, a head, and a moulded architrave on the wallpaper. Shut, there is no gap anywhere for the street to shine through."""
    fr = Geo()
    f, fg = M("rosewood"), M("frame_green")
    h, xj = DH - .02, W.JAMB + .003
    for a, b in ((XR - .008, TIP - .001), (xj, XL + .008)):  # each jamb is let 8 mm into its tiled cheek
        fr.box(((a + b) / 2, PD + .0420, HZ + h / 2), (b - a, .0930, h), fg, bev=.004)      # flush with the plaster: the paper runs over their joint, the architrave over the edge of the paper
    fr.box((xj - .006, PD + .021, HZ + h / 2 - .001), (.046, .022, h - .004), fg, bev=.002); fr.box((TIP + .008, PD + .021, HZ + h / 2 - .001), (.040, .022, h - .004), fg, bev=.002)      # stops: the leaf shuts against them
    fr.box((W.JAMB - W.LEAF / 2, PD + .0205, HZ + h - .040), (W.LEAF - .010, .021, .050), fg, bev=.002)
    fr.box(((XL + XR) / 2, PD + .0415, HZ + h + .003), (XL - XR + .012, .091, .046), fg, bev=.004)      # head, 4 mm over the leaf
    y, x0, x1 = PD + .088, TIP - .003, xj + .030
    for x in (x0 - .065, x1 + .065):                          # moulded architrave on the room side; each layer butts under the same layer of the head, so no two faces share a plane
        for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
            top = h + .056 - w_ / 2
            fr.box((x, y + t_ / 2, HZ + top / 2), (w_, t_, top), f, bev=.005)
    for w_, t_ in ((.13, .022), (.09, .034), (.03, .044)):
        fr.box(((x0 + x1) / 2, y + t_ / 2, HZ + h + .055), (x1 - x0 + .26, t_, w_), f, bev=.005)
    fr.obj("HOME_doorframe", coll, HM)
    pin = (-.006, -.030)                                      # the knuckles of leaf_mesh(): the leaf turns on them, on its room side, and so swings clear of its own jamb
    post, hinge = (bpy.data.objects.new(n, None) for n in ("DOOR_main_jamb", "DOOR_main_hinge"))
    post.matrix_world = HM @ T(W.JAMB, PD + .060, HZ + .016) @ Rz(180) @ T(*pin, 0)
    coll.objects.link(post); coll.objects.link(hinge)
    hinge.parent = post
    o = bpy.data.objects.new("DOOR_main", leaf_mesh(W.LEAF))
    coll.objects.link(o)
    o.parent, o.location = hinge, (-pin[0], -pin[1], 0)
    leaf_paint("DOOR_paint", coll, W.LEAF).parent = o
    leaf_glass("DOOR_glass", coll, W.LEAF).parent = o
    key(hinge, "rotation_euler", [(f + 1, (0, 0, -math.radians(d))) for f, d in enumerate(swing())], "LINEAR")


def storm_panel(coll):
    """Glazed green lining on the left cheek: the old outer leaf, folded back and screwed shut."""
    g = Geo()
    d, fr = M("door_green_b"), M("frame_green")
    w, h, t = .395, DH - .03, .040                            # local: X along the cheek from the street edge, -Y into the porch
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
    m = HM @ T(XL - .002, -.030, HZ + .012) @ Rz(90) @ S((PD + .025) / w, -1, 1)      # built narrow to suit the reveal: the paint still knows where its joinery is
    g.obj("HOME_storm_panel", coll, m)


def build(coll):
    parts = Parts()
    frontage(coll, parts)
    doors(coll)
    storm_panel(coll)
