"""Far side of the street: Kam Wah Cafe, siu mei shop, the pawn alley, Wing On
Dispensary, Golden Dragon and the receding tenements and towers."""
import math, random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S
from core.kit import Parts, cable, place, shopfront, sign, tenement
from core.mats import M

Y = W.WALL_F


def pier(g, x0, x1, h=3.55, mat="render_a", y=Y):
    g.box(((x0 + x1) / 2, y + .10, h / 2), (x1 - x0, .24, h), M(mat), bev=.015)


def awning(g, x0, x1, z0, y0, z1, y1, mat, stripes=0, drop=.0, sag=.05, seed=0, scallop=0.0):
    """Sagging canvas canopy from wall line (y0,z0) to front bar (y1,z1), plus a
    valance of height `drop`. UV.x counts stripe pairs."""
    r = random.Random(seed)
    nx, ny = max(24, int((x1 - x0) * 14)), 14
    ph = r.uniform(0, 6)
    P, uv = [], []
    for i in range(nx + 1):
        t = i / nx
        row, ur = [], []
        for j in range(ny + 1):
            s = j / ny
            sg = sag * math.sin(math.pi * s) * (.6 + .4 * abs(math.sin(t * math.pi * 3))) + .018 * math.sin(t * 40 + 3 * s + ph) * s + .014 * math.sin(t * 17 + ph) * s
            row.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * s, z0 + (z1 - z0) * s - sg))
            ur.append((t * stripes, s))
        P.append(row); uv.append(ur)
    g.grid(P, M(mat), uv=uv)
    if drop:
        d = 1 if y1 > y0 else -1
        V, uv = [], []
        for i in range(nx + 1):
            t = i / nx
            x, y, z = P[i][-1]
            sc = scallop * abs(math.sin(t * math.pi * max(1, stripes)))
            V.append([(x, y + d * (.012 + .022 * math.sin(t * 52 + ph) * s), z - (drop - sc) * s) for s in np.linspace(0, 1, 6)])
            uv.append([(t * stripes, s) for s in np.linspace(0, 1, 6)])
        g.grid(V, M(mat), uv=uv)


def cafe(coll, parts):
    x0, x1 = -9.6, -4.72
    shopfront("CAFE_front", coll, T(x0, Y + .02, 0), x1 - x0, 2.75, 3.0, "cafe", 3)
    g = Geo()
    pier(g, x0 - .5, x0); pier(g, x1, x1 + .22)
    g.box(((x0 + x1) / 2, Y + .1, 3.7), (x1 - x0 + .4, .24, 1.8), M("render_dark"))
    aw = (4.12, Y - .03, 3.44, Y - 1.20)                      # weathered canvas on scissor irons, straight under the fascia
    awning(g, x0 - .55, x1 + .18, *aw, "tarp_red", 9, .13, .11, 1, .05)
    for x in (x0 - .5, (x0 + x1) / 2, x1 + .12):
        g.tube([(x, Y, 3.30), (x, aw[3] + .02, aw[2] - .02)], .016, M("steel_dark"), 6)
        g.tube([(x, Y + (aw[3] + .02 - Y) * t, 3.93 + (aw[2] - .02 - 3.93) * t - .042 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)], .014, M("steel_dark"), 6)      # forged to the belly of the wet canvas: a straight iron came up through it, 39 mm in the middle one
    g.cyl((x0 - .55, aw[3], aw[2] - .01), (x1 + .18, aw[3], aw[2] - .01), .02, M("steel_dark"), 8)
    # neon frame round the maroon fascia
    zc, yy = 2.94, Y - 1.17                                    # hung from the awning bar, as in a real cha chaan teng
    xm, k_ = -6.46, .76
    a, b = xm - 2.39 * k_, xm + 2.39 * k_
    g.tube([(a, yy - .05, zc - .555 * k_), (b, yy - .05, zc - .555 * k_), (b, yy - .05, zc + .555 * k_), (a, yy - .05, zc + .555 * k_)], .011, M("neon_gold"), 7, closed=True)
    for x in (xm - 1.5, xm, xm + 1.5):                       # hanger straps, each turned forward under the canvas to the awning bar: their ends used to stand up through the cloth
        g.box((x, yy + .08, zc + .4155), (.03, .02, .111), M("steel_dark")); g.box((x, (yy + .103 + aw[3]) / 2, zc + .465), (.03, yy + .077 - aw[3], .012), M("steel_dark"))
    for i in range(5):                                       # downlights under the fascia
        x = x0 + .5 + i * 1.0
        g.lathe([(.05, .05), (.055, 0), (.0001, .0)], M("bulb_far"), 12, T(x, Y - .55, 2.90))
    g.obj("CAFE_dressing", coll)
    o = place(sign("kamwah_fascia", .14).mesh("sign_kamwah_fascia", 35), "SIGN_kamwah_fascia", coll, (xm, yy, zc), -90)
    o.matrix_world = o.matrix_world @ S(k_)


BIRDS = {  # height below the hook, half its width, how far the breast stands out, the back; then: wing root, thigh, how thick its legs are, how deep the cleft of the breast (minus: a keel)
    "duck": ((0, -.03, -.09, -.15, -.20, -.27, -.35, -.42, -.48, -.53, -.555), (.011, .021, .018, .020, .040, .064, .074, .072, .056, .030, .010), (.011, .020, .017, .024, .050, .074, .078, .064, .044, .022, .008), (.011, .019, .016, .018, .030, .043, .048, .050, .045, .030, .010), -.215, -.400, .85, -.05),
    "goose": ((0, -.03, -.10, -.18, -.25, -.33, -.42, -.50, -.57, -.62, -.65), (.012, .024, .020, .021, .048, .078, .090, .086, .066, .036, .012), (.012, .022, .019, .026, .058, .090, .094, .078, .054, .028, .010), (.012, .021, .018, .020, .036, .052, .058, .060, .054, .036, .012), -.265, -.475, 1.05, -.04),
    "chicken": ((0, -.025, -.06, -.09, -.13, -.18, -.24, -.30, -.35, -.39, -.41), (.010, .019, .020, .030, .062, .084, .088, .080, .062, .034, .012), (.010, .018, .020, .034, .066, .084, .078, .060, .042, .024, .010), (.010, .018, .018, .022, .038, .050, .054, .054, .046, .030, .010), -.135, -.275, 1.10, .13)}


def limb(g, P, R, mt, m=T(), n=26, sides=14):
    """A tube through P with radii R that bends where flesh bends: no corner at the points it was drawn with."""
    P, R = np.asarray(P, float), np.asarray(R, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, l[-1], n)
    Q = np.stack([np.interp(t, l, P[:, i]) for i in range(3)] + [np.interp(t, l, R)], 1)
    for _ in range(max(2, n // 6)):
        Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
    g.tube(Q[:, :3], list(Q[:, 3]), mt, sides, M=m)


def bird(g, m, kind, mt, dark, r, k=1.0):
    """One bird on its hook, neck up, breast to -Y: two lobes or a keel, folds of loose skin under the wings and where the thighs begin, wings folded against it, legs tucked in or hanging as they please. Its colour (`mt`) is its cook's; the tips
    and the neck are darker (`dark`)."""
    Z_, W_, F_, B_, wing, thigh, leg, cleft = BIRDS[kind]
    p = [r.uniform(0, 6.28) for _ in range(5)]; lean = r.uniform(-.05, .05); fat = r.uniform(.92, 1.08)
    P = []
    t = np.linspace(0, len(Z_) - 1, 45)
    for z, w, f, b in zip(*(np.interp(t, np.arange(len(Z_)), v) for v in (Z_, W_, F_, B_))):
        row, on = [], math.exp(-((z - wing * 1.45) / (.30 * abs(Z_[-1]))) ** 2)
        for a in np.linspace(0, 2 * math.pi, 33):
            c, q = math.cos(a), math.sin(a)
            d = -cleft * on * math.exp(-((a - math.pi / 2) / .24) ** 2) + .045 * on * math.sin(3 * a + p[0] + 9 * z) + .028 * on * math.sin(5 * a - 22 * z + p[1])      # lobes
            d += .035 * math.sin(150 * z + 2.5 * math.sin(2 * a + p[2])) * math.exp(-((z - thigh) / .05) ** 2) * abs(c)      # loose skin over the thigh
            row.append(((w * c * fat + lean * z * .4) * (1 + d), -(f if q > 0 else b) * q * fat * (1 + d), z + .006 * math.sin(a + p[3]) * on))
        P.append(row)
    P = np.array(P) * k; i = 14
    g.grid(P[:i + 1], dark if kind != "chicken" else mt, M=m); g.grid(P[i:], mt, M=m)
    w0 = float(np.interp(-wing, [-v for v in Z_], W_)) * fat
    for s_ in (-1, 1):
        o = r.uniform(.0, .016)
        limb(g, np.array([(s_ * w0 * .92, .004, wing), (s_ * (w0 + .026 + o), .008, wing - .052), (s_ * (w0 + .030 + o), -.010, wing - .105), (s_ * (w0 + .012 + o), -.026, wing - .150), (s_ * (w0 - .004 + o), -.030, wing - .185)]) * k, [q * k for q in (.017, .023, .018, .013, .004)], mt, m)
        w1 = float(np.interp(-thigh, [-v for v in Z_], W_)) * fat; o, l = r.uniform(-.012, .014), r.uniform(.90, 1.08)
        L = np.array([(s_ * w1 * .55, -.012, thigh), (s_ * (w1 * .80 + o), -.022, thigh - .058 * l), (s_ * (w1 * .72 + o), -.022, thigh - .118 * l), (s_ * (w1 * .56 + o * 1.4), -.016, thigh - .178 * l), (s_ * (w1 * .50 + o * 1.8), -.012, thigh - .206 * l)]) * k
        limb(g, L[:4], [q * leg * k for q in (.028, .038, .024, .0100)], mt, m); limb(g, L[3:], [.0098 * leg * k, .0125 * leg * k], dark, m, 6, 8)
    if kind != "chicken":                                     # the head, bent over the hook
        limb(g, np.array([(0, 0, -.022), (.012, -.014, .016), (.034, -.026, .024), (.058, -.034, .012), (.078, -.038, .002)]) * k, [q * k for q in (.020, .018, .019, .010, .004)], dark, m, 14, 10)


def strips(g, x, y, z, r, k=1.0):
    """Char siu on one hook: three or four strips of shoulder, thick and thin where the muscle was, each twisted its own way, glazed, the thin end burnt."""
    for q in range(n := r.choice((3, 3, 4))):
        l, w, tw, p = r.uniform(.30, .47) * k, r.uniform(.019, .029) * k, r.uniform(-1.6, 1.6), [r.uniform(0, 6.28) for _ in range(4)]
        x_ = x + (q - (n - 1) / 2) * r.uniform(.036, .046); P, mt = [], M(r.choice(("charsiu", "charsiu", "roast_dark")))
        for t in np.linspace(0, 1, 27):
            a = w * (.42 + .58 * math.sin(math.pi * min(1, t * .92 + .10)) ** .6) * (1 + .11 * math.sin(6.5 * t + p[0]) + .09 * math.sin(17 * t + p[1]) + .06 * math.sin(41 * t + p[3])); b = a * (.44 + .08 * math.sin(6 * t + p[2]))
            c = np.array((x_ + .012 * math.sin(4.5 * t + p[3]), y + .010 * math.cos(5 * t + p[0]), z - l * t)); e = .5 * tw * t + p[2]
            P.append([c + np.array((math.cos(e) * a * math.cos(v) - math.sin(e) * b * math.sin(v), math.sin(e) * a * math.cos(v) + math.cos(e) * b * math.sin(v), .004 * math.sin(3 * v + 9 * t))) for v in np.linspace(0, 2 * math.pi, 15)])
        P = np.array(P); i = 22
        g.grid(P[:4], M("rail_wood")); g.grid(P[3:i + 1], mt); g.grid(P[i:], M("rail_wood"))


def siumei(coll, parts):
    x0, x1 = -4.42, -3.02
    g = Geo()
    pier(g, x0 - .1, x0); pier(g, x1, x1 + .12)
    st, gl = M("stainless"), M("win_shop")
    g.box(((x0 + x1) / 2, Y + .10, .50), (x1 - x0, .5, 1.0), st, bev=.01)
    g.quad((x0, Y + 1.6, 0), (x1, Y + 1.6, 0), (x1, Y + 1.6, 3.2), (x0, Y + 1.6, 3.2), M("room_wall"), ((0, 0), (1.4, 0), (1.4, 3.2), (0, 3.2)))
    for x, s in ((x0, 1), (x1, -1)):
        q = [(x, Y, 0), (x, Y + 1.6, 0), (x, Y + 1.6, 3.2), (x, Y, 3.2)]
        g.quad(*(q if s < 0 else q[::-1]), M("room_wall"))
    g.quad((x0, Y, 2.62), (x0, Y + 1.6, 2.62), (x1, Y + 1.6, 2.62), (x1, Y, 2.62), M("ceiling"))
    g.box(((x0 + x1) / 2, Y + .10, 3.60), (x1 - x0 + .3, .26, 2.05), M("render_dark"))
    for z in (1.02, 2.55):
        g.box(((x0 + x1) / 2, Y - .14, z), (x1 - x0, .04, .05), M("alu"))
    for i in range(4):
        g.box((x0 + (x1 - x0) * i / 3, Y - .14, 1.78), (.035, .04, 1.5), M("alu"))
    g.quad((x0, Y - .15, 1.02), (x1, Y - .15, 1.02), (x1, Y - .15, 2.55), (x0, Y - .15, 2.55), gl)
    g.cyl((x0, Y + .12, 2.42), (x1, Y + .12, 2.42), .012, st, 8); g.cyl((x0, Y + .33, 2.29), (x1, Y + .33, 2.29), .012, st, 8)
    r = random.Random(2)
    wt = M("tile_white")                                      # tiled back wall bounces the window light through the meat
    g.quad((x0, Y + .52, 1.0), (x1, Y + .52, 1.0), (x1, Y + .52, 2.6), (x0, Y + .52, 2.6), wt, ((0, 0), (1.4, 0), (1.4, 1.6), (0, 1.6)))
    ro, ck = M("roast"), M("roast_dark")
    yy = Y + .10
    c_ = random.Random(77)                                    # dice of its own; no two on a rail alike in kind, size, height or colour next to each other
    LOOK = {"d": ("duck", "rail_wood", "rail_wood"), "D": ("duck", "roast_dark", "rail_wood"), "g": ("goose", "roast", "rail_wood"), "k": ("chicken", "cab_lining", "border_ochre"), "y": ("chicken", "border_ochre", "roast")}
    for ks, xa, step, g.M, r_ in (("dcgpkcD", .13, .19, T(), r), ("cycdpcgc", .10, .172, T(0, .21, -.13), random.Random(5))):      # a second rail hangs behind the first, a hand lower, and fills its gaps
        for i, k in enumerate(ks):                            # ducks, geese, poached and soy chicken, char siu, crispy pork
            x, turn, lo = x0 + xa + i * step, r_.uniform(-30, 30) if k in "dDgky" else 0, c_.uniform(0, .045)
            g.tube([(x, yy, 2.45), (x + .012, yy, 2.37), (x - .012, yy, 2.31 - lo)], .005, st, 5)
            if k in LOOK:
                kind, a, b = LOOK[k]
                bird(g, T(x, yy, 2.30 - lo) @ Rz(turn) @ Rx(c_.uniform(-4, 4)), kind, M(a), M(b), c_, c_.uniform(.88, 1.04))
            elif k == "c":
                strips(g, x, yy, 2.30 - lo, c_)
            else:                                             # a slab of belly, blistered skin to the street, its lower edge as the knife left it
                p, w, l = [c_.uniform(0, 6.28) for _ in range(3)], .074, c_.uniform(.36, .46)
                U, V = np.linspace(-1, 1, 25), np.linspace(0, 1, 41)
                low = lambda u: l + .016 * math.sin(3 * u + p[0]) + .008 * math.sin(9 * u + p[1])
                edge = lambda u, v: max(0, 1 - abs(u) ** 7) ** .5 * max(0, 1 - abs(2 * v - 1) ** 13) ** .5
                g.grid([[(x + w * u * (1 + .035 * math.sin(6 * v + p[2])), yy - .026 * edge(u, v) - .0045 * abs(math.sin(23 * u + 5 * math.sin(9 * v)) * math.sin(31 * v + 4 * math.sin(5 * u))) * edge(u, v), 2.29 - lo - low(u) * v) for v in V] for u in U], M("steamer_rim"), flip=True)
                g.grid([[(x + w * u * (1 + .035 * math.sin(6 * v + p[2])), yy + .030 * edge(u, v) * (1 + .10 * math.sin(26 * v)), 2.29 - lo - low(u) * v) for v in V] for u in U], M("charsiu"))
    g.M = T()
    for i in range(5):
        g.lathe([(.0001, 0), (.13, 0), (.15, .045), (.14, .045), (.12, .01)], st, 20, T(x0 + .15 + i * .28, Y - .0, 1.04))
        for q in range(9):
            g.lathe([(.0001, .03), (.022, .02), (.026, 0), (.0001, -.01)], M("roast"), 8, T(x0 + .15 + i * .28 + r.uniform(-.08, .08), Y + r.uniform(-.08, .08), 1.08))
    for x in (x0 + .3, (x0 + x1) / 2, x1 - .3):
        g.lathe([(.0001, .06), (.028, .045), (.032, .02), (.0001, -.012)], M("bulb_far"), 12, T(x, Y - .02, 2.36)); g.cyl((x, Y - .02, 2.42), (x, Y - .02, 2.62), .004, M("cable"), 5)
    g.obj("SIUMEI_shop", coll)
    place(sign("siumei_shop", .16).mesh("sign_siumei_shop", 35), "SIGN_siumei_shop", coll, ((x0 + x1) / 2 - .02, Y - .24, 2.98), -90)

def indoors(g, x, y, h, shirt="shirt_driver", seated=False, who=0, k=1.0, look=(6, 0, 0), hair=None, on=None, under=None, stoop=0.0, upper=((-.05, .22, -.97), (-.05, -.22, -.97)), fore=((.36, -.10, -.93), (.36, .10, -.93))):
    """Somebody behind a lit shop window: a photographed face and cropped or bobbed hair (modules/people.py), a real shirt or coat fitted to the body (core/garments.py),
    forearms down behind the counter or the table. Nothing is modelled past the cuffs. `stoop`: degrees he bends from the hips over what he is doing. `upper`, `fore`: which way the upper arms and the forearms point, left and right.
    `under`: what he wears under an open collar, close to the skin. Whoever wears something there has been indoors all day: his hair is dry and has none of the sheen of rain."""
    from core import garments, heads
    from modules.people import MIX, hat, head, head_frame
    z = 1.44 if not seated else 1.07
    keep = g.M.copy()
    V, F, U, J = garments.fitted("male_casualsuit01", MIX[who])
    hip = z + J["pelvis"][2]
    g.M = keep @ T(x, y, 0) @ Rz(h) @ S(k) @ T(0, 0, hip) @ Ry(stoop) @ T(0, 0, -hip)
    Q, _, _ = garments.arms(V, J, upper, fore)
    v, f, u = garments.pick(Q, F, U, V[:, 2] > J["pelvis"][2] - .02)
    v, f, u = garments.smooth(v, f, u, 1)
    g.add(v, f, M(shirt), u, True, M=T(0, 0, z))
    coat = v, f
    if under:                                                 # the breast of the body itself, and never nearer to the coat than 8 mm: one looked past the collar into an empty garment
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        P, G = heads.head(MIX[who], whole=True); f = [tuple(c[0] for c in q) for q in G["body"]]
        keep_ = (P[:, 2] < -.018) & (P[:, 2] > -.20) & (np.abs(P[:, 1]) < .072) & (P[:, 0] > -.03)
        v, f, u = garments.pick(P + .003 * heads.normals(P, f), f, [[(P[i, 1], P[i, 2]) for i in q] for q in f], keep_)
        v, f, u = garments.smooth(v, f, u, 1); tree = BVHTree.FromPolygons(coat[0].tolist(), coat[1])
        for q in v:
            lim = q[0]
            for a, b in ((a, b) for a in (-.008, 0, .008) for b in (-.008, 0, .008)):
                x = .5
                while (h := tree.ray_cast(Vector((x, q[1] + a, q[2] + b)), Vector((-1, 0, 0)), x - q[0] + .05))[0]:      # every layer of it, down to the inner one of the collar
                    lim, x = min(lim, h[0].x - .008), h[0].x - .0004
            q[0] = lim
        g.add(v, f, M(under), u, True, M=T(0, 0, z))
    style, locks = hair or ("bob" if who in (1, 3) else "crop", False)
    n = len(g.m)
    c = head(g, z, style, who, *look, locks=locks, neat=True)
    if under:
        wet, dry = g.slot(M("hair")), g.slot(M("cab_driver_hair")); g.m[n:] = [dry if q == wet else q for q in g.m[n:]]
    if on:
        hat(g, *on, c, head_frame(z, *look), who)
    g.M = keep


# what a Hong Kong dispensary sells. Cells of the goods sheet (column, row from the top) by how they read across the road: white and cream with a little print, a pale ground with one broad band, a middling ground (straw, ochre, buff), the deep
# ones (bottle green, maroon, navy, brown), and the brown bottle on black
CARDS = dict(white=((7, 1), (9, 1), (7, 2), (11, 2), (15, 2), (2, 3), (7, 3), (12, 3), (1, 4), (14, 4), (2, 5), (9, 6), (12, 6), (7, 7), (8, 7), (12, 7), (14, 0)), band=((3, 1), (0, 3), (5, 3), (6, 3), (10, 4), (11, 4), (1, 5), (3, 5), (8, 5), (6, 7)),
             soft=((11, 1), (1, 0), (2, 0), (3, 0), (4, 0), (14, 1), (13, 2), (15, 3), (8, 4), (5, 5), (4, 7), (9, 4), (7, 6)),
             deep=((0, 0), (5, 0), (7, 0), (9, 0), (13, 0), (5, 1), (10, 1), (2, 2), (5, 2), (9, 2), (4, 3), (9, 3), (11, 3), (13, 4), (4, 5), (12, 5), (1, 6), (2, 6), (4, 6), (5, 6), (6, 6), (8, 6), (3, 7), (5, 7), (11, 7), (13, 7), (15, 7)),
             amber=((6, 0), (10, 0), (1, 1), (12, 1), (3, 2), (10, 3), (2, 4), (15, 5), (13, 6), (1, 7), (9, 7), (14, 7)))


def brand(r):
    """One maker's packet: where its picture lies on the sheet (u, v of the lower left corner). Four in ten are deep or dark, as many white or nearly so: seen over the roof of a cab a shelf is dark wood and coloured card with white boxes in it, not a
    white wall with a few dark ones. The whole number in u is the tint of the card (core/mats.py goods_med: 1 green, 2 blue, 3 rose, 4 straw, all pale); the sheet repeats, so to any other material it is the same picture."""
    k = r.choices(("white", "band", "soft", "deep", "amber"), (.25, .16, .17, .35, .07))[0]
    i, j = r.choice(CARDS[k])
    return i / 16 + (r.choices((0, 1, 2, 3, 4), (.62, .09, .14, .06, .09))[0] if k in ("white", "band") else 0), 1 - (j + 1) / 8


def card():
    """The stock of this shop is seen by cold tubes and has not been there for forty years: a sheet of its own if the library has one, else everybody's."""
    try:
        return M("goods_med")
    except KeyError:
        return M("goods_lit")


def carton(g, x, y, z, w, d, h, turn, u, v, flat=False):
    """A printed packet standing at x, y, z: its front carries the picture at u, v of the atlas, its ends and its lid the plain card beside the print. `flat`: it lies on its side, and so does its lettering."""
    e = .0012; at = lambda a, b: (u + e + a * (1 / 16 - 2 * e), v + e + b * (1 / 8 - 2 * e))
    front = [at(0, 1), at(0, 0), at(1, 0), at(1, 1)] if flat else [at(0, 0), at(1, 0), at(1, 1), at(0, 1)]
    end, lid = [at(.70, .30), at(.92, .30), at(.92, .70), at(.70, .70)], [at(.30, .88), at(.70, .88), at(.70, .94), at(.30, .94)]
    a, b = w / 2, d / 2
    P = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)]
    g.add(P, [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)], card(), [front, end, end, lid, end], M=T(x, y, z) @ Rz(turn))


def phials(g, r, x, xb, y, z, room, deep):
    """A row of one brown medicine bottle, three to seven of them shoulder to shoulder with the same label and the same cap, and now and then a second rank behind. Returns where it ends."""
    a = r.uniform(.019, .031); h = min(room - .01, a * r.uniform(4.2, 6.4)); n = min(r.randrange(3, 8), int((xb - x) / (2 * a + .003)))
    mt, lab, cap = M(r.choice(("roast_dark", "roast_dark", "roast_dark", "teak_bent", "rosewood_red"))), M(r.choice(("rice_paper", "enamel_cream", "food_white"))), M(r.choice(("trim_black", "trim_black", "brass_aged", "taxi_red")))
    y_ = y + a + r.choice((.010, .030, .060))
    for k in range(r.choice((1, 1, 2))):
        for i in range(n):
            if k and r.random() < .3:
                continue
            o = T(x + a + i * (2 * a + .003) + r.uniform(-.001, .001), min(y_ + k * (2 * a + .006) + r.uniform(-.004, .004), y + deep - a), z)
            g.lathe([(.0001, 0), (a, .001), (a, h * .62), (a * .88, h * .71), (a * .42, h * .79), (a * .38, h * .88)], mt, 14, o); g.lathe([(a * .46, h * .87), (a * .46, h * .99), (.0001, h)], cap, 10, o)
            if not k:
                g.lathe([(a + .0008, h * .15), (a + .0008, h * .46)], lab, 14, o)
    return x + n * (2 * a + .003) + r.uniform(.004, .016)


def medicines(g, r, xa, xb, y, z, room, deep=.27, sold=None):
    """Loads one board of the dispensary (arguments of core/kit.py stock, which fills every other shop). Nothing here stands like a book: boxes as wide as they are high or wider, a brand in two to five facings and often two or three courses,
    each block to a height of its own; between them flat packets in a pile, brown bottles in a row, a row of little boxes with something looking over them from behind, white tubs. And dark wood wherever a thing has just been sold, a hand or two
    wide: `sold` collects those places (from x, to x, front edge, height) so that nobody fills them up again."""
    x = xa + r.uniform(0, .015)
    while xb - x > .050:
        kind, left = r.random(), xb - x
        if kind < .12:
            w = min(left, r.uniform(.075, .180))
            if sold is not None:
                sold.append((x, x + w, y, z))
            x += w; continue
        u, v = brand(r)
        if kind < .23:                                        # a pile of flat packets
            w, h, d, n = min(left, r.uniform(.11, .20)), r.uniform(.022, .048), r.uniform(.09, .15), r.randrange(2, 6); yy = y + d / 2 + r.choice((-.006, .010, .040, .080))
            for i in range(n):
                if (i + 1) * (h + .0008) > room:
                    break
                c = (u, v) if r.random() < .75 else brand(r)
                carton(g, x + w / 2 + r.uniform(-.004, .004), yy + r.uniform(-.006, .010), z + i * (h + .0008), (w - .008) * (1 if c == (u, v) else r.uniform(.78, .97)), d, h, r.uniform(-5, 5), *c, flat=r.random() < .4)
            x += w + r.uniform(.003, .014)
        elif kind < .28 and left > .12:                       # tubs: white plastic, a label round each, a coloured lid
            a, h, n = r.uniform(.024, .038), min(room - .01, r.uniform(.07, .14)), r.choice((2, 3, 3)); lab, cap = M(r.choice(("jade_glass", "taxi_red", "border_ochre", "enamel_cream"))), M(r.choice(("food_white", "trim_black", "taxi_red", "stainless")))
            for i in range(n):
                if x + 2 * a > xb:
                    break
                o = T(x + a, y + .045 + r.uniform(-.008, .012), z)
                g.lathe([(.0001, 0), (a, .002), (a, h * .74), (a * .90, h * .80)], M("food_white"), 16, o); g.lathe([(a + .0008, h * .16), (a + .0008, h * .58)], lab, 16, o); g.lathe([(a * .96, h * .79), (a * .96, h * .98), (.0001, h)], cap, 16, o)
                x += 2 * a + r.uniform(.002, .008)
            x += r.uniform(.002, .012)
        elif kind < .37 and left > .16:
            x = phials(g, r, x, xb, y, z, room, deep)
        elif kind < .45:                                      # a display carton askew, its corner out over the edge
            t = r.choice((-1, 1)) * r.uniform(9, 22); w, d, h = r.uniform(.11, .18), r.uniform(.06, .10), min(room, r.uniform(.10, .22)); c_, s_ = math.cos(math.radians(t)), abs(math.sin(math.radians(t)))
            e = w * c_ + d * s_; k = min(1, left / e); w, d, e = w * k, d * k, e * k
            carton(g, x + e / 2, y + (w * s_ + d * c_) / 2 + r.uniform(-.016, .030), z, w, d, h, t, u, v); x += e + r.uniform(.002, .010)
        else:                                                 # a block of one brand
            h = min(room, r.choice((r.uniform(.045, .080), r.uniform(.080, .125), r.uniform(.080, .125), r.uniform(.13, .20)))); w = min(left, .17, h * r.uniform(.75, 1.7)); w = max(w, min(left, .050)); d = min(deep - .02, r.uniform(.05, .12))
            n, up = r.choice((1, 2, 2, 3, 3, 4)), max(1, min(int(room / (h + .001)), r.choice((1, 2, 2, 3) if h < .10 else (1, 1, 2)))); yy = y + d / 2 + min(deep - d, r.choice((-.010, .006, .030, .070, .110, .140))); x0_ = x      # half of them pushed in under the board above, out of the light
            for i in range(n):
                if x + w > xb + .001:
                    break
                for j in range(up - (r.random() < .28 and up > 1)):
                    carton(g, x + w / 2, yy + r.uniform(-.003, .008), z + j * (h + .0008), w, d, h, r.uniform(-2.5, 2.5), u, v)
                x += w + r.uniform(.0012, .005)
            over, wide, back = room - up * (h + .0008), x - x0_, y + deep - .0655      # where the front of a box at the very back would be
            if over > .09 and back > yy + d / 2 + .012 and wide > .08 and r.random() < .40:      # taller ones look over them from the back of the board
                u2, v2 = brand(r); hh = min(room, up * h + r.uniform(.05, over)); q = x0_ + r.uniform(0, .02); w2 = r.uniform(.07, .14)
                while q + w2 < x:
                    carton(g, q + w2 / 2, y + deep - .035, z, w2, .055, hh, r.uniform(-3, 3), u2, v2); q += w2 + r.uniform(.002, .012)
            x += r.uniform(.002, .014)


def tin(g, r, x, y, z, a, h):
    mt, lid = M(r.choice(("stainless", "enamel_cream", "food_white", "taxi_red", "taxi_red", "tarp_green", "tarp_green", "gold_leaf", "gold_leaf"))), M(r.choice(("brass_aged", "stainless", "trim_black")))
    g.lathe([(.0001, 0), (a, 0), (a, h * .82)], mt, 18, T(x, y, z)); g.lathe([(a, h * .82), (a + .0016, h * .82), (a + .0016, h * .97), (a - .002, h), (.0001, h)], lid, 18, T(x, y, z))


def bottle(g, r, x, y, z, a, h):
    mt, lid = M(r.choice(("roast_dark", "roast_dark", "roast_dark", "teak_bent", "food_white", "jade_glass", "jade_glass", "rosewood_red"))), M(r.choice(("trim_black", "trim_black", "brass_aged", "food_white", "taxi_red")))
    g.lathe([(.0001, 0), (a, 0), (a, h * .60), (a * .86, h * .70), (a * .40, h * .78), (a * .36, h * .88)], mt, 16, T(x, y, z)); g.lathe([(a * .44, h * .87), (a * .44, h * .99), (.0001, h)], lid, 12, T(x, y, z))
    g.lathe([(a + .0008, h * .14), (a + .0008, h * .48)], M(r.choice(("food_white", "rice_paper", "enamel_cream"))), 16, T(x, y, z))


def display(g, r, xa, xb, y0, z, room, deep=.13, full=.80):
    """One shelf of a counter as a shopkeeper fills it: from `xa` to `xb`, the front edge at y0, `room` m to the next one. Groups of the same packet, two or three deep and not quite in line, some lying in a stack, tins, bottles, jars with a
    lid as wide as they are; a gap wherever something has been sold."""
    x = xa + r.uniform(0, .04)
    while x < xb - .05:
        q, y = r.random(), y0 + r.uniform(.028, .055)
        if q > full:
            x += r.uniform(.04, .11); continue
        if q < .40 * full:                                    # a group of packets
            w, h, (u, v) = r.uniform(.055, .115), min(room - .03, r.uniform(.060, .150)), brand(r)
            for _ in range(r.choice((1, 2, 2, 3))):
                if x + w > xb:
                    break
                t = r.uniform(-7, 7) + (r.random() < .16) * r.choice((-1, 1)) * r.uniform(16, 30)
                carton(g, x + w / 2, y + r.uniform(-.008, .022), z, w, w * .62, h, t, u, v)
                if r.random() < .55:
                    carton(g, x + w / 2 + r.uniform(-.006, .006), y + .072, z, w, w * .5, h, r.uniform(-3, 3), u, v)
                x += w + r.uniform(.003, .014)
        elif q < .56 * full:                                  # some laid flat, one on the other
            w, h, (u, v) = r.uniform(.090, .140), r.uniform(.022, .036), brand(r)
            if x + w < xb:
                for i in range(min(int((room - .04) / h), r.choice((2, 3, 4)))):
                    carton(g, x + w / 2 + r.uniform(-.006, .006), y + .030, z + i * (h + .0008), w, .078, h, r.uniform(-8, 8), u, v)
            x += w + r.uniform(.006, .02)
        elif q < .74 * full:
            a = r.uniform(.020, .034); tin(g, r, x + a, y + .01, z, a, min(room - .03, r.uniform(.06, .13))); x += 2 * a + r.uniform(.004, .016)
        elif q < .90 * full:
            a = r.uniform(.017, .027); bottle(g, r, x + a, y + .01, z, a, min(room - .02, r.uniform(.12, .20))); x += 2 * a + r.uniform(.004, .016)
        else:                                                 # a squat jar: dried peel, ginseng, sweets
            a, h, sw = r.uniform(.040, .055), min(room - .03, r.uniform(.11, .16)), M(r.choice(("roast_dark", "siumai", "teak_bent", "waffle")))
            g.lathe([(.0001, 0), (a, .004), (a * 1.03, h * .30), (a, h * .74), (a * .84, h * .80)], sw, 18, T(x + a, y + .02, z)); g.lathe([(a * .92, h * .79), (a * .94, h * .97), (a * .80, h), (.0001, h)], M(r.choice(("taxi_red", "brass_aged", "stainless"))), 18, T(x + a, y + .02, z))
            x += 2 * a + r.uniform(.006, .02)


def stocked(g, front, seed, sold=()):
    """A second hand along the shelves of a shop (`front`: what kit.shopfront built). It lines the case behind them with stained board: what one looks into between two boxes is shade. Then it feels where a board carries nothing and puts a few
    things there that a dispensary has besides its big cartons: small ones, some turned half round, tins with a lid, brown and black bottles with a paper label. No two next to each other are as tall or stand as far back. It fills half of what it
    finds and nothing at all where something has been sold (`sold`: what medicines() left open, in the shop's own metres)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    r = random.Random(seed); X = np.array(front.matrix_world); me = front.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
    F = [tuple(p.vertices) for p in me.polygons]; alu = [i for i, m in enumerate(me.materials) if m and m.name == "alu"]
    tree = BVHTree.FromPolygons(co.tolist(), F)
    boards = []
    for p in me.polygons:                                     # the tops of the boards: level, a bay wide, thirty deep
        if p.material_index in alu and len(p.vertices) == 4:
            q = co[list(p.vertices)]; w, d, h = np.ptp(q, 0)
            if h < .002 and .5 < w < 1.3 and .27 < d < .33:
                boards.append((q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[0, 2]))
    boards = sorted({tuple(round(float(v), 4) for v in b) for b in boards}, key=lambda b: (b[0], b[3]))
    boards = [b for b in boards if not any(a[0] == b[0] and 0 < a[3] - b[3] < .03 for a in boards)]      # not their undersides
    n = 0
    gaps = [(a + X[0, 3], b + X[0, 3], q + X[1, 3], h + X[2, 3]) for a, b, q, h in sold]
    bay = {}
    for xa, xb, y0, z in boards:
        bay.setdefault((xa, xb), []).append((y0, z))
    top = float(co[:, 2].max()) - .022
    for (xa, xb), q in bay.items():                           # 4 mm in front of the hardboard of the case, from under its lowest board to the ceiling
        y_, a, b, c = q[0][0] + .300, xa - .002, xb + .002, min(h for _, h in q) - .06
        g.quad((a, y_, c), (b, y_, c), (b, y_, top), (a, y_, top), M("twig"), ((a, c), (b, c), (b, top), (a, top)))
    for xa, xb, y0, z in boards:
        shut = [(a - .004, b + .004) for a, b, q, h in gaps if abs(h - z) < .004 and abs(q - y0) < .01]
        open_ = lambda a, b: any(a < q and b > p for p, q in shut)
        up = tree.ray_cast(Vector(((xa + xb) / 2, y0 + .27, z + .01)), Vector((0, 0, 1)))[3]
        room = min(.42, (up or .40) - .015)
        xs = np.arange(xa + .012, xb - .012, .010)
        deep = lambda x, h: (tree.ray_cast(Vector((x, y0 - .04, z + h)), Vector((0, 1, 0)), .55)[3] or .55) - .04      # how far in one sees at that height
        free = np.array([min(deep(x, .035), deep(x, .06)) for x in xs])
        tall = np.array([max([h for h in np.arange(.03, room, .02) if deep(x, h) < .24] or [0]) for x in xs])
        x = xs[0] + r.uniform(0, .02)
        while x < xs[-1] - .04:                               # front row, on the bare board
            i = int((x - xs[0]) / .010); j = i
            while j < len(xs) and free[j] > .24 and not open_(xs[j] - .005, xs[j] + .005):
                j += 1
            if j - i < 5:
                x += .010 * max(1, j - i); continue
            if r.random() < .45:                              # left as it is
                x += r.uniform(.05, .11); continue
            gap = (j - i) * .010; kind = r.random(); y = y0 + r.uniform(.045, .130); u0, v0 = brand(r)
            if kind < .40:
                w = min(gap - .006, r.uniform(.045, .085)); h = min(room, r.uniform(.07, .19)); turn = r.choice((0, 0, r.uniform(-9, 9), r.uniform(16, 34), -r.uniform(16, 34)))
                e = w * (abs(math.cos(math.radians(turn))) + .7 * abs(math.sin(math.radians(turn)))); w *= min(1, (gap - .004) / e); carton(g, x + e / 2, y + .02, z, w, w * .7, h, turn, u0, v0); x += e
            elif kind < .66:
                a = min(gap / 2 - .003, r.uniform(.022, .036)); tin(g, r, x + a, y, z, a, min(room, r.uniform(.07, .14))); x += 2 * a
            else:
                a = min(gap / 2 - .003, r.uniform(.018, .030)); bottle(g, r, x + a, y, z, a, min(room, r.uniform(.13, .23))); x += 2 * a
            n += 1; x += r.uniform(.003, .022)
        x = xs[0] + r.uniform(0, .04)
        while x < xs[-1] - .06:                               # and the row behind, looking over the shoulders of the first
            i = int((x - xs[0]) / .010); w = r.uniform(.05, .11); j = min(len(xs), i + int(w / .010) + 1)
            back = min(deep(q, max(.03, tall[i:j].max() - .01)) for q in xs[i:j]) if j > i else 0
            if tall[i:j].max() < room - .07 and not open_(x - .004, x + w + .004) and r.random() < .42:
                u0, v0 = brand(r); h = r.uniform(max(.10, tall[i:j].max() + .05), max(.12, room)); y = y0 + .235
                if r.random() < .62 or h > .27:
                    if h > .24 and r.random() < .6:           # two on top of each other
                        k = r.uniform(.42, .58); carton(g, x + w / 2, y, z, w, .060, h * k, r.uniform(-4, 4), u0, v0); u0, v0 = brand(r); carton(g, x + w / 2 + r.uniform(-.008, .008), y, z + h * k + .0008, w * r.uniform(.8, 1), .056, h * (1 - k), r.uniform(-7, 7), u0, v0); n += 1
                    else:
                        carton(g, x + w / 2, y, z, w, .060, min(h, .28), r.uniform(-5, 5), u0, v0)
                else:
                    a = min(w / 2, .031); (bottle if r.random() < .7 else tin)(g, r, x + w / 2, y, z, a, h)
                n += 1
            x += w + r.uniform(.002, .035)
    return n


def pharmacy(coll, parts):
    x0, x1 = 1.55, 7.9
    r_ = random.Random(77)
    sold = []
    shopfront("PHARM_front", coll, T(x0, Y + .02, 0), x1 - x0, 2.62, 2.4, "goods", 7, loads=lambda *a: medicines(*a, sold=sold))
    import bpy
    g = Geo(); print("[farside] Wing On:", stocked(g, bpy.data.objects["PHARM_front"], 408, sold), "more on the shelves,", len(sold), "places sold out"); g.obj("PHARM_stock", coll)
    g = Geo()
    pier(g, .35, x0, mat="render_b"); pier(g, x1, x1 + .4, mat="render_b")
    g.box(((x0 + x1) / 2, Y + .1, 3.10), (x1 - x0, .24, .95), M("render_dark"))
    for z in np.linspace(.15, 2.5, 26):                       # half-dropped shutter by the alley
        g.box((.95, Y - .035, z), (1.05, .035, .085), M("shutter"), bev=.012)
    g.box((.95, Y - .05, 2.72), (1.16, .20, .34), M("shutter"), bev=.02)
    for i, (x, m) in enumerate(((.52, "pipe_cream"), (.70, "steel_rust"), (1.50, "pipe_cream"))):
        g.cyl((x, Y - .10 - .03 * i, 0), (x, Y - .10 - .03 * i, 9), .055 - .01 * i, M(m), 12)
        for z in np.arange(.4, 9, 1.3):
            g.cyl((x, Y - .10 - .03 * i, z), (x, Y - .10 - .03 * i, z + .08), .074 - .01 * i, M(m), 12)
    g.obj("PHARM_dressing", coll)
    g = Geo()                                                 # the shop itself: a counter with its till and lamp, two in white coats, a lit weighing machine, posters on the glass
    gd = M("goods_lit")
    wd, al, c_ = M("wood_dark"), M("alu"), random.Random(4080)      # dice of its own
    g.box((4.75, Y + 1.32, .50), (3.7, .06, 1.0), wd); g.box((4.75, Y + 1.12, .045), (3.7, .46, .09), wd, bev=.008); g.box((4.75, Y + 1.12, 1.015), (3.8, .52, .03), al)      # its counter: open to the shop, a plinth, a back, three shelves between posts
    bays = (2.90, 3.78, 4.94, 5.76, 6.60)
    for x in bays:
        g.box((x, Y + 1.11, .545), (.030, .44, .91), wd)
    for k, (xa, xb) in enumerate(zip(bays, bays[1:])):
        zs = ((.095, .40, .70), (.095, .36, .68), (.095, .43, .73), (.095, .38, .69))[k]      # no two bays shelved to the same heights
        for z, up in zip(zs, (*zs[1:], .99)):
            if z > .1:
                g.box(((xa + xb) / 2, Y + 1.10, z - .008), (xb - xa - .030, .36, .014), al)
            display(g, c_, xa + .025, xb - .025, Y + .925, z, up - z - .012)
    display(g, c_, 3.70, 4.28, Y + .93, 1.031, .26, full=.92); display(g, c_, 4.46, 5.06, Y + .95, 1.031, .20, full=.70); display(g, c_, 5.34, 5.70, Y + .93, 1.031, .24, full=.9); display(g, c_, 6.12, 6.58, Y + .94, 1.031, .30, full=.92)      # and what stands on it
    for k in range(4):                                        # the cases behind the window have printed fronts (core/kit.py): wire ledges are hooked over them, and what is on offer stands out from them, one thing before the other
        xa = x0 + .15 + k * 1.4 + .02; xb = xa + 1.06
        for z, up in ((.292, .28), (.592, .28), (.892, .30)):
            if c_.random() < .86:
                a, b = xa + c_.choice((0, 0, .22, .36)), xb - c_.choice((0, 0, .20, .34))
                g.box(((a + b) / 2, Y + .345, z - .005), (b - a, .150, .006), al); g.box(((a + b) / 2, Y + .272, z + .008), (b - a, .004, .020), al)
                display(g, c_, a + .01, b - .01, Y + .275, z, up, full=.74)
    r_.seed(4081)
    g.box((5.9, Y + 1.10, 1.17), (.34, .34, .24), M("steel_case"), bev=.02); g.box((5.9, Y + .96, 1.34), (.26, .04, .12), M("dial"), bev=.006)      # till
    m = T(3.35, Y + 1.02, 1.03) @ Rz(8)                       # cough-sweet stand: three steps, a printed back, packets on every step
    g.box((0, .085, .17), (.50, .020, .34), M("taxi_red"), m, bev=.004); g.quad((-.21, .0735, .205), (.21, .0735, .205), (.21, .0735, .325), (-.21, .0735, .325), gd, ((.1, .1), (.4, .1), (.4, .2), (.1, .2)), M=m)
    for i in range(3):
        g.box((0, -.060 + .050 * i, .022 + .028 * i), (.48, .050, .044 + .056 * i), M("taxi_red"), m)
        for q in range(7):
            if c_.random() < .84:
                u, v = brand(c_); p = m @ T(-.205 + .068 * q + c_.uniform(-.004, .004), -.062 + .050 * i, .0445 + .056 * i); g_ = g.M.copy(); g.M = g_ @ p; carton(g, 0, 0, 0, .046, .026, c_.uniform(.055, .078), c_.uniform(-9, 9), u, v); g.M = g_
    g.cyl((5.2, Y + 1.0, 1.03), (5.2, Y + 1.0, 1.42), .012, M("brass"), 8); g.lathe([(.11, 1.40), (.06, 1.50), (.02, 1.52)], M("tarp_green"), 18, T(5.2, Y + 1.0, 0))      # green-shaded counter lamp, warm underneath
    indoors(g, 4.62, Y + 1.63, -72, "coat_white", who=0, look=(20, 13, 4), hair=("short", 420), under="neck_towel", stoop=5, upper=((.10, .20, -.97), (-.12, -.20, -.97)), fore=((.42, -.16, -.89), (.24, .06, -.97)))      # at work between the shelves and the counter, three-quarters to the street, his eyes on the packets beside the till
    indoors(g, 6.45, Y + 1.60, -60, "coat_white", who=1, k=.95, look=(4, 16, -2), under="neck_towel")      # white coats, long washed
    g.box((7.35, Y + .75, .85), (.34, .40, 1.7), M("steel_case"), bev=.03); g.lathe([(.0001, 0), (.16, 0), (.17, .02), (.16, .035)], M("dial"), 24, T(7.35, Y + .54, 1.50) @ Rx(90))
    for x, z, w_, h_, u in ((1.95, 1.55, .42, .60, .0), (6.95, 1.85, .36, .50, .5), (2.45, 1.95, .30, .42, .75)):      # sun-bleached posters taped inside the pane
        g.quad((x, Y + .06, z - h_ / 2), (x + w_, Y + .06, z - h_ / 2), (x + w_, Y + .06, z + h_ / 2), (x, Y + .06, z + h_ / 2), gd, ((u, .0), (u + .125, .0), (u + .125, .25), (u, .25)))
    g.obj("PHARM_interior", coll)
    place(sign("wingon", .20, casing="metal_box").mesh("sign_wingon", 35), "SIGN_wingon", coll, (3.22, Y - .34, 2.96), -90)


def alley(coll, parts):
    """Deep crowded side lane: stacked signs, AC units, drips, warm depth."""
    xa, xb = W.ALLEY
    for nm, Mw, seed in (("ALLEY_L", T(xa, Y, 0) @ Rz(90), 21), ("ALLEY_R", T(xb, Y + 32, 0) @ Rz(-90), 22)):
        tenement(nm, coll, parts, Mw, 32, 3, M("render_c" if seed == 21 else "render_b"), seed, 3.3, 3.0, .30, 2.3)
        g = Geo()
        g.quad((0, .10, 0), (32, .10, 0), (32, .10, 3.4), (0, .10, 3.4), M("render_dark"))      # behind the bays: no sight line slips past a pilaster into the open sky
        r = random.Random(seed)
        x = 0.
        while x < 31:                                        # lane shop bays: shutters or glowing doors
            w = r.uniform(1.6, 2.6)
            g.box((x + w / 2, -.03, 2.95), (w, .10, .8), M("render_dark"))
            g.box((x + .08, -.05, 1.6), (.16, .16, 3.2), M("render_dark"))
            if r.random() < .55:
                g.quad((x + .16, .06, 0), (x + w, .06, 0), (x + w, .06, 2.6), (x + .16, .06, 2.6), M("win_warm"), ((.0, .25), (.25, .25), (.25, .5), (0, .5)))
                g.box((x + w / 2, -.02, 1.0), (w * .6, .3, .9), M("wood_dark"), bev=.02)
            else:
                for z in np.linspace(.1, 2.5, 20):
                    g.box((x + w / 2 + .08, -.01, z), (w - .18, .03, .11), M("shutter"), bev=.012)
            if r.random() < .6:
                awning(g, x, x + w, 2.95, -.05, 2.62, -.75, r.choice(("tarp_red", "tarp_green")), 5, .12, .05, r.randrange(99))
            x += w
        g.obj(nm + "_shops", coll, Mw)
    g = Geo()
    r = random.Random(9)
    for i in range(16):
        y = Y + 1.5 + i * 1.9
        cable(g, (xa, y, 4 + r.uniform(0, 6)), (xb, y + r.uniform(-1, 1), 4 + r.uniform(0, 6)), r.uniform(.2, .9), .010)
    for i, (y, z) in enumerate(((16.2, 3.1), (19.5, 3.3), (24, 3.4), (30, 3.6))):       # caged lane lamps
        x = xa + .55 if i % 2 == 0 else xb - .55
        g.tube([(xa if i % 2 == 0 else xb, y, z + .35), (x, y, z + .35), (x, y, z + .15)], .012, M("steel_dark"), 6)
        g.lathe([(.03, .14), (.15, .02), (.16, 0)], M("steel_dark"), 18, T(x, y, z)); g.lathe([(.0001, .03), (.045, .01), (.05, -.03), (.0001, -.075)], M("bulb_far"), 14, T(x, y, z))
    g.obj("ALLEY_cables", coll)
    for nm, x, y, z, face, d in (("manlee", -2.27, 15.0, 2.58, -90, True), ("takhing", -.05, 15.4, 2.98, -90, True)):
        o = place(parts.get(("s", nm), lambda: sign(nm, .20, d).mesh("sign_" + nm, 35)), "SIGN_" + nm, coll, (x, y, z), face)
        o.matrix_world = o.matrix_world @ S(.70 if nm == "manlee" else .54)


def dragon(coll, parts):
    """Kam Lung (Golden Dragon) restaurant: bright double shopfront."""
    x0, x1 = 8.75, 15.2
    shopfront("DRAGON_front", coll, T(x0, Y + .02, 0), x1 - x0, 2.85, 3.0, "cafe", 12)
    g = Geo()
    pier(g, 8.3, x0, mat="render_c"); pier(g, x1, x1 + .4, mat="render_c")
    g.box(((x0 + x1) / 2, Y - .35, 3.25), (x1 - x0, 1.0, .55), M("taxi_red"), bev=.03)
    for i in range(13):
        g.lathe([(.05, .05), (.055, 0), (.0001, -.02)], M("bulb_far"), 12, T(x0 + .3 + i * .49, Y - .60, 2.95))
    for i in range(5):                                       # live tanks at the pavement
        x = x0 + .7 + i * 1.25
        g.box((x, Y - .42, .30), (1.15, .62, .6), M("alu"), bev=.02); g.box((x, Y - .42, .86), (1.12, .58, .5), M("win_shop"))
        g.box((x, Y - .42, .72), (1.06, .52, .16), M("ice")); g.box((x, Y - .42, 1.13), (1.15, .6, .05), M("alu"))
        for q in range(4):
            g.box((x - .35 + q * .22, Y - .5, .84), (.18, .05, .06), M("fish"), bev=.02)
        g.box((x, Y - .15, 1.18), (.9, .04, .04), M("tube_cool"))      # strip lamp inside the hood of the tank: the street sees its glow on the glass behind, not the tube
        g.box((x, Y - .42, 1.235), (1.19, .65, .025), M("alu")); g.box((x, Y - .735, 1.172), (1.17, .012, .105), M("alu"))
        for sx in (-1, 1):
            g.box((x + sx * .584, Y - .42, 1.172), (.012, .642, .105), M("alu"))
    g.obj("DRAGON_dressing", coll)
    g = Geo()                                                 # the dining room: a gilt dragon disc on a red wall, lanterns, laid tables, a shelf of brandy, people eating
    r_ = random.Random(31)
    yb = Y + 2.92
    g.box(((x0 + x1) / 2, yb, 1.75), (3.6, .06, 1.9), M("tarp_red"), bev=.02)
    for z in (.82, 2.68):
        g.box(((x0 + x1) / 2, yb - .04, z), (3.7, .05, .07), M("gold_leaf"), bev=.01)
    c = np.array(((x0 + x1) / 2, yb - .06, 1.78))
    g.lathe([(.0001, .030), (.50, .030), (.56, .045), (.60, .030), (.62, 0)], M("gold_leaf"), 48, T(*c) @ Rx(90))
    q = np.linspace(0, 1, 60)                                 # its body in three coils, a crested head, clouds
    B_ = [(c[0] + (.10 + .34 * t) * math.cos(9.5 * t + .6), c[1] - .055, c[2] + (.10 + .34 * t) * math.sin(9.5 * t + .6)) for t in q]
    g.tube(B_, [.010 + .040 * math.sin(math.pi * min(1, .12 + .85 * t)) for t in q], M("gold_leaf"), 9)
    for i in range(2, 58, 2):
        p, n_ = np.array(B_[i]), np.array(B_[i]) - c; n_[1] = 0; n_ /= np.linalg.norm(n_)
        g.tube([p + n_ * .030, p + n_ * .085 + np.array((.015, 0, .01))], [.012, .001], M("gold_leaf"), 5)
    for i in range(5):                                        # red silk lanterns with gilt caps
        x = x0 + .65 + i * 1.28
        a = np.linspace(0, 2 * math.pi, 64, endpoint=False); up = np.radians(np.linspace(76, -76, 19))      # silk over sixteen bamboo ribs: drawn a little hollow between them, more so round the middle
        rr = np.maximum(.054, .172 * np.cos(up) ** .86); silk = 1 - .020 * (np.abs(np.sin(8 * a))[:, None] ** 1.5) * np.cos(up)[None]
        m = T(x, Y + 1.0, 2.38) @ Rz(7 * i)
        g.grid(np.stack([rr * silk * np.cos(a)[:, None], rr * silk * np.sin(a)[:, None], np.broadcast_to(.166 * np.sin(up) / np.sin(up[0]), silk.shape)], -1), M("taxi_red"), closed_u=True, M=m, flip=True)
        g.lathe([(.0001, .194), (.050, .194), (.0565, .190), (.0580, .183), (.0575, .166), (.0600, .160), (.0560, .156)], M("gold_leaf"), 32, m); g.lathe([(.0560, -.156), (.0600, -.160), (.0575, -.166), (.0580, -.183), (.0540, -.190), (.0001, -.192)], M("gold_leaf"), 32, m)
        g.lathe([(.010, -.190), (.013, -.205), (.010, -.218), (.0125, -.226), (.0155, -.250), (.0175, -.330), (.0190, -.420), (.0001, -.421)], M("taxi_red"), 20, m)
        g.cyl((x, Y + 1.0, 2.56), (x, Y + 1.0, 2.85), .004, M("cable"), 5)
    HEADS = [("short", 260), ("crop", False), ("long", 300), ("crop", False), ("bob", 300), ("short", 320), ("crop", False), ("bob", 260), ("long", 280), ("crop", False)]      # nobody at these tables goes to the same barber
    ON = {3: ("flat", "bag_grey"), 6: ("cap", "canvas_navy")}
    for i, (x, y) in enumerate(((9.75, 1.15), (11.25, 1.75), (12.85, 1.15), (14.35, 1.7))):      # round tables under white cloths, bowls, a teapot, a lazy Susan
        g.lathe([(.0001, .765), (.46, .765), (.475, .75), (.50, .52), (.49, .40)], M("food_white"), 40, T(x, Y + y, 0)); g.lathe([(.0001, .80), (.22, .80), (.225, .785), (.0001, .78)], M("wood_dark"), 28, T(x, Y + y, 0))
        for k in range(6):
            a = k * 1.047 + i
            g.lathe([(.0001, .0), (.030, .0), (.052, .035), (.056, .045), (.050, .043), (.0001, .012)], M("porcelain"), 14, T(x + .34 * math.cos(a), Y + y + .34 * math.sin(a), .768))
        g.lathe([(.0001, .0), (.05, .0), (.07, .05), (.045, .10), (.012, .12), (.0001, .135)], M("food_white"), 16, T(x, Y + y, .80)); g.tube([(x + .06, Y + y, .84), (x + .11, Y + y, .87), (x + .125, Y + y, .91)], .010, M("food_white"), 6)
        for k, a in enumerate((20, 160, 250)[: 3 if i % 2 else 2]):
            cx_, cy_ = x + .72 * math.cos(math.radians(a)), Y + y + .72 * math.sin(math.radians(a))
            indoors(g, cx_, cy_, a + 180 + r_.uniform(-14, 14), r_.choice(("shirt_work", "jumper", "shirt_check", "shirt_driver")), True, r_.randrange(6), r_.uniform(.94, 1.02), (r_.uniform(2, 20), r_.uniform(-24, 24), r_.uniform(-6, 6)), HEADS[0], ON.get(10 - len(HEADS)))
            HEADS.pop(0)
            g.box((cx_ + .16 * math.cos(math.radians(a)), cy_ + .16 * math.sin(math.radians(a)), .70), (.05, .42, .62), M("wood_dark"), T(cx_, cy_, 0) @ Rz(a) @ T(-cx_, -cy_, 0), bev=.015)
    for x in (x0 + .55, x1 - .55):                            # shelves of brandy and gift boxes either side of the red wall
        for z in np.arange(.9, 2.5, .36):
            g.box((x, yb - .12, z), (.95, .26, .025), M("wood_dark"))
            for k in range(8):
                u, v = r_.randrange(16) / 16, r_.randrange(8) / 8
                xx, hh = x - .43 + k * .11, r_.uniform(.18, .29)
                g.quad((xx, yb - .22, z + .014), (xx + .085, yb - .22, z + .014), (xx + .085, yb - .22, z + hh), (xx, yb - .22, z + hh), M("goods_lit"), ((u, v), (u + 1 / 16, v), (u + 1 / 16, v + 1 / 8), (u, v + 1 / 8)))
    g.obj("DRAGON_interior", coll)


BUILT_OUT = {"FAR_B": {(1, 2): 1.0, (3, 1): .90}, "FAR_C": {(3, 0): 1.05}}      # the households of the Shot 03 look-up that have built themselves out over the street: {(floor, bay): how far}. No cable of modules/canopy.py runs through their rooms


def build(coll):
    parts = Parts()
    at = lambda x: T(x, Y, 0)
    tenement("FAR_A", coll, parts, at(-16), 11.1, 8, M("render_a"), 1, 4.6, 3.05, .30, 1.88, True)
    top = tenement("FAR_A2", coll, parts, at(-4.9), 2.0, 2, M("render_a"), 14, 4.6, 3.05, .5, 1.5, True)      # low corner block: opens the sky slot
    g = Geo()
    g.quad((-4.9, Y, top - .4), (-4.9, Y + 14, top - .4), (-4.9, Y + 14, 29.8), (-4.9, Y, 29.8), M("render_b"), ((0, 0), (14, 0), (14, 19), (0, 19)))
    g.quad((-4.9, Y, top - .3), (-2.9, Y, top - .3), (-2.9, Y + 14, top - .3), (-4.9, Y + 14, top - .3), M("render_dark"), ((0, 0), (2, 0), (2, 14), (0, 14)))
    g.lathe([(.55, 0), (.58, .1), (.58, 1.1), (.50, 1.22), (.0001, 1.26)], M("pipe_grey"), 24, T(-4.1, Y + 1.3, top - .3))
    for x, h_ in ((-3.3, 2.6), (-3.05, 1.9)):                 # yagi aerials against the sky
        g.cyl((x, Y + .4, top - .3), (x, Y + .4, top + h_), .014, M("steel_dark"), 6)
        for q in range(6):
            g.cyl((x - .32 + .03 * q, Y + .4, top + h_ - .1 - q * .11), (x + .32 - .03 * q, Y + .4, top + h_ - .1 - q * .11), .006, M("steel_dark"), 5)
    g.obj("FAR_A2_roof", coll)
    tenement("FAR_B", coll, parts, at(.35), 7.95, 9, M("render_b"), 2, 3.6, 3.05, .26, 1.92, True, deep=BUILT_OUT["FAR_B"])
    tenement("FAR_C", coll, parts, at(8.3), 7.6, 7, M("render_c"), 3, 3.6, 3.1, .24, 1.85, True, deep=BUILT_OUT["FAR_C"])
    r = random.Random(77)
    x, i = 15.9, 0
    names = ("store", "noodle", "phone", "jewel", "store", "noodle")
    while x < 88:
        w = r.uniform(8, 13)
        m = M(r.choice(("render_a", "render_b", "render_c")))
        tenement(f"FAR_{i + 3}", coll, parts, at(x), w, r.randrange(6, 12), m, 50 + i, 3.7, 3.1, .22, 2.0, i < 2)
        if x < 60:
            shopfront(f"FARSHOP_{i}", coll, at(x + .3), w - .6, 2.8, 1.8, r.choice(("goods", "cafe", "goods")), 60 + i)
        n = names[i % len(names)]
        place(parts.get(("s", n), lambda: sign(n, .18).mesh("sign_" + n, 35)), "SIGN_" + n, coll, (x + w / 2, Y - .35, 3.25), -90)
        x += w; i += 1
    x = -16
    for j in range(2):
        w = 9
        x -= w
        tenement(f"FAR_L{j}", coll, parts, at(x), w, 7, M(("render_b", "render_c")[j]), 90 + j, 3.7, 3.1, .22, 2.0)
        shopfront(f"FARSHOP_L{j}", coll, at(x + .3), w - .6, 2.8, 1.8, ("goods", "cafe")[j], 95 + j)
    shopfront("FARSHOP_A2", coll, at(-15.6), 5.2, 2.8, 1.8, "goods", 91)
    g = Geo()
    g.box((-13, Y - .1, 3.9), (6, .35, 1.6), M("render_dark")); pier(g, -10.35, -10.1); pier(g, -16, -15.6)
    g.obj("FAR_A2_band", coll)
    cafe(coll, parts); siumei(coll, parts); pharmacy(coll, parts); alley(coll, parts); dragon(coll, parts)
