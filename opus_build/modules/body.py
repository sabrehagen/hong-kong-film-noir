"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from core import world as W
from core.geo import Geo, T, Rz, Rx, S, fcurves
from core.mats import M


def nz(a, z, s):
    return (math.sin(a * 3 + z * 17 + s) * .5 + math.sin(a * 5 - z * 31 + 2.1 * s) * .3 + math.sin(a * 2 + z * 47 + s * 3.3) * .35)


def boot(side):
    g = Geo()
    B, Rb, Ms, Lc = M("boot"), M("boot_rubber"), M("boot_mesh"), M("lace")
    L = .305
    def half(t, inner):                                     # sole outline half width, heel t=0 -> toe t=1
        heel = .036 * math.sqrt(max(0, 1 - ((t - .13) / .13) ** 2)) if t < .13 else .036
        ball = .036 + .0175 * math.sin(min(1, max(0, (t - .22) / .52)) * math.pi / 2) if t > .13 else heel
        if t > .74:
            ball = .0535 * math.sqrt(max(0, 1 - ((t - .74) / .262) ** 2))
        waist = -.006 * math.exp(-((t - .40) / .14) ** 2) if inner else -.002 * math.exp(-((t - .42) / .12) ** 2)
        return max(.0015, ball + waist)
    ts = np.r_[np.linspace(0, .13, 9), np.linspace(.17, .74, 16), np.linspace(.78, 1, 13)]
    rim = [(half(t, side < 0), t * L) for t in ts] + [(-half(t, side > 0), t * L) for t in ts[::-1][1:-1]]
    n = len(rim)
    cx = sum(p[0] for p in rim) / n
    def ring(k, z, dy=0):
        return [(p[0] * k, L * .5 + (p[1] - L * .5) * (1 + (k - 1) * .55) + dy, z(p) if callable(z) else z) for p in rim]
    toe = lambda p: .012 * max(0, (p[1] / L - .72) / .28) ** 2
    P = [ring(.99, lambda p: toe(p)), ring(1.10, lambda p: .006 + toe(p)), ring(1.12, lambda p: .022 + toe(p)), ring(1.06, lambda p: .032 + toe(p)), ring(1.0, lambda p: .036 + toe(p))]
    g.grid(np.array(P).transpose(1, 0, 2), Rb, closed_u=True)
    r = random.Random(3)
    for i in range(n):                                       # lug blocks around the welt
        if i % 2:
            continue
        x, y = rim[i]
        q = rim[(i + 1) % n]
        a = math.degrees(math.atan2(q[1] - y, q[0] - x))
        g.box((0, 0, 0), (.0135, .010, .021), Rb, T(x * 1.13, L * .5 + (y - L * .5) * 1.075, .013 + toe((x, y))) @ Rz(a), bev=.0025)
    # upper: stacked rings from welt to ankle collar
    levels = 15
    U = []
    m = len(rim)
    for j in range(levels):
        s = j / (levels - 1)
        row = []
        for i, (x, y) in enumerate(rim):
            t = y / L
            top = .058 + .060 * (1 / (1 + math.exp((t - .55) * 13))) + .012 * math.exp(-((t - .9) / .1) ** 2)   # instep height profile
            z = .034 + toe((x, y)) + (top - .030) * math.sin(s * math.pi / 2) ** 1.1
            k = math.cos(s * math.pi / 2) ** (.42 if t > .5 else .55)
            collar = .028 + .006 * (t < .3)
            k = max(k, collar / max(.03, abs(x)) if t < .52 else 0) if abs(x) > .02 else max(k, .2)
            yy = L * .5 + (y - L * .5) * (.985 - .02 * s)
            if t < .55:
                yy = yy + (L * .27 - yy) * s ** 2.6 * .30
                z += .030 * s ** 2
            row.append((x * k * .99, yy, z))
        U.append(row)
    U = np.array(U).transpose(1, 0, 2)
    g.grid(U, B, closed_u=True)
    # toe rand and side overlays, slightly proud of the upper
    def overlay(i0, i1, j0, j1, m, off):
        idx = [i % n for i in range(i0, i1)]
        Q = U[idx, j0:j1].copy()
        c = np.array((0, L * .45, .02))
        d = Q - c
        d /= np.linalg.norm(d, axis=2, keepdims=True)
        Q = Q + d * off
        g.grid(Q, m)
        edge = [tuple(p) for p in Q[:, -1]]
        g.tube(edge, .0010, m, 5)
    ti = int(np.argmax([p[1] for p in rim]))
    overlay(ti - 11, ti + 12, 0, 6, Rb, .0028)
    overlay(ti - 17, ti - 11, 0, 9, B, .0026)
    overlay(ti + 12, ti + 18, 0, 9, B, .0026)
    overlay(-9, 9, 0, 9, B, .003)
    # tongue, eyestays, laces
    def inst(t):                                             # instep centre line
        y = .20 - .125 * t
        return y, .079 + .050 * t + .010 * math.sin(t * math.pi)
    tp = []
    for i in range(12):
        t = i / 11
        y, z = inst(t)
        tp.append([((-1 + 2 * q / 6) * (.019 + .003 * t), y, z + .004 - .010 * ((-1 + 2 * q / 6) ** 2)) for q in range(7)])
    g.grid(tp, Ms)
    for sg in (-1, 1):
        es = []
        for i in range(12):
            y, z = inst(i / 11)
            es.append([(sg * (.019 + .0165 * q / 3), y - .002 * q, z + .0015 - .0165 * (q / 3) ** 1.6) for q in range(4)])
        g.grid(es, B)
        g.tube([(p[0][0], p[0][1], p[0][2] + .001) for p in es], .0018, B, 6)
    for i in range(6):
        t = .06 + i * .16
        y, z = inst(t)
        y2, z2 = inst(min(1, t + .13))
        for sg in (-1, 1):
            g.tube([(sg * .027, y, z - .001), (sg * .013, y * .55 + y2 * .45, z * .5 + z2 * .5 + .0085), (-sg * .013, y * .35 + y2 * .65, (z + z2) / 2 + .0095), (-sg * .027, y2, z2 - .001)], .0021, Lc, 6)
            g.lathe([(.0036, 0), (.0036, .0018), (.002, .0018)], Rb, 8, T(sg * .028, y, z - .001))
        g.tube([(-.027, y, z), (-.01, y - .001, z + .0078), (.01, y - .001, z + .0078), (.027, y, z)], .0021, Lc, 6)
    y, z = inst(.96)
    for sg in (-1, 1):                                       # bow and tails
        g.tube([(0, y, z + .011), (sg * .018, y + .010, z + .017), (sg * .034, y + .004, z + .008), (sg * .022, y - .006, z + .010), (0, y, z + .011)], .0021, Lc, 6)
        g.tube([(0, y, z + .011), (sg * .012, y + .020, z + .010), (sg * .020, y + .040, z - .004)], .0021, Lc, 6)
    g.tube([(.020 * math.cos(a), .070 + .026 * math.sin(a), .150) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .007, Ms, 8, closed=True)
    return g


KNEE = .52                                                # rest-pose knee height above the sole


def leg_cloth(side, seed):
    """One continuous baggy trouser leg in rest pose: drape, seams, stacked cuff."""
    n, m = 84, 150
    z0, z1 = .072, .99
    P = []
    for i in range(n):
        a = 2 * math.pi * i / n
        row = []
        for j in range(m):
            t = j / (m - 1)
            z = z0 + (z1 - z0) * t
            r = .0590 + .007 * math.exp(-((z - z0) / .07) ** 2) + .017 * min(1, (z - z0) / .22) + .024 * max(0, (z - .30) / .7)
            # drape: ridged noise sheared round the leg gives irregular diagonal drag lines
            c_, s_ = math.cos(a), math.sin(a)
            tw = .55 * math.sin(a + seed)
            n1 = noise.noise(Vector((c_ * 1.15 + seed, s_ * 1.15, z * 4.6 + tw)))
            n2 = noise.noise(Vector((c_ * 2.3 - seed, s_ * 2.3 + 4, z * 9 + 1.6 * tw)))
            n3 = noise.noise(Vector((c_ * 4.6, s_ * 4.6 + seed, z * 34 + 2.2 * tw)))
            f = .0165 * (.42 - abs(n1) * 1.9) + .0042 * (.40 - abs(n2) * 1.8) + .0012 * n3
            q = math.exp(-((z - z0) / .080) ** 2)              # fabric stacks above the boot
            f += q * (.0062 * math.sin((z - z0) * 120 + 1.7 * math.sin(a + 1) + .8 * math.sin(2 * a + seed)) + .003)
            kq = math.exp(-((z - KNEE) / .09) ** 2)            # knee break
            f += kq * .004 * math.sin(z * 92 + 2.2 * math.cos(a - .5) + seed)
            yc = .050 + .018 * t + .016 * math.exp(-((z - z0) / .06) ** 2)
            row.append((math.cos(a) * (r + f), yc + math.sin(a) * (r + f) * 1.10, z + .007 * math.sin(a * 2 + seed) * (1 - t) ** 4))
        P.append(row)
    P = np.array(P)
    uv = [[(i / n * .44, z0 + (z1 - z0) * j / (m - 1)) for j in range(m)] for i in range(n + 1)]
    return P, uv


def cloth_geo(g, P, uv):
    n = len(P)
    tw = M("twill")
    g.grid(np.concatenate([P, P[:1]]), tw, uv=uv)
    for a0, off in ((0, 0), (n // 2, 0)):                    # double-needle outseam / inseam
        for d in (-1, 1):
            c = np.array(P[(a0 + d) % n])
            ctr = P.mean(0)
            dv = c - ctr
            dv /= np.linalg.norm(dv, axis=1, keepdims=True)
            g.tube(c + dv * .0008, .0008, M("stitch"), 4)


def pocket(g, P, side, j0, j1, seed):
    """Bellows side pocket + flap, conformed to the cloth surface."""
    n = len(P)
    c = 15 if side > 0 else n // 2 - 15                     # carried forward on the thigh so it reads in the look-down
    tw = M("twill")
    ctr = P.mean(0)
    def patch(i0, i1, ja, jb, off, thick, wob=0):
        idx = [(c + i) % n for i in range(i0, i1 + 1)]
        Q = P[idx][:, ja:jb + 1].copy()
        d = Q - ctr[ja:jb + 1][None]
        d /= np.linalg.norm(d, axis=2, keepdims=True)
        a, b = Q.shape[:2]
        for i in range(a):
            for j in range(b):
                e = min(i, a - 1 - i, j, b - 1 - j)
                Q[i, j] += d[i, j] * (off + thick * min(1, e / 2) + wob * math.sin(i * 1.1 + j * .7 + seed))
        uv = [[(i * .006, j * .006) for j in range(b)] for i in range(a)]
        g.grid(Q, tw, uv=uv)
        rim = [tuple(Q[i, 0]) for i in range(a)] + [tuple(Q[-1, j]) for j in range(b)] + [tuple(Q[i, -1]) for i in range(a - 1, -1, -1)] + [tuple(Q[0, j]) for j in range(b - 1, -1, -1)]
        g.tube(rim, .0021, tw, 5)
        k = 1
        s = [Q[i, k] + d[i, k] * .0012 for i in range(1, a - 1)] + [Q[-2, j] + d[-2, j] * .0012 for j in range(1, b - 1)] + [Q[i, -2] + d[i, -2] * .0012 for i in range(a - 2, 0, -1)] + [Q[1, j] + d[1, j] * .0012 for j in range(b - 2, 0, -1)]
        g.tube(s, .0008, M("stitch"), 4)
    patch(-13, 13, j0, j1, .002, .014, .0012)
    fl = j1 - int((j1 - j0) * .34)
    patch(-14, 14, fl, j1 + 3, .016, .0045, .001)


STEP = .70


def skin_nodes(shin, thigh):
    """Two-bone linear blend skinning in Geometry Nodes (weight attribute `w`)."""
    from core.nt import NT
    ng = bpy.data.node_groups.new("GN_LegSkin", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput"), k.n("NodeGroupOutput")
    p = k.n("GeometryNodeInputPosition").outputs[0]
    w = k.n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); w.inputs["Name"].default_value = "w"
    wv = next(o for o in w.outputs if o.enabled and o.name == "Attribute")
    out = []
    for ob, off in ((shin, 0.0), (thigh, -KNEE)):
        oi = k.n("GeometryNodeObjectInfo", {"Object": ob}, transform_space="RELATIVE")
        q = k.n("ShaderNodeVectorMath", {0: p, 1: (0, 0, off)}, operation="ADD").outputs[0]
        tp = k.n("FunctionNodeTransformPoint")
        k.set(tp.inputs[0], q); k.set(tp.inputs[1], oi.outputs["Transform"])
        out.append(tp.outputs[0])
    mx = k.n("ShaderNodeMix", data_type="VECTOR")
    k.set(mx.inputs[0], wv); k.set(mx.inputs[4], out[0]); k.set(mx.inputs[5], out[1])
    sp = k.n("GeometryNodeSetPosition")
    k.set(sp.inputs["Geometry"], gi.outputs[0]); k.set(sp.inputs["Position"], mx.outputs[1])
    k.set(go.inputs[0], sp.outputs[0])
    return ng


def build(coll):
    for side, nm in ((-1, "L"), (1, "R")):
        boot(side).obj(f"BODY_boot_{nm}", coll, crease=42)
        bones = []
        for b in ("shin", "thigh"):
            e = bpy.data.objects.new(f"BODY_{b}_{nm}", None)
            e.empty_display_size = .1
            coll.objects.link(e); bones.append(e)
        g = Geo()
        P, uv = leg_cloth(side, 1.3 if side > 0 else 4.4)
        cloth_geo(g, P, uv)
        pocket(g, P, side, 47, 82, side * 2)
        o = g.obj(f"BODY_trouser_{nm}", coll, crease=60)
        z = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", z)
        t = np.clip((z[2::3] - (KNEE - .10)) / .20, 0, 1)
        o.data.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", t * t * (3 - 2 * t))
        o.modifiers.new("Skin", "NODES").node_group = skin_nodes(*bones)
    animate(coll)


def cam_path():
    """Dense interpolation of the camera keys for gait synthesis."""
    K = W.CAM
    fr = np.arange(1, W.FRAMES + 1)
    fs = [k[0] for k in K]
    x, y, z = (np.interp(fr, fs, [k[i] for k in K]) for i in (1, 2, 3))
    h = np.unwrap(np.radians([k[4] for k in K]))
    hd = np.interp(fr, fs, h)
    k = np.ones(25) / 25
    sm = lambda a: np.convolve(np.pad(a, 12, "edge"), k, "valid")
    return sm(x), sm(y), z, sm(hd)


def ground_z(x, y):
    u, v = x * W.U[0] + y * W.U[1], x * W.V[0] + y * W.V[1]
    if v < .28:
        return W.HALL_Z
    if abs(u) < 1.0 and v < 1.0:
        return W.HALL_Z * (1 - math.floor((v - .28) / .30 + 1) / 3) if v < .88 else 0
    return 0.0


def animate(coll):
    X, Y, Z, H = cam_path()
    n = W.FRAMES
    # planted footfalls: alternate feet each STEP metres, body sits behind the eye
    back = .26
    bx, by = X - np.cos(H) * back, Y - np.sin(H) * back
    s = np.r_[0, np.cumsum(np.hypot(np.diff(bx), np.diff(by)))]
    turn = np.r_[0, np.cumsum(np.abs(np.diff(H)))] * .16
    s = s + turn
    obs = {o.name: o for o in coll.objects}
    for side, nm in ((-1, "L"), (1, "R")):
        ph = 0 if side < 0 else .5
        keys = {k: [] for k in ("boot", "shin", "thigh")}
        for i in range(0, n, 3):
            c = s[i] / (2 * STEP) + ph
            k = math.floor(c)
            t = c - k
            sw = max(0, (t - .55) / .45)                     # swing fraction
            a = np.searchsorted(s, (k + .28 - ph) * 2 * STEP)
            b = np.searchsorted(s, (k + 1.28 - ph) * 2 * STEP)
            a, b = min(max(a, 0), n - 1), min(max(b, 0), n - 1)
            e = sw * sw * (3 - 2 * sw)
            off = .098
            def foot(j):
                h = H[j]
                return np.array((bx[j] + math.sin(h) * off * side, by[j] - math.cos(h) * off * side, 0)), h
            (pa, ha), (pb, hb) = foot(a), foot(b)
            p, h = pa * (1 - e) + pb * e, ha * (1 - e) + hb * e
            if 610 <= i + 1 <= 700:                          # the look-down: deliberate stagger at the kerb
                w = min(1, (i - 609) / 22, (701 - i) / 22)
                tgt = np.array((W.cam_at(650)[0] + (.125 if side > 0 else -.165), W.cam_at(650)[1] - (.245 if side > 0 else .335), 0))
                p = p * (1 - w) + tgt * w
                h = h * (1 - w) + math.radians(90 + (-3 if side > 0 else 7)) * w
                e *= 1 - w; sw *= 1 - w
            p[2] = ground_z(p[0], p[1]) + .10 * math.sin(math.pi * sw) + .004
            pit = 16 * math.sin(math.pi * sw) if sw > 0 else 0
            Mb = Matrix.Translation(p) @ Rz(math.degrees(h) - 90) @ T(0, -.10, 0)
            hip = np.array((bx[i] + math.sin(H[i]) * .10 * side, by[i] - math.cos(H[i]) * .10 * side, Z[i] - .78))
            ank = np.array(Mb @ Vector((0, .062, .09)))
            d = hip - ank
            D = np.linalg.norm(d)
            l1, l2 = .43, .46
            D = min(D, l1 + l2 - .004)
            ca = max(-1, min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)))
            fwd = np.array((math.cos(H[i]), math.sin(H[i]), 0))
            dn = d / np.linalg.norm(d)
            f = fwd - dn * (fwd @ dn)
            f /= np.linalg.norm(f)
            knee = ank + (dn * ca + f * math.sqrt(1 - ca * ca)) * l1
            if 610 <= i + 1 <= 700:                          # leaning over the kerb, knees soft
                k2 = ank + np.array((side * .040, -.075, .420))
                knee = knee * (1 - w) + k2 * w
                hip = hip * (1 - w) + (k2 + np.array((side * .015, -.30, .345))) * w
            def aim(o, tip, base_z):
                z = tip - o; z /= np.linalg.norm(z)
                y = fwd - z * (fwd @ z); y /= np.linalg.norm(y)
                x = np.cross(y, z)
                R = Matrix((x, y, z)).transposed().to_4x4()
                R.translation = o
                return R @ T(0, 0, -base_z)
            keys["boot"].append((i + 1, Mb @ Rx(-pit)))
            keys["shin"].append((i + 1, aim(ank, knee, .09) @ T(0, -.050, 0)))
            keys["thigh"].append((i + 1, aim(knee, hip, 0) @ T(0, -.068, 0)))
        for part, ks in keys.items():
            o = obs[f"BODY_{part}_{nm}"]
            o.rotation_mode = "QUATERNION"
            act = None
            q0 = None
            L, Q = [], []
            for f, m in ks:
                q = m.to_quaternion()
                if q0 is not None and q.dot(q0) < 0:
                    q.negate()
                q0 = q
                L.append((f, *m.translation)); Q.append((f, *q))
            o.location = L[0][1:]
            o.keyframe_insert("location", frame=1); o.keyframe_insert("rotation_quaternion", frame=1)
            for fc in fcurves(o.animation_data):
                src = L if fc.data_path == "location" else Q
                pts = np.array([(r[0], r[1 + fc.array_index]) for r in src], np.float32)
                fc.keyframe_points.clear()
                fc.keyframe_points.add(len(pts))
                fc.keyframe_points.foreach_set("co", pts.ravel())
                fc.keyframe_points.foreach_set("interpolation", np.ones(len(pts), np.int32))
                fc.update()
