"""Animated pedestrians, hawkers, rainfall and zero-emission culinary steam for LIFE."""
import bpy
import bmesh
import os
import sys
import math
import random
import subprocess
import zlib
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground
import wind
import bkit

AREA = "LIFE"
TEX_DIR = os.path.join(ROOT, "assets", "tex")
STEP = 8

CAM_WALK = [
    (0.02, -0.70), (0.02, -0.50), (0.16, 3.92), (0.18, 3.65),
    (0.15, 1.70), (-0.60, 4.30), (-3.70, 4.55), (-3.85, 4.10), (0.0, 0.0),
]
CAM_WALK_SEGMENTS = list(zip(CAM_WALK, CAM_WALK[1:]))
HERO_CAM_3D = [
    (0.01, -0.50, 1.60),  # Shot 01 doorway reveal
    (0.15,  3.96, 0.90),  # Shot 02 curb boots
    (0.18,  3.65, 1.32),  # Shot 03 overhead neon canyon
    (0.15,  1.70, 1.28),  # Shot 04 street reveal
    (-0.60, 4.30, 1.30),  # Shot 05 corridor & Stall #2
    (-4.40, 5.60, 1.15),  # Shot 06 lookback
]


def det_seed(tag):
    return zlib.crc32(str(tag).encode("utf-8")) & 0xFFFFFFFF


def hex_lin(hex_str):
    h = hex_str.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals)


def dist_point_to_segment_2d(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    denom = abx * abx + aby * aby
    if denom < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / denom))
    return math.hypot(px - (ax + t * abx), py - (ay + t * aby))


def min_cam_path_dist(px, py):
    return min(dist_point_to_segment_2d(px, py, a[0], a[1], b[0], b[1]) for a, b in CAM_WALK_SEGMENTS)


def min_cam_path_dist_3d(px, py, pz):
    """3D eye-clearance distance to camera walk path & hero cameras so overhead rain
    (e.g. Shot 03 canyon above z=2.5m) is NEVER carved out by a 2D vertical cylinder!"""
    d_xy = min_cam_path_dist(px, py)
    d_walk = math.hypot(d_xy, pz - 1.35)
    d_hero = min(math.sqrt((px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2) for cx, cy, cz in HERO_CAM_3D)
    return min(d_walk, d_hero)


def ensure_textures():
    needed_life = ["steam_wisp.png", "steam_wisp_2.png"]
    if not all(os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed_life):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_textures.py")
        subprocess.run(["python3", script], check=True)


def key_frames(step=STEP):
    fr = list(range(1, L.FRAMES, step))
    if fr[-1] != L.FRAMES:
        fr.append(L.FRAMES)
    return fr


def bake_fcurves(id_, path, frames, cols):
    """Blender 5.2 LTS slotted action + channelbag bulk keyframe writer (zero drivers/sims)."""
    ad = id_.animation_data or id_.animation_data_create()
    if not ad.action:
        act = bpy.data.actions.new(f"{id_.name}_act")
        slot = act.slots.new(id_.id_type, id_.name)
        act.layers.new("Layer").strips.new(type="KEYFRAME")
        ad.action = act
        ad.action_slot = slot
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for idx, vals in cols:
        fc = bag.fcurves.new(path, index=idx)
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set("co", [x for f, v in zip(frames, vals) for x in (f, v)])
        fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))
        fc.update()


def set_smooth(obj):
    if obj.type != "MESH" or not obj.data:
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


# ==============================================================================
# 1. DELICATE ATMOSPHERIC BACKLIT DRIZZLE (ROUND 12: ULTRA-FINE 0.42-0.68MM!)
# ==============================================================================
def make_rain_needle_material(name, alpha_peak=0.14, emit_strength=0.035, tint=(0.91, 0.95, 1.00)):
    """Delicate atmospheric backlit rainfall drizzle shader (Round 12):
    - Ultra-fine 0.42-0.68mm tapered rain streaks catching soft neon & tungsten Fresnel/specular
      catchlights in dark gaps — ZERO harsh opaque white wire needles or film scratches!
    - Low alpha_peak (0.10-0.18) and minimal grazing emit_strength (0.02-0.06) blended smoothly
      with physically transmissive clear water + soft glossy specular sheen."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_tr = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")

    # Physically transmissive clear water droplet core
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (tint[0] * 0.90, tint[1] * 0.94, tint[2] * 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.90
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    # Subtle specular highlight catching neon signs, streetlamps & stall tungsten bulbs
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (tint[0], tint[1], tint[2], 1.0)
    glossy.inputs["Roughness"].default_value = 0.085

    # Soft forward-scattering backlit translucent water sheen
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (tint[0] * 0.88, tint[1] * 0.92, tint[2] * 0.98, 1.0)

    mix_pg = nt.nodes.new("ShaderNodeMixShader")
    mix_pg.inputs["Fac"].default_value = 0.52
    nt.links.new(bsdf.outputs["BSDF"], mix_pg.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_pg.inputs[2])

    mix_lit = nt.nodes.new("ShaderNodeMixShader")
    mix_lit.inputs["Fac"].default_value = 0.36
    nt.links.new(mix_pg.outputs["Shader"], mix_lit.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_lit.inputs[2])

    # Main UVMap: u = [0..1] across streak width, v = [0..1] along streak length
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Per-streak sparkle/opacity variation from second UV map "RainRand"
    uv_r = nt.nodes.new("ShaderNodeUVMap")
    uv_r.uv_map = "RainRand"
    sep_r = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_r.outputs["UV"], sep_r.inputs["Vector"])

    # Soft feathered cross-width falloff across the ultra-fine 0.42-0.68mm streak (zero hard wire edge!)
    u_sub = nt.nodes.new("ShaderNodeMath")
    u_sub.operation = "SUBTRACT"
    u_sub.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], u_sub.inputs[0])

    u_sq = nt.nodes.new("ShaderNodeMath")
    u_sq.operation = "MULTIPLY"
    nt.links.new(u_sub.outputs["Value"], u_sq.inputs[0])
    nt.links.new(u_sub.outputs["Value"], u_sq.inputs[1])

    u_mr = nt.nodes.new("ShaderNodeMapRange")
    u_mr.interpolation_type = "SMOOTHSTEP"
    u_mr.inputs["From Min"].default_value = 0.005
    u_mr.inputs["From Max"].default_value = 0.22
    u_mr.inputs["To Min"].default_value = 1.0
    u_mr.inputs["To Max"].default_value = 0.0
    u_mr.clamp = True
    nt.links.new(u_sq.outputs["Value"], u_mr.inputs["Value"])

    # Ramp along V: soft feathered drop-head (0.08..0.42), whisper-thin motion-blurred tail fading to 0 at 1.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = 0.00
    el[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = el.new(0.10)
    e1.color = (0.95, 0.95, 0.95, 1.0)
    e2 = el.new(0.42)
    e2.color = (0.58, 0.58, 0.58, 1.0)
    el[-1].position = 1.00
    el[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])

    # Whisper-soft Fresnel grazing backlight catchlight (emit_strength 0.02-0.06 ONLY, heavily modulated!)
    if emit_strength > 0.0:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        lw_mr = nt.nodes.new("ShaderNodeMapRange")
        lw_mr.inputs["From Min"].default_value = 0.0
        lw_mr.inputs["From Max"].default_value = 1.0
        lw_mr.inputs["To Min"].default_value = 0.14
        lw_mr.inputs["To Max"].default_value = 0.82
        lw_mr.clamp = True
        nt.links.new(lw.outputs["Facing"], lw_mr.inputs["Value"])

        rr_pow = nt.nodes.new("ShaderNodeMath")
        rr_pow.operation = "POWER"
        rr_pow.inputs[1].default_value = 1.65
        nt.links.new(sep_r.outputs["X"], rr_pow.inputs[0])

        fr_mul = nt.nodes.new("ShaderNodeMath")
        fr_mul.operation = "MULTIPLY"
        nt.links.new(lw_mr.outputs["Result"], fr_mul.inputs[0])
        nt.links.new(rr_pow.outputs["Value"], fr_mul.inputs[1])

        em_str = nt.nodes.new("ShaderNodeMath")
        em_str.operation = "MULTIPLY"
        em_str.inputs[1].default_value = emit_strength
        nt.links.new(fr_mul.outputs["Value"], em_str.inputs[0])

        em_catch = nt.nodes.new("ShaderNodeEmission")
        em_catch.inputs["Color"].default_value = (*tint, 1.0)
        nt.links.new(em_str.outputs["Value"], em_catch.inputs["Strength"])

        add_catch = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(mix_lit.outputs["Shader"], add_catch.inputs[0])
        nt.links.new(em_catch.outputs["Emission"], add_catch.inputs[1])
        lit_out = add_catch.outputs["Shader"]
    else:
        lit_out = mix_lit.outputs["Shader"]

    oi = nt.nodes.new("ShaderNodeObjectInfo")

    mul_uv = nt.nodes.new("ShaderNodeMath")
    mul_uv.operation = "MULTIPLY"
    nt.links.new(ramp.outputs["Color"], mul_uv.inputs[0])
    nt.links.new(u_mr.outputs["Result"], mul_uv.inputs[1])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    mul1.inputs[1].default_value = alpha_peak
    nt.links.new(mul_uv.outputs["Value"], mul1.inputs[0])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.use_clamp = True
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
    nt.links.new(oi.outputs["Alpha"], mul2.inputs[1])

    jitter = nt.nodes.new("ShaderNodeMath")
    jitter.operation = "MULTIPLY"
    jitter.use_clamp = True
    nt.links.new(mul2.outputs["Value"], jitter.inputs[0])
    nt.links.new(sep_r.outputs["X"], jitter.inputs[1])
    nt.links.new(jitter.outputs[0], mix_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_tr.inputs[1])
    nt.links.new(lit_out, mix_tr.inputs[2])
    nt.links.new(mix_tr.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_rain_needle_batch_mesh(name, count, bounds, width_range, len_range, wind_axis, seed,
                                  exclude_cam_r=1.15, exclude_taxi_zone=False):
    """Creates a lightweight bmesh of fine 0.8-1.4mm thin tapered crossed-ribbon rain streaks (Round 11):
    - Crisp 0.8-1.4mm tapered droplet needles tilted ~5 deg in wind (visible in all 5 shots: 01/03/04/05/06!)
    - 2-segment tapered teardrop profile (pinched tip, drop belly at v=0.22, feather-thin tail)
    - Uses 3D camera eye-clearance (`min_cam_path_dist_3d`) so overhead rain in Shot 03 is NEVER carved out!
    - Strictly clear of apartment interior (y < 1.25) and low foreground red taxi bodywork corridors."""
    rng = random.Random(seed)
    x0, x1, y0, y1, z0, z1 = bounds
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rand_layer = bm.loops.layers.uv.new("RainRand")

    base_axis = Vector(wind_axis).normalized()
    placed = 0
    attempts = 0
    max_attempts = count * 8
    while placed < count and attempts < max_attempts:
        attempts += 1
        cx = rng.uniform(x0, x1)
        cy = rng.uniform(y0, y1)
        cz = rng.uniform(z0, z1)

        # Keep strictly outside apartment doorway interior (y >= 1.25) & 3D clear of camera eye positions!
        if cy < 1.25:
            continue
        if exclude_cam_r > 0.0 and min_cam_path_dist_3d(cx, cy, cz) < exclude_cam_r:
            continue
        # Keep low foreground rain strictly clear of BOTH LD 7281 & KF 3627 red taxi bodywork corridors!
        if exclude_taxi_zone and cz < 2.20:
            if (-1.0 <= cx <= 9.6) and (4.4 <= cy <= 7.5):
                continue
            if (-0.9 <= cx <= 4.1) and (7.3 <= cy <= 9.7):
                continue

        half_w = rng.uniform(width_range[0], width_range[1]) * 0.5
        length = rng.uniform(len_range[0], len_range[1])
        # Subtle +-1.2 deg per-drop wind-gust jitter around the 5 deg wind axis
        jx = rng.uniform(-0.020, 0.020)
        jy = rng.uniform(-0.014, 0.014)
        axis = (base_axis + Vector((jx, jy, 0.0))).normalized()
        yaw = rng.uniform(0.0, math.pi * 0.5)
        ref_vec = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        u1 = (ref_vec - axis * ref_vec.dot(axis)).normalized()
        u2 = axis.cross(u1).normalized()

        bot = Vector((cx, cy, cz)) - axis * (length * 0.5)
        mid = bot + axis * (length * 0.24)
        top = Vector((cx, cy, cz)) + axis * (length * 0.5)

        # Natural per-streak brightness/opacity variation (whisper-soft drizzle + occasional delicate glints!)
        opacity = (rng.uniform(0.30, 1.0)) ** 1.40
        for uvec in (u1, u2):
            vb0 = bm.verts.new(bot - uvec * (half_w * 0.48))
            vb1 = bm.verts.new(bot + uvec * (half_w * 0.48))
            vm0 = bm.verts.new(mid - uvec * (half_w * 1.00))
            vm1 = bm.verts.new(mid + uvec * (half_w * 1.00))
            vt0 = bm.verts.new(top - uvec * (half_w * 0.24))
            vt1 = bm.verts.new(top + uvec * (half_w * 0.24))
            f1 = bm.faces.new((vb0, vb1, vm1, vm0))
            for lp, uv in zip(f1.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 0.24), (0.0, 0.24))):
                lp[uv_layer].uv = uv
                lp[rand_layer].uv = (opacity, 0.0)
            f2 = bm.faces.new((vm0, vm1, vt1, vt0))
            for lp, uv in zip(f2.loops, ((0.0, 0.24), (1.0, 0.24), (1.0, 1.0), (0.0, 1.0))):
                lp[uv_layer].uv = uv
                lp[rand_layer].uv = (opacity, 0.0)
        placed += 1

    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


def build_kowloon_falling_rain(col):
    """Builds 5 delicate backlit atmospheric drizzle clusters (Round 12):
      - Ultra-fine 0.42-0.68mm tapered streaks tilted 5.0 deg in wind (cut ribbon count by ~63%!)
      - Low alpha_peak (0.10-0.17) + whisper-soft emit_strength (0.022-0.052) relying on Fresnel/glossy
        catchlights in dark gaps — ZERO harsh opaque white wire needles crossing signs or facades!
      - Slashes LIFE.blend from 14.17MB -> <= 8.0MB Zstd while preserving atmospheric drizzle."""
    mat_sky = make_rain_needle_material(
        f"{AREA}_rain_sky_mat", alpha_peak=0.17, emit_strength=0.052, tint=(0.88, 0.93, 1.00)
    )
    mat_neon = make_rain_needle_material(
        f"{AREA}_rain_neon_mat", alpha_peak=0.15, emit_strength=0.042, tint=(0.91, 0.95, 1.00)
    )
    mat_mid = make_rain_needle_material(
        f"{AREA}_rain_mid_mat", alpha_peak=0.13, emit_strength=0.034, tint=(0.92, 0.95, 1.00)
    )
    mat_near = make_rain_needle_material(
        f"{AREA}_rain_near_mat", alpha_peak=0.10, emit_strength=0.022, tint=(0.94, 0.96, 0.99)
    )

    r_frames = key_frames(step=2)
    tilt_rad = math.radians(5.0)
    # 5.0 deg diagonal wind vector (85% X, 52% Y -> visible ~4.3 deg slant in Shots 01/03/04 & ~2.6 deg in Shots 05/06!)
    sin_t = math.sin(tilt_rad)
    cos_t = math.cos(tilt_rad)
    wind_axis = (-sin_t * 0.85, +sin_t * 0.52, cos_t)

    clusters = [
        # (tag, bounds, count_per_layer, width_range_m, len_range_m, fall_d_m, period_s, mat, cam_clear_r, excl_taxi)
        ("sky_canyon_near", (-4.5, +5.5,  4.2, 13.5, 2.8, 13.5), 580, (0.00046, 0.00068), (0.24, 0.38), 4.6, 1.48, mat_sky,  1.15, False),
        ("sky_canyon_high", (-5.5, +6.5,  8.8, 22.0, 9.0, 23.5), 500, (0.00048, 0.00068), (0.26, 0.42), 5.2, 1.54, mat_sky,  1.15, False),
        ("doorway_curtain", (-5.8, +6.8,  1.35, 9.2, 1.0,  7.0), 520, (0.00042, 0.00060), (0.20, 0.32), 3.4, 1.38, mat_near, 1.15, True),
        ("neon_curtain",    (-7.2, +9.5,  4.2, 18.2, 1.0, 12.2), 560, (0.00044, 0.00064), (0.22, 0.36), 4.0, 1.44, mat_neon, 1.15, True),
        ("corridor_rain",   (-3.2, +21.5, 1.50, 13.8, 1.0, 10.2), 600, (0.00042, 0.00064), (0.22, 0.34), 3.8, 1.42, mat_mid,  1.15, True),
    ]

    layer_offsets = ((0.0, 0.0), (+0.16, -0.13), (-0.15, +0.14))
    for tag, bounds, cnt, w_rng, l_rng, fall_d, per, mat, cam_r, excl_taxi in clusters:
        # Share ONE rain batch mesh datablock across all 3 cycling phase layers (offset slightly in XY,
        # extra 0.24m camera clearance baked in) -> 3x smaller .blend size with identical visual drizzle!
        me = _build_rain_needle_batch_mesh(
            f"{AREA}_rain_{tag}", cnt, bounds, w_rng, l_rng, wind_axis,
            seed=det_seed(f"rain_r12_{tag}"),
            exclude_cam_r=cam_r + 0.24, exclude_taxi_zone=excl_taxi
        )
        me.materials.append(mat)
        for layer_i in range(3):
            phase = layer_i / 3.0
            ox_l, oy_l = layer_offsets[layer_i]
            nm = f"{AREA}_rain_{tag}_{layer_i}"
            o = bpy.data.objects.new(nm, me)
            o.visible_shadow = False
            o.visible_diffuse = False
            o.color = (1.0, 1.0, 1.0, 1.0)
            col.objects.link(o)

            xs, ys, zs, alphas = [], [], [], []
            for f in r_frames:
                t = (f - 1) / L.FPS
                u = ((t / per) + phase) % 1.0
                # Fall smoothly downward strictly along -wind_axis so motion blur aligns 100% with streak!
                disp = (u - 0.5) * fall_d
                xs.append(-wind_axis[0] * disp + ox_l)
                ys.append(-wind_axis[1] * disp + oy_l)
                zs.append(-wind_axis[2] * disp)

                # Motion-blur-safe wrap fade: strictly 0.0 around wrap seam (u < 0.10 or u > 0.90)
                if u < 0.10 or u > 0.90:
                    al = 0.0
                elif u < 0.24:
                    al = (u - 0.10) / 0.14
                elif u > 0.76:
                    al = (0.90 - u) / 0.14
                else:
                    al = 1.0
                alphas.append(al)

            bake_fcurves(o, "location", r_frames, [(0, xs), (1, ys), (2, zs)])
            bake_fcurves(o, "color", r_frames, [(3, alphas)])


# ==============================================================================
# 2. LUSH, IRREGULAR, CREAM-WHITE BILLOWING VOLUMETRIC HAWKER STEAM (ROUND 12!)
# ==============================================================================
def make_volumetric_steam_material(name, peak_density=9.2, noise_scale=1.55,
                                   rise_speed=0.48, frames=None):
    """Lush, irregular, pure cream-white backlit volumetric culinary steam (Round 12):
    - Cooler pure cream-white scatter albedo (0.96, 0.96, 0.985) blending to crisp cool-white outer
      wisps (0.94, 0.97, 1.00) so under 2700K tungsten stall bulbs multi-scattering renders as
      lush translucent CREAM-WHITE billowing clouds (NEVER concentrated orange fog!).
    - Anisotropy=0.24 (gentle forward + rich isotropic side/backscatter) makes Stall #1 steam glow
      lushly cream-white toward Shots 01 & 04 AND Stall #2 steam billow richly in Shots 05 & 06!
    - Multi-scale turbulent density carving (macro swirl Detail=4.4, Distortion=1.65 + fine wisps
      Detail=3.8, Distortion=1.15, carved 0.39..0.70, power 1.38) -> authentic cauliflower curls & wispy edges!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.96, 0.96, 0.985, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.24
    vol.inputs["Emission Strength"].default_value = 0.0  # ZERO self-emission! Pure multi-scatter optical glow!

    # Object coordinates: [-1..+1] inside our sculpted billowing plume envelope
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Fast rich rising multi-scale 3D billowing curl noise
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "SteamMap"
    mp.inputs["Scale"].default_value = (1.16, 1.16, 0.80)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns_big = nt.nodes.new("ShaderNodeTexNoise")
    ns_big.inputs["Scale"].default_value = noise_scale * 1.18
    ns_big.inputs["Detail"].default_value = 4.4
    ns_big.inputs["Roughness"].default_value = 0.60
    ns_big.inputs["Distortion"].default_value = 1.65
    nt.links.new(mp.outputs["Vector"], ns_big.inputs["Vector"])

    ns_fine = nt.nodes.new("ShaderNodeTexNoise")
    ns_fine.inputs["Scale"].default_value = noise_scale * 2.60
    ns_fine.inputs["Detail"].default_value = 3.8
    ns_fine.inputs["Roughness"].default_value = 0.64
    ns_fine.inputs["Distortion"].default_value = 1.15
    nt.links.new(mp.outputs["Vector"], ns_fine.inputs["Vector"])

    mix_n = nt.nodes.new("ShaderNodeMath")
    mix_n.operation = "MULTIPLY_ADD"
    mix_n.inputs[1].default_value = 0.62
    nt.links.new(ns_big.outputs["Fac"], mix_n.inputs[0])

    mul_f = nt.nodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    mul_f.inputs[1].default_value = 0.38
    nt.links.new(ns_fine.outputs["Fac"], mul_f.inputs[0])
    nt.links.new(mul_f.outputs["Value"], mix_n.inputs[2])

    # Perturbed radial envelope so outer cloud silhouette breaks into irregular swirling wisps (ZERO smooth blobs!)
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    rad_pert = nt.nodes.new("ShaderNodeMath")
    rad_pert.operation = "MULTIPLY_ADD"
    rad_pert.inputs[1].default_value = -0.22
    nt.links.new(ns_big.outputs["Fac"], rad_pert.inputs[0])
    nt.links.new(vlen.outputs["Value"], rad_pert.inputs[2])

    rad_mr = nt.nodes.new("ShaderNodeMapRange")
    rad_mr.interpolation_type = "SMOOTHSTEP"
    rad_mr.inputs["From Min"].default_value = 0.16
    rad_mr.inputs["From Max"].default_value = 0.88
    rad_mr.inputs["To Min"].default_value = 1.0
    rad_mr.inputs["To Max"].default_value = 0.0
    rad_mr.clamp = True
    nt.links.new(rad_pert.outputs["Value"], rad_mr.inputs["Value"])

    # Buoyant vertical plume envelope: rises immediately off steaming pots, broad rolling wispy crown
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    z_bot = nt.nodes.new("ShaderNodeMapRange")
    z_bot.interpolation_type = "SMOOTHSTEP"
    z_bot.inputs["From Min"].default_value = -0.98
    z_bot.inputs["From Max"].default_value = -0.60
    z_bot.inputs["To Min"].default_value = 0.0
    z_bot.inputs["To Max"].default_value = 1.0
    z_bot.clamp = True
    nt.links.new(sep.outputs["Z"], z_bot.inputs["Value"])

    z_top = nt.nodes.new("ShaderNodeMapRange")
    z_top.interpolation_type = "SMOOTHSTEP"
    z_top.inputs["From Min"].default_value = 0.22
    z_top.inputs["From Max"].default_value = 0.96
    z_top.inputs["To Min"].default_value = 1.0
    z_top.inputs["To Max"].default_value = 0.0
    z_top.clamp = True
    nt.links.new(sep.outputs["Z"], z_top.inputs["Value"])

    z_env = nt.nodes.new("ShaderNodeMath")
    z_env.operation = "MULTIPLY"
    nt.links.new(z_bot.outputs["Result"], z_env.inputs[0])
    nt.links.new(z_top.outputs["Result"], z_env.inputs[1])

    shape_env = nt.nodes.new("ShaderNodeMath")
    shape_env.operation = "MULTIPLY"
    nt.links.new(rad_mr.outputs["Result"], shape_env.inputs[0])
    nt.links.new(z_env.outputs["Value"], shape_env.inputs[1])

    # Cooler pure cream-white scatter albedo (0.96, 0.96, 0.985) blending to crisp cool outer wisps
    # so warm 2700K tungsten bulbs backlight it into lush CREAM-WHITE billowing clouds (NOT orange fog!)
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (0.94, 0.97, 1.00, 1.0)
    col_mix.inputs[7].default_value = (0.96, 0.96, 0.985, 1.0)
    nt.links.new(rad_mr.outputs["Result"], col_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs[2], vol.inputs["Color"])

    # Irregular multi-scale turbulent density carving (0.39..0.70, power 1.38) -> wispy cauliflower clouds!
    n_mr = nt.nodes.new("ShaderNodeMapRange")
    n_mr.interpolation_type = "SMOOTHSTEP"
    n_mr.inputs["From Min"].default_value = 0.39
    n_mr.inputs["From Max"].default_value = 0.70
    n_mr.inputs["To Min"].default_value = 0.0
    n_mr.inputs["To Max"].default_value = 1.0
    n_mr.clamp = True
    nt.links.new(mix_n.outputs["Value"], n_mr.inputs["Value"])

    n_pow = nt.nodes.new("ShaderNodeMath")
    n_pow.operation = "POWER"
    n_pow.inputs[1].default_value = 1.38
    nt.links.new(n_mr.outputs["Result"], n_pow.inputs[0])

    # Combine radial/vertical envelope * turbulent billowing noise -> Density [0..peak_density]
    cloud_norm = nt.nodes.new("ShaderNodeMath")
    cloud_norm.operation = "MULTIPLY"
    nt.links.new(shape_env.outputs["Value"], cloud_norm.inputs[0])
    nt.links.new(n_pow.outputs["Value"], cloud_norm.inputs[1])

    dens_mul = nt.nodes.new("ShaderNodeMath")
    dens_mul.operation = "MULTIPLY"
    dens_mul.inputs[1].default_value = peak_density
    nt.links.new(cloud_norm.outputs["Value"], dens_mul.inputs[0])
    nt.links.new(dens_mul.outputs["Value"], vol.inputs["Density"])

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Animate rising steam noise gently via pure Blender 5.2 slotted keyframes on node_tree
    if frames:
        z_offs = [-rise_speed * ((f - 1) / L.FPS) for f in frames]
        x_offs = [0.14 * math.sin(0.38 * ((f - 1) / L.FPS)) for f in frames]
        bake_fcurves(nt, 'nodes["SteamMap"].inputs[1].default_value', frames, [(0, x_offs), (2, z_offs)])

    return mat


def _make_displaced_cloud_envelope(name, col, center, radii, mat, frames, seed=101, curl_x=0.0):
    """Creates a sculpted, irregular swirling vertical plume envelope scaled to `radii`
    (keeping Object coords in [-1..+1] for clean radial falloff) with buoyant sway animation."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    for v in bm.verts:
        x, y, z = v.co
        # Natural billowing cloud taper: broad rolling head rising off boiling pots + gentle curl
        u_up = 0.5 * (z + 1.0)
        taper = 0.82 + 0.26 * (u_up ** 0.82)
        swirl_dx = curl_x * (u_up ** 1.35) + 0.08 * math.sin(2.5 * z + p1)
        swirl_dy = 0.06 * math.cos(2.3 * z + p2)
        lobe = 1.0 + 0.11 * math.sin(2.4 * x + p1) * math.cos(2.2 * y + p2) + 0.08 * math.sin(3.1 * z + p3)
        v.co = Vector((x * taper * lobe + swirl_dx, y * taper * lobe + swirl_dy, z * lobe))
        if v.co.length < 0.94:
            v.co = v.co.normalized() * 0.94
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)

    o = bpy.data.objects.new(name, me)
    o.location = center
    o.scale = radii
    o.visible_shadow = False  # lets warm bare hanging bulbs illuminate fishballs, menu & patrons cleanly!
    set_smooth(o)
    col.objects.link(o)

    cx, cy, cz = center
    rx, ry, rz = radii
    xs, ys, zs, sxs, szs = [], [], [], [], []
    for f in frames:
        t = (f - 1) / L.FPS
        xs.append(cx + 0.04 * math.sin(0.55 * t + p1))
        ys.append(cy + 0.03 * math.cos(0.42 * t + p2))
        zs.append(cz + 0.03 * math.sin(0.65 * t + p3))
        sxs.append(rx * (1.0 + 0.035 * math.sin(0.48 * t + p2)))
        szs.append(rz * (1.0 + 0.045 * math.cos(0.60 * t + p1)))
    bake_fcurves(o, "location", frames, [(0, xs), (1, ys), (2, zs)])
    bake_fcurves(o, "scale", frames, [(0, sxs), (2, szs)])
    return o


def build_hawker_volumetric_steam(col, frames):
    """Lush, irregular, pure cream-white backlit volumetric stall steam (Round 12 — User Crop!):
    - Shared 5-tier volumetric shader set (Anisotropy=0.24, pure cream-white scatter (0.96,0.96,0.985),
      multi-scale turbulent wisps) renders as billowing translucent cream-white clouds under 2700K bulbs!
    - Stall #1 (Shots 01 & 04): 6 boosted lush billowing plumes rising prominently off the pots & curling
      clearly under the bare tungsten bulbs & green-white awning right above/between the customers!
    - Stall #2 (Shots 05 & 06): 7 irregular multi-scale plumes strictly x >= 3.86 (zero menu clip!) with
      a soft rising cream-white veil curling naturally across the vendor's chest & lower chin!
    - Stall #3 (chestnut cart): 3 cream-white billowing plumes rising under the glowing '炒栗子' sign."""
    # 5 shared density-tier steam materials (varied noise scales & rise speeds for irregular turbulence!)
    m_core_hi = make_volumetric_steam_material(f"{AREA}_vol_steam_core_hi", peak_density=11.5, noise_scale=1.55, rise_speed=0.48, frames=frames)
    m_core_md = make_volumetric_steam_material(f"{AREA}_vol_steam_core_md", peak_density=9.2,  noise_scale=1.68, rise_speed=0.54, frames=frames)
    m_mid_swl = make_volumetric_steam_material(f"{AREA}_vol_steam_mid_swl", peak_density=7.6,  noise_scale=1.82, rise_speed=0.58, frames=frames)
    m_veil    = make_volumetric_steam_material(f"{AREA}_vol_steam_veil",    peak_density=5.4,  noise_scale=1.92, rise_speed=0.60, frames=frames)
    m_awning  = make_volumetric_steam_material(f"{AREA}_vol_steam_awning",  peak_density=6.4,  noise_scale=1.48, rise_speed=0.44, frames=frames)

    # Stall #1: cafe_corner_1 at (-4.15, 11.58), pots x=-4.63..-3.48, y=11.54; bulbs z~2.18; vendor at (-3.88, 12.16)
    # Boosted clearly for Shots 01 & 04 so lush cream-white billowing clouds read unmistakably under awning!
    fl1 = ground.z(-4.15, 11.58)
    plumes1 = [
        # (x, y, z_off, rx, ry, rz, mat, curl_x)
        (-4.62, 11.46, 1.56, 0.52, 0.42, 0.54, m_core_hi, -0.07),  # left curry vat -> clearly visible beside menu!
        (-4.10, 11.40, 1.58, 0.56, 0.44, 0.56, m_core_hi, -0.04),  # center hero fishball vat rising past shoulders!
        (-3.55, 11.44, 1.54, 0.50, 0.40, 0.52, m_core_hi, +0.05),  # right siu mai pot billowing up cleanly!
        (-4.26, 11.20, 1.94, 0.62, 0.44, 0.42, m_core_md, -0.06),  # lush high cream-white crown curling under bulbs!
        (-3.72, 11.28, 1.92, 0.56, 0.40, 0.40, m_awning,  +0.04),  # outward wispy drift beneath green-white awning!
        (-3.36, 11.52, 1.72, 0.46, 0.36, 0.48, m_mid_swl, +0.08),  # east steam curl framing Stall #1 right edge!
    ]
    for i, (px, py, pz, rx, ry, rz, mat, cx_curl) in enumerate(plumes1):
        _make_displaced_cloud_envelope(
            f"{AREA}_hawker1_steam_{i}", col,
            (px, py, fl1 + pz), (rx, ry, rz), mat, frames,
            seed=det_seed(f"steam_h1_{i}"), curl_x=cx_curl
        )

    # Stall #2: near_right_2 at (+4.78, 2.30), pots x=+4.08..+5.80, y=2.34; menu at x=3.49; vendor at (+4.78, 1.64)
    fl2 = ground.z(4.78, 2.30)
    plumes2 = [
        # (x, y, z_off, rx, ry, rz, mat, curl_x)
        (4.08, 2.38, 1.36, 0.46, 0.36, 0.46, m_core_hi, -0.03),  # front siu mai pot -> billowing toward Bulb 0!
        (4.52, 2.40, 1.44, 0.50, 0.38, 0.50, m_core_hi, -0.05),  # hero curry fishball vat -> lush cream-white curls!
        (4.74, 2.06, 1.38, 0.46, 0.34, 0.40, m_veil,    +0.02),  # irregular rising steam veil across vendor chest/chin!
        (4.86, 2.14, 1.66, 0.44, 0.32, 0.36, m_veil,    -0.03),  # wispy upper tendril softening vendor shoulders/neck!
        (5.18, 2.38, 1.44, 0.48, 0.38, 0.48, m_core_md, +0.05),  # rear siu mai pot billowing up under Bulb 2!
        (5.64, 2.34, 1.38, 0.42, 0.34, 0.42, m_mid_swl, +0.06),  # east fishball vat filling stall depth!
        (4.36, 2.58, 1.82, 0.54, 0.38, 0.36, m_awning,  -0.04),  # irregular wispy crown curling under bare bulbs!
    ]
    for i, (px, py, pz, rx, ry, rz, mat, cx_curl) in enumerate(plumes2):
        cx_safe = max(3.86, px)  # strictly clear of Stall #2 menu board at x=3.49!
        _make_displaced_cloud_envelope(
            f"{AREA}_hawker2_steam_{i}", col,
            (cx_safe, py, fl2 + pz), (rx, ry, rz), mat, frames,
            seed=det_seed(f"steam_h2_{i}"), curl_x=cx_curl
        )

    # Stall #3: chestnut cart at (+9.50, 1.90) — lush cream-white plumes under glowing '炒栗子' sign!
    fl3 = ground.z(9.50, 1.90)
    plumes3 = [
        (9.28, 1.94, 1.30, 0.42, 0.34, 0.42, m_core_md, -0.04),
        (9.66, 1.96, 1.38, 0.44, 0.34, 0.46, m_mid_swl, +0.04),
        (9.48, 2.04, 1.64, 0.42, 0.32, 0.36, m_awning,  +0.02),
    ]
    for i, (px, py, pz, rx, ry, rz, mat, cx_curl) in enumerate(plumes3):
        _make_displaced_cloud_envelope(
            f"{AREA}_hawker3_steam_{i}", col,
            (px, py, fl3 + pz), (rx, ry, rz), mat, frames,
            seed=det_seed(f"steam_h3_{i}"), curl_x=cx_curl
        )


def make_steam_card_material(name, tex_name, opacity=0.22, tint=(0.98, 0.94, 0.86), ambient_emit=0.03):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_tr = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")

    mix_sc = nt.nodes.new("ShaderNodeMixShader")
    mix_sc.inputs["Fac"].default_value = 0.48
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Roughness"].default_value = 0.95
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")

    add_em = nt.nodes.new("ShaderNodeAddShader")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*tint, 1.0)
    em.inputs["Strength"].default_value = ambient_emit

    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, tex_name), "sRGB")
    ti.extension = "CLIP"

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 1.0
    mix_c.inputs[7].default_value = (*tint, 1.0)
    nt.links.new(ti.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], diff.inputs["Color"])
    nt.links.new(mix_c.outputs[2], transl.inputs["Color"])

    oi = nt.nodes.new("ShaderNodeObjectInfo")
    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    mul1.inputs[1].default_value = opacity
    nt.links.new(ti.outputs["Alpha"], mul1.inputs[0])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.use_clamp = True
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
    nt.links.new(oi.outputs["Alpha"], mul2.inputs[1])

    nt.links.new(diff.outputs["BSDF"], mix_sc.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_sc.inputs[2])
    nt.links.new(mix_sc.outputs["Shader"], add_em.inputs[0])
    nt.links.new(em.outputs["Emission"], add_em.inputs[1])

    nt.links.new(mul2.outputs["Value"], mix_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_tr.inputs[1])
    nt.links.new(add_em.outputs["Shader"], mix_tr.inputs[2])
    nt.links.new(mix_tr.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_wisp_mesh(name, w=1.0, h=1.0, bend=0.20, crossed=True):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    angles = [0.0, math.radians(62.0)] if crossed else [0.0]
    nx, nz = 4, 4
    for ang in angles:
        ca, sa = math.cos(ang), math.sin(ang)
        grid = []
        for iz in range(nz + 1):
            v = iz / nz
            row = []
            for ix in range(nx + 1):
                u = ix / nx
                lx = (u - 0.5) * w
                lz = (v - 0.5) * h
                ly = bend * (math.sin((u - 0.5) * math.pi) * 0.6 + math.cos((v - 0.5) * math.pi) * 0.4 - 0.25)
                row.append(bm.verts.new((lx * ca - ly * sa, lx * sa + ly * ca, lz)))
            grid.append(row)
        for iz in range(nz):
            for ix in range(nx):
                f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
                uvs = [(ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return me


def build_rising_steam_cluster(col, frames, prefix, origin, z_rise, base_scale, end_scale,
                               period_s, count, mat_a, mat_b, drift_mul=1.0, tilt_x_deg=0.0):
    ox, oy, oz = origin
    rng = random.Random(zlib.crc32(str(prefix).encode("utf-8")) & 0xFFFFFFFF)
    wisp_me_a = make_wisp_mesh(f"{AREA}_{prefix}_meshA", w=1.0, h=1.15, bend=0.22, crossed=True)
    wisp_me_a.materials.append(mat_a)
    wisp_me_b = make_wisp_mesh(f"{AREA}_{prefix}_meshB", w=0.95, h=1.30, bend=0.26, crossed=True)
    wisp_me_b.materials.append(mat_b)

    for i in range(count):
        phase = i / count
        use_b = (i % 2 == 1)
        me = wisp_me_b if use_b else wisp_me_a
        o = bpy.data.objects.new(f"{AREA}_{prefix}_{i:02d}", me)
        o.visible_shadow = False
        o.color = (1.0, 1.0, 1.0, 0.0)
        col.objects.link(o)

        jx, jy = rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)
        yaw0 = rng.uniform(-0.6, 0.6)
        yaw_rate = rng.uniform(-0.10, 0.10)
        sway_ph = rng.uniform(0.0, 6.28)
        per = period_s * rng.uniform(0.92, 1.10)

        xs, ys, zs, rxs, rys, rzs, sxs, sys_, szs, alphas = [], [], [], [], [], [], [], [], [], []
        for f in frames:
            t = (f - 1) / L.FPS
            u = ((t / per) + phase) % 1.0
            vx, vy, _ = wind.gust(t, ox, oy)
            drift_x = vx * drift_mul * (u ** 1.35) * 1.35 + 0.16 * math.sin(1.4 * t + sway_ph) * u
            drift_y = vy * drift_mul * (u ** 1.35) * 1.05 + 0.10 * math.cos(1.1 * t + sway_ph) * u

            px = ox + jx * (1.0 - 0.5 * u) + drift_x
            py = oy + jy * (1.0 - 0.5 * u) + drift_y
            pz = oz + z_rise * (u ** 0.92)
            sc = base_scale + (end_scale - base_scale) * (u ** 0.85)

            if u < 0.08 or u > 0.92:
                al = 0.0
            elif u < 0.22:
                al = ((u - 0.08) / 0.14) ** 1.4
            elif u > 0.72:
                al = ((0.92 - u) / 0.20) ** 1.5
            else:
                al = 1.0

            xs.append(px); ys.append(py); zs.append(pz)
            rxs.append(math.radians(tilt_x_deg) + 0.05 * math.sin(0.8 * t + sway_ph))
            rys.append(0.05 * math.cos(0.7 * t + sway_ph))
            rzs.append(yaw0 + yaw_rate * t)
            sxs.append(sc); sys_.append(sc); szs.append(sc * (0.95 + 0.22 * u))
            alphas.append(al)

        bake_fcurves(o, "location", frames, [(0, xs), (1, ys), (2, zs)])
        bake_fcurves(o, "rotation_euler", frames, [(0, rxs), (1, rys), (2, rzs)])
        bake_fcurves(o, "scale", frames, [(0, sxs), (1, sys_), (2, szs)])
        bake_fcurves(o, "color", frames, [(3, alphas)])


def build_alley_haze_ribbons(col, frames, mat_warm, mat_jade):
    """Delicate drifting Kowloon alley mist catching warm ruby/amber & subtle jade neon."""
    wisp_me = make_wisp_mesh(f"{AREA}_alley_mist", w=1.0, h=1.0, bend=0.28, crossed=False)
    wisp_me.materials.append(mat_warm)
    specs = [
        (0.6, 21.5, 6.8,  3.8, 3.4, -10.0, -24.0, mat_warm, 0.0),
        (1.2, 24.5, 9.2,  4.4, 4.0,  16.0, -28.0, mat_jade, 1.1),
        (0.5, 28.0, 11.4, 5.0, 4.4,  -8.0, -32.0, mat_warm, 2.2),
        (1.0, 32.0, 13.6, 5.4, 4.8,  12.0, -35.0, mat_jade, 3.4),
    ]
    for idx, (bx, by, bz, sx, sz, yaw_d, pit_d, mat, ph) in enumerate(specs):
        o = bpy.data.objects.new(f"{AREA}_alley_haze_{idx:02d}", wisp_me)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
        o.visible_shadow = False
        o.color = (1.0, 1.0, 1.0, 0.80)
        col.objects.link(o)

        xs, ys, zs, rzs, alphas = [], [], [], [], []
        for f in frames:
            t = (f - 1) / L.FPS
            vx, vy, _ = wind.gust(t, bx, by)
            xs.append(bx + 0.55 * math.sin(0.11 * t + ph) + 0.16 * vx * math.sin(0.23 * t + ph))
            ys.append(by + 0.40 * math.cos(0.09 * t + ph))
            zs.append(bz + 0.45 * math.sin(0.13 * t + ph * 1.3))
            rzs.append(math.radians(yaw_d) + 0.08 * math.sin(0.15 * t + ph))
            alphas.append(0.70 + 0.24 * math.sin(0.19 * t + ph))

        o.rotation_euler = (math.radians(pit_d), 0.0, math.radians(yaw_d))
        o.scale = (sx, 1.0, sz)
        bake_fcurves(o, "location", frames, [(0, xs), (1, ys), (2, zs)])
        bake_fcurves(o, "rotation_euler", frames, [(2, rzs)])
        bake_fcurves(o, "color", frames, [(3, alphas)])


# ==============================================================================
# 3. THIN CRINKLED TRANSLUCENT RAIN-PONCHO MONG KOK CROWDS (ROUND 12 OVERHAUL!)
# ==============================================================================
def _make_wet_garment_material(name, base_hex, rough=0.42, coat=0.28, coat_rough=0.21,
                               transmission=0.0, transl_tint=None, transl_fac=0.09,
                               is_glossy_pvc=False, bump_strength=None, base_rgb=None):
    """Thin Translucent Crinkled Matte-Wet PVC/Nylon Rain-Poncho Shader (Round 12 — User Crop!):
    - Eliminates rubbery glossy cylinder highlights: Roughness 0.36-0.48, Coat Weight 0.24-0.34,
      Coat Roughness 0.18-0.26, Specular IOR Level 0.36!
    - Sharp high-frequency vertical crinkle ridge normal bump (stretched vertical creases + abs-ridge
      micro-crinkles feeding BOTH Normal & Coat Normal) breaks wet specular into authentic thin papery
      PVC/nylon crease glints matching the User's Shot 05 Atmosphere Crop!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bc = base_rgb if base_rgb is not None else hex_lin(base_hex)
    is_poncho_fabric = is_glossy_pvc or (transmission > 0.0)
    bsdf.inputs["IOR"].default_value = 1.45
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.36 if is_poncho_fabric else 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.40
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.0
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.10 if is_poncho_fabric else 0.24
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.62

    # Strongly stretched vertical drapery folds + sharp high-frequency PVC/nylon crinkle ridges!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_fold = nt.nodes.new("ShaderNodeMapping")
    mp_fold.inputs["Rotation"].default_value = (0.0, math.radians(8.0), math.radians(6.0))
    mp_fold.inputs["Scale"].default_value = (3.40, 3.40, 0.36)
    nt.links.new(tc.outputs["Object"], mp_fold.inputs["Vector"])

    ns_fold = nt.nodes.new("ShaderNodeTexNoise")
    ns_fold.inputs["Scale"].default_value = 6.8 if is_poncho_fabric else 8.4
    ns_fold.inputs["Detail"].default_value = 5.0
    ns_fold.inputs["Roughness"].default_value = 0.58
    ns_fold.inputs["Distortion"].default_value = 0.85
    nt.links.new(mp_fold.outputs["Vector"], ns_fold.inputs["Vector"])

    # High-frequency sharp vertical crinkle ridges: abs(noise - 0.5) creates crisp thin PVC/nylon crease peaks!
    ns_crease = nt.nodes.new("ShaderNodeTexNoise")
    ns_crease.inputs["Scale"].default_value = 26.0 if is_poncho_fabric else 32.0
    ns_crease.inputs["Detail"].default_value = 5.0
    ns_crease.inputs["Roughness"].default_value = 0.64
    ns_crease.inputs["Distortion"].default_value = 0.90
    nt.links.new(mp_fold.outputs["Vector"], ns_crease.inputs["Vector"])

    cr_sub = nt.nodes.new("ShaderNodeMath")
    cr_sub.operation = "SUBTRACT"
    cr_sub.inputs[1].default_value = 0.5
    nt.links.new(ns_crease.outputs["Fac"], cr_sub.inputs[0])

    cr_abs = nt.nodes.new("ShaderNodeMath")
    cr_abs.operation = "ABSOLUTE"
    nt.links.new(cr_sub.outputs["Value"], cr_abs.inputs[0])

    cr_sharp = nt.nodes.new("ShaderNodeMapRange")
    cr_sharp.inputs["From Min"].default_value = 0.0
    cr_sharp.inputs["From Max"].default_value = 0.28
    cr_sharp.inputs["To Min"].default_value = 1.0
    cr_sharp.inputs["To Max"].default_value = 0.0
    cr_sharp.clamp = True
    nt.links.new(cr_abs.outputs["Value"], cr_sharp.inputs["Value"])

    ns_weave = nt.nodes.new("ShaderNodeTexNoise")
    ns_weave.inputs["Scale"].default_value = 92.0
    ns_weave.inputs["Detail"].default_value = 4.5
    ns_weave.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], ns_weave.inputs["Vector"])

    # Soft fold-trough tonal depth (rich photographic cloth shading, zero flat plastic)
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    dark_k = 0.62
    bright_k = 1.24
    c_mix.inputs[6].default_value = (bc[0] * dark_k, bc[1] * dark_k, bc[2] * dark_k, 1.0)
    c_mix.inputs[7].default_value = (min(1.0, bc[0] * bright_k), min(1.0, bc[1] * bright_k), min(1.0, bc[2] * bright_k), 1.0)
    nt.links.new(ns_fold.outputs["Fac"], c_mix.inputs["Factor"])
    nt.links.new(c_mix.outputs[2], bsdf.inputs["Base Color"])

    # Matte-wet crinkled rain-poncho Roughness strictly 0.36..0.48 on ponchos (0.42..0.68 on parkas)
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.inputs["From Min"].default_value = 0.22
    r_mr.inputs["From Max"].default_value = 0.78
    if is_poncho_fabric:
        r_mr.inputs["To Min"].default_value = max(0.36, rough - 0.04)
        r_mr.inputs["To Max"].default_value = min(0.48, rough + 0.05)
    else:
        r_mr.inputs["To Min"].default_value = max(0.38, rough - 0.05)
        r_mr.inputs["To Max"].default_value = min(0.68, rough + 0.07)
    r_mr.clamp = True
    nt.links.new(ns_fold.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Thin damp rain-sheen Coat Weight strictly 0.24..0.34 (NEVER lacquered rubber!)
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep_z.inputs["Vector"])
        z_wet = nt.nodes.new("ShaderNodeMapRange")
        z_wet.inputs["From Min"].default_value = -0.42
        z_wet.inputs["From Max"].default_value = 0.46
        z_wet.inputs["To Min"].default_value = max(0.18, coat * 0.80)
        z_wet.inputs["To Max"].default_value = min(0.34, coat * 1.12)
        z_wet.clamp = True
        nt.links.new(sep_z.outputs["Z"], z_wet.inputs["Value"])

        cw_mod = nt.nodes.new("ShaderNodeMapRange")
        cw_mod.inputs["From Min"].default_value = 0.0
        cw_mod.inputs["From Max"].default_value = 1.0
        cw_mod.inputs["To Min"].default_value = 0.78
        cw_mod.inputs["To Max"].default_value = 1.12
        cw_mod.clamp = True
        nt.links.new(cr_sharp.outputs["Result"], cw_mod.inputs["Value"])

        cw_mul = nt.nodes.new("ShaderNodeMath")
        cw_mul.operation = "MULTIPLY"
        cw_mul.use_clamp = True
        nt.links.new(z_wet.outputs["Result"], cw_mul.inputs[0])
        nt.links.new(cw_mod.outputs["Result"], cw_mul.inputs[1])
        nt.links.new(cw_mul.outputs["Value"], bsdf.inputs["Coat Weight"])

    if "Coat Roughness" in bsdf.inputs:
        cr_mr = nt.nodes.new("ShaderNodeMapRange")
        cr_mr.inputs["From Min"].default_value = 0.20
        cr_mr.inputs["From Max"].default_value = 0.80
        cr_mr.inputs["To Min"].default_value = max(0.18, coat_rough - 0.025)
        cr_mr.inputs["To Max"].default_value = min(0.26, coat_rough + 0.030)
        cr_mr.clamp = True
        nt.links.new(ns_crease.outputs["Fac"], cr_mr.inputs["Value"])
        nt.links.new(cr_mr.outputs["Result"], bsdf.inputs["Coat Roughness"])

    # Combine stretched vertical drape fold + SHARP high-frequency crinkle ridges + fine micro-grain
    comb_h = nt.nodes.new("ShaderNodeMath")
    comb_h.operation = "MULTIPLY_ADD"
    comb_h.inputs[1].default_value = 0.42
    nt.links.new(ns_fold.outputs["Fac"], comb_h.inputs[0])

    mul_g = nt.nodes.new("ShaderNodeMath")
    mul_g.operation = "MULTIPLY"
    mul_g.inputs[1].default_value = 0.46
    nt.links.new(cr_sharp.outputs["Result"], mul_g.inputs[0])
    nt.links.new(mul_g.outputs["Value"], comb_h.inputs[2])

    comb_w = nt.nodes.new("ShaderNodeMath")
    comb_w.operation = "MULTIPLY_ADD"
    comb_w.inputs[1].default_value = 0.12
    nt.links.new(ns_weave.outputs["Fac"], comb_w.inputs[0])
    nt.links.new(comb_h.outputs["Value"], comb_w.inputs[2])

    bmp = nt.nodes.new("ShaderNodeBump")
    b_str = bump_strength if bump_strength is not None else (0.56 if is_poncho_fabric else 0.46)
    bmp.inputs["Strength"].default_value = b_str
    bmp.inputs["Distance"].default_value = 0.0085
    nt.links.new(comb_w.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Coat Normal"])

    # Soft translucent matte-wet poncho backlight + subtle sheer depth over inner garment
    base_sh = bsdf.outputs["BSDF"]
    if transl_tint is not None and transl_fac > 0.0:
        mix_tl = nt.nodes.new("ShaderNodeMixShader")
        mix_tl.inputs["Fac"].default_value = transl_fac
        transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        transl.inputs["Color"].default_value = (*transl_tint, 1.0)
        nt.links.new(base_sh, mix_tl.inputs[1])
        nt.links.new(transl.outputs["BSDF"], mix_tl.inputs[2])
        base_sh = mix_tl.outputs["Shader"]

    if transmission > 0.0:
        mix_pvc = nt.nodes.new("ShaderNodeMixShader")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.32
        rmp_f = nt.nodes.new("ShaderNodeMapRange")
        rmp_f.inputs["From Min"].default_value = 0.0
        rmp_f.inputs["From Max"].default_value = 1.0
        rmp_f.inputs["To Min"].default_value = max(0.56, 0.96 - transmission)
        rmp_f.inputs["To Max"].default_value = 0.96
        rmp_f.clamp = True
        nt.links.new(lw.outputs["Facing"], rmp_f.inputs["Value"])

        tr_pvc = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr_pvc.inputs["Color"].default_value = (min(1.0, bc[0] * 1.4 + 0.25), min(1.0, bc[1] * 1.4 + 0.26), min(1.0, bc[2] * 1.4 + 0.28), 1.0)
        nt.links.new(rmp_f.outputs["Result"], mix_pvc.inputs["Fac"])
        nt.links.new(tr_pvc.outputs["BSDF"], mix_pvc.inputs[1])
        nt.links.new(base_sh, mix_pvc.inputs[2])
        nt.links.new(mix_pvc.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(base_sh, out.inputs["Surface"])

    return mat


def _make_matte_nylon_material(name, base_hex, rough=0.78, coat=0.14):
    """Textured woven Cordura/canvas nylon shader (Round 7): visible woven roughness variation,
    irregular rain-dampened nylon highlights, and crisp fabric weave micro-bump."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bc = hex_lin(base_hex)
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.30
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.55

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Medium irregular dampness & wear patches (breaks up flat matte black into organic lived-in nylon/canvas)
    ns_patch = nt.nodes.new("ShaderNodeTexNoise")
    ns_patch.inputs["Scale"].default_value = 11.0
    ns_patch.inputs["Detail"].default_value = 6.0
    ns_patch.inputs["Roughness"].default_value = 0.62
    ns_patch.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], ns_patch.inputs["Vector"])

    # Fine woven Cordura/canvas grain
    ns_weave = nt.nodes.new("ShaderNodeTexNoise")
    ns_weave.inputs["Scale"].default_value = 110.0
    ns_weave.inputs["Detail"].default_value = 5.0
    ns_weave.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["Object"], ns_weave.inputs["Vector"])

    # Subtle tonal variation across damp/dry weave
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.inputs[6].default_value = (bc[0] * 0.78, bc[1] * 0.78, bc[2] * 0.80, 1.0)
    col_mix.inputs[7].default_value = (min(1.0, bc[0] * 1.25), min(1.0, bc[1] * 1.25), min(1.0, bc[2] * 1.25), 1.0)
    nt.links.new(ns_patch.outputs["Fac"], col_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    # Irregular woven roughness (0.56..0.86) + damp rain sheen patches on Coat Weight
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.inputs["From Min"].default_value = 0.28
    r_mr.inputs["From Max"].default_value = 0.76
    r_mr.inputs["To Min"].default_value = max(0.46, rough - 0.18)
    r_mr.inputs["To Max"].default_value = min(0.90, rough + 0.08)
    r_mr.clamp = True
    nt.links.new(ns_patch.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        c_mr = nt.nodes.new("ShaderNodeMapRange")
        c_mr.inputs["From Min"].default_value = 0.36
        c_mr.inputs["From Max"].default_value = 0.78
        c_mr.inputs["To Min"].default_value = max(0.02, coat * 0.35)
        c_mr.inputs["To Max"].default_value = min(0.45, coat + 0.18)
        c_mr.clamp = True
        nt.links.new(ns_patch.outputs["Fac"], c_mr.inputs["Value"])
        nt.links.new(c_mr.outputs["Result"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    comb = nt.nodes.new("ShaderNodeMath")
    comb.operation = "MULTIPLY_ADD"
    comb.inputs[1].default_value = 0.40
    nt.links.new(ns_patch.outputs["Fac"], comb.inputs[0])
    mul_w = nt.nodes.new("ShaderNodeMath")
    mul_w.operation = "MULTIPLY"
    mul_w.inputs[1].default_value = 0.60
    nt.links.new(ns_weave.outputs["Fac"], mul_w.inputs[0])
    nt.links.new(mul_w.outputs["Value"], comb.inputs[2])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.36
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(comb.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_vendor_skin_material(name):
    """Organic matte-satin East Asian skin shader (Round 12 — KILLS PLASTIC DOLL SHEEN!):
    - Matte-satin skin (Roughness 0.56-0.68, Specular IOR Level 0.24, Coat 0.03, SSS 0.22) so overhead
      2700K stall bulbs NEVER create shiny plastic forehead/cheek highlights!
    - Deeper procedural anatomical shadow planes in Object space: recessed orbital eye-socket & under-brow
      shadows, subtle cheekbone/jaw/neck shading & soft muted lips so the vendor reads organically veiled
      behind the rising cream-white steam (matching User's Shot 05 Crop!)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns_tone = nt.nodes.new("ShaderNodeTexNoise")
    ns_tone.inputs["Scale"].default_value = 18.0
    ns_tone.inputs["Detail"].default_value = 6.0
    ns_tone.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], ns_tone.inputs["Vector"])

    ns_pore = nt.nodes.new("ShaderNodeTexNoise")
    ns_pore.inputs["Scale"].default_value = 165.0
    ns_pore.inputs["Detail"].default_value = 4.5
    ns_pore.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns_pore.inputs["Vector"])

    # Natural warm-olive East Asian skin tone calibrated for close tungsten stall bulbs (zero bright peach!)
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.34, 0.20, 0.125, 1.0)
    c_mix.inputs[7].default_value = (0.46, 0.28, 0.185, 1.0)
    nt.links.new(ns_tone.outputs["Fac"], c_mix.inputs["Factor"])

    # Procedural anatomical facial shadow planes in Object coordinates (head center ~ z=0.132, front +Y)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Front-face mask (y > 0.045)
    front_m = nt.nodes.new("ShaderNodeMapRange")
    front_m.interpolation_type = "SMOOTHSTEP"
    front_m.inputs["From Min"].default_value = 0.042
    front_m.inputs["From Max"].default_value = 0.078
    front_m.clamp = True
    nt.links.new(sep.outputs["Y"], front_m.inputs["Value"])

    # Deeper natural orbital eye-socket & under-brow shadow plane (|x| ~ 0.028, z ~ 0.141)
    abs_x = nt.nodes.new("ShaderNodeMath"); abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])
    ex_d = nt.nodes.new("ShaderNodeMath"); ex_d.operation = "SUBTRACT"; ex_d.inputs[1].default_value = 0.029
    nt.links.new(abs_x.outputs["Value"], ex_d.inputs[0])
    ex_abs = nt.nodes.new("ShaderNodeMath"); ex_abs.operation = "ABSOLUTE"
    nt.links.new(ex_d.outputs["Value"], ex_abs.inputs[0])
    ex_m = nt.nodes.new("ShaderNodeMapRange")
    ex_m.interpolation_type = "SMOOTHSTEP"
    ex_m.inputs["From Min"].default_value = 0.005; ex_m.inputs["From Max"].default_value = 0.025
    ex_m.inputs["To Min"].default_value = 1.0; ex_m.inputs["To Max"].default_value = 0.0
    ex_m.clamp = True
    nt.links.new(ex_abs.outputs["Value"], ex_m.inputs["Value"])

    ez_d = nt.nodes.new("ShaderNodeMath"); ez_d.operation = "SUBTRACT"; ez_d.inputs[1].default_value = 0.141
    nt.links.new(sep.outputs["Z"], ez_d.inputs[0])
    ez_abs = nt.nodes.new("ShaderNodeMath"); ez_abs.operation = "ABSOLUTE"
    nt.links.new(ez_d.outputs["Value"], ez_abs.inputs[0])
    ez_m = nt.nodes.new("ShaderNodeMapRange")
    ez_m.interpolation_type = "SMOOTHSTEP"
    ez_m.inputs["From Min"].default_value = 0.003; ez_m.inputs["From Max"].default_value = 0.020
    ez_m.inputs["To Min"].default_value = 1.0; ez_m.inputs["To Max"].default_value = 0.0
    ez_m.clamp = True
    nt.links.new(ez_abs.outputs["Value"], ez_m.inputs["Value"])

    eye_sock1 = nt.nodes.new("ShaderNodeMath"); eye_sock1.operation = "MULTIPLY"
    nt.links.new(ex_m.outputs["Result"], eye_sock1.inputs[0])
    nt.links.new(ez_m.outputs["Result"], eye_sock1.inputs[1])
    eye_sock = nt.nodes.new("ShaderNodeMath"); eye_sock.operation = "MULTIPLY"
    nt.links.new(eye_sock1.outputs["Value"], eye_sock.inputs[0])
    nt.links.new(front_m.outputs["Result"], eye_sock.inputs[1])

    eye_fac = nt.nodes.new("ShaderNodeMath"); eye_fac.operation = "MULTIPLY"; eye_fac.inputs[1].default_value = 0.68
    nt.links.new(eye_sock.outputs["Value"], eye_fac.inputs[0])

    c_eye = nt.nodes.new("ShaderNodeMix"); c_eye.data_type = "RGBA"
    c_eye.inputs[7].default_value = (0.16, 0.09, 0.06, 1.0)  # natural recessed eye-socket & brow shadow plane
    nt.links.new(eye_fac.outputs["Value"], c_eye.inputs["Factor"])
    nt.links.new(c_mix.outputs[2], c_eye.inputs[6])

    # Subtle under-jaw / lower-neck & side-cheekbone soft natural shading (breaks flat clay look!)
    neck_sh = nt.nodes.new("ShaderNodeMapRange")
    neck_sh.interpolation_type = "SMOOTHSTEP"
    neck_sh.inputs["From Min"].default_value = 0.020
    neck_sh.inputs["From Max"].default_value = 0.095
    neck_sh.inputs["To Min"].default_value = 0.45
    neck_sh.inputs["To Max"].default_value = 0.0
    neck_sh.clamp = True
    nt.links.new(sep.outputs["Z"], neck_sh.inputs["Value"])

    c_neck = nt.nodes.new("ShaderNodeMix"); c_neck.data_type = "RGBA"
    c_neck.inputs[7].default_value = (0.18, 0.10, 0.065, 1.0)
    nt.links.new(neck_sh.outputs["Result"], c_neck.inputs["Factor"])
    nt.links.new(c_eye.outputs[2], c_neck.inputs[6])

    # Subtle natural muted lip shading (|x| < 0.022, z ~ 0.080)
    lx_m = nt.nodes.new("ShaderNodeMapRange")
    lx_m.interpolation_type = "SMOOTHSTEP"
    lx_m.inputs["From Min"].default_value = 0.006; lx_m.inputs["From Max"].default_value = 0.024
    lx_m.inputs["To Min"].default_value = 1.0; lx_m.inputs["To Max"].default_value = 0.0
    lx_m.clamp = True
    nt.links.new(abs_x.outputs["Value"], lx_m.inputs["Value"])

    lz_d = nt.nodes.new("ShaderNodeMath"); lz_d.operation = "SUBTRACT"; lz_d.inputs[1].default_value = 0.080
    nt.links.new(sep.outputs["Z"], lz_d.inputs[0])
    lz_abs = nt.nodes.new("ShaderNodeMath"); lz_abs.operation = "ABSOLUTE"
    nt.links.new(lz_d.outputs["Value"], lz_abs.inputs[0])
    lz_m = nt.nodes.new("ShaderNodeMapRange")
    lz_m.interpolation_type = "SMOOTHSTEP"
    lz_m.inputs["From Min"].default_value = 0.001; lz_m.inputs["From Max"].default_value = 0.011
    lz_m.inputs["To Min"].default_value = 1.0; lz_m.inputs["To Max"].default_value = 0.0
    lz_m.clamp = True
    nt.links.new(lz_abs.outputs["Value"], lz_m.inputs["Value"])

    lip1 = nt.nodes.new("ShaderNodeMath"); lip1.operation = "MULTIPLY"
    nt.links.new(lx_m.outputs["Result"], lip1.inputs[0])
    nt.links.new(lz_m.outputs["Result"], lip1.inputs[1])
    lip2 = nt.nodes.new("ShaderNodeMath"); lip2.operation = "MULTIPLY"
    nt.links.new(lip1.outputs["Value"], lip2.inputs[0])
    nt.links.new(front_m.outputs["Result"], lip2.inputs[1])
    lip_fac = nt.nodes.new("ShaderNodeMath"); lip_fac.operation = "MULTIPLY"; lip_fac.inputs[1].default_value = 0.42
    nt.links.new(lip2.outputs["Value"], lip_fac.inputs[0])

    c_lip = nt.nodes.new("ShaderNodeMix"); c_lip.data_type = "RGBA"
    c_lip.inputs[7].default_value = (0.36, 0.17, 0.13, 1.0)
    nt.links.new(lip_fac.outputs["Value"], c_lip.inputs["Factor"])
    nt.links.new(c_neck.outputs[2], c_lip.inputs[6])
    nt.links.new(c_lip.outputs[2], bsdf.inputs["Base Color"])

    # Natural organic matte-satin skin Roughness (0.56..0.68 -> ZERO plastic doll glare!)
    r_mr = nt.nodes.new("ShaderNodeMapRange")
    r_mr.inputs["From Min"].default_value = 0.25
    r_mr.inputs["From Max"].default_value = 0.78
    r_mr.inputs["To Min"].default_value = 0.56
    r_mr.inputs["To Max"].default_value = 0.68
    r_mr.clamp = True
    nt.links.new(ns_tone.outputs["Fac"], r_mr.inputs["Value"])
    nt.links.new(r_mr.outputs["Result"], bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03
        bsdf.inputs["Coat Roughness"].default_value = 0.42
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.009
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.24)

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.12
    bmp.inputs["Distance"].default_value = 0.003
    nt.links.new(ns_pore.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_natural_hair_material(name, base_rgb=(0.012, 0.010, 0.009), rough=0.50, coat=0.10, spec=0.28):
    """Natural soft matte-satin dark East Asian hair shader with directional strand micro-bump (ZERO plastic glare!)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (28.0, 28.0, 2.6)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 4.6
    ns.inputs["Detail"].default_value = 7.0
    ns.inputs["Roughness"].default_value = 0.66
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    cm = nt.nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"
    cm.inputs[6].default_value = (base_rgb[0] * 0.72, base_rgb[1] * 0.72, base_rgb[2] * 0.75, 1.0)
    cm.inputs[7].default_value = (base_rgb[0] * 1.32, base_rgb[1] * 1.28, base_rgb[2] * 1.24, 1.0)
    nt.links.new(ns.outputs["Fac"], cm.inputs["Factor"])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.38

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.28
    bmp.inputs["Distance"].default_value = 0.005
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_fabric_umbrella_material(name, base_hex, top_rough=0.52, top_coat=0.38):
    """Matte-wet nylon/fabric umbrella shader with Backfacing separation:
    - Top (rain-facing): damp dark nylon with fine rain sheen.
    - Underside (Backfacing=1): pure matte shadowed cloth (Roughness=0.86, Coat=0.0) -> ZERO underside glare!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    bc = hex_lin(base_hex)
    bsdf_top = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_top.inputs["Base Color"].default_value = (*bc, 1.0)
    bsdf_top.inputs["Roughness"].default_value = top_rough
    if "Coat Weight" in bsdf_top.inputs:
        bsdf_top.inputs["Coat Weight"].default_value = top_coat
        bsdf_top.inputs["Coat Roughness"].default_value = 0.18

    bsdf_under = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_under.inputs["Base Color"].default_value = (bc[0] * 0.42, bc[1] * 0.42, bc[2] * 0.42, 1.0)
    bsdf_under.inputs["Roughness"].default_value = 0.86
    if "Specular IOR Level" in bsdf_under.inputs:
        bsdf_under.inputs["Specular IOR Level"].default_value = 0.08
    if "Coat Weight" in bsdf_under.inputs:
        bsdf_under.inputs["Coat Weight"].default_value = 0.0

    mix_bf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix_bf.inputs["Fac"])
    nt.links.new(bsdf_top.outputs["BSDF"], mix_bf.inputs[1])
    nt.links.new(bsdf_under.outputs["BSDF"], mix_bf.inputs[2])
    nt.links.new(mix_bf.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_plaid_umbrella_material(name, base_hex, band_hex, accent_hex, stripe_scale=4.6, cross_hex="#2E1A18"):
    """Crisp Damp Woven Dark Tartan/Plaid Fabric Umbrella Shader (Round 12 — User's Shot 05 Crop!):
    - Crisp 3-layer woven dark tartan pattern: deep espresso-charcoal ground + sharp warp/weft taupe bands
      + rich intersecting burgundy-brown weave squares + clearly legible warm-sand overcheck lines!
    - Fine woven twill fabric bump & damp rain-sheen top (Roughness=0.56, Coat=0.26, Coat Rough=0.20).
    - Underside (Backfacing=1): pure matte deeply shadowed cloth (Roughness=0.88, Coat=0.0)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    bsdf_top = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_top.inputs["Roughness"].default_value = 0.56
    if "Specular IOR Level" in bsdf_top.inputs:
        bsdf_top.inputs["Specular IOR Level"].default_value = 0.38
    if "Coat Weight" in bsdf_top.inputs:
        bsdf_top.inputs["Coat Weight"].default_value = 0.26
        bsdf_top.inputs["Coat Roughness"].default_value = 0.20
    if "Sheen Weight" in bsdf_top.inputs:
        bsdf_top.inputs["Sheen Weight"].default_value = 0.22

    bsdf_under = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_under.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf_under.inputs:
        bsdf_under.inputs["Specular IOR Level"].default_value = 0.05
    if "Coat Weight" in bsdf_under.inputs:
        bsdf_under.inputs["Coat Weight"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(16.0))
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Crisp primary warp & weft tartan bands (SIN profile -> sharp woven edges!)
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type = "BANDS"; wx.bands_direction = "X"; wx.wave_profile = "SIN"
    wx.inputs["Scale"].default_value = stripe_scale
    nt.links.new(mp.outputs["Vector"], wx.inputs["Vector"])

    wy = nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type = "BANDS"; wy.bands_direction = "Y"; wy.wave_profile = "SIN"
    wy.inputs["Scale"].default_value = stripe_scale
    nt.links.new(mp.outputs["Vector"], wy.inputs["Vector"])

    # Crisp thin overcheck pinstripe accent lines (legible at camera distance under AA + OIDN!)
    px = nt.nodes.new("ShaderNodeTexWave")
    px.wave_type = "BANDS"; px.bands_direction = "X"; px.wave_profile = "SIN"
    px.inputs["Scale"].default_value = stripe_scale * 2.0
    px.inputs["Phase Offset"].default_value = 1.57
    nt.links.new(mp.outputs["Vector"], px.inputs["Vector"])

    py = nt.nodes.new("ShaderNodeTexWave")
    py.wave_type = "BANDS"; py.bands_direction = "Y"; py.wave_profile = "SIN"
    py.inputs["Scale"].default_value = stripe_scale * 2.0
    py.inputs["Phase Offset"].default_value = 1.57
    nt.links.new(mp.outputs["Vector"], py.inputs["Vector"])

    def _thresh(src_sock, lo, hi):
        rmp = nt.nodes.new("ShaderNodeMapRange")
        rmp.inputs["From Min"].default_value = lo
        rmp.inputs["From Max"].default_value = hi
        rmp.clamp = True
        nt.links.new(src_sock, rmp.inputs["Value"])
        return rmp.outputs["Result"]

    # Crisp band masks (narrow transition -> razor-sharp woven tartan stripes!)
    bx = _thresh(wx.outputs["Fac"], 0.56, 0.62)
    by = _thresh(wy.outputs["Fac"], 0.56, 0.62)
    band_sum = nt.nodes.new("ShaderNodeMath"); band_sum.operation = "MAXIMUM"
    nt.links.new(bx, band_sum.inputs[0]); nt.links.new(by, band_sum.inputs[1])

    # Intersecting warp*weft woven tartan squares
    band_cross = nt.nodes.new("ShaderNodeMath"); band_cross.operation = "MULTIPLY"
    nt.links.new(bx, band_cross.inputs[0]); nt.links.new(by, band_cross.inputs[1])

    # Crisp warm-sand/cream overcheck lines (~8% band width -> super sharp & readable!)
    ax = _thresh(px.outputs["Fac"], 0.90, 0.945)
    ay = _thresh(py.outputs["Fac"], 0.90, 0.945)
    acc_max = nt.nodes.new("ShaderNodeMath"); acc_max.operation = "MAXIMUM"
    nt.links.new(ax, acc_max.inputs[0]); nt.links.new(ay, acc_max.inputs[1])

    m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"
    m1.inputs[6].default_value = (*hex_lin(base_hex), 1.0)
    m1.inputs[7].default_value = (*hex_lin(band_hex), 1.0)
    nt.links.new(band_sum.outputs["Value"], m1.inputs["Factor"])

    m_cross = nt.nodes.new("ShaderNodeMix"); m_cross.data_type = "RGBA"
    m_cross.inputs[7].default_value = (*hex_lin(cross_hex), 1.0)
    nt.links.new(band_cross.outputs["Value"], m_cross.inputs["Factor"])
    nt.links.new(m1.outputs[2], m_cross.inputs[6])

    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"
    m2.inputs[7].default_value = (*hex_lin(accent_hex), 1.0)
    nt.links.new(acc_max.outputs["Value"], m2.inputs["Factor"])
    nt.links.new(m_cross.outputs[2], m2.inputs[6])

    # Fine damp woven twill fabric bump on canopy top
    ns_twill = nt.nodes.new("ShaderNodeTexNoise")
    ns_twill.inputs["Scale"].default_value = 185.0
    ns_twill.inputs["Detail"].default_value = 4.0
    ns_twill.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["UV"], ns_twill.inputs["Vector"])

    bmp_u = nt.nodes.new("ShaderNodeBump")
    bmp_u.inputs["Strength"].default_value = 0.18
    bmp_u.inputs["Distance"].default_value = 0.004
    nt.links.new(ns_twill.outputs["Fac"], bmp_u.inputs["Height"])
    nt.links.new(bmp_u.outputs["Normal"], bsdf_top.inputs["Normal"])
    if "Coat Normal" in bsdf_top.inputs:
        nt.links.new(bmp_u.outputs["Normal"], bsdf_top.inputs["Coat Normal"])

    # Darken underside fabric 0.36x so plaid underside stays deeply shaded with zero glare
    under_mul = nt.nodes.new("ShaderNodeMix"); under_mul.data_type = "RGBA"
    under_mul.blend_type = "MULTIPLY"
    under_mul.inputs["Factor"].default_value = 1.0
    under_mul.inputs[7].default_value = (0.36, 0.36, 0.38, 1.0)
    nt.links.new(m2.outputs[2], under_mul.inputs[6])

    nt.links.new(m2.outputs[2], bsdf_top.inputs["Base Color"])
    nt.links.new(under_mul.outputs[2], bsdf_under.inputs["Base Color"])

    mix_bf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix_bf.inputs["Fac"])
    nt.links.new(bsdf_top.outputs["BSDF"], mix_bf.inputs[1])
    nt.links.new(bsdf_under.outputs["BSDF"], mix_bf.inputs[2])
    nt.links.new(mix_bf.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_clear_dome_umbrella_material(name):
    """Authentic clear transparent rain-speckled PVC dome umbrella (Transmission=0.82, raindrop bump, neon rim glints)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_alpha = nt.nodes.new("ShaderNodeMixShader")

    tr_bsdf = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_bsdf.inputs["Color"].default_value = (0.92, 0.94, 0.96, 1.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    rmp_al = nt.nodes.new("ShaderNodeMapRange")
    rmp_al.inputs["From Min"].default_value = 0.0
    rmp_al.inputs["From Max"].default_value = 1.0
    rmp_al.inputs["To Min"].default_value = 0.24
    rmp_al.inputs["To Max"].default_value = 0.72
    rmp_al.clamp = True
    nt.links.new(lw.outputs["Facing"], rmp_al.inputs["Value"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.84, 0.88, 0.92, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.49
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.78
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.025

    # Crisp Voronoi water-droplet beads on the clear vinyl dome!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 58.0
    nt.links.new(tc.outputs["UV"], vor.inputs["Vector"])
    mr_d = nt.nodes.new("ShaderNodeMapRange")
    mr_d.inputs["From Min"].default_value = 0.0
    mr_d.inputs["From Max"].default_value = 0.24
    mr_d.inputs["To Min"].default_value = 1.0
    mr_d.inputs["To Max"].default_value = 0.0
    mr_d.clamp = True
    nt.links.new(vor.outputs["Distance"], mr_d.inputs["Value"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.48
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(mr_d.outputs["Result"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Coat Normal"])

    nt.links.new(rmp_al.outputs["Result"], mix_alpha.inputs["Fac"])
    nt.links.new(tr_bsdf.outputs["BSDF"], mix_alpha.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_alpha.inputs[2])
    nt.links.new(mix_alpha.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_pedestrian_materials():
    """6 Distinct Natural Hong Kong Rainy-Night Wardrobe PBR Shaders (Round 4 — ZERO clay cones!):
      1. clear_pvc_poncho: Translucent crinkled clear-PVC poncho (Transmission=0.65, Coat=1.0, Coat Rough=0.06)
      2. olive_parka: Matte olive-drab rain parka / trench coat (Roughness=0.58, damp shoulder sheen)
      3. charcoal_shell: Charcoal-black hip-length waterproof shell jacket (Roughness=0.44, crisp Gore-Tex feel)
      4. navy_waxed: Deep navy waxed cotton/nylon rain jacket with contrasting corduroy collar
      5. khaki_trench: Weathered stone-khaki mid-thigh mac / raincoat (Roughness=0.56)
      6. smoke_pvc_cape: Translucent smoky-charcoal crinkled PVC rain poncho (Transmission=0.58, Coat=1.0)"""
    mats = {}
    # Hero hawker counter thin translucent crinkled matte-wet PVC/nylon rain ponchos (Round 12 — User Crop!):
    # - Roughness 0.36-0.48, Coat Weight 0.24-0.34, Coat Roughness 0.18-0.26, sharp high-frequency crinkle bump!
    # 1. slate_vinyl: thin translucent crinkled muted damp charcoal PVC poncho (crisp crease sheen, NOT rubber!)
    # 2. taupe_cape: warm damp khaki-beige lightweight nylon poncho with deep sharp vertical gravity folds
    # 3. storm_cape: dark olive-charcoal thin translucent crinkled rain poncho
    mats["slate_vinyl"] = _make_wet_garment_material(
        f"{AREA}_slate_vinyl", "#32363C", rough=0.41, coat=0.30, coat_rough=0.20,
        transmission=0.20, transl_tint=(0.14, 0.15, 0.17), transl_fac=0.10,
        is_glossy_pvc=True, bump_strength=0.62
    )
    mats["taupe_cape"] = _make_wet_garment_material(
        f"{AREA}_taupe_cape", "#8E7D63", rough=0.45, coat=0.24, coat_rough=0.24, transmission=0.0,
        transl_tint=(0.24, 0.20, 0.15), transl_fac=0.06, bump_strength=0.52
    )
    mats["storm_cape"] = _make_wet_garment_material(
        f"{AREA}_storm_cape", "#333A32", rough=0.42, coat=0.28, coat_rough=0.21,
        transmission=0.16, transl_tint=(0.12, 0.14, 0.11), transl_fac=0.09,
        is_glossy_pvc=True, bump_strength=0.56
    )
    mats["clear_pvc_poncho"] = _make_wet_garment_material(
        f"{AREA}_ped_clear_pvc", "#767D86", rough=0.39, coat=0.32, coat_rough=0.19,
        transmission=0.30, transl_tint=(0.28, 0.30, 0.33), transl_fac=0.11, bump_strength=0.54
    )
    mats["smoke_pvc_cape"] = _make_wet_garment_material(
        f"{AREA}_ped_smoke_pvc", "#303639", rough=0.42, coat=0.28, coat_rough=0.20,
        transmission=0.16, transl_tint=(0.13, 0.15, 0.16), transl_fac=0.09,
        is_glossy_pvc=True, bump_strength=0.54
    )
    mats["olive_parka"] = _make_wet_garment_material(
        f"{AREA}_ped_olive_parka", "#323A2B", rough=0.47, coat=0.26, coat_rough=0.23,
        transl_tint=(0.12, 0.14, 0.10), transl_fac=0.04, bump_strength=0.44
    )
    mats["charcoal_shell"] = _make_wet_garment_material(
        f"{AREA}_ped_charc_shell", "#21262E", rough=0.44, coat=0.28, coat_rough=0.21,
        transl_tint=(0.08, 0.09, 0.11), transl_fac=0.03, bump_strength=0.42
    )
    mats["navy_waxed"] = _make_wet_garment_material(
        f"{AREA}_ped_navy_waxed", "#1E2939", rough=0.45, coat=0.27, coat_rough=0.22,
        transl_tint=(0.08, 0.11, 0.15), transl_fac=0.03, bump_strength=0.42
    )
    mats["khaki_trench"] = _make_wet_garment_material(
        f"{AREA}_ped_khaki_trench", "#6A5F4C", rough=0.46, coat=0.25, coat_rough=0.23,
        transl_tint=(0.20, 0.18, 0.14), transl_fac=0.05, bump_strength=0.44
    )

    mats["inner_hoodie"] = bkit.make_simple_pbr(f"{AREA}_ped_inner_hoodie", hex_lin("#14171F"), rough=0.84)
    mats["inner_burg"] = bkit.make_simple_pbr(f"{AREA}_ped_inner_burg", hex_lin("#2A181B"), rough=0.84)
    mats["collar_cord"] = bkit.make_simple_pbr(f"{AREA}_ped_collar_cord", hex_lin("#2C2119"), rough=0.86)
    mats["scarf_dark"] = bkit.make_simple_pbr(f"{AREA}_ped_scarf_dk", hex_lin("#171A20"), rough=0.88)
    mats["scarf_warm"] = bkit.make_simple_pbr(f"{AREA}_ped_scarf_wm", hex_lin("#382820"), rough=0.86)
    mats["trouser"] = bkit.make_simple_pbr(f"{AREA}_ped_trouser", hex_lin("#14171E"), rough=0.78, coat=0.14)
    mats["jeans"] = bkit.make_simple_pbr(f"{AREA}_ped_jeans", hex_lin("#1B283C"), rough=0.80, coat=0.12)
    mats["cargo_olive"] = bkit.make_simple_pbr(f"{AREA}_ped_cargo_olv", hex_lin("#1F241D"), rough=0.80, coat=0.12)
    mats["shoe_dark"] = bkit.make_simple_pbr(f"{AREA}_ped_shoe_dk", (0.015, 0.015, 0.018), rough=0.34, coat=0.40)
    mats["sneaker_white"] = bkit.make_simple_pbr(f"{AREA}_ped_sneaker_w", hex_lin("#DCD6C8"), rough=0.54, coat=0.22)
    mats["sneaker_sole"] = bkit.make_simple_pbr(f"{AREA}_ped_sneaker_sl", hex_lin("#ECE7DC"), rough=0.52, coat=0.18)
    mats["hair"] = _make_natural_hair_material(f"{AREA}_ped_hair", (0.011, 0.009, 0.009), rough=0.48, coat=0.12, spec=0.26)
    mats["vendor_hair"] = _make_natural_hair_material(f"{AREA}_vendor_hair", (0.010, 0.008, 0.007), rough=0.58, coat=0.05, spec=0.20)

    # Warm natural East Asian skin shader (readable cheek/ear/neck profiles beneath umbrellas!)
    m_skin = bpy.data.materials.new(f"{AREA}_ped_skin")
    bs_sk = m_skin.node_tree.nodes["Principled BSDF"]
    bs_sk.inputs["Base Color"].default_value = (0.48, 0.31, 0.21, 1.0)
    bs_sk.inputs["Roughness"].default_value = 0.56
    if "Specular IOR Level" in bs_sk.inputs:
        bs_sk.inputs["Specular IOR Level"].default_value = 0.32
    if "Coat Weight" in bs_sk.inputs:
        bs_sk.inputs["Coat Weight"].default_value = 0.08
        bs_sk.inputs["Coat Roughness"].default_value = 0.30
    if "Subsurface Weight" in bs_sk.inputs:
        bs_sk.inputs["Subsurface Weight"].default_value = 0.32
        if "Subsurface Scale" in bs_sk.inputs:
            bs_sk.inputs["Subsurface Scale"].default_value = 0.012
        if "Subsurface Radius" in bs_sk.inputs:
            bs_sk.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.28)
    mats["skin"] = m_skin
    mats["brow_eye"] = bkit.make_simple_pbr(f"{AREA}_ped_brow_eye", (0.012, 0.010, 0.010), rough=0.35)

    mats["backpack"] = _make_matte_nylon_material(f"{AREA}_ped_backpack", "#0A0C10", rough=0.76, coat=0.14)
    mats["backpack_slate"] = _make_matte_nylon_material(f"{AREA}_ped_bp_slate", "#161B23", rough=0.72, coat=0.16)
    mats["zip_trim"] = bkit.make_simple_pbr(f"{AREA}_ped_zip_trim", (0.34, 0.36, 0.40), rough=0.24, metallic=0.86)
    mats["bag"] = _make_matte_nylon_material(f"{AREA}_ped_bag", "#2A241F", rough=0.74, coat=0.14)

    # Natural Matte Lived-in Hawker Vendor Wardrobe (Round 12 — ZERO shiny toy-doll clothes!):
    mats["vendor_skin"] = _make_vendor_skin_material(f"{AREA}_vendor_skin")
    mats["vendor_shirt"] = _make_matte_nylon_material(f"{AREA}_vendor_shirt", "#222830", rough=0.86, coat=0.03)
    mats["vendor_collar"] = _make_matte_nylon_material(f"{AREA}_vendor_collar", "#1A2026", rough=0.88, coat=0.02)
    mats["vendor_apron"] = _make_matte_nylon_material(f"{AREA}_vendor_apron", "#141815", rough=0.84, coat=0.04)
    mats["vendor_towel"] = _make_matte_nylon_material(f"{AREA}_vendor_towel", "#9C9482", rough=0.88, coat=0.01)
    mats["vendor_cap"] = _make_matte_nylon_material(f"{AREA}_vendor_cap", "#161A20", rough=0.84, coat=0.04)
    mats["ladle_steel"] = bkit.make_simple_pbr(f"{AREA}_vendor_ladle", (0.68, 0.70, 0.72), rough=0.26, metallic=0.90)
    mats["paper_cup"] = bkit.make_simple_pbr(f"{AREA}_vendor_cup", hex_lin("#B5AA92"), rough=0.82, coat=0.0)

    # Umbrellas: thin dark-steel ribs, gleaming metallic rib tips, curved wooden J-handles,
    # clear rain-speckled PVC dome + dark rim piping, crisp damp woven dark tartan plaid & damp nylon!
    mats["umb_metal"] = bkit.make_simple_pbr(f"{AREA}_ped_umb_metal", (0.045, 0.048, 0.054), rough=0.24, metallic=0.88)
    mats["umb_tip_steel"] = bkit.make_simple_pbr(f"{AREA}_ped_umb_tip", (0.52, 0.54, 0.58), rough=0.18, metallic=0.92)
    mats["umb_wood"] = bkit.make_simple_pbr(f"{AREA}_ped_umb_wood", hex_lin("#3E2312"), rough=0.30, coat=0.55)
    mats["umb_dark"] = _make_fabric_umbrella_material(f"{AREA}_ped_umb_dark", "#10141A", top_rough=0.65, top_coat=0.15)
    mats["umb_navy"] = _make_fabric_umbrella_material(f"{AREA}_ped_umb_navy", "#141E2E", top_rough=0.50, top_coat=0.40)
    mats["umb_burgundy"] = _make_fabric_umbrella_material(f"{AREA}_ped_umb_burg", "#251115", top_rough=0.54, top_coat=0.34)
    mats["umb_plaid"] = _make_plaid_umbrella_material(
        f"{AREA}_ped_umb_plaid", "#151417", "#4E3B30", "#C4AE8E", stripe_scale=4.6, cross_hex="#341E1C"
    )
    mats["umb_plaid_warm"] = _make_plaid_umbrella_material(
        f"{AREA}_ped_umb_plaid_w", "#1A1D18", "#46281E", "#B2966C", stripe_scale=4.4, cross_hex="#2B1B15"
    )
    mats["umb_clear"] = _make_clear_dome_umbrella_material(f"{AREA}_ped_umb_clear")
    return mats


def _build_tailored_jacket_torso(name, col, mat, parent, style="charcoal_shell", sh_rx=0.196,
                                 hem_z=-0.10, fold_seed=0.0):
    """Tailored human torso jacket / rain parka builder (Round 4 — COMPLETELY BREAKS THE CONE SILHOUETTE!):
    - Crisp anatomical human shoulder shelf (sh_rx ~ 0.19m), genuine chest fullness, natural waist taper
      (rx ~ 0.156m), subtle hip flare, and tailored hip-length or mid-thigh open split hem!
    - Distinctly narrower than shoulder sleeve pivots (+-0.212m) so separate articulated arms hang outside
      the torso with real daylight gap between elbows & waist — reads 100% as a real human!
    - Includes sculpted front zipper storm-flap / waist drawstring cinch crease & tailored hem welt."""
    segs = 18
    n_rings = 10
    z_top = 0.535
    is_long = style in ("olive_parka", "khaki_trench")
    hem_rx = sh_rx * (1.06 if is_long else 0.94)
    hem_ry = 0.132 if is_long else 0.118

    if is_long:
        # Mid-thigh rain parka / trench coat with waist belt cinch & open draped lower hem
        ctrl = [
            (0.00, hem_rx,        hem_ry,  -0.010),  # open lower hem
            (0.20, hem_rx * 0.96, 0.126,   -0.008),  # upper thigh
            (0.38, 0.178,         0.118,   -0.004),  # hip
            (0.54, 0.156,         0.106,   -0.002),  # tailored waist cinch!
            (0.72, 0.184,         0.118,   +0.002),  # chest/ribcage
            (0.84, sh_rx,         0.114,   -0.002),  # crisp shoulder shelf!
            (0.92, sh_rx * 0.78,  0.098,   -0.003),  # trapezius slope
            (1.00, 0.088,         0.082,   -0.002),  # collar base
        ]
    else:
        # Hip-length waterproof shell / waxed rain jacket exposing full denim jeans & sneakers below!
        ctrl = [
            (0.00, hem_rx * 0.95, 0.112,   -0.004),  # crisp hip hem welt
            (0.14, hem_rx,        0.118,   -0.004),  # hip flare
            (0.36, 0.160,         0.108,   -0.002),  # genuine human waist taper!
            (0.64, 0.188,         0.120,   +0.002),  # chest/lats
            (0.82, sh_rx * 1.02,  0.114,   -0.002),  # squared shoulder cap
            (0.92, sh_rx * 0.76,  0.096,   -0.003),  # shoulder-to-neck drop
            (1.00, 0.086,         0.080,   -0.002),  # collar base
        ]

    def _interp(t):
        for i in range(len(ctrl) - 1):
            t0, rx0, ry0, yc0 = ctrl[i]
            t1, rx1, ry1, yc1 = ctrl[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                u = u * u * (3.0 - 2.0 * u)
                return rx0 + (rx1 - rx0) * u, ry0 + (ry1 - ry0) * u, yc0 + (yc1 - yc0) * u
        return ctrl[-1][1], ctrl[-1][2], ctrl[-1][3]

    bm = bmesh.new()
    rings = []
    slouch_r = +0.012
    slouch_l = -0.012
    for ri in range(n_rings):
        t = ri / (n_rings - 1)
        zb = hem_z + (z_top - hem_z) * t
        rx0, ry0, yc0 = _interp(t)
        hem_w = max(0.0, 1.0 - t) ** 1.4
        body_w = math.sin(math.pi * min(1.0, t / 0.92))
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            # Natural fabric drape creases (subtle on fitted shell, deeper on open-hem parka)
            amp = 0.068 if is_long else 0.036
            cr = 1.0 + amp * (0.45 * body_w + 0.65 * hem_w) * (
                0.50 * math.sin(4.0 * a + fold_seed)
                + 0.32 * math.cos(7.0 * a - fold_seed * 1.3)
                + 0.18 * math.sin(11.0 * a + fold_seed * 0.6)
            )
            # Subtle front zipper placket ridge (+Y) and back vent notch (-Y) on long parka
            placket = 0.008 * math.exp(-((a - 0.5 * math.pi) ** 2) / 0.03)
            vent = -0.010 * hem_w * math.exp(-((a - 1.5 * math.pi) ** 2) / 0.05) if is_long else 0.0
            dz_hem = (0.022 if is_long else 0.010) * hem_w * math.sin(3.0 * a + fold_seed)
            sh_w = max(0.0, (t - 0.60) / 0.40) ** 1.2
            dz_sl = sh_w * (slouch_r * max(0.0, ca) + slouch_l * max(0.0, -ca))
            x = (rx0 * cr) * ca
            y = yc0 + (ry0 * cr + placket + vent) * sa
            z = zb + dz_hem + dz_sl
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(n_rings - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    set_smooth(o); col.objects.link(o); o.parent = parent
    return o


def _build_organic_rain_poncho(name, col, mat, parent, is_parka=False, sh_rx=0.212,
                               hem_z=-0.46, hem_rx=0.268, fold_amp=0.16, fold_seed=0.0,
                               hem_wave=0.052, has_backpack=False, is_clear_pvc=False):
    """High-resolution 36 radial x 18 vertical ring organic wrinkled rain-poncho / damp parka builder (Round 3):
    - Completely breaks the rigid smooth symmetric clay cone!
    - Asymmetric shoulder slouch (+X umbrella shoulder slightly lifted, -X relaxed shoulder sloped)
    - Distinct left & right arm-bulge silhouettes + diagonal fabric tension pull from raised right umbrella arm
    - Deep multi-harmonic asymmetric vertical drapery folds & sharp-crested pleats running from shoulder to hem
    - Uneven wavy draped lower hem clearly revealing dark denim jeans / trousers & sneakers underneath!"""
    segs = 22
    n_rings = 12
    z_top = 0.545
    bm = bmesh.new()
    rings = []

    # Anchor control points (t in [0..1] from hem=0 to collar=1) -> (rx_base, ry_base, y_center)
    if is_parka:
        ctrl = [
            (0.00, hem_rx,        hem_rx * 0.72, -0.016),
            (0.18, hem_rx * 0.94, hem_rx * 0.68, -0.012),
            (0.38, 0.200,         0.146,         -0.008),
            (0.54, 0.186,         0.132,         -0.005),  # natural waist cinch
            (0.72, 0.204,         0.138,         -0.004),
            (0.84, sh_rx * 1.03,  0.132,         -0.005),  # shoulder cap
            (0.92, sh_rx * 0.90,  0.114,         -0.006),  # natural shoulder drop
            (0.97, 0.132,         0.098,         -0.004),
            (1.00, 0.100,         0.088,         -0.002),
        ]
    else:
        ctrl = [
            (0.00, hem_rx,        hem_rx * 0.78, -0.020),
            (0.18, hem_rx * 0.94, hem_rx * 0.74, -0.016),
            (0.36, hem_rx * 0.87, hem_rx * 0.69, -0.012),
            (0.54, 0.232,         0.164,         -0.008),
            (0.70, 0.222,         0.154,         -0.006),
            (0.83, sh_rx * 1.08,  0.144,         -0.005),  # draped poncho shoulder yoke
            (0.91, sh_rx * 0.94,  0.124,         -0.006),
            (0.96, 0.140,         0.105,         -0.004),
            (1.00, 0.106,         0.092,         -0.002),
        ]

    def _interp_ctrl(t):
        for i in range(len(ctrl) - 1):
            t0, rx0, ry0, yc0 = ctrl[i]
            t1, rx1, ry1, yc1 = ctrl[i + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                u = u * u * (3.0 - 2.0 * u)
                return (
                    rx0 + (rx1 - rx0) * u,
                    ry0 + (ry1 - ry0) * u,
                    yc0 + (yc1 - yc0) * u,
                )
        return ctrl[-1][1], ctrl[-1][2], ctrl[-1][3]

    # Pre-seeded asymmetric slouch & crease phases per pedestrian
    slouch_dx = 0.014 * math.sin(fold_seed * 1.3)
    slouch_z_r = +0.016 + 0.008 * math.cos(fold_seed * 0.9)   # right umbrella shoulder lifted slightly
    slouch_z_l = -0.018 - 0.008 * math.sin(fold_seed * 1.1)   # left shoulder casually slouched

    for ri in range(n_rings):
        t = ri / (n_rings - 1)  # 0 at hem, 1 at collar
        z_base = hem_z + (z_top - hem_z) * t
        rx0, ry0, yc0 = _interp_ctrl(t)

        # Drapery fold envelope: deep from hem through mid-body, softly gathered into shoulders
        hem_w = max(0.0, 1.0 - (t ** 1.35))
        body_w = math.sin(math.pi * min(1.0, t / 0.92)) ** 0.75

        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)

            # 1. Deep asymmetric vertical cloth drapery folds + sharp-crested pleats (breaks cone completely!)
            # Slight helical twist along Z simulates real hanging fabric tension from the raised right arm
            a_twist = a + 0.22 * (1.0 - t) * math.sin(a - 0.5)
            pleat_raw = (
                0.38 * math.sin(3.0 * a_twist + fold_seed)
                + 0.32 * math.cos(5.0 * a_twist - fold_seed * 1.43)
                + 0.22 * math.sin(7.0 * a_twist + fold_seed * 0.71)
                + 0.14 * math.cos(11.0 * a_twist - fold_seed * 2.11)
                + 0.08 * math.sin(15.0 * a_twist + fold_seed * 0.37)
            )
            # Pinch crests subtly (abs-modulated drapery channels like wet vinyl/nylon folds)
            pinch = 0.26 * (abs(math.sin(4.0 * a_twist + fold_seed * 0.6)) - 0.5)
            pleat = 1.0 + fold_amp * (0.28 * body_w + 0.92 * (hem_w ** 1.05)) * (pleat_raw + pinch)

            # 2. Horizontal / diagonal crinkle bunching along Z (so specular wet coat breaks into organic creases!)
            crinkle_z = 0.024 * body_w * (
                0.60 * math.sin(13.0 * t + 2.0 * a + fold_seed)
                + 0.40 * math.cos(21.0 * t - 3.0 * a + fold_seed * 1.7)
            )

            # 3. Distinct Left & Right Arm-Bulge Silhouettes!
            # Right arm (+X, slightly forward +Y, z in +0.06..+0.44): holding umbrella pushes cape/sleeve out!
            r_arm_ang = math.exp(-((a - 0.26) ** 2) / 0.28) + math.exp(-((a - 2.0 * math.pi - 0.26) ** 2) / 0.28)
            r_arm_z = math.exp(-((z_base - 0.24) ** 2) / 0.028)
            # Left arm (-X, hanging lower, z in -0.10..+0.36): casual hanging arm contour & elbow crease!
            l_arm_ang = math.exp(-((a - math.pi + 0.10) ** 2) / 0.24)
            l_arm_z = math.exp(-((z_base - 0.14) ** 2) / 0.036)

            arm_bulge = (0.048 if not is_parka else 0.032) * r_arm_ang * r_arm_z + (0.032 if not is_parka else 0.022) * l_arm_ang * l_arm_z

            # 4. Subtle back drape over hidden backpack when clear PVC poncho covers backpack
            bp_bulge = 0.0
            if has_backpack and is_clear_pvc:
                back_ang = math.exp(-((a - 1.5 * math.pi) ** 2) / 0.36)
                back_z = math.exp(-((z_base - 0.22) ** 2) / 0.032)
                bp_bulge = 0.042 * back_ang * back_z

            # 5. Soft organic wavy draped lower hem (NO sharp triangular spikes!) + asymmetric shoulder slouch!
            dz_hem = hem_wave * 0.52 * (hem_w ** 1.75) * (
                0.62 * math.sin(2.0 * a + fold_seed * 0.9)
                + 0.28 * math.cos(3.0 * a - fold_seed * 1.3)
                + 0.10 * math.sin(5.0 * a + fold_seed * 0.4)
            )
            # Slightly shorter at front/sides so jeans & sneakers read clearly beneath hem
            dz_hem += 0.018 * (hem_w ** 1.5) * max(0.0, sa)
            # Asymmetric shoulder slouch along top third
            sh_w = max(0.0, (t - 0.55) / 0.45) ** 1.2
            dz_slouch = sh_w * (slouch_z_r * max(0.0, ca) + slouch_z_l * max(0.0, -ca))

            x = (rx0 * pleat + arm_bulge) * ca + crinkle_z * ca + slouch_dx * (1.0 - t)
            y = yc0 + (ry0 * pleat + bp_bulge + 0.45 * arm_bulge) * sa + crinkle_z * sa
            z = z_base + dz_hem + dz_slouch
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(n_rings - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    set_smooth(o); col.objects.link(o); o.parent = parent
    return o


def _build_lathed_ellipsoid(name, col, rings_spec, segs, mat, parent, fold_amp=0.0, fold_seed=0.0, hem_wave=0.0):
    """Builds a smooth lathed organic profile along Z from [(z, rx, ry, y_off), ...].
    When fold_amp > 0, adds asymmetric vertical wet-cloth drape pleats + hem wave ripple!"""
    bm = bmesh.new()
    rings = []
    n_rings = len(rings_spec)
    for ri, (z, rx, ry, y_off) in enumerate(rings_spec):
        # Folds strongest near bottom hem (ri=0), fading smoothly to collar
        hem_w = max(0.0, 1.0 - ri / max(1, n_rings - 2))
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            pleat = 1.0
            dz = 0.0
            if fold_amp > 0.0 and hem_w > 0.0:
                pleat += fold_amp * (hem_w ** 1.15) * (
                    0.46 * math.sin(5.0 * a + fold_seed)
                    + 0.34 * math.cos(8.0 * a - fold_seed * 1.37)
                    + 0.20 * math.sin(13.0 * a + fold_seed * 0.63)
                )
            if hem_wave > 0.0 and hem_w > 0.0:
                dz = hem_wave * (hem_w ** 2.0) * (
                    0.65 * math.sin(3.0 * a + fold_seed * 0.9)
                    + 0.35 * math.cos(7.0 * a - fold_seed * 1.2)
                )
            ring.append(bm.verts.new((rx * pleat * math.cos(a), y_off + ry * pleat * math.sin(a), z + dz)))
        rings.append(ring)
    for i in range(n_rings - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    set_smooth(o); col.objects.link(o); o.parent = parent
    return o


def _build_draped_hood_up(name, col, garment_mat, inner_mat, hair_mat, skin_mat, parent, seed=0.0):
    """Sculpts an organic rain-poncho / parka HOOD draped continuously from inside the shoulders
    (z=0.44) with a distinct human neck-collar gather crease (z=0.525) BEFORE expanding naturally
    around the occiput & cheeks (z=0.60..0.77) with a rain-peaked front brim!
    Reads clearly as human shoulders + pinched collar + draped hood (ZERO egg-heads, ZERO smooth thumb!)."""
    # 1. Continuous draped outer hood cowl with crisp shoulder-collar gather pinch at z=0.525!
    bm = bmesh.new()
    segs = 22
    # (z, rx, ry_back, ry_front, y_center)
    hood_rings = [
        (0.440, 0.162, 0.125, 0.112, -0.010),  # shoulder-yoke anchor embedded cleanly inside garment
        (0.495, 0.114, 0.098, 0.090, -0.008),  # crisp shoulder-to-neck transition!
        (0.530, 0.098, 0.096, 0.086, -0.006),  # natural pinched neck/collar gather crease!
        (0.578, 0.114, 0.118, 0.096, -0.006),  # hood flares back out around jaw/nape
        (0.648, 0.118, 0.128, 0.110, -0.004),  # full rounded skull/hood volume
        (0.715, 0.108, 0.122, 0.124, +0.008),  # brow rain-brim peaking slightly forward (+Y)!
        (0.758, 0.072, 0.088, 0.090, +0.004),  # upper hood crown
        (0.780, 0.020, 0.030, 0.030, -0.008),  # pinched soft peak at top-back
    ]
    rings = []
    for ri, (z, rx, ryb, ryf, yc) in enumerate(hood_rings):
        ring = []
        fold_w = 0.072 if (1 <= ri <= 5) else 0.022
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa >= 0.0 else ryb
            # Natural draped hood creases around back & sides
            ripple = 1.0 + fold_w * (0.55 * math.sin(4.0 * a + seed) + 0.45 * math.cos(7.0 * a - seed))
            x = rx * ripple * ca
            y = yc + ry * ripple * sa
            dz = -0.012 * max(0.0, sa) if ri == 5 else 0.0
            ring.append(bm.verts.new((x, y, z + dz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_hood_me")
    bm.to_mesh(me); bm.free()
    oh = bpy.data.objects.new(name + "_hood", me)
    oh.data.materials.append(garment_mat)
    set_smooth(oh); col.objects.link(oh); oh.parent = parent

    # 2. Shadowed inner face/brow & grounded collar tucked neatly inside the front hood opening
    bm_in = bmesh.new()
    bmesh.ops.create_uvsphere(bm_in, u_segments=10, v_segments=8, radius=1.0)
    bmesh.ops.scale(bm_in, vec=(0.072, 0.082, 0.094), verts=bm_in.verts)
    bmesh.ops.translate(bm_in, vec=(0.0, +0.022, 0.648), verts=bm_in.verts)
    me_in = bpy.data.meshes.new(name + "_face_me")
    bm_in.to_mesh(me_in); bm_in.free()
    oin = bpy.data.objects.new(name + "_face", me_in)
    oin.data.materials.append(skin_mat)
    set_smooth(oin); col.objects.link(oin); oin.parent = parent

    # Dark inner neck/scarf under hood brim (ensures zero gaps from any front angle!)
    _build_lathed_ellipsoid(
        name + "_in_collar", col,
        [(0.47, 0.084, 0.078, 0.004), (0.55, 0.072, 0.070, 0.008), (0.60, 0.062, 0.062, 0.010)],
        10, inner_mat, parent
    )


def _build_collar_and_hair_head(name, col, collar_mat, scarf_mat, hair_mat, skin_mat,
                                torso_piv, head_piv, hair_long=False, seed=0.0, add_rest_hood=True):
    """Builds a grounded high upturned raincoat collar + knit scarf wrapping z=0.45..0.60,
    solid neck inside, and contoured head + full-coverage dark hair (ZERO floating egg-heads!)."""
    # Crisp tailored upturned jacket collar (slim realistic proportions — ZERO bowling-pin neck taper!)
    _build_lathed_ellipsoid(
        name + "_collar", col,
        [(0.490, 0.104, 0.090, -0.002), (0.530, 0.086, 0.080, -0.001),
         (0.562, 0.080, 0.076,  0.000)],
        14, scarf_mat, torso_piv, fold_amp=0.028, fold_seed=seed
    )
    if add_rest_hood:
        # Compact folded hood resting neatly on upper back below collar (omitted on counter ponchos -> ZERO back bulge!)
        _build_lathed_ellipsoid(
            name + "_rest_hood", col,
            [(0.425, 0.118, 0.052, -0.108), (0.478, 0.112, 0.056, -0.112), (0.525, 0.088, 0.044, -0.092)],
            12, collar_mat, torso_piv, fold_amp=0.04, fold_seed=seed + 1.1
        )

    # Natural slim human neck on head_piv (clear anatomical separation between collar & jaw/head!)
    _build_lathed_ellipsoid(
        name + "_neck", col,
        [(-0.040, 0.052, 0.052, 0.0), (0.035, 0.047, 0.049, 0.003), (0.082, 0.049, 0.053, 0.005)],
        12, skin_mat, head_piv
    )

    # Anatomically sculpted human head (oval cranium, subtle jaw taper, nose bridge & ears!)
    _build_human_head_sculpt(name, col, skin_mat, hair_mat, head_piv, detailed_face="_ped_h" in name)

    if "_ped_h" in name:
        _hair_profile(name, col, head_piv, hair_mat, hair_long, seed)
        return
    # Full-coverage sculpted dark hair (natural full rounded crown — ZERO pointed tip!)
    if hair_long:
        hair_rings = [
            (-0.095, 0.114, 0.078, -0.048),  # shoulder drape tips
            (-0.020, 0.112, 0.094, -0.036),  # lower neck drape
            (+0.060, 0.106, 0.102, -0.024),  # jaw/nape wrap
            (+0.140, 0.098, 0.105, -0.012),  # mid skull wrap
            (+0.202, 0.092, 0.098, -0.004),  # full rounded upper crown
            (+0.236, 0.068, 0.072, -0.002),  # soft natural crown dome
            (+0.248, 0.032, 0.036, -0.002),  # smooth crown apex
        ]
        _build_lathed_ellipsoid(
            name + "_hair", col, hair_rings, 18, hair_mat, head_piv,
            fold_amp=0.042, fold_seed=seed + 0.5
        )
    else:
        hair_rings = [
            (+0.042, 0.064, 0.068, -0.032),  # clean tapered back nape above collar!
            (+0.092, 0.084, 0.092, -0.022),  # lower occiput & back sides
            (+0.156, 0.090, 0.102, -0.012),  # mid-head & temples (leaves face profile visible!)
            (+0.208, 0.088, 0.098, -0.002),  # full rounded crown volume
            (+0.238, 0.062, 0.068, +0.000),  # soft crown dome
            (+0.250, 0.030, 0.034, +0.000),  # smooth apex
        ]
        _build_lathed_ellipsoid(
            name + "_hair", col, hair_rings, 18, hair_mat, head_piv,
            fold_amp=0.022, fold_seed=seed
        )


def _add_beveled_box_to_bm(bm, x0, x1, y0, y1, z0, z1, bevel=0.0):
    """Fast pure-bmesh beveled box builder (100x faster than bpy.ops.primitive_cube_add!)."""
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel > 0.0:
        verts = ret["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)


def _add_ribbon_strap_to_bm(bm, pts, width=0.040, thick=0.010):
    """Appends a realistic flat curved nylon webbing shoulder strap into an existing bmesh."""
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        pv = Vector(p)
        if i == 0:
            tang = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tang = (pv - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        # Strap flat width aligns roughly along X, thickness normal outward along radial (Y/Z)
        lat = Vector((1.0, 0.0, 0.0))
        if abs(tang.dot(lat)) > 0.85:
            lat = Vector((0.0, 1.0, 0.0))
        u = (lat - tang * tang.dot(lat)).normalized() * (width * 0.5)
        v = tang.cross(u).normalized() * (thick * 0.5)
        # Beveled rectangular webbing profile (6 verts)
        prof = [
            pv - u - v * 0.7, pv + u - v * 0.7, pv + u * 1.05,
            pv + u + v * 0.7, pv - u + v * 0.7, pv - u * 1.05,
        ]
        rings.append([bm.verts.new(c) for c in prof])
    for i in range(n - 1):
        for s in range(6):
            s2 = (s + 1) % 6
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))


def _build_curved_daypack(name, col, pack_mat, zip_mat, parent, under_poncho=False, over_poncho=False):
    """Builds an anatomically proportioned curved teardrop nylon commuter daypack (Round 8):
    - Full natural commuter scale (~0.30m wide x 0.40m tall x 0.145m deep) snug on upper-mid back
    - Sculpted overhanging main zip rain-flap + prominent lower front utility pocket with metallic zip & pulls
    - Clearly visible wide flat dark webbing shoulder straps wrapping cleanly OVER the shoulders!
    - Top webbed grab handle loop & subtle wet-nylon micro-weave specular."""
    bm_p = bmesh.new()
    y_shift = +0.032 if under_poncho else (-0.028 if over_poncho else 0.0)
    sh_y = 0.024 if over_poncho else 0.0  # wrap straps cleanly OUTSIDE draped wet poncho shoulders!

    # 1. Sculpted curved teardrop-dome main pack body (full 22-seg for hero counter packs, lean 12-seg for distant crowd)
    segs = 22 if over_poncho else 12
    # (z, rx, ry_back, ry_front_flat, y_center)
    body_rings = [
        (0.045, 0.100, 0.042, 0.022, -0.166 + y_shift),
        (0.082, 0.144, 0.084, 0.036, -0.172 + y_shift),
        (0.148, 0.154, 0.094, 0.038, -0.176 + y_shift),
        (0.224, 0.150, 0.090, 0.038, -0.174 + y_shift),
        (0.300, 0.140, 0.080, 0.036, -0.168 + y_shift),
        (0.365, 0.122, 0.066, 0.032, -0.158 + y_shift),
        (0.415, 0.094, 0.050, 0.024, -0.148 + y_shift),
        (0.448, 0.048, 0.028, 0.014, -0.140 + y_shift),
    ]
    rings = []
    for ri, (z, rx, ryb, ryf, yc) in enumerate(body_rings):
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa >= 0.0 else ryb
            soft = 1.0 + 0.026 * math.sin(3.0 * a + ri * 0.4) + 0.012 * math.cos(5.0 * a - ri * 0.3)
            ring.append(bm_p.verts.new((rx * soft * ca, yc + ry * soft * sa, z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm_p.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm_p, geom=rings[0])
    bmesh.ops.contextual_create(bm_p, geom=rings[-1])

    # 2. Sculpted overhanging main zip rain-flap hood covering upper compartment seam
    flap_rings = [
        (0.330, 0.144, 0.092, 0.022, -0.174 + y_shift),
        (0.378, 0.134, 0.082, 0.022, -0.166 + y_shift),
        (0.422, 0.106, 0.058, 0.020, -0.154 + y_shift),
        (0.456, 0.054, 0.030, 0.014, -0.144 + y_shift),
    ]
    frings = []
    for z, rx, ryb, ryf, yc in flap_rings:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa >= 0.0 else ryb
            ring.append(bm_p.verts.new((rx * ca, yc + ry * sa, z)))
        frings.append(ring)
    for i in range(len(frings) - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm_p.faces.new((frings[i][s], frings[i][s2], frings[i + 1][s2], frings[i + 1][s]))
    bmesh.ops.contextual_create(bm_p, geom=frings[0])
    bmesh.ops.contextual_create(bm_p, geom=frings[-1])

    # 3. Prominent sculpted front utility pocket nestled against outer pack face (-Y)
    pouch_rings = [
        (0.072, 0.108, 0.036, 0.016, -0.242 + y_shift),
        (0.112, 0.128, 0.048, 0.020, -0.248 + y_shift),
        (0.188, 0.126, 0.046, 0.020, -0.246 + y_shift),
        (0.236, 0.104, 0.030, 0.014, -0.236 + y_shift),
    ]
    p_segs = 16 if over_poncho else 10
    prings = []
    for z, rx, ryb, ryf, yc in pouch_rings:
        ring = []
        for s in range(p_segs):
            a = 2.0 * math.pi * s / p_segs
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa >= 0.0 else ryb
            ring.append(bm_p.verts.new((rx * ca, yc + ry * sa, z)))
        prings.append(ring)
    for i in range(len(prings) - 1):
        for s in range(p_segs):
            s2 = (s + 1) % p_segs
            bm_p.faces.new((prings[i][s], prings[i][s2], prings[i + 1][s2], prings[i + 1][s]))
    bmesh.ops.contextual_create(bm_p, geom=prings[0])
    bmesh.ops.contextual_create(bm_p, geom=prings[-1])

    # 4. Wide padded curved dark webbing shoulder straps + stitched edge seams + ladder-lock buckles + side pocket!
    for sx in (-1.0, +1.0):
        strap_pts = [
            (sx * 0.082, -0.144 + y_shift, 0.422),
            (sx * 0.148, -0.108 + y_shift * 0.7, 0.486 + sh_y * 0.4),
            (sx * 0.184, -0.020, 0.510 + sh_y * 0.6),
            (sx * 0.194, +0.088 + sh_y, 0.462),
            (sx * 0.198, +0.148 + sh_y, 0.305),
            (sx * 0.172, +0.095 + sh_y * 0.6, 0.135),
            (sx * 0.136, -0.142 + y_shift, 0.085),
        ]
        _add_ribbon_strap_to_bm(bm_p, strap_pts, width=0.048, thick=0.014)
        # Raised stitched edge welt along outer pack perimeter & lower side bottle pocket
        _add_tube_to_bm(bm_p, [
            (sx * 0.104, -0.206 + y_shift, 0.068),
            (sx * 0.148, -0.214 + y_shift, 0.150),
            (sx * 0.144, -0.210 + y_shift, 0.280),
            (sx * 0.118, -0.194 + y_shift, 0.382),
            (sx * 0.056, -0.168 + y_shift, 0.440),
        ], 0.0068, segs=6)
        # Compact side stretch-mesh bottle pocket cuff
        _add_beveled_box_to_bm(
            bm_p,
            sx * 0.134 - 0.020, sx * 0.134 + 0.020,
            -0.215 + y_shift, -0.140 + y_shift,
            0.082, 0.212, bevel=0.008
        )
    # Stitched front pocket perimeter piping & lower haul loop
    _add_tube_to_bm(bm_p, [
        (-0.116, -0.264 + y_shift, 0.090),
        (-0.128, -0.278 + y_shift, 0.160),
        (-0.106, -0.264 + y_shift, 0.236),
        (0.0,    -0.270 + y_shift, 0.244),
        (+0.106, -0.264 + y_shift, 0.236),
        (+0.128, -0.278 + y_shift, 0.160),
        (+0.116, -0.264 + y_shift, 0.090),
    ], 0.0060, segs=6)
    # Top webbed grab handle loop
    _add_ribbon_strap_to_bm(
        bm_p,
        [(-0.044, -0.154 + y_shift, 0.436), (-0.022, -0.156 + y_shift, 0.490),
         (0.0, -0.158 + y_shift, 0.498), (+0.022, -0.156 + y_shift, 0.490),
         (+0.044, -0.154 + y_shift, 0.436)],
        width=0.022, thick=0.009
    )
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    me_p = bpy.data.meshes.new(name + "_me")
    bm_p.to_mesh(me_p); bm_p.free()
    me_p.materials.append(pack_mat)
    op = bpy.data.objects.new(name + "_body", me_p)
    set_smooth(op); col.objects.link(op); op.parent = parent

    # 5. Metallic two-way zipper tracks + twin dangling pull tabs + strap adjuster buckles!
    bm_z = bmesh.new()
    _add_tube_to_bm(bm_z, [
        (-0.114, -0.260 + y_shift, 0.214),
        (-0.060, -0.282 + y_shift, 0.226),
        (0.0,    -0.288 + y_shift, 0.228),
        (+0.060, -0.282 + y_shift, 0.226),
        (+0.114, -0.260 + y_shift, 0.214),
    ], 0.0062, segs=6)
    # Twin metallic zipper pull tabs on front utility pocket
    for zpx, zpz in ((-0.028, 0.194), (+0.036, 0.190)):
        _add_tube_to_bm(bm_z, [(zpx, -0.286 + y_shift, 0.226), (zpx + 0.004, -0.295 + y_shift, zpz)], 0.0060, segs=6)
    # Crisp main-compartment curved zipper arc + twin pulls catching top-down stall specular glint
    _add_tube_to_bm(bm_z, [
        (-0.130, -0.232 + y_shift, 0.342),
        (-0.068, -0.266 + y_shift, 0.336),
        (0.0,    -0.274 + y_shift, 0.334),
        (+0.068, -0.266 + y_shift, 0.336),
        (+0.130, -0.232 + y_shift, 0.342),
    ], 0.0058, segs=6)
    _add_tube_to_bm(bm_z, [(-0.018, -0.274 + y_shift, 0.334), (-0.020, -0.284 + y_shift, 0.300)], 0.0058, segs=6)
    # Metallic strap adjuster buckles on shoulder straps
    for sx in (-1.0, +1.0):
        _add_beveled_box_to_bm(
            bm_z,
            sx * 0.186 - 0.024, sx * 0.186 + 0.024,
            -0.068 + y_shift * 0.5, -0.044 + y_shift * 0.5,
            0.468 + sh_y * 0.3, 0.494 + sh_y * 0.3, bevel=0.003
        )
    bmesh.ops.recalc_face_normals(bm_z, faces=bm_z.faces)
    me_z = bpy.data.meshes.new(name + "_zip_me")
    bm_z.to_mesh(me_z); bm_z.free()
    me_z.materials.append(zip_mat)
    oz = bpy.data.objects.new(name + "_zip", me_z)
    set_smooth(oz); col.objects.link(oz); oz.parent = parent


def _add_tube_to_bm(bm, pts, radius, segs=6):
    """Appends a lightweight cylindrical tube polyline into an existing bmesh (saves thousands of objects!)."""
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        pv = Vector(p)
        if i == 0:
            tang = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tang = (pv - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = tang.cross(up).normalized()
        v = tang.cross(u).normalized()
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(pv + (u * math.cos(a) + v * math.sin(a)) * radius))
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))


def _add_tapered_tube_to_bm(bm, pts, radii, segs=14, cap_ends=True, fold_amp=0.0, seed=0.0):
    """Appends a smooth organically tapered limb/sleeve polyline into a bmesh (ZERO stick arms!)."""
    rings = []
    n = len(pts)
    for i, (p, rad) in enumerate(zip(pts, radii)):
        pv = Vector(p)
        if i == 0:
            tang = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tang = (pv - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = tang.cross(up).normalized()
        v = tang.cross(u).normalized()
        rx, ry = (rad if isinstance(rad, tuple) else (rad, rad))
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            f_mod = 1.0 + fold_amp * (0.6 * math.sin(3.0 * a + i * 1.1 + seed) + 0.4 * math.cos(5.0 * a - i * 0.7))
            ring.append(bm.verts.new(pv + u * (rx * f_mod * math.cos(a)) + v * (ry * f_mod * math.sin(a))))
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    if cap_ends and len(rings) >= 2:
        bmesh.ops.contextual_create(bm, geom=rings[0])
        bmesh.ops.contextual_create(bm, geom=rings[-1])


def _solidify_bm(bm, thickness):
    """Deterministic pure-bmesh double-sided shell solidify (zero SOLIDIFY modifiers!)."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    orig_verts = list(bm.verts)
    orig_faces = list(bm.faces)
    inner_map = {}
    for v in orig_verts:
        n = v.normal if v.normal.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        inner_map[v] = bm.verts.new(v.co - n * thickness)
    for f in orig_faces:
        try:
            bm.faces.new([inner_map[v] for v in reversed(f.verts)])
        except ValueError:
            pass
    # Stitch open boundary edges into clean rim quads
    for e in list(bm.edges):
        if len(e.link_faces) == 1 and e.verts[0] in inner_map and e.verts[1] in inner_map:
            v0, v1 = e.verts[0], e.verts[1]
            try:
                bm.faces.new((v0, v1, inner_map[v1], inner_map[v0]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def _obj_local_matrix(obj):
    return (
        Matrix.Translation(obj.location)
        @ obj.rotation_euler.to_matrix().to_4x4()
        @ Matrix.Diagonal((*obj.scale, 1.0))
    )


def _collapse_to_pivot_mesh(col, pivot_obj, exclude_objs=None, keep_root_empty=False, mesh_name=None):
    """Collapses all static descendant MESH objects under `pivot_obj` (stopping at `exclude_objs`)
    into ONE compact multi-material mesh object, preserving UVs, normals, smooth flags, and materials!
    Eliminates hundreds of tiny child objects & duplicate mesh datablocks while keeping exact animations."""
    excl = set(exclude_objs or ())
    mesh_items = []
    empty_garbage = []

    def _walk(node, rel_mat):
        for ch in list(node.children):
            if ch in excl:
                continue
            ch_mat = rel_mat @ _obj_local_matrix(ch)
            if ch.type == "MESH" and ch.data is not None:
                mesh_items.append((ch, ch_mat))
            elif ch.type == "EMPTY":
                _walk(ch, ch_mat)
                empty_garbage.append(ch)
            else:
                _walk(ch, ch_mat)

    _walk(pivot_obj, Matrix.Identity(4))
    if not mesh_items:
        return pivot_obj

    mat_list = []
    mat_idx_map = {}
    bm_out = bmesh.new()
    uv_dst = bm_out.loops.layers.uv.new("UVMap")

    for ch, ch_mat in mesh_items:
        me = ch.data
        src_mats = [ms.material for ms in ch.material_slots]
        slot_remap = []
        for m in src_mats:
            if m is None:
                slot_remap.append(0)
                continue
            if m.name not in mat_idx_map:
                mat_idx_map[m.name] = len(mat_list)
                mat_list.append(m)
            slot_remap.append(mat_idx_map[m.name])

        bm_src = bmesh.new()
        bm_src.from_mesh(me)
        bmesh.ops.transform(bm_src, matrix=ch_mat, verts=bm_src.verts)
        if ch_mat.determinant() < 0:
            bmesh.ops.reverse_faces(bm_src, faces=bm_src.faces)
        uv_src = bm_src.loops.layers.uv.active
        vmap = {v.index: bm_out.verts.new(v.co) for v in bm_src.verts}
        for f in bm_src.faces:
            try:
                nf = bm_out.faces.new([vmap[v.index] for v in f.verts])
                nf.smooth = f.smooth
                nf.material_index = slot_remap[f.material_index] if f.material_index < len(slot_remap) else 0
                if uv_src is not None:
                    for lp_s, lp_d in zip(f.loops, nf.loops):
                        lp_d[uv_dst].uv = lp_s[uv_src].uv
            except ValueError:
                pass
        bm_src.free()

    bname = mesh_name or pivot_obj.name
    me_out = bpy.data.meshes.new(bname + "_me")
    bm_out.to_mesh(me_out)
    bm_out.free()
    for m in mat_list:
        me_out.materials.append(m)
    me_out.update()

    # Remove collapsed child meshes and unused empties
    for ch, _ in mesh_items:
        old_me = ch.data
        bpy.data.objects.remove(ch, do_unlink=True)
        if old_me and old_me.users == 0:
            bpy.data.meshes.remove(old_me)
    for em in empty_garbage:
        if not em.children:
            bpy.data.objects.remove(em, do_unlink=True)

    if keep_root_empty:
        o_mesh = bpy.data.objects.new(bname, me_out)
        col.objects.link(o_mesh)
        o_mesh.parent = pivot_obj
        return o_mesh

    # Replace the Empty pivot directly with a MESH object keeping exact name, transform, parent & excluded children!
    old_name = pivot_obj.name
    old_loc = pivot_obj.location.copy()
    old_rot = pivot_obj.rotation_euler.copy()
    old_scl = pivot_obj.scale.copy()
    old_par = pivot_obj.parent
    kept_children = list(pivot_obj.children)

    pivot_obj.name = old_name + "_tmp_old"
    o_piv = bpy.data.objects.new(old_name, me_out)
    o_piv.location = old_loc
    o_piv.rotation_euler = old_rot
    o_piv.scale = old_scl
    col.objects.link(o_piv)
    o_piv.parent = old_par
    for kc in kept_children:
        kc.parent = o_piv
    bpy.data.objects.remove(pivot_obj, do_unlink=True)
    return o_piv


def _make_shared_umbrella_meshes(mats):
    """Pre-builds ONE combined multi-material umbrella mesh datablock per style (`classic`, `clear`)
    shared across ALL 69 pedestrians via object-level canopy material slots (`material_slots[0].link = 'OBJECT'`)!
    Packs canopy (slot 0, OBJECT-linked) + steel wire ribs/shaft (slot 1) + steel tips (slot 2)
    + curved J-handle (slot 3) + curled grip hand (slot 4) into ONE object per umbrella!"""
    cache = {}
    for variant, radius, is_dome in (
        ("clear", 0.50, True),
        ("classic", 0.54, False),
    ):
        n_ribs = 8
        sub_per_panel = 4
        z_apex = 0.78 if is_dome else 0.76
        if is_dome:
            r_levels = [0.006, 0.14, 0.29, 0.42, radius]
            z_drops = [0.0, 0.024, 0.088, 0.195, 0.340]
        else:
            r_levels = [0.006, 0.15, 0.30, 0.44, radius]
            z_drops = [0.0, 0.016, 0.056, 0.128, 0.232]

        def _panel_pt(p_idx, li, u):
            a0 = 2.0 * math.pi * p_idx / n_ribs
            a1 = 2.0 * math.pi * (p_idx + 1) / n_ribs
            r_l, dz_l = r_levels[li], z_drops[li]
            p0 = Vector((r_l * math.cos(a0), r_l * math.sin(a0), z_apex - dz_l))
            p1 = Vector((r_l * math.cos(a1), r_l * math.sin(a1), z_apex - dz_l))
            pt = p0.lerp(p1, u)
            f_ring = li / float(len(r_levels) - 1)
            scallop = math.sin(math.pi * u)
            r_xy = math.hypot(pt.x, pt.y)
            if r_xy > 1e-5:
                pull = 1.0 - (0.024 if not is_dome else 0.016) * scallop * f_ring
                pt.x *= pull
                pt.y *= pull
            pt.z += (0.025 if not is_dome else 0.019) * scallop * (f_ring ** 1.55)
            return pt

        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        inv_d = 0.5 / max(0.05, radius)

        # Slot 0 (OBJECT-linked per pedestrian!): Crisp 8-panel faceted thin canopy
        for p_idx in range(n_ribs):
            panel_rings = []
            for li in range(len(r_levels)):
                row = [bm.verts.new(_panel_pt(p_idx, li, s / float(sub_per_panel)))
                       for s in range(sub_per_panel + 1)]
                panel_rings.append(row)
            for li in range(len(r_levels) - 1):
                for s in range(sub_per_panel):
                    f = bm.faces.new((
                        panel_rings[li][s], panel_rings[li][s + 1],
                        panel_rings[li + 1][s + 1], panel_rings[li + 1][s],
                    ))
                    f.material_index = 0
                    for lp in f.loops:
                        co = lp.vert.co
                        lp[uv_layer].uv = (0.5 + co.x * inv_d, 0.5 + co.y * inv_d)

        def _append_sub(bm_sub, mat_idx):
            bmesh.ops.recalc_face_normals(bm_sub, faces=list(bm_sub.faces))
            vmap = {v.index: bm.verts.new(v.co) for v in bm_sub.verts}
            for f in bm_sub.faces:
                try:
                    nf = bm.faces.new([vmap[v.index] for v in f.verts])
                    nf.material_index = mat_idx
                except ValueError:
                    pass
            bm_sub.free()

        # Slot 1: Dark-steel wire frame (shaft, 8 visible wire ribs + stretchers + clear rim piping)
        bm_f = bmesh.new()
        _add_tube_to_bm(bm_f, [(0.0, 0.0, -0.06), (0.0, 0.0, z_apex + 0.044)], 0.0046, segs=10)
        rib_r = 0.0023 if is_dome else 0.0020
        for r_i in range(n_ribs):
            a = 2.0 * math.pi * r_i / n_ribs
            ca, sa = math.cos(a), math.sin(a)
            rib_pts = [(r_l * ca, r_l * sa, z_apex - dz_l - 0.003) for r_l, dz_l in zip(r_levels, z_drops)]
            _add_tube_to_bm(bm_f, rib_pts, rib_r, segs=6)
            strut_pts = [(0.012 * ca, 0.012 * sa, z_apex - 0.16), (r_levels[2] * ca, r_levels[2] * sa, z_apex - z_drops[2] - 0.005)]
            _add_tube_to_bm(bm_f, strut_pts, 0.0017, segs=6)
        if is_dome:
            rim_pts = []
            for p_idx in range(n_ribs):
                for s in range(sub_per_panel):
                    rim_pts.append(tuple(_panel_pt(p_idx, len(r_levels) - 1, s / float(sub_per_panel))))
            rim_pts.append(rim_pts[0])
            _add_tube_to_bm(bm_f, rim_pts, 0.0024, segs=5)
        _append_sub(bm_f, 1)

        # Slot 2: Gleaming metallic rib tips + top ferrule tip
        bm_t = bmesh.new()
        _add_tube_to_bm(bm_t, [(0.0, 0.0, z_apex + 0.008), (0.0, 0.0, z_apex + 0.056)], 0.0040, segs=8)
        for r_i in range(n_ribs):
            a = 2.0 * math.pi * r_i / n_ribs
            ca, sa = math.cos(a), math.sin(a)
            p_in = (radius * ca, radius * sa, z_apex - z_drops[-1] - 0.003)
            p_out = ((radius + 0.016) * ca, (radius + 0.016) * sa, z_apex - z_drops[-1] - 0.011)
            _add_tube_to_bm(bm_t, [p_in, p_out], 0.0030, segs=6)
        _append_sub(bm_t, 2)

        # Slot 3: Curved wooden J-handle (classic/plaid) or dark sleek handle (clear PVC)
        bm_h = bmesh.new()
        _add_tube_to_bm(bm_h, [(0, 0, .055)] + [
            (.038 * (1 - math.cos(math.pi * k / 12)), 0, -.072 - .038 * math.sin(math.pi * k / 12))
            for k in range(13)] + [(.076, 0, -.040)], .0105, segs=10)
        _append_sub(bm_h, 3)

        # Slot 4: Compact matte hand curled cleanly around the umbrella handle
        bm_g = bmesh.new()
        m_palm = Matrix.Translation((0.014, -0.014, 0.002)) @ Matrix.Diagonal((0.021, 0.026, 0.034, 1.0))
        bmesh.ops.create_uvsphere(bm_g, u_segments=10, v_segments=8, radius=1.0, matrix=m_palm)
        for di in range(4):
            m_d = Matrix.Translation((0.001, 0.010, 0.020 - di * 0.013)) @ Matrix.Diagonal((0.021, 0.009, 0.0075, 1.0))
            bmesh.ops.create_uvsphere(bm_g, u_segments=8, v_segments=6, radius=1.0, matrix=m_d)
        m_th = (
            Matrix.Translation((-0.011, -0.007, 0.012))
            @ Matrix.Rotation(-0.43, 4, "X")
            @ Matrix.Diagonal((0.010, 0.022, 0.011, 1.0))
        )
        bmesh.ops.create_uvsphere(bm_g, u_segments=8, v_segments=6, radius=1.0, matrix=m_th)
        _append_sub(bm_g, 4)

        bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index == 0])
        me_umb = bpy.data.meshes.new(f"{AREA}_umb_{variant}_shared_me")
        bm.to_mesh(me_umb); bm.free()
        me_umb.materials.append(mats["umb_clear"] if is_dome else mats["umb_dark"])
        me_umb.materials.append(mats["umb_metal"])
        me_umb.materials.append(mats["umb_tip_steel"])
        me_umb.materials.append(mats["umb_metal"] if is_dome else mats["umb_wood"])
        me_umb.materials.append(mats["skin"])
        me_umb.polygons.foreach_set("use_smooth", [True] * len(me_umb.polygons))
        me_umb.update()
        cache[variant] = me_umb
    return cache


def _attach_umbrella(name, col, canopy_mat, umb_cache, is_clear, parent, grip_loc, tilt_x, tilt_y, tilt_z=0.0):
    """Attaches ONE instanced umbrella+grip object sharing a single canopy mesh datablock per style,
    with per-pedestrian canopy color/plaid/clear assigned via object-level material slot 0!"""
    me_umb = umb_cache["clear" if is_clear else "classic"]
    o_umb = bpy.data.objects.new(name, me_umb)
    o_umb.location = grip_loc
    o_umb.rotation_euler = (tilt_x, tilt_y, tilt_z)
    o_umb.material_slots[0].link = "OBJECT"
    o_umb.material_slots[0].material = canopy_mat
    col.objects.link(o_umb)
    o_umb.parent = parent
    return o_umb


def _make_lathed_bm(rings_spec, segs, fold_amp=0.0, fold_seed=0.0, hem_wave=0.0):
    bm = bmesh.new()
    rings = []
    n_rings = len(rings_spec)
    for ri, (z, rx, ry, y_off) in enumerate(rings_spec):
        hem_w = max(0.0, 1.0 - ri / max(1, n_rings - 2))
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            pleat = 1.0
            dz = 0.0
            if fold_amp > 0.0 and hem_w > 0.0:
                pleat += fold_amp * (hem_w ** 1.15) * (
                    0.46 * math.sin(5.0 * a + fold_seed)
                    + 0.34 * math.cos(8.0 * a - fold_seed * 1.37)
                    + 0.20 * math.sin(13.0 * a + fold_seed * 0.63)
                )
            if hem_wave > 0.0 and hem_w > 0.0:
                dz = hem_wave * (hem_w ** 2.0) * (
                    0.65 * math.sin(3.0 * a + fold_seed * 0.9)
                    + 0.35 * math.cos(7.0 * a - fold_seed * 1.2)
                )
            ring.append(bm.verts.new((rx * pleat * math.cos(a), y_off + ry * pleat * math.sin(a), z + dz)))
        rings.append(ring)
    for i in range(n_rings - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_shared_crowd_meshes(mats):
    """Pre-builds shared linked mesh datablocks for background crowd pelvis, thighs, lower legs+boots,
    and left sleeves (+ tote bags), assigning per-pedestrian fabrics/shoes via OBJECT material slots!"""
    shared = {}

    # 1. Shared pelvis (slot 0: OBJECT -> leg_mat)
    bm_pel = _make_lathed_bm(
        [(0.73, 0.168, 0.114, -0.004), (0.84, 0.172, 0.116, -0.004), (0.94, 0.158, 0.106, -0.002)], 14
    )
    me_pel = bpy.data.meshes.new(f"{AREA}_shared_pelvis_me")
    bm_pel.to_mesh(me_pel); bm_pel.free()
    me_pel.materials.append(mats["trouser"])
    me_pel.polygons.foreach_set("use_smooth", [True] * len(me_pel.polygons))
    me_pel.update()
    shared["pelvis"] = me_pel

    # 2. Shared thigh (slot 0: OBJECT -> leg_mat)
    bm_th = _make_lathed_bm(
        [(-0.44, 0.058, 0.062, 0.0), (-0.22, 0.072, 0.076, 0.0), (0.00, 0.082, 0.086, 0.0)], 10
    )
    me_th = bpy.data.meshes.new(f"{AREA}_shared_thigh_me")
    bm_th.to_mesh(me_th); bm_th.free()
    me_th.materials.append(mats["trouser"])
    me_th.polygons.foreach_set("use_smooth", [True] * len(me_th.polygons))
    me_th.update()
    shared["thigh"] = me_th

    # 3. Shared combined lower_leg + shoe + sole (slots 0,1,2: OBJECT -> leg_mat, shoe_mat, sole_mat)
    bm_lo = _make_lathed_bm(
        [(-0.41, 0.048, 0.052, 0.0), (-0.20, 0.056, 0.060, 0.0), (0.01, 0.058, 0.062, 0.0)], 10
    )
    for f in bm_lo.faces:
        f.material_index = 0
    for slot_i, (x0, x1, y0, y1, z0, z1, bev) in (
        (1, (-0.046, 0.046, -0.062, 0.164, -0.432, -0.370, 0.018)),
        (2, (-0.048, 0.048, -0.066, 0.168, -0.452, -0.428, 0.008)),
    ):
        bm_s = bmesh.new()
        _add_beveled_box_to_bm(bm_s, x0, x1, y0, y1, z0, z1, bevel=bev)
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        vmap = {v.index: bm_lo.verts.new(v.co) for v in bm_s.verts}
        for f in bm_s.faces:
            nf = bm_lo.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = slot_i
        bm_s.free()
    me_lo = bpy.data.meshes.new(f"{AREA}_shared_lower_leg_me")
    bm_lo.to_mesh(me_lo); bm_lo.free()
    me_lo.materials.append(mats["trouser"])
    me_lo.materials.append(mats["shoe_dark"])
    me_lo.materials.append(mats["sneaker_sole"])
    me_lo.polygons.foreach_set("use_smooth", [True] * len(me_lo.polygons))
    me_lo.update()
    shared["lower_leg"] = me_lo

    # 4. Shared left sleeve meshes (plain & with tote bag; slot 0: OBJECT -> sleeve_mat, slot 1: DATA -> bag)
    for key, has_bag in (("armL_plain", False), ("armL_bag", True)):
        bm_a = bmesh.new()
        pts = (
            [(0.0, 0.0, 0.0), (-0.048, -0.028, -0.25), (-0.032, 0.075, -0.47)]
            if has_bag else
            [(0.0, 0.0, 0.0), (-0.044, -0.022, -0.26), (-0.018, 0.088, -0.47)]
        )
        _add_tube_to_bm(bm_a, pts, 0.048, segs=8)
        sh_l = bmesh.ops.create_uvsphere(bm_a, u_segments=10, v_segments=8, radius=0.054)
        bmesh.ops.translate(bm_a, vec=(+0.012, 0.0, +0.008), verts=sh_l["verts"])
        bmesh.ops.recalc_face_normals(bm_a, faces=bm_a.faces)
        for f in bm_a.faces:
            f.material_index = 0
        if has_bag:
            bm_b = bmesh.new()
            _add_beveled_box_to_bm(bm_b, -0.095, 0.012, -0.05, 0.22, -0.78, -0.49, bevel=0.022)
            m_b = Matrix.Rotation(math.radians(4.0), 4, "X") @ Matrix.Rotation(math.radians(6.0), 4, "Y")
            bmesh.ops.transform(bm_b, matrix=m_b, verts=bm_b.verts)
            bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
            vmap = {v.index: bm_a.verts.new(v.co) for v in bm_b.verts}
            for f in bm_b.faces:
                nf = bm_a.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index = 1
            bm_b.free()
        me_a = bpy.data.meshes.new(f"{AREA}_shared_{key}_me")
        bm_a.to_mesh(me_a); bm_a.free()
        me_a.materials.append(mats["charcoal_shell"])
        if has_bag:
            me_a.materials.append(mats["bag"])
        me_a.polygons.foreach_set("use_smooth", [True] * len(me_a.polygons))
        me_a.update()
        shared[key] = me_a

    return shared


def _build_human_head_sculpt(name, col, skin_mat, brow_mat, parent, detailed_face=False):
    """Sculpts a natural human head (oval cranium, subtle jaw/chin taper, ears, nose bridge)
    with optional brow/eye detail for recognizable warm-lit vendors and profiled customers!"""
    bm_h = bmesh.new()
    u_seg, v_seg = (28, 22) if detailed_face else (14, 10)
    bmesh.ops.create_uvsphere(bm_h, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    for v in bm_h.verts:
        x, y, z = v.co
        # Taper lower third gently into jaw & chin; slightly fuller occiput in back
        jaw = 0.80 + 0.22 * max(0.0, (z + 1.0) * 0.5)
        sx = 0.078 * jaw
        sy = 0.094 * (1.03 if y < 0 else (0.94 + 0.06 * max(0.0, z)))
        sz = 0.106
        # Gentle natural nose bridge (no protruding bright/red clown-nose dot!)
        nose = 0.009 * math.exp(-((x / 0.25) ** 2 + ((z + 0.06) / 0.28) ** 2)) if y > 0.55 else 0.0
        # Subtle brow ridge
        brow = 0.005 * math.exp(-(((z - 0.24) / 0.14) ** 2)) if y > 0.50 else 0.0
        v.co = Vector((x * sx, y * sy + nose + brow + 0.010, z * sz + 0.132))
    # Subtle sculpted ears on left & right sides
    for ex in (-0.076, +0.076):
        ret = bmesh.ops.create_uvsphere(bm_h, u_segments=8, v_segments=6, radius=1.0)
        bmesh.ops.scale(bm_h, vec=(0.011, 0.018, 0.028), verts=ret["verts"])
        bmesh.ops.translate(bm_h, vec=(ex, -0.006, 0.128), verts=ret["verts"])
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    me_h = bpy.data.meshes.new(name + "_head_me")
    bm_h.to_mesh(me_h); bm_h.free()
    oh = bpy.data.objects.new(name + "_head", me_h)
    oh.data.materials.append(skin_mat)
    set_smooth(oh); col.objects.link(oh); oh.parent = parent

    if detailed_face and brow_mat is not None:
        # Subtle dark eyes & natural eyebrows (NO cartoonish smile tube!)
        bm_f = bmesh.new()
        for ex in (-0.027, +0.027):
            r_eye = bmesh.ops.create_uvsphere(bm_f, u_segments=8, v_segments=6, radius=1.0)
            bmesh.ops.scale(bm_f, vec=(0.009, 0.005, 0.005), verts=r_eye["verts"])
            bmesh.ops.translate(bm_f, vec=(ex, +0.094, 0.140), verts=r_eye["verts"])
            _add_tube_to_bm(bm_f, [(ex - 0.015, +0.093, 0.155), (ex, +0.097, 0.159), (ex + 0.015, +0.092, 0.154)], 0.0032, segs=5)
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        me_f = bpy.data.meshes.new(name + "_facefeat_me")
        bm_f.to_mesh(me_f); bm_f.free()
        of = bpy.data.objects.new(name + "_facefeat", me_f)
        of.data.materials.append(brow_mat)
        set_smooth(of); col.objects.link(of); of.parent = parent
    return oh


def _build_realistic_vendor_head(name, col, skin_mat, brow_mat, parent):
    """High-resolution anatomically sculpted East Asian human head for hero hawker vendors (Round 9):
    - Smooth oval cranium (48x36) with gentle forehead, sculpted brow ridge, softly recessed orbital
      eye sockets, natural East Asian cheekbones, defined nose bridge & soft tip, subtle philtrum/lips,
      tapered jaw & rounded chin, and naturally tucked anatomical ears!
    - Subtle recessed downward-gazing dark eyes & arched eyebrows (ZERO PS2 helmet/mannequin look!)."""
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=48, v_segments=36, radius=1.0)
    for v in bm_h.verts:
        x, y, z = v.co
        # Base anatomical cranium & jaw taper (narrower graceful jaw/chin, fuller upper cranium/occiput)
        t_up = (z + 1.0) * 0.5  # 0 at chin, 1 at crown
        jaw_taper = 0.64 + 0.38 * (t_up ** 0.62)
        if z < -0.55:
            # Rounded natural chin convergence
            jaw_taper *= 0.90 + 0.10 * ((z + 1.0) / 0.45)
        sx = 0.077 * jaw_taper
        sy = 0.095 * (1.04 if y < 0 else (0.90 + 0.10 * (t_up ** 0.8)))
        sz = 0.110

        # Sculpted facial planes on front hemisphere (y > 0) — deeper natural brow/eye/cheekbone shadow planes!
        dy_f = 0.0
        dx_f = 0.0
        if y > 0.16:
            fw = min(1.0, (y - 0.16) / 0.42)
            # Clear sculpted brow ridge overhang casting natural shadow over eye sockets (z ~ +0.27)
            brow = 0.0085 * math.exp(-(((z - 0.27) / 0.11) ** 2)) * math.exp(-((x / 0.68) ** 2))
            # Deeper naturally recessed orbital eye sockets (|x| ~ 0.35, z ~ +0.10) -> realistic eye shadow!
            sock = -0.0115 * (
                math.exp(-(((abs(x) - 0.35) / 0.20) ** 2 + ((z - 0.10) / 0.14) ** 2))
            )
            # Defined East Asian cheekbones + subtle buccal hollow beneath cheekbone (breaks clay-doll sphere!)
            cheek = 0.0072 * math.exp(-(((abs(x) - 0.60) / 0.25) ** 2 + ((z + 0.10) / 0.18) ** 2))
            hollow = -0.0042 * math.exp(-(((abs(x) - 0.50) / 0.22) ** 2 + ((z + 0.34) / 0.18) ** 2))
            dx_f = 0.0046 * math.copysign(1.0, x) * math.exp(-(((abs(x) - 0.66) / 0.24) ** 2 + ((z + 0.08) / 0.20) ** 2)) * fw
            # Sculpted nose bridge tapering smoothly down to soft nasal tip & subtle nasolabial plane
            nose_bridge = 0.0125 * math.exp(-((x / 0.14) ** 2)) * math.exp(-(((z + 0.03) / 0.24) ** 2))
            nose_tip = 0.0082 * math.exp(-((x / 0.17) ** 2 + ((z + 0.22) / 0.11) ** 2))
            # Subtle upper & lower lip contour + soft chin prominence
            lips = 0.0048 * math.exp(-((x / 0.25) ** 2 + ((z + 0.47) / 0.09) ** 2))
            chin = 0.0062 * math.exp(-((x / 0.27) ** 2 + ((z + 0.78) / 0.16) ** 2))
            dy_f = fw * (brow + sock + cheek + hollow + nose_bridge + nose_tip + lips + chin)

        # Gentle hollow beneath cheekbones/jaw transition
        v.co = Vector((x * sx + dx_f, y * sy + dy_f + 0.010, z * sz + 0.132))

    # Subtle anatomically angled ears tucked close to sides of head
    for side in (-1.0, +1.0):
        ret = bmesh.ops.create_uvsphere(bm_h, u_segments=12, v_segments=10, radius=1.0)
        m_ear = (
            Matrix.Translation((side * 0.075, -0.007, 0.126))
            @ Matrix.Rotation(math.radians(-side * 12.0), 4, "Z")
            @ Matrix.Rotation(math.radians(8.0), 4, "X")
            @ Matrix.Diagonal((0.010, 0.017, 0.028, 1.0))
        )
        bmesh.ops.transform(bm_h, matrix=m_ear, verts=ret["verts"])

    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    me_h = bpy.data.meshes.new(name + "_head_me")
    bm_h.to_mesh(me_h); bm_h.free()
    oh = bpy.data.objects.new(name + "_head", me_h)
    oh.data.materials.append(skin_mat)
    set_smooth(oh); col.objects.link(oh); oh.parent = parent

    # Softly recessed downward-gazing Asian eyes (dark irises + shadowed upper eyelid crease) & natural brows
    if brow_mat is not None:
        bm_f = bmesh.new()
        for side in (-1.0, +1.0):
            ex = side * 0.027
            # Subtle dark eye recessed cleanly inside orbital socket
            r_eye = bmesh.ops.create_uvsphere(bm_f, u_segments=10, v_segments=8, radius=1.0)
            bmesh.ops.scale(bm_f, vec=(0.0085, 0.0045, 0.0042), verts=r_eye["verts"])
            bmesh.ops.translate(bm_f, vec=(ex, +0.088, 0.138), verts=r_eye["verts"])
            # Soft curved upper eyelid shadow line
            _add_tapered_tube_to_bm(
                bm_f,
                [(ex - side * 0.011, +0.089, 0.140), (ex, +0.092, 0.143), (ex + side * 0.011, +0.086, 0.139)],
                [0.0014, 0.0022, 0.0014], segs=6, cap_ends=True
            )
            # Natural gently tapered arched eyebrow hugging the brow ridge
            _add_tapered_tube_to_bm(
                bm_f,
                [(ex - side * 0.015, +0.091, 0.155), (ex + side * 0.002, +0.094, 0.159), (ex + side * 0.017, +0.086, 0.153)],
                [0.0022, 0.0030, 0.0016], segs=6, cap_ends=True
            )
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        me_f = bpy.data.meshes.new(name + "_facefeat_me")
        bm_f.to_mesh(me_f); bm_f.free()
        of = bpy.data.objects.new(name + "_facefeat", me_f)
        of.data.materials.append(brow_mat)
        set_smooth(of); col.objects.link(of); of.parent = parent
    return oh


def _build_layered_asian_short_hair(name, col, pivot, hair_mat, seed=0.0):
    """Soft, natural, realistic East Asian short hair volume (Round 12 — KILLS SPIKY PLASTIC BANG TUBES!):
    - Replaces chunky spiky forehead tubes with a continuous, softly feathered organic hair volume
      with natural side-swept forehead contour, soft crown fullness, and cleanly tapered nape/temples!
    - Zero floating glossy plastic spikes catching harsh bulb glare — reads 100% naturally behind steam."""
    bm = bmesh.new()
    n_u = 48
    n_v = 18
    rows = []
    for j in range(n_v):
        t = j / (n_v - 1)  # 0 at crown apex, 1 at tapered hairline
        row = []
        for k in range(n_u):
            a = k * math.tau / n_u
            c, s = math.cos(a), math.sin(a)
            # Front forehead opening (s > 0): soft natural side-swept forehead hairline!
            front = max(0.0, min(1.0, (s + 0.08) * 1.40))
            front = front * front * (3.0 - 2.0 * front)
            # Soft asymmetric side-part sweep across brow
            part_notch = 0.010 * math.exp(-(((a - (0.5 * math.pi + 0.34)) / 0.26) ** 2))
            side_sweep = -0.010 * math.exp(-(((a - (0.5 * math.pi - 0.18)) / 0.36) ** 2))
            # Natural ear cutout so ears remain subtly visible
            ear_lift = 0.032 * math.exp(-(((abs(c) - 0.96) / 0.24) ** 2 + ((s + 0.06) / 0.34) ** 2))
            feather = 0.004 * math.sin(7.0 * a + seed) + 0.0025 * math.cos(13.0 * a - seed)

            z_back = 0.082
            z_front = 0.166 + part_notch + side_sweep
            z_bot = z_back + (z_front - z_back) * front + ear_lift + feather
            z_top = 0.250
            z = z_top - (z_top - z_bot) * (t ** 1.36)

            zn = max(-0.96, min(0.99, (z - 0.132) / 0.118))
            r_ell = math.sqrt(max(0.006, 1.0 - zn * zn))
            # Softer realistic hair volume (+8..15mm off scalp, softly tapered at hairline!)
            thick = 0.0085 + 0.0075 * max(0.0, zn) + 0.0045 * max(0.0, s) * (1.0 - 0.55 * t)
            edge_tuck = 1.0 - 0.055 * (t ** 3.0)
            strand = (
                1.0
                + 0.022 * math.sin(14.0 * a + 4.0 * t + seed)
                + 0.014 * math.cos(23.0 * a - 3.5 * t + seed * 0.7)
            )
            rx = (0.078 * r_ell + thick) * edge_tuck * strand
            ry = (0.097 * r_ell + thick) * edge_tuck * strand
            x = c * rx
            y = s * ry + 0.009
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)

    for j in range(n_v - 1):
        for k in range(n_u):
            k2 = (k + 1) % n_u
            bm.faces.new((rows[j][k], rows[j][k2], rows[j + 1][k2], rows[j + 1][k]))
    bmesh.ops.contextual_create(bm, geom=rows[0])

    # Subtle tapered sideburns only (smoothly integrated, zero spiky forehead bangs!)
    for side in (-1.0, +1.0):
        sb_pts = [
            (side * 0.077, +0.020, 0.166),
            (side * 0.075, +0.017, 0.142),
            (side * 0.071, +0.015, 0.118),
        ]
        _add_tapered_tube_to_bm(bm, sb_pts, [(0.006, 0.010), (0.0045, 0.008), (0.002, 0.004)], segs=6)

    return _finish_form(name + "_hair", col, pivot, hair_mat, bm)


def build_hawker_vendor(col, mats, tag, x, y, face_deg, frames, phase=0.0, wear_cap=False, scale=1.0):
    """Realistic organic human Hong Kong street-food vendor (Round 9 — ZERO PS2 mannequin/helmet/stick arms!):
    - Anatomically sculpted East Asian human head (brow ridge, orbital sockets, cheekbones, nose, jaw, ears)
      with warm SSS skin (0.58, 0.37, 0.25, Subsurface=0.40, Rough=0.48, Coat=0.12) & subtle facial tone zones
    - Snug layered natural Asian short haircut with parted front bangs & tapered sideburns (NO helmet sphere!)
    - Continuous smooth organic neck -> rounded sloping shoulders -> slightly hunched-forward chef torso
      wearing a soft draped dark collared work shirt & curved canvas apron (NO boxy vest shoulder blocks!)
    - Anatomically tapered draped sleeves & realistic forearms gripping stainless ladle/tongs over the pots."""
    gz = ground.z(x, y)
    vskin = mats["vendor_skin"]
    vhair = mats["vendor_hair"]
    root = bpy.data.objects.new(f"{AREA}_vendor_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(face_deg))
    if scale != 1.0:
        root.scale = (scale, scale, scale)
    col.objects.link(root)

    # Grounded legs & dark work shoes
    for side, sx in (("L", -0.095), ("R", +0.095)):
        _build_lathed_ellipsoid(
            f"{AREA}_vendor_{tag}_leg_{side}", col,
            [(0.04, 0.056, 0.060, 0.0), (0.45, 0.068, 0.072, 0.0), (0.86, 0.080, 0.084, 0.0)],
            14, mats["trouser"], root, fold_amp=0.035, fold_seed=phase + sx
        ).location = (sx, 0.0, 0.0)
        bkit.add_box(f"{AREA}_vendor_{tag}_boot_{side}", col, sx - 0.048, sx + 0.048, -0.06, 0.14, 0.0, 0.07, mats["shoe_dark"], bevel=0.018).parent = root

    # Upper torso pivot (natural slight culinary hunch leaning gently toward steaming pots)
    tp = bpy.data.objects.new(f"{AREA}_vendor_{tag}_torso_piv", None)
    tp.location = (0.0, 0.0, 0.88)
    col.objects.link(tp); tp.parent = root

    # 1. Smooth organic hunched-forward shirt torso with natural rounded sloping shoulders (36x18 rings!)
    bm_t = bmesh.new()
    segs_t = 36
    # (z, rx, ry_back, ry_front, y_center) -> gentle anatomical shoulder slope from neck (z=0.55) to rounded deltoids (z=0.39)
    torso_profile = [
        (-0.10, 0.176, 0.118, 0.122, -0.004),
        ( 0.04, 0.170, 0.112, 0.116, -0.002),
        ( 0.18, 0.178, 0.116, 0.122,  0.002),
        ( 0.30, 0.194, 0.120, 0.124,  0.006),
        ( 0.38, 0.204, 0.116, 0.118,  0.010),  # soft rounded human shoulders (gentle forward hunch!)
        ( 0.44, 0.184, 0.108, 0.108,  0.012),  # smooth trapezius taper (ZERO boxy vest shelf!)
        ( 0.49, 0.132, 0.096, 0.094,  0.013),  # organic neck-shoulder slope
        ( 0.535, 0.084, 0.080, 0.078, 0.012),  # soft open shirt collar base
    ]
    t_rings = []
    for ri, (tz, rx, ryb, ryf, yc) in enumerate(torso_profile):
        ring = []
        u_h = ri / float(len(torso_profile) - 1)
        cloth_w = math.sin(math.pi * min(1.0, u_h / 0.92))
        for s in range(segs_t):
            a = math.tau * s / segs_t
            ca, sa = math.cos(a), math.sin(a)
            ry = ryf if sa >= 0.0 else ryb
            # Natural soft cotton shirt drape folds across chest, back & waist
            drape = 1.0 + 0.032 * cloth_w * (
                0.55 * math.sin(4.0 * a + phase + 0.6 * u_h)
                + 0.30 * math.cos(7.0 * a - phase * 1.2)
                + 0.15 * math.sin(11.0 * a + u_h * 3.0)
            )
            # Soft downward shoulder rounding at outer +X/-X (natural relaxed human posture!)
            sh_drop = -0.018 * (ca * ca) * max(0.0, (u_h - 0.45) / 0.55)
            ring.append(bm_t.verts.new((rx * drape * ca, yc + ry * drape * sa, tz + sh_drop)))
        t_rings.append(ring)
    for ri in range(len(t_rings) - 1):
        for s in range(segs_t):
            s2 = (s + 1) % segs_t
            bm_t.faces.new((t_rings[ri][s], t_rings[ri][s2], t_rings[ri + 1][s2], t_rings[ri + 1][s]))
    bmesh.ops.contextual_create(bm_t, geom=t_rings[0])
    bmesh.ops.contextual_create(bm_t, geom=t_rings[-1])
    _finish_form(f"{AREA}_vendor_{tag}_torso", col, tp, mats["vendor_shirt"], bm_t)

    # 2. Soft curved folded open-neck work shirt collar (organic draped cloth — ZERO rectangular armor slabs!)
    bm_col = bmesh.new()
    col_rings = [
        (0.505, 0.104, 0.094, 0.010),
        (0.538, 0.088, 0.084, 0.012),
        (0.562, 0.076, 0.074, 0.013),
    ]
    c_grid = []
    for ri, (cz, crx, cry, cyc) in enumerate(col_rings):
        row = []
        for s in range(24):
            a = math.tau * s / 24
            ca, sa = math.cos(a), math.sin(a)
            # Soft open V-dip at front throat (+Y) so natural warm skin throat/neck shows organically!
            v_dip = -0.042 * (max(0.0, sa) ** 2.4) * (ri / 2.0)
            flare = 1.0 + 0.08 * (1.0 - ri / 2.0) * max(0.0, sa)
            row.append(bm_col.verts.new((crx * flare * ca, cyc + cry * flare * sa, cz + v_dip)))
        c_grid.append(row)
    for ri in range(len(c_grid) - 1):
        for s in range(24):
            s2 = (s + 1) % 24
            bm_col.faces.new((c_grid[ri][s], c_grid[ri][s2], c_grid[ri + 1][s2], c_grid[ri + 1][s]))
    _solidify_bm(bm_col, 0.005)
    _finish_form(f"{AREA}_vendor_{tag}_collar", col, tp, mats["vendor_collar"], bm_col)

    # 3. Soft organic draped curved canvas apron hugging chest & waist (thin natural fabric, NO boxy vest!)
    bm_ap = bmesh.new()
    ap_rows = [
        (-0.34, 64.0, 0.188, 0.136, -0.002),
        (-0.14, 62.0, 0.184, 0.130, -0.001),
        (+0.04, 58.0, 0.180, 0.126, +0.002),
        (+0.18, 46.0, 0.184, 0.128, +0.005),
        (+0.31, 34.0, 0.186, 0.126, +0.009),
        (+0.39, 28.0, 0.178, 0.120, +0.011),
    ]
    n_ap = 18
    ap_grid = []
    for ri, (az, ha_deg, arx, ary, ayc) in enumerate(ap_rows):
        row = []
        ha = math.radians(ha_deg)
        for si in range(n_ap + 1):
            u = si / n_ap
            ang = math.pi * 0.5 + (u - 0.5) * 2.0 * ha
            drape = 1.0 + 0.022 * math.sin(4.0 * u * math.pi + phase) * (1.0 - ri / len(ap_rows))
            row.append(bm_ap.verts.new((arx * drape * math.cos(ang), ayc + ary * drape * math.sin(ang), az)))
        ap_grid.append(row)
    for ri in range(len(ap_grid) - 1):
        for si in range(n_ap):
            bm_ap.faces.new((ap_grid[ri][si], ap_grid[ri][si + 1], ap_grid[ri + 1][si + 1], ap_grid[ri + 1][si]))
    _solidify_bm(bm_ap, 0.004)
    _finish_form(f"{AREA}_vendor_{tag}_apron", col, tp, mats["vendor_apron"], bm_ap)

    # Soft slim flat woven apron neck strap, waist tie, front apron pocket & folded cream kitchen towel!
    bm_st = bmesh.new()
    for side in (-1.0, +1.0):
        _add_ribbon_strap_to_bm(bm_st, [
            (0.086 * side, 0.118, 0.386), (0.080 * side, 0.104, 0.452),
            (0.074 * side, 0.056, 0.514), (0.060 * side, -0.032, 0.528), (0.0, -0.068, 0.520),
        ], width=0.018, thick=0.004)
        _add_ribbon_strap_to_bm(bm_st, [
            (0.158 * side, 0.072, 0.042), (0.178 * side, 0.002, 0.036),
            (0.162 * side, -0.078, 0.030), (0.082 * side, -0.118, 0.026), (0.010 * side, -0.122, 0.024),
        ], width=0.016, thick=0.004)
    # Stitched front apron bib pocket
    _add_beveled_box_to_bm(bm_st, -0.082, 0.082, 0.126, 0.140, 0.070, 0.195, bevel=0.005)
    _finish_form(f"{AREA}_vendor_{tag}_apron_straps", col, tp, mats["vendor_apron"], bm_st)

    # Folded cream kitchen cloth towel tucked casually over left waist tie (authentic HK hawker detail!)
    bm_tw = bmesh.new()
    _add_ribbon_strap_to_bm(bm_tw, [
        (-0.135, 0.088, 0.048), (-0.152, 0.078, -0.025), (-0.148, 0.066, -0.120), (-0.142, 0.060, -0.195),
    ], width=0.074, thick=0.014)
    _finish_form(f"{AREA}_vendor_{tag}_towel", col, tp, mats["vendor_towel"], bm_tw)

    # 4. Smooth continuous anatomical neck -> realistic sculpted East Asian head + snug layered short hair!
    hp = bpy.data.objects.new(f"{AREA}_vendor_{tag}_head_piv", None)
    hp.location = (0.0, 0.018, 0.542)
    col.objects.link(hp); hp.parent = tp
    _build_lathed_ellipsoid(
        f"{AREA}_vendor_{tag}_neck", col,
        [(-0.045, 0.068, 0.064, -0.004), (0.008, 0.055, 0.056, -0.002),
         (0.048, 0.050, 0.053, 0.002), (0.088, 0.052, 0.056, 0.005)],
        18, vskin, hp
    )
    _build_realistic_vendor_head(f"{AREA}_vendor_{tag}", col, vskin, mats["brow_eye"], hp)
    _build_layered_asian_short_hair(f"{AREA}_vendor_{tag}", col, hp, vhair, seed=phase)

    if wear_cap:
        # Curved authentic Hong Kong hawker peaked cap (stitched crown + softly curved brim visor!)
        _build_lathed_ellipsoid(
            f"{AREA}_vendor_{tag}_cap", col,
            [(0.164, 0.086, 0.102, +0.008), (0.206, 0.085, 0.100, +0.010),
             (0.242, 0.062, 0.072, +0.008), (0.256, 0.026, 0.030, +0.004)],
            20, mats["vendor_cap"], hp
        )
        bm_br = bmesh.new()
        n_bu, n_bv = 14, 5
        b_grid = []
        for iv in range(n_bv):
            tv = iv / (n_bv - 1)
            row = []
            for iu in range(n_bu):
                tu = (iu / (n_bu - 1)) * 2.0 - 1.0  # -1..+1 across brim width
                ang = tu * math.radians(62.0)
                r_b = 0.084 + 0.074 * tv * math.cos(tu * 0.72)
                bx = r_b * math.sin(ang) * 0.94
                by = 0.014 + r_b * math.cos(ang)
                bz = 0.170 - 0.016 * tv - 0.012 * (tu * tu) * tv
                row.append(bm_br.verts.new((bx, by, bz)))
            b_grid.append(row)
        for iv in range(n_bv - 1):
            for iu in range(n_bu - 1):
                bm_br.faces.new((b_grid[iv][iu], b_grid[iv][iu + 1], b_grid[iv + 1][iu + 1], b_grid[iv + 1][iu]))
        _solidify_bm(bm_br, 0.005)
        _finish_form(f"{AREA}_vendor_{tag}_brim", col, hp, mats["vendor_cap"], bm_br)

    # 5. Natural Bent Sleeves with Rolled Cuffs + Tapered Forearms + Wrists + Sculpted Hands + Serving Tongs/Ladle!
    def _add_sculpted_hand_to_bm(bm, wrist_pos, fwd_dir, side_sign=1.0, curl=1.0):
        """Sculpts a natural human hand (palm, thumb, 4 curled fingers) at wrist_pos (NO round sphere blobs!)."""
        w = Vector(wrist_pos)
        fwd = Vector(fwd_dir).normalized()
        up = Vector((0.0, 0.0, 1.0))
        lat = fwd.cross(up).normalized() * side_sign
        up = lat.cross(fwd).normalized()
        # Tapered palm block
        p_mid = w + fwd * 0.036
        m_palm = Matrix.Translation(p_mid) @ Matrix.Diagonal((0.034, 0.040, 0.022, 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0, matrix=m_palm)
        # 4 curled fingers gripping tongs/cup
        for fi, off_l in enumerate((-0.021, -0.007, +0.007, +0.020)):
            flen = 0.044 if fi in (1, 2) else 0.038
            p0 = w + fwd * 0.056 + lat * off_l + up * 0.004
            p1 = p0 + fwd * (flen * 0.55) - up * (0.016 * curl)
            p2 = p1 + fwd * (flen * 0.30) - up * (0.024 * curl)
            _add_tapered_tube_to_bm(bm, [p0, p1, p2], [0.0075, 0.0068, 0.0055], segs=6)
        # Opposed thumb closing over grip
        t0 = w + fwd * 0.024 - lat * 0.024 - up * 0.004
        t1 = t0 + fwd * 0.026 - lat * 0.012 - up * 0.008 * curl
        t2 = t1 + fwd * 0.018 + lat * 0.008 - up * 0.010 * curl
        _add_tapered_tube_to_bm(bm, [t0, t1, t2], [0.009, 0.008, 0.0065], segs=6)

    # Right arm (natural relaxed slightly downward working arm posture over the steaming curry fishball vat!)
    arm_r = bpy.data.objects.new(f"{AREA}_vendor_{tag}_armR_piv", None)
    arm_r.location = (0.184, 0.012, 0.382)
    col.objects.link(arm_r); arm_r.parent = tp
    bm_ar = bmesh.new()
    _add_tapered_tube_to_bm(
        bm_ar,
        [(-0.022, -0.004, +0.014), (0.006, 0.020, -0.068), (0.020, 0.058, -0.168),
         (0.022, 0.080, -0.206), (0.022, 0.090, -0.218)],
        [(0.062, 0.058), (0.056, 0.054), (0.052, 0.050), (0.058, 0.056), (0.050, 0.048)],
        segs=14, fold_amp=0.052, seed=phase
    )
    _finish_form(f"{AREA}_vendor_{tag}_armR", col, arm_r, mats["vendor_shirt"], bm_ar)

    # Natural relaxed downward-angled right forearm -> wrist -> hand gripping stainless tongs/ladle over pots!
    bm_fr = bmesh.new()
    _add_tapered_tube_to_bm(
        bm_fr,
        [(0.020, 0.078, -0.204), (0.008, 0.144, -0.258), (-0.024, 0.228, -0.294),
         (-0.056, 0.302, -0.316), (-0.070, 0.334, -0.324)],
        [(0.041, 0.039), (0.040, 0.038), (0.034, 0.031), (0.026, 0.022), (0.024, 0.020)],
        segs=12
    )
    _add_sculpted_hand_to_bm(bm_fr, (-0.070, 0.334, -0.324), (-0.28, 0.88, -0.34), side_sign=1.0, curl=1.15)
    _finish_form(f"{AREA}_vendor_{tag}_foreR", col, arm_r, vskin, bm_fr)

    # Realistic Stainless-Steel V-Spring Serving Tongs + Slotted Fishball Scoop working over the steaming pots!
    bm_ld = bmesh.new()
    _add_tapered_tube_to_bm(
        bm_ld,
        [(-0.056, 0.304, -0.314), (-0.092, 0.400, -0.362), (-0.128, 0.494, -0.422), (-0.142, 0.526, -0.448)],
        [(0.004, 0.008), (0.004, 0.008), (0.004, 0.010), (0.005, 0.014)], segs=8
    )
    _add_tapered_tube_to_bm(
        bm_ld,
        [(-0.056, 0.304, -0.314), (-0.098, 0.396, -0.382), (-0.134, 0.488, -0.446), (-0.144, 0.520, -0.460)],
        [(0.004, 0.008), (0.004, 0.008), (0.004, 0.010), (0.005, 0.014)], segs=8
    )
    bowl = bmesh.ops.create_uvsphere(bm_ld, u_segments=10, v_segments=6, radius=1.0)
    bmesh.ops.scale(bm_ld, vec=(0.036, 0.042, 0.014), verts=bowl["verts"])
    bmesh.ops.translate(bm_ld, vec=(-0.146, 0.534, -0.456), verts=bowl["verts"])
    _finish_form(f"{AREA}_vendor_{tag}_ladle", col, arm_r, mats["ladle_steel"], bm_ld)

    # Left arm: natural relaxed downward elbow tucked close to torso -> forearm gently steadying serving cup low over pot!
    bm_al = bmesh.new()
    _add_tapered_tube_to_bm(
        bm_al,
        [(-0.166, 0.008, 0.398), (-0.184, 0.022, 0.308), (-0.186, 0.062, 0.204),
         (-0.168, 0.122, 0.138), (-0.140, 0.172, 0.114), (-0.132, 0.184, 0.110)],
        [(0.062, 0.058), (0.056, 0.054), (0.052, 0.050), (0.047, 0.044), (0.050, 0.046), (0.040, 0.037)],
        segs=14, fold_amp=0.052, seed=phase + 1.4
    )
    _finish_form(f"{AREA}_vendor_{tag}_armL", col, tp, mats["vendor_shirt"], bm_al)

    bm_fl = bmesh.new()
    _add_tapered_tube_to_bm(
        bm_fl,
        [(-0.136, 0.178, 0.110), (-0.100, 0.226, 0.102), (-0.074, 0.250, 0.098)],
        [(0.033, 0.030), (0.026, 0.022), (0.023, 0.019)],
        segs=12
    )
    _add_sculpted_hand_to_bm(bm_fl, (-0.074, 0.250, 0.098), (0.55, 0.80, -0.05), side_sign=-1.0, curl=1.25)
    _finish_form(f"{AREA}_vendor_{tag}_foreL", col, tp, vskin, bm_fl)

    # Muted paper fishball serving cup held low & naturally in left hand behind the rising steam!
    bm_cup = bmesh.new()
    bmesh.ops.create_cone(bm_cup, cap_ends=True, cap_tris=False, segments=14, radius1=0.030, radius2=0.041, depth=0.086)
    bmesh.ops.translate(bm_cup, vec=(-0.034, 0.284, 0.108), verts=bm_cup.verts)
    _finish_form(f"{AREA}_vendor_{tag}_cup", col, tp, mats["paper_cup"], bm_cup)

    # Collapse vendor subparts cleanly into 4 multi-material pivot meshes (+ root Empty = 5 objects total!)
    hp = _collapse_to_pivot_mesh(col, hp, mesh_name=f"{AREA}_vendor_{tag}_head")
    arm_r = _collapse_to_pivot_mesh(col, arm_r, mesh_name=f"{AREA}_vendor_{tag}_armR")
    tp = _collapse_to_pivot_mesh(col, tp, exclude_objs={hp, arm_r}, mesh_name=f"{AREA}_vendor_{tag}_torso")
    _collapse_to_pivot_mesh(col, root, exclude_objs={tp}, keep_root_empty=True, mesh_name=f"{AREA}_vendor_{tag}_legs")

    # Absorbed natural serving posture: gentle forward hunch + downward gaze veiled behind billowing cream steam!
    t_rx, h_rx, h_rz, a_rx, a_rz = [], [], [], [], []
    lean_base = -9.5 if tag == "stall2" else -7.5
    head_base = -14.5 if tag == "stall2" else -10.5
    head_yaw_base = +14.0 if tag == "stall2" else 0.0
    for f in frames:
        t = (f - 1) / L.FPS
        s1 = math.sin(1.4 * t + phase)
        s2 = math.cos(0.65 * t + phase * 1.3)
        t_rx.append(math.radians(lean_base) + math.radians(1.4) * s2)
        h_rx.append(math.radians(head_base) + math.radians(2.2) * s2)
        h_rz.append(math.radians(head_yaw_base) + math.radians(5.5) * math.sin(0.45 * t + phase))
        a_rx.append(0.10 * s1)
        a_rz.append(0.11 * math.cos(1.4 * t + phase))
    bake_fcurves(tp, "rotation_euler", frames, [(0, t_rx)])
    bake_fcurves(hp, "rotation_euler", frames, [(0, h_rx), (2, h_rz)])
    bake_fcurves(arm_r, "rotation_euler", frames, [(0, a_rx), (2, a_rz)])


def _finish_form(name, col, parent, mat, bm):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.parent = parent
    set_smooth(obj)
    return obj


def _soft_form(name, col, parent, mat, center, radii):
    bm = bmesh.new()
    matrix = Matrix.Translation(center) @ Matrix.Diagonal((*radii,1))
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1, matrix=matrix)
    return _finish_form(name, col, parent, mat, bm)


def _hair_profile(name, col, pivot, mat, long, seed, hood=False):
    """Natural dark hair (or draped hood) — for long=True (e.g. h2_0 under plaid umbrella!),
    cascades cleanly in layered dark hair locks below the umbrella rim onto the shoulders!"""
    bm = bmesh.new()
    n = 52
    previous = None
    for j in range(20):
        t = j / 19
        row = []
        for k in range(n):
            a = k * math.tau / n
            c, s = math.cos(a), math.sin(a)
            front = max(0.0, min(1.0, (s + (.16 if hood else .12)) * 1.35))
            front = front * front * (3 - 2 * front)
            fringe = .012 * math.sin(5 * a + seed) + .005 * math.cos(13 * a)
            # For long=True, cascade smoothly down onto the upper shoulders (-0.175) right beneath the plaid umbrella!
            bottom = (-.175 if long else (-.105 if hood else .052)) + fringe
            bottom += ((.160 if not hood else .200) - bottom) * front
            z = .254 - (.254 - bottom) * t ** 1.45
            depth = max(0.0, (z - .140) / .118)
            vol = math.sqrt(max(.008, 1.0 - depth ** 2))
            vol *= (1.03 if not hood else 1.08) + .022 * math.sin(20 * a + 7 * t + seed) + .012 * math.sin(31 * a - 5 * t)
            vol *= 1.0 + (.18 if hood else 0.0) + max(0.0, .078 - z) * (.72 if long else -.65)
            x = c * (.098 if hood else .087) * vol + .005 * t * math.cos(5 * t + seed)
            y = s * (.116 if hood else .104) * vol - (.008 if hood else .000) - (.22 if long else .16) * max(0.0, .10 - z)
            row.append(bm.verts.new((x, y, z + (.024 if hood else .002))))
        if previous:
            for k in range(n):
                bm.faces.new((previous[k - 1], previous[k], row[k], row[k - 1]))
        else:
            bm.faces.new(row)
        previous = row
    edge = [tuple(v.co) for v in previous]
    if long and not hood:
        # Layered cascading dark hair lock strands draping over shoulders & nape cleanly above backpack (User Crop!)
        rng = random.Random(int(seed * 1000) + 77)
        for i in range(18):
            # Fan across back & both sides (-1.05*pi .. +0.05*pi, visible right below plaid umbrella rim!)
            ang = math.pi + (i / 17.0 - 0.5) * 2.15
            ca, sa = math.cos(ang), math.sin(ang)
            # Longer flowing locks draping over left/right shoulders, neatly layered above backpack at center-back!
            back_w = max(0.0, -sa)
            drop = -0.175 + 0.068 * (back_w ** 2) + rng.uniform(-0.012, 0.012)
            y_back = -0.024 * back_w
            pts = [
                (0.082 * ca, 0.095 * sa - 0.006, +0.145),
                (0.096 * ca, 0.102 * sa - 0.016, +0.045),
                (0.114 * ca + 0.008 * math.sin(i + seed), 0.104 * sa + y_back - 0.010, -0.055),
                (0.124 * ca + 0.012 * math.cos(i - seed), 0.102 * sa + y_back - 0.014, drop),
            ]
            _add_tapered_tube_to_bm(bm, pts, [(0.012, 0.007), (0.015, 0.008), (0.014, 0.007), (0.004, 0.003)], segs=7)
    _finish_form(name + "_drape", col, pivot, mat, bm)
    if hood:
        bkit.add_neon_tube_path(name + "_binding", col, edge + [edge[0]], radius=.0035, mat=mat).parent = pivot


def _drape_cape(name, col, pivot, mat, seed, holding, is_pvc=False):
    """Thin Crinkled Gravity-Draped PVC/Nylon Rain Poncho Builder (Round 12 — User's Shot 05 Crop!):
    - Completely eliminates the stiff cylinder silhouette & upper-back bulge!
    - Natural drooping shoulders cascading into a slim waist/upper torso & organic A-line lower flare.
    - Asymmetric, weighted, SHARP-CRESTED vertical fabric drapery pleats (pinched crease ridges + deep
      gravity troughs) + high-frequency crinkle facets on thin PVC ponchos + soft irregular hemline."""
    bm = bmesh.new()
    n = 68
    hem = -0.505 + 0.016 * math.cos(seed)
    # z, width radius, back depth, front depth — drooping shoulders + slim upper torso -> organic A-line drape!
    profile = [
        (0.532, 0.086, 0.078, 0.082),
        (0.495, 0.142, 0.098, 0.096),
        (0.448, 0.188, 0.110, 0.108),  # natural soft drooping shoulders (ZERO rigid shelf!)
        (0.382, 0.208, 0.118, 0.118),  # slim natural hang over ribcage/back (ZERO barrel cylinder!)
        (0.275, 0.222, 0.128, 0.128),
        (0.120, 0.238, 0.142, 0.140),
        (-0.075, 0.256, 0.158, 0.154),
        (-0.295, 0.274, 0.178, 0.170),
        (hem,    0.290, 0.196, 0.184),  # organic gravity-flared A-line hemline!
    ]
    last = None
    for i, (top, bottom) in enumerate(zip(profile, profile[1:])):
        steps = max(2, round((top[0] - bottom[0]) * 26))
        for h in range(steps + int(i == len(profile) - 2)):
            z, rx, back, front = [a + (b - a) * h / steps for a, b in zip(top, bottom)]
            t = (0.532 - z) / (0.532 - hem)
            row = []
            for k in range(n):
                a = math.tau * k / n
                c, s = math.cos(a), math.sin(a)
                # Asymmetric gravity tension & slight diagonal pull from raised umbrella shoulder
                phase = a + 0.16 * t * math.sin(2.0 * a + seed) + 0.08 * math.cos(3.0 * a - seed) - 0.12 * t * c
                # Sharp-crested vertical drapery folds (abs-pinched ridges -> authentic hanging thin cloth/PVC!)
                ridge1 = 1.0 - 2.0 * abs(math.sin(2.5 * phase + seed * 0.8))
                ridge2 = 1.0 - 2.0 * abs(math.cos(4.0 * phase - seed * 1.2 + 0.35 * t))
                ridge3 = 1.0 - 2.0 * abs(math.sin(6.5 * phase + seed * 0.5 - 0.40 * t))
                if is_pvc:
                    broad_fold = (
                        0.38 * math.sin(3.0 * phase + seed)
                        + 0.32 * math.cos(5.0 * phase - seed * 1.3 + 0.55 * t)
                        + 0.24 * math.sin(8.0 * phase + seed * 0.7 - 0.45 * t)
                    )
                    sharp_pleat = 0.46 * ridge1 + 0.34 * ridge2 + 0.22 * ridge3
                    crinkle = 0.014 * (
                        0.60 * math.sin(7.0 * a + 13.0 * t + seed) * math.cos(5.0 * a - 9.0 * t)
                        + 0.40 * (1.0 - 2.0 * abs(math.sin(10.0 * a + 8.0 * t - seed)))
                    )
                    fold_depth = 0.020 + 0.044 * (t ** 1.10)
                else:
                    # Khaki/beige lightweight rain poncho: deep weighted vertical gravity pleats!
                    broad_fold = (
                        0.44 * math.sin(3.0 * phase + seed)
                        + 0.34 * math.cos(5.0 * phase - seed * 1.1 + 0.35 * t)
                        + 0.22 * math.sin(7.0 * phase + seed * 0.6 - 0.28 * t)
                    )
                    sharp_pleat = 0.44 * ridge1 + 0.30 * ridge2 + 0.16 * ridge3
                    crinkle = 0.008 * math.sin(6.0 * a + 10.0 * t + seed) * math.cos(4.0 * a - 7.0 * t)
                    fold_depth = 0.022 + 0.048 * (t ** 1.08)

                # Soft gathered collar-to-shoulder vertical creases (breaks smooth conical shoulders!)
                sh_gather = 0.011 * math.sin(math.pi * min(1.0, t / 0.42)) * (1.0 - 2.0 * abs(math.sin(4.5 * a + seed)))
                # Subtle natural arm-drape tenting (slimmer, softer — ZERO inflated elbow bulge!)
                bulge_r = math.exp(-((z - 0.22) / 0.13) ** 2 - ((c - 0.72) / 0.34) ** 2) * max(0.0, s + 0.30)
                bulge_l = math.exp(-((z - 0.10) / 0.15) ** 2 - ((c + 0.86) / 0.32) ** 2)
                env = min(1.0, t * 3.8)
                d = env * (fold_depth * (broad_fold + sharp_pleat) + crinkle) + sh_gather + 0.016 * bulge_l
                if holding:
                    d += 0.042 * bulge_r
                # Natural asymmetric drooping shoulder slope
                sh_slope = (1.0 - t) ** 1.55 * (0.014 * c - 0.012 * (c * c) + 0.005 * math.sin(seed))
                x = (rx + d) * c + 0.006 * math.sin(seed) * (1.0 - t)
                y = ((front if s > 0 else back) + d) * s
                # Soft irregular asymmetric draped lower hemline (natural wavy fall following folds!)
                hem_wave = (t ** 2.1) * (
                    0.024 * math.sin(2.0 * a + seed)
                    + 0.016 * math.cos(3.0 * a - seed * 1.2)
                    + 0.010 * math.sin(5.0 * a + 0.6)
                    + 0.016 * max(0.0, s)
                )
                row.append(bm.verts.new((x, y, z + hem_wave + sh_slope)))
            if last:
                for k in range(n):
                    bm.faces.new((last[k - 1], last[k], row[k], row[k - 1]))
            last = row
    _solidify_bm(bm, 0.0014)
    _finish_form(name + "_cape", col, pivot, mat, bm)


def _counter_customer(col, mats, cache, tag, x, y, height, style, umbrella, pack, long, phase, yaw, frames, umb_cfg=None):
    name = f"{AREA}_ped_{tag}"
    def joint(suffix, parent, pos):
        obj = bpy.data.objects.new(name + suffix, None)
        col.objects.link(obj)
        obj.parent, obj.location = parent, pos
        return obj

    root = joint("_root", None, (x, y, ground.z(x, y)))
    root.rotation_euler.z = math.radians(yaw)
    root.scale = (height / 1.72,) * 3
    body = joint("_torso_piv", root, (0, 0, .90))
    mat = mats[style]
    _drape_cape(name, col, body, mat, phase, umbrella is not None, is_pvc=(style in ("slate_vinyl", "storm_cape")))
    if style in ("slate_vinyl", "storm_cape"):
        # Slim dark fitted inner hoodie/jacket visible softly through thin translucent crinkled PVC poncho!
        _build_lathed_ellipsoid(
            name + "_inner", col,
            [(-0.14, 0.156, 0.104, -0.002), (0.14, 0.148, 0.098, 0.0),
             (0.38, 0.172, 0.104, 0.0), (0.47, 0.160, 0.092, -0.002), (0.525, 0.086, 0.076, 0.0)],
            14, mats["inner_hoodie"], body
        )
    head = joint("_head_piv", body, (0, .016, .540))
    # Pass add_rest_hood=False so counter ponchos NEVER stack a bulbous back hump behind the collar!
    _build_collar_and_hair_head(name, col, mat, mats["scarf_dark"], mats["hair"], mats["skin"],
                                body, head, hair_long=long, seed=phase, add_rest_hood=False)
    if pack:
        # Snug compact black commuter daypack sitting naturally against the slimmer draped poncho back!
        bp = joint("_pack_mount", body, (0, +0.014, -0.008))
        bp.scale = (0.98, 0.94, 0.98)
        _build_curved_daypack(name + "_bp", col, mats["backpack"], mats["zip_trim"], bp, over_poncho=True)
    else:
        # Slim, flat-draped folded poncho hood flap resting softly along nape/upper back (ZERO bulbous hump!)
        _build_lathed_ellipsoid(
            name + "_drape_hood", col,
            [(0.375, 0.110, 0.018, -0.122), (0.435, 0.122, 0.024, -0.118),
             (0.490, 0.112, 0.024, -0.106), (0.530, 0.088, 0.018, -0.084)],
            16, mat, body, fold_amp=0.12, fold_seed=phase + 2.3, hem_wave=0.012
        )
    for side in (-1, 1):
        foot = joint("_stance" + str(side), root, (side * (.094 + .012 * math.sin(phase)), side * .068 * math.sin(phase + 1.2), 0))
        foot.rotation_euler.z = -side * (.14 + .05 * math.cos(phase))
        _build_lathed_ellipsoid(name + "_slacks", col, [
            (.067, .068, .081, -.006), (.10, .074, .078, 0), (.13, .064, .071, .008), (.19, .072, .077, -.004),
            (.32, .068, .072, .005), (.44, .073, .080, .016), (.69, .081, .089, 0), (.86, .082, .089, 0)],
            24, mats["trouser"], foot, fold_amp=.055, fold_seed=phase + side, hem_wave=.007)
        _build_lathed_ellipsoid(name + "_outsole", col, [(0, .047, .123, .052), (.009, .054, .129, .053),
            (.028, .055, .128, .053), (.034, .052, .126, .053)], 28, mats["sneaker_sole"], foot)
        _build_lathed_ellipsoid(name + "_upper", col, [(.027, .054, .124, .052), (.058, .053, .12, .049),
            (.071, .048, .108, .039), (.098, .046, .075, .013), (.12, .046, .062, .004)], 24, mats["sneaker_white"], foot)

    pivot = None
    tilt = 0.0
    if umbrella:
        if umb_cfg is not None:
            grip, tx_deg, ty_deg, usc = umb_cfg
        else:
            grip, tx_deg, ty_deg, usc = ((0.12, 0.16, 0.29), 9.0, -8.0, 0.94)
        sleeve_m = mats["inner_hoodie"] if style == "slate_vinyl" else mat
        bm_arm = bmesh.new()
        elbow = (0.195, max(0.06, grip[1] * 0.50), min(0.28, grip[2] - 0.02))
        _add_tube_to_bm(bm_arm, [(0.185, 0.015, 0.42), elbow, (grip[0] + 0.010, grip[1] - 0.024, grip[2] - 0.016)], 0.044, segs=10)
        sh_cap = bmesh.ops.create_uvsphere(bm_arm, u_segments=10, v_segments=8, radius=0.050)
        bmesh.ops.translate(bm_arm, vec=(0.178, 0.015, 0.425), verts=sh_cap["verts"])
        _finish_form(name + "_armR_sleeve", col, body, sleeve_m, bm_arm)
        tilt = math.radians(tx_deg)
        pivot = _attach_umbrella(name + "_umb", col, mats[umbrella], cache, (umbrella == "umb_clear"), body,
                                 grip, tilt, math.radians(ty_deg), .04)
        if usc != 1.0:
            pivot.scale = (usc, usc, usc)

    # Collapse hero customer subparts cleanly into 3 multi-material pivot meshes (+ root Empty + shared umb = 5 objs!)
    head = _collapse_to_pivot_mesh(col, head, mesh_name=name + "_head")
    excl_body = {head} | ({pivot} if pivot is not None else set())
    body = _collapse_to_pivot_mesh(col, body, exclude_objs=excl_body, mesh_name=name + "_torso")
    _collapse_to_pivot_mesh(col, root, exclude_objs={body}, keep_root_empty=True, mesh_name=name + "_legs")

    ts = [(f - 1) / L.FPS for f in frames]
    # Natural individual posture irregularity + gentle profile head turn so cheeks/ears catch warm stall light!
    t_lean0 = -0.045 - 0.025 * math.sin(phase * 1.3)
    t_roll0 = 0.032 * math.cos(phase * 1.1)
    t_turn0 = 0.075 * math.sin(phase * 0.9)
    h_tilt0 = -0.045 - 0.030 * math.cos(phase * 1.4)
    profile_yaws = {
        "h1_0": math.radians(22.0), "h1_1": math.radians(-18.0), "h1_2": math.radians(-24.0),
        "h2_0": math.radians(20.0), "h2_1": math.radians(24.0),  "h2_2": math.radians(22.0),
    }
    h_yaw0 = profile_yaws.get(tag, 0.24 * math.sin(phase * 1.7))
    bake_fcurves(body, "rotation_euler", frames, [
        (0, [t_lean0 + .014 * math.cos(.74 * t + phase) for t in ts]),
        (1, [t_roll0 + .022 * math.sin(.56 * t + phase) for t in ts]),
        (2, [t_turn0 + .020 * math.cos(.42 * t + phase) for t in ts])])
    bake_fcurves(head, "rotation_euler", frames, [
        (0, [h_tilt0 + .038 * math.cos(.82 * t + phase) for t in ts]),
        (1, [0.045 * math.sin(phase * 1.9) + .016 * math.cos(.61 * t + phase) for t in ts]),
        (2, [h_yaw0 + .10 * math.sin(.57 * t + phase) for t in ts])])
    if pivot is not None:
        bake_fcurves(pivot, "rotation_euler", frames, [(0, [tilt + .017 * math.sin(.69 * t + phase) for t in ts])])


def build_kowloon_pedestrians(col):
    mats = _make_pedestrian_materials()
    umb_cache = _make_shared_umbrella_meshes(mats)
    crowd_meshes = _make_shared_crowd_meshes(mats)
    p_frames = key_frames(step=8)
    v_frames = key_frames(step=8)

    # 3 Upgraded Realistic Human Hong Kong Hawker Vendors leaning naturally over steaming curry fishball pots!
    # - Stall #1 vendor at (-3.88, 12.16), scale=1.04 wearing authentic curved dark hawker cap (Shots 01 & 04)!
    # - Stall #2 vendor at (+4.78, 1.64), yaw=44 deg, scale=0.98 — naturally absorbed in serving with relaxed
    #   downward posture partially veiled behind the rising cream-white billowing steam (User's Shot 05 Crop)!
    build_hawker_vendor(col, mats, "stall1", -3.88, 12.16, face_deg=178.0, frames=v_frames, phase=0.4, wear_cap=True,  scale=1.04)
    build_hawker_vendor(col, mats, "stall2", +4.78,  1.64, face_deg=44.0,  frames=v_frames, phase=1.7, wear_cap=False, scale=0.98)
    build_hawker_vendor(col, mats, "stall3", +9.55,  1.30, face_deg=0.0,   frames=v_frames, phase=3.1, wear_cap=True,  scale=1.00)

    # Specs: (tag, x0, y0, x1, y1, height_m, archetype, umb_k, accessory, hair_long, white_snk, phase, face_deg)
    # Note: ONLY ~35% carry "backpack" (the rest carry "none" or "tote")!
    ped_specs = [
        # --- 1. Stall #1 Customers (Shot 04 Left Foreground — staggered 16-24cm depth/spacing, clear PVC middle umbrella!) ---
        ("h1_0", -4.14, 10.92, -4.14, 10.92, 1.71, "slate_vinyl", "umb_dark",  "backpack", True,  True, 0.3, -16),
        ("h1_1", -3.50, 10.74, -3.50, 10.74, 1.61, "taupe_cape",  "umb_clear", "none",     False, True, 1.8, +14),
        ("h1_2", -2.84, 10.96, -2.84, 10.96, 1.74, "storm_cape",  "umb_plaid", "backpack", False, True, 3.4, +34),

        # --- 2. Layered Neon Alleyway & Alley-Mouth Crowd (enriched Shot 04 bridging Stall #1 -> alley -> 永安藥房!) ---
        ("al_00", -0.92, 16.0, -0.78, 22.8, 1.83, "clear_pvc_poncho", "umb_clear",      "backpack", False, True,  0.2, None),
        ("al_01", +0.52, 17.5, +0.62, 24.4, 1.57, "khaki_trench",     "umb_plaid",      "none",     True,  True,  1.1, None),
        ("al_02", +2.02, 16.3, +1.90, 23.0, 1.76, "clear_pvc_poncho", "umb_clear",      "none",     False, False, 2.3, None),
        ("al_03", -0.25, 19.4, -0.18, 26.2, 1.63, "olive_parka",      "umb_dark",       "backpack", True,  True,  3.5, None),
        ("al_04", +1.28, 22.6, +1.15, 15.8, 1.74, "navy_waxed",       "umb_plaid_warm", "tote",     False, False, 4.2, None),
        ("al_05", -0.76, 23.8, -0.68, 17.2, 1.55, "khaki_trench",     "umb_clear",      "none",     True,  True,  0.8, None),
        ("al_06", +0.28, 21.8, +0.38, 28.8, 1.81, "charcoal_shell",   "umb_plaid",      "none",     False, False, 1.9, None),
        ("al_07", +1.76, 20.6, +1.85, 27.6, 1.68, "smoke_pvc_cape",   "umb_dark",       "backpack", False, True,  2.8, None),
        ("al_08", +2.32, 22.4, +2.18, 29.2, 1.73, "navy_waxed",       "umb_clear",      "tote",     False, False, 4.7, None),
        ("al_09", -0.52, 27.4, -0.40, 20.2, 1.58, "olive_parka",      "umb_plaid_warm", "none",     True,  True,  5.5, None),
        ("al_10", +1.18, 25.4, +1.08, 32.6, 1.84, "charcoal_shell",   "umb_dark",       "backpack", False, False, 0.6, None),
        ("al_11", -0.05, 26.2, +0.12, 33.4, 1.65, "khaki_trench",     "umb_plaid",      "none",     False, False, 1.7, None),
        ("al_12", +1.96, 31.8, +1.80, 24.6, 1.71, "smoke_pvc_cape",   "umb_clear",      "none",     False, True,  3.1, None),
        ("al_13", -0.78, 30.2, -0.60, 37.2, 1.77, "navy_waxed",       "umb_dark",       "tote",     False, False, 4.4, None),
        ("al_14", +0.72, 34.4, +0.85, 27.2, 1.60, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  2.2, None),
        ("al_15", +1.55, 31.4, +1.42, 38.2, 1.80, "olive_parka",      "umb_plaid",      "none",     False, False, 5.1, None),
        # Round 8 Shot 04 far-side crowd enrichment bridging Stall #1 across the neon alley mouth to 永安藥房!
        ("al_16", -1.95, 13.65, +0.85, 13.85, 1.75, "smoke_pvc_cape",   "umb_clear",      "backpack", False, True,  0.9, None),
        ("al_17", -0.45, 14.45, -1.65, 14.10, 1.62, "khaki_trench",     "umb_burgundy",   "none",     True,  True,  2.4, None),
        ("al_18", +0.85, 14.85, +1.10, 18.80, 1.79, "navy_waxed",       "umb_navy",       "tote",     False, False, 3.8, None),

        # --- 3. Far Sidewalk Crowd (28 natural walkers past 永安藥房 & Shot 05 lit left shopfronts!) ---
        ("fs_00", +3.3,  13.30, +9.8,  13.30, 1.76, "charcoal_shell",   "umb_clear",      "none",     False, False, 0.4, None),
        ("fs_01", +4.2,  14.18, +10.8, 14.18, 1.60, "clear_pvc_poncho", "umb_plaid",      "backpack", True,  True,  1.6, None),
        ("fs_02", +8.8,  13.72, +3.3,  13.72, 1.72, "olive_parka",      "umb_plaid",      "tote",     False, False, 2.9, None),
        ("fs_03", +5.6,  13.22, +12.2, 13.22, 1.80, "navy_waxed",       "umb_dark",       "none",     False, False, 4.1, None),
        ("fs_04", +11.4, 14.32, +4.8,  14.32, 1.58, "khaki_trench",     "umb_clear",      "none",     True,  True,  5.2, None),
        ("fs_05", +7.2,  13.68, +14.2, 13.68, 1.75, "smoke_pvc_cape",   "umb_dark",       "backpack", False, False, 0.9, None),
        ("fs_06", +9.4,  13.20, +16.0, 13.20, 1.68, "charcoal_shell",   "umb_plaid_warm", "tote",     False, True,  2.1, None),
        ("fs_07", +15.2, 14.25, +8.4,  14.25, 1.77, "navy_waxed",       "umb_dark",       "none",     False, False, 3.3, None),
        ("fs_08", +10.8, 13.78, +17.5, 13.78, 1.64, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  4.6, None),
        ("fs_09", +12.4, 13.18, +17.9, 13.18, 1.79, "olive_parka",      "umb_plaid",      "none",     False, False, 1.4, None),
        ("fs_10", +17.8, 14.42, +11.2, 14.42, 1.59, "khaki_trench",     "umb_plaid_warm", "tote",     True,  False, 2.6, None),
        ("fs_11", +13.6, 13.56, +17.8, 13.56, 1.73, "charcoal_shell",   "umb_clear",      "none",     False, True,  3.8, None),
        ("fs_12", +17.6, 13.95, +12.8, 13.95, 1.66, "smoke_pvc_cape",   "umb_plaid",      "backpack", False, False, 5.0, None),
        ("fs_13", +14.8, 14.55, +17.9, 14.55, 1.71, "navy_waxed",       "umb_dark",       "none",     False, False, 0.7, None),
        ("fs_14", +11.6, 13.42, +18.4, 13.42, 1.69, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  1.2, None),
        ("fs_15", +18.8, 14.12, +11.8, 14.12, 1.76, "charcoal_shell",   "umb_plaid",      "none",     False, False, 2.4, None),
        ("fs_16", +14.2, 13.28, +21.6, 13.28, 1.64, "olive_parka",      "umb_dark",       "tote",     True,  True,  3.7, None),
        ("fs_17", +22.4, 13.86, +15.0, 13.86, 1.78, "navy_waxed",       "umb_clear",      "none",     False, False, 4.9, None),
        ("fs_18", +16.8, 14.46, +24.2, 14.46, 1.62, "khaki_trench",     "umb_plaid_warm", "backpack", True,  True,  0.5, None),
        ("fs_19", +25.0, 13.34, +17.6, 13.34, 1.74, "smoke_pvc_cape",   "umb_dark",       "none",     False, False, 1.8, None),
        # Round 8 Shot 04 永安藥房 overlapping crowd (5 varied walkers right across pharmacy front at f=1060!)
        ("fs_20", +1.4,  13.52, +6.6,  13.52, 1.66, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  1.3, None),
        ("fs_21", +6.4,  14.08, +1.8,  14.08, 1.78, "navy_waxed",       "umb_navy",       "none",     False, False, 2.7, None),
        ("fs_22", +2.6,  14.48, +8.2,  14.48, 1.61, "khaki_trench",     "umb_burgundy",   "tote",     True,  True,  4.0, None),
        ("fs_23", +9.6,  13.40, +3.8,  13.40, 1.73, "smoke_pvc_cape",   "umb_plaid",      "backpack", False, True,  5.3, None),
        ("fs_24", +4.4,  13.88, +10.2, 13.88, 1.81, "charcoal_shell",   "umb_clear",      "none",     False, False, 0.6, None),
        # Round 8 Shot 05 middle-distance far-left sidewalk walkers (x=+18..+35m)
        ("fs_25", +21.5, 13.45, +29.5, 13.45, 1.72, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  1.5, None),
        ("fs_26", +32.0, 14.05, +23.5, 14.05, 1.65, "olive_parka",      "umb_burgundy",   "none",     False, False, 3.1, None),
        ("fs_27", +26.5, 13.70, +34.5, 13.70, 1.77, "navy_waxed",       "umb_plaid",      "tote",     False, True,  4.4, None),
        # Round 11 Shot 04 & 05 natural midground crowd enrichment (varied charcoal, khaki/beige & olive-grey ponchos!)
        ("fs_28", -2.90, 13.40, +1.60, 13.40, 1.68, "khaki_trench",     "umb_plaid",      "backpack", True,  True,  2.1, None),
        ("fs_29", +11.2, 13.85, +17.4, 13.85, 1.75, "smoke_pvc_cape",   "umb_dark",       "none",     False, True,  3.9, None),

        # --- 4. Stall #2 Lively 3-Person Clustered Queue (Matches User Crop 1000095547.png; ZERO menu obstruction!) ---
        # Staggered in x (+3.96, +4.54, +5.18), y (3.14, 3.28, 3.18) & height (1.59m, 1.68m, 1.76m) with 15-22cm umbrella steps!
        ("h2_0", +3.96, 3.14, +3.96, 3.14, 1.59, "slate_vinyl", "umb_plaid", "backpack", True,  True, 0.5, 196),
        ("h2_1", +4.54, 3.28, +4.54, 3.28, 1.68, "taupe_cape",  "umb_navy",  "none",     False, True, 2.1, 182),
        ("h2_2", +5.18, 3.18, +5.18, 3.18, 1.76, "storm_cape",  "umb_dark",  "backpack", False, True, 3.7, 165),

        # --- 5. CORRIDOR RIGHT SIDEWALK (Stall #3 customer + 12 layered middle-distance walkers x=+7.6..+35m!) ---
        ("h3_0",  +9.62, 2.86,  +9.62, 2.86, 1.71, "navy_waxed",       "umb_dark",       "none",     False, False, 1.1, +184.0),
        ("cr_00", +12.6, 3.32, +18.8,  3.32, 1.74, "khaki_trench",     "umb_clear",      "tote",     False, False, 0.8, None),
        ("cr_01", +19.5, 3.62, +13.2,  3.62, 1.61, "clear_pvc_poncho", "umb_plaid_warm", "backpack", True,  True,  2.3, None),
        ("cr_02", +15.2, 2.68, +22.4,  2.68, 1.78, "charcoal_shell",   "umb_dark",       "none",     False, False, 3.6, None),
        ("cr_03", +23.2, 3.12, +16.4,  3.12, 1.66, "olive_parka",      "umb_clear",      "none",     False, True,  4.9, None),
        # Round 8 Shot 05 middle-distance right sidewalk pedestrians bridging x=+12..+35m!
        ("cr_04", +12.0, 2.82, +17.6,  2.82, 1.68, "smoke_pvc_cape",   "umb_burgundy",   "backpack", False, True,  1.4, None),
        ("cr_05", +25.4, 3.50, +18.5,  3.50, 1.75, "navy_waxed",       "umb_navy",       "tote",     False, False, 2.8, None),
        ("cr_06", +20.8, 2.75, +28.2,  2.75, 1.63, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  4.1, None),
        ("cr_07", +31.5, 3.25, +24.0,  3.25, 1.79, "charcoal_shell",   "umb_plaid",      "none",     False, False, 0.5, None),
        ("cr_08", +27.5, 3.72, +34.8,  3.72, 1.70, "khaki_trench",     "umb_dark",       "none",     True,  True,  5.2, None),
        # Round 11 Shot 05 midground sidewalk walkers right behind scooter & beside '炒栗子' (matches User Crop!)
        ("cr_09", +7.90, 3.35, +13.6,  3.35, 1.72, "smoke_pvc_cape",   "umb_dark",       "backpack", False, True,  0.9, None),
        ("cr_10", +13.2, 3.05, +8.10,  3.05, 1.63, "khaki_trench",     "umb_plaid",      "none",     True,  True,  2.5, None),
        ("cr_11", +10.2, 3.55, +15.8,  3.55, 1.76, "olive_parka",      "umb_clear",      "none",     False, False, 4.3, None),

        # --- 6. Far-Left Sidewalk Depth Pedestrians (6 varied walkers for Shots 01 & 04!) ---
        ("fl_00", -11.8, 13.45, -7.0,  13.45, 1.75, "charcoal_shell",   "umb_dark",       "none",     False, False, 0.6, None),
        ("fl_01", -6.8,  14.15, -11.6, 14.15, 1.62, "clear_pvc_poncho", "umb_clear",      "backpack", True,  True,  1.9, None),
        ("fl_02", -10.5, 13.85, -6.6,  13.85, 1.78, "olive_parka",      "umb_plaid",      "tote",     False, False, 3.1, None),
        ("fl_03", -7.4,  13.10, -11.9, 13.10, 1.66, "khaki_trench",     "umb_plaid_warm", "none",     False, True,  4.4, None),
        ("fl_04", -11.2, 14.35, -7.2,  14.35, 1.71, "navy_waxed",       "umb_dark",       "none",     False, False, 5.5, None),
        ("fl_05", -6.7,  13.55, -10.4, 13.55, 1.59, "smoke_pvc_cape",   "umb_clear",      "tote",     True,  True,  2.2, None),
    ]

    hero_postures = {"h3_0": (5,3,-8,math.radians(16),math.radians(-9))}
    hero_hood_up = {"h3_0":False}
    # Bespoke umbrella grip/tilt/scale per counter customer (Round 11):
    # Raised +4..6cm & gently angled so ALL 3 customers per stall queue have unmistakably distinct dark hair,
    # warm cheek/ear/neck silhouettes & gathered poncho collars peeking beneath the plaid & dark umbrellas,
    # distinct 14-18cm height steps, and ZERO Stall #2 menu board clipping (x=3.49, z=1.73..2.25)!
    counter_umb_cfgs = {
        "h1_0": ((0.12, 0.16, 0.36),  8.0, -10.0, 0.94),
        "h1_1": ((0.11, 0.15, 0.41),  9.0,  +6.0, 0.95),
        "h1_2": ((0.12, 0.16, 0.36),  8.0, +11.0, 0.94),
        "h2_0": ((0.11, 0.09, 0.33),  7.0,  -5.0, 0.92),
        "h2_1": ((0.12, 0.06, 0.42), 10.0, -10.0, 0.90),
        "h2_2": ((0.13, 0.08, 0.43),  8.0, -12.0, 0.94),
    }
    rng = random.Random(det_seed("life_ped_r11"))

    for idx, (tag, x0, y0, x1, y1, height_m, archetype, umb_k, accessory, hair_long, white_snk, phase, face_deg) in enumerate(ped_specs):
        is_queued = (face_deg is not None)
        has_bag = (accessory == "tote")
        has_backpack = (accessory == "backpack")
        is_poncho = archetype in ("clear_pvc_poncho", "smoke_pvc_cape")
        is_clear_pvc = (archetype == "clear_pvc_poncho")
        is_tailored = not is_poncho

        if tag in hero_hood_up:
            hood_up = hero_hood_up[tag]
        else:
            # Only ~24% hood UP (mostly translucent PVC ponchos & background shells); ~76% natural hair + collar!
            hood_up = (not hair_long) and is_poncho and ((idx % 3) == 0)

        # Strict camera walk path clearance check (>= 1.15m across full Round 7 walk!)
        for u_chk in (0.0, 0.25, 0.5, 0.75, 1.0):
            cx = x0 + (x1 - x0) * u_chk
            cy = y0 + (y1 - y0) * u_chk
            d_cam = min_cam_path_dist(cx, cy)
            assert d_cam >= 1.15, (
                f"Pedestrian {tag} came within {d_cam:.2f}m (<1.15m) of camera walk path at ({cx:.2f}, {cy:.2f})!"
            )

        if tag.startswith(("h1_", "h2_")):
            _counter_customer(col, mats, umb_cache, tag, x0, y0, height_m, archetype, umb_k,
                              has_backpack, hair_long, phase, face_deg, p_frames,
                              umb_cfg=counter_umb_cfgs.get(tag))
            continue

        # 3a. Resolve trousers/jeans material first so shared pelvis MESH serves directly as root!
        if archetype in ("charcoal_shell", "clear_pvc_poncho", "khaki_trench"):
            leg_mat = mats["jeans"]
        elif archetype == "olive_parka":
            leg_mat = mats["cargo_olive"] if (idx % 2 == 0) else mats["trouser"]
        else:
            leg_mat = mats["jeans"] if (idx % 2 == 0) else mats["trouser"]

        root = bpy.data.objects.new(f"{AREA}_ped_{tag}_root", crowd_meshes["pelvis"])
        root.material_slots[0].link = "OBJECT"
        root.material_slots[0].material = leg_mat
        col.objects.link(root)

        h_sc = height_m / 1.72
        root.scale = (h_sc, h_sc, h_sc)

        default_tx = math.radians(rng.uniform(4.0, 26.0))
        default_ty = math.radians(rng.uniform(-24.0, 24.0))
        lean_deg, roll_deg, head_yaw_deg, u_tx, u_ty = hero_postures.get(
            tag,
            (rng.uniform(3.0, 6.5), rng.uniform(-5.5, 5.5), rng.uniform(-14.0, 14.0), default_tx, default_ty)
        )

        # Upper-body torso pivot at waist (z = 0.90)
        torso_piv = bpy.data.objects.new(f"{AREA}_ped_{tag}_torso_piv", None)
        torso_piv.location = (0.0, 0.0, 0.90)
        torso_piv.rotation_euler = (math.radians(-lean_deg), math.radians(roll_deg), 0.0)
        col.objects.link(torso_piv); torso_piv.parent = root

        garment_mat = mats[archetype]

        # 1. DISTINCT HUMAN GARMENT SILHOUETTE (Tailored Jacket/Parka OR Translucent Crinkled PVC Poncho!)
        if is_tailored:
            sh_rx = rng.uniform(0.186, 0.204)
            if archetype == "charcoal_shell":
                hem_z = rng.uniform(-0.10, -0.06)
            elif archetype == "navy_waxed":
                hem_z = rng.uniform(-0.16, -0.11)
            elif archetype == "olive_parka":
                hem_z = rng.uniform(-0.27, -0.20)
            else:
                hem_z = rng.uniform(-0.31, -0.23)
            _build_tailored_jacket_torso(
                f"{AREA}_ped_{tag}_jacket", col, garment_mat, torso_piv,
                style=archetype, sh_rx=sh_rx, hem_z=hem_z, fold_seed=phase * 1.9 + idx * 0.73
            )
            sleeve_mat = garment_mat
        else:
            sh_rx = rng.uniform(0.202, 0.216)
            hem_z = rng.uniform(-0.38, -0.30)
            hem_rx = rng.uniform(0.242, 0.268)
            _build_organic_rain_poncho(
                f"{AREA}_ped_{tag}_poncho", col, garment_mat, torso_piv,
                is_parka=False, sh_rx=sh_rx, hem_z=hem_z, hem_rx=hem_rx,
                fold_amp=rng.uniform(0.20, 0.25), fold_seed=phase * 1.9 + idx * 0.73,
                hem_wave=rng.uniform(0.048, 0.065), has_backpack=has_backpack, is_clear_pvc=True
            )
            inner_m = mats["inner_burg"] if (idx % 5 == 2) else mats["inner_hoodie"]
            inner_rings = [
                (-0.12, 0.168, 0.114, -0.004),
                (+0.14, 0.156, 0.106,  0.000),
                (+0.38, 0.186, 0.114,  0.000),
                (+0.48, 0.178, 0.100, -0.004),
                (+0.53, 0.094, 0.080,  0.000),
            ]
            _build_lathed_ellipsoid(
                f"{AREA}_ped_{tag}_inner", col, inner_rings, 14, inner_m, torso_piv
            )
            sleeve_mat = inner_m

        if has_backpack:
            bp_mat = mats["backpack_slate"] if (idx % 3 == 1) else mats["backpack"]
            _build_curved_daypack(
                f"{AREA}_ped_{tag}_bp", col, bp_mat, mats["zip_trim"], torso_piv,
                under_poncho=(is_clear_pvc and (idx % 2 == 1))
            )

        # 2. Grounded Head, Sculpted Face Profile & Collar/Hair
        head_piv = bpy.data.objects.new(f"{AREA}_ped_{tag}_head_piv", None)
        head_piv.location = (0.0, 0.005, 0.550)
        head_piv.rotation_euler = (math.radians(3.0), math.radians(-roll_deg * 0.45), math.radians(head_yaw_deg))
        col.objects.link(head_piv); head_piv.parent = torso_piv

        if hood_up:
            _build_draped_hood_up(
                f"{AREA}_ped_{tag}", col, garment_mat, mats["scarf_dark"], mats["hair"], mats["skin"],
                torso_piv, seed=phase * 1.7 + idx * 0.5
            )
        else:
            collar_m = mats["collar_cord"] if archetype == "navy_waxed" else (
                mats["scarf_warm"] if (idx % 4 == 0) else mats["scarf_dark"]
            )
            _build_collar_and_hair_head(
                f"{AREA}_ped_{tag}", col, garment_mat, collar_m, mats["hair"], mats["skin"],
                torso_piv, head_piv, hair_long=hair_long, seed=phase * 1.3 + idx * 0.4
            )

        # 3b. Shared Instanced Articulated Legs (thigh + combined shin/shoe/sole via OBJECT material slots!)
        shoe_mat = mats["sneaker_white"] if white_snk else mats["shoe_dark"]
        sole_m = mats["sneaker_sole"] if (white_snk or (idx % 3 == 1)) else mats["shoe_dark"]
        hip_pivs, knee_pivs = [], []
        for side_lbl, sx in (("L", -0.094), ("R", +0.094)):
            hp = bpy.data.objects.new(f"{AREA}_ped_{tag}_hip_{side_lbl}", crowd_meshes["thigh"])
            hp.location = (sx, 0.0, 0.88)
            hp.material_slots[0].link = "OBJECT"
            hp.material_slots[0].material = leg_mat
            col.objects.link(hp); hp.parent = root

            kp = bpy.data.objects.new(f"{AREA}_ped_{tag}_knee_{side_lbl}", crowd_meshes["lower_leg"])
            kp.location = (0.0, 0.0, -0.43)
            kp.material_slots[0].link = "OBJECT"
            kp.material_slots[0].material = leg_mat
            kp.material_slots[1].link = "OBJECT"
            kp.material_slots[1].material = shoe_mat
            kp.material_slots[2].link = "OBJECT"
            kp.material_slots[2].material = sole_m
            col.objects.link(kp); kp.parent = hp
            hip_pivs.append(hp); knee_pivs.append(kp)

        # 4. Shared Instanced Left Sleeve (+ optional tote bag) with OBJECT material slot
        arm_x = 0.204 if is_tailored else 0.194
        arm_l_piv = bpy.data.objects.new(
            f"{AREA}_ped_{tag}_arm_L",
            crowd_meshes["armL_bag" if has_bag else "armL_plain"]
        )
        arm_l_piv.location = (-arm_x, 0.0, 0.41)
        arm_l_piv.material_slots[0].link = "OBJECT"
        arm_l_piv.material_slots[0].material = sleeve_mat
        col.objects.link(arm_l_piv); arm_l_piv.parent = torso_piv

        # 5. Right Sleeve gripping tilted shared instanced umbrella (grip hand baked into shared umbrella mesh!)
        grip_rel = (arm_x + 0.024, 0.305, 0.28)
        bm_ar = bmesh.new()
        _add_tube_to_bm(bm_ar, [(arm_x, 0.0, 0.41), (arm_x + 0.062, 0.078, 0.19), (grip_rel[0]+.012,.248,.257)], 0.049 if is_tailored else 0.045, segs=8)
        sh_r = bmesh.ops.create_uvsphere(bm_ar, u_segments=10, v_segments=8, radius=0.056 if is_tailored else 0.050)
        bmesh.ops.translate(bm_ar, vec=(arm_x - 0.012, 0.0, 0.418), verts=sh_r["verts"])
        me_ar = bpy.data.meshes.new(f"{AREA}_ped_{tag}_armR_me")
        bm_ar.to_mesh(me_ar); bm_ar.free(); me_ar.materials.append(sleeve_mat)
        oar = bpy.data.objects.new(f"{AREA}_ped_{tag}_armR", me_ar)
        set_smooth(oar); col.objects.link(oar); oar.parent = torso_piv

        umb_root = _attach_umbrella(
            f"{AREA}_ped_{tag}_umb", col, mats[umb_k], umb_cache,
            is_clear=(umb_k == "umb_clear"), parent=torso_piv,
            grip_loc=grip_rel, tilt_x=u_tx, tilt_y=u_ty, tilt_z=rng.uniform(-0.4, 0.4)
        )

        # Collapse upper-body static subparts into 1 compact multi-material torso mesh!
        # (Keep head_piv separate only for queued pedestrians whose head animates independently.)
        if is_queued and not hood_up:
            head_piv = _collapse_to_pivot_mesh(col, head_piv, mesh_name=f"{AREA}_ped_{tag}_head")
            torso_piv = _collapse_to_pivot_mesh(
                col, torso_piv, exclude_objs={head_piv, arm_l_piv, umb_root}, mesh_name=f"{AREA}_ped_{tag}_torso"
            )
        else:
            torso_piv = _collapse_to_pivot_mesh(
                col, torso_piv, exclude_objs={arm_l_piv, umb_root}, mesh_name=f"{AREA}_ped_{tag}_torso"
            )

        # 6. Pure Blender 5.2 slotted keyframes (natural gait + subtle head & umbrella bob!)
        if is_queued:
            base_yaw = math.radians(face_deg)
            gz = ground.z(x0, y0)
            xs, ys, zs, rzs = [], [], [], []
            torso_rx, torso_ry, head_rz, arm_l_rx, umb_rx = [], [], [], [], []
            hip_l_rx, hip_r_rx = [], []
            knee_l_rx, knee_r_rx = [], []
            for f in p_frames:
                t = (f - 1) / L.FPS
                sw = math.sin(0.58 * t + phase)
                sw2 = math.cos(0.40 * t + phase * 1.4)
                xs.append(x0 + 0.014 * sw)
                ys.append(y0 + 0.008 * sw2)
                zs.append(gz)
                rzs.append(base_yaw + math.radians(3.5) * sw2)
                torso_rx.append(math.radians(-lean_deg) + math.radians(1.8) * sw2)
                torso_ry.append(math.radians(roll_deg) + math.radians(2.6) * sw)
                head_rz.append(math.radians(head_yaw_deg) + math.radians(6.5) * math.sin(0.42 * t + phase * 0.7))
                arm_l_rx.append(0.05 * sw2)
                umb_rx.append(u_tx + 0.032 * math.sin(0.72 * t + phase))
                hip_l_rx.append(+0.05 + 0.015 * sw)
                knee_l_rx.append(-0.08 - 0.015 * sw)
                hip_r_rx.append(-0.04 - 0.015 * sw)
                knee_r_rx.append(-0.06 + 0.010 * sw)

            bake_fcurves(root, "location", p_frames, [(0, xs), (1, ys), (2, zs)])
            bake_fcurves(root, "rotation_euler", p_frames, [(2, rzs)])
            bake_fcurves(torso_piv, "rotation_euler", p_frames, [(0, torso_rx), (1, torso_ry)])
            if not hood_up:
                bake_fcurves(head_piv, "rotation_euler", p_frames, [(2, head_rz)])
            bake_fcurves(umb_root, "rotation_euler", p_frames, [(0, umb_rx)])
            bake_fcurves(hip_pivs[0], "rotation_euler", p_frames, [(0, hip_l_rx)])
            bake_fcurves(hip_pivs[1], "rotation_euler", p_frames, [(0, hip_r_rx)])
            bake_fcurves(knee_pivs[0], "rotation_euler", p_frames, [(0, knee_l_rx)])
            bake_fcurves(knee_pivs[1], "rotation_euler", p_frames, [(0, knee_r_rx)])
            bake_fcurves(arm_l_piv, "rotation_euler", p_frames, [(0, arm_l_rx)])
        else:
            dx, dy = x1 - x0, y1 - y0
            dist = math.hypot(dx, dy)
            yaw = math.atan2(dy, dx) - math.pi * 0.5
            stride_len = 0.64
            xs, ys, zs, rzs = [], [], [], []
            hip_l_rx, hip_r_rx = [], []
            knee_l_rx, knee_r_rx = [], []
            arm_l_rx, torso_ry, umb_rx = [], [], []
            for f in p_frames:
                u = (f - 1) / (L.FRAMES - 1)
                px = x0 + dx * u
                py = y0 + dy * u
                gait_ph = (dist * u / stride_len) * math.pi + phase
                s_g = math.sin(gait_ph)
                c_g = math.cos(gait_ph)
                bob = -0.018 * abs(s_g)
                pz = ground.z(px, py) + bob
                xs.append(px); ys.append(py); zs.append(pz)
                rzs.append(yaw + 0.036 * s_g)
                torso_ry.append(math.radians(roll_deg) + 0.045 * s_g)
                umb_rx.append(u_tx + 0.038 * c_g)

                for s_leg, h_arr, k_arr in (
                    (s_g,  hip_l_rx, knee_l_rx),
                    (-s_g, hip_r_rx, knee_r_rx),
                ):
                    if s_leg >= 0.0:
                        h_rx = 0.30 * s_leg
                        k_rx = -0.06 - 0.14 * s_leg
                    else:
                        t_tr = -s_leg
                        h_rx = -0.26 * t_tr
                        k_rx = -0.06 - 0.38 * t_tr
                    h_arr.append(h_rx); k_arr.append(k_rx)

                arm_l_rx.append(-0.22 * s_g + 0.06 * c_g)

            bake_fcurves(root, "location", p_frames, [(0, xs), (1, ys), (2, zs)])
            bake_fcurves(root, "rotation_euler", p_frames, [(2, rzs)])
            bake_fcurves(torso_piv, "rotation_euler", p_frames, [(1, torso_ry)])
            bake_fcurves(umb_root, "rotation_euler", p_frames, [(0, umb_rx)])
            bake_fcurves(hip_pivs[0], "rotation_euler", p_frames, [(0, hip_l_rx)])
            bake_fcurves(hip_pivs[1], "rotation_euler", p_frames, [(0, hip_r_rx)])
            bake_fcurves(knee_pivs[0], "rotation_euler", p_frames, [(0, knee_l_rx)])
            bake_fcurves(knee_pivs[1], "rotation_euler", p_frames, [(0, knee_r_rx)])
            bake_fcurves(arm_l_piv, "rotation_euler", p_frames, [(0, arm_l_rx)])


# ==============================================================================
# 4. SUBTLE INDOOR DUST MOTES (NEAR L.FLOOR_LAMP) & STREETLAMP MOTHS
# ==============================================================================
def build_motes_and_moths(col, frames):
    mat_moth = bkit.make_simple_pbr(f"{AREA}_moth_mat", (0.95, 0.86, 0.68), rough=0.4, emit=(1.0, 0.82, 0.52), emit_strength=3.4)
    mat_mote = bkit.make_simple_pbr(f"{AREA}_mote_mat", (1.0, 0.90, 0.72), rough=0.5, emit=(1.0, 0.84, 0.58), emit_strength=2.2)

    bm = bmesh.new()
    v0, v1, v2, v3 = bm.verts.new((0, 0.012, 0)), bm.verts.new((-0.018, -0.004, 0.006)), bm.verts.new((0, -0.010, -0.002)), bm.verts.new((0.018, -0.004, 0.006))
    bm.faces.new((v0, v1, v2)); bm.faces.new((v0, v2, v3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    moth_me = bpy.data.meshes.new(f"{AREA}_moth_me")
    bm.to_mesh(moth_me); bm.free(); moth_me.materials.append(mat_moth)

    bm2 = bmesh.new()
    bmesh.ops.create_icosphere(bm2, subdivisions=1, radius=0.0045)
    mote_me = bpy.data.meshes.new(f"{AREA}_mote_me")
    bm2.to_mesh(mote_me); bm2.free(); mote_me.materials.append(mat_mote)

    SL, SR = L.STREETLIGHT_L, L.STREETLIGHT_R
    SFL, SFR = L.STREETLIGHT_FAR_L, L.STREETLIGHT_FAR_R
    FL = L.FLOOR_LAMP

    anchors = [
        ((SL["x"], SL["y"] + 1.88, ground.z(SL["x"], SL["y"]) + 6.95), 0.36, True),
        ((SL["x"], SL["y"] + 1.88, ground.z(SL["x"], SL["y"]) + 6.90), 0.46, True),
        ((SR["x"], SR["y"] + 1.88, ground.z(SR["x"], SR["y"]) + 6.95), 0.38, True),
        ((SFL["x"], SFL["y"] - 1.88, ground.z(SFL["x"], SFL["y"]) + 6.95), 0.42, True),
        ((SFR["x"], SFR["y"] - 1.88, ground.z(SFR["x"], SFR["y"]) + 6.95), 0.40, True),
        ((FL["x"] + 0.25, FL["y"] + 0.25, FL["z"] + 0.05), 0.32, False),
        ((FL["x"] + 0.18, FL["y"] + 0.42, FL["z"] - 0.18), 0.38, False),
        ((FL["x"] + 0.40, FL["y"] + 0.12, FL["z"] + 0.18), 0.28, False),
        ((FL["x"] + 0.05, FL["y"] + 0.32, FL["z"] - 0.05), 0.34, False),
        ((FL["x"] + 0.32, FL["y"] + 0.50, FL["z"] - 0.08), 0.30, False),
    ]

    rng = random.Random(808)
    for idx, ((cx, cy, cz), rad, is_moth) in enumerate(anchors):
        o = bpy.data.objects.new(f"{AREA}_{'moth' if is_moth else 'mote'}_{idx:02d}", moth_me if is_moth else mote_me)
        o.visible_shadow = False
        col.objects.link(o)

        w1 = rng.uniform(1.6, 2.9) if is_moth else rng.uniform(0.22, 0.42)
        w2 = rng.uniform(2.3, 4.1) if is_moth else rng.uniform(0.31, 0.55)
        w3 = rng.uniform(1.2, 2.5) if is_moth else rng.uniform(0.18, 0.35)
        p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        r_z = rad * (0.45 if is_moth else 0.65)

        xs, ys, zs, rzs = [], [], [], []
        for f in frames:
            t = (f - 1) / L.FPS
            xs.append(cx + rad * (0.70 * math.cos(w1 * t + p1) + 0.30 * math.sin(w2 * t + p2)))
            ys.append(cy + rad * (0.70 * math.sin(w1 * t + p1) + 0.30 * math.cos(w3 * t + p3)))
            zs.append(cz + r_z * (0.65 * math.sin(w2 * t + p3) + 0.35 * math.cos(w3 * t + p1)))
            rzs.append(w1 * t + p1 + math.pi * 0.5)

        bake_fcurves(o, "location", frames, [(0, xs), (1, ys), (2, zs)])
        bake_fcurves(o, "rotation_euler", frames, [(2, rzs)])


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(AREA)
    frames = key_frames(STEP)

    # 1. Visible Backlit 3D Falling Rain Streaks (3 layered clusters, ~6,660 crossed needle streaks!)
    build_kowloon_falling_rain(col)

    # 2a. Massive Billowing Backlit Volumetric Hawker Steam Plumes (Stalls #1, #2, #3!)
    build_hawker_volumetric_steam(col, frames)

    # 2b. Warm exhaust steam rising gently from 燒味 roast-meat vent + subtle mid-alley mist wisps
    mat_roast_a = make_steam_card_material(f"{AREA}_steam_roast_a", "steam_wisp.png",   opacity=0.24, tint=(1.0, 0.93, 0.84), ambient_emit=0.03)
    mat_roast_b = make_steam_card_material(f"{AREA}_steam_roast_b", "steam_wisp_2.png", opacity=0.22, tint=(1.0, 0.91, 0.82), ambient_emit=0.03)
    build_rising_steam_cluster(
        col, frames, "roast_steam",
        origin=(-1.45, 14.8, 3.22),
        z_rise=2.28, base_scale=0.45, end_scale=1.55,
        period_s=6.0, count=5,
        mat_a=mat_roast_a, mat_b=mat_roast_b,
        drift_mul=0.58, tilt_x_deg=-8.0
    )

    mat_al_w = make_steam_card_material(f"{AREA}_steam_alley_warm", "steam_wisp.png",   opacity=0.14, tint=(1.0, 0.82, 0.70), ambient_emit=0.04)
    mat_al_j = make_steam_card_material(f"{AREA}_steam_alley_jade", "steam_wisp_2.png", opacity=0.11, tint=(0.76, 0.94, 0.86), ambient_emit=0.03)
    build_alley_haze_ribbons(col, frames, mat_al_w, mat_al_j)

    # 3. Bustling Mong Kok Rain Crowds (61 glossy wet-poncho pedestrians + 3 aproned hawker vendors; ZERO taxis!)
    build_kowloon_pedestrians(col)

    # 4. Subtle Indoor Dust Motes near L.FLOOR_LAMP + streetlamp moths
    build_motes_and_moths(col, frames)

    # 5. Clean static mesh batching for any remaining non-animated single-material subparts (preserving all *_root!)
    bkit.batch_static_meshes(col, f"{AREA}_static", exclude_fn=lambda o: o.name.endswith("_root"))

    bkit.publish(AREA, col)


if __name__ == "__main__":
    build()
