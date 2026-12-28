"""Far side of the street: Kam Wah Cafe, siu mei shop, the pawn alley, Wing On
Dispensary, Golden Dragon and the receding tenements and towers."""
import math, random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rx, Rz, S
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
        g.tube([(x, Y, 3.30), (x, aw[3] + .02, aw[2] - .02)], .016, M("steel_dark"), 6); g.tube([(x, Y, 4.02), (x, aw[3] + .02, aw[2] - .02)], .014, M("steel_dark"), 6)
    g.cyl((x0 - .55, aw[3], aw[2] - .01), (x1 + .18, aw[3], aw[2] - .01), .02, M("steel_dark"), 8)
    # neon frame round the maroon fascia
    zc, yy = 2.94, Y - 1.17                                    # hung from the awning bar, as in a real cha chaan teng
    xm, k_ = -6.46, .76
    a, b = xm - 2.39 * k_, xm + 2.39 * k_
    g.tube([(a, yy - .05, zc - .555 * k_), (b, yy - .05, zc - .555 * k_), (b, yy - .05, zc + .555 * k_), (a, yy - .05, zc + .555 * k_)], .011, M("neon_gold"), 7, closed=True)
    for x in (xm - 1.5, xm, xm + 1.5):                       # hanger straps to the awning bar
        g.box((x, yy + .08, zc + .47), (.03, .02, .22), M("steel_dark"))
    for i in range(5):                                       # downlights under the fascia
        x = x0 + .5 + i * 1.0
        g.lathe([(.05, .05), (.055, 0), (.0001, .0)], M("bulb_far"), 12, T(x, Y - .55, 2.90))
    g.obj("CAFE_dressing", coll)
    o = place(sign("kamwah_fascia", .14).mesh("sign_kamwah_fascia", 35), "SIGN_kamwah_fascia", coll, (xm, yy, zc), -90)
    o.matrix_world = o.matrix_world @ S(k_)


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
    for ks, xa, step, g.M, r_ in (("gcgpgcg", .13, .19, T(), r), ("cgcgpcgc", .10, .172, T(0, .21, -.13), random.Random(5))):      # a second rail hangs behind the first, a hand lower, and fills its gaps
        for i, k in enumerate(ks):                            # geese, char siu, crispy pork: every hanger distinct
            x = x0 + xa + i * step
            g.tube([(x, yy, 2.45), (x + .012, yy, 2.37), (x - .012, yy, 2.31)], .005, st, 5)
            if k == "g":
                m = T(x, yy, 2.31) @ Rz(r_.uniform(-30, 30)) @ S(1.0, .82, 1)
                g.lathe([(.0001, .01), (.026, -.02), (.021, -.09), (.024, -.16), (.058, -.22), (.090, -.33), (.092, -.42), (.070, -.52), (.030, -.58), (.0001, -.59)], ro if i % 4 else ck, 18, m)
                for sx in (-1, 1):                               # wings and drumsticks
                    g.tube([(sx * .070, 0, -.27), (sx * .108, -.01, -.33), (sx * .094, -.02, -.41)], [.017, .021, .008], ro, 8, M=m); g.tube([(sx * .045, -.01, -.50), (sx * .066, -.01, -.60), (sx * .052, -.01, -.69)], [.034, .021, .008], ro, 8, M=m)
                g.tube([(0, 0, -.02), (.015, -.02, .03), (.045, -.03, .03)], [.020, .019, .006], ck, 8, M=m)
            elif k == "c":
                for q, (dx, l) in enumerate(((-.052, .40), (0, .48), (.052, .36))):
                    P_ = [(x + dx + .008 * math.sin(t * 7 + q), yy + .010 * math.cos(t * 6 + q), 2.30 - l * t) for t in np.linspace(0, 1, 9)]
                    g.tube(P_, [.010 + .016 * math.sin(math.pi * min(1, t * 1.05 + .08)) ** .6 for t in np.linspace(0, 1, 9)], M("charsiu"), 9)
            else:
                g.box((x, yy, 2.05), (.155, .055, .46), M("charsiu"), bev=.018); g.box((x, yy - .030, 2.05), (.150, .014, .45), M("waffle"), bev=.006)
    g.M = T()
    for i in range(5):
        g.lathe([(.0001, 0), (.13, 0), (.15, .045), (.14, .045), (.12, .01)], st, 20, T(x0 + .15 + i * .28, Y - .0, 1.04))
        for q in range(9):
            g.lathe([(.0001, .03), (.022, .02), (.026, 0), (.0001, -.01)], M("roast"), 8, T(x0 + .15 + i * .28 + r.uniform(-.08, .08), Y + r.uniform(-.08, .08), 1.08))
    for x in (x0 + .3, (x0 + x1) / 2, x1 - .3):
        g.lathe([(.0001, .06), (.028, .045), (.032, .02), (.0001, -.012)], M("bulb_far"), 12, T(x, Y - .02, 2.36)); g.cyl((x, Y - .02, 2.42), (x, Y - .02, 2.62), .004, M("cable"), 5)
    g.obj("SIUMEI_shop", coll)
    place(sign("siumei_shop", .16).mesh("sign_siumei_shop", 35), "SIGN_siumei_shop", coll, ((x0 + x1) / 2 - .02, Y - .24, 2.98), -90)

def indoors(g, x, y, h, shirt="shirt_driver", seated=False, who=0, k=1.0, look=(6, 0, 0)):
    """Somebody behind a lit shop window: a photographed face and cropped or bobbed hair (modules/people.py), a real shirt or coat fitted to the body (core/garments.py),
    forearms down behind the counter or the table. Nothing is modelled past the cuffs."""
    from core import garments
    from modules.people import MIX, head
    z = 1.44 if not seated else 1.07
    keep = g.M.copy()
    g.M = keep @ T(x, y, 0) @ Rz(h) @ S(k)
    V, F, U, J = garments.fitted("male_casualsuit01", MIX[who])
    Q, _, _ = garments.arms(V, J, ((-.05, .22, -.97), (-.05, -.22, -.97)), ((.36, -.10, -.93), (.36, .10, -.93)))
    v, f, u = garments.pick(Q, F, U, V[:, 2] > J["pelvis"][2] - .02)
    v, f, u = garments.smooth(v, f, u, 1)
    g.add(v, f, M(shirt), u, True, M=T(0, 0, z))
    head(g, z, "bob" if who in (1, 3) else "crop", who, *look, locks=False, neat=True)
    g.M = keep


def pharmacy(coll, parts):
    x0, x1 = 1.55, 7.9
    r_ = random.Random(77)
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
    g = Geo()                                                 # the shop itself: a counter with its till and lamp, two in white coats, a lit weighing machine, posters on the glass
    gd = M("goods_lit")
    g.box((4.75, Y + 1.12, .50), (3.7, .46, 1.0), M("wood_dark"), bev=.012); g.box((4.75, Y + 1.12, 1.015), (3.8, .52, .03), M("alu"))
    for i in range(3):                                        # glass-fronted counter, three shelves of tins and boxes
        for q in range(26):
            u, v = r_.randrange(16) / 16, r_.randrange(8) / 8
            bw, bh = r_.uniform(.06, .12), r_.uniform(.12, .22)
            x = 2.98 + q * .137
            g.quad((x, Y + .885, .10 + i * .30), (x + bw, Y + .885, .10 + i * .30), (x + bw, Y + .885, .10 + i * .30 + bh), (x, Y + .885, .10 + i * .30 + bh), gd, ((u, v), (u + 1 / 16, v), (u + 1 / 16, v + 1 / 8), (u, v + 1 / 8)))
    g.box((5.9, Y + 1.10, 1.17), (.34, .34, .24), M("steel_case"), bev=.02); g.box((5.9, Y + .96, 1.34), (.26, .04, .12), M("dial"), bev=.006)      # till
    for x, w_ in ((3.35, .5), (4.2, .34)):                    # cough-sweet stand, card of combs
        g.box((x, Y + 1.0, 1.20), (w_, .20, .34), M("taxi_red" if w_ > .4 else "food_white"), T(x, Y + 1.0, 1.2) @ Rz(8) @ T(-x, -Y - 1.0, -1.2), bev=.008)
        g.quad((x - w_ * .42, Y + .885, 1.06), (x + w_ * .42, Y + .885, 1.06), (x + w_ * .42, Y + .885, 1.34), (x - w_ * .42, Y + .885, 1.34), gd, ((.1, .1), (.4, .1), (.4, .35), (.1, .35)))
    g.cyl((5.2, Y + 1.0, 1.03), (5.2, Y + 1.0, 1.42), .012, M("brass"), 8); g.lathe([(.11, 1.40), (.06, 1.50), (.02, 1.52)], M("tarp_green"), 18, T(5.2, Y + 1.0, 0))      # green-shaded counter lamp, warm underneath
    indoors(g, 4.62, Y + 1.62, -92, "coat_white", who=0, look=(14, -8, 3)); indoors(g, 6.45, Y + 1.60, -60, "coat_white", who=1, k=.95, look=(4, 16, -2))      # white coats, long washed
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
        g.lathe([(.05, .17), (.13, .12), (.17, 0), (.13, -.12), (.05, -.17)], M("taxi_red"), 24, T(x, Y + 1.0, 2.38)); g.lathe([(.055, .19), (.055, .16)], M("gold_leaf"), 16, T(x, Y + 1.0, 2.38)); g.lathe([(.055, -.16), (.055, -.19), (.012, -.20), (.016, -.42)], M("taxi_red"), 14, T(x, Y + 1.0, 2.38))
        g.cyl((x, Y + 1.0, 2.56), (x, Y + 1.0, 2.85), .004, M("cable"), 5)
    for i, (x, y) in enumerate(((9.75, 1.15), (11.25, 1.75), (12.85, 1.15), (14.35, 1.7))):      # round tables under white cloths, bowls, a teapot, a lazy Susan
        g.lathe([(.0001, .765), (.46, .765), (.475, .75), (.50, .52), (.49, .40)], M("food_white"), 40, T(x, Y + y, 0)); g.lathe([(.0001, .80), (.22, .80), (.225, .785), (.0001, .78)], M("wood_dark"), 28, T(x, Y + y, 0))
        for k in range(6):
            a = k * 1.047 + i
            g.lathe([(.0001, .0), (.030, .0), (.052, .035), (.056, .045), (.050, .043), (.0001, .012)], M("porcelain"), 14, T(x + .34 * math.cos(a), Y + y + .34 * math.sin(a), .768))
        g.lathe([(.0001, .0), (.05, .0), (.07, .05), (.045, .10), (.012, .12), (.0001, .135)], M("food_white"), 16, T(x, Y + y, .80)); g.tube([(x + .06, Y + y, .84), (x + .11, Y + y, .87), (x + .125, Y + y, .91)], .010, M("food_white"), 6)
        for k, a in enumerate((20, 160, 250)[: 3 if i % 2 else 2]):
            cx_, cy_ = x + .72 * math.cos(math.radians(a)), Y + y + .72 * math.sin(math.radians(a))
            indoors(g, cx_, cy_, a + 180 + r_.uniform(-14, 14), r_.choice(("shirt_work", "jumper", "shirt_check", "shirt_driver")), True, r_.randrange(6), r_.uniform(.94, 1.02), (r_.uniform(2, 20), r_.uniform(-24, 24), r_.uniform(-6, 6)))
            g.box((cx_ + .16 * math.cos(math.radians(a)), cy_ + .16 * math.sin(math.radians(a)), .70), (.05, .42, .62), M("wood_dark"), T(cx_, cy_, 0) @ Rz(a) @ T(-cx_, -cy_, 0), bev=.015)
    for x in (x0 + .55, x1 - .55):                            # shelves of brandy and gift boxes either side of the red wall
        for z in np.arange(.9, 2.5, .36):
            g.box((x, yb - .12, z), (.95, .26, .025), M("wood_dark"))
            for k in range(8):
                u, v = r_.randrange(16) / 16, r_.randrange(8) / 8
                xx, hh = x - .43 + k * .11, r_.uniform(.18, .29)
                g.quad((xx, yb - .22, z + .014), (xx + .085, yb - .22, z + .014), (xx + .085, yb - .22, z + hh), (xx, yb - .22, z + hh), M("goods_lit"), ((u, v), (u + 1 / 16, v), (u + 1 / 16, v + 1 / 8), (u, v + 1 / 8)))
    g.obj("DRAGON_interior", coll)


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
    cafe(coll, parts); siumei(coll, parts); pharmacy(coll, parts); alley(coll, parts); dragon(coll, parts)
