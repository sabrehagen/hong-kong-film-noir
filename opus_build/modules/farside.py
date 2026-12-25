"""Far side of the street: Kam Wah Cafe, siu mei shop, the pawn alley, Wing On
Dispensary, Golden Dragon and the receding tenements and towers."""
import math, random
import numpy as np
from mathutils import Matrix
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, inst
from core.kit import Parts, cable, place, shopfront, sign, tenement, truss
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
    g.grid(P, M(mat), uv=uv); g.grid(P, M(mat), uv=uv, flip=True)
    if drop:
        d = 1 if y1 > y0 else -1
        V, uv = [], []
        for i in range(nx + 1):
            t = i / nx
            x, y, z = P[i][-1]
            sc = scallop * abs(math.sin(t * math.pi * max(1, stripes)))
            V.append([(x, y + d * (.012 + .022 * math.sin(t * 52 + ph) * s), z - (drop - sc) * s) for s in np.linspace(0, 1, 6)])
            uv.append([(t * stripes, s) for s in np.linspace(0, 1, 6)])
        g.grid(V, M(mat), uv=uv); g.grid(V, M(mat), uv=uv, flip=True)


def cafe(coll, parts):
    x0, x1 = -9.6, -4.72
    shopfront("CAFE_front", coll, T(x0, Y + .02, 0), x1 - x0, 2.75, 3.0, "cafe", 3)
    g = Geo()
    pier(g, x0 - .5, x0); pier(g, x1, x1 + .22)
    g.box(((x0 + x1) / 2, Y + .1, 3.2), (x1 - x0, .24, .8), M("render_dark"))
    awning(g, x0 - .55, x1 + .18, 5.05, Y - .02, 4.12, Y - 1.12, "tarp_red", 0, .16, .10, 1)
    for x in (x0 - .5, (x0 + x1) / 2, x1 + .12):             # awning irons
        g.tube([(x, Y, 4.0), (x, Y - 1.1, 4.08)], .016, M("steel_dark"), 6); g.tube([(x, Y - 1.1, 4.08), (x, Y - .02, 5.0)], .014, M("steel_dark"), 6)
    g.cyl((x0 - .55, Y - 1.12, 4.10), (x1 + .18, Y - 1.12, 4.10), .02, M("steel_dark"), 8)
    # neon frame round the maroon fascia
    zc, yy = 3.52, Y - 1.10
    xm = -6.66
    a, b = xm - 2.09, xm + 2.09
    g.tube([(a, yy - .05, zc - .49), (b, yy - .05, zc - .49), (b, yy - .05, zc + .48), (a, yy - .05, zc + .48)], .011, M("neon_gold"), 7, closed=True)
    for i in range(5):                                       # downlights under the fascia
        x = x0 + .5 + i * 1.0
        g.lathe([(.05, .05), (.055, 0), (.0001, .0)], M("bulb_far"), 12, T(x, Y - .55, 2.92))
    g.obj("CAFE_dressing", coll)
    o = place(sign("kamwah_fascia", .14).mesh("sign_kamwah_fascia", 35), "SIGN_kamwah_fascia", coll, (xm, yy, zc), -90)
    o.matrix_world = o.matrix_world @ S(.87)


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
    g.box(((x0 + x1) / 2, Y + .10, 3.05), (x1 - x0, .26, .95), M("render_dark"))
    for z in (1.02, 2.55):
        g.box(((x0 + x1) / 2, Y - .14, z), (x1 - x0, .04, .05), M("alu"))
    for i in range(4):
        g.box((x0 + (x1 - x0) * i / 3, Y - .14, 1.78), (.035, .04, 1.5), M("alu"))
    g.quad((x0, Y - .15, 1.02), (x1, Y - .15, 1.02), (x1, Y - .15, 2.55), (x0, Y - .15, 2.55), gl)
    g.cyl((x0, Y + .12, 2.42), (x1, Y + .12, 2.42), .012, st, 8)
    r = random.Random(2)
    for i in range(9):                                       # roast geese, char siu, crispy pork
        x = x0 + .13 + i * .143
        g.tube([(x, Y + .12, 2.45), (x + .01, Y + .12, 2.36), (x - .01, Y + .12, 2.32)], .004, st, 5)
        k = i % 3
        if k == 0:
            g.lathe([(.0001, .0), (.030, -.05), (.026, -.12), (.055, -.20), (.082, -.31), (.070, -.40), (.03, -.46), (.0001, -.47)], M("roast"), 14, T(x, Y + .12, 2.32) @ Rz(r.uniform(0, 180)) @ T() )
            for s in (-1, 1):
                g.tube([(x + s * .04, Y + .10, 1.98), (x + s * .07, Y + .08, 1.90), (x + s * .05, Y + .08, 1.82)], [.026, .018, .010], M("roast"), 7)
        elif k == 1:
            for s in (-1, 0, 1):
                g.box((x + s * .035, Y + .12, 2.14 - .02 * abs(s)), (.032, .045, .36 + .05 * s), M("roast"), bev=.012)
        else:
            g.box((x, Y + .12, 2.10), (.11, .05, .42), M("roast"), bev=.02)
    for i in range(5):
        g.lathe([(.0001, 0), (.13, 0), (.15, .045), (.14, .045), (.12, .01)], st, 20, T(x0 + .15 + i * .28, Y - .0, 1.04))
        for q in range(9):
            g.lathe([(.0001, .03), (.022, .02), (.026, 0), (.0001, -.01)], M("roast"), 8, T(x0 + .15 + i * .28 + r.uniform(-.08, .08), Y + r.uniform(-.08, .08), 1.08))
    for x in (x0 + .3, (x0 + x1) / 2, x1 - .3):
        g.lathe([(.0001, .06), (.028, .045), (.032, .02), (.0001, -.012)], M("bulb_far"), 12, T(x, Y - .02, 2.36)); g.cyl((x, Y - .02, 2.42), (x, Y - .02, 2.62), .004, M("cable"), 5)
    g.obj("SIUMEI_shop", coll)
    place(sign("siumei_shop", .16).mesh("sign_siumei_shop", 35), "SIGN_siumei_shop", coll, ((x0 + x1) / 2 - .02, Y - .24, 2.98), -90)


def pharmacy(coll, parts):
    x0, x1 = 1.55, 7.9
    shopfront("PHARM_front", coll, T(x0, Y + .02, 0), x1 - x0, 2.62, 2.4, "goods", 7)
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
    place(sign("wingon", .20, casing="metal_box").mesh("sign_wingon", 35), "SIGN_wingon", coll, (4.35, Y - .34, 2.93), -90)


def alley(coll, parts):
    """Deep crowded side lane: stacked signs, AC units, drips, warm depth."""
    xa, xb = W.ALLEY
    for nm, Mw, seed in (("ALLEY_L", T(xa, Y, 0) @ Rz(90), 21), ("ALLEY_R", T(xb, Y + 32, 0) @ Rz(-90), 22)):
        tenement(nm, coll, parts, Mw, 32, 8, M("render_c" if seed == 21 else "render_b"), seed, 3.3, 3.0, .30, 2.3)
        g = Geo()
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
    for nm, x, y, z, face, d in (("manlee", -1.55, Y - .45, 3.62, -90, True), ("siumei_alley", -2.35, Y - .75, 3.0, -90, True), ("takhing", -.55, 17.6, 3.9, -90, True), ("medicine", -2.0, 21.5, 4.4, -90, True), ("manlee", -.4, 25, 3.7, -90, True), ("takhing", -1.8, 29, 4.6, -90, True)):
        place(parts.get(("s", nm), lambda: sign(nm, .20, d).mesh("sign_" + nm, 35)), "SIGN_" + nm, coll, (x, y, z), face)
    g = Geo()
    g.quad((-14, 46.5, 0), (12, 46.5, 0), (12, 46.5, 40), (-14, 46.5, 40), M("sky_tower_b"), ((0, 0), (.8, 0), (.8, .22), (0, .22)))
    g.obj("ALLEY_end", coll)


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
        g.box((x, Y - .10, 1.45), (.9, .05, .05), M("tube_cool"))
    g.obj("DRAGON_dressing", coll)


def towers(coll):
    g = Geo()
    def tower(x0, x1, y0, y1, h, m, s):
        ta, tb = M("sky_tower"), M("sky_tower_b")
        mt = ta if m == 0 else tb
        nu, nv = (24, 64) if m == 0 else (18, 60)
        def face(a, b, z=0):
            L = math.dist(a, b)
            u, v = L / 2.0 / nu, h / 3.0 / nv
            g.quad((*a, 0), (*b, 0), (*b, h), (*a, h), mt, ((s, s), (s + u, s), (s + u, s + v), (s, s + v)))
        face((x0, y0), (x1, y0)); face((x0, y1), (x0, y0)); face((x1, y0), (x1, y1)); face((x1, y1), (x0, y1))
    r = random.Random(4)
    for i, (x0, w, y, h) in enumerate(((-30, 14, 40, 62), (-14, 11, 58, 88), (-7.6, 5.0, 52, 78), (.8, 6.5, 55, 96), (9, 12, 44, 70), (23, 14, 60, 92), (40, 16, 48, 80), (60, 18, 55, 100),
                                    (4, 9, 74, 120), (-24, 10, 84, 110), (110, 14, -8, 90), (128, 20, 14, 120), (104, 12, 22, 72), (118, 12, -30, 100))):
        tower(x0, x0 + w, y, y + w, h, i % 2, r.random())
    for i, (x0, w, y, h) in enumerate(((20, 16, -46, 70), (44, 18, -52, 92), (72, 18, -44, 84), (-26, 16, -48, 66), (92, 10, -26, 96))):
        tower(x0, x0 + w, y, y + w, h, i % 2, r.random())
    g.obj("SKYLINE", coll)


def build(coll):
    parts = Parts()
    at = lambda x: T(x, Y, 0)
    tenement("FAR_A", coll, parts, at(-16), 13.1, 8, M("render_a"), 1, 4.6, 3.05, .30, 1.88, True)
    tenement("FAR_B", coll, parts, at(.35), 7.95, 9, M("render_b"), 2, 3.6, 3.05, .26, 1.92, True)
    tenement("FAR_C", coll, parts, at(8.3), 7.6, 7, M("render_c"), 3, 3.6, 3.1, .24, 1.85, True)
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
    cafe(coll, parts); siumei(coll, parts); pharmacy(coll, parts); alley(coll, parts); dragon(coll, parts); towers(coll)
