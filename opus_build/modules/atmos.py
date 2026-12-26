"""Rain, splashes, hawker steam, exhaust and street haze (all real geometry or
Cycles volumes; nothing is faked in post)."""
import math, random
import bpy
import numpy as np
from core import plumes, world as W
from core.geo import Geo, Rx, Ry, Rz, S, T, key, fcurves
from mathutils import Matrix, Vector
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


HOP = dict(sets=6, up=8, period=24, depth=.115)                 # splash beads: scatters taking turns, frames in the air, frames per turn, depth they wait at


def splashes(coll, n=5200):
    """Rain hitting the street: every impact throws up two or three beads that leave the water, slow, and fall back in.
    Six scatters follow each other four frames apart; each waits under the surface between turns and shifts sideways there,
    so nothing ever appears, vanishes or slides in view (checks/audit.py reads the keys back)."""
    path = np.array([k[1:3] for k in W.CAM])
    path = np.concatenate([path[:-1] + (path[1:] - path[:-1]) * t for t in np.linspace(0, 1, 8)])
    O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1.25), (0, 0, -1.25)])
    T6 = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    for s in range(HOP["sets"]):
        r = np.random.default_rng(500 + s)
        p = np.stack([r.uniform(-11, 16, n), r.uniform(-1.6, 12.6, n)], 1)
        p = p[[not dry(x, y, .3) for x, y in p]]
        p = p[np.sqrt(((p[:, None] - path[None]) ** 2).sum(-1)).min(1) > .55]
        p = p[np.hypot(p[:, 0] - W.STANCE[0], p[:, 1] - W.STANCE[1]) > 2.1]      # looked straight down on, a bead in the air is only a white dot: there the rings tell it
        q = np.repeat(p, 3, 0) + r.normal(0, .016, (len(p) * 3, 2))
        road = (q[:, 1] > W.KERB_N) & (q[:, 1] < W.KERB_F)
        z0 = np.where(road, W.ROAD_Z + .055 * np.sin(np.pi * np.clip((q[:, 1] - W.KERB_N) / (W.KERB_F - W.KERB_N), 0, 1)), 0.0)
        k = r.choice((.0012, .0016, .0021, .0027, .0036), len(q))
        c = np.column_stack([q, z0 + .001 + np.minimum(r.exponential(.020, len(q)), .090)])
        V = (c[:, None] + O[None] * k[:, None, None]).reshape(-1, 3)
        F = (T6[None] + np.arange(len(q))[:, None, None] * 6).reshape(-1, 3)
        me = bpy.data.meshes.new(f"SPRAY_splash_{s}")
        me.from_pydata(V.tolist(), [], F.tolist())
        me.materials.append(M("splash"))
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update()
        o = bpy.data.objects.new(f"SPRAY_splash_{s}", me)
        coll.objects.link(o)
        o.visible_shadow = o.visible_diffuse = False
        up, per, dz = HOP["up"], HOP["period"], HOP["depth"]
        t0, K, xy = 1 + s * per // HOP["sets"] - per, [], np.zeros(2)
        while t0 < W.FRAMES + per:
            for a in np.linspace(-1, 1, up + 1):              # a parabola in time: fast off the water, slow at the top
                K.append((t0 + (a + 1) * up / 2, (*xy, -dz * a * a)))
            xy = r.uniform(-.14, .14, 2)
            K += [(t0 + up + 3, (*K[-1][1][:2], -dz)), (t0 + per - 3, (*xy, -dz))]
            t0 += per
        key(o, "location", K, "LINEAR")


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
    """What a wheel at walking pace lifts out of a puddle, seen at 1/60 s: soft overlapping veils of
    atomised water, and drops that are only streaks along their own ballistic arc."""
    r = random.Random(seed)
    sm, vl, G = M("spray_streak"), M("spray_veil"), 9.81

    def launch():
        fan = r.random() < .62                                 # most of it leaves the tread in one flat sheet, the rest splashes anyhow
        el, az, v = (math.radians(r.gauss(19, 5)), math.radians(r.triangular(8, 48, 20)), r.triangular(2.2, 5.0, 3.4) * math.sqrt(reach)) if fan else (math.radians(r.triangular(5, 48, 15)), math.radians(r.triangular(6, 60, 26)), r.triangular(1.0, 3.2, 1.6) * math.sqrt(reach))
        return -v * math.cos(el) * math.cos(az), side * v * math.cos(el) * math.sin(az), v * math.sin(el)
    x0, y0 = wx - .14, side * .80
    for i in range(int(15000 * reach)):
        vx, vy, vz = launch()
        t = 2 * vz / G * r.betavariate(1.25, 1.35)
        p = np.array((x0 + r.uniform(-.12, .10) + vx * t, y0 + r.uniform(-.06, .06) + vy * t, .008 + vz * t - G * t * t / 2))
        vel = np.array((vx, vy, vz - G * t))
        d = vel * r.choice((.0018, .0026, .0036, .0050, .0080))                      # distance flown while the shutter is open
        if p[2] < .006 or p[2] + d[2] < .004:
            continue
        a = np.cross(d, (0, 0, 1)); a /= max(np.linalg.norm(a), 1e-6); b = np.cross(d, a); b /= max(np.linalg.norm(b), 1e-9)
        k = r.choice((.0006, .0008, .0010, .0013, .0017, .0024, .0034))
        q = p + d * .5
        g.add([p, q + a * k, q - a * k * .5 + b * k * .87, q - a * k * .5 - b * k * .87, p + d], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], sm, smooth=True)
    for i in range(int(4 * reach) + 1):                      # veils
        az, L, H = math.radians(r.uniform(8, 60)), r.uniform(.45, 1.05) * reach, r.uniform(.14, .36) * reach
        c, s = math.cos(az), math.sin(az)
        P = []
        for a in np.linspace(0, 1, 15):
            o = np.array((x0 - L * a * c * 1.15 + r.uniform(-.004, .004), y0 + side * L * a * s, 0))
            top = H * (4 * a * (1 - .80 * a)) * .9 + .05
            lean = .10 * math.sin(a * 5 + i)
            P.append([tuple(o + np.array((lean * v * s, side * lean * v * c, .004 + top * v))) for v in np.linspace(0, 1, 9)])
        u0 = r.uniform(0, 5)
        g.grid(P, vl, uv=[[(a, v + 0 * u0) for v in np.linspace(0, 1, 9)] for a in np.linspace(0, 1, 15)])


def spray(coll):
    """KF 3627 through the gutter puddle; LD 7281 with a low wet wake and warm exhaust."""
    root = rig_root(coll, "SPRAY_rig_kf", "KF3627")
    g = Geo()
    for wx, side, k in ((1.40, 1, 1.5), (1.40, -1, .75), (-1.385, 1, 1.15), (-1.385, -1, .6)):
        plume(g, wx, side, int(wx * 10) + side * 7, k)
    kids = [g.obj("SPRAY_plume_kf", coll)]
    kids += [volume(coll, f"SPRAY_mist_{i}", "spray", (wx - .75, sy * 1.22, .22), (1.7, 1.1, .46)) for i, (wx, sy) in enumerate(((1.40, 1), (-1.385, 1), (-1.385, -1)))]
    adopt(root, kids)
    root = rig_root(coll, "SPRAY_rig_ld", "LD7281")
    g = Geo()
    for side in (1, -1):
        plume(g, -1.385, side, 40 + side, .34)
    adopt(root, [g.obj("SPRAY_wake_ld", coll), volume(coll, "SPRAY_mist_ld", "spray", (-2.35, 0, .20), (1.7, 1.9, .42)), plume_vdb(coll, "EXHAUST_LD7281", "smoke2", "exhaust_vdb", T(-2.46, .50, .22) @ Ry(-76) @ S(.80, 1.5, 1), 1.25), plume_vdb(coll, "EXHAUST_LD7281_b", "smoke", "exhaust_vdb", T(-2.60, .42, .14) @ Ry(-84) @ S(.85, 1.7, 1), 1.7)])


def plume_vdb(coll, name, src, mat, m, h):
    """A simulated plume standing at matrix m, h metres tall. The files are Y-up."""
    path, H, (cx, cz) = plumes.bake(src)
    key_ = f"{src}_{mat}"
    d = bpy.data.volumes.get(key_)
    if d is None:
        d = bpy.data.volumes.new(key_)
        d.filepath = path
        d.materials.append(M(mat))
        d.render.space, d.render.step_size = "WORLD", .02
    o = bpy.data.objects.new(name, d)
    o.matrix_world = m @ S(h / H) @ Rx(90) @ T(-cx, 0, -cz)
    coll.objects.link(o)
    return o


def shear(x, y):
    """Lean a plume: x, y metres sideways per metre risen."""
    m = Matrix()
    m[0][2], m[1][2] = x, y
    return m


def steam(coll):
    """Thin plumes off every pot that lean with the draught as soon as they leave the lid, then roll out flat and drift
    along under the canvas; a wisp from the kettle in #408. Nothing stands up as a column in front of the menu."""
    cx, cy = W.CART_N
    for i, (dx, dy, h, w, ang, sx, sy, mt) in enumerate(((-.10, .10, .44, 1.45, 20, -.34, .30, "steam_vdb"), (-.46, .15, .42, 1.25, 140, -.20, .22, "steam_vdb"), (.62, .26, .34, .90, 250, -.40, .55, "steam_vdb_thin"),
                                                         (.02, .06, .42, 1.50, 300, -.30, .40, "steam_vdb_thin"), (.30, .04, .36, 1.05, 80, -.45, .50, "steam_vdb_thin"))):
        plume_vdb(coll, f"STEAM_near_{i}", "smoke2" if i % 2 == 0 else "smoke", mt, T(cx + dx, cy + dy, .98) @ shear(sx, sy) @ S(w, w, 1) @ Rz(ang), h)
    for i, (dx, dy, z, ang, k, flat) in enumerate(((-.10, .24, 1.98, 158, 1.7, 1.6), (.05, .56, 2.05, 132, 1.7, 1.6), (-.40, .30, 1.20, 176, 1.6, 1.3))):      # rolled out low over the pans and high under the awning, drifting towards the road; the hawker's face shows between the two
        plume_vdb(coll, f"STEAM_near_bank_{i}", "smoke2" if i != 1 else "smoke", "steam_vdb_thin", T(cx + dx, cy + dy, z) @ Rz(ang) @ Ry(80) @ S(.75, flat, 1), k)
    fx, fy = W.CART_F
    for i, (x, y, h, w, ang) in enumerate(((fx - .78, fy - .10, .95, 1.6, 70), (fx - .36, fy - .16, .85, 1.4, 190), (fx - .16, fy - .20, .80, 1.2, 310))):
        plume_vdb(coll, f"STEAM_far_{i}", "smoke2" if i != 1 else "smoke", "steam_vdb" if i < 2 else "steam_vdb_thin", T(x, y, .98) @ shear(-.42 + .55 * (i == 2), -.30) @ S(w, w, 1) @ Rz(ang), h)
    plume_vdb(coll, "STEAM_far_bank", "smoke2", "steam_vdb_thin", T(fx - .1, fy - .35, 1.80) @ Rz(188) @ Ry(80) @ S(.75, 1.7, 1), 1.7)
    plume_vdb(coll, "STEAM_chestnut", "smoke2", "steam_vdb_thin", T(11.35, 2.24, 1.04) @ shear(-.10, .15) @ S(1.4, 1.4, 1), 1.2)
    k = home_m() @ T(W.REAR[0] + .41, W.STOVE_Y, W.HALL_Z + 1.031) @ Rz(240) @ T(.158, 0, .118)
    plume_vdb(coll, "STEAM_kettle", "smoke2", "steam_vdb_thin", k @ shear(.22, .05) @ S(.55, .55, 1), .42)


def home_m():
    from core.geo import frame
    return frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))


def build(coll):
    streaks("RAIN_near", coll, 27000, ((-7.5, 9), (-.5, 9.5)), 1, .00040, .00074, .08, .20)
    streaks("RAIN_mid", coll, 82000, ((-13, 24), (3, 13.6)), 2, .0009, .0016, .14, .32)
    streaks("RAIN_far", coll, 16000, ((20, 62), (1, 13.6)), 3, .0020, .0034, .30, .60)
    streaks("RAIN_west", coll, 5000, ((-16, -3.5), (-1.5, 4)), 4, .0008, .0014, .14, .30)
    splashes(coll)
    steam(coll)
    cx, cy = W.CART_N                                         # thin residual vapour round the simulated plumes
    volume(coll, "STEAM_near_air", "steam_b", (cx - .70, cy + .44, 1.22), (1.5, 1.1, .62))
    volume(coll, "STEAM_far_air", "steam_b", (W.CART_F[0] - .62, W.CART_F[1] - .02, 1.66), (1.9, 1.35, 1.55))
    volume(coll, "MIST_street", "mist", (105, 60, 60), (620, 400, 121))
    volume(coll, "MIST_canyon", "mist_far", (190, 7, 40), (290, 260, 81))      # beyond 45 m the rain itself closes in
    spray(coll)
