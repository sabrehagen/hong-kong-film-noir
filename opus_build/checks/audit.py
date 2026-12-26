"""Architecture, continuity, collision, no-hands and output audit.

  blender -b --factory-startup -P checks/audit.py -- [--out metrics.json] [--exr DIR] [--ready FILE] [--gate]

Opens publish/master.blend (the file that gets rendered) and exits non-zero on
any violation.
"""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix, Vector
from core import drive, gait, manifest, paths, world as W
from core.geo import fcurves
from core.signs_data import SIGNS
from render.assemble import MASTER, RENDER, open_master
from render.build import MODULES

arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
fails, passed, info = [], [], {}


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail != "" else ""), flush=True)
    (passed if ok else fails).append(name)


def trees():
    """Every node tree reachable in the file, nested groups included."""
    for c in (bpy.data.materials, bpy.data.worlds, bpy.data.lights, bpy.data.scenes):
        for d in c:
            t = getattr(d, "node_tree", None)
            if t:
                yield d.name, t
    for g in bpy.data.node_groups:
        yield g.name, g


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
        if not ok or max(abs(fc[0].evaluate(f) - want[f - 1]) for f in range(1, W.FRAMES + 1, 7)) > .02:
            off_.append(f"{par}{tag}")
info["brake_lights"] = sum(o.name.startswith("BRAKE_") for o in lights)
check("brake lamps are driven by vehicle deceleration alone", not off_ and info["brake_lights"] == 2 * len(rig.TAILS), off_ or f"{info['brake_lights']} lamps")
check("materials <= 400", len(bpy.data.materials) <= 400, len(bpy.data.materials))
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
        k = np.round(np.c_[c.reshape(-1, 3) * 1e4, np.sqrt(np.abs(mom)) * 1e4 * np.sign(mom)]).astype(np.int64)[a > 1e-5]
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
back = [p for p in s.data.polygons if p.material_index in em and p.center.z < -.02]
check("rear casing: zero emissive faces", not back, len(back))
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
tube = -sp["h"] / 2 + bd["inset"] + (bd["n"] - 1) * .042 + TUBE_R      # crown of the innermost green tube
info["english_to_tube_gap_mm"] = round(float(low_text - tube) * mw.to_scale().x * 1000, 1)
check("JENEY LOBSTER SEAFOOD clears the lower green tube", info["english_to_tube_gap_mm"] > 25, f"{info['english_to_tube_gap_mm']} mm")
gd = [o for o in obs if o.name.startswith("SIGN_gdragon")]
check("GOLDEN DRAGON distinct, single, far side", len(gd) == 1 and gd[0].matrix_world.translation.y > W.KERB_F)

# --- registrations --------------------------------------------------------------------------
reg = {}
for o in obs:
    if o.type == "MESH":
        for m in o.data.materials:
            if m and m.name.startswith("sg_plate_"):
                reg.setdefault(m.name[9:-2], set()).add(o.parent.name if o.parent else o.name)
dup = {k: sorted(v) for k, v in reg.items() if len(v) > 1}
texts = [tuple(r["t"] for r in SIGNS[f"plate_{k}_r"]["rows"]) for k in reg]
info["plates"] = len(reg)
check("every vehicle and scooter carries its own registration", not dup and len(set(texts)) == len(reg) == 13, dup or f"{len(reg)} unique")

# --- STRICT NO-HANDS (static part) ----------------------------------------------------------
BAD = re.compile(r"hand(?!rail)|finger|thumb|palm|wrist|forearm|elbow|sleeve|glove|(?<![a-z])arm(?![a-z])", re.I)
limb = [n for n in [o.name for o in obs] + [m.name for m in meshes] if BAD.search(n)]
check("zero forbidden limb objects scene-wide", not limb, limb)
body = [o for o in obs if o.name.startswith("BODY")]
check("BODY = boots + cargo trousers only", all(re.match(r"^BODY_(boot|shin|thigh|trouser)_[LR]$", o.name) for o in body), len(body))
bm = {m.name for o in body if o.type == "MESH" for m in o.data.materials}
check("BODY uses no skin material", not bm & {"skin", "face"}, sorted(bm))
low = []
for m in meshes:                                             # exposed skin exists only on heads and necks
    k = [i for i, x in enumerate(m.materials) if x and x.name in ("skin", "face")]
    if k:
        z = min((m.vertices[i].co.z for p in m.polygons if p.material_index in k for i in p.vertices), default=9)
        if z < (1.06 if m.name == "taxi_crown_body" else 1.35):      # the driver is seated: his collar sits lower
            low.append((m.name, round(z, 2)))
check("no exposed skin below the neck on any figure", not low, low[:4])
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
from checks.sweep import coords_ as coords, merge
t0_, SLICES = time.time(), int(os.environ.get("AUDIT_WORKERS", 12))
cuts = [round(1 + W.FRAMES * i / SLICES) for i in range(SLICES + 1)]
with tempfile.TemporaryDirectory() as td:
    jobs = []
    for i in range(SLICES):
        log = open(f"{td}/{i}.log", "w+")
        jobs.append((log, f"{td}/{i}.pickle", subprocess.Popen([bpy.app.binary_path, "-t", "8", "-b", "--factory-startup", "--python-exit-code", "1", "-P", f"{paths.ROOT}/checks/sweep.py", "--",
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
for k, lim in RULE.items():
    v, tag = best[k]
    info["min_gap_" + LABEL[k].replace("-", "_").replace(" ", "_") + "_m"] = round(v, 3)
    check(f"0 {LABEL[k]} overlaps, gap >= {lim:.3f} m, {W.FRAMES} frames", v > 0 and v >= lim, f"{v:.3f} m {tag}")
info.update(min_gap_ped_solid_m=round(b_solid[0], 3), min_gap_umbrella_wall_m=round(b_can[0], 3), min_kerb_margin_m=round(b_kerb[0], 3))
check(f"0 pedestrian-wall/stall/rail overlaps, gap >= 0.025 m, {W.FRAMES} frames", b_solid[0] >= .025, f"{b_solid[0]:.3f} m {b_solid[1]}")
check(f"0 umbrella-wall overlaps, {W.FRAMES} frames", b_can[0] > 0, f"{b_can[0]:.3f} m {b_can[1]}")
info.update(umbrella_awning_hits=len(hit_), umbrella_awning_tests=R["sway"])
check("0 umbrella-awning/tarp/sign intersections (triangle test)", not hit_, sorted(hit_))
info.update(leg_set_piece_tests=R["near_set"], pov_leg_furniture_hits=len(leg_hit), door_furniture_hits=len(door_hit), pov_leg_door_hits=len(door_leg))
check(f"0 POV leg/boot intersections with stone steps, furniture, stalls, rails and walls, {W.FRAMES} frames", not leg_hit, sorted(leg_hit.items()))
check("0 door leaf intersections with furniture and walls through both swings", not door_hit, sorted(door_hit.items()))
info.update(set_piece_moves=R["fly_moved"], set_piece_moves_seen=len(R["fly_seen"]), door_strip_frames=R["strip_frames"], door_strip_rays_seen=sum(R["strip_seen"].values()))
check("every flown set piece (hall partition, porch front and leaf, steps, fish boxes, crates, guardrail, street neon) moves only while out of the camera's view (65 x 37 rays, every frame of every move)", R["fly_moved"] >= 150 and any(n.startswith("CRATE_") for n in R["flown_names"]) and not R["fly_seen"], sorted(R["fly_seen"].items())[:6] or f"{R['fly_moved']} object-frames of travel by {len(R['flown_names'])} pieces")
check(f"open strip beside the shut door never on camera while the partition is up (f{W.DOOR['close_end']}-{W.FLY[1][1]}, 336 rays a frame)", R["strip_frames"] == W.FLY[1][1] - W.DOOR["close_end"] + 1 and not R["strip_seen"], sorted(R["strip_seen"].items())[:6] or f"0 direct rays in {R['strip_frames']} frames")
# nothing fixed may stand proud of the false front that Shot 06 sees
scene.frame_set(W.SHOTS[5])
dg = bpy.context.evaluated_depsgraph_get()
ff = bpy.data.objects["HALL_porch_front"]
X_, xs_ = np.array(ff.matrix_world), W.PORCH_X[1] + .17
proud, n_ff = {}, 0
for p in ff.data.polygons:
    n = Vector(X_[:3, :3] @ np.array(p.normal))
    if n.x * W.V[0] + n.y * W.V[1] < .99 or p.area < .02:       # large faces looking at the street
        continue
    c4 = [np.array(ff.data.vertices[i].co) for i in p.vertices]
    if len(c4) != 4 or c4[0][1] > -.040:
        continue
    na, nb = max(2, int(np.linalg.norm(c4[1] - c4[0]) / .02)), max(2, int(np.linalg.norm(c4[3] - c4[0]) / .02))
    for i in range(na):
        for j in range(nb):
            a, b = (i + .5) / na, (j + .5) / nb
            q = (c4[0] * (1 - a) + c4[1] * a) * (1 - b) + (c4[3] * (1 - a) + c4[2] * a) * b
            w = Vector(X_[:3, :3] @ q + X_[:3, 3])
            ok, _, _, _, ob, _ = scene.ray_cast(dg, w + n * .10, -n, distance=.0985)
            n_ff += 1
            if ok and not ob.name.startswith(("HALL_", "RAIN", "MIST", "STEAM", "SPRAY", "HOME_handrails", "HOME_pipes", "HOME_stains")) and not (ob.name == "HOME_steps" and q[0] < xs_ and q[2] < W.HALL_Z + .01):
                proud[ob.name] = proud.get(ob.name, 0) + 1
info["false_front_protrusions"] = sum(proud.values())
check("nothing pokes through the false front of Shot 06 (2 cm grid of probes over its whole face)", n_ff > 2000 and not proud, proud or f"{n_ff} probes")
check("0 door leaf or partition intersections with the POV legs", not door_leg, sorted(door_leg.items()))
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
sp_ = [o for o in scene.objects if re.match(r"SPRAY_\w+_[FR][LR]_\d$", o.name)]
from modules.atmos import PHASES, WAKES
grp, bad_ = {}, []
for o in sp_:
    grp.setdefault(o.name[:-2], []).append(o)
for g_, os_ in grp.items():                                    # one phase of a wheel's spray is up at a time, it follows the wheel's own speed, and a standing car throws nothing
    c_ = np.array([[fc.evaluate(float(f_)) for f_ in range(1, W.FRAMES + 1, 5)] for o in sorted(os_, key=lambda o: o.name) for fc in fcurves(o.animation_data) if fc.array_index == 0])
    v_ = drive.track(next(k for k, w in WAKES.items() if g_.split("_")[1] == w[0]))["speed"][::5]
    up2 = (c_ > .002).sum(0)
    if len(os_) != PHASES or up2.max() > 1 or (up2[v_ < .03] > 0).any() or (up2[v_ > .1] == 0).any() or np.corrcoef(c_.max(0), v_)[0, 1] < .75:
        bad_.append(g_)
info.update(spray_wheels=len(grp), spray_drops=sum(len(o.data.vertices) // 5 for o in sp_))
check("wheel spray flies (one phase a frame) and rises and dies with each vehicle's own speed", len(grp) >= 24 and not bad_, bad_ or f"{len(grp)} wheels")
vis = [o.name for o in obs if o.animation_data and o.animation_data.action for fc in fcurves(o.animation_data) if fc.data_path.startswith("hide")]
info.update(max_leg_swing_deg_per_frame=round(legs[0], 2), max_object_step_m=round(jump[0], 3), max_object_turn_deg=round(snap[0], 2), visibility_keys=len(vis))
check("walker's legs swing within human range (<= 20 deg per frame, 600 deg/s)", legs[0] <= 20, f"{legs[0]:.1f} deg {legs[1]}")
check(f"nothing pops: no visibility keys, steps <= 0.60 m, turns <= 12 deg per frame, {W.FRAMES} frames", not vis and jump[0] <= .60 and snap[0] <= 12, f"{jump[0]:.3f} m {jump[1]}; {snap[0]:.2f} deg {snap[1]}")
info.update(body_top_below_eye_m=round(-worst, 3), forbidden_limb_frames=0 if not limb and not low else W.FRAMES, handle_frames=0 if not grab else W.FRAMES)
check(f"BODY never rises within 0.30 m of the eye (all {W.FRAMES} frames)", worst < -.30, f"closest {-worst:.2f} m under the eye")

# --- rendered output ---------------------------------------------------------------------------------
X, GATE = arg("--exr"), "--gate" in sys.argv
info["mode"] = "gate" if GATE else "fast"
if arg("--ready"):                                            # the geometry checks ran while the pictures were still rendering
    while not os.path.exists(arg("--ready")):
        if os.path.exists(arg("--ready") + ".failed"):
            raise RuntimeError("the picture stages failed")
        time.sleep(.2)
if X:
    from post.grade import read
    want, bad = (W.RES[1] * RENDER["percentage"] // 100, W.RES[0] * RENDER["percentage"] // 100), []
    for f in W.SHOTS + W.INTERIOR:
        p = f"{X}/f{f:04d}.exr"
        try:
            a = read(p)[0]
            if a.shape[:2] != want:
                bad.append((f, a.shape))
            else:
                k, st_ = manifest.frame_key(spp=RENDER["samples"], size=list(want)), manifest.frame_stamp(p)
                diff = [q for q in k if st_.get(q) != k[q]] + (["pixels"] if st_.get("sha256") != manifest.sha(p) else [])
                if diff:
                    bad.append((f, "stamp mismatch: " + ",".join(diff)))
        except Exception as e:
            bad.append((f, str(e)))
    check("10 hero EXRs finite, expected (h, w), stamped with this master, Blender build, code and sample count, pixels hashed", not bad, bad or want)
    exp = manifest.load(f"{paths.ROOT}/post/exposure.json")
    check("exposure curve was metered from this master by this metering code", exp.get("master") == manifest.sha(MASTER) and exp.get("code") == manifest.metering())
    from post.grade import timeline_ev                        # metering and colour timing together, as graded
    ev = np.array([timeline_ev(f) for f in range(1, W.FRAMES + 1)])
    info["max_exposure_step_stops"] = round(float(np.abs(np.diff(ev)).max()), 4)
    check("exposure never moves faster than 0.08 stop per frame", info["max_exposure_step_stops"] < .08, info["max_exposure_step_stops"])
    rd = os.path.dirname(os.path.abspath(X))
    rec = manifest.load().get("stills/" + os.path.basename(rd), {})
    bad = [n for n, v in rec.get("files", {}).items() if manifest.sha(f"{rd}/{n}") != v]
    check("graded stills recorded in the manifest with current grade code", len(rec.get("files", {})) >= (16 if GATE else 13) and not bad and rec.get("grade") == manifest.code(manifest.GRADE_CODE), bad)
    pr = rec.get("proofs", {})
    bad = [n for n, v in pr.items() if n != "metrics.json" and manifest.sha(f"{rd}/{n}") != v]
    must = {"photometrics.json", "camera_timeline.json", "bounce.json"} | ({"motion.json"} if GATE else set())
    check("photometric, timeline and (gate) motion proofs hashed in the manifest", must <= set(pr) and not bad, bad)
    mo = manifest.load(f"{rd}/motion.json")
    if GATE:
        check(f"full film rendered and inspected frame by frame ({W.FRAMES} frames)", mo.get("pass") is True and mo.get("film", {}).get("frames") == W.FRAMES, mo.get("film"))
        check("motion proof belongs to this master (master_sha256)", mo.get("master_sha256") == manifest.sha(MASTER), str(mo.get("master_sha256"))[:12])
    done = []                                                # newest round whose own proof file says the whole film passed
    for q in sorted(os.listdir(paths.STILLS)):
        p_ = manifest.load(f"{paths.STILLS}/{q}/motion.json")
        if p_.get("pass") is True and p_.get("film", {}).get("frames") == W.FRAMES:
            done.append((os.path.getmtime(f"{paths.STILLS}/{q}/motion.json"), q.upper()))
    info["last_full_motion_round"] = max(done)[1] if done else None
    info["motion_proof"] = "current" if mo.get("master_sha256") == manifest.sha(MASTER) else f"skipped in --fast (last full film pass: {info['last_full_motion_round'] or 'none on disk'}, run --gate for a release)"
    bo = manifest.load(f"{rd}/bounce.json")
    info["bounce_continuity_stops"] = {k: (v["mean_stops"], v["worst_tile_stops"]) for k, v in bo.get("moves", {}).items()}
    check("light and bounce do not jump when a set piece changes over (both ends of every move rendered with and without it: mean <= 0.05 stop, any 1/40 of the frame < 0.12 stop)", bo.get("master_sha256") == manifest.sha(MASTER) and len(bo.get("moves", {})) == 2 + 2 + 1
          and all(len(v["ends"]) == 2 and abs(v["mean_stops"]) <= .05 and v["worst_tile_stops"] < .12 for v in bo["moves"].values()), info["bounce_continuity_stops"])
    mine = os.path.basename(arg("--ready") or "-")            # the handshake of the run that is asking is not a leftover
    left = [p for p in manifest.leftovers(paths.PUBLISH, paths.STILLS) if not os.path.basename(p).startswith(mine)]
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
