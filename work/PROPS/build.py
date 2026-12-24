"""Build module PROPS -> publish/PROPS.blend (collection 'PROPS').
Lived-in apartment clutter & props for Night Apartment to Neon City POV:
- Coffee table top: hand-painted floral ceramic coffee mug (with coffee), 2 stacked hardcover books,
  matte black TV remote with buttons, small dark ceramic catchall dish with key/coins.
- Entryway left of door: dark wood coat rack with 3 curved metal hooks, sculpted draped olive/charcoal
  canvas jacket, folded black umbrella with curved wooden J-handle, woven brown coir doormat, pair of
  worn casual shoes slightly askew near baseboard.
- Kitchenette & dining clutter: draped plaid dish towels (oven handle + counter edge), brass utensil
  rails with hanging cast-iron skillets & utensils, tea_set_01 subset, stoneware bowls & utensil/chopsticks
  crock, wine_bottles_01 & glass condiment/spice jars, ceramic fruit bowl with fruit & scattered mail
  envelopes on dining table.
- Living details: cozy throw pillow & draped throw blanket on sofa, power strip & trailing cord along
  baseboard, framed misty mountain ink-wash print & secondary botanical print, potted indoor calathea plant.

Run:
    ./tools/blender/blender -b -Y --factory-startup --python work/PROPS/build.py
"""
import bpy
import bmesh
import os
import sys
import math
import glob
import subprocess
from mathutils import Vector, Euler, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import bkit

TEX_DIR = os.path.join(ROOT, "assets", "tex")
DINING_TOP_Z = 0.7574  # exact verified tabletop surface Z of KITCHEN WoodenTable_01
SPICE_SHELF_Z = 1.255  # exact verified top Z of KITCHEN_spice_shelf


def ensure_textures():
    needed = [
        "mug_floral.png", "book_cover_red.png", "book_cover_cream.png",
        "dish_towel_plaid.png", "framed_ink_landscape.png", "framed_botanical.png",
        "coir_mat.png", "coir_mat_bump.png", "mail_envelope.png",
    ]
    if any(not os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed):
        subprocess.run(["python3", os.path.join(ROOT, "work", "KITCHEN", "gen_textures.py")], check=True)


def set_smooth(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def make_tex_mat(name, diff_file, bump_file=None, rough=0.45, bump_str=0.25, bump_dist=0.004, coat=0.0, coat_rough=0.08):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = bkit._load_img(os.path.join(TEX_DIR, diff_file), "sRGB")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if bump_file:
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = bkit._load_img(os.path.join(TEX_DIR, bump_file), "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    return mat


def make_fabric_mat(name, color, rough=0.88, scale=85.0, bump=0.22, sheen=0.45, ao_dark=0.55):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = scale
    ns.inputs["Detail"].default_value = 8.0
    ns.inputs["Roughness"].default_value = 0.7
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Macro wear variation
    ns2 = nt.nodes.new("ShaderNodeTexNoise")
    ns2.inputs["Scale"].default_value = 7.5
    ns2.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], ns2.inputs["Vector"])

    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.25
    rmp.inputs["From Max"].default_value = 0.75
    rmp.inputs["To Min"].default_value = 0.76
    rmp.inputs["To Max"].default_value = 1.14
    rmp.clamp = True
    nt.links.new(ns2.outputs["Fac"], rmp.inputs["Value"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 1.0
    mix_c.inputs[6].default_value = (*color, 1.0)
    nt.links.new(rmp.outputs["Result"], mix_c.inputs[7])
    col_out = mix_c.outputs[2]

    if ao_dark > 0.0:
        # Procedural micro-cavity shading (replaces raytraced ShaderNodeAmbientOcclusion -> shader_ao=0!)
        ns_cav = nt.nodes.new("ShaderNodeTexNoise")
        ns_cav.inputs["Scale"].default_value = 18.0
        ns_cav.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Object"], ns_cav.inputs["Vector"])
        rmp_cav = nt.nodes.new("ShaderNodeMapRange")
        rmp_cav.inputs["From Min"].default_value = 0.28
        rmp_cav.inputs["From Max"].default_value = 0.72
        rmp_cav.inputs["To Min"].default_value = 0.78
        rmp_cav.inputs["To Max"].default_value = 1.0
        rmp_cav.clamp = True
        nt.links.new(ns_cav.outputs["Fac"], rmp_cav.inputs["Value"])
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_dark
        nt.links.new(col_out, mix_ao.inputs[6])
        nt.links.new(rmp_cav.outputs["Result"], mix_ao.inputs[7])
        col_out = mix_ao.outputs[2]

    nt.links.new(col_out, bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = rough
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.65

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.0025
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_lathe_mesh(name, col, profile_rz, segs=32, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, cyl_uv=False):
    """Build a revolved mesh from [(r, z), ...] profile with optional cylindrical UVs."""
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-5:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1 and len(r1) > 1:
            for s in range(segs):
                bm.faces.new((r0[0], r1[(s + 1) % segs], r1[s]))
        elif len(r0) > 1 and len(r1) == 1:
            for s in range(segs):
                bm.faces.new((r0[s], r0[(s + 1) % segs], r1[0]))
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(segs):
                s2 = (s + 1) % segs
                bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()

    if cyl_uv:
        me.uv_layers.new(name="UVMap")
        uv = me.uv_layers.active.data
        zs = [v.co.z for v in me.vertices]
        zmin, zmax = min(zs), max(zs)
        zh = max(1e-4, zmax - zmin)
        for poly in me.polygons:
            # Handle seam wrapping cleanly
            us = []
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                u = (math.atan2(co.y, co.x) / (2.0 * math.pi)) % 1.0
                us.append(u)
            wrap = (max(us) - min(us)) > 0.5
            for li, u in zip(poly.loop_indices, us):
                co = me.vertices[me.loops[li].vertex_index].co
                if wrap and u < 0.5:
                    u += 1.0
                v = (co.z - zmin) / zh
                uv[li].uv = (u, v)

    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj)
    col.objects.link(obj)
    return obj


def add_curve_tube(name, col, pts, radius=0.006, mat=None, bevel_res=4, res_u=10, nurbs=True):
    cu = bpy.data.curves.new(name + "_cu", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.resolution_u = res_u
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if nurbs else "POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    if nurbs:
        sp.use_endpoint_u = True
    o = bpy.data.objects.new(name, cu)
    if mat:
        o.data.materials.append(mat)
    col.objects.link(o)
    return o


def append_ph_subset(model_id, prefix, col, include_names=None, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    """Append selected mesh objects from a Poly Haven .blend file, recentering local XY to 0 and min Z to 0."""
    d = os.path.join(bkit.ASSETS_PH, model_id)
    bp = sorted(glob.glob(os.path.join(d, "*.blend")))[0]
    with bpy.data.libraries.load(bp, link=False) as (src, dst):
        if include_names is None:
            dst.objects = [n for n in src.objects]
        else:
            dst.objects = [n for n in src.objects if n in include_names]
    loaded = [o for o in dst.objects if o is not None and o.type == "MESH"]
    for o in loaded:
        col.objects.link(o)
    bpy.context.view_layer.update()

    # Compute local bounds to center XY and ground min Z at 0
    pts = []
    for o in loaded:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    if pts:
        cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
        cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
        z0 = min(p.z for p in pts)
        for o in loaded:
            o.location -= Vector((cx, cy, z0))

    root = bpy.data.objects.new(f"{prefix}_{model_id}_root", None)
    root.location = location
    root.rotation_euler = rotation
    root.scale = scale
    col.objects.link(root)

    for o in loaded:
        o.name = f"{prefix}_{o.name}"
        if o.data:
            o.data.name = f"{prefix}_{o.data.name}"
            for mt in o.data.materials:
                if mt and not mt.name.startswith(prefix + "_"):
                    mt.name = f"{prefix}_{mt.name}"
        o.parent = root
    return root, loaded


# ==============================================================================
# 1. COFFEE TABLE PROPS (L.COFFEE_TABLE, exact top z = 0.42)
# ==============================================================================
def build_coffee_table_props(col, mats):
    ct = L.COFFEE_TABLE
    tz = ct["z"]  # 0.42

    # --- A. Hand-painted patterned ceramic coffee mug (with dark coffee inside) ---
    mx, my = -2.13, -2.90
    mug_prof = [
        (0.0, 0.002), (0.036, 0.002), (0.041, 0.0), (0.043, 0.004),
        (0.0445, 0.025), (0.045, 0.088), (0.044, 0.097), (0.041, 0.0985),
        (0.039, 0.096), (0.0385, 0.012), (0.034, 0.008), (0.0, 0.008),
    ]
    make_lathe_mesh(
        "PROPS_mug_body", col, mug_prof, segs=36,
        loc=(mx, my, tz), rot=(0, 0, math.radians(-22)), mat=mats["mug"], cyl_uv=True,
    )
    # Curved ceramic mug handle facing +X/-Y
    ang = math.radians(-18)
    ca, sa = math.cos(ang), math.sin(ang)
    h_local = [
        (0.042, 0.0, 0.078), (0.064, 0.0, 0.079), (0.074, 0.0, 0.062),
        (0.073, 0.0, 0.038), (0.062, 0.0, 0.022), (0.042, 0.0, 0.024),
    ]
    h_pts = [(mx + p[0] * ca - p[1] * sa, my + p[0] * sa + p[1] * ca, tz + p[2]) for p in h_local]
    add_curve_tube("PROPS_mug_handle", col, h_pts, radius=0.0055, mat=mats["mug_cream"], bevel_res=4)
    # Dark glossy coffee liquid inside mug
    bkit.add_cylinder("PROPS_mug_coffee", col, (mx, my, tz + 0.077), 0.0382, 0.003, mat=mats["coffee"], verts=28)

    # --- B. Stack of 2 hardcover books (aged cream bottom, burgundy red top) ---
    def add_book(tag, bx, by, bz, w, d, h, rot_z, mat_cov):
        root = bpy.data.objects.new(f"PROPS_book_{tag}_root", None)
        root.location = (bx, by, bz)
        root.rotation_euler = (0.0, 0.0, math.radians(rot_z))
        col.objects.link(root)

        cov_t = 0.0032
        # Top cover, bottom cover, spine (at -X), and recessed paper page block
        def mk_part(sfx, x0, x1, y0, y1, z0, z1, mt, bev=0.0008, top_uv=False):
            o = bkit.add_box(f"PROPS_book_{tag}_{sfx}", col, x0, x1, y0, y1, z0, z1, mat=mt, bevel=bev)
            if top_uv:
                me = o.data
                uv = me.uv_layers.active.data
                for poly in me.polygons:
                    for li in poly.loop_indices:
                        co = me.vertices[me.loops[li].vertex_index].co
                        uv[li].uv = (co.x / w + 0.5, co.y / d + 0.5)
            o.parent = root
            return o

        mk_part("bot", -w / 2, w / 2, -d / 2, d / 2, 0.0, cov_t, mat_cov, top_uv=True)
        mk_part("top", -w / 2, w / 2, -d / 2, d / 2, h - cov_t, h, mat_cov, top_uv=True)
        mk_part("spine", -w / 2 - 0.002, -w / 2 + 0.004, -d / 2, d / 2, 0.0, h, mat_cov, bev=0.002)
        mk_part("pages", -w / 2 + 0.003, w / 2 - 0.005, -d / 2 + 0.005, d / 2 - 0.005, cov_t - 0.0005, h - cov_t + 0.0005, mats["pages"], bev=0.0004)

    add_book("cream", -1.97, -2.63, tz, 0.215, 0.156, 0.024, rot_z=6.0, mat_cov=mats["book_cream"])
    add_book("red", -1.975, -2.625, tz + 0.024, 0.205, 0.148, 0.027, rot_z=13.5, mat_cov=mats["book_red"])

    # --- C. Matte black TV remote control with tiny buttons ---
    rx, ry = -1.91, -2.93
    rem_root = bpy.data.objects.new("PROPS_remote_root", None)
    rem_root.location = (rx, ry, tz)
    rem_root.rotation_euler = (0.0, 0.0, math.radians(-38.0))
    col.objects.link(rem_root)

    body = bkit.add_box("PROPS_remote_body", col, -0.023, 0.023, -0.092, 0.092, 0.0, 0.016, mat=mats["remote_body"], bevel=0.0035)
    body.parent = rem_root
    # Tiny red power button & glossy IR sensor
    pwr = bkit.add_cylinder("PROPS_remote_pwr", col, (-0.013, 0.075, 0.0165), 0.0036, 0.003, mat=mats["remote_red"], verts=12)
    pwr.parent = rem_root
    ir = bkit.add_box("PROPS_remote_ir", col, -0.008, 0.008, 0.089, 0.093, 0.004, 0.012, mat=mats["glass_dark"])
    ir.parent = rem_root
    # D-pad navigation ring + center OK button
    dpad = bkit.add_cylinder("PROPS_remote_dpad", col, (0.0, 0.032, 0.0162), 0.013, 0.0025, mat=mats["remote_btn"], verts=18)
    dpad.parent = rem_root
    ok = bkit.add_cylinder("PROPS_remote_ok", col, (0.0, 0.032, 0.0172), 0.005, 0.0025, mat=mats["remote_body"], verts=14)
    ok.parent = rem_root
    # Volume/channel rockers + 4x3 numeric rubber buttons
    for sgn, nm in ((-1, "vol"), (1, "ch")):
        rk = bkit.add_box(f"PROPS_remote_{nm}", col, sgn * 0.014 - 0.004, sgn * 0.014 + 0.004, -0.012, 0.012, 0.015, 0.0182, mat=mats["remote_btn"], bevel=0.001)
        rk.parent = rem_root
    for r in range(5):
        for c in range(3):
            bx = -0.013 + c * 0.013
            by = -0.028 - r * 0.012
            bt = bkit.add_box(f"PROPS_remote_b_{r}_{c}", col, bx - 0.0042, bx + 0.0042, by - 0.0032, by + 0.0032, 0.015, 0.0178, mat=mats["remote_btn"], bevel=0.0008)
            bt.parent = rem_root

    # --- D. Small dark glazed ceramic catchall/coaster dish + brass key & coins ---
    dx, dy = -1.83, -2.74
    dish_prof = [
        (0.0, 0.0), (0.044, 0.0), (0.056, 0.008), (0.059, 0.020),
        (0.056, 0.022), (0.052, 0.019), (0.044, 0.007), (0.0, 0.006),
    ]
    make_lathe_mesh("PROPS_catchall_dish", col, dish_prof, segs=32, loc=(dx, dy, tz), mat=mats["dish_dark"])
    # Brass key + 2 coins resting inside dish at z = tz + 0.0065
    k_root = bpy.data.objects.new("PROPS_key_root", None)
    k_root.location = (dx - 0.005, dy + 0.004, tz + 0.007)
    k_root.rotation_euler = (0.0, 0.0, math.radians(32))
    col.objects.link(k_root)
    kh = bkit.add_cylinder("PROPS_key_head", col, (-0.014, 0.0, 0.0015), 0.009, 0.0025, mat=mats["brass"], verts=14)
    ks = bkit.add_box("PROPS_key_blade", col, -0.006, 0.022, -0.0025, 0.0025, 0.0, 0.0022, mat=mats["brass"])
    kh.parent = k_root
    ks.parent = k_root
    bkit.add_cylinder("PROPS_coin_1", col, (dx + 0.015, dy - 0.012, tz + 0.008), 0.0095, 0.0018, mat=mats["brass"], verts=16)
    bkit.add_cylinder("PROPS_coin_2", col, (dx + 0.006, dy - 0.018, tz + 0.0095), 0.0085, 0.0018, mat=mats["steel"], verts=16)


# ==============================================================================
# 2. ENTRYWAY LEFT OF FRONT DOOR (x=-1.15..-0.55, y=-0.24) + MAT + SHOES
# ==============================================================================
def build_draped_jacket(col, hx, hy, hz, mat_canvas, mat_brass):
    """Layered, deeply creased gravity-draped dark olive/charcoal canvas work jacket hanging on a hook.
    Features: pinched collar fold, recessed dark back panel, two overlapping open-front creased panels
    with deep vertical drapery pleats, and a prominent foreground drooping sleeve with turned cuff.
    """
    mat_lining = make_fabric_mat("PROPS_mat_jacket_lining", (0.032, 0.034, 0.028), rough=0.92, scale=110.0, bump=0.14, ao_dark=0.65)
    y_wall_safe = -L.WALL_T - 0.012

    def make_draped_panel(name, x_off, y_off, w_top, w_bot, h_drop, depth_y, phase, fold_amp, hem_tilt, mat, thick=0.007):
        bm = bmesh.new()
        nu, nv = 28, 28
        grid = []
        for iv in range(nv):
            v = iv / (nv - 1)  # 0 at hook pinch, 1 at hem
            # Pinch sharply near top hook, then hang straight down with gravity
            w = w_top + (w_bot - w_top) * (v ** 0.58)
            z_base = hz - v * h_drop
            ring = []
            for iu in range(nu):
                u = iu / (nu - 1)  # 0..1 across panel width
                s = (u - 0.5) * w
                # Deep, realistic multi-frequency vertical drapery folds (sharp crests + deep valleys!)
                f1 = math.sin(u * math.pi * 4.5 + phase + v * 0.6)
                f2 = math.sin(u * math.pi * 9.0 - phase * 1.4 + v * 1.1)
                f3 = math.cos(u * math.pi * 2.2 + phase * 0.5)
                # Sharpen crease crests slightly with signed power
                crease = math.copysign(abs(f1) ** 0.78, f1) * 0.62 + f2 * 0.25 + f3 * 0.13
                amp = fold_amp * (0.12 + 0.88 * (v ** 0.85))
                # Arch outward from wall (-Y) across the middle of the panel, tuck edges back slightly
                edge_tuck = 1.0 - 0.65 * ((2.0 * u - 1.0) ** 2)
                y = hy + y_off - depth_y * edge_tuck * (0.35 + 0.65 * math.sin(v * math.pi * 0.75)) - crease * amp
                y = min(y_wall_safe, y)
                x = hx + x_off + s + math.sin(v * 2.6 + phase) * 0.009 + crease * amp * 0.22
                # Natural uneven hem & slight lapel tilt
                z = z_base + (u - 0.5) * hem_tilt * (v ** 1.4) + crease * 0.011 * (v ** 2.0)
                ring.append(bm.verts.new((x, y, z)))
            grid.append(ring)
        for iv in range(nv - 1):
            for iu in range(nu - 1):
                bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_me")
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        obj.data.materials.append(mat)
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = thick
        sol.offset = 0.0
        set_smooth(obj)
        col.objects.link(obj)
        return obj

    # 1. Back hanging canvas shell (sits closest to wall, slightly longer at bottom hem)
    make_draped_panel(
        "PROPS_jacket_back", x_off=0.004, y_off=-0.012, w_top=0.055, w_bot=0.31,
        h_drop=0.69, depth_y=0.042, phase=0.3, fold_amp=0.022, hem_tilt=-0.02, mat=mat_lining, thick=0.008,
    )
    # 2. Left front open canvas lapel/body panel (draping down & forward with deep creases)
    make_draped_panel(
        "PROPS_jacket_front_L", x_off=-0.048, y_off=-0.046, w_top=0.045, w_bot=0.20,
        h_drop=0.65, depth_y=0.048, phase=1.4, fold_amp=0.028, hem_tilt=0.035, mat=mat_canvas, thick=0.007,
    )
    # 3. Right front open canvas body panel (slightly overlapping center, shorter asymmetric hem)
    make_draped_panel(
        "PROPS_jacket_front_R", x_off=+0.056, y_off=-0.042, w_top=0.045, w_bot=0.19,
        h_drop=0.63, depth_y=0.044, phase=3.1, fold_amp=0.026, hem_tilt=-0.042, mat=mat_canvas, thick=0.007,
    )
    # 4. Folded heavy canvas collar draped snugly over the coat hook
    col_pts = [
        (hx - 0.048, hy - 0.068, hz - 0.115),
        (hx - 0.032, hy - 0.054, hz - 0.025),
        (hx - 0.004, hy - 0.044, hz + 0.016),
        (hx + 0.032, hy - 0.054, hz - 0.025),
        (hx + 0.046, hy - 0.066, hz - 0.110),
    ]
    add_curve_tube("PROPS_jacket_collar", col, col_pts, radius=0.017, mat=mat_canvas, bevel_res=5)

    # 5. Prominent foreground drooping sleeve hanging along the outer -X / front side (matching 02_doorway_to_neon.png!)
    bm_s = bmesh.new()
    s_nu, s_nv = 24, 24
    s_grid = []
    for iv in range(s_nv):
        v = iv / (s_nv - 1)
        z = (hz - 0.085) - v * 0.54
        # Sweeps out from shoulder, hangs clearly in front (-Y) of the jacket body, slightly inward near cuff
        cx = hx - 0.025 - 0.085 * math.sin(v * math.pi * 0.65) + 0.024 * (v ** 2)
        cy = hy - 0.072 - 0.042 * math.sin(v * math.pi * 0.80) - 0.012 * v
        # Flatten sleeve slightly front-to-back like real empty cloth sleeve + taper toward wrist cuff
        rx = (0.056 - 0.016 * v) * (1.0 + 0.14 * math.sin(v * math.pi))
        ry = (0.038 - 0.010 * v)
        ring = []
        for iu in range(s_nu):
            a = 2.0 * math.pi * iu / s_nu
            # Realistic elbow/forearm horizontal & diagonal canvas wrinkles
            wr = (math.sin(a * 3.0 + v * 9.5) * 0.007 + math.cos(v * 18.0) * 0.004) * math.sin(v * math.pi)
            ring.append(bm_s.verts.new((cx + math.cos(a) * (rx + wr), cy + math.sin(a) * (ry + wr), z)))
        s_grid.append(ring)
    for iv in range(s_nv - 1):
        for iu in range(s_nu):
            iu2 = (iu + 1) % s_nu
            bm_s.faces.new((s_grid[iv][iu], s_grid[iv][iu2], s_grid[iv + 1][iu2], s_grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    me_s = bpy.data.meshes.new("PROPS_jacket_sleeve_me")
    bm_s.to_mesh(me_s)
    bm_s.free()
    slv = bpy.data.objects.new("PROPS_jacket_sleeve", me_s)
    slv.data.materials.append(mat_canvas)
    sol_s = slv.modifiers.new("Solidify", "SOLIDIFY")
    sol_s.thickness = 0.006
    set_smooth(slv)
    col.objects.link(slv)

    # Cuff band + antique brass cuff snap & front placket snaps
    cuff_z = hz - 0.615
    cuff = bkit.add_cylinder("PROPS_jacket_cuff", col, (hx - 0.078, hy - 0.106, cuff_z), 0.039, 0.044, mat=mat_canvas, rot=(0.08, -0.10, 0.0), verts=22)
    cuff.scale = (1.05, 0.72, 1.0)
    bkit.add_cylinder("PROPS_jacket_cuff_btn", col, (hx - 0.082, hy - 0.135, cuff_z), 0.006, 0.004, mat=mat_brass, rot=(math.pi / 2, 0, 0.1), verts=12)
    for k, dz in enumerate((0.24, 0.37, 0.50)):
        bkit.add_cylinder(
            f"PROPS_jacket_snap_{k}", col,
            (hx + 0.018, hy - 0.112, hz - dz), 0.006, 0.004,
            mat=mat_brass, rot=(math.pi / 2, 0, -0.15), verts=12,
        )


def build_hanging_umbrella(col, hx, hy, hz, mat_wood, mat_nylon, mat_steel):
    """Folded black umbrella with curved wooden J-handle hanging from coat hook."""
    # Curved wooden J-handle hooked over the metal prong at (hx, hy - 0.055, hz + 0.015)
    uy = hy - 0.058
    h_pts = [
        (hx - 0.055, uy - 0.012, hz - 0.045),
        (hx - 0.056, uy - 0.010, hz + 0.012),
        (hx - 0.044, uy - 0.006, hz + 0.042),
        (hx - 0.014, uy - 0.002, hz + 0.048),
        (hx + 0.002, uy, hz + 0.022),
        (hx + 0.002, uy, hz - 0.095),
    ]
    add_curve_tube("PROPS_umb_handle", col, h_pts, radius=0.0095, mat=mat_wood, bevel_res=5)

    # Pleated folded black nylon canopy hanging from z = hz - 0.095 down to hz - 0.72
    bm = bmesh.new()
    nu, nv = 32, 16
    z_top = hz - 0.095
    z_bot = hz - 0.715
    grid = []
    for iv in range(nv):
        v = iv / (nv - 1)
        z = z_top + (z_bot - z_top) * v
        # Tapered profile, cinched near v=0.45 by tie strap, flaring slightly above/below
        cinch = 1.0 - 0.22 * math.exp(-((v - 0.46) / 0.12) ** 2)
        base_r = (0.014 + 0.024 * math.sin(v * math.pi * 0.85)) * cinch
        ring = []
        for iu in range(nu):
            a = 2.0 * math.pi * iu / nu
            # 8 crisp umbrella fabric pleats
            pleat = 0.0055 * (1.0 - 0.5 * abs(v - 0.5)) * math.cos(a * 8.0)
            r = max(0.006, base_r + pleat)
            ring.append(bm.verts.new((hx + 0.002 + math.cos(a) * r, uy + math.sin(a) * r, z)))
        grid.append(ring)
    for iv in range(nv - 1):
        for iu in range(nu):
            iu2 = (iu + 1) % nu
            bm.faces.new((grid[iv][iu], grid[iv][iu2], grid[iv + 1][iu2], grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("PROPS_umb_canopy_me")
    bm.to_mesh(me)
    bm.free()
    can = bpy.data.objects.new("PROPS_umb_canopy", me)
    can.data.materials.append(mat_nylon)
    set_smooth(can)
    col.objects.link(can)

    # Tie strap band & brushed steel ferrule tip
    bkit.add_cylinder("PROPS_umb_strap", col, (hx + 0.002, uy, z_top + (z_bot - z_top) * 0.46), 0.028, 0.022, mat=mat_nylon, verts=20)
    bkit.add_cylinder("PROPS_umb_ferrule", col, (hx + 0.002, uy, z_bot - 0.032), 0.0055, 0.072, mat=mat_steel, verts=14)


def build_casual_shoe(col, name, loc, rot_z, mirror_x, mat_upper, mat_sole, mat_lace, mat_in):
    """Detailed low-top worn casual sneaker resting strictly at z = 0.0."""
    root = bpy.data.objects.new(f"{name}_root", None)
    root.location = loc
    root.rotation_euler = (0.0, 0.0, math.radians(rot_z))
    col.objects.link(root)

    sgn = -1.0 if mirror_x else 1.0
    # Vulcanized rubber sole (z = 0.0 .. 0.022)
    bm = bmesh.new()
    nu = 24
    # Shoe footprint along Y (-0.135 heel .. +0.135 toe)
    sole_pts = []
    for i in range(nu):
        a = 2.0 * math.pi * i / nu
        ca, sa = math.cos(a), math.sin(a)
        y = sa * 0.135
        # Wider at forefoot, narrower at waist/heel
        if sa > 0:
            wx = 0.048 * (1.0 - 0.25 * (sa ** 3))
        else:
            wx = 0.039 * (1.0 - 0.10 * (abs(sa) ** 2))
        x = ca * wx + sgn * 0.006 * math.sin(sa * math.pi)
        sole_pts.append((x, y))

    bot_v = [bm.verts.new((x * 0.96, y * 0.98, 0.0)) for x, y in sole_pts]
    top_v = [bm.verts.new((x, y, 0.022)) for x, y in sole_pts]
    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((bot_v[i], bot_v[i2], top_v[i2], top_v[i]))
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_sole_me")
    bm.to_mesh(me)
    bm.free()
    sole = bpy.data.objects.new(name + "_sole", me)
    sole.data.materials.append(mat_sole)
    set_smooth(sole)
    sole.parent = root
    col.objects.link(sole)

    # Sculpted shoe upper (z = 0.020 .. 0.092)
    bm2 = bmesh.new()
    rings = []
    for lv, z, sc_x, sc_y, y_sh in [
        (0, 0.020, 0.98, 0.98, 0.0),
        (1, 0.044, 0.94, 0.95, -0.006),
        (2, 0.068, 0.84, 0.78, -0.026),
        (3, 0.090, 0.68, 0.44, -0.068),
    ]:
        ring = []
        for x, y in sole_pts:
            # Drop toe profile smoothly so forefoot stays low while heel rises to collar
            zt = z
            if y > 0.02 and lv >= 2:
                zt = 0.044 + (z - 0.044) * max(0.15, 1.0 - (y / 0.135) * 0.92)
            ring.append(bm2.verts.new((x * sc_x, y * sc_y + y_sh, zt)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm2.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))
    # Inner dark ankle cavity
    in_ring = [bm2.verts.new((v.co.x * 0.75, v.co.y * 0.78 - 0.01, 0.032)) for v in rings[-1]]
    for i in range(nu):
        i2 = (i + 1) % nu
        bm2.faces.new((rings[-1][i], rings[-1][i2], in_ring[i2], in_ring[i]))
    bm2.faces.new(in_ring)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    me2 = bpy.data.meshes.new(name + "_upper_me")
    bm2.to_mesh(me2)
    bm2.free()
    up = bpy.data.objects.new(name + "_upper", me2)
    up.data.materials.append(mat_upper)
    set_smooth(up)
    up.parent = root
    col.objects.link(up)

    # Criss-cross shoelaces across vamp
    for k in range(4):
        ly = 0.005 + k * 0.017
        lz = 0.064 - k * 0.0055
        l1 = add_curve_tube(
            f"{name}_lace_{k}", col,
            [(-0.022, ly, lz), (0.0, ly + 0.006, lz + 0.004), (0.022, ly + 0.011, lz - 0.001)],
            radius=0.0022, mat=mat_lace, bevel_res=2, res_u=4, nurbs=False,
        )
        l1.parent = root


def build_entryway_props(col, mats):
    y_wall = -L.WALL_T  # -0.22

    # --- A. Rustic dark-wood wall coat rack + 3 antique brass pegs (x=-0.98..-0.55, z=1.70) ---
    # Strictly clear of light switch (x=-0.68, z=1.24), left door casing (-0.548), swinging door (+0.46),
    # and >= 0.50m clear of the entire 1800-frame camera trajectory!
    rx0, rx1 = -0.98, -0.55
    rz = 1.70
    bkit.add_box("PROPS_coat_rack_board", col, rx0, rx1, y_wall - 0.024, y_wall, rz - 0.048, rz + 0.048, mat=mats["dark_wood"], bevel=0.005)
    hook_xs = (-0.89, -0.74, -0.585)
    for i, hx in enumerate(hook_xs):
        # Weathered brass mounting backplate + turned brass coat peg + curved brass hook
        bkit.add_box(f"PROPS_hook_plate_{i}", col, hx - 0.013, hx + 0.013, y_wall - 0.028, y_wall - 0.023, rz - 0.028, rz + 0.028, mat=mats["brass"], bevel=0.002)
        bkit.add_cylinder(f"PROPS_hook_peg_{i}", col, (hx, y_wall - 0.048, rz + 0.004), 0.0085, 0.044, mat=mats["brass"], rot=(math.pi / 2, 0, 0), verts=14)
        pts = [
            (hx, y_wall - 0.026, rz - 0.012),
            (hx, y_wall - 0.058, rz - 0.015),
            (hx, y_wall - 0.074, rz + 0.014),
            (hx, y_wall - 0.068, rz + 0.036),
        ]
        add_curve_tube(f"PROPS_hook_prong_{i}", col, pts, radius=0.0048, mat=mats["brass"], bevel_res=3)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0075, location=(hx, y_wall - 0.068, rz + 0.038))
        sp = bpy.context.active_object
        sp.name = f"PROPS_hook_tip_{i}"
        sp.data.materials.append(mats["brass"])
        bkit.link_obj(sp, col)

    # --- B. Sculpted draped dark-olive/charcoal rain jacket on left brass peg (x=-0.89) ---
    build_draped_jacket(col, hook_xs[0], y_wall - 0.024, rz - 0.004, mats["jacket"], mats["brass"])

    # --- C. Folded black umbrella with curved wooden J-handle on right brass peg (x=-0.585) ---
    build_hanging_umbrella(col, hook_xs[2], y_wall - 0.024, rz + 0.006, mats["dark_wood_gloss"], mats["umbrella"], mats["steel"])

    # --- D. Woven brown coir doormat at L.MAT_IN (x=0.0, y=-0.68, w=0.78, d=0.46, z=0..0.016) ---
    M = L.MAT_IN
    mat_obj = bkit.add_box(
        "PROPS_doormat_coir", col,
        M["x"] - M["w"] / 2, M["x"] + M["w"] / 2,
        M["y"] - M["d"] / 2, M["y"] + M["d"] / 2,
        0.002, 0.016, mat=mats["coir"], bevel=0.003,
    )
    me = mat_obj.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / M["w"] + 0.5, co.y / M["d"] + 0.5)
    bkit.add_box(
        "PROPS_doormat_backing", col,
        M["x"] - M["w"] / 2 - 0.004, M["x"] + M["w"] / 2 + 0.004,
        M["y"] - M["d"] / 2 - 0.004, M["y"] + M["d"] / 2 + 0.004,
        0.0, 0.003, mat=mats["rubber_dark"], bevel=0.001,
    )

    # --- E. Weathered entryway shoe-tray & umbrella drip mat + worn casual shoes beneath coat rack ---
    tx0, tx1, ty0, ty1 = -1.08, -0.54, -0.58, -0.25
    bkit.add_box("PROPS_entry_drip_tray", col, tx0, tx1, ty0, ty1, 0.0, 0.010, mat=mats["rubber_dark"], bevel=0.002)
    for lx0, lx1, ly0, ly1, tag in (
        (tx0, tx1, ty0, ty0 + 0.016, "f"),
        (tx0, tx1, ty1 - 0.016, ty1, "b"),
        (tx0, tx0 + 0.016, ty0, ty1, "l"),
        (tx1 - 0.016, tx1, ty0, ty1, "r"),
    ):
        bkit.add_box(f"PROPS_entry_tray_lip_{tag}", col, lx0, lx1, ly0, ly1, 0.008, 0.026, mat=mats["rubber_dark"], bevel=0.003)

    build_casual_shoe(col, "PROPS_shoe_L", (-0.95, -0.43, 0.010), rot_z=172.0, mirror_x=False,
                      mat_upper=mats["shoe_canvas"], mat_sole=mats["shoe_sole"], mat_lace=mats["shoe_lace"], mat_in=mats["rubber_dark"])
    build_casual_shoe(col, "PROPS_shoe_R", (-0.77, -0.45, 0.010), rot_z=156.0, mirror_x=True,
                      mat_upper=mats["shoe_canvas"], mat_sole=mats["shoe_sole"], mat_lace=mats["shoe_lace"], mat_in=mats["rubber_dark"])

    # --- F. Lived-in Warm Hallway Depth Visible Straight Through Open '408' Doorway in Shot 06 (f1260)! ---
    # 1. Woven vintage dark-burgundy/ochre hallway runner rug leading from doormat toward rear hall
    bkit.add_box("PROPS_hall_runner_pad", col, -0.29, +0.27, -5.42, -1.26, 0.0, 0.004, mat=mats["rubber_dark"])
    bkit.add_box("PROPS_hall_runner_rug", col, -0.28, +0.26, -5.40, -1.28, 0.003, 0.009, mat=mats["pillow_rust"], bevel=0.002)
    # Woven ochre border bands along runner edges
    bkit.add_box("PROPS_hall_runner_bL", col, -0.26, -0.21, -5.36, -1.32, 0.008, 0.010, mat=mats["blanket"])
    bkit.add_box("PROPS_hall_runner_bR", col, +0.19, +0.24, -5.36, -1.32, 0.008, 0.010, mat=mats["blanket"])

    # 2. Narrow vintage weathered dark-wood hallway console / mail shelf against rear wall (y=-5.66, x=+0.52..+1.40)
    #    Directly visible in the left-center of the open '408' doorway in Shot 06!
    cy0, cy1 = L.ROOM["y0"] + 0.005, L.ROOM["y0"] + 0.34  # -5.655 .. -5.32
    cx0, cx1 = 0.54, 1.38
    cz_top = 0.78
    bkit.add_box("PROPS_hall_cons_top", col, cx0, cx1, cy0, cy1, cz_top - 0.028, cz_top, mat=mats["dark_wood"], bevel=0.004)
    bkit.add_box("PROPS_hall_cons_apron", col, cx0 + 0.03, cx1 - 0.03, cy0 + 0.02, cy1 - 0.02, cz_top - 0.105, cz_top - 0.028, mat=mats["dark_wood"])
    bkit.add_box("PROPS_hall_cons_shelf", col, cx0 + 0.03, cx1 - 0.03, cy0 + 0.03, cy1 - 0.03, 0.16, 0.185, mat=mats["dark_wood"], bevel=0.002)
    # Brass drawer pull knob on console apron
    bkit.add_cylinder("PROPS_hall_cons_pull", col, (0.5 * (cx0 + cx1), cy1 + 0.005, cz_top - 0.068), 0.012, 0.016, mat=mats["brass"], rot=(math.pi / 2, 0, 0), verts=14)
    for lx in (cx0 + 0.04, cx1 - 0.04):
        for ly in (cy0 + 0.04, cy1 - 0.04):
            bkit.add_box(f"PROPS_hall_cons_leg_{lx:.2f}_{ly:.2f}", col, lx - 0.020, lx + 0.020, ly - 0.020, ly + 0.020, 0.0, cz_top - 0.028, mat=mats["dark_wood"], bevel=0.003)

    # Hallway shoe-tray & pair of house slippers on lower console shelf (z=0.185)
    bkit.add_box("PROPS_hall_shoe_tray", col, cx0 + 0.10, cx0 + 0.62, cy0 + 0.05, cy1 - 0.05, 0.185, 0.202, mat=mats["rubber_dark"], bevel=0.002)
    build_casual_shoe(col, "PROPS_hall_slip_L", (cx0 + 0.26, cy0 + 0.17, 0.202), rot_z=8.0, mirror_x=False,
                      mat_upper=mats["blanket"], mat_sole=mats["rubber_dark"], mat_lace=mats["dark_wood"], mat_in=mats["rubber_dark"])
    build_casual_shoe(col, "PROPS_hall_slip_R", (cx0 + 0.44, cy0 + 0.16, 0.202), rot_z=-10.0, mirror_x=True,
                      mat_upper=mats["blanket"], mat_sole=mats["rubber_dark"], mat_lace=mats["dark_wood"], mat_in=mats["rubber_dark"])

    # Ceramic catchall bowl, brass key dish & stacked mail envelopes on console tabletop (z=cz_top)
    make_lathe_mesh("PROPS_hall_bowl", col, [
        (0.0, 0.0), (0.045, 0.0), (0.072, 0.022), (0.078, 0.052), (0.072, 0.054), (0.064, 0.026), (0.040, 0.008), (0.0, 0.008)
    ], segs=24, loc=(cx0 + 0.22, cy0 + 0.18, cz_top), mat=mats["stoneware"])
    bkit.add_box("PROPS_hall_book_1", col, cx0 + 0.46, cx0 + 0.68, cy0 + 0.09, cy0 + 0.25, cz_top, cz_top + 0.026, mat=mats["book_red"], bevel=0.001)
    bkit.add_box("PROPS_hall_book_2", col, cx0 + 0.48, cx0 + 0.67, cy0 + 0.10, cy0 + 0.24, cz_top + 0.026, cz_top + 0.048, mat=mats["book_cream"], bevel=0.001)
    for mi, (mx, my, mz, mrz) in enumerate(((cx0 + 0.72, cy0 + 0.18, cz_top, 12.0), (cx0 + 0.74, cy0 + 0.16, cz_top + 0.004, -18.0))):
        ev = bkit.add_box(f"PROPS_hall_mail_{mi}", col, -0.095, 0.095, -0.050, 0.050, 0.0, 0.003, mat=mats["mail"])
        ev.location = (mx, my, mz)
        ev.rotation_euler = (0.0, 0.0, math.radians(mrz))

    # 3. Warm framed vintage notice/landscape print mounted above hallway console (y = -5.66, x = +0.96, z = 1.46)
    rw_y = L.ROOM["y0"] + 0.002
    fw_x, fw_z, fw_w, fw_h = 0.96, 1.46, 0.46, 0.58
    fd, fbw, fmw = 0.024, 0.026, 0.048
    bkit.add_box("PROPS_hall_fr_T", col, fw_x - fw_w / 2, fw_x + fw_w / 2, rw_y, rw_y + fd, fw_z + fw_h / 2 - fbw, fw_z + fw_h / 2, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_hall_fr_B", col, fw_x - fw_w / 2, fw_x + fw_w / 2, rw_y, rw_y + fd, fw_z - fw_h / 2, fw_z - fw_h / 2 + fbw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_hall_fr_L", col, fw_x - fw_w / 2, fw_x - fw_w / 2 + fbw, rw_y, rw_y + fd, fw_z - fw_h / 2 + fbw, fw_z + fw_h / 2 - fbw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_hall_fr_R", col, fw_x + fw_w / 2 - fbw, fw_x + fw_w / 2, rw_y, rw_y + fd, fw_z - fw_h / 2 + fbw, fw_z + fw_h / 2 - fbw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_hall_fr_mat", col, fw_x - fw_w / 2 + fbw, fw_x + fw_w / 2 - fbw, rw_y + 0.004, rw_y + 0.010, fw_z - fw_h / 2 + fbw, fw_z + fw_h / 2 - fbw, mat=mats["matboard"])
    aw, ah = fw_w - 2 * (fbw + fmw), fw_h - 2 * (fbw + fmw)
    h_art = bkit.add_box("PROPS_hall_fr_art", col, fw_x - aw / 2, fw_x + aw / 2, rw_y + 0.010, rw_y + 0.012, fw_z - ah / 2, fw_z + ah / 2, mat=mats["art_landscape"])
    me_a = h_art.data
    uv_a = me_a.uv_layers.active.data
    for poly in me_a.polygons:
        for li in poly.loop_indices:
            co = me_a.vertices[me_a.loops[li].vertex_index].co
            uv_a[li].uv = (co.x / aw + 0.5, co.z / ah + 0.5)
    bkit.add_box("PROPS_hall_fr_gl", col, fw_x - fw_w / 2 + fbw, fw_x + fw_w / 2 - fbw, rw_y + 0.018, rw_y + 0.020, fw_z - fw_h / 2 + fbw, fw_z + fw_h / 2 - fbw, mat=mats["frame_glass"])

    # Small wooden mail/key holder rail mounted beside console print (x=+0.56..+0.72, z=1.12)
    bkit.add_box("PROPS_hall_keyrack", col, 0.54, 0.72, rw_y, rw_y + 0.018, 1.06, 1.14, mat=mats["wood_warm"], bevel=0.002)
    for kx in (0.58, 0.63, 0.68):
        bkit.add_cylinder(f"PROPS_hall_kpeg_{kx:.2f}", col, (kx, rw_y + 0.026, 1.09), 0.004, 0.020, mat=mats["brass"], rot=(math.pi / 2, 0, 0), verts=10)

    # 4. Warm framed notice/botanical print on right rear hallway wall (x=+0.35, y=-6.35, z=1.44, visible deep inside '408'!)
    build_framed_print(
        col, "PROPS_frame_hall_deep", wall_x=L.HALL["x1"] - 0.002, cy=-6.35, cz=1.44, w=0.34, h=0.44,
        facing_sign=-1, mat_frame=mats["dark_wood"], mat_matboard=mats["matboard"],
        mat_art=mats["art_botanical"], mat_glass=mats["frame_glass"],
    )


# ==============================================================================
# 3. KITCHENETTE & DINING CLUTTER
# ==============================================================================
def build_draped_towel(col, name, cx, cy, z_top, width, drop_front, drop_back, axis, mat_towel):
    """Organic draped plaid kitchen towel hanging over a bar (oven handle) or counter edge."""
    bm = bmesh.new()
    nu, nv = 22, 24
    # Profile curve along v in [0..1]: starts down back, arches over z_top, hangs down front
    # axis == '-X': towel width runs along Y, hangs off -X edge!
    grid = []
    for iv in range(nv):
        v = iv / (nv - 1)
        if v < 0.35:
            t = v / 0.35
            off_n = 0.016 * (1.0 - 0.15 * t)
            z = z_top - drop_back * (1.0 - t)
        elif v < 0.50:
            t = (v - 0.35) / 0.15
            ang = t * math.pi
            off_n = math.cos(ang) * 0.016
            z = z_top + math.sin(ang) * 0.014
        else:
            t = (v - 0.50) / 0.50
            off_n = -0.016 - 0.006 * math.sin(t * math.pi)
            z = z_top - drop_front * t

        hang_fac = max(0.0, (v - 0.50) / 0.50) if v >= 0.50 else max(0.0, (0.35 - v) / 0.35)
        ring = []
        for iu in range(nu):
            u = iu / (nu - 1)  # 0..1 across width
            s = (u - 0.5) * width
            # Soft vertical cloth folds
            fold = (math.sin(u * math.pi * 5.0 + 0.4) * 0.009 + math.cos(u * math.pi * 3.0) * 0.005) * hang_fac
            # Gentle taper at top loop & natural flare at bottom
            s_drape = s * (0.86 + 0.18 * hang_fac)
            z_drape = z + math.sin(u * math.pi * 4.0) * 0.006 * hang_fac
            if axis == "-X":
                ring.append(bm.verts.new((cx + off_n + fold, cy + s_drape, z_drape)))
            else:
                ring.append(bm.verts.new((cx + s_drape, cy + off_n + fold, z_drape)))
        grid.append(ring)

    for iv in range(nv - 1):
        for iu in range(nu - 1):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()

    # Planar UV from (u, v) grid index
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            iv = vi // nu
            iu = vi % nu
            uv[li].uv = (iu / (nu - 1), iv / (nv - 1) * 1.4)

    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(mat_towel)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.0035
    set_smooth(obj)
    col.objects.link(obj)
    return obj


def build_cast_iron_skillet(col, name, hang_loc, radius, rot_z, mat_iron):
    """Hanging cast-iron skillet suspended vertically from an S-hook on a backsplash rail."""
    root = bpy.data.objects.new(f"{name}_root", None)
    root.location = hang_loc
    root.rotation_euler = (0.0, 0.0, rot_z)
    col.objects.link(root)

    # S-hook at origin
    h_pts = [(0.0, 0.0, 0.012), (0.0, -0.008, 0.004), (0.0, 0.0, -0.018), (0.0, -0.008, -0.032)]
    hk = add_curve_tube(f"{name}_hook", col, h_pts, radius=0.0028, mat=mat_iron, bevel_res=3)
    hk.parent = root

    # Handle extending down from hook (-0.025 .. -0.155)
    hdl_len = 0.135
    hdl = bkit.add_box(f"{name}_handle", col, -0.012, 0.012, -0.007, 0.003, -0.022 - hdl_len, -0.020, mat=mat_iron, bevel=0.003)
    hdl.parent = root

    # Round sloped skillet pan centered below handle
    pan_z = -0.022 - hdl_len - radius + 0.010
    prof = [
        (0.0, 0.0), (radius * 0.84, 0.0), (radius, 0.036),
        (radius * 0.94, 0.038), (radius * 0.80, 0.007), (0.0, 0.007),
    ]
    pan = make_lathe_mesh(f"{name}_pan", col, prof, segs=32, loc=(0.0, -0.005, pan_z), rot=(math.pi / 2, 0.0, 0.0), mat=mat_iron)
    pan.parent = root


def build_kitchen_dining_props(col, mats):
    cz = L.KITCHEN["counter_z"]  # 0.91
    x_wall = L.ROOM["x1"]        # 4.40
    y_wall = -L.WALL_T           # -0.22

    # --- A. Draped plaid kitchen dish towels (oven door handle + counter edge) ---
    # Oven handle verified at x=3.722, y=-2.15, z=0.74
    build_draped_towel(col, "PROPS_towel_oven", cx=3.714, cy=-2.18, z_top=0.748, width=0.23, drop_front=0.29, drop_back=0.14, axis="-X", mat_towel=mats["towel"])
    # Counter edge towel draped near north right counter (x=3.78, y=-1.52, z=0.91)
    build_draped_towel(col, "PROPS_towel_counter", cx=3.782, cy=-1.52, z_top=cz + 0.002, width=0.21, drop_front=0.24, drop_back=0.12, axis="-X", mat_towel=mats["towel"])

    # --- B. Brass utensil rails with hanging cast-iron skillets & utensils ---
    # Right backsplash rail near window (visible through WIN_KITCHEN & from living room!)
    rail_x = x_wall - 0.038
    rail_z = 1.37
    bkit.add_cylinder("PROPS_rail_right", col, (rail_x, -1.24, rail_z), 0.0065, 0.62, mat=mats["brass"], rot=(math.pi / 2, 0, 0), verts=14)
    for by in (-1.52, -0.96):
        bkit.add_cylinder(f"PROPS_rail_brkR_{int(abs(by)*100)}", col, (x_wall - 0.022, by, rail_z), 0.008, 0.036, mat=mats["brass"], rot=(0, math.pi / 2, 0), verts=12)
    # 2 hanging cast-iron skillets facing into room (-X)
    build_cast_iron_skillet(col, "PROPS_skillet_lg", (rail_x - 0.006, -1.36, rail_z), radius=0.102, rot_z=math.pi / 2, mat_iron=mats["cast_iron"])
    build_cast_iron_skillet(col, "PROPS_skillet_sm", (rail_x - 0.006, -1.12, rail_z), radius=0.082, rot_z=math.pi / 2, mat_iron=mats["cast_iron"])

    # Back backsplash short rail left of WIN_KITCHEN (x=1.88..2.30, y=-0.258, z=1.36) with hanging ladle
    bkit.add_cylinder("PROPS_rail_back", col, (2.09, y_wall - 0.038, 1.36), 0.006, 0.42, mat=mats["brass"], rot=(0, math.pi / 2, 0), verts=14)
    for bx in (1.90, 2.28):
        bkit.add_cylinder(f"PROPS_rail_brkB_{int(bx*100)}", col, (bx, y_wall - 0.022, 1.36), 0.007, 0.034, mat=mats["brass"], rot=(math.pi / 2, 0, 0), verts=12)
    # Hanging stainless ladle & wooden spoon
    bkit.add_cylinder("PROPS_ladle_stem", col, (2.02, y_wall - 0.044, 1.24), 0.004, 0.22, mat=mats["steel"], verts=10)
    make_lathe_mesh("PROPS_ladle_bowl", col, [(0.0, 0.0), (0.032, 0.008), (0.038, 0.026), (0.034, 0.026), (0.028, 0.011), (0.0, 0.004)],
                    segs=20, loc=(2.02, y_wall - 0.048, 1.115), rot=(math.pi / 2, 0, 0), mat=mats["steel"])
    bkit.add_cylinder("PROPS_spatula_stem", col, (2.18, y_wall - 0.044, 1.24), 0.0045, 0.23, mat=mats["wood_warm"], verts=10)
    bkit.add_box("PROPS_spatula_head", col, 2.155, 2.205, y_wall - 0.048, y_wall - 0.040, 1.07, 1.135, mat=mats["wood_warm"], bevel=0.002)

    # --- C. Poly Haven tea_set_01 selective cozy cluster on back counter left of sink ---
    append_ph_subset(
        "tea_set_01", "PROPS", col,
        include_names={"tea_set_01_teapot_01", "tea_set_01_teapot_01_lid"},
        location=(2.05, -0.52, cz), rotation=(0, 0, math.radians(-28)), scale=(1.0, 1.0, 1.0),
    )
    append_ph_subset(
        "tea_set_01", "PROPS_c1", col,
        include_names={"tea_set_01_cup_small_01"},
        location=(2.24, -0.60, cz), rotation=(0, 0, math.radians(40)), scale=(1.0, 1.0, 1.0),
    )
    append_ph_subset(
        "tea_set_01", "PROPS_c2", col,
        include_names={"tea_set_01_cup_small_02"},
        location=(1.88, -0.64, cz), rotation=(0, 0, math.radians(-55)), scale=(1.0, 1.0, 1.0),
    )

    # --- D. Ceramic utensil/chopsticks crock near sink + stack of stoneware bowls ---
    cx, cy = 2.48, -0.37
    crock_prof = [
        (0.0, 0.0), (0.046, 0.0), (0.054, 0.018), (0.055, 0.132),
        (0.051, 0.142), (0.046, 0.140), (0.046, 0.010), (0.0, 0.010),
    ]
    make_lathe_mesh("PROPS_utensil_crock", col, crock_prof, segs=28, loc=(cx, cy, cz), mat=mats["stoneware"])
    # Wooden spoons & dark bamboo chopsticks sticking out at lively angles
    for i, (dx, dy, rx, ry, h, rad, mt) in enumerate([
        (-0.016, 0.006, 0.16, -0.18, 0.25, 0.0055, mats["wood_warm"]),
        (0.018, -0.008, -0.14, 0.20, 0.26, 0.0055, mats["wood_warm"]),
        (0.004, 0.016, 0.18, 0.08, 0.23, 0.0032, mats["dark_wood"]),
        (-0.008, -0.014, -0.16, -0.12, 0.23, 0.0032, mats["dark_wood"]),
        (0.022, 0.010, 0.12, 0.22, 0.22, 0.0030, mats["dark_wood"]),
    ]):
        bkit.add_cylinder(f"PROPS_utensil_{i}", col, (cx + dx, cy + dy, cz + h * 0.5 + 0.015), rad, h, mat=mt, rot=(rx, ry, 0), verts=10)

    # Stack of 3 ceramic bowls on counter corner (x=3.95, y=-0.52, z=cz)
    bowl_prof = [
        (0.0, 0.0), (0.040, 0.0), (0.072, 0.032), (0.078, 0.058),
        (0.074, 0.060), (0.068, 0.034), (0.038, 0.008), (0.0, 0.008),
    ]
    for k, (bx, by, bz) in enumerate([(3.96, -0.52, cz), (3.964, -0.517, cz + 0.024), (3.958, -0.522, cz + 0.048)]):
        make_lathe_mesh(f"PROPS_bowl_stack_{k}", col, bowl_prof, segs=28, loc=(bx, by, bz), mat=mats["stoneware" if k != 1 else "mug_cream"])

    # --- E. Poly Haven wine_bottles_01 + glass condiment/spice jars on counter & floating shelf ---
    for tag, bname, loc, rz in [
        ("wb1", "wine_bottles_01_champagne", (4.22, -0.50, cz), 18),
        ("wb2", "wine_bottles_01_bordeaux", (4.14, -0.39, cz), -42),
        ("wb3", "wine_bottles_01_alsace", (4.05, -2.92, cz), 35),
    ]:
        append_ph_subset("wine_bottles_01", f"PROPS_{tag}", col, include_names={bname}, location=loc, rotation=(0, 0, math.radians(rz)))

    # Handmade glass condiment/spice jars lined along the floating spice shelf (z = SPICE_SHELF_Z)
    jar_specs = [
        (-3.44, 0.030, 0.092, (0.58, 0.14, 0.06)),  # paprika
        (-3.32, 0.028, 0.084, (0.16, 0.24, 0.10)),  # dried herbs
        (-3.19, 0.032, 0.102, (0.76, 0.62, 0.24)),  # turmeric/curry
        (-3.04, 0.029, 0.088, (0.82, 0.80, 0.74)),  # sea salt
        (-2.86, 0.034, 0.118, (0.28, 0.14, 0.06)),  # coffee beans / peppercorns
        (-2.72, 0.028, 0.095, (0.46, 0.36, 0.12)),  # olive oil / honey
    ]
    for i, (jy, jr, jh, content_rgb) in enumerate(jar_specs):
        jx = 4.305 + (0.012 if i % 2 == 0 else -0.008)
        # Inner colored spice fill
        mc = bkit.make_simple_pbr(f"PROPS_mat_spice_{i}", content_rgb, rough=0.82)
        bkit.add_cylinder(f"PROPS_jar_fill_{i}", col, (jx, jy, SPICE_SHELF_Z + jh * 0.36), jr * 0.84, jh * 0.68, mat=mc, verts=16)
        # Glass jar wall
        bkit.add_cylinder(f"PROPS_jar_glass_{i}", col, (jx, jy, SPICE_SHELF_Z + jh * 0.5), jr, jh, mat=mats["glass_jar"], verts=18)
        # Cork/wooden lid
        bkit.add_cylinder(f"PROPS_jar_lid_{i}", col, (jx, jy, SPICE_SHELF_Z + jh + 0.009), jr * 0.82, 0.020, mat=mats["cork"], verts=16)

    # --- F. Dining table ceramic fruit bowl & scattered mail envelopes (exact top z = DINING_TOP_Z) ---
    D = L.DINING
    fx, fy = D["x"] + 0.18, D["y"] + 0.08
    fbowl_prof = [
        (0.0, 0.0), (0.056, 0.0), (0.105, 0.028), (0.118, 0.068),
        (0.112, 0.072), (0.102, 0.034), (0.052, 0.010), (0.0, 0.010),
    ]
    make_lathe_mesh("PROPS_fruit_bowl", col, fbowl_prof, segs=32, loc=(fx, fy, DINING_TOP_Z), mat=mats["terracotta_glaze"])

    # 5 organic fruits resting snugly inside bowl (z_base = DINING_TOP_Z + 0.012)
    fruit_specs = [
        (-0.038, -0.022, 0.044, 0.035, (1.0, 1.0, 0.94), mats["orange"]),
        (0.040, -0.018, 0.045, 0.036, (1.0, 0.96, 0.92), mats["orange"]),
        (0.002, 0.042, 0.046, 0.034, (0.96, 1.0, 0.94), mats["apple"]),
        (-0.022, 0.016, 0.074, 0.033, (1.0, 0.98, 0.92), mats["orange"]),
        (0.028, 0.022, 0.078, 0.031, (0.92, 0.92, 1.15), mats["pear"]),
    ]
    for i, (ox, oy, oz, rad, sc, fm) in enumerate(fruit_specs):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=rad, location=(fx + ox, fy + oy, DINING_TOP_Z + oz))
        fr = bpy.context.active_object
        fr.name = f"PROPS_fruit_{i}"
        fr.scale = sc
        fr.data.materials.append(fm)
        set_smooth(fr)
        bkit.link_obj(fr, col)
        # Tiny stem
        bkit.add_cylinder(f"PROPS_fruit_stem_{i}", col, (fx + ox, fy + oy, DINING_TOP_Z + oz + rad * sc[2] + 0.004), 0.002, 0.011, mat=mats["dark_wood"], rot=(0.15, -0.1, 0), verts=8)

    # 3 scattered weathered mail envelopes on dining table (strictly stacked at z = DINING_TOP_Z)
    env_specs = [
        (D["x"] - 0.24, D["y"] - 0.14, DINING_TOP_Z, 0.22, 0.11, 14.0),
        (D["x"] - 0.18, D["y"] - 0.08, DINING_TOP_Z + 0.0035, 0.21, 0.105, -22.0),
        (D["x"] - 0.30, D["y"] - 0.04, DINING_TOP_Z + 0.0070, 0.19, 0.098, 6.0),
    ]
    for i, (ex, ey, ez, ew, ed, rz) in enumerate(env_specs):
        ev = bkit.add_box(f"PROPS_mail_env_{i}", col, -ew / 2, ew / 2, -ed / 2, ed / 2, 0.0, 0.003, mat=mats["mail"], bevel=0.0005)
        ev.location = (ex, ey, ez)
        ev.rotation_euler = (0.0, 0.0, math.radians(rz))
        me = ev.data
        uv = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uv[li].uv = (co.x / ew + 0.5, co.y / ed + 0.5)


# ==============================================================================
# 4. LIVING ROOM DETAILS (pillow, throw blanket, power strip/cord, framed prints, potted plant)
# ==============================================================================
def build_throw_pillow(col, loc, rot, mat_pillow):
    """Plump pinched-edge velvet/linen throw pillow resting on sofa."""
    bm = bmesh.new()
    nu, nv = 24, 16
    w, h, thk = 0.38, 0.36, 0.13
    # Build pillow from UV sphere smoothly squashed into square cushion with pinched edges
    bmesh.ops.create_uvsphere(bm, u_segments=nu, v_segments=nv, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Superellipsoid-like square pillow puff
        px = math.copysign(abs(x) ** 0.72, x) * (w * 0.5)
        pz = math.copysign(abs(z) ** 0.72, z) * (h * 0.5)
        edge = max(abs(px) / (w * 0.5), abs(pz) / (h * 0.5))
        puff = math.sqrt(max(0.02, 1.0 - 0.82 * (edge ** 2.4)))
        # Subtle fabric crease wrinkles
        wr = 0.006 * math.sin(px * 22.0 + pz * 14.0)
        py = y * (thk * 0.5) * puff + wr
        v.co = Vector((px, py, pz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("PROPS_throw_pillow_me")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("PROPS_throw_pillow", me)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat_pillow)
    set_smooth(obj)
    col.objects.link(obj)


def build_throw_blanket(col, mat_blanket):
    """Draped woven wool throw blanket folds over the south sofa armrest/seat (L.SOFA)."""
    # Sofa sits at x=-3.05, y=-2.55 (extending approx x=-3.50..-2.68, y=-3.46..-1.64, seat z=0.41, arm/back z=0.68..0.72)
    bm = bmesh.new()
    nu, nv = 26, 26
    grid = []
    for iv in range(nv):
        v = iv / (nv - 1)  # 0 at sofa back (-X), 1 draping down over seat/front (+X)
        # Path goes over sofa backrest/arm then drapes smoothly across seat cushion
        x = -3.42 + v * 0.68
        if v < 0.30:
            t = v / 0.30
            z_base = 0.54 + 0.19 * math.sin(t * math.pi * 0.65)
        elif v < 0.68:
            t = (v - 0.30) / 0.38
            z_base = 0.71 - 0.285 * (t ** 1.2)
        else:
            t = (v - 0.68) / 0.32
            z_base = 0.425 - 0.22 * (t ** 1.35)
        ring = []
        for iu in range(nu):
            u = iu / (nu - 1)
            y = -3.44 + u * 0.54 + math.sin(v * 3.5) * 0.03
            fold = (math.sin(u * math.pi * 5.0 + v * 2.2) * 0.014 + math.cos(u * math.pi * 8.0) * 0.006)
            ring.append(bm.verts.new((x + fold * 0.35, y, z_base + abs(fold))))
        grid.append(ring)
    for iv in range(nv - 1):
        for iu in range(nu - 1):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("PROPS_throw_blanket_me")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("PROPS_throw_blanket", me)
    obj.data.materials.append(mat_blanket)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.009
    set_smooth(obj)
    col.objects.link(obj)


def build_framed_print(col, name, wall_x, cy, cz, w, h, facing_sign, mat_frame, mat_matboard, mat_art, mat_glass):
    """Framed wall artwork with dark walnut bevelled frame, recessed cream mat, artwork & glass pane.
    facing_sign == +1: mounted on left wall (x = wall_x), facing +X.
    facing_sign == -1: mounted on right wall (x = wall_x), facing -X.
    """
    d = 0.026
    fw = 0.026  # frame molding width
    mw = 0.052  # mat board border width
    s = facing_sign
    x0 = wall_x if s > 0 else wall_x - d
    x1 = wall_x + d if s > 0 else wall_x

    # 4 outer frame rails
    bkit.add_box(f"{name}_fr_T", col, x0, x1, cy - w / 2, cy + w / 2, cz + h / 2 - fw, cz + h / 2, mat=mat_frame, bevel=0.003)
    bkit.add_box(f"{name}_fr_B", col, x0, x1, cy - w / 2, cy + w / 2, cz - h / 2, cz - h / 2 + fw, mat=mat_frame, bevel=0.003)
    bkit.add_box(f"{name}_fr_L", col, x0, x1, cy - w / 2, cy - w / 2 + fw, cz - h / 2 + fw, cz + h / 2 - fw, mat=mat_frame, bevel=0.003)
    bkit.add_box(f"{name}_fr_R", col, x0, x1, cy + w / 2 - fw, cy + w / 2, cz - h / 2 + fw, cz + h / 2 - fw, mat=mat_frame, bevel=0.003)

    # Cream mat board backing recessed inside frame
    xm0 = wall_x + 0.004 if s > 0 else wall_x - 0.010
    xm1 = wall_x + 0.010 if s > 0 else wall_x - 0.004
    bkit.add_box(f"{name}_matboard", col, xm0, xm1, cy - w / 2 + fw, cy + w / 2 - fw, cz - h / 2 + fw, cz + h / 2 - fw, mat=mat_matboard)

    # Artwork print plane strictly in front of mat board with exact 0..1 upright UVs
    aw = w - 2 * (fw + mw)
    ah = h - 2 * (fw + mw)
    xa0 = wall_x + 0.010 if s > 0 else wall_x - 0.012
    xa1 = wall_x + 0.012 if s > 0 else wall_x - 0.010
    art = bkit.add_box(f"{name}_art", col, xa0, xa1, cy - aw / 2, cy + aw / 2, cz - ah / 2, cz + ah / 2, mat=mat_art)
    me = art.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = (co.y / aw) + 0.5
            if s < 0:
                u = 1.0 - u
            v = (co.z / ah) + 0.5
            uv[li].uv = (u, v)

    # Subtle protective glass sheet
    xg0 = wall_x + 0.019 if s > 0 else wall_x - 0.021
    xg1 = wall_x + 0.021 if s > 0 else wall_x - 0.019
    bkit.add_box(f"{name}_glass", col, xg0, xg1, cy - w / 2 + fw, cy + w / 2 - fw, cz - h / 2 + fw, cz + h / 2 - fw, mat=mat_glass)


def build_living_details(col, mats):
    R = L.ROOM
    y_wall = -L.WALL_T  # -0.22

    # --- A. Cozy throw pillow & draped wool throw blanket on sofa ---
    build_throw_pillow(col, loc=(-2.94, -3.14, 0.56), rot=(math.radians(24), math.radians(-14), math.radians(32)), mat_pillow=mats["pillow_rust"])
    build_throw_blanket(col, mats["blanket"])

    # --- B. Power strip & trailing black cord along baseboard ---
    px, py = -2.42, y_wall - 0.11  # -0.33
    bkit.add_box("PROPS_pwr_strip", col, px - 0.12, px + 0.12, py - 0.026, py + 0.026, 0.0, 0.026, mat=mats["remote_body"], bevel=0.004)
    # Glowing tiny warm-red rocker switch + 4 socket faces
    bkit.add_box("PROPS_pwr_switch", col, px - 0.105, px - 0.088, py - 0.010, py + 0.010, 0.025, 0.031, mat=mats["pwr_led"], bevel=0.001)
    for i in range(4):
        sx = px - 0.055 + i * 0.048
        bkit.add_box(f"PROPS_pwr_sock_{i}", col, sx - 0.014, sx + 0.014, py - 0.014, py + 0.014, 0.024, 0.027, mat=mats["rubber_dark"])
    # Plugged-in black transformer brick
    bkit.add_box("PROPS_pwr_brick", col, px + 0.030, px + 0.072, py - 0.020, py + 0.020, 0.026, 0.068, mat=mats["remote_body"], bevel=0.003)
    # Cords snaking neatly along the floor baseboard (staying strictly grounded on z=0.004, never floating up bare walls!)
    cord_pts = [
        (px + 0.12, py, 0.012),
        (px + 0.22, py + 0.03, 0.004),
        (px + 0.44, y_wall - 0.032, 0.004),
        (px + 0.72, y_wall - 0.026, 0.004),
        (px + 0.96, y_wall - 0.024, 0.004),
    ]
    add_curve_tube("PROPS_pwr_cord_wall", col, cord_pts, radius=0.0038, mat=mats["rubber_dark"], bevel_res=3)
    cord2_pts = [
        (px + 0.05, py - 0.02, 0.045),
        (px - 0.12, py - 0.12, 0.004),
        (-2.85, -0.52, 0.004),
        (-3.45, -0.82, 0.004),
        (-3.52, -1.65, 0.004),
    ]
    add_curve_tube("PROPS_pwr_cord_floor", col, cord2_pts, radius=0.0034, mat=mats["rubber_dark"], bevel_res=3)

    # --- C. Framed CC0/procedural wall prints ---
    # Hero misty mountain ink-wash landscape on left living wall (matching 01_apartment_night.png)
    build_framed_print(
        col, "PROPS_frame_living", wall_x=R["x0"] + 0.002, cy=-2.90, cz=1.64, w=0.46, h=0.60,
        facing_sign=+1, mat_frame=mats["dark_wood"], mat_matboard=mats["matboard"],
        mat_art=mats["art_landscape"], mat_glass=mats["frame_glass"],
    )
    # Secondary botanical study on right rear wall near dining
    build_framed_print(
        col, "PROPS_frame_dining", wall_x=R["x1"] - 0.002, cy=-4.98, cz=1.58, w=0.36, h=0.46,
        facing_sign=-1, mat_frame=mats["dark_wood"], mat_matboard=mats["matboard"],
        mat_art=mats["art_botanical"], mat_glass=mats["frame_glass"],
    )
    # Rear living wall framed landscape print (visible in closing frames f1740!)
    rw_y = R["y0"] + 0.002
    rw_x, rw_z, rw_w, rw_h = -2.05, 1.62, 0.44, 0.56
    rw_d, rw_fw, rw_mw = 0.024, 0.024, 0.046
    bkit.add_box("PROPS_frame_rear_T", col, rw_x - rw_w / 2, rw_x + rw_w / 2, rw_y, rw_y + rw_d, rw_z + rw_h / 2 - rw_fw, rw_z + rw_h / 2, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_frame_rear_B", col, rw_x - rw_w / 2, rw_x + rw_w / 2, rw_y, rw_y + rw_d, rw_z - rw_h / 2, rw_z - rw_h / 2 + rw_fw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_frame_rear_L", col, rw_x - rw_w / 2, rw_x - rw_w / 2 + rw_fw, rw_y, rw_y + rw_d, rw_z - rw_h / 2 + rw_fw, rw_z + rw_h / 2 - rw_fw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_frame_rear_R", col, rw_x + rw_w / 2 - rw_fw, rw_x + rw_w / 2, rw_y, rw_y + rw_d, rw_z - rw_h / 2 + rw_fw, rw_z + rw_h / 2 - rw_fw, mat=mats["dark_wood"], bevel=0.003)
    bkit.add_box("PROPS_frame_rear_mat", col, rw_x - rw_w / 2 + rw_fw, rw_x + rw_w / 2 - rw_fw, rw_y + 0.004, rw_y + 0.010, rw_z - rw_h / 2 + rw_fw, rw_z + rw_h / 2 - rw_fw, mat=mats["matboard"])
    aw, ah = rw_w - 2 * (rw_fw + rw_mw), rw_h - 2 * (rw_fw + rw_mw)
    r_art = bkit.add_box("PROPS_frame_rear_art", col, rw_x - aw / 2, rw_x + aw / 2, rw_y + 0.010, rw_y + 0.012, rw_z - ah / 2, rw_z + ah / 2, mat=mats["art_botanical"])
    me = r_art.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / aw + 0.5, co.z / ah + 0.5)
    bkit.add_box("PROPS_frame_rear_glass", col, rw_x - rw_w / 2 + rw_fw, rw_x + rw_w / 2 - rw_fw, rw_y + 0.018, rw_y + 0.020, rw_z - rw_h / 2 + rw_fw, rw_z + rw_h / 2 - rw_fw, mat=mats["frame_glass"])

    # --- D. Potted indoor plant (calathea_orbifolia_01_b in terracotta pot, front-left corner) ---
    pl_x, pl_y = -3.26, -0.58
    # Terracotta saucer + pot resting strictly on z = 0.0
    saucer_prof = [(0.0, 0.0), (0.115, 0.0), (0.132, 0.022), (0.125, 0.024), (0.108, 0.007), (0.0, 0.007)]
    make_lathe_mesh("PROPS_plant_saucer", col, saucer_prof, segs=28, loc=(pl_x, pl_y, 0.0), mat=mats["terracotta"])
    pot_prof = [
        (0.0, 0.007), (0.092, 0.007), (0.128, 0.215), (0.136, 0.220),
        (0.136, 0.245), (0.122, 0.245), (0.118, 0.210), (0.088, 0.020), (0.0, 0.020),
    ]
    make_lathe_mesh("PROPS_plant_pot", col, pot_prof, segs=28, loc=(pl_x, pl_y, 0.0), mat=mats["terracotta"])
    bkit.add_cylinder("PROPS_plant_soil", col, (pl_x, pl_y, 0.205), 0.116, 0.025, mat=mats["soil"], verts=24)
    append_ph_subset(
        "calathea_orbifolia_01", "PROPS_plant", col,
        include_names={"calathea_orbifolia_01_b"},
        location=(pl_x, pl_y, 0.210), rotation=(0, 0, math.radians(35)), scale=(1.15, 1.15, 1.15),
    )


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection("PROPS")

    mats = {
        "mug": make_tex_mat("PROPS_mat_mug_floral", "mug_floral.png", rough=0.18, coat=0.68, coat_rough=0.06),
        "mug_cream": bkit.make_simple_pbr("PROPS_mat_mug_cream", (0.76, 0.72, 0.64), rough=0.20, coat=0.65),
        "coffee": bkit.make_simple_pbr("PROPS_mat_coffee", (0.007, 0.003, 0.001), rough=0.08, coat=0.35, ior=1.34),
        "book_red": make_tex_mat("PROPS_mat_book_red", "book_cover_red.png", rough=0.72),
        "book_cream": make_tex_mat("PROPS_mat_book_cream", "book_cover_cream.png", rough=0.76),
        "pages": bkit.make_simple_pbr("PROPS_mat_book_pages", (0.78, 0.73, 0.62), rough=0.88),
        "remote_body": bkit.make_simple_pbr("PROPS_mat_remote_body", (0.045, 0.046, 0.050), rough=0.42),
        "remote_btn": bkit.make_simple_pbr("PROPS_mat_remote_btn", (0.11, 0.11, 0.12), rough=0.58),
        "remote_red": bkit.make_simple_pbr("PROPS_mat_remote_red", (0.58, 0.07, 0.06), rough=0.45),
        "glass_dark": bkit.make_simple_pbr("PROPS_mat_glass_dark", (0.02, 0.01, 0.01), rough=0.06, coat=0.9),
        "dish_dark": bkit.make_simple_pbr("PROPS_mat_dish_dark", (0.085, 0.078, 0.072), rough=0.26, coat=0.55),
        "brass": bkit.make_simple_pbr("PROPS_mat_brass", (0.64, 0.48, 0.20), rough=0.30, metallic=0.88),
        "steel": bkit.make_simple_pbr("PROPS_mat_steel", (0.66, 0.67, 0.69), rough=0.24, metallic=0.92),
        "iron": bkit.make_simple_pbr("PROPS_mat_wrought_iron", (0.07, 0.068, 0.066), rough=0.48, metallic=0.82),
        "cast_iron": bkit.make_simple_pbr("PROPS_mat_cast_iron", (0.048, 0.046, 0.045), rough=0.44, metallic=0.78),
        "dark_wood": bkit.make_simple_pbr("PROPS_mat_dark_wood", (0.11, 0.065, 0.036), rough=0.46),
        "dark_wood_gloss": bkit.make_simple_pbr("PROPS_mat_dark_wood_gloss", (0.14, 0.072, 0.032), rough=0.22, coat=0.65),
        "wood_warm": bkit.make_simple_pbr("PROPS_mat_wood_warm", (0.42, 0.28, 0.15), rough=0.54),
        "jacket": make_fabric_mat("PROPS_mat_jacket_canvas", (0.088, 0.090, 0.062), rough=0.88, scale=95.0, bump=0.26, sheen=0.38, ao_dark=0.62),
        "umbrella": make_fabric_mat("PROPS_mat_umbrella_nylon", (0.016, 0.017, 0.020), rough=0.38, scale=140.0, bump=0.06, sheen=0.15, ao_dark=0.45),
        "coir": make_tex_mat("PROPS_mat_coir", "coir_mat.png", bump_file="coir_mat_bump.png", rough=0.94, bump_str=0.65, bump_dist=0.006),
        "rubber_dark": bkit.make_simple_pbr("PROPS_mat_rubber_dark", (0.04, 0.04, 0.042), rough=0.72),
        "shoe_canvas": make_fabric_mat("PROPS_mat_shoe_canvas", (0.075, 0.082, 0.095), rough=0.84, scale=110.0, bump=0.18),
        "shoe_sole": bkit.make_simple_pbr("PROPS_mat_shoe_sole", (0.56, 0.53, 0.46), rough=0.74),
        "shoe_lace": bkit.make_simple_pbr("PROPS_mat_shoe_lace", (0.64, 0.60, 0.52), rough=0.85),
        "towel": make_tex_mat("PROPS_mat_dish_towel", "dish_towel_plaid.png", rough=0.88),
        "stoneware": bkit.make_simple_pbr("PROPS_mat_stoneware", (0.66, 0.61, 0.52), rough=0.34, coat=0.32),
        "glass_jar": bkit.make_simple_pbr("PROPS_mat_glass_jar", (0.94, 0.96, 0.94), rough=0.06, ior=1.50, transmission=0.88),
        "cork": bkit.make_simple_pbr("PROPS_mat_cork", (0.44, 0.30, 0.17), rough=0.86),
        "terracotta": bkit.make_simple_pbr("PROPS_mat_terracotta", (0.44, 0.20, 0.12), rough=0.76),
        "terracotta_glaze": bkit.make_simple_pbr("PROPS_mat_terracotta_glaze", (0.48, 0.24, 0.14), rough=0.32, coat=0.45),
        "orange": bkit.make_simple_pbr("PROPS_mat_orange", (0.76, 0.30, 0.04), rough=0.42, coat=0.18),
        "apple": bkit.make_simple_pbr("PROPS_mat_apple", (0.42, 0.06, 0.05), rough=0.24, coat=0.42),
        "pear": bkit.make_simple_pbr("PROPS_mat_pear", (0.38, 0.44, 0.11), rough=0.46, coat=0.12),
        "mail": make_tex_mat("PROPS_mat_mail", "mail_envelope.png", rough=0.84),
        "pillow_rust": make_fabric_mat("PROPS_mat_pillow_rust", (0.36, 0.11, 0.08), rough=0.86, scale=120.0, bump=0.18, sheen=0.65),
        "blanket": make_fabric_mat("PROPS_mat_blanket", (0.28, 0.18, 0.14), rough=0.92, scale=65.0, bump=0.32, sheen=0.55),
        "pwr_led": bkit.make_simple_pbr("PROPS_mat_pwr_led", (0.8, 0.08, 0.04), rough=0.25, emit=(1.0, 0.12, 0.04), emit_strength=4.5),
        "matboard": bkit.make_simple_pbr("PROPS_mat_matboard", (0.78, 0.74, 0.66), rough=0.86),
        "art_landscape": make_tex_mat("PROPS_mat_art_landscape", "framed_ink_landscape.png", rough=0.78),
        "art_botanical": make_tex_mat("PROPS_mat_art_botanical", "framed_botanical.png", rough=0.78),
        "frame_glass": bkit.make_simple_pbr("PROPS_mat_frame_glass", (0.96, 0.98, 0.98), rough=0.05, alpha=0.12, ior=1.50, transmission=0.92),
        "soil": bkit.make_simple_pbr("PROPS_mat_soil", (0.065, 0.045, 0.032), rough=0.95),
    }

    build_coffee_table_props(col, mats)
    build_entryway_props(col, mats)
    build_kitchen_dining_props(col, mats)
    build_living_details(col, mats)

    bkit.publish("PROPS", col)


if __name__ == "__main__":
    build()
