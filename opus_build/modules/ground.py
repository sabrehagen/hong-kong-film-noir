"""Road, kerbs, EcoPaver pavements (Geometry Nodes instancing), drain, paint."""
import math, random
import bpy
import numpy as np
from mathutils import Vector
from core import paths, world as W
from core.geo import Geo, T, Rz, Rx, micro, relief
from core import mats
from core.mats import M
from core.nt import NT

GRATE = W.GRATE


road_z = lambda x, y: float(W.road_z(x, y))


# In front of #408 the bricks lie a few millimetres rougher than the footway his boots were planned on (core/world.py path_z): drawn so, but nobody walks by it. Rows as in W.RELAID
COURT = ((-1.42, 1.34, .46, .20, -.0085, 14), (-.70, 2.60, .52, .21, -.0085, -10), (.02, 2.34, .40, .17, -.0080, 22), (.40, 1.82, .42, .16, -.0085, -24), (-.34, 3.02, .36, .13, -.0080, 8), (.66, 2.74, .46, .17, -.0085, 12),
         (-1.22, 2.06, .34, .16, -.0080, -28), (.92, 1.62, .30, .14, -.0075, 30), (-2.10, 2.62, .50, .20, -.0070, -8))      # the same in front of #408: bricks that have settled where everybody turns in from the street. The lamp over the number, the stall and the signs across the road find themselves in them
THRESH = ((.10, 3.32, .25, .070, -.0080, -5), (.64, 3.40, .19, .13, -.0085, 10))      # two more on the way in from the kerb, for Shot 06 alone: they end 2 cm short of the bottom of the frame Shot 02 has of his boots, or to the right of it
EASED = .55, .70, (3.44, 3.38)                                # and those two worn shallow: share of the depth left, how wide the slope has run (1 is as cut), and the strip (y) over which they get so. What Shot 02 has in its frame lies beyond it as it lay


def dent(row, x, y):
    """0 outside a hollow of COURT or THRESH, 1 in the middle of it as it was cut, EASED[0] where it has been trodden out into a damp dish."""
    i = np.maximum(W.ovals((row,), x, y) / row[4], 0)
    k = W._fade(EASED[2][0] - np.asarray(y, float), 0, EASED[2][0] - EASED[2][1]) if row in THRESH else 0.0
    return i + (EASED[0] * i ** EASED[1] - i) * k


def paved_z(x, y):
    """The footway as it is drawn: core/world.py's, with the hollows of COURT and THRESH in it. The look-down at his boots knows nothing of the first."""
    return W.path_z(x, y) + W.ovals(COURT, x, y) * W._fade(W.STANCE[1] - .42 - np.asarray(y, float), .0, .25) + sum(r[4] * dent(r, x, y) for r in THRESH)


path_z = lambda x, y: float(paved_z(x, y))


_scan = {}


def scan(name, metres, seed, nx, ny, step):
    """A patch of a scanned height map (EXR, `metres` wide), nx x ny samples `step` apart, in units of its own standard deviation."""
    if name not in _scan:
        import OpenImageIO as oiio
        b = oiio.ImageBuf(f"{paths.ROOT}/assets/cc0_r12/polyhaven/{name}/{name}_disp_4k.exr")
        a = b.get_pixels(oiio.FLOAT)[..., 0]
        _scan[name] = (a - a.mean()) / a.std()
    a = _scan[name]
    n = a.shape[0]
    r = np.random.default_rng(seed)
    k, x0, y0 = step / metres * n, r.integers(n), r.integers(n)
    u, v = np.arange(nx) * k + x0, np.arange(ny) * k + y0
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = (u - iu)[:, None], (v - iv)[None]
    q = lambda p, s: a[np.ix_((iu + p) % n, (iv + s) % n)]
    return (q(0, 0) * (1 - fu) + q(1, 0) * fu) * (1 - fv) + (q(0, 1) * (1 - fu) + q(1, 1) * fu) * fv


def wander(seed, nx, ny, step, size):
    """Smooth noise of about `size` metres, unit variance."""
    r = np.random.default_rng(seed)
    m, l = int(nx * step / size) + 4, int(ny * step / size) + 4
    g = r.normal(0, 1, (m, l))
    u, v = np.arange(nx) * step / size + r.random(), np.arange(ny) * step / size + r.random()
    iu, iv = u.astype(int), v.astype(int)
    s = lambda t: t * t * (3 - 2 * t)
    fu, fv = s(u - iu)[:, None], s(v - iv)[None]
    q = lambda p, t: g[np.ix_(iu + p, iv + t)]
    return (q(0, 0) * (1 - fu) + q(1, 0) * fu) * (1 - fv) + (q(0, 1) * (1 - fu) + q(1, 1) * fu) * fv


STUD = .0076, .0104, .0021, math.radians(66), .0012, .0003     # a blister of the tactile strip: how high it stands, radius of its flat crown, radius of the shoulder (m), how steep its flank is, the fillet round its foot, and how much the crown is domed


def stud(q):
    """Height of a blister at `q` metres from its middle: a crown that is all but flat, a tight shoulder, a steep flank and a small fillet where it grows out of the tile. It is the shoulder that draws the wet rim and the flank that throws the dark crescent."""
    h, top, r, lean, foot, dome = STUD
    soft = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
    crown, flank = h - dome * (q / top) ** 2, h - (q - top - r * math.tan(lean / 2)) * math.tan(lean)
    return np.maximum(-soft(-soft(crown, flank, 2 * r), 0 * q, 2 * foot), 0)


def paver_mesh(name, L, B, mat, seed, chips=1, blister=None):
    """One cast block as it lies in the street after twenty years: its face is the scan's own relief at 1.4 mm pitch (a tactile tile's at 1.0, or its studs would have no shoulder), the arris
    has worn round and wanders, bites are missing from edges and corners. All of it is geometry."""
    st = .0010 if blister else .0014
    nx, ny = int(L / st) | 1, int(B / st) | 1
    x, y = np.linspace(-L / 2, L / 2, nx), np.linspace(-B / 2, B / 2, ny)
    X, Y = np.meshgrid(x, y, indexing="ij")
    ex, ey = L / 2 - np.abs(X), B / 2 - np.abs(Y)
    rc = .0055                                                # corners rounded by feet
    d = np.where((ex < rc) & (ey < rc), rc - np.hypot(rc - ex, rc - ey), np.minimum(ex, ey))
    d = d + .0011 * wander(seed, nx, ny, st, .014)
    arris = .0062 + .0018 * wander(seed + 50, nx, ny, st, .035)
    t = np.clip(d / np.maximum(arris, .003), 0, 1)
    Z = -.0052 * (1 - np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)))
    bite = np.clip((.0105 * chips * (wander(seed + 7, nx, ny, st, .020) - .75) - d) / .004, 0, 1) if chips else 0.0      # broken arrises
    grain = scan("gravel_concrete_03", 2.1 * .55, seed, nx, ny, st)
    rough = np.clip(grain, -2.6, 2.6) * .00042 * (.35 + .65 * t)
    Z = Z - .0060 * bite + rough + .00055 * wander(seed + 90, nx, ny, st, .045)
    if blister:
        bx, by = blister
        r = random.Random(seed)
        for i in range(bx):
            for j in range(by):
                q = np.hypot(X - ((i + .5) / bx * L - L / 2), Y - ((j + .5) / by * B - B / 2))
                k = 1 if r.random() > .06 else .4
                worn = 1 + .05 * wander(seed + 11 * i + j, nx, ny, st, .012)
                up = stud(q)
                Z = Z + up * k * worn - .55 * rough * np.clip(up / STUD[0], 0, 1)      # soles have rubbed the grain off the crowns
    g = Geo()
    g.grid(np.stack([X, Y, Z], -1), mat)
    rim = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)] + [(i, ny - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(ny - 2, 0, -1)]
    top = np.array([(X[a], Y[a], Z[a]) for a in rim])[::3]
    low = top.copy(); low[:, 2] = -.035
    g.grid([low, top], mat, closed_v=True, flip=True)
    return g.mesh(name)


def scatter_nodes():
    """Points + pick-instance tree: point attributes rot/tone/variant."""
    ng = bpy.data.node_groups.new("GN_PickInstance", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Variants", in_out="INPUT", socket_type="NodeSocketCollection")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput"), k.n("NodeGroupOutput")
    ci = k.n("GeometryNodeCollectionInfo", {"Collection": gi.outputs["Variants"]})
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    a = k.n("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR"); a.inputs["Name"].default_value = "rot"
    b = k.n("GeometryNodeInputNamedAttribute", data_type="INT"); b.inputs["Name"].default_value = "variant"
    io = k.n("GeometryNodeInstanceOnPoints", {"Points": gi.outputs["Geometry"], "Instance": ci.outputs[0]})
    io.inputs["Pick Instance"].default_value = True
    k.set(io.inputs["Instance Index"], next(o for o in b.outputs if o.enabled and o.name == "Attribute"))
    e2r = k.n("FunctionNodeEulerToRotation")
    k.set(e2r.inputs[0], next(o for o in a.outputs if o.enabled and o.name == "Attribute"))
    k.set(io.inputs["Rotation"], e2r.outputs[0])
    k.set(go.inputs[0], io.outputs[0])
    return ng


def scatter(name, coll, tree, variants, pts, rot, tone, var):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", np.asarray(pts, np.float32).ravel())
    me.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rot, np.float32).ravel())
    me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.asarray(tone, np.float32))
    me.attributes.new("variant", "INT", "POINT").data.foreach_set("value", np.asarray(var, np.int32))
    me.update()
    o = bpy.data.objects.new(name, me)
    md = o.modifiers.new("Instances", "NODES")
    md.node_group = tree
    sid = next(i.identifier for i in tree.interface.items_tree if i.name == "Variants")
    getattr(md.properties.inputs, sid).value = variants
    coll.objects.link(o)
    return o


def lib(name, meshes):
    c = bpy.data.collections.new(name)
    for i, me in enumerate(meshes):
        c.objects.link(bpy.data.objects.new(f"{name}_{i:02d}", me))
    return c


def near_limit(x):
    """Inner edge (y) of the near pavement at x: street wall or chamfer wall."""
    cx = W.CORNER_U * W.U[0]
    return W.WALL_N if x > cx else x * W.U[1] / W.U[0]


def look_down(x, y):
    """1 on the paving Shot 02 shows round his boots, 0 a hand outside it."""
    return 1 - W._fade(np.maximum(np.abs(np.asarray(x, float) - W.STANCE[0]) / 1.12, np.abs(np.asarray(y, float) - 3.55) / .62), 1.0, 1.25)


def film(name, coll, xs, ys, ground, level, keep=True):
    """Rain standing over `ground` up to `level` (arrays): one level sheet a cell wider than the wet, so what pokes through draws the shoreline."""
    wet = (level > ground) & keep
    q = np.pad(wet, 1)
    wet = q[1:-1, 1:-1] | q[2:, 1:-1] | q[:-2, 1:-1] | q[1:-1, 2:] | q[1:-1, :-2]
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    g = Geo()
    g.grid(np.stack([X, Y, level], -1), M("water"), mask=wet[:-1, :-1] & wet[1:, :-1] & wet[:-1, 1:] & wet[1:, 1:])
    k = np.maximum(level - ground, 0).ravel()
    used = np.zeros(len(k), bool); used[np.unique(np.array(g.f))] = True
    o = g.compact().obj(name, coll, crease=None)
    o.data.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", k[used].astype(np.float32))
    o.visible_shadow = False
    return o


def court_water(coll):
    """Puddles before the door of #408. Every hollow of COURT and THRESH fills to its brim and no further: the bricks that stand a little prouder break its edge, the joints lead it on."""
    step = .025
    for i, row in enumerate(COURT + THRESH):
        a, b, u, v, h, _ = row
        R = max(u, v) * 1.5
        xs, ys = np.arange(a - R, a + R, step), np.arange(b - R, b + R, step)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        inside = dent(row, X, Y)
        z = paved_z(X, Y)
        brim = z[(inside > .10) & (inside < .16)]
        film(f"ROAD_water_court_{i}", coll, xs, ys, z - .0022, np.full(z.shape, np.percentile(brim, 12) + .0012), inside > .05)


def drain_apron(coll):
    """The crumbled bedding behind the casting: open-grained, bitten along its edge, with the rain that seeps off the tiles standing in its hollows."""
    st = .0035
    x0, x1, y0, y1 = GRATE[0] - .036, GRATE[2] - .004, 4.1515, 4.1985
    xs, ys = np.linspace(x0, x1, int((x1 - x0) / st) + 1), np.linspace(y0, y1, int((y1 - y0) / st) + 1)
    n, m = len(xs), len(ys)
    t = ((np.linspace(0, 1, m) - .45) / .55).clip(0, 1)[None]      # it has worn away towards the iron
    z = -.0125 + .0024 * wander(61, n, m, st, .045) + .0011 * wander(62, n, m, st, .016) + .0009 * scan("gravel_concrete_03", 2.1 * .55, 63, n, m, st).clip(-2.4, 2.4) - (.0055 + .0040 * wander(64, n, m, st, .060).clip(-1, 1.5)) * t ** 2.4
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    g, bed = Geo(), M("paver_bed")
    top = np.stack([X, Y, z], -1)
    g.grid(top, bed)
    for a, flip in ((top[:, -1], False), (top[:, 0], True), (top[-1], True), (top[0], False)):      # and down the sides to the haunch
        low = a.copy(); low[:, 2] = -.060
        g.grid([a, low], bed, flip=flip)
    g.worn_block((GRATE[0] - .021, 4.247, -.083), (.034, .094, .100), bed, seed=23, r0=.008, r1=.024, step=.008)      # mortar in the gap between the last kerb stone and the iron
    g.obj("KERB_apron", coll, crease=60)
    film("ROAD_water_apron", coll, xs, ys, z, np.full(z.shape, -.0130), t + .22 * wander(65, n, m, st, .035) < .34)


SPALL = ((-1.012, .023, .7), (-.925, .013, 1.0), (-.846, .029, .6), (-.804, .015, .9))      # where the nose of the first stone past the casting has been knocked off by wheels: x, radius (m), and how far along the stone the bite is drawn out. None within a hand of his boots, and all on the edge over the gutter


def spalled(P, bites, y, z):
    """The face P of a stone with `bites` broken out of its nose, the edge at (y, z). Each is a shallow scoop with a ragged rim. Returns the points and which cells of the grid are broken concrete."""
    from mathutils import noise
    P = np.array(P, float); hit = np.zeros(P.shape[:2])
    for x, r, k in bites:
        c = np.array((x, y + .30 * r, z + .30 * r))
        q = (P - c) * (k, 1, 1); l = np.linalg.norm(q, axis=2)
        n = np.array([[noise.noise(Vector(p) * 95) + .5 * noise.noise(Vector(p) * 240) for p in row] if (l_ < 2.2 * r).any() else [0.0] * P.shape[1] for row, l_ in zip(P, l)])
        R = r * (1.0 + .30 * n)
        deep = np.clip(R - l, 0, None)
        P -= deep[..., None] * np.array((0, .72, .70))        # broken inwards and down, never past the face
        hit = np.maximum(hit, deep)
    m = hit > .0010
    return P, m[:-1, :-1] & m[1:, 1:] | m[1:, :-1] & m[:-1, 1:]


# What sixty years of trolleys, tyres and boots have broken off the stones one looks down on: x of the middle, half its length along the kerb, how far it reaches in over the top and how far down the face (m). First the edge the tactile tiles lie
# against, worst beside the casting and at the joints, where a stone has no neighbour to lean on; then the nose over the gutter, which only loses its corners: SPALL has the rest of it. All of it takes away and nothing stands out, so the tiles,
# the iron and the water keep the room they had; none goes deeper than 36 mm, a hand above the gutter's water
CHIPS = {-1: ((-2.43, .060, .024, .018), (-2.20, .045, .016, .013), (-1.97, .070, .022, .017), (-1.69, .065, .029, .022),
              (-1.012, .050, .034, .026), (-.930, .046, .023, .019), (-.846, .038, .015, .013), (-.765, .030, .021, .018), (-.690, .042, .029, .023), (-.575, .036, .013, .012), (-.480, .058, .025, .019), (-.392, .024, .012, .011),
              (-.285, .052, .021, .017), (-.168, .030, .014, .012), (-.060, .050, .026, .020), (.052, .026, .013, .012), (.175, .048, .030, .024), (.262, .038, .017, .014), (.372, .056, .023, .018), (.505, .032, .014, .012),
              (.640, .060, .024, .018), (.820, .040, .018, .014), (1.085, .055, .029, .023), (1.32, .060, .020, .016), (1.58, .045, .023, .017), (1.90, .065, .021, .016)),
         1: ((-2.10, .055, .018, .022), (-.705, .036, .021, .026), (-.560, .032, .012, .014), (-.408, .050, .016, .020), (-.235, .028, .011, .013), (-.020, .056, .019, .024), (.120, .024, .012, .014), (.205, .034, .023, .028), (.345, .048, .016, .019),
             (.560, .060, .018, .022), (.880, .050, .016, .020), (1.105, .040, .022, .027), (1.48, .055, .017, .021))}


def crumbled(P, near, far, z):
    """The face P of a stone whose top is at z and whose long sides stand at y = near and far, as the street has left it: both arrises eaten away by a few millimetres all along, unevenly, and CHIPS broken out of them with steep ends and a rough floor.
    A point moves by where it is and nothing else, so faces that share an edge go on sharing it. Returns the points and which cells of the grid are broken concrete."""
    from mathutils import noise
    P = np.array(P, float); hit = np.zeros(P.shape[:2])
    nz = lambda p, f, o=0.0: noise.noise(Vector((p[0] * f + o, p[1] * f - o, p[2] * f + 2 * o)))
    for sg, y in ((-1, near), (1, far)):
        for i, j in np.argwhere(((y - P[..., 1]) * sg < .050) & (z - P[..., 2] < .050)):
            p = P[i, j].copy(); u, w = (y - p[1]) * sg, z - p[2]
            a, b, c = nz(p, 26, sg * 3.1), nz(p, 78, 5.7), nz(p, 210, 9.3)
            worn = max(.0008, .0042 + .0046 * noise.noise(Vector((p[0] * 8.3, sg * 4.0, 1.7))) + .0030 * a + .0024 * b)      # the arris as a whole
            A, B = worn, worn * 1.15
            x = p[0] + .013 * a + .009 * b + .004 * c         # no bite ends in a straight line
            for xc, half, deep, down in CHIPS[sg]:
                e = 1 - (abs(x - xc) / half) ** 3
                if e > 0:
                    e = e ** .6 * (1 + .42 * a + .46 * b + .30 * c); A, B = max(A, deep * e), max(B, down * e)
            s = 1 - u / A - w / B                             # 1 on the old edge, 0 where the break comes out on a sound face
            if s > 0:
                t = s * (.5 + .16 * (1 - s) + .24 * b + .22 * c)
                P[i, j] = p[0], p[1] - sg * t * A, p[2] - t * B
                hit[i, j] = max(hit[i, j], t * max(A, B))
    m = hit > .0012                                           # paint does not outlive the edge it sat on
    return P, m[:-1, :-1] & m[1:, 1:] | m[1:, :-1] & m[:-1, 1:]


def cast_letters(g, text, at, h, w, up, mat, worn):
    """`text` standing `up` metres proud of a plate at `at` (middle, on its face), `h` tall and at most `w` wide, in the metal of the plate (`mat`). Sand will not hold an edge: every stroke comes out of the mould with a round shoulder, half as wide as
    the stroke itself, that runs down into the plate, and that is what finds the lamps. Only the narrow crown between two shoulders has been under forty years of soles (`worn`)."""
    R, B = .0019, .032                                        # the shoulder: how far it comes down (m), and how wide it is in heights of the type
    f = bpy.data.fonts.load(paths.FONTS + "/sans.otf", check_existing=True)
    c = bpy.data.curves.new("cast", "FONT")
    c.body, c.font, c.align_x, c.align_y, c.size, c.resolution_u = text, f, "CENTER", "CENTER", 1.0, 3
    c.extrude, c.bevel_depth, c.bevel_resolution, c.offset = .5, B, 4, -.025      # drawn in by most of what the shoulder adds: the strokes keep their weight
    o = bpy.data.objects.new("cast", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); q = [tuple(p.vertices) for p in me.polygons]
    lo, hi = v.min(0), v.max(0); k = min(h / (hi[1] - lo[1]), w / (hi[0] - lo[0]))
    v = (v - (lo + hi) / 2) * (k, k, 1); v[:, 2] = np.where(v[:, 2] > 0, up - R + R * (v[:, 2] - .5) / B, -.003)
    o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.fonts.remove(f)
    top = [min(v[list(f_)][:, 2]) > up - .00004 for f_ in q]
    for on, mt in ((True, worn), (False, mat)):
        g.add(v + np.array(at), [f_ for f_, t in zip(q, top) if t == on], mt)


COURSE = (1.2, 1.4, .55, 4.146), 4                            # where the bricks turn from running with the street to lying across it: x0, x1, y0, y1 of the dressed stones that part the two bonds, and how many there are


def header(coll):
    """A course of kerb stones laid flat, each as long as those along the gutter, flush with the bricks from the foot of the wall to the kerb: both bonds and the tactile strip end against it. Each lies as the ground under it lies and no higher than the bricks did."""
    (x0, x1, y0, y1), n = COURSE
    g, L = Geo(), (y1 - y0) / n
    for i in range(n):
        a, b = y0 + i * L + .0030, y0 + (i + 1) * L - .0030
        X, Y = np.meshgrid(np.linspace(x0, x1, 5), np.linspace(a, b, 9), indexing="ij")
        fit = np.linalg.lstsq(np.stack([X.ravel(), Y.ravel(), np.ones(X.size)], 1), paved_z(X, Y).ravel(), rcond=None)[0]
        for P, fl in Geo.worn_faces(((x0 + x1) / 2, (a + b) / 2, -.040), (x1 - x0 - .0070, b - a, .080), 31 + i, .0025, .0100, .006):
            P = np.array(P, float); P[..., 2] += P[..., 0] * fit[0] + P[..., 1] * fit[1] + fit[2] - .0004
            g.grid(P, M("kerb"), flip=fl)
    g.obj("PAVE_header", coll, crease=30)


def build(coll):
    r = random.Random(5)
    # road sheet, exactly the one the tyres roll on
    xs, ys, zs = W.sheet()
    P = np.stack([*np.meshgrid(xs, ys, indexing="ij"), zs], -1)
    hole = [[not (GRATE[0] - 1e-3 < xs[i] and xs[i + 1] < GRATE[2] + 1e-3 and ys[j + 1] < GRATE[3] + 1e-3) for j in range(len(ys) - 1)] for i in range(len(xs) - 1)]
    g = Geo()
    g.grid(P, M("asphalt"), mask=hole)
    g.quad((W.ALLEY[0] - .2, W.WALL_F - .02, -.004), (W.ALLEY[1] + .2, W.WALL_F - .02, -.004), (W.ALLEY[1] + .2, 60, -.004), (W.ALLEY[0] - .2, 60, -.004), M("asphalt"))
    o = g.compact().obj("ROAD_asphalt", coll)
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    o.data.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", np.where(co[:, 1] < W.KERB_F + .01, W.depth(co[:, 0], co[:, 1]), 0).astype(np.float32))
    o.data.attributes.new("shore", "FLOAT", "POINT").data.foreach_set("value", np.where(co[:, 1] < W.KERB_F + .01, W.shore(co[:, 0], co[:, 1]), 0).astype(np.float32))
    micro(o, 1.3)
    # the pools: one level sheet per hollow, reaching a hand under the road all round so the displaced gravel itself draws the shoreline
    xs, ys, gz, lv = W.pool()
    xs, ys = xs.copy(), ys.copy()                             # the flood's own grid is shared: only this sheet is trimmed
    for a, q in ((xs, GRATE[0]), (xs, GRATE[2]), (ys, GRATE[3])):      # its nearest grid lines are pulled onto the casting, so the water runs right up to the iron
        i = int(np.abs(a - q).argmin())
        if abs(a[i] - q) < .026:
            a[i] = q
    wet = lv > gz
    for _ in range(3):
        q = np.pad(np.where(wet, lv, -9), 1, constant_values=-9)
        up = np.maximum.reduce([q[2:, 1:-1], q[:-2, 1:-1], q[1:-1, 2:], q[1:-1, :-2]])
        lv = np.where(wet, lv, np.where(up > -8, up, lv)); wet = wet | (up > -8)
    X_, Y_ = np.meshgrid(xs, ys, indexing="ij")
    cell = wet[:-1, :-1] & wet[1:, :-1] & wet[:-1, 1:] & wet[1:, 1:]
    mx, my = (xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2
    cell &= ~((mx[:, None] > GRATE[0]) & (mx[:, None] < GRATE[2]) & (my[None] < GRATE[3]))
    g = Geo()
    g.grid(np.stack([X_, Y_, lv], -1), M("water"), mask=cell)
    o = g.obj("ROAD_water", coll, crease=None)
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    o.data.attributes.new("deep", "FLOAT", "POINT").data.foreach_set("value", np.maximum(co[:, 2] - W.road_z(co[:, 0], co[:, 1]), 0).astype(np.float32))      # shallow water rides over every stone, deep water lies flat
    o.visible_shadow = False                                  # a clear skin a centimetre deep takes nothing measurable from the light
    # beds
    g = Geo()
    b = M("paver_bed")
    g.quad((W.X0, -14, -.016), (W.X1, -14, -.016), (W.X1, 4.17, -.016), (W.X0, 4.17, -.016), b)
    g.quad((W.X0, 10.76, -.016), (W.X1, 10.76, -.016), (W.X1, 14.2, -.016), (W.X0, 14.2, -.016), b)
    g.obj("PAVE_bed", coll)
    # joints: jointing sand, cement and street dirt washed in between the bricks to within a few millimetres of their faces, heaped here and scoured there
    from mathutils import noise
    g = Geo()
    for x0, x1, y0, y1, st in ((-9, 8, -1.2, 4.16, .030), (-15, -9, -5.4, 4.16, .12), (8, 40, .55, 4.16, .10), (-16, 34, 10.80, 13.9, .10)):
        xs_, ys_ = np.arange(x0, x1 + st * .5, st), np.linspace(y0, y1, int((y1 - y0) / st) + 1)
        X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij")
        n_ = np.array([[noise.noise(Vector((x * 2.1, y * 2.1, 3))) + .8 * noise.noise(Vector((x * 9.7, y * 9.7, 8))) for y in ys_] for x in xs_])
        lim = np.array([[near_limit(x) - .10 < y or y > 10 for y in ys_] for x in xs_])
        c_ = lim[:-1, :-1] & lim[1:, 1:] & ~((np.abs((X_[:-1, :-1] + X_[1:, 1:]) / 2 - W.STANCE[0]) > 99))
        full = look_down(X_, Y_)                               # swept in tight round his boots: no slot yawns there and no silt climbs over a brick
        g.grid(np.stack([X_, Y_, paved_z(X_, Y_) - .0068 + np.clip(.0040 * n_, -.0050, .0036) * (1 - full) + np.clip(.0020 * n_, -.0018, .0009) * full], -1), M("joint_silt"), mask=c_)
    g.obj("PAVE_joints", coll, crease=None)
    court_water(coll)
    # pavers
    tree = scatter_nodes()
    pv = lib("LIB_pavers", [paver_mesh(f"paver_{i}", .1935, .0935, M("paver"), i, 1.3 if i < 6 else .4) for i in range(10)] + [paver_mesh(f"paver_half_{i}", .0935, .0935, M("paver"), 20 + i, 1.0) for i in range(4)])
    pts, rot, tone, var = [], [], [], []

    def field(x0, x1, y0, y1, lim=None, across=False):
        """Running bond, every course closed with half bricks. `across` turns the bricks 90 degrees (courses step along x)."""
        du, dv = (y1 - y0, x1 - x0) if across else (x1 - x0, y1 - y0)
        for j in range(int(round(dv / .1))):
            v, u = (j + .5) * .1, 0.0
            while u < du - .06:
                half = (u == 0 and j % 2) or du - u < .16
                L = .1 if half else .2
                x, y = (x0 + v, y0 + u + L / 2) if across else (x0 + u + L / 2, y0 + v)
                u += L
                if lim and y < lim(x) - .15:
                    continue
                calm = min(1, max(.22, max(abs(x - W.STANCE[0]) / .40, abs(y - W.STANCE[1]) / .42) - .6))      # bedded firm under his boots
                calm = min(calm, 1 - .64 * float(look_down(x, y)))      # and none of those he looks down on has gone under its neighbours' silt
                sk = r.random() < .06
                pts.append((x + r.gauss(0, .0008), y + r.gauss(0, .0008), path_z(x, y) + calm * (max(-.003, min(.003, r.gauss(0, .0015))) - (r.uniform(.002, .006) if sk else 0))))
                rot.append((calm * r.choice((-1, 1)) * r.triangular(.004, .034, .012) * (1.5 if sk else 1), calm * r.choice((-1, 1)) * r.triangular(.003, .026, .009) * (1.5 if sk else 1), r.gauss(0, .006) + (math.pi if r.random() < .5 else 0) + (math.pi / 2 if across else 0)))
                tone.append(min(1, max(0, r.gauss(.5, .26))))
                var.append(10 + r.randrange(4) if half else r.randrange(10))
    field(-15, 1.2, -5.60, 4.00, near_limit)               # the last course butts straight against the tactile tiles
    field(1.2, 62, .55, 4.15, near_limit, across=True)     # kerbside run laid across the footway
    field(-18, 62, 10.8, 13.9)
    (cx0, cx1, _, cy1), _ = COURSE                         # the two courses the dressed stones lie in the place of are drawn like the rest and then left out: every other brick, tile, stone and leaf keeps its own throw of the dice
    keep = [not (cx0 < q[0] < cx1 and q[1] < cy1) for q in pts]
    pts, rot, tone, var = ([q for q, k in zip(a, keep) if k] for a in (pts, rot, tone, var))
    scatter("PAVE_ecopavers", coll, tree, pv, pts, rot, tone, var)
    header(coll)
    # tactile strip along the near kerb
    tv = lib("LIB_tactile", [paver_mesh(f"tactile_{i}", .2965, .1465, M("tactile"), 40 + i, 1.2, (6, 3)) for i in range(4)] + [paver_mesh("tactile_cut", .0988, .1465, M("tactile"), 44, 1.0, (2, 3)), paver_mesh("tactile_trim", .0230, .1465, M("tactile"), 45, .3)])
    pts, rot, tone, var = [], [], [], []
    for i in range(-22, 5):
        x = i * .3 + .02
        calm = min(1, max(.25, abs(x - W.STANCE[0]) / .5 - .4))
        pts.append((x, 4.075, .001 + path_z(x, 4.075) + calm * r.gauss(0, .0016)))
        rot.append((calm * r.gauss(0, .013), calm * r.gauss(0, .011), r.gauss(0, .003)))
        tone.append(r.random()); var.append(r.randrange(4))
    a, z = pts[-1][0] - .14825, pts[-1][2] - path_z(pts[-1][0], 4.075)      # the last one would run on under the bricks that lie across: it is cut behind its second row of studs, and a plain bar closes the strip against the dressed stone
    pts[-1:] = [(x, 4.075, path_z(x, 4.075) + z * s) for x, s in ((a + .0494, 1), (a + .1017 + .0115, 0))]; rot += rot[-1:]; tone += tone[-1:]; var[-1:] = [4, 5]
    scatter("PAVE_tactile", coll, tree, tv, pts, rot, tone, var)
    # kerb stones
    g, hero = Geo(), []
    raw = M("kerb_broken" if "kerb_broken" in mats._linked else "kerb")      # the inside of a stone and the mortar at its foot: open, sandy, warmer than its skin (core/mats.py kerb_broken); the skin's own until the library has it
    x = W.X0
    while x < W.X1:
        L = .9
        near = [(x, x + L)]
        if x < GRATE[2] and x + L > GRATE[0]:
            near = [(x, GRATE[0]), (GRATE[2], x + L)]
            g.worn_block(((GRATE[0] + GRATE[2]) / 2, 4.174, -.0905), (GRATE[2] - GRATE[0] - .002, .044, .121), M("paver_bed"), seed=19, r0=.006, r1=.018, step=.012)      # the core of the bedding behind the casting (drain_apron lays its face)
        for a, c in near:
            if c - a < .05:
                continue
            m = M("kerb_hazard") if -1.05 < (a + c) / 2 < 1.1 else M("kerb")
            wear = r.uniform(-.004, .004) + path_z((a + c) / 2, 4.2)
            yaw = T((a + c) / 2, 4.226, 0) @ Rz(r.gauss(0, .22)) @ Rx(r.gauss(0, .5)) @ T(-(a + c) / 2, -4.226, 0)
            q = ((a + c) / 2, 4.226, -.092 + wear), (c - a - .008, .146, .19)
            if -3 < (a + c) / 2 < 2:                          # hero kerb: genuinely broken arrises
                top, near_, far_ = q[0][2] + q[1][2] / 2, q[0][1] - q[1][1] / 2, q[0][1] + q[1][1] / 2
                for P, fl in Geo.worn_faces(*q, int(x * 10) % 97, .008, .032, .004):
                    P, broken = crumbled(P, near_, far_, top)
                    bites = [b for b in SPALL if a < b[0] < c]
                    if bites:
                        P, more = spalled(P, bites, far_, top)
                        broken = broken | more
                    hero.append((P, (m, raw, broken) if broken.any() else m, None, fl, None))
                if c == x + L and not GRATE[0] - .1 < c < GRATE[2]:                                # what is left of the mortar between two stones, a finger's nail under their tops
                    g.worn_block((c, 4.226, -.0985), (.0092, .134, .187), M("paver_bed"), seed=int(c * 10) % 89, r0=.0015, r1=.0036, step=.006)
            else:
                g.box(*q, m, yaw, bev=.013)
        g.box((x + L / 2, 10.70, -.092 + r.uniform(-.004, .004) + path_z(x + L / 2, 10.75)), (L - .008, .2, .19), M("kerb"), bev=.013)
        x += L
    for xa, xb in ((W.X0, GRATE[0] - .002), (GRATE[2] + .002, W.X1)):      # concrete haunch the stones are bedded in, wholly under the road: nobody looks through an open joint into the void
        g.box(((xa + xb) / 2, 4.230, -.167), (xb - xa, .150, .086), M("paver_bed"))
    # the mortar the tiles were run up against the kerb with: a pale, sandy ledge that lies bare wherever the stone over it has gone. It ends short of the drain, where drain_apron has its own
    for xa, xb in ((-3.0, GRATE[0] - .045), (GRATE[2] + .003, 2.0)):
        n, m = int((xb - xa) / .006) + 1, 8
        xs_, ys_ = np.linspace(xa, xb, n), np.linspace(4.1500, 4.1920, m)
        X_, Y_ = np.meshgrid(xs_, ys_, indexing="ij"); k_ = int(xa * 7) % 31
        Y_ = Y_ + .0042 * np.abs(wander(70 + k_, n, m, .006, .028)[:, :1]).clip(0, 1.5) * np.linspace(1, 0, m)      # no trowel ever drew its edge along a line
        g.grid(np.stack([X_, Y_, paved_z(X_, Y_) - .0062 + .0020 * wander(71 + k_, n, m, .006, .055).clip(-1.6, 1.2) + .0009 * wander(72 + k_, n, m, .006, .017)], -1), raw)
    g.obj("KERB_stones", coll, crease=30)
    relief("KERB_hero", coll, hero, 1.5)                      # the stones at his feet, their chipped paint and pitted concrete really in relief
    # DSD drain: real slotted casting over a pit
    g = Geo()
    ci = M("cast_iron_wet")                                   # rain stands on this one; every other casting keeps cast_iron
    x0, y0, x1, y1 = GRATE
    zt = -.098
    for c, q, bev, pin in W.IRON:
        g.box(c, q, ci, pin and T(*pin, 0) @ Rz(-4) @ T(-pin[0], -pin[1], 0), bev=bev)
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, -.42), (x1 - x0, y1 - y0, .02), M("pit"))
    for c, s in ((((x0 + x1) / 2, y1 + .01, -.29), (x1 - x0 + .04, .02, .30)), (((x0 + x1) / 2, y0 - .01, -.29), (x1 - x0 + .04, .02, .30)), ((x0 - .01, (y0 + y1) / 2, -.29), (.02, y1 - y0, .30)), ((x1 + .01, (y0 + y1) / 2, -.29), (.02, y1 - y0, .30))):
        g.box(c, s, M("pit"))
    # the name plate is one casting with the frame: iron runs on from its near edge into the rail at the kerb, so no slot is left open under it. A raised bead goes round it, and in it stand the letters, two millimetres of iron
    g.box(((x0 + x1) / 2, y0 + .033, zt - .0215), (x1 - x0 - .040, .034, .037), ci, bev=.002)
    xa, xb, ya, yb = x0 + .040, x1 - .040, y0 + .0435, y0 + .1085
    c_ = np.radians(np.linspace(0, 90, 5)); rc = .007
    ring = [(sx * (xb - xa) / 2 + (xa + xb) / 2 + rc * (math.cos(t + q) - sx), sy * (yb - ya) / 2 + (ya + yb) / 2 + rc * (math.sin(t + q) - sy), zt + .0002) for sx, sy, q in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 3 * math.pi / 2)) for t in c_]
    g.tube(ring, .0017, ci, 8, closed=True)
    g.add([(x, y, zt + .0003) for x, y, _ in ring], [tuple(range(len(ring)))], M("cast_iron"))      # the field between them holds the wet and the soot: smoother and blacker than the bars
    cast_letters(g, "渠務署 DSD", ((x0 + x1) / 2, (ya + yb) / 2, zt), .0470, .350, .0026, ci, M("iron_worn" if "iron_worn" in mats._linked else "alu"))      # the crowns: the same pitted iron rubbed grey (core/mats.py iron_worn); bare metal until the library has it
    for a in range(12):                                       # relief dimples
        g.lathe([(.006, 0), (.004, .002), (.0001, .0025)], ci, 8, T(x0 + .035 + a * .041, y1 - .014, zt))
    g.obj("DRAIN_dsd", coll, crease=30)
    drain_apron(coll)
    # road paint and covers
    g = Geo()
    for row in W.PAINT:
        (x, z), y, w = W.stripe(row), row[2], row[3]
        for (a, b), (za, zb) in zip(zip(x, x[1:]), zip(z, z[1:])):
            g.quad((a, y - w / 2, za[0]), (b, y - w / 2, zb[0]), (b, y + w / 2, zb[1]), (a, y + w / 2, za[1]), M(row[4]))
    g.obj("ROAD_paint", coll)
    g, ci = Geo(), M("cast_iron")
    pitch, *lug, high = W.LUG
    for cx, cy, rr in W.COVERS:
        z = road_z(cx, cy) + .003
        g.lathe(W.RIM(rr), ci, 40, T(cx, cy, z))
        for i in range(-6, 7):
            for j in range(-6, 7):
                px, py = i * pitch, j * pitch
                if px * px + py * py < (rr - .06) ** 2:
                    g.box((cx + px, cy + py, z + high - .0025), (*lug, .005), ci, T(cx + px, cy + py, 0) @ Rz(45 if (i + j) % 2 else -45) @ T(-cx - px, -cy - py, 0))
    g.obj("ROAD_covers", coll, crease=30)
    # leaves, stubs, wrappers around the Shot 02 kerb
    lf = Geo()

    def leaf(x, y, z, rz, s, m):
        P = []
        for i in range(9):
            t = i / 8
            w = .30 * math.sin(math.pi * t ** .8) * (1 - .25 * t)
            P.append([(t - .5, w * q, .06 * (abs(q) ** 1.5) + .05 * math.sin(t * 4)) for q in (-1, -.5, 0, .5, 1)])
        lf.grid(P, m, M=T(x, y, z) @ Rz(rz) @ Rx(r.uniform(-8, 8)) @ T() @ __import__("mathutils").Matrix.Scale(s, 4), uv=[[(i / 8, (q + 1) / 2) for q in (-1, -.5, 0, .5, 1)] for i in range(9)])
        lf.tube([(x + math.cos(math.radians(rz)) * s * k, y + math.sin(math.radians(rz)) * s * k, z + .002) for k in (-.5, -.62, -.72)], .0012, m, 5)
    Y, B = M("leaf_y"), M("leaf_b")
    for px, py, rz, s, m, z in ((388, 132, 60, .066, Y, -.085), (366, 212, 118, .088, B, -.085), (1198, 212, 158, .075, B, -.10), (1524, 208, 170, .064, Y, -.10),
                                (470, 281, 20, .040, Y, -.10), (287, 380, 165, .055, Y, .006), (376, 42, 70, .035, B, -.10), (424, 18, 30, .032, Y, -.10), (40, 8, 5, .055, B, -.10), (1420, 272, 10, .03, B, -.10)):
        (wx, wy, wz), _ = W.unproject(744, px, py, 2, z)
        leaf(wx, wy, road_z(wx, wy) + .006 if z < -.09 else z, rz, s, m)
    for _ in range(46):
        x, y = r.uniform(-7, 14), 4.32 + abs(r.gauss(0, .22))
        leaf(x, y, road_z(x, y) + .006, r.uniform(0, 360), r.uniform(.03, .07), r.choice((Y, B, B)))
    for _ in range(40):
        x, y = r.uniform(-6, 12), r.uniform(1.6, 3.9)
        if y > near_limit(x) + .3:
            if r.random() < .5:
                leaf(x, y, .006 + path_z(x, y), r.uniform(0, 360), r.uniform(.02, .05), r.choice((Y, B, B)))
            else:
                a = r.uniform(0, 6.3)
                lf.cyl((x, y, .007), (x + .028 * math.cos(a), y + .028 * math.sin(a), .007), .0036, M("food_white"), 7)
    lf.obj("LITTER", coll)
    # pedestrian guardrail
    ye, bk = M("rail_yellow"), M("rail_blk2")

    def railing(g, x0, x1, n, yr, post, top, mid):
        """Tubular Hong Kong kerb railing: posts and rails banded yellow and black, chipped where hawkers chain their carts."""
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            for q in range(6):
                g.cyl((x, yr, .19 * q), (x, yr, .19 * (q + 1)), post, (ye, bk)[(q + i) % 2], 24)
            g.lathe([(post + .003, 1.128), (post + .003, 1.142), (post, 1.153), (post * .62, 1.162), (.0001, 1.165)], (ye, bk)[i % 2], 24, T(x, yr, 0))
            g.lathe([(.075, 0), (.072, .010), (post + .004, .016)], bk, 18, T(x, yr, 0))
            if i < n - 1:
                xa = x + (x1 - x0) / (n - 1)
                for zz, rad, k in ((1.08, top, 6), (.60, mid, 4), (.17, mid, 4)):
                    for q in range(k):
                        g.cyl((x + (xa - x) * q / k, yr, zz), (x + (xa - x) * (q + 1) / k, yr, zz), rad, (ye, bk)[(q + i) % 2], 20)
    g = Geo()
    railing(g, *W.RAIL_X, 8, W.RAIL_Y, .032, .029, .023)      # one length, seven bays of 1.11 m, bolted down for good. Gauge read off Gold Shot 06, whose posts are .061 to .077 as thick as they are high: 64 mm tube on the posts, 58 on the rail one leans on, 46 on the two below (44, 40 and 30 up to R24: too spindly by a third)
    g.obj("GUARDRAIL", coll, crease=30)
