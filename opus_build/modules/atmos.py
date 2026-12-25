"""Rain, splashes, hawker steam, exhaust and street haze (all real geometry or
Cycles volumes; nothing is faked in post)."""
import math, random
import bpy
import numpy as np
from core import world as W
from core.geo import Geo, T, key, fcurves
from core.mats import M
from modules.vehicles import drive_root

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
        T_ = round(H / 8.2 * 30)                             # whole frames per wrap: the jump lands between shutters
        off = lambda t: (SLANT[0] * H * t, SLANT[1] * H * t, -H * t)
        key(o, "location", [(.5, off(k - 1)), (.5 + T_, off(k))], "LINEAR")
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


def rig_root(coll, name, car):
    """Empty riding on a car's track, for spray and exhaust."""
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    drive_root(root, car, .033)
    return root


def adopt(root, kids):
    for o in kids:
        b = o.matrix_world.copy(); o.parent = root; o.matrix_basis = b


def plume(g, wx, side, seed, reach=1.0):
    """Water thrown by one tyre: thin torn sheets curling out of the contact patch,
    breaking into drops and threads. All real geometry with a clear-water shader."""
    r = random.Random(seed)
    w, dm = M("water_sheet"), M("droplet")
    for k in range(5):                                       # overlapping ragged sheets
        a0, L, H = r.uniform(18, 46), r.uniform(.75, 1.15) * reach, r.uniform(.20, .40) * reach
        P = []
        for i in range(19):
            u = i / 18
            row = []
            for j in range(11):
                v = j / 10
                a = math.radians(a0 + 34 * (v - .5))
                out = .80 + .06 * v + L * u * math.sin(a)
                back = -.10 - L * u * math.cos(a) * 1.15
                z = .012 + H * (4 * u * (1 - .78 * u)) * (.35 + .65 * v) * (.85 + .15 * math.sin(9 * u + 5 * v + k))
                row.append((wx + back + .016 * math.sin(13 * v + 4 * u), side * out, max(.006, z)))
            P.append(row)
        g.grid(P, w, uv=[[(i / 18 + k * .37, j / 10 + k * .21) for j in range(11)] for i in range(19)])
    for i in range(520):
        u, a = r.betavariate(1.6, 1.5), math.radians(r.uniform(8, 62))
        L, H = r.uniform(.6, 1.45) * reach, r.uniform(.10, .46) * reach
        x, y, z = wx - .10 - L * u * math.cos(a) * 1.15, side * (.82 + L * u * math.sin(a)), .010 + H * 4 * u * (1 - .80 * u)
        k, s_ = r.uniform(.0012, .0034), r.uniform(2.0, 5.5)
        g.add([(x + k * s_, y, max(.004, z - k * s_ * .3)), (x, y + k, z), (x, y, z + k), (x, y - k, z), (x, y, z - k), (x - k * s_, y + side * k * s_ * .5, z + k * s_ * .4)],
              [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], dm, smooth=True)


def spray(coll):
    """KF 3627 through the gutter puddle; LD 7281 with a low wet wake and warm exhaust."""
    root = rig_root(coll, "SPRAY_rig_kf", "KF3627")
    g = Geo()
    for wx, side, k in ((1.40, 1, 1.0), (1.40, -1, .75), (-1.385, 1, .85), (-1.385, -1, .6)):
        plume(g, wx, side, int(wx * 10) + side * 7, k)
    kids = [g.obj("SPRAY_plume_kf", coll)]
    kids += [volume(coll, f"SPRAY_mist_{i}", "spray", (wx - .85, sy * 1.16, .30), (2.0, 1.05, .62)) for i, (wx, sy) in enumerate(((1.40, 1), (-1.385, 1), (-1.385, -1)))]
    adopt(root, kids)
    root = rig_root(coll, "SPRAY_rig_ld", "LD7281")
    g = Geo()
    for side in (1, -1):
        plume(g, -1.385, side, 40 + side, .34)
    adopt(root, [g.obj("SPRAY_wake_ld", coll), volume(coll, "SPRAY_mist_ld", "spray", (-2.35, 0, .20), (1.7, 1.9, .42)), volume(coll, "EXHAUST_LD7281", "exhaust", (-2.95, .45, .34), (1.5, 1.1, .75))])


def build(coll):
    streaks("RAIN_near", coll, 9000, ((-7.5, 9), (-.5, 9.5)), 1, .00045, .00085, .10, .24)
    streaks("RAIN_mid", coll, 26000, ((-13, 24), (3, 13.6)), 2, .0009, .0016, .16, .36)
    streaks("RAIN_far", coll, 16000, ((20, 62), (1, 13.6)), 3, .0020, .0034, .30, .60)
    streaks("RAIN_west", coll, 5000, ((-16, -3.5), (-1.5, 4)), 4, .0008, .0014, .14, .30)
    cx, cy = W.CART_N
    volume(coll, "STEAM_near", "steam", (cx - .33, cy + .02, 1.62), (2.05, 1.30, 1.50))
    volume(coll, "STEAM_near_drift", "steam_b", (cx + .1, cy + .55, 2.55), (2.7, 1.5, 1.7))
    volume(coll, "STEAM_far", "steam", (W.CART_F[0] - .62, W.CART_F[1] - .02, 1.66), (1.9, 1.35, 1.55))
    volume(coll, "STEAM_chestnut", "steam_b", (11.5, 2.2, 1.85), (1.4, 1.1, 1.7))
    volume(coll, "MIST_street", "mist", (29, 26, 24), (130, 54, 48.6))
    spray(coll)
