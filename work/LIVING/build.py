"""Build publish/LIVING.blend (collection LIVING) for Night Apartment to Neon City POV.
Covers:
- Large ornate vintage Persian/oriental woven rug (assets/tex/living_rug.png + dirty_carpet normal/roughness)
- ArmChair_01 at L.CHAIR (seat height ~0.43m, facing +Y rotated 8 deg toward coffee table/door, rich olive/taupe upholstery)
- sofa_02 along left wall (L.SOFA) + sculpted organic folded patterned throw blanket & terracotta cushion
- CoffeeTable_01 at L.COFFEE_TABLE (dark weathered walnut patina, top z~0.42m, clear of WALK_LANE_IN)
- Floor lamp at L.FLOOR_LAMP (warm pleated translucent/emissive linen shade centered at z=1.52 for LIGHT's point light)
- End table + classic ceramic-base table lamp beside sofa (matching 01_apartment_night.png, subtle emissive shade, NO extra lights)
- wooden_bookshelf_worn tucked in front-left corner stocked with book_encyclopedia_set_01 & calathea_orbifolia_01 potted plants
- hanging_picture_frame_01 on left wall with custom monochrome ink-wash landscape (assets/tex/wall_art_ink.png)
"""
import bpy, bmesh, os, sys, glob, math, random
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, bkit

AREA = "LIVING"


def world_bbox(objs):
    bpy.context.view_layer.update()
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for o in objs:
        if o.type != "MESH":
            continue
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def rest_on_z(root, objs, target_z):
    mn, _ = world_bbox(objs)
    if mn[2] < 1e8:
        root.location.z += target_z - mn[2]
        bpy.context.view_layer.update()


def heal_ph_images(model_id):
    """Ensure every appended image from a Poly Haven .blend resolves to a real absolute file."""
    tex_dir = os.path.join(bkit.ASSETS_PH, model_id, "textures")
    for im in bpy.data.images:
        if im.source != "FILE" or im.packed_file:
            continue
        cur = bpy.path.abspath(im.filepath)
        if os.path.isfile(cur):
            im.filepath = os.path.abspath(cur)
            continue
        base = os.path.basename(im.filepath.replace("\\", "/"))
        cand = os.path.join(tex_dir, base)
        if os.path.isfile(cand):
            im.filepath = os.path.abspath(cand)


def tint_material(mat, mult=(1.0, 1.0, 1.0), rough_add=0.0, rough_mul=1.0, coat=None, sat=None, val=None):
    """Adjust saturation/value and multiply the existing Base Color of an appended Poly Haven material."""
    if not mat or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    if mult != (1.0, 1.0, 1.0) or sat is not None or val is not None:
        inp = bsdf.inputs["Base Color"]
        if inp.links:
            src = inp.links[0].from_socket
            nt.links.remove(inp.links[0])
            if sat is not None or val is not None:
                hsv = nt.nodes.new("ShaderNodeHueSaturation")
                hsv.inputs["Saturation"].default_value = sat if sat is not None else 1.0
                hsv.inputs["Value"].default_value = val if val is not None else 1.0
                nt.links.new(src, hsv.inputs["Color"])
                src = hsv.outputs["Color"]
            if mult != (1.0, 1.0, 1.0):
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.inputs[7].default_value = (*mult, 1.0)
                nt.links.new(src, mix.inputs[6])
                src = mix.outputs[2]
            nt.links.new(src, inp)
        else:
            c = inp.default_value
            inp.default_value = (c[0] * mult[0], c[1] * mult[1], c[2] * mult[2], 1.0)
    if rough_add != 0.0 or rough_mul != 1.0:
        rinp = bsdf.inputs["Roughness"]
        if rinp.links:
            src = rinp.links[0].from_socket
            nt.links.remove(rinp.links[0])
            ma = nt.nodes.new("ShaderNodeMath")
            ma.operation = "MULTIPLY_ADD"
            ma.inputs[1].default_value = rough_mul
            ma.inputs[2].default_value = rough_add
            ma.use_clamp = True
            nt.links.new(src, ma.inputs[0])
            nt.links.new(ma.outputs["Value"], rinp)
        else:
            rinp.default_value = max(0.05, min(1.0, rinp.default_value * rough_mul + rough_add))
    if coat is not None and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.16


def build_rug(col):
    """Large vintage Persian woven rug under armchair, sofa, and coffee table."""
    rug_tex = os.path.join(ROOT, "assets", "tex", "living_rug.png")
    carpet_dir = os.path.join(bkit.ASSETS_PH, "dirty_carpet")

    mat = bpy.data.materials.new(f"{AREA}_persian_rug_mat")
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = bkit._load_img(rug_tex, "sRGB")
    nt.links.new(tc.outputs["UV"], t_col.inputs["Vector"])
    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])

    # Tile dirty_carpet normal & roughness for plush wool micro-texture
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 4.5, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    r_p = os.path.join(carpet_dir, "dirty_carpet_Rough_2k.jpg")
    n_p = os.path.join(carpet_dir, "dirty_carpet_nor_gl_2k.jpg")
    if os.path.isfile(r_p):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bkit._load_img(r_p, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        ma = nt.nodes.new("ShaderNodeMath")
        ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = 0.25
        ma.inputs[2].default_value = 0.72
        ma.use_clamp = True
        nt.links.new(tr.outputs["Color"], ma.inputs[0])
        nt.links.new(ma.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.88

    if os.path.isfile(n_p):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bkit._load_img(n_p, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.35
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.04
        bsdf.inputs["Sheen Roughness"].default_value = 0.85

    # Rug footprint: x = -3.32 .. -0.84 (w=2.48), y = -4.60 .. -1.64 (d=2.96), z = 0.001..0.007
    x0, x1 = -3.32, -0.84
    y0, y1 = -4.60, -1.64
    z_top = 0.006

    bm = bmesh.new()
    nx, ny = 24, 28
    verts = []
    for iy in range(ny + 1):
        row = []
        v = iy / float(ny)
        y = y0 + (y1 - y0) * v
        for ix in range(nx + 1):
            u = ix / float(nx)
            x = x0 + (x1 - x0) * u
            # Gently taper outer 2% edges down to floor + tiny organic wave
            edge = min(u, 1.0 - u, v, 1.0 - v)
            taper = min(1.0, edge / 0.03)
            wave = 0.0012 * math.sin(x * 3.1 + y * 2.4) * taper
            z = 0.001 + (z_top - 0.001) * taper + wave
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = ((co.x - x0) / (x1 - x0), (co.y - y0) / (y1 - y0))

    me = bpy.data.meshes.new(f"{AREA}_rug_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(f"{AREA}_persian_rug", me)
    col.objects.link(o)

    # Woven cream fringe tassels along the -Y and +Y ends
    mat_fringe = bkit.make_simple_pbr(f"{AREA}_rug_fringe_mat", (0.52, 0.46, 0.36), rough=0.92)
    bm_f = bmesh.new()
    n_t = 68
    for fy_end, sgn in ((y0, -1.0), (y1, +1.0)):
        for i in range(n_t):
            tx = x0 + 0.02 + (x1 - x0 - 0.04) * (i / float(n_t - 1))
            flen = 0.045 + 0.008 * math.sin(i * 2.7)
            tw = 0.008
            ret = bmesh.ops.create_cube(bm_f, size=1.0)
            for v in ret["verts"]:
                v.co = Vector((
                    tx + v.co.x * tw,
                    fy_end + sgn * (flen * 0.5) + v.co.y * flen,
                    0.0022 + v.co.z * 0.0024,
                ))
    me_f = bpy.data.meshes.new(f"{AREA}_rug_fringe_mesh")
    bm_f.to_mesh(me_f)
    bm_f.free()
    me_f.materials.append(mat_fringe)
    col.objects.link(bpy.data.objects.new(f"{AREA}_rug_fringe", me_f))


def build_sofa_soft_goods(col, sofa_root, sofa_objs):
    """Add plump terracotta cushion + organically draped folded knit throw blanket on sofa_02."""
    mn, mx = world_bbox(sofa_objs)
    # sofa_02 faces +X, back near x=-3.57, seat top ~0.41, front near x=-2.75, y=-3.45..-1.65
    # 1. Square pinched-corner terracotta sofa pillow tucked in near corner of sofa (matches 01_apartment_night.png)
    mat_cush = bkit.load_ph_pbr(
        f"{AREA}_cushion_fabric",
        "denim_fabric",
        uv_scale=(2.8, 2.8),
        color_mult=(0.56, 0.15, 0.10),
        rough_mul=1.0,
        rough_add=0.14,
        bump_strength=0.34,
    )
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3.14, -1.94, 0.56))
    cush = bpy.context.active_object
    cush.name = f"{AREA}_sofa_cushion"
    cush.scale = (0.14, 0.44, 0.40)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # Bevel first so corners stay gently square like a real throw pillow
    bev = cush.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.03
    bev.segments = 2
    sub = cush.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bpy.ops.object.modifier_apply(modifier=sub.name)
    for v in cush.data.vertices:
        # Puff center and softly pinch edges
        u = abs(v.co.y) / 0.22
        w = abs(v.co.z) / 0.20
        puff = max(0.0, 1.0 - 0.55 * (u * u + w * w))
        v.co.x *= 0.65 + 0.95 * puff
    cush.rotation_euler = (math.radians(-6.0), math.radians(-20.0), math.radians(-16.0))
    cush.data.materials.append(mat_cush)
    for p in cush.data.polygons:
        p.use_smooth = True
    bkit.link_obj(cush, col)

    # 2. Folded woven plaid throw blanket draped organically over the near backrest/seat of the sofa
    mat_throw = bpy.data.materials.new(f"{AREA}_throw_blanket_mat")
    nt = mat_throw.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    t_img = nt.nodes.new("ShaderNodeTexImage")
    t_img.image = bkit._load_img(os.path.join(ROOT, "assets", "tex", "throw_blanket.png"), "sRGB")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], t_img.inputs["Vector"])
    nt.links.new(t_img.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.15

    # Organic draped blanket with natural irregular folds & slightly angled hang
    bm = bmesh.new()
    profile = [
        (-3.52, 0.62),
        (-3.45, 0.72),
        (-3.32, 0.72),
        (-3.24, 0.56),
        (-3.14, 0.43),
        (-2.95, 0.42),
        (-2.78, 0.40),
        (-2.72, 0.28),
        (-2.74, 0.14),
    ]
    ny = 18
    y_start, y_end = -3.16, -2.56
    rows = []
    for iy in range(ny + 1):
        v = iy / float(ny)
        y = y_start + (y_end - y_start) * v
        row = []
        for ix, (px, pz) in enumerate(profile):
            u = ix / float(len(profile) - 1)
            # Soft asymmetric cloth pleats & slight diagonal drape
            skew_y = 0.06 * (u - 0.3) * math.sin(v * math.pi)
            fold = (0.018 * math.sin(v * math.pi * 6.0 + u * 2.1) + 0.008 * math.cos(v * math.pi * 11.0)) * (0.35 + 0.65 * math.sin(v * math.pi))
            row.append(bm.verts.new((px + fold, y + skew_y, pz + 0.012 * math.sin(v * math.pi * 5.0))))
        rows.append(row)

    uv_l = bm.loops.layers.uv.new("UVMap")
    for iy in range(ny):
        for ix in range(len(profile) - 1):
            f = bm.faces.new((rows[iy][ix], rows[iy][ix + 1], rows[iy + 1][ix + 1], rows[iy + 1][ix]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.x + 3.55) * 1.2, (lp.vert.co.y - y_start) / (y_end - y_start))

    me = bpy.data.meshes.new(f"{AREA}_throw_blanket_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_throw)
    o = bpy.data.objects.new(f"{AREA}_throw_blanket", me)
    col.objects.link(o)
    sol = o.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.016
    sol.offset = 0.0
    sub = o.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=sol.name)
    bpy.ops.object.modifier_apply(modifier=sub.name)


def make_pleated_shade_mat(name, emit_strength=1.5):
    """Warm pleated linen lampshade material: rich amber vertical pleat contrast + warm bulb core glow
    (calibrated for AgX so pleats stay crisp instead of clipping to flat white)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Vertical bulb-center falloff (brighter warm honey in middle, deeper amber at top/bottom rims)
    sub_z = nt.nodes.new("ShaderNodeMath")
    sub_z.operation = "SUBTRACT"
    sub_z.inputs[1].default_value = 0.48
    nt.links.new(sep.outputs["Z"], sub_z.inputs[0])
    abs_z = nt.nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    nt.links.new(sub_z.outputs["Value"], abs_z.inputs[0])

    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.0
    rmp.inputs["From Max"].default_value = 0.52
    rmp.inputs["To Min"].default_value = 1.0
    rmp.inputs["To Max"].default_value = 0.28
    rmp.clamp = True
    nt.links.new(abs_z.outputs["Value"], rmp.inputs["Value"])

    # Facing angle modulates each 3D pleat fold so vertical linen pleats read warmly under AgX!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    pleat_mod = nt.nodes.new("ShaderNodeMapRange")
    pleat_mod.inputs["From Min"].default_value = 0.0
    pleat_mod.inputs["From Max"].default_value = 1.0
    pleat_mod.inputs["To Min"].default_value = 1.15
    pleat_mod.inputs["To Max"].default_value = 0.42
    pleat_mod.clamp = True
    nt.links.new(lw.outputs["Facing"], pleat_mod.inputs["Value"])

    # Fine linen fabric grain
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 75.0
    ns.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    comb_f = nt.nodes.new("ShaderNodeMath")
    comb_f.operation = "MULTIPLY"
    nt.links.new(rmp.outputs["Result"], comb_f.inputs[0])
    nt.links.new(pleat_mod.outputs["Result"], comb_f.inputs[1])

    col_grad = nt.nodes.new("ShaderNodeMix")
    col_grad.data_type = "RGBA"
    col_grad.inputs[6].default_value = (0.48, 0.16, 0.03, 1.0)   # rich amber-ochre pleats/rims
    col_grad.inputs[7].default_value = (1.00, 0.50, 0.14, 1.0)   # warm 2700K tungsten core
    nt.links.new(comb_f.outputs["Value"], col_grad.inputs["Factor"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.68, 0.44, 0.22, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    nt.links.new(col_grad.outputs[2], bsdf.inputs["Emission Color"])

    em_mul = nt.nodes.new("ShaderNodeMath")
    em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = emit_strength
    nt.links.new(comb_f.outputs["Value"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.88, 0.48, 0.18, 1.0)

    mix_tr = nt.nodes.new("ShaderNodeMixShader")
    mix_tr.inputs["Fac"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], mix_tr.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_tr.inputs[2])

    # Let interior point light shadows pass smoothly through the warm linen shade
    sh_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    sh_tr.inputs["Color"].default_value = (0.88, 0.68, 0.44, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_tr.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(sh_tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def add_pleated_shade(name, col, cx, cy, z0, z1, r_bot, r_top, mat, pleats=36):
    """Build a classic open-top/open-bottom pleated tapered linen lampshade."""
    bm = bmesh.new()
    segs = pleats * 2
    n_rings = 6
    rings = []
    for ir in range(n_rings + 1):
        t = ir / float(n_rings)
        z = z0 + (z1 - z0) * t
        r_base = r_bot + (r_top - r_bot) * t
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            pleat = 0.0055 if (s % 2 == 0) else -0.0055
            r = r_base + pleat * (1.0 - 0.25 * t)
            ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        rings.append(ring)

    for ir in range(n_rings):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[ir][s], rings[ir][sn], rings[ir + 1][sn], rings[ir + 1][s]))
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def add_lathe_vase(name, col, cx, cy, z0, profile_rz, mat, segs=28):
    """Revolve a (r, z_rel) profile to create a smooth ceramic lamp vase or terracotta pot."""
    bm = bmesh.new()
    rings = []
    for r, zr in profile_rz:
        ring = [bm.verts.new((cx + r * math.cos(2.0 * math.pi * s / segs), cy + r * math.sin(2.0 * math.pi * s / segs), z0 + zr)) for s in range(segs)]
        rings.append(ring)
    uv_l = bm.loops.layers.uv.new("UVMap")
    z_max = max(zr for _, zr in profile_rz) or 1.0
    for ir in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[ir][s], rings[ir][sn], rings[ir + 1][sn], rings[ir + 1][s]))
            f.smooth = True
            for lp in f.loops:
                dx = lp.vert.co.x - cx
                dy = lp.vert.co.y - cy
                u = (math.atan2(dy, dx) / (2.0 * math.pi)) % 1.0
                v = (lp.vert.co.z - z0) / z_max
                lp[uv_l].uv = (u, v)
    # Cap bottom
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def build_lamps_and_end_table(col, mat_wood_dark, mat_brass):
    # 1. Floor Lamp centered exactly at L.FLOOR_LAMP (-2.55, -4.55, shade around z=1.52)
    fx, fy, fz = L.FLOOR_LAMP["x"], L.FLOOR_LAMP["y"], L.FLOOR_LAMP["z"]
    mat_shade_floor = make_pleated_shade_mat(f"{AREA}_floor_lamp_shade_mat", emit_strength=1.25)
    # Heavy cast brass & dark wood stepped base resting on rug (z=0.006)
    bkit.add_cylinder(f"{AREA}_flamp_base1", col, (fx, fy, 0.020), 0.165, 0.028, mat_brass, verts=28)
    bkit.add_cylinder(f"{AREA}_flamp_base2", col, (fx, fy, 0.045), 0.115, 0.024, mat_wood_dark, verts=24)
    bkit.add_cylinder(f"{AREA}_flamp_pole", col, (fx, fy, 0.72), 0.014, 1.34, mat_brass, verts=16)
    bkit.add_cylinder(f"{AREA}_flamp_collar", col, (fx, fy, 1.38), 0.026, 0.055, mat_brass, verts=18)
    bkit.add_cylinder(f"{AREA}_flamp_finial", col, (fx, fy, 1.72), 0.012, 0.036, mat_brass, verts=12)
    add_pleated_shade(f"{AREA}_flamp_shade", col, fx, fy, fz - 0.16, fz + 0.17, r_bot=0.24, r_top=0.13, mat=mat_shade_floor)

    # 2. Vintage wooden end table + classic hand-painted ceramic table lamp beside sofa (matches 01 & 06!)
    tx, ty = -3.26, -1.30
    tw, td, th = 0.46, 0.44, 0.56
    # End table top, apron, lower shelf & 4 tapered legs resting cleanly on z=0.0
    bkit.add_box(f"{AREA}_endtable_top", col, tx - tw * 0.5, tx + tw * 0.5, ty - td * 0.5, ty + td * 0.5, th - 0.028, th, mat_wood_dark, bevel=0.004)
    bkit.add_box(f"{AREA}_endtable_apron", col, tx - tw * 0.42, tx + tw * 0.42, ty - td * 0.42, ty + td * 0.42, th - 0.095, th - 0.028, mat_wood_dark)
    bkit.add_box(f"{AREA}_endtable_shelf", col, tx - tw * 0.42, tx + tw * 0.42, ty - td * 0.42, ty + td * 0.42, 0.16, 0.18, mat_wood_dark, bevel=0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bkit.add_box(
                f"{AREA}_endtable_leg_{sx}_{sy}", col,
                tx + sx * (tw * 0.42) - 0.018, tx + sx * (tw * 0.42) + 0.018,
                ty + sy * (td * 0.42) - 0.018, ty + sy * (td * 0.42) + 0.018,
                0.0, th - 0.028, mat_wood_dark, bevel=0.002
            )

    # Ceramic vase lamp base (assets/tex/lamp_ceramic.png)
    mat_cer = bpy.data.materials.new(f"{AREA}_lamp_ceramic_mat")
    nt = mat_cer.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    t_c = nt.nodes.new("ShaderNodeTexImage")
    t_c.image = bkit._load_img(os.path.join(ROOT, "assets", "tex", "lamp_ceramic.png"), "sRGB")
    nt.links.new(t_c.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    vase_prof = [
        (0.068, 0.00), (0.074, 0.025), (0.066, 0.045),
        (0.095, 0.11), (0.108, 0.19), (0.098, 0.27),
        (0.056, 0.33), (0.042, 0.37), (0.052, 0.395),
    ]
    bkit.add_cylinder(f"{AREA}_tlamp_foot", col, (tx, ty, th + 0.012), 0.076, 0.024, mat_brass, verts=24)
    add_lathe_vase(f"{AREA}_tlamp_vase", col, tx, ty, th + 0.022, vase_prof, mat_cer, segs=28)
    bkit.add_cylinder(f"{AREA}_tlamp_neck", col, (tx, ty, th + 0.445), 0.022, 0.068, mat_brass, verts=16)
    bkit.add_cylinder(f"{AREA}_tlamp_finial", col, (tx, ty, th + 0.785), 0.010, 0.030, mat_brass, verts=12)

    # Warm pleated linen lampshade (emissive shade only — NO Blender light object!)
    mat_shade_table = make_pleated_shade_mat(f"{AREA}_table_lamp_shade_mat", emit_strength=1.85)
    add_pleated_shade(f"{AREA}_tlamp_shade", col, tx, ty, th + 0.42, th + 0.75, r_bot=0.22, r_top=0.115, mat=mat_shade_table)


def make_warm_cream_shade_mat(name, emit_strength=2.4):
    """Warm golden-amber pleated fabric lampshade (2500K, subtle vertical pleat gradient, emit=2.4!)
    Calibrated so pleats & warm golden amber glow read crisply through WIN_LIVING in Shot 06 with ZERO white clipping!"""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Warm bulb-center vertical falloff (brightest warm honey in middle, deeper toasted amber at top/bottom rims)
    sub_z = nt.nodes.new("ShaderNodeMath"); sub_z.operation = "SUBTRACT"; sub_z.inputs[1].default_value = 0.48
    nt.links.new(sep.outputs["Z"], sub_z.inputs[0])
    abs_z = nt.nodes.new("ShaderNodeMath"); abs_z.operation = "ABSOLUTE"
    nt.links.new(sub_z.outputs["Value"], abs_z.inputs[0])
    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.0
    rmp.inputs["From Max"].default_value = 0.52
    rmp.inputs["To Min"].default_value = 1.05
    rmp.inputs["To Max"].default_value = 0.34
    rmp.clamp = True
    nt.links.new(abs_z.outputs["Value"], rmp.inputs["Value"])

    # Crisp vertical fabric pleat contrast using LayerWeight Facing modulation
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    pleat_mod = nt.nodes.new("ShaderNodeMapRange")
    pleat_mod.inputs["From Min"].default_value = 0.0
    pleat_mod.inputs["From Max"].default_value = 1.0
    pleat_mod.inputs["To Min"].default_value = 1.12
    pleat_mod.inputs["To Max"].default_value = 0.44
    pleat_mod.clamp = True
    nt.links.new(lw.outputs["Facing"], pleat_mod.inputs["Value"])

    # Subtle woven linen fabric micro-grain
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 65.0
    ns.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeMath"); comb.operation = "MULTIPLY"
    nt.links.new(rmp.outputs["Result"], comb.inputs[0])
    nt.links.new(pleat_mod.outputs["Result"], comb.inputs[1])

    col_grad = nt.nodes.new("ShaderNodeMix"); col_grad.data_type = "RGBA"
    col_grad.inputs[6].default_value = (0.58, 0.24, 0.045, 1.0)  # deep warm toasted amber pleats/rims
    col_grad.inputs[7].default_value = (1.00, 0.62, 0.19, 1.0)   # rich 2500K golden-amber glow core
    nt.links.new(comb.outputs["Value"], col_grad.inputs["Factor"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.52, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    nt.links.new(col_grad.outputs[2], bsdf.inputs["Emission Color"])

    em_mul = nt.nodes.new("ShaderNodeMath"); em_mul.operation = "MULTIPLY"
    em_mul.inputs[1].default_value = emit_strength
    nt.links.new(comb.outputs["Value"], em_mul.inputs[0])
    nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    sh_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    sh_tr.inputs["Color"].default_value = (0.94, 0.72, 0.40, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(sh_tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_lush_window_plant(name, col, cx, cy, z0, mat_terra, mat_soil, seed=77):
    """ONE organic, asymmetrical lived-in potted houseplant (Round 9 Shot 06 upgrade!):
    - Weathered mottled terracotta clay pot + drip saucer
    - 17 asymmetrical curved drooping branching stems of varied heights (0.14..0.52m) & angles
    - Broad ovate/heart-shaped drooping emerald-jade leaves with natural curl & petiole stalks
      catching golden table-lamp rim light on the left & deep leafy shadow on the right (Gold 06!)
    """
    rng = random.Random(seed)

    # Weathered terracotta clay shader (mottled mineral salt rim & damp base, NOT flat orange!)
    mat_pot = bpy.data.materials.get(f"{AREA}_weathered_terracotta")
    if mat_pot is None:
        mat_pot = bpy.data.materials.new(f"{AREA}_weathered_terracotta")
        nt_p = mat_pot.node_tree
        bsdf_p = nt_p.nodes["Principled BSDF"]
        g_p = nt_p.nodes.new("ShaderNodeNewGeometry")
        ns_p = nt_p.nodes.new("ShaderNodeTexNoise")
        ns_p.inputs["Scale"].default_value = 14.0
        ns_p.inputs["Detail"].default_value = 9.0
        ns_p.inputs["Roughness"].default_value = 0.72
        nt_p.links.new(g_p.outputs["Position"], ns_p.inputs["Vector"])
        mx_p = nt_p.nodes.new("ShaderNodeMix"); mx_p.data_type = "RGBA"
        mx_p.inputs[6].default_value = (0.20, 0.088, 0.048, 1.0)  # damp aged dark clay
        mx_p.inputs[7].default_value = (0.36, 0.175, 0.102, 1.0)  # weathered dusty terracotta
        nt_p.links.new(ns_p.outputs["Fac"], mx_p.inputs["Factor"])
        nt_p.links.new(mx_p.outputs[2], bsdf_p.inputs["Base Color"])
        bsdf_p.inputs["Roughness"].default_value = 0.84
        bmp_p = nt_p.nodes.new("ShaderNodeBump")
        bmp_p.inputs["Strength"].default_value = 0.18
        bmp_p.inputs["Distance"].default_value = 0.002
        nt_p.links.new(ns_p.outputs["Fac"], bmp_p.inputs["Height"])
        nt_p.links.new(bmp_p.outputs["Normal"], bsdf_p.inputs["Normal"])

    # Terracotta saucer + weathered hand-thrown pot resting squarely on z0
    saucer_prof = [(0.082, 0.0), (0.098, 0.022), (0.094, 0.026), (0.076, 0.010)]
    add_lathe_vase(f"{name}_saucer", col, cx, cy, z0, saucer_prof, mat_pot, segs=24)
    pot_prof = [
        (0.068, 0.012), (0.088, 0.125), (0.102, 0.168),
        (0.110, 0.176), (0.108, 0.204), (0.095, 0.206), (0.086, 0.178),
    ]
    add_lathe_vase(f"{name}_pot", col, cx, cy, z0, pot_prof, mat_pot, segs=26)
    bkit.add_cylinder(f"{name}_soil", col, (cx, cy, z0 + 0.178), 0.088, 0.024, mat_soil, verts=20)

    mat_stem = bkit.make_simple_pbr(f"{AREA}_plant_stem_mat", (0.036, 0.072, 0.024), rough=0.62)
    mat_leaf = bpy.data.materials.get(f"{AREA}_emerald_leaf_mat")
    if mat_leaf is None:
        mat_leaf = bpy.data.materials.new(f"{AREA}_emerald_leaf_mat")
        nt = mat_leaf.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        g_l = nt.nodes.new("ShaderNodeNewGeometry")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 8.5
        ns.inputs["Detail"].default_value = 6.0
        nt.links.new(g_l.outputs["Position"], ns.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = (0.014, 0.062, 0.018, 1.0)  # deep lush shadowed forest-emerald
        mx.inputs[7].default_value = (0.056, 0.155, 0.038, 1.0)  # warm-lit olive-jade leaf highlight
        nt.links.new(ns.outputs["Fac"], mx.inputs["Factor"])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.36
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.32
            bsdf.inputs["Coat Roughness"].default_value = 0.20
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.28

    bm_stem = bmesh.new()
    bm_leaf = bmesh.new()
    soil_z = z0 + 0.184

    def _add_tube_seg(bm, p0, p1, r0, r1, sides=5):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 1e-4:
            return
        z_ax = d.normalized()
        up = Vector((0, 0, 1)) if abs(z_ax.z) < 0.92 else Vector((1, 0, 0))
        x_ax = z_ax.cross(up).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        r_a, r_b = [], []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            c, sn = math.cos(ang), math.sin(ang)
            r_a.append(bm.verts.new(v0 + (x_ax * c + y_ax * sn) * r0))
            r_b.append(bm.verts.new(v1 + (x_ax * c + y_ax * sn) * r1))
        for s in range(sides):
            sn = (s + 1) % sides
            f = bm.faces.new((r_a[s], r_a[sn], r_b[sn], r_b[s]))
            f.smooth = True

    def _add_ovate_leaf(bm, base_pt, fwd_dir, leaf_len, leaf_w, droop_amt, roll_rad):
        f_ax = Vector(fwd_dir).normalized()
        up = Vector((0, 0, 1))
        side_ax = f_ax.cross(up)
        if side_ax.length < 1e-3:
            side_ax = Vector((1, 0, 0))
        else:
            side_ax.normalize()
        up_ax = side_ax.cross(f_ax).normalized()
        # Apply gentle organic leaf roll around f_ax
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        s_rot = side_ax * cr + up_ax * sr
        u_rot = -side_ax * sr + up_ax * cr

        segs_l = 5
        mids, lefts, rights = [], [], []
        bp = Vector(base_pt)
        for k in range(segs_l + 1):
            t = k / float(segs_l)
            # Broad ovate/heart-shaped silhouette (fuller near base t=0.35, tapered pointed tip)
            w_prof = math.sin(math.pi * (t ** 0.72)) * (1.0 - 0.15 * t)
            w_cur = leaf_w * 0.5 * w_prof
            # Natural arched rise then drooping tip
            arch = leaf_len * (0.14 * math.sin(t * math.pi) - droop_amt * (t ** 1.85))
            pos = bp + f_ax * (leaf_len * t) + u_rot * arch
            cup = w_cur * 0.18
            mids.append(bm.verts.new(pos - u_rot * (cup * 0.5)))
            lefts.append(bm.verts.new(pos + s_rot * w_cur + u_rot * cup))
            rights.append(bm.verts.new(pos - s_rot * w_cur + u_rot * cup))
        for k in range(segs_l):
            f1 = bm.faces.new((mids[k], lefts[k], lefts[k + 1], mids[k + 1]))
            f2 = bm.faces.new((mids[k], mids[k + 1], rights[k + 1], rights[k]))
            f1.smooth = True
            f2.smooth = True

    # 17 asymmetrical organic stems:
    #   - 4 tall curving airy stems leaning subtly toward +X (toward lamp) and -X (right edge of pane)
    #   - 7 mid-height arching leafy branches filling the organic asymmetrical crown
    #   - 6 shorter cascading/drooping stems spilling gently over the weathered terracotta rim!
    stem_specs = [
        # (az_deg, height, reach, droop, n_leaves, leaf_scale)
        # Tall asymmetrical upper sprays (taller toward right/back, softer toward lamp!)
        (162, 0.50, 0.16, 0.08, 4, 1.05),
        (125, 0.45, 0.19, 0.10, 4, 1.00),
        (210, 0.48, 0.17, 0.09, 4, 1.02),
        ( 48, 0.36, 0.18, 0.12, 3, 0.95),
        # Mid-crown organic asymmetrical branches
        ( 15, 0.31, 0.22, 0.14, 3, 0.98),
        ( 84, 0.34, 0.21, 0.13, 3, 1.04),
        (145, 0.37, 0.24, 0.15, 4, 1.08),
        (188, 0.33, 0.25, 0.16, 3, 1.02),
        (238, 0.30, 0.21, 0.14, 3, 0.96),
        (285, 0.27, 0.20, 0.15, 3, 0.92),
        (332, 0.29, 0.22, 0.16, 3, 0.95),
        # Shorter cascading/drooping tendrils draping over the pot rim (lived-in natural silhouette!)
        ( 32, 0.16, 0.23, 0.22, 3, 0.88),
        ( 95, 0.18, 0.24, 0.24, 3, 0.86),
        (158, 0.17, 0.25, 0.22, 3, 0.90),
        (215, 0.15, 0.22, 0.25, 3, 0.85),
        (268, 0.14, 0.21, 0.24, 2, 0.82),
        (312, 0.16, 0.23, 0.21, 3, 0.86),
    ]
    for si, (az_d, sh, reach, droop, n_lvs, lsc) in enumerate(stem_specs):
        az = math.radians(az_d + rng.uniform(-9.0, 9.0))
        ca, sa = math.cos(az), math.sin(az)
        bx = cx + ca * rng.uniform(0.005, 0.042)
        by = cy + sa * rng.uniform(0.005, 0.042)

        # Build curved 5-point organic stem
        pts = []
        n_seg = 5
        for k in range(n_seg + 1):
            t = k / float(n_seg)
            # Gentle S-curve lateral sway
            sway = 0.018 * math.sin(t * math.pi + si * 1.3)
            r_cur = reach * (t ** 1.12)
            z_cur = soil_z + sh * math.sin(t * math.pi * 0.56) - droop * (t ** 2.2)
            px = bx + ca * r_cur - sa * sway
            py = by + sa * r_cur + ca * sway
            pts.append(Vector((px, py, z_cur)))

        for k in range(n_seg):
            r0 = 0.0042 * (1.0 - 0.55 * (k / n_seg))
            r1 = 0.0042 * (1.0 - 0.55 * ((k + 1) / n_seg))
            _add_tube_seg(bm_stem, pts[k], pts[k + 1], r0, r1, sides=5)

        # Place broad drooping leaves along the upper half + tip of each stem
        for li in range(n_lvs):
            t_idx = min(n_seg, max(2, int(round(2 + (n_seg - 2) * ((li + 1) / float(n_lvs))))))
            p_base = pts[t_idx]
            tang = (pts[min(n_seg, t_idx)] - pts[max(0, t_idx - 1)]).normalized()
            # Alternate leaves slightly left/right off the stem with natural downward droop
            side_sgn = 1.0 if ((li + si) % 2 == 0) else -1.0
            lat = Vector((-sa, ca, 0.0)) * (side_sgn * rng.uniform(0.28, 0.62) if li < n_lvs - 1 else rng.uniform(-0.15, 0.15))
            lf_dir = (tang + lat + Vector((0.0, 0.0, rng.uniform(-0.32, 0.08)))).normalized()
            lf_len = rng.uniform(0.085, 0.135) * lsc * (0.85 + 0.25 * (li / max(1, n_lvs - 1)))
            lf_w = lf_len * rng.uniform(0.56, 0.76)
            lf_droop = rng.uniform(0.30, 0.56)
            lf_roll = rng.uniform(-0.42, 0.42)
            _add_ovate_leaf(bm_leaf, p_base, lf_dir, lf_len, lf_w, lf_droop, lf_roll)

    bmesh.ops.recalc_face_normals(bm_stem, faces=bm_stem.faces)
    me_st = bpy.data.meshes.new(f"{name}_stems_mesh")
    bm_stem.to_mesh(me_st); bm_stem.free()
    me_st.materials.append(mat_stem)
    col.objects.link(bpy.data.objects.new(f"{name}_stems", me_st))

    bmesh.ops.recalc_face_normals(bm_leaf, faces=bm_leaf.faces)
    me_lf = bpy.data.meshes.new(f"{name}_foliage_mesh")
    bm_leaf.to_mesh(me_lf); bm_leaf.free()
    me_lf.materials.append(mat_leaf)
    o = bpy.data.objects.new(f"{name}_foliage", me_lf)
    col.objects.link(o)
    return o


def build_window_vignette(col, mat_wood_dark, mat_brass, mat_terra, mat_soil):
    """Cozy inhabited window vignette right inside WIN_LIVING (v2 Hill-Climb Round 1 for Shot 06!):
    Ray-verified directly inside the visible clear lower glass of WIN_LIVING (f1260 ndc_x=+0.75..+1.00),
    strictly clear of the radiator (y=-0.37..-0.245) and camera walk path:
      - Small vintage wooden side table at (-1.52, -0.74), top z=0.62m
      - Warm golden-amber pleated fabric lampshade (2500K, emit=2.4 — ZERO white clipping!)
      - LUSH dark-green potted leafy houseplant right on the interior right windowsill at (-1.96, -0.46)
        (ndc_x ~ 0.94 — exact right-edge match to Ref 06!) + companion lush pot at (-2.42, -0.48)
      - Cozy cream-lace draped vintage settee back + warm framed picture visible in the golden glow!
    """
    tx, ty = -1.52, -0.74
    tw, td, th = 0.58, 0.38, 0.62
    bkit.add_box(f"{AREA}_wintable_top", col, tx - tw * 0.5, tx + tw * 0.5, ty - td * 0.5, ty + td * 0.5, th - 0.026, th, mat_wood_dark, bevel=0.004)
    bkit.add_box(f"{AREA}_wintable_apron", col, tx - tw * 0.44, tx + tw * 0.44, ty - td * 0.42, ty + td * 0.42, th - 0.088, th - 0.026, mat_wood_dark)
    bkit.add_box(f"{AREA}_wintable_shelf", col, tx - tw * 0.44, tx + tw * 0.44, ty - td * 0.42, ty + td * 0.42, 0.18, 0.20, mat_wood_dark, bevel=0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bkit.add_box(
                f"{AREA}_wintable_leg_{sx}_{sy}", col,
                tx + sx * (tw * 0.44) - 0.016, tx + sx * (tw * 0.44) + 0.016,
                ty + sy * (td * 0.42) - 0.016, ty + sy * (td * 0.42) + 0.016,
                0.0, th - 0.026, mat_wood_dark, bevel=0.002,
            )

    # Warm golden-amber pleated fabric table lamp at (-1.52, -0.74), shade z=0.88..1.16m (emit=2.4!)
    lx, ly = -1.52, -0.74
    mat_cer = bpy.data.materials.get(f"{AREA}_lamp_ceramic_mat") or bkit.make_simple_pbr(f"{AREA}_winlamp_cer", (0.76, 0.66, 0.52), rough=0.26, coat=0.55)
    vase_prof = [
        (0.056, 0.00), (0.062, 0.022), (0.054, 0.042),
        (0.080, 0.095), (0.088, 0.155), (0.076, 0.215),
        (0.044, 0.255), (0.036, 0.280),
    ]
    bkit.add_cylinder(f"{AREA}_winlamp_foot", col, (lx, ly, th + 0.010), 0.064, 0.020, mat_brass, verts=24)
    add_lathe_vase(f"{AREA}_winlamp_vase", col, lx, ly, th + 0.018, vase_prof, mat_cer, segs=28)
    bkit.add_cylinder(f"{AREA}_winlamp_neck", col, (lx, ly, th + 0.295), 0.018, 0.055, mat_brass, verts=16)
    bkit.add_cylinder(f"{AREA}_winlamp_finial", col, (lx, ly, 1.185), 0.009, 0.026, mat_brass, verts=12)

    mat_win_shade = make_warm_cream_shade_mat(f"{AREA}_win_lamp_shade_mat", emit_strength=2.6)
    add_pleated_shade(f"{AREA}_winlamp_shade", col, lx, ly, 0.88, 1.16, r_bot=0.175, r_top=0.105, mat=mat_win_shade, pleats=36)

    # Cozy soft warm 2400K practical point light inside the ONE pleated table lamp shade
    # (calibrated to 11.5W so the ONE golden-amber pleated lamp is the sole bright focal point — ZERO competing bright blobs!)
    lp = bpy.data.lights.new(f"{AREA}_winlamp_light", "POINT")
    lp.energy = 11.5
    lp.color = (1.00, 0.46, 0.13)
    lp.shadow_soft_size = 0.12
    lo = bpy.data.objects.new(f"{AREA}_winlamp_light", lp)
    lo.location = (lx, ly, 0.96)
    lo.visible_camera = False
    lo.visible_glossy = False
    lo.visible_transmission = False
    col.objects.link(lo)

    # ONE single organic, asymmetrical lived-in potted houseplant tucked right beside the window sill!
    # (Round 9: removes R8's duplicated spiky second plant — authentic Gold 06 single lush asymmetrical plant!)
    bkit.add_box(f"{AREA}_winplant_stand", col, -2.26, -1.94, -0.60, -0.39, 0.0, 0.68, mat_wood_dark, bevel=0.003)
    build_lush_window_plant(f"{AREA}_win_plant_hero", col, -2.10, -0.49, 0.68, mat_terra, mat_soil, seed=79)

    # Subtle cozy vintage settee backrest pushed back into warm interior depth (y=-1.38..-1.22) with dark muted antique-cream lace
    # (NEVER bright white right behind the bulb -> eliminates R6's competing bright rectangular blob in Shot 06!)
    mat_settee = bkit.make_simple_pbr(f"{AREA}_win_settee_cloth", (0.18, 0.12, 0.075), rough=0.90)
    mat_lace = bkit.make_simple_pbr(f"{AREA}_win_lace_drape", (0.28, 0.21, 0.13), rough=0.92)
    bkit.add_box(f"{AREA}_win_settee_back", col, -2.02, -1.36, -1.38, -1.24, 0.36, 0.86, mat_settee, bevel=0.032)
    bkit.add_box(f"{AREA}_win_settee_lace", col, -1.92, -1.46, -1.39, -1.22, 0.66, 0.88, mat_lace, bevel=0.015)

    # Stacked hardcover books + glazed ceramic mug & saucer on side table beside the ONE table lamp!
    mat_bk1 = bkit.make_simple_pbr(f"{AREA}_winbook_1", (0.42, 0.15, 0.11), rough=0.78)
    mat_bk2 = bkit.make_simple_pbr(f"{AREA}_winbook_2", (0.20, 0.30, 0.22), rough=0.80)
    mat_bk3 = bkit.make_simple_pbr(f"{AREA}_winbook_3", (0.18, 0.22, 0.36), rough=0.78)
    mat_bk4 = bkit.make_simple_pbr(f"{AREA}_winbook_4", (0.56, 0.42, 0.22), rough=0.80)
    mat_mug = bkit.make_simple_pbr(f"{AREA}_win_mug_cer", (0.78, 0.72, 0.60), rough=0.16, coat=0.75)
    bkit.add_box(f"{AREA}_win_book1", col, -1.78, -1.64, -0.84, -0.62, th, th + 0.028, mat_bk1, bevel=0.002)
    bkit.add_box(f"{AREA}_win_book2", col, -1.76, -1.63, -0.82, -0.63, th + 0.028, th + 0.052, mat_bk2, bevel=0.002)
    # Ceramic tea/coffee mug & saucer right beside lamp catching warm 2400K rim highlights
    mx_c, my_c = -1.33, -0.65
    bkit.add_cylinder(f"{AREA}_win_saucer", col, (mx_c, my_c, th + 0.008), 0.058, 0.014, mat_mug, verts=18)
    bkit.add_cylinder(f"{AREA}_win_mug", col, (mx_c, my_c, th + 0.058), 0.038, 0.092, mat_mug, verts=18)
    bkit.add_box(f"{AREA}_win_mug_handle", col, mx_c + 0.034, mx_c + 0.056, my_c - 0.006, my_c + 0.006, th + 0.034, th + 0.084, mat_mug, bevel=0.003)

    # Round 8 Domestic Interior Depth Layering behind the raised blinds (100% clear of WALK_LANE_IN!):
    # Warm vintage walnut low bookcase/divider cabinet (x=-1.26..-0.86, y=-1.52..-1.18, z=0.0..1.34)
    # stocked with varied books, ceramic bowl, framed ink-wash wall art & subtle warm recessed back wall!
    bx0, bx1 = -1.26, -0.86
    by0, by1 = -1.52, -1.18
    bh = 1.34
    mat_back_warm = bkit.make_simple_pbr(f"{AREA}_win_recess_wall", (0.24, 0.16, 0.095), rough=0.86)
    bkit.add_box(f"{AREA}_win_bc_side_l", col, bx0, bx0 + 0.026, by0, by1, 0.0, bh, mat_wood_dark, bevel=0.002)
    bkit.add_box(f"{AREA}_win_bc_side_r", col, bx1 - 0.026, bx1, by0, by1, 0.0, bh, mat_wood_dark, bevel=0.002)
    bkit.add_box(f"{AREA}_win_bc_back", col, bx0, bx1, by0, by0 + 0.020, 0.0, bh, mat_back_warm)
    for si_b, sz_b in enumerate((0.06, 0.42, 0.74, 1.04, bh)):
        bkit.add_box(f"{AREA}_win_bc_sh_{si_b}", col, bx0, bx1, by0, by1, sz_b - 0.022, sz_b, mat_wood_dark, bevel=0.002)
    # Stock upper visible shelves (z=0.74 & z=1.04) with leaning/standing colorful books & ceramic bowl
    bk_mats = (mat_bk1, mat_bk2, mat_bk3, mat_bk4, mat_wood_dark)
    for si_r, sz_s in enumerate((0.74, 1.04)):
        for bi_k in range(7):
            kx0 = bx0 + 0.042 + bi_k * 0.044
            bh_k = 0.19 + 0.035 * math.sin(bi_k * 2.1 + si_r)
            bkit.add_box(f"{AREA}_win_bc_bk_{si_r}_{bi_k}", col, kx0, kx0 + 0.036, by0 + 0.05, by1 - 0.04, sz_s, sz_s + bh_k, bk_mats[(bi_k + si_r * 2) % len(bk_mats)], bevel=0.002)
    # Framed ink-wash landscape print leaning warmly on top of the low bookcase (visible behind lamp in Shot 06!)
    mat_win_art = bpy.data.materials.new(f"{AREA}_win_framed_art_mat")
    nt_wa = mat_win_art.node_tree
    bsdf_wa = nt_wa.nodes["Principled BSDF"]
    ti_wa = nt_wa.nodes.new("ShaderNodeTexImage")
    ti_wa.image = bkit._load_img(os.path.join(ROOT, "assets", "tex", "wall_art_ink.png"), "sRGB")
    nt_wa.links.new(ti_wa.outputs["Color"], bsdf_wa.inputs["Base Color"])
    bsdf_wa.inputs["Roughness"].default_value = 0.42
    ax0, ax1 = bx0 + 0.03, bx1 - 0.03
    az0, az1 = bh + 0.005, bh + 0.36
    bkit.add_box(f"{AREA}_win_art_frame", col, ax0 - 0.018, ax1 + 0.018, by0 + 0.05, by0 + 0.085, az0 - 0.012, az1 + 0.018, mat_wood_dark, bevel=0.003)
    me_wa = bpy.data.meshes.new(f"{AREA}_win_art_quad_me")
    me_wa.from_pydata([(ax0, by0 + 0.088, az0), (ax1, by0 + 0.088, az0), (ax1, by0 + 0.088, az1), (ax0, by0 + 0.088, az1)], [], [(0, 1, 2, 3)])
    me_wa.uv_layers.new(name="UVMap")
    uv_wa = me_wa.uv_layers.active.data
    uv_wa[0].uv = (0, 0); uv_wa[1].uv = (1, 0); uv_wa[2].uv = (1, 1); uv_wa[3].uv = (0, 1)
    me_wa.materials.append(mat_win_art)
    col.objects.link(bpy.data.objects.new(f"{AREA}_win_art_quad", me_wa))
    # Secondary small framed vintage print on warm back wall behind settee/plant (adds authentic Gold 06 domestic depth!)
    bkit.add_box(f"{AREA}_win_art2_frame", col, -2.16, -1.78, -1.535, -1.505, 1.06, 1.44, mat_wood_dark, bevel=0.003)
    me_wa2 = bpy.data.meshes.new(f"{AREA}_win_art2_quad_me")
    me_wa2.from_pydata([(-2.14, -1.502, 1.08), (-1.80, -1.502, 1.08), (-1.80, -1.502, 1.42), (-2.14, -1.502, 1.42)], [], [(0, 1, 2, 3)])
    me_wa2.uv_layers.new(name="UVMap")
    uv_wa2 = me_wa2.uv_layers.active.data
    uv_wa2[0].uv = (0, 0); uv_wa2[1].uv = (1, 0); uv_wa2[2].uv = (1, 1); uv_wa2[3].uv = (0, 1)
    me_wa2.materials.append(mat_win_art)
    col.objects.link(bpy.data.objects.new(f"{AREA}_win_art2_quad", me_wa2))
    # Subtle warm recessed interior backdrop accent behind bookcase so Shot 06 reads cozy & deep (NOT flat black void!)
    bkit.add_box(f"{AREA}_win_recess_panel", col, -2.36, -0.84, -1.56, -1.53, 0.35, 1.85, mat_back_warm)

    # SHELL supplies the raised Venetian slats. Add woven ladder tapes and
    # a loose weighted cord to the raised bottom rail, behind the wet glass.
    window = L.WIN_LIVING
    rail = window["z0"]+.42*(window["z1"]-window["z0"])
    tape = bkit.make_simple_pbr("LIVING_cotton_tape",(.20,.137,.076),rough=.71)
    for dx in (-.67,-.12,.12,.67):
        x = window["x"]+dx
        bkit.add_box("LIVING_ladder_tape",col,x-.005,x+.005,-.169,-.166,rail,window["z1"]-.04,tape)
    cord = [(window["x"]+.71+.019*math.sin(i*.35),-.147,rail-i*.021) for i in range(13)]
    bkit.add_neon_tube_path("LIVING_blind_pull",col,cord,radius=.0016,mat=tape)
    bkit.add_cylinder("LIVING_blind_weight",col,cord[-1],.008,.032,mat_brass,verts=12)
    # Subtle pleated scalloped lace on the pushed-back settee and a row of worn bound volumes.
    for i in range(17):
        x = -1.90+.026*i
        z = .825+.010*math.sin(i*1.5)
        bkit.add_box("LIVING_lace_fold",col,x,x+.018,-1.240,-1.216+.004*math.cos(i),z,.882,mat_lace,bevel=.004)
    for i,m in enumerate((mat_bk2,mat_wood_dark,mat_bk1,mat_brass,mat_bk2)):
        x = -1.4+.028*i
        bkit.add_box("LIVING_ledger",col,x,x+.025,-.838,-.673,th,th+.184+.018*math.sin(i*1.9),m,bevel=.002)
    for y in (-.739,-.709):
        bkit.add_box("LIVING_ledger_bookend",col,-1.261,-1.255,y,y+.021,th,th+.121,mat_brass,bevel=.002)

    # Subtle exterior raindrop-beaded reflective glass + weathered dirty aluminum sliding frame tracks over WIN_LIVING!
    # Seated at y = -0.022 (cleanly in front of SHELL glass at y = -0.092, zero Z-fighting!)
    # Keeps warm pleated lampshade, lush potted window plants, lace sofa & framed art 100% warmly visible inside!
    WL = L.WIN_LIVING
    wx0, wx1 = WL["x"] - WL["w"] * 0.5, WL["x"] + WL["w"] * 0.5
    wz0, wz1 = WL["z0"], WL["z1"]
    wcx = WL["x"]

    mat_alum_dirty = bkit.make_simple_pbr(f"{AREA}_win_alum_dirty", (0.22, 0.23, 0.21), rough=0.46, metallic=0.74, coat=0.42)
    # Weathered dirty aluminum sliding window outer track frame & slim center meeting stile
    ft = 0.028
    y_trk0, y_trk1 = -0.036, 0.006
    bkit.add_box(f"{AREA}_wtrk_bot", col, wx0 + 0.008, wx1 - 0.008, y_trk0, y_trk1, wz0 + 0.024, wz0 + 0.024 + ft, mat_alum_dirty, bevel=0.002)
    bkit.add_box(f"{AREA}_wtrk_top", col, wx0 + 0.008, wx1 - 0.008, y_trk0, y_trk1, wz1 - 0.006 - ft, wz1 - 0.006, mat_alum_dirty, bevel=0.002)
    bkit.add_box(f"{AREA}_wtrk_l",   col, wx0 + 0.008, wx0 + 0.008 + ft, y_trk0, y_trk1, wz0 + 0.024, wz1 - 0.006, mat_alum_dirty, bevel=0.002)
    bkit.add_box(f"{AREA}_wtrk_r",   col, wx1 - 0.008 - ft, wx1 - 0.008, y_trk0, y_trk1, wz0 + 0.024, wz1 - 0.006, mat_alum_dirty, bevel=0.002)
    # Slim weathered aluminum vertical sliding meeting rail + lower rail track bead
    bkit.add_box(f"{AREA}_wtrk_mid", col, wcx - 0.015, wcx + 0.015, y_trk0 + 0.004, y_trk1 - 0.004, wz0 + 0.048, wz1 - 0.032, mat_alum_dirty, bevel=0.002)
    bkit.add_box(f"{AREA}_wtrk_sill_rail", col, wx0 + 0.030, wx1 - 0.030, y_trk0 + 0.012, y_trk1 + 0.002, wz0 + 0.046, wz0 + 0.056, mat_alum_dirty)

    # Round 8 physical clear rain-beaded exterior window glass shader:
    # Dual-scale specular raindrop beading normal map + vertical rainwater trickle streaks,
    # Fresnel-weighted wet specular sheen — crisp realistic water beading, ZERO fairy-light dots!
    mat_rglass = bpy.data.materials.new(f"{AREA}_win_rain_beaded_glass")
    nt_rg = mat_rglass.node_tree
    nt_rg.nodes.clear()
    out_rg = nt_rg.nodes.new("ShaderNodeOutputMaterial")
    lp_rg = nt_rg.nodes.new("ShaderNodeLightPath")
    tr_rg = nt_rg.nodes.new("ShaderNodeBsdfTransparent")
    tr_rg.inputs["Color"].default_value = (0.985, 0.985, 0.980, 1.0)
    gl_rg = nt_rg.nodes.new("ShaderNodeBsdfGlossy")
    gl_rg.inputs["Color"].default_value = (0.64, 0.67, 0.70, 1.0)
    gl_rg.inputs["Roughness"].default_value = 0.085

    geom_rg = nt_rg.nodes.new("ShaderNodeNewGeometry")
    # Layer 1: Medium raindrop beads on glass
    mp_d1 = nt_rg.nodes.new("ShaderNodeMapping")
    mp_d1.inputs["Scale"].default_value = (54.0, 54.0, 36.0)
    nt_rg.links.new(geom_rg.outputs["Position"], mp_d1.inputs["Vector"])
    vor_d1 = nt_rg.nodes.new("ShaderNodeTexVoronoi")
    vor_d1.inputs["Scale"].default_value = 1.0
    vor_d1.inputs["Randomness"].default_value = 0.94
    nt_rg.links.new(mp_d1.outputs["Vector"], vor_d1.inputs["Vector"])
    bead_m1 = nt_rg.nodes.new("ShaderNodeMapRange")
    bead_m1.inputs["From Min"].default_value = 0.0
    bead_m1.inputs["From Max"].default_value = 0.21
    bead_m1.inputs["To Min"].default_value = 1.0
    bead_m1.inputs["To Max"].default_value = 0.0
    bead_m1.clamp = True
    nt_rg.links.new(vor_d1.outputs["Distance"], bead_m1.inputs["Value"])

    # Layer 2: Fine micro-mist raindrop beads
    mp_d1b = nt_rg.nodes.new("ShaderNodeMapping")
    mp_d1b.inputs["Scale"].default_value = (108.0, 108.0, 74.0)
    nt_rg.links.new(geom_rg.outputs["Position"], mp_d1b.inputs["Vector"])
    vor_d1b = nt_rg.nodes.new("ShaderNodeTexVoronoi")
    vor_d1b.inputs["Scale"].default_value = 1.0
    vor_d1b.inputs["Randomness"].default_value = 0.96
    nt_rg.links.new(mp_d1b.outputs["Vector"], vor_d1b.inputs["Vector"])
    bead_m2 = nt_rg.nodes.new("ShaderNodeMapRange")
    bead_m2.inputs["From Min"].default_value = 0.0
    bead_m2.inputs["From Max"].default_value = 0.18
    bead_m2.inputs["To Min"].default_value = 0.65
    bead_m2.inputs["To Max"].default_value = 0.0
    bead_m2.clamp = True
    nt_rg.links.new(vor_d1b.outputs["Distance"], bead_m2.inputs["Value"])

    bead_m = nt_rg.nodes.new("ShaderNodeMath"); bead_m.operation = "MAXIMUM"
    nt_rg.links.new(bead_m1.outputs["Result"], bead_m.inputs[0])
    nt_rg.links.new(bead_m2.outputs["Result"], bead_m.inputs[1])

    # Layer 3: Subtle vertical rain-trickle streaks
    mp_d2 = nt_rg.nodes.new("ShaderNodeMapping")
    mp_d2.inputs["Scale"].default_value = (36.0, 36.0, 2.8)
    nt_rg.links.new(geom_rg.outputs["Position"], mp_d2.inputs["Vector"])
    ns_d2 = nt_rg.nodes.new("ShaderNodeTexNoise")
    ns_d2.inputs["Scale"].default_value = 2.6
    ns_d2.inputs["Detail"].default_value = 4.0
    nt_rg.links.new(mp_d2.outputs["Vector"], ns_d2.inputs["Vector"])

    h_add = nt_rg.nodes.new("ShaderNodeMath"); h_add.operation = "MULTIPLY_ADD"
    h_add.inputs[1].default_value = 0.72
    nt_rg.links.new(bead_m.outputs["Value"], h_add.inputs[0])
    m_st = nt_rg.nodes.new("ShaderNodeMath"); m_st.operation = "MULTIPLY"; m_st.inputs[1].default_value = 0.28
    nt_rg.links.new(ns_d2.outputs["Fac"], m_st.inputs[0])
    nt_rg.links.new(m_st.outputs["Value"], h_add.inputs[2])

    bmp_rg = nt_rg.nodes.new("ShaderNodeBump")
    bmp_rg.inputs["Strength"].default_value = 0.24
    bmp_rg.inputs["Distance"].default_value = 0.0014
    nt_rg.links.new(h_add.outputs["Value"], bmp_rg.inputs["Height"])
    nt_rg.links.new(bmp_rg.outputs["Normal"], gl_rg.inputs["Normal"])

    # Physical Fresnel wet glass & raindrop specular rim (0.035..0.13 — crisp subtle wet beading, NEVER glowing dots!)
    fr_rg = nt_rg.nodes.new("ShaderNodeFresnel")
    fr_rg.inputs["IOR"].default_value = 1.48
    nt_rg.links.new(bmp_rg.outputs["Normal"], fr_rg.inputs["Normal"])
    refl_base = nt_rg.nodes.new("ShaderNodeMapRange")
    refl_base.inputs["From Min"].default_value = 0.0
    refl_base.inputs["From Max"].default_value = 1.0
    refl_base.inputs["To Min"].default_value = 0.035
    refl_base.inputs["To Max"].default_value = 0.11
    refl_base.clamp = True
    nt_rg.links.new(fr_rg.outputs["Fac"], refl_base.inputs["Value"])

    refl_fac = nt_rg.nodes.new("ShaderNodeMath"); refl_fac.operation = "MULTIPLY_ADD"
    refl_fac.inputs[1].default_value = 0.045
    refl_fac.use_clamp = True
    nt_rg.links.new(bead_m.outputs["Value"], refl_fac.inputs[0])
    nt_rg.links.new(refl_base.outputs["Result"], refl_fac.inputs[2])

    mix_rg = nt_rg.nodes.new("ShaderNodeMixShader")
    nt_rg.links.new(refl_fac.outputs["Value"], mix_rg.inputs["Fac"])
    nt_rg.links.new(tr_rg.outputs["BSDF"], mix_rg.inputs[1])
    nt_rg.links.new(gl_rg.outputs["BSDF"], mix_rg.inputs[2])

    # Shadow rays pass 100% freely so interior lamp light & exterior neon pass with zero dimming!
    mix_sh = nt_rg.nodes.new("ShaderNodeMixShader")
    nt_rg.links.new(lp_rg.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt_rg.links.new(mix_rg.outputs["Shader"], mix_sh.inputs[1])
    nt_rg.links.new(tr_rg.outputs["BSDF"], mix_sh.inputs[2])
    nt_rg.links.new(mix_sh.outputs["Shader"], out_rg.inputs["Surface"])

    # Single exterior rain-beaded glass sheet seated at y = -0.018
    bkit.add_box(
        f"{AREA}_win_rain_glass", col,
        wx0 + 0.032, wx1 - 0.032, -0.020, -0.016, wz0 + 0.050, wz1 - 0.034,
        mat_rglass,
    )


def stock_bookshelf_and_plants(col, bs_root, bs_objs, mat_terra, mat_soil):
    """Stock wooden_bookshelf_worn with curated rows of book_encyclopedia_set_01 (no Sphere_stash_0!)
    and potted calathea_orbifolia_01 plants."""
    mn, mx = world_bbox(bs_objs)
    cx = (mn[0] + mx[0]) * 0.5
    cy = (mn[1] + mx[1]) * 0.5
    bw = mx[0] - mn[0]
    bs_scale_z = bs_root.scale.z

    # Shelf top Z heights measured from wooden_bookshelf_worn local geometry
    shelf_local_zs = [0.392, 0.672, 0.960, 1.277, 1.663]
    shelf_world_zs = [mn[2] + z * bs_scale_z for z in shelf_local_zs]
    top_z = mx[2]

    # Load book_encyclopedia_set_01 meshes (excluding Sphere_stash_0!)
    bp = sorted(glob.glob(os.path.join(bkit.ASSETS_PH, "book_encyclopedia_set_01", "*.blend")))[0]
    with bpy.data.libraries.load(bp, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if "book" in n.lower()]
    heal_ph_images("book_encyclopedia_set_01")
    book_protos = [o for o in dst.objects if o is not None and o.type == "MESH"]

    # Add per-book random spine color variation so shelves look like a real varied library!
    for m in bpy.data.materials:
        if "book_encyclopedia_set_01_cover" in m.name and m.node_tree:
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and bsdf.inputs["Base Color"].links:
                src = bsdf.inputs["Base Color"].links[0].from_socket
                nt.links.remove(bsdf.inputs["Base Color"].links[0])
                # Use Geometry -> Random Per Island so per-book spine colors survive static mesh batching!
                oi = nt.nodes.new("ShaderNodeNewGeometry")
                cr = nt.nodes.new("ShaderNodeValToRGB")
                cr.color_ramp.interpolation = "CONSTANT"
                palette = [
                    (0.00, (0.36, 0.14, 0.12, 1.0)),  # deep burgundy
                    (0.18, (0.16, 0.28, 0.20, 1.0)),  # forest cloth
                    (0.36, (0.18, 0.22, 0.34, 1.0)),  # dark navy
                    (0.54, (0.58, 0.44, 0.26, 1.0)),  # warm ochre
                    (0.72, (0.32, 0.24, 0.18, 1.0)),  # dark leather
                    (0.86, (0.64, 0.58, 0.46, 1.0)),  # aged linen
                ]
                while len(cr.color_ramp.elements) > 2:
                    cr.color_ramp.elements.remove(cr.color_ramp.elements[-1])
                cr.color_ramp.elements[0].position = palette[0][0]
                cr.color_ramp.elements[0].color = palette[0][1]
                cr.color_ramp.elements[1].position = palette[1][0]
                cr.color_ramp.elements[1].color = palette[1][1]
                for pos, col_p in palette[2:]:
                    el = cr.color_ramp.elements.new(pos)
                    el.color = col_p
                nt.links.new(oi.outputs["Random Per Island"], cr.inputs["Fac"])
                hsv_b = nt.nodes.new("ShaderNodeHueSaturation")
                hsv_b.inputs["Saturation"].default_value = 0.25
                nt.links.new(src, hsv_b.inputs["Color"])
                mix_b = nt.nodes.new("ShaderNodeMix")
                mix_b.data_type = "RGBA"
                mix_b.blend_type = "MULTIPLY"
                mix_b.inputs["Factor"].default_value = 0.92
                nt.links.new(hsv_b.outputs["Color"], mix_b.inputs[6])
                nt.links.new(cr.outputs["Color"], mix_b.inputs[7])
                nt.links.new(mix_b.outputs[2], bsdf.inputs["Base Color"])

    # Center each prototype mesh around its own local bottom-center for clean placement
    rng = random.Random(17)
    book_idx = 0
    for s_idx, sz in enumerate(shelf_world_zs):
        # Leave shelf index 2 partially open for small potted plant on right half
        x_cur = mn[0] + 0.055
        x_lim = mx[0] - (0.26 if s_idx == 2 else 0.065)
        while x_cur < x_lim - 0.035 and book_protos:
            proto = book_protos[book_idx % len(book_protos)]
            book_idx += 1
            bo = proto.copy()
            bo.name = f"{AREA}_book_{s_idx}_{book_idx}"
            col.objects.link(bo)
            # Compute local mesh bounds of proto
            lxs = [v.co.x for v in bo.data.vertices]
            lys = [v.co.y for v in bo.data.vertices]
            lzs = [v.co.z for v in bo.data.vertices]
            # Wait: books in encyclopedia set are offset in local X/Y or via object.location!
            w_b = max(lxs) - min(lxs)
            # Scale height subtly for variety (0.82 .. 1.04)
            sh = rng.uniform(0.84, 1.02)
            bo.scale = (0.95, 0.92, sh)
            # Place so book spine faces -Y (into room), resting squarely on shelf sz
            # Note: original books have loc.x offset; overwrite location cleanly relative to mesh local bounds
            c_lx = (min(lxs) + max(lxs)) * 0.5
            c_ly = (min(lys) + max(lys)) * 0.5
            bo.rotation_euler = (0.0, rng.uniform(-0.04, 0.04), rng.uniform(-0.06, 0.06))
            bo.location = (
                x_cur + w_b * 0.5 - c_lx * bo.scale.x,
                cy - 0.02 - c_ly * bo.scale.y + rng.uniform(-0.015, 0.015),
                sz - min(lzs) * bo.scale.z + 0.002,
            )
            x_cur += w_b * 0.98 + rng.uniform(0.002, 0.008)
            # Occasional small gap
            if rng.random() < 0.14:
                x_cur += rng.uniform(0.02, 0.05)

    # Remove unused prototype datablocks cleanly
    for p in book_protos:
        if p.users == 0:
            bpy.data.objects.remove(p)

    # Load calathea_orbifolia_01 variants a & c for potted plants!
    cp = sorted(glob.glob(os.path.join(bkit.ASSETS_PH, "calathea_orbifolia_01", "*.blend")))[0]
    with bpy.data.libraries.load(cp, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.endswith("_a") or n.endswith("_c")]
    heal_ph_images("calathea_orbifolia_01")

    pot_prof_lg = [(0.082, 0.0), (0.102, 0.15), (0.112, 0.17), (0.106, 0.185), (0.092, 0.182)]
    pot_prof_sm = [(0.058, 0.0), (0.072, 0.105), (0.079, 0.120), (0.074, 0.130), (0.065, 0.128)]

    for po in dst.objects:
        if po is None or po.type != "MESH":
            continue
        po.name = f"{AREA}_{po.name}"
        if po.data:
            po.data.name = f"{AREA}_{po.data.name}"
        col.objects.link(po)
        # Compute mesh local center so we can zero-center it inside our pot!
        lxs = [v.co.x for v in po.data.vertices]
        lys = [v.co.y for v in po.data.vertices]
        lzs = [v.co.z for v in po.data.vertices]
        cx_l, cy_l, z0_l = (min(lxs) + max(lxs)) * 0.5, (min(lys) + max(lys)) * 0.5, min(lzs)

        if po.name.endswith("_a"):
            # Lush larger plant in terracotta pot on top of bookshelf (matches 01_apartment_night.png!)
            px, py, pz = cx + 0.02, cy - 0.01, top_z
            add_lathe_vase(f"{AREA}_pot_top", col, px, py, pz, pot_prof_lg, mat_terra, segs=24)
            bkit.add_cylinder(f"{AREA}_pot_top_soil", col, (px, py, pz + 0.155), 0.094, 0.022, mat_soil, verts=20)
            s = 0.88
            po.scale = (s, s, s)
            po.rotation_euler = (0.0, 0.0, math.radians(22.0))
            po.location = (px - cx_l * s, py - cy_l * s, pz + 0.145 - z0_l * s)
        else:
            # Smaller lush plant on middle shelf (right side of shelf 2)
            px, py, pz = mx[0] - 0.14, cy - 0.02, shelf_world_zs[2]
            add_lathe_vase(f"{AREA}_pot_shelf", col, px, py, pz, pot_prof_sm, mat_terra, segs=20)
            bkit.add_cylinder(f"{AREA}_pot_shelf_soil", col, (px, py, pz + 0.105), 0.066, 0.018, mat_soil, verts=18)
            s = 0.72
            po.scale = (s, s, s)
            po.rotation_euler = (0.0, 0.0, math.radians(-35.0))
            po.location = (px - cx_l * s, py - cy_l * s, pz + 0.095 - z0_l * s)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(AREA)

    mat_wood_dark = bkit.load_ph_pbr(
        f"{AREA}_dark_wood", "dark_wooden_planks",
        uv_scale=(1.2, 1.2), color_mult=(0.28, 0.19, 0.13),
        rough_mul=0.65, rough_add=0.06, bump_strength=0.25, coat=0.10,
    )
    mat_brass = bkit.make_simple_pbr(f"{AREA}_lamp_brass", (0.56, 0.40, 0.15), rough=0.30, metallic=0.90)
    mat_terra = bkit.make_simple_pbr(f"{AREA}_terracotta", (0.34, 0.15, 0.09), rough=0.78)
    mat_soil = bkit.make_simple_pbr(f"{AREA}_potting_soil", (0.045, 0.032, 0.022), rough=0.95)

    # 1. Large ornate vintage Persian rug
    build_rug(col)

    # 2. ArmChair_01 at L.CHAIR (seat height ~0.43m, facing +Y rotated 8 deg toward coffee table/door)
    C = L.CHAIR
    chair_scale = C["seat_z"] / 0.493  # exact 0.43m seat height!
    chair_root, chair_objs = bkit.append_ph_model(
        "ArmChair_01", AREA, col,
        location=(C["x"], C["y"], 0.0),
        rotation=(0.0, 0.0, math.radians(180.0 - C["face_deg"])),
        scale=(chair_scale, chair_scale, chair_scale),
    )
    heal_ph_images("ArmChair_01")
    rest_on_z(chair_root, chair_objs, 0.005)
    for o in chair_objs:
        for m in (o.data.materials if o.type == "MESH" else []):
            if m:
                m.name = f"{AREA}_{m.name}"
                # Rich lived-in warm olive/taupe upholstery
                tint_material(m, mult=(0.56, 0.48, 0.36), rough_mul=0.95, rough_add=0.12)

    # 3. sofa_02 along left wall (back at x~-3.57, facing +X) + cushion & draped throw blanket
    S = L.SOFA
    sofa_root, sofa_objs = bkit.append_ph_model(
        "sofa_02", AREA, col,
        location=(-3.09, S["y"], 0.0),
        rotation=(0.0, 0.0, math.radians(90.0)),
        scale=(1.0, 1.0, 1.0),
    )
    heal_ph_images("sofa_02")
    rest_on_z(sofa_root, sofa_objs, 0.005)
    for o in sofa_objs:
        for m in (o.data.materials if o.type == "MESH" else []):
            if m:
                m.name = f"{AREA}_{m.name}"
                tint_material(m, mult=(1.05, 0.92, 0.78), rough_mul=1.0, rough_add=0.10, val=1.35)
    build_sofa_soft_goods(col, sofa_root, sofa_objs)

    # 4. CoffeeTable_01 at L.COFFEE_TABLE (dark weathered walnut — remove green inset tint!)
    CT = L.COFFEE_TABLE
    ct_root, ct_objs = bkit.append_ph_model(
        "CoffeeTable_01", AREA, col,
        location=(CT["x"], CT["y"], 0.0),
        rotation=(0.0, 0.0, math.radians(90.0 + CT["rot_deg"])),
        scale=(CT["d"] / 1.54, 0.58 / 0.973, CT["z"] / 0.523),
    )
    heal_ph_images("CoffeeTable_01")
    rest_on_z(ct_root, ct_objs, 0.005)
    for o in ct_objs:
        for m in (o.data.materials if o.type == "MESH" else []):
            if m:
                m.name = f"{AREA}_{m.name}"
                # Desaturate green leather top & unify into rich worn dark walnut with subtle specular sheen
                tint_material(m, mult=(0.48, 0.31, 0.19), rough_mul=0.68, rough_add=0.06, coat=0.18, sat=0.15, val=0.68)

    # 5. Floor lamp at L.FLOOR_LAMP + end table & ceramic table lamp beside sofa + WIN_LIVING vignette
    build_lamps_and_end_table(col, mat_wood_dark, mat_brass)
    build_window_vignette(col, mat_wood_dark, mat_brass, mat_terra, mat_soil)

    # 6. wooden_bookshelf_worn tucked in front-left corner (clear of WIN_LIVING glass!)
    bs_root, bs_objs = bkit.append_ph_model(
        "wooden_bookshelf_worn", AREA, col,
        location=(-3.24, -0.44, 0.0),
        rotation=(0.0, 0.0, 0.0),  # front faces -Y into room
        scale=(0.48, 0.62, 0.92),
    )
    heal_ph_images("wooden_bookshelf_worn")
    rest_on_z(bs_root, bs_objs, 0.0)
    for o in bs_objs:
        for m in (o.data.materials if o.type == "MESH" else []):
            if m:
                m.name = f"{AREA}_{m.name}"
                # Desaturate teal paint on side panels into rich weathered dark walnut wood
                tint_material(m, mult=(0.48, 0.34, 0.24), rough_mul=0.90, rough_add=0.06, sat=0.18, val=0.72)
    stock_bookshelf_and_plants(col, bs_root, bs_objs, mat_terra, mat_soil)

    # 7. hanging_picture_frame_01 on left wall (x=-3.596) with custom moody ink-wash art
    pf_root, pf_objs = bkit.append_ph_model(
        "hanging_picture_frame_01", AREA, col,
        location=(L.ROOM["x0"] + 0.004, -2.25, 1.58),
        rotation=(0.0, 0.0, math.radians(90.0)),  # front faces +X into room
        scale=(1.05, 1.05, 1.05),
    )
    heal_ph_images("hanging_picture_frame_01")
    art_img = bkit._load_img(os.path.join(ROOT, "assets", "tex", "wall_art_ink.png"), "sRGB")
    for o in pf_objs:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if not m:
                continue
            m.name = f"{AREA}_{m.name}"
            if "artwork" in m.name.lower() and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image and "diff" in n.image.name.lower():
                        n.image = art_img
            elif "glass" in m.name.lower() and m.node_tree:
                # Keep glass cover subtly reflective without darkening the ink-wash art
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf:
                    bsdf.inputs["Roughness"].default_value = 0.08
                    if "Alpha" in bsdf.inputs:
                        bsdf.inputs["Alpha"].default_value = 0.14

    # Prefix any remaining unnamed materials cleanly
    for m in bpy.data.materials:
        if not m.name.startswith(f"{AREA}_"):
            m.name = f"{AREA}_{m.name}"

    # Round 10 Technical Architecture Batching: collapse static room/bookshelf/furniture sub-meshes (< 70 objects!)
    # 1) Batch multi-material static meshes (including Poly Haven books with modifiers!) sharing identical material tuples
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mm_groups = {}
    for o in list(col.all_objects):
        if o.type != "MESH" or o.data is None:
            continue
        mats_o = tuple(ms.material.name if ms.material else "" for ms in o.material_slots)
        if len(mats_o) <= 1 or not all(mats_o):
            continue
        vis = (bool(o.visible_camera), bool(o.visible_diffuse), bool(o.visible_glossy), bool(o.visible_transmission), bool(o.visible_shadow))
        mm_groups.setdefault((mats_o, vis), []).append(o)
    for (mats_o, vis), objs in mm_groups.items():
        if len(objs) < 2:
            continue
        bm_out = bmesh.new()
        uv_dst = bm_out.loops.layers.uv.new("UVMap")
        for o in objs:
            bm_s = bmesh.new()
            if o.modifiers:
                bm_s.from_object(o, depsgraph)
            else:
                bm_s.from_mesh(o.data)
            mw = o.matrix_world.copy()
            bmesh.ops.transform(bm_s, matrix=mw, verts=bm_s.verts)
            if mw.determinant() < 0:
                bmesh.ops.reverse_faces(bm_s, faces=bm_s.faces)
            uv_s = bm_s.loops.layers.uv.active
            vmap = {v.index: bm_out.verts.new(v.co) for v in bm_s.verts}
            bm_out.verts.ensure_lookup_table()
            for f in bm_s.faces:
                try:
                    nf = bm_out.faces.new([vmap[v.index] for v in f.verts])
                    nf.smooth = f.smooth
                    nf.material_index = f.material_index
                    if uv_s is not None:
                        for ls, ld in zip(f.loops, nf.loops):
                            ld[uv_dst].uv = ls[uv_s].uv
                except ValueError:
                    pass
            bm_s.free()
        safe_m = "".join(c if c.isalnum() or c == "_" else "_" for c in mats_o[0])[:24]
        bname = f"{AREA}_mmbatch_{safe_m}"
        me_out = bpy.data.meshes.new(bname + "_me")
        bm_out.to_mesh(me_out)
        bm_out.free()
        for mn in mats_o:
            me_out.materials.append(bpy.data.materials[mn])
        bo = bpy.data.objects.new(bname, me_out)
        bo.visible_camera, bo.visible_diffuse, bo.visible_glossy, bo.visible_transmission, bo.visible_shadow = vis
        col.objects.link(bo)
        for o in objs:
            old_me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if old_me and old_me.users == 0:
                bpy.data.meshes.remove(old_me)

    # 2) Batch all remaining single-material static meshes via bkit.batch_static_meshes
    merged_l, created_l, pruned_l = bkit.batch_static_meshes(col, f"{AREA}_batch", max_objs_per_batch=500)
    print(f"LIVING BATCHED: merged={merged_l}, created={created_l}, pruned={pruned_l}, remaining={len(col.all_objects)}", flush=True)

    bkit.publish(AREA, col)


if __name__ == "__main__":
    build()
