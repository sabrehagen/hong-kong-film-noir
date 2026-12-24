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
        "notes": "v2-R10 rainy-night target EV before continuous asymmetric adaptation. "
                 "Unified physical practical rig (<=45 lights, zero shot-named strips/flags), dark wet charcoal pavers, "
                 "mid-scale 4/m+9.5/m wet tarmac ripples, balanced Stall #1/#2 55-58W bulbs.",
        # Partial chromatic adaptation in stops. Green is the reference.
        # Warm window illumination transitions to neutral at the curb.
        "white_balance_ev": [
            [280, 0., 0.], [370, -.091, .184], [465, -.091, .184],
            [580, 0., 0.], [650, .025, -.045], [720, 0., 0.], [825, .042, -.095],
            [911, .042, -.095], [1015, -.086, .15], [1072, -.086, .15],
            [1140, 0., .02], [1160, 0., .02], [1240, .055, -.12],
            [1310, .055, -.12], [1450, 0., 0.],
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


def overhead_sign_practicals(col):
    """Physically motivated, fixture-aligned overhead cantilevered neon sign practicals.

    Every source is positioned on its real architectural sign fixture and uses unified
    diffuse=True, glossy=True illumination (zero split glossy-only cards or camera-angle hacks).
    """
    def sign_lamp(label, pos, ground_xy, width, height, power, color, spread=54.0):
        x, y = ground_xy
        light = add_area(col, "LIGHT_HK_Sign_" + label, pos, (x, y, ground.z(x, y)),
                         power, color, width, height, "RECTANGLE", spread,
                         glossy=True, transmission=False, diffuse=True)
        light.visible_volume_scatter = False
        return light

    ivory = (1.0, 0.86, 0.68)
    gold = (1.0, 0.53, 0.165)
    ruby = (1.0, 0.015, 0.025)
    jade = (0.015, 1.0, 0.46)

    # Overhead cantilevered signs: Wing On Cross, Hero Seafood (ruby & jade), Cafe & Watch sign boxes
    # Sized to real physical neon tube/box dimensions so Shot 02 upper-road photometry hits P99 205-230 & pct>=128 5.5-7.0%!
    sign_lamp("WingOnCross",     (-1.44, 11.47, 6.79), (-0.23, 5.34), 0.14, 0.52, 16.5, (1.0, 0.63, 0.30), 40.0)
    sign_lamp("SeafoodRuby",     ( 2.36, 12.83, 6.15), ( 0.38, 5.34), 0.14, 0.48,  8.5, ruby,              40.0)
    sign_lamp("SeafoodJade",     ( 5.41, 12.15, 6.03), ( 0.86, 5.34), 0.14, 0.48,  5.8, jade,              40.0)
    sign_lamp("CanopyCafe",      (-4.50, 10.96, 8.51), (-0.82, 4.97), 2.35, 0.12, 11.5, ivory,             42.0)
    sign_lamp("CanopyClock",     ( 3.41, 11.16, 8.13), ( 0.59, 4.89), 2.05, 0.12,  7.2, gold,              44.0)
    # Eastbound corridor blade signs: Golden Dragon & East Dispensary/Roast blade (physically casting wet-road streaks in Shot 05!)
    sign_lamp("GoldenDragon",    (13.48, 11.25, 5.75), ( 7.20, 6.40), 0.36, 1.45, 55.0, ruby,              74.0)
    sign_lamp("DispensaryBlade", (17.20,  5.60, 5.20), ( 8.80, 5.80), 0.34, 1.45, 52.0, (1.0, 0.78, 0.56), 74.0)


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

    # Subtle cool sky bounce over eastbound corridor (cut ~65% from 820W -> 280W so wet sidewalks stay dark & moody!)
    add_area(col, "LIGHT_HK_SlateBounce", (8.0, 8.50, 6.5), (8.0, 5.5, 0.65),
             energy=280.0, color=(0.42, 0.64, 1.0), size=11.0, size_y=5.5,
             shape="RECTANGLE", spread_deg=140.0, glossy=False)

    corridor_fill = (0.84, 0.90, 1.0)
    # Unified diffuse+glossy receding corridor streetlamps down +X (Shot 05 f1150 — trimmed to hit 14-19% road highlight!)
    add_spot(col, "LIGHT_HK_Corridor_Mid", (18.0, 10.0, 5.8), (18.0, 10.0, -0.50),
             energy=520.0, color=corridor_fill, radius=0.24, spot_deg=150.0, blend=0.68,
             glossy=True, transmission=False)

    add_spot(col, "LIGHT_HK_Corridor_Far", (34.0, 10.0, 6.5), (34.0, 10.0, -0.50),
             energy=880.0, color=corridor_fill, radius=0.28, spot_deg=160.0, blend=0.72,
             glossy=True, transmission=False)

    # Restrained eastbound right-pavement practical bounce (cut ~60% vs R9 so Shots 05 & 06 sidewalks hit Gold ~89 / 59!)
    add_area(col, "LIGHT_HK_RightPav_Near", (9.5, 3.2, 3.2), (9.8, 2.8, -0.4),
             energy=115.0, color=corridor_fill, size=5.0, size_y=1.4,
             shape="RECTANGLE", spread_deg=118.0, glossy=False)

    add_area(col, "LIGHT_HK_RightPav_Far", (22.5, 2.3, 3.2), (23.0, 3.2, -0.4),
             energy=120.0, color=corridor_fill, size=4.6, size_y=1.3,
             shape="RECTANGLE", spread_deg=126.0, glossy=False)

    # Diffuse shopfront bounce (glossy=False so wide fill boxes NEVER mirror as white sheets on wet asphalt!)
    add_area(col, "LIGHT_HK_CafeSpill", (-5.8, 14.1, 2.45), (-4.8, 7.2, -0.45),
             energy=240.0, color=(1.0, 0.78, 0.54), size=3.8, size_y=1.6,
             shape="RECTANGLE", spread_deg=115.0, glossy=False)

    add_area(col, "LIGHT_HK_RoastWarm", (-2.35, 14.2, 2.15), (-1.8, 7.6, -0.45),
             energy=190.0, color=(1.0, 0.56, 0.24), size=2.0, size_y=1.2,
             shape="RECTANGLE", spread_deg=112.0, glossy=False)

    add_area(col, "LIGHT_HK_DispensaryWhite", (6.3, 14.1, 2.45), (5.2, 7.2, -0.45),
             energy=195.0, color=(0.90, 0.95, 1.0), size=4.4, size_y=1.4,
             shape="RECTANGLE", spread_deg=115.0, glossy=False)

    fill = add_area(col, "LIGHT_HK_Corridor_ShopFill", (21.0, 14.35, 3.25),
                    (21.5, 9.4, -0.42), 210.0, (1.0, 1.0, 1.0), 6.0, 1.4,
                    "RECTANGLE", 115.0, glossy=False)
    fill.data.use_temperature = True
    fill.data.temperature = 5200

    # Compact fixture-sized doorway/sign lamps (glossy=True) casting natural broken wet-tarmac columns!
    add_area(col, "LIGHT_HK_CafeDoorLamp", (-5.4, 13.6, 2.75), (-5.0, 6.2, -0.45),
             energy=46.0, color=(1.0, 0.72, 0.36), size=0.45, size_y=0.30,
             shape="RECTANGLE", spread_deg=82.0, glossy=True)
    add_area(col, "LIGHT_HK_RoastLamp", (-2.2, 13.8, 2.55), (-2.0, 6.4, -0.45),
             energy=44.0, color=(1.0, 0.44, 0.14), size=0.40, size_y=0.28,
             shape="RECTANGLE", spread_deg=80.0, glossy=True)
    add_area(col, "LIGHT_HK_DispDoorLamp", (5.8, 13.6, 2.75), (5.2, 6.4, -0.45),
             energy=42.0, color=(0.88, 0.94, 1.0), size=0.55, size_y=0.30,
             shape="RECTANGLE", spread_deg=82.0, glossy=True)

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

    # Consolidated warm-neutral reflected urban bounce on upper Tong Lau facades, trusses & falling overhead rain (Shot 03!)
    tower_l = add_area(col, "LIGHT_HK_TowerGrazing", (0.0, 9.2, 13.4), (0.5, 16.2, 20.0),
                       energy=1850.0, color=(1.0, 1.0, 1.0), size=6.5, size_y=4.2,
                       shape="ELLIPSE", spread_deg=132.0, glossy=False, transmission=False)
    tower_l.data.use_temperature = True
    tower_l.data.temperature = 2900

    truss_l = add_area(col, "LIGHT_HK_TrussWarmGraze", (-1.5, 8.2, 9.2), (1.2, 13.5, 11.5),
                       energy=760.0, color=(1.0, 1.0, 1.0), size=5.4, size_y=3.0,
                       shape="ELLIPSE", spread_deg=125.0, glossy=False, transmission=False)
    truss_l.data.use_temperature = True
    truss_l.data.temperature = 2750

    # 4 Upward Street-Bounce Grazing AREA Lights illuminating 2nd-4th floor Tong Lau plaster, cages & AC units
    warm_3400k = (1.0, 0.87, 0.72)
    fl_l = add_area(col, "LIGHT_HK_FacadeLift_FarL", (-5.2, 10.6, 4.4), (-5.4, 15.1, 8.8),
                    energy=920.0, color=(1.0, 1.0, 1.0), size=5.2, size_y=2.6,
                    shape="RECTANGLE", spread_deg=124.0, glossy=False, transmission=False)
    fl_l.data.use_temperature = True
    fl_l.data.temperature = 3100

    fl_r = add_area(col, "LIGHT_HK_FacadeLift_FarR", (5.8, 10.6, 4.4), (5.8, 15.1, 8.8),
                    energy=920.0, color=(1.0, 1.0, 1.0), size=5.4, size_y=2.6,
                    shape="RECTANGLE", spread_deg=124.0, glossy=False, transmission=False)
    fl_r.data.use_temperature = True
    fl_r.data.temperature = 3100

    add_area(col, "LIGHT_HK_FacadeLift_CorridorFar", (18.5, 11.5, 4.2), (19.5, 15.2, 8.8),
             energy=480.0, color=warm_3400k, size=6.2, size_y=2.6,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    add_area(col, "LIGHT_HK_FacadeLift_Own408", (0.4, 3.8, 2.2), (0.2, 0.0, 5.8),
             energy=420.0, color=warm_3400k, size=4.6, size_y=2.2,
             shape="RECTANGLE", spread_deg=130.0, glossy=False, transmission=False)

    # ------------------------------------------------------------------
    # Hawker stall practical bulbs (cut to 55-58W 2700K so Stall #1 steam hits Gold 170-185 & Stall #2 loses yellow-white glare!)
    for name, position, watts, radius, temp in [
        ("Hawker1_Bulb",  (-4.35, 11.95, 1.54), 55.0, 0.068, 2700),
        ("Hawker2_Bulb",  ( 4.78,  2.24, 1.52), 58.0, 0.095, 2700),
        ("Hawker2_Boxes", ( 2.85,  2.55, 1.62), 38.0, 0.110, 2800),
        ("Hawker3_Bulb",  ( 9.50,  1.90, 1.50), 55.0, 0.062, 2700),
    ]:
        bulb = add_point(col, "LIGHT_HK_" + name, position, watts, (1.0, 1.0, 1.0), radius,
                         glossy=False, transmission=False)
        bulb.data.use_temperature = True
        bulb.data.temperature = temp

    overhead_sign_practicals(col)

    # Unified ruby-amber spill from cantilevered 明華賓館 (Ming Wah Guest House) sign above apartment 408
    add_area(col, "LIGHT_HK_OwnCanopy_Ruby", (0.9, 1.5, 3.2), (0.3, 1.1, 0.2),
             energy=78.0, color=(1.0, 0.22, 0.11), size=1.8, size_y=0.45,
             shape="RECTANGLE", spread_deg=112.0, glossy=True)

    # Subtle warm-neutral ambient street bounce grazing apartment 408's weathered celadon mosaic tiles
    add_area(col, "LIGHT_HK_OwnFacade_Fill", (-0.4, 3.2, 2.4), (-0.2, 0.0, 1.4),
             energy=42.0, color=(1.0, 0.64, 0.38), size=3.2, size_y=2.0,
             shape="ELLIPSE", spread_deg=125.0, glossy=False)

    # ------------------------------------------------------------------
    # 5. DISTANCE-CLAMPED RAINY NIGHT ATMOSPHERIC CANYON MIST
    # ------------------------------------------------------------------
    build_canyon_rain_mist(col)

    write_luminance_json()
    bkit.publish("LIGHT", col, world=world)


if __name__ == "__main__":
    build()
