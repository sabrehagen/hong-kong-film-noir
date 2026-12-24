"""Build NEON_SHOPS -> publish/NEON_SHOPS.blend (collection NEON_SHOPS).

Hill-Climb Round 2 — Authentic Downtown Hong Kong (Kowloon / Mong Kok after rain):
  - A1. Physically Occupied, Deep 3D Shop Interiors (ZERO flat emissive product wallpaper!):
      * Left Bay A: 金華茶餐廳 / KAM WAH CAFE (depth 4.5m + warm 2900K rear kitchen pass-through,
        0.35m recessed glazing & 40mm aluminum mullions, 5 round stainless-edge Formica tables,
        12 mismatched chrome/red-vinyl stools, 3 dark-clothed seated diner silhouettes, stainless
        pass-through counter with urns/bowls/condiments, tiled dado + 3D framed menu plaques,
        hanging 1.2m boxed 4500K fluorescent ceiling battens).
      * Left Bay B: 燒味 / ROAST MEAT (depth 3.5m, 4 organically sculpted asymmetric hanging
        lacquered roast ducks + 3 char siu pork strips on steel S-hooks, stainless chopping
        counter, tamarind chopping block & drip tray, 1 dark-aproned attendant silhouette,
        2 warm 2800K downward display spots).
      * Right Bay: 永安藥房 / WING ON DISPENSARY (depth 5.0m, 4 physical depth layers:
        recessed 0.35m glazing + corner posters, front glass showcase counter + standing rack,
        6-tier dark-lipped 3D shelving units stocked with 450+ instanced 3D medicine cartons &
        120+ amber/green apothecary bottles with real shadow gaps, rear dispensing counter +
        pharmacist silhouette, strictly lit by physical 1.2m 5600K overhead fluorescent battens).
      * Corridor Diversity: ONLY ONE striped convenience store (x=+11.5..+16.3, real 3D shelves
        + outdoor magazine rack); ALL other corridor bays replaced with weathered rolled-down &
        half-closed corrugated shutters, dark tiled Tong Lau residential lobby entrances with
        warm stair lights, dim watch/electronics repair shop, warm noodle/congee stalls, kiosk.
  - A2. True 3D Outlined Glass Neon Tubing & Weathered Banded Lightboxes:
      * Hollow double-outline glass neon lettering on weathered dark rusted steel backing plates
      * Real 3D physical glass neon border tubes (radius 0.010-0.012m, 45mm standoff) with dark
        ceramic standoff pins and deliberate unlit/broken glass corner segments
      * Dialed-down weathered acrylic lightboxes (emit ~35% lower, dirty acrylic roughness
        0.36-0.44, strong internal horizontal tube banding & heavy dark frame-lip vignette).
  - A3. Rich 3-Zone Illuminated Central Alley (y=15.2..58.0):
      * Zone 1 (15..22.5m): stacked plastic crates, pipes, posters, warm side-doorway lantern
      * Zone 2 (22.5..36m): bright 5200K open back-kitchen doorway on left wall + warm 2600K
        noodle stall doorway on right wall spilling real light across the wet alley floor
      * Zone 3 (36..58m): glowing warm cross-street intersection & receding alley signs!
  - ALL helper AREA/POINT/SPOT lights have visible_camera=False, visible_glossy=False,
    visible_transmission=False so ZERO fake orbs ever appear in wet asphalt reflections.
"""
import json
import bpy
import bmesh
import math
import os
import sys
import random
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import bkit

PREFIX = "NEON_SHOPS"
TEX_HK = os.path.join(ROOT, "assets", "tex", "hk_signs")
RNG = random.Random(2004)


def nm(s):
    return f"{PREFIX}_{s}"


def _img(path, colorspace="sRGB"):
    return bkit._load_img(path, colorspace=colorspace)


# ---------------------------------------------------------------------------
# FAST BMESH GEOMETRY HELPERS
# ---------------------------------------------------------------------------
def fast_box(name, col, x0, x1, y0, y1, z0, z1, mat=None, uv_scale=1.0):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            co = lp.vert.co
            if nz >= nx and nz >= ny:
                lp[uv_layer].uv = ((co.x + cx) * uv_scale, (co.y + cy) * uv_scale)
            elif nx >= ny:
                lp[uv_layer].uv = ((co.y + cy) * uv_scale, (co.z + cz) * uv_scale)
            else:
                lp[uv_layer].uv = ((co.x + cx) * uv_scale, (co.z + cz) * uv_scale)
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = (cx, cy, cz)
    col.objects.link(o)
    return o


def add_beam(name, col, p0, p1, radius=0.032, mat=None, sides=6):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=sides,
        radius1=radius, radius2=radius, depth=length,
    )
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = (v0 + v1) * 0.5
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dv.normalized())
    col.objects.link(o)
    return o


def add_batched_beams(name, col, segments, mat, sides=6):
    bm = bmesh.new()
    z_up = Vector((0, 0, 1))
    for p0, p1, rad in segments:
        v0, v1 = Vector(p0), Vector(p1)
        dv = v1 - v0
        length = dv.length
        if length < 1e-4:
            continue
        q = z_up.rotation_difference(dv.normalized())
        mat_xform = Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=sides,
            radius1=rad, radius2=rad, depth=length, matrix=mat_xform,
        )
    if len(bm.verts) == 0:
        bm.free()
        return None
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def add_quad_uv(name, col, verts_ccw, mat, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts_ccw]
    f = bm.faces.new(vs)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, uvs):
        lp[uv_layer].uv = uv
    me = bpy.data.meshes.new(name + "_m")
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def add_helper_light(name, col, kind, loc, color, energy, size=1.0, size_y=None, rot=(0, 0, 0), spot_deg=65.0):
    """Adds an invisible physical interior/spill light (NEVER visible in camera or wet reflections!)."""
    ld = bpy.data.lights.new(name + "_l", kind)
    ld.color = color
    ld.energy = energy
    if kind == "AREA":
        ld.shape = "RECTANGLE" if size_y else "SQUARE"
        ld.size = size
        if size_y:
            ld.size_y = size_y
    elif kind == "POINT":
        ld.shadow_soft_size = size
    elif kind == "SPOT":
        ld.shadow_soft_size = size
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = 0.45
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    o.rotation_euler = rot
    o.visible_camera = False
    o.visible_glossy = False
    o.visible_transmission = False
    col.objects.link(o)
    return o


def add_ceiling_batten_fixture(name, col, p0, p1, mat_housing, mat_tube):
    """Builds a real 3D boxed fluorescent ceiling batten fixture (metal housing + glowing tube)."""
    v0, v1 = Vector(p0), Vector(p1)
    mid = (v0 + v1) * 0.5
    dv = v1 - v0
    length = dv.length
    if length < 0.05:
        return
    # Slim metal ballast box slightly above tube
    ang = math.atan2(dv.y, dv.x)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((length, 0.085, 0.048, 1.0)))
    me = bpy.data.meshes.new(name + "_box_m")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_housing)
    ob = bpy.data.objects.new(name + "_box", me)
    ob.location = (mid.x, mid.y, mid.z + 0.032)
    ob.rotation_euler = (0.0, 0.0, ang)
    col.objects.link(ob)
    # Glowing fluorescent tube suspended just below housing
    inset = dv.normalized() * 0.04
    add_beam(name + "_tube", col, v0 + inset, v1 - inset, radius=0.017, mat=mat_tube, sides=8)


# ---------------------------------------------------------------------------
# MATERIALS LIBRARY (AUTHENTIC HK PALETTE — ZERO EMISSIVE MERCH WALLPAPERS!)
# ---------------------------------------------------------------------------
def make_tonglau_tile_mat(name, prefix, repeat_m=1.76):
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / repeat_m
    mp.inputs["Scale"].default_value = (sc, sc, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _img(os.path.join(TEX_HK, f"{prefix}_diff.png"), "sRGB")
    nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])

    # World-space macro concrete weathering + vertical soot/rainwater grime streaks (kills modular facade look!)
    geom_t = nt.nodes.new("ShaderNodeNewGeometry")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.24
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom_t.outputs["Position"], ns.inputs["Vector"])

    mp_st = nt.nodes.new("ShaderNodeMapping")
    mp_st.inputs["Scale"].default_value = (1.65, 1.65, 0.16)
    nt.links.new(geom_t.outputs["Position"], mp_st.inputs["Vector"])
    ns_st = nt.nodes.new("ShaderNodeTexNoise")
    ns_st.inputs["Scale"].default_value = 1.85
    ns_st.inputs["Detail"].default_value = 7.0
    ns_st.inputs["Roughness"].default_value = 0.72
    nt.links.new(mp_st.outputs["Vector"], ns_st.inputs["Vector"])

    rmp = nt.nodes.new("ShaderNodeMapRange")
    rmp.inputs["From Min"].default_value = 0.20
    rmp.inputs["From Max"].default_value = 0.80
    rmp.inputs["To Min"].default_value = 0.30
    rmp.inputs["To Max"].default_value = 0.92
    rmp.clamp = True
    nt.links.new(ns.outputs["Fac"], rmp.inputs["Value"])

    rmp_st = nt.nodes.new("ShaderNodeMapRange")
    rmp_st.inputs["From Min"].default_value = 0.32
    rmp_st.inputs["From Max"].default_value = 0.74
    rmp_st.inputs["To Min"].default_value = 1.00
    rmp_st.inputs["To Max"].default_value = 0.32
    rmp_st.clamp = True
    nt.links.new(ns_st.outputs["Fac"], rmp_st.inputs["Value"])

    grime_mul = nt.nodes.new("ShaderNodeMath"); grime_mul.operation = "MULTIPLY"
    nt.links.new(rmp.outputs["Result"], grime_mul.inputs[0])
    nt.links.new(rmp_st.outputs["Result"], grime_mul.inputs[1])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.88
    nt.links.new(td.outputs["Color"], mix.inputs[6])
    nt.links.new(grime_mul.outputs["Value"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = _img(os.path.join(TEX_HK, f"{prefix}_rough.png"), "Non-Color")
    nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.24
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = _img(os.path.join(TEX_HK, f"{prefix}_bump.png"), "Non-Color")
    nt.links.new(mp.outputs["Vector"], tb.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.52
    bmp.inputs["Distance"].default_value = 0.010
    nt.links.new(tb.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_sign_face_mat(tex_key, emit_strength=6.0, is_lightbox=False, direct_emit=False):
    """Physically grounded HK sign material:
      - Heavily weathered aged sepia acrylic lightboxes: realistic wet clearcoat & lower emission (1.25..1.55)!
      - Dark-backed glass neon (sign_seafood_hero): strictly dark corroded ribbed/lattice steel
        (emit=0.0 on backing, Base Color ~(0.015,0.018,0.016), Metallic=0.55, Roughness=0.32, Coat=0.75)
        so ONLY actual glass neon tubes emit and cast authentic bounce onto the dark metal!
    """
    is_seafood = tex_key in ("sign_seafood_hero", "sign_dragon_hero")
    is_wet_neon = is_seafood or tex_key.startswith("hk_pawn_gourd")
    if direct_emit:
        emit_use = emit_strength
        rough = 0.40 if is_lightbox else (0.28 if is_seafood else (0.28 if is_wet_neon else 0.44))
        coat = 0.36 if is_lightbox else (0.85 if is_seafood else (0.80 if is_wet_neon else 0.38))
    elif is_lightbox:
        emit_use = emit_strength * 0.88
        rough = 0.40
        coat = 0.36
    else:
        emit_use = emit_strength * 1.10
        rough = 0.28 if is_seafood else (0.28 if is_wet_neon else 0.46)
        coat = 0.85 if is_seafood else (0.80 if is_wet_neon else 0.35)

    # Keep ALL projecting backlit acrylic lightboxes in authentic dirty aged 0.65-1.22 range + wet glossy clearcoat!
    if is_lightbox and tex_key != "sign_watches_clock":
        emit_use = min(1.22, max(0.65, emit_use * 1.28))
        rough, coat = 0.38, 0.62
    elif is_lightbox:
        coat = 0.65
    # Quantize emit_use to 0.05 steps for clean material deduplication across repeated signs
    emit_q = int(round(emit_use * 20)) * 5
    mname = nm(f"sign_{tex_key}_{'lb' if is_lightbox else 'ne'}_{emit_q}")
    existing = bpy.data.materials.get(mname)
    if existing:
        return existing
    mat = bpy.data.materials.new(mname)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if is_seafood:
        bsdf.inputs["Metallic"].default_value = 0.62
    elif is_wet_neon:
        bsdf.inputs["Metallic"].default_value = 0.48
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.10 if is_seafood else (0.12 if is_wet_neon else (0.14 if is_lightbox else 0.18))

    tc = nt.nodes.new("ShaderNodeTexCoord")
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _img(os.path.join(TEX_HK, f"{tex_key}_diff.png"), "sRGB")
    td.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], td.inputs["Vector"])
    if is_seafood:
        # Dark corroded ribbed metallic backing with wet specular roughness variation (0.22..0.46) & crisp wet catchlights!
        # FREEZE: NEVER touches emission/text/border geometry — strictly metal backing hardware shader!
        mx_sf = nt.nodes.new("ShaderNodeMix")
        mx_sf.data_type = "RGBA"
        mx_sf.inputs["Factor"].default_value = 0.46
        mx_sf.inputs[7].default_value = (0.018, 0.020, 0.018, 1.0)
        nt.links.new(td.outputs["Color"], mx_sf.inputs[6])
        nt.links.new(mx_sf.outputs[2], bsdf.inputs["Base Color"])
        # Corroded metallic roughness variation so wet steel ribs glint realistically behind the neon tubes
        rmp_sfr = nt.nodes.new("ShaderNodeMapRange")
        rmp_sfr.inputs["From Min"].default_value = 0.02
        rmp_sfr.inputs["From Max"].default_value = 0.16
        rmp_sfr.inputs["To Min"].default_value = 0.46
        rmp_sfr.inputs["To Max"].default_value = 0.22
        rmp_sfr.clamp = True
        nt.links.new(td.outputs["Color"], rmp_sfr.inputs["Value"])
        nt.links.new(rmp_sfr.outputs["Result"], bsdf.inputs["Roughness"])
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.88
            bsdf.inputs["Coat Roughness"].default_value = 0.08
        bmp_sf = nt.nodes.new("ShaderNodeBump")
        bmp_sf.inputs["Strength"].default_value = 0.62
        bmp_sf.inputs["Distance"].default_value = 0.012
        nt.links.new(td.outputs["Color"], bmp_sf.inputs["Height"])
        nt.links.new(bmp_sf.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
        if is_lightbox:
            # Round 8 wet glossy acrylic clearcoat (Coat Weight=0.65, Coat Roughness=0.12..0.18) + subtle rain-streak relief!
            mp_lb = nt.nodes.new("ShaderNodeMapping")
            mp_lb.inputs["Scale"].default_value = (9.5, 1.6, 1.0)
            nt.links.new(tc.outputs["UV"], mp_lb.inputs["Vector"])
            ns_lb = nt.nodes.new("ShaderNodeTexNoise")
            ns_lb.inputs["Scale"].default_value = 3.2
            ns_lb.inputs["Detail"].default_value = 5.0
            nt.links.new(mp_lb.outputs["Vector"], ns_lb.inputs["Vector"])
            if "Coat Roughness" in bsdf.inputs:
                rmp_cr = nt.nodes.new("ShaderNodeMapRange")
                rmp_cr.inputs["From Min"].default_value = 0.28
                rmp_cr.inputs["From Max"].default_value = 0.72
                rmp_cr.inputs["To Min"].default_value = 0.12
                rmp_cr.inputs["To Max"].default_value = 0.18
                rmp_cr.clamp = True
                nt.links.new(ns_lb.outputs["Fac"], rmp_cr.inputs["Value"])
                nt.links.new(rmp_cr.outputs["Result"], bsdf.inputs["Coat Roughness"])
            bmp_lb = nt.nodes.new("ShaderNodeBump")
            bmp_lb.inputs["Strength"].default_value = 0.10
            bmp_lb.inputs["Distance"].default_value = 0.002
            nt.links.new(ns_lb.outputs["Fac"], bmp_lb.inputs["Height"])
            nt.links.new(bmp_lb.outputs["Normal"], bsdf.inputs["Normal"])

    te = nt.nodes.new("ShaderNodeTexImage")
    te.image = _img(os.path.join(TEX_HK, f"{tex_key}_emit.png"), "sRGB")
    te.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], te.inputs["Vector"])
    nt.links.new(te.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emit_use
    return mat


def make_tex_mat(name, filename, rough=0.48, metallic=0.0, coat=0.15):
    """Non-emissive physical textured PBR material (ZERO glowing wallpapers!)."""
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.20
    td = nt.nodes.new("ShaderNodeTexImage")
    td.image = _img(os.path.join(TEX_HK, filename), "sRGB")
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_roast_glaze_mat(name, glaze_col, char_col, rough_lo=0.20, rough_hi=0.32):
    """Caramelized lacquered Cantonese roast duck / char siu shader with dark charred crevices."""
    mat = bpy.data.materials.new(nm(name))
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.95
        bsdf.inputs["Coat Roughness"].default_value = 0.09

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 14.0
    ns.inputs["Detail"].default_value = 5.0
    ns.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    ns2 = nt.nodes.new("ShaderNodeTexNoise")
    ns2.inputs["Scale"].default_value = 5.5
    ns2.inputs["Detail"].default_value = 4.0
    ns2.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], ns2.inputs["Vector"])

    # Combine multi-scale procedural noise for authentic charred mahogany-amber glaze variation (shader_ao=0!)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(ns.outputs["Fac"], mul.inputs[0])
    nt.links.new(ns2.outputs["Fac"], mul.inputs[1])

    rmp_c = nt.nodes.new("ShaderNodeMapRange")
    rmp_c.inputs["From Min"].default_value = 0.22
    rmp_c.inputs["From Max"].default_value = 0.72
    rmp_c.clamp = True
    nt.links.new(mul.outputs["Value"], rmp_c.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*char_col, 1.0)
    mix.inputs[7].default_value = (*glaze_col, 1.0)
    nt.links.new(rmp_c.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["To Min"].default_value = rough_lo
    rmp_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(ns.outputs["Fac"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.22
    bmp.inputs["Distance"].default_value = 0.004
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials():
    mats = {}
    mats["tile_celadon"] = make_tonglau_tile_mat("tile_celadon", "hk_tonglau_tile", repeat_m=1.76)
    mats["tile_cream"] = make_tonglau_tile_mat("tile_cream", "hk_tonglau_cream", repeat_m=1.76)

    mats["concrete_dark"] = bkit.load_ph_pbr(
        nm("concrete_dark"), "brushed_concrete_03", uv_scale=(0.35, 0.35),
        color_mult=(0.45, 0.44, 0.42), rough_mul=0.95, wet=True, coat=0.22,
    )
    mats["concrete_chipped"] = bkit.load_ph_pbr(
        nm("concrete_chipped"), "chipped_concrete", uv_scale=(0.40, 0.40),
        color_mult=(0.55, 0.53, 0.49), rough_mul=0.95, wet=True, coat=0.18,
    )
    mats["rust_truss"] = bkit.load_ph_pbr(
        nm("rust_truss"), "rusty_metal_02", uv_scale=(1.4, 1.4),
        color_mult=(0.19, 0.11, 0.065), rough_mul=0.78, bump_strength=0.76, wet=True, coat=0.36,
    )
    mats["rust_truss"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.68
    mats["dark_metal"] = bkit.make_simple_pbr(nm("dark_metal"), (0.032, 0.030, 0.028), rough=0.52, metallic=0.68, coat=0.18)
    mats["ceramic_pin"] = bkit.make_simple_pbr(nm("ceramic_pin"), (0.024, 0.024, 0.026), rough=0.35, metallic=0.10)
    mats["rubber_boot"] = bkit.make_simple_pbr(nm("rubber_boot"), (0.012, 0.012, 0.014), rough=0.78, metallic=0.02)
    mats["dark_glass"] = bkit.make_simple_pbr(nm("dark_glass"), (0.020, 0.024, 0.022), rough=0.08, coat=0.90)
    mats["sign_casing"] = bkit.make_simple_pbr(nm("sign_casing"), (0.038, 0.034, 0.030), rough=0.66, metallic=0.40, coat=0.16)
    mats["sign_casing_rust"] = bkit.make_simple_pbr(nm("sign_casing_rust"), (0.075, 0.040, 0.024), rough=0.78, metallic=0.32, coat=0.12)
    # Opaque corroded weathered dark steel backing casing for single-sided hero_seafood rear face (ZERO emission!)
    mats["seafood_rear_steel"] = bkit.load_ph_pbr(
        nm("seafood_rear_steel"), "rusty_metal_02", uv_scale=(1.8, 0.9),
        color_mult=(0.075, 0.056, 0.044), rough_mul=0.88, bump_strength=0.78, wet=True, coat=0.22,
    )
    mats["seafood_rear_steel"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.58
    # Round 10 Deep Embossed Hammered Antique Bronze-Gold Coin Material (Emission=0.04 ONLY — real metallic sheen!):
    mat_gcoin = bpy.data.materials.new(nm("pawn_gold_coin"))
    nt_gc = mat_gcoin.node_tree
    bsdf_gc = nt_gc.nodes["Principled BSDF"]
    bsdf_gc.inputs["Metallic"].default_value = 0.92
    if "Coat Weight" in bsdf_gc.inputs:
        bsdf_gc.inputs["Coat Weight"].default_value = 0.34
        bsdf_gc.inputs["Coat Roughness"].default_value = 0.15
    tc_gc = nt_gc.nodes.new("ShaderNodeTexCoord")
    td_gc = nt_gc.nodes.new("ShaderNodeTexImage")
    td_gc.image = _img(os.path.join(TEX_HK, "hk_pawn_gold_coin_diff.png"), "sRGB")
    tb_gc = nt_gc.nodes.new("ShaderNodeTexImage")
    tb_gc.image = _img(os.path.join(TEX_HK, "hk_pawn_gold_coin_bump.png"), "Non-Color")
    te_gc = nt_gc.nodes.new("ShaderNodeTexImage")
    te_gc.image = _img(os.path.join(TEX_HK, "hk_pawn_gold_coin_emit.png"), "sRGB")
    for tn_gc in (td_gc, tb_gc, te_gc):
        nt_gc.links.new(tc_gc.outputs["UV"], tn_gc.inputs["Vector"])
    # Map hammered bump relief between deep dark oxidized bronze dimples and warm antique bronze-gold peaks
    rmp_dim = nt_gc.nodes.new("ShaderNodeMapRange")
    rmp_dim.inputs["From Min"].default_value = 0.22
    rmp_dim.inputs["From Max"].default_value = 0.80
    rmp_dim.clamp = True
    nt_gc.links.new(tb_gc.outputs["Color"], rmp_dim.inputs["Value"])
    mx_gold = nt_gc.nodes.new("ShaderNodeMix")
    mx_gold.data_type = "RGBA"
    mx_gold.inputs[6].default_value = (0.042, 0.024, 0.006, 1.0)  # deep dark oxidized bronze dimples
    mx_gold.inputs[7].default_value = (0.58, 0.39, 0.11, 1.0)     # burnished antique bronze-gold peaks
    nt_gc.links.new(rmp_dim.outputs["Result"], mx_gold.inputs["Factor"])
    mx_gc = nt_gc.nodes.new("ShaderNodeMix")
    mx_gc.data_type = "RGBA"
    mx_gc.inputs["Factor"].default_value = 0.42
    nt_gc.links.new(mx_gold.outputs[2], mx_gc.inputs[6])
    nt_gc.links.new(td_gc.outputs["Color"], mx_gc.inputs[7])
    nt_gc.links.new(mx_gc.outputs[2], bsdf_gc.inputs["Base Color"])
    # Hammered facet roughness (0.16 on burnished ridges, 0.32 in oxidized hammer dimples)
    rmp_gcr = nt_gc.nodes.new("ShaderNodeMapRange")
    rmp_gcr.inputs["From Min"].default_value = 0.15
    rmp_gcr.inputs["From Max"].default_value = 0.85
    rmp_gcr.inputs["To Min"].default_value = 0.32
    rmp_gcr.inputs["To Max"].default_value = 0.16
    rmp_gcr.clamp = True
    nt_gc.links.new(tb_gc.outputs["Color"], rmp_gcr.inputs["Value"])
    nt_gc.links.new(rmp_gcr.outputs["Result"], bsdf_gc.inputs["Roughness"])
    nt_gc.links.new(te_gc.outputs["Color"], bsdf_gc.inputs["Emission Color"])
    bsdf_gc.inputs["Emission Strength"].default_value = 0.04  # Round 10: Emission=0.04 ONLY (real metallic sheen!)
    bmp_gc = nt_gc.nodes.new("ShaderNodeBump")
    bmp_gc.inputs["Strength"].default_value = 1.00
    bmp_gc.inputs["Distance"].default_value = 0.026
    nt_gc.links.new(tb_gc.outputs["Color"], bmp_gc.inputs["Height"])
    nt_gc.links.new(bmp_gc.outputs["Normal"], bsdf_gc.inputs["Normal"])
    mats["pawn_gold_coin"] = mat_gcoin
    # Damp stained weathered maroon canvas awning material (matte wet cloth, NOT glossy plastic vinyl!)
    mat_mar = bpy.data.materials.new(nm("awning_maroon"))
    nt_m = mat_mar.node_tree
    bsdf_m = nt_m.nodes["Principled BSDF"]
    tc_m = nt_m.nodes.new("ShaderNodeTexCoord")
    ns_m = nt_m.nodes.new("ShaderNodeTexNoise")
    ns_m.inputs["Scale"].default_value = 10.5
    ns_m.inputs["Detail"].default_value = 10.0
    nt_m.links.new(tc_m.outputs["Object"], ns_m.inputs["Vector"])
    mx_m = nt_m.nodes.new("ShaderNodeMix"); mx_m.data_type = "RGBA"
    mx_m.inputs[6].default_value = (0.042, 0.0038, 0.0036, 1.0)
    mx_m.inputs[7].default_value = (0.092, 0.0080, 0.0078, 1.0)
    nt_m.links.new(ns_m.outputs["Fac"], mx_m.inputs["Factor"])
    nt_m.links.new(mx_m.outputs[2], bsdf_m.inputs["Base Color"])
    bsdf_m.inputs["Roughness"].default_value = 0.84
    if "Coat Weight" in bsdf_m.inputs:
        bsdf_m.inputs["Coat Weight"].default_value = 0.14
        bsdf_m.inputs["Coat Roughness"].default_value = 0.42
    bmp_m = nt_m.nodes.new("ShaderNodeBump")
    bmp_m.inputs["Strength"].default_value = 0.46
    bmp_m.inputs["Distance"].default_value = 0.007
    nt_m.links.new(ns_m.outputs["Fac"], bmp_m.inputs["Height"])
    nt_m.links.new(bmp_m.outputs["Normal"], bsdf_m.inputs["Normal"])
    mats["awning_maroon"] = mat_mar
    mats["alum_frame"] = bkit.make_simple_pbr(nm("alum_frame"), (0.38, 0.40, 0.39), rough=0.34, metallic=0.84)
    mats["mullion_dark"] = bkit.make_simple_pbr(nm("mullion_dark"), (0.055, 0.058, 0.054), rough=0.44, metallic=0.62, coat=0.28)
    mats["stainless"] = bkit.make_simple_pbr(nm("stainless"), (0.42, 0.44, 0.46), rough=0.28, metallic=0.90)
    # Grimy dark corroded cast-iron / weathered dark grey drainpipes (KILLS bright white PVC pipe look!)
    mats["pvc_pipe"] = bkit.load_ph_pbr(
        nm("pvc_pipe"), "rusty_metal_02", uv_scale=(1.6, 1.6),
        color_mult=(0.11, 0.10, 0.095), rough_mul=0.92, bump_strength=0.58, wet=True, coat=0.26,
    )
    mats["pvc_pipe"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.42
    mats["cable_black"] = bkit.make_simple_pbr(nm("cable_black"), (0.018, 0.018, 0.020), rough=0.42)

    # Authentic HK 3D Glass Neon Tube Materials
    def make_hk_neon(name_k, col_rgb, strength=18.0):
        mat = bpy.data.materials.new(nm(name_k))
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*col_rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.85
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        core = tuple(min(1.0, c * 0.976 + 0.024) for c in col_rgb)
        mix.inputs[6].default_value = (*core, 1.0)
        mix.inputs[7].default_value = (*col_rgb, 1.0)
        nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
        nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
        return mat

    mats["neon_ruby"] = make_hk_neon("neon_ruby", (1.00, 0.028, 0.016), strength=17.5)
    mats["neon_bat_ruby"] = make_hk_neon("neon_bat_ruby", (1.00, 0.020, 0.009), strength=19.2)
    mats["neon_jade"] = make_hk_neon("neon_jade", (0.018, 0.90, 0.24), strength=14.0)
    mats["neon_jade_seafood"] = make_hk_neon("neon_jade_seafood", (0.018, 0.88, 0.22), strength=7.5)
    mats["neon_gold_coinrim"] = make_hk_neon("neon_gold_coinrim", (1.00, 0.62, 0.14), strength=2.2)
    mats["neon_gold"] = make_hk_neon("neon_gold", (1.00, 0.46, 0.03), strength=15.5)
    mats["neon_white"] = make_hk_neon("neon_white", (0.94, 0.96, 0.90), strength=12.0)
    mats["neon_warm"] = make_hk_neon("neon_warm", (1.00, 0.72, 0.34), strength=14.0)
    mats["neon_cobalt"] = make_hk_neon("neon_cobalt", (0.10, 0.30, 0.88), strength=14.0)
    # Aged/dimmed/flickering-off secondary neon circuit tube variants (±15% & dimmed segments!)
    mats["neon_ruby_lo"] = make_hk_neon("neon_ruby_lo", (1.00, 0.032, 0.018), strength=14.8)
    mats["neon_ruby_hi"] = make_hk_neon("neon_ruby_hi", (1.00, 0.025, 0.015), strength=20.0)
    mats["neon_jade_lo"] = make_hk_neon("neon_jade_lo", (0.020, 0.88, 0.26), strength=13.2)
    mats["neon_jade_hi"] = make_hk_neon("neon_jade_hi", (0.016, 0.94, 0.22), strength=17.8)
    mats["neon_gold_lo"] = make_hk_neon("neon_gold_lo", (1.00, 0.44, 0.03), strength=13.2)
    mats["neon_gold_hi"] = make_hk_neon("neon_gold_hi", (1.00, 0.49, 0.03), strength=17.8)
    mats["neon_dim_ruby"] = make_hk_neon("neon_dim_ruby", (0.78, 0.04, 0.02), strength=4.2)
    mats["neon_dim_jade"] = make_hk_neon("neon_dim_jade", (0.04, 0.62, 0.18), strength=3.8)
    mats["neon_dim_gold"] = make_hk_neon("neon_dim_gold", (0.85, 0.36, 0.04), strength=4.0)

    mats["batten_white"] = bkit.make_simple_pbr(
        nm("batten_white"), (0.94, 0.96, 0.92), rough=0.2,
        emit=(0.94, 0.97, 0.92), emit_strength=9.5,
    )
    mats["batten_4500k"] = bkit.make_simple_pbr(
        nm("batten_4500k"), (0.96, 0.95, 0.88), rough=0.2,
        emit=(0.98, 0.94, 0.84), emit_strength=8.5,
    )
    mats["batten_warm"] = bkit.make_simple_pbr(
        nm("batten_warm"), (1.00, 0.76, 0.40), rough=0.2,
        emit=(1.00, 0.72, 0.32), emit_strength=11.0,
    )
    mats["sodium_bulb"] = bkit.make_simple_pbr(
        nm("sodium_bulb"), (0.96, 0.48, 0.12), rough=0.2,
        emit=(0.98, 0.48, 0.12), emit_strength=18.0,
    )

    # Physical Shopfront & 3D Interior Materials (ZERO emissive wallpapers!)
    mats["awning_red"] = bkit.make_simple_pbr(nm("awning_red"), (0.40, 0.030, 0.026), rough=0.22, coat=0.78)
    mats["awning_green"] = bkit.make_simple_pbr(nm("awning_green"), (0.04, 0.22, 0.12), rough=0.26, coat=0.70)
    # Thin clear/lightly steamed shop glazing + wet reflective pharmacy storefront glass
    mats["shop_glass"] = bkit.make_simple_pbr(
        nm("shop_glass"), (0.94, 0.97, 0.95), rough=0.04, ior=1.50, transmission=0.92, alpha=0.14, coat=0.50,
    )
    mats["shop_glass_wet"] = bkit.make_simple_pbr(
        nm("shop_glass_wet"), (0.86, 0.91, 0.89), rough=0.06, ior=1.52, transmission=0.84, alpha=0.31, coat=0.82,
    )
    nt = mats["shop_glass_wet"].node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 63
    noise.inputs["Detail"].default_value = 5
    stretch = nt.nodes.new("ShaderNodeVectorMath")
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1,1,.12)
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"],stretch.inputs[0])
    nt.links.new(stretch.outputs[0],noise.inputs["Vector"])
    bead = nt.nodes.new("ShaderNodeBump")
    bead.inputs["Strength"].default_value = .18
    bead.inputs["Distance"].default_value = .003
    nt.links.new(noise.outputs["Fac"],bead.inputs["Height"])
    nt.links.new(bead.outputs[0],nt.nodes["Principled BSDF"].inputs["Normal"])
    mats["offers"] = [make_tex_mat(f"offer_{i}",f"offer_{i}.png") for i in range(6)]
    mats["cafe_mirror"] = bkit.make_simple_pbr(nm("cafe_mirror"), (0.72, 0.70, 0.64), rough=0.08, metallic=0.92, coat=0.50)
    mats["roast_duck"] = make_roast_glaze_mat("roast_duck", (0.38, 0.092, 0.020), (0.060, 0.014, 0.005), 0.16, 0.26)
    mats["char_siu"] = make_roast_glaze_mat("char_siu", (0.36, 0.036, 0.011), (0.048, 0.008, 0.004), 0.18, 0.28)
    mats["roast_pork_crust"] = make_roast_glaze_mat("roast_pork_crust", (0.64, 0.34, 0.075), (0.24, 0.10, 0.024), 0.18, 0.30)

    mats["cafe_tile_wall"] = make_tex_mat("cafe_tile_wall", "cafe_tile_wall.png", rough=0.34, coat=0.25)
    mats["cafe_plaque_0"] = make_tex_mat("cafe_plaque_0", "cafe_menu_plaque_0.png", rough=0.44, coat=0.12)
    mats["cafe_plaque_1"] = make_tex_mat("cafe_plaque_1", "cafe_menu_plaque_1.png", rough=0.44, coat=0.12)
    mats["cafe_floor"] = bkit.make_simple_pbr(nm("cafe_floor"), (0.24, 0.23, 0.20), rough=0.32, coat=0.35)
    mats["kitchen_wall"] = bkit.make_simple_pbr(nm("kitchen_wall"), (0.44, 0.40, 0.34), rough=0.40, coat=0.20)
    mats["formica_top"] = bkit.make_simple_pbr(nm("formica_top"), (0.64, 0.68, 0.62), rough=0.24, coat=0.35)
    mats["vinyl_red"] = bkit.make_simple_pbr(nm("vinyl_red"), (0.44, 0.050, 0.042), rough=0.38, coat=0.22)
    mats["ceramic_w"] = bkit.make_simple_pbr(nm("ceramic_w"), (0.78, 0.78, 0.74), rough=0.22, coat=0.40)
    mats["wood_chop"] = bkit.make_simple_pbr(nm("wood_chop"), (0.40, 0.25, 0.12), rough=0.62)
    mats["wood_dark"] = bkit.make_simple_pbr(nm("wood_dark"), (0.12, 0.075, 0.045), rough=0.58)

    # Pharmacy 3D shelving & physical cartons/bottles — AGED OFF-WHITE HK DISPENSARY + TRADITIONAL WOOD HERB CABINETS (NO clinical white IKEA glare!)
    mats["pharm_floor"] = bkit.make_simple_pbr(nm("pharm_floor"), (0.48, 0.49, 0.46), rough=0.26, coat=0.38)
    mats["pharm_ceil"] = bkit.make_simple_pbr(nm("pharm_ceil"), (0.62, 0.62, 0.58), rough=0.68)
    mats["pharm_shelf_dark"] = bkit.make_simple_pbr(nm("pharm_shelf_dark"), (0.39, 0.37, 0.32), rough=0.34, metallic=0.14, coat=0.30)
    mats["pharm_back_matte"] = bkit.make_simple_pbr(nm("pharm_back_matte"), (0.406, 0.396, 0.35), rough=0.62)
    mats["pharm_herb_wood"] = bkit.make_simple_pbr(nm("pharm_herb_wood"), (0.14, 0.055, 0.025), rough=0.42, coat=0.28)
    mats["pharm_promo_red"] = bkit.make_simple_pbr(nm("pharm_promo_red"), (0.68, 0.045, 0.032), rough=0.48, coat=0.12)
    mats["pharm_box_atlas"] = make_tex_mat("pharm_box_atlas", "pharmacy_box_atlas.png", rough=0.38, coat=0.14)
    mats["bottle_white"] = bkit.make_simple_pbr(nm("bottle_white"), (0.88, 0.90, 0.89), rough=0.22, coat=0.45)
    mats["blister_pack"] = bkit.make_simple_pbr(nm("blister_pack"), (0.78, 0.82, 0.84), rough=0.28, metallic=0.52, coat=0.35)
    mats["bottle_amber"] = bkit.make_simple_pbr(nm("bottle_amber"), (0.24, 0.095, 0.014), rough=0.10, ior=1.52, transmission=0.55, coat=0.85)
    mats["bottle_green"] = bkit.make_simple_pbr(nm("bottle_green"), (0.022, 0.15, 0.052), rough=0.10, ior=1.52, transmission=0.55, coat=0.85)
    mats["jar_clear"] = bkit.make_simple_pbr(nm("jar_clear"), (0.82, 0.86, 0.80), rough=0.08, ior=1.52, transmission=0.72, coat=0.88)
    mats["tin_red"] = bkit.make_simple_pbr(nm("tin_red"), (0.52, 0.042, 0.028), rough=0.28, metallic=0.72, coat=0.35)
    mats["tin_gold"] = bkit.make_simple_pbr(nm("tin_gold"), (0.72, 0.48, 0.10), rough=0.26, metallic=0.82, coat=0.35)
    mats["price_tag_y"] = bkit.make_simple_pbr(nm("price_tag_y"), (0.72, 0.58, 0.10), rough=0.55)
    mats["window_poster"] = make_tex_mat("window_poster", "shop_window_poster.png", rough=0.52, coat=0.05)

    # Corridor diverse frontages
    mats["shutter"] = make_tex_mat("shutter", "corrugated_shutter.png", rough=0.56, metallic=0.42, coat=0.15)
    mats["shutter_green"] = make_tex_mat("shutter_green", "corrugated_shutter_green.png", rough=0.58, metallic=0.32, coat=0.15)
    mats["lobby_mail"] = make_tex_mat("lobby_mail", "lobby_mailboxes.png", rough=0.38, metallic=0.72)
    mats["kiosk_mag"] = make_tex_mat("kiosk_mag", "kiosk_magazines.png", rough=0.52, coat=0.08)
    mats["stripe_green"] = bkit.make_simple_pbr(nm("stripe_green"), (0.035, 0.36, 0.14), rough=0.35, coat=0.30)
    mats["stripe_orange"] = bkit.make_simple_pbr(nm("stripe_orange"), (0.72, 0.28, 0.04), rough=0.35, coat=0.30)
    mats["stripe_red"] = bkit.make_simple_pbr(nm("stripe_red"), (0.62, 0.05, 0.035), rough=0.35, coat=0.30)

    # Human silhouettes (dark casual jackets, cardigans, subtle warm skin & varied hair)
    mats["diner_coat_0"] = bkit.make_simple_pbr(nm("diner_coat_0"), (0.042, 0.048, 0.062), rough=0.80)
    mats["diner_coat_1"] = bkit.make_simple_pbr(nm("diner_coat_1"), (0.082, 0.066, 0.052), rough=0.82)
    mats["diner_coat_2"] = bkit.make_simple_pbr(nm("diner_coat_2"), (0.034, 0.044, 0.040), rough=0.84)
    mats["diner_coat_3"] = bkit.make_simple_pbr(nm("diner_coat_3"), (0.095, 0.036, 0.038), rough=0.85)
    mats["diner_pants"] = bkit.make_simple_pbr(nm("diner_pants"), (0.028, 0.030, 0.036), rough=0.85)
    mats["skin_dim"] = bkit.make_simple_pbr(nm("skin_dim"), (0.38, 0.25, 0.18), rough=0.68)
    mats["hair_dark"] = bkit.make_simple_pbr(nm("hair_dark"), (0.020, 0.018, 0.018), rough=0.58)
    mats["hair_brown"] = bkit.make_simple_pbr(nm("hair_brown"), (0.048, 0.034, 0.026), rough=0.60)
    mats["broth_dark"] = bkit.make_simple_pbr(nm("broth_dark"), (0.16, 0.075, 0.024), rough=0.14, coat=0.85)
    mats["newspaper"] = bkit.make_simple_pbr(nm("newspaper"), (0.64, 0.62, 0.56), rough=0.88)

    # Alley plastic crates, damp wall stains & street clutter
    mats["crate_red"] = bkit.make_simple_pbr(nm("crate_red"), (0.48, 0.06, 0.04), rough=0.45, coat=0.22)
    mats["crate_blue"] = bkit.make_simple_pbr(nm("crate_blue"), (0.06, 0.16, 0.38), rough=0.45, coat=0.22)
    mats["crate_green"] = bkit.make_simple_pbr(nm("crate_green"), (0.06, 0.26, 0.12), rough=0.45, coat=0.22)
    mats["crate_yellow"] = bkit.make_simple_pbr(nm("crate_yellow"), (0.58, 0.44, 0.07), rough=0.48, coat=0.18)
    mats["garbage_bag"] = bkit.make_simple_pbr(nm("garbage_bag"), (0.024, 0.026, 0.028), rough=0.24, coat=0.65)
    mats["cardboard_wet"] = bkit.make_simple_pbr(nm("cardboard_wet"), (0.18, 0.12, 0.072), rough=0.78, coat=0.15)
    mats["alley_stain"] = make_tex_mat("alley_stain", "alley_wall_stain.png", rough=0.20, coat=0.72)

    # Upper Tong Lau apartment windows: RECESSED dark wet reflective glass + moody textured blinds/curtains!
    # (Kills Round 1 flat glowing cream paper-grid sheets!)
    def make_apt_win(name_k, col_rgb, strength):
        mat = bpy.data.materials.new(nm(name_k))
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.016, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.82

        tc = nt.nodes.new("ShaderNodeTexCoord")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_w = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep_w.inputs["Vector"])
        sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep_g.inputs["Vector"])

        # Horizontal venetian-blind / curtain slat modulation in world Z (~6.5cm period)
        mul_z = nt.nodes.new("ShaderNodeMath"); mul_z.operation = "MULTIPLY"; mul_z.inputs[1].default_value = 96.0
        nt.links.new(sep_w.outputs["Z"], mul_z.inputs[0])
        sin_z = nt.nodes.new("ShaderNodeMath"); sin_z.operation = "SINE"
        nt.links.new(mul_z.outputs["Value"], sin_z.inputs[0])
        blind_slat = nt.nodes.new("ShaderNodeMapRange")
        blind_slat.inputs["From Min"].default_value = -1.0
        blind_slat.inputs["From Max"].default_value = 1.0
        blind_slat.inputs["To Min"].default_value = 0.28
        blind_slat.inputs["To Max"].default_value = 1.00
        nt.links.new(sin_z.outputs["Value"], blind_slat.inputs["Value"])

        # Vertical interior gradient (warmer ceiling bulb / darker lower sill & drawn upper curtain)
        curt_v = nt.nodes.new("ShaderNodeMapRange")
        curt_v.inputs["From Min"].default_value = 0.0
        curt_v.inputs["From Max"].default_value = 1.0
        curt_v.inputs["To Min"].default_value = 0.35
        curt_v.inputs["To Max"].default_value = 1.10
        curt_v.clamp = True
        nt.links.new(sep_g.outputs["Z"], curt_v.inputs["Value"])

        # Organic interior room shadow & drapery breakup
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 1.85
        ns.inputs["Detail"].default_value = 5.0
        ns.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])
        rmp_n = nt.nodes.new("ShaderNodeMapRange")
        rmp_n.inputs["From Min"].default_value = 0.22
        rmp_n.inputs["From Max"].default_value = 0.78
        rmp_n.inputs["To Min"].default_value = 0.18
        rmp_n.inputs["To Max"].default_value = 1.15
        rmp_n.clamp = True
        nt.links.new(ns.outputs["Fac"], rmp_n.inputs["Value"])

        m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
        nt.links.new(blind_slat.outputs["Result"], m1.inputs[0])
        nt.links.new(curt_v.outputs["Result"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
        nt.links.new(m1.outputs["Value"], m2.inputs[0])
        nt.links.new(rmp_n.outputs["Result"], m2.inputs[1])
        m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"
        m3.inputs[1].default_value = strength
        nt.links.new(m2.outputs["Value"], m3.inputs[0])

        bsdf.inputs["Emission Color"].default_value = (*col_rgb, 1.0)
        nt.links.new(m3.outputs["Value"], bsdf.inputs["Emission Strength"])
        return mat

    # Weathered damp window glass (controlled roughness 0.24 & max Fresnel 0.42 so NO mirror-like ghost neon boxes!)
    mat_wg = bpy.data.materials.new(nm("win_glass_wet"))
    nt_wg = mat_wg.node_tree
    nt_wg.nodes.clear()
    out_wg = nt_wg.nodes.new("ShaderNodeOutputMaterial")
    tr_wg = nt_wg.nodes.new("ShaderNodeBsdfTransparent")
    tr_wg.inputs["Color"].default_value = (0.76, 0.80, 0.82, 1.0)
    gl_wg = nt_wg.nodes.new("ShaderNodeBsdfGlossy")
    gl_wg.inputs["Color"].default_value = (0.80, 0.84, 0.88, 1.0)
    gl_wg.inputs["Roughness"].default_value = 0.24
    fr_wg = nt_wg.nodes.new("ShaderNodeFresnel")
    fr_wg.inputs["IOR"].default_value = 1.42
    rmp_wg = nt_wg.nodes.new("ShaderNodeMapRange")
    rmp_wg.inputs["To Min"].default_value = 0.08
    rmp_wg.inputs["To Max"].default_value = 0.42
    rmp_wg.clamp = True
    nt_wg.links.new(fr_wg.outputs["Fac"], rmp_wg.inputs["Value"])
    mix_wg = nt_wg.nodes.new("ShaderNodeMixShader")
    nt_wg.links.new(rmp_wg.outputs["Result"], mix_wg.inputs["Fac"])
    nt_wg.links.new(tr_wg.outputs["BSDF"], mix_wg.inputs[1])
    nt_wg.links.new(gl_wg.outputs["BSDF"], mix_wg.inputs[2])
    nt_wg.links.new(mix_wg.outputs["Shader"], out_wg.inputs["Surface"])
    mats["win_glass_wet"] = mat_wg
    # Matte dark-curtained dusty glass for 2nd-floor windows directly behind hero_seafood (KILLS ghost neon reflection!)
    mats["win_glass_matte_curt"] = bkit.make_simple_pbr(nm("win_glass_matte_curt"), (0.012, 0.014, 0.015), rough=0.82, coat=0.0)

    mats["win_dark"] = bkit.make_simple_pbr(nm("win_dark"), (0.010, 0.012, 0.015), rough=0.88)
    mats["win_warm"] = make_apt_win("win_warm", (1.00, 0.52, 0.14), strength=1.55)          # 2400K deep warm amber
    mats["win_warm_2700"] = make_apt_win("win_warm_2700", (1.00, 0.60, 0.20), strength=1.28) # 2700K cozy golden tungsten
    mats["win_warm_3000"] = make_apt_win("win_warm_3000", (0.98, 0.72, 0.34), strength=1.10) # 3000K soft warm apartment
    mats["win_warm_dim"] = make_apt_win("win_warm_dim", (0.96, 0.46, 0.13), strength=0.82)   # dim bedside amber
    mats["win_cool"] = make_apt_win("win_cool", (0.72, 0.82, 0.78), strength=0.68)
    mats["blind_rust"] = bkit.load_ph_pbr(
        nm("blind_rust"), "rusty_metal_02", uv_scale=(2.2, 2.2),
        color_mult=(0.14, 0.11, 0.08), rough_mul=0.88, bump_strength=0.55, wet=True, coat=0.22,
    )
    mats["plaster_patch"] = bkit.load_ph_pbr(
        nm("plaster_patch"), "chipped_concrete", uv_scale=(0.8, 0.8),
        color_mult=(0.16, 0.15, 0.13), rough_mul=0.92, bump_strength=0.72, wet=True, coat=0.24,
    )

    # Dark muted single-cloth silhouettes tucked deep inside rusty cages (ZERO bright red-white-blue stripes!)
    mats["cloth_w"] = bkit.make_simple_pbr(nm("cloth_w"), (0.062, 0.060, 0.056), rough=0.90)
    mats["cloth_b"] = bkit.make_simple_pbr(nm("cloth_b"), (0.048, 0.054, 0.062), rough=0.90)
    mats["cloth_r"] = bkit.make_simple_pbr(nm("cloth_r"), (0.068, 0.052, 0.044), rough=0.90)
    return mats


# ---------------------------------------------------------------------------
# ORGANIC 3D HERO PROPS (ROAST DUCKS, DINERS, 3D MULTI-TIER PHARMACY SHELVES)
# ---------------------------------------------------------------------------
def add_sculpted_roast_duck(name, col, rail_pt, yaw_deg, tilt_deg, scale, duck_mat, hook_mat, seed=1):
    """Builds ONE organically sculpted, asymmetric hanging Cantonese lacquered roast duck
    suspended on a visible curved steel S-hook from `rail_pt`!
    """
    rng = random.Random(seed)
    rx, ry, rz = rail_pt
    s = scale

    # 1. Curved steel S-hook connecting rail down to duck neck/shoulder
    hook_pts = [
        (rx, ry + 0.018, rz + 0.014),
        (rx, ry, rz + 0.022),
        (rx, ry - 0.018, rz + 0.008),
        (rx, ry, rz - 0.03),
        (rx, ry, rz - 0.14),
        (rx + 0.012, ry, rz - 0.18),
    ]
    bkit.add_neon_tube_path(nm(f"{name}_hook"), col, hook_pts, radius=0.004, mat=hook_mat, cyclic=False)

    # 2. Organically sculpted multi-part roast duck mesh (plump teardrop body + wings + drumsticks + curved neck/head)
    bm = bmesh.new()
    # Plump pear-shaped duck body (wider lower belly, tapered breast/shoulders, subtle asymmetry)
    res_body = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
    asym_x = rng.uniform(-0.08, 0.08)
    asym_y = rng.uniform(-0.06, 0.06)
    for v in res_body["verts"]:
        z = v.co.z  # -1 (bottom belly) to +1 (upper neck base)
        # Pear bulge: fatter around z = -0.25, narrower toward z = +0.8
        bulge = 1.15 - 0.35 * z - 0.18 * (z * z)
        v.co.x = v.co.x * 0.098 * bulge * s + asym_x * z * 0.04
        v.co.y = v.co.y * 0.086 * bulge * s + asym_y * (1.0 - abs(z)) * 0.04
        # Slight breast ridge forward (-Y)
        if v.co.y < 0:
            v.co.y *= 1.14
        v.co.z = z * 0.215 * s
        # Subtle organic roasted skin undulation
        wob = 1.0 + 0.06 * math.sin(v.co.x * 40.0 + seed) * math.cos(v.co.z * 25.0)
        v.co.x *= wob
        v.co.y *= wob

    # Folded duck wings hugging left & right flanks
    for side in (-1.0, 1.0):
        res_w = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
        for v in res_w["verts"]:
            v.co.x = v.co.x * 0.032 * s + side * 0.082 * s
            v.co.y = v.co.y * 0.048 * s + 0.012 * s
            v.co.z = v.co.z * 0.115 * s + 0.025 * s

    # Twin tucked roasted drumsticks / leg nubs at lower belly
    for side in (-1.0, 1.0):
        res_l = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
        for v in res_l["verts"]:
            v.co.x = v.co.x * 0.036 * s + side * 0.055 * s
            v.co.y = v.co.y * 0.042 * s - 0.035 * s
            v.co.z = v.co.z * 0.075 * s - 0.175 * s

    # Curved slender duck neck + small tucked head hanging off upper shoulder
    neck_side = 1.0 if (seed % 2 == 0) else -1.0
    neck_pts = [
        (0.0, 0.0, 0.17 * s, 0.034 * s),
        (neck_side * 0.025 * s, -0.020 * s, 0.24 * s, 0.025 * s),
        (neck_side * 0.058 * s, -0.032 * s, 0.28 * s, 0.021 * s),
        (neck_side * 0.082 * s, -0.020 * s, 0.23 * s, 0.024 * s),  # head
        (neck_side * 0.098 * s, -0.045 * s, 0.20 * s, 0.011 * s),  # beak tip
    ]
    for ni in range(len(neck_pts) - 1):
        p0 = Vector(neck_pts[ni][:3])
        p1 = Vector(neck_pts[ni + 1][:3])
        r0, r1 = neck_pts[ni][3], neck_pts[ni + 1][3]
        dv = p1 - p0
        q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
        mx = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r0, radius2=r1, depth=dv.length, matrix=mx)

    me = bpy.data.meshes.new(nm(f"{name}_m"))
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(duck_mat)
    ob = bpy.data.objects.new(nm(name), me)
    ob.location = (rx, ry, rz - 0.36 * s)
    ob.rotation_euler = (math.radians(tilt_deg), math.radians(rng.uniform(-6.0, 6.0)), math.radians(yaw_deg))
    col.objects.link(ob)
    return ob


def add_sculpted_char_siu(name, col, rail_pt, yaw_deg, scale, pork_mat, hook_mat, seed=10):
    """Organically sculpted hanging Cantonese honey-glazed char siu (BBQ pork) strip on steel S-hook."""
    rng = random.Random(seed)
    rx, ry, rz = rail_pt
    s = scale

    hook_pts = [
        (rx, ry + 0.016, rz + 0.012),
        (rx, ry, rz + 0.020),
        (rx, ry - 0.016, rz + 0.006),
        (rx, ry, rz - 0.14),
    ]
    bkit.add_neon_tube_path(nm(f"{name}_hook"), col, hook_pts, radius=0.004, mat=hook_mat, cyclic=False)

    bm = bmesh.new()
    res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=12, radius=1.0)
    for v in res["verts"]:
        z = v.co.z
        taper = 0.72 + 0.38 * (1.0 - abs(z))
        # Irregular hand-cut pork loin ridges & slight curve
        ridge = 1.0 + 0.16 * math.sin(z * 11.0 + seed) + 0.08 * math.cos(v.co.x * 7.0)
        v.co.x = v.co.x * 0.048 * taper * ridge * s + 0.018 * math.sin(z * 3.2 + seed) * s
        v.co.y = v.co.y * 0.032 * taper * s
        v.co.z = z * 0.255 * s

    me = bpy.data.meshes.new(nm(f"{name}_m"))
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(pork_mat)
    ob = bpy.data.objects.new(nm(name), me)
    ob.location = (rx, ry, rz - 0.36 * s)
    ob.rotation_euler = (math.radians(rng.uniform(-5, 5)), math.radians(rng.uniform(-5, 5)), math.radians(yaw_deg))
    col.objects.link(ob)
    return ob


def add_human_silhouette(
    name, col, loc, yaw_deg, coat_mat, mats,
    seated=True, lean_deg=6.0,
    pose="neutral", head_yaw=0.0, head_pitch=0.0, shoulder_roll=0.0,
    hair_style="short", hair_mat=None,
):
    """Natural, asymmetric Hong Kong late-night diner / attendant figure!
    Supports distinct organic poses so café patrons never look mannequin-like:
      - 'eating': leaning forward over steaming bowl, head dipped, left elbow propped on table,
                  right hand raised holding chopsticks toward bowl!
      - 'conversing': relaxed slouched turn toward companion, asymmetric shoulder height,
                      one arm resting casually across table edge, other hand near tea cup!
      - 'reading': hunched forward with chin dipped toward folded newspaper/plate, elbows propped!
      - 'turned': subtle casual 3/4 seated turn in background!
      - 'neutral': natural relaxed standing/seated attendant posture.
    """
    root = bpy.data.objects.new(nm(name), None)
    root.location = loc
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    def _part(pname, bm, mat):
        me = bpy.data.meshes.new(nm(f"{name}_{pname}_m"))
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        o = bpy.data.objects.new(nm(f"{name}_{pname}"), me)
        o.parent = root
        col.objects.link(o)
        return o

    def _limb(bm, p0, p1, r0, r1, segs=8):
        v0, v1 = Vector(p0), Vector(p1)
        dv = v1 - v0
        if dv.length < 1e-4:
            return
        q = Vector((0, 0, 1)).rotation_difference(dv.normalized())
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=segs, radius1=r0, radius2=r1, depth=dv.length,
            matrix=Matrix.Translation((v0 + v1) * 0.5) @ q.to_matrix().to_4x4(),
        )

    z_hip = 0.48 if seated else 0.90
    lean = math.radians(lean_deg)
    sroll = math.radians(shoulder_roll)
    torso_twist = math.radians(10.0 if pose == "conversing" else (-6.0 if pose == "eating" else (14.0 if pose == "turned" else 0.0)))

    # --- Coat / Jacket Torso + Slouched Asymmetric Shoulders + Natural Arms ---
    bm_c = bmesh.new()
    y_chest = 0.14 * math.sin(lean)
    z_chest = z_hip + 0.25 * math.cos(lean)
    mx_t = (
        Matrix.Translation((0.0, y_chest, z_chest))
        @ Matrix.Rotation(torso_twist, 4, "Z")
        @ Matrix.Rotation(-lean, 4, "X")
        @ Matrix.Rotation(sroll, 4, "Y")
        @ Matrix.Diagonal((0.195, 0.128, 0.275, 1.0))
    )
    bmesh.ops.create_uvsphere(bm_c, u_segments=12, v_segments=8, radius=1.0, matrix=mx_t)

    # Upper back hunch / jacket collar ridge for natural silhouette
    y_sh = 0.26 * math.sin(lean)
    z_sh = z_hip + 0.44 * math.cos(lean)
    mx_sh = (
        Matrix.Translation((0.0, y_sh - 0.015, z_sh))
        @ Matrix.Rotation(torso_twist, 4, "Z")
        @ Matrix.Rotation(sroll, 4, "Y")
        @ Matrix.Diagonal((0.225, 0.115, 0.095, 1.0))
    )
    bmesh.ops.create_uvsphere(bm_c, u_segments=12, v_segments=6, radius=1.0, matrix=mx_sh)

    # Asymmetric arm kinematics per pose (local +Y = forward, +X = left, -X = right)
    l_sh = Vector((+0.195, y_sh + 0.01, z_sh - 0.02 + 0.18 * math.sin(sroll)))
    r_sh = Vector((-0.195, y_sh + 0.01, z_sh - 0.02 - 0.18 * math.sin(sroll)))

    if seated and pose == "eating":
        # Left elbow resting forward on Formica table edge near cup; right hand lifting chopsticks!
        l_el = Vector((+0.21, y_sh + 0.20, z_hip + 0.30))
        l_hd = Vector((+0.08, y_sh + 0.35, z_hip + 0.31))
        r_el = Vector((-0.23, y_sh + 0.14, z_hip + 0.28))
        r_hd = Vector((-0.07, y_sh + 0.29, z_hip + 0.42))
    elif seated and pose == "conversing":
        # Relaxed asymmetric conversational posture: right forearm across table, left arm relaxed by side/lap
        l_el = Vector((+0.22, y_sh + 0.03, z_hip + 0.20))
        l_hd = Vector((+0.14, y_sh + 0.24, z_hip + 0.16))
        r_el = Vector((-0.21, y_sh + 0.18, z_hip + 0.29))
        r_hd = Vector((+0.02, y_sh + 0.32, z_hip + 0.31))
    elif seated and pose == "reading":
        # Hunched over table holding folded HK newspaper / leaning on elbows
        l_el = Vector((+0.22, y_sh + 0.18, z_hip + 0.29))
        l_hd = Vector((+0.11, y_sh + 0.34, z_hip + 0.37))
        r_el = Vector((-0.21, y_sh + 0.19, z_hip + 0.29))
        r_hd = Vector((-0.10, y_sh + 0.34, z_hip + 0.36))
    elif seated and pose == "turned":
        l_el = Vector((+0.23, y_sh + 0.08, z_hip + 0.24))
        l_hd = Vector((+0.16, y_sh + 0.28, z_hip + 0.28))
        r_el = Vector((-0.20, y_sh + 0.16, z_hip + 0.28))
        r_hd = Vector((-0.06, y_sh + 0.32, z_hip + 0.30))
    else:
        l_el = Vector((+0.21, 0.10 if not seated else 0.15, z_hip + 0.22))
        l_hd = Vector((+0.13, 0.25 if not seated else 0.33, z_hip + (0.19 if not seated else 0.28)))
        r_el = Vector((-0.21, 0.09 if not seated else 0.13, z_hip + 0.21))
        r_hd = Vector((-0.12, 0.23 if not seated else 0.31, z_hip + (0.18 if not seated else 0.27)))

    for sh, el, hd in ((l_sh, l_el, l_hd), (r_sh, r_el, r_hd)):
        _limb(bm_c, sh, el, 0.052, 0.044)
        _limb(bm_c, el, hd, 0.043, 0.032)
    _part("coat", bm_c, coat_mat)

    # Hands (+ chopsticks for 'eating', folded newspaper for 'reading')
    bm_hn = bmesh.new()
    for hd in (l_hd, r_hd):
        bmesh.ops.create_uvsphere(bm_hn, u_segments=8, v_segments=6, radius=0.032, matrix=Matrix.Translation(hd))
    _part("hands", bm_hn, mats["skin_dim"])

    if seated and pose == "eating":
        bm_ch = bmesh.new()
        _limb(bm_ch, r_hd + Vector((-0.01, -0.04, 0.02)), r_hd + Vector((+0.06, +0.16, -0.07)), 0.0035, 0.0025, segs=5)
        _limb(bm_ch, r_hd + Vector((+0.01, -0.04, 0.01)), r_hd + Vector((+0.07, +0.16, -0.09)), 0.0035, 0.0025, segs=5)
        _part("chopsticks", bm_ch, mats["wood_chop"])
    elif seated and pose == "reading":
        bm_np = bmesh.new()
        mid_np = (l_hd + r_hd) * 0.5 + Vector((0.0, 0.04, 0.03))
        mx_np = Matrix.Translation(mid_np) @ Matrix.Rotation(math.radians(32.0), 4, "X") @ Matrix.Diagonal((0.28, 0.012, 0.22, 1.0))
        bmesh.ops.create_cube(bm_np, size=1.0, matrix=mx_np)
        _part("paper", bm_np, mats["newspaper"])

    # --- Pants / Legs (slightly asymmetric natural stance!) ---
    bm_p = bmesh.new()
    for sgn in (-1.0, 1.0):
        if seated:
            spread = 0.025 if (pose == "conversing" and sgn < 0) else 0.0
            foot_back = -0.06 if (sgn > 0 and pose in ("eating", "reading")) else 0.03
            p0 = Vector((sgn * 0.10, 0.0, z_hip))
            p1 = Vector((sgn * (0.115 + spread), 0.35, z_hip - 0.04))
            p2 = Vector((sgn * (0.11 + spread * 1.2), 0.34 + foot_back, 0.03))
            _limb(bm_p, p0, p1, 0.072, 0.056)
            _limb(bm_p, p1, p2, 0.054, 0.040)
        else:
            _limb(bm_p, (sgn * 0.10, 0.0, z_hip), (sgn * 0.11, sgn * 0.03, 0.02), 0.070, 0.052)
    _part("pants", bm_p, mats["diner_pants"])

    # --- Neck + Tilted/Turned Head + Varied Hair Silhouette ---
    z_head = z_sh + 0.19
    y_head = y_sh + 0.07 * math.sin(lean) + (0.04 if seated else 0.0)
    h_rot = (
        Matrix.Rotation(math.radians(head_yaw) + torso_twist * 0.6, 4, "Z")
        @ Matrix.Rotation(-math.radians(head_pitch) - lean * 0.45, 4, "X")
        @ Matrix.Rotation(sroll * 0.6, 4, "Y")
    )
    bm_h = bmesh.new()
    _limb(bm_h, (0.0, y_sh + 0.01, z_sh + 0.02), (0.0, y_head, z_head - 0.04), 0.048, 0.043)
    bmesh.ops.create_uvsphere(
        bm_h, u_segments=12, v_segments=8, radius=1.0,
        matrix=Matrix.Translation((0.0, y_head, z_head)) @ h_rot @ Matrix.Diagonal((0.088, 0.102, 0.114, 1.0)),
    )
    _part("head", bm_h, mats["skin_dim"])

    bm_hr = bmesh.new()
    hmat = hair_mat if hair_mat else mats["hair_dark"]
    if hair_style == "bob":
        # Fuller shoulder/chin-length bob silhouette
        bmesh.ops.create_uvsphere(
            bm_hr, u_segments=12, v_segments=8, radius=1.0,
            matrix=Matrix.Translation((0.0, y_head - 0.018, z_head + 0.012)) @ h_rot @ Matrix.Diagonal((0.104, 0.112, 0.125, 1.0)),
        )
        bmesh.ops.create_uvsphere(
            bm_hr, u_segments=10, v_segments=6, radius=1.0,
            matrix=Matrix.Translation((0.0, y_head - 0.032, z_head - 0.055)) @ h_rot @ Matrix.Diagonal((0.106, 0.095, 0.072, 1.0)),
        )
    elif hair_style == "swept":
        # Casual slightly messy swept hair with fuller crown
        bmesh.ops.create_uvsphere(
            bm_hr, u_segments=12, v_segments=8, radius=1.0,
            matrix=Matrix.Translation((0.008, y_head - 0.014, z_head + 0.030)) @ h_rot @ Matrix.Diagonal((0.098, 0.110, 0.108, 1.0)),
        )
    else:
        bmesh.ops.create_uvsphere(
            bm_hr, u_segments=12, v_segments=8, radius=1.0,
            matrix=Matrix.Translation((0.0, y_head - 0.014, z_head + 0.022)) @ h_rot @ Matrix.Diagonal((0.094, 0.104, 0.100, 1.0)),
        )
    _part("hair", bm_hr, hmat)
    return root


def add_3d_pharmacy_shelf_unit(
    name, col, x0, x1, y0, y1, z0, z1,
    face_axis, face_sign,  # e.g. ("Y", -1.0) faces -Y; ("X", +1.0) faces +X
    n_levels, mats, seed=100, density=0.78,
):
    """Builds ONE physical 3D multi-tier dark-lipped shelving unit stocked with
    batched 3D medicine cartons (UV-mapped to 4x4 pharmacy_box_atlas.png) &
    physical 3D amber/green glass apothecary bottles, with irregular yaw, uneven
    depth setback (20-80mm), and ~22% real empty gaps for deep shaded shelf recesses!
    """
    rng = random.Random(seed)
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    height = z1 - z0
    if face_axis == "Y":
        length = x1 - x0
        depth = y1 - y0
    else:
        length = y1 - y0
        depth = x1 - x0

    # 1. Shelving structure (dark-lipped steel frame + uprights + non-emissive matte back panel)
    bm_fr = bmesh.new()
    bm_pr = bmesh.new()

    def _add_local_box(bm, bx0, bx1, by0, by1, bz0, bz1):
        cx, cy, cz = (bx0 + bx1) * 0.5, (by0 + by1) * 0.5, (bz0 + bz1) * 0.5
        sx, sy, sz = max(1e-4, bx1 - bx0), max(1e-4, by1 - by0), max(1e-4, bz1 - bz0)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))

    # Back panel (solid non-emissive dark-matte panel on back edge)
    if face_axis == "Y":
        yb = y1 - 0.025 if face_sign < 0 else y0 + 0.025
        fast_box(nm(f"{name}_back"), col, x0, x1, yb - 0.015, yb + 0.015, z0, z1, mats["pharm_back_matte"])
        # Side & middle vertical uprights
        n_div = max(2, int(length / 1.15) + 1)
        for di in range(n_div):
            ux = x0 + di * (length / (n_div - 1))
            _add_local_box(bm_fr, ux - 0.02, ux + 0.02, y0, y1, z0, z1)
    else:
        xb = x1 - 0.025 if face_sign < 0 else x0 + 0.025
        fast_box(nm(f"{name}_back"), col, xb - 0.015, xb + 0.015, y0, y1, z0, z1, mats["pharm_back_matte"])
        n_div = max(2, int(length / 1.15) + 1)
        for di in range(n_div):
            uy = y0 + di * (length / (n_div - 1))
            _add_local_box(bm_fr, x0, x1, uy - 0.02, uy + 0.02, z0, z1)

    # Shelf planks + front dark lip + yellow price strips
    shelf_zs = []
    tier_h = (height - 0.14) / max(1, n_levels)
    for lv in range(n_levels + 1):
        zs = z0 + 0.10 + lv * tier_h
        if zs > z1 - 0.02:
            zs = z1 - 0.02
        _add_local_box(bm_fr, x0, x1, y0, y1, zs - 0.022, zs)
        if lv < n_levels:
            shelf_zs.append(zs)
            # Dark front shelf lip + thin price tag strip
            if face_axis == "Y":
                yf = y0 if face_sign < 0 else y1
                _add_local_box(bm_fr, x0, x1, yf - 0.008, yf + 0.008, zs - 0.036, zs + 0.004)
                for px_i in range(int(length / 0.28)):
                    if rng.random() < 0.55:
                        px = x0 + 0.08 + px_i * 0.28
                        _add_local_box(bm_pr, px, min(x1 - 0.04, px + 0.065), yf - 0.012, yf + 0.012, zs - 0.028, zs - 0.006)
            else:
                xf = x0 if face_sign < 0 else x1
                _add_local_box(bm_fr, xf - 0.008, xf + 0.008, y0, y1, zs - 0.036, zs + 0.004)
                for py_i in range(int(length / 0.28)):
                    if rng.random() < 0.55:
                        py = y0 + 0.08 + py_i * 0.28
                        _add_local_box(bm_pr, xf - 0.012, xf + 0.012, py, min(y1 - 0.04, py + 0.065), zs - 0.028, zs - 0.006)

    me_fr = bpy.data.meshes.new(nm(f"{name}_frame_m"))
    bm_fr.to_mesh(me_fr)
    bm_fr.free()
    me_fr.materials.append(mats["pharm_shelf_dark"])
    col.objects.link(bpy.data.objects.new(nm(f"{name}_frame"), me_fr))

    if len(bm_pr.verts) > 0:
        me_pr = bpy.data.meshes.new(nm(f"{name}_tags_m"))
        bm_pr.to_mesh(me_pr)
        bm_pr.free()
        me_pr.materials.append(mats["price_tag_y"])
        col.objects.link(bpy.data.objects.new(nm(f"{name}_tags"), me_pr))
    else:
        bm_pr.free()

    # 2. Populate all shelf levels densely with colorful vintage HK medicine boxes, red/gold tin cans & glass jars!
    bm_box = bmesh.new()
    uv_box = bm_box.loops.layers.uv.new("UVMap")
    bm_amb = bmesh.new()
    bm_grn = bmesh.new()
    bm_clr = bmesh.new()
    bm_tred = bmesh.new()
    bm_tgld = bmesh.new()
    bm_cap = bmesh.new()

    for zs in shelf_zs:
        u_cur = 0.04
        u_end = length - 0.05
        while u_cur < u_end:
            if rng.random() > density:
                u_cur += rng.uniform(0.05, 0.12)
                continue

            item_r = rng.random()
            if item_r < 0.22:
                # Vintage HK red or gold cylindrical herbal tin can (e.g. Pei Pa Koa / Po Chai / herbal tea tin)
                rad = rng.uniform(0.032, 0.048)
                bh = rng.uniform(0.11, min(0.21, tier_h * 0.72))
                w_slot = rad * 2.15
                if u_cur + w_slot > u_end:
                    break
                setback = rng.uniform(0.022, min(0.095, depth * 0.40))
                u_mid = u_cur + w_slot * 0.5
                if face_axis == "Y":
                    bx = x0 + u_mid
                    by = (y0 + rad + setback) if face_sign < 0 else (y1 - rad - setback)
                else:
                    bx = (x0 + rad + setback) if face_sign < 0 else (x1 - rad - setback)
                    by = y0 + u_mid
                bm_tin = bm_tred if rng.random() < 0.58 else bm_tgld
                bmesh.ops.create_cone(
                    bm_tin, cap_ends=True, segments=10, radius1=rad, radius2=rad, depth=bh * 0.88,
                    matrix=Matrix.Translation((bx, by, zs + bh * 0.44)),
                )
                bmesh.ops.create_cone(
                    bm_tgld if bm_tin is bm_tred else bm_tred,
                    cap_ends=True, segments=10, radius1=rad * 1.03, radius2=rad * 1.03, depth=bh * 0.14,
                    matrix=Matrix.Translation((bx, by, zs + bh * 0.92)),
                )
                u_cur += w_slot + rng.uniform(0.006, 0.020)
            elif item_r < 0.44:
                rad = rng.uniform(0.024, 0.040)
                bh = rng.uniform(0.11, min(0.23, tier_h * 0.75))
                w_slot = rad * 2.15
                if u_cur + w_slot > u_end:
                    break
                setback = rng.uniform(0.025, min(0.105, depth * 0.42))
                u_mid = u_cur + w_slot * 0.5
                if face_axis == "Y":
                    bx = x0 + u_mid
                    by = (y0 + rad + setback) if face_sign < 0 else (y1 - rad - setback)
                else:
                    bx = (x0 + rad + setback) if face_sign < 0 else (x1 - rad - setback)
                    by = y0 + u_mid
                r_col = rng.random()
                bm_b = bm_cap if r_col < 0.48 else (bm_amb if r_col < 0.72 else (bm_grn if r_col < 0.88 else bm_clr))
                # Bottle/jar body + shoulder + lid/cap (crisp white HK medicine bottles + amber/green apothecary jars!)
                body_h = bh * 0.74
                bmesh.ops.create_cone(
                    bm_b, cap_ends=True, segments=8, radius1=rad, radius2=rad, depth=body_h,
                    matrix=Matrix.Translation((bx, by, zs + body_h * 0.5)),
                )
                bmesh.ops.create_cone(
                    bm_b, cap_ends=True, segments=8, radius1=rad, radius2=rad * 0.45, depth=bh * 0.16,
                    matrix=Matrix.Translation((bx, by, zs + body_h + bh * 0.08)),
                )
                bmesh.ops.create_cone(
                    bm_cap if rng.random() < 0.65 else bm_tred,
                    cap_ends=True, segments=8, radius1=rad * 0.48, radius2=rad * 0.48, depth=bh * 0.12,
                    matrix=Matrix.Translation((bx, by, zs + body_h + bh * 0.20)),
                )
                u_cur += w_slot + rng.uniform(0.008, 0.024)
            else:
                # 3D colorful stacked HK OTC medicine boxes (horizontal/compact cartons stacked 2-high, NEVER tall bookshop spines!)
                bw = rng.uniform(0.095, 0.175)
                bh = rng.uniform(0.062, min(0.118, tier_h * 0.42))
                bd = rng.uniform(0.058, min(0.125, depth * 0.48))
                if u_cur + bw > u_end:
                    break
                setback = rng.uniform(0.016, min(0.072, max(0.020, depth - bd - 0.04)))
                yaw = math.radians(rng.uniform(-7.0, 7.0))
                u_mid = u_cur + bw * 0.5
                if face_axis == "Y":
                    bx = x0 + u_mid
                    by = (y0 + bd * 0.5 + setback) if face_sign < 0 else (y1 - bd * 0.5 - setback)
                    sx, sy = bw, bd
                else:
                    bx = (x0 + bd * 0.5 + setback) if face_sign < 0 else (x1 - bd * 0.5 - setback)
                    by = y0 + u_mid
                    sx, sy = bd, bw
                # Stack 1 or 2 colorful OTC cartons vertically (varied brands per box for unmistakable HK dispensary look!)
                n_stack = 2 if (tier_h > 0.24 and rng.random() < 0.72) else 1
                z_cur = zs
                for st_i in range(n_stack):
                    cur_bh = bh * (1.0 if st_i == 0 else rng.uniform(0.75, 1.05))
                    cur_sx = sx * (1.0 if st_i == 0 else rng.uniform(0.84, 0.98))
                    cur_sy = sy * (1.0 if st_i == 0 else rng.uniform(0.84, 0.98))
                    if z_cur + cur_bh > zs + tier_h * 0.86:
                        break
                    bz = z_cur + cur_bh * 0.5
                    st_yaw = yaw + (0.0 if st_i == 0 else math.radians(rng.uniform(-8.0, 8.0)))
                    mx = Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(st_yaw, 4, "Z") @ Matrix.Diagonal((cur_sx, cur_sy, cur_bh, 1.0))
                    res_c = bmesh.ops.create_cube(bm_box, size=1.0, matrix=mx)
                    cell_idx = rng.randrange(16)
                    cr, cc = cell_idx // 4, cell_idx % 4
                    u0, u1 = cc * 0.25 + 0.008, (cc + 1) * 0.25 - 0.008
                    v0, v1 = 1.0 - (cr + 1) * 0.25 + 0.008, 1.0 - cr * 0.25 - 0.008
                    uv_corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                    vset = set(res_c["verts"])
                    for f in bm_box.faces:
                        if f.verts[0] in vset:
                            for lp, uv in zip(f.loops, uv_corners):
                                lp[uv_box].uv = uv
                    z_cur += cur_bh + 0.002
                # Second row carton stacked behind for deep parallax!
                if depth > 0.26 and rng.random() < 0.55:
                    bh2 = bh * rng.uniform(1.05, 1.45)
                    bz2 = zs + bh2 * 0.5
                    if face_axis == "Y":
                        by2 = (y0 + bd * 1.45 + setback) if face_sign < 0 else (y1 - bd * 1.45 - setback)
                        bx2 = bx
                    else:
                        bx2 = (x0 + bd * 1.45 + setback) if face_sign < 0 else (x1 - bd * 1.45 - setback)
                        by2 = by
                    mx2 = Matrix.Translation((bx2, by2, bz2)) @ Matrix.Diagonal((sx * 0.92, sy * 0.90, bh2, 1.0))
                    res_c2 = bmesh.ops.create_cube(bm_box, size=1.0, matrix=mx2)
                    c2_idx = rng.randrange(16)
                    cr2, cc2 = c2_idx // 4, c2_idx % 4
                    u0b, u1b = cc2 * 0.25 + 0.008, (cc2 + 1) * 0.25 - 0.008
                    v0b, v1b = 1.0 - (cr2 + 1) * 0.25 + 0.008, 1.0 - cr2 * 0.25 - 0.008
                    uv_c2 = [(u0b, v0b), (u1b, v0b), (u1b, v1b), (u0b, v1b)]
                    vset2 = set(res_c2["verts"])
                    for f in bm_box.faces:
                        if f.verts[0] in vset2:
                            for lp, uv in zip(f.loops, uv_c2):
                                lp[uv_box].uv = uv
                u_cur += bw + rng.uniform(0.008, 0.024)

    for sfx, bm_m, mat_m in (
        ("boxes", bm_box, mats["pharm_box_atlas"]),
        ("amb", bm_amb, mats["bottle_amber"]),
        ("grn", bm_grn, mats["bottle_green"]),
        ("clr", bm_clr, mats["jar_clear"]),
        ("tred", bm_tred, mats["tin_red"]),
        ("tgld", bm_tgld, mats["tin_gold"]),
        ("caps", bm_cap, mats["ceramic_w"]),
    ):
        if len(bm_m.verts) > 0:
            me = bpy.data.meshes.new(nm(f"{name}_{sfx}_m"))
            bm_m.to_mesh(me)
            bm_m.free()
            me.materials.append(mat_m)
            col.objects.link(bpy.data.objects.new(nm(f"{name}_{sfx}"), me))
        else:
            bm_m.free()


# ---------------------------------------------------------------------------
# CANTILEVERED HONG KONG SIGNBOARD BUILDER (3D GLASS NEON + VARIATION + TRUSS)
# ---------------------------------------------------------------------------
def _catmull_rom_closed(ctrl_pts, sub=4):
    """Smooth closed Catmull-Rom spline interpolation for scalloped HK sign silhouettes."""
    n = len(ctrl_pts)
    out = []
    for i in range(n):
        p0 = ctrl_pts[(i - 1) % n]
        p1 = ctrl_pts[i]
        p2 = ctrl_pts[(i + 1) % n]
        p3 = ctrl_pts[(i + 2) % n]
        for s in range(sub):
            t = s / float(sub)
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


def _poly_inset_2d(pts, dist):
    """Offsets a 2D closed CCW/CW polygon inward by `dist` along smoothed vertex normals."""
    n = len(pts)
    # Determine winding (signed area)
    area = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    sgn = 1.0 if area > 0 else -1.0
    out = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        dx1, dy1 = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
        l1 = max(1e-6, math.hypot(dx1, dy1))
        dx2, dy2 = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        l2 = max(1e-6, math.hypot(dx2, dy2))
        n1x, n1y = -sgn * dy1 / l1, sgn * dx1 / l1
        n2x, n2y = -sgn * dy2 / l2, sgn * dx2 / l2
        nx, ny = n1x + n2x, n1y + n2y
        nl = max(1e-6, math.hypot(nx, ny))
        nx, ny = nx / nl, ny / nl
        out.append((p_curr[0] + nx * dist, p_curr[1] + ny * dist))
    return out


def lettering(col, name, key, mat, point, radius, cast=False):
    """Bend glass or extrude foundry relief from the same outlines as the artwork."""
    with open(os.path.join(TEX_HK,key+'.json')) as f:
        paths = json.load(f)
    data = bpy.data.curves.new(nm(name),'CURVE')
    data.dimensions = '2D' if cast else '3D'
    if cast:
        data.fill_mode = 'BOTH'
        data.extrude = .008
    data.bevel_depth = radius
    data.bevel_resolution = 1
    for path in paths:
        line = data.splines.new('POLY')
        line.points.add(len(path)-1)
        line.use_cyclic_u = True
        for v,(u,z) in zip(line.points,path):
            v.co = (*point(u,z),1)
    data.materials.append(mat)
    obj = bpy.data.objects.new(nm(name),data)
    col.objects.link(obj)
    return obj


def build_hk_sign(
    name, col, mats,
    center, width, height, depth,
    axis,
    tex_key,
    emit_strength=7.0,
    anchor_wall=None,
    neon_border=None,
    double_border=False,
    under_batten=False,
    rusty_case=False,
    frame_style=None,
    is_hero=None,
    yaw_override=None,
    direct_emit=False,
):
    cx, cy, cz = center
    hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5
    is_lightbox = (neon_border is None)
    # KILL ALL sterile white horizontal under-tube bars beneath projecting signs!
    under_batten = False

    # Deterministic per-sign aging, tilt, projection depth & circuit intensity variation!
    hsh = sum(ord(c) * (i + 3) for i, c in enumerate(name))
    srng = random.Random(hsh + 313)

    is_fascia = (anchor_wall is None) or name.startswith("fascia_") or name.startswith("arc_")
    if is_hero is None:
        is_hero = is_fascia or name in (
            "hero_seafood", "cr_seafood", "can_kamwah_vint", "can_watches_clk",
            "can_wingon_v", "nr_wingon_h", "cr_kamwah_gg", "nr_watches_fg",
        )

    if is_fascia:
        yaw_deg, roll_deg, emit_mul = 0.0, 0.0, 1.0
        fstyle = frame_style or "box"
    elif is_hero:
        yaw_deg = yaw_override if yaw_override is not None else srng.uniform(-1.4, 1.4)
        roll_deg = 0.0  # STRICTLY PLUMB VERTICAL (ZERO tilt/roll!)
        emit_mul = srng.uniform(0.96, 1.04)
        fstyle = frame_style or ("rain_hood" if is_lightbox else "box")
    else:
        yaw_deg = yaw_override if yaw_override is not None else srng.uniform(-5.0, 5.0)
        roll_deg = 0.0  # STRICTLY PLUMB VERTICAL (ZERO backward tilt or roll!)
        emit_mul = srng.uniform(0.76, 1.10)
        if anchor_wall is not None and yaw_override is None:
            w_ax, w_co = anchor_wall
            proj_jitter = srng.uniform(-0.10, 0.10)
            if w_ax == "Y":
                span_y = cy - w_co
                if abs(span_y) > 0.65:
                    cy = w_co + span_y * (1.0 + proj_jitter)
            elif w_ax == "X":
                span_x = cx - w_co
                if abs(span_x) > 0.45:
                    cx = w_co + span_x * (1.0 + proj_jitter * 0.75)
        fstyle = frame_style or srng.choice(("box", "rain_hood", "box"))

    # STRICTLY PLUMB VERTICAL orientation (rx=0, ry=0, ONLY Z-yaw!) on ALL Hong Kong cantilevered signs!
    rot_eul = (0.0, 0.0, math.radians(yaw_deg))
    restaurant = tex_key in ("sign_seafood_hero", "sign_dragon_hero")
    root = bpy.data.objects.new(nm(f"{name}_root"), None)
    root.location = (cx, cy, cz)
    root.rotation_euler = rot_eul
    col.objects.link(root)
    M_root = Matrix.Translation((cx, cy, cz)) @ Euler(rot_eul, "XYZ").to_matrix().to_4x4()

    def _attach(obj):
        if obj is not None:
            obj.parent = root
        return obj

    def _local_pt(u, v, s_off):
        if axis == "Y":
            return (u, s_off, v)
        return (s_off, u, v)

    case_mat = mats["sign_casing_rust"] if (rusty_case or (hsh % 3 == 0)) else mats["sign_casing"]
    face_mat = make_sign_face_mat(tex_key, emit_strength=emit_strength * emit_mul, is_lightbox=is_lightbox, direct_emit=direct_emit)

    # 1. Varied Weathered Metal Casing Silhouettes + Front/Back Readable UV Faces
    chamf = min(hw, hh) * 0.18 if fstyle == "beveled" else 0.0

    if fstyle == "beveled" and chamf > 0.05:
        # Chamfered octagonal vintage HK shop blade casing
        oct_2d = [
            (-hw + chamf, -hh), (hw - chamf, -hh), (hw, -hh + chamf), (hw, hh - chamf),
            (hw - chamf, hh), (-hw + chamf, hh), (-hw, hh - chamf), (-hw, -hh + chamf),
        ]
        bm_c = bmesh.new()
        vf = [bm_c.verts.new(_local_pt(u, v, -hd)) for u, v in oct_2d]
        vb = [bm_c.verts.new(_local_pt(u, v, +hd)) for u, v in oct_2d]
        bm_c.faces.new(vf)
        bm_c.faces.new(list(reversed(vb)))
        for i in range(8):
            j = (i + 1) % 8
            bm_c.faces.new((vf[i], vf[j], vb[j], vb[i]))
        bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
        me_c = bpy.data.meshes.new(nm(f"{name}_case_m"))
        bm_c.to_mesh(me_c)
        bm_c.free()
        me_c.materials.append(case_mat)
        _attach(bpy.data.objects.new(nm(f"{name}_case"), me_c))
        col.objects.link(bpy.data.objects[nm(f"{name}_case")])

        # Chamfered front/back UV faces matching the beveled silhouette
        for side_i, (s_off, flip) in enumerate(((-hd - 0.008, False), (+hd + 0.008, True))):
            bm_f = bmesh.new()
            vs = [bm_f.verts.new(_local_pt(u, v, s_off)) for u, v in oct_2d]
            need_rev = (not flip) if axis == "X" else flip
            f = bm_f.faces.new(list(reversed(vs)) if need_rev else vs)
            uv_l = bm_f.loops.layers.uv.new("UVMap")
            for lp in f.loops:
                p = lp.vert.co
                u_val = p.x if axis == "Y" else p.y
                uu = (-u_val if flip else u_val) / max(1e-4, width) + 0.5
                vv = p.z / max(1e-4, height) + 0.5
                if axis == "X":
                    uu = 1.0 - uu
                lp[uv_l].uv = (uu, vv)
            me_f = bpy.data.meshes.new(nm(f"{name}_f{side_i}_m"))
            bm_f.to_mesh(me_f)
            bm_f.free()
            me_f.materials.append(face_mat)
            ob_f = bpy.data.objects.new(nm(f"{name}_f{side_i}"), me_f)
            col.objects.link(ob_f)
            _attach(ob_f)
    else:
        # Standard box casing + vintage silhouette trim accents (rain_hood / scalloped_crest / rusted corner gussets)
        if axis == "Y":
            _attach(fast_box(nm(f"{name}_case"), col, -hw, hw, -hd, hd, -hh, hh, case_mat))
            y_f = -hd - 0.008
            _attach(add_quad_uv(
                nm(f"{name}_front"), col,
                [(-hw, y_f, -hh), (hw, y_f, -hh), (hw, y_f, hh), (-hw, y_f, hh)], face_mat,
            ))
            y_b = hd + 0.008
            # IRONCLAD R10 SINGLE-SIDED FIX: hero_seafood rear face is opaque corroded weathered dark steel casing!
            back_mat = mats["seafood_rear_steel"] if name == "hero_seafood" else face_mat
            _attach(add_quad_uv(
                nm(f"{name}_back"), col,
                [(hw, y_b, -hh), (-hw, y_b, -hh), (-hw, y_b, hh), (hw, y_b, hh)], back_mat,
            ))
            if fstyle == "rain_hood":
                # Overhanging weathered sheet-metal rain hood visor along top edge
                _attach(fast_box(nm(f"{name}_hood"), col, -hw - 0.04, hw + 0.04, -hd - 0.10, hd + 0.10, hh - 0.01, hh + 0.055, mats["sign_casing_rust"]))
            elif fstyle == "scalloped_crest":
                # Vintage Hong Kong double-stepped arched crest crown & bottom bar molding
                _attach(fast_box(nm(f"{name}_cr1"), col, -hw * 0.78, hw * 0.78, -hd - 0.02, hd + 0.02, hh, hh + 0.08, mats["sign_casing_rust"]))
                _attach(fast_box(nm(f"{name}_cr2"), col, -hw * 0.48, hw * 0.48, -hd - 0.015, hd + 0.015, hh + 0.08, hh + 0.15, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_crb"), col, -hw * 0.82, hw * 0.82, -hd - 0.02, hd + 0.02, -hh - 0.05, -hh, mats["sign_casing_rust"]))
            elif not is_fascia:
                # Weathered rusted corner L-gusset reinforcement brackets
                g_sz = min(0.14, min(hw, hh) * 0.24)
                for sx_g in (-1.0, 1.0):
                    for sz_g in (-1.0, 1.0):
                        _attach(fast_box(
                            nm(f"{name}_gus_{int(sx_g+1)}_{int(sz_g+1)}"), col,
                            sx_g * (hw - g_sz * 0.5) - g_sz * 0.5, sx_g * (hw - g_sz * 0.5) + g_sz * 0.5,
                            -hd - 0.016, hd + 0.016,
                            sz_g * (hh - g_sz * 0.5) - g_sz * 0.5, sz_g * (hh - g_sz * 0.5) + g_sz * 0.5,
                            mats["sign_casing_rust"],
                        ))
            # Thick corroded rusted-iron riveted perimeter frame rails around EVERY acrylic lightbox!
            if is_lightbox:
                lip_t = min(0.055, min(hw, hh) * 0.14)
                lip_d = hd + 0.024
                _attach(fast_box(nm(f"{name}_lbt"), col, -hw - 0.015, hw + 0.015, -lip_d, lip_d, hh - lip_t, hh + 0.018, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbb"), col, -hw - 0.015, hw + 0.015, -lip_d, lip_d, -hh - 0.018, -hh + lip_t, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbl"), col, -hw - 0.018, -hw + lip_t, -lip_d, lip_d, -hh, hh, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbr"), col, hw - lip_t, hw + 0.018, -lip_d, lip_d, -hh, hh, mats["rust_truss"]))
        else:
            _attach(fast_box(nm(f"{name}_case"), col, -hd, hd, -hw, hw, -hh, hh, case_mat))
            x_w = -hd - 0.008
            _attach(add_quad_uv(
                nm(f"{name}_west"), col,
                [(x_w, hw, -hh), (x_w, -hw, -hh), (x_w, -hw, hh), (x_w, hw, hh)], face_mat,
            ))
            x_e = hd + 0.008
            _attach(add_quad_uv(
                nm(f"{name}_east"), col,
                [(x_e, -hw, -hh), (x_e, hw, -hh), (x_e, hw, hh), (x_e, -hw, hh)], face_mat,
            ))
            if fstyle == "rain_hood":
                _attach(fast_box(nm(f"{name}_hood"), col, -hd - 0.10, hd + 0.10, -hw - 0.04, hw + 0.04, hh - 0.01, hh + 0.055, mats["sign_casing_rust"]))
            elif fstyle == "scalloped_crest":
                _attach(fast_box(nm(f"{name}_cr1"), col, -hd - 0.02, hd + 0.02, -hw * 0.78, hw * 0.78, hh, hh + 0.08, mats["sign_casing_rust"]))
                _attach(fast_box(nm(f"{name}_cr2"), col, -hd - 0.015, hd + 0.015, -hw * 0.48, hw * 0.48, hh + 0.08, hh + 0.15, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_crb"), col, -hd - 0.02, hd + 0.02, -hw * 0.82, hw * 0.82, -hh - 0.05, -hh, mats["sign_casing_rust"]))
            if is_lightbox:
                lip_t = min(0.055, min(hw, hh) * 0.14)
                lip_d = hd + 0.024
                _attach(fast_box(nm(f"{name}_lbt"), col, -lip_d, lip_d, -hw - 0.015, hw + 0.015, hh - lip_t, hh + 0.018, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbb"), col, -lip_d, lip_d, -hw - 0.015, hw + 0.015, -hh - 0.018, -hh + lip_t, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbl"), col, -lip_d, lip_d, -hw - 0.018, -hw + lip_t, -hh, hh, mats["rust_truss"]))
                _attach(fast_box(nm(f"{name}_lbr"), col, -lip_d, lip_d, hw - lip_t, hw + 0.018, -hh, hh, mats["rust_truss"]))

    # 2. Segmented 3D Physical Glass Neon Border Tubes (radius 10-12mm, 45mm standoff!)
    #    with 5-8mm dark electrode gaps, black rubber boot caps, wire-tie clips every ~35cm,
    #    ceramic standoff pins, ±15% circuit brightness variation & dimmed/dead segments!
    if neon_border and neon_border in mats:
        # Tighten green perimeter neon on sign_seafood_hero (emit=7.5) so ZERO green halo bleeds into JENEY LOBSTER SEAFOOD!
        nmat = mats["neon_jade_seafood"] if (restaurant and neon_border == "neon_jade") else mats[neon_border]
        if not is_hero:
            var_key = None
            if emit_mul < 0.94 and f"{neon_border}_lo" in mats:
                var_key = f"{neon_border}_lo"
            elif emit_mul > 1.06 and f"{neon_border}_hi" in mats:
                var_key = f"{neon_border}_hi"
            if var_key:
                nmat = mats[var_key]

        dim_map = {"neon_ruby": "neon_dim_ruby", "neon_jade": "neon_dim_jade", "neon_gold": "neon_dim_gold"}
        dim_mat = mats.get(dim_map.get(neon_border, ""), mats["dark_glass"])
        dmat = mats["dark_glass"]

        if restaurant:
            def face_point(u,v):
                return _local_pt(width*u*(1 if axis=="Y" else -1),height*v,-hd-.027)
            _attach(lettering(col,name+"_ruby",tex_key,mats["neon_bat_ruby"],face_point,.007))
        offsets = [height*.030]
        if double_border:
            offsets.append(height*.062)
        has_dead_seg = (not is_hero) and ((hsh % 6) in (0, 2))
        has_dim_seg = (not is_hero) and ((hsh % 6) == 4)

        pin_segs = []
        boot_segs = []
        tube_idx = 0

        for idx, ins in enumerate(offsets):
            iw = max(0.08, hw - ins)
            ih = max(0.08, hh - ins)
            ic = max(0.0, chamf - ins * 0.5) if fstyle == "beveled" else 0.0
            rad = 0.0115 if idx == 0 else 0.0095
            standoff = hd + .008 + .012

            if ic > 0.04:
                loop_2d = [
                    (-iw + ic, -ih), (iw - ic, -ih), (iw, -ih + ic), (iw, ih - ic),
                    (iw - ic, ih), (-iw + ic, ih), (-iw, ih - ic), (-iw, -ih + ic),
                ]
            else:
                loop_2d = [(-iw, -ih), (iw, -ih), (iw, ih), (-iw, ih)]

            n_edges = len(loop_2d)
            # Single-sided neon border on hero_seafood (front -Y face ONLY; rear is corroded weathered steel!)
            side_signs = (-1.0,) if name == "hero_seafood" else (-1.0, 1.0)
            for side_i, sgn in enumerate(side_signs):
                s_off = sgn * standoff
                s_box = sgn * hd

                for ei in range(n_edges):
                    if idx and ei == 0:
                        continue
                    a2 = loop_2d[ei]
                    b2 = loop_2d[(ei + 1) % n_edges]
                    pa = Vector(_local_pt(a2[0], a2[1], s_off))
                    pb = Vector(_local_pt(b2[0], b2[1], s_off))
                    edge_v = pb - pa
                    elen = edge_v.length
                    if elen < 0.08:
                        continue
                    edir = edge_v / elen

                    # Break long edges into bent-glass tube sections with realistic 6-10mm electrode separation!
                    n_sub = 2 if (elen > 1.45 and idx == 0) else 1
                    gap_end = 0.014  # dark electrode return-bend separation at corners/junctions
                    for si in range(n_sub):
                        t0 = si / float(n_sub)
                        t1 = (si + 1) / float(n_sub)
                        q0 = pa + edir * (t0 * elen + gap_end)
                        q1 = pa + edir * (t1 * elen - gap_end)
                        if (q1 - q0).length < 0.05:
                            continue

                        # Determine if this individual bent-glass border section is dead or dimmed/flickering!
                        seg_mat = nmat
                        if idx == 0 and ei == 1 and si == n_sub - 1:
                            if has_dead_seg:
                                seg_mat = dmat
                            elif has_dim_seg:
                                seg_mat = dim_mat

                        ob_t = bkit.add_neon_tube_path(
                            nm(f"{name}_nb{tube_idx}"), col,
                            [(q0.x, q0.y, q0.z), (q1.x, q1.y, q1.z)],
                            radius=rad, mat=seg_mat, cyclic=False,
                        )
                        _attach(ob_t)
                        tube_idx += 1

                        # Matte-black rubber electrode boot caps at both tube ends (realistic 3-8mm electrode sleeves!)
                        boot_len = 0.022
                        boot_r = rad * 1.46
                        boot_segs.append((tuple(q0), tuple(q0 + edir * boot_len), boot_r))
                        boot_segs.append((tuple(q1 - edir * boot_len), tuple(q1), boot_r))

                        # Small dark wire-tie clip rings every ~35 cm along the tube run!
                        slen = (q1 - q0).length
                        n_clips = int(slen / 0.36)
                        for ci in range(1, n_clips + 1):
                            cp = q0 + edir * (ci * slen / (n_clips + 1))
                            boot_segs.append((tuple(cp - edir * 0.005), tuple(cp + edir * 0.005), rad * 1.30))

                    # Dark ceramic standoff pins anchoring tube perimeter back into weathered metal box
                    if idx == 0:
                        n_pins = max(2, int(elen / 0.68))
                        for ki in range(n_pins + 1):
                            tt = ki / float(n_pins)
                            uu = a2[0] + (b2[0] - a2[0]) * tt
                            vv = a2[1] + (b2[1] - a2[1]) * tt
                            pin_segs.append((_local_pt(uu, vv, s_box), _local_pt(uu, vv, s_off), 0.0065))

        if pin_segs:
            _attach(add_batched_beams(nm(f"{name}_pins"), col, pin_segs, mats["ceramic_pin"], sides=5))
        if boot_segs:
            _attach(add_batched_beams(nm(f"{name}_boots"), col, boot_segs, mats["rubber_boot"], sides=6))

        # Hero 海鮮酒家 / JENEY LOBSTER SEAFOOD: DENSER rusted dark angle-iron perimeter, diagonal trusses & sagging cables!
        if restaurant:
            lat_segs = []
            # Exposed proud rusted iron angle-frame perimeter, intermediate ribs & corner diagonal gusset braces
            for sgn_l in (-1.0, 1.0):
                so_l = sgn_l * (hd + 0.020)
                lat_segs.append((_local_pt(-hw - 0.04, -hh - 0.04, so_l), _local_pt(hw + 0.04, -hh - 0.04, so_l), 0.026))
                lat_segs.append((_local_pt(-hw - 0.04,  hh + 0.04, so_l), _local_pt(hw + 0.04,  hh + 0.04, so_l), 0.026))
                lat_segs.append((_local_pt(-hw - 0.04, -hh - 0.04, so_l), _local_pt(-hw - 0.04, hh + 0.04, so_l), 0.026))
                lat_segs.append((_local_pt( hw + 0.04, -hh - 0.04, so_l), _local_pt( hw + 0.04, hh + 0.04, so_l), 0.026))
                # Upper rusted steel roof truss rail & diagonal sway struts
                lat_segs.append((_local_pt(-hw - 0.08, hh + 0.24, so_l * 0.6), _local_pt(hw + 0.08, hh + 0.24, so_l * 0.6), 0.022))
                for k_l in range(1, 6):
                    uu_l = -hw + k_l * (width / 6.0)
                    lat_segs.append((_local_pt(uu_l, -hh, so_l * 0.75), _local_pt(uu_l, hh + 0.24, so_l * 0.75), 0.015))
                # Corrugated/ribbed dark rusted metal horizontal backing ribs & CJK/English neon tube standoffs + electrode boots!
                # (Strictly behind tubes — ZERO change to text, spacing, border geometry, or plumb orientation!)
                for k_h in range(1, 7):
                    vv_h = -hh + k_h * (height / 7.0)
                    lat_segs.append((_local_pt(-hw + 0.04, vv_h, sgn_l * (hd + 0.005)), _local_pt(hw - 0.04, vv_h, sgn_l * (hd + 0.005)), 0.0075))
                for k_p in range(1, 12):
                    uu_p = -hw * 0.90 + k_p * (width * 0.90 / 12.0)
                    for vv_p in (-hh * 0.56, -hh * 0.12, +hh * 0.24, +hh * 0.62):
                        lat_segs.append((_local_pt(uu_p, vv_p, sgn_l * hd), _local_pt(uu_p, vv_p, sgn_l * (hd + 0.024)), 0.0048))
                # Corner diagonal X-struts
                for sx_c in (-1.0, 1.0):
                    lat_segs.append((_local_pt(sx_c * hw, hh + 0.04, so_l), _local_pt(sx_c * (hw - 0.45), hh + 0.24, so_l * 0.6), 0.016))
                    lat_segs.append((_local_pt(sx_c * hw, -hh - 0.04, so_l), _local_pt(sx_c * (hw - 0.35), -hh - 0.28, so_l * 0.5), 0.018))
            _attach(add_batched_beams(nm(f"{name}_lattice"), col, lat_segs, mats["rust_truss"], sides=5))
            # Tiny black rubber electrode boots & glass standoff bushings directly behind the CJK & English tubes!
            sf_boots = []
            for k_b in range(1, 10):
                uu_b = -hw * 0.84 + k_b * (width * 0.84 / 10.0)
                for vv_b in (-hh * 0.48, +hh * 0.18, +hh * 0.58):
                    sf_boots.append((_local_pt(uu_b, vv_b, -(hd + 0.008)), _local_pt(uu_b, vv_b, -(hd + 0.023)), 0.0105))
                    sf_boots.append((_local_pt(uu_b - 0.018, vv_b, -(hd + 0.016)), _local_pt(uu_b + 0.018, vv_b, -(hd + 0.016)), 0.0075))
            _attach(add_batched_beams(nm(f"{name}_tube_boots"), col, sf_boots, mats["rubber_boot"], sides=6))
            # Sagging black HV power cables draping below & behind hero seafood sign!
            sf_cabs = []
            for ci_s, (u_a, u_b, sag_s) in enumerate(((-hw * 0.85, -hw * 0.15, 0.34), (-hw * 0.20, +hw * 0.55, 0.42), (+hw * 0.25, +hw * 0.90, 0.30))):
                pts_sc = [
                    _local_pt(u_a + (u_b - u_a) * (k / 6.0), -hh - 0.02 - sag_s * 4.0 * (k / 6.0) * (1.0 - k / 6.0), (hd + 0.03) * (1.0 if ci_s % 2 == 0 else -1.0))
                    for k in range(7)
                ]
                for k in range(len(pts_sc) - 1):
                    sf_cabs.append((pts_sc[k], pts_sc[k + 1], 0.013))
            _attach(add_batched_beams(nm(f"{name}_sfcables"), col, sf_cabs, mats["cable_black"], sides=5))

    # 3. Optional 3D under-box white fluorescent batten tube
    if under_batten:
        blen = min(width * 0.60, 1.30)
        bz = -hh - 0.065
        if axis == "Y":
            _attach(fast_box(nm(f"{name}_bat_h"), col, -blen * 0.5, blen * 0.5, -0.042, 0.042, bz + 0.02, bz + 0.06, mats["dark_metal"]))
            _attach(add_beam(nm(f"{name}_bat_t"), col, (-blen * 0.46, 0.0, bz), (blen * 0.46, 0.0, bz), radius=0.016, mat=mats["batten_white"], sides=8))
        else:
            _attach(fast_box(nm(f"{name}_bat_h"), col, -0.042, 0.042, -blen * 0.5, blen * 0.5, bz + 0.02, bz + 0.06, mats["dark_metal"]))
            _attach(add_beam(nm(f"{name}_bat_t"), col, (0.0, -blen * 0.46, bz), (0.0, blen * 0.46, bz), radius=0.016, mat=mats["batten_white"], sides=8))

    # 4. Real 3D Cantilevered Rusted Steel Truss Rigging + Exposed Transformer Box & Looped HV Conduit Cables!
    if anchor_wall is not None:
        w_axis, w_coord = anchor_wall
        truss_segs = []
        cable_segs = []
        r_main, r_brace, r_rod = 0.036, 0.022, 0.016

        def _wpt(lx, ly, lz):
            v = M_root @ Vector((lx, ly, lz))
            return (v.x, v.y, v.z)

        if w_axis == "Y":
            sgn = 1.0 if w_coord > cy else -1.0
            if axis == "Y":
                p_tl = _wpt(-hw * 0.72, sgn * hd, +hh * 0.76)
                p_bl = _wpt(-hw * 0.72, sgn * hd, -hh * 0.76)
                p_tr = _wpt(+hw * 0.72, sgn * hd, +hh * 0.76)
                p_br = _wpt(+hw * 0.72, sgn * hd, -hh * 0.76)
                span = abs(w_coord - (p_tl[1] + p_tr[1]) * 0.5)
                if span > 0.15:
                    for p_t, p_b in ((p_tl, p_bl), (p_tr, p_br)):
                        w_t = (p_t[0], w_coord, p_t[2])
                        w_b = (p_b[0], w_coord, p_b[2])
                        truss_segs.append((p_t, w_t, r_main))
                        truss_segs.append((p_b, w_b, r_main))
                        truss_segs.append(((p_t[0], w_coord - sgn * 0.03, p_b[2] - 0.35), (p_t[0], w_coord - sgn * 0.03, p_t[2] + 0.65), r_main * 1.4))
                        truss_segs.append((p_t, (p_t[0], w_coord, p_t[2] + min(1.8, span * 0.55)), r_rod))
                        n_bays = max(2, int(span / 1.15))
                        for bi in range(n_bays):
                            ta, tb = bi / float(n_bays), (bi + 1) / float(n_bays)
                            pa_t = tuple(Vector(p_t).lerp(Vector(w_t), ta))
                            pb_t = tuple(Vector(p_t).lerp(Vector(w_t), tb))
                            pa_b = tuple(Vector(p_b).lerp(Vector(w_b), ta))
                            pb_b = tuple(Vector(p_b).lerp(Vector(w_b), tb))
                            truss_segs.append((pa_b, pa_t, r_brace))
                            truss_segs.append((pa_b, pb_t, r_brace) if bi % 2 == 0 else (pa_t, pb_b, r_brace))
                    # Mid-span cross-X bracing
                    m_tl = tuple(Vector(p_tl).lerp(Vector((p_tl[0], w_coord, p_tl[2])), 0.5))
                    m_bl = tuple(Vector(p_bl).lerp(Vector((p_bl[0], w_coord, p_bl[2])), 0.5))
                    m_tr = tuple(Vector(p_tr).lerp(Vector((p_tr[0], w_coord, p_tr[2])), 0.5))
                    m_br = tuple(Vector(p_br).lerp(Vector((p_br[0], w_coord, p_br[2])), 0.5))
                    truss_segs.append((m_tl, m_br, r_brace))
                    truss_segs.append((m_bl, m_tr, r_brace))

                    # Exposed electrical step-up transformer box + looping black HV conduit cables!
                    if (hsh % 2 == 0) or is_hero:
                        tx = (p_tl[0] + p_tr[0]) * 0.5 + srng.uniform(-0.22, 0.22)
                        ty = (p_tl[1] + w_coord) * 0.5
                        tz = (p_tl[2] + p_tr[2]) * 0.5 + 0.09
                        fast_box(nm(f"{name}_xfmr"), col, tx - 0.14, tx + 0.14, ty - 0.10, ty + 0.10, tz - 0.08, tz + 0.10, mats["dark_metal"])
                        # Looping HV cables from transformer into sign top & back to wall
                        c_pts1 = [
                            (tx - 0.10, ty, tz),
                            (tx - 0.25, (ty + p_tl[1]) * 0.5, tz - 0.22),
                            _wpt(-hw * 0.35, 0.0, hh - 0.04),
                        ]
                        c_pts2 = [
                            (tx + 0.10, ty, tz),
                            (tx + 0.22, (ty + w_coord) * 0.5, tz - 0.26),
                            (tx + 0.15, w_coord, tz - 0.05),
                        ]
                        for c_pts in (c_pts1, c_pts2):
                            for ci in range(len(c_pts) - 1):
                                cable_segs.append((c_pts[ci], c_pts[ci + 1], 0.011))
            else:
                # axis == "X" projecting out from Y wall (Shot 05 corridor signs!)
                y_inner_l = sgn * hw
                y_outer_l = -sgn * hw
                for xoff in (-hd - 0.03, hd + 0.03):
                    p_ot = _wpt(xoff, y_outer_l, +hh + 0.04)
                    p_ob = _wpt(xoff, y_outer_l, -hh - 0.04)
                    w_t = (cx + xoff, w_coord, cz + hh + 0.04)
                    w_b = (cx + xoff, w_coord, cz - hh - 0.04)
                    truss_segs.append((w_t, p_ot, r_main))
                    truss_segs.append((w_b, p_ob, r_main))
                    p_mid_t = _wpt(xoff, 0.0, +hh + 0.04)
                    truss_segs.append((p_ot, (cx + xoff, w_coord, cz + hh + min(2.2, abs(w_coord - p_ot[1]) * 0.45)), r_rod))
                    truss_segs.append((p_mid_t, (cx + xoff, w_coord, cz + hh + min(1.5, abs(w_coord - cy) * 0.45)), r_rod))
                # Diagonal lateral stabilizer struts to wall
                p_ml_t = _wpt(-hd, 0.0, +hh + 0.04)
                p_mr_t = _wpt(+hd, 0.0, +hh + 0.04)
                p_ml_b = _wpt(-hd, 0.0, -hh - 0.04)
                p_mr_b = _wpt(+hd, 0.0, -hh - 0.04)
                truss_segs.append(((cx - 0.72, w_coord, cz + hh + 0.04), p_ml_t, r_brace))
                truss_segs.append(((cx + 0.72, w_coord, cz + hh + 0.04), p_mr_t, r_brace))
                truss_segs.append(((cx - 0.72, w_coord, cz - hh - 0.04), p_ml_b, r_brace))
                truss_segs.append(((cx + 0.72, w_coord, cz - hh - 0.04), p_mr_b, r_brace))
                p_in_t = _wpt(0.0, y_inner_l, +hh + 0.04)
                p_in_b = _wpt(0.0, y_inner_l, -hh - 0.04)
                gap = abs(w_coord - p_in_t[1])
                if gap > 0.25:
                    n_bays = max(1, int(gap / 1.0))
                    w_ct = (cx, w_coord, cz + hh + 0.04)
                    w_cb = (cx, w_coord, cz - hh - 0.04)
                    for bi in range(n_bays):
                        ta, tb = bi / float(n_bays), (bi + 1) / float(n_bays)
                        pa_t = tuple(Vector(p_in_t).lerp(Vector(w_ct), ta))
                        pb_t = tuple(Vector(p_in_t).lerp(Vector(w_ct), tb))
                        pa_b = tuple(Vector(p_in_b).lerp(Vector(w_cb), ta))
                        truss_segs.append((pa_b, pa_t, r_brace))
                        truss_segs.append((pa_b, pb_t, r_brace))

                # Exposed electrical transformer box & dangling conduit loop on corridor truss
                if (hsh % 2 == 0) or is_hero:
                    ty = (p_in_t[1] + w_coord) * 0.5
                    tz = cz + hh + 0.14
                    fast_box(nm(f"{name}_xfmr"), col, cx - 0.11, cx + 0.11, ty - 0.13, ty + 0.13, tz - 0.08, tz + 0.09, mats["dark_metal"])
                    c_loop = [
                        (cx, ty, tz),
                        (cx + 0.08, (ty + p_in_t[1]) * 0.5, tz - 0.24),
                        _wpt(0.0, y_inner_l * 0.5, hh - 0.02),
                    ]
                    for ci in range(len(c_loop) - 1):
                        cable_segs.append((c_loop[ci], c_loop[ci + 1], 0.011))

        elif w_axis == "X":
            sgn = 1.0 if w_coord > cx else -1.0
            x_outer_l = -sgn * hw
            for yoff in (-hd - 0.02, hd + 0.02):
                p_ot = _wpt(x_outer_l, yoff, +hh + 0.03)
                p_ob = _wpt(x_outer_l, yoff, -hh - 0.03)
                truss_segs.append(((w_coord, cy + yoff, cz + hh + 0.03), p_ot, r_main * 0.85))
                truss_segs.append(((w_coord, cy + yoff, cz - hh - 0.03), p_ob, r_main * 0.85))
                truss_segs.append((p_ot, (w_coord, cy + yoff, cz + hh + 0.85), r_rod))
            truss_segs.append(((w_coord, cy - 0.55, cz + hh + 0.03), _wpt(0.0, -hd, hh + 0.03), r_brace * 0.85))
            truss_segs.append(((w_coord, cy + 0.55, cz + hh + 0.03), _wpt(0.0, +hd, hh + 0.03), r_brace * 0.85))
            # Alley sign conduit cable drooping back to wall
            cable_segs.append((_wpt(-sgn * hw * 0.35, 0.0, hh), ((cx + w_coord) * 0.5, cy, cz + hh - 0.26), 0.010))
            cable_segs.append((((cx + w_coord) * 0.5, cy, cz + hh - 0.26), (w_coord, cy, cz + hh + 0.05), 0.010))

        if truss_segs:
            add_batched_beams(nm(f"{name}_truss"), col, truss_segs, mats["rust_truss"], sides=6)
        if cable_segs:
            add_batched_beams(nm(f"{name}_cab"), col, cable_segs, mats["cable_black"], sides=5)


# ---------------------------------------------------------------------------
# HERO 3D SCULPTED PAWN SHOP EMBLEM (Ref 03 Exact Match!):
#   Upper Tier: Hammered Metallic-Gold Circular Coin Medallion (with square hole)
#               overlaid with glowing Red-Orange 3D Neon Bat Silhouette (蝙蝠)
#   Lower Tier: Sculpted Double-Green Neon Gourd Outline (葫蘆) containing
#               bright Red-Orange Hollow-Tube Neon '押'!
# ---------------------------------------------------------------------------
def build_pawn_emblem(name, col, mats, center, axis="Y", scale=1.0, style="jade_hero", anchor_pt=None):
    cx, cy, cz = center
    s = scale
    depth = 0.22 * s
    hd = depth * 0.5
    # Enlarged hammered antique bronze-gold coin medallion (r_coin=0.74 vs old 0.62 -> +24-34% screen diameter!)
    # paired cleanly above the compact glowing double-green gourd so BOTH fit unclipped in Shots 01, 03, 04!
    coin_v = +0.46
    gourd_v = -0.68
    r_coin = 0.74

    def to_world(u, v, w_off):
        if axis == "Y":
            return (cx + u * s, cy + w_off, cz + v * s)
        return (cx + w_off, cy - u * s, cz + v * s)

    pin_segs = []
    boot_segs = []

    # =====================================================================
    # 1. UPPER TIER: HAMMERED ANTIQUE BRONZE-GOLD COIN MEDALLION + BOLD RED BAT
    # =====================================================================
    # Closed annulus. Rays from the little cash coin centre meet a crisp dark square
    # bore on the inside and the circular medallion on the outside.
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n = 96
    hole_z = -.28*r_coin
    rings = []
    for side in (-1,1):
        inner,outer = [],[]
        for i in range(n):
            a = 2*math.pi*i/n
            dx,dz = math.cos(a),math.sin(a)
            near = .115*r_coin/max(abs(dx),abs(dz))
            far = math.sqrt(r_coin**2-hole_z**2*dx**2)-hole_z*dz
            for ring,dist in ((inner,near),(outer,far)):
                ring.append(bm.verts.new(to_world(dist*dx,coin_v+hole_z+dist*dz,side*hd)))
        rings.append((inner,outer))
        for i in range(n):
            j = (i+1)%n
            f = bm.faces.new((inner[i],outer[i],outer[j],inner[j]))
            for loop in f.loops:
                x,y,z = loop.vert.co
                dx = x-cx if axis=="Y" else cy-y
                loop[uv].uv = (.5-side*dx/(2*r_coin*s),.5+((z-cz)/s-coin_v)/(2*r_coin))
    for k in range(2):
        a,b = rings[0][k],rings[1][k]
        for i in range(n):
            j = (i+1)%n
            bm.faces.new((a[i],b[i],b[j],a[j])).material_index = 1
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    me = bpy.data.meshes.new(nm(name+"_coin_m"))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mats["pawn_gold_coin"])
    me.materials.append(mats["sign_casing_rust"])
    col.objects.link(bpy.data.objects.new(nm(name+"_coin"),me))
    brass = bkit.make_simple_pbr(nm("pawn_coin_brass"),(.54,.33,.085),rough=.24,metallic=.92,reuse=True)
    dark_bore = bkit.make_simple_pbr(nm("pawn_coin_bore_dark"),(.015,.011,.008),rough=.68,metallic=.45,reuse=True)
    for side_sgn,sfx in ((-1,"f"),(1,"b")):
        relief = lettering(col,name+"_relief_"+sfx,"pawn_relief",brass,
                            lambda u,v:(-side_sgn*u*2*r_coin*s,v*2*r_coin*s,0),.0018,True)
        relief.rotation_euler = (math.pi/2,0,0 if axis=="Y" else -math.pi/2)
        relief.location = to_world(0,coin_v,side_sgn*(hd+.008))
        for k,(offset,rad,thick) in enumerate(((0,.942,.016),(0,.870,.008),(hole_z,.375,.011))):
            pts = [to_world(rad*r_coin*math.cos(math.tau*i/80),
                   coin_v+offset+rad*r_coin*math.sin(math.tau*i/80),side_sgn*(hd+.005)) for i in range(80)]
            bkit.add_neon_tube_path(nm(f"{name}_bezel_{sfx}_{k}"),col,pts,radius=thick,mat=brass,cyclic=True)
        bore = .130*r_coin
        pts = [to_world(u,coin_v+hole_z+v,side_sgn*(hd+.007))
               for u,v in ((-bore,-bore),(bore,-bore),(bore,bore),(-bore,bore))]
        bkit.add_neon_tube_path(nm(f"{name}_bore_{sfx}"),col,pts,radius=.012,mat=brass,cyclic=True)
        bore_in = .106*r_coin
        pts_in = [to_world(u,coin_v+hole_z+v,side_sgn*(hd-.004))
                  for u,v in ((-bore_in,-bore_in),(bore_in,-bore_in),(bore_in,bore_in),(-bore_in,bore_in))]
        bkit.add_neon_tube_path(nm(f"{name}_bore_in_{sfx}"),col,pts_in,radius=.009,mat=dark_bore,cyclic=True)

        # Subtle antique-gold rim highlight tube framing the hammered bronze coin (never overpowers bat!)
        w_off = side_sgn * (hd + 0.024)
        for arc_i, (a_start, a_end) in enumerate(((100.0, 266.0), (274.0, 440.0))):
            n_a = 24
            pts = [
                to_world(math.cos(math.radians(a_start + k * ((a_end - a_start) / (n_a - 1)))) * (r_coin + 0.018),
                         coin_v + math.sin(math.radians(a_start + k * ((a_end - a_start) / (n_a - 1)))) * (r_coin + 0.018),
                         w_off)
                for k in range(n_a)
            ]
            bkit.add_neon_tube_path(nm(f"{name}_cring_{sfx}_{arc_i}"), col, pts, radius=0.0075 * s, mat=mats["neon_gold_coinrim"], cyclic=False)
            for p_end, p_nb in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                dv = (Vector(p_nb) - Vector(p_end)).normalized()
                boot_segs.append((p_end, tuple(Vector(p_end) + dv * (0.016 * s)), 0.013 * s))

    # BOLD, UNMISTAKABLY READABLE WINGED BAT NEON SILHOUETTE (thick glowing crimson-red tubes + pointed ears + scalloped wingtips!)
    # Wide sweeping wingspan across 88% of coin diameter on dark standoffs proud over dark bronze coin (Gold 03!)
    bat_ctrl_half = [
        (0.00,  coin_v + 0.34),  # head crown between pointed ears
        (0.042, coin_v + 0.38),
        (0.088, coin_v + 0.50),  # tall sharp pointed bat ear tip!
        (0.125, coin_v + 0.35),  # outer ear base
        (0.24,  coin_v + 0.44),  # sweeping upper wing shoulder arch
        (0.45,  coin_v + 0.49),  # bold wing elbow peak
        (0.65,  coin_v + 0.36),  # wide outer wingtip reaching near coin rim!
        (0.71,  coin_v + 0.24),  # crisp pointed outer tip
        (0.58,  coin_v + 0.21),  # 1st scalloped arch
        (0.50,  coin_v + 0.09),  # 1st sharp scallop cusp
        (0.40,  coin_v + 0.20),  # 2nd scalloped arch
        (0.30,  coin_v + 0.08),  # 2nd sharp scallop cusp
        (0.20,  coin_v + 0.19),  # 3rd inner wing arch
        (0.11,  coin_v + 0.07),  # inner wing clasp beside torso
        (0.045, coin_v + 0.11),
        (0.00,  coin_v + 0.01),  # crisp lower bat body/tail tip cleanly above cash coin!
    ]
    bat_ctrl = bat_ctrl_half + [(-u, v) for u, v in reversed(bat_ctrl_half[1:-1])]
    bat_smooth = _catmull_rom_closed(bat_ctrl, sub=3)
    n_b = len(bat_smooth)
    half_n = n_b // 2

    # Subtle inner scalloped wing-finger neon rib strokes (signature Gold 03 bat detail!)
    wing_rib_r1 = [(0.16, coin_v + 0.30), (0.34, coin_v + 0.36), (0.50, coin_v + 0.13)]
    wing_rib_r2 = [(0.15, coin_v + 0.26), (0.28, coin_v + 0.28), (0.31, coin_v + 0.11)]

    for side_sgn, sfx in ((-1.0, "f"), (1.0, "b")):
        w_off = side_sgn * (hd + 0.070)
        w_box = side_sgn * hd
        left_arc = [to_world(u, v, w_off) for (u, v) in bat_smooth[1:half_n]]
        right_arc = [to_world(u, v, w_off) for (u, v) in bat_smooth[half_n + 1:]]
        for ai, arc_pts in enumerate((left_arc, right_arc)):
            if len(arc_pts) > 2:
                bkit.add_neon_tube_path(nm(f"{name}_bat_{sfx}_{ai}"), col, arc_pts, radius=0.0195 * s, mat=mats["neon_bat_ruby"], cyclic=False)
                for p_end, p_nb in ((arc_pts[0], arc_pts[1]), (arc_pts[-1], arc_pts[-2])):
                    dv = (Vector(p_nb) - Vector(p_end)).normalized()
                    boot_segs.append((p_end, tuple(Vector(p_end) + dv * (0.020 * s)), 0.025 * s))
        # Inner crimson wing-rib neon highlights on front face
        if side_sgn < 0:
            for ri_b, rib_2d in enumerate((wing_rib_r1, wing_rib_r2)):
                for sgn_u in (-1.0, +1.0):
                    rpts = [to_world(sgn_u * u, v, w_off - 0.004) for (u, v) in rib_2d]
                    bkit.add_neon_tube_path(nm(f"{name}_batrib_{sfx}_{ri_b}_{int(sgn_u+1)}"), col, rpts, radius=0.0105 * s, mat=mats["neon_ruby_lo"], cyclic=False)
        for k in range(0, n_b, 6):
            uu, vv = bat_smooth[k]
            pin_segs.append((to_world(uu, vv, w_box), to_world(uu, vv, w_off), 0.0070 * s))

    # Grazing warm antique-gold specular catchlight ONLY (NO red point light washing bronze coin into a red disc!)
    spot_dir = (math.radians(82.0), math.radians(-18.0), 0.0) if axis == "Y" else (0.0, math.radians(-82.0), 0.0)
    sp_o = add_helper_light(
        nm(f"{name}_bat_wash"), col, "SPOT",
        to_world(-0.34, coin_v + 0.12, -(hd + 0.68)), (1.00, 0.76, 0.34), 2.8, size=0.18,
        rot=spot_dir, spot_deg=54.0,
    )
    sp_o.visible_glossy = True
    add_helper_light(
        nm(f"{name}_bat_wash_b"), col, "POINT",
        to_world(+0.22, coin_v + 0.14, +(hd + 0.38)), (1.00, 0.72, 0.30), 1.4, size=0.18,
    )

    # =====================================================================
    # 2. LOWER TIER: SCULPTED DOUBLE-GREEN NEON GOURD CONTAINING RED '押'!
    # =====================================================================
    # Compact authentic HK scalloped gourd silhouette tightly paired below the enlarged bronze bat-coin!
    g_sc = 0.88
    gourd_ctrl_half = [
        (0.00, gourd_v + 0.72 * g_sc),  # top finial crown
        (0.14, gourd_v + 0.69 * g_sc),  # top knob bulge
        (0.17, gourd_v + 0.58 * g_sc),  # top knob lower curve
        (0.14, gourd_v + 0.46 * g_sc),  # pinched gourd neck
        (0.32, gourd_v + 0.41 * g_sc),  # upper shoulder flaring out
        (0.54, gourd_v + 0.37 * g_sc),  # upper-side scallop lobe
        (0.68, gourd_v + 0.22 * g_sc),  # wide upper belly
        (0.64, gourd_v + 0.03 * g_sc),  # subtle waist indentation
        (0.60, gourd_v - 0.18 * g_sc),  # lower belly lobe
        (0.46, gourd_v - 0.42 * g_sc),  # bottom curve
        (0.24, gourd_v - 0.56 * g_sc),
        (0.00, gourd_v - 0.60 * g_sc),  # bottom center
    ]
    gourd_ctrl = gourd_ctrl_half + [(-u, v) for u, v in reversed(gourd_ctrl_half[1:-1])]
    gourd_smooth = _catmull_rom_closed(gourd_ctrl, sub=3)
    gourd_inner = _poly_inset_2d(gourd_smooth, dist=0.068)
    n_g = len(gourd_smooth)
    half_g = n_g // 2

    # Dark rusted metal gourd casing backing
    bm_g = bmesh.new()
    vf_g = [bm_g.verts.new(to_world(u, v, -hd * 0.72)) for (u, v) in gourd_smooth]
    vb_g = [bm_g.verts.new(to_world(u, v, +hd * 0.72)) for (u, v) in gourd_smooth]
    bm_g.faces.new(vf_g)
    bm_g.faces.new(list(reversed(vb_g)))
    for i in range(n_g):
        j = (i + 1) % n_g
        bm_g.faces.new((vf_g[i], vf_g[j], vb_g[j], vb_g[i]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    me_g = bpy.data.meshes.new(nm(f"{name}_gourd_case_m"))
    bm_g.to_mesh(me_g)
    bm_g.free()
    me_g.materials.append(mats["sign_casing"])
    col.objects.link(bpy.data.objects.new(nm(f"{name}_gourd_case"), me_g))

    # Bright Red-Orange Hollow Neon '押' face mounted cleanly inside the gourd on both sides!
    lettering(col,name+"_ruby_ya","pawn_ya",mats["neon_bat_ruby"],
              lambda u,v:to_world(1.18*u,gourd_v-.02+1.18*v,-hd*.72-.036),.0105*s)
    ya_mat = make_sign_face_mat("hk_pawn_gourd_ya", emit_strength=4.2, is_lightbox=False)
    for side_sgn, sfx in ((-1.0, "f"), (1.0, "b")):
        bm_yf = bmesh.new()
        w_f = side_sgn * (hd * 0.72 + 0.008)
        vs_y = [bm_yf.verts.new(to_world(u, v, w_f)) for (u, v) in gourd_inner]
        face_y = bm_yf.faces.new(vs_y if side_sgn < 0 else list(reversed(vs_y)))
        uv_y = bm_yf.loops.layers.uv.new("UVMap")
        span_u = 1.18 * s
        span_v = 1.18 * s
        for lp in face_y.loops:
            p = lp.vert.co
            u_val = ((-side_sgn) * (p.x - cx)) if axis == "Y" else (side_sgn * (p.y - cy))
            v_val = p.z - (cz + (gourd_v - 0.02) * s)
            lp[uv_y].uv = (u_val / span_u + 0.5, v_val / span_v + 0.5)
        me_y = bpy.data.meshes.new(nm(f"{name}_gya_{sfx}_m"))
        bm_yf.to_mesh(me_y)
        bm_yf.free()
        me_y.materials.append(ya_mat)
        col.objects.link(bpy.data.objects.new(nm(f"{name}_gya_{sfx}"), me_y))

        # Double-Green 3D Bent-Glass Neon Gourd Outline Tubing (outer + inner!)
        w_off = side_sgn * (hd * 0.72 + 0.044)
        w_box = side_sgn * (hd * 0.72)
        for ring_i, (pts_2d, rad, nmat) in enumerate((
            (gourd_smooth, 0.0135 * s, mats["neon_jade"]),
            (gourd_inner,  0.0095 * s, mats["neon_jade_lo"]),
        )):
            ng_r = len(pts_2d)
            hg_r = ng_r // 2
            a1 = [to_world(u, v, w_off) for (u, v) in pts_2d[1:hg_r]]
            a2 = [to_world(u, v, w_off) for (u, v) in pts_2d[hg_r + 1:]]
            for ai, arc_pts in enumerate((a1, a2)):
                if len(arc_pts) > 2:
                    bkit.add_neon_tube_path(nm(f"{name}_gourd_{ring_i}_{sfx}_{ai}"), col, arc_pts, radius=rad, mat=nmat, cyclic=False)
                    for p_end, p_nb in ((arc_pts[0], arc_pts[1]), (arc_pts[-1], arc_pts[-2])):
                        dv = (Vector(p_nb) - Vector(p_end)).normalized()
                        boot_segs.append((p_end, tuple(Vector(p_end) + dv * (0.018 * s)), rad * 1.48))
        for k in range(0, n_g, 7):
            uu, vv = gourd_smooth[k]
            pin_segs.append((to_world(uu, vv, w_box), to_world(uu, vv, w_off), 0.0055 * s))

    if pin_segs:
        add_batched_beams(nm(f"{name}_pins"), col, pin_segs, mats["dark_metal"], sides=5)
    if boot_segs:
        add_batched_beams(nm(f"{name}_boots"), col, boot_segs, mats["rubber_boot"], sides=6)

    # Dark corroded iron rigging linking upper gold coin & lower green gourd + cantilever truss to wall!
    link_segs = [
        (to_world(-0.14, gourd_v + 0.56, 0.0), to_world(-0.18, coin_v - 0.65, 0.0), 0.024 * s),
        (to_world(+0.14, gourd_v + 0.56, 0.0), to_world(+0.18, coin_v - 0.65, 0.0), 0.024 * s),
    ]
    if anchor_pt is not None:
        ax, ay, az = anchor_pt
        link_segs.extend([
            ((cx, cy, cz + (coin_v + 0.45) * s), (ax, ay, az + 1.15 * s), 0.032),
            ((cx, cy, cz + (coin_v - 0.45) * s), (ax, ay, az + 0.35 * s), 0.030),
            ((cx, cy, cz + (gourd_v + 0.25) * s), (ax, ay, az - 0.55 * s), 0.030),
            ((cx, cy, cz + (gourd_v - 0.52) * s), (ax, ay, az - 1.25 * s), 0.032),
            ((cx, cy, cz + (coin_v + 0.45) * s), (ax, ay, az + 2.35 * s), 0.016),
            ((cx, cy, cz + (gourd_v - 0.52) * s), (ax, ay, az + 0.35 * s), 0.020),
            ((cx, cy, cz + (coin_v + 0.45) * s), (ax, ay, az - 0.55 * s), 0.020),
        ])
        mx, my, mz = (cx + ax) * 0.5, (cy + ay) * 0.5, cz + 0.85 * s
        fast_box(nm(f"{name}_xfmr"), col, mx - 0.14, mx + 0.14, my - 0.12, my + 0.12, mz - 0.09, mz + 0.10, mats["dark_metal"])
        cab_pts = [
            ((mx, my, mz), ((mx + cx) * 0.5, (my + cy) * 0.5, mz - 0.28), 0.011),
            (((mx + cx) * 0.5, (my + cy) * 0.5, mz - 0.28), (cx, cy, cz + 0.45 * s), 0.011),
            ((mx, my, mz), ((mx + ax) * 0.5, (my + ay) * 0.5, mz - 0.24), 0.011),
            (((mx + ax) * 0.5, (my + ay) * 0.5, mz - 0.24), (ax, ay, az + 0.48 * s), 0.011),
        ]
        add_batched_beams(nm(f"{name}_cab"), col, cab_pts, mats["cable_black"], sides=5)
    add_batched_beams(nm(f"{name}_truss"), col, link_segs, mats["rust_truss"], sides=6)


def build_alley_red_neon_bat(name, col, mats, center, scale=1.0, anchor_left=None, anchor_right=None):
    """Iconic standalone glowing red-orange 3D neon bat silhouette directly left of the green '押'
    above the central alley (matching Gold 01 & Gold 04!). Mounted on open rusted dark angle-iron rigging."""
    cx, cy, cz = center
    s = scale

    def to_w(u, v, y_off=0.0):
        return (cx + u * s, cy + y_off, cz + v * s)

    bat_ctrl_half = [
        (0.00, +0.16),
        (0.04, +0.20),
        (0.075, +0.28),   # pointed ear tip
        (0.11, +0.18),
        (0.24, +0.25),    # sweeping upper wing arch
        (0.46, +0.30),
        (0.68, +0.20),    # outer wingtip
        (0.58, +0.04),
        (0.48, -0.05),    # 1st scallop cusp
        (0.38, +0.02),
        (0.30, -0.07),    # 2nd scallop cusp
        (0.20, +0.00),
        (0.12, -0.09),    # inner clasp
        (0.05, -0.05),
        (0.00, -0.13),    # lower bat torso tip
    ]
    bat_ctrl = bat_ctrl_half + [(-u, v) for u, v in reversed(bat_ctrl_half[1:-1])]
    bat_smooth = _catmull_rom_closed(bat_ctrl, sub=3)
    n_b = len(bat_smooth)
    half_n = n_b // 2

    boot_segs = []
    rig_segs = []
    # Dual front/back vivid red-orange 3D bent-glass neon bat tubes (radius 13mm) + inner wing ribs
    for side_sgn, sfx in ((-1.0, "f"), (1.0, "b")):
        y_off = side_sgn * 0.032
        left_arc = [to_w(u, v, y_off) for (u, v) in bat_smooth[1:half_n]]
        right_arc = [to_w(u, v, y_off) for (u, v) in bat_smooth[half_n + 1:]]
        for ai, arc_pts in enumerate((left_arc, right_arc)):
            if len(arc_pts) > 2:
                bkit.add_neon_tube_path(nm(f"{name}_tube_{sfx}_{ai}"), col, arc_pts, radius=0.0135 * s, mat=mats["neon_bat_ruby"], cyclic=False)
                for p_end, p_nb in ((arc_pts[0], arc_pts[1]), (arc_pts[-1], arc_pts[-2])):
                    dv = (Vector(p_nb) - Vector(p_end)).normalized()
                    boot_segs.append((p_end, tuple(Vector(p_end) + dv * (0.018 * s)), 0.018 * s))
        for s_u in (-1.0, 1.0):
            rib = [to_w(s_u * 0.16, +0.11, y_off), to_w(s_u * 0.38, +0.16, y_off), to_w(s_u * 0.56, +0.12, y_off)]
            bkit.add_neon_tube_path(nm(f"{name}_rib_{sfx}_{int(s_u+2)}"), col, rib, radius=0.0085 * s, mat=mats["neon_bat_ruby"], cyclic=False)

    # Open rusted iron spider-frame rigging holding the neon bat suspended over the alley mouth!
    rig_segs.extend([
        (to_w(-0.72, +0.26, 0.0), to_w(+0.72, +0.26, 0.0), 0.016),
        (to_w(-0.56, -0.10, 0.0), to_w(+0.56, -0.10, 0.0), 0.014),
        (to_w(0.0, -0.14, 0.0), to_w(0.0, +0.28, 0.0), 0.014),
        (to_w(-0.42, -0.06, 0.0), to_w(-0.42, +0.26, 0.0), 0.011),
        (to_w(+0.42, -0.06, 0.0), to_w(+0.42, +0.26, 0.0), 0.011),
    ])
    if anchor_left is not None:
        alx, aly, alz = anchor_left
        rig_segs.extend([
            (to_w(-0.66, +0.24, 0.0), (alx, aly, alz + 0.25), 0.022),
            (to_w(-0.54, -0.08, 0.0), (alx, aly, alz - 0.15), 0.020),
            (to_w(-0.66, +0.24, 0.0), (alx, aly, alz + 0.95), 0.014),
        ])
    if anchor_right is not None:
        arx, ary, arz = anchor_right
        rig_segs.extend([
            (to_w(+0.66, +0.24, 0.0), (arx, ary, arz + 0.22), 0.018),
            (to_w(+0.54, -0.08, 0.0), (arx, ary, arz - 0.12), 0.018),
        ])
    if boot_segs:
        add_batched_beams(nm(f"{name}_boots"), col, boot_segs, mats["rubber_boot"], sides=6)
    if rig_segs:
        add_batched_beams(nm(f"{name}_rig"), col, rig_segs, mats["rust_truss"], sides=5)


# ---------------------------------------------------------------------------
# TONG LAU UPPER FACADE BUILDER
# ---------------------------------------------------------------------------
def load_ac_template():
    """Load weathered rusted AC template and build 4 distinct corroded/grimed material variants
    (dark rust, grimy charcoal-olive, dirty yellowed-beige, stained muted off-white — ZERO pristine white boxes!)."""
    d = os.path.join(bkit.ASSETS_PH, "exterior_aircon_unit")
    if not os.path.isdir(d):
        return []
    blends = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".blend")]
    if not blends:
        return []
    with bpy.data.libraries.load(blends[0], link=False) as (src, dst):
        rusted = [n for n in src.objects if "rusted" in n.lower()]
        dst.objects = rusted if rusted else [src.objects[0]]
    base_meshes = []
    for o in dst.objects:
        if o is None or o.type != "MESH" or o.data is None:
            continue
        o.data.name = nm(f"ac_ph_{o.data.name}")
        base_meshes.append((o.data, o.matrix_local.copy()))
        bpy.data.objects.remove(o, do_unlink=True)
    if not base_meshes:
        return []

    # Build 4 varied weathered AC casing variants so Shot 03/04 upper facades NEVER show modular white-box clones!
    variant_tints = [
        ("corroded", (0.28, 0.22, 0.17), 0.72),  # dark heavily corroded rust-grimed unit
        ("charcoal", (0.22, 0.24, 0.21), 0.68),  # dark weathered olive-charcoal unit
        ("yellowed", (0.48, 0.43, 0.34), 0.64),  # aged rain-stained dirty beige unit
        ("grimy",    (0.54, 0.52, 0.48), 0.58),  # dusty rain-grimed muted off-white unit
    ]
    variants = []
    for vi, (vtag, tint, rough_add) in enumerate(variant_tints):
        v_list = []
        for mi, (me_src, mloc) in enumerate(base_meshes):
            me_v = me_src.copy()
            me_v.name = nm(f"ac_var_{vtag}_{mi}")
            for si in range(len(me_v.materials)):
                m_src = me_v.materials[si]
                if m_src is None:
                    continue
                m_new = m_src.copy()
                m_new.name = nm(f"ac_mat_{vtag}_{mi}_{si}")
                if m_new.node_tree:
                    nt_a = m_new.node_tree
                    bsdf_a = next((n for n in nt_a.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf_a:
                        bc_in = bsdf_a.inputs["Base Color"]
                        if bc_in.links:
                            src_s = bc_in.links[0].from_socket
                            nt_a.links.remove(bc_in.links[0])
                            mx_a = nt_a.nodes.new("ShaderNodeMix")
                            mx_a.data_type = "RGBA"
                            mx_a.blend_type = "MULTIPLY"
                            mx_a.inputs["Factor"].default_value = 1.0
                            mx_a.inputs[7].default_value = (*tint, 1.0)
                            nt_a.links.new(src_s, mx_a.inputs[6])
                            nt_a.links.new(mx_a.outputs[2], bc_in)
                        else:
                            c = bc_in.default_value
                            bc_in.default_value = (c[0] * tint[0], c[1] * tint[1], c[2] * tint[2], 1.0)
                        if not bsdf_a.inputs["Roughness"].links:
                            bsdf_a.inputs["Roughness"].default_value = rough_add
                me_v.materials[si] = m_new
            v_list.append((me_v, mloc))
        variants.append(v_list)
    return variants


def place_ac_unit(name, col, ac_meshes, loc, rot_z=0.0, scale=0.88, mats=None, add_grille=False, variant_idx=0, tilt_deg=(0.0, 0.0)):
    if ac_meshes:
        # Support either list-of-variants (new) or flat list of (mesh, mloc)
        chosen = ac_meshes[variant_idx % len(ac_meshes)] if isinstance(ac_meshes[0], list) else ac_meshes
        root = bpy.data.objects.new(nm(name), None)
        root.location = loc
        root.rotation_euler = (math.radians(tilt_deg[0]), math.radians(tilt_deg[1]), rot_z)
        root.scale = (scale, scale, scale)
        col.objects.link(root)
        for i, (me, mloc) in enumerate(chosen):
            o = bpy.data.objects.new(nm(f"{name}_{i}"), me)
            o.matrix_local = mloc
            o.parent = root
            col.objects.link(o)
        if add_grille and mats is not None:
            # Crisp dark circular fan housing & protective concentric grille ring on -Y front face!
            bm_g = bmesh.new()
            r_fan = 0.21
            cy_g = -0.168
            cx_g, cz_g = -0.06, 0.14
            bmesh.ops.create_cone(
                bm_g, cap_ends=True, segments=20, radius1=r_fan, radius2=r_fan, depth=0.020,
                matrix=Matrix.Translation((cx_g, cy_g + 0.008, cz_g)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
            )
            me_g = bpy.data.meshes.new(nm(f"{name}_fanbg_m"))
            bm_g.to_mesh(me_g); bm_g.free()
            me_g.materials.append(mats["cable_black"])
            og = bpy.data.objects.new(nm(f"{name}_fanbg"), me_g)
            og.parent = root
            col.objects.link(og)
            g_segs = []
            for rr_f in (0.065, 0.130, 0.195):
                n_r = 16
                for k in range(n_r):
                    a0 = 2.0 * math.pi * k / n_r
                    a1 = 2.0 * math.pi * (k + 1) / n_r
                    g_segs.append(((cx_g + math.cos(a0) * rr_f, cy_g - 0.006, cz_g + math.sin(a0) * rr_f),
                                   (cx_g + math.cos(a1) * rr_f, cy_g - 0.006, cz_g + math.sin(a1) * rr_f), 0.006))
            for k in range(4):
                a = k * math.pi * 0.25
                g_segs.append(((cx_g - math.cos(a) * r_fan, cy_g - 0.006, cz_g - math.sin(a) * r_fan),
                               (cx_g + math.cos(a) * r_fan, cy_g - 0.006, cz_g + math.sin(a) * r_fan), 0.005))
            ob_gr = add_batched_beams(nm(f"{name}_fangrille"), col, g_segs, mats["dark_metal"], sides=4)
            if ob_gr:
                ob_gr.parent = root
    else:
        fast_box(nm(name), col, loc[0] - 0.38, loc[0] + 0.38, loc[1] - 0.18, loc[1] + 0.18, loc[2], loc[2] + 0.52, mats["alum_frame"])


def build_tonglau_upper_facade(
    prefix, col, mats, ac_meshes,
    x0, x1, y_face, face_dir,
    z_start, z_top, depth,
    tile_mat,
    seed=10,
    detailed=True,
):
    """Authentic weathered HK Tong Lau upper stories with TRUE 12cm-recessed dark wet reflective
    windows, sparse (~20%) dim moody warm interior glow behind blinds, 3D concrete piers/lintels,
    rusted iron security cages (花籠), and weathered protruding AC units on rusty L-brackets!"""
    rng = random.Random(seed)
    y_recess = y_face - face_dir * 0.14   # 14cm concrete reveal setback!
    y_back = y_face - face_dir * depth
    # Recessed structural backing mass sits behind the 14cm window reveals
    fast_box(nm(f"{prefix}_mass"), col, x0, x1, y_recess, y_back, z_start, z_top, tile_mat, uv_scale=1.0)
    fast_box(nm(f"{prefix}_parapet"), col, x0 - 0.08, x1 + 0.08, y_face + face_dir * 0.14, y_back, z_top, z_top + 0.85, mats["concrete_dark"])

    story_h = 3.05
    n_stories = max(1, int((z_top - z_start) / story_h))
    width = abs(x1 - x0)
    bay_w = 2.65
    n_bays = max(2, int(width / bay_w))
    actual_bay = width / n_bays

    cage_segs, frame_segs, pipe_segs = [], [], []
    # Build concrete floor-slab ledges + 3D projecting tiled spandrel wall strips at y_face!
    for st in range(n_stories + 1):
        zl = z_start + st * story_h
        if zl > z_top + 0.1:
            break
        fast_box(nm(f"{prefix}_ledge_{st}"), col, x0 - 0.04, x1 + 0.04, y_recess, y_face + face_dir * 0.24, zl - 0.14, zl + 0.08, mats["concrete_dark"])

    n_pipes = max(1, n_bays // 3)
    for pi in range(n_pipes):
        px = x0 + (pi + 0.5) * (width / n_pipes)
        py = y_face + face_dir * 0.09
        pipe_segs.append(((px, py, z_start - 0.2), (px, py, z_top - 0.1), 0.048))

    for st in range(n_stories):
        z_floor = z_start + st * story_h
        z_next = min(z_top, z_floor + story_h)
        zb = z_floor + 0.82
        zt = zb + 1.52
        if zt > z_top - 0.2:
            # Top solid facade strip above highest windows
            fast_box(nm(f"{prefix}_topfill_{st}"), col, x0, x1, y_recess, y_face, z_floor, z_top, tile_mat, uv_scale=1.0)
            break

        # Projecting tiled spandrel wall below & above this story's recessed windows (creates real 14cm reveal!)
        fast_box(nm(f"{prefix}_spb_{st}"), col, x0, x1, y_recess, y_face, z_floor, zb, tile_mat, uv_scale=1.0)
        fast_box(nm(f"{prefix}_spt_{st}"), col, x0, x1, y_recess, y_face, zt, z_next, tile_mat, uv_scale=1.0)

        # Vertical tiled facade piers flanking every recessed window bay!
        for bi in range(n_bays + 1):
            px_c = x0 + bi * actual_bay
            px0 = max(x0, px_c - 0.36)
            px1 = min(x1, px_c + 0.36)
            if px1 - px0 > 0.05:
                fast_box(nm(f"{prefix}_pier_{st}_{bi}"), col, px0, px1, y_recess, y_face, zb, zt, tile_mat, uv_scale=1.0)

        for bi in range(n_bays):
            bx0 = x0 + bi * actual_bay + 0.36
            bx1 = x0 + (bi + 1) * actual_bay - 0.36
            if bx1 - bx0 < 0.7:
                continue
            bcx = (bx0 + bx1) * 0.5
            # Round 8: Raise warm curtained apartment windows to ~35% (32-38% range!) with varied 2400K-3000K warmth!
            rv = rng.random()
            if rv < 0.12:
                wmat = mats["win_warm"]       # 2400K deep amber
            elif rv < 0.22:
                wmat = mats["win_warm_2700"]  # 2700K cozy tungsten
            elif rv < 0.30:
                wmat = mats["win_warm_3000"]  # 3000K soft warm apartment
            elif rv < 0.36:
                wmat = mats["win_warm_dim"]   # dim warm bedroom lamp
            elif rv < 0.40:
                wmat = mats["win_cool"]       # occasional cool fluorescent kitchen/study
            else:
                wmat = mats["win_dark"]

            # Deep recessed interior backing (13cm inside reveal) + dark wet reflective glass (10cm inside reveal!)
            # Kill ghost green/red neon reflection in 2nd-floor windows directly behind hero_seafood (tl_disp st==0)!
            y_bk = y_recess + face_dir * 0.012
            y_gl = y_recess + face_dir * 0.042
            gmat = mats["win_glass_matte_curt"] if (prefix == "tl_disp" and st == 0) else mats["win_glass_wet"]
            fast_box(nm(f"{prefix}_wb_{st}_{bi}"), col, bx0 + 0.01, bx1 - 0.01, y_recess, y_bk, zb + 0.01, zt - 0.01, wmat)
            fast_box(nm(f"{prefix}_wg_{st}_{bi}"), col, bx0 + 0.01, bx1 - 0.01, y_gl - face_dir * 0.004, y_gl + face_dir * 0.004, zb + 0.01, zt - 0.01, gmat)

            # Mismatched rusted exterior window blinds / half-drawn shutters & heavy soot/water-stained plaster patches!
            if detailed and rng.random() < 0.34:
                drop_f = rng.uniform(0.28, 0.62)
                fast_box(nm(f"{prefix}_shbl_{st}_{bi}"), col, bx0 + 0.03, bx1 - 0.03, y_gl + face_dir * 0.015, y_gl + face_dir * 0.045, zt - (zt - zb) * drop_f, zt - 0.02, mats["blind_rust"])
            if detailed and rng.random() < 0.56:
                # Heavy vertical soot/water grime runoff stains dripping from sills/lintels & weathered concrete patches!
                pw_p = rng.uniform(0.65, 1.55)
                ph_p = rng.uniform(0.95, 2.25)
                px_p = bcx + rng.uniform(-0.55, 0.55)
                pz_p = zb - rng.uniform(0.55, 1.35)
                py_p = y_face + face_dir * 0.011
                if face_dir < 0:
                    p_vs = [(px_p - pw_p * 0.5, py_p, pz_p), (px_p + pw_p * 0.5, py_p, pz_p), (px_p + pw_p * 0.5, py_p, pz_p + ph_p), (px_p - pw_p * 0.5, py_p, pz_p + ph_p)]
                else:
                    p_vs = [(px_p + pw_p * 0.5, py_p, pz_p), (px_p - pw_p * 0.5, py_p, pz_p), (px_p - pw_p * 0.5, py_p, pz_p + ph_p), (px_p + pw_p * 0.5, py_p, pz_p + ph_p)]
                add_quad_uv(nm(f"{prefix}_wpatch_{st}_{bi}"), col, p_vs, mats["alley_stain"] if rng.random() < 0.76 else mats["plaster_patch"])

            # Recessed concrete window sill & rain-drip brow canopy casting real shadow over glass!
            fast_box(nm(f"{prefix}_wsill_{st}_{bi}"), col, bx0 - 0.05, bx1 + 0.05, y_recess, y_face + face_dir * 0.08, zb - 0.065, zb + 0.012, mats["concrete_dark"])
            fast_box(nm(f"{prefix}_wlint_{st}_{bi}"), col, bx0 - 0.06, bx1 + 0.06, y_recess, y_face + face_dir * 0.11, zt - 0.01, zt + 0.055, mats["concrete_dark"])

            # Dark weathered rain-streaked mullions seated inside the reveal (NOT bright silver paper gridlines!)
            fy = y_gl + face_dir * 0.018
            frame_segs.extend([
                ((bx0, fy, zb), (bx1, fy, zb), 0.028),
                ((bx0, fy, zt), (bx1, fy, zt), 0.028),
                ((bx0, fy, zb), (bx0, fy, zt), 0.028),
                ((bx1, fy, zb), (bx1, fy, zt), 0.028),
                ((bcx, fy, zb), (bcx, fy, zt), 0.022),
                ((bx0, fy, zb + 0.96), (bx1, fy, zb + 0.96), 0.020),
            ])

            if detailed and rng.random() < 0.86:
                # Non-repetitive HK window security & rusty flower cages (花籠) across 5 distinct lived-in styles!
                cage_kind = rng.choice(("box", "sloped", "half_rail", "flush_grille", "canopy_box", "box"))
                if cage_kind == "flush_grille":
                    cy_out = y_face + face_dir * 0.06
                    for fz_g in (0.20, 0.45, 0.70):
                        gz = zb + (zt - zb) * fz_g
                        cage_segs.append(((bx0, cy_out, gz), (bx1, cy_out, gz), 0.010))
                    for fx_g in (0.25, 0.50, 0.75):
                        gx = bx0 + (bx1 - bx0) * fx_g
                        cage_segs.append(((gx, cy_out, zb), (gx, cy_out, zt), 0.010))
                elif cage_kind == "half_rail":
                    cy_out = y_face + face_dir * rng.uniform(0.24, 0.36)
                    cz0, cz1 = zb - 0.06, zb + rng.uniform(0.52, 0.72)
                    cage_segs.extend([
                        ((bx0, cy_out, cz0), (bx1, cy_out, cz0), 0.015),
                        ((bx0, cy_out, cz1), (bx1, cy_out, cz1), 0.015),
                        ((bx0, y_face, cz0), (bx0, cy_out, cz0), 0.014),
                        ((bx1, y_face, cz0), (bx1, cy_out, cz0), 0.014),
                        ((bx0, y_face, cz1), (bx0, cy_out, cz1), 0.014),
                        ((bx1, y_face, cz1), (bx1, cy_out, cz1), 0.014),
                    ])
                    for k in range(1, 7):
                        xx = bx0 + k * (bx1 - bx0) / 7.0
                        cage_segs.append(((xx, cy_out, cz0), (xx, cy_out, cz1), 0.009))
                else:
                    proj_c = rng.uniform(0.42, 0.64) if cage_kind in ("box", "canopy_box") else rng.uniform(0.34, 0.50)
                    cy_out = y_face + face_dir * proj_c
                    cz0, cz1 = zb - 0.10, zt + (0.08 if cage_kind != "sloped" else 0.16)
                    drop_s = 0.12 if cage_kind in ("sloped", "canopy_box") else 0.0
                    cage_segs.extend([
                        ((bx0, cy_out, cz0), (bx1, cy_out, cz0), 0.016),
                        ((bx0, cy_out, cz1 - drop_s), (bx1, cy_out, cz1 - drop_s), 0.016),
                        ((bx0, cy_out, cz0), (bx0, cy_out, cz1 - drop_s), 0.016),
                        ((bx1, cy_out, cz0), (bx1, cy_out, cz1 - drop_s), 0.016),
                        ((bx0 + 0.04, y_face, cz0 - 0.34), (bx0 + 0.04, cy_out - 0.04, cz0), 0.014),
                        ((bx1 - 0.04, y_face, cz0 - 0.34), (bx1 - 0.04, cy_out - 0.04, cz0), 0.014),
                    ])
                    # Rusted corrugated sheet-metal rain canopy overhanging flower cages (signature HK Tong Lau!)
                    if cage_kind == "canopy_box":
                        fast_box(
                            nm(f"{prefix}_ctin_{st}_{bi}"), col,
                            bx0 - 0.05, bx1 + 0.05,
                            min(y_face, cy_out + face_dir * 0.08), max(y_face, cy_out + face_dir * 0.08),
                            cz1 - drop_s - 0.02, cz1 - drop_s + 0.025,
                            mats["blind_rust"],
                        )
                    mid = (cz0 + cz1) * 0.5
                    for offset in (-0.28, 0.0, 0.28):
                        cage_segs.append(((bx0, cy_out, mid + offset), (bx1, cy_out, mid + offset), 0.011))
                    for xx in (bx0, bx1):
                        cage_segs.append(((xx, y_face, cz0), (xx, cy_out, cz0), 0.015))
                        cage_segs.append(((xx, y_face, cz1), (xx, cy_out, cz1 - drop_s), 0.015))
                    bar_step = rng.choice((0.11, 0.14, 0.17, 0.20))
                    n_bars = max(4, int((bx1 - bx0) / bar_step))
                    for k in range(1, n_bars):
                        xx = bx0 + k * (bx1 - bx0) / n_bars
                        cage_segs.append(((xx, cy_out, cz0), (xx, cy_out, cz1 - drop_s), 0.0095))

            # Non-repetitive weathered AC units (~68% bays, varied dark corroded/grimed variants, scale 0.72..1.04, subtle crooked tilt!)
            if detailed and rng.random() < 0.68:
                ac_x = (bx1 - rng.uniform(0.08, 0.38)) if rng.random() < 0.5 else (bx0 + rng.uniform(0.08, 0.38))
                ac_y = y_face + face_dir * rng.uniform(0.24, 0.36)
                ac_z = zb - rng.uniform(0.40, 0.62)
                ac_sc = rng.uniform(0.72, 1.02)
                rot_z = (0.0 if face_dir < 0 else math.pi) + math.radians(rng.uniform(-4.5, 4.5))
                ac_tilt = (rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 3.5))
                # Strongly favor dark corroded/charcoal/yellowed AC units (NO repetitive clean white boxes!)
                ac_var = rng.choice((0, 0, 1, 1, 2, 2, 3))
                place_ac_unit(
                    f"{prefix}_ac_{st}_{bi}", col, ac_meshes, (ac_x, ac_y, ac_z),
                    rot_z=rot_z, scale=ac_sc, mats=mats, add_grille=(st <= 3),
                    variant_idx=ac_var, tilt_deg=ac_tilt,
                )
                for dx_b in (-0.24 * ac_sc, +0.24 * ac_sc):
                    cage_segs.append(((ac_x + dx_b, y_face, ac_z - 0.02), (ac_x + dx_b, ac_y + face_dir * 0.18, ac_z - 0.02), 0.017))
                    cage_segs.append(((ac_x + dx_b, y_face, ac_z - 0.30), (ac_x + dx_b, ac_y + face_dir * 0.14, ac_z - 0.02), 0.014))
                pipe_segs.append(((ac_x - 0.18 * ac_sc, ac_y + face_dir * 0.06, ac_z - 0.04), (ac_x - 0.24 * ac_sc, y_face + face_dir * 0.12, ac_z - rng.uniform(0.55, 1.05)), 0.013))
                # Varied-size dark rainwater/rust runoff stain beneath AC unit!
                st_y = y_face + face_dir * 0.014
                st_w = rng.uniform(0.26, 0.44)
                st_h = rng.uniform(0.85, 1.45)
                if face_dir < 0:
                    st_vs = [(ac_x - st_w, st_y, ac_z - st_h), (ac_x + st_w, st_y, ac_z - st_h), (ac_x + st_w, st_y, ac_z - 0.02), (ac_x - st_w, st_y, ac_z - 0.02)]
                else:
                    st_vs = [(ac_x + st_w, st_y, ac_z - st_h), (ac_x - st_w, st_y, ac_z - st_h), (ac_x - st_w, st_y, ac_z - 0.02), (ac_x + st_w, st_y, ac_z - 0.02)]
                add_quad_uv(nm(f"{prefix}_acst_{st}_{bi}"), col, st_vs, mats["alley_stain"])

            # Irregular protruding HK hanging laundry poles (some bare angled steel/bamboo poles, some with uneven dark muted cloth!)
            if detailed and st >= 1 and rng.random() < 0.26:
                px_p = bx0 + rng.uniform(0.22, max(0.32, (bx1 - bx0) - 0.22))
                pz_p = zb + rng.uniform(0.18, 0.78)
                plen = rng.uniform(0.65, 1.28)
                dx_p = rng.uniform(-0.22, 0.22)
                dz_p = rng.uniform(-0.14, 0.22)
                p_start = (px_p, y_face + face_dir * 0.04, pz_p)
                p_end = (px_p + dx_p, y_face + face_dir * plen, pz_p + dz_p)
                cage_segs.append((p_start, p_end, 0.012))
                if rng.random() < 0.48:
                    # Single uneven dark muted damp garment hanging along outer half of pole
                    t_c = rng.uniform(0.45, 0.80)
                    cx_c = p_start[0] + (p_end[0] - p_start[0]) * t_c
                    ly = p_start[1] + (p_end[1] - p_start[1]) * t_c
                    lz = p_start[2] + (p_end[2] - p_start[2]) * t_c
                    cmat = rng.choice((mats["cloth_w"], mats["cloth_b"], mats["cloth_r"]))
                    length = rng.uniform(0.30, 0.56)
                    verts = [(cx_c + (i - 5) * 0.024 + 0.012 * j, ly + 0.018 * math.sin(i * 1.4 + j * 0.35),
                              lz - length * j + 0.010 * math.cos(i) * j) for j in (0, 1) for i in range(11)]
                    me = bpy.data.meshes.new(nm("damp_cotton"))
                    me.from_pydata(verts, [], [(i, i + 1, i + 12, i + 11) for i in range(10)])
                    me.materials.append(cmat)
                    col.objects.link(bpy.data.objects.new(nm(f"{prefix}_cl_{st}_{bi}"), me))

    if frame_segs:
        add_batched_beams(nm(f"{prefix}_frames"), col, frame_segs, mats["mullion_dark"], sides=4)
    if cage_segs:
        add_batched_beams(nm(f"{prefix}_cages"), col, cage_segs, mats["rust_truss"], sides=4)
    if pipe_segs:
        add_batched_beams(nm(f"{prefix}_pipes"), col, pipe_segs, mats["pvc_pipe"], sides=8)


# ---------------------------------------------------------------------------
# A1. HERO GROUND-FLOOR PHYSICALLY OCCUPIED DEEP 3D SHOP INTERIORS!
# ---------------------------------------------------------------------------
def build_hero_ground_shops(col, mats):
    z0 = L.SIDEWALK_FAR["z"]      # -0.36
    y_f = L.SHOP_RAMEN["y_face"]  # 15.20

    # =========================================================================
    # 1. LEFT BAY A: 金華茶餐廳 / KAM WAH CAFE (x = -8.95 .. -3.38, depth 4.5m + back kitchen!)
    # =========================================================================
    x_a0, x_a1 = -8.95, -3.38
    y_glass = y_f + 0.35   # 0.35m realistic recessed glazing setback!
    y_pass = y_f + 4.50    # main dining room rear partition / kitchen pass-through wall
    y_kback = y_f + 6.50   # deeper warmer 2900K back prep kitchen!
    z_ceil = 3.16

    # Dining room + back kitchen shell (STRICTLY NON-EMISSIVE physical surfaces!)
    fast_box(nm("cafe_floor"), col, x_a0, x_a1, y_f - 0.05, y_kback, z0 - 0.10, z0 + 0.02, mats["cafe_floor"])
    fast_box(nm("cafe_ceil"), col, x_a0, x_a1, y_f, y_kback, z_ceil, z_ceil + 0.25, mats["concrete_dark"])
    # Left & Right interior tiled walls (non-emissive cafe_tile_wall!)
    add_quad_uv(
        nm("cafe_wall_l"), col,
        [(x_a0 + 0.02, y_pass, z0), (x_a0 + 0.02, y_f, z0), (x_a0 + 0.02, y_f, z_ceil), (x_a0 + 0.02, y_pass, z_ceil)],
        mats["cafe_tile_wall"],
    )
    add_quad_uv(
        nm("cafe_wall_r"), col,
        [(x_a1 - 0.02, y_f, z0), (x_a1 - 0.02, y_pass, z0), (x_a1 - 0.02, y_pass, z_ceil), (x_a1 - 0.02, y_f, z_ceil)],
        mats["cafe_tile_wall"],
    )
    # Solid backing side walls behind tiled quads so zero light leaks
    fast_box(nm("cafe_wall_l_b"), col, x_a0 - 0.22, x_a0, y_f, y_kback, z0, z_ceil, mats["concrete_dark"])
    fast_box(nm("cafe_wall_r_b"), col, x_a1, x_a1 + 0.10, y_f, y_kback, z0, z_ceil, mats["concrete_dark"])

    # Partition wall at y_pass with OPEN KITCHEN PASS-THROUGH WINDOW (x=-7.7..-4.7, z=z0+1.05..z0+2.18)
    fast_box(nm("cafe_pass_l"), col, x_a0, -7.70, y_pass, y_pass + 0.16, z0, z_ceil, mats["cafe_tile_wall"])
    fast_box(nm("cafe_pass_r"), col, -4.70, x_a1, y_pass, y_pass + 0.16, z0, z_ceil, mats["cafe_tile_wall"])
    fast_box(nm("cafe_pass_bot"), col, -7.70, -4.70, y_pass, y_pass + 0.16, z0, z0 + 1.02, mats["tile_cream"])
    fast_box(nm("cafe_pass_top"), col, -7.70, -4.70, y_pass, y_pass + 0.16, z0 + 2.22, z_ceil, mats["cafe_tile_wall"])
    # Back prep kitchen enclosure (warmer 2900K depth behind pass-through!)
    fast_box(nm("cafe_kback"), col, x_a0, x_a1, y_kback - 0.15, y_kback, z0, z_ceil, mats["kitchen_wall"])
    # Stainless range hood & shelf inside warm back kitchen
    fast_box(nm("cafe_khood"), col, -7.4, -5.0, y_pass + 0.55, y_pass + 1.45, z0 + 2.05, z0 + 2.65, mats["stainless"])
    fast_box(nm("cafe_kprep"), col, -7.6, -4.8, y_pass + 0.90, y_pass + 1.65, z0, z0 + 0.92, mats["stainless"])

    # 3D Framed Traditional Hand-Lettered Menu Plaques mounted proud on upper dining walls!
    plaque_specs = [
        ("plq_back_l", (-8.32, y_pass - 0.03, 1.98), 0.92, 0.68, "Y", mats["cafe_plaque_0"]),
        ("plq_back_r", (-4.05, y_pass - 0.03, 1.98), 0.92, 0.68, "Y", mats["cafe_plaque_1"]),
        ("plq_pass_hi", (-6.20, y_pass - 0.03, 2.52), 1.45, 0.52, "Y", mats["cafe_plaque_1"]),
        ("plq_left_1", (x_a0 + 0.04, y_f + 2.15, 1.88), 1.05, 0.72, "X+", mats["cafe_plaque_0"]),
        ("plq_left_2", (x_a0 + 0.04, y_f + 3.45, 1.88), 1.05, 0.72, "X+", mats["cafe_plaque_1"]),
    ]
    for pname, (px, py, pz), pw, ph, orient, pmat in plaque_specs:
        if orient == "Y":
            fast_box(nm(f"{pname}_fr"), col, px - pw * 0.52, px + pw * 0.52, py - 0.025, py + 0.015, pz - ph * 0.54, pz + ph * 0.54, mats["wood_dark"])
            add_quad_uv(nm(pname), col,
                        [(px - pw * 0.5, py - 0.030, pz - ph * 0.5), (px + pw * 0.5, py - 0.030, pz - ph * 0.5),
                         (px + pw * 0.5, py - 0.030, pz + ph * 0.5), (px - pw * 0.5, py - 0.030, pz + ph * 0.5)], pmat)
        else:
            fast_box(nm(f"{pname}_fr"), col, px - 0.015, px + 0.025, py - pw * 0.52, py + pw * 0.52, pz - ph * 0.54, pz + ph * 0.54, mats["wood_dark"])
            add_quad_uv(nm(pname), col,
                        [(px + 0.030, py + pw * 0.5, pz - ph * 0.5), (px + 0.030, py - pw * 0.5, pz - ph * 0.5),
                         (px + 0.030, py - pw * 0.5, pz + ph * 0.5), (px + 0.030, py + pw * 0.5, pz + ph * 0.5)], pmat)

    # Stainless steel kitchen pass-through counter (y=18.9..19.7) + coffee/milk-tea urns, stacked bowls & pastry case!
    fast_box(nm("cafe_counter"), col, -7.85, -4.45, y_pass - 0.72, y_pass, z0, z0 + 0.98, mats["stainless"])
    # Twin cylindrical stainless Hong Kong milk-tea & coffee urns
    for ui, ux in enumerate((-7.35, -6.92)):
        bkit.add_cylinder(nm(f"cafe_urn_{ui}"), col, (ux, y_pass - 0.36, z0 + 1.24), 0.13, 0.50, mats["stainless"], verts=14)
        bkit.add_cylinder(nm(f"cafe_urn_lid_{ui}"), col, (ux, y_pass - 0.36, z0 + 1.50), 0.14, 0.03, mats["dark_metal"], verts=14)
    # Stacked ceramic bowls on pass-through counter
    for bi, bx in enumerate((-5.85, -5.58, -5.32)):
        for st_i in range(4):
            bkit.add_cylinder(nm(f"cafe_bowl_{bi}_{st_i}"), col, (bx, y_pass - 0.34, z0 + 1.02 + st_i * 0.055), 0.075, 0.05, mats["ceramic_w"], verts=12)
    # Glass pineapple-bun display case near front-right of counter
    fast_box(nm("cafe_buncase"), col, -5.05, -4.45, y_pass - 0.68, y_pass - 0.18, z0 + 0.98, z0 + 1.48, mats["shop_glass"])
    fast_box(nm("cafe_buncase_t"), col, -5.05, -4.45, y_pass - 0.68, y_pass - 0.18, z0 + 1.48, z0 + 1.51, mats["stainless"])

    # 5 Round Stainless-Edge Formica Cafe Tables (z=z0+0.75m) + 12 Mismatched Chrome/Red-Vinyl Round Stools!
    table_specs = [
        (-7.65, y_f + 1.55, [(-0.46, -0.05, True), (0.45, 0.08, False), (-0.06, -0.44, True)]),
        (-6.25, y_f + 1.72, [(-0.44, 0.12, False), (0.46, -0.04, True)]),
        (-7.45, y_f + 2.95, [(-0.45, -0.08, True), (0.44, 0.10, True), (0.04, 0.45, False)]),
        (-5.75, y_f + 3.05, [(-0.46, 0.04, False), (0.44, -0.10, True)]),
        (-4.18, y_f + 2.25, [(-0.44, 0.08, True), (0.05, -0.45, False)]),
    ]
    stool_idx = 0
    for ti, (tx, ty, stools) in enumerate(table_specs):
        # Stainless edge rim + Formica tabletop + central pedestal
        bkit.add_cylinder(nm(f"cafe_tbl_rim_{ti}"), col, (tx, ty, z0 + 0.75), 0.39, 0.036, mats["stainless"], verts=20)
        bkit.add_cylinder(nm(f"cafe_tbl_top_{ti}"), col, (tx, ty, z0 + 0.754), 0.372, 0.034, mats["formica_top"], verts=20)
        bkit.add_cylinder(nm(f"cafe_tbl_leg_{ti}"), col, (tx, ty, z0 + 0.375), 0.032, 0.75, mats["dark_metal"], verts=10)
        bkit.add_cylinder(nm(f"cafe_tbl_base_{ti}"), col, (tx, ty, z0 + 0.03), 0.24, 0.04, mats["dark_metal"], verts=14)
        # Tabletop props: steaming ceramic noodle bowls with dark broth, milk-tea cups & saucers, soy/chili condiment bottles, tissue box!
        bkit.add_cylinder(nm(f"cafe_cond_a_{ti}"), col, (tx + 0.15, ty + 0.10, z0 + 0.84), 0.023, 0.14, mats["bottle_amber"], verts=8)
        bkit.add_cylinder(nm(f"cafe_cond_b_{ti}"), col, (tx + 0.20, ty + 0.04, z0 + 0.82), 0.019, 0.10, mats["vinyl_red"], verts=8)
        fast_box(nm(f"cafe_tissue_{ti}"), col, tx - 0.19, tx - 0.05, ty + 0.10, ty + 0.20, z0 + 0.77, z0 + 0.84, mats["ceramic_w"])
        # Ceramic milk-tea cup on saucer
        bkit.add_cylinder(nm(f"cafe_sauc_{ti}"), col, (tx - 0.14, ty - 0.13, z0 + 0.775), 0.062, 0.014, mats["ceramic_w"], verts=12)
        bkit.add_cylinder(nm(f"cafe_mug_{ti}"), col, (tx - 0.14, ty - 0.13, z0 + 0.82), 0.036, 0.085, mats["ceramic_w"], verts=10)
        # Steaming noodle bowl + broth surface
        bkit.add_cylinder(nm(f"cafe_bowl_t_{ti}"), col, (tx + 0.03, ty - 0.08, z0 + 0.81), 0.082, 0.072, mats["ceramic_w"], verts=14)
        bkit.add_cylinder(nm(f"cafe_broth_{ti}"), col, (tx + 0.03, ty - 0.08, z0 + 0.842), 0.070, 0.012, mats["broth_dark"], verts=12)

        for sx, sy, is_red in stools:
            stx, sty = tx + sx, ty + sy
            top_mat = mats["vinyl_red"] if is_red else mats["stainless"]
            bkit.add_cylinder(nm(f"cafe_st_top_{stool_idx}"), col, (stx, sty, z0 + 0.46), 0.155, 0.042 if is_red else 0.025, top_mat, verts=14)
            # 4 slim splayed chrome legs
            leg_segs = []
            for li in range(4):
                ang = math.radians(li * 90 + (stool_idx * 17))
                leg_segs.append(((stx + math.cos(ang) * 0.10, sty + math.sin(ang) * 0.10, z0 + 0.45),
                                 (stx + math.cos(ang) * 0.15, sty + math.sin(ang) * 0.15, z0 + 0.02), 0.011))
            add_batched_beams(nm(f"cafe_st_legs_{stool_idx}"), col, leg_segs, mats["stainless"], sides=5)
            stool_idx += 1

    # 4 Natural, Asymmetric Hong Kong Late-Night Café Patrons (varied casual postures, jackets & hair!)
    # Diner 0: leaning forward over steaming noodle bowl with tilted head & chopsticks!
    add_human_silhouette(
        "cafe_diner_0", col, (-8.08, y_f + 1.50, z0 + 0.02),
        yaw_deg=-84.0, coat_mat=mats["diner_coat_0"], mats=mats, seated=True,
        lean_deg=18.0, pose="eating", head_yaw=8.0, head_pitch=14.0, shoulder_roll=-4.0,
        hair_style="swept", hair_mat=mats["hair_dark"],
    )
    # Diner 1: relaxed slouched conversational turn toward companion across the table!
    add_human_silhouette(
        "cafe_diner_1", col, (-7.20, y_f + 1.64, z0 + 0.02),
        yaw_deg=+104.0, coat_mat=mats["diner_coat_1"], mats=mats, seated=True,
        lean_deg=3.0, pose="conversing", head_yaw=-16.0, head_pitch=3.0, shoulder_roll=5.5,
        hair_style="bob", hair_mat=mats["hair_brown"],
    )
    # Diner 2: solo late-night patron hunched forward reading folded newspaper!
    add_human_silhouette(
        "cafe_diner_2", col, (-5.31, y_f + 2.95, z0 + 0.02),
        yaw_deg=+96.0, coat_mat=mats["diner_coat_2"], mats=mats, seated=True,
        lean_deg=16.0, pose="reading", head_yaw=-6.0, head_pitch=18.0, shoulder_roll=-3.0,
        hair_style="short", hair_mat=mats["hair_dark"],
    )
    # Diner 3: subtle background patron at rear-left table turned casually 3/4!
    add_human_silhouette(
        "cafe_diner_3", col, (-7.88, y_f + 2.88, z0 + 0.02),
        yaw_deg=-62.0, coat_mat=mats["diner_coat_3"], mats=mats, seated=True,
        lean_deg=10.0, pose="turned", head_yaw=14.0, head_pitch=8.0, shoulder_roll=4.0,
        hair_style="bob", hair_mat=mats["hair_dark"],
    )

    # Storefront tiled piers, recessed 0.35m glazing, 40mm aluminum mullions & thin clear glass
    fast_box(nm("cafe_pier_l"), col, x_a0 - 0.12, x_a0 + 0.34, y_f, y_glass + 0.10, z0, 3.25, mats["tile_cream"])
    fast_box(nm("cafe_pier_r"), col, x_a1 - 0.24, x_a1 + 0.12, y_f, y_glass + 0.10, z0, 3.25, mats["tile_cream"])
    # Low 0.32m recessed tiled sill kickplate (open glass from z0+0.32..2.68 so full tables & stools are visible!)
    fast_box(nm("cafe_kick_l"), col, x_a0 + 0.34, -5.65, y_glass - 0.04, y_glass + 0.10, z0, z0 + 0.34, mats["tile_cream"])
    fast_box(nm("cafe_kick_r"), col, -4.35, x_a1 - 0.24, y_glass - 0.04, y_glass + 0.10, z0, z0 + 0.34, mats["tile_cream"])
    cafe_mull = []
    for mx in (x_a0 + 0.34, -7.25, -5.65, -4.35, x_a1 - 0.24):
        cafe_mull.append(((mx, y_glass, z0), (mx, y_glass, 2.74), 0.022))  # ~40mm aluminum mullions
    cafe_mull.append(((x_a0 + 0.34, y_glass, 2.74), (x_a1 - 0.24, y_glass, 2.74), 0.026))
    cafe_mull.append(((x_a0 + 0.34, y_glass, 2.18), (x_a1 - 0.24, y_glass, 2.18), 0.018))  # transom bar
    cafe_mull.append(((x_a0 + 0.34, y_glass, z0 + 0.34), (-5.65, y_glass, z0 + 0.34), 0.020))
    cafe_mull.append(((-4.35, y_glass, z0 + 0.34), (x_a1 - 0.24, y_glass, z0 + 0.34), 0.020))
    add_batched_beams(nm("cafe_mullions"), col, cafe_mull, mats["alum_frame"], sides=4)
    fast_box(nm("cafe_glass_l"), col, x_a0 + 0.36, -5.67, y_glass - 0.008, y_glass + 0.008, z0 + 0.35, 2.72, mats["shop_glass"])
    fast_box(nm("cafe_glass_r"), col, -4.33, x_a1 - 0.26, y_glass - 0.008, y_glass + 0.008, z0 + 0.35, 2.72, mats["shop_glass"])

    # Hanging 1.2m boxed fluorescent ceiling battens (4500K front dining + warmer 2900K back kitchen!)
    for bi, (bx, by) in enumerate((
        (-7.4, y_f + 1.55), (-5.0, y_f + 1.55),
        (-7.4, y_f + 3.15), (-5.0, y_f + 3.15),
    )):
        add_ceiling_batten_fixture(nm(f"cafe_bat_{bi}"), col, (bx - 0.62, by, z_ceil - 0.14), (bx + 0.62, by, z_ceil - 0.14), mats["alum_frame"], mats["batten_4500k"])
    add_ceiling_batten_fixture(nm("cafe_kbat"), col, (-7.1, y_pass + 0.72, z_ceil - 0.20), (-5.3, y_pass + 0.72, z_ceil - 0.20), mats["dark_metal"], mats["batten_warm"])

    # Cozy HK Cha Chaan Teng Wooden Booths + warm wood-and-mirror wall paneling along left & right walls!
    for bi_b, by_b in enumerate((y_f + 1.55, y_f + 2.95)):
        # Wooden booth back partition + red-vinyl tufted seat & backrest
        fast_box(nm(f"cafe_booth_bk_{bi_b}"), col, x_a0 + 0.06, x_a0 + 1.15, by_b - 0.58, by_b - 0.50, z0, z0 + 1.24, mats["wood_dark"])
        fast_box(nm(f"cafe_booth_pad_{bi_b}"), col, x_a0 + 0.08, x_a0 + 1.12, by_b - 0.50, by_b - 0.42, z0 + 0.44, z0 + 1.08, mats["vinyl_red"])
        fast_box(nm(f"cafe_booth_seat_{bi_b}"), col, x_a0 + 0.08, x_a0 + 1.12, by_b - 0.46, by_b - 0.06, z0 + 0.36, z0 + 0.46, mats["vinyl_red"])
    # Classic HK cha chaan teng teak wainscot trim & framed wall mirrors catching warm amber reflections!
    fast_box(nm("cafe_wood_wain_l"), col, x_a0 + 0.03, x_a0 + 0.06, y_f + 0.45, y_pass - 0.10, z0, z0 + 1.08, mats["wood_dark"])
    fast_box(nm("cafe_wood_wain_r"), col, x_a1 - 0.06, x_a1 - 0.03, y_f + 0.45, y_pass - 0.10, z0, z0 + 1.08, mats["wood_dark"])
    fast_box(nm("cafe_mirror_r_fr"), col, x_a1 - 0.06, x_a1 - 0.025, y_f + 0.90, y_f + 3.60, 1.16, 2.26, mats["wood_dark"])
    fast_box(nm("cafe_mirror_r"), col, x_a1 - 0.066, x_a1 - 0.056, y_f + 0.98, y_f + 3.52, 1.24, 2.18, mats["cafe_mirror"])
    # Hanging warm yellow/red Cha Chaan Teng paper menu strips along upper window & ceiling!
    for mi_c in range(9):
        mx_c = x_a0 + 0.55 + mi_c * 0.56
        if mx_c < x_a1 - 0.45:
            fast_box(
                nm(f"cafe_hang_strip_{mi_c}"), col,
                mx_c - 0.08, mx_c + 0.08, y_glass + 0.22, y_glass + 0.24,
                2.04, 2.58, mats["price_tag_y"] if mi_c % 2 == 0 else mats["vinyl_red"],
            )

    # Physical interior lighting (bustling warm golden 2800K-3000K Cha Chaan Teng dining + warm back kitchen!)
    add_helper_light(nm("cafe_fill_front"), col, "AREA", ((x_a0 + x_a1) * 0.5, y_f + 1.85, z_ceil - 0.22), (1.00, 0.72, 0.32), 340.0, size=4.6, size_y=2.0)
    add_helper_light(nm("cafe_fill_mid"),   col, "AREA", ((x_a0 + x_a1) * 0.5, y_f + 3.35, z_ceil - 0.22), (1.00, 0.68, 0.28), 255.0, size=4.2, size_y=1.5)
    add_helper_light(nm("cafe_kitchen_w"),  col, "AREA", (-6.20, y_pass + 0.88, z_ceil - 0.28), (1.00, 0.58, 0.18), 390.0, size=2.4, size_y=1.1)

    # WEATHERED DAMP STAINED MAROON CANVAS AWNING WITH UPRIGHT PAINTED GOLDEN 金華茶餐廳 / KAM WAH CAFE!
    # Shallow sloped maroon canvas roof (y_f-0.54..y_f+0.04, z=4.04..4.34) + steep near-vertical taut front canvas
    # drop panel (y_f-0.66..y_f-0.54, z=2.84..4.04, ~5.5 deg pitch!) so 金華茶餐廳 & KAM WAH CAFE read 100% UPRIGHT in Shots 01 & 04!
    aw_x0, aw_x1 = x_a0 - 0.06, x_a1 + 0.06
    aw_y0, aw_y_knee, aw_y1 = y_f - 0.66, y_f - 0.54, y_f + 0.04
    aw_z_front, aw_z_knee, aw_z_top = 2.84, 4.04, 4.34

    kam_mat = make_sign_face_mat("fascia_kamwah_cafe", emit_strength=0.65, is_lightbox=False, direct_emit=True)
    kam_nt = kam_mat.node_tree
    kam_bsdf = kam_nt.nodes["Principled BSDF"]
    # Damp matte stained woven canvas (NOT glossy plastic vinyl!) + multi-scale cloth wrinkle & weave bump!
    kam_bsdf.inputs["Roughness"].default_value = 0.84
    if "Coat Weight" in kam_bsdf.inputs:
        kam_bsdf.inputs["Coat Weight"].default_value = 0.14
        kam_bsdf.inputs["Coat Roughness"].default_value = 0.42
    tc_k = kam_nt.nodes.new("ShaderNodeTexCoord")
    ns_k1 = kam_nt.nodes.new("ShaderNodeTexNoise")
    ns_k1.inputs["Scale"].default_value = 28.0
    ns_k1.inputs["Detail"].default_value = 8.0
    kam_nt.links.new(tc_k.outputs["Object"], ns_k1.inputs["Vector"])
    ns_k2 = kam_nt.nodes.new("ShaderNodeTexNoise")
    ns_k2.inputs["Scale"].default_value = 5.5
    ns_k2.inputs["Detail"].default_value = 5.0
    kam_nt.links.new(tc_k.outputs["Object"], ns_k2.inputs["Vector"])
    add_k = kam_nt.nodes.new("ShaderNodeMath"); add_k.operation = "ADD"
    kam_nt.links.new(ns_k1.outputs["Fac"], add_k.inputs[0])
    kam_nt.links.new(ns_k2.outputs["Fac"], add_k.inputs[1])
    bmp_k = kam_nt.nodes.new("ShaderNodeBump")
    bmp_k.inputs["Strength"].default_value = 0.42
    bmp_k.inputs["Distance"].default_value = 0.007
    kam_nt.links.new(add_k.outputs["Value"], bmp_k.inputs["Height"])
    kam_nt.links.new(bmp_k.outputs["Normal"], kam_bsdf.inputs["Normal"])

    bm_aw = bmesh.new()
    nx_a, ny_a = 48, 10
    grid_v = []
    for iy in range(ny_a + 1):
        ty = iy / float(ny_a)
        row = []
        for ix in range(nx_a + 1):
            tx = ix / float(nx_a)
            px = aw_x0 + (aw_x1 - aw_x0) * tx
            py = aw_y0 + (aw_y_knee - aw_y0) * ty
            # Subtle taut damp canvas ripple (zero shearing distortion on upright KAM WAH CAFE lettering!)
            rib_wave = abs(math.sin(tx * math.pi * 5.0))
            sag_y = 0.012 * (rib_wave ** 0.9) * math.sin(ty * math.pi)
            crease = 0.005 * math.sin(tx * 29.0 + ty * 8.0) * math.sin(ty * math.pi)
            pz = aw_z_front + (aw_z_knee - aw_z_front) * ty + crease
            row.append(bm_aw.verts.new((px, py + sag_y, pz)))
        grid_v.append(row)

    uv_aw = bm_aw.loops.layers.uv.new("UVMap")
    for iy in range(ny_a):
        for ix in range(nx_a):
            f = bm_aw.faces.new((grid_v[iy][ix], grid_v[iy][ix + 1], grid_v[iy + 1][ix + 1], grid_v[iy + 1][ix]))
            f.material_index = 0
            f.smooth = True
            u0, u1 = ix / float(nx_a), (ix + 1) / float(nx_a)
            v0, v1 = iy / float(ny_a), (iy + 1) / float(ny_a)
            f.loops[0][uv_aw].uv = (u0, v0)
            f.loops[1][uv_aw].uv = (u1, v0)
            f.loops[2][uv_aw].uv = (u1, v1)
            f.loops[3][uv_aw].uv = (u0, v1)

    # Sloped weathered maroon canvas top canopy roof connecting front drop panel back to Tong Lau wall!
    roof_top = []
    for ix in range(nx_a + 1):
        tx = ix / float(nx_a)
        px = aw_x0 + (aw_x1 - aw_x0) * tx
        roof_top.append(bm_aw.verts.new((px, aw_y1, aw_z_top)))
    for ix in range(nx_a):
        f_r = bm_aw.faces.new((grid_v[ny_a][ix], grid_v[ny_a][ix + 1], roof_top[ix + 1], roof_top[ix]))
        f_r.material_index = 1
        f_r.smooth = True

    # Softly scalloped overhanging maroon fabric valance fringe along front awning lip (z = 2.66..2.84)
    val_top = grid_v[0]
    val_bot = []
    for ix in range(nx_a + 1):
        tx = ix / float(nx_a)
        px = aw_x0 + (aw_x1 - aw_x0) * tx
        scallop = 0.052 * abs(math.sin(tx * math.pi * 12.0))
        pz = val_top[ix].co.z - 0.14 - scallop
        val_bot.append(bm_aw.verts.new((px, aw_y0 - 0.015, pz)))
    for ix in range(nx_a):
        f = bm_aw.faces.new((val_bot[ix], val_bot[ix + 1], val_top[ix + 1], val_top[ix]))
        f.material_index = 1
        f.smooth = True
    # Closed maroon side fabric end-cheeks
    vl_b = bm_aw.verts.new((aw_x0, aw_y1, aw_z_front - 0.14))
    vr_b = bm_aw.verts.new((aw_x1, aw_y1, aw_z_front - 0.14))
    fl_s = bm_aw.faces.new((val_bot[0], val_top[0], grid_v[ny_a][0], roof_top[0], vl_b)); fl_s.material_index = 1
    fr_s = bm_aw.faces.new((val_bot[nx_a], vr_b, roof_top[nx_a], grid_v[ny_a][nx_a], val_top[nx_a])); fr_s.material_index = 1
    bmesh.ops.recalc_face_normals(bm_aw, faces=bm_aw.faces)
    me_aw = bpy.data.meshes.new(nm("cafe_awning_m"))
    bm_aw.to_mesh(me_aw)
    bm_aw.free()
    me_aw.materials.append(kam_mat)
    me_aw.materials.append(mats["awning_maroon"])
    col.objects.link(bpy.data.objects.new(nm("cafe_awning"), me_aw))

    # Soft downward warm cafe glow tucked underneath the maroon sloped awning (matches Gold 01 & 04!)
    add_helper_light(
        nm("cafe_awning_under_glow"), col, "AREA",
        ((aw_x0 + aw_x1) * 0.5, aw_y0 + 0.50, aw_z_front - 0.12),
        (1.00, 0.70, 0.30), 175.0, size=(aw_x1 - aw_x0) * 0.86, size_y=0.55,
    )

    # =========================================================================
    # 2. LEFT BAY B: 燒味 / ROAST MEAT COUNTER (x = -3.34 .. -1.24, depth 3.5m)
    # =========================================================================
    x_r0, x_r1 = -3.34, -1.24
    y_rback = y_f + 3.50
    fast_box(nm("roast_floor"), col, x_r0, x_r1, y_f, y_rback + 2.0, z0 - 0.10, z0 + 0.02, mats["cafe_floor"])
    fast_box(nm("roast_ceil"), col, x_r0, x_r1, y_f, y_rback + 2.0, 3.15, 3.35, mats["concrete_dark"])
    fast_box(nm("roast_back"), col, x_r0, x_r1, y_rback, y_rback + 0.20, z0, 3.20, mats["tile_cream"])
    fast_box(nm("roast_alley_wall"), col, x_r1 - 0.16, x_r1 + 0.05, y_f, y_f + 5.8, z0, 3.70, mats["tile_cream"])

    # Warm tiled/stainless glass roast-meat display cabinet (KILLS blank flat grey counter box in Shots 01 & 04!):
    # 1) Warm cream-ochre mosaic tiled lower counter apron + dark stainless recessed toe-kick & framing rails
    fast_box(nm("roast_kick"), col, x_r0 + 0.12, x_r1 - 0.22, y_f + 0.26, y_f + 1.12, z0, z0 + 0.12, mats["dark_metal"])
    fast_box(nm("roast_tile_apron"), col, x_r0 + 0.10, x_r1 - 0.20, y_f + 0.23, y_f + 1.10, z0 + 0.12, z0 + 0.78, mats["tile_cream"], uv_scale=1.35)
    fast_box(nm("roast_counter_top"), col, x_r0 + 0.08, x_r1 - 0.18, y_f + 0.20, y_f + 1.12, z0 + 0.78, z0 + 0.84, mats["stainless"])
    # Crisp dark stainless vertical/horizontal counter cabinet framing trim
    fast_box(nm("roast_trim_l"), col, x_r0 + 0.07, x_r0 + 0.13, y_f + 0.19, y_f + 0.25, z0 + 0.12, z0 + 0.84, mats["dark_metal"])
    fast_box(nm("roast_trim_r"), col, x_r1 - 0.23, x_r1 - 0.17, y_f + 0.19, y_f + 0.25, z0 + 0.12, z0 + 0.84, mats["dark_metal"])
    fast_box(nm("roast_trim_m"), col, (x_r0 + x_r1) * 0.5 - 0.016, (x_r0 + x_r1) * 0.5 + 0.016, y_f + 0.19, y_f + 0.24, z0 + 0.12, z0 + 0.82, mats["dark_metal"])
    # 2) Glowing warm-amber stainless/glass lower roast-meat display cabinet (z0+0.84 .. z0+1.16) with glistening meat trays & chopping block!
    fast_box(nm("roast_drip"), col, x_r0 + 0.14, x_r1 - 0.24, y_f + 0.26, y_f + 0.96, z0 + 0.84, z0 + 0.90, mats["stainless"])
    # 3 Stainless display trays brimming with glistening golden roast pork belly (燒肉) & caramelized char siu slices!
    tray_specs = [
        (x_r0 + 0.20, x_r0 + 0.66, "pork_belly"),
        (x_r0 + 0.72, x_r0 + 1.20, "char_siu_tray"),
        (x_r0 + 1.26, x_r0 + 1.76, "duck_platter"),
    ]
    for ti_r, (tx0_r, tx1_r, tkind) in enumerate(tray_specs):
        fast_box(nm(f"roast_tray_{ti_r}"), col, tx0_r, tx1_r, y_f + 0.28, y_f + 0.64, z0 + 0.90, z0 + 0.95, mats["stainless"])
        if tkind == "pork_belly":
            # Crispy golden-crusted Cantonese roast pork belly (燒肉) slabs stacked neatly on stainless tray!
            for si_p in range(3):
                px0_s = tx0_r + 0.04 + si_p * 0.13
                fast_box(nm(f"roast_pbelly_m_{si_p}"), col, px0_s, px0_s + 0.11, y_f + 0.33, y_f + 0.59, z0 + 0.95, z0 + 1.04, mats["char_siu"])
                fast_box(nm(f"roast_pbelly_c_{si_p}"), col, px0_s - 0.002, px0_s + 0.112, y_f + 0.33, y_f + 0.59, z0 + 1.035, z0 + 1.065, mats["roast_pork_crust"])
        elif tkind == "char_siu_tray":
            # Glistening honey-glazed char siu (叉燒) strips piled in warm amber tray!
            for si_c in range(4):
                px0_c = tx0_r + 0.04 + si_c * 0.105
                bkit.add_cylinder(nm(f"roast_cs_sl_{si_c}"), col, (px0_c + 0.045, y_f + 0.46, z0 + 0.99), 0.042, 0.24, mats["char_siu"], rot=(math.pi * 0.5, 0.0, math.radians(8.0 * (si_c - 1.5))), verts=10)
        else:
            # Sliced roast duck & soy chicken halves glistening on stainless platter!
            for si_d in range(3):
                px0_d = tx0_r + 0.06 + si_d * 0.14
                bkit.add_cylinder(nm(f"roast_dk_pl_{si_d}"), col, (px0_d + 0.055, y_f + 0.46, z0 + 1.00), 0.060, 0.22, mats["roast_duck"], rot=(math.pi * 0.5, 0.0, math.radians(-6.0 * (si_d - 1))), verts=10)
    # Thick worn round tamarind wooden chopping block & gleaming steel Chinese cleaver prominently visible on counter!
    bkit.add_cylinder(nm("roast_chopblk"), col, (x_r0 + 0.56, y_f + 0.80, z0 + 0.99), 0.21, 0.17, mats["wood_chop"], verts=18)
    fast_box(nm("roast_cleaver"), col, x_r0 + 0.48, x_r0 + 0.68, y_f + 0.74, y_f + 0.76, z0 + 1.07, z0 + 1.18, mats["stainless"])
    # Warm glowing amber under-cabinet showcase strip lighting the roast pork belly, char siu & wooden chopping block!
    add_beam(nm("roast_case_amber_led"), col, (x_r0 + 0.16, y_f + 0.34, z0 + 1.24), (x_r1 - 0.26, y_f + 0.34, z0 + 1.24), radius=0.011, mat=mats["batten_warm"], sides=8)
    add_helper_light(nm("roast_case_amber_lit"), col, "AREA", ((x_r0 + x_r1) * 0.5, y_f + 0.46, z0 + 1.20), (1.00, 0.58, 0.16), 95.0, size=1.6, size_y=0.38)
    # Red plastic utility bucket tucked next to counter (classic 04 detail!)
    bkit.add_cylinder(nm("roast_bucket"), col, (x_r0 + 0.24, y_f + 0.08, z0 + 0.18), 0.13, 0.34, mats["crate_red"], verts=14)

    # Recessed glass showcase frame, warm amber mid-shelf rail & glowing amber meat-hook bar!
    roast_mull = [
        ((x_r0 + 0.08, y_f + 0.22, z0 + 0.84), (x_r0 + 0.08, y_f + 0.22, 2.48), 0.018),
        ((x_r1 - 0.18, y_f + 0.22, z0 + 0.84), (x_r1 - 0.18, y_f + 0.22, 2.48), 0.018),
        ((x_r0 + 0.08, y_f + 0.22, 2.48), (x_r1 - 0.18, y_f + 0.22, 2.48), 0.020),
        ((x_r0 + 0.08, y_f + 0.22, z0 + 1.26), (x_r1 - 0.18, y_f + 0.22, z0 + 1.26), 0.014),
    ]
    add_batched_beams(nm("roast_frame"), col, roast_mull, mats["stainless"], sides=4)
    fast_box(nm("roast_glass"), col, x_r0 + 0.10, x_r1 - 0.20, y_f + 0.21, y_f + 0.23, z0 + 0.84, 2.46, mats["shop_glass"])
    add_beam(nm("roast_rail"), col, (x_r0 + 0.12, y_f + 0.56, 2.14), (x_r1 - 0.24, y_f + 0.56, 2.14), radius=0.015, mat=mats["stainless"], sides=8)
    add_beam(nm("roast_rail_glow"), col, (x_r0 + 0.16, y_f + 0.44, 2.24), (x_r1 - 0.28, y_f + 0.44, 2.24), radius=0.013, mat=mats["batten_warm"], sides=8)

    # 10 Organically Sculpted, Asymmetric Hanging Glistening Caramelized Roast Ducks (6) & Char Siu Strips (4)!
    duck_specs = [
        (x_r0 + 0.24, -18.0,  4.0, 1.06, 11),
        (x_r0 + 0.45,  24.0, -5.0, 0.98, 22),
        (x_r0 + 0.67,  -8.0,  3.0, 1.08, 33),
        (x_r0 + 0.89,  32.0, -3.0, 0.96, 44),
        (x_r0 + 1.11, -22.0,  5.0, 1.04, 51),
        (x_r0 + 1.32,  16.0, -4.0, 0.95, 62),
    ]
    for di, (dx, dyaw, dtilt, dsc, dsd) in enumerate(duck_specs):
        add_sculpted_roast_duck(f"roast_duck_{di}", col, (dx, y_f + 0.52, 2.14), dyaw, dtilt, dsc, mats["roast_duck"], mats["stainless"], seed=dsd)

    for ci, (cx_p, cyaw, csc, csd) in enumerate((
        (x_r0 + 1.48, -14.0, 1.06, 55),
        (x_r0 + 1.61,  18.0, 0.98, 66),
        (x_r0 + 1.73,  -6.0, 1.04, 77),
        (x_r0 + 1.85,  22.0, 0.96, 88),
    )):
        add_sculpted_char_siu(f"char_siu_{ci}", col, (cx_p, y_f + 0.52, 2.14), cyaw, csc, mats["char_siu"], mats["stainless"], seed=csd)

    # 1 Dark-Aproned Attendant Silhouette standing behind the chopping counter!
    add_human_silhouette("roast_attendant", col, ((x_r0 + x_r1) * 0.5 + 0.12, y_f + 1.65, z0 + 0.02), yaw_deg=172.0, coat_mat=mats["diner_coat_0"], mats=mats, seated=False, lean_deg=5.0)

    # 3 Warm 2800K Downward Heat-Lamp Display Spot Fixtures + Warm Tray Bounce so ducks & char siu glisten vividly!
    for bi, bx in enumerate((x_r0 + 0.44, x_r0 + 1.02, x_r0 + 1.58)):
        bkit.add_cylinder(nm(f"roast_shade_{bi}"), col, (bx, y_f + 0.48, 2.40), 0.085, 0.10, mats["alum_frame"], verts=12)
        bkit.add_cylinder(nm(f"roast_bulb_{bi}"), col, (bx, y_f + 0.48, 2.33), 0.032, 0.04, mats["batten_warm"], verts=10)
        add_helper_light(nm(f"roast_spot_{bi}"), col, "SPOT", (bx, y_f + 0.42, 2.28), (1.00, 0.64, 0.22), 360.0, size=0.14, rot=(math.radians(10.0), 0.0, 0.0), spot_deg=74.0)
    add_helper_light(nm("roast_tray_fill"), col, "AREA", ((x_r0 + x_r1) * 0.5, y_f + 0.36, 1.48), (1.00, 0.68, 0.28), 115.0, size=1.5, size_y=0.45, rot=(math.radians(-78.0), 0.0, 0.0))
    add_helper_light(nm("roast_back_warm"), col, "AREA", ((x_r0 + x_r1) * 0.5, y_f + 2.15, 2.90), (1.00, 0.72, 0.36), 175.0, size=1.5, size_y=1.2)

    build_hk_sign(
        "fascia_roast", col, mats,
        center=((x_r0 + x_r1) * 0.5, y_f - 0.14, 3.04),
        width=(x_r1 - x_r0) - 0.06, height=0.88, depth=0.24,
        axis="Y", tex_key="fascia_roast_meat", emit_strength=1.05,
        under_batten=False, rusty_case=True, direct_emit=True,
    )

    # =========================================================================
    # 3. RIGHT BAY: 永安藥房 / WING ON DISPENSARY (x = +2.84 .. +11.20, depth 5.0m)
    #    ZERO EMISSIVE WALLPAPER — 4 REAL PHYSICAL 3D DEPTH LAYERS!
    # =========================================================================
    x_p0, x_p1 = 2.84, 11.20
    y_pglass = y_f + 0.35   # Layer 1: 0.35m recessed glazing
    y_pback = y_f + 5.05    # Full 5.0m interior depth!
    z_pceil = 3.16

    # Solid tiled exterior side walls so zero light leaks into alley
    fast_box(nm("pharm_alley_wall"), col, x_p0 - 0.06, x_p0 + 0.18, y_f, y_pback + 0.3, z0, 3.70, mats["tile_celadon"])
    fast_box(nm("pharm_right_wall"), col, x_p1 - 0.18, x_p1 + 0.32, y_f, y_pback + 0.3, z0, 3.70, mats["tile_celadon"])

    # Physical non-emissive interior shell
    fast_box(nm("pharm_floor"), col, x_p0, x_p1, y_f - 0.05, y_pback + 0.2, z0 - 0.10, z0 + 0.02, mats["pharm_floor"])
    fast_box(nm("pharm_ceil"), col, x_p0, x_p1, y_f, y_pback + 0.2, z_pceil, z_pceil + 0.25, mats["pharm_ceil"])
    fast_box(nm("pharm_rear_wall"), col, x_p0, x_p1, y_pback, y_pback + 0.20, z0, z_pceil, mats["pharm_back_matte"])

    # LAYER 1: Storefront piers, 45mm aluminum mullions, open sliding doors, clear glass & small corner posters
    fast_box(nm("pharm_pier_l"), col, x_p0 - 0.04, x_p0 + 0.38, y_f, y_pglass + 0.12, z0, 3.25, mats["tile_celadon"])
    fast_box(nm("pharm_pier_r"), col, x_p1 - 0.32, x_p1 + 0.32, y_f, y_pglass + 0.12, z0, 3.25, mats["tile_celadon"])
    ph_mull = []
    for mx in (x_p0 + 0.38, x_p0 + 2.05, x_p0 + 3.75, x_p0 + 5.45, x_p0 + 6.95, x_p1 - 0.32):
        ph_mull.append(((mx, y_pglass, z0), (mx, y_pglass, 2.78), 0.024))  # 45mm aluminum mullions
    ph_mull.append(((x_p0 + 0.38, y_pglass, 2.78), (x_p1 - 0.32, y_pglass, 2.78), 0.028))
    ph_mull.append(((x_p0 + 0.38, y_pglass, 2.24), (x_p1 - 0.32, y_pglass, 2.24), 0.018))
    add_batched_beams(nm("pharm_mullions"), col, ph_mull, mats["alum_frame"], sides=4)
    # Recessed subtle wet reflective glazing (open doorway x_p0+3.75..x_p0+5.45!)
    fast_box(nm("pharm_glass_l"), col, x_p0 + 0.40, x_p0 + 3.73, y_pglass - 0.008, y_pglass + 0.008, z0 + 0.04, 2.76, mats["shop_glass_wet"])
    fast_box(nm("pharm_glass_r"), col, x_p0 + 5.47, x_p1 - 0.34, y_pglass - 0.008, y_pglass + 0.008, z0 + 0.04, 2.76, mats["shop_glass_wet"])
    # Colorful Hong Kong pharmacy promotional posters & red/yellow hanging price tags across storefront!
    for pi, (px0, px1, pz0, pz1) in enumerate((
        (x_p0 + 0.52, x_p0 + 1.04, z0 + 0.20, z0 + 0.92),
        (x_p1 - 0.96, x_p1 - 0.44, z0 + 0.24, z0 + 0.94),
        (x_p0 + 2.15, x_p0 + 2.65, 2.24, 2.74),
        (x_p0 + 5.65, x_p0 + 6.18, 2.24, 2.74),
    )):
        add_quad_uv(nm(f"pharm_poster_{pi}"), col,
                    [(px0, y_pglass - 0.014, pz0), (px1, y_pglass - 0.014, pz0),
                     (px1, y_pglass - 0.014, pz1), (px0, y_pglass - 0.014, pz1)],
                    mats["offers"][pi])
    for k,dx in enumerate((.93,1.56,2.82,3.19,4.18,4.77,5.52,6.46,7.06)):
        x = x_p0 + dx
        if x > x_p1-.54:
            continue
        y = y_pglass + (.13 if k%3 else .29)
        z = 2.11 + .08*math.sin(2.6*k)
        w = .13 if k%2 else .16
        dz = .02*math.sin(7.31*k)
        add_quad_uv(nm(f"pharm_hangtag_{k}"),col,
            [(x-w,y,z-dz),(x+w,y,z+dz),(x+w,y,z+.36+dz),(x-w,y,z+.36-dz)],
            mats["offers"][(k+2)%6])
        for sign in (-1,1):
            add_beam(nm(f"pharm_clip_{k}"),col,(x+sign*w*.76,y,z+.35+sign*dz),
                (x+sign*w*.76,y,2.77),.003,mats["dark_metal"],sides=4)
    for k,dx in enumerate((.61,1.04,3.28,5.66,6.33)):
        x,y,z = x_p0+dx,y_pglass-.017,1.22+.16*(k%3)
        add_quad_uv(nm(f"pharm_decal_{k}"),col,
            [(x-.17,y,z),(x+.17,y,z),(x+.17,y,z+.41),(x-.17,y,z+.41)],mats["offers"][5-k])
    # Traditional dark-wood Chinese herbal apothecary drawer bank (百子櫃) + glass herb jars along left interior wall!
    fast_box(nm("pharm_herb_cab"), col, x_p0 + 0.18, x_p0 + 0.58, y_f + 1.45, y_pback - 0.30, z0, 2.38, mats["pharm_herb_wood"])
    for r_h in range(7):
        for c_h in range(6):
            hy_d = y_f + 1.62 + c_h * 0.50
            hz_d = z0 + 0.22 + r_h * 0.28
            fast_box(nm(f"pharm_hd_{r_h}_{c_h}"), col, x_p0 + 0.57, x_p0 + 0.60, hy_d - 0.20, hy_d + 0.20, hz_d - 0.10, hz_d + 0.10, mats["wood_dark"])
            fast_box(nm(f"pharm_hp_{r_h}_{c_h}"), col, x_p0 + 0.60, x_p0 + 0.62, hy_d - 0.025, hy_d + 0.025, hz_d - 0.015, hz_d + 0.015, mats["tin_gold"])
    # Glass apothecary herb & ginseng jars lined across front counter top!
    for ji_p in range(6):
        jx_p = x_p0 + 0.78 + ji_p * 0.44
        bkit.add_cylinder(nm(f"pharm_jar_{ji_p}"), col, (jx_p, y_f + 1.06, z0 + 1.14), 0.085, 0.28, mats["jar_clear"] if ji_p % 2 == 0 else mats["bottle_amber"], verts=12)
        bkit.add_cylinder(nm(f"pharm_jarlid_{ji_p}"), col, (jx_p, y_f + 1.06, z0 + 1.29), 0.078, 0.04, mats["tin_red"] if ji_p % 2 == 0 else mats["tin_gold"], verts=12)

    # LAYER 2: Front Glass Display Counter (y=16.0) with densely packed 3D medicine boxes, tins & jars + Standing Rack!
    fast_box(nm("pharm_fcnt_base"), col, x_p0 + 0.55, x_p0 + 3.45, y_f + 0.80, y_f + 1.32, z0, z0 + 0.54, mats["pharm_shelf_dark"])
    add_3d_pharmacy_shelf_unit(
        "pharm_fcnt_in", col,
        x_p0 + 0.62, x_p0 + 3.38, y_f + 0.86, y_f + 1.24, z0 + 0.50, z0 + 0.95,
        face_axis="Y", face_sign=-1.0, n_levels=2, mats=mats, seed=300, density=0.92,
    )
    fast_box(nm("pharm_fcnt_glass"), col, x_p0 + 0.55, x_p0 + 3.45, y_f + 0.80, y_f + 1.32, z0 + 0.54, z0 + 0.96, mats["shop_glass"])
    fast_box(nm("pharm_fcnt_top"), col, x_p0 + 0.54, x_p0 + 3.46, y_f + 0.79, y_f + 1.33, z0 + 0.96, z0 + 0.99, mats["alum_frame"])
    # Standing promotional display rack on right front (y=16.15)
    add_3d_pharmacy_shelf_unit(
        "pharm_rack_front", col,
        x_p0 + 5.75, x_p0 + 7.45, y_f + 0.95, y_f + 1.33, z0, z0 + 1.62,
        face_axis="Y", face_sign=-1.0, n_levels=5, mats=mats, seed=301, density=0.90,
    )

    # LAYER 3: Densely Packed 3D Multi-Tier Dark-Lipped Shelving Units (depth 0.38m, 6 levels!)
    # Left wall 6-tier cabinet
    add_3d_pharmacy_shelf_unit(
        "pharm_shelf_wl", col,
        x_p0 + 0.22, x_p0 + 0.60, y_f + 1.50, y_pback - 0.25, z0, 2.55,
        face_axis="X", face_sign=+1.0, n_levels=6, mats=mats, seed=302, density=0.92,
    )
    # Right wall 6-tier cabinet
    add_3d_pharmacy_shelf_unit(
        "pharm_shelf_wr", col,
        x_p1 - 0.62, x_p1 - 0.24, y_f + 1.50, y_pback - 0.25, z0, 2.55,
        face_axis="X", face_sign=-1.0, n_levels=6, mats=mats, seed=303, density=0.92,
    )
    # Mid-store island gondola L (y=17.5, depth 0.38m, 6 levels, facing street!)
    add_3d_pharmacy_shelf_unit(
        "pharm_gondola_l", col,
        x_p0 + 1.15, x_p0 + 3.55, y_f + 2.30, y_f + 2.68, z0, 2.25,
        face_axis="Y", face_sign=-1.0, n_levels=6, mats=mats, seed=304, density=0.92,
    )
    # Mid-store island gondola R (y=17.3, depth 0.38m, 6 levels, leaving real central walkway aisle!)
    add_3d_pharmacy_shelf_unit(
        "pharm_gondola_r", col,
        x_p0 + 5.35, x_p1 - 0.85, y_f + 2.15, y_f + 2.53, z0, 2.25,
        face_axis="Y", face_sign=-1.0, n_levels=6, mats=mats, seed=305, density=0.90,
    )
    # Full Rear Wall 6-Tier Apothecary Cabinet (y=19.65..20.03)
    add_3d_pharmacy_shelf_unit(
        "pharm_shelf_back", col,
        x_p0 + 0.72, x_p1 - 0.72, y_pback - 0.42, y_pback - 0.04, z0, 2.68,
        face_axis="Y", face_sign=-1.0, n_levels=6, mats=mats, seed=306, density=0.94,
    )

    # LAYER 4: Rear Pharmacy Service Counter + Pharmacist Silhouette + Physical 5600K Ceiling Battens!
    fast_box(nm("pharm_rear_cnt"), col, x_p0 + 2.60, x_p0 + 6.40, y_pback - 1.48, y_pback - 0.92, z0, z0 + 0.98, mats["stainless"])
    add_human_silhouette("pharm_staff", col, (x_p0 + 4.45, y_pback - 0.65, z0 + 0.02), yaw_deg=184.0, coat_mat=mats["diner_coat_1"], mats=mats, seated=False, lean_deg=3.0)

    # Physical overhead 1.2m 5600K boxed fluorescent ceiling battens (2 rows x 4 fixtures!)
    for ri, ry in enumerate((y_f + 1.35, y_f + 3.25)):
        for ci, cx_b in enumerate((x_p0 + 1.25, x_p0 + 3.20, x_p0 + 5.15, x_p0 + 7.05)):
            add_ceiling_batten_fixture(
                nm(f"pharm_bat_{ri}_{ci}"), col,
                (cx_b - 0.60, ry, z_pceil - 0.12), (cx_b + 0.60, ry, z_pceil - 0.12),
                mats["alum_frame"], mats["batten_white"],
            )
    # Brightly lit glass front display counter under-rail 5600K LED strip + hanging blister-pack strips!
    add_beam(nm("pharm_fcnt_led"), col, (x_p0 + 0.62, y_f + 1.05, z0 + 0.93), (x_p0 + 3.38, y_f + 1.05, z0 + 0.93), radius=0.012, mat=mats["batten_white"], sides=8)
    for bi_p in range(8):
        bx_bl = x_p0 + 1.25 + bi_p * 0.28
        fast_box(nm(f"pharm_blist_{bi_p}"), col, bx_bl - 0.032, bx_bl + 0.032, y_f + 2.26, y_f + 2.28, 1.38, 2.08, mats["blister_pack"])
    # Mixed warm/cool 4200K-5200K fluorescent depth (~460W total — cut ~50% from blinding 950W IKEA white!)
    add_helper_light(nm("pharm_ceil_f"), col, "AREA", ((x_p0 + x_p1) * 0.5, y_f + 1.45, z_pceil - 0.20), (0.94, 0.96, 0.94), 175.0, size=6.8, size_y=1.6)
    add_helper_light(nm("pharm_ceil_b"), col, "AREA", ((x_p0 + x_p1) * 0.5, y_f + 3.55, z_pceil - 0.20), (1.00, 0.85, 0.66), 147.0, size=6.8, size_y=1.8)
    add_helper_light(nm("pharm_fcnt_lit"), col, "AREA", (x_p0 + 2.00, y_f + 1.05, z0 + 0.91), (0.96, 0.94, 0.86), 31.5, size=2.6, size_y=0.40)

    # Ground-floor pharmacy fascia: slightly brighter warm-white (4400K) with rusted frame grime (1.22)!
    build_hk_sign(
        "fascia_wingon", col, mats,
        center=((x_p0 + x_p1) * 0.5, y_f - 0.16, 3.42),
        width=(x_p1 - x_p0) + 0.08, height=1.08, depth=0.28,
        axis="Y", tex_key="fascia_wingon_disp", emit_strength=1.22,
        under_batten=False, rusty_case=True, direct_emit=True,
    )


# ---------------------------------------------------------------------------
# DIVERSE KOWLOON CORRIDOR GROUND-FLOOR FRONTAGES (ZERO CLONED CONV STORES!)
# ---------------------------------------------------------------------------
def build_flanking_arcade(prefix, col, mats, x0, x1, y_face, face_dir, seed=300):
    """Builds authentic diverse Kowloon ground-floor frontages along flanking blocks:
      - ONLY ONE striped convenience store in the entire street (arc_fr bay 0, x=+11.5..+16.3),
        with real 3D recessed shelves + outdoor magazine/newspaper rack!
      - Every adjacent bay is varied: rolled-down weathered corrugated shutters (grey & faded green),
        half-closed shutter over dim storage, dark tiled Tong Lau residential lobby entrances with
        mailbox bank & warm stair light, small dim watch/electronics repair shop, tiny warm
        noodle/congee stall, and newspaper/cigarette kiosk!
      - Immediately left of Kam Wah Cafe (arc_fl rightmost bay near x=-9.0) is a weathered
        rolled-down corrugated steel shutter matching reference 04!
    """
    rng = random.Random(seed)
    z0 = L.SIDEWALK_FAR["z"]  # -0.36
    z_ceil = 3.65
    y_back = y_face - face_dir * 5.0
    width = abs(x1 - x0)
    bay_w = 4.6
    n_bays = max(1, int(round(width / bay_w)))
    bw = width / n_bays

    # Upper arcade lintel & deep backing shell
    fast_box(nm(f"{prefix}_gf_shell"), col, x0, x1, y_face - face_dir * 2.8, y_back, z0, z_ceil, mats["concrete_dark"])
    fast_box(nm(f"{prefix}_gf_lintel"), col, x0, x1, y_face + face_dir * 0.08, y_face - face_dir * 2.8, 3.02, z_ceil, mats["tile_celadon"])

    # Assign diverse bay archetypes per block (ZERO cloned wallpapers!)
    if prefix == "arc_fr":
        # Shot 05 LEFT sidewalk (x=+11.5..+30+): OPEN UP 3+ brightly lit warm golden 2800K-3200K Mong Kok shopfronts
        # (convenience/herbal tea, glowing bakery/bun display cafe, roast-meat shop, noodle shop) spilling warm light!
        plan = ["conv_3d", "open_bingsutt", "open_roast", "noodle_stall", "open_bingsutt", "lobby", "shutter"]
    elif prefix == "arc_nr":
        # Near-right hero corridor (right side of Shot 05 / f1150!):
        # 3 glowing warm open ground-floor shops (Bing Sutt cafe, Roast Meat, Noodle Stall) + realistic Kowloon rhythm!
        plan = ["open_bingsutt", "open_roast", "half_shutter", "noodle_stall", "lobby", "shutter_green"]
    elif prefix == "arc_fl":
        # Far-left block (x=-42..-9): rightmost bay (bi == n_bays - 1, right beside Kam Wah Cafe!) MUST be shutter!
        plan = ["shutter", "noodle_stall", "shutter_green", "lobby", "watch_shop", "half_shutter", "shutter"]
    else:
        plan = ["shutter_green", "lobby", "shutter", "half_shutter", "noodle_stall", "shutter"]

    def _face_quad(qname, qx0, qx1, qy, qz0, qz1, qmat):
        if face_dir < 0:
            vs = [(qx0, qy, qz0), (qx1, qy, qz0), (qx1, qy, qz1), (qx0, qy, qz1)]
        else:
            vs = [(qx1, qy, qz0), (qx0, qy, qz0), (qx0, qy, qz1), (qx1, qy, qz1)]
        add_quad_uv(nm(qname), col, vs, qmat)

    for bi in range(n_bays):
        bx0 = x0 + bi * bw
        bx1 = bx0 + bw
        # Tiled colonnade pier between bays
        pier_mat = mats["tile_celadon"] if (bi + seed) % 2 == 0 else mats["tile_cream"]
        fast_box(nm(f"{prefix}_pier_{bi}"), col, bx0, bx0 + 0.46, y_face + face_dir * 0.06, y_face - face_dir * 2.8, z0, z_ceil, pier_mat)
        ix0, ix1 = bx0 + 0.46, bx1 - 0.08
        icx = (ix0 + ix1) * 0.5
        btype = plan[bi % len(plan)]
        # Guarantee rightmost bay of arc_fl (beside Kam Wah Cafe in f1060) is closed corrugated shutter!
        if prefix == "arc_fl" and bi == n_bays - 1:
            btype = "shutter"

        if btype == "conv_3d":
            # THE ONLY RECOGNIZABLE STRIPED CONVENIENCE STORE (real 3D recessed shelves + magazine rack!)
            y_in = y_face - face_dir * 0.35
            y_dp = y_face - face_dir * 2.70
            # Floor, ceiling, side walls
            fast_box(nm(f"{prefix}_c_flr"), col, ix0, ix1, y_face, y_dp, z0 - 0.05, z0 + 0.02, mats["pharm_floor"])
            fast_box(nm(f"{prefix}_c_wl"), col, ix0 - 0.05, ix0 + 0.04, y_in, y_dp, z0, 3.02, mats["pharm_back_matte"])
            fast_box(nm(f"{prefix}_c_wr"), col, ix1 - 0.04, ix1 + 0.05, y_in, y_dp, z0, 3.02, mats["pharm_back_matte"])
            # Narrow green / orange / red convenience header stripes directly above glass
            y_st = y_face + face_dir * 0.06
            fast_box(nm(f"{prefix}_st_g"), col, ix0, ix1, y_st, y_face - face_dir * 0.12, 2.84, 3.02, mats["stripe_green"])
            fast_box(nm(f"{prefix}_st_o"), col, ix0, ix1, y_st, y_face - face_dir * 0.12, 2.74, 2.84, mats["stripe_orange"])
            fast_box(nm(f"{prefix}_st_r"), col, ix0, ix1, y_st, y_face - face_dir * 0.12, 2.66, 2.74, mats["stripe_red"])
            # Real 3D recessed product shelving inside (back wall + right side beverage cooler shelves!)
            y_sh0 = y_face - face_dir * 2.15
            y_sh1 = y_face - face_dir * 2.53
            add_3d_pharmacy_shelf_unit(
                f"{prefix}_conv_sh", col,
                ix0 + 0.14, ix1 - 0.14, min(y_sh0, y_sh1), max(y_sh0, y_sh1), z0, 2.38,
                face_axis="Y", face_sign=face_dir, n_levels=5, mats=mats, seed=seed + 91, density=0.82,
            )
            add_3d_pharmacy_shelf_unit(
                f"{prefix}_conv_shr", col,
                ix1 - 0.44, ix1 - 0.06, min(y_face - face_dir * 0.55, y_face - face_dir * 2.10), max(y_face - face_dir * 0.55, y_face - face_dir * 2.10), z0, 2.35,
                face_axis="X", face_sign=-1.0, n_levels=5, mats=mats, seed=seed + 92, density=0.84,
            )
            # Front counter & recessed clear glass + aluminum mullions
            fast_box(nm(f"{prefix}_c_cnt"), col, ix0 + 0.25, ix0 + 1.85, y_face - face_dir * 0.90, y_face - face_dir * 1.38, z0, z0 + 0.95, mats["stainless"])
            fast_box(nm(f"{prefix}_c_gl"), col, ix0 + 0.05, ix0 + 2.45, y_in - 0.01, y_in + 0.01, z0 + 0.04, 2.64, mats["shop_glass"])
            add_batched_beams(nm(f"{prefix}_c_ml"), col, [
                ((ix0 + 0.05, y_in, z0), (ix0 + 0.05, y_in, 2.66), 0.022),
                ((ix0 + 2.45, y_in, z0), (ix0 + 2.45, y_in, 2.66), 0.022),
                ((ix1 - 0.05, y_in, z0), (ix1 - 0.05, y_in, 2.66), 0.022),
            ], mats["alum_frame"], sides=4)
            # Physical ceiling fluorescent battens & toned-down overhead fill (~45% dimmer -> blends into rainy Mong Kok!)
            add_ceiling_batten_fixture(nm(f"{prefix}_c_bat"), col, (ix0 + 0.5, y_face - face_dir * 1.15, 2.90), (ix1 - 0.5, y_face - face_dir * 1.15, 2.90), mats["alum_frame"], mats["batten_4500k"])
            add_helper_light(nm(f"{prefix}_c_lit"), col, "AREA", (icx, y_face - face_dir * 1.25, 2.82), (0.96, 0.93, 0.86), 88.0, size=3.2, size_y=1.4)
            # Outdoor street-side angled magazine/newspaper rack (classic 05 lower-left detail!)
            y_rk = y_face + face_dir * 0.42
            fast_box(nm(f"{prefix}_mag_fr"), col, ix0 + 0.25, ix0 + 1.45, y_rk - 0.14, y_rk + 0.14, z0, z0 + 1.18, mats["dark_metal"])
            _face_quad(f"{prefix}_mag_q", ix0 + 0.28, ix0 + 1.42, y_rk + face_dir * 0.15, z0 + 0.12, z0 + 1.16, mats["kiosk_mag"])
            # Weathered fascia sign (lowered ~40% emission + corroded casing!)
            build_hk_sign(
                f"{prefix}_fas_{bi}", col, mats,
                center=(icx, y_face + face_dir * 0.14, 3.45),
                width=(ix1 - ix0) * 0.90, height=0.78, depth=0.22,
                axis="Y", tex_key="fascia_convenience", emit_strength=1.25, rusty_case=True,
            )

        elif btype == "shutter" or btype == "shutter_green":
            # Rolled-down weathered corrugated steel shutter + overhead shutter roller box
            y_sh = y_face - face_dir * 0.22
            smat = mats["shutter_green"] if btype == "shutter_green" else mats["shutter"]
            _face_quad(f"{prefix}_shut_{bi}", ix0, ix1, y_sh, z0 + 0.02, 2.98, smat)
            fast_box(nm(f"{prefix}_sbox_{bi}"), col, ix0, ix1, y_face, y_face - face_dir * 0.34, 2.78, 3.04, mats["dark_metal"])

        elif btype == "half_shutter":
            # Half-closed corrugated steel shutter (z=1.18..2.98) over dim shadowed shop/storage bay!
            y_sh = y_face - face_dir * 0.22
            _face_quad(f"{prefix}_hshut_{bi}", ix0, ix1, y_sh, 1.15, 2.98, mats["shutter"])
            fast_box(nm(f"{prefix}_hsbox_{bi}"), col, ix0, ix1, y_face, y_face - face_dir * 0.34, 2.78, 3.04, mats["dark_metal"])
            # Dim recessed room behind lower opening + stacked crates + bare low-watt warm bulb
            fast_box(nm(f"{prefix}_hflr_{bi}"), col, ix0, ix1, y_face, y_face - face_dir * 2.5, z0 - 0.04, z0 + 0.02, mats["concrete_dark"])
            for ci, cx_c in enumerate((ix0 + 0.55, ix0 + 1.15, ix1 - 0.70)):
                fast_box(nm(f"{prefix}_hcr_{bi}_{ci}"), col, cx_c - 0.22, cx_c + 0.22, y_face - face_dir * 0.85, y_face - face_dir * 1.35, z0 + 0.02, z0 + 0.56 + (ci % 2) * 0.28, mats["crate_blue" if ci % 2 else "crate_red"])
            add_helper_light(nm(f"{prefix}_hlit_{bi}"), col, "POINT", (icx, y_face - face_dir * 1.35, 2.15), (1.00, 0.72, 0.36), 45.0, size=0.25)

        elif btype == "lobby":
            # Dark tiled Tong Lau residential lobby entrance (recessed 2.2m vestibule + mailboxes + warm stair light!)
            y_dp = y_face - face_dir * 2.40
            fast_box(nm(f"{prefix}_lflr_{bi}"), col, ix0, ix1, y_face, y_dp, z0 - 0.04, z0 + 0.02, mats["cafe_floor"])
            fast_box(nm(f"{prefix}_lwl_{bi}"), col, ix0 - 0.04, ix0 + 0.06, y_face - face_dir * 0.10, y_dp, z0, 3.02, mats["tile_cream"])
            fast_box(nm(f"{prefix}_lwr_{bi}"), col, ix1 - 0.06, ix1 + 0.04, y_face - face_dir * 0.10, y_dp, z0, 3.02, mats["tile_cream"])
            # Stainless steel mailbox bank mounted on side wall inside lobby
            _face_quad(f"{prefix}_lmail_{bi}", ix0 + 0.35, ix0 + 1.55, y_dp + face_dir * 0.05, z0 + 0.95, z0 + 1.95, mats["lobby_mail"])
            # Welded metal residential security grille gate (recessed 0.55m)
            y_gt = y_face - face_dir * 0.55
            gsegs = [
                ((ix0 + 0.10, y_gt, z0), (ix0 + 0.10, y_gt, 2.45), 0.020),
                ((ix1 - 0.10, y_gt, z0), (ix1 - 0.10, y_gt, 2.45), 0.020),
                ((ix0 + 0.10, y_gt, 2.45), (ix1 - 0.10, y_gt, 2.45), 0.022),
            ]
            for gx_k in range(1, 9):
                gx = ix0 + 0.10 + gx_k * (ix1 - ix0 - 0.20) / 9.0
                gsegs.append(((gx, y_gt, z0 + 0.05), (gx, y_gt, 2.45), 0.009))
            add_batched_beams(nm(f"{prefix}_lgate_{bi}"), col, gsegs, mats["dark_metal"], sides=4)
            # Warm stairwell ceiling light spilling softly out through metal grille
            bkit.add_cylinder(nm(f"{prefix}_llmp_{bi}"), col, (icx, y_face - face_dir * 1.45, 2.78), 0.10, 0.06, mats["batten_warm"], verts=10)
            add_helper_light(nm(f"{prefix}_llit_{bi}"), col, "POINT", (icx, y_face - face_dir * 1.45, 2.55), (1.00, 0.68, 0.28), 75.0, size=0.22)

        elif btype == "watch_shop":
            # Small dim HK watch & electronics repair shop (recessed glass, workbench, warm desk lamp!)
            y_in = y_face - face_dir * 0.35
            y_dp = y_face - face_dir * 2.60
            fast_box(nm(f"{prefix}_wflr_{bi}"), col, ix0, ix1, y_face, y_dp, z0 - 0.04, z0 + 0.02, mats["cafe_floor"])
            fast_box(nm(f"{prefix}_wcnt_{bi}"), col, ix0 + 0.35, ix1 - 0.35, y_face - face_dir * 1.10, y_face - face_dir * 1.65, z0, z0 + 0.94, mats["wood_dark"])
            fast_box(nm(f"{prefix}_wcase_{bi}"), col, ix0 + 0.45, ix1 - 0.45, y_face - face_dir * 1.12, y_face - face_dir * 1.58, z0 + 0.94, z0 + 1.24, mats["shop_glass"])
            fast_box(nm(f"{prefix}_wgl_{bi}"), col, ix0 + 0.06, ix1 - 0.06, y_in - 0.01, y_in + 0.01, z0 + 0.06, 2.72, mats["shop_glass"])
            add_ceiling_batten_fixture(nm(f"{prefix}_wbat_{bi}"), col, (ix0 + 0.6, y_face - face_dir * 1.35, 2.86), (ix1 - 0.6, y_face - face_dir * 1.35, 2.86), mats["dark_metal"], mats["batten_warm"])
            add_helper_light(nm(f"{prefix}_wlit_{bi}"), col, "AREA", (icx, y_face - face_dir * 1.35, 2.65), (1.00, 0.78, 0.46), 80.0, size=2.4, size_y=1.0)
            build_hk_sign(
                f"{prefix}_fas_{bi}", col, mats,
                center=(icx, y_face + face_dir * 0.14, 3.45),
                width=(ix1 - ix0) * 0.88, height=0.76, depth=0.22,
                axis="Y", tex_key="fascia_watch_repair", emit_strength=1.25, rusty_case=True,
            )

        elif btype == "open_bingsutt":
            # Warm glowing late-night Hong Kong Bing Sutt / Cafe with rich 3D retail depth for Shot 05!
            y_in = y_face - face_dir * 0.35
            y_dp = y_face - face_dir * 3.40
            fast_box(nm(f"{prefix}_bs_flr_{bi}"), col, ix0, ix1, y_face, y_dp, z0 - 0.04, z0 + 0.02, mats["cafe_floor"])
            fast_box(nm(f"{prefix}_bs_bk_{bi}"),  col, ix0, ix1, y_dp - face_dir * 0.14, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_bs_wl_{bi}"),  col, ix0 - 0.04, ix0 + 0.05, y_face - face_dir * 0.10, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_bs_wr_{bi}"),  col, ix1 - 0.05, ix1 + 0.04, y_face - face_dir * 0.10, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            # Rear pass-through stainless counter + milk-tea urns + stacked ceramic bowls
            fast_box(nm(f"{prefix}_bs_cnt_{bi}"), col, ix0 + 0.35, ix1 - 0.35, y_face - face_dir * 2.25, y_face - face_dir * 2.85, z0, z0 + 0.96, mats["stainless"])
            for ui, ux_u in enumerate((ix0 + 0.85, ix0 + 1.25)):
                bkit.add_cylinder(nm(f"{prefix}_bs_urn_{bi}_{ui}"), col, (ux_u, y_face - face_dir * 2.52, z0 + 1.22), 0.12, 0.46, mats["stainless"], verts=12)
            # Front stainless & glowing glass bakery/pastry display showcase near doorway (clearly readable at grazing angle!)
            fast_box(nm(f"{prefix}_bs_scb_{bi}"), col, ix0 + 0.25, ix0 + 1.95, y_face - face_dir * 0.56, y_face - face_dir * 1.10, z0, z0 + 0.86, mats["stainless"])
            fast_box(nm(f"{prefix}_bs_scg_{bi}"), col, ix0 + 0.25, ix0 + 1.95, y_face - face_dir * 0.56, y_face - face_dir * 1.10, z0 + 0.86, z0 + 1.46, mats["shop_glass"])
            fast_box(nm(f"{prefix}_bs_sct_{bi}"), col, ix0 + 0.24, ix0 + 1.96, y_face - face_dir * 0.55, y_face - face_dir * 1.11, z0 + 1.46, z0 + 1.50, mats["alum_frame"])
            fast_box(nm(f"{prefix}_bs_scs_{bi}"), col, ix0 + 0.30, ix0 + 1.90, y_face - face_dir * 0.62, y_face - face_dir * 1.04, z0 + 1.14, z0 + 1.17, mats["stainless"])
            add_beam(nm(f"{prefix}_bs_scl_{bi}"), col, (ix0 + 0.36, y_face - face_dir * 0.82, z0 + 1.43), (ix0 + 1.84, y_face - face_dir * 0.82, z0 + 1.43), radius=0.014, mat=mats["batten_warm"], sides=8)
            for pi_b in range(5):
                bkit.add_cylinder(nm(f"{prefix}_bs_tr_{bi}_{pi_b}"), col, (ix0 + 0.48 + pi_b * 0.31, y_face - face_dir * 0.82, z0 + 1.22), 0.095, 0.08, mats["ceramic_w"] if pi_b % 2 == 0 else mats["wood_chop"], verts=10)
            # 3D multi-tier shelving unit mounted along visible +X interior side wall (facing -X directly into Shot 05 camera!)
            sh_y0, sh_y1 = sorted((y_face - face_dir * 0.55, y_face - face_dir * 2.15))
            add_3d_pharmacy_shelf_unit(
                f"{prefix}_bs_sh_{bi}", col,
                ix1 - 0.44, ix1 - 0.06, sh_y0, sh_y1, z0, 2.25,
                face_axis="X", face_sign=-1.0, n_levels=4, mats=mats, seed=seed + 131 + bi, density=0.82,
            )
            # Framed hand-lettered menu plaques on rear wall & visible +X side wall + hanging menu strips!
            _face_quad(f"{prefix}_bs_plqb_{bi}", ix0 + 0.85, ix1 - 0.85, y_dp + face_dir * 0.17, 1.58, 2.38, mats["cafe_plaque_0"])
            add_quad_uv(
                nm(f"{prefix}_bs_plqs_{bi}"), col,
                [(ix1 - 0.07, y_face - face_dir * 0.65, 2.30), (ix1 - 0.07, y_face - face_dir * 2.05, 2.30),
                 (ix1 - 0.07, y_face - face_dir * 2.05, 2.86), (ix1 - 0.07, y_face - face_dir * 0.65, 2.86)],
                mats["cafe_plaque_1"],
            )
            # Hanging paper menu strips suspended across front ceiling (classic HK Bing Sutt silhouette!)
            for mi_s in range(5):
                mx_s = ix0 + 0.55 + mi_s * 0.68
                fast_box(nm(f"{prefix}_bs_mstr_{bi}_{mi_s}"), col, mx_s - 0.09, mx_s + 0.09, y_face - face_dir * 0.50, y_face - face_dir * 0.52, 2.02, 2.58, mats["price_tag_y"] if mi_s % 2 == 0 else mats["ceramic_w"])
            # 2 Formica cafe tables + red vinyl stools + cups visible through recessed clear glazing
            for ti, tx_t in enumerate((ix0 + 1.25, ix1 - 1.15)):
                ty_t = y_face - face_dir * 1.55
                bkit.add_cylinder(nm(f"{prefix}_bs_tbl_{bi}_{ti}"), col, (tx_t, ty_t, z0 + 0.75), 0.36, 0.036, mats["formica_top"], verts=16)
                bkit.add_cylinder(nm(f"{prefix}_bs_tlg_{bi}_{ti}"), col, (tx_t, ty_t, z0 + 0.37), 0.028, 0.74, mats["dark_metal"], verts=8)
                for sgn_s in (-0.42, 0.42):
                    bkit.add_cylinder(nm(f"{prefix}_bs_st_{bi}_{ti}_{int(sgn_s*10)}"), col, (tx_t + sgn_s, ty_t, z0 + 0.46), 0.145, 0.04, mats["vinyl_red"], verts=12)
            # Seated late-night diner silhouette inside Bing Sutt
            add_human_silhouette(
                f"{prefix}_bs_din_{bi}", col, (ix0 + 0.85, y_face - face_dir * 1.55, z0 + 0.02),
                yaw_deg=-86.0, coat_mat=mats["diner_coat_1"], mats=mats, seated=True, lean_deg=14.0, pose="eating",
            )
            # Recessed clear storefront glazing + aluminum mullions + open doorway
            fast_box(nm(f"{prefix}_bs_gl_{bi}"), col, ix0 + 0.06, ix1 - 1.25, y_in - 0.01, y_in + 0.01, z0 + 0.28, 2.66, mats["shop_glass"])
            fast_box(nm(f"{prefix}_bs_kk_{bi}"), col, ix0 + 0.06, ix1 - 1.25, y_in - 0.04, y_in + 0.04, z0, z0 + 0.28, mats["tile_cream"])
            add_batched_beams(nm(f"{prefix}_bs_ml_{bi}"), col, [
                ((ix0 + 0.06, y_in, z0), (ix0 + 0.06, y_in, 2.68), 0.022),
                ((icx, y_in, z0), (icx, y_in, 2.68), 0.020),
                ((ix1 - 1.25, y_in, z0), (ix1 - 1.25, y_in, 2.68), 0.022),
                ((ix1 - 0.06, y_in, z0), (ix1 - 0.06, y_in, 2.68), 0.022),
                ((ix0 + 0.06, y_in, 2.68), (ix1 - 0.06, y_in, 2.68), 0.024),
            ], mats["alum_frame"], sides=4)
            # Red wet rain awning projecting out over sidewalk
            fast_box(nm(f"{prefix}_bs_awn_{bi}"), col, ix0 - 0.04, ix1 + 0.04, y_face, y_face + face_dir * 0.92, 2.68, 2.86, mats["awning_red"])
            # Warm 3000K interior ceiling battens + warm pavement wash AREA light!
            add_ceiling_batten_fixture(nm(f"{prefix}_bs_bat1_{bi}"), col, (ix0 + 0.45, y_face - face_dir * 1.05, 2.88), (ix1 - 0.45, y_face - face_dir * 1.05, 2.88), mats["alum_frame"], mats["batten_warm"])
            add_ceiling_batten_fixture(nm(f"{prefix}_bs_bat2_{bi}"), col, (ix0 + 0.45, y_face - face_dir * 2.20, 2.88), (ix1 - 0.45, y_face - face_dir * 2.20, 2.88), mats["alum_frame"], mats["batten_4500k"])
            add_helper_light(nm(f"{prefix}_bs_in_{bi}"), col, "AREA", (icx, y_face - face_dir * 1.45, 2.74), (1.00, 0.76, 0.40), 260.0, size=3.4, size_y=1.6)
            add_helper_light(nm(f"{prefix}_bs_sp_{bi}"), col, "AREA", (icx, y_face + face_dir * 0.55, 2.45), (1.00, 0.72, 0.34), 190.0, size=3.2, size_y=1.0, rot=(math.radians(-28.0 * face_dir), 0.0, 0.0))
            build_hk_sign(
                f"{prefix}_fas_{bi}", col, mats,
                center=(icx, y_face + face_dir * 0.16, 3.38),
                width=(ix1 - ix0) * 0.94, height=0.84, depth=0.24,
                axis="Y", tex_key="fascia_bingsutt_r", emit_strength=1.48,
                under_batten=True, rusty_case=True,
            )

        elif btype == "open_roast":
            # Warm glowing late-night Cantonese Roast Meat & Siu Mei shop with rich 3D retail depth for Shot 05!
            y_in = y_face - face_dir * 0.32
            y_dp = y_face - face_dir * 3.10
            fast_box(nm(f"{prefix}_rm_flr_{bi}"), col, ix0, ix1, y_face, y_dp, z0 - 0.04, z0 + 0.02, mats["cafe_floor"])
            fast_box(nm(f"{prefix}_rm_bk_{bi}"),  col, ix0, ix1, y_dp - face_dir * 0.14, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_rm_wl_{bi}"),  col, ix0 - 0.04, ix0 + 0.05, y_face - face_dir * 0.10, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_rm_wr_{bi}"),  col, ix1 - 0.05, ix1 + 0.04, y_face - face_dir * 0.10, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            # Stainless chopping counter + wooden block + clear glowing glass showcase + hanging roast ducks & char siu!
            fast_box(nm(f"{prefix}_rm_cnt_{bi}"), col, ix0 + 0.15, ix1 - 1.20, y_face - face_dir * 0.35, y_face - face_dir * 1.15, z0, z0 + 0.96, mats["stainless"])
            fast_box(nm(f"{prefix}_rm_gl_{bi}"),  col, ix0 + 0.15, ix1 - 1.20, y_in - 0.01, y_in + 0.01, z0 + 0.96, 2.48, mats["shop_glass"])
            bkit.add_cylinder(nm(f"{prefix}_rm_chop_{bi}"), col, (ix0 + 1.10, y_face - face_dir * 0.85, z0 + 1.05), 0.20, 0.12, mats["wood_chop"], verts=14)
            add_beam(nm(f"{prefix}_rm_rail_{bi}"), col, (ix0 + 0.22, y_face - face_dir * 0.62, 2.15), (ix1 - 1.28, y_face - face_dir * 0.62, 2.15), radius=0.013, mat=mats["stainless"], sides=8)
            for di, dx_r in enumerate((ix0 + 0.55, ix0 + 0.92, ix0 + 1.32, ix0 + 1.72)):
                add_sculpted_roast_duck(f"{prefix}_rdk_{bi}_{di}", col, (dx_r, y_face - face_dir * 0.62, 2.15), 180.0 + (di * 19 - 25), 3.0, 0.98, mats["roast_duck"], mats["stainless"], seed=80 + di)
            for ci, cx_r in enumerate((ix0 + 2.08, ix0 + 2.34)):
                add_sculpted_char_siu(f"{prefix}_rcs_{bi}_{ci}", col, (cx_r, y_face - face_dir * 0.62, 2.15), 180.0 - ci * 14, 0.96, mats["char_siu"], mats["stainless"], seed=95 + ci)
            # Rear prep stainless counter + stacked ceramic bowls + 3D shelving along visible +X side wall!
            fast_box(nm(f"{prefix}_rm_rcnt_{bi}"), col, ix0 + 0.25, ix1 - 0.55, y_dp + face_dir * 0.72, y_dp + face_dir * 0.16, z0, z0 + 0.92, mats["stainless"])
            sh_y0, sh_y1 = sorted((y_face - face_dir * 0.55, y_face - face_dir * 2.35))
            add_3d_pharmacy_shelf_unit(
                f"{prefix}_rm_sh_{bi}", col,
                ix1 - 0.42, ix1 - 0.06, sh_y0, sh_y1, z0, 2.15,
                face_axis="X", face_sign=-1.0, n_levels=4, mats=mats, seed=seed + 151 + bi, density=0.78,
            )
            # Framed Cantonese menu plaques + hanging vertical red/yellow menu strips facing Shot 05 camera!
            _face_quad(f"{prefix}_rm_plqb_{bi}", ix0 + 0.65, ix1 - 0.65, y_dp + face_dir * 0.17, 1.55, 2.38, mats["cafe_plaque_1"])
            for mi_r in range(6):
                my_r = y_face - face_dir * (0.60 + mi_r * 0.34)
                fast_box(nm(f"{prefix}_rm_mstr_{bi}_{mi_r}"), col, ix1 - 0.10, ix1 - 0.06, my_r - 0.08, my_r + 0.08, 2.22, 2.78, mats["vinyl_red"] if mi_r % 2 == 0 else mats["price_tag_y"])
            # Standing roast-shop attendant silhouette behind counter
            add_human_silhouette(
                f"{prefix}_rm_att_{bi}", col, (icx - 0.20, y_face - face_dir * 1.65, z0 + 0.02),
                yaw_deg=12.0 if face_dir > 0 else 172.0, coat_mat=mats["diner_coat_0"], mats=mats, seated=False, lean_deg=5.0,
            )
            # Green rain awning + warm 2800K display bulbs + golden pavement wash light!
            fast_box(nm(f"{prefix}_rm_awn_{bi}"), col, ix0 - 0.04, ix1 + 0.04, y_face, y_face + face_dir * 0.88, 2.68, 2.86, mats["awning_green"])
            for li, lx_r in enumerate((ix0 + 0.85, ix0 + 1.85)):
                bkit.add_cylinder(nm(f"{prefix}_rm_blb_{bi}_{li}"), col, (lx_r, y_face - face_dir * 0.58, 2.36), 0.042, 0.06, mats["batten_warm"], verts=10)
            add_ceiling_batten_fixture(nm(f"{prefix}_rm_bat_{bi}"), col, (ix0 + 0.55, y_face - face_dir * 1.85, 2.88), (ix1 - 0.55, y_face - face_dir * 1.85, 2.88), mats["alum_frame"], mats["batten_warm"])
            add_helper_light(nm(f"{prefix}_rm_in_{bi}"), col, "AREA", (icx, y_face - face_dir * 1.15, 2.68), (1.00, 0.66, 0.24), 255.0, size=3.2, size_y=1.4)
            add_helper_light(nm(f"{prefix}_rm_sp_{bi}"), col, "AREA", (icx, y_face + face_dir * 0.55, 2.42), (1.00, 0.64, 0.24), 185.0, size=3.0, size_y=1.0, rot=(math.radians(-28.0 * face_dir), 0.0, 0.0))
            build_hk_sign(
                f"{prefix}_fas_{bi}", col, mats,
                center=(icx, y_face + face_dir * 0.16, 3.38),
                width=(ix1 - ix0) * 0.94, height=0.84, depth=0.24,
                axis="Y", tex_key="fascia_roast_r", emit_strength=1.48,
                under_batten=True, rusty_case=True,
            )

        elif btype == "noodle_stall":
            # Warm late-night HK noodle / congee shop with rich 3D retail depth (counter, glass case, shelves, tiled rear wall!)
            y_dp = y_face - face_dir * 3.05
            fast_box(nm(f"{prefix}_nflr_{bi}"), col, ix0, ix1, y_face, y_dp, z0 - 0.04, z0 + 0.02, mats["cafe_floor"])
            fast_box(nm(f"{prefix}_nbk_{bi}"),  col, ix0, ix1, y_dp - face_dir * 0.14, y_dp, z0, 3.04, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_nwl_{bi}"),  col, ix0 - 0.04, ix0 + 0.06, y_face - face_dir * 0.10, y_dp, z0, 3.02, mats["cafe_tile_wall"])
            fast_box(nm(f"{prefix}_nwr_{bi}"),  col, ix1 - 0.06, ix1 + 0.04, y_face - face_dir * 0.10, y_dp, z0, 3.02, mats["cafe_tile_wall"])
            # Stainless noodle counter + glowing glass ingredient display case + steaming stockpot + bowls!
            fast_box(nm(f"{prefix}_ncnt_{bi}"), col, ix0 + 0.24, ix1 - 0.65, y_face - face_dir * 0.85, y_face - face_dir * 1.55, z0, z0 + 0.96, mats["stainless"])
            fast_box(nm(f"{prefix}_ngls_{bi}"), col, ix0 + 0.30, ix0 + 1.85, y_face - face_dir * 0.88, y_face - face_dir * 1.38, z0 + 0.96, z0 + 1.48, mats["shop_glass"])
            fast_box(nm(f"{prefix}_nglt_{bi}"), col, ix0 + 0.29, ix0 + 1.86, y_face - face_dir * 0.87, y_face - face_dir * 1.39, z0 + 1.48, z0 + 1.52, mats["alum_frame"])
            add_beam(nm(f"{prefix}_ngll_{bi}"), col, (ix0 + 0.38, y_face - face_dir * 1.12, z0 + 1.45), (ix0 + 1.76, y_face - face_dir * 1.12, z0 + 1.45), radius=0.014, mat=mats["batten_warm"], sides=8)
            bkit.add_cylinder(nm(f"{prefix}_npot_{bi}"), col, (ix1 - 1.05, y_face - face_dir * 1.18, z0 + 1.16), 0.18, 0.38, mats["stainless"], verts=14)
            for bi_n in range(3):
                bkit.add_cylinder(nm(f"{prefix}_nbwl_{bi}_{bi_n}"), col, (ix0 + 0.58 + bi_n * 0.34, y_face - face_dir * 1.12, z0 + 1.08), 0.085, 0.12, mats["ceramic_w"], verts=10)
            # 3D wall shelving along visible +X interior side wall + hanging menu strips & rear menu plaque!
            sh_y0, sh_y1 = sorted((y_face - face_dir * 0.50, y_face - face_dir * 2.25))
            add_3d_pharmacy_shelf_unit(
                f"{prefix}_nsh_{bi}", col,
                ix1 - 0.42, ix1 - 0.06, sh_y0, sh_y1, z0, 2.20,
                face_axis="X", face_sign=-1.0, n_levels=4, mats=mats, seed=seed + 171 + bi, density=0.80,
            )
            _face_quad(f"{prefix}_nplq_{bi}", ix0 + 0.70, ix1 - 0.70, y_dp + face_dir * 0.17, 1.50, 2.35, mats["cafe_plaque_0"])
            for mi_n in range(5):
                mx_n = ix0 + 0.50 + mi_n * 0.65
                fast_box(nm(f"{prefix}_nmstr_{bi}_{mi_n}"), col, mx_n - 0.08, mx_n + 0.08, y_face - face_dir * 0.42, y_face - face_dir * 0.44, 2.00, 2.55, mats["price_tag_y"] if mi_n % 2 == 0 else mats["vinyl_red"])
            for si, sx_s in enumerate((icx - 0.70, icx + 0.15, icx + 0.90)):
                bkit.add_cylinder(nm(f"{prefix}_nst_{bi}_{si}"), col, (sx_s, y_face - face_dir * 0.48, z0 + 0.46), 0.15, 0.04, mats["vinyl_red"], verts=12)
                bkit.add_cylinder(nm(f"{prefix}_nsl_{bi}_{si}"), col, (sx_s, y_face - face_dir * 0.48, z0 + 0.23), 0.02, 0.45, mats["stainless"], verts=6)
            # Hanging warm pendant lamps + ceiling batten + attendant silhouette
            add_human_silhouette(
                f"{prefix}_natt_{bi}", col, (icx - 0.25, y_face - face_dir * 1.95, z0 + 0.02),
                yaw_deg=8.0 if face_dir > 0 else 174.0, coat_mat=mats["diner_coat_2"], mats=mats, seated=False, lean_deg=6.0,
            )
            for li_n, lx_n in enumerate((icx - 0.75, icx + 0.75)):
                bkit.add_cylinder(nm(f"{prefix}_nlmp_{bi}_{li_n}"), col, (lx_n, y_face - face_dir * 1.05, 2.48), 0.11, 0.08, mats["batten_warm"], verts=10)
            add_ceiling_batten_fixture(nm(f"{prefix}_nbat_{bi}"), col, (ix0 + 0.45, y_face - face_dir * 2.10, 2.86), (ix1 - 0.45, y_face - face_dir * 2.10, 2.86), mats["alum_frame"], mats["batten_warm"])
            add_helper_light(nm(f"{prefix}_nlit_{bi}"), col, "AREA", (icx, y_face - face_dir * 1.25, 2.58), (1.00, 0.68, 0.28), 185.0, size=2.8, size_y=1.4)
            build_hk_sign(
                f"{prefix}_fas_{bi}", col, mats,
                center=(icx, y_face + face_dir * 0.14, 3.45),
                width=(ix1 - ix0) * 0.88, height=0.76, depth=0.22,
                axis="Y", tex_key="fascia_noodle_stall", emit_strength=1.30, rusty_case=True,
            )

        else:  # kiosk (newspaper / cigarette kiosk & dim herbal corner)
            y_sh = y_face - face_dir * 0.25
            _face_quad(f"{prefix}_kshut_{bi}", ix0 + 1.9, ix1, y_sh, z0 + 0.02, 2.98, mats["shutter"])
            # Wooden newsstand kiosk counter & magazine display
            fast_box(nm(f"{prefix}_kbox_{bi}"), col, ix0 + 0.08, ix0 + 1.82, y_face + face_dir * 0.35, y_face - face_dir * 0.55, z0, z0 + 0.96, mats["wood_dark"])
            _face_quad(f"{prefix}_kmag_{bi}", ix0 + 0.14, ix0 + 1.76, y_face + face_dir * 0.37, z0 + 0.15, z0 + 1.15, mats["kiosk_mag"])
            fast_box(nm(f"{prefix}_kroof_{bi}"), col, ix0 + 0.04, ix0 + 1.88, y_face + face_dir * 0.55, y_face - face_dir * 0.35, 2.28, 2.42, mats["awning_green"])
            add_helper_light(nm(f"{prefix}_klit_{bi}"), col, "POINT", (ix0 + 0.95, y_face + face_dir * 0.10, 2.15), (1.00, 0.78, 0.44), 65.0, size=0.18)


# ---------------------------------------------------------------------------
# A3. ILLUMINATED 3-ZONE GRITTY CENTRAL ALLEY CANYON (x=-1.2..+2.8, y=15.2..58.0)
# ---------------------------------------------------------------------------
def add_slatted_crate(name, col, loc, yaw_deg, tilt_deg, mat):
    """Authentic slatted Hong Kong plastic market crate (angled & weathered, never rigid orthogonal cube!)."""
    root = bpy.data.objects.new(nm(name), None)
    root.location = loc
    root.rotation_euler = (math.radians(tilt_deg), 0.0, math.radians(yaw_deg))
    col.objects.link(root)

    bm = bmesh.new()
    w, d, h = 0.42, 0.52, 0.32
    t = 0.022
    # Bottom floor + 4 vertical corner posts + top & mid perimeter rims (authentic open-slat market crate silhouette!)
    parts = [
        (0.0, 0.0, 0.012, w, d, 0.024),
        (0.0, -d * 0.5 + t * 0.5, h - 0.025, w, t, 0.05),
        (0.0, +d * 0.5 - t * 0.5, h - 0.025, w, t, 0.05),
        (-w * 0.5 + t * 0.5, 0.0, h - 0.025, t, d, 0.05),
        (+w * 0.5 - t * 0.5, 0.0, h - 0.025, t, d, 0.05),
        (0.0, -d * 0.5 + t * 0.5, h * 0.46, w, t * 0.85, 0.045),
        (0.0, +d * 0.5 - t * 0.5, h * 0.46, w, t * 0.85, 0.045),
        (-w * 0.5 + t * 0.5, 0.0, h * 0.46, t * 0.85, d, 0.045),
        (+w * 0.5 - t * 0.5, 0.0, h * 0.46, t * 0.85, d, 0.045),
    ]
    for sx in (-w * 0.5 + 0.022, +w * 0.5 - 0.022):
        for sy in (-d * 0.5 + 0.022, +d * 0.5 - 0.022):
            parts.append((sx, sy, h * 0.5, 0.044, 0.044, h))
    for px, py, pz, sx, sy, sz in parts:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    me = bpy.data.meshes.new(nm(f"{name}_m"))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(nm(f"{name}_mesh"), me)
    o.parent = root
    col.objects.link(o)
    return root


def build_center_alley(col, mats, ac_meshes):
    al = L.NEON_ALLEY
    z0 = al["z"]                # -0.44
    y0, y1 = al["y0"] + 5.6, al["y1"]  # 20.8 .. 58.0
    xl, xr = al["x0"], al["x1"]        # -1.2, +2.8

    # Left & right deep Tong Lau alley walls (6 stories = 21m tall)
    # Leave real recessed doorway openings at Zone 2:
    #   * Left wall open kitchen doorway: y = 23.6..26.0, z = z0..2.35
    #   * Right wall open noodle doorway: y = 29.6..32.2, z = z0..2.35
    fast_box(nm("alley_wall_l_a"), col, -9.0, xl, y0, 23.6, z0 - 0.1, 34.5, mats["tile_cream"], uv_scale=1.0)
    fast_box(nm("alley_wall_l_b"), col, -9.0, xl, 26.0, y1, z0 - 0.1, 34.5, mats["tile_cream"], uv_scale=1.0)
    fast_box(nm("alley_wall_l_hi"), col, -9.0, xl, 23.6, 26.0, 2.38, 34.5, mats["tile_cream"], uv_scale=1.0)

    fast_box(nm("alley_wall_r_a"), col, xr, 11.2, y0, 29.6, z0 - 0.1, 35.5, mats["tile_celadon"], uv_scale=1.0)
    fast_box(nm("alley_wall_r_b"), col, xr, 11.2, 32.2, y1, z0 - 0.1, 35.5, mats["tile_celadon"], uv_scale=1.0)
    fast_box(nm("alley_wall_r_hi"), col, xr, 11.2, 29.6, 32.2, 2.38, 35.5, mats["tile_celadon"], uv_scale=1.0)

    # Damp dark algae/water-runoff wall stains & weathered chipped concrete base plinths along alley walls!
    fast_box(nm("al_plinth_l1"), col, xl, xl + 0.08, 15.2, 23.5, z0 - 0.04, z0 + 0.24, mats["concrete_chipped"])
    fast_box(nm("al_plinth_l2"), col, xl, xl + 0.08, 26.1, 44.0, z0 - 0.04, z0 + 0.24, mats["concrete_chipped"])
    fast_box(nm("al_plinth_r1"), col, xr - 0.08, xr, 15.2, 29.5, z0 - 0.04, z0 + 0.24, mats["concrete_chipped"])
    fast_box(nm("al_plinth_r2"), col, xr - 0.08, xr, 32.3, 44.0, z0 - 0.04, z0 + 0.24, mats["concrete_chipped"])
    for si, (sy0, sy1, sz1) in enumerate(((15.4, 20.2, 1.95), (20.8, 23.4, 1.65), (26.3, 31.8, 2.10), (32.8, 38.5, 1.85))):
        add_quad_uv(nm(f"al_stain_l_{si}"), col, [(xl + 0.012, sy1, z0 + 0.10), (xl + 0.012, sy0, z0 + 0.10), (xl + 0.012, sy0, sz1), (xl + 0.012, sy1, sz1)], mats["alley_stain"])
    for si, (sy0, sy1, sz1) in enumerate(((15.6, 21.2, 2.05), (22.0, 29.2, 1.80), (32.5, 38.2, 1.95))):
        add_quad_uv(nm(f"al_stain_r_{si}"), col, [(xr - 0.012, sy0, z0 + 0.10), (xr - 0.012, sy1, z0 + 0.10), (xr - 0.012, sy1, sz1), (xr - 0.012, sy0, sz1)], mats["alley_stain"])

    # --- ZONE 1 & 2 GRITTY KOWLOON ALLEY CLUTTER (strictly keeping central walking lane x=0.0..+1.6 clear!) ---
    # Irregularly stacked & angled slatted HK plastic market crates (red/blue/green/yellow, rotated ±8..28°!)
    crate_specs = [
        (xl + 0.28, 16.25, 0,  14.0, 0.0, mats["crate_red"]),
        (xl + 0.30, 16.28, 1,  -9.0, 0.0, mats["crate_blue"]),
        (xl + 0.29, 16.32, 2,  21.0, 0.0, mats["crate_yellow"]),
        (xl + 0.34, 16.92, 0, -18.0, 0.0, mats["crate_green"]),
        (xl + 0.56, 17.32, 0,  28.0, 18.0, mats["crate_red"]),   # empty tilted crate leaning near stack!
        (xl + 0.28, 20.15, 0,  11.0, 0.0, mats["crate_blue"]),
        (xl + 0.30, 20.18, 1, -15.0, 0.0, mats["crate_red"]),
        (xl + 0.30, 27.20, 0,  -8.0, 0.0, mats["crate_yellow"]),
        (xl + 0.32, 27.22, 1,  19.0, 0.0, mats["crate_green"]),
        (xr - 0.30, 17.05, 0, -14.0, 0.0, mats["crate_blue"]),
        (xr - 0.29, 17.08, 1,   7.0, 0.0, mats["crate_blue"]),
        (xr - 0.32, 17.72, 0,  24.0, 0.0, mats["crate_red"]),
        (xr - 0.28, 21.35, 0, -19.0, 0.0, mats["crate_green"]),
        (xr - 0.30, 21.38, 1,  12.0, 0.0, mats["crate_red"]),
        (xr - 0.32, 26.80, 0,  16.0, 0.0, mats["crate_yellow"]),
        (xr - 0.30, 33.40, 0, -11.0, 0.0, mats["crate_blue"]),
        (xr - 0.32, 33.45, 1,  22.0, 0.0, mats["crate_red"]),
    ]
    for ci, (cx_c, cy_c, tier, yaw_c, tilt_c, cmat) in enumerate(crate_specs):
        cz0 = z0 + 0.02 + tier * 0.315
        add_slatted_crate(f"al_crate_{ci}", col, (cx_c, cy_c, cz0), yaw_c, tilt_c, cmat)

    # Wet cardboard cartons & tied black garbage bags tucked organically near alley crate stacks!
    for gi, (gx, gy, gr) in enumerate((
        (xl + 0.26, 17.75, 0.22), (xl + 0.34, 18.08, 0.19),
        (xr - 0.28, 18.30, 0.23), (xl + 0.28, 22.40, 0.21),
        (xr - 0.28, 27.55, 0.22),
    )):
        bm_g = bmesh.new()
        res_g = bmesh.ops.create_uvsphere(bm_g, u_segments=10, v_segments=8, radius=1.0)
        for v in res_g["verts"]:
            wob = 1.0 + 0.14 * math.sin(v.co.x * 7.0 + gi) * math.cos(v.co.y * 6.0)
            v.co.x *= gr * wob
            v.co.y *= gr * 1.15 * wob
            v.co.z = (v.co.z * 0.5 + 0.5) * (gr * 1.55)
        me_g = bpy.data.meshes.new(nm(f"al_gbag_{gi}_m"))
        bm_g.to_mesh(me_g)
        bm_g.free()
        for p in me_g.polygons:
            p.use_smooth = True
        me_g.materials.append(mats["garbage_bag"])
        ob_g = bpy.data.objects.new(nm(f"al_gbag_{gi}"), me_g)
        ob_g.location = (gx, gy, z0 + 0.01)
        col.objects.link(ob_g)
    # Soggy flattened cardboard box stacked beside left crates
    fast_box(nm("al_card_0"), col, xl + 0.12, xl + 0.56, 20.55, 21.15, z0 + 0.02, z0 + 0.34, mats["cardboard_wet"])
    fast_box(nm("al_card_1"), col, xr - 0.54, xr - 0.12, 22.05, 22.55, z0 + 0.02, z0 + 0.28, mats["cardboard_wet"])

    # Slightly angled folding HK metal street tables & mismatched plastic stools tucked near alley doorways!
    fold_tables = [
        ("al_ftbl_0", (xl + 0.52, 19.35, z0 + 0.02),  11.0),
        ("al_ftbl_1", (xr - 0.54, 28.65, z0 + 0.02), -14.0),
        ("al_ftbl_2", (xr - 0.52, 32.85, z0 + 0.02),   9.0),
    ]
    for fname, (ftx, fty, ftz), fyaw in fold_tables:
        troot = bpy.data.objects.new(nm(fname), None)
        troot.location = (ftx, fty, ftz)
        troot.rotation_euler = (0.0, 0.0, math.radians(fyaw))
        col.objects.link(troot)
        top = fast_box(nm(f"{fname}_top"), col, -0.34, 0.34, -0.44, 0.44, 0.70, 0.74, mats["stainless"])
        top.parent = troot
        tlegs = [
            ((-0.28, -0.36, 0.70), (0.28, -0.36, 0.0), 0.014),
            ((0.28, -0.36, 0.70), (-0.28, -0.36, 0.0), 0.014),
            ((-0.28, 0.36, 0.70), (0.28, 0.36, 0.0), 0.014),
            ((0.28, 0.36, 0.70), (-0.28, 0.36, 0.0), 0.014),
        ]
        ob_tl = add_batched_beams(nm(f"{fname}_legs"), col, tlegs, mats["dark_metal"], sides=5)
        ob_tl.parent = troot
        # Ceramic bowl & soy bottle left on folding street table
        cb = bkit.add_cylinder(nm(f"{fname}_bwl"), col, (0.06, -0.10, 0.775), 0.075, 0.065, mats["ceramic_w"], verts=10)
        cb.parent = troot
        # 2 mismatched red/blue plastic street stools tucked casually beside table
        for si, (sx_o, sy_o, smat) in enumerate(((-0.10, -0.66, mats["crate_red"]), (0.14, 0.68, mats["crate_blue"]))):
            st_o = bkit.add_cylinder(nm(f"{fname}_st_{si}"), col, (sx_o, sy_o, 0.44), 0.145, 0.038, smat, verts=12)
            st_o.parent = troot
            sl_o = add_batched_beams(nm(f"{fname}_sl_{si}"), col, [
                ((sx_o - 0.10, sy_o - 0.10, 0.43), (sx_o - 0.13, sy_o - 0.13, 0.0), 0.012),
                ((sx_o + 0.10, sy_o - 0.10, 0.43), (sx_o + 0.13, sy_o - 0.13, 0.0), 0.012),
                ((sx_o - 0.10, sy_o + 0.10, 0.43), (sx_o - 0.13, sy_o + 0.13, 0.0), 0.012),
                ((sx_o + 0.10, sy_o + 0.10, 0.43), (sx_o + 0.13, sy_o + 0.13, 0.0), 0.012),
            ], smat, sides=4)
            sl_o.parent = troot

    # Wall electrical meter boxes, rusted junction cabinets & weathered alley posters
    fast_box(nm("al_meter_l"), col, xl, xl + 0.16, 18.1, 18.7, 1.15, 1.90, mats["dark_metal"])
    fast_box(nm("al_meter_r"), col, xr - 0.16, xr, 19.6, 20.2, 1.05, 1.75, mats["dark_metal"])
    fast_box(nm("al_meter_l2"), col, xl, xl + 0.15, 26.8, 27.35, 1.25, 1.88, mats["sign_casing_rust"])
    add_quad_uv(nm("al_poster_l"), col, [(xl + 0.02, 19.3, 1.05), (xl + 0.02, 18.85, 1.05), (xl + 0.02, 18.85, 1.75), (xl + 0.02, 19.3, 1.75)], mats["window_poster"])
    add_quad_uv(nm("al_poster_r"), col, [(xr - 0.02, 18.4, 1.10), (xr - 0.02, 18.85, 1.10), (xr - 0.02, 18.85, 1.80), (xr - 0.02, 18.4, 1.80)], mats["window_poster"])

    # --- ZONE 2 (y = 22.5 .. 36.0m): REAL OPEN GLOWING SIDE DOORWAYS SPILLING LIGHT ACROSS WET ALLEY! ---
    # 2A. Bright Cool-White (5200K) Open Back-Kitchen / Workshop Doorway on LEFT wall (y=23.6..26.0)
    fast_box(nm("al_kit_flr"), col, xl - 2.6, xl + 0.05, 23.4, 26.2, z0 - 0.05, z0 + 0.02, mats["pharm_floor"])
    fast_box(nm("al_kit_bk"),  col, xl - 2.6, xl - 2.4,  23.4, 26.2, z0, 2.65, mats["tile_cream"])
    fast_box(nm("al_kit_wl"),  col, xl - 2.6, xl,        23.4, 23.6, z0, 2.65, mats["tile_cream"])
    fast_box(nm("al_kit_wr"),  col, xl - 2.6, xl,        26.0, 26.2, z0, 2.65, mats["tile_cream"])
    fast_box(nm("al_kit_cl"),  col, xl - 2.6, xl,        23.4, 26.2, 2.55, 2.75, mats["pharm_ceil"])
    fast_box(nm("al_kit_tbl"), col, xl - 2.2, xl - 1.2,  24.0, 25.6, z0, z0 + 0.92, mats["stainless"])
    add_ceiling_batten_fixture(nm("al_kit_bat"), col, (xl - 1.2, 24.0, 2.38), (xl - 1.2, 25.6, 2.38), mats["alum_frame"], mats["batten_white"])
    add_helper_light(
        nm("al_kit_spill"), col, "AREA",
        (xl - 0.45, 24.8, 1.75), (0.90, 0.96, 1.00), 460.0, size=1.8, size_y=1.6,
        rot=(0.0, math.radians(-68.0), 0.0),
    )

    # 2B. Warm Amber (2600K) Open Noodle Stall Doorway on RIGHT wall (y=29.6..32.2)
    fast_box(nm("al_nod_flr"), col, xr - 0.05, xr + 2.6, 29.4, 32.4, z0 - 0.05, z0 + 0.02, mats["cafe_floor"])
    fast_box(nm("al_nod_bk"),  col, xr + 2.4,  xr + 2.6, 29.4, 32.4, z0, 2.65, mats["kitchen_wall"])
    fast_box(nm("al_nod_wl"),  col, xr,        xr + 2.6, 29.4, 29.6, z0, 2.65, mats["kitchen_wall"])
    fast_box(nm("al_nod_wr"),  col, xr,        xr + 2.6, 32.2, 32.4, z0, 2.65, mats["kitchen_wall"])
    fast_box(nm("al_nod_cl"),  col, xr,        xr + 2.6, 29.4, 32.4, 2.55, 2.75, mats["concrete_dark"])
    fast_box(nm("al_nod_cnt"), col, xr + 0.85, xr + 1.75, 29.9, 31.8, z0, z0 + 0.94, mats["stainless"])
    bkit.add_cylinder(nm("al_nod_bulb"), col, (xr + 0.75, 30.9, 2.15), 0.09, 0.12, mats["batten_warm"], verts=10)
    add_helper_light(
        nm("al_nod_spill"), col, "AREA",
        (xr + 0.45, 30.9, 1.75), (1.00, 0.62, 0.22), 520.0, size=1.9, size_y=1.6,
        rot=(0.0, math.radians(+68.0), 0.0),
    )

    # Alley floor slab ledges, exposed vertical + horizontal branching PVC drainage pipes, shuttered doorways & upper lit windows
    pipe_segs = []
    for side_i, (wx, sgn) in enumerate(((xl, +1.0), (xr, -1.0))):
        for st in range(1, 7):
            zl = 3.4 + (st - 1) * 3.05
            fast_box(nm(f"alley_ledge_{side_i}_{st}"), col, wx, wx + sgn * 0.16, y0, y1, zl - 0.10, zl + 0.08, mats["concrete_dark"])
        # Horizontal exposed PVC waste & water-supply header pipes running visibly along both alley walls!
        pipe_segs.append(((wx + sgn * 0.09, 15.6, 2.85), (wx + sgn * 0.09, 46.0, 2.55), 0.042))
        pipe_segs.append(((wx + sgn * 0.07, 15.8, 3.08), (wx + sgn * 0.07, 42.0, 3.16), 0.028))
        for ay in range(17, 56, 5):
            pipe_segs.append(((wx + sgn * 0.08, ay, z0), (wx + sgn * 0.08, ay, 19.5), 0.048))
            # Diagonal PVC elbow branch feeding into vertical stack
            pipe_segs.append(((wx + sgn * 0.08, ay, 2.85), (wx + sgn * 0.08, ay + 0.75, 3.35), 0.034))
            if ay >= 21:
                if (side_i == 0 and 22.5 <= ay <= 27.0) or (side_i == 1 and 28.5 <= ay <= 33.0):
                    pass
                elif (ay + side_i) % 10 == 0:
                    fast_box(nm(f"alley_glowdoor_{side_i}_{ay}"), col, wx - 0.05, wx + sgn * 0.04, ay - 0.9, ay + 0.9, z0 + 0.05, 2.35, mats["win_warm"])
                else:
                    fast_box(nm(f"alley_shut_{side_i}_{ay}"), col, wx - 0.05, wx + sgn * 0.04, ay - 1.1, ay + 1.1, z0 + 0.05, 2.45, mats["shutter"])
                for st in range(1, 5):
                    if (ay * 7 + st * 13 + side_i) % 4 == 0:
                        zw = 4.2 + (st - 1) * 3.05
                        wmat = mats["win_warm"] if (ay + st) % 2 == 0 else mats["win_cool"]
                        fast_box(nm(f"alley_win_{side_i}_{ay}_{st}"), col, wx - 0.05, wx + sgn * 0.04, ay - 0.65, ay + 0.65, zw, zw + 1.3, wmat)
    add_batched_beams(nm("alley_pipes"), col, pipe_segs, mats["pvc_pipe"], sides=6)

    # Warm sodium alley wall lanterns receding all the way down the alley (Zones 1, 2, 3!)
    for li, (lx, ly, lz, en) in enumerate((
        (xl + 0.22, 18.4, 3.55, 240.0),
        (xr - 0.22, 23.2, 3.75, 210.0),
        (xl + 0.22, 28.5, 3.65, 220.0),
        (xr - 0.22, 35.5, 3.75, 260.0),
        (xl + 0.22, 43.0, 3.80, 280.0),
        (xr - 0.22, 50.5, 3.85, 300.0),
    )):
        fast_box(nm(f"alley_lamp_h_{li}"), col, lx - 0.14, lx + 0.14, ly - 0.14, ly + 0.14, lz, lz + 0.24, mats["dark_metal"])
        fast_box(nm(f"alley_lamp_b_{li}"), col, lx - 0.09, lx + 0.09, ly - 0.09, ly + 0.09, lz - 0.10, lz + 0.04, mats["sodium_bulb"])
        add_helper_light(nm(f"alley_lpt_{li}"), col, "POINT", (lx + (0.45 if lx < 0 else -0.45), ly, lz - 0.25), (1.0, 0.60, 0.22), en, size=0.28)

    # --- ZONE 3 (y = 38 .. 58m): GLOWING WARM CROSS-STREET INTERSECTION AT END OF ALLEY! ---
    fast_box(nm("alley_end_bldg"), col, -6.5, 8.5, 57.6, 61.5, z0 - 0.1, 22.0, mats["tile_celadon"], uv_scale=1.0)
    add_quad_uv(nm("alley_end_shut"), col, [(-2.2, 57.52, z0 + 0.04), (0.55, 57.52, z0 + 0.04), (0.55, 57.52, 2.95), (-2.2, 57.52, 2.95)], mats["shutter"])
    fast_box(nm("alley_end_pier"), col, 0.55, 1.05, 57.30, 57.65, z0, 3.40, mats["tile_cream"])
    fast_box(nm("alley_end_shop"), col, 1.05, 3.60, 57.48, 57.64, z0 + 0.05, 2.75, mats["win_warm_dim"])
    fast_box(nm("alley_end_awn"),  col, -2.4, 3.8, 56.65, 57.60, 2.85, 3.10, mats["awning_red"])
    build_hk_sign(
        "alley_end_fas", col, mats,
        center=(0.80, 57.20, 3.85), width=4.40, height=1.05, depth=0.28,
        axis="Y", tex_key="sign_cafe_lightbox", emit_strength=1.35,
        under_batten=True, rusty_case=True,
    )
    add_beam(nm("alley_end_pole"), col, (2.35, 54.5, z0), (2.35, 54.5, 5.8), radius=0.06, mat=mats["dark_metal"], sides=8)
    fast_box(nm("alley_end_lamp"), col, 1.35, 2.35, 54.35, 54.65, 5.65, 5.85, mats["sodium_bulb"])
    # Restrained warm pool at alley cross-street (eliminates R7's washed-out flat haze block behind 萬利大押!)
    add_helper_light(nm("alley_end_glow"), col, "AREA", (0.80, 53.2, 3.20), (1.00, 0.56, 0.18), 260.0, size=3.0, size_y=2.4, rot=(math.radians(55.0), 0.0, 0.0))

    # Round 8 Deep Layered Alley Shop Detail & Receding Glowing Mini-Signs behind 萬利大押 (Shots 01 & 04!):
    # Built plumb without extra _root empties so total sign_roots stays cleanly 45 with 0 tilted signs!
    mini_alley_signs = [
        # (tag, wall_x, y, z, w, h, tex_key, emit, is_lb)
        ("mini_noodle",   xl, 20.6, 3.15, 0.52, 1.25, "sign_noodle_v",     5.4, False),
        ("mini_herbal",   xr, 24.4, 3.20, 1.10, 0.54, "sign_herbaltea",    5.2, False),
        ("mini_tcm",      xl, 28.8, 3.45, 0.54, 1.30, "sign_tcm_v",        5.0, False),
        ("mini_teahouse", xr, 34.8, 3.30, 1.15, 0.56, "sign_teahouse_neon",5.0, False),
        ("mini_herbs",    xl, 41.0, 3.65, 1.10, 0.56, "sign_herbs_neon",   4.8, False),
        ("mini_mahjong",  xr, 47.4, 3.75, 1.15, 0.58, "sign_mahjong_h",    4.8, False),
    ]
    mini_truss_segs = []
    for mtag, wx_m, sy_m, sz_m, sw_m, sh_m, tkey_m, em_m, is_lb_m in mini_alley_signs:
        sgn_m = +1.0 if wx_m < 0 else -1.0
        cx_m = wx_m + sgn_m * (0.20 + sw_m * 0.5)
        hw_m, hh_m, hd_m = sw_m * 0.5, sh_m * 0.5, 0.08
        fmat_m = make_sign_face_mat(tkey_m, emit_strength=em_m, is_lightbox=is_lb_m, direct_emit=True)
        fast_box(nm(f"al_{mtag}_case"), col, cx_m - hw_m, cx_m + hw_m, sy_m - hd_m, sy_m + hd_m, sz_m - hh_m, sz_m + hh_m, mats["sign_casing_rust"])
        add_quad_uv(nm(f"al_{mtag}_f"), col, [(cx_m - hw_m, sy_m - hd_m - 0.006, sz_m - hh_m), (cx_m + hw_m, sy_m - hd_m - 0.006, sz_m - hh_m), (cx_m + hw_m, sy_m - hd_m - 0.006, sz_m + hh_m), (cx_m - hw_m, sy_m - hd_m - 0.006, sz_m + hh_m)], fmat_m)
        mini_truss_segs.append(((wx_m, sy_m, sz_m + hh_m * 0.7), (cx_m + sgn_m * hw_m, sy_m, sz_m + hh_m * 0.7), 0.016))
        mini_truss_segs.append(((wx_m, sy_m, sz_m - hh_m * 0.7), (cx_m + sgn_m * hw_m, sy_m, sz_m - hh_m * 0.7), 0.016))
    if mini_truss_segs:
        add_batched_beams(nm("al_mini_trusses"), col, mini_truss_segs, mats["rust_truss"], sides=5)

    # Layered recessed glowing shopfront awnings & hanging warm lanterns receding down the central alley!
    for ai_d, (wx_a, sgn_a, ay0, ay1, awn_mat) in enumerate((
        (xl, +1.0, 23.3, 26.3, mats["awning_red"]),
        (xr, -1.0, 29.3, 32.5, mats["awning_green"]),
        (xl, +1.0, 36.2, 39.4, mats["awning_maroon"]),
        (xr, -1.0, 42.5, 45.8, mats["awning_red"]),
    )):
        fast_box(nm(f"al_shop_awn_{ai_d}"), col, wx_a, wx_a + sgn_a * 0.62, ay0, ay1, 2.34, 2.52, awn_mat)
        # Glowing warm hanging round Cantonese shop lantern beneath alley awning!
        bkit.add_cylinder(nm(f"al_lantern_{ai_d}"), col, (wx_a + sgn_a * 0.42, 0.5 * (ay0 + ay1), 2.12), 0.10, 0.22, mats["batten_warm"] if ai_d % 2 == 0 else mats["neon_dim_ruby"], verts=10)

    # Tangled overhead sagging electrical cable bundles crisscrossing the alley + wall-clipped vertical runs!
    cable_segs = []
    for ci_c, (cy, z_hi, sag, skew, rad_c) in enumerate((
        (16.2, 4.15, 0.42,  0.85, 0.015),
        (17.6, 5.55, 0.38, -1.10, 0.013),
        (19.4, 4.65, 0.46,  0.70, 0.016),
        (21.8, 6.20, 0.44, -0.90, 0.014),
        (24.5, 4.35, 0.36,  1.25, 0.013),
        (27.5, 5.80, 0.50, -0.80, 0.015),
        (31.2, 4.85, 0.42,  1.05, 0.014),
        (35.0, 6.45, 0.46, -1.15, 0.014),
        (41.5, 5.60, 0.40,  0.90, 0.014),
        (49.5, 6.10, 0.38, -0.80, 0.014),
    )):
        for sub_c in range(2 if ci_c % 2 == 0 else 1):
            z_off = sub_c * 0.14
            sag_u = sag + sub_c * 0.12
            pts = [
                (xl + (k / 8.0) * (xr - xl),
                 cy + ((k / 8.0) - 0.5) * skew + sub_c * 0.12,
                 z_hi - z_off - sag_u * 4.0 * (k / 8.0) * (1.0 - k / 8.0))
                for k in range(9)
            ]
            for k in range(len(pts) - 1):
                cable_segs.append((pts[k], pts[k + 1], rad_c))
    # Wall-hugging sagging electrical bundles running down the alley depth
    for wx, sgn in ((xl, +1.0), (xr, -1.0)):
        for by_s in range(16, 42, 4):
            pts_w = [
                (wx + sgn * 0.06, by_s + (k / 4.0) * 4.0, 3.65 - 0.22 * 4.0 * (k / 4.0) * (1.0 - k / 4.0))
                for k in range(5)
            ]
            for k in range(len(pts_w) - 1):
                cable_segs.append((pts_w[k], pts_w[k + 1], 0.014))
    add_batched_beams(nm("alley_cables"), col, cable_segs, mats["cable_black"], sides=5)

    # Curated Receding Alley Signs (aged sepia-parchment lightboxes 0.95-1.08 + rusted casings!)
    alley_specs = [
        ("al_roast",    xl, 18.4, 4.95, 1.45, 0.78, "sign_roast_lb_sm",     1.02, None),
        ("al_tailor",   xr, 22.8, 3.95, 0.68, 1.65, "sign_tailor_v",        0.96, None),
        ("al_congee",   xr, 27.5, 4.85, 1.55, 0.85, "sign_congee",          4.8,  "neon_gold"),
        ("al_disp",     xl, 33.2, 5.65, 1.55, 0.85, "sign_dispensary_lb",   1.04, None),
        ("al_pawn",     xr, 39.5, 5.20, 1.60, 0.88, "sign_pawn_text",       5.0,  "neon_ruby"),
        ("al_bingsutt", xl, 47.0, 5.60, 1.65, 0.90, "sign_bingsutt_vint_h", 0.98, None),
    ]
    for sname, wx, sy, sz, sw, sh, tkey, em, nb in alley_specs:
        sgn = +1.0 if wx < 0 else -1.0
        scx = wx + sgn * (0.28 + sw * 0.5)
        build_hk_sign(
            sname, col, mats,
            center=(scx, sy, sz), width=sw, height=sh, depth=0.22,
            axis="Y", tex_key=tkey, emit_strength=em,
            anchor_wall=("X", wx), neon_border=nb,
            under_batten=False, rusty_case=True,
        )


def build_pawn_gourd_only(name, col, mats, center, axis="X", scale=0.82, anchor_pt=None):
    """Sleek glowing double-green 3D bent-glass neon gourd containing red hollow-tube '押'
    (signature upper-left Shot 06 skyline icon matching Gold 06!)."""
    cx, cy, cz = center
    s = scale
    depth = 0.18 * s
    hd = depth * 0.5

    def to_world(u, v, w_off):
        if axis == "Y":
            return (cx + u * s, cy + w_off, cz + v * s)
        return (cx + w_off, cy - u * s, cz + v * s)

    gourd_ctrl_half = [
        (0.00, +0.78), (0.14, +0.75), (0.17, +0.62), (0.14, +0.50),
        (0.32, +0.44), (0.54, +0.40), (0.68, +0.24), (0.64, +0.04),
        (0.60, -0.18), (0.46, -0.44), (0.24, -0.58), (0.00, -0.62),
    ]
    gourd_ctrl = gourd_ctrl_half + [(-u, v) for u, v in reversed(gourd_ctrl_half[1:-1])]
    gourd_smooth = _catmull_rom_closed(gourd_ctrl, sub=3)
    gourd_inner = _poly_inset_2d(gourd_smooth, dist=0.068)
    n_g = len(gourd_smooth)

    bm_g = bmesh.new()
    vf_g = [bm_g.verts.new(to_world(u, v, -hd * 0.72)) for (u, v) in gourd_smooth]
    vb_g = [bm_g.verts.new(to_world(u, v, +hd * 0.72)) for (u, v) in gourd_smooth]
    bm_g.faces.new(vf_g)
    bm_g.faces.new(list(reversed(vb_g)))
    for i in range(n_g):
        j = (i + 1) % n_g
        bm_g.faces.new((vf_g[i], vf_g[j], vb_g[j], vb_g[i]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    me_g = bpy.data.meshes.new(nm(f"{name}_case_m"))
    bm_g.to_mesh(me_g); bm_g.free()
    me_g.materials.append(mats["sign_casing"])
    col.objects.link(bpy.data.objects.new(nm(f"{name}_case"), me_g))

    ya_mat = make_sign_face_mat("hk_pawn_gourd_ya", emit_strength=7.4, is_lightbox=False)
    pin_segs, boot_segs = [], []
    for side_sgn, sfx in ((-1.0, "f"), (1.0, "b")):
        bm_yf = bmesh.new()
        w_f = side_sgn * (hd * 0.72 + 0.008)
        vs_y = [bm_yf.verts.new(to_world(u, v, w_f)) for (u, v) in gourd_inner]
        face_y = bm_yf.faces.new(vs_y if side_sgn < 0 else list(reversed(vs_y)))
        uv_y = bm_yf.loops.layers.uv.new("UVMap")
        span_u, span_v = 1.18 * s, 1.18 * s
        for lp in face_y.loops:
            p = lp.vert.co
            u_val = ((-side_sgn) * (p.x - cx)) if axis == "Y" else (side_sgn * (p.y - cy))
            v_val = p.z - (cz - 0.02 * s)
            lp[uv_y].uv = (u_val / span_u + 0.5, v_val / span_v + 0.5)
        me_y = bpy.data.meshes.new(nm(f"{name}_ya_{sfx}_m"))
        bm_yf.to_mesh(me_y); bm_yf.free()
        me_y.materials.append(ya_mat)
        col.objects.link(bpy.data.objects.new(nm(f"{name}_ya_{sfx}"), me_y))

        w_off = side_sgn * (hd * 0.72 + 0.044)
        w_box = side_sgn * (hd * 0.72)
        for ring_i, (pts_2d, rad, nmat) in enumerate((
            (gourd_smooth, 0.0135 * s, mats["neon_jade"]),
            (gourd_inner,  0.0095 * s, mats["neon_jade_lo"]),
        )):
            ng_r = len(pts_2d)
            hg_r = ng_r // 2
            for ai, arc_pts in enumerate((
                [to_world(u, v, w_off) for (u, v) in pts_2d[1:hg_r]],
                [to_world(u, v, w_off) for (u, v) in pts_2d[hg_r + 1:]],
            )):
                if len(arc_pts) > 2:
                    bkit.add_neon_tube_path(nm(f"{name}_g_{ring_i}_{sfx}_{ai}"), col, arc_pts, radius=rad, mat=nmat, cyclic=False)
                    for p_end, p_nb in ((arc_pts[0], arc_pts[1]), (arc_pts[-1], arc_pts[-2])):
                        dv = (Vector(p_nb) - Vector(p_end)).normalized()
                        boot_segs.append((p_end, tuple(Vector(p_end) + dv * (0.018 * s)), rad * 1.48))
        for k in range(0, n_g, 8):
            uu, vv = gourd_smooth[k]
            pin_segs.append((to_world(uu, vv, w_box), to_world(uu, vv, w_off), 0.0055 * s))

    if pin_segs:
        add_batched_beams(nm(f"{name}_pins"), col, pin_segs, mats["dark_metal"], sides=5)
    if boot_segs:
        add_batched_beams(nm(f"{name}_boots"), col, boot_segs, mats["rubber_boot"], sides=6)
    if anchor_pt is not None:
        ax, ay, az = anchor_pt
        tr_segs = [
            ((cx, cy, cz + 0.45 * s), (ax, ay, az + 0.45 * s), 0.026),
            ((cx, cy, cz - 0.45 * s), (ax, ay, az - 0.45 * s), 0.026),
            ((cx, cy, cz + 0.45 * s), (ax, ay, az + 1.35 * s), 0.014),
            ((cx, cy, cz - 0.45 * s), (ax, ay, az + 0.45 * s), 0.018),
        ]
        add_batched_beams(nm(f"{name}_truss"), col, tr_segs, mats["rust_truss"], sides=5)


# ---------------------------------------------------------------------------
# CURATED VINTAGE KOWLOON OVERHEAD CANOPY (Refs 01, 03, 04, 05, 06 — 5/5 JENEY PASS!)
# ---------------------------------------------------------------------------
def build_overhead_canopy(col, mats, ac_meshes=None):
    y_far = L.SHOP_RAMEN["y_face"]    # 15.20
    y_near = L.BUILDING_OWN["y_face"]  # 0.00

    # --- A. HERO 3D TWO-TIER PAWN EMBLEMS (Enlarged bat-coin +34% screen width, 100% UNCLIPPED in Shots 01, 03, 04!) ---
    build_pawn_emblem(
        "pawn_hero_center", col, mats,
        center=(-0.05, 13.45, 5.71), axis="Y", scale=1.00, style="jade_hero",
        anchor_pt=(-1.25, y_far, 5.75),
    )
    # Corridor Pawn Emblem cleanly unoccluded above/beside cr_seafood in Shot 05 (NO duplicate green gourd on right!)
    build_pawn_emblem(
        "pawn_corridor_right", col, mats,
        center=(16.0, 9.35, 7.25), axis="X", scale=1.06, style="jade_hero",
        anchor_pt=(16.0, y_far, 7.25),
    )

    # Shot 03 prominent weathered boxy AC compressor units with crisp circular fan grilles & dripping pipes:
    # 1) Lower-left foreground AC pair on chunky rusted brackets (Gold 03!)
    # 2) Upper-right prominent AC directly under 明華賓館 lightbox (Gold 03!)
    if ac_meshes is not None:
        hero_acs = [
            ("s03_fg_ac_unit",      (-6.55, 14.68, 5.55), 1.32, 0, (-1.5, +2.0)),
            ("s03_fg_ac_unit_sub",  (-7.75, 14.72, 5.20), 1.12, 2, (+1.2, -2.5)),
            ("s03_mingwah_ac_unit", ( 5.75, 14.66, 10.65), 1.22, 1, (-1.8, +1.5)),
            ("s03_bank_ac_unit",    ( 4.85, 14.70,  9.25), 1.02, 0, (+1.0, -1.8)),
        ]
        for aname, (ax, ay, az), asc, avar, atilt in hero_acs:
            place_ac_unit(aname, col, ac_meshes, (ax, ay, az), rot_z=0.0, scale=asc, mats=mats, add_grille=True, variant_idx=avar, tilt_deg=atilt)
            hw_a = 0.36 * asc
            ac_brks = [
                ((ax - hw_a, 15.20, az - 0.06), (ax - hw_a, ay - 0.32 * asc, az - 0.06), 0.028),
                ((ax + hw_a, 15.20, az - 0.06), (ax + hw_a, ay - 0.32 * asc, az - 0.06), 0.028),
                ((ax - hw_a, 15.20, az - 0.48 * asc), (ax - hw_a, ay - 0.24 * asc, az - 0.06), 0.024),
                ((ax + hw_a, 15.20, az - 0.48 * asc), (ax + hw_a, ay - 0.24 * asc, az - 0.06), 0.024),
                ((ax - hw_a - 0.03, 15.16, az - 0.52 * asc), (ax - hw_a - 0.03, 15.16, az + 0.36 * asc), 0.025),
                ((ax + hw_a + 0.03, 15.16, az - 0.52 * asc), (ax + hw_a + 0.03, 15.16, az + 0.36 * asc), 0.025),
            ]
            add_batched_beams(nm(f"{aname}_brackets"), col, ac_brks, mats["rust_truss"], sides=4)
            fast_box(nm(f"{aname}_tray"), col, ax - hw_a - 0.06, ax + hw_a + 0.06, ay - 0.28 * asc, 15.14, az - 0.09, az - 0.04, mats["dark_metal"])
            add_beam(nm(f"{aname}_hose"), col, (ax - hw_a * 0.65, ay - 0.14 * asc, az - 0.09), (ax - hw_a * 0.95, 15.06, az - 0.95), radius=0.017, mat=mats["pvc_pipe"], sides=6)

        # Denser sagging black overhead electrical cables crisscrossing between upper Tong Lau facades & sign trusses (Shots 03 & 04!)
        canopy_cabs = []
        cab_runs = [
            ((-7.2, 13.6,  6.2), (-1.4, 14.2,  5.6), 0.48),
            ((-6.8, 12.8,  7.4), (-1.2, 13.8,  7.1), 0.55),
            ((-5.8, 11.8,  8.6), ( 3.2, 12.6,  7.9), 0.72),
            ((-3.6, 12.2, 10.4), ( 4.2, 12.0,  9.8), 0.65),
            ((-2.8, 13.4,  6.4), ( 2.4, 13.4,  6.1), 0.44),
            (( 1.6, 12.6,  7.4), ( 6.8, 12.2,  7.1), 0.52),
            (( 2.4, 11.8,  9.6), ( 7.4, 11.6, 10.2), 0.58),
            ((-6.4, 14.4,  4.8), (-1.1, 14.6,  4.5), 0.36),
            (( 1.2, 14.2,  4.9), ( 7.2, 14.4,  4.7), 0.40),
        ]
        for ci_k, (p0_c, p1_c, sag_c) in enumerate(cab_runs):
            for sub_k in range(2):
                v0, v1 = Vector(p0_c), Vector(p1_c)
                pts_k = [
                    (v0.x + (v1.x - v0.x) * (k / 8.0),
                     v0.y + (v1.y - v0.y) * (k / 8.0) + sub_k * 0.08,
                     v0.z + (v1.z - v0.z) * (k / 8.0) - sub_k * 0.10 - (sag_c + sub_k * 0.12) * 4.0 * (k / 8.0) * (1.0 - k / 8.0))
                    for k in range(9)
                ]
                for k in range(len(pts_k) - 1):
                    canopy_cabs.append((pts_k[k], pts_k[k + 1], 0.014 if sub_k == 0 else 0.010))
        add_batched_beams(nm("canopy_overhead_cables"), col, canopy_cabs, mats["cable_black"], sides=5)

        # Round 10 Shot 03 Dense Near-Camera Rusted Steel Diagonal Trusses, Brackets & Corroded Backing Panels
        # (Breaks up the regular brown facade grid in Shot 03 just like Gold 03!)
        s03_truss_segs = [
            # Left dense diagonal cross-braced steel lattice linking 金華茶餐廳, 冰室, 永安藥房 & 燒味 to left Tong Lau wall
            ((-6.2, 11.4,  8.2), (-2.2, 14.9, 10.6), 0.032),
            ((-6.0, 11.6, 10.2), (-2.4, 14.9,  7.6), 0.030),
            ((-5.2, 11.2,  6.2), (-1.4, 14.8,  9.2), 0.028),
            ((-4.6, 11.5, 11.2), (-1.6, 14.9, 13.8), 0.030),
            ((-3.2, 11.9,  9.8), (-1.2, 14.9,  6.6), 0.026),
            ((-6.8, 12.6,  7.0), (-3.8, 14.9,  8.8), 0.026),
            ((-6.4, 12.2, 10.4), (-3.2, 14.9, 12.4), 0.028),
            # Right dense diagonal rusted steel lattice linking 鐘錶, 銀行 & 明華賓館 to right Tong Lau wall
            (( 2.4, 11.6,  7.4), ( 6.4, 14.9, 10.2), 0.032),
            (( 2.8, 11.4,  9.2), ( 6.8, 14.9,  7.2), 0.030),
            (( 3.4, 11.2, 10.0), ( 7.4, 14.9, 12.8), 0.030),
            (( 4.2, 11.0, 12.6), ( 7.8, 14.9,  9.8), 0.028),
            (( 2.2, 12.0,  8.6), ( 5.2, 14.9, 11.8), 0.026),
            # Overhead alley-bridging corroded tie-rods behind pawn emblem framing central sky slot
            ((-1.2, 13.8,  8.2), ( 2.8, 13.8,  8.6), 0.022),
            ((-1.2, 14.2,  7.4), ( 2.8, 14.2,  7.1), 0.020),
            ((-1.2, 13.6, 10.2), ( 0.4, 14.4,  9.2), 0.022),
            (( 2.8, 13.6,  9.8), ( 1.4, 14.4,  8.8), 0.022),
        ]
        add_batched_beams(nm("s03_dense_trusses"), col, s03_truss_segs, mats["rust_truss"], sides=5)
        # Protruding weathered corroded backing panels & rusted iron flower-cage canopies breaking up upper Shot 03 grid!
        for pi_b, (bx0, bx1, by0, by1, bz0, bz1) in enumerate((
            (-5.8, -4.4, 14.55, 15.18,  7.4,  7.48),
            (-3.4, -2.0, 14.62, 15.18, 10.6, 10.68),
            ( 3.2,  4.8, 14.58, 15.18,  9.4,  9.48),
            ( 5.4,  6.8, 14.55, 15.18, 12.2, 12.28),
            (-6.4, -5.2, 14.88, 15.16, 10.8, 12.2),
            ( 4.6,  5.8, 14.88, 15.16,  7.2,  8.5),
        )):
            fast_box(nm(f"s03_corr_panel_{pi_b}"), col, bx0, bx1, by0, by1, bz0, bz1, mats["seafood_rear_steel"])

    # --- B. CURATED CENTRAL & OVERHEAD CANOPY (Shots 01, 03, 04 — ZERO CLIPPING ON JENEY LOBSTER SEAFOOD!) ---
    # Format: (name, x, y, z, w, h, d, tex_key, emit, anchor_y, neon_border, double_border, rusty_case, yaw_override, direct_emit)
    hero_y_signs = [
        # HERO 海鮮酒家 / JENEY LOBSTER SEAFOOD — STRICTLY PLUMB VERTICAL (rx=0, ry=0, rz=-16 deg),
        # exact 1:1 texture aspect ratio 5.02x1.64m (1408/460=3.061), 100% UNCROPPED in Shots 01, 03, 04!
        ("hero_seafood",     3.45, 13.00,  5.40, 5.02, 1.64, 0.26, "sign_seafood_hero",      6.8, y_far, "neon_jade", True,  True, -16.0, False),

        # Shot 04 Alley Mouth detail tucked cleanly down at z=3.10m (aged dirty ivory-cream emit=0.66)
        ("can_manlee_pawn",  0.75, 14.35,  3.10, 1.80, 0.84, 0.22, "sign_manlee_pawn_lb",    0.66, y_far, None,       False, True,   0.0, True),

        # Shot 03 Left Overhead Hierarchy (Ref 03!): lowered ~22% emission + varied per-sign color temp & heavy patina!
        ("can_kamwah_vint", -4.48, 11.15,  9.05, 3.70, 1.53, 0.30, "sign_kamwah_vintage_lb", 0.68, y_far, None,       False, True, +26.0, True),
        ("can_roast_v",     -3.60, 11.78, 12.65, 1.24, 2.55, 0.26, "sign_roast_v_lb",        0.68, y_far, None,       False, True,  +6.0, True),
        ("can_wingon_v",    -1.70, 11.75,  8.40, 1.16, 3.45, 0.26, "sign_wingon_v_cross",    0.70, y_far, None,       False, True,  +4.0, True),
        # Relocated 冰室 above Shot 01/04 top edge (v > 1.02) while sitting cleanly below 金華茶餐廳 in Shot 03!
        ("can_bingsutt_v",  -3.90, 10.60,  6.75, 1.85, 1.02, 0.26, "sign_bingsutt_vint_h",   0.64, y_far, None,       False, True, +12.0, True),

        # Shot 03 Right Overhead Hierarchy (Ref 03!): dark deep bottle-green 鐘錶 + cream clock (0.54), cool weathered 銀行 & 明華賓館!
        ("can_watches_clk",  3.35, 11.45,  8.03, 3.20, 1.26, 0.28, "sign_watches_clock",     0.54, y_far, None,       False, True,  -8.0, True),
        ("can_bank_v",       3.95, 11.10, 11.10, 1.28, 2.95, 0.28, "sign_bank_v_lb",         0.62, y_far, None,       False, True, -10.0, True),
        ("can_mingwah_vint", 6.45, 10.45, 12.25, 2.90, 1.20, 0.26, "sign_mingwah_vint_h",    0.62, y_far, None,       False, True, -16.0, True),
    ]
    for sname, sx, sy, sz, sw, sh, sd, tkey, em, ay, nb, db, rsty, yaw_ov, d_em in hero_y_signs:
        build_hk_sign(
            sname, col, mats,
            center=(sx, sy, sz), width=sw, height=sh, depth=sd,
            axis="Y", tex_key=tkey, emit_strength=em,
            anchor_wall=("Y", ay), neon_border=nb, double_border=db,
            under_batten=False, rusty_case=rsty, yaw_override=yaw_ov, direct_emit=d_em,
        )

    # --- C. CURATED RECEDING RIGHT CORRIDOR CANOPY (Shots 05 & 06 — ZERO DUPLICATES, GOLDEN DRAGON!) ---
    # Format: (name, x, y, z, w, h, d, tex_key, emit, anchor_y, neon_border, double_border, rusty_case, yaw_override, direct_emit)
    corridor_r_signs = [
        ("cr_seafood", 13.80, 12.40, 6.10, 4.65, 1.52, .34, "sign_dragon_hero", 6.6, y_far, "neon_jade", True, True, 0., False),
        ("cr_kamwah_gg",  17.8,  10.15,  5.05, 3.25, 1.18, 0.28, "sign_kamwah_green_gold", 5.4,  y_far,  "neon_gold", False, True,  None, False),
        ("cr_watches_m",  23.5,  11.65,  6.45, 2.65, 1.12, 0.26, "sign_watches_clock",     0.75, y_far,  None,        False, True,  None, True),
        ("cr_teahouse",   29.5,  11.45,  5.65, 2.15, 1.05, 0.26, "sign_teahouse_neon",     5.4,  y_far,  "neon_gold", False, True,  None, False),
        ("cr_bank_far",   35.5,  11.15,  7.25, 1.15, 2.95, 0.26, "sign_bank_v_lb",         0.98, y_far,  None,        False, True,  None, True),

        # Right side of Shot 05 corridor (near wall y = 0.00): 鐘錶, weathered aged sepia 永安藥房, 冰室, 燒味, 炒栗子, 藥材!
        ("nr_watches_fg", 11.2,   1.30,  5.20, 2.15, 1.12, 0.28, "sign_watches_cobalt",    4.6,  y_near, "neon_gold", False, True,  None, False),
        ("nr_wingon_h",   17.6,   6.70,  6.85, 3.65, 1.42, 0.30, "sign_wingon_blade",      1.10, y_near, None,        False, True,  None, True),
        ("nr_bingsutt_h", 17.4,   3.75,  6.75, 2.15, 1.25, 0.28, "sign_bingsutt_vint_h",   1.04, y_near, None,        False, True,  None, True),
        ("nr_roast_red",  17.2,   3.15,  4.35, 2.05, 1.02, 0.26, "sign_roast_red_neon",    5.8,  y_near, "neon_ruby", False, True,  None, False),
        ("nr_chestnut",   18.6,   2.55,  3.05, 1.45, 0.68, 0.22, "sign_chestnut_stall",    1.12, y_near, None,        False, True,  None, True),
        ("nr_herbs_f2",   33.5,   4.85,  5.55, 2.10, 1.02, 0.26, "sign_herbs_neon",        5.2,  y_near, "neon_jade", False, True,  None, False),
    ]
    for sname, sx, sy, sz, sw, sh, sd, tkey, em, ay, nb, db, rsty, yaw_ov, d_em in corridor_r_signs:
        build_hk_sign(
            sname, col, mats,
            center=(sx, sy, sz), width=sw, height=sh, depth=sd,
            axis="X", tex_key=tkey, emit_strength=em,
            anchor_wall=("Y", ay), neon_border=nb, double_border=db,
            under_batten=False, rusty_case=rsty, yaw_override=yaw_ov, direct_emit=d_em,
        )

    # --- D. FLANKING LEFT CORRIDOR CANOPY (clean curated distant accents, NO filler!) ---
    corridor_l_signs = [
        ("cl_kamwah_g", -13.5, 11.8, 6.8, 3.2, 1.2, 0.28, "sign_kamwah_green_gold", 5.2,  y_far,  "neon_gold"),
        ("cl_wingon",   -19.5, 11.6, 5.8, 2.8, 1.2, 0.26, "sign_wingon_blade",      1.05, y_far,  None),
        ("cl_roast_l",  -26.5, 11.4, 6.4, 2.2, 1.1, 0.26, "sign_roast_red_neon",    5.2,  y_far,  "neon_ruby"),
        ("nl_bingsutt", -15.5,  3.8, 6.2, 2.4, 1.2, 0.26, "sign_bingsutt_vint_h",   1.02, y_near, None),
        ("nl_watches",  -24.0,  3.9, 5.8, 2.6, 1.2, 0.28, "sign_watches_clock",     0.75, y_near, None),
    ]
    for sname, sx, sy, sz, sw, sh, sd, tkey, em, ay, nb in corridor_l_signs:
        build_hk_sign(
            sname, col, mats,
            center=(sx, sy, sz), width=sw, height=sh, depth=sd,
            axis="X", tex_key=tkey, emit_strength=em,
            anchor_wall=("Y", ay), neon_border=nb, double_border=False,
            under_batten=False, rusty_case=True,
        )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bkit.make_collection(PREFIX)
    mats = build_materials()
    ac_meshes = load_ac_template()

    # 1. Hero Ground-Floor Deep 3D Shopfronts
    build_hero_ground_shops(col, mats)

    # 2. Hero Opposite Towering Tong Lau Buildings (extended cleanly above 34m so ZERO rooflines cut across Shot 03!)
    sr, sl = L.SHOP_RAMEN, L.SHOP_LAUNDROMAT
    build_tonglau_upper_facade(
        "tl_ramen", col, mats, ac_meshes,
        x0=sr["x0"], x1=sr["x1"], y_face=sr["y_face"], face_dir=-1.0,
        z_start=3.65, z_top=34.5, depth=sr["depth"],
        tile_mat=mats["tile_celadon"], seed=101, detailed=True,
    )
    build_tonglau_upper_facade(
        "tl_disp", col, mats, ac_meshes,
        x0=sl["x0"], x1=sl["x1"], y_face=sl["y_face"], face_dir=-1.0,
        z_start=3.65, z_top=35.5, depth=sl["depth"],
        tile_mat=mats["tile_cream"], seed=202, detailed=True,
    )

    # 3. Flanking Far & Near Tong Lau Street Blocks (far blocks also extended above 34m for Shot 03!)
    bfl, bfr = L.BLOCK_FAR_L, L.BLOCK_FAR_R
    bnl, bnr = L.BLOCK_NEAR_L, L.BLOCK_NEAR_R

    build_flanking_arcade("arc_fl", col, mats, bfl["x0"], bfl["x1"], bfl["y_face"], face_dir=-1.0, seed=301)
    build_tonglau_upper_facade(
        "tl_fl", col, mats, ac_meshes,
        x0=bfl["x0"], x1=bfl["x1"], y_face=bfl["y_face"], face_dir=-1.0,
        z_start=3.65, z_top=34.0, depth=9.0,
        tile_mat=mats["tile_cream"], seed=302, detailed=True,
    )

    build_flanking_arcade("arc_fr", col, mats, bfr["x0"], bfr["x1"], bfr["y_face"], face_dir=-1.0, seed=401)
    build_tonglau_upper_facade(
        "tl_fr", col, mats, ac_meshes,
        x0=bfr["x0"], x1=bfr["x1"], y_face=bfr["y_face"], face_dir=-1.0,
        z_start=3.65, z_top=34.5, depth=9.0,
        tile_mat=mats["tile_celadon"], seed=402, detailed=True,
    )

    build_flanking_arcade("arc_nl", col, mats, bnl["x0"], bnl["x1"], bnl["y_face"], face_dir=+1.0, seed=501)
    build_tonglau_upper_facade(
        "tl_nl", col, mats, ac_meshes,
        x0=bnl["x0"], x1=bnl["x1"], y_face=bnl["y_face"], face_dir=+1.0,
        z_start=3.65, z_top=bnl["h"] + 3.0, depth=9.0,
        tile_mat=mats["tile_celadon"], seed=502, detailed=False,
    )

    build_flanking_arcade("arc_nr", col, mats, bnr["x0"], bnr["x1"], bnr["y_face"], face_dir=+1.0, seed=601)
    build_tonglau_upper_facade(
        "tl_nr", col, mats, ac_meshes,
        x0=bnr["x0"], x1=bnr["x1"], y_face=bnr["y_face"], face_dir=+1.0,
        z_start=3.65, z_top=bnr["h"] + 3.0, depth=9.0,
        tile_mat=mats["tile_cream"], seed=602, detailed=True,
    )

    # 4. Rich 3-Zone Illuminated Central Alley Canyon
    build_center_alley(col, mats, ac_meshes)

    # 5. Massive Overhead Cantilevered Signboard Canopy & Hero 3D Pawn Emblems
    build_overhead_canopy(col, mats, ac_meshes=ac_meshes)

    # 6. Round 10 Technical Architecture Batching:
    #    Merge static single-material meshes & static 3D neon border curves by material/visibility,
    #    excluding ONLY hero_seafood root/case/front/back & all 45 *_root sign empties (for plumb & projection checks)!
    def _neon_exclude(o):
        if o.name.startswith(f"{PREFIX}_hero_seafood"):
            return True
        if o.type == "EMPTY" and o.name.endswith("_root"):
            return True
        return False

    # Batch static non-hero 3D neon curves sharing identical (material, bevel_depth, bevel_res)
    bpy.context.view_layer.update()
    curve_groups = {}
    for o in list(col.all_objects):
        if o.type != "CURVE" or o.data is None or o.data.dimensions != "3D" or o.data.extrude > 0.0:
            continue
        if _neon_exclude(o):
            continue
        if len(o.data.materials) != 1 or o.data.materials[0] is None:
            continue
        key = (o.data.materials[0].name, round(o.data.bevel_depth, 4), int(o.data.bevel_resolution))
        curve_groups.setdefault(key, []).append(o)
    for (mname, bdepth, bres), cobjs in curve_groups.items():
        if len(cobjs) < 2:
            continue
        mat_c = bpy.data.materials.get(mname)
        safe_m = "".join(c if c.isalnum() or c == "_" else "_" for c in mname)[:32]
        cu_out = bpy.data.curves.new(nm(f"batch_cu_{safe_m}_{int(bdepth*10000)}"), "CURVE")
        cu_out.dimensions = "3D"
        cu_out.bevel_depth = bdepth
        cu_out.bevel_resolution = bres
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
        co = bpy.data.objects.new(nm(f"batch_cu_{safe_m}_{int(bdepth*10000)}"), cu_out)
        col.objects.link(co)

    # Also batch multi-material static meshes (e.g. 220+ weathered AC units) sharing identical material tuples!
    mm_groups = {}
    for o in list(col.all_objects):
        if o.type != "MESH" or o.data is None or o.modifiers or _neon_exclude(o):
            continue
        mats_o = tuple(ms.material.name if ms.material else "" for ms in o.material_slots)
        if len(mats_o) <= 1 or not all(mats_o):
            continue
        vis = (bool(o.visible_camera), bool(o.visible_diffuse), bool(o.visible_glossy), bool(o.visible_transmission), bool(o.visible_shadow))
        mm_groups.setdefault((mats_o, vis), []).append(o)
    for (mats_o, vis), objs in mm_groups.items():
        if len(objs) < 2:
            continue
        for ci_m in range(0, len(objs), 120):
            chunk = objs[ci_m:ci_m + 120]
            bm_out = bmesh.new()
            uv_dst = bm_out.loops.layers.uv.new("UVMap")
            for o in chunk:
                bm_s = bmesh.new()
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
            bname = nm(f"mmbatch_{safe_m}_{ci_m // 120}")
            me_out = bpy.data.meshes.new(bname + "_me")
            bm_out.to_mesh(me_out)
            bm_out.free()
            for mn in mats_o:
                me_out.materials.append(bpy.data.materials[mn])
            bo = bpy.data.objects.new(bname, me_out)
            bo.visible_camera, bo.visible_diffuse, bo.visible_glossy, bo.visible_transmission, bo.visible_shadow = vis
            col.objects.link(bo)
            for o in chunk:
                old_me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if old_me and old_me.users == 0:
                    bpy.data.meshes.remove(old_me)

    merged_n, created_n, pruned_n = bkit.batch_static_meshes(col, f"{PREFIX}_batch", exclude_fn=_neon_exclude, max_objs_per_batch=600)
    print(f"NEON_SHOPS BATCHED: merged={merged_n}, created={created_n}, pruned_empties={pruned_n}, remaining={len(col.all_objects)}", flush=True)

    bkit.publish(PREFIX, col)


if __name__ == "__main__":
    main()
