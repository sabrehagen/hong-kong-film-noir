"""Build module KITCHEN -> publish/KITCHEN.blend (collection 'KITCHEN').
Vintage lived-in apartment kitchenette + dining area for Night Apartment to Neon City POV.
Run:
    ./tools/blender/blender -b -Y --factory-startup --python work/KITCHEN/build.py
"""
import bpy
import os
import sys
import math
import glob
import subprocess
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import bkit

TEX_DIR = os.path.join(ROOT, "assets", "tex")


def ensure_textures():
    needed = [
        "kitchen_tile.png", "kitchen_tile_rough.png", "kitchen_tile_bump.png",
        "subway_tile.png", "subway_tile_rough.png", "subway_tile_bump.png",
        "butcher_block.png", "butcher_block_rough.png", "fridge_notes.png",
    ]
    if any(not os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed):
        script = os.path.join(ROOT, "work", "KITCHEN", "gen_textures.py")
        subprocess.run(["python3", script], check=True)


def make_tex_pbr(name, diff_file, rough_file=None, bump_file=None,
                 uv_scale=(1.0, 1.0), rough_val=0.45, rough_mul=1.0,
                 bump_strength=0.25, bump_dist=0.004, coat=0.0, coat_rough=0.08,
                 color_mult=(1.0, 1.0, 1.0)):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = bkit._load_img(os.path.join(TEX_DIR, diff_file), "sRGB")
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
    col_out = td.outputs["Color"]

    if color_mult != (1.0, 1.0, 1.0):
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs["Factor"].default_value = 1.0
        mix_c.inputs[7].default_value = (*color_mult, 1.0)
        nt.links.new(col_out, mix_c.inputs[6])
        col_out = mix_c.outputs[2]
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    if rough_file:
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bkit._load_img(os.path.join(TEX_DIR, rough_file), "Non-Color")
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        if rough_mul != 1.0:
            mr = nt.nodes.new("ShaderNodeMath")
            mr.operation = "MULTIPLY"
            mr.use_clamp = True
            mr.inputs[1].default_value = rough_mul
            nt.links.new(tr.outputs["Color"], mr.inputs[0])
            nt.links.new(mr.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = rough_val

    if bump_file:
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = bkit._load_img(os.path.join(TEX_DIR, bump_file), "Non-Color")
        nt.links.new(mp.outputs["Vector"], tb.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_strength
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    return mat


def make_painted_wood_mat(name, color, rough_lo=0.34, rough_hi=0.52, bump=0.06, coat=0.08):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 9.0
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    # Subtle paint wear/tonal variation
    rmp_c = nt.nodes.new("ShaderNodeMapRange")
    rmp_c.inputs["From Min"].default_value = 0.25
    rmp_c.inputs["From Max"].default_value = 0.75
    rmp_c.inputs["To Min"].default_value = 0.90
    rmp_c.inputs["To Max"].default_value = 1.05
    rmp_c.clamp = True
    nt.links.new(ns.outputs["Fac"], rmp_c.inputs["Value"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.blend_type = "MULTIPLY"
    mix_c.inputs["Factor"].default_value = 1.0
    mix_c.inputs[6].default_value = (*color, 1.0)
    nt.links.new(rmp_c.outputs["Result"], mix_c.inputs[7])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["From Min"].default_value = 0.2
    rmp_r.inputs["From Max"].default_value = 0.8
    rmp_r.inputs["To Min"].default_value = rough_lo
    rmp_r.inputs["To Max"].default_value = rough_hi
    rmp_r.clamp = True
    nt.links.new(ns.outputs["Fac"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.002
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    return mat


def append_ph_clean(model_id, prefix, col, location=(0, 0, 0), rotation=(0, 0, 0),
                    scale=(1, 1, 1), exclude_substrings=()):
    """Append Poly Haven model cleanly, baking any armature/bone parent transforms before stripping rigs."""
    d = os.path.join(bkit.ASSETS_PH, model_id)
    blends = sorted(glob.glob(os.path.join(d, "*.blend")))
    if not blends:
        raise FileNotFoundError(f"No .blend found in {d}")
    bp = blends[0]
    # Load all objects (except rig widgets wdg_*) so bone/parent transforms evaluate accurately first
    with bpy.data.libraries.load(bp, link=False) as (src, dst):
        dst.objects = [
            n for n in src.objects
            if not any(sub in n.lower() for sub in exclude_substrings)
        ]

    loaded = [o for o in dst.objects if o is not None]
    for o in loaded:
        col.objects.link(o)
    bpy.context.view_layer.update()

    # Capture evaluated world transform of every mesh in rest pose, then detach from armatures/empties
    mesh_objs = []
    non_meshes = []
    for o in loaded:
        if o.type == "MESH":
            mw = o.matrix_world.copy()
            for mod in list(o.modifiers):
                if mod.type == "ARMATURE":
                    o.modifiers.remove(mod)
            o.parent = None
            o.matrix_world = mw
            mesh_objs.append(o)
        else:
            non_meshes.append(o)

    # Remove armatures/stray empties after baking mesh world matrices
    for o in non_meshes:
        bpy.data.objects.remove(o, do_unlink=True)

    root = bpy.data.objects.new(f"{prefix}_{model_id}_root", None)
    root.location = location
    root.rotation_euler = rotation
    root.scale = scale
    col.objects.link(root)

    for o in mesh_objs:
        o.name = f"{prefix}_{model_id}_{o.name}"
        if o.data:
            o.data.name = f"{prefix}_{o.data.name}"
            for mt in o.data.materials:
                if mt and not mt.name.startswith(prefix + "_"):
                    mt.name = f"{prefix}_{mt.name}"
        o.parent = root
    return root, mesh_objs


def world_z_bounds(objs):
    bpy.context.view_layer.update()
    zs = []
    for o in objs:
        if o.type == "MESH":
            for c in o.bound_box:
                zs.append((o.matrix_world @ Vector(c)).z)
    return (min(zs), max(zs)) if zs else (0.0, 0.0)


def add_world_uv_box(name, col, x0, x1, y0, y1, z0, z1, mat, uv_div=1.0, bevel=0.0):
    """Box with world-space scaled UVs so tile & wood textures match real-world dimensions."""
    o = bkit.add_box(name, col, x0, x1, y0, y1, z0, z1, mat=mat, bevel=bevel)
    me = o.data
    uv = me.uv_layers.active.data
    mw = o.matrix_world
    for poly in me.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                uv[li].uv = (co.x / uv_div, co.y / uv_div)
            elif nx >= ny:
                uv[li].uv = (co.y / uv_div, co.z / uv_div)
            else:
                uv[li].uv = (co.x / uv_div, co.z / uv_div)
    return o


def add_shaker_door(name, col, axis, face_coord, u0, u1, z0, z1,
                    mat_door, mat_pull, pull_side="right", is_drawer=False):
    """Add a recessed-panel shaker cabinet door or drawer front with a recessed brass pull.
    axis == '-Y': door sits on y = face_coord facing -Y, spanning x in [u0, u1].
    axis == '-X': door sits on x = face_coord facing -X, spanning y in [u0, u1].
    """
    gap = 0.004
    u0 += gap
    u1 -= gap
    z0 += gap
    z1 -= gap
    thick = 0.018
    stile = 0.042 if not is_drawer else 0.026
    recess = 0.007

    def box_aligned(sfx, d0, d1, a0, a1, b0, b1, mat, bev=0.002):
        if axis == "-Y":
            return bkit.add_box(f"{name}_{sfx}", col, a0, a1, face_coord - d1, face_coord - d0, b0, b1, mat=mat, bevel=bev)
        else:
            return bkit.add_box(f"{name}_{sfx}", col, face_coord - d1, face_coord - d0, a0, a1, b0, b1, mat=mat, bevel=bev)

    # Recessed center panel
    box_aligned("panel", 0.0, thick - recess, u0 + stile * 0.7, u1 - stile * 0.7, z0 + stile * 0.7, z1 - stile * 0.7, mat_door, bev=0.001)
    # 4 shaker frame rails/stiles
    box_aligned("stL", 0.0, thick, u0, u0 + stile, z0, z1, mat_door, bev=0.002)
    box_aligned("stR", 0.0, thick, u1 - stile, u1, z0, z1, mat_door, bev=0.002)
    box_aligned("rlB", 0.0, thick, u0 + stile - 0.001, u1 - stile + 0.001, z0, z0 + stile, mat_door, bev=0.002)
    box_aligned("rlT", 0.0, thick, u0 + stile - 0.001, u1 - stile + 0.001, z1 - stile, z1, mat_door, bev=0.002)

    # Brass hardware (cup pull for drawers, vertical bar/knob for doors)
    if is_drawer:
        uc = 0.5 * (u0 + u1)
        zc = 0.5 * (z0 + z1)
        box_aligned("pull_base", thick, thick + 0.005, uc - 0.045, uc + 0.045, zc - 0.014, zc + 0.014, mat_pull, bev=0.002)
        box_aligned("pull_lip", thick + 0.005, thick + 0.018, uc - 0.036, uc + 0.036, zc - 0.002, zc + 0.013, mat_pull, bev=0.003)
    else:
        if pull_side == "right":
            up = u1 - 0.032
        elif pull_side == "left":
            up = u0 + 0.032
        else:
            up = 0.5 * (u0 + u1)
        zp = z1 - 0.085 if z0 < 1.0 else z0 + 0.085
        # Vintage recessed brass bar pull + 2 standoffs
        box_aligned("pull_bar", thick + 0.014, thick + 0.023, up - 0.005, up + 0.005, zp - 0.042, zp + 0.042, mat_pull, bev=0.002)
        box_aligned("pull_s1", thick, thick + 0.015, up - 0.005, up + 0.005, zp - 0.036, zp - 0.026, mat_pull, bev=0.001)
        box_aligned("pull_s2", thick, thick + 0.015, up - 0.005, up + 0.005, zp + 0.026, zp + 0.036, mat_pull, bev=0.001)


def add_sink_and_faucet(col, sx, sy, cz, mat_steel, mat_chrome, mat_dark):
    """Recessed stainless steel undermount/drop-in sink + curved gooseneck faucet."""
    sw, sd = 0.62, 0.42
    x0, x1 = sx - sw / 2, sx + sw / 2
    y0, y1 = sy - sd / 2, sy + sd / 2
    basin_z = cz - 0.18
    rim = 0.022

    # Rolled stainless outer rim resting on countertop
    bkit.add_box("KITCHEN_sink_rim_f", col, x0 - rim, x1 + rim, y0 - rim, y0 + 0.008, cz - 0.002, cz + 0.006, mat=mat_steel, bevel=0.002)
    bkit.add_box("KITCHEN_sink_rim_b", col, x0 - rim, x1 + rim, y1 - 0.008, y1 + rim, cz - 0.002, cz + 0.006, mat=mat_steel, bevel=0.002)
    bkit.add_box("KITCHEN_sink_rim_l", col, x0 - rim, x0 + 0.008, y0, y1, cz - 0.002, cz + 0.006, mat=mat_steel, bevel=0.002)
    bkit.add_box("KITCHEN_sink_rim_r", col, x1 - 0.008, x1 + rim, y0, y1, cz - 0.002, cz + 0.006, mat=mat_steel, bevel=0.002)

    # Basin inner walls + bottom
    t = 0.008
    bkit.add_box("KITCHEN_sink_wf", col, x0, x1, y0, y0 + t, basin_z, cz, mat=mat_steel)
    bkit.add_box("KITCHEN_sink_wb", col, x0, x1, y1 - t, y1, basin_z, cz, mat=mat_steel)
    bkit.add_box("KITCHEN_sink_wl", col, x0, x0 + t, y0, y1, basin_z, cz, mat=mat_steel)
    bkit.add_box("KITCHEN_sink_wr", col, x1 - t, x1, y0, y1, basin_z, cz, mat=mat_steel)
    bkit.add_box("KITCHEN_sink_bot", col, x0, x1, y0, y1, basin_z - t, basin_z, mat=mat_steel)

    # Drain strainer
    bkit.add_cylinder("KITCHEN_sink_drain_ring", col, (sx, sy + 0.02, basin_z + 0.002), 0.044, 0.004, mat=mat_chrome, verts=24)
    bkit.add_cylinder("KITCHEN_sink_drain_hole", col, (sx, sy + 0.02, basin_z + 0.003), 0.032, 0.004, mat=mat_dark, verts=20)

    # Curved gooseneck faucet behind sink (y1 + 0.05)
    fy = y1 + 0.048
    bkit.add_box("KITCHEN_faucet_plate", col, sx - 0.11, sx + 0.11, fy - 0.028, fy + 0.028, cz, cz + 0.012, mat=mat_chrome, bevel=0.003)
    bkit.add_cylinder("KITCHEN_faucet_stem", col, (sx, fy, cz + 0.04), 0.017, 0.075, mat=mat_chrome, verts=20)

    # Smooth curved gooseneck tube curving toward -Y (into sink basin)
    pts = [
        (sx, fy, cz + 0.06),
        (sx, fy, cz + 0.21),
        (sx, fy - 0.015, cz + 0.275),
        (sx, fy - 0.055, cz + 0.315),
        (sx, fy - 0.115, cz + 0.320),
        (sx, fy - 0.165, cz + 0.290),
        (sx, fy - 0.185, cz + 0.240),
        (sx, fy - 0.188, cz + 0.205),
    ]
    cu = bpy.data.curves.new("KITCHEN_faucet_neck_cu", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.0105
    cu.bevel_resolution = 5
    cu.resolution_u = 10
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_endpoint_u = True
    f_obj = bpy.data.objects.new("KITCHEN_faucet_neck", cu)
    f_obj.data.materials.append(mat_chrome)
    col.objects.link(f_obj)

    # Aerator nozzle tip + hot/cold lever handles
    bkit.add_cylinder("KITCHEN_faucet_tip", col, (sx, fy - 0.188, cz + 0.198), 0.013, 0.018, mat=mat_chrome, verts=18)
    for side, sgn in (("L", -1), ("R", 1)):
        hx = sx + sgn * 0.075
        bkit.add_cylinder(f"KITCHEN_faucet_knob_{side}", col, (hx, fy, cz + 0.032), 0.014, 0.044, mat=mat_chrome, verts=16)
        bkit.add_cylinder(
            f"KITCHEN_faucet_lever_{side}", col,
            (hx + sgn * 0.025, fy - 0.01, cz + 0.048), 0.0055, 0.055,
            mat=mat_chrome, rot=(0, math.radians(82 * sgn), math.radians(15 * sgn)), verts=12,
        )


def add_vintage_fridge(col, fx, fy, mat_body, mat_gasket, mat_chrome, mat_dark, mat_note):
    """Tall vintage matte off-white refrigerator facing -X at L.KITCHEN['fridge']."""
    w = 0.72   # along Y
    d = 0.68   # along X
    h = 1.84
    x1 = min(L.ROOM["x1"] - 0.02, fx + d / 2)
    x0 = x1 - d
    y0, y1 = fy - w / 2, fy + w / 2

    # Base toe-grille & feet
    bkit.add_box("KITCHEN_fridge_base", col, x0 + 0.04, x1 - 0.02, y0 + 0.03, y1 - 0.03, 0.0, 0.075, mat=mat_dark, bevel=0.004)
    for i in range(6):
        zz = 0.015 + i * 0.009
        bkit.add_box(f"KITCHEN_fridge_vent_{i}", col, x0 + 0.036, x0 + 0.044, y0 + 0.08, y1 - 0.08, zz, zz + 0.004, mat=mat_body)

    # Main insulated cabinet body
    body_x0 = x0 + 0.068
    bkit.add_box("KITCHEN_fridge_body", col, body_x0, x1, y0, y1, 0.075, h, mat=mat_body, bevel=0.022)

    # Rubber magnetic door gaskets
    bkit.add_box("KITCHEN_fridge_gasket_bot", col, body_x0 - 0.014, body_x0 + 0.002, y0 + 0.012, y1 - 0.012, 0.095, 1.305, mat=mat_gasket)
    bkit.add_box("KITCHEN_fridge_gasket_top", col, body_x0 - 0.014, body_x0 + 0.002, y0 + 0.012, y1 - 0.012, 1.325, h - 0.015, mat=mat_gasket)

    # Rounded vintage doors (lower main door + upper freezer door)
    door_x0 = x0
    door_x1 = body_x0 - 0.012
    bkit.add_box("KITCHEN_fridge_door_main", col, door_x0, door_x1, y0 + 0.004, y1 - 0.004, 0.09, 1.308, mat=mat_body, bevel=0.018)
    bkit.add_box("KITCHEN_fridge_door_frz", col, door_x0, door_x1, y0 + 0.004, y1 - 0.004, 1.326, h - 0.008, mat=mat_body, bevel=0.018)

    # Chrome vintage handles (hinged on +Y side, handles on -Y side)
    hy = y0 + 0.075
    for tag, z_lo, z_hi in (("main", 0.96, 1.24), ("frz", 1.38, 1.56)):
        bkit.add_box(f"KITCHEN_fridge_hdl_{tag}", col, door_x0 - 0.044, door_x0 - 0.026, hy - 0.012, hy + 0.012, z_lo, z_hi, mat=mat_chrome, bevel=0.006)
        bkit.add_box(f"KITCHEN_fridge_hup_{tag}", col, door_x0 - 0.032, door_x0 + 0.002, hy - 0.013, hy + 0.013, z_hi - 0.024, z_hi - 0.004, mat=mat_chrome, bevel=0.003)
        bkit.add_box(f"KITCHEN_fridge_hdn_{tag}", col, door_x0 - 0.032, door_x0 + 0.002, hy - 0.013, hy + 0.013, z_lo + 0.004, z_lo + 0.024, mat=mat_chrome, bevel=0.003)

    # Subtle blank chrome vintage emblem trim strip (no logos/text)
    bkit.add_box("KITCHEN_fridge_trim", col, door_x0 - 0.006, door_x0 + 0.001, fy - 0.09, fy + 0.09, 1.66, 1.682, mat=mat_chrome, bevel=0.002)

    # Pinned postcard & pastel memo notes + small vintage magnets on door front (-X face)
    nx = door_x0 - 0.0025
    # Postcard (UV-mapped box)
    pc = bkit.add_box("KITCHEN_fridge_postcard", col, nx - 0.0015, nx, fy - 0.04, fy + 0.085, 1.44, 1.565, mat=mat_note)
    pc.rotation_euler = (math.radians(4.5), 0, 0)
    me = pc.data
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = ((co.y / 0.125) + 0.5, (co.z / 0.125) + 0.5)

    mat_yellow = bkit.make_simple_pbr("KITCHEN_mat_note_yellow", (0.86, 0.78, 0.42), rough=0.82)
    mat_cream = bkit.make_simple_pbr("KITCHEN_mat_note_cream", (0.84, 0.80, 0.72), rough=0.84)
    n1 = bkit.add_box("KITCHEN_fridge_slip1", col, nx - 0.0015, nx, fy + 0.12, fy + 0.21, 1.12, 1.21, mat=mat_yellow)
    n1.rotation_euler = (math.radians(-6.0), 0, 0)
    n2 = bkit.add_box("KITCHEN_fridge_slip2", col, nx - 0.0015, nx, fy - 0.16, fy - 0.06, 1.02, 1.15, mat=mat_cream)
    n2.rotation_euler = (math.radians(3.0), 0, 0)

    mag_colors = [
        ("red", (0.68, 0.16, 0.14), fy + 0.02, 1.555),
        ("teal", (0.14, 0.44, 0.48), fy + 0.165, 1.20),
        ("ochre", (0.76, 0.54, 0.16), fy - 0.11, 1.14),
        ("navy", (0.16, 0.22, 0.36), fy + 0.19, 1.49),
    ]
    for cname, rgb, my, mz in mag_colors:
        mm = bkit.make_simple_pbr(f"KITCHEN_mat_mag_{cname}", rgb, rough=0.22, coat=0.4)
        bkit.add_cylinder(
            f"KITCHEN_fridge_mag_{cname}", col, (nx - 0.004, my, mz),
            0.011, 0.007, mat=mm, rot=(0, math.pi / 2, 0), verts=16,
        )


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection("KITCHEN")

    K = L.KITCHEN
    R = L.ROOM
    WK = L.WIN_KITCHEN
    D = L.DINING
    wt = L.WALL_T  # 0.22 -> front interior wall face y = -0.22
    y_wall = -wt
    x_wall = R["x1"]  # 4.40
    cz = K["counter_z"]  # 0.91
    c_depth = K["depth"]  # 0.62

    # --- MATERIALS ---
    mat_floor = make_tex_pbr(
        "KITCHEN_mat_floor_tile", "kitchen_tile.png",
        rough_file="kitchen_tile_rough.png", bump_file="kitchen_tile_bump.png",
        rough_mul=0.95, bump_strength=0.22, bump_dist=0.003, coat=0.22, coat_rough=0.14,
    )
    mat_subway = make_tex_pbr(
        "KITCHEN_mat_subway_tile", "subway_tile.png",
        rough_file="subway_tile_rough.png", bump_file="subway_tile_bump.png",
        rough_mul=0.82, bump_strength=0.28, bump_dist=0.003, coat=0.68, coat_rough=0.06,
    )
    mat_counter = make_tex_pbr(
        "KITCHEN_mat_counter", "butcher_block.png",
        rough_file="butcher_block_rough.png",
        rough_mul=0.88, coat=0.14, coat_rough=0.16,
    )
    mat_cab = make_painted_wood_mat("KITCHEN_mat_cabinet", (0.50, 0.49, 0.41), 0.34, 0.50, bump=0.05, coat=0.10)
    mat_cab_upper = make_painted_wood_mat("KITCHEN_mat_cabinet_upper", (0.54, 0.53, 0.45), 0.34, 0.48, bump=0.05, coat=0.10)
    mat_kick = bkit.make_simple_pbr("KITCHEN_mat_kick", (0.08, 0.075, 0.07), rough=0.68)
    mat_brass = bkit.make_simple_pbr("KITCHEN_mat_brass", (0.64, 0.48, 0.21), rough=0.30, metallic=0.88)
    mat_steel = bkit.make_simple_pbr("KITCHEN_mat_stainless", (0.58, 0.59, 0.61), rough=0.26, metallic=0.92)
    mat_chrome = bkit.make_simple_pbr("KITCHEN_mat_chrome", (0.80, 0.81, 0.83), rough=0.12, metallic=0.96)
    mat_dark = bkit.make_simple_pbr("KITCHEN_mat_dark_metal", (0.09, 0.09, 0.10), rough=0.52, metallic=0.65)
    mat_fridge = make_painted_wood_mat("KITCHEN_mat_fridge_body", (0.76, 0.74, 0.68), 0.22, 0.32, bump=0.015, coat=0.40)
    mat_gasket = bkit.make_simple_pbr("KITCHEN_mat_fridge_gasket", (0.14, 0.14, 0.14), rough=0.72)
    mat_note = make_tex_pbr("KITCHEN_mat_fridge_note", "fridge_notes.png", rough_val=0.78)
    mat_under_emit = bkit.make_simple_pbr(
        "KITCHEN_mat_under_cab_glow", (1.0, 0.84, 0.58), rough=0.3,
        emit=(1.0, 0.78, 0.46), emit_strength=7.5,
    )
    mat_bulb = bkit.make_simple_pbr(
        "KITCHEN_mat_pendant_bulb", (1.0, 0.88, 0.68), rough=0.15,
        emit=(1.0, 0.74, 0.40), emit_strength=22.0,
    )

    # --- 1. KITCHENETTE CHECKERBOARD FLOOR TILE INLAY (z = 0.0 .. 0.003) ---
    fx0, fx1 = 1.55, x_wall
    fy0, fy1 = -4.80, y_wall
    add_world_uv_box("KITCHEN_floor_tile", col, fx0, fx1, fy0, fy1, 0.0, 0.003, mat_floor, uv_div=1.18)
    # Brass transition strips along floor tile edges
    bkit.add_box("KITCHEN_floor_trim_L", col, fx0 - 0.018, fx0 + 0.006, fy0, fy1, 0.0, 0.0045, mat=mat_brass, bevel=0.001)
    bkit.add_box("KITCHEN_floor_trim_B", col, fx0 - 0.018, fx1, fy0 - 0.018, fy0 + 0.006, 0.0, 0.0045, mat=mat_brass, bevel=0.001)

    # --- 2. LOWER CABINETS & BUTCHER-BLOCK COUNTERTOP ---
    bx0, bx1 = K["back_run_x"]   # (1.75, 4.40)
    ry0, ry1 = K["right_run_y"]  # (-3.70, -0.22)
    y_front_back = y_wall - c_depth        # -0.84
    x_front_right = x_wall - c_depth       # 3.78
    c_thk = 0.036
    cab_top = cz - c_thk                   # 0.874
    kick_h = 0.09
    cab_setback = 0.022                    # countertop front overhang

    # Stove cutout slot along right run (centered y = -2.15, 0.62m wide)
    stove_y = -2.15
    stove_y0, stove_y1 = stove_y - 0.31, stove_y + 0.31  # -2.46 .. -1.84

    # Back run toe-kick & lower cabinet carcass
    bkit.add_box("KITCHEN_kick_back", col, bx0 + 0.01, bx1, y_front_back + 0.07, y_wall, 0.0, kick_h, mat=mat_kick)
    bkit.add_box("KITCHEN_cab_back_L", col, bx0, 2.50, y_front_back + cab_setback, y_wall, kick_h, cab_top, mat=mat_cab, bevel=0.003)
    # Sink cabinet hollow sides + back + bottom (so sink basin doesn't intersect solid box!)
    bkit.add_box("KITCHEN_cab_sink_bot", col, 2.50, 3.52, y_front_back + cab_setback, y_wall, kick_h, 0.68, mat=mat_cab)
    bkit.add_box("KITCHEN_cab_sink_front", col, 2.50, 3.52, y_front_back + cab_setback, y_front_back + cab_setback + 0.025, 0.68, cab_top, mat=mat_cab)
    bkit.add_box("KITCHEN_cab_back_R", col, 3.52, bx1, y_front_back + cab_setback, y_wall, kick_h, cab_top, mat=mat_cab, bevel=0.003)

    # Right run toe-kick & lower cabinet carcasses (north & south of stove)
    bkit.add_box("KITCHEN_kick_right_N", col, x_front_right + 0.07, x_wall, stove_y1, y_front_back + 0.06, 0.0, kick_h, mat=mat_kick)
    bkit.add_box("KITCHEN_cab_right_N", col, x_front_right + cab_setback, x_wall, stove_y1, y_front_back + cab_setback, kick_h, cab_top, mat=mat_cab, bevel=0.003)
    bkit.add_box("KITCHEN_kick_right_S", col, x_front_right + 0.07, x_wall, ry0 + 0.01, stove_y0, 0.0, kick_h, mat=mat_kick)
    bkit.add_box("KITCHEN_cab_right_S", col, x_front_right + cab_setback, x_wall, ry0, stove_y0, kick_h, cab_top, mat=mat_cab, bevel=0.003)

    # Back run shaker doors & drawers (facing -Y)
    fy_door = y_front_back + cab_setback
    # Left bay (1.75..2.46): top drawer + single door
    add_shaker_door("KITCHEN_dr_bL", col, "-Y", fy_door, bx0, 2.46, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_door_bL", col, "-Y", fy_door, bx0, 2.46, kick_h, 0.72, mat_cab, mat_brass, pull_side="right")
    # Sink bay (2.46..3.54): false drawer apron + double doors
    add_shaker_door("KITCHEN_apron_sink", col, "-Y", fy_door, 2.46, 3.54, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_door_sL", col, "-Y", fy_door, 2.46, 3.00, kick_h, 0.72, mat_cab, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_door_sR", col, "-Y", fy_door, 3.00, 3.54, kick_h, 0.72, mat_cab, mat_brass, pull_side="left")

    # Right run shaker doors & drawers (facing -X)
    fx_door = x_front_right + cab_setback
    # North of stove (-1.84 .. -0.84): 2 drawers + 2 doors
    ymid_N = 0.5 * (stove_y1 + y_front_back)
    add_shaker_door("KITCHEN_dr_rN1", col, "-X", fx_door, stove_y1, ymid_N, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_dr_rN2", col, "-X", fx_door, ymid_N, y_front_back, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_door_rN1", col, "-X", fx_door, stove_y1, ymid_N, kick_h, 0.72, mat_cab, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_door_rN2", col, "-X", fx_door, ymid_N, y_front_back, kick_h, 0.72, mat_cab, mat_brass, pull_side="left")
    # South of stove (-3.70 .. -2.46): 2 drawers + 2 doors
    ymid_S = 0.5 * (ry0 + stove_y0)
    add_shaker_door("KITCHEN_dr_rS1", col, "-X", fx_door, ry0, ymid_S, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_dr_rS2", col, "-X", fx_door, ymid_S, stove_y0, 0.72, cab_top, mat_cab, mat_brass, is_drawer=True)
    add_shaker_door("KITCHEN_door_rS1", col, "-X", fx_door, ry0, ymid_S, kick_h, 0.72, mat_cab, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_door_rS2", col, "-X", fx_door, ymid_S, stove_y0, kick_h, 0.72, mat_cab, mat_brass, pull_side="left")

    # Butcher-block countertops with real cutout for sink under WIN_KITCHEN (x=3.00, y=-0.53)
    sink_x, sink_y = WK["x"], y_wall - 0.31
    sink_x0, sink_x1 = sink_x - 0.31, sink_x + 0.31  # 2.69 .. 3.31
    sink_y0, sink_y1 = sink_y - 0.21, sink_y + 0.21  # -0.74 .. -0.32
    add_world_uv_box("KITCHEN_cnt_back_L", col, bx0 - 0.01, sink_x0, y_front_back, y_wall, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.004)
    add_world_uv_box("KITCHEN_cnt_back_R", col, sink_x1, bx1, y_front_back, y_wall, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.004)
    add_world_uv_box("KITCHEN_cnt_sink_F", col, sink_x0 - 0.002, sink_x1 + 0.002, y_front_back, sink_y0, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.003)
    add_world_uv_box("KITCHEN_cnt_sink_B", col, sink_x0 - 0.002, sink_x1 + 0.002, sink_y1, y_wall, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.003)

    add_world_uv_box("KITCHEN_cnt_right_N", col, x_front_right, x_wall, stove_y1, y_front_back + 0.002, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.004)
    add_world_uv_box("KITCHEN_cnt_right_S", col, x_front_right, x_wall, ry0 - 0.01, stove_y0, cab_top, cz, mat_counter, uv_div=0.95, bevel=0.004)

    # Sink & gooseneck faucet
    add_sink_and_faucet(col, sink_x, sink_y, cz, mat_steel, mat_chrome, mat_dark)

    # --- 3. GLOSSY SUBWAY TILE BACKSPLASH (strictly below WIN_KITCHEN sill z=1.05!) ---
    wk_x0 = WK["x"] - WK["w"] / 2  # 2.425
    wk_x1 = WK["x"] + WK["w"] / 2  # 3.575
    bs_t = 0.008
    # Back wall backsplash left of window, under window sill, and right of window
    add_world_uv_box("KITCHEN_bs_back_L", col, bx0, wk_x0, y_wall - bs_t, y_wall, cz, 1.50, mat_subway, uv_div=0.92)
    add_world_uv_box("KITCHEN_bs_back_W", col, wk_x0, wk_x1, y_wall - bs_t, y_wall, cz, WK["z0"] - 0.005, mat_subway, uv_div=0.92)
    add_world_uv_box("KITCHEN_bs_back_R", col, wk_x1, x_wall, y_wall - bs_t, y_wall, cz, 1.50, mat_subway, uv_div=0.92)
    # Right wall backsplash (continuous along right run, slightly higher behind stove up to range hood)
    add_world_uv_box("KITCHEN_bs_right_N", col, x_wall - bs_t, x_wall, stove_y1, y_wall, cz, 1.50, mat_subway, uv_div=0.92)
    add_world_uv_box("KITCHEN_bs_right_stove", col, x_wall - bs_t, x_wall, stove_y0, stove_y1, 0.85, 1.65, mat_subway, uv_div=0.92)
    add_world_uv_box("KITCHEN_bs_right_S", col, x_wall - bs_t, x_wall, ry0, stove_y0, cz, 1.50, mat_subway, uv_div=0.92)

    # --- 4. UPPER WALL CABINETS + RANGE HOOD + FLOATING SPICE SHELF ---
    up_d = 0.34
    up_z0, up_z1 = 1.48, 2.34
    crown_z1 = 2.39
    win_margin = 0.06  # clean clearance from WIN_KITCHEN frame (2.425..3.575)

    # Back wall upper cabinet LEFT of WIN_KITCHEN (1.75 .. 2.36)
    ux_l1 = wk_x0 - win_margin  # 2.365
    bkit.add_box("KITCHEN_up_back_L", col, bx0, ux_l1, y_wall - up_d, y_wall, up_z0, up_z1, mat=mat_cab_upper, bevel=0.003)
    bkit.add_box("KITCHEN_crown_back_L", col, bx0 - 0.015, ux_l1 + 0.015, y_wall - up_d - 0.02, y_wall, up_z1, crown_z1, mat=mat_cab_upper, bevel=0.004)
    add_shaker_door("KITCHEN_up_door_bL", col, "-Y", y_wall - up_d, bx0, ux_l1, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="right")
    bkit.add_box("KITCHEN_underglow_bL", col, bx0 + 0.06, ux_l1 - 0.06, y_wall - 0.14, y_wall - 0.09, up_z0 - 0.008, up_z0, mat=mat_under_emit)

    # Back wall upper cabinet RIGHT of WIN_KITCHEN (3.64 .. 4.40)
    ux_r0 = wk_x1 + win_margin  # 3.635
    bkit.add_box("KITCHEN_up_back_R", col, ux_r0, x_wall, y_wall - up_d, y_wall, up_z0, up_z1, mat=mat_cab_upper, bevel=0.003)
    bkit.add_box("KITCHEN_crown_back_R", col, ux_r0 - 0.015, x_wall, y_wall - up_d - 0.02, y_wall, up_z1, crown_z1, mat=mat_cab_upper, bevel=0.004)
    add_shaker_door("KITCHEN_up_door_bR", col, "-Y", y_wall - up_d, ux_r0, x_wall - up_d, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="left")

    # Right wall upper cabinets: north of stove, bridge over stove, south of stove
    ux_face = x_wall - up_d  # 4.06
    bkit.add_box("KITCHEN_up_right_N", col, ux_face, x_wall, stove_y1, y_wall - up_d, up_z0, up_z1, mat=mat_cab_upper, bevel=0.003)
    bkit.add_box("KITCHEN_up_right_stove", col, ux_face, x_wall, stove_y0, stove_y1, 1.80, up_z1, mat=mat_cab_upper, bevel=0.003)
    bkit.add_box("KITCHEN_up_right_S", col, ux_face, x_wall, ry0, stove_y0, up_z0, up_z1, mat=mat_cab_upper, bevel=0.003)
    bkit.add_box("KITCHEN_crown_right", col, ux_face - 0.02, x_wall, ry0 - 0.015, y_wall - up_d, up_z1, crown_z1, mat=mat_cab_upper, bevel=0.004)

    # Shaker doors along right upper cabinets (facing -X)
    uy_n_mid = 0.5 * (stove_y1 + (y_wall - up_d))
    add_shaker_door("KITCHEN_up_door_rN1", col, "-X", ux_face, stove_y1, uy_n_mid, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_up_door_rN2", col, "-X", ux_face, uy_n_mid, y_wall - up_d, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="left")
    add_shaker_door("KITCHEN_up_door_rSt1", col, "-X", ux_face, stove_y0, stove_y, 1.80, up_z1, mat_cab_upper, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_up_door_rSt2", col, "-X", ux_face, stove_y, stove_y1, 1.80, up_z1, mat_cab_upper, mat_brass, pull_side="left")
    uy_s_mid = 0.5 * (ry0 + stove_y0)
    add_shaker_door("KITCHEN_up_door_rS1", col, "-X", ux_face, ry0, uy_s_mid, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="right")
    add_shaker_door("KITCHEN_up_door_rS2", col, "-X", ux_face, uy_s_mid, stove_y0, up_z0, up_z1, mat_cab_upper, mat_brass, pull_side="left")

    # Slim vintage brushed-steel range hood above stove
    bkit.add_box("KITCHEN_hood_body", col, x_wall - 0.48, x_wall, stove_y0 + 0.01, stove_y1 - 0.01, 1.64, 1.795, mat=mat_steel, bevel=0.006)
    bkit.add_box("KITCHEN_hood_visor", col, x_wall - 0.52, x_wall - 0.46, stove_y0 + 0.01, stove_y1 - 0.01, 1.64, 1.71, mat=mat_steel, bevel=0.004)
    bkit.add_box("KITCHEN_hood_light", col, x_wall - 0.34, x_wall - 0.24, stove_y - 0.16, stove_y + 0.16, 1.634, 1.642, mat=mat_under_emit)

    # Under-cabinet warm diffuser strips (matching warm glow band in 01_apartment_night.png)
    bkit.add_box("KITCHEN_underglow_rN", col, x_wall - 0.16, x_wall - 0.11, stove_y1 + 0.08, y_wall - up_d - 0.06, up_z0 - 0.008, up_z0, mat=mat_under_emit)
    bkit.add_box("KITCHEN_underglow_rS", col, x_wall - 0.16, x_wall - 0.11, ry0 + 0.08, stove_y0 - 0.08, up_z0 - 0.008, up_z0, mat=mat_under_emit)

    # Warm butcher-block floating spice shelf along right backsplash south of stove
    add_world_uv_box("KITCHEN_spice_shelf", col, x_wall - 0.16, x_wall - bs_t, -3.55, -2.58, 1.23, 1.255, mat_counter, uv_div=0.8, bevel=0.002)
    for by in (-3.42, -2.72):
        bkit.add_box(f"KITCHEN_shelf_brk_{int(abs(by)*100)}", col, x_wall - 0.14, x_wall - bs_t, by - 0.01, by + 0.01, 1.18, 1.23, mat=mat_dark)

    # --- 5. ELECTRIC STOVE + ENAMEL POT ON BURNER ---
    # Strip rig widgets (wdg_*) and armature so only clean stove geometry is appended.
    stove_root, stove_objs = append_ph_clean(
        "electric_stove", "KITCHEN", col,
        location=(4.07, stove_y, 0.0),
        rotation=(0.0, 0.0, -math.pi / 2),  # front (-Y) rotated to face -X (into room)
        scale=(1.16, 1.0, 1.045),           # width 0.58m along Y, depth 0.64m, top ~0.898m
        exclude_substrings=("wdg_",),
    )
    stove_zmin, stove_zmax = world_z_bounds(stove_objs)
    # Snap stove solidly to floor z=0.0
    if abs(stove_zmin) > 1e-4:
        stove_root.location.z -= stove_zmin
        stove_zmax -= stove_zmin

    # Enamel pot resting solidly on front-right burner of stove
    pot_root, pot_objs = append_ph_clean(
        "pot_enamel_01", "KITCHEN", col,
        location=(3.94, stove_y + 0.12, stove_zmax),
        rotation=(0.0, 0.0, math.radians(24.0)),
        scale=(1.05, 1.05, 1.05),
    )
    pz0, _ = world_z_bounds(pot_objs)
    pot_root.location.z += (stove_zmax - pz0)

    # --- 6. VINTAGE ELECTRIC KETTLE ON COUNTER ---
    kettle_root, kettle_objs = append_ph_clean(
        "vintage_electric_kettle", "KITCHEN", col,
        location=(4.04, -1.26, cz),
        rotation=(0.0, 0.0, math.radians(-122.0)),
        scale=(0.88, 0.88, 0.88),
    )
    kz0, _ = world_z_bounds(kettle_objs)
    kettle_root.location.z += (cz - kz0)

    # --- 7. VINTAGE MATTE OFF-WHITE REFRIGERATOR ---
    add_vintage_fridge(col, K["fridge"][0], K["fridge"][1], mat_fridge, mat_gasket, mat_chrome, mat_dark, mat_note)

    # --- 8. DINING TABLE + 2 WOODEN CHAIRS AT L.DINING (slightly off-square, lived-in) ---
    # WoodenTable_01 native: 1.80 x 0.66 x 0.549 -> scaled (0.58, 1.15, 1.38) => 1.04 x 0.76 x 0.758m
    tbl_root, tbl_objs = append_ph_clean(
        "WoodenTable_01", "KITCHEN", col,
        location=(D["x"], D["y"], 0.0),
        rotation=(0.0, 0.0, math.radians(2.8)),
        scale=(0.58, 1.15, 1.38),
    )
    tz0, tz1 = world_z_bounds(tbl_objs)
    tbl_root.location.z -= tz0
    tz1 -= tz0
    print(f"KITCHEN dining table top z = {tz1:.4f}, stove top z = {stove_zmax:.4f}", flush=True)

    # WoodenChair_01 native is oversized (0.69 x 0.66 x 2.27, seat at z=1.02, backrest at +Y).
    # Scaled (0.66, 0.68, 0.42) => 0.45 x 0.45 x 0.95m, seat at z=0.43m, faces -Y locally!
    # Chair 1: west side of table, angled slightly askew facing +X (rot_z = +90 -> local -Y faces +X)
    c1_root, c1_objs = append_ph_clean(
        "WoodenChair_01", "KITCHEN", col,
        location=(D["x"] - 0.62, D["y"] - 0.08, 0.0),
        rotation=(0.0, 0.0, math.radians(78.0)),
        scale=(0.66, 0.68, 0.42),
    )
    c1z0, _ = world_z_bounds(c1_objs)
    c1_root.location.z -= c1z0

    # Chair 2: north side of table, slightly pulled back & askew facing -Y
    c2_root, c2_objs = append_ph_clean(
        "WoodenChair_01", "KITCHEN", col,
        location=(D["x"] + 0.14, D["y"] + 0.60, 0.0),
        rotation=(0.0, 0.0, math.radians(-14.0)),
        scale=(0.66, 0.68, 0.42),
    )
    c2z0, _ = world_z_bounds(c2_objs)
    c2_root.location.z -= c2z0

    # --- 9. HANGING INDUSTRIAL ENAMEL PENDANT LAMP OVER KITCHENETTE/DINING ---
    # Native Z: -1.34..+0.015 (ceiling mount at 0). Scale Z=0.40 puts shade bottom at 2.65 - 0.536 = 2.114m
    lamp_x, lamp_y = 2.95, -2.35
    lamp_root, lamp_objs = append_ph_clean(
        "hanging_industrial_lamp", "KITCHEN", col,
        location=(lamp_x, lamp_y, R["ceil"]),
        rotation=(0.0, 0.0, 0.0),
        scale=(0.72, 0.72, 0.40),
    )
    lz0, _ = world_z_bounds(lamp_objs)
    # Warm glowing bulb inside the enamel shade
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.034, location=(lamp_x, lamp_y, lz0 + 0.055))
    bulb = bpy.context.active_object
    bulb.name = "KITCHEN_pendant_bulb"
    bulb.data.name = "KITCHEN_pendant_bulb_mesh"
    bulb.data.materials.append(mat_bulb)
    bkit.link_obj(bulb, col)

    # Publish KITCHEN.blend atomically
    bkit.publish("KITCHEN", col)


if __name__ == "__main__":
    build()
