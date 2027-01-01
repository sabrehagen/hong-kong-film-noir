"""Rain, splashes, hawker steam, exhaust and street haze (all real geometry or
Cycles volumes; nothing is faked in post)."""
import json, math, random
import bpy
import numpy as np
from core import drive, fluid, kit, water, world as W
from core.geo import Geo, Rx, Ry, Rz, S, T, key, fcurves
from mathutils import Matrix, Vector
from core.mats import M
from core.nt import NT
from modules import canopy
from modules.vehicles import drive_root

SLANT = (.0262, -.0112)                                       # wind: dx, dy per metre fallen; a degree and a half off plumb
FALL = (43, 47, 53, 59, 67, 73, 83, 97)                        # frames each size of drop takes from the top of the box to the street: coprime, so the pattern never comes round again
TOP, BOT = 13.0, -.1
SHUTTER = W.SHUTTER / W.FPS                                   # seconds the picture is exposed: a drop is drawn as long as it flies in that time
BODY = 1.16                                                   # how much stouter a streak of that length is than one drawn for a sixtieth of a second
DOWN = np.array((*SLANT, -1.0)) / math.sqrt(SLANT[0] ** 2 + SLANT[1] ** 2 + 1)


def dry(x, y, z):
    for (x0, y0), (x1, y1), h in W.DRY:
        if x0 < x < x1 and y0 < y < y1 and z < h:
            return True
    v = x * W.V[0] + y * W.V[1]
    return v < .10 or (x > 2.1 and y < W.WALL_N + .05)


def spindle():
    """One streak, a unit long and round: thickest two thirds down, how far along it a point lies in its UVs."""
    if "LIB_rain_spindle" in bpy.data.objects:
        return bpy.data.objects["LIB_rain_spindle"]
    V = [(0, 0, .5)] + [(math.cos(b) * k, math.sin(b) * k, z) for z, k in ((.16, .8), (-.24, 1.0)) for b in (0, 2.0944, 4.1888)] + [(0, 0, -.5)]
    F = [(0, 1, 2), (0, 2, 3), (0, 3, 1), (7, 5, 4), (7, 6, 5), (7, 4, 6)] + [f for i in range(3) for f in ((1 + i, 4 + i, 4 + (i + 1) % 3), (1 + i, 4 + (i + 1) % 3, 1 + (i + 1) % 3))]
    me = bpy.data.meshes.new("rain_spindle")
    me.from_pydata(V, [], F)
    me.materials.append(M("rain"))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    t = np.array((0, .34, .34, .34, .74, .74, .74, 1.0))[np.array(F).ravel()]
    me.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.stack([t, 0 * t], 1).astype(np.float32).ravel()); me.update()
    return bpy.data.objects.new("LIB_rain_spindle", me)


def streak_tree(name):
    """An empty geometry tree for points with a `size` (radius, radius, length), and what turns a spindle to lie along the fall at any roll."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput").outputs, k.n("NodeGroupOutput")
    size = k.n("GeometryNodeInputNamedAttribute", {"Name": "size"}, data_type="FLOAT_VECTOR").outputs[0]
    spin = k.n("FunctionNodeRandomValue", {"Min": 0.0, "Max": 6.2832, "ID": k.n("GeometryNodeInputIndex").outputs[0]}, data_type="FLOAT").outputs[0]
    aim = Vector(-DOWN).to_track_quat("Z", "Y").to_euler()
    lie = k.n("FunctionNodeRotateRotation", {0: k.n("FunctionNodeAxisAngleToRotation", {"Axis": (0, 0, 1), "Angle": spin}).outputs[0], 1: k.n("FunctionNodeEulerToRotation", {0: tuple(aim)}).outputs[0]}, rotation_space="GLOBAL").outputs[0]
    return ng, k, gi, go, size, lie, k.n("GeometryNodeObjectInfo", {"Object": spindle()}).outputs["Geometry"]


def streak_nodes():
    ng = bpy.data.node_groups.get("GN_RainStreaks")
    if ng is None:
        ng, k, gi, go, size, lie, one = streak_tree("GN_RainStreaks")
        k.set(go.inputs[0], k.n("GeometryNodeInstanceOnPoints", {"Points": gi["Geometry"], "Instance": one, "Rotation": lie, "Scale": size}).outputs[0])      # 350,000 instances of one spindle: nothing is ever written out as triangles
    return ng


def streaks(name, coll, n, box, seed, wmin, wmax, off_lens=1.15):
    """Rain in a box: eight sizes of drop, each falling at its own terminal speed (4 to 9 m/s) and drawn as long as it
    falls while the shutter is open (SHUTTER, 1/83 s: 5 to 11 cm), like every other drop in the picture. Drawn for a sixtieth, as up to R26, the near ones ran down the windscreen of KF 3627 like threads. What a streak loses in length it gains in
    breadth (BODY), so as much light hangs in the air as before. The length is in the mesh, so the renderer adds no blur of its own."""
    path = np.array([k[1:3] for k in W.CAM])                 # keep streaks off the lens: nothing closer than an arm-free metre
    path = np.concatenate([path[:-1] + (path[1:] - path[:-1]) * t for t in np.linspace(0, 1, 8)])
    H, tree = TOP - BOT, streak_nodes()
    for q, T_ in enumerate(FALL):
        r = np.random.default_rng(seed * 100 + q)
        (x0, x1), (y0, y1) = box
        m = n // len(FALL)
        p = np.stack([r.uniform(x0, x1, m), r.uniform(y0, y1, m), r.uniform(BOT, TOP, m)], 1)
        v = p[:, 0] * W.V[0] + p[:, 1] * W.V[1]
        p = p[~((v < .10) | ((p[:, 0] > 2.1) & (p[:, 1] < W.WALL_N + .05)))]
        base = p[:, :2] + np.outer(p[:, 2] - 1.65, SLANT)
        near = np.sqrt(((base[:, None] - path[None]) ** 2).sum(-1)).min(1)
        out_ = p[:, 0] * W.V[0] + p[:, 1] * W.V[1]            # in front of the door he walks through a curtain of it: there it may come closer
        p = p[near > np.where((out_ < 2.6) & (np.abs(p[:, 0]) < 2.2), .55, off_lens)]
        m = len(p)
        speed = H / T_ * W.FPS
        L = speed * SHUTTER * r.uniform(.92, 1.08, m)
        w = BODY * r.uniform(wmin, wmax, m) * (.70 + .60 * (speed - 4.0) / 5.1)      # bigger drops fall faster
        me = bpy.data.meshes.new(f"{name}_{T_}")              # only the drops' places are stored; the streaks are made from them when they are needed
        me.vertices.add(m)
        me.vertices.foreach_set("co", p.astype(np.float32).ravel())
        me.attributes.new("size", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([w, w, L], 1).astype(np.float32).ravel())
        me.materials.append(M("rain"))
        me.update()
        for k in (0, 1):                                     # two stacked copies wrap seamlessly
            o = bpy.data.objects.new(f"{name}_{T_}_{k}", me)
            coll.objects.link(o)
            md = o.modifiers.new("Streaks", "NODES"); md.node_group, md.show_viewport = tree, False      # only the renderer sees the streaks: a visibility ray would have to walk through all of them
            off = lambda t: (SLANT[0] * H * t, SLANT[1] * H * t, -H * t)
            key(o, "location", [(.5, off(k - 1)), (.5 + T_, off(k))], "LINEAR")
            for fc in fcurves(o.animation_data):
                fc.modifiers.new("CYCLES")
            o.cycles.use_motion_blur = False
            o.visible_shadow = o.visible_diffuse = False


SKY = dict(n=90000, box=((-6, 8), (5.0, 13.6)), bot=8.2, top=15.4, fade=1.0, w=(.0011, .0018))      # upper-canyon rain above the shopfronts, filling the open sky slot cleanly
LAMPS = ((.4, 9.95, 9.4, 3.8), (-1.55, 11.42, 7.35, 2.4))      # world-space (x, y, z, radius) around the street lamp and pawn spot: thin drops inside their immediate glare sphere so none renders as a white snowblob


def sky_rain(coll, seed=9):
    """Upper-canyon rain above z = 7.2 m: 100 % physical world-space band (zero camera/frame coupling). Every drop falls at its own terminal speed (4.2 to 8.2 m/s), wraps seamlessly through the
    upper air, and thins smoothly at its top/bottom edges and within the immediate glare sphere of the two overhead lamps."""
    r, n = np.random.default_rng(seed), SKY["n"]
    (x0, x1), (y0, y1) = SKY["box"]
    x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n)
    lo, hi_ = SKY["bot"], SKY["top"]
    z, v = r.uniform(lo, hi_, n), r.uniform(4.2, 8.2, n)      # m/s
    w = BODY * r.uniform(*SKY["w"], n) * (.70 + .60 * (v - 4.0) / 5.1)
    me = bpy.data.meshes.new("RAIN_sky")
    me.vertices.add(n); me.vertices.foreach_set("co", np.stack([x, y, z], 1).astype(np.float32).ravel())
    me.attributes.new("size", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack([w, w, v * SHUTTER * r.uniform(.92, 1.08, n)], 1).astype(np.float32).ravel())
    me.attributes.new("fall", "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    me.materials.append(M("spray_streak")); me.update()
    ng, k, gi, go, size, lie, one = streak_tree("GN_RainSky")
    vm = lambda op, a, b: k.n("ShaderNodeVectorMath", {0: a, **({1: b} if b is not None else {})}, operation=op).outputs[1 if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else 0]
    fall = k.n("GeometryNodeInputNamedAttribute", {"Name": "fall"}, data_type="FLOAT").outputs[0]
    at = k.n("GeometryNodeInputPosition").outputs[0]
    px, py, pz = k.xyz(at)
    H, t = hi_ - lo, k.m("DIVIDE", k.n("GeometryNodeInputSceneTime").outputs["Frame"], float(W.FPS))
    z_ = k.add(lo, k.mul(H, k.m("FRACT", k.m("DIVIDE", k.sub(k.sub(pz, lo), k.mul(fall, t)), H))))
    gone = k.sub(hi_, z_)                                     # metres fallen since entering the upper layer
    pts = k.n("GeometryNodeSetPosition", {"Geometry": gi["Geometry"], "Position": k.comb(k.add(px, k.mul(gone, SLANT[0])), k.add(py, k.mul(gone, SLANT[1])), z_)}).outputs[0]
    thin = k.mul(k.step(k.sub(pz, lo), 0.0, SKY["fade"]), k.step(k.sub(hi_, pz), 0.0, SKY["fade"]))
    for lx, ly, lz, reach in LAMPS:
        d = vm("DISTANCE", at, (lx, ly, lz))
        thin = k.mul(thin, k.step(d, reach * .35, reach))
    sx, _, sl = k.xyz(size)
    ins = k.n("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": one, "Rotation": lie, "Scale": k.comb(k.mul(sx, thin), k.mul(sx, thin), sl)}).outputs[0]
    k.set(go.inputs[0], k.n("GeometryNodeSetMaterial", {"Geometry": ins, "Material": M("spray_streak")}).outputs[0])
    o = bpy.data.objects.new("RAIN_sky", me); coll.objects.link(o)
    md = o.modifiers.new("Streaks", "NODES"); md.node_group, md.show_viewport = ng, False
    o.cycles.use_motion_blur = False
    o.visible_shadow = o.visible_diffuse = False


HOP = dict(sets=6, up=8, period=24, depth=.115)                 # splash beads: scatters taking turns, frames in the air, frames per turn, depth they wait at


def splashes(coll, n=5200):
    """Rain hitting the street: every impact throws up two or three beads that leave the water, slow, and fall back in.
    Six scatters follow each other four frames apart; each waits under the surface between turns and shifts sideways there,
    so nothing ever appears, vanishes or slides in view (checks/audit.py reads the keys back)."""
    path = np.array([k[1:3] for k in W.CAM])
    path = np.concatenate([path[:-1] + (path[1:] - path[:-1]) * t for t in np.linspace(0, 1, 8)])
    ng = bpy.data.node_groups.new("GN_SplashBeads", "GeometryNodeTree")      # only the places and sizes are stored; every bead is an instance of one
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    q_ = NT(ng)
    bead = q_.n("GeometryNodeSetMaterial", {"Geometry": q_.n("GeometryNodeSetShadeSmooth", {0: q_.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 1}).outputs[0]}).outputs[0], "Material": M("splash")}).outputs[0]
    size = q_.n("GeometryNodeInputNamedAttribute", {"Name": "size"}, data_type="FLOAT").outputs[0]
    q_.set(q_.n("NodeGroupOutput").inputs[0], q_.n("GeometryNodeInstanceOnPoints", {"Points": q_.n("NodeGroupInput").outputs["Geometry"], "Instance": bead, "Scale": q_.comb(size, size, q_.mul(size, 1.25))}).outputs[0])
    for s in range(HOP["sets"]):
        r = np.random.default_rng(500 + s)
        p = np.stack([r.uniform(-11, 16, n), r.uniform(-1.6, 12.6, n)], 1)
        p = p[[not dry(x, y, .3) for x, y in p]]
        p = p[np.sqrt(((p[:, None] - path[None]) ** 2).sum(-1)).min(1) > .55]
        stance_pad = (np.abs(p[:, 0] - W.STANCE[0]) < 1.42) & (p[:, 1] > W.STANCE[1] - .60) & (p[:, 1] < W.STANCE[1] + 1.32)
        p = p[(np.hypot(p[:, 0] - W.STANCE[0], p[:, 1] - W.STANCE[1]) > 1.45) & ~stance_pad]      # quiet pad around his kerbside stance where ripples tell the rain, while leaving the carriageway splashes live
        q = np.repeat(p, 3, 0) + r.normal(0, .016, (len(p) * 3, 2))
        z0 = W.ground(q[:, 0], q[:, 1])
        k = r.choice((.0012, .0016, .0021, .0027), len(q))
        c = np.column_stack([q, z0 + .001 + np.minimum(r.exponential(.020, len(q)), .090)])
        me = bpy.data.meshes.new(f"SPRAY_splash_{s}")
        me.vertices.add(len(c)); me.vertices.foreach_set("co", c.astype(np.float32).ravel())
        me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
        me.materials.append(M("splash")); me.update()
        o = bpy.data.objects.new(f"SPRAY_splash_{s}", me)
        coll.objects.link(o)
        md = o.modifiers.new("Beads", "NODES"); md.node_group, md.show_viewport = ng, False
        o.visible_shadow = o.visible_diffuse = False
        up, per, dz = HOP["up"], HOP["period"], HOP["depth"]
        t0, K, xy = 1 + s * per // HOP["sets"] - per, [], np.zeros(2)
        while t0 < W.FRAMES + per:
            for a in np.linspace(-1, 1, up + 1):              # a parabola in time: fast off the water, slow at the top
                K.append((t0 + (a + 1) * up / 2, (*xy, -dz * a * a)))
            xy = r.uniform(-.14, .14, 2)
            K += [(t0 + up + 3, (*K[-1][1][:2], -dz)), (t0 + per - 3, (*xy, -dz))]
            t0 += per
        key(o, "location", K, "LINEAR")


def volume(coll, name, mat, c, s):
    g = Geo()
    g.box((0, 0, 0), s, M(mat))
    o = g.obj(name, coll, T(*c))
    o.visible_shadow = True
    return o


def rig_root(coll, name, car):
    """Empty riding on a car's track, for spray and exhaust."""
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    drive_root(root, car, .033)
    return root


def adopt(root, kids):
    for o in kids:
        b = o.matrix_world.copy(); o.parent = root; o.matrix_basis = b


SPAN = 16                                                     # frames a drop can stay up: the slot every point of a spray comes back to
TYRE, KICK = .326, .34                                        # radius of a cab's tyre (the buses' are a third larger: near enough at their distance), and the share of the water that is carried up its tread before it is thrown
ONSET = .55                                                   # m/s at which a tyre begins to throw water: below it (checks/audit.py rolls one at .50) the film only parts and closes behind it
FULL = 1.6                                                    # m/s up to which it is at a trot: the sheet does not stand out to the side yet, it is swept back along the car in a low fan
BRISK, CRUISE = .82, .30                                      # m/s from which on it breaks up all the water it stands in, and the share of its drops (WAKES) in the air once the car is well under way and leaves them behind. Shot 01 looks at a wheel that does 1.1 m/s through 22 mm: that is where the splash is thickest
FINGERS, FAT = 12, .50                                        # fingers a sheet tears into every half frame, and the share of whole drops, big enough to be seen one by one
JETS = 5, 2.0                                                 # at a trot it holds together longer: jets thrown side by side, and the frames each lasts
TROT = .16                                                    # the share of them that flies at a trot: few enough to see every one
WAKE, LAG = .62, 24                                           # the share of the drops thrown up where the hole in the water falls shut behind the tyre, and the frames that takes at the longest


def spray_nodes():
    """Water thrown by one wheel, worked out drop by drop on the frame it is asked for.

    The object's mesh is the wheel's own path: one vertex a frame at the tyre's contact, with its velocity and how deep it stands in
    water. Every point of the spray owns a slot of SPAN frames that starts at its own moment, evenly spread, so the number in the air
    never pulses. In each slot it is thrown once, from where the wheel was at that moment or a little before (its wake), sideways, up and back or off the back of the tread,
    never faster than the wheel was turning, and then only gravity has it. The street is still: the car leaves its spray behind."""
    ng = bpy.data.node_groups.new("GN_WheelSpray", "GeometryNodeTree")
    for nm, io, ty, dv in (("Geometry", "INPUT", "NodeSocketGeometry", None), ("Drops", "INPUT", "NodeSocketInt", 1000), ("Side", "INPUT", "NodeSocketFloat", 1.0), ("Seed", "INPUT", "NodeSocketInt", 0), ("Material", "INPUT", "NodeSocketMaterial", None),
                           ("Geometry", "OUTPUT", "NodeSocketGeometry", None)):
        q = ng.interface.new_socket(nm, in_out=io, socket_type=ty)
        if dv is not None:
            q.default_value = dv
    k = NT(ng)
    gi, go = k.n("NodeGroupInput").outputs, k.n("NodeGroupOutput")
    fm = lambda op, a, b=None, c=None: k.m(op, a, b, c)
    vm = lambda op, a, b=None, s=None: k.n("ShaderNodeVectorMath", {0: a, **({1: b} if b is not None else {}), **({"Scale": s} if s is not None else {})}, operation=op)
    idx = k.n("GeometryNodeInputIndex").outputs[0]
    fr = k.n("GeometryNodeInputSceneTime").outputs["Frame"]
    u = fm("ADD", fr, fm("MULTIPLY", fm("FRACT", fm("MULTIPLY", idx, .6180339887)), SPAN))
    slot = fm("FLOOR", fm("DIVIDE", u, SPAN))
    age = fm("SUBTRACT", u, fm("MULTIPLY", slot, SPAN))       # frames since it was thrown
    uid = fm("ADD", idx, fm("MULTIPLY", slot, 7919.0))
    n_ = [0]
    def rnd(a, b, who=None):
        n_[0] += 1
        q = k.n("FunctionNodeRandomValue", {"Min": a, "Max": b}, data_type="FLOAT")
        k.set(q.inputs["ID"], uid if who is None else who); k.set(q.inputs["Seed"], fm("ADD", gi["Seed"], n_[0] * 131.0))
        return q.outputs[0]
    # a sheet of water does not fall to pieces evenly: it tears into fingers, and each finger into a string of drops. What leaves the tyre within half a frame belongs to one of FINGERS and flies the same way, only slower or faster
    hand = fm("ADD", fm("MULTIPLY", slot, 7919.0), fm("ADD", fm("MULTIPLY", fm("FLOOR", fm("MULTIPLY", fm("FRACT", fm("MULTIPLY", idx, .6180339887)), SPAN * 2.0)), 97.0), fm("MODULO", idx, float(FINGERS))))
    jet = fm("ADD", fm("MULTIPLY", slot, 7919.0), fm("ADD", fm("MULTIPLY", fm("FLOOR", fm("MULTIPLY", fm("FRACT", fm("MULTIPLY", idx, .6180339887)), SPAN / JETS[1])), 97.0), fm("MODULO", idx, float(JETS[0]))))
    thrown = fm("SUBTRACT", fm("SUBTRACT", fr, age), 1.0)     # index into the path
    def at(nm, ty="FLOAT_VECTOR", born=None):                 # the path between two frames
        src = k.n("GeometryNodeInputPosition").outputs[0] if nm is None else k.n("GeometryNodeInputNamedAttribute", {"Name": nm}, data_type=ty).outputs[0]
        lo = fm("FLOOR", born)
        s = [k.n("GeometryNodeSampleIndex", {"Geometry": gi["Geometry"], "Value": src, "Index": q}, data_type=ty, clamp=True).outputs[0] for q in (lo, fm("ADD", lo, 1.0))]
        w = fm("SUBTRACT", born, lo)
        return k.lerp(w, *s) if ty == "FLOAT" else k.n("ShaderNodeMix", {0: w, 4: s[0], 5: s[1]}, data_type="VECTOR").outputs[1]
    slow = k.sub(1.0, k.step(vm("LENGTH", at("vel", born=thrown)).outputs["Value"], ONSET, FULL + .6))      # at a trot the hole closes at the heels of the tyre: the fan is seated there and frays out towards the rear wheel
    hand = k.lerp(fm("GREATER_THAN", slow, .5), hand, jet)    # settled the moment it is thrown, so no drop changes its jet in the air
    wake = fm("LESS_THAN", rnd(0, 1), k.lerp(slow, WAKE, .42))      # it is thrown where the wheel was a moment ago, and with no more than the wheel had then
    late = k.mul(wake, fm("POWER", rnd(0, 1), k.lerp(slow, 1.6, 3.2)))      # 0 under the tyre, 1 at the end of its wake
    born = fm("SUBTRACT", thrown, k.mul(late, float(LAG)))
    p0, vel, deep = at(None, born=born), at("vel", born=born), at("deep", "FLOAT", born)
    v = vm("LENGTH", vel).outputs["Value"]
    fwd = vm("NORMALIZE", vel).outputs[0]
    fx, fy, _ = k.xyz(fwd)
    out_ = vm("SCALE", k.comb(fm("MULTIPLY", fy, -1.0), fx, 0.0), s=gi["Side"]).outputs[0]
    trot = k.sub(1.0, k.step(v, ONSET, FULL + .6))            # 1 at a crawl, 0 once the car is under way
    sheet = fm("LESS_THAN", rnd(0, 1), k.lerp(trot, .55, .84))      # most of it leaves the tread as one leaning sheet, the rest splashes anyhow
    az = fm("RADIANS", k.lerp(sheet, k.sub(rnd(-75, 60), k.mul(trot, 20.0)), k.add(rnd(-3, 3), k.lerp(trot, rnd(-38, 16, hand), k.add(rnd(-84, -40, hand), rnd(0, 46, hand))))))      # at a trot the sheet is swept back along the car: it opens from the foot of the tyre towards the rear wheel
    el = fm("RADIANS", k.lerp(sheet, rnd(8, 74), fm("ADD", k.lerp(k.step(deep, .006, .018), 40.0, k.lerp(trot, 60.0, 50.0)), fm("ADD", rnd(-3, 3), fm("ADD", rnd(-10, 10, hand), rnd(-10, 10, hand))))))
    fat = k.mul(fm("LESS_THAN", rnd(0, 1), FAT), k.lerp(trot, 1.0, .80))      # a whole drop: it carries a lamp, and it flies furthest
    sp = fm("MULTIPLY", v, k.mul(k.lerp(sheet, fm("POWER", rnd(.0, 1), .8), k.lerp(fat, k.mul(rnd(.74, .99), k.lerp(trot, 1.0, rnd(.70, 1, hand))), rnd(.80, .99))), k.sub(1.0, k.mul(late, k.lerp(trot, .55, .30)))))
    sp = fm("MINIMUM", sp, 2.6)
    lat, upv = fm("MULTIPLY", sp, fm("COSINE", el)), fm("MULTIPLY", sp, fm("SINE", el))
    ex = vm("ADD", vm("SCALE", out_, s=fm("MULTIPLY", lat, fm("COSINE", az))).outputs[0], vm("SCALE", fwd, s=fm("MULTIPLY", lat, fm("SINE", az))).outputs[0]).outputs[0]
    fray = k.mul(k.mul(rnd(0, 1), rnd(0, 1)), rnd(.4, 1))     # the sheet tears before it lets go of its drops: most of them near the tyre, fewer and fewer up to a hand and a half out, so the fan has no edge
    foot = vm("ADD", vm("SCALE", fwd, s=k.sub(k.mul(k.lerp(sheet, fm("ADD", rnd(-.13, .08), rnd(-.11, .06)), fm("ADD", rnd(-.13, .08, hand), rnd(-.11, .06, hand))), k.lerp(trot, 1.0, .30)), k.mul(trot, .08))).outputs[0], vm("SCALE", out_, s=k.add(k.lerp(trot, k.lerp(sheet, rnd(-.02, .05), rnd(-.02, .05, hand)), rnd(-.015, .045)), k.mul(fray, k.lerp(trot, .30, .05)))).outputs[0]).outputs[0]
    # and some of it rides up on the tread and lets go behind the wheel: at angle a past the contact a point of the tyre is R (1 - cos a) off the road and moves with v (1 - cos a) forwards, v sin a upwards
    a_, kick, wide = fm("RADIANS", fm("ADD", 6.0, k.mul(fm("MULTIPLY", fm("POWER", rnd(0, 1), k.lerp(trot, 1.5, 1.35)), 35.0), k.lerp(trot, 1.0, 1.5)))), k.mul(fm("LESS_THAN", rnd(0, 1), k.lerp(trot, KICK, .66)), k.sub(1.0, wake)), rnd(-1, 1)
    ca, sa, vt = fm("SUBTRACT", 1.0, fm("COSINE", a_)), fm("SINE", a_), fm("MINIMUM", v, 3.0)
    pick = lambda q, w: k.n("ShaderNodeMix", {0: kick, 4: q, 5: w}, data_type="VECTOR").outputs[1]
    ex = pick(ex, vm("ADD", vm("SCALE", fwd, s=fm("MULTIPLY", vt, ca)).outputs[0], vm("SCALE", out_, s=fm("MULTIPLY", vt, fm("MULTIPLY", wide, .14))).outputs[0]).outputs[0])
    foot = pick(foot, vm("ADD", vm("ADD", vm("SCALE", fwd, s=fm("MULTIPLY", sa, -TYRE)).outputs[0], vm("SCALE", out_, s=fm("SUBTRACT", fm("MULTIPLY", wide, .085), .085)).outputs[0]).outputs[0], k.comb(0.0, 0.0, fm("MULTIPLY", ca, TYRE))).outputs[0])
    upv = k.lerp(kick, upv, fm("MULTIPLY", vt, sa))
    t = fm("DIVIDE", age, float(W.FPS))
    zv = fm("SUBTRACT", upv, fm("MULTIPLY", t, 9.81))
    now = vm("ADD", ex, k.comb(0.0, 0.0, zv)).outputs[0]
    rise = fm("SUBTRACT", fm("MULTIPLY", upv, t), fm("MULTIPLY", fm("MULTIPLY", t, t), 4.905))
    pos = vm("ADD", vm("ADD", p0, foot).outputs[0], vm("ADD", vm("SCALE", ex, s=t).outputs[0], k.comb(0.0, 0.0, fm("ADD", rise, k.add(.004, k.mul(k.mul(rnd(0, .010), trot), k.sub(1.0, kick)))))).outputs[0]).outputs[0]      # (the water stands up a finger's breadth against the tyre before it lets go)
    much = fm("MULTIPLY", k.mul(k.step(v, ONSET, BRISK), k.lerp(k.step(v, FULL, FULL * 2), 1.0, CRUISE)), k.step(deep, -.001, .014, .16, 1.0))      # nothing at walking pace; a wet road gives a little, a pool all it has
    much = fm("MULTIPLY", much, k.lerp(trot, 1.0, k.mul(k.lerp(kick, .42, 1.0), TROT)))      # so many more would stand one before the other at a trot that none could be told from the next, and a fan of water would be a puff of flour
    much = fm("MULTIPLY", much, fm("GREATER_THAN", born, -.5))      # nothing is thrown before the film begins
    alive = k.n("FunctionNodeBooleanMath", {0: fm("LESS_THAN", rnd(0, 1), much), 1: fm("GREATER_THAN", fm("ADD", rise, k.mul(kick, k.mul(ca, TYRE))), -.004)}, operation="AND").outputs[0]
    pts = k.n("GeometryNodePoints", {"Count": gi["Drops"], "Position": pos}).outputs[0]
    L = fm("ADD", fm("MULTIPLY", vm("LENGTH", now).outputs["Value"], SHUTTER), .0009)      # drawn as long as it flies while the shutter is open
    size = k.mul(k.mul(fm("ADD", .0006, fm("MULTIPLY", fm("POWER", rnd(0, 1), 3.2), .0026)), k.lerp(trot, 1.0, .86)), k.lerp(k.mul(fray, k.sub(1.0, kick)), 1.0, .45))      # radius: a fine one, finer at a trot, finest where the fan frays out
    size = k.mul(k.lerp(fat, size, rnd(.0022, .0050)), fm("SUBTRACT", 1.0, fm("MULTIPLY", age, .035)))
    rot = k.n("FunctionNodeAlignRotationToVector", {"Vector": now}, axis="Z").outputs[0]
    bead = k.n("GeometryNodeSetMaterial", {"Geometry": k.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 1}).outputs[0], "Material": gi["Material"]}).outputs[0]
    ins = k.n("GeometryNodeInstanceOnPoints", {"Points": pts, "Selection": alive, "Instance": bead, "Rotation": rot, "Scale": k.comb(size, size, fm("MULTIPLY", L, .5))}).outputs[0]
    k.set(go.inputs[0], ins)                                  # drops stay instances of one bead
    return ng


LINGER = 45                                                   # frames a puff of mist can be told from the haze
PUFFS, CELL = 6000, .024                                      # puffs a wheel, and the grid they are laid in, metres: a fan as low as a hand needs finer cells than a cloud behind a bus
RISE, PUFF = .38, 1.9                                         # at a trot: how steeply the haze goes up against how it would at speed, and how briskly it leaves the tyre
FINE, BANK = .07, 2.5                                         # how much of it there is at a trot: a breath behind the tyre and no more, or what flies there is a ball of wool and not water; and how much more than that hangs behind a wheel under way


def mist_nodes():
    """Mist beaten up by one wheel, as a fog that belongs to the street and not to the car. Puffs leave the tyre where it was at that moment, are braked by the
    air in a fifth of a second, are drawn along by the wake for a while, curl, rise a little and thin out; every frame they are rasterised into a grid of fine
    cells laid only where they are. Same slots as the drops of spray_nodes(): evenly spread births, so it never pulses."""
    ng = bpy.data.node_groups.new("GN_WheelMist", "GeometryNodeTree")
    for nm, io, ty, dv in (("Geometry", "INPUT", "NodeSocketGeometry", None), ("Puffs", "INPUT", "NodeSocketInt", 2400), ("Side", "INPUT", "NodeSocketFloat", 1.0), ("Seed", "INPUT", "NodeSocketInt", 0), ("Geometry", "OUTPUT", "NodeSocketGeometry", None)):
        q = ng.interface.new_socket(nm, in_out=io, socket_type=ty)
        if dv is not None:
            q.default_value = dv
    k = NT(ng)
    gi, go = k.n("NodeGroupInput").outputs, k.n("NodeGroupOutput")
    vm = lambda op, a, b=None, s=None: k.n("ShaderNodeVectorMath", {0: a, **({1: b} if b is not None else {}), **({"Scale": s} if s is not None else {})}, operation=op).outputs[1 if op == "LENGTH" else 0]
    idx, fr = k.n("GeometryNodeInputIndex").outputs[0], k.n("GeometryNodeInputSceneTime").outputs["Frame"]
    u = k.add(fr, k.mul(k.m("FRACT", k.mul(idx, .6180339887)), LINGER))
    slot = k.m("FLOOR", k.m("DIVIDE", u, LINGER)); age = k.sub(u, k.mul(slot, LINGER)); born = k.sub(k.sub(fr, age), 1.0)
    uid, n_ = k.add(idx, k.mul(slot, 7919.0)), [0]
    def rnd(a, b):
        n_[0] += 1
        q = k.n("FunctionNodeRandomValue", {"Min": a, "Max": b}, data_type="FLOAT")
        k.set(q.inputs["ID"], uid); k.set(q.inputs["Seed"], k.add(gi["Seed"], n_[0] * 131.0))
        return q.outputs[0]
    def at(nm, ty="FLOAT_VECTOR"):
        src = k.n("GeometryNodeInputPosition").outputs[0] if nm is None else k.n("GeometryNodeInputNamedAttribute", {"Name": nm}, data_type=ty).outputs[0]
        return k.n("GeometryNodeSampleIndex", {"Geometry": gi["Geometry"], "Value": src, "Index": born}, data_type=ty, clamp=True).outputs[0]
    p0, vel, deep = at(None), at("vel"), at("deep", "FLOAT")
    v, fwd = vm("LENGTH", vel), vm("NORMALIZE", vel)
    fx, fy, _ = k.xyz(fwd)
    out_ = vm("SCALE", k.comb(k.mul(fy, -1.0), fx, 0.0), s=gi["Side"])
    t = k.m("DIVIDE", age, float(W.FPS))
    trot = k.step(v, FULL + .6, ONSET)                        # 1 at a crawl, 0 once the car is under way: then it is a low bank that lies along the track of the tyre
    sp = k.mul(k.mul(k.m("MINIMUM", v, 5.0), rnd(.25, .75)), k.lerp(trot, 1.0, PUFF))
    v0 = vm("ADD", vm("ADD", vm("SCALE", out_, s=k.mul(sp, k.mul(rnd(.10, .85), k.lerp(trot, 1.0, .45)))), vm("SCALE", fwd, s=k.mul(sp, k.sub(rnd(-.75, .10), k.mul(trot, .45))))), k.comb(0.0, 0.0, k.mul(k.mul(sp, rnd(.10, .95)), k.lerp(trot, 1.0, RISE))))
    brake = lambda tau: k.mul(k.sub(1.0, k.m("EXPONENT", k.mul(t, -1.0 / tau))), tau)
    drawn = vm("SCALE", vel, s=k.mul(brake(.45), k.lerp(trot, .42, .06)))      # the hole behind the car pulls it after
    free = vm("ADD", vm("ADD", vm("SCALE", v0, s=k.lerp(trot, brake(.20), brake(.42))), drawn), k.comb(0.0, 0.0, k.mul(t, k.lerp(trot, .10, .02))))
    foot = vm("ADD", vm("SCALE", fwd, s=rnd(-.22, .02)), vm("ADD", vm("SCALE", out_, s=rnd(-.10, .08)), k.comb(0.0, 0.0, k.mul(rnd(.02, .20), k.lerp(trot, 1.0, .35)))))
    here = vm("ADD", vm("ADD", p0, foot), free)
    curl = k.n("ShaderNodeTexNoise", {"Vector": vm("ADD", here, k.comb(0.0, 0.0, k.mul(fr, -.018))), "Scale": 2.3, "Detail": 3.0, "Roughness": .55}).outputs[1]
    here = vm("ADD", here, vm("SCALE", vm("SUBTRACT", curl, (.5, .5, .5)), s=k.mul(k.m("SQRT", t), k.lerp(trot, 1.15, .50))))
    hx, hy, hz = k.xyz(here)
    here = k.comb(hx, hy, k.m("MAXIMUM", hz, W.ROAD_Z + .02))
    much = k.mul(k.mul(k.m("MAXIMUM", k.step(v, .95, 3.0), k.mul(k.step(v, ONSET, .85, 0.0, FINE), k.step(v, FULL * 2, FULL, BANK, 1.0))), k.step(deep, -.001, .012, .35, 1.0)), k.m("GREATER_THAN", born, -.5))      # and as soon as the tyre throws water at all, a breath of it hangs in the arch
    thick = k.mul(k.mul(k.step(age, .0, 2.5), k.m("EXPONENT", k.mul(t, -2.1))), k.mul(k.step(age, float(LINGER), LINGER * .7), much))
    pts = k.n("GeometryNodePoints", {"Count": gi["Puffs"], "Position": here}).outputs[0]
    pts = k.n("GeometryNodeStoreNamedAttribute", {"Geometry": pts, "Name": "thick", "Value": thick}, data_type="FLOAT", domain="POINT").outputs[0]
    pts = k.n("GeometryNodeSeparateGeometry", {"Geometry": pts, "Selection": k.m("GREATER_THAN", thick, .004)}, domain="POINT").outputs["Selection"]
    ra = k.n("GeometryNodeRasterizePoints", {"Points": pts, "Voxel Size": CELL, "Kernel Type": "Quadratic B-Spline"})
    ra.rasterize_items.new("Fog")
    k.set(ra.inputs["Position"], k.n("GeometryNodeInputPosition").outputs[0]); k.set(ra.inputs["Fog"], k.n("GeometryNodeInputNamedAttribute", {"Name": "thick"}, data_type="FLOAT").outputs[0])
    g = k.n("GeometryNodeGridMean", {"Grid": ra.outputs["Fog"], "Width": 1, "Iterations": 2}, data_type="FLOAT").outputs[0]
    g = k.mul(g, 2600 / PUFFS * (.040 / CELL) ** 3)           # so that it is as dense whatever it is counted in
    off = k.n("GeometryNodeGridDeactivateVoxels", {"Grid": g}, data_type="FLOAT")
    k.set(off.inputs["Selection"], k.m("LESS_THAN", g, .004))
    vol = k.n("GeometryNodeStoreNamedGrid", {"Name": "density", "Grid": off.outputs[0]}, data_type="FLOAT").outputs[0]
    k.set(go.inputs[0], k.n("GeometryNodeSetMaterial", {"Geometry": vol, "Material": M("mist_vdb")}).outputs[0])
    return ng


# vehicle: (tag, drops a wheel, half track to the outer face of the tyre, (axle x, ...), its mist)
WAKES = {"KF3627": ("kf", 45000, .84, (1.40, -1.385), True), "LD7281": ("ld", 30000, .84, (1.40, -1.385), True), "MINIBUS": ("mb", 14000, 1.06, (2.02, -1.86), False), "TX4": ("tx4", 6300, .84, (1.40, -1.385), False),
         "TX7": ("tx7", 6300, .84, (-1.385,), False), "DECKER": ("dd", 9700, 1.30, (2.95, -3.92), False), "TX3": ("tx3", 14000, .84, (1.40, -1.385), False), "TX5": ("tx5", 14000, .84, (1.40, -1.385), False)}


def contact(car, ax, y):
    """World path of one tyre's contact patch, its velocity, and the water it stands in."""
    t = drive.track(car)
    c, s = np.cos(t["h"]), np.sin(t["h"])
    X, Y = t["x"] + c * ax - s * y, t["y"] + s * ax + c * y
    P = np.stack([X, Y, W.road_z(X, Y)], 1)
    V = np.gradient(P, axis=0) * W.FPS
    V[:, 2] = 0
    return P, V, W.depth(X, Y)


def spray(coll):
    ng = spray_nodes()
    ids = {i.name: i.identifier for i in ng.interface.items_tree if i.in_out == "INPUT"}
    n_ = 0
    for car, (tag, drops, half, axles, mist) in WAKES.items():
        for ax in axles:
            for sd in (1, -1):
                n_ += 1
                P, V, deep = contact(car, ax, sd * half)
                me = bpy.data.meshes.new(f"SPRAY_{tag}_{'F' if ax > 0 else 'R'}{'L' if sd > 0 else 'R'}")
                me.vertices.add(W.FRAMES)
                me.vertices.foreach_set("co", P.astype(np.float32).ravel())
                me.attributes.new("vel", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", V.astype(np.float32).ravel())
                me.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", deep.astype(np.float32))
                me.materials.append(M("spray_streak"))
                o = bpy.data.objects.new(me.name, me)
                coll.objects.link(o)
                md = o.modifiers.new("Spray", "NODES"); md.node_group = ng
                q = md.properties.inputs
                getattr(q, ids["Drops"]).value, getattr(q, ids["Side"]).value, getattr(q, ids["Seed"]).value, getattr(q, ids["Material"]).value = drops, float(sd), n_ * 977, M("spray_streak")
                o.cycles.use_motion_blur = False              # the shutter is already in the length of each drop
                o.visible_shadow = o.visible_diffuse = False
    root = rig_root(coll, "SPRAY_rig_ld", "LD7281")
    adopt(root, [plume(coll, "EXHAUST_LD7281", "exhaust", "exhaust_vdb", T(-2.42, .50, .24) @ T(-.98, 0, -.20), 1.0)])
    fog = mist_nodes()
    ids = {i.name: i.identifier for i in fog.interface.items_tree if i.in_out == "INPUT"}
    for car, (tag, _, half, axles, mist) in WAKES.items():    # and the mist, left standing in the street where each tyre threw it
        for ax in axles if mist else ():
            for sd in (1, -1):
                nm = f"{tag}_{'F' if ax > 0 else 'R'}{'L' if sd > 0 else 'R'}"
                o = bpy.data.objects.new("MIST_" + nm, bpy.data.meshes[f"SPRAY_{nm}"].copy())
                o.data.name = "MIST_" + nm
                o.data.materials.clear(); o.data.materials.append(M("mist_vdb"))
                coll.objects.link(o)
                md = o.modifiers.new("Mist", "NODES"); md.node_group = fog
                q = md.properties.inputs
                getattr(q, ids["Puffs"]).value, getattr(q, ids["Side"]).value, getattr(q, ids["Seed"]).value = PUFFS, float(sd), n_ * 977 + (ax > 0) * 31 + (sd > 0) * 7
                o.cycles.use_motion_blur = False


def plume(coll, name, sim, mat, m, k=1.0, start=0):
    """A baked gas simulation (core/fluid.py) playing round and round at matrix m, floor centre at its origin, k times its real size.
    `start` sets the clock forward, so no two plumes from one simulation ever show the same picture."""
    d_ = f"{sim}_{mat}_{start}"
    d = bpy.data.volumes.get(d_)
    if d is None:
        path = fluid.folder(sim)
        with open(f"{path}/meta.json") as h:
            meta = json.load(h)
        d = bpy.data.volumes.new(d_)
        d.filepath = f"{path}/{sim}_0001.vdb"
        d.is_sequence, d.frame_start, d.frame_duration, d.frame_offset, d.sequence_mode = True, 1 - start % meta["frames"], meta["frames"], 0, "REPEAT"      # the clock is set by where the first round starts: an offset would run past the last file
        d.materials.append(M(mat))
        d.render.space, d.render.step_size = "WORLD", .022
    o = bpy.data.objects.new(name, d)
    with open(f"{fluid.folder(sim)}/meta.json") as h:
        g = json.load(h)["origin"]
    M_ = m @ S(k) @ T(*g)
    coll.objects.link(o)
    if max(abs(M_.col[i].xyz.normalized() @ M_.col[j].xyz.normalized()) for i, j in ((0, 1), (0, 2), (1, 2))) > 1e-5:
        rig = bpy.data.objects.get("STEAM_draught")           # an object by itself cannot lean without falling over: a sheared plume hangs from an empty that carries the shear
        if rig is None:
            rig = bpy.data.objects.new("STEAM_draught", None); coll.objects.link(rig)
        o.parent, o.matrix_parent_inverse = rig, M_
    else:
        o.matrix_world = M_
    return o


def billow_nodes():
    """What a cloud does once nothing holds it down. The simulated vapour runs up against a canvas roof and spreads under it in a slab as level as a table: nearly half of all there is. Squeezed or cut, that slab is a shelf in the
    air. Here every grid is read back through a slow heave: the higher the vapour has come the further it is thrown up and down, in lumps half a metre across that climb and turn over, so the slab goes to pieces in domes and
    hollows; then it thins out over the last half metre, sooner here and later there, and ends nowhere in a line. The simulations themselves are not touched (fidelity/simulation_baseline.json)."""
    ng = bpy.data.node_groups.new("GN_Billow", "GeometryNodeTree")
    ng.interface.new_socket("Volume", in_out="INPUT", socket_type="NodeSocketGeometry")
    for nm, d in (("Heave", .60), ("Top", 1.12), ("Thin", .60), ("Gain", 1.0), ("Seed", 0.0), ("Size X", 2.6), ("Size Y", 1.7), ("Size Z", 1.5)):
        ng.interface.new_socket(nm, in_out="INPUT", socket_type="NodeSocketFloat").default_value = d
    for nm, d in (("Across 0", 9.0), ("Over 0", 9.0), ("Keep", 1.0)):
        ng.interface.new_socket(nm, in_out="INPUT", socket_type="NodeSocketFloat").default_value = d
    for nm in ("Across", "Over"):
        ng.interface.new_socket(nm, in_out="INPUT", socket_type="NodeSocketVector")
    ng.interface.new_socket("Volume", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput").outputs, k.n("NodeGroupOutput")
    vol = k.n("GeometryNodeGetNamedGrid", {"Volume": gi["Volume"], "Name": "density", "Remove": True})
    size = k.comb(gi["Size X"], gi["Size Y"], gi["Size Z"])
    cells = k.n("GeometryNodeCubeGridTopology", {"Bounds Min": (0, 0, 0), "Bounds Max": size, "Resolution X": 234, "Resolution Y": 153, "Resolution Z": 135}).outputs[0]      # 11 mm: the shader tears it finer
    p = k.n("GeometryNodeInputPosition").outputs[0]
    x, y, z = k.xyz(p)
    h, t = k.sub(z, .05), k.n("GeometryNodeInputSceneTime").outputs["Seconds"]
    vm = lambda op, a, b: k.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[0]
    def drift(up, side, o):                                   # the place a lump was at a moment ago
        return vm("ADD", p, k.comb(k.add(k.mul(t, side), k.mul(gi["Seed"], o)), k.mul(gi["Seed"], o * .7), k.mul(t, -up)))
    high = k.step(h, .22, .95)
    lump = k.step(k.noise(vm("MULTIPLY", drift(.30, .06, 3.1), (1, 1, .55)), 2.5, 2, .45), .30, .68)      # 0 in a dome, 1 in a hollow
    curl = k.n("ShaderNodeVectorMath", {0: vm("SUBTRACT", k.noise(drift(.42, .05, 5.3), 4.6, 3, .55, color=True), (.5, .5, .5)), "Scale": k.mul(high, .34)}, operation="SCALE").outputs[0]
    at_ = vm("ADD", vm("ADD", p, curl), k.comb(0, 0, k.mul(k.mul(lump, high), gi["Heave"])))
    d = k.n("GeometryNodeSampleGrid", {"Grid": vol.outputs["Grid"], "Position": at_}).outputs[0]
    ragged = k.add(gi["Top"], k.mul(k.sub(k.noise(drift(.36, .05, 7.7), 3.4, 3, .55), .5), .95))      # where it is gone, at this spot
    thin = k.step(h, ragged, k.sub(ragged, gi["Thin"]))
    rim = None                                                # nor does it show the walls of the box it was simulated in
    for v, s_ in ((x, gi["Size X"]), (y, gi["Size Y"])):
        q = k.step(k.add(k.m("MINIMUM", v, k.sub(s_, v)), k.mul(k.sub(k.noise(drift(.3, .0, 9.1), 3.0, 2), .5), .20)), .02, .30)
        rim = q if rim is None else k.mul(rim, q)
    dot = lambda a, b: k.n("ShaderNodeVectorMath", {0: a, 1: b}, operation="DOT_PRODUCT").outputs["Value"]
    u, v = k.add(dot(p, gi["Across"]), gi["Across 0"]), k.add(dot(p, gi["Over"]), gi["Over 0"])      # metres past the line from a face to the lens, to its side and above it: there the draught he works in keeps it thin
    off = k.add(k.m("SQRT", k.add(k.mul(u, u), k.mul(v, v))), k.mul(k.sub(k.noise(drift(.32, .05, 4.3), 5.0, 3, .55), .5), .22))
    d = k.mul(k.mul(k.mul(k.mul(d, thin), rim), gi["Gain"]), k.lerp(k.step(off, .10, .36), gi["Keep"], 1.0))
    f = ng.nodes.new("GeometryNodeFieldToGrid")
    f.grid_items.clear(); f.grid_items.new("FLOAT", "density")
    k.set(f.inputs[0], cells); k.set(f.inputs[1], d)
    lean = k.n("GeometryNodeGridDeactivateVoxels", {"Grid": f.outputs[0]})
    k.set(lean.inputs["Selection"], k.m("LESS_THAN", d, .006))
    k.set(go.inputs[0], k.n("GeometryNodeStoreNamedGrid", {"Volume": vol.outputs["Volume"], "Name": "density", "Grid": lean.outputs[0]}).outputs[0])
    return ng


def lifting(o, heave=.60, top=1.12, thin=.60, gain=1.0, face=None, keep=.2):
    """Let the plume `o` rise like a cloud (billow_nodes). `heave`: how far its slab is thrown about; `top`: where the last of it is gone, `thin`: over what height it goes (all in metres of the simulation).
    `face` = (a point, the way from it to the lens): along that line only `keep` of the vapour is left, so whoever stands behind it can be recognised."""
    md = o.modifiers.new("Billow", "NODES"); md.node_group = bpy.data.node_groups.get("GN_Billow") or billow_nodes()
    md.show_viewport = False                                  # only for the picture: whoever walks through the film to look for collisions need not work it out 1,800 times
    ids = {i.name: i.identifier for i in md.node_group.interface.items_tree if i.in_out == "INPUT"}
    n = sum(ord(c) * (i + 3) for i, c in enumerate(o.name)) % 97
    for nm, v in (("Heave", heave), ("Top", top), ("Thin", thin), ("Gain", gain), ("Seed", float(n))):
        getattr(md.properties.inputs, ids[nm]).value = v
    if face:
        at, d = Vector(face[0]), Vector(face[1]).normalized(); X = o.matrix_parent_inverse @ o.matrix_basis      # (the empty a sheared one hangs from stands at the origin)
        a = d.cross(Vector((0, 0, 1))).normalized(); b = a.cross(d) * .82
        for nm, q in (("Across", a), ("Over", b)):
            getattr(md.properties.inputs, ids[nm]).value = tuple(X.to_3x3().transposed() @ q); getattr(md.properties.inputs, ids[nm + " 0"]).value = q.dot(X.translation - at)
        getattr(md.properties.inputs, ids["Keep"]).value = keep
    return o


def leant(tall, wide=1.0, dx=0.0, dy=0.0):
    """A plume `tall` times its height and `wide` times its width, leaning (dx, dy metres per metre) with a draught of its own."""
    m = Matrix.Identity(4); m[0][2], m[1][2] = dx, dy
    return S(wide, wide, tall) @ m


def steam(coll):
    """Vapour off the hobs, simulated under the very awning it rolls along (core/fluid.py wok): it leaves the rims fast, leans with
    the draught, goes up in rounded puffs and drifts out over the customers. Warm, because the bulbs hang inside it."""
    ME = (4.30, 1.22, 1.57), (-6.4, 2.62, .09)                # the cook's face and the way it looks to the lens in Shot 05
    cx, cy = W.CART_N                                         # three plumes between the customers and the cook, each of another height, turned and tilted another way. They lean to the kerb as they climb: the body of the cloud goes up beside his face, what crosses it is thin
    lifting(plume(coll, "STEAM_near", "wok", "steam_vdb", T(cx + .10, cy + .05, 1.00) @ Rz(10) @ Rx(-7) @ leant(.68, .94, -.05, .24)), .62, 1.12, .60, 1.15, ME, .30)
    lifting(plume(coll, "STEAM_near_b", "wok", "steam_vdb_thin", T(cx + .25, cy - .10, 1.00) @ Rz(38) @ Rx(6) @ Ry(-5) @ leant(.56, .86, .10, .10), start=47), .55, 1.02, .60, 1.0, ME, .30)
    lifting(plume(coll, "STEAM_near_c", "wok", "steam_vdb_thin", T(cx + .05, cy + .20, .985) @ Rz(-34) @ Ry(8) @ leant(.96, .82, -.12, .26), start=95), .62, 1.22, .62, 1.10, ME, .30)      # loose wisps on top, drawn out over the queue and up under the canopies
    fx, fy = W.CART_F
    HIM = (-5.62, 12.27, 1.585), (5.44, -13.4, .30)           # the cook over there, as Shots 01 and 04 both see him
    lifting(plume(coll, "STEAM_far", "wok", "steam_vdb", T(fx - .28, fy - .22, .985) @ Rz(192) @ Rx(5) @ leant(.96, 1.04), 1.0, 23), .60, 1.24, .56, 1.30, HIM)
    lifting(plume(coll, "STEAM_far_b", "wok", "steam_vdb_thin", T(fx + .45, fy - .14, .985) @ Rz(170) @ Rx(-6) @ leant(1.10, 1.0, .10, 0), .80, 80), .56, 1.22, .56, 1.30, HIM)
    lifting(plume(coll, "STEAM_chestnut", "wok", "steam_vdb_thin", T(11.40, 2.30, 1.02) @ Rz(12), .80, 61))
    k = home_m() @ T(W.REAR[0] + .41, W.STOVE_Y, W.HALL_Z + 1.031) @ Rz(240) @ T(.158, 0, .118)
    plume(coll, "STEAM_kettle", "exhaust", "steam_vdb_thin", k @ Ry(62) @ T(-.98 * .30, 0, -.20 * .30), .30, 30)


def home_m():
    from core.geo import frame
    return frame(Vector((0, 0, 0)), Vector((-W.U[0], -W.U[1], 0)), Vector((-W.V[0], -W.V[1], 0)), Vector((0, 0, 1)))


def drips(q, reach=.030):
    """Where water gathers before it falls from the outlines in q (n x 2, y up): places lower than everything within `reach` along the edge, with the letter over them and air under. A list of (x, y)."""
    def inside(x, y):
        n = 0
        for a in q:
            b = np.roll(a, -1, 0)
            n += int(((a[:, 1] > y) != (b[:, 1] > y)).__and__(x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0]).sum())
        return n % 2 == 1
    out = []
    for a in q:
        m = max(1, int(reach / max(1e-6, np.linalg.norm(np.diff(a, axis=0), axis=1).mean())))
        for i in np.where(a[:, 1] <= np.min([np.roll(a[:, 1], j) for j in range(-m, m + 1)], 0) + 1e-9)[0]:
            x, y = a[i]
            if inside(x, y + .006) and not inside(x, y - .006):
                out.append((float(x), float(y)))
    return out


def on_signs(coll, seed=23):
    """Rain on the two floating signs of Shot 03 (modules/canopy.py). RAIN_NEON_DRIPS: the drops that hang from the lowest bends of 海鮮酒家 and 押, swollen and not yet let go. RAIN_GOURD: what stands and runs on the enamel of the gourd, under
    and beside its letter, as RAIN_SEAFOOD does on the hero's: whatever shadow the letter throws, it throws it on wet paint."""
    r, g = np.random.default_rng(seed), Geo()
    p, G = canopy.solve(906, 760, 268, 1, 11.9), canopy.GOURD
    hero = kit.facing(canopy.SEAFOOD["loc"], canopy.SEAFOOD["face"]) @ S(canopy.SEAFOOD["k"])
    pawn = kit.facing((p[0], p[1], p[2] - G["drop"]), G["face"])
    for m, k, name, at, z0, z1, share in ((hero, canopy.SEAFOOD["k"], "seafood", (0, 0, 1), *kit.FLOAT["seafood"], .47), (pawn, 1.0, "ngaap", (0, -.03 * G["k"], .96 * G["k"]), *G["proud"], .80)):
        for x, y in drips([np.array(q) * at[2] + at[:2] for q in kit.spec(name)["tray"]]):
            if r.random() > share:
                continue
            for i in range(1 + (r.random() < .22)):           # here and there a second one beside it, smaller
                w = r.uniform(.0031, .0040) * (1 - .25 * i) / k
                h = w * r.uniform(2.6, 3.0)                   # neck, belly, foot: 6 to 12 mm in all
                z = z0 + .004 + (z1 - z0 - .010) * r.random() ** 3.5      # most of them on the lower lip of the back, the last edge the water comes to and the lowest seen from the street: they hang before the shadow, not before red acrylic
                g.lathe([(w * .34, -.0012 / k), (w * .42, h * .16), (w * .74, h * .42), (w * .98, h * .66), (w * .92, h * .80), (w * .58, h * .94), (.0001, h)], M("rain_bead"), 10,
                        m @ T(x + r.uniform(-.004, .004) + i * r.choice((-1, 1)) * .013, y + .0008, z) @ Rx(90))
    o = g.obj("RAIN_NEON_DRIPS", coll, crease=180); o.visible_shadow = False
    # --- standing on the gourd: the law of the hero sign, cut to the outline
    P = np.array(canopy.gourd_line(G["k"])) * 1.0
    (x0, y0), (x1, y1) = P.min(0), P.max(0)
    v, f, n = water.rain_mesh(x1 - x0, y1 - y0, "enamel", 31, 0)
    v = v + ((x0 + x1) / 2, (y0 + y1) / 2, .0065 - water.SURF["enamel"]["z"])
    Q = np.roll(P, -1, 0)
    cut = ((P[:, 1] > v[:, 1, None]) != (Q[:, 1] > v[:, 1, None])) & (v[:, 0, None] < (Q[:, 0] - P[:, 0]) * (v[:, 1, None] - P[:, 1]) / np.where(Q[:, 1] == P[:, 1], 1e-9, Q[:, 1] - P[:, 1]) + P[:, 0])
    ok = cut.sum(1) % 2 == 1
    drops = len(v) - 25 * n["drops"]                          # a run is cut where the board ends; a drop is there or it is not
    ok[drops:] = np.repeat(ok[drops:].reshape(-1, 25).all(1), 25)
    f = [q for q in f if all(ok[i] for i in q)]
    keep = np.unique(np.concatenate([np.array(q) for q in f])); new = np.full(len(v), -1); new[keep] = np.arange(len(keep))
    g = Geo(); g.add(v[keep], [tuple(int(new[i]) for i in q) for q in f], M("rain_bead"), None, True)
    o = g.obj("RAIN_GOURD", coll, pawn, crease=180); o.visible_shadow = False


def build(coll):
    streaks("RAIN_near", coll, 39150, ((-7.5, 9), (-.5, 9.5)), 1, .00039, .00070)
    streaks("RAIN_mid", coll, 124000, ((-13, 24), (3, 13.6)), 2, .00078, .00133)
    streaks("RAIN_far", coll, 16000, ((20, 62), (1, 13.6)), 3, .0022, .0036)
    streaks("RAIN_west", coll, 5000, ((-16, -3.5), (-1.5, 4)), 4, .0009, .0015)
    streaks("RAIN_door", coll, 7500, ((-2.4, 2.4), (.55, 3.6)), 5, .00125, .0020)      # the curtain a step outside the door of #408: a pixel wide from the hall, so that it survives the denoiser
    streaks("RAIN_door_fine", coll, 9500, ((-2.4, 2.4), (.9, 4.3)), 6, .00072, .00115)      # and the fine stuff between, that only shows with the street's lamps behind it
    streaks("RAIN_alley", coll, 9000, ((-2.8, .25), (13.7, 31)), 7, .0011, .0019)      # it rains between the houses too: depth for the slot of sky the look-up reads
    streaks("RAIN_veil", coll, 20000, ((-2.4, 2.4), (.9, 3.2)), 8, .0008, .0013)      # a thin veil through that curtain: one looks out of the hall through rain, not past it
    sky_rain(coll)
    on_signs(coll)
    splashes(coll)
    steam(coll)
    cx, cy = W.CART_N                                         # thin residual vapour round the simulated plumes
    volume(coll, "STEAM_near_air", "steam_b", (cx - .50, cy + .60, 1.52), (2.2, 1.25, 1.18))      # as tall as a man over the counter, on the customers' side of his face, thinning all the way up: there is no height at which it stops
    volume(coll, "STEAM_far_air", "steam_b", (W.CART_F[0] - .62, W.CART_F[1] - .02, 1.66), (1.9, 1.35, 1.55))
    volume(coll, "MIST_street", "mist", (105, 60, 60), (620, 400, 121))
    volume(coll, "MIST_canyon", "mist_far", (190, 7, 40), (290, 260, 81))      # beyond 45 m the rain itself closes in
    spray(coll)
