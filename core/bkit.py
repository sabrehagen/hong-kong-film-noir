"""Shared Blender 5.2 LTS helper kit for Night Apartment to Neon City POV.
Provides:
- Safe atomic publish_collection(area, col, world=None) with relative //../assets/... paths
- Poly Haven PBR material loader (load_ph_pbr) with wetness/puddle roughness modulation
- Poly Haven .blend model appender (append_ph_model)
- Realistic 3D glass neon tube & sign builders (bent glass tubes, dark electrodes, mounting brackets, metal boxes)
"""
import bpy, bmesh, os, glob, math
from mathutils import Vector, Euler, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PH = os.path.join(ROOT, "assets", "ph")

_IMG_CACHE = {}
_SIMPLE_MAT_CACHE = {}
_NEON_MAT_CACHE = {}
_PH_MAT_CACHE = {}


def clear_caches():
    _IMG_CACHE.clear()
    _SIMPLE_MAT_CACHE.clear()
    _NEON_MAT_CACHE.clear()
    _PH_MAT_CACHE.clear()


def _q(val, nd=4):
    if isinstance(val, (tuple, list)):
        return tuple(round(float(x), nd) for x in val)
    if val is None:
        return None
    return round(float(val), nd)


def make_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def _load_img(path, colorspace="sRGB"):
    """O(1) image loader keyed strictly by (abspath, colorspace) so linear & sRGB never collide."""
    abs_p = os.path.abspath(path)
    key = (abs_p, colorspace)
    im = _IMG_CACHE.get(key)
    if im is not None:
        try:
            _ = im.name
            if im.colorspace_settings.name == colorspace:
                return im
        except ReferenceError:
            _IMG_CACHE.pop(key, None)
    for existing in bpy.data.images:
        if existing.filepath and os.path.abspath(bpy.path.abspath(existing.filepath)) == abs_p:
            if existing.colorspace_settings.name == colorspace:
                _IMG_CACHE[key] = existing
                return existing
    im = bpy.data.images.load(abs_p, check_existing=False)
    im.colorspace_settings.name = colorspace
    _IMG_CACHE[key] = im
    return im


def load_ph_pbr(mat_name, tex_id, uv_scale=(1.0, 1.0), color_mult=(1.0, 1.0, 1.0),
                rough_mul=1.0, rough_add=0.0, bump_strength=0.45,
                wet=False, puddle_amount=0.0, puddle_scale=0.65, coat=0.0, reuse=True):
    """Build a physically-based Principled BSDF material from downloaded Poly Haven 2k maps (parameter-cached)."""
    cache_key = (
        str(tex_id), _q(uv_scale), _q(color_mult), _q(rough_mul), _q(rough_add),
        _q(bump_strength), bool(wet), _q(puddle_amount), _q(puddle_scale), _q(coat),
    )
    if reuse:
        cached = _PH_MAT_CACHE.get(cache_key)
        if cached is not None:
            try:
                _ = cached.name
                return cached
            except ReferenceError:
                _PH_MAT_CACHE.pop(cache_key, None)
    mat = bpy.data.materials.new(mat_name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    d = os.path.join(ASSETS_PH, tex_id)

    def find_map(keys):
        if not os.path.isdir(d):
            return None
        files = sorted(os.listdir(d))
        for k in keys:
            for f in files:
                fl = f.lower()
                if k in fl and (fl.endswith(".jpg") or fl.endswith(".png")):
                    return os.path.join(d, f)
        return None

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    diff_p = find_map(["diffuse", "diff", "col"])
    rough_p = find_map(["rough"])
    nor_p = find_map(["nor_gl", "nor"])
    ao_p = find_map(["ao"])

    if diff_p:
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = _load_img(diff_p, "sRGB")
        nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
        col_out = ti.outputs["Color"]
        if ao_p:
            tao = nt.nodes.new("ShaderNodeTexImage")
            tao.image = _load_img(ao_p, "Non-Color")
            nt.links.new(mp.outputs["Vector"], tao.inputs["Vector"])
            mix_ao = nt.nodes.new("ShaderNodeMix")
            mix_ao.data_type = "RGBA"
            mix_ao.blend_type = "MULTIPLY"
            mix_ao.inputs["Factor"].default_value = 0.55
            nt.links.new(col_out, mix_ao.inputs[6])
            nt.links.new(tao.outputs["Color"], mix_ao.inputs[7])
            col_out = mix_ao.outputs[2]
        if color_mult != (1.0, 1.0, 1.0) or wet:
            mul = tuple(c * (0.52 if wet else 1.0) for c in color_mult)
            mix_c = nt.nodes.new("ShaderNodeMix")
            mix_c.data_type = "RGBA"
            mix_c.blend_type = "MULTIPLY"
            mix_c.inputs["Factor"].default_value = 1.0
            mix_c.inputs[7].default_value = (*mul, 1.0)
            nt.links.new(col_out, mix_c.inputs[6])
            col_out = mix_c.outputs[2]
        nt.links.new(col_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*[c * 0.25 for c in color_mult], 1.0)

    # Roughness + optional wet puddle variation using world-space noise
    if rough_p:
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = _load_img(rough_p, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMath")
        mr.operation = "MULTIPLY_ADD"
        mr.inputs[1].default_value = rough_mul * (0.48 if wet else 1.0)
        mr.inputs[2].default_value = rough_add
        mr.use_clamp = True
        nt.links.new(tr.outputs["Color"], mr.inputs[0])
        r_out = mr.outputs["Value"]
    else:
        val = nt.nodes.new("ShaderNodeValue")
        val.outputs[0].default_value = 0.35 if wet else 0.65
        r_out = val.outputs[0]

    if puddle_amount > 0.0:
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = puddle_scale
        ns.inputs["Detail"].default_value = 6.0
        ns.inputs["Roughness"].default_value = 0.58
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        rmp = nt.nodes.new("ShaderNodeMapRange")
        rmp.inputs["From Min"].default_value = 0.50 - 0.14 * puddle_amount
        rmp.inputs["From Max"].default_value = 0.56 + 0.06 * (1.0 - puddle_amount)
        rmp.inputs["To Min"].default_value = 0.03
        rmp.inputs["To Max"].default_value = 1.0
        rmp.clamp = True
        nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])
        mul_p = nt.nodes.new("ShaderNodeMath")
        mul_p.operation = "MULTIPLY"
        mul_p.use_clamp = True
        nt.links.new(r_out, mul_p.inputs[0])
        nt.links.new(rmp.outputs["Result"], mul_p.inputs[1])
        r_out = mul_p.outputs["Value"]
        # Water coat sheen
        if "Coat Weight" in bsdf.inputs:
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(rmp.outputs["Result"], inv.inputs[1])
            nt.links.new(inv.outputs["Value"], bsdf.inputs["Coat Weight"])
            bsdf.inputs["Coat Roughness"].default_value = 0.03

    nt.links.new(r_out, bsdf.inputs["Roughness"])

    if coat > 0.0 and "Coat Weight" in bsdf.inputs and puddle_amount <= 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    if nor_p:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = _load_img(nor_p, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = bump_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if reuse:
        _PH_MAT_CACHE[cache_key] = mat
    return mat


def make_simple_pbr(name, color, rough=0.5, metallic=0.0, coat=0.0, emit=None, emit_strength=0.0,
                    alpha=1.0, ior=1.45, transmission=0.0, reuse=True):
    """Parameter-cached Principled BSDF material helper to eliminate duplicate material bloat."""
    key = (
        _q(color), _q(rough), _q(metallic), _q(coat),
        _q(emit) if (emit and emit_strength > 0) else None,
        _q(emit_strength) if (emit and emit_strength > 0) else 0.0,
        _q(alpha), _q(ior), _q(transmission),
    )
    if reuse:
        cached = _SIMPLE_MAT_CACHE.get(key)
        if cached is not None:
            try:
                _ = cached.name
                return cached
            except ReferenceError:
                _SIMPLE_MAT_CACHE.pop(key, None)
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if emit and emit_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    if reuse:
        _SIMPLE_MAT_CACHE[key] = mat
    return mat


def append_ph_model(model_id, prefix, col, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    """Appends all mesh objects from a downloaded Poly Haven .blend file, parented to a clean Empty."""
    d = os.path.join(ASSETS_PH, model_id)
    blends = sorted(glob.glob(os.path.join(d, "*.blend")))
    if not blends:
        raise FileNotFoundError(f"No .blend found in {d}")
    bp = blends[0]
    with bpy.data.libraries.load(bp, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    root = bpy.data.objects.new(f"{prefix}_{model_id}_root", None)
    root.location = location
    root.rotation_euler = rotation
    root.scale = scale
    col.objects.link(root)
    objs = []
    for o in dst.objects:
        if o is None or o.type not in ("MESH", "EMPTY"):
            continue
        o.name = f"{prefix}_{model_id}_{o.name}"
        if o.data:
            o.data.name = f"{prefix}_{o.data.name}"
        col.objects.link(o)
        if o.parent is None:
            o.parent = root
        objs.append(o)
    return root, objs


def add_box(name, col, x0, x1, y0, y1, z0, z1, mat=None, bevel=0.0):
    """Pure bmesh box builder with box-projected UVs (zero bpy.ops overhead)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bw = min(bevel, 0.45 * min(sx, sy, sz))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, segments=2, affect="EDGES", clamp_overlap=True)
    uv_lay = bm.loops.layers.uv.new("UVMap")
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        n = f.normal
        nx, ny, nz = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_lay].uv = (co.x, co.y)
            elif nx >= ny:
                lp[uv_lay].uv = (co.y, co.z)
            else:
                lp[uv_lay].uv = (co.x, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = (cx, cy, cz)
    if mat:
        me.materials.append(mat)
    col.objects.link(o)
    return o


def add_cylinder(name, col, loc, radius, depth, mat=None, rot=(0, 0, 0), verts=16):
    """Pure bmesh cylinder builder (zero bpy.ops overhead)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=int(verts),
        radius1=float(radius), radius2=float(radius), depth=float(depth),
    )
    uv_lay = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        nz = abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz > 0.7:
                lp[uv_lay].uv = (co.x, co.y)
            else:
                lp[uv_lay].uv = (math.atan2(co.y, co.x) * radius, co.z)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    if mat:
        me.materials.append(mat)
    col.objects.link(o)
    return o


def _mat_uses_local_coords(mat):
    """Return True if a material depends on Object or Generated coordinates that would shift if baked to world space."""
    if mat is None or not mat.use_nodes or not mat.node_tree:
        return False
    for n in mat.node_tree.nodes:
        if n.type == "TEX_COORD":
            for sock_name in ("Object", "Generated"):
                sock = n.outputs.get(sock_name)
                if sock is not None and sock.is_linked:
                    return True
    return False


def _mesh_has_unsupported_batch_attrs(me):
    """Return True if mesh has custom normals, point-domain colors, edge creases, or generic
    named attributes that should not be silently dropped during world-space batching."""
    if getattr(me, "has_custom_normals", False):
        return True
    std_builtin = {"position", "sharp_face", "sharp_edge", "material_index", "UVMap", ".edge_verts", ".corner_vert", ".corner_edge"}
    for attr in me.attributes:
        if attr.name in std_builtin or attr.name.startswith("."):
            continue
        if attr.domain == "CORNER" and attr.data_type in ("FLOAT2", "BYTE_COLOR", "FLOAT_COLOR"):
            continue  # UVs & corner color attributes are explicitly preserved
        return True
    return False


def batch_static_meshes(col, batch_prefix, exclude_fn=None, max_objs_per_batch=300, cell_size=15.0):
    """Pure-bmesh spatially-bucketed static mesh batcher: merges non-animated, un-constrained,
    render-visible, single-material meshes sharing identical (material, ray-visibility flags,
    spatial grid cell) into compact world-space meshes while preserving ALL UV layers, corner
    color attributes, sharp-edge flags, and face smooth shading. Automatically excludes objects
    with modifiers, shape keys, constraints, NLA tracks, hide_render, Object/Generated-coordinate
    shaders, custom split normals, point-domain colors, edge creases, or unsupported generic attributes.
    """
    bpy.context.view_layer.update()
    anim_roots = set()
    for o in col.all_objects:
        if o.animation_data and (o.animation_data.action or o.animation_data.drivers or o.animation_data.nla_tracks):
            anim_roots.add(o)
        if o.constraints:
            anim_roots.add(o)

    def has_anim_ancestor(obj):
        cur = obj
        while cur is not None:
            if cur in anim_roots:
                return True
            cur = cur.parent
        return False

    local_coord_cache = {}
    groups = {}
    for o in list(col.all_objects):
        if o.type != "MESH" or o.data is None or o.modifiers or o.hide_render:
            continue
        if o.data.shape_keys is not None or o.constraints:
            continue
        if _mesh_has_unsupported_batch_attrs(o.data):
            continue
        if has_anim_ancestor(o):
            continue
        if exclude_fn and exclude_fn(o):
            continue
        mats = [ms.material for ms in o.material_slots]
        if len(mats) != 1 or mats[0] is None:
            continue
        mat = mats[0]
        uses_local = local_coord_cache.get(mat.name)
        if uses_local is None:
            uses_local = _mat_uses_local_coords(mat)
            local_coord_cache[mat.name] = uses_local
        if uses_local:
            continue
        vis = (
            bool(o.visible_camera), bool(o.visible_diffuse),
            bool(o.visible_glossy), bool(o.visible_transmission),
            bool(o.visible_shadow),
        )
        # Spatial grid bucketing (cell_size meters) for tight BVH AABBs across street blocks
        loc = o.matrix_world.translation
        cell = (int(math.floor(loc.x / cell_size)), int(math.floor(loc.y / cell_size))) if cell_size > 0 else (0, 0)
        key = (mat.name, vis, cell)
        groups.setdefault(key, []).append(o)

    merged_count = 0
    created = 0
    for (mat_name, vis, cell), objs in groups.items():
        if len(objs) < 2:
            continue
        mat = bpy.data.materials.get(mat_name)
        for chunk_i in range(0, len(objs), max_objs_per_batch):
            chunk = objs[chunk_i:chunk_i + max_objs_per_batch]
            bm_out = bmesh.new()
            # Discover union of UV layers and loop color layers across chunk
            uv_names = []
            col_byte_names = []
            col_float_names = []
            for o in chunk:
                for uvl in o.data.uv_layers:
                    if uvl.name not in uv_names:
                        uv_names.append(uvl.name)
                for ca in o.data.color_attributes:
                    if ca.domain == "CORNER":
                        if ca.data_type == "BYTE_COLOR" and ca.name not in col_byte_names:
                            col_byte_names.append(ca.name)
                        elif ca.data_type == "FLOAT_COLOR" and ca.name not in col_float_names:
                            col_float_names.append(ca.name)
            if not uv_names:
                uv_names = ["UVMap"]
            uv_dsts = {nm: bm_out.loops.layers.uv.new(nm) for nm in uv_names}
            cb_dsts = {nm: bm_out.loops.layers.color.new(nm) for nm in col_byte_names}
            cf_dsts = {nm: bm_out.loops.layers.float_color.new(nm) for nm in col_float_names}

            for o in chunk:
                me = o.data
                bm_src = bmesh.new()
                bm_src.from_mesh(me)
                mw = o.matrix_world.copy()
                bmesh.ops.transform(bm_src, matrix=mw, verts=bm_src.verts)
                if mw.determinant() < 0:
                    bmesh.ops.reverse_faces(bm_src, faces=bm_src.faces)
                src_uvs = {l.name: l for l in bm_src.loops.layers.uv}
                src_cb = {l.name: l for l in bm_src.loops.layers.color}
                src_cf = {l.name: l for l in bm_src.loops.layers.float_color}
                vmap = {}
                for v in bm_src.verts:
                    vmap[v.index] = bm_out.verts.new(v.co)
                bm_out.verts.ensure_lookup_table()
                edge_sharp_map = {}
                for e in bm_src.edges:
                    if not e.smooth:
                        a, b = e.verts[0].index, e.verts[1].index
                        edge_sharp_map[(min(a, b), max(a, b))] = True
                dup_faces_skipped = 0
                for f in bm_src.faces:
                    verts = [vmap[v.index] for v in f.verts]
                    if bm_out.faces.get(verts) is not None:
                        dup_faces_skipped += 1
                        continue
                    nf = bm_out.faces.new(verts)
                    nf.smooth = f.smooth
                    for nm, dst_l in uv_dsts.items():
                        src_l = src_uvs.get(nm)
                        if src_l is not None:
                            for lp_s, lp_d in zip(f.loops, nf.loops):
                                lp_d[dst_l].uv = lp_s[src_l].uv
                    for nm, dst_l in cb_dsts.items():
                        src_l = src_cb.get(nm)
                        if src_l is not None:
                            for lp_s, lp_d in zip(f.loops, nf.loops):
                                lp_d[dst_l] = lp_s[src_l]
                    for nm, dst_l in cf_dsts.items():
                        src_l = src_cf.get(nm)
                        if src_l is not None:
                            for lp_s, lp_d in zip(f.loops, nf.loops):
                                lp_d[dst_l] = lp_s[src_l]
                if dup_faces_skipped:
                    print(f"  [batch_static_meshes] skipped {dup_faces_skipped} duplicate face(s) in {o.name}", flush=True)
                if edge_sharp_map:
                    # Preserve sharp flags on newly added edges
                    for (ia, ib) in edge_sharp_map:
                        va, vb = vmap[ia], vmap[ib]
                        ne = bm_out.edges.get((va, vb))
                        if ne is not None:
                            ne.smooth = False
                bm_src.free()
            safe_m = "".join(c if c.isalnum() or c == "_" else "_" for c in mat_name)[:32]
            cx_s = f"x{cell[0]}_y{cell[1]}".replace("-", "m")
            bname = f"{batch_prefix}_{safe_m}_{cx_s}_{chunk_i // max_objs_per_batch}"
            me_out = bpy.data.meshes.new(bname + "_me")
            bm_out.to_mesh(me_out)
            bm_out.free()
            if mat is not None:
                me_out.materials.append(mat)
            bo = bpy.data.objects.new(bname, me_out)
            bo.visible_camera, bo.visible_diffuse, bo.visible_glossy, bo.visible_transmission, bo.visible_shadow = vis
            col.objects.link(bo)
            created += 1
            for o in chunk:
                old_me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if old_me and old_me.users == 0:
                    bpy.data.meshes.remove(old_me)
                merged_count += 1

    # Prune now-empty un-animated Empty containers that have no children
    pruned_empties = 0
    for _ in range(4):
        removed_pass = 0
        for o in list(col.all_objects):
            if o.type == "EMPTY" and not o.children and not has_anim_ancestor(o):
                if exclude_fn and exclude_fn(o):
                    continue
                bpy.data.objects.remove(o, do_unlink=True)
                removed_pass += 1
        pruned_empties += removed_pass
        if removed_pass == 0:
            break
    return merged_count, created, pruned_empties


def add_neon_tube_path(name, col, points, radius=0.014, mat=None, cyclic=False):
    """Creates a smooth 3D glass neon tube curve along 3D points."""
    cu = bpy.data.curves.new(name + "_cu", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.resolution_u = 6
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu)
    if mat:
        o.data.materials.append(mat)
    col.objects.link(o)
    return o


def make_neon_mat(name, color, strength=34.0, reuse=True):
    """Photorealistic glass neon tube material with slight viewing-angle core brightness (parameter-cached)."""
    key = (_q(color), _q(strength))
    if reuse:
        cached = _NEON_MAT_CACHE.get(key)
        if cached is not None:
            try:
                _ = cached.name
                return cached
            except ReferenceError:
                _NEON_MAT_CACHE.pop(key, None)
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.8
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    # Center of tube is slightly hotter/whiter, grazing edge is rich saturated neon color
    core = tuple(min(1.0, c * 0.65 + 0.35) for c in color)
    mix.inputs[6].default_value = (*core, 1.0)
    mix.inputs[7].default_value = (*color, 1.0)
    nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength
    if reuse:
        _NEON_MAT_CACHE[key] = mat
    return mat


def publish(area, col, world=None):
    """Remap all texture paths relative to publish/ and save atomically to publish/<AREA>.blend."""
    pub_dir = os.path.join(ROOT, "publish")
    os.makedirs(pub_dir, exist_ok=True)
    dst = os.path.join(pub_dir, f"{area}.blend")
    tmp = os.path.join(pub_dir, f".{area}.{os.getpid()}.tmp.blend")
    # Ensure scene only has our collection (and world if LIGHT)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "LIGHT" and o.data.type == "SUN" and area != "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    if world:
        sc.world = world
    # Remap external images relative to publish/
    for im in bpy.data.images:
        if im.source in ("FILE", "SEQUENCE", "MOVIE") and im.filepath and not im.packed_file:
            abs_p = os.path.abspath(bpy.path.abspath(im.filepath))
            if os.path.isfile(abs_p):
                rel = os.path.relpath(abs_p, pub_dir).replace(os.sep, "/")
                im.filepath = "//" + rel
    bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True)
    os.replace(tmp, dst)
    print(f"PUBLISHED {dst} ({os.path.getsize(dst)/1e6:.2f} MB Zstd, {len(col.all_objects)} objects)", flush=True)
