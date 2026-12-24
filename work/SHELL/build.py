"""Build publish/SHELL.blend (collection SHELL) for Night Apartment to Neon City POV.
Covers:
- Apartment interior walls (warm scuffed plaster with lower-wall wear), ceiling, dark worn hardwood plank floor
- Zero gaps or Z-fighting against exterior wall face y=0 (masonry stops at y=-0.004)
- Dark stained wood baseboards, window/door casings, rear hallway with closed paneled bedroom door
- Detailed 15-fin cast-iron radiator + brass steam valve & floor pipes under WIN_LIVING
- WIN_LIVING with twin double-hung sashes, rain-damp architectural glass, and angled Venetian blinds
- WIN_KITCHEN with double-hung sashes, muntins, and architectural glass
- Light switch plate & duplex electrical outlets
"""
import bpy, bmesh, os, sys, math
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, bkit

AREA = "SHELL"


def make_floor_mat():
    mat = bkit.load_ph_pbr(
        f"{AREA}_floor_wood",
        "old_wood_floor",
        uv_scale=(0.58, 0.58),
        color_mult=(0.56, 0.43, 0.32),
        rough_mul=0.68,
        rough_add=0.06,
        bump_strength=0.45,
        coat=0.14,
    )
    # Rotate UV mapping 90 deg so planks run along Y (toward front door)
    for n in mat.node_tree.nodes:
        if n.type == "MAPPING":
            n.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(90.0))
    return mat


def make_wall_plaster_mat(name, color_mult=(0.76, 0.69, 0.59), grime=True):
    mat = bkit.load_ph_pbr(
        name,
        "beige_wall_001",
        uv_scale=(0.45, 0.45),
        color_mult=color_mult,
        rough_mul=1.05,
        rough_add=0.10,
        bump_strength=0.35,
    )
    if not grime:
        return mat
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    # Add subtle world-space scuffing & grime near baseboards (z=0..0.65) and broad plaster mottling
    base_link = bsdf.inputs["Base Color"].links[0] if bsdf.inputs["Base Color"].links else None
    if base_link:
        orig_out = base_link.from_socket
        nt.links.remove(base_link)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

        # Broad mottling noise
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.6
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.62
        nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])

        # Lower-wall scuff gradient (strongest near z=0..0.55)
        rmp_z = nt.nodes.new("ShaderNodeMapRange")
        rmp_z.inputs["From Min"].default_value = 0.0
        rmp_z.inputs["From Max"].default_value = 0.68
        rmp_z.inputs["To Min"].default_value = 0.28
        rmp_z.inputs["To Max"].default_value = 0.0
        rmp_z.clamp = True
        nt.links.new(sep.outputs["Z"], rmp_z.inputs["Value"])

        # Combine mottling + lower-wall wear
        m_add = nt.nodes.new("ShaderNodeMath")
        m_add.operation = "MULTIPLY_ADD"
        m_add.inputs[1].default_value = 0.14
        m_add.use_clamp = True
        nt.links.new(ns.outputs["Fac"], m_add.inputs[0])
        nt.links.new(rmp_z.outputs["Result"], m_add.inputs[2])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[7].default_value = (0.58, 0.52, 0.44, 1.0)
        nt.links.new(m_add.outputs["Value"], mix.inputs["Factor"])
        nt.links.new(orig_out, mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def make_arch_glass_mat(name, damp=True, low_glare=False):
    """Fast Cycles architectural window glass: lets outdoor neon pass cleanly (zero dark shadows)
    while catching authentic rain-damp reflections.
    When low_glare=True (WIN_LIVING), lowers Fresnel IOR to 1.04 and blends 88% Transparent / 12% Glossy
    so exterior grazing angles in Shot 06 show ZERO distracting bright horizontal white glare!
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.96, 0.97, 0.98, 1.0) if low_glare else (0.94, 0.96, 0.98, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.88, 0.92, 0.96, 1.0) if low_glare else (0.92, 0.96, 1.0, 1.0)
    gloss.inputs["Roughness"].default_value = 0.10 if low_glare else (0.06 if damp else 0.04)

    if damp:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 18.0
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        rmp = nt.nodes.new("ShaderNodeMapRange")
        rmp.inputs["From Min"].default_value = 0.35
        rmp.inputs["From Max"].default_value = 0.72
        rmp.inputs["To Min"].default_value = 0.08 if low_glare else 0.03
        rmp.inputs["To Max"].default_value = 0.22 if low_glare else 0.16
        rmp.clamp = True
        nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])
        nt.links.new(rmp.outputs["Result"], gloss.inputs["Roughness"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.020 if low_glare else 0.035
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], gloss.inputs["Normal"])

    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.04 if low_glare else 1.48
    # Keep reflection factor subtle; for WIN_LIVING cap at <= 0.12 (88% Transparent / 12% Glossy)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.12 if low_glare else 0.38
    mul.use_clamp = True
    nt.links.new(fr.outputs["Fac"], mul.inputs[0])

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_vis.inputs[2])

    # Shadow rays pass straight through glass cleanly
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_radiator_mat():
    mat = bkit.load_ph_pbr(
        f"{AREA}_cast_iron_paint",
        "rusty_metal_02",
        uv_scale=(1.4, 1.4),
        color_mult=(0.48, 0.45, 0.40),
        rough_mul=0.85,
        rough_add=0.14,
        bump_strength=0.28,
    )
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.25
    return mat


def build_radiator(col, mat_iron, mat_brass, mat_dark):
    """Detailed 15-fin cast-iron steam radiator + brass valve & floor pipe beneath WIN_LIVING."""
    WL = L.WIN_LIVING
    cx = WL["x"]
    y_back = -L.WALL_T - 0.025  # -0.245 (2.5cm off interior wall)
    depth = 0.125
    cy = y_back - depth * 0.5   # -0.3075

    n_fins = 15
    span_x = 1.18
    x_start = cx - span_x * 0.5
    dx = span_x / (n_fins - 1)
    z_foot = 0.065
    z_top = 0.555

    bm = bmesh.new()

    def add_bm_box(x0, x1, y0, y1, z0, z1):
        mx, my, mz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co.x = v.co.x * sx + mx
            v.co.y = v.co.y * sy + my
            v.co.z = v.co.z * sz + mz

    def add_bm_cyl(center, radius, length, axis="Z", segs=12):
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius, radius2=radius, depth=length
        )
        for v in ret["verts"]:
            x, y, z = v.co.x, v.co.y, v.co.z
            if axis == "X":
                v.co = Vector((z + center[0], x + center[1], y + center[2]))
            elif axis == "Y":
                v.co = Vector((x + center[0], z + center[1], y + center[2]))
            else:
                v.co = Vector((x + center[0], y + center[1], z + center[2]))

    for i in range(n_fins):
        fx = x_start + i * dx
        fw = 0.020
        # 3 sculpted vertical columns per fin (front, middle, back)
        for ry in (-0.042, 0.0, 0.042):
            add_bm_cyl((fx, cy + ry, (z_foot + z_top) * 0.5), 0.015, z_top - z_foot - 0.03, axis="Z", segs=10)
        # Cast top & bottom header shoulders per fin
        add_bm_box(fx - fw, fx + fw, cy - 0.058, cy + 0.058, z_top - 0.042, z_top)
        add_bm_box(fx - fw, fx + fw, cy - 0.058, cy + 0.058, z_foot, z_foot + 0.042)
        # Thin connecting ribs between columns
        add_bm_box(fx - 0.008, fx + 0.008, cy - 0.044, cy + 0.044, z_foot + 0.04, z_top - 0.04)
        # End cast-iron legs resting squarely on z=0.0
        if i in (0, n_fins - 1):
            for ry in (-0.042, 0.042):
                add_bm_box(fx - 0.016, fx + 0.016, cy + ry - 0.016, cy + ry + 0.016, 0.0, z_foot + 0.01)
                add_bm_box(fx - 0.024, fx + 0.024, cy + ry - 0.022, cy + ry + 0.022, 0.0, 0.014)

    # Top & bottom horizontal cast tie-manifolds connecting all fins
    add_bm_cyl((cx, cy, z_top - 0.022), 0.021, span_x + 0.045, axis="X", segs=12)
    add_bm_cyl((cx, cy, z_foot + 0.022), 0.021, span_x + 0.045, axis="X", segs=12)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{AREA}_radiator_mesh")
    bm.to_mesh(me)
    bm.free()
    # Box UVs
    me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x, co.z) if ny >= nx else (co.y, co.z)
    me.materials.append(mat_iron)
    rad = bpy.data.objects.new(f"{AREA}_radiator", me)
    col.objects.link(rad)

    # Supply pipe, brass shutoff valve & spoked wheel on the right end
    vx = x_start + span_x + 0.075
    bkit.add_cylinder(f"{AREA}_rad_pipe_h", col, (vx - 0.035, cy, z_foot + 0.022), 0.015, 0.08, mat_iron, rot=(0, math.pi / 2, 0), verts=12)
    bkit.add_cylinder(f"{AREA}_rad_pipe_v", col, (vx, cy, (z_foot + 0.022) * 0.5), 0.014, z_foot + 0.022, mat_iron, verts=12)
    bkit.add_cylinder(f"{AREA}_rad_flange", col, (vx, cy, 0.006), 0.034, 0.012, mat_brass, verts=16)
    bkit.add_cylinder(f"{AREA}_rad_valve_body", col, (vx, cy, z_foot + 0.028), 0.022, 0.050, mat_brass, verts=12)
    bkit.add_cylinder(f"{AREA}_rad_valve_stem", col, (vx, cy, z_foot + 0.072), 0.007, 0.055, mat_brass, verts=10)
    # Valve wheel rim (torus-like cylinder ring)
    bkit.add_cylinder(f"{AREA}_rad_valve_wheel", col, (vx, cy, z_foot + 0.102), 0.036, 0.010, mat_dark, verts=16)
    bkit.add_cylinder(f"{AREA}_rad_valve_hub", col, (vx, cy, z_foot + 0.105), 0.010, 0.014, mat_brass, verts=12)

    # Left-side brass air vent bullet
    ax = x_start - 0.035
    bkit.add_cylinder(f"{AREA}_rad_airvent_stem", col, (ax + 0.012, cy, 0.36), 0.007, 0.032, mat_brass, rot=(0, math.pi / 2, 0), verts=10)
    bkit.add_cylinder(f"{AREA}_rad_airvent_body", col, (ax - 0.005, cy, 0.388), 0.014, 0.068, mat_brass, verts=12)


def build_window(col, name_prefix, W, mat_trim, mat_sash, mat_glass, add_blinds=False, mat_blind=None, mat_cord=None, muntins=False):
    x0, x1 = W["x"] - W["w"] * 0.5, W["x"] + W["w"] * 0.5
    z0, z1 = W["z0"], W["z1"]
    wt = L.WALL_T

    # Interior wood casing around window (y = -wt - 0.02 .. -wt)
    cw = 0.078
    # Top, left, right casings
    bkit.add_box(f"{name_prefix}_case_top", col, x0 - cw, x1 + cw, -wt - 0.020, -wt, z1, z1 + cw, mat_trim, bevel=0.003)
    bkit.add_box(f"{name_prefix}_case_l", col, x0 - cw, x0, -wt - 0.018, -wt, z0, z1, mat_trim, bevel=0.002)
    bkit.add_box(f"{name_prefix}_case_r", col, x1, x1 + cw, -wt - 0.018, -wt, z0, z1, mat_trim, bevel=0.002)
    # Protruding wood sill + apron molding
    bkit.add_box(f"{name_prefix}_sill", col, x0 - cw - 0.025, x1 + cw + 0.025, -wt - 0.052, -0.012, z0 - 0.032, z0 + 0.005, mat_trim, bevel=0.004)
    bkit.add_box(f"{name_prefix}_apron", col, x0 - cw + 0.01, x1 + cw - 0.01, -wt - 0.020, -wt, z0 - 0.078, z0 - 0.032, mat_trim, bevel=0.002)

    # Outer sash frame recessed in wall reveal (y = -0.14 .. -0.04)
    fy0, fy1 = -0.145, -0.040
    ft = 0.042
    bkit.add_box(f"{name_prefix}_frame_b", col, x0, x1, fy0, fy1, z0, z0 + ft, mat_sash, bevel=0.002)
    bkit.add_box(f"{name_prefix}_frame_t", col, x0, x1, fy0, fy1, z1 - ft, z1, mat_sash, bevel=0.002)
    bkit.add_box(f"{name_prefix}_frame_l", col, x0, x0 + ft, fy0, fy1, z0 + ft, z1 - ft, mat_sash, bevel=0.002)
    bkit.add_box(f"{name_prefix}_frame_r", col, x1 - ft, x1, fy0, fy1, z0 + ft, z1 - ft, mat_sash, bevel=0.002)

    zmid = z0 + (z1 - z0) * 0.48
    # Horizontal meeting rail (double-hung sash)
    bkit.add_box(f"{name_prefix}_meet_rail", col, x0 + ft, x1 - ft, fy0 + 0.015, fy1 - 0.015, zmid - 0.018, zmid + 0.018, mat_sash, bevel=0.002)

    if W["w"] > 1.3:
        # Center vertical mullion dividing into twin columns (matches 01_apartment_night.png)
        mx = W["x"]
        bkit.add_box(f"{name_prefix}_mullion", col, mx - 0.026, mx + 0.026, fy0, fy1, z0 + ft, z1 - ft, mat_sash, bevel=0.002)

    if muntins:
        # Kitchen upper-sash muntin grid (matches 06_looking_back_apartment.png)
        mx = W["x"]
        bkit.add_box(f"{name_prefix}_muntin_v", col, mx - 0.010, mx + 0.010, fy0 + 0.025, fy1 - 0.025, zmid + 0.018, z1 - ft, mat_sash)
        z_up = (zmid + z1 - ft) * 0.5
        bkit.add_box(f"{name_prefix}_muntin_h", col, x0 + ft, x1 - ft, fy0 + 0.025, fy1 - 0.025, z_up - 0.009, z_up + 0.009, mat_sash)

    # Rain-damp architectural glass pane (single thin sheet at y = -0.092)
    bkit.add_box(f"{name_prefix}_glass", col, x0 + ft * 0.8, x1 - ft * 0.8, -0.094, -0.090, z0 + ft * 0.8, z1 - ft * 0.8, mat_glass)

    if add_blinds:
        # Two side-by-side Venetian blind units split at center mullion, partially raised so they cover
        # only the upper ~58% of WIN_LIVING (leaving lower ~42% completely unobstructed clear glass so warm
        # cozy domestic interior & floor lamp glow vividly out in Shot 06 while blinds still frame top in f0030!)
        by = -0.182
        mx = W["x"]
        halves = [(x0 + 0.018, mx - 0.018), (mx + 0.018, x1 - 0.018)]
        bm = bmesh.new()
        bm_cord = bmesh.new()
        tilt = math.radians(22.0)  # tilted open (~22 deg) so warm tungsten glow passes generously between upper slats!
        ct, st = math.cos(tilt), math.sin(tilt)
        slat_d = 0.024
        slat_t = 0.0022
        z_head0 = z1 - 0.042
        # Raise bottom rail to 42% up the window height (blinds cover upper ~58%, lower ~42% 100% unobstructed!)
        z_bot = z0 + 0.42 * (z1 - z0)  # 0.65 + 0.617 = 1.267m
        n_stack = 6
        stack_h = n_stack * 0.0055
        n_slats = 19
        z_slat_start = z_bot + 0.014 + stack_h
        dz = (z_head0 - 0.020 - z_slat_start) / (n_slats - 1)

        def add_tilted_slat(sx0, sx1, sz, depth=slat_d, thick=slat_t, tilted=True):
            ret = bmesh.ops.create_cube(bm, size=1.0)
            cx_s = (sx0 + sx1) * 0.5
            w_s = sx1 - sx0
            for v in ret["verts"]:
                lx = v.co.x * w_s
                ly = v.co.y * depth
                lz = v.co.z * thick
                if tilted:
                    ry = ly * ct - lz * st
                    rz = ly * st + lz * ct
                else:
                    ry, rz = ly, lz
                v.co = Vector((cx_s + lx, by + ry, sz + rz))

        for h_idx, (hx0, hx1) in enumerate(halves):
            # Headrail & weighted bottom rail
            add_tilted_slat(hx0, hx1, z1 - 0.022, depth=0.036, thick=0.034, tilted=False)
            add_tilted_slat(hx0, hx1, z_bot, depth=0.026, thick=0.012, tilted=False)
            # Neatly bunched lower slats resting atop the raised bottom rail (authentic pulled-up Venetian blind!)
            for k in range(n_stack):
                add_tilted_slat(hx0, hx1, z_bot + 0.010 + k * 0.0055, depth=slat_d, thick=slat_t, tilted=False)
            # Upper suspended open-tilted slats covering the top ~58% of the window
            for i in range(n_slats):
                sz = z_slat_start + i * dz
                add_tilted_slat(hx0, hx1, sz, tilted=True)
            # Vertical ladder cords (2 per half, stopping cleanly at raised z_bot)
            hw = hx1 - hx0
            for frac in (0.18, 0.82):
                cx_c = hx0 + hw * frac
                for dy_c in (-0.011, 0.011):
                    ret = bmesh.ops.create_cube(bm_cord, size=1.0)
                    for v in ret["verts"]:
                        v.co = Vector((
                            cx_c + v.co.x * 0.0022,
                            by + dy_c + v.co.y * 0.0018,
                            (z_bot + z_head0) * 0.5 + v.co.z * (z_head0 - z_bot),
                        ))
        # Pull cord & wood tassel dangling cleanly along right edge
        px_c = x1 - 0.045
        ret = bmesh.ops.create_cube(bm_cord, size=1.0)
        for v in ret["verts"]:
            v.co = Vector((px_c + v.co.x * 0.0025, by - 0.018 + v.co.y * 0.0025, 1.56 + v.co.z * 1.04))

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me_b = bpy.data.meshes.new(f"{name_prefix}_blinds_mesh")
        bm.to_mesh(me_b)
        bm.free()
        me_b.materials.append(mat_blind)
        col.objects.link(bpy.data.objects.new(f"{name_prefix}_blinds", me_b))

        bmesh.ops.recalc_face_normals(bm_cord, faces=bm_cord.faces)
        me_c = bpy.data.meshes.new(f"{name_prefix}_blind_cords_mesh")
        bm_cord.to_mesh(me_c)
        bm_cord.free()
        me_c.materials.append(mat_cord)
        col.objects.link(bpy.data.objects.new(f"{name_prefix}_blind_cords", me_c))

        # Tassel
        bkit.add_cylinder(f"{name_prefix}_blind_tassel", col, (px_c, by - 0.018, 1.02), 0.007, 0.028, mat_blind, verts=10)


def build_hallway_bedroom_door(col, mat_trim, mat_door, mat_brass):
    H = L.HALL
    R = L.ROOM
    y_end = R["y0"] - H["depth"]
    cx = (H["x0"] + H["x1"]) * 0.5
    dw, dh = 0.82, 2.02
    x0, x1 = cx - dw * 0.5, cx + dw * 0.5
    # Casing
    bkit.add_box(f"{AREA}_hall_door_case_l", col, x0 - 0.07, x0, y_end, y_end + 0.03, 0.0, dh + 0.07, mat_trim)
    bkit.add_box(f"{AREA}_hall_door_case_r", col, x1, x1 + 0.07, y_end, y_end + 0.03, 0.0, dh + 0.07, mat_trim)
    bkit.add_box(f"{AREA}_hall_door_case_t", col, x0 - 0.07, x1 + 0.07, y_end, y_end + 0.03, dh, dh + 0.07, mat_trim)
    # Slab + raised panel frames
    bkit.add_box(f"{AREA}_hall_door_slab", col, x0, x1, y_end - 0.02, y_end + 0.025, 0.0, dh, mat_door)
    for pz0, pz1 in [(0.18, 0.84), (1.02, 1.84)]:
        for px0, px1 in [(x0 + 0.10, cx - 0.04), (cx + 0.04, x1 - 0.10)]:
            bkit.add_box(f"{AREA}_hall_door_p_{int(pz0*100)}_{int(px0*100)}", col, px0, px1, y_end + 0.022, y_end + 0.036, pz0, pz1, mat_door, bevel=0.004)
    # Brass knob
    bkit.add_cylinder(f"{AREA}_hall_door_knob", col, (x1 - 0.09, y_end + 0.055, 0.96), 0.025, 0.035, mat_brass, rot=(math.pi / 2, 0, 0), verts=14)


def build_electrical(col, mat_plate, mat_metal):
    wt = L.WALL_T
    R = L.ROOM
    # 2-gang light switch plate right between WIN_LIVING and DOOR (matches 01 & 02)
    sx, sz = -0.68, 1.24
    bkit.add_box(f"{AREA}_switch_plate", col, sx - 0.055, sx + 0.055, -wt - 0.008, -wt, sz - 0.058, sz + 0.058, mat_plate, bevel=0.002)
    for dx in (-0.022, 0.022):
        bkit.add_box(f"{AREA}_switch_slot_{dx:.2f}", col, sx + dx - 0.005, sx + dx + 0.005, -wt - 0.011, -wt - 0.007, sz - 0.014, sz + 0.014, mat_metal)
        bkit.add_box(f"{AREA}_switch_tog_{dx:.2f}", col, sx + dx - 0.004, sx + dx + 0.004, -wt - 0.022, -wt - 0.008, sz - 0.004, sz + 0.009, mat_plate, bevel=0.001)

    # Duplex outlets along baseboards (z=0.28)
    outlets = [
        ("out_l1", R["x0"], -1.35, "X+"),
        ("out_l2", R["x0"], -4.35, "X+"),
        ("out_f1", -3.22, -wt, "Y-"),
        ("out_r1", R["x1"], -4.85, "X-"),
    ]
    for nm, ox, oy, side in outlets:
        oz = 0.28
        if side == "X+":
            bkit.add_box(f"{AREA}_{nm}", col, ox, ox + 0.008, oy - 0.036, oy + 0.036, oz - 0.058, oz + 0.058, mat_plate, bevel=0.002)
            for dz in (-0.020, 0.020):
                bkit.add_box(f"{AREA}_{nm}_s{dz:.2f}", col, ox + 0.007, ox + 0.010, oy - 0.014, oy + 0.014, oz + dz - 0.012, oz + dz + 0.012, mat_metal)
        elif side == "X-":
            bkit.add_box(f"{AREA}_{nm}", col, ox - 0.008, ox, oy - 0.036, oy + 0.036, oz - 0.058, oz + 0.058, mat_plate, bevel=0.002)
        else:
            bkit.add_box(f"{AREA}_{nm}", col, ox - 0.036, ox + 0.036, oy - 0.008, oy, oz - 0.058, oz + 0.058, mat_plate, bevel=0.002)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(AREA)

    mat_floor = make_floor_mat()
    mat_wall = make_wall_plaster_mat(f"{AREA}_wall_plaster", color_mult=(0.74, 0.67, 0.57), grime=True)
    mat_ceil = make_wall_plaster_mat(f"{AREA}_ceil_plaster", color_mult=(0.66, 0.62, 0.56), grime=False)
    mat_trim = bkit.load_ph_pbr(f"{AREA}_wood_trim", "dark_wooden_planks", uv_scale=(1.2, 1.2), color_mult=(0.24, 0.17, 0.12), rough_mul=0.62, rough_add=0.08, bump_strength=0.25, coat=0.08)
    mat_sash = bkit.make_simple_pbr(f"{AREA}_sash_dark", (0.045, 0.048, 0.042), rough=0.42, coat=0.08)
    mat_glass_living = make_arch_glass_mat(f"{AREA}_win_glass_living", damp=True, low_glare=True)
    mat_glass_kitchen = make_arch_glass_mat(f"{AREA}_win_glass_kitchen", damp=False)
    mat_blind = bkit.make_simple_pbr(f"{AREA}_venetian_slat", (0.115, 0.080, 0.052), rough=0.30, metallic=0.14, coat=0.14)
    mat_cord = bkit.make_simple_pbr(f"{AREA}_blind_cord", (0.14, 0.11, 0.08), rough=0.85)
    mat_iron = make_radiator_mat()
    mat_brass = bkit.make_simple_pbr(f"{AREA}_aged_brass", (0.52, 0.37, 0.14), rough=0.36, metallic=0.88)
    mat_dark = bkit.make_simple_pbr(f"{AREA}_dark_metal", (0.05, 0.05, 0.05), rough=0.48, metallic=0.6)
    mat_plate = bkit.make_simple_pbr(f"{AREA}_switch_plate", (0.64, 0.58, 0.48), rough=0.42)
    mat_hall_door = bkit.load_ph_pbr(f"{AREA}_hall_door_wood", "dark_wooden_planks", uv_scale=(0.8, 0.8), color_mult=(0.46, 0.34, 0.24), rough_mul=0.68, rough_add=0.06, bump_strength=0.28)

    R, D, WL, WK, H = L.ROOM, L.DOOR, L.WIN_LIVING, L.WIN_KITCHEN, L.HALL
    wt = L.WALL_T
    y_ext = -0.004  # Strictly behind y=0.0 so zero Z-fighting against FACADE!

    # 1. Worn hardwood plank floor (room + doorway reveal + rear hallway)
    bkit.add_box(f"{AREA}_floor_main", col, R["x0"] - 0.05, R["x1"] + 0.05, R["y0"] - 0.05, -wt + 0.02, -0.06, 0.0, mat_floor)
    bkit.add_box(f"{AREA}_floor_door_reveal", col, -D["w"] * 0.5 - 0.02, D["w"] * 0.5 + 0.02, -wt, y_ext, -0.06, 0.0, mat_floor)
    bkit.add_box(f"{AREA}_floor_hall", col, H["x0"] - 0.05, H["x1"] + 0.05, R["y0"] - H["depth"] - 0.05, R["y0"], -0.06, 0.0, mat_floor)

    # 2. Ceiling (main room + hallway — hall ceiling flush with opening height so no false transom gap)
    bkit.add_box(f"{AREA}_ceil_main", col, R["x0"] - 0.14, R["x1"] + 0.14, R["y0"] - 0.14, y_ext, R["ceil"], R["ceil"] + 0.12, mat_ceil)
    hall_ceil = H["h"]
    bkit.add_box(f"{AREA}_ceil_hall", col, H["x0"] - 0.14, H["x1"] + 0.14, R["y0"] - H["depth"] - 0.14, R["y0"], hall_ceil, hall_ceil + 0.12, mat_ceil)

    # 3. Side & Rear Walls
    bkit.add_box(f"{AREA}_wall_left", col, R["x0"] - 0.14, R["x0"], R["y0"] - 0.14, y_ext, 0.0, R["ceil"], mat_wall)
    bkit.add_box(f"{AREA}_wall_right", col, R["x1"], R["x1"] + 0.14, R["y0"] - 0.14, y_ext, 0.0, R["ceil"], mat_wall)
    # Rear wall with hallway opening
    bkit.add_box(f"{AREA}_wall_rear_l", col, R["x0"], H["x0"], R["y0"] - 0.14, R["y0"], 0.0, R["ceil"], mat_wall)
    bkit.add_box(f"{AREA}_wall_rear_r", col, H["x1"], R["x1"], R["y0"] - 0.14, R["y0"], 0.0, R["ceil"], mat_wall)
    bkit.add_box(f"{AREA}_wall_rear_head", col, H["x0"], H["x1"], R["y0"] - 0.14, R["y0"], H["h"], R["ceil"], mat_wall)

    # Rear hallway walls
    y_he = R["y0"] - H["depth"]
    bkit.add_box(f"{AREA}_hall_left", col, H["x0"] - 0.12, H["x0"], y_he - 0.12, R["y0"], 0.0, hall_ceil, mat_wall)
    bkit.add_box(f"{AREA}_hall_right", col, H["x1"], H["x1"] + 0.12, y_he - 0.12, R["y0"], 0.0, hall_ceil, mat_wall)
    bkit.add_box(f"{AREA}_hall_end", col, H["x0"] - 0.12, H["x1"] + 0.12, y_he - 0.12, y_he, 0.0, hall_ceil, mat_wall)

    # Hallway doorway casing (non-overlapping corners)
    hcw = 0.07
    bkit.add_box(f"{AREA}_hall_case_l", col, H["x0"] - hcw, H["x0"], R["y0"], R["y0"] + 0.018, 0.0, H["h"], mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_hall_case_r", col, H["x1"], H["x1"] + hcw, R["y0"], R["y0"] + 0.018, 0.0, H["h"], mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_hall_case_t", col, H["x0"] - hcw, H["x1"] + hcw, R["y0"], R["y0"] + 0.020, H["h"], H["h"] + hcw, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_hall_jamb_l", col, H["x0"], H["x0"] + 0.018, R["y0"] - 0.14, R["y0"], 0.0, H["h"] - 0.018, mat_trim)
    bkit.add_box(f"{AREA}_hall_jamb_r", col, H["x1"] - 0.018, H["x1"], R["y0"] - 0.14, R["y0"], 0.0, H["h"] - 0.018, mat_trim)
    bkit.add_box(f"{AREA}_hall_jamb_t", col, H["x0"], H["x1"], R["y0"] - 0.14, R["y0"], H["h"] - 0.018, H["h"], mat_trim)

    build_hallway_bedroom_door(col, mat_trim, mat_hall_door, mat_brass)

    # 4. Front exterior wall (y = -wt .. y_ext) with exact cutouts for WIN_LIVING, DOOR, WIN_KITCHEN
    xs = [
        R["x0"],
        WL["x"] - WL["w"] * 0.5, WL["x"] + WL["w"] * 0.5,
        -D["w"] * 0.5, D["w"] * 0.5,
        WK["x"] - WK["w"] * 0.5, WK["x"] + WK["w"] * 0.5,
        R["x1"],
    ]
    for i in (0, 2, 4, 6):
        bkit.add_box(f"{AREA}_front_pier_{i}", col, xs[i], xs[i + 1], -wt, y_ext, 0.0, R["ceil"], mat_wall)
    for nm, q, a in (("win_living", WL, 1), ("win_kitchen", WK, 5)):
        bkit.add_box(f"{AREA}_front_sill_{nm}", col, xs[a], xs[a + 1], -wt, y_ext, 0.0, q["z0"], mat_wall)
        bkit.add_box(f"{AREA}_front_head_{nm}", col, xs[a], xs[a + 1], -wt, y_ext, q["z1"], R["ceil"], mat_wall)
    bkit.add_box(f"{AREA}_front_door_head", col, xs[3], xs[4], -wt, y_ext, D["h"], R["ceil"], mat_wall)

    # 5. Dark stained wood baseboards (h=0.115m, t=0.018m) cleanly stopping at openings
    bh, bt = 0.115, 0.018
    bkit.add_box(f"{AREA}_base_left", col, R["x0"], R["x0"] + bt, R["y0"], -wt, 0.0, bh, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_right", col, R["x1"] - bt, R["x1"], R["y0"], -wt, 0.0, bh, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_front_l", col, R["x0"], -D["w"] * 0.5 - 0.08, -wt - bt, -wt, 0.0, bh, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_front_r", col, D["w"] * 0.5 + 0.08, R["x1"], -wt - bt, -wt, 0.0, bh, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_rear_l", col, R["x0"], H["x0"] - hcw, R["y0"], R["y0"] + bt, 0.0, bh, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_rear_r", col, H["x1"] + hcw, R["x1"], R["y0"], R["y0"] + bt, 0.0, bh, mat_trim, bevel=0.002)
    # Hallway baseboards
    bkit.add_box(f"{AREA}_base_hall_l", col, H["x0"], H["x0"] + 0.014, y_he, R["y0"] - 0.14, 0.0, 0.095, mat_trim, bevel=0.002)
    bkit.add_box(f"{AREA}_base_hall_r", col, H["x1"] - 0.014, H["x1"], y_he, R["y0"] - 0.14, 0.0, 0.095, mat_trim, bevel=0.002)

    # Subtle ceiling crown molding strips around room perimeter
    ch, ct = 0.048, 0.022
    bkit.add_box(f"{AREA}_crown_l", col, R["x0"], R["x0"] + ct, R["y0"], -wt, R["ceil"] - ch, R["ceil"], mat_ceil)
    bkit.add_box(f"{AREA}_crown_r", col, R["x1"] - ct, R["x1"], R["y0"], -wt, R["ceil"] - ch, R["ceil"], mat_ceil)
    bkit.add_box(f"{AREA}_crown_f", col, R["x0"], R["x1"], -wt - ct, -wt, R["ceil"] - ch, R["ceil"], mat_ceil)
    bkit.add_box(f"{AREA}_crown_b", col, R["x0"], R["x1"], R["y0"], R["y0"] + ct, R["ceil"] - ch, R["ceil"], mat_ceil)

    # 6. Living Room Window + Venetian Blinds & Kitchen Window
    build_window(col, f"{AREA}_win_living", WL, mat_trim, mat_sash, mat_glass_living, add_blinds=True, mat_blind=mat_blind, mat_cord=mat_cord, muntins=False)
    build_window(col, f"{AREA}_win_kitchen", WK, mat_trim, mat_sash, mat_glass_kitchen, add_blinds=False, muntins=True)

    # 7. Multi-fin cast-iron radiator under WIN_LIVING
    build_radiator(col, mat_iron, mat_brass, mat_dark)

    # 8. Electrical switches & outlets
    build_electrical(col, mat_plate, mat_dark)

    bkit.publish(AREA, col)


if __name__ == "__main__":
    build()
