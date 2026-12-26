"""Centralised camera, world and physical light rig (the only lights in the film)."""
import math
import bpy
from . import world as W
from .geo import key, fcurves
from mathutils import Matrix

D = W.door
WARM, TUNG, COOL, AMB = (1, .82, .62), (1, .60, .28), (.86, 1, .93), (1, .62, .30)
# name, type, location, aim point | None, power W, colour, size, extras
LIGHTS = [
    # street lamps on the far/near poles: the amber key of the whole street
    ("street_0", "SPOT", (-13, 8.6, 8.6), (-11, 6.4, 0), 430, WARM, .35, dict(cone=135)),
    ("street_1", "SPOT", (-2.2, 9.6, 9.4), (-1.2, 7.2, 0), 240, WARM, .35, dict(cone=130)),
    ("street_2", "SPOT", (9.5, 8.8, 8.8), (9.0, 6.6, 0), 420, WARM, .35, dict(cone=135)),
    ("street_3", "SPOT", (25, 8.8, 8.8), (25, 7, 0), 560, WARM, .35, dict(cone=135)),
    ("street_4", "SPOT", (45, 8.8, 8.8), (45, 7, 0), 800, WARM, .35, dict(cone=135)),
    ("street_5", "SPOT", (66, 8.8, 8.8), (66, 7, 0), 900, WARM, .35, dict(cone=135)),
    # far side shopfronts
    ("cafe_in", "AREA", (-7.0, 15.0, 2.7), (-7.0, 14.35, 0), 270, TUNG, (4.2, .7), dict(spread=96)),
    ("siumei_in", "AREA", (-3.7, 14.3, 2.35), (-3.7, 14.1, 0), 100, TUNG, (1.2, .4), dict(spread=96)),
    ("pharm_in", "AREA", (4.6, 14.9, 2.45), (4.6, 14.2, 0), 420, COOL, (6.2, .8), dict(spread=96)),
    ("dragon_in", "AREA", (11.6, 14.8, 2.7), (11.6, 14.1, 0), 460, TUNG, (6.0, .8), dict(spread=96)),
    ("shops_far", "AREA", (22, 14.4, 2.7), (22, 13.7, 0), 460, (1, .82, .58), (9.0, .7), dict(spread=96)),
    ("alley_a", "POINT", (-1.9, 18.5, 3.3), None, 130, TUNG, .12, {}),
    ("alley_b", "POINT", (-.6, 25.5, 3.6), None, 260, (1, .74, .48), .15, {}),
    ("alley_c", "POINT", (-1.6, 35, 4), None, 420, (1, .62, .52), .2, {}),
    # near side shopfronts past the stall
    ("near_shop", "AREA", (10.2, .2, 2.6), (10.2, .9, 0), 280, TUNG, (6.0, .7), dict(spread=96)),
    ("near_shop2", "AREA", (22, .2, 2.6), (22, .9, 0), 360, (1, .84, .62), (8.0, .7), dict(spread=96)),
    # hawker stalls (one emitter per stall: bulbs are co-planar with it)
    ("stall_near", "AREA", (3.05, 2.16, 2.04), (3.05, 2.2, 0), 95, TUNG, (1.7, .5), {}),
    ("stall_near_back", "AREA", (3.55, 1.22, 2.02), (3.2, 2.5, 1.1), 42, TUNG, (1.6, .35), {}),
    ("stall_far", "AREA", (-5.45, 11.65, 2.02), (-5.45, 11.45, 0), 90, TUNG, (1.7, .5), {}),
    ("stall_far_back", "AREA", (-5.45, 12.45, 1.9), (-5.45, 10.95, 1.0), 42, TUNG, (1.6, .35), {}),
    ("chestnut", "AREA", (11.6, 2.1, 1.92), (11.6, 2.2, 0), 60, TUNG, (.9, .4), {}),
    # corridor tube over #408's balcony: the source the wet kerbside pavement mirrors
    ("balcony", "AREA", (-1.05, 1.62, 5.30), (-.75, 3.7, 0), 34, (1, .88, .70), (1.5, .14), dict(spread=150)),
    # neon transformers' worth of light: one soft source in front of each hero tube sign
    ("neon_seafood", "AREA", (1.98, 11.62, 4.36), (.6, 8.2, 0), 42, (1, .05, .035), (3.6, .9), dict(spread=165)),
    ("neon_mingwah", "AREA", D(.86, .52, 2.70), D(1.02, .0, 2.25), 15, (1, .03, .024), (.9, .3), dict(spread=175)),
    # #408
    ("goose", "POINT", D(1.12, .36, 2.20), None, 20, TUNG, .05, {}),
    ("lantern", "POINT", D(.33, -.06, 2.33), None, 7, TUNG, .05, {}),
    ("hall_1", "AREA", D(1.05, -2.27, W.HALL_Z + 2.50), D(1.05, -2.27, 0), 105, (1, .76, .42), (.9, .12), {}),
    ("hall_2", "AREA", D(3.35, -5.95, W.HALL_Z + 2.50), D(3.35, -5.95, 0), 95, (1, .74, .40), (.9, .12), {}),
    ("hall_3", "AREA", D(5.60, -9.55, W.HALL_Z + 2.50), D(5.60, -9.55, 0), 80, (1, .72, .38), (.9, .12), {}),
    ("room_lamp", "POINT", D(-2.02, -.62, 1.86), None, 34, TUNG, .07, {}),
    ("room_ceiling", "AREA", D(-3.0, -2.6, W.HALL_Z + 2.6), D(-3, -2.6, 0), 45, (1, .74, .44), (.8, .8), {}),
    # traffic
    ("kf_beam_l", "SPOT", (2.42, .545, .69), (10, .7, -.35), 55, (1, .84, .58), .07, dict(cone=70, parent="TAXI_KF3627")),
    ("kf_beam_r", "SPOT", (2.42, -.545, .69), (10, -.7, -.35), 55, (1, .84, .58), .07, dict(cone=70, parent="TAXI_KF3627")),
    # diffuse-only skylight bounce off low cloud, the street's humid ambience
    ("sky_fill_0", "AREA", (0, 7.2, 17), (0, 7.2, 0), 900, (.74, .84, 1.0), (18, 6), dict(diffuse_only=True)),
    ("sky_fill_1", "AREA", (22, 7.2, 17), (22, 7.2, 0), 900, (.74, .84, 1.0), (20, 6), dict(diffuse_only=True)),
    ("sky_fill_2", "AREA", (50, 7.2, 17), (50, 7.2, 0), 1100, (.74, .84, 1.0), (24, 6), dict(diffuse_only=True)),
    ("facade_far", "AREA", (1.0, 3.2, 9.5), (0, 14, 7.5), 560, (1, .53, .24), (14, 2.5), dict(diffuse_only=True)),
    ("facade_near", "AREA", (0, 9.5, 8.0), (-1, 0, 2.8), 430, (1, .82, .62), (12, 2.5), dict(diffuse_only=True)),
]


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
        if kind == "SPOT":
            L.spot_size, L.spot_blend = math.radians(ex["cone"]), .65
        o = bpy.data.objects.new("L_" + name, L)
        o.location = loc
        if aim is not None:
            o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        if ex.get("diffuse_only"):
            o.visible_glossy = False
            o.visible_volume_scatter = False
        c.objects.link(o)
        if par is not None:                                   # headlamps ride with their cab
            o.parent = par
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
    c = k.mix(k.step(z, -.05, .75), (.052, .040, .034), (.034, .030, .030))
    c = k.tint(c, k.mix(n, (.75, .75, .77), (1.25, 1.2, 1.15)))
    bg = k.n("ShaderNodeBackground", {"Color": c, "Strength": 1.0})
    k.set(k.n("ShaderNodeOutputWorld").inputs[0], bg)


def camera(scene):
    cd = bpy.data.cameras.new("POV")
    cd.sensor_width, cd.lens, cd.clip_start, cd.clip_end = W.SENSOR, W.FOCAL, .02, 900
    o = bpy.data.objects.new("POV", cd)
    scene.collection.objects.link(o)
    scene.camera = o
    loc, rot, prev = [], [], None
    for f, x, y, z, h, p, r in W.CAM:
        right, up, fwd = W.basis(h, p, r)
        m = Matrix((right, up, tuple(-c for c in fwd))).transposed()
        e = m.to_euler("XYZ", prev) if prev else m.to_euler("XYZ")
        if prev:                                              # shortest turn between keys
            e.z = prev.z + (e.z - prev.z + math.pi) % (2 * math.pi) - math.pi
        prev = e
        loc.append((f, (x, y, z)))
        rot.append((f, tuple(e)))
    o.rotation_mode = "XYZ"
    key(o, "location", loc)
    key(o, "rotation_euler", rot)
    for i, fc in enumerate(fcurves(o.animation_data)):        # breathing, not shake
        m = fc.modifiers.new("NOISE")
        m.scale, m.strength, m.phase = 38 + 5 * i, (.006 if fc.data_path == "location" else .0035), i * 13.7
    return o
