"""STREET_PROPS — moving HK traffic, street furniture and lit food carts.
Animated vendors, patrons and culinary steam are linked separately from LIFE.
"""
import bpy
import bmesh
import os
import sys
import math
import random
import subprocess
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground
import bkit

AREA = "STREET_PROPS"
TEX_DIR = os.path.join(ROOT, "assets", "tex")


def hex_lin(hex_str):
    """Convert sRGB hex color '#RRGGBB' to linear RGB tuple for Blender shaders."""
    h = hex_str.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals)


def ensure_textures():
    needed = [
        "hk_taxi_door.png", "hk_taxi_roof.png", "hk_taxi_fare.png", "hk_taxi_5seats.png",
        "hk_taxi_forhire.png", "hk_taxi_badge_toyota.png", "hk_taxi_badge_crown.png",
        "hk_taxi_badge_yxs10.png", "hk_plate_yellow.png", "hk_plate_yellow_ld.png",
        "hk_plate_yellow_2.png", "hk_plate_yellow_3.png", "hk_plate_yellow_bus.png",
        "hk_plate_yellow_minibus.png", "hk_plate_yellow_scooter.png", "hk_plate_white.png",
        "hk_hawker_menu.png", "hk_hawker_chestnut.png", "hk_tarp_stripe.png",
        "hk_foam_box_label.png", "hk_foam_box_shrimp.png", "hk_foam_box_lobster.png",
        "hk_foam_box_garoupa.png", "hk_minibus_route.png", "hk_minibus_stencil.png",
        "hk_bus_led.png", "hk_bus_windows.png", "hk_bin_sticker.png",
        "hk_street_sign.png", "hk_bus_stop.png", "hk_newsstand.png", "hk_taxi_spray.png",
    ]
    if not all(os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_textures.py")
        subprocess.run(["python3", script], check=True)


_BOX_MESH_CACHE = {}
_CYL_MESH_CACHE = {}
_DECAL_MESH_CACHE = {}
_WHEEL_MESH_CACHE = {}
_TAXI_TEMPLATE_CACHE = {}

_OBJ_Z_SENSITIVE_MATS = (
    f"{AREA}_taxi_red",
    f"{AREA}_taxi_silver",
    f"{AREA}_bumper_wet_grime",
    f"{AREA}_bus_gold",
    f"{AREA}_bus_red",
    f"{AREA}_bus_cream",
    f"{AREA}_hk_guardrail_yb",
    f"{AREA}_hk_bin_orange",
    f"{AREA}_foam_box_base",
)


def _clear_prop_caches():
    _BOX_MESH_CACHE.clear()
    _CYL_MESH_CACHE.clear()
    _DECAL_MESH_CACHE.clear()
    _WHEEL_MESH_CACHE.clear()
    _TAXI_TEMPLATE_CACHE.clear()


def set_smooth(obj):
    if obj.type != "MESH" or not obj.data:
        return
    me = obj.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()


def add_uv_box(me, scale=1.0):
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        nx, ny, nz = abs(poly.normal.x), abs(poly.normal.y), abs(poly.normal.z)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if nz >= nx and nz >= ny:
                uv[li].uv = (co.x * scale, co.y * scale)
            elif nx >= ny:
                uv[li].uv = (co.y * scale, co.z * scale)
            else:
                uv[li].uv = (co.x * scale, co.z * scale)


def fast_box(name, col, x0, x1, y0, y1, z0, z1, mat=None, bevel=0.0):
    """Pure bmesh box builder with geometry-keyed mesh caching (O(1), zero bpy.ops overhead)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    mname = mat.name if mat else None
    z_sens = mname in _OBJ_Z_SENSITIVE_MATS
    z_bake = cz if z_sens else 0.0
    key = (round(sx, 4), round(sy, 4), round(sz, 4), round(bevel, 4), round(z_bake, 4), mname)
    me = _BOX_MESH_CACHE.get(key)
    if me is not None:
        try:
            _ = me.name
        except ReferenceError:
            me = None
            _BOX_MESH_CACHE.pop(key, None)
    if me is None:
        bm = bmesh.new()
        m = Matrix.Translation((0.0, 0.0, z_bake)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        if bevel > 0.0:
            bw = min(bevel, 0.35 * min(sx, sy, sz))
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=2, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_me")
        bm.to_mesh(me); bm.free()
        add_uv_box(me)
        if mat:
            me.materials.append(mat)
        _BOX_MESH_CACHE[key] = me
    o = bpy.data.objects.new(name, me)
    o.location = (cx, cy, 0.0 if z_sens else cz)
    col.objects.link(o)
    return o


def fast_cyl(name, col, loc, radius, depth, mat=None, rot=(0, 0, 0), verts=16, bevel=0.0):
    """Pure bmesh cylinder builder with geometry-keyed mesh caching (O(1), zero bpy.ops overhead)."""
    mname = mat.name if mat else None
    key = (round(float(radius), 4), round(float(depth), 4), int(verts), round(float(bevel), 4), mname)
    me = _CYL_MESH_CACHE.get(key)
    if me is not None:
        try:
            _ = me.name
        except ReferenceError:
            me = None
            _CYL_MESH_CACHE.pop(key, None)
    if me is None:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=radius, radius2=radius, depth=depth)
        if bevel > 0.0:
            cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
            bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, radius * 0.35, depth * 0.35), segments=2, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_me")
        bm.to_mesh(me); bm.free()
        add_uv_box(me)
        if mat:
            me.materials.append(mat)
        _CYL_MESH_CACHE[key] = me
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    col.objects.link(o)
    return o


def make_decal_plane(name, col, w, h, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Creates a clean right-reading quad in XZ whose front normal points -Y before rot (mesh-cached).
    When looking toward +Y (at the -Y face): -X is left (u=0), +X is right (u=1), -Z bottom (v=0), +Z top (v=1).
    Orientations via rot_z:
      facing -Y: rot_z = 0
      facing +X: rot_z = +pi/2
      facing +Y: rot_z = pi
      facing -X: rot_z = -pi/2
    """
    mname = mat.name if mat else None
    key = (round(float(w), 4), round(float(h), 4), mname)
    me = _DECAL_MESH_CACHE.get(key)
    if me is not None:
        try:
            _ = me.name
        except ReferenceError:
            me = None
            _DECAL_MESH_CACHE.pop(key, None)
    if me is None:
        me = bpy.data.meshes.new(name + "_me")
        hw, hh = w * 0.5, h * 0.5
        verts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        me.from_pydata(verts, [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="UVMap")
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        for i, u in enumerate(uvs):
            me.uv_layers.active.data[i].uv = u
        if mat:
            me.materials.append(mat)
        _DECAL_MESH_CACHE[key] = me
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    col.objects.link(o)
    return o


def _merge_objs_to_multimat_mesh(objs, mesh_name, rel_inv=None):
    """Evaluates modifiers & curves and merges a list of objects into ONE multi-material mesh
    in local space (transformed by rel_inv @ o.matrix_world), preserving UVs & smooth flags."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bm_out = bmesh.new()
    uv_dst = bm_out.loops.layers.uv.new("UVMap")
    mat_list = []
    mat_idx_map = {}

    for o in objs:
        if o.type not in ("MESH", "CURVE") or o.data is None:
            continue
        o_eval = o.evaluated_get(deps)
        me_eval = o_eval.to_mesh()
        if me_eval is None or len(me_eval.polygons) == 0:
            if me_eval is not None:
                o_eval.to_mesh_clear()
            continue
        # Map source material slots using ORIGINAL bpy.data.materials (NEVER evaluated depsgraph copies!)
        slot_map = []
        for ms in o.material_slots:
            m = ms.material
            if m is None:
                slot_map.append(0)
                continue
            m_orig = bpy.data.materials.get(m.name) or m.original
            if m_orig.name not in mat_idx_map:
                mat_idx_map[m_orig.name] = len(mat_list)
                mat_list.append(m_orig)
            slot_map.append(mat_idx_map[m_orig.name])
        if not slot_map:
            slot_map = [0]

        bm_src = bmesh.new()
        bm_src.from_mesh(me_eval)
        o_eval.to_mesh_clear()

        xf = (rel_inv @ o.matrix_world) if rel_inv is not None else o.matrix_world.copy()
        bmesh.ops.transform(bm_src, matrix=xf, verts=bm_src.verts)
        if xf.determinant() < 0:
            bmesh.ops.reverse_faces(bm_src, faces=bm_src.faces)
        uv_src = bm_src.loops.layers.uv.active
        vmap = {}
        for v in bm_src.verts:
            vmap[v.index] = bm_out.verts.new(v.co)
        bm_out.verts.ensure_lookup_table()
        for f in bm_src.faces:
            try:
                nf = bm_out.faces.new([vmap[v.index] for v in f.verts])
                nf.smooth = f.smooth
                mi = f.material_index if f.material_index < len(slot_map) else 0
                nf.material_index = slot_map[mi]
                if uv_src is not None:
                    for lp_s, lp_d in zip(f.loops, nf.loops):
                        lp_d[uv_dst].uv = lp_s[uv_src].uv
            except ValueError:
                pass
        bm_src.free()

    me_out = bpy.data.meshes.new(mesh_name)
    bm_out.to_mesh(me_out)
    bm_out.free()
    for m in mat_list:
        me_out.materials.append(m)
    return me_out


def _convert_static_curves_to_meshes(col, exclude_fn=None):
    """Converts static CURVE objects into MESH objects so bkit.batch_static_meshes can merge them."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    anim_roots = {
        o for o in col.all_objects
        if o.animation_data and (o.animation_data.action or o.animation_data.drivers)
    }

    def has_anim_anc(obj):
        cur = obj
        while cur is not None:
            if cur in anim_roots:
                return True
            cur = cur.parent
        return False

    converted = 0
    for o in list(col.all_objects):
        if o.type != "CURVE" or o.data is None:
            continue
        if has_anim_anc(o):
            continue
        if exclude_fn and exclude_fn(o):
            continue
        o_eval = o.evaluated_get(deps)
        me_tmp = o_eval.to_mesh()
        if me_tmp is None or len(me_tmp.polygons) == 0:
            if me_tmp is not None:
                o_eval.to_mesh_clear()
            continue
        me = me_tmp.copy()
        me.name = o.name + "_cme"
        o_eval.to_mesh_clear()
        # Ensure original bpy.data.materials (NEVER evaluated depsgraph copies!) are assigned
        me.materials.clear()
        for ms in o.material_slots:
            if ms.material is not None:
                me.materials.append(bpy.data.materials.get(ms.material.name) or ms.material.original)
        if not me.uv_layers:
            add_uv_box(me)
        mo = bpy.data.objects.new(o.name + "_cm", me)
        mo.matrix_world = o.matrix_world.copy()
        mo.visible_camera = o.visible_camera
        mo.visible_diffuse = o.visible_diffuse
        mo.visible_glossy = o.visible_glossy
        mo.visible_transmission = o.visible_transmission
        mo.visible_shadow = o.visible_shadow
        col.objects.link(mo)
        old_cu = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if old_cu and old_cu.users == 0:
            bpy.data.curves.remove(old_cu)
        converted += 1
    return converted


# ==============================================================================
# MATERIALS
# ==============================================================================
def build_materials():
    mats = {}

    def make_wet_car_paint(key, base_lin, metallic=0.18, rough=0.22, coat=0.90, coat_rough=0.09, drop_scale=78.0):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*base_lin, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        # Dense multi-scale raindrop beading on wet clearcoat + slight micro-roughness variation
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = drop_scale
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        rmp = nt.nodes.new("ShaderNodeMapRange")
        rmp.inputs["From Min"].default_value = 0.0
        rmp.inputs["From Max"].default_value = 0.28
        rmp.inputs["To Min"].default_value = 1.0
        rmp.inputs["To Max"].default_value = 0.0
        rmp.clamp = True
        nt.links.new(vor.outputs["Distance"], rmp.inputs["Value"])

        vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor2.inputs["Scale"].default_value = drop_scale * 2.2
        nt.links.new(tc.outputs["Object"], vor2.inputs["Vector"])
        rmp2 = nt.nodes.new("ShaderNodeMapRange")
        rmp2.inputs["From Min"].default_value = 0.0
        rmp2.inputs["From Max"].default_value = 0.25
        rmp2.inputs["To Min"].default_value = 0.72
        rmp2.inputs["To Max"].default_value = 0.0
        rmp2.clamp = True
        nt.links.new(vor2.outputs["Distance"], rmp2.inputs["Value"])

        max_d = nt.nodes.new("ShaderNodeMath")
        max_d.operation = "MAXIMUM"
        max_d.use_clamp = True
        nt.links.new(rmp.outputs["Result"], max_d.inputs[0])
        nt.links.new(rmp2.outputs["Result"], max_d.inputs[1])

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.48
        bmp.inputs["Distance"].default_value = 0.0026
        nt.links.new(max_d.outputs["Value"], bmp.inputs["Height"])
        if "Coat Normal" in bsdf.inputs:
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Coat Normal"])
        else:
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    # Helper: dense sparkling hemispherical raindrop micro-beads (multi-scale 56 + 108 + 142/m) for automotive paint & roof!
    def _add_raindrop_beads(nt, tc, scale1=108.0, scale2=142.0, strength_coat=1.0, dist_coat=0.0052):
        # Slight domain warp so droplets aren't rigid mathematical cells
        ns_w = nt.nodes.new("ShaderNodeTexNoise")
        ns_w.inputs["Scale"].default_value = 38.0
        ns_w.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], ns_w.inputs["Vector"])
        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "VECTOR"
        mix_w.inputs["Factor"].default_value = 0.0060
        nt.links.new(tc.outputs["Object"], mix_w.inputs[4])
        nt.links.new(ns_w.outputs["Color"], mix_w.inputs[5])

        # Hero glistening 6-9mm droplets readable unmistakably at full 1920x1080 resolution!
        vor0 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor0.inputs["Scale"].default_value = 56.0
        nt.links.new(mix_w.outputs[1], vor0.inputs["Vector"])
        rmp0 = nt.nodes.new("ShaderNodeMapRange")
        rmp0.inputs["From Min"].default_value = 0.0
        rmp0.inputs["From Max"].default_value = 0.22
        rmp0.inputs["To Min"].default_value = 1.0
        rmp0.inputs["To Max"].default_value = 0.0
        rmp0.clamp = True
        nt.links.new(vor0.outputs["Distance"], rmp0.inputs["Value"])
        dom0 = nt.nodes.new("ShaderNodeMath"); dom0.operation = "POWER"; dom0.use_clamp = True
        dom0.inputs[1].default_value = 0.42
        nt.links.new(rmp0.outputs["Result"], dom0.inputs[0])

        vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor1.inputs["Scale"].default_value = scale1
        nt.links.new(mix_w.outputs[1], vor1.inputs["Vector"])
        rmp1 = nt.nodes.new("ShaderNodeMapRange")
        rmp1.inputs["From Min"].default_value = 0.0
        rmp1.inputs["From Max"].default_value = 0.26
        rmp1.inputs["To Min"].default_value = 0.96
        rmp1.inputs["To Max"].default_value = 0.0
        rmp1.clamp = True
        nt.links.new(vor1.outputs["Distance"], rmp1.inputs["Value"])
        # Hemispherical dome curvature (x^0.45 gives steep glittering droplet rim!)
        dom1 = nt.nodes.new("ShaderNodeMath"); dom1.operation = "POWER"; dom1.use_clamp = True
        dom1.inputs[1].default_value = 0.44
        nt.links.new(rmp1.outputs["Result"], dom1.inputs[0])

        vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor2.inputs["Scale"].default_value = scale2
        nt.links.new(mix_w.outputs[1], vor2.inputs["Vector"])
        rmp2 = nt.nodes.new("ShaderNodeMapRange")
        rmp2.inputs["From Min"].default_value = 0.0
        rmp2.inputs["From Max"].default_value = 0.23
        rmp2.inputs["To Min"].default_value = 0.84
        rmp2.inputs["To Max"].default_value = 0.0
        rmp2.clamp = True
        nt.links.new(vor2.outputs["Distance"], rmp2.inputs["Value"])
        dom2 = nt.nodes.new("ShaderNodeMath"); dom2.operation = "POWER"; dom2.use_clamp = True
        dom2.inputs[1].default_value = 0.46
        nt.links.new(rmp2.outputs["Result"], dom2.inputs[0])

        max_01 = nt.nodes.new("ShaderNodeMath")
        max_01.operation = "MAXIMUM"
        max_01.use_clamp = True
        nt.links.new(dom0.outputs["Value"], max_01.inputs[0])
        nt.links.new(dom1.outputs["Value"], max_01.inputs[1])

        max_dr = nt.nodes.new("ShaderNodeMath")
        max_dr.operation = "MAXIMUM"
        max_dr.use_clamp = True
        nt.links.new(max_01.outputs["Value"], max_dr.inputs[0])
        nt.links.new(dom2.outputs["Value"], max_dr.inputs[1])

        bmp_c = nt.nodes.new("ShaderNodeBump")
        bmp_c.inputs["Strength"].default_value = strength_coat
        bmp_c.inputs["Distance"].default_value = dist_coat
        nt.links.new(max_dr.outputs["Value"], bmp_c.inputs["Height"])
        return max_dr.outputs["Value"], bmp_c.outputs["Normal"]

    # Authentic glossy wet Kowloon Crown Comfort cherry-crimson paint WITH realistic lower-body wet road-spray mud & grime
    # (Z < 0.56m along rocker panels, wheel arches, lower door sills & rear bumper) + sparkling multi-scale raindrop beading!
    m_tred = bpy.data.materials.new(f"{AREA}_taxi_red")
    nt = m_tred.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.24
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Primary Z-gradient road-spray mud & grime band (Z < 0.56m along lower rockers, wheel arches & lower doors!)
    rmp_z = nt.nodes.new("ShaderNodeMapRange")
    rmp_z.inputs["From Min"].default_value = 0.24
    rmp_z.inputs["From Max"].default_value = 0.56
    rmp_z.inputs["To Min"].default_value = 1.0
    rmp_z.inputs["To Max"].default_value = 0.0
    rmp_z.clamp = True
    nt.links.new(sep.outputs["Z"], rmp_z.inputs["Value"])

    # Extra muddy splash height boost around front/rear wheel arches & rear fascia (Z up to 0.68m at arches/rear!)
    rmp_z_hi = nt.nodes.new("ShaderNodeMapRange")
    rmp_z_hi.inputs["From Min"].default_value = 0.26
    rmp_z_hi.inputs["From Max"].default_value = 0.68
    rmp_z_hi.inputs["To Min"].default_value = 0.92
    rmp_z_hi.inputs["To Max"].default_value = 0.0
    rmp_z_hi.clamp = True
    nt.links.new(sep.outputs["Z"], rmp_z_hi.inputs["Value"])

    abs_x = nt.nodes.new("ShaderNodeMath"); abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])
    rmp_arch = nt.nodes.new("ShaderNodeMapRange")
    rmp_arch.inputs["From Min"].default_value = 0.95
    rmp_arch.inputs["From Max"].default_value = 1.55
    rmp_arch.inputs["To Min"].default_value = 0.0
    rmp_arch.inputs["To Max"].default_value = 1.0
    rmp_arch.clamp = True
    nt.links.new(abs_x.outputs["Value"], rmp_arch.inputs["Value"])
    mul_arch = nt.nodes.new("ShaderNodeMath"); mul_arch.operation = "MULTIPLY"; mul_arch.use_clamp = True
    nt.links.new(rmp_z_hi.outputs["Result"], mul_arch.inputs[0])
    nt.links.new(rmp_arch.outputs["Result"], mul_arch.inputs[1])

    z_grime = nt.nodes.new("ShaderNodeMath"); z_grime.operation = "MAXIMUM"; z_grime.use_clamp = True
    nt.links.new(rmp_z.outputs["Result"], z_grime.inputs[0])
    nt.links.new(mul_arch.outputs["Value"], z_grime.inputs[1])

    # Multi-scale wet mud splatter breakup (broad road-spray film + fine gritty droplets)
    ns_sp = nt.nodes.new("ShaderNodeTexNoise")
    ns_sp.inputs["Scale"].default_value = 14.0
    ns_sp.inputs["Detail"].default_value = 12.0
    ns_sp.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], ns_sp.inputs["Vector"])

    vor_sp = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_sp.inputs["Scale"].default_value = 46.0
    nt.links.new(tc.outputs["Object"], vor_sp.inputs["Vector"])
    rmp_vsp = nt.nodes.new("ShaderNodeMapRange")
    rmp_vsp.inputs["From Min"].default_value = 0.0
    rmp_vsp.inputs["From Max"].default_value = 0.36
    rmp_vsp.inputs["To Min"].default_value = 0.98
    rmp_vsp.inputs["To Max"].default_value = 0.24
    rmp_vsp.clamp = True
    nt.links.new(vor_sp.outputs["Distance"], rmp_vsp.inputs["Value"])

    rmp_sp = nt.nodes.new("ShaderNodeMapRange")
    rmp_sp.inputs["From Min"].default_value = 0.20
    rmp_sp.inputs["From Max"].default_value = 0.64
    rmp_sp.inputs["To Min"].default_value = 0.42
    rmp_sp.inputs["To Max"].default_value = 1.0
    rmp_sp.clamp = True
    nt.links.new(ns_sp.outputs["Fac"], rmp_sp.inputs["Value"])

    max_sp = nt.nodes.new("ShaderNodeMath"); max_sp.operation = "MAXIMUM"; max_sp.use_clamp = True
    nt.links.new(rmp_sp.outputs["Result"], max_sp.inputs[0])
    nt.links.new(rmp_vsp.outputs["Result"], max_sp.inputs[1])

    mul_gr = nt.nodes.new("ShaderNodeMath"); mul_gr.operation = "MULTIPLY"; mul_gr.use_clamp = True
    nt.links.new(z_grime.outputs["Value"], mul_gr.inputs[0])
    nt.links.new(max_sp.outputs["Value"], mul_gr.inputs[1])

    # Blend matte-wet dark road grime (Value 0.04-0.08) over glossy wet clearcoat cherry-crimson paint!
    mix_col = nt.nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.33, 0.013, 0.011, 1.0)  # deep wet HK Crown Comfort cherry-crimson
    mix_col.inputs[7].default_value = (0.042, 0.035, 0.025, 1.0)  # richer matte-wet road-spray mud/grime along lower sills!
    nt.links.new(mul_gr.outputs["Value"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    rmp_rr = nt.nodes.new("ShaderNodeMapRange")
    rmp_rr.inputs["From Min"].default_value = 0.0
    rmp_rr.inputs["From Max"].default_value = 0.80
    rmp_rr.inputs["To Min"].default_value = 0.11
    rmp_rr.inputs["To Max"].default_value = 0.68  # matte-wet grime Roughness 0.50-0.70!
    rmp_rr.clamp = True
    nt.links.new(mul_gr.outputs["Value"], rmp_rr.inputs["Value"])
    nt.links.new(rmp_rr.outputs["Result"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        rmp_cw = nt.nodes.new("ShaderNodeMapRange")
        rmp_cw.inputs["From Min"].default_value = 0.0
        rmp_cw.inputs["From Max"].default_value = 0.86
        rmp_cw.inputs["To Min"].default_value = 1.0
        rmp_cw.inputs["To Max"].default_value = 0.14  # road mud dulls clearcoat along lower rockers!
        rmp_cw.clamp = True
        nt.links.new(mul_gr.outputs["Value"], rmp_cw.inputs["Value"])
        nt.links.new(rmp_cw.outputs["Result"], bsdf.inputs["Coat Weight"])

        rmp_cr = nt.nodes.new("ShaderNodeMapRange")
        rmp_cr.inputs["From Min"].default_value = 0.0
        rmp_cr.inputs["From Max"].default_value = 0.85
        rmp_cr.inputs["To Min"].default_value = 0.028
        rmp_cr.inputs["To Max"].default_value = 0.26
        rmp_cr.clamp = True
        nt.links.new(mul_gr.outputs["Value"], rmp_cr.inputs["Value"])
        nt.links.new(rmp_cr.outputs["Result"], bsdf.inputs["Coat Roughness"])

    drop_val, coat_nrm = _add_raindrop_beads(nt, tc, scale1=108.0, scale2=142.0, strength_coat=1.0, dist_coat=0.0052)
    # Combine raindrop bump with subtle lower-body mud grit bump on base normal
    mul_grit = nt.nodes.new("ShaderNodeMath"); mul_grit.operation = "MULTIPLY"; mul_grit.use_clamp = True
    nt.links.new(mul_gr.outputs["Value"], mul_grit.inputs[0])
    nt.links.new(ns_sp.outputs["Fac"], mul_grit.inputs[1])
    bmp_grit = nt.nodes.new("ShaderNodeBump")
    bmp_grit.inputs["Strength"].default_value = 0.34
    bmp_grit.inputs["Distance"].default_value = 0.0028
    nt.links.new(mul_grit.outputs["Value"], bmp_grit.inputs["Height"])
    bmp_base = nt.nodes.new("ShaderNodeBump")
    bmp_base.inputs["Strength"].default_value = 0.42
    bmp_base.inputs["Distance"].default_value = 0.0028
    nt.links.new(drop_val, bmp_base.inputs["Height"])
    nt.links.new(bmp_grit.outputs["Normal"], bmp_base.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(coat_nrm, bsdf.inputs["Coat Normal"])
        nt.links.new(bmp_base.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(coat_nrm, bsdf.inputs["Normal"])
    mats["taxi_red"] = m_tred

    # Weathered wet muddy black wrap-around bumper shader (matte-wet road-spray mud Value 0.04-0.08 along lower valance!)
    m_bgrm = bpy.data.materials.new(f"{AREA}_bumper_wet_grime")
    nt_b = m_bgrm.node_tree
    bs_b = nt_b.nodes["Principled BSDF"]
    tc_b = nt_b.nodes.new("ShaderNodeTexCoord")
    sep_b = nt_b.nodes.new("ShaderNodeSeparateXYZ")
    nt_b.links.new(tc_b.outputs["Object"], sep_b.inputs["Vector"])
    ns_b = nt_b.nodes.new("ShaderNodeTexNoise")
    ns_b.inputs["Scale"].default_value = 18.0
    ns_b.inputs["Detail"].default_value = 10.0
    ns_b.inputs["Roughness"].default_value = 0.76
    nt_b.links.new(tc_b.outputs["Object"], ns_b.inputs["Vector"])
    rmp_bz = nt_b.nodes.new("ShaderNodeMapRange")
    rmp_bz.inputs["From Min"].default_value = 0.27
    rmp_bz.inputs["From Max"].default_value = 0.44
    rmp_bz.inputs["To Min"].default_value = 0.92
    rmp_bz.inputs["To Max"].default_value = 0.24
    rmp_bz.clamp = True
    nt_b.links.new(sep_b.outputs["Z"], rmp_bz.inputs["Value"])
    mul_bg = nt_b.nodes.new("ShaderNodeMath")
    mul_bg.operation = "MULTIPLY"
    mul_bg.use_clamp = True
    nt_b.links.new(rmp_bz.outputs["Result"], mul_bg.inputs[0])
    nt_b.links.new(ns_b.outputs["Fac"], mul_bg.inputs[1])
    mix_bc = nt_b.nodes.new("ShaderNodeMix")
    mix_bc.data_type = "RGBA"
    mix_bc.inputs[6].default_value = (0.016, 0.018, 0.020, 1.0)
    mix_bc.inputs[7].default_value = (0.052, 0.042, 0.028, 1.0)  # realistic matte-wet road-spray mud
    nt_b.links.new(mul_bg.outputs["Value"], mix_bc.inputs["Factor"])
    nt_b.links.new(mix_bc.outputs[2], bs_b.inputs["Base Color"])
    rmp_brg = nt_b.nodes.new("ShaderNodeMapRange")
    rmp_brg.inputs["To Min"].default_value = 0.36
    rmp_brg.inputs["To Max"].default_value = 0.70
    rmp_brg.clamp = True
    nt_b.links.new(mul_bg.outputs["Value"], rmp_brg.inputs["Value"])
    nt_b.links.new(rmp_brg.outputs["Result"], bs_b.inputs["Roughness"])
    if "Coat Weight" in bs_b.inputs:
        bs_b.inputs["Coat Weight"].default_value = 0.34
        bs_b.inputs["Coat Roughness"].default_value = 0.14
    bmp_bg = nt_b.nodes.new("ShaderNodeBump")
    bmp_bg.inputs["Strength"].default_value = 0.32
    bmp_bg.inputs["Distance"].default_value = 0.0024
    nt_b.links.new(ns_b.outputs["Fac"], bmp_bg.inputs["Height"])
    nt_b.links.new(bmp_bg.outputs["Normal"], bs_b.inputs["Normal"])
    mats["bumper_wet_grime"] = m_bgrm

    # Wet Metallic Silver Roof & A/B/C Pillars WITH subtle rain-streak weathering + sparkling 118-138/m raindrop micro-beads!
    m_tslv = bpy.data.materials.new(f"{AREA}_taxi_silver")
    nt_s = m_tslv.node_tree
    bs_s = nt_s.nodes["Principled BSDF"]
    bs_s.inputs["Metallic"].default_value = 0.62
    tc_s = nt_s.nodes.new("ShaderNodeTexCoord")
    sep_s = nt_s.nodes.new("ShaderNodeSeparateXYZ")
    nt_s.links.new(tc_s.outputs["Object"], sep_s.inputs["Vector"])
    ns_s = nt_s.nodes.new("ShaderNodeTexNoise")
    ns_s.inputs["Scale"].default_value = 12.0
    ns_s.inputs["Detail"].default_value = 8.0
    ns_s.inputs["Roughness"].default_value = 0.70
    nt_s.links.new(tc_s.outputs["Object"], ns_s.inputs["Vector"])
    # Subtle damp soot/rain-streak patina near beltline & lower pillar bases (Z < 1.08m)
    rmp_sz = nt_s.nodes.new("ShaderNodeMapRange")
    rmp_sz.inputs["From Min"].default_value = 0.88
    rmp_sz.inputs["From Max"].default_value = 1.10
    rmp_sz.inputs["To Min"].default_value = 0.40
    rmp_sz.inputs["To Max"].default_value = 0.05
    rmp_sz.clamp = True
    nt_s.links.new(sep_s.outputs["Z"], rmp_sz.inputs["Value"])
    mul_sg = nt_s.nodes.new("ShaderNodeMath"); mul_sg.operation = "MULTIPLY"; mul_sg.use_clamp = True
    nt_s.links.new(rmp_sz.outputs["Result"], mul_sg.inputs[0])
    nt_s.links.new(ns_s.outputs["Fac"], mul_sg.inputs[1])
    mix_sc = nt_s.nodes.new("ShaderNodeMix"); mix_sc.data_type = "RGBA"
    mix_sc.inputs[6].default_value = (0.62, 0.66, 0.72, 1.0)
    mix_sc.inputs[7].default_value = (0.14, 0.14, 0.13, 1.0)
    nt_s.links.new(mul_sg.outputs["Value"], mix_sc.inputs["Factor"])
    nt_s.links.new(mix_sc.outputs[2], bs_s.inputs["Base Color"])
    rmp_sr = nt_s.nodes.new("ShaderNodeMapRange")
    rmp_sr.inputs["To Min"].default_value = 0.17
    rmp_sr.inputs["To Max"].default_value = 0.44
    rmp_sr.clamp = True
    nt_s.links.new(mul_sg.outputs["Value"], rmp_sr.inputs["Value"])
    nt_s.links.new(rmp_sr.outputs["Result"], bs_s.inputs["Roughness"])
    if "Coat Weight" in bs_s.inputs:
        bs_s.inputs["Coat Weight"].default_value = 1.0
        bs_s.inputs["Coat Roughness"].default_value = 0.028
    sdrop_val, scoat_nrm = _add_raindrop_beads(nt_s, tc_s, scale1=112.0, scale2=142.0, strength_coat=0.98, dist_coat=0.0048)
    bmp_sb = nt_s.nodes.new("ShaderNodeBump")
    bmp_sb.inputs["Strength"].default_value = 0.36
    bmp_sb.inputs["Distance"].default_value = 0.0026
    nt_s.links.new(sdrop_val, bmp_sb.inputs["Height"])
    if "Coat Normal" in bs_s.inputs:
        nt_s.links.new(scoat_nrm, bs_s.inputs["Coat Normal"])
        nt_s.links.new(bmp_sb.outputs["Normal"], bs_s.inputs["Normal"])
    else:
        nt_s.links.new(scoat_nrm, bs_s.inputs["Normal"])
    mats["taxi_silver"] = m_tslv

    # Crisp gleaming automotive chrome for Crown Comfort fender mirrors, Toyota emblems, grille slats & handles
    mats["chrome_bright"] = bkit.make_simple_pbr(
        f"{AREA}_chrome_bright", (0.94, 0.96, 0.98), rough=0.06, metallic=0.96, coat=0.65
    )

    # Recessed dark 4mm body panel seam gap
    mats["panel_gap"] = bkit.make_simple_pbr(f"{AREA}_panel_gap", (0.004, 0.004, 0.005), rough=0.95)

    def make_alpha_decal(key, filename, rough=0.24, metallic=0.0, coat=0.82, emit_s=0.0):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt_d = m.node_tree
        nt_d.nodes.clear()
        out_d = nt_d.nodes.new("ShaderNodeOutputMaterial")
        mix_d = nt_d.nodes.new("ShaderNodeMixShader")
        tr_d = nt_d.nodes.new("ShaderNodeBsdfTransparent")
        bs_d = nt_d.nodes.new("ShaderNodeBsdfPrincipled")
        bs_d.inputs["Roughness"].default_value = rough
        bs_d.inputs["Metallic"].default_value = metallic
        if "Coat Weight" in bs_d.inputs:
            bs_d.inputs["Coat Weight"].default_value = coat
            bs_d.inputs["Coat Roughness"].default_value = 0.08
        ti_d = nt_d.nodes.new("ShaderNodeTexImage")
        ti_d.image = bkit._load_img(os.path.join(TEX_DIR, filename), "sRGB")
        ti_d.extension = "CLIP"
        nt_d.links.new(ti_d.outputs["Color"], bs_d.inputs["Base Color"])
        if emit_s > 0.0:
            nt_d.links.new(ti_d.outputs["Color"], bs_d.inputs["Emission Color"])
            bs_d.inputs["Emission Strength"].default_value = emit_s
        nt_d.links.new(ti_d.outputs["Alpha"], mix_d.inputs["Fac"])
        nt_d.links.new(tr_d.outputs["BSDF"], mix_d.inputs[1])
        nt_d.links.new(bs_d.outputs["BSDF"], mix_d.inputs[2])
        nt_d.links.new(mix_d.outputs["Shader"], out_d.inputs["Surface"])
        return m

    # HK Taxi decals: '的士 / TAXI', Fare Table, 5 SEATS, silver rear trunk badges, glowing FOR HIRE / 空車 LED flag!
    mats["taxi_door_decal"] = make_alpha_decal("taxi_door_decal", "hk_taxi_door.png", rough=0.24, coat=0.85)
    mats["taxi_fare_decal"] = make_alpha_decal("taxi_fare_decal", "hk_taxi_fare.png", rough=0.28, coat=0.72)
    mats["taxi_5seats_decal"] = make_alpha_decal("taxi_5seats_decal", "hk_taxi_5seats.png", rough=0.26, coat=0.78, emit_s=0.06)
    mats["taxi_badge_toyota"] = make_alpha_decal("taxi_badge_toyota", "hk_taxi_badge_toyota.png", rough=0.14, metallic=0.55, coat=0.85, emit_s=0.34)
    mats["taxi_badge_crown"] = make_alpha_decal("taxi_badge_crown", "hk_taxi_badge_crown.png", rough=0.14, metallic=0.55, coat=0.85, emit_s=0.34)
    mats["taxi_badge_yxs10"] = make_alpha_decal("taxi_badge_yxs10", "hk_taxi_badge_yxs10.png", rough=0.14, metallic=0.55, coat=0.85, emit_s=0.34)

    # Crisp backlit deep crimson-red 'FOR HIRE / 空車' windshield placard (LightPath-gated: ZERO red diffuse bleed into cabin!)
    m_fh = bpy.data.materials.new(f"{AREA}_taxi_forhire_led")
    nt = m_fh.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_taxi_forhire.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Emission Color"])
    lp_fh = nt.nodes.new("ShaderNodeLightPath")
    mx_fh = nt.nodes.new("ShaderNodeMath"); mx_fh.operation = "MAXIMUM"; mx_fh.use_clamp = True
    nt.links.new(lp_fh.outputs["Is Camera Ray"], mx_fh.inputs[0])
    nt.links.new(lp_fh.outputs["Is Glossy Ray"], mx_fh.inputs[1])
    mul_fh = nt.nodes.new("ShaderNodeMath"); mul_fh.operation = "MULTIPLY"
    mul_fh.inputs[1].default_value = 2.05
    nt.links.new(mx_fh.outputs["Value"], mul_fh.inputs[0])
    nt.links.new(mul_fh.outputs["Value"], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["taxi_forhire_led"] = m_fh

    # Illuminated TAXI roof light box (clean single translucent white acrylic box, subtle warm internal glow!)
    m_roof = bpy.data.materials.new(f"{AREA}_taxi_roof_box")
    nt = m_roof.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_taxi_roof.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.92
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    mats["taxi_roof_box"] = m_roof
    mats["taxi_roof_acrylic"] = bkit.make_simple_pbr(
        f"{AREA}_taxi_roof_acrylic", (0.88, 0.85, 0.78), rough=0.14, coat=0.92,
        emit=(0.95, 0.89, 0.76), emit_strength=0.72
    )

    # License plates (yellow rear HK plates with subtle night plate-lamp illumination + white front plate)
    def make_plate_mat(key, filename, emit_s=0.28):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bkit._load_img(os.path.join(TEX_DIR, filename), "sRGB")
        nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.28
        bsdf.inputs["Metallic"].default_value = 0.12
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.65
            bsdf.inputs["Coat Roughness"].default_value = 0.08
        if emit_s > 0.0:
            nt.links.new(ti.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit_s
        return m

    mats["plate_y1"] = make_plate_mat("plate_y1", "hk_plate_yellow.png", emit_s=0.45)
    mats["plate_y_ld"] = make_plate_mat("plate_y_ld", "hk_plate_yellow_ld.png", emit_s=0.62)
    mats["plate_y2"] = make_plate_mat("plate_y2", "hk_plate_yellow_2.png", emit_s=0.40)
    mats["plate_y3"] = make_plate_mat("plate_y3", "hk_plate_yellow_3.png", emit_s=0.40)
    mats["plate_ybus"] = make_plate_mat("plate_ybus", "hk_plate_yellow_bus.png", emit_s=0.48)
    mats["plate_yminibus"] = make_plate_mat("plate_yminibus", "hk_plate_yellow_minibus.png", emit_s=0.85)
    mats["plate_yscooter"] = make_plate_mat("plate_yscooter", "hk_plate_yellow_scooter.png", emit_s=0.52)
    mats["plate_white"] = make_plate_mat("plate_white", "hk_plate_white.png", emit_s=0.42)

    # Weathered Kowloon Double-Decker Bus paint helper:
    # Procedural road-spray grime darkening along lower skirt (z = 0..0.95m) + rain-streak breakup + wet roof sheen!
    def make_weathered_bus_paint(key, base_hex, metallic=0.18, rough_lo=0.28, rough_hi=0.50, coat=0.80, coat_rough=0.10, skirt_grime=0.62):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Metallic"].default_value = metallic
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

        # Vertical rain-streaking & mottled paint aging
        mp_st = nt.nodes.new("ShaderNodeMapping")
        mp_st.inputs["Scale"].default_value = (1.8, 1.8, 0.45)
        nt.links.new(tc.outputs["Object"], mp_st.inputs["Vector"])
        ns_st = nt.nodes.new("ShaderNodeTexNoise")
        ns_st.inputs["Scale"].default_value = 2.6
        ns_st.inputs["Detail"].default_value = 7.0
        ns_st.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp_st.outputs["Vector"], ns_st.inputs["Vector"])

        # Road-spray grime darkening along lower skirt (z = 0.0 .. 0.95m)
        rmp_z = nt.nodes.new("ShaderNodeMapRange")
        rmp_z.inputs["From Min"].default_value = 0.34
        rmp_z.inputs["From Max"].default_value = 0.95
        rmp_z.inputs["To Min"].default_value = skirt_grime
        rmp_z.inputs["To Max"].default_value = 0.0
        rmp_z.clamp = True
        nt.links.new(sep.outputs["Z"], rmp_z.inputs["Value"])

        # Modulate lower grime + upper subtle streaks
        ns_sp = nt.nodes.new("ShaderNodeTexNoise")
        ns_sp.inputs["Scale"].default_value = 9.0
        ns_sp.inputs["Detail"].default_value = 8.0
        nt.links.new(tc.outputs["Object"], ns_sp.inputs["Vector"])

        mul_g = nt.nodes.new("ShaderNodeMath")
        mul_g.operation = "MULTIPLY"
        nt.links.new(rmp_z.outputs["Result"], mul_g.inputs[0])
        rmp_sp = nt.nodes.new("ShaderNodeMapRange")
        rmp_sp.inputs["From Min"].default_value = 0.25
        rmp_sp.inputs["From Max"].default_value = 0.78
        rmp_sp.inputs["To Min"].default_value = 0.55
        rmp_sp.inputs["To Max"].default_value = 1.0
        rmp_sp.clamp = True
        nt.links.new(ns_sp.outputs["Fac"], rmp_sp.inputs["Value"])
        nt.links.new(rmp_sp.outputs["Result"], mul_g.inputs[1])

        # Subtle upper panel streaking factor (0.0 .. 0.24)
        rmp_up = nt.nodes.new("ShaderNodeMapRange")
        rmp_up.inputs["From Min"].default_value = 0.35
        rmp_up.inputs["From Max"].default_value = 0.75
        rmp_up.inputs["To Min"].default_value = 0.0
        rmp_up.inputs["To Max"].default_value = 0.24
        rmp_up.clamp = True
        nt.links.new(ns_st.outputs["Fac"], rmp_up.inputs["Value"])

        max_gr = nt.nodes.new("ShaderNodeMath")
        max_gr.operation = "MAXIMUM"
        max_gr.use_clamp = True
        nt.links.new(mul_g.outputs["Value"], max_gr.inputs[0])
        nt.links.new(rmp_up.outputs["Result"], max_gr.inputs[1])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.inputs[6].default_value = (*hex_lin(base_hex), 1.0)
        mix_c.inputs[7].default_value = (0.026, 0.024, 0.020, 1.0)  # damp road-spray & urban soot grime
        nt.links.new(max_gr.outputs["Value"], mix_c.inputs["Factor"])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        rmp_r = nt.nodes.new("ShaderNodeMapRange")
        rmp_r.inputs["To Min"].default_value = rough_lo
        rmp_r.inputs["To Max"].default_value = rough_hi
        rmp_r.clamp = True
        nt.links.new(max_gr.outputs["Value"], rmp_r.inputs["Value"])
        nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.08
        bmp.inputs["Distance"].default_value = 0.002
        nt.links.new(ns_sp.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    # Rich dark crimson-red & champagne-gold KMB double-decker livery with wet clearcoat & lower-skirt road grime!
    mats["bus_gold"] = make_weathered_bus_paint("bus_gold", "#8E7A52", metallic=0.20, rough_lo=0.28, rough_hi=0.50, coat=0.82, coat_rough=0.09, skirt_grime=0.66)
    mats["bus_red"] = make_weathered_bus_paint("bus_red", "#5A1214", metallic=0.14, rough_lo=0.26, rough_hi=0.52, coat=0.82, coat_rough=0.10, skirt_grime=0.68)
    mats["bus_cream"] = make_weathered_bus_paint("bus_cream", "#9C9282", metallic=0.05, rough_lo=0.26, rough_hi=0.42, coat=0.88, coat_rough=0.07, skirt_grime=0.24)
    # Subtle dim warm interior ceiling strips (emit = 0.65 — KILLS blinding flat glowing white upper deck!)
    mats["bus_ceil_light"] = bkit.make_simple_pbr(
        f"{AREA}_bus_ceil_light", (0.94, 0.86, 0.68), rough=0.30,
        emit=(1.0, 0.84, 0.56), emit_strength=0.65
    )
    mats["bus_cabin_wall"] = bkit.make_simple_pbr(
        f"{AREA}_bus_cabin_wall", (0.04, 0.04, 0.045), rough=0.85
    )
    mats["bus_seat"] = bkit.make_simple_pbr(f"{AREA}_bus_seat", (0.05, 0.025, 0.028), rough=0.86)

    # Dark tinted wet double-decker bus glass (dark glossy night glass revealing only subtle dim ceiling strips!)
    m_bg = bpy.data.materials.new(f"{AREA}_bus_glass")
    nt = m_bg.node_tree
    nt.nodes.clear()
    out_bg = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.08, 0.10, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.48
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.02
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.52
    tc_bg = nt.nodes.new("ShaderNodeTexCoord")
    vor_bg = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_bg.inputs["Scale"].default_value = 64.0
    nt.links.new(tc_bg.outputs["Object"], vor_bg.inputs["Vector"])
    rmp_bg = nt.nodes.new("ShaderNodeMapRange")
    rmp_bg.inputs["From Min"].default_value = 0.0
    rmp_bg.inputs["From Max"].default_value = 0.24
    rmp_bg.inputs["To Min"].default_value = 1.0
    rmp_bg.inputs["To Max"].default_value = 0.0
    rmp_bg.clamp = True
    nt.links.new(vor_bg.outputs["Distance"], rmp_bg.inputs["Value"])
    bmp_bg = nt.nodes.new("ShaderNodeBump")
    bmp_bg.inputs["Strength"].default_value = 0.18
    bmp_bg.inputs["Distance"].default_value = 0.002
    nt.links.new(rmp_bg.outputs["Result"], bmp_bg.inputs["Height"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bmp_bg.outputs["Normal"], bsdf.inputs["Coat Normal"])
    nt.links.new(bmp_bg.outputs["Normal"], bsdf.inputs["Normal"])
    geom_bg = nt.nodes.new("ShaderNodeNewGeometry")
    tr_bg_bk = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_bg_bk.inputs["Color"].default_value = (0.28, 0.32, 0.36, 1.0)
    mix_bg_bk = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom_bg.outputs["Backfacing"], mix_bg_bk.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_bg_bk.inputs[1])
    nt.links.new(tr_bg_bk.outputs["BSDF"], mix_bg_bk.inputs[2])
    lp_bg = nt.nodes.new("ShaderNodeLightPath")
    tr_bg = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_bg.inputs["Color"].default_value = (0.36, 0.40, 0.44, 1.0)
    mix_bg = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp_bg.outputs["Is Shadow Ray"], mix_bg.inputs["Fac"])
    nt.links.new(mix_bg_bk.outputs["Shader"], mix_bg.inputs[1])
    nt.links.new(tr_bg.outputs["BSDF"], mix_bg.inputs[2])
    nt.links.new(mix_bg.outputs["Shader"], out_bg.inputs["Surface"])
    mats["bus_glass"] = m_bg

    m_led = bpy.data.materials.new(f"{AREA}_bus_led")
    nt = m_led.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_bus_led.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 22.0
    bsdf.inputs["Roughness"].default_value = 0.14
    mats["bus_led"] = m_led

    # Physically Correct Thin Laminated Dark Wet Automotive Glass helper:
    # Uses Fresnel(IOR=1.52) mixing neutral smoked Transparent BSDF with sharp raindrop-beaded Glossy BSDF!
    # KILLS single-sided refractive prism distortion into red door interiors while making raindrop micro-beads
    # sparkle crisply in street/neon light and revealing the dark neutral charcoal cabin & driver silhouette cleanly!
    def make_dark_wet_auto_glass(key, trans=0.93, rough=0.024, defroster=False, streaks=False, neutral_rear=False, wiper_arc=False):
        mg = bpy.data.materials.new(f"{AREA}_{key}")
        nt = mg.node_tree
        nt.nodes.clear()
        out_g = nt.nodes.new("ShaderNodeOutputMaterial")

        tc = nt.nodes.new("ShaderNodeTexCoord")

        # Domain-warped irregular sparkling raindrop micro-beads (scale 118/m + 140/m hemispherical domes!)
        ns_warp = nt.nodes.new("ShaderNodeTexNoise")
        ns_warp.inputs["Scale"].default_value = 48.0
        ns_warp.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], ns_warp.inputs["Vector"])
        mix_w = nt.nodes.new("ShaderNodeMix")
        mix_w.data_type = "VECTOR"
        mix_w.inputs["Factor"].default_value = 0.0065
        nt.links.new(tc.outputs["Object"], mix_w.inputs[4])
        nt.links.new(ns_warp.outputs["Color"], mix_w.inputs[5])

        vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor1.inputs["Scale"].default_value = 118.0
        nt.links.new(mix_w.outputs[1], vor1.inputs["Vector"])
        rmp1 = nt.nodes.new("ShaderNodeMapRange")
        rmp1.inputs["From Min"].default_value = 0.0
        rmp1.inputs["From Max"].default_value = 0.25
        rmp1.inputs["To Min"].default_value = 1.0
        rmp1.inputs["To Max"].default_value = 0.0
        rmp1.clamp = True
        nt.links.new(vor1.outputs["Distance"], rmp1.inputs["Value"])
        dom1 = nt.nodes.new("ShaderNodeMath"); dom1.operation = "POWER"; dom1.use_clamp = True
        dom1.inputs[1].default_value = 0.45
        nt.links.new(rmp1.outputs["Result"], dom1.inputs[0])

        vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
        vor2.inputs["Scale"].default_value = 140.0
        nt.links.new(mix_w.outputs[1], vor2.inputs["Vector"])
        rmp2 = nt.nodes.new("ShaderNodeMapRange")
        rmp2.inputs["From Min"].default_value = 0.0
        rmp2.inputs["From Max"].default_value = 0.22
        rmp2.inputs["To Min"].default_value = 0.80
        rmp2.inputs["To Max"].default_value = 0.0
        rmp2.clamp = True
        nt.links.new(vor2.outputs["Distance"], rmp2.inputs["Value"])
        dom2 = nt.nodes.new("ShaderNodeMath"); dom2.operation = "POWER"; dom2.use_clamp = True
        dom2.inputs[1].default_value = 0.48
        nt.links.new(rmp2.outputs["Result"], dom2.inputs[0])

        drop_h = nt.nodes.new("ShaderNodeMath")
        drop_h.operation = "MAXIMUM"
        drop_h.use_clamp = True
        nt.links.new(dom1.outputs["Value"], drop_h.inputs[0])
        nt.links.new(dom2.outputs["Value"], drop_h.inputs[1])

        height_out = drop_h.outputs["Value"]
        if streaks:
            mp_s = nt.nodes.new("ShaderNodeMapping")
            mp_s.inputs["Scale"].default_value = (22.0, 22.0, 2.2)
            nt.links.new(tc.outputs["Object"], mp_s.inputs["Vector"])
            ns_s = nt.nodes.new("ShaderNodeTexNoise")
            ns_s.inputs["Scale"].default_value = 3.8
            ns_s.inputs["Detail"].default_value = 5.0
            nt.links.new(mp_s.outputs["Vector"], ns_s.inputs["Vector"])
            rmp_s = nt.nodes.new("ShaderNodeMapRange")
            rmp_s.inputs["From Min"].default_value = 0.48
            rmp_s.inputs["From Max"].default_value = 0.78
            rmp_s.inputs["To Min"].default_value = 0.0
            rmp_s.inputs["To Max"].default_value = 0.42
            rmp_s.clamp = True
            nt.links.new(ns_s.outputs["Fac"], rmp_s.inputs["Value"])
            add_st = nt.nodes.new("ShaderNodeMath")
            add_st.operation = "MAXIMUM"
            add_st.use_clamp = True
            nt.links.new(height_out, add_st.inputs[0])
            nt.links.new(rmp_s.outputs["Result"], add_st.inputs[1])
            height_out = add_st.outputs["Value"]

        gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
        gloss.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1.0)
        if wiper_arc:
            sep_w = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Object"], sep_w.inputs["Vector"])
            comb_w = nt.nodes.new("ShaderNodeCombineXYZ")
            comb_w.inputs["X"].default_value = 0.0
            nt.links.new(sep_w.outputs["Y"], comb_w.inputs["Y"])
            nt.links.new(sep_w.outputs["Z"], comb_w.inputs["Z"])
            dist_w = nt.nodes.new("ShaderNodeVectorMath")
            dist_w.operation = "DISTANCE"
            dist_w.inputs[1].default_value = (0.0, -0.14, 0.90)
            nt.links.new(comb_w.outputs["Vector"], dist_w.inputs[0])
            rmp_wi = nt.nodes.new("ShaderNodeMapRange")
            rmp_wi.inputs["From Min"].default_value = 0.46
            rmp_wi.inputs["From Max"].default_value = 0.56
            rmp_wi.inputs["To Min"].default_value = 0.34
            rmp_wi.inputs["To Max"].default_value = 1.0
            rmp_wi.clamp = True
            nt.links.new(dist_w.outputs["Value"], rmp_wi.inputs["Value"])
            mul_wh = nt.nodes.new("ShaderNodeMath"); mul_wh.operation = "MULTIPLY"; mul_wh.use_clamp = True
            nt.links.new(height_out, mul_wh.inputs[0])
            nt.links.new(rmp_wi.outputs["Result"], mul_wh.inputs[1])
            height_out = mul_wh.outputs["Value"]
            rmp_wr = nt.nodes.new("ShaderNodeMapRange")
            rmp_wr.inputs["From Min"].default_value = 0.34
            rmp_wr.inputs["From Max"].default_value = 1.0
            rmp_wr.inputs["To Min"].default_value = rough
            rmp_wr.inputs["To Max"].default_value = rough + 0.018
            rmp_wr.clamp = True
            nt.links.new(rmp_wi.outputs["Result"], rmp_wr.inputs["Value"])
            nt.links.new(rmp_wr.outputs["Result"], gloss.inputs["Roughness"])
        else:
            gloss.inputs["Roughness"].default_value = rough

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.34
        bmp.inputs["Distance"].default_value = 0.0018
        nt.links.new(height_out, bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], gloss.inputs["Normal"])

        # Smoked neutral dark automotive tint for straight-through transmission (ZERO prism bend!)
        tr_tint = nt.nodes.new("ShaderNodeBsdfTransparent")
        base_smoke = (0.34, 0.37, 0.40, 1.0)
        if defroster:
            wv_d = nt.nodes.new("ShaderNodeTexWave")
            wv_d.wave_type = "BANDS"
            wv_d.bands_direction = "Z"
            wv_d.inputs["Scale"].default_value = 34.0
            nt.links.new(tc.outputs["Object"], wv_d.inputs["Vector"])
            rmp_d = nt.nodes.new("ShaderNodeMapRange")
            rmp_d.inputs["From Min"].default_value = 0.978
            rmp_d.inputs["From Max"].default_value = 0.996
            rmp_d.inputs["To Min"].default_value = 0.0
            rmp_d.inputs["To Max"].default_value = 0.55
            rmp_d.clamp = True
            nt.links.new(wv_d.outputs["Fac"], rmp_d.inputs["Value"])

            sep_d = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Object"], sep_d.inputs["Vector"])
            abs_y = nt.nodes.new("ShaderNodeMath"); abs_y.operation = "ABSOLUTE"
            nt.links.new(sep_d.outputs["Y"], abs_y.inputs[0])
            rmp_ym = nt.nodes.new("ShaderNodeMapRange")
            rmp_ym.inputs["From Min"].default_value = 0.50
            rmp_ym.inputs["From Max"].default_value = 0.58
            rmp_ym.inputs["To Min"].default_value = 1.0
            rmp_ym.inputs["To Max"].default_value = 0.0
            rmp_ym.clamp = True
            nt.links.new(abs_y.outputs["Value"], rmp_ym.inputs["Value"])
            rmp_zb = nt.nodes.new("ShaderNodeMapRange")
            rmp_zb.inputs["From Min"].default_value = 0.98
            rmp_zb.inputs["From Max"].default_value = 1.02
            rmp_zb.inputs["To Min"].default_value = 0.0
            rmp_zb.inputs["To Max"].default_value = 1.0
            rmp_zb.clamp = True
            nt.links.new(sep_d.outputs["Z"], rmp_zb.inputs["Value"])
            rmp_zt = nt.nodes.new("ShaderNodeMapRange")
            rmp_zt.inputs["From Min"].default_value = 1.36
            rmp_zt.inputs["From Max"].default_value = 1.40
            rmp_zt.inputs["To Min"].default_value = 1.0
            rmp_zt.inputs["To Max"].default_value = 0.0
            rmp_zt.clamp = True
            nt.links.new(sep_d.outputs["Z"], rmp_zt.inputs["Value"])

            m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
            nt.links.new(rmp_d.outputs["Result"], m1.inputs[0]); nt.links.new(rmp_ym.outputs["Result"], m1.inputs[1])
            m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
            nt.links.new(rmp_zb.outputs["Result"], m2.inputs[0]); nt.links.new(rmp_zt.outputs["Result"], m2.inputs[1])
            def_mask = nt.nodes.new("ShaderNodeMath"); def_mask.operation = "MULTIPLY"; def_mask.use_clamp = True
            nt.links.new(m1.outputs["Value"], def_mask.inputs[0]); nt.links.new(m2.outputs["Value"], def_mask.inputs[1])

            mix_dc = nt.nodes.new("ShaderNodeMix"); mix_dc.data_type = "RGBA"
            mix_dc.inputs[6].default_value = base_smoke
            mix_dc.inputs[7].default_value = (*hex_lin("#8C3E16"), 1.0)
            nt.links.new(def_mask.outputs["Value"], mix_dc.inputs["Factor"])
            nt.links.new(mix_dc.outputs[2], tr_tint.inputs["Color"])
        else:
            tr_tint.inputs["Color"].default_value = base_smoke

        # Fresnel reflection factor (IOR 1.52) boosted on raindrop domes so beads sparkle cleanly!
        fr_n = nt.nodes.new("ShaderNodeFresnel")
        fr_n.inputs["IOR"].default_value = 1.52
        nt.links.new(bmp.outputs["Normal"], fr_n.inputs["Normal"])
        rmp_fr = nt.nodes.new("ShaderNodeMapRange")
        rmp_fr.inputs["From Min"].default_value = 0.0
        rmp_fr.inputs["From Max"].default_value = 1.0
        rmp_fr.inputs["To Min"].default_value = 0.05
        rmp_fr.inputs["To Max"].default_value = 0.58
        rmp_fr.clamp = True
        nt.links.new(fr_n.outputs["Fac"], rmp_fr.inputs["Value"])

        mix_gl = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(rmp_fr.outputs["Result"], mix_gl.inputs["Fac"])
        nt.links.new(tr_tint.outputs["BSDF"], mix_gl.inputs[1])
        nt.links.new(gloss.outputs["BSDF"], mix_gl.inputs[2])

        # Backfacing & shadow ray neutral transparent bypass so interior cabin & driver silhouette stay crisp!
        geom_g = nt.nodes.new("ShaderNodeNewGeometry")
        tr_bk = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr_bk.inputs["Color"].default_value = (0.58, 0.61, 0.64, 1.0)
        mix_bk = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom_g.outputs["Backfacing"], mix_bk.inputs["Fac"])
        nt.links.new(mix_gl.outputs["Shader"], mix_bk.inputs[1])
        nt.links.new(tr_bk.outputs["BSDF"], mix_bk.inputs[2])

        lp_g = nt.nodes.new("ShaderNodeLightPath")
        tr_sh = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr_sh.inputs["Color"].default_value = (0.78, 0.81, 0.84, 1.0)
        mix_g = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp_g.outputs["Is Shadow Ray"], mix_g.inputs["Fac"])
        nt.links.new(mix_bk.outputs["Shader"], mix_g.inputs[1])
        nt.links.new(tr_sh.outputs["BSDF"], mix_g.inputs[2])
        nt.links.new(mix_g.outputs["Shader"], out_g.inputs["Surface"])
        return mg

    mats["car_glass"] = make_dark_wet_auto_glass("car_glass", trans=0.93, rough=0.024, defroster=False, streaks=True, wiper_arc=True)
    mats["car_rear_glass"] = make_dark_wet_auto_glass("car_rear_glass", trans=0.92, rough=0.030, defroster=True, streaks=True, neutral_rear=True, wiper_arc=True)
    mats["minibus_glass"] = make_dark_wet_auto_glass("minibus_glass", trans=0.92, rough=0.028, defroster=False, streaks=True, wiper_arc=True)

    # Dark neutral charcoal interior cabin (headliner, inner door cards, seats, steering wheel & driver silhouette!)
    mats["car_interior_dark"] = bkit.make_simple_pbr(f"{AREA}_car_interior_dark", (0.016, 0.018, 0.020), rough=0.90)
    m_icl = bpy.data.materials.new(f"{AREA}_interior_cloth")
    nt_ic = m_icl.node_tree; bs_ic = nt_ic.nodes["Principled BSDF"]
    bs_ic.inputs["Base Color"].default_value = (0.028, 0.030, 0.034, 1.0)
    bs_ic.inputs["Roughness"].default_value = 0.86
    tc_ic = nt_ic.nodes.new("ShaderNodeTexCoord")
    ns_ic = nt_ic.nodes.new("ShaderNodeTexNoise"); ns_ic.inputs["Scale"].default_value = 95.0; ns_ic.inputs["Detail"].default_value = 6.0
    nt_ic.links.new(tc_ic.outputs["Object"], ns_ic.inputs["Vector"])
    bmp_ic = nt_ic.nodes.new("ShaderNodeBump"); bmp_ic.inputs["Strength"].default_value = 0.16; bmp_ic.inputs["Distance"].default_value = 0.002
    nt_ic.links.new(ns_ic.outputs["Fac"], bmp_ic.inputs["Height"])
    nt_ic.links.new(bmp_ic.outputs["Normal"], bs_ic.inputs["Normal"])
    mats["interior_cloth"] = m_icl
    mats["interior_dash"] = bkit.make_simple_pbr(f"{AREA}_interior_dash", (0.022, 0.024, 0.028), rough=0.72, coat=0.08)
    mats["driver_coat"] = bkit.make_simple_pbr(f"{AREA}_driver_coat", (0.018, 0.020, 0.024), rough=0.86)
    mats["driver_skin"] = bkit.make_simple_pbr(f"{AREA}_driver_skin", (0.14, 0.10, 0.075), rough=0.62)
    mats["driver_hair"] = bkit.make_simple_pbr(f"{AREA}_driver_hair", (0.012, 0.012, 0.015), rough=0.72)

    def _make_cam_only_tick(key, base_col, emit_col, emit_s):
        mt = bpy.data.materials.new(f"{AREA}_{key}")
        nt_t = mt.node_tree; bs_t = nt_t.nodes["Principled BSDF"]
        bs_t.inputs["Base Color"].default_value = (*base_col, 1.0)
        bs_t.inputs["Roughness"].default_value = 0.25
        bs_t.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        lp_t = nt_t.nodes.new("ShaderNodeLightPath")
        mul_t = nt_t.nodes.new("ShaderNodeMath"); mul_t.operation = "MULTIPLY"
        mul_t.inputs[1].default_value = emit_s
        nt_t.links.new(lp_t.outputs["Is Camera Ray"], mul_t.inputs[0])
        nt_t.links.new(mul_t.outputs["Value"], bs_t.inputs["Emission Strength"])
        return mt

    # Tiny subtle camera-only instrument cluster ticks (ZERO red/orange light flood inside cabin!)
    mats["meter_led"] = _make_cam_only_tick("meter_led", (0.75, 0.20, 0.06), (0.95, 0.30, 0.06), 0.55)
    mats["meter_led_green"] = _make_cam_only_tick("meter_led_green", (0.14, 0.72, 0.30), (0.18, 0.85, 0.34), 0.45)
    mats["dash_gauges"] = _make_cam_only_tick("dash_gauges", (0.85, 0.48, 0.14), (1.0, 0.54, 0.14), 0.75)
    mats["dome_lens"] = bkit.make_simple_pbr(
        f"{AREA}_dome_lens", (0.02, 0.02, 0.022), rough=0.52
    )
    mats["brake_disc"] = bkit.make_simple_pbr(f"{AREA}_brake_disc", (0.34, 0.35, 0.37), rough=0.32, metallic=0.92)

    # Real 3D Multi-Chamber Recessed Fluted Parabolic Headlamps & Jewel-Like Crown Comfort Taillight Materials!
    mats["lamp_housing"] = bkit.make_simple_pbr(f"{AREA}_lamp_housing", (0.008, 0.009, 0.011), rough=0.38, metallic=0.22)
    mats["lamp_reflector"] = bkit.make_simple_pbr(f"{AREA}_lamp_reflector", (0.84, 0.86, 0.90), rough=0.08, metallic=0.97)
    mats["lamp_reflector_hl"] = bkit.make_simple_pbr(
        f"{AREA}_lamp_reflector_hl", (0.92, 0.88, 0.78), rough=0.07, metallic=0.96,
        emit=(1.0, 0.76, 0.38), emit_strength=3.6
    )
    mats["lamp_reflector_red"] = bkit.make_simple_pbr(
        f"{AREA}_lamp_reflector_red", (0.68, 0.035, 0.012), rough=0.07, metallic=0.96,
        emit=(1.0, 0.024, 0.003), emit_strength=6.2
    )
    mats["lamp_reflector_tail"] = bkit.make_simple_pbr(
        f"{AREA}_lamp_reflector_tail", (0.52, 0.028, 0.010), rough=0.08, metallic=0.95,
        emit=(1.0, 0.020, 0.003), emit_strength=2.8
    )
    mats["lamp_reflector_amber"] = bkit.make_simple_pbr(
        f"{AREA}_lamp_reflector_amber", (0.76, 0.30, 0.018), rough=0.07, metallic=0.96,
        emit=(1.0, 0.34, 0.007), emit_strength=4.2
    )
    mats["bulb_red_core"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_red_core", (1.0, 0.14, 0.02), rough=0.04,
        emit=(1.0, 0.048, 0.008), emit_strength=34.0
    )
    mats["bulb_tail_core"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_tail_core", (1.0, 0.09, 0.015), rough=0.04,
        emit=(1.0, 0.032, 0.005), emit_strength=14.0
    )
    mats["bulb_amber_core"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_amber_core", (1.0, 0.50, 0.04), rough=0.04,
        emit=(1.0, 0.38, 0.009), emit_strength=19.0
    )
    mats["bulb_warm_core"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_warm_core", (1.0, 0.92, 0.74), rough=0.04,
        emit=(1.0, 0.82, 0.46), emit_strength=64.0
    )
    mats["bulb_corner_park"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_corner_park", (1.0, 0.82, 0.46), rough=0.08,
        emit=(1.0, 0.68, 0.24), emit_strength=16.0
    )

    def make_fluted_lens(key, col_lin, rough=0.04, emit_col=None, emit_hot_col=None, emit_s=0.0, bar_mode=False, rim_floor=0.35):
        """Jewel-like vertically fluted translucent polycarbonate lens over recessed parabolic reflector.
        - bar_mode=True (Crown Comfort taillights): continuous elongated horizontal reflector trough glow across
          the ENTIRE fluted lens bar (ZERO circular uniform dots!) with crisp vertical prismatic glass ribs!
        - bar_mode=False (Parabolic headlamps): recessed vertically fluted clear glass over visible chrome bowl & 3400K core!"""
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        nt.nodes.clear()
        out_l = nt.nodes.new("ShaderNodeOutputMaterial")

        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*col_lin, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["IOR"].default_value = 1.50
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = 0.82 if "headlight" in key else 0.86
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.016

        # Strong vertical prismatic Fresnel flutes (dominant vertical ridges catching light across horizontal lens bars!)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wv_v = nt.nodes.new("ShaderNodeTexWave")
        wv_v.wave_type = "BANDS"
        wv_v.bands_direction = "Y"
        wv_v.inputs["Scale"].default_value = 48.0 if "headlight" in key else 68.0
        nt.links.new(tc.outputs["Object"], wv_v.inputs["Vector"])

        wv_h = nt.nodes.new("ShaderNodeTexWave")
        wv_h.wave_type = "BANDS"
        wv_h.bands_direction = "Z"
        wv_h.inputs["Scale"].default_value = 24.0 if "headlight" in key else 38.0
        nt.links.new(tc.outputs["Object"], wv_h.inputs["Vector"])

        mix_f = nt.nodes.new("ShaderNodeMath")
        mix_f.operation = "MULTIPLY_ADD"
        mix_f.inputs[1].default_value = 0.78  # vertical flutes dominate like real Crown Comfort lenses!
        nt.links.new(wv_v.outputs["Fac"], mix_f.inputs[0])
        mul_h = nt.nodes.new("ShaderNodeMath"); mul_h.operation = "MULTIPLY"; mul_h.inputs[1].default_value = 0.22
        nt.links.new(wv_h.outputs["Fac"], mul_h.inputs[0])
        nt.links.new(mul_h.outputs["Value"], mix_f.inputs[2])

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.84 if "headlight" in key else 0.82
        bmp.inputs["Distance"].default_value = 0.0040
        nt.links.new(mix_f.outputs["Value"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

        if emit_col and emit_s > 0.0:
            sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])

            # Compute horizontal-bar or focused-parabolic distance from center (0.5, 0.5)
            dy = nt.nodes.new("ShaderNodeMath"); dy.operation = "SUBTRACT"; dy.inputs[1].default_value = 0.5
            nt.links.new(sep_g.outputs["Y"], dy.inputs[0])
            dz = nt.nodes.new("ShaderNodeMath"); dz.operation = "SUBTRACT"; dz.inputs[1].default_value = 0.5
            nt.links.new(sep_g.outputs["Z"], dz.inputs[0])

            # Elongated horizontal bar stretches Y falloff by 0.28x so inner chamber glows richly while edges stay deep ruby!
            dy_s = nt.nodes.new("ShaderNodeMath"); dy_s.operation = "MULTIPLY"
            dy_s.inputs[1].default_value = 0.28 if bar_mode else 0.82
            nt.links.new(dy.outputs["Value"], dy_s.inputs[0])

            dy2 = nt.nodes.new("ShaderNodeMath"); dy2.operation = "MULTIPLY"
            nt.links.new(dy_s.outputs["Value"], dy2.inputs[0]); nt.links.new(dy_s.outputs["Value"], dy2.inputs[1])
            dz2 = nt.nodes.new("ShaderNodeMath"); dz2.operation = "MULTIPLY"
            nt.links.new(dz.outputs["Value"], dz2.inputs[0]); nt.links.new(dz.outputs["Value"], dz2.inputs[1])
            d2 = nt.nodes.new("ShaderNodeMath"); d2.operation = "ADD"
            nt.links.new(dy2.outputs["Value"], d2.inputs[0]); nt.links.new(dz2.outputs["Value"], d2.inputs[1])

            exponent = nt.nodes.new("ShaderNodeMath"); exponent.operation = "MULTIPLY"
            exponent.inputs[1].default_value = -9.5 if bar_mode else -13.5
            nt.links.new(d2.outputs["Value"], exponent.inputs[0])
            pow_hot = nt.nodes.new("ShaderNodeMath"); pow_hot.operation = "EXPONENT"
            nt.links.new(exponent.outputs["Value"], pow_hot.inputs[0])

            # Modulate glow strongly with vertical flutes so prismatic crystal lens ribs sparkle richly inside the lens!
            flute_mod = nt.nodes.new("ShaderNodeMapRange")
            flute_mod.inputs["From Min"].default_value = 0.0; flute_mod.inputs["From Max"].default_value = 1.0
            flute_mod.inputs["To Min"].default_value = 0.56; flute_mod.inputs["To Max"].default_value = 1.34
            flute_mod.clamp = True
            nt.links.new(wv_v.outputs["Fac"], flute_mod.inputs["Value"])

            strength = nt.nodes.new("ShaderNodeMapRange")
            strength.inputs["From Min"].default_value = 0.08
            strength.inputs["From Max"].default_value = 1.0
            strength.inputs["To Min"].default_value = rim_floor
            strength.inputs["To Max"].default_value = emit_s
            strength.clamp = True
            nt.links.new(pow_hot.outputs["Value"], strength.inputs["Value"])

            fin_s = nt.nodes.new("ShaderNodeMath"); fin_s.operation = "MULTIPLY"
            nt.links.new(strength.outputs["Result"], fin_s.inputs[0])
            nt.links.new(flute_mod.outputs["Result"], fin_s.inputs[1])
            nt.links.new(fin_s.outputs["Value"], bsdf.inputs["Emission Strength"])

            hot_c = emit_hot_col if emit_hot_col else emit_col
            mix_ec = nt.nodes.new("ShaderNodeMix"); mix_ec.data_type = "RGBA"
            mix_ec.inputs[6].default_value = (*emit_col, 1.0)
            mix_ec.inputs[7].default_value = (*hot_c, 1.0)
            nt.links.new(pow_hot.outputs["Value"], mix_ec.inputs["Factor"])
            nt.links.new(mix_ec.outputs[2], bsdf.inputs["Emission Color"])

        # Shadow-ray transparent bypass + slight thin-glass transparency so recessed parabolic reflectors read cleanly!
        lp_l = nt.nodes.new("ShaderNodeLightPath")
        tr_l = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr_l.inputs["Color"].default_value = (min(1.0, col_lin[0] + 0.55), min(1.0, col_lin[1] + 0.35), min(1.0, col_lin[2] + 0.30), 1.0)
        mix_l = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp_l.outputs["Is Shadow Ray"], mix_l.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix_l.inputs[1])
        nt.links.new(tr_l.outputs["BSDF"], mix_l.inputs[2])
        nt.links.new(mix_l.outputs["Shader"], out_l.inputs["Surface"])
        return m

    # Deep recessed jewel-like fluted translucent Crown Comfort taillight lenses (lower flat face emission so
    # recessed ruby/amber reflector bowls & filament cores shine through with jewel depth, NOT flat glowing stickers!)
    mats["lens_red_brake"] = make_fluted_lens(
        "lens_red_brake", (0.36, 0.005, 0.002), rough=0.028,
        emit_col=(0.45, 0.006, 0.001), emit_hot_col=(1.0, 0.11, 0.012), emit_s=8.5, bar_mode=True, rim_floor=0.48
    )
    mats["lens_red_minibus"] = make_fluted_lens(
        "lens_red_minibus", (0.38, 0.008, 0.003), rough=0.032,
        emit_col=(0.42, 0.007, 0.002), emit_hot_col=(1.0, 0.080, 0.015), emit_s=5.8, bar_mode=True, rim_floor=0.85
    )
    mats["lens_red_tail"] = make_fluted_lens(
        "lens_red_tail", hex_lin("#3C0302"), rough=0.028,
        emit_col=(0.30, 0.005, 0.001), emit_hot_col=(1.0, 0.075, 0.010), emit_s=4.2, bar_mode=True, rim_floor=0.34
    )
    mats["lens_amber_turn"] = make_fluted_lens(
        "lens_amber_turn", hex_lin("#7A2803"), rough=0.028,
        emit_col=(0.42, 0.10, 0.004), emit_hot_col=(1.0, 0.48, 0.032), emit_s=5.6, bar_mode=True, rim_floor=0.38
    )
    mats["lens_amber_front"] = make_fluted_lens(
        "lens_amber_front", (0.36, 0.18, 0.055), rough=0.04,
        emit_col=(0.30, 0.12, 0.030), emit_hot_col=(1.0, 0.78, 0.32), emit_s=3.8, bar_mode=True, rim_floor=0.45
    )
    # Crystal-clear vertically fluted white/silver reverse lens revealing gleaming chrome parabolic reflector!
    mats["lens_clear_fluted"] = make_fluted_lens(
        "lens_clear_fluted", (0.76, 0.79, 0.82), rough=0.030,
        emit_col=(0.64, 0.68, 0.72), emit_hot_col=(0.92, 0.94, 0.96), emit_s=0.38, bar_mode=True, rim_floor=0.10
    )
    # Recessed vertically fluted clear glass headlamp lens (bright wet-air 3400K halogen bloom + visible chrome reflector!)
    mats["lens_headlight_clear"] = make_fluted_lens(
        "lens_headlight_clear", (0.76, 0.74, 0.68), rough=0.030,
        emit_col=(0.56, 0.40, 0.20), emit_hot_col=(1.0, 0.93, 0.76), emit_s=20.5, bar_mode=False, rim_floor=0.42
    )
    # Warm halogen headlight lens for background bus/minibus/scooter lamps
    mats["lens_headlight"] = make_fluted_lens(
        "lens_headlight", (0.94, 0.86, 0.70), rough=0.04,
        emit_col=(0.92, 0.68, 0.32), emit_hot_col=(1.0, 0.94, 0.76), emit_s=16.0, bar_mode=False, rim_floor=0.55
    )

    # Backlit Forward-Scattering Volumetric Tire Water-Mist Core (Shot 01 KF 3627, Density 3.8, Anisotropy 0.78!)
    m_wmist = bpy.data.materials.new(f"{AREA}_water_spray_mist")
    nt = m_wmist.node_tree; nt.nodes.clear()
    out_wm = nt.nodes.new("ShaderNodeOutputMaterial")
    vol_wm = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol_wm.inputs["Color"].default_value = (0.76, 0.81, 0.88, 1.0)
    vol_wm.inputs["Anisotropy"].default_value = 0.78
    tc_wm = nt.nodes.new("ShaderNodeTexCoord")
    dist_wm = nt.nodes.new("ShaderNodeVectorMath")
    dist_wm.operation = "DISTANCE"
    dist_wm.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc_wm.outputs["Generated"], dist_wm.inputs[0])
    rmp_wm = nt.nodes.new("ShaderNodeMapRange")
    rmp_wm.inputs["From Min"].default_value = 0.04
    rmp_wm.inputs["From Max"].default_value = 0.46
    rmp_wm.inputs["To Min"].default_value = 1.0
    rmp_wm.inputs["To Max"].default_value = 0.0
    rmp_wm.clamp = True
    nt.links.new(dist_wm.outputs["Value"], rmp_wm.inputs["Value"])
    pow_wm = nt.nodes.new("ShaderNodeMath")
    pow_wm.operation = "POWER"
    pow_wm.inputs[1].default_value = 1.35
    nt.links.new(rmp_wm.outputs["Result"], pow_wm.inputs[0])
    mp_wm = nt.nodes.new("ShaderNodeMapping")
    mp_wm.inputs["Scale"].default_value = (1.6, 3.8, 3.2)
    nt.links.new(tc_wm.outputs["Generated"], mp_wm.inputs["Vector"])
    ns_wm = nt.nodes.new("ShaderNodeTexNoise")
    ns_wm.inputs["Scale"].default_value = 5.2
    ns_wm.inputs["Detail"].default_value = 7.0
    ns_wm.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_wm.outputs["Vector"], ns_wm.inputs["Vector"])
    rmp_nwm = nt.nodes.new("ShaderNodeMapRange")
    rmp_nwm.inputs["From Min"].default_value = 0.26
    rmp_nwm.inputs["From Max"].default_value = 0.76
    rmp_nwm.inputs["To Min"].default_value = 0.18
    rmp_nwm.inputs["To Max"].default_value = 1.0
    rmp_nwm.clamp = True
    nt.links.new(ns_wm.outputs["Fac"], rmp_nwm.inputs["Value"])
    mul_wm1 = nt.nodes.new("ShaderNodeMath"); mul_wm1.operation = "MULTIPLY"
    nt.links.new(pow_wm.outputs["Value"], mul_wm1.inputs[0])
    nt.links.new(rmp_nwm.outputs["Result"], mul_wm1.inputs[1])
    mul_wm2 = nt.nodes.new("ShaderNodeMath"); mul_wm2.operation = "MULTIPLY"
    mul_wm2.inputs[1].default_value = 3.8
    nt.links.new(mul_wm1.outputs["Value"], mul_wm2.inputs[0])
    nt.links.new(mul_wm2.outputs["Value"], vol_wm.inputs["Density"])
    nt.links.new(vol_wm.outputs["Volume"], out_wm.inputs["Volume"])
    mats["water_spray_mist"] = m_wmist

    # Backlit Feathery Translucent Arcing Tire-Spray Fan Shader (~2.5x stronger backlit readability, ZERO confetti dots!)
    m_spcard = bpy.data.materials.new(f"{AREA}_water_spray_card")
    nt_sc = m_spcard.node_tree; nt_sc.nodes.clear()
    out_sc = nt_sc.nodes.new("ShaderNodeOutputMaterial")
    mix_sc = nt_sc.nodes.new("ShaderNodeMixShader")
    tr_sc = nt_sc.nodes.new("ShaderNodeBsdfTransparent")
    # Blend backlit Translucent BSDF + wet specular Glossy sheen + camera-only ambient backlight scatter lift
    tl_sc = nt_sc.nodes.new("ShaderNodeBsdfTranslucent")
    bs_sc = nt_sc.nodes.new("ShaderNodeBsdfPrincipled")
    bs_sc.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in bs_sc.inputs:
        bs_sc.inputs["Coat Weight"].default_value = 0.85
        bs_sc.inputs["Coat Roughness"].default_value = 0.06
    ti_sc = nt_sc.nodes.new("ShaderNodeTexImage")
    ti_sc.image = bkit._load_img(os.path.join(TEX_DIR, "hk_taxi_spray.png"), "sRGB")
    ti_sc.extension = "CLIP"
    nt_sc.links.new(ti_sc.outputs["Color"], tl_sc.inputs["Color"])
    nt_sc.links.new(ti_sc.outputs["Color"], bs_sc.inputs["Base Color"])
    # Subtle camera-ray-only backlit wet ambient scatter (soft feathery mist, zero solid grey fan!)
    lp_sc = nt_sc.nodes.new("ShaderNodeLightPath")
    mul_em = nt_sc.nodes.new("ShaderNodeMath"); mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 0.14
    nt_sc.links.new(lp_sc.outputs["Is Camera Ray"], mul_em.inputs[0])
    nt_sc.links.new(ti_sc.outputs["Color"], bs_sc.inputs["Emission Color"])
    nt_sc.links.new(mul_em.outputs["Value"], bs_sc.inputs["Emission Strength"])
    mix_body = nt_sc.nodes.new("ShaderNodeMixShader")
    mix_body.inputs["Fac"].default_value = 0.52
    nt_sc.links.new(tl_sc.outputs["BSDF"], mix_body.inputs[1])
    nt_sc.links.new(bs_sc.outputs["BSDF"], mix_body.inputs[2])
    # Delicate translucent spray mist alpha (feathery backlit water droplets, NOT solid plastic fan!)
    mul_sca = nt_sc.nodes.new("ShaderNodeMath"); mul_sca.operation = "MULTIPLY"; mul_sca.use_clamp = True
    mul_sca.inputs[1].default_value = 0.48
    nt_sc.links.new(ti_sc.outputs["Alpha"], mul_sca.inputs[0])
    nt_sc.links.new(mul_sca.outputs["Value"], mix_sc.inputs["Fac"])
    nt_sc.links.new(tr_sc.outputs["BSDF"], mix_sc.inputs[1])
    nt_sc.links.new(mix_body.outputs["Shader"], mix_sc.inputs[2])
    nt_sc.links.new(mix_sc.outputs["Shader"], out_sc.inputs["Surface"])
    mats["water_spray_card"] = m_spcard

    # Soft Low-Density Translucent Volumetric Exhaust Vapor & Wet Rear-Tire Mist (Shot 05 LD 7281, ZERO hard edges!)
    m_exv = bpy.data.materials.new(f"{AREA}_exhaust_vol")
    nt = m_exv.node_tree; nt.nodes.clear()
    out_ev = nt.nodes.new("ShaderNodeOutputMaterial")
    vol_ev = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol_ev.inputs["Color"].default_value = (0.74, 0.77, 0.82, 1.0)
    vol_ev.inputs["Anisotropy"].default_value = 0.55
    tc_ev = nt.nodes.new("ShaderNodeTexCoord")
    dist_ev = nt.nodes.new("ShaderNodeVectorMath")
    dist_ev.operation = "DISTANCE"
    dist_ev.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc_ev.outputs["Generated"], dist_ev.inputs[0])
    rmp_ev = nt.nodes.new("ShaderNodeMapRange")
    rmp_ev.inputs["From Min"].default_value = 0.04
    rmp_ev.inputs["From Max"].default_value = 0.43
    rmp_ev.inputs["To Min"].default_value = 1.0
    rmp_ev.inputs["To Max"].default_value = 0.0
    rmp_ev.clamp = True
    nt.links.new(dist_ev.outputs["Value"], rmp_ev.inputs["Value"])
    pow_ev = nt.nodes.new("ShaderNodeMath")
    pow_ev.operation = "POWER"
    pow_ev.inputs[1].default_value = 1.85
    nt.links.new(rmp_ev.outputs["Result"], pow_ev.inputs[0])
    ns_ev = nt.nodes.new("ShaderNodeTexNoise")
    ns_ev.inputs["Scale"].default_value = 4.6
    ns_ev.inputs["Detail"].default_value = 6.0
    ns_ev.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc_ev.outputs["Generated"], ns_ev.inputs["Vector"])
    rmp_nev = nt.nodes.new("ShaderNodeMapRange")
    rmp_nev.inputs["From Min"].default_value = 0.28
    rmp_nev.inputs["From Max"].default_value = 0.78
    rmp_nev.inputs["To Min"].default_value = 0.16
    rmp_nev.inputs["To Max"].default_value = 1.0
    rmp_nev.clamp = True
    nt.links.new(ns_ev.outputs["Fac"], rmp_nev.inputs["Value"])
    mul_ev1 = nt.nodes.new("ShaderNodeMath"); mul_ev1.operation = "MULTIPLY"
    nt.links.new(pow_ev.outputs["Value"], mul_ev1.inputs[0])
    nt.links.new(rmp_nev.outputs["Result"], mul_ev1.inputs[1])
    mul_ev2 = nt.nodes.new("ShaderNodeMath"); mul_ev2.operation = "MULTIPLY"
    mul_ev2.inputs[1].default_value = 0.48
    nt.links.new(mul_ev1.outputs["Value"], mul_ev2.inputs[0])
    nt.links.new(mul_ev2.outputs["Value"], vol_ev.inputs["Density"])
    nt.links.new(vol_ev.outputs["Volume"], out_ev.inputs["Volume"])
    mats["exhaust_vol"] = m_exv

    # Weathered Chipped Yellow-and-Black Striped Tubular Steel HK Pedestrian Guardrail shader!
    m_rail = bpy.data.materials.new(f"{AREA}_hk_guardrail_yb")
    nt = m_rail.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xz = nt.nodes.new("ShaderNodeMath")
    add_xz.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xz.inputs[0])
    nt.links.new(sep.outputs["Z"], add_xz.inputs[1])
    mul_f = nt.nodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    mul_f.inputs[1].default_value = 12.5
    nt.links.new(add_xz.outputs["Value"], mul_f.inputs[0])
    sin_n = nt.nodes.new("ShaderNodeMath")
    sin_n.operation = "SINE"
    nt.links.new(mul_f.outputs["Value"], sin_n.inputs[0])
    rmp_st = nt.nodes.new("ShaderNodeMapRange")
    rmp_st.inputs["From Min"].default_value = -0.06
    rmp_st.inputs["From Max"].default_value = 0.06
    rmp_st.clamp = True
    nt.links.new(sin_n.outputs["Value"], rmp_st.inputs["Value"])

    # Mix weathered matte black and gleaming wet HK traffic yellow (#DCA018)
    mix_yb = nt.nodes.new("ShaderNodeMix")
    mix_yb.data_type = "RGBA"
    mix_yb.inputs[6].default_value = (0.015, 0.015, 0.017, 1.0)
    mix_yb.inputs[7].default_value = (*hex_lin("#DCA018"), 1.0)
    nt.links.new(rmp_st.outputs["Result"], mix_yb.inputs["Factor"])

    # Heavy chipped paint & exposed primer/rust + lower splash grime!
    ns_chip = nt.nodes.new("ShaderNodeTexNoise")
    ns_chip.inputs["Scale"].default_value = 8.5
    ns_chip.inputs["Detail"].default_value = 9.0
    ns_chip.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc.outputs["Object"], ns_chip.inputs["Vector"])
    rmp_chip = nt.nodes.new("ShaderNodeMapRange")
    rmp_chip.inputs["From Min"].default_value = 0.56
    rmp_chip.inputs["From Max"].default_value = 0.68
    rmp_chip.clamp = True
    nt.links.new(ns_chip.outputs["Fac"], rmp_chip.inputs["Value"])

    # Lower base street grime (sidewalk z=-0.36..+0.06 world-space when statically batched!)
    rmp_rz = nt.nodes.new("ShaderNodeMapRange")
    rmp_rz.inputs["From Min"].default_value = -0.36
    rmp_rz.inputs["From Max"].default_value = -0.06
    rmp_rz.inputs["To Min"].default_value = 0.55
    rmp_rz.inputs["To Max"].default_value = 0.0
    rmp_rz.clamp = True
    nt.links.new(sep.outputs["Z"], rmp_rz.inputs["Value"])

    max_wear = nt.nodes.new("ShaderNodeMath")
    max_wear.operation = "MAXIMUM"
    max_wear.use_clamp = True
    nt.links.new(rmp_chip.outputs["Result"], max_wear.inputs[0])
    nt.links.new(rmp_rz.outputs["Result"], max_wear.inputs[1])

    mix_rust = nt.nodes.new("ShaderNodeMix")
    mix_rust.data_type = "RGBA"
    mix_rust.inputs[7].default_value = (0.055, 0.038, 0.026, 1.0)  # chipped rust & dark grime
    nt.links.new(max_wear.outputs["Value"], mix_rust.inputs["Factor"])
    nt.links.new(mix_yb.outputs[2], mix_rust.inputs[6])
    nt.links.new(mix_rust.outputs[2], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["To Min"].default_value = 0.34
    rmp_r.inputs["To Max"].default_value = 0.76
    nt.links.new(max_wear.outputs["Value"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.88
        bsdf.inputs["Coat Roughness"].default_value = 0.055
    bmp_r = nt.nodes.new("ShaderNodeBump")
    bmp_r.inputs["Strength"].default_value = 0.24
    nt.links.new(ns_chip.outputs["Fac"], bmp_r.inputs["Height"])
    nt.links.new(bmp_r.outputs["Normal"], bsdf.inputs["Normal"])
    mats["guardrail_yb"] = m_rail

    # Weathered galvanized / stainless HK far-curb guardrails & urban streetlamp poles
    mats["galv_steel"] = bkit.load_ph_pbr(
        f"{AREA}_galv_steel", "rusty_metal_02",
        uv_scale=(2.2, 2.2), color_mult=(0.54, 0.56, 0.58),
        rough_mul=0.56, bump_strength=0.28, wet=True, coat=0.55
    )
    mats["galv_steel"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.82

    # Weathered Sun-Faded Dusty Burnt-Orange (#A35033, -22% saturation vs neon orange) HK Fiberglass Litter Bin:
    # Roughness 0.46..0.58, restrained damp sheen, heavy soot/grime darkening around mouth (z=0.50..0.72) & base (z=0..0.28)!
    m_bin = bpy.data.materials.new(f"{AREA}_hk_bin_orange")
    nt = m_bin.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Vertical rain-grime streaks
    mp_str = nt.nodes.new("ShaderNodeMapping")
    mp_str.inputs["Scale"].default_value = (11.0, 11.0, 1.3)
    nt.links.new(tc.outputs["Object"], mp_str.inputs["Vector"])
    ns_str = nt.nodes.new("ShaderNodeTexNoise")
    ns_str.inputs["Scale"].default_value = 3.8
    ns_str.inputs["Detail"].default_value = 8.0
    ns_str.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_str.outputs["Vector"], ns_str.inputs["Vector"])

    # Fine surface scuffs & mottled fiberglass aging
    ns_scuff = nt.nodes.new("ShaderNodeTexNoise")
    ns_scuff.inputs["Scale"].default_value = 14.0
    ns_scuff.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], ns_scuff.inputs["Vector"])

    # Heavy scuffed dark grime band around base (z = 0.0 .. 0.28m)
    rmp_z = nt.nodes.new("ShaderNodeMapRange")
    rmp_z.inputs["From Min"].default_value = 0.02
    rmp_z.inputs["From Max"].default_value = 0.28
    rmp_z.inputs["To Min"].default_value = 0.90
    rmp_z.inputs["To Max"].default_value = 0.0
    rmp_z.clamp = True
    nt.links.new(sep.outputs["Z"], rmp_z.inputs["Value"])

    # Soot & damp grime darkening around the throw-in mouth (z = 0.50 .. 0.72m, peaking near lip z = 0.56..0.68)
    sub_m = nt.nodes.new("ShaderNodeMath")
    sub_m.operation = "SUBTRACT"
    sub_m.inputs[1].default_value = 0.61
    nt.links.new(sep.outputs["Z"], sub_m.inputs[0])
    abs_m = nt.nodes.new("ShaderNodeMath")
    abs_m.operation = "ABSOLUTE"
    nt.links.new(sub_m.outputs["Value"], abs_m.inputs[0])
    rmp_mouth = nt.nodes.new("ShaderNodeMapRange")
    rmp_mouth.inputs["From Min"].default_value = 0.04
    rmp_mouth.inputs["From Max"].default_value = 0.16
    rmp_mouth.inputs["To Min"].default_value = 0.48
    rmp_mouth.inputs["To Max"].default_value = 0.0
    rmp_mouth.clamp = True
    nt.links.new(abs_m.outputs["Value"], rmp_mouth.inputs["Value"])

    # Combine streaks + mouth soot + heavy base grime
    add_g0 = nt.nodes.new("ShaderNodeMath")
    add_g0.operation = "MAXIMUM"
    add_g0.use_clamp = True
    nt.links.new(rmp_z.outputs["Result"], add_g0.inputs[0])
    nt.links.new(rmp_mouth.outputs["Result"], add_g0.inputs[1])

    add_g = nt.nodes.new("ShaderNodeMath")
    add_g.operation = "MULTIPLY_ADD"
    add_g.inputs[1].default_value = 0.56
    add_g.use_clamp = True
    nt.links.new(ns_str.outputs["Fac"], add_g.inputs[0])
    nt.links.new(add_g0.outputs["Value"], add_g.inputs[2])

    rmp_g = nt.nodes.new("ShaderNodeMapRange")
    rmp_g.inputs["From Min"].default_value = 0.12
    rmp_g.inputs["From Max"].default_value = 0.74
    rmp_g.clamp = True
    nt.links.new(add_g.outputs["Value"], rmp_g.inputs["Value"])

    mix_or = nt.nodes.new("ShaderNodeMix")
    mix_or.data_type = "RGBA"
    mix_or.inputs[6].default_value = (*hex_lin("#A35033"), 1.0)  # sun-faded dusty burnt-orange (-22% sat!)
    mix_or.inputs[7].default_value = (0.022, 0.015, 0.011, 1.0)  # heavy scuffed dark soot & street grime
    nt.links.new(rmp_g.outputs["Result"], mix_or.inputs["Factor"])
    nt.links.new(mix_or.outputs[2], bsdf.inputs["Base Color"])

    # Roughness strictly in 0.46..0.58 weathered fiberglass range
    rmp_br = nt.nodes.new("ShaderNodeMapRange")
    rmp_br.inputs["To Min"].default_value = 0.46
    rmp_br.inputs["To Max"].default_value = 0.58
    rmp_br.clamp = True
    nt.links.new(rmp_g.outputs["Result"], rmp_br.inputs["Value"])
    nt.links.new(rmp_br.outputs["Result"], bsdf.inputs["Roughness"])

    # Restrained localized damp sheen patches (wet dome top & rain trails, drier dusty fiberglass sides!)
    if "Coat Weight" in bsdf.inputs:
        rmp_dome = nt.nodes.new("ShaderNodeMapRange")
        rmp_dome.inputs["From Min"].default_value = 0.68
        rmp_dome.inputs["From Max"].default_value = 0.92
        rmp_dome.inputs["To Min"].default_value = 0.0
        rmp_dome.inputs["To Max"].default_value = 0.44
        rmp_dome.clamp = True
        nt.links.new(sep.outputs["Z"], rmp_dome.inputs["Value"])

        rmp_wet = nt.nodes.new("ShaderNodeMapRange")
        rmp_wet.inputs["From Min"].default_value = 0.48
        rmp_wet.inputs["From Max"].default_value = 0.72
        rmp_wet.inputs["To Min"].default_value = 0.06
        rmp_wet.inputs["To Max"].default_value = 0.46
        rmp_wet.clamp = True
        nt.links.new(ns_str.outputs["Fac"], rmp_wet.inputs["Value"])

        wet_max = nt.nodes.new("ShaderNodeMath")
        wet_max.operation = "MAXIMUM"
        wet_max.use_clamp = True
        nt.links.new(rmp_dome.outputs["Result"], wet_max.inputs[0])
        nt.links.new(rmp_wet.outputs["Result"], wet_max.inputs[1])
        nt.links.new(wet_max.outputs["Value"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    bmp_b = nt.nodes.new("ShaderNodeBump")
    bmp_b.inputs["Strength"].default_value = 0.18
    nt.links.new(ns_scuff.outputs["Fac"], bmp_b.inputs["Height"])
    nt.links.new(bmp_b.outputs["Normal"], bsdf.inputs["Normal"])
    mats["hk_bin_orange"] = m_bin

    # Old torn sticker residue decal on HK litter bin
    m_stk = bpy.data.materials.new(f"{AREA}_hk_bin_sticker")
    nt = m_stk.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.62
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_bin_sticker.png"), "sRGB")
    ti.extension = "CLIP"
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Alpha"], mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["hk_bin_sticker"] = m_stk

    # Generic weathered metals, rubber, grooved tires, cables, plastics
    mats["dark_iron"] = bkit.load_ph_pbr(
        f"{AREA}_dark_iron", "rusty_metal_02",
        uv_scale=(2.0, 2.0), color_mult=(0.14, 0.15, 0.16),
        rough_mul=0.55, bump_strength=0.35, wet=True, coat=0.60
    )
    mats["dark_iron"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.78

    mats["weathered_steel"] = bkit.load_ph_pbr(
        f"{AREA}_weathered_steel", "rusty_metal_02",
        uv_scale=(1.6, 1.6), color_mult=(0.28, 0.30, 0.32),
        rough_mul=0.58, bump_strength=0.35, wet=True, coat=0.55
    )
    mats["weathered_steel"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.80

    mats["chrome"] = bkit.make_simple_pbr(f"{AREA}_chrome", (0.88, 0.90, 0.93), rough=0.07, metallic=0.98, coat=0.6)
    # Crisp brushed satin-silver 15" Toyota Crown Comfort metallic wheel cover (Metallic 0.88, Roughness 0.21-0.30, NOT flat grey!)
    m_hub = bpy.data.materials.new(f"{AREA}_hubcap_silver")
    nt_h = m_hub.node_tree; bs_h = nt_h.nodes["Principled BSDF"]
    tc_h = nt_h.nodes.new("ShaderNodeTexCoord")
    ns_h = nt_h.nodes.new("ShaderNodeTexNoise"); ns_h.inputs["Scale"].default_value = 72.0; ns_h.inputs["Detail"].default_value = 8.0
    nt_h.links.new(tc_h.outputs["Object"], ns_h.inputs["Vector"])
    mix_hc = nt_h.nodes.new("ShaderNodeMix"); mix_hc.data_type = "RGBA"
    mix_hc.inputs[6].default_value = (0.64, 0.67, 0.72, 1.0)  # bright brushed satin metallic alloy
    mix_hc.inputs[7].default_value = (0.24, 0.25, 0.27, 1.0)  # subtle brake-dust patina in micro-crevices
    rmp_hd = nt_h.nodes.new("ShaderNodeMapRange")
    rmp_hd.inputs["From Min"].default_value = 0.36; rmp_hd.inputs["From Max"].default_value = 0.84
    rmp_hd.inputs["To Min"].default_value = 0.0; rmp_hd.inputs["To Max"].default_value = 0.32; rmp_hd.clamp = True
    nt_h.links.new(ns_h.outputs["Fac"], rmp_hd.inputs["Value"])
    nt_h.links.new(rmp_hd.outputs["Result"], mix_hc.inputs["Factor"])
    nt_h.links.new(mix_hc.outputs[2], bs_h.inputs["Base Color"])
    bs_h.inputs["Metallic"].default_value = 0.88
    rmp_hr = nt_h.nodes.new("ShaderNodeMapRange")
    rmp_hr.inputs["To Min"].default_value = 0.20; rmp_hr.inputs["To Max"].default_value = 0.30; rmp_hr.clamp = True
    nt_h.links.new(ns_h.outputs["Fac"], rmp_hr.inputs["Value"])
    nt_h.links.new(rmp_hr.outputs["Result"], bs_h.inputs["Roughness"])
    if "Coat Weight" in bs_h.inputs:
        bs_h.inputs["Coat Weight"].default_value = 0.36
        bs_h.inputs["Coat Roughness"].default_value = 0.08
    bmp_h = nt_h.nodes.new("ShaderNodeBump"); bmp_h.inputs["Strength"].default_value = 0.08; bmp_h.inputs["Distance"].default_value = 0.0012
    nt_h.links.new(ns_h.outputs["Fac"], bmp_h.inputs["Height"])
    nt_h.links.new(bmp_h.outputs["Normal"], bs_h.inputs["Normal"])
    mats["hubcap_silver"] = m_hub
    mats["rubber_wet"] = bkit.make_simple_pbr(f"{AREA}_rubber_wet", (0.025, 0.027, 0.030), rough=0.36, coat=0.48)

    # Crisp matte-black grooved rubber tire sidewall & wet contact shoulder material
    m_tire = bpy.data.materials.new(f"{AREA}_tire")
    nt = m_tire.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.014, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.54
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
        bsdf.inputs["Coat Roughness"].default_value = 0.18
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 42.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bmp_t = nt.nodes.new("ShaderNodeBump")
    bmp_t.inputs["Strength"].default_value = 0.32
    bmp_t.inputs["Distance"].default_value = 0.0045
    nt.links.new(wv.outputs["Fac"], bmp_t.inputs["Height"])
    nt.links.new(bmp_t.outputs["Normal"], bsdf.inputs["Normal"])
    mats["tire"] = m_tire

    mats["cable"] = bkit.make_simple_pbr(f"{AREA}_cable", (0.020, 0.022, 0.025), rough=0.34, coat=0.35)
    mats["guy_wire"] = bkit.make_simple_pbr(f"{AREA}_guy_wire", (0.14, 0.15, 0.16), rough=0.38, metallic=0.82)
    mats["ceramic"] = bkit.make_simple_pbr(f"{AREA}_ceramic", (0.58, 0.56, 0.52), rough=0.18, coat=0.6)
    mats["interior_dark"] = bkit.make_simple_pbr(f"{AREA}_interior_dark", (0.012, 0.013, 0.015), rough=0.90)
    mats["hk_green_pole"] = bkit.make_simple_pbr(f"{AREA}_hk_green_pole", hex_lin("#1A4A32"), rough=0.34, metallic=0.18, coat=0.65)

    # Warm sodium-orange (#ED8936) streetlamp lens (geometry emission only; LIGHT owns lamp lights)
    mats["sodium_lens"] = bkit.make_simple_pbr(
        f"{AREA}_sodium_lens", hex_lin("#ED8936"), rough=0.12, coat=0.7,
        emit=hex_lin("#FF9E3D"), emit_strength=6.2
    )
    mats["sodium_core"] = bkit.make_simple_pbr(
        f"{AREA}_sodium_core", (1.0, 0.90, 0.70), rough=0.05,
        emit=(1.0, 0.84, 0.52), emit_strength=65.0
    )

    # HK Street sign, bus stop sign & newsstand magazine textures
    def make_tex_mat(key, filename, rough=0.30, coat=0.55):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bkit._load_img(os.path.join(TEX_DIR, filename), "sRGB")
        nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = rough
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = 0.08
        return m

    mats["street_sign"] = make_tex_mat("street_sign", "hk_street_sign.png", rough=0.28, coat=0.65)
    mats["bus_stop"] = make_tex_mat("bus_stop", "hk_bus_stop.png", rough=0.30, coat=0.60)
    mats["newsstand"] = make_tex_mat("newsstand", "hk_newsstand.png", rough=0.38, coat=0.35)

    # Weathered, desaturated (~42% lower saturation) HK plastic restaurant delivery crates with damp grime!
    def make_weathered_crate_mat(key, base_hex):
        m = bpy.data.materials.new(f"{AREA}_{key}")
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 7.5
        ns.inputs["Detail"].default_value = 7.0
        ns.inputs["Roughness"].default_value = 0.68
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

        rmp_g = nt.nodes.new("ShaderNodeMapRange")
        rmp_g.inputs["From Min"].default_value = 0.30
        rmp_g.inputs["From Max"].default_value = 0.78
        rmp_g.inputs["To Min"].default_value = 0.0
        rmp_g.inputs["To Max"].default_value = 0.45
        rmp_g.clamp = True
        nt.links.new(ns.outputs["Fac"], rmp_g.inputs["Value"])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.inputs[6].default_value = (*hex_lin(base_hex), 1.0)
        mix_c.inputs[7].default_value = (0.032, 0.030, 0.026, 1.0)  # scuffed damp urban grime
        nt.links.new(rmp_g.outputs["Result"], mix_c.inputs["Factor"])
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        rmp_r = nt.nodes.new("ShaderNodeMapRange")
        rmp_r.inputs["To Min"].default_value = 0.42
        rmp_r.inputs["To Max"].default_value = 0.58
        rmp_r.clamp = True
        nt.links.new(ns.outputs["Fac"], rmp_r.inputs["Value"])
        nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.24
            bsdf.inputs["Coat Roughness"].default_value = 0.18
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.12
        bmp.inputs["Distance"].default_value = 0.002
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    mats["crate_red"] = make_weathered_crate_mat("crate_red", "#942A24")      # authentic HK red plastic milk crate
    mats["crate_blue"] = make_weathered_crate_mat("crate_blue", "#3A546E")    # weathered dusty slate-blue
    mats["crate_green"] = make_weathered_crate_mat("crate_green", "#266844")  # authentic HK market green crate
    mats["crate_yellow"] = make_weathered_crate_mat("crate_yellow", "#B89028")  # weathered HK yellow delivery crate
    mats["plastic_bin"] = bkit.make_simple_pbr(f"{AREA}_plastic_bin", (0.048, 0.055, 0.052), rough=0.32, coat=0.55)
    mats["traffic_red"] = bkit.make_simple_pbr(
        f"{AREA}_traffic_red", (1.0, 0.08, 0.04), rough=0.12, emit=(1.0, 0.09, 0.04), emit_strength=38.0
    )
    mats["traffic_green"] = bkit.make_simple_pbr(
        f"{AREA}_traffic_green", (0.06, 1.0, 0.42), rough=0.12, emit=(0.08, 1.0, 0.48), emit_strength=36.0
    )
    mats["traffic_off"] = bkit.make_simple_pbr(f"{AREA}_traffic_off", (0.04, 0.04, 0.045), rough=0.22, coat=0.5)
    mats["leaf_wet"] = bkit.make_simple_pbr(f"{AREA}_leaf_wet", (0.14, 0.09, 0.04), rough=0.22, coat=0.75)

    # Staggered mid-distance traffic vehicles & Shot 05 right-side awning/doorway glow materials
    mats["traffic_van_dark"] = make_wet_car_paint("traffic_van_dark", hex_lin("#232A32"), metallic=0.35, rough=0.28, coat=0.80, coat_rough=0.10)
    mats["traffic_sedan_dark"] = make_wet_car_paint("traffic_sedan_dark", hex_lin("#1C2228"), metallic=0.45, rough=0.24, coat=0.85, coat_rough=0.09)
    mats["traffic_van_silver"] = make_wet_car_paint("traffic_van_silver", hex_lin("#6B7278"), metallic=0.65, rough=0.28, coat=0.75, coat_rough=0.11)
    mats["bollard_yellow"] = bkit.make_simple_pbr(f"{AREA}_bollard_yellow", hex_lin("#C89618"), rough=0.36, coat=0.55)
    mats["awning_batten_warm"] = bkit.make_simple_pbr(
        f"{AREA}_awning_batten_warm", (1.0, 0.90, 0.72), rough=0.18,
        emit=(1.0, 0.82, 0.54), emit_strength=14.0
    )
    mats["transom_warm"] = bkit.make_simple_pbr(
        f"{AREA}_transom_warm", (0.95, 0.80, 0.55), rough=0.25, coat=0.45,
        emit=(1.0, 0.76, 0.42), emit_strength=4.8
    )
    mats["transom_cool"] = bkit.make_simple_pbr(
        f"{AREA}_transom_cool", (0.76, 0.88, 0.82), rough=0.25, coat=0.45,
        emit=(0.74, 0.92, 0.84), emit_strength=3.6
    )

    # Generate weathered HK right-side backlit acrylic shopfront sign textures (if missing) & bind emissive acrylic mats
    _ensure_right_side_sign_textures()
    for skey, sfile, em_str in (
        ("rside_sign_0", "hk_rside_sign_0.png", 4.6),
        ("rside_sign_1", "hk_rside_sign_1.png", 4.2),
        ("rside_sign_2", "hk_rside_sign_2.png", 3.8),
        ("rside_sign_3", "hk_rside_sign_3.png", 4.4),
    ):
        ms = bpy.data.materials.new(f"{AREA}_{skey}")
        nt = ms.node_tree
        bs = nt.nodes["Principled BSDF"]
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bkit._load_img(os.path.join(TEX_DIR, sfile), "sRGB")
        nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])
        nt.links.new(ti.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = em_str
        bs.inputs["Roughness"].default_value = 0.28
        if "Coat Weight" in bs.inputs:
            bs.inputs["Coat Weight"].default_value = 0.65
            bs.inputs["Coat Roughness"].default_value = 0.08
        mats[skey] = ms

    # ------------------------------------------------------------------
    # HAWKER STALLS, RED-ROOF MINIBUS, FOAM BOXES & DELIVERY SCOOTERS MATERIALS
    # ------------------------------------------------------------------
    # Dented, greasy, brushed wet stainless steel street-food cart (organic panel waviness + fine wipe scratches!)
    m_ss = bpy.data.materials.new(f"{AREA}_stainless_cart")
    nt = m_ss.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*hex_lin("#A6AEB5"), 1.0)
    bs.inputs["Metallic"].default_value = 0.88
    tc_ss = nt.nodes.new("ShaderNodeTexCoord")
    ns_dent = nt.nodes.new("ShaderNodeTexNoise")
    ns_dent.inputs["Scale"].default_value = 4.2
    ns_dent.inputs["Detail"].default_value = 4.0
    ns_dent.inputs["Roughness"].default_value = 0.45
    nt.links.new(tc_ss.outputs["Object"], ns_dent.inputs["Vector"])
    ns_ss = nt.nodes.new("ShaderNodeTexNoise")
    ns_ss.inputs["Scale"].default_value = 22.0
    ns_ss.inputs["Detail"].default_value = 8.0
    ns_ss.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc_ss.outputs["Object"], ns_ss.inputs["Vector"])
    rmp_ss = nt.nodes.new("ShaderNodeMapRange")
    rmp_ss.inputs["To Min"].default_value = 0.24
    rmp_ss.inputs["To Max"].default_value = 0.46
    rmp_ss.clamp = True
    nt.links.new(ns_ss.outputs["Fac"], rmp_ss.inputs["Value"])
    nt.links.new(rmp_ss.outputs["Result"], bs.inputs["Roughness"])
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = 0.28
        bs.inputs["Coat Roughness"].default_value = 0.16
    bmp_dent = nt.nodes.new("ShaderNodeBump")
    bmp_dent.inputs["Strength"].default_value = 0.16
    bmp_dent.inputs["Distance"].default_value = 0.008
    nt.links.new(ns_dent.outputs["Fac"], bmp_dent.inputs["Height"])
    bmp_scr = nt.nodes.new("ShaderNodeBump")
    bmp_scr.inputs["Strength"].default_value = 0.10
    bmp_scr.inputs["Distance"].default_value = 0.0015
    nt.links.new(ns_ss.outputs["Fac"], bmp_scr.inputs["Height"])
    nt.links.new(bmp_dent.outputs["Normal"], bmp_scr.inputs["Normal"])
    nt.links.new(bmp_scr.outputs["Normal"], bs.inputs["Normal"])
    mats["stainless_cart"] = m_ss

    # Saturated dark bottle-green (#103D24) & dirty warm-cream (#D8CCA8) striped canvas awning (ZERO grey coat washout!)
    m_tarp = bpy.data.materials.new(f"{AREA}_hawker_tarp")
    nt = m_tarp.node_tree
    bs = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_tarp_stripe.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.56
    if "Subsurface Weight" in bs.inputs:
        bs.inputs["Subsurface Weight"].default_value = 0.16
        bs.inputs["Subsurface Scale"].default_value = 0.015
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = 0.20
        bs.inputs["Coat Roughness"].default_value = 0.28
    weave = nt.nodes.new("ShaderNodeTexNoise")
    weave.inputs["Scale"].default_value = 178.0
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"],weave.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = .0018
    bump.inputs["Strength"].default_value = .28
    nt.links.new(weave.outputs[0],bump.inputs["Height"])
    nt.links.new(bump.outputs[0],bs.inputs["Normal"])
    mats["hawker_tarp"] = m_tarp

    # Front-lit warm weathered cream paper/acrylic hawker menu board ('咖喱魚蛋 $15 / 燒賣 $15 / 雞蛋仔 $25'):
    # Dropped self-emission to 0.10 (kills flat LCD look!) — lit naturally by the two bare 2700K Edison bulbs beside it!
    m_hm = bpy.data.materials.new(f"{AREA}_hawker_menu")
    nt = m_hm.node_tree
    bs = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_hawker_menu.png"), "sRGB")
    tint_hm = nt.nodes.new("ShaderNodeMix")
    tint_hm.data_type = "RGBA"
    tint_hm.blend_type = "MULTIPLY"
    tint_hm.inputs["Factor"].default_value = 1.0
    tint_hm.inputs[7].default_value = (0.98, 0.88, 0.70, 1.0)
    nt.links.new(ti.outputs["Color"], tint_hm.inputs[6])
    nt.links.new(tint_hm.outputs[2], bs.inputs["Base Color"])
    nt.links.new(tint_hm.outputs[2], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 0.10
    tc_hm = nt.nodes.new("ShaderNodeTexCoord")
    ns_hm = nt.nodes.new("ShaderNodeTexNoise")
    ns_hm.inputs["Scale"].default_value = 18.0
    ns_hm.inputs["Detail"].default_value = 6.0
    nt.links.new(tc_hm.outputs["Object"], ns_hm.inputs["Vector"])
    rmp_hm = nt.nodes.new("ShaderNodeMapRange")
    rmp_hm.inputs["To Min"].default_value = 0.50
    rmp_hm.inputs["To Max"].default_value = 0.74
    rmp_hm.clamp = True
    nt.links.new(ns_hm.outputs["Fac"], rmp_hm.inputs["Value"])
    nt.links.new(rmp_hm.outputs["Result"], bs.inputs["Roughness"])
    if "Subsurface Weight" in bs.inputs:
        bs.inputs["Subsurface Weight"].default_value = 0.20
        bs.inputs["Subsurface Scale"].default_value = 0.012
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = 0.16
        bs.inputs["Coat Roughness"].default_value = 0.24
    bmp_hm = nt.nodes.new("ShaderNodeBump")
    bmp_hm.inputs["Strength"].default_value = 0.08
    bmp_hm.inputs["Distance"].default_value = 0.0015
    nt.links.new(ns_hm.outputs["Fac"], bmp_hm.inputs["Height"])
    nt.links.new(bmp_hm.outputs["Normal"], bs.inputs["Normal"])
    mats["hawker_menu"] = m_hm

    # Warm backlit horizontal roast chestnut plaque ('炒栗子', Emission=1.15 for rich amber-cream + crisp crimson ink!)
    m_hc = bpy.data.materials.new(f"{AREA}_hawker_chestnut")
    nt = m_hc.node_tree
    bs = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_hawker_chestnut.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 1.15
    bs.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = 0.54
        bs.inputs["Coat Roughness"].default_value = 0.09
    mats["hawker_chestnut"] = m_hc

    # Visible glowing bare 2700K glass bulbs (Emission Strength = 18.0, warm golden tungsten!)
    mats["bulb_2700k"] = bkit.make_simple_pbr(
        f"{AREA}_bulb_2700k", (1.0, 0.90, 0.62), rough=0.05, coat=1.0,
        emit=(1.0, 0.76, 0.36), emit_strength=18.0
    )
    mats["brass_socket"] = bkit.make_simple_pbr(f"{AREA}_brass_socket", hex_lin("#A6823A"), rough=0.32, metallic=0.88)

    # Rich brushed metallic stainless-steel steam pots (Metallic 0.92, Roughness 0.24, horizontal lathe brushing!)
    m_pot = bpy.data.materials.new(f"{AREA}_stainless_pot")
    nt_p = m_pot.node_tree; bs_p = nt_p.nodes["Principled BSDF"]
    bs_p.inputs["Base Color"].default_value = (0.76, 0.78, 0.81, 1.0)
    bs_p.inputs["Metallic"].default_value = 0.92
    tc_p = nt_p.nodes.new("ShaderNodeTexCoord")
    mp_p = nt_p.nodes.new("ShaderNodeMapping")
    mp_p.inputs["Scale"].default_value = (3.5, 3.5, 42.0)  # fine circumferential brushed-steel lines
    nt_p.links.new(tc_p.outputs["Object"], mp_p.inputs["Vector"])
    ns_p = nt_p.nodes.new("ShaderNodeTexNoise")
    ns_p.inputs["Scale"].default_value = 18.0
    ns_p.inputs["Detail"].default_value = 8.0
    ns_p.inputs["Roughness"].default_value = 0.60
    nt_p.links.new(mp_p.outputs["Vector"], ns_p.inputs["Vector"])
    rmp_pr = nt_p.nodes.new("ShaderNodeMapRange")
    rmp_pr.inputs["To Min"].default_value = 0.19
    rmp_pr.inputs["To Max"].default_value = 0.29
    rmp_pr.clamp = True
    nt_p.links.new(ns_p.outputs["Fac"], rmp_pr.inputs["Value"])
    nt_p.links.new(rmp_pr.outputs["Result"], bs_p.inputs["Roughness"])
    if "Coat Weight" in bs_p.inputs:
        bs_p.inputs["Coat Weight"].default_value = 0.25
        bs_p.inputs["Coat Roughness"].default_value = 0.14
    bmp_p = nt_p.nodes.new("ShaderNodeBump")
    bmp_p.inputs["Strength"].default_value = 0.06
    bmp_p.inputs["Distance"].default_value = 0.0008
    nt_p.links.new(ns_p.outputs["Fac"], bmp_p.inputs["Height"])
    nt_p.links.new(bmp_p.outputs["Normal"], bs_p.inputs["Normal"])
    mats["stainless_pot"] = m_pot

    # Slim dark brushed stainless-steel wire cooling rack for egg-waffles
    mats["wire_rack_steel"] = bkit.make_simple_pbr(f"{AREA}_wire_rack_steel", (0.20, 0.22, 0.24), rough=0.28, metallic=0.92, coat=0.22)

    # Physically shaded street food (ZERO emission! Lit purely by the warm 2700K overhead Edison bulbs!)
    mats["curry_broth"] = bkit.make_simple_pbr(f"{AREA}_curry_broth", hex_lin("#B85E08"), rough=0.06, coat=1.0)
    mats["fishball_curry"] = bkit.make_simple_pbr(f"{AREA}_fishball_curry", hex_lin("#E09416"), rough=0.18, coat=0.92)
    mats["siumai_yellow"] = bkit.make_simple_pbr(f"{AREA}_siumai_yellow", hex_lin("#E8BA26"), rough=0.34, coat=0.45)
    mats["siumai_roe"] = bkit.make_simple_pbr(f"{AREA}_siumai_roe", hex_lin("#D83B0A"), rough=0.18, coat=0.82)

    # Authentic baked golden-brown HK egg-waffle ('雞蛋仔'):
    # Emission Strength = 0.0 (KILLS glowing neon-orange LED block!), warm toasted caramel albedo (0.62, 0.34, 0.10)
    # with darker caramelized AO crevices, Roughness 0.55 & subtle warm oil sheen!
    m_ew = bpy.data.materials.new(f"{AREA}_egg_waffle")
    nt_ew = m_ew.node_tree; bs_ew = nt_ew.nodes["Principled BSDF"]
    ao_ew = nt_ew.nodes.new("ShaderNodeAmbientOcclusion")
    ao_ew.samples = 8
    ao_ew.inputs["Distance"].default_value = 0.032
    tc_ew = nt_ew.nodes.new("ShaderNodeTexCoord")
    ns_ew = nt_ew.nodes.new("ShaderNodeTexNoise")
    ns_ew.inputs["Scale"].default_value = 54.0
    ns_ew.inputs["Detail"].default_value = 8.0
    ns_ew.inputs["Roughness"].default_value = 0.68
    nt_ew.links.new(tc_ew.outputs["Object"], ns_ew.inputs["Vector"])
    # Modulate AO with organic toasted baking mottling so crevices caramelize darker brown
    mul_ew = nt_ew.nodes.new("ShaderNodeMath"); mul_ew.operation = "MULTIPLY"; mul_ew.use_clamp = True
    nt_ew.links.new(ao_ew.outputs["AO"], mul_ew.inputs[0])
    rmp_ewn = nt_ew.nodes.new("ShaderNodeMapRange")
    rmp_ewn.inputs["From Min"].default_value = 0.25; rmp_ewn.inputs["From Max"].default_value = 0.78
    rmp_ewn.inputs["To Min"].default_value = 0.68; rmp_ewn.inputs["To Max"].default_value = 1.05
    rmp_ewn.clamp = True
    nt_ew.links.new(ns_ew.outputs["Fac"], rmp_ewn.inputs["Value"])
    nt_ew.links.new(rmp_ewn.outputs["Result"], mul_ew.inputs[1])
    rmp_ewc = nt_ew.nodes.new("ShaderNodeMapRange")
    rmp_ewc.inputs["From Min"].default_value = 0.28; rmp_ewc.inputs["From Max"].default_value = 0.88
    rmp_ewc.inputs["To Min"].default_value = 0.0; rmp_ewc.inputs["To Max"].default_value = 1.0
    rmp_ewc.clamp = True
    nt_ew.links.new(mul_ew.outputs["Value"], rmp_ewc.inputs["Value"])
    mix_ew = nt_ew.nodes.new("ShaderNodeMix"); mix_ew.data_type = "RGBA"
    mix_ew.inputs[6].default_value = (0.18, 0.075, 0.018, 1.0)   # rich dark caramelized wafer crevices
    mix_ew.inputs[7].default_value = (0.62, 0.34, 0.10, 1.0)     # crisp toasted caramel-golden egg-waffle puff tops
    nt_ew.links.new(rmp_ewc.outputs["Result"], mix_ew.inputs["Factor"])
    nt_ew.links.new(mix_ew.outputs[2], bs_ew.inputs["Base Color"])
    bs_ew.inputs["Roughness"].default_value = 0.55
    bs_ew.inputs["Emission Strength"].default_value = 0.0
    if "Coat Weight" in bs_ew.inputs:
        bs_ew.inputs["Coat Weight"].default_value = 0.14
        bs_ew.inputs["Coat Roughness"].default_value = 0.26
    bmp_ew = nt_ew.nodes.new("ShaderNodeBump")
    bmp_ew.inputs["Strength"].default_value = 0.22
    bmp_ew.inputs["Distance"].default_value = 0.0018
    nt_ew.links.new(ns_ew.outputs["Fac"], bmp_ew.inputs["Height"])
    nt_ew.links.new(bmp_ew.outputs["Normal"], bs_ew.inputs["Normal"])
    mats["egg_waffle"] = m_ew
    mats["sauce_red"] = bkit.make_simple_pbr(f"{AREA}_sauce_red", hex_lin("#B82018"), rough=0.28, coat=0.65)
    mats["sauce_yellow"] = bkit.make_simple_pbr(f"{AREA}_sauce_yellow", hex_lin("#D8A622"), rough=0.30, coat=0.60)
    # Gleaming two-tone metallic-silver fresh whole wet-market fish (mirror-silver flanks + dark iridescent blue-slate dorsal + fine scale bump!)
    m_fs = bpy.data.materials.new(f"{AREA}_fish_silver")
    nt_f = m_fs.node_tree; bs_f = nt_f.nodes["Principled BSDF"]
    geom_f = nt_f.nodes.new("ShaderNodeNewGeometry")
    sep_fn = nt_f.nodes.new("ShaderNodeSeparateXYZ")
    nt_f.links.new(geom_f.outputs["Normal"], sep_fn.inputs["Vector"])
    rmp_fd = nt_f.nodes.new("ShaderNodeMapRange")
    rmp_fd.inputs["From Min"].default_value = 0.38; rmp_fd.inputs["From Max"].default_value = 0.86
    rmp_fd.clamp = True
    nt_f.links.new(sep_fn.outputs["Z"], rmp_fd.inputs["Value"])
    mix_fc = nt_f.nodes.new("ShaderNodeMix"); mix_fc.data_type = "RGBA"
    mix_fc.inputs[6].default_value = (0.86, 0.90, 0.95, 1.0)  # bright gleaming silver flanks & belly
    mix_fc.inputs[7].default_value = (0.14, 0.22, 0.32, 1.0)  # dark iridescent blue-slate dorsal spine
    nt_f.links.new(rmp_fd.outputs["Result"], mix_fc.inputs["Factor"])
    nt_f.links.new(mix_fc.outputs[2], bs_f.inputs["Base Color"])
    bs_f.inputs["Metallic"].default_value = 0.86
    bs_f.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bs_f.inputs:
        bs_f.inputs["Coat Weight"].default_value = 1.0
        bs_f.inputs["Coat Roughness"].default_value = 0.015
    tc_f = nt_f.nodes.new("ShaderNodeTexCoord")
    vor_f = nt_f.nodes.new("ShaderNodeTexVoronoi"); vor_f.inputs["Scale"].default_value = 280.0
    nt_f.links.new(tc_f.outputs["Object"], vor_f.inputs["Vector"])
    bmp_f = nt_f.nodes.new("ShaderNodeBump"); bmp_f.inputs["Strength"].default_value = 0.18; bmp_f.inputs["Distance"].default_value = 0.0012
    nt_f.links.new(vor_f.outputs["Distance"], bmp_f.inputs["Height"])
    nt_f.links.new(bmp_f.outputs["Normal"], bs_f.inputs["Normal"])
    mats["fish_silver"] = m_fs
    mats["fish_dorsal"] = bkit.make_simple_pbr(
        f"{AREA}_fish_dorsal", (0.18, 0.26, 0.36), rough=0.12, metallic=0.84, coat=1.0
    )
    mats["fish_eye"] = bkit.make_simple_pbr(f"{AREA}_fish_eye", (0.010, 0.012, 0.016), rough=0.04, coat=1.0)
    m_ice = bpy.data.materials.new(f"{AREA}_crushed_ice")
    nt_i = m_ice.node_tree
    bs_i = nt_i.nodes["Principled BSDF"]
    bs_i.inputs["Base Color"].default_value = (0.88, 0.95, 1.0, 1.0)
    bs_i.inputs["Roughness"].default_value = 0.07
    bs_i.inputs["IOR"].default_value = 1.31
    if "Transmission Weight" in bs_i.inputs:
        bs_i.inputs["Transmission Weight"].default_value = 0.88
    if "Coat Weight" in bs_i.inputs:
        bs_i.inputs["Coat Weight"].default_value = 1.0
        bs_i.inputs["Coat Roughness"].default_value = 0.015
    mats["crushed_ice"] = m_ice
    mats["bamboo_steamer"] = bkit.make_simple_pbr(f"{AREA}_bamboo_steamer", hex_lin("#9A7844"), rough=0.68, coat=0.15)
    mats["bucket_red"] = bkit.make_simple_pbr(f"{AREA}_bucket_red", hex_lin("#A8221A"), rough=0.36, coat=0.45)
    mats["gas_blue"] = bkit.make_simple_pbr(f"{AREA}_gas_blue", hex_lin("#245886"), rough=0.40, metallic=0.42, coat=0.42)
    mats["apron_cloth"] = bkit.make_simple_pbr(f"{AREA}_apron_cloth", hex_lin("#202630"), rough=0.68, coat=0.18)
    mats["paper_cup"] = bkit.make_simple_pbr(f"{AREA}_paper_cup", hex_lin("#DDD6C8"), rough=0.64)
    mats["wood_cart"] = bkit.make_simple_pbr(f"{AREA}_wood_cart", hex_lin("#4C321E"), rough=0.62, coat=0.28)
    mats["ember_charcoal"] = bkit.make_simple_pbr(
        f"{AREA}_ember_charcoal", (0.95, 0.28, 0.04), rough=0.75,
        emit=(1.0, 0.34, 0.04), emit_strength=14.0
    )
    mats["chestnut_dark"] = bkit.make_simple_pbr(f"{AREA}_chestnut_dark", hex_lin("#32180E"), rough=0.26, coat=0.68)

    # Soft warm backlit hawker steam wisp (uses Alpha + procedural radial UV vignette so ZERO square card edges!)
    m_st = bpy.data.materials.new(f"{AREA}_hawker_steam")
    nt = m_st.node_tree; nt.nodes.clear()
    out_st = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_st = nt.nodes.new("ShaderNodeMixShader")
    tr_st = nt.nodes.new("ShaderNodeBsdfTransparent")
    em_st = nt.nodes.new("ShaderNodeEmission")
    em_st.inputs["Color"].default_value = (1.0, 0.84, 0.62, 1.0)
    em_st.inputs["Strength"].default_value = 0.38

    tc_st = nt.nodes.new("ShaderNodeTexCoord")
    ti_st = nt.nodes.new("ShaderNodeTexImage")
    ti_st.image = bkit._load_img(os.path.join(TEX_DIR, "steam_wisp.png"), "Non-Color")
    ti_st.extension = "CLIP"
    nt.links.new(tc_st.outputs["UV"], ti_st.inputs["Vector"])

    # Soft radial UV falloff mask from center (0.5, 0.5) so edges fade smoothly to 0.0
    sub_uv = nt.nodes.new("ShaderNodeVectorMath")
    sub_uv.operation = "DISTANCE"
    sub_uv.inputs[1].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tc_st.outputs["UV"], sub_uv.inputs[0])
    rmp_rad = nt.nodes.new("ShaderNodeMapRange")
    rmp_rad.inputs["From Min"].default_value = 0.10
    rmp_rad.inputs["From Max"].default_value = 0.46
    rmp_rad.inputs["To Min"].default_value = 1.0
    rmp_rad.inputs["To Max"].default_value = 0.0
    rmp_rad.clamp = True
    nt.links.new(sub_uv.outputs["Value"], rmp_rad.inputs["Value"])

    # Procedural wisp noise * radial mask * texture color/alpha so it looks like genuine curling steam!
    ns_st = nt.nodes.new("ShaderNodeTexNoise")
    ns_st.inputs["Scale"].default_value = 5.5
    ns_st.inputs["Detail"].default_value = 6.0
    ns_st.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc_st.outputs["UV"], ns_st.inputs["Vector"])

    mul_1 = nt.nodes.new("ShaderNodeMath")
    mul_1.operation = "MULTIPLY"
    nt.links.new(ti_st.outputs["Color"], mul_1.inputs[0])
    nt.links.new(ti_st.outputs["Alpha"], mul_1.inputs[1])

    mul_2 = nt.nodes.new("ShaderNodeMath")
    mul_2.operation = "MULTIPLY"
    nt.links.new(mul_1.outputs["Value"], mul_2.inputs[0])
    nt.links.new(rmp_rad.outputs["Result"], mul_2.inputs[1])

    mul_3 = nt.nodes.new("ShaderNodeMath")
    mul_3.operation = "MULTIPLY"
    nt.links.new(mul_2.outputs["Value"], mul_3.inputs[0])
    nt.links.new(ns_st.outputs["Fac"], mul_3.inputs[1])

    mul_4 = nt.nodes.new("ShaderNodeMath")
    mul_4.operation = "MULTIPLY"
    mul_4.inputs[1].default_value = 0.14
    mul_4.use_clamp = True
    nt.links.new(mul_3.outputs["Value"], mul_4.inputs[0])

    nt.links.new(mul_4.outputs["Value"], mix_st.inputs["Fac"])
    nt.links.new(tr_st.outputs["BSDF"], mix_st.inputs[1])
    nt.links.new(em_st.outputs["Emission"], mix_st.inputs[2])
    nt.links.new(mix_st.outputs["Shader"], out_st.inputs["Surface"])
    mats["hawker_steam"] = m_st

    # Heavily distressed wet-market EPS foam seafood boxes (muted Value 0.52-0.72, heavy wet bottom-edge grime,
    # brownish-grey water stains, scuffed corners & EPS polystyrene bead texture — NOT pristine showroom white!)
    m_fb = bpy.data.materials.new(f"{AREA}_foam_box_base")
    nt = m_fb.node_tree
    bs = nt.nodes["Principled BSDF"]
    tc_fb = nt.nodes.new("ShaderNodeTexCoord")
    sep_fb = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_fb.outputs["Object"], sep_fb.inputs["Vector"])
    ns_fb = nt.nodes.new("ShaderNodeTexNoise")
    ns_fb.inputs["Scale"].default_value = 9.5
    ns_fb.inputs["Detail"].default_value = 9.0
    ns_fb.inputs["Roughness"].default_value = 0.74
    nt.links.new(tc_fb.outputs["Object"], ns_fb.inputs["Vector"])
    # Heavy wet bottom-edge capillary grime rising up bottom ~13cm of every crate
    rmp_fbz = nt.nodes.new("ShaderNodeMapRange")
    rmp_fbz.inputs["From Min"].default_value = 0.0
    rmp_fbz.inputs["From Max"].default_value = 0.135
    rmp_fbz.inputs["To Min"].default_value = 0.90
    rmp_fbz.inputs["To Max"].default_value = 0.16
    rmp_fbz.clamp = True
    nt.links.new(sep_fb.outputs["Z"], rmp_fbz.inputs["Value"])
    mul_fbg = nt.nodes.new("ShaderNodeMath"); mul_fbg.operation = "MULTIPLY"; mul_fbg.use_clamp = True
    nt.links.new(rmp_fbz.outputs["Result"], mul_fbg.inputs[0])
    rmp_fbn = nt.nodes.new("ShaderNodeMapRange")
    rmp_fbn.inputs["From Min"].default_value = 0.25; rmp_fbn.inputs["From Max"].default_value = 0.78
    rmp_fbn.inputs["To Min"].default_value = 0.35; rmp_fbn.inputs["To Max"].default_value = 1.0
    rmp_fbn.clamp = True
    nt.links.new(ns_fb.outputs["Fac"], rmp_fbn.inputs["Value"])
    nt.links.new(rmp_fbn.outputs["Result"], mul_fbg.inputs[1])
    mix_fbc = nt.nodes.new("ShaderNodeMix"); mix_fbc.data_type = "RGBA"
    mix_fbc.inputs[6].default_value = (*hex_lin("#948B7B"), 1.0)  # muted weathered damp EPS (~Value 0.58)
    mix_fbc.inputs[7].default_value = (*hex_lin("#241C14"), 1.0)  # heavy brownish-grey wet grime & scuffed dirt
    nt.links.new(mul_fbg.outputs["Value"], mix_fbc.inputs["Factor"])
    nt.links.new(mix_fbc.outputs[2], bs.inputs["Base Color"])
    rmp_fbr = nt.nodes.new("ShaderNodeMapRange")
    rmp_fbr.inputs["To Min"].default_value = 0.74; rmp_fbr.inputs["To Max"].default_value = 0.90
    rmp_fbr.clamp = True
    nt.links.new(mul_fbg.outputs["Value"], rmp_fbr.inputs["Value"])
    nt.links.new(rmp_fbr.outputs["Result"], bs.inputs["Roughness"])
    if "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = 0.22
        bs.inputs["Coat Roughness"].default_value = 0.24
    vor_fb = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_fb.inputs["Scale"].default_value = 148.0
    nt.links.new(tc_fb.outputs["Object"], vor_fb.inputs["Vector"])
    bmp_fb = nt.nodes.new("ShaderNodeBump")
    bmp_fb.inputs["Strength"].default_value = 0.26
    bmp_fb.inputs["Distance"].default_value = 0.0026
    nt.links.new(vor_fb.outputs["Distance"], bmp_fb.inputs["Height"])
    nt.links.new(bmp_fb.outputs["Normal"], bs.inputs["Normal"])
    mats["foam_box_base"] = m_fb

    # Worn weathered amber packing tape strips wrapping foam seafood crate seams
    mats["packing_tape"] = bkit.make_simple_pbr(
        f"{AREA}_packing_tape", hex_lin("#AA7A20"), rough=0.28, coat=0.58
    )

    def _make_distressed_foam_label_mat(fkey, fname):
        m = bpy.data.materials.new(f"{AREA}_{fkey}")
        nt_fl = m.node_tree; bs_fl = nt_fl.nodes["Principled BSDF"]
        ti_fl = nt_fl.nodes.new("ShaderNodeTexImage")
        ti_fl.image = bkit._load_img(os.path.join(TEX_DIR, fname), "sRGB")
        tc_fl = nt_fl.nodes.new("ShaderNodeTexCoord")
        ns_fl = nt_fl.nodes.new("ShaderNodeTexNoise")
        ns_fl.inputs["Scale"].default_value = 10.0; ns_fl.inputs["Detail"].default_value = 8.0
        nt_fl.links.new(tc_fl.outputs["Object"], ns_fl.inputs["Vector"])
        # Extra organic brownish-grey damp stain multiplier so stencil faces match battered EPS body!
        rmp_fl = nt_fl.nodes.new("ShaderNodeMapRange")
        rmp_fl.inputs["From Min"].default_value = 0.28; rmp_fl.inputs["From Max"].default_value = 0.78
        rmp_fl.inputs["To Min"].default_value = 0.0; rmp_fl.inputs["To Max"].default_value = 0.34
        rmp_fl.clamp = True
        nt_fl.links.new(ns_fl.outputs["Fac"], rmp_fl.inputs["Value"])
        mix_fl = nt_fl.nodes.new("ShaderNodeMix"); mix_fl.data_type = "RGBA"
        mix_fl.inputs[7].default_value = (*hex_lin("#2A2218"), 1.0)
        nt_fl.links.new(rmp_fl.outputs["Result"], mix_fl.inputs["Factor"])
        nt_fl.links.new(ti_fl.outputs["Color"], mix_fl.inputs[6])
        nt_fl.links.new(mix_fl.outputs[2], bs_fl.inputs["Base Color"])
        bs_fl.inputs["Roughness"].default_value = 0.76
        if "Coat Weight" in bs_fl.inputs:
            bs_fl.inputs["Coat Weight"].default_value = 0.20
            bs_fl.inputs["Coat Roughness"].default_value = 0.24
        vor_fl = nt_fl.nodes.new("ShaderNodeTexVoronoi"); vor_fl.inputs["Scale"].default_value = 148.0
        nt_fl.links.new(tc_fl.outputs["Object"], vor_fl.inputs["Vector"])
        bmp_fl = nt_fl.nodes.new("ShaderNodeBump"); bmp_fl.inputs["Strength"].default_value = 0.20; bmp_fl.inputs["Distance"].default_value = 0.0022
        nt_fl.links.new(vor_fl.outputs["Distance"], bmp_fl.inputs["Height"])
        nt_fl.links.new(bmp_fl.outputs["Normal"], bs_fl.inputs["Normal"])
        return m

    for fkey, fname in (
        ("foam_seafood", "hk_foam_box_label.png"),
        ("foam_shrimp", "hk_foam_box_shrimp.png"),
        ("foam_lobster", "hk_foam_box_lobster.png"),
        ("foam_garoupa", "hk_foam_box_garoupa.png"),
    ):
        mats[fkey] = _make_distressed_foam_label_mat(fkey, fname)

    # HK Red-Roof Cream Public Light Bus ('旺角 小巴') materials — authentic cream/red rain grime + crisp stencil readability!
    mats["minibus_cream"] = make_weathered_bus_paint(
        "minibus_cream", "#DDD0A8", metallic=0.08, rough_lo=0.22, rough_hi=0.48,
        coat=0.86, coat_rough=0.08, skirt_grime=0.56
    )
    mats["minibus_red"] = make_weathered_bus_paint(
        "minibus_red", "#A81E1E", metallic=0.14, rough_lo=0.20, rough_hi=0.42,
        coat=0.90, coat_rough=0.06, skirt_grime=0.34
    )
    mats["minibus_ceil_dim"] = bkit.make_simple_pbr(
        f"{AREA}_minibus_ceil_dim", (0.95, 0.85, 0.65), rough=0.30,
        emit=(1.0, 0.82, 0.50), emit_strength=1.65
    )
    mats["minibus_stripe_grn"] = bkit.make_simple_pbr(f"{AREA}_minibus_stripe_grn", hex_lin("#1A663B"), rough=0.30, coat=0.72)
    m_mbr = bpy.data.materials.new(f"{AREA}_minibus_route")
    nt = m_mbr.node_tree
    bs = nt.nodes["Principled BSDF"]
    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, "hk_minibus_route.png"), "sRGB")
    nt.links.new(ti.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(ti.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 16.0
    bs.inputs["Roughness"].default_value = 0.14
    mats["minibus_route"] = m_mbr
    mats["minibus_stencil"] = make_alpha_decal("minibus_stencil", "hk_minibus_stencil.png", rough=0.32, coat=0.60, emit_s=0.16)

    # Delivery Scooter materials
    mats["scooter_red"] = make_wet_car_paint("scooter_red", hex_lin("#781A1C"), metallic=0.30, rough=0.26, coat=0.82, coat_rough=0.10)
    mats["scooter_navy"] = make_wet_car_paint("scooter_navy", hex_lin("#222E3E"), metallic=0.36, rough=0.28, coat=0.78, coat_rough=0.10)
    mats["thermal_silver"] = bkit.make_simple_pbr(f"{AREA}_thermal_silver", hex_lin("#9BA2A8"), rough=0.32, metallic=0.82, coat=0.45)

    return mats


def _ensure_right_side_sign_textures():
    """Creates 4 authentic weathered backlit HK shopfront acrylic lightbox textures for Shot 05's right sidewalk."""
    files = [f"hk_rside_sign_{i}.png" for i in range(4)]
    if all(os.path.isfile(os.path.join(TEX_DIR, f)) for f in files):
        return
    py_code = r"""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont

tex_dir = os.environ["TEX_DIR"]
f_serif = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
f_sans = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def lfont(p, sz):
    try: return ImageFont.truetype(p, sz, index=4)
    except Exception: return ImageFont.truetype(p, sz, index=0)

specs = [
    ("hk_rside_sign_0.png", (232, 212, 168), (156, 26, 20), (34, 40, 48), "五金電器", "HARDWARE & ELEC"),
    ("hk_rside_sign_1.png", (228, 220, 186), (18, 92, 52),  (124, 34, 24), "茶居點心", "DIM SUM TEA HOUSE"),
    ("hk_rside_sign_2.png", (218, 224, 204), (24, 58, 118), (42, 46, 52), "乾濕洗衣", "LAUNDRY & PRESS"),
    ("hk_rside_sign_3.png", (236, 206, 152), (144, 24, 22), (24, 72, 44), "士多辦館", "PROVISION STORE"),
]
W, H = 1024, 384
rng = np.random.default_rng(305)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = xx / W, yy / H
vign = np.clip(np.minimum(u, 1 - u) * 9.0, 0.34, 1.0) * np.clip(np.minimum(v, 1 - v) * 6.5, 0.30, 1.0)
tubes = 0.76 + 0.24 * (np.exp(-((v - 0.30) / 0.17) ** 2) + np.exp(-((v - 0.72) / 0.17) ** 2))
for idx, (fn, bg, c_zh, c_en, zh, en) in enumerate(specs):
    n = np.asarray(Image.fromarray((rng.random((24, 64)) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    arr = np.zeros((H, W, 3), dtype=np.float32)
    for c in range(3):
        arr[..., c] = bg[c] * (0.78 + 0.24 * n) * vign * tubes
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    dr.rectangle((14, 14, W - 14, H - 14), outline=c_zh, width=6)
    fz = lfont(f_serif, 156); fe = lfont(f_sans, 56)
    bbz = dr.textbbox((0, 0), zh, font=fz)
    dr.text(((W - (bbz[2] - bbz[0])) // 2 - bbz[0], int(H * 0.36) - (bbz[3] - bbz[1]) // 2 - bbz[1]), zh, font=fz, fill=c_zh)
    bbe = dr.textbbox((0, 0), en, font=fe)
    dr.text(((W - (bbe[2] - bbe[0])) // 2 - bbe[0], int(H * 0.79) - (bbe[3] - bbe[1]) // 2 - bbe[1]), en, font=fe, fill=c_en)
    img.save(os.path.join(tex_dir, fn))
"""
    env = os.environ.copy()
    env["TEX_DIR"] = TEX_DIR
    subprocess.run(["python3", "-c", py_code], env=env, check=True)


# ==============================================================================
# 1. SCULPTED HERO HONG KONG TOYOTA CROWN COMFORT TAXI (L=4.68, W=1.72, H=1.50)
# ==============================================================================
def _make_thin_glass_pane(name, col, pts4, thickness, mat, parent, center_ref=(0.0, 0.0, 1.05)):
    """Builds a clean single-sided outward-oriented thin automotive glass quad pane so Cycles
    transmissive glass (IOR 1.50, Transmission 0.72, Coat 1.0) reflects brightly on entry and
    exits cleanly via Backfacing transparency with ZERO total-internal-reflection dark artifacts."""
    bm = bmesh.new()
    v0 = [bm.verts.new(p) for p in pts4]
    f = bm.faces.new(v0)
    f.normal_update()
    # Explicitly orient face normal OUTWARD away from vehicle cabin interior center_ref
    fc = f.calc_center_median()
    if f.normal.dot(fc - Vector(center_ref)) < 0.0:
        f.normal_flip()
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me); bm.free()
    add_uv_box(me, scale=1.0)
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    col.objects.link(o); o.parent = parent
    return o


def _get_wheel_template_meshes(mats, sy, wheel_r=0.315, wheel_w=0.205):
    """Builds and caches ONE shared tire mesh + ONE merged multi-material rotating hub mesh per (sy, r, w)."""
    tire_key = ("tire", round(wheel_r, 4), round(wheel_w, 4))
    me_t = _WHEEL_MESH_CACHE.get(tire_key)
    if me_t is None:
        segs = 72
        hw = wheel_w * 0.5
        rim_r = wheel_r * 0.60
        t_prof = [
            (-hw * 0.84, rim_r),
            (-hw * 0.98, rim_r + 0.030),
            (-hw * 1.03, rim_r + 0.068),
            (-hw * 0.96, wheel_r - 0.018),
            (-hw * 0.78, wheel_r),
            (0.0,        wheel_r + 0.003),
            (+hw * 0.78, wheel_r),
            (+hw * 0.96, wheel_r - 0.018),
            (+hw * 1.03, rim_r + 0.068),
            (+hw * 0.98, rim_r + 0.030),
            (+hw * 0.84, rim_r),
        ]
        bm = bmesh.new()
        rings = []
        for py, pr in t_prof:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((pr * math.cos(a), py, max(-wheel_r, (pr + .009 * (pr / wheel_r) ** 6) * math.sin(a)))))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for s in range(segs):
                s2 = (s + 1) % segs
                bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me_t = bpy.data.meshes.new(f"{AREA}_tpl_wheel_tire_me")
        bm.to_mesh(me_t); bm.free()
        add_uv_box(me_t, scale=2.0)
        me_t.materials.append(mats["tire"])
        me_t.polygons.foreach_set("use_smooth", [True] * len(me_t.polygons))
        me_t.update()
        _WHEEL_MESH_CACHE[tire_key] = me_t

    hub_key = ("hub", int(math.copysign(1, sy)), round(wheel_r, 4), round(wheel_w, 4))
    me_hub = _WHEEL_MESH_CACHE.get(hub_key)
    if me_hub is None:
        tmp_col = bpy.data.collections.new("_tmp_wheel_tpl")
        bpy.context.scene.collection.children.link(tmp_col)
        tmp_objs = []
        hw = wheel_w * 0.5
        rim_r = wheel_r * 0.60
        sy_s = 1.0 if sy > 0 else -1.0

        tmp_objs.append(fast_cyl("_tw_barrel", tmp_col, (0, -sy_s * 0.010, 0), rim_r * 0.96, wheel_w * 0.56, mats["interior_dark"], rot=(math.pi * 0.5, 0, 0), verts=24))
        tmp_objs.append(fast_cyl("_tw_disc", tmp_col, (0, sy_s * 0.016, 0), rim_r * 0.78, 0.020, mats["brake_disc"], rot=(math.pi * 0.5, 0, 0), verts=20))
        tmp_objs.append(fast_box("_tw_calip", tmp_col, 0.08, 0.155, sy_s * 0.002, sy_s * 0.040, -0.055, 0.065, mats["dark_iron"], bevel=0.006))

        bm_r = bmesh.new()
        y_out = sy_s * (hw * 0.84)
        y_in = sy_s * (hw * 0.52)
        r_prof = [
            (y_in,                 rim_r * 0.88),
            (y_out - sy_s * 0.004, rim_r * 1.000),
            (y_out + sy_s * 0.014, rim_r * 0.966),
            (y_out + sy_s * 0.007, rim_r * 0.892),
            (y_out - sy_s * 0.015, rim_r * 0.858),
            (y_out - sy_s * 0.018, rim_r * 0.720),
            (y_out - sy_s * 0.004, rim_r * 0.675),
            (y_out - sy_s * 0.018, rim_r * 0.450),
            (y_out - sy_s * 0.005, rim_r * 0.285),
            (y_out + sy_s * 0.007, rim_r * 0.165),
            (y_out + sy_s * 0.010, rim_r * 0.020),
        ]
        rrings = []
        for py, pr in r_prof:
            rr = [bm_r.verts.new((pr * math.cos(2 * math.pi * s / 56), py, pr * math.sin(2 * math.pi * s / 56))) for s in range(56)]
            rrings.append(rr)
        for i in range(len(rrings) - 1):
            for s in range(56):
                s2 = (s + 1) % 56
                bm_r.faces.new((rrings[i][s], rrings[i][s2], rrings[i + 1][s2], rrings[i + 1][s]))
        bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
        me_r = bpy.data.meshes.new("_tw_rim_me")
        bm_r.to_mesh(me_r); bm_r.free()
        o_r = bpy.data.objects.new("_tw_rim", me_r)
        o_r.data.materials.append(mats["hubcap_silver"])
        set_smooth(o_r); tmp_col.objects.link(o_r); tmp_objs.append(o_r)

        bm_sl = bmesh.new()
        bm_sp = bmesh.new()
        for k in range(10):
            ang = 2.0 * math.pi * k / 10.0
            a_lo = ang - 0.145
            a_hi = ang + 0.145
            r_s0, r_s1 = rim_r * 0.722, rim_r * 0.872
            pts_sl = [
                (r_s0 * math.cos(a_lo), y_out - sy_s * 0.012, r_s0 * math.sin(a_lo)),
                (r_s0 * math.cos(a_hi), y_out - sy_s * 0.012, r_s0 * math.sin(a_hi)),
                (r_s1 * math.cos(a_hi), y_out - sy_s * 0.008, r_s1 * math.sin(a_hi)),
                (r_s1 * math.cos(a_lo), y_out - sy_s * 0.008, r_s1 * math.sin(a_lo)),
            ]
            v_s = [bm_sl.verts.new(p) for p in pts_sl]
            bm_sl.faces.new(v_s if sy_s > 0 else v_s[::-1])

            ang_sp = ang + math.pi / 10.0
            ca_s, sa_s = math.cos(ang_sp), math.sin(ang_sp)
            tx_s, tz_s = -sa_s, ca_s
            r_in_s, r_out_s = rim_r * 0.655, rim_r * 0.905
            hw_sp = 0.0115
            y_sp_b = y_out - sy_s * 0.014
            y_sp_f = y_out + sy_s * 0.0055
            v_box = [
                bm_sp.verts.new((r_in_s * ca_s - hw_sp * tx_s,  y_sp_b, r_in_s * sa_s - hw_sp * tz_s)),
                bm_sp.verts.new((r_in_s * ca_s + hw_sp * tx_s,  y_sp_b, r_in_s * sa_s + hw_sp * tz_s)),
                bm_sp.verts.new((r_out_s * ca_s + hw_sp * tx_s, y_sp_b, r_out_s * sa_s + hw_sp * tz_s)),
                bm_sp.verts.new((r_out_s * ca_s - hw_sp * tx_s, y_sp_b, r_out_s * sa_s - hw_sp * tz_s)),
                bm_sp.verts.new((r_in_s * ca_s - hw_sp * 0.78 * tx_s,  y_sp_f, r_in_s * sa_s - hw_sp * 0.78 * tz_s)),
                bm_sp.verts.new((r_in_s * ca_s + hw_sp * 0.78 * tx_s,  y_sp_f, r_in_s * sa_s + hw_sp * 0.78 * tz_s)),
                bm_sp.verts.new((r_out_s * ca_s + hw_sp * 0.78 * tx_s, y_sp_f, r_out_s * sa_s + hw_sp * 0.78 * tz_s)),
                bm_sp.verts.new((r_out_s * ca_s - hw_sp * 0.78 * tx_s, y_sp_f, r_out_s * sa_s - hw_sp * 0.78 * tz_s)),
            ]
            for qf in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm_sp.faces.new([v_box[idx] for idx in qf])
        bmesh.ops.recalc_face_normals(bm_sl, faces=bm_sl.faces)
        me_sl = bpy.data.meshes.new("_tw_slots_me")
        bm_sl.to_mesh(me_sl); bm_sl.free()
        o_sl = bpy.data.objects.new("_tw_slots", me_sl)
        o_sl.data.materials.append(mats["interior_dark"])
        tmp_col.objects.link(o_sl); tmp_objs.append(o_sl)

        bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
        me_sp = bpy.data.meshes.new("_tw_spokes_me")
        bm_sp.to_mesh(me_sp); bm_sp.free()
        o_sp = bpy.data.objects.new("_tw_spokes", me_sp)
        o_sp.data.materials.append(mats["hubcap_silver"])
        set_smooth(o_sp); tmp_col.objects.link(o_sp); tmp_objs.append(o_sp)

        for lk in range(5):
            la = 2.0 * math.pi * lk / 5.0
            lx, lz = rim_r * 0.365 * math.cos(la), rim_r * 0.365 * math.sin(la)
            tmp_objs.append(fast_cyl(f"_tw_lugw_{lk}", tmp_col, (lx, y_out - sy_s * 0.0155, lz), 0.0135, 0.008, mats["interior_dark"], rot=(math.pi * 0.5, 0, 0), verts=12))
            tmp_objs.append(fast_cyl(f"_tw_lug_{lk}", tmp_col, (lx, y_out - sy_s * 0.009, lz), 0.0080, 0.014, mats["chrome_bright"], rot=(math.pi * 0.5, 0, 0), verts=6))
        hub = fast_cyl("_tw_hub", tmp_col, (0, y_out + sy_s * 0.007, 0), rim_r * 0.22, 0.012, mats["hubcap_silver"], rot=(math.pi * 0.5, 0, 0), verts=24, bevel=0.003)
        set_smooth(hub); tmp_objs.append(hub)
        tmp_objs.append(fast_cyl("_tw_hub_ring", tmp_col, (0, y_out + sy_s * 0.012, 0), rim_r * 0.14, 0.004, mats["chrome_bright"], rot=(math.pi * 0.5, 0, 0), verts=20))

        me_hub = _merge_objs_to_multimat_mesh(tmp_objs, f"{AREA}_tpl_wheel_hub_{'R' if sy_s > 0 else 'L'}_me")
        for o in tmp_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.context.scene.collection.children.unlink(tmp_col)
        bpy.data.collections.remove(tmp_col)
        _WHEEL_MESH_CACHE[hub_key] = me_hub

    return me_t, me_hub


def _make_sculpted_wheel(col, mats, prefix, loc, sy, wheel_r=0.315, wheel_w=0.205, parent=None):
    """Instances shared 630mm tire mesh (stationary contact patch) + shared merged multi-material rotating hub mesh."""
    me_t, me_hub = _get_wheel_template_meshes(mats, sy, wheel_r=wheel_r, wheel_w=wheel_w)
    o_t = bpy.data.objects.new(f"{prefix}_tire", me_t)
    o_t.location = loc
    col.objects.link(o_t)
    if parent:
        o_t.parent = parent

    o_hub = bpy.data.objects.new(f"{prefix}_hub", me_hub)
    o_hub.location = loc
    col.objects.link(o_hub)
    if parent:
        o_hub.parent = parent
    return o_hub


def _weighted_finish(obj, bevel=0):
    set_smooth(obj)
    if bevel:
        mod = obj.modifiers.new("Rolled panel edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = 'ANGLE'
        mod.angle_limit = .61
        mod.harden_normals = True
    norm = obj.modifiers.new("Panel normals","WEIGHTED_NORMAL")
    norm.keep_sharp = True
    norm.weight = 32


def _lamp_surface(col, root, name, mat, direction, x, y, z, w, h, depth, wrap=0):
    """Quadratic dish or convex polycarbonate cover with rounded rectangular rim."""
    n = 48
    verts = [(direction*x, y, z)]
    faces = []
    for j in range(1,10):
        r = j/9
        for k in range(n):
            a = math.tau*k/n
            u,v = (math.copysign(abs(t)**.35,t) for t in (math.cos(a),math.sin(a)))
            dx = depth*r*r - wrap*((1+math.copysign(1,y)*r*u)*.5)**2
            verts.append((direction*(x+dx), y+.5*w*r*u,z+.5*h*r*v))
            b = 1+(j-1)*n
            k2 = (k+1)%n
            f = (0,b+k,b+k2) if j==1 else (b+k-n,b+k,b+k2,b+k2-n)
            faces.append(f if direction>0 else f[::-1])
    me = bpy.data.meshes.new(name+"_me")
    me.from_pydata(verts,[],faces)
    me.materials.append(mat)
    obj = bpy.data.objects.new(name,me)
    col.objects.link(obj)
    obj.parent = root
    set_smooth(obj)
    return obj


def _vehicle_practical(col, root, name, side, brake=False, beam_energy=280.0):
    ld = bpy.data.lights.new(name, "AREA" if brake else "SPOT")
    if brake:
        ld.energy = 9.0
        ld.color = (1.0, 0.014, 0.004)
        ld.shape = 'RECTANGLE'
        ld.size, ld.size_y = 0.38, 0.08
        ld.spread = math.radians(65.0)
        pos, aim = (-2.34, side * 0.56, 0.618), (-1, side * 0.045, -0.46)
    else:
        ld.energy = beam_energy
        ld.use_temperature = True
        ld.temperature = 3400
        ld.shadow_soft_size = 0.075
        ld.spot_size, ld.spot_blend = math.radians(56.0), 0.72
        pos, aim = (2.34, side * 0.588, 0.645), (1.0, 0.04 * side, -0.21)
    obj = bpy.data.objects.new(name, ld)
    obj.location = pos
    obj.rotation_euler = Vector(aim).to_track_quat('-Z', 'Y').to_euler()
    obj.visible_camera = False
    obj.visible_glossy = True
    col.objects.link(obj)
    obj.parent = root


def _taxi_optics_template(col, mats, root, opaque_objs, brake_int_objs, tail_int_objs, lenses_front, lenses_rear_brake, lenses_rear_tail):
    """Builds Crown Comfort headlamp & recessed 6-cell jewel-like taillight optics into template buckets:
    - Enlarged +12% fluted headlamps with full 4-sided gleaming chrome bezels (Shot 01 KF 3627!)
    - Deepened recessed black rubber gasket frame + 6-cell dark divider grid around fluted translucent
      ruby/amber taillight lenses (Shot 05 LD 7281!)"""
    for sy in (-1, 1):
        pre = f"_tpl_tx_{sy}_"
        def housing(n, x0, x1, y0, y1, z0, z1):
            obj = fast_box(pre + n, col, x0, x1, sy * y0, sy * y1, z0, z1, mats["lamp_housing"], bevel=0.010)
            _weighted_finish(obj)
            obj.parent = root
            opaque_objs.append(obj)
            return obj

        def add_op(obj):
            obj.parent = root
            opaque_objs.append(obj)
            return obj

        # 1. Enlarged (+12%) Front Recessed Fluted Parabolic Headlamps + 4-Sided Chrome Bezels + Corner Indicators
        housing("head_bezel", 2.175, 2.290, 0.415, 0.765, 0.532, 0.764)
        housing("corner_bezel", 2.155, 2.268, 0.755, 0.842, 0.544, 0.750)
        # Crisp 4-sided gleaming chrome headlamp surround framing the enlarged recessed fluted glass
        add_op(fast_box(pre + "hl_chr_t", col, 2.280, 2.298, sy * 0.416, sy * 0.764, 0.756, 0.766, mats["chrome_bright"], bevel=0.002))
        add_op(fast_box(pre + "hl_chr_b", col, 2.280, 2.298, sy * 0.416, sy * 0.764, 0.530, 0.540, mats["chrome_bright"], bevel=0.002))
        add_op(fast_box(pre + "hl_chr_i", col, 2.280, 2.298, sy * 0.414, sy * 0.424, 0.532, 0.764, mats["chrome_bright"], bevel=0.002))
        add_op(fast_box(pre + "hl_chr_o", col, 2.280, 2.298, sy * 0.756, sy * 0.766, 0.532, 0.764, mats["chrome_bright"], bevel=0.002))
        # Deep recessed chrome parabolic reflector bowl + glowing 3400K incandescent filament core
        opaque_objs.append(_lamp_surface(col, root, pre + "parabolic", mats["lamp_reflector_hl"], 1, 2.248, sy * 0.590, 0.648, 0.312, 0.196, 0.040))
        add_op(fast_cyl(
            pre + "filament", col, (2.275, sy * 0.590, 0.648), 0.022, 0.026, mats["bulb_warm_core"],
            rot=(0, math.pi / 2, 0), verts=24, bevel=0.005
        ))
        # Individual front fluted lenses (kept unmerged so Generated coords center cleanly on each lamp!)
        o_hl = _lamp_surface(col, root, pre + "halogen", mats["lens_headlight_clear"], 1, 2.298, sy * 0.590, 0.648, 0.318, 0.200, -0.010)
        o_ind = _lamp_surface(col, root, pre + "indicator", mats["lens_amber_front"], 1, 2.300, sy * 0.802, 0.648, 0.112, 0.174, -0.008, 0.105)
        lenses_front.append((f"{sy}_halogen", o_hl))
        lenses_front.append((f"{sy}_indicator", o_ind))

        # 2. Deepened Recessed Multi-Chamber 6-Cell Jewel-Like Crown Comfort Taillights (Shot 05 LD 7281!)
        # Backing housing sits cleanly BEHIND reflectors (-2.248..-2.172) so fluted lenses (-2.295..-2.285) shine 100% unobstructed!
        housing("stop_bezel", -2.248, -2.172, 0.304, 0.816, 0.528, 0.792)
        # Deep proud black rubber outer gasket frame (-2.312..-2.276) casting crisp dark recess around translucent lenses!
        add_op(fast_box(pre + "gask_t", col, -2.312, -2.276, sy * 0.302, sy * 0.818, 0.780, 0.794, mats["rubber_wet"], bevel=0.003))
        add_op(fast_box(pre + "gask_b", col, -2.312, -2.276, sy * 0.302, sy * 0.818, 0.526, 0.540, mats["rubber_wet"], bevel=0.003))
        add_op(fast_box(pre + "gask_i", col, -2.312, -2.276, sy * 0.302, sy * 0.316, 0.526, 0.794, mats["rubber_wet"], bevel=0.003))
        add_op(fast_box(pre + "gask_o", col, -2.312, -2.276, sy * 0.804, sy * 0.818, 0.526, 0.794, mats["rubber_wet"], bevel=0.003))
        # Crisp recessed black 6-cell horizontal + vertical chamber divider grid proud of translucent lenses (matches Gold 05!)
        add_op(fast_box(pre + "div_h",  col, -2.307, -2.250, sy * 0.314, sy * 0.806, 0.654, 0.664, mats["lamp_housing"], bevel=0.0015))
        add_op(fast_box(pre + "div_v1", col, -2.306, -2.250, sy * 0.447, sy * 0.456, 0.538, 0.782, mats["lamp_housing"], bevel=0.0015))
        add_op(fast_box(pre + "div_v2", col, -2.306, -2.250, sy * 0.623, sy * 0.632, 0.538, 0.782, mats["lamp_housing"], bevel=0.0015))
        # Subtle recessed hairline chrome trim accents tucked inside dark rubber gasket
        add_op(fast_box(pre + "chr_t",  col, -2.303, -2.290, sy * 0.316, sy * 0.804, 0.777, 0.781, mats["chrome_bright"]))
        add_op(fast_box(pre + "chr_b",  col, -2.303, -2.290, sy * 0.316, sy * 0.804, 0.539, 0.543, mats["chrome_bright"]))
        add_op(fast_box(pre + "chr_m",  col, -2.308, -2.302, sy * 0.316, sy * 0.804, 0.6575, 0.6605, mats["chrome_bright"]))

        # Upper 3 chambers (common across braking & non-braking) + Lower ruby brake/tail bar (braking vs non-braking!)
        for n, lo, hi, bottom, top, key in (
            ("reverse", 0.318, 0.446, 0.664, 0.776, "lens_clear_fluted"),
            ("upper",   0.457, 0.622, 0.664, 0.776, "lens_red_tail"),
            ("turn",    0.633, 0.802, 0.664, 0.776, "lens_amber_turn"),
        ):
            y_c, z_c = sy * (lo + hi) * 0.5, (bottom + top) * 0.5
            w_ch, h_ch = (hi - lo), (top - bottom)
            reflector = "lamp_reflector" if n == "reverse" else ("lamp_reflector_amber" if n == "turn" else "lamp_reflector_tail")
            opaque_objs.append(_lamp_surface(col, root, pre + n + "_ref", mats[reflector], -1, 2.254, y_c, z_c, w_ch * 0.96, h_ch * 0.94, 0.024))
            if n != "reverse":
                bulb = "bulb_amber_core" if n == "turn" else "bulb_tail_core"
                add_op(fast_box(
                    pre + n + "_filbar", col, -2.276, -2.266,
                    sy * (lo + 0.018), sy * (hi - 0.018), z_c - 0.014, z_c + 0.014,
                    mats[bulb], bevel=0.004
                ))
            # Recessed fluted lens tucked cleanly inside the proud dark gasket (-2.295..-2.285 vs gasket -2.312!)
            lens_o = fast_box(pre + n + "_glass", col, -2.295, -2.285, sy * lo, sy * hi, bottom, top, mats[key], bevel=0.002)
            lens_o.parent = root
            lenses_rear_brake.append((f"{sy}_{n}", lens_o))
            lenses_rear_tail.append((f"{sy}_{n}", lens_o))

        # Lower 3-chamber horizontal ruby brake/tail bar (braking vs non-braking reflector/filament/lens!)
        for bi, (lo, hi) in enumerate(((0.318, 0.446), (0.457, 0.622), (0.633, 0.802))):
            y_c, z_c = sy * (lo + hi) * 0.5, (0.543 + 0.654) * 0.5
            w_ch, h_ch = (hi - lo), (0.654 - 0.543)
            # Braking internals
            o_rb = _lamp_surface(col, root, pre + f"brk{bi}_ref_b", mats["lamp_reflector_red"], -1, 2.254, y_c, z_c, w_ch * 0.96, h_ch * 0.94, 0.024)
            brake_int_objs.append(o_rb)
            o_fb = fast_box(pre + f"brk{bi}_fil_b", col, -2.276, -2.266, sy * (lo + 0.018), sy * (hi - 0.018), z_c - 0.015, z_c + 0.015, mats["bulb_red_core"], bevel=0.004)
            o_fb.parent = root; brake_int_objs.append(o_fb)
            # Non-braking tail internals
            o_rt = _lamp_surface(col, root, pre + f"brk{bi}_ref_t", mats["lamp_reflector_tail"], -1, 2.254, y_c, z_c, w_ch * 0.96, h_ch * 0.94, 0.024)
            tail_int_objs.append(o_rt)
            o_ft = fast_box(pre + f"brk{bi}_fil_t", col, -2.276, -2.266, sy * (lo + 0.018), sy * (hi - 0.018), z_c - 0.014, z_c + 0.014, mats["bulb_tail_core"], bevel=0.004)
            o_ft.parent = root; tail_int_objs.append(o_ft)

        # Single continuous lower ruby fluted glass lens bar behind the proud 6-cell vertical divider grid!
        l_brk = fast_box(pre + "brake_bar_glass_b", col, -2.295, -2.285, sy * 0.318, sy * 0.802, 0.543, 0.654, mats["lens_red_brake"], bevel=0.002)
        l_brk.parent = root
        lenses_rear_brake.append((f"{sy}_brake_bar", l_brk))
        l_tail = fast_box(pre + "brake_bar_glass_t", col, -2.295, -2.285, sy * 0.318, sy * 0.802, 0.543, 0.654, mats["lens_red_tail"], bevel=0.002)
        l_tail.parent = root
        lenses_rear_tail.append((f"{sy}_brake_bar", l_tail))


def _get_taxi_template(mats):
    """Builds and caches ONE shared Crown Comfort YXS10 mesh template (body, silver greenhouse, glass,
    decals, interior, optics) reused by all hero & background taxis via linked o.data sharing!"""
    cached = _TAXI_TEMPLATE_CACHE.get("crown_comfort")
    if cached is not None:
        return cached

    tmp_col = bpy.data.collections.new("_tmp_taxi_tpl")
    bpy.context.scene.collection.children.link(tmp_col)
    root = bpy.data.objects.new("_tpl_taxi_root", None)
    tmp_col.objects.link(root)

    opaque_objs = []
    glass_objs = []
    decals_common_objs = []
    decals_fender5_objs = []
    forhire_left_objs = []
    forhire_right_objs = []
    brake_int_objs = []
    tail_int_objs = []
    lenses_front = []
    lenses_rear_brake = []
    lenses_rear_tail = []
    extra_empties = []

    def add_op(o, parent=root):
        o.parent = parent
        opaque_objs.append(o)
        return o

    wb_half = 1.38
    arch_r = 0.368
    arch_cz = 0.312

    # ------------------------------------------------------------------
    # A. ROUNDED & SOFTENED LOFTED 3-BOX RED BODY (STAMPED JAPANESE STEEL!)
    # ------------------------------------------------------------------
    def _body_hw(px):
        # Smooth plan-view corner rounding starting cleanly at +-1.78m (soft Crown Comfort nose & trunk corners!)
        ax = abs(px)
        if ax <= 1.78:
            return 0.860
        u = min(1.0, (ax - 1.78) / (2.26 - 1.78))
        return 0.860 - 0.115 * (u ** 2.15)

    def _body_zbot(px):
        base = 0.245 if abs(px) < 1.0 else 0.290
        for wx in (-wb_half, wb_half):
            dx = abs(px - wx)
            if dx < arch_r:
                za = arch_cz + math.sqrt(max(0.0, arch_r * arch_r - dx * dx))
                base = max(base, za)
        return base

    def _body_ztop(px):
        # Softly crowned Toyota Crown Comfort YXS10 elevation:
        # Smoothly rounded rear trunk deck lip (-2.26..-2.02) & rounded front nose roll-off (+1.98..+2.26)!
        if px < -2.02:
            u = (-2.02 - px) / 0.24
            return 0.882 - 0.088 * (u ** 1.85)
        if px < -1.48:
            u = (px + 2.02) / (2.02 - 1.48)
            return 0.882 + 0.044 * (u ** 0.78) + 0.014 * math.sin(math.pi * u)
        if px <= 1.08:
            u = (px + 1.48) / (1.08 + 1.48)
            return 0.926 - 0.024 * u
        if px <= 1.98:
            u = (px - 1.08) / (1.98 - 1.08)
            return 0.902 - 0.062 * (u ** 1.18)
        u = min(1.0, (px - 1.98) / 0.28)
        return 0.840 - 0.112 * (u ** 1.85)

    def _deck_crown(px):
        # Transverse crown on hood (+44mm) & rear trunk (+48mm with smooth longitudinal roll-off at fascia!)
        if px <= -1.46:
            u_t = max(0.0, min(1.0, (px + 2.26) / 0.80))
            return 0.026 + 0.024 * math.sin(math.pi * u_t)
        if px >= 1.06:
            u_h = max(0.0, min(1.0, (2.26 - px) / 1.20))
            return 0.026 + 0.020 * math.sin(math.pi * min(1.0, u_h * 1.15))
        return 0.0

    arch_offs = [round(arch_r * math.cos(math.pi * (1.0 - k / 22.0)), 4) for k in range(23)]
    raw_xs = (
        [-2.26, -2.23, -2.18, -2.12, -2.04, -1.94, -1.82]
        + [round(-wb_half + d, 4) for d in arch_offs]
        + [-1.48, -0.96, -0.70, -0.38, -0.08, 0.25, 0.58, 0.92, 1.04, 1.08]
        + [round(+wb_half + d, 4) for d in arch_offs]
        + [1.82, 1.94, 2.04, 2.12, 2.18, 2.23, 2.26]
    )
    xs = sorted(set(raw_xs))

    bm = bmesh.new()
    left_grid = []
    right_grid = []
    mid_grid = []

    for px in xs:
        hw = _body_hw(px)
        zb = _body_zbot(px)
        zt = _body_ztop(px)
        dz = max(0.08, zt - zb)
        in_arch = any(abs(px - wx) < arch_r - 0.004 for wx in (-wb_half, wb_half))
        # 10-station rounded Crown Comfort flank & 70mm rolled shoulder arc (eliminates boxy edges!)
        profile_yz = [
            (hw * (0.985 if in_arch else 0.912), zb),
            (hw * 0.988, zb + dz * 0.16),
            (hw * 1.004, zb + dz * 0.44),
            (hw * 0.998, max(zb + dz * 0.66, zt - 0.125)),
            (hw * 0.985, max(zb + dz * 0.77, zt - 0.082)),
            (hw * 0.965, max(zb + dz * 0.85, zt - 0.048)),
            (hw * 0.938, max(zb + dz * 0.91, zt - 0.024)),
            (hw * 0.908, max(zb + dz * 0.96, zt - 0.009)),
            (hw * 0.878, max(zb + dz * 0.99, zt - 0.002)),
            (hw * 0.848, zt),
        ]
        l_col = [bm.verts.new((px, -py, pz)) for (py, pz) in profile_yz]
        r_col = [bm.verts.new((px, +py, pz)) for (py, pz) in profile_yz]
        left_grid.append(l_col)
        right_grid.append(r_col)

        cr = _deck_crown(px)
        y_in = hw * 0.46
        m_col = [
            bm.verts.new((px, -y_in, zt + cr * 0.76)),
            bm.verts.new((px,  0.0,  zt + cr)),
            bm.verts.new((px, +y_in, zt + cr * 0.76)),
        ]
        mid_grid.append(m_col)

    nx = len(xs)
    nv = len(left_grid[0])
    for i in range(nx - 1):
        for j in range(nv - 1):
            bm.faces.new((left_grid[i][j], left_grid[i + 1][j], left_grid[i + 1][j + 1], left_grid[i][j + 1]))
            bm.faces.new((right_grid[i][j], right_grid[i][j + 1], right_grid[i + 1][j + 1], right_grid[i + 1][j]))
        x_mid = 0.5 * (xs[i] + xs[i + 1])
        if x_mid <= -1.42 or x_mid >= 1.04:
            row_a = [left_grid[i][nv - 1], mid_grid[i][0], mid_grid[i][1], mid_grid[i][2], right_grid[i][nv - 1]]
            row_b = [left_grid[i + 1][nv - 1], mid_grid[i + 1][0], mid_grid[i + 1][1], mid_grid[i + 1][2], right_grid[i + 1][nv - 1]]
            for k in range(4):
                bm.faces.new((row_a[k], row_b[k], row_b[k + 1], row_a[k + 1]))

    for end_i, flip in ((0, True), (nx - 1, False)):
        px = xs[end_i]
        hw = _body_hw(px)
        cols = [left_grid[end_i]]
        for yf in (-0.46, 0.0, +0.46):
            col_v = []
            for j in range(nv - 1):
                z_val = left_grid[end_i][j].co.z
                bulge = (0.024 if not flip else -0.024) * (1.0 - abs(yf) * 0.85)
                col_v.append(bm.verts.new((px + bulge, hw * yf, z_val)))
            col_v.append(mid_grid[end_i][0 if yf < 0 else (1 if yf == 0 else 2)])
            cols.append(col_v)
        cols.append(right_grid[end_i])
        for c in range(4):
            for j in range(nv - 1):
                q = (cols[c][j], cols[c][j + 1], cols[c + 1][j + 1], cols[c + 1][j])
                bm.faces.new(q if flip else q[::-1])

    for side_grid, sy in ((left_grid, -1.0), (right_grid, +1.0)):
        for wx in (-wb_half, wb_half):
            idxs = [i for i, px in enumerate(xs) if abs(px - wx) <= arch_r + 0.005]
            if len(idxs) >= 3:
                in_verts = []
                for i in idxs:
                    co = side_grid[i][0].co
                    in_verts.append(bm.verts.new((co.x, co.y - sy * 0.22, co.z)))
                for k in range(len(idxs) - 1):
                    v_a = side_grid[idxs[k]][0]
                    v_b = side_grid[idxs[k + 1]][0]
                    q = (v_a, v_b, in_verts[k + 1], in_verts[k])
                    bm.faces.new(q if sy > 0 else q[::-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_body = bpy.data.meshes.new("_tpl_tx_body_red_me")
    bm.to_mesh(me_body); bm.free()
    add_uv_box(me_body, scale=0.5)
    body_obj = bpy.data.objects.new("_tpl_tx_body_red", me_body)
    body_obj.data.materials.append(mats["taxi_red"])
    _weighted_finish(body_obj, 0.014)
    tmp_col.objects.link(body_obj); add_op(body_obj)

    for wx in (-wb_half, wb_half):
        for sy in (-1.0, 1.0):
            bm_lip = bmesh.new()
            r_in, r_mid, r_out = arch_r - 0.004, arch_r + 0.020, arch_r + 0.036
            y_base, y_flare = sy * 0.856, sy * 0.876
            sec_rings = []
            for k in range(17):
                ang = math.pi * (1.0 - k / 16.0)
                ca_l, sa_l = math.cos(ang), math.sin(ang)
                if arch_cz + r_in * sa_l < 0.255:
                    continue
                sec_rings.append([
                    bm_lip.verts.new((wx + r_in * ca_l, y_base - sy * 0.020, arch_cz + r_in * sa_l)),
                    bm_lip.verts.new((wx + r_in * ca_l, y_flare, arch_cz + r_in * sa_l)),
                    bm_lip.verts.new((wx + r_mid * ca_l, y_flare, arch_cz + r_mid * sa_l)),
                    bm_lip.verts.new((wx + r_out * ca_l, y_base, arch_cz + r_out * sa_l)),
                ])
            for k in range(len(sec_rings) - 1):
                for j in range(3):
                    q = (sec_rings[k][j], sec_rings[k + 1][j], sec_rings[k + 1][j + 1], sec_rings[k][j + 1])
                    bm_lip.faces.new(q if sy > 0 else q[::-1])
            bmesh.ops.recalc_face_normals(bm_lip, faces=bm_lip.faces)
            me_lip = bpy.data.meshes.new(f"_tpl_tx_archlip_{wx:.1f}_{int(sy)}_me")
            bm_lip.to_mesh(me_lip); bm_lip.free()
            add_uv_box(me_lip, scale=1.0)
            o_lip = bpy.data.objects.new(f"_tpl_tx_archlip_{wx:.1f}_{int(sy)}", me_lip)
            o_lip.data.materials.append(mats["taxi_red"])
            set_smooth(o_lip); tmp_col.objects.link(o_lip); add_op(o_lip)
            add_op(fast_cyl(
                f"_tpl_tx_well_{wx:.1f}_{int(sy)}", tmp_col,
                (wx, sy * 0.64, arch_cz), arch_r * 0.94, 0.34, mats["interior_dark"],
                rot=(math.pi * 0.5, 0.0, 0.0), verts=18
            ))
            mf_x = wx - arch_r - 0.025
            add_op(fast_box(
                f"_tpl_tx_mudflap_{wx:.1f}_{int(sy)}", tmp_col,
                mf_x - 0.018, mf_x + 0.014, sy * 0.62, sy * 0.855, 0.115, 0.285,
                mats["rubber_wet"], bevel=0.004
            ))

    add_op(fast_box("_tpl_tx_under", tmp_col, -2.14, 2.14, -0.66, 0.66, 0.23, 0.42, mats["interior_dark"], bevel=0.01))

    # Recessed dark 4mm curved body panel seam lines
    for sy in (-1.0, 1.0):
        for sx_line, z0, z1, nm in ((1.02, 0.27, 0.88, "ds_f"), (-0.08, 0.26, 0.90, "ds_m"), (-1.12, 0.54, 0.90, "ds_r")):
            hw_l = _body_hw(sx_line)
            zb_l, zt_l = _body_zbot(sx_line), _body_ztop(sx_line)
            dz_l = max(0.08, zt_l - zb_l)
            pts_d = []
            for frac in (0.0, 0.25, 0.55, 0.85, 1.0):
                zp = z0 + (z1 - z0) * frac
                u_v = max(0.0, min(1.0, (zp - zb_l) / dz_l))
                y_fac = 0.985 + 0.015 * math.sin(math.pi * u_v)
                pts_d.append((sx_line, sy * (hw_l * y_fac + 0.0014), zp))
            add_op(bkit.add_neon_tube_path(f"_tpl_tx_{nm}_{int(sy)}", tmp_col, pts_d, radius=0.0032, mat=mats["panel_gap"]))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_ds_bot_{int(sy)}", tmp_col,
            [(-0.96, sy * 0.818, 0.295), (-0.08, sy * 0.818, 0.295), (+0.96, sy * 0.818, 0.295)],
            radius=0.0032, mat=mats["panel_gap"]
        ))
        hood_pts = []
        for hx in (1.08, 1.32, 1.60, 1.88, 2.08, 2.15):
            zh = _body_ztop(hx) + _deck_crown(hx) * 0.42 + 0.0014
            hood_pts.append((hx, sy * min(0.64, _body_hw(hx) * 0.80), zh))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_hs_{int(sy)}", tmp_col, hood_pts, radius=0.0032, mat=mats["panel_gap"]))
        trunk_pts = []
        for tx in (-2.18, -2.04, -1.86, -1.66, -1.48):
            zt_p = _body_ztop(tx) + _deck_crown(tx) * 0.44 + 0.0014
            trunk_pts.append((tx, sy * min(0.62, _body_hw(tx) * 0.78), zt_p))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_ts_{int(sy)}", tmp_col, trunk_pts, radius=0.0032, mat=mats["panel_gap"]))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_tsd_{int(sy)}", tmp_col,
            [(-2.266, sy * 0.34, 0.48), (-2.266, sy * 0.34, 0.81), (-2.20, sy * 0.60, 0.875)],
            radius=0.0032, mat=mats["panel_gap"]
        ))

    # ------------------------------------------------------------------
    # B. SOFTENED ELONGATED METALLIC SILVER GREENHOUSE (SMOOTH ROOF & C-PILLAR TRANSITIONS!)
    # ------------------------------------------------------------------
    bm_rf = bmesh.new()
    rx_s = [-1.20, -1.14, -1.04, -0.88, -0.58, -0.25, 0.10, 0.40, 0.56, 0.64, 0.70]
    ry_f = [-0.664, -0.638, -0.590, -0.48, -0.24, 0.0, 0.24, 0.48, 0.590, 0.638, 0.664]
    top_g, bot_g = [], []
    for rx in rx_s:
        ux = (rx + 0.25) / 0.95
        long_drop = 0.044 * (ux * ux) + 0.010 * (ux ** 4)
        w_taper = 1.0 - 0.072 * (ux * ux)
        t_row, b_row = [], []
        for ry in ry_f:
            uy = abs(ry) / 0.664
            lat_drop = 0.042 * (uy ** 2.10) + 0.012 * (uy ** 4)
            zt = 1.482 - long_drop - lat_drop
            zb = zt - 0.040
            t_row.append(bm_rf.verts.new((rx, ry * w_taper, zt)))
            b_row.append(bm_rf.verts.new((rx, ry * w_taper * 0.958, zb)))
        top_g.append(t_row); bot_g.append(b_row)
    nrx, nry = len(rx_s), len(ry_f)
    for i in range(nrx - 1):
        for j in range(nry - 1):
            bm_rf.faces.new((top_g[i][j], top_g[i + 1][j], top_g[i + 1][j + 1], top_g[i][j + 1]))
            bm_rf.faces.new((bot_g[i][j], bot_g[i][j + 1], bot_g[i + 1][j + 1], bot_g[i + 1][j]))
    for i in range(nrx - 1):
        bm_rf.faces.new((bot_g[i][0], bot_g[i + 1][0], top_g[i + 1][0], top_g[i][0]))
        bm_rf.faces.new((top_g[i][-1], top_g[i + 1][-1], bot_g[i + 1][-1], bot_g[i][-1]))
    for j in range(nry - 1):
        bm_rf.faces.new((top_g[0][j], top_g[0][j + 1], bot_g[0][j + 1], bot_g[0][j]))
        bm_rf.faces.new((bot_g[-1][j], bot_g[-1][j + 1], top_g[-1][j + 1], top_g[-1][j]))
    bmesh.ops.recalc_face_normals(bm_rf, faces=bm_rf.faces)
    me_rf = bpy.data.meshes.new("_tpl_tx_roof_silver_me")
    bm_rf.to_mesh(me_rf); bm_rf.free()
    add_uv_box(me_rf, scale=0.6)
    o_rf = bpy.data.objects.new("_tpl_tx_roof_silver", me_rf)
    o_rf.data.materials.append(mats["taxi_silver"])
    _weighted_finish(o_rf, 0.014); tmp_col.objects.link(o_rf); add_op(o_rf)

    # Smooth 5-station curved tumblehome 3D pillar struts blending softly into the silver roof cant-rail!
    def add_pillar(pname, b_pts, t_pts, mat, bev=0.015, sy_bow=0.0):
        bm_p = bmesh.new()
        rings = []
        for st_t in (0.0, 0.25, 0.52, 0.78, 1.0):
            bow_y = sy_bow * 0.022 * math.sin(math.pi * st_t)
            # Smooth inward curve near top (st_t > 0.75) to blend softly into rounded silver roof edge!
            top_blend = 0.008 * max(0.0, (st_t - 0.70) / 0.30) ** 2
            ring = []
            for pb, pt in zip(b_pts, t_pts):
                px_i = pb[0] + (pt[0] - pb[0]) * st_t
                py_i = pb[1] + (pt[1] - pb[1]) * st_t + bow_y - sy_bow * top_blend
                pz_i = pb[2] + (pt[2] - pb[2]) * st_t
                ring.append(bm_p.verts.new((px_i, py_i, pz_i)))
            rings.append(ring)
        bm_p.faces.new(rings[0][::-1])
        bm_p.faces.new(rings[-1])
        for ri in range(len(rings) - 1):
            for k in range(4):
                k2 = (k + 1) % 4
                bm_p.faces.new((rings[ri][k], rings[ri][k2], rings[ri + 1][k2], rings[ri + 1][k]))
        bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=bev, segments=3, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        me_p = bpy.data.meshes.new(f"_tpl_tx_{pname}_me")
        bm_p.to_mesh(me_p); bm_p.free()
        add_uv_box(me_p, scale=0.8)
        op = bpy.data.objects.new(f"_tpl_tx_{pname}", me_p)
        op.data.materials.append(mat)
        _weighted_finish(op); tmp_col.objects.link(op); add_op(op)
        return op

    for sy in (-1.0, 1.0):
        y_bo, y_bi = sy * 0.806, sy * 0.712
        y_to, y_ti = sy * 0.652, sy * 0.566
        b_a = [(1.105, y_bo, 0.89), (0.975, y_bo, 0.89), (0.975, y_bi, 0.89), (1.105, y_bi, 0.89)]
        t_a = [(0.685, y_to, 1.430), (0.565, y_to, 1.430), (0.565, y_ti, 1.430), (0.685, y_ti, 1.430)]
        if sy < 0:
            b_a = b_a[::-1]; t_a = t_a[::-1]
        add_pillar(f"pil_A_{int(sy)}", b_a, t_a, mats["taxi_silver"], bev=0.018, sy_bow=sy)

        b_bm = [(-0.010, sy * 0.808, 0.90), (-0.162, sy * 0.808, 0.90), (-0.162, sy * 0.714, 0.90), (-0.010, sy * 0.714, 0.90)]
        t_bm = [(-0.020, sy * 0.658, 1.436), (-0.162, sy * 0.658, 1.436), (-0.162, sy * 0.572, 1.436), (-0.020, sy * 0.572, 1.436)]
        if sy < 0:
            b_bm = b_bm[::-1]; t_bm = t_bm[::-1]
        add_pillar(f"pil_B_silv_{int(sy)}", b_bm, t_bm, mats["taxi_silver"], bev=0.014, sy_bow=sy)
        b_br = [(-0.078, sy * 0.811, 0.91), (-0.096, sy * 0.811, 0.91), (-0.096, sy * 0.782, 0.91), (-0.078, sy * 0.782, 0.91)]
        t_br = [(-0.082, sy * 0.661, 1.426), (-0.100, sy * 0.661, 1.426), (-0.100, sy * 0.632, 1.426), (-0.082, sy * 0.632, 1.426)]
        if sy < 0:
            b_br = b_br[::-1]; t_br = t_br[::-1]
        add_pillar(f"pil_B_rub_{int(sy)}", b_br, t_br, mats["rubber_wet"], bev=0.003, sy_bow=sy)

        b_q = [(-0.845, sy * 0.798, 0.91), (-0.885, sy * 0.798, 0.91), (-0.885, sy * 0.756, 0.91), (-0.845, sy * 0.756, 0.91)]
        t_q = [(-0.795, sy * 0.648, 1.424), (-0.835, sy * 0.648, 1.424), (-0.835, sy * 0.610, 1.424), (-0.795, sy * 0.610, 1.424)]
        if sy < 0:
            b_q = b_q[::-1]; t_q = t_q[::-1]
        add_pillar(f"pil_Q_{int(sy)}", b_q, t_q, mats["rubber_wet"], bev=0.004, sy_bow=sy)

        # Softened iconic tapered curved metallic silver C-pillar blending cleanly into crowned silver roof!
        b_c = [(-1.13, sy * 0.806, 0.90), (-1.50, sy * 0.806, 0.90), (-1.50, sy * 0.692, 0.90), (-1.13, sy * 0.692, 0.90)]
        t_c = [(-0.92, sy * 0.654, 1.430), (-1.18, sy * 0.654, 1.430), (-1.18, sy * 0.556, 1.430), (-0.92, sy * 0.556, 1.430)]
        if sy < 0:
            b_c = b_c[::-1]; t_c = t_c[::-1]
        add_pillar(f"pil_C_{int(sy)}", b_c, t_c, mats["taxi_silver"], bev=0.024, sy_bow=sy)
        b_cg = [(-1.115, sy * 0.800, 0.91), (-1.148, sy * 0.800, 0.91), (-1.148, sy * 0.762, 0.91), (-1.115, sy * 0.762, 0.91)]
        t_cg = [(-0.912, sy * 0.650, 1.420), (-0.945, sy * 0.650, 1.420), (-0.945, sy * 0.612, 1.420), (-0.912, sy * 0.612, 1.420)]
        if sy < 0:
            b_cg = b_cg[::-1]; t_cg = t_cg[::-1]
        add_pillar(f"pil_Cg_{int(sy)}", b_cg, t_cg, mats["rubber_wet"], bev=0.004, sy_bow=sy)

        add_op(fast_box(f"_tpl_tx_belt_silv_{int(sy)}", tmp_col, -1.48, 1.09, sy * 0.778, sy * 0.828, 0.882, 0.918, mats["taxi_silver"], bevel=0.005))
        add_op(fast_box(f"_tpl_tx_belt_{int(sy)}", tmp_col, -1.46, 1.06, sy * 0.76, sy * 0.816, 0.914, 0.942, mats["rubber_wet"], bevel=0.004))
        add_op(fast_box(f"_tpl_tx_belt_chr_{int(sy)}", tmp_col, -1.48, 1.09, sy * 0.806, sy * 0.838, 0.902, 0.927, mats["chrome_bright"], bevel=0.003))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_chr_a_{int(sy)}", tmp_col,
            [(0.985, sy * 0.798, 0.92), (0.780, sy * 0.742, 1.17), (0.580, sy * 0.650, 1.418)],
            radius=0.0060, mat=mats["chrome"]
        ))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_chr_b_{int(sy)}", tmp_col,
            [(-0.082, sy * 0.812, 0.92), (-0.087, sy * 0.752, 1.17), (-0.092, sy * 0.664, 1.418)],
            radius=0.0060, mat=mats["chrome"]
        ))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_chr_c_{int(sy)}", tmp_col,
            [(-1.128, sy * 0.802, 0.92), (-1.025, sy * 0.744, 1.17), (-0.922, sy * 0.654, 1.418)],
            radius=0.0060, mat=mats["chrome"]
        ))
        gutter_pts = []
        for gx in (-1.16, -0.92, -0.60, -0.25, 0.08, 0.38, 0.64):
            ux_g = (gx + 0.25) / 0.93
            gz_g = 1.436 - 0.032 * (ux_g * ux_g)
            gy_g = sy * (0.660 * (1.0 - 0.052 * ux_g * ux_g))
            gutter_pts.append((gx, gy_g, gz_g))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_sframe_{int(sy)}", tmp_col, [(p[0], p[1] * 0.99, p[2] - 0.014) for p in gutter_pts], radius=0.022, mat=mats["taxi_silver"]))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_gutter_{int(sy)}", tmp_col, gutter_pts, radius=0.011, mat=mats["chrome"]))

    add_op(fast_box("_tpl_tx_ws_seal_t", tmp_col, 0.61, 0.67, -0.63, 0.63, 1.398, 1.425, mats["rubber_wet"], bevel=0.004))
    add_op(fast_box("_tpl_tx_ws_seal_b", tmp_col, 1.03, 1.09, -0.76, 0.76, 0.905, 0.936, mats["rubber_wet"], bevel=0.004))
    add_op(fast_box("_tpl_tx_rw_seal_t", tmp_col, -1.18, -1.11, -0.62, 0.62, 1.398, 1.425, mats["rubber_wet"], bevel=0.004))
    add_op(fast_box("_tpl_tx_rw_seal_b", tmp_col, -1.48, -1.42, -0.75, 0.75, 0.915, 0.945, mats["rubber_wet"], bevel=0.004))
    add_op(bkit.add_neon_tube_path(
        "_tpl_tx_rw_chr_trim", tmp_col,
        [(-1.456, -0.725, 0.932), (-1.456, +0.725, 0.932), (-1.148, +0.592, 1.410), (-1.148, -0.592, 1.410), (-1.456, -0.725, 0.932)],
        radius=0.0060, mat=mats["chrome"]
    ))
    add_op(bkit.add_neon_tube_path(
        "_tpl_tx_ws_chr_trim", tmp_col,
        [(1.048, -0.732, 0.924), (1.048, +0.732, 0.924), (0.636, +0.596, 1.410), (0.636, -0.596, 1.410), (1.048, -0.732, 0.924)],
        radius=0.0060, mat=mats["chrome"]
    ))

    # ------------------------------------------------------------------
    # C. DARK TINTED RAIN-BEADED WET AUTOMOTIVE GLASS + DARK SILHOUETTE INTERIOR
    # ------------------------------------------------------------------
    glass_objs.append(_make_thin_glass_pane(
        "_tpl_tx_windshield", tmp_col,
        [(1.04, -0.73, 0.92), (1.04, 0.73, 0.92), (0.63, 0.59, 1.404), (0.63, -0.59, 1.404)],
        0.005, mats["car_glass"], root
    ))
    glass_objs.append(_make_thin_glass_pane(
        "_tpl_tx_rear_glass", tmp_col,
        [(-1.45, 0.72, 0.93), (-1.45, -0.72, 0.93), (-1.14, -0.58, 1.404), (-1.14, 0.58, 1.404)],
        0.005, mats["car_rear_glass"], root
    ))
    for sy in (-1.0, 1.0):
        yb_g, yt_g = sy * 0.782, sy * 0.636
        pts_fg = [(0.98, yb_g, 0.925), (-0.04, yb_g, 0.925), (-0.04, yt_g, 1.398), (0.59, yt_g, 1.398)]
        pts_rg = [(-0.14, yb_g, 0.925), (-1.16, yb_g, 0.925), (-0.96, yt_g, 1.398), (-0.14, yt_g, 1.398)]
        if sy < 0:
            pts_fg = pts_fg[::-1]; pts_rg = pts_rg[::-1]
        glass_objs.append(_make_thin_glass_pane(f"_tpl_tx_win_fg_{int(sy)}", tmp_col, pts_fg, 0.005, mats["car_glass"], root))
        glass_objs.append(_make_thin_glass_pane(f"_tpl_tx_win_rg_{int(sy)}", tmp_col, pts_rg, 0.005, mats["car_glass"], root))

    add_op(fast_box("_tpl_tx_int_floor", tmp_col, -1.36, 1.04, -0.76, 0.76, 0.40, 0.46, mats["car_interior_dark"]))
    add_op(fast_box("_tpl_tx_int_headliner", tmp_col, -1.14, 0.63, -0.58, 0.58, 1.396, 1.428, mats["car_interior_dark"]))
    add_op(fast_box("_tpl_tx_int_firew", tmp_col, 0.96, 1.04, -0.78, 0.78, 0.44, 0.90, mats["car_interior_dark"]))
    add_op(fast_box("_tpl_tx_int_rbulk", tmp_col, -1.42, -1.34, -0.78, 0.78, 0.44, 0.90, mats["car_interior_dark"]))
    for sy_d in (-1.0, 1.0):
        add_op(fast_box(f"_tpl_tx_int_dcard_{int(sy_d)}", tmp_col, -1.34, 0.98, sy_d * 0.755, sy_d * 0.798, 0.44, 0.91, mats["car_interior_dark"]))
    add_op(fast_box("_tpl_tx_int_shelf", tmp_col, -1.44, -1.00, -0.74, 0.74, 0.88, 0.95, mats["interior_cloth"], bevel=0.015))
    add_op(fast_box("_tpl_tx_tissue", tmp_col, -1.30, -1.16, +0.20, +0.44, 0.95, 1.02, mats["paper_cup"], bevel=0.008))
    add_op(fast_box("_tpl_tx_int_dash", tmp_col, 0.64, 1.06, -0.74, 0.74, 0.66, 0.96, mats["interior_dash"], bevel=0.025))
    add_op(fast_box("_tpl_tx_dash_hood", tmp_col, 0.62, 0.96, -0.58, -0.16, 0.95, 1.05, mats["interior_dash"], bevel=0.025))
    add_op(fast_box("_tpl_tx_int_console", tmp_col, 0.12, 0.72, -0.10, 0.10, 0.45, 0.72, mats["car_interior_dark"], bevel=0.015))
    add_op(fast_box("_tpl_tx_meter", tmp_col, 0.60, 0.74, -0.08, 0.08, 0.92, 1.01, mats["rubber_wet"], bevel=0.006))
    add_op(fast_box("_tpl_tx_meter_led", tmp_col, 0.594, 0.604, -0.048, -0.006, 0.958, 0.976, mats["meter_led"]))
    add_op(fast_box("_tpl_tx_meter_grn", tmp_col, 0.594, 0.604, 0.014, 0.044, 0.958, 0.976, mats["meter_led_green"]))
    for gi, gy_t in enumerate((-0.47, -0.38, -0.29)):
        add_op(fast_box(f"_tpl_tx_gauge_tick_{gi}", tmp_col, 0.642, 0.652, gy_t - 0.022, gy_t + 0.022, 0.934, 0.954, mats["dash_gauges"]))
    add_op(fast_box("_tpl_tx_dome_lens", tmp_col, -0.24, -0.06, -0.07, 0.07, 1.382, 1.396, mats["dome_lens"], bevel=0.004))
    add_op(fast_box("_tpl_tx_rvm", tmp_col, 0.56, 0.62, -0.10, 0.10, 1.28, 1.33, mats["rubber_wet"], bevel=0.006))

    for sy_s, nm in ((-0.38, "drv"), (+0.38, "pas")):
        add_op(fast_box(f"_tpl_tx_scush_{nm}", tmp_col, -0.06, 0.42, sy_s - 0.24, sy_s + 0.24, 0.46, 0.58, mats["interior_cloth"], bevel=0.03))
        sb = fast_box(f"_tpl_tx_sback_{nm}", tmp_col, -0.12, +0.02, sy_s - 0.23, sy_s + 0.23, 0.54, 1.06, mats["interior_cloth"], bevel=0.035)
        sb.rotation_euler = (0.0, math.radians(-12.0), 0.0); add_op(sb)
        add_op(fast_box(f"_tpl_tx_hrest_{nm}", tmp_col, -0.18, -0.05, sy_s - 0.125, sy_s + 0.125, 1.07, 1.23, mats["interior_cloth"], bevel=0.035))

    drv_torso = fast_box("_tpl_tx_drv_torso", tmp_col, -0.02, 0.22, -0.59, -0.17, 0.60, 1.09, mats["driver_coat"], bevel=0.065)
    drv_torso.rotation_euler = (0.0, math.radians(-7.0), 0.0); add_op(drv_torso)
    add_op(fast_cyl("_tpl_tx_drv_neck", tmp_col, (0.08, -0.38, 1.11), 0.052, 0.09, mats["driver_coat"], verts=12))
    bm_dh = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dh, u_segments=16, v_segments=12, radius=0.104)
    bmesh.ops.scale(bm_dh, vec=(1.06, 0.92, 1.18), verts=bm_dh.verts)
    bmesh.ops.translate(bm_dh, vec=(0.08, -0.38, 1.225), verts=bm_dh.verts)
    me_dh = bpy.data.meshes.new("_tpl_tx_drv_head_me")
    bm_dh.to_mesh(me_dh); bm_dh.free()
    o_dh = bpy.data.objects.new("_tpl_tx_drv_head", me_dh)
    o_dh.data.materials.append(mats["driver_hair"])
    set_smooth(o_dh); tmp_col.objects.link(o_dh); add_op(o_dh)
    for sy_arm in (-0.56, -0.20):
        hand_y = -0.38 + (0.16 if sy_arm > -0.38 else -0.16)
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_drv_arm_{sy_arm:+.2f}", tmp_col,
            [(0.10, sy_arm, 1.00), (0.32, sy_arm * 0.94, 0.93), (0.52, hand_y, 0.95)],
            radius=0.044, mat=mats["driver_coat"]
        ))
        add_op(fast_cyl(f"_tpl_tx_drv_hand_{sy_arm:+.2f}", tmp_col, (0.53, hand_y, 0.95), 0.032, 0.05, mats["driver_skin"], verts=10))

    add_op(fast_box("_tpl_tx_rbench", tmp_col, -0.98, -0.48, -0.68, 0.68, 0.46, 0.59, mats["interior_cloth"], bevel=0.03))
    rb = fast_box("_tpl_tx_rback", tmp_col, -1.10, -0.94, -0.67, 0.67, 0.55, 1.06, mats["interior_cloth"], bevel=0.04)
    rb.rotation_euler = (0.0, math.radians(-14.0), 0.0); add_op(rb)
    for hy_r in (-0.36, +0.36):
        add_op(fast_box(f"_tpl_tx_rhr_{hy_r:+.1f}", tmp_col, -1.14, -1.01, hy_r - 0.13, hy_r + 0.13, 1.06, 1.21, mats["interior_cloth"], bevel=0.035))

    add_op(fast_cyl("_tpl_tx_scol", tmp_col, (0.68, -0.38, 0.87), 0.032, 0.28, mats["rubber_wet"], rot=(0, math.radians(66), 0), verts=10))
    sw_pts = []
    for k in range(18):
        a = 2.0 * math.pi * k / 18.0
        ly = 0.175 * math.cos(a)
        lz = 0.175 * math.sin(a)
        px = 0.54 + lz * math.sin(math.radians(24.0))
        pz = 0.92 + lz * math.cos(math.radians(24.0))
        sw_pts.append((px, -0.38 + ly, pz))
    sw_pts.append(sw_pts[0])
    add_op(bkit.add_neon_tube_path("_tpl_tx_swheel", tmp_col, sw_pts, radius=0.016, mat=mats["rubber_wet"]))

    # High-mounted third brake light (housing common, lens kept individual for Generated coords)
    add_op(fast_box("_tpl_tx_b3_case", tmp_col, -1.44, -1.36, -0.14, 0.14, 0.94, 0.995, mats["lamp_housing"], bevel=0.008))
    b3_b = fast_box("_tpl_tx_b3_lens_b", tmp_col, -1.446, -1.432, -0.115, 0.115, 0.954, 0.980, mats["lens_red_brake"], bevel=0.003)
    b3_b.parent = root; lenses_rear_brake.append(("b3_lens", b3_b))
    b3_t = fast_box("_tpl_tx_b3_lens_t", tmp_col, -1.446, -1.432, -0.115, 0.115, 0.954, 0.980, mats["lens_red_tail"], bevel=0.003)
    b3_t.parent = root; lenses_rear_tail.append(("b3_lens", b3_t))

    # Both FOR HIRE placard variants ('left' & 'right') pre-merged into 2 shared meshes!
    for fh_side, fh_bucket in (("left", forhire_left_objs), ("right", forhire_right_objs)):
        fh_piv = bpy.data.objects.new(f"_tpl_tx_forhire_piv_{fh_side}", None)
        if fh_side == "right":
            fh_piv.location = (0.66, -0.742, 1.046)
            fh_piv.rotation_euler = (math.radians(-12.0), 0.0, 0.0)
        else:
            fh_piv.location = (0.936, +0.44, 1.048)
            fh_piv.rotation_euler = (math.radians(-24.0), 0.0, math.radians(+90.0))
        tmp_col.objects.link(fh_piv); fh_piv.parent = root; extra_empties.append(fh_piv)
        fc = fast_box(f"_tpl_tx_fh_case_{fh_side}", tmp_col, -0.126, 0.126, -0.005, 0.010, -0.072, 0.072, mats["rubber_wet"], bevel=0.004)
        fc.parent = fh_piv; fh_bucket.append(fc)
        fl = make_decal_plane(f"_tpl_tx_fh_led_{fh_side}", tmp_col, 0.240, 0.132, mats["taxi_forhire_led"], loc=(0.0, -0.007, 0.0), rot=(0.0, 0.0, 0.0))
        fl.parent = fh_piv; fh_bucket.append(fl)

    # ------------------------------------------------------------------
    # D. ICONIC HK TAXI DECALS
    # ------------------------------------------------------------------
    for sy in (-1.0, 1.0):
        dec = make_decal_plane(f"_tpl_tx_door_txt_{int(sy)}", tmp_col, 0.47, 0.29, mats["taxi_door_decal"], loc=(-0.50, sy * 0.872, 0.68), rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        dec.parent = root; decals_common_objs.append(dec)
        fare = make_decal_plane(f"_tpl_tx_fare_txt_{int(sy)}", tmp_col, 0.43, 0.26, mats["taxi_fare_decal"], loc=(+0.42, sy * 0.872, 0.665), rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        fare.parent = root; decals_common_objs.append(fare)
        s5 = make_decal_plane(f"_tpl_tx_5seats_f_{int(sy)}", tmp_col, 0.20, 0.19, mats["taxi_5seats_decal"], loc=(+1.03, sy * 0.872, 0.685), rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi))
        s5.parent = root; decals_fender5_objs.append(s5)

    s5_r = make_decal_plane("_tpl_tx_5seats_r", tmp_col, 0.22, 0.16, mats["taxi_5seats_decal"], loc=(-2.312, +0.48, 0.36), rot=(0.0, 0.0, -math.pi * 0.5))
    s5_r.parent = root; decals_common_objs.append(s5_r)
    s5_fr = make_decal_plane("_tpl_tx_5seats_front", tmp_col, 0.245, 0.180, mats["taxi_5seats_decal"], loc=(+2.314, +0.46, 0.358), rot=(0.0, 0.0, +math.pi * 0.5 + math.radians(6.0)))
    s5_fr.parent = root; decals_common_objs.append(s5_fr)

    for bnm, bw, bh, bmat, by_pos, bz_pos in (
        ("bdg_toy", 0.24, 0.056, mats["taxi_badge_toyota"], +0.57, 0.818),
        ("bdg_crn", 0.36, 0.054, mats["taxi_badge_crown"],  -0.51, 0.818),
        ("bdg_yxs", 0.16, 0.046, mats["taxi_badge_yxs10"],  -0.58, 0.502),
    ):
        bd = make_decal_plane(f"_tpl_tx_{bnm}", tmp_col, bw, bh, bmat, loc=(-2.284, by_pos, bz_pos), rot=(0.0, 0.0, -math.pi * 0.5))
        bd.parent = root; decals_common_objs.append(bd)

    def _add_toyota_emblem(ename, ex, ez, face_sign=-1.0, rx=0.052, rz=0.036):
        em_bg = fast_cyl(f"_tpl_tx_{ename}_bg", tmp_col, (ex - face_sign * 0.004, 0.0, ez), rz * 0.94, 0.008, mats["lamp_housing"], rot=(0, math.pi * 0.5, 0), verts=18)
        em_bg.scale = (1.0, rx / rz, 1.0); add_op(em_bg)
        ring_out = [(ex, rx * math.cos(2.0 * math.pi * k / 20.0), ez + rz * math.sin(2.0 * math.pi * k / 20.0)) for k in range(21)]
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_{ename}_o", tmp_col, ring_out, radius=0.0046, mat=mats["chrome_bright"]))
        ring_v = [(ex + face_sign * 0.002, (rx * 0.28) * math.cos(2.0 * math.pi * k / 14.0), ez + (rz * 0.90) * math.sin(2.0 * math.pi * k / 14.0)) for k in range(15)]
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_{ename}_v", tmp_col, ring_v, radius=0.0038, mat=mats["chrome_bright"]))
        ring_h = [(ex + face_sign * 0.002, (rx * 0.76) * math.cos(2.0 * math.pi * k / 14.0), ez + rz * 0.24 + (rz * 0.28) * math.sin(2.0 * math.pi * k / 14.0)) for k in range(15)]
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_{ename}_h", tmp_col, ring_h, radius=0.0038, mat=mats["chrome_bright"]))

    _add_toyota_emblem("rear_emblem", -2.288, 0.818, face_sign=-1.0, rx=0.050, rz=0.034)

    # ------------------------------------------------------------------
    # E. SINGLE CLEAN TRANSLUCENT WHITE HK 'TAXI' ROOF ACRYLIC BOX
    # ------------------------------------------------------------------
    add_op(fast_box("_tpl_tx_roof_pad", tmp_col, -0.115, 0.075, -0.275, 0.275, 1.464, 1.498, mats["rubber_wet"], bevel=0.010))
    rf_b = fast_box("_tpl_tx_roof_body", tmp_col, -0.095, 0.055, -0.252, 0.252, 1.494, 1.622, mats["taxi_roof_acrylic"], bevel=0.024)
    set_smooth(rf_b); add_op(rf_b)
    for nm, w, h, loc_r, rot_r in (
        ("rf_rear",  0.44, 0.116, (-0.098, 0.0, 1.560), (0.0, 0.0, -math.pi * 0.5)),
        ("rf_front", 0.44, 0.116, (+0.058, 0.0, 1.560), (0.0, 0.0, +math.pi * 0.5)),
    ):
        add_op(make_decal_plane(f"_tpl_tx_{nm}", tmp_col, w, h, mats["taxi_roof_box"], loc=loc_r, rot=rot_r))

    # ------------------------------------------------------------------
    # F. SCULPTED WRAP-AROUND BUMPERS, SIDE MOLDINGS, HANDLES, WIPERS & FENDER MIRRORS
    # ------------------------------------------------------------------
    def _make_wrap_bumper(bname, x_sign):
        bm_bp = bmesh.new()
        plan_pts = [
            (x_sign * 1.76, -0.858),
            (x_sign * 2.02, -0.858),
            (x_sign * 2.18, -0.842),
            (x_sign * 2.255, -0.785),
            (x_sign * 2.288, -0.660),
            (x_sign * 2.298, -0.360),
            (x_sign * 2.300,  0.000),
            (x_sign * 2.298, +0.360),
            (x_sign * 2.288, +0.660),
            (x_sign * 2.255, +0.785),
            (x_sign * 2.18, +0.842),
            (x_sign * 2.02, +0.858),
            (x_sign * 1.76, +0.858),
        ]
        sec_oz = [
            (-0.070, 0.285),
            (-0.024, 0.280),
            (-0.002, 0.305),
            (+0.004, 0.365),
            (-0.002, 0.422),
            (-0.022, 0.442),
            (-0.075, 0.444),
        ]
        rings = []
        n_p = len(plan_pts)
        for pi, (px, py) in enumerate(plan_pts):
            p_prev = plan_pts[max(0, pi - 1)]
            p_next = plan_pts[min(n_p - 1, pi + 1)]
            tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
            tl = max(1e-6, math.hypot(tx, ty))
            nx_b, ny_b = (ty / tl, -tx / tl) if x_sign > 0 else (-ty / tl, tx / tl)
            ring = [bm_bp.verts.new((px + nx_b * do, py + ny_b * do, pz)) for (do, pz) in sec_oz]
            rings.append(ring)
        ns = len(sec_oz)
        for i in range(n_p - 1):
            for j in range(ns):
                j2 = (j + 1) % ns
                bm_bp.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
        bm_bp.faces.new(rings[0][::-1])
        bm_bp.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm_bp, faces=bm_bp.faces)
        me_bp = bpy.data.meshes.new(f"_tpl_tx_{bname}_me")
        bm_bp.to_mesh(me_bp); bm_bp.free()
        add_uv_box(me_bp, scale=1.0)
        obp = bpy.data.objects.new(f"_tpl_tx_{bname}", me_bp)
        obp.data.materials.append(mats["bumper_wet_grime"])
        set_smooth(obp); tmp_col.objects.link(obp); add_op(obp)
        chr_pts = [(px * 1.001, py * 1.001, 0.422) for (px, py) in plan_pts[1:-1]]
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_{bname}_chr", tmp_col, chr_pts, radius=0.0075, mat=mats["chrome"]))

    _make_wrap_bumper("bump_f", +1.0)
    _make_wrap_bumper("bump_r", -1.0)
    for sy in (-1.0, 1.0):
        add_op(fast_box(f"_tpl_tx_rub_{int(sy)}", tmp_col, -0.98, 0.96, sy * 0.844, sy * 0.876, 0.445, 0.496, mats["rubber_wet"], bevel=0.006))
        add_op(fast_box(f"_tpl_tx_rub_chr_{int(sy)}", tmp_col, -0.97, 0.95, sy * 0.866, sy * 0.881, 0.468, 0.483, mats["chrome_bright"], bevel=0.002))
        add_op(fast_box(f"_tpl_tx_rub_f_{int(sy)}", tmp_col, 1.78, 2.16, sy * 0.825, sy * 0.864, 0.445, 0.494, mats["rubber_wet"], bevel=0.006))
        add_op(fast_box(f"_tpl_tx_rub_r_{int(sy)}", tmp_col, -2.16, -1.78, sy * 0.825, sy * 0.864, 0.445, 0.494, mats["rubber_wet"], bevel=0.006))
        for hx in (0.14, -0.72):
            add_op(fast_box(f"_tpl_tx_hdlc_{int(sy)}_{hx:.1f}", tmp_col, hx - 0.066, hx + 0.066, sy * 0.854, sy * 0.870, 0.774, 0.820, mats["lamp_housing"], bevel=0.004))
            add_op(fast_box(f"_tpl_tx_hdl_{int(sy)}_{hx:.1f}", tmp_col, hx - 0.060, hx + 0.060, sy * 0.868, sy * 0.890, 0.782, 0.814, mats["chrome_bright"], bevel=0.006))
        add_op(fast_cyl(f"_tpl_tx_fmir_base_{int(sy)}", tmp_col, (1.68, sy * 0.74, 0.858), 0.025, 0.022, mats["rubber_wet"], verts=14, bevel=0.004))
        add_op(bkit.add_neon_tube_path(
            f"_tpl_tx_fmir_stalk_{int(sy)}", tmp_col,
            [(1.68, sy * 0.74, 0.862), (1.67, sy * 0.78, 0.945), (1.65, sy * 0.815, 1.022), (1.63, sy * 0.835, 1.062)],
            radius=0.0125, mat=mats["chrome_bright"]
        ))
        fmir_piv = bpy.data.objects.new(f"_tpl_tx_fmir_piv_{int(sy)}", None)
        fmir_piv.location = (1.62, sy * 0.84, 1.094)
        fmir_piv.rotation_euler = (0.0, 0.0, sy * math.radians(-16.0))
        tmp_col.objects.link(fmir_piv); fmir_piv.parent = root; extra_empties.append(fmir_piv)
        bm_fm = bmesh.new()
        bmesh.ops.create_uvsphere(bm_fm, u_segments=20, v_segments=14, radius=1.0)
        for v in bm_fm.verts:
            if v.co.x < 0.0:
                v.co.x *= 0.25
            v.co.x *= 0.056
            v.co.y *= 0.088
            v.co.z *= 0.054
        bmesh.ops.recalc_face_normals(bm_fm, faces=bm_fm.faces)
        me_fm = bpy.data.meshes.new(f"_tpl_tx_fmir_hsg_{int(sy)}_me")
        bm_fm.to_mesh(me_fm); bm_fm.free()
        o_fm = bpy.data.objects.new(f"_tpl_tx_fmir_hsg_{int(sy)}", me_fm)
        o_fm.data.materials.append(mats["chrome_bright"])
        set_smooth(o_fm); tmp_col.objects.link(o_fm); add_op(o_fm, parent=fmir_piv)
        add_op(fast_box(f"_tpl_tx_fmir_rim_{int(sy)}", tmp_col, -0.020, -0.010, -0.078, 0.078, -0.044, 0.044, mats["rubber_wet"], bevel=0.004), parent=fmir_piv)
        add_op(fast_box(f"_tpl_tx_fmir_gl_{int(sy)}", tmp_col, -0.022, -0.015, -0.070, 0.070, -0.038, 0.038, mats["lamp_reflector"], bevel=0.002), parent=fmir_piv)

    for wi, (wy0, wy1, wy2) in enumerate(((-0.44, -0.10, +0.20), (+0.12, +0.38, +0.62))):
        add_op(fast_cyl(f"_tpl_tx_wpiv_{wi}", tmp_col, (1.07, wy0, 0.922), 0.014, 0.024, mats["dark_iron"], verts=10))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_warm_{wi}", tmp_col, [(1.07, wy0, 0.930), (1.01, wy1, 0.975), (0.955, wy2, 1.028)], radius=0.0075, mat=mats["dark_iron"]))
        add_op(bkit.add_neon_tube_path(f"_tpl_tx_wbld_{wi}", tmp_col, [(1.03, wy0 + 0.14, 0.952), (0.98, wy1 + 0.08, 0.992), (0.945, wy2 + 0.04, 1.032)], radius=0.0060, mat=mats["rubber_wet"]))

    add_op(fast_cyl("_tpl_tx_exhaust", tmp_col, (-2.26, -0.52, 0.23), 0.026, 0.18, mats["weathered_steel"], rot=(0, math.pi * 0.5, 0), verts=10))

    # ------------------------------------------------------------------
    # G. RECESSED HORIZONTAL-SLAT CHROME GRILLE (FITTED CLEANLY BETWEEN ENLARGED HEADLAMPS!)
    # ------------------------------------------------------------------
    add_op(fast_box("_tpl_tx_gr_back", tmp_col, 2.20, 2.268, -0.408, 0.408, 0.548, 0.752, mats["lamp_housing"], bevel=0.005))
    add_op(fast_box("_tpl_tx_gr_t", tmp_col, 2.24, 2.292, -0.414, 0.414, 0.740, 0.764, mats["chrome"], bevel=0.005))
    add_op(fast_box("_tpl_tx_gr_b", tmp_col, 2.24, 2.292, -0.414, 0.414, 0.534, 0.558, mats["chrome"], bevel=0.005))
    for sy in (-1.0, 1.0):
        add_op(fast_box(f"_tpl_tx_gr_s_{int(sy)}", tmp_col, 2.24, 2.292, sy * 0.396, sy * 0.414, 0.536, 0.762, mats["chrome"], bevel=0.005))
    for k in range(6):
        gz_s = 0.572 + k * 0.031
        add_op(fast_box(f"_tpl_tx_hslat_{k:02d}", tmp_col, 2.256, 2.290, -0.400, 0.400, gz_s - 0.0055, gz_s + 0.0055, mats["chrome_bright"], bevel=0.002))
    for gy_v in (-0.22, 0.0, +0.22):
        add_op(fast_box(f"_tpl_tx_vrib_{gy_v:+.2f}", tmp_col, 2.248, 2.274, gy_v - 0.005, gy_v + 0.005, 0.554, 0.744, mats["dark_iron"]))
    _add_toyota_emblem("front_emblem", 2.296, 0.650, face_sign=+1.0, rx=0.054, rz=0.038)

    add_op(fast_box("_tpl_tx_rtrim", tmp_col, -2.286, -2.250, -0.38, 0.38, 0.745, 0.775, mats["chrome_bright"], bevel=0.004))

    _taxi_optics_template(tmp_col, mats, root, opaque_objs, brake_int_objs, tail_int_objs, lenses_front, lenses_rear_brake, lenses_rear_tail)

    # Rear license plate frame & white front plate (common across all taxis!)
    add_op(fast_box("_tpl_tx_pr_frame", tmp_col, -2.286, -2.255, -0.17, 0.17, 0.545, 0.735, mats["rubber_wet"], bevel=0.005))
    add_op(make_decal_plane("_tpl_tx_plate_front", tmp_col, 0.44, 0.115, mats["plate_white"], loc=(2.314, 0.0, 0.355), rot=(0.0, 0.0, +math.pi * 0.5)))

    # Bake merged template meshes (all in taxi-root local space -> 100% exact Object coords!)
    bpy.context.view_layer.update()
    rel_inv = root.matrix_world.inverted()
    me_body_opaque = _merge_objs_to_multimat_mesh(opaque_objs, f"{AREA}_tpl_taxi_body_opaque_me", rel_inv)
    me_body_glass = _merge_objs_to_multimat_mesh(glass_objs, f"{AREA}_tpl_taxi_body_glass_me", rel_inv)
    me_decals_common = _merge_objs_to_multimat_mesh(decals_common_objs, f"{AREA}_tpl_taxi_decals_common_me", rel_inv)
    me_decals_fender5 = _merge_objs_to_multimat_mesh(decals_fender5_objs, f"{AREA}_tpl_taxi_decals_fender5_me", rel_inv)
    me_forhire_left = _merge_objs_to_multimat_mesh(forhire_left_objs, f"{AREA}_tpl_taxi_forhire_left_me", rel_inv)
    me_forhire_right = _merge_objs_to_multimat_mesh(forhire_right_objs, f"{AREA}_tpl_taxi_forhire_right_me", rel_inv)
    me_brake_int = _merge_objs_to_multimat_mesh(brake_int_objs, f"{AREA}_tpl_taxi_brake_int_me", rel_inv)
    me_tail_int = _merge_objs_to_multimat_mesh(tail_int_objs, f"{AREA}_tpl_taxi_tail_int_me", rel_inv)

    # Extract shared lens specs (mesh, loc, rot) — each lens keeps its own local bounding box for Generated coords!
    def _extract_lens_specs(pairs):
        specs = []
        for sfx, lo in pairs:
            specs.append((sfx, lo.data, tuple(lo.location), tuple(lo.rotation_euler)))
        return specs

    front_lens_specs = _extract_lens_specs(lenses_front)
    rear_brake_specs = _extract_lens_specs(lenses_rear_brake)
    rear_tail_specs = _extract_lens_specs(lenses_rear_tail)

    # One shared rear license plate quad mesh (material assigned per taxi via object material slot link!)
    me_plate_rear = bpy.data.meshes.new(f"{AREA}_tpl_taxi_plate_rear_me")
    hw_p, hh_p = 0.31 * 0.5, 0.185 * 0.5
    me_plate_rear.from_pydata([(-hw_p, 0.0, -hh_p), (hw_p, 0.0, -hh_p), (hw_p, 0.0, hh_p), (-hw_p, 0.0, hh_p)], [], [(0, 1, 2, 3)])
    me_plate_rear.uv_layers.new(name="UVMap")
    for i_u, uv_p in enumerate(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        me_plate_rear.uv_layers.active.data[i_u].uv = uv_p
    me_plate_rear.materials.append(mats["plate_y1"])

    # Cleanly remove temporary template construction objects & collection
    all_tmp = (
        opaque_objs + glass_objs + decals_common_objs + decals_fender5_objs
        + forhire_left_objs + forhire_right_objs + brake_int_objs + tail_int_objs
        + [o for _, o in lenses_front] + [o for _, o in lenses_rear_brake] + [o for _, o in lenses_rear_tail]
        + extra_empties + [root]
    )
    seen_ids = set()
    for o in all_tmp:
        if id(o) in seen_ids:
            continue
        seen_ids.add(id(o))
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.scene.collection.children.unlink(tmp_col)
    bpy.data.collections.remove(tmp_col)

    tpl = dict(
        body_opaque=me_body_opaque,
        body_glass=me_body_glass,
        decals_common=me_decals_common,
        decals_fender5=me_decals_fender5,
        forhire_left=me_forhire_left,
        forhire_right=me_forhire_right,
        brake_int=me_brake_int,
        tail_int=me_tail_int,
        plate_rear=me_plate_rear,
        front_lenses=front_lens_specs,
        rear_brake_lenses=rear_brake_specs,
        rear_tail_lenses=rear_tail_specs,
    )
    _TAXI_TEMPLATE_CACHE["crown_comfort"] = tpl
    return tpl


def build_hk_taxi(col, mats, tag, x, y, yaw_deg, rear_plate_key="plate_y1", braking=True, spray_mode=None, forhire_side="left", fender_5seats=True):
    """Instances a sculpted, automotive-grade Hong Kong Toyota Crown Comfort taxi from ONE shared
    template mesh set (slashing 1,415 unique taxi meshes down to < 30 across all 5 taxis!) while keeping
    per-taxi rear license plate material, wheel rotation, practical lights & rain splash distinct."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    wb_half = 1.38
    tw_half = 0.7525
    z_fl = ground.z(x + wb_half * ca - tw_half * sa, y + wb_half * sa + tw_half * ca)
    z_fr = ground.z(x + wb_half * ca + tw_half * sa, y + wb_half * sa - tw_half * ca)
    z_rl = ground.z(x - wb_half * ca - tw_half * sa, y - wb_half * sa + tw_half * ca)
    z_rr = ground.z(x - wb_half * ca + tw_half * sa, y - wb_half * sa - tw_half * ca)
    z_front = 0.5 * (z_fl + z_fr)
    z_rear = 0.5 * (z_rl + z_rr)
    z_left = 0.5 * (z_fl + z_rl)
    z_right = 0.5 * (z_fr + z_rr)
    z_mid = 0.25 * (z_fl + z_fr + z_rl + z_rr) + 0.004
    pitch = math.atan2(z_rear - z_front, 2.0 * wb_half)
    roll = math.atan2(z_left - z_right, 2.0 * tw_half)

    root = bpy.data.objects.new(f"{AREA}_taxi_{tag}_root", None)
    root.location = (x, y, z_mid)
    root.rotation_euler = (roll, pitch, rad)
    col.objects.link(root)

    tpl = _get_taxi_template(mats)

    def _inst(sfx, me, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), shadow=True):
        o = bpy.data.objects.new(f"{AREA}_taxi_{tag}_{sfx}", me)
        o.location = loc
        o.rotation_euler = rot
        o.visible_shadow = shadow
        col.objects.link(o)
        o.parent = root
        return o

    _inst("body_opaque", tpl["body_opaque"])
    _inst("body_glass", tpl["body_glass"])
    _inst("decals_common", tpl["decals_common"], shadow=False)
    if fender_5seats:
        _inst("decals_fender5", tpl["decals_fender5"], shadow=False)
    _inst("forhire", tpl["forhire_right"] if forhire_side == "right" else tpl["forhire_left"], shadow=False)
    _inst("rear_int", tpl["brake_int"] if braking else tpl["tail_int"])

    # Shared fluted lens instances (individual local bounds preserve Generated-coord parabolic falloff!)
    for sfx, lme, lloc, lrot in tpl["front_lenses"]:
        _inst(sfx, lme, loc=lloc, rot=lrot)
    for sfx, lme, lloc, lrot in (tpl["rear_brake_lenses"] if braking else tpl["rear_tail_lenses"]):
        _inst(sfx, lme, loc=lloc, rot=lrot)

    # Per-taxi yellow rear HK license plate (shares 1 mesh datablock with object-linked material slot!)
    o_pr = _inst("plate_rear", tpl["plate_rear"], loc=(-2.290, 0.0, 0.64), rot=(0.0, 0.0, -math.pi * 0.5))
    o_pr.material_slots[0].link = 'OBJECT'
    o_pr.material_slots[0].material = mats[rear_plate_key]

    # Practical headlamps / brake lights per hero taxi
    for sy in (-1, 1):
        pre = f"{AREA}_taxi_{tag}_{sy}_"
        if tag == "corridor_C":
            _vehicle_practical(col, root, pre + "brake_light", sy, brake=True)
        if tag == "hero_A":
            _vehicle_practical(col, root, pre + "halogen_spot", sy, brake=False, beam_energy=330.0)
        elif tag == "bg_D":
            _vehicle_practical(col, root, pre + "halogen_spot", sy, brake=False, beam_energy=150.0)

    # 4 Full-Size 15" Grounded Multi-Spoke Wheels (reusing 3 shared wheel meshes!)
    wheel_r = 0.312
    wheel_w = 0.215
    wheel_pivs = []
    for wx in (-wb_half, wb_half):
        for sy in (-1.0, 1.0):
            wy = sy * (0.860 - wheel_w * 0.5)
            wp = _make_sculpted_wheel(
                col, mats, f"{AREA}_taxi_{tag}_w_{wx:.1f}_{int(sy)}",
                (wx, wy, wheel_r), sy, wheel_r=wheel_r, wheel_w=wheel_w, parent=root
            )
            wheel_pivs.append(wp)

    # Arcing Backlit Front-Tire Water Splash Fan (Shot 01 KF 3627) OR Soft Exhaust + Wet Tire Mist (Shot 05 LD 7281)!
    if spray_mode == "front_left":
        # 1) 4 Curved 3D arcing splash ribbons flaring upward & backward from front-left tire contact patch
        #    (merged into 1 clean mesh, ~2.5x stronger backlit visibility, ZERO floating white confetti dots!)
        bm_sp = bmesh.new()
        uv_sp = bm_sp.loops.layers.uv.new("UVMap")
        nu, nv = 16, 6
        for length, height, flare_y, pitch_lift, z_base, y_off in (
            (1.42, 0.44, 0.28, 0.11, 0.012, 0.870),  # Primary high backlit arcing spray curtain
            (1.24, 0.38, 0.42, 0.08, 0.008, 0.880),  # Outer wide flaring spray veil
            (1.06, 0.32, 0.16, 0.13, 0.018, 0.862),  # Inner wheel-arch hugging mist fan
            (1.36, 0.19, 0.34, 0.03, 0.006, 0.878),  # Low frothy contact-patch wet road wake
        ):
            grid_sp = []
            for iu in range(nu + 1):
                u = iu / nu
                px = (wb_half - 0.06) - length * u
                py_c = y_off + flare_y * (u ** 0.76)
                arc_z = pitch_lift * math.sin(min(1.0, u * 1.05) * math.pi * 0.86)
                col_v = []
                for iv in range(nv + 1):
                    v = iv / nv
                    py = py_c + 0.072 * math.sin(v * math.pi * 0.65) * (0.4 + 0.6 * u)
                    pz = z_base + arc_z + height * v * (0.55 + 0.45 * math.sin(min(1.0, u * 1.15) * math.pi * 0.82))
                    col_v.append(bm_sp.verts.new((px, py, pz)))
                grid_sp.append(col_v)
            for iu in range(nu):
                for iv in range(nv):
                    f = bm_sp.faces.new((grid_sp[iu][iv], grid_sp[iu + 1][iv], grid_sp[iu + 1][iv + 1], grid_sp[iu][iv + 1]))
                    u0, u1 = iu / nu, (iu + 1) / nu
                    v0, v1 = iv / nv, (iv + 1) / nv
                    for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                        lp[uv_sp].uv = uv
        bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
        me_sp = bpy.data.meshes.new(f"{AREA}_taxi_{tag}_spray_fan_me")
        bm_sp.to_mesh(me_sp); bm_sp.free()
        o_sp = bpy.data.objects.new(f"{AREA}_taxi_{tag}_spray_fan", me_sp)
        o_sp.data.materials.append(mats["water_spray_card"])
        set_smooth(o_sp)
        o_sp.visible_shadow = False
        col.objects.link(o_sp); o_sp.parent = root

        # 2) Forward-scattering volumetric spray mist core hugging road right behind front-left contact patch!
        for mi, (mloc, mscale, mrot) in enumerate((
            ((wb_half - 0.30, +0.96, 0.115), (0.86, 0.28, 0.22), (math.radians(-4.0), math.radians(8.0), math.radians(-12.0))),
            ((wb_half - 0.82, +1.08, 0.145), (1.04, 0.34, 0.26), (math.radians(-3.0), math.radians(5.0), math.radians(-14.0))),
        )):
            bm_ms = bmesh.new()
            bmesh.ops.create_uvsphere(bm_ms, u_segments=16, v_segments=12, radius=0.5)
            bmesh.ops.scale(bm_ms, vec=mscale, verts=bm_ms.verts)
            bmesh.ops.recalc_face_normals(bm_ms, faces=bm_ms.faces)
            me_ms = bpy.data.meshes.new(f"{AREA}_taxi_{tag}_spray_mist_{mi}_me")
            bm_ms.to_mesh(me_ms); bm_ms.free()
            o_ms = bpy.data.objects.new(f"{AREA}_taxi_{tag}_spray_mist_{mi}", me_ms)
            o_ms.location = mloc
            o_ms.rotation_euler = mrot
            o_ms.data.materials.append(mats["water_spray_mist"])
            set_smooth(o_ms)
            o_ms.visible_shadow = False
            col.objects.link(o_ms); o_ms.parent = root
    elif spray_mode == "rear":
        for ei, (eloc, escale, erot) in enumerate((
            ((-2.56, -0.52, 0.25), (0.95, 0.48, 0.38), (0.0, math.radians(-8.0),  math.radians(4.0))),
            ((-3.12, -0.46, 0.36), (1.35, 0.72, 0.56), (0.0, math.radians(-12.0), math.radians(10.0))),
            ((-2.15, -0.78, 0.13), (1.10, 0.36, 0.24), (0.0, math.radians(-4.0),  0.0)),
            ((-2.15, +0.78, 0.13), (1.10, 0.36, 0.24), (0.0, math.radians(-4.0),  0.0)),
        )):
            bm_ex = bmesh.new()
            bmesh.ops.create_uvsphere(bm_ex, u_segments=16, v_segments=12, radius=0.5)
            bmesh.ops.scale(bm_ex, vec=escale, verts=bm_ex.verts)
            bmesh.ops.recalc_face_normals(bm_ex, faces=bm_ex.faces)
            me_ex = bpy.data.meshes.new(f"{AREA}_taxi_{tag}_exhaust_vol_{ei}_me")
            bm_ex.to_mesh(me_ex); bm_ex.free()
            o_ex = bpy.data.objects.new(f"{AREA}_taxi_{tag}_exhaust_vol_{ei}", me_ex)
            o_ex.location = eloc
            o_ex.rotation_euler = erot
            o_ex.data.materials.append(mats["exhaust_vol"])
            set_smooth(o_ex)
            o_ex.visible_shadow = False
            col.objects.link(o_ex); o_ex.parent = root

    return root, wheel_pivs


# ==============================================================================
# 2. ICONIC HONG KONG DOUBLE-DECKER BUS (RECESSED WINDOWS, REAL INTERIOR & LOUVERS)
# ==============================================================================
def build_hk_double_decker_bus(col, mats, x=31.5, y=9.8, yaw_deg=0.0):
    """Authentic Hong Kong KMB/Citybus double-decker bus facing +X:
    recessed upper & lower deck windows with semi-transmissive tinted glass revealing real 3D
    dark seat rows & 4 passenger silhouettes, warm cabin ceiling lights, rear engine louver grille,
    side body trim seams, multi-lamp rear taillight clusters & glowing amber '296C' LED box."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    z_f = ground.z(x + 3.4 * ca, y + 3.4 * sa)
    z_r = ground.z(x - 3.4 * ca, y - 3.4 * sa)
    z_mid = 0.5 * (z_f + z_r)
    pitch = math.atan2(z_r - z_f, 6.8)

    root = bpy.data.objects.new(f"{AREA}_hk_bus_root", None)
    root.location = (x, y, z_mid)
    root.rotation_euler = (0.0, pitch, rad)
    col.objects.link(root)

    hx, hy = 5.50, 1.18

    def pbox(nm, x0, x1, y0, y1, z0, z1, mat, bevel=0.025):
        o = fast_box(f"{AREA}_bus_{nm}", col, x0, x1, y0, y1, z0, z1, mat, bevel=bevel)
        o.parent = root
        if bevel>=.018: _weighted_finish(o)
        return o

    # Solid lower chassis & maroon lower skirt (z = 0.34 .. 1.24)
    pbox("skirt_red", -hx, hx, -hy, hy, 0.34, 1.24, mats["bus_red"], bevel=0.032)
    # Mid structural waist band separating lower & upper decks (z = 2.20 .. 2.66)
    pbox("waist_gold", -hx, hx, -hy, hy, 2.20, 2.40, mats["bus_gold"], bevel=0.02)
    pbox("waist_red", -hx - 0.01, hx + 0.01, -hy - 0.01, hy + 0.01, 2.38, 2.66, mats["bus_red"], bevel=0.018)
    # Upper roof header & curved roof cap (z = 3.88 .. 4.36)
    pbox("header_gold", -hx, hx, -hy, hy, 3.88, 4.30, mats["bus_gold"], bevel=0.045)
    pbox("roof_cap", -hx + 0.12, hx - 0.12, -hy + 0.08, hy - 0.08, 4.26, 4.36, mats["bus_cream"], bevel=0.025)
    # Roof AC unit pods
    pbox("ac_pod1", -2.2, 2.0, -0.78, 0.78, 4.32, 4.58, mats["weathered_steel"], bevel=0.04)
    pbox("ac_pod2", -4.4, -2.8, -0.68, 0.68, 4.32, 4.50, mats["dark_iron"], bevel=0.03)
    # Front & rear heavy bumpers
    pbox("bump_r", -hx - 0.08, -hx + 0.04, -hy - 0.02, hy + 0.02, 0.32, 0.60, mats["rubber_wet"], bevel=0.022)
    pbox("bump_f", hx - 0.04, hx + 0.08, -hy - 0.02, hy + 0.02, 0.32, 0.60, mats["rubber_wet"], bevel=0.022)

    # Corner structural pillars (front & rear corners on BOTH decks, leaving REAL OPEN recessed window bays!)
    for cx0, cx1, nm in ((-hx, -hx + 0.34, "r"), (hx - 0.34, hx, "f")):
        for sy in (-1.0, 1.0):
            pbox(f"cpost_lo_{nm}_{int(sy)}", cx0, cx1, sy * (hy - 0.22), sy * hy, 1.22, 2.22, mats["bus_gold"], bevel=0.018)
            pbox(f"cpost_hi_{nm}_{int(sy)}", cx0, cx1, sy * (hy - 0.22), sy * hy, 2.64, 3.90, mats["bus_gold"], bevel=0.018)
    # Rear lower engine compartment solid bay (z=1.22..2.22 at rear x=-hx..-3.8)
    pbox("rear_eng_bay", -hx, -3.9, -hy, hy, 1.22, 2.22, mats["bus_gold"], bevel=0.02)

    # REAL 3D UPPER & LOWER DECK INTERIORS (visible behind recessed semi-transmissive tinted glass!)
    # Warm cabin ceiling light panels & subtly lit upper interior bulkhead so passenger silhouettes read crisply!
    pbox("lo_ceil_lit", -3.6, 4.8, -0.36, 0.36, 2.15, 2.20, mats["bus_ceil_light"], bevel=0.005)
    pbox("hi_ceil_lit", -5.0, 4.8, -0.42, 0.42, 3.82, 3.88, mats["bus_ceil_light"], bevel=0.005)
    pbox("hi_wall_mid", -3.2, -3.1, -1.04, 1.04, 2.68, 3.84, mats["bus_cabin_wall"], bevel=0.005)
    # Real 3D dark seat rows & stainless vertical stanchion grab poles on BOTH decks!
    for rx in (-4.4, -3.4, -2.4, -1.4, -0.4, 0.6, 1.6, 2.6, 3.6):
        # Upper deck twin seat rows (left & right of central aisle)
        for sy in (-1.0, 1.0):
            pbox(f"seat_hi_{rx:.1f}_{int(sy)}", rx - 0.12, rx + 0.08, sy * 0.28, sy * 1.02, 2.72, 3.44, mats["bus_seat"], bevel=0.025)
        if rx > -3.6:
            for sy in (-1.0, 1.0):
                pbox(f"seat_lo_{rx:.1f}_{int(sy)}", rx - 0.12, rx + 0.08, sy * 0.28, sy * 1.02, 1.28, 1.92, mats["bus_seat"], bevel=0.025)
    for px in (-4.0, -1.8, 0.6, 2.8):
        for sy in (-1.0, 1.0):
            fast_cyl(f"{AREA}_bus_pole_hi_{px:.1f}_{int(sy)}", col, (px, sy * 0.26, 3.26), 0.018, 1.18, mats["hubcap_silver"], verts=8).parent = root

    # 4 Seated Passenger Silhouettes inside upper & lower decks (clearly silhouetted against warm ceiling strip!)
    pass_spots = [
        (-4.52, -0.58, 3.16),  # rear upper window left passenger (directly visible in f1150!)
        (-4.52, +0.48, 3.16),  # rear upper window right passenger (directly visible in f1150!)
        (-2.52, -0.62, 3.16),  # mid upper left passenger
        (-1.52, +0.60, 1.68),  # lower deck right passenger
    ]
    for idx, (px, py, pz) in enumerate(pass_spots):
        pbox(f"pass_t_{idx}", px - 0.12, px + 0.10, py - 0.18, py + 0.18, pz - 0.18, pz + 0.22, mats["driver_coat"], bevel=0.04)
        bm_ph = bmesh.new()
        bmesh.ops.create_uvsphere(bm_ph, u_segments=10, v_segments=8, radius=0.10)
        bmesh.ops.translate(bm_ph, vec=(px, py, pz + 0.34), verts=bm_ph.verts)
        me_ph = bpy.data.meshes.new(f"{AREA}_bus_pass_h_{idx}_me")
        bm_ph.to_mesh(me_ph); bm_ph.free()
        oph = bpy.data.objects.new(f"{AREA}_bus_pass_h_{idx}", me_ph)
        oph.data.materials.append(mats["driver_hair"])
        set_smooth(oph); col.objects.link(oph); oph.parent = root

    # Recessed Side Window Frames, Semi-Transmissive Tinted Glass & Side Body Trim Seams!
    for sy in (-1.0, 1.0):
        # Recessed dark window frames + thin transmissive glass panes (inset 28mm inside outer body!)
        y_gl = sy * (hy - 0.028)
        pts_lo = [(-3.9, y_gl, 1.24), (5.14, y_gl, 1.24), (5.14, y_gl, 2.20), (-3.9, y_gl, 2.20)]
        pts_hi = [(-5.14, y_gl, 2.66), (5.14, y_gl, 2.66), (5.14, y_gl, 3.88), (-5.14, y_gl, 3.88)]
        if sy < 0:
            pts_lo = pts_lo[::-1]; pts_hi = pts_hi[::-1]
        _make_thin_glass_pane(f"{AREA}_bus_win_lo_{int(sy)}", col, pts_lo, 0.008, mats["bus_glass"], root)
        _make_thin_glass_pane(f"{AREA}_bus_win_hi_{int(sy)}", col, pts_hi, 0.008, mats["bus_glass"], root)
        # Window mullions & recessed dark perimeter rubber gaskets
        for wx in (-5.14, -3.9, -2.6, -1.3, 0.0, 1.3, 2.6, 3.9, 5.14):
            if wx >= -3.9:
                pbox(f"mul_l_{int(sy)}_{wx:.1f}", wx - 0.055, wx + 0.055, sy * (hy - 0.04), sy * (hy + 0.005), 1.22, 2.22, mats["rubber_wet"], bevel=0.004)
            pbox(f"mul_h_{int(sy)}_{wx:.1f}", wx - 0.055, wx + 0.055, sy * (hy - 0.04), sy * (hy + 0.005), 2.64, 3.90, mats["rubber_wet"], bevel=0.004)
        # Horizontal side body aluminum rub strips & vertical panel seams
        for sz in (0.72, 1.22, 2.40, 2.65, 3.89):
            pbox(f"strim_{int(sy)}_{sz:.2f}", -hx + 0.05, hx - 0.05, sy * (hy - 0.005), sy * (hy + 0.016), sz - 0.012, sz + 0.012, mats["weathered_steel"], bevel=0.003)
        for sx_p in (-4.0, -2.0, 0.0, 2.0, 4.0):
            pbox(f"pseam_{int(sy)}_{sx_p:.1f}", sx_p - 0.004, sx_p + 0.004, sy * (hy - 0.005), sy * (hy + 0.008), 0.36, 1.22, mats["panel_gap"])

    # Rear Upper Deck Recessed Window Frame + Semi-Transmissive Tinted Glass (directly visible in f1150!)
    # Dark outer rubber bezel recessed into rear wall
    pbox("rw_frm_t", -hx - 0.015, -hx + 0.06, -0.98, 0.98, 3.80, 3.90, mats["rubber_wet"], bevel=0.006)
    pbox("rw_frm_b", -hx - 0.015, -hx + 0.06, -0.98, 0.98, 2.74, 2.84, mats["rubber_wet"], bevel=0.006)
    for sy in (-1.0, 1.0):
        pbox(f"rw_frm_s_{int(sy)}", -hx - 0.015, -hx + 0.06, sy * 0.90, sy * 0.98, 2.74, 3.90, mats["rubber_wet"], bevel=0.006)
    _make_thin_glass_pane(
        f"{AREA}_bus_rear_glass", col,
        [(-hx + 0.032, 0.90, 2.84), (-hx + 0.032, -0.90, 2.84), (-hx + 0.032, -0.90, 3.80), (-hx + 0.032, 0.90, 3.80)],
        0.008, mats["bus_glass"], root
    )

    # Glowing amber '296C' LED route display box prominently in upper-deck header (clearly visible above Minibus in Shot 05!)
    pbox("rear_led_frm", -hx - 0.032, -hx + 0.02, -0.52, 0.52, 3.88, 4.26, mats["dark_iron"], bevel=0.008)
    make_decal_plane(
        f"{AREA}_bus_led_rear", col,
        1.02, 0.35, mats["bus_led"],
        loc=(-hx - 0.036, 0.0, 4.07),
        rot=(0.0, 0.0, -math.pi * 0.5)
    ).parent = root

    # Front windshields & front 296C LED box
    _make_thin_glass_pane(f"{AREA}_bus_fws_lo", col, [(hx - 0.03, -0.96, 1.24), (hx - 0.03, 0.96, 1.24), (hx - 0.03, 0.96, 2.22), (hx - 0.03, -0.96, 2.22)], 0.008, mats["bus_glass"], root)
    _make_thin_glass_pane(f"{AREA}_bus_fws_hi", col, [(hx - 0.03, -0.96, 2.82), (hx - 0.03, 0.96, 2.82), (hx - 0.03, 0.96, 3.86), (hx - 0.03, -0.96, 3.86)], 0.008, mats["bus_glass"], root)
    make_decal_plane(f"{AREA}_bus_led_front", col, 1.10, 0.34, mats["bus_led"], loc=(hx + 0.026, 0.0, 2.56), rot=(0.0, 0.0, +math.pi * 0.5)).parent = root

    # Rear Engine Louver Grille (recessed dark pocket + 8 horizontal angled vent slats + hatch seams!)
    pbox("eng_pocket", -hx - 0.012, -hx + 0.04, -0.76, 0.76, 0.66, 1.62, mats["lamp_housing"], bevel=0.006)
    for k in range(8):
        lz = 0.72 + k * 0.115
        sl = pbox(f"eng_louver_{k}", -hx - 0.024, -hx + 0.005, -0.72, 0.72, lz, lz + 0.035, mats["weathered_steel"], bevel=0.004)
        sl.rotation_euler = (0.0, math.radians(-18.0), 0.0)
    # Rear maintenance panel seams
    pbox("rear_seam_t", -hx - 0.008, -hx + 0.008, -0.84, 0.84, 1.72, 1.732, mats["panel_gap"], bevel=0.0)
    for sy in (-1.0, 1.0):
        pbox(f"rear_seam_s_{int(sy)}", -hx - 0.008, -hx + 0.008, sy * 0.83, sy * 0.842, 0.62, 1.73, mats["panel_gap"], bevel=0.0)

    # Yellow HK rear bus license plate ('KZ 6182')
    pbox("plate_frm", -hx - 0.026, -hx - 0.005, -0.21, 0.21, 1.78, 2.04, mats["rubber_wet"], bevel=0.004)
    make_decal_plane(
        f"{AREA}_bus_plate_rear", col,
        0.38, 0.22, mats["plate_ybus"],
        loc=(-hx - 0.030, 0.0, 1.91),
        rot=(0.0, 0.0, -math.pi * 0.5)
    ).parent = root

    # Proper Multi-Lamp Recessed Rear Taillight Clusters (stacked brake, tail, amber turn, reverse + roof markers!)
    for sy in (-1.0, 1.0):
        pbox(f"rtl_hsg_{int(sy)}", -hx - 0.024, -hx + 0.02, sy * 0.86, sy * 1.11, 0.68, 1.32, mats["lamp_housing"], bevel=0.008)
        # Stacked recessed lamp pods: reverse (bottom), tail/brake (mid), brake (mid-high), amber turn (top)
        pods = [
            ("rev",  0.72, 0.84, mats["lens_clear_fluted"], None),
            ("tail", 0.86, 1.00, mats["lens_red_brake"],    mats["bulb_red_core"]),
            ("brk",  1.02, 1.15, mats["lens_red_brake"],    mats["bulb_red_core"]),
            ("amb",  1.17, 1.29, mats["lens_amber_turn"],   None),
        ]
        for pnm, z0, z1, lmat, bmat in pods:
            pbox(f"rtl_{pnm}_ref_{int(sy)}", -hx - 0.018, -hx + 0.005, sy * 0.89, sy * 1.08, z0 + 0.01, z1 - 0.01, mats["lamp_reflector"], bevel=0.003)
            if bmat:
                fast_cyl(f"{AREA}_bus_rtl_{pnm}_b_{int(sy)}", col, (-hx - 0.020, sy * 0.985, 0.5 * (z0 + z1)), 0.022, 0.018, bmat, rot=(0, math.pi * 0.5, 0), verts=10).parent = root
            pbox(f"rtl_{pnm}_l_{int(sy)}", -hx - 0.032, -hx - 0.022, sy * 0.88, sy * 1.09, z0, z1, lmat, bevel=0.004)
        # Upper roof corner red marker lamps
        pbox(f"rear_mkr_h_{int(sy)}", -hx - 0.022, -hx + 0.01, sy * 0.95, sy * 1.12, 4.02, 4.16, mats["lamp_housing"], bevel=0.005)
        pbox(f"rear_mkr_l_{int(sy)}", -hx - 0.030, -hx - 0.020, sy * 0.97, sy * 1.10, 4.04, 4.14, mats["lens_red_brake"], bevel=0.004)
        # Front warm headlights
        pbox(f"front_hl_{int(sy)}", hx - 0.01, hx + 0.03, sy * 0.76, sy * 1.06, 0.70, 0.92, mats["lens_headlight"], bevel=0.008)

    # 6 Grounded Heavy Bus Tires (front axle + twin rear axles)
    wr = 0.50
    for ax in (3.45, -2.55, -3.95):
        for sy in (-1.0, 1.0):
            t = fast_cyl(
                f"{AREA}_bus_tire_{ax:.1f}_{int(sy)}", col,
                (ax, sy * (hy - 0.14), wr), wr, 0.28, mats["tire"],
                rot=(math.pi * 0.5, 0.0, 0.0), verts=22, bevel=0.04
            )
            set_smooth(t); t.parent = root
            h = fast_cyl(
                f"{AREA}_bus_hub_{ax:.1f}_{int(sy)}", col,
                (ax, sy * (hy - 0.01), wr), wr * 0.52, 0.05, mats["hubcap_silver"],
                rot=(math.pi * 0.5, 0.0, 0.0), verts=16
            )
            set_smooth(h); h.parent = root


# ==============================================================================
# 3. WEATHERED HONG KONG PEDESTRIAN GUARDRAILS (FOOTPLATES, WELD JOINTS, GAPS)
# ==============================================================================
def build_hk_guardrail_run(col, mats, tag, x_start, x_end, y, mat_key="guardrail_yb", panel_len=1.52):
    """Weathered curved-corner tubular steel Hong Kong pedestrian guardrails with bolted base
    footplates, welded rail joint sleeves & chipped weathered paint."""
    total = x_end - x_start
    if total < 0.6:
        return
    n_panels = max(1, int(round(total / panel_len)))
    gap = 0.085
    actual_len = (total - gap * (n_panels - 1)) / n_panels
    tube_r = 0.025
    infill_r = 0.015
    rail_h = 1.04
    mat = mats[mat_key]

    for i in range(n_panels):
        px0 = x_start + i * (actual_len + gap)
        px1 = px0 + actual_len
        xm = 0.5 * (px0 + px1)
        gz = ground.z(xm, y)

        root = bpy.data.objects.new(f"{AREA}_rail_{tag}_{i:02d}_root", None)
        root.location = (xm, y, gz)
        col.objects.link(root)

        hw = actual_len * 0.5
        cr = 0.14  # iconic HK rounded upper corners

        # Outer continuous curved-corner tubular hoop
        pts = [
            (-hw, 0.0, 0.0),
            (-hw, 0.0, rail_h - cr),
            (-hw + cr * 0.14, 0.0, rail_h - cr * 0.50),
            (-hw + cr * 0.50, 0.0, rail_h - cr * 0.14),
            (-hw + cr, 0.0, rail_h),
            (+hw - cr, 0.0, rail_h),
            (+hw - cr * 0.50, 0.0, rail_h - cr * 0.14),
            (+hw - cr * 0.14, 0.0, rail_h - cr * 0.50),
            (+hw, 0.0, rail_h - cr),
            (+hw, 0.0, 0.0),
        ]
        hoop = bkit.add_neon_tube_path(f"{AREA}_rail_{tag}_{i:02d}_hoop", col, pts, radius=tube_r, mat=mat)
        hoop.parent = root

        # Lower horizontal rail (z = 0.22m) + welded end joint collars!
        bot_bar = bkit.add_neon_tube_path(
            f"{AREA}_rail_{tag}_{i:02d}_bot", col,
            [(-hw, 0.0, 0.22), (+hw, 0.0, 0.22)], radius=0.018, mat=mat
        )
        bot_bar.parent = root
        for sx in (-hw, +hw):
            # Welded T-joint collar ring at bottom horizontal bar & upper knee
            w_j = fast_cyl(f"{AREA}_rail_{tag}_{i:02d}_wj_{sx:+.2f}", col, (sx, 0.0, 0.22), 0.032, 0.055, mats["dark_iron"], verts=10)
            w_j.parent = root

        # 3 Vertical tubular infill bars + welded top/bottom joint collars
        for u in (-0.52, 0.0, 0.52):
            vx = u * hw
            vb = bkit.add_neon_tube_path(
                f"{AREA}_rail_{tag}_{i:02d}_v_{u:+.2f}", col,
                [(vx, 0.0, 0.22), (vx, 0.0, rail_h - 0.01)], radius=infill_r, mat=mat
            )
            vb.parent = root
            for wz in (0.23, rail_h - 0.025):
                c_w = fast_cyl(f"{AREA}_rail_{tag}_{i:02d}_cw_{u:+.2f}_{wz:.2f}", col, (vx, 0.0, wz), 0.022, 0.028, mats["weathered_steel"], verts=8)
                c_w.parent = root

        # Bolted rectangular steel base footplates with 4 corner anchor bolts!
        for sx in (-hw, +hw):
            fp = fast_box(f"{AREA}_rail_{tag}_{i:02d}_fp_{sx:+.2f}", col, sx - 0.068, sx + 0.068, -0.058, 0.058, 0.0, 0.016, mats["dark_iron"], bevel=0.003)
            fp.parent = root
            fl = fast_cyl(f"{AREA}_rail_{tag}_{i:02d}_fl_{sx:+.2f}", col, (sx, 0.0, 0.028), 0.038, 0.032, mats["weathered_steel"], verts=10)
            fl.parent = root
            for bx in (-0.046, 0.046):
                for by in (-0.038, 0.038):
                    bt = fast_cyl(f"{AREA}_rail_{tag}_{i:02d}_bt_{sx:+.2f}_{bx:+.2f}_{by:+.2f}", col, (sx + bx, by, 0.020), 0.008, 0.012, mats["weathered_steel"], verts=6)
                    bt.parent = root


# ==============================================================================
# 4. WEATHERED DOMED ORANGE HONG KONG STREET LITTER BIN (#B84316, STICKERS, RIM)
# ==============================================================================
def build_hk_orange_bin(col, mats, tag, x, y, yaw_deg=0.0):
    """Weathered desaturated orange (#B84316) HK FEHD fiberglass litter bin with TRUE curved
    recessed throw-in openings cut directly into the cylinder mesh, thick beveled fiberglass rim,
    scuffed dark base grime band, ashtray dish & old torn sticker residue patches."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_hkbin_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    # Lathe fiberglass body profile (z=0.02..0.94, max radius 0.242m) WITH true recessed throw-in cutouts
    # on +Y (seg indices 6..10 out of 32) and -Y (seg indices 22..26 out of 32) at z = 0.53..0.69!
    segs = 32
    prof = [
        (0.244, 0.02), (0.246, 0.06), (0.236, 0.095), (0.239, 0.36),
        (0.241, 0.515),  # idx 4: below rim
        (0.242, 0.535),  # idx 5: mouth bottom
        (0.242, 0.695),  # idx 6: mouth top
        (0.240, 0.718),  # idx 7: above rim
        (0.234, 0.760), (0.216, 0.815), (0.186, 0.865), (0.140, 0.905),
        (0.092, 0.932), (0.072, 0.938), (0.064, 0.916), (0.005, 0.916),
    ]
    # Segment ranges forming the curved front (+Y -> s=8 center -> 6..9) & back (-Y -> s=24 center -> 22..25) openings
    mouth_segs = {6, 7, 8, 9, 22, 23, 24, 25}

    bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)

    # Build outer fiberglass shell, SKIPPING the curved throw-in mouth faces (i == 5, s in mouth_segs)
    # and gently puffing the molded fiberglass rim ring around the cutout for a thicker beveled lip!
    mouth_faces = []
    for i in range(len(rings) - 1):
        for s in range(segs):
            s2 = (s + 1) % segs
            if i == 5 and s in mouth_segs:
                # Build recessed curved dark pocket extruded inward by 0.08m into the hollow liner!
                v0, v1, v2, v3 = rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]
                in_r = 0.165
                a0 = 2.0 * math.pi * s / segs
                a1 = 2.0 * math.pi * s2 / segs
                vi0 = bm.verts.new((in_r * math.cos(a0), in_r * math.sin(a0), prof[i][1]))
                vi1 = bm.verts.new((in_r * math.cos(a1), in_r * math.sin(a1), prof[i][1]))
                vi2 = bm.verts.new((in_r * math.cos(a1), in_r * math.sin(a1), prof[i + 1][1]))
                vi3 = bm.verts.new((in_r * math.cos(a0), in_r * math.sin(a0), prof[i + 1][1]))
                # Inner dark back wall + top/bottom recessed bevel walls
                for q in ((vi0, vi1, vi2, vi3), (v0, v1, vi1, vi0), (vi3, vi2, v2, v3)):
                    f_in = bm.faces.new(q)
                    f_in.material_index = 1  # interior_dark!
                if s in (6, 22):
                    f_l = bm.faces.new((v0, vi0, vi3, v3))
                    f_l.material_index = 1
                if s in (9, 25):
                    f_r = bm.faces.new((vi1, v1, v2, vi2))
                    f_r.material_index = 1
                continue
            f = bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
            f.material_index = 0

    bmesh.ops.contextual_create(bm, geom=rings[0])
    bmesh.ops.contextual_create(bm, geom=rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{AREA}_hkbin_{tag}_body_me")
    bm.to_mesh(me); bm.free()
    add_uv_box(me, scale=1.0)
    body = bpy.data.objects.new(f"{AREA}_hkbin_{tag}_body", me)
    body.data.materials.append(mats["hk_bin_orange"])
    body.data.materials.append(mats["interior_dark"])
    set_smooth(body)
    col.objects.link(body); body.parent = root

    # Smooth curved beveled fiberglass rim loop hugging the cylinder around BOTH throw-in openings!
    for mouth_center_deg in (90.0, 270.0):
        c_rad = math.radians(mouth_center_deg)
        half_ang = 2.0 * math.pi * (2.05 / segs)
        r_rim = 0.2435
        rim_pts = []
        # Bottom curved arc -> right edge -> top curved arc -> left edge -> close
        for k in range(7):
            a = c_rad - half_ang + (2.0 * half_ang) * (k / 6.0)
            rim_pts.append((r_rim * math.cos(a), r_rim * math.sin(a), 0.533))
        for k in range(1, 5):
            a = c_rad + half_ang
            rim_pts.append((r_rim * math.cos(a), r_rim * math.sin(a), 0.533 + 0.164 * (k / 4.0)))
        for k in range(1, 7):
            a = c_rad + half_ang - (2.0 * half_ang) * (k / 6.0)
            rim_pts.append((r_rim * math.cos(a), r_rim * math.sin(a), 0.697))
        for k in range(1, 5):
            a = c_rad - half_ang
            rim_pts.append((r_rim * math.cos(a), r_rim * math.sin(a), 0.697 - 0.164 * (k / 4.0)))
        rim_o = bkit.add_neon_tube_path(
            f"{AREA}_hkbin_{tag}_rim_{int(mouth_center_deg)}", col,
            rim_pts, radius=0.014, mat=mats["hk_bin_orange"]
        )
        rim_o.parent = root

    # Heavy dark rubber base bumper ring resting flush on ground.z()
    base = fast_cyl(f"{AREA}_hkbin_{tag}_base", col, (0.0, 0.0, 0.022), 0.248, 0.044, mats["rubber_wet"], verts=28, bevel=0.008)
    set_smooth(base); base.parent = root

    # Top weathered metal ashtray insert ring in dome depression
    ash = fast_cyl(f"{AREA}_hkbin_{tag}_ashtray", col, (0.0, 0.0, 0.928), 0.074, 0.016, mats["weathered_steel"], verts=20)
    ash.parent = root

    # Subtle weathered torn sticker residue patches hugging front-facing (+Y ~ 90 deg) lower fiberglass body!
    for st_i, (ang_deg, z_c, w_s, h_s) in enumerate(((68.0, 0.34, 0.12, 0.13), (114.0, 0.27, 0.09, 0.10), (248.0, 0.36, 0.11, 0.12))):
        bm_s = bmesh.new()
        uv_l = bm_s.loops.layers.uv.new("UVMap")
        r_d = 0.2435
        a0 = math.radians(ang_deg)
        d_ang = w_s / r_d
        cols_s = []
        for k in range(7):
            u = k / 6.0
            a = a0 + (u - 0.5) * d_ang
            cols_s.append([
                bm_s.verts.new((r_d * math.cos(a), r_d * math.sin(a), z_c - h_s * 0.5)),
                bm_s.verts.new((r_d * math.cos(a), r_d * math.sin(a), z_c + h_s * 0.5)),
            ])
        for k in range(6):
            f = bm_s.faces.new((cols_s[k][0], cols_s[k + 1][0], cols_s[k + 1][1], cols_s[k][1]))
            u0, u1 = k / 6.0, (k + 1) / 6.0
            for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
                lp[uv_l].uv = uv
        bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
        me_s = bpy.data.meshes.new(f"{AREA}_hkbin_{tag}_stk_{st_i}_me")
        bm_s.to_mesh(me_s); bm_s.free()
        os_ = bpy.data.objects.new(f"{AREA}_hkbin_{tag}_stk_{st_i}", me_s)
        os_.data.materials.append(mats["hk_bin_sticker"])
        os_.visible_shadow = False
        set_smooth(os_); col.objects.link(os_); os_.parent = root

    # Molded lower vertical clasp / lock latch detail on side (+X)
    latch = fast_box(f"{AREA}_hkbin_{tag}_latch", col, 0.232, 0.256, -0.025, 0.025, 0.34, 0.44, mats["weathered_steel"], bevel=0.005)
    latch.parent = root


# ==============================================================================
# 5. HONG KONG GALVANIZED GREY CURVED-ARM STREETLAMPS (NO EXTRA LIGHT OBJECTS)
# ==============================================================================
def build_hk_streetlamp(col, mats, tag, x, y, h=6.8, arm_dir_y=1.0):
    """Tall galvanized grey HK urban curved-arm streetlamp with warm sodium-orange (#ED8936)
    glowing lantern lens (emissive geometry only; LIGHT owns lamp lights)."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_hklamp_{tag}_root", None)
    root.location = (x, y, gz)
    col.objects.link(root)

    # Galvanized steel stepped lower base sleeve + inspection access hatch
    b0 = fast_cyl(f"{AREA}_hklamp_{tag}_base", col, (0, 0, 0.60), 0.115, 1.20, mats["galv_steel"], verts=14)
    set_smooth(b0); b0.parent = root
    hatch = fast_box(f"{AREA}_hklamp_{tag}_hatch", col, -0.055, 0.055, -0.125, -0.105, 0.42, 0.88, mats["dark_iron"], bevel=0.004)
    hatch.parent = root

    # Tall slender tapered galvanized mast
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.082, radius2=0.044, depth=h - 1.25)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.15 + (h - 1.25) * 0.5))
    me = bpy.data.meshes.new(f"{AREA}_hklamp_{tag}_post_me")
    bm.to_mesh(me); bm.free()
    add_uv_box(me)
    post = bpy.data.objects.new(f"{AREA}_hklamp_{tag}_post", me)
    post.data.materials.append(mats["galv_steel"])
    set_smooth(post); col.objects.link(post); post.parent = root

    # Sweeping HK tubular curved outreach arm over street
    arm_pts = [
        (0.0, 0.0, h - 0.40),
        (0.0, arm_dir_y * 0.22, h + 0.06),
        (0.0, arm_dir_y * 0.72, h + 0.34),
        (0.0, arm_dir_y * 1.38, h + 0.44),
        (0.0, arm_dir_y * 1.78, h + 0.42),
    ]
    arm = bkit.add_neon_tube_path(f"{AREA}_hklamp_{tag}_arm", col, arm_pts, radius=0.028, mat=mats["galv_steel"])
    arm.parent = root

    # Urban cobra-head lantern housing + warm sodium-orange (#ED8936) glowing lens
    ly = arm_dir_y * 1.88
    lz = h + 0.40
    hood = fast_box(f"{AREA}_hklamp_{tag}_hood", col, -0.16, 0.16, ly - 0.32, ly + 0.32, lz, lz + 0.14, mats["galv_steel"], bevel=0.032)
    set_smooth(hood); hood.parent = root
    lens = fast_box(f"{AREA}_hklamp_{tag}_lens", col, -0.12, 0.12, ly - 0.24, ly + 0.24, lz - 0.045, lz + 0.01, mats["sodium_lens"], bevel=0.016)
    set_smooth(lens); lens.parent = root
    core = fast_box(f"{AREA}_hklamp_{tag}_core", col, -0.07, 0.07, ly - 0.13, ly + 0.13, lz - 0.052, lz - 0.02, mats["sodium_core"], bevel=0.008)
    core.parent = root


# ==============================================================================
# 6. HK STREET NAME PLAQUES, BUS STOP POLE & TRAFFIC SIGNALS
# ==============================================================================
def build_hk_street_sign_pole(col, mats, tag, x, y, yaw_deg=0.0):
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_stsign_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    pole = fast_cyl(f"{AREA}_stsign_{tag}_pole", col, (0, 0, 1.48), 0.032, 2.96, mats["hk_green_pole"], verts=12)
    pole.parent = root
    base = fast_cyl(f"{AREA}_stsign_{tag}_base", col, (0, 0, 0.05), 0.068, 0.10, mats["dark_iron"], verts=12)
    base.parent = root
    # Classic HK T-mounted metal street name plaque (double-sided!)
    box = fast_box(f"{AREA}_stsign_{tag}_plaque", col, -0.44, 0.44, -0.022, 0.022, 2.48, 2.92, mats["hk_green_pole"], bevel=0.006)
    box.parent = root
    f1 = make_decal_plane(f"{AREA}_stsign_{tag}_f1", col, 0.84, 0.40, mats["street_sign"], loc=(0.0, -0.025, 2.70), rot=(0.0, 0.0, 0.0))
    f2 = make_decal_plane(f"{AREA}_stsign_{tag}_f2", col, 0.84, 0.40, mats["street_sign"], loc=(0.0, +0.025, 2.70), rot=(0.0, 0.0, math.pi))
    f1.parent = root; f2.parent = root


def build_hk_bus_stop_pole(col, mats, tag, x, y, yaw_deg=90.0):
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_busstop_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    pole = fast_cyl(f"{AREA}_busstop_{tag}_pole", col, (0, 0, 1.55), 0.034, 3.10, mats["hk_green_pole"], verts=12)
    pole.parent = root
    base = fast_cyl(f"{AREA}_busstop_{tag}_base", col, (0, 0, 0.06), 0.075, 0.12, mats["dark_iron"], verts=12)
    base.parent = root
    # Upper rectangular flag ('巴士站 / BUS STOP / 296C')
    flag = fast_box(f"{AREA}_busstop_{tag}_flag", col, -0.22, 0.22, -0.024, 0.024, 2.42, 3.06, mats["dark_iron"], bevel=0.006)
    flag.parent = root
    f1 = make_decal_plane(f"{AREA}_busstop_{tag}_f1", col, 0.41, 0.61, mats["bus_stop"], loc=(0.0, -0.027, 2.74), rot=(0.0, 0.0, 0.0))
    f2 = make_decal_plane(f"{AREA}_busstop_{tag}_f2", col, 0.41, 0.61, mats["bus_stop"], loc=(0.0, +0.027, 2.74), rot=(0.0, 0.0, math.pi))
    f1.parent = root; f2.parent = root
    # Timetable drum cylinder at eye height
    drum = fast_cyl(f"{AREA}_busstop_{tag}_drum", col, (0, 0, 1.52), 0.105, 0.52, mats["bus_cream"], verts=16)
    set_smooth(drum); drum.parent = root


def build_hk_traffic_signal(col, mats, tag, x, y, arm_dir_y=-1.0):
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_signal_{tag}_root", None)
    root.location = (x, y, gz)
    col.objects.link(root)

    # HK striped yellow-black lower pole + galvanized upper cantilever
    mast_lo = fast_cyl(f"{AREA}_sig_{tag}_mast_lo", col, (0, 0, 1.3), 0.105, 2.6, mats["guardrail_yb"], verts=14)
    mast_hi = fast_cyl(f"{AREA}_sig_{tag}_mast_hi", col, (0, 0, 4.4), 0.092, 3.6, mats["galv_steel"], verts=14)
    arm = fast_cyl(f"{AREA}_sig_{tag}_arm", col, (0, arm_dir_y * 2.2, 5.75), 0.062, 4.4, mats["galv_steel"], rot=(math.pi * 0.5, 0, 0), verts=12)
    mast_lo.parent = root; mast_hi.parent = root; arm.parent = root

    for idx, ay in enumerate((1.6, 3.6)):
        sy = arm_dir_y * ay
        box = fast_box(f"{AREA}_sig_{tag}_box_{idx}", col, -0.18, 0.18, sy - 0.16, sy + 0.16, 4.75, 5.65, mats["dark_iron"], bevel=0.012)
        box.parent = root
        lens_specs = [
            (5.48, mats["traffic_red"] if idx == 0 else mats["traffic_off"]),
            (5.20, mats["traffic_off"]),
            (4.92, mats["traffic_green"] if idx == 1 else mats["traffic_off"]),
        ]
        for lz, lmat in lens_specs:
            for sx in (-0.185, 0.185):
                ln = fast_cyl(
                    f"{AREA}_sig_{tag}_lens_{idx}_{lz:.2f}_{sx:.1f}", col,
                    (sx, sy, lz), 0.095, 0.025, lmat, rot=(0, math.pi * 0.5, 0), verts=14
                )
                ln.parent = root
                v = fast_box(
                    f"{AREA}_sig_{tag}_vis_{idx}_{lz:.2f}_{sx:.1f}", col,
                    sx + (-0.12 if sx < 0 else 0.0), sx + (0.0 if sx < 0 else 0.12),
                    sy - 0.10, sy + 0.10, lz + 0.05, lz + 0.11, mats["dark_iron"], bevel=0.004
                )
                v.parent = root


# ==============================================================================
# 7. 40+ TANGLED SAGGING BLACK INSULATED CABLE BUNDLES & TRUSS GUY-WIRES
# ==============================================================================
def add_catenary(col, name, p0, p1, sag, radius, mat, segs=18):
    pts = []
    for i in range(segs + 1):
        u = i / segs
        x = p0[0] + (p1[0] - p0[0]) * u
        y = p0[1] + (p1[1] - p0[1]) * u
        z = p0[2] + (p1[2] - p0[2]) * u - sag * 4.0 * u * (1.0 - u)
        pts.append((x, y, z))
    return bkit.add_neon_tube_path(name, col, pts, radius=radius, mat=mat)


def build_overhead_cables(col, mats):
    """44 tangled sagging black insulated cable bundles & truss guy-wires criss-crossing
    the alley (z=4.2..16.0m), linking cantilevered sign trusses, and spanning the main street."""
    al = L.NEON_ALLEY
    xL, xR = al["x0"] - 0.05, al["x1"] + 0.05
    rng = random.Random(408)

    # A. 26 dense tangled criss-crossing alley cables (y=15.0..50.0, z=4.2..16.0m)
    alley_spans = [
        # (y_left, z_left, y_right, z_right, sag, radius, is_wire)
        (15.1, 4.35, 16.0, 4.55, 0.36, 0.013, False),
        (15.2, 4.48, 16.1, 4.70, 0.44, 0.009, False),
        (15.3, 4.60, 15.8, 4.80, 0.30, 0.007, True),
        (16.4, 5.40, 15.5, 5.85, 0.52, 0.014, False),
        (16.5, 5.55, 15.6, 5.98, 0.62, 0.010, False),
        (17.2, 6.45, 18.8, 6.20, 0.58, 0.012, False),
        (17.4, 6.60, 18.9, 6.32, 0.68, 0.008, False),
        (15.8, 7.60, 17.5, 8.15, 0.70, 0.014, False),
        (15.9, 7.75, 17.6, 8.28, 0.80, 0.010, False),
        (18.6, 8.80, 16.8, 9.20, 0.74, 0.012, False),
        (19.5, 9.60, 17.8, 10.10, 0.82, 0.014, False),
        (19.6, 9.75, 17.9, 10.22, 0.92, 0.009, False),
        (16.2, 11.30, 18.4, 11.85, 0.86, 0.014, False),
        (16.3, 11.45, 18.5, 12.00, 0.96, 0.009, False),
        (20.6, 13.30, 18.6, 13.85, 0.92, 0.013, False),
        (21.2, 15.20, 19.4, 15.70, 1.02, 0.012, False),
        (22.0, 5.30, 24.4, 5.80, 0.48, 0.012, False),
        (23.6, 8.30, 21.8, 8.85, 0.68, 0.013, False),
        (24.0, 14.40, 26.5, 14.95, 0.98, 0.013, False),
        (25.8, 10.50, 27.8, 11.10, 0.90, 0.014, False),
        (26.0, 10.65, 28.0, 11.25, 1.04, 0.009, False),
        (28.8, 6.70, 31.6, 6.35, 0.58, 0.012, False),
        (32.2, 9.20, 30.0, 9.75, 0.76, 0.012, False),
        (36.0, 7.50, 38.6, 8.05, 0.65, 0.012, False),
        (40.5, 10.30, 43.2, 9.85, 0.86, 0.013, False),
        (45.5, 6.60, 48.0, 7.20, 0.62, 0.012, False),
    ]
    for idx, (yl, zl, yr, zr, sag, rad, is_wire) in enumerate(alley_spans):
        p0 = (xL, yl, zl)
        p1 = (xR, yr, zr)
        add_catenary(col, f"{AREA}_alley_cable_{idx:02d}", p0, p1, sag, rad, mats["guy_wire"] if is_wire else mats["cable"])
        if idx % 3 == 0:
            for side, p in (("L", p0), ("R", p1)):
                ins = fast_cyl(
                    f"{AREA}_insul_{idx:02d}_{side}", col,
                    (p[0] + (0.06 if side == "L" else -0.06), p[1], p[2]),
                    0.030, 0.10, mats["ceramic"], rot=(0, math.pi * 0.5, 0), verts=10
                )
                set_smooth(ins)
        if idx in (1, 4, 8, 12, 16, 19):
            u = rng.uniform(0.28, 0.72)
            bx = p0[0] + (p1[0] - p0[0]) * u
            by = p0[1] + (p1[1] - p0[1]) * u
            bz = p0[2] + (p1[2] - p0[2]) * u - sag * 4.0 * u * (1.0 - u) - 0.04
            fast_box(f"{AREA}_jbox_{idx:02d}", col, bx - 0.11, bx + 0.11, by - 0.06, by + 0.06, bz - 0.07, bz + 0.05, mats["dark_iron"], bevel=0.008)

    # B. 14 Street-side & cantilevered sign truss feed cables + diagonal tension guy-wires!
    street_spans = [
        # Near facade feed bundles & truss guy-wires (z=4.4..13.5m)
        ((-10.5, 0.12, 4.8), (-4.2, 0.12, 5.1), 0.35, 0.012, False),
        ((-4.2, 0.12, 5.1), (4.8, 0.12, 4.9), 0.42, 0.013, False),
        ((-4.2, 0.12, 4.95), (4.8, 0.12, 4.78), 0.50, 0.009, False),
        ((4.8, 0.12, 4.9), (14.5, 0.12, 5.3), 0.44, 0.012, False),
        # Far shopfront cantilevered sign feed bundles along y=14.6..15.1
        ((-12.0, 14.8, 5.2), (-1.4, 14.8, 5.5), 0.45, 0.013, False),
        ((-12.0, 14.8, 5.05), (-1.4, 14.8, 5.35), 0.54, 0.009, False),
        ((2.9, 14.8, 5.4), (16.0, 14.8, 5.7), 0.52, 0.013, False),
        ((2.9, 14.8, 5.25), (16.0, 14.8, 5.55), 0.62, 0.009, False),
        ((16.0, 14.8, 5.7), (32.0, 14.8, 6.0), 0.58, 0.012, False),
        # High truss guy-wires & cross-street overhead utility feeds (z=8.5..14.8m, clear of 4.6m bus!)
        ((-8.5, 0.1, 10.6), (-5.2, 15.1, 11.4), 0.78, 0.011, True),
        ((5.8, 0.1, 11.2), (8.4, 15.1, 12.2), 0.82, 0.011, True),
        ((14.2, 0.1, 9.8), (18.5, 15.1, 10.6), 0.74, 0.010, True),
        ((22.0, 0.1, 11.8), (25.5, 15.1, 12.6), 0.80, 0.010, True),
        # Streetlamp pole power lines
        ((-24.0, 4.25, 5.9), (-4.8, 4.25, 5.9), 0.52, 0.011, False),
        ((-4.8, 4.25, 5.9), (9.5, 4.25, 5.9), 0.56, 0.011, False),
        ((9.5, 4.25, 5.9), (24.0, 4.25, 5.9), 0.54, 0.011, False),
        ((-9.2, 13.15, 5.95), (7.2, 13.15, 5.95), 0.60, 0.011, False),
        ((7.2, 13.15, 5.95), (24.0, 13.15, 5.95), 0.56, 0.011, False),
    ]
    for idx, (p0, p1, sag, rad, is_wire) in enumerate(street_spans):
        add_catenary(col, f"{AREA}_street_cable_{idx:02d}", p0, p1, sag, rad, mats["guy_wire"] if is_wire else mats["cable"], segs=20)


# ==============================================================================
# 8. GROUND-LEVEL HONG KONG ARCADE CLUTTER (NEWSSTAND, DELIVERY CRATES, ALLEY BINS)
# ==============================================================================
def build_hk_newsstand_rack(col, mats, x=12.2, y=14.6, yaw_deg=0.0):
    """Multi-tier wire magazine & newspaper rack outside the far-right convenience store
    (matching 05_hk_street_corridor_pan.png!)."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_newsstand_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    # Wire steel A-frame legs & horizontal shelf bars (width 1.15m, depth 0.48m, height 1.28m)
    for sx in (-0.56, 0.56):
        l_f = fast_cyl(f"{AREA}_news_lf_{sx:+.2f}", col, (sx, -0.20, 0.62), 0.012, 1.24, mats["dark_iron"], rot=(math.radians(-8), 0, 0), verts=8)
        l_b = fast_cyl(f"{AREA}_news_lb_{sx:+.2f}", col, (sx, +0.20, 0.64), 0.012, 1.28, mats["dark_iron"], rot=(math.radians(4), 0, 0), verts=8)
        l_f.parent = root; l_b.parent = root

    # 3 tiered magazine shelves packed with angled colorful HK magazines/tabloids facing -Y (street)
    for tier, (tz, ty) in enumerate(((0.34, -0.14), (0.68, -0.06), (1.02, +0.02))):
        sh = fast_box(f"{AREA}_news_sh_{tier}", col, -0.57, 0.57, ty - 0.08, ty + 0.14, tz - 0.012, tz + 0.012, mats["weathered_steel"], bevel=0.002)
        lip = fast_cyl(f"{AREA}_news_lip_{tier}", col, (0.0, ty - 0.08, tz + 0.055), 0.007, 1.14, mats["chrome"], rot=(0, math.pi * 0.5, 0), verts=8)
        sh.parent = root; lip.parent = root
        # Magazine stack block + front textured covers facing -Y
        blk = fast_box(f"{AREA}_news_mags_{tier}", col, -0.52, 0.52, ty - 0.05, ty + 0.08, tz + 0.01, tz + 0.28, mats["bus_cream"], bevel=0.004)
        blk.parent = root
        cov = make_decal_plane(
            f"{AREA}_news_cov_{tier}", col,
            1.02, 0.26, mats["newsstand"],
            loc=(0.0, ty - 0.054, tz + 0.145),
            rot=(math.radians(-10.0), 0.0, 0.0)
        )
        cov.parent = root

    # Bottom folded newspaper stacks on lower wire rack
    for nx in (-0.32, 0.04, 0.36):
        np_stk = fast_box(f"{AREA}_news_stack_{nx:+.2f}", col, nx - 0.14, nx + 0.14, -0.18, 0.16, 0.06, 0.22, mats["bus_cream"], bevel=0.006)
        np_stk.parent = root


def build_plastic_crate(col, mats, tag, x, y, z_off, yaw_deg, mat_key):
    """Authentic Hong Kong slotted plastic restaurant delivery crate (0.52 x 0.36 x 0.30m)."""
    gz = ground.z(x, y) + z_off
    root = bpy.data.objects.new(f"{AREA}_crate_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    m = mats[mat_key]
    hx, hy, h = 0.26, 0.18, 0.29
    # Solid base + 4 corner posts + top & mid horizontal rails (gives authentic open-slat look!)
    fast_box(f"{AREA}_cr_{tag}_bot", col, -hx, hx, -hy, hy, 0.0, 0.032, m, bevel=0.004).parent = root
    for sx in (-hx + 0.025, hx - 0.025):
        for sy in (-hy + 0.025, hy - 0.025):
            fast_box(f"{AREA}_cr_{tag}_p_{sx:+.2f}_{sy:+.2f}", col, sx - 0.025, sx + 0.025, sy - 0.025, sy + 0.025, 0.03, h, m, bevel=0.004).parent = root
    for sign in (-1,1):
        for i in range(-4,5):
            fast_box(f"{AREA}_cr_{tag}_rib",col,i*.05-.008,i*.05+.008,sign*.161,sign*.18,.026,.268,m,.002).parent=root
        for j in range(-2,3):
            fast_box(f"{AREA}_cr_{tag}_end",col,sign*.243,sign*.26,j*.053-.009,j*.053+.009,.03,.268,m,.002).parent=root
    for rz in (0.14, h - 0.022):
        fast_box(f"{AREA}_cr_{tag}_rx1_{rz:.2f}", col, -hx, hx, -hy, -hy + 0.024, rz - 0.022, rz + 0.022, m, bevel=0.003).parent = root
        fast_box(f"{AREA}_cr_{tag}_rx2_{rz:.2f}", col, -hx, hx, hy - 0.024, hy, rz - 0.022, rz + 0.022, m, bevel=0.003).parent = root
        fast_box(f"{AREA}_cr_{tag}_ry1_{rz:.2f}", col, -hx, -hx + 0.024, -hy, hy, rz - 0.022, rz + 0.022, m, bevel=0.003).parent = root
        fast_box(f"{AREA}_cr_{tag}_ry2_{rz:.2f}", col, hx - 0.024, hx, -hy, hy, rz - 0.022, rz + 0.022, m, bevel=0.003).parent = root


def build_alley_metal_bin(col, mats, tag, x, y, yaw_deg):
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_mbin_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    # Corrugated weathered galvanized metal alley trash bin
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.22, radius2=0.26, depth=0.76)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.38))
    me = bpy.data.meshes.new(f"{AREA}_mbin_{tag}_me")
    bm.to_mesh(me); bm.free()
    add_uv_box(me)
    o = bpy.data.objects.new(f"{AREA}_mbin_{tag}_body", me)
    o.data.materials.append(mats["galv_steel"])
    set_smooth(o); col.objects.link(o); o.parent = root
    # Rim ribs & lid
    for rz in (0.18, 0.42, 0.66):
        r = fast_cyl(f"{AREA}_mbin_{tag}_rib_{rz:.2f}", col, (0, 0, rz), 0.255, 0.022, mats["weathered_steel"], verts=20)
        r.parent = root
    lid = fast_cyl(f"{AREA}_mbin_{tag}_lid", col, (0, 0, 0.78), 0.275, 0.055, mats["galv_steel"], verts=20)
    lid.parent = root
    hdl = fast_box(f"{AREA}_mbin_{tag}_hdl", col, -0.07, 0.07, -0.015, 0.015, 0.80, 0.84, mats["dark_iron"], bevel=0.003)
    hdl.parent = root


def build_alley_clutter_and_leaves(col, mats):
    """Stacked colorful HK restaurant delivery crates, deep alley metal trash bins,
    Poly Haven trashbags & damp gutter leaves."""
    al = L.NEON_ALLEY

    # Stacked colorful plastic restaurant delivery crates tucked neatly along alley walls (y=17..30)
    crate_stacks = [
        # (x, y, yaw, [mat_keys bottom->top])
        (al["x0"] + 0.30, 17.3, 86.0, ["crate_red", "crate_blue", "crate_red"]),
        (al["x0"] + 0.32, 18.0, 92.0, ["crate_green", "crate_yellow"]),
        (al["x1"] - 0.30, 18.8, -88.0, ["crate_blue", "crate_blue", "crate_red"]),
        (al["x0"] + 0.30, 21.6, 88.0, ["crate_red", "crate_green"]),
        (al["x1"] - 0.30, 23.4, -93.0, ["crate_yellow", "crate_red", "crate_blue"]),
        (al["x0"] + 0.30, 26.8, 91.0, ["crate_blue", "crate_green"]),
        (al["x1"] - 0.30, 29.2, -85.0, ["crate_red", "crate_red"]),
    ]
    for s_idx, (cx, cy, yaw, colors) in enumerate(crate_stacks):
        for lv, ck in enumerate(colors):
            build_plastic_crate(col, mats, f"{s_idx:02d}_{lv}", cx, cy, lv * 0.292, yaw + (lv * 3.5 - 3.0), ck)

    # Metal trash bins in deep alley (y=19.8..34.0)
    metal_bins = [
        (al["x0"] + 0.34, 19.8, 12.0),
        (al["x1"] - 0.34, 20.5, 165.0),
        (al["x0"] + 0.34, 24.8, -8.0),
        (al["x1"] - 0.34, 27.6, 174.0),
        (al["x0"] + 0.34, 32.0, 6.0),
        (al["x1"] - 0.34, 34.4, 182.0),
    ]
    for idx, (bx, by, yaw) in enumerate(metal_bins):
        build_alley_metal_bin(col, mats, f"alley_{idx:02d}", bx, by, yaw)

    # Poly Haven trashbags tucked beside the deep alley bins
    tb_dir = os.path.join(ROOT, "assets", "ph", "trashbag")
    if os.path.isdir(tb_dir):
        bag_spots = [
            (al["x1"] - 0.40, 19.65, 22.0, 0.85),
            (al["x0"] + 0.40, 20.45, -35.0, 0.80),
            (al["x1"] - 0.40, 21.35, 65.0, 0.88),
        ]
        for idx, (tx, ty, yaw, sc) in enumerate(bag_spots):
            gz = ground.z(tx, ty)
            bkit.append_ph_model(
                "trashbag", f"{AREA}_tb_{idx}", col,
                location=(tx, ty, gz), rotation=(0.0, 0.0, math.radians(yaw)), scale=(sc, sc, sc)
            )

    # Damp curled fallen leaves hugging curb gutters & alley edges (single merged mesh)
    rng = random.Random(512)
    bm = bmesh.new()
    for _ in range(90):
        if rng.random() < 0.72:
            lx = rng.uniform(-12.0, 16.0)
            ly = rng.uniform(4.05, 4.95)
        else:
            lx = rng.choice([al["x0"] + rng.uniform(0.1, 0.55), al["x1"] - rng.uniform(0.1, 0.55)])
            ly = rng.uniform(15.2, 26.0)
        lz = ground.z(lx, ly) + 0.005
        ang = rng.uniform(0, 2.0 * math.pi)
        sz = rng.uniform(0.032, 0.068)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(-sz, 0.0, 0.003), (0.0, -sz * 0.55, 0.0), (sz, 0.0, 0.006), (0.0, sz * 0.55, 0.0)]
        vs = [bm.verts.new((lx + px * ca - py * sa, ly + px * sa + py * ca, lz + pz)) for (px, py, pz) in pts]
        bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.free()  # Flat diamond leaves retired; STREET owns subdivided curved veined wet autumn leaves!


def build_staggered_traffic_vehicle(col, mats, tag, x, y, yaw_deg, kind="van", facing_pos_x=True):
    """Realistic dark-bodied mid/distant HK van or sedan silhouette with slim recessed rectangular
    ruby taillight bars + subtle amber/headlight accents (replaces uniform dotted spheres!)."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_traf_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    is_van = (kind == "van")
    hl = 2.25 if is_van else 2.15
    hw = 0.86 if is_van else 0.84
    h_lo = 1.02 if is_van else 0.86
    h_hi = 1.92 if is_van else 1.44
    body_mat = mats["traffic_van_silver"] if (is_van and tag.endswith("a")) else (mats["traffic_van_dark"] if is_van else mats["traffic_sedan_dark"])

    fast_box(f"{AREA}_traf_{tag}_lo", col, -hl, hl, -hw, hw, 0.28, h_lo, body_mat, bevel=0.04).parent = root
    if is_van:
        fast_box(f"{AREA}_traf_{tag}_hi", col, -hl + 0.08, hl - 0.36, -hw + 0.05, hw - 0.05, h_lo - 0.02, h_hi, body_mat, bevel=0.05).parent = root
        fast_box(f"{AREA}_traf_{tag}_rgl", col, -hl + 0.05, -hl + 0.12, -hw + 0.16, hw - 0.16, h_lo + 0.12, h_hi - 0.14, mats["car_glass"], bevel=0.01).parent = root
    else:
        fast_box(f"{AREA}_traf_{tag}_hi", col, -1.25, 0.88, -hw + 0.10, hw - 0.10, h_lo - 0.02, h_hi, body_mat, bevel=0.05).parent = root
        fast_box(f"{AREA}_traf_{tag}_rgl", col, -1.28, -1.16, -hw + 0.16, hw - 0.16, h_lo + 0.06, h_hi - 0.08, mats["car_glass"], bevel=0.01).parent = root

    # Wheels
    for wx in (-1.35, 1.35):
        for sy in (-1.0, 1.0):
            fast_cyl(f"{AREA}_traf_{tag}_w_{wx:.1f}_{int(sy)}", col, (wx, sy * (hw - 0.10), 0.31), 0.31, 0.20, mats["tire"], rot=(math.pi * 0.5, 0, 0), verts=14).parent = root

    # Recessed rectangular ruby taillight bars (rear = -X) + warm headlights (front = +X)
    tl_z0, tl_z1 = (0.64, 0.88) if is_van else (0.58, 0.72)
    for sy in (-1.0, 1.0):
        # Rear taillight housing + recessed ruby bar + amber indicator accent
        fast_box(f"{AREA}_traf_{tag}_tlh_{int(sy)}", col, -hl - 0.015, -hl + 0.02, sy * (hw - 0.34), sy * (hw - 0.06), tl_z0 - 0.01, tl_z1 + 0.01, mats["lamp_housing"]).parent = root
        fast_box(f"{AREA}_traf_{tag}_tlr_{int(sy)}", col, -hl - 0.024, -hl - 0.010, sy * (hw - 0.32), sy * (hw - 0.08), tl_z0 + 0.03, tl_z1, mats["bulb_tail_core"], bevel=0.004).parent = root
        fast_box(f"{AREA}_traf_{tag}_tla_{int(sy)}", col, -hl - 0.022, -hl - 0.010, sy * (hw - 0.24), sy * (hw - 0.08), tl_z0, tl_z0 + 0.035, mats["lens_amber_turn"]).parent = root
        # Front warm headlights
        fast_box(f"{AREA}_traf_{tag}_hl_{int(sy)}", col, hl - 0.01, hl + 0.024, sy * (hw - 0.36), sy * (hw - 0.10), 0.56, 0.70, mats["bulb_warm_core"], bevel=0.005).parent = root


def build_hk_bollard(col, mats, tag, x, y):
    """Authentic HK dark-green cylindrical steel roadside bollard with weathered yellow reflective collar band."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_bollard_{tag}_root", None)
    root.location = (x, y, gz)
    col.objects.link(root)
    fast_cyl(f"{AREA}_bol_{tag}_base", col, (0, 0, 0.02), 0.085, 0.04, mats["dark_iron"], verts=14).parent = root
    p = fast_cyl(f"{AREA}_bol_{tag}_post", col, (0, 0, 0.45), 0.056, 0.88, mats["hk_green_pole"], verts=16, bevel=0.012)
    set_smooth(p); p.parent = root
    b1 = fast_cyl(f"{AREA}_bol_{tag}_band1", col, (0, 0, 0.72), 0.058, 0.075, mats["bollard_yellow"], verts=16)
    set_smooth(b1); b1.parent = root
    cap = fast_cyl(f"{AREA}_bol_{tag}_cap", col, (0, 0, 0.90), 0.052, 0.028, mats["dark_iron"], verts=16, bevel=0.010)
    set_smooth(cap); cap.parent = root


def build_hk_handtruck_and_crates(col, mats, x=10.4, y=0.68, yaw_deg=-12.0):
    """Weathered tubular-steel HK delivery hand-truck / sack trolley loaded with strapped plastic crates
    parked outside a right-side shuttered shop (Shot 05 foreground-right streetlife!)."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_handtruck_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (math.radians(-10.0), 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    # Steel frame rails (h = 1.24m, w = 0.46m), crossbars, looped handles & toe plate
    for sx in (-0.21, +0.21):
        rail = bkit.add_neon_tube_path(
            f"{AREA}_ht_rail_{sx:+.2f}", col,
            [(sx, 0.0, 0.06), (sx, 0.0, 1.18), (sx, -0.10, 1.24), (sx, -0.18, 1.16)],
            radius=0.014, mat=mats["weathered_steel"]
        )
        rail.parent = root
    for cz in (0.28, 0.58, 0.88, 1.12):
        cb = fast_cyl(f"{AREA}_ht_cb_{cz:.2f}", col, (0.0, 0.0, cz), 0.010, 0.42, mats["weathered_steel"], rot=(0, math.pi * 0.5, 0), verts=8)
        cb.parent = root
    # Heavy steel toe plate extending forward (+Y)
    fast_box(f"{AREA}_ht_toe", col, -0.23, 0.23, 0.0, 0.34, 0.02, 0.036, mats["dark_iron"], bevel=0.003).parent = root
    # Twin rubber wheels & axle behind frame
    fast_cyl(f"{AREA}_ht_axle", col, (0.0, -0.07, 0.11), 0.010, 0.54, mats["dark_iron"], rot=(0, math.pi * 0.5, 0), verts=8).parent = root
    for sx in (-0.26, +0.26):
        w = fast_cyl(f"{AREA}_ht_wh_{sx:+.2f}", col, (sx, -0.07, 0.11), 0.105, 0.042, mats["tire"], rot=(0, math.pi * 0.5, 0), verts=16, bevel=0.008)
        set_smooth(w); w.parent = root
        hub = fast_cyl(f"{AREA}_ht_hub_{sx:+.2f}", col, (sx, -0.07, 0.11), 0.045, 0.046, mats["weathered_steel"], rot=(0, math.pi * 0.5, 0), verts=12)
        hub.parent = root

    # Two weathered open-slat industrial plastic delivery crates resting on the hand-truck toe plate!
    for lv, ck in enumerate(("crate_blue", "crate_yellow")):
        z0 = 0.038 + lv * 0.295
        m_c = mats[ck]
        # Base + 4 corner posts + slotted side rails (replaces bright solid toy-block cubes!)
        fast_box(f"{AREA}_ht_cr_{lv}_b", col, -0.22, 0.22, 0.02, 0.35, z0, z0 + 0.032, m_c, bevel=0.004).parent = root
        for cx_p in (-0.195, +0.195):
            for cy_p in (0.045, 0.325):
                fast_box(f"{AREA}_ht_cr_{lv}_p_{cx_p:+.2f}_{cy_p:.2f}", col, cx_p - 0.024, cx_p + 0.024, cy_p - 0.024, cy_p + 0.024, z0 + 0.03, z0 + 0.285, m_c, bevel=0.004).parent = root
        for rz in (z0 + 0.13, z0 + 0.262):
            fast_box(f"{AREA}_ht_cr_{lv}_r1_{rz:.2f}", col, -0.22, 0.22, 0.02, 0.044, rz - 0.022, rz + 0.022, m_c, bevel=0.003).parent = root
            fast_box(f"{AREA}_ht_cr_{lv}_r2_{rz:.2f}", col, -0.22, 0.22, 0.326, 0.35, rz - 0.022, rz + 0.022, m_c, bevel=0.003).parent = root
            fast_box(f"{AREA}_ht_cr_{lv}_r3_{rz:.2f}", col, -0.22, -0.196, 0.02, 0.35, rz - 0.022, rz + 0.022, m_c, bevel=0.003).parent = root
            fast_box(f"{AREA}_ht_cr_{lv}_r4_{rz:.2f}", col, 0.196, 0.22, 0.02, 0.35, rz - 0.022, rz + 0.022, m_c, bevel=0.003).parent = root


def build_hk_foam_box_stack(col, mats, tag, x, y, yaw_deg, label_keys, z_base_off=0.0, organic=False, crooked_top_lid=False):
    """Builds a realistic weathered stack of white EPS foam seafood boxes (0.54 x 0.38 x 0.30m nominal)
    with beveled lid lip seams, battered organic jitter/scale variation, optional crooked loose top lid,
    and crisp Cantonese seafood stencils ('海鮮', '鮮蝦', '龍蝦', '東星斑')."""
    gz = ground.z(x, y) + z_base_off
    root = bpy.data.objects.new(f"{AREA}_foamstack_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    rng = random.Random(tag + ("_org" if organic else ""))
    z_cur = 0.0
    for lv, lkey in enumerate(label_keys):
        sc_w = rng.uniform(0.92, 1.07) if organic else 1.0
        sc_d = rng.uniform(0.92, 1.06) if organic else 1.0
        sc_h = rng.uniform(0.88, 1.06) if organic else 1.0
        bw, bd, bh = 0.54 * sc_w, 0.38 * sc_d, 0.30 * sc_h
        z0 = z_cur
        z_cur += bh + 0.004
        jx = rng.uniform(-0.028, 0.028) if (organic and lv > 0) else (rng.uniform(-0.015, 0.015) if lv > 0 else 0.0)
        jy = rng.uniform(-0.024, 0.024) if (organic and lv > 0) else (rng.uniform(-0.012, 0.012) if lv > 0 else 0.0)
        jrot = math.radians(rng.uniform(-11.0, 11.0) if organic else rng.uniform(-4.0, 4.0)) if lv > 0 else 0.0
        bpiv = bpy.data.objects.new(f"{AREA}_foam_{tag}_{lv}_piv", None)
        bpiv.location = (jx, jy, z0)
        bpiv.rotation_euler = (0.0, 0.0, jrot)
        col.objects.link(bpiv); bpiv.parent = root

        # Lower foam tub + recessed rim + separate beveled foam lid (optionally loose/crooked on top box!)
        fast_box(f"{AREA}_foam_{tag}_{lv}_tub", col, -bw * 0.5, bw * 0.5, -bd * 0.5, bd * 0.5, 0.0, bh - 0.055, mats["foam_box_base"], bevel=0.016).parent = bpiv
        lid = fast_box(f"{AREA}_foam_{tag}_{lv}_lid", col, -bw * 0.51, bw * 0.51, -bd * 0.51, bd * 0.51, bh - 0.056, bh, mats["foam_box_base"], bevel=0.014)
        lid.parent = bpiv
        is_top = (lv == len(label_keys) - 1)
        if crooked_top_lid and is_top:
            lid.location = (rng.uniform(-0.032, 0.032), rng.uniform(-0.025, 0.025), 0.006)
            lid.rotation_euler = (math.radians(rng.uniform(-2.5, 2.5)), math.radians(rng.uniform(-3.0, 3.0)), math.radians(rng.choice((-1, 1)) * rng.uniform(6.0, 13.0)))
        # Subtle dark seam groove between tub & lid
        fast_box(f"{AREA}_foam_{tag}_{lv}_seam", col, -bw * 0.504, bw * 0.504, -bd * 0.504, bd * 0.504, bh - 0.060, bh - 0.052, mats["panel_gap"]).parent = bpiv
        # 3D weathered amber/yellow packing tape strips strapping lid down over the seam (skip if loose crooked lid!)
        if not (crooked_top_lid and is_top):
            for tx_tp in (-bw * 0.28, +bw * 0.28):
                fast_box(f"{AREA}_foam_{tag}_{lv}_tpt_{tx_tp:+.2f}", col, tx_tp - 0.022, tx_tp + 0.022, -bd * 0.515, bd * 0.515, bh - 0.002, bh + 0.003, mats["packing_tape"]).parent = bpiv
                for sy_tp in (-1.0, 1.0):
                    fast_box(f"{AREA}_foam_{tag}_{lv}_tps_{tx_tp:+.2f}_{int(sy_tp)}", col, tx_tp - 0.022, tx_tp + 0.022, sy_tp * (bd * 0.508), sy_tp * (bd * 0.514), bh - 0.125, bh + 0.002, mats["packing_tape"]).parent = bpiv
        # Stencil label panels on front (-Y), back (+Y), and left/right sides (-X/+X) so crisp from every camera angle!
        lmat = mats[lkey]
        make_decal_plane(f"{AREA}_foam_{tag}_{lv}_f", col, bw * 0.92, bh * 0.90, lmat, loc=(0.0, -bd * 0.507, bh * 0.48), rot=(0.0, 0.0, 0.0)).parent = bpiv
        make_decal_plane(f"{AREA}_foam_{tag}_{lv}_b", col, bw * 0.92, bh * 0.90, lmat, loc=(0.0, +bd * 0.507, bh * 0.48), rot=(0.0, 0.0, math.pi)).parent = bpiv
        make_decal_plane(f"{AREA}_foam_{tag}_{lv}_l", col, bd * 0.90, bh * 0.88, lmat, loc=(-bw * 0.507, 0.0, bh * 0.48), rot=(0.0, 0.0, -math.pi * 0.5)).parent = bpiv
        make_decal_plane(f"{AREA}_foam_{tag}_{lv}_r", col, bd * 0.90, bh * 0.88, lmat, loc=(+bw * 0.507, 0.0, bh * 0.48), rot=(0.0, 0.0, +math.pi * 0.5)).parent = bpiv
    return root


def build_hk_open_fish_box(col, mats, tag, x, y, yaw_deg, label_key="foam_seafood", z_base_off=0.0, tilt_deg=0.0):
    """Builds a genuinely HOLLOW OPEN distressed EPS foam seafood box overflowing with
    160 crisp faceted sparkling crushed-ice crystal shards and 18 individually sculpted
    gleaming metallic-silver whole fish with forked tails, dorsal fins & glossy dark eyes!
    Positive tilt_deg pitches the wide 0.60m front (-Y local) opening forward toward the camera!"""
    gz = ground.z(x, y) + z_base_off
    root = bpy.data.objects.new(f"{AREA}_openfish_{tag}_root", None)
    root.location = (x, y, gz)
    # Positive +X rotation pitches top (+Z) toward local -Y (wide front face toward Shot 06 camera!)
    root.rotation_euler = (math.radians(tilt_deg), 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    bw, bd, bh = 0.60, 0.44, 0.23
    wt = 0.036  # thick molded EPS foam wall
    # Bottom floor + 4 hollow foam walls (genuinely open wide top!)
    fast_box(f"{AREA}_ofb_{tag}_bot", col, -bw * 0.5, bw * 0.5, -bd * 0.5, bd * 0.5, 0.0, 0.036, mats["foam_box_base"], bevel=0.008).parent = root
    fast_box(f"{AREA}_ofb_{tag}_wf", col, -bw * 0.5, bw * 0.5, -bd * 0.5, -bd * 0.5 + wt, 0.030, bh, mats["foam_box_base"], bevel=0.012).parent = root
    fast_box(f"{AREA}_ofb_{tag}_wb", col, -bw * 0.5, bw * 0.5, bd * 0.5 - wt, bd * 0.5, 0.030, bh, mats["foam_box_base"], bevel=0.012).parent = root
    fast_box(f"{AREA}_ofb_{tag}_wl", col, -bw * 0.5, -bw * 0.5 + wt, -bd * 0.5 + wt * 0.6, bd * 0.5 - wt * 0.6, 0.030, bh, mats["foam_box_base"], bevel=0.012).parent = root
    fast_box(f"{AREA}_ofb_{tag}_wr", col, bw * 0.5 - wt, bw * 0.5, -bd * 0.5 + wt * 0.6, bd * 0.5 - wt * 0.6, 0.030, bh, mats["foam_box_base"], bevel=0.012).parent = root

    # Recessed dark wet ice-melt base strictly inside cavity (crisp dark crevices between sparkling ice & silver fish!)
    fast_box(f"{AREA}_ofb_{tag}_melt", col, -bw * 0.5 + wt, bw * 0.5 - wt, -bd * 0.5 + wt, bd * 0.5 - wt, 0.036, 0.178, mats["interior_dark"]).parent = root

    # Stencil label panels on all 4 outer sides
    lmat = mats[label_key]
    make_decal_plane(f"{AREA}_ofb_{tag}_f", col, bw * 0.90, bh * 0.88, lmat, loc=(0.0, -bd * 0.506, bh * 0.48), rot=(0.0, 0.0, 0.0)).parent = root
    make_decal_plane(f"{AREA}_ofb_{tag}_b", col, bw * 0.90, bh * 0.88, lmat, loc=(0.0, +bd * 0.506, bh * 0.48), rot=(0.0, 0.0, math.pi)).parent = root
    make_decal_plane(f"{AREA}_ofb_{tag}_l", col, bd * 0.88, bh * 0.88, lmat, loc=(-bw * 0.506, 0.0, bh * 0.48), rot=(0.0, 0.0, -math.pi * 0.5)).parent = root
    make_decal_plane(f"{AREA}_ofb_{tag}_r", col, bd * 0.88, bh * 0.88, lmat, loc=(+bw * 0.506, 0.0, bh * 0.48), rot=(0.0, 0.0, +math.pi * 0.5)).parent = root

    # 160 crisp FLAT-SHADED faceted translucent crushed-ice crystal shards overflowing around fish bellies!
    rng = random.Random(tag + "_ice9")
    bm_ice = bmesh.new()
    for _ in range(160):
        ix = rng.uniform(-bw * 0.42, bw * 0.42)
        iy = rng.uniform(-bd * 0.38, bd * 0.38)
        rad_d = math.sqrt((ix / (bw * 0.48)) ** 2 + (iy / (bd * 0.46)) ** 2)
        iz = 0.205 + 0.080 * max(0.0, 1.0 - rad_d) + rng.uniform(-0.014, 0.024)
        r_ic = rng.uniform(0.014, 0.032)
        res = bmesh.ops.create_icosphere(bm_ice, subdivisions=1, radius=r_ic)
        rot_m = Euler((rng.uniform(0, 3.14), rng.uniform(0, 3.14), rng.uniform(0, 3.14))).to_matrix().to_4x4()
        bmesh.ops.scale(bm_ice, vec=(rng.uniform(0.6, 1.5), rng.uniform(0.6, 1.4), rng.uniform(0.45, 0.95)), verts=res["verts"])
        bmesh.ops.transform(bm_ice, matrix=Matrix.Translation((ix, iy, iz)) @ rot_m, verts=res["verts"])
    me_ice = bpy.data.meshes.new(f"{AREA}_ofb_{tag}_ice_me")
    bm_ice.to_mesh(me_ice); bm_ice.free()
    o_ice = bpy.data.objects.new(f"{AREA}_ofb_{tag}_ice", me_ice)
    o_ice.data.materials.append(mats["crushed_ice"])
    col.objects.link(o_ice); o_ice.parent = root

    # 18 individually separated sculpted gleaming metallic-silver whole fish with forked tails, dorsal fins & glossy eyes!
    bm_fish = bmesh.new()
    bm_fin = bmesh.new()
    bm_eye = bmesh.new()
    fish_spots = []
    # Layered rows (7 front + 6 mid + 5 top crowned hero fish = 18 unmistakable gleaming silver whole fish!)
    for level, count in enumerate((7, 6, 5)):
        for i in range(count):
            spread_x = 0.076 if level == 0 else (0.086 if level == 1 else 0.098)
            fx = (i - (count - 1) * 0.5) * spread_x + rng.uniform(-0.007, 0.007)
            fy = (-0.082 if level == 0 else (+0.072 if level == 1 else rng.uniform(-0.035, 0.045))) + rng.uniform(-0.010, 0.010)
            fz = 0.236 + (0.018 if level == 1 else (0.056 if level == 2 else 0.0)) + rng.uniform(-0.005, 0.008)
            fish_spots.append((
                fx, fy, fz,
                rng.uniform(58, 86), rng.uniform(-14, 10),
                (-90 if (i + level) % 2 == 0 else 90) + rng.uniform(-22, 22),
                rng.uniform(0.255, 0.315)
            ))
    for fx, fy, fz, r_roll, r_pitch, r_yaw, flen in fish_spots:
        bm_one = bmesh.new()
        segs_u = 18
        prof = [
            (-0.52, 0.002, 0.044),  # forked tail fin flare
            (-0.41, 0.005, 0.013),  # narrow tail peduncle
            (-0.22, 0.016, 0.036),  # rear flank
            (-0.02, 0.025, 0.048),  # plump silver mid-belly
            (+0.18, 0.024, 0.044),  # gill/shoulder
            (+0.36, 0.018, 0.031),  # head taper
            (+0.48, 0.008, 0.014),  # snout
            (+0.52, 0.002, 0.004),  # mouth tip
        ]
        rings = []
        for xf, wy, hz in prof:
            ring = []
            y_bend = 0.016 * math.sin((xf + 0.5) * math.pi)
            for s in range(segs_u):
                a = 2.0 * math.pi * s / segs_u
                ring.append(bm_one.verts.new((xf * flen, y_bend + 1.04 * wy * math.cos(a), hz * math.sin(a))))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for s in range(segs_u):
                s2 = (s + 1) % segs_u
                bm_one.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
        bm_one.faces.new(rings[0][::-1])
        bm_one.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm_one, faces=bm_one.faces)

        mat_f = Matrix.Translation((fx, fy, fz)) @ Euler((math.radians(r_roll), math.radians(r_pitch), math.radians(r_yaw))).to_matrix().to_4x4()
        bmesh.ops.transform(bm_one, matrix=mat_f, verts=bm_one.verts)
        me_tmp = bpy.data.meshes.new("_tmp_fish")
        bm_one.to_mesh(me_tmp); bm_one.free()
        bm_fish.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)

        # Crisp dark dorsal fin ridge & forked caudal fin accents (prevents smooth uniform blob!)
        bm_df = bmesh.new()
        df_pts = [
            (-0.22 * flen, 0.0, 0.034),
            (+0.14 * flen, 0.0, 0.043),
            (+0.04 * flen, 0.0, 0.062),
            (-0.18 * flen, 0.0, 0.056),
        ]
        v_df = [bm_df.verts.new(p) for p in df_pts]
        bm_df.faces.new(v_df)
        bmesh.ops.transform(bm_df, matrix=mat_f, verts=bm_df.verts)
        me_df = bpy.data.meshes.new("_tmp_df")
        bm_df.to_mesh(me_df); bm_df.free()
        bm_fin.from_mesh(me_df)
        bpy.data.meshes.remove(me_df)

        # Glossy dark eyes on both sides of head
        for sy_e in (-1.0, +1.0):
            ep = mat_f @ Vector((0.35 * flen, sy_e * 0.017, 0.011))
            re = bmesh.ops.create_icosphere(bm_eye, subdivisions=1, radius=0.0058)
            bmesh.ops.translate(bm_eye, vec=ep, verts=re["verts"])

    me_fish = bpy.data.meshes.new(f"{AREA}_ofb_{tag}_fish_me")
    bm_fish.to_mesh(me_fish); bm_fish.free()
    o_fish = bpy.data.objects.new(f"{AREA}_ofb_{tag}_fish", me_fish)
    o_fish.data.materials.append(mats["fish_silver"])
    set_smooth(o_fish); col.objects.link(o_fish); o_fish.parent = root

    me_fin = bpy.data.meshes.new(f"{AREA}_ofb_{tag}_fins_me")
    bm_fin.to_mesh(me_fin); bm_fin.free()
    o_fin = bpy.data.objects.new(f"{AREA}_ofb_{tag}_fins", me_fin)
    o_fin.data.materials.append(mats["fish_dorsal"])
    col.objects.link(o_fin); o_fin.parent = root

    me_eye = bpy.data.meshes.new(f"{AREA}_ofb_{tag}_eyes_me")
    bm_eye.to_mesh(me_eye); bm_eye.free()
    o_eye = bpy.data.objects.new(f"{AREA}_ofb_{tag}_eyes", me_eye)
    o_eye.data.materials.append(mats["fish_eye"])
    set_smooth(o_eye); col.objects.link(o_eye); o_eye.parent = root
    return root


def _hanging_light(col, root, name, position, energy):
    lamp = bpy.data.lights.new(name, "POINT")
    lamp.energy = energy
    lamp.use_temperature = True
    lamp.temperature = 2650
    lamp.shadow_soft_size = .052
    obj = bpy.data.objects.new(name, lamp)
    obj.location = position
    obj.visible_camera = False
    obj.visible_glossy = False
    obj.visible_transmission = False
    col.objects.link(obj)
    obj.parent = root


def build_hk_hawker_stall(
    col, mats, tag, x, y, yaw_deg=0.0, menu_pos="left_front", menu_rot_z=0.0,
    width=1.88, extra_menus=None, canopy_lift=0.0,
    pole_wf_y_off=0.0, custom_bulbs=None, valance_drop=0.15,
    awning_slope=0.46, awning_front_extra=0.0, awning_side_extra=0.0, awning_sag=0.088, stall_scale=None
):
    """Builds an authentic bustling steaming Hong Kong street-food hawker stall ('小食檔'):
    - Stainless rolling cart (width 1.88..2.65m x 0.84m) on 4 swivel caster wheels, lower shelf,
      red plastic wash bucket, blue LPG gas canister & stainless counter rim (z=0.88m)
    - Sloped green-and-white striped vinyl rain tarp canopy on thin galvanized steel poles
    - Three practical tungsten pendants
    - Large crisp backlit '咖喱魚蛋 $15 / 燒賣 $15 / 雞蛋仔 $25' menu board(s) bolted cleanly to stall awning posts
    - Glowing recessed steel trays piled high with golden curry fishballs, yellow siu mai,
      vertical golden egg-waffle display rack, colorful squeeze sauce bottles, tongs & soft curling steam!
    - Vendor animation and steam are owned by LIFE."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_hawker_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    if stall_scale is not None:
        root.scale = stall_scale
    col.objects.link(root)

    cw, cd, ch = width, 0.84, 0.88
    hw, hd = cw * 0.5, cd * 0.5
    zf_can = 2.12 + canopy_lift
    zb_can = 2.12 + canopy_lift + awning_slope * 0.86

    # 1. Four rubber swivel caster wheels + galvanized forks resting flush on sidewalk (z=0..0.13)
    for cx in (-hw + 0.12, hw - 0.12):
        for cy in (-hd + 0.10, hd - 0.10):
            wh = fast_cyl(f"{AREA}_hk_{tag}_cw_{cx:+.2f}_{cy:+.2f}", col, (cx, cy, 0.062), 0.062, 0.036, mats["tire"], rot=(math.pi * 0.5, 0, 0), verts=14, bevel=0.008)
            set_smooth(wh); wh.parent = root
            fork = fast_box(f"{AREA}_hk_{tag}_cf_{cx:+.2f}_{cy:+.2f}", col, cx - 0.03, cx + 0.03, cy - 0.03, cy + 0.03, 0.06, 0.145, mats["weathered_steel"], bevel=0.004)
            fork.parent = root

    # 2. Stainless steel rolling cart cabinet + open lower storage shelf + front panel seams + counter lip
    fast_box(f"{AREA}_hk_{tag}_shelf", col, -hw, hw, -hd, hd, 0.14, 0.18, mats["stainless_cart"], bevel=0.006).parent = root
    open_split = -hw + 0.70
    fast_box(f"{AREA}_hk_{tag}_cab_r", col, open_split, hw, -hd + 0.02, hd - 0.02, 0.18, ch - 0.04, mats["stainless_cart"], bevel=0.010).parent = root
    fast_box(f"{AREA}_hk_{tag}_cab_bk", col, -hw, open_split, hd - 0.06, hd, 0.18, ch - 0.04, mats["stainless_cart"], bevel=0.005).parent = root
    fast_box(f"{AREA}_hk_{tag}_cab_l", col, -hw, -hw + 0.04, -hd, hd, 0.18, ch - 0.04, mats["stainless_cart"], bevel=0.005).parent = root
    # Subtle stainless cabinet door seams on front (-Y)
    for sx_s in (open_split + 0.34, open_split + 0.72):
        if sx_s < hw - 0.08:
            fast_box(f"{AREA}_hk_{tag}_seam_{sx_s:.2f}", col, sx_s - 0.004, sx_s + 0.004, -hd + 0.012, -hd + 0.022, 0.20, ch - 0.06, mats["panel_gap"]).parent = root
    # Thick stainless tabletop counter + raised sneeze lip around front
    fast_box(f"{AREA}_hk_{tag}_top", col, -hw - 0.03, hw + 0.03, -hd - 0.03, hd + 0.03, ch - 0.04, ch, mats["stainless_cart"], bevel=0.008).parent = root
    fast_box(f"{AREA}_hk_{tag}_lip_f", col, -hw - 0.03, hw + 0.03, -hd - 0.035, -hd - 0.015, ch, ch + 0.065, mats["stainless_cart"], bevel=0.004).parent = root
    # Side tubular push handle
    hdl = bkit.add_neon_tube_path(
        f"{AREA}_hk_{tag}_push_hdl", col,
        [(-hw - 0.02, -0.26, 0.82), (-hw - 0.11, -0.26, 0.84), (-hw - 0.11, +0.26, 0.84), (-hw - 0.02, +0.26, 0.82)],
        radius=0.014, mat=mats["galv_steel"]
    )
    hdl.parent = root

    # Red plastic wash bucket & blue LPG gas canister on lower shelf!
    bx_l = -hw + 0.32
    bm_bk = bmesh.new()
    bmesh.ops.create_cone(bm_bk, cap_ends=True, cap_tris=False, segments=18, radius1=0.115, radius2=0.145, depth=0.28)
    bmesh.ops.translate(bm_bk, vec=(bx_l, -0.10, 0.32), verts=bm_bk.verts)
    me_bk = bpy.data.meshes.new(f"{AREA}_hk_{tag}_bucket_me")
    bm_bk.to_mesh(me_bk); bm_bk.free()
    o_bk = bpy.data.objects.new(f"{AREA}_hk_{tag}_bucket", me_bk)
    o_bk.data.materials.append(mats["bucket_red"])
    set_smooth(o_bk); col.objects.link(o_bk); o_bk.parent = root
    fast_cyl(f"{AREA}_hk_{tag}_lpg_tank", col, (bx_l + 0.26, +0.06, 0.39), 0.135, 0.42, mats["gas_blue"], verts=18, bevel=0.035).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_lpg_neck", col, (bx_l + 0.26, +0.06, 0.62), 0.065, 0.07, mats["gas_blue"], verts=14).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_lpg_valv", col, (bx_l + 0.26, +0.06, 0.67), 0.024, 0.05, mats["brass_socket"], verts=10).parent = root

    # 3. Four thin galvanized steel canopy frame poles + overhead crossbars (outer front pole clears menu board cleanly!)
    wf_y = -hd + 0.02 + pole_wf_y_off
    pole_coords = [(-hw + 0.02, -hd + 0.02, zf_can), (hw - 0.02, wf_y, zf_can), (-hw + 0.02, hd - 0.02, zb_can), (hw - 0.02, hd - 0.02, zb_can)]
    for idx, (px, py, pz) in enumerate(pole_coords):
        p = fast_cyl(f"{AREA}_hk_{tag}_pole_{idx}", col, (px, py, 0.16 + (pz - 0.16) * 0.5), 0.016, pz - 0.16, mats["galv_steel"], verts=10)
        p.parent = root
    for (p0, p1, bnm) in (
        ((-hw, -hd + 0.02, zf_can), (hw, wf_y, zf_can), "bar_f"),
        ((-hw,  hd - 0.02, zb_can), (hw,  hd - 0.02, zb_can), "bar_b"),
        ((-hw + 0.02, -hd, zf_can), (-hw + 0.02, hd, zb_can), "bar_l"),
        (( hw - 0.02, wf_y, zf_can), ( hw - 0.02, hd, zb_can), "bar_r"),
    ):
        bkit.add_neon_tube_path(f"{AREA}_hk_{tag}_{bnm}", col, [p0, p1], radius=0.013, mat=mats["galv_steel"]).parent = root

    # 4. Sloped Green-and-White Striped Vinyl Rain Tarp Canopy with heavy rain-soaked sag & scalloped front valance!
    bm_tp = bmesh.new()
    uv_tp = bm_tp.loops.layers.uv.new("UVMap")
    tx_n, ty_n = 96, 24
    tw_h, td_h = hw + 0.20 + awning_side_extra, hd + 0.24
    y_front_t = -(td_h + awning_front_extra)
    y_back_t = +td_h
    uv_rep = (tw_h * 2) / 0.94
    grid = []
    for ix in range(tx_n + 1):
        u = ix / tx_n
        px = -tw_h + 2.0 * tw_h * u
        col_v = []
        for iy in range(ty_n + 1):
            v = iy / ty_n
            py = y_front_t + (y_back_t - y_front_t) * v
            sag = awning_sag * math.sin(math.pi * u) * (0.48 + 0.52 * math.sin(math.pi * v))
            folds = 0.016 * math.sin(23 * u + v * 1.6) + 0.010 * math.cos(54 * u - 2 * v)
            pz = 2.09 + canopy_lift + awning_slope * v - sag + folds
            col_v.append(bm_tp.verts.new((px, py, pz)))
        grid.append(col_v)
    for ix in range(tx_n):
        for iy in range(ty_n):
            f = bm_tp.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            u0, u1 = ix / tx_n * uv_rep, (ix + 1) / tx_n * uv_rep
            v0, v1 = iy / ty_n, (iy + 1) / ty_n
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_tp].uv = uv
    val_top = [grid[ix][0] for ix in range(tx_n + 1)]
    val_bot = []
    for ix in range(tx_n + 1):
        u = ix / tx_n
        co = val_top[ix].co
        drop = valance_drop + 0.022 * abs(math.sin(6.0 * math.pi * u))
        val_bot.append(bm_tp.verts.new((co.x, co.y - 0.02 + 0.009 * math.sin(64 * u), co.z - drop)))
    for ix in range(tx_n):
        f = bm_tp.faces.new((val_bot[ix], val_bot[ix + 1], val_top[ix + 1], val_top[ix]))
        u0, u1 = ix / tx_n * uv_rep, (ix + 1) / tx_n * uv_rep
        for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 0.25), (u0, 0.25))):
            lp[uv_tp].uv = uv
    bkit.add_neon_tube_path(f"{AREA}_hk_{tag}_binding",col,[tuple(v.co) for v in val_bot],
                            radius=.0045,mat=mats["dark_iron"]).parent=root
    bmesh.ops.recalc_face_normals(bm_tp, faces=bm_tp.faces)
    me_tp = bpy.data.meshes.new(f"{AREA}_hk_{tag}_tarp_me")
    bm_tp.to_mesh(me_tp); bm_tp.free()
    o_tp = bpy.data.objects.new(f"{AREA}_hk_{tag}_tarp", me_tp)
    o_tp.data.materials.append(mats["hawker_tarp"])
    set_smooth(o_tp); col.objects.link(o_tp); o_tp.parent = root

    # 5. VISIBLE Glowing Bare 2700K Edison Glass Bulbs (emit=18.0) hanging cleanly BELOW awning & strictly LEFT of menu!
    if custom_bulbs is not None:
        bulb_specs = custom_bulbs
    elif cw > 2.2:
        bulb_specs = [
            (+0.84, -0.34, 1.88 + canopy_lift * 0.4),
            (+0.24, -0.36, 1.90 + canopy_lift * 0.4),
            (-0.58, -0.26, 1.88 + canopy_lift * 0.4),
        ]
    else:
        bulb_specs = [
            (-0.42,  0.04, 1.85 + canopy_lift * 0.5),
            (+0.14,  0.04, 1.89 + canopy_lift * 0.5),
            (+0.66, -0.12, 1.82 + canopy_lift * 0.5),
        ]
    for bi, (bx, by, bz) in enumerate(bulb_specs):
        top_c = 2.28 + canopy_lift
        cord_len = max(0.14, top_c - bz)
        cord = fast_cyl(f"{AREA}_hk_{tag}_bcord_{bi}", col, (bx, by, bz + 0.04 + cord_len * 0.5), 0.0045, cord_len, mats["cable"], verts=6)
        cord.parent = root
        sock = fast_cyl(f"{AREA}_hk_{tag}_bsock_{bi}", col, (bx, by, bz + 0.042), 0.019, 0.042, mats["brass_socket"], verts=10)
        sock.parent = root
        bm_gl = bmesh.new()
        bmesh.ops.create_uvsphere(bm_gl, u_segments=14, v_segments=10, radius=0.044)
        bmesh.ops.scale(bm_gl, vec=(0.94, 0.94, 1.22), verts=bm_gl.verts)
        bmesh.ops.translate(bm_gl, vec=(bx, by, bz - 0.016), verts=bm_gl.verts)
        me_gl = bpy.data.meshes.new(f"{AREA}_hk_{tag}_bulb_{bi}_me")
        bm_gl.to_mesh(me_gl); bm_gl.free()
        o_gl = bpy.data.objects.new(f"{AREA}_hk_{tag}_bulb_{bi}", me_gl)
        o_gl.data.materials.append(mats["bulb_2700k"])
        set_smooth(o_gl); col.objects.link(o_gl); o_gl.parent = root
        o_gl.visible_shadow = False
        o_gl.visible_glossy = False
        _hanging_light(col, root, f"{AREA}_hk_{tag}_lamp_{bi}", (bx, by, bz - 0.016), 14)

    # 6. Large Crisp Backlit Cream Cantonese Menu Board(s) ('咖喱魚蛋 $15 / 燒賣 $15 / 雞蛋仔 $25')
    #    physically bolted with real galvanized steel mounting brackets to the stall's own stainless awning posts!
    def _add_menu_board(m_tag, m_loc, m_rz, clamp_post=None, m_scale=(1.23, 1.0, 0.86)):
        mpiv = bpy.data.objects.new(f"{AREA}_hk_{tag}_{m_tag}_piv", None)
        mpiv.location = m_loc
        mpiv.scale = m_scale
        mpiv.rotation_euler = (0.0, 0.0, m_rz)
        col.objects.link(mpiv); mpiv.parent = root
        fast_box(f"{AREA}_hk_{tag}_{m_tag}_case", col, -0.35, 0.35, -0.018, 0.018, -0.34, 0.34, mats["dark_iron"], bevel=0.005).parent = mpiv
        make_decal_plane(f"{AREA}_hk_{tag}_{m_tag}_f", col, 0.67, 0.65, mats["hawker_menu"], loc=(0.0, -0.020, 0.0), rot=(0.0, 0.0, 0.0)).parent = mpiv
        make_decal_plane(f"{AREA}_hk_{tag}_{m_tag}_b", col, 0.67, 0.65, mats["hawker_menu"], loc=(0.0, +0.020, 0.0), rot=(0.0, 0.0, math.pi)).parent = mpiv
        # Top suspension hangers clamping cleanly to overhead canopy side bar
        for hx_m in (-0.22, +0.22):
            fast_cyl(f"{AREA}_hk_{tag}_{m_tag}_hang_{hx_m:+.2f}", col, (hx_m, 0.0, 0.45), 0.008, 0.24, mats["galv_steel"], verts=8).parent = mpiv
        # Rigid steel mounting clamp bars linking menu frame directly to the nearest stainless awning post!
        if clamp_post is not None:
            px_c, py_c = clamp_post
            z_span = 0.24 * m_scale[2]
            for bz_m in (m_loc[2] - z_span, m_loc[2] + z_span):
                bkit.add_neon_tube_path(
                    f"{AREA}_hk_{tag}_{m_tag}_brkt_{bz_m:.2f}", col,
                    [(px_c, py_c, bz_m), (m_loc[0], m_loc[1], bz_m)],
                    radius=0.010, mat=mats["galv_steel"]
                ).parent = root
                fast_cyl(f"{AREA}_hk_{tag}_{m_tag}_clp_{bz_m:.2f}", col, (px_c, py_c, bz_m), 0.023, 0.036, mats["dark_iron"], verts=10).parent = root

    if extra_menus:
        for mi, mspec in enumerate(extra_menus):
            mloc, mrz = mspec[0], mspec[1]
            cpost = mspec[2] if len(mspec) > 2 else None
            msc = mspec[3] if len(mspec) > 3 else (1.23, 1.0, 0.86)
            _add_menu_board(f"menu_{mi}", mloc, mrz, clamp_post=cpost, m_scale=msc)
    else:
        if menu_pos == "left_front":
            # Lowered 15cm below awning valance so top line ('咖喱魚蛋 $15') + top bezel read 100% unclipped in Shots 01 & 04!
            m_loc = (-hw + 0.30, -hd - 0.055, 1.50 + canopy_lift)
            cpost = (-hw + 0.02, -hd + 0.02)
        else:
            m_loc = (+hw + 0.045, -0.06, 1.76 + canopy_lift)
            cpost = (+hw - 0.02, -hd + 0.02)
        _add_menu_board("menu_0", m_loc, menu_rot_z, clamp_post=cpost)

    # 7. Detailed Boiling Curry-Fishball Vat(s), Siu Mai Steamer Tray(s), Slim Wire Egg-Waffle Cooling Rack,
    #    Colorful Condiment Squeeze Bottles, Tongs & Paper Skewer Cups!
    def _add_food_station(st_tag, x_off):
        # A) Boiling Curry Fishball Vat (brushed stainless pot, Metallic 0.92, Roughness 0.24) piled HIGH with golden curry fishballs!
        vat_x, vat_y = x_off - 0.42, -0.04
        def rim(n, cx, cy, z, r):
            points = [(cx + r * math.cos(math.tau * k / 56), cy + r * math.sin(math.tau * k / 56), z) for k in range(57)]
            bkit.add_neon_tube_path(
                f"{AREA}_hk_{tag}_{st_tag}_{n}", col, points,
                radius=0.0075, mat=mats["chrome_bright"]
            ).parent = root
        rim("rolled_lip", vat_x, vat_y, ch + 0.194, 0.265)
        rim("foot", vat_x, vat_y, ch + 0.014, 0.263)
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_vat", col, (vat_x, vat_y, ch + 0.095), 0.265, 0.19, mats["stainless_pot"], verts=56, bevel=0.008).parent = root
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_broth", col, (vat_x, vat_y, ch + 0.170), 0.248, 0.02, mats["curry_broth"], verts=24).parent = root
        bm_fb = bmesh.new()
        rng_fb = random.Random(tag + st_tag + "77")
        for k in range(86):
            ring_f = (k / 86.0) ** 0.54
            rad_p = ring_f * 0.222
            ang_p = k * 2.39996
            fx = vat_x + rad_p * math.cos(ang_p) + rng_fb.uniform(-0.008, 0.008)
            fy = vat_y + rad_p * math.sin(ang_p) + rng_fb.uniform(-0.008, 0.008)
            fz = ch + 0.196 + 0.072 * (1.0 - ring_f) + rng_fb.uniform(-0.005, 0.010)
            res = bmesh.ops.create_icosphere(bm_fb, subdivisions=2, radius=rng_fb.uniform(0.022, 0.030))
            bmesh.ops.translate(bm_fb, vec=(fx, fy, fz), verts=res["verts"])
        me_fb = bpy.data.meshes.new(f"{AREA}_hk_{tag}_{st_tag}_fishballs_me")
        bm_fb.to_mesh(me_fb); bm_fb.free()
        o_fb = bpy.data.objects.new(f"{AREA}_hk_{tag}_{st_tag}_fishballs", me_fb)
        o_fb.data.materials.append(mats["fishball_curry"])
        set_smooth(o_fb); col.objects.link(o_fb); o_fb.parent = root

        # B) Siu Mai Brushed Stainless Steamer Pot piled visibly with 38 yellow dumplings + orange roe!
        sm_x, sm_y = x_off + 0.14, -0.05
        rim("steamer_rim", sm_x, sm_y, ch + 0.214, 0.197)
        rim("steamer_mid", sm_x, sm_y, ch + 0.145, 0.205)
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_stbase", col, (sm_x, sm_y, ch + 0.075), 0.205, 0.15, mats["stainless_pot"], verts=48, bevel=0.006).parent = root
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_sttray", col, (sm_x, sm_y, ch + 0.175), 0.196, 0.082, mats["stainless_pot"], verts=48, bevel=0.005).parent = root
        bm_sm = bmesh.new()
        bm_roe = bmesh.new()
        for k in range(38):
            rf = (k / 38.0) ** 0.55
            rp = rf * 0.162
            ap = k * 2.39996
            sx = sm_x + rp * math.cos(ap)
            sy_p = sm_y + rp * math.sin(ap)
            sz = ch + 0.236 + 0.018 * (1.0 - rf) + rng_fb.uniform(-0.004, 0.005)
            c1 = bmesh.ops.create_cone(bm_sm, cap_ends=True, cap_tris=False, segments=16, radius1=0.020, radius2=0.026, depth=0.048)
            for v in c1["verts"]:
                scallop = rng_fb.uniform(0.84, 1.14)
                v.co.x *= scallop
                v.co.y *= scallop
                v.co.z += rng_fb.uniform(-0.003, 0.004)
            bmesh.ops.translate(bm_sm, vec=(sx, sy_p, sz), verts=c1["verts"])
            c2 = bmesh.ops.create_icosphere(bm_roe, subdivisions=1, radius=0.0085)
            bmesh.ops.translate(bm_roe, vec=(sx, sy_p, sz + 0.024), verts=c2["verts"])
        for nm_s, bm_s, mk_s in (("siumai", bm_sm, "siumai_yellow"), ("siumai_roe", bm_roe, "siumai_roe")):
            me_s = bpy.data.meshes.new(f"{AREA}_hk_{tag}_{st_tag}_{nm_s}_me")
            bm_s.to_mesh(me_s); bm_s.free()
            o_s = bpy.data.objects.new(f"{AREA}_hk_{tag}_{st_tag}_{nm_s}", me_s)
            o_s.data.materials.append(mats[mk_s])
            set_smooth(o_s); col.objects.link(o_s); o_s.parent = root

        # C) Sculpted Baked Golden-Brown Egg-Waffle Sheets ('雞蛋仔') leaning in Slim Dark Stainless Wire Cooling Rack!
        ew_x, ew_y = x_off + 0.58, -0.04
        if st_tag == "w":
            return
        fast_box(f"{AREA}_hk_{tag}_{st_tag}_ew_base", col, ew_x - 0.16, ew_x + 0.16, ew_y - 0.16, ew_y + 0.16, ch, ch + 0.09, mats["dark_iron"], bevel=0.01).parent = root
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_ew_plate", col, (ew_x, ew_y, ch + 0.105), 0.13, 0.035, mats["dark_iron"], verts=18, bevel=0.006).parent = root
        fast_cyl(f"{AREA}_hk_{tag}_{st_tag}_ew_hdl", col, (ew_x, ew_y + 0.20, ch + 0.115), 0.014, 0.18, mats["wood_cart"], rot=(math.pi * 0.5, 0, 0), verts=8).parent = root

        # Slim open dark brushed stainless-steel wire cooling rack (ZERO glowing solid slab!)
        rack = bpy.data.objects.new(f"{AREA}_hk_{tag}_{st_tag}_rack", None)
        col.objects.link(rack)
        rack.parent = root
        rack.location = (ew_x, ew_y - 0.255, ch + 0.004)
        rack.rotation_euler = (math.radians(-16.0), 0.0, math.radians(38.0 if cw > 2.2 else 11.0))
        # Slim dark brushed steel base drip tray + open tubular stainless wire back/side rungs
        fast_box(rack.name + "_base", col, -0.132, 0.132, -0.068, 0.036, 0.0, 0.014, mats["wire_rack_steel"], bevel=0.003).parent = rack
        fast_box(rack.name + "_fstop", col, -0.132, 0.132, -0.068, -0.058, 0.012, 0.036, mats["wire_rack_steel"], bevel=0.002).parent = rack
        # Outer open wire U-frame & vertical cooling wire bars
        bkit.add_neon_tube_path(
            rack.name + "_uframe", col,
            [(-0.128, 0.026, 0.010), (-0.128, 0.026, 0.278), (0.128, 0.026, 0.278), (0.128, 0.026, 0.010)],
            radius=0.0042, mat=mats["wire_rack_steel"]
        ).parent = rack
        for rx_w in (-0.078, -0.026, 0.026, 0.078):
            fast_cyl(rack.name + f"_vrung_{rx_w:+.2f}", col, (rx_w, 0.026, 0.144), 0.0026, 0.264, mats["wire_rack_steel"], verts=8).parent = rack
        for rz_w in (0.088, 0.168, 0.238):
            fast_cyl(rack.name + f"_hrung_{rz_w:.2f}", col, (0.0, 0.026, rz_w), 0.0026, 0.256, mats["wire_rack_steel"], rot=(0, math.pi * 0.5, 0), verts=8).parent = rack
        for side in (-1.0, 1.0):
            bkit.add_neon_tube_path(
                rack.name + f"_side_{int(side)}", col,
                [(side * 0.128, -0.062, 0.028), (side * 0.128, -0.058, 0.205), (side * 0.128, 0.026, 0.245)],
                radius=0.0036, mat=mats["wire_rack_steel"]
            ).parent = rack

        # 2 sculpted baked golden-brown '雞蛋仔' egg-waffle sheets (honeycomb of spherical puffs + thin crispy wafer web!)
        bm_ew = bmesh.new()
        for sh_i, (sh_y, sh_xoff, sh_rot) in enumerate(((-0.024, 0.0, 0.0), (0.006, 0.010, -4.0))):
            # Thin oval/hexagonal crispy connecting wafer web tucked between the spherical puffs
            web_r = bmesh.ops.create_cube(bm_ew, size=1.0)
            bmesh.ops.scale(bm_ew, vec=(0.205, 0.0045, 0.232), verts=web_r["verts"])
            bmesh.ops.translate(bm_ew, vec=(sh_xoff, sh_y, 0.138), verts=web_r["verts"])
            # Staggered 5x6 honeycomb grid of plump golden-brown egg-waffle puffs (30 puffs per sheet!)
            for j in range(6):
                cols_row = 5 if (j % 2 == 0) else 4
                for k in range(cols_row):
                    px = sh_xoff + (k - (cols_row - 1) * 0.5) * 0.043 + rng_fb.uniform(-0.0018, 0.0018)
                    pz = 0.036 + j * 0.0405 + rng_fb.uniform(-0.0018, 0.0018)
                    rad_p = rng_fb.uniform(0.0175, 0.0198)
                    ball = bmesh.ops.create_uvsphere(bm_ew, u_segments=12, v_segments=8, radius=rad_p)
                    bmesh.ops.scale(bm_ew, vec=(0.98, 0.88, 1.06), verts=ball["verts"])
                    bmesh.ops.translate(bm_ew, vec=(px, sh_y - 0.006, pz), verts=ball["verts"])
        bmesh.ops.recalc_face_normals(bm_ew, faces=bm_ew.faces)
        me_ew = bpy.data.meshes.new(f"{AREA}_hk_{tag}_{st_tag}_waffles_me")
        bm_ew.to_mesh(me_ew); bm_ew.free()
        o_ew = bpy.data.objects.new(f"{AREA}_hk_{tag}_{st_tag}_waffles", me_ew)
        o_ew.data.materials.append(mats["egg_waffle"])
        set_smooth(o_ew); col.objects.link(o_ew); o_ew.parent = rack

    if cw > 2.2:
        # Wide dual-counter Mong Kok stall: rich steaming food displays at BOTH west & east halves (Shots 05 & 06!)
        _add_food_station("w", -0.60)
        _add_food_station("e", +0.56)
    else:
        _add_food_station("c", 0.0)

    # D) Stainless tongs, ladle, red/yellow condiment squeeze bottles & stacked paper skewer cups
    fast_cyl(f"{AREA}_hk_{tag}_cup_stk", col, (-hw + 0.14, -0.22, ch + 0.095), 0.042, 0.19, mats["paper_cup"], verts=14).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_sauce_r", col, (-hw + 0.25, -0.26, ch + 0.10), 0.028, 0.20, mats["sauce_red"], verts=12, bevel=0.008).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_sauce_y", col, (-hw + 0.32, -0.25, ch + 0.095), 0.026, 0.19, mats["sauce_yellow"], verts=12, bevel=0.008).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_jar", col, (-hw + 0.18, +0.12, ch + 0.08), 0.055, 0.16, mats["stainless_cart"], verts=14).parent = root
    fast_cyl(f"{AREA}_hk_{tag}_ladle", col, (-0.28, +0.06, ch + 0.24), 0.007, 0.30, mats["stainless_cart"], rot=(math.radians(-28), math.radians(18), 0), verts=8).parent = root

    # 8. Steam handled 100% by LIFE's true 3D turbulent volumetric steam plumes (ZERO flat glowing steam cards/domes!)

    return root


def build_hk_chestnut_stall(col, mats, tag, x, y, yaw_deg=180.0):
    """Builds compact warm-lit HK Roast Chestnut Cart ('炒栗子'):
    weathered wood/steel rolling cart, glowing warm backlit vertical '炒栗子' plaque,
    dark cast-iron roasting wok packed with glossy roasted chestnuts over glowing amber charcoal bed,
    2 bare hanging 2700K bulbs + 30W local warm POINT light, and aproned vendor silhouette."""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_chestnut_{tag}_root", None)
    root.location = (x, y, gz)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    cw, cd, ch = 1.24, 0.70, 0.90
    hw, hd = cw * 0.5, cd * 0.5

    # Caster wheels + dark wood/iron cart cabinet
    for cx in (-hw + 0.10, hw - 0.10):
        for cy in (-hd + 0.08, hd - 0.08):
            wh = fast_cyl(f"{AREA}_ch_{tag}_w_{cx:+.2f}_{cy:+.2f}", col, (cx, cy, 0.058), 0.058, 0.034, mats["tire"], rot=(math.pi * 0.5, 0, 0), verts=12)
            set_smooth(wh); wh.parent = root
    fast_box(f"{AREA}_ch_{tag}_body", col, -hw, hw, -hd, hd, 0.12, ch - 0.03, mats["wood_cart"], bevel=0.012).parent = root
    fast_box(f"{AREA}_ch_{tag}_top", col, -hw - 0.02, hw + 0.02, -hd - 0.02, hd + 0.02, ch - 0.03, ch, mats["weathered_steel"], bevel=0.008).parent = root

    # Corner canopy poles & sloped dark galvanized/vinyl rain hood (z = 2.04..2.32m)
    for idx, (px, py, pz) in enumerate(((-hw + 0.02, -hd + 0.02, 2.06), (hw - 0.02, -hd + 0.02, 2.06), (-hw + 0.02, hd - 0.02, 2.30), (hw - 0.02, hd - 0.02, 2.30))):
        fast_cyl(f"{AREA}_ch_{tag}_p_{idx}", col, (px, py, 0.14 + (pz - 0.14) * 0.5), 0.013, pz - 0.14, mats["dark_iron"], verts=8).parent = root
    hood = fast_box(f"{AREA}_ch_{tag}_hood", col, -hw - 0.08, hw + 0.08, -hd - 0.12, hd + 0.10, 2.16, 2.21, mats["hawker_tarp"], bevel=0.01)
    hood.rotation_euler = (math.radians(-14.0), 0.0, 0.0)
    hood.parent = root

    # Glowing amber charcoal furnace opening + dark iron roasting wok piled with glossy roasted chestnuts!
    fast_cyl(f"{AREA}_ch_{tag}_stove", col, (-0.12, -0.02, ch + 0.05), 0.29, 0.12, mats["dark_iron"], verts=20).parent = root
    fast_box(f"{AREA}_ch_{tag}_ember", col, -0.26, +0.02, -hd - 0.01, -hd + 0.04, ch - 0.16, ch - 0.05, mats["ember_charcoal"], bevel=0.006).parent = root
    fast_cyl(f"{AREA}_ch_{tag}_wok_emb", col, (-0.12, -0.02, ch + 0.10), 0.26, 0.02, mats["ember_charcoal"], verts=18).parent = root
    # Curved cast-iron wok rim + mound of glossy dark roasted chestnuts
    bm_wk = bmesh.new()
    bmesh.ops.create_cone(bm_wk, cap_ends=True, cap_tris=False, segments=22, radius1=0.22, radius2=0.31, depth=0.14)
    bmesh.ops.translate(bm_wk, vec=(-0.12, -0.02, ch + 0.16), verts=bm_wk.verts)
    me_wk = bpy.data.meshes.new(f"{AREA}_ch_{tag}_wok_me")
    bm_wk.to_mesh(me_wk); bm_wk.free()
    owk = bpy.data.objects.new(f"{AREA}_ch_{tag}_wok", me_wk)
    owk.data.materials.append(mats["dark_iron"])
    set_smooth(owk); col.objects.link(owk); owk.parent = root

    bm_cn = bmesh.new()
    rng_cn = random.Random(99)
    for k in range(42):
        rf = (k / 42.0) ** 0.55
        rp = rf * 0.24
        ap = k * 2.39996
        res = bmesh.ops.create_icosphere(bm_cn, subdivisions=1, radius=rng_cn.uniform(0.019, 0.025))
        bmesh.ops.translate(bm_cn, vec=(-0.12 + rp * math.cos(ap), -0.02 + rp * math.sin(ap), ch + 0.21 + 0.045 * (1.0 - rf * 0.7)), verts=res["verts"])
    me_cn = bpy.data.meshes.new(f"{AREA}_ch_{tag}_nuts_me")
    bm_cn.to_mesh(me_cn); bm_cn.free()
    ocn = bpy.data.objects.new(f"{AREA}_ch_{tag}_nuts", me_cn)
    ocn.data.materials.append(mats["chestnut_dark"])
    set_smooth(ocn); col.objects.link(ocn); ocn.parent = root

    # Paper bags stack on right of cart
    fast_box(f"{AREA}_ch_{tag}_bags", col, 0.30, 0.52, -0.18, 0.14, ch, ch + 0.12, mats["paper_cup"], bevel=0.008).parent = root

    # Glowing warm backlit HORIZONTAL '炒栗子' lightbox at near corner (local +X -> faces world -X in Shot 05 & 06!)
    pl_piv = bpy.data.objects.new(f"{AREA}_ch_{tag}_plaque_piv", None)
    pl_piv.location = (+hw + 0.06, -hd - 0.12, 1.94)
    pl_piv.rotation_euler = (0.0, 0.0, +math.pi * 0.5)  # faces world -X cleanly down Shot 05 & 06!
    col.objects.link(pl_piv); pl_piv.parent = root
    fast_box(f"{AREA}_ch_{tag}_pl_case", col, -0.40, 0.40, -0.024, 0.024, -0.20, 0.20, mats["dark_iron"], bevel=0.006).parent = pl_piv
    make_decal_plane(f"{AREA}_ch_{tag}_pl_f", col, 0.76, 0.37, mats["hawker_chestnut"], loc=(0.0, -0.026, 0.0), rot=(0.0, 0.0, 0.0)).parent = pl_piv
    make_decal_plane(f"{AREA}_ch_{tag}_pl_b", col, 0.76, 0.37, mats["hawker_chestnut"], loc=(0.0, +0.026, 0.0), rot=(0.0, 0.0, math.pi)).parent = pl_piv

    # 2 hanging bare 2700K tungsten bulbs + warm 30W POINT light + subtle roast smoke wisp
    for bi, bx in enumerate((-0.26, +0.26)):
        fast_cyl(f"{AREA}_ch_{tag}_bc_{bi}", col, (bx, -0.16, 2.02), 0.004, 0.22, mats["cable"], verts=6).parent = root
        bm_gl = bmesh.new()
        bmesh.ops.create_uvsphere(bm_gl, u_segments=10, v_segments=8, radius=0.032)
        bmesh.ops.translate(bm_gl, vec=(bx, -0.16, 1.90), verts=bm_gl.verts)
        me_gl = bpy.data.meshes.new(f"{AREA}_ch_{tag}_bg_{bi}_me")
        bm_gl.to_mesh(me_gl); bm_gl.free()
        o_gl = bpy.data.objects.new(f"{AREA}_ch_{tag}_bg_{bi}", me_gl)
        o_gl.data.materials.append(mats["bulb_2700k"])
        set_smooth(o_gl); col.objects.link(o_gl); o_gl.parent = root
        o_gl.visible_shadow = False
        o_gl.visible_glossy = False
        _hanging_light(col,root,f"{AREA}_ch_{tag}_lamp_{bi}",(bx,-.16,1.90),12)
    return root


def build_hk_red_minibus(col, mats, x=22.5, y=10.15, yaw_deg=0.0):
    """Builds the iconic Hong Kong Toyota Coaster Red-Roof Cream Public Light Bus ('旺角 小巴'):
    - Exact root name: STREET_PROPS_minibus_root
    - Authentic proportions: 6.90m x 2.08m x 2.66m with sculpted curved crimson roof crown & beveled shoulders
    - Weathered cream-yellow lower body (#C6B588) with wet road-spray lower skirt & rain-streak grime
    - Glowing front & rear route boxes ('旺角 小巴'), crisp uncropped '公共小巴 PUBLIC LIGHT BUS 16 SEATS' side & rear decals
    - Dark rain-streaked tinted windows hiding the interior cleanly (ZERO bald mannequin heads!)
    - Rear wiper blade, chrome Toyota emblem, recessed dark-bezel multi-chamber tail lights & yellow HK plate ('MT 4426')."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    z_f = ground.z(x + 2.0 * ca, y + 2.0 * sa)
    z_r = ground.z(x - 2.0 * ca, y - 2.0 * sa)
    z_mid = 0.5 * (z_f + z_r)
    pitch = math.atan2(z_r - z_f, 4.0)

    root = bpy.data.objects.new(f"{AREA}_minibus_root", None)
    root.location = (x, y, z_mid)
    root.rotation_euler = (0.0, pitch, rad)
    col.objects.link(root)

    root.scale.y = .90  # compact 1.87 m body clears the opposing taxi lane
    hx, hy = 3.45, 1.04  # 6.90m x 2.08m

    def mbox(nm, x0, x1, y0, y1, z0, z1, mat, bevel=0.025):
        o = fast_box(f"{AREA}_mb_{nm}", col, x0, x1, y0, y1, z0, z1, mat, bevel=bevel)
        o.parent = root
        return o

    # 1. Weathered cream-yellow lower body (z = 0.34 .. 1.42) with rounded automotive corners + wheel-well arches
    lb = mbox("lower_body", -hx, hx, -hy, hy, 0.34, 1.42, mats["minibus_cream"], bevel=0.085)
    set_smooth(lb)

    # Sculpted curved beveled Toyota Coaster crimson-red roof crown (lofted dome cross-section, NOT boxy bricks!)
    bm_mr = bmesh.new()
    # Cross-section profile from z=2.06 up over curved shoulders to z=2.66 roof crown
    r_prof_yz = [
        (-hy + 0.015, 2.06),
        (-hy + 0.012, 2.24),
        (-hy + 0.036, 2.40),
        (-hy + 0.115, 2.53),
        (-hy + 0.280, 2.615),
        (0.0,         2.655),
        (+hy - 0.280, 2.615),
        (+hy - 0.115, 2.53),
        (+hy - 0.036, 2.40),
        (+hy - 0.012, 2.24),
        (+hy - 0.015, 2.06),
    ]
    rx_mb = [-hx + 0.01, -hx + 0.10, -hx + 0.28, -2.0, -0.5, +1.0, +2.4, hx - 0.28, hx - 0.10, hx - 0.01]
    mr_rings = []
    for rx in rx_mb:
        # Gentle longitudinal nose/tail roof-crown rounding & planform corner tuck
        ax = abs(rx)
        tuck = max(0.0, (ax - (hx - 0.32)) / 0.32)
        y_sc = 1.0 - 0.055 * (tuck ** 2.0)
        z_drop = 0.085 * (tuck ** 2.2)
        ring = [bm_mr.verts.new((rx, py * y_sc, pz - z_drop * max(0.0, (pz - 2.08) / 0.58))) for (py, pz) in r_prof_yz]
        mr_rings.append(ring)
    n_p = len(r_prof_yz)
    for i in range(len(mr_rings) - 1):
        for j in range(n_p - 1):
            bm_mr.faces.new((mr_rings[i][j], mr_rings[i + 1][j], mr_rings[i + 1][j + 1], mr_rings[i][j + 1]))
        # Close flat bottom soffit
        bm_mr.faces.new((mr_rings[i][-1], mr_rings[i + 1][-1], mr_rings[i + 1][0], mr_rings[i][0]))
    # Cap front & rear roof end faces cleanly
    bm_mr.faces.new(mr_rings[0][::-1])
    bm_mr.faces.new(mr_rings[-1])
    bmesh.ops.recalc_face_normals(bm_mr, faces=bm_mr.faces)
    me_mr = bpy.data.meshes.new(f"{AREA}_mb_roof_crown_me")
    bm_mr.to_mesh(me_mr); bm_mr.free()
    add_uv_box(me_mr, scale=0.5)
    o_mr = bpy.data.objects.new(f"{AREA}_mb_roof_crown", me_mr)
    o_mr.data.materials.append(mats["minibus_red"])
    set_smooth(o_mr); col.objects.link(o_mr); o_mr.parent = root
    # Streamlined beveled rooftop AC pod & rain-gutter chrome trim rail along roof edge
    ac_p = mbox("roof_ac", -1.15, 1.15, -0.56, 0.56, 2.61, 2.76, mats["bus_cream"], bevel=0.06)
    set_smooth(ac_p)
    for sy in (-1.0, 1.0):
        mbox(f"gutter_{int(sy)}", -hx + 0.04, hx - 0.04, sy * (hy - 0.025), sy * (hy + 0.012), 2.05, 2.085, mats["chrome"], bevel=0.004)

    # Rounded corner & window pillars (leaving REAL recessed window bays!)
    for cx0, cx1, nm in ((-hx, -hx + 0.24, "r"), (hx - 0.28, hx, "f")):
        for sy in (-1.0, 1.0):
            cp = mbox(f"cpil_{nm}_{int(sy)}", cx0, cx1, sy * (hy - 0.18), sy * hy, 1.38, 2.10, mats["minibus_cream"], bevel=0.036)
            set_smooth(cp)
    # Rear center mullion separating the iconic TWIN rear windows!
    mbox("rear_center_pil", -hx, -hx + 0.10, -0.055, 0.055, 1.38, 2.10, mats["minibus_cream"], bevel=0.012)
    # Side window pillars, rubber frames, mudflaps & iconic crimson-red/green beltline stripes
    for sy in (-1.0, 1.0):
        for wx in (-2.4, -1.2, 0.0, 1.2, 2.3):
            mbox(f"spil_{int(sy)}_{wx:.1f}", wx - 0.05, wx + 0.05, sy * (hy - 0.05), sy * (hy + 0.004), 1.40, 2.08, mats["rubber_wet"], bevel=0.005)
        mbox(f"stripe_r_{int(sy)}", -hx + 0.08, hx - 0.08, sy * (hy - 0.004), sy * (hy + 0.015), 1.15, 1.25, mats["minibus_red"], bevel=0.003)
        mbox(f"stripe_g_{int(sy)}", -hx + 0.08, hx - 0.08, sy * (hy - 0.004), sy * (hy + 0.014), 1.08, 1.14, mats["minibus_stripe_grn"], bevel=0.002)
        # Rear rubber mudflaps hanging behind rear wheels
        mbox(f"mudflap_{int(sy)}", -2.42, -2.37, sy * 0.72, sy * 1.02, 0.13, 0.36, mats["rubber_wet"], bevel=0.004)

    # Weathered muddy dark rubber front & rear bumpers
    mbox("bump_r", -hx - 0.075, -hx + 0.03, -hy - 0.01, hy + 0.01, 0.30, 0.52, mats["bumper_wet_grime"], bevel=0.028)
    mbox("bump_f", hx - 0.03, hx + 0.075, -hy - 0.01, hy + 0.01, 0.30, 0.52, mats["bumper_wet_grime"], bevel=0.028)

    # 2. Dark Shadowy Interior Cabin + Subtle Dark Rear Passenger Silhouettes & Dim Warm Ceiling Strip!
    mbox("int_floor", -3.2, 3.1, -0.94, 0.94, 0.62, 0.68, mats["car_interior_dark"])
    mbox("int_ceil_strip", -2.9, 2.7, -0.14, 0.14, 2.02, 2.05, mats["minibus_ceil_dim"], bevel=0.004)
    for rx in (-2.75, -1.85, -0.95, -0.05, 0.85, 1.75):
        for sy in (-1.0, 1.0):
            mbox(f"seat_{rx:.2f}_{int(sy)}", rx - 0.12, rx + 0.08, sy * 0.24, sy * 0.90, 0.70, 1.56, mats["interior_cloth"], bevel=0.03)
    # Subtle dark passenger shoulder/head silhouettes in rear two rows + front driver/dash behind transmissive windshield!
    mbox("front_dash", 2.72, 3.34, -0.88, 0.88, 1.02, 1.46, mats["interior_dash"], bevel=0.04)
    mbox("drv_sh", 2.18, 2.40, -0.72, -0.34, 1.38, 1.72, mats["driver_coat"], bevel=0.05)
    bm_mdh = bmesh.new()
    bmesh.ops.create_uvsphere(bm_mdh, u_segments=10, v_segments=8, radius=0.095)
    bmesh.ops.scale(bm_mdh, vec=(0.98, 0.90, 1.14), verts=bm_mdh.verts)
    bmesh.ops.translate(bm_mdh, vec=(2.28, -0.52, 1.86), verts=bm_mdh.verts)
    me_mdh = bpy.data.meshes.new(f"{AREA}_mb_drv_h_me")
    bm_mdh.to_mesh(me_mdh); bm_mdh.free()
    omdh = bpy.data.objects.new(f"{AREA}_mb_drv_h", me_mdh)
    omdh.data.materials.append(mats["driver_hair"])
    set_smooth(omdh); col.objects.link(omdh); omdh.parent = root
    for px_p, py_p, h_off in ((-2.68, -0.56, 0.0), (-2.68, +0.48, 0.03), (-1.78, -0.52, -0.02), (-1.78, +0.58, 0.02)):
        mbox(f"pas_sh_{px_p:.2f}_{py_p:+.2f}", px_p - 0.08, px_p + 0.10, py_p - 0.17, py_p + 0.17, 1.38, 1.66 + h_off, mats["car_interior_dark"], bevel=0.04)
        bm_ph = bmesh.new()
        bmesh.ops.create_uvsphere(bm_ph, u_segments=10, v_segments=8, radius=0.092)
        bmesh.ops.scale(bm_ph, vec=(0.95, 0.88, 1.12), verts=bm_ph.verts)
        bmesh.ops.translate(bm_ph, vec=(px_p + 0.01, py_p, 1.78 + h_off), verts=bm_ph.verts)
        me_ph = bpy.data.meshes.new(f"{AREA}_mb_ph_{px_p:.2f}_{py_p:+.2f}_me")
        bm_ph.to_mesh(me_ph); bm_ph.free()
        oph = bpy.data.objects.new(f"{AREA}_mb_ph_{px_p:.2f}_{py_p:+.2f}", me_ph)
        oph.data.materials.append(mats["car_interior_dark"])
        set_smooth(oph); col.objects.link(oph); oph.parent = root

    # 3. Real Transmissive Rain-Streaked Wet Automotive Glass (Twin Rear Windows, Side Panoramic & Windshield)
    for sy in (-1.0, 1.0):
        y0_w, y1_w = (0.06, 0.86) if sy > 0 else (-0.86, -0.06)
        mbox(f"rw_frt_{int(sy)}", -hx - 0.012, -hx + 0.05, y0_w, y1_w, 2.02, 2.08, mats["rubber_wet"], bevel=0.006)
        mbox(f"rw_frb_{int(sy)}", -hx - 0.012, -hx + 0.05, y0_w, y1_w, 1.42, 1.48, mats["rubber_wet"], bevel=0.006)
        _make_thin_glass_pane(
            f"{AREA}_mb_rglass_{int(sy)}", col,
            [(-hx + 0.022, y1_w, 1.48), (-hx + 0.022, y0_w, 1.48), (-hx + 0.022, y0_w, 2.02), (-hx + 0.022, y1_w, 2.02)],
            0.006, mats["minibus_glass"], root, center_ref=(0.0, 0.0, 1.72)
        )
        y_gl = sy * (hy - 0.022)
        pts_s = [(-3.20, y_gl, 1.42), (3.16, y_gl, 1.42), (3.16, y_gl, 2.06), (-3.20, y_gl, 2.06)]
        if sy < 0:
            pts_s = pts_s[::-1]
        _make_thin_glass_pane(f"{AREA}_mb_sglass_{int(sy)}", col, pts_s, 0.006, mats["minibus_glass"], root, center_ref=(0.0, 0.0, 1.72))
    _make_thin_glass_pane(
        f"{AREA}_mb_fglass", col,
        [(hx - 0.02, -0.88, 1.42), (hx - 0.02, 0.88, 1.42), (hx - 0.02, 0.88, 2.06), (hx - 0.02, -0.88, 2.06)],
        0.006, mats["minibus_glass"], root, center_ref=(0.0, 0.0, 1.72)
    )

    for z_trim in (1.427,2.075):
        mbox("glass_brightwork", -hx-.021,-hx-.012,-.90,.90,z_trim-.008,z_trim+.008,mats["chrome"],.003)
    _weighted_finish(lb)
    # Authentic Rear Wiper Blade & Pivot Boss on Rear Window!
    fast_cyl(f"{AREA}_mb_rwiper_piv", col, (-hx - 0.010, -0.44, 1.44), 0.018, 0.026, mats["rubber_wet"], rot=(0, math.pi * 0.5, 0), verts=10).parent = root
    bkit.add_neon_tube_path(
        f"{AREA}_mb_rwiper_arm", col,
        [(-hx - 0.020, -0.44, 1.44), (-hx - 0.022, -0.58, 1.66), (-hx - 0.022, -0.74, 1.84)],
        radius=0.008, mat=mats["rubber_wet"]
    ).parent = root
    bkit.add_neon_tube_path(
        f"{AREA}_mb_rwiper_bld", col,
        [(-hx - 0.016, -0.50, 1.54), (-hx - 0.016, -0.78, 1.89)],
        radius=0.006, mat=mats["dark_iron"]
    ).parent = root

    # 4. Glowing Front & Rear Route Boxes ('旺角 小巴') + Crisp Uncropped '公共小巴 PUBLIC LIGHT BUS 16 SEATS' Decals + Plate ('MT 4426')
    mbox("rbox_r_frm", -hx - 0.028, -hx + 0.04, -0.46, 0.46, 2.18, 2.44, mats["dark_iron"], bevel=0.010)
    make_decal_plane(f"{AREA}_mb_route_r", col, 0.84, 0.22, mats["minibus_route"], loc=(-hx - 0.032, 0.0, 2.31), rot=(0.0, 0.0, -math.pi * 0.5)).parent = root
    mbox("rbox_f_frm", hx - 0.04, hx + 0.028, -0.46, 0.46, 2.18, 2.44, mats["dark_iron"], bevel=0.010)
    make_decal_plane(f"{AREA}_mb_route_f", col, 0.84, 0.22, mats["minibus_route"], loc=(hx + 0.032, 0.0, 2.31), rot=(0.0, 0.0, +math.pi * 0.5)).parent = root

    # Crisp uncropped '公共小巴 PUBLIC LIGHT BUS 16 SEATS' rear decal positioned cleanly below rear windows!
    st_r = make_decal_plane(f"{AREA}_mb_stencil_r", col, 1.76, 0.27, mats["minibus_stencil"], loc=(-hx - 0.012, 0.0, 1.29), rot=(0.0, 0.0, -math.pi * 0.5))
    st_r.visible_shadow = False; st_r.parent = root
    # Rear bright chrome Toyota emblem & rear center door handle above plate
    em_mb = fast_cyl(f"{AREA}_mb_rear_emblem", col, (-hx - 0.012, 0.0, 1.05), 0.040, 0.014, mats["chrome_bright"], rot=(0, math.pi * 0.5, 0), verts=16, bevel=0.004)
    em_mb.scale = (1.0, 1.32, 0.88); em_mb.parent = root
    mbox("rear_hdl", -hx - 0.022, -hx + 0.004, -0.07, 0.07, 0.90, 0.94, mats["rubber_wet"], bevel=0.006)
    # Crisp uncropped '公共小巴 PUBLIC LIGHT BUS 16 SEATS' side lettering along BOTH flanks!
    for sy in (-1.0, 1.0):
        st_s = make_decal_plane(
            f"{AREA}_mb_stencil_s_{int(sy)}", col, 2.25, 0.34, mats["minibus_stencil"],
            loc=(-0.20, sy * (hy + 0.020), 0.94), rot=(0.0, 0.0, 0.0 if sy < 0 else math.pi)
        )
        st_s.visible_shadow = False; st_s.parent = root

    mbox("plate_frm", -hx - 0.024, -hx + 0.01, -0.18, 0.18, 0.62, 0.84, mats["rubber_wet"], bevel=0.004)
    make_decal_plane(f"{AREA}_mb_plate_r", col, 0.33, 0.195, mats["plate_yminibus"], loc=(-hx - 0.028, 0.0, 0.73), rot=(0.0, 0.0, -math.pi * 0.5)).parent = root

    # 5. Recessed Dark-Bezel Multi-Chamber Rear Taillight Clusters (Deep Black Dividers + Reflectors + Hot Bulb Cores!)
    for sy in (-1.0, 1.0):
        mbox(f"rtl_h_{int(sy)}", -hx - 0.026, -hx + 0.03, sy * 0.59, sy * 0.95, 0.61, 0.93, mats["lamp_housing"], bevel=0.008)
        # Outer black rubber bezel + recessed black chamber dividers reaching cleanly between outer lenses!
        mbox(f"rtl_bzt_{int(sy)}", -hx - 0.036, -hx - 0.014, sy * 0.584, sy * 0.956, 0.916, 0.936, mats["rubber_wet"], bevel=0.003)
        mbox(f"rtl_bzb_{int(sy)}", -hx - 0.036, -hx - 0.014, sy * 0.584, sy * 0.956, 0.604, 0.624, mats["rubber_wet"], bevel=0.003)
        mbox(f"rtl_bzi_{int(sy)}", -hx - 0.036, -hx - 0.014, sy * 0.584, sy * 0.602, 0.604, 0.936, mats["rubber_wet"], bevel=0.003)
        mbox(f"rtl_bzo_{int(sy)}", -hx - 0.036, -hx - 0.014, sy * 0.938, sy * 0.956, 0.604, 0.936, mats["rubber_wet"], bevel=0.003)
        mbox(f"rtl_divh_{int(sy)}", -hx - 0.034, -hx - 0.005, sy * 0.600, sy * 0.940, 0.748, 0.762, mats["lamp_housing"], bevel=0.002)
        mbox(f"rtl_divv_{int(sy)}", -hx - 0.034, -hx - 0.005, sy * 0.762, sy * 0.776, 0.620, 0.754, mats["lamp_housing"], bevel=0.002)
        # Upper ruby red brake/tail reflector cavity + glowing 3D bulb cores + fluted translucent lens
        mbox(f"rtl_ref_u_{int(sy)}", -hx - 0.012, -hx + 0.012, sy * 0.61, sy * 0.93, 0.765, 0.91, mats["lamp_reflector_red"], bevel=0.006)
        for by_mb in (0.69, 0.84):
            fast_cyl(f"{AREA}_mb_rtl_b_{int(sy)}_{by_mb:.2f}", col, (-hx - 0.018, sy * by_mb, 0.838), 0.024, 0.018, mats["bulb_red_core"], rot=(0, math.pi * 0.5, 0), verts=10).parent = root
        mbox(f"rtl_lred_{int(sy)}", -hx - 0.032, -hx - 0.020, sy * 0.604, sy * 0.936, 0.763, 0.915, mats["lens_red_minibus"], bevel=0.003)
        # Lower-inner smoky-clear unlit reverse + lower-outer warm amber turn bulb & fluted lens
        mbox(f"rtl_ref_r_{int(sy)}", -hx - 0.012, -hx + 0.012, sy * 0.61, sy * 0.758, 0.628, 0.744, mats["lamp_reflector"], bevel=0.004)
        mbox(f"rtl_lrev_{int(sy)}", -hx - 0.031, -hx - 0.020, sy * 0.604, sy * 0.761, 0.625, 0.747, mats["lens_clear_fluted"], bevel=0.003)
        mbox(f"rtl_ref_a_{int(sy)}", -hx - 0.012, -hx + 0.012, sy * 0.780, sy * 0.93, 0.628, 0.744, mats["lamp_reflector_amber"], bevel=0.004)
        fast_cyl(f"{AREA}_mb_rtl_a_{int(sy)}", col, (-hx - 0.018, sy * 0.855, 0.686), 0.020, 0.016, mats["bulb_amber_core"], rot=(0, math.pi * 0.5, 0), verts=10).parent = root
        mbox(f"rtl_lamb_{int(sy)}", -hx - 0.032, -hx - 0.020, sy * 0.777, sy * 0.936, 0.625, 0.747, mats["lens_amber_turn"], bevel=0.003)
        # Front warm headlights & chrome grille bar
        mbox(f"fhl_{int(sy)}", hx - 0.01, hx + 0.028, sy * 0.58, sy * 0.88, 0.68, 0.88, mats["lens_headlight"], bevel=0.008)
    mbox("fgrille", hx - 0.01, hx + 0.024, -0.52, 0.52, 0.68, 0.88, mats["chrome"], bevel=0.006)

    # 6. Four Grounded Minibus Tires (r = 0.38m) with Silver Steel Hubcaps
    wr = 0.38
    for ax in (2.05, -1.95):
        for sy in (-1.0, 1.0):
            t = fast_cyl(f"{AREA}_mb_t_{ax:.1f}_{int(sy)}", col, (ax, sy * (hy - 0.13), wr), wr, 0.24, mats["tire"], rot=(math.pi * 0.5, 0, 0), verts=22, bevel=0.032)
            set_smooth(t); t.parent = root
            h = fast_cyl(f"{AREA}_mb_h_{ax:.1f}_{int(sy)}", col, (ax, sy * (hy - 0.01), wr), wr * 0.54, 0.04, mats["hubcap_silver"], rot=(math.pi * 0.5, 0, 0), verts=16)
            set_smooth(h); h.parent = root
    return root


def build_hk_delivery_scooter(col, mats, tag, x, y, yaw_deg=0.0, cargo_kind="crate", paint_key="scooter_red", plate_key="plate_yscooter"):
    """Builds a sculpted parked Hong Kong delivery scooter / moped (L=1.84m, W=0.66m, H=1.18m):
    - Step-through body fairing, handlebars, twin chrome mirrors, tandem seat, angled kickstand
    - Yellow HK rear plate ('VB 3167'), ruby tail lamp, exhaust pipe
    - Strapped rear dark plastic delivery crate OR brushed silver/plastic thermal delivery box!"""
    gz = ground.z(x, y)
    root = bpy.data.objects.new(f"{AREA}_scooter_{tag}_root", None)
    root.location = (x, y, gz)
    # Authentic subtle lean on left side kickstand (-5 deg roll)
    root.rotation_euler = (math.radians(-5.0), 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    pmat = mats[paint_key]
    wr = 0.22

    # Front (+0.62) & rear (-0.60) rubber wheels with dark hubs & suspension forks
    for wx, wnm in ((+0.62, "f"), (-0.60, "r")):
        t = fast_cyl(f"{AREA}_sc_{tag}_w_{wnm}", col, (wx, 0.0, wr), wr, 0.105, mats["tire"], rot=(math.pi * 0.5, 0, 0), verts=20, bevel=0.022)
        set_smooth(t); t.parent = root
        rim = fast_cyl(f"{AREA}_sc_{tag}_rim_{wnm}", col, (wx, 0.0, wr), wr * 0.58, 0.112, mats["hubcap_silver"], rot=(math.pi * 0.5, 0, 0), verts=14)
        set_smooth(rim); rim.parent = root
    for sy in (-0.075, +0.075):
        fk = fast_cyl(f"{AREA}_sc_{tag}_fork_{sy:+.2f}", col, (0.56, sy, 0.44), 0.018, 0.48, mats["weathered_steel"], rot=(0, math.radians(-16), 0), verts=8)
        fk.parent = root

    # Step-through floorboard, curved front legshield fairing, rear side body panels & mudguards
    fast_box(f"{AREA}_sc_{tag}_floor", col, -0.24, 0.34, -0.18, 0.18, 0.20, 0.28, mats["rubber_wet"], bevel=0.015).parent = root
    shield = fast_box(f"{AREA}_sc_{tag}_shield", col, 0.32, 0.62, -0.20, 0.20, 0.26, 0.88, pmat, bevel=0.045)
    shield.rotation_euler = (0.0, math.radians(-14.0), 0.0); shield.parent = root
    fast_box(f"{AREA}_sc_{tag}_fend_f", col, 0.46, 0.78, -0.075, 0.075, 0.42, 0.48, pmat, bevel=0.016).parent = root
    fast_box(f"{AREA}_sc_{tag}_rear_b", col, -0.78, -0.06, -0.21, 0.21, 0.34, 0.72, pmat, bevel=0.048).parent = root
    fast_box(f"{AREA}_sc_{tag}_mud_r", col, -0.88, -0.74, -0.09, 0.09, 0.24, 0.52, mats["rubber_wet"], bevel=0.01).parent = root

    # Contoured black vinyl tandem seat
    seat = fast_box(f"{AREA}_sc_{tag}_seat", col, -0.68, -0.02, -0.17, 0.17, 0.70, 0.83, mats["rubber_wet"], bevel=0.045)
    set_smooth(seat); seat.parent = root

    # Handlebar cowl, headlight lens, handlebars, rubber grips & twin chrome round stalk mirrors!
    fast_box(f"{AREA}_sc_{tag}_cowl", col, 0.28, 0.46, -0.15, 0.15, 0.88, 1.01, pmat, bevel=0.025).parent = root
    fast_box(f"{AREA}_sc_{tag}_hl", col, 0.44, 0.475, -0.09, 0.09, 0.90, 0.99, mats["lens_headlight"], bevel=0.01).parent = root
    fast_cyl(f"{AREA}_sc_{tag}_hbar", col, (0.34, 0.0, 0.95), 0.014, 0.64, mats["dark_iron"], rot=(math.pi * 0.5, 0, 0), verts=10).parent = root
    for sy in (-1.0, 1.0):
        fast_cyl(f"{AREA}_sc_{tag}_grip_{int(sy)}", col, (0.34, sy * 0.28, 0.95), 0.020, 0.12, mats["rubber_wet"], rot=(math.pi * 0.5, 0, 0), verts=10).parent = root
        # Chrome mirror stalk + round mirror head
        bkit.add_neon_tube_path(
            f"{AREA}_sc_{tag}_mstalk_{int(sy)}", col,
            [(0.34, sy * 0.16, 0.97), (0.34, sy * 0.22, 1.08), (0.32, sy * 0.27, 1.13)],
            radius=0.006, mat=mats["chrome"]
        ).parent = root
        mh = fast_cyl(f"{AREA}_sc_{tag}_mhead_{int(sy)}", col, (0.31, sy * 0.28, 1.15), 0.048, 0.020, mats["chrome"], rot=(0, math.pi * 0.5, 0), verts=14, bevel=0.006)
        set_smooth(mh); mh.parent = root

    # Exhaust muffler pipe & angled steel side kickstand resting on ground
    fast_cyl(f"{AREA}_sc_{tag}_exh", col, (-0.52, -0.22, 0.28), 0.046, 0.48, mats["dark_iron"], rot=(0, math.radians(78), 0), verts=12, bevel=0.01).parent = root
    fast_cyl(f"{AREA}_sc_{tag}_stand", col, (-0.12, +0.20, 0.13), 0.011, 0.30, mats["dark_iron"], rot=(math.radians(28), math.radians(-12), 0), verts=8).parent = root

    # Rear tail-lamp, glowing red reflector, amber turn indicators & yellow HK rear license plate ('VB 3167')!
    fast_box(f"{AREA}_sc_{tag}_tl", col, -0.80, -0.76, -0.095, 0.095, 0.575, 0.685, mats["lens_red_brake"], bevel=0.008).parent = root
    for sy in (-0.11, +0.11):
        fast_box(f"{AREA}_sc_{tag}_ta_{sy:+.2f}", col, -0.80, -0.76, sy - 0.025, sy + 0.025, 0.59, 0.65, mats["lens_amber_turn"], bevel=0.005).parent = root
    make_decal_plane(
        f"{AREA}_sc_{tag}_plate", col, 0.18, 0.135, mats[plate_key],
        loc=(-0.885, 0.0, 0.40), rot=(0.0, 0.0, -math.pi * 0.5)
    ).parent = root

    # Chrome rear cargo rack + strapped rear delivery container!
    fast_box(f"{AREA}_sc_{tag}_rack", col, -0.94, -0.60, -0.18, 0.18, 0.74, 0.77, mats["weathered_steel"], bevel=0.005).parent = root
    if cargo_kind == "thermal":
        # Brushed silver/plastic insulated thermal food-delivery box
        fast_box(f"{AREA}_sc_{tag}_tbox", col, -1.04, -0.58, -0.22, 0.22, 0.77, 1.15, mats["thermal_silver"], bevel=0.018).parent = root
        fast_box(f"{AREA}_sc_{tag}_tlid", col, -1.05, -0.57, -0.23, 0.23, 1.10, 1.17, mats["dark_iron"], bevel=0.012).parent = root
    else:
        # Strapped plastic open-slat delivery crate (dark black for Shot 05 curb, weathered yellow for Shot 01/04 alley!)
        cm = mats["crate_yellow"] if cargo_kind == "yellow_crate" else mats["plastic_bin"]
        x0_c, x1_c, y0_c, y1_c, z0_c, z1_c = -1.02, -0.58, -0.22, 0.22, 0.77, 1.07
        fast_box(f"{AREA}_sc_{tag}_cr_b", col, x0_c, x1_c, y0_c, y1_c, z0_c, z0_c + 0.028, cm, bevel=0.004).parent = root
        for cx_p in (x0_c + 0.022, x1_c - 0.022):
            for cy_p in (y0_c + 0.022, y1_c - 0.022):
                fast_box(f"{AREA}_sc_{tag}_cr_p_{cx_p:.2f}_{cy_p:.2f}", col, cx_p - 0.02, cx_p + 0.02, cy_p - 0.02, cy_p + 0.02, z0_c + 0.02, z1_c, cm, bevel=0.004).parent = root
        for rz in (z0_c + 0.13, z1_c - 0.02):
            fast_box(f"{AREA}_sc_{tag}_cr_r1_{rz:.2f}", col, x0_c, x1_c, y0_c, y0_c + 0.022, rz - 0.02, rz + 0.02, cm, bevel=0.003).parent = root
            fast_box(f"{AREA}_sc_{tag}_cr_r2_{rz:.2f}", col, x0_c, x1_c, y1_c - 0.022, y1_c, rz - 0.02, rz + 0.02, cm, bevel=0.003).parent = root
            fast_box(f"{AREA}_sc_{tag}_cr_r3_{rz:.2f}", col, x0_c, x0_c + 0.022, y0_c, y1_c, rz - 0.02, rz + 0.02, cm, bevel=0.003).parent = root
            fast_box(f"{AREA}_sc_{tag}_cr_r4_{rz:.2f}", col, x1_c - 0.022, x1_c, y0_c, y1_c, rz - 0.02, rz + 0.02, cm, bevel=0.003).parent = root
        # Elastic bungee strap over crate
        bkit.add_neon_tube_path(
            f"{AREA}_sc_{tag}_strap", col,
            [(-0.80, -0.23, 0.76), (-0.80, -0.23, 1.075), (-0.80, +0.23, 1.075), (-0.80, +0.23, 0.76)],
            radius=0.007, mat=mats["bollard_yellow"]
        ).parent = root
    return root


def build_right_side_streetlife(col, mats):
    """Populates Shot 05's right-hand pavement & building facade (x = +9..+30, y = 0.0..4.35):
    - 4 warm illuminated weathered HK backlit acrylic fascia/awning sign boxes + under-awning fluorescent battens
    - 2 warm glowing shop doorway transoms motivating pavement light pools
    - Roadside HK green-and-yellow bollards & extended curb guardrail (broken cleanly for delivery scooters!)
    - Hand-truck with stacked delivery crates, shuttered-shop crate stacks & galvanized bins
    """
    # 1. Warm Illuminated Right-Side Awning / Facia Acrylic Sign Boxes + Under-Awning Fluorescent Battens!
    #    Mounted cleanly on near-right Tong Lau facade (y = 0.04..0.38, z = 2.58..3.36) — clear of Hawker Stalls #2 & #3!
    rside_signs = [
        ("rs0", 11.2, 14.0, 2.62, 3.34, "rside_sign_0", True),
        ("rs1", 15.2, 18.6, 2.58, 3.32, "rside_sign_1", True),
        ("rs2", 20.8, 23.8, 2.64, 3.36, "rside_sign_2", False),
        ("rs3", 25.4, 28.8, 2.60, 3.34, "rside_sign_3", True),
    ]
    for tag, x0, x1, z0, z1, mkey, has_batten in rside_signs:
        cx = 0.5 * (x0 + x1)
        w = (x1 - x0) - 0.08
        h = (z1 - z0) - 0.08
        # Weathered dark steel lightbox case + top rain awning overhang
        fast_box(f"{AREA}_rsign_{tag}_case", col, x0, x1, 0.02, 0.30, z0, z1, mats["dark_iron"], bevel=0.008)
        fast_box(f"{AREA}_rsign_{tag}_canopy", col, x0 - 0.08, x1 + 0.08, 0.02, 0.92, z0 - 0.06, z0 + 0.02, mats["weathered_steel"], bevel=0.008)
        # Backlit emissive acrylic front face (+Y -> rot_z = pi)
        make_decal_plane(
            f"{AREA}_rsign_{tag}_face", col, w, h, mats[mkey],
            loc=(cx, 0.306, 0.5 * (z0 + z1)), rot=(0.0, 0.0, math.pi)
        )
        # Small projecting perpendicular side lightbox at the leading edge (-X face visible directly down Shot 05!)
        fast_box(f"{AREA}_rsign_{tag}_proj_c", col, x0 - 0.14, x0 + 0.06, 0.32, 1.48, z0 - 0.02, z1 - 0.04, mats["dark_iron"], bevel=0.008)
        make_decal_plane(
            f"{AREA}_rsign_{tag}_proj_f", col, 1.08, h * 0.92, mats[mkey],
            loc=(x0 - 0.146, 0.90, 0.5 * (z0 + z1) - 0.03), rot=(0.0, 0.0, -math.pi * 0.5)
        )
        make_decal_plane(
            f"{AREA}_rsign_{tag}_proj_b", col, 1.08, h * 0.92, mats[mkey],
            loc=(x0 + 0.066, 0.90, 0.5 * (z0 + z1) - 0.03), rot=(0.0, 0.0, +math.pi * 0.5)
        )
        # Warm under-awning fluorescent batten tube casting real glow onto sidewalk & umbrella pedestrians!
        if has_batten:
            fast_box(f"{AREA}_rsign_{tag}_hood", col, x0 + 0.25, x1 - 0.25, 0.44, 0.58, z0 - 0.09, z0 - 0.055, mats["dark_iron"])
            fast_cyl(
                f"{AREA}_rsign_{tag}_tube", col, (cx, 0.51, z0 - 0.105), 0.018, (x1 - x0) - 0.65,
                mats["awning_batten_warm"], rot=(0, math.pi * 0.5, 0), verts=10
            )

    # 2. Warm Illuminated Shop Doorway Transom Windows (x=+12.1, +17.0, +24.8, y=0.04, z=2.05..2.48)
    for ti, (tx0, tx1, m_tr) in enumerate((
        (11.4, 13.0, mats["transom_warm"]),
        (16.2, 17.8, mats["transom_warm"]),
        (21.4, 22.8, mats["transom_cool"]),
        (26.4, 27.9, mats["transom_warm"]),
    )):
        fast_box(f"{AREA}_rtrans_{ti}_fr", col, tx0 - 0.04, tx1 + 0.04, 0.01, 0.07, 2.02, 2.48, mats["dark_iron"])
        fast_box(f"{AREA}_rtrans_{ti}_gl", col, tx0, tx1, 0.05, 0.08, 2.06, 2.44, m_tr)

    # 3. HK Roadside Bollards & Distant Guardrail along Right Pavement (clear of Scooter #1 at x=9.2 & near_r_mid guardrail x=10.8..19.0!)
    build_hk_guardrail_run(col, mats, "near_r_far", x_start=+24.5, x_end=+35.5, y=4.35, mat_key="guardrail_yb")
    for bi, (bx, by) in enumerate((
        (22.15, 3.92), (24.20, 4.28), (28.60, 3.92),
    )):
        build_hk_bollard(col, mats, f"r_{bi:02d}", bx, by)

    # 4. Delivery Hand-Truck, Stacked Crates & Shuttered-Shop Clutter along Right Building Wall (clear of Stalls #2 & #3!)
    build_hk_handtruck_and_crates(col, mats, x=13.35, y=0.68, yaw_deg=-12.0)
    rside_crates = [
        (11.55, 0.56, 4.0,  ["crate_red", "crate_green", "crate_red"]),
        (12.18, 0.54, -6.0, ["crate_blue", "crate_yellow"]),
        (17.55, 0.56, 8.0,  ["crate_red", "crate_blue", "crate_yellow"]),
        (18.18, 0.55, -3.0, ["crate_green", "crate_green"]),
        (23.40, 0.58, 5.0,  ["crate_blue", "crate_red"]),
    ]
    for si, (cx, cy, yaw, cks) in enumerate(rside_crates):
        for lv, ck in enumerate(cks):
            build_plastic_crate(col, mats, f"rs_{si:02d}_{lv}", cx, cy, lv * 0.292, yaw + lv * 3.0, ck)

    build_alley_metal_bin(col, mats, "rside_0", 14.35, 0.58, 18.0)
    build_alley_metal_bin(col, mats, "rside_1", 22.75, 0.60, -14.0)


def _animate_taxi(root, wheel_pivs, keyframes, wheel_r=0.312):
    """Smoothly keyframes a hero HK taxi (pure location & rotation_euler + proportional wheel spin)
    with AUTO_CLAMPED Bezier handles so deceleration/stops hold rock-steady with ZERO overshoot."""
    wb_half = 1.38
    tw_half = 0.7525
    cum_dist = 0.0
    prev_xy = None
    for frame_num, x, y, yaw_deg in keyframes:
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        z_fl = ground.z(x + wb_half * ca - tw_half * sa, y + wb_half * sa + tw_half * ca)
        z_fr = ground.z(x + wb_half * ca + tw_half * sa, y + wb_half * sa - tw_half * ca)
        z_rl = ground.z(x - wb_half * ca - tw_half * sa, y - wb_half * sa + tw_half * ca)
        z_rr = ground.z(x - wb_half * ca + tw_half * sa, y - wb_half * sa - tw_half * ca)
        zf = 0.5 * (z_fl + z_fr)
        zr = 0.5 * (z_rl + z_rr)
        zl = 0.5 * (z_fl + z_rl)
        zri = 0.5 * (z_fr + z_rr)
        z_mid = 0.25 * (z_fl + z_fr + z_rl + z_rr) + 0.004
        pitch = math.atan2(zr - zf, 2.0 * wb_half)
        roll = math.atan2(zl - zri, 2.0 * tw_half)
        root.location = (x, y, z_mid)
        root.rotation_euler = (roll, pitch, rad)
        root.keyframe_insert(data_path="location", frame=frame_num)
        root.keyframe_insert(data_path="rotation_euler", frame=frame_num)

        if prev_xy is not None:
            cum_dist += math.hypot(x - prev_xy[0], y - prev_xy[1])
        prev_xy = (x, y)
        spin_y = cum_dist / max(0.05, wheel_r)
        for wp in wheel_pivs:
            wp.rotation_euler = (0.0, spin_y, 0.0)
            wp.keyframe_insert(data_path="rotation_euler", frame=frame_num)

    # Set AUTO_CLAMPED Bezier handles on all fcurves (Blender 5.x layered action channelbags + legacy fallback)
    def _iter_action_fcurves(act):
        if hasattr(act, "fcurves"):
            for fc in act.fcurves:
                yield fc
        elif hasattr(act, "layers"):
            for layer in act.layers:
                for strip in layer.strips:
                    if hasattr(strip, "channelbags"):
                        for bag in strip.channelbags:
                            for fc in bag.fcurves:
                                yield fc

    for obj in [root] + list(wheel_pivs):
        ad = obj.animation_data
        if ad and ad.action:
            for fc in _iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bkit.clear_caches()
    _clear_prop_caches()
    col = bkit.make_collection(AREA)
    mats = build_materials()

    # 1. AUTHENTIC HERO HONG KONG TOYOTA CROWN COMFORT (YXS10) URBAN RED TAXIS!
    # Taxi A ('KF 3627' — Shot 01 Front-Three-Quarter Approaching Hero):
    # Positioned cleanly on dark wet asphalt at (+1.35, 6.42, yaw=213.0 deg) -> fl_tire_y=4.94m (>34cm clear of 4.60 curb!),
    # prominently displaying chrome grille, white KF 3627 front plate, green 5 SEATS badge & warm headlamp flare!
    taxi_a_root, taxi_a_wheels = build_hk_taxi(
        col, mats, "hero_A", x=+1.35, y=6.42, yaw_deg=213.0,
        rear_plate_key="plate_y1", braking=False, spray_mode="front_left", forhire_side="left", fender_5seats=False
    )
    _animate_taxi(taxi_a_root, taxi_a_wheels, [
        (1,   45.0, 6.10, 180.0),
        (245, 45.0, 6.10, 180.0),
        (310, 17.5, 6.15, 182.0),
        (335,  9.0, 6.25, 190.0),
        (352,  4.1, 6.48, 204.0),
        (370, +1.41, 6.46, 213.0),  # ~0.15 m/s gentle rainy-traffic creep begins
        (385, +1.35, 6.42, 213.0),  # Shot 01 TACK-SHARP front-3/4 hero frame on wet dark asphalt!
        (400, +1.29, 6.38, 213.0),  # ~0.15 m/s creep ends
        (435, -3.40, 6.55, 192.0),
        (485, -16.0, 6.80, 180.0),
        (530, -31.5, 6.95, 180.0),
        (560, -42.0, 6.95, 180.0),  # Completely offscreen west (NEVER in Shot 04 or 05!)
        (1800,-42.0, 6.95, 180.0),
    ])

    # Taxi B (Shot 04 Side-Profile Hero — shifted right +0.80m to (+2.15, 8.45, yaw=0.0 deg) anchoring lower-right!):
    # Drives smoothly eastbound (-X -> +X) into a crisp calm hold at (+2.15, 8.45, yaw=0.0 deg) during f1030..f1085,
    # then smoothly merges past Minibus & exits offscreen east past x=+48.0 BEFORE f1135 so it NEVER clutters Shot 05!
    taxi_b_root, taxi_b_wheels = build_hk_taxi(
        col, mats, "hero_B", x=+2.15, y=8.45, yaw_deg=0.0,
        rear_plate_key="plate_y2", braking=True, spray_mode=None, forhire_side="right", fender_5seats=True
    )
    _animate_taxi(taxi_b_root, taxi_b_wheels, [
        (1,    -46.0, 8.45, 0.0),
        (900,  -46.0, 8.45, 0.0),
        (965,  -14.5, 8.45, 0.0),
        (1005, -2.40, 8.45, 0.0),
        (1030, +2.15, 8.45, 0.0),    # Crisp calm hold starts
        (1060, +2.15, 8.45, 0.0),    # Shot 04 hero full right-facing profile!
        (1085, +2.15, 8.45, 0.0),    # Calm hold ends
        (1097, 7.6, 9.66, 12),
        (1106, 14.5,10.86, 8),
        (1112, 20.0,11.56, 0),
        (1132, 48.0,11.56, 0),
        (1150, 62.0,11.56, 0),
        (1800, 62.0,11.56, 0),
    ])

    # Taxi C ('LD 7281' — Shot 05 Rear-3/4 Foreground Hero):
    # Held 100% OFF-CAMERA WEST of Shot 04 (f1060..f1085, x=-10.5..-9.5, ZERO vertices in Shot 04 frustum!),
    # then smoothly drives FORWARD (+X) across f1086..f1135 into its exact Shot 05 hero pose (+5.75, 6.85, yaw=-4.0 deg),
    # holding rock-solid through f1150..f1160 before smoothly accelerating away east before Shot 06!
    taxi_c_root, taxi_c_wheels = build_hk_taxi(
        col, mats, "corridor_C", x=+5.75, y=6.85, yaw_deg=-4.0,
        rear_plate_key="plate_y_ld", braking=True, spray_mode="rear", forhire_side="left", fender_5seats=True
    )
    _animate_taxi(taxi_c_root, taxi_c_wheels, [
        (1,    -32.0, 10.85, 0.0),
        (975,  -32.0, 10.85, 0.0),   # Completely offscreen & clear of hero_A (y<=6.95), hero_B (y=8.45), left_3 (x=-18)
        (1010, -24.0,  7.60, -8.0),  # Smoothly merges into eastbound lane well behind hero_B
        (1040, -12.5,  6.85, 0.0),   # Completely outside Shot 04 left edge!
        (1060, -10.5,  6.85, 0.0),   # Shot 04 (f1060): ZERO vertices in frustum (>40% horizontal margin!)
        (1085,  -9.5,  6.85, 0.0),   # Holds outside Shot 04 until Shot 04 finishes!
        (1110,  -1.8,  6.85, -1.5),  # Smooth forward drive (+X) into Shot 05 corridor as camera pans east
        (1126,  +3.8,  6.85, -3.2),
        (1135,  +5.75, 6.85, -4.0),  # Arrives cleanly at exact Shot 05 hero pose!
        (1150,  +5.75, 6.85, -4.0),  # Shot 05 TACK-SHARP hero frame!
        (1160,  +5.75, 6.85, -4.0),
        (1171,  +7.80, 8.10, 36.0),
        (1184, +10.40,10.15, 18.0),
        (1197, +16.40,11.36,  6.0),
        (1202, +20.0, 11.57,  0.0),
        (1230, +49.5, 11.57,  0.0),
        (1256, +56.0, 11.57,  0.0),
        (1800, +56.0, 11.57,  0.0),
    ])

    # Taxi D (Shot 06 Front-Facing Red-and-Silver HK Taxi on left wet street u=0.01..0.11 at yaw=-122 deg!):
    # Hidden far offscreen east during Shots 01, 04 & 05 (f1..f1153 at x=72.0), glides cleanly into (+15.2, 5.58, yaw=180 deg)
    # for f1220..f1320 so Shot 06's left wet lane displays its glowing warm headlights & wet red Crown Comfort body!
    taxi_d_root, taxi_d_wheels = build_hk_taxi(
        col, mats, "bg_D", x=+15.2, y=5.58, yaw_deg=180.0,
        rear_plate_key="plate_y3", braking=False, spray_mode=None, forhire_side="left", fender_5seats=False
    )
    _animate_taxi(taxi_d_root, taxi_d_wheels, [
        (1,    72.0, 5.60, 180.0),
        (1153, 72.0, 5.60, 180.0),
        (1204, 22.0, 5.60, 180.0),
        (1220, +15.2, 5.58, 180.0),   # Arrives cleanly on left wet street of Shot 06 facing -X!
        (1260, +15.2, 5.58, 180.0),   # Shot 06 TACK-SHARP red HK taxi with glowing warm headlights (u=0.01..0.11 @ yaw=-122)!
        (1320, +15.2, 5.58, 180.0),
        (1460, -18.0, 5.62, 180.0),
        (1580, -44.0, 5.62, 180.0),
        (1800, -44.0, 5.62, 180.0),
    ])

    # Distant West Street Taxi (far eastbound lane at x=-18.0, collision-free from exiting Taxi A & Taxi B!)
    build_hk_taxi(
        col, mats, "left_3", x=-18.0, y=10.85, yaw_deg=0.0,
        rear_plate_key="plate_y3", braking=True, spray_mode=None, forhire_side="left"
    )

    # 1b. Iconic Hong Kong Red-Top 16-Seat Public Light Bus ('旺角 小巴', 'MT 4426') separated cleanly LEFT of 296C Bus in Shot 05!
    #     (u=28.4%..38.5% in f1150 vs 296C u=42.8%..49.9% -> ZERO silhouette overlap, 100% collision-free with exiting taxis!)
    build_hk_red_minibus(col, mats, x=+14.8, y=8.55, yaw_deg=0.0)

    # Layered middle-distance Shot 05 corridor traffic (x=+36.5..+61.5m, visible right of 296C with glowing taillights & warm headlights,
    # 100% clear of bg_D lane y=5.60 and exiting hero_B/corridor_C lane y=11.56!)
    build_staggered_traffic_vehicle(col, mats, "mid_c", 40.5, 8.52, -1.4, kind="sedan")
    build_staggered_traffic_vehicle(col, mats, "mid_d", 54.0, 8.40,  2.0, kind="van")
    build_staggered_traffic_vehicle(col, mats, "mid_e", 37.5, 7.45, -1.0, kind="sedan")   # glowing ruby taillights peeking right of 296C
    build_staggered_traffic_vehicle(col, mats, "mid_f", 48.5, 7.45, 179.0, kind="van")    # oncoming warm headlights down Shot 05 corridor
    build_staggered_traffic_vehicle(col, mats, "mid_g", 61.5, 7.40,  1.5, kind="sedan")   # deep corridor taillights eliminating emptiness!

    # 2. Iconic Hong Kong Double-Decker KMB Bus ('296C') cleanly separated RIGHT of Minibus down Shot 05 corridor!
    build_hk_double_decker_bus(col, mats, x=+27.5, y=7.90, yaw_deg=0.0)

    # 2b. THREE BUSTLING STEAMING HONG KONG STREET-FOOD HAWKER STALLS + OPEN FISH FOAM BOXES!
    # Hawker Stall #1 — Shots 01 & 04 Left Foreground: enlarged (scale=1.15) & closer (-4.15, 11.58)
    # with saturated dark-green & cream sagging striped awning, visible warm bare bulbs, golden food pots
    # & prominent labeled seafood crates (東星斑 / 龍蝦 / 鮮蝦 stacked cleanly beside patrons in Shot 04!)
    build_hk_hawker_stall(
        col, mats, "cafe_corner_1", x=-4.15, y=11.58, yaw_deg=0.0,
        menu_pos="left_front", menu_rot_z=0.0, width=1.98, canopy_lift=0.11,
        valance_drop=0.15, awning_slope=0.52, stall_scale=(1.15, 1.02, 1.15)
    )
    # Left seafood crate stack (Shot 01 & 04 left edge, matching Gold 01!)
    build_plastic_crate(col, mats, "cafe_l", -5.68, 11.65, 0.0, 4.0, "crate_green")
    build_hk_foam_box_stack(col, mats, "cafe_seafood_l", -5.68, 11.65, 4.0, ["foam_seafood", "foam_shrimp"], 0.291)
    # Right prominent 3-high labeled seafood crate stack ('東星斑 / 龍蝦 / 鮮蝦') right beside Stall #1 patrons (matches Gold 04!)
    build_hk_foam_box_stack(col, mats, "cafe_seafood_r", -2.12, 12.15, -3.0, ["foam_garoupa", "foam_lobster", "foam_shrimp"], 0.0)

    # Hawker Stall #2 — DUAL HERO (Immediate Right Foreground of Shot 05 AND Left Beside #408 in Shot 06!)
    # - Astra-verified menu mount at (+1.29, -0.05, 1.99), rot_z=+86 deg, scale=(0.84, 1.0, 0.76) -> >=25px right margin in Shot 05!
    # - Fuller, heavier rain-soaked sagging green-white striped awning (canopy_lift=0.15, valance_drop=0.24, awning_sag=0.135)
    #   preserving full visibility of vendor and two bare hanging 2700K Edison bulbs!
    build_hk_hawker_stall(
        col, mats, "near_right_2", x=+4.78, y=2.30, yaw_deg=180.0, width=2.65, canopy_lift=0.15,
        pole_wf_y_off=-0.10, valance_drop=0.24, awning_slope=0.56, awning_front_extra=0.24,
        awning_side_extra=0.14, awning_sag=0.135,
        custom_bulbs=[
            (+0.84, -0.34, 1.90),  # Prominent bare 2700K Edison bulb #1 strictly LEFT of menu board!
            (+0.24, -0.36, 1.92),  # Prominent bare 2700K Edison bulb #2 strictly LEFT of menu board!
            (-0.58, -0.26, 1.90),  # Inner warm stall bulb illuminating curry fishballs & siu mai!
        ],
        extra_menus=[
            ((+1.29, -0.05, 1.99), math.radians(+86.0), (+1.305, +0.40), (0.84, 1.0, 0.76)),
        ]
    )
    # Compact, weathered, wet-stained 7-crate cluster tucked cleanly beside Stall #2 (x = +2.2..+3.5,
    # leaving generous breathing space before #408 steps & handrail at x = +1.15 — ZERO awkward loose lid!):
    # 1) Stall #2 corner stacks (also anchor Shot 05 bottom-right foreground cleanly!)
    for tag, x, y, yaw, basket, labels, crook in (
        ("s2_fg",   3.14, 2.74,  +7, "crate_green", ["foam_seafood", "foam_shrimp"],  True),
        ("s2_side", 3.12, 2.12,  -8, "crate_red",   ["foam_lobster", "foam_garoupa"], False),
        ("s2e",     6.51, 2.62, +11, "crate_green", ["foam_garoupa", "foam_seafood"], True),
    ):
        build_plastic_crate(col, mats, tag, x, y, 0, yaw - 5, basket)
        build_hk_foam_box_stack(col, mats, tag, x, y, yaw, labels, 0.291, organic=True, crooked_top_lid=crook)

    # 2) HERO FRONT-ROW OPEN SILVER-FISH CRATE (closest to Shot 06 camera, 100% unobstructed!):
    #    Resting on ONE low weathered foam base crate at (x=+2.48, y=+2.40), rotated 32 deg toward Shot 06 camera
    #    (yaw=212 deg -> wide 0.60m opening faces camera!) & pitched forward 12.5 deg so ALL 18 gleaming
    #    metallic-silver whole fish nestled on sparkling crushed ice are unmistakably readable!
    build_hk_foam_box_stack(col, mats, "s6_fish_base", 2.48, 2.40, 206.0, ["foam_seafood"], 0.0, organic=True)
    build_hk_open_fish_box(col, mats, "s6_fish_open", 2.48, 2.40, 212.0, "foam_seafood", 0.286, tilt_deg=12.5)
    # 3) Single compact weathered foam crate tucked directly behind the open fish box (x=+2.46, y=+1.80)
    build_hk_foam_box_stack(col, mats, "s6_rear_low", 2.46, 1.80, 14.0, ["foam_shrimp"], 0.0, organic=True, crooked_top_lid=True)
    # Hawker Stall #3 — Roast Chestnuts Cart ('炒栗子', x=+8.6..+10.4, y=1.1..2.4, visible mid-right Shot 05!)
    build_hk_chestnut_stall(col, mats, "chestnut_3", x=+9.50, y=1.90, yaw_deg=180.0)

    # 2c. THREE PARKED HONG KONG DELIVERY SCOOTERS / MOPEDS!
    # Scooter #1 (Shot 05 Curb Hero): dark navy/black scooter, chrome mirrors, black crate, red reflector, 'VB 3167'
    build_hk_delivery_scooter(col, mats, "curb_1",  x=+8.20, y=3.85,  yaw_deg=+6.0,  cargo_kind="crate",        paint_key="scooter_navy", plate_key="plate_yscooter")
    # Scooter #2 (Shots 01 & 04 Alley Mouth): weathered yellow plastic delivery crate strapped to rear rack!
    build_hk_delivery_scooter(col, mats, "alley_2", x=+1.85, y=16.40, yaw_deg=+145.0, cargo_kind="yellow_crate", paint_key="scooter_red",  plate_key="plate_yscooter")
    # Scooter #3 (Far down right curb in Shot 05)
    build_hk_delivery_scooter(col, mats, "curb_3",  x=+26.8, y=3.95,  yaw_deg=+5.0,   cargo_kind="crate",        paint_key="scooter_navy", plate_key="plate_yscooter")

    # 3. Authentic Hong Kong Yellow-and-Black Tubular Metal Pedestrian Guardrails:
    #    - Foreground Shot 06 left-curb leading line at x=+2.70..+5.90, y=4.35 (2 authentic HK panels:
    #      visible along Shot 06 left foreground curb ndc_x=-0.91..-0.88, 100% clear of CAM_WALK min_d=2.58m,
    #      100% clear of Shot 01 hero_A, Shot 02 tactile strip, Shot 04, and Shot 05 Scooter VB 3167 at x=8.2!)
    #    - Near curb continues past Scooter VB 3167 at x=+12.5..+24.0 on y=4.35
    #    - Far curb x=+6.0..+35.0, y=12.95 gleaming wet yellow-and-black HK pedestrian guardrail!
    build_hk_guardrail_run(col, mats, "near_l_far", x_start=-24.0, x_end=-12.5, y=4.35, mat_key="guardrail_yb")
    build_hk_guardrail_run(col, mats, "near_r_fg",  x_start=+2.70, x_end=+5.90, y=4.35, mat_key="guardrail_yb")
    build_hk_guardrail_run(col, mats, "near_r_mid", x_start=+12.5, x_end=+24.0, y=4.35, mat_key="guardrail_yb")
    build_hk_guardrail_run(col, mats, "far_l_far",  x_start=-24.0, x_end=-12.0, y=12.95, mat_key="galv_steel")
    build_hk_guardrail_run(col, mats, "far_r_far",  x_start=+6.0,  x_end=+35.0, y=12.95, mat_key="guardrail_yb")

    # 4. Weathered Orange HK Street Litter Bins (RELOCATED completely away from Shot 01, 05 & 06 hero zones!)
    build_hk_orange_bin(col, mats, "near_l_far", x=-12.5, y=4.05, yaw_deg=14.0)
    build_hk_orange_bin(col, mats, "near_r_far", x=+24.5, y=3.85, yaw_deg=110.0)
    build_hk_orange_bin(col, mats, "far_r",      x=+26.0, y=13.4, yaw_deg=172.0)
    build_hk_orange_bin(col, mats, "far_l",      x=-12.5, y=13.4, yaw_deg=186.0)

    # 5. Tall Galvanized Grey HK Urban Curved-Arm Streetlamps (STREETLIGHT_R relocated to (22.5, 4.25), STREETLIGHT_L to (-8.5, 4.25)!)
    build_hk_streetlamp(col, mats, "near_l", -8.5,  4.25, h=6.6, arm_dir_y=1.0)
    build_hk_streetlamp(col, mats, "near_r", +22.5, 4.25, h=6.6, arm_dir_y=1.0)
    build_hk_streetlamp(col, mats, "far_l",  -10.5, 13.15, h=6.6, arm_dir_y=-1.0)
    build_hk_streetlamp(col, mats, "far_r",  +11.8, 13.15, h=6.6, arm_dir_y=-1.0)
    build_hk_streetlamp(col, mats, "corr_f_22", +22.5, 13.15, h=6.6, arm_dir_y=-1.0)
    for cx in (-24.0, +36.0):
        build_hk_streetlamp(col, mats, f"corr_n_{int(cx)}", cx, 4.25, h=6.6, arm_dir_y=1.0)
        build_hk_streetlamp(col, mats, f"corr_f_{int(cx)}", cx, 13.15, h=6.6, arm_dir_y=-1.0)

    # 6. Authentic HK Bilingual Street Name Plaques, Bus Stop Pole & Distant Traffic Signals
    # Relocated '海華道 HOI WAH RD' away from 燒味 roast duck window to left edge of Kam Wah Cafe (-8.6, 13.5)!
    build_hk_street_sign_pole(col, mats, "far_alley", x=-8.60, y=13.50, yaw_deg=0.0)
    build_hk_street_sign_pole(col, mats, "near_right", x=+16.2, y=3.95, yaw_deg=90.0)
    build_hk_bus_stop_pole(col, mats, "corr_296c", x=+16.5, y=13.25, yaw_deg=90.0)
    build_hk_traffic_signal(col, mats, "right", x=+32.0, y=12.8, arm_dir_y=-1.0)
    build_hk_traffic_signal(col, mats, "left", x=-28.0, y=12.8, arm_dir_y=-1.0)

    # 7. 44 Tangled Sagging Black Insulated Cable Bundles & Truss Guy-Wires (z=4.2..16.0m)
    build_overhead_cables(col, mats)

    # 8. Ground-Level HK Arcade Clutter & Shot 05 Right-Side Streetlife!
    build_hk_newsstand_rack(col, mats, x=+12.2, y=14.6, yaw_deg=0.0)
    build_alley_clutter_and_leaves(col, mats)
    build_right_side_streetlife(col, mats)

    # 9. Pure-bmesh Static Curve Conversion & Material-Grouped Static Mesh Batching:
    #    Collapses thousands of static railings, crates, stall struts, bus/scooter/sign parts & cables
    #    from ~5,771 objects down to < 500 objects while preserving 100% of UVs, ray-visibility flags,
    #    Generated-coord fluted lenses, local-Z weathered assets & named hero check objects!
    local_z_keep_mats = {
        f"{AREA}_hk_bin_orange",
        f"{AREA}_foam_box_base",
        f"{AREA}_bus_gold",
        f"{AREA}_bus_red",
        f"{AREA}_bus_cream",
    }

    def _static_exclude(o):
        nm = o.name
        if "_taxi_" in nm:
            return True
        if "_menu_0" in nm or "_ofb_s6_fish_open_" in nm or "_openfish_s6_fish_open_" in nm:
            return True
        if "_bulb_" in nm or "_waffles" in nm or "_tarp" in nm:
            return True
        if o.type == "MESH" and o.data:
            for ms in o.material_slots:
                m = ms.material
                if m is None:
                    continue
                if "_lens_" in m.name or m.name in local_z_keep_mats:
                    return True
        return False

    conv_c = _convert_static_curves_to_meshes(col, exclude_fn=_static_exclude)
    merged_n, batch_n, pruned_e = bkit.batch_static_meshes(col, f"{AREA}_batch", exclude_fn=_static_exclude)
    print(f"STREET_PROPS STATIC BATCHING: converted_curves={conv_c}, merged={merged_n}, batches={batch_n}, pruned_empties={pruned_e}", flush=True)

    # Clear Python cache references before purging zero-user orphan datablocks!
    _clear_prop_caches()
    bkit.clear_caches()
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
        for db in list(datablocks):
            if db.users == 0:
                datablocks.remove(db)

    bkit.publish(AREA, col)


if __name__ == "__main__":
    build()
