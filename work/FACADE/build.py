"""Build authentic weathered Hong Kong Tong Lau building exterior (408), stoop, mailboxes, PVC pipes,
rusted AC cages (花籠), and cantilevered HK neon signs -> publish/FACADE.blend.
Collection: FACADE. All datablocks prefixed FACADE_.
"""
import bpy, bmesh, os, sys, math, glob, json, subprocess
from mathutils import Vector, Euler, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, ground, bkit

TEX_DIR = os.path.join(ROOT, "assets", "tex")


def ensure_textures():
    needed = [
        "hk_facade_tile_diff.png", "hk_facade_tile_rough.png", "hk_facade_tile_bump.png",
        "hk_sign_mingwah_diff.png", "hk_sign_mingwah_emit.png",
        "hk_sign_cafe_diff.png", "hk_sign_cafe_emit.png",
        "hk_sign_watches_diff.png", "hk_sign_watches_emit.png",
        "facade_win_warm_0.png", "facade_win_warm_1.png", "facade_win_warm_2.png",
        "facade_flyer.png", "facade_notice_2.png",
    ]
    if not all(os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_tex.py")
        subprocess.run(["python3", script], check=True)


def make_weathered_iron_mat(name):
    """Chipped wet black wrought-iron stoop handrail material with subtle rust wear & hand-worn metallic grip."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    # Fine & medium 3D wear noise
    n_chip = nt.nodes.new("ShaderNodeTexNoise")
    n_chip.inputs["Scale"].default_value = 14.0
    n_chip.inputs["Detail"].default_value = 8.0
    n_chip.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, n_chip.inputs["Vector"])

    n_rust = nt.nodes.new("ShaderNodeTexNoise")
    n_rust.inputs["Scale"].default_value = 6.5
    n_rust.inputs["Detail"].default_value = 7.0
    n_rust.inputs["Roughness"].default_value = 0.62
    nt.links.new(pos, n_rust.inputs["Vector"])

    # Rust stronger near damp post bases (z < 0.25) and scattered paint chips
    z_low = nt.nodes.new("ShaderNodeMapRange")
    z_low.inputs["From Min"].default_value = -0.36
    z_low.inputs["From Max"].default_value = 0.45
    z_low.inputs["To Min"].default_value = 0.22
    z_low.inputs["To Max"].default_value = 0.0
    z_low.clamp = True
    nt.links.new(sep.outputs["Z"], z_low.inputs["Value"])

    rust_sum = nt.nodes.new("ShaderNodeMath"); rust_sum.operation = "ADD"
    nt.links.new(n_rust.outputs["Fac"], rust_sum.inputs[0])
    nt.links.new(z_low.outputs["Result"], rust_sum.inputs[1])

    rust_mask = nt.nodes.new("ShaderNodeMapRange")
    rust_mask.inputs["From Min"].default_value = 0.64
    rust_mask.inputs["From Max"].default_value = 0.74
    rust_mask.inputs["To Min"].default_value = 0.0
    rust_mask.inputs["To Max"].default_value = 1.0
    rust_mask.clamp = True
    nt.links.new(rust_sum.outputs["Value"], rust_mask.inputs["Value"])

    # Subtle bare-metal & chipped paint patches along worn rail edges & lower posts
    bare_mask = nt.nodes.new("ShaderNodeMapRange")
    bare_mask.inputs["From Min"].default_value = 0.62
    bare_mask.inputs["From Max"].default_value = 0.72
    bare_mask.inputs["To Min"].default_value = 0.0
    bare_mask.inputs["To Max"].default_value = 0.72
    bare_mask.clamp = True
    nt.links.new(n_chip.outputs["Fac"], bare_mask.inputs["Value"])

    # Paint black -> dark oxidized rust -> chipped bare steel wear
    mix_br = nt.nodes.new("ShaderNodeMix"); mix_br.data_type = "RGBA"
    mix_br.inputs[6].default_value = (0.018, 0.020, 0.022, 1.0)
    mix_br.inputs[7].default_value = (0.14, 0.052, 0.020, 1.0)
    nt.links.new(rust_mask.outputs["Result"], mix_br.inputs["Factor"])

    mix_col = nt.nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"
    mix_col.inputs[7].default_value = (0.18, 0.185, 0.195, 1.0)
    nt.links.new(bare_mask.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(mix_br.outputs[2], mix_col.inputs[6])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Metallic drops in rust patches, high on painted/bare wrought iron
    mix_m = nt.nodes.new("ShaderNodeMix"); mix_m.data_type = "FLOAT"
    mix_m.inputs[2].default_value = 0.84
    mix_m.inputs[3].default_value = 0.22
    nt.links.new(rust_mask.outputs["Result"], mix_m.inputs["Factor"])
    nt.links.new(mix_m.outputs[0], bsdf.inputs["Metallic"])

    # Roughness: glossy wet paint 0.26 vs rough flaky rust 0.74
    mix_r = nt.nodes.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = 0.26
    mix_r.inputs[3].default_value = 0.74
    nt.links.new(rust_mask.outputs["Result"], mix_r.inputs["Factor"])
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.34
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(n_chip.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_peeling_cast_iron_pipe_mat(name):
    """Peeling weathered off-white/grey-and-rust cast-iron exterior drainpipe material (signature Gold 06 anchor!).
    Rain-stained off-white/grey paint flaking vertically to expose dark corroded orange-brown/umber cast-iron rust!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]

    # Vertically stretched rust streaks & flaking paint sheets along cast-iron stack
    mp_v = nt.nodes.new("ShaderNodeMapping")
    mp_v.inputs["Scale"].default_value = (6.5, 6.5, 1.45)
    nt.links.new(pos, mp_v.inputs["Vector"])
    n_flake = nt.nodes.new("ShaderNodeTexNoise")
    n_flake.inputs["Scale"].default_value = 2.6
    n_flake.inputs["Detail"].default_value = 11.0
    n_flake.inputs["Roughness"].default_value = 0.76
    nt.links.new(mp_v.outputs["Vector"], n_flake.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 24.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.70
    nt.links.new(pos, n_fine.inputs["Vector"])

    # Combine flake & fine rust pitting -> ~44% rusted iron, ~56% peeling dirty off-white/grey paint!
    f_comb = nt.nodes.new("ShaderNodeMath"); f_comb.operation = "MULTIPLY_ADD"
    f_comb.inputs[1].default_value = 0.72
    nt.links.new(n_flake.outputs["Fac"], f_comb.inputs[0])
    f_fine = nt.nodes.new("ShaderNodeMath"); f_fine.operation = "MULTIPLY"; f_fine.inputs[1].default_value = 0.28
    nt.links.new(n_fine.outputs["Fac"], f_fine.inputs[0])
    nt.links.new(f_fine.outputs["Value"], f_comb.inputs[2])

    rust_mask = nt.nodes.new("ShaderNodeMapRange")
    rust_mask.inputs["From Min"].default_value = 0.46
    rust_mask.inputs["From Max"].default_value = 0.56
    rust_mask.inputs["To Min"].default_value = 0.0
    rust_mask.inputs["To Max"].default_value = 1.0
    rust_mask.clamp = True
    nt.links.new(f_comb.outputs["Value"], rust_mask.inputs["Value"])

    # Peeling weathered grime-streaked off-white/grey paint (darker damp patina, NEVER clean bright white!)
    paint_col = nt.nodes.new("ShaderNodeMix"); paint_col.data_type = "RGBA"
    paint_col.inputs[6].default_value = (0.145, 0.142, 0.122, 1.0)
    paint_col.inputs[7].default_value = (0.265, 0.252, 0.218, 1.0)
    nt.links.new(n_fine.outputs["Fac"], paint_col.inputs["Factor"])

    # Dark corroded rust-umber / iron-oxide patches
    rust_col = nt.nodes.new("ShaderNodeMix"); rust_col.data_type = "RGBA"
    rust_col.inputs[6].default_value = (0.038, 0.015, 0.008, 1.0)
    rust_col.inputs[7].default_value = (0.135, 0.048, 0.018, 1.0)
    nt.links.new(n_fine.outputs["Fac"], rust_col.inputs["Factor"])

    mix_pr = nt.nodes.new("ShaderNodeMix"); mix_pr.data_type = "RGBA"
    nt.links.new(rust_mask.outputs["Result"], mix_pr.inputs["Factor"])
    nt.links.new(paint_col.outputs[2], mix_pr.inputs[6])
    nt.links.new(rust_col.outputs[2], mix_pr.inputs[7])

    # Procedural vertical grime darkening (shader_ao=0!)
    grime_p = nt.nodes.new("ShaderNodeMapRange")
    grime_p.inputs["From Min"].default_value = 0.20
    grime_p.inputs["From Max"].default_value = 0.80
    grime_p.inputs["To Min"].default_value = 0.55
    grime_p.inputs["To Max"].default_value = 1.00
    grime_p.clamp = True
    nt.links.new(n_flake.outputs["Fac"], grime_p.inputs["Value"])
    mix_ao = nt.nodes.new("ShaderNodeMix"); mix_ao.data_type = "RGBA"; mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(mix_pr.outputs[2], mix_ao.inputs[6])
    nt.links.new(grime_p.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    mix_m = nt.nodes.new("ShaderNodeMix"); mix_m.data_type = "FLOAT"
    mix_m.inputs[2].default_value = 0.12  # matte peeling paint
    mix_m.inputs[3].default_value = 0.45  # corroded cast iron
    nt.links.new(rust_mask.outputs["Result"], mix_m.inputs["Factor"])
    nt.links.new(mix_m.outputs[0], bsdf.inputs["Metallic"])

    mix_r = nt.nodes.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = 0.42
    mix_r.inputs[3].default_value = 0.80
    nt.links.new(rust_mask.outputs["Result"], mix_r.inputs["Factor"])
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.34
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    # Bold flaking paint-edge bump + cast-iron corrosion grit
    h_b = nt.nodes.new("ShaderNodeMath"); h_b.operation = "MULTIPLY_ADD"
    h_b.inputs[1].default_value = -0.65  # rust sits recessed beneath peeling paint flakes!
    nt.links.new(rust_mask.outputs["Result"], h_b.inputs[0])
    m_bf = nt.nodes.new("ShaderNodeMath"); m_bf.operation = "MULTIPLY"; m_bf.inputs[1].default_value = 0.35
    nt.links.new(n_fine.outputs["Fac"], m_bf.inputs[0])
    nt.links.new(m_bf.outputs["Value"], h_b.inputs[2])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.72
    bmp.inputs["Distance"].default_value = 0.005
    nt.links.new(h_b.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_weathered_mbox_mat(name):
    """Weathered brushed HK apartment mailbox stainless/aluminum with rain streaks & oxidized patina."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]

    # Horizontally stretched brushed grain + vertical water streaks
    mp_br = nt.nodes.new("ShaderNodeMapping")
    mp_br.inputs["Scale"].default_value = (4.0, 24.0, 65.0)
    nt.links.new(pos, mp_br.inputs["Vector"])
    n_br = nt.nodes.new("ShaderNodeTexNoise")
    n_br.inputs["Scale"].default_value = 3.5
    n_br.inputs["Detail"].default_value = 6.0
    nt.links.new(mp_br.outputs["Vector"], n_br.inputs["Vector"])

    mp_st = nt.nodes.new("ShaderNodeMapping")
    mp_st.inputs["Scale"].default_value = (18.0, 18.0, 2.2)
    nt.links.new(pos, mp_st.inputs["Vector"])
    n_st = nt.nodes.new("ShaderNodeTexNoise")
    n_st.inputs["Scale"].default_value = 2.4
    n_st.inputs["Detail"].default_value = 7.0
    n_st.inputs["Roughness"].default_value = 0.60
    nt.links.new(mp_st.outputs["Vector"], n_st.inputs["Vector"])

    grime = nt.nodes.new("ShaderNodeMapRange")
    grime.inputs["From Min"].default_value = 0.44
    grime.inputs["From Max"].default_value = 0.78
    grime.inputs["To Min"].default_value = 0.0
    grime.inputs["To Max"].default_value = 0.68
    grime.clamp = True
    nt.links.new(n_st.outputs["Fac"], grime.inputs["Value"])

    # Weathered rusty dark gunmetal-grey HK apartment mailbox metal with vertical rainwater rust grime
    mix_col = nt.nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.145, 0.142, 0.132, 1.0)
    mix_col.inputs[7].default_value = (0.095, 0.042, 0.018, 1.0)  # oxidized damp rust-brown streaks!
    nt.links.new(grime.outputs["Result"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.72
    mix_r = nt.nodes.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = 0.36
    mix_r.inputs[3].default_value = 0.76
    nt.links.new(grime.outputs["Result"], mix_r.inputs["Factor"])
    nt.links.new(mix_r.outputs[0], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.30
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(n_br.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_hk_tile_facade_mat(name):
    """Weathered celadon-green & faded cream 50mm HK mosaic tile facade with:
    - 50mm tile scale (1.80m tileable 2048px PBR maps) with thin subtle warm-grey grout (NO black grid!)
    - Heavy damp darkened lower wall splash zone (z = -0.36..+0.65m) with wet sheen
    - Localized organic missing-tile mortar & exposed red-brick patches near stoop base & pipe penetrations
    - Targeted dark vertical water-runoff streaks originating directly beneath window sills, AC drip trays & steel trusses!
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_tile = nt.nodes.new("ShaderNodeMapping")
    # 0.90m per UV repeat -> 45 tiles of exact 20mm x 20mm (2cm x 2cm) crisp seafoam ceramic mosaic!
    mp_tile.inputs["Scale"].default_value = (1.0 / 0.90, 1.0 / 0.90, 1.0)
    nt.links.new(tc.outputs["UV"], mp_tile.inputs["Vector"])

    t_diff = nt.nodes.new("ShaderNodeTexImage")
    t_diff.image = bkit._load_img(os.path.join(TEX_DIR, "hk_facade_tile_diff.png"), "sRGB")
    t_rough = nt.nodes.new("ShaderNodeTexImage")
    t_rough.image = bkit._load_img(os.path.join(TEX_DIR, "hk_facade_tile_rough.png"), "Non-Color")
    t_bump = nt.nodes.new("ShaderNodeTexImage")
    t_bump.image = bkit._load_img(os.path.join(TEX_DIR, "hk_facade_tile_bump.png"), "Non-Color")
    for t in (t_diff, t_rough, t_bump):
        nt.links.new(mp_tile.outputs["Vector"], t.inputs["Vector"])

    # Round 12: Pruned 6 dead unlinked brick_wall_005 / chipped_concrete 2K texture samplers (0 wasted VRAM/metadata!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    # --- 1. ORGANIC MULTI-OCTAVE JAGGED TILE SPALLING + CRUMBLY LIME-MORTAR TRANSITION + DEEP BRICK POCKETS ---
    # 50mm tile-grid quantized pop-off jitter so missing tiles break irregularly along real grout steps!
    sc_tile = nt.nodes.new("ShaderNodeVectorMath"); sc_tile.operation = "SCALE"
    sc_tile.inputs["Scale"].default_value = 20.0  # 1 / 0.050m = 50mm HK mosaic tile grid!
    nt.links.new(pos, sc_tile.inputs[0])
    fl_tile = nt.nodes.new("ShaderNodeVectorMath"); fl_tile.operation = "FLOOR"
    nt.links.new(sc_tile.outputs["Vector"], fl_tile.inputs[0])
    wn_tile = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn_tile.noise_dimensions = "3D"
    nt.links.new(fl_tile.outputs["Vector"], wn_tile.inputs["Vector"])
    tile_step = nt.nodes.new("ShaderNodeMapRange")
    tile_step.inputs["To Min"].default_value = -0.075
    tile_step.inputs["To Max"].default_value = +0.075
    nt.links.new(wn_tile.outputs["Value"], tile_step.inputs["Value"])

    # Multi-octave jagged fracture erosion (coarse asymmetric + fine jagged rock-edge break)
    mp_asym = nt.nodes.new("ShaderNodeMapping")
    mp_asym.inputs["Scale"].default_value = (1.15, 1.0, 2.35)
    nt.links.new(pos, mp_asym.inputs["Vector"])
    n_coarse = nt.nodes.new("ShaderNodeTexNoise")
    n_coarse.inputs["Scale"].default_value = 1.9
    n_coarse.inputs["Detail"].default_value = 9.0
    n_coarse.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp_asym.outputs["Vector"], n_coarse.inputs["Vector"])

    n_spall = nt.nodes.new("ShaderNodeTexNoise")
    n_spall.inputs["Scale"].default_value = 5.8
    n_spall.inputs["Detail"].default_value = 12.0
    n_spall.inputs["Roughness"].default_value = 0.78
    nt.links.new(pos, n_spall.inputs["Vector"])

    spall_mix0 = nt.nodes.new("ShaderNodeMath"); spall_mix0.operation = "ADD"
    nt.links.new(n_coarse.outputs["Fac"], spall_mix0.inputs[0])
    nt.links.new(n_spall.outputs["Fac"], spall_mix0.inputs[1])

    spall_jitter = nt.nodes.new("ShaderNodeMapRange")
    spall_jitter.inputs["From Min"].default_value = 0.42
    spall_jitter.inputs["From Max"].default_value = 1.58
    spall_jitter.inputs["To Min"].default_value = -0.34
    spall_jitter.inputs["To Max"].default_value = +0.34
    nt.links.new(spall_mix0.outputs["Value"], spall_jitter.inputs["Value"])

    spall_tot_j = nt.nodes.new("ShaderNodeMath"); spall_tot_j.operation = "ADD"
    nt.links.new(spall_jitter.outputs["Result"], spall_tot_j.inputs[0])
    nt.links.new(tile_step.outputs["Result"], spall_tot_j.inputs[1])

    # Asymmetric elliptical pockets for dramatic 3D recessed exposed red-brick spalling patches (matching Ref 06!)
    patch_specs = [
        (-1.82, 0.24, 0.44, 0.34, +0.09),  # LARGE signature jagged patch directly beneath WIN_LIVING (Shot 06 bottom-right!)
        (-1.08, 1.15, 0.22, 0.24, +0.04),  # medium spall patch between WIN_LIVING and right cast-iron pipe
        (+0.76, 1.08, 0.24, 0.16, +0.05),  # crisp jagged spall patch directly beneath '408' on left pier!
        (+1.26, 0.16, 0.28, 0.24, +0.05),  # damp base spall beside left stoop/drainpipe
        (-1.85, 2.18, 0.28, 0.16, -0.05),  # plaster pop under living AC condenser
    ]
    min_sdf = None
    for px, pz, rx, rz, dbias in patch_specs:
        # Elliptical normalized distance * harmonic mean radius -> asymmetric non-circular pockets!
        dx = nt.nodes.new("ShaderNodeMath"); dx.operation = "SUBTRACT"
        dx.inputs[1].default_value = px
        nt.links.new(sep.outputs["X"], dx.inputs[0])
        dxn = nt.nodes.new("ShaderNodeMath"); dxn.operation = "DIVIDE"
        dxn.inputs[1].default_value = rx
        nt.links.new(dx.outputs["Value"], dxn.inputs[0])

        dz = nt.nodes.new("ShaderNodeMath"); dz.operation = "SUBTRACT"
        dz.inputs[1].default_value = pz
        nt.links.new(sep.outputs["Z"], dz.inputs[0])
        dzn = nt.nodes.new("ShaderNodeMath"); dzn.operation = "DIVIDE"
        dzn.inputs[1].default_value = rz
        nt.links.new(dz.outputs["Value"], dzn.inputs[0])

        cvec = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(dxn.outputs["Value"], cvec.inputs["X"])
        nt.links.new(dzn.outputs["Value"], cvec.inputs["Z"])
        vlen = nt.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"
        nt.links.new(cvec.outputs["Vector"], vlen.inputs[0])

        # Convert normalized ellipse radius to meters (~0.32m reference scale) minus 1.0
        sub1 = nt.nodes.new("ShaderNodeMath"); sub1.operation = "SUBTRACT"
        sub1.inputs[1].default_value = 1.0
        nt.links.new(vlen.outputs["Value"], sub1.inputs[0])
        mul_s = nt.nodes.new("ShaderNodeMath"); mul_s.operation = "MULTIPLY_ADD"
        mul_s.inputs[1].default_value = 0.5 * (rx + rz)
        mul_s.inputs[2].default_value = -dbias
        nt.links.new(sub1.outputs["Value"], mul_s.inputs[0])

        if min_sdf is None:
            min_sdf = mul_s.outputs["Value"]
        else:
            mn = nt.nodes.new("ShaderNodeMath"); mn.operation = "MINIMUM"
            nt.links.new(min_sdf, mn.inputs[0])
            nt.links.new(mul_s.outputs["Value"], mn.inputs[1])
            min_sdf = mn.outputs["Value"]

    # Perturb elliptical SDF with multi-octave jagged fracture + 50mm tile-step break
    sdf_noisy = nt.nodes.new("ShaderNodeMath"); sdf_noisy.operation = "ADD"
    nt.links.new(min_sdf, sdf_noisy.inputs[0])
    nt.links.new(spall_tot_j.outputs["Value"], sdf_noisy.inputs[1])

    # WIDE crumbly grey lime-mortar transitional border ring (sdf < +0.03) + soft powdery edge feather!
    mortar_mask = nt.nodes.new("ShaderNodeMapRange")
    mortar_mask.inputs["From Min"].default_value = 0.045
    mortar_mask.inputs["From Max"].default_value = -0.025
    mortar_mask.inputs["To Min"].default_value = 0.0
    mortar_mask.inputs["To Max"].default_value = 1.0
    mortar_mask.clamp = True
    nt.links.new(sdf_noisy.outputs["Value"], mortar_mask.inputs["Value"])

    # Round 11: Muted weathered PALE CELADON / SAGE GREY-GREEN 2cm x 2cm ceramic mosaic tiles (Gold 06 match!)
    # Desaturate & lift away from dark mossy forest-emerald; preserve crisp dark wet grout contrast via t_bump!
    hsv_t = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_t.inputs["Hue"].default_value = 0.486
    hsv_t.inputs["Saturation"].default_value = 0.44
    hsv_t.inputs["Value"].default_value = 1.54
    nt.links.new(t_diff.outputs["Color"], hsv_t.inputs["Color"])

    mul_t = nt.nodes.new("ShaderNodeMix"); mul_t.data_type = "RGBA"; mul_t.blend_type = "MULTIPLY"
    mul_t.inputs["Factor"].default_value = 1.0
    mul_t.inputs[7].default_value = (1.08, 1.04, 0.90, 1.0)
    nt.links.new(hsv_t.outputs["Color"], mul_t.inputs[6])

    # Crisp dark wet grout recess contrast driven directly from t_bump (grout < 0.34 darkens cleanly!)
    grout_m = nt.nodes.new("ShaderNodeMapRange")
    grout_m.inputs["From Min"].default_value = 0.18
    grout_m.inputs["From Max"].default_value = 0.42
    grout_m.inputs["To Min"].default_value = 0.58
    grout_m.inputs["To Max"].default_value = 0.0
    grout_m.clamp = True
    nt.links.new(t_bump.outputs["Color"], grout_m.inputs["Value"])

    mix_grout_c = nt.nodes.new("ShaderNodeMix"); mix_grout_c.data_type = "RGBA"
    mix_grout_c.inputs[7].default_value = (0.018, 0.020, 0.016, 1.0)
    nt.links.new(grout_m.outputs["Result"], mix_grout_c.inputs["Factor"])
    nt.links.new(mul_t.outputs[2], mix_grout_c.inputs[6])

    # Smooth damp stain halo & crumbling lime-plaster dust ring extending ~14cm around the 4 spall openings!
    spall_halo_m = nt.nodes.new("ShaderNodeMapRange")
    spall_halo_m.inputs["From Min"].default_value = 0.20
    spall_halo_m.inputs["From Max"].default_value = -0.02
    spall_halo_m.inputs["To Min"].default_value = 0.0
    spall_halo_m.inputs["To Max"].default_value = 0.36
    spall_halo_m.clamp = True
    nt.links.new(sdf_noisy.outputs["Value"], spall_halo_m.inputs["Value"])

    spall_dust_m = nt.nodes.new("ShaderNodeMapRange")
    spall_dust_m.inputs["From Min"].default_value = 0.09
    spall_dust_m.inputs["From Max"].default_value = -0.04
    spall_dust_m.inputs["To Min"].default_value = 0.0
    spall_dust_m.inputs["To Max"].default_value = 0.38
    spall_dust_m.clamp = True
    nt.links.new(sdf_noisy.outputs["Value"], spall_dust_m.inputs["Value"])

    mix_shalo = nt.nodes.new("ShaderNodeMix"); mix_shalo.data_type = "RGBA"
    mix_shalo.inputs[7].default_value = (0.042, 0.044, 0.036, 1.0)  # subtle damp moisture ring around chipped brick patch
    nt.links.new(spall_halo_m.outputs["Result"], mix_shalo.inputs["Factor"])
    nt.links.new(mix_grout_c.outputs[2], mix_shalo.inputs[6])

    mix_tmb = nt.nodes.new("ShaderNodeMix"); mix_tmb.data_type = "RGBA"
    mix_tmb.inputs[7].default_value = (0.19, 0.185, 0.165, 1.0)    # crumbling pale lime plaster dust feathering into tiles
    nt.links.new(spall_dust_m.outputs["Result"], mix_tmb.inputs["Factor"])
    nt.links.new(mix_shalo.outputs[2], mix_tmb.inputs[6])

    # --- 2. IRREGULAR NON-BANDED RISING-DAMP SPLASH ZONE (Round 5 P1 Fix) ---
    # Strongly modulate rising-damp ceiling z_max between 0.25m and 1.35m via low-frequency world-X noise,
    # completely absent across ~45% of the base width and clustering organically near downspouts & window sills!
    comb_x = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb_x.inputs["X"])
    comb_x.inputs["Y"].default_value = 3.7
    comb_x.inputs["Z"].default_value = 1.9

    n_zmax = nt.nodes.new("ShaderNodeTexNoise")
    n_zmax.inputs["Scale"].default_value = 0.46  # low-frequency world-X modulation
    n_zmax.inputs["Detail"].default_value = 4.0
    n_zmax.inputs["Roughness"].default_value = 0.58
    nt.links.new(comb_x.outputs["Vector"], n_zmax.inputs["Vector"])

    # Vary z_max unevenly between 0.25m and 1.35m along world-X
    z_max_var = nt.nodes.new("ShaderNodeMapRange")
    z_max_var.inputs["From Min"].default_value = 0.28
    z_max_var.inputs["From Max"].default_value = 0.76
    z_max_var.inputs["To Min"].default_value = 0.25
    z_max_var.inputs["To Max"].default_value = 1.35
    z_max_var.clamp = True
    nt.links.new(n_zmax.outputs["Fac"], z_max_var.inputs["Value"])

    # Fine 3D ragged edge breakup
    n_tide = nt.nodes.new("ShaderNodeTexNoise")
    n_tide.inputs["Scale"].default_value = 2.2
    n_tide.inputs["Detail"].default_value = 7.0
    n_tide.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, n_tide.inputs["Vector"])
    tide_off = nt.nodes.new("ShaderNodeMapRange")
    tide_off.inputs["To Min"].default_value = -0.22
    tide_off.inputs["To Max"].default_value = +0.22
    nt.links.new(n_tide.outputs["Fac"], tide_off.inputs["Value"])

    # Normalized height relative to varying z_max: (Z + jitter + 0.36) / (z_max + 0.36)
    z_jit = nt.nodes.new("ShaderNodeMath"); z_jit.operation = "ADD"
    nt.links.new(sep.outputs["Z"], z_jit.inputs[0])
    nt.links.new(tide_off.outputs["Result"], z_jit.inputs[1])
    z_num = nt.nodes.new("ShaderNodeMath"); z_num.operation = "ADD"; z_num.inputs[1].default_value = 0.36
    nt.links.new(z_jit.outputs["Value"], z_num.inputs[0])
    z_den = nt.nodes.new("ShaderNodeMath"); z_den.operation = "ADD"; z_den.inputs[1].default_value = 0.36
    nt.links.new(z_max_var.outputs["Result"], z_den.inputs[0])
    z_ratio = nt.nodes.new("ShaderNodeMath"); z_ratio.operation = "DIVIDE"
    nt.links.new(z_num.outputs["Value"], z_ratio.inputs[0])
    nt.links.new(z_den.outputs["Value"], z_ratio.inputs[1])

    splash_raw = nt.nodes.new("ShaderNodeMapRange")
    splash_raw.inputs["From Min"].default_value = 0.0
    splash_raw.inputs["From Max"].default_value = 1.0
    splash_raw.inputs["To Min"].default_value = 0.86
    splash_raw.inputs["To Max"].default_value = 0.0
    splash_raw.clamp = True
    nt.links.new(z_ratio.outputs["Value"], splash_raw.inputs["Value"])

    # Subtle damp splash strictly along bottom 0.26m wall base (z = -0.36..+0.26m — keeps upper tiles pale celadon!)
    base_moss_z = nt.nodes.new("ShaderNodeMapRange")
    base_moss_z.inputs["From Min"].default_value = -0.36
    base_moss_z.inputs["From Max"].default_value = 0.26
    base_moss_z.inputs["To Min"].default_value = 0.85
    base_moss_z.inputs["To Max"].default_value = 0.0
    base_moss_z.clamp = True
    nt.links.new(z_jit.outputs["Value"], base_moss_z.inputs["Value"])

    # World-X presence gate: completely absent (~0) across ~45% of base width, strongest near downspouts & sills!
    n_xpres = nt.nodes.new("ShaderNodeTexNoise")
    n_xpres.inputs["Scale"].default_value = 0.62
    n_xpres.inputs["Detail"].default_value = 3.0
    nt.links.new(comb_x.outputs["Vector"], n_xpres.inputs["Vector"])
    x_pres_gate = nt.nodes.new("ShaderNodeMapRange")
    x_pres_gate.inputs["From Min"].default_value = 0.44
    x_pres_gate.inputs["From Max"].default_value = 0.62
    x_pres_gate.inputs["To Min"].default_value = 0.0
    x_pres_gate.inputs["To Max"].default_value = 1.0
    x_pres_gate.clamp = True
    nt.links.new(n_xpres.outputs["Fac"], x_pres_gate.inputs["Value"])

    # Boost organic damp presence near corner downspouts (x=+0.86, x=-3.26) & below sills (x=-2.25, +2.85)
    def _x_cluster(cx_c, rad_c):
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = cx_c
        nt.links.new(sep.outputs["X"], d.inputs[0])
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ABSOLUTE"
        nt.links.new(d.outputs["Value"], ad.inputs[0])
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["From Min"].default_value = 0.0
        rm.inputs["From Max"].default_value = rad_c
        rm.inputs["To Min"].default_value = 1.0
        rm.inputs["To Max"].default_value = 0.0
        rm.clamp = True
        nt.links.new(ad.outputs["Value"], rm.inputs["Value"])
        return rm.outputs["Result"]

    cl_env = x_pres_gate.outputs["Result"]
    for cx_c, rad_c in ((+0.86, 0.55), (-3.26, 0.62), (-2.25, 0.72), (+2.65, 0.70)):
        mx_c = nt.nodes.new("ShaderNodeMath"); mx_c.operation = "MAXIMUM"; mx_c.use_clamp = True
        nt.links.new(cl_env, mx_c.inputs[0])
        nt.links.new(_x_cluster(cx_c, rad_c), mx_c.inputs[1])
        cl_env = mx_c.outputs["Value"]

    splash_z_mul = nt.nodes.new("ShaderNodeMath"); splash_z_mul.operation = "MULTIPLY"; splash_z_mul.use_clamp = True
    nt.links.new(splash_raw.outputs["Result"], splash_z_mul.inputs[0])
    nt.links.new(cl_env, splash_z_mul.inputs[1])
    splash_z = nt.nodes.new("ShaderNodeMath"); splash_z.operation = "MAXIMUM"; splash_z.use_clamp = True
    nt.links.new(splash_z_mul.outputs["Value"], splash_z.inputs[0])
    nt.links.new(base_moss_z.outputs["Result"], splash_z.inputs[1])

    # --- 3. PRONOUNCED VERTICAL DARK RAINWATER, MOSS & RUST RUNOFF STREAKS STRICTLY UNDER HARDWARE ---
    mp_str = nt.nodes.new("ShaderNodeMapping")
    mp_str.inputs["Scale"].default_value = (5.4, 5.4, 0.17)  # pronounced crisp vertical rainwater/moss runoff trails!
    nt.links.new(pos, mp_str.inputs["Vector"])
    n_str = nt.nodes.new("ShaderNodeTexNoise")
    n_str.inputs["Scale"].default_value = 1.75
    n_str.inputs["Detail"].default_value = 10.0
    n_str.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_str.outputs["Vector"], n_str.inputs["Vector"])

    drip_pattern = nt.nodes.new("ShaderNodeMapRange")
    drip_pattern.inputs["From Min"].default_value = 0.34
    drip_pattern.inputs["From Max"].default_value = 0.66
    drip_pattern.inputs["To Min"].default_value = 0.0
    drip_pattern.inputs["To Max"].default_value = 1.0
    drip_pattern.clamp = True
    nt.links.new(n_str.outputs["Fac"], drip_pattern.inputs["Value"])

    def make_drip_zone(x_lo, x_hi, z_top, z_len, strength):
        xl = nt.nodes.new("ShaderNodeMapRange")
        xl.inputs["From Min"].default_value = x_lo - 0.10
        xl.inputs["From Max"].default_value = x_lo + 0.04
        xl.clamp = True
        nt.links.new(sep.outputs["X"], xl.inputs["Value"])
        xh = nt.nodes.new("ShaderNodeMapRange")
        xh.inputs["From Min"].default_value = x_hi + 0.10
        xh.inputs["From Max"].default_value = x_hi - 0.04
        xh.clamp = True
        nt.links.new(sep.outputs["X"], xh.inputs["Value"])
        xm = nt.nodes.new("ShaderNodeMath"); xm.operation = "MULTIPLY"
        nt.links.new(xl.outputs["Result"], xm.inputs[0])
        nt.links.new(xh.outputs["Result"], xm.inputs[1])
        zt_cut = nt.nodes.new("ShaderNodeMapRange")
        zt_cut.inputs["From Min"].default_value = z_top + 0.03
        zt_cut.inputs["From Max"].default_value = z_top - 0.02
        zt_cut.clamp = True
        nt.links.new(sep.outputs["Z"], zt_cut.inputs["Value"])
        zb_fade = nt.nodes.new("ShaderNodeMapRange")
        zb_fade.inputs["From Min"].default_value = z_top - z_len
        zb_fade.inputs["From Max"].default_value = z_top
        zb_fade.inputs["To Min"].default_value = 0.0
        zb_fade.inputs["To Max"].default_value = strength
        zb_fade.clamp = True
        nt.links.new(sep.outputs["Z"], zb_fade.inputs["Value"])
        zm = nt.nodes.new("ShaderNodeMath"); zm.operation = "MULTIPLY"
        nt.links.new(zt_cut.outputs["Result"], zm.inputs[0])
        nt.links.new(zb_fade.outputs["Result"], zm.inputs[1])
        tot = nt.nodes.new("ShaderNodeMath"); tot.operation = "MULTIPLY"
        nt.links.new(xm.outputs["Value"], tot.inputs[0])
        nt.links.new(zm.outputs["Value"], tot.inputs[1])
        return tot.outputs["Value"]

    # A. Restrained vertical rainwater & damp soot runoff streaks strictly under hardware (NEVER dark mossy green wash!)
    water_zones = [
        make_drip_zone(-3.22, -1.30, 0.72, 1.15, 0.50),  # damp rainwater runoff under WIN_LIVING sill
        make_drip_zone(-2.85, -1.35, 2.38, 2.15, 0.48),  # rainwater drip trails under AC unit
        make_drip_zone(-1.22, +1.42, 3.16, 2.05, 0.44),  # rain-grime streaks under 明華賓館 bracket & sign
        make_drip_zone(-10.0, +12.0, 2.82, 0.85, 0.36),  # light damp drip line under 2nd-floor concrete slab band
        make_drip_zone(-1.04, -0.54, 3.30, 3.55, 0.54),  # rainwater runoff behind right drainpipe
        make_drip_zone(+0.84, +1.34, 3.30, 3.55, 0.54),  # rainwater runoff behind left drainpipe
        make_drip_zone(+1.55, +4.20, 2.95, 2.25, 0.40),  # rainwater runoff streaks on left facade under 鐘錶 sign & eaves
    ]
    water_env = water_zones[0]
    for dz in water_zones[1:]:
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.use_clamp = True
        nt.links.new(water_env, mx.inputs[0])
        nt.links.new(dz, mx.inputs[1])
        water_env = mx.outputs["Value"]

    # B. Concentrated dark rust/iron-oxide runoff strictly under AC brackets, cast-iron pipe clamps & sign anchor plates!
    rust_zones = [
        make_drip_zone(-2.78, -1.42, 2.36, 2.10, 0.98),  # under living AC condenser brackets & drip tray!
        make_drip_zone(-1.18, +1.38, 3.12, 2.15, 0.96),  # under Ming Wah rusted steel X-bracket anchor plates!
        make_drip_zone(+0.92, +1.26, 2.80, 3.20, 0.96),  # under left cast-iron drainpipe clamp brackets!
        make_drip_zone(-0.96, -0.60, 2.80, 3.20, 0.96),  # under right cast-iron drainpipe clamp brackets!
        make_drip_zone(-3.46, -3.10, 2.10, 2.35, 0.88),  # under corner drainpipe straps!
    ]
    rust_env = rust_zones[0]
    for dz in rust_zones[1:]:
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.use_clamp = True
        nt.links.new(rust_env, mx.inputs[0])
        nt.links.new(dz, mx.inputs[1])
        rust_env = mx.outputs["Value"]

    water_streaks = nt.nodes.new("ShaderNodeMath"); water_streaks.operation = "MULTIPLY"; water_streaks.use_clamp = True
    nt.links.new(water_env, water_streaks.inputs[0])
    nt.links.new(drip_pattern.outputs["Result"], water_streaks.inputs[1])

    rust_streaks = nt.nodes.new("ShaderNodeMath"); rust_streaks.operation = "MULTIPLY"; rust_streaks.use_clamp = True
    nt.links.new(rust_env, rust_streaks.inputs[0])
    nt.links.new(drip_pattern.outputs["Result"], rust_streaks.inputs[1])

    # Layer restrained neutral damp soot/rainwater grime (reduced moss so pale weathered celadon mosaic shines!)
    grime_f = nt.nodes.new("ShaderNodeMath"); grime_f.operation = "MAXIMUM"; grime_f.use_clamp = True
    nt.links.new(splash_z.outputs["Value"], grime_f.inputs[0])
    nt.links.new(water_streaks.outputs["Value"], grime_f.inputs[1])
    grime_cap = nt.nodes.new("ShaderNodeMath"); grime_cap.operation = "MULTIPLY"; grime_cap.inputs[1].default_value = 0.44; grime_cap.use_clamp = True
    nt.links.new(grime_f.outputs["Value"], grime_cap.inputs[0])

    mix_grime = nt.nodes.new("ShaderNodeMix"); mix_grime.data_type = "RGBA"
    mix_grime.inputs[7].default_value = (0.026, 0.028, 0.022, 1.0)  # neutral damp grey-olive soot (NOT forest emerald moss!)
    nt.links.new(grime_cap.outputs["Value"], mix_grime.inputs["Factor"])
    nt.links.new(mix_tmb.outputs[2], mix_grime.inputs[6])

    rust_cap = nt.nodes.new("ShaderNodeMath"); rust_cap.operation = "MULTIPLY"; rust_cap.inputs[1].default_value = 0.42; rust_cap.use_clamp = True
    nt.links.new(rust_streaks.outputs["Value"], rust_cap.inputs[0])

    mix_rust_st = nt.nodes.new("ShaderNodeMix"); mix_rust_st.data_type = "RGBA"
    mix_rust_st.inputs[7].default_value = (0.088, 0.038, 0.015, 1.0)  # dark weathered iron-oxide rust runoff streak!
    nt.links.new(rust_cap.outputs["Value"], mix_rust_st.inputs["Factor"])
    nt.links.new(mix_grime.outputs[2], mix_rust_st.inputs[6])
    nt.links.new(mix_rust_st.outputs[2], bsdf.inputs["Base Color"])

    targeted_streaks = nt.nodes.new("ShaderNodeMath"); targeted_streaks.operation = "MAXIMUM"; targeted_streaks.use_clamp = True
    nt.links.new(water_streaks.outputs["Value"], targeted_streaks.inputs[0])
    nt.links.new(rust_streaks.outputs["Value"], targeted_streaks.inputs[1])

    # --- 4. RESTRAINED WET CERAMIC TILE GLOSS (Round 12: Coat Weight = 0.30..0.42, Coat Roughness = 0.24..0.34!) ---
    # Eliminates glowing circular orange sconce wall halo in Shot 06 while preserving crisp wet ceramic sheen!
    mix_r1 = nt.nodes.new("ShaderNodeMix"); mix_r1.data_type = "FLOAT"
    nt.links.new(mortar_mask.outputs["Result"], mix_r1.inputs["Factor"])
    nt.links.new(t_rough.outputs["Color"], mix_r1.inputs[2])
    mix_r1.inputs[3].default_value = 0.84

    wet_f = nt.nodes.new("ShaderNodeMath"); wet_f.operation = "MAXIMUM"; wet_f.use_clamp = True
    nt.links.new(splash_z.outputs["Value"], wet_f.inputs[0])
    nt.links.new(targeted_streaks.outputs["Value"], wet_f.inputs[1])

    coat_f = nt.nodes.new("ShaderNodeMapRange")
    coat_f.inputs["From Min"].default_value = 0.0
    coat_f.inputs["From Max"].default_value = 0.78
    coat_f.inputs["To Min"].default_value = 0.30
    coat_f.inputs["To Max"].default_value = 0.42
    coat_f.clamp = True
    nt.links.new(wet_f.outputs["Value"], coat_f.inputs["Value"])

    coat_r_f = nt.nodes.new("ShaderNodeMapRange")
    coat_r_f.inputs["From Min"].default_value = 0.0
    coat_r_f.inputs["From Max"].default_value = 0.80
    coat_r_f.inputs["To Min"].default_value = 0.34
    coat_r_f.inputs["To Max"].default_value = 0.24
    coat_r_f.clamp = True
    nt.links.new(wet_f.outputs["Value"], coat_r_f.inputs["Value"])

    mul_wet_r = nt.nodes.new("ShaderNodeMapRange")
    mul_wet_r.inputs["From Min"].default_value = 0.0
    mul_wet_r.inputs["From Max"].default_value = 1.0
    mul_wet_r.inputs["To Min"].default_value = 0.88
    mul_wet_r.inputs["To Max"].default_value = 0.56
    mul_wet_r.clamp = True
    nt.links.new(wet_f.outputs["Value"], mul_wet_r.inputs["Value"])

    fin_r = nt.nodes.new("ShaderNodeMath"); fin_r.operation = "MULTIPLY"; fin_r.use_clamp = True
    nt.links.new(mix_r1.outputs[0], fin_r.inputs[0])
    nt.links.new(mul_wet_r.outputs["Result"], fin_r.inputs[1])
    nt.links.new(fin_r.outputs["Value"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        nt.links.new(coat_f.outputs["Result"], bsdf.inputs["Coat Weight"])
        nt.links.new(coat_r_f.outputs["Result"], bsdf.inputs["Coat Roughness"])

    # --- 5. SHARP CRISP 2cm MOSAIC GROUT NORMAL BUMP (0.82) ---
    bump_tile = nt.nodes.new("ShaderNodeBump")
    bump_tile.inputs["Strength"].default_value = 0.82
    bump_tile.inputs["Distance"].default_value = 0.006
    nt.links.new(t_bump.outputs["Color"], bump_tile.inputs["Height"])
    nt.links.new(bump_tile.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sign_face_mat(name, diff_file, emit_file, emit_strength=16.0, rough=0.38, coat=0.45, emit_tint=None):
    """Weathered sign face material combining diffuse painted/acrylic face + emissive neon/backlight map."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = bkit._load_img(os.path.join(TEX_DIR, diff_file), "sRGB")
    te = nt.nodes.new("ShaderNodeTexImage")
    te.image = bkit._load_img(os.path.join(TEX_DIR, emit_file), "sRGB")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_tint is not None:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs[7].default_value = (*emit_tint, 1.0)
        nt.links.new(te.outputs["Color"], mx.inputs[6])
        nt.links.new(mx.outputs[2], bsdf.inputs["Emission Color"])
    else:
        nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit_strength
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    return mat


def make_image_emissive_mat(name, img_file, strength=4.5, tint=(1.0, 1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, img_file), "sRGB")
    if tint != (1.0, 1.0, 1.0):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(ti.outputs["Color"], mx.inputs[6])
        out = mx.outputs[2]
    else:
        out = ti.outputs["Color"]
    nt.links.new(out, bsdf.inputs["Base Color"])
    nt.links.new(out, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat


def make_flyer_mat(name, img_file="facade_flyer.png"):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, img_file), "sRGB")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.16
    return mat


def add_taped_notice(name, col, x0, x1, y, z0, z1, mat_notice, mat_tape):
    """Weathered paper wall notice with 4 small aged masking-tape corner strips."""
    add_uv_quad(name, col, x0, x1, y, z0, z1, mat_notice)
    tw, th = 0.026, 0.011
    tapes = [
        (x0 - 0.008, x0 + tw, y + 0.001, y + 0.003, z1 - th * 0.5, z1 + th * 0.6),
        (x1 - tw, x1 + 0.008, y + 0.001, y + 0.003, z1 - th * 0.5, z1 + th * 0.6),
        (x0 - 0.006, x0 + tw * 0.85, y + 0.001, y + 0.003, z0 - th * 0.5, z0 + th * 0.5),
        (x1 - tw * 0.85, x1 + 0.006, y + 0.001, y + 0.003, z0 - th * 0.5, z0 + th * 0.5),
    ]
    add_boxes_batch(f"{name}_tape", col, tapes, mat_tape)


def add_uv_quad(name, col, x0, x1, y, z0, z1, mat):
    """Vertical plane facing +Y with exact 0..1 UVs."""
    me = bpy.data.meshes.new(name + "_me")
    verts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    uv[0].uv = (0, 0); uv[1].uv = (1, 0); uv[2].uv = (1, 1); uv[3].uv = (0, 1)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def add_sign_quad_x(name, col, x, y0, y1, z0, z1, facing_neg_x, mat):
    """Vertical plane perpendicular to X (projecting sign face) with left-to-right readable UVs!
    - facing_neg_x=True (-X face, seen from x < sign_x looking +X): viewer left is y1 (+Y), right is y0 (-Y).
    - facing_neg_x=False (+X face, seen from x > sign_x looking -X): viewer left is y0 (-Y), right is y1 (+Y).
    """
    me = bpy.data.meshes.new(name + "_me")
    if facing_neg_x:
        # Normal points -X; bottom-left=(y1,z0), bottom-right=(y0,z0), top-right=(y0,z1), top-left=(y1,z1)
        verts = [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)]
    else:
        # Normal points +X; bottom-left=(y0,z0), bottom-right=(y1,z0), top-right=(y1,z1), top-left=(y0,z1)
        verts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    uv[0].uv = (0, 0); uv[1].uv = (1, 0); uv[2].uv = (1, 1); uv[3].uv = (0, 1)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def add_beam(name, col, p0, p1, radius, mat, verts=10):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-5:
        return None
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=int(verts),
        radius1=float(radius), radius2=float(radius), depth=float(ln),
    )
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        nz = abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (co.x, co.y) if nz > 0.7 else (math.atan2(co.y, co.x) * radius, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = mid
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q
    col.objects.link(o)
    return o


def add_rect_beam(name, col, p0, p1, wx, wy, mat):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-5:
        return None
    mid = (v0 + v1) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(float(wx), float(wy), float(ln)), verts=bm.verts)
    bw = min(float(wx), float(wy)) * 0.16
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=2, affect="EDGES", clamp_overlap=True)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uvl].uv = (co.x, co.y)
            elif nx >= ny:
                lp[uvl].uv = (co.y, co.z)
            else:
                lp[uvl].uv = (co.x, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = mid
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q
    col.objects.link(o)
    return o


def _font_to_mesh_obj(name, col, body, size, loc, rot_euler, mat, extrude=0.012, bevel_depth=0.0025, space_character=1.05):
    """Pure depsgraph FONT->MESH builder (zero bpy.ops.object.convert / active-object context mutation!)."""
    fc = bpy.data.curves.new(name + "_tmp_cu", "FONT")
    fc.body = body
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fc.size = size
    fc.space_character = space_character
    fc.extrude = extrude
    fc.bevel_depth = bevel_depth
    fc.bevel_resolution = 2
    tmp_o = bpy.data.objects.new(name + "_tmp_fo", fc)
    col.objects.link(tmp_o)
    tmp_o.location = loc
    tmp_o.rotation_euler = rot_euler
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp_o.evaluated_get(deps))
    me.name = name + "_me"
    if mat:
        me.materials.append(mat)
    bpy.data.objects.remove(tmp_o, do_unlink=True)
    bpy.data.curves.remove(fc)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot_euler
    col.objects.link(o)
    return o


def add_boxes_batch(name, col, boxes, mat):
    bm = bmesh.new()
    for x0, x1, y0, y1, z0, z1 in boxes:
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        vs = [
            bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
            bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
            bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
            bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
        ]
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([vs[i] for i in idx])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uvl].uv = (co.x, co.y)
            elif nx >= ny:
                lp[uvl].uv = (co.y, co.z)
            else:
                lp[uvl].uv = (co.x, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def append_selected_ph(model_id, obj_names, prefix, col, location=(0, 0, 0), rotation=(0, 0, 0),
                       scale=(1, 1, 1), zero_local=False, local_overrides=None):
    bp = sorted(glob.glob(os.path.join(bkit.ASSETS_PH, model_id, "*.blend")))[0]
    with bpy.data.libraries.load(bp, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in obj_names]
    root = bpy.data.objects.new(f"{prefix}_{model_id}_root", None)
    root.location = location
    root.rotation_euler = rotation
    root.scale = scale
    col.objects.link(root)
    out = []
    local_overrides = local_overrides or {}
    for o in dst.objects:
        if o is None:
            continue
        orig = o.name
        o.name = f"{prefix}_{orig}"
        if o.data:
            o.data.name = f"{prefix}_{o.data.name}"
        if zero_local:
            o.location = (0, 0, 0)
        if orig in local_overrides:
            loc, rot = local_overrides[orig]
            o.location = loc
            o.rotation_euler = rot
        o.parent = root
        col.objects.link(o)
        out.append(o)
    return root, out


def build_wall_with_openings(col, prefix, x0, x1, y0, y1, z0, z1, openings, mat):
    openings = sorted(openings, key=lambda o: o[0])
    cur_x = x0
    idx = 0
    for ox0, ox1, oz0, oz1 in openings:
        if ox0 > cur_x + 1e-4:
            bkit.add_box(f"{prefix}_pier_{idx}", col, cur_x, ox0, y0, y1, z0, z1, mat)
            idx += 1
        if oz0 > z0 + 1e-4:
            bkit.add_box(f"{prefix}_below_{idx}", col, ox0, ox1, y0, y1, z0, oz0, mat)
        if oz1 < z1 - 1e-4:
            bkit.add_box(f"{prefix}_above_{idx}", col, ox0, ox1, y0, y1, oz1, z1, mat)
        cur_x = ox1
        idx += 1
    if x1 > cur_x + 1e-4:
        bkit.add_box(f"{prefix}_pier_end", col, cur_x, x1, y0, y1, z0, z1, mat)


def build_hk_upper_window(col, idx, cx, w, z0, z1, y_face, mat_conc, mat_alum, mat_rust, mat_glass, mat_back, has_cage=False):
    """Authentic HK Tong Lau sliding aluminum window with weathered concrete sill/canopy & burglar grille/花籠."""
    x0, x1 = cx - w / 2, cx + w / 2
    recess_y = y_face - 0.14
    # Weathered concrete sill & thin rain drip canopy above
    bkit.add_box(f"FACADE_uwin_{idx}_sill", col, x0 - 0.06, x1 + 0.06, recess_y, y_face + 0.08, z0 - 0.075, z0 + 0.008, mat_conc, bevel=0.006)
    bkit.add_box(f"FACADE_uwin_{idx}_canopy", col, x0 - 0.09, x1 + 0.09, recess_y, y_face + 0.14, z1 - 0.008, z1 + 0.065, mat_conc, bevel=0.006)

    # Anodized dark aluminum sliding frames (batched)
    ft = 0.042
    frames = [
        (x0, x0 + ft, recess_y, y_face - 0.02, z0, z1),
        (x1 - ft, x1, recess_y, y_face - 0.02, z0, z1),
        (x0, x1, recess_y, y_face - 0.02, z1 - ft, z1),
        (x0, x1, recess_y, y_face - 0.02, z0, z0 + ft),
        # Center vertical sliding stile + upper transom bar
        (cx - 0.018, cx + 0.018, recess_y + 0.02, y_face - 0.04, z0 + ft, z1 - ft),
        (x0 + ft, x1 - ft, recess_y + 0.02, y_face - 0.04, z1 - 0.34, z1 - 0.305),
    ]
    add_boxes_batch(f"FACADE_uwin_{idx}_frames", col, frames, mat_alum)

    # Reflective glass + interior room glow
    add_uv_quad(f"FACADE_uwin_{idx}_glass", col, x0 + ft, x1 - ft, recess_y + 0.035, z0 + ft, z1 - ft, mat_glass)
    add_uv_quad(f"FACADE_uwin_{idx}_back", col, x0 + ft, x1 - ft, recess_y - 0.03, z0 + ft, z1 - ft, mat_back)

    # Welded rusted HK window security cage (花籠) or burglar bars
    bars = []
    if has_cage:
        cy1 = y_face + 0.34
        cz0, cz1 = z0 - 0.02, z1 + 0.02
        cx0, cx1 = x0 - 0.04, x1 + 0.04
        # Perimeter frame of protruding welded security cage
        bars.extend([
            (cx0, cx1, cy1 - 0.018, cy1, cz0, cz0 + 0.018),
            (cx0, cx1, cy1 - 0.018, cy1, cz1 - 0.018, cz1),
            (cx0, cx0 + 0.018, y_face, cy1, cz0, cz0 + 0.018),
            (cx1 - 0.018, cx1, y_face, cy1, cz0, cz0 + 0.018),
            (cx0, cx0 + 0.018, y_face, cy1, cz1 - 0.018, cz1),
            (cx1 - 0.018, cx1, y_face, cy1, cz1 - 0.018, cz1),
            (cx0, cx0 + 0.018, cy1 - 0.018, cy1, cz0, cz1),
            (cx1 - 0.018, cx1, cy1 - 0.018, cy1, cz0, cz1),
        ])
        nv = max(7, int(round((cx1 - cx0) / 0.13)))
        for i in range(1, nv):
            bx = cx0 + (cx1 - cx0) * (i / nv)
            bars.append((bx - 0.006, bx + 0.006, cy1 - 0.012, cy1, cz0, cz1))
            bars.append((bx - 0.006, bx + 0.006, y_face, cy1, cz0, cz0 + 0.012))
        for fz in (0.33, 0.67):
            bz = cz0 + (cz1 - cz0) * fz
            bars.append((cx0, cx1, cy1 - 0.012, cy1, bz - 0.007, bz + 0.007))
        for sy in (y_face + 0.11, y_face + 0.22):
            bars.append((cx0, cx0 + 0.012, sy - 0.006, sy + 0.006, cz0, cz1))
            bars.append((cx1 - 0.012, cx1, sy - 0.006, sy + 0.006, cz0, cz1))
    else:
        # Flush HK window burglar grille bars
        by = y_face + 0.025
        for fz in (0.20, 0.40, 0.60, 0.80):
            bz = z0 + (z1 - z0) * fz
            bars.append((x0 + 0.02, x1 - 0.02, by - 0.006, by + 0.006, bz - 0.006, bz + 0.006))
        for fx in (0.25, 0.50, 0.75):
            bx = x0 + (x1 - x0) * fx
            bars.append((bx - 0.006, bx + 0.006, by - 0.006, by + 0.006, z0 + 0.02, z1 - 0.02))
    add_boxes_batch(f"FACADE_uwin_{idx}_cage", col, bars, mat_rust)


_AC_MESH_CACHE = []


def build_ac_cage_unit(col, prefix, cx, z_bot, mat_rust, mat_galv, mat_pvc, scale=0.68, cage_w=0.98, cage_h=0.78, cage_d=0.52, open_brackets=False):
    """Rusted welded steel HK AC security cage (花籠) OR open heavy rusted iron L-bracket mount
    + Poly Haven exterior_aircon_unit + galvanized drip tray & condensate drain pipe."""
    x0, x1 = cx - cage_w / 2, cx + cage_w / 2
    y0, y1 = 0.0, cage_d
    z0, z1 = z_bot, z_bot + cage_h

    if open_brackets:
        # Heavy open rusted iron L-bracket frame & wall flanges (matches Gold 06 AC unit directly above WIN_LIVING!)
        bars = [
            (x0 + 0.06, x0 + 0.095, y0, y1 - 0.02, z0 - 0.025, z0 + 0.012),
            (x1 - 0.095, x1 - 0.06, y0, y1 - 0.02, z0 - 0.025, z0 + 0.012),
            (x0 + 0.04, x1 - 0.04, y1 - 0.055, y1 - 0.02, z0 - 0.022, z0 + 0.008),
            (x0 + 0.04, x0 + 0.11, 0.0, 0.024, z0 - 0.28, z0 + 0.18),
            (x1 - 0.11, x1 - 0.04, 0.0, 0.024, z0 - 0.28, z0 + 0.18),
        ]
        add_boxes_batch(f"{prefix}_brackets", col, bars, mat_rust)
    else:
        # Welded rusted steel cage frame & bars
        bars = [
            # Bottom & top angle rails
            (x0, x1, y1 - 0.022, y1, z0, z0 + 0.022),
            (x0, x1, y1 - 0.022, y1, z1 - 0.022, z1),
            (x0, x0 + 0.022, y0, y1, z0, z0 + 0.022),
            (x1 - 0.022, x1, y0, y1, z0, z0 + 0.022),
            (x0, x0 + 0.022, y0, y1, z1 - 0.022, z1),
            (x1 - 0.022, x1, y0, y1, z1 - 0.022, z1),
            # Front vertical corner posts
            (x0, x0 + 0.022, y1 - 0.022, y1, z0, z1),
            (x1 - 0.022, x1, y1 - 0.022, y1, z0, z1),
            # Wall mounting flange strips
            (x0 - 0.02, x0 + 0.025, 0.0, 0.016, z0 - 0.14, z1 + 0.04),
            (x1 - 0.025, x1 + 0.02, 0.0, 0.016, z0 - 0.14, z1 + 0.04),
        ]
        nv = max(6, int(round(cage_w / 0.11)))
        for i in range(1, nv):
            bx = x0 + (x1 - x0) * (i / nv)
            bars.append((bx - 0.006, bx + 0.006, y1 - 0.014, y1, z0, z1))
            bars.append((bx - 0.006, bx + 0.006, y0, y1, z1 - 0.012, z1))
        for fz in (0.35, 0.68):
            bz = z0 + (z1 - z0) * fz
            bars.append((x0, x1, y1 - 0.014, y1, bz - 0.007, bz + 0.007))
        for sy in (y0 + 0.14, y0 + 0.28, y0 + 0.40):
            bars.append((x0, x0 + 0.012, sy - 0.006, sy + 0.006, z0, z1))
            bars.append((x1 - 0.012, x1, sy - 0.006, sy + 0.006, z0, z1))
        add_boxes_batch(f"{prefix}_cage", col, bars, mat_rust)

    # Diagonal rusted support struts beneath cage
    for sx in (x0 + 0.04, x1 - 0.04):
        add_rect_beam(f"{prefix}_strut_{sx:.2f}", col, (sx, 0.01, z0 - 0.24), (sx, y1 - 0.06, z0 + 0.01), 0.022, 0.022, mat_rust)

    # Galvanized metal drip tray with raised lip rim + corner spout + flexible curved condensate drain hose!
    bkit.add_box(f"{prefix}_driptray", col, x0 + 0.03, x1 - 0.03, 0.018, y1 - 0.03, z0 - 0.020, z0 + 0.008, mat_galv, bevel=0.003)
    tray_lips = [
        (x0 + 0.03, x1 - 0.03, y1 - 0.045, y1 - 0.03, z0 + 0.006, z0 + 0.024),
        (x0 + 0.03, x0 + 0.045, 0.018, y1 - 0.03, z0 + 0.006, z0 + 0.024),
        (x1 - 0.045, x1 - 0.03, 0.018, y1 - 0.03, z0 + 0.006, z0 + 0.024),
    ]
    add_boxes_batch(f"{prefix}_tray_lips", col, tray_lips, mat_galv)
    hose_pts = [
        (x0 + 0.09, y1 - 0.08, z0 - 0.012),
        (x0 + 0.08, y1 - 0.12, z0 - 0.12),
        (x0 + 0.05, 0.14, z0 - 0.26),
        (x0 + 0.02, 0.07, z0 - 0.42),
    ]
    bkit.add_neon_tube_path(f"{prefix}_driptube", col, hose_pts, radius=0.009, mat=mat_pvc, cyclic=False)

    # Poly Haven exterior_aircon_unit_rusted centered inside the cage (shared linked-mesh & shared materials -> ZERO .001 duplicates!)
    # Model bb_z is (-0.32, +0.608) at scale=1 -> place root so bottom rests on z0 + 0.025!
    ac_z = z0 + 0.025 + 0.32 * scale
    if not _AC_MESH_CACHE:
        _, ac_obs = append_selected_ph(
            "exterior_aircon_unit",
            {"exterior_aircon_unit_rusted"},
            f"{prefix}_ac",
            col,
            location=(cx, 0.24, ac_z),
            rotation=(0.0, 0.0, math.pi),
            scale=(scale, scale, scale),
            zero_local=True,
        )
        for ao in ac_obs:
            if ao.type == "MESH" and ao.data is not None:
                _AC_MESH_CACHE.append(ao.data)
    else:
        root_ac = bpy.data.objects.new(f"{prefix}_ac_root", None)
        root_ac.location = (cx, 0.24, ac_z)
        root_ac.rotation_euler = (0.0, 0.0, math.pi)
        root_ac.scale = (scale, scale, scale)
        col.objects.link(root_ac)
        for ai_m, me_ac in enumerate(_AC_MESH_CACHE):
            ao = bpy.data.objects.new(f"{prefix}_ac_inst_{ai_m}", me_ac)
            ao.parent = root_ac
            col.objects.link(ao)


def _add_weathered_step_slab(name, col, x0, x1, y0, y1, z0, z1, mat, seed=101):
    """Heavily weathered concrete step slab with visibly chipped, broken & worn rounded nosing edges!
    Never lifts top walking tread above z1 so WALK_OUT shoe contact stays 100% exact."""
    import random
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.011, segments=2, affect="EDGES", clamp_overlap=True)
    # Subdivide long horizontal edges along X so front nosing & outer corners can be irregularly chipped!
    long_edges = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 0.35]
    if long_edges:
        bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=26, use_grid_fill=True)
    # Place 10 subtle weathered stone/concrete wear pockets along the front nosing (keeps top tread smooth & non-faceted!)
    chip_xs = [x0 + 0.036, x1 - 0.036] + [rng.uniform(x0 + 0.08, x1 - 0.08) for _ in range(8)]
    for v in bm.verts:
        near_front = (v.co.y > y1 - 0.056)
        near_top = (v.co.z > z1 - 0.028)
        near_side = (v.co.x < x0 + 0.064 or v.co.x > x1 - 0.064)
        if near_front and near_top:
            pocket = max((max(0.0, 1.0 - abs(v.co.x - cx) / 0.072) for cx in chip_xs), default=0.0)
            corner_boost = 1.35 if near_side else 1.0
            dz_chip = -0.014 * corner_boost * (pocket ** 1.15) - rng.uniform(0.0005, 0.0022)
            dy_chip = -0.018 * corner_boost * (pocket ** 1.10) - rng.uniform(0.0008, 0.0030)
            v.co.z += dz_chip
            v.co.y += dy_chip
        elif near_front:
            v.co.y += rng.uniform(-0.006, 0.002)
        elif near_side and near_top:
            v.co.z -= rng.uniform(0.001, 0.006)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        f.smooth = (abs(f.normal.z) > 0.72)
        nx_f, ny_f, nz_f = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz_f >= nx_f and nz_f >= ny_f:
                lp[uvl].uv = (co.x, co.y)
            elif nx_f >= ny_f:
                lp[uvl].uv = (co.y, co.z)
            else:
                lp[uvl].uv = (co.x, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def build_stoop_and_rails(col, mat_conc_wet, mat_iron):
    """Compact, heavily weathered & chipped HK tenement concrete stoop matching Gold 06 proportions
    and exact core/ground.py walking heights (lz=-0.06, s1z=-0.21, swz=-0.36 along x=-0.5..+0.5!)."""
    st = L.STOOP
    # Compact narrower stoop width (-0.78..+0.86 = 1.64m vs old oversized 2.30m!) matching Gold 06!
    x0, x1 = -0.78, +0.86
    ly0, ly1, lz = st["landing_y0"], st["landing_y1"], st["landing_z"]
    s1y1, s1z = st["step1_y1"], st["step1_z"]
    s2y1, swz = st["step2_y1"], st["sidewalk_z"]

    # Main landing monolith (slightly recessed dark riser under chipped overhanging nosing slab!)
    bkit.add_box("FACADE_stoop_landing_body", col, x0 + 0.012, x1 - 0.012, ly0, ly1 - 0.016, swz - 0.08, lz - 0.044, mat_conc_wet)
    _add_weathered_step_slab("FACADE_stoop_landing_slab", col, x0 - 0.008, x1 + 0.008, ly0, ly1 + 0.016, lz - 0.048, lz, mat_conc_wet, seed=4081)
    bkit.add_box("FACADE_stoop_kickplate", col, -0.56, 0.56, -0.02, 0.015, lz, -0.002, mat_conc_wet, bevel=0.004)

    # Step 1 (top EXACTLY s1z = -0.21, recessed shadow riser under chipped overhang!)
    bkit.add_box("FACADE_stoop_step1_body", col, x0 + 0.012, x1 - 0.012, ly1 - 0.018, s1y1 - 0.016, swz - 0.08, s1z - 0.042, mat_conc_wet)
    _add_weathered_step_slab("FACADE_stoop_step1_slab", col, x0 - 0.008, x1 + 0.008, ly1 - 0.012, s1y1 + 0.016, s1z - 0.046, s1z, mat_conc_wet, seed=4082)

    # Bottom step apron pad flush with sidewalk level (z = swz = -0.36)
    _add_weathered_step_slab("FACADE_stoop_apron", col, x0 - 0.014, x1 + 0.014, s1y1 - 0.016, s2y1 - 0.06, swz - 0.06, swz - 0.001, mat_conc_wet, seed=4083)

    # Slender chipped dark tubular iron handrails on BOTH sides (compact Gold 06 spacing, dimensional bolted flanges!)
    for side, sx in (("L", -0.68), ("R", +0.74)):
        y_top_post = 0.90
        y_bot_post = 1.62
        z_wall = lz + 0.88
        z_top = lz + 0.86
        z_bot = swz + 0.82
        r_pipe = 0.018
        for pname, py, pz0, pz1 in (("top", y_top_post, lz, z_top), ("bot", y_bot_post, swz, z_bot)):
            add_beam(f"FACADE_rail_{side}_post_{pname}", col, (sx, py, pz0), (sx, py, pz1), r_pipe, mat_iron, verts=12)
            # Dimensional bolted iron base-flange plate + collar + 4 hex bolt studs!
            bkit.add_box(f"FACADE_rail_{side}_bplate_{pname}", col, sx - 0.042, sx + 0.042, py - 0.042, py + 0.042, pz0, pz0 + 0.010, mat_iron, bevel=0.002)
            bkit.add_cylinder(f"FACADE_rail_{side}_flange_{pname}", col, (sx, py, pz0 + 0.020), 0.029, 0.026, mat_iron, verts=12)
            bolts_r = []
            for bx_o in (-0.028, +0.028):
                for by_o in (-0.028, +0.028):
                    bolts_r.append((sx + bx_o - 0.005, sx + bx_o + 0.005, py + by_o - 0.005, py + by_o + 0.005, pz0 + 0.009, pz0 + 0.017))
            add_boxes_batch(f"FACADE_rail_{side}_bolts_{pname}", col, bolts_r, mat_iron)
            bm_el = bmesh.new()
            bmesh.ops.create_uvsphere(bm_el, u_segments=10, v_segments=8, radius=r_pipe * 1.15)
            me_el = bpy.data.meshes.new(f"FACADE_rail_{side}_elbow_{pname}_me")
            bm_el.to_mesh(me_el); bm_el.free()
            for p in me_el.polygons:
                p.use_smooth = True
            me_el.materials.append(mat_iron)
            kn = bpy.data.objects.new(f"FACADE_rail_{side}_elbow_{pname}", me_el)
            kn.location = (sx, py, pz1)
            col.objects.link(kn)
        # Bolted wall-mount anchor flange plate + continuous slender tubular handrail sloping down steps
        bkit.add_box(f"FACADE_rail_{side}_wplate", col, sx - 0.040, sx + 0.040, 0.030, 0.044, z_wall - 0.040, z_wall + 0.040, mat_iron, bevel=0.002)
        bkit.add_cylinder(f"FACADE_rail_{side}_wflange", col, (sx, 0.052, z_wall), 0.028, 0.024, mat_iron, rot=(math.pi / 2, 0, 0), verts=12)
        add_beam(f"FACADE_rail_{side}_top_land", col, (sx, 0.036, z_wall), (sx, y_top_post, z_top), r_pipe, mat_iron, verts=12)
        add_beam(f"FACADE_rail_{side}_top_slope", col, (sx, y_top_post, z_top), (sx, y_bot_post, z_bot), r_pipe, mat_iron, verts=12)
        add_beam(f"FACADE_rail_{side}_top_tail", col, (sx, y_bot_post, z_bot), (sx, y_bot_post + 0.08, z_bot - 0.05), r_pipe, mat_iron, verts=12)


def build_wall_with_2d_openings(col, prefix, x0, x1, y0, y1, z0, z1, openings, mat):
    """Subdivides a rectangular facade wall [x0..x1] x [z0..z1] cleanly around arbitrary 2D rectangular
    openings (windows, doors, AND recessed 3D brick spalling cavities!) with zero overlaps."""
    xs = sorted(set([x0, x1] + [v for ox0, ox1, _, _ in openings for v in (max(x0, ox0), min(x1, ox1))]))
    zs = sorted(set([z0, z1] + [v for _, _, oz0, oz1 in openings for v in (max(z0, oz0), min(z1, oz1))]))
    boxes = []
    for ix in range(len(xs) - 1):
        xa, xb = xs[ix], xs[ix + 1]
        if xb - xa < 1e-4:
            continue
        xm = 0.5 * (xa + xb)
        for iz in range(len(zs) - 1):
            za, zb = zs[iz], zs[iz + 1]
            if zb - za < 1e-4:
                continue
            zm = 0.5 * (za + zb)
            inside = any((ox0 <= xm <= ox1 and oz0 <= zm <= oz1) for ox0, ox1, oz0, oz1 in openings)
            if not inside:
                boxes.append((xa, xb, y0, y1, za, zb))
    if boxes:
        add_boxes_batch(f"{prefix}_tiled", col, boxes, mat)


def build_3d_brick_spall_patches(col, mat_brick, mat_mortar, mat_plaster_lip, mat_tile, y_tile_face=0.040, y_cav_back=0.000):
    """Build 4 NATURAL IRREGULAR ERODED BRICK CAVITIES (Round 7 overhaul — ZERO sharp cutout sticker outlines!):
    - Outer organic fade zone: scattered missing individual 2cm ceramic mosaic tiles & tiny 2-4 tile clusters
      fading organically outward into the intact mosaic wall, exposing thin recessed pale-grey mortar bed!
    - Middle crumbling stepped mortar plaster lips: multi-depth fractured lime-plaster ledges stepping unevenly
      down from the broken tile edges into the cavity!
    - Inner eroded brickwork: uneven, physically beveled & chipped deeply grooved dark red-brown clay bricks
      (212mm x 62mm) with deep 13mm crumbling dark mortar joints!
    """
    import random
    rng = random.Random(4097)
    # Expanded bounding boxes include the outer scattered missing-tile fade halo (strictly clear of WIN_LIVING/door/pier/pipes!)
    patches = [
        # (tag, x0, x1, z0, z1, core_rx, core_rz, diag_skew)
        ("spall_win_bot", -2.36, -1.28, -0.10, 0.62, 0.34, 0.23, +0.36),  # hero eroded patch below WIN_LIVING (Gold 06!)
        ("spall_mid_r",   -1.36, -0.88, 0.84,  1.38, 0.14, 0.16, -0.26),  # eroded spall between WIN_LIVING & right pipe
        ("spall_408_sub", +0.74, +1.18, 0.70,  1.00, 0.14, 0.09, +0.20),  # organic crumbling patch under mailboxes / 408
        ("spall_stoop_l", +1.36, +1.80, -0.04, 0.38, 0.14, 0.12, -0.22),  # damp base spall beside left drainpipe
    ]
    openings = [(x0, x1, z0, z1) for _, x0, x1, z0, z1, _, _, _ in patches]
    mortar_boxes = []
    plaster_lip_boxes = []
    tile_lip_boxes = []

    bm_br = bmesh.new()

    bw, bh = 0.212, 0.062         # Authentic HK 212mm x 62mm aged clay bricks
    gap_x, gap_z = 0.013, 0.013   # Deep 13mm crumbling mortar grooves!
    tile_sz = 0.020               # Exact 2cm x 2cm mosaic tile step!

    for tag, sx0, sx1, sz0, sz1, rx, rz, diag_skew in patches:
        pcx, pcz = 0.5 * (sx0 + sx1), 0.5 * (sz0 + sz1)

        # 1. Deep recessed dark crumbling sandy-grey mortar bed backing the 4.0cm-deep cavity
        mortar_boxes.append((sx0 - 0.004, sx1 + 0.004, y_cav_back, y_cav_back + 0.006, sz0 - 0.004, sz1 + 0.004))

        # 2. Uneven, deeply grooved & chipped dark red-brown bricks recessed inside the eroded cavity!
        n_rows = max(2, int((sz1 - sz0) / (bh + gap_z)) + 1)
        for ri in range(n_rows):
            bz0 = sz0 + 0.006 + ri * (bh + gap_z)
            bz1 = min(sz1 - 0.006, bz0 + bh)
            if bz1 - bz0 < 0.024:
                continue
            cur_bw = bw if (ri % 2 == 0) else 0.104
            x_off = (cur_bw * 0.52) if (ri % 2 == 1) else 0.0
            bx = sx0 - x_off
            while bx < sx1 - 0.012:
                x0 = max(sx0 + 0.004, bx)
                x1 = min(sx1 - 0.004, bx + cur_bw)
                if (x1 - x0) > 0.028:
                    # Only populate bricks where cavity can expose them (within core + plaster lip)
                    ux_b = ((0.5 * (x0 + x1) - pcx) / max(0.05, rx))
                    uz_b = ((0.5 * (bz0 + bz1) - pcz) / max(0.05, rz))
                    if math.hypot(ux_b + diag_skew * uz_b, uz_b) < 1.38:
                        y_brick_front = y_cav_back + rng.uniform(0.009, 0.021)
                        ret = bmesh.ops.create_cube(bm_br, size=1.0)
                        bvs = ret["verts"]
                        cx_b = 0.5 * (x0 + x1)
                        cz_b = 0.5 * (bz0 + bz1)
                        cy_b = 0.5 * (y_cav_back + 0.003 + y_brick_front)
                        sx_b = (x1 - x0)
                        sy_b = (y_brick_front - (y_cav_back + 0.003))
                        sz_b = (bz1 - bz0)
                        # Slight weathered mortar-bed taper on front brick faces for deep dark grooves
                        for v in bvs:
                            is_front = v.co.y > 0.0
                            inset = 0.90 if is_front else 1.0
                            vx = cx_b + v.co.x * sx_b * inset
                            vy = cy_b + v.co.y * sy_b
                            vz = cz_b + v.co.z * sz_b * inset
                            if is_front:
                                vy += rng.uniform(-0.0055, 0.0025)
                                vx += rng.uniform(-0.0045, 0.0045)
                                vz += rng.uniform(-0.0035, 0.0035)
                            v.co = Vector((vx, vy, vz))
                bx += cur_bw + gap_x + rng.uniform(-0.002, 0.003)

        # 3. Multi-tier organic 2cm tile decay: intact tiles -> scattered missing 2cm chips -> crumbling stepped mortar lip -> deep bricks!
        nx_t = max(12, int(round((sx1 - sx0) / tile_sz)))
        nz_t = max(10, int(round((sz1 - sz0) / tile_sz)))
        dx_t = (sx1 - sx0) / nx_t
        dz_t = (sz1 - sz0) / nz_t
        ang_phases = [rng.uniform(0, 6.28) for _ in range(6)]
        # Pre-generate organic 2-4 tile cluster pop-off seeds along the perimeter
        pop_clusters = [
            (rng.uniform(-1.25, 1.25), rng.uniform(-1.15, 1.15), rng.uniform(0.14, 0.28))
            for _ in range(11)
        ]
        for ix in range(nx_t):
            for iz in range(nz_t):
                tx0 = sx0 + ix * dx_t
                tx1 = tx0 + dx_t
                tz0 = sz0 + iz * dz_t
                tz1 = tz0 + dz_t
                ux_raw = (0.5 * (tx0 + tx1) - pcx) / max(0.05, rx)
                uz_raw = (0.5 * (tz0 + tz1) - pcz) / max(0.05, rz)
                ux = ux_raw + diag_skew * uz_raw
                uz = uz_raw
                ang = math.atan2(uz, ux)
                lobe = (
                    0.22 * math.sin(2.0 * ang + ang_phases[0])
                    + 0.16 * math.cos(3.0 * ang + ang_phases[1])
                    + 0.11 * math.sin(5.0 * ang + ang_phases[2])
                    + 0.08 * math.cos(7.0 * ang + ang_phases[3])
                    + 0.05 * math.sin(11.0 * ang + ang_phases[4])
                    + rng.uniform(-0.08, 0.08)
                )
                r_ell = math.hypot(ux, uz) + lobe
                # Check if this 2cm tile falls inside a scattered missing-tile cluster around the outer border
                in_pop = any(math.hypot(ux - cx_p, uz - cz_p) < rad_p for cx_p, cz_p, rad_p in pop_clusters)
                # Keep outermost 1-tile boundary intact so spall blends 100% seamlessly into surrounding tiled wall!
                on_outer_edge = (ix == 0 or ix == nx_t - 1 or iz == 0 or iz == nz_t - 1)
                if on_outer_edge or r_ell > 1.44:
                    tile_lip_boxes.append((tx0, tx1, y_tile_face - 0.015, y_tile_face, tz0, tz1))
                    plaster_lip_boxes.append((tx0 - 0.001, tx1 + 0.001, y_cav_back + 0.006, y_tile_face - 0.014, tz0 - 0.001, tz1 + 0.001))
                elif r_ell > 0.86:
                    # Outer organic feathering zone: chipped half-tiles & scattered missing 2cm chips fading into intact mosaic!
                    fade_t = max(0.0, min(1.0, (1.44 - r_ell) / 0.58))
                    miss_prob = (0.64 if in_pop else 0.30) * (fade_t ** 1.18)
                    roll_m = rng.random()
                    if roll_m < miss_prob * 0.55:
                        # Fully popped-off 2cm tile exposing recessed crumbling lime-mortar thinset bed!
                        y_bed = y_tile_face - rng.uniform(0.005, 0.013)
                        plaster_lip_boxes.append((tx0, tx1, y_cav_back + 0.005, y_bed, tz0, tz1))
                    elif roll_m < miss_prob:
                        # Chipped HALF-TILE (jagged broken ceramic shard clinging over pale lime mortar!)
                        y_bed = y_tile_face - rng.uniform(0.005, 0.010)
                        plaster_lip_boxes.append((tx0, tx1, y_cav_back + 0.005, y_bed, tz0, tz1))
                        if rng.random() < 0.5:
                            tile_lip_boxes.append((tx0, 0.5 * (tx0 + tx1), y_bed - 0.002, y_tile_face, tz0, tz1))
                        else:
                            tile_lip_boxes.append((tx0, tx1, y_bed - 0.002, y_tile_face, 0.5 * (tz0 + tz1), tz1))
                    else:
                        tile_lip_boxes.append((tx0, tx1, y_tile_face - 0.015, y_tile_face, tz0, tz1))
                        plaster_lip_boxes.append((tx0 - 0.001, tx1 + 0.001, y_cav_back + 0.006, y_tile_face - 0.014, tz0 - 0.001, tz1 + 0.001))
                elif r_ell > 0.54:
                    # Feathered multi-step crumbling lime-plaster ledges sloping smoothly from tile face to brickwork!
                    step_t = (r_ell - 0.54) / 0.32
                    # Occasional surviving chipped half-tile or lone 2cm tile clinging near outer lip
                    if step_t > 0.66 and rng.random() < 0.30:
                        if rng.random() < 0.55:
                            tile_lip_boxes.append((tx0, 0.5 * (tx0 + tx1), y_tile_face - 0.014, y_tile_face, tz0, tz1))
                        else:
                            tile_lip_boxes.append((tx0, tx1, y_tile_face - 0.014, y_tile_face, tz0, tz1))
                    y_pl_front = y_cav_back + 0.011 + (step_t ** 0.85) * (y_tile_face - y_cav_back - 0.016) + rng.uniform(-0.004, 0.004)
                    y_pl_front = max(y_cav_back + 0.009, min(y_tile_face - 0.004, y_pl_front))
                    plaster_lip_boxes.append((tx0, tx1, y_cav_back + 0.004, y_pl_front, tz0, tz1))
                elif r_ell > 0.42 and rng.random() < 0.28:
                    # Residual crumbled lime-mortar dust crust clinging softly to outer edges of exposed brickwork
                    plaster_lip_boxes.append((tx0, tx1, y_cav_back + 0.004, y_cav_back + rng.uniform(0.011, 0.019), tz0, tz1))

    if mortar_boxes:
        add_boxes_batch("FACADE_spall_mortar_3d", col, mortar_boxes, mat_mortar)
    if len(bm_br.verts) > 0:
        bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
        uvl_b = bm_br.loops.layers.uv.new("UVMap")
        for f in bm_br.faces:
            f.smooth = False
            nx_f, ny_f, nz_f = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
            for lp in f.loops:
                co = lp.vert.co
                if nz_f >= nx_f and nz_f >= ny_f:
                    lp[uvl_b].uv = (co.x, co.y)
                elif nx_f >= ny_f:
                    lp[uvl_b].uv = (co.y, co.z)
                else:
                    lp[uvl_b].uv = (co.x, co.z)
        me_br = bpy.data.meshes.new("FACADE_spall_bricks_3d_me")
        bm_br.to_mesh(me_br)
        me_br.materials.append(mat_brick)
        ob_br = bpy.data.objects.new("FACADE_spall_bricks_3d", me_br)
        col.objects.link(ob_br)
    bm_br.free()
    if plaster_lip_boxes:
        add_boxes_batch("FACADE_spall_plaster_lip_3d", col, plaster_lip_boxes, mat_plaster_lip)
    if tile_lip_boxes:
        add_boxes_batch("FACADE_spall_tile_rim_3d", col, tile_lip_boxes, mat_tile)
    return openings


def build_cast_iron_drainpipe(col, prefix, pts, radius, mat_cast, mat_iron, hub_zs=()):
    """Peeling weathered off-white/grey-and-rust cast-iron exterior drainpipe with flanged bell-socket hubs
    & bolted rusty iron mounting clamps (2-piece strap collar, bolted clamp ears & wall anchor brackets!)."""
    for i in range(len(pts) - 1):
        add_beam(f"{prefix}_seg_{i}", col, pts[i], pts[i + 1], radius, mat_cast, verts=16)
        if i > 0:
            p = Vector(pts[i])
            d1 = (Vector(pts[i + 1]) - p).normalized()
            add_beam(f"{prefix}_elb_{i}", col, p - d1 * 0.045, p + d1 * 0.065, radius * 1.28, mat_cast, verts=16)
    clamp_boxes = []
    for hi, (hx, hy, hz) in enumerate(hub_zs):
        # Chunky flanged cast-iron bell-socket hub joint + raised drip flange collar
        add_beam(f"{prefix}_hub_{hi}", col, (hx, hy, hz - 0.048), (hx, hy, hz + 0.042), radius * 1.30, mat_cast, verts=16)
        add_beam(f"{prefix}_lip_{hi}", col, (hx, hy, hz + 0.032), (hx, hy, hz + 0.056), radius * 1.44, mat_cast, verts=16)
        # Bolted rusty iron strap collar wrapped cleanly around pipe just below hub
        add_beam(f"{prefix}_collar_{hi}", col, (hx, hy, hz - 0.072), (hx, hy, hz - 0.046), radius * 1.16, mat_iron, verts=16)
        # Wall standoff bracket + protruding bolted side ears with hex bolt heads!
        clamp_boxes.append((hx - radius * 1.95, hx + radius * 1.95, 0.028, hy + 0.014, hz - 0.070, hz - 0.048))
        for sgn in (-1.0, 1.0):
            ex = hx + sgn * (radius * 1.55)
            clamp_boxes.append((ex - 0.008, ex + 0.008, hy - 0.018, hy + 0.022, hz - 0.068, hz - 0.050))
            clamp_boxes.append((ex - 0.010, ex + 0.010, hy + 0.020, hy + 0.032, hz - 0.066, hz - 0.052))
    if clamp_boxes:
        add_boxes_batch(f"{prefix}_clamps", col, clamp_boxes, mat_iron)


def build_hk_mailboxes(col, mat_alum, mat_iron, mat_brass, mat_label):
    """Cluster of 4 brushed weathered HK metal apartment mailboxes (2x2) mounted under '408' at x=-0.88, y=0.04, z=1.35."""
    cx, cz = -0.88, 1.35
    bw, bh, bd = 0.185, 0.215, 0.095
    gap = 0.010

    # Shared weathered metal mounting backplate + sloped top rain hood
    tot_w = 2 * bw + gap + 0.02
    tot_h = 2 * bh + gap + 0.02
    bkit.add_box("FACADE_mbox_backplate", col, cx - tot_w / 2, cx + tot_w / 2, 0.004, 0.014, cz - tot_h / 2, cz + tot_h / 2, mat_iron)
    bkit.add_box("FACADE_mbox_rainhood", col, cx - tot_w / 2 - 0.008, cx + tot_w / 2 + 0.008, 0.004, 0.014 + bd + 0.018, cz + tot_h / 2 - 0.008, cz + tot_h / 2 + 0.012, mat_alum, bevel=0.003)

    for row in range(2):
        for col_i in range(2):
            bx = cx + (col_i - 0.5) * (bw + gap)
            bz = cz + (0.5 - row) * (bh + gap)
            x0, x1 = bx - bw / 2, bx + bw / 2
            z0, z1 = bz - bh / 2, bz + bh / 2
            y0, y1 = 0.012, 0.012 + bd
            tag = f"FACADE_mbox_{row}_{col_i}"
            # Main brushed metal box body
            bkit.add_box(f"{tag}_body", col, x0, x1, y0, y1, z0, z1, mat_alum, bevel=0.004)
            # Slightly inset front flap door with crisp perimeter shadow groove
            bkit.add_box(f"{tag}_door", col, x0 + 0.008, x1 - 0.008, y1 - 0.004, y1 + 0.008, z0 + 0.008, z1 - 0.008, mat_alum, bevel=0.002)
            # Dark horizontal mail slot + angled rain flap lip above slot
            bkit.add_box(f"{tag}_slot", col, x0 + 0.024, x1 - 0.024, y1 + 0.004, y1 + 0.011, z1 - 0.044, z1 - 0.026, mat_iron)
            bkit.add_box(f"{tag}_flap", col, x0 + 0.020, x1 - 0.020, y1 + 0.008, y1 + 0.022, z1 - 0.028, z1 - 0.020, mat_alum, bevel=0.002)
            # Small brass cylinder cam-lock on right edge
            add_beam(f"{tag}_lock", col, (x1 - 0.028, y1 + 0.005, bz - 0.018), (x1 - 0.028, y1 + 0.015, bz - 0.018), 0.008, mat_brass, verts=10)
            # Small cream unit number label plate
            bkit.add_box(f"{tag}_label", col, x0 + 0.028, x0 + 0.095, y1 + 0.006, y1 + 0.011, z0 + 0.036, z0 + 0.064, mat_label)


def build_door_surround_and_408(col, mat_green, mat_brass, mat_iron, mat_mbox, mat_util, mat_label, mat_tile=None):
    """Weathered dark-green HK Tong Lau door surround, Shot 01 right #408 tiled exterior reveal pier
    (x=+0.46..+0.68, y=-0.04..+0.24 carrying green mosaic corner, reveal brass '408', warm caged amber
    lantern sconce & rusty mailboxes), AND unoccluded Shot 06 front-face brass '408', hooded amber
    sconce & 2x2 rusty mailboxes on pier (x=+0.94)!"""
    dw = L.DOOR["w"] / 2.0  # 0.46
    dh = L.DOOR["h"]        # 2.08
    lz = L.STOOP["landing_z"]

    # Weathered dark heritage forest-green HK door casing on left (-X) & slim inner frame on right (+X)
    bkit.add_box("FACADE_dsur_L_main", col, -dw - 0.072, -dw, -0.02, 0.088, lz, dh + 0.08, mat_green, bevel=0.005)
    bkit.add_box("FACADE_dsur_L_inner", col, -dw - 0.026, -dw, -0.06, 0.056, lz, dh, mat_green, bevel=0.003)
    bkit.add_box("FACADE_dsur_L_plinth", col, -dw - 0.080, -dw + 0.004, -0.02, 0.098, lz, lz + 0.22, mat_green, bevel=0.004)
    # Right side inner door stop sits flush at y=-0.06..0.00 so the #408 green-mosaic tiled reveal pier cleanly wraps y=-0.04..+0.24!
    bkit.add_box("FACADE_dsur_R_inner", col, dw, dw + 0.024, -0.06, -0.02, lz, dh, mat_green, bevel=0.003)

    # Simple stepped Tong Lau door header beam
    bkit.add_box("FACADE_dsur_header", col, -dw - 0.085, dw + 0.085, -0.04, 0.098, dh, dh + 0.11, mat_green, bevel=0.005)
    bkit.add_box("FACADE_dsur_drip", col, -dw - 0.11, dw + 0.11, -0.02, 0.128, dh + 0.105, dh + 0.155, mat_green, bevel=0.005)

    # Richly glowing warm amber (2300K) frosted bulkhead cage glass (shared between Shot 01 reveal lantern & Shot 06 sconce!)
    mat_sconce_glass = bpy.data.materials.new("FACADE_sconce_lantern_glass")
    nt_g = mat_sconce_glass.node_tree
    nt_g.nodes.clear()
    out_g = nt_g.nodes.new("ShaderNodeOutputMaterial")
    lp_g = nt_g.nodes.new("ShaderNodeLightPath")
    tr_g = nt_g.nodes.new("ShaderNodeBsdfTransparent")
    tr_g.inputs["Color"].default_value = (1.0, 0.78, 0.42, 1.0)
    em_g = nt_g.nodes.new("ShaderNodeEmission")
    em_g.inputs["Color"].default_value = (1.0, 0.44, 0.08, 1.0)
    em_g.inputs["Strength"].default_value = 4.2
    lw_g = nt_g.nodes.new("ShaderNodeLayerWeight")
    lw_g.inputs["Blend"].default_value = 0.42
    rmp_g = nt_g.nodes.new("ShaderNodeMapRange")
    rmp_g.inputs["To Min"].default_value = 0.36
    rmp_g.inputs["To Max"].default_value = 0.76
    rmp_g.clamp = True
    nt_g.links.new(lw_g.outputs["Fresnel"], rmp_g.inputs["Value"])
    mix_g = nt_g.nodes.new("ShaderNodeMixShader")
    nt_g.links.new(rmp_g.outputs["Result"], mix_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mix_g.inputs[1])
    nt_g.links.new(em_g.outputs["Emission"], mix_g.inputs[2])
    mix_gsh = nt_g.nodes.new("ShaderNodeMixShader")
    nt_g.links.new(lp_g.outputs["Is Shadow Ray"], mix_gsh.inputs["Fac"])
    nt_g.links.new(mix_g.outputs["Shader"], mix_gsh.inputs[1])
    nt_g.links.new(tr_g.outputs["BSDF"], mix_gsh.inputs[2])
    nt_g.links.new(mix_gsh.outputs["Shader"], out_g.inputs["Surface"])

    # Warm 2300K amber incandescent filament bulb material (reused!)
    mat_bulb = bkit.make_simple_pbr(
        "FACADE_sconce_bulb_mat",
        color=(1.0, 0.56, 0.16),
        rough=0.14,
        emit=(1.0, 0.46, 0.09),
        emit_strength=14.0,
    )

    # =========================================================================
    # ROUND 10 SHOT 01 RIGHT #408 TILED EXTERIOR REVEAL PIER (Gold 01 Match!)
    #   Positioned cleanly right beside open doorway (x=+0.46..+0.68, y=-0.04..+0.24),
    #   zero interference with walk path (x~0) or Shot 06 front 408 (at x=+0.94)!
    #   Carries weathered 2cm green mosaic corner, illuminated brass '408', warm
    #   glowing caged amber oval lantern sconce & exterior rusty 2x2 mailboxes!
    # =========================================================================
    pier_mat = mat_tile if mat_tile is not None else mat_green
    bkit.add_box("FACADE_pier408_body", col, +0.496, +0.716, -0.040, +0.235, lz, dh + 0.16, pier_mat, bevel=0.006)
    bkit.add_box("FACADE_pier408_cap", col, +0.492, +0.724, -0.042, +0.242, dh + 0.15, dh + 0.21, mat_green, bevel=0.004)

    # Reveal-face tarnished 3D brass '408' numerals (tucked cleanly at y=+0.055 inside reveal so Shot 01 shows it crisp while Shot 06 sees ONLY front 408!)
    _font_to_mesh_obj(
        "FACADE_408_rev_numerals", col, "408", size=0.074,
        loc=(+0.489, +0.122, 1.625),
        rot_euler=Euler((math.pi / 2.0, 0.0, -math.pi / 2.0), "XYZ"),
        mat=mat_brass, extrude=0.007, bevel_depth=0.0018, space_character=1.06,
    )

    # Reveal-face warm glowing caged amber oval lantern sconce directly ABOVE reveal '408' (x=+0.491, y=+0.085, z=1.785)!
    rl_y, rl_z = +0.085, 1.785
    bkit.add_box("FACADE_rev_sconce_base", col, +0.480, +0.498, rl_y - 0.036, rl_y + 0.036, rl_z - 0.068, rl_z + 0.068, mat_iron, bevel=0.004)
    # Glowing frosted amber oval glass lantern dome
    bm_rg = bmesh.new()
    bmesh.ops.create_uvsphere(bm_rg, u_segments=16, v_segments=12, radius=1.0)
    for v in bm_rg.verts:
        v.co.x = +0.480 - abs(v.co.x) * 0.044
        v.co.y = rl_y + v.co.y * 0.035
        v.co.z = rl_z + v.co.z * 0.062
    me_rg = bpy.data.meshes.new("FACADE_rev_sconce_glass_me")
    bm_rg.to_mesh(me_rg); bm_rg.free()
    for p in me_rg.polygons:
        p.use_smooth = True
    me_rg.materials.append(mat_sconce_glass)
    col.objects.link(bpy.data.objects.new("FACADE_rev_sconce_glass", me_rg))
    # Dark wrought-iron protective cage ribs & top rain cap over amber lantern
    bkit.add_cylinder("FACADE_rev_sconce_cap", col, (+0.468, rl_y, rl_z + 0.064), 0.036, 0.015, mat_iron, verts=14)
    bkit.add_cylinder("FACADE_rev_sconce_bot", col, (+0.468, rl_y, rl_z - 0.064), 0.034, 0.014, mat_iron, verts=14)
    for ci_r, ang_r in enumerate((-55.0, -18.0, +18.0, +55.0)):
        ar = math.radians(ang_r)
        cx_c = +0.480 - math.cos(ar) * 0.048
        cy_c = rl_y + math.sin(ar) * 0.038
        add_beam(f"FACADE_rev_sc_rib_{ci_r}", col, (cx_c, cy_c, rl_z - 0.064), (cx_c, cy_c, rl_z + 0.064), 0.0032, mat_iron, verts=6)
    for cz_r in (rl_z - 0.024, rl_z + 0.024):
        pts_hr = [
            (+0.480 - math.cos(math.radians(a)) * 0.048, rl_y + math.sin(math.radians(a)) * 0.038, cz_r)
            for a in (-70, -45, -20, 0, 20, 45, 70)
        ]
        bkit.add_neon_tube_path(f"FACADE_rev_sc_band_{int(cz_r*100)}", col, pts_hr, radius=0.0032, mat=mat_iron, cyclic=False)
    # Physical glowing reveal bulb inside caged lantern (Round 12: FACADE_rev_sconce_light REMOVED — LIGHT owns EntrySconce; FACADE lights = 0!)
    bkit.add_cylinder("FACADE_rev_sconce_bulb", col, (+0.466, rl_y, rl_z), 0.014, 0.036, mat_bulb, verts=10)

    # Reveal-face slim 2x2 rusty weathered exterior mailboxes directly BELOW reveal '408' (y=+0.005..+0.215, z=1.22..1.55)!
    rmb_y0, rmb_y1 = +0.005, +0.215
    rmb_z0, rmb_z1 = 1.22, 1.55
    bkit.add_box("FACADE_rev_mbox_back", col, +0.488, +0.497, rmb_y0 - 0.006, rmb_y1 + 0.006, rmb_z0 - 0.006, rmb_z1 + 0.006, mat_iron)
    rw_m = (rmb_y1 - rmb_y0 - 0.008) * 0.5
    rh_m = (rmb_z1 - rmb_z0 - 0.008) * 0.5
    for rr in range(2):
        for cc in range(2):
            ry0 = rmb_y0 + cc * (rw_m + 0.008)
            ry1 = ry0 + rw_m
            rz0 = rmb_z0 + rr * (rh_m + 0.008)
            rz1 = rz0 + rh_m
            tag_r = f"FACADE_rev_mbox_{rr}_{cc}"
            bkit.add_box(f"{tag_r}_b", col, +0.458, +0.491, ry0, ry1, rz0, rz1, mat_mbox, bevel=0.002)
            bkit.add_box(f"{tag_r}_d", col, +0.454, +0.460, ry0 + 0.005, ry1 - 0.005, rz0 + 0.005, rz1 - 0.005, mat_util, bevel=0.001)
            bkit.add_box(f"{tag_r}_s", col, +0.451, +0.456, ry0 + 0.012, ry1 - 0.012, rz1 - 0.028, rz1 - 0.017, mat_iron)
            bkit.add_box(f"{tag_r}_l", col, +0.452, +0.456, ry0 + 0.014, ry0 + 0.056, rz0 + 0.024, rz0 + 0.044, mat_label)
            add_beam(f"{tag_r}_k", col, (+0.451, ry1 - 0.014, (rz0 + rz1) * 0.5), (+0.458, ry1 - 0.014, (rz0 + rz1) * 0.5), 0.0045, mat_brass, verts=8)

    # =========================================================================
    # SHOT 06 HERO FRONT-FACE '408', HOODED CAGED AMBER SCONCE & 2x2 MAILBOXES
    #   Shifted cleanly to px_408=+0.94 so the Shot 01 reveal pier (x=+0.46..+0.68)
    #   causes ZERO occlusion from Shot 06 camera (-4.10, 5.40)!
    # =========================================================================
    px_408 = +0.94
    _font_to_mesh_obj(
        "FACADE_408_numerals", col, "408", size=0.242,
        loc=(px_408, 0.060, 1.66),
        rot_euler=Euler((math.pi / 2.0, 0.0, math.pi), "XYZ"),
        mat=mat_brass, extrude=0.019, bevel_depth=0.0042, space_character=1.05,
    )

    # 4 stacked weathered dark-grey metal apartment mailboxes (2x2 bank) mounted crisply on front pier (x=+0.77..+1.11, z=1.02..1.48)!
    mb_cx, mb_cz = px_408, 1.25
    mb_w, mb_h, mb_d = 0.160, 0.210, 0.080
    mb_gap = 0.010
    tot_mb_w = 2 * mb_w + mb_gap + 0.014
    tot_mb_h = 2 * mb_h + mb_gap + 0.014
    bkit.add_box("FACADE_ext_mbox_back", col, mb_cx - tot_mb_w * 0.5, mb_cx + tot_mb_w * 0.5, 0.036, 0.048, mb_cz - tot_mb_h * 0.5, mb_cz + tot_mb_h * 0.5, mat_iron)
    bkit.add_box("FACADE_ext_mbox_hood", col, mb_cx - tot_mb_w * 0.5 - 0.006, mb_cx + tot_mb_w * 0.5 + 0.006, 0.036, 0.048 + mb_d + 0.016, mb_cz + tot_mb_h * 0.5 - 0.006, mb_cz + tot_mb_h * 0.5 + 0.010, mat_mbox, bevel=0.002)
    for row_m in range(2):
        for col_m in range(2):
            bx = mb_cx + (col_m - 0.5) * (mb_w + mb_gap)
            bz = mb_cz + (0.5 - row_m) * (mb_h + mb_gap)
            mx0, mx1 = bx - mb_w * 0.5, bx + mb_w * 0.5
            mz0, mz1 = bz - mb_h * 0.5, bz + mb_h * 0.5
            my0, my1 = 0.046, 0.046 + mb_d
            tag_m = f"FACADE_ext_mbox_{row_m}_{col_m}"
            bkit.add_box(f"{tag_m}_body", col, mx0, mx1, my0, my1, mz0, mz1, mat_mbox, bevel=0.003)
            bkit.add_box(f"{tag_m}_door", col, mx0 + 0.007, mx1 - 0.007, my1 - 0.003, my1 + 0.007, mz0 + 0.007, mz1 - 0.007, mat_util, bevel=0.002)
            bkit.add_box(f"{tag_m}_slot", col, mx0 + 0.020, mx1 - 0.020, my1 + 0.005, my1 + 0.011, mz1 - 0.040, mz1 - 0.024, mat_iron)
            bkit.add_box(f"{tag_m}_flap", col, mx0 + 0.018, mx1 - 0.018, my1 + 0.007, my1 + 0.019, mz1 - 0.026, mz1 - 0.018, mat_mbox, bevel=0.001)
            add_beam(f"{tag_m}_lock", col, (mx1 - 0.024, my1 + 0.004, bz - 0.016), (mx1 - 0.024, my1 + 0.014, bz - 0.016), 0.007, mat_brass, verts=8)
            bkit.add_box(f"{tag_m}_lbl", col, mx0 + 0.022, mx0 + 0.080, my1 + 0.005, my1 + 0.010, mz0 + 0.032, mz0 + 0.058, mat_label)
    add_beam("FACADE_util_conduit", col, (mb_cx + 0.14, 0.056, 0.02), (mb_cx + 0.14, 0.056, 1.02), 0.009, mat_iron, verts=8)

    # LARGER richly glowing warm amber (2300K) glass bulkhead cage sconce directly ABOVE '408' (x=+0.94, z=2.13)!
    _, sconce_objs = append_selected_ph(
        "industrial_caged_sconce",
        {"industrial_caged_sconce_a"},
        "FACADE_sconce",
        col,
        location=(px_408, 0.044, 2.13),
        rotation=(math.pi, 0.0, 0.0),
        scale=(1.22, 1.22, 1.22),
        zero_local=True,
    )
    # Classic vintage weathered iron flared dome shade hood crowning the larger bulkhead cage sconce!
    bm_hd = bmesh.new()
    bmesh.ops.create_cone(
        bm_hd, cap_ends=True, cap_tris=False, segments=24,
        radius1=0.185, radius2=0.068, depth=0.082,
    )
    me_hd = bpy.data.meshes.new("FACADE_sconce_hood_me")
    bm_hd.to_mesh(me_hd)
    bm_hd.free()
    for p in me_hd.polygons:
        p.use_smooth = True
    me_hd.materials.append(mat_iron)
    ob_hd = bpy.data.objects.new("FACADE_sconce_hood", me_hd)
    ob_hd.location = (px_408, 0.205, 2.055)
    col.objects.link(ob_hd)

    bpy.context.view_layer.update()
    for so in sconce_objs:
        if so.type != "MESH":
            continue
        bm_s = bmesh.new()
        bm_s.from_mesh(so.data)
        bm_s.verts.ensure_lookup_table()
        vis_s = set()
        globe_verts = set()
        for v in bm_s.verts:
            if v.index in vis_s:
                continue
            stack = [v]; comp = []
            vis_s.add(v.index)
            while stack:
                cur = stack.pop(); comp.append(cur)
                for e in cur.link_edges:
                    ov = e.other_vert(cur)
                    if ov.index not in vis_s:
                        vis_s.add(ov.index); stack.append(ov)
            wpts = [so.matrix_world @ u.co for u in comp]
            z0_i = min(p.z for p in wpts)
            z1_i = max(p.z for p in wpts)
            wx_i = max(p.x for p in wpts) - min(p.x for p in wpts)
            if 180 <= len(comp) <= 400 and (z1_i - z0_i) > 0.12 and wx_i < 0.135:
                globe_verts.update(u.index for u in comp)
        if globe_verts:
            so.data.materials.append(mat_sconce_glass)
            glass_slot = len(so.data.materials) - 1
            for f in bm_s.faces:
                if all(v.index in globe_verts for v in f.verts):
                    f.material_index = glass_slot
            bm_s.to_mesh(so.data)
        bm_s.free()

    bm_blb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_blb, u_segments=18, v_segments=12, radius=0.038)
    bmesh.ops.scale(bm_blb, vec=(1.0, 1.0, 1.32), verts=bm_blb.verts)
    me_blb = bpy.data.meshes.new("FACADE_sconce_bulb_me")
    bm_blb.to_mesh(me_blb); bm_blb.free()
    for p in me_blb.polygons:
        p.use_smooth = True
    me_blb.materials.append(mat_bulb)
    bulb = bpy.data.objects.new("FACADE_sconce_bulb", me_blb)
    bulb.location = (px_408, 0.205, 1.945)
    bulb.visible_glossy = False
    col.objects.link(bulb)
    # Round 12: ZERO lights in FACADE — LIGHT.blend is the single authoritative owner of LIGHT_EntrySconce!


def build_pvc_pipe_run(col, prefix, pts, radius, mat_pvc, mat_iron, strap_zs=()):
    """Build a multi-segment dirty weathered grey PVC exterior drainpipe with elbow collars & steel wall straps."""
    for i in range(len(pts) - 1):
        add_beam(f"{prefix}_seg_{i}", col, pts[i], pts[i + 1], radius, mat_pvc, verts=14)
        if i > 0:
            # Thick PVC socket elbow collar at bend
            p = Vector(pts[i])
            d1 = (Vector(pts[i + 1]) - p).normalized()
            add_beam(f"{prefix}_elb_{i}", col, p - d1 * 0.035, p + d1 * 0.055, radius * 1.24, mat_pvc, verts=14)
    # Periodic PVC coupling rings & steel wall clamp straps along vertical segments
    for si, (sx, sy, sz) in enumerate(strap_zs):
        add_beam(f"{prefix}_cpl_{si}", col, (sx, sy, sz - 0.03), (sx, sy, sz + 0.03), radius * 1.20, mat_pvc, verts=14)
        bkit.add_box(f"{prefix}_strap_{si}", col, sx - radius * 1.55, sx + radius * 1.55, 0.0, sy + radius * 1.18, sz - 0.016, sz + 0.016, mat_iron)


def build_hk_cantilever_sign(
    col, prefix, x_ctr, y0, y1, z0, z1, thickness,
    mat_case, mat_face, mat_rust, mat_cable,
    border_neon_mat=None, under_batten_mat=None,
    wall_anchor_x_offset=0.0,
):
    """Build a realistic cantilevered Hong Kong neon/lightbox sign projecting from y=0.0:
    - Weathered dark folded steel box with recessed perimeter lip
    - Dual left-to-right readable graphic faces on BOTH -X and +X sides
    - Optional 3D bent glass neon border tubes mounted on dark stand-offs 45mm off BOTH faces
    - Optional under-box daylight-white fluorescent batten tube & reflector hood
    - Dramatic 3D rusted steel I-beam trusses, diagonal X-braces, wall anchor plates, stay rods & sagging cables
    """
    hx = thickness * 0.5
    # Main folded steel sign case + slightly proud perimeter frame lip
    bkit.add_box(f"{prefix}_case", col, x_ctr - hx, x_ctr + hx, y0, y1, z0, z1, mat_case, bevel=0.008)
    lip = 0.022
    lip_boxes = [
        (x_ctr - hx - 0.014, x_ctr + hx + 0.014, y0 - 0.01, y1 + 0.01, z1 - lip, z1 + 0.012),
        (x_ctr - hx - 0.014, x_ctr + hx + 0.014, y0 - 0.01, y1 + 0.01, z0 - 0.012, z0 + lip),
        (x_ctr - hx - 0.014, x_ctr + hx + 0.014, y0 - 0.01, y0 + lip, z0, z1),
        (x_ctr - hx - 0.014, x_ctr + hx + 0.014, y1 - lip, y1 + 0.01, z0, z1),
    ]
    add_boxes_batch(f"{prefix}_lip", col, lip_boxes, mat_rust)

    # Dual readable faces on -X and +X!
    add_sign_quad_x(f"{prefix}_face_negx", col, x_ctr - hx - 0.004, y0 + lip, y1 - lip, z0 + lip, z1 - lip, True, mat_face)
    add_sign_quad_x(f"{prefix}_face_posx", col, x_ctr + hx + 0.004, y0 + lip, y1 - lip, z0 + lip, z1 - lip, False, mat_face)

    # Real 3D bent glass neon border tubes on dark stand-offs (44mm off both faces!)
    if border_neon_mat is not None:
        ins = 0.045
        for side, sx_tube, sx_base in (("negx", x_ctr - hx - 0.044, x_ctr - hx), ("posx", x_ctr + hx + 0.044, x_ctr + hx)):
            # Perimeter neon border tube (slightly open at one corner for dark electrode return!)
            pts = [
                (sx_tube, y0 + ins, z0 + ins),
                (sx_tube, y1 - ins, z0 + ins),
                (sx_tube, y1 - ins, z1 - ins),
                (sx_tube, y0 + ins, z1 - ins),
                (sx_tube, y0 + ins, z0 + ins + 0.06),
            ]
            bkit.add_neon_tube_path(f"{prefix}_neon_{side}", col, pts, radius=0.013, mat=border_neon_mat, cyclic=False)
            # Dark stand-off pins connecting tube to steel box
            pins = []
            for py in (y0 + ins + 0.15, 0.5 * (y0 + y1), y1 - ins - 0.15):
                for pz in (z0 + ins, z1 - ins):
                    pins.append((min(sx_base, sx_tube), max(sx_base, sx_tube), py - 0.005, py + 0.005, pz - 0.005, pz + 0.005))
            add_boxes_batch(f"{prefix}_standoffs_{side}", col, pins, mat_cable)

    # Under-box glowing daylight-white fluorescent batten tube & metal reflector (like 明華賓館 in 06!)
    if under_batten_mat is not None:
        by0 = y0 + (y1 - y0) * 0.18
        by1 = y1 - (y1 - y0) * 0.18
        bz = z0 - 0.065
        bkit.add_box(f"{prefix}_batten_hood", col, x_ctr - 0.055, x_ctr + 0.055, by0 - 0.04, by1 + 0.04, bz + 0.020, z0 - 0.006, mat_rust, bevel=0.003)
        add_beam(f"{prefix}_batten_tube", col, (x_ctr, by0, bz), (x_ctr, by1, bz), 0.018, under_batten_mat, verts=12)

    # --- 3D RUSTED STEEL CANTILEVER TRUSS SYSTEM BOLTED TO BUILDING WALL (y = 0.0) ---
    # Wall anchor plates at top and bottom truss chords
    ax = x_ctr + wall_anchor_x_offset
    for wz in (z0 - 0.08, z1 + 0.06):
        bkit.add_box(f"{prefix}_wallplate_{wz:.2f}", col, x_ctr - 0.18, x_ctr + 0.18, 0.0, 0.024, wz - 0.10, wz + 0.10, mat_rust, bevel=0.003)
        if abs(wall_anchor_x_offset) > 0.15:
            bkit.add_box(f"{prefix}_wallplate_off_{wz:.2f}", col, ax - 0.14, ax + 0.14, 0.0, 0.024, wz - 0.10, wz + 0.10, mat_rust, bevel=0.003)

    # Paired horizontal steel I-beam chords from wall (y=0.0) to outer tip of sign (y1)
    for dx_c in (-hx - 0.028, hx + 0.028):
        add_rect_beam(f"{prefix}_chord_bot_{dx_c:.2f}", col, (x_ctr + dx_c, 0.0, z0 - 0.03), (x_ctr + dx_c, y1 + 0.04, z0 - 0.03), 0.034, 0.042, mat_rust)
        add_rect_beam(f"{prefix}_chord_top_{dx_c:.2f}", col, (x_ctr + dx_c, 0.0, z1 + 0.03), (x_ctr + dx_c, y1 + 0.04, z1 + 0.03), 0.034, 0.042, mat_rust)

    # Triangular diagonal wall struts & X-bracing between wall (y=0) and sign rear (y0 + 0.5)
    add_rect_beam(f"{prefix}_diag_low_1", col, (x_ctr - hx, 0.01, z0 - 0.48), (x_ctr - hx, y0 + 0.45, z0 - 0.03), 0.032, 0.032, mat_rust)
    add_rect_beam(f"{prefix}_diag_low_2", col, (x_ctr + hx, 0.01, z0 - 0.48), (x_ctr + hx, y0 + 0.45, z0 - 0.03), 0.032, 0.032, mat_rust)
    # Upper diagonal tension stay rods from wall above sign out toward outer sign tip!
    add_beam(f"{prefix}_stay_1", col, (x_ctr - 0.25, 0.01, z1 + 0.95), (x_ctr - hx, y1 - 0.22, z1 + 0.03), 0.014, mat_rust, verts=8)
    add_beam(f"{prefix}_stay_2", col, (x_ctr + 0.25, 0.01, z1 + 0.95), (x_ctr + hx, y1 - 0.22, z1 + 0.03), 0.014, mat_rust, verts=8)

    # Dramatic angled lateral steel truss right above doorway (for hero Ming Wah sign!)
    if abs(wall_anchor_x_offset) > 0.15:
        # Angled lateral truss connecting wall at ax (right above our doorway!) to sign side!
        add_rect_beam(f"{prefix}_lat_top", col, (ax, 0.01, z1 - 0.12), (x_ctr - hx, y0 + 0.55, z1 - 0.12), 0.038, 0.044, mat_rust)
        add_rect_beam(f"{prefix}_lat_bot", col, (ax, 0.01, z0 - 0.30), (x_ctr - hx, y0 + 0.55, z0 - 0.04), 0.038, 0.044, mat_rust)
        add_rect_beam(f"{prefix}_lat_x1", col, (ax, 0.01, z0 - 0.30), (x_ctr - hx, y0 + 0.55, z1 - 0.12), 0.026, 0.026, mat_rust)
        add_rect_beam(f"{prefix}_lat_x2", col, (ax, 0.01, z1 - 0.12), (x_ctr - hx, y0 + 0.55, z0 - 0.04), 0.026, 0.026, mat_rust)
        # Vertical truss post at midspan
        mx = 0.5 * (ax + x_ctr - hx)
        my = 0.5 * (0.01 + y0 + 0.55)
        add_rect_beam(f"{prefix}_lat_midv", col, (mx, my, z0 - 0.17), (mx, my, z1 - 0.12), 0.028, 0.028, mat_rust)

    # Sagging black insulated power feed cable from wall to sign box
    c_pts = []
    for k in range(7):
        t = k / 6.0
        cy = 0.02 + (y0 + 0.12) * t
        cz = (z0 + 0.15) - 0.14 * math.sin(math.pi * t)
        cx = x_ctr - hx - 0.03 - 0.05 * math.sin(math.pi * t)
        c_pts.append((cx, cy, cz))
    bkit.add_neon_tube_path(f"{prefix}_cable", col, c_pts, radius=0.010, mat=mat_cable, cyclic=False)


def _add_oriented_box(name, col, p0_xy, p1_xy, z0, z1, thickness, mat):
    """Create a 3D oriented box spanning plan segment p0_xy -> p1_xy, height z0..z1, thickness perpendicular."""
    a = Vector((p0_xy[0], p0_xy[1], 0.0))
    b = Vector((p1_xy[0], p1_xy[1], 0.0))
    t_dir = (b - a).normalized()
    n_dir = t_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    ht = thickness * 0.5
    p_al = a - n_dir * ht; p_af = a + n_dir * ht
    p_bl = b - n_dir * ht; p_bf = b + n_dir * ht
    bm = bmesh.new()
    vs = [
        bm.verts.new((p_al.x, p_al.y, z0)), bm.verts.new((p_bl.x, p_bl.y, z0)),
        bm.verts.new((p_bf.x, p_bf.y, z0)), bm.verts.new((p_af.x, p_af.y, z0)),
        bm.verts.new((p_al.x, p_al.y, z1)), bm.verts.new((p_bl.x, p_bl.y, z1)),
        bm.verts.new((p_bf.x, p_bf.y, z1)), bm.verts.new((p_af.x, p_af.y, z1)),
    ]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([vs[i] for i in idx])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (co.x + co.y, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def _add_oriented_quad(name, col, p_left, p_right, z0, z1, mat):
    """Vertical UV-mapped quad from viewer-left p_left to viewer-right p_right, z0..z1 (left-to-right readable!)."""
    me = bpy.data.meshes.new(name + "_me")
    verts = [
        (p_left[0], p_left[1], z0),
        (p_right[0], p_right[1], z0),
        (p_right[0], p_right[1], z1),
        (p_left[0], p_left[1], z1),
    ]
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    uv[0].uv = (0, 0); uv[1].uv = (1, 0); uv[2].uv = (1, 1); uv[3].uv = (0, 1)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def build_hk_angled_sign(
    col, prefix, p_left, p_right, z0, z1, thickness,
    mat_case, mat_face, mat_rust, mat_cable, mat_iron,
    border_neon_mat=None, under_batten_mat=None,
    lat_truss_wall_x=None,
    add_bounce_lights=False,
):
    """Build a hero cantilevered HK neon/lightbox signboard angled naturally off y=0.0 so it frames
    dramatically in f1260 & f1200 with:
    - Deeply weathered folded steel box + proud rusted L-angle lip & bolted corner gussets
    - Left-to-right readable graphic face on front (+street) and rear
    - Optional 3D bent glass neon border tube on dark ceramic stand-offs (38mm off front face)
    - Optional under-box daylight-white fluorescent batten tube & rusted reflector hood
    - Heavy 3D rusted steel cantilever rear trusses, bolted steel wall anchor plates, stay rods,
      hero lateral triangulated X-truss bolted above doorway, transformer box & sagging conduit cables!
    """
    a = Vector((p_left[0], p_left[1], 0.0))
    b = Vector((p_right[0], p_right[1], 0.0))
    t_dir = (b - a).normalized()
    n_front = t_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    ht = thickness * 0.5
    lip = 0.024

    # Main folded steel sign case
    _add_oriented_box(f"{prefix}_case", col, p_left, p_right, z0, z1, thickness, mat_case)

    # Proud rusted perimeter steel angle frame (top, bottom, left, right rails)
    p_l_ext = a - t_dir * 0.014
    p_r_ext = b + t_dir * 0.014
    _add_oriented_box(f"{prefix}_lip_top", col, (p_l_ext.x, p_l_ext.y), (p_r_ext.x, p_r_ext.y), z1 - lip, z1 + 0.016, thickness + 0.028, mat_rust)
    _add_oriented_box(f"{prefix}_lip_bot", col, (p_l_ext.x, p_l_ext.y), (p_r_ext.x, p_r_ext.y), z0 - 0.016, z0 + lip, thickness + 0.028, mat_rust)
    _add_oriented_box(f"{prefix}_lip_l", col, (p_l_ext.x, p_l_ext.y), ((a + t_dir * lip).x, (a + t_dir * lip).y), z0, z1, thickness + 0.028, mat_rust)
    _add_oriented_box(f"{prefix}_lip_r", col, ((b - t_dir * lip).x, (b - t_dir * lip).y), (p_r_ext.x, p_r_ext.y), z0, z1, thickness + 0.028, mat_rust)

    # Graphic faces (front facing street/camera + rear)
    fl = a + t_dir * lip + n_front * (ht + 0.004)
    fr = b - t_dir * lip + n_front * (ht + 0.004)
    _add_oriented_quad(f"{prefix}_face_front", col, (fl.x, fl.y), (fr.x, fr.y), z0 + lip, z1 - lip, mat_face)
    bl = a + t_dir * lip - n_front * (ht + 0.004)
    br = b - t_dir * lip - n_front * (ht + 0.004)
    _add_oriented_quad(f"{prefix}_face_back", col, (br.x, br.y), (bl.x, bl.y), z0 + lip, z1 - lip, mat_face)

    # 3D bent glass neon border tube on dark ceramic stand-offs (38mm off front face!)
    if border_neon_mat is not None:
        ins = 0.042
        nl = a + t_dir * ins + n_front * (ht + 0.038)
        nr = b - t_dir * ins + n_front * (ht + 0.038)
        pts = [
            (nl.x, nl.y, z0 + ins),
            (nr.x, nr.y, z0 + ins),
            (nr.x, nr.y, z1 - ins),
            (nl.x, nl.y, z1 - ins),
            (nl.x, nl.y, z0 + ins + 0.048),
        ]
        bkit.add_neon_tube_path(f"{prefix}_neon_border", col, pts, radius=0.011, mat=border_neon_mat, cyclic=False)
        # Dark stand-off pins & electrode return boots connecting neon border to sign face
        for frac in (0.06, 0.30, 0.54, 0.78, 0.94):
            p_base = a.lerp(b, frac) + n_front * ht
            p_tip = a.lerp(b, frac) + n_front * (ht + 0.040)
            for pz in (z0 + ins, z1 - ins):
                add_beam(f"{prefix}_pin_{frac:.2f}_{pz:.2f}", col, (p_base.x, p_base.y, pz), (p_tip.x, p_tip.y, pz), 0.0045, mat_cable, verts=6)

    # Under-box glowing daylight-white fluorescent batten tube & rusted reflector hood!
    if under_batten_mat is not None:
        bl0 = a.lerp(b, 0.16)
        bl1 = a.lerp(b, 0.84)
        bz = z0 - 0.052
        _add_oriented_box(f"{prefix}_batten_hood", col, (bl0.x, bl0.y), (bl1.x, bl1.y), bz + 0.016, z0 - 0.004, 0.092, mat_rust)
        add_beam(f"{prefix}_batten_tube", col, (bl0.x, bl0.y, bz), (bl1.x, bl1.y, bz), 0.015, under_batten_mat, verts=12)
        if add_bounce_lights:
            # Subtle downward cool-white fluorescent wash onto wall & doorway below (visible_glossy=False!)
            bmid = a.lerp(b, 0.50)
            ld = bpy.data.lights.new(f"{prefix}_batten_light", "AREA")
            ld.shape = "RECTANGLE"
            ld.size = (bl1 - bl0).length * 0.85
            ld.size_y = 0.08
            ld.energy = 6.5
            ld.color = (0.90, 0.95, 0.90)
            lo = bpy.data.objects.new(f"{prefix}_batten_light", ld)
            lo.location = (bmid.x, bmid.y, bz - 0.03)
            ang_z = math.atan2(t_dir.y, t_dir.x)
            lo.rotation_euler = Euler((0.0, 0.0, ang_z), "XYZ")
            lo.visible_glossy = False
            col.objects.link(lo)

    # Round 11: Duplicate Ming Wah sign bounce lights REMOVED — LIGHT.blend owns LIGHT_HK_OwnCanopy_Ruby!

    # --- 3D RUSTED STEEL CANTILEVER BRACKETS & WALL ANCHOR PLATES WITH VISIBLE BOLTS ---
    def add_bolted_wallplate(wtag, wx, wz, pw=0.18, ph=0.16):
        bkit.add_box(f"{wtag}_plate", col, wx - pw * 0.5, wx + pw * 0.5, 0.0, 0.048, wz - ph * 0.5, wz + ph * 0.5, mat_rust, bevel=0.003)
        bolts = []
        for dx in (-pw * 0.34, +pw * 0.34):
            for dz in (-ph * 0.32, +ph * 0.32):
                bolts.append((wx + dx - 0.009, wx + dx + 0.009, 0.046, 0.062, wz + dz - 0.009, wz + dz + 0.009))
        add_boxes_batch(f"{wtag}_bolts", col, bolts, mat_iron)

    # Rear horizontal & diagonal steel struts anchoring left & right quarters of the sign box back to y=0.0
    for fi, frac in enumerate((0.14, 0.86)):
        ps = a.lerp(b, frac) - n_front * ht
        wx = ps.x
        add_bolted_wallplate(f"{prefix}_wp_top_{fi}", wx, z1 + 0.02, 0.16, 0.14)
        add_bolted_wallplate(f"{prefix}_wp_bot_{fi}", wx, z0 - 0.02, 0.16, 0.14)
        add_rect_beam(f"{prefix}_rear_top_{fi}", col, (wx, 0.01, z1 + 0.02), (ps.x, ps.y, z1 + 0.02), 0.032, 0.036, mat_rust)
        add_rect_beam(f"{prefix}_rear_bot_{fi}", col, (wx, 0.01, z0 - 0.02), (ps.x, ps.y, z0 - 0.02), 0.032, 0.036, mat_rust)
        add_rect_beam(f"{prefix}_rear_diag_{fi}", col, (wx, 0.01, z0 - 0.02), (ps.x, ps.y, z1 + 0.02), 0.022, 0.022, mat_rust)
        # Upper diagonal steel tension stay rod up to 2nd floor wall!
        add_beam(f"{prefix}_stay_{fi}", col, (wx, 0.01, z1 + 0.72), (ps.x, ps.y + 0.06, z1 + 0.02), 0.012, mat_rust, verts=8)

    # --- HERO LATERAL TRIANGULATED RUSTED STEEL TRUSS BOLTED RIGHT ABOVE DOORWAY (matches 06!) ---
    if lat_truss_wall_x is not None:
        wx_a = lat_truss_wall_x         # outer wall anchor right above doorway (e.g. x = -0.14)
        wx_b = lat_truss_wall_x + 0.44  # inner wall anchor (e.g. x = +0.30)
        z_bot_w = z0 - 0.06
        z_top_w = z1 - 0.02
        # Heavy bolted steel wall channel & anchor plates right above our 408 doorway!
        add_bolted_wallplate(f"{prefix}_lat_wp_tl", wx_a, z_top_w, 0.18, 0.16)
        add_bolted_wallplate(f"{prefix}_lat_wp_bl", wx_a, z_bot_w, 0.18, 0.16)
        bkit.add_box(f"{prefix}_lat_wall_post", col, wx_a - 0.028, wx_a + 0.028, 0.008, 0.048, z_bot_w - 0.06, z_top_w + 0.06, mat_rust, bevel=0.003)

        # Sign-side attachment points (both front & back edges of right sign face for true 3D space-frame depth!)
        p_rf = b + n_front * (ht - 0.01)
        p_rb = b - n_front * (ht - 0.01)
        p_mid = Vector((0.5 * (wx_a + p_rf.x), 0.5 * (0.03 + p_rf.y), 0.0))

        # Front chunky rusted black angle-iron X-braced cantilever bracket (bold signature silhouette in Gold 06!)
        add_rect_beam(f"{prefix}_truss_top_f", col, (wx_a, 0.03, z_top_w), (p_rf.x, p_rf.y, z_top_w), 0.044, 0.048, mat_iron)
        add_rect_beam(f"{prefix}_truss_bot_f", col, (wx_a, 0.03, z_bot_w), (p_rf.x, p_rf.y, z_bot_w), 0.044, 0.048, mat_iron)
        # Bold single-bay & mid-strut X-braced diagonal steel angle-iron cantilever!
        add_rect_beam(f"{prefix}_truss_midv", col, (p_mid.x, p_mid.y, z_bot_w), (p_mid.x, p_mid.y, z_top_w), 0.032, 0.032, mat_rust)
        add_rect_beam(f"{prefix}_truss_x1", col, (wx_a, 0.03, z_bot_w), (p_rf.x, p_rf.y, z_top_w), 0.034, 0.034, mat_iron)
        add_rect_beam(f"{prefix}_truss_x2", col, (wx_a, 0.03, z_top_w), (p_rf.x, p_rf.y, z_bot_w), 0.034, 0.034, mat_iron)
        # Rear parallel steel chord & diagonal tie into wall at wx_b for authentic 3D steel lattice!
        add_rect_beam(f"{prefix}_truss_top_b", col, (wx_b, 0.02, z_top_w), (p_rb.x, p_rb.y, z_top_w), 0.032, 0.032, mat_rust)
        add_rect_beam(f"{prefix}_truss_bot_b", col, (wx_b, 0.02, z_bot_w), (p_rb.x, p_rb.y, z_bot_w), 0.032, 0.032, mat_rust)
        add_rect_beam(f"{prefix}_truss_stay_up", col, (wx_a + 0.06, 0.02, z_top_w + 0.56), (p_rf.x, p_rf.y, z_top_w), 0.020, 0.020, mat_iron)

        # Weathered high-voltage neon transformer box bolted inside the truss + sagging conduit cables!
        bkit.add_box(f"{prefix}_xfmr_box", col, wx_b - 0.08, wx_b + 0.12, 0.01, 0.13, z_bot_w + 0.04, z_bot_w + 0.24, mat_iron, bevel=0.004)
        c1_pts = [
            (wx_b + 0.02, 0.09, z_bot_w + 0.06),
            (wx_b + 0.16, 0.16, z_bot_w - 0.04),
            (b.x + 0.04, b.y - 0.04, z0 + 0.05),
        ]
        bkit.add_neon_tube_path(f"{prefix}_conduit_1", col, c1_pts, radius=0.011, mat=mat_cable, cyclic=False)
        c2_pts = [
            (wx_a + 0.05, 0.05, z_bot_w + 0.02),
            (wx_a + 0.28, 0.11, z_bot_w - 0.07),
            (wx_b + 0.08, 0.08, z_bot_w + 0.04),
        ]
        bkit.add_neon_tube_path(f"{prefix}_conduit_2", col, c2_pts, radius=0.009, mat=mat_cable, cyclic=False)
    else:
        # Sagging insulated power cable from wall into rear of sign box
        pm = a.lerp(b, 0.65) - n_front * ht
        c_pts = [
            (pm.x, 0.02, z0 + 0.06),
            (pm.x, pm.y * 0.55, z0 - 0.06),
            (pm.x, pm.y, z0 + 0.08),
        ]
        bkit.add_neon_tube_path(f"{prefix}_cable", col, c_pts, radius=0.009, mat=mat_cable, cyclic=False)


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bkit.clear_caches()
    _AC_MESH_CACHE.clear()
    col = bkit.make_collection("FACADE")

    # --- MATERIALS (all prefixed FACADE_) ---
    mat_tile = make_hk_tile_facade_mat("FACADE_hk_mosaic_tile")
    mat_plinth = bkit.load_ph_pbr(
        "FACADE_plinth_conc", "chipped_concrete",
        uv_scale=(0.65, 0.65), color_mult=(0.46, 0.45, 0.41),
        rough_mul=0.64, bump_strength=0.68, wet=True, puddle_amount=0.35, puddle_scale=0.9,
    )
    # Round 10 DARK RAIN-DRENCHED CHIPPED GREY-CHARCOAL STONE/CONCRETE #408 ENTRY STEPS (Kills light-tan plank look!):
    #   - Value 0.08..0.16 cool neutral grey-charcoal stone (color_mult=(0.095, 0.098, 0.102), ZERO tan/wood tint!)
    #   - Heavy pitted stone aggregate bump (Strength=0.92, Voronoi rock grit + dual noise chained over chipped_concrete!)
    #   - Dark soot & moss vertical risers, cool chipped stone aggregate nosings
    #   - Glossy wet rain sheen across treads & damp risers catching amber doorway & crimson neon spill (shader_ao=0!)
    mat_stoop = bkit.load_ph_pbr(
        "FACADE_stoop_conc_wet", "chipped_concrete",
        uv_scale=(1.65, 1.65), color_mult=(0.095, 0.098, 0.102),
        rough_mul=0.72, bump_strength=0.88,
        wet=False, coat=0.42,
    )
    nt_st = mat_stoop.node_tree
    bsdf_st = nt_st.nodes["Principled BSDF"]

    g_st = nt_st.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt_st.nodes.new("ShaderNodeSeparateXYZ")
    nt_st.links.new(g_st.outputs["Normal"], sep_n.inputs["Vector"])
    sep_p = nt_st.nodes.new("ShaderNodeSeparateXYZ")
    nt_st.links.new(g_st.outputs["Position"], sep_p.inputs["Vector"])

    # Strictly flat horizontal treads (Normal.Z > 0.86) vs vertical soot/moss risers
    is_tread = nt_st.nodes.new("ShaderNodeMapRange")
    is_tread.inputs["From Min"].default_value = 0.86
    is_tread.inputs["From Max"].default_value = 0.98
    is_tread.clamp = True
    nt_st.links.new(sep_n.outputs["Z"], is_tread.inputs["Value"])

    # Chipped rough grey-stone nosing mask along step edges
    nosing_masks = []
    for ny_c, nz_c in ((1.15, -0.06), (1.48, -0.21), (1.73, -0.36)):
        dy = nt_st.nodes.new("ShaderNodeMath"); dy.operation = "SUBTRACT"; dy.inputs[1].default_value = ny_c
        nt_st.links.new(sep_p.outputs["Y"], dy.inputs[0])
        ady = nt_st.nodes.new("ShaderNodeMath"); ady.operation = "ABSOLUTE"; nt_st.links.new(dy.outputs["Value"], ady.inputs[0])
        my = nt_st.nodes.new("ShaderNodeMapRange"); my.inputs["From Min"].default_value = 0.0; my.inputs["From Max"].default_value = 0.068; my.inputs["To Min"].default_value = 1.0; my.inputs["To Max"].default_value = 0.0; my.clamp = True
        nt_st.links.new(ady.outputs["Value"], my.inputs["Value"])
        dz = nt_st.nodes.new("ShaderNodeMath"); dz.operation = "SUBTRACT"; dz.inputs[1].default_value = nz_c
        nt_st.links.new(sep_p.outputs["Z"], dz.inputs[0])
        adz = nt_st.nodes.new("ShaderNodeMath"); adz.operation = "ABSOLUTE"; nt_st.links.new(dz.outputs["Value"], adz.inputs[0])
        mz = nt_st.nodes.new("ShaderNodeMapRange"); mz.inputs["From Min"].default_value = 0.0; mz.inputs["From Max"].default_value = 0.036; mz.inputs["To Min"].default_value = 1.0; mz.inputs["To Max"].default_value = 0.0; mz.clamp = True
        nt_st.links.new(adz.outputs["Value"], mz.inputs["Value"])
        mm = nt_st.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.use_clamp = True
        nt_st.links.new(my.outputs["Result"], mm.inputs[0]); nt_st.links.new(mz.outputs["Result"], mm.inputs[1])
        nosing_masks.append(mm.outputs["Value"])
    nose_m0 = nt_st.nodes.new("ShaderNodeMath"); nose_m0.operation = "MAXIMUM"; nose_m0.use_clamp = True
    nt_st.links.new(nosing_masks[0], nose_m0.inputs[0]); nt_st.links.new(nosing_masks[1], nose_m0.inputs[1])
    nose_mask = nt_st.nodes.new("ShaderNodeMath"); nose_mask.operation = "MAXIMUM"; nose_mask.use_clamp = True
    nt_st.links.new(nose_m0.outputs["Value"], nose_mask.inputs[0]); nt_st.links.new(nosing_masks[2], nose_mask.inputs[1])

    # Smooth realistic wet concrete sheen across treads (Round 12: kills jagged foil-like mirror puddle cutouts!)
    ns_pud = nt_st.nodes.new("ShaderNodeTexNoise")
    ns_pud.inputs["Scale"].default_value = 2.0
    ns_pud.inputs["Detail"].default_value = 4.0
    ns_pud.inputs["Roughness"].default_value = 0.45
    nt_st.links.new(g_st.outputs["Position"], ns_pud.inputs["Vector"])
    pud_mask = nt_st.nodes.new("ShaderNodeMapRange")
    pud_mask.inputs["From Min"].default_value = 0.22
    pud_mask.inputs["From Max"].default_value = 0.82
    pud_mask.inputs["To Min"].default_value = 0.20
    pud_mask.inputs["To Max"].default_value = 0.72
    pud_mask.clamp = True
    nt_st.links.new(ns_pud.outputs["Fac"], pud_mask.inputs["Value"])

    tread_pud = nt_st.nodes.new("ShaderNodeMath"); tread_pud.operation = "MULTIPLY"; tread_pud.use_clamp = True
    nt_st.links.new(is_tread.outputs["Result"], tread_pud.inputs[0])
    nt_st.links.new(pud_mask.outputs["Result"], tread_pud.inputs[1])

    # Tactile concrete stone aggregate micro-bump (Strength=0.46 — crisp concrete grit, ZERO crumpled aluminum foil!)
    vor_st = nt_st.nodes.new("ShaderNodeTexVoronoi")
    vor_st.inputs["Scale"].default_value = 48.0
    vor_st.inputs["Randomness"].default_value = 0.92
    nt_st.links.new(g_st.outputs["Position"], vor_st.inputs["Vector"])

    ns_agg1 = nt_st.nodes.new("ShaderNodeTexNoise")
    ns_agg1.inputs["Scale"].default_value = 72.0
    ns_agg1.inputs["Detail"].default_value = 10.0
    ns_agg1.inputs["Roughness"].default_value = 0.72
    nt_st.links.new(g_st.outputs["Position"], ns_agg1.inputs["Vector"])

    ns_agg2 = nt_st.nodes.new("ShaderNodeTexNoise")
    ns_agg2.inputs["Scale"].default_value = 165.0
    ns_agg2.inputs["Detail"].default_value = 8.0
    ns_agg2.inputs["Roughness"].default_value = 0.74
    nt_st.links.new(g_st.outputs["Position"], ns_agg2.inputs["Vector"])

    agg_a = nt_st.nodes.new("ShaderNodeMath"); agg_a.operation = "MULTIPLY_ADD"
    agg_a.inputs[1].default_value = 0.55
    nt_st.links.new(ns_agg1.outputs["Fac"], agg_a.inputs[0])
    vor_w = nt_st.nodes.new("ShaderNodeMath"); vor_w.operation = "MULTIPLY"; vor_w.inputs[1].default_value = 0.45
    nt_st.links.new(vor_st.outputs["Distance"], vor_w.inputs[0])
    nt_st.links.new(vor_w.outputs["Value"], agg_a.inputs[2])

    agg_comb = nt_st.nodes.new("ShaderNodeMath"); agg_comb.operation = "MULTIPLY_ADD"
    agg_comb.inputs[1].default_value = 0.72
    nt_st.links.new(agg_a.outputs["Value"], agg_comb.inputs[0])
    agg2_w = nt_st.nodes.new("ShaderNodeMath"); agg2_w.operation = "MULTIPLY"; agg2_w.inputs[1].default_value = 0.28
    nt_st.links.new(ns_agg2.outputs["Fac"], agg2_w.inputs[0])
    nt_st.links.new(agg2_w.outputs["Value"], agg_comb.inputs[2])

    bmp_agg = nt_st.nodes.new("ShaderNodeBump")
    bmp_agg.inputs["Strength"].default_value = 0.46
    bmp_agg.inputs["Distance"].default_value = 0.0040
    nt_st.links.new(agg_comb.outputs["Value"], bmp_agg.inputs["Height"])
    if bsdf_st.inputs["Normal"].links:
        prev_nor = bsdf_st.inputs["Normal"].links[0].from_socket
        nt_st.links.remove(bsdf_st.inputs["Normal"].links[0])
        nt_st.links.new(prev_nor, bmp_agg.inputs["Normal"])
    nt_st.links.new(bmp_agg.outputs["Normal"], bsdf_st.inputs["Normal"])

    # Realistic damp dark concrete Roughness (0.28..0.52 on treads, 0.48..0.66 on risers — NO mirror cutouts!)
    if bsdf_st.inputs["Roughness"].links:
        nt_st.links.remove(bsdf_st.inputs["Roughness"].links[0])
    r_base_conc = nt_st.nodes.new("ShaderNodeMapRange")
    r_base_conc.inputs["From Min"].default_value = 0.22
    r_base_conc.inputs["From Max"].default_value = 0.78
    r_base_conc.inputs["To Min"].default_value = 0.36
    r_base_conc.inputs["To Max"].default_value = 0.54
    r_base_conc.clamp = True
    nt_st.links.new(agg_comb.outputs["Value"], r_base_conc.inputs["Value"])

    riser_add = nt_st.nodes.new("ShaderNodeMapRange")
    riser_add.inputs["From Min"].default_value = 0.0
    riser_add.inputs["From Max"].default_value = 1.0
    riser_add.inputs["To Min"].default_value = 0.12
    riser_add.inputs["To Max"].default_value = 0.0
    riser_add.clamp = True
    nt_st.links.new(is_tread.outputs["Result"], riser_add.inputs["Value"])

    r_dry = nt_st.nodes.new("ShaderNodeMath"); r_dry.operation = "ADD"; r_dry.use_clamp = True
    nt_st.links.new(r_base_conc.outputs["Result"], r_dry.inputs[0])
    nt_st.links.new(riser_add.outputs["Result"], r_dry.inputs[1])

    r_final_st = nt_st.nodes.new("ShaderNodeMix"); r_final_st.data_type = "FLOAT"
    nt_st.links.new(tread_pud.outputs["Value"], r_final_st.inputs["Factor"])
    nt_st.links.new(r_dry.outputs["Value"], r_final_st.inputs[2])
    r_final_st.inputs[3].default_value = 0.28  # smooth realistic wet concrete sheen
    nt_st.links.new(r_final_st.outputs[0], bsdf_st.inputs["Roughness"])

    # Smooth realistic dark wet concrete clearcoat (Coat Weight 0.20..0.44, Coat Roughness 0.20..0.34!)
    if "Coat Weight" in bsdf_st.inputs:
        rmp_cw_st = nt_st.nodes.new("ShaderNodeMapRange")
        rmp_cw_st.inputs["From Min"].default_value = 0.0
        rmp_cw_st.inputs["From Max"].default_value = 1.0
        rmp_cw_st.inputs["To Min"].default_value = 0.20
        rmp_cw_st.inputs["To Max"].default_value = 0.44
        rmp_cw_st.clamp = True
        nt_st.links.new(tread_pud.outputs["Value"], rmp_cw_st.inputs["Value"])
        nt_st.links.new(rmp_cw_st.outputs["Result"], bsdf_st.inputs["Coat Weight"])

        rmp_cr_st = nt_st.nodes.new("ShaderNodeMapRange")
        rmp_cr_st.inputs["From Min"].default_value = 0.0
        rmp_cr_st.inputs["From Max"].default_value = 1.0
        rmp_cr_st.inputs["To Min"].default_value = 0.34
        rmp_cr_st.inputs["To Max"].default_value = 0.20
        rmp_cr_st.clamp = True
        nt_st.links.new(tread_pud.outputs["Value"], rmp_cr_st.inputs["Value"])
        nt_st.links.new(rmp_cr_st.outputs["Result"], bsdf_st.inputs["Coat Roughness"])

    # Dark rain-drenched charcoal-grey stone albedo (Value 0.08..0.16), dark soot/moss risers, subtle grey chipped nosings (shader_ao=0!)
    if bsdf_st.inputs["Base Color"].links:
        src_st = bsdf_st.inputs["Base Color"].links[0].from_socket
        nt_st.links.remove(bsdf_st.inputs["Base Color"].links[0])
        ns_st = nt_st.nodes.new("ShaderNodeTexNoise")
        ns_st.inputs["Scale"].default_value = 4.6
        ns_st.inputs["Detail"].default_value = 9.0
        nt_st.links.new(g_st.outputs["Position"], ns_st.inputs["Vector"])

        agg_al = nt_st.nodes.new("ShaderNodeMapRange")
        agg_al.inputs["From Min"].default_value = 0.20
        agg_al.inputs["From Max"].default_value = 0.80
        agg_al.inputs["To Min"].default_value = 0.62
        agg_al.inputs["To Max"].default_value = 1.28
        agg_al.clamp = True
        nt_st.links.new(agg_comb.outputs["Value"], agg_al.inputs["Value"])

        mix_grit = nt_st.nodes.new("ShaderNodeMix"); mix_grit.data_type = "RGBA"; mix_grit.blend_type = "MULTIPLY"
        mix_grit.inputs["Factor"].default_value = 0.88
        nt_st.links.new(src_st, mix_grit.inputs[6])
        nt_st.links.new(agg_al.outputs["Result"], mix_grit.inputs[7])

        # Vertical riser soot & damp moss mask (Normal.Z < 0.86) + organic moss patches
        is_riser = nt_st.nodes.new("ShaderNodeMath"); is_riser.operation = "SUBTRACT"; is_riser.inputs[0].default_value = 1.0; is_riser.use_clamp = True
        nt_st.links.new(is_tread.outputs["Result"], is_riser.inputs[1])

        m_rmp = nt_st.nodes.new("ShaderNodeMapRange")
        m_rmp.inputs["From Min"].default_value = 0.42
        m_rmp.inputs["From Max"].default_value = 0.72
        m_rmp.inputs["To Min"].default_value = 0.0
        m_rmp.inputs["To Max"].default_value = 0.62
        m_rmp.clamp = True
        nt_st.links.new(ns_st.outputs["Fac"], m_rmp.inputs["Value"])

        riser_soot = nt_st.nodes.new("ShaderNodeMath"); riser_soot.operation = "MULTIPLY"; riser_soot.inputs[1].default_value = 0.68; riser_soot.use_clamp = True
        nt_st.links.new(is_riser.outputs["Value"], riser_soot.inputs[0])

        moss_tot = nt_st.nodes.new("ShaderNodeMath"); moss_tot.operation = "MAXIMUM"; moss_tot.use_clamp = True
        nt_st.links.new(riser_soot.outputs["Value"], moss_tot.inputs[0])
        nt_st.links.new(m_rmp.outputs["Result"], moss_tot.inputs[1])

        mix_st = nt_st.nodes.new("ShaderNodeMix"); mix_st.data_type = "RGBA"
        mix_st.inputs[7].default_value = (0.015, 0.022, 0.014, 1.0)  # deep dark soot & damp moss on risers & crevices
        nt_st.links.new(moss_tot.outputs["Value"], mix_st.inputs["Factor"])
        nt_st.links.new(mix_grit.outputs[2], mix_st.inputs[6])

        # Cool weathered grey chipped stone aggregate along step nosing edges (NEVER warm light-tan wood!)
        mix_nose = nt_st.nodes.new("ShaderNodeMix"); mix_nose.data_type = "RGBA"
        mix_nose.inputs[7].default_value = (0.142, 0.145, 0.148, 1.0)
        nose_col_f = nt_st.nodes.new("ShaderNodeMath"); nose_col_f.operation = "MULTIPLY"; nose_col_f.inputs[1].default_value = 0.45
        nt_st.links.new(nose_mask.outputs["Value"], nose_col_f.inputs[0])
        nt_st.links.new(nose_col_f.outputs["Value"], mix_nose.inputs["Factor"])
        nt_st.links.new(mix_st.outputs[2], mix_nose.inputs[6])

        # Darken rain-soaked wet stone pockets so steps read deep wet charcoal stone (Value 0.08..0.16!)
        mix_pud_d = nt_st.nodes.new("ShaderNodeMix"); mix_pud_d.data_type = "RGBA"; mix_pud_d.blend_type = "MULTIPLY"
        nt_st.links.new(tread_pud.outputs["Value"], mix_pud_d.inputs["Factor"])
        nt_st.links.new(mix_nose.outputs[2], mix_pud_d.inputs[6])
        mix_pud_d.inputs[7].default_value = (0.64, 0.65, 0.68, 1.0)
        nt_st.links.new(mix_pud_d.outputs[2], bsdf_st.inputs["Base Color"])

    # Rich uneven weathered dark red-brown clay bricks inside eroded cavities (deeper mortar/recess relief, shader_ao=0!)
    mat_brick_3d = bpy.data.materials.new("FACADE_spall_brick_3d")
    nt_br = mat_brick_3d.node_tree
    bsdf_br = nt_br.nodes["Principled BSDF"]
    g_br = nt_br.nodes.new("ShaderNodeNewGeometry")
    sep_br = nt_br.nodes.new("ShaderNodeSeparateXYZ")
    nt_br.links.new(g_br.outputs["Position"], sep_br.inputs["Vector"])
    ns_br = nt_br.nodes.new("ShaderNodeTexNoise")
    ns_br.inputs["Scale"].default_value = 7.5
    ns_br.inputs["Detail"].default_value = 11.0
    ns_br.inputs["Roughness"].default_value = 0.78
    nt_br.links.new(g_br.outputs["Position"], ns_br.inputs["Vector"])
    ns_br2 = nt_br.nodes.new("ShaderNodeTexNoise")
    ns_br2.inputs["Scale"].default_value = 38.0
    ns_br2.inputs["Detail"].default_value = 9.0
    nt_br.links.new(g_br.outputs["Position"], ns_br2.inputs["Vector"])
    vor_br = nt_br.nodes.new("ShaderNodeTexVoronoi")
    vor_br.inputs["Scale"].default_value = 9.0
    vor_br.inputs["Randomness"].default_value = 0.55
    nt_br.links.new(g_br.outputs["Position"], vor_br.inputs["Vector"])
    mix_bc = nt_br.nodes.new("ShaderNodeMix"); mix_bc.data_type = "RGBA"
    mix_bc.inputs[6].default_value = (0.028, 0.010, 0.006, 1.0)  # deep charred dark umber-brown wet clay brick
    mix_bc.inputs[7].default_value = (0.125, 0.036, 0.016, 1.0)  # rich weathered dark red-brown clay brick (Gold 06!)
    nt_br.links.new(ns_br.outputs["Fac"], mix_bc.inputs["Factor"])
    dust_rmp = nt_br.nodes.new("ShaderNodeMapRange")
    dust_rmp.inputs["From Min"].default_value = 0.62
    dust_rmp.inputs["From Max"].default_value = 0.84
    dust_rmp.inputs["To Min"].default_value = 0.0
    dust_rmp.inputs["To Max"].default_value = 0.30
    dust_rmp.clamp = True
    nt_br.links.new(vor_br.outputs["Distance"], dust_rmp.inputs["Value"])
    mix_bdust = nt_br.nodes.new("ShaderNodeMix"); mix_bdust.data_type = "RGBA"
    mix_bdust.inputs[7].default_value = (0.15, 0.135, 0.115, 1.0)
    nt_br.links.new(dust_rmp.outputs["Result"], mix_bdust.inputs["Factor"])
    nt_br.links.new(mix_bc.outputs[2], mix_bdust.inputs[6])
    # Depth-based cavity & mortar-groove shadow darkening (replaces ShaderNodeAmbientOcclusion -> shader_ao=0!)
    depth_sh = nt_br.nodes.new("ShaderNodeMapRange")
    depth_sh.inputs["From Min"].default_value = 0.002
    depth_sh.inputs["From Max"].default_value = 0.020
    depth_sh.inputs["To Min"].default_value = 0.24
    depth_sh.inputs["To Max"].default_value = 1.00
    depth_sh.clamp = True
    nt_br.links.new(sep_br.outputs["Y"], depth_sh.inputs["Value"])
    mix_bao = nt_br.nodes.new("ShaderNodeMix"); mix_bao.data_type = "RGBA"; mix_bao.blend_type = "MULTIPLY"
    mix_bao.inputs["Factor"].default_value = 0.88
    nt_br.links.new(mix_bdust.outputs[2], mix_bao.inputs[6])
    nt_br.links.new(depth_sh.outputs["Result"], mix_bao.inputs[7])
    nt_br.links.new(mix_bao.outputs[2], bsdf_br.inputs["Base Color"])
    rmp_br_r = nt_br.nodes.new("ShaderNodeMapRange")
    rmp_br_r.inputs["To Min"].default_value = 0.62
    rmp_br_r.inputs["To Max"].default_value = 0.90
    rmp_br_r.clamp = True
    nt_br.links.new(ns_br.outputs["Fac"], rmp_br_r.inputs["Value"])
    nt_br.links.new(rmp_br_r.outputs["Result"], bsdf_br.inputs["Roughness"])
    if "Coat Weight" in bsdf_br.inputs:
        bsdf_br.inputs["Coat Weight"].default_value = 0.24
        bsdf_br.inputs["Coat Roughness"].default_value = 0.26
    bmp_br = nt_br.nodes.new("ShaderNodeBump")
    bmp_br.inputs["Strength"].default_value = 0.95
    bmp_br.inputs["Distance"].default_value = 0.008
    nt_br.links.new(ns_br2.outputs["Fac"], bmp_br.inputs["Height"])
    nt_br.links.new(bmp_br.outputs["Normal"], bsdf_br.inputs["Normal"])

    # Deeply recessed crumbling dark mortar joints inside 4cm brick cavities (deeper mortar shadow!)
    mat_mortar_3d = bkit.load_ph_pbr(
        "FACADE_spall_mortar_3d", "chipped_concrete",
        uv_scale=(2.8, 2.8), color_mult=(0.048, 0.044, 0.038),
        rough_mul=0.95, bump_strength=0.95, wet=False, coat=0.06,
    )
    # Jagged crumbled weathered pale-grey broken cement mortar rim around cavity borders!
    mat_plaster_lip = bkit.load_ph_pbr(
        "FACADE_spall_plaster_lip", "chipped_concrete",
        uv_scale=(2.4, 2.4), color_mult=(0.24, 0.235, 0.215),
        rough_mul=0.92, bump_strength=0.85, wet=False, coat=0.10,
    )
    mat_cast_iron = make_peeling_cast_iron_pipe_mat("FACADE_cast_iron_pipe")
    mat_conc_trim = bkit.load_ph_pbr(
        "FACADE_conc_trim", "brushed_concrete_03",
        uv_scale=(0.8, 0.8), color_mult=(0.48, 0.47, 0.42),
        rough_mul=0.78, bump_strength=0.58, wet=True, coat=0.22,
    )
    mat_green = bkit.load_ph_pbr(
        "FACADE_door_green_wood", "dark_wooden_planks",
        uv_scale=(1.2, 1.2), color_mult=(0.045, 0.14, 0.075),
        rough_mul=0.68, bump_strength=0.45, wet=True, coat=0.32,
    )
    mat_iron = make_weathered_iron_mat("FACADE_wrought_iron_wet")
    mat_rust = bkit.load_ph_pbr(
        "FACADE_rusted_steel", "rusty_metal_02",
        uv_scale=(1.6, 1.6), color_mult=(0.18, 0.11, 0.075),
        rough_mul=0.90, bump_strength=0.65, wet=True, coat=0.24,
    )
    mat_rust.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.60
    mat_mbox = make_weathered_mbox_mat("FACADE_mbox_weathered_metal")
    mat_util = bkit.load_ph_pbr(
        "FACADE_util_corroded_metal", "rusty_metal_02",
        uv_scale=(2.4, 2.4), color_mult=(0.13, 0.135, 0.132),
        rough_mul=0.80, bump_strength=0.45, wet=True, coat=0.25,
    )
    mat_util.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.52
    mat_ac_housing = bkit.load_ph_pbr(
        "FACADE_ac_housing_weathered", "brushed_concrete_03",
        uv_scale=(2.0, 2.0), color_mult=(0.30, 0.29, 0.26),
        rough_mul=0.76, bump_strength=0.48, wet=True, coat=0.28,
    )
    mat_ac_housing.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.28
    mat_alum = bkit.make_simple_pbr(
        "FACADE_brushed_metal",
        color=(0.34, 0.35, 0.36),
        rough=0.36, metallic=0.86, coat=0.28,
    )
    mat_galv = bkit.make_simple_pbr(
        "FACADE_galv_tray",
        color=(0.26, 0.27, 0.28),
        rough=0.45, metallic=0.76, coat=0.32,
    )
    mat_pvc = bkit.load_ph_pbr(
        "FACADE_dirty_pvc", "brushed_concrete_03",
        uv_scale=(1.6, 0.8), color_mult=(0.50, 0.50, 0.47),
        rough_mul=0.58, bump_strength=0.22, wet=True, coat=0.45,
    )
    mat_brass = bpy.data.materials.new("FACADE_brass_408")
    nt_b4 = mat_brass.node_tree
    bsdf_b4 = nt_b4.nodes["Principled BSDF"]
    g_b4 = nt_b4.nodes.new("ShaderNodeNewGeometry")
    ns_b4 = nt_b4.nodes.new("ShaderNodeTexNoise")
    ns_b4.inputs["Scale"].default_value = 24.0
    ns_b4.inputs["Detail"].default_value = 8.0
    nt_b4.links.new(g_b4.outputs["Position"], ns_b4.inputs["Vector"])
    tarn_b4 = nt_b4.nodes.new("ShaderNodeMapRange")
    tarn_b4.inputs["From Min"].default_value = 0.36
    tarn_b4.inputs["From Max"].default_value = 0.72
    tarn_b4.clamp = True
    nt_b4.links.new(ns_b4.outputs["Fac"], tarn_b4.inputs["Value"])
    mix_b4 = nt_b4.nodes.new("ShaderNodeMix"); mix_b4.data_type = "RGBA"
    mix_b4.inputs[6].default_value = (0.78, 0.56, 0.19, 1.0)  # warm burnished antique brass
    mix_b4.inputs[7].default_value = (0.28, 0.19, 0.06, 1.0)  # dark tarnished bronze patina
    nt_b4.links.new(tarn_b4.outputs["Result"], mix_b4.inputs["Factor"])
    nt_b4.links.new(mix_b4.outputs[2], bsdf_b4.inputs["Base Color"])
    bsdf_b4.inputs["Metallic"].default_value = 0.94
    rmp_b4 = nt_b4.nodes.new("ShaderNodeMapRange")
    rmp_b4.inputs["To Min"].default_value = 0.22
    rmp_b4.inputs["To Max"].default_value = 0.44
    nt_b4.links.new(tarn_b4.outputs["Result"], rmp_b4.inputs["Value"])
    nt_b4.links.new(rmp_b4.outputs["Result"], bsdf_b4.inputs["Roughness"])
    if "Coat Weight" in bsdf_b4.inputs:
        bsdf_b4.inputs["Coat Weight"].default_value = 0.32
        bsdf_b4.inputs["Coat Roughness"].default_value = 0.16
    # Aged stained dark cream paper mailbox labels (Round 12: Base Color <= 0.14, luma <= 130 under Shot 01 sconce!)
    mat_label = bpy.data.materials.new("FACADE_mbox_label")
    nt_lb = mat_label.node_tree
    bsdf_lb = nt_lb.nodes["Principled BSDF"]
    g_lb = nt_lb.nodes.new("ShaderNodeNewGeometry")
    ns_lb = nt_lb.nodes.new("ShaderNodeTexNoise")
    ns_lb.inputs["Scale"].default_value = 42.0
    ns_lb.inputs["Detail"].default_value = 6.0
    nt_lb.links.new(g_lb.outputs["Position"], ns_lb.inputs["Vector"])
    mx_lb = nt_lb.nodes.new("ShaderNodeMix"); mx_lb.data_type = "RGBA"
    mx_lb.inputs[6].default_value = (0.068, 0.056, 0.038, 1.0)  # damp stained dark aged paper
    mx_lb.inputs[7].default_value = (0.128, 0.108, 0.074, 1.0)  # aged warm paper (Base Color <= 0.14, luma <= 130!)
    nt_lb.links.new(ns_lb.outputs["Fac"], mx_lb.inputs["Factor"])
    nt_lb.links.new(mx_lb.outputs[2], bsdf_lb.inputs["Base Color"])
    bsdf_lb.inputs["Roughness"].default_value = 0.84
    bsdf_lb.inputs["Metallic"].default_value = 0.0
    mat_tape = bkit.make_simple_pbr(
        "FACADE_masking_tape",
        color=(0.66, 0.60, 0.44),
        rough=0.48, metallic=0.0, coat=0.18,
    )
    mat_cable = bkit.make_simple_pbr(
        "FACADE_black_cable",
        color=(0.018, 0.018, 0.020),
        rough=0.42, metallic=0.05, coat=0.35,
    )
    mat_glass = bkit.make_simple_pbr(
        "FACADE_win_glass",
        color=(0.015, 0.020, 0.026),
        rough=0.06, metallic=0.0, coat=0.95, ior=1.52, transmission=0.74,
    )
    mat_shutter = bkit.load_ph_pbr(
        "FACADE_roller_shutter", "rusty_metal_02",
        uv_scale=(2.2, 2.2), color_mult=(0.32, 0.34, 0.35),
        rough_mul=0.62, bump_strength=0.45, wet=True, coat=0.35,
    )
    # Warm 2600K interior lights in ~33% of upper apartment windows behind textured blinds!
    mat_win_warm = [
        make_image_emissive_mat(f"FACADE_uwin_warm_{i}", f"facade_win_warm_{i}.png", strength=s, tint=(1.00, 0.58, 0.20))
        for i, s in enumerate((0.82, 0.90, 0.64))
    ]
    mat_win_dim = bkit.make_simple_pbr(
        "FACADE_uwin_dim", color=(0.010, 0.012, 0.016), rough=0.88,
    )
    mat_dark_blk = bkit.make_simple_pbr("FACADE_lightblock_dark", color=(0.015, 0.015, 0.018), rough=0.9)
    mat_flyer = make_flyer_mat("FACADE_flyer_mat", "facade_flyer.png")
    mat_notice2 = make_flyer_mat("FACADE_notice2_mat", "facade_notice_2.png")

    # Sign materials
    mat_case_burgundy = bkit.load_ph_pbr(
        "FACADE_case_burgundy", "rusty_metal_02",
        uv_scale=(2.0, 2.0), color_mult=(0.18, 0.045, 0.035),
        rough_mul=0.72, bump_strength=0.45, wet=True, coat=0.32,
    )
    mat_case_burgundy.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.42
    mat_case_dark = bkit.load_ph_pbr(
        "FACADE_case_dark", "rusty_metal_02",
        uv_scale=(2.0, 2.0), color_mult=(0.12, 0.12, 0.11),
        rough_mul=0.76, bump_strength=0.42, wet=True, coat=0.28,
    )
    mat_case_dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.45
    # Round 12 High-Contrast 明華賓館 Sign Material:
    # Deep corroded dark crimson-black steel backing (Base Color ~(0.035, 0.008, 0.008), Roughness 0.55, emit=0.0)
    # with thresholded vivid crisp ruby-red neon lettering (emit=9.5, ZERO salmon-pink backing washout!)
    mat_mingwah = bpy.data.materials.new("FACADE_sign_mingwah")
    nt_mw = mat_mingwah.node_tree
    bsdf_mw = nt_mw.nodes["Principled BSDF"]
    td_mw = nt_mw.nodes.new("ShaderNodeTexImage")
    td_mw.image = bkit._load_img(os.path.join(TEX_DIR, "hk_sign_mingwah_diff.png"), "sRGB")
    te_mw = nt_mw.nodes.new("ShaderNodeTexImage")
    te_mw.image = bkit._load_img(os.path.join(TEX_DIR, "hk_sign_mingwah_emit.png"), "sRGB")
    # Darken backing to corroded dark crimson-black metal ~(0.035, 0.008, 0.008)
    mx_mw_bg = nt_mw.nodes.new("ShaderNodeMix"); mx_mw_bg.data_type = "RGBA"; mx_mw_bg.blend_type = "MULTIPLY"
    mx_mw_bg.inputs["Factor"].default_value = 1.0
    mx_mw_bg.inputs[7].default_value = (0.16, 0.09, 0.09, 1.0)
    nt_mw.links.new(td_mw.outputs["Color"], mx_mw_bg.inputs[6])
    mx_mw_cl = nt_mw.nodes.new("ShaderNodeMix"); mx_mw_cl.data_type = "RGBA"
    mx_mw_cl.inputs["Factor"].default_value = 0.62
    mx_mw_cl.inputs[7].default_value = (0.035, 0.008, 0.008, 1.0)
    nt_mw.links.new(mx_mw_bg.outputs[2], mx_mw_cl.inputs[6])
    nt_mw.links.new(mx_mw_cl.outputs[2], bsdf_mw.inputs["Base Color"])
    bsdf_mw.inputs["Roughness"].default_value = 0.55
    bsdf_mw.inputs["Metallic"].default_value = 0.45
    if "Coat Weight" in bsdf_mw.inputs:
        bsdf_mw.inputs["Coat Weight"].default_value = 0.22
        bsdf_mw.inputs["Coat Roughness"].default_value = 0.26
    # Crisp stroke mask: kills wide halo washout (backing emit=0.0!) while keeping neon strokes razor-sharp!
    sep_mwe = nt_mw.nodes.new("ShaderNodeSeparateColor")
    nt_mw.links.new(te_mw.outputs["Color"], sep_mwe.inputs["Color"])
    rmp_mwe = nt_mw.nodes.new("ShaderNodeMapRange")
    rmp_mwe.inputs["From Min"].default_value = 0.42
    rmp_mwe.inputs["From Max"].default_value = 0.88
    rmp_mwe.inputs["To Min"].default_value = 0.0
    rmp_mwe.inputs["To Max"].default_value = 1.0
    rmp_mwe.clamp = True
    nt_mw.links.new(sep_mwe.outputs["Red"], rmp_mwe.inputs["Value"])
    mul_mws = nt_mw.nodes.new("ShaderNodeMath"); mul_mws.operation = "MULTIPLY"
    mul_mws.inputs[1].default_value = 9.5
    nt_mw.links.new(rmp_mwe.outputs["Result"], mul_mws.inputs[0])
    nt_mw.links.new(te_mw.outputs["Color"], bsdf_mw.inputs["Emission Color"])
    nt_mw.links.new(mul_mws.outputs["Value"], bsdf_mw.inputs["Emission Strength"])

    mat_cafe = make_sign_face_mat("FACADE_sign_cafe", "hk_sign_cafe_diff.png", "hk_sign_cafe_emit.png", emit_strength=2.4, rough=0.28, coat=0.45)
    mat_watches = make_sign_face_mat("FACADE_sign_watches", "hk_sign_watches_diff.png", "hk_sign_watches_emit.png", emit_strength=5.2, rough=0.44, emit_tint=(1.00, 0.84, 0.58))
    mat_neon_ruby = bkit.make_neon_mat("FACADE_neon_ruby", (1.00, 0.048, 0.020), strength=9.2)
    for nd in mat_neon_ruby.node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", None) == "RGBA":
            nd.inputs[6].default_value = (1.00, 0.15, 0.08, 1.0)
            break
    mat_neon_gold = bkit.make_neon_mat("FACADE_neon_gold", (1.00, 0.50, 0.07), strength=9.5)
    mat_batten_white = bkit.make_neon_mat("FACADE_batten_white", (0.94, 0.96, 0.91), strength=11.0)

    BO = L.BUILDING_OWN
    bx0, bx1, by_back, bh = BO["x0"], BO["x1"], BO["y_back"], BO["h"]
    R, D, WL, WK = L.ROOM, L.DOOR, L.WIN_LIVING, L.WIN_KITCHEN
    ST = L.STOOP

    # --- 1. WEATHERED CONCRETE SPLASH BASE PLINTH (strictly on far flanking blocks; central 408 facade tiles run to ground!) ---
    bkit.add_box("FACADE_base_plinth_l", col, bx0, R["x0"], -0.24, 0.044, -0.42, 0.24, mat_plinth, bevel=0.006)
    bkit.add_box("FACADE_base_plinth_r", col, R["x1"], bx1, -0.24, 0.044, -0.42, 0.24, mat_plinth, bevel=0.006)

    # --- 2. GROUND-FLOOR HK TONG LAU MOSAIC TILE FACADE WITH TRUE 4.0cm-DEEP 3D RECESSED BRICK SPALL CAVITIES! ---
    # Front tile face sits at y = +0.040 (back y = 0.000, strictly in front of SHELL!) so the 4 spall cavities
    # recess 4.0cm DEEP behind real ragged broken 2cm olive-jade mosaic tile overhang edges!
    y_tile_gf = 0.040
    spall_openings = build_3d_brick_spall_patches(col, mat_brick_3d, mat_mortar_3d, mat_plaster_lip, mat_tile, y_tile_face=y_tile_gf, y_cav_back=0.000)
    gf_openings = [
        (WL["x"] - WL["w"] / 2, WL["x"] + WL["w"] / 2, WL["z0"], WL["z1"]),
        (-D["w"] / 2, D["w"] / 2, -0.38, D["h"]),
    ] + spall_openings
    build_wall_with_2d_openings(col, "FACADE_gf_apt", R["x0"], R["x1"], 0.000, y_tile_gf, -0.38, 2.75, gf_openings, mat_tile)

    # Ground-floor flanking wings outside apartment room (keep x=+4.4..+6.8 continuous mossy tile so ZERO shutter gap in Shot 06!)
    flank_l_bays = [(-9.40, -6.20, -0.36, 2.35), (-5.40, -3.95, 0.78, 2.12)]
    flank_r_bays = [(6.80, 9.20, -0.36, 2.38), (9.80, 12.20, -0.36, 2.38)]
    build_wall_with_openings(col, "FACADE_gf_flank_l", bx0, R["x0"], -0.32, y_tile_gf, 0.24, 2.75,
                             [(a, b, max(0.24, c), d) for a, b, c, d in flank_l_bays], mat_tile)
    build_wall_with_openings(col, "FACADE_gf_flank_r", R["x1"], bx1, -0.32, y_tile_gf, 0.24, 2.75,
                             [(a, b, max(0.24, c), d) for a, b, c, d in flank_r_bays], mat_tile)

    # Recessed corrugated metal HK roller shutters in far flanking ground-floor shop bays
    for si, (sx0, sx1, sz0, sz1) in enumerate([flank_l_bays[0], flank_r_bays[0], flank_r_bays[1]]):
        bkit.add_box(f"FACADE_shutter_{si}_drum", col, sx0 - 0.04, sx1 + 0.04, -0.18, 0.14, sz1 - 0.18, sz1 + 0.14, mat_shutter, bevel=0.006)
        bkit.add_box(f"FACADE_shutter_{si}_panel", col, sx0 + 0.02, sx1 - 0.02, -0.22, -0.14, sz0, sz1 - 0.16, mat_shutter)
        slats = []
        z = sz0 + 0.08
        while z < sz1 - 0.20:
            slats.append((sx0 + 0.03, sx1 - 0.03, -0.14, -0.125, z, z + 0.018))
            z += 0.11
        add_boxes_batch(f"FACADE_shutter_{si}_slats", col, slats, mat_rust)
    build_hk_upper_window(col, "gf_l", -4.675, 1.45, 0.78, 2.12, y_tile_gf, mat_conc_trim, mat_alum, mat_rust, mat_glass, mat_win_dim, has_cage=True)

    # Exterior weathered concrete sill & dark-green casing around L.WIN_LIVING ONLY (WIN_KITCHEN seamlessly tiled!)
    for wname, W in (("living", WL),):
        wx0, wx1 = W["x"] - W["w"] / 2, W["x"] + W["w"] / 2
        wz0, wz1 = W["z0"], W["z1"]
        bkit.add_box(f"FACADE_{wname}_sill", col, wx0 - 0.07, wx1 + 0.07, -0.06, 0.108, wz0 - 0.085, wz0 + 0.004, mat_conc_trim, bevel=0.007)
        bkit.add_box(f"FACADE_{wname}_lintel", col, wx0 - 0.06, wx1 + 0.06, -0.04, 0.074, wz1 - 0.004, wz1 + 0.085, mat_conc_trim, bevel=0.005)
        ct = 0.052
        bkit.add_box(f"FACADE_{wname}_trim_l", col, wx0 - ct, wx0 + 0.006, -0.04, 0.056, wz0, wz1, mat_green, bevel=0.003)
        bkit.add_box(f"FACADE_{wname}_trim_r", col, wx1 - 0.006, wx1 + ct, -0.04, 0.056, wz0, wz1, mat_green, bevel=0.003)
        bkit.add_box(f"FACADE_{wname}_trim_t", col, wx0 - ct, wx1 + ct, -0.04, 0.056, wz1 - 0.006, wz1 + ct * 0.72, mat_green, bevel=0.003)
        bkit.add_box(f"FACADE_{wname}_trim_b", col, wx0, wx1, -0.04, 0.046, wz0, wz0 + 0.026, mat_green)

    # --- 3. UPPER STORIES (Floors 2, 3, 4: z = 2.75 .. 14.5) — AUTHENTIC HK TONG LAU ---
    # Weathered concrete slab-edge drip bands between stories
    for bz in (2.74, 6.02, 9.32, 12.82):
        bkit.add_box(f"FACADE_slab_band_{bz:.2f}", col, bx0 - 0.03, bx1 + 0.03, -0.04, 0.075, bz, bz + 0.095, mat_conc_trim, bevel=0.006)

    win_cols = [
        (-8.20, 1.32),
        (-5.40, 1.32),
        (-2.25, 1.56),   # above living window
        (0.00,  1.22),   # above doorway
        (3.00,  1.30),   # above kitchen window
        (5.60,  1.32),
        (8.50,  1.32),
        (11.10, 1.22),
    ]
    story_bands = [
        (2, 2.75, 6.05, 3.35, 4.92),
        (3, 6.05, 9.35, 6.65, 8.22),
        (4, 9.35, 12.85, 9.95, 11.52),
    ]
    # ~33% warm 2600K lit upper apartment windows (8 of 24 lit behind textured blinds!)
    lit_map = {
        (2, 1): 1, (2, 2): 0, (2, 5): 2,
        (3, 1): 1, (3, 3): 0, (3, 6): 0,
        (4, 2): 1, (4, 3): 2,
    }
    cage_set = {(2, 1), (2, 2), (2, 4), (2, 5), (3, 0), (3, 2), (3, 4), (3, 6), (4, 1), (4, 3), (4, 5)}

    for fnum, band_z0, band_z1, wz0, wz1 in story_bands:
        openings = [(cx - w / 2, cx + w / 2, wz0, wz1) for cx, w in win_cols]
        build_wall_with_openings(col, f"FACADE_f{fnum}_wall", bx0, bx1, -0.24, 0.004, band_z0, band_z1, openings, mat_tile)
        for ci, (cx, w) in enumerate(win_cols):
            lv = lit_map.get((fnum, ci), None)
            mback = mat_win_warm[lv] if lv is not None else mat_win_dim
            build_hk_upper_window(
                col, f"f{fnum}_{ci}", cx, w, wz0, wz1, 0.004,
                mat_conc_trim, mat_alum, mat_rust, mat_glass, mback,
                has_cage=((fnum, ci) in cage_set),
            )

    # HK Tong Lau parapet wall & concrete roof coping (z = 12.85 .. 14.5)
    bkit.add_box("FACADE_parapet", col, bx0, bx1, -0.32, 0.004, 12.85, bh, mat_tile)
    bkit.add_box("FACADE_roof_coping", col, bx0 - 0.06, bx1 + 0.06, -0.05, 0.18, bh - 0.24, bh + 0.04, mat_conc_trim, bevel=0.010)

    # Solid building sides, back, roof & upper lightblock (zero light leaks!)
    bkit.add_box("FACADE_side_left", col, bx0 - 0.28, bx0, by_back, 0.004, -0.45, bh, mat_tile)
    bkit.add_box("FACADE_side_right", col, bx1, bx1 + 0.28, by_back, 0.004, -0.45, bh, mat_tile)
    bkit.add_box("FACADE_back_wall", col, bx0, bx1, by_back, by_back + 0.30, -0.45, bh, mat_plinth)
    bkit.add_box("FACADE_roof_slab", col, bx0, bx1, by_back, 0.0, bh - 0.25, bh, mat_plinth)
    bkit.add_box("FACADE_lightblock_upper", col, bx0 + 0.1, bx1 - 0.1, -0.55, -0.38, 2.68, bh - 0.2, mat_dark_blk)

    # --- 4. STOOP, STEPS & WROUGHT-IRON HANDRAILS ---
    build_stoop_and_rails(col, mat_stoop, mat_iron)

    # --- 5. DOOR SURROUND, SHOT 01 RIGHT #408 REVEAL PIER, SHOT 06 FRONT '408', CAGED SCONCE & MAILBOXES ---
    build_door_surround_and_408(col, mat_green, mat_brass, mat_iron, mat_mbox, mat_util, mat_label, mat_tile=mat_tile)

    # --- 6. WEATHERED BOXY RUSTED AC CONDENSER ABOVE WIN_LIVING + UPPER AC CAGES ---
    build_ac_cage_unit(col, "FACADE_ac_kitchen", 3.00, 3.04, mat_rust, mat_galv, mat_pvc, scale=0.66, cage_w=0.96, cage_h=0.72, cage_d=0.48)
    build_ac_cage_unit(col, "FACADE_ac_side_r", 4.15, 2.22, mat_rust, mat_galv, mat_pvc, scale=0.64, cage_w=0.92, cage_h=0.70, cage_d=0.46)
    # Hero weathered boxy AC condenser openly mounted on heavy rusted iron brackets directly ABOVE WIN_LIVING (x=-2.15, z=2.28 — Gold 06!)
    build_ac_cage_unit(col, "FACADE_ac_living", -2.15, 2.28, mat_rust, mat_galv, mat_pvc, scale=0.84, cage_w=1.10, cage_h=0.76, cage_d=0.52, open_brackets=True)

    # Upper-story AC units & welded cages (z = 3.4 .. 13.5, strictly clear of all window openings!)
    upper_acs = [
        (-5.40, 2.50, 0.66),
        (-2.25, 5.65, 0.68),
        (0.00,  5.68, 0.64),
        (3.00,  5.65, 0.68),
        (5.60,  2.50, 0.66),
        (8.50,  5.65, 0.68),
        (-5.40, 8.95, 0.66),
        (3.00,  8.95, 0.66),
        (-2.25, 12.15, 0.64),
    ]
    for ai, (ax, az, asc) in enumerate(upper_acs):
        build_ac_cage_unit(col, f"FACADE_ac_up_{ai}", ax, az, mat_rust, mat_galv, mat_pvc, scale=asc, cage_w=0.92, cage_h=0.72, cage_d=0.46)

    # --- 7. TWO PEELING OFF-WHITE/GREY-AND-RUST CAST-IRON VERTICAL DRAINPIPES (r=5.5cm) FLANKING 408 & WIN_LIVING (Gold 06!) ---
    # Pipe A (Right of 408 doorway / left of WIN_LIVING in Shot 06): x = -0.78, peeling off-white/rust cast-iron + flanged hubs & bolted clamps!
    ci_r_pts = [(-0.78, 0.112, -0.35), (-0.78, 0.112, 13.80)]
    ci_r_hubs = [(-0.78, 0.112, z) for z in (0.34, 1.38, 2.46, 3.85, 5.65, 7.55, 9.45, 11.35, 13.10)]
    build_cast_iron_drainpipe(col, "FACADE_ci_pipe_right", ci_r_pts, 0.055, mat_cast_iron, mat_iron, ci_r_hubs)
    # Slim companion riser pipe running alongside right stack + horizontal branches across above WIN_LIVING (Gold 06!)
    ci_r2_pts = [(-0.92, 0.090, -0.35), (-0.92, 0.090, 2.52)]
    build_cast_iron_drainpipe(col, "FACADE_ci_pipe_right_sub", ci_r2_pts, 0.023, mat_cast_iron, mat_iron, [(-0.92, 0.090, 0.85), (-0.92, 0.090, 1.95)])
    build_cast_iron_drainpipe(col, "FACADE_ci_branch_1", [(-0.78, 0.106, 2.28), (-1.45, 0.096, 2.24), (-3.25, 0.096, 2.18)], 0.026, mat_cast_iron, mat_iron, [])
    build_cast_iron_drainpipe(col, "FACADE_ci_branch_2", [(-0.78, 0.100, 2.48), (-1.65, 0.090, 2.44), (-3.25, 0.090, 2.40)], 0.022, mat_cast_iron, mat_iron, [])

    # Pipe B (Left of 408 doorway in Shot 06, cleanly outside shifted front '408', sconce & mailboxes at x=+0.94!): x = +1.28!
    ci_l_pts = [(1.28, 0.112, -0.35), (1.28, 0.112, 13.80)]
    ci_l_hubs = [(1.28, 0.112, z) for z in (0.36, 1.42, 2.52, 3.90, 5.70, 7.60, 9.50, 11.40, 13.15)]
    build_cast_iron_drainpipe(col, "FACADE_ci_pipe_left", ci_l_pts, 0.055, mat_cast_iron, mat_iron, ci_l_hubs)

    # Secondary corner & flanking drainpipes
    p1_pts = [(-3.26, 0.108, -0.34), (-3.26, 0.108, 13.80)]
    p1_straps = [(-3.26, 0.108, z) for z in (0.45, 1.45, 2.65, 4.45, 6.65, 8.85, 11.05, 13.20)]
    build_cast_iron_drainpipe(col, "FACADE_ci_corner_r", p1_pts, 0.048, mat_cast_iron, mat_iron, p1_straps)

    for tag, px in (("flank_r", 4.55), ("flank_l", -6.75)):
        pts = [(px, 0.098, -0.32), (px, 0.098, 13.70)]
        straps = [(px, 0.098, z) for z in (0.6, 2.4, 4.4, 6.4, 8.4, 10.4, 12.4)]
        build_pvc_pipe_run(col, f"FACADE_pvc_{tag}", pts, 0.045, mat_pvc, mat_iron, straps)

    # Sagging horizontal wall conduit/cable bundle clipped along wall at z ~ 2.25..2.35
    cab_pts = [
        (-3.20, 0.060, 2.26), (-2.10, 0.060, 2.22), (-1.10, 0.060, 2.24),
        (0.00, 0.060, 2.30), (1.10, 0.060, 2.26), (2.20, 0.060, 2.22), (3.80, 0.060, 2.24),
    ]
    bkit.add_neon_tube_path("FACADE_wall_cable_bundle_1", col, cab_pts, radius=0.013, mat=mat_cable, cyclic=False)
    cab_pts2 = [(p[0], p[1] + 0.015, p[2] - 0.032 - 0.015 * math.sin(p[0] * 2.0)) for p in cab_pts]
    bkit.add_neon_tube_path("FACADE_wall_cable_bundle_2", col, cab_pts2, radius=0.008, mat=mat_cable, cyclic=False)

    # Subtle taped weathered HK paper notice on the tiled wall (proud of y_tile_gf=0.040!)
    add_taped_notice("FACADE_notice_wall_2", col, 1.52, 1.66, 0.044, 1.32, 1.50, mat_notice2, mat_tape)

    # --- 8. HERO OVER-DOORWAY RED NEON SIGN IN SHOT 06 (f1260) ---
    # 1) Bold ~1.22x LARGER glowing deep-ruby RED NEON 明華賓館 / MING WAH GUEST HOUSE above the 408 doorway
    #    on prominently exposed chunky 3D rusted X-braced diagonal iron cantilever frame (dark crimson-black steel backing + vivid 3D ruby tubes!)
    mw_pl, mw_pr = (+1.34, 0.54), (-0.30, 0.24)
    mw_z0, mw_z1, mw_th = 2.34, 3.12, 0.19
    build_hk_angled_sign(
        col, "FACADE_sign_mingwah",
        p_left=mw_pl, p_right=mw_pr, z0=mw_z0, z1=mw_z1, thickness=mw_th,
        mat_case=mat_case_burgundy, mat_face=mat_mingwah, mat_rust=mat_rust, mat_cable=mat_cable, mat_iron=mat_iron,
        border_neon_mat=mat_neon_ruby, under_batten_mat=None,
        lat_truss_wall_x=-1.04,
        add_bounce_lights=False,
    )
    # 3D bent-glass ruby neon calligraphy tubes for 明華賓館 proud of the darkened crimson-black metal backing!
    mw_paths_p = os.path.join(TEX_DIR, "hk_sign_mingwah_paths.json")
    if os.path.isfile(mw_paths_p):
        with open(mw_paths_p) as fp:
            mw_paths = json.load(fp)
        a_mw = Vector((mw_pl[0], mw_pl[1], 0.0))
        b_mw = Vector((mw_pr[0], mw_pr[1], 0.0))
        t_mw = (b_mw - a_mw).normalized()
        n_mw = t_mw.cross(Vector((0.0, 0.0, 1.0))).normalized()
        lip_mw = 0.024
        fl_mw = a_mw + t_mw * lip_mw + n_mw * (mw_th * 0.5 + 0.024)
        fr_mw = b_mw - t_mw * lip_mw + n_mw * (mw_th * 0.5 + 0.024)
        fz0_mw, fz1_mw = mw_z0 + lip_mw, mw_z1 - lip_mw
        cu_mw = bpy.data.curves.new("FACADE_sign_mingwah_3d_cu", "CURVE")
        cu_mw.dimensions = "3D"
        cu_mw.bevel_depth = 0.0075
        cu_mw.bevel_resolution = 2
        cu_mw.resolution_u = 4
        cu_mw.materials.append(mat_neon_ruby)
        for pth in mw_paths:
            if len(pth) < 3:
                continue
            sp = cu_mw.splines.new("POLY")
            sp.points.add(len(pth) - 1)
            sp.use_cyclic_u = True
            for pi_m, (uu_m, vv_m) in enumerate(pth):
                pt_m = fl_mw.lerp(fr_mw, float(uu_m))
                sp.points[pi_m].co = (pt_m.x, pt_m.y, fz0_mw + (fz1_mw - fz0_mw) * float(vv_m), 1.0)
        col.objects.link(bpy.data.objects.new("FACADE_sign_mingwah_3d_tubes", cu_mw))

    # 2) Weathered vintage 鐘錶 / WATCHES & CLOCKS lightbox (with 10:10 analog clock face!) tucked neatly
    #    above Hawker Stall #2 on left of Shot 06 (lowered ~40% emit -> 1.45!)
    mat_watches_clk_l = make_sign_face_mat(
        "FACADE_sign_watches_clk",
        os.path.join("hk_signs", "sign_watches_clock_light_diff.png"),
        os.path.join("hk_signs", "sign_watches_clock_light_emit.png"),
        emit_strength=1.45, rough=0.44, coat=0.28,
    )
    build_hk_angled_sign(
        col, "FACADE_sign_watches_clk",
        p_left=(3.95, 0.42), p_right=(2.65, 0.28), z0=2.38, z1=2.88, thickness=0.15,
        mat_case=mat_case_dark, mat_face=mat_watches_clk_l, mat_rust=mat_rust, mat_cable=mat_cable, mat_iron=mat_iron,
        border_neon_mat=None, under_batten_mat=None,
        lat_truss_wall_x=None,
        add_bounce_lights=False,
    )

    # Round 10 Technical Architecture Batching: collapse static spall/pipe/grille/trim meshes & curves -> < 140 objects!
    bpy.context.view_layer.update()
    curve_groups = {}
    for o in list(col.all_objects):
        if o.type != "CURVE" or o.data is None or o.data.dimensions != "3D" or o.data.extrude > 0.0:
            continue
        if len(o.data.materials) != 1 or o.data.materials[0] is None:
            continue
        key = (o.data.materials[0].name, round(o.data.bevel_depth, 4))
        curve_groups.setdefault(key, []).append(o)
    for (mname, bdepth), cobjs in curve_groups.items():
        if len(cobjs) < 2:
            continue
        mat_c = bpy.data.materials.get(mname)
        safe_m = "".join(c if c.isalnum() or c == "_" else "_" for c in mname)[:28]
        cu_out = bpy.data.curves.new(f"FACADE_cu_{safe_m}_{int(bdepth*10000)}", "CURVE")
        cu_out.dimensions = "3D"
        cu_out.bevel_depth = bdepth
        cu_out.bevel_resolution = 3
        cu_out.resolution_u = 6
        if mat_c:
            cu_out.materials.append(mat_c)
        for o in cobjs:
            mw = o.matrix_world.copy()
            for sp in o.data.splines:
                if sp.type != "POLY" or len(sp.points) < 2:
                    continue
                nsp = cu_out.splines.new("POLY")
                nsp.points.add(len(sp.points) - 1)
                for i, pt in enumerate(sp.points):
                    wp = mw @ Vector((pt.co.x, pt.co.y, pt.co.z))
                    nsp.points[i].co = (wp.x, wp.y, wp.z, 1.0)
                nsp.use_cyclic_u = sp.use_cyclic_u
            old_cu = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if old_cu and old_cu.users == 0:
                bpy.data.curves.remove(old_cu)
        col.objects.link(bpy.data.objects.new(f"FACADE_cu_{safe_m}_{int(bdepth*10000)}", cu_out))

    merged_f, created_f, pruned_f = bkit.batch_static_meshes(col, "FACADE_batch", max_objs_per_batch=500)
    print(f"FACADE BATCHED: merged={merged_f}, created={created_f}, pruned={pruned_f}, remaining={len(col.all_objects)}", flush=True)

    bkit.publish("FACADE", col)


if __name__ == "__main__":
    build()
