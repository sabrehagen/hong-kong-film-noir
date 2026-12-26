"""Traffic: Crown Comfort taxis (modules/taxi.py), a red-roof public light bus, KMB-style double-decker and delivery scooters.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import drive, world as W
from core.geo import Geo, T, Rz, Rx, Ry, S, fcurves, frame, inst
from core.mats import M
from modules import taxi
from modules.buses import WHEELS, bus_wheel, decker, minibus
from modules.taxi import AX_F, AX_R, WR, XF, XR

ip = np.interp


def ellipse_tube(g, cx, cz, a, b, r, m, M_):
    g.tube([(cx + a * math.cos(t), 0, cz + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], r, m, 6, closed=True, M=M_)


def plate(name, w, h):
    g = Geo()
    g.box((0, 0, -.004), (w, h, .008), M("trim_black"), bev=.002)
    g.quad((-w / 2, -h / 2, .0015), (w / 2, -h / 2, .0015), (w / 2, h / 2, .0015), (-w / 2, h / 2, .0015), M("sg_plate_" + name))
    return g.mesh("plate_" + name)


def scooter(fairing="car_dark"):
    """Rear-view hero: delivery scooter with crate. +X forward."""
    g = Geo()
    bk, ty, rd, ch = M("black_plastic"), M("tyre"), M(fairing), M("chrome")
    for x in (.62, -.60):
        g.lathe([(.14, .045), (.19, .058), (.235, .050), (.255, .022), (.257, 0), (.255, -.022), (.235, -.050), (.19, -.058), (.14, -.045)], ty, 36, T(x, 0, .257) @ Rx(90))
        g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(90)); g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(-90))
    P = []
    for t, (hw_, z0, z1) in zip(np.linspace(0, 1, 7), ((.05, .66, .76), (.12, .58, .80), (.155, .50, .82), (.165, .42, .82), (.16, .36, .80), (.14, .32, .70), (.10, .30, .52))):
        x = -.80 + t * .85
        P.append([(x, hw_ * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)), (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)])
    g.grid(P, rd, closed_v=True, flip=False)
    g.box((-.28, 0, .855), (.70, .28, .09), bk, bev=.04)
    g.box((.17, 0, .33), (.50, .34, .07), bk, bev=.03)
    P = [[(.42 + .12 * t - .05 * math.cos(a) , .20 * math.sin(a) * (1 - .25 * t), .34 + .66 * t) for a in np.linspace(-1.5, 1.5, 12)] for t in np.linspace(0, 1, 8)]
    g.grid(P, rd)
    g.tube([(.62, 0, .26), (.50, 0, .74), (.43, 0, 1.02)], .030, bk, 10)
    g.box((.62, 0, .47), (.30, .13, .05), rd, bev=.02)
    g.box((.50, 0, .98), (.13, .26, .15), rd, bev=.04)
    g.tube([(.36, -.34, 1.02), (.42, -.18, 1.06), (.44, 0, 1.03), (.42, .18, 1.06), (.36, .34, 1.02)], .014, ch, 8)
    for sg in (1, -1):
        g.cyl((.36, sg * .34, 1.02), (.31, sg * .46, .995), .019, bk, 10)
        g.tube([(.42, sg * .24, 1.05), (.42, sg * .30, 1.20), (.42, sg * .36, 1.30)], .006, ch, 6)
        g.lathe([(.055, 0), (.050, .014), (.001, .018)], ch, 18, T(.42, sg * .375, 1.33) @ Ry(90) @ S(1, 1.3, 1))
        g.box((-.72, sg * .125, .66), (.05, .055, .045), M("tail_amber"), bev=.012)
    # tail lamp, plate, mudguard
    g.box((-.80, 0, .70), (.05, .19, .065), M("bus_tail"), bev=.015)
    g.box((-.83, 0, .47), (.012, .20, .34), bk, Ry(0), bev=.004)
    g.cyl((-.95, -.14, .30), (-.35, -.13, .24), .042, M("steel_dark"), 14)
    # rack and lattice crate
    for y in (-.13, .13):
        g.cyl((-.98, y, .90), (-.40, y, .90), .010, ch, 8)
    c, (cx, cz) = M("bin_grey"), (-.76, .915)
    for z in np.linspace(0, .30, 6):
        for sg in (1, -1):
            g.box((cx, sg * .225, cz + z), (.44, .012, .022), c); g.box((cx + sg * .215, 0, cz + z), (.012, .45, .022), c)
    for sg in (1, -1):
        for t in np.linspace(-1, 1, 7):
            g.box((cx + t * .205, sg * .225, cz + .15), (.018, .012, .31), c); g.box((cx + sg * .215, t * .21, cz + .15), (.012, .018, .31), c)
    g.box((cx, 0, cz + .10), (.42, .43, .2), M("bag_black"), bev=.05)
    return g.mesh("scooter_" + fairing, 32)


# ---- traffic ---------------------------------------------------------------------
PLATES = {"KF3627": "kf", "LD7281": "ld", "TX3": "jn", "TX4": "gt", "TX5": "hl", "TX7": "ev", "MINIBUS": "mk", "DECKER": "jf",
          "SCOOTER_0": "vb", "SCOOTER_1": "tr", "SCOOTER_2": "wb", "SCOOTER_3": "ud", "SCOOTER_4": "rc"}
SCOOTERS = ((5.82, 3.77, 0, 1), (7.0, 11.28, 0, 3), (-1.15, 11.30, 0, 6), (20.5, 3.6, 0, 6), (9.5, 11.3, 0, -4))


def bake(o, path, V, still=1e-7):
    """Per-frame linear keys from an (N, 3) array, constant runs collapsed."""
    o.keyframe_insert(path, frame=1)
    for fc in fcurves(o.animation_data):
        if fc.data_path != path:
            continue
        v = np.asarray(V, np.float32)[:, fc.array_index]
        keep = np.ones(len(v), bool)
        keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > still) | (np.abs(v[2:] - v[1:-1]) > still)
        i = np.where(keep)[0]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(i))
        fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32))
        fc.update()


def drive_root(o, name, dz=0.0):
    """Key an object along a core.drive track, sitting on its tyres: it heaves, rolls and pitches with the road under them."""
    t = drive.track(name)
    z, roll, pitch = drive.stand(name)
    o.rotation_mode = "XYZ"
    bake(o, "location", np.stack([t["x"], t["y"], z + dz], 1), 2e-5)
    bake(o, "rotation_euler", np.stack([roll, pitch, t["h"]], 1), 1e-6)
    return t


def pedal(o, name):
    """Hand the brake signal to the lamp materials: red channel of the object colour, 1 = running, 0 = braking."""
    b = drive.braking(name)
    bake(o, "color", np.stack([1 - b, 1 + 0 * b, 1 + 0 * b, 1 + 0 * b], 1), 1e-4)


def build(coll):
    body, wh = taxi.body(), taxi.wheel()
    top, seats = taxi.roof_box(), {k: taxi.seats_badge(k) for k in ("front", "rear", "wing")}
    pl = {(v, e): plate(f"{v}_{e}", *((.24, .19) if v in ("vb", "tr", "wb", "ud", "rc") else (.36, .215))) for n, v in PLATES.items() for e in ("f", "r") if e == "r" or n in drive.CARS}      # only the cabs ever show their noses

    def child(me, name, root, m):
        o = inst(me, name, coll, Matrix())
        o.parent = root
        o.matrix_basis = m
        return o
    for nm in drive.CARS:
        root = bpy.data.objects.new(f"TAXI_{nm}", None)
        coll.objects.link(root)
        child(body, f"TAXI_{nm}_body", root, Matrix()); child(top, f"TAXI_{nm}_roofbox", root, Matrix())
        for k in ("front", "rear") + (("wing",) if nm == "LD7281" else ()):
            child(seats[k], f"TAXI_{nm}_seats_{k}", root, Matrix())
        t = drive_root(root, nm)
        pedal(bpy.data.objects[f"TAXI_{nm}_body"], nm)
        for ax in (AX_F, AX_R):
            for sg in (1, -1):
                o = child(wh, f"TAXI_{nm}_wheel{'F' if ax > 0 else 'R'}{'L' if sg > 0 else 'R'}", root, T(ax, sg * .735, WR))
                o.rotation_mode = "XYZ"                      # Rz(steer) after Ry(spin)
                sp = t["travel"] / WR * (1 if sg < 0 else -1)
                bake(o, "rotation_euler", np.stack([np.zeros(len(sp)), sp, (t["steer"] if ax > 0 else 0 * sp) + (0 if sg < 0 else math.pi)], 1))
                hb = drive.hub(nm, ax, sg * .735)
                bake(o, "location", np.stack([0 * hb + ax, 0 * hb + sg * .735, WR + hb], 1), 2e-4)
        child(pl[PLATES[nm], "f"], f"TAXI_{nm}_plateF", root, frame(Vector((XF + .066, -.27, .455)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
        child(pl[PLATES[nm], "r"], f"TAXI_{nm}_plateR", root, frame(Vector((XR - .016, 0, .778)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for nm, me, x, z in (("MINIBUS", minibus(), -3.186, .890), ("DECKER", decker(), -5.616, .765)):
        o = inst(me, nm, coll, Matrix())
        t = drive_root(o, nm)
        pedal(o, nm)
        rw, yw, axs = WHEELS[nm]
        for i, (ax, w_) in enumerate(axs):
            for sg in (1, -1):
                q = child(bus_wheel(rw, w_), f"{nm}_wheel{i}{'L' if sg > 0 else 'R'}", o, T(ax, sg * (yw - .035), rw))
                q.rotation_mode = "XYZ"
                sp = t["travel"] / rw * (1 if sg < 0 else -1)
                bake(q, "rotation_euler", np.stack([0 * sp, sp, 0 * sp + (0 if sg < 0 else math.pi)], 1))
                hb = drive.hub(nm, ax, sg * (yw - .035))
                bake(q, "location", np.stack([0 * hb + ax, 0 * hb + sg * (yw - .035), rw + hb], 1), 2e-4)
        child(pl[PLATES[nm], "r"], nm + "_plateR", o, frame(Vector((x - .034, 0, z)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    # traffic that never comes near: platoons riding ahead of the double-decker and behind TX3, 60 to 260 m off
    rr = random.Random(99)
    far = (("DECKER", [(12.5 + i * 8.6 + rr.uniform(-1, 1), .47 + rr.uniform(-.03, .03), 0) for i in range(20)]), ("TAXI_TX3", [(-(16.5 + i * 11.5 + rr.uniform(-2, 2)), rr.uniform(-.02, .02), 0) for i in range(13)]),
           ("TAXI_TX4", [(33.0 + i * 9.4 + rr.uniform(-1, 1), rr.uniform(-.01, .02), 0) for i in range(17)]))
    for lead, spots in far:
        nm = lead.split("_")[-1]
        t = drive.track(nm)
        flat = bpy.data.objects.new(f"PLATOON_{nm}", None)    # only the leader's way along the street is shared, never its nose-dive: every follower rides its own bit of road
        coll.objects.link(flat)
        flat.rotation_mode = "XYZ"
        bake(flat, "location", np.stack([t["x"], t["y"], 0 * t["x"]], 1), 2e-5); bake(flat, "rotation_euler", np.stack([0 * t["h"], 0 * t["h"], t["h"]], 1), 1e-6)
        c, s = np.cos(t["h"]), np.sin(t["h"])
        for i, (dx, dy, dh) in enumerate(spots):
            o = child(body, f"FARCAR_{nm}_{i:02d}", flat, T(dx, dy, 0) @ Rz(dh))
            z = drive.gauss(W.road_z(np.clip(t["x"] + c * dx - s * dy, W.X0, W.X1), t["y"] + s * dx + c * dy), 5.0) + .001
            bake(o, "location", np.stack([0 * z + dx, 0 * z + dy, z], 1), 6e-4)
            child(top, f"FARCAR_{nm}_{i:02d}_roofbox", o, Matrix())
            for ax in (AX_F, AX_R):
                for sg in (1, -1):
                    w = child(wh, f"FARCAR_{nm}_{i:02d}_wheel{'F' if ax > 0 else 'R'}{'L' if sg > 0 else 'R'}", o, T(ax, sg * .735, WR))
                    w.rotation_mode = "XYZ"
                    if nm == "TX3" and i < 4:                 # these four pass the camera on its way home
                        sp = t["travel"] / WR * (1 if sg < 0 else -1)
                        bake(w, "rotation_euler", np.stack([0 * sp, sp, 0 * sp + (0 if sg < 0 else math.pi)], 1))
                    else:
                        w.rotation_euler = (0, 0, 0 if sg < 0 else math.pi)
    sc, sv = scooter(), scooter("scooter_silver")
    for i, (x, y, z, h) in enumerate(SCOOTERS):
        o = inst(sc if i else sv, f"SCOOTER_{i}", coll, T(x, y, z) @ Rz(h) @ Rx(-5 if i == 0 else 4))
        child(pl[PLATES[f"SCOOTER_{i}"], "r"], f"SCOOTER_{i}_plateR", o, frame(Vector((-.842, 0, .545)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
