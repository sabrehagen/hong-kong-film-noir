"""Road, kerbs, EcoPaver pavements (Geometry Nodes instancing), drain, paint."""
import math, random
import bpy
import numpy as np
from core import world as W
from core.geo import Geo, T, Rz, Rx
from core.mats import M
from core.nt import NT

GRATE = (-1.56, 4.20, -1.04, 4.53)         # x0,y0,x1,y1


road_z = lambda x, y: float(W.road_z(x, y))
path_z = lambda x, y: float(W.path_z(x, y))


def paver_mesh(name, L, B, mat, seed, chips=1, blister=None):
    r = random.Random(seed)
    g = Geo()
    hx, hy, ch = L / 2, B / 2, .0045
    out = []
    for cx, cy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        c = r.uniform(.002, .006) + (r.uniform(.006, .017) if r.random() < .13 * chips else 0)
        c2 = c * r.uniform(.6, 1.6)
        a, b = (cx * (hx - c), cy * hy), (cx * hx, cy * (hy - c2))
        pts = [a, ((a[0] + b[0]) / 2 + cx * c * .1, (a[1] + b[1]) / 2 + cy * c2 * .1), b]
        out += pts[::-1] if cx * cy > 0 else pts
    dense = []
    for i, p in enumerate(out):                        # wobbling worn arris
        q = out[(i + 1) % len(out)]
        n = max(1, int(math.dist(p, q) / .022))
        for k in range(n):
            t = k / n
            j = r.uniform(-.0009, .0009) if k else 0
            dense.append((p[0] + (q[0] - p[0]) * t + j, p[1] + (q[1] - p[1]) * t + j))
    if sum(dense[i][0] * dense[(i + 1) % len(dense)][1] - dense[(i + 1) % len(dense)][0] * dense[i][1] for i in range(len(dense))) < 0:
        dense.reverse()
    n = len(dense)
    ins = [(p[0] * (1 - ch / hx), p[1] * (1 - ch / hy)) for p in dense]
    vs = [(*p, -.035) for p in dense] + [(*p, -ch) for p in dense] + [(*p, 0) for p in ins]
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    fs += [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
    fs.append(tuple(range(2 * n, 3 * n)))
    g.add(vs, fs, mat)
    if blister:
        nx, ny = blister
        for i in range(nx):
            for j in range(ny):
                x, y = (i + .5) / nx * L - hx, (j + .5) / ny * B - hy
                k = 1 if r.random() > .05 else .35
                g.lathe([(.0182, -.0004), (.0174, .0014 * k), (.0160, .0032 * k), (.0135, .0049 * k), (.0100, .0060 * k), (.0055, .0066 * k), (.0001, .0068 * k)], mat, 22, T(x, y, 0))
    return g.mesh(name, 35)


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


def build(coll):
    r = random.Random(5)
    # road sheet: finer near the hero area
    xs = np.unique(np.concatenate([np.arange(W.X0, -8, .8), np.arange(-8, 16, .16), np.arange(16, W.X1 + 1, .8)]))
    ys = np.linspace(W.KERB_N, W.KERB_F, 100)
    xs = np.unique(np.r_[xs[np.abs(xs - GRATE[0]) > .05], GRATE[0], GRATE[2]]); xs = np.unique(np.round(xs, 4))
    ys = np.unique(np.round(np.r_[ys[np.abs(ys - GRATE[3]) > .05], GRATE[3]], 4))
    X_, Y_ = np.meshgrid(xs, ys, indexing="ij")
    P = np.stack([X_, Y_, W.road_z(X_, Y_)], -1)
    hole = [[not (GRATE[0] - 1e-3 < xs[i] and xs[i + 1] < GRATE[2] + 1e-3 and ys[j + 1] < GRATE[3] + 1e-3) for j in range(len(ys) - 1)] for i in range(len(xs) - 1)]
    g = Geo()
    g.grid(P, M("asphalt"), mask=hole)
    g.quad((W.ALLEY[0] - .2, W.WALL_F - .02, -.004), (W.ALLEY[1] + .2, W.WALL_F - .02, -.004), (W.ALLEY[1] + .2, 60, -.004), (W.ALLEY[0] - .2, 60, -.004), M("asphalt"))
    o = g.obj("ROAD_asphalt", coll)
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    low = np.where(co[:, 1] < W.KERB_F + .01, W.sag(co[:, 0], co[:, 1]) + .010 * np.exp(-((np.minimum(co[:, 1] - W.KERB_N, W.KERB_F - co[:, 1])) / .34) ** 2), 0)      # metres below the crown: water stands where the road is really low
    o.data.attributes.new("low", "FLOAT", "POINT").data.foreach_set("value", low.astype(np.float32))
    # beds
    g = Geo()
    b = M("paver_bed")
    g.quad((W.X0, -14, -.016), (W.X1, -14, -.016), (W.X1, 4.17, -.016), (W.X0, 4.17, -.016), b)
    g.quad((W.X0, 10.76, -.016), (W.X1, 10.76, -.016), (W.X1, 14.2, -.016), (W.X0, 14.2, -.016), b)
    g.obj("PAVE_bed", coll)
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
                sk = r.random() < .06
                pts.append((x + r.gauss(0, .0008), y + r.gauss(0, .0008), path_z(x, y) + calm * (max(-.003, min(.003, r.gauss(0, .0015))) - (r.uniform(.002, .006) if sk else 0))))
                rot.append((calm * r.choice((-1, 1)) * r.triangular(.004, .034, .012) * (1.5 if sk else 1), calm * r.choice((-1, 1)) * r.triangular(.003, .026, .009) * (1.5 if sk else 1), r.gauss(0, .006) + (math.pi if r.random() < .5 else 0) + (math.pi / 2 if across else 0)))
                tone.append(min(1, max(0, r.gauss(.5, .26))))
                var.append(10 + r.randrange(4) if half else r.randrange(10))
    field(-15, 1.2, -5.65, 3.95, near_limit)
    field(1.2, 62, .55, 4.15, near_limit, across=True)     # kerbside run laid across the footway
    field(-18, 62, 10.8, 13.9)
    scatter("PAVE_ecopavers", coll, tree, pv, pts, rot, tone, var)
    # tactile strip along the near kerb
    tv = lib("LIB_tactile", [paver_mesh(f"tactile_{i}", .2965, .1965, M("tactile"), 40 + i, 1.2, (6, 4)) for i in range(4)])
    pts, rot, tone, var = [], [], [], []
    for i in range(-22, 5):
        x = i * .3 + .02
        calm = min(1, max(.25, abs(x - W.STANCE[0]) / .5 - .4))
        pts.append((x, 4.05, .001 + path_z(x, 4.05) + calm * r.gauss(0, .0016)))
        rot.append((calm * r.gauss(0, .013), calm * r.gauss(0, .011), r.gauss(0, .003)))
        tone.append(r.random()); var.append(r.randrange(4))
    scatter("PAVE_tactile", coll, tree, tv, pts, rot, tone, var)
    # kerb stones
    g = Geo()
    x = W.X0
    while x < W.X1:
        L = .9
        near = [(x, x + L)]
        if x < GRATE[2] and x + L > GRATE[0]:
            near = [(x, GRATE[0]), (GRATE[2], x + L)]
            g.box(((GRATE[0] + GRATE[2]) / 2, 4.174, -.075), (GRATE[2] - GRATE[0], .046, .14), M("kerb"), bev=.006)
        for a, c in near:
            if c - a < .05:
                continue
            m = M("kerb_hazard") if -1.05 < (a + c) / 2 < 1.1 else M("kerb")
            wear = r.uniform(-.004, .004) + path_z((a + c) / 2, 4.2)
            yaw = T((a + c) / 2, 4.226, 0) @ Rz(r.gauss(0, .22)) @ Rx(r.gauss(0, .5)) @ T(-(a + c) / 2, -4.226, 0)
            q = ((a + c) / 2, 4.226, -.092 + wear), (c - a - .008, .146, .19)
            if -3 < (a + c) / 2 < 2:                          # hero kerb: genuinely broken arrises
                g.worn_block(*q, m, seed=int(x * 10) % 97, r0=.012, r1=.075, step=.009)
            else:
                g.box(*q, m, yaw, bev=.013)
        g.box((x + L / 2, 10.70, -.092 + r.uniform(-.004, .004) + path_z(x + L / 2, 10.75)), (L - .008, .2, .19), M("kerb"), bev=.013)
        x += L
    g.obj("KERB_stones", coll, crease=30)
    # DSD drain: real slotted casting over a pit
    g = Geo()
    ci = M("cast_iron")
    x0, y0, x1, y1 = GRATE
    zt = -.098
    g.box(((x0 + x1) / 2, y0 + .014, zt - .02), (x1 - x0, .028, .04), ci, bev=.004)
    g.box(((x0 + x1) / 2, y1 - .014, zt - .02), (x1 - x0, .028, .04), ci, bev=.004)
    g.box((x0 + .014, (y0 + y1) / 2, zt - .02), (.028, y1 - y0, .04), ci, bev=.004)
    g.box((x1 - .014, (y0 + y1) / 2, zt - .02), (.028, y1 - y0, .04), ci, bev=.004)
    n = 9
    for i in range(n):
        xx = x0 + .028 + (i + .5) * (x1 - x0 - .056) / n
        g.box((xx + .001, y0 + .205, zt - .022), (.024, .19, .034), ci, T(xx, y0 + .2, 0) @ Rz(-4) @ T(-xx, -y0 - .2, 0), bev=.005)
    g.box(((x0 + x1) / 2, y0 + .076, zt - .018), (x1 - x0 - .05, .076, .036), ci, bev=.005)
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, -.42), (x1 - x0, y1 - y0, .02), M("pit"))
    for c, s in ((((x0 + x1) / 2, y1 + .01, -.29), (x1 - x0 + .04, .02, .30)), (((x0 + x1) / 2, y0 - .01, -.29), (x1 - x0 + .04, .02, .30)), ((x0 - .01, (y0 + y1) / 2, -.29), (.02, y1 - y0, .30)), ((x1 + .01, (y0 + y1) / 2, -.29), (.02, y1 - y0, .30))):
        g.box(c, s, M("pit"))
    g.quad((x0 + .06, y0 + .042, zt + .0014), (x1 - .06, y0 + .042, zt + .0014), (x1 - .06, y0 + .11, zt + .0014), (x0 + .06, y0 + .11, zt + .0014), M("sg_dsd"))
    for a in range(12):                                   # relief dimples
        g.lathe([(.006, 0), (.004, .002), (.0001, .0025)], ci, 8, T(x0 + .035 + a * .041, y1 - .014, zt))
    g.obj("DRAIN_dsd", coll, crease=30)
    # road paint and covers
    g = Geo()
    lw, ly = M("lane_white"), M("lane_yellow")

    def strip(xa, xb, y, w, m):
        n = max(1, int((xb - xa) / .16))
        for i in range(n):
            a, b = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
            z = lambda x, yy: road_z(x, yy) + .0045
            g.quad((a, y - w / 2, z(a, y - w / 2)), (b, y - w / 2, z(b, y - w / 2)), (b, y + w / 2, z(b, y + w / 2)), (a, y + w / 2, z(a, y + w / 2)), m)
    x = -30
    while x < 88:
        if not 2.2 < x < 15:                              # worn away where the cabs cut across
            strip(x, x + 1.5, W.LANE_Y + .42, .10, lw)
        x += 2.6
    strip(1.2, 80, 4.56, .09, ly); strip(-30, -2.4, 4.56, .09, ly)
    strip(-30, 80, 10.36, .09, ly)
    g.obj("ROAD_paint", coll)
    g = Geo()
    for cx, cy, rr in ((-3.4, 5.5, .33), (1.4, 5.75, .30), (6.4, 7.9, .33), (12, 5.6, .33)):
        z = road_z(cx, cy) + .003
        g.lathe([(rr, -.02), (rr, .004), (rr - .02, .006), (rr - .024, -.001), (rr - .034, -.001), (rr - .038, .005), (.0001, .005)], ci, 40, T(cx, cy, z))
        for i in range(-6, 7):
            for j in range(-6, 7):
                px, py = i * .045, j * .045
                if px * px + py * py < (rr - .06) ** 2:
                    g.box((cx + px, cy + py, z + .006), (.028, .012, .005), ci, T(cx + px, cy + py, 0) @ Rz(45 if (i + j) % 2 else -45) @ T(-cx - px, -cy - py, 0))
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

    def railing(g, x0, x1, n, yr):
        """Tubular Hong Kong kerb railing: posts and rails banded yellow and black, chipped where hawkers chain their carts."""
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            for q in range(6):
                g.cyl((x, yr, .19 * q), (x, yr, .19 * (q + 1)), .030, (ye, bk)[(q + i) % 2], 14)
            g.lathe([(.034, 1.13), (.030, 1.155), (.0001, 1.165)], (ye, bk)[i % 2], 14, T(x, yr, 0))
            g.lathe([(.075, 0), (.072, .010), (.034, .016)], bk, 18, T(x, yr, 0))
            if i < n - 1:
                xa = x + (x1 - x0) / (n - 1)
                for zz, rad, k in ((1.08, .026, 6), (.60, .019, 4), (.17, .019, 4)):
                    for q in range(k):
                        g.cyl((x + (xa - x) * q / k, yr, zz), (x + (xa - x) * (q + 1) / k, yr, zz), rad, (ye, bk)[(q + i) % 2], 12)
    g = Geo()
    railing(g, *W.RAIL_X, 5, W.RAIL_Y)
    g.obj("GUARDRAIL", coll, crease=30)
    from mathutils import Matrix
    from modules.home import flown
    g = Geo()
    railing(g, -5.9, 1.6, 7, 4.06)
    flown(g, "HALL_guardrail", coll, -1.6, crease=30, base=Matrix())
