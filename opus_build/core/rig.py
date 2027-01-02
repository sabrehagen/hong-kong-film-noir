"""Centralised camera, world and physical light rig (the only lights in the film)."""
import math
import bpy
import numpy as np
from . import drive, gait, world as W
from .geo import fcurves
from mathutils import Matrix, Quaternion, Vector

D = W.door
H = lambda x, y, z: W.home(x, y, W.HALL_Z + z)               # inside #408, height above the floor
_c = W.unproject(906, 760, 268, 1, 11.9)[0]                 # the gilt coin, hung where Shot 03 wants it (modules/canopy.py): its lamp goes wherever it goes
COIN = lambda x, y, z: (_c[0] + x, _c[1] + y, _c[2] + z)
WARM, TUNG, COOL, AMB = (1, .82, .62), (1, .60, .28), (.86, 1, .93), (1, .62, .30)
# name, type, location, aim point | None, power W, colour, size, extras
LIGHTS = [
    # street lamps on the far/near poles: the amber key of the whole street
    ("street_0", "SPOT", (-13, 8.6, 8.6), (-11, 6.4, 0), 430, WARM, .35, dict(cone=135)),
    ("street_1", "SPOT", (.4, 9.95, 9.4), (.2, 7.0, 0), 600, WARM, .15, dict(cone=130)),
    ("street_2", "SPOT", (9.5, 8.8, 8.8), (9.0, 6.6, 0), 420, WARM, .35, dict(cone=135)),
    ("street_3", "SPOT", (25, 8.8, 8.8), (25, 7, 0), 610, WARM, .35, dict(cone=135)),
    ("street_4", "SPOT", (45, 8.8, 8.8), (45, 7, 0), 680, WARM, .35, dict(cone=135)),
    ("street_5", "SPOT", (66, 8.8, 8.8), (66, 7, 0), 680, WARM, .35, dict(cone=135)),
    # far side shopfronts
    ("cafe_in", "AREA", (-7.0, 15.0, 2.7), (-7.0, 14.35, 0), 285, TUNG, (4.2, .7), dict(spread=124)),
    ("siumei_in", "AREA", (-3.72, 13.70, 2.50), (-3.72, 14.10, 1.85), 45, (1, .58, .24), (1.25, .14), dict(spread=130)),
    ("pharm_in", "AREA", (4.72, 14.55, 2.40), (4.72, 15.2, .8), 95, (.91, .97, 1), (6.2, .8), dict(spread=165)),      # fluorescent tubes, cool against all the amber round them; leans well in to the lower shelf fronts (y 15.9): tipped towards the pavement, not a ray of it ever reached them, and what it is given goes to the boxes instead of the street
    ("dragon_in", "AREA", (11.6, 14.8, 2.7), (11.6, 14.1, 0), 420, (1, .78, .58), (6.0, .8), dict(spread=96)),
    ("shops_far", "AREA", (22, 14.4, 2.7), (22, 13.7, 0), 460, (1, .82, .58), (9.0, .7), dict(spread=96)),
    ("alley_a", "SPOT", (-1.7, 18.6, 3.5), (-1.35, 16.1, 0), 495, TUNG, .45, dict(cone=92, blend=.55, fog=False)),      # hooded: it lies on the wet ground at the mouth of the alley and on the feet of its walls, and none of it reaches the cabs in the street
    ("alley_b", "POINT", (-.6, 25.5, 3.6), None, 460, (1, .74, .48), .60, dict(fog=False)),
    ("alley_c", "POINT", (-1.6, 35, 4), None, 420, (1, .62, .52), .80, dict(fog=False)),
    ("alley_d", "POINT", (-1.3, 70, 6.4), None, 260, (1, .60, .32), 2.6, dict(fog=False)),      # these four light the walls of the alley and not the rain in it: seen end on, that is a white slot
    # near side shopfronts past the stall
    ("near_shop", "AREA", (10.2, .2, 2.6), (10.2, .9, 0), 280, TUNG, (6.0, .7), dict(spread=96)),
    ("near_shop2", "AREA", (22, .2, 2.6), (22, .9, 0), 360, (1, .84, .62), (8.0, .7), dict(spread=96)),
    # hawker stalls (one emitter per stall: bulbs are co-planar with it)
    ("stall_near", "AREA", (3.05, 2.10, 2.27), (3.05, 2.2, 0), 114, TUNG, (1.7, .5), dict(spread=117)),
    ("stall_near_back", "AREA", (3.45, 1.80, 2.00), (4.44, 1.14, 1.50), 16, TUNG, (1.4, .22), {}),      # on the hawker's face, through the steam
    ("stall_far", "AREA", (-5.52, 11.22, 2.02), (-5.52, 11.18, 0), 110, TUNG, (1.7, .5), dict(spread=112)),
    ("stall_far_back", "AREA", (-5.45, 12.45, 1.62), (-5.45, 11.45, .5), 11, TUNG, (1.6, .35), dict(spread=112)),      # low: with the queue standing apart the wet road sees straight into the stall, and at twice this it mirrors a lamp that has no fitting
    ("chestnut", "AREA", (11.6, 2.1, 1.92), (11.6, 2.2, 0), 60, TUNG, (.9, .4), {}),
    # corridor tube over #408's balcony: the source the wet kerbside pavement mirrors
    ("balcony", "AREA", (-1.05, 1.62, 5.30), (-.75, 3.7, 0), 64, (1, .88, .70), (1.5, .26), dict(spread=125)),
    ("kerb_bulb", "POINT", (-.28, 1.69, 4.77), None, 105, (1, .84, .62), .060, {}),      # pin-sharp: every standing drop on the kerb mirrors it
    ("pawn_spot", "SPOT", COIN(-.414, -.60, -1.038), COIN(.126, 0, .032), 117, (1, .84, .52), .06, dict(cone=66)),      # clip-on spot under the gilt coin, a little left of its middle: both flanks of the disc come out alike (2 % apart)
    # two narrow tungsten floods on the roof of #408's row, high on the left of the look-up, each on one floating sign: they rake its wet enamel, and what one sees beside every red stroke is the shadow it throws there, down to the
    # right as in Gold Shot 03. Nothing stands between them and the letters; the fog does not catch them
    ("sign_key", "SPOT", (-10.1, 2.4, 13.8), (3.00, 12.20, 4.47), 40000, (1, .42, .16), .30, dict(cone=14.5, blend=.70, oval=(.36, 14), fog=False)),      # amber, so that it warms the red acrylic no further towards orange, and aimed past the middle: the near letters stand half in its edge, or they would throw it back at whoever looks up
    ("pawn_key", "SPOT", (-8.5, 4.0, 12.5), (-.24, 11.90, 6.64), 5200, TUNG, .30, dict(cone=4.4, blend=.35, fog=False)),
    # neon transformers' worth of light: one soft source in front of each hero tube sign
    ("neon_seafood", "AREA", (1.98, 11.62, 4.36), (.6, 8.2, 0), 46, (1, .045, .030), (3.6, .9), dict(spread=165, diffuse_only=True)),
    ("neon_mingwah", "AREA", D(.38, .42, 3.10), D(.36, .0, 3.16), 2.0, (1, .012, .008), (.80, .24), dict(spread=128)),      # what the sign throws back on the wet tiles behind its bracket, wide enough to die away down the wall instead of stopping at a line. It hangs behind the board, square to the wall and clear of the slanting case, and over the lintel: nothing of it reaches the cheek of the porch or the doorway
    # #408
    ("goose", "SPOT", D(.68, .36, 2.254), D(.68, .12, 0), 58, (1, .47, .145), .05, dict(cone=164, blend=.14, glass="HOME_gooseneck_bulb")),      # in its gooseneck shade over the brass 408, beside the door: it burns round its own lamp glass. The shade lets none of it up the wall
    ("lantern", "POINT", D(.22, -.12, 2.32), None, 10, TUNG, .05, {}),      # caged lamp on the right cheek of the porch
    # inside #408: every lamp has its fixture in modules/interior.py
    ("foyer_sconce", "POINT", H(W.HALL_X[1] - .225, 1.81, 1.605), None, 15.2, (1, .57, .235), .105, {}),
    ("foyer_bowl", "POINT", H(.36, 1.95, 2.16), None, 31, (1, .575, .215), .11, {}),      # it lights the papered wall that Shot 06 sees through the open door: no more of it than i03 needs
    ("rear_bowl", "POINT", H(.90, 5.20, 2.40), None, 100, (1, .58, .235), .08, {}),
    ("kitchen_strip", "AREA", H(W.REAR[0] + .270, 4.43, 1.643), H(W.REAR[0] + .235, 4.43, 0), 40, (1, .60, .24), (.05, 1.18), dict(spread=165)),
    ("living_sconce", "POINT", H(4.80, 3.345, 1.585), None, 34, (1, .56, .215), .035, {}),
    ("lamp_window", "POINT", H(1.90, .56, 1.34), None, 135, (1, .56, .215), .06, {}),
    ("lamp_chair", "POINT", H(3.88, .52, 1.04), None, 29, (1, .610, .290), .06, {}),
    ("living_bowl", "POINT", H(3.25, 1.95, 2.40), None, 110, (1, .60, .25), .10, {}),
    ("nook_pendant", "POINT", H(6.57, 3.08, 1.585), None, 7.4, (1, .56, .215), .035, dict(glass="INT_nook_bulb")),      # the bulb inside its fluted amber globe: unshadowed & diffuse-invisible so direct/MIS light washes cleanly without noise or blowout
    ("nook_spot", "SPOT", H(6.57, 3.08, 1.37), H(6.57, 3.08, 0), 12, (1, .56, .215), .035, dict(cone=125, blend=1.0)),      # and what falls out of the open mouth of the globe, straight down on the table: a hand below the bulb, over the blossom
    ("nook_picture", "AREA", H(7.205, 3.315, 1.672), H(6.20, 3.06, 1.02), 1.50, (1, .60, .26), (.05, .34), dict(spread=118)),      # the brass lamp over the painting: a rim on the blossom, the chair backs and the table
    # traffic
    ("kf_beam_l", "SPOT", (2.42, .55, .76), (6.3, .74, -.05), 185, (1, .73, .40), .07, dict(cone=66, blend=.90, parent="TAXI_KF3627")),
    ("kf_beam_r", "SPOT", (2.42, -.55, .76), (6.5, -.92, -.04), 185, (1, .73, .40), .07, dict(cone=66, blend=.90, parent="TAXI_KF3627")),
    ("ld_beam_l", "SPOT", (2.42, .55, .76), (7.2, 1.0, -.75), 120, (1, .81, .53), .07, dict(cone=104, blend=.85, parent="TAXI_LD7281")),      # LD 7281 drives with its lamps lit like everybody else
    ("ld_beam_r", "SPOT", (2.42, -.55, .76), (7.2, -.6, -.75), 120, (1, .81, .53), .07, dict(cone=104, blend=.85, parent="TAXI_LD7281")),
    ("tx3_beam", "SPOT", (2.42, 0, .69), (10, 0, -.35), 11, (1, .84, .58), .07, dict(cone=70, parent="TAXI_TX3")),
    # the dome lamps of the two cabs that come close, turned low (modules/taxi.py has the fitting): enough to make out who is driving
    ("kf_dome", "AREA", (-.02, -.10, 1.485), (.04, -.36, 1.10), .8, (1, .74, .46), (.075, .15), dict(spread=165, parent="TAXI_KF3627")),
    ("ld_dome", "AREA", (-.02, -.10, 1.485), (.04, -.36, 1.10), .8, (1, .74, .46), (.075, .15), dict(spread=165, parent="TAXI_LD7281")),
    # diffuse-only skylight bounce off low cloud, the street's humid ambience
    ("sky_fill_0", "AREA", (0, 7.2, 17), (0, 7.2, 0), 605, (.58, .79, 1.0), (18, 6), dict(diffuse_only=True)),
    ("sky_fill_1", "AREA", (22, 7.2, 17), (22, 7.2, 0), 720, (.62, .80, 1.0), (20, 6), dict(diffuse_only=True)),
    ("sky_fill_2", "AREA", (50, 7.2, 17), (50, 7.2, 0), 1150, (.66, .82, 1.0), (24, 6), dict(diffuse_only=True)),
    ("facade_far", "AREA", (3.8, 4.6, 7.65), (3.8, 14.0, 7.0), 350, (1, .70, .46), (26.0, 2.0), dict(diffuse_only=True, spread=78)),      # aimed at the masonry over the signs (z 8.5 to 12), which Shot 03 looks up at; long enough to take in the storeys over the cafe (x -9..-3) as well as the dispensary's
    ("facade_near", "AREA", (-3.2, 4.6, 4.8), (-2.3, -.4, .70), 44, (1, .58, .30), (3.2, 1.4), dict(diffuse_only=True, spread=48)),      # focused on the spalled brick under #408's window (x -2.8..-1.6): clear of the doorway, and little of it on the mosaic round about
]


# rear lamps as real emitters, one pair a vehicle: (parent, x just behind the lens, half spacing, height, size, running W). They burn
# at running strength and rise with drive.braking(), the vehicle's own deceleration: nothing here knows where the camera is
TAILS = (("TAXI_LD7281", -2.432, .600, .735, (.26, .085), 4.2), ("TAXI_TX4", -2.432, .600, .735, (.26, .085), 4.2), ("TAXI_TX7", -2.432, .600, .735, (.26, .085), 4.2),
         ("MINIBUS", -3.262, .815, .900, (.27, .085), 2.1), ("DECKER", -5.690, 1.035, 1.180, (.24, .085), 2.4))
BRAKE = 15.0 / 4.5                                            # brake over running strength


def tails(coll):
    for par, x, y, z, size, run in TAILS:
        p = bpy.data.objects.get(par)
        if p is None:
            continue
        E = run * (1 + (BRAKE - 1) * drive.braking(par.replace("TAXI_", "")))
        for tag, sg in (("L", 1), ("R", -1)):
            L = bpy.data.lights.new(f"BRAKE_{par.replace('TAXI_', '')}_{tag}", "AREA")
            L.shape, L.size, L.size_y, L.spread, L.color = "RECTANGLE", *size, math.radians(165), (1, .045, .016)
            L.energy = float(E[0]); L.keyframe_insert("energy", frame=1)
            fc = fcurves(L.animation_data)[0]
            keep = np.ones(len(E), bool); keep[1:-1] = (np.abs(E[1:-1] - E[:-2]) > 1e-4) | (np.abs(E[2:] - E[1:-1]) > 1e-4)
            i = np.where(keep)[0]
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(i))
            fc.keyframe_points.foreach_set("co", np.stack([i + 1, E[i]], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32)); fc.update()
            o = bpy.data.objects.new(L.name, L)
            o.location = (x, sg * y, z)
            o.rotation_euler = Vector((-1, 0, -.42)).to_track_quat("-Z", "Y").to_euler()
            o.visible_camera = False
            o.parent = p
            coll.objects.link(o)


def lights(scene):
    from mathutils import Vector
    c = bpy.data.collections.new("RIG_LIGHTS")
    scene.collection.children.link(c)
    for name, kind, loc, aim, power, col, size, ex in LIGHTS:
        par = bpy.data.objects.get(ex["parent"]) if "parent" in ex else None
        if "parent" in ex and par is None:
            continue
        L = bpy.data.lights.new("L_" + name, kind)
        L.energy, L.color = power, col
        if kind == "AREA":
            L.shape, L.size, L.size_y = "RECTANGLE", size[0], size[1]
            L.spread = math.radians(ex.get("spread", 150))
        else:
            L.shadow_soft_size = size
        if "glass" in ex:                                     # a lamp glass that casts no shadow can still stop the rays bounced towards the lamp (visible_diffuse), and with them two thirds of its light on the wall: then the lamp is only aimed at, which is as bright and noisier
            q = bpy.data.objects.get(ex["glass"])
            L.cycles.use_multiple_importance_sampling = q is not None and not q.visible_diffuse
        if kind == "SPOT":
            L.spot_size, L.spot_blend = math.radians(ex["cone"]), ex.get("blend", .65)
        o = bpy.data.objects.new("L_" + name, L)
        o.location = loc
        if aim is not None:
            o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if "oval" in ex:                                      # a beam flattened to the line of letters it is meant for and turned with it (degrees), so that nothing of it reaches the sign above
            o.rotation_euler = (o.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), math.radians(ex["oval"][1]))).to_euler()
            o.scale = (1, ex["oval"][0], 1)
        o.visible_camera = False
        if ex.get("diffuse_only"):
            o.visible_glossy = False
            o.visible_volume_scatter = False
        if not ex.get("fog", True):
            o.visible_volume_scatter = False
            o.visible_transmission = False                    # the pebbled glass of the street door looks down the alley: it shows the street there, never a bare lamp that has no fitting
        c.objects.link(o)
        if par is not None:                                   # headlamps ride with their cab
            o.parent = par
    tails(c)
    return c


def world(scene):
    w = bpy.data.worlds.new("KowloonNight")
    scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    from .nt import NT
    w.node_tree.nodes.clear()
    k = NT(w.node_tree)
    d = k.n("ShaderNodeTexCoord").outputs["Generated"]
    z = k.xyz(d)[2]
    n = k.noise(d, 2.2, 4)
    c = k.mix(k.step(z, -.05, .75), (.046, .035, .030), (.022, .018, .016))
    c = k.tint(c, k.mix(n, (.75, .75, .77), (1.25, 1.2, 1.15)))
    bg = k.n("ShaderNodeBackground", {"Color": c, "Strength": 1.0})
    k.set(k.n("ShaderNodeOutputWorld").inputs[0], bg)


def camera(scene):
    cd = bpy.data.cameras.new("POV")
    cd.sensor_width, cd.lens, cd.clip_start, cd.clip_end = W.SENSOR, W.FOCAL, .02, 900
    o = bpy.data.objects.new("POV", cd)
    scene.collection.objects.link(o)
    scene.camera = o
    P = gait.get()["cam"]                                     # baked per frame: path + footfall-locked gait + breathing
    loc, rot, prev = [], [], None
    for x, y, z, h, p, ro in P:
        right, up, fwd = W.basis(h, p, ro)
        m = Matrix((right, up, tuple(-c for c in fwd))).transposed()
        e = m.to_euler("XYZ", prev) if prev else m.to_euler("XYZ")
        prev = e
        loc.append((x, y, z))
        rot.append(tuple(e))
    o.rotation_mode = "XYZ"
    o.keyframe_insert("location", frame=1)
    o.keyframe_insert("rotation_euler", frame=1)
    for fc in fcurves(o.animation_data):
        v = np.array(loc if fc.data_path == "location" else rot, np.float32)[:, fc.array_index]
        if fc.data_path != "location":
            v = np.unwrap(v)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(v))
        fc.keyframe_points.foreach_set("co", np.stack([np.arange(1, len(v) + 1), v], 1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.ones(len(v), np.int32))
        fc.update()
    return o
