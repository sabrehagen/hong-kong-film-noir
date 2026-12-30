"""Rain ponchos from Blender's cloth solver.

A wide PVC bell is pinned at the collar and dropped over a posed collider
(shoulders, torso, hips, legs; never exported). Standing figures settle once;
walkers are simulated over three strides and sampled at each gait phase, so the
hem really swings with the legs. Results are plain vertex grids, cached by the
hash of the solver's own functions, the mesh kernel, the Blender version and the
parameters. Under HK_SIM_READONLY=1 (every render) they are only read, and must be
the bytes pinned in fidelity/simulation_baseline.json: nothing is solved or pruned.
"""
import ast, hashlib, json, math, os
import bpy
import numpy as np
from . import paths, vendor
from .geo import Geo, T, Rx, Ry, Rz, S

NU, NV = 116, 46
CACHE = paths.ROOT + "/assets/cloth"
USED = set()                                                  # cache entries touched by this build


class _Mat:
    """Stand-in slot so colliders need no library material."""


def collider(legs, lean, turn, drop, pack):
    """Smooth mannequin: list of (N,3) blocks sharing one topology."""
    g = Geo()
    me = bpy.data.materials.get("_collider") or bpy.data.materials.new("_collider")
    top = Rz(turn) @ Rx(lean * 5) @ Ry(3 + 2 * abs(lean))
    g.lathe([(.001, 1.50), (.052, 1.49), (.058, 1.44), (.088, 1.412), (.128, 1.375), (.152, 1.31), (.158, 1.20), (.146, 1.02), (.154, .92), (.164, .84), (.10, .76), (.001, .74)][::-1], me, 32, top @ S(.80, 1.28, 1))
    for s in (-1, 1):                                        # deltoid and a crooked elbow give the sheet its corners
        z = 1.335 - drop * s
        e = float(np.clip(.5 + .5 * s * lean / .9, 0, 1))     # one forearm carried high across the chest, the other hanging
        g.lathe([(.001, .060), (.045, .045), (.064, 0), (.056, -.07), (.052, -.17), (.047, -.24), (.001, -.29)][::-1], me, 18, top @ T(.0, s * .160, z) @ Ry(-14 * e) @ Rx(s * (7 + 9 * e)))
        g.tube([(.00 + .06 * e, s * (.190 + .030 * e), z - .24 + .015 * e), (.07 + .06 * e, s * (.205 + .020 * e), z - .30 + .06 * e), (.165 + .05 * e, s * (.165 - .02 * e), z - .33 + .16 * e), (.17 + .06 * e, s * (.12 - .06 * e), z - .38 + .28 * e)], [.048, .050, .042, .036], me, 12, M=top)
        dx, lift = legs[s]
        g.tube([(0, s * .085, .86), (dx * .5 + (.05 if lift else 0), s * .090, .50 + .5 * lift), (dx, s * .092, .10 + lift), (dx + .05, s * .092, .03 + lift)], [.105, .088, .070, .060], me, 14)
    if pack:
        g.lathe([(.001, -.23), (.10, -.215), (.135, -.12), (.140, .10), (.11, .20), (.001, .225)], me, 20, top @ T(-.20, 0, 1.11) @ S(.62, 1.05, 1))
    return g


def _bell(hem, NU, NV):
    """Rest pattern: a flat yoke clear of the shoulders, then a skirt some three
    metres round at the hem, so it falls into broad folds."""
    P = np.empty((NU, NV, 3))
    total = 1.462 - hem + .10
    yoke = .30
    for j in range(NV):
        L = total * (j / (NV - 1)) ** .92
        a_, b_ = min(L, yoke), max(0.0, L - yoke)
        r = .064 + a_ * .94 + b_ * .20
        z = 1.462 - a_ * .05 - b_ * .97
        for i in range(NU):
            a = 2 * math.pi * i / NU
            P[i, j] = r * math.cos(a) * .95, r * math.sin(a), z
    return P


def _simulate(poses, hem, lean, turn, drop, pack, frames, samples, stiff, grid=(NU, NV)):
    NU, NV = grid
    fine = NU > 150
    sc = bpy.context.scene
    col = sc.collection
    blocks = [np.concatenate(collider(p, lean, turn, drop, pack).v).astype(np.float32) for p in poses]
    cm = collider(poses[0], lean, turn, drop, pack).mesh("_collider")
    co = bpy.data.objects.new("_collider", cm)
    col.objects.link(co)
    if len(poses) > 1:
        co.shape_key_add(name="b")
        for q, b in enumerate(blocks[1:], 1):
            co.shape_key_add(name=f"p{q}").data.foreach_set("co", b.ravel())
        n = len(poses)
        for f in range(1, frames + 2):
            for q in range(1, n):
                kb = cm.shape_keys.key_blocks[q]
                kb.value = 1.0 if f % n == q else 0.0
                kb.keyframe_insert("value", frame=f)
    co.modifiers.new("Collision", "COLLISION")
    co.collision.thickness_outer, co.collision.cloth_friction = .010, .6
    co.collision.use_culling, co.collision.use_normal = True, False
    P = _bell(hem, NU, NV)
    g = Geo()
    g.grid(P, bpy.data.materials["_collider"], closed_u=True, flip=True)
    m = g.mesh("_poncho")
    o = bpy.data.objects.new("_poncho", m)
    col.objects.link(o)
    pin = o.vertex_groups.new(name="pin")
    pin.add([i * NV + j for i in range(NU) for j in range(2)], 1.0, "REPLACE")
    md = o.modifiers.new("Cloth", "CLOTH")
    s, c = md.settings, md.collision_settings
    s.quality, s.mass, s.air_damping = 8, .22, 1.0
    s.tension_stiffness = s.compression_stiffness = 30
    s.shear_stiffness, s.bending_stiffness = 4, stiff         # PVC film: little stretch, wide stiff folds
    s.tension_damping = s.compression_damping = s.shear_damping = 6
    s.bending_damping = .6
    s.vertex_group_mass = "pin"
    c.collision_quality, c.distance_min, c.use_self_collision, c.self_distance_min = (6, .0045, True, .0036) if fine else (4, .008, False, .005)      # near figures: the sheet lies on itself, never through itself
    if fine:
        s.quality, s.tension_stiffness, s.compression_stiffness, s.shear_stiffness = 11, 42, 30, 7
        s.bending_model, s.bending_stiffness, s.bending_damping = "ANGULAR", stiff * 1.6, .35
        c.self_friction, c.friction = 9, 8
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames + 1
    out = {}
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f in samples:
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            a = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", a)
            a = a.reshape(NU, NV, 3)
            if not fine:                                     # a coarse sheet far away is smoothed once; the near ones keep every crease the solver found
                a = .5 * a + .25 * (np.roll(a, 1, 0) + np.roll(a, -1, 0))
                a[:, 1:-1] = .5 * a[:, 1:-1] + .25 * (a[:, :-2] + a[:, 2:])
            out[f] = a
    sc.frame_set(1)
    for x in (o, co):
        d = x.data
        bpy.data.objects.remove(x)
        bpy.data.meshes.remove(d)
    bpy.data.materials.remove(bpy.data.materials["_collider"])
    return [out[f] for f in samples]


def shell(n, m):
    """Faces of a tube of n columns and m rows, both ends closed, facing outwards."""
    return [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)] + [tuple(i * m + m - 1 for i in range(n)), tuple(i * m for i in range(n))[::-1]]


def _settle(P, pins, solids, stiff, frames, crown, slack, thin):
    """Let an open sheet (grid P) go over closed solids: gravity, its own weight and stiffness, contact with them and with itself."""
    sc = bpy.context.scene
    me = bpy.data.materials.get("_collider") or bpy.data.materials.new("_collider")
    made = []
    for n, (v, f) in enumerate(solids):
        m = bpy.data.meshes.new(f"_solid{n}"); m.from_pydata([tuple(map(float, q)) for q in v], [], [tuple(map(int, q)) for q in f]); m.update(calc_edges=True)
        o = bpy.data.objects.new(m.name, m); sc.collection.objects.link(o); made.append(o)
        o.modifiers.new("Collision", "COLLISION")
        o.collision.thickness_outer, o.collision.cloth_friction, o.collision.use_culling = .003 if thin else .010, 25, True
    NU, NV = P.shape[:2]
    nv = NV - crown
    at = lambda i, j: NU * nv if j == nv else i * nv + j      # a hood is sewn together at the crown: its whole last row is one point
    V = [tuple(map(float, q)) for q in P[:, :nv].reshape(-1, 3)] + [tuple(map(float, P[:, -1].mean(0)))] * crown
    m = bpy.data.meshes.new("_hood")
    m.from_pydata(V, [], [tuple(dict.fromkeys((at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)))) for i in range(NU - 1) for j in range(NV - 1)]); m.update()
    o = bpy.data.objects.new("_hood", m); sc.collection.objects.link(o); made.append(o)
    vg = o.vertex_groups.new(name="pin")
    for (i, j), w in np.ndenumerate(pins):
        if w > 0:
            vg.add([at(i, j)], float(w), "REPLACE")
    md = o.modifiers.new("Cloth", "CLOTH"); s, c = md.settings, md.collision_settings
    s.quality, s.mass, s.air_damping = 12, .20, 1.5
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness = 26, 14, 4
    s.bending_model, s.bending_stiffness, s.bending_damping = "ANGULAR", stiff, .5
    s.tension_damping = s.compression_damping = s.shear_damping = 6
    s.vertex_group_mass, s.pin_stiffness, s.shrink_min = "pin", 14.0, -slack      # cut generous: there is more cloth than head
    c.collision_quality, c.distance_min, c.use_self_collision, c.self_distance_min, c.friction = 6, .003 if thin else .006, not thin, .003, 25
    md.point_cache.frame_start, md.point_cache.frame_end = 1, frames + 1
    for f in range(1, frames + 1):
        sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a)
    sc.frame_set(1)
    for x in made:
        d = x.data; bpy.data.objects.remove(x); bpy.data.meshes.remove(d)
    bpy.data.materials.remove(me)
    a = a.reshape(-1, 3)
    return np.stack([np.stack([a[at(i, j)] for j in range(NV)]) for i in range(NU)])


def settle(P, pins, solids, stiff=.6, frames=46, crown=True, slack=.045, thin=False):
    """_settle, cached by everything that goes in."""
    with open(f"{paths.ROOT}/core/cloth.py") as f:
        fn = next(ast.dump(n) for n in ast.walk(ast.parse(f.read())) if isinstance(n, ast.FunctionDef) and n.name == "_settle")
    h = hashlib.sha256(fn.encode() + (bpy.app.version_string.encode() + bpy.app.build_hash) + (f"{stiff} {frames} {crown}" + (f" {slack} {thin}" if slack != .045 or thin else "")).encode())
    for a in (P, pins, *[q for v, f in solids for q in (v, np.concatenate([np.array(p) for p in f]))]):
        h.update(np.round(np.asarray(a, float), 5).tobytes())
    f = f"{CACHE}/hood_{h.hexdigest()[:20]}.npz"
    USED.add(f)
    if vendor.read_only():
        vendor.sealed([f])
    if not os.path.exists(f):
        a = _settle(P, pins, solids, stiff, frames, int(crown), slack, thin)
        if not np.isfinite(a).all() or np.abs(a - P).max() > .35:
            raise RuntimeError(f"the hood came off: it moved {np.abs(a - P).max():.2f} m")
        os.makedirs(CACHE, exist_ok=True)
        np.savez_compressed(f"{f}.{os.getpid()}.tmp.npz", g=a); os.replace(f"{f}.{os.getpid()}.tmp.npz", f)
    return np.load(f)["g"]


def recipe():
    """Everything in the sources that decides what a simulation gives, and nothing else: this file's solver and body, and the parts of the mesh kernel they call."""
    use = {"cloth": ("collider", "_bell", "_simulate"), "geo": ("T", "Rx", "Ry", "Rz", "S", "slot", "add", "tube", "lathe", "grid", "dedupe", "mesh")}
    out = []
    for m, names in use.items():
        with open(f"{paths.ROOT}/core/{m}.py") as f:
            t = ast.parse(f.read())
        out += [ast.dump(n) for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and n.name in names]
    return "\n".join(out).encode()


def drape(poses, hem=.42, lean=0.0, turn=0.0, drop=0.0, pack=False, stiff=.55, per=4, grid=(NU, NV)):
    """poses: one {side: (dx, lift)} for a standing figure, or a full gait cycle of
    them (one per frame); returns one grid, or len(poses)//per grids."""
    key = json.dumps([[{str(k): [round(float(x), 5) for x in v] for k, v in p.items()} for p in poses], hem, lean, turn, drop, pack, stiff, per, list(grid)], sort_keys=True)
    h = hashlib.sha256(key.encode() + (bpy.app.version_string.encode() + bpy.app.build_hash) + recipe()).hexdigest()[:20]
    f = f"{CACHE}/{h}.npz"
    USED.add(f)
    if vendor.read_only():
        vendor.sealed([f])
    if os.path.exists(f):
        z = np.load(f)
        return [z[k] for k in sorted(z.files)]
    n = len(poses)
    if n == 1:
        r = _simulate(poses, hem, lean, turn, drop, pack, 84, [84], stiff, grid)
    else:
        r = _simulate(poses, hem, lean, turn, drop, pack, 3 * n + n, [3 * n + q for q in range(0, n, per)], stiff, grid)
    if not all(np.isfinite(a).all() for a in r):
        raise RuntimeError("cloth solver diverged")
    os.makedirs(CACHE, exist_ok=True)
    tmp = f"{f}.{os.getpid()}.tmp.npz"
    np.savez_compressed(tmp, **{f"g{i:02d}": a.astype(np.float32) for i, a in enumerate(r)})
    os.replace(tmp, f)
    return r


def prune():
    """Drop simulations no figure uses any more, so the hashed cache is exactly what the crowd wears."""
    old = [n for n in os.listdir(CACHE) if n.endswith(".npz") and f"{CACHE}/{n}" not in USED]
    if old and vendor.read_only():
        raise RuntimeError(f"HK_SIM_READONLY=1: no figure wears {old[:4]} any more, and nothing is thrown away on a render. Run render/final.sh --cpu and pin a new baseline")
    for n in old:
        os.remove(f"{CACHE}/{n}")
