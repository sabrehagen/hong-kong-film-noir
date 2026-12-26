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

SLANT = (.0262, -.0112)                                       # wind: dx, dy per metre fallen; a degree and a half off plumb
FALL = (43, 47, 53, 59, 67, 73, 83, 97)                        # frames each size of drop takes from the top of the box to the street: coprime, so the pattern never comes round again
TOP, BOT = 13.0, -.1


def dry(x, y, z):
    for (x0, y0), (x1, y1), h in W.DRY:
        if x0 < x < x1 and y0 < y < y1 and z < h:
            return True
    v = x * W.V[0] + y * W.V[1]
    return v < .10 or (x > 2.1 and y < W.WALL_N + .05)


def streaks(name, coll, n, box, seed, wmin, wmax):
    """Rain in a box: eight sizes of drop, each falling at its own terminal speed (4 to 9 m/s) and drawn exactly as long as it
    falls while the shutter is open. The length is in the mesh, so the renderer adds no blur of its own."""
    path = np.array([k[1:3] for k in W.CAM])                 # keep streaks off the lens: nothing closer than an arm-free metre
    path = np.concatenate([path[:-1] + (path[1:] - path[:-1]) * t for t in np.linspace(0, 1, 8)])
    d = np.array((SLANT[0], SLANT[1], -1.0)); d /= np.linalg.norm(d)
    H = TOP - BOT
    for q, T_ in enumerate(FALL):
        r = np.random.default_rng(seed * 100 + q)
        (x0, x1), (y0, y1) = box
        m = n // len(FALL)
        p = np.stack([r.uniform(x0, x1, m), r.uniform(y0, y1, m), r.uniform(BOT, TOP, m)], 1)
        v = p[:, 0] * W.V[0] + p[:, 1] * W.V[1]
        p = p[~((v < .10) | ((p[:, 0] > 2.1) & (p[:, 1] < W.WALL_N + .05)))]
        base = p[:, :2] + np.outer(p[:, 2] - 1.65, SLANT)
        p = p[np.sqrt(((base[:, None] - path[None]) ** 2).sum(-1)).min(1) > 1.15]
        m = len(p)
        speed = H / T_ * W.FPS
        L = (speed / 60 * r.uniform(.92, 1.08, m))[:, None]
        w = (r.uniform(wmin, wmax, m) * (.70 + .60 * (speed - 4.0) / 5.1))[:, None]      # bigger drops fall faster
        a = r.uniform(0, np.pi, m)
        s1 = np.stack([np.cos(a), np.sin(a), 0 * a], 1); s2 = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
        ring = lambda t, k: [p + d * L * t + (s1 * math.cos(b) + s2 * math.sin(b)) * w * k for b in (0, 2.0944, 4.1888)]
        V = np.stack([p - d * L * .5, *ring(-.16, .8), *ring(.24, 1.0), p + d * L * .5], 1).reshape(-1, 3)
        F = [(0, 2, 1), (0, 3, 2), (0, 1, 3), (7, 4, 5), (7, 5, 6), (7, 6, 4)] + [f for i in range(3) for f in ((1 + i, 1 + (i + 1) % 3, 4 + (i + 1) % 3), (1 + i, 4 + (i + 1) % 3, 4 + i))]
        F = np.array(F)
        fs = (F[None] + np.arange(m)[:, None, None] * 8).reshape(-1, 3)
        me = bpy.data.meshes.new(f"{name}_{T_}")
        me.from_pydata(V.tolist(), [], fs.tolist())
        me.materials.append(M("rain"))
        me.polygons.foreach_set("use_smooth", np.ones(len(fs), bool))
        t = np.array((0, .34, .34, .34, .74, .74, .74, 1.0))[fs.ravel() % 8]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([t, 0 * t], 1).astype(np.float32).ravel())
        me.update()
        for k in (0, 1):                                     # two stacked copies wrap seamlessly
            o = bpy.data.objects.new(f"{name}_{T_}_{k}", me)
            coll.objects.link(o)
            off = lambda t: (SLANT[0] * H * t, SLANT[1] * H * t, -H * t)
            key(o, "location", [(.5, off(k - 1)), (.5 + T_, off(k))], "LINEAR")
            for fc in fcurves(o.animation_data):
                fc.modifiers.new("CYCLES")
            o.cycles.use_motion_blur = False
            o.visible_shadow = o.visible_diffuse = False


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
        z0 = W.ground(q[:, 0], q[:, 1])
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


PHASES = 4                                                    # meshes per wheel, shown in turn, one a frame
FULL = .90                                                   # m/s at which a wheel throws the spray as modelled


def wheel_spray(name, side, seed, arcs, k=1.0):
    """What one wheel lifts off a flooded road, as PHASES meshes that run like film. Every arc carries a train of drops exactly
    PHASES frames apart, and mesh q has each drop q frames further along its own ballistic path: shown in turn, the drops fly, and
    after the last mesh each has reached the place of the one ahead of it. Origin at the tyre's contact, -X behind the car."""
    r = np.random.default_rng(seed)
    G, dt = 9.81, 1.0 / W.FPS
    n = arcs
    fan = r.random(n) < .64                                    # most of it leaves the tread as one sheet, the rest splashes anyhow
    el = np.radians(np.where(fan, r.normal(33, 7, n), r.triangular(8, 20, 60, n)))
    az = np.radians(np.where(fan, r.triangular(6, 17, 42, n), r.triangular(4, 26, 66, n)))
    v = np.where(fan, r.triangular(2.3, 3.5, 4.7, n), r.triangular(1.0, 1.7, 3.2, n)) * math.sqrt(k)
    vx, vy, vz = -v * np.cos(el) * np.cos(az), side * v * np.cos(el) * np.sin(az), v * np.sin(el)
    x0, y0 = r.uniform(-.26, -.04, n), side * r.uniform(.02, .11, n)
    T_, ph = 2 * vz / G, r.uniform(0, PHASES * dt, n)
    size = r.choice((.0005, .0007, .0010, .0013, .0018, .0025, .0036), n, p=(.18, .22, .21, .17, .12, .07, .03))
    out = []
    F = np.array([(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)])
    for q in range(PHASES):
        V = []
        for m in range(int(T_.max() / (PHASES * dt)) + 1):
            t = ph + (q + m * PHASES) * dt
            ok = t < T_
            t_ = t[ok]
            p = np.stack([x0[ok] + vx[ok] * t_, y0[ok] + vy[ok] * t_, .006 + vz[ok] * t_ - G * t_ ** 2 / 2], 1)
            vel = np.stack([vx[ok], vy[ok], vz[ok] - G * t_], 1)
            d = vel * dt * .5 * .55                          # path flown while the shutter is open
            s = (size[ok] * (1 - .45 * t_ / T_[ok]))[:, None]      # the sheet breaks up as it goes
            a = np.cross(d, (0, 0, 1.0)); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
            b = np.cross(d, a); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
            c = p + d * .5
            V.append(np.stack([p, c + a * s, c - a * s * .5 + b * s * .87, c - a * s * .5 - b * s * .87, p + d], 1))
        V = np.concatenate(V); V[..., 2] = np.maximum(V[..., 2], .003)
        fs = (F[None] + np.arange(len(V))[:, None, None] * 5).reshape(-1, 3)
        me = bpy.data.meshes.new(f"spray_{name}_{q}")
        me.from_pydata(V.reshape(-1, 3).tolist(), [], fs.tolist())
        me.materials.append(M("spray_streak"))
        me.polygons.foreach_set("use_smooth", np.ones(len(fs), bool)); me.update()
        out.append(me)
    return out


# vehicle: (tag, arcs mesh, half track, ((axle x, reach on the +Y side, reach on the -Y side), ...), mist strength)
WAKES = {"KF3627": ("kf", "hero", .80, ((1.40, 1.35, .95), (-1.385, 1.20, .85)), 1.0), "LD7281": ("ld", "hero", .80, ((1.40, .95, 1.30), (-1.385, 1.0, 1.35)), 1.0),
         "MINIBUS": ("mb", "lite", 1.02, ((2.02, .8, 1.0), (-1.86, .9, 1.1)), .9), "TX4": ("tx4", "lite", .80, ((1.40, .8, .8), (-1.385, .9, .9)), 0), "TX7": ("tx7", "lite", .80, ((-1.385, .9, .9),), 0),
         "DECKER": ("dd", "lite", 1.24, ((2.95, .9, .9), (-3.92, 1.1, 1.1)), 0), "TX3": ("tx3", "lite", .80, ((1.40, 1.2, 1.2), (-1.385, 1.2, 1.2)), .8), "TX5": ("tx5", "lite", .80, ((1.40, 1.0, 1.2), (-1.385, 1.0, 1.2)), .8)}


def spray(coll):
    """Every wheel that turns in the wet throws water: as high and as far as its speed that very frame allows, down to nothing when
    the car stands."""
    from core import drive
    lib = {(nm, sd): wheel_spray(f"{nm}_{'l' if sd > 0 else 'r'}", sd, 60 + 7 * q + (sd > 0), n) for q, (nm, n) in enumerate((("hero", 11000), ("lite", 2400))) for sd in (1, -1)}
    fr = np.arange(1, W.FRAMES + 1)
    n_ = 0
    for car, (tag, kind, half, axles, mist) in WAKES.items():
        root = rig_root(coll, f"SPRAY_rig_{tag}", car)
        v = drive.track(car)["speed"]
        s = np.minimum(1.05 * np.log1p(v / FULL), 1.6)                 # throw goes with speed; the height of an arc with its square, near enough, below
        s = np.where(v < .04, 0, s)
        for ax, rl, rr in axles:
            for sd, reach in ((1, rl), (-1, rr)):
                n_ += 1
                for q, me in enumerate(lib[kind, sd]):
                    o = bpy.data.objects.new(f"SPRAY_{tag}_{'F' if ax > 0 else 'R'}{'L' if sd > 0 else 'R'}_{q}", me)
                    coll.objects.link(o)
                    o.parent = root
                    o.location = (ax, sd * half, -.03)
                    on = (fr + n_) % PHASES == q
                    k = np.where(on, s, 0) * reach
                    o.scale = (1, 1, 1)
                    o.keyframe_insert("scale", frame=1)
                    for fc in fcurves(o.animation_data):
                        z = np.maximum(k if fc.array_index < 2 else k * np.clip(s, .30, 1.10), .0004).astype(np.float32)
                        keep = np.r_[True, np.abs(np.diff(z)) > 1e-6]
                        i = np.where(keep)[0]
                        fc.keyframe_points.clear(); fc.keyframe_points.add(len(i))
                        fc.keyframe_points.foreach_set("co", np.stack([i + .5, z[i]], 1).astype(np.float32).ravel())      # changes fall between frames, never inside an open shutter
                        fc.keyframe_points.foreach_set("interpolation", np.zeros(len(i), np.int32)); fc.update()
                    o.visible_shadow = o.visible_diffuse = False
                if mist:
                    m = volume(coll, f"SPRAY_mist_{tag}_{n_}", "spray", (0, 0, 0), (1, 1, 1))
                    m.parent = root
                    m.matrix_basis = T(ax - .62, sd * (half + .30), .15)
                    bake_scale(m, np.stack([s * 1.45 * reach, s * .85 * reach, np.clip(s, .2, 1.3) * .36 * reach], 1) * mist)
    root = bpy.data.objects["SPRAY_rig_ld"]
    adopt(root, [plume_vdb(coll, "EXHAUST_LD7281", "smoke2", "exhaust_vdb", T(-2.46, .50, .22) @ Ry(-76) @ S(.80, 1.5, 1), 1.25), plume_vdb(coll, "EXHAUST_LD7281_b", "smoke", "exhaust_vdb", T(-2.60, .42, .14) @ Ry(-84) @ S(.85, 1.7, 1), 1.7)])


def bake_scale(o, V):
    """Per-frame scale, linear between frames, constant runs dropped."""
    V = np.maximum(V, .001)
    o.keyframe_insert("scale", frame=1)
    for fc in fcurves(o.animation_data):
        v = V[:, fc.array_index].astype(np.float32)
        keep = np.ones(len(v), bool)
        keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > 1e-4) | (np.abs(v[2:] - v[1:-1]) > 1e-4)
        i = np.where(keep)[0]
        fc.keyframe_points.clear(); fc.keyframe_points.add(len(i))
        fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32)); fc.update()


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
    streaks("RAIN_near", coll, 27000, ((-7.5, 9), (-.5, 9.5)), 1, .00050, .00090)
    streaks("RAIN_mid", coll, 82000, ((-13, 24), (3, 13.6)), 2, .0010, .0017)
    streaks("RAIN_far", coll, 16000, ((20, 62), (1, 13.6)), 3, .0022, .0036)
    streaks("RAIN_west", coll, 5000, ((-16, -3.5), (-1.5, 4)), 4, .0009, .0015)
    splashes(coll)
    steam(coll)
    cx, cy = W.CART_N                                         # thin residual vapour round the simulated plumes
    volume(coll, "STEAM_near_air", "steam_b", (cx - .70, cy + .44, 1.22), (1.5, 1.1, .62))
    volume(coll, "STEAM_far_air", "steam_b", (W.CART_F[0] - .62, W.CART_F[1] - .02, 1.66), (1.9, 1.35, 1.55))
    volume(coll, "MIST_street", "mist", (105, 60, 60), (620, 400, 121))
    volume(coll, "MIST_canyon", "mist_far", (190, 7, 40), (290, 260, 81))      # beyond 45 m the rain itself closes in
    spray(coll)
