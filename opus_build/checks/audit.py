"""Architecture, continuity, collision, no-hands and output audit.

  blender -b --factory-startup -P checks/audit.py -- [--out metrics.json] [--exr DIR] [--ready FILE] [--gate]

Opens publish/master.blend (the file that gets rendered) and exits non-zero on
any violation.
"""
import importlib.util, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector
from core import drive, gait, manifest, paths, world as W
from core.geo import fcurves
from core.signs_data import SIGNS, card
from render.assemble import MASTER, RENDER, open_master, own_colours, quality
from render.build import MODULES

if importlib.util.find_spec("core.pass_schema"):
    from core.pass_schema import DICED, EXR_KEY_ATTR, frame_key_sha256, verify_exr_header
else:                                                         # the sealed trees up to R21: no frame carries a key, and if one does it has to be the same in every part
    from core.patches import DICED
    EXR_KEY_ATTR, frame_key_sha256 = "hkFrameSHA256", None

    def verify_exr_header(path, expected_key=None):
        f, got = oiio.ImageInput.open(path), []
        while f.seek_subimage(len(got), 0):
            got.append(f.spec().get_string_attribute(EXR_KEY_ATTR))
        f.close()
        if len(set(got)) != 1 or (expected_key is not None and got[0] != expected_key):
            raise ValueError(f"{path}: carries {got}, wanted {expected_key or 'one key'}")
        return {"ok": bool(got[0]), "frame_key_sha256": got[0] or None, "parts": len(got)}

arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
fails, passed, info = [], [], {}
# every gate checks/report.py must have written: named here one by one, so a gate that is dropped, renamed or traded for another cannot pass by the count
REQUIRED_GATES = {"road 540", "road only 540", "road 744", "road only 744", "road 1060", "road only 1060", "road 1150", "road only 1150", "road 1260", "road only 1260",
                  "gutter glitter 744", "gutter reflections connected 744", "gutter emerald 744",
                  "door glass spread", "door glass median", "door glass soft std", "door glass glint", "hall glass spread", "hall glass median", "hall glass fine",
                  "road median 1060", "hero sign crimson g/r", "hero sign red pixels", "exterior p10 (median of six)"}


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail != "" else ""), flush=True)
    (passed if ok else fails).append(name)


def ids():
    """(collection, datablock) for everything in the file that can carry nodes, keys or drivers: every collection bpy.data has, not a list that a new kind of datablock would be missing from."""
    for k in sorted(dir(bpy.data), key=lambda k: k == "all_ids"):      # that one holds them all once more: last, so that a find goes by its proper name
        c = getattr(bpy.data, k)
        if isinstance(c, bpy.types.bpy_prop_collection):
            for d in c:
                if isinstance(d, bpy.types.ID):
                    yield k, d


def trees():
    """(way in, node tree) for every tree of the file, each once: what a datablock wears itself, what the compositor would do if there were anything in it, and from there down through every group in a group.
    A tree already seen is not entered again, so a group that holds itself comes to an end."""
    todo = [(g.name, g) for g in bpy.data.node_groups]        # taken last: groups nobody wears
    todo += [(f"{s_.name}: {e.name}", e.node_group) for s_ in bpy.data.scenes for e in s_.compositor_effects if e.node_group]
    todo += [(d.name, t) for k, d in ids() if k != "node_groups" for t in (getattr(d, "node_tree", None),) if t]
    seen = set()
    while todo:
        way, t = todo.pop()
        if t.as_pointer() in seen:
            continue
        seen.add(t.as_pointer())
        yield way, t
        todo += [(f"{way} > {n.node_tree.name}", n.node_tree) for n in t.nodes if getattr(n, "node_tree", None)]


DRIVEN = {"objects", "meshes", "curves", "hair_curves", "materials", "node_groups", "lights", "cameras", "worlds", "scenes", "shape_keys"}      # the sweep has to have looked at these, whatever else it finds


def drivers():
    """Every driver of the file by the name of what it drives: on datablocks, on their shape keys and in the node trees they own."""
    out, seen = [], set()
    todo = [(f"{k}/{d.name}", d) for k, d in ids()] + [(f"{k}/{d.name}/{q}", x) for k, d in ids() for q in ("shape_keys", "node_tree") for x in (getattr(d, q, None),) if x] + [(f"nodes/{w}", t) for w, t in trees()]
    for way, d in todo:
        a = getattr(d, "animation_data", None)
        if a and d.as_pointer() not in seen:
            seen.add(d.as_pointer())
            out += [f"{way}: {c.data_path}[{c.array_index}]" for c in a.drivers]
    return out


scene, secs = open_master()
dg = bpy.context.evaluated_depsgraph_get()
obs = list(scene.objects)
meshes = {o.data for o in obs if o.type == "MESH"}
lights = [o for o in obs if o.type == "LIGHT"]
donly = [o for o in lights if not o.visible_glossy]
info.update(assemble_s=manifest.load()["assemble"]["seconds"], master_open_s=round(secs, 2), objects=len(obs), unique_meshes=len(meshes), materials=len(bpy.data.materials),
            images=len(bpy.data.images), lights=len(lights), diffuse_only_lights=len(donly), instances=sum(1 for i in dg.object_instances if i.is_instance),
            linked_duplicates=sum(1 for o in obs if o.type == "MESH") - len(meshes), unique_polygons=sum(len(m.polygons) for m in meshes))

# --- shader / rig architecture ---------------------------------------------------
walked = list(trees())
ao, lp = ([(n, x.name) for n, t in walked for x in t.nodes if x.bl_idname == q] for q in ("ShaderNodeAmbientOcclusion", "ShaderNodeLightPath"))
info["shader_ao"], info["shader_light_path"], info["node_trees"], info["nodes"] = len(ao), len(lp), len(walked), sum(len(t.nodes) for _, t in walked)
cs_ = bpy.data.colorspace
info["ocio_config"] = cs_.ocio_config_source
odd_cs = [i.name for i in bpy.data.images if i.source == "FILE" and i.users and i.colorspace_settings.interop_id not in ("data", "srgb_rec709_display")]
check("colour is read by Blender's own OpenColorIO config, every picture as sRGB or as plain data; nothing in the compositor", own_colours() and not odd_cs and not any(len(s_.compositor_effects) for s_ in bpy.data.scenes), odd_cs[:4] or cs_.ocio_config_source)
from core import texcache
old_tx = texcache.stale()
info["texture_cache_mb"] = round(sum(os.path.getsize(f"{texcache.DIR}/{f}") for f in os.listdir(texcache.DIR)) / 1e6) if os.path.isdir(texcache.DIR) else 0
check("every picture has a tiled copy made from exactly the file on disk (texture cache)", not old_tx and info["texture_cache_mb"] > 0, [os.path.basename(p) for p in old_tx[:4]] or f"{info['texture_cache_mb']} MB")
stray_, whole_ = texcache.strays(), {os.path.basename(p) for p in texcache.pictures(True)}      # the other half of that policy: height maps and masks under the camera are never read through an averaged copy
info.update(texture_policy=texcache.policy_digest(), read_whole=len(whole_))
check("scans that must be read whole have no tiled copy on disk (core/texcache.py WHOLE)", not stray_, stray_[:4] or f"0 copies of {len(texcache.WHOLE)} scans, {len(whole_)} of them in use")
check("zero raytraced AO nodes (nested groups included)", not ao, ao[:4] or 0)
check("zero light-path reflection tricks", not lp, lp[:4] or 0)
drv, blind = drivers(), sorted(k for k in DRIVEN if not hasattr(bpy.data, k))
info["drivers"] = len(drv)
check("zero drivers", not drv and not blind, drv[:4] or blind or 0)
check("diffuse-only fills <= 6", len(donly) <= 6, len(donly))
gonly = [o.name for o in obs if o.type in ("LIGHT", "MESH") and o.visible_glossy and not o.visible_camera and not o.visible_diffuse]
check("zero glossy-only reflection strips", not gonly, len(gonly))
near = [(a.name, b.name) for i, a in enumerate(lights) for b in lights[i + 1:] if (a.matrix_world.translation - b.matrix_world.translation).length < .15]
check("zero co-located duplicate lights", not near, near)
info["animated_lights"] = sum(1 for o in lights if (o.animation_data or o.data.animation_data) and not o.name.startswith("BRAKE_"))
check("lights carry no per-shot animation (brake lamps excepted: they follow the car's own deceleration)", info["animated_lights"] == 0)
from core import rig
off_ = []
for par, *_, run in rig.TAILS:                                # and that is proved, not assumed: every key must equal running power times the pedal of drive.braking()
    want = run * (1 + (rig.BRAKE - 1) * drive.braking(par.replace("TAXI_", "")))
    for tag in "LR":
        o = bpy.data.objects.get(f"BRAKE_{par.replace('TAXI_', '')}_{tag}")
        fc = fcurves(o.data.animation_data) if o and o.data.animation_data else []
        ok = len(fc) == 1 and fc[0].data_path == "energy" and o.parent and o.parent.name == par and not o.animation_data
        if not ok or max(abs(fc[0].evaluate(f) - want[f - 1]) for f in range(1, W.FRAMES + 1)) > .02:
            off_.append(f"{par}{tag}")
info["brake_lights"] = sum(o.name.startswith("BRAKE_") for o in lights)
red_ = 0.0
for n in (*drive.CARS, *drive.HEAVY):                          # and the lenses themselves: the red channel every lamp material reads
    fc = next(c for c in fcurves(bpy.data.objects[f"TAXI_{n}_body" if n in drive.CARS else n].animation_data) if c.data_path == "color" and c.array_index == 0)
    want = 1 - drive.braking(n)
    red_ = max(red_, max(abs(fc.evaluate(f) - want[f - 1]) for f in range(1, W.FRAMES + 1)))
info["brake_lens_error"] = round(red_, 5)
check(f"tail lenses follow the same pedal on every vehicle (all {W.FRAMES} frames)", red_ <= .001, info["brake_lens_error"])
check(f"brake lamps are driven by vehicle deceleration alone (all {W.FRAMES} frames)", not off_ and info["brake_lights"] == 2 * len(rig.TAILS), off_ or f"{info['brake_lights']} lamps")
check("materials <= 400", len(bpy.data.materials) <= 400, len(bpy.data.materials))
check("materials within the build budget of 396, four short of the cap", len(bpy.data.materials) <= 396, len(bpy.data.materials))
foreign = [m.name for m in bpy.data.materials if m.library is None or os.path.basename(m.library.filepath) != "lib_materials.blend"]
check("every material comes from lib_materials.blend", not foreign, foreign[:5])
inside = lambda p, l=None: os.path.realpath(bpy.path.abspath(p, library=l)).startswith(os.path.realpath(paths.ROOT) + os.sep)
bad = [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file and not (os.path.exists(bpy.path.abspath(i.filepath, library=i.library)) and i.filepath.startswith("//") and inside(i.filepath, i.library))]
check("all images exist, relative and inside opus_build", not bad, bad[:5])
broken = []
for i in bpy.data.images:                                    # decode every map end to end, not just stat it
    if i.source == "FILE" and not i.packed_file:
        f_ = oiio.ImageInput.open(bpy.path.abspath(i.filepath, library=i.library))
        px_ = f_ and f_.read_image(0, 0, 0, f_.spec().nchannels, oiio.UINT8)
        if px_ is None or (f_.geterror() if f_ else True):
            broken.append(i.name)
        if f_:
            f_.close()
check("every texture decodes completely", not broken, broken or f"{len(bpy.data.images)} images")
bad = [l.filepath for l in bpy.data.libraries if not l.filepath.startswith("//")]
check("master.blend holds only relative library paths", not bad and len(bpy.data.libraries) == len(MODULES) + 1, f"{len(bpy.data.libraries)} libraries {bad}")
twins = 0
for m in meshes:                                             # coincident flipped faces z-fight in Cycles
    n = len(m.polygons)
    if n:
        c, a = np.empty(n * 3, np.float32), np.empty(n, np.float32)
        m.polygons.foreach_get("center", c); m.polygons.foreach_get("area", a)
        vi, st = np.empty(len(m.loops), np.int32), np.empty(n, np.int32)
        m.loops.foreach_get("vertex_index", vi); m.polygons.foreach_get("loop_start", st)
        co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", co)
        q = co.reshape(-1, 3)[vi].astype(np.float64) - np.repeat(c.reshape(-1, 3), np.diff(np.r_[st, len(vi)]), 0)
        mom = np.add.reduceat(np.c_[q * q, q * np.roll(q, 1, 1)], st)    # second moments: same centre AND same shape
        key_ = np.c_[c.reshape(-1, 3), np.sqrt(np.abs(mom)) * np.sign(mom)]
        for sel, fine_ in ((a > 1e-5, 1e4), ((a <= 1e-5) & (a > 1e-12), 1e6)):      # small faces are compared on a grid a hundred times finer, not left out
            k = np.round(key_[sel] * fine_).astype(np.int64)
            twins += len(k) - len(np.unique(k, axis=0))
info["coincident_faces"] = twins
check("zero coincident duplicate surfaces", twins == 0, twins)
src = [f"{r}/{f}" for r, _, fs in os.walk(paths.ROOT) for f in fs if f.endswith(".py")]
ALLOW = ("bpy.ops.render.render", "bpy.ops.wm.save_as_mainfile", "bpy.ops.wm.open_mainfile")
ops = [f"{os.path.relpath(p, paths.ROOT)}:{m}" for p in src for m in re.findall(r"bpy\.ops\.[a-z_.]+", open(p).read()) if m not in ALLOW and "checks/" not in p]
check("geometry built without bpy.ops", not ops, ops)
reused = [p for p in src if re.search(r"import\s+(bkit|eye)\b|from\s+work", open(p).read())]
check("no imports from the Neon implementation", not reused, reused)

# --- libraries and provenance --------------------------------------------------------
files = [f"{paths.PUBLISH}/{m}.blend" for m in ["lib_materials", "master"] + ["mod_" + x for x in MODULES]]
raw = [os.path.basename(p) for p in files if open(p, "rb").read(4) != b"\x28\xb5\x2f\xfd"]
info["blend_mb"] = round(sum(map(os.path.getsize, files)) / 1e6, 2)
check("all .blend files Zstd-compressed", not raw, f"{info['blend_mb']} MB {raw}")
st = manifest.stale(["materials"] + MODULES + ["assemble"])
lock_ = json.load(open(f"{paths.ROOT}/core/assets.lock.json"))  # downloaded scans: the bytes in use are the bytes that were locked
used_ = {os.path.relpath(bpy.path.abspath(i.filepath, library=i.library), f"{paths.ROOT}/assets/cc0_r12") for i in bpy.data.images if "cc0_r12" in i.filepath}
odd_ = [p for p in used_ if p in lock_ and manifest.sha(f"{paths.ROOT}/assets/cc0_r12/{p}") != lock_[p]["sha256"]] + [p for p in used_ if p not in lock_ and not any(k.endswith("pack.zip") and p.startswith(os.path.dirname(k)) for k in lock_)]
check("every downloaded CC0 map in use matches core/assets.lock.json", used_ and not odd_ and all(v["licence"].startswith("CC0") for v in lock_.values()), odd_[:4] or f"{len(used_)} maps")
check("manifest matches sources, artwork, assets and binaries (assemble included)", not st, st[:6])

# --- sign continuity --------------------------------------------------------------------
dead = [m.name for m in bpy.data.materials if m.name.startswith("sg_") and m.node_tree for x in m.node_tree.nodes if x.bl_idname == "ShaderNodeTexImage" and x.image
        and x.image.depth == 32 and not any(q.type == "BSDF_PRINCIPLED" and q.inputs["Alpha"].is_linked for q in m.node_tree.nodes) and m.name != "sg_dsd" and x.image.alpha_mode != "CHANNEL_PACKED"]
check("sign lettering survives its stroke map (channel-packed alpha)", not dead, dead)
face = [o for o in obs if o.type == "MESH" and any(s and s.name == "sg_seafood" for s in o.data.materials)]
check("JENEY LOBSTER SEAFOOD exists exactly once", len(face) == 1, [o.name for o in face])
s = face[0]
mw = s.matrix_world.copy()
up, nrm = (mw.to_3x3() @ Vector((0, 1, 0))).normalized(), (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
check("sign strictly plumb", abs(up.z - 1) < 1e-6 and abs(nrm.z) < 1e-6, f"up.z={up.z:.7f} n.z={nrm.z:.7f}")
check("sign on the far side of the road", mw.translation.y > W.KERB_F, round(mw.translation.y, 2))
em = {i for i, m in enumerate(s.data.materials) if m.name.startswith(("sg_", "neon_"))}
def glows(m):
    """Does any light leave this shader? Walks the live graph back from the output, through mixes, reroutes and groups; whatever is linked or
    animated counts as lit unless it is a plain zero."""
    if m is None or m.node_tree is None:
        return []
    out, seen, hot = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None), set(), []
    if out is None:
        return ["no output"]
    lit = lambda i: i.is_linked or (max(i.default_value[:3]) if hasattr(i.default_value, "__len__") else i.default_value) > 0
    todo = [(l.from_node, l.from_socket, ()) for k in ("Surface", "Volume") for l in out.inputs[k].links if l.is_valid and not l.is_muted]
    while todo:
        n, sk, stack = todo.pop()
        if (n, sk.identifier, stack) in seen:
            continue
        seen.add((n, sk.identifier, stack))
        t = n.bl_idname
        if (t == "ShaderNodeEmission" and lit(n.inputs["Strength"])) or (t in ("ShaderNodeBsdfPrincipled", "ShaderNodeVolumePrincipled") and lit(n.inputs["Emission Strength"]) and lit(n.inputs["Emission Color"])) or (t == "ShaderNodeVolumePrincipled" and lit(n.inputs["Blackbody Intensity"])) or t == "ShaderNodeBackground":
            hot.append(f"{m.name}:{n.name}")
        if t == "ShaderNodeGroup":
            o_ = next(q for q in n.node_tree.nodes if q.bl_idname == "NodeGroupOutput" and q.is_active_output)
            todo += [(l.from_node, l.from_socket, stack + (n,)) for i in o_.inputs if i.identifier == sk.identifier for l in i.links]
            continue
        if t == "NodeGroupInput" and stack:
            todo += [(l.from_node, l.from_socket, stack[:-1]) for i in stack[-1].inputs if i.identifier == sk.identifier for l in i.links]
            continue
        todo += [(l.from_node, l.from_socket, stack) for i in n.inputs if i.type == "SHADER" or t in ("NodeReroute",) for l in i.links if l.is_valid and not l.is_muted]
    return hot
back, inv = [], mw.inverted()
for o in obs:                                                  # everything that stands within the sign's own footprint, whatever it is called
    if o.type != "MESH" or not o.data.materials:
        continue
    q = np.c_[np.array(o.bound_box), np.ones(8)] @ np.array(inv @ o.matrix_world).T
    if (q[:, 0].min() > 2.4 or q[:, 0].max() < -2.4 or q[:, 1].min() > 1.1 or q[:, 1].max() < -1.1 or q[:, 2].min() > -.004 or q[:, 2].max() < -.60) or np.ptp(q[:, :3], axis=0).max() > 14:
        continue
    lit_ = {i: glows(m) for i, m in enumerate(o.data.materials)}
    if not any(lit_.values()):
        continue
    X = np.array(inv @ o.matrix_world)
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
    for p in o.data.polygons:
        if lit_[p.material_index]:
            v = co[list(p.vertices)]
            if v[:, 2].min() < -.0045 and -.60 < v[:, 2].max() and (np.abs(v[:, 0]) < 2.3).any() and (np.abs(v[:, 1]) < 1.0).any():
                back.append(f"{o.name}:{lit_[p.material_index][0]}")
check("rear casing: nothing behind the enamel gives light (every shader graph walked, every object in its footprint)", not back, sorted(set(back)) or 0)
sp = json.load(open(f"{paths.TEX}/signs.json"))["seafood"]
AIR = ("RAIN", "MIST", "STEAM", "SPRAY", "EXHAUST")
for f in (W.INTERIOR[3], W.SHOTS[0], W.SHOTS[2], W.SHOTS[3]):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.matrix_world
    ci = cam.inverted()
    def px(p):
        q = ci @ p
        return .5 + q.x / -q.z * W.FPX, .5 - q.y / -q.z * W.FPX * 16 / 9
    cs = [px(mw @ Vector((a * sp["w"] / 2, b * sp["h"] / 2, 0))) for a in (-1, 1) for b in (-1, 1)]
    box = (min(c[0] for c in cs), max(c[0] for c in cs), min(c[1] for c in cs), max(c[1] for c in cs))
    hit = tot = 0
    for i in range(25):                                      # visibility rays onto the English line
        for j in (-.64, -.56, -.48):
            tgt = mw @ Vector((-1.75 + 3.5 * i / 24, j, .006))
            o = cam.translation.copy(); d = (tgt - o).normalized()
            while True:
                ok, loc, _, _, ob, _ = scene.ray_cast(dg, o, d, distance=(tgt - o).length + .05)
                if ok and ob.name.startswith(AIR):
                    o = loc + d * .003; continue
                break
            tot += 1
            hit += bool(ok and ob.name == s.name)
    clear = n_ = 0
    for i in range(41):                                      # and onto the whole face, green border included
        for j in range(13):
            tgt = mw @ Vector(((i / 20 - 1) * (sp["w"] / 2 - .06), (j / 6 - 1) * (sp["h"] / 2 - .06), .006))
            o = cam.translation.copy(); d = (tgt - o).normalized()
            while True:
                ok, loc, _, _, ob, _ = scene.ray_cast(dg, o, d, distance=(tgt - o).length + .05)
                if ok and ob.name.startswith(AIR):
                    o = loc + d * .003; continue
                break
            n_ += 1
            clear += bool(ok and (ob.name == s.name or (loc - tgt).length < .16))      # its own tubes and standoffs count as the sign
    info[f"sign_face_clear_f{f:04d}"] = round(clear / n_, 4)
    check(f"f{f:04d} whole sign face open to the eye (100 %)", clear == n_, f"{clear}/{n_}")
    check(f"f{f:04d} sign fully in frame, English line unobstructed", box[0] > 0 and box[1] < 1 and box[2] > 0 and box[3] < 1 and hit == tot,
          f"x {box[0]:.3f}-{box[1]:.3f} y {box[2]:.3f}-{box[3]:.3f} visible {hit}/{tot}")
from core.kit import ART_K, TUBE_R
from post.grade import read_image
art = read_image(f"{paths.TEX}/sign_seafood.png")[..., :3] @ np.array((.2126, .7152, .0722))
rows_ = np.where((art > .40).sum(1) > 6)[0]                  # cream English lettering
low_text = (.5 - (rows_.max() + 1) / art.shape[0]) * sp["h"] * ART_K[1]      # the artwork quad is inset inside its tray
bd = sp["border"]
tube = -sp["h"] / 2 + bd["inset"] + (bd["n"] - 1) * bd.get("pitch", .042) + bd.get("r", TUBE_R)      # crown of the innermost green tube
info["english_to_tube_gap_mm"] = round(float(low_text - tube) * mw.to_scale().x * 1000, 1)
check("JENEY LOBSTER SEAFOOD clears the lower green tube", info["english_to_tube_gap_mm"] > 25, f"{info['english_to_tube_gap_mm']} mm")
gd = [o for o in obs if o.name.startswith("SIGN_gdragon")]
check("GOLDEN DRAGON distinct, single, far side", len(gd) == 1 and gd[0].matrix_world.translation.y > W.KERB_F)

# --- registrations --------------------------------------------------------------------------
reg = {}
for o in obs:
    if o.type == "MESH":
        q = o.data.name.split(".")[0]
        if q.startswith("plate_"):                            # each plate is a mesh of its own, its picture chosen by its UVs
            uv_ = np.array([l.vector[:] for l in o.data.uv_layers[0].uv])[-4:]
            u0, v0, u1, v1 = card(q)
            if np.allclose([uv_[:, 0].min(), uv_[:, 1].min(), uv_[:, 0].max(), uv_[:, 1].max()], (u0, v0, u1, v1), atol=1e-4) and any(m and m.name == "sg_cards" for m in o.data.materials):
                reg.setdefault(q[6:-2], set()).add(o.parent.name if o.parent else o.name)
dup = {k: sorted(v) for k, v in reg.items() if len(v) > 1}
texts = [tuple(r["t"] for r in SIGNS[f"plate_{k}_r"]["rows"]) for k in reg]
info["plates"] = len(reg)
check("every vehicle and scooter carries its own registration", not dup and len(set(texts)) == len(reg) == 13, dup or f"{len(reg)} unique")

# --- STRICT NO-HANDS (static part) ----------------------------------------------------------
from checks.sweep import coords_ as coords, merge
BAD = re.compile(r"hand(?!rail)|finger|thumb|palm|wrist|forearm|elbow|sleeve|glove|(?<![a-z])arm(?![a-z])", re.I)
limb = [n for n in [o.name for o in obs] + [m.name for m in meshes] if BAD.search(n)]
check("zero forbidden limb objects scene-wide", not limb, limb)
body = [o for o in obs if o.name.startswith("BODY")]
check("BODY = boots + cargo trousers only", all(re.match(r"^BODY_(boot|shin|thigh|trouser)_[LR]$", o.name) for o in body), len(body))
bm = {m.name for o in body if o.type == "MESH" for m in o.data.materials}
is_skin = lambda n: n in ("face", "cab_driver_skin") or n.startswith("skin")
check("BODY uses no skin material", not any(map(is_skin, bm)), sorted(bm))
low = []
for m in meshes:                                             # exposed skin exists only on heads and necks
    k = [i for i, x in enumerate(m.materials) if x and is_skin(x.name)]
    if k:
        z = min((m.vertices[i].co.z for p in m.polygons if p.material_index in k for i in p.vertices), default=9)
        if z < 1.35 and m.name not in ("taxi_crown_body", "PHARM_interior", "DRAGON_interior"):
            low.append((m.name, round(z, 2)))
        elif z < 1.35:                                        # people sitting down, and the driver: every separate piece of skin is a head with its neck, or one of the driver's two hands on the wheel
            par = {}
            def root_(a):
                while par.setdefault(a, a) != a:
                    a = par[a]
                return a
            for p in m.polygons:
                if p.material_index in k:
                    for i in p.vertices[1:]:
                        par[root_(i)] = root_(p.vertices[0])
            lump = {}
            for i in par:
                lump.setdefault(root_(i), []).append(m.vertices[i].co[:])
            hands_ = 0
            for q in map(np.array, lump.values()):
                lo_, hi_ = q.min(0), q.max(0)
                if .18 < hi_[2] - lo_[2] < .34 and lo_[2] > (.95 if "taxi" not in m.name else 1.10):
                    continue
                grip = "taxi" in m.name and (lo_ > (.22, -.68, .92)).all() and (hi_ < (.62, -.04, 1.24)).all() and len(q) > 60
                hands_ += grip
                if not grip:
                    low.append((m.name, lo_.round(2).tolist(), hi_.round(2).tolist()))
            if "taxi" in m.name:
                info["driver_hands_on_wheel"] = hands_
                if hands_ != 2:
                    low.append((m.name, f"{hands_} hands on the wheel"))
loose_ = []                                                  # real hairs: each root sits in the scalp of the head it belongs to
for o in obs:
    if o.type == "CURVES":
        k_ = coords(o.data).reshape(len(o.data.curves), -1, 3)
        me = next(q for q in ([c for c in o.parent.children] if o.parent else obs) if q.type == "MESH" and (q.name == o.name[:-5] if not o.parent else "taxi" in q.data.name and q.name == o.parent.name + "_body" if o.parent.name.startswith("TAXI_") else "person" in q.data.name)).data      # a driver's hair hangs beside the body of his cab, and he sits in that
        from mathutils.bvhtree import BVHTree as Tree_
        t_ = Tree_.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons if me.materials[p.material_index].name in ("hair", "cab_driver_hair")])      # the cap the strands grow from
        far_ = max(t_.find_nearest(Vector(p))[3] for p in k_[::97, 0])
        if o.parent and o.parent.name.startswith("TAXI_"):
            info.setdefault("driver_hair_far_mm_min_z", {})[o.name] = (round(far_ * 1000, 2), round(float(k_[..., 2].min()), 3))
        if far_ > .012 or k_[..., 2].min() < (1.18 if "taxi" in me.name else 1.25):      # a man at the wheel sits lower than anyone in the street stands
            loose_.append((o.name, round(far_, 4), round(float(k_[..., 2].min()), 3)))
info["heads_of_hair"], info["hairs"] = sum(o.type == "CURVES" for o in obs), sum(len(o.data.curves) for o in obs if o.type == "CURVES")
check("every head of hair (native curves) is rooted in its own scalp", info["heads_of_hair"] >= 8 and not loose_, loose_[:4] or f"{info['heads_of_hair']} heads, {info['hairs']} hairs")
info["skinned_figures"] = sum(any(x and is_skin(x.name) for x in m.materials) for m in meshes)
check("no exposed skin below the neck on any figure", not low and info["skinned_figures"] >= 12, low[:4] or info["skinned_figures"])
grab = [o.name for o in obs if re.search(r"handle|knob|lever", o.name, re.I)]
check("doors carry no handle/knob/lever geometry", not grab, grab)

# --- hoods: worn on the head they cover ------------------------------------------------------
from mathutils.bvhtree import BVHTree


def hood_report(me):
    """Per stride pose of a hooded figure: hair vertices with cloth between them and the skull (= hair outside the hood),
    the thinnest cover of cloth over hair, and how far the face opening is turned away from the face."""
    mat = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mat)
    name = [m.name if m else "" for m in me.materials]
    vs = [tuple(p.vertices) for p in me.polygons]
    of = lambda t: [vs[i] for i in np.where(np.isin(mat, [i for i, n in enumerate(name) if t(n)]))[0]]
    cloth_, hair, eyes = of(lambda n: n.startswith("pon_")), of(lambda n: n == "hair"), of(lambda n: n == "iris")
    out, cover, off = 0, 9.0, 0.0
    for b in (me.shape_keys.key_blocks if me.shape_keys else [me]):
        d = b.data if me.shape_keys else b.vertices
        a = np.empty(len(d) * 3, np.float32); d.foreach_get("co", a); a = a.reshape(-1, 3)
        tree = BVHTree.FromPolygons(a.tolist(), cloth_)
        h = a[sorted({i for f in hair for i in f})]
        c = Vector((h.max(0) + h.min(0)) / 2)
        for p in h:
            v = Vector(p) - c
            q = tree.ray_cast(c, v.normalized())
            if q[0]:
                out += q[3] < v.length
                cover = min(cover, q[3] - v.length)
        e = [a[list({i for f in eyes for i in f if (a[i, 1] > a[[j for f in eyes for j in f], 1].mean()) == s})].mean(0) for s in (True, False)]
        side = e[0] - e[1]
        fwd = Vector((side[1], -side[0], 0)).normalized()      # the face looks square to the line between its eyes
        eye = Vector((e[0] + e[1]) / 2)
        span = []
        for s in (-1, 1):                                     # swing out from straight ahead until cloth is met on each side
            for t in range(0, 181, 2):
                if tree.ray_cast(eye - fwd * .06, Matrix.Rotation(math.radians(s * t), 3, "Z") @ fwd, .6)[0]:
                    break
            span.append(t)
        off = max(off, abs(span[1] - span[0]) / 2 if min(span) > 0 else 180)
    return int(out), float(cover), float(off)


def arch_gaps(me):
    """Degrees round each wheel arch of a cab at which one looks past the rolled lip into the well: level rays from outside, one a degree, 10, 18 and 26 mm beyond the
    arch's own radius. Sheet steel (or a trim standing proud of it) must stop every one of them at the car's side."""
    from modules.taxi import AX_F, AX_R, R_ARCH, WR, side_y
    tree, out, n = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]), {}, 0
    for tag, ax in (("front", AX_F), ("rear", AX_R)):
        for sg in (1, -1):
            for d in (.010, .018, .026):
                for a in range(4, 177):
                    x, z = ax + (R_ARCH + d) * math.cos(math.radians(a)), WR + (R_ARCH + d) * math.sin(math.radians(a))
                    q = tree.ray_cast(Vector((x, sg * 1.3, z)), Vector((0, -sg, 0)))[0]
                    n += 1
                    if q is None or sg * q.y < side_y(x, z) - .03:
                        out.setdefault(f"{tag} {'left' if sg > 0 else 'right'}", set()).add(a)
    return {k: sorted(v) for k, v in out.items()}, n


gaps_, n_ = arch_gaps(bpy.data.objects["TAXI_KF3627_body"].data)
info["taxi_arch_gap_degrees"] = sum(map(len, gaps_.values()))
check("no gap between a cab's flank and the lip of its wheel arches (rays at every degree, three radii, all four arches)", not gaps_, {k: v[:8] for k, v in gaps_.items()} or f"{n_} rays")

hood_ = {m.name: hood_report(m) for m in meshes if m.get("hood_up")}
info.update(hooded_figures=len(hood_), hood_hair_pokes=sum(v[0] for v in hood_.values()), hood_min_cover_mm=round(min(v[1] for v in hood_.values()) * 1000, 1), hood_max_misalignment_deg=round(max(v[2] for v in hood_.values()), 1))
check("hair never pokes through a hood (every hooded figure, every stride pose, >= 2 mm of cover)", len(hood_) >= 7 and all(v[0] == 0 and v[1] >= .002 for v in hood_.values()), {k: (v[0], round(v[1] * 1000, 1)) for k, v in hood_.items()})
check("hoods turn with the heads inside them (opening within 12 deg of the face)", all(v[2] <= 12 for v in hood_.values()), {k: round(v[2], 1) for k, v in hood_.items()})

def layer_pokes(me):
    """Vertices of the clothes underneath that lie outside the rain sheet (seen from the body's axis), over every stride pose."""
    mat = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mat)
    name = [m.name if m else "" for m in me.materials]
    of = lambda t: [tuple(me.polygons[int(i)].vertices) for i in np.where(np.isin(mat, [i for i, n in enumerate(name) if t(n)]))[0]]
    cloth_, under, n = of(lambda s: s.startswith("pon_")), of(lambda s: s == "jumper"), 0
    for b in (me.shape_keys.key_blocks if me.shape_keys else [me]):
        d = b.data if me.shape_keys else b.vertices
        a = np.empty(len(d) * 3, np.float32); d.foreach_get("co", a); a = a.reshape(-1, 3)
        tree = BVHTree.FromPolygons(a.tolist(), cloth_)
        for p in a[sorted({i for f in under for i in f})]:
            v = Vector((p[0], p[1], 0))
            q = tree.ray_cast(Vector((0, 0, p[2])), v.normalized())
            n += bool(q[0] and q[3] < v.length)
    return n


pokes = {m.name: layer_pokes(m) for m in meshes if m.name.startswith("person_")}
info["clothing_pokes"] = sum(pokes.values())
check("nothing worn underneath cuts through a poncho (every figure, every stride pose)", len(pokes) >= 12 and not any(pokes.values()), {k: v for k, v in pokes.items() if v} or f"{len(pokes)} figures")

# --- Whole-film sweep, one evaluation per frame, cut into slices that run side by side (checks/sweep.py) ---
# Footprints are the real meshes: support functions of every vertex, not circles or boxes.
import pickle, subprocess, tempfile, time
t0_, SLICES = time.time(), int(os.environ.get("AUDIT_WORKERS", 24))
cuts = [round(1 + W.FRAMES * i / SLICES) for i in range(SLICES + 1)]
with tempfile.TemporaryDirectory() as td:
    jobs = []
    for i in range(SLICES):
        log = open(f"{td}/{i}.log", "w+")
        jobs.append((log, f"{td}/{i}.pickle", subprocess.Popen([bpy.app.binary_path, "-t", "4", "-b", "--factory-startup", "--python-exit-code", "1", "-P", f"{paths.ROOT}/checks/sweep.py", "--",
                                                                str(cuts[i]), str(cuts[i + 1] - 1), f"{td}/{i}.pickle"], stdout=log, stderr=subprocess.STDOUT)))
    parts = []
    for log, out_, p in jobs:
        if p.wait():
            log.seek(0)
            raise RuntimeError("sweep worker failed:\n" + log.read()[-3000:])
        parts.append(pickle.load(open(out_, "rb")))            # our own file, written seconds ago by our own child
R = merge(parts)
info["sweep_s"] = round(time.time() - t0_, 1)
best, b_solid, b_can, b_kerb, tight, worst, axle, yaw, steer = (R[k] for k in ("best", "b_solid", "b_can", "b_kerb", "tight", "worst", "axle", "yaw", "steer"))
hip_gap, knee_gap, jump, legs, snap, boot_pos, hit_, leg_hit, door_hit, door_leg = (R[k] for k in ("hip_gap", "knee_gap", "jump", "legs", "snap", "boot_pos", "hit", "leg_hit", "door_hit", "door_leg"))
cars, RULE, LABEL = R["cars"], R["rule"], R["label"]
# canopy steel must not stripe the lettering the Shot 03 look-up reads
scene.frame_set(906)
eye_ = Vector(scene.camera.matrix_world.translation)
steel = []
for o in obs:
    if o.type == "MESH" and o.name.startswith(("TRUSS_", "CANOPY_", "GANTRY")):
        a_ = coords(o.data) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        ok_ = [i for i, m_ in enumerate(o.data.materials) if m_ and "cable" not in m_.name]
        fs_ = [tuple(p.vertices) for p in o.data.polygons if p.material_index in ok_]
        if fs_:
            steel.append(BVHTree.FromPolygons(a_.tolist(), fs_))
striped = {}
for n_ in ("kamwah_big", "siumei_v", "wingon_v", "bank_v", "mingwah_l", "clock_l", "pawn_coin", "pawn_gourd", "ice_l", "SEAFOOD_JENEY_LOBSTER"):
    o = bpy.data.objects["SIGN_" + n_]
    lo_, hi_ = coords(o.data).min(0), coords(o.data).max(0)
    rays = [o.matrix_world @ Vector((*(lo_ + (hi_ - lo_) * (.14 + .72 * i / 24, .14 + .72 * j / 24, 0))[:2], hi_[2] + .01)) for i in range(25) for j in range(25)]
    k_ = sum(any(t.ray_cast(eye_, (p - eye_).normalized(), (p - eye_).length)[0] for t in steel) for p in rays) / len(rays)
    if k_ > .01:
        striped[n_] = round(k_, 3)
check("no canopy steel across the lettering of the 10 look-up signs", not striped, striped or 0)
info.update(**R["counts"], frames_swept=W.FRAMES)
check("the sweep saw every vehicle in the street", R["counts"]["vehicles"] == len(drive.CARS) + len(drive.HEAVY) + sum(bool(re.match(r"FARCAR_.+_\d+$", o.name)) for o in scene.objects), R["counts"]["vehicles"])
back_ = {n: round(float(np.diff(drive.track(n)["travel"]).min() * 1000), 2) for n in [*drive.CARS, *drive.HEAVY]}
check("no vehicle ever rolls backwards", min(back_.values()) > -.05, back_)
info["min_light_gap_m"] = round(R["light_gap"][0], 3)
check("no two lights ever come within 0.15 m, whatever they ride on (every frame)", R["light_gap"][0] >= .15, R["light_gap"])
for k, lim in RULE.items():
    v, tag = best[k]
    info["min_gap_" + LABEL[k].replace("-", "_").replace(" ", "_") + "_m"] = round(v, 3)
    check(f"0 {LABEL[k]} overlaps, gap >= {lim:.3f} m, {W.FRAMES} frames", v > 0 and v >= lim, f"{v:.3f} m {tag}")
info.update(min_gap_ped_solid_m=round(b_solid[0], 3), min_gap_umbrella_wall_m=round(b_can[0], 3), min_kerb_margin_m=round(b_kerb[0], 3))
check(f"0 pedestrian-wall/stall/rail overlaps, gap >= 0.025 m, {W.FRAMES} frames", b_solid[0] >= .025, f"{b_solid[0]:.3f} m {b_solid[1]}")
check(f"0 umbrella-wall overlaps, {W.FRAMES} frames", b_can[0] > 0, f"{b_can[0]:.3f} m {b_can[1]}")
info.update(umbrella_awning_hits=len(hit_), umbrella_awning_tests=R["sway"])
check("0 umbrella-awning/tarp/sign intersections (triangle test)", not hit_, sorted(hit_))
info.update(leg_door_tests=R["near_door"], pov_leg_furniture_hits=len(leg_hit), door_furniture_hits=len(door_hit), pov_leg_door_hits=len(door_leg))
check(f"0 POV leg/boot intersections with stone steps, furniture, stalls, rails and walls, {W.FRAMES} frames", not leg_hit, sorted(leg_hit.items()))
check("0 door leaf intersections with furniture and walls through both swings", not door_hit, sorted(door_hit.items()))
# #408 is one solid building: nothing in it is stowed, swapped or flown in for a shot (fidelity/locks.md, lock 8)
MOVERS = re.compile(r"^(POV$|BODY_|PED_|VENDOR_|UMB|TAXI_|DECKER|MINIBUS|PLATOON_|FARCAR_|SCOOTER_|BEADS_|RAIN_|SPRAY_|MIST_|STEAM_|EXHAUST_|FLAME|L_|BRAKE_)")      # the walker, people, traffic, weather, lamps (these have checks of their own)
LEAF_ = ("DOOR_main_hinge", "DOOR_main", "DOOR_paint", "DOOR_glass")      # the one leaf that swings


def flown(objects):
    """What could be moved, scaled, hidden or swapped at any frame of the film though it is part of the built street, as {name: why}. It asks for no list of set pieces: whatever is not a known mover counts as
    architecture (HOME_, INT_, GUARDRAIL, STALL_, FAR_, NEAR_, DIST_, and any name not thought of yet), and must hold no action, NLA strip, driver or constraint, neither itself nor on its mesh, its shape keys or
    anything it hangs from. With nothing keyed it stands where it stands on every frame. The door leaf may turn on its hinge and do nothing else."""
    def keyed(d):
        a = getattr(d, "animation_data", None)
        return ([c.data_path for c in fcurves(a)] if a and a.action else []) + (["NLA"] if a and len(a.nla_tracks) else []) + (["driver"] if a and len(a.drivers) else [])
    out = {}
    for o in objects:
        if o.name.startswith("HALL_"):
            out[o.name] = "HALL_*"
        elif not MOVERS.match(o.name):
            q = o
            while q is not None and o.name not in out:
                why = keyed(q) + keyed(q.data) + keyed(getattr(q.data, "shape_keys", None)) + [c.type for c in q.constraints]
                if q.name in LEAF_ and o.name in LEAF_:
                    why = [w for w in why if w != "rotation_euler"]
                if why or (q is not o and MOVERS.match(q.name)):
                    out[o.name] = f"{q.name}: {', '.join(sorted(set(why))) or 'rides on it'}"
                q = q.parent
    return out


flown_ = flown(obs)
info["flown_set_pieces"], info["static_architecture_objects"] = len(flown_), sum(not MOVERS.match(o.name) and o.name not in LEAF_ for o in obs)
check(f"zero flown set pieces (physically consistent static #408 architecture: 0 HALL_* objects, no key, constraint or moving parent on any built object, all {W.FRAMES} frames; only the door leaf turns on its hinge)", not flown_, dict(list(flown_.items())[:6]) or f"{info['static_architecture_objects']} built objects at rest")
check("0 door leaf intersections with the POV legs", not door_leg, sorted(door_leg.items()))
# seated opening: cast a screen grid and count what is really trouser on camera
knee = {}
room = []                                                    # what can stand between a seated eye and his own knees
for o in obs:
    if o.type == "MESH" and o.name.startswith(("INT_", "HOME_frontage")):
        a_ = coords(o.data) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        room.append(BVHTree.FromPolygons(a_.tolist(), [tuple(p.vertices) for p in o.data.polygons]))
for f in (1, 28, W.INTERIOR[0], 92):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    m, (tr_, br_, bl_, tl_) = scene.camera.matrix_world.copy(), scene.camera.data.view_frame(scene=scene)
    mine = []
    for nm in "LR":
        e = bpy.data.objects[f"BODY_trouser_{nm}"].evaluated_get(dg)
        X_ = np.array(e.matrix_world)
        v = np.empty(len(e.data.vertices) * 3, np.float32)
        e.data.vertices.foreach_get("co", v)
        mine.append((nm, BVHTree.FromPolygons((v.reshape(-1, 3) @ X_[:3, :3].T + X_[:3, 3]).tolist(), [tuple(p.vertices) for p in e.data.polygons])))
    cnt, gx, gy, eye0 = {"L": 0, "R": 0}, 192, 108, m.translation
    for ix in range(gx):
        for iy in range(gy // 2):                             # lower half of the frame, from the bottom edge up
            p = bl_ + (br_ - bl_) * ((ix + .5) / gx) + (tl_ - bl_) * ((iy + .5) / gy)
            d = (m.to_3x3() @ p).normalized()
            hits = [(q[3], nm) for nm, t in mine for q in (t.ray_cast(eye0, d, 2.5),) if q[0]]
            if hits:
                far_, nm = min(hits)
                if not any(t.ray_cast(eye0, d, far_)[0] for t in room):
                    cnt[nm] += 1
    knee[f] = {k: round(100 * v / (gx * gy), 2) for k, v in cnt.items()}
info["seated_knee_screen_pct"] = knee
check("both charcoal knees on screen through the seated opening (each >= 1.0 % of frame at f1, f28, f78, f92)", all(v >= 1.0 for d in knee.values() for v in d.values()), knee)
slide = 0.0
for n, v in boot_pos.items():                                # any motion at all of heel, toe or ball while looking down
    v = np.array(v)
    pts = np.stack([v @ np.array((x, y, 0, 1.0)) for x, y in ((0, 0), (0, .30), (.05, .20))], 1)
    slide = max(slide, float(np.linalg.norm(pts - pts[:1], axis=2).max()) * 1000)
eye_ = gait.get()["cam"]
f_ = W.SHOTS[1] - 1
ank = np.mean([gait.get()["feet"][s_][f_, :2] for s_ in (-1, 1)], 0)
bl = gait.get()["blink"]
info.update(blinks=len(W.BLINKS), blink_on_hero=float(max(bl[f - 1] for f in W.SHOTS + W.INTERIOR)))
check("8-12 natural blinks, eyes open on every hero still", 8 <= len(W.BLINKS) <= 12 and info["blink_on_hero"] == 0, f"{len(W.BLINKS)} blinks")
info.update(max_lookdown_foot_slide_mm=round(slide, 3), lookdown_eye_to_ankle_cm=round(float(np.hypot(*(eye_[f_, :2] - ank))) * 100, 1), lookdown_window=list(W.LOOKDOWN))
check("boots stay planted through the whole look-down (slide <= 2.0 mm)", slide <= 2.0, f"{slide:.3f} mm over f{W.LOOKDOWN[0]}-{W.LOOKDOWN[1]}")
check("eye sits 8-15 cm ahead of the ankles at the look-down", 8 <= info["lookdown_eye_to_ankle_cm"] <= 15, f"{info['lookdown_eye_to_ankle_cm']} cm")
v_ = np.gradient(axle, axis=0) * W.FPS
a_ = np.hypot(*np.moveaxis(np.gradient(v_, axis=0) * W.FPS, 2, 0))
sp_ = np.hypot(v_[..., 0], v_[..., 1])
sl = np.degrees(np.abs((np.arctan2(v_[..., 1], v_[..., 0]) - yaw + np.pi) % (2 * np.pi) - np.pi))
sl = np.where(sp_ > .25, sl, 0)
i, j = np.unravel_index(sl.argmax(), sl.shape); k, l = np.unravel_index(a_.argmax(), a_.shape)
info.update(max_rear_axle_slip_deg=round(float(sl.max()), 3), max_vehicle_accel_mps2=round(float(a_.max()), 3), max_vehicle_speed_mps=round(float(sp_.max()), 2))
check("rear axles never slip sideways (<= 2.0 deg)", sl.max() <= 2.0, f"{sl.max():.3f} deg {cars[j]} f{i + 1}")
check("vehicle acceleration, braking and cornering <= 4.0 m/s2", a_.max() <= 4.0, f"{a_.max():.2f} m/s2 {cars[l]} f{k + 1}")
# steering, measured twice: the wheels say one angle, the path the chassis really drives says another
un = np.unwrap(yaw, axis=0)
ds, dh = np.zeros_like(un), np.zeros_like(un)
ds[1:-1], dh[1:-1] = np.linalg.norm(axle[2:] - axle[:-2], axis=2), un[2:] - un[:-2]
steer_err = (0.0, "")
for i, o in enumerate(cars):
    if R["base"][o]:
        want_ = np.arctan2(R["base"][o] * dh[:, i], np.maximum(ds[:, i], 1e-9))
        for q in (0, 1):
            e = np.where(ds[:, i] > .015, np.degrees(np.abs(steer[:, i, q] - want_)), 0)
            steer_err = max(steer_err, (float(e.max()), f"{o} f{int(e.argmax()) + 1}"))
info["max_steer_error_deg"] = round(steer_err[0], 3)
check("front wheels point where the driven path needs them (angle re-derived from chassis motion, <= 1.5 deg)", steer_err[0] <= 1.5, f"{steer_err[0]:.3f} deg {steer_err[1]}")
info.update(max_hip_gap_m=round(hip_gap[0], 4), max_knee_gap_m=round(knee_gap[0], 4))
check(f"legs never part from the pelvis: max_hip_gap_m <= 0.010, all {W.FRAMES} frames", hip_gap[0] <= .010, f"{hip_gap[0] * 1000:.1f} mm {hip_gap[1]}")
check("knees never part (<= 0.010 m)", knee_gap[0] <= .010, f"{knee_gap[0] * 1000:.1f} mm {knee_gap[1]}")
check("vehicles keep >= 0.06 m from the kerbs", b_kerb[0] >= .06, f"{b_kerb[0]:.3f} m {b_kerb[1]}")
info["min_camera_clearance_m"] = round(tight[0], 3)
check("camera clears all geometry by >= 0.165 m (every frame)", tight[0] >= .165, f"{tight[0]:.3f} m at f{tight[1]} ({tight[2]})")
hop, up_ = 0.0, []                                          # splash beads: nothing may pop in, out or sideways while it is above the water
beads = [o for o in scene.objects if o.name.startswith("SPRAY_splash")]
fr_ = np.arange(1, W.FRAMES + 1)
for o in beads:
    c_ = {fc.array_index: np.array([fc.evaluate(float(f_)) for f_ in fr_]) for fc in fcurves(o.animation_data)}
    hid = c_[2] <= -.095                                    # the tallest bead is drowned
    side = np.hypot(np.diff(c_[0]), np.diff(c_[1]))
    hop = max(hop, float(np.abs(np.diff(c_[2])).max()), float(np.where(hid[1:] & hid[:-1], 0, side).max()) * 100)
    up_.append((~hid).mean())
info.update(splash_scatters=len(beads), splash_max_step_m=round(hop, 4))
check("splash beads rise and fall without a pop: <= 0.06 m a frame, never sideways above the water, no visibility or scale keys", len(beads) >= 4 and hop <= .06 and all(fc.data_path == "location" for o in beads for fc in fcurves(o.animation_data)), f"{len(beads)} scatters, {hop:.3f} m")
from modules.atmos import SPAN, WAKES
sp_ = [o for o in scene.objects if re.match(r"SPRAY_\w+_[FR][LR]$", o.name)]
bad_ = [o.name for o in sp_ if len(o.data.vertices) != W.FRAMES or not any(m.type == "NODES" and m.node_group.name == "GN_WheelSpray" for m in o.modifiers)]
for o in sp_:                                                  # the path each spray is thrown from is that wheel's own, frame by frame
    car = next(k for k, w in WAKES.items() if o.name.split("_")[1] == w[0])
    v_ = np.empty(W.FRAMES * 3, np.float32); o.data.attributes["vel"].data.foreach_get("vector", v_)
    t_ = drive.track(car)
    if np.abs(np.hypot(*v_.reshape(-1, 3)[:, :2].T) - t_["speed"]).max() > .06 * t_["speed"].max() + .9:
        bad_.append(o.name + " path")
bench = bpy.data.scenes.new("spray_bench")                     # the same node group on a wheel rolling steadily at 0.50, 2 and 4 m/s through 20 mm of water
pop, fast, calm = [], [], 0
for v in (.50, 2.0, 4.0):
    me = bpy.data.meshes.new("bench"); me.vertices.add(120)
    me.vertices.foreach_set("co", np.stack([np.arange(120) * v / W.FPS, np.zeros(120), np.zeros(120)], 1).astype(np.float32).ravel())
    me.attributes.new("vel", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.tile((v, 0, 0), (120, 1)).astype(np.float32).ravel())
    me.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", np.full(120, .02, np.float32))
    o = bpy.data.objects.new("bench", me); bench.collection.objects.link(o)
    md = o.modifiers.new("Spray", "NODES"); md.node_group = bpy.data.node_groups["GN_WheelSpray"]
    ids_ = {i.name: i.identifier for i in md.node_group.interface.items_tree if i.in_out == "INPUT"}
    getattr(md.properties.inputs, ids_["Drops"]).value = WAKES["LD7281"][1]      # as many as the hero cab's own wheels throw
    rz = bpy.data.node_groups.new("bench_realize", "GeometryNodeTree")      # production leaves the drops as instances; the bench makes them real to measure them
    rz.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); rz.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    a_, b_, c_ = (rz.nodes.new(q) for q in ("NodeGroupInput", "GeometryNodeRealizeInstances", "NodeGroupOutput"))
    rz.links.new(a_.outputs[0], b_.inputs[0]); rz.links.new(b_.outputs[0], c_.inputs[0])
    o.modifiers.new("Real", "NODES").node_group = rz
    n_ = []
    for f_ in range(40, 40 + 2 * SPAN):
        bench.frame_set(f_)
        e = o.evaluated_get(bench.view_layers[0].depsgraph)
        co = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", co)
        q = co.reshape(-1, 12, 3)                               # one icosphere a drop
        n_.append(len(q))
        if len(q):
            L_ = np.linalg.norm(q[:, :, None] - q[:, None], axis=3).max((1, 2))
            fast.append((np.percentile(L_, 99.9) - .0009) / (W.SHUTTER / W.FPS) / v)      # its length is the way it flies while the shutter is open
            fast.append(float(co[2::3].max()) / (v * v / 19.62 + .03))              # and no drop rises above what that speed can lift it
    calm = max(calm, max(n_)) if v < .7 else calm
    if v > 1:
        pop.append((max(n_) - min(n_)) / np.mean(n_))
        w_ = np.abs(np.fft.rfft(np.array(n_, float))) * 2 / len(n_) / np.mean(n_)
        pop.append(float(w_[1:].max()))                         # and no single rhythm in it either
    bpy.data.objects.remove(o)
bpy.data.scenes.remove(bench)
info.update(spray_wheels=len(sp_), spray_population_swing=round(float(max(pop)), 4), spray_speed_ratio=round(float(max(fast)), 3), atmos_mb=round(os.path.getsize(f"{paths.PUBLISH}/mod_atmos.blend") / 1e6, 2))
check("wheel spray: thrown from each wheel's own path, no pulse (drops in the air within 5 % over two full cycles), never faster than the tyre, none at a crawl", len(sp_) >= 24 and not bad_ and max(pop) < .05 and max(fast) <= 1.05 and calm == 0,
      bad_ or f"{len(sp_)} wheels, swing {max(pop) * 100:.1f} %, speed ratio {max(fast):.2f}, {calm} drops at 0.50 m/s")
check("atmosphere library stays under 15 MB", info["atmos_mb"] < 15, info["atmos_mb"])
from core import fluid
sims_ = []
for n in fluid.SIMS:                                           # every grid of every sequence decodes, is finite, is fog, has the pitch it should have
    try:
        fluid.verify(n)
    except Exception as e:
        sims_.append(f"{n}: {e}")
vol_ = bpy.data.scenes.new("volume_probe")                     # and Blender itself asks for the right file on every frame of the film
seq_, vd_ = [], [v for v in bpy.data.volumes if v.users]
for v in vd_:
    if not (v.is_sequence and v.sequence_mode == "REPEAT" and v.frame_offset == 0 and v.filepath.startswith("//")):
        seq_.append(v.name + " settings")
    vol_.collection.objects.link(bpy.data.objects.new("probe_" + v.name, v))
for f_ in range(1, W.FRAMES + 1):
    vol_.frame_set(f_)
    dg_ = vol_.view_layers[0].depsgraph
    for o in vol_.collection.objects:
        e = o.evaluated_get(dg_).data
        want = 1 + (f_ - e.frame_start) % e.frame_duration
        got = os.path.basename(e.grids.frame_filepath)
        if e.grids.frame != want or got != f"{got.split('_')[0]}_{want:04d}.vdb" or (f_ in (1, 2, 89, 90, 91, 120, 121, 906, 1150, 1800) and (not e.grids.load() or e.grids.error_message)):
            seq_.append(f"{o.name} f{f_}: {got}, wanted {want}")
for o in list(vol_.collection.objects):
    bpy.data.objects.remove(o)
bpy.data.scenes.remove(vol_)
air_ = {o.name: o.data.name for o in scene.objects if o.type == "VOLUME"}
info["volumes"] = len(air_)
check("steam, mist and exhaust play whole simulated sequences: every grid decodes and every one of 1,800 frames asks for the right file", not sims_ and not seq_ and len(air_) >= 8, sims_ or seq_[:4] or f"{len(air_)} plumes from {len(fluid.SIMS)} simulations")
# tyre mist: rasterised from puffs every frame (modules/atmos.py mist_nodes). It belongs to the street, comes with speed, goes when the car stands, never pulses
import openvdb
fogs, odd_fog, swing_ = [o for o in scene.objects if o.name.startswith("MIST_") and o.type == "MESH" and "vel" in o.data.attributes], [], 0.0
bench = bpy.data.scenes.new("fog"); bench.render.fps = W.FPS; bench.frame_end = W.FRAMES
for src in fogs:
    o = src.copy(); bench.collection.objects.link(o)
    v_ = np.empty(W.FRAMES * 3, np.float32); src.data.attributes["vel"].data.foreach_get("vector", v_)
    v_ = np.hypot(*v_.reshape(-1, 3)[:, :2].T)
    def fog(f):
        bench.frame_set(f)
        dg_ = bench.view_layers[0].depsgraph; dg_.update()
        geo_ = o.evaluated_get(dg_).evaluated_geometry()      # held on to: the volume dies with it
        vol = geo_.volume
        if vol is None or not len(vol.grids):
            return 0.0, None
        with tempfile.NamedTemporaryFile(suffix=".vdb") as t_:
            vol.grids.save(filepath=t_.name)
            q = openvdb.read(t_.name, "density")
        if not q.activeVoxelCount():
            return 0.0, None
        lo, hi = q.evalActiveVoxelBoundingBox()
        a_ = np.zeros([hi[i] - lo[i] + 1 for i in range(3)], np.float32); q.copyToArray(a_, ijk=lo)
        w_ = np.argwhere(a_ > .004)
        return float(a_.sum()), (w_.mean(0) + lo) * q.transform.voxelSize()[0] if len(w_) else None
    fast_ = int(np.argmax(np.convolve(v_[60:-60], np.ones(40) / 40, "valid"))) + 82
    m_ = [fog(f) for f in range(fast_, fast_ + 6)]
    if min(q[0] for q in m_) <= 0:
        odd_fog.append(f"{src.name}: no mist at {v_[fast_ - 1]:.1f} m/s")
        continue
    swing_ = max(swing_, max(abs(b[0] - a[0]) / a[0] for a, b in zip(m_, m_[1:])))
    still_ = np.nonzero(np.convolve(v_ < .5, np.ones(46), "full")[:W.FRAMES] == 46)[0]
    if len(still_) and fog(int(still_[0]) + 1)[0] > 0:
        odd_fog.append(f"{src.name}: mist at a stand, f{int(still_[0]) + 1}")
    bpy.data.objects.remove(o)
bpy.data.scenes.remove(bench)
info.update(mist_wheels=len(fogs), mist_frame_to_frame=round(swing_, 3))
check("tyre mist is rasterised in the street behind every hero wheel: there at speed, none after 1.5 s at a stand, never changes by more than 15 % from one frame to the next", len(fogs) == 8 and not odd_fog and swing_ < .15, odd_fog[:4] or f"{len(fogs)} wheels, {swing_:.1%}")
# lace lies on wood, it does not pass through it
from mathutils.bvhtree import BVHTree as Lace_
scene.frame_set(W.INTERIOR[2]); dg = bpy.context.evaluated_depsgraph_get()
cloth_, wood_ = [], []
for o in scene.objects:
    if o.type == "MESH" and o.name.startswith("INT_") and len(o.data.polygons):
        names_ = [m.name if m else "" for m in o.data.materials]
        co = coords(o.data) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        for lace in (True, False):
            fs = [tuple(p.vertices) for p in o.data.polygons if ("lacework" in names_[p.material_index]) == lace] if any("lacework" in q for q in names_) or not lace else []
            if fs:
                (cloth_ if lace else wood_).append((o.name, co, fs))
cut_ = {}
for n, co, fs in cloth_:
    use_ = co[np.unique(np.concatenate([np.array(q) for q in fs]))]; lo, hi = use_.min(0) - .02, use_.max(0) + .02
    t_ = Lace_.FromPolygons(co.tolist(), fs)
    for n2, c2, f2 in wood_:
        if ((c2.max(0) < lo) | (c2.min(0) > hi)).any():
            continue
        near_ = [q for q in f2 if (c2[list(q)].max(0) > lo).all() and (c2[list(q)].min(0) < hi).all()]
        if near_:
            k_ = len({a for a, _ in t_.overlap(Lace_.FromPolygons(c2.tolist(), near_))})
            if k_:
                cut_[f"{n} through {n2}"] = k_
info["lace_cloths"] = len(cloth_)
check("every lace cloth lies on its furniture without passing through it", len(cloth_) >= 4 and not cut_, cut_ or f"{len(cloth_)} objects with lace")
diced = {o.name: o for o in scene.objects if any(m.type == "SUBSURF" and m.use_adaptive_subdivision for m in o.modifiers)}
odd_ = [n for n in diced if n not in DICED] + [n for n, o in diced.items() if o.modifiers[-1].type != "SUBSURF" and n != "ROAD_asphalt"]
for n, o in diced.items():
    me = o.data
    for m in me.materials:
        if m.displacement_method != "BOTH":
            odd_.append(f"{n}: {m.name} is not displaced")
        elif n != "ROAD_asphalt" and not (any(q.bl_idname == "ShaderNodeAttribute" and q.attribute_name == "diced" and q.outputs["Fac"].is_linked for q in m.node_tree.nodes)
                                          and any(q.bl_idname == "ShaderNodeMapRange" and q.clamp and 0 < q.inputs["To Max"].default_value <= .000751 and q.inputs["To Min"].default_value == -q.inputs["To Max"].default_value for q in m.node_tree.nodes)):
            odd_.append(f"{n}: {m.name} has no clamp")
    e_ = np.array([q.vertices[:] for q in me.edges])
    cnt_ = {}
    for p in me.polygons:
        for k in p.edge_keys:
            cnt_[k] = cnt_.get(k, 0) + 1
    open_ = [v for k, c in cnt_.items() if c == 1 for v in k]
    used_v = np.zeros(len(me.vertices), bool); used_v[np.unique(e_)] = True
    rim_ = np.bincount(np.array(open_, int), minlength=len(me.vertices)) if open_ else np.zeros(len(me.vertices), int)
    way_ = {}                                             # each inner edge is walked once in either direction when all faces look the same way
    for p in me.polygons:
        v_ = p.vertices[:]
        for a_, b_ in zip(v_, v_[1:] + v_[:1]):
            way_[a_, b_] = way_.get((a_, b_), 0) + 1
    flaws = dict(loose=int((~used_v).sum()), crowded=sum(c > 2 for c in cnt_.values()), corners=int((rim_ > 2).sum()), turned=sum(c > 1 for c in way_.values()))
    if any(flaws.values()):
        odd_.append(f"{n}: not a clean sheet {flaws}")
    if n != "ROAD_asphalt":
        t = np.empty(len(me.vertices), np.float32); me.attributes["diced"].data.foreach_get("value", t)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        L_ = np.linalg.norm(co[e_[:, 0]] - co[e_[:, 1]], axis=1).max()
        if t[open_].max() > 0 or L_ > .060:
            odd_.append(f"{n}: seam not at rest or cage too coarse ({L_:.3f} m)")
info["micropolygon_objects"] = sorted(diced)
check("micropolygon relief: road, kerb, broken brick, table top and door paint only; clamped, at rest on every seam, cage edges <= 60 mm, every one a manifold sheet with no loose point, no corner contact and one outside", len(diced) == 5 and not odd_, odd_[:4] or sorted(diced))
vis = [o.name for o in obs if o.animation_data and o.animation_data.action for fc in fcurves(o.animation_data) if fc.data_path.startswith("hide")]
info.update(max_leg_swing_deg_per_frame=round(legs[0], 2), max_object_step_m=round(jump[0], 3), max_object_turn_deg=round(snap[0], 2), visibility_keys=len(vis))
check("walker's legs swing within human range (<= 20 deg per frame, 600 deg/s)", legs[0] <= 20, f"{legs[0]:.1f} deg {legs[1]}")
check(f"nothing pops: no visibility keys, steps <= 0.60 m, turns <= 12 deg per frame, {W.FRAMES} frames", not vis and jump[0] <= .60 and snap[0] <= 12, f"{jump[0]:.3f} m {jump[1]}; {snap[0]:.2f} deg {snap[1]}")
info.update(body_top_below_eye_m=round(-worst, 3), forbidden_limb_frames=0 if not limb and not low else W.FRAMES, handle_frames=0 if not grab else W.FRAMES)
check(f"BODY never rises within 0.30 m of the eye (all {W.FRAMES} frames)", worst < -.30, f"closest {-worst:.2f} m under the eye")

# --- rendered output ---------------------------------------------------------------------------------
X, GATE = arg("--exr"), "--gate" in sys.argv
info["mode"] = "gate" if GATE else "fast"
want_relief = {}
if X:                                                         # expected cage rays depend only on master.blend: precompute while the cards render
    from core import patches
    for f in W.SHOTS + W.INTERIOR:
        if arg("--ready") and os.path.exists(arg("--ready") + ".failed"):
            raise RuntimeError("the picture stages failed")
        scene.frame_set(f)
        want_relief[f] = patches.expected(scene)
if arg("--ready"):                                            # the geometry checks ran while the pictures were still rendering
    while not os.path.exists(arg("--ready")):
        if os.path.exists(arg("--ready") + ".failed"):
            raise RuntimeError("the picture stages failed")
        time.sleep(.2)
if X:
    from post.grade import read
    want, bad = (W.RES[1] * RENDER["percentage"] // 100, W.RES[0] * RENDER["percentage"] // 100), []
    base_ = manifest.frame_key(spp=RENDER["samples"], size=list(want), device="GPU")
    for f in W.SHOTS + W.INTERIOR:
        p = f"{X}/f{f:04d}.exr"
        try:
            a = read(p)[0]
            if a.shape[:2] != want:
                bad.append((f, a.shape))
            else:
                k, st_ = dict(base_, frame=f, spp=quality(f)[0]), manifest.frame_stamp(p)
                diff = [q for q in k if st_.get(q) != k[q]] + (["pixels"] if st_.get("sha256") != manifest.sha(p) else [])
                if diff:
                    bad.append((f, "stamp mismatch: " + ",".join(diff)))
        except Exception as e:
            bad.append((f, str(e)))
    check("10 hero EXRs finite, expected (h, w), stamped with this master, Blender build, code and sample count, pixels hashed", not bad, bad or want)
    from render import shoot
    rd = os.path.dirname(os.path.abspath(X))
    ask, rear_ = {}, f"{X}/proof_seafood_rear.exr"            # {EXR: what its key is made of today}
    if hasattr(shoot, "frame_payload"):
        ask = {f"{X}/f{f:04d}.exr": shoot.frame_payload(base_, f) for f in W.SHOTS + W.INTERIOR}
    if os.path.exists(rear_) or os.path.exists(f"{rd}/proof_seafood_rear.jpg"):      # the eleventh picture of a round, held to the same rules as the ten
        with open(f"{paths.ROOT}/render/proof_rear.py") as h:
            asks_ = "\ndef payload(" in h.read()               # up to R21 this file rendered as soon as it was imported
        if asks_:
            from render import proof_rear
            k = ask[rear_] = proof_rear.payload()
        else:
            k = dict({q: base_[q] for q in ("blender", "master", "libraries")}, code=manifest.code(["render/proof_rear.py", "render/assemble.py"]), spp=96, size=[1080, 1920])
        try:
            st_ = manifest.frame_stamp(rear_)
            bad = [q for q in k if st_.get(q) != k[q]] + ["pixels"] * (st_.get("sha256") != manifest.sha(rear_)) + ["size"] * (read(rear_)[0].shape[:2] != (1080, 1920)) + ["samples"] * (k["spp"] != 96)
        except Exception as e:
            bad = [str(e)]
        check("sign-rear proof: its EXR is finite, 1080p, 96 samples, stamped with this master, its libraries, Blender build and code, pixels hashed", not bad, bad or [1080, 1920])
    bad, named_, bare_ = [], 0, []
    for p in sorted(f"{X}/{q}" for q in os.listdir(X) if q.endswith(".exr") and not q.startswith(".")):      # a sidecar can be copied or written again, the number inside the picture cannot
        st_, n = manifest.frame_stamp(p), os.path.basename(p)
        k = st_.get("frame_key_sha256")
        try:
            in_ = verify_exr_header(p, k)["frame_key_sha256"]
            if k is None:
                bare_.append(n)
                if in_:
                    bad.append((n, "carries a key its sidecar says nothing of"))
                continue
            named_ += 1
            if frame_key_sha256 is None:
                bad.append((n, "a key, and no core/pass_schema.py to work it out again"))
            elif p in ask and (k != frame_key_sha256(ask[p]) or k != frame_key_sha256({q: st_.get(q) for q in ask[p]})):
                bad.append((n, "not the key of this master, code and these settings: " + (", ".join(q for q in ask[p] if st_.get(q) != ask[p][q]) or "the number was not made from its own sidecar")))
            if st_.get("exr_sha256", st_.get("sha256")) != st_.get("sha256"):
                bad.append((n, "two hashes for one picture"))
        except Exception as e:
            bad.append((n, str(e)))
    if named_ and bare_:
        bad.append(("no key", bare_))
    info["exr_frame_keys"], info["exr_without_key"] = named_, len(bare_)
    check(f"{EXR_KEY_ATTR}: every part of every EXR carries the key its sidecar names, worked out here once more (pictures from before there were keys carry none, and then none of them does)", not bad, bad[:4] or f"{named_} with a key, {len(bare_)} from before")
    def groups(m):
        """Connected groups (by side or corner) of a mask: [(pixels, x, y of the first corner)], largest first."""
        left, out = set(map(tuple, np.argwhere(m).tolist())), []
        while left:
            todo, g_ = [left.pop()], []
            while todo:
                i, j = todo.pop(); g_.append((i, j))
                for q in [(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]:
                    if q in left:
                        left.remove(q); todo.append(q)
            out.append((len(g_), min(q[1] for q in g_), min(q[0] for q in g_)))
        return sorted(out, reverse=True)
    try:                                                      # single far pixels are rain drops the depth pass looks through; a patch of them is a hole in the set
        z_ = read(f"{X}/f{W.SHOTS[1]:04d}.exr")[1]
        void_ = [q for q in groups(z_.reshape(z_.shape[:2]) > 1e3) if q[0] > 20]
    except Exception as e:
        void_ = [str(e)]
    info["lookdown_void_patches"] = len(void_)
    check(f"f{W.SHOTS[1]:04d} no hole in the ground: no connected patch of more than 20 px looks out of the world (depth > 1 km)", not void_, void_[:4] or 0)
    seen_, gone_ = {}, []
    for f in W.SHOTS + W.INTERIOR:                            # do the diced sheets stand in the finished pictures, pixel by pixel, where a ray from the lens meets them first?
        cov_ = patches.covered(f"{X}/f{f:04d}.exr", want_relief[f])
        gone_ += [f"f{f} {q}" for q in patches.missing(cov_, f)]
        for q, v_ in cov_.items():
            seen_.setdefault(q, {})[f] = v_
    info["relief_in_picture"] = seen_
    check("every micropolygon sheet is really in the rendered stills: right object, right depth, >= 93 % of the points a camera ray meets first; each in at least one", not gone_ and set(seen_) == set(DICED), gone_ or sorted(set(DICED) - set(seen_)) or {q: min(s_ for _, s_ in v_.values()) for q, v_ in seen_.items()})
    exp = manifest.load(f"{paths.ROOT}/post/exposure.json")
    check("exposure curve was metered from this scene (master and libraries) by this metering code", exp.get("scene") == manifest.scene() and exp.get("code") == manifest.metering(), f"on the {exp.get('device', 'unknown device')}")
    info["exposure_metered_on"] = exp.get("device")
    from post.grade import timeline_ev                        # metering and colour timing together, as graded
    ev = np.array([timeline_ev(f) for f in range(1, W.FRAMES + 1)])
    info["max_exposure_step_stops"] = round(float(np.abs(np.diff(ev)).max()), 4)
    from post.grade import print_punch
    pp_ = np.array([print_punch(f) for f in range(1, W.FRAMES + 1)])
    info["max_punch_step"], info["max_punch_jerk"] = round(float(np.abs(np.diff(pp_)).max()), 5), round(float(np.abs(np.diff(pp_, 2)).max()), 5)
    check("print contrast never snaps (<= .035 a frame, <= .0035 a frame of change in that)", info["max_punch_step"] <= .035 and info["max_punch_jerk"] <= .0035, (info["max_punch_step"], info["max_punch_jerk"]))
    check("exposure never moves faster than 0.08 stop per frame", info["max_exposure_step_stops"] < .08, info["max_exposure_step_stops"])
    rec = manifest.load().get("stills/" + os.path.basename(rd), {})
    bad = [n for n, v in rec.get("files", {}).items() if manifest.sha(f"{rd}/{n}") != v]
    check("graded stills recorded in the manifest with current grade code", len(rec.get("files", {})) >= (16 if GATE else 13) and not bad and rec.get("grade") == manifest.code(manifest.GRADE_CODE), bad)
    pr = rec.get("proofs", {})
    bad = [n for n, v in pr.items() if n != "metrics.json" and manifest.sha(f"{rd}/{n}") != v]
    if rec.get("keys"):                                       # one key for each kind of proof (checks/record.py), made again from the files
        from checks.record import evidence, proof_keys
        try:
            *now_, ex_ = evidence(rd)
            now_ = proof_keys({n: h for q in now_ for n, h in q.items()}, ex_)
            bad += [f"key of {q}" for q in sorted({*now_, *rec["keys"]}) if now_.get(q) != rec["keys"].get(q)]
        except ValueError as e:
            bad.append(str(e))
    must = {"photometrics.json", "camera_timeline.json"} | ({"motion.json"} if GATE else set())
    ph_ = manifest.load(f"{rd}/photometrics.json")
    gates_ = ph_.get("gates", {})
    lost_ = sorted(REQUIRED_GATES - set(gates_))
    miss_ = {k: v["value"] for k, v in gates_.items() if not (v["passed"] is True and v["low"] <= v["value"] <= v["high"])}      # measured against its bounds again here: the report's own verdict is not taken on trust
    info["photometric_gates"] = {k: v["value"] for k, v in gates_.items()}
    check("photometric gates, each between its own bounds: " + "; ".join(f"{k} {v['low']:g} to {v['high']:g}" for k, v in gates_.items()), ph_.get("photometric_pass") is True and not lost_ and not miss_, {**miss_, **dict.fromkeys(lost_, "missing")} or f"{len(gates_)} gates, all {len(REQUIRED_GATES)} required ones among them")
    check("photometric, timeline and (gate) motion proofs hashed in the manifest", must <= set(pr) and not bad, bad)
    mo = manifest.load(f"{rd}/motion.json")
    if GATE:
        check(f"full film rendered and inspected frame by frame ({W.FRAMES} frames)", mo.get("pass") is True and mo.get("film", {}).get("frames") == W.FRAMES, mo.get("film"))
        check("motion proof belongs to this scene (master and libraries)", mo.get("scene") == manifest.scene(), str(mo.get("scene"))[:12])
        cl_ = mo.get("clips", {})
        bad = [n for n in ("film_motion.mp4", "doorway_motion.mp4", "lookdown_motion.mp4") if cl_.get(n, {}).get("ok") is not True or not os.path.exists(f"{rd}/{n}") or not cl_[n]["sha256"] == manifest.sha(f"{rd}/{n}") == rec.get("files", {}).get(n)]
        check("film, doorway and look-down clip are the very files the motion proof held against their graded frames, and every frame of the film goes back to its render", not bad and mo.get("lineage", {}).get("ok") is True, bad or mo.get("lineage", {}).get("sha256", "no lineage")[:12])
    done = []                                                # newest round whose own proof file says the whole film passed
    for q in sorted(os.listdir(paths.STILLS)):
        p_ = manifest.load(f"{paths.STILLS}/{q}/motion.json")
        if p_.get("pass") is True and p_.get("film", {}).get("frames") == W.FRAMES:
            done.append((os.path.getmtime(f"{paths.STILLS}/{q}/motion.json"), q.upper()))
    info["last_full_motion_round"] = max(done)[1] if done else None
    info["motion_proof"] = "current" if mo.get("scene") == manifest.scene() else f"skipped in --fast (last full film pass: {info['last_full_motion_round'] or 'none on disk'}, run --gate for a release)"
    mine = os.path.basename(arg("--ready") or "-")            # the handshake of the run that is asking is not a leftover
    left = [p for p in manifest.leftovers(getattr(paths, "CANONICAL_PUBLISH", paths.PUBLISH), paths.STILLS) if not os.path.basename(p).startswith(mine)]
    check("no .tmp, .blend1 or .ready.* leftovers in publish/ or stills/", not left, left[:5])

info.update(master_sha256=manifest.sha(MASTER), audit_code_sha256=manifest.code(["checks/audit.py"]), sweep_code_sha256=manifest.code(["checks/sweep.py"]), render_code_sha256=manifest.code(manifest.RENDER_CODE),
            grade_code_sha256=manifest.code(manifest.GRADE_CODE), blender=manifest.blender())
print("METRICS", json.dumps(info))
if arg("--out"):
    info.update(passed_checks=passed, checks_passed=len(passed), fails=fails)
    tmp = arg("--out") + ".tmp"
    json.dump(info, open(tmp, "w"), indent=1)
    os.replace(tmp, arg("--out"))
print("AUDIT", "FAILED: " + "; ".join(fails) if fails else "CLEAN")
sys.exit(1 if fails else 0)
