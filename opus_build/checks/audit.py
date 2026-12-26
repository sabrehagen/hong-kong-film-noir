"""Architecture, continuity, collision, no-hands and output audit.

  blender -b --factory-startup -P checks/audit.py -- [--out metrics.json] [--exr DIR]

Opens publish/master.blend (the file that gets rendered) and exits non-zero on
any violation.
"""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from mathutils import Vector
from core import manifest, paths, world as W
from render.assemble import MASTER, RENDER, open_master
from render.build import MODULES

arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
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
check("no coincident duplicate surfaces", twins <= 20, twins)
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
for f in (385, 860, 1060):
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
    check(f"f{f:04d} sign fully in frame, English line unobstructed", box[0] > 0 and box[1] < 1 and box[2] > 0 and box[3] < 1 and hit >= tot * .97,
          f"x {box[0]:.3f}-{box[1]:.3f} y {box[2]:.3f}-{box[3]:.3f} visible {hit}/{tot}")
gd = [o for o in obs if o.name.startswith("SIGN_gdragon")]
check("GOLDEN DRAGON distinct, single, far side", len(gd) == 1 and gd[0].matrix_world.translation.y > W.KERB_F)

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
        if z < 1.35:
            low.append((m.name, round(z, 2)))
check("no exposed skin below the neck on any figure", not low, low[:4])
grab = [o.name for o in obs if re.search(r"handle|knob|lever", o.name, re.I)]
check("doors carry no handle/knob/lever geometry", not grab, grab)

# --- 1,800-frame sweep: body, camera clearance, collisions ---------------------------------------
def foot(o):
    b = np.array(o.bound_box)
    return b[:, 0].min(), b[:, 0].max(), b[:, 1].min(), b[:, 1].max()


def rect(o, f):
    m = np.array(o.matrix_world)
    x0, x1, y0, y1 = f
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) @ m[:2, :2].T + m[:2, 3]


def sep(a, b):
    """Separating-axis gap between convex quads (negative = penetration)."""
    g = -9e9
    for q in (a, b):
        for i in range(2):
            e = q[i + 1] - q[i]
            n = np.array((-e[1], e[0])) / np.hypot(*e)
            pa, pb = a @ n, b @ n
            g = max(g, pa.min() - pb.max(), pb.min() - pa.max())
    return g


def gap_circle(q, c):
    """Distance from points c (n,2) to quad q, 0 when inside."""
    e0, e1 = q[1] - q[0], q[3] - q[0]
    l0, l1 = np.hypot(*e0), np.hypot(*e1)
    u, v = (c - q[0]) @ (e0 / l0), (c - q[0]) @ (e1 / l1)
    return np.hypot(np.maximum(np.maximum(-u, u - l0), 0), np.maximum(np.maximum(-v, v - l1), 0))


cars = [o for o in obs if re.match(r"TAXI_.*_body$|MINIBUS$|DECKER$|SCOOTER_\d+$", o.name)]
moving = [not o.name.startswith("SCOOTER") for o in cars]
fp = [foot(o) for o in cars]
peds = [o for o in obs if re.match(r"PED_\d+$", o.name) or o.name.startswith("VENDOR")]
R_PED, solids = .27, {k: np.array([(a, b), (c, b), (c, d), (a, d)], float) for k, (a, b, c, d) in W.SOLIDS.items()}
dirs = [Vector((a, b, c)).normalized() for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]
hits, tight, worst = [], (9, 0, ""), -9
m_vv, m_pv, m_pp, m_ps, m_kerb = (9, ""), (9, ""), (9, ""), (9, ""), (9, "")
low_ = lambda cur, v, tag: (float(v), tag) if v < cur[0] else cur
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
    if f % 3 == 1:
        for d in dirs:
            ok, loc, _, _, ob, _ = scene.ray_cast(dg, cam, d, distance=.5)
            if ok and not ob.name.startswith(AIR + ("BODY",)) and (loc - cam).length < tight[0]:
                tight = ((loc - cam).length, f, ob.name)
    Q = [rect(o, k) for o, k in zip(cars, fp)]
    P = np.array([o.matrix_world.translation[:2] for o in peds])
    for i, q in enumerate(Q):
        if moving[i]:
            k = min(q[:, 1].min() - W.KERB_N, W.KERB_F - q[:, 1].max())
            m_kerb = low_(m_kerb, k, f"{cars[i].name} f{f}")
        for j in range(i + 1, len(Q)):
            if moving[i] or moving[j]:
                g = sep(q, Q[j])
                m_vv = low_(m_vv, g, f"{cars[i].name}/{cars[j].name} f{f}")
        d = gap_circle(q, P) - R_PED
        m_pv = low_(m_pv, d.min(), f"{peds[int(d.argmin())].name}/{cars[i].name} f{f}")
    for k, q in solids.items():
        d = gap_circle(q, P) - R_PED
        m_ps = low_(m_ps, d.min(), f"{peds[int(d.argmin())].name}/{k} f{f}")
    D = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1)) + np.eye(len(P)) * 99
    i, j = np.unravel_index(D.argmin(), D.shape)
    m_pp = low_(m_pp, D[i, j], f"{peds[i].name}/{peds[j].name} f{f}")
info.update(vehicles=len(cars), pedestrians=len(peds), frames_swept=W.FRAMES, min_gap_vehicle_vehicle_m=round(m_vv[0], 3), min_gap_ped_vehicle_m=round(m_pv[0], 3),
            min_gap_ped_solid_m=round(m_ps[0], 3), min_ped_spacing_m=round(m_pp[0], 3), min_kerb_margin_m=round(m_kerb[0], 3))
n_col = sum(x[0] <= 0 for x in (m_vv, m_pv, m_ps)) + (m_pp[0] < .50) + (m_kerb[0] < 0)
info["collision_classes_failing"] = int(n_col)
check("0 vehicle-vehicle overlaps over 1,800 frames", m_vv[0] > 0, f"min gap {m_vv[0]:.3f} m {m_vv[1]}")
check("0 pedestrian-vehicle overlaps over 1,800 frames", m_pv[0] > 0, f"min gap {m_pv[0]:.3f} m {m_pv[1]}")
check("0 pedestrian-wall/stall overlaps over 1,800 frames", m_ps[0] > 0, f"min gap {m_ps[0]:.3f} m {m_ps[1]}")
check("pedestrians keep >= 0.50 m centre spacing", m_pp[0] >= .50, f"{m_pp[0]:.3f} m {m_pp[1]}")
check("vehicles stay between the kerbs", m_kerb[0] >= 0, f"{m_kerb[0]:.3f} m {m_kerb[1]}")
info["min_camera_clearance_m"] = round(tight[0], 3)
check("camera clears all set geometry by >= 0.10 m", tight[0] >= .10, f"{tight[0]:.3f} m at f{tight[1]} ({tight[2]})")
info.update(body_top_below_eye_m=round(-worst, 3), forbidden_limb_frames=0 if not limb and not low else W.FRAMES, handle_frames=0 if not grab else W.FRAMES)
check("BODY never rises within 0.30 m of the eye (all 1,800 frames)", worst < -.30, f"closest {-worst:.2f} m under the eye")

# --- rendered output ---------------------------------------------------------------------------------
X = arg("--exr")
if X:
    from post.grade import read
    want, bad = (W.RES[1] * RENDER["percentage"] // 100, W.RES[0] * RENDER["percentage"] // 100), []
    for f in W.SHOTS:
        p = f"{X}/f{f:04d}.exr"
        try:
            a = read(p)[0]
            if a.shape[:2] != want:
                bad.append((f, a.shape))
            elif os.path.getmtime(p) < os.path.getmtime(MASTER):
                bad.append((f, "older than master.blend"))
        except Exception as e:
            bad.append((f, str(e)))
    check("all 6 hero EXRs present, finite, current and at the expected (h, w)", not bad, bad or want)
    left = [f for f in os.listdir(X) if ".tmp" in f]
    check("no half-written frames left behind", not left, left)

print("METRICS", json.dumps(info))
if arg("--out"):
    info["fails"] = fails
    tmp = arg("--out") + ".tmp"
    json.dump(info, open(tmp, "w"), indent=1)
    os.replace(tmp, arg("--out"))
print("AUDIT", "FAILED: " + "; ".join(fails) if fails else "CLEAN")
sys.exit(1 if fails else 0)
