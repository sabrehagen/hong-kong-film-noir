"""Traffic: Crown Comfort taxis (modules/taxi.py), a red-roof public light bus, KMB-style double-decker and delivery scooters.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import drive, world as W
from core.geo import Geo, T, Rz, Rx, Ry, S, fcurves, frame, inst
from core.mats import M
from modules import taxi
from modules.taxi import AX_F, AX_R, WR, XF, XR

ip = np.interp


def ellipse_tube(g, cx, cz, a, b, r, m, M_):
    g.tube([(cx + a * math.cos(t), 0, cz + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], r, m, 6, closed=True, M=M_)


def plate(name, w, h):
    g = Geo()
    g.box((0, 0, -.004), (w, h, .008), M("trim_black"), bev=.002)
    g.quad((-w / 2, -h / 2, .0015), (w / 2, -h / 2, .0015), (w / 2, h / 2, .0015), (-w / 2, h / 2, .0015), M("sg_plate_" + name))
    return g.mesh("plate_" + name)


def minibus():
    g = Geo()
    cr, rd, gl, bk, ch = M("bus_cream"), M("bus_red"), M("bus_glass"), M("trim_black"), M("chrome")
    def sec(x, inset=0):
        pts = []
        for y, z in ((.0, 2.66), (.5, 2.65), (.78, 2.60), (.93, 2.50), (.985, 2.36), (1.0, 2.24), (1.015, 1.9), (1.03, 1.35), (1.03, .9), (1.01, .55), (.97, .36)):
            pts.append((y, z))
        return pts
    xs = np.r_[np.linspace(-3.2, -3.0, 6), np.linspace(-2.8, 2.6, 30), np.linspace(2.75, 3.2, 8)]
    for sg in (1, -1):
        P = []
        for x in xs:
            e = min(x + 3.2, .22)
            k = 1 - .055 * (1 - math.sqrt(max(0, 1 - ((.22 - e) / .22) ** 2)))
            fz = max(0, (x - 2.6) / .6)
            P.append([(x, sg * y * k * (1 - .05 * fz ** 2), z if z < 1 else 1 + (z - 1) * (1 - .10 * fz ** 2) * (1 - .015 * (1 - e / .22))) for y, z in sec(x)])
        P = np.array(P)
        g.grid(P[:, :6], rd, flip=sg > 0)
        g.grid(P[:, 5:], cr, flip=sg > 0)
    for i in (0, -1):
        s = P[i]
        Q = np.array([[p, (p[0], -p[1], p[2])] for p in s])
        g.grid(Q[:6], rd, flip=(i == 0) != (sg > 0)); g.grid(Q[5:], cr, flip=(i == 0) != (sg > 0))
    for sg in (1, -1):                                       # side glazing
        for k in range(6):
            x = -2.55 + k * .86
            g.box((x, sg * 1.012, 1.79), (.80, .03, .76), bk, bev=.03); g.box((x, sg * 1.022, 1.79), (.74, .03, .70), gl, bev=.03)
        g.box((0, sg * 1.036, 1.16), (5.6, .012, .035), rd)
        for ax in (2.05, -1.85):
            g.lathe([(.36, 0), (.36, .3), (.001, .3)], bk, 24, T(ax, sg * 1.035, .36) @ Rx(90 * sg))
    B = frame(Vector((-3.2, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    # rear face: three windows, dest box, lamps, plate, lettering
    g.box((0, 1.82, .006), (.78, .74, .03), bk, B, bev=.04); g.box((0, 1.82, .014), (.70, .66, .03), gl, B, bev=.04)
    for sg in (1, -1):
        g.box((sg * .70, 1.82, .004), (.42, .74, .03), bk, B, bev=.04); g.box((sg * .70, 1.82, .012), (.36, .66, .03), gl, B, bev=.04)
        g.box((sg * .77, .93, .02), (.36, .24, .05), ch, B, bev=.02)
        g.box((sg * .84, .98, .036), (.16, .10, .05), M("tail_amber"), B, bev=.012); g.box((sg * .69, .93, .036), (.13, .19, .05), M("tail_lens"), B, bev=.012)
        g.box((sg * .84, .87, .036), (.16, .09, .05), M("tail_lens"), B, bev=.012)
    g.box((0, 2.42, .02), (1.20, .30, .10), bk, B, bev=.03)
    g.quad((-.53, 2.29, .072), (.53, 2.29, .072), (.53, 2.55, .072), (-.53, 2.55, .072), M("sg_bus_dest"), M=B)
    g.quad((-.86, 1.27, .008), (.86, 1.27, .008), (.86, 1.39, .008), (-.86, 1.39, .008), M("sg_bus_side"), M=B)
    ellipse_tube(g, 0, 0, .075, .05, .007, ch, B @ T(0, 1.13, .02) @ Rx(90)); ellipse_tube(g, 0, 0, .028, .05, .006, ch, B @ T(0, 1.13, .02) @ Rx(90))
    g.box((0, .93, .010), (.44, .24, .03), bk, B, bev=.02)
    g.box((0, .50, .05), (2.0, .22, .16), cr, B, bev=.05); g.box((0, .50, .134), (1.7, .06, .01), rd, B)
    g.box((0, .70, .004), (1.9, .02, .02), bk, B)
    # nose
    F = frame(Vector((3.18, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.box((0, 1.72, .0), (1.80, .80, .05), gl, F, bev=.05); g.box((0, .5, .05), (2.0, .24, .16), cr, F, bev=.05)
    for sg in (1, -1):
        g.box((sg * .72, .86, .03), (.30, .20, .05), M("head_warm"), F, bev=.03)
    for i in range(7):                                       # riders in silhouette
        x = -2.4 + i * .72
        for y in (-.55, .5):
            g.lathe([(.0001, .26), (.07, .23), (.095, .14), (.07, .02), (.17, -.08), (.21, -.30)], M("trouser"), 12, T(x, y, 1.55))
    me = g.mesh("minibus", 34)
    return me


def decker():
    g = Geo()
    si, rd, gl, bk = M("dd_silver"), M("bus_red"), M("bus_glass"), M("trim_black")
    g.box((0, 0, 2.30), (11.2, 2.50, 4.0), si, bev=.16)
    g.box((0, 0, 4.12), (10.9, 2.44, .42), rd, bev=.14)
    for sg in (1, -1):
        for z, h in ((1.62, .92), (3.40, .84)):
            g.box((0, sg * 1.245, z), (10.4, .04, h), gl, bev=.03)
            for i in range(8):
                g.box((-4.6 + i * 1.32, sg * 1.27, z), (.07, .02, h), bk)
        for ax in (3.3, -3.0):
            g.lathe([(.5, 0), (.5, .3), (.001, .3)], bk, 24, T(ax, sg * 1.256, .5) @ Rx(90 * sg))
    B = frame(Vector((-5.6, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    g.box((0, 3.42, .01), (2.16, .92, .04), gl, B, bev=.08); g.box((0, 2.16, .01), (2.16, .60, .04), bk, B, bev=.08)
    g.box((.0, 3.18, .04), (1.10, .40, .04), bk, B, bev=.02)
    g.quad((-.52, 3.0, .064), (.52, 3.0, .064), (.52, 3.36, .064), (-.52, 3.36, .064), M("sg_dd_dest"), M=B)
    g.box((0, 1.05, .02), (2.3, .9, .04), rd, B, bev=.06)
    for sg in (1, -1):
        for z in (1.05, 1.28):
            g.lathe([(.085, 0), (.080, .03), (.001, .035)], M("tail_lens"), 18, B @ T(sg * 1.03, z, .04))
        g.lathe([(.05, 0), (.045, .02), (.001, .025)], M("tail_lens"), 14, B @ T(sg * 1.05, 4.05, .02))
    g.box((0, .52, .03), (2.45, .30, .08), bk, B, bev=.03)
    return g.mesh("double_decker", 34)


def scooter():
    """Rear-view hero: delivery scooter with crate. +X forward."""
    g = Geo()
    bk, ty, rd, ch = M("black_plastic"), M("tyre"), M("car_dark"), M("chrome")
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
    g.box((-.80, 0, .70), (.05, .19, .065), M("tail_lens"), bev=.015)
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
    return g.mesh("scooter", 32)


# ---- traffic ---------------------------------------------------------------------
PLATES = {"KF3627": "kf", "LD7281": "ld", "TX3": "jn", "TX4": "gt", "TX5": "hl", "TX7": "ev", "MINIBUS": "mk", "DECKER": "jf",
          "SCOOTER_0": "vb", "SCOOTER_1": "tr", "SCOOTER_2": "wb", "SCOOTER_3": "ud", "SCOOTER_4": "rc"}
SCOOTERS = ((6.15, 3.60, 0, 3), (7.0, 11.28, 0, 3), (-1.15, 11.30, 0, 6), (20.5, 3.6, 0, 6), (9.5, 11.3, 0, -4))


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
    """Key an object along a core.drive track."""
    t = drive.track(name)
    o.rotation_mode = "XYZ"
    bake(o, "location", np.stack([t["x"], t["y"], drive.road_level(t["y"]) + dz], 1))
    bake(o, "rotation_euler", np.stack([np.zeros(W.FRAMES), np.zeros(W.FRAMES), t["h"]], 1))
    return t


def build(coll):
    body, wh = taxi.body(), taxi.wheel()
    pl = {(v, e): plate(f"{v}_{e}", *((.24, .19) if v in ("vb", "tr", "wb", "ud", "rc") else (.36, .215))) for v in PLATES.values() for e in ("f", "r")}

    def child(me, name, root, m):
        o = inst(me, name, coll, Matrix())
        o.parent = root
        o.matrix_basis = m
        return o
    for nm in drive.CARS:
        root = bpy.data.objects.new(f"TAXI_{nm}", None)
        coll.objects.link(root)
        child(body, f"TAXI_{nm}_body", root, Matrix())
        t = drive_root(root, nm)
        for ax in (AX_F, AX_R):
            for sg in (1, -1):
                o = child(wh, f"TAXI_{nm}_wheel{'F' if ax > 0 else 'R'}{'L' if sg > 0 else 'R'}", root, T(ax, sg * .735, WR))
                o.rotation_mode = "XYZ"                      # Rz(steer) after Ry(spin)
                sp = t["travel"] / WR * (1 if sg < 0 else -1)
                bake(o, "rotation_euler", np.stack([np.zeros(len(sp)), sp, (t["steer"] if ax > 0 else 0 * sp) + (0 if sg < 0 else math.pi)], 1))
        child(pl[PLATES[nm], "f"], f"TAXI_{nm}_plateF", root, frame(Vector((XF + .066, -.27, .455)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
        child(pl[PLATES[nm], "r"], f"TAXI_{nm}_plateR", root, frame(Vector((XR - .016, 0, .778)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for nm, me, x, z in (("MINIBUS", minibus(), -3.2, .935), ("DECKER", decker(), -5.6, .76)):
        o = inst(me, nm, coll, Matrix())
        drive_root(o, nm)
        child(pl[PLATES[nm], "r"], nm + "_plateR", o, frame(Vector((x - .034, 0, z)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    sc = scooter()
    for i, (x, y, z, h) in enumerate(SCOOTERS):
        o = inst(sc, f"SCOOTER_{i}", coll, T(x, y, z) @ Rz(h) @ Rx(-5 if i == 0 else 4))
        child(pl[PLATES[f"SCOOTER_{i}"], "r"], f"SCOOTER_{i}_plateR", o, frame(Vector((-.842, 0, .545)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
