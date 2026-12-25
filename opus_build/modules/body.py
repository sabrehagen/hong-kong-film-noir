"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from core import gait, world as W
from core.geo import Geo, T, Rz, Rx, fcurves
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
    ts = np.r_[np.linspace(0, .13, 18), np.linspace(.15, .74, 34), np.linspace(.76, 1, 28)]
    rim = [(half(t, side < 0), t * L) for t in ts] + [(-half(t, side > 0), t * L) for t in ts[::-1][1:-1]]
    n = len(rim)
    def ring(k, z, dy=0):
        return [(p[0] * k, L * .5 + (p[1] - L * .5) * (1 + (k - 1) * .55) + dy, z(p) if callable(z) else z) for p in rim]
    toe = lambda p: .012 * max(0, (p[1] / L - .72) / .28) ** 2
    # sculpted outsole: undercut, shallow moulded lugs, storm welt with its lockstitch
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    def lug(k, z, amp):
        r = np.array(ring(k, z))
        c = np.array((0, L * .5, 0))
        d = r - c
        d[:, 2] = 0
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        return r + d * (amp * np.tanh(4 * np.sin(ang * 19)))[:, None]
    P = [lug(.98, lambda p: toe(p), .0), lug(1.030, lambda p: .002 + toe(p), .0042), lug(1.050, lambda p: .016 + toe(p), .0042), lug(1.054, lambda p: .0195 + toe(p), .0008), lug(1.062, lambda p: .024 + toe(p), .0),
         lug(1.066, lambda p: .029 + toe(p), .0), lug(1.050, lambda p: .0335 + toe(p), .0), lug(.99, lambda p: .035 + toe(p), .0)]
    g.grid(np.array(P).transpose(1, 0, 2), Rb, closed_u=True)
    st = np.array(ring(1.035, lambda p: .0352 + toe(p)))
    for i in range(0, n, 2):
        g.tube([st[i], (st[i] + st[(i + 1) % n]) / 2 + np.array((0, 0, .0008)), st[(i + 1) % n]], .0007, M("stitch"), 4)
    # upper: stacked rings from welt to ankle collar
    levels = 15
    U = []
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
    overlay(ti - 24, ti + 25, 0, 6, B, .0040)
    overlay(ti - 21, ti + 22, 5, 12, B, .0021)               # stitched toe cap over the vamp
    for q_ in range(-20, 21):
        p_ = U[(ti + q_) % n, 11] * 1.0
        g.tube([p_ + np.array((0, 0, .0030)), p_ + np.array((.0022, .0012, .0032))], .0008, M("stitch"), 4)
    overlay(ti - 37, ti - 23, 0, 10, B, .0052)
    overlay(ti + 24, ti + 38, 0, 10, B, .0052)
    overlay(-19, 19, 0, 10, B, .0050)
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
    for a in g.v:                                            # broad trail last: a third wider, blunter in the toe
        t = np.clip((a[:, 1] / L - .55) / .45, 0, 1)
        a[:, 0] *= 1.27 + .10 * t * (1 - t) * 4 * .5
        a[:, 1] *= 1.03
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
            r = .0590 + .007 * math.exp(-((z - z0) / .07) ** 2) + .017 * min(1, (z - z0) / .22) + .010 * max(0, (z - .30) / .7)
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
    top = P[:, -1]                                           # waistband closes the tube: never an open cylinder from above
    c = top.mean(0)
    g.grid([[tuple(p), tuple(c + (p - c) * .6 + np.array((0, 0, .02))), tuple(c + np.array((0, 0, .03)))] for p in np.concatenate([top, top[:1]])], M("twill"), flip=True)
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
    c = 7 if side > 0 else n // 2 - 7                       # on the outseam, a hand above the knee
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
    patch(-11, 11, j0, j1, .0015, .010, .0016)
    fl = j1 - int((j1 - j0) * .34)
    patch(-12, 12, fl, j1 + 2, .0105, .0030, .0018)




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
        pocket(g, P, side, 70, 103, side * 2)
        o = g.obj(f"BODY_trouser_{nm}", coll, crease=60)
        z = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", z)
        t = np.clip((z[2::3] - (KNEE - .10)) / .20, 0, 1)
        o.data.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", t * t * (3 - 2 * t))
        o.modifiers.new("Skin", "NODES").node_group = skin_nodes(*bones)
    animate(coll)


def animate(coll):
    """Pose the legs from core/gait.py. Boots are written straight from the footstep
    plan; shins and thighs follow by two-bone IK to a standing pelvis."""
    p = gait.get()
    B, a, b = p["pelvis"], *W.LOOKDOWN
    obs = {o.name: o for o in coll.objects}
    for side, nm in ((-1, "L"), (1, "R")):
        keys = {k: [] for k in ("boot", "shin", "thigh")}
        F = p["feet"][side]
        boots = [Matrix.Translation((x, y, z + .004)) @ Rz(math.degrees(h) - 90) @ T(0, -.062, 0) for x, y, z, h, t in F]
        boots = [m @ T(0, .20, 0) @ Rx(-float(q)) @ T(0, -.20, 0) for m, q in zip(boots, p["pitch"][side])]
        ank = np.array([m @ Vector((0, .062, .09)) for m in boots])
        hd = B[:, 2]
        hip = p["hip"] + np.stack([np.sin(hd) * gait.HIP_HW * side, -np.cos(hd) * gait.HIP_HW * side, 0 * hd], 1)
        yaw = gait._smooth((np.unwrap(F[:, 3]) + hd) / 2, 3.0)      # knees point between toes and pelvis, and never snap
        yaw[a - 1:b] = (F[a - 1:b, 3] + hd[a - 1:b]) / 2
        l1, l2 = .43, .46
        for f in range(W.FRAMES):
            kd = np.array((math.cos(yaw[f]), math.sin(yaw[f]), 0))
            d = hip[f] - ank[f]
            D = min(np.linalg.norm(d), .886)
            ca = max(-1, min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)))
            dn = d / np.linalg.norm(d)
            q = kd - dn * (kd @ dn)
            q /= np.linalg.norm(q)
            knee = ank[f] + (dn * ca + q * math.sqrt(1 - ca * ca)) * l1

            def aim(o, tip, base_z):
                zz = tip - o
                zz = zz / np.linalg.norm(zz)
                yy = np.cross(zz, (kd[1], -kd[0], 0))         # hinge axis fixed to the walker's right: valid standing or seated
                yy /= np.linalg.norm(yy)
                R = Matrix((np.cross(yy, zz), yy, zz)).transposed().to_4x4()
                R.translation = o
                return R @ T(0, 0, -base_z)
            keys["boot"].append(boots[f])
            keys["shin"].append(aim(ank[f], knee, .09) @ T(0, -.050, 0))
            keys["thigh"].append(aim(knee, hip[f], 0) @ T(0, -.068, 0))
        for part, ms in keys.items():
            o = obs[f"BODY_{part}_{nm}"]
            o.rotation_mode = "QUATERNION"
            loc = np.array([m.translation for m in ms])
            qu = np.array([m.to_quaternion() for m in ms])
            for i in range(1, len(qu)):
                if qu[i] @ qu[i - 1] < 0:
                    qu[i] = -qu[i]
            o.keyframe_insert("location", frame=1)
            o.keyframe_insert("rotation_quaternion", frame=1)
            for fc in fcurves(o.animation_data):
                v = (loc if fc.data_path == "location" else qu)[:, fc.array_index].astype(np.float32)
                keep = np.ones(len(v), bool)                  # drop keys inside constant (planted) runs
                keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > 1e-7) | (np.abs(v[2:] - v[1:-1]) > 1e-7)
                i = np.where(keep)[0]
                fc.keyframe_points.clear()
                fc.keyframe_points.add(len(i))
                fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel())
                fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32))
                fc.update()
