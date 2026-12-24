"""Kowloon rain. Slate sky, distant airlight and local practical sources."""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground
import bkit


def aim_object_at(obj, target):
    """Orient a Blender light (which emits along local -Z) toward world target point."""
    direction = Vector(target) - obj.location
    if direction.length < 1e-6:
        return
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def add_point(col, name, loc, energy, color, radius=0.16, glossy=True, transmission=True):
    ld = bpy.data.lights.new(name + "_ld", "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_camera = False
    obj.visible_glossy = bool(glossy)
    obj.visible_transmission = bool(transmission)
    col.objects.link(obj)
    return obj


def add_spot(col, name, loc, target, energy, color, radius=0.22, spot_deg=152.0, blend=0.65,
             glossy=True, transmission=True):
    ld = bpy.data.lights.new(name + "_ld", "SPOT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    aim_object_at(obj, target)
    obj.visible_camera = False
    obj.visible_glossy = bool(glossy)
    obj.visible_transmission = bool(transmission)
    col.objects.link(obj)
    return obj


def add_area(col, name, loc, target, energy, color, size=2.0, size_y=1.5, shape="ELLIPSE",
             spread_deg=120.0, glossy=False, transmission=False, diffuse=True):
    ld = bpy.data.lights.new(name + "_ld", "AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = shape
    ld.size = size
    if shape in ("RECTANGLE", "ELLIPSE"):
        ld.size_y = size_y
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    aim_object_at(obj, target)
    obj.visible_camera = False
    obj.visible_diffuse = bool(diffuse)
    obj.visible_glossy = bool(glossy)
    obj.visible_transmission = bool(transmission)
    col.objects.link(obj)
    return obj


def build_night_world():
    """Cool-neutral overcast sky and desaturated urban reflections."""
    world = bpy.data.worlds.new("LIGHT_NightWorld")
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (960, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)

    # --- 1. Subtle desaturated Poly Haven shanghai_bund_4k.exr for indirect urban reflections ---
    mp_hdri = nt.nodes.new("ShaderNodeMapping")
    mp_hdri.location = (-720, 220)
    mp_hdri.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(90.0))
    nt.links.new(tc.outputs["Generated"], mp_hdri.inputs["Vector"])

    env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
    env_tex.location = (-480, 220)
    hdri_path = os.path.join(ROOT, "assets", "hdri", "shanghai_bund_4k.exr")
    if os.path.isfile(hdri_path):
        im = bpy.data.images.load(os.path.abspath(hdri_path))
        env_tex.image = im
    else:
        print(f"WARNING: HDRI not found at {hdri_path}", flush=True)
    nt.links.new(mp_hdri.outputs["Vector"], env_tex.inputs["Vector"])

    hdri_hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hdri_hsv.location = (-220, 220)
    hdri_hsv.inputs["Hue"].default_value = 0.5
    hdri_hsv.inputs["Saturation"].default_value = 0.18
    hdri_hsv.inputs["Value"].default_value = 1.0
    nt.links.new(env_tex.outputs["Color"], hdri_hsv.inputs["Color"])

    # Rain-sky indirect bounce
    hdri_mul = nt.nodes.new("ShaderNodeMix")
    hdri_mul.location = (0, 220)
    hdri_mul.data_type = "RGBA"
    hdri_mul.blend_type = "MULTIPLY"
    hdri_mul.inputs["Factor"].default_value = 1.0
    hdri_mul.inputs[7].default_value = (0.082, 0.086, 0.098, 1.0)
    nt.links.new(hdri_hsv.outputs["Color"], hdri_mul.inputs[6])

    # --- 2. Slate horizon and overcast rain sky ---
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-720, -140)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    z_clamp = nt.nodes.new("ShaderNodeMapRange")
    z_clamp.location = (-500, -100)
    z_clamp.inputs["From Min"].default_value = 0.0
    z_clamp.inputs["From Max"].default_value = 0.92
    z_clamp.inputs["To Min"].default_value = 0.0
    z_clamp.inputs["To Max"].default_value = 1.0
    z_clamp.clamp = True
    nt.links.new(sep.outputs["Z"], z_clamp.inputs["Value"])

    # Overcast rain-cloud & urban mist modulation
    ns_cloud = nt.nodes.new("ShaderNodeTexNoise")
    ns_cloud.location = (-720, -340)
    ns_cloud.inputs["Scale"].default_value = 3.2
    ns_cloud.inputs["Detail"].default_value = 6.0
    ns_cloud.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Generated"], ns_cloud.inputs["Vector"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.location = (-240, -100)
    elems = sky_ramp.color_ramp.elements
    elems[0].position = 0.00
    elems[0].color = (0.098, 0.103, 0.116, 1.0)
    elems.new(0.32).color = (0.082, 0.086, 0.098, 1.0)
    elems.new(0.68).color = (0.058, 0.061, 0.070, 1.0)
    elems[-1].color = (0.040, 0.043, 0.050, 1.0)
    nt.links.new(z_clamp.outputs["Result"], sky_ramp.inputs["Fac"])

    cloud_mr = nt.nodes.new("ShaderNodeMapRange")
    cloud_mr.location = (-460, -340)
    cloud_mr.inputs["From Min"].default_value = 0.28
    cloud_mr.inputs["From Max"].default_value = 0.76
    cloud_mr.inputs["To Min"].default_value = 0.78
    cloud_mr.inputs["To Max"].default_value = 1.28
    cloud_mr.clamp = True
    nt.links.new(ns_cloud.outputs["Fac"], cloud_mr.inputs["Value"])

    sky_mod = nt.nodes.new("ShaderNodeMix")
    sky_mod.location = (80, -140)
    sky_mod.data_type = "RGBA"
    sky_mod.blend_type = "MULTIPLY"
    sky_mod.inputs["Factor"].default_value = 0.55
    nt.links.new(sky_ramp.outputs["Color"], sky_mod.inputs[6])
    nt.links.new(cloud_mr.outputs["Result"], sky_mod.inputs[7])

    add_sky = nt.nodes.new("ShaderNodeMix")
    add_sky.location = (300, 120)
    add_sky.data_type = "RGBA"
    add_sky.blend_type = "ADD"
    add_sky.inputs["Factor"].default_value = 1.0
    nt.links.new(sky_mod.outputs[2], add_sky.inputs[6])
    nt.links.new(hdri_mul.outputs[2], add_sky.inputs[7])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (300, 320)

    # Boost indirect world ambient softly 1.45x so 2nd/3rd-floor Tong Lau concrete & AC cages hold rich night detail!
    bg_indirect = nt.nodes.new("ShaderNodeBackground")
    bg_indirect.location = (520, 120)
    bg_indirect.inputs["Strength"].default_value = 1.45
    nt.links.new(add_sky.outputs[2], bg_indirect.inputs["Color"])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (520, -140)
    bg_cam.inputs["Strength"].default_value = 1.08
    nt.links.new(sky_mod.outputs[2], bg_cam.inputs["Color"])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (740, 0)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_indirect.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def build_canyon_rain_mist(col):
    """Keep near-field blacks clear. Fade scatter in beyond the occupied street."""
    def _make_mist_box(name, x0, x1, y0, y1, z0, z1, fade_mode):
        mat = bpy.data.materials.new(name + "_mat")
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = (0.86, 0.88, 0.92, 1.0)
        vol.inputs["Anisotropy"].default_value = 0.55
        vol.inputs["Emission Color"].default_value = (0.86, 0.88, 0.92, 1.0)

        # World-position smoothstep distance clamping (strictly 0 near camera/foreground!)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

        if fade_mode == "alley_sky":
            # Active in deep alley (y > 22m) OR upper skyscraper canyon (z > 4.2m) -> zero fog washout on alley crowd!
            mr_y = nt.nodes.new("ShaderNodeMapRange")
            mr_y.interpolation_type = "SMOOTHSTEP"
            mr_y.inputs["From Min"].default_value = 22.0
            mr_y.inputs["From Max"].default_value = 34.0
            mr_y.inputs["To Min"].default_value = 0.0
            mr_y.inputs["To Max"].default_value = 0.55
            mr_y.clamp = True
            nt.links.new(sep.outputs["Y"], mr_y.inputs["Value"])

            mr_z = nt.nodes.new("ShaderNodeMapRange")
            mr_z.interpolation_type = "SMOOTHSTEP"
            mr_z.inputs["From Min"].default_value = 4.2
            mr_z.inputs["From Max"].default_value = 13.5
            mr_z.clamp = True
            nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])

            amber = nt.nodes.new("ShaderNodeMix")
            amber.data_type = "RGBA"
            amber.inputs[6].default_value = (.86, .88, .92, 1.)
            amber.inputs[7].default_value = (1., .48, .16, 1.)
            nt.links.new(mr_z.outputs["Result"], amber.inputs["Factor"])
            for key in ("Color", "Emission Color"):
                nt.links.new(amber.outputs[2], vol.inputs[key])

            # Soft outer envelope feather at top & back so no hard box boundary ever shows
            mr_top = nt.nodes.new("ShaderNodeMapRange")
            mr_top.interpolation_type = "SMOOTHSTEP"
            mr_top.inputs["From Min"].default_value = z1 - 8.0
            mr_top.inputs["From Max"].default_value = z1 - 0.5
            mr_top.inputs["To Min"].default_value = 1.0
            mr_top.inputs["To Max"].default_value = 0.0
            mr_top.clamp = True
            nt.links.new(sep.outputs["Z"], mr_top.inputs["Value"])

            mx = nt.nodes.new("ShaderNodeMath")
            mx.operation = "MAXIMUM"
            nt.links.new(mr_y.outputs["Result"], mx.inputs[0])
            nt.links.new(mr_z.outputs["Result"], mx.inputs[1])

            mask = nt.nodes.new("ShaderNodeMath")
            mask.operation = "MULTIPLY"
            nt.links.new(mx.outputs["Value"], mask.inputs[0])
            nt.links.new(mr_top.outputs["Result"], mask.inputs[1])
            mask_out = mask.outputs["Value"]
        else:
            # Receding Shot 05 +X street corridor mist: strictly x > 18m!
            mr_x = nt.nodes.new("ShaderNodeMapRange")
            mr_x.interpolation_type = "SMOOTHSTEP"
            mr_x.inputs["From Min"].default_value = 18.0
            mr_x.inputs["From Max"].default_value = 28.0
            mr_x.clamp = True
            nt.links.new(sep.outputs["X"], mr_x.inputs["Value"])

            mr_xf = nt.nodes.new("ShaderNodeMapRange")
            mr_xf.interpolation_type = "SMOOTHSTEP"
            mr_xf.inputs["From Min"].default_value = x1 - 10.0
            mr_xf.inputs["From Max"].default_value = x1 - 0.5
            mr_xf.inputs["To Min"].default_value = 1.0
            mr_xf.inputs["To Max"].default_value = 0.0
            mr_xf.clamp = True
            nt.links.new(sep.outputs["X"], mr_xf.inputs["Value"])

            mask = nt.nodes.new("ShaderNodeMath")
            mask.operation = "MULTIPLY"
            nt.links.new(mr_x.outputs["Result"], mask.inputs[0])
            nt.links.new(mr_xf.outputs["Result"], mask.inputs[1])
            mask_out = mask.outputs["Value"]

        dens_mul = nt.nodes.new("ShaderNodeMath")
        dens_mul.operation = "MULTIPLY"
        dens_mul.inputs[1].default_value = 0.0042
        nt.links.new(mask_out, dens_mul.inputs[0])
        nt.links.new(dens_mul.outputs["Value"], vol.inputs["Density"])

        # Reduce the additive airlight in proportion to the scatter density.
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = 0.0001155
        nt.links.new(mask_out, em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], vol.inputs["Emission Strength"])

        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

        obj = bkit.add_box(name, col, x0, x1, y0, y1, z0, z1, mat=mat)
        obj.visible_shadow = False
        obj.visible_diffuse = False
        obj.visible_glossy = False
        return obj

    # 1. Mid-to-far neon alley & Shot 03 overhead skyscraper canyon (y >= 14.5m or z >= 4.2m)
    _make_mist_box("LIGHT_CanyonMist_AlleySky", -26.0, +34.0, 14.5, 68.0, 0.0, 48.0, "alley_sky")
    # 2. Receding Shot 05 +X street corridor (x >= 15.0m, non-overlapping y = -1.0..14.5)
    _make_mist_box("LIGHT_CanyonMist_CorridorX", 15.0, +78.0, -1.0, 14.5, -0.5, 28.0, "corridor_x")


def write_luminance_json():
    """Generate core/luminance.json calibrated for post/adapt.py across the locked 72-deg camera trajectory."""
    cam_path = os.path.join(ROOT, "core", "camera.json")
    with open(cam_path) as fp:
        cam = json.load(fp)
    n_frames = int(cam["frames"])

    knots = [
        (1,    +0.72),  # seated in warm dim apartment
        (165,  +0.72),  # stand up indoors
        (280,  +0.72),  # walking toward door
        (315,  +0.54),  # reaching door as opening begins
        (340,  +0.22),  # door swinging open
        (360,  +0.04),  # doorway reveal (Shot 01 — warm 124W sconce + turbulent backlit steam)
        (395,  -0.09),  # stepping onto stoop
        (460,  -0.16),  # stepping down stoop toward wet sidewalk
        (560,  -0.24),  # walking to curb
        (605,  -0.28),  # starting look down at shoes (smooth transition, no -0.88 cliff!)
        (650,  -0.24),  # hero wet shoes, glistening tactile/pavers & dark wet puddle (Shot 02 -> ev ~ -0.25!)
        (705,  -0.16),  # finishing look down
        (745,  +0.20),  # tilting up into neon canopy
        (800,  +0.46),  # deep under cantilevered neon canopy
        (860,  +0.41),  # hero dense HK canopy look-up (Shot 03 — warm golden canopy!)
        (940,  +0.17),  # holding canopy look-up
        (985,  +0.18),  # panning down to street panorama
        (1040, +0.24),  # street panorama (Shot 04 — lifted 2nd/3rd floors + zero-emission backlit Stall #1 steam)
        (1080, +0.28),  # street panorama hold
        (1150, +0.41),  # sweeping along receding Kowloon street corridor (Shot 05 — open Stall #2 + backlit steam)
        (1215, +0.13),  # turning back toward apartment 408
        (1260, +0.08),  # hero look-back at apartment 408 (rich 124W brass sconce + Stall #2 steam, Shot 06)
        (1310, +0.02),  # starting walk back to stoop
        (1380, +0.10),  # climbing stoop steps
        (1450, +0.28),  # crossing threshold back inside
        (1515, +0.48),  # entering warm hallway
        (1560, +0.65),  # indoor re-adaptation
        (1620, +0.72),  # fully back indoors
        (1800, +0.72),  # final blink & end
    ]

    ks = [k[0] for k in knots]
    vs = [k[1] for k in knots]
    evs = []
    for f in range(1, n_frames + 1):
        if f <= ks[0]:
            ev = vs[0]
        elif f >= ks[-1]:
            ev = vs[-1]
        else:
            ev = vs[-1]
            for j in range(len(ks) - 1):
                if ks[j] <= f <= ks[j + 1]:
                    t = (f - ks[j]) / float(ks[j + 1] - ks[j])
                    ev = vs[j] + t * (vs[j + 1] - vs[j])
                    break
        evs.append(round(ev, 4))

    log2_mid = math.log2(0.18)
    log2_luma = [round(log2_mid - ev, 4) for ev in evs]
    frames_dict = {str(k): round(v, 4) for k, v in knots}

    out = {
        "fps": cam["fps"],
        "frame_count": n_frames,
        "notes": "v2-R9 rainy-night target EV before continuous asymmetric adaptation. "
                 "Balanced Shot 02 lower-frame exposure (~-0.20 EV), gritty wet tarmac, warm Stall #2 steam and 408 return.",
        # Partial chromatic adaptation in stops. Green is the reference.
        # Warm window illumination transitions to neutral at the curb.
        "white_balance_ev": [
            [280, 0., 0.], [370, -.091, .184], [465, -.091, .184],
            [580, 0., 0.], [650, .045, -.082], [720, 0., 0.], [825, .095, -.205],
            [911, .095, -.205], [1015, -.086, .15], [1072, -.086, .15],
            [1140, 0., .02], [1160, 0., .02], [1240, .085, -.17],
            [1310, .085, -.17], [1450, 0., 0.],
        ],
        "frames": frames_dict,
        "ev": evs,
        "log2_luma": log2_luma,
        "stats": {
            "ev_indoor_f30": evs[29],
            "ev_doorway_f360": evs[359],
            "ev_shoes_f650": evs[649],
            "ev_canyon_f860": evs[859],
            "ev_panorama_f1080": evs[1079],
            "ev_corridor_f1150": evs[1149],
            "ev_lookback_f1260": evs[1259],
            "ev_min": min(evs),
            "ev_max": max(evs),
        },
    }
    dst = os.path.join(ROOT, "core", "luminance.json")
    tmp = f"{dst}.{os.getpid()}.tmp"
    with open(tmp, "w") as fp:
        json.dump(out, fp)
    os.replace(tmp, dst)
    print(f"WROTE {dst} (frames={len(evs)}, knots={len(knots)}, ev range=[{min(evs):+.2f}, {max(evs):+.2f}])", flush=True)


def wet_practicals(col):
    """Glossy lobes for the shop lighting, traffic and illuminated signs.

    Each source is fixed in world space. Keep the existing broad diffuse
    fields for soft illumination, and resolve the individual lamps in the
    specular path. Shadows still let customers and traffic occlude the lamps.
    """
    def strip(label, pos, ground_xy, width, height, power, color, spread=76):
        x, y = ground_xy
        light = add_area(col, "LIGHT_HK_Strip_" + label, pos, (x, y, ground.z(x, y)),
                         power, color, width, height, "RECTANGLE", spread,
                         glossy=True, transmission=False, diffuse=False)
        light.visible_volume_scatter = False

    ivory = (1., .86, .68)
    gold = (1., .53, .165)
    ruby = (1., .009, .021)
    jade = (.012, 1., .46)
    white = (.82, .92, 1.)

    # Shop window jambs, the café awning and the hanging roast case.
    for i, (x, z, watts, tint) in enumerate([
        (-7.14, 1.36, 44, ivory), (-6.66, 1.47, 28, gold),
        (-6.37, 1.35, 54, ivory), (-5.80, 1.76, 38, gold),
        (-4.02, 1.56, 42, ivory), (-3.65, 1.28, 30, gold),
        (-2.95, 1.32, 28, gold), (-2.16, 1.44, 37, ivory),
        (3.64, 1.48, 31, white), (4.28, 1.61, 38, white),
        (5.40, 1.44, 30, white), (6.72, 1.46, 32, white),
        (7.48, 1.56, 27, ruby), (8.54, 1.36, 38, white),
    ]):
        strip(f"Window{i:02d}", (x, 14.30, z), (.52*x, 7.7), .12, 1.32, watts*.0168, tint)
    strip("CafeFascia", (-6.0, 13.52, 2.52), (-2.8, 5.9), 3.74, .10, 1.95, gold)
    strip("Roast", (-2.49, 14.22, 2.07), (-1.20, 6.4), 1.78, .09, .86, ivory)
    strip("WingOn", (6.28, 14.12, 2.47), (3.1, 6.1), 4.72, .12, 1.38, white)
    for i, x in enumerate((-5.54, -4.88, -4.19, -3.69)):
        strip(f"Awning{i}", (x, 11.84, 1.86), (.52*x, 6.3), .092, .37, 1.38, ivory)

    # Reflected tube banks under the canopy. Unequal lengths and offsets
    # preserve dark gaps and break up the crests as the water ripples.
    # Rebalanced for R9 Shot 02 EV lift (-0.78 -> -0.27) so upper pools stay vivid without blowing out!
    for name, origin, tint, watts in [
        ("WingOnCross", (-1.44, 11.47, 6.79), (1., .63, .30), 5.20),
        ("SeafoodRuby", (2.36, 12.83, 6.15), ruby, 2.05),
        ("SeafoodJade", (5.41, 12.15, 6.03), jade, 1.28),
    ]:
        x, y, z = origin
        for i, (dx, dz, length, intensity) in enumerate([
            (-.39, .10, .24, .058), (-.07, -.16, .46, 1.75),
            (.15, .18, .30, .53), (.54, -.07, .18, .035),
        ]):
            strip(f"{name}{i}", (x+dx, y, z+dz), (.16*x, 5.34),
                  .042, length, watts*intensity, tint, 36)

    # Visible edges of the upper café and watch boxes at a steep grazing
    # angle on the grate, curb chips and raised tactile studs.
    strip("CanopyCafe", (-4.50, 10.96, 8.51), (-.82, 4.97), 2.62, .09, 7.0, ivory, 42)
    strip("CanopyClock", (3.41, 11.16, 8.13), (.59, 4.89), 2.28, .08, 2.9, gold, 46)
    strip("CanopyBank", (4.08, 10.73, 11.22), (.47, 4.56), .12, 1.64, 4.0, ivory, 48)

    # Shot 02 grazing overhead wet specular catchlights for glistening Eco-Pavers, tactile domes, curb chips & DSD grate
    strip("Shot02_CatchL", (-1.15, 6.10, 4.05), (-.42, 4.26), 2.10, .24, 1.15, ivory, 34)
    strip("Shot02_CatchR", ( 1.45, 6.25, 4.20), ( .68, 4.24), 2.10, .24, 0.95, gold, 34)
    strip("Shot02_GrateRim", (-1.05, 6.65, 3.55), (-.77, 4.90), 1.35, .18, 1.85, ivory, 30)

    # Shot 06 left wet sidewalk pavers crisp crimson/white neon reflection glints
    # (aimed strictly west-southwest onto y=2.5..4.1 sidewalk pavers — zero spill onto Shot 05's traffic lane!)
    strip("Shot06_RubyPaver",  (10.8, 2.65, 3.25), (1.8, 3.25), .16, 1.10, 1.75, ruby, 34)
    strip("Shot06_WhitePaver", (13.8, 2.95, 3.85), (2.4, 3.55), .18, 1.15, 1.55, white, 34)

    # Sidewalk and receding corridor. The bus stop lamps and tail lenses
    # face down the traffic lane. The chestnut vendor stays diffuse only.
    strip("Route296C", (21.90, 8.37, 3.58), (6.3, 5.39), .16, .19, 1.45, (1., .68, .34), 56)
    strip("GoldenDragon", (13.48, 11.85, 5.69), (4.1, 6.1), .14, 1.04, .49, ruby)
    strip("DragonBorder", (13.48, 10.63, 5.78), (4.1, 6.1), .10, 1.26, .43, jade)
    strip("MingWah", (.81, .68, 3.26), (-1.4, 1.7), 1.54, .075, .21, ruby, 62)
    strip("Pavement", (11.06, 1.32, 4.76), (3.9, 3.55), .13, 1.32, 1.28, gold)
    strip("DispensaryBlade", (17.34, 6.24, 6.38), (4.5, 4.85), .15, 1.26, 1.40, ivory)
    strip("RoastBlade", (17.01, 3.38, 4.16), (5.1, 4.04), .13, 1.25, 1.25, ruby)
    for i, sl in enumerate((L.STREETLIGHT_L, L.STREETLIGHT_R,
                            L.STREETLIGHT_FAR_L, L.STREETLIGHT_FAR_R)):
        x, y = sl["x"], sl["y"]
        strip(f"StreetLamp{i}", (x, y, sl["z"]+sl["h"]-.22), (x*.5, 5.), .11, .64, .52, ivory)
    for i, (x, y, z, tint, power) in enumerate([
        (11.52, 7.98, .36, ruby, 14), (11.52, 9.09, .36, ruby, 14),
        (21.66, 6.93, .54, ruby, 23), (21.66, 8.88, .54, ruby, 23),
        (21.66, 6.93, .29, gold, 12), (21.66, 8.88, .29, gold, 12),
        (17.99, 9.91, 5.7, ivory, 34), (29.94, 9.87, 6.1, white, 44),
    ]):
        strip(f"Corridor{i}", (x, y, z), (7.3, 5.45), .20, .52, power*.073, tint, 54)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.cycles.device = "CPU"
    col = bkit.make_collection("LIGHT")
    world = build_night_world()

    # ------------------------------------------------------------------
    # 1. WARM COZY APARTMENT INTERIOR PRACTICAL RIG & 408 LANTERN SCONCE
    # ------------------------------------------------------------------
    fl = L.FLOOR_LAMP
    add_point(col, "LIGHT_FloorLamp", (fl["x"], fl["y"], fl["z"]),
              energy=98.0, color=(1.0, 0.64, 0.30), radius=0.18)

    add_point(col, "LIGHT_CeramicTableLamp", (-3.26, -1.30, 1.16),
              energy=42.0, color=(1.0, 0.65, 0.31), radius=0.14)

    add_point(col, "LIGHT_KitchenPendant", (2.2, -3.2, 2.05),
              energy=46.0, color=(1.0, 0.72, 0.40), radius=0.14)

    add_area(col, "LIGHT_KitchenUnderCab", (3.1, -0.65, 1.42), (3.1, -0.65, 0.0),
             energy=22.0, color=(1.0, 0.76, 0.46), size=1.35, size_y=0.14,
             shape="RECTANGLE", spread_deg=118.0, glossy=False, transmission=False)

    # Moody warm 2450K doorway hallway spill light inside 408 (+0.05, -1.20, 2.25) -> weathered vintage mosaic mood!
    add_point(col, "LIGHT_EntryCeiling", (0.05, -1.20, 2.25),
              energy=135.0, color=(1.0, 0.60, 0.22), radius=0.18, glossy=False)

    # Deep atmospheric warm hallway glow behind 408
    add_point(col, "LIGHT_HallwaySpill", (-0.15, -5.4, 1.92),
              energy=88.0, color=(1.0, 0.52, 0.17), radius=0.16, glossy=False)

    # Warm doorway threshold spill aimed out across drenched wet concrete stoop steps (glossy=True for wet step sheen!)
    add_area(col, "LIGHT_EntryFloorGlow", (0.02, -0.45, 1.55), (0.02, 0.75, -0.15),
             energy=108.0, color=(1.0, 0.52, 0.17), size=0.88, size_y=0.88,
             shape="ELLIPSE", spread_deg=135.0, glossy=True, transmission=False)

    # Warm 2600K table lamp inside WIN_LIVING visible through raised blinds in Shot 06
    add_point(col, "LIGHT_LivingWindowLamp", (-2.05, -0.82, 1.05),
              energy=62.0, color=(1.0, 0.62, 0.24), radius=0.14, glossy=False)

    # Align the light with the caged bulb. The visible glass supplies its own highlights.
    sconce = add_point(col, "LIGHT_EntrySconce", (0.76, 0.184, 1.945),
                       energy=124.0, color=(1., 1., 1.), radius=0.098, glossy=False)
    sconce.data.use_temperature = True
    sconce.data.temperature = 2400

    # ------------------------------------------------------------------
    # 2. AUTHENTIC WARM DOCUMENTARY KOWLOON STREET & NEON CANOPY RIG
    # ------------------------------------------------------------------
    # Warm white streetlights at all 4 streetlamp poles
    for label, sl in [
        ("LIGHT_Street_L", L.STREETLIGHT_L),
        ("LIGHT_Street_R", L.STREETLIGHT_R),
        ("LIGHT_Street_FarL", L.STREETLIGHT_FAR_L),
        ("LIGHT_Street_FarR", L.STREETLIGHT_FAR_R),
    ]:
        gz = sl["z"] + sl["h"] - 0.16
        add_spot(col, label, (sl["x"], sl["y"], gz), (sl["x"], sl["y"], sl["z"]),
                 energy=380.0, color=(1.0, 0.805, 0.648), radius=0.22, spot_deg=152.0, blend=0.65)

    # Cool sky reflected off the upper facade over the eastbound corridor.
    # Spread the bounce over the road and pavement, keeping sign reflections local.
    add_area(col, "LIGHT_HK_SlateBounce", (8.0, 8.50, 6.5), (8.0, 5., .65),
             energy=820., color=(.28, .56, 1.), size=11., size_y=5.5,
             shape="RECTANGLE", spread_deg=145., glossy=False)

    corridor_fill = (.81, .89, 1.)
    # Corridor mid/far/ultra-far separation down +X (Shot 05 f1150)
    add_spot(col, "LIGHT_HK_Corridor_Mid", (18.0, 10.0, 5.8), (18.0, 10.0, -0.50),
             energy=880.0, color=corridor_fill, radius=0.24, spot_deg=152.0, blend=0.68,
             glossy=False, transmission=False)

    add_spot(col, "LIGHT_HK_Corridor_Far", (30.0, 10.0, 6.2), (30.0, 10.0, -0.50),
             energy=1050.0, color=corridor_fill, radius=0.26, spot_deg=155.0, blend=0.70,
             glossy=False, transmission=False)

    add_spot(col, "LIGHT_HK_Corridor_UltraFar", (44.0, 10.0, 6.8), (44.0, 10.0, -0.50),
             energy=1250.0, color=corridor_fill, radius=0.28, spot_deg=155.0, blend=0.72,
             glossy=False, transmission=False)

    # Warm stoop return, Shot 02 sidewalk overhead fill, and cool-warm reflected window light along the pavement.
    add_area(col, "LIGHT_HK_StoopReturn", (1.65, 1.74, 2.95), (.28, 1.3, -.22),
             70., (1., .43, .18), 2.15, 1.24, "RECTANGLE", 104., glossy=False)
    # Controlled warm-neutral overhead streetlamp/shopfront fill tightly illuminating Shot 02 lower sidewalk
    # (remember Blender AREA spread is energy-conserving: 5.5W @ 44deg gives a gentle, realistic streetlamp bounce!)
    add_area(col, "LIGHT_HK_Shot02_SidewalkFill", (.15, 3.15, 2.45), (.15, 3.88, -.36),
             5.5, (1., .72, .46), 1.80, .75, "RECTANGLE", 44., glossy=True, transmission=False)
    add_area(col, "LIGHT_HK_PavementFill", (6.8, 4.35, 3.2), (6.4, 2.44, -.34),
             170., (.82, .90, 1.), 4.4, 1.4, "RECTANGLE", 112., glossy=False)
    # Warm-neutral wet sidewalk bounce around Stall #2 (aimed strictly down-east so zero wall hotspot on #408!)
    add_area(col, "LIGHT_HK_Stall2_PaverBounce", (5.80, 3.35, 2.35), (6.00, 2.75, -.36),
             42., (1., .85, .68), 3.0, 1.3, "RECTANGLE", 92., glossy=True, transmission=False)
    # Shot 05 right-hand pavement spill along +X
    add_area(col, "LIGHT_HK_RightPav_1", (12.5, 2.3, 3.1), (13.0, 2.8, -0.4),
             energy=220.0, color=corridor_fill, size=2.8, size_y=1.2,
             shape="RECTANGLE", spread_deg=125.0, glossy=False)

    add_area(col, "LIGHT_HK_RightPav_2", (19.5, 2.3, 3.1), (20.0, 3.2, -0.4),
             energy=260.0, color=corridor_fill, size=3.2, size_y=1.2,
             shape="RECTANGLE", spread_deg=128.0, glossy=False)

    add_area(col, "LIGHT_HK_RightPav_3", (28.0, 2.3, 3.2), (28.5, 3.5, -0.4),
             energy=290.0, color=corridor_fill, size=3.6, size_y=1.2,
             shape="RECTANGLE", spread_deg=130.0, glossy=False)

    # Diffuse component of the lamps resolved individually in wet_practicals().
    add_area(col, "LIGHT_HK_CafeSpill", (-6.0, 14.5, 2.4), (-5.2, 7.5, -0.45),
             energy=390.0, color=(1.0, 0.76, 0.55), size=4.2, size_y=2.0,
             shape="RECTANGLE", spread_deg=122.0, glossy=False)

    add_area(col, "LIGHT_HK_RoastWarm", (-2.2, 14.6, 2.2), (-2.0, 8.6, -0.45),
             energy=305.0, color=(1.0, 0.55, 0.23), size=2.4, size_y=1.8,
             shape="RECTANGLE", spread_deg=118.0, glossy=False)

    add_area(col, "LIGHT_HK_DispensaryWhite", (6.8, 14.5, 2.5), (5.6, 7.5, -0.45),
             energy=290.0, color=(0.94, 0.96, 1.0), size=4.6, size_y=2.2,
             shape="RECTANGLE", spread_deg=122.0, glossy=False)

    # The opposite shop row is on the left looking east along the street.
    fill = add_area(col, "LIGHT_HK_Corridor_ShopFill", (21.0, 14.35, 3.25),
                    (21.5, 9.4, -0.42), 265.0, (1., 1., 1.), 6.4, 1.6,
                    "RECTANGLE", 118.0, glossy=False)
    fill.data.use_temperature = True
    fill.data.temperature = 5200

    # Alley depth motivated practicals illuminating dense neon-alleyway wet-poncho crowds
    add_area(col, "LIGHT_HK_Alley_MidCool", (0.2, 23.5, 2.4), (0.8, 22.0, -0.44),
             energy=460.0, color=(0.96, 0.92, 0.86), size=2.0, size_y=1.5,
             shape="RECTANGLE", spread_deg=128.0, glossy=False)

    add_area(col, "LIGHT_HK_Alley_DeepWarm", (1.6, 33.0, 2.5), (0.6, 31.0, -0.44),
             energy=540.0, color=(1.0, 0.70, 0.34), size=2.0, size_y=1.5,
             shape="RECTANGLE", spread_deg=128.0, glossy=False)

    add_area(col, "LIGHT_HK_Alley_CrossStreet", (0.8, 48.0, 4.0), (0.8, 38.0, -0.44),
             energy=860.0, color=(1.0, 0.66, 0.28), size=3.2, size_y=2.6,
             shape="ELLIPSE", spread_deg=135.0, glossy=False)

    # Warm-neutral reflected urban bounce on upper Tong Lau facades, trusses & falling overhead rain (Shot 03!)
    add_area(col, "LIGHT_HK_TowerGrazing", (0.0, 9.0, 14.0), (0.5, 16.5, 20.0),
             energy=1350.0, color=(1.0, 0.88, 0.75), size=6.5, size_y=4.5,
             shape="ELLIPSE", spread_deg=138.0, glossy=False, transmission=False)

    add_area(col, "LIGHT_HK_TrussWarmGraze", (-2.5, 8.5, 10.5), (2.0, 14.5, 11.5),
             energy=640.0, color=(1.0, 0.86, 0.71), size=5.2, size_y=3.2,
             shape="ELLIPSE", spread_deg=135.0, glossy=False, transmission=False)

    # Upward light from illuminated boxes. Restrict the lower edge of
    # each beam to the upper stories to keep the storefronts neutral.
    for label, pos, target, watts, kelvin in [
        ("West", (-4.1, 8.7, 5.7), (-5.1, 14.9, 10.2), 315., 2700),
        ("East", (4.8, 8.6, 5.6), (5.1, 14.9, 10.2), 325., 2650),
        ("Truss", (0., 7.3, 6.3), (0., 11.3, 11.5), 184., 2600),
        ("Upper", (0., 9.6, 12.4), (.6, 15.7, 20.), 690., 2800),
    ]:
        lamp = add_area(col, "LIGHT_HK_Canopy" + label, pos, target, watts, (1., 1., 1.),
                        5.5, 2.6, "RECTANGLE", 94., glossy=False)
        lamp.data.use_temperature = True
        lamp.data.temperature = kelvin

    # 4 Upward Street-Bounce Grazing AREA Lights (Round 6 — 4x lift in warm amber-neutral 3400K so 2nd-4th floor
    # Tong Lau plaster, rusted cages & AC units glow with rich 35mm shadow detail; visible_glossy=False!)
    warm_3400k = (1.0, 0.87, 0.72)
    add_area(col, "LIGHT_HK_FacadeLift_FarL", (-5.8, 11.5, 3.8), (-5.5, 15.2, 8.0),
             energy=700.0, color=warm_3400k, size=4.8, size_y=2.4,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    add_area(col, "LIGHT_HK_FacadeLift_FarR", (6.4, 11.5, 3.8), (6.4, 15.2, 8.2),
             energy=680.0, color=(1.0, 0.88, 0.74), size=5.2, size_y=2.4,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    add_area(col, "LIGHT_HK_FacadeLift_CorridorFar", (18.5, 11.5, 4.2), (19.5, 15.2, 8.8),
             energy=480.0, color=warm_3400k, size=6.2, size_y=2.6,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    add_area(col, "LIGHT_HK_FacadeLift_Own408", (0.4, 3.8, 2.2), (0.2, 0.0, 5.8),
             energy=460.0, color=warm_3400k, size=4.6, size_y=2.2,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    # ------------------------------------------------------------------
    # Steam backlights stay diffuse so the wet mosaic cannot mirror a bare point source.
    for name, position, watts, radius in [
        ("Hawker1_Bulb", (-4.35, 11.95, 1.54), 135.0, 0.064),
        ("Hawker2_Bulb", (4.78, 2.24, 1.52), 150.0, 0.095),
        ("Hawker2_Boxes", (2.85, 2.55, 1.62), 54.0, 0.11),
        ("Hawker3_Bulb", (9.50, 1.90, 1.50), 75.0, 0.057),
    ]:
        bulb = add_point(col, "LIGHT_HK_" + name, position, watts, (1., 1., 1.), radius,
                         glossy=False, transmission=False)
        bulb.data.use_temperature = True
        bulb.data.temperature = 2800 if name == "Hawker2_Bulb" else (2900 if name == "Hawker2_Boxes" else 2700)

    # Narrow rear flags on the two chestnut pendants intercept the grazing
    # wall bounce without dimming the counter or the bulbs seen from the street.
    # At f1260 the virtual eye behind the mosaic is (-3.85, -4.10, 1.28).
    black = bkit.make_simple_pbr("LIGHT_flag_black", color=(.002, .002, .002), rough=1.)
    for i, x in enumerate((9.76, 9.24)):
        lamp = Vector((x, 2.06, 1.54))
        to_wall = (Vector((-3.85, -4.10, 1.28)) - lamp).normalized()
        cx, cy, cz = lamp + .24 * to_wall
        flag = bkit.add_box(f"LIGHT_ChestnutFlag_{i}", col, cx-.002, cx+.002,
                            cy-.085, cy+.085, cz-.078, cz+.078, mat=black)
        flag.rotation_euler.z = math.atan2(to_wall.y, to_wall.x)
        flag.visible_camera = False
        flag.visible_diffuse = False
        flag.visible_transmission = False

    wet_practicals(col)

    # Subtle warm ruby spill from cantilevered 明華賓館 (Ming Wah Guest House) sign above apartment 408
    add_area(col, "LIGHT_HK_OwnCanopy_Ruby", (0.8, 2.0, 3.4), (0.3, 0.3, 1.5),
             energy=82.0, color=(1.0, 0.17, 0.095), size=2.4, size_y=1.4,
             shape="ELLIPSE", spread_deg=120.0, glossy=False)

    # Subtle warm-neutral ambient street bounce grazing apartment 408's weathered celadon mosaic tiles
    add_area(col, "LIGHT_HK_OwnFacade_Fill", (-0.4, 3.2, 2.4), (-0.2, 0.0, 1.4),
             energy=51.0, color=(1.0, 0.64, 0.38), size=3.2, size_y=2.0,
             shape="ELLIPSE", spread_deg=125.0, glossy=False)

    # ------------------------------------------------------------------
    # 5. DISTANCE-CLAMPED RAINY NIGHT ATMOSPHERIC CANYON MIST
    # ------------------------------------------------------------------
    build_canyon_rain_mist(col)

    write_luminance_json()
    bkit.publish("LIGHT", col, world=world)


if __name__ == "__main__":
    build()
