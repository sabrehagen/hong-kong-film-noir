"""Rain, splashes, hawker steam, exhaust and street haze (all real geometry or
Cycles volumes; nothing is faked in post)."""
import math, random
import bpy
import numpy as np
from core import world as W
from core.geo import Geo, T, Rz, Rx, S, key, fcurves
from core.mats import M

SLANT = (.105, -.045)                                        # wind: dx, dy per metre fallen
TOP, BOT = 13.0, -.1
DRY = [((W.CART_N[0] - 1.75, W.WALL_N), (W.CART_N[0] + 1.85, 3.0), 2.5), ((W.CART_F[0] - 1.8, 10.3), (W.CART_F[0] + 2.0, 12.2), 2.5), ((10.4, .8), (12.8, 3.2), 2.4), ((-9.8, 12.7), (-4.4, 13.9), 4.3)]


def dry(x, y, z):
    for (x0, y0), (x1, y1), h in DRY:
        if x0 < x < x1 and y0 < y < y1 and z < h:
            return True
    v = x * W.V[0] + y * W.V[1]
    return v < .10 or (x > 2.1 and y < W.WALL_N + .05)


def streaks(name, coll, n, box, seed, wmin, wmax, lmin, lmax):
    r = np.random.default_rng(seed)
    (x0, x1), (y0, y1) = box
    p = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n), r.uniform(BOT, TOP, n)], 1)
    p = p[[not dry(*q) for q in p]]
    path = np.array([k[1:3] for k in W.CAM])                 # keep streaks off the lens: nothing closer than an arm-free metre
    path = np.concatenate([path[:-1] + (path[1:] - path[:-1]) * t for t in np.linspace(0, 1, 8)])
    base = p[:, :2] + np.outer(p[:, 2] - 1.65, SLANT)
    p = p[np.sqrt(((base[:, None] - path[None]) ** 2).sum(-1)).min(1) > 1.15]
    n = len(p)
    L = r.uniform(lmin, lmax, n)[:, None]
    w = r.uniform(wmin, wmax, n)[:, None]
    d = np.array((SLANT[0], SLANT[1], -1.0)); d /= np.linalg.norm(d)
    a = r.uniform(0, np.pi, n)
    s1 = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    s2 = np.stack([-np.sin(a), np.cos(a), np.zeros(n)], 1)
    tip, tail = p + d * L * .5, p - d * L * .5
    mid = p + d * L * .22
    V = np.stack([tip, mid + s1 * w, mid - s1 * w * .5 + s2 * w * .87, mid - s1 * w * .5 - s2 * w * .87, tail], 1).reshape(-1, 3)
    F = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)])
    F = (F[None] + np.arange(n)[:, None, None] * 5).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.materials.append(M("rain"))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update()
    H = TOP - BOT
    for k in (0, 1):                                         # two stacked copies wrap seamlessly
        o = bpy.data.objects.new(f"{name}_{k}", me)
        coll.objects.link(o)
        T_ = H / 8.2 * 30                                    # frames per wrap at 8.2 m/s
        off = lambda t: (SLANT[0] * H * t, SLANT[1] * H * t, -H * t)
        key(o, "location", [(1, off(k - 1)), (1 + T_, off(k))], "LINEAR")
        for fc in fcurves(o.animation_data):
            fc.modifiers.new("CYCLES")
        o.visible_shadow = False
        o.visible_diffuse = False


def volume(coll, name, mat, c, s):
    g = Geo()
    g.box((0, 0, 0), s, M(mat))
    o = g.obj(name, coll, T(*c))
    o.visible_shadow = True
    return o


def splash(coll):
    """Tyre bow-wave for KF 3627 and droplet crowns pocking the wet ground."""
    r = random.Random(4)
    g = Geo()
    dm = M("droplet")
    def drop(x, y, z, k):
        g.add([(x, y, z + k), (x + k, y, z), (x, y + k, z), (x - k, y, z), (x, y - k, z), (x, y, z - k)], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], dm, smooth=True)
    for wx in (1.40, -1.385):
        for i in range(2600):
            t = abs(r.gauss(0, .42))
            a = r.gauss(0, .35)
            h = max(0, .34 * math.sin(min(1, t / .95) * math.pi) * r.random() ** 1.2)
            side = 1 if r.random() < .78 else -1
            drop(wx - .10 - t * 1.05 - r.random() * .12, side * (.80 + t * (.55 + .35 * a)), .012 + h, r.uniform(.0012, .0048))
    o = g.obj("SPLASH_KF3627", coll)
    from modules.vehicles import TRAFFIC
    ks = TRAFFIC["KF3627"][0]
    key(o, "location", [(f, (x, y, W.ROAD_Z + .035)) for f, x, y, h in ks])
    key(o, "rotation_euler", [(f, (0, 0, math.radians(h))) for f, x, y, h in ks])
    g = Geo()
    for i in range(1500):
        x, y = r.uniform(-7, 12), r.uniform(1.0, 10.5)
        if y < 4.35 or dry(x, y, .5):
            continue
        z = W.ROAD_Z + .05 if y > 4.3 else .004
        k = r.uniform(.5, 1.0)
        for q in range(5):
            a = q * 1.257 + r.random()
            drop(x + .014 * k * math.cos(a), y + .014 * k * math.sin(a), z + .010 * k + r.random() * .012, .0011 * k)
        drop(x, y, z + .028 * k, .0015 * k)
    g.obj("SPLASH_crowns", coll)


def build(coll):
    streaks("RAIN_near", coll, 9000, ((-7.5, 9), (-.5, 9.5)), 1, .00045, .00085, .10, .24)
    streaks("RAIN_mid", coll, 26000, ((-13, 24), (3, 13.6)), 2, .0009, .0016, .16, .36)
    streaks("RAIN_far", coll, 16000, ((20, 62), (1, 13.6)), 3, .0020, .0034, .30, .60)
    cx, cy = W.CART_N
    volume(coll, "STEAM_near", "steam", (cx - .15, cy + .22, 1.92), (2.9, 1.7, 1.95))
    volume(coll, "STEAM_far", "steam", (W.CART_F[0] + .2, W.CART_F[1] - .02, 1.92), (2.7, 1.6, 1.95))
    volume(coll, "STEAM_chestnut", "steam_b", (11.5, 2.2, 1.85), (1.4, 1.1, 1.7))
    ex = volume(coll, "EXHAUST_LD7281", "exhaust", (-2.95, .45, .34), (1.5, 1.1, .75))
    from modules.vehicles import TRAFFIC
    root = bpy.data.objects.new("EXHAUST_rig", None)
    coll.objects.link(root)
    ks = TRAFFIC["LD7281"][0]
    key(root, "location", [(f, (x, y, W.ROAD_Z + .035)) for f, x, y, h in ks])
    key(root, "rotation_euler", [(f, (0, 0, math.radians(h))) for f, x, y, h in ks])
    b = ex.matrix_world.copy(); ex.parent = root; ex.matrix_basis = b
    volume(coll, "MIST_street", "mist", (29, 26, 24), (130, 54, 48.6))
    splash(coll)
