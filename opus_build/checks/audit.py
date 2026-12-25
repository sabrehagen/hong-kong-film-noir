"""Architecture, continuity, collision, no-hands and output audit.

  blender -b --factory-startup -P checks/audit.py -- [--out metrics.json] [--exr DIR]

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
check("lights <= 50", len(lights) <= 50, len(lights))
check("diffuse-only fills <= 6", len(donly) <= 6, len(donly))
gonly = [o.name for o in obs if o.type in ("LIGHT", "MESH") and o.visible_glossy and not o.visible_camera and not o.visible_diffuse]
check("zero glossy-only reflection strips", not gonly, len(gonly))
near = [(a.name, b.name) for i, a in enumerate(lights) for b in lights[i + 1:] if (a.matrix_world.translation - b.matrix_world.translation).length < .15]
check("zero co-located duplicate lights", not near, near)
info["animated_lights"] = sum(1 for o in lights if o.animation_data or o.data.animation_data)
check("lights carry no per-shot animation", info["animated_lights"] == 0)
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
for f in (W.SHOTS[0], W.SHOTS[2], W.SHOTS[3]):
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
    check(f"f{f:04d} sign fully in frame, English line unobstructed", box[0] > 0 and box[1] < 1 and box[2] > 0 and box[3] < 1 and hit == tot,
          f"x {box[0]:.3f}-{box[1]:.3f} y {box[2]:.3f}-{box[3]:.3f} visible {hit}/{tot}")
from post.grade import read_image
art = read_image(f"{paths.TEX}/sign_seafood.png")[..., :3] @ np.array((.2126, .7152, .0722))
rows_ = np.where((art > .40).sum(1) > 6)[0]                  # cream English lettering
low_text = sp["h"] / 2 - (rows_.max() + 1) / art.shape[0] * sp["h"]
bd = sp["border"]
tube = -sp["h"] / 2 + bd["inset"] + (bd["n"] - 1) * .042 + .0088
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

# --- Whole-film sweep: body, camera clearance, collisions ---------------------------------------
# Footprints are the real meshes: support functions of every vertex, not circles or boxes.
K = 72
PHI = np.arange(K) * 2 * math.pi / K
DIR = np.stack([np.cos(PHI), np.sin(PHI)], 1)
OPP = (np.arange(K) + K // 2) % K


def coords(me):
    """All vertices, unioned over shape keys so a walker's whole stride counts."""
    blocks = me.shape_keys.key_blocks if me.shape_keys else [me]
    out = []
    for b in blocks:
        d = b.data if me.shape_keys else b.vertices
        a = np.empty(len(d) * 3, np.float32)
        d.foreach_get("co", a)
        out.append(a.reshape(-1, 3))
    return np.concatenate(out)


_sup = {}


def support(me, m, lo=-9.0, hi=9.0):
    """Local support function of the slab lo<z<hi of a mesh after transform m."""
    k = (me.name, tuple(round(v, 4) for r in m for v in r), lo, hi)
    if k not in _sup:
        X = np.array(m)
        a = coords(me) @ X[:3, :3].T + X[:3, 3]
        a = a[(a[:, 2] > lo) & (a[:, 2] < hi)]
        _sup[k] = (a[:, :2] @ DIR.T).max(0), float(a[:, 2].max())
    return _sup[k]


def turned(h, ang):
    """Support function after rotating the shape by `ang` about Z."""
    q = (np.arange(K) - ang / (2 * math.pi) * K) % K
    i = np.floor(q).astype(int) % K
    f = q - np.floor(q)
    return h[i] * (1 - f) + h[(i + 1) % K] * f


items = []                                                   # (kind, owner, object, local support, top z)
for o in obs:
    if re.match(r"PED_\d+$", o.name):
        for c in o.children:
            m = c.matrix_basis
            if "umbrella" in c.name:
                items.append(("canopy", o.name, o, *support(c.data, m, 1.45)))
            else:
                items.append(("body", o.name, o, *support(c.data, m, -1, 1.44)))
                items.append(("head", o.name, o, *support(c.data, m, 1.52)))
    elif o.name.startswith("VENDOR"):
        items.append(("body", o.name, o, *support(o.data, Matrix(), -1, 1.44)))
        items.append(("head", o.name, o, *support(o.data, Matrix(), 1.52)))
    elif re.match(r"TAXI_[A-Z0-9]+$", o.name):
        b = next(c for c in o.children if c.name.endswith("_body"))
        items.append(("vehicle", o.name, o, *support(b.data, b.matrix_basis)))
    elif re.match(r"MINIBUS$|DECKER$", o.name):
        items.append(("vehicle", o.name, o, *support(o.data, Matrix())))
    elif re.match(r"SCOOTER_\d+$", o.name):
        items.append(("parked", o.name, o, *support(o.data, Matrix())))
N = len(items)
kind = np.array([i[0] for i in items]); own = np.array([i[1] for i in items]); top = np.array([i[4] for i in items])
loc_h = np.stack([i[3] for i in items])
SOL = [(n, np.array([(a, b), (c, b), (c, d), (a, d)], float)) for n, (a, b, c, d) in W.SOLIDS.items()]
SH = np.stack([(q @ DIR.T).max(0) for _, q in SOL])
TALL = np.array([n.endswith(("wall", "wall_l", "wall_r")) for n, _ in SOL])
RULE = {("vehicle", "vehicle"): .15, ("vehicle", "parked"): .15, ("body", "vehicle"): .08, ("body", "parked"): .08, ("body", "body"): .0,
        ("canopy", "canopy"): .025, ("canopy", "head"): .0, ("canopy", "vehicle"): .0}
LABEL = {("vehicle", "vehicle"): "vehicle-vehicle", ("vehicle", "parked"): "vehicle-parked scooter", ("body", "vehicle"): "pedestrian-vehicle", ("body", "parked"): "pedestrian-parked scooter",
         ("body", "body"): "pedestrian-pedestrian", ("canopy", "canopy"): "umbrella-umbrella", ("canopy", "head"): "umbrella-other head", ("canopy", "vehicle"): "umbrella-vehicle"}
best = {k: (9.0, "") for k in RULE}
b_solid, b_can, b_kerb = (9.0, ""), (9.0, ""), (9.0, "")
pairs = {}
for a, b in RULE:
    P, Q = np.meshgrid(np.where(kind == a)[0], np.where(kind == b)[0], indexing="ij")
    ok = (own[P] != own[Q]) & ((a != b) | (P < Q))
    pairs[a, b] = P[ok], Q[ok]
ppl, can, veh = np.where(kind == "body")[0], np.where(kind == "canopy")[0], np.where(kind == "vehicle")[0]
tight, worst = (9, 0, ""), -9
dirs = [Vector((a, b, c)).normalized() for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]
H, last = np.empty((N, K)), np.full(N, 1e9)
movers = [o for o in obs if o.animation_data and o.animation_data.action and not o.name.startswith("RAIN")]      # rain wraps by design, tile onto tile
spin = np.array(["wheel" in o.name for o in movers])
limb_ = np.array([o.name.startswith("BODY_") for o in movers])           # legs swing fast by nature: own limit
legs = (0.0, "")
was, jump, snap = None, (0.0, ""), (0.0, "")
boots = [o for o in body if "boot" in o.name]
boot_pos = {o.name: [] for o in boots}
cars = [o for o in obs if re.match(r"TAXI_[A-Z0-9]+$|MINIBUS$|DECKER$", o.name)]
axle, yaw = np.empty((W.FRAMES, len(cars), 2)), np.empty((W.FRAMES, len(cars)))
steer_err = (0.0, "")
wheels = {o.name: [next((c for c in o.children if c.name.endswith(w)), None) for w in ("wheelFR", "wheelFL", "wheelRR")] for o in cars}
steer = np.zeros((W.FRAMES, len(cars), 2))
bones = {n: bpy.data.objects[f"BODY_{n}"] for n in ("shin_L", "thigh_L", "boot_L", "shin_R", "thigh_R", "boot_R")}
hip_gap, knee_gap, plan_hip, plan_yaw = (0.0, ""), (0.0, ""), gait.get()["hip"], gait.get()["pelvis"][:, 2]
low_ = lambda cur, v, tag: (float(v), tag) if v < cur[0] else cur
umb = [(o, next(c for c in o.children if "umbrella" in c.name)) for o in obs if re.match(r"PED_\d+$", o.name) and any("umbrella" in c.name for c in o.children)]
for f in range(1, W.FRAMES + 1):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.matrix_world.translation
    for o in body:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            v = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", v)
            z = np.array(e.matrix_world)[2]
            worst = max(worst, float((v.reshape(-1, 3) @ z[:3] + z[3]).max()) - cam.z)
    for d in dirs:                                           # every frame, no stride
        ok, loc, _, _, ob, _ = scene.ray_cast(dg, cam, d, distance=.5)
        if ok and not ob.name.startswith(AIR + ("BODY",)) and (loc - cam).length < tight[0]:
            tight = ((loc - cam).length, f, ob.name)
    if W.LOOKDOWN[0] <= f <= W.LOOKDOWN[1]:
        for o in boots:
            boot_pos[o.name].append(np.array(o.matrix_world)[:3])
    for i, o in enumerate(cars):
        m = np.array(o.matrix_world)
        axle[f - 1, i] = m[:2, 3] + m[:2, 0] * (drive.CAR_REAR if o.name.startswith("TAXI") else 0)
        yaw[f - 1, i] = math.atan2(m[1, 0], m[0, 0])
        for q, w in enumerate(wheels[o.name][:2]):            # where each front axle really points, read off the evaluated wheel
            if w:
                a = np.array(w.matrix_world)[:2, 1]
                steer[f - 1, i, q] = (math.atan2(a[1], a[0]) - math.pi / 2 - yaw[f - 1, i] + math.pi / 2) % math.pi - math.pi / 2
    for sd, nm in ((-1, "L"), (1, "R")):                      # leg joints from the posed bones, against the pelvis they hang from
        th, sh = np.array(bones["thigh_" + nm].matrix_world), np.array(bones["shin_" + nm].matrix_world)
        hx = plan_hip[f - 1] + np.array((math.sin(plan_yaw[f - 1]), -math.cos(plan_yaw[f - 1]), 0)) * gait.HIP_HW * sd
        hip_gap = max(hip_gap, (float(np.linalg.norm(th @ (0, .068, .46, 1) - (*hx, 1))), f"{nm} f{f}"))
        knee_gap = max(knee_gap, (float(np.linalg.norm(th @ (0, .068, 0, 1) - sh @ (0, .050, .52, 1))), f"{nm} f{f}"))
    now = np.array([o.matrix_world for o in movers])
    if was is not None:                                      # popping: nothing may teleport or snap between frames
        d_ = np.linalg.norm(now[:, :3, 3] - was[:, :3, 3], axis=1)
        c_ = np.clip((np.einsum("nij,nij->n", now[:, :3, :3], was[:, :3, :3]) / np.maximum(np.linalg.norm(now[:, :3, 0], axis=1) ** 2, 1e-9) - 1) / 2, -1, 1)
        a_ = np.where(spin, 0, np.degrees(np.arccos(c_)))
        if d_.max() > jump[0]:
            jump = (float(d_.max()), f"{movers[int(d_.argmax())].name} f{f}")
        if a_[limb_].max() > legs[0]:
            legs = (float(a_[limb_].max()), f"{movers[int(np.where(limb_, a_, 0).argmax())].name} f{f}")
        a_ = np.where(limb_, 0, a_)
        if a_.max() > snap[0]:
            snap = (float(a_.max()), f"{movers[int(a_.argmax())].name} f{f}")
    was = now
    M_ = np.array([i[2].matrix_world for i in items])
    C, ang = M_[:, :2, 3], np.arctan2(M_[:, 1, 0], M_[:, 0, 0])
    for i in np.where(np.abs(ang - last) > 1e-4)[0]:
        H[i], last[i] = turned(loc_h[i], ang[i]), ang[i]
    A = C @ DIR.T + H                                        # world support values
    for k, (p, q) in pairs.items():
        near_ = np.hypot(*(C[p] - C[q]).T) < (9 if "vehicle" in k else 2.4)
        p, q = p[near_], q[near_]
        if len(p):
            gap = np.max(-A[p] - A[q][:, OPP], 1)            # separating-axis gap over 72 axes
            if k == ("canopy", "vehicle"):
                gap = np.where(top[q] < 1.70, 9.0, gap)      # canopies ride above a car roof
            j = int(gap.argmin())
            best[k] = low_(best[k], gap[j], f"{own[p[j]]}/{own[q[j]]} f{f}")
    for idx, sel, which in ((ppl, np.ones(len(SOL), bool), "b"), (can, TALL, "c")):
        gap = np.max(-A[idx][:, None] - SH[sel][:, OPP][None], 2)
        i, j = np.unravel_index(gap.argmin(), gap.shape)
        tag = f"{own[idx[i]]}/{SOL[np.where(sel)[0][j]][0]} f{f}"
        if which == "b":
            b_solid = low_(b_solid, gap[i, j], tag)
        else:
            b_can = low_(b_can, gap[i, j], tag)
    mk = np.minimum(W.KERB_F - A[veh][:, K // 4], -A[veh][:, 3 * K // 4] - W.KERB_N)
    b_kerb = low_(b_kerb, mk.min(), f"{own[veh[int(mk.argmin())]]} f{f}")
# canopies against awnings, tarps, signs and stall frames: exact triangle tests
from mathutils.bvhtree import BVHTree


def bvh(o, m):
    X = np.array(m)
    a = coords(o.data) @ X[:3, :3].T + X[:3, 3]
    return BVHTree.FromPolygons(a.tolist(), [tuple(p.vertices) for p in o.data.polygons]), a.min(0), a.max(0)


_local = {}


def bvh_moving(o, m):
    """Umbrella tree at a new pose; local vertices and faces are cached."""
    if o.data.name not in _local:
        _local[o.data.name] = coords(o.data), [tuple(p.vertices) for p in o.data.polygons]
    a, f_ = _local[o.data.name]
    X = np.array(m)
    return BVHTree.FromPolygons((a @ X[:3, :3].T + X[:3, 3]).tolist(), f_)


T_ = [(o.name, *bvh(o, o.matrix_world)) for o in obs if o.type == "MESH" and o.name.startswith(("STALL_", "CAFE_", "SIUMEI_", "PHARM_", "DRAGON_", "SIGN_", "ALLEY_"))]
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
hit_ = set()
info.update(vehicles=len(veh), parked_scooters=int((kind == "parked").sum()), pedestrians=len(ppl), umbrellas=len(can), frames_swept=W.FRAMES)
for k, lim in RULE.items():
    v, tag = best[k]
    info["min_gap_" + LABEL[k].replace("-", "_").replace(" ", "_") + "_m"] = round(v, 3)
    check(f"0 {LABEL[k]} overlaps, gap >= {lim:.2f} m, {W.FRAMES} frames", v > 0 and v >= lim, f"{v:.3f} m {tag}")
info.update(min_gap_ped_solid_m=round(b_solid[0], 3), min_gap_umbrella_wall_m=round(b_can[0], 3), min_kerb_margin_m=round(b_kerb[0], 3))
check(f"0 pedestrian-wall/stall/rail overlaps, {W.FRAMES} frames", b_solid[0] > 0, f"{b_solid[0]:.3f} m {b_solid[1]}")
check(f"0 umbrella-wall overlaps, {W.FRAMES} frames", b_can[0] > 0, f"{b_can[0]:.3f} m {b_can[1]}")
# --- the walker's own legs and both door leaves against everything solid -------------------
FURN = [o for o in obs if o.type == "MESH" and (o.name.startswith(("INT_", "STALL_", "SCOOTER_", "CRATE_")) or o.name in ("HOME_handrails", "HOME_frontage", "HOME_doorframe", "HOME_storm_panel", "HOME_pipes", "HOME_mailbox"))
        and not o.name.startswith(("INT_floors", "INT_rug", "INT_viewer_chair", "INT_footstool", "INT_nook", "STALL_near_tarp"))]
F_ = [(o.name, *bvh(o, o.matrix_world)) for o in FURN]
door_ = [bpy.data.objects["DOOR_main"], bpy.data.objects["DOOR_side"]]
trousers = [o for o in body if "trouser" in o.name]
leg_hit, door_hit, door_leg = {}, {}, {}
for f in range(1, W.FRAMES + 1):
    scene.frame_set(f)
    for o, u in umb:
        if f > 1 and not any("walk" in c.name for c in o.children):
            continue                                          # standing figures need one test
        w, t = u.matrix_world.translation, None
        for n, tr, lo, hi in T_:
            if lo[0] - .7 < w.x < hi[0] + .7 and lo[1] - .7 < w.y < hi[1] + .7 and lo[2] < w.z + .4 and hi[2] > w.z - .3:
                t = t or bvh_moving(u, u.matrix_world)
                if t.overlap(tr):
                    hit_.add((u.name, n))
    dg = bpy.context.evaluated_depsgraph_get()
    swing_ = W.DOOR["open_start"] - 1 <= f <= W.DOOR["open_peak"] + 22 or W.DOOR["close_start"] - 1 <= f <= W.DOOR["close_end"] + 12
    D_ = [(d.name, bvh_moving(d, d.matrix_world)) for d in door_] if swing_ or f % 60 == 1 or 495 < f < 640 or 1420 < f < 1560 else []
    if swing_:
        for n, t in D_:
            for m, tr, lo, hi in F_:
                if not m.startswith(("HOME_doorframe", "HOME_frontage")) and t.overlap(tr):
                    door_hit.setdefault((n, m), f)
    for o in trousers + boots:
        e = o.evaluated_get(dg)
        v = np.empty(len(e.data.vertices) * 3, np.float32)
        e.data.vertices.foreach_get("co", v)
        X = np.array(e.matrix_world)
        a = v.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3]
        lo_, hi_ = a.min(0), a.max(0)
        near_ = [(m, tr) for m, tr, lo, hi in F_ if (lo < hi_).all() and (hi > lo_).all()]
        if near_ or D_:
            if o.data.name not in _local:
                _local[o.data.name] = None, [tuple(p.vertices) for p in e.data.polygons]
            t = BVHTree.FromPolygons(a.tolist(), _local[o.data.name][1])
            for m, tr in near_:
                if t.overlap(tr):
                    leg_hit.setdefault(m, f)
            for n, td in D_:
                if t.overlap(td):
                    door_leg.setdefault((o.name, n), f)
info["umbrella_awning_hits"] = len(hit_)
check("0 umbrella-awning/tarp/sign intersections (triangle test)", not hit_, sorted(hit_))
info.update(pov_leg_furniture_hits=len(leg_hit), door_furniture_hits=len(door_hit), pov_leg_door_hits=len(door_leg))
check(f"0 POV leg/boot intersections with furniture, stalls, rails and walls, {W.FRAMES} frames", not leg_hit, sorted(leg_hit.items()))
check("0 door leaf intersections with furniture and walls through both swings", not door_hit, sorted(door_hit.items()))
check("0 door leaf intersections with the POV legs", not door_leg, sorted(door_leg.items()))
# seated opening: cast a screen grid and count what is really trouser on camera
knee = {}
for f in (1, 28, W.INTERIOR[0], 92):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    m, (tr_, br_, bl_, tl_) = scene.camera.matrix_world.copy(), scene.camera.data.view_frame(scene=scene)
    cnt, gx, gy = {"L": 0, "R": 0}, 192, 108
    for ix in range(gx):
        for iy in range(gy // 2):                             # lower half of the frame, from the bottom edge up
            p = bl_ + (br_ - bl_) * ((ix + .5) / gx) + (tl_ - bl_) * ((iy + .5) / gy)
            ok, loc, _, _, ob, _ = scene.ray_cast(dg, m.translation, (m.to_3x3() @ p).normalized(), distance=2.5)
            if ok and ob.name.startswith("BODY_trouser"):
                cnt[ob.name[-1]] += 1
    knee[f] = {k: round(100 * v / (gx * gy), 2) for k, v in cnt.items()}
info["seated_knee_screen_pct"] = knee
check("both charcoal knees on screen through the seated opening (each >= 0.25 % of frame at f1, f28, f78, f92)", all(v >= .25 for d in knee.values() for v in d.values()), knee)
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
check("rear axles never slip sideways (<= 2.0 deg)", sl.max() <= 2.0, f"{sl.max():.3f} deg {cars[j].name} f{i + 1}")
check("vehicle acceleration, braking and cornering <= 4.0 m/s2", a_.max() <= 4.0, f"{a_.max():.2f} m/s2 {cars[l].name} f{k + 1}")
# steering, measured twice: the wheels say one angle, the path the chassis really drives says another
un = np.unwrap(yaw, axis=0)
ds, dh = np.zeros_like(un), np.zeros_like(un)
ds[1:-1], dh[1:-1] = np.linalg.norm(axle[2:] - axle[:-2], axis=2), un[2:] - un[:-2]
steer_err, bases = (0.0, ""), []
for i, o in enumerate(cars):
    fr_, _, rr_ = wheels[o.name]
    if fr_:
        L_ = fr_.matrix_basis.translation.x - rr_.matrix_basis.translation.x
        want_ = np.arctan2(L_ * dh[:, i], np.maximum(ds[:, i], 1e-9))
        for q in (0, 1):
            e = np.where(ds[:, i] > .015, np.degrees(np.abs(steer[:, i, q] - want_)), 0)
            steer_err = max(steer_err, (float(e.max()), f"{o.name} f{int(e.argmax()) + 1}"))
info["max_steer_error_deg"] = round(steer_err[0], 3)
check("front wheels point where the driven path needs them (angle re-derived from chassis motion, <= 1.5 deg)", steer_err[0] <= 1.5, f"{steer_err[0]:.3f} deg {steer_err[1]}")
info.update(max_hip_gap_m=round(hip_gap[0], 4), max_knee_gap_m=round(knee_gap[0], 4))
check(f"legs never part from the pelvis: max_hip_gap_m <= 0.010, all {W.FRAMES} frames", hip_gap[0] <= .010, f"{hip_gap[0] * 1000:.1f} mm {hip_gap[1]}")
check("knees never part (<= 0.010 m)", knee_gap[0] <= .010, f"{knee_gap[0] * 1000:.1f} mm {knee_gap[1]}")
check("vehicles keep >= 0.06 m from the kerbs", b_kerb[0] >= .06, f"{b_kerb[0]:.3f} m {b_kerb[1]}")
info["min_camera_clearance_m"] = round(tight[0], 3)
check("camera clears all geometry by >= 0.14 m (every frame)", tight[0] >= .14, f"{tight[0]:.3f} m at f{tight[1]} ({tight[2]})")
vis = [o.name for o in obs if o.animation_data and o.animation_data.action for fc in fcurves(o.animation_data) if fc.data_path.startswith("hide")]
info.update(max_leg_swing_deg_per_frame=round(legs[0], 2), max_object_step_m=round(jump[0], 3), max_object_turn_deg=round(snap[0], 2), visibility_keys=len(vis))
check("walker's legs swing within human range (<= 20 deg per frame, 600 deg/s)", legs[0] <= 20, f"{legs[0]:.1f} deg {legs[1]}")
check(f"nothing pops: no visibility keys, steps <= 0.60 m, turns <= 12 deg per frame, {W.FRAMES} frames", not vis and jump[0] <= .60 and snap[0] <= 12, f"{jump[0]:.3f} m {jump[1]}; {snap[0]:.2f} deg {snap[1]}")
info.update(body_top_below_eye_m=round(-worst, 3), forbidden_limb_frames=0 if not limb and not low else W.FRAMES, handle_frames=0 if not grab else W.FRAMES)
check(f"BODY never rises within 0.30 m of the eye (all {W.FRAMES} frames)", worst < -.30, f"closest {-worst:.2f} m under the eye")

# --- rendered output ---------------------------------------------------------------------------------
X = arg("--exr")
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
    check("exposure curve was metered from this master", exp.get("master") == manifest.sha(MASTER))
    from post.grade import timeline_ev                        # metering and colour timing together, as graded
    ev = np.array([timeline_ev(f) for f in range(1, W.FRAMES + 1)])
    info["max_exposure_step_stops"] = round(float(np.abs(np.diff(ev)).max()), 4)
    check("exposure never moves faster than 0.08 stop per frame", info["max_exposure_step_stops"] < .08, info["max_exposure_step_stops"])
    rd = os.path.dirname(os.path.abspath(X))
    rec = manifest.load().get("stills/" + os.path.basename(rd), {})
    bad = [n for n, v in rec.get("files", {}).items() if manifest.sha(f"{rd}/{n}") != v]
    check("graded stills recorded in the manifest with current grade code", len(rec.get("files", {})) >= 15 and not bad and rec.get("grade") == manifest.code(manifest.GRADE_CODE), bad)
    pr = rec.get("proofs", {})
    bad = [n for n, v in pr.items() if n != "metrics.json" and manifest.sha(f"{rd}/{n}") != v]
    check("motion, photometric and timeline proofs hashed in the manifest", {"motion.json", "photometrics.json", "camera_timeline.json"} <= set(pr) and not bad, bad)
    mo = manifest.load(f"{rd}/motion.json")
    check(f"full film rendered and inspected frame by frame ({W.FRAMES} frames)", mo.get("pass") is True and mo.get("film", {}).get("frames") == W.FRAMES, mo.get("film"))
    left = manifest.leftovers(paths.PUBLISH, paths.STILLS)
    check("no .tmp or .blend1 leftovers in publish/ or stills/", not left, left[:5])

print("METRICS", json.dumps(info))
if arg("--out"):
    info.update(passed_checks=passed, checks_passed=len(passed), fails=fails)
    tmp = arg("--out") + ".tmp"
    json.dump(info, open(tmp, "w"), indent=1)
    os.replace(tmp, arg("--out"))
print("AUDIT", "FAILED: " + "; ".join(fails) if fails else "CLEAN")
sys.exit(1 if fails else 0)
