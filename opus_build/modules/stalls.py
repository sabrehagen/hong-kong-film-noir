"""Hawker stalls: stainless carts, sagging striped tarps, bulbs, pots, waffle
rack, menu boards, vendors' shelves, foam boxes and crates."""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, frame, inst
from core.kit import Parts, place, sign, cable
from core.mats import M


def tarp(g, x0, x1, y0, y1, ze, zr, rise, mat="tarp_green", pair=.30, seed=0, drop=.17):
    """Hipped tarp: open to +Y and both X ends, eave height ze, ridge height zr.
    Stripes run eave to ridge and wrap the hips."""
    r = random.Random(seed)
    outer = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    inner = [(x0 + rise, y0), (x0 + rise * 1.05, y1 - rise * 1.05), (x1 - rise * 1.05, y1 - rise * 1.05), (x1 - rise, y0)]
    seg = [math.dist(outer[i], outer[i + 1]) for i in range(3)]
    L = sum(seg)
    n, m = int(L / .035), 16
    ph = r.uniform(0, 6)
    P, uv = [], []
    for i in range(n + 1):
        s = L * i / n
        k = 0
        while k < 2 and s > sum(seg[:k + 1]):
            k += 1
        t = (s - sum(seg[:k])) / seg[k]
        o = [outer[k][q] + (outer[k + 1][q] - outer[k][q]) * t for q in (0, 1)]
        q_ = [inner[k][q] + (inner[k + 1][q] - inner[k][q]) * t for q in (0, 1)]
        eave = ze - .050 * math.sin(math.pi * ((t * max(1, round(seg[k] / 1.0))) % 1)) - .012 * math.sin(s * 21 + ph)
        row, ur = [], []
        for j in range(m + 1):
            f = j / m
            z = eave + (zr - eave) * f - .115 * math.sin(math.pi * f) + .016 * math.sin(s * 13 + f * 5 + ph) * math.sin(math.pi * f)
            row.append((o[0] + (q_[0] - o[0]) * f, o[1] + (q_[1] - o[1]) * f, z)); ur.append((s / pair, f))
        P.append(row); uv.append(ur)
    P = np.array(P)
    g.grid(P, M(mat), uv=uv); g.grid(P, M(mat), uv=uv, flip=True)
    V, uv = [], []                                            # scalloped, wind-ruffled valance
    for i in range(n + 1):
        s = L * i / n
        a, b = P[max(0, i - 1), 0], P[min(n, i + 1), 0]
        nr = np.array((-(b - a)[1], (b - a)[0], 0)); nr /= max(np.linalg.norm(nr), 1e-6)
        sc = .035 * abs(math.sin(math.pi * s / pair * 2))
        V.append([P[i, 0] + nr * (.020 * math.sin(s * 24 + ph) * f + .008) - np.array((0, 0, (drop - .035 + sc) * f)) for f in np.linspace(0, 1, 5)])
        uv.append([(s / pair, f * .3) for f in np.linspace(0, 1, 5)])
    g.grid(V, M(mat), uv=uv); g.grid(V, M(mat), uv=uv, flip=True)
    a, b, c, d = inner                                        # ridge panel to the wall
    g.quad((*a, zr), (*b, zr), (*c, zr), (*d, zr), M(mat), ((0, 0), (0, 1), (8, 1), (8, 0))); g.quad((*d, zr), (*c, zr), (*b, zr), (*a, zr), M(mat), ((8, 0), (8, 1), (0, 1), (0, 0)))
    return P


def pot(g, x, y, z, r, h, fill, seed, n=60, spread=1.0):
    st = M("stainless")
    g.lathe([(.0001, 0), (r * .92, 0), (r * .97, .015), (r, h), (r + .010, h + .006), (r + .010, h - .004), (r - .006, h - .006), (r - .012, .02)], st, 36, T(x, y, z))
    rr = random.Random(seed)
    if fill == "lid":
        g.lathe([(r + .008, h + .006), (r * .7, h + .035), (.02, h + .045), (.018, h + .07), (.0001, h + .075)], st, 32, T(x, y, z))
        return
    g.lathe([(.0001, h * .72), (r - .01, h * .72)], M("curry"), 24, T(x, y, z))
    if fill == "ball":
        for i in range(n):
            a, q = rr.uniform(0, 6.283), r * .86 * math.sqrt(rr.random())
            k = .021 * rr.uniform(.9, 1.12)
            zz = z + h * .74 + .055 * spread * (1 - (q / r) ** 2) * rr.uniform(.3, 1.0) + .010
            g.lathe([(.0001, k), (k * .7, k * .7), (k, 0), (k * .7, -k * .7), (.0001, -k)], M("fishball"), 9, T(x + q * math.cos(a), y + q * math.sin(a), zz))
    else:
        for lv in range(2 if fill == "siumai" else 1):
            for i in range(-4, 5):
                for j in range(-4, 5):
                    px, py = i * .042 + lv * .02, j * .042
                    if math.hypot(px, py) < r * .86 - lv * .05:
                        k = .019
                        g.lathe([(.0001, 0), (k * .9, 0), (k * 1.08, .020), (k * .95, .034), (.0001, .038)], M("siumai"), 9, T(x + px, y + py, z + h * .74 + lv * .036))


def crate(g, x, y, z, L, D, H, mat, rz=0):
    m = T(x, y, z) @ Rz(rz)
    c = M(mat)
    for k in range(5):
        zz = H * (k + .5) / 5
        for sy in (-1, 1):
            g.box((0, sy * D / 2, zz), (L, .014, H / 5 - .022), c, m, bev=.003)
        for sx in (-1, 1):
            g.box((sx * L / 2, 0, zz), (.014, D, H / 5 - .022), c, m, bev=.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box((sx * (L / 2 - .008), sy * (D / 2 - .008), H / 2), (.034, .034, H), c, m, bev=.005)
    for t in np.linspace(-.6, .6, 4):
        for sy in (-1, 1):
            g.box((t * L / 2, sy * (D / 2 + .002), H / 2), (.018, .016, H), c, m)
    g.box((0, 0, .02), (L - .02, D - .02, .02), c, m)
    g.box((0, 0, H * .5), (L - .05, D - .05, H * .85), M("bag_black"), m, bev=.03)


def foam(g, x, y, z, L, D, H, rz=0, label=None, lid=True, seed=0):
    """Expanded-polystyrene seafood box with proud lid, straps and stencil."""
    m = T(x, y, z) @ Rz(rz)
    c = M("styrofoam")
    r = random.Random(seed)
    g.box((0, 0, H * .42), (L, D, H * .84), c, m, bev=.014)
    if lid:
        g.box((0, 0, H * .90), (L + .024, D + .024, H * .20), c, m, bev=.016)
    else:
        for sx in (-1, 1):
            g.box((sx * (L / 2 - .02), 0, H * .90), (.04, D, H * .16), c, m, bev=.01)
        for sy in (-1, 1):
            g.box((0, sy * (D / 2 - .02), H * .90), (L, .04, H * .16), c, m, bev=.01)
        g.box((0, 0, H * .87), (L - .08, D - .08, .03), M("ice"), m, bev=.01)
        for i in range(26):
            g.box((r.uniform(-.42, .42) * L, r.uniform(-.4, .4) * D, H * .90), (.035, .03, .025), M("ice"), m, bev=.007)
        for i in range(6):                                    # whole fish on ice
            y0 = (i - 2.5) * D * .145
            P = []
            for t in np.linspace(0, 1, 13):
                w = .036 * math.sin(math.pi * min(1, t * 1.12) ** .7) if t < .86 else .012 + (t - .86) * .16
                P.append([((t - .5) * L * .86, y0 + .020 * math.sin(t * 5 + i) + w * .55 * math.cos(a), H * .95 + .018 + w * math.sin(a) * (1 if t < .86 else 1.3)) for a in np.linspace(0, 6.283, 11)])
            g.grid(P, M("fish"), M=m)
            g.lathe([(.004, 0), (.0001, .002)], M("trim_black"), 8, m @ T(-.40 * L, y0 - .020, H * .95 + .028) @ Rx(80))
    if r.random() < .6 and lid:
        g.box((r.choice((-.2, .22)) * L, 0, H * .5), (.022, D + .028, H + .022), M("tape"), m)
    if label:
        w, h = L * .72, L * .72 * .26 / .50
        for sy in (-1, 1):
            q = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
            g.add([(sy * -a if sy > 0 else a, sy * (D / 2 + .0018), H * .20 + b) for a, b in q], [(0, 1, 2, 3)], M("sg_" + label), [[(0, 0), (1, 0), (1, 1), (0, 1)]], M=m)
        w = D * .80; h = w * .52
        for sx in (-1, 1):
            g.add([(sx * (L / 2 + .0018), sx * a, H * .20 + b) for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [(0, 1, 2, 3)], M("sg_" + label), [[(0, 0), (1, 0), (1, 1), (0, 1)]], M=m)


def bulb(g, x, y, z, top):
    g.cyl((x, y, z + .05), (x + .01, y, top), .0045, M("cable"), 5)
    g.cyl((x, y, z + .035), (x, y, z + .10), .019, M("black_plastic"), 12)
    g.lathe([(.017, .04), (.022, .022), (.036, -.008), (.041, -.036), (.032, -.066), (.012, -.080), (.0001, -.082)], M("bulb"), 18, T(x, y, z))


def cart(g, L=2.35, D=.68, H=.92, seed=0, front=1):
    """Local: centred on x, counter y -D/2..D/2, customers on +Y side."""
    st, al = M("stainless"), M("alu")
    g.box((0, 0, .53), (L, D, .74), st, bev=.012)
    g.box((0, .01, H - .012), (L + .10, D + .14, .028), st, bev=.006)
    for i in range(4):                                        # riveted door panels on the customer side
        x = -L / 2 + (i + .5) * L / 4
        for sy in (-1, 1):
            g.box((x, sy * (D / 2 + .005), .53), (L / 4 - .03, .012, .66), st, bev=.004)
            g.cyl((x + L / 8 - .055, sy * (D / 2 + .018), .48), (x + L / 8 - .055, sy * (D / 2 + .018), .60), .007, al, 6)
    for sx in (-1, 1):
        g.box((sx * (L / 2 + .005), 0, .53), (.012, D - .05, .66), st, bev=.004)
        for sy in (-1, 1):
            x, y = sx * (L / 2 - .16), sy * (D / 2 - .08)
            g.lathe([(.03, .022), (.066, .022), (.075, .012), (.075, -.012), (.066, -.022), (.03, -.022)], M("tyre"), 20, T(x, y, .076) @ Rx(90))
            g.box((x, y, .125), (.05, .055, .07), M("steel_dark"), bev=.006)
            g.cyl((sx * (L / 2 - .02), sy * (D / 2 - .02), H), (sx * (L / 2 - .02), sy * (D / 2 - .02), 2.28), .013, al, 8)
    g.box((0, -D / 2 + .10, 1.42), (L - .06, .22, .018), al); g.box((0, -D / 2 + .10, 1.80), (L - .06, .22, .018), al)   # vendor-side shelves
    r = random.Random(seed)
    x = -L / 2 + .15
    while x < L / 2 - .15:
        for z in (1.43, 1.81):
            if r.random() < .8:
                k = r.random()
                if k < .4:
                    g.lathe([(.0001, 0), (.045, 0), (.045, .13), (.018, .17), (.018, .20), (.0001, .20)], M(r.choice(("curry", "bucket_red", "food_white"))), 14, T(x, -D / 2 + .10, z))
                else:
                    g.box((x, -D / 2 + .10, z + .07), (.10, .12, .14), M(r.choice(("cardboard", "food_white", "stainless", "crate_blue"))), bev=.006)
        x += r.uniform(.13, .2)


def pans(g, seed, mir=1):
    H = .925
    pot(g, -.78 * mir, .10, H, .225, .105, "ball", seed, 120, 1.4)
    pot(g, -.36 * mir, .16, H, .165, .075, "siumai", seed + 1)
    pot(g, -.28 * mir, -.16, H, .150, .150, "lid", seed + 2)
    pot(g, .08 * mir, -.10, H, .200, .185, "lid", seed + 3)
    pot(g, .16 * mir, .20, H, .120, .080, "ball", seed + 4, 36, .8)
    st = M("stainless")
    for q in range(3):                                        # skewers in a tin
        g.lathe([(.0001, 0), (.045, 0), (.045, .11), (.043, .11), (.043, .01)], st, 16, T((-.06 + q * .0) * mir, .27, H))
        for a in range(5):
            g.cyl((-.06 * mir, .27, H + .02), (-.06 * mir + .02 * math.cos(a * 1.3 + q), .27 + .02 * math.sin(a * 1.3 + q), H + .23), .0022, M("cardboard"), 4)
    # egg-waffle rack, tilted to the customer
    m = T(.72 * mir, .10, H + .02) @ Rz(16 * mir) @ Rx(-24)
    g.box((0, -.02, .19), (.40, .012, .40), M("steel_dark"), m)
    for x in (-.2, 0, .2):
        g.box((x, .0, .19), (.010, .05, .40), M("alu"), m)
    for z in (.0, .13, .26, .39):
        g.box((0, .015, z), (.42, .08, .010), M("alu"), m)
    for i in range(8):
        for j in range(8):
            k = .024
            g.lathe([(.0001, k), (k * .7, k * .75), (k, .1 * k), (k * .85, -k * .4), (.0001, -k * .5)], M("waffle"), 10, m @ T(-.172 + i * .049, .020, .024 + j * .049) @ Rx(-90))


def near_stall(coll, parts):
    cx, cy = W.CART_N
    L = T(cx, cy + .22, 0)
    g = Geo(); g.M = L
    cart(g, seed=4); pans(g, 10, 1)
    g.obj("STALL_near_cart", coll)
    g = Geo()
    P = tarp(g, cx - 1.62, cx + 1.75, W.WALL_N + .04, 2.98, 2.20, 2.70, .92, "tarp_green", .30, 3)
    al = M("alu")
    for x in (cx - 1.58, cx + 1.70):
        for y in (W.WALL_N + .10, 2.92):
            if y > 2 and x < cx:
                continue                                       # guyed corner, keeps the counter open
            g.cyl((x, y, 0), (x, y, 2.18), .016, al, 8)
        g.cyl((x, W.WALL_N + .10, 2.17), (x, 2.92, 2.17), .014, al, 8)
    g.cyl((cx - 1.58, 2.92, 2.17), (cx + 1.70, 2.92, 2.17), .014, al, 8); g.cyl((cx - .7, 1.95, 2.66), (cx + .8, 1.95, 2.66), .014, al, 8)
    g.cyl((cx - 1.58, 2.92, 2.17), (cx - .7, 1.95, 2.66), .012, al, 8)
    g.obj("STALL_near_tarp", coll)
    g = Geo()
    for x, y, z in ((cx - 1.18, 2.36, 2.02), (cx - 1.06, 2.22, 1.97), (cx - .62, 2.10, 2.03), (cx + .15, 2.05, 2.02), (cx + .85, 2.10, 2.0)):
        bulb(g, x, y, z, 2.50)
    g.obj("STALL_near_bulbs", coll)
    me = parts.get("menu", lambda: sign("menu", .03, casing="wood_dark", back=False).mesh("sign_menu", 35))
    o = place(me, "SIGN_menu_near", coll, (cx - 1.10, 1.93, 1.82), 172); o.matrix_world = o.matrix_world @ S(.60)
    # foam boxes and crates by the steps: right foreground of Shot 05, centre of Shot 06
    g = Geo()
    g.M = T(.32, .02, 0)
    crate(g, 1.36, 2.42, 0, .56, .36, .30, "crate_green", 84); crate(g, 1.36, 2.42, .31, .56, .36, .24, "crate_green", 86)
    crate(g, 1.34, 1.98, 0, .56, .36, .30, "crate_red", 92); crate(g, 1.36, 1.98, .31, .56, .36, .24, "crate_red", 90)
    foam(g, 1.36, 2.32, .56, .62, .42, .32, 96, "seafood_box", seed=1)
    foam(g, 1.40, 2.10, .885, .56, .38, .25, 82, "lobster_box", seed=2)
    foam(g, .66, 1.72, 0, .60, .42, .33, 63, "seafood_box", seed=3); foam(g, .65, 1.72, .335, .60, .42, .30, 58, "lobster_box", lid=False, seed=4)
    foam(g, 1.16, 1.46, 0, .56, .40, .32, 85, "lobster_box", seed=5); foam(g, 1.14, 1.48, .325, .56, .40, .30, 92, "seafood_box", seed=6)
    foam(g, 1.15, 1.46, .63, .52, .38, .26, 80, None, seed=7)
    g.M = T(0, 0, 0)
    crate(g, 2.02, 1.12, 0, .52, .36, .28, "crate_blue", 5); crate(g, 2.02, 1.12, .29, .52, .36, .28, "crate_red", -4)
    g.lathe([(.0001, .0), (.13, 0), (.155, .30), (.165, .30), (.165, .31), (.148, .31), (.125, .02)], M("bucket_red"), 26, T(2.12, 1.62, 0))
    P = []                                                    # red carrier bag on the pole
    for t in np.linspace(0, 1, 8):
        P.append([((.02 + .085 * math.sin(math.pi * t ** .8)) * math.cos(a) * (1 + .12 * math.sin(3 * a)), (.02 + .07 * math.sin(math.pi * t ** .8)) * math.sin(a), -t * .30) for a in np.linspace(0, 6.283, 14)])
    g.grid(P, M("bag_plastic"), M=T(cx - 1.52, 1.10, 1.90))
    g.obj("STALL_near_boxes", coll)


def far_stall(coll, parts):
    cx, cy = -5.45, 11.25
    L = T(cx, cy, 0) @ Rz(180)
    g = Geo(); g.M = L
    cart(g, seed=9); pans(g, 30, -1)
    P = tarp(g, -1.95, 1.75, -.95, .92, 2.22, 2.72, .80, "tarp_green", .30, 8)
    for x in (-1.90, 1.70):
        for y in (-.9, .88):
            g.cyl((x, y, 0), (x, y, 2.2), .016, M("alu"), 8)
    for x, y, z in ((-1.2, .42, 2.0), (-.45, .50, 1.97), (.35, .45, 2.0), (1.15, .42, 1.96)):
        bulb(g, x, y, z, 2.5)
    g.obj("STALL_far", coll)
    me = parts.c["menu"]
    o = place(me, "SIGN_menu_far", coll, (cx - .86, cy - .72, 1.80), -88); o.matrix_world = o.matrix_world @ S(.92)
    g = Geo()
    x0 = cx + 1.75
    foam(g, x0, 11.05, 0, .60, .42, .34, 4, "lobster_box", seed=21); foam(g, x0 + .02, 11.05, .345, .58, .42, .32, -3, "seafood_box", seed=22); foam(g, x0 - .01, 11.05, .67, .54, .40, .27, 2, "lobster_box", seed=23)
    foam(g, cx - 1.75, 10.98, 0, .60, .42, .33, -6, "seafood_box", seed=24); foam(g, cx - 1.73, 10.98, .335, .60, .42, .31, 3, "seafood_box", seed=25)
    foam(g, cx - 1.15, 10.92, 0, .56, .40, .30, 6, None, seed=26)
    g.lathe([(.0001, .0), (.13, 0), (.155, .30), (.165, .30), (.165, .31), (.148, .31), (.125, .02)], M("bucket_red"), 26, T(cx - .72, 10.80, 0))
    crate(g, x0 + .75, 11.2, 0, .52, .36, .28, "crate_blue", 5); crate(g, x0 + .75, 11.2, .29, .52, .36, .28, "crate_green", -5)
    g.obj("STALL_far_boxes", coll)


def chestnut(coll, parts):
    cx, cy = 11.6, 2.22
    g = Geo(); g.M = T(cx, cy, 0)
    st = M("stainless")
    cart(g, 1.5, .62, .90, 14)
    g.lathe([(.0001, 0), (.26, .03), (.34, .14), (.35, .15), (.33, .14), (.25, .06)], M("steel_dark"), 28, T(-.35, .02, .92))
    r = random.Random(6)
    for i in range(120):
        a, q = r.uniform(0, 6.283), .29 * math.sqrt(r.random())
        g.lathe([(.0001, .016), (.016, .006), (.0001, -.012)], M("waffle" if i % 3 else "fishball"), 7, T(-.35 + q * math.cos(a), .02 + q * math.sin(a), 1.04 + .06 * (1 - (q / .3) ** 2)))
    pot(g, .30, .05, .92, .18, .08, "ball", 44, 50)
    tarp(g, -1.05, 1.0, -.95, .85, 2.10, 2.45, .55, "tarp_green", .30, 15, .12)
    for x in (-.98, .95):
        g.cyl((x, .80, 0), (x, .80, 2.1), .014, M("alu"), 8)
    for x in (-.55, .1, .6):
        bulb(g, x, .35, 1.92, 2.3)
    g.obj("STALL_chestnut", coll)
    o = place(parts.get("cn", lambda: sign("chestnut", .10, double=True).mesh("sign_chestnut", 35)), "SIGN_chestnut", coll, (cx - 1.02, cy + .55, 2.26), 180); o.matrix_world = o.matrix_world @ S(.95)


def build(coll):
    parts = Parts()
    near_stall(coll, parts); far_stall(coll, parts); chestnut(coll, parts)
