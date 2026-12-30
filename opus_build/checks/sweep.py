"""One pass over a slice of the film: every per-frame check of the audit, evaluated once.

  blender -b --factory-startup -P checks/sweep.py -- FIRST LAST OUT.pickle

checks/audit.py cuts the film into slices, runs one of these per slice side by side
and folds the results together with `merge`. A slice also poses the frame before it,
so motion between frames is never missed at a seam.
"""
import math, os, pickle, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np

LOW, HIGH = ("b_solid", "b_can", "b_kerb", "light_gap"), ("jump", "legs", "snap", "hip_gap", "knee_gap")


def merge(parts):
    """Fold slice results: minima, maxima, first-hit tables and per-frame arrays."""
    out = parts[0]
    for p in parts[1:]:
        for k in p["best"]:
            out["best"][k] = min(out["best"][k], p["best"][k], key=lambda v: v[0])
        for k in LOW:
            out[k] = min(out[k], p[k], key=lambda v: v[0])
        for k in HIGH:
            out[k] = max(out[k], p[k], key=lambda v: v[0])
        out["tight"] = min(out["tight"], p["tight"], key=lambda v: v[0])
        out["worst"] = max(out["worst"], p["worst"])
        for k in ("axle", "yaw", "steer"):
            out[k] = out[k] + p[k]                            # slices are zero outside their own frames
        for k in out["boot_pos"]:
            out["boot_pos"][k] += p["boot_pos"][k]
        out["hit"] |= p["hit"]
        for k in ("sway", "near_door"):
            out[k] += p[k]
        for k in ("leg_hit", "door_hit", "door_leg"):
            for q, f in p[k].items():
                out[k][q] = min(f, out[k].get(q, 9999))
        for k in ("hubs", "axes", "spins", "door_deg"):
            out[k] = np.concatenate([out[k], p[k]])           # and these carry nothing but their own
        out["door_tests"] += p["door_tests"]
        for k, (lo, hi) in p["door_fit"].items():
            a, b = out["door_fit"].get(k, (lo, hi))
            out["door_fit"][k] = min(a, lo), max(b, hi)
    out["rolling"] = rolling(out)
    return out


def rolling(out):
    """Does every wheel of every vehicle roll, and nothing else? Read off the wheels as they stand in the scene, all of them, frame against frame: how far each hub went, which way its axle pointed, how far it had turned.
    scrub: degrees between where a wheel points and where it goes (> 15 mm a frame); slip: mm its tread turned more or less than its hub travelled; creep: mm it turned while the hub stood still."""
    P, A, S = out["hubs"], out["axes"], out["spins"] * out["radii"]
    d, a, turned = np.diff(P, axis=0), (A[1:, :, :2] + A[:-1, :, :2]) / 2, np.diff(S, axis=0)
    a = a / np.linalg.norm(a, axis=2, keepdims=True)
    gone, aside, moved = d[..., 0] * a[..., 1] - d[..., 1] * a[..., 0], (d[..., :2] * a).sum(2), np.linalg.norm(d[..., :2], axis=2)      # forwards of an axle is a quarter turn to its right
    gone = np.sign(gone) * np.hypot(gone, d[..., 2])          # up hill and down
    tests = dict(scrub_deg=np.where(moved > .015, np.degrees(np.arcsin(np.clip(np.abs(aside) / np.maximum(moved, 1e-9), 0, 1))), 0), slip_mm=np.abs(turned - gone) * 1000, creep_mm=np.where(moved < 1e-5, np.abs(turned), 0) * 1000)
    res = {k: (float(v.max()), f"{out['wheels'][int(v.max(0).argmax())]} f{int(v.max(1).argmax()) + 2}") for k, v in tests.items()}
    far, off = np.abs(np.cumsum(gone, 0)), np.abs(np.cumsum(turned - gone, 0)) * 1000
    res["drift_pct"] = float((off[-1] / np.maximum(far[-1] * 1000, 1000)).max() * 100)
    return dict(res, wheels=P.shape[1], frames=len(P))


LEAF = ("DOOR_main", "DOOR_paint", "DOOR_glass")
FIT = dict(hinge=3.0, latch=7.0, head=4.0, stops=5.0, lintel=6.0)      # mm of air round the shut leaf of #408: beside its hinges, beside its lock, over it, between it and the stops it shuts against at the sides and overhead (modules/home.py doors())
KNUCKLES = ((.20, .32), (1.02, 1.14), (1.96, 2.08))           # its three hinges, let into the jamb by design: heights on the leaf (m)
PIN, PIN_R = (-.006, -.030), .0095                            # what it turns on, in the leaf's own frame, and how thick a knuckle is round it
MAILBOXES = 12                                                # flats at #408, one box each


def coords_(me):
    """All vertices, unioned over shape keys so a walker's whole stride counts."""
    import numpy as np
    if me.id_type == "CURVES":                                # a head of hair: every point of every strand
        a = np.empty(len(me.points) * 3, np.float32)
        me.attributes["position"].data.foreach_get("vector", a)
        return a.reshape(-1, 3)
    blocks = me.shape_keys.key_blocks if me.shape_keys else [me]
    out = []
    for b in blocks:
        d = b.data if me.shape_keys else b.vertices
        a = np.empty(len(d) * 3, np.float32)
        d.foreach_get("co", a)
        out.append(a.reshape(-1, 3))
    return np.concatenate(out)


def run(fa, fb):
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    from core import drive, gait, world as W
    from render.assemble import open_master
    AIR = ("RAIN", "MIST", "STEAM", "SPRAY", "EXHAUST")
    scene, _ = open_master()
    for c in scene.collection.children:                       # rain, steam and spray cannot collide: do not evaluate them
        if c.name.startswith("ATMOS"):
            scene.view_layers[0].layer_collection.children[c.name].exclude = True
    for o in scene.objects:
        if o.name.startswith(AIR):
            o.hide_viewport = True
    obs = [o for o in scene.objects if not o.name.startswith(AIR)]
    body = [o for o in obs if o.name.startswith("BODY")]
    # --- Whole-film sweep: body, camera clearance, collisions ---------------------------------------
    # Footprints are the real meshes: support functions of every vertex, not circles or boxes.
    K = 72
    PHI = np.arange(K) * 2 * math.pi / K
    DIR = np.stack([np.cos(PHI), np.sin(PHI)], 1)
    OPP = (np.arange(K) + K // 2) % K


    coords = coords_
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
                elif c.name.endswith("_hair"):
                    items.append(("head", o.name, o, *support(c.data, m, 1.52)))
                else:
                    items.append(("body", o.name, o, *support(c.data, m, -1, 1.44)))
                    items.append(("head", o.name, o, *support(c.data, m, 1.52)))
        elif o.name.startswith("VENDOR") and o.name.endswith("_hair"):
            items.append(("head", o.name[:-5], o, *support(o.data, Matrix(), 1.52)))
        elif o.name.startswith("VENDOR"):
            items.append(("body", o.name, o, *support(o.data, Matrix(), -1, 1.44)))
            items.append(("head", o.name, o, *support(o.data, Matrix(), 1.52)))
        elif re.match(r"TAXI_[A-Z0-9]+$", o.name):
            b = next(c for c in o.children if c.name.endswith("_body"))
            items.append(("vehicle", o.name, o, *support(b.data, b.matrix_basis)))
        elif re.match(r"FARCAR_.+_\d+$", o.name):       # the platoons 60 to 260 m off keep their distance like everybody else
            items.append(("vehicle", o.name, o, *support(o.data, Matrix())))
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
    axle, yaw = np.zeros((W.FRAMES, len(cars), 2)), np.zeros((W.FRAMES, len(cars)))
    steer_err = (0.0, "")
    rims = [c for c in obs if re.match(r"(TAXI|FARCAR)_\w+_wheel[FR][LR]$|(MINIBUS|DECKER)_wheel\d[LR]$", c.name)]      # all of them, the platoons' too
    radii = np.array([next((r_ for n, r_ in (("MINIBUS", .355), ("DECKER", .49)) if o.name.startswith(n)), drive.WR) for o in rims])
    hubs, axes, spins = (np.empty((fb - fa + 1, len(rims), *n)) for n in ((3,), (3,), ()))
    wheels = {o.name: [next((c for c in o.children if c.name.endswith(w)), None) for w in ("wheelFR", "wheelFL", "wheelRR")] for o in cars}
    steer = np.zeros((W.FRAMES, len(cars), 2))
    bones = {n: bpy.data.objects[f"BODY_{n}"] for n in ("shin_L", "thigh_L", "boot_L", "shin_R", "thigh_R", "boot_R")}
    hip_gap, knee_gap, plan_hip, plan_yaw = (0.0, ""), (0.0, ""), gait.get()["hip"], gait.get()["pelvis"][:, 2]
    low_ = lambda cur, v, tag: (float(v), tag) if v < cur[0] else cur
    umb = [(o, next(c for c in o.children if "umbrella" in c.name)) for o in obs if re.match(r"PED_\d+$", o.name) and any("umbrella" in c.name for c in o.children)]
    # canopies against awnings, tarps, signs and stall frames: exact triangle tests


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
    # --- the walker's own legs and the door leaf against everything solid ----------------------
    FURN = [o for o in obs if o.type == "MESH" and (o.name.startswith(("INT_", "STALL_", "SCOOTER_", "CRATE_", "GUARDRAIL")) or o.name in ("HOME_steps", "HOME_handrails", "HOME_frontage", "HOME_doorframe", "HOME_storm_panel", "HOME_pipes") or o.name.startswith("HOME_mailbox"))
            and not o.name.startswith(("INT_floors", "INT_rug", "INT_viewer_chair", "INT_footstool", "INT_nook", "STALL_near_tarp"))]
    F_ = [(o.name, *bvh(o, o.matrix_world)) for o in FURN]
    boxes = sum(o.name.startswith("HOME_mailbox") for o in FURN)
    door_ = [o for o in obs if o.type == "MESH" and o.name.startswith("DOOR_")]      # the leaf and the paint film that rides on it: nothing else in #408 moves
    trousers = [o for o in body if "trouser" in o.name]
    dbox = {o.name: np.c_[np.array(o.bound_box), np.ones(8)].T for o in door_}
    hit_, leg_hit, door_hit, door_leg, sway, near_door = set(), {}, {}, {}, 0, 0
    if boxes != MAILBOXES:
        leg_hit[f"HOME_mailbox: {boxes} of {MAILBOXES} boxes"] = fa
    # --- the leaf in its own frame (fidelity/locks.md, lock 8): it may touch it with its three knuckles, in the one jamb they are let into, and with nothing else, paint included, shut or at any angle ------------------
    leaf, casing = {n: bpy.data.objects[n] for n in LEAF}, bpy.data.objects["HOME_doorframe"]
    lv, cv = coords(leaf["DOOR_main"].data), coords(casing.data) @ np.array(casing.matrix_world)[:3, :3].T + np.array(casing.matrix_world)[:3, 3]
    polys = lambda me: [tuple(p.vertices) for p in me.polygons]
    on_pin = np.abs(np.hypot(lv[:, 0] - PIN[0], lv[:, 1] - PIN[1]) - PIN_R) < 1e-4
    hinge_f, leaf_f = ([f_ for f_ in polys(leaf["DOOR_main"].data) if on_pin[list(f_)].all() == k] for k in (True, False))
    spans = tuple(sorted({tuple(round(float(g(lv[list(f_), 2])), 3) for g in (np.min, np.max)) for f_ in hinge_f if len(f_) == 4}))
    UV = np.array([(-W.U[0], -W.U[1], 0), (-W.V[0], -W.V[1], 0), (0, 0, 1)])      # the house's own axes: along the wall, into the building, up
    cf, cl = polys(casing.data), cv @ UV.T
    frame_t = BVHTree.FromPolygons(cl.tolist(), cf)
    jamb_ = [i for i, f_ in enumerate(cf) if cl[list(f_), 0].min() > W.JAMB + .002 and cl[list(f_), 1].max() < W.PORCH + .090]      # the hinge jamb
    porch = bpy.data.objects["HOME_frontage"]
    porch_t = BVHTree.FromPolygons((coords(porch.data) @ (UV @ np.array(porch.matrix_world)[:3, :3]).T + UV @ np.array(porch.matrix_world)[:3, 3]).tolist(), polys(porch.data))
    leaf_was, fits, axis_ = None, {}, None
    door_deg, door_tests = np.zeros(fb - fa + 1), 0


    def shut_leaf(X, f):
        """How the closed leaf sits: the air round it, by rays out of its own edges, and that no straight line gets past it."""
        q = lambda x, y, z: Vector(UV @ (X[:3, :3] @ np.array((x, y, z)) + X[:3, 3]))
        w, h, t = W.LEAF, W.DOOR_H - .06, .023
        way = lambda a, d: (lambda hit: 1000 * hit if hit is not None else 999.0)(frame_t.ray_cast(q(*a), Vector(UV @ X[:3, :3] @ np.array(d)))[3])
        zs = [z for z in np.linspace(.03, h - .03, 60) if not any(a - .01 < z < b + .01 for a, b in KNUCKLES)]
        got = dict(hinge=[way((0, .0, z), (-1, 0, 0)) for z in zs], latch=[way((w, .0, z), (1, 0, 0)) for z in zs], head=[way((x, .0, h), (0, 0, 1)) for x in np.linspace(.03, w - .03, 40)],
                   stops=[way((x, t, z), (0, 1, 0)) for x in (.008, w - .008) for z in zs], lintel=[way((x, t, h - .006), (0, 1, 0)) for x in np.linspace(.05, w - .05, 40)])      # its back is to the street
        for k, v in got.items():
            fits[k] = min(fits.get(k, 9e3), min(v)), max(fits.get(k, 0), max(v))
            if min(v) < FIT[k] - .25 or max(v) > FIT[k] + .25:
                door_hit.setdefault(("DOOR_main", f"HOME_doorframe rabbet, {k} {min(v):.2f}..{max(v):.2f} mm, wanted {FIT[k]:.0f}"), f)
        slits = [(-FIT["hinge"] / 2000, z) for z in zs] + [(w + FIT["latch"] / 2000, z) for z in zs] + [(x, h + FIT["head"] / 2000) for x in np.linspace(.03, w - .03, 40)]
        light = sum(frame_t.ray_cast(q(x, -.045, z), Vector(UV @ X[:3, :3] @ np.array((0, 1.0, 0))), .12)[0] is None for x, z in slits)      # from the room straight out through the joint
        if light:
            door_hit.setdefault(("DOOR_main", f"HOME_doorframe rabbet, {light} of {len(slits)} lines of sight through the joint"), f)


    def in_frame(f):
        """The leaf against its frame and the porch, wherever it has moved to."""
        nonlocal leaf_was, axis_, door_tests
        X = np.array(leaf["DOOR_main"].matrix_world)
        if leaf_was is not None and np.abs(X - leaf_was).max() < 1e-7:
            return
        leaf_was, door_tests = X, door_tests + 1
        at = lambda M_, a: ((a @ M_[:3, :3].T + M_[:3, 3]) @ UV.T).tolist()
        for n, tree in [("DOOR_main", BVHTree.FromPolygons(at(X, lv), leaf_f))] + [(n, BVHTree.FromPolygons(at(np.array(leaf[n].matrix_world), coords(leaf[n].data)), polys(leaf[n].data))) for n in LEAF[1:]]:
            for m, tr in (("HOME_doorframe", frame_t), ("HOME_frontage", porch_t)):
                if tree.overlap(tr):
                    door_hit.setdefault((n, m), f)
        kn, ax = BVHTree.FromPolygons(at(X, lv), hinge_f), X[:3, :3] @ (*PIN, 0) + X[:3, 3]
        axis_ = ax if axis_ is None else axis_
        if spans != KNUCKLES or np.abs(ax - axis_).max() > 1e-5 or {j for _, j in kn.overlap(frame_t)} - set(jamb_) or kn.overlap(porch_t):
            door_hit.setdefault(("DOOR_main knuckles", "HOME_doorframe"), f)
        if abs(math.atan2(*(UV @ X[:3, 0])[1::-1]) % (2 * math.pi) - math.pi) < 1e-5:
            shut_leaf(X, f)


    lamps, light_gap = [o for o in scene.objects if o.type == "LIGHT"], (9.0, 0, "")
    iu = np.triu_indices(len(lamps), 1)
    for f in range(max(1, fa - 1), fb + 1):
        scene.frame_set(f)
        q_ = np.array([o.matrix_world.translation for o in lamps])      # headlamps and tail lamps ride with their cars: no two lights may ever meet
        d_ = np.linalg.norm(q_[iu[0]] - q_[iu[1]], axis=1); j_ = int(d_.argmin())
        light_gap = min(light_gap, (float(d_[j_]), f, f"{lamps[iu[0][j_]].name} / {lamps[iu[1][j_]].name}"), key=lambda v: v[0])
        if f < fa:                                         # the frame before the slice only primes the motion checks
            was = np.array([o.matrix_world for o in movers])
            continue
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
                    k = math.tan((math.atan2(a[1], a[0]) - math.pi / 2 - yaw[f - 1, i] + math.pi / 2) % math.pi - math.pi / 2)
                    (ax, y, _), back = w.matrix_basis.translation, wheels[o.name][2].matrix_basis.translation.x
                    steer[f - 1, i, q] = math.atan2((ax - back) * k, ax - back + y * k)      # Ackermann's rule read backwards: the inner wheel turns more than the outer one, and each of them alone tells how the car as a whole is steered. That is what the audit holds against its path
        for sd, nm in ((-1, "L"), (1, "R")):                      # leg joints from the posed bones, against the pelvis they hang from
            th, sh = np.array(bones["thigh_" + nm].matrix_world), np.array(bones["shin_" + nm].matrix_world)
            hx = plan_hip[f - 1] + np.array((math.sin(plan_yaw[f - 1]), -math.cos(plan_yaw[f - 1]), 0)) * gait.HIP_HW * sd
            hip_gap = max(hip_gap, (float(np.linalg.norm(th @ (0, .068, .46, 1) - (*hx, 1))), f"{nm} f{f}"))
            knee_gap = max(knee_gap, (float(np.linalg.norm(th @ (0, .068, 0, 1) - sh @ (0, .050, .52, 1))), f"{nm} f{f}"))
        for i, o in enumerate(rims):
            m = np.array(o.matrix_world)
            hubs[f - fa, i], axes[f - fa, i], spins[f - fa, i] = m[:3, 3], m[:3, 1], o.rotation_euler[1]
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
        for o, u in umb:
            w, t = u.matrix_world.translation, None
            for n, tr, lo, hi in T_:
                if lo[0] - .7 < w.x < hi[0] + .7 and lo[1] - .7 < w.y < hi[1] + .7 and lo[2] < w.z + .4 and hi[2] > w.z - .3:
                    t = t or bvh_moving(u, u.matrix_world)
                    if t.overlap(tr):
                        hit_.add((u.name, n))
            sway += 1
        swing_ = W.DOOR["open_start"] - 1 <= f <= W.DOOR["open_peak"] + 22 or W.DOOR["close_start"] - 1 <= f <= W.DOOR["close_end"] + 12
        # the leaf is met wherever and whenever the legs are near it: a box test on every frame of the film
        # decides, never a list of frames
        lb = [(np.array(o.evaluated_get(dg).matrix_world) @ np.c_[np.array(o.evaluated_get(dg).bound_box), np.ones(8)].T)[:3] for o in trousers + boots]
        llo, lhi = np.min([q.min(1) for q in lb], 0) - .06, np.max([q.max(1) for q in lb], 0) + .06
        D_ = []
        for d in door_:
            q = (np.array(d.matrix_world) @ dbox[d.name])[:3]
            if swing_ or ((q.min(1) < lhi).all() and (q.max(1) > llo).all()):
                D_.append((d.name, bvh_moving(d, d.matrix_world)))
        near_door += len(D_)
        in_frame(f)
        door_deg[f - fa] = math.degrees(bpy.data.objects["DOOR_main_hinge"].rotation_euler[2])
        if swing_:
            for n, t in D_:
                for m, tr, lo, hi in F_:
                    if not m.startswith(("HOME_doorframe", "HOME_frontage")) and t.overlap(tr):      # those two on every frame: in_frame()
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
    pack = dict(light_gap=light_gap, near_door=near_door, best=best, b_solid=b_solid, b_can=b_can, b_kerb=b_kerb, tight=tight, worst=worst, axle=axle, yaw=yaw, steer=steer, hip_gap=hip_gap, knee_gap=knee_gap, jump=jump, legs=legs, snap=snap,
                boot_pos=boot_pos, hit=hit_, leg_hit=leg_hit, door_hit=door_hit, door_leg=door_leg, cars=[o.name for o in cars],
                hubs=hubs, axes=axes, spins=spins, radii=radii, wheels=[o.name for o in rims], mailboxes=boxes, door_deg=door_deg, door_tests=door_tests, door_fit=fits,
                sway=sway, counts=dict(vehicles=len(veh), parked_scooters=int((kind == "parked").sum()), pedestrians=len(ppl), umbrellas=len(can)), label={k: LABEL[k] for k in RULE}, rule=RULE,
                base={o.name: (wheels[o.name][0].matrix_basis.translation.x - wheels[o.name][2].matrix_basis.translation.x) if wheels[o.name][0] else None for o in cars})
    return pack


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    r = run(int(a[0]), int(a[1]))
    with open(a[2], "wb") as f:
        pickle.dump(r, f)
