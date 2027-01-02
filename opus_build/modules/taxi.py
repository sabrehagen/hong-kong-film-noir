"""Toyota Crown Comfort, built as subdivision surfaces.

The tub and the cabin are quad cages lofted along the plan outline of the car;
Catmull-Clark subdivision (evaluated once at build time, then baked) gives the
finished skins, so every highlight runs in one sweep round nose and tail.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from core import heads
from core.geo import Geo, T, Rx, Ry, Rz, S, frame
from core.mats import M, printed
from core.nt import NT

AX_F, AX_R, WR, WH, HALF = 1.40, -1.385, .326, .320, .760      # axles, free radius of a tyre, height of its hub under load (the foot of it flattens on the road), hub from the centre line
XF, XR = 2.26, -2.41                                          # everything ahead of the front wheels is measured back from XF: the corner with its lamps keeps its shape wherever the nose stands, the bonnet stretches to meet it
R_ARCH = .374
ip = np.interp


def subd(P, mask=None, levels=2, closed_u=False):
    """Catmull-Clark subdivision of a grid cage. Returns vertices and quads of the baked surface."""
    P = np.asarray(P, float)
    a, b = P.shape[:2]
    fs = [(i * b + j, (i + 1) % a * b + j, (i + 1) % a * b + j + 1, i * b + j + 1) for i in range(a if closed_u else a - 1) for j in range(b - 1) if mask is None or mask[i][j]]
    me = bpy.data.meshes.new("cage")
    me.from_pydata(P.reshape(-1, 3).tolist(), [], fs)
    o = bpy.data.objects.new("cage", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("Subdivision", "SUBSURF")
    md.levels = md.render_levels = levels
    md.boundary_smooth = "ALL"
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    v = np.empty(len(m2.vertices) * 3, np.float32)
    m2.vertices.foreach_get("co", v)
    q = [tuple(p.vertices) for p in m2.polygons]
    ev.to_mesh_clear()
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    used = sorted({i for f in q for i in f})
    at = {i: n for n, i in enumerate(used)}
    return v.reshape(-1, 3)[used], [tuple(at[i] for i in f) for f in q]


def subd_mesh(v, f, levels=2):
    """Catmull-Clark for any quad mesh (garments cut from the body mesh)."""
    me = bpy.data.meshes.new("cage")
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(q) for q in f])
    o = bpy.data.objects.new("cage", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("Subdivision", "SUBSURF")
    md.levels = md.render_levels = levels
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
    a = np.empty(len(m2.vertices) * 3, np.float32)
    m2.vertices.foreach_get("co", a)
    q = [tuple(p.vertices) for p in m2.polygons]
    ev.to_mesh_clear()
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return a.reshape(-1, 3).astype(float), q


def rim_curve(path, closed=False, levels=2):
    """The same boundary rule as `subd`, so trims sit exactly on a subdivided edge."""
    p = np.asarray(path, float)
    for _ in range(levels):
        if closed:
            n, l = np.roll(p, -1, 0), np.roll(p, 1, 0)
            q = np.empty((2 * len(p), 3)); q[0::2] = (l + 6 * p + n) / 8; q[1::2] = (p + n) / 2
        else:
            q = np.empty((2 * len(p) - 1, 3)); q[0::2] = p; q[2:-1:2] = (p[:-2] + 6 * p[1:-1] + p[2:]) / 8; q[1::2] = (p[:-1] + p[1:]) / 2
        p = q
    return p


# --- plan outline of the body, nose centre -> left flank -> tail centre -------------------
def _outline():
    y = np.linspace(0, .70, 40)
    P = [(XF - .095 * (q / .70) ** 2.5, q) for q in y]
    a, c, b = np.array(P[-1]), np.array((XF - .1434, .8427)), np.array((XF - .26, .8444))      # it leaves the nose and meets the wing in their own directions: no kink at either end
    P += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b) for t in np.linspace(0, 1, 24)[1:]]
    for x in [q for q in np.linspace(1.96, -2.14, 180) if q < b[0] - .02]:
        w = .848 - .0043 * max(0, (x - 1.0) / 1.0) ** 2 - .016 * max(0, (-1.2 - x) / .94) ** 2
        P.append((x, w + .011 * (math.exp(-((x - AX_F) / .36) ** 2) + math.exp(-((x - AX_R) / .36) ** 2))))
    a, c, b = np.array(P[-1]), np.array((-2.285, .822)), np.array((XR + .058, .72))
    P += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b) for t in np.linspace(0, 1, 20)[1:]]
    P += [(XR + .058 * (q / .72) ** 2.5, q) for q in np.linspace(.70, 0, 40)]
    P = np.array(P)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.gradient(P, s, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    return P, s, np.stack([t[:, 1], -t[:, 0]], 1) * np.sign(t[:, 1:2] * 0 + 1)


OP, OS, ON = _outline()
if ON[len(ON) // 2, 1] < 0:
    ON = -ON
S_END = OS[-1]


def at(s):
    """Outline point and outward normal at arc length s (negative = right-hand side of the nose)."""
    q = abs(s)
    sg = -1 if s < 0 else 1
    p, n = np.array([ip(q, OS, OP[:, k]) for k in (0, 1)]), np.array([ip(q, OS, ON[:, k]) for k in (0, 1)])
    return np.array((p[0], p[1] * sg)), np.array((n[0], n[1] * sg)) / np.linalg.norm(n)


def s_of_y(y, tail=False):
    """Arc length where the nose (or tail) outline reaches half width y."""
    i = np.argmax(OP[:, 1] > .8475) if not tail else len(OP) - 1 - np.argmax(OP[::-1, 1] > .8475)
    return float(ip(y, OP[:i, 1], OS[:i]) if not tail else ip(-y, -OP[i:, 1], OS[i:]))


_flank = slice(np.argmax(OP[:, 0] < XF - .10), np.argmax(OP[:, 0] < -2.13))


def s_of_x(x):
    return float(ip(-x, -OP[_flank, 0], OS[_flank]))


ZT = np.polyfit([-2.30, -1.9, -1.4, -.8, 0, .8, 1.3, 1.7, 2.0, 2.2], [1.008, 1.013, 1.015, 1.015, 1.013, 1.004, .990, .970, .946, .926], 4)


def zt(x):
    """Shoulder height: one unbroken line from boot to lamps, dead straight along the doors, falling over the bonnet, more and more steeply from the front axle on."""
    return float(np.polyval(ZT, x)) - .0884 * max(0, x - 1.35) ** 3.276


INSET = [(.140, .006), (.078, -.001), (.036, -.013), (.012, -.042)]              # shoulder roll: (inward, down)
FRONT = [(.120, 0), (.048, 0), (.013, -.0010), (.0040, None)]        # and over the lamps: (inward, under the fall of the bonnet)
YS, LIP, LEDGE = .708, .862, .8765                                          # half width of the boot lid between its shoulders; height of the front edge of the skin, behind the lamps; and of the bonnet, over their bezels
GAP, BACK, BEV = .0035, .0345, .036                           # width of a shut line; how far behind the nose the raised middle of the bonnet ends, where the header of the grille lies in its cut-out; width of the step beside it
STAND = .6365                                                  # height of the seat in the top of the front bumper on which the grille stands, a thumb's breadth lower than the lamps
nose = lambda y: float(ip(abs(y), OP[:60, 1], OP[:60, 0]))      # how far forward the car reaches at half width y
sm = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, t)))


def seam(x):
    """Half width of the bonnet at x: its shut line runs along the wing a hand inside the flank, and straight on to the joint between the headlamp and the indicator."""
    return at(s_of_x(min(x, AX_F)))[0][1] - .118


def ridge(x):
    """Half width of the raised middle of the bonnet at x: from the feet of the windscreen pillars its two edges run in, dead straight, to the outer corners of the grille."""
    q = max(0, XF - .085 - x)
    return .392 + .1793 * q * q / (q + .06)


def foot(y):
    """Where the bonnet ends in front of the screen."""
    return .905 - .030 * (y / .70) ** 2


def along(x, y):
    """How far down its fall a point of the bonnet lies: at the screen that is x, at the nose it is the distance from the front edge, which runs round with the lamps."""
    return x + sm((x - .95) / (XF - 1.12)) * (XF - nose(y))


_sx = np.linspace(.60, XF - .12, 440)
SHOULDER = np.array([along(x, seam(x)) for x in _sx]), np.array([zt(x) + .0035 for x in _sx])      # height of the wing beside the shut line, by that measure
SPINE = np.polyfit([.7833, .90, 1.3669, 1.7171, 1.9506, 2.0673, 2.2255], [1.0515, 1.0505, 1.0400, 1.0120, .9790, .9580, .9120], 4)      # and of the middle of the car
RISE = lambda u: .0150 * sm((u - .90) / .44)                  # the middle stands this much over the sides, from a hand in front of the screen to the grille


def shoulder(u):
    return float(ip(u, *SHOULDER)) if u < SHOULDER[0][-1] else float(SHOULDER[1][-1] + (u - SHOULDER[0][-1]) * (SHOULDER[1][-1] - SHOULDER[1][-9]) / (SHOULDER[0][-1] - SHOULDER[0][-9]))


def bonnet(x, y, rise=0.0):
    """The bonnet at (x, y). Its two sides are one arch from wing to wing. On it stands the raised middle, its own crown a little proud of that arch, with a crisp edge down either side and a bevel a hand's breadth wide that eases out
    onto the sides. Every line along it falls more and more steeply towards the nose; nowhere does it rise again on the way out or on the way forward."""
    u, w = along(x, y), min(1, abs(y) / seam(x))
    z = shoulder(u) + (float(np.polyval(SPINE, u)) - shoulder(u) - RISE(u)) * (1 - w * w)
    if rise:
        t, a, b = min(1, max(0, (abs(y) - ridge(x)) / BEV)), .15, .42      # a tight bend at the top, a straight fall, an easy bend at the foot
        k = 1 / (1 - a / 2 - b / 2)
        z += rise * RISE(u) * (1 - k * (t * t / 2 / a if t < a else t - a / 2 if t < 1 - b else 1 - a / 2 - b / 2 - (1 - t) ** 2 / 2 / b))
    return z


def boot(x, y):
    """The same behind the rear screen: a plain lid, one arch from shoulder to shoulder with its crown on the centre line, that settles steadily towards the tail and there turns over into the panel above the lamps."""
    arch = .030 - .030 * max(0, -1.55 - x) ** 2               # 30 mm at the foot of the screen, 14 where the roll begins
    return zt(x) + INSET[0][1] + arch * (1 - (y / YS) ** 2)


SIDE = [(.905, .0098), (.886, .0052), (.872, -.0060), (.860, -.0074), (.846, .0032), (.80, .0024), (.72, -.001), (.64, .0), (.58, .0), (.50, .001), (.425, .0035), (.392, .0040), (.378, .0100), (.350, .0130), (.300, .022), (.262, .045), (.240, .11)]      # a pressed crease under the shoulder and another over the sill: each a line of light over a line of shade. The door is widest a hand above the arches and leans in from there to the glass: 3 to 4 mm that a straight-edge would miss and a street lamp does not


def side_in(x, z):
    """How far the flank stands inside the outline at height z."""
    return float(ip(z, [q[0] for q in SIDE][::-1] + [zt(x) - .044], [q[1] for q in SIDE][::-1] + [.014]))


def side_y(x, z):
    p, _ = at(s_of_x(x))
    return p[1] - side_in(x, z)


def lamp_holes(v, f):
    """Cut the grille and the four lamp openings out of the finished skin, straight along the bezels."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    for q in f:
        bm.faces.new([vs[i] for i in q])
    for nose, y0, y1, z0, z1 in ((True, .0, .384, STAND - .006, .866), (True, .404, .737, .669, .858), (False, .304, .820, .678, .880)):
        for sg in (1, -1):
            end = lambda p, m: (p.x > XF - .36 if nose else p.x < -2.2) and y0 - m < sg * p.y < y1 + m and z0 - m < p.z < z1 + m
            for co, no in (((0, sg * y0, 0), (0, 1, 0)), ((0, sg * y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
                fs = [q for q in bm.faces if end(q.calc_center_median(), .08)]
                bmesh.ops.bisect_plane(bm, geom=list({e for q in fs for e in (*q.verts, *q.edges)}) + fs, plane_co=co, plane_no=no, dist=1e-5)
            bmesh.ops.delete(bm, geom=[q for q in bm.faces if end(q.calc_center_median(), 0)], context="FACES")
    bm.verts.index_update()
    out = np.array([p.co for p in bm.verts]), [tuple(p.index for p in q.verts) for q in bm.faces]
    bm.free()
    return out


GAPS = ((.800, .0, .285, .940), (-.262, .0, .285, .940), (-1.157, .030, .66, .940))      # shut lines of the doors: x at z .70, lean, from and to height


def lid_hole(v, f):
    """Take the bonnet out of the finished skin, along its shut line."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    for q in f:
        bm.faces.new([vs[i] for i in q])
    e = GAP / 2 + .0012
    side = lambda x: seam(x) + e
    corner = foot(seam(.88)) - e
    path = [(foot(y) - e, y) for y in np.linspace(0, side(corner), 15)] + [(x, side(x)) for x in np.linspace(corner, 1.42, 24)[1:]] + [(XF - .32, side(XF - .32)), (XF + .03, side(XF + .03))]
    def cut(fs, co, no):
        bmesh.ops.bisect_plane(bm, geom=list({e for q in fs for e in (*q.verts, *q.edges)}) + fs, plane_co=co, plane_no=no, dist=1e-6)
    for sg in (1, -1):
        for a, b in zip(path, path[1:]):
            a, b = np.array(a), np.array(b); t = b - a; l = np.linalg.norm(t); t /= l
            near = lambda c: c.z > .80 and -.03 < (c.x - a[0]) * t[0] + (sg * c.y - a[1]) * t[1] < l + .03 and abs((sg * c.y - a[1]) * t[0] - (c.x - a[0]) * t[1]) < .06
            cut([q for q in bm.faces if near(q.calc_center_median())], (a[0], sg * a[1], 0), (-t[1], sg * t[0], 0))
    cut([q for q in bm.faces if (lambda c: c.x > XF - .37 and abs(c.y) < .80 and .80 < c.z < .90)(q.calc_center_median())], (0, 0, LIP - .004), (0, 0, 1))
    gone = lambda c: c.z > LIP - .004 and c.x > foot(min(abs(c.y), .75)) - e and abs(c.y) < side(c.x)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if gone(q.calc_center_median())], context="FACES")
    bm.verts.index_update()
    out = np.array([p.co for p in bm.verts]), [tuple(p.index for p in q.verts) for q in bm.faces]
    bm.free()
    return out


def lid(g, wing):
    """The bonnet itself: a pressing of its own, its edges turned down all round, lying flush in the wings (`wing`: their skin before the opening was cut). In front of its raised middle it is cut out for the header of the grille;
    on either side of that it runs on over the headlamps and rolls down onto their bezels. Returns its vertices and faces."""
    r = .0018                                                 # radius of the turned edge
    e, K0 = GAP / 2 + r, .392 + .0030 + r                     # and where the turn begins: beside the wing, and beside the header
    # columns: across the middle, down the step, over the side. Each keeps its place between ridge and shut line all the way from the screen to the nose
    A = np.r_[np.linspace(0, .80, 9), .90, .96, 1.0]
    B = np.r_[0.0, .0015, np.linspace(K0 - .392, BEV, 15)[0:], BEV + .012]
    C = np.r_[np.linspace(0, 1, 9)[1:-1], .965, .985, .994, 1.0]
    def col(j, x):
        yr = ridge(x)
        if j < len(A):
            return A[j] * yr
        j -= len(A)
        if j < len(B) - 1:
            return yr + B[j + 1]
        y0, y1 = yr + B[-1], seam(x) - e
        return y0 + (y1 - y0) * C[j - len(B) + 1]
    n, K = len(A) + len(B) - 1 + len(C), len(A) + 1           # column K is the edge of the cut-out
    kiss = lambda x: wing.ray_cast(Vector((x, seam(x) + e, 2)), Vector((0, 0, -1)))[0]
    xs = np.linspace(.86, XF - .17, 90)
    off = np.array([kiss(x).z - bonnet(x, seam(x)) for x in xs])
    for _ in range(12):
        off[1:-1] = (off[:-2] + 2 * off[1:-1] + off[2:]) / 4
    def z_at(x, y):
        w = max(0, (abs(y) - ridge(x) - BEV) / (seam(x) - ridge(x) - BEV))
        return bonnet(x, y, 1) + float(ip(x, xs, off)) * w * w
    front = lambda y: nose(y) - .004 - .007 * sm((y - .60) / .14)      # the lip over the lamps, drawn back a little to meet the wing
    T = np.r_[0, .0015, .006, .02, np.linspace(.05, .93, 52), .955, .975, .988, .9955, 1]
    roll, over = .013, np.r_[np.linspace(0, 1, 6)[1:], 1 + np.sin(np.radians(np.linspace(0, 78, 9)[1:]))]      # up to where the lip begins to roll, and round it
    P = np.zeros((len(T) + len(over), n, 3))
    for j in range(n):
        y0 = col(j, .89); x0 = foot(y0) + e
        yn = col(j, XF - .07); x1 = nose(yn) - BACK
        for i, t in enumerate(T):
            x = x0 + (x1 - x0) * t; y = col(j, x)
            P[i, j] = x, y, z_at(x, y)
        x2 = front(yn) - roll; drop = (z_at(x2 + roll, col(j, x2 + roll)) - LEDGE) / (1 - math.cos(math.radians(78)))      # every column of it, those of the step too, comes down to one level over the lamp
        for i, t in enumerate(over):
            q = max(0, t - 1); x = x1 + (x2 - x1) * min(1, t) + roll * q; y = col(j, x)
            P[len(T) + i, j] = x, y, z_at(x, y) - drop * (1 - math.sqrt(1 - q * q))
    a = len(P)
    full = np.concatenate([P[:, :0:-1] * (1, -1, 1), P], 1)   # both halves: the middle column is number n - 1
    N = 2 * n - 1; idx = lambda i, j: i * N + j
    f = [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)) for i in range(a - 1) for j in range(N - 1) if i < len(T) - 1 or max(abs(j - n + 1), abs(j - n + 2)) > K]
    v, last = full.reshape(-1, 3), len(T) - 1
    L, R = n - 1 - K, n - 1 + K                               # the two walls of the cut-out
    loop = [idx(0, j) for j in range(N)] + [idx(i, N - 1) for i in range(1, a)] + [idx(a - 1, j) for j in range(N - 2, R - 1, -1)] + [idx(i, R) for i in range(a - 2, last - 1, -1)]
    loop += [idx(last, j) for j in range(R - 1, L - 1, -1)] + [idx(i, L) for i in range(last + 1, a)] + [idx(a - 1, j) for j in range(L - 1, -1, -1)] + [idx(i, 0) for i in range(a - 2, 0, -1)]
    q = v[loop][:, :2]; d0, d1 = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
    n0, n1 = (np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) for d in (d0, d1))
    m = n0 + n1; m /= np.maximum((m * n0).sum(1, keepdims=True), .5)
    m *= -np.sign((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum())      # outwards
    used = np.zeros(len(v), bool); used[[i for k in f for i in k]] = True
    cut = np.isin(loop, [idx(i, j) for j in (L, R) for i in range(last, a)] + [idx(last, j) for j in range(L, R + 1)])      # the edges of the cut-out: their hem goes down to the level of the lamps, solid paint behind the header and past both its ends
    mid = np.isin(loop, [idx(last, j) for j in range(L + 1, R)]) * [sm((ridge(XF) + K0 - .392 - abs(y)) / .020) for y in q[:, 1]]      # the one over the header is a full round lip, not the edge of a sheet; it tightens towards its two corners
    ro, rz, low = r + .0014 * mid, r + .0032 * mid, np.where(q[:, 0] > XF - .17, LEDGE - .0022, 0)
    vs, fs, prev = [v], list(f), loop
    for t in (*np.radians((15, 30, 45, 60, 75, 90)), None):
        o, h = (ro, np.where(cut, 1, .010)) if t is None else (ro * math.sin(t), rz * (1 - math.cos(t)))
        base = sum(map(len, vs)); vs.append(np.c_[q + m * o[:, None], np.maximum(v[loop][:, 2] - h, low)]); new = list(range(base, base + len(loop)))
        fs += [(prev[k], new[k], new[(k + 1) % len(loop)], prev[(k + 1) % len(loop)]) for k in range(len(loop))]; prev = new
    v = np.concatenate(vs)
    nz = lambda k: np.cross(v[k[1]] - v[k[0]], v[k[3]] - v[k[0]])[2]
    fs = [k if up else k[::-1] for k, up in zip(fs, [nz(k) > 0 for k in f] + [None] * (len(fs) - len(f)))] if nz(f[0]) < 0 else fs
    at_ = {i: k for k, i in enumerate(sorted({i for k in fs for i in k}))}
    v, fs = v[sorted(at_)], [tuple(at_[i] for i in k) for k in fs]
    g.add(v, fs, M("cab_red"), None, True)
    # the wing turns down beside it too, and down in the gap lies black rubber
    E, xw = GAP / 2 + .0012, XF - .23
    for sg in (1, -1):
        W_ = [(x, sg * (seam(x) + E), wing.ray_cast(Vector((x, sg * (seam(x) + E + 1e-4), 2)), Vector((0, 0, -1)))[0].z) for x in np.linspace(foot(.735) - E, xw, 66)]
        for t in np.radians(np.linspace(0, 88, 16))[1:]:      # and round the corner over the lamps
            h = wing.ray_cast(Vector((xw, sg * (seam(xw) + E + 1e-4), LIP - .004)) + Vector((math.sin(t), 0, math.cos(t))) * .5, Vector((-math.sin(t), 0, -math.cos(t))))[0]
            W_.append((h.x, sg * (seam(xw) + E), h.z))
        W_ = np.array(W_); c = np.array((xw, 0, LIP - .004)); inw = np.where((W_[:, 0] > xw + 1e-4)[:, None], (c - W_) * (1, 0, 1), (0, 0, -1.0)); inw /= np.linalg.norm(inw, axis=1, keepdims=True)
        g.grid([[p + k * h - (0, sg * o, 0) for o, h in ((0, 0), (.0008, .0004), (.0012, .0012), (.0012, .010))] for p, k in zip(W_, inw)], M("cab_red"), flip=sg > 0)
        g.tube([p + k * .0062 - (0, sg * (E), 0) for p, k in zip(W_, inw)], .0032, M("trim_black"), 6)
    Y = np.linspace(-seam(.88), seam(.88), 41)
    g.tube([(foot(y), y, bonnet(foot(y), y) - .0062) for y in Y], .0032, M("trim_black"), 6)
    g.grid([[(foot(y) - E + o, y, bonnet(foot(y) - E, y) - h) for o, h in ((0, 0), (.0008, .0004), (.0012, .0012), (.0012, .010))] for y in Y], M("cab_red"))
    return v, fs


def shut_lines(v, f):
    """Open the door gaps in the finished skin: two cuts each side of the line, the strip between them pressed 4.5 mm in."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    for q in f:
        bm.faces.new([vs[i] for i in q])
    def cut(near, co, no):
        fs = [q for q in bm.faces if near(q.calc_center_median())]
        bmesh.ops.bisect_plane(bm, geom=list({e for q in fs for e in (*q.verts, *q.edges)}) + fs, plane_co=co, plane_no=no, dist=1e-6)
    for x0, k, za, zb in GAPS:
        no = Vector((1, 0, -k)).normalized()
        for d in (-.0052, -.0030, .0030, .0052):
            cut(lambda c: abs(c.x - x0 - k * (c.z - .7)) < .045 and abs(c.y) > .60 and za - .03 < c.z < zb + .03, (x0 + d, 0, .7), no)
        for p in bm.verts:
            q = p.co
            if abs(q.y) > .60 and za < q.z < zb and abs(q.x - x0 - k * (q.z - .7)) < .0038:
                q.y -= math.copysign(.0045, q.y)
    for d in (-.0045, -.0025, .0025, .0045):                  # and the foot of the doors over the sill
        cut(lambda c: -1.0 < c.x < .82 and abs(c.y) > .60 and abs(c.z - .290) < .03, (0, 0, .290 + d), (0, 0, 1))
    for p in bm.verts:
        if abs(p.co.y) > .60 and -.985 < p.co.x < .80 and abs(p.co.z - .290) < .0033:
            p.co.y -= math.copysign(.0045, p.co.y)
    bm.verts.index_update()
    out = np.array([p.co for p in bm.verts]), [tuple(p.index for p in q.verts) for q in bm.faces]
    bm.free()
    return out


def tub(g):
    x0, x1 = XF - .262, -2.10                                 # the wings and doors begin where the corner of the nose ends
    ss = np.r_[np.linspace(0, .66, 8), np.linspace(.74, s_of_x(x0), 5)[:-1], [s_of_x(x) for x in np.linspace(x0, x1, 90)], S_END - np.linspace(.98, .72, 5), S_END - np.linspace(.62, 0, 7)]
    rows = []
    for s in ss:
        p, n = at(s)
        z0 = zt(p[0])
        q = p - n * INSET[0][0]
        top = lambda f: (bonnet if p[0] > .78 else boot)(q[0], q[1] * f)
        half = [(q[0], q[1] * f, top(f)) for f in (0, .22, .44, .62, .78, .90)]
        lip = z0 + INSET[-1][1] if p[0] < XF - .36 else max(z0 + INSET[-1][1], LIP)
        zq = top(1)
        w = sm((p[0] - XF + .35) / .16)                           # the roll: the same curve all round, deeper at the tail than along the wings. Towards the lamps it draws together into a crisp edge, and the top of the wing runs on out to it in the fall of the bonnet
        for (d, h), (d1, h1) in zip(INSET, FRONT):
            o = p - n * (d + (d1 - d) * w)
            z = zq + (lip - zq) * (INSET[0][1] - h) / (INSET[0][1] - INSET[-1][1])
            half.append((*o, z + ((bonnet(o[0], abs(o[1])) + h1 if h1 is not None else LIP) - z) * w if w else z))
        for i, (z, d) in enumerate(SIDE):
            d = d + (.0045 - d) * w if i < 5 else d           # the crease under the shoulder runs out before the indicator
            half.append((*(p - n * d), min(z, lip - .018 - .006 * i) if p[0] > 1 or not i else z))      # over the nose always downwards from the lip
        half = [(x, max(y, 0), z) for x, y, z in half]
        rows.append([(x, -y, z) for x, y, z in half[::-1][:-1]] + half)
    P = np.array(rows)
    nb = P.shape[1]
    nh = nb // 2
    lo = nh + 5 + len(INSET)                                  # first flank column (left); mirrored on the right
    mask = np.ones((P.shape[0] - 1, nb - 1), bool)
    x_, z_ = P[..., 0].copy(), P[..., 2].copy()
    flank = (np.abs(np.arange(nb) - nh) >= lo - nh)[None, :] & (np.abs(P[..., 1]) > .60)
    for ax in (AX_F, AX_R):
        dx, dz = x_ - ax, z_ - WR
        r = np.hypot(dx, dz)
        inside = flank & (r < R_ARCH - .034)
        gone = inside[:-1, :-1] | inside[1:, :-1] | inside[1:, 1:] | inside[:-1, 1:]      # cells the arch takes out
        mask &= ~gone
        kept_v, del_v = np.zeros(P.shape[:2], bool), np.zeros(P.shape[:2], bool)
        for i in (0, 1):
            for j in (0, 1):
                kept_v[i:P.shape[0] - 1 + i, j:nb - 1 + j] |= ~gone; del_v[i:P.shape[0] - 1 + i, j:nb - 1 + j] |= gone
        rim = flank & kept_v & del_v                          # the cut edge itself, corner by corner, however far apart the cage lines are: nothing else is pulled
        k = np.where(rim, R_ARCH / np.maximum(r, 1e-6), 1)
        P[..., 0] = np.where(rim, ax + dx * k, P[..., 0]); P[..., 2] = np.where(rim, WR + dz * k, P[..., 2])
    c = (P[:-1, :-1] + P[1:, 1:]) / 2                         # open deck under the cabin
    mask &= ~((c[..., 0] > -1.66) & (c[..., 0] < .82) & (np.abs(c[..., 1]) < .70) & (c[..., 2] > .97))
    v, f = shut_lines(*lamp_holes(*subd(P, mask, 2)))
    wing = BVHTree.FromPolygons(v.tolist(), f)
    v, f = lid_hole(v, f)
    g.add(v, [q[::-1] for q in f], M("cab_red"), None, True)
    v2, f2 = lid(g, wing)
    skin = BVHTree.FromPolygons(v.tolist() + v2.tolist(), f + [tuple(len(v) + i for i in q) for q in f2])
    bk = M("trim_black")
    for ax in (AX_F, AX_R):                                   # rolled lips and dark wells
        for sg in (1, -1):
            pts = []
            for a in np.linspace(-13, 193, 48):
                x, z = ax + R_ARCH * math.cos(math.radians(a)), WR + R_ARCH * math.sin(math.radians(a))
                pts.append((x, sg * (side_y(x, max(z, .245)) + .0015), z))
            g.tube(pts, .0080, M("cab_red"), 8)
            g.lathe([(R_ARCH - .010, 0), (R_ARCH - .010, .34), (.0001, .34)], bk, 36, T(ax, sg * .828, WR) @ Rx(90 * sg), True, *((-13, 193) if sg > 0 else (167, 373)))      # open underneath: a well, not a drum
    g.box((0, 0, .275), (4.0, 1.42, .06), bk)
    for sg in (1, -1):                                        # chassis rails and the exhaust: daylight under the sills is a hand high, no more
        g.box((-.02, sg * .640, .195), (1.98, .07, .125), bk, bev=.008)
    g.box((-.10, 0, .205), (2.6, .30, .10), bk, bev=.01)
    return skin


def slab(g, y0, y1, z0, z1, off, dep, mat, tail=False, n=None, edge=.006, mm=None, slope=0.0):
    """A panel that follows the nose or tail outline between half widths y0..y1 (signed), standing `off` proud."""
    n = n or max(3, int(abs(y1 - y0) / .03))
    L = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        s = s_of_y(abs(y), tail) * (1 if y >= 0 else -1)
        if tail:
            p, nn = at(abs(s)); p, nn = np.array((p[0], p[1] * (1 if y >= 0 else -1))), np.array((nn[0], nn[1] * (1 if y >= 0 else -1)))
        else:
            p, nn = at(s if s else 1e-9)
        L.append((p, nn))
    uv, P = [], []
    prof = [(-dep, z0), (-edge, z0), (0, z0 + edge), (0, z1 - edge), (-edge, z1), (-dep, z1)]
    for i, (p, nn) in enumerate(L):
        e = -edge if i in (0, n) else 0
        P.append([(*(p + nn * (off + min(o, 0) + (e if o == 0 else 0) + slope * (z - z0))), z) for o, z in prof])
        uv.append([(i / n, (z - z0) / (z1 - z0)) for _, z in prof])
    flip = (y1 > y0) != tail
    g.grid(P, mat, uv=uv, flip=not flip, smooth=False)
    for q, fl in ((P[0], flip), (P[-1], not flip)):
        g.add(q, [tuple(range(6)) if fl else tuple(range(5, -1, -1))], mat)


smooth_ = sm                                                  # `sm` is a number inside bumper()
TUCK = .012, .70, .66                                         # the painted apron under the black of a bumper: how far it draws in round the corner (m), from where on (arc length from the middle of the car, outside the badges and the slots), and the share of its stand it loses along the flank. The black hangs over it there by two fingers and throws its shadow on it


def bumper(g, tail):
    """Bumper wrapped round the corner and along the flank to the wheel well, terminating concentrically with the wheel arch in a softly rounded molded edge."""
    bk, red, well = M("bumper"), M("cab_red"), M("throat")
    R_stop, r_fil = R_ARCH + .016, .022                       # 8 mm painted reveal outside the rolled arch lip, with a 22 mm tangent fillet at the upper tip
    ax = AX_R if tail else AX_F
    s_corner, L_cap = .96, .034                               # corner-to-flank transition, and molded rounded edge return length
    end_phi = np.radians((15, 30, 45, 60, 74, 84, 90))
    top = ([(-.030, .650), (.022, .648), (.058, .638), (.071, .620), (.074, .580), (.073, .520), (.068, .466), (.053, .448), (.042, .4485), (.015, .4495), (-.030, .450)]
           if not tail else
           [(-.030, .622), (.022, .620), (.058, .610), (.071, .594), (.074, .560), (.073, .510), (.068, .464), (.053, .448), (.042, .4485), (.015, .4495), (-.030, .450)])
    low = [(-.030, .447), (.015, .4475), (.042, .448), (.053, .448), (.058, .440), (.058, .426), (.057, .408), (.056, .396), (.056, .350), (.054, .338), (.046, .322), (.022, .282), (-.050, .262)]
    slot = {7: .004, 8: .004}
    z_hi = top[0][1]
    z_c = z_hi - r_fil
    dx_c = math.sqrt(max(0.0, (R_stop + r_fil) ** 2 - (z_c - WR) ** 2))
    z_tan = WR + (z_c - WR) * R_stop / (R_stop + r_fil)

    def d_stop_of_z(z, is_top):
        """Arc-length distance from nose/tail center to the wheel-arch-aligned stop curve (with C1 tangent fillet at the upper corner)."""
        if is_top and z > z_tan:
            dx = dx_c - math.sqrt(max(0.0, r_fil * r_fil - (z - z_c) ** 2))
        else:
            dx = math.sqrt(max(0.0, R_stop * R_stop - (z - WR) ** 2))
        x = (ax - dx) if tail else (ax + dx)
        s = s_of_x(x)
        return (S_END - s) if tail else s

    seat = lambda y: 0 if tail else 1 - smooth_((abs(y) - .4015) / .015)      # in front its top is let in over the width of the grille, which stands down in there; the lip before it runs straight on
    ends_ = [] if tail else [s_of_y(y) * k for y in (.3940, .4015, .4065, .4115, .4165, .4240) for k in (1, -1)]
    mid_st = [("mid", float(s), 0.0, False) for s in sorted([*np.linspace(-s_corner, s_corner, 45), *ends_])]
    cap_st = lambda sg: [("side", sg, float(t), False) for t in np.linspace(0, 1, 9)[1:]] + [("cap", sg, float(ph), False) for ph in end_phi] + [("cap", sg, math.pi / 2, True)]
    st = cap_st(-1)[::-1] + mid_st + cap_st(1)
    for prof, m in ((top, bk), (low, red)):
        is_top = prof is top
        P = []
        for kind, a1, a2, tk in st:
            row = []
            for j, (o, z) in enumerate(prof):
                ds_stop, z0 = d_stop_of_z(z, is_top), z
                ds_cap0 = max(s_corner + .02, ds_stop - L_cap)
                if kind == "mid":
                    sg, d_arc, t_side, k_end = (1.0 if a1 >= 0 else -1.0), abs(a1), 0.0, 1.0
                elif kind == "side":
                    sg, t_side, k_end = a1, a2, 1.0
                    d_arc = s_corner + t_side * (ds_cap0 - s_corner)
                else:
                    sg, ph, t_side = a1, a2, 1.0
                    d_arc = (ds_stop - .002) if tk else (ds_cap0 + L_cap * math.sin(ph))
                    k_end = 0.0 if tk else math.cos(ph)
                s_val = sg * ((S_END - d_arc) if tail else d_arc)
                p, n = at(s_val if abs(s_val) > 1e-9 else 1e-9)
                sm = t_side * t_side * (3.0 - 2.0 * t_side)
                flank_scale = 1.0 - (.46 if is_top else TUCK[2]) * sm
                tuck = 0.0 if is_top else TUCK[0] * smooth_((d_arc - TUCK[1]) / (s_corner - TUCK[1]))
                open_ = (not is_top) and (not tail) and kind == "mid" and (abs(p[1]) < .345 or .47 < abs(p[1]) < .64)
                o_skin = -side_in(p[0], z)
                o_tuck = o_skin - (.014 if tk else .004)
                o_raw = (slot.get(j, o) if open_ else o) - .004 - tuck
                if o_raw <= o_tuck:
                    o_ = min(o_raw, o_tuck)
                else:
                    o_flank = o_skin + (o_raw - o_skin) * flank_scale
                    o_ = o_tuck + (o_flank - o_tuck) * k_end
                if is_top and j < 2 and kind == "mid":
                    z = z0 + (STAND - .0005 - z0) * seat(p[1])
                row.append((*(p + n * o_), z))
            P.append(row)
        v, f = subd(P, None, 2)
        g.add(v, [q if tail else q[::-1] for q in f], m, None, True)
    if not tail:
        for y0, y1 in ((-.335, .335), (.482, .628), (-.628, -.482)):
            slab(g, y0, y1, .350, .398, .0035, .01, well, n=12, edge=.001)
            for z in (.363, .3745, .386) if y0 == -.335 else ():      # three bars across the radiator
                slab(g, y0, y1, z, z + .0035, .030, .012, M("trim_black"), n=16, edge=.001)


# --- cabin -------------------------------------------------------------------------------
RC = (.104, .044)                                             # corner radius of the glasshouse at the waist, and how much rounder it gets by the roof
Z0, ZR = .996, 1.472                                          # waist and cant rail
SK = np.array([0, .10, .40, .455, .74, .765, .86, 1.0])       # A post | front door | B post | rear door | bar | quarter light | C post
XK0 = np.array([None, .660, -.275, -.350, -1.045, -1.068, -1.335, None], object)
XK1 = np.array([None, .155, -.312, -.382, -1.030, -1.050, -1.205, None], object)


def doorway(skin, ring, d, n=460):
    """An open line on a skin, `d` metres outside the open line `ring`, measured over the metal: up one post, along over the doors, down the other. Returns its points, evenly spaced, the way out of the skin at each, the way away from
    the doors over it, and how far in from its nearer end each lies."""
    def even(q, n):
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        return np.stack([np.interp(np.linspace(0, l[-1], n), l, q[:, k]) for k in range(3)], 1)

    def soft(a, k):
        for _ in range(k):
            a = np.r_[a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]]
        return a
    walk = lambda q: np.array([skin.find_nearest(Vector(p))[0] for p in q])
    mid = ring.mean(0)

    def ways(q):
        t = unit(np.gradient(q, axis=0)); m = np.array([skin.find_nearest(Vector(p))[1] for p in q]); m *= np.sign(m[:, 1:2])
        m = unit(soft(m, 12)); m = unit(m - (m * t).sum(1, keepdims=True) * t); u = np.cross(m, t)
        return m, u * np.sign((u * (q - mid)).sum())
    q = walk(even(rim_curve(ring, False, 3), n))
    for _ in range(round(d / .0005)):
        q = walk(q + ways(q)[1] * .0005)
    for _ in range(3):
        q = walk(soft(even(q, n), 6))
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return (q, *ways(q), np.minimum(l, l[-1] - l))


def seated(skin, q, n, w, prof, tip):
    """The section `prof` = (across, height) swept along the line q on a skin. Every single point of it is felt for on the metal and stands its own height over the place it was found at, so it follows the crown of the roof without
    a gap under it and nothing of the roof comes up through it. Over its last finger's breadth (`tip`: how far in from the nearer end) it dips into the paint."""
    out, e = [], np.sqrt(np.clip(1 - np.clip(1 - tip / .012, 0, 1) ** 2, 0, 1))
    for a, h in prof:
        p = np.array([skin.find_nearest(Vector(x))[0] for x in q + w * a])
        for _ in range(3):                                    # the skin is flats a finger wide: a highlight along the hem must not see them
            p = np.r_[p[:1], (p[:-2] + 2 * p[1:-1] + p[2:]) / 4, p[-1:]]
        out.append(p + n * (h * e - .0012 * (1 - e))[:, None])
    return np.array(out).transpose(1, 0, 2)


def cabin(g, skin):
    sil, bk, ch, gl = M("taxi_silver"), M("trim_black"), M("chrome"), M("car_glass")
    nf, nc, ns = 7, 3, 28
    side = np.unique(np.r_[np.linspace(0, 1, ns + 1), SK].round(4))
    keep = [0.0]
    for q in side[1:]:                                        # drop cage lines that crowd a pillar edge
        if q in SK.round(4):
            while keep[-1] not in SK.round(4) and q - keep[-1] < .018:
                keep.pop()
            keep.append(q)
        elif q - keep[-1] > .018:
            keep.append(q)
    side = np.array(keep)
    ns = len(side) - 1
    # the back post, round from the quarter light to the back screen: half a metre at the waist, a quarter at the roof. A flat flank with a quarter circle set against it will not do. The flank runs out going up, so the way it faces drifts, and a lamp
    # that shines up the middle of it swings over to the window halfway, as if the metal were dented there. Here each column of the post faces one way from the waist to the roof: at every height the post is the same two turns, a slow one off the doors
    # and a round one behind it, mixed in other shares, and what is reflected in it runs up it in one straight line
    turn = np.radians(np.linspace(90.8, 172.0, 813))          # which way it faces: 90 straight out, 180 straight back. It leaves the doors and meets the screen in their own directions
    way = lambda r: np.r_[[(0.0, 0.0)], np.cumsum((r[1:] + r[:-1])[:, None] / 2 * np.stack([np.diff(np.cos(turn)), np.diff(np.sin(turn))], 1), axis=0)]      # the plan of a curve of radius r(turn)
    slow, full = way((1 + (turn - turn[0]) / math.radians(3.0)) ** -2), way(np.ones(len(turn)))      # the slow one tightens at an even rate all the way into the round one. When it died away as an exponential the metal went from flat to round within a hand, and a crease of light stood there
    shares = lambda d: np.linalg.solve(np.stack([slow[-1], full[-1]], 1), d)      # so much of either brings one from the light to the screen, d further on
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.tensordot(shares((-.365, -.130)), np.stack([slow, full]), 1), axis=0), axis=1))]
    posts = [int(np.abs(run - q).argmin()) for q in np.linspace(0, run[int(np.abs(turn - math.radians(144)).argmin())], 9)[1:]]      # eight columns, evenly spaced at half height; the back screen begins at the last

    def outline(v):
        xf, xr = .845 + (.205 - .845) * v ** 1.06, -1.840 + (1.840 - 1.432) * v ** 1.10
        b, rc = .796 + (.622 - .796) * v ** 1.16 + .012 * math.sin(math.pi * v), RC[0] + RC[1] * v
        z = Z0 + (ZR - Z0) * v
        bow, P = .085 - .015 * v, []
        for t in np.linspace(0, 1, nf + 1)[:-1]:
            y = t * (b - rc)
            P.append((xf + bow * (1 - (y / b) ** 2), y))
        x0 = xf + bow * (1 - ((b - rc) / b) ** 2)
        room = .66 * (x0 - (XK0[1] + (XK1[1] - XK0[1]) * v))      # the front post narrows towards the roof. Its round may take two thirds of what lies between the screen and the front edge of the door light, never more: a full quarter circle ran 7 cm past that edge up there, and the skin
        rf = (rc ** -10 + room ** -10) ** -.1                     # turned back on itself in a fold that showed as a dark line down the post and right across the dome of the roof
        for t in np.linspace(0, 1, nc + 1)[:-1]:
            a = t * math.pi / 2
            P.append((x0 - rf + rf * math.cos(a), b - rc + rc * math.sin(a)))
        xk = np.array([x0 - rf] + [p + (q - p) * v for p, q in zip(XK0[1:-1], XK1[1:-1])] + [xr + rc], float)
        for t in side[side < SK[6] + .001]:
            P.append((ip(t, SK, xk), b + .010 * math.sin(math.pi * t)))
        a = np.array(P[-1]); j, k = shares(np.array((xr, b - rc)) - a)
        P += [tuple(a + j * slow[i] + k * full[i]) for i in posts]
        for t in np.linspace(1, 0, nf + 1):
            y = t * (b - rc)
            P.append((xr - .060 * (1 - (y / b) ** 2) + .060 * (1 - ((b - rc) / b) ** 2), y))
        return [(x, y, z) for x, y in P]
    vs = np.array([-.10, .0, .034, .19, .37, .55, .73, .890, .930, 1.0])
    v0, v1 = 2, 7
    half = np.array([outline(max(v, 0)) for v in vs]).transpose(1, 0, 2)
    half[:, 0, 2] = Z0 - .03
    c0 = nf + nc
    col = lambda k: c0 + int(np.abs(side - SK[k]).argmin())
    n = len(half)
    WIN = [(0, nf + 1)] + [(col(a), col(b)) for a, b in ((1, 2), (3, 4), (5, 6))] + [(n - 1 - nf - 1, n - 1)]
    # full ring: left half then mirrored right half
    ring = np.concatenate([half, half[-2:0:-1] * (1, -1, 1)])
    N = len(ring)
    is_glass = np.zeros((N, len(vs) - 1), bool)
    for a, b in WIN:                                          # the lights in the doors and the back screen run on down behind what they stand on: no corner of theirs shows
        is_glass[a:b, (v0 if a == 0 else 1):v1] = True
    for i in range(n - 1):
        is_glass[(N - 1 - i) % N] = is_glass[i]
    top = ring[:, -1]                                         # crowned roof inside the cant rail
    cx = np.clip(top[:, 0], -1.02, -.20)
    roof = [ring[:, j] for j in range(len(vs))]
    for t, h in ((.10, .034), (.24, .058), (.48, .078), (.74, .087), (1.0, .090)):
        q = top * (1 - t)
        q[:, 0] = top[:, 0] * (1 - t) + cx * t
        q[:, 2] = ZR + h
        roof.append(q)
    P = np.stack(roof, 1)
    mk = np.ones((N, P.shape[1] - 1), bool)
    mk[:, :len(vs) - 1] = ~is_glass
    v, f = subd(P, mk, 3, closed_u=True)                      # flats a finger wide showed as upright streaks where the back post turns tightest, 0.4 degrees from one to the next: a step finer they are gone
    g.add(v, f, sil, None, True)
    pillars = BVHTree.FromPolygons(v.tolist(), f)
    ctr = np.array((-.5, 0, 0))
    G = P[:, :len(vs)].copy()
    d = G - ctr
    d[..., 2] = 0
    d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-6)
    v, f = subd(G - d * .008, is_glass, 2, closed_u=True)
    for m, back in ((gl, False), (M("car_glass_rear"), True)):      # the back screen is tinted dark
        fs = [q for q in f if (np.mean([v[i][0] for i in q]) < -1.365) == back]
        ids = sorted({i for q in fs for i in q}); at_ = {i: n_ for n_, i in enumerate(ids)}
        g.add(np.asarray(v)[ids], [tuple(at_[i] for i in q) for q in fs], m, None, True)

    def on_lid(c):
        """Where the outside of column c (a fraction runs between two of them) comes down on the skin of the car."""
        i = min(int(c), n - 2); lo, hi = 0.0, .30
        at_ = lambda v: (lambda q: np.array(q[i]) * (1 - c + i) + np.array(q[i + 1]) * (c - i))(outline(v))
        for _ in range(24):
            v = (lo + hi) / 2; q = at_(v); h = skin.ray_cast(Vector((q[0], q[1] + .002, 2)), Vector((0, 0, -1)))[0]
            lo, hi = (lo, v) if h is None or q[2] > h.z + .003 else (v, hi)
        return at_(hi)
    for a, b in WIN:                                          # rubber, then a thin bright trim round every light
        if a == 0 or b == n - 1:                              # a screen stands on the bonnet or on the boot: its rubber lies along the line where the glass meets the lid, and the bright trim comes down to it on either side
            c1, c2 = (b, 0) if a == 0 else (a, n - 1)         # from its corner to the middle of the car
            low = [on_lid(c) for c in np.linspace(c1, c2, 4 * abs(c2 - c1) + 1)]
            arch = [P[c1, v0 + 1] * t + low[0] * (1 - t) for t in (.12, .4)] + [P[c1, j] for j in range(v0 + 1, v1 + 1)] + [P[c, v1] for c in (range(b - 1, -1, -1) if a == 0 else range(a + 1, n))]
            arch += [p * (1, -1, 1) for p in arch[-2::-1]]
            loops = [(arch + [p * (1, -1, 1) for p in low[:-1]] + low[:0:-1] + [low[0]], [low[0]] + arch + [low[0] * (1, -1, 1)])]
        else:                                                 # the lights in the doors: the frame goes up, over and down again, and both its feet end in the belt
            lp = [P[b, j] for j in range(v0, v1 + 1)] + [P[c, v1] for c in range(b - 1, a - 1, -1)] + [P[a, j] for j in range(v1 - 1, v0 - 1, -1)]
            loops = [(None, lp), (None, [p * (1, -1, 1) for p in lp])]
        for shut, open_ in loops:
            for path, off, r, m in ((shut or open_, -.001, .0085, bk), (open_, .0070, .0040, ch)):      # the bead rides 8 mm over the middle of the rubber. At 7.5 its two flanks lay exactly in the face of the rubber, and all along the back post one cut in and out of the other
                q = rim_curve(path, path is shut, 4)
                o = q - ctr
                o[:, 2] = 0
                o /= np.linalg.norm(o, axis=1, keepdims=True)
                if shut:                                      # over a screen the metal lies back at forty-five degrees: pushed straight out, the trim stood 17 mm clear of it there, and from the side the back of the roof ended in a hook. It goes down into the edge of the
                    k = np.clip((q[:, 2] - Z0) / (P[0, v1, 2] - Z0) * 2.2 - 1.15, 0, 1)[:, None]; k = k * k * (3 - 2 * k)      # roof instead, square to the skin, two millimetres of it left standing
                    nn = np.array([pillars.find_nearest(Vector(p))[1] for p in q]); nn *= np.sign((nn * o).sum(1, keepdims=True))
                    for _ in range(24):
                        nn = (np.roll(nn, 1, 0) + 2 * nn + np.roll(nn, -1, 0)) / 4
                    o = o * (1 - k) * off + nn / np.linalg.norm(nn, axis=1, keepdims=True) * k * (-.0066 if m is bk else -.0006)
                    if m is ch:                               # and the bright bead moves up on to the paint, clear of the rubber
                        o += k * .0062 * unit(np.cross(np.cross(nn, (0, 0, 1.0)), nn))
                    g.tube(q + o, r, m, 14, closed=path is shut)
                    continue
                g.tube(q + o * off, r, m, 14, closed=path is shut)
    # the belt: from the front edge of the front light to the rear edge of the quarter light, and no further. A bright strip that sits down on the shoulder of the doors, and over it the rubber that wipes the glass; frames and bars stand in it.
    # Its two ends are cut along the pillars: the outer edge of the frame that comes down there runs on through rubber and bright strip to the paint in one straight line, and there they sink into the skin of the pillar
    row, zb = half[c0:c0 + ns + 1, v0][::-1], half[c0, v0, 2]      # the wall at the foot of the glass, from the back forwards
    post = lambda k, z: XK0[k] + (XK1[k] - XK0[k]) * (z - Z0) / (ZR - Z0)      # the edge of a light at height z, and on below its foot
    rubber = ((-.0105, -.016), (-.0105, .0065), (-.0088, .0090), (-.0045, .0102), (.0050, .0090), (.0096, .0070), (.0115, .0035), (.0115, None))
    bright = [(.0098 + .0055 * math.cos(t), -.0060 + .0055 * math.sin(t)) for t in np.radians(np.linspace(110, 0, 8))] + [(.0153, None), (.0090, None)]
    ends = np.array((0, .0003, .0011, .0025, .0045, .0070, .0100))
    runs = [(0, d) for d in ends] + [(t, None) for t in np.linspace(0, 1, 70)] + [(1, d) for d in ends[::-1]]      # rings: so far from the rear end, a share of the way between, so far from the front end
    for m, prof, da, db in ((bk, rubber, .0092, .0120), (M("chrome_satin"), bright, .0080, .0106)):      # half round, so that it finds a lamp to shine by from wherever one looks; its ends go back into the rubber
        for sg in (1, -1):
            Q = []
            for t, d in runs:
                e, ring = 1.0 if d is None else math.sqrt(1 - (1 - d / .0100) ** 2), []
                for o, h in prof:
                    z = zb + (-.012 if h is None else h * (.4 + .6 * e) if h > 0 else h)
                    for _ in range(3 if h is None else 1):    # the foot of it stands where the shoulder is, and the shoulder falls towards the nose
                        xa, xb = post(6, z) - da, post(1, z) + db
                        x = xa + .016 + (xb - xa - .032) * t if d is None else xb - d if t else xa + d
                        y = float(ip(x, row[:, 0], row[:, 1]))
                        if h is None:
                            z = skin.ray_cast(Vector((x, sg * (y + .0153 * e), 2)), Vector((0, 0, -1)))[0].z - .0015
                    if e < 1:                                 # at the very end it lies in the face of the pillar, at whatever height
                        w = pillars.ray_cast(Vector((x, sg * 1.2, z)), Vector((0, -sg, 0)))[0]
                        y += (1 - e) * ((sg * w.y if w and abs(sg * w.y - y) < .03 else y) - .0004 - y)
                    ring.append((x, sg * (y + (o * e if o > 0 else o)), z))
                Q.append(ring)
            g.grid(Q, m, closed_v=True, flip=sg > 0)
    # the drip channel. The roof of this car is one pressing that rolls down over the cant rail and ends in a hem: up the front post, along over both doors, down beside the quarter light, a finger's breadth outside their frames all the way, and
    # under it the dark joint of the doors. Both ends run on down behind the shoulder. Nothing crosses the windscreen or the back screen: there the same skin goes straight into the rubber of the glass. (A rail right round the roof, as it was in
    # R24 and R25, stands by itself on the smooth metal and is read as a wire.) The hem rises out of the skin so slowly that one cannot say where, and turns under in a small round lip
    a0, b0 = col(1), col(6)
    door = [P[a0, j] for j in range(0, v1 + 1)] + [P[c, v1] for c in range(a0 + 1, b0)] + [P[b0, j] for j in range(v1, -1, -1)]
    rail, n_, up_, tip = doorway(pillars, np.array(door), .0265)
    hem = [(a, .0044 * ((a + .0230) / .0222) ** 2 - .00025) for a in (-.0230, -.0190, -.0150, -.0115, -.0085, -.0058, -.0036, -.0018)] + [(-.0004, .0041), (.0010, .0043), (.0022, .0038), (.0029, .0028), (.0031, .0014), (.0029, -.0012)]
    joint = [(.0027, -.0010), (.0028, .0007), (.0042, .0005), (.0060, .0006), (.0066, -.0012)]
    for sec, m in ((hem, sil), (joint, bk)):
        Q = seated(pillars, rail, n_, -up_, sec, tip)
        g.grid(Q, m, flip=True); g.grid(Q * (1, -1, 1), m)
    for z in np.linspace(.16, .76, 9):                        # rear screen heater wires
        i = np.linspace(-.44, .44, 9)
        lv = [outline(z)[-1][0] + .060 * ((q / .62) ** 2) * .9 + .014 for q in i]
        g.tube([(x, q, Z0 + (ZR - Z0) * z) for x, q in zip(lv, i)], .0007, M("seat_dark"), 4)


def bowl(g, m, hw, hh, dep, mat, e=2.6):
    """Rectangular reflector well: a stepped paraboloid opening towards local +Z, rim in the plane z = dep."""
    rows, uv = [], []
    for i in range(29):
        u = -1 + i / 14
        row, q = [], []
        for j in range(21):
            v = -1 + j / 10
            rr = max(abs(u) ** e + abs(v) ** e, 1e-9) ** (1 / e)
            row.append((u * hw, v * hh, dep * min(1, rr) ** 2 + .0010 * math.floor(rr * 5))); q.append((u, v))
        rows.append(row); uv.append(q)
    g.grid(rows, M(mat), M=m, uv=uv)


PRISM = (.0135, .0120)                                        # pitch of the prisms moulded into a tail lens: across, and up (core/mats.py counts on it)


def on_tail(sg, y, z, o):
    """A point `o` proud of the outline of the tail at half width y."""
    p, n = at(s_of_y(y, True)); p = p + n * o
    return p[0], sg * p[1], z


def lamp_well(g, sg, a, b, z0, z1, mat):
    """The reflector behind one lens of a tail lamp. It follows the car round its corner and comes right up to the lens on all four sides, so that from wherever one looks past the edge of the lens one sees a lit wall, never a hole. Its floor is a
    paraboloid pressed in steps: three chambers across, two up, each with a dish and upright flutes of its own. UV runs from -1 to 1 over the whole of it, as in bowl()."""
    U, V = np.linspace(-1, 1, 49), np.linspace(-1, 1, 29)
    Q, uv = [], []
    for u in U:
        row, q = [], []
        for v in V:
            rr = (abs(u) ** 5 + abs(v) ** 5) ** .2
            c, r = (u * 1.5) % 1.0 * 2 - 1, (v * 1.0) % 1.0 * 2 - 1      # where in its chamber
            d = -.0400 + .0235 * rr ** 2 + .0034 * math.floor(rr * 3.999) / 3 + .0052 * (c * c + .8 * r * r) * (1 - rr ** 6) * .5 + .0011 * abs(math.sin(u * 8 * math.pi)) * (1 - rr ** 8)
            if rr > .985:
                d = .0052
            row.append(on_tail(sg, (a + b) / 2 + u * (b - a) / 2, (z0 + z1) / 2 + v * (z1 - z0) / 2, d)); q.append((u * sg, v))
        Q.append(row); uv.append(q)
    g.grid(Q, M(mat), uv=uv, flip=sg > 0)


def lamp_lens(g, sg, a, b, z0, z1, m):
    """One pane of a tail lamp: acrylic with prisms moulded into it, upright ribs that stand a good millimetre proud and shallower ones across them, rolled over at its four edges into the seam beside it."""
    def axis(p, q, pitch):                                    # five points to a rib, and the rolled edge
        x = np.arange(math.ceil(p / pitch * 5), math.floor(q / pitch * 5) + 1) * pitch / 5
        return np.r_[p, p + .0008, p + .0020, x[(x > p + .0030) & (x < q - .0030)], q - .0020, q - .0008, q]
    Y, Z_ = axis(a, b, PRISM[0]), axis(z0, z1, PRISM[1])
    rib = lambda x, pitch: abs(math.sin(math.pi * x / pitch)) ** .7
    edge = lambda x, p, q: math.sqrt(max(0.0, 1 - max(0.0, 1 - min(x - p, q - x) / .0026) ** 2))
    Q = [[on_tail(sg, y, z, .0062 + min(edge(y, a, b), edge(z, z0, z1)) * (.0022 + .0013 * rib(y, PRISM[0]) + .0007 * rib(z, PRISM[1]))) for z in Z_] for y in Y]
    g.grid(Q, m, flip=sg > 0)


def badge(g, m, k=1.0, mt="car_chrome"):
    ch = M(mt)
    for a, b, dz in ((.046, .031, 0), (.017, .031, 0), (.041, .012, .013)):
        g.tube([(a * k * math.cos(t), b * k * math.sin(t) + dz * k, 0) for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)], .0038 * k, ch, 8, closed=True, M=m)


def loft(g, rings, spans, M=None):
    """A solid skin through closed rings of one count, first and last of them closed. `spans`: (ring from, ring to, material), in order; its outside is found by its volume."""
    R = np.asarray(rings, float); k, n = R.shape[:2]
    c = R.reshape(-1, 3).mean(0)
    vol = sum(np.einsum("ij,ij->i", R[i] - c, np.cross(np.roll(R[i], -1, 0) - c, np.roll(R[i + 1], -1, 0) - c) + np.cross(np.roll(R[i + 1], -1, 0) - c, R[i + 1] - c)).sum() for i in range(k - 1))
    s = 1 if vol > 0 else -1
    for a, b, m in spans:
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)[::s] for i in range(b - a) for j in range(n)]
        g.add(R[a:b + 1].reshape(-1, 3), f, m, None, True, M)
    g.add(R[0], [tuple(range(n))[::-s]], spans[0][2], None, False, M); g.add(R[-1], [tuple(range(n))[::s]], spans[-1][2], None, False, M)


BRUSHED = "chrome_dull"                                       # one metal for the whole mirror and for the door pulls: brushed chrome, so nearly all metal that it has lights and darks of its own. Paint mixed into it (chrome_satin) reads as grey plastic


def fender_mirror(g, skin, sg):
    """A mirror on the wing itself, a thumb's breadth outboard of the bonnet's shut line: a black rubber boot round the foot and no higher, a flat stalk leaning back and out of it, stout at the root and drawn in towards the neck, and a hood, wider than it is tall, round at the back
    like a cup, with a rolled bezel round its mouth and a convex glass in it. Stalk, shell and bezel are brushed chrome, bright but no mirror: only the boot is black.
    The stalk goes into the shell a little inboard of its middle and tapers all the way up, so that its outer flank stands upright: leaning out, it had nothing to mirror in Shot 04 but the dark kerb, and was as black as its boot."""
    sh, bk = M(BRUSHED), M("trim_black")
    q, n = skin.ray_cast(Vector((1.70, sg * .7920, 2)), Vector((0, 0, -1)))[:2]
    n = n if n.z > 0 else -n
    e1 = Vector((1, 0, -n.x / n.z)).normalized(); e2 = n.cross(e1).normalized(); q = np.array(q); n, e1, e2 = np.array(n), np.array(e1), np.array(e2)
    th = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    oval = lambda a, b, k=2.6: np.stack([a * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** (2 / k), b * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** (2 / k)], 1)
    rings = []      # the boot: a flange that follows the wing whichever way that falls, a groove, and a collar that tapers up round the foot of the stalk and closes on it with a soft lip
    for a, b, h, w in ((.0600, .0300, -.0040, 0), (.0600, .0300, .0028, 0), (.0596, .0296, .0043, 0), (.0586, .0286, .0052, 0), (.0558, .0274, .0055, 0), (.0548, .0268, .0062, .1), (.0542, .0265, .0080, .25), (.0528, .0261, .0112, .55),
                       (.0510, .0256, .0150, .85), (.0500, .0253, .0172, 1), (.0488, .0246, .0187, 1), (.0468, .0231, .0193, 1), (.0438, .0207, .0189, 1), (.0400, .0185, .0171, 1)):
        O = oval(a, b) @ np.stack([e1, e2])
        rings.append([(1 - w) * np.array((x, y, skin.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0].z + h)) + w * (q + n * h + o) for (x, y, _), o in zip(q + O, O)])
    loft(g, rings, [(0, len(rings) - 1, bk)])
    # the shell stands in its own axes: across (outboard), up, and out of the glass (backwards, turned a little in towards the driver)
    t = math.radians(14 if sg > 0 else 9)
    Z_ = np.array((-math.cos(t), -sg * math.sin(t), -.05)); Z_ /= np.linalg.norm(Z_); X_ = np.array((-math.sin(t), sg * math.cos(t), 0)); Y_ = np.cross(Z_, X_); Y_ *= np.sign(Y_[2])
    c = q + (-.134, sg * .0260, .1445)                       # no further out than this: cabs pass each other with a hand's breadth between them, and the mirrors of both are in it
    top = c - X_ * .015 - Y_ * .052 - Z_ * .0315
    root, neck = np.array((.0360, .0240)), np.array((.0225, .0185))      # half the stalk along the car and across it, where it leaves the rubber and where it goes into the shell
    rings = [q + n * h + oval(*root, 2.6) @ np.stack([e1, e2]) for h in (.0100, .0152)]
    p0, ex, ey = q + n * .0152, np.array((1.0, 0, 0)), np.array((0, sg * 1.0, 0)) * np.sign(e2[1] * sg)
    for u in np.linspace(0, 1, 21)[1:]:
        w = min(1, u * 2.5)
        fx, fy = e1 * (1 - w) + ex * w, e2 * (1 - w) + ey * w
        rings.append(p0 + (top - p0) * u + oval(*(neck + (root - neck) * (1 - u) ** 1.3), 2.6) @ np.stack([fx, fy]))
    rings.append(rings[-1] + Y_ * .020)                       # and on up inside the shell
    loft(g, rings, [(0, len(rings) - 1, sh)])
    def rr(hw, hh, r):
        A = np.radians(np.linspace(0, 90, 11)); C = [(hw - r + r * math.cos(a), hh - r + r * math.sin(a)) for a in A]
        half = C + [(x, hh) for x in np.linspace(hw - r, r - hw, 8)[1:-1]] + [(-x, y) for x, y in C[::-1]] + [(-hw, y) for y in np.linspace(hh - r, 0, 4)[1:]]
        return np.concatenate([half, -np.array(half)])
    HW, HH, RC_, D, RB = .0885, .0625, .033, .0860, .0460      # half the width and height of the hood, the radius of its corners; its depth, and the radius over which its back comes round: a cup, and from the side as deep as it is half high. The bezel stands 2 mm outside it, so the whole is no wider than it ever was
    prof = [(D, None, k) for k in (.10, .30, .50, .70, .86, .95)]      # the back: a shallow dome
    prof += [(D - RB + RB * math.sin(f), .0030 + RB * (1 - math.cos(f)), None) for f in np.radians((84, 76, 68, 60, 52, 44, 36, 28, 20, 12))] + [(.0330, .0031, None), (.0240, .0030, None), (.0170, .0030, None), (.0158, .0036, None)]
    hood = len(prof)
    prof += [(.0150, .0030, None), (.0140, .0008, None), (.0122, -.0010, None), (.0098, -.0020, None), (.0072, -.0020, None), (.0046, -.0011, None), (.0024, .0006, None), (.0010, .0026, None), (.0004, .0044, None), (.0008, .0060, None), (.0022, .0070, None)]      # the bezel: a bright rolled bead round the mouth, with a groove behind it where the hood goes in. Its crest has been polished through to the brass and nickel by forty years of wiping: a hair line that is light from wherever one looks
    rim = len(prof)
    prof += [(.0040, .0072, None), (.0042, .0090, None), (.0036, .0092, None)]      # a thread of black rubber, and the glass in it
    seat = len(prof)
    prof += [(.0036, .0092, k) for k in (.90, .76, .60, .42, .24, .08)]      # the glass is convex, as they are out on a wing
    rings = []
    for n_, (d, i, k) in enumerate(prof):
        w = i if i is not None else .0030 + .895 * RB
        P = rr(HW - w, HH - w, RC_ - .42 * w) * (k or 1)
        u = (max(d, 0) / D) ** 2; P = P * np.stack([np.ones(len(P)), np.where(P[:, 1] < 0, 1 - .19 * u, 1 - .05 * u)], 1)      # a little chin: underneath it draws up towards the back
        r2 = (P[:, 0] / HW) ** 2 + (P[:, 1] / HH) ** 2
        d = d - .0070 * r2 * sm((d - .044) / .040) if n_ < seat else d - .0046 * np.maximum(1 - r2 / 1.62, 0)      # the back is crowned, one easy curve over the whole of it; the glass swells by 4 mm
        rings.append(c + P[:, :1] * X_ + P[:, 1:] * Y_ - np.multiply.outer(d * np.ones(len(P)), Z_))
    m = len(rings); loft(g, rings, [(0, hood - 1, sh), (hood - 1, hood + 4, M("car_chrome")), (hood + 4, rim - 3, M("chrome_satin")), (rim - 3, rim - 1, M("car_chrome")), (rim - 1, seat - 1, bk), (seat - 1, m - 1, M("mirror"))])


def seats_badge(where):
    """5 SEATS: a half-moon enamel plate, screwed to the bumper front or rear, or a transfer on both front wings."""
    g = Geo()
    if where == "wing":
        for sg in (1, -1):
            a, b = (.985 - .1435, .985 + .1435)[::sg * -1]
            g.grid([[(a + (b - a) * i / 8, sg * (side_y(a + (b - a) * i / 8, z) + .0024), z) for z in np.linspace(.638, .789, 9)] for i in range(9)], printed("taxi_seats")[0], uv=printed("taxi_seats", [[(i / 8, j / 8) for j in range(9)] for i in range(9)])[1])
        return g.mesh("taxi_seats_wing", 38)
    tail = where == "rear"
    yc, w, z0, h = (.44, .276, .404, .145) if tail else (.300, .266, .408, .140)
    P, uv = [], []
    for i in range(11):
        y = yc + w * (.5 - i / 10) * (1 if tail else -1)
        p, n = at(s_of_y(abs(y), tail)); q = p + n * .0745
        P.append([(*q, z0 + h * t) for t in np.linspace(0, 1, 5)]); uv.append([(i / 10, t) for t in np.linspace(0, 1, 5)])
    mt, uv = printed("taxi_seats", uv)
    g.grid(P, mt, uv=uv)
    return g.mesh("taxi_seats_" + where, 38)


def roof_box():
    """The lit box: TAXI on the front and on the back, 的士 on the two ends between black corner posts. No view ever shows
    the same word twice."""
    g = Geo()
    zr, bk = ZR + .092, M("trim_black")
    g.box((-.30, 0, zr + .004), (.12, .34, .026), bk, bev=.008)
    hx, hy, ht, zb = .092, .205, .140, zr + .016
    V = [(-.30 + sx * hx * k, sy * hy * k2, z) for z, k, k2 in ((zb, 1, 1), (zb + ht, .80, .90)) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    g.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], M("lens_white"))
    for a, b in ((0, 4), (1, 5), (2, 6), (3, 7)):
        g.tube([V[a], V[b]], .0050, bk, 8)
    ctr = np.array((-.30, 0, zb + ht / 2))
    for q, u0, u1 in (((0, 1, 5, 4), .02, .98), ((2, 3, 7, 6), .02, .98)):
        P = np.array([V[c_] for c_ in q]); n_ = np.cross(P[1] - P[0], P[3] - P[0]); n_ /= np.linalg.norm(n_); n_ *= np.sign(n_ @ (P.mean(0) - ctr))
        g.add(P + n_ * .0012, [(0, 1, 2, 3)], M("sg_taxi_roof"), [[(u0, .02), (u1, .02), (u1 - .05, .98), (u0 + .05, .98)]])
    for q in ((1, 2, 6, 5), (3, 0, 4, 7)):
        P = np.array([V[c_] for c_ in q]); n_ = np.cross(P[1] - P[0], P[3] - P[0]); n_ /= np.linalg.norm(n_); n_ *= np.sign(n_ @ (P.mean(0) - ctr))
        g.add(P + n_ * .0012, [(0, 1, 2, 3)], M("sg_taxi_end"), [[(.03, .02), (.97, .02), (.90, .98), (.10, .98)]])
    return g.mesh("taxi_roof_box", 38)


PULLS = -.115, -.985                                           # where the door pulls sit along the car
PULL = .812, .092, .0325, .018                                # a door pull: height of its middle, half its length, half its height, radius of its corners (m)


def pull_bezel(g, flank, xh, sg):
    """The pressed bezel of a door pull: a slim bright frame with a round crown, flat on the door. `flank` finds the skin."""
    zc, hx, hz, rc = PULL
    lie = {u: abs(flank(xh + u, zc, sg)) for u in (-hx, 0.0, hx)}

    def ring(d, o):
        r = max(rc - d, .004)
        P = [(sx * (hx - d - r) + r * math.cos(q + t), sz * (hz - d - r) + r * math.sin(q + t)) for sx, sz, q in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 3 * math.pi / 2)) for t in np.linspace(0, math.pi / 2, 7)]
        return [(xh + u, sg * (float(ip(u, list(lie), list(lie.values()))) + o), zc + w) for u, w in P]
    g.grid([ring(d, o) for d, o in ((0, -.0040), (.0003, .0058), (.0016, .0084), (.0034, .0090), (.0052, .0082), (.0064, .0058), (.0068, .0030))], M(BRUSHED), closed_v=True, flip=sg > 0)


def body():
    g = Geo()
    red, bk, ch = M("cab_red"), M("trim_black"), M("chrome")
    skin = tub(g); cabin(g, skin); bumper(g, False); bumper(g, True)
    cc = M("car_chrome")
    flank = lambda x, z, sg: sg * skin.ray_cast(Vector((x, sg * 1.3, z)), Vector((0, -sg, 0)))[0].y      # where the pressed skin of that side really is
    down = lambda x, y, o=.0006: (x, y, skin.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0].z + o)      # on the skin itself
    aft = lambda y, z, o=.0006: (skin.ray_cast(Vector((-3, y, z)), Vector((1, 0, 0)))[0].x - o, y, z)      # and on the tail

    def line(pts, r=.0026, m=bk, deep=.0034):                # black rubber down in the bottom of every gap
        for sg in (1, -1):
            g.tube([(x, sg * (side_y(x, z) - deep), z) for x, z in pts], r, m, 5)
    zz = lambda a, b, n=16: np.linspace(a, b, n)
    line([(.800, z) for z in zz(.940, .285)])                                   # shut lines
    line([(-.262, z) for z in zz(.940, .285)])
    line([(-1.157 + .03 * (z - .7), z) for z in zz(.940, .66, 8)])
    line([(AX_R + .392 * math.cos(math.radians(a)), WR + .392 * math.sin(math.radians(a))) for a in np.linspace(56, 4, 10)], .0040, bk, .0008)
    line([(x, .290) for x in np.linspace(-.985, .80, 26)])
    for x0, x1 in ((-.965, -.285), (-.240, .780), (.822, .985)):      # side rubbing strip with a bright insert (between arches only)
        for sg in (1, -1):
            n = 14
            X_ = np.r_[x0 + np.array((0, .002, .006, .013)), np.linspace(x0 + .024, x1 - .024, n), x1 - np.array((.013, .006, .002, 0))]
            end = lambda x: math.sqrt(max(0.0, 1 - max(0.0, 1 - min(x - x0, x1 - x) / .015) ** 2))      # each length is moulded shut at both ends, it is not sawn off
            Q = [[(x, sg * (side_y(x, .505 + h * k) + .001 + d * k), .505 + h * (.70 + .30 * k)) for h, d in ((-.034, 0), (-.0325, .0055), (-.028, .010), (-.004, .0108), (.0, .0092), (.004, .0108), (.028, .010), (.0325, .0055), (.034, 0))] for x in X_ for k in (end(x),)]
            g.grid(Q, bk, flip=sg < 0)
            g.tube([(x, sg * (side_y(x, .518) + .0122), .518) for x in np.linspace(x0 + .016, x1 - .016, n)], .0024, ch, 6)
    for sg in (1, -1):                                        # the sill between the arches wears a strip of black stone guard, rolled at the top, tucked under the car at the bottom
        X_ = np.linspace(-.955, .955, 40)
        out_ = lambda x: math.sqrt(max(0.0, 1 - max(0.0, 1 - min(x + .955, .955 - x) / .020) ** 2))
        g.grid([[(x, sg * (flank(x, z, sg) + .0004 + d * out_(x)), z) for z, d in ((.2810, 0), (.2800, .0030), (.2765, .0044), (.2700, .0040), (.2600, .0038), (.2500, .0036), (.2440, .0008))] for x in X_], bk, flip=sg > 0)
        for ax in (AX_F,):                                    # behind the front wheel a moulded stone guard on the flank, from the foot of the arch down to its flap (rear arch is wrapped by the rear bumper)
            R_ = [(R_ARCH + .0110 + .034 * u, a) for a in np.linspace(171, 189, 13) for u in (0, .10, .28, .72, .90, 1)]
            P_ = []
            for q, (r_, a) in enumerate(R_):
                u, e = q % 6, min(1, min(a - 171, 189 - a) / 2.4)
                x, z = ax + r_ * math.cos(math.radians(a)), WR + r_ * math.sin(math.radians(a))
                P_.append((x, sg * (flank(x, z, sg) + .0004 + .0042 * (0, .72, 1, 1, .72, 0)[u] * math.sqrt(max(0, e))), z))
            g.grid(np.array(P_).reshape(13, 6, 3), bk, flip=sg < 0)
    for xh in PULLS:                                          # satin pulls, a finger under the crease of the door: a dark cup, and across the upper half of it a bar as thick as a finger that stands two proud. The lower half stays open for the hand
        for sg in (1, -1):
            y, z = side_y(xh, PULL[0]), PULL[0] + .0065
            g.box((xh, sg * (y - .0010), PULL[0]), (2 * PULL[1] - .010, .010, 2 * PULL[2] - .010), M("throat"), bev=.004)
            g.tube([(xh - .081, sg * (y + .003), z), (xh - .067, sg * (y + .0150), z), (xh + .067, sg * (y + .0150), z), (xh + .081, sg * (y + .003), z)], .0125, M(BRUSHED), 10)
    for sg in (1, -1):                                        # boot lid gap on the shoulder, side repeaters
        lid = [(x, at(s_of_x(x))[0][1] - .118, 0) for x in np.linspace(-1.80, -2.10, 7)] + [(-2.18, .704, 0), (-2.25, .676, 0), (-2.30, .655, 0), (-2.345, .650, 0)]
        g.tube([down(x, sg * y, -.0014) for x, y, _ in rim_curve(lid)] + [aft(sg * .650, z, -.0014) for z in np.linspace(.955, .886, 7)], .0028, bk, 5)      # the boot shuts from the corner of the screen along the shoulder, over the edge and down to the lamps
        g.box((1.66, sg * (side_y(1.66, .745) + .003), .745), (.062, .010, .030), M("repeater_amber"), bev=.004)
    # --- nose: grille between flush rectangular lamps that turn the corner into the indicators
    tr = M("throat")
    slab(g, -.384, .384, STAND - .012, .880, -.055, .01, tr, n=26, edge=.001, slope=-.05)      # deep behind the blades: the radiator, unlit
    slab(g, -.386, .386, STAND + .004, STAND + .013, .002, .062, tr, n=26, edge=.001, slope=-.05)
    for sg in (1, -1):
        slab(g, sg * .377, sg * .384, STAND + .008, .868, .004, .062, tr, n=2, edge=.001, slope=-.05); slab(g, sg * .180, sg * .184, STAND + .010, .866, -.002, .012, tr, n=2, edge=.001, slope=-.05)
        slab(g, sg * .3775, sg * .4040, STAND - .006, .868, .006, .040, tr, n=3, edge=.001)      # a dark joint between the grille and the lamp
        slab(g, sg * .400, sg * .738, .852, .8765, -.018, .030, tr, n=20, edge=.001)      # and nothing to be seen through the gap over the lamp
        slab(g, sg * .400, sg * .8325, STAND - .004, .6640, .0120, .040, bk, n=22, edge=.002)      # black rubber from the lamps down to the bumper: no paint between them
    for i in range(10):                                       # ten slender mirror blades, as far from each other as from the frame
        z = STAND + .03015 + i * .01935
        slab(g, -.381, .381, z, z + .0062, .0175, .012, cc, n=26, edge=.0012, slope=-.05)
    on = lambda y, z, o: (*((lambda p, n: (p + n * o) * (1, 1 if y >= 0 else -1))(*at(max(s_of_y(abs(y)), 1e-9)))), z)      # a point `o` proud of the nose
    zf = STAND + .0090                                         # a bright frame down the sides and along the foot, turned in one piece round the corners: slim at the sides, below a heavy bar that stands on the bumper, so high that the gap over it looks no wider than those between the blades (it stands proud of them, and its top is dark)
    path = [(-.3855, z) for z in np.linspace(.866, zf + .022, 9)] + [(-.3635 + .022 * math.cos(t), zf + .022 + .022 * math.sin(t)) for t in np.radians(np.linspace(180, 270, 9))[1:]]
    path = np.array(path + [(y, zf) for y in np.linspace(-.3635, 0, 16)[1:]]); path = np.concatenate([path, path[-2::-1] * (-1, 1)])
    tn = np.gradient(path, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    g.grid([[on(y - tz * -k * (1 + .54 * ty * ty), z + ty * -k * (1 + .54 * ty * ty), o) for k, o in ((-.0065, -.020), (-.0065, .0205), (-.0054, .0232), (-.0028, .0245), (.0028, .0245), (.0054, .0232), (.0065, .0205), (.0065, -.020))] for (y, z), (ty, tz) in zip(path, tn)], cc, flip=True)
    # the header: a heavy bright bar in the cut-out of the bonnet. The painted edge of the raised middle stands a finger's breadth proud of it; behind its crown the bar turns down in front of that edge, in front it rolls over into an upright face.
    # Its two ends stand where the two edges of the rise come down
    zh, rear = bonnet(nose(0) - BACK, 0, 1), -.0295
    top_ = rim_curve([(o, zh - d, 0) for o, d in ((-.0290, .0140), (-.0160, .0105), (.0000, .0100), (.0140, .0135), (.0235, .0215), (.0268, .0330))] + [(.0262, .8625, 0)])[:, :2]
    prof = np.array([(rear, .8640), (rear, zh - .0155), *top_, (.0235, .8606), (.0150, .8602), (-.0285, .8602)])
    ends, rc = np.radians(np.linspace(0, 90, 8)), .0075
    core = np.stack([np.clip(prof[:, 0], rear + .001, .0268 - rc), np.clip(prof[:, 1], .8640, None)], 1)
    core[:, 1] = np.minimum(core[:, 1], ip(core[:, 0], top_[:, 0], top_[:, 1]) - rc * .8)
    H_ = [(-(.392 - rc + rc * math.sin(t)), math.cos(t)) for t in ends[::-1]] + [(y, 1.0) for y in np.linspace(-.392 + rc, .392 - rc, 47)[1:-1]] + [(.392 - rc + rc * math.sin(t), math.cos(t)) for t in ends]
    flush = lambda y, z: z + (bonnet(nose(y) - BACK, y, 1) - zh) * max(0, (z - .8625) / (zh - .8625))
    G_ = [[on(y, flush(y, z), o) for o, z in core + (prof - core) * c_] for y, c_ in H_]
    g.grid(G_, cc, closed_v=True, flip=True)
    for q_, fl in ((G_[0], False), (G_[-1], True)):
        g.add(q_, [tuple(range(len(prof)))[::-1 if fl else 1]], cc)
    slab(g, -.388, .388, .866, zh - .010, -.0345, .010, tr, n=26, edge=.001)      # dark behind it
    nm_ = frame(Vector((XF + .024, 0, .770)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.lathe([(.0001, .0), (.066, .0), (.070, -.006)], tr, 40, nm_ @ S(1, .70, 1))
    badge(g, nm_ @ T(0, 0, .005), 1.48)
    for sg in (1, -1):
        for y0, y1, o0, o1, n in ((.399, .742, .030, .020, 22), (.740, .833, .0150, .0125, 12)):      # bezel: four sides, open middle; slimmer where it runs on round the indicator
            slab(g, sg * y0, sg * y1, .662, .673, o0, .06, cc, n=n, edge=.003, slope=-.05); slab(g, sg * y0, sg * y1, .861, .872, o1, .06, cc, n=n, edge=.003, slope=-.05)
        slab(g, sg * .399, sg * .407, .6625, .8714, .0296, .06, cc, n=3, edge=.002, slope=-.05); slab(g, sg * .736, sg * .744, .6625, .8714, .0296, .06, cc, n=3, edge=.002, slope=-.05)
        slab(g, sg * .402, sg * .738, .670, .864, -.060, .02, M("trim_black"), n=18, edge=.004, slope=-.05)      # back of the housing
        q0, q1 = at(s_of_y(.571) * sg)                        # one broad halogen reflector filling the whole opening
        Lm = frame(Vector((*(q0 - q1 * .050), .767)), Vector((-q1[1], q1[0], 0)), Vector((0, 0, 1)), Vector((*q1, 0)))
        bowl(g, Lm, .1665, .092, .046, "head_bowl", 5.5)
        g.lathe([(.0001, .034), (.0060, .030), (.0070, .012), (.0055, .0), (.0001, -.002)], M("head_bulb"), 14, Lm @ T(sg * .030, 0, 0)); g.lathe([(.016, .002), (.013, .010), (.0085, .012)], M("chrome"), 16, Lm @ T(sg * .030, 0, 0))
        slab(g, sg * .404, sg * .738, .672, .862, .020, .003, M("lamp_glass"), n=34, edge=.002, slope=-.05)
        slab(g, sg * .742, sg * .8375, .668, .868, -.012, .02, bk, n=12, edge=.004, slope=-.05)
        slab(g, sg * .742, sg * .7490, .668, .866, .0090, .020, bk, n=2, edge=.001, slope=-.05)      # the joint beside it
        slab(g, sg * .748, sg * .8360, .676, .860, .010, .014, M("amber_lens"), n=12, edge=.004, slope=-.05)      # clear corner lens, an amber bulb behind its flutes
        p_, n_ = at(s_of_y(.795) * sg)
        g.lathe([(.0001, .030), (.012, .026), (.017, .012), (.014, -.006), (.0001, -.012)], M("amber_bulb"), 16, frame(Vector((*(p_ - n_ * .030), .768)), Vector((-n_[1], n_[0], 0)), Vector((0, 0, 1)), Vector((*n_, 0))))
        for q in range(9):
            y_ = .757 + q * .0088
            p, nn = at(s_of_y(y_) * sg)
            g.tube([(*(p + nn * (.0105 - .05 * (z - .69))), z) for z in (.682, .856)], .0018, M("amber_lens"), 4)
    # --- tail: two blocks a side with a painted bar between them. Outboard, amber over the stop lamp; inboard, red all along
    # the top, over the second tail lamp and the reversing lamp. Each lens has its own bulb in its own well, burning hot in the middle
    # and dying to unlit plastic at the walls
    CELL = [(.6590, .8190, .7805, .8820, "tail_amber", "tail_bowl_dim"), (.6590, .8190, .6760, .7775, "tail_lens", "tail_bowl"),
            (.3030, .4715, .7805, .8820, "tail_lens", "tail_bowl_dim"), (.4745, .6410, .7805, .8820, "tail_lens", "tail_bowl_dim"), (.3030, .4715, .6760, .7775, "clear_lens", "tail_bowl_off"), (.4745, .6410, .6760, .7775, "tail_lens", "tail_bowl")]
    for sg in (1, -1):
        slab(g, sg * .299, sg * .823, .671, .887, -.062, .03, bk, True, n=20, edge=.004)
        slab(g, sg * .6435, sg * .6565, .670, .888, .012, .055, M("cab_red"), True, n=2, edge=.002)
        for a, b in ((.2985, .3030), (.6410, .6440), (.6560, .6590), (.8190, .8235)):      # a slim dark gasket round either block
            slab(g, sg * a, sg * b, .6720, .8860, .0095, .055, bk, True, n=2, edge=.001)
        for a, b in ((.2985, .6440), (.6560, .8235)):
            for z0, z1 in ((.6715, .6760), (.8820, .8865)):
                slab(g, sg * a, sg * b, z0, z1, .0095, .055, bk, True, n=18, edge=.001)
            slab(g, sg * a, sg * b, .7775, .7805, .0074, .045, bk, True, n=18, edge=.0006)      # between two lamps of one block no more than a seam: the lens is one moulding, dyed cell by cell
        slab(g, sg * .4715, sg * .4745, .6760, .8820, .0074, .045, bk, True, n=2, edge=.0006)
        for a, b, z0, z1, lens, back in CELL:
            lamp_well(g, sg, a, b, z0, z1, back)
            lamp_lens(g, sg, a, b, z0, z1, M(lens))
    slab(g, -.280, .280, .660, .896, .0075, .03, bk, True, n=16, edge=.003)
    back_ = lambda y, z, o: (*((at(s_of_y(abs(y), True))[0] + at(s_of_y(abs(y), True))[1] * o) * (1, 1 if y >= 0 else -1)), z)
    P_ = [back_(y, .660, .012) for y in np.linspace(-.272, .272, 13)] + [back_(.280, z, .012) for z in (.670, .778, .886)] + [back_(y, .896, .012) for y in np.linspace(.272, -.272, 13)] + [back_(-.280, z, .012) for z in (.886, .778, .670)]
    g.tube(P_, .0088, ch, 9, closed=True)                     # rolled chrome surround of the plate recess
    B = frame(Vector((XR, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    badge(g, B @ T(0, .949, XR - aft(.003, .949)[0] + .002) @ Rx(-math.degrees(math.atan2(aft(.003, .986)[0] - aft(.003, .912)[0], .074))), 1.20, "chrome_satin")      # leaning with the panel (felt for 3 mm beside the centre line: a ray straight down a seam can slip through)
    for s, c, w, h, z, o in (("taxi_toyota", -.555, .24, .046, .934, .048), ("taxi_crown", .478, .34, .040, .930, .046), ("taxi_yxs", .60, .17, .046, .652, .036)):
        n, m_ = 12, 4                                         # laid on the panel, whatever its curve
        g.grid([[aft(-(c - w / 2 + w * i / n), z - h / 2 + h * j / m_, .0024) for j in range(m_ + 1)] for i in range(n + 1)], printed(s)[0], uv=printed(s, [[(i / n, j / m_) for j in range(m_ + 1)] for i in range(n + 1)])[1])
    g.cyl((XR + .02, .50, .235), (XR + .4, .50, .25), .024, M("steel_dark"), 12)
    for sg in (1, -1):                                        # mudflaps
        for ax in (AX_F, AX_R):
            g.box((ax - .345, sg * .765, .20), (.010, .150, .20), bk, bev=.003)
    for sg in (1, -1):
        fender_mirror(g, skin, sg)
    # decals conformed to the doors
    for sg in (1, -1):
        def dec(s, xc, zc, w, h):
            a, b = (xc - w / 2, xc + w / 2) if sg < 0 else (xc + w / 2, xc - w / 2)
            n = 8
            rows = [[(a + (b - a) * i / n, sg * (side_y(a + (b - a) * i / n, z) + .0024), z) for z in np.linspace(zc - h / 2, zc + h / 2, n + 1)] for i in range(n + 1)]
            g.grid(rows, printed(s)[0], uv=printed(s, [[(i / n, j / n) for j in range(n + 1)] for i in range(n + 1)])[1])
        dec("taxi_door", -.700, .735, .33, .335)
        dec("taxi_fare", .310, .715, .460, .275)
    interior(g)
    for sg in (1, -1):                                        # last of all, so that every face before them keeps its number, and with it every drop of rain over the bumpers its place (modules/vehicles.py bead_nodes)
        for xh in PULLS:
            pull_bezel(g, flank, xh, sg)
        g.box((1.66, sg * (side_y(1.66, .745) + .0012), .745), (.068, .009, .036), bk, bev=.003)      # the rubber seat of the repeater
    door_glass_beads()
    return door_glass(soften(g.mesh("taxi_crown_body", 38)))


B_POST = -.33                                                  # x of the post between the doors: what lies behind it shows nobody, and carries the rain it would


def door_glass(me):
    """Mark the upright panes of the doors and quarter lights (face attribute `door_glass`): the one glass on the car one looks through at the driver from the pavement. Those of them behind the driver are `rear_glass` besides."""
    n = len(me.polygons)
    mi, nr = np.empty(n, np.int32), np.empty(n * 3, np.float32)
    me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("normal", nr)
    pane = np.array([m.name == "car_glass" for m in me.materials])[mi] & (np.abs(nr.reshape(-1, 3)[:, 1]) > .70)
    me.attributes.new("door_glass", "FLOAT", "FACE").data.foreach_set("value", pane.astype(np.float32))
    mid = np.empty(n * 3, np.float32); me.polygons.foreach_get("center", mid)
    me.attributes.new("rear_glass", "FLOAT", "FACE").data.foreach_set("value", (pane & (mid.reshape(-1, 3)[:, 0] < B_POST)).astype(np.float32))
    return me


SPARSE, FINE = .65, .80                                       # of the drops on the door glass, the share that stays; and their size


def door_glass_beads():
    """Rain on the door glass a third sparser and a fifth finer: at full strength it hung a grey veil before the man at the wheel (f1060). The drops themselves are scattered by modules/vehicles.py bead_nodes(); it uses the
    group made here if there is one. Points are passed over, never taken out, so every bead on the roof, the bonnet and the windscreen keeps its number, and with it its place and its size."""
    from modules.vehicles import bead_nodes                   # it imports this module
    if "GN_CoachBeads" in bpy.data.node_groups:
        return
    ng = bead_nodes()
    k, done = NT(ng), set()
    for nd in [q for q in ng.nodes if q.bl_idname == "GeometryNodeInstanceOnPoints"]:
        src = nd.inputs["Points"].links[0].from_node
        seed = src.inputs["Seed"].default_value if src.bl_idname == "GeometryNodeDistributePointsOnFaces" else None
        if seed not in (11, 5):                               # 11 the standing drops, 5 the runs; the fat ones (29) never sit on glass
            continue
        pane = k.n("GeometryNodeInputNamedAttribute", {"Name": "door_glass"}, data_type="FLOAT").outputs["Attribute"]
        rnd = k.n("FunctionNodeRandomValue", {"Min": 0.0, "Max": 1.0, "ID": k.n("GeometryNodeInputIndex").outputs[0], "Seed": 40 + seed}, data_type="FLOAT").outputs[0]
        k.set(nd.inputs["Selection"], k.m("LESS_THAN", k.mul(pane, rnd), SPARSE))
        if seed == 11:
            size = nd.inputs["Scale"].links[0].from_socket
            k.set(nd.inputs["Scale"], k.n("ShaderNodeVectorMath", {0: size, "Scale": k.lerp(pane, 1.0, FINE)}, operation="SCALE").outputs[0])
        done.add(seed)
    if done != {11, 5}:
        raise RuntimeError(f"GN_CoachBeads is built another way now (modules/vehicles.py): thinned {sorted(done)}, not the drops and the runs")


def soften(me):
    """Pressed steel keeps its creases (sharp from 38 degrees); cloth and skin have none, however tight they fold."""
    soft = np.array([m.name.startswith(("cab_driver", "cab_collar", "shirt", "skin", "trouser")) for m in me.materials])
    n = len(me.polygons); mi, tot = np.empty(n, np.int32), np.empty(n, np.int32)
    me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_total", tot)
    ed = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", ed)
    hard = np.zeros(len(me.edges), bool); hard[ed[np.repeat(~soft[mi], tot)]] = True
    if "sharp_edge" in me.attributes:
        a = me.attributes["sharp_edge"].data; sh = np.empty(len(a), bool); a.foreach_get("value", sh); a.foreach_set("value", sh & hard)
    return me


WHO, LOOK, SEAT = 5, (-3.5, 4, 0), T(.078, -.36, 1.155) @ Ry(4) @ Rz(-3)      # which of people.MIX he is, how he carries his head (level: he watches the road), and how he sits: upright, a hand's breadth towards the wheel
LOW = .035                                                     # and that much lower than the other front seat: a hand's breadth of air between his crown and the roof
RIM = lambda a: np.array((.42 + .07 * math.sin(a), -.36 + .18 * math.cos(a), .98 + .16 * math.sin(a)))      # the steering wheel, by angle from its left end over the top
RIM_T = lambda a: np.array((.07 * math.cos(a), -.18 * math.sin(a), .16 * math.cos(a)))      # and the way it runs there
R_RIM = .011
HANDS = (("l", math.radians(45), 1), ("r", math.radians(135), -1))      # ten and two
_man = {}


def worn(name, alt):
    """His own cloth and skin (`cab_driver_*`), required in the library once folded in (never silently falls back)."""
    return M(name)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ease(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def spin(P, o, ax, ang):
    """Points turned about the axis `ax` through o, each by its own angle."""
    d, ang = np.asarray(P, float) - o, np.broadcast_to(ang, len(P))
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    side = np.stack([ax[1] * d[:, 2] - ax[2] * d[:, 1], ax[2] * d[:, 0] - ax[0] * d[:, 2], ax[0] * d[:, 1] - ax[1] * d[:, 0]], 1)
    return o + d * c + side * s + (d @ ax)[:, None] * ax * (1 - c)


def knuckles(P):
    """Finger joints of the base body, {side: (5, 4, 3)}: thumb first, from the hand out to the tip."""
    at, g = {}, ""
    with open(f"{heads.LOCAL}/base.obj") as f:
        for l in f:
            if l[:2] == "g ":
                g = l.split()[1]
            elif l[:2] == "f " and g.startswith("joint-") and "finger" in g:
                at.setdefault(g, set()).update(int(c.split("/")[0]) - 1 for c in l.split()[1:])
    return {s: np.array([[P[sorted(at[f"joint-{s}-finger-{i}-{j}"])].mean(0) for j in range(1, 5)] for i in range(1, 6)]) for s in "lr"}


def reach(S, E, H, w, sg, down):
    """Shoulder to wrist by way of an elbow that hangs, a little out: directions of upper arm and forearm."""
    L1, L2, d = np.linalg.norm(E - S), np.linalg.norm(H - E), w - S
    D = np.linalg.norm(d)
    if D > L1 + L2 - .004:
        raise ValueError(f"the wheel is out of his reach: {D:.3f} m")
    c = (L1 ** 2 - L2 ** 2 + D ** 2) / (2 * D)
    side = down + np.array((-.10, sg * .42, 0)); side = unit(side - (side @ (d / D)) * d / D)
    e = S + d / D * c + side * math.sqrt(max(L1 ** 2 - c ** 2, 0))
    return unit(e - S), unit(w - e)


CLOSED = ((-5, 88), (46, 104), (26, 64))                      # what a knuckle and the two joints after it do in a closed hand, degrees


def curl(q, g, w, ax, ring):
    """How far one finger bends at its three joints (degrees) to lie snugly round the rim: the pad of every joint on the leather, nowhere more than a millimetre of flesh
    pressed flat. All three are found together. Bent one after the other, a knuckle closes until the next joint already touches, and that one then stays as straight as a stick."""
    m = w.sum(0) > .5; q, w = q[m], w[:, m]
    ring = ring[((ring - g[0]) ** 2).sum(1) < .060 ** 2]
    seg = [(w[j] > .85) & (w[j + 1] < .15 if j < 2 else True) for j in range(3)]

    def cost(b):
        v, h = q, g.copy()
        for j in range(3):
            r = math.radians(b[j]); v = spin(v, h[j], ax, r * w[j]); h[j + 1:] = spin(h[j + 1:], h[j], ax, r)
        d = (np.sqrt(((v[:, None] - ring[None]) ** 2).sum(-1)).min(1) - R_RIM) * 1000      # millimetres of air between skin and leather
        air = [max(0.0, float(d[k].min())) for k in seg]
        return .08 * air[0] ** 2 + .22 * air[1] ** 2 + 2.5 * air[2] ** 2 + 3.0 * float((np.maximum(0, -.9 - d) ** 2).sum()) + ((b[2] - .58 * b[1]) / 22) ** 2 + ((b[1] - 62) / 30) ** 2 + (max(0.0, b.sum() - 165) / 9) ** 2      # and no fingertip goes on round into the palm
    lo, hi = np.array(CLOSED, float).T
    best = None
    for start in ((18, 50, 30), (30, 60, 35), (45, 80, 45)):
        b, h = np.clip(np.array(start, float), lo, hi), 16.0; c = cost(b)
        while h > .2:
            to = [(cost(p), tuple(p)) for p in (np.clip(b + h * np.array(d), lo, hi) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, -1, 0), (-1, 1, 0), (0, 1, -1), (0, -1, 1)))]
            k = min(to)
            if k[0] < c - 1e-6:
                c, b = k[0], np.array(k[1])
            else:
                h *= .5
        if best is None or c < best[0]:
            best = c, b
    return best[1]


def grip(P, faces, J, K, s, a, sg, X):
    """One hand closed on the rim at angle a, in the space he sits in. The palm lies square across the wheel's own tangent there, so the row of knuckles slopes with the rim;
    every finger bends at its three real joints until the skin inside all three lies on the leather (curl); the thumb lies up along the near face of the rim, towards twelve o'clock. P is the body as it was made, K the joints of this hand."""
    S_, E_, H_ = (J[f"{s}-{j}"] for j in ("shoulder", "elbow", "hand"))
    down = X[:3, :3].T @ np.array((0, 0, -1.0))
    seen = np.linspace(a - 1.15, a + 1.15, 700)
    ring = np.array([X[:3, :3].T @ (RIM(q) - X[:3, 3]) for q in seen]); way = unit(np.array([X[:3, :3].T @ RIM_T(q) for q in seen])) * sg      # the leather's middle line, and along it towards the top
    near = lambda q: np.sqrt(((q[:, None] - ring[None, ::4]) ** 2).sum(-1)).min(1)
    at = lambda q: int(np.argmin(((ring - q) ** 2).sum(1)))
    rim, u_tan = ring[at(X[:3, :3].T @ (RIM(a) - X[:3, 3]))], unit(X[:3, :3].T @ RIM_T(a)) * sg
    ax0 = unit(H_ - E_); L2 = np.linalg.norm(H_ - E_)
    t = (P - E_) @ ax0 / L2
    close = np.linalg.norm(P - E_ - np.clip(t, 0, 1.8)[:, None] * (H_ - E_), axis=1) < .105
    fs = [q for q in faces if all(close[c[0]] and t[c[0]] > .74 and P[c[0], 1] * sg > .1 for c in q)]
    ids = sorted({c[0] for q in fs for c in q}); idx = {i: n for n, i in enumerate(ids)}
    v0, t = P[ids], t[ids]
    # --- the hand at rest: forward, towards the thumb, out of the palm
    mcp = K[1:, 0]
    t0 = unit(mcp[0] - mcp[3]); f0 = mcp.mean(0) - H_; f0 = unit(f0 - (f0 @ t0) * t0); n0 = np.cross(f0, t0)
    k = 1.0 if n0 @ (K[0, 3] - mcp.mean(0)) > 0 else -1.0
    n0 = n0 * k
    # --- which skin goes with which finger, and how far beyond each joint it lies
    def chain(q, J_):
        d = [np.linalg.norm(q - p0 - np.clip((q - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0)), 0, 1)[:, None] * (p1 - p0), axis=1) for p0, p1 in zip(J_, J_[1:])]
        return np.min(d, 0)
    D_ = np.stack([chain(v0, K[i]) for i in range(5)], 1)
    flat = np.min([chain(v0, np.array((H_ + (m - H_) * .15, m))) for m in mcp], 0)
    own = np.exp(-(D_ / .0045) ** 2 + (D_.min(1, keepdims=True) / .0045) ** 2); own /= own.sum(1, keepdims=True)
    W = np.zeros((5, 3, len(v0)))
    for i in range(5):
        for j in range(3):
            o, q = K[i, j], K[i, j + 1]
            d_ = unit(q - o) + (unit(o - K[i, j - 1]) if j else 0)
            r_ = ((.009, .0058, .0048) if i else (.012, .0075, .0060))[j]
            W[i, j] = own[:, i] * ease((v0 - o) @ unit(d_), -r_, r_)
    W[0, 0] *= ease(flat - D_[:, 0], -.010, .004)
    palm = (W.sum((0, 1)) < .02) & (t > 1.12) & ((v0 - H_) @ n0 > -.002)
    # --- lay the palm on the rim, wrist and elbow following
    fo, lift = unit(rim - S_), .030
    B0 = np.stack([f0, t0, n0], 1)
    for _ in range(40):
        u_fwd = unit(fo - (fo @ u_tan) * u_tan); u_in = np.cross(u_fwd, u_tan) * k
        c_, s_ = math.cos(PITCH), math.sin(PITCH)
        u_fwd, u_in = u_fwd * c_ - u_in * s_, u_in * c_ + u_fwd * s_      # the wrist cocked back a little, as in any firm grip
        R = np.stack([u_fwd, u_tan, u_in], 1) @ B0.T
        w = rim - R @ (mcp.mean(0) + f0 * -.009 + n0 * lift - H_)
        up, fo = reach(S_, E_, H_, w, sg, down)
        lift += .7 * (R_RIM + .0004 - near((v0[palm] - H_) @ R.T + w).min())
    q, G = (v0 - H_) @ R.T + w, (K - H_) @ R.T + w
    # --- fingers
    bend = np.zeros((5, 3))
    for i in range(1, 5):
        tau = way[at(G[i, 0])]
        d1 = unit(G[i, 1] - G[i, 0]); want = unit(u_fwd - (u_fwd @ tau) * tau)
        d1 = unit(d1 - (d1 @ u_in) * u_in); want = unit(want - (want @ u_in) * u_in)
        ang = math.atan2(np.cross(d1, want) @ u_in, d1 @ want) * .9
        q = spin(q, G[i, 0], u_in, ang * W[i, 0]); G[i, 1:] = spin(G[i, 1:], G[i, 0], u_in, ang)
        ax = tau * (1 if np.cross(u_fwd, u_in) @ tau > 0 else -1)
        bend[i] = curl(q, G[i], W[i], ax, ring[::4])
        for j in range(3):
            r_ = math.radians(bend[i, j]); q = spin(q, G[i, j], ax, r_ * W[i, j]); G[i, j + 1:] = spin(G[i, j + 1:], G[i, j], ax, r_)
    # --- thumb: least squares over its six freedoms, the last two joints a thumb's thickness off the near face of the rim and pointing up it
    T0 = G[0].copy()
    d = [unit(T0[j + 1] - T0[j]) for j in range(3)]
    e1 = [unit(np.cross(q_, u_in)) for q_ in d]; e2 = [np.cross(q_, e) for q_, e in zip(d, e1)]
    face = unit(-u_fwd * .90 - u_in * .30)

    def thumb(p, Z, w_=None):
        for j, (x, y) in enumerate(((p[0], p[1]), (p[2], p[3]), (p[4], p[5]))):
            o = Z[1][j].copy()
            for ax, an in ((e1[j], x), (e2[j], y)):
                Z = [spin(Z[0], o, ax, an * w_[j]) if w_ is not None else Z[0], np.concatenate([Z[1][:j + 1], spin(Z[1][j + 1:], o, ax, an)])]
        return Z
    off = np.array((.0225, .0205))

    def miss(p):
        g2, g3, g4 = thumb(p, [None, T0])[1][1:]
        i3, i4 = at(g3), at(g4)
        r3, r4 = g3 - ring[i3], g4 - ring[i4]
        return np.r_[(np.linalg.norm(r3) - off[0]) * 60, (np.linalg.norm(r4) - off[1]) * 90, (1 - unit(r3) @ face) * .5, (1 - unit(r4) @ face) * 1.2, (1 - unit(g4 - g3) @ way[i4]) * 7, max(0.0, math.hypot(p[4], p[5]) - THUMB) * 40, max(0.0, abs(p[3]) - .74) * 9, (1 - unit(g3 - g2) @ way[i3]) * 2, np.asarray(p) * (.05, .05, .12, .60, .90, 1.20)]
    p = np.zeros(6)
    for _ in range(4):
        lam = .02
        for _ in range(12):
            r0 = miss(p); Jm = np.stack([(miss(p + np.eye(6)[i] * 1e-4) - r0) / 1e-4 for i in range(6)], 1)
            st = np.linalg.solve(Jm.T @ Jm + lam * np.eye(6), -Jm.T @ r0)
            if (miss(p + st) ** 2).sum() < (r0 ** 2).sum():
                p, lam = p + st, lam * .5
            else:
                lam *= 4
        z = thumb(p, [q, T0], W[0])[0]
        for j, sel in enumerate(((W[0, 1] > .6) & (W[0, 2] < .5), W[0, 2] > .6)):
            off[j] += R_RIM + .0004 - near(z[sel]).min()
    q, G[0] = thumb(p, [q, T0], W[0])
    # --- the wrist: what is left of the forearm runs back up the sleeve, rolled as the hand is
    c = np.cross(ax0, fo); Kx = np.array(((0, -c[2], c[1]), (c[2], 0, -c[0]), (-c[1], c[0], 0)))
    R0 = np.eye(3) + Kx + Kx @ Kx / (1 + ax0 @ fo)
    n1, n2 = (unit(n - (n @ fo) * fo) for n in (R0 @ n0, R @ n0))
    roll = math.atan2(np.cross(n1, n2) @ fo, n1 @ n2)
    arm = spin((v0 - H_) @ R0.T + w, w, fo, roll)
    b = ease(t, .92, 1.16)[:, None]
    q = arm * (1 - b) + q * b
    return dict(v=q, f=[tuple(idx[c[0]] for c in p_) for p_ in fs], uv=[[c[1] for c in p_] for p_ in fs], up=up, fo=fo, w=w, t=t, L2=L2, frame=(u_fwd, u_tan, u_in), joints=G, bend=bend, near=near, ring=ring, own=own, W=W, roll=roll, p=p, off=off)


PITCH = math.radians(14)
THUMB = math.radians(20)                                      # no thumb on a wheel bends further than this at its last joint
WEIGHT = .00005


def drape(Q, R, F, hold, solid, steps=44, its=6, loose=.011):
    """Lets posed cloth find its own folds. Q: the cloth where the pose has put it; R: the same points as it was cut (rest lengths); hold: 1 where it is sewn or tucked in, a little where it is only stiff.
    Position-based: threads neither stretch nor shorten, the weave shears a little, a fold resists closing, and nothing goes inside `solid` (vertices, faces). It is let go for
    a moment only, and nowhere further than `loose` metres: where the pose has crowded the cloth together it buckles into folds a finger wide, and the cut of it stays. Every
    step is plain arithmetic in a fixed order, so the same shirt comes out of every build."""
    F = np.array(F)
    e = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1); e = np.unique(e, axis=0)
    far, B = {}, set()                                        # threads running on over an edge: what bending stretches
    for f in F.tolist():
        for i in range(4):
            u, v, x, y = f[i], f[(i + 1) % 4], f[(i + 3) % 4], f[(i + 2) % 4]
            o = far.setdefault((min(u, v), max(u, v)), {})
            for p_, q_ in ((u, x), (v, y)):
                if p_ in o:
                    B.add((min(o[p_], q_), max(o[p_], q_)))
                o[p_] = q_
    sets = [(e, .95), (np.concatenate([F[:, [0, 2]], F[:, [1, 3]]]), .34), (np.array(sorted(B)), .12)]
    I, J_, k = np.concatenate([s[:, 0] for s, _ in sets]), np.concatenate([s[:, 1] for s, _ in sets]), np.concatenate([np.full(len(s), w) for s, w in sets])
    L = np.linalg.norm(R[I] - R[J_], axis=1)
    n, free, soft = len(Q), (hold < .999).astype(float), np.where(hold < .999, hold, 0)[:, None]
    wi, wj = free[I], free[J_]; ws = np.maximum(wi + wj, 1e-9)
    cnt = np.maximum(np.bincount(I, k * (wi > 0), n) + np.bincount(J_, k * (wj > 0), n), 1e-9) / 1.45
    add = lambda c: np.stack([np.bincount(I, c[:, a] * wi, n) - np.bincount(J_, c[:, a] * wj, n) for a in range(3)], 1)
    tree = BVHTree.FromPolygons(solid[0].tolist(), solid[1])
    from mathutils import noise
    f_ = np.array(F); nq = np.zeros_like(Q); m_ = np.cross(Q[f_[:, 2]] - Q[f_[:, 0]], Q[f_[:, 3]] - Q[f_[:, 1]])
    for i in range(4):
        np.add.at(nq, f_[:, i], m_)
    seed = np.array([noise.noise(Vector(q * 38)) + .6 * noise.noise(Vector(q * 71 + 9)) for q in R])      # no cloth is perfectly flat: this is where a fold begins
    x = Q + unit(nq) * (.0016 * seed * free)[:, None]
    p, g = x.copy(), solid[2] * WEIGHT
    on, C, N = np.zeros(n, bool), np.zeros((n, 3)), np.zeros((n, 3))
    for s in range(steps):
        v = np.clip((x - p) * .93, -.004, .004); p = x.copy()
        x = x + (v + g) * free[:, None]
        if s % 3 == 0:
            on[:] = False
            for i in np.nonzero(free > 0)[0]:
                c = tree.find_nearest(x[i], .035)
                if c[0] is not None:
                    on[i], C[i], N[i] = True, c[0], c[1]
        for _ in range(its):
            d = x[J_] - x[I]; l = np.linalg.norm(d, axis=1)
            x = x + add((k * (l - L) / np.maximum(l, 1e-9) / ws)[:, None] * d) / cnt[:, None]
            x = x + (Q - x) * soft
            d = x - Q; l = np.linalg.norm(d, axis=1, keepdims=True)
            x = Q + d * np.minimum(1, loose / np.maximum(l, 1e-9))
            h = ((x - C) * N).sum(1)
            x = np.where((on & (h < .0032) & (h > -.034))[:, None] & (free > 0)[:, None], x + N * (.0032 - h)[:, None], x)
    return x


class Sewn:
    """The finished shirt as a place to sew on: a point given on the cloth as it was cut comes back where the pose and the folds have carried it."""

    def __init__(s, R, Q, F, U):
        s.R, s.Q, s.F, s.U, s.tree = R, Q, F, U, BVHTree.FromPolygons(R.tolist(), F)
        f = np.array(F); n = np.cross(Q[f[:, 2]] - Q[f[:, 0]], Q[f[:, 3]] - Q[f[:, 1]])
        s.N = np.zeros_like(Q)
        for i in range(4):
            np.add.at(s.N, f[:, i], n)
        s.N = unit(s.N)

    def at(s, p, off=0.0, ray=None):
        """(point, uv, normal) at `off` metres over the cloth nearest to p, or met from p along `ray`."""
        hit = s.tree.ray_cast(Vector(p), Vector(ray)) if ray is not None else s.tree.find_nearest(Vector(p))
        f = s.F[hit[2]]
        a, h = s.R[list(f)], np.array(hit[0])
        for tri in ((0, 1, 2), (0, 2, 3)):
            e0, e1, q = a[tri[1]] - a[tri[0]], a[tri[2]] - a[tri[0]], h - a[tri[0]]
            A = np.array(((e0 @ e0, e0 @ e1), (e0 @ e1, e1 @ e1)))
            b = np.linalg.solve(A + np.eye(2) * 1e-14, (q @ e0, q @ e1))
            if b.min() > -1e-3 and b.sum() < 1.001 or tri[1] == 2:
                break
        w = np.array((1 - b.sum(), b[0], b[1])); i = [f[j] for j in tri]
        n = unit(w @ s.N[i])
        return w @ s.Q[i] + n * off, w @ np.array(s.U[hit[2]])[list(tri)], n

    def lay(s, P, offs, ray=(-1, 0, 0)):
        """A grid of cut-out points (y, z) on the front of the shirt, laid on at heights `offs`: (points, uvs)."""
        q = [[s.at((.4, y, z), o, ray) for (y, z), o in zip(r, h)] for r, h in zip(P, offs)]
        return np.array([[c[0] for c in r] for r in q]), [[tuple(c[1]) for c in r] for r in q]


BUTTONS = ((.0021, -.1427), (.0030, -.1974), (.0002, -.2717), (-.0011, -.3364), (-.0049, -.3970), (-.0060, -.4480))      # (y, z) of the shirt's own buttons, read off its scan


def button(g, p, n, r=.0054, spin_=0.0):
    """Four-holed shirt button: a rolled rim round a dished face, thread in the holes, standing on its shank."""
    x = unit(np.cross(n, (math.sin(spin_), math.cos(spin_), .3)))
    m = Matrix((x, np.cross(n, x), n)).transposed().to_4x4(); m.translation = Vector(p)
    b, th = worn("cab_driver_btn", "trim_black"), M("trim_black")
    g.lathe([(r * .93, 0), (r, .0006), (r * .97, .0013), (r * .84, .0017), (r * .70, .0013), (r * .55, .0010), (.0001, .0009)], b, 26, SEAT @ m)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        g.lathe([(r * .125, .00115), (.0001, .00118)], th, 8, SEAT @ m @ T(r * .27 * math.cos(a), r * .27 * math.sin(a), 0))
    for sx in (1, -1):
        g.tube([(sx * r * .19, r * .19 * q, .00125 + .0004 * (1 - q * q)) for q in (-1, 0, 1)], .00042, worn("cab_driver_shirt", "shirt_driver"), 5, M=SEAT @ m)


def normals(v, f):
    f = np.array(f); n, k = np.zeros_like(v), np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for i in range(4):
        np.add.at(n, f[:, i], k)
    return unit(n)


def sinews(v, f, h):
    """What a closed fist shows on its back and a mitten does not: four knuckles with a dip between each two, and from every one of them a tendon, not quite a millimetre high, running to the wrist."""
    n, back, G, w = normals(v, f), -h["frame"][2], h["joints"], h["w"]
    on = ease(n @ back, .15, .60); rise = np.zeros(len(v))
    A = G[1:, 0]; B = w + (A - w) * .10 + (A - A.mean(0)) * .18
    for i in range(4):
        e = B[i] - A[i]; L = np.linalg.norm(e); e = e / L; side = unit(np.cross(e, back)); d = v - A[i]; s_, y = d @ e, d @ side
        rise += (.00095, .00100, .00095, .00080)[i] * np.exp(-(y / (.0019 + .0008 * np.clip(s_ / L, 0, 1))) ** 2) * ease(s_, -.002, .008) * (1 - ease(s_, .55 * L, .92 * L))
        rise += .0011 * np.exp(-((s_ + .001) / .0065) ** 2 - (y / .0052) ** 2)
        if i < 3:
            m = (A[i] + A[i + 1]) / 2; d = v - m; rise -= .0010 * np.exp(-((d @ e - .003) / .0085) ** 2 - ((d @ side) / .0036) ** 2)
    return v + n * (rise * on)[:, None]


def driver(g):
    """The man at the wheel, for every cab in the street: a photographed face of fifty-odd with cropped hair, a dark work shirt washed soft, its own collar open over a grey
    crew-neck vest, sleeves shoved up off the wrists (MakeHuman CC0, fitted to his own body and let settle into its folds), both hands closed on the rim at ten and two."""
    from core import garments
    from modules.people import MIX
    mix, X = MIX[WHO], np.array(SEAT)
    V, F, U, J = garments.fitted("male_casualsuit01", mix)
    body, G = heads.head(mix, whole=True)
    K, UV = knuckles(body), heads.base()[1]
    hand = {s: grip(body, G["body"], J, K[s], s, a, sg, X) for s, a, sg in HANDS}
    up, fo = [hand[s]["up"] for s in "lr"], [hand[s]["fo"] for s in "lr"]
    down = X[:3, :3].T @ np.array((0, 0, -1.0))
    skin_ = worn("cab_driver_skin", "skin")
    for s, a, sg in HANDS:
        h = hand[s]
        v, f, u = garments.smooth(h["v"], h["f"], [UV[q] for q in h["uv"]], 2)
        v = sinews(v, f, h)
        d = h["near"](v); i = np.nonzero(d < R_RIM + .0002)[0]      # flesh gives where it is pressed on the leather
        c = h["ring"][[int(np.argmin(((h["ring"] - v[j]) ** 2).sum(1))) for j in i]] if len(i) else np.zeros((0, 3))
        v[i] = c + unit(v[i] - c) * (R_RIM + .0002)
        h["skin"] = v
        h["pads"] = [round(float(h["near"](h["v"][h["W"][n, 2] > .85]).min() - R_RIM) * 1000, 2) for n in range(5)]      # millimetres from the pad of every finger to the leather, before the flesh gives
        h["bite"] = round(float((R_RIM - h["near"](h["v"]).min()) * 1000), 2)
        if max(h["pads"]) > 4 or h["bend"][1:, 1].min() < 45 or h["bend"][1:, 2].min() < 25 or h["bite"] > 2.5:
            raise ValueError(f"the {s} hand does not hold the wheel: pads {h['pads']} mm, bends {h['bend'].round(0).tolist()}, {h['bite']} mm into the rim")
        g.add(v, f, skin_, u, True, M=SEAT)
    # --- the shirt: cut from the suit by its UV islands, sleeves pushed up, posed, settled
    cloth_ = np.array([not .350 < q[:, 0].mean() < .715 for q in U])
    tag = np.zeros(len(V), bool); tag[np.unique([j for i in np.nonzero(cloth_)[0] for j in F[i]])] = True
    v, f, u = garments.pick(V, F, U, tag)
    f, u = zip(*[(a, b) for a, b in zip(f, u) if not .350 < b[:, 0].mean() < .715])
    r, f, u = garments.smooth(v, list(f), list(u), 1)
    slid, along = r.copy(), np.zeros(len(r))
    for s, _, sg in HANDS:
        E_, H_ = J[f"{s}-elbow"], J[f"{s}-hand"]
        ax, L2 = unit(H_ - E_), np.linalg.norm(H_ - E_)
        t = (r - E_) @ ax / L2
        arm = (r[:, 1] * sg > .10) & (np.linalg.norm(r - E_ - np.clip(t, 0, 1.3)[:, None] * (H_ - E_), axis=1) < .115) & (t > .1)
        shift = t[arm].max() - CUFF
        slid[arm] -= (shift * ease(t[arm], .10, .96))[:, None] * ax * L2
        along[arm] = t[arm]
    sit = lambda q: q + np.stack([.012 * ease(q[:, 2], -.22, -.42), 0 * q[:, 0], .026 * ease(q[:, 2], -.20, -.46)], 1)      # the small of the back sinks into the seat: what cloth there is gathers over the belt
    Q, _, _ = garments.arms(sit(slid), J, up, fo)
    B_, _, _ = garments.arms(sit(body), J, up, fo)
    core_ = [tuple(c[0] for c in q) for q in G["body"] if all(-.60 < body[c[0], 2] < .0 and not (abs(body[c[0], 1]) > .30 and (body[c[0]] - J["l-hand" if body[c[0], 1] > 0 else "r-hand"]) @ (.5, 0, -.5) > .01) for c in q)]
    hold = np.clip(ease(along, .99, 1.04) + ease(r[:, 2], -.075, -.035) * (np.abs(r[:, 1]) < .115) + ease(r[:, 2], -.440, -.462) * (along == 0), 0, 1)
    hold = np.maximum(hold, .06 * np.exp(-((r[:, 1] - np.interp(r[:, 2], [b[1] for b in BUTTONS[::-1]], [b[0] for b in BUTTONS[::-1]])) / .010) ** 2) * ((r[:, 0] > .02) & (r[:, 2] < -.12) & (np.abs(r[:, 1]) < .05)))      # the placket is four layers thick: it hardly gives
    e = np.unique(np.sort(np.concatenate([np.array(f)[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); cnt = np.maximum(np.bincount(e.ravel(), minlength=len(Q)), 1)[:, None]
    ply = np.zeros(len(Q))                                    # yoke, armhole and sleeve head meet at the point of the shoulder, seam on seam: it lies smooth there, and in front of the armpit it hangs from it in one piece
    for s, _, sg in HANDS:
        S_ = J[f"{s}-shoulder"]
        for c_, rad, k in (((.030, .000, .020), .062, 1.0), ((.055, -.030 * sg, -.060), .052, .8)):
            ply = np.maximum(ply, k * np.exp(-(np.linalg.norm(r - S_ - c_, axis=1) / rad) ** 4))
    for _ in range(26):
        Q = Q + ply[:, None] * .55 * (np.stack([np.bincount(e[:, 0], Q[e[:, 1], a], len(Q)) + np.bincount(e[:, 1], Q[e[:, 0], a], len(Q)) for a in range(3)], 1) / cnt - Q)
    hold = np.maximum(hold, .20 * ply)
    turned = {}
    for (s, _, sg), u_, f_ in zip(HANDS, up, fo):              # the end of each sleeve is a tube again, round the arm that fills it: the turned cuff goes on that
        S_, E_, H_ = (J[f"{s}-{j}"] for j in ("shoulder", "elbow", "hand"))
        c = Tube(S_ + u_ * np.linalg.norm(E_ - S_), f_, np.linalg.norm(H_ - E_), Q[along > .5 * (r[:, 1] * sg > 0) + 9 * (r[:, 1] * sg <= 0)], hand[s]["skin"])
        m = np.nonzero((along > .5) & (r[:, 1] * sg > 0))[0]
        t, th, rad = c.polar(Q[m]); k = ease(t, CUFF - .30, CUFF - .19); t = np.where(t > CUFF - .03, CUFF - .03 + (t - CUFF + .03) * .2, t)
        Q[m] = c.at(t, th, rad * (1 - k) + c.r(th, t) * k); hold[m] = np.maximum(hold[m], k)
        turned[s] = c
    x = drape(Q, .5 * r + .5 * slid, f, hold, (B_, core_, down))
    R2 = garments.smooth(r, f, u, 1)[0]
    x, f, u = garments.smooth(x, f, u, 1)
    shirt = worn("cab_driver_shirt", "shirt_driver")
    g.add(x, f, shirt, u, True, M=SEAT)
    sew = Sewn(R2, x, f, u)
    _man.update(hand=hand, shirt=(x, f), body=(B_, core_), sew=sew)
    trim(g, sew, shirt)
    for s, _, sg in HANDS:
        cuff(g, turned[s], shirt, sg)
    lap(g, garments, mix, J, V, F, U)
    vest(g, body, G, mix, (x, f))
    skull(g, mix)


CUFF = .925                                                   # where his sleeves end, by the length of the forearm: the wrists are bare


# where his hair ends, by bearing from the nose (degrees; both sides alike): height over the chin, read off the stubble of the photographed scalp. Up a little to the corners of the
# brow, down over the temples to a short sideburn, round the ear, and down again to the nape
EDGE = np.array(((0, .180), (15, .181), (30, .183), (42, .186), (50, .184), (56, .168), (62, .154), (68, .140), (73, .122), (76, .104), (82, .102), (86, .113), (90, .125), (100, .125), (106, .111), (112, .094), (120, .083), (140, .078), (180, .076)))
CROWN = np.array((-.070, .010, .207))                         # the whorl his hair grows from


class Pate:
    """The top of his head as a place for hair: the photographed head without its ears, and how far (metres) any point of it lies inside the hairline."""

    def __init__(s, mix):
        s.v, s.f, _ = heads.head(mix)[0]
        s.f = [q for q in s.f if (np.abs(s.v[list(q), 1]) < .0775).all()]
        s.tree = BVHTree.FromPolygons(s.v.tolist(), [tuple(q) for q in s.f])
        s.slope = np.gradient(np.interp(np.arange(181), *EDGE.T)) / math.radians(1) / .088

    def inside(s, q):
        q = np.atleast_2d(q); a = np.degrees(np.abs(np.arctan2(q[:, 1], q[:, 0] + .010)))
        return (q[:, 2] - np.interp(a, *EDGE.T)) / np.sqrt(1 + np.interp(a, np.arange(181), s.slope) ** 2)

    def out(s, q):
        """Away from the skull, without its facets."""
        return unit((np.asarray(q) - (-.010, 0, .104)) / (np.array((.101, .082, .125)) ** 2))

    def lay(s, q):
        return np.array([s.tree.find_nearest(Vector(p))[0] for p in q])


def scalp(pate, n=128, m=22):
    """The dark ground his hair stands on: a skin of it a millimetre over the skull, drawn in from the hairline, its hem tucked under the skin of the temples and the neck. What one sees at the edge is hairs."""
    c, rows = Vector((-.010, 0, .104)), []
    for i in range(n):
        a = 2 * math.pi * i / n; far = 0
        el = np.radians(np.arange(89.5, -45, -1.0)); P = []
        for e in el:
            d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); h = pate.tree.ray_cast(c + d * .3, -d)
            if h[0] is None:
                break
            P.append(np.array(h[0]))
        P = np.array(P); ins = pate.inside(P) - .0070 - .0012 * math.sin(a * 13) - .0008 * math.sin(a * 23 + 1); k = int(np.argmax(ins < 0)) or len(P) - 1
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[k - 1] + (L[k] - L[k - 1]) * min(1, ins[k - 1] / max(ins[k - 1] - ins[k], 1e-9)), m)
        q = np.stack([np.interp(t, L, P[:, j]) for j in range(3)], 1)
        rows.append(q)
    q = np.array(rows)
    for _ in range(3):
        q[:, 1:] = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0))[:, 1:] / 4
    q = pate.lay(q.reshape(-1, 3)); up = np.full(m, .0016); up[-3:] = .0011, .0004, -.0020
    return (q + pate.out(q) * np.tile(up, n)[:, None]).reshape(n, m, 3)


BROW = lambda t: .1325 + .0060 * np.sin(math.pi * (.02 + .68 * t)) - .0030 * t ** 2      # height of an eyebrow from the nose (0) to its tail (1): a low arch along the edge of the socket, its tail a little over its root


def lash_line(mix, n=25):
    """The edge of either upper lid, {side: points} from the nose outwards."""
    (v, f, _), _ = heads.head(mix); tree = BVHTree.FromPolygons(lids(v).tolist(), [tuple(q) for q in f]); out = {}
    for sg in (1, -1):
        P = []
        for y in np.linspace(-.0098, .0092, n):
            for z in np.arange(-.0045, .0060, .00015):
                r2 = EYE[1] ** 2 - y * y - z * z; h = tree.ray_cast(Vector((.2, sg * (EYE[0][1] + y), EYE[0][2] + z)), Vector((-1, 0, 0)))
                if h[0] and h[0].x > EYE[0][0] + math.sqrt(r2) + .0001 and z > -.0040 + 60 * max(0, y - .004) ** 1.6:
                    P.append(np.array(h[0])); break
        P = np.array(P)
        for _ in range(3):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        out[sg] = P
    return out


def driver_hair(name="hair_taxi_driver"):
    """His hair, one by one (native Curves): a barber's crop, dry, short back and sides, brushed forward and a little to the right, thick to the hairline; and his brows. One
    datablock for every cab the lens comes close to. Every hair stands in his scalp."""
    from modules.people import MIX
    pate, r, K = Pate(MIX[WHO]), np.random.default_rng(41), 12
    v, f = pate.v, np.array([q for q in pate.f if len(q) == 4])
    a, b, c, d = (v[f[:, i]] for i in range(4))
    area = np.linalg.norm(np.cross(c - a, d - b), axis=1) * (pate.inside((a + b + c + d) / 4) > -.012)

    def roots(n):
        i = r.choice(len(f), n, p=area / area.sum()); s, t = r.random((2, n, 1))
        return (a[i] * (1 - s) + b[i] * s) * (1 - t) + (d[i] * (1 - s) + c[i] * s) * t
    from mathutils import noise
    wave = lambda q, k, o: np.array([noise.noise_vector(Vector(p) * k + Vector((o, 0, 0))) for p in q])

    def grow(p, L, H, fine, loose=0.0):
        """Hairs from roots p, lengths L, standing H off the skull in the end. The way they fall: away from the whorl, forward and across on top, down at the sides, in locks a finger wide."""
        n = len(p); top = ease(p[:, 2] + .30 * np.maximum(p[:, 0], 0), .150, .205)[:, None]; side = np.sign(p[:, 1:2])
        way = unit(p - CROWN) * .55 + np.array((.62, -.42, 0)) * top + (np.array((-.10, 0, -1.0)) + side * (0, .02, 0)) * (1 - top)
        way = way + (.34 * wave(p, 62, 0) + .24 * wave(p, 150, 7)) * (.62 + .38 * top) + r.normal(0, 1, (n, 3)) * (.13 + .04 * top + loose)
        bend = r.normal(0, 1, (n, 3)) * (.10 + loose) + np.array((0, 0, -.22)) * top
        q, rows, ds = p.copy(), [p - pate.out(p) * .0006], L / (K - 1)
        for j in range(1, K):
            t = j / (K - 1); o = pate.out(q); g = way + bend * t; g = unit(g - (g * o).sum(1, keepdims=True) * o)
            q = pate.lay(q + g * ds[:, None])
            rows.append(q + pate.out(q) * (H * (1 - (1 - t) ** 1.7) * (1 - .10 * top[:, 0] * t * t))[:, None] + fine * t)
        return np.stack(rows, 1)
    # the cut: every root inside the hairline, fewer and fewer over the last six millimetres of it
    p = roots(46000); ins = pate.inside(p); p = p[r.random(len(p)) < ease(ins + r.normal(0, .0009, len(p)), -.0016, .0062)]; ins = pate.inside(p); n = len(p)
    up = ease(p[:, 2] + .25 * np.maximum(p[:, 0], 0), .085, .190); back = np.abs(np.arctan2(p[:, 1], p[:, 0] + .010))
    L = (.0055 + .0265 * up ** 1.35) * r.uniform(.62, 1.12, n); L = np.where(up < .72, np.minimum(L, .0030 + 1.10 * np.maximum(ins, 0) + .0016 * r.random(n)), L)
    front = (back < 1.0) * ease(ins, .030, .004); L = L * (1 - .52 * front)      # the front is cut to lie on the brow, not over it
    H = np.maximum(.40, .16 + .84 * up) * .0112 * (.30 + .70 * r.random(n) ** .8) * r.uniform(.85, 1.18, n) * np.clip(.35 + ins / .016, .35, 1)      # sides: four tenths of the depth on top, each hair a little more or less
    s = [grow(p, L, H, r.normal(0, .00035, (n, 3)))]
    m = r.random(n) < .042                                    # and one in twenty-five goes its own way
    s.append(grow(p[m], L[m] * 1.10, H[m] * 1.35 + .0016 * up[m], r.normal(0, .0009, (m.sum(), 3)), .30))
    # what closes the edge of it all round, and the temples and sideburns: short hairs right up to the line, thinning out
    q = roots(70000); i_ = pate.inside(q); q = q[(i_ > .0005) & (i_ < .017) & (r.random(len(q)) < ease(i_, -.0015, .0045))][:9000]; n = len(q); i_ = pate.inside(q)
    s.append(grow(q, np.minimum(r.uniform(.006, .013, n), .0035 + i_ * 1.2), r.uniform(.0008, .0034, n), r.normal(0, .0003, (n, 3)), .04))
    q = roots(90000); a_ = np.degrees(np.abs(np.arctan2(q[:, 1], q[:, 0] + .010))); i_ = pate.inside(q)
    q = q[(a_ > 47) & (a_ < 86) & (i_ > -.0022) & (i_ < .013) & (r.random(len(q)) < ease(i_, -.0030, .0040))][:1600]; n = len(q)
    s.append(grow(q, r.uniform(.004, .009, n), r.uniform(.0007, .0022, n), r.normal(0, .0002, (n, 3)), .05))
    # brows: twelve hundred, full towards the nose, thinning and dropping along the edge of the socket to the tail
    head_ = BVHTree.FromPolygons(v.tolist(), [tuple(q) for q in pate.f]); n = 1200; rows = []
    sg, t = r.choice((-1, 1), n), r.beta(1.1, 1.7, n)
    y = .0135 + .0365 * t + r.normal(0, .0011, n); z = BROW(t) + np.clip(r.normal(0, 1, n), -1.9, 1.9) * .0022 * (1.05 - .37 * t)
    L, an = r.uniform(.0050, .0088, n) * (1 - .25 * t), (1.25 - 1.55 * np.minimum(1, t * 2.2)) * .55 - .16 * t + r.normal(0, .16, n)      # by the nose they stand up, further out they lie over towards the temple
    H = r.uniform(.0004, .0015, n)
    for i in range(n):
        row, y_, z_, a_ = [], y[i], z[i], an[i]
        for j in range(K):
            h = head_.ray_cast(Vector((.4, sg[i] * y_, z_)), Vector((-1, 0, 0)))
            row.append(np.array(h[0]) + np.array(h[1]) * (-.0004 + H[i] * math.sin(math.pi * .62 * j / (K - 1))))
            y_, z_ = y_ + math.cos(a_) * L[i] / (K - 1), z_ + math.sin(a_) * L[i] / (K - 1); a_ -= .35 / K
        rows.append(row)
    s.append(np.array(rows))
    # lashes: short, straight and pointing down, as his are; what one sees of them is a dark line over the eye
    lash, n = lash_line(MIX[WHO]), 150; rows = []
    for sg in (1, -1):
        L = lash[sg]
        for t in np.sort(r.uniform(.03, .97, n)):
            i = t * (len(L) - 1); j = min(int(i), len(L) - 2); p = L[j] + (L[j + 1] - L[j]) * (i - j); l = r.uniform(.0032, .0058) * (.55 + .45 * math.sin(math.pi * t)); u = np.linspace(0, 1, K)
            way = np.array((.86, sg * (.42 * (t - .35) + r.normal(0, .10)), -.42)); rows.append(p + (u * l)[:, None] * unit(way) + (u ** 2 * l * .30)[:, None] * np.array((0, 0, 1.0)))
    s.append(np.array(rows))
    cap = scalp(pate); n, m = cap.shape[:2]                   # no hair without a root
    ground = BVHTree.FromPolygons(cap.reshape(-1, 3).tolist(), [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)])
    for i in range(4):
        s[i] = s[i][[ground.find_nearest(Vector(p))[3] < .0100 for p in s[i][:, 0]]]
    P = np.concatenate(s); X = np.array(SEAT); C = nod0(P.reshape(-1, 3)) @ X[:3, :3].T + X[:3, 3]
    h = bpy.data.hair_curves.new(name); h.add_curves([K] * len(P)); h.attributes["position"].data.foreach_set("vector", C.astype(np.float32).ravel())
    t = np.linspace(0, 1, K); w = np.concatenate([np.full(len(q), (.000046, .000046, .000042, .000040, .000075, .000050)[i]) for i, q in enumerate(s)])
    h.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", (w[:, None] * (1 - .72 * t[None] ** 2)).astype(np.float32).ravel())
    h.materials.append(worn("cab_driver_hair", "hair_strand"))
    _man["hairs"] = [len(q) for q in s]
    return h


EYE = np.array((.066, .0293, .112)), .01552                    # his left eyeball: middle and radius, as the lids of the base head fit it


def lids(v):
    """The upper lids of a man who is awake: raised by a millimetre and laid back against the eye. The base head's stand well out over it and hide the pupil."""
    v = v.copy(); z = (v[:, 2] - EYE[0][2]) * 1000
    side = np.clip(1 - ((np.abs(v[:, 1]) - EYE[0][1]) / .0138) ** 2, 0, 1) * (v[:, 0] > EYE[0][0] + .003)
    v[:, 2] += .0011 * side * ease(z, -1.5, 1.2) * (1 - ease(z, 3.0, 10.5))
    v[:, 0] -= .0017 * side * ease(z, -.8, 1.6) * (1 - ease(z, 3.0, 11.0))
    return v


def eye(g, sg, X):
    """An eyeball with a cornea standing out over the iris, so that it finds the lamps of the street as an eye does. UV: metres over the front of it / .032, the pupil in the middle."""
    c, R = EYE; c = c * (1, sg, 1); m, n = 26, 56
    th = np.r_[np.linspace(0, .42, 15), np.linspace(.50, 1.35, m - 15)]; a = np.arange(n + 1) * 2 * math.pi / n
    look = np.array(Ry(3.0))[:3, :3]                          # the road a dozen metres ahead of the bonnet
    P, uv = [], []
    for q in a:
        r_ = R * np.sin(th); up = .00105 * np.clip(1 - (r_ / .0061) ** 2, 0, 1) ** 1.35
        d = np.stack([np.cos(th), np.sin(th) * math.cos(q), np.sin(th) * math.sin(q)], 1)
        P.append((d * (R + up)[:, None]) @ look.T + c); l = R * th / .032
        uv.append([(.5 + k * math.cos(q), .5 + k * math.sin(q)) for k in l])
    P = np.array(P); P[-1] = P[0]; ball = nod0(P.reshape(-1, 3)).reshape(P.shape)
    mt = worn("cab_driver_eye", "eye_white")
    if mt.name == "cab_driver_eye":
        return g.grid(ball, mt, M=SEAT, uv=uv)
    k = int(np.argmax(R * np.sin(th) > .0059))
    g.grid(ball[:, :k + 1], M("iris"), M=SEAT); g.grid(ball[:, k:], mt, M=SEAT)


class Tube:
    """The end of a sleeve as a smooth tube round the forearm: radius by bearing and by distance from the elbow (in forearms), fitted to the cloth there, clear of the flesh inside and not hanging off it."""

    def __init__(s, o, ax, L, cloth, flesh):
        s.o, s.ax, s.L = o, ax, L
        s.e1 = unit(np.cross(ax, (0, 0, 1.0))); s.e2 = np.cross(ax, s.e1)
        s.k, s.c = 0.0, np.zeros(10)
        t, th, r = s.polar(cloth); m = t > CUFF - .24
        a = np.linalg.lstsq(s.basis(th[m], t[m]), r[m], rcond=None)[0]
        t, th, r = s.polar(flesh); m = (t > CUFF - .18) & (t < CUFF + .02)
        s.c = .30 * a + .70 * np.linalg.lstsq(s.basis(th[m], t[m]), r[m], rcond=None)[0]
        air = s.r(th[m], t[m]) - r[m]
        s.k = max(.0040 - air.min(), .0085 - air.mean())

    def basis(s, th, t):
        b = np.stack([np.ones_like(th), np.cos(th), np.sin(th), np.cos(2 * th), np.sin(2 * th)], 1)
        return np.concatenate([b, b * (t - CUFF)[:, None]], 1)

    def r(s, th, t):
        th, t = np.broadcast_arrays(np.asarray(th, float), np.asarray(t, float))
        return (s.basis(th.ravel(), t.ravel()) @ s.c + s.k).reshape(th.shape)

    def polar(s, q):
        d = q - s.o; a, b, c = d @ s.ax, d @ s.e1, d @ s.e2
        return a / s.L, np.arctan2(c, b), np.hypot(b, c)

    def at(s, t, th, r):
        t, th, r = np.broadcast_arrays(np.asarray(t, float), th, r)
        return s.o + (t * s.L)[..., None] * s.ax + (r * np.cos(th))[..., None] * s.e1 + (r * np.sin(th))[..., None] * s.e2


def cuff(g, c, shirt, sg):
    """A buttoned cuff, shoved up the arm: two thicknesses of cloth round the end of the sleeve, a rolled edge, top-stitching, and nothing but shadow and wrist inside."""
    n, w = 72, .038 / c.L
    th = np.linspace(-math.pi, math.pi, n + 1); s_ = np.linspace(0, 1, 9)
    sag = lambda q: .0045 / c.L * np.sin(q + .7) + .0016 / c.L * np.sin(3 * q + sg)      # it has slid up unevenly
    top, end = CUFF - w, CUFF + .004 / c.L
    swell = lambda q, a: .0011 * np.sin(5 * q + 3 * a + sg) * math.sin(math.pi * a) + .0008 * np.sin(9 * q - 5 * a) * math.sin(math.pi * a)      # four layers never lie dead flat
    prof = [(0, -.0016), (0, .0012), (.012, .0027)] + [(a, .0030) for a in s_[1:-1]] + [(.988, .0029), (1.0, .0020), (1.012, .0006), (1.010, -.0008), (.99, -.0016), (.86, -.0020), (.55, -.0020), (.20, -.0022)]
    P = np.stack([c.at(top + sag(th) + (end - top) * a, th, c.r(th, top + (end - top) * min(a, 1)) + o + swell(th, min(max(a, 0), 1))) for a, o in prof], 1)
    P[-1] = P[0]
    nn = np.cross(P[1, 5] - P[0, 5], P[0, 6] - P[0, 5]); out = P[0, 5] - c.o; out = out - (out @ c.ax) * c.ax
    uv = [[(.762 + .137 * (q + math.pi) / (2 * math.pi), .640 + a * .0235) for a, _ in prof] for q in th]
    g.grid(P, shirt, M=SEAT, uv=uv, flip=nn @ out < 0)
    for a in (.09, .92):
        q = c.at(top + sag(th[:-1]) + (end - top) * a, th[:-1], c.r(th[:-1], top + (end - top) * a) + .0031 + swell(th[:-1], a))
        stitch(g, q, shirt, [(.762 + .137 * t, .640 + a * .0235) for t in np.linspace(0, 1, n)], closed=True)
    b = float(np.arctan2((c.e2 @ (.2, sg * .8, -.55)), (c.e1 @ (.2, sg * .8, -.55))))      # the button is on the outside of the wrist, a little under
    t = top + float(sag(b)) + (end - top) * .5; r_ = float(c.r(b, t))
    p = c.at(t, b, r_ + .0036 + float(swell(b, .5))); button(g, p, unit(p - c.at(t, b, 0.0)), .0050, 1.1)


def loops_uv(f, u, n):
    """One UV for every point of a sheet (any of its corners will do for a hem)."""
    out = np.zeros((n, 2))
    for a, b in zip(f, u):
        out[list(a)] = b
    return out


def stitch(g, P, mat, uv=None, r=.00030, closed=False, on=.0030, off=.0013):
    """Top-stitching along a line of points: dashes of thread three millimetres long with the needle holes between them. `uv`: the thread takes the colour of the cloth there."""
    P = np.asarray(P, float); P = np.concatenate([P, P[:1]]) if closed else P
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(1, int(s_[-1] / (on + off))); pitch = s_[-1] / n
    for i in range(n):
        t = pitch * i + np.array((0, .5, 1)) * on * pitch / (on + off); k = len(g.uv)
        g.tube(np.stack([np.interp(t, s_, P[:, a]) for a in range(3)], 1), [r * .7, r, r * .7], mat, 4, M=SEAT)
        if uv is not None:
            c = uv if np.ndim(uv) == 1 else np.array([np.interp(t[1], np.linspace(0, s_[-1], len(uv)), np.asarray(uv)[:, a]) for a in (0, 1)])
            g.uv[k:] = [(float(c[0]), float(c[1]))] * (len(g.uv) - k)


def hem(g, mat, x, f, u, loop, deep=.013, thick=.0015):
    """The edge of a sheet turned under: rolled over its own thickness and run back inside, so no opening ever shows cut paper."""
    loop = np.array(loop); n = len(loop)
    mid = np.zeros((len(x), 3)); c = np.zeros(len(x)); nn = np.zeros((len(x), 3)); on = set(loop.tolist())
    for q in f:
        if on & set(q):
            p = x[list(q)]; m, k = p.mean(0), np.cross(p[2] - p[0], p[3 % len(q)] - p[1])
            for i in q:
                mid[i] += m; c[i] += 1; nn[i] += k
    p, back, out = x[loop], unit(mid[loop] / c[loop][:, None] - x[loop]), unit(nn[loop])
    for _ in range(3):
        back, out = (unit(np.roll(a, 1, 0) + 2 * a + np.roll(a, -1, 0)) for a in (back, out))
    rows = [p, p - back * thick * .45 - out * thick * .35, p - back * thick * .25 - out * thick * .95, p + back * thick - out * thick * 1.25, p + back * deep - out * thick * 1.5]
    uv = loops_uv(f, u, len(x))[loop]
    g.grid(np.stack([np.concatenate([r, r[:1]]) for r in rows], 1), mat, M=SEAT, uv=np.repeat(np.concatenate([uv, uv[:1]])[:, None], 5, 1).tolist())


def trim(g, sew, shirt):
    """What a tailor adds to the cloth: a button stand with its buttons and stitching, a breast pocket under a buttoned flap, welted seams at yoke and armholes, a turned hem at the neck."""
    from core import garments
    x, f, u = sew.Q, sew.F, sew.U
    yb = lambda z: np.interp(z, [b[1] for b in BUTTONS[::-1]], [b[0] for b in BUTTONS[::-1]])
    # button stand
    zz = np.linspace(-.1500, -.4560, 62)
    cs = np.array(((-.0152, -.0006), (-.0149, .0010), (-.0143, .0016), (-.0122, .0018), (-.0116, .0013), (-.0110, .0018), (0, .0020), (.0110, .0018), (.0116, .0013), (.0122, .0018), (.0143, .0016), (.0149, .0010), (.0152, -.0006)))
    P, uv = sew.lay([[(yb(z) + c, z) for c in cs[:, 0]] for z in zz], np.tile(cs[:, 1], (len(zz), 1)))
    g.grid(P, shirt, M=SEAT, uv=uv)
    for i, (y, z) in enumerate(BUTTONS):
        p, _, n = sew.at((.4, y, z), .0017 if i else .0004, (-1, 0, 0))
        button(g, p, n, spin_=i * 1.7)
    # breast pocket: a patch with mitred corners, its mouth sagging a little from what he keeps in it, and a flap over it
    y0, w, z0, h = .0800, .1040, -.2080, .1120
    s_ = np.r_[0, .008, .022, np.linspace(.06, .94, 17), .978, .992, 1]
    foot = lambda a: z0 - h - .0110 * (1 - abs(2 * a - 1))
    v_ = np.r_[np.linspace(0, .95, 16), .978, .992, 1]
    pts = [[(y0 + (a - .5) * w, z0 + (foot(a) - z0) * b) for a in s_] for b in v_]
    edge = lambda a: min(1, min(a, 1 - a) / .022)
    off = [[-.0006 + .0030 * math.sqrt(edge(a)) * math.sqrt(min(1, (1 - b) / .022)) + .0052 * (math.sin(math.pi * a) * math.sin(math.pi * min(1, (1 - b) * .62 + .10))) ** 1.4 * (0 < a < 1) * (b < 1) for a in s_] for b in v_]
    P, uv = sew.lay(pts, off)
    g.grid(P, shirt, M=SEAT, uv=uv)
    lid = lambda a: .0400 + .0095 * (1 - abs(2 * a - 1))
    fl = [[(y0 + (a - .5) * (w + .005), z0 + .0060 - lid(a) * b) for a in s_] for b in v_]
    off = [[-.0006 + (.0040 + .0064 * math.sin(math.pi * a) ** .7 * (1 - (1 - min(1, b * 1.4)) ** 2)) * math.sqrt(edge(a)) * (math.sqrt(min(1, b / .05)) if b < .5 else 1) for a in s_] for b in v_]
    P, uv = sew.lay(fl, off)
    Pn = np.concatenate([P, P[-1:] + np.array((-.0016, 0, .0002)), P[-3:-2] + np.array((-.0022, 0, .0))])      # the flap has a back as well as a front
    g.grid(Pn, shirt, M=SEAT, uv=uv + [uv[-1], uv[-3]])
    p, _, n = sew.at((.4, y0, z0 + .0060 - .0375), .0092, (-1, 0, 0))
    button(g, p, n, .0050, .8)
    def sewline(P_, r=.00030, off=.0004, ray=(-1, 0, 0)):
        q = [sew.at(q, off, ray)[:2] for q in P_]
        stitch(g, [a for a, _ in q], shirt, np.array([b for _, b in q]), r)

    def welt(P_, r=.0010, off=.0001, ray=(-1, 0, 0)):
        q, k = [sew.at(q, off, ray)[:2] for q in P_], len(g.uv)
        g.tube([a for a, _ in q], r, shirt, 5, M=SEAT); g.uv[k:] = [tuple(map(float, q[len(q) // 2][1]))] * (len(g.uv) - k)
    m_ = lambda a: next(h for b, h in zip(v_, range(len(v_))) if b >= a)
    j, e0, e1 = m_(.88), 3, len(s_) - 4
    q = np.concatenate([P[2:j, e0], P[j, e0:e1 + 1], P[2:j, e1][::-1]])      # and round the flap
    stitch(g, q + np.array((.0004, 0, 0)), shirt, np.array(uv[j][len(s_) // 2]))
    for sg in (1, -1):                                        # top-stitching: pocket sides and foot
        sewline([(.4, y0 + sg * (w / 2 - .0050), z) for z in np.linspace(z0 - .046, z0 - h * .97, 16)], off=.0022)
    # armholes: where the pattern changes from body to sleeve
    kind = [0 if q[:, 0].mean() < .35 else 1 if .28 < q[:, 1].mean() < .50 else 2 for q in np.array(u)]
    side = {}
    for i, q in enumerate(f):
        for a, b in zip(q, q[1:] + q[:1]):
            side.setdefault((min(a, b), max(a, b)), set()).add(kind[i])
    nxt = {}
    for (a, b), k in side.items():
        if k == {0, 2}:
            nxt.setdefault(a, []).append(b); nxt.setdefault(b, []).append(a)
    seen, holes = set(), []
    for a in sorted(nxt):
        if a in seen:
            continue
        run = [a]; seen.add(a)
        while True:
            b = next((b for b in nxt[run[-1]] if b not in seen), None)
            if b is None:
                break
            run.append(b); seen.add(b)
        if len(run) > 30:
            q = x[run]
            for _ in range(2):
                q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
            g.tube(q + sew.N[run] * .0001, .0010, shirt, 6, closed=True, M=SEAT)
            holes.append(sew.R[run])
    # yoke: across each shoulder in front, from the collar right into the armhole seam, and straight over the shoulder blades behind
    for sg in (1, -1):
        h = next(q for q in holes if q[:, 1].mean() * sg > 0); top = h[np.argmin(np.abs(h[:, 0] + .014) + 4 * np.maximum(0, h[:, 2].max() - .030 - h[:, 2]))]; y1 = abs(top[1]) - .0010
        path = lambda x0: [(x0 + (top[0] - x0) * t, sg * (.062 + (y1 - .062) * t), .20) for t in np.linspace(0, 1, 52)]
        welt(path(-.004), ray=(0, 0, -1)); sewline([(a + .0055, b, c) for a, b, c in path(-.004)], off=.0003, ray=(0, 0, -1))
    welt([(-.6, y, -.118 - .10 * y * y) for y in np.linspace(-.150, .150, 40)], ray=(1, 0, 0))
    for l in garments.rims(f):
        if np.ptp(x[l][:, 1]) > .12 and x[l][:, 2].max() > -.12:      # the neck; the cuffs are made up apart and the tail is under his belt
            hem(g, shirt, x, f, u, l, .012)


def lap(g, garments, mix, J, V, F, U):
    """His own trousers: the waistband and belt that hold the shirt, and two thighs going away under the dash."""
    tr = M("trouser")
    z = V[:, 2]
    jean = np.zeros(len(V), bool); jean[np.unique([j for q, b in zip(F, U) if .350 < b[:, 0].mean() < .715 for j in q])] = True
    v, f, u = garments.pick(V, F, U, jean & (z > J["pelvis"][2] - .02))
    keep = [i for i, b in enumerate(u) if .350 < b[:, 0].mean() < .715]
    v = v + np.stack([.012 * ease(v[:, 2], -.22, -.42), 0 * v[:, 0], .026 * ease(v[:, 2], -.20, -.46)], 1)
    v, f, u = garments.smooth(v, [f[i] for i in keep], [u[i] for i in keep], 1)
    g.add(v, f, tr, u, True, M=SEAT)
    for sg in (1, -1):
        v, f, u = garments.leg(sg, mix, levels=1)
        C = np.array([(-.030, .086, .742), (.10, .098, .748), (.24, .112, .757), (.345, .122, .760), (.405, .127, .742), (.440, .129, .690), (.452, .130, .600), (.455, .130, .440 + LOW)]) * (1, sg, 1) + (0, -.36, -LOW)
        C = rim_curve(C, levels=2)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        q = (1 - v[:, 2]) * s[-1]
        P = np.stack([np.interp(q, s, C[:, i]) for i in range(3)], 1); tan = np.gradient(C, axis=0)
        t = -unit(np.stack([np.interp(q, s, tan[:, i]) for i in range(3)], 1)); y = unit(np.array((0, 1.0, 0)) - t * t[:, 1:2]); x = np.cross(y, t)
        g.add(P + x * v[:, :1] + y * v[:, 1:2], f, tr, u, True)


def nod(q):
    """The neck follows the head and stays with the chest."""
    q = np.asarray(q, float)
    H_ = np.array(T(.004, 0, 0) @ Rz(LOOK[1]) @ Ry(LOOK[0]))
    w = (ease(q[:, 2], -.150, -.046) * (np.abs(q[:, 1]) < .11))[:, None]
    return q * (1 - w) + (q @ H_[:3, :3].T + H_[:3, 3]) * w


NECK = lambda a: -.0465 - .0015 * np.cos(a)                   # height of the vest's neckline, by bearing from the throat: no skin shows under z 1.10 of the car (checks/audit.py), and he sits low


def vest(g, body, G, mix, shirt=None):
    """A grey crew-neck vest shows in the open collar: ribbed band round the foot of the neck, plain jersey below. It lies on the skin, and no skin shows beneath it."""
    mt = worn("cab_driver_collar", "cab_collar")
    b = nod(body)
    tree = BVHTree.FromPolygons(b.tolist(), [tuple(c[0] for c in q) for q in G["body"] if all(-.26 < body[c[0], 2] < .02 and abs(body[c[0], 1]) < .16 for c in q)])
    def skin_at(a, z):
        o = Vector((-.022, 0, z)); d = Vector((math.cos(a), math.sin(a), 0))
        h = tree.ray_cast(o, d, .16)
        return (np.array(h[0]), np.array(h[1]) * (1 if h[1].dot(d) > 0 else -1)) if h[0] else (np.array(o + d * .10), np.array(d))
    over = BVHTree.FromPolygons(shirt[0].tolist(), shirt[1]) if shirt else None

    def room(a, z):                                           # how far out from the middle of his neck the shirt lies over it
        h = over.ray_cast(Vector((-.022, 0, z)), Vector((math.cos(a), math.sin(a), 0)), .2) if over else (None,)
        return h[3] - .0020 if h[0] else .2
    n = 88
    A = np.linspace(0, 2 * math.pi, n + 1)
    prof = ((.0010, -.0004), (.0002, .0014), (-.0012, .0026), (-.0045, .0031), (-.0085, .0031), (-.0125, .0029), (-.0150, .0023), (-.0160, .0014))
    def sheet(rows):
        P = np.array([[(lambda c: c[0] + c[1] * o)(skin_at(a, z)) for z, o in rows(a)] for a in A])
        P[-1] = P[0]
        for _ in range(3):
            P[:-1] = (np.roll(P[:-1], 1, 0) + 2 * P[:-1] + np.roll(P[:-1], -1, 0)) / 4; P[-1] = P[0]
        d = P[..., :2] - (-.022, 0); l = np.hypot(d[..., 0], d[..., 1])
        k = np.array([[min(room(a + e, p[2] + b) for e in (-.05, 0, .05) for b in (-.004, .004)) for p in r] for a, r in zip(np.arctan2(d[..., 1], d[..., 0]).mean(1), P)])
        P[..., :2] = (-.022, 0) + d * np.minimum(1, k / l)[..., None]      # it never comes through what he wears over it
        return P
    band = sheet(lambda a: [(NECK(a) + dz, o) for dz, o in prof])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(band[:, 3], axis=0), axis=1))]
    g.grid(band, mt, M=SEAT, uv=[[(l, .5 + dz) for dz, _ in prof] for l in L])
    deep = lambda a: .010 + .115 * max(0, math.cos(a / 2 if a < math.pi else math.pi - a / 2)) ** 10
    g.grid(sheet(lambda a: [(NECK(a) - .0140 - deep(a) * t, .0017) for t in np.linspace(0, 1, 15)]), mt, M=SEAT, uv=[[(l, .3 - t * .12) for t in np.linspace(0, 1, 15)] for l in L])


FLOOR = 1.1012                                                # and there the skin of his neck ends, a finger's breadth under the edge of the vest


def skull(g, mix):
    """His head and neck in one skin, his eyes, and the ground his hair stands on. The mesh of heads.head() is carried on down from where the other heads of the street stop: one
    unbroken neck, ending under the vest. All of it wears `cab_driver_skin`; the UVs of the face are moved on by one whole tile, by which the shader knows a face from a hand."""
    skin_ = worn("cab_driver_skin", "skin"); mine = skin_.name == "cab_driver_skin"
    (v0, f0, u0), _ = heads.head(mix)
    (v1, f1, u1), _ = heads.head(mix, collar=-.0980)
    X = np.array(SEAT); car = lambda q: q @ X[:3, :3].T + X[:3, 3]
    c = np.array((-.022, 0)); d = v0[:, :2] - c               # under the vest the neck is drawn in: no skin may come out between collar and shoulder
    l = np.hypot(*d.T); l_ = l * (1 - .40 * ease(NECK(np.arctan2(d[:, 1], d[:, 0])) - v0[:, 2], .006, .022)); w = ease(-v0[:, 2], -.012, .008)
    m_ = v0.copy(); m_[:, :2] = c + d * ((l_ * (1 - w) + np.minimum(l_, .064) * w) / l)[:, None]
    key_ = {tuple(np.round(p, 7)): i for i, p in enumerate(v0)}
    old = np.array([key_.get(tuple(np.round(p, 7)), -1) for p in v1])
    q = nod(v1); q[:, :2] = c + (q[:, :2] - c) * np.minimum(1, .064 / np.maximum(np.hypot(*(q[:, :2] - c).T), 1e-6))[:, None]
    q[old >= 0] = nod0(lids(m_))[old[old >= 0]]
    z = car(q)[:, 2]; under = v1[:, 2] > NECK(np.arctan2(v1[:, 1], v1[:, 0] + .022)) - .022
    keep = [i for i, p in enumerate(f1) if all(under[j] for j in p) and any(z[j] > FLOOR + 1e-5 for j in p)]
    for j in np.unique([j for i in keep for j in f1[i] if z[j] < FLOOR]):      # the last row is cut to one level, on the neck's own surface
        near = [k for i in keep if j in f1[i] for k in f1[i] if z[k] > FLOOR + 1e-5]; b = max(near, key=lambda k: abs(q[k, 2] - q[j, 2]) - np.hypot(*(q[k, :2] - q[j, :2])))
        q[j] = q[j] + (q[b] - q[j]) * (FLOOR - z[j]) / (z[b] - z[j])
    a0, b0, a1, b1 = heads.CROP
    kind = {True: [], False: []}
    for i in keep:
        t = np.array(u1[i]); kind[bool(t[:, 0].min() >= a0 and t[:, 0].max() <= a1 and t[:, 1].min() >= b0 and t[:, 1].max() <= b1)].append(i)
    face_ = kind[True] + kind[False]
    k0 = len(g.m)
    g.add(q, [f1[i] for i in face_], skin_, [[(a + (mine and n < len(kind[True])), b) for a, b in u1[i]] for n, i in enumerate(face_)], True, M=SEAT)
    if not mine:                                              # until the library has his own skin: the photographed face of the hawkers, whose patch ends at the jaw
        g.m[k0:k0 + len(kind[True])] = [g.slot(M("skin_4"))] * len(kind[True])
    for sg in (1, -1):
        eye(g, sg, X)
    pate, dark = Pate(mix), worn("cab_driver_hair", "hair")
    cap = scalp(pate); n = cap.shape
    g.grid(nod0(cap.reshape(-1, 3)).reshape(n), dark, closed_u=True, M=SEAT)
    lash, pate_l = lash_line(mix), BVHTree.FromPolygons(lids(v0).tolist(), [tuple(p) for p in f0])
    for sg in (1, -1):                                        # the beds of his brows, four millimetres down where nobody sees them, and the dark line along the lids
        y = np.linspace(.0125, .0510, 14)
        P = np.array([pate.tree.ray_cast(Vector((.4, sg * a, BROW(min(1, max(0, (a - .0135) / .0365))))), Vector((-1, 0, 0)))[0] for a in y])
        g.tube(nod0(P - pate.out(P) * .0040), .0011, dark, 5, M=SEAT)
        W = []                                                # and the wet edge of the lower lid, where any lamp in the street finds a place to shine
        for y_ in np.linspace(-.0085, .0085, 22):
            z_ = next((z for z in np.arange(-.0020, -.0085, -.0001) for h in [pate_l.ray_cast(Vector((.2, sg * (EYE[0][1] + y_), EYE[0][2] + z)), Vector((-1, 0, 0)))] if h[0] and h[0].x > EYE[0][0] + math.sqrt(EYE[1] ** 2 - y_ * y_ - z * z) + .0001), None)
            if z_ is not None:
                z_ += .0002; W.append((EYE[0][0] + math.sqrt(EYE[1] ** 2 - y_ * y_ - z_ * z_) + .00012, sg * (EYE[0][1] + y_), EYE[0][2] + z_))
        if len(W) > 8 and mine:
            W = np.array(W)
            for _ in range(2):
                W[1:-1] = (W[:-2] + 2 * W[1:-1] + W[2:]) / 4
            k_ = len(g.uv); g.tube(nod0(W), .00020, worn("cab_driver_eye", "eye_white"), 8, M=SEAT); g.uv[k_:] = [(.5 + .0100 / .032, .5)] * (len(g.uv) - k_)
        L = lash[sg]; g.tube(nod0(L + (.0001, 0, -.0001)), .00022 + .00022 * np.sin(np.linspace(.15, math.pi - .1, len(L))), dark, 5, M=SEAT)


def nod0(q):
    H_ = np.array(T(.004, 0, 0) @ Rz(LOOK[1]) @ Ry(LOOK[0]))
    return np.asarray(q, float) @ H_[:3, :3].T + H_[:3, 3]


def interior(g):
    """What the dome lamp shows through wet glass: tan vinyl under white slip covers, dash, meter, the driver."""
    sd, bk, vy, cv, ln = M("seat_dark"), M("trim_black"), M("cab_vinyl"), M("cab_cover"), M("cab_lining")
    R_ = dict(smooth=True, seg=5)                             # upholstery and mouldings have round edges
    g.box((-1.02, 0, .62), (.55, 1.30, .26), vy, bev=.06, **R_); g.box((-1.30, 0, .94), (.15, 1.30, .54), vy, T(-1.30, 0, .7) @ Ry(-10) @ T(1.30, 0, -.7), bev=.05, **R_); g.box((-1.255, 0, 1.12), (.12, 1.24, .26), cv, T(-1.30, 0, .7) @ Ry(-10) @ T(1.30, 0, -.7), bev=.05, **R_)
    g.box((.66, 0, .86), (.34, 1.42, .20), sd, bev=.05, **R_); g.box((-1.60, 0, .93), (.34, 1.40, .05), vy, bev=.02)
    for sg in (1, -1):
        g.box((-.45, sg * .730, .76), (2.3, .04, .44), vy, bev=.02)
    for y in (.36, -.36):
        a = T(-.24, 0, .9) @ Ry(-9) @ T(.24, 0, -.9)
        g.box((.06, y, .62 - LOW * (y < 0)), (.50, .52, .22), vy, bev=.06, **R_); g.box((-.24, y, .895), (.13, .50, .53), vy, a, bev=.05, **R_); g.box((-.245, y, 1.055), (.150, .47, .22), cv, a, bev=.04, **R_); g.box((-.30, y, 1.212), (.070, .22, .085), cv, bev=.03, **R_)
        for q in (-.07, .07):
            g.cyl((-.29, y + q, 1.13), (-.30, y + q, 1.19), .006, M("chrome"), 6)
    g.tube([RIM(a) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)], R_RIM, bk, 16, closed=True)
    k = unit(np.array((.07, 0, .16)))
    hub = frame(Vector((.42, -.36, .98)), Vector((0, 1, 0)), Vector(k), Vector((-k[2], 0, k[0])))      # in the plane of the rim, its axis towards him
    g.lathe([(.0001, -.0150), (.030, -.0160), (.047, -.0200), (.054, -.0270), (.053, -.0400), (.030, -.0600), (.026, -.110)], bk, 40, hub)
    for sg in (1, -1):                                        # two broad spokes dished down to the horn pad
        L = rim_curve([(sg * .176, -.014, -.001), (sg * .150, -.016, -.010), (sg * .105, -.016, -.024), (sg * .040, -.012, -.030)])
        g.grid([[(x, y + .0165 * math.cos(q) * (1 + .35 * (.176 - abs(x)) / .136), z + .0055 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 17)] for x, y, z in L], bk, M=hub, flip=sg > 0)
    g.box((.205, 0, 1.375), (.05, .24, .06), bk, bev=.01, **R_)      # interior mirror
    g.box((.50, .02, .985), (.10, .17, .055), bk, bev=.008, **R_); g.quad((.449, .09, .965), (.449, -.05, .965), (.449, -.05, 1.002), (.449, .09, 1.002), M("cab_meter"))      # fare meter
    g.quad((-1.27, -.45, 1.512), (-1.27, .45, 1.512), (.10, .46, 1.512), (.10, -.46, 1.512), ln)      # headlining; its back corners keep under the fall of the roof
    g.box((-.02, -.10, 1.500), (.075, .15, .012), M("cab_dome"), bev=.003)      # the dome lamp between the front seats, left on low
    g.quad((.4872, -.47, .893), (.4872, -.25, .893), (.4872, -.25, .954), (.4872, -.47, .954), bk); g.quad((.4885, -.25, .893), (.4885, -.47, .893), (.4885, -.47, .954), (.4885, -.25, .954), bk)      # instruments: a black panel, dark from outside
    lit = M("cab_dash")
    for y, turn in ((-.303, 58), (-.417, -35)):               # speed and revolutions: a ring, its marks and a needle, lit from behind
        m = frame(Vector((.4860, y, .9235)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
        g.lathe([(.0252, 0), (.0266, 0)], lit, 40, m)
        for a in np.linspace(-120, 120, 13):
            g.quad((-.0008, .0196, 0), (.0008, .0196, 0), (.0008, .0238, 0), (-.0008, .0238, 0), lit, M=m @ Rz(a))
        g.quad((-.0009, -.004, .0006), (.0009, -.004, .0006), (.0005, .0185, .0006), (-.0005, .0185, .0006), lit, M=m @ Rz(turn))
    for i, z in enumerate((.940, .930, .920, .910)):          # fuel and heat between them
        g.quad((.4860, -.352, z), (.4860, -.352 - .004 * (4 - i), z), (.4860, -.352 - .004 * (4 - i), z + .0045), (.4860, -.352, z + .0045), lit)
    g.box((.530, -.36, .966), (.105, .285, .026), bk, bev=.010, smooth=True, seg=4)      # and the hood over them
    driver(g)
    # FOR HIRE flag, lit, low in the nearside corner of the screen and turned a little to the pavement: its face reads to the kerb, its back through the driver's window
    m = T(.555, .44, 1.105) @ Rz(18) @ frame(Vector((0, 0, 0)), Vector((0, 1, 0)), Vector((-.35, 0, .936)), Vector((.936, 0, .35)))
    g.box((0, 0, 0), (.270, .196, .016), bk, m, bev=.004)
    for sx in (1, -1):
        g.quad((-.126 * sx, -.088, .010 * sx), (.126 * sx, -.088, .010 * sx), (.126 * sx, .088, .010 * sx), (-.126 * sx, .088, .010 * sx), M("sg_taxi_hire"), M=m)
    for y0 in (-.50, .06):                                    # wipers lie on the screen
        P = []
        for dy, v_ in ((0, .035), (.16, .075), (.32, .105), (.50, .120)):
            y, b = y0 + dy, .796 + (.622 - .796) * v_ ** 1.16
            P.append((.845 + (.205 - .845) * v_ ** 1.06 + (.085 - .015 * v_) * (1 - (y / b) ** 2) + .014, y, Z0 + (ZR - Z0) * v_ + .006))
        g.tube(P, .0052, bk, 6)
    g.lathe([(.013, 0), (.011, .009), (.005, .015), (.0001, .016)], bk, 12, T(-1.98, .768, 1.000))      # rear-quarter radio aerial base outside the rear screen and boot lid gap
    g.tube([(-1.98, .768, 1.005), (-2.18, .785, 1.68)], .0022, M("chrome"), 5)


def wheel():
    """Steel wheel behind its five-window trim; tyre with sidewall steps and sipes."""
    g = Geo()
    ty, hc, bk, cc = M("tyre"), M("hubcap"), M("trim_black"), M("car_chrome")
    m = Rx(90)
    grow = lambda q: .205 + (q - .205) * (WR - .205) / .1075
    prof = [(.205, .072), (.222, .084), (.240, .0885), (.246, .0905), (.275, .092), (.298, .084), (.308, .070), (.312, .035), (.3125, .012), (.3125, -.012), (.312, -.035), (.308, -.070), (.298, -.084), (.275, -.092), (.235, -.088), (.205, -.072)]
    g.lathe([(grow(a), b) for a, b in prof], ty, 72, m)
    g.lathe([(.262, .0912), (.264, .0940), (.268, .0940), (.270, .0915)], ty, 72, m)      # raised band round the sidewall
    for i in range(72):
        a = 2 * math.pi * i / 72
        for y in (-.052, .052):
            g.box((0, 0, 0), (.0045, .034, .006), bk, Ry(math.degrees(a)) @ T(0, y, WR))
    # the trim: a dished disc on five broad spokes, five short slots out by the rim between them, a rolled edge and a wide raised cap with the badge
    n, R0, R1 = 240, .138, .178
    prof = [(.050, .083), (.058, .076), (.072, .0715), (.094, .0690), (.120, .0700), (.146, .0735), (.170, .0770), (.178, .0800), (.187, .0815), (.197, .0780), (.206, .0660)]
    pr = np.array([(ip(t, np.arange(len(prof)), [p[0] for p in prof]), ip(t, np.arange(len(prof)), [p[1] for p in prof])) for t in np.linspace(0, len(prof) - 1, 72)])
    for _ in range(2):
        pr[1:-1] = (pr[:-2] + 2 * pr[1:-1] + pr[2:]) / 4
    fifth = 2 * math.pi / 5
    def inside(rad, ang):                                     # signed distance (m) to the edge of the nearest window, positive in the hole
        a = (ang + fifth / 2) % fifth - fifth / 2
        across = rad * np.sin(np.maximum(fifth / 2 - np.abs(a), 0)) - .040      # spokes 80 mm wide
        d = np.minimum(np.minimum(rad - R0, R1 - rad), across)
        cx = np.maximum(.012 - np.minimum(rad - R0, R1 - rad), 0); cy = np.maximum(.012 - across, 0)
        return np.where((cx > 0) & (cy > 0), .012 - np.hypot(cx, cy), d)      # corners rounded to 12 mm
    aa = np.arange(n) * 2 * math.pi / n
    D = np.stack([inside(pr[:, 0], a) for a in aa])
    dish = -.0045 * np.exp(-(np.maximum(-D, 0) / .0055) ** 2)      # the metal turns in round every window
    P = np.stack([np.stack([pr[:, 0] * math.cos(a), -(pr[:, 1] + dish[i]), pr[:, 0] * math.sin(a)], 1) for i, a in enumerate(aa)])
    mid = np.stack([inside((pr[:-1, 0] + pr[1:, 0]) / 2, a + math.pi / n) for a in aa])
    g.grid(P, hc, closed_u=True, mask=mid < .0012)
    for q in range(5):                                        # the turned-in lip of each window
        L = []
        for t in np.linspace(0, 2 * math.pi, 64, endpoint=False):
            lo, hi = 0.0, .06
            for _ in range(22):                               # out from the middle of the window until its edge
                k = (lo + hi) / 2
                rad, ang = .158 + k * math.sin(t), k * math.cos(t) / .158
                lo, hi = (k, hi) if inside(np.array([rad]), ang)[0] > .0006 else (lo, k)
            rad, ang = .158 + lo * math.sin(t), lo * math.cos(t) / .158 + q * fifth
            L.append((rad * math.cos(ang), -(ip(rad, pr[:, 0], pr[:, 1]) - .0052), rad * math.sin(ang)))
        g.tube(L, .0024, hc, 6, closed=True)
    g.lathe([(.080, .040), (.192, .040)], bk, 48, m); g.lathe([(.080, .040), (.080, .066)], bk, 48, m)
    g.lathe([(.100, .068), (.098, .0850), (.080, .0885), (.0001, .0900)], hc, 48, m); g.lathe([(.110, .0685), (.105, .0820), (.101, .079)], cc, 48, m)      # both stand in the dish, never over it
    g.lathe([(.205, .05), (.205, -.07), (.10, -.07)], bk, 36, m); g.lathe([(.203, .064), (.2075, .0765), (.2130, .0830), (.2090, .0890), (.2020, .0840), (.2005, .074)], cc, 72, m)
    badge(g, T(0, -.0905, 0) @ Rx(90), .80)
    g.cyl((.186, -.062, 0), (.200, -.094, 0), .0035, bk, 6)
    return g.mesh("wheel_crown", 32)
