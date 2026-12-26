"""Architecture, continuity and no-hands audit on the linked master scene.

  blender -b --factory-startup -P checks/audit.py -- [--out metrics.json]
Exits non-zero on any violation.
"""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from mathutils import Vector
from core import manifest, paths, world as W
from render.assemble import assemble
from render.build import MODULES

fails, info = [], {}


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail != "" else ""), flush=True)
    if not ok:
        fails.append(name)


def trees():
    """Every node tree reachable in the file, nested groups included."""
    for c in (bpy.data.materials, bpy.data.worlds, bpy.data.lights, bpy.data.scenes):
        for d in c:
            t = getattr(d, "node_tree", None)
            if t:
                yield d.name, t
    for g in bpy.data.node_groups:
        yield g.name, g


scene, secs = assemble()
dg = bpy.context.evaluated_depsgraph_get()
obs = list(scene.objects)
meshes = {o.data for o in obs if o.type == "MESH"}
lights = [o for o in obs if o.type == "LIGHT"]
donly = [o for o in lights if not o.visible_glossy]
inst = sum(1 for i in dg.object_instances if i.is_instance)
info.update(assemble_s=round(secs, 2), objects=len(obs), unique_meshes=len(meshes), materials=len(bpy.data.materials), images=len(bpy.data.images),
            lights=len(lights), diffuse_only_lights=len(donly), instances=inst, linked_duplicates=sum(1 for o in obs if o.type == "MESH") - len(meshes),
            unique_polygons=sum(len(m.polygons) for m in meshes))

# --- shader / rig architecture ---------------------------------------------------
ao = [(n, x.name) for n, t in trees() for x in t.nodes if x.bl_idname == "ShaderNodeAmbientOcclusion"]
lp = [(n, x.name) for n, t in trees() for x in t.nodes if x.bl_idname == "ShaderNodeLightPath"]
info["shader_ao"] = len(ao)
check("zero raytraced AO nodes (nested groups included)", not ao, len(ao))
check("zero light-path reflection tricks", not lp, len(lp))
drv = [d.name for c in (bpy.data.objects, bpy.data.materials, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.worlds, bpy.data.scenes, bpy.data.node_groups) for d in c
       if getattr(d, "animation_data", None) and len(d.animation_data.drivers)]
drv += [m.name for m in bpy.data.materials if m.node_tree and m.node_tree.animation_data and len(m.node_tree.animation_data.drivers)]
info["drivers"] = len(drv)
check("zero drivers", not drv, len(drv))
check("lights <= 50", len(lights) <= 50, len(lights))
check("diffuse-only fills <= 6", len(donly) <= 6, len(donly))
gonly = [o.name for o in obs if o.type in ("LIGHT", "MESH") and o.visible_glossy and not o.visible_camera and not o.visible_diffuse]
check("zero glossy-only reflection strips", not gonly, len(gonly))
near = [(a.name, b.name) for i, a in enumerate(lights) for b in lights[i + 1:] if (a.matrix_world.translation - b.matrix_world.translation).length < .15]
check("zero co-located duplicate lights", not near, near)
info["animated_lights"] = sum(1 for o in lights if o.animation_data or o.data.animation_data)
check("lights carry no per-shot animation", info["animated_lights"] == 0)
check("materials <= 400", len(bpy.data.materials) <= 400, len(bpy.data.materials))
check("no missing images", all(os.path.exists(bpy.path.abspath(i.filepath, library=i.library)) or i.packed_file for i in bpy.data.images if i.source == "FILE"))
src = [f"{r}/{f}" for r, _, fs in os.walk(paths.ROOT) for f in fs if f.endswith(".py")]
ops = [f"{os.path.relpath(p, paths.ROOT)}:{m}" for p in src for m in re.findall(r"bpy\.ops\.[a-z_.]+", open(p).read()) if m not in ("bpy.ops.render.render", "bpy.ops.wm.save_as_mainfile") and "checks/" not in p]
check("geometry built without bpy.ops", not ops, ops)
reused = [p for p in src if re.search(r"import\s+(bkit|eye)\b|from\s+work", open(p).read())]
check("no imports from the Neon implementation", not reused, reused)

# --- libraries ----------------------------------------------------------------------
tot = 0
for m in ["lib_materials"] + ["mod_" + x for x in MODULES]:
    p = f"{paths.PUBLISH}/{m}.blend"
    with open(p, "rb") as f:
        z = f.read(4) == b"\x28\xb5\x2f\xfd"
    tot += os.path.getsize(p)
    if not z:
        check(f"{m} Zstd", False)
info["blend_mb"] = round(tot / 1e6, 2)
check("all module libraries Zstd-compressed", not any("Zstd" in x for x in fails), f"{info['blend_mb']} MB")
man = manifest.load()
stale = [m for m in ["materials"] + MODULES if m not in man or man[m]["sources"] != manifest.sources(m) or man[m]["sha256"] != manifest.sha(f"{paths.PUBLISH}/{man[m]['file']}")]
check("manifest matches sources and binaries", not stale, stale)

# --- seafood sign continuity -----------------------------------------------------------
face = [o for o in obs if o.type == "MESH" and any(s and s.name == "sg_seafood" for s in o.data.materials)]
check("JENEY LOBSTER SEAFOOD exists exactly once", len(face) == 1, [o.name for o in face])
s = face[0]
mw = s.matrix_world
up, nrm = (mw.to_3x3() @ Vector((0, 1, 0))).normalized(), (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
check("sign strictly plumb", abs(up.z - 1) < 1e-6 and abs(nrm.z) < 1e-6, f"up.z={up.z:.7f} n.z={nrm.z:.7f}")
check("sign on the far side of the road", mw.translation.y > W.KERB_F, round(mw.translation.y, 2))
em = {i for i, m in enumerate(s.data.materials) if m.name.startswith(("sg_", "neon_"))}
back = [p for p in s.data.polygons if p.material_index in em and p.center.z < -.02]
check("rear casing: zero emissive faces", not back, len(back))
sp = json.load(open(f"{paths.TEX}/signs.json"))["seafood"]


def ndc(f, p):
    x, y, d = W.project(f, p, 1.0, 9 / 16)
    return x, y / (9 / 16), d


for f in (385, 860, 1060):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.matrix_world
    fx, asp = W.FPX, 9 / 16
    ci = cam.inverted()
    def px(p):
        q = ci @ p
        return .5 + q.x / -q.z * fx, .5 - q.y / -q.z * fx / asp
    cs = [px(mw @ Vector((a * sp["w"] / 2, b * sp["h"] / 2, 0))) for a in (-1, 1) for b in (-1, 1)]
    box = (min(c[0] for c in cs), max(c[0] for c in cs), min(c[1] for c in cs), max(c[1] for c in cs))
    hit = tot_ = 0
    for i in range(25):                                      # visibility rays onto the English line
        for j in (-.64, -.56, -.48):
            tgt = mw @ Vector((-1.75 + 3.5 * i / 24, j, .006))
            o = cam.translation.copy(); d = (tgt - o); L = d.length; d.normalize()
            while True:
                ok, loc, _, _, ob, _ = scene.ray_cast(dg, o, d, distance=(tgt - o).length + .05)
                if ok and ob.name.startswith(("RAIN", "MIST", "STEAM", "SPLASH", "EXHAUST")):
                    o = loc + d * .003; continue
                break
            tot_ += 1
            hit += bool(ok and ob.name == s.name)
    check(f"f{f:04d} sign fully in frame, English line unobstructed", box[0] > 0 and box[1] < 1 and box[2] > 0 and box[3] < 1 and hit >= tot_ * .97,
          f"x {box[0]:.3f}-{box[1]:.3f} y {box[2]:.3f}-{box[3]:.3f} visible {hit}/{tot_}")
gd = [o for o in obs if o.name.startswith("SIGN_gdragon")]
check("GOLDEN DRAGON distinct, single, far side", len(gd) == 1 and gd[0].matrix_world.translation.y > W.KERB_F)

# --- STRICT NO-HANDS ---------------------------------------------------------------------
BAD = re.compile(r"hand(?!rail)|finger|thumb|palm|wrist|forearm|elbow|sleeve|glove|(?<![a-z])arm(?![a-z])", re.I)
names = [o.name for o in obs] + [m.name for m in meshes]
limb = [n for n in names if BAD.search(n)]
check("zero forbidden limb objects scene-wide", not limb, limb)
body = [o for o in obs if o.name.startswith("BODY")]
allowed = re.compile(r"^BODY_(boot|shin|thigh|trouser)_[LR]$")
check("BODY = boots + cargo trousers only", all(allowed.match(o.name) for o in body), len(body))
bm = {m.name for o in body if o.type == "MESH" for m in o.data.materials}
check("BODY uses no skin material", "skin" not in bm, sorted(bm))
# geometric proof for everyone else: exposed skin exists only on heads/necks
low = []
for o in obs:
    if o.type == "MESH" and any(m and m.name == "skin" for m in o.data.materials):
        k = [i for i, m in enumerate(o.data.materials) if m and m.name == "skin"]
        z = min((v for p in o.data.polygons if p.material_index in k for v in (o.data.vertices[i].co.z for i in p.vertices)), default=9)
        if z < 1.35:
            low.append((o.name, round(z, 2)))
check("no exposed skin below the neck on any figure", not low, low[:4])
grab = [o.name for o in obs if re.search(r"handle|knob|lever", o.name, re.I)]
door = [o for o in obs if o.name.startswith("DOOR_") and o.type == "MESH"]
check("doors carry no handle/knob/lever geometry", not grab, grab)
worst, clear = -9, 9
for f in range(1, W.FRAMES + 1):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cz = scene.camera.matrix_world.translation.z
    for o in body:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            v = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", v)
            mwz = np.array(e.matrix_world)[2]
            top = float((v.reshape(-1, 3) @ mwz[:3] + mwz[3]).max())
            worst = max(worst, top - cz)
# --- camera never passes through the set -----------------------------------------------
dirs = [Vector((a, b, c)).normalized() for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]
tight = (9, 0, "")
for f in range(1, W.FRAMES + 1, 3):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    o = scene.camera.matrix_world.translation
    for d in dirs:
        ok, loc, _, _, ob, _ = scene.ray_cast(dg, o, d, distance=.5)
        if ok and not ob.name.startswith(("RAIN", "MIST", "STEAM", "SPLASH", "EXHAUST", "BODY")) and (loc - o).length < tight[0]:
            tight = ((loc - o).length, f, ob.name)
info["min_camera_clearance_m"] = round(tight[0], 3)
check("camera clears all set geometry by >= 0.10 m", tight[0] >= .10, f"{tight[0]:.3f} m at f{tight[1]} ({tight[2]})")
info["body_top_below_eye_m"] = round(-worst, 3)
info["forbidden_limb_frames"] = 0 if not limb else W.FRAMES
info["handle_frames"] = 0 if not grab else W.FRAMES
check("BODY never rises within 0.30 m of the eye (all 1,800 frames)", worst < -.30, f"closest {-worst:.2f} m under the eye")
print("METRICS", json.dumps(info))
if "--out" in sys.argv:
    info["fails"] = fails
    json.dump(info, open(sys.argv[sys.argv.index("--out") + 1], "w"), indent=1)
print("AUDIT", "FAILED: " + "; ".join(fails) if fails else "CLEAN")
sys.exit(1 if fails else 0)
