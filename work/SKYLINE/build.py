"""Build SKYLINE -> publish/SKYLINE.blend (collection SKYLINE).

Round 2 Upgrade:
  - 34+ staggered multi-width Hong Kong high-rise residential & commercial tower slabs
    (cruciform, stepped setback, twin-slab, recessed-bay, commercial-crown) with
    rooftop mechanical cores, concrete water tanks, elevator penthouses & ruby beacons.
  - Non-repetitive, irregular HK apartment window shader:
      * Dark mechanical / refuge floor bands every 12-16 stories
      * Vertical dark structural fin / stairwell strips breaking horizontal repetition
      * Floor-level + flat-cluster + single-room occupancy modulation
      * Per-pane curtain/blind partial occlusion so no two windows look identical
      * Authentic warm tungsten / amber / soft fluorescent mix (ZERO stark dotted grids!)
  - Rich distant +X street corridor closure (x=44..135m) with receding low-level
    streetlamp pools, shopfront bokeh & distant high-rise canyon for f1150!
"""
import bpy
import bmesh
import math
import os
import sys
import random
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import bkit

PREFIX = "SKYLINE"
RNG = random.Random(20049)


def nm(s):
    return f"{PREFIX}_{s}"


def fast_box(name, col, x0, x1, y0, y1, z0, z1, mat=None):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = (cx, cy, cz)
    col.objects.link(o)
    return o


def fast_cyl(name, col, loc, radius, depth, mat=None, verts=8):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=radius, radius2=radius, depth=depth,
    )
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    col.objects.link(o)
    return o


def fast_sphere(name, col, loc, radius, mat=None, segs=8, rings=6):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    col.objects.link(o)
    return o


# ---------------------------------------------------------------------------
# NON-REPETITIVE HONG KONG HIGH-RISE APARTMENT SLAB SHADERS
# ---------------------------------------------------------------------------
def make_hk_tower_mat(
    name,
    base_col=(0.036, 0.038, 0.036),
    win_w=1.45,
    story_h=2.85,
    win_density=0.20,
    win_strength=1.85,
    refuge_every=14.0,
    fin_every=6.0,
    flat_span=2.5,
    seed_offset=0.0,
    commercial_lower=False,
):
    """Weathered damp concrete/tiled HK high-rise tower facade with truly irregular
    clustered residential/commercial windows:
      - Dark mechanical / refuge floor bands every `refuge_every` stories
      - Vertical dark concrete core / structural fin columns every `fin_every` bays
      - Floor-level occupancy modulation + flat-cluster + single-room lights
      - Continuous 3D noise curtain/blind modulation so no two panes look stamped!
      - Concrete facade subtle moisture/grime weathering
    """
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Metallic"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.28
        bsdf.inputs["Coat Roughness"].default_value = 0.22

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    psep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], psep.inputs["Vector"])

    # Subtle weathered concrete variation on base color (vertical rain streaking + floor bands)
    ns_wall = nt.nodes.new("ShaderNodeTexNoise")
    ns_wall.inputs["Scale"].default_value = 0.09
    ns_wall.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], ns_wall.inputs["Vector"])
    rmp_w = nt.nodes.new("ShaderNodeMapRange")
    rmp_w.inputs["From Min"].default_value = 0.25
    rmp_w.inputs["From Max"].default_value = 0.78
    rmp_w.inputs["To Min"].default_value = 0.65
    rmp_w.inputs["To Max"].default_value = 1.45
    rmp_w.clamp = True
    nt.links.new(ns_wall.outputs["Fac"], rmp_w.inputs["Value"])

    # World-space coordinates (with seed shift so neighboring towers never align!)
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(psep.outputs["X"], add_xy.inputs[0])
    nt.links.new(psep.outputs["Y"], add_xy.inputs[1])

    shift_u = nt.nodes.new("ShaderNodeMath")
    shift_u.operation = "ADD"
    shift_u.inputs[1].default_value = seed_offset * 3.17
    nt.links.new(add_xy.outputs["Value"], shift_u.inputs[0])

    div_u = nt.nodes.new("ShaderNodeMath")
    div_u.operation = "DIVIDE"
    div_u.inputs[1].default_value = win_w
    nt.links.new(shift_u.outputs["Value"], div_u.inputs[0])

    div_v = nt.nodes.new("ShaderNodeMath")
    div_v.operation = "DIVIDE"
    div_v.inputs[1].default_value = story_h
    nt.links.new(psep.outputs["Z"], div_v.inputs[0])

    frac_u = nt.nodes.new("ShaderNodeMath"); frac_u.operation = "FRACT"
    nt.links.new(div_u.outputs["Value"], frac_u.inputs[0])
    frac_v = nt.nodes.new("ShaderNodeMath"); frac_v.operation = "FRACT"
    nt.links.new(div_v.outputs["Value"], frac_v.inputs[0])

    # Subtle vertical architectural bay/balcony shadow ripple + irregular concrete weathering
    sin_fin = nt.nodes.new("ShaderNodeMath"); sin_fin.operation = "SINE"
    mul_fin_f = nt.nodes.new("ShaderNodeMath"); mul_fin_f.operation = "MULTIPLY"; mul_fin_f.inputs[1].default_value = 6.283185
    nt.links.new(frac_u.outputs["Value"], mul_fin_f.inputs[0])
    nt.links.new(mul_fin_f.outputs["Value"], sin_fin.inputs[0])
    rib_mod = nt.nodes.new("ShaderNodeMapRange")
    rib_mod.inputs["From Min"].default_value = -1.0
    rib_mod.inputs["From Max"].default_value = 1.0
    rib_mod.inputs["To Min"].default_value = 0.76
    rib_mod.inputs["To Max"].default_value = 1.18
    nt.links.new(sin_fin.outputs["Value"], rib_mod.inputs["Value"])

    wall_var = nt.nodes.new("ShaderNodeMath"); wall_var.operation = "MULTIPLY"
    nt.links.new(rmp_w.outputs["Result"], wall_var.inputs[0])
    nt.links.new(rib_mod.outputs["Result"], wall_var.inputs[1])

    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.blend_type = "MULTIPLY"
    mix_base.inputs["Factor"].default_value = 1.0
    mix_base.inputs[6].default_value = (*base_col, 1.0)
    nt.links.new(wall_var.outputs["Value"], mix_base.inputs[7])
    nt.links.new(mix_base.outputs[2], bsdf.inputs["Base Color"])

    # Soft rain-veiled window aperture box (smooth edge falloff kills harsh binary white pixel dots!)
    hu_a = nt.nodes.new("ShaderNodeMapRange")
    hu_a.inputs["From Min"].default_value = 0.20; hu_a.inputs["From Max"].default_value = 0.30; hu_a.clamp = True
    hu_b = nt.nodes.new("ShaderNodeMapRange")
    hu_b.inputs["From Min"].default_value = 0.80; hu_b.inputs["From Max"].default_value = 0.70; hu_b.clamp = True
    nt.links.new(frac_u.outputs["Value"], hu_a.inputs["Value"])
    nt.links.new(frac_u.outputs["Value"], hu_b.inputs["Value"])
    mask_u = nt.nodes.new("ShaderNodeMath"); mask_u.operation = "MULTIPLY"
    nt.links.new(hu_a.outputs["Result"], mask_u.inputs[0])
    nt.links.new(hu_b.outputs["Result"], mask_u.inputs[1])

    hv_a = nt.nodes.new("ShaderNodeMapRange")
    hv_a.inputs["From Min"].default_value = 0.38; hv_a.inputs["From Max"].default_value = 0.48; hv_a.clamp = True
    hv_b = nt.nodes.new("ShaderNodeMapRange")
    hv_b.inputs["From Min"].default_value = 0.72; hv_b.inputs["From Max"].default_value = 0.62; hv_b.clamp = True
    nt.links.new(frac_v.outputs["Value"], hv_a.inputs["Value"])
    nt.links.new(frac_v.outputs["Value"], hv_b.inputs["Value"])
    mask_v = nt.nodes.new("ShaderNodeMath"); mask_v.operation = "MULTIPLY"
    nt.links.new(hv_a.outputs["Result"], mask_v.inputs[0])
    nt.links.new(hv_b.outputs["Result"], mask_v.inputs[1])

    win_box = nt.nodes.new("ShaderNodeMath"); win_box.operation = "MULTIPLY"
    nt.links.new(mask_u.outputs["Value"], win_box.inputs[0])
    nt.links.new(mask_v.outputs["Value"], win_box.inputs[1])

    # Transom and off-centre mullion interrupt the glow of each occupied flat.
    for frac,centre,width in ((frac_u,.49,.037),(frac_v,.615,.016)):
        delta = nt.nodes.new("ShaderNodeMath")
        delta.operation = "SUBTRACT"
        delta.inputs[1].default_value = centre
        nt.links.new(frac.outputs[0],delta.inputs[0])
        dist = nt.nodes.new("ShaderNodeMath")
        dist.operation = "ABSOLUTE"
        nt.links.new(delta.outputs[0],dist.inputs[0])
        frame = nt.nodes.new("ShaderNodeMath")
        frame.operation = "GREATER_THAN"
        frame.inputs[1].default_value = width
        nt.links.new(dist.outputs[0],frame.inputs[0])
        panes = nt.nodes.new("ShaderNodeMath")
        panes.operation = "MULTIPLY"
        nt.links.new(frame.outputs[0],panes.inputs[0])
        nt.links.new(win_box.outputs[0],panes.inputs[1])
        win_box = panes

    # 1. Dark mechanical / refuge floor bands every `refuge_every` stories!
    fl_v = nt.nodes.new("ShaderNodeMath"); fl_v.operation = "FLOOR"
    nt.links.new(div_v.outputs["Value"], fl_v.inputs[0])
    mod_ref = nt.nodes.new("ShaderNodeMath"); mod_ref.operation = "MODULO"; mod_ref.inputs[1].default_value = refuge_every
    nt.links.new(fl_v.outputs["Value"], mod_ref.inputs[0])
    not_refuge = nt.nodes.new("ShaderNodeMath"); not_refuge.operation = "GREATER_THAN"; not_refuge.inputs[1].default_value = 1.5
    nt.links.new(mod_ref.outputs["Value"], not_refuge.inputs[0])

    # 2. Dark vertical structural fin / stairwell column every `fin_every` bays!
    fl_u_fine = nt.nodes.new("ShaderNodeMath"); fl_u_fine.operation = "FLOOR"
    nt.links.new(div_u.outputs["Value"], fl_u_fine.inputs[0])
    mod_fin = nt.nodes.new("ShaderNodeMath"); mod_fin.operation = "FLOORED_MODULO"; mod_fin.inputs[1].default_value = fin_every
    nt.links.new(fl_u_fine.outputs["Value"], mod_fin.inputs[0])
    not_fin = nt.nodes.new("ShaderNodeMath"); not_fin.operation = "GREATER_THAN"; not_fin.inputs[1].default_value = 0.8
    nt.links.new(mod_fin.outputs["Value"], not_fin.inputs[0])

    # 3. Floor-level occupancy variation (some floors mostly dark, some lively!)
    comb_flr = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_flr.inputs["X"].default_value = seed_offset + 3.7
    comb_flr.inputs["Z"].default_value = 11.1
    nt.links.new(fl_v.outputs["Value"], comb_flr.inputs["Y"])
    wn_flr = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn_flr.noise_dimensions = "3D"
    nt.links.new(comb_flr.outputs["Vector"], wn_flr.inputs["Vector"])
    flr_prob = nt.nodes.new("ShaderNodeMapRange")
    flr_prob.inputs["To Min"].default_value = win_density * 0.25
    flr_prob.inputs["To Max"].default_value = win_density * 1.95
    nt.links.new(wn_flr.outputs["Value"], flr_prob.inputs["Value"])

    # 4. Irregular flat-cluster + single-room occupancy
    div_flat = nt.nodes.new("ShaderNodeMath"); div_flat.operation = "DIVIDE"; div_flat.inputs[1].default_value = flat_span
    nt.links.new(div_u.outputs["Value"], div_flat.inputs[0])
    fl_u = nt.nodes.new("ShaderNodeMath"); fl_u.operation = "FLOOR"
    nt.links.new(div_flat.outputs["Value"], fl_u.inputs[0])

    comb_flat = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_flat.inputs["Z"].default_value = seed_offset
    nt.links.new(fl_u.outputs["Value"], comb_flat.inputs["X"])
    nt.links.new(fl_v.outputs["Value"], comb_flat.inputs["Y"])
    wn_flat = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn_flat.noise_dimensions = "3D"
    nt.links.new(comb_flat.outputs["Vector"], wn_flat.inputs["Vector"])

    comb_fine = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_fine.inputs["Z"].default_value = seed_offset + 19.3
    nt.links.new(fl_u_fine.outputs["Value"], comb_fine.inputs["X"])
    nt.links.new(fl_v.outputs["Value"], comb_fine.inputs["Y"])
    wn_fine = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn_fine.noise_dimensions = "3D"
    nt.links.new(comb_fine.outputs["Vector"], wn_fine.inputs["Vector"])

    lit_flat = nt.nodes.new("ShaderNodeMath"); lit_flat.operation = "LESS_THAN"
    nt.links.new(wn_flat.outputs["Value"], lit_flat.inputs[0])
    nt.links.new(flr_prob.outputs["Result"], lit_flat.inputs[1])

    # Within a lit flat, ~30% of individual rooms are still dark/curtained -> organic irregular clusters!
    room_open = nt.nodes.new("ShaderNodeMath"); room_open.operation = "GREATER_THAN"; room_open.inputs[1].default_value = 0.28
    nt.links.new(wn_fine.outputs["Value"], room_open.inputs[0])
    lit_cluster = nt.nodes.new("ShaderNodeMath"); lit_cluster.operation = "MULTIPLY"
    nt.links.new(lit_flat.outputs["Value"], lit_cluster.inputs[0])
    nt.links.new(room_open.outputs["Value"], lit_cluster.inputs[1])

    # Occasional isolated single-room night light
    lit_single = nt.nodes.new("ShaderNodeMath"); lit_single.operation = "LESS_THAN"; lit_single.inputs[1].default_value = win_density * 0.32
    nt.links.new(wn_fine.outputs["Value"], lit_single.inputs[0])

    lit_any = nt.nodes.new("ShaderNodeMath"); lit_any.operation = "MAXIMUM"
    nt.links.new(lit_cluster.outputs["Value"], lit_any.inputs[0])
    nt.links.new(lit_single.outputs["Value"], lit_any.inputs[1])

    # Exclude roofs & lowest podium (< 16m)
    nsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], nsep.inputs["Vector"])
    abs_nz = nt.nodes.new("ShaderNodeMath"); abs_nz.operation = "ABSOLUTE"
    nt.links.new(nsep.outputs["Z"], abs_nz.inputs[0])
    wall_only = nt.nodes.new("ShaderNodeMath"); wall_only.operation = "LESS_THAN"; wall_only.inputs[1].default_value = 0.45
    nt.links.new(abs_nz.outputs["Value"], wall_only.inputs[0])

    above_podium = nt.nodes.new("ShaderNodeMath"); above_podium.operation = "GREATER_THAN"; above_podium.inputs[1].default_value = 12.0
    nt.links.new(psep.outputs["Z"], above_podium.inputs[0])

    # Combine all masks
    def mul_chain(a, b):
        m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"
        nt.links.new(a, m.inputs[0]); nt.links.new(b, m.inputs[1])
        return m.outputs["Value"]

    msk = mul_chain(win_box.outputs["Value"], lit_any.outputs["Value"])
    msk = mul_chain(msk, not_refuge.outputs["Value"])
    msk = mul_chain(msk, not_fin.outputs["Value"])
    msk = mul_chain(msk, wall_only.outputs["Value"])
    msk = mul_chain(msk, above_podium.outputs["Value"])

    # 5. Per-pane curtain/blind partial occlusion (continuous 3D noise breaks rectangular stamp look!)
    ns_curt = nt.nodes.new("ShaderNodeTexNoise")
    ns_curt.inputs["Scale"].default_value = 0.68
    ns_curt.inputs["Detail"].default_value = 3.0
    nt.links.new(geom.outputs["Position"], ns_curt.inputs["Vector"])
    rmp_curt = nt.nodes.new("ShaderNodeMapRange")
    rmp_curt.inputs["From Min"].default_value = 0.30
    rmp_curt.inputs["From Max"].default_value = 0.72
    rmp_curt.inputs["To Min"].default_value = 0.18
    rmp_curt.inputs["To Max"].default_value = 1.15
    rmp_curt.clamp = True
    nt.links.new(ns_curt.outputs["Fac"], rmp_curt.inputs["Value"])

    # Rich Kowloon night residential window palette: warm-amber (2600K), dim-gold, and cool-fluorescent (5000K)!
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = (1.00, 0.52, 0.14, 1.0)  # deep warm 2600K amber apartment glow
    e1 = cr.color_ramp.elements.new(0.42)
    e1.color = (0.98, 0.68, 0.26, 1.0)                         # warm dim-gold tungsten apartment
    e2 = cr.color_ramp.elements.new(0.68)
    e2.color = (0.90, 0.78, 0.52, 1.0)                         # warm cream living room
    e3 = cr.color_ramp.elements.new(0.80)
    e3.color = (0.78, 0.86, 0.92, 1.0)                         # cool 5000K HK fluorescent flat
    cr.color_ramp.elements[-1].position = 1.0
    cr.color_ramp.elements[-1].color = (0.64, 0.78, 0.90, 1.0)  # crisp cool 5000K office/kitchen fluorescent
    # One light temperature per flat, continuously changing brightness per room.
    palette = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(wn_flat.outputs["Color"],palette.inputs[0])
    nt.links.new(palette.outputs["Y"], cr.inputs["Fac"])

    # Crisp readable luminance variety peering through Kowloon rain mist!
    rmp_br = nt.nodes.new("ShaderNodeMapRange")
    rmp_br.inputs["To Min"].default_value = 0.24 * win_strength
    rmp_br.inputs["To Max"].default_value = 2.15 * win_strength
    nt.links.new(wn_fine.outputs["Value"], rmp_br.inputs["Value"])

    br_mod = mul_chain(rmp_br.outputs["Result"], rmp_curt.outputs["Result"])
    win_em_str = mul_chain(msk, br_mod)

    # Subtle hazy atmospheric Kowloon up-glow bounce on lower concrete tower facades
    z_haze = nt.nodes.new("ShaderNodeMapRange")
    z_haze.inputs["From Min"].default_value = 12.0
    z_haze.inputs["From Max"].default_value = 108.0
    z_haze.inputs["To Min"].default_value = 0.20
    z_haze.inputs["To Max"].default_value = 0.025
    z_haze.clamp = True
    nt.links.new(psep.outputs["Z"], z_haze.inputs["Value"])

    wall_glow_str = mul_chain(z_haze.outputs["Result"], wall_only.outputs["Value"])
    wall_glow_str = mul_chain(wall_glow_str, rmp_w.outputs["Result"])

    # Warm humid Kowloon city-glow bounce grading gently into warm smoky night charcoal aloft!
    cr_bounce = nt.nodes.new("ShaderNodeValToRGB")
    cr_bounce.color_ramp.elements[0].position = 0.0
    cr_bounce.color_ramp.elements[0].color = (0.175, 0.128, 0.086, 1.0)  # warm humid Kowloon street bounce
    cr_bounce.color_ramp.elements[1].position = 1.0
    cr_bounce.color_ramp.elements[1].color = (0.092, 0.078, 0.066, 1.0)  # smoky warm charcoal upper mist
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.inputs["From Min"].default_value = 10.0
    z_norm.inputs["From Max"].default_value = 95.0
    z_norm.inputs["To Min"].default_value = 0.0
    z_norm.inputs["To Max"].default_value = 1.0
    z_norm.clamp = True
    nt.links.new(psep.outputs["Z"], z_norm.inputs["Value"])
    nt.links.new(z_norm.outputs["Result"], cr_bounce.inputs["Fac"])

    # Combine window emission (high strength) + subtle concrete misty bounce (low strength)
    em_col_mix = nt.nodes.new("ShaderNodeMix")
    em_col_mix.data_type = "RGBA"
    em_col_mix.inputs["Factor"].default_value = 0.0
    nt.links.new(msk, em_col_mix.inputs["Factor"])
    nt.links.new(cr_bounce.outputs["Color"], em_col_mix.inputs[6])
    nt.links.new(cr.outputs["Color"], em_col_mix.inputs[7])

    em_str_sum = nt.nodes.new("ShaderNodeMath")
    em_str_sum.operation = "MAXIMUM"
    nt.links.new(win_em_str, em_str_sum.inputs[0])
    nt.links.new(wall_glow_str, em_str_sum.inputs[1])

    nt.links.new(em_col_mix.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(em_str_sum.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def make_cross_street_facade_mat(name, seed_offset=0.0, warm_bias=1.0):
    """Dark wet concrete Hong Kong distant tenement silhouette shader (Round 5 P0 fix):
      - Dark wet concrete albedo (0.025, 0.026, 0.029) with VERY subtle dark-slate
        atmospheric base emission (<= 0.035) — ZERO flat grey-brown card look!
      - Tiny irregular residential apartment windows (0.65m wide x 0.95m tall grid,
        only ~16% randomly lit, dim muted warm/cool emission 0.22..0.45).
      - ZERO oversized ground-floor shop_msk glowing rectangles!
    """
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.54
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.20

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    psep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], psep.inputs["Vector"])

    # Concrete weathering noise (dark wet concrete with subtle vertical streak variation)
    ns_w = nt.nodes.new("ShaderNodeTexNoise")
    ns_w.inputs["Scale"].default_value = 0.22
    ns_w.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], ns_w.inputs["Vector"])
    rmp_nw = nt.nodes.new("ShaderNodeMapRange")
    rmp_nw.inputs["From Min"].default_value = 0.25
    rmp_nw.inputs["From Max"].default_value = 0.78
    rmp_nw.inputs["To Min"].default_value = 0.72
    rmp_nw.inputs["To Max"].default_value = 1.25
    rmp_nw.clamp = True
    nt.links.new(ns_w.outputs["Fac"], rmp_nw.inputs["Value"])

    mix_alb = nt.nodes.new("ShaderNodeMix"); mix_alb.data_type = "RGBA"; mix_alb.blend_type = "MULTIPLY"
    mix_alb.inputs["Factor"].default_value = 1.0
    mix_alb.inputs[6].default_value = (0.025, 0.026, 0.029, 1.0)
    nt.links.new(rmp_nw.outputs["Result"], mix_alb.inputs[7])
    nt.links.new(mix_alb.outputs[2], bsdf.inputs["Base Color"])

    # Very subtle dark-slate atmospheric base tint (emission strength capped <= 0.035!)
    z_grad = nt.nodes.new("ShaderNodeMapRange")
    z_grad.inputs["From Min"].default_value = 0.0
    z_grad.inputs["From Max"].default_value = 34.0
    z_grad.inputs["To Min"].default_value = 0.0
    z_grad.inputs["To Max"].default_value = 1.0
    z_grad.clamp = True
    nt.links.new(psep.outputs["Z"], z_grad.inputs["Value"])

    cr_atm = nt.nodes.new("ShaderNodeValToRGB")
    cr_atm.color_ramp.elements[0].position = 0.0
    cr_atm.color_ramp.elements[0].color = (0.052 * warm_bias, 0.048, 0.056, 1.0)
    cr_atm.color_ramp.elements[1].position = 1.0
    cr_atm.color_ramp.elements[1].color = (0.032, 0.038, 0.048, 1.0)
    nt.links.new(z_grad.outputs["Result"], cr_atm.inputs["Fac"])

    # Tiny irregular residential apartment window grid (0.65m wide x 0.95m tall!)
    add_xy = nt.nodes.new("ShaderNodeMath"); add_xy.operation = "ADD"
    nt.links.new(psep.outputs["X"], add_xy.inputs[0])
    nt.links.new(psep.outputs["Y"], add_xy.inputs[1])
    shift_u = nt.nodes.new("ShaderNodeMath"); shift_u.operation = "ADD"; shift_u.inputs[1].default_value = seed_offset * 2.3
    nt.links.new(add_xy.outputs["Value"], shift_u.inputs[0])

    # Cell pitch 1.35m wide x 2.75m tall -> window aperture 0.48*1.35=0.65m x 0.345*2.75=0.95m
    div_u = nt.nodes.new("ShaderNodeMath"); div_u.operation = "DIVIDE"; div_u.inputs[1].default_value = 1.35
    nt.links.new(shift_u.outputs["Value"], div_u.inputs[0])
    div_v = nt.nodes.new("ShaderNodeMath"); div_v.operation = "DIVIDE"; div_v.inputs[1].default_value = 2.75
    nt.links.new(psep.outputs["Z"], div_v.inputs[0])
    fu = nt.nodes.new("ShaderNodeMath"); fu.operation = "FRACT"; nt.links.new(div_u.outputs["Value"], fu.inputs[0])
    fv = nt.nodes.new("ShaderNodeMath"); fv.operation = "FRACT"; nt.links.new(div_v.outputs["Value"], fv.inputs[0])

    def _band(val, lo, hi):
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo
        b = nt.nodes.new("ShaderNodeMath"); b.operation = "LESS_THAN"; b.inputs[1].default_value = hi
        nt.links.new(val, a.inputs[0]); nt.links.new(val, b.inputs[0])
        m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"
        nt.links.new(a.outputs["Value"], m.inputs[0]); nt.links.new(b.outputs["Value"], m.inputs[1])
        return m.outputs["Value"]

    w_u = _band(fu.outputs["Value"], 0.26, 0.74)
    w_v = _band(fv.outputs["Value"], 0.34, 0.685)
    w_z = _band(psep.outputs["Z"], 4.2, 33.0)

    # Exclude roofs
    nsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], nsep.inputs["Vector"])
    abs_nz = nt.nodes.new("ShaderNodeMath"); abs_nz.operation = "ABSOLUTE"
    nt.links.new(nsep.outputs["Z"], abs_nz.inputs[0])
    wall_only = nt.nodes.new("ShaderNodeMath"); wall_only.operation = "LESS_THAN"; wall_only.inputs[1].default_value = 0.45
    nt.links.new(abs_nz.outputs["Value"], wall_only.inputs[0])

    # Only ~16% randomly lit residential windows
    flu = nt.nodes.new("ShaderNodeMath"); flu.operation = "FLOOR"; nt.links.new(div_u.outputs["Value"], flu.inputs[0])
    flv = nt.nodes.new("ShaderNodeMath"); flv.operation = "FLOOR"; nt.links.new(div_v.outputs["Value"], flv.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); comb.inputs["Z"].default_value = seed_offset + 5.1
    nt.links.new(flu.outputs["Value"], comb.inputs["X"]); nt.links.new(flv.outputs["Value"], comb.inputs["Y"])
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
    nt.links.new(comb.outputs["Vector"], wn.inputs["Vector"])
    lit_w = nt.nodes.new("ShaderNodeMath"); lit_w.operation = "LESS_THAN"; lit_w.inputs[1].default_value = 0.16
    nt.links.new(wn.outputs["Value"], lit_w.inputs[0])

    # Second white noise channel for per-window color & dim brightness variation (0.22..0.45)
    comb2 = nt.nodes.new("ShaderNodeCombineXYZ"); comb2.inputs["Z"].default_value = seed_offset + 29.7
    nt.links.new(flu.outputs["Value"], comb2.inputs["X"]); nt.links.new(flv.outputs["Value"], comb2.inputs["Y"])
    wn2 = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn2.noise_dimensions = "3D"
    nt.links.new(comb2.outputs["Vector"], wn2.inputs["Vector"])

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(w_u, m1.inputs[0]); nt.links.new(w_v, m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; nt.links.new(m1.outputs["Value"], m2.inputs[0]); nt.links.new(w_z, m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; nt.links.new(m2.outputs["Value"], m3.inputs[0]); nt.links.new(wall_only.outputs["Value"], m3.inputs[1])
    win_msk = nt.nodes.new("ShaderNodeMath"); win_msk.operation = "MULTIPLY"; nt.links.new(m3.outputs["Value"], win_msk.inputs[0]); nt.links.new(lit_w.outputs["Value"], win_msk.inputs[1])

    # Muted warm tungsten / soft cream / cool dim residential interior window palette
    cr_wc = nt.nodes.new("ShaderNodeValToRGB")
    cr_wc.color_ramp.elements[0].position = 0.0
    cr_wc.color_ramp.elements[0].color = (0.95, 0.62, 0.28, 1.0)
    e_m = cr_wc.color_ramp.elements.new(0.55)
    e_m.color = (0.86, 0.80, 0.66, 1.0)
    cr_wc.color_ramp.elements[-1].position = 1.0
    cr_wc.color_ramp.elements[-1].color = (0.66, 0.76, 0.82, 1.0)
    nt.links.new(wn2.outputs["Color"], cr_wc.inputs["Fac"])

    col_mix = nt.nodes.new("ShaderNodeMix"); col_mix.data_type = "RGBA"
    nt.links.new(win_msk.outputs["Value"], col_mix.inputs["Factor"])
    nt.links.new(cr_atm.outputs["Color"], col_mix.inputs[6])
    nt.links.new(cr_wc.outputs["Color"], col_mix.inputs[7])

    # Base emission <= 0.035 so dark wet silhouettes read cleanly in night fog
    base_str = nt.nodes.new("ShaderNodeMath"); base_str.operation = "MULTIPLY"
    base_str.inputs[1].default_value = 0.028
    nt.links.new(rmp_nw.outputs["Result"], base_str.inputs[0])

    # Dim muted apartment window emission 0.22..0.45
    rmp_ws = nt.nodes.new("ShaderNodeMapRange")
    rmp_ws.inputs["To Min"].default_value = 0.22
    rmp_ws.inputs["To Max"].default_value = 0.45
    nt.links.new(wn2.outputs["Value"], rmp_ws.inputs["Value"])
    win_s = nt.nodes.new("ShaderNodeMath"); win_s.operation = "MULTIPLY"
    nt.links.new(win_msk.outputs["Value"], win_s.inputs[0])
    nt.links.new(rmp_ws.outputs["Result"], win_s.inputs[1])

    s_out = nt.nodes.new("ShaderNodeMath"); s_out.operation = "MAXIMUM"
    nt.links.new(base_str.outputs["Value"], s_out.inputs[0])
    nt.links.new(win_s.outputs["Value"], s_out.inputs[1])

    nt.links.new(col_mix.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(s_out.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def make_corridor_mist_mat(name, low_col=(0.30, 0.20, 0.11), high_col=(0.08, 0.095, 0.12), emit_str=0.95, alpha_peak=0.34):
    """Low-altitude backlit humid Kowloon street-corridor mist plane (peaks right across z=1..14m!)."""
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emit_str

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Warm-sodium near wet asphalt grading up into cool humid slate aloft
    cr_c = nt.nodes.new("ShaderNodeValToRGB")
    cr_c.color_ramp.elements[0].position = 0.0
    cr_c.color_ramp.elements[0].color = (*low_col, 1.0)
    e_m = cr_c.color_ramp.elements.new(0.45)
    e_m.color = (
        0.5 * (low_col[0] + high_col[0]),
        0.5 * (low_col[1] + high_col[1]),
        0.5 * (low_col[2] + high_col[2]),
        1.0,
    )
    cr_c.color_ramp.elements[-1].position = 1.0
    cr_c.color_ramp.elements[-1].color = (*high_col, 1.0)
    nt.links.new(sep.outputs["Z"], cr_c.inputs["Fac"])
    nt.links.new(cr_c.outputs["Color"], em.inputs["Color"])

    # Soft vertical + horizontal mist density envelope (strong across lower street depth, fading softly at top/edges)
    cr_z = nt.nodes.new("ShaderNodeValToRGB")
    cr_z.color_ramp.interpolation = "EASE"
    cr_z.color_ramp.elements[0].position = 0.0
    cr_z.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    e1 = cr_z.color_ramp.elements.new(0.18)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = cr_z.color_ramp.elements.new(0.62)
    e2.color = (0.65, 0.65, 0.65, 1.0)
    cr_z.color_ramp.elements[-1].position = 1.0
    cr_z.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], cr_z.inputs["Fac"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.6
    ns.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Generated"], ns.inputs["Vector"])
    rmp_n = nt.nodes.new("ShaderNodeMapRange")
    rmp_n.inputs["From Min"].default_value = 0.25
    rmp_n.inputs["From Max"].default_value = 0.75
    rmp_n.inputs["To Min"].default_value = 0.78
    rmp_n.inputs["To Max"].default_value = 1.18
    rmp_n.clamp = True
    nt.links.new(ns.outputs["Fac"], rmp_n.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath"); mul1.operation = "MULTIPLY"
    nt.links.new(cr_z.outputs["Color"], mul1.inputs[0])
    nt.links.new(rmp_n.outputs["Result"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = alpha_peak
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])

    nt.links.new(mul2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_humid_haze_mat(name, color=(0.055, 0.056, 0.054), emit_str=0.45, alpha_peak=0.28):
    """Neutral humid charcoal / warm-grey Hong Kong rainy night mist card (ZERO purple/cyan fog!)."""
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = emit_str

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    cr_z = nt.nodes.new("ShaderNodeValToRGB")
    cr_z.color_ramp.interpolation = "EASE"
    cr_z.color_ramp.elements[0].position = 0.0
    cr_z.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = cr_z.color_ramp.elements.new(0.26)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = cr_z.color_ramp.elements.new(0.68)
    e2.color = (0.55, 0.55, 0.55, 1.0)
    cr_z.color_ramp.elements[-1].position = 1.0
    cr_z.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], cr_z.inputs["Fac"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = alpha_peak
    nt.links.new(cr_z.outputs["Color"], mul.inputs[0])

    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_hk_tower(name, col, cx, cy, w, d, h, mat, roof_mat, beacon_mat, style="slab", has_beacon=False):
    """Builds one authentic Hong Kong 30-50 story residential/commercial tower slab
    with stepped setbacks, cruciform wings, twin-slab lightwells, dark mechanical bands,
    rooftop concrete water tanks, elevator penthouses, and antennas.
    """
    # Main tower shaft
    fast_box(nm(f"{name}_core"), col, cx - w * 0.5, cx + w * 0.5, cy - d * 0.5, cy + d * 0.5, -1.0, h, mat)

    # Dark mechanical refuge setback band midway up tall towers (signature HK silhouette!)
    if h > 90.0:
        z_mech = h * RNG.uniform(0.46, 0.58)
        fast_box(
            nm(f"{name}_mech"), col,
            cx - w * 0.52, cx + w * 0.52, cy - d * 0.52, cy + d * 0.52,
            z_mech, z_mech + 3.4, roof_mat,
        )

    if style == "cruciform":
        wing_h = h * RNG.uniform(0.84, 0.96)
        fast_box(
            nm(f"{name}_w1"), col,
            cx - w * 0.66, cx + w * 0.66,
            cy - d * 0.25, cy + d * 0.25,
            -1.0, wing_h, mat,
        )
        fast_box(
            nm(f"{name}_w2"), col,
            cx - w * 0.25, cx + w * 0.25,
            cy - d * 0.64, cy + d * 0.64,
            -1.0, wing_h * 0.94, mat,
        )
    elif style == "stepped":
        # Two-stage stepped setback upper crown
        h_s1 = RNG.uniform(10.0, 18.0)
        fast_box(
            nm(f"{name}_s1"), col,
            cx - w * 0.40, cx + w * 0.40,
            cy - d * 0.40, cy + d * 0.40,
            h - 0.5, h + h_s1, mat,
        )
        h_s2 = RNG.uniform(6.0, 12.0)
        fast_box(
            nm(f"{name}_s2"), col,
            cx - w * 0.26, cx + w * 0.26,
            cy - d * 0.28, cy + d * 0.28,
            h + h_s1 - 0.5, h + h_s1 + h_s2, mat,
        )
        h += h_s1 + h_s2
    elif style == "twin_slab":
        # Classic HK twin residential tower slabs linked by dark elevator core
        gap = w * 0.14
        fast_box(
            nm(f"{name}_tw_l"), col,
            cx - w * 0.68, cx - gap,
            cy - d * 0.54, cy + d * 0.54,
            -1.0, h * RNG.uniform(0.92, 1.04), mat,
        )
        fast_box(
            nm(f"{name}_tw_r"), col,
            cx + gap, cx + w * 0.68,
            cy - d * 0.54, cy + d * 0.54,
            -1.0, h * RNG.uniform(0.88, 1.02), mat,
        )
        # Central dark elevator shaft bridge
        fast_box(
            nm(f"{name}_tw_c"), col,
            cx - gap * 1.1, cx + gap * 1.1,
            cy - d * 0.30, cy + d * 0.30,
            -1.0, h + 4.5, roof_mat,
        )
    elif style == "recessed_bay":
        # Protruding flank wings leaving a dark central architectural recess
        fast_box(
            nm(f"{name}_rb_l"), col,
            cx - w * 0.55, cx - w * 0.16,
            cy - d * 0.62, cy + d * 0.52,
            -1.0, h * 0.96, mat,
        )
        fast_box(
            nm(f"{name}_rb_r"), col,
            cx + w * 0.16, cx + w * 0.55,
            cy - d * 0.62, cy + d * 0.52,
            -1.0, h * 0.92, mat,
        )

    # Subtle vertical structural column/balcony fins on front/side faces so Shot 03 upper towers read non-planar!
    n_fins = 3 if w < 19.0 else 4
    fin_z0 = 14.0
    fin_z1 = max(fin_z0 + 4.0, h - 1.5)
    for fi in range(n_fins):
        fx = cx - w * 0.42 + (w * 0.84) * (fi / max(1, n_fins - 1))
        fast_box(nm(f"{name}_vfin_{fi}"), col, fx - 0.34, fx + 0.34, cy - d * 0.54, cy - d * 0.48, fin_z0, fin_z1, roof_mat)
    # Periodic thin horizontal concrete balcony/cornice bands every ~16m on tall hero slabs
    if h > 85.0:
        for z_rib in (32.0, 52.0, 74.0, 96.0):
            if z_rib < h - 6.0:
                fast_box(nm(f"{name}_hrib_{int(z_rib)}"), col, cx - w * 0.525, cx + w * 0.525, cy - d * 0.525, cy + d * 0.525, z_rib - 0.28, z_rib + 0.28, roof_mat)

    # Rooftop elevator machine room, concrete water tank & parapet
    pw, pd, ph = w * 0.36, d * 0.36, RNG.uniform(4.0, 7.5)
    fast_box(nm(f"{name}_ph"), col, cx - pw * 0.5, cx + pw * 0.5, cy - pd * 0.5, cy + pd * 0.5, h, h + ph, roof_mat)
    tw = min(w * 0.24, 3.8)
    fast_box(nm(f"{name}_wt"), col, cx + pw * 0.18, cx + pw * 0.18 + tw, cy - tw * 0.5, cy + tw * 0.5, h, h + 3.6, roof_mat)
    fast_box(nm(f"{name}_par"), col, cx - w * 0.52, cx + w * 0.52, cy - d * 0.52, cy + d * 0.52, h - 0.3, h + 1.4, roof_mat)

    if name.startswith("far_") and cy <= 115:
        tx,ty = cx-w*.30, cy-d*.17
        r = min(1.55,w*.09)
        fast_cyl(nm(name+"_cistern"),col,(tx,ty,h+3.55),r,3.6,roof_mat,verts=16)
        for dz in (1.9,3.35,5.29):
            fast_cyl(nm(name+"_hoop"),col,(tx,ty,h+dz),r+.08,.12,roof_mat,verts=16)
        for dx in (-r*.62,r*.62):
            fast_cyl(nm(name+"_tankleg"),col,(tx+dx,ty,h+1.47),.1,.95,roof_mat)
    if has_beacon or h > 112.0:
        mast_h = RNG.uniform(8.0, 18.0)
        fast_cyl(nm(f"{name}_mast"), col, (cx, cy, h + ph + mast_h * 0.5), 0.18, mast_h, roof_mat, verts=6)
        if has_beacon:
            fast_sphere(nm(f"{name}_bcn"), col, (cx, cy, h + ph + mast_h + 0.35), 0.42, beacon_mat)


def add_haze_card(name, col, p0, p1, z0, z1, mat):
    bm = bmesh.new()
    v0 = bm.verts.new((p0[0], p0[1], z0))
    v1 = bm.verts.new((p1[0], p1[1], z0))
    v2 = bm.verts.new((p1[0], p1[1], z1))
    v3 = bm.verts.new((p0[0], p0[1], z1))
    bm.faces.new((v0, v1, v2, v3))
    me = bpy.data.meshes.new(nm(name) + "_m")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(nm(name), me)
    o.visible_shadow = False
    o.visible_diffuse = False
    col.objects.link(o)
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(PREFIX)

    # 7 distinct rain-veiled warm Hong Kong concrete high-rise materials with sparse warm-gold distant windows!
    tower_mats = [
        make_hk_tower_mat("tw_0", base_col=(0.036, 0.034, 0.032), win_w=1.40, story_h=2.80, win_density=0.25, win_strength=1.65, refuge_every=13.0, fin_every=5.0, flat_span=2.4, seed_offset=1.1),
        make_hk_tower_mat("tw_1", base_col=(0.042, 0.038, 0.035), win_w=1.65, story_h=2.95, win_density=0.23, win_strength=1.55, refuge_every=15.0, fin_every=6.0, flat_span=2.8, seed_offset=7.3),
        make_hk_tower_mat("tw_2", base_col=(0.034, 0.032, 0.030), win_w=1.28, story_h=2.70, win_density=0.27, win_strength=1.75, refuge_every=12.0, fin_every=7.0, flat_span=2.1, seed_offset=14.7),
        make_hk_tower_mat("tw_3", base_col=(0.040, 0.036, 0.033), win_w=1.78, story_h=3.05, win_density=0.22, win_strength=1.48, refuge_every=16.0, fin_every=5.0, flat_span=3.1, seed_offset=23.9),
        make_hk_tower_mat("tw_4", base_col=(0.033, 0.031, 0.029), win_w=1.48, story_h=2.82, win_density=0.26, win_strength=1.68, refuge_every=14.0, fin_every=6.0, flat_span=2.6, seed_offset=37.2),
        make_hk_tower_mat("tw_5", base_col=(0.038, 0.035, 0.032), win_w=1.34, story_h=2.72, win_density=0.24, win_strength=1.58, refuge_every=11.0, fin_every=8.0, flat_span=2.2, seed_offset=51.8),
        make_hk_tower_mat("tw_6", base_col=(0.036, 0.033, 0.031), win_w=1.58, story_h=2.88, win_density=0.26, win_strength=1.72, refuge_every=17.0, fin_every=6.0, flat_span=2.9, seed_offset=68.4),
    ]
    roof_mat = bkit.make_simple_pbr(nm("roof_concrete"), (0.032, 0.032, 0.031), rough=0.76)
    beacon_mat = bkit.make_simple_pbr(nm("beacon_ruby"), (0.90, 0.14, 0.10), rough=0.2, emit=(0.95, 0.14, 0.10), emit_strength=28.0)

    # =========================================================================
    # 0. ROUND 10 SHOT 03 CENTRAL SKY-SLOT DISTANT HIGH-RISES (y = 88..172m)
    #    6 dark slender distant Hong Kong towers mathematically framed into the
    #    central sky slot (left & right edges + lower-mid center peering subtly
    #    through rainy night mist, leaving upper-center night sky cleanly open!)
    #    with tiny crisp warm-lit & cool-lit apartment window pinpricks!
    # =========================================================================
    sky_slot_mats = [
        make_hk_tower_mat("tw_slot_0", base_col=(0.022, 0.023, 0.025), win_w=1.45, story_h=2.85, win_density=0.25, win_strength=3.40, refuge_every=14.0, fin_every=5.0, flat_span=2.2, seed_offset=81.3),
        make_hk_tower_mat("tw_slot_1", base_col=(0.020, 0.022, 0.024), win_w=1.60, story_h=2.95, win_density=0.23, win_strength=3.10, refuge_every=16.0, fin_every=6.0, flat_span=2.6, seed_offset=93.7),
    ]
    canyon_towers = [
        # (cx, cy, w, d, h, style, beacon) — projected into Shot 03 sky slot (x_ndc in [-0.08, +0.115])!
        # Left flank towers framing left edge of central sky slot (up to ~85-91% H)
        ( -8.4,  92.0,  7.6,  8.5, 132.0, "stepped",      True),
        ( -5.0, 118.0,  7.4,  9.0, 152.0, "recessed_bay", False),
        # Right flank towers framing right edge of central sky slot (up to ~84-93% H)
        ( 11.4,  94.0,  8.0,  9.0, 140.0, "recessed_bay", False),
        (  9.4, 126.0,  8.2,  9.5, 162.0, "stepped",      True),
        # Distant lower-mid mist-veiled towers peering subtly into lower half of central slot (upper-center OPEN sky!)
        (  1.6, 138.0,  7.2,  8.5, 108.0, "slab",         False),
        ( -1.8, 166.0,  8.4,  9.5, 134.0, "stepped",      False),
    ]
    for ci, (cx, cy, w, d, h, sty, bcn) in enumerate(canyon_towers):
        build_hk_tower(f"canyon_{ci}", col, cx, cy, w, d, h, sky_slot_mats[ci % len(sky_slot_mats)], roof_mat, beacon_mat, style=sty, has_beacon=bcn)

    # =========================================================================
    # 1. STAGGERED MULTI-WIDTH HONG KONG HIGH-RISE WALL BEHIND TONG LAU (y = 45..182m)
    #    Round 9: STRICTLY preserves central sky slot (|x| < 5.5m for y < 90m) AND
    #    keeps the upper-center Shot 03 sky wedge OPEN to authentic rainy HK night sky!
    # =========================================================================
    hero_towers = [
        # (cx, cy, w, d, h, style, beacon)
        # Flanking estates pushed cleanly outside |x| < 5.5m for y < 90m (accounting for full wing spans!)
        (-18.8,  45.0, 15.0, 10.5,  64.0, "twin_slab",    False),  # x_max = -8.6 (< -5.5!)
        ( 18.8,  45.0, 14.4, 12.0,  76.0, "recessed_bay", False),  # x_min = +10.9 (> +5.5!)
        (-36.0,  45.0, 19.0, 13.0,  90.0, "stepped",      False),
        ( 35.5,  45.0, 18.5, 13.0,  85.0, "cruciform",    False),
        (-19.0,  75.0, 16.0, 12.0,  86.0, "recessed_bay", False),  # x_max = -10.2 (< -5.5!)
        ( 20.5,  75.0, 18.0, 15.0, 114.0, "stepped",      False),  # x_min = +11.1 (> +5.5!)
        (-24.5, 115.0, 19.5, 15.5, 148.0, "cruciform",    False),
        ( 25.5, 115.0, 17.6, 15.5, 144.0, "recessed_bay", False),

        # Wide flanking residential & commercial estates (y = 68..122m, x = -96..+96m)
        (-54.0,  70.0, 20.0, 16.0,  94.0, "twin_slab",    False),
        (-76.0,  78.0, 22.0, 17.0, 104.0, "cruciform",    False),
        (-96.0,  86.0, 20.0, 16.0,  88.0, "slab",         False),
        ( 54.0,  68.0, 19.5, 16.0, 106.0, "recessed_bay", False),
        ( 76.0,  76.0, 21.0, 17.0, 118.0, "stepped",      True),
        ( 96.0,  84.0, 20.0, 16.0,  96.0, "slab",         False),

        (-33.0,  96.0, 18.5, 15.0, 142.0, "stepped",      True),
        ( 35.0,  98.0, 19.0, 15.5, 146.0, "cruciform",    False),
        (-48.0, 106.0, 21.0, 16.0, 120.0, "recessed_bay", False),
        ( 50.0, 108.0, 20.0, 16.0, 130.0, "twin_slab",    False),
        (-70.0, 112.0, 22.0, 17.0, 112.0, "slab",         False),
        ( 72.0, 114.0, 22.0, 17.0, 122.0, "cruciform",    False),

        # Deep 45-55 story Hong Kong skyline landmarks (y = 142..182m — flanking left/right, center sky OPEN!)
        (-28.0, 144.0, 20.0, 16.5, 156.0, "stepped",      True),
        ( 32.0, 148.0, 21.0, 17.0, 154.0, "cruciform",    True),
        (-46.0, 152.0, 22.0, 17.0, 136.0, "recessed_bay", False),
        ( 48.0, 154.0, 22.0, 17.0, 142.0, "stepped",      False),
        (-72.0, 158.0, 24.0, 18.0, 126.0, "cruciform",    False),
        ( 72.0, 160.0, 24.0, 18.0, 132.0, "cruciform",    False),
        (-94.0, 152.0, 22.0, 18.0, 116.0, "slab",         False),
        ( 94.0, 154.0, 22.0, 18.0, 120.0, "slab",         False),
    ]
    for i, (cx, cy, w, d, h, sty, bcn) in enumerate(hero_towers):
        build_hk_tower(f"far_{i}", col, cx, cy, w, d, h, tower_mats[i % len(tower_mats)], roof_mat, beacon_mat, style=sty, has_beacon=bcn)

    # =========================================================================
    # 2. STREET CORRIDOR END TOWERS (EAST +X FOR f1150 -> 05, AND WEST -X)
    #    Dense canyon closing the Mong Kok corridor cleanly!
    # =========================================================================
    east_towers = [
        ( 49.0,  25.5, 15.5, 14.5,  88.0, "cruciform",    False),
        ( 51.0, -11.5, 15.5, 14.5,  84.0, "recessed_bay", False),
        ( 66.0,  26.5, 17.0, 15.5, 110.0, "stepped",      True),
        ( 68.0, -12.5, 17.0, 15.5, 102.0, "twin_slab",    False),
        ( 84.0,  24.0, 18.0, 16.0, 124.0, "cruciform",    False),
        ( 86.0, -10.0, 18.0, 16.0, 116.0, "recessed_bay", False),
        # Street-end closing high-rise wall straight ahead along +X corridor
        (106.0,   9.5, 20.0, 26.0, 134.0, "twin_slab",    True),
        (114.0,  34.0, 19.0, 18.0, 120.0, "cruciform",    False),
        (114.0, -16.0, 19.0, 18.0, 114.0, "stepped",      False),
        (132.0,  12.0, 24.0, 28.0, 148.0, "stepped",      True),
    ]
    for i, (cx, cy, w, d, h, sty, bcn) in enumerate(east_towers):
        build_hk_tower(f"east_{i}", col, cx, cy, w, d, h, tower_mats[(i + 2) % len(tower_mats)], roof_mat, beacon_mat, style=sty, has_beacon=bcn)

    west_towers = [
        (-54.0,  26.0, 16.0, 14.5,  86.0, "recessed_bay", False),
        (-56.0, -12.0, 16.0, 14.5,  80.0, "cruciform",    False),
        (-74.0,  28.0, 18.0, 15.5, 106.0, "stepped",      False),
        (-76.0, -14.0, 18.0, 15.5,  98.0, "twin_slab",    False),
        (-106.0,  9.0, 20.0, 24.0, 126.0, "stepped",      True),
    ]
    for i, (cx, cy, w, d, h, sty, bcn) in enumerate(west_towers):
        build_hk_tower(f"west_{i}", col, cx, cy, w, d, h, tower_mats[(i + 1) % len(tower_mats)], roof_mat, beacon_mat, style=sty, has_beacon=bcn)

    # =========================================================================
    # 3. DISTANT +X CORRIDOR STREET-LEVEL GLOW, RECEDING SIGNS & TRAFFIC BOKEH (f1150!)
    #    Dark weathered Tong Lau continuity + restrained warm shopfront slits & dark-cased signs!
    # =========================================================================
    tail_mat = bkit.make_simple_pbr(nm("bokeh_ruby"),   (0.92, 0.14, 0.10), rough=0.2, emit=(0.95, 0.14, 0.10), emit_strength=22.0)
    head_mat = bkit.make_simple_pbr(nm("bokeh_warm"),   (1.00, 0.88, 0.65), rough=0.2, emit=(1.00, 0.86, 0.60), emit_strength=18.0)
    sod_mat  = bkit.make_simple_pbr(nm("bokeh_sodium"), (0.96, 0.56, 0.20), rough=0.2, emit=(0.96, 0.56, 0.20), emit_strength=18.0)
    jade_tl  = bkit.make_simple_pbr(nm("bokeh_jade"),   (0.14, 0.82, 0.38), rough=0.2, emit=(0.14, 0.84, 0.38), emit_strength=18.0)
    shop_w   = bkit.make_simple_pbr(nm("far_shop_w"),   (0.28, 0.19, 0.10), rough=0.5, emit=(0.88, 0.56, 0.24), emit_strength=0.62)
    shop_c   = bkit.make_simple_pbr(nm("far_shop_c"),   (0.20, 0.22, 0.20), rough=0.5, emit=(0.68, 0.74, 0.68), emit_strength=0.44)
    dark_sh  = bkit.make_simple_pbr(nm("far_dark_sh"),  (0.028, 0.029, 0.032), rough=0.62)
    sgn_r    = bkit.make_simple_pbr(nm("far_sgn_r"),    (0.12, 0.03, 0.02), rough=0.4, emit=(0.86, 0.20, 0.14), emit_strength=2.1)
    sgn_g    = bkit.make_simple_pbr(nm("far_sgn_g"),    (0.12, 0.08, 0.03), rough=0.4, emit=(0.88, 0.56, 0.18), emit_strength=1.9)
    sgn_j    = bkit.make_simple_pbr(nm("far_sgn_j"),    (0.03, 0.11, 0.05), rough=0.4, emit=(0.16, 0.72, 0.34), emit_strength=1.8)
    far_road = bkit.make_simple_pbr(nm("far_road"),     (0.025, 0.025, 0.028), rough=0.14, coat=0.75)

    # Extend dark wet street plane & dark lower Tong Lau facades cleanly from x=42..102m
    fast_box(nm("far_asphalt"), col, 44.0, 102.0, -2.0, 17.5, -0.58, -0.49, far_road)
    fast_box(nm("far_wall_f"), col, 42.0, 102.0, 15.2, 20.0, -0.5, 16.5, dark_sh)
    fast_box(nm("far_wall_n"), col, 42.0, 102.0, -5.0,  0.0, -0.5, 16.5, dark_sh)

    # Distant receding shuttered & muted small warm shopfront bays + slender dark-cased signs (x = 46..90m)
    sgn_mats = [sgn_r, sgn_g, sgn_j]
    for ti, tx in enumerate((46.0, 52.0, 59.0, 66.0, 74.0, 83.0)):
        if ti % 2 == 0:
            fast_box(nm(f"fshop_f_{ti}"), col, tx - 0.85, tx + 0.85, 15.05, 15.22, 0.20, 2.05, shop_w)
        else:
            fast_box(nm(f"fshop_f_{ti}"), col, tx - 0.70, tx + 0.70, 15.05, 15.22, 0.20, 1.95, shop_c)
        if ti % 3 != 1:
            fast_box(nm(f"fshop_n_{ti}"), col, tx - 0.75, tx + 0.75, -0.22, -0.05, 0.20, 2.00, shop_w if ti % 3 == 0 else shop_c)

        # Slender distant neon signs with dark metal casing frames
        zf = 4.6 + (ti % 3) * 1.4
        zn = 5.0 + ((ti + 1) % 3) * 1.3
        yf0, yf1 = 11.9 + (ti % 3) * 0.5, 13.7
        yn0, yn1 = 1.7, 3.6 - (ti % 2) * 0.45
        fast_box(nm(f"fsgn_fc_{ti}"), col, tx - 0.14, tx + 0.14, yf0, yf1, zf, zf + 0.58, dark_sh)
        fast_box(nm(f"fsgn_f_{ti}"),  col, tx - 0.16, tx + 0.16, yf0 + 0.08, yf1 - 0.08, zf + 0.10, zf + 0.48, sgn_mats[ti % 3])
        fast_box(nm(f"fsgn_nc_{ti}"), col, tx + 1.8, tx + 2.08, yn0, yn1, zn, zn + 0.54, dark_sh)
        fast_box(nm(f"fsgn_n_{ti}"),  col, tx + 1.78, tx + 2.10, yn0 + 0.08, yn1 - 0.08, zn + 0.10, zn + 0.44, sgn_mats[(ti + 1) % 3])

        # Sodium streetlamp dots receding down both sides (slightly staggered in X/Y)
        fast_sphere(nm(f"slamp_f_{ti}"), col, (tx + (ti % 2) * 1.4, 12.9, 6.2), 0.14, sod_mat)
        fast_sphere(nm(f"slamp_n_{ti}"), col, (tx + 3.2 - (ti % 3) * 0.8, 4.4, 6.2), 0.14, sod_mat)

    # Staggered irregular distant vehicles down +X corridor (dark bodies + rectangular taillight/headlight bars;
    # replaces the overly regular dotted line of twin spheres!)
    amber_mat = bkit.make_simple_pbr(nm("bokeh_amber"), (1.0, 0.56, 0.08), rough=0.2, emit=(1.0, 0.54, 0.06), emit_strength=14.0)
    staggered_far_cars = [
        # (x, y_center, width, z_lamp, is_tail, has_amber) — kept cleanly in front of x=84 cross-street block!
        (54.5, 10.7, 1.42, 0.46, True,  True),
        (61.0,  6.4, 1.36, 0.44, False, False),
        (67.5,  8.6, 1.54, 0.56, True,  False),
        (73.5, 10.2, 1.38, 0.48, True,  True),
        (79.5,  7.0, 1.44, 0.46, False, False),
    ]
    for ci, (cx, cy, cw, cz, is_tail, has_amb) in enumerate(staggered_far_cars):
        hw = cw * 0.5
        # Dark vehicle silhouette body behind lamps so lights never read as floating dots
        fast_box(nm(f"fcar_b_{ci}"), col, cx, cx + 4.1, cy - hw - 0.12, cy + hw + 0.12, -0.25, cz + 0.72, dark_sh)
        lmat = tail_mat if is_tail else head_mat
        fast_box(nm(f"fcar_l1_{ci}"), col, cx - 0.08, cx + 0.04, cy - hw, cy - hw + 0.28, cz - 0.07, cz + 0.07, lmat)
        fast_box(nm(f"fcar_l2_{ci}"), col, cx - 0.08, cx + 0.04, cy + hw - 0.28, cy + hw, cz - 0.07, cz + 0.07, lmat)
        if has_amb:
            fast_box(nm(f"fcar_la_{ci}"), col, cx - 0.09, cx + 0.03, cy + hw - 0.12, cy + hw + 0.04, cz - 0.11, cz - 0.04, amber_mat)

    fast_sphere(nm("tsig_e_r"), col, (62.0, 12.6, 3.8), 0.18, tail_mat)
    fast_sphere(nm("tsig_e_g"), col, (84.0, 4.8, 3.8), 0.18, jade_tl)

    # =========================================================================
    # 3B. STAGGERED DARK NARROW HONG KONG TENEMENT SILHOUETTES (x=64..98, y=-2..20)
    #     Round 5 P0 Fix: replaces flat grey-brown planes & giant bright rectangles with
    #     6 staggered dark narrow tenements separated by alley gaps + tiny sparse windows
    #     + 8 narrow vertical muted distant neon sign slivers fading into soft mist!
    # =========================================================================
    xs_mat_a = make_cross_street_facade_mat("cross_st_a", seed_offset=2.4, warm_bias=1.05)
    xs_mat_b = make_cross_street_facade_mat("cross_st_b", seed_offset=9.7, warm_bias=0.95)
    xs_mat_c = make_cross_street_facade_mat("cross_st_c", seed_offset=17.3, warm_bias=1.00)
    xs_mats = (xs_mat_a, xs_mat_b, xs_mat_c)
    xs_ledge = bkit.make_simple_pbr(nm("cross_st_ledge"), (0.024, 0.025, 0.028), rough=0.68)

    # Muted desaturated ruby/amber/jade distant vertical neon sign slivers (strength 1.5..2.2!)
    sliv_r = bkit.make_simple_pbr(nm("far_sliv_r"), (0.10, 0.03, 0.03), rough=0.45, emit=(0.86, 0.24, 0.18), emit_strength=2.1)
    sliv_a = bkit.make_simple_pbr(nm("far_sliv_a"), (0.11, 0.07, 0.03), rough=0.45, emit=(0.90, 0.56, 0.24), emit_strength=1.9)
    sliv_j = bkit.make_simple_pbr(nm("far_sliv_j"), (0.03, 0.09, 0.05), rough=0.45, emit=(0.22, 0.70, 0.40), emit_strength=1.7)
    sliv_mats = (sliv_r, sliv_a, sliv_j)

    # 6 staggered dark narrow Hong Kong tenement silhouettes (width 3.8..5.2m, heights 16..33m, narrow vertical alley gaps!)
    tenements = [
        # (tag, x0, x1, y0, y1, h)
        ("ten_0", 65.5, 70.8, 14.4, 19.6, 21.5),   # left-side receding narrow tenement
        ("ten_1", 72.0, 77.2, -1.8,  2.8, 18.5),   # right-side receding narrow tenement
        ("ten_2", 82.0, 87.2, 13.8, 18.9, 28.5),   # far-left staggered tenement
        ("ten_3", 86.2, 91.6,  8.3, 12.6, 33.0),   # tall center-left narrow tenement (1.2m alley gap to ten_2!)
        ("ten_4", 90.0, 95.4,  3.1,  7.4, 24.5),   # staggered center-right tenement (0.9m alley gap to ten_3!)
        ("ten_5", 93.2, 98.2, -1.8,  2.2, 16.0),   # lower far-right tenement (0.9m alley gap to ten_4!)
    ]
    for ti, (tag, tx0, tx1, ty0, ty1, th) in enumerate(tenements):
        fast_box(nm(f"cross_{tag}"), col, tx0, tx1, ty0, ty1, -0.5, th, xs_mats[ti % 3])
        # Subtle dark concrete parapet, rooftop mechanical/water-tank box & narrow corner structural pilasters
        fast_box(nm(f"cross_{tag}_par"), col, tx0 - 0.14, tx1 + 0.14, ty0 - 0.10, ty1 + 0.10, th - 0.25, th + 0.65, xs_ledge)
        wt_y = 0.5 * (ty0 + ty1)
        fast_box(nm(f"cross_{tag}_wt"), col, tx0 + 0.8, tx0 + 2.8, wt_y - 0.9, wt_y + 0.9, th, th + 2.4, xs_ledge)
        for py in (ty0 + 0.18, ty1 - 0.18):
            fast_box(nm(f"cross_{tag}_pil_{py:.1f}"), col, tx0 - 0.22, tx0 + 0.04, py - 0.16, py + 0.16, 0.0, th, xs_ledge)
        # Subtle horizontal floor-slab shadow lines every 6m
        z_l = 4.0
        while z_l < th - 2.0:
            fast_box(nm(f"cross_{tag}_ld_{int(z_l)}"), col, tx0 - 0.14, tx0 + 0.04, ty0, ty1, z_l - 0.10, z_l + 0.10, xs_ledge)
            z_l += 6.0

    # 8 narrow vertical distant neon sign slivers (0.22m wide x 1.1..2.0m tall, muted low emission, varied heights 3.8..11.5m!)
    distant_slivers = [
        # (x_front, y_ctr, z0, h, mat_idx)
        (65.15, 14.9,  4.4, 1.55, 1),
        (71.65,  2.1,  4.0, 1.35, 0),
        (81.65, 15.2,  5.6, 1.85, 2),
        (85.85, 11.6,  4.2, 1.60, 0),
        (85.85,  9.3,  8.8, 1.95, 1),
        (89.65,  6.5,  5.2, 1.45, 2),
        (89.65,  4.1,  9.6, 1.75, 0),
        (92.85,  1.4,  6.4, 1.30, 1),
    ]
    for si, (sx, sy, sz0, sh, mi) in enumerate(distant_slivers):
        # Dark steel backing frame + narrow 0.22m vertical neon sliver facing -X
        fast_box(nm(f"cross_sliv_c_{si}"), col, sx, sx + 0.24, sy - 0.14, sy + 0.14, sz0 - 0.06, sz0 + sh + 0.06, dark_sh)
        fast_box(nm(f"cross_sliv_e_{si}"), col, sx - 0.03, sx + 0.02, sy - 0.11, sy + 0.11, sz0, sz0 + sh, sliv_mats[mi])

    for si, sy in enumerate((3.6, 9.0, 14.0)):
        fast_sphere(nm(f"cross_slamp_{si}"), col, (80.5, sy, 6.2), 0.16, sod_mat)

    # =========================================================================
    # 4. RAIN-VEILED ATMOSPHERIC DEPTH MIST CARDS (Round 9: pushed behind y=92m!)
    #    Leaves foreground alley & central sky slot (y < 90m) 100% crisp & open,
    #    while softening distant skyscrapers (y = 95..185m) into dark rainy HK night mist!
    # =========================================================================
    haze_near = make_humid_haze_mat("haze_near", color=(0.068, 0.060, 0.052), emit_str=0.30, alpha_peak=0.12)
    haze_mid  = make_humid_haze_mat("haze_mid",  color=(0.080, 0.070, 0.060), emit_str=0.36, alpha_peak=0.16)
    haze_far  = make_humid_haze_mat("haze_far",  color=(0.092, 0.080, 0.068), emit_str=0.40, alpha_peak=0.20)

    add_haze_card("haze_y_0", col, (-130.0,  92.0), (130.0,  92.0), 14.0, 185.0, haze_near)
    add_haze_card("haze_y_1", col, (-150.0, 126.0), (150.0, 126.0), 14.0, 220.0, haze_mid)
    add_haze_card("haze_y_2", col, (-165.0, 160.0), (165.0, 160.0), 10.0, 245.0, haze_far)
    add_haze_card("haze_y_3", col, (-180.0, 192.0), (180.0, 192.0),  0.0, 265.0, haze_far)

    # Soft, low-alpha (0.16..0.22) warm-sodium-to-smoky-umber corridor mist planes down +X (x=60, 77, 84)
    cor_mist_1 = make_corridor_mist_mat("cor_mist_1", low_col=(0.26, 0.17, 0.095), high_col=(0.082, 0.068, 0.056), emit_str=0.65, alpha_peak=0.17)
    cor_mist_2 = make_corridor_mist_mat("cor_mist_2", low_col=(0.28, 0.18, 0.105), high_col=(0.090, 0.075, 0.062), emit_str=0.72, alpha_peak=0.21)
    m1 = add_haze_card("cor_mist_x59", col, (60.0, -2.0), (60.0, 22.0), -0.5, 28.0, cor_mist_1)
    m1.visible_glossy = False
    m2 = add_haze_card("cor_mist_x77", col, (77.5, -2.0), (77.5, 22.0), -0.5, 29.0, cor_mist_2)
    m2.visible_glossy = False
    m3 = add_haze_card("cor_mist_x83", col, (84.2, -2.0), (84.2, 22.0), -0.5, 30.0, cor_mist_1)
    m3.visible_glossy = False

    # Upper humid corridor rain mist down +X and -X
    haze_cor = make_humid_haze_mat("haze_cor", color=(0.14, 0.10, 0.065), emit_str=0.55, alpha_peak=0.22)
    add_haze_card("haze_e_1", col, ( 58.0, -35.0), ( 58.0,  55.0), 18.0, 130.0, haze_cor)
    add_haze_card("haze_e_2", col, ( 92.0, -45.0), ( 92.0,  65.0), 18.0, 165.0, haze_mid)
    add_haze_card("haze_w_1", col, (-62.0, -35.0), (-62.0,  55.0), -1.0, 130.0, haze_near)

    # Round 10 Technical Architecture Batching: collapse ~983 static tower/prop meshes -> < 90 objects!
    merged_s, created_s, pruned_s = bkit.batch_static_meshes(col, f"{PREFIX}_batch", max_objs_per_batch=500)
    print(f"SKYLINE BATCHED: merged={merged_s}, created={created_s}, pruned={pruned_s}, remaining={len(col.all_objects)}", flush=True)

    bkit.publish(PREFIX, col)


if __name__ == "__main__":
    main()
