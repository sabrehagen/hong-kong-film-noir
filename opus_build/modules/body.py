"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from core import gait, world as W
from core.geo import Geo, T, Rz, Rx, fcurves, frame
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
        return r + d * (amp * np.tanh(5 * np.sin(ang * 21)))[:, None]
    P = [lug(.98, lambda p: toe(p), .0), lug(1.050, lambda p: .002 + toe(p), .0085), lug(1.078, lambda p: .016 + toe(p), .0085), lug(1.072, lambda p: .0205 + toe(p), .0014), lug(1.070, lambda p: .024 + toe(p), .0),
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
            fl = math.exp(-((t - .585) / .075) ** 2) * math.sin(s * math.pi) ** .5        # creased where the foot bends
            dz = fl * (.0030 * math.sin(t * 190 + 2.2 * math.sin(i * .11)) + .0012 * math.sin(t * 430 + i * .3))
            row.append((x * k * .99 * (1 - dz * 6), yy, z + dz))
        U.append(row)
    U = np.array(U).transpose(1, 0, 2)
    g.grid(U, B, closed_u=True)
    for sg in (0, 1):                                        # ballistic mesh windows let into both flanks
        i0 = ti_ = int(np.argmax([p[1] for p in rim]))
        idx = [(ti_ + (1 if sg else -1) * q) % n for q in range(40, 62)]
        Q = U[idx, 3:10].copy()
        d = Q - np.array((0, L * .45, .02)); d /= np.linalg.norm(d, axis=2, keepdims=True)
        g.grid(Q + d * .0012, Ms, flip=bool(sg)); rimq = [tuple(p) for p in np.concatenate([Q[:, 0], Q[-1, 1:], Q[::-1, -1][1:], Q[0, ::-1][1:-1]]) + np.concatenate([d[:, 0], d[-1, 1:], d[::-1, -1][1:], d[0, ::-1][1:-1]]) * .0016]
        g.tube(rimq, .0011, B, 5, closed=True)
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
        g.tube(edge, .0017, m, 6)
        nrm = (Q - c) / np.linalg.norm(Q - c, axis=2, keepdims=True)
        for q_ in (.62, .84):                                 # twin-needle seam along the free edge, stitch by stitch
            ln_ = Q[:, -2] * (1 - q_) + Q[:, -1] * q_ + nrm[:, -1] * .0010
            dn = [ln_[a] * (1 - t) + ln_[a + 1] * t for a in range(len(ln_) - 1) for t in (0, .5)]
            for a_, b_ in zip(dn[::2], dn[1::2]):
                g.tube([a_, a_ * .25 + b_ * .75], .00085, M("stitch"), 4)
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
            g.tube([(sg * .027, y, z - .001), (sg * .013, y * .55 + y2 * .45, z * .5 + z2 * .5 + .0085), (-sg * .013, y * .35 + y2 * .65, (z + z2) / 2 + .0095), (-sg * .027, y2, z2 - .001)], .0032, Lc, 8)
            g.lathe([(.0060, -.0004), (.0058, .0020), (.0044, .0030), (.0030, .0020), (.0026, -.001)], M("eyelet"), 18, T(sg * .0290, y, z + .0002)); g.tube([(sg * .0335, y + .003, z - .003), (sg * .0300, y + .002, z + .0040), (sg * .0245, y, z + .0052), (sg * .0215, y - .001, z + .0030)], .0016, M("eyelet"), 6)
        g.tube([(-.027, y, z), (-.01, y - .001, z + .0078), (.01, y - .001, z + .0078), (.027, y, z)], .0032, Lc, 8)
    y, z = inst(.96)
    for sg in (-1, 1):                                       # bow and tails
        g.tube([(0, y, z + .011), (sg * .018, y + .010, z + .017), (sg * .034, y + .004, z + .008), (sg * .022, y - .006, z + .010), (0, y, z + .011)], .0032, Lc, 8)
        g.tube([(0, y, z + .011), (sg * .012, y + .020, z + .010), (sg * .020, y + .040, z - .004)], .0032, Lc, 8)
    sh = []                                                   # high shaft with a padded, quilted collar
    for i in range(40):
        a = 2 * math.pi * i / 40
        row = []
        for t in np.linspace(0, 1, 12):
            pad_ = .0030 * abs(math.sin(t * 3 * math.pi)) * (t > .30)
            row.append(((.0405 + .0015 * t + pad_) * math.cos(a), .080 - .008 * t + (.050 - .004 * t + pad_) * math.sin(a), .098 + .092 * t + .012 * t * math.sin(a)))
        sh.append(row)
    g.grid(sh, B, closed_u=True)
    g.tube([(p[-1][0] * .97, p[-1][1], p[-1][2]) for p in sh], .0062, Ms, 8, closed=True)
    for a in g.v:                                            # broad trail last: a third wider, blunter in the toe
        t = np.clip((a[:, 1] / L - .55) / .45, 0, 1)
        a[:, 0] *= 1.27 + .10 * t * (1 - t) * 4 * .5
        a[:, 1] *= 1.03
    return g


NA, NZ = 132, 224                                         # columns round the leg, rows up it
CUFF = {-1: .158, 1: .140}                                # hem height at rest: both boots show laces, tongue and collar
KNEE = .52                                                # rest-pose knee height above the sole


def creases(seed, n=64):
    """Folds a heavy twill leg really takes: drag lines fanning from the knee, breaks behind and before
    it, a concertina above the boot. Each is (angle, height, tilt, length, width, depth) on the unrolled leg."""
    r = random.Random(int(seed * 100))
    F = []
    for _ in range(int(n * .40)):                             # stacked on the boot, never quite level, never all the way round
        F.append((r.uniform(0, 6.283), r.uniform(.160, .36) ** 1.0, r.gauss(0, .30), r.uniform(.05, .13), r.uniform(.0060, .0115), r.uniform(.0050, .0125)))
    for _ in range(int(n * .32)):                             # drag lines, steep, spiralling off the knee
        up = r.random() < .55
        F.append((r.uniform(0, 6.283), r.uniform(.58, .84) if up else r.uniform(.30, .47), r.choice((-1, 1)) * r.uniform(.55, 1.25), r.uniform(.09, .22), r.uniform(.0085, .0170), r.uniform(.0045, .0105)))
    for _ in range(int(n * .28)):                             # knee break
        F.append((r.uniform(0, 6.283), KNEE + r.gauss(0, .040), r.gauss(0, .28), r.uniform(.05, .12), r.uniform(.0065, .0120), r.uniform(.0045, .0110)))
    return F


def leg_cloth(side, seed):
    """One continuous baggy trouser leg in rest pose: drape, creases, seams, stacked cuff."""
    n, m = NA, NZ
    z0, z1 = CUFF[side], .99
    F = np.array(creases(seed))
    A, Z = np.meshgrid(2 * np.pi * np.arange(n) / n, z0 + (z1 - z0) * np.arange(m) / (m - 1), indexing="ij")
    R0 = .078
    fold = np.zeros_like(A)
    for a0, zc, tilt, ln, w, dep in F:
        du = np.remainder(A - a0 + np.pi, 2 * np.pi) - np.pi
        x, y = du * R0, Z - zc
        c, s = math.cos(tilt), math.sin(tilt)
        l, q = x * c + y * s, -x * s + y * c
        q = q + .22 * l * l / ln * math.copysign(1, dep * math.sin(a0 * 7))               # folds bow
        win = np.exp(-(l / ln) ** 4) * (.75 + .25 * np.sin(l * 55 + a0))
        fold += dep * win * (np.exp(-(q / w) ** 2) - .72 * np.exp(-((q - 1.75 * w) / (1.15 * w)) ** 2))      # a ridge leaning over its own valley
    fold = np.tanh(fold / .015) * .015
    P = np.empty((n, m, 3))
    for i in range(n):
        a = 2 * math.pi * i / n
        c_, s_ = math.cos(a), math.sin(a)
        for j in range(m):
            t = j / (m - 1)
            z = Z[i, j]
            r = .0590 + .007 * math.exp(-((z - z0) / .07) ** 2) + .017 * min(1, (z - z0) / .22) + .010 * max(0, (z - .30) / .7)
            tw = .55 * math.sin(a + seed)
            n1 = noise.noise(Vector((c_ * 1.15 + seed, s_ * 1.15, z * 4.6 + tw)))
            n2 = noise.noise(Vector((c_ * 2.3 - seed, s_ * 2.3 + 4, z * 9 + 1.6 * tw)))
            f = .0120 * (.42 - abs(n1) * 1.9) + .0030 * (.40 - abs(n2) * 1.8) + fold[i, j]
            hem = math.exp(-((z - z0) / .012) ** 2)
            f = f * (1 - .5 * hem) + .0025 * hem             # double-turned hem stands a little proud
            yc = .050 + .018 * t + .016 * math.exp(-((z - z0) / .06) ** 2)
            P[i, j] = c_ * (r + f), yc + s_ * (r + f) * 1.10, z + .007 * math.sin(a * 2 + seed) * (1 - t) ** 4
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
        for d in (-1, 0, 1):
            c = np.array(P[(a0 + d) % n])
            ctr = P.mean(0)
            dv = c - ctr
            dv /= np.linalg.norm(dv, axis=1, keepdims=True)
            g.tube(c + dv * (.0008 if d else .0002), .0008 if d else .0026, M("stitch") if d else tw, 5)


def pocket(g, P, side, z0_, z1_, seed):
    """Bellows cargo pocket on the outseam: pleated bag with a box pleat, bartacks, and a square flap whose
    corners curl. Everything is laid on the cloth, so it takes the leg's own folds."""
    n, m = P.shape[:2]
    J = lambda z: int(round((z - CUFF[side]) / (.99 - CUFF[side]) * (m - 1)))
    c = int(round((.085 if side > 0 else .5 - .085) * n))     # a hand above the knee, on the outseam
    tw, st = M("twill"), M("stitch")
    ctr = P.mean(0)

    def surf(u, v):                                           # smooth sample of the cloth: column u (float), row v (float)
        i0, j0 = int(math.floor(u)), int(min(m - 2, max(0, math.floor(v))))
        fu, fv = u - i0, v - j0
        q = lambda a, b: P[a % n, b]
        p = (q(i0, j0) * (1 - fu) + q(i0 + 1, j0) * fu) * (1 - fv) + (q(i0, j0 + 1) * (1 - fu) + q(i0 + 1, j0 + 1) * fu) * fv
        k = ctr[j0] * (1 - fv) + ctr[j0 + 1] * fv
        d = p - k
        return p, d / np.linalg.norm(d)

    def patch(hw, za, zb, prof, nu=34, nv=30, curl=0.0, inset=.006):
        """Sheet hw metres either side of the outseam between heights za..zb, standing prof(s, t) off the cloth."""
        cols = hw / .44 * n * 1.02
        Q, uv = [], []
        for i in range(nu + 1):
            s = -1 + 2 * i / nu
            row, ur = [], []
            for j in range(nv + 1):
                t = j / nv
                p, d = surf(c + s * cols, J(za) + (J(zb) - J(za)) * t)
                k = prof(s, t) + curl * max(0, abs(s) - .72) / .28 * max(0, .35 - t) / .35
                row.append(p + d * k); ur.append((.17 + s * hw + seed, za + (zb - za) * t))
            Q.append(row); uv.append(ur)
        Q = np.array(Q)
        g.grid(Q, tw, uv=uv)
        rim = [Q[i, 0] for i in range(nu + 1)] + [Q[-1, j] for j in range(1, nv + 1)] + [Q[i, -1] for i in range(nu - 1, -1, -1)] + [Q[0, j] for j in range(nv - 1, 0, -1)]
        g.tube(rim, .0019, tw, 6, closed=True)                # turned edge
        base = [surf(c + (-1 + 2 * i / nu) * cols, J(za))[0] for i in range(nu + 1)]
        for a_, b_ in ((Q[:, 0], np.array(base)),):
            g.grid(np.stack([a_, b_], 1), tw)
        for off in (inset, inset + .005):                     # twin-needle stitching, thread by thread
            ku, kv = off / hw, off / (zb - za)
            path = [(s, kv) for s in np.linspace(-1 + ku, 1 - ku, 40)] + [(1 - ku, t) for t in np.linspace(kv, 1 - kv, 30)] + [(-1 + ku, t) for t in np.linspace(1 - kv, kv, 30)]
            pts = []
            for s, t in path:
                i, j = (s + 1) / 2 * nu, t * nv
                a, b = min(nu - 1, int(i)), min(nv - 1, int(j))
                fu, fv = i - a, j - b
                q = (Q[a, b] * (1 - fu) + Q[a + 1, b] * fu) * (1 - fv) + (Q[a, b + 1] * (1 - fu) + Q[a + 1, b + 1] * fu) * fv
                pts.append(q + (q - ctr[min(m - 1, J(za + (zb - za) * t))]) * .010)
            for a, b in zip(pts[:-1], pts[1:]):
                if np.linalg.norm(b - a) < .02:
                    g.tube([a, a * .3 + b * .7], .00075, st, 4)
    bag = lambda s, t: .0015 + .0145 * (1 - abs(s) ** 7) ** .5 * min(1, t / .10) ** .5 * (1 - .30 * t) + .0022 * math.sin(s * 9 + t * 5 + seed) + .0035 * math.exp(-((abs(s) - .30) / .05) ** 2) * (abs(s) < .5)
    patch(.082, z0_, z1_, bag)
    zf = z1_ - .066
    flap = lambda s, t: .0175 * (1 - .20 * t) + .0018 * math.sin(s * 6 + seed * 2) * (1 - t) + .0010
    patch(.088, zf, z1_ + .010, flap, 34, 12, curl=.0075)
    for s in (-.52, .52):                                     # hidden press studs show as dimples and a washer
        p, d = surf(c + s * .088 / .44 * n, J(zf + .014))
        q = p + d * .0205
        g.lathe([(.0058, 0), (.0050, .0012), (.0001, .0014)], M("rivet"), 12, frame(Vector(q), Vector((0, 0, 1)).cross(Vector(d)).normalized(), Vector(d).cross(Vector((0, 0, 1)).cross(Vector(d)).normalized()), Vector(d)))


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
        pocket(g, P, side, .520, .700, side * 2)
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
        for i, m in enumerate(boots):                         # rolling over the ball of the foot must not press toe or heel through the floor
            up = 0.0
            for pt in ((0, .314, .010), (0, .285, .004), (0, .0, .0), (.045, .24, .0), (-.045, .24, .0)):
                q = m @ Vector(pt)
                d_ = gait.ground_z(q.x, q.y) + .0025 - q.z
                up = max(up, d_ if d_ < .035 else 0.0)
            if up:
                boots[i] = Matrix.Translation((0, 0, up)) @ m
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
