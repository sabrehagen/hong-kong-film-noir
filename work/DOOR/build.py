"""Build publish/DOOR.blend (collection DOOR) + core/door.json for Night Apartment to Neon City POV.
Covers:
- Heavy weathered chipped dark forest-green 6-panel wood apartment front door (w=0.92, h=2.08, t=0.048m)
- Authentic upper diamond-wire frosted translucent glass pane (z=1.05..1.92) with embedded 3D wire mesh
- Static doorframe jambs, stop strips, interior profiled casing, ribbed metal weatherstrip threshold (z=0.0..0.018)
- 3 aged brass barrel hinges at (hinge_x=+0.46, hinge_y=-0.20)
- Double-sided brass round doorknob, escutcheon backplate, keyhole, and upper deadbolt at (handle_x=-0.39, handle_z=0.98)
- Smooth baked inward opening rotation (0 -> +98 deg frames 318..390) via Blender 5.2 slotted Action API + core/door.json
"""
import bpy, bmesh, os, sys, json, math
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, bkit

AREA = "DOOR"


def make_chipped_green_wood_mat(name):
    """Heavily layered blistered & peeling dark heritage forest-green painted HK tenement wood (#0B2616)!
    3-layer paint breakdown:
      1) Rich deep heritage forest-green satin oil paint (#0B2616, linear ~(0.0045, 0.025, 0.011))
      2) Narrow chalky pale-sage/putty blistered undercoat/primer lip along every peeling paint edge
      3) Bold, unmistakable raw weathered warm-taupe/dark-ochre timber (~24-28% area) concentrated along
         kickplate (z=0.02..0.56), lockset/handle zone (z=0.82..1.16), beveled panel edges & wood-grain flakes!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    # Underlying worn wood texture from Poly Haven old_wood_floor
    wood_dir = os.path.join(bkit.ASSETS_PH, "old_wood_floor")
    diff_p = os.path.join(wood_dir, "old_wood_floor_Diffuse_2k.jpg")
    rough_p = os.path.join(wood_dir, "old_wood_floor_Rough_2k.jpg")
    nor_p = os.path.join(wood_dir, "old_wood_floor_nor_gl_2k.jpg")

    t_diff = nt.nodes.new("ShaderNodeTexImage")
    t_diff.image = bkit._load_img(diff_p, "sRGB")
    nt.links.new(mp.outputs["Vector"], t_diff.inputs["Vector"])

    t_rough = nt.nodes.new("ShaderNodeTexImage")
    t_rough.image = bkit._load_img(rough_p, "Non-Color")
    nt.links.new(mp.outputs["Vector"], t_rough.inputs["Vector"])

    t_nor = nt.nodes.new("ShaderNodeTexImage")
    t_nor.image = bkit._load_img(nor_p, "Non-Color")
    nt.links.new(mp.outputs["Vector"], t_nor.inputs["Vector"])

    # Use TRUE WORLD Position so Z=0.0..2.08m evaluates accurately across EVERY panel/rail/stile!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    w_pos = geom.outputs["Position"]
    sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(w_pos, sep_obj.inputs["Vector"])

    # Vertically stretched peeling paint flakes following wood grain (bold, chunky HK tenement blisters!)
    mp_flk = nt.nodes.new("ShaderNodeMapping")
    mp_flk.inputs["Scale"].default_value = (11.5, 11.5, 2.6)
    nt.links.new(w_pos, mp_flk.inputs["Vector"])
    ns1 = nt.nodes.new("ShaderNodeTexNoise")
    ns1.inputs["Scale"].default_value = 1.65
    ns1.inputs["Detail"].default_value = 12.0
    ns1.inputs["Roughness"].default_value = 0.78
    nt.links.new(mp_flk.outputs["Vector"], ns1.inputs["Vector"])

    # Crisp jagged secondary paint-chipping breakup
    ns2 = nt.nodes.new("ShaderNodeTexNoise")
    ns2.inputs["Scale"].default_value = 14.0
    ns2.inputs["Detail"].default_value = 10.0
    ns2.inputs["Roughness"].default_value = 0.74
    nt.links.new(w_pos, ns2.inputs["Vector"])

    # Broad tonal weathering mottle across the dark heritage forest-green paint
    ns_tone = nt.nodes.new("ShaderNodeTexNoise")
    ns_tone.inputs["Scale"].default_value = 3.2
    ns_tone.inputs["Detail"].default_value = 6.0
    nt.links.new(w_pos, ns_tone.inputs["Vector"])

    # Heavy lower kickplate peeling wear (world z = 0.02..0.60m — iconic Gold 01 & Gold 06 look!)
    z_kick = nt.nodes.new("ShaderNodeMapRange")
    z_kick.inputs["From Min"].default_value = 0.02
    z_kick.inputs["From Max"].default_value = 0.62
    z_kick.inputs["To Min"].default_value = 0.16
    z_kick.inputs["To Max"].default_value = 0.0
    z_kick.clamp = True
    nt.links.new(sep_obj.outputs["Z"], z_kick.inputs["Value"])

    # Handle/lockset edge wear around z = 0.80..1.20m
    sub_hz = nt.nodes.new("ShaderNodeMath"); sub_hz.operation = "SUBTRACT"
    sub_hz.inputs[1].default_value = 0.98
    nt.links.new(sep_obj.outputs["Z"], sub_hz.inputs[0])
    abs_hz = nt.nodes.new("ShaderNodeMath"); abs_hz.operation = "ABSOLUTE"
    nt.links.new(sub_hz.outputs["Value"], abs_hz.inputs[0])
    h_wear = nt.nodes.new("ShaderNodeMapRange")
    h_wear.inputs["From Min"].default_value = 0.02
    h_wear.inputs["From Max"].default_value = 0.24
    h_wear.inputs["To Min"].default_value = 0.14
    h_wear.inputs["To Max"].default_value = 0.0
    h_wear.clamp = True
    nt.links.new(abs_hz.outputs["Value"], h_wear.inputs["Value"])

    # Panel bevel/molding crevice edge wear boost using fast procedural micro-noise (shader_ao=0!)
    ns_edge = nt.nodes.new("ShaderNodeTexNoise")
    ns_edge.inputs["Scale"].default_value = 26.0
    ns_edge.inputs["Detail"].default_value = 6.0
    nt.links.new(w_pos, ns_edge.inputs["Vector"])
    edge_wear = nt.nodes.new("ShaderNodeMapRange")
    edge_wear.inputs["From Min"].default_value = 0.42
    edge_wear.inputs["From Max"].default_value = 0.78
    edge_wear.inputs["To Min"].default_value = 0.08
    edge_wear.inputs["To Max"].default_value = 0.0
    edge_wear.clamp = True
    nt.links.new(ns_edge.outputs["Fac"], edge_wear.inputs["Value"])

    wear_b0 = nt.nodes.new("ShaderNodeMath"); wear_b0.operation = "MAXIMUM"
    nt.links.new(z_kick.outputs["Result"], wear_b0.inputs[0])
    nt.links.new(h_wear.outputs["Result"], wear_b0.inputs[1])
    wear_bias = nt.nodes.new("ShaderNodeMath"); wear_bias.operation = "ADD"
    nt.links.new(wear_b0.outputs["Value"], wear_bias.inputs[0])
    nt.links.new(edge_wear.outputs["Result"], wear_bias.inputs[1])

    # Combine vertical wood-grain flake noise + fine chip breakup + kick/handle/edge wear bias
    n_comb = nt.nodes.new("ShaderNodeMath"); n_comb.operation = "MULTIPLY_ADD"
    n_comb.inputs[1].default_value = 0.70
    nt.links.new(ns1.outputs["Fac"], n_comb.inputs[0])
    m_n2 = nt.nodes.new("ShaderNodeMath"); m_n2.operation = "MULTIPLY"; m_n2.inputs[1].default_value = 0.30
    nt.links.new(ns2.outputs["Fac"], m_n2.inputs[0])
    nt.links.new(m_n2.outputs["Value"], n_comb.inputs[2])

    flk_sum = nt.nodes.new("ShaderNodeMath"); flk_sum.operation = "ADD"
    nt.links.new(n_comb.outputs["Value"], flk_sum.inputs[0])
    nt.links.new(wear_bias.outputs["Value"], flk_sum.inputs[1])

    # Layer 1->2: Blistered pale primer/undercoat rim right around peeling paint edges
    primer_thresh = nt.nodes.new("ShaderNodeMapRange")
    primer_thresh.inputs["From Min"].default_value = 0.548
    primer_thresh.inputs["From Max"].default_value = 0.572
    primer_thresh.inputs["To Min"].default_value = 0.0
    primer_thresh.inputs["To Max"].default_value = 1.0
    primer_thresh.clamp = True
    nt.links.new(flk_sum.outputs["Value"], primer_thresh.inputs["Value"])

    # Layer 2->3: Crisp raw worn timber exposed inside peeled flakes (~18-22% weathered wood, 78% deep forest-green!)
    chip_thresh = nt.nodes.new("ShaderNodeMapRange")
    chip_thresh.inputs["From Min"].default_value = 0.572
    chip_thresh.inputs["From Max"].default_value = 0.598
    chip_thresh.inputs["To Min"].default_value = 0.0
    chip_thresh.inputs["To Max"].default_value = 1.0
    chip_thresh.clamp = True
    nt.links.new(flk_sum.outputs["Value"], chip_thresh.inputs["Value"])

    # Deep rich heritage HK dark forest-green paint (#0B2616, linear ~(0.0045, 0.024, 0.011)!)
    green_mix = nt.nodes.new("ShaderNodeMix")
    green_mix.data_type = "RGBA"
    green_mix.inputs[6].default_value = (0.0040, 0.021, 0.0095, 1.0)
    green_mix.inputs[7].default_value = (0.0078, 0.034, 0.0165, 1.0)
    nt.links.new(ns_tone.outputs["Fac"], green_mix.inputs["Factor"])

    # Subtle aged sage-putty undercoat/primer rim catching light on peeling paint curls
    primer_mix = nt.nodes.new("ShaderNodeMix")
    primer_mix.data_type = "RGBA"
    primer_mix.inputs[7].default_value = (0.088, 0.098, 0.068, 1.0)
    nt.links.new(primer_thresh.outputs["Result"], primer_mix.inputs["Factor"])
    nt.links.new(green_mix.outputs[2], primer_mix.inputs[6])

    # Aged damp worn dark timber exposed inside peeled paint chips (authentic dark weathered wood, NOT bright tan!)
    wood_hsv = nt.nodes.new("ShaderNodeHueSaturation")
    wood_hsv.inputs["Saturation"].default_value = 0.68
    wood_hsv.inputs["Value"].default_value = 1.02
    nt.links.new(t_diff.outputs["Color"], wood_hsv.inputs["Color"])

    wood_tint = nt.nodes.new("ShaderNodeMix")
    wood_tint.data_type = "RGBA"
    wood_tint.blend_type = "MULTIPLY"
    wood_tint.inputs["Factor"].default_value = 1.0
    wood_tint.inputs[7].default_value = (0.38, 0.27, 0.16, 1.0)
    nt.links.new(wood_hsv.outputs["Color"], wood_tint.inputs[6])

    # Blend deep forest-green paint + primer rim + exposed worn raw wood
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    nt.links.new(chip_thresh.outputs["Result"], col_mix.inputs["Factor"])
    nt.links.new(primer_mix.outputs[2], col_mix.inputs[6])
    nt.links.new(wood_tint.outputs[2], col_mix.inputs[7])

    # Subtle damp splash darkening only at very bottom 18cm (NEVER obliterating kickplate peeling wood!)
    grime_z = nt.nodes.new("ShaderNodeMapRange")
    grime_z.inputs["From Min"].default_value = 0.01
    grime_z.inputs["From Max"].default_value = 0.22
    grime_z.inputs["To Min"].default_value = 0.34
    grime_z.inputs["To Max"].default_value = 0.0
    grime_z.clamp = True
    nt.links.new(sep_obj.outputs["Z"], grime_z.inputs["Value"])
    grime_mix = nt.nodes.new("ShaderNodeMix")
    grime_mix.data_type = "RGBA"
    grime_mix.inputs[7].default_value = (0.008, 0.010, 0.007, 1.0)
    nt.links.new(grime_z.outputs["Result"], grime_mix.inputs["Factor"])
    nt.links.new(col_mix.outputs[2], grime_mix.inputs[6])

    # Procedural crevice grime darkening (shader_ao=0!)
    grime_var = nt.nodes.new("ShaderNodeMapRange")
    grime_var.inputs["From Min"].default_value = 0.25
    grime_var.inputs["From Max"].default_value = 0.80
    grime_var.inputs["To Min"].default_value = 0.68
    grime_var.inputs["To Max"].default_value = 1.00
    grime_var.clamp = True
    nt.links.new(ns_tone.outputs["Fac"], grime_var.inputs["Value"])
    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.48
    nt.links.new(grime_mix.outputs[2], ao_mix.inputs[6])
    nt.links.new(grime_var.outputs["Result"], ao_mix.inputs[7])
    nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

    # Roughness: rain-damp satin oil paint with vertical wood-grain sheen breakup (~0.20..0.46),
    # matte splintered raw wood where peeled (~0.88) — tactile closeup weathering on Shot 01 left edge & Shot 06!
    r_paint0 = nt.nodes.new("ShaderNodeMath")
    r_paint0.operation = "MULTIPLY_ADD"
    r_paint0.inputs[1].default_value = 0.24
    r_paint0.inputs[2].default_value = 0.20
    r_paint0.use_clamp = True
    nt.links.new(t_rough.outputs["Color"], r_paint0.inputs[0])

    r_paint = nt.nodes.new("ShaderNodeMath")
    r_paint.operation = "MULTIPLY_ADD"
    r_paint.inputs[1].default_value = 0.14
    r_paint.use_clamp = True
    nt.links.new(ns_tone.outputs["Fac"], r_paint.inputs[0])
    nt.links.new(r_paint0.outputs["Value"], r_paint.inputs[2])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    nt.links.new(chip_thresh.outputs["Result"], r_mix.inputs["Factor"])
    nt.links.new(r_paint.outputs["Value"], r_mix.inputs[2])
    r_mix.inputs[3].default_value = 0.88
    nt.links.new(r_mix.outputs[0], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        # Wet sheen on intact paint film, matte where bare wood is exposed!
        coat_m = nt.nodes.new("ShaderNodeMix"); coat_m.data_type = "FLOAT"
        coat_m.inputs[2].default_value = 0.42
        coat_m.inputs[3].default_value = 0.04
        nt.links.new(chip_thresh.outputs["Result"], coat_m.inputs["Factor"])
        nt.links.new(coat_m.outputs[0], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    # Normal map + bold raised blistered peeling paint-lip bump (layered primer + deep peeled edge + wood grain!)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.62
    nt.links.new(t_nor.outputs["Color"], nm.inputs["Color"])

    peel_h = nt.nodes.new("ShaderNodeMath"); peel_h.operation = "MULTIPLY_ADD"
    peel_h.inputs[1].default_value = 0.65
    nt.links.new(chip_thresh.outputs["Result"], peel_h.inputs[0])
    m_pr = nt.nodes.new("ShaderNodeMath"); m_pr.operation = "MULTIPLY"; m_pr.inputs[1].default_value = 0.35
    nt.links.new(primer_thresh.outputs["Result"], m_pr.inputs[0])
    nt.links.new(m_pr.outputs["Value"], peel_h.inputs[2])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.85
    bmp.inputs["Distance"].default_value = 0.005
    bmp.invert = True  # exposed wood sits recessed below thick blistered peeling paint layers!
    nt.links.new(peel_h.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_aged_brass_mat(name):
    """Tarnished patinated antique brass with warm burnished highlights and dark oxidized crevices."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 18.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    tarn = nt.nodes.new("ShaderNodeMapRange")
    tarn.inputs["From Min"].default_value = 0.35
    tarn.inputs["From Max"].default_value = 0.72
    tarn.clamp = True
    nt.links.new(ns.outputs["Fac"], tarn.inputs["Value"])

    mix_b = nt.nodes.new("ShaderNodeMix"); mix_b.data_type = "RGBA"
    mix_b.inputs[6].default_value = (0.18, 0.13, 0.06, 1.0)   # dark aged bronze patina
    mix_b.inputs[7].default_value = (0.055, 0.044, 0.028, 1.0)  # heavily oxidized gunmetal-bronze
    nt.links.new(tarn.outputs["Result"], mix_b.inputs["Factor"])

    pat_d = nt.nodes.new("ShaderNodeMapRange")
    pat_d.inputs["From Min"].default_value = 0.25
    pat_d.inputs["From Max"].default_value = 0.78
    pat_d.inputs["To Min"].default_value = 0.62
    pat_d.inputs["To Max"].default_value = 1.00
    pat_d.clamp = True
    nt.links.new(ns.outputs["Fac"], pat_d.inputs["Value"])
    mix_ao = nt.nodes.new("ShaderNodeMix"); mix_ao.data_type = "RGBA"; mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(mix_b.outputs[2], mix_ao.inputs[6])
    nt.links.new(pat_d.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.84
    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["To Min"].default_value = 0.34
    rmp_r.inputs["To Max"].default_value = 0.64
    nt.links.new(tarn.outputs["Result"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.22
    bmp.inputs["Distance"].default_value = 0.0018
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_frosted_wired_glass_mat(name):
    """Frosted textured translucent glass with embedded crisp diamond-wire lattice silhouette
    so warm & neon street light glows richly through while clearly showing the wire mesh."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 85.0
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Procedural crisp diagonal diamond-wire mask in XZ (3.2cm spacing) reinforcing the 3D wire mesh!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    def diag_wire_line(op_name):
        comb = nt.nodes.new("ShaderNodeMath")
        comb.operation = op_name
        nt.links.new(sep.outputs["X"], comb.inputs[0])
        nt.links.new(sep.outputs["Z"], comb.inputs[1])
        # Scale to ~3.2cm period -> 2*pi / 0.032 = 196.35 rad/m
        mul_f = nt.nodes.new("ShaderNodeMath")
        mul_f.operation = "MULTIPLY"
        mul_f.inputs[1].default_value = 196.35
        nt.links.new(comb.outputs["Value"], mul_f.inputs[0])
        sn = nt.nodes.new("ShaderNodeMath")
        sn.operation = "COSINE"
        nt.links.new(mul_f.outputs["Value"], sn.inputs[0])
        rmp_w = nt.nodes.new("ShaderNodeMapRange")
        rmp_w.inputs["From Min"].default_value = 0.90
        rmp_w.inputs["From Max"].default_value = 0.97
        rmp_w.inputs["To Min"].default_value = 0.0
        rmp_w.inputs["To Max"].default_value = 1.0
        rmp_w.clamp = True
        nt.links.new(sn.outputs["Value"], rmp_w.inputs["Value"])
        return rmp_w.outputs["Result"]

    w1 = diag_wire_line("ADD")
    w2 = diag_wire_line("SUBTRACT")
    w_mask = nt.nodes.new("ShaderNodeMath")
    w_mask.operation = "MAXIMUM"
    nt.links.new(w1, w_mask.inputs[0])
    nt.links.new(w2, w_mask.inputs[1])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.24
    bmp.inputs["Distance"].default_value = 0.002
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])

    # Frosted translucent glow + direct pass-through + subtle gloss
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.88, 0.84, 0.76, 1.0)
    nt.links.new(bmp.outputs["Normal"], transl.inputs["Normal"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.84, 0.84, 0.80, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.92, 0.92, 0.95, 1.0)
    gloss.inputs["Roughness"].default_value = 0.24
    nt.links.new(bmp.outputs["Normal"], gloss.inputs["Normal"])

    mix1 = nt.nodes.new("ShaderNodeMixShader")
    mix1.inputs["Fac"].default_value = 0.48
    nt.links.new(transl.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix1.inputs[2])

    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.50
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.34
    nt.links.new(fr.outputs["Fac"], mul.inputs[0])

    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs["Value"], mix_glass.inputs["Fac"])
    nt.links.new(mix1.outputs["Shader"], mix_glass.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_glass.inputs[2])

    # Dark steel wire shader overlaid crisply where w_mask == 1
    wire_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    wire_bsdf.inputs["Base Color"].default_value = (0.04, 0.04, 0.045, 1.0)
    wire_bsdf.inputs["Metallic"].default_value = 0.82
    wire_bsdf.inputs["Roughness"].default_value = 0.36

    mix_wired = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(w_mask.outputs["Value"], mix_wired.inputs["Fac"])
    nt.links.new(mix_glass.outputs["Shader"], mix_wired.inputs[1])
    nt.links.new(wire_bsdf.outputs["BSDF"], mix_wired.inputs[2])

    # Shadow rays pass softly through frosted pane so exterior light spills inside
    sh_transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    sh_transp.inputs["Color"].default_value = (0.78, 0.78, 0.76, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_wired.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(sh_transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_diamond_wire_mesh(name, col, x0, x1, y_mid, z0, z1, mat_wire, parent):
    """Creates crisp 3D diagonal diamond-wire lattice inside the door glass pane."""
    bm = bmesh.new()
    step = 0.032  # 3.2 cm diamond spacing (matches 01, 02, 06!)
    r = 0.0016    # crisp visible steel wire radius

    def clip_segment(p0, p1):
        # Liang-Barsky clip in XZ rectangle [x0, x1] x [z0, z1]
        dx = p1[0] - p0[0]
        dz = p1[1] - p0[1]
        t0, t1 = 0.0, 1.0
        for p, q in [(-dx, p0[0] - x0), (dx, x1 - p0[0]), (-dz, p0[1] - z0), (dz, z1 - p0[1])]:
            if abs(p) < 1e-9:
                if q < 0:
                    return None
            else:
                t = q / p
                if p < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
        if t0 >= t1:
            return None
        return (p0[0] + dx * t0, p0[1] + dz * t0), (p0[0] + dx * t1, p0[1] + dz * t1)

    def add_wire(a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L_seg = math.hypot(dx, dz)
        if L_seg < 0.005:
            return
        nx, nz = -dz / L_seg * r, dx / L_seg * r
        # 4-sided diamond prism cross-section along wire (lightweight, catches specular glint)
        v_a = [
            bm.verts.new((a[0] + nx, y_mid, a[1] + nz)),
            bm.verts.new((a[0], y_mid + r, a[1])),
            bm.verts.new((a[0] - nx, y_mid, a[1] - nz)),
            bm.verts.new((a[0], y_mid - r, a[1])),
        ]
        v_b = [
            bm.verts.new((b[0] + nx, y_mid, b[1] + nz)),
            bm.verts.new((b[0], y_mid + r, b[1])),
            bm.verts.new((b[0] - nx, y_mid, b[1] - nz)),
            bm.verts.new((b[0], y_mid - r, b[1])),
        ]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((v_a[i], v_a[j], v_b[j], v_b[i]))

    # +45 deg and -45 deg diagonal wires
    diag_span = (x1 - x0) + (z1 - z0)
    n_lines = int(diag_span / step) + 2
    for k in range(-n_lines, n_lines + 1):
        c = k * step
        # Line z = z0 + (x - x0) + c
        seg1 = clip_segment((x0 - 1.5, z0 - 1.5 + c), (x1 + 1.5, z0 + (x1 - x0) + 1.5 + c))
        if seg1:
            add_wire(*seg1)
        # Line z = z0 - (x - x0) + c
        seg2 = clip_segment((x0 - 1.5, z0 + 1.5 + c), (x1 + 1.5, z0 - (x1 - x0) - 1.5 + c))
        if seg2:
            add_wire(*seg2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_wire)
    o = bpy.data.objects.new(name, me)
    o.parent = parent
    col.objects.link(o)
    return o


def add_local_box(name, col, parent, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    o = bkit.add_box(name, col, x0, x1, y0, y1, z0, z1, mat=mat, bevel=bevel)
    o.parent = parent
    return o


def add_local_cyl(name, col, parent, loc, radius, depth, mat, rot=(0, 0, 0), verts=16):
    o = bkit.add_cylinder(name, col, loc, radius, depth, mat=mat, rot=rot, verts=verts)
    o.parent = parent
    return o


def bake_door_animation(pivot):
    """Bake smooth inward door opening:
    - f1..318: 0 deg (closed)
    - f318..390: smooth quintic 0 -> +98 deg (preserves CAMERA f315..395 check & core/door.json!)
    - f390..500: +98 deg (camera exits cleanly onto stoop/sidewalk)
    - f500..580: smooth swing +98 -> +124 deg (while camera is out on street looking away) so Shot 06 (f1260)
                 shows the peeling dark-green door framing ONLY the left ~28% of the doorway while the right ~72%
                 reveals a deep, unobstructed warm amber-lit HK tenement mosaic-tiled hallway!
    - f1380..1460: smooth return +124 -> +98 deg before walking back inside.
    """
    f_start, f_end = 318, 390
    open_deg = float(L.DOOR["open_deg"])
    wide_deg = 110.0  # R8 tuned cleanly in 108..112 deg: peeling green door frames left edge + deep warm illuminated hallway!
    rads = []
    for f in range(1, L.FRAMES + 1):
        if f <= f_start:
            d = 0.0
        elif f < f_end:
            u = (f - f_start) / float(f_end - f_start)
            s = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
            d = open_deg * s
        elif f <= 500:
            d = open_deg
        elif f < 580:
            u = (f - 500) / 80.0
            s = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
            d = open_deg + (wide_deg - open_deg) * s
        elif f <= 1380:
            d = wide_deg
        elif f < 1460:
            u = (f - 1380) / 80.0
            s = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
            d = wide_deg + (open_deg - wide_deg) * s
        else:
            d = open_deg
        rads.append(math.radians(d))

    pivot.rotation_mode = "XYZ"
    ad = pivot.animation_data or pivot.animation_data_create()
    act = bpy.data.actions.new(f"{AREA}_swing_action")
    slot = act.slots.new(pivot.id_type, pivot.name)
    act.layers.new("Layer").strips.new(type="KEYFRAME")
    ad.action = act
    ad.action_slot = slot
    bag = act.layers[0].strips[0].channelbag(slot, ensure=True)

    frames = list(range(1, L.FRAMES + 1))
    zeros = [0.0] * L.FRAMES
    for idx, vals in enumerate((zeros, zeros, rads)):
        fc = bag.fcurves.new("rotation_euler", index=idx)
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set("co", [x for f, v in zip(frames, vals) for x in (f, v)])
        fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))
        fc.update()

    print(f"Baked {AREA}_swing_action (f1=0, f390={open_deg}, f1260={wide_deg}, f1800={open_deg})")


def make_mosaic_floor_mat(name):
    """Worn, scuffed vintage 1960s HK Tong Lau patterned ochre/cream/terracotta geometric mosaic foyer floor tiles."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    # Classic diagonal checkered vintage cream & warm ochre/terracotta mosaic tile pattern (12cm tile repeat)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (8.4, 8.4, 1.0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    nt.links.new(geom.outputs["Position"], mp.inputs["Vector"])

    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0
    chk.inputs["Color1"].default_value = (0.42, 0.34, 0.20, 1.0)    # crisp aged cream-ochre vintage tile
    chk.inputs["Color2"].default_value = (0.068, 0.042, 0.024, 1.0)  # deep charcoal-terracotta diamond contrast!
    nt.links.new(mp.outputs["Vector"], chk.inputs["Vector"])

    # Secondary brick grout grid over the tiles
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.offset = 0.0
    brk.inputs["Scale"].default_value = 1.0
    brk.inputs["Mortar Size"].default_value = 0.060
    brk.inputs["Mortar Smooth"].default_value = 0.16
    brk.inputs["Brick Width"].default_value = 1.0
    brk.inputs["Row Height"].default_value = 1.0
    brk.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    brk.inputs["Color2"].default_value = (0.86, 0.84, 0.78, 1.0)
    brk.inputs["Mortar"].default_value = (0.036, 0.030, 0.024, 1.0)
    nt.links.new(mp.outputs["Vector"], brk.inputs["Vector"])

    # Foot-traffic scuffing & damp dirt grime noise (restrained factor 0.42 so checkered floor perspective pops cleanly!)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.6
    ns.inputs["Detail"].default_value = 9.0
    ns.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])

    mul_g = nt.nodes.new("ShaderNodeMix"); mul_g.data_type = "RGBA"; mul_g.blend_type = "MULTIPLY"
    mul_g.inputs["Factor"].default_value = 1.0
    nt.links.new(chk.outputs["Color"], mul_g.inputs[6])
    nt.links.new(brk.outputs["Color"], mul_g.inputs[7])

    grime_m = nt.nodes.new("ShaderNodeMix"); grime_m.data_type = "RGBA"; grime_m.blend_type = "MULTIPLY"
    grime_m.inputs["Factor"].default_value = 0.42
    nt.links.new(mul_g.outputs[2], grime_m.inputs[6])
    nt.links.new(ns.outputs["Color"], grime_m.inputs[7])
    nt.links.new(grime_m.outputs[2], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["To Min"].default_value = 0.24
    rmp_r.inputs["To Max"].default_value = 0.48
    nt.links.new(ns.outputs["Fac"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.30
        bsdf.inputs["Coat Roughness"].default_value = 0.20

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.34
    bmp.inputs["Distance"].default_value = 0.0035
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_hall_plaster_mat(name):
    """Gritty aged HK tenement plaster: dingy warm ochre-cream upper plaster with moisture blotches
    and darker scuffed olive-ochre lower dado with baseboard scuffing & water stains."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.8
    ns.inputs["Detail"].default_value = 10.0
    ns.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])

    # Vertical water-stain streaks & damp mottling
    mp_st = nt.nodes.new("ShaderNodeMapping")
    mp_st.inputs["Scale"].default_value = (4.5, 4.5, 0.45)
    nt.links.new(geom.outputs["Position"], mp_st.inputs["Vector"])
    ns_st = nt.nodes.new("ShaderNodeTexNoise")
    ns_st.inputs["Scale"].default_value = 2.2
    ns_st.inputs["Detail"].default_value = 7.0
    nt.links.new(mp_st.outputs["Vector"], ns_st.inputs["Vector"])

    dado = nt.nodes.new("ShaderNodeMapRange")
    dado.inputs["From Min"].default_value = 1.06
    dado.inputs["From Max"].default_value = 1.12
    dado.clamp = True
    nt.links.new(sep.outputs["Z"], dado.inputs["Value"])

    # Deeper aged ochre-cream upper plaster vs darker scuffed olive-umber lower dado (rich receding corridor contrast!)
    mix_d = nt.nodes.new("ShaderNodeMix"); mix_d.data_type = "RGBA"
    mix_d.inputs[6].default_value = (0.092, 0.078, 0.042, 1.0)  # deep scuffed olive-umber lower dado
    mix_d.inputs[7].default_value = (0.275, 0.212, 0.118, 1.0)  # moody aged warm ochre-cream upper plaster
    nt.links.new(dado.outputs["Result"], mix_d.inputs["Factor"])

    # Heavy scuff & moisture stain darkening near baseboard (z < 0.48)
    z_scuff = nt.nodes.new("ShaderNodeMapRange")
    z_scuff.inputs["From Min"].default_value = 0.0
    z_scuff.inputs["From Max"].default_value = 0.55
    z_scuff.inputs["To Min"].default_value = 0.52
    z_scuff.inputs["To Max"].default_value = 0.0
    z_scuff.clamp = True
    nt.links.new(sep.outputs["Z"], z_scuff.inputs["Value"])

    stain_m = nt.nodes.new("ShaderNodeMath"); stain_m.operation = "MULTIPLY_ADD"
    stain_m.inputs[1].default_value = 0.42
    nt.links.new(ns_st.outputs["Fac"], stain_m.inputs[0])
    nt.links.new(z_scuff.outputs["Result"], stain_m.inputs[2])
    stain_cl = nt.nodes.new("ShaderNodeMapRange")
    stain_cl.inputs["From Min"].default_value = 0.20
    stain_cl.inputs["From Max"].default_value = 0.85
    stain_cl.inputs["To Min"].default_value = 0.0
    stain_cl.inputs["To Max"].default_value = 0.62
    stain_cl.clamp = True
    nt.links.new(stain_m.outputs["Value"], stain_cl.inputs["Value"])

    mix_st = nt.nodes.new("ShaderNodeMix"); mix_st.data_type = "RGBA"
    mix_st.inputs[7].default_value = (0.048, 0.042, 0.028, 1.0)
    nt.links.new(stain_cl.outputs["Result"], mix_st.inputs["Factor"])
    nt.links.new(mix_d.outputs[2], mix_st.inputs[6])

    mix_n = nt.nodes.new("ShaderNodeMix"); mix_n.data_type = "RGBA"; mix_n.blend_type = "MULTIPLY"
    mix_n.inputs["Factor"].default_value = 0.36
    nt.links.new(mix_st.outputs[2], mix_n.inputs[6])
    nt.links.new(ns.outputs["Color"], mix_n.inputs[7])
    nt.links.new(mix_n.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.26
    bmp.inputs["Distance"].default_value = 0.004
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_hall_notice_mat(name, img_name):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(ROOT, "assets", "tex", "hk_signs", img_name), "sRGB")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.54
    return mat


def make_hall_rusty_mbox_mat(name):
    """Weathered rusty patinated dark-metal HK interior tenement mailbox material."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 12.0
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.42
    rmp.inputs["From Max"].default_value = 0.72
    rmp.clamp = True
    nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])
    mx_c = nt.nodes.new("ShaderNodeMix"); mx_c.data_type = "RGBA"
    mx_c.inputs[6].default_value = (0.048, 0.046, 0.042, 1.0)  # deep gunmetal steel (high contrast against ochre plaster!)
    mx_c.inputs[7].default_value = (0.135, 0.046, 0.016, 1.0)  # oxidized dark-brown rust patches
    nt.links.new(rmp.outputs["Result"], mx_c.inputs["Factor"])
    nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])
    mx_m = nt.nodes.new("ShaderNodeMix"); mx_m.data_type = "FLOAT"
    mx_m.inputs[2].default_value = 0.76
    mx_m.inputs[3].default_value = 0.24
    nt.links.new(rmp.outputs["Result"], mx_m.inputs["Factor"])
    nt.links.new(mx_m.outputs[0], bsdf.inputs["Metallic"])
    mx_r = nt.nodes.new("ShaderNodeMix"); mx_r.data_type = "FLOAT"
    mx_r.inputs[2].default_value = 0.36
    mx_r.inputs[3].default_value = 0.78
    nt.links.new(rmp.outputs["Result"], mx_r.inputs["Factor"])
    nt.links.new(mx_r.outputs[0], bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.22
    bmp.inputs["Distance"].default_value = 0.002
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_tenement_hallway(col, mat_brass, mat_wood):
    """Deep, unobstructed warm amber-lit HK tenement foyer/hallway vista directly inside the 408 doorway
    (Round 8 extended corridor depth y = -0.22 .. -5.28m with TWO successive warm 2500K ceiling light pools,
    receding vintage patterned terrazzo/mosaic floor tiles, fuller 12-box rusty interior mailbox bank,
    framed building notices, and weathered dado rail!):
    - Strictly keeps interior walk path (x=-1.75..+0.03, y=-4.42..0.0) 100% OPEN & UNBLOCKED
      AND stays strictly clear of KITCHEN (x>=1.75)!
    """
    mat_mosaic = make_mosaic_floor_mat(f"{AREA}_hall_mosaic_floor")
    mat_plaster = make_hall_plaster_mat(f"{AREA}_hall_plaster")
    mat_mbox_dark = make_hall_rusty_mbox_mat(f"{AREA}_hall_mbox_metal")
    mat_mbox_slot = bkit.make_simple_pbr(f"{AREA}_hall_mbox_slot", (0.012, 0.012, 0.014), rough=0.88)
    mat_mbox_lbl = bkit.make_simple_pbr(f"{AREA}_hall_mbox_lbl", (0.64, 0.55, 0.36), rough=0.68)
    mat_notice_red = _make_hall_notice_mat(f"{AREA}_hall_notice_red", "hall_notice_red.png")
    mat_notice_paper = _make_hall_notice_mat(f"{AREA}_hall_notice_paper", "hall_notice_paper.png")
    mat_bulk_cage = bkit.make_simple_pbr(f"{AREA}_bulkhead_cage", (0.05, 0.048, 0.042), rough=0.56, metallic=0.72)
    mat_bulk_glow = bkit.make_simple_pbr(
        f"{AREA}_bulkhead_glow", color=(0.95, 0.62, 0.22), rough=0.26,
        emit=(1.00, 0.46, 0.12), emit_strength=5.2,
    )
    mat_dado_trim = bkit.make_simple_pbr(f"{AREA}_hall_dado_trim", (0.032, 0.024, 0.016), rough=0.64, coat=0.14)

    wx = 1.72  # Strictly clear of KITCHEN cabinets (x>=1.75) & 110-deg open door tip (x=+0.742)!

    # 1. Worn vintage geometric mosaic/terrazzo floor tiles across the full foyer & receding corridor (y=-0.22..-5.28m)!
    bkit.add_box(f"{AREA}_hall_floor_mosaic", col, -0.52, wx + 0.04, -5.32, -0.22, 0.0005, 0.0115, mat_mosaic)
    bkit.add_box(f"{AREA}_hall_floor_corr", col, wx, 3.38, -3.95, -2.56, 0.0005, 0.0115, mat_mosaic)

    # 2. +X interior gritty aged tenement hallway wall (y=-2.58..-0.22 carries the prominent 12-box rusty mailbox bank
    #    & framed notices!) + OPEN RECEDING CORRIDOR ARCHWAY (y=-2.58..-3.90) extending deep back!
    bkit.add_box(f"{AREA}_hall_wall_posX_front", col, wx, wx + 0.06, -2.58, -0.22, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_hall_wall_posX_head", col, wx, wx + 0.06, -3.90, -2.58, 2.16, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_hall_wall_posX_back", col, wx, wx + 0.06, -5.30, -3.90, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_hall_baseboard_f", col, wx - 0.018, wx + 0.002, -2.58, -0.22, 0.0, 0.14, mat_dado_trim)
    bkit.add_box(f"{AREA}_hall_dadorail_f", col, wx - 0.032, wx + 0.002, -2.58, -0.22, 1.015, 1.080, mat_dado_trim, bevel=0.003)
    bkit.add_box(f"{AREA}_hall_baseboard_b", col, wx - 0.018, wx + 0.002, -5.30, -3.90, 0.0, 0.14, mat_dado_trim)
    bkit.add_box(f"{AREA}_hall_dadorail_b", col, wx - 0.032, wx + 0.002, -5.30, -3.90, 1.015, 1.080, mat_dado_trim, bevel=0.003)
    # Dark wood tenement corridor archway trim framing the deep receding stairwell opening (y=-2.58..-3.90)!
    bkit.add_box(f"{AREA}_hall_arch_p1", col, wx - 0.055, wx + 0.075, -2.64, -2.54, 0.0, 2.65, mat_wood, bevel=0.004)
    bkit.add_box(f"{AREA}_hall_arch_p2", col, wx - 0.055, wx + 0.075, -3.96, -3.86, 0.0, 2.65, mat_wood, bevel=0.004)
    bkit.add_box(f"{AREA}_hall_arch_hdr", col, wx - 0.045, wx + 0.075, -3.96, -2.54, 2.10, 2.20, mat_wood, bevel=0.004)

    # 2B. Deep unobstructed warm-lit receding HK tenement rear corridor alcove (x=+1.72..+3.38, y=-3.95..-2.56)
    bkit.add_box(f"{AREA}_corr_wall_north", col, wx + 0.04, 3.38, -2.62, -2.56, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_corr_wall_south", col, wx + 0.04, 3.38, -3.95, -3.89, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_corr_wall_end", col, 3.32, 3.40, -3.95, -2.56, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_corr_ceil", col, wx, 3.40, -3.95, -2.56, 2.58, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_corr_base_n", col, wx + 0.04, 3.32, -2.64, -2.62, 0.0, 0.14, mat_wood)
    bkit.add_box(f"{AREA}_corr_dado_n", col, wx + 0.04, 3.32, -2.65, -2.62, 1.02, 1.075, mat_wood)
    bkit.add_box(f"{AREA}_corr_base_s", col, wx + 0.04, 3.32, -3.89, -3.87, 0.0, 0.14, mat_wood)
    bkit.add_box(f"{AREA}_corr_dado_s", col, wx + 0.04, 3.32, -3.89, -3.86, 1.02, 1.075, mat_wood)
    # Far receding dark-green tenement stairwell/apartment doorway at end of deep corridor
    bkit.add_box(f"{AREA}_corr_door_f", col, 3.28, 3.33, -3.76, -2.84, 0.0, 2.08, mat_wood, bevel=0.003)
    bkit.add_box(f"{AREA}_corr_door_l", col, 3.29, 3.32, -3.70, -2.90, 0.02, 2.02, mat_wood)
    bkit.add_cylinder(f"{AREA}_corr_door_k", col, (3.26, -3.02, 0.96), 0.020, 0.032, mat_brass, rot=(0, math.pi / 2, 0), verts=12)

    # 2C. Gritty HK tenement rear foyer end-wall at y = -5.28 + receding interior stairwell door silhouette!
    ey = -5.28
    bkit.add_box(f"{AREA}_hall_end_wall", col, 0.06, wx + 0.04, ey - 0.08, ey, 0.0, 2.65, mat_plaster)
    bkit.add_box(f"{AREA}_hall_end_base", col, 0.06, wx + 0.04, ey, ey + 0.018, 0.0, 0.14, mat_wood)
    bkit.add_box(f"{AREA}_hall_end_dado", col, 0.06, wx + 0.04, ey, ey + 0.022, 1.02, 1.075, mat_wood)
    bkit.add_box(f"{AREA}_hall_end_door_f", col, 0.42, 1.32, ey - 0.02, ey + 0.03, 0.0, 2.10, mat_wood, bevel=0.003)

    # 3. Fuller Bank of 12 Rusty Weathered HK Tenement Mailboxes on +X foyer wall (y=-2.48..-1.18, z=1.10..1.62)
    #    Dead-center in Shot 06 open-doorway sightline!
    my0, my1 = -2.48, -1.18
    mz0, mz1 = 1.10, 1.62
    bkit.add_box(f"{AREA}_hall_mbox_back", col, wx - 0.014, wx, my0 - 0.018, my1 + 0.018, mz0 - 0.018, mz1 + 0.018, mat_mbox_slot)
    cols_m, rows_m = 6, 2
    cw = (my1 - my0) / cols_m
    ch = (mz1 - mz0) / rows_m
    for r in range(rows_m):
        for c in range(cols_m):
            by0 = my0 + c * cw + 0.005
            by1 = my0 + (c + 1) * cw - 0.005
            bz0 = mz0 + r * ch + 0.005
            bz1 = mz0 + (r + 1) * ch - 0.005
            tag = f"{AREA}_hmbox_{r}_{c}"
            bkit.add_box(f"{tag}_b", col, wx - 0.090, wx - 0.010, by0, by1, bz0, bz1, mat_mbox_dark, bevel=0.003)
            bkit.add_box(f"{tag}_s", col, wx - 0.096, wx - 0.088, by0 + 0.018, by1 - 0.018, bz1 - 0.048, bz1 - 0.030, mat_mbox_slot)
            bkit.add_box(f"{tag}_l", col, wx - 0.096, wx - 0.088, by0 + 0.024, by0 + 0.084, bz0 + 0.038, bz0 + 0.064, mat_mbox_lbl)
            bkit.add_cylinder(f"{tag}_k", col, (wx - 0.093, by1 - 0.024, (bz0 + bz1) * 0.5), 0.007, 0.012, mat_brass, rot=(0, math.pi / 2, 0), verts=8)

    # 3B. Secondary near-foyer bank of 4 weathered mailboxes (y=-1.10..-0.64) for oblique angles!
    for r in range(2):
        for c in range(2):
            by0 = -1.10 + c * 0.22 + 0.005
            by1 = -1.10 + (c + 1) * 0.22 - 0.005
            bz0 = 1.10 + r * 0.26 + 0.005
            bz1 = 1.10 + (r + 1) * 0.26 - 0.005
            tag = f"{AREA}_cmbox_{r}_{c}"
            bkit.add_box(f"{tag}_b", col, wx - 0.090, wx - 0.010, by0, by1, bz0, bz1, mat_mbox_dark, bevel=0.003)
            bkit.add_box(f"{tag}_s", col, wx - 0.096, wx - 0.088, by0 + 0.020, by1 - 0.020, bz1 - 0.046, bz1 - 0.030, mat_mbox_slot)
            bkit.add_box(f"{tag}_l", col, wx - 0.096, wx - 0.088, by0 + 0.028, by0 + 0.082, bz0 + 0.040, bz0 + 0.064, mat_mbox_lbl)

    # 4. Authentic Framed Aged Red/Gold Chinese Tenement Building Notices above mailboxes & inside rear corridor!
    def _add_hall_notice_quad(qname, ny0, ny1, nz0, nz1, nmat):
        me_n = bpy.data.meshes.new(qname + "_me")
        qx = wx - 0.014
        me_n.from_pydata([(qx, ny0, nz0), (qx, ny1, nz0), (qx, ny1, nz1), (qx, ny0, nz1)], [], [(0, 1, 2, 3)])
        me_n.uv_layers.new(name="UVMap")
        uv = me_n.uv_layers.active.data
        uv[0].uv = (0, 0); uv[1].uv = (1, 0); uv[2].uv = (1, 1); uv[3].uv = (0, 1)
        me_n.materials.append(nmat)
        ob_n = bpy.data.objects.new(qname, me_n)
        col.objects.link(ob_n)
        return ob_n

    bkit.add_box(f"{AREA}_hall_plaque_1_fr", col, wx - 0.013, wx, -2.42, -2.06, 1.68, 2.04, mat_wood, bevel=0.002)
    _add_hall_notice_quad(f"{AREA}_hall_plaque_1", -2.40, -2.08, 1.70, 2.02, mat_notice_red)
    bkit.add_box(f"{AREA}_hall_plaque_2_fr", col, wx - 0.013, wx, -1.98, -1.64, 1.70, 2.02, mat_wood, bevel=0.002)
    _add_hall_notice_quad(f"{AREA}_hall_plaque_2", -1.96, -1.66, 1.72, 2.00, mat_notice_paper)
    bkit.add_box(f"{AREA}_hall_plaque_3_fr", col, wx - 0.013, wx, -1.56, -1.24, 1.72, 2.00, mat_wood, bevel=0.002)
    _add_hall_notice_quad(f"{AREA}_hall_plaque_3", -1.54, -1.26, 1.74, 1.98, mat_notice_red)

    # 5. Deep Moody 2350K Receding Hallway Ceiling Bulkhead Light Pools (Round 9: pulled down -0.7 EV+!)
    #    Front entry 56W->24W kills bright yellow-white blowout; mid 64W->38W & rear 52W->32W draw eye deep inward!
    for bi, (bx_l, by_l, en_l) in enumerate(((0.56, -1.16, 24.0), (1.02, -3.12, 38.0), (2.42, -3.26, 32.0))):
        bz_l = 2.54
        bkit.add_box(f"{AREA}_bulk_base_{bi}", col, bx_l - 0.16, bx_l + 0.16, by_l - 0.080, by_l + 0.080, bz_l, 2.60, mat_bulk_cage, bevel=0.004)
        bkit.add_box(f"{AREA}_bulk_diff_{bi}", col, bx_l - 0.135, bx_l + 0.135, by_l - 0.058, by_l + 0.058, bz_l - 0.048, bz_l + 0.002, mat_bulk_glow, bevel=0.008)
        lp = bpy.data.lights.new(f"{AREA}_hall_light_{bi}", "POINT")
        lp.energy = en_l
        lp.color = (1.00, 0.44, 0.105)  # rich moody 2350K warm tungsten hallway glow
        lp.shadow_soft_size = 0.16
        lo = bpy.data.objects.new(f"{AREA}_hall_light_{bi}", lp)
        lo.location = (bx_l, by_l, bz_l - 0.14)
        lo.visible_glossy = False
        col.objects.link(lo)


def build_outer_leaf(col, wood, glass, wire, brass, iron):
    """Narrow outward folding leaf of the outer screen for Shot 01's left frame (f1..f460),
    cleanly tucked inside the dark -X foyer alcove while camera is down the street (f560..f1420)
    so Shot 06 (f1260) has ZERO extra green door blocking the right jamb or sticking onto the stoop!"""
    pivot = bpy.data.objects.new("DOOR_screen_hinge",None)
    col.objects.link(pivot)
    pivot.location = (-L.DOOR["w"]/2-.070,.066,0)
    pivot.rotation_mode = "XYZ"
    pivot.rotation_euler.z = math.pi/2
    # Animate cleanly out of the stoop while camera is looking away down the street (f520..f560 -> f1400..f1440)
    ad = pivot.animation_data_create()
    act = bpy.data.actions.new(f"{AREA}_screen_action")
    slot = act.slots.new(pivot.id_type, pivot.name)
    act.layers.new("Layer").strips.new(type="KEYFRAME")
    ad.action = act
    ad.action_slot = slot
    bag = act.layers[0].strips[0].channelbag(slot, ensure=True)
    x_park = -L.DOOR["w"] / 2 - 0.070
    keys_loc = [
        (1, (x_park, 0.066, 0.0)),
        (480, (x_park, 0.066, 0.0)),
        (540, (x_park - 0.14, -0.42, 0.0)),
        (1400, (x_park - 0.14, -0.42, 0.0)),
        (1460, (x_park, 0.066, 0.0)),
        (L.FRAMES, (x_park, 0.066, 0.0)),
    ]
    keys_rot = [
        (1, math.pi / 2),
        (480, math.pi / 2),
        (540, -math.pi / 2),
        (1400, -math.pi / 2),
        (1460, math.pi / 2),
        (L.FRAMES, math.pi / 2),
    ]
    for axis in range(3):
        fc = bag.fcurves.new("location", index=axis)
        for fr, loc in keys_loc:
            kp = fc.keyframe_points.insert(fr, loc[axis])
            kp.interpolation = "CONSTANT" if fr in (480, 1400) else "LINEAR"
        fc.update()
    fc_r = bag.fcurves.new("rotation_euler", index=2)
    for fr, rz in keys_rot:
        kp = fc_r.keyframe_points.insert(fr, rz)
        kp.interpolation = "CONSTANT" if fr in (480, 1400) else "LINEAR"
    fc_r.update()
    def part(name,x0,x1,y0,y1,z0,z1,mat=wood,bevel=.002):
        return add_local_box("DOOR_screen_"+name,col,pivot,x0,x1,y0,y1,z0,z1,mat,bevel)
    w = .355
    for u in (0,w-.048):
        part("stile",u,u+.048,-.023,.023,-.04,2.076)
        part("bead",u+.012,u+.018,-.028,-.019,.03,2.044)
    for z0,z1 in ((-.04,.06),(1.45,1.535),(1.995,2.076)):
        part("rail",.048,w-.048,-.023,.023,z0,z1)
    for row in range(3):
        for j in range(2):
            x = .048+j*(w-.096)/2
            z = .06+row*1.39/3
            width,height = (w-.096)/2,1.39/3
            part("web",x,x+width,-.009,.012,z,z+height)
            part("field",x+.014,x+width-.014,-.017,-.007,z+.022,z+height-.022,bevel=.004)
            for dx in (0,width-.010):
                part("fillet",x+dx,x+dx+.010,-.025,.02,z,z+height)
            for dz in (0,height-.017):
                part("moulding",x+.01,x+width-.01,-.026,.022,z+dz,z+dz+.017)
    part("wire_glass",.048,w-.048,-.003,.003,1.535,1.995,glass,0)
    make_diamond_wire_mesh("DOOR_screen_mesh",col,.048,w-.048,-.004,1.535,1.995,wire,pivot)
    for z in (1.535,1.685,1.835,1.986):
        part("glazing_bar",.047,w-.047,-.017,-.004,z,z+.011)
    part("muntin",.175,.186,-.019,-.005,1.535,1.995)
    part("escutcheon",w-.052,w-.003,-.029,-.023,1.348,1.491,brass)
    part("mortise",w-.044,w+.004,-.047,-.028,1.379,1.457,brass,.004)
    part("bolt",w+.004,w+.013,-.040,-.025,1.403,1.429,iron)
    for z in (1.362,1.478):
        add_local_cyl("DOOR_screen_screw",col,pivot,(w-.027,-.030,z),.004,.003,iron,rot=(math.pi/2,0,0))
    for z in (.14,1.24,1.93):
        add_local_cyl("DOOR_screen_pin",col,pivot,(0,0,z),.014,.096,brass)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(AREA)

    mat_wood = make_chipped_green_wood_mat(f"{AREA}_green_wood")
    mat_jamb = make_chipped_green_wood_mat(f"{AREA}_jamb_wood")
    mat_glass = make_frosted_wired_glass_mat(f"{AREA}_frosted_glass")
    mat_wire = bkit.make_simple_pbr(f"{AREA}_diamond_wire", (0.06, 0.06, 0.065), rough=0.35, metallic=0.85)
    mat_brass = make_aged_brass_mat(f"{AREA}_antique_brass")
    mat_thresh = bkit.make_simple_pbr(f"{AREA}_threshold_metal", (0.34, 0.31, 0.27), rough=0.34, metallic=0.86)
    mat_rubber = bkit.make_simple_pbr(f"{AREA}_weatherstrip", (0.03, 0.03, 0.032), rough=0.72)

    build_outer_leaf(col,mat_wood,mat_glass,mat_wire,mat_brass,mat_rubber)
    D = L.DOOR
    wt = L.WALL_T
    y_ext = -0.004
    w, h = D["w"], D["h"]
    hx, hy = D["hinge_x"], D["hinge_y"]  # (+0.46, -0.20)

    # --- 1. STATIC DOORFRAME, JAMBS, CASING & WEATHERSTRIP THRESHOLD ---
    jt = 0.024
    bkit.add_box(f"{AREA}_jamb_l", col, -w * 0.5, -w * 0.5 + jt, -wt, y_ext, 0.018, h, mat_jamb, bevel=0.002)
    bkit.add_box(f"{AREA}_jamb_r", col, w * 0.5 - jt, w * 0.5, -wt, y_ext, 0.018, h, mat_jamb, bevel=0.002)
    bkit.add_box(f"{AREA}_jamb_t", col, -w * 0.5, w * 0.5, -wt, y_ext, h - jt, h, mat_jamb, bevel=0.002)

    # Door stop strips (just outward of closed leaf y=-0.146)
    bkit.add_box(f"{AREA}_stop_l", col, -w * 0.5 + jt, -w * 0.5 + jt + 0.014, -0.144, -0.124, 0.018, h - jt, mat_jamb)
    bkit.add_box(f"{AREA}_stop_r", col, w * 0.5 - jt - 0.014, w * 0.5 - jt, -0.144, -0.124, 0.018, h - jt, mat_jamb)
    bkit.add_box(f"{AREA}_stop_t", col, -w * 0.5 + jt, w * 0.5 - jt, -0.144, -0.124, h - jt - 0.014, h - jt, mat_jamb)

    # Interior profiled wood door casing (y = -wt - 0.022 .. -wt)
    cw = 0.088
    bkit.add_box(f"{AREA}_case_l", col, -w * 0.5 - cw, -w * 0.5 + 0.008, -wt - 0.022, -wt, 0.0, h + cw, mat_jamb, bevel=0.003)
    bkit.add_box(f"{AREA}_case_r", col, w * 0.5 - 0.008, w * 0.5 + cw, -wt - 0.022, -wt, 0.0, h + cw, mat_jamb, bevel=0.003)
    bkit.add_box(f"{AREA}_case_t", col, -w * 0.5 - cw - 0.015, w * 0.5 + cw + 0.015, -wt - 0.026, -wt, h - 0.006, h + cw + 0.010, mat_jamb, bevel=0.004)

    # Ribbed metal weatherstrip threshold (z = 0.0 .. 0.018)
    bkit.add_box(f"{AREA}_threshold_base", col, -w * 0.5, w * 0.5, -wt - 0.018, y_ext, 0.0, 0.014, mat_thresh, bevel=0.003)
    for ry in (-0.19, -0.15, -0.11, -0.07, -0.03):
        bkit.add_box(f"{AREA}_threshold_rib_{int(-ry*100)}", col, -w * 0.5 + 0.01, w * 0.5 - 0.01, ry - 0.006, ry + 0.006, 0.013, 0.018, mat_thresh, bevel=0.001)
    bkit.add_box(f"{AREA}_threshold_seal", col, -w * 0.5 + 0.02, w * 0.5 - 0.02, -0.178, -0.162, 0.014, 0.019, mat_rubber)

    # Brass strike plate recessed on left jamb
    bkit.add_box(f"{AREA}_strike_plate", col, -w * 0.5 + jt - 0.002, -w * 0.5 + jt + 0.003, -0.188, -0.154, D["handle_z"] - 0.045, D["handle_z"] + 0.045, mat_brass)

    # --- 2. SWINGING DOOR LEAF (LOCAL TO HINGE PIVOT AT (+0.46, -0.20, 0.0)) ---
    pivot = bpy.data.objects.new(f"{AREA}_hinge_pivot", None)
    pivot.location = (hx, hy, 0.0)
    col.objects.link(pivot)

    # In pivot local coords:
    #   x runs from -w_leaf (-0.896) at lock edge to -0.024 at hinge edge (leaving 2mm clearance inside jambs)
    #   y runs from +0.002 (interior face) to +0.050 (exterior face) -> thickness = 0.048m!
    lx0 = -(w - jt - 0.003)   # -0.893
    lx1 = -(jt + 0.003)       # -0.027  -> leaf width = 0.866m inside jambs (overall door opening 0.92m)
    ly0, ly1 = 0.002, 0.050   # 0.048m thick
    lz0, lz1 = 0.020, h - jt - 0.004  # 0.020 .. 2.052

    stile_w = 0.112
    gx0, gx1 = lx0 + stile_w, lx1 - stile_w
    gz0, gz1 = D["glass_z0"], D["glass_z1"]  # 1.05 .. 1.92
    lcx = (lx0 + lx1) * 0.5

    # Outer stiles
    add_local_box(f"{AREA}_stile_lock", col, pivot, lx0, gx0, ly0, ly1, lz0, lz1, mat_wood, bevel=0.003)
    add_local_box(f"{AREA}_stile_hinge", col, pivot, gx1, lx1, ly0, ly1, lz0, lz1, mat_wood, bevel=0.003)
    # Horizontal rails: bottom, mid-lower (split around center mullion — zero Z-fighting!), lock rail, top rail
    add_local_box(f"{AREA}_rail_bottom", col, pivot, gx0, gx1, ly0, ly1, lz0, 0.22, mat_wood, bevel=0.002)
    add_local_box(f"{AREA}_rail_mid_l", col, pivot, gx0, lcx - 0.042, ly0, ly1, 0.56, 0.65, mat_wood, bevel=0.002)
    add_local_box(f"{AREA}_rail_mid_r", col, pivot, lcx + 0.042, gx1, ly0, ly1, 0.56, 0.65, mat_wood, bevel=0.002)
    add_local_box(f"{AREA}_rail_lock", col, pivot, gx0, gx1, ly0, ly1, 0.89, gz0, mat_wood, bevel=0.002)
    add_local_box(f"{AREA}_rail_top", col, pivot, gx0, gx1, ly0, ly1, gz1, lz1, mat_wood, bevel=0.002)
    # Center vertical mullion dividing lower 4 panels
    add_local_box(f"{AREA}_mullion_lower", col, pivot, lcx - 0.042, lcx + 0.042, ly0, ly1, 0.22, 0.89, mat_wood, bevel=0.002)

    # 4 recessed beveled wood panels (2x2 lower grid matching 01, 02, 06) + molded trim beads
    panel_x = [(gx0, lcx - 0.042), (lcx + 0.042, gx1)]
    panel_z = [(0.22, 0.56), (0.65, 0.89)]
    for ix, (px0, px1) in enumerate(panel_x):
        for iz, (pz0, pz1) in enumerate(panel_z):
            # Recessed panel web
            add_local_box(f"{AREA}_panel_{ix}_{iz}", col, pivot, px0 - 0.004, px1 + 0.004, ly0 + 0.012, ly1 - 0.012, pz0 - 0.004, pz1 + 0.004, mat_wood)
            # Raised inner bevel boss on both faces
            add_local_box(f"{AREA}_panel_boss_{ix}_{iz}", col, pivot, px0 + 0.022, px1 - 0.022, ly0 + 0.006, ly1 - 0.006, pz0 + 0.022, pz1 - 0.022, mat_wood, bevel=0.005)
            # Molded bolection trim frames on interior & exterior sides
            for side, sy0, sy1 in (("in", ly0 - 0.003, ly0 + 0.013), ("out", ly1 - 0.013, ly1 + 0.003)):
                t = 0.014
                add_local_box(f"{AREA}_pm_{ix}_{iz}_{side}_b", col, pivot, px0, px1, sy0, sy1, pz0, pz0 + t, mat_wood, bevel=0.002)
                add_local_box(f"{AREA}_pm_{ix}_{iz}_{side}_t", col, pivot, px0, px1, sy0, sy1, pz1 - t, pz1, mat_wood, bevel=0.002)
                add_local_box(f"{AREA}_pm_{ix}_{iz}_{side}_l", col, pivot, px0, px0 + t, sy0, sy1, pz0 + t, pz1 - t, mat_wood, bevel=0.002)
                add_local_box(f"{AREA}_pm_{ix}_{iz}_{side}_r", col, pivot, px1 - t, px1, sy0, sy1, pz0 + t, pz1 - t, mat_wood, bevel=0.002)

    # Glass glazing beads (interior & exterior trim around upper frosted glass pane)
    for side, sy0, sy1 in (("in", ly0 + 0.002, ly0 + 0.018), ("out", ly1 - 0.018, ly1 - 0.002)):
        gt = 0.015
        add_local_box(f"{AREA}_gb_{side}_b", col, pivot, gx0, gx1, sy0, sy1, gz0, gz0 + gt, mat_wood, bevel=0.002)
        add_local_box(f"{AREA}_gb_{side}_t", col, pivot, gx0, gx1, sy0, sy1, gz1 - gt, gz1, mat_wood, bevel=0.002)
        add_local_box(f"{AREA}_gb_{side}_l", col, pivot, gx0, gx0 + gt, sy0, sy1, gz0 + gt, gz1 - gt, mat_wood, bevel=0.002)
        add_local_box(f"{AREA}_gb_{side}_r", col, pivot, gx1 - gt, gx1, sy0, sy1, gz0 + gt, gz1 - gt, mat_wood, bevel=0.002)

    # Upper diamond-wire frosted glass pane (z = 1.05 .. 1.92)
    y_glass = (ly0 + ly1) * 0.5
    add_local_box(f"{AREA}_glass_pane", col, pivot, gx0 + 0.005, gx1 - 0.005, y_glass - 0.004, y_glass + 0.004, gz0 + 0.005, gz1 - 0.005, mat_glass)
    make_diamond_wire_mesh(f"{AREA}_diamond_wire", col, gx0 + 0.014, gx1 - 0.014, y_glass, gz0 + 0.014, gz1 - 0.014, mat_wire, pivot)

    # --- 3. 3 HEAVY TARNISHED BRASS BARREL HINGES AT (hinge_x=+0.46, hinge_y=-0.20) ---
    # (REMOVED large shiny brass kickplate so peeling dark heritage green wood runs cleanly down to the bottom rail in Shot 06!)

    for i, hz in enumerate((0.28, 1.05, 1.80)):
        # Substantial aged brass butt-hinge barrel centered on local (0, 0) = world (hinge_x, hinge_y)
        add_local_cyl(f"{AREA}_hinge_barrel_{i}", col, pivot, (-0.008, -0.004, hz), 0.0115, 0.122, mat_brass, verts=16)
        add_local_cyl(f"{AREA}_hinge_finial_t_{i}", col, pivot, (-0.008, -0.004, hz + 0.066), 0.0135, 0.012, mat_brass, verts=16)
        add_local_cyl(f"{AREA}_hinge_finial_b_{i}", col, pivot, (-0.008, -0.004, hz - 0.066), 0.0135, 0.012, mat_brass, verts=16)
        # Edge leaf plate + heavy surface-mounted brass hinge straps on interior & exterior stile face!
        add_local_box(f"{AREA}_hinge_leaf_{i}", col, pivot, lx1 - 0.003, lx1 + 0.005, ly0 + 0.003, ly1 - 0.003, hz - 0.056, hz + 0.056, mat_brass)
        add_local_box(f"{AREA}_hinge_strap_in_{i}", col, pivot, lx1 - 0.048, lx1 + 0.003, ly0 - 0.004, ly0 + 0.001, hz - 0.054, hz + 0.054, mat_brass, bevel=0.001)
        add_local_box(f"{AREA}_hinge_strap_out_{i}", col, pivot, lx1 - 0.048, lx1 + 0.003, ly1 - 0.001, ly1 + 0.004, hz - 0.054, hz + 0.054, mat_brass, bevel=0.001)

    # --- 4. BRASS DOORKNOB, SUBSTANTIAL MORTISE ESCUTCHEON & DEADBOLT AT (handle_x=-0.39, handle_z=0.98) ---
    # CRITICAL: handle coordinates & knob protrusion kept 100% IDENTICAL so CAMERA's handle_in_frame == 0 is preserved!
    kx = D["handle_x"] - hx  # -0.39 - 0.46 = -0.85 (centered neatly on lock stile lx0..gx0 = -0.893..-0.781!)
    kz = D["handle_z"]       # 0.98
    dz_bolt = 1.13

    for side, y_face, sgn in (("in", ly0, -1.0), ("out", ly1, +1.0)):
        # Substantial antique brass mortise lock & deadbolt escutcheon backplate (flush <= 7mm off door face!)
        add_local_box(
            f"{AREA}_escutcheon_{side}", col, pivot,
            kx - 0.030, kx + 0.030,
            min(y_face, y_face + sgn * 0.007), max(y_face, y_face + sgn * 0.007),
            kz - 0.125, dz_bolt + 0.075, mat_brass, bevel=0.002
        )
        # Corner mounting screw studs on escutcheon plate
        for sx_e in (kx - 0.021, kx + 0.021):
            for sz_e in (kz - 0.112, dz_bolt + 0.062):
                add_local_cyl(f"{AREA}_escr_{side}_{sx_e:.2f}_{sz_e:.2f}", col, pivot, (sx_e, y_face + sgn * 0.0085, sz_e), 0.0035, 0.003, mat_brass, rot=(math.pi / 2, 0, 0), verts=8)
        # Rose collar & stem
        add_local_cyl(f"{AREA}_rose_{side}", col, pivot, (kx, y_face + sgn * 0.012, kz), 0.024, 0.012, mat_brass, rot=(math.pi / 2, 0, 0), verts=18)
        add_local_cyl(f"{AREA}_stem_{side}", col, pivot, (kx, y_face + sgn * 0.032, kz), 0.011, 0.036, mat_brass, rot=(math.pi / 2, 0, 0), verts=14)
        # Classic turned round brass doorknob (exact same coords & radius!)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.029, location=(kx, y_face + sgn * 0.060, kz))
        knob = bpy.context.active_object
        knob.name = f"{AREA}_knob_{side}"
        knob.scale = (1.0, 0.78, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        knob.data.materials.append(mat_brass)
        bkit.link_obj(knob, col)
        knob.parent = pivot

        # Upper mortise deadbolt cylinder bezel & thumbturn
        add_local_cyl(f"{AREA}_deadbolt_ring_{side}", col, pivot, (kx, y_face + sgn * 0.010, dz_bolt), 0.028, 0.018, mat_brass, rot=(math.pi / 2, 0, 0), verts=18)
        if side == "in":
            # Interior brass thumbturn lever
            add_local_box(f"{AREA}_deadbolt_thumb", col, pivot, kx - 0.006, kx + 0.006, y_face - 0.036, y_face - 0.014, dz_bolt - 0.020, dz_bolt + 0.020, mat_brass, bevel=0.002)

    # Interior vintage HK brass security chain slide rail mounted flush on lock stile at z = 1.44
    add_local_box(f"{AREA}_chain_slide", col, pivot, kx - 0.036, kx + 0.056, ly0 - 0.009, ly0 + 0.001, 1.425, 1.462, mat_brass, bevel=0.002)

    # Substantial lock-edge brass mortise face plate, latch bolt & deadbolt throw
    add_local_box(f"{AREA}_mortise_plate", col, pivot, lx0 - 0.004, lx0 + 0.002, ly0 + 0.008, ly1 - 0.008, kz - 0.115, dz_bolt + 0.055, mat_brass)
    add_local_box(f"{AREA}_latch_bolt", col, pivot, lx0 - 0.014, lx0, ly0 + 0.018, ly1 - 0.018, kz - 0.010, kz + 0.010, mat_brass, bevel=0.002)
    add_local_box(f"{AREA}_dead_bolt", col, pivot, lx0 - 0.006, lx0, ly0 + 0.016, ly1 - 0.016, dz_bolt - 0.014, dz_bolt + 0.014, mat_brass, bevel=0.002)

    # --- 4B. DEEP WARM AMBER-LIT HK TENEMENT HALLWAY INTERIOR (VISIBLE THROUGH OPEN DOOR IN SHOT 06!) ---
    build_tenement_hallway(col, mat_brass, mat_jamb)

    # --- 5. BAKE SMOOTH INWARD SWING & WRITE core/door.json ---
    bake_door_animation(pivot)

    # --- 6. ROUND 10 TECHNICAL BATCHING: static hallway/frame + rigid per-pivot leaf sub-meshes (< 80 objects!) ---
    def _batch_rigid_children(parent_obj, prefix_tag):
        bpy.context.view_layer.update()
        p_inv = parent_obj.matrix_world.inverted()
        groups = {}
        for ch in list(parent_obj.children):
            if ch.type != "MESH" or ch.data is None or ch.modifiers:
                continue
            if ch.animation_data and (ch.animation_data.action or ch.animation_data.drivers):
                continue
            mats_c = [ms.material for ms in ch.material_slots]
            if len(mats_c) != 1 or mats_c[0] is None:
                continue
            groups.setdefault(mats_c[0].name, []).append(ch)
        for mname, objs in groups.items():
            if len(objs) < 2:
                continue
            mat_m = bpy.data.materials.get(mname)
            bm_out = bmesh.new()
            uv_dst = bm_out.loops.layers.uv.new("UVMap")
            for o in objs:
                bm_s = bmesh.new()
                bm_s.from_mesh(o.data)
                mloc = p_inv @ o.matrix_world
                bmesh.ops.transform(bm_s, matrix=mloc, verts=bm_s.verts)
                if mloc.determinant() < 0:
                    bmesh.ops.reverse_faces(bm_s, faces=bm_s.faces)
                uv_s = bm_s.loops.layers.uv.active
                vmap = {v.index: bm_out.verts.new(v.co) for v in bm_s.verts}
                bm_out.verts.ensure_lookup_table()
                for f in bm_s.faces:
                    try:
                        nf = bm_out.faces.new([vmap[v.index] for v in f.verts])
                        nf.smooth = f.smooth
                        if uv_s is not None:
                            for ls, ld in zip(f.loops, nf.loops):
                                ld[uv_dst].uv = ls[uv_s].uv
                    except ValueError:
                        pass
                bm_s.free()
            safe_m = "".join(c if c.isalnum() or c == "_" else "_" for c in mname)[:28]
            bname = f"{prefix_tag}_{safe_m}"
            me_out = bpy.data.meshes.new(bname + "_me")
            bm_out.to_mesh(me_out)
            bm_out.free()
            if mat_m:
                me_out.materials.append(mat_m)
            bo = bpy.data.objects.new(bname, me_out)
            bo.parent = parent_obj
            col.objects.link(bo)
            for o in objs:
                old_me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if old_me and old_me.users == 0:
                    bpy.data.meshes.remove(old_me)

    _batch_rigid_children(pivot, f"{AREA}_leaf_batch")
    scr_piv = bpy.data.objects.get("DOOR_screen_hinge")
    if scr_piv:
        _batch_rigid_children(scr_piv, f"{AREA}_screen_batch")

    merged_d, created_d, pruned_d = bkit.batch_static_meshes(
        col, f"{AREA}_static_batch",
        exclude_fn=lambda o: o.name.startswith("DOOR_hinge") or o.name.startswith("DOOR_screen") or (o.parent is not None),
        max_objs_per_batch=500,
    )
    print(f"DOOR BATCHED: static_merged={merged_d}, created={created_d}, pruned={pruned_d}, remaining={len(col.all_objects)}", flush=True)

    bkit.publish(AREA, col)


if __name__ == "__main__":
    build()
