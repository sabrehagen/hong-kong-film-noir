"""Lower-body character (BODY) builder for Hong Kong Neon Rain POV (v2).
Publishes: publish/BODY.blend (collection BODY)

STRICT NO-HANDS RULE:
  - ZERO hands, wrists, forearms, arms, or sleeves!
  - Builds ONLY:
      1. Relaxed washed charcoal-black Hong Kong streetwear utility cargo trousers
         (Pelvis -> Wide Thighs -> Knees -> Shins -> Bunched Rain-Damp Cuffs) with sculpted
         3D side bellows cargo pockets + overhanging angled top flaps, heavy organic canvas
         drape folds, and ripstop/canvas weave shading matching 02_hk_v2_pavement_shoes.png.
      2. Chunky black waterproof trail-runner streetwear boots / rain sneakers (left & right)
         with aggressive 3D protruding lug outsole teeth, thick molded matte-black rubber toe
         bumper guard, layered glossy-wet TPU side support cage overlays over textured
         charcoal-black ballistic ripstop/Gore-Tex mesh, dark webbing speed-lacing loops,
         thick dark braided round trail laces + compact tucked bow, wet raindrop clearcoat
         beading, muddy street grit splatters, and dark wet charcoal ribbed ankle sock.
      3. Subtle headless upper-torso silhouette positioned behind camera (for shadows/reflections,
         strictly >= 0.25m from EYE on all 1800 frames).
  - Bakes smooth, zero-sliding analytic 2-bone IK animation across all 1800 frames locked directly
    to core/camera.json, core/footsteps.json, and core/ground.py.
"""
import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground
import bkit


# Leg proportions (1.79m adult matching EYE.stand = 1.68m)
HIP_HALF_W = 0.105
L_THIGH = 0.450
L_SHIN = 0.440
ANKLE_H = 0.080  # ankle joint height above ground when shoe sole sits flush on z=0
REST_HIP_Z = ANKLE_H + L_SHIN + L_THIGH  # 0.970m
REST_KNEE_Z = ANKLE_H + L_SHIN           # 0.520m


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def smootherstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def quat_to_fwd_xy(q):
    """Extract horizontal forward direction (fx, fy) and yaw_deg from Blender camera quat."""
    w, x, y, z = q
    # Camera forward is local -Z
    fx = -(2 * (x * z + w * y))
    fy = -(2 * (y * z - w * x))
    n = math.hypot(fx, fy)
    if n < 1e-6:
        return (0.0, 1.0, 0.0)
    fx /= n
    fy /= n
    # yaw=0 -> +Y (0, 1); yaw + = left (-X)
    yaw_deg = math.degrees(math.atan2(-fx, fy))
    return (fx, fy, yaw_deg)


def unwrap_angles_deg(angles):
    out = [angles[0]]
    for a in angles[1:]:
        prev = out[-1]
        d = (a - prev + 180.0) % 360.0 - 180.0
        out.append(prev + d)
    return out


def gauss_smooth_list(vals, sigma):
    if sigma <= 0.1:
        return list(vals)
    r = int(math.ceil(3.5 * sigma))
    ks = [math.exp(-0.5 * (k / sigma) ** 2) for k in range(-r, r + 1)]
    s = sum(ks)
    ks = [v / s for v in ks]
    n = len(vals)
    out = [0.0] * n
    for i in range(n):
        acc = 0.0
        for j, w in enumerate(ks):
            idx = max(0, min(n - 1, i + j - r))
            acc += vals[idx] * w
        out[i] = acc
    return out


def solve_2bone_ik(hip, ankle, pole_dir, l1=L_THIGH, l2=L_SHIN):
    """Analytic 2-bone leg IK in 3D. Returns knee world Vector."""
    v = ankle - hip
    d = v.length
    min_d = abs(l1 - l2) + 0.02
    max_d = (l1 + l2) - 0.004
    d_clamped = max(min_d, min(max_d, d))
    if d < 1e-6:
        v_dir = Vector((0, 0, -1))
    else:
        v_dir = v / d

    # Law of cosines for angle at hip
    cos_a = (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)
    cos_a = max(-1.0, min(1.0, cos_a))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))

    # Orthogonalize pole_dir against v_dir (knee bends forward!)
    p = pole_dir - v_dir * pole_dir.dot(v_dir)
    if p.length < 1e-5:
        p = Vector((0, 1, 0)) - v_dir * v_dir.y
    p.normalize()

    knee = hip + v_dir * (l1 * cos_a) + p * (l1 * sin_a)
    return knee


def bone_matrix_from_head_tail(head, tail, fwd_hint):
    """Build world 4x4 matrix for a bone with origin at head, +Y along (tail-head), +Z toward fwd_hint."""
    y_axis = tail - head
    if y_axis.length < 1e-6:
        y_axis = Vector((0, 0, -1))
    else:
        y_axis.normalize()
    z_axis = fwd_hint - y_axis * fwd_hint.dot(y_axis)
    if z_axis.length < 1e-5:
        z_axis = Vector((0, 1, 0)) - y_axis * y_axis.y
        if z_axis.length < 1e-5:
            z_axis = Vector((1, 0, 0))
    z_axis.normalize()
    x_axis = y_axis.cross(z_axis).normalized()
    z_axis = x_axis.cross(y_axis).normalized()

    m = Matrix.Identity(4)
    m[0][0], m[1][0], m[2][0] = x_axis.x, x_axis.y, x_axis.z
    m[0][1], m[1][1], m[2][1] = y_axis.x, y_axis.y, y_axis.z
    m[0][2], m[1][2], m[2][2] = z_axis.x, z_axis.y, z_axis.z
    m[0][3], m[1][3], m[2][3] = head.x, head.y, head.z
    return m


# ----------------------------------------------------------------------
# MATERIALS (Washed Charcoal Utility Cargo Canvas + Waterproof Trail Boot PBR)
# ----------------------------------------------------------------------
def build_materials():
    mats = {}

    # 1. Authentic Washed Dark Charcoal Heavyweight Cotton Twill Cargo Trousers (Round 11 Photorealism Upgrade!)
    # Raised baked Col_CreaseAO floor (0.64), lifted washed charcoal twill albedo & worn fold-crest highlights
    # targeting Gold 02 (median 38-44, std >= 14), resolved woven diagonal cotton twill micro-bump,
    # crisp pocket-flap/vertical-seam wear, and subtle wet raindrop damp speckles on upward-facing thighs/shins!
    mat_cargo = bkit.load_ph_pbr(
        "BODY_Mat_CargoCanvas",
        "denim_fabric",
        uv_scale=(14.0, 14.0),
        color_mult=(1.0, 1.0, 1.0),
        rough_mul=0.35,
        rough_add=0.55,
        bump_strength=0.30,
    )
    nt = mat_cargo.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Convert loaded 2K fabric diffuse to grayscale yarn micro-variation (washed charcoal twill grain!)
    orig_bw_sock = None
    if bsdf.inputs["Base Color"].is_linked:
        orig_sock = bsdf.inputs["Base Color"].links[0].from_socket
        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(orig_sock, rgb2bw.inputs["Color"])
        orig_bw_sock = rgb2bw.outputs["Val"]

    # Macro enzyme-washed cool slate-charcoal mottling (broad organic vintage wash — zero blotchy camo!)
    ns_wash = nt.nodes.new("ShaderNodeTexNoise")
    ns_wash.inputs["Scale"].default_value = 6.5
    ns_wash.inputs["Detail"].default_value = 10.0
    ns_wash.inputs["Roughness"].default_value = 0.72
    ns_wash.inputs["Distortion"].default_value = 0.55
    nt.links.new(tc.outputs["Generated"], ns_wash.inputs["Vector"])

    # (A) Resolved diagonal woven cotton twill micro-texture in UV space (crisp fine woven twill rib + yarn micro-grain!)
    w_diag = nt.nodes.new("ShaderNodeTexWave")
    w_diag.wave_type = "BANDS"
    w_diag.bands_direction = "DIAGONAL"
    w_diag.inputs["Scale"].default_value = 195.0
    w_diag.inputs["Distortion"].default_value = 0.35
    w_diag.inputs["Detail"].default_value = 3.5
    w_diag.inputs["Detail Scale"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], w_diag.inputs["Vector"])

    w_warp = nt.nodes.new("ShaderNodeTexWave")
    w_warp.wave_type = "BANDS"
    w_warp.bands_direction = "X"
    w_warp.inputs["Scale"].default_value = 175.0
    w_warp.inputs["Distortion"].default_value = 0.22
    w_warp.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], w_warp.inputs["Vector"])

    w_weft = nt.nodes.new("ShaderNodeTexWave")
    w_weft.wave_type = "BANDS"
    w_weft.bands_direction = "Y"
    w_weft.inputs["Scale"].default_value = 175.0
    w_weft.inputs["Distortion"].default_value = 0.22
    w_weft.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["UV"], w_weft.inputs["Vector"])

    ns_yarn = nt.nodes.new("ShaderNodeTexNoise")
    ns_yarn.inputs["Scale"].default_value = 320.0
    ns_yarn.inputs["Detail"].default_value = 8.0
    ns_yarn.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["UV"], ns_yarn.inputs["Vector"])

    m_ww = nt.nodes.new("ShaderNodeMath"); m_ww.operation = "MULTIPLY_ADD"
    m_ww.inputs[1].default_value = 0.50
    nt.links.new(w_warp.outputs["Fac"], m_ww.inputs[0])
    nt.links.new(w_weft.outputs["Fac"], m_ww.inputs[2])

    m_tw0 = nt.nodes.new("ShaderNodeMath"); m_tw0.operation = "MULTIPLY_ADD"
    m_tw0.inputs[1].default_value = 0.45
    nt.links.new(m_ww.outputs["Value"], m_tw0.inputs[0])
    nt.links.new(w_diag.outputs["Fac"], m_tw0.inputs[2])

    m_twill = nt.nodes.new("ShaderNodeMath"); m_twill.operation = "MULTIPLY_ADD"
    m_twill.inputs[1].default_value = 0.36
    nt.links.new(ns_yarn.outputs["Fac"], m_twill.inputs[0])
    nt.links.new(m_tw0.outputs["Value"], m_twill.inputs[2])

    # (B) Subtle fine cotton-canvas crease grain (crisp fabric tension, zero blobby clay!)
    ns_wrinkle = nt.nodes.new("ShaderNodeTexNoise")
    ns_wrinkle.inputs["Scale"].default_value = 42.0
    ns_wrinkle.inputs["Detail"].default_value = 10.0
    ns_wrinkle.inputs["Roughness"].default_value = 0.78
    ns_wrinkle.inputs["Distortion"].default_value = 0.55
    nt.links.new(tc.outputs["Generated"], ns_wrinkle.inputs["Vector"])

    # Chain (1) subtle fine canvas grain bump -> (2) crisp woven diagonal cotton twill micro-bump (Strength 0.94)!
    bmp_wr = nt.nodes.new("ShaderNodeBump")
    bmp_wr.inputs["Strength"].default_value = 0.34
    bmp_wr.inputs["Distance"].default_value = 0.0036
    nt.links.new(ns_wrinkle.outputs["Fac"], bmp_wr.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.new(prev_n, bmp_wr.inputs["Normal"])

    bmp_wv = nt.nodes.new("ShaderNodeBump")
    bmp_wv.inputs["Strength"].default_value = 0.94
    bmp_wv.inputs["Distance"].default_value = 0.0030
    nt.links.new(m_twill.outputs["Value"], bmp_wv.inputs["Height"])
    nt.links.new(bmp_wr.outputs["Normal"], bmp_wv.inputs["Normal"])
    nt.links.new(bmp_wv.outputs["Normal"], bsdf.inputs["Normal"])

    # Baked smooth vertex-color crease AO + fold-crest ridge wear (`Col_CreaseAO` — ZERO raytraced ShaderNodeAmbientOcclusion!)
    # R channel = smooth baked crease AO; G channel = baked fold-crest & pocket-hem ridge wear!
    attr_ao = nt.nodes.new("ShaderNodeAttribute")
    attr_ao.attribute_name = "Col_CreaseAO"
    sep_ao = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_ao.outputs["Color"], sep_ao.inputs["Color"])

    # Full-range AO-driven wash modulation: deep pinched fold valleys drop cleanly into dark charcoal!
    ao_wear = nt.nodes.new("ShaderNodeMapRange")
    ao_wear.inputs["From Min"].default_value = 0.50
    ao_wear.inputs["From Max"].default_value = 0.94
    ao_wear.inputs["To Min"].default_value = 0.00
    ao_wear.inputs["To Max"].default_value = 0.44
    ao_wear.clamp = True
    nt.links.new(sep_ao.outputs["Red"], ao_wear.inputs["Value"])

    # Strong sculpted fold-crest & sewn pocket-hem chalky wear highlight (tracks 3D cloth ridges, matching Gold 02!)
    ridge_wear = nt.nodes.new("ShaderNodeMapRange")
    ridge_wear.inputs["From Min"].default_value = 0.14
    ridge_wear.inputs["From Max"].default_value = 0.72
    ridge_wear.inputs["To Min"].default_value = 0.0
    ridge_wear.inputs["To Max"].default_value = 0.88
    ridge_wear.clamp = True
    nt.links.new(sep_ao.outputs["Green"], ridge_wear.inputs["Value"])

    # Upward-facing crest dust/wash gated strictly by ridge_wear so deep fold valleys stay dark charcoal!
    sep_n_c = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n_c.inputs["Vector"])
    ridge_up = nt.nodes.new("ShaderNodeMapRange")
    ridge_up.inputs["From Min"].default_value = 0.40
    ridge_up.inputs["From Max"].default_value = 0.95
    ridge_up.inputs["To Min"].default_value = 0.0
    ridge_up.inputs["To Max"].default_value = 0.18
    ridge_up.clamp = True
    nt.links.new(sep_n_c.outputs["Z"], ridge_up.inputs["Value"])
    m_ru = nt.nodes.new("ShaderNodeMath"); m_ru.operation = "MULTIPLY"
    nt.links.new(ridge_up.outputs["Result"], m_ru.inputs[0])
    nt.links.new(ridge_wear.outputs["Result"], m_ru.inputs[1])

    # Crisp Pointiness wear strictly along sewn pocket-flap hems, vertical seams & pinched fold crests!
    pt_wear = nt.nodes.new("ShaderNodeMapRange")
    pt_wear.inputs["From Min"].default_value = 0.502
    pt_wear.inputs["From Max"].default_value = 0.532
    pt_wear.inputs["To Min"].default_value = 0.0
    pt_wear.inputs["To Max"].default_value = 0.68
    pt_wear.clamp = True
    nt.links.new(geom.outputs["Pointiness"], pt_wear.inputs["Value"])

    # Smooth vintage enzyme-wash variation (broad subtle fade, zero camo spots!)
    wash_rmp = nt.nodes.new("ShaderNodeMapRange")
    wash_rmp.inputs["From Min"].default_value = 0.25
    wash_rmp.inputs["From Max"].default_value = 0.75
    wash_rmp.inputs["To Min"].default_value = 0.65
    wash_rmp.inputs["To Max"].default_value = 1.35
    wash_rmp.clamp = True
    nt.links.new(ns_wash.outputs["Fac"], wash_rmp.inputs["Value"])

    m_wa = nt.nodes.new("ShaderNodeMath"); m_wa.operation = "MULTIPLY"; m_wa.use_clamp = True
    nt.links.new(wash_rmp.outputs["Result"], m_wa.inputs[0])
    nt.links.new(ao_wear.outputs["Result"], m_wa.inputs[1])

    m_w2 = nt.nodes.new("ShaderNodeMath"); m_w2.operation = "ADD"; m_w2.use_clamp = True
    nt.links.new(m_wa.outputs["Value"], m_w2.inputs[0])
    nt.links.new(ridge_wear.outputs["Result"], m_w2.inputs[1])

    m_w3 = nt.nodes.new("ShaderNodeMath"); m_w3.operation = "ADD"; m_w3.use_clamp = True
    nt.links.new(m_w2.outputs["Value"], m_w3.inputs[0])
    nt.links.new(pt_wear.outputs["Result"], m_w3.inputs[1])

    m_fade = nt.nodes.new("ShaderNodeMath"); m_fade.operation = "ADD"; m_fade.use_clamp = True
    nt.links.new(m_w3.outputs["Value"], m_fade.inputs[0])
    nt.links.new(m_ru.outputs["Value"], m_fade.inputs[1])

    # Authentic Gold 02 high-contrast washed charcoal heavyweight cotton twill (targets median 38-44, std >= 14-18 under AgX!)
    # Deep pinched fold troughs (0.004) -> washed charcoal body (0.024) -> faded drape ridges (0.088) -> chalky worn crests (0.195)!
    cr_col = nt.nodes.new("ShaderNodeValToRGB")
    cr_col.color_ramp.elements[0].position = 0.16
    cr_col.color_ramp.elements[0].color = (0.004, 0.0045, 0.0052, 1.0)
    e_mid1 = cr_col.color_ramp.elements.new(0.42)
    e_mid1.color = (0.024, 0.0255, 0.0285, 1.0)
    e_mid2 = cr_col.color_ramp.elements.new(0.70)
    e_mid2.color = (0.088, 0.092, 0.100, 1.0)
    cr_col.color_ramp.elements[3].position = 0.92
    cr_col.color_ramp.elements[3].color = (0.195, 0.202, 0.216, 1.0)
    nt.links.new(m_fade.outputs["Value"], cr_col.inputs["Fac"])

    # Tactile yarn weave albedo modulation (0.62..1.38 so diagonal cotton twill weave reads crisply in Shot 02!)
    wv_rmp = nt.nodes.new("ShaderNodeMapRange")
    wv_rmp.inputs["From Min"].default_value = 0.28
    wv_rmp.inputs["From Max"].default_value = 1.65
    wv_rmp.inputs["To Min"].default_value = 0.62
    wv_rmp.inputs["To Max"].default_value = 1.38
    wv_rmp.clamp = True
    nt.links.new(m_twill.outputs["Value"], wv_rmp.inputs["Value"])

    yarn_fac_sock = wv_rmp.outputs["Result"]
    if orig_bw_sock is not None:
        bw_rmp = nt.nodes.new("ShaderNodeMapRange")
        bw_rmp.inputs["From Min"].default_value = 0.02
        bw_rmp.inputs["From Max"].default_value = 0.28
        bw_rmp.inputs["To Min"].default_value = 0.72
        bw_rmp.inputs["To Max"].default_value = 1.32
        bw_rmp.clamp = True
        nt.links.new(orig_bw_sock, bw_rmp.inputs["Value"])
        m_y = nt.nodes.new("ShaderNodeMath"); m_y.operation = "MULTIPLY"
        nt.links.new(wv_rmp.outputs["Result"], m_y.inputs[0])
        nt.links.new(bw_rmp.outputs["Result"], m_y.inputs[1])
        yarn_fac_sock = m_y.outputs["Value"]

    # Rain-damp lower cuffs (uneven capillary wicking up bottom ~17cm: darkens gently to 0.68x without crushing to black!)
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])
    ns_wet = nt.nodes.new("ShaderNodeTexNoise")
    ns_wet.inputs["Scale"].default_value = 10.5
    ns_wet.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Generated"], ns_wet.inputs["Vector"])

    z_pert = nt.nodes.new("ShaderNodeMath"); z_pert.operation = "MULTIPLY_ADD"
    z_pert.inputs[1].default_value = 0.075
    nt.links.new(ns_wet.outputs["Fac"], z_pert.inputs[0])
    nt.links.new(sep_g.outputs["Z"], z_pert.inputs[2])

    wet_cuff = nt.nodes.new("ShaderNodeMapRange")
    wet_cuff.inputs["From Min"].default_value = 0.02
    wet_cuff.inputs["From Max"].default_value = 0.19
    wet_cuff.inputs["To Min"].default_value = 1.0  # rain-damp hem cuff
    wet_cuff.inputs["To Max"].default_value = 0.0  # misty washed charcoal upper leg
    wet_cuff.clamp = True
    nt.links.new(z_pert.outputs["Value"], wet_cuff.inputs["Value"])

    # Subtle wet raindrop damp speckles scattered on upward-facing front thighs/shins (darkened absorbed rain spots!)
    vor_rd1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_rd1.feature = "F1"
    vor_rd1.inputs["Scale"].default_value = 36.0
    nt.links.new(tc.outputs["UV"], vor_rd1.inputs["Vector"])
    rd_spot1 = nt.nodes.new("ShaderNodeMapRange")
    rd_spot1.interpolation_type = "SMOOTHSTEP"
    rd_spot1.inputs["From Min"].default_value = 0.0
    rd_spot1.inputs["From Max"].default_value = 0.17
    rd_spot1.inputs["To Min"].default_value = 1.0
    rd_spot1.inputs["To Max"].default_value = 0.0
    rd_spot1.clamp = True
    nt.links.new(vor_rd1.outputs["Distance"], rd_spot1.inputs["Value"])
    rd_id1 = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(vor_rd1.outputs["Color"], rd_id1.inputs["Color"])
    rd_g1 = nt.nodes.new("ShaderNodeMapRange")
    rd_g1.inputs["From Min"].default_value = 0.66
    rd_g1.inputs["From Max"].default_value = 0.72
    rd_g1.inputs["To Min"].default_value = 0.0
    rd_g1.inputs["To Max"].default_value = 1.0
    rd_g1.clamp = True
    nt.links.new(rd_id1.outputs["Val"], rd_g1.inputs["Value"])
    m_rd1 = nt.nodes.new("ShaderNodeMath"); m_rd1.operation = "MULTIPLY"
    nt.links.new(rd_spot1.outputs["Result"], m_rd1.inputs[0])
    nt.links.new(rd_g1.outputs["Result"], m_rd1.inputs[1])

    vor_rd2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_rd2.feature = "F1"
    vor_rd2.inputs["Scale"].default_value = 68.0
    nt.links.new(tc.outputs["UV"], vor_rd2.inputs["Vector"])
    rd_spot2 = nt.nodes.new("ShaderNodeMapRange")
    rd_spot2.interpolation_type = "SMOOTHSTEP"
    rd_spot2.inputs["From Min"].default_value = 0.0
    rd_spot2.inputs["From Max"].default_value = 0.16
    rd_spot2.inputs["To Min"].default_value = 0.85
    rd_spot2.inputs["To Max"].default_value = 0.0
    rd_spot2.clamp = True
    nt.links.new(vor_rd2.outputs["Distance"], rd_spot2.inputs["Value"])
    rd_id2 = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(vor_rd2.outputs["Color"], rd_id2.inputs["Color"])
    rd_g2 = nt.nodes.new("ShaderNodeMapRange")
    rd_g2.inputs["From Min"].default_value = 0.70
    rd_g2.inputs["From Max"].default_value = 0.76
    rd_g2.inputs["To Min"].default_value = 0.0
    rd_g2.inputs["To Max"].default_value = 1.0
    rd_g2.clamp = True
    nt.links.new(rd_id2.outputs["Val"], rd_g2.inputs["Value"])
    m_rd2 = nt.nodes.new("ShaderNodeMath"); m_rd2.operation = "MULTIPLY"
    nt.links.new(rd_spot2.outputs["Result"], m_rd2.inputs[0])
    nt.links.new(rd_g2.outputs["Result"], m_rd2.inputs[1])

    m_rd_raw = nt.nodes.new("ShaderNodeMath"); m_rd_raw.operation = "MAXIMUM"; m_rd_raw.use_clamp = True
    nt.links.new(m_rd1.outputs["Value"], m_rd_raw.inputs[0])
    nt.links.new(m_rd2.outputs["Value"], m_rd_raw.inputs[1])

    rd_up = nt.nodes.new("ShaderNodeMapRange")
    rd_up.inputs["From Min"].default_value = 0.22
    rd_up.inputs["From Max"].default_value = 0.65
    rd_up.inputs["To Min"].default_value = 0.0
    rd_up.inputs["To Max"].default_value = 1.0
    rd_up.clamp = True
    nt.links.new(sep_n_c.outputs["Z"], rd_up.inputs["Value"])

    m_rd_mask = nt.nodes.new("ShaderNodeMath"); m_rd_mask.operation = "MULTIPLY"; m_rd_mask.use_clamp = True
    nt.links.new(m_rd_raw.outputs["Value"], m_rd_mask.inputs[0])
    nt.links.new(rd_up.outputs["Result"], m_rd_mask.inputs[1])

    rain_dark = nt.nodes.new("ShaderNodeMapRange")
    rain_dark.inputs["From Min"].default_value = 0.0
    rain_dark.inputs["From Max"].default_value = 1.0
    rain_dark.inputs["To Min"].default_value = 1.0
    rain_dark.inputs["To Max"].default_value = 0.68
    rain_dark.clamp = True
    nt.links.new(m_rd_mask.outputs["Value"], rain_dark.inputs["Value"])

    cuff_dark = nt.nodes.new("ShaderNodeMapRange")
    cuff_dark.inputs["From Min"].default_value = 0.0
    cuff_dark.inputs["From Max"].default_value = 1.0
    cuff_dark.inputs["To Min"].default_value = 1.0
    cuff_dark.inputs["To Max"].default_value = 0.68
    cuff_dark.clamp = True
    nt.links.new(wet_cuff.outputs["Result"], cuff_dark.inputs["Value"])

    # Raised baked-vertex crease AO floor (0.62..1.00 — rich sculpted fold modulation WITHOUT crushing to black!)
    ao_dark = nt.nodes.new("ShaderNodeMapRange")
    ao_dark.inputs["From Min"].default_value = 0.28
    ao_dark.inputs["From Max"].default_value = 0.88
    ao_dark.inputs["To Min"].default_value = 0.62
    ao_dark.inputs["To Max"].default_value = 1.00
    ao_dark.clamp = True
    nt.links.new(sep_ao.outputs["Red"], ao_dark.inputs["Value"])

    m_cd0 = nt.nodes.new("ShaderNodeMath"); m_cd0.operation = "MULTIPLY"
    nt.links.new(cuff_dark.outputs["Result"], m_cd0.inputs[0])
    nt.links.new(rain_dark.outputs["Result"], m_cd0.inputs[1])

    m_cd = nt.nodes.new("ShaderNodeMath"); m_cd.operation = "MULTIPLY"
    nt.links.new(m_cd0.outputs["Value"], m_cd.inputs[0])
    nt.links.new(ao_dark.outputs["Result"], m_cd.inputs[1])

    m_tot = nt.nodes.new("ShaderNodeMath"); m_tot.operation = "MULTIPLY"
    nt.links.new(m_cd.outputs["Value"], m_tot.inputs[0])
    nt.links.new(yarn_fac_sock, m_tot.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"; mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0
    nt.links.new(cr_col.outputs["Color"], mix_col.inputs[6])
    nt.links.new(m_tot.outputs["Value"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Roughness: authentic matte heavyweight cotton twill (0.82..0.92), subtly damp in raindrop spots & lower cuffs (0.58)
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    r_leg = nt.nodes.new("ShaderNodeMapRange")
    r_leg.inputs["From Min"].default_value = 0.15
    r_leg.inputs["From Max"].default_value = 0.85
    r_leg.inputs["To Min"].default_value = 0.82
    r_leg.inputs["To Max"].default_value = 0.92
    r_leg.clamp = True
    nt.links.new(ns_wrinkle.outputs["Fac"], r_leg.inputs["Value"])

    m_wet_any = nt.nodes.new("ShaderNodeMath"); m_wet_any.operation = "MAXIMUM"; m_wet_any.use_clamp = True
    nt.links.new(wet_cuff.outputs["Result"], m_wet_any.inputs[0])
    nt.links.new(m_rd_mask.outputs["Value"], m_wet_any.inputs[1])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    r_mix.inputs["B"].default_value = 0.58  # damp cotton cuff & rain speckles (zero clay/neoprene gloss!)
    nt.links.new(m_wet_any.outputs["Value"], r_mix.inputs["Factor"])
    nt.links.new(r_leg.outputs["Result"], r_mix.inputs["A"])
    nt.links.new(r_mix.outputs["Result"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        m_cw = nt.nodes.new("ShaderNodeMath"); m_cw.operation = "MULTIPLY"
        m_cw.inputs[1].default_value = 0.04
        nt.links.new(m_wet_any.outputs["Value"], m_cw.inputs[0])
        nt.links.new(m_cw.outputs["Value"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.30
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.08  # subtle brushed cotton twill microfiber catch
        bsdf.inputs["Sheen Roughness"].default_value = 0.72
    if "Sheen Tint" in bsdf.inputs:
        try:
            bsdf.inputs["Sheen Tint"].default_value = (0.62, 0.65, 0.70, 1.0)
        except Exception:
            pass
    mats["denim"] = mat_cargo

    # 1B. Crisp Tonal Washed-Charcoal Heavy-Gauge Double-Needle Top-Stitching Thread (cargo pocket flaps & vertical seams!)
    mat_stitch = bpy.data.materials.new("BODY_Mat_CargoStitch")
    nt_st = mat_stitch.node_tree
    bs_st = nt_st.nodes["Principled BSDF"]
    tc_st = nt_st.nodes.new("ShaderNodeTexCoord")
    w_st = nt_st.nodes.new("ShaderNodeTexWave")
    w_st.wave_type = "BANDS"; w_st.bands_direction = "Z"
    w_st.inputs["Scale"].default_value = 145.0; w_st.inputs["Distortion"].default_value = 0.12
    nt_st.links.new(tc_st.outputs["Generated"], w_st.inputs["Vector"])
    cr_st = nt_st.nodes.new("ShaderNodeValToRGB")
    cr_st.color_ramp.elements[0].position = 0.24
    cr_st.color_ramp.elements[0].color = (0.028, 0.030, 0.034, 1.0)  # recessed needle-hole trough
    cr_st.color_ramp.elements[1].position = 0.54
    cr_st.color_ramp.elements[1].color = (0.135, 0.140, 0.150, 1.0)  # crisp readable washed charcoal top-stitching thread
    nt_st.links.new(w_st.outputs["Fac"], cr_st.inputs["Fac"])
    nt_st.links.new(cr_st.outputs["Color"], bs_st.inputs["Base Color"])
    bs_st.inputs["Roughness"].default_value = 0.80
    if "Specular IOR Level" in bs_st.inputs:
        bs_st.inputs["Specular IOR Level"].default_value = 0.18
    bmp_st = nt_st.nodes.new("ShaderNodeBump")
    bmp_st.inputs["Strength"].default_value = 0.78; bmp_st.inputs["Distance"].default_value = 0.0018
    nt_st.links.new(w_st.outputs["Fac"], bmp_st.inputs["Height"])
    nt_st.links.new(bmp_st.outputs["Normal"], bs_st.inputs["Normal"])
    mats["stitch"] = mat_stitch

    # Helper: Photorealistic trail-boot surface + DENSE GLISTENING 0.8-2.5mm BEADED RAINDROPS + street grit!
    # Broad leather stays natural damp (Coat <= 0.14), while localized upward-facing Voronoi F1 raindrop domes get
    # sharp Roughness = 0.04, Coat Weight = 1.0, Coat Roughness = 0.04, Bump = 0.55 ONLY on droplet tops!
    def add_rain_grit_fx(
        nt, bsdf, tc, base_col_sock,
        rough_dry, rough_wet,
        dirt_col=(0.055, 0.050, 0.044),
        dirt_strength=0.30,
        toe_bias=0.55,
        spec_ior=0.45,
        base_coat=0.72,
        coat_rough=0.09,
        droplet_strength=1.0,
        droplet_scale=24.0,
        droplet_bump=0.55,
        prev_normal_sock=None,
    ):
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior

        gen = tc.outputs["Generated"]
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(gen, sep.inputs["Vector"])

        oinfo = nt.nodes.new("ShaderNodeObjectInfo")
        v_off = nt.nodes.new("ShaderNodeCombineXYZ")
        m_rx = nt.nodes.new("ShaderNodeMath"); m_rx.operation = "MULTIPLY"; m_rx.inputs[1].default_value = 19.7
        m_ry = nt.nodes.new("ShaderNodeMath"); m_ry.operation = "MULTIPLY"; m_ry.inputs[1].default_value = 31.3
        nt.links.new(oinfo.outputs["Random"], m_rx.inputs[0])
        nt.links.new(oinfo.outputs["Random"], m_ry.inputs[0])
        nt.links.new(m_rx.outputs["Value"], v_off.inputs["X"])
        nt.links.new(m_ry.outputs["Value"], v_off.inputs["Y"])

        v_add = nt.nodes.new("ShaderNodeVectorMath"); v_add.operation = "ADD"
        nt.links.new(gen, v_add.inputs[0])
        nt.links.new(v_off.outputs["Vector"], v_add.inputs[1])
        gen_u = v_add.outputs["Vector"]

        # 1) Subtle dark street grit & micro-roughness variation
        ns_scuff = nt.nodes.new("ShaderNodeTexNoise")
        ns_scuff.inputs["Scale"].default_value = 11.5
        ns_scuff.inputs["Detail"].default_value = 8.0
        ns_scuff.inputs["Roughness"].default_value = 0.75
        ns_scuff.inputs["Distortion"].default_value = 0.45
        nt.links.new(gen_u, ns_scuff.inputs["Vector"])

        vor_grit = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_grit.feature = "F1"
        vor_grit.inputs["Scale"].default_value = 48.0
        nt.links.new(gen_u, vor_grit.inputs["Vector"])

        splat = nt.nodes.new("ShaderNodeMapRange")
        splat.inputs["From Min"].default_value = 0.03
        splat.inputs["From Max"].default_value = 0.16
        splat.inputs["To Min"].default_value = 1.0
        splat.inputs["To Max"].default_value = 0.0
        splat.clamp = True
        nt.links.new(vor_grit.outputs["Distance"], splat.inputs["Value"])

        low_z = nt.nodes.new("ShaderNodeMapRange")
        low_z.inputs["From Min"].default_value = 0.02
        low_z.inputs["From Max"].default_value = 0.40
        low_z.inputs["To Min"].default_value = 1.0
        low_z.inputs["To Max"].default_value = 0.06
        low_z.clamp = True
        nt.links.new(sep.outputs["Z"], low_z.inputs["Value"])

        front_y = nt.nodes.new("ShaderNodeMapRange")
        front_y.inputs["From Min"].default_value = 0.58
        front_y.inputs["From Max"].default_value = 0.96
        front_y.inputs["To Min"].default_value = 0.08
        front_y.inputs["To Max"].default_value = 0.65
        front_y.clamp = True
        nt.links.new(sep.outputs["Y"], front_y.inputs["Value"])

        zone = nt.nodes.new("ShaderNodeMath"); zone.operation = "MULTIPLY_ADD"
        zone.inputs[1].default_value = toe_bias * 0.45
        nt.links.new(front_y.outputs["Result"], zone.inputs[0])
        nt.links.new(low_z.outputs["Result"], zone.inputs[2])

        # Baked smooth vertex-color crevice AO (`Col_CreaseAO` — ZERO raytraced ShaderNodeAmbientOcclusion!)
        attr_b = nt.nodes.new("ShaderNodeAttribute")
        attr_b.attribute_name = "Col_CreaseAO"
        sep_b = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(attr_b.outputs["Color"], sep_b.inputs["Color"])
        crev = nt.nodes.new("ShaderNodeMapRange")
        crev.inputs["From Min"].default_value = 0.22
        crev.inputs["From Max"].default_value = 0.80
        crev.inputs["To Min"].default_value = 0.38
        crev.inputs["To Max"].default_value = 0.0
        crev.clamp = True
        nt.links.new(sep_b.outputs["Red"], crev.inputs["Value"])

        smudge = nt.nodes.new("ShaderNodeMapRange")
        smudge.inputs["From Min"].default_value = 0.60
        smudge.inputs["From Max"].default_value = 0.86
        smudge.inputs["To Min"].default_value = 0.0
        smudge.inputs["To Max"].default_value = 0.48
        smudge.clamp = True
        nt.links.new(ns_scuff.outputs["Fac"], smudge.inputs["Value"])

        m_sp = nt.nodes.new("ShaderNodeMath"); m_sp.operation = "MULTIPLY"; m_sp.inputs[1].default_value = 0.70
        nt.links.new(splat.outputs["Result"], m_sp.inputs[0])

        a_sg = nt.nodes.new("ShaderNodeMath"); a_sg.operation = "ADD"; a_sg.use_clamp = True
        nt.links.new(smudge.outputs["Result"], a_sg.inputs[0])
        nt.links.new(m_sp.outputs["Value"], a_sg.inputs[1])

        m_z = nt.nodes.new("ShaderNodeMath"); m_z.operation = "MULTIPLY"; m_z.use_clamp = True
        nt.links.new(a_sg.outputs["Value"], m_z.inputs[0])
        nt.links.new(zone.outputs["Value"], m_z.inputs[1])

        m_all = nt.nodes.new("ShaderNodeMath"); m_all.operation = "MAXIMUM"; m_all.use_clamp = True
        nt.links.new(m_z.outputs["Value"], m_all.inputs[0])
        nt.links.new(crev.outputs["Result"], m_all.inputs[1])

        m_str = nt.nodes.new("ShaderNodeMath"); m_str.operation = "MULTIPLY"; m_str.inputs[1].default_value = dirt_strength
        nt.links.new(m_all.outputs["Value"], m_str.inputs[0])

        mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
        mix_c.inputs[7].default_value = (*dirt_col, 1.0)
        nt.links.new(m_str.outputs["Value"], mix_c.inputs["Factor"])
        nt.links.new(base_col_sock, mix_c.inputs[6])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        # Organic surface roughness variation
        ns_r = nt.nodes.new("ShaderNodeTexNoise")
        ns_r.inputs["Scale"].default_value = 34.0
        ns_r.inputs["Detail"].default_value = 8.0
        ns_r.inputs["Roughness"].default_value = 0.72
        nt.links.new(gen_u, ns_r.inputs["Vector"])

        m_rvar = nt.nodes.new("ShaderNodeMath"); m_rvar.operation = "MAXIMUM"; m_rvar.use_clamp = True
        nt.links.new(ns_r.outputs["Fac"], m_rvar.inputs[0])
        nt.links.new(m_str.outputs["Value"], m_rvar.inputs[1])

        rmp_r = nt.nodes.new("ShaderNodeMapRange")
        rmp_r.inputs["From Min"].default_value = 0.18
        rmp_r.inputs["From Max"].default_value = 0.85
        rmp_r.inputs["To Min"].default_value = rough_wet
        rmp_r.inputs["To Max"].default_value = rough_dry
        rmp_r.clamp = True
        nt.links.new(m_rvar.outputs["Value"], rmp_r.inputs["Value"])
        nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

        # 2) DENSE GLISTENING 0.8-2.5 mm BEADED RAINDROPS ON UPWARD-FACING TOE CAPS & MUDGUARDS!
        #    Note: boot UV = local_meters * 4.5 (1.0 UV unit = 222 mm!).
        #    - Layer 1 (Scale ~ 24 in UV -> 9.25mm cells, radius 0.135 -> ~2.5mm diameter glistening droplets!)
        #    - Layer 2 (Scale ~ 54 in UV -> 4.11mm cells, radius 0.130 -> ~1.1mm diameter micro-beads!)
        #    - Organic noise gating so droplets cluster naturally rather than forming a regular grid!
        #    - Strictly ON droplet domes: Roughness = 0.04, Coat Weight = 1.0, Coat Roughness = 0.04, Bump = 0.55!
        #    - Broad boot leather outside droplets stays natural damp (Coat <= 0.14)!
        v_uv_off = nt.nodes.new("ShaderNodeVectorMath"); v_uv_off.operation = "ADD"
        nt.links.new(tc.outputs["UV"], v_uv_off.inputs[0])
        nt.links.new(v_off.outputs["Vector"], v_uv_off.inputs[1])
        uv_u = v_uv_off.outputs["Vector"]

        vor_sp1 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_sp1.feature = "F1"
        vor_sp1.inputs["Scale"].default_value = droplet_scale
        nt.links.new(uv_u, vor_sp1.inputs["Vector"])

        # Smooth hemispherical dome profile for primary 1.8-2.5mm beads
        speck1 = nt.nodes.new("ShaderNodeMapRange")
        speck1.interpolation_type = "SMOOTHSTEP"
        speck1.inputs["From Min"].default_value = 0.0
        speck1.inputs["From Max"].default_value = 0.145
        speck1.inputs["To Min"].default_value = 1.0
        speck1.inputs["To Max"].default_value = 0.0
        speck1.clamp = True
        nt.links.new(vor_sp1.outputs["Distance"], speck1.inputs["Value"])

        # Organic cell gating (~55% of primary Voronoi cells hold a large bead so pattern looks authentically random!)
        rgb_id1 = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(vor_sp1.outputs["Color"], rgb_id1.inputs["Color"])
        gate1 = nt.nodes.new("ShaderNodeMapRange")
        gate1.inputs["From Min"].default_value = 0.40
        gate1.inputs["From Max"].default_value = 0.44
        gate1.inputs["To Min"].default_value = 0.0
        gate1.inputs["To Max"].default_value = 1.0
        gate1.clamp = True
        nt.links.new(rgb_id1.outputs["Val"], gate1.inputs["Value"])

        m_b1 = nt.nodes.new("ShaderNodeMath"); m_b1.operation = "MULTIPLY"
        nt.links.new(speck1.outputs["Result"], m_b1.inputs[0])
        nt.links.new(gate1.outputs["Result"], m_b1.inputs[1])

        vor_sp2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor_sp2.feature = "F1"
        vor_sp2.inputs["Scale"].default_value = droplet_scale * 2.25
        nt.links.new(uv_u, vor_sp2.inputs["Vector"])

        speck2 = nt.nodes.new("ShaderNodeMapRange")
        speck2.interpolation_type = "SMOOTHSTEP"
        speck2.inputs["From Min"].default_value = 0.0
        speck2.inputs["From Max"].default_value = 0.135
        speck2.inputs["To Min"].default_value = 0.92
        speck2.inputs["To Max"].default_value = 0.0
        speck2.clamp = True
        nt.links.new(vor_sp2.outputs["Distance"], speck2.inputs["Value"])

        rgb_id2 = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(vor_sp2.outputs["Color"], rgb_id2.inputs["Color"])
        gate2 = nt.nodes.new("ShaderNodeMapRange")
        gate2.inputs["From Min"].default_value = 0.34
        gate2.inputs["From Max"].default_value = 0.38
        gate2.inputs["To Min"].default_value = 0.0
        gate2.inputs["To Max"].default_value = 1.0
        gate2.clamp = True
        nt.links.new(rgb_id2.outputs["Val"], gate2.inputs["Value"])

        m_b2 = nt.nodes.new("ShaderNodeMath"); m_b2.operation = "MULTIPLY"
        nt.links.new(speck2.outputs["Result"], m_b2.inputs[0])
        nt.links.new(gate2.outputs["Result"], m_b2.inputs[1])

        m_sp_raw = nt.nodes.new("ShaderNodeMath"); m_sp_raw.operation = "MAXIMUM"; m_sp_raw.use_clamp = True
        nt.links.new(m_b1.outputs["Value"], m_sp_raw.inputs[0])
        nt.links.new(m_b2.outputs["Value"], m_sp_raw.inputs[1])

        # Upward-facing rain-catch mask (beads form cleanly on upward-facing toe caps, vamp overlays & mudguards!)
        geom_d = nt.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom_d.outputs["Normal"], sep_n.inputs["Vector"])
        up_mask = nt.nodes.new("ShaderNodeMapRange")
        up_mask.inputs["From Min"].default_value = 0.28
        up_mask.inputs["From Max"].default_value = 0.68
        up_mask.inputs["To Min"].default_value = 0.0
        up_mask.inputs["To Max"].default_value = 1.0
        up_mask.clamp = True
        nt.links.new(sep_n.outputs["Z"], up_mask.inputs["Value"])

        m_sp_up = nt.nodes.new("ShaderNodeMath"); m_sp_up.operation = "MULTIPLY"
        nt.links.new(m_sp_raw.outputs["Value"], m_sp_up.inputs[0])
        nt.links.new(up_mask.outputs["Result"], m_sp_up.inputs[1])

        # Binary-crisp droplet top mask (1.0 across droplet dome so Coat=1.0 & Roughness=0.04 apply cleanly to each bead!)
        bead_top = nt.nodes.new("ShaderNodeMapRange")
        bead_top.inputs["From Min"].default_value = 0.12
        bead_top.inputs["From Max"].default_value = 0.42
        bead_top.inputs["To Min"].default_value = 0.0
        bead_top.inputs["To Max"].default_value = droplet_strength
        bead_top.clamp = True
        nt.links.new(m_sp_up.outputs["Value"], bead_top.inputs["Value"])

        # Localized Roughness = 0.02 strictly on glistening raindrop bead tops!
        r_bead = nt.nodes.new("ShaderNodeMix")
        r_bead.data_type = "FLOAT"
        r_bead.inputs["B"].default_value = 0.02
        nt.links.new(bead_top.outputs["Result"], r_bead.inputs["Factor"])
        nt.links.new(rmp_r.outputs["Result"], r_bead.inputs["A"])
        nt.links.new(r_bead.outputs["Result"], bsdf.inputs["Roughness"])

        if "Coat Weight" in bsdf.inputs:
            # Glossy wet rain-sheen across boot leather/rubber (Coat Weight up to base_coat=0.72, Coat Roughness 0.08-0.10),
            # plus crisp Coat Weight=1.0, Coat Roughness=0.03 pinpoint glints on glistening 1-2.5mm raindrop bead domes!
            ns_damp = nt.nodes.new("ShaderNodeTexNoise")
            ns_damp.inputs["Scale"].default_value = 14.0
            ns_damp.inputs["Detail"].default_value = 6.0
            nt.links.new(gen_u, ns_damp.inputs["Vector"])
            damp_c = nt.nodes.new("ShaderNodeMapRange")
            damp_c.inputs["From Min"].default_value = 0.20
            damp_c.inputs["From Max"].default_value = 0.80
            damp_c.inputs["To Min"].default_value = max(0.0, base_coat * 0.58)
            damp_c.inputs["To Max"].default_value = max(0.0, base_coat)
            damp_c.clamp = True
            nt.links.new(ns_damp.outputs["Fac"], damp_c.inputs["Value"])

            # Wet film catches light across both top domes AND angled side mudguard/lug bevels!
            wet_ang = nt.nodes.new("ShaderNodeMapRange")
            wet_ang.inputs["From Min"].default_value = -0.05
            wet_ang.inputs["From Max"].default_value = 0.45
            wet_ang.inputs["To Min"].default_value = 0.55
            wet_ang.inputs["To Max"].default_value = 1.00
            wet_ang.clamp = True
            nt.links.new(sep_n.outputs["Z"], wet_ang.inputs["Value"])

            m_dc_up = nt.nodes.new("ShaderNodeMath"); m_dc_up.operation = "MULTIPLY"
            nt.links.new(damp_c.outputs["Result"], m_dc_up.inputs[0])
            nt.links.new(wet_ang.outputs["Result"], m_dc_up.inputs[1])

            m_cw_max = nt.nodes.new("ShaderNodeMath"); m_cw_max.operation = "MAXIMUM"; m_cw_max.use_clamp = True
            nt.links.new(m_dc_up.outputs["Value"], m_cw_max.inputs[0])
            nt.links.new(bead_top.outputs["Result"], m_cw_max.inputs[1])
            nt.links.new(m_cw_max.outputs["Value"], bsdf.inputs["Coat Weight"])

            cr_mix = nt.nodes.new("ShaderNodeMix")
            cr_mix.data_type = "FLOAT"
            cr_mix.inputs["A"].default_value = coat_rough
            cr_mix.inputs["B"].default_value = 0.03
            nt.links.new(bead_top.outputs["Result"], cr_mix.inputs["Factor"])
            nt.links.new(cr_mix.outputs["Result"], bsdf.inputs["Coat Roughness"])

        # Hemispherical dome normal perturbation (Bump = 0.55 on droplet domes!)
        m_dh = nt.nodes.new("ShaderNodeMath"); m_dh.operation = "MULTIPLY"
        m_dh.inputs[1].default_value = droplet_strength
        nt.links.new(m_sp_up.outputs["Value"], m_dh.inputs[0])

        bmp_drop = nt.nodes.new("ShaderNodeBump")
        bmp_drop.inputs["Strength"].default_value = droplet_bump
        bmp_drop.inputs["Distance"].default_value = 0.0022
        nt.links.new(m_dh.outputs["Value"], bmp_drop.inputs["Height"])
        if prev_normal_sock is not None:
            nt.links.new(prev_normal_sock, bmp_drop.inputs["Normal"])
        nt.links.new(bmp_drop.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. Molded Wet Vulcanized-Rubber Lugged Outsole & Midsole + Strong Bottom Contact-Shadow Grounding!
    mat_sole = bpy.data.materials.new("BODY_Mat_TrailSole")
    nt = mat_sole.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom_s = nt.nodes.new("ShaderNodeNewGeometry")
    sep_sg = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep_sg.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 22.0; ns.inputs["Detail"].default_value = 9.0; ns.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Generated"], ns.inputs["Vector"])
    vor_sp = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_sp.inputs["Scale"].default_value = 180.0
    nt.links.new(tc.outputs["UV"], vor_sp.inputs["Vector"])
    m_sb = nt.nodes.new("ShaderNodeMath"); m_sb.operation = "MULTIPLY_ADD"
    m_sb.inputs[1].default_value = 0.45
    nt.links.new(vor_sp.outputs["Distance"], m_sb.inputs[0])
    nt.links.new(ns.outputs["Fac"], m_sb.inputs[2])
    pt_s = nt.nodes.new("ShaderNodeMapRange")
    pt_s.inputs["From Min"].default_value = 0.504; pt_s.inputs["From Max"].default_value = 0.540
    pt_s.inputs["To Min"].default_value = 0.0; pt_s.inputs["To Max"].default_value = 0.82; pt_s.clamp = True
    nt.links.new(geom_s.outputs["Pointiness"], pt_s.inputs["Value"])
    m_sc = nt.nodes.new("ShaderNodeMath"); m_sc.operation = "MAXIMUM"; m_sc.use_clamp = True
    nt.links.new(ns.outputs["Fac"], m_sc.inputs[0])
    nt.links.new(pt_s.outputs["Result"], m_sc.inputs[1])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (0.018, 0.019, 0.022, 1.0)
    cr.color_ramp.elements[1].position = 0.82
    cr.color_ramp.elements[1].color = (0.048, 0.051, 0.056, 1.0)  # lifted wet charcoal Vibram rubber outsole with crisp lug bevels!
    nt.links.new(m_sc.outputs["Value"], cr.inputs["Fac"])
    # Contact-shadow grounding along lowest sole/lug edge (meets 3D Eco-Pavers with grounded shadow rim!)
    sole_gnd = nt.nodes.new("ShaderNodeMapRange")
    sole_gnd.inputs["From Min"].default_value = 0.00
    sole_gnd.inputs["From Max"].default_value = 0.10
    sole_gnd.inputs["To Min"].default_value = 0.44
    sole_gnd.inputs["To Max"].default_value = 1.00
    sole_gnd.clamp = True
    nt.links.new(sep_sg.outputs["Z"], sole_gnd.inputs["Value"])
    mix_sg = nt.nodes.new("ShaderNodeMix"); mix_sg.data_type = "RGBA"; mix_sg.blend_type = "MULTIPLY"
    mix_sg.inputs["Factor"].default_value = 1.0
    nt.links.new(cr.outputs["Color"], mix_sg.inputs[6])
    nt.links.new(sole_gnd.outputs["Result"], mix_sg.inputs[7])
    bmp_s = nt.nodes.new("ShaderNodeBump")
    bmp_s.inputs["Strength"].default_value = 0.65; bmp_s.inputs["Distance"].default_value = 0.0022
    nt.links.new(m_sb.outputs["Value"], bmp_s.inputs["Height"])
    add_rain_grit_fx(
        nt, bsdf, tc, mix_sg.outputs[2],
        rough_dry=0.42, rough_wet=0.26,
        dirt_col=(0.036, 0.034, 0.030), dirt_strength=0.14, toe_bias=0.50,
        spec_ior=0.44, base_coat=0.68, coat_rough=0.10, droplet_strength=0.65, droplet_scale=28.0, droplet_bump=0.48,
        prev_normal_sock=bmp_s.outputs["Normal"],
    )
    mats["sole"] = mat_sole

    # 3. Scuffed Pebbled Wet Leather/Rubber Toe Cap & Bumper Guard (lifted out of crushed black + glossy wet rain-beads!)
    mat_toe = bpy.data.materials.new("BODY_Mat_TrailToeGuard")
    nt = mat_toe.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom_tg = nt.nodes.new("ShaderNodeNewGeometry")
    ns_t = nt.nodes.new("ShaderNodeTexNoise")
    ns_t.inputs["Scale"].default_value = 18.0; ns_t.inputs["Detail"].default_value = 9.0; ns_t.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], ns_t.inputs["Vector"])
    # Crisp tactile pebbled leather grain (Scale=120 in UV -> clearly legible scuffed leather grain in Shot 02!)
    vor_peb = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_peb.inputs["Scale"].default_value = 120.0
    nt.links.new(tc.outputs["UV"], vor_peb.inputs["Vector"])
    ns_micro = nt.nodes.new("ShaderNodeTexNoise")
    ns_micro.inputs["Scale"].default_value = 210.0; ns_micro.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["UV"], ns_micro.inputs["Vector"])
    m_tgr = nt.nodes.new("ShaderNodeMath"); m_tgr.operation = "MULTIPLY_ADD"
    m_tgr.inputs[1].default_value = 0.68
    nt.links.new(vor_peb.outputs["Distance"], m_tgr.inputs[0])
    nt.links.new(ns_micro.outputs["Fac"], m_tgr.inputs[2])
    pt_tg = nt.nodes.new("ShaderNodeMapRange")
    pt_tg.inputs["From Min"].default_value = 0.506; pt_tg.inputs["From Max"].default_value = 0.545
    pt_tg.inputs["To Min"].default_value = 0.0; pt_tg.inputs["To Max"].default_value = 0.65; pt_tg.clamp = True
    nt.links.new(geom_tg.outputs["Pointiness"], pt_tg.inputs["Value"])
    m_tgc = nt.nodes.new("ShaderNodeMath"); m_tgc.operation = "MAXIMUM"; m_tgc.use_clamp = True
    nt.links.new(ns_t.outputs["Fac"], m_tgc.inputs[0])
    nt.links.new(pt_tg.outputs["Result"], m_tgc.inputs[1])
    cr_t = nt.nodes.new("ShaderNodeValToRGB")
    cr_t.color_ramp.elements[0].position = 0.20
    cr_t.color_ramp.elements[0].color = (0.015, 0.016, 0.018, 1.0)
    cr_t.color_ramp.elements[1].position = 0.82
    cr_t.color_ramp.elements[1].color = (0.052, 0.055, 0.060, 1.0)  # scuffed wet charcoal leather toe cap catching night sheen!
    nt.links.new(m_tgc.outputs["Value"], cr_t.inputs["Fac"])
    bmp_t = nt.nodes.new("ShaderNodeBump")
    bmp_t.inputs["Strength"].default_value = 0.72; bmp_t.inputs["Distance"].default_value = 0.0020
    nt.links.new(m_tgr.outputs["Value"], bmp_t.inputs["Height"])
    add_rain_grit_fx(
        nt, bsdf, tc, cr_t.outputs["Color"],
        rough_dry=0.38, rough_wet=0.22,
        dirt_col=(0.028, 0.026, 0.024), dirt_strength=0.08, toe_bias=0.45,
        spec_ior=0.48, base_coat=0.72, coat_rough=0.08, droplet_strength=1.0, droplet_scale=22.0, droplet_bump=0.92,
        prev_normal_sock=bmp_t.outputs["Normal"],
    )
    mats["toe"] = mat_toe

    # 4. Matte Woven Ballistic Nylon Mesh Panels (crisp cordura weave contrast against glossy wet leather!)
    mat_mesh = bpy.data.materials.new("BODY_Mat_TrailMesh")
    nt = mat_mesh.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns_m = nt.nodes.new("ShaderNodeTexNoise")
    ns_m.inputs["Scale"].default_value = 14.0; ns_m.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Generated"], ns_m.inputs["Vector"])

    # Crisp tactical woven ballistic nylon ripstop mesh in UV space (Scale = 135 -> clearly legible cordura weave!)
    wm1 = nt.nodes.new("ShaderNodeTexWave")
    wm1.wave_type = "BANDS"; wm1.bands_direction = "X"
    wm1.inputs["Scale"].default_value = 135.0; wm1.inputs["Distortion"].default_value = 0.16
    nt.links.new(tc.outputs["UV"], wm1.inputs["Vector"])
    wm2 = nt.nodes.new("ShaderNodeTexWave")
    wm2.wave_type = "BANDS"; wm2.bands_direction = "Y"
    wm2.inputs["Scale"].default_value = 135.0; wm2.inputs["Distortion"].default_value = 0.16
    nt.links.new(tc.outputs["UV"], wm2.inputs["Vector"])
    vor_hex = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hex.inputs["Scale"].default_value = 135.0
    vor_hex.inputs["Randomness"].default_value = 0.06  # crisp regular ballistic nylon mesh pores
    nt.links.new(tc.outputs["UV"], vor_hex.inputs["Vector"])

    add_m = nt.nodes.new("ShaderNodeMath"); add_m.operation = "MULTIPLY_ADD"
    add_m.inputs[1].default_value = 0.48
    nt.links.new(wm1.outputs["Fac"], add_m.inputs[0])
    nt.links.new(wm2.outputs["Fac"], add_m.inputs[2])
    add_m2 = nt.nodes.new("ShaderNodeMath"); add_m2.operation = "MULTIPLY_ADD"
    add_m2.inputs[1].default_value = 0.58
    nt.links.new(vor_hex.outputs["Distance"], add_m2.inputs[0])
    nt.links.new(add_m.outputs["Value"], add_m2.inputs[2])

    cr_m = nt.nodes.new("ShaderNodeValToRGB")
    cr_m.color_ramp.elements[0].position = 0.22
    cr_m.color_ramp.elements[0].color = (0.018, 0.019, 0.022, 1.0)
    cr_m.color_ramp.elements[1].position = 0.80
    cr_m.color_ramp.elements[1].color = (0.038, 0.040, 0.045, 1.0)  # lifted dark charcoal ballistic nylon mesh!
    nt.links.new(ns_m.outputs["Fac"], cr_m.inputs["Fac"])

    bmp_m = nt.nodes.new("ShaderNodeBump")
    bmp_m.inputs["Strength"].default_value = 0.88; bmp_m.inputs["Distance"].default_value = 0.0024
    nt.links.new(add_m2.outputs["Value"], bmp_m.inputs["Height"])
    add_rain_grit_fx(
        nt, bsdf, tc, cr_m.outputs["Color"],
        rough_dry=0.64, rough_wet=0.50,
        dirt_col=(0.032, 0.030, 0.027), dirt_strength=0.08, toe_bias=0.40,
        spec_ior=0.26, base_coat=0.22, coat_rough=0.14, droplet_strength=0.45, droplet_scale=28.0, droplet_bump=0.40,
        prev_normal_sock=bmp_m.outputs["Normal"],
    )
    mats["canvas"] = mat_mesh

    # 5. Scuffed Pebbled Wet Leather Mudguard, Heel Panels, Overlays & Tongue Seams (Coat Weight 0.72, Coat Roughness 0.08!)
    mat_tpu = bpy.data.materials.new("BODY_Mat_TrailTPU")
    nt = mat_tpu.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom_tp = nt.nodes.new("ShaderNodeNewGeometry")
    ns_tp = nt.nodes.new("ShaderNodeTexNoise")
    ns_tp.inputs["Scale"].default_value = 42.0; ns_tp.inputs["Detail"].default_value = 10.0; ns_tp.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], ns_tp.inputs["Vector"])
    vor_lth = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_lth.inputs["Scale"].default_value = 128.0
    nt.links.new(tc.outputs["UV"], vor_lth.inputs["Vector"])
    m_lth = nt.nodes.new("ShaderNodeMath"); m_lth.operation = "MULTIPLY_ADD"
    m_lth.inputs[1].default_value = 0.65
    nt.links.new(vor_lth.outputs["Distance"], m_lth.inputs[0])
    nt.links.new(ns_tp.outputs["Fac"], m_lth.inputs[2])
    pt_tp = nt.nodes.new("ShaderNodeMapRange")
    pt_tp.inputs["From Min"].default_value = 0.506; pt_tp.inputs["From Max"].default_value = 0.545
    pt_tp.inputs["To Min"].default_value = 0.0; pt_tp.inputs["To Max"].default_value = 0.68; pt_tp.clamp = True
    nt.links.new(geom_tp.outputs["Pointiness"], pt_tp.inputs["Value"])
    m_tpc = nt.nodes.new("ShaderNodeMath"); m_tpc.operation = "MAXIMUM"; m_tpc.use_clamp = True
    nt.links.new(ns_tp.outputs["Fac"], m_tpc.inputs[0])
    nt.links.new(pt_tp.outputs["Result"], m_tpc.inputs[1])
    cr_tp = nt.nodes.new("ShaderNodeValToRGB")
    cr_tp.color_ramp.elements[0].position = 0.20
    cr_tp.color_ramp.elements[0].color = (0.024, 0.026, 0.029, 1.0)
    cr_tp.color_ramp.elements[1].position = 0.84
    cr_tp.color_ramp.elements[1].color = (0.062, 0.066, 0.072, 1.0)  # scuffed wet charcoal stitched leather overlays & seams!
    nt.links.new(m_tpc.outputs["Value"], cr_tp.inputs["Fac"])
    bmp_tp = nt.nodes.new("ShaderNodeBump")
    bmp_tp.inputs["Strength"].default_value = 0.66; bmp_tp.inputs["Distance"].default_value = 0.0018
    nt.links.new(m_lth.outputs["Value"], bmp_tp.inputs["Height"])
    add_rain_grit_fx(
        nt, bsdf, tc, cr_tp.outputs["Color"],
        rough_dry=0.34, rough_wet=0.18,
        dirt_col=(0.032, 0.030, 0.027), dirt_strength=0.08, toe_bias=0.45,
        spec_ior=0.50, base_coat=0.72, coat_rough=0.08, droplet_strength=1.0, droplet_scale=23.0, droplet_bump=0.84,
        prev_normal_sock=bmp_tp.outputs["Normal"],
    )
    mats["tpu"] = mat_tpu

    # 6. Crisp Rounded Braided Trail Shoelaces (clearly readable wet charcoal braided cord!)
    mat_lace = bpy.data.materials.new("BODY_Mat_TrailLace")
    nt = mat_lace.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wl1 = nt.nodes.new("ShaderNodeTexWave")
    wl1.wave_type = "BANDS"; wl1.bands_direction = "DIAGONAL"
    wl1.inputs["Scale"].default_value = 145.0; wl1.inputs["Distortion"].default_value = 0.30
    nt.links.new(tc.outputs["Generated"], wl1.inputs["Vector"])
    wl2 = nt.nodes.new("ShaderNodeTexWave")
    wl2.wave_type = "BANDS"; wl2.bands_direction = "X"
    wl2.inputs["Scale"].default_value = 125.0; wl2.inputs["Distortion"].default_value = 0.25
    nt.links.new(tc.outputs["Generated"], wl2.inputs["Vector"])
    m_br = nt.nodes.new("ShaderNodeMath"); m_br.operation = "MULTIPLY_ADD"
    m_br.inputs[1].default_value = 0.42
    nt.links.new(wl2.outputs["Fac"], m_br.inputs[0])
    nt.links.new(wl1.outputs["Fac"], m_br.inputs[2])
    cr_l = nt.nodes.new("ShaderNodeValToRGB")
    cr_l.color_ramp.elements[0].position = 0.24
    cr_l.color_ramp.elements[0].color = (0.026, 0.028, 0.032, 1.0)
    cr_l.color_ramp.elements[1].position = 0.78
    cr_l.color_ramp.elements[1].color = (0.062, 0.066, 0.072, 1.0)  # lifted damp braided charcoal hiking laces!
    nt.links.new(m_br.outputs["Value"], cr_l.inputs["Fac"])
    nt.links.new(cr_l.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.52
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.14
        bsdf.inputs["Sheen Roughness"].default_value = 0.64
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    bl = nt.nodes.new("ShaderNodeBump")
    bl.inputs["Strength"].default_value = 0.90; bl.inputs["Distance"].default_value = 0.0022
    nt.links.new(m_br.outputs["Value"], bl.inputs["Height"])
    nt.links.new(bl.outputs["Normal"], bsdf.inputs["Normal"])
    mats["lace"] = mat_lace

    # 7. Brushed Metallic Dark-Gunmetal Lace Eyelets / Hardware / Cord-Lock (crisp wet specular glints!)
    mats["eyelet"] = bkit.make_simple_pbr("BODY_Mat_TrailHardware", (0.115, 0.125, 0.138), rough=0.20, metallic=0.88, coat=0.65)

    # 8. Dark Wet Charcoal Ribbed Ankle Sock & Padded Waterproof Boot Collar Liner
    mat_sock = bpy.data.materials.new("BODY_Mat_TrailSock")
    nt_s = mat_sock.node_tree
    bsdf_s = nt_s.nodes["Principled BSDF"]
    tc_s = nt_s.nodes.new("ShaderNodeTexCoord")
    w_rib = nt_s.nodes.new("ShaderNodeTexWave")
    w_rib.wave_type = "BANDS"
    w_rib.bands_direction = "X"
    w_rib.inputs["Scale"].default_value = 34.0
    w_rib.inputs["Distortion"].default_value = 0.22
    w_rib.inputs["Detail"].default_value = 3.0
    nt_s.links.new(tc_s.outputs["UV"], w_rib.inputs["Vector"])

    ns_knit = nt_s.nodes.new("ShaderNodeTexNoise")
    ns_knit.inputs["Scale"].default_value = 90.0
    ns_knit.inputs["Detail"].default_value = 6.0
    ns_knit.inputs["Roughness"].default_value = 0.7
    nt_s.links.new(tc_s.outputs["UV"], ns_knit.inputs["Vector"])

    cr_s = nt_s.nodes.new("ShaderNodeValToRGB")
    cr_s.color_ramp.elements[0].position = 0.20
    cr_s.color_ramp.elements[0].color = (0.006, 0.0065, 0.0075, 1.0)  # deep wet obsidian-charcoal rib trough
    cr_s.color_ramp.elements[1].position = 0.80
    cr_s.color_ramp.elements[1].color = (0.011, 0.012, 0.0135, 1.0)   # dark wet charcoal rib crest
    nt_s.links.new(w_rib.outputs["Fac"], cr_s.inputs["Fac"])
    nt_s.links.new(cr_s.outputs["Color"], bsdf_s.inputs["Base Color"])
    bsdf_s.inputs["Roughness"].default_value = 0.80
    if "Sheen Weight" in bsdf_s.inputs:
        bsdf_s.inputs["Sheen Weight"].default_value = 0.12
        bsdf_s.inputs["Sheen Roughness"].default_value = 0.70

    add_sb = nt_s.nodes.new("ShaderNodeMath"); add_sb.operation = "MULTIPLY_ADD"
    add_sb.inputs[1].default_value = 0.28
    nt_s.links.new(ns_knit.outputs["Fac"], add_sb.inputs[0])
    nt_s.links.new(w_rib.outputs["Fac"], add_sb.inputs[2])
    bmp_s = nt_s.nodes.new("ShaderNodeBump")
    bmp_s.inputs["Strength"].default_value = 0.42
    bmp_s.inputs["Distance"].default_value = 0.0020
    nt_s.links.new(add_sb.outputs["Value"], bmp_s.inputs["Height"])
    nt_s.links.new(bmp_s.outputs["Normal"], bsdf_s.inputs["Normal"])
    mats["sock"] = mat_sock

    # 9. Headless dark matte jacket torso silhouette (shadows/reflections only)
    mats["jacket"] = bkit.make_simple_pbr("BODY_Mat_Jacket", (0.024, 0.026, 0.030), rough=0.88)

    return mats


# ----------------------------------------------------------------------
# MESH BUILDERS
# ----------------------------------------------------------------------
def _bake_crease_ao_attribute(bm, me, base_ao_by_idx, base_ridge_by_idx, smooth_iters=1, role_by_idx=None):
    """Compute smooth vertex-color `Col_CreaseAO` (R=crease AO, G=ridge wear) directly from
    bmesh local mean-curvature concavity + analytical fold depth & seam recess, smoothed cleanly
    across edges so Subsurf shading is C1 smooth with ZERO raytraced ShaderNodeAmbientOcclusion!"""
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    n_v = len(bm.verts)
    ao_vals = [1.0] * n_v
    ridge_vals = [0.0] * n_v

    for i, v in enumerate(bm.verts):
        # Local geometric mean-curvature concavity from neighbor average projected onto vertex normal:
        # positive dot -> concave crease valley (darken AO); negative dot -> convex ridge crest (brighten wear!)
        edges = v.link_edges
        curv_norm = 0.0
        if edges:
            avg_nb = Vector((0.0, 0.0, 0.0))
            len_sum = 0.0
            for e in edges:
                ov = e.other_vert(v)
                avg_nb += ov.co
                len_sum += (ov.co - v.co).length
            avg_nb /= len(edges)
            avg_len = max(1e-5, len_sum / len(edges))
            curv_norm = (avg_nb - v.co).dot(v.normal) / avg_len

        # Map curvature concavity into smooth AO & ridge contributions
        curv_ao = max(0.24, min(1.0, 0.90 - 0.85 * max(0.0, curv_norm - 0.02)))
        curv_ridge = max(0.0, min(1.0, (-curv_norm - 0.04) * 2.4))

        b_ao = base_ao_by_idx[i] if i < len(base_ao_by_idx) else 0.90
        b_rg = base_ridge_by_idx[i] if i < len(base_ridge_by_idx) else 0.0
        ao_vals[i] = max(0.16, min(1.0, b_ao * (0.62 + 0.38 * curv_ao)))
        ridge_vals[i] = max(0.0, min(1.0, max(b_rg, curv_ridge * 0.72)))

    # Smooth edge-Laplacian diffusion (respecting part roles so pocket-seam contact AO stays crisp!)
    for _ in range(smooth_iters):
        next_ao = list(ao_vals)
        next_rg = list(ridge_vals)
        for i, v in enumerate(bm.verts):
            r_self = role_by_idx[i] if role_by_idx is not None else 0
            acc_a = ao_vals[i] * 2.0
            acc_r = ridge_vals[i] * 2.0
            w_tot = 2.0
            for e in v.link_edges:
                j = e.other_vert(v).index
                if role_by_idx is not None and role_by_idx[j] != r_self:
                    continue
                acc_a += ao_vals[j]
                acc_r += ridge_vals[j]
                w_tot += 1.0
            next_ao[i] = acc_a / w_tot
            next_rg[i] = acc_r / w_tot
        ao_vals = next_ao
        ridge_vals = next_rg

    ca = me.color_attributes.new(name="Col_CreaseAO", type="FLOAT_COLOR", domain="POINT")
    for i in range(min(n_v, len(ca.data))):
        ca.data[i].color = (ao_vals[i], ridge_vals[i], 0.0, 1.0)


def build_jeans_mesh(col, mats):
    """Build relaxed washed charcoal-black HK heavyweight cotton-twill cargo trousers with REAL
    sculpted multi-scale asymmetric diagonal cloth folds (knee drape, shin creases, twisted ankle-cuff
    bunching), tightly-hugging non-fin flush cargo pockets, and baked `Col_CreaseAO` vertex colors!
    Keeps exact mesh object name `BODY_Jeans` and strict `vert_side` leg ownership!
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Track exact leg ownership (-1=L, +1=R, 0=pelvis) & baked AO/ridge inputs per vertex!
    vert_side = {}
    vert_ao = {}
    vert_ridge = {}
    vert_role = {}  # 0=leg/pelvis, 1=pouch, 2=flap, 3=stitch

    def wrap_ang(a):
        return (a + math.pi) % (2.0 * math.pi) - math.pi

    def add_leg(side_sign):
        # side_sign: -1 for Left (-X), +1 for Right (+X)
        cx0 = side_sign * HIP_HALF_W
        n_seg = 64
        ph_leg = 0.42 if side_sign < 0 else 2.38

        # Dense 48-ring profile (~1.1-1.6cm vertical pitch through shin, knee & lower thigh!)
        # so crisp pinched 10-18mm asymmetric diagonal cloth creases sculpt cleanly even after Subsurf!
        z_rings = [
            0.955, 0.905, 0.850, 0.795, 0.740, 0.685, 0.635, 0.590, 0.555, 0.525,
            0.498, 0.474, 0.452, 0.432, 0.412, 0.394, 0.376, 0.359, 0.342, 0.326,
            0.310, 0.295, 0.280, 0.266, 0.252, 0.239, 0.226, 0.214, 0.202, 0.191,
            0.181, 0.171, 0.162, 0.154, 0.146, 0.139, 0.132, 0.126, 0.120, 0.115,
            0.111, 0.107, 0.105, 0.103, 0.119,
        ]
        profile = []
        for idx_z, z in enumerate(z_rings):
            t_leg = max(0.0, min(1.0, (0.955 - z) / (0.955 - 0.170)))
            if idx_z >= len(z_rings) - 2:
                # Inner turned-under cuff hem lip (keeps crisp folded cloth hem!)
                if idx_z == len(z_rings) - 2:
                    profile.append((0.103, 0.056, 0.052, 0.0, -0.016, 0.0004, 0.05))
                else:
                    profile.append((0.119, 0.053, 0.050, 0.0, -0.015, 0.0000, 0.00))
                continue
            # Relaxed heavyweight HK streetwear cargo taper + subtle natural cloth slouch offset
            if z >= 0.170:
                rx = 0.116 - 0.030 * t_leg + 0.004 * math.sin(t_leg * math.pi)
                ry = 0.114 - 0.030 * t_leg + 0.003 * math.sin(t_leg * math.pi)
                xoff = side_sign * (-0.005 * (1.0 - t_leg) + 0.004 * math.sin(t_leg * math.pi * 1.6 + ph_leg * 0.4))
                yoff = -0.004 + 0.008 * math.sin(t_leg * math.pi) - 0.011 * (t_leg ** 1.4)
                rumple_a = 0.0032 + 0.0036 * math.sin(t_leg * math.pi * 0.95)
                cuff_tap = 1.0
            else:
                # Smooth natural cuff gather down onto boot ankle collar (z=0.170 -> 0.105)
                u_c = max(0.0, min(1.0, (0.170 - z) / (0.170 - 0.105)))
                rx = 0.086 - 0.023 * (u_c ** 0.85)
                ry = 0.084 - 0.026 * (u_c ** 0.85)
                xoff = side_sign * 0.001 * (1.0 - u_c)
                yoff = -0.011 - 0.005 * u_c
                rumple_a = 0.0038 * ((1.0 - u_c) ** 1.35)
                cuff_tap = max(0.08, (1.0 - u_c) ** 1.15)
            profile.append((z, rx, ry, xoff, yoff, rumple_a, cuff_tap))

        # REAL MULTI-SCALE ASYMMETRIC HEAVYWEIGHT COTTON CLOTH FOLDS (crisp pinched 10-18mm C^1 folds matching Gold 02!)
        # Each tuple: (z_c, th_c, slope_dz_dth, w_z, w_th, amp_crest, amp_valley, skew_sign)
        # Sharper w_z (0.015..0.024m) creates unmistakable crumpled diagonal fabric ridges & dark pinched troughs on the front faces!
        if side_sign < 0:
            fold_lobes = [
                # Left thigh & knee bold sweeping diagonal creases (directly facing Shot 02 lower-left camera!)
                (0.555, 1.75, +0.068, 0.024, 1.25, 0.0145, 0.0135, +1.0),
                (0.492, 1.48, -0.075, 0.020, 1.30, 0.0170, 0.0160, -1.0),
                (0.440, 1.92, +0.058, 0.019, 1.20, 0.0165, 0.0150, +1.0),
                # Mid-shin crisp crumpled diagonal cross-creases breaking top face + BOTH inner & outer silhouettes!
                (0.388, 1.38, -0.072, 0.018, 1.35, 0.0175, 0.0165, -1.0),
                (0.340, 1.82, +0.064, 0.017, 1.25, 0.0165, 0.0155, +1.0),
                (0.295, 1.42, -0.058, 0.016, 1.35, 0.0160, 0.0150, -1.0),
                (0.252, 1.88, +0.048, 0.016, 1.30, 0.0155, 0.0140, +1.0),
                # Twisted ankle-cuff bunching directly above left boot collar!
                (0.212, 1.32, -0.042, 0.015, 1.40, 0.0155, 0.0140, -1.0),
                (0.178, 1.98, +0.034, 0.014, 1.35, 0.0140, 0.0125, +1.0),
                (0.148, 2.30, -0.025, 0.013, 1.25, 0.0105, 0.0090, -1.0),
                # Inner & outer edge pinch folds breaking straight tube contours
                (0.415, -0.08, +0.068, 0.032, 1.05, 0.0145, 0.0125, +1.0),
                (0.265, -0.25, -0.058, 0.028, 1.10, 0.0140, 0.0120, -1.0),
            ]
        else:
            fold_lobes = [
                # Right thigh & knee deep asymmetric diagonal cloth folds (prominent right-side Gold 02 folds!)
                (0.560, 1.35, -0.070, 0.024, 1.30, 0.0155, 0.0145, -1.0),
                (0.495, 1.74, +0.080, 0.021, 1.35, 0.0180, 0.0170, +1.0),
                (0.440, 1.24, -0.068, 0.019, 1.25, 0.0175, 0.0160, -1.0),
                # Mid-shin twisted heavy diagonal cross-creases sweeping from outer-front down toward inner ankle!
                (0.386, 1.80, +0.076, 0.018, 1.40, 0.0185, 0.0175, +1.0),
                (0.336, 1.28, -0.064, 0.017, 1.30, 0.0170, 0.0160, -1.0),
                (0.290, 1.72, +0.058, 0.016, 1.40, 0.0175, 0.0160, +1.0),
                (0.248, 1.34, -0.050, 0.016, 1.35, 0.0170, 0.0155, -1.0),
                # Heavy crumpled ankle-cuff stacking directly above right boot collar (iconic Gold 02 right ankle bunching!)
                (0.206, 1.78, +0.044, 0.015, 1.45, 0.0175, 0.0155, +1.0),
                (0.172, 1.18, -0.036, 0.014, 1.35, 0.0145, 0.0130, -1.0),
                (0.144, 0.85, +0.024, 0.013, 1.25, 0.0100, 0.0085, +1.0),
                # Inner & outer silhouette-breaking drape pinches
                (0.420, 2.92, -0.065, 0.032, 1.05, 0.0145, 0.0130, -1.0),
                (0.270, 3.08, +0.056, 0.028, 1.10, 0.0140, 0.0125, +1.0),
            ]

        # Flush cargo pocket angular & vertical bounds (outer-antero-lateral thigh, hugging contour — ZERO protruding fin!)
        z_pk_bot = 0.255 + (0.008 if side_sign < 0 else -0.006)
        z_pk_top = 0.460 + (0.008 if side_sign < 0 else -0.006)
        z_fl_bot = 0.378 + (0.008 if side_sign < 0 else -0.006)
        z_fl_top = 0.482 + (0.008 if side_sign < 0 else -0.006)
        # Positioned along outer-antero-lateral thigh (visible in Gold 02 lower-left & lower-right, strictly <= 9.5mm flush!)
        th_c = 0.78 if side_sign > 0 else (math.pi - 0.78)
        th_half = 0.56  # ~64 deg flush tailored cargo pocket hugging thigh curve

        def _eval_fold_disp(z_q, th, rumple_a, cuff_tap, fold_scale=1.0):
            """Evaluate multi-scale asymmetric C^1 cloth fold displacement (m) AND normalized valley/crest metrics."""
            # Protect lower front (+Y, th ~ pi/2) below z=0.165 so boot collar ray clearance stays >99%!
            front_w = max(0.0, math.sin(th)) ** 1.4
            low_front_guard = 1.0 - 0.74 * front_w * max(0.0, min(1.0, (0.172 - z_q) / 0.052))
            eff_scale = fold_scale * cuff_tap * low_front_guard

            total = 0.0
            crest_score = 0.0
            valley_score = 0.0

            # 1) Primary hand-sculpted asymmetric diagonal fold lobes (broad draped ridge + crisp pinched cloth trough!)
            for (zc, thc, slope, wz, wth, a_cr, a_vl, sk) in fold_lobes:
                dth = wrap_ang(th - thc)
                if abs(dth) > wth * 2.4:
                    continue
                d_perp = (z_q - zc) - slope * dth
                if abs(d_perp) > wz * 3.0:
                    continue
                env_th = math.exp(-((dth / wth) ** 2))
                # Skewed asymmetric ridge-valley profile: crisp draped crest at +0.52*wz, sharp pinched crease at -0.44*wz
                u = (d_perp * sk) / wz
                crest = math.exp(-(((u - 0.52) / 0.72) ** 2))
                valley = math.exp(-(((u + 0.44) / 0.38) ** 2))
                contrib = env_th * (a_cr * crest - a_vl * valley)
                total += contrib
                crest_score += env_th * crest * (a_cr / 0.014)
                valley_score += env_th * valley * (a_vl / 0.012)

            # 2) Non-repeating medium-scale cotton sag & twist rumple (eliminates any smooth cylindrical look!)
            rumple = rumple_a * (
                0.58 * math.sin(2.0 * th + side_sign * z_q * 11.5 + ph_leg)
                + 0.45 * math.cos(3.0 * th - side_sign * z_q * 16.5 + ph_leg * 1.4)
                + 0.34 * math.sin(5.0 * th + z_q * 23.0 - ph_leg * 0.7)
            )
            # Subtle organic waist-to-ankle axis slouch (breaks straight tube silhouette!)
            slouch_r = 0.0050 * math.sin(z_q * 9.2 + ph_leg) * math.cos(th - side_sign * 0.75)

            disp = (total + rumple + slouch_r) * eff_scale
            # Clamp strictly to realistic cloth fold depth (-19mm .. +18mm)
            disp = max(-0.0195, min(0.0185, disp))
            return disp, min(1.0, crest_score * eff_scale), min(1.0, valley_score * eff_scale)

        def eval_leg_surface(z_q, th, fold_scale=1.0):
            """Evaluate exact folded leg surface point (x, y, z), outward radial unit normal, and fold metrics."""
            outer_prof = profile[:-2]
            idx = 0
            for k in range(len(outer_prof) - 1):
                if outer_prof[k][0] >= z_q >= outer_prof[k + 1][0]:
                    idx = k
                    break
            else:
                idx = 0 if z_q > outer_prof[0][0] else len(outer_prof) - 2
            p0, p1 = outer_prof[idx], outer_prof[idx + 1]
            dz = p0[0] - p1[0]
            t = max(0.0, min(1.0, (p0[0] - z_q) / max(1e-6, dz)))
            rx = p0[1] + (p1[1] - p0[1]) * t
            ry = p0[2] + (p1[2] - p0[2]) * t
            xoff = p0[3] + (p1[3] - p0[3]) * t
            yoff = p0[4] + (p1[4] - p0[4]) * t
            rumple_a = p0[5] + (p1[5] - p0[5]) * t
            cuff_tap = p0[6] + (p1[6] - p0[6]) * t

            fold, cr_sc, vl_sc = _eval_fold_disp(z_q, th, rumple_a, cuff_tap, fold_scale=fold_scale)
            px = cx0 + xoff + (rx + fold) * math.cos(th)
            py = yoff + (ry + fold) * math.sin(th)
            nrm = Vector((math.cos(th), math.sin(th), 0.0)).normalized()
            return Vector((px, py, z_q)), nrm, fold, cr_sc, vl_sc

        rings = []
        v_coord = 0.0
        prev_z = profile[0][0]
        n_prof = len(profile)
        for r_i, (z, rx, ry, xoff, yoff, rumple_a, cuff_tap) in enumerate(profile):
            v_coord += abs(z - prev_z) * 1.45
            prev_z = z
            ring = []
            cuff_w = 1.0 if r_i >= n_prof - 4 else (0.55 if r_i == n_prof - 5 else 0.0)
            is_inner_cuff = r_i >= n_prof - 2
            for j in range(n_seg):
                th = (2.0 * math.pi * j) / n_seg
                fold, cr_sc, vl_sc = _eval_fold_disp(z, th, rumple_a, cuff_tap, fold_scale=1.0)
                seam = 0.0020 if (j in (0, n_seg // 2)) else (0.0008 if (j in (1, n_seg - 1, n_seg // 2 - 1, n_seg // 2 + 1)) else 0.0)
                px = cx0 + xoff + (rx + fold + seam) * math.cos(th)
                py = yoff + (ry + fold) * math.sin(th)
                z_eff = z + cuff_w * (0.0030 * (max(0.0, math.sin(th)) ** 1.55) + 0.0022 * math.cos(3.0 * th + ph_leg))
                v = bm.verts.new((px, py, z_eff))
                vert_side[v] = side_sign
                vert_role[v] = 0

                # Analytical baked Crease AO & fold-crest wash wear for leg vertex!
                # Deep valleys darken AO down to ~0.24; exposed crests lift AO to ~0.98 and ridge wear to ~0.85!
                ao_v = max(0.22, min(1.0, 0.86 - 0.56 * vl_sc + 0.14 * cr_sc))
                rg_v = max(0.0, min(1.0, 0.78 * cr_sc * (1.0 - 0.5 * vl_sc)))
                # Contact shadow AO on leg cloth directly bordering/underneath sewn cargo pocket perimeter & flap lip!
                dth_pk = abs(wrap_ang(th - th_c))
                if dth_pk <= th_half + 0.14 and (z_pk_bot - 0.025) <= z <= (z_fl_top + 0.025):
                    edge_dist = max(dth_pk - th_half, z_pk_bot - z, z - z_fl_top)
                    if edge_dist <= 0.04:
                        ao_v *= 0.62
                if is_inner_cuff:
                    ao_v = 0.20
                    rg_v = 0.0
                vert_ao[v] = ao_v
                vert_ridge[v] = rg_v
                ring.append((v, j / n_seg, v_coord))
            rings.append(ring)

        for r_i in range(len(rings) - 1):
            r0 = rings[r_i]
            r1 = rings[r_i + 1]
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                v00, u00, vc0 = r0[j]
                v01, u01, _ = r0[jn]
                v11, u11, vc1 = r1[jn]
                v10, u10, _ = r1[j]
                if jn == 0:
                    u01 = 1.0
                    u11 = 1.0
                f = bm.faces.new((v00, v01, v11, v10))
                f.smooth = True
                for loop, uv in zip(f.loops, [(u00, vc0), (u01, vc0), (u11, vc1), (u10, vc1)]):
                    loop[uv_layer].uv = uv

        # --- SUBTLE TONAL DOUBLE-NEEDLE TOP-STITCHING ALONG OUTER LEG SEAM & POCKET (mat_idx=1)! ---
        def add_stitch_rail(pts, radius=0.00095):
            if len(pts) < 2:
                return
            st_rings = []
            prev_n = Vector((0.0, 0.0, 1.0))
            for idx_p, p in enumerate(pts):
                p = Vector(p)
                if idx_p == 0:
                    t_v = (Vector(pts[1]) - p).normalized()
                elif idx_p == len(pts) - 1:
                    t_v = (p - Vector(pts[idx_p - 1])).normalized()
                else:
                    t_v = (Vector(pts[idx_p + 1]) - Vector(pts[idx_p - 1])).normalized()
                n_v = prev_n - t_v * prev_n.dot(t_v)
                if n_v.length < 1e-5:
                    n_v = Vector((1.0, 0.0, 0.0)) - t_v * t_v.x
                n_v.normalize()
                b_v = t_v.cross(n_v).normalized()
                prev_n = n_v
                rg = []
                for kk in range(4):
                    aa = 2.0 * math.pi * kk / 4.0
                    sv = bm.verts.new(p + (n_v * math.cos(aa) + b_v * math.sin(aa)) * radius)
                    vert_side[sv] = side_sign
                    vert_role[sv] = 3
                    vert_ao[sv] = 0.85
                    vert_ridge[sv] = 0.55
                    rg.append(sv)
                st_rings.append(rg)
            for idx_r in range(len(st_rings) - 1):
                ra, rb = st_rings[idx_r], st_rings[idx_r + 1]
                for kk in range(4):
                    kkn = (kk + 1) % 4
                    fs = bm.faces.new((ra[kk], ra[kkn], rb[kkn], rb[kk]))
                    fs.smooth = True
                    fs.material_index = 1
                    for lp in fs.loops:
                        lp[uv_layer].uv = (0.5, idx_r * 0.1)

        # Subtle twin-needle topstitch rows running down outer antero-lateral leg seam
        th_outseam = 0.18 if side_sign > 0 else (math.pi - 0.18)
        for dth_s in (-0.024, +0.024):
            seam_pts = []
            for k_z in range(28):
                zq = 0.112 + 0.70 * (k_z / 27.0)
                ps, ns, _, _, _ = eval_leg_surface(zq, th_outseam + dth_s)
                seam_pts.append(ps + ns * 0.0017)
            add_stitch_rail(seam_pts, radius=0.00115)

        # Twin-needle hem top-stitching circling each cuffed ankle hem cleanly above boot collar
        for z_hem in (0.114, 0.120):
            hem_pts = []
            for k_h in range(37):
                th_h = (2.0 * math.pi * k_h) / 36.0
                ps_h, ns_h, _, _, _ = eval_leg_surface(z_hem, th_h)
                hem_pts.append(ps_h + ns_h * 0.0014)
            add_stitch_rail(hem_pts, radius=0.00105)

        # --- FLUSH-SEWN NON-FIN CARGO POCKET & SOFT DRAPED TOP FLAP (<= 8-10.5mm relief, hugs thigh folds!) ---
        def add_closed_slab_grid(u_vals, v_vals, eval_outer_inner_fn, role_id, u_uv_scale=0.34, v_uv_scale=1.45):
            """Build a water-tight 3D quad slab (outer face + inner embedded face + 4 stitched perimeter walls)."""
            nu, nv = len(u_vals), len(v_vals)
            out_g = [[None] * nu for _ in range(nv)]
            in_g = [[None] * nu for _ in range(nv)]
            for iv, vv in enumerate(v_vals):
                for iu, uu in enumerate(u_vals):
                    p_out, p_in, ao_o, rg_o = eval_outer_inner_fn(uu, vv)
                    vo = bm.verts.new(p_out)
                    vi = bm.verts.new(p_in)
                    vert_side[vo] = side_sign
                    vert_side[vi] = side_sign
                    vert_role[vo] = role_id
                    vert_role[vi] = role_id
                    vert_ao[vo] = ao_o
                    vert_ridge[vo] = rg_o
                    vert_ao[vi] = 0.22  # recessed seam/under-flap shadow
                    vert_ridge[vi] = 0.0
                    out_g[iv][iu] = vo
                    in_g[iv][iu] = vi

            def make_quad(v0, v1, v2, v3, uv0, uv1, uv2, uv3):
                f = bm.faces.new((v0, v1, v2, v3))
                f.smooth = True
                for lp, uv in zip(f.loops, (uv0, uv1, uv2, uv3)):
                    lp[uv_layer].uv = uv

            # Outer face
            for iv in range(nv - 1):
                for iu in range(nu - 1):
                    u0, u1 = u_vals[iu] * u_uv_scale, u_vals[iu + 1] * u_uv_scale
                    v0, v1 = v_vals[iv] * v_uv_scale, v_vals[iv + 1] * v_uv_scale
                    if side_sign > 0:
                        make_quad(
                            out_g[iv][iu], out_g[iv][iu + 1], out_g[iv + 1][iu + 1], out_g[iv + 1][iu],
                            (u0, v0), (u1, v0), (u1, v1), (u0, v1),
                        )
                    else:
                        make_quad(
                            out_g[iv][iu], out_g[iv + 1][iu], out_g[iv + 1][iu + 1], out_g[iv][iu + 1],
                            (u0, v0), (u0, v1), (u1, v1), (u1, v0),
                        )
            # Inner face (reversed winding)
            for iv in range(nv - 1):
                for iu in range(nu - 1):
                    u0, u1 = u_vals[iu] * u_uv_scale, u_vals[iu + 1] * u_uv_scale
                    v0, v1 = v_vals[iv] * v_uv_scale, v_vals[iv + 1] * v_uv_scale
                    if side_sign > 0:
                        make_quad(
                            in_g[iv][iu], in_g[iv + 1][iu], in_g[iv + 1][iu + 1], in_g[iv][iu + 1],
                            (u0, v0), (u0, v1), (u1, v1), (u1, v0),
                        )
                    else:
                        make_quad(
                            in_g[iv][iu], in_g[iv][iu + 1], in_g[iv + 1][iu + 1], in_g[iv + 1][iu],
                            (u0, v0), (u1, v0), (u1, v1), (u0, v1),
                        )
            # Perimeter stitched walls (bottom, top, left edge, right edge)
            for iu in range(nu - 1):
                u0, u1 = u_vals[iu] * u_uv_scale, u_vals[iu + 1] * u_uv_scale
                make_quad(out_g[0][iu], in_g[0][iu], in_g[0][iu + 1], out_g[0][iu + 1],
                          (u0, 0.0), (u0, 0.05), (u1, 0.05), (u1, 0.0))
                make_quad(out_g[-1][iu], out_g[-1][iu + 1], in_g[-1][iu + 1], in_g[-1][iu],
                          (u0, 0.0), (u1, 0.0), (u1, 0.05), (u0, 0.05))
            for iv in range(nv - 1):
                v0, v1 = v_vals[iv] * v_uv_scale, v_vals[iv + 1] * v_uv_scale
                make_quad(out_g[iv][0], out_g[iv + 1][0], in_g[iv + 1][0], in_g[iv][0],
                          (0.0, v0), (0.0, v1), (0.05, v1), (0.05, v0))
                make_quad(out_g[iv][-1], in_g[iv][-1], in_g[iv + 1][-1], out_g[iv + 1][-1],
                          (0.0, v0), (0.05, v0), (0.05, v1), (0.0, v1))

        # (A) Flush-Sewn Cargo Pouch Body (5.5-7.5mm tight relief hugging thigh contour & cloth folds — ZERO blocky fin!)
        pk_u = [0.0, 0.05, 0.16, 0.34, 0.46, 0.50, 0.54, 0.66, 0.84, 0.95, 1.0]
        pk_v = [0.0, 0.06, 0.20, 0.38, 0.54, 0.64, 0.80, 0.94, 1.0]

        def eval_pouch(uu, vv):
            s_dir = +1.0 if side_sign > 0 else -1.0
            th = th_c + s_dir * (-th_half + 2.0 * th_half * uu)
            z = z_pk_bot + (z_pk_top - z_pk_bot) * vv
            # Follow 85% of the sculpted leg cloth folds so pocket drapes naturally with the trousers!
            p_base, nrm, _, cr_sc, vl_sc = eval_leg_surface(z, th, fold_scale=0.85)
            edge_u = min(1.0, min(uu, 1.0 - uu) / 0.10)
            edge_v = min(1.0, min(vv, 1.0 - vv) / 0.10)
            # Tight flush sewn pocket relief: max 7.5mm tapering cleanly to 2.2mm at stitched seams!
            bellows = 0.0022 + (0.0046 + 0.0012 * (1.0 - vv)) * (0.25 + 0.75 * smoothstep(edge_u)) * (0.25 + 0.75 * smoothstep(edge_v))
            flap_crease = -0.0018 * math.exp(-(((vv - 0.60) / 0.08) ** 2))
            du_c = abs(uu - 0.50)
            pleat = -0.0022 * math.exp(-((du_c / 0.04) ** 2)) + 0.0010 * math.exp(-(((du_c - 0.07) / 0.03) ** 2))
            drape_rip = 0.0016 * math.sin(vv * math.pi * 2.5 + side_sign * 1.3 + uu * 2.8) * edge_u * edge_v
            d_out = max(0.0016, bellows + flap_crease + pleat + drape_rip)
            # Crisp AO darkening directly beneath flap overhang (vv ~ 0.56..0.68) and at stitched edges!
            under_flap_ao = 0.30 if (0.56 <= vv <= 0.68) else 1.0
            seam_edge = (min(uu, 1.0 - uu) < 0.07 or vv < 0.08)
            ao_p = max(0.24, min(1.0, (0.84 - 0.35 * vl_sc + 0.12 * cr_sc) * under_flap_ao * (0.68 if seam_edge else 1.0)))
            rg_p = max(0.0, min(1.0, 0.58 * cr_sc + (0.48 if (0.04 <= min(uu, 1.0 - uu) <= 0.09) else 0.0)))
            return p_base + nrm * d_out, p_base - nrm * 0.005, ao_p, rg_p

        add_closed_slab_grid(pk_u, pk_v, eval_pouch, role_id=1)

        # (B) Tightly-Hugging Soft Flat Stitched Cargo Top Flap (<= 8.5-10.2mm flush relief, drapes with cloth — ZERO fin!)
        fl_u = [0.0, 0.05, 0.16, 0.34, 0.50, 0.66, 0.84, 0.95, 1.0]
        fl_v = [0.0, 0.08, 0.18, 0.38, 0.60, 0.82, 0.94, 1.0]

        def eval_flap(uu, vv):
            s_dir = +1.0 if side_sign > 0 else -1.0
            th = th_c + s_dir * (-th_half * 1.02 + 2.0 * th_half * 1.02 * uu)
            corner_cut = 0.0035 * ((abs(2.0 * uu - 1.0) ** 3.6)) * (1.0 - vv)
            slant = -0.0025 * (uu - 0.5) * (1.0 - vv)
            z = z_fl_bot + corner_cut + slant + (z_fl_top - z_fl_bot) * vv
            # Drapes with 88% of leg cloth folds so the flap NEVER floats rigidly off the thigh!
            p_base, nrm, _, cr_sc, vl_sc = eval_leg_surface(z, th, fold_scale=0.88)
            edge_u = min(1.0, min(uu, 1.0 - uu) / 0.08)
            hinge = 1.0 - (vv ** 1.45)
            soft_rip = 0.0014 * ((1.0 - vv) ** 1.4) * math.sin((uu - 0.25) * math.pi * 2.2 + side_sign * 0.8)
            # Strictly <= 11.4mm max at folded bottom hem, tapering smoothly flush (2.2mm) to stitched top hinge!
            d_out = (0.0022 + 0.0092 * hinge) * (0.74 + 0.26 * smoothstep(edge_u)) + soft_rip
            d_in = min(d_out - 0.0032, 0.0056 * hinge) if vv < 0.84 else -0.004
            hem_edge = (vv <= 0.16 or min(uu, 1.0 - uu) <= 0.08)
            ao_f = max(0.38, min(1.0, 0.94 - 0.26 * vl_sc + 0.08 * cr_sc))
            rg_f = max(0.0, min(1.0, 0.68 * cr_sc + (0.88 if hem_edge else 0.0)))
            return p_base + nrm * d_out, p_base + nrm * d_in, ao_f, rg_f

        add_closed_slab_grid(fl_u, fl_v, eval_flap, role_id=2)

        # Crisp flat twin-needle top-stitching framing the flush cargo pocket flap & pouch edges!
        for fl_v_st in (0.08, 0.17, 0.91):
            fl_pts = [eval_flap(0.05 + 0.90 * (k / 12.0), fl_v_st)[0] for k in range(13)]
            add_stitch_rail(fl_pts, radius=0.00130)
        for fl_u_st in (0.06, 0.94):
            fl_side_pts = [eval_flap(fl_u_st, 0.07 + 0.86 * (k / 8.0))[0] for k in range(9)]
            add_stitch_rail(fl_side_pts, radius=0.00118)
        for pk_u_st in (0.06, 0.94):
            pk_side_pts = [eval_pouch(pk_u_st, 0.05 + 0.52 * (k / 8.0))[0] for k in range(9)]
            add_stitch_rail(pk_side_pts, radius=0.00118)

    add_leg(-1.0)
    add_leg(+1.0)

    # Pelvis / waist block bridging both relaxed upper thighs cleanly (top z=1.08 unchanged!)
    n_pseg = 28
    pelvis_prof = [
        (1.08, 0.194, 0.122, -0.008),  # waistband
        (1.02, 0.206, 0.129, -0.006),  # upper hip
        (0.95, 0.218, 0.132, -0.004),  # mid hip
        (0.88, 0.210, 0.124, -0.002),  # lower seat
    ]
    prings = []
    for r_i, (z, rx, ry, yoff) in enumerate(pelvis_prof):
        ring = []
        for j in range(n_pseg):
            th = (2.0 * math.pi * j) / n_pseg
            px = rx * math.cos(th)
            py = yoff + ry * math.sin(th)
            vp = bm.verts.new((px, py, z))
            vert_role[vp] = 0
            vert_ao[vp] = 0.80
            vert_ridge[vp] = 0.10
            ring.append((vp, j / n_pseg, r_i * 0.22))
        prings.append(ring)
    for r_i in range(len(prings) - 1):
        r0, r1 = prings[r_i], prings[r_i + 1]
        for j in range(n_pseg):
            jn = (j + 1) % n_pseg
            f = bm.faces.new((r0[j][0], r0[jn][0], r1[jn][0], r1[j][0]))
            f.smooth = True
            u1 = 1.0 if jn == 0 else r0[jn][1]
            for loop, uv in zip(f.loops, [(r0[j][1], r0[j][2]), (u1, r0[j][2]), (u1, r1[j][2]), (r0[j][1], r1[j][2])]):
                loop[uv_layer].uv = uv
    # Cap top of waistband cleanly so pelvis is NEVER a hollow open cylinder
    f_waist_cap = bm.faces.new([v for v, _, _ in prings[0]])
    f_waist_cap.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    v_side_by_idx = [vert_side.get(v, 0.0) for v in bm.verts]
    base_ao_by_idx = [vert_ao.get(v, 0.85) for v in bm.verts]
    base_ridge_by_idx = [vert_ridge.get(v, 0.0) for v in bm.verts]
    role_by_idx = [vert_role.get(v, 0) for v in bm.verts]
    me = bpy.data.meshes.new("BODY_Jeans_me")
    bm.to_mesh(me)
    _bake_crease_ao_attribute(bm, me, base_ao_by_idx, base_ridge_by_idx, smooth_iters=2, role_by_idx=role_by_idx)
    bm.free()
    me.materials.append(mats["denim"])
    me.materials.append(mats["stitch"])

    obj = bpy.data.objects.new("BODY_Jeans", me)
    col.objects.link(obj)

    # Smooth vertex groups for Pelvis, Thigh_L/R, Shin_L/R
    vg_pelvis = obj.vertex_groups.new(name="Pelvis")
    vg_tl = obj.vertex_groups.new(name="Thigh_L")
    vg_sl = obj.vertex_groups.new(name="Shin_L")
    vg_tr = obj.vertex_groups.new(name="Thigh_R")
    vg_sr = obj.vertex_groups.new(name="Shin_R")

    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        side_tag = v_side_by_idx[v.index]
        # Smooth blend Pelvis <-> Thigh around z = 0.87..0.98
        w_pelvis = smoothstep((z - 0.87) / 0.11)
        # Smooth blend Thigh <-> Shin across knee z = 0.45..0.59
        w_shin = 1.0 - smoothstep((z - 0.45) / 0.14)
        w_thigh = max(0.0, (1.0 - w_pelvis) * (1.0 - w_shin))
        w_shin_eff = (1.0 - w_pelvis) * w_shin

        # Strict leg ownership from construction tag (NEVER cross-binds cargo pockets or folded cuffs!)
        if side_tag < 0.0:
            w_l = 1.0
        elif side_tag > 0.0:
            w_l = 0.0
        else:
            w_l = smoothstep((-x + 0.02) / 0.04)
        w_r = 1.0 - w_l

        if w_pelvis > 1e-4:
            vg_pelvis.add([v.index], w_pelvis, "REPLACE")
        if w_thigh * w_l > 1e-4:
            vg_tl.add([v.index], w_thigh * w_l, "REPLACE")
        if w_shin_eff * w_l > 1e-4:
            vg_sl.add([v.index], w_shin_eff * w_l, "REPLACE")
        if w_thigh * w_r > 1e-4:
            vg_tr.add([v.index], w_thigh * w_r, "REPLACE")
        if w_shin_eff * w_r > 1e-4:
            vg_sr.add([v.index], w_shin_eff * w_r, "REPLACE")

    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    return obj


def _add_tube_to_bm(bm, pts, radius, n_seg=8, mat_idx=0):
    """Sweep a smooth closed-end circular tube along 3D polyline pts into bmesh bm."""
    if len(pts) < 2:
        return
    rings = []
    prev_n = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            t = (p - Vector(pts[i - 1])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        n = prev_n - t * prev_n.dot(t)
        if n.length < 1e-5:
            n = Vector((1, 0, 0)) - t * t.x
        n.normalize()
        b = t.cross(n).normalized()
        prev_n = n
        ring = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg
            co = p + (n * math.cos(a) + b * math.sin(a)) * radius
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
            f.material_index = mat_idx
    # Cap ends
    f0 = bm.faces.new(list(reversed(rings[0])))
    f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1])
    f1.material_index = mat_idx


def _add_flat_lace_to_bm(bm, pts, half_w=0.0042, half_t=0.0015, n_seg=8, mat_idx=4, up_hint=Vector((0, 0, 1))):
    """Sweep a realistic flat-oval woven cotton shoelace ribbon along 3D polyline pts into bmesh bm."""
    if len(pts) < 2:
        return
    rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            t = (p - Vector(pts[i - 1])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        n = up_hint - t * up_hint.dot(t)
        if n.length < 1e-4:
            n = Vector((0, 1, 0)) - t * t.y
        n.normalize()
        b = t.cross(n).normalized()
        ring = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg
            co = p + b * (math.cos(a) * half_w) + n * (math.sin(a) * half_t)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
            f.material_index = mat_idx
    f0 = bm.faces.new(list(reversed(rings[0])))
    f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1])
    f1.material_index = mat_idx


def _add_torus_to_bm(bm, center, normal, r_maj, r_min, n_maj=14, n_min=7, mat_idx=3, hole_mat_idx=5):
    """Add a crisp 3D dark-gunmetal eyelet grommet ring + recessed dark eyelet hole into bmesh bm."""
    c = Vector(center)
    n = Vector(normal).normalized()
    u = Vector((0, 0, 1)) - n * n.z
    if u.length < 1e-4:
        u = Vector((1, 0, 0)) - n * n.x
    u.normalize()
    v = n.cross(u).normalized()

    rings = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        rad_dir = u * math.cos(th) + v * math.sin(th)
        rc = c + rad_dir * r_maj
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            pt = rc + (rad_dir * math.cos(ph) + n * math.sin(ph)) * r_min
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_maj):
        r0, r1 = rings[i], rings[(i + 1) % n_maj]
        for j in range(n_min):
            jn = (j + 1) % n_min
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
            f.material_index = mat_idx
    # Dark circular recessed eyelet hole disc inside grommet so eyelets pop crisply!
    hole_verts = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        rad_dir = u * math.cos(th) + v * math.sin(th)
        hole_verts.append(bm.verts.new(c + rad_dir * (r_maj - r_min * 0.55) - n * (r_min * 0.3)))
    fh = bm.faces.new(hole_verts)
    fh.material_index = hole_mat_idx


def _add_beveled_lug_to_bm(bm, base_pt, out_dir, tan_dir, half_len=0.0085, depth=0.0050, z0=0.000, z1=0.019, mat_idx=0):
    """Add a realistic smoothly sculpted Vibram-style rubber outsole lug (subtle chamfered tread, ZERO Lego blocks!)."""
    o = Vector((out_dir.x, out_dir.y, 0.0)).normalized()
    t = Vector((tan_dir.x, tan_dir.y, 0.0)).normalized()
    levels = [
        (z0,           -0.004, depth * 0.82, half_len * 0.88),
        (z0 + 0.004,   -0.005, depth * 1.00, half_len * 0.96),
        (z1 - 0.005,   -0.005, depth * 0.92, half_len * 0.84),
        (z1,           -0.004, depth * 0.18, half_len * 0.65),
    ]
    rings = []
    for zv, d_in, d_out, hl in levels:
        c = Vector((base_pt.x, base_pt.y, zv))
        # 6-point rounded-front lug contour (no sharp blocky Lego corners!)
        pts = [
            c + o * d_in - t * hl,
            c + o * (d_out * 0.72) - t * (hl * 0.86),
            c + o * d_out - t * (hl * 0.44),
            c + o * d_out + t * (hl * 0.44),
            c + o * (d_out * 0.72) + t * (hl * 0.86),
            c + o * d_in + t * hl,
        ]
        rings.append([bm.verts.new(p) for p in pts])
    n_p = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_p):
            jn = (j + 1) % n_p
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
            f.material_index = mat_idx
    f_bot = bm.faces.new(list(reversed(rings[0])))
    f_bot.material_index = mat_idx
    f_top = bm.faces.new(rings[-1])
    f_top.smooth = True
    f_top.material_index = mat_idx


def _add_webbing_loop_to_bm(bm, center, out_dir, up_dir, mat_idx=3, rivet_mat_idx=4):
    """Add a sleek 3D folded technical webbing lace-loop strap + dark gunmetal rivet nestled on the eyestay."""
    c = Vector(center)
    o = Vector(out_dir).normalized()
    u = Vector(up_dir).normalized()
    # Compact, flush folded webbing tab hugging the eyestay so round trail laces thread cleanly!
    pts = [
        c + o * 0.0080 - u * 0.0020,
        c + o * 0.0035 + u * 0.0016,
        c - o * 0.0025 + u * 0.0030,
        c - o * 0.0030 - u * 0.0012,
        c + o * 0.0065 - u * 0.0022,
    ]
    _add_flat_lace_to_bm(bm, pts, half_w=0.0036, half_t=0.0014, n_seg=6, mat_idx=mat_idx, up_hint=u)
    _add_torus_to_bm(
        bm, c + o * 0.0056 + u * 0.0016, (u * 0.85 + o * 0.45).normalized(),
        0.0034, 0.0013, n_maj=12, n_min=6, mat_idx=rivet_mat_idx, hole_mat_idx=mat_idx,
    )


def build_sneaker_mesh(col, name, bone_name, side_sign, mats):
    """Build chunky photorealistic 320mm (US 11) black waterproof trail-runner streetwear boot / rain sneaker
    matching 02_hk_v2_pavement_shoes.png:
    - Chunky US 11 proportions: length 320mm (y = -0.080 .. +0.240), wider forefoot ~128mm upper + protruding lugs
    - Beefier sculpted midsole height ~36mm + 22 discrete protruding 3D aggressive lug teeth (+7mm knobby rim!)
    - Thick textured matte-black molded rubber toe bumper guard with radial reinforcement ridges
    - Textured charcoal-black ballistic ripstop/Gore-Tex mesh vamp & quilted gusseted tongue
    - Layered glossy-wet TPU/synthetic-leather lower mudguard, 4 diagonal side support cage ribs, eyestay & heel counter
    - Dark webbing speed-lacing loops + matte gunmetal rivets + thick dark charcoal-black round braided trail laces
      + compact tucked dark trail bow + woven tongue pull-tab
    - Dark wet charcoal ribbed ankle sock seamlessly tucked under the relaxed cargo trouser cuff
    Materials: 0=sole, 1=toe, 2=canvas(mesh), 3=tpu, 4=eyelet(hardware), 5=lace, 6=sock.
    """
    bm = bmesh.new()
    cx_rest = side_sign * HIP_HALF_W

    # Anatomical chunky US 11 waterproof trail-runner contour along u in [0..1] (0=heel y=-0.080, 1=toe y=+0.240 -> 320mm!)
    def shoe_cross(u):
        y = -0.080 + u * 0.320
        # Wider sturdy trail-runner upper half-width (~128mm forefoot, stable heel flare)
        if u < 0.16:
            t = (0.16 - u) / 0.16
            hw = 0.0555 * math.sqrt(max(0.0, 1.0 - t * t))
        elif u < 0.44:
            t = (u - 0.16) / 0.28
            hw = 0.0555 - 0.0022 * math.sin(t * math.pi) + 0.0095 * t
        elif u < 0.74:
            t = (u - 0.44) / 0.30
            hw = 0.0650 + 0.0032 * math.sin(t * math.pi)
        else:
            t = (u - 0.74) / 0.26
            # Rugged rounded trail-shoe toe box (broad protective nose, zero pinched point!)
            hw = 0.0650 * (max(0.0, 1.0 - (t ** 2.25)) ** 0.46)
        # Subtle organic left/right wear asymmetry
        hw *= (1.0 + 0.014 * side_sign * math.sin(u * math.pi * 1.4))
        # Subtle medial arch curve (big toe slightly medial)
        arch_x = -side_sign * (0.0042 * math.sin(u * math.pi) - 0.0030 * max(0.0, u - 0.64) / 0.36)
        # Taller beefier trail-boot upper profile (beefy 36mm midsole + taller padded collar & heel counter!)
        if u < 0.22:
            h_top = 0.114 - 0.010 * (u / 0.22)
        elif u < 0.56:
            t = (u - 0.22) / 0.34
            h_top = 0.104 - 0.028 * t
        elif u < 0.85:
            t = (u - 0.56) / 0.29
            h_top = 0.076 - 0.026 * t
        else:
            t = (u - 0.85) / 0.15
            h_top = 0.050 - 0.015 * (t ** 2.1)
        return y, hw, arch_x, h_top

    # --- 1. CHUNKY SCULPTED TRAIL MIDSOLE & OUTSOLE BASE (z = 0.000..0.036m) ---
    n_ring = 64
    perim = []
    for k in range(n_ring):
        ang = 2.0 * math.pi * k / n_ring
        u = 0.5 - 0.5 * math.cos(ang)  # 0 at heel, 1 at toe
        y, hw, arch_x, _ = shoe_cross(u)
        s = math.sin(ang)
        x = arch_x + (hw if s > 1e-9 else (-hw if s < -1e-9 else 0.0))
        perim.append((x, y, u, ang))

    # (z, radial_scale, mat_idx_above, scallop_amp)
    sole_levels = [
        (0.000, 1.00, 0, 0.0028),  # rugged lugged outsole bottom edge
        (0.007, 1.06, 0, 0.0036),  # flared aggressive outsole lower sidewall
        (0.016, 1.08, 0, 0.0032),  # chunky mid-sole cushion bulge (wider trail stance!)
        (0.024, 1.06, 0, 0.0020),  # sculpted EVA/rubber midsole groove
        (0.031, 1.04, 0, 0.0010),  # upper midsole cradle rim
        (0.036, 0.99, 0, 0.0000),  # sole bed tuck under TPU mudguard & ballistic mesh
    ]
    s_rings = []
    yc = 0.074
    for z, sc, _, sc_amp in sole_levels:
        ring = []
        for x, y, u, ang in perim:
            # Chunky trail heel flare + sculpted sidewall lug scallops
            heel_flare = 0.0045 * max(0.0, (0.25 - u) / 0.25) if z < 0.025 else 0.0
            scallop = sc_amp * math.sin(ang * 20.0 + side_sign * 0.4)
            rx_d = x
            ry_d = y - yc
            r_len = max(0.012, math.hypot(rx_d, ry_d))
            extra = heel_flare + scallop
            vx = cx_rest + x * sc + (rx_d / r_len) * extra
            vy = yc + ry_d * sc + (ry_d / r_len) * extra
            ring.append(bm.verts.new((vx, vy, z)))
        s_rings.append(ring)

    for li in range(len(s_rings) - 1):
        r0, r1 = s_rings[li], s_rings[li + 1]
        m_i = sole_levels[li][2]
        for k in range(n_ring):
            kn = (k + 1) % n_ring
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
            f.material_index = m_i
    f_bot = bm.faces.new(list(reversed(s_rings[0])))
    f_bot.material_index = 0
    f_top_bed = bm.faces.new(s_rings[-1])
    f_top_bed.material_index = 0

    # --- 1A-b. CRISP STITCHED PERIMETER WELT SEAM AROUND MIDSOLE/UPPER JUNCTION (z = 0.0345) ---
    welt_pts = []
    for k in range(n_ring + 1):
        x, y, u, ang = perim[k % n_ring]
        welt_pts.append(Vector((cx_rest + x * 1.028, yc + (y - yc) * 1.028, 0.0342)))
    _add_tube_to_bm(bm, welt_pts, radius=0.0019, n_seg=6, mat_idx=3)
    # Discrete welt stitch dashes catching subtle wet specular highlights along the perimeter shelf
    for k in range(0, n_ring, 2):
        p0 = welt_pts[k] + Vector((0.0, 0.0, 0.0014))
        p1 = welt_pts[k + 1] + Vector((0.0, 0.0, 0.0014))
        pm0 = p0.lerp(p1, 0.18)
        pm1 = p0.lerp(p1, 0.82)
        _add_tube_to_bm(bm, [pm0, pm1], radius=0.00095, n_seg=5, mat_idx=5)

    # --- 1B. REALISTIC TIGHTLY-SPACED VIBRAM-STYLE SCULPTED RUBBER OUTSOLE LUGS (36 smooth lugs, ZERO Lego blocks!) ---
    n_lugs = 36
    lug_angs = [(-math.pi + (2.0 * math.pi * k) / n_lugs) for k in range(n_lugs)]
    for la in lug_angs:
        u_l = 0.5 - 0.5 * math.cos(la)
        y_l, hw_l, arch_l, _ = shoe_cross(u_l)
        s_l = 1.0 if math.sin(la) > 1e-6 else (-1.0 if math.sin(la) < -1e-6 else 0.0)
        x_l = arch_l + s_l * hw_l
        la2 = la + 0.05
        u2 = 0.5 - 0.5 * math.cos(la2)
        y2, hw2, arch2, _ = shoe_cross(u2)
        s2 = 1.0 if math.sin(la2) >= 0.0 else -1.0
        x2 = arch2 + s2 * hw2
        tan_v = Vector((x2 - x_l, y2 - y_l, 0.0))
        if tan_v.length < 1e-5:
            tan_v = Vector((1.0, 0.0, 0.0))
        tan_v.normalize()
        out_v = Vector((x_l, y_l - yc, 0.0)).normalized()
        is_toe = u_l > 0.85
        lug_d = 0.0046 if is_toe else (0.0054 if u_l > 0.42 else 0.0048)
        lug_hl = 0.0072 if is_toe else 0.0086
        lug_h = 0.022 if is_toe else 0.018
        base_p = Vector((cx_rest + x_l * 1.045, yc + (y_l - yc) * 1.045, 0.0))
        _add_beveled_lug_to_bm(bm, base_p, out_v, tan_v, half_len=lug_hl, depth=lug_d, z0=0.000, z1=lug_h, mat_idx=0)

    # --- 2. BALLISTIC-MESH TOEBOX + SUBTLE RUBBER TOE BUMPER RIDGE (z = 0.032..h_top) ---
    # Exposed ballistic-mesh toebox runs cleanly up to u=0.84, fronted by a sleek protective rubber toe bumper ridge (u=0.85..1.0)!
    u_steps = [0.02, 0.08, 0.16, 0.25, 0.34, 0.43, 0.52, 0.60, 0.68, 0.75, 0.81, 0.85, 0.89, 0.93, 0.965, 0.986, 0.997]
    toe_ring_idx = 11  # u=0.85 ring forms the clean curved rubber toe bumper ridge!
    n_arc = 33
    upper_rows = []
    for ui, u_base in enumerate(u_steps):
        row = []
        warp_env = math.exp(-(((u_base - 0.85) / 0.10) ** 2)) if 0.68 < u_base < 0.97 else 0.0
        for j in range(n_arc):
            phi = math.pi * j / (n_arc - 1)  # 0=right (+X), pi/2=top, pi=left (-X)
            sx = math.cos(phi)
            sz = math.sin(phi)
            u = min(0.997, max(0.02, u_base + 0.038 * (sz ** 1.45) * warp_env))
            y, hw, arch_x, h_top = shoe_cross(u)
            hw_u = hw * 0.975
            # Natural forefoot ballistic-mesh flex creases across toebox
            crease = 0.0
            if 0.58 < u_base < 0.82:
                env_c = math.sin((u_base - 0.58) / 0.24 * math.pi)
                crease = env_c * (0.0020 * math.sin(u_base * 64.0 + side_sign * 0.9 + sx * 1.5) * (sz ** 1.1))
            # Subtle molded rubber toe bumper ridge wrapping the front nose cleanly
            toe_lift = 0.0
            if ui >= toe_ring_idx:
                t_in = smoothstep((u_base - 0.84) / 0.05)
                ribs = 0.0010 * (max(0.0, math.cos((phi - math.pi * 0.5) * 6.0)) ** 2) * (0.3 + 0.7 * sz) * t_in
                toe_lift = 0.0024 * t_in + ribs
            pow_z = 0.66 if u > 0.58 else 0.82
            x = cx_rest + arch_x + (hw_u + toe_lift * 0.80) * sx * (0.94 + 0.06 * (1.0 - sz))
            z = 0.032 + (h_top - 0.032 + crease + toe_lift) * (sz ** pow_z)
            if u < 0.34 and 0.25 < (j / (n_arc - 1)) < 0.75:
                open_w = math.sin((j / (n_arc - 1) - 0.25) / 0.50 * math.pi)
                z -= 0.020 * open_w * (1.0 - u / 0.34)
            row.append(bm.verts.new((x, y, z)))
        upper_rows.append(row)

    for ui in range(len(upper_rows) - 1):
        r0, r1 = upper_rows[ui], upper_rows[ui + 1]
        # Clean curved ring boundary: 1=molded rubber toe guard, 2=ballistic ripstop mesh!
        m_idx = 1 if ui >= toe_ring_idx else 2
        for j in range(n_arc - 1):
            f = bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
            f.smooth = True
            f.material_index = m_idx

    # Close structured heel back & rugged rounded rubber toe nose cleanly
    heel_c = bm.verts.new((cx_rest, -0.080, 0.068))
    for j in range(n_arc - 1):
        f = bm.faces.new((upper_rows[0][j + 1], upper_rows[0][j], heel_c))
        f.smooth = True
        f.material_index = 3  # TPU heel counter
    toe_c = bm.verts.new((cx_rest + shoe_cross(0.997)[2], 0.240, 0.038))
    for j in range(n_arc - 1):
        f = bm.faces.new((upper_rows[-1][j], upper_rows[-1][j + 1], toe_c))
        f.smooth = True
        f.material_index = 1

    # --- 2B. LAYERED 3D STITCHED SYNTHETIC-LEATHER MUDGUARD OVERLAY + HORSESHOE TOE-VAMP TRIM (mat_idx=3) ---
    # (i) Lower waterproof stitched synthetic-leather mudguard wrapping from toe bumper (u=0.85) back to heel (u=0.04)
    mg_us = [0.04, 0.12, 0.22, 0.34, 0.46, 0.58, 0.68, 0.77, 0.85]
    for s_side in (-1.0, +1.0):
        mg_rows = []
        stitch_pts = []
        for u in mg_us:
            y, hw, arch_x, h_top = shoe_cross(u)
            z_hi = 0.072 if u < 0.18 else (0.056 + 0.007 * math.sin(u * math.pi * 2.0))
            z_lo = 0.031
            x_base = cx_rest + arch_x + s_side * (hw * 0.992)
            pts_m = [
                (x_base - s_side * 0.002, y, z_lo),
                (x_base + s_side * 0.0028, y, z_lo + 0.004),
                (x_base + s_side * 0.0030, y, z_hi - 0.004),
                (x_base - s_side * 0.002, y, z_hi),
            ]
            mg_rows.append([bm.verts.new(p) for p in pts_m])
            stitch_pts.append(Vector((x_base + s_side * 0.0026, y, z_hi - 0.003)))
        for ui in range(len(mg_rows) - 1):
            r0, r1 = mg_rows[ui], mg_rows[ui + 1]
            for k in range(len(r0) - 1):
                if s_side > 0:
                    f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
                else:
                    f = bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
                f.smooth = True
                f.material_index = 3
        bm.faces.new(mg_rows[0] if s_side > 0 else list(reversed(mg_rows[0]))).material_index = 3
        bm.faces.new(mg_rows[-1] if s_side < 0 else list(reversed(mg_rows[-1]))).material_index = 3
        # Crisp stitched mudguard top-seam bead!
        _add_tube_to_bm(bm, stitch_pts, radius=0.0012, n_seg=6, mat_idx=3)

    # (i-b) Sleek flush stitched leather toe-vamp panel seam (slim dark stitched hiking-boot seam — ZERO blocky grey band!)
    hs_pts = []
    for k in range(19):
        t = k / 18.0
        ang = (0.12 + 0.76 * t) * math.pi  # wraps smoothly from right forefoot around toe cap arc to left forefoot!
        u_h = 0.68 + 0.170 * math.sin(ang)
        y_h, hw_h, arch_h, ht_h = shoe_cross(u_h)
        sx_h = math.cos(ang)
        sz_h = math.sin(ang)
        phi_e = 0.18 + 0.24 * sz_h
        rx_h = cx_rest + arch_h + (hw_h * 0.96) * sx_h * math.cos(phi_e)
        rz_h = 0.034 + (ht_h - 0.032) * (math.sin(phi_e + 0.28) ** 0.72) + 0.0009
        hs_pts.append(Vector((rx_h, y_h, rz_h)))
    _add_flat_lace_to_bm(bm, hs_pts, half_w=0.0034, half_t=0.0009, n_seg=6, mat_idx=3, up_hint=Vector((0.0, 0.25, 0.96)).normalized())
    _add_tube_to_bm(bm, [p + Vector((0.0, 0.0, 0.0006)) for p in hs_pts], radius=0.00080, n_seg=5, mat_idx=3)

    # (ii) Raised contoured glossy-wet TPU eyestay overlay strips flanking the lace throat (u = 0.28..0.71)
    es_us = [0.28, 0.35, 0.42, 0.49, 0.56, 0.635, 0.71]
    for s_side in (-1.0, +1.0):
        es_rows = []
        for u in es_us:
            y, hw, arch_x, h_top = shoe_cross(u)
            x_in = cx_rest + arch_x + s_side * hw * 0.27
            x_mid = cx_rest + arch_x + s_side * hw * 0.48
            x_out = cx_rest + arch_x + s_side * hw * 0.68
            z_in = h_top + 0.0026
            z_mid = h_top - 0.0020 + 0.0030
            z_out = h_top - 0.0125
            pts_c = [
                (x_in, y, z_in - 0.003),
                (x_in, y, z_in + 0.0018),
                (x_mid, y, z_mid + 0.0016),
                (x_out, y, z_out + 0.0018),
                (x_out, y, z_out - 0.0030),
            ]
            es_rows.append([bm.verts.new(p) for p in pts_c])
        for ui in range(len(es_rows) - 1):
            r0, r1 = es_rows[ui], es_rows[ui + 1]
            for k in range(len(r0) - 1):
                if s_side > 0:
                    f = bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
                else:
                    f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
                f.smooth = True
                f.material_index = 3
        bm.faces.new(es_rows[0] if s_side < 0 else list(reversed(es_rows[0]))).material_index = 3
        bm.faces.new(es_rows[-1] if s_side > 0 else list(reversed(es_rows[-1]))).material_index = 3

        # (iii) Sleek flush stitched leather side gusset seams hugging the upper surface (ZERO bulky rubber stripes!)
        rib_pairs = [(0.62, 0.72), (0.51, 0.62), (0.39, 0.50)]
        for u_top, u_bot in rib_pairs:
            rib_pts = []
            for ri in range(8):
                rt = ri / 7.0
                ru = u_bot + (u_top - u_bot) * rt
                ry, rhw, rarch, rht = shoe_cross(ru)
                phi_r = (0.09 * (1.0 - rt) + 0.34 * rt) * math.pi
                sx_r, sz_r = math.cos(phi_r), math.sin(phi_r)
                pow_z = 0.66 if ru > 0.58 else 0.82
                rx = cx_rest + rarch + s_side * (rhw * 0.978) * sx_r * (0.94 + 0.06 * (1.0 - sz_r))
                rz = 0.032 + (rht - 0.032) * (sz_r ** pow_z) + 0.0008
                rib_pts.append(Vector((rx, ry, rz)))
            _add_flat_lace_to_bm(
                bm, rib_pts, half_w=0.0030, half_t=0.0009, n_seg=6, mat_idx=3,
                up_hint=Vector((s_side * 0.68, 0.14, 0.72)).normalized(),
            )

    # --- 3. PADDED QUILTED GUSSETED TECHNICAL TONGUE WITH VISIBLE TONGUE SEAMS + WOVEN PULL-TAB ---
    t_us = [0.22, 0.30, 0.38, 0.46, 0.54, 0.62, 0.70]
    t_rows = []
    for ui, u in enumerate(t_us):
        y, hw, arch_x, h_top = shoe_cross(u)
        tw = hw * 0.45
        # Distinct quilted horizontal tongue seams & cushion ribs
        quilt = 0.0030 * math.sin(ui * math.pi * 0.95)
        row = []
        for k in range(7):
            s = -1.0 + 2.0 * k / 6.0
            x = cx_rest + arch_x + tw * s
            lift = 0.017 * max(0.0, 1.0 - (u - 0.22) / 0.24)
            z = h_top + 0.0042 + lift + quilt - 0.0072 * (s * s)
            row.append(bm.verts.new((x, y, z)))
        t_rows.append(row)
    for ui in range(len(t_rows) - 1):
        r0, r1 = t_rows[ui], t_rows[ui + 1]
        for k in range(6):
            f = bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
            f.smooth = True
            f.material_index = 2  # ballistic mesh padded tongue
    # Visible stitched tongue edge piping along left, right & top tongue seams (mat_idx=3)
    for edge_idx in (0, -1):
        edge_pts = [row[edge_idx].co.copy() + Vector((0.0, 0.0, 0.0008)) for row in t_rows]
        _add_tube_to_bm(bm, edge_pts, radius=0.0014, n_seg=6, mat_idx=3)
    _add_tube_to_bm(bm, [v.co.copy() + Vector((0.0, 0.0, 0.0010)) for v in t_rows[0]], radius=0.0018, n_seg=6, mat_idx=3)

    # Subtle woven center tongue lace-keeper webbing strip & top tongue pull-tab loop (mat_idx=3)
    tk_pts = []
    for u in (0.31, 0.38, 0.46, 0.54, 0.61):
        y, _, arch_x, h_top = shoe_cross(u)
        lift = 0.017 * max(0.0, 1.0 - (u - 0.22) / 0.24)
        tk_pts.append(Vector((cx_rest + arch_x, y, h_top + 0.0058 + lift)))
    _add_flat_lace_to_bm(bm, tk_pts, half_w=0.0058, half_t=0.0014, n_seg=6, mat_idx=3, up_hint=Vector((0, 0, 1)))

    # Top woven tongue pull-tab loop sitting cleanly near u=0.28..0.33
    py0, _, parch0, pht0 = shoe_cross(0.30)
    pt_base = Vector((cx_rest + parch0, py0, pht0 + 0.014))
    tab_pts = [
        pt_base + Vector((0.0, 0.006, -0.002)),
        pt_base + Vector((0.0, -0.006, +0.009)),
        pt_base + Vector((0.0, -0.014, +0.005)),
        pt_base + Vector((0.0, -0.004, -0.003)),
    ]
    _add_flat_lace_to_bm(bm, tab_pts, half_w=0.0060, half_t=0.0016, n_seg=6, mat_idx=3, up_hint=Vector((0, 0.5, 0.86)).normalized())

    # --- 4. DARK TECHNICAL SPEED-LACING SYSTEM (WEBBING LOOPS + DARK ROUND BRAIDED TRAIL LACES + TUCKED BOW) ---
    eyelets_l = []
    eyelets_r = []
    eyelet_us = [0.675, 0.595, 0.515, 0.435, 0.355]
    for u in eyelet_us:
        y, hw, arch_x, h_top = shoe_cross(u)
        ex_off = hw * 0.44
        ez = h_top + 0.0042
        pl = Vector((cx_rest + arch_x - ex_off, y, ez))
        pr = Vector((cx_rest + arch_x + ex_off, y, ez))
        eyelets_l.append(pl)
        eyelets_r.append(pr)
        _add_webbing_loop_to_bm(bm, pl, Vector((-1.0, 0.0, 0.0)), Vector((-0.28, 0.14, 0.95)), mat_idx=3, rivet_mat_idx=4)
        _add_webbing_loop_to_bm(bm, pr, Vector((+1.0, 0.0, 0.0)), Vector((+0.28, 0.14, 0.95)), mat_idx=3, rivet_mat_idx=4)

    def lace_arc(p0, p1, arch_h=0.0085, skew=0.0, x_shift=0.0):
        pts = []
        for s_i in range(9):
            t = s_i / 8.0
            p = p0.lerp(p1, t)
            tuck = -0.0014 * ((1.0 - math.sin(t * math.pi)) ** 2)
            p.z += arch_h * math.sin(t * math.pi) + tuck
            p.y += skew * math.sin(t * math.pi)
            p.x += x_shift * math.sin(t * math.pi)
            pts.append(p)
        return pts

    # Bottom finer rounded braided hiking lace bar (4.4mm diameter braided cord matching Gold 02!)
    _add_tube_to_bm(
        bm, lace_arc(eyelets_l[0], eyelets_r[0], 0.0054 + 0.0006 * side_sign, skew=0.0011 * side_sign),
        radius=0.0022, n_seg=8, mat_idx=5,
    )
    # 4 pairs of alternating over/under criss-cross dark charcoal-black rounded braided hiking laces
    lace_tweaks = [
        (0.0064, 0.0100, +0.0018, +0.0013),
        (0.0070, 0.0108, -0.0021, -0.0015),
        (0.0066, 0.0104, +0.0022, +0.0012),
        (0.0074, 0.0110, -0.0016, -0.0017),
    ]
    for i, (ha, hb, ska, dxa) in enumerate(lace_tweaks):
        _add_tube_to_bm(
            bm, lace_arc(eyelets_l[i], eyelets_r[i + 1], ha, skew=ska * side_sign, x_shift=dxa * side_sign),
            radius=0.00215, n_seg=8, mat_idx=5,
        )
        _add_tube_to_bm(
            bm, lace_arc(eyelets_r[i], eyelets_l[i + 1], hb, skew=-ska * 0.8 * side_sign, x_shift=-dxa * 0.7 * side_sign),
            radius=0.00215, n_seg=8, mat_idx=5,
        )

    # Compact tucked dark hiking-boot knot + small dark-gunmetal cord-lock collar (neat, rugged — matching Gold 02!)
    knot = 0.5 * (eyelets_l[-1] + eyelets_r[-1]) + Vector((side_sign * 0.0022, +0.007, 0.010))
    _add_tube_to_bm(
        bm,
        [knot + Vector((-0.0055, -0.001, -0.001)), knot + Vector((0.0, 0.0018, 0.0020)), knot + Vector((0.0055, -0.001, -0.001))],
        radius=0.0034, n_seg=8, mat_idx=5,
    )
    _add_torus_to_bm(bm, knot + Vector((0.0, 0.005, 0.001)), Vector((0.0, 0.85, 0.52)), 0.0034, 0.0017, n_maj=10, n_min=6, mat_idx=4, hole_mat_idx=5)

    # Compact tucked dark bow loops & short neat cord tails (subtle & authentic to wet matte-black hiking boots!)
    loop_cfg = [
        (-1.0, 1.06 if side_sign < 0 else 0.90, 0.002, 0.0025),
        (+1.0, 0.90 if side_sign < 0 else 1.08, 0.0035, -0.0025),
    ]
    for s_loop, asym, droop, y_bias in loop_cfg:
        l_pts = [
            knot,
            knot + Vector((s_loop * 0.010 * asym, +0.0035 + y_bias, +0.004)),
            knot + Vector((s_loop * 0.021 * asym, +0.002 + y_bias, +0.001 - droop)),
            knot + Vector((s_loop * 0.024 * asym, +0.009 + y_bias, -0.005 - droop)),
            knot + Vector((s_loop * 0.014 * asym, +0.011 + y_bias, -0.0035 - droop * 0.5)),
            knot,
        ]
        _add_tube_to_bm(bm, l_pts, radius=0.0020, n_seg=7, mat_idx=5)
        tail_pts = [
            knot,
            knot + Vector((s_loop * 0.009 * asym, +0.012 + y_bias * 0.5, -0.002)),
            knot + Vector((s_loop * 0.019 * asym, +0.019 + y_bias * 0.5, -0.009)),
            knot + Vector((s_loop * 0.026 * asym, +0.022, -0.016)),
        ]
        _add_tube_to_bm(bm, tail_pts, radius=0.0019, n_seg=7, mat_idx=5)

    # --- 5. PADDED WATERPROOF COLLAR RIM + DARK WET CHARCOAL RIBBED ANKLE SOCK (z = 0.045..0.165) ---
    n_sock = 32
    sock_prof = [
        # (z, rx, ry, y_off, slouch_amp)
        (0.045, 0.040, 0.047, -0.010, 0.0000),  # deep inside padded heel cup
        (0.074, 0.047, 0.055, -0.012, 0.0012),  # padded waterproof collar inner bolster
        (0.098, 0.050, 0.058, -0.014, 0.0020),  # padded boot collar crest right under cargo cuff!
        (0.114, 0.047, 0.054, -0.015, 0.0016),  # sock gather above collar
        (0.130, 0.048, 0.054, -0.015, 0.0018),  # dark charcoal ribbed sock fold
        (0.148, 0.047, 0.052, -0.015, 0.0010),  # upper tuck inside relaxed cargo cuff
        (0.165, 0.046, 0.050, -0.015, 0.0005),  # concealed inside cuff
    ]
    sock_rings = []
    sock_faces = []
    for ri, (z, rx, ry, yoff, samp) in enumerate(sock_prof):
        ring = []
        for j in range(n_sock):
            a = 2.0 * math.pi * j / n_sock
            rib = 0.0010 * math.cos(16.0 * a)
            slouch = samp * math.sin(2.0 * a + side_sign * 0.7 + ri * 0.9)
            ach = -0.003 * max(0.0, -math.sin(a)) ** 2
            px = cx_rest + (rx + rib + slouch) * math.cos(a)
            py = yoff + (ry + rib + slouch + ach) * math.sin(a)
            ring.append((bm.verts.new((px, py, z)), j / n_sock, (z - 0.045) * 5.5))
        sock_rings.append(ring)
    for i in range(len(sock_rings) - 1):
        r0, r1 = sock_rings[i], sock_rings[i + 1]
        for j in range(n_sock):
            jn = (j + 1) % n_sock
            v00, u00, vc0 = r0[j]
            v01, u01, _ = r0[jn]
            v11, u11, vc1 = r1[jn]
            v10, u10, _ = r1[j]
            if jn == 0:
                u01, u11 = 1.0, 1.0
            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True
            f.material_index = 6
            sock_faces.append((f, [(u00, vc0), (u01, vc0), (u11, vc1), (u10, vc1)]))
    f_sock_cap = bm.faces.new([v for v, _, _ in sock_rings[-1]])
    f_sock_cap.material_index = 6

    # Generate clean shoe-local UV projection so ripstop mesh weave & pebble rubber shaders stick cleanly!
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            lx = co.x - cx_rest
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (lx * 4.5 + 0.5, co.y * 4.5 + 0.5)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * 4.5 + 0.5, co.z * 4.5)
            else:
                lp[uv_layer].uv = (lx * 4.5 + 0.5, co.z * 4.5)
    for f, uvs in sock_faces:
        for lp, uv in zip(f.loops, uvs):
            lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    # Compute smooth baked boot crevice AO (`Col_CreaseAO`) from geometry + anatomical recesses (ZERO shader AO!)
    boot_ao = []
    boot_rg = []
    for v in bm.verts:
        lx = abs(v.co.x - cx_rest)
        ly = v.co.y
        lz = v.co.z
        u_est = max(0.0, min(1.0, (ly + 0.080) / 0.320))
        ao_v = 0.92
        rg_v = 0.15
        # Sole bottom & inter-lug crevices
        if lz < 0.024:
            ao_v = 0.42 + 0.40 * (lz / 0.024)
        # Mudguard welt crease right above midsole
        elif abs(lz - 0.034) < 0.006:
            ao_v = 0.58
        # Recessed lace throat beneath criss-cross laces
        if 0.28 < u_est < 0.72 and lx < 0.026 and lz > 0.055:
            ao_v = min(ao_v, 0.44)
        # Exposed toe cap dome & mudguard upper
        if u_est > 0.72 and lz > 0.038:
            ao_v = max(ao_v, 0.94)
            rg_v = 0.55
        boot_ao.append(ao_v)
        boot_rg.append(rg_v)

    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    _bake_crease_ao_attribute(bm, me, boot_ao, boot_rg, smooth_iters=1)
    bm.free()
    for key in ("sole", "toe", "canvas", "tpu", "eyelet", "lace", "sock"):
        me.materials.append(mats[key])

    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in me.vertices], 1.0, "REPLACE")
    return obj


def build_torso_silhouette(col, mats):
    """Subtle headless dark torso positioned behind camera eye for shadows & glass reflections only.
    ZERO neck, ZERO head, ZERO arms/sleeves!
    """
    bm = bmesh.new()
    # Rest coordinates around Torso bone head (0, 0, 1.06) .. tail (0, 0, 1.46)
    # Shifted slightly back (-Y) so torso chest stays well behind EYE camera near-clip
    prof = [
        (1.00, 0.175, 0.105, -0.05),
        (1.12, 0.185, 0.112, -0.06),
        (1.25, 0.195, 0.115, -0.07),
        (1.36, 0.185, 0.102, -0.08),
        (1.42, 0.135, 0.080, -0.09),
    ]
    n_seg = 20
    rings = []
    for z, rx, ry, yc in prof:
        ring = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg
            ring.append(bm.verts.new((rx * math.cos(a), yc + ry * math.sin(a), z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new("BODY_TorsoSilhouette_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["jacket"])

    obj = bpy.data.objects.new("BODY_TorsoSilhouette", me)
    col.objects.link(obj)
    vg = obj.vertex_groups.new(name="Torso")
    vg.add([v.index for v in me.vertices], 1.0, "REPLACE")
    return obj


# ----------------------------------------------------------------------
# ARMATURE + 1800-FRAME ZERO-SLIDING ANIMATION BAKER
# ----------------------------------------------------------------------
def build_armature(col):
    arm = bpy.data.armatures.new("BODY_Rig_arm")
    obj = bpy.data.objects.new("BODY_Rig", arm)
    col.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")

    # All bones unparented so exact world-space IK matrices bake with zero drift!
    specs = [
        ("Pelvis",  (0.0, 0.0, 0.94),         (0.0, 0.0, 1.06)),
        ("Torso",   (0.0, 0.0, 1.06),         (0.0, 0.0, 1.44)),
        ("Thigh_L", (-HIP_HALF_W, 0.0, REST_HIP_Z),  (-HIP_HALF_W, 0.0, REST_KNEE_Z)),
        ("Shin_L",  (-HIP_HALF_W, 0.0, REST_KNEE_Z), (-HIP_HALF_W, 0.0, ANKLE_H)),
        ("Foot_L",  (-HIP_HALF_W, 0.0, ANKLE_H),     (-HIP_HALF_W, 0.22, ANKLE_H)),
        ("Thigh_R", (+HIP_HALF_W, 0.0, REST_HIP_Z),  (+HIP_HALF_W, 0.0, REST_KNEE_Z)),
        ("Shin_R",  (+HIP_HALF_W, 0.0, REST_KNEE_Z), (+HIP_HALF_W, 0.0, ANKLE_H)),
        ("Foot_R",  (+HIP_HALF_W, 0.0, ANKLE_H),     (+HIP_HALF_W, 0.22, ANKLE_H)),
    ]
    for bname, h, t in specs:
        eb = arm.edit_bones.new(bname)
        eb.head = Vector(h)
        eb.tail = Vector(t)
        eb.roll = 0.0

    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return obj


def write_action_fcurves(arm_obj, bone_tracks, n_frames):
    """Fast Blender 5.2 slotted-action F-curve writer for all pose bones across 1800 frames."""
    ad = arm_obj.animation_data or arm_obj.animation_data_create()
    act = bpy.data.actions.new("BODY_Rig_Action")
    slot = act.slots.new(arm_obj.id_type, arm_obj.name)
    act.layers.new("Layer").strips.new(type="KEYFRAME")
    ad.action = act
    ad.action_slot = slot
    bag = act.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)

    frames = list(range(1, n_frames + 1))
    for bname, (locs, quats) in bone_tracks.items():
        # Ensure quaternion sign continuity for clean motion blur
        q_cont = [quats[0]]
        for q in quats[1:]:
            if q_cont[-1].dot(q) < 0.0:
                q_cont.append(-q)
            else:
                q_cont.append(q)

        # Location F-curves
        loc_path = f'pose.bones["{bname}"].location'
        for axis in range(3):
            fc = bag.fcurves.new(loc_path, index=axis)
            fc.keyframe_points.add(n_frames)
            coords = [v for f, p in zip(frames, locs) for v in (f, p[axis])]
            fc.keyframe_points.foreach_set("co", coords)
            fc.keyframe_points.foreach_set("interpolation", [1] * n_frames)
            fc.update()

        # Rotation quaternion F-curves
        rot_path = f'pose.bones["{bname}"].rotation_quaternion'
        for axis in range(4):
            fc = bag.fcurves.new(rot_path, index=axis)
            fc.keyframe_points.add(n_frames)
            coords = [v for f, q in zip(frames, q_cont) for v in (f, q[axis])]
            fc.keyframe_points.foreach_set("co", coords)
            fc.keyframe_points.foreach_set("interpolation", [1] * n_frames)
            fc.update()


def build_foot_tracks(cam_data, footsteps):
    """Build exact 1800-frame zero-sliding (x, y, z, yaw_deg, pitch_deg) tracks for Left and Right feet!
    Every planted stance holds its EXACT (x, y, ground.z(x, y)) with ZERO sliding.
    Every swing lifts smoothly in a parabolic arc clearing stoop risers cleanly.
    """
    N = len(cam_data)

    # Seated foot positions (planted flat on rug z=0.0, splayed naturally in front of armchair, clear of coffee table!)
    # Armchair eye is at (-1.75, -4.24). Knees around y=-3.55, ankles around y=-3.50 (toes y=-3.30, table starts y=-3.19)
    # Wait: let's keep ankles at y=-3.58 (toes reach -3.38, giving 19cm clearance to coffee table at -3.19!)
    sit_L = (-1.94, -3.56, 0.0, -7.0)   # x, y, z, yaw_deg (yaw=0 -> +Y, + = left, - = right)
    sit_R = (-1.53, -3.61, 0.0, -17.0)

    # R8 Gold-matching staggered soles synced to 3-row yellow tactile strip (y = 4.27..4.48) with strong Eco-Paver contact grounding!
    # Left boot toe reaches y=4.334 (overlapping tactile row 1, ~37% H); right boot toe reaches y=4.475 (across tactile rows 1-2, ~49% H)!
    ld_L = (0.015, 4.095, ground.z(0.015, 4.095) - 0.0018, 4.8)
    ld_R = (0.265, 4.235, ground.z(0.265, 4.235) + 0.0005, -2.0)
    sky_L = (-0.04, 3.68, ground.z(-0.04, 3.68), 1.0)
    sky_R = (+0.20, 3.68, ground.z(+0.20, 3.68), -9.0)

    # Standing feet at Shot 04 spot (+0.15, 1.70) facing neon canopy / far shops (yaw = -1.5 deg)
    pan_yaw = math.radians(-1.5)
    pan_rx, pan_ry = math.cos(pan_yaw), math.sin(pan_yaw)
    pan_Lx, pan_Ly = 0.15 - 0.12 * pan_rx, 1.70 - 0.12 * pan_ry
    pan_Rx, pan_Ry = 0.15 + 0.12 * pan_rx, 1.70 + 0.12 * pan_ry
    pan_L = (pan_Lx, pan_Ly, ground.z(pan_Lx, pan_Ly), +3.2)
    pan_R = (pan_Rx, pan_Ry, ground.z(pan_Rx, pan_Ry), -6.8)

    # Standing feet synced to R11 Shot 06 frontal look-back spot (-2.40, 5.85) facing #408 + fishball stall + WIN_LIVING (yaw = -140.5 deg)
    tb_yaw = math.radians(-140.5)
    tb_rx, tb_ry = math.cos(tb_yaw), math.sin(tb_yaw)
    tb_Lx, tb_Ly = -2.40 - 0.12 * tb_rx, 5.85 - 0.12 * tb_ry
    tb_Rx, tb_Ry = -2.40 + 0.12 * tb_rx, 5.85 + 0.12 * tb_ry
    tb_L = (tb_Lx, tb_Ly, ground.z(tb_Lx, tb_Ly), -135.0)
    tb_R = (tb_Rx, tb_Ry, ground.z(tb_Rx, tb_Ry), -146.0)

    # Final standing feet inside apartment (f1591..1800)
    end_Lx, end_Ly = -0.14, -1.36
    end_Rx, end_Ry = -0.36, -1.35
    end_L = (end_Lx, end_Ly, 0.0, -174.0)
    end_R = (end_Rx, end_Ry, 0.0, -182.0)

    # Assemble per-foot waypoint sequence: list of (land_frame_0idx, x, y, z, yaw_deg)
    def heading_to_yaw(hdg_deg):
        # footsteps heading_deg = atan2(vy, vx) where +Y = +90 deg
        # camera yaw_deg = 0 along +Y, + = left (-X), so yaw = hdg - 90
        return hdg_deg - 90.0

    # Collect footsteps split by L / R, replacing arrival at hero look-down, look-back & end with exact stances
    events_L = [(0, *sit_L), (150, *sit_L)]
    events_R = [(0, *sit_R), (150, *sit_R)]

    for s in footsteps:
        f0 = s["frame"] - 1
        foot = s["foot"]
        yw = heading_to_yaw(s["heading_deg"])
        # Snap the arrival steps at look-down spot (around f585..615) cleanly onto exact asymmetric hero stance!
        if 580 <= s["frame"] <= 615:
            if foot == "L":
                events_L.append((f0, *ld_L))
            else:
                events_R.append((f0, *ld_R))
        # Snap arrival at Shot 04 panorama spot (+0.40, 2.25) cleanly onto exact stance!
        elif 1046 <= s["frame"] <= 1068:
            if foot == "L":
                events_L.append((f0, *pan_L))
            else:
                events_R.append((f0, *pan_R))
        elif 1244 <= s["frame"] <= 1275:
            if foot == "L":
                events_L.append((f0, *tb_L))
            else:
                events_R.append((f0, *tb_R))
        elif s["frame"] >= 1580:
            if foot == "L":
                events_L.append((f0, *end_L))
            else:
                events_R.append((f0, *end_R))
        else:
            # Small natural toe-out (+5 deg L, -5 deg R)
            # During brief door-opening step-back (f315..f365) and Shot 03 canopy step-back (f710..f855),
            # walker steps backward while STILL facing forward (+Y, yaw ~ 0)!
            if 315 <= s["frame"] <= 365:
                yw = 0.0
            elif 710 <= s["frame"] <= 1030:
                yw = -4.0
            toe_out = +5.0 if foot == "L" else -5.0
            if foot == "L":
                events_L.append((f0, s["x"], s["y"], s["z"], yw + toe_out))
            else:
                events_R.append((f0, s["x"], s["y"], s["z"], yw + toe_out))

    def insert_sorted(ev_list, item):
        ev_list.append(item)
        ev_list.sort(key=lambda e: e[0])

    insert_sorted(events_L, (606, *ld_L))
    insert_sorted(events_R, (602, *ld_R))
    insert_sorted(events_L, (705, *ld_L))
    insert_sorted(events_R, (705, *ld_R))
    insert_sorted(events_L, (752, *sky_L))
    insert_sorted(events_R, (768, *sky_R))
    insert_sorted(events_L, (864, *sky_L))
    insert_sorted(events_R, (864, *sky_R))
    insert_sorted(events_L, (1034, *pan_L))
    insert_sorted(events_R, (1038, *pan_R))
    insert_sorted(events_L, (1070, *pan_L))
    insert_sorted(events_R, (1070, *pan_R))
    # Clean arrival & tack-sharp hold at Shot 05 street corridor (-0.60, 4.30, yaw=-84.0 deg) before strolling left at f1166
    c_yaw = math.radians(-84.0)
    c_rx, c_ry = math.cos(c_yaw), math.sin(c_yaw)
    mid_Lx, mid_Ly = -0.60 - 0.12 * c_rx, 4.30 - 0.12 * c_ry
    mid_Rx, mid_Ry = -0.60 + 0.12 * c_rx, 4.30 + 0.12 * c_ry
    insert_sorted(events_L, (1130, mid_Lx, mid_Ly, ground.z(mid_Lx, mid_Ly), -80.0))
    insert_sorted(events_R, (1134, mid_Rx, mid_Ry, ground.z(mid_Rx, mid_Ry), -90.0))
    insert_sorted(events_L, (1164, mid_Lx, mid_Ly, ground.z(mid_Lx, mid_Ly), -80.0))
    insert_sorted(events_R, (1164, mid_Rx, mid_Ry, ground.z(mid_Rx, mid_Ry), -90.0))
    # Settle & hold cleanly at Shot 06 look-back spot (-3.35, 4.65) facing oblique 408 vista (-130.5 deg)
    insert_sorted(events_L, (1252, *tb_L))
    insert_sorted(events_R, (1255, *tb_R))
    insert_sorted(events_L, (1306, *tb_L))
    insert_sorted(events_R, (1306, *tb_R))
    # End hold
    insert_sorted(events_L, (1596, *end_L))
    insert_sorted(events_R, (1596, *end_R))
    insert_sorted(events_L, (N - 1, *end_L))
    insert_sorted(events_R, (N - 1, *end_R))

    # Deduplicate near-simultaneous events (< 5 frames apart, keeping later)
    def clean_events(evs):
        out = []
        for e in evs:
            if out and e[0] - out[-1][0] < 5:
                out[-1] = e
            else:
                out.append(e)
        # Unwrap yaw continuously
        yaws = unwrap_angles_deg([e[4] for e in out])
        return [(e[0], e[1], e[2], e[3], yw) for e, yw in zip(out, yaws)]

    events_L = clean_events(events_L)
    events_R = clean_events(events_R)

    def eval_foot(evs):
        # Returns list of (x, y, z, yaw_deg, pitch_deg) for every frame 0..N-1
        track = [(evs[0][1], evs[0][2], evs[0][3], evs[0][4], 0.0)] * N
        for k in range(len(evs) - 1):
            f0, x0, y0, z0, yaw0 = evs[k]
            f1, x1, y1, z1, yaw1 = evs[k + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            dyaw = abs(yaw1 - yaw0)
            dz = abs(z1 - z0)
            dur = f1 - f0
            if dist < 0.015 and dyaw < 3.0 and dz < 0.01:
                # Pure stationary planted hold — 100% ZERO SLIDING!
                for f in range(f0, f1 + 1):
                    track[f] = (x0, y0, z0, yaw0, 0.0)
            else:
                # Foot stays planted for first ~55% of stride interval (double support + other foot's swing),
                # then lifts and swings smoothly over the last ~14-20 frames before landing at f1!
                swing_len = min(max(11, int(dur * 0.45)), 20)
                if dur < 14:
                    swing_len = max(4, dur - 2)
                f_lift = f1 - swing_len
                for f in range(f0, f_lift + 1):
                    track[f] = (x0, y0, z0, yaw0, 0.0)
                # Parabolic swing lift clearing any step riser cleanly
                lift_h = 0.075 + 0.055 * min(1.0, dist / 0.8) + 0.55 * dz
                for f in range(f_lift, f1 + 1):
                    u = (f - f_lift) / max(1, f1 - f_lift)
                    s = smootherstep(u)
                    fx = x0 + (x1 - x0) * s
                    fy = y0 + (y1 - y0) * s
                    # Base z stays at or above max(z0, z1) during mid-swing so toes NEVER clip stoop risers!
                    z_lin = z0 + (z1 - z0) * s
                    z_clear = max(z0, z1) * math.sin(math.pi * u) + z_lin * (1.0 - math.sin(math.pi * u))
                    fz = z_clear + lift_h * math.sin(math.pi * u)
                    fyaw = yaw0 + (yaw1 - yaw0) * s
                    # Natural toe-off (-14 deg) -> heel-strike (+10 deg) foot pitch during swing
                    fpitch = (-13.0 * math.sin(math.pi * u) + 11.0 * math.sin(2.0 * math.pi * u)) * min(1.0, dist / 0.35)
                    track[f] = (fx, fy, fz, fyaw, fpitch)
        return track

    return eval_foot(events_L), eval_foot(events_R)


def bake_body_animation(arm_obj):
    with open(os.path.join(ROOT, "core", "camera.json")) as fp:
        cam_data = json.load(fp)["data"]
    with open(os.path.join(ROOT, "core", "footsteps.json")) as fp:
        footsteps = json.load(fp)["footsteps"]

    N = len(cam_data)
    foot_L, foot_R = build_foot_tracks(cam_data, footsteps)

    # Compute smooth body heading from circular vector mean of both feet (impossible to 180-deg flip across 360 wraps!)
    raw_body_yaw = []
    for i in range(N):
        al = math.radians(foot_L[i][3])
        ar = math.radians(foot_R[i][3])
        raw_body_yaw.append(math.degrees(math.atan2(math.sin(al) + math.sin(ar), math.cos(al) + math.cos(ar))))
    raw_body_yaw = unwrap_angles_deg(raw_body_yaw)
    body_yaw = gauss_smooth_list(raw_body_yaw, 6.0)

    # Precompute rest bone world matrices (inverted)
    rest_inv = {b.name: b.matrix_local.inverted() for b in arm_obj.data.bones}
    bone_names = ["Pelvis", "Torso", "Thigh_L", "Shin_L", "Foot_L", "Thigh_R", "Shin_R", "Foot_R"]
    tracks = {bn: ([], []) for bn in bone_names}

    for i in range(N):
        cx, cy, cz = cam_data[i][0], cam_data[i][1], cam_data[i][2]
        cam_q = cam_data[i][3:7]
        cam_fx, cam_fy, _ = quat_to_fwd_xy(cam_q)
        cam_pos = Vector((cx, cy, cz))

        byaw = math.radians(body_yaw[i])
        fwd = Vector((-math.sin(byaw), math.cos(byaw), 0.0)).normalized()
        right = Vector((math.cos(byaw), math.sin(byaw), 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))

        # Seated weight (1.0 on frames 0..84, smoothly transitioning 1 -> 0 over frames 84..160)
        sit_w = 1.0 - smootherstep((i - 82) / 78.0)

        # Look-down relaxed hip-back offset (frames 595..720) so ankles at y=4.00..4.02 align naturally!
        ld_w = smootherstep((i - 585) / 22.0) * (1.0 - smootherstep((i - 715) / 30.0))

        # Foot positions & orientations
        lx, ly, lz, lyaw, lpitch = foot_L[i]
        rx, ry, rz, ryaw, rpitch = foot_R[i]
        ankle_L = Vector((lx, ly, lz + ANKLE_H))
        ankle_R = Vector((rx, ry, rz + ANKLE_H))
        mid_feet_xy = 0.5 * (Vector((lx, ly, 0.0)) + Vector((rx, ry, 0.0)))

        # Pelvis world position:
        # - Seated: deep on armchair cushion forward of reclined eyes (-1.75, -4.24, 1.09)
        #   so thighs extend cleanly forward into bottom ~16% of f0030 frame!
        # - Standing/walking: slightly behind camera eye; during look-down (ld_w), head leans forward
        #   over chest so pelvis sits ~0.22m BEHIND eye -> waistband NEVER enters look-down frustum,
        #   revealing full denim shins/cuffs + full hero sneakers (eyelets, laces, bows, toe caps)!
        pelvis_sit = Vector((cx, cy, 0.0)) + fwd * 0.28 + Vector((0.0, 0.0, 0.555))
        gz_feet = 0.5 * (lz + rz)
        # During look-down (ld_w), human leans head/upper-body forward from the hips with only a soft ~2.5cm knee-soften
        # (NOT a deep squat!) so knees never protrude over sneakers and all 3 ankle crease rings + full sneakers stay unobstructed!
        pelvis_drop = 0.72 - 0.20 * ld_w
        stand_pelvis_z = min(cz - pelvis_drop, gz_feet + ANKLE_H + L_THIGH + L_SHIN - (0.030 + 0.025 * ld_w))
        stand_pelvis_xy = Vector((cx, cy, 0.0)) * (0.72 + 0.28 * ld_w) + mid_feet_xy * (0.28 * (1.0 - ld_w)) - fwd * (0.06 + 0.185 * ld_w)
        pelvis_stand = Vector((stand_pelvis_xy.x, stand_pelvis_xy.y, stand_pelvis_z))

        pelvis_pos = pelvis_stand.lerp(pelvis_sit, sit_w)

        # Pelvis orientation (tilts slightly back when lounging in armchair, forward when looking down)
        pelvis_tilt = math.radians(-14.0 * sit_w + 14.0 * ld_w)
        pelvis_up = (up * math.cos(pelvis_tilt) - fwd * math.sin(pelvis_tilt)).normalized()
        pelvis_fwd = right.cross(pelvis_up).normalized()
        M_pelvis = bone_matrix_from_head_tail(pelvis_pos, pelvis_pos + pelvis_up * 0.12, pelvis_fwd)

        # Headless Torso silhouette: positioned strictly behind camera eye (>= 0.30m clearance & 0 verts in f0650!)
        cam_fwd_xy = Vector((cam_fx, cam_fy, 0.0)).normalized()
        torso_base = pelvis_pos + pelvis_up * 0.08 - cam_fwd_xy * (0.24 + 0.08 * sit_w + 0.28 * ld_w)
        torso_base.z = min(torso_base.z, cz - 0.66)
        # Keep torso top well below eye_z and behind eye_xy so it NEVER clips near plane or enters f0650 look-down
        torso_top = Vector((cx - cam_fwd_xy.x * (0.34 + 0.30 * ld_w), cy - cam_fwd_xy.y * (0.34 + 0.30 * ld_w), cz - (0.42 + 0.06 * ld_w)))
        if (torso_top - torso_base).length < 0.16:
            torso_top = torso_base + Vector((0, 0, 0.20))
        M_torso = bone_matrix_from_head_tail(torso_base, torso_top, cam_fwd_xy)

        # Hip socket positions (slightly splayed when seated for relaxed knees!)
        hip_w = HIP_HALF_W * (1.0 + 0.22 * sit_w + 0.18 * ld_w)
        hip_L = pelvis_pos - right * hip_w + Vector((0.0, 0.0, 0.02))
        hip_R = pelvis_pos + right * hip_w + Vector((0.0, 0.0, 0.02))

        # Knee pole directions (slightly splayed outward when seated, like 01_apartment_night.png!)
        pole_L = (fwd - right * (0.34 * sit_w + 0.08) + up * (0.24 * sit_w)).normalized()
        pole_R = (fwd + right * (0.34 * sit_w + 0.08) + up * (0.24 * sit_w)).normalized()

        # Solve 2-bone IK for both legs!
        if sit_w > 0.01:
            knee_L_ik = solve_2bone_ik(hip_L, ankle_L, pole_L)
            knee_R_ik = solve_2bone_ik(hip_R, ankle_R, pole_R)
            # Natural relaxed armchair thigh height: knees sit cleanly in bottom 14-18% of f0030 at 62 deg HFOV
            knee_L_sit = hip_L + (fwd * 0.94 - right * 0.25 + up * 0.16).normalized() * L_THIGH
            knee_R_sit = hip_R + (fwd * 0.94 + right * 0.25 + up * 0.16).normalized() * L_THIGH
            knee_L = knee_L_ik.lerp(knee_L_sit, sit_w)
            knee_R = knee_R_ik.lerp(knee_R_sit, sit_w)
        else:
            knee_L = solve_2bone_ik(hip_L, ankle_L, pole_L)
            knee_R = solve_2bone_ik(hip_R, ankle_R, pole_R)

        # Keep the planted shins behind the lacing. The long stride puts the rear
        # knee farther back. Re-anchor the shin at the ankle to prevent cuff drift
        # when the two-bone reach limiter engages on the extended front leg.
        if ld_w:
            for knee, ankle, retreat in ((knee_L, ankle_L, 0.188), (knee_R, ankle_R, 0.245)):
                rear = ankle - fwd * retreat + up * math.sqrt(L_SHIN**2 - retreat**2)
                knee[:] = knee.lerp(rear, ld_w)

        # Build world matrices for Thighs & Shins
        # Remember rest pose Thigh/Shin point along -Z (+Y bone axis = -Z world) with +Z bone axis = +Y world (forward!)
        M_thigh_L = bone_matrix_from_head_tail(hip_L, knee_L, pole_L)
        M_shin_L = bone_matrix_from_head_tail(knee_L, ankle_L, pole_L)
        M_thigh_R = bone_matrix_from_head_tail(hip_R, knee_R, pole_R)
        M_shin_R = bone_matrix_from_head_tail(knee_R, ankle_R, pole_R)

        # Foot matrices (rest pose Foot points along +Y with +Z up!)
        def make_foot_mat(ankle, fyaw_deg, fpitch_deg):
            yr = math.radians(fyaw_deg)
            pr = math.radians(fpitch_deg)
            ffwd = Vector((-math.sin(yr) * math.cos(pr), math.cos(yr) * math.cos(pr), math.sin(pr))).normalized()
            fup = Vector((math.sin(yr) * math.sin(pr), -math.cos(yr) * math.sin(pr), math.cos(pr))).normalized()
            return bone_matrix_from_head_tail(ankle, ankle + ffwd * 0.22, fup)

        M_foot_L = make_foot_mat(ankle_L, lyaw, lpitch)
        M_foot_R = make_foot_mat(ankle_R, ryaw, rpitch)

        world_mats = {
            "Pelvis": M_pelvis,
            "Torso": M_torso,
            "Thigh_L": M_thigh_L,
            "Shin_L": M_shin_L,
            "Foot_L": M_foot_L,
            "Thigh_R": M_thigh_R,
            "Shin_R": M_shin_R,
            "Foot_R": M_foot_R,
        }
        for bn, mw in world_mats.items():
            mb = rest_inv[bn] @ mw
            loc, rot, _ = mb.decompose()
            tracks[bn][0].append(loc)
            tracks[bn][1].append(rot)

    write_action_fcurves(arm_obj, tracks, N)


def check_boot_rays(sc, shoes, blockers):
    """Compare the isolated in-frame shoe silhouettes with the dressed lower body."""
    from mathutils.bvhtree import BVHTree
    sc.frame_set(650)
    deps = bpy.context.evaluated_depsgraph_get()
    with open(os.path.join(ROOT, "core", "camera.json")) as fp:
        row = json.load(fp)["data"][649]
    origin, rotation = Vector(row[:3]), Quaternion(row[3:7])
    tang = math.tan(math.radians(row[7] / 2))
    right, up, fwd = [rotation @ Vector(axis) for axis in ((1,0,0),(0,1,0),(0,0,-1))]
    def tree(obj):
        return BVHTree.FromObject(obj, deps)
    obstacles = [tree(ob) for ob in blockers]
    results = []
    for shoe in shoes:
        obj = shoe.evaluated_get(deps)
        isolated = tree(shoe)
        sole = min(v.co.z for v in obj.data.vertices)
        toe = max(v.co.y for v in obj.data.vertices)
        ankle = obj.matrix_world @ obj.parent.pose.bones["Foot_" + shoe.name[-1]].head
        total = clear = upper = clear_upper = 0
        min_j, max_j, min_i, max_i = 9999, -1, 9999, -1
        for j in range(620):
            base = fwd + up * ((j+.5-540)*tang/960)
            for i in range(500, 1440):
                ray = (base + right * ((i+.5-960)*tang/960)).normalized()
                pt, _, face, distance = isolated.ray_cast(origin, ray)
                if pt is None:
                    continue
                visible = all(t.ray_cast(origin, ray, distance)[0] is None for t in obstacles)
                total += 1
                clear += visible
                if visible:
                    min_j = min(min_j, j); max_j = max(max_j, j)
                    min_i = min(min_i, i); max_i = max(max_i, i)
                if pt.y >= ankle.y + .05:
                    upper += 1
                    clear_upper += visible
        ratio = clear_upper / max(1, upper)
        print(f"RAYS f0650 {shoe.name}: toe={toe:.4f} sole={sole:.4f} "
              f"full in-frame silhouette={clear}/{total} ({clear/max(1,total):.2%}), "
              f"forward of ankle collar={clear_upper}/{upper} ({ratio:.2%}), "
              f"px_x=[{min_i}..{max_i}] ({min_i/19.2:.1f}%..{max_i/19.2:.1f}% W) "
              f"px_y=[{min_j}..{max_j}] ({min_j/10.8:.1f}%..{max_j/10.8:.1f}% H)")
        results.append((shoe.name, ratio))
    for sname, ratio in results:
        assert ratio > 0.98, f"FAIL: {sname} forward-of-collar unoccluded {ratio:.2%} <= 98%!"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection("BODY")
    mats = build_materials()

    arm_obj = build_armature(col)
    jeans = build_jeans_mesh(col, mats)
    shoe_L = build_sneaker_mesh(col, "BODY_Sneaker_L", "Foot_L", -1.0, mats)
    shoe_R = build_sneaker_mesh(col, "BODY_Sneaker_R", "Foot_R", +1.0, mats)
    torso = build_torso_silhouette(col, mats)

    for mesh_obj in (jeans, shoe_L, shoe_R, torso):
        mesh_obj.parent = arm_obj
        mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_deform_preserve_volume = True

    bake_body_animation(arm_obj)

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = L.FRAMES
    sc.render.fps = L.FPS
    check_boot_rays(sc, (shoe_L, shoe_R), (jeans, torso))
    sc.frame_set(30)

    bkit.publish("BODY", col)


if __name__ == "__main__":
    build()
