"""Everything past the detailed block: Mong Kok running on for a quarter of a kilometre each
way, the side lane behind the pawn sign, and three tiers of towers dissolving into the rain.

Far buildings are plain volumes whose windows, curtains, stains and air conditioners live in one
metric facade shader (M("lod_*")); ledges, tanks, aerials and fins are real so silhouettes stay rich.
"""
import math, random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rz, S
from core.kit import Parts, cable, place, sign
from core.mats import M

XE, XW, YA = 285.0, -125.0, 112.0                             # ends of the street and of the lane
NEARY, FARY = W.WALL_N, W.WALL_F


def wall(g, a, b, z0, z1, mat, seed):
    """Upright facade from a to b (outside on the right-hand side walking a->b), UV in metres, one 128 m UV cell per building."""
    L = math.dist(a, b)
    u, v = (seed % 61) * 128.0, (seed // 61 % 7) * 256.0
    g.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), M(mat), ((u, v + z0), (u + L, v + z0), (u + L, v + z1), (u, v + z1)))


def block(g, x0, y0, x1, y1, h, mat, seed, z0=0.0, faces="snwe"):
    """Four-sided volume with roof, parapet, water tanks and aerials."""
    F = {"s": ((x0, y0), (x1, y0)), "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0)), "e": ((x1, y0), (x1, y1))}
    for i, k in enumerate(faces):
        wall(g, *F[k], z0, h, mat, seed * 5 + i)
    rd = M("render_dark")
    g.quad((x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h), rd)
    r = random.Random(seed)
    w, d = x1 - x0, y1 - y0
    t = .25
    for c, s in ((((x0 + x1) / 2, y0, h + .5), (w, t, 1.0)), (((x0 + x1) / 2, y1, h + .5), (w, t, 1.0)), ((x0, (y0 + y1) / 2, h + .5), (t, d, 1.0)), ((x1, (y0 + y1) / 2, h + .5), (t, d, 1.0))):
        g.box(c, s, rd)
    cx, cy = x0 + w * r.uniform(.3, .7), y0 + d * r.uniform(.3, .7)
    g.box((cx, cy, h + 1.9), (w * r.uniform(.25, .5), d * r.uniform(.25, .5), 3.8), rd)      # lift house
    for _ in range(r.randrange(1, 4)):
        a, b, k = x0 + w * r.uniform(.12, .88), y0 + d * r.uniform(.12, .88), r.uniform(.8, 1.6)
        g.lathe([(k, 0), (k, 1.8 * k), (k * .8, 2.1 * k), (.0001, 2.2 * k)], M("pipe_grey"), 12, T(a, b, h + r.uniform(0, 1.2)))
    for _ in range(r.randrange(1, 4)):
        a, b, k = x0 + w * r.random(), y0 + d * r.random(), r.uniform(3, 9)
        g.cyl((a, b, h), (a, b, h + k), .07, M("steel_dark"), 5)
        for q in range(4):
            g.cyl((a - .7 + .1 * q, b, h + k - .3 - .45 * q), (a + .7 - .1 * q, b, h + k - .3 - .45 * q), .03, M("steel_dark"), 4)


def tower(g, r, x, y, w, d, h, mat, seed):
    """High-rise with setbacks and full-height re-entrant bays."""
    block(g, x, y, x + w, y + d, h * r.uniform(.72, .92), mat, seed)
    k = r.uniform(.10, .22)
    block(g, x + w * k, y + d * k, x + w * (1 - k), y + d * (1 - k), h, mat, seed + 300)
    n = max(2, int(w / 4.5))
    for i in range(n + 1):                                    # fins between the bays, on the two faces that matter
        for yy in (y - .35, y + d + .35):
            g.box((x + w * i / n, yy, h * .36), (.55, .8, h * .72), M("render_dark"))
    m = max(2, int(d / 4.5))
    for i in range(m + 1):
        for xx in (x - .35, x + w + .35):
            g.box((xx, y + d * i / m, h * .36), (.8, .55, h * .72), M("render_dark"))


def terrace(g, r, x, side, w, h, seed, shop=True):
    """One walk-up on the street line: facade, floor ledges, balconies, lit shop, canopy, hanging AC."""
    y, o = (FARY, -1) if side > 0 else (NEARY, 1)             # o points into the street
    a, b = ((x, y), (x + w, y)) if side > 0 else ((x + w, y), (x, y))
    mt = r.choice(("lod_tong", "lod_tong_b"))
    wall(g, a, b, 3.6, h, mt, seed)
    e = y - o * 12
    for xx, p, q in ((x, (x, e), (x, y)), (x + w, (x + w, y), (x + w, e))):
        wall(g, *((p, q) if side > 0 else (q, p)), 0, h, mt, seed + 50)
    rd = M("render_dark")
    for f in range(int((h - 3.6) / 3.05)):
        g.box((x + w / 2, y + o * .10, 3.62 + f * 3.05), (w, .22, .16), rd)
        for i in range(int(w / 1.95)):
            q = r.random()
            if q < .20:
                g.box((x + .9 + i * 1.95, y + o * .28, 4.35 + f * 3.05), (.62, .5, .42), M("metal_box"))
            elif q < .34:
                g.box((x + .9 + i * 1.95, y + o * .38, 4.55 + f * 3.05), (1.5, .72, 1.5), M("cage_far"))
    g.box((x + w / 2, y + o * .22, 3.2), (w, .42, .85), M(r.choice(("render_dark", "taxi_red", "tarp_green"))))
    if shop:
        u, v = r.randrange(5) * .2, r.randrange(4) * .25
        g.quad((*a, .25), (*b, .25), (*b, 2.75), (*a, 2.75), M(r.choice(("shop_far", "shop_far", "shop_far_cool"))), ((u, v), (u + w / 9, v), (u + w / 9, v + .25), (u, v + .25)))
        if r.random() < .6:
            g.quad((x + .2, y, 2.95), (x + w - .2, y, 2.95), (x + w - .2, y + o * 1.5, 2.45), (x + .2, y + o * 1.5, 2.45), M(r.choice(("tarp_green", "tarp_red"))), ((0, 0), (w * 1.5, 0), (w * 1.5, 1), (0, 1)))


def figure(g, r, x, y, umb):
    """Someone eighty metres off: a cape, a head, an umbrella."""
    k = r.uniform(.92, 1.06)
    m = T(x, y, 0) @ S(k) @ Rz(r.uniform(0, 360))
    g.lathe([(.12, .05), (.30, .42), (.27, .9), (.21, 1.30), (.09, 1.46), (.0001, 1.48)], M(r.choice(("pon_dark", "pon_black", "pon_navy", "pon_olive", "pon_clear"))), 9, m)
    g.lathe([(.05, 1.44), (.10, 1.55), (.105, 1.64), (.07, 1.73), (.0001, 1.75)], M("hair"), 8, m)
    if umb:
        g.lathe([(.56, 1.80), (.42, 1.93), (.20, 2.02), (.0001, 2.05)], M(r.choice(("umb_black", "umb_black", "umb_clear", "umb_plaid"))), 10, m)


def street(coll, parts):
    r = random.Random(2024)
    g = Geo()                                                 # carriageway, footways, kerbs, paint
    pv, asp, kb = M("paver_bed"), M("asphalt"), M("kerb")
    for x0, x1 in ((W.X1 - .5, XE + 60), (XW - 40, W.X0 + .5)):
        g.quad((x0, W.KERB_N, W.ROAD_Z + .02), (x1, W.KERB_N, W.ROAD_Z + .02), (x1, W.KERB_F, W.ROAD_Z + .02), (x0, W.KERB_F, W.ROAD_Z + .02), asp)
        for y0, y1 in ((-12 if x0 < 0 else NEARY, W.KERB_N), (W.KERB_F, FARY)):
            g.quad((x0, y0, -.004), (x1, y0, -.004), (x1, y1, -.004), (x0, y1, -.004), M("pave_far"))
        for y in (W.KERB_N - .07, W.KERB_F + .07):
            g.box(((x0 + x1) / 2, y, -.09), (x1 - x0, .15, .19), kb)
        for y in (4.56, 10.36):
            g.quad((x0, y - .045, W.ROAD_Z + .026), (x1, y - .045, W.ROAD_Z + .026), (x1, y + .045, W.ROAD_Z + .026), (x0, y + .045, W.ROAD_Z + .026), M("lane_yellow"))
    g.obj("DIST_ground", coll)
    seed = 1
    for side in (1, -1):
        for x, end in (((87.5 if side > 0 else 90.0), XE), (XW, -34.2 if side > 0 else -34.2)):
            i, g = 0, Geo()
            while x < end - 4:
                w = min(r.uniform(8, 14), end - x)
                terrace(g, r, x, side, w, r.uniform(20, 38), seed)
                x += w; seed += 1; i += 1
                if i % 6 == 5:                                # a side street breaks the wall now and then
                    x += r.uniform(4, 7)
            g.obj(f"DIST_terrace_{'far' if side > 0 else 'near'}_{'e' if end > 0 else 'w'}", coll)
    # signs hung over the carriageway, thinning into the haze
    pool = ("far_hotel", "far_sauna", "far_noodle", "far_mahjong", "far_tea", "far_salon", "noodle", "jewel", "phone", "store")
    me = lambda n: parts.get(("s", n), lambda: sign(n, .2).mesh("sign_" + n, 35))
    n_ = 0
    for x0, x1, face in ((76, XE - 10, 180), (-40, XW + 8, 0)):
        x, k = x0, 0
        while (x < x1) if x1 > x0 else (x > x1):
            side = k % 2
            y = r.uniform(8.8, 12.2) if side else r.uniform(2.0, 6.0)
            o = place(me(pool[r.randrange(len(pool))]), f"SIGN_dist_{n_:03d}", coll, (x, y, r.uniform(4.6, 13.5)), face)
            o.matrix_world = o.matrix_world @ S(r.uniform(1.0, 1.75))
            k += 1; n_ += 1
            x += math.copysign(r.uniform(4.2, 9.4), x1 - x0)
    g = Geo()                                                 # lamp standards with their glowing heads, gantries, cables
    sd = M("steel_dark")
    for x in [*np.arange(74, XE, 21.0), *np.arange(-46, XW, -21.0)]:
        for y, o in ((W.KERB_F + .5, -1), (W.KERB_N - .5, 1)):
            xx = x + (7 if o > 0 else 0)
            g.cyl((xx, y, 0), (xx, y, 8.8), .07, sd, 6); g.cyl((xx, y, 8.8), (xx, y + o * 1.9, 9.0), .045, sd, 5)
            g.lathe([(.0001, .10), (.20, .05), (.22, -.04), (.0001, -.13)], M("lamp_far"), 10, T(xx, y + o * 1.9, 8.92))
        if r.random() < .7:
            cable(g, (x, FARY, r.uniform(7, 13)), (x + r.uniform(-5, 5), NEARY, r.uniform(7, 13)), r.uniform(.5, 1.5), .016, n=9)
    # the junction at the far end: a bright cross street closing the view
    for i in range(9):
        y = -30 + i * 9
        block(g, XE + 34, y, XE + 46, y + 8.6, r.uniform(36, 88), r.choice(("lod_tower", "lod_tower_b")), 700 + i, faces="w")
        g.quad((XE + 33.9, y + 8.4, .3), (XE + 33.9, y + .2, .3), (XE + 33.9, y + .2, 4.2), (XE + 33.9, y + 8.4, 4.2), M(("shop_far", "shop_far_cool")[i % 2]), ((0, 0), (.8, 0), (.8, .5), (0, .5)))
    g.obj("DIST_street_furniture", coll)
    for i in range(14):
        o = place(me(pool[i % len(pool)]), f"SIGN_dist_end_{i:02d}", coll, (XE + 33.0, -14 + i * 3.4, r.uniform(6, 26)), 180); o.matrix_world = o.matrix_world @ S(r.uniform(2.0, 3.4))
    g = Geo()
    for i in range(170):
        far = r.random() < .6
        x = r.uniform(37, 175)
        figure(g, r, x, r.uniform(11.2, 13.0) if far else r.uniform(1.6, 3.5), r.random() < .55)
    for i in range(34):
        figure(g, r, r.uniform(-90, -19), r.uniform(11.2, 13.0) if r.random() < .6 else r.uniform(.2, 3.4), r.random() < .55)
    g.obj("DIST_crowd", coll)


def lane(coll, parts):
    """The alley past its fortieth metre: narrower, wetter, strung with lamps, a neon street at the end."""
    xa, xb = W.ALLEY
    r = random.Random(77)
    y0 = FARY + 32
    g = Geo()
    g.quad((xa - .3, 59.5, -.004), (xb + .3, 59.5, -.004), (xb + .3, YA + 14, -.004), (xa - .3, YA + 14, -.004), M("asphalt"))
    y, k = y0, 0
    while y < YA:
        d = r.uniform(7, 12)
        for x, a, b in ((xa, (xa, y + d), (xa, y)), (xb, (xb, y), (xb, y + d))):
            o = 1 if x == xa else -1
            h = r.uniform(11, 24)
            wall(g, a[::1], b[::1], 2.9, h, "lod_tong", 900 + k) if x == xb else wall(g, a, b, 2.9, h, "lod_tong_b", 940 + k)
            g.quad((*a, 0), (*b, 0), (*b, 2.9), (*a, 2.9), M("shutter" if r.random() < .5 else "shop_far"), ((0, 0), (.6, 0), (.6, .25), (0, .25)))
            for q in range(int(d / 2.2)):
                yy = y + 1 + q * 2.2
                if r.random() < .5:
                    g.box((x + o * .28, yy, r.choice((3.6, 6.6, 9.6))), (.5, .62, .42), M("metal_box"))
                if r.random() < .28:
                    g.quad((x, yy - .8, 2.9), (x, yy + .8, 2.9), (x + o * .9, yy + .8, 2.5), (x + o * .9, yy - .8, 2.5), M(r.choice(("tarp_green", "tarp_red"))), ((0, 0), (3, 0), (3, 1), (0, 1)))
                g.cyl((x + o * .10, yy, 2.6), (x + o * .10, yy, 11), .05, M(r.choice(("pipe_cream", "steel_rust"))), 6)
            k += 1
        y += d
    for i, y in enumerate(np.arange(35.5, YA, 6.5)):          # caged lamps, one side then the other
        x, z = (xa + .6, 3.5) if i % 2 else (xb - .6, 3.3)
        g.lathe([(.03, .14), (.16, .02), (.17, 0)], M("steel_dark"), 12, T(x, y, z)); g.lathe([(.0001, .03), (.055, .01), (.06, -.04), (.0001, -.09)], M("bulb_far"), 10, T(x, y, z))
    for i in range(30):
        y = r.uniform(24, YA)
        cable(g, (xa, y, r.uniform(3.6, 10)), (xb, y + r.uniform(-3, 3), r.uniform(3.6, 10)), r.uniform(.2, .8), .012, n=9)
    for i in range(6):                                        # the cross street
        x = -26 + i * 9
        block(g, x, YA + 12, x + 8.6, YA + 24, r.uniform(26, 70), r.choice(("lod_tower", "lod_tong")), 800 + i, faces="s")
        g.quad((x, YA + 11.9, .2), (x + 8.4, YA + 11.9, .2), (x + 8.4, YA + 11.9, 3.4), (x, YA + 11.9, 3.4), M(("shop_far", "shop_far_cool")[i % 2]), ((0, 0), (.9, 0), (.9, .4), (0, .4)))
    for i in range(26):
        figure(g, r, r.uniform(xa + .5, xb - .5), r.uniform(43, YA), r.random() < .5)
    g.obj("DIST_lane", coll)
    pool = ("far_hotel", "far_sauna", "far_noodle", "far_tea", "far_salon", "far_mahjong")
    me = lambda n: parts.get(("s", n), lambda: sign(n, .2).mesh("sign_" + n, 35))
    for i in range(8):
        o = place(me(pool[i % 6]), f"SIGN_lane_{i:02d}", coll, ((-2.35, -.25)[i % 2], 44 + i * 8.5, r.uniform(3.6, 7.5)), -90); o.matrix_world = o.matrix_world @ S(r.uniform(.42, .66))
    for i in range(4):
        o = place(me(pool[(i * 5) % 6]), f"SIGN_lane_end_{i}", coll, (-4.6 + i * 2.3, YA + 11.0, r.uniform(4.5, 13)), -90); o.matrix_world = o.matrix_world @ S(r.uniform(.9, 1.3))


def skyline(coll):
    """Three tiers behind the street walls, 60 to 180 m high, out to 450 m."""
    r = random.Random(11)
    g, seed = Geo(), 1100
    clear = lambda x, w, y, d: not (x < 2.5 and x + w > -5.5 and y < YA + 26)          # keep the lane's sky slot open
    tiers = ((34, 74, 13, 20, (44, 78), 9), (96, 170, 16, 26, (74, 128), 8), (215, 400, 22, 36, (110, 182), 9))
    for t, (ya, yb, wa, wb, (ha, hb), rows) in enumerate(tiers):
        x = -170.0 - 60 * t
        while x < 330 + 70 * t:
            w = r.uniform(wa, wb)
            for sgn in (1, -1):                               # both sides of the street
                y = r.uniform(ya, yb)
                y0 = y if sgn > 0 else -y - w + 6
                if clear(x, w, y0, w) and (sgn > 0 or r.random() < .75):
                    tower(g, r, x, y0, w, w * r.uniform(.7, 1.1), r.uniform(ha, hb), r.choice(("lod_tower", "lod_tower_b")), seed)
                    seed += 1
            x += w + r.uniform(2, 9 + 6 * t)
    for x, y, w, h in ((-10.5, 142, 9, 118), (-1.2, 176, 12, 176), (-14, 236, 14, 168), (3.4, 128, 10, 92)):      # seen through the lane's own slot
        tower(g, r, x, y, w, w, h, r.choice(("lod_tower", "lod_tower_b")), seed); seed += 1
    q = random.Random(1999)                                   # between them, in front of the palest: a dark tenement slab with next to nobody up. Without it a quarter of the slot reads as open, glowing sky in Shot 04
    block(g, -3.5, 153, 8.0, 161, 78, "render_dark", 1999, faces="swe")
    for a, b in q.sample([(i, j) for i in range(6) for j in range(8, 25)], 11):
        xx, zz, u, v = -2.9 + a * 1.9, b * 3.05 + .9, q.randrange(4) / 4, q.randrange(4) / 4
        g.quad((xx, 152.94, zz), (xx + 1.1, 152.94, zz), (xx + 1.1, 152.94, zz + 1.3), (xx, 152.94, zz + 1.3), M("win_dim"), ((u, v), (u + .25, v), (u + .25, v + .25), (u, v + .25)))
    for i in range(16):                                       # and straight ahead, over the junction
        w = r.uniform(18, 30)
        tower(g, r, r.uniform(XE + 52, XE + 165), -95 + i * 13, w, w, r.uniform(90, 180), r.choice(("lod_tower", "lod_tower_b")), seed); seed += 1
    for i in range(7):
        w = r.uniform(16, 26)
        tower(g, r, XW - r.uniform(30, 130), -50 + i * 18, w, w, r.uniform(60, 130), "lod_tower", seed); seed += 1
    g.obj("SKYLINE", coll)


def build(coll):
    parts = Parts()
    street(coll, parts); lane(coll, parts); skyline(coll)
