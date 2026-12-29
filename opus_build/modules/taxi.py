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

AX_F, AX_R, WR, WH, HALF = 1.40, -1.385, .326, .320, .760      # axles, free radius of a tyre, height of its hub under load (the foot of it flattens on the road), hub from the centre line
XF, XR = 2.26, -2.41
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
    a, c, b = np.array(P[-1]), np.array((2.125, .826)), np.array((1.99, .838))
    P += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b) for t in np.linspace(0, 1, 24)[1:]]
    for x in np.linspace(1.96, -2.14, 180):
        w = .848 - .010 * max(0, (x - 1.0) / 1.0) ** 2 - .016 * max(0, (-1.2 - x) / .94) ** 2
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


_flank = slice(np.argmax(OP[:, 0] < 1.98), np.argmax(OP[:, 0] < -2.13))


def s_of_x(x):
    return float(ip(-x, -OP[_flank, 0], OS[_flank]))


ZT = np.polyfit([-2.30, -1.9, -1.4, -.8, 0, .8, 1.3, 1.7, 2.0, 2.2], [1.008, 1.013, 1.015, 1.015, 1.013, 1.004, .990, .970, .946, .926], 4)


def zt(x):
    """Shoulder height: one unbroken line from boot to lamps, dead straight along the doors, dropping over the bonnet."""
    return float(np.polyval(ZT, x)) - .55 * max(0, x - 2.02) ** 2 - .9 * max(0, -2.24 - x) ** 1.6


INSET = [(.140, .006), (.078, -.001), (.036, -.013), (.012, -.042)]              # shoulder roll: (inward, down)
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
    for nose, y0, y1, z0, z1 in ((True, .0, .372, .684, .866), (True, .404, .734, .676, .858), (False, .304, .820, .678, .880)):
        for sg in (1, -1):
            end = lambda p, m: (p.x > 1.9 if nose else p.x < -2.2) and y0 - m < sg * p.y < y1 + m and z0 - m < p.z < z1 + m
            for co, no in (((0, sg * y0, 0), (0, 1, 0)), ((0, sg * y1, 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
                fs = [q for q in bm.faces if end(q.calc_center_median(), .08)]
                bmesh.ops.bisect_plane(bm, geom=list({e for q in fs for e in (*q.verts, *q.edges)}) + fs, plane_co=co, plane_no=no, dist=1e-5)
            bmesh.ops.delete(bm, geom=[q for q in bm.faces if end(q.calc_center_median(), 0)], context="FACES")
    bm.verts.index_update()
    out = np.array([p.co for p in bm.verts]), [tuple(p.index for p in q.verts) for q in bm.faces]
    bm.free()
    return out


GAPS = ((.800, .0, .285, .940), (-.262, .0, .285, .940), (-1.157, .030, .66, .940))      # shut lines of the doors: x at z .70, lean, from and to height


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
    ss = np.r_[np.linspace(0, .66, 8), np.linspace(.74, 1.12, 7)]
    x0, x1 = 1.90, -2.10
    ss = np.r_[ss, [s_of_x(x) for x in np.linspace(x0, x1, 88)], S_END - np.linspace(.98, .72, 5), S_END - np.linspace(.62, 0, 7)]
    rows = []
    for s in ss:
        p, n = at(s)
        z0 = zt(p[0])
        q = p - n * INSET[0][0]
        crown = lambda f: .030 * (1 - f * f) * min(1, abs(q[1]) / .5 + .15)
        f0 = float(ip(p[0], (.80, 2.02), (.76, .57)))         # two creases stamped down the bonnet, from the foot of the screen in towards the grille: the field between them stands 8 mm proud
        lift = .008 * min(1, max(0, (2.085 - p[0]) / .10)) * min(1, max(0, (p[0] - .80) / .06))
        half = [(q[0], q[1] * f, z0 + INSET[0][1] + crown(f) + lift * k) for f, k in ((0, 1), (.30, 1), (f0 - .07, 1), (f0 - .013, 1), (f0 + .013, -.12), (f0 + .075, 0))]
        half += [(*(p - n * d), z0 + h) for d, h in INSET]
        for z, d in SIDE:
            half.append((*(p - n * d), min(z, z0 - .060) if z > .89 else z))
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
    g.add(v, [q[::-1] for q in f], M("taxi_red"), None, True)
    skin = BVHTree.FromPolygons(v.tolist(), f)
    bk = M("trim_black")
    for ax in (AX_F, AX_R):                                   # rolled lips and dark wells
        for sg in (1, -1):
            pts = []
            for a in np.linspace(-13, 193, 48):
                x, z = ax + R_ARCH * math.cos(math.radians(a)), WR + R_ARCH * math.sin(math.radians(a))
                pts.append((x, sg * (side_y(x, max(z, .245)) + .0015), z))
            g.tube(pts, .0080, M("taxi_red"), 8)
            g.lathe([(R_ARCH - .010, 0), (R_ARCH - .010, .34), (.0001, .34)], bk, 36, T(ax, sg * .828, WR) @ Rx(90 * sg))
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


def bumper(g, tail):
    """Bumper wrapped round the corner and along the flank to the wheel well, terminating concentrically with the wheel arch in a softly rounded molded edge."""
    bk, red, well = M("bumper"), M("taxi_red"), M("throat")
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

    mid_st = [("mid", float(s), 0.0, False) for s in np.linspace(-s_corner, s_corner, 45)]
    cap_st = lambda sg: [("side", sg, float(t), False) for t in np.linspace(0, 1, 9)[1:]] + [("cap", sg, float(ph), False) for ph in end_phi] + [("cap", sg, math.pi / 2, True)]
    st = cap_st(-1)[::-1] + mid_st + cap_st(1)
    for prof, m in ((top, bk), (low, red)):
        is_top = prof is top
        P = []
        for kind, a1, a2, tk in st:
            row = []
            for j, (o, z) in enumerate(prof):
                ds_stop = d_stop_of_z(z, is_top)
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
                flank_scale = 1.0 - (.46 if is_top else .50) * sm
                open_ = (not is_top) and (not tail) and kind == "mid" and (abs(p[1]) < .345 or .47 < abs(p[1]) < .64)
                o_skin = -side_in(p[0], z)
                o_tuck = o_skin - (.014 if tk else .004)
                o_raw = (slot.get(j, o) if open_ else o) - .004
                if o_raw <= o_tuck:
                    o_ = min(o_raw, o_tuck)
                else:
                    o_flank = o_skin + (o_raw - o_skin) * flank_scale
                    o_ = o_tuck + (o_flank - o_tuck) * k_end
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


def cabin(g):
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

    def outline(v):
        xf, xr = .845 + (.205 - .845) * v ** 1.06, -1.840 + (1.840 - 1.432) * v ** 1.10
        b, rc = .796 + (.622 - .796) * v ** 1.16 + .012 * math.sin(math.pi * v), RC[0] + RC[1] * v
        z = Z0 + (ZR - Z0) * v
        bow, P = .085 - .015 * v, []
        for t in np.linspace(0, 1, nf + 1)[:-1]:
            y = t * (b - rc)
            P.append((xf + bow * (1 - (y / b) ** 2), y))
        x0 = xf + bow * (1 - ((b - rc) / b) ** 2)
        for t in np.linspace(0, 1, nc + 1)[:-1]:
            a = t * math.pi / 2
            P.append((x0 - rc + rc * math.cos(a), b - rc + rc * math.sin(a)))
        xk = np.array([x0 - rc] + [p + (q - p) * v for p, q in zip(XK0[1:-1], XK1[1:-1])] + [xr + rc], float)
        for t in side[:-1]:
            P.append((ip(t, SK, xk), b + .010 * math.sin(math.pi * t)))
        for t in np.linspace(0, 1, nc + 1)[:-1]:
            a = t * math.pi / 2
            P.append((xr + rc - rc * math.sin(a), b - rc + rc * math.cos(a)))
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
    for a, b in WIN:
        is_glass[a:b, v0:v1] = True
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
    v, f = subd(P, mk, 2, closed_u=True)
    g.add(v, f, sil, None, True)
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
    for a, b in WIN:                                          # rubber, then a thin bright trim round every light
        full = a == 0 or b == n - 1
        if full:
            cols = list(range(-b, b + 1)) if a == 0 else list(range(a, N - a + 1))
            loops = [[P[c % N, v0] for c in cols] + [P[cols[-1] % N, j] for j in range(v0 + 1, v1 + 1)] + [P[c % N, v1] for c in cols[-2::-1]] + [P[cols[0] % N, j] for j in range(v1 - 1, v0, -1)]]
        else:
            lp = [P[c, v0] for c in range(a, b + 1)] + [P[b, j] for j in range(v0 + 1, v1 + 1)] + [P[c, v1] for c in range(b - 1, a - 1, -1)] + [P[a, j] for j in range(v1 - 1, v0, -1)]
            loops = [lp, [p * (1, -1, 1) for p in lp]]
        for lp in loops:
            q = rim_curve(lp, True, 2)
            o = q - ctr
            o[:, 2] = 0
            o /= np.linalg.norm(o, axis=1, keepdims=True)
            g.tube(q - o * .001, .0085, bk, 6, closed=True); g.tube(q + o * .0065, .0040, ch, 6, closed=True)
    for sg in (1, -1):
        rail = [tuple(p * (1, sg, 1) + np.array((0, sg * .008, .030))) for p in half[c0 - 1:c0 + ns + 2, 1]]
        g.tube(rail, .0060, ch, 6)                            # waist moulding
        drip = [tuple(p * (1, sg, 1) + np.array((0, sg * .006, .004))) for p in half[2:n - nf + 1, -1]]
        g.tube(drip, .0070, sil, 6)
        lip = [tuple(p * (1, sg, 1) + np.array((0, sg * .0125, -.0010))) for p in half[c0 - 1:n - nf - nc + 2, -1]]
        g.tube(rim_curve(lip, False, 1), .0024, ch, 6)        # the gutter over the doors is finished with a bright bead, front pillar to rear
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


def badge(g, m, k=1.0, mt="car_chrome"):
    ch = M(mt)
    for a, b, dz in ((.046, .031, 0), (.017, .031, 0), (.041, .012, .013)):
        g.tube([(a * k * math.cos(t), b * k * math.sin(t) + dz * k, 0) for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)], .0038 * k, ch, 8, closed=True, M=m)


def seats_badge(where):
    """5 SEATS: a half-moon enamel plate, screwed to the bumper front or rear, or a transfer on both front wings."""
    g = Geo()
    if where == "wing":
        for sg in (1, -1):
            a, b = (.985 - .1175, .985 + .1175)[::sg * -1]
            g.grid([[(a + (b - a) * i / 8, sg * (side_y(a + (b - a) * i / 8, z) + .0024), z) for z in np.linspace(.650, .774, 9)] for i in range(9)], printed("taxi_seats")[0], uv=printed("taxi_seats", [[(i / 8, j / 8) for j in range(9)] for i in range(9)])[1])
        return g.mesh("taxi_seats_wing", 38)
    tail = where == "rear"
    yc, w, z0, h = (.44, .226, .404, .119) if tail else (.300, .218, .408, .115)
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


def body():
    g = Geo()
    red, bk, ch = M("taxi_red"), M("trim_black"), M("chrome")
    skin = tub(g); cabin(g); bumper(g, False); bumper(g, True)
    cc = M("car_chrome")
    flank = lambda x, z, sg: sg * skin.ray_cast(Vector((x, sg * 1.3, z)), Vector((0, -sg, 0)))[0].y      # where the pressed skin of that side really is
    down = lambda x, y, o=.0006: (x, y, skin.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0].z + o)      # on the skin itself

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
    for xh in (-.115, -.985):                                 # chrome pull handles in dished pockets
        for sg in (1, -1):
            y = side_y(xh, .845)
            g.box((xh, sg * (y - .001), .845), (.168, .010, .056), bk, bev=.004)
            g.tube([(xh - .070, sg * (y + .006), .850), (xh - .058, sg * (y + .022), .852), (xh + .058, sg * (y + .022), .852), (xh + .070, sg * (y + .006), .850)], .0120, ch, 10)
    for sg in (1, -1):                                        # bonnet and boot lid gaps on the shoulder, side repeaters
        g.tube([down(x, sg * (at(s_of_x(x))[0][1] - .118)) for x in np.linspace(.99, 1.93, 18)] + [down(x, sg * y) for x, y in ((2.02, .708), (2.085, .682), (2.140, .640), (2.172, .580), (2.192, .500), (2.202, .400), (2.210, .270), (2.214, .140), (2.215, 0))], .0028, bk, 5)      # the bonnet shuts right behind the grille's header
        g.tube([(x, sg * (at(s_of_x(x))[0][1] - .100), zt(x) + .0025) for x in np.linspace(-1.86, -2.10, 7)] + [(-2.26, sg * .62, zt(-2.26) + .002), (-2.300, sg * .56, zt(-2.30) - .010)], .0028, bk, 5)
        x = 1.02
        g.box((x + .74, sg * (side_y(1.76, .745) + .003), .745), (.062, .010, .030), M("repeater_amber"), bev=.004)
    # --- nose: grille between flush rectangular lamps that turn the corner into the indicators
    tr = M("throat")
    slab(g, -.374, .374, .680, .868, -.058, .01, tr, n=26, edge=.001, slope=-.05)      # deep behind the blades: the radiator, unlit
    for z0, z1 in ((.679, .685), (.865, .871)):
        slab(g, -.376, .376, z0, z1, .002, .062, tr, n=26, edge=.001, slope=-.05)
    for sg in (1, -1):
        slab(g, sg * .368, sg * .376, .680, .870, .002, .062, tr, n=2, edge=.001, slope=-.05); slab(g, sg * .180, sg * .184, .684, .866, -.004, .012, tr, n=2, edge=.001, slope=-.05)
    for i in range(9):                                        # nine slender mirror blades
        z = .7010 + i * .0184
        slab(g, -.370, .370, z, z + .0068, .0175, .012, cc, n=26, edge=.0012, slope=-.05)
    slab(g, -.392, .392, .869, .891, .026, .050, cc, n=28, edge=.006, slope=-.05); slab(g, -.392, .392, .664, .680, .026, .050, cc, n=28, edge=.005, slope=-.05)      # and a bold bright frame round them
    for sg in (1, -1):
        slab(g, sg * .372, sg * .392, .666, .889, .026, .050, cc, n=3, edge=.005, slope=-.05)
    nm_ = frame(Vector((XF + .024, 0, .776)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.lathe([(.0001, .0), (.066, .0), (.070, -.006)], tr, 40, nm_ @ S(1, .70, 1))
    badge(g, nm_ @ T(0, 0, .005), 1.48)
    for sg in (1, -1):
        slab(g, sg * .392, sg * .812, .662, .673, .030, .06, cc, n=22, edge=.003, slope=-.05); slab(g, sg * .392, sg * .812, .861, .872, .020, .06, cc, n=22, edge=.003, slope=-.05)      # bezel: four sides, open middle
        slab(g, sg * .390, sg * .402, .662, .872, .030, .06, cc, n=3, edge=.002, slope=-.05); slab(g, sg * .736, sg * .744, .662, .872, .030, .06, cc, n=3, edge=.002, slope=-.05)
        slab(g, sg * .398, sg * .738, .670, .864, -.046, .02, M("trim_black"), n=18, edge=.004, slope=-.05)      # back of the housing
        q0, q1 = at(s_of_y(.568) * sg)                        # one broad halogen reflector filling the whole opening
        Lm = frame(Vector((*(q0 - q1 * .038), .767)), Vector((-q1[1], q1[0], 0)), Vector((0, 0, 1)), Vector((*q1, 0)))
        bowl(g, Lm, .172, .092, .046, "head_bowl", 5.5)
        g.lathe([(.0001, .034), (.0060, .030), (.0070, .012), (.0055, .0), (.0001, -.002)], M("head_bulb"), 14, Lm @ T(sg * .030, 0, 0)); g.lathe([(.016, .002), (.013, .010), (.0085, .012)], M("chrome"), 16, Lm @ T(sg * .030, 0, 0))
        slab(g, sg * .400, sg * .738, .672, .862, .020, .003, M("lamp_glass"), n=34, edge=.002, slope=-.05)
        slab(g, sg * .742, sg * .8375, .668, .868, -.012, .02, bk, n=12, edge=.004, slope=-.05)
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
    CELL = [(.660, .816, .782, .880, "tail_amber", "tail_bowl_dim"), (.660, .816, .678, .776, "tail_lens", "tail_bowl"),
            (.306, .470, .782, .880, "tail_lens", "tail_bowl_dim"), (.476, .640, .782, .880, "tail_lens", "tail_bowl_dim"), (.306, .470, .678, .776, "clear_lens", "tail_bowl_off"), (.476, .640, .678, .776, "tail_lens", "tail_bowl")]
    for sg in (1, -1):
        slab(g, sg * .300, sg * .822, .672, .886, -.062, .03, bk, True, n=20, edge=.004)
        slab(g, sg * .643, sg * .657, .670, .888, .012, .055, M("taxi_red"), True, n=2, edge=.002)
        for a, b in ((.300, .306), (.470, .476), (.638, .643), (.657, .662), (.816, .822)):      # bulkheads
            slab(g, sg * a, sg * b, .674, .884, .008, .050, bk, True, n=2, edge=.001)
        for z in (.675, .779, .883):
            slab(g, sg * .300, sg * .822, z - .003, z + .003, .008, .050, bk, True, n=20, edge=.001)
        for a, b, z0, z1, lens, back in CELL:
            p, nn = at(s_of_y((a + b) / 2, True)); p, nn = np.array((p[0], p[1] * sg)), np.array((nn[0], nn[1] * sg))
            bowl(g, frame(Vector((*(p - nn * .046), (z0 + z1) / 2)), Vector((nn[1], -nn[0], 0)), Vector((0, 0, 1)), Vector((*nn, 0))), (b - a) / 2, (z1 - z0) / 2, .034, back)
            slab(g, sg * a, sg * b, z0, z1, .009, .003, M(lens), True, n=10, edge=.002)
            for q in range(1, int((b - a) / .0135)):          # moulded ribs
                p, nn = at(s_of_y(a + q * .0135, True)); p, nn = np.array((p[0], p[1] * sg)), np.array((nn[0], nn[1] * sg))
                g.tube([(*(p + nn * .0092), z) for z in (z0 + .004, z1 - .004)], .0015, M(lens), 4)
    slab(g, -.280, .280, .660, .896, .0075, .03, bk, True, n=16, edge=.003)
    back_ = lambda y, z, o: (*((at(s_of_y(abs(y), True))[0] + at(s_of_y(abs(y), True))[1] * o) * (1, 1 if y >= 0 else -1)), z)
    P_ = [back_(y, .660, .012) for y in np.linspace(-.272, .272, 13)] + [back_(.280, z, .012) for z in (.670, .778, .886)] + [back_(y, .896, .012) for y in np.linspace(.272, -.272, 13)] + [back_(-.280, z, .012) for z in (.886, .778, .670)]
    g.tube(P_, .0088, ch, 9, closed=True)                     # rolled chrome surround of the plate recess
    B = frame(Vector((XR, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    badge(g, B @ T(0, .940, .006), 1.20, "chrome_satin")
    for s, c, w, h, z, o in (("taxi_toyota", -.555, .24, .046, .934, .048), ("taxi_crown", .50, .34, .040, .930, .046), ("taxi_yxs", .60, .17, .046, .652, .036)):
        x = lambda q: .058 * (abs(q) / .72) ** 2.5
        n = 6
        g.grid([[(c - w / 2 + w * i / n, z + dz, .004 - x(c - w / 2 + w * i / n)) for dz in (-h / 2, h / 2)] for i in range(n + 1)], printed(s)[0], M=B, uv=printed(s, [[(i / n, 0), (i / n, 1)] for i in range(n + 1)])[1])
    g.cyl((XR + .02, .50, .235), (XR + .4, .50, .25), .024, M("steel_dark"), 12)
    for sg in (1, -1):                                        # mudflaps
        for ax in (AX_F, AX_R):
            g.box((ax - .345, sg * .765, .20), (.010, .150, .20), bk, bev=.003)
    # fender mirrors: round chrome bullet shells, each on a slender bent stalk that ends inside its shell, well ahead of the glass
    for sg in (1, -1):
        bx, by, k_ = 1.62, sg * .715, 1.10
        bz = zt(bx) - .004
        g.lathe([(.030, 0), (.027, .009), (.012, .017)], cc, 24, T(bx, by, bz))
        g.tube(rim_curve([(bx, by, bz), (bx + .014, by + sg * .018, bz + .036), (bx + .018, by + sg * .038, bz + .072), (bx + .012, by + sg * .046, bz + .100)]), .0110, cc, 14)
        m = T(bx - .010, by + sg * .047, bz + .148) @ Rz(sg * -8) @ Ry(90) @ S(k_) @ S(.92, 1.55, 1)
        dome = rim_curve([(.063, 0, 0), (.061, .022, 0), (.050, .052, 0), (.028, .072, 0), (.0001, .078, 0)])[:, :2]
        g.lathe([(.0565, -.0030), (.058, -.006), *dome], cc, 40, m)      # from the lip round the glass forward to the crown
        g.lathe([(.0001, -.0035), (.0565, -.0035)], M("mirror"), 40, m)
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
    return g.mesh("taxi_crown_body", 38)


RIM = lambda a: np.array((.42 + .07 * math.sin(a), -.36 + .18 * math.cos(a), .98 + .16 * math.sin(a)))      # the steering wheel, by angle from its left end over the top


def driver(g):
    """The man at the wheel, for every cab in the street: a photographed face of fifty-odd with cropped hair, a pressed long-sleeved shirt with its collar open (MakeHuman CC0,
    fitted to his own body), forearms up and both hands closed over the rim at ten and two. He sits square behind the wheel, eyes a hand below the roof lining."""
    from core import garments
    from modules.people import MIX, head
    who = 5
    mix = MIX[who]
    seat = T(.015, -.36, 1.185) @ Ry(-12) @ Rz(-3)
    X = np.array(seat)
    V, F, U, J = garments.fitted("male_casualsuit01", mix)
    body, G = heads.head(mix, whole=True)
    up, fo, wr = [], [], []
    unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    down = X[:3, :3].T @ np.array((0, 0, -1.0))
    for s, a, sg in (("l", math.radians(30), 1), ("r", math.radians(150), -1)):
        S_, E_, H_ = J[f"{s}-shoulder"], J[f"{s}-elbow"], J[f"{s}-hand"]
        L1, L2 = np.linalg.norm(E_ - S_), np.linalg.norm(H_ - E_)
        rim = X[:3, :3].T @ (RIM(a) - X[:3, 3])
        w = rim - unit(rim - S_) * .052 - down * .020         # the wrist stops short of the rim and a little above it
        d = w - S_; D = np.linalg.norm(d)
        if D > L1 + L2 - .012:
            w = S_ + d / D * (L1 + L2 - .012); d = w - S_; D = np.linalg.norm(d)
        c = (L1 ** 2 - L2 ** 2 + D ** 2) / (2 * D)
        side = down + np.array((-.10, sg * .42, 0)); side = unit(side - (side @ (d / D)) * d / D)      # elbows hang, a little out
        e = S_ + d / D * c + side * math.sqrt(max(L1 ** 2 - c ** 2, 0))
        up.append(unit(e - S_)); fo.append(unit(w - e)); wr.append(w)
    Q, _, _ = garments.arms(V, J, up, fo)
    v, f, u = garments.pick(Q, F, U, V[:, 2] > J["pelvis"][2] - .02)
    v[:, 0] = np.where(v[:, 2] < -.34, v[:, 0] * .92, v[:, 0])
    v, f, u = garments.smooth(v, f, u, 1)
    g.add(v, f, M("shirt_driver"), u, True, M=seat)
    for sg in (-1, 1):                                        # collar turned down over the neck, crisper and paler than the rest
        P = [(.014 + .064 * math.cos(a), sg * .061 * math.sin(a), -.022 - .020 * math.cos(a)) for a in np.linspace(.22, 3.05, 14)]
        g.grid([[(x * k, y * k, z + dz) for k, dz in ((.93, .022), (1.02, .020), (1.17, -.006), (1.30, -.032 - .020 * max(0, math.cos(a))))] for (x, y, z), a in zip(P, np.linspace(.22, 3.05, 14))], M("cab_collar"), M=seat, flip=sg > 0)
    B_, _, _ = garments.arms(body, J, up, fo)                 # his own hands, bent round the rim: the palm turned down on it, four fingers over and under, the thumb along the inside
    for s, sg, f_, w in (("l", 1, fo[0], wr[0]), ("r", -1, fo[1], wr[1])):
        E_, H_ = J[f"{s}-elbow"], J[f"{s}-hand"]
        L2 = np.linalg.norm(H_ - E_)
        t = (body - E_) @ unit(H_ - E_) / L2
        near = np.linalg.norm(body - E_ - np.clip(t, 0, 1.8)[:, None] * (H_ - E_), axis=1) < .10
        fs = [q for q in G["body"] if all(near[c[0]] and t[c[0]] > .90 and body[c[0], 1] * sg > .1 for c in q)]
        ids = sorted({c[0] for q in fs for c in q}); at_ = {i: n for n, i in enumerate(ids)}
        q = B_[ids] - w
        z = q @ f_
        flat = q - z[:, None] * f_
        n0 = np.linalg.svd(flat[z > .10] - flat[z > .10].mean(0), full_matrices=False)[2]
        n0 = min((n0[k] for k in range(3)), key=lambda a: abs(a @ f_) * 9 + np.std(flat[z > .10] @ a))
        n1 = unit(down - (down @ f_) * f_); inner = unit(np.array((0, -sg, 0)) + np.array((0, 0, .4)))
        best = None
        for sign in (1, -1):                                  # roll the wrist so that the palm lies down and the thumb points at the other hand
            a0, b0 = unit(n0 * sign - (n0 * sign @ f_) * f_), None
            ang = math.atan2(np.cross(a0, n1) @ f_, a0 @ n1)
            R = np.array(Matrix.Rotation(ang, 3, Vector(f_)))
            p = q @ R.T
            k = (z > .02) & (z < .10)
            far = p[k][np.argmax(np.linalg.norm((p - (p @ f_)[:, None] * f_)[k], axis=1))]
            if best is None or far @ inner > best[0]:
                best = far @ inner, p
        q = best[1]
        z, h = q @ f_, q @ n1
        lat = q - z[:, None] * f_ - h[:, None] * n1
        k0, r0 = .076, .024                                   # knuckles, and the radius the fingers close on
        b = np.clip((z - k0) / r0, 0, 3.3)
        over = np.maximum(z - k0, 0) - b * r0
        zz = np.where(z > k0, k0 + (r0 - h) * np.sin(b) + over * np.cos(b), z)
        hh = np.where(z > k0, r0 - (r0 - h) * np.cos(b) + over * np.sin(b), h)
        q = lat + zz[:, None] * f_ + hh[:, None] * n1 + w
        g.add(q, [tuple(at_[c[0]] for c in p_) for p_ in fs], M("skin"), None, True, M=seat)
    keep = g.M.copy()
    g.M = keep @ T(.015, -.36, 1.185) @ Ry(-2) @ Rz(-3)
    head(g, 0.0, "crop", who, 3, 4, 0, neat=True)
    g.M = keep


def interior(g):
    """What the dome lamp shows through wet glass: tan vinyl under white slip covers, dash, meter, the driver."""
    sd, bk, vy, cv, ln = M("seat_dark"), M("trim_black"), M("cab_vinyl"), M("cab_cover"), M("cab_lining")
    g.box((-1.02, 0, .62), (.55, 1.30, .26), vy, bev=.06); g.box((-1.30, 0, .94), (.15, 1.30, .54), vy, T(-1.30, 0, .7) @ Ry(-10) @ T(1.30, 0, -.7), bev=.05); g.box((-1.255, 0, 1.12), (.12, 1.24, .26), cv, T(-1.30, 0, .7) @ Ry(-10) @ T(1.30, 0, -.7), bev=.05)
    g.box((.66, 0, .86), (.34, 1.42, .20), sd, bev=.05); g.box((-1.60, 0, .93), (.34, 1.40, .05), vy, bev=.02)
    for sg in (1, -1):
        g.box((-.45, sg * .730, .76), (2.3, .04, .44), vy, bev=.02)
    for y in (.36, -.36):
        a = T(-.24, 0, .9) @ Ry(-9) @ T(.24, 0, -.9)
        g.box((.06, y, .62), (.50, .52, .22), vy, bev=.06); g.box((-.24, y, .895), (.13, .50, .53), vy, a, bev=.05); g.box((-.245, y, 1.055), (.150, .47, .22), cv, a, bev=.04); g.box((-.30, y, 1.212), (.070, .22, .085), cv, bev=.03)
        for q in (-.07, .07):
            g.cyl((-.29, y + q, 1.13), (-.30, y + q, 1.19), .006, M("chrome"), 6)
    g.tube([(.42 + .07 * math.sin(a), -.36 + .18 * math.cos(a), .98 + .16 * math.sin(a)) for a in np.linspace(0, 6.283, 36, endpoint=False)], .011, bk, 8, closed=True)
    g.box((.43, -.36, .97), (.05, .30, .035), bk, T(.43, 0, .97) @ Ry(-24) @ T(-.43, 0, -.97), bev=.008)
    g.box((.205, 0, 1.375), (.05, .24, .06), bk, bev=.01)      # interior mirror
    g.box((.50, .02, .985), (.10, .17, .055), bk, bev=.008); g.quad((.449, .09, .965), (.449, -.05, .965), (.449, -.05, 1.002), (.449, .09, 1.002), M("cab_meter"))      # fare meter
    g.quad((-1.30, -.52, 1.512), (-1.30, .52, 1.512), (.10, .46, 1.512), (.10, -.46, 1.512), ln)      # headlining
    g.box((-.02, -.10, 1.500), (.075, .15, .012), M("cab_dome"), bev=.003)      # the dome lamp between the front seats, left on low
    g.quad((.487, -.47, .895), (.487, -.25, .895), (.487, -.25, .952), (.487, -.47, .952), M("cab_dash")); g.quad((.487, -.25, .895), (.487, -.47, .895), (.487, -.47, .952), (.487, -.25, .952), M("trim_black"))      # instrument lights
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
    g.tube([(-1.75, .62, 1.04), (-1.98, .64, 1.72)], .0022, M("chrome"), 5)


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
