"""Mesh kernel: numpy vertex/face accumulator -> bpy mesh datablocks.

No bpy.ops anywhere. A `Geo` collects primitives with per-face material slots
and per-corner UVs, and is committed once with foreach_set.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from core.pass_schema import DICED


def T(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def Rz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")


def Rx(d):
    return Matrix.Rotation(math.radians(d), 4, "X")


def Ry(d):
    return Matrix.Rotation(math.radians(d), 4, "Y")


def S(x, y=None, z=None):
    return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))


def frame(o, x, y, z):
    """Matrix from an origin and three axis vectors."""
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = o
    return m


TIMBER = {"rosewood", "rosewood_k", "rosewood_red", "rosewood_mould", "rail_wood", "fretwork", "teak_bent"}      # materials whose figure follows the piece (core/mats.py lacquer)
ARRIS = {"rosewood", "rosewood_red", "fretwork"}               # lacquers that are rubbed through along the edges of a board: the chamfers of a box wear `<name>_arris`. The kitchen counter (rosewood_k) and the chair rail never do


class Geo:
    def __init__(self):
        self.v, self.nv = [], 0
        self.f, self.uv, self.m, self.s = [], [], [], []
        self.slots = []
        self.M = Matrix()
        self.grain, self.boards = None, 0

    def slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def add(self, verts, faces, mat, uvs=None, smooth=False, M=None):
        a = np.asarray(verts, np.float64).reshape(-1, 3)
        if mat is not None and mat.name in TIMBER and len(faces):
            uvs = self.timber(a, faces)
        X = np.array(self.M @ M if M is not None else self.M)
        a = a @ X[:3, :3].T + X[:3, 3]
        flip = np.linalg.det(X[:3, :3]) < 0
        b, k = self.nv, self.slot(mat)
        self.v.append(a)
        self.nv += len(a)
        for i, f in enumerate(faces):
            f = [b + j for j in f]
            u = uvs[i] if uvs is not None else [(0.0, 0.0)] * len(f)
            if flip:
                f, u = f[::-1], list(u)[::-1]
            self.f.append(f)
            self.uv.extend(u)
            self.m.append(k)
            self.s.append(smooth)
        return self

    def timber(self, a, faces):
        """UVs of one wooden member in metres: U runs along its length whichever way it was built (or along axis `grain`), V goes
        round it, and every member is cut from its own stretch of board. End grain shows the board across."""
        e = np.ptp(a, axis=0)
        ax = self.grain if self.grain is not None else int(np.argmax(e))
        c = a.mean(0)
        self.boards += 1
        q = math.sin(self.boards * 12.9898 + c[0] * 7.1 + c[1] * 3.3 + c[2] * 5.7) * 43758.5453
        o0, o1 = q % 7.0, (q * 1.7) % 5.0
        rest = [k for k in range(3) if k != ax]
        out = []
        for f in faces:
            p = a[list(f)]
            n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]) + (np.cross(p[2] - p[0], p[3] - p[0]) if len(f) > 3 else 0))
            d = int(np.argmax(n))
            u, v = rest if d == ax else (ax, next(k for k in rest if k != d))
            s = .31 * d
            out.append([(o0 + t[u], o1 + s + t[v]) for t in p])
        return out

    # -- primitives ---------------------------------------------------------
    def quad(self, a, b, c, d, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1)), M=None):
        return self.add([a, b, c, d], [(0, 1, 2, 3)], mat, [uv], M=M)

    def box(self, c, s, mat, M=None, bev=0.0, smooth=False, seg=1):
        """Axis aligned box, metre-scale UVs. `bev`: a single chamfer, or with seg > 1 a rounded edge of that many flats, shaded round
        (one broad flat at 45 degrees is a mirror: it throws one lamp back as a coloured stripe, a rounded edge as a hairline)."""
        hx, hy, hz = (abs(k) / 2 for k in s)
        if bev <= 0:
            vs = [(c[0] + x * hx, c[1] + y * hy, c[2] + z * hz) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
            fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
            dims = [(s[1], s[0]), (s[0], s[1]), (s[0], s[2]), (s[2], s[0]), (s[2], s[1]), (s[1], s[2])]
            return self.add(vs, fs, mat, [[(0, 0), (w, 0), (w, h), (0, h)] for w, h in dims], smooth, M)
        b = min(bev, hx * .99, hy * .99, hz * .99)
        if seg > 1:
            return self.round_box(c, (hx, hy, hz), b, seg, mat, M)
        vs, idx = [], {}
        for z in (-1, 1):
            for y in (-1, 1):
                for x in (-1, 1):
                    for ax in range(3):
                        p = [x * hx, y * hy, z * hz]
                        for k, (h, sg) in enumerate(((hx, x), (hy, y), (hz, z))):
                            if k != ax:
                                p[k] = sg * (h - b)
                        idx[x, y, z, ax] = len(vs)
                        vs.append((c[0] + p[0], c[1] + p[1], c[2] + p[2]))
        fs = []
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            for sg in (-1, 1):
                ring = []
                for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[ax], k[o[0]], k[o[1]] = sg, a, d
                    ring.append(idx[(*k, ax)])
                fs.append(ring if (sg > 0) == (ax != 1) else ring[::-1])
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            for a in (-1, 1):
                for d in (-1, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[o[0]] = k1[o[0]] = a
                    k0[o[1]] = k1[o[1]] = d
                    k0[ax], k1[ax] = -1, 1
                    r = [idx[(*k0, o[0])], idx[(*k1, o[0])], idx[(*k1, o[1])], idx[(*k0, o[1])]]
                    fs.append(r if (a * d > 0) == (ax != 1) else r[::-1])
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    r = [idx[x, y, z, k] for k in range(3)]
                    fs.append(r if x * y * z > 0 else r[::-1])
        if mat is None or mat.name not in ARRIS:
            return self.add(vs, fs, mat, None, smooth, M)
        return self.board(vs, fs[:6], [f[::-1] for f in fs[6:18]] + fs[18:], mat, smooth, M)      # the twelve chamfers turned to face out: Pointiness reads a ridge as a hollow otherwise

    def board(self, vs, flat, bent, mat, smooth, M=None):
        """A box of lacquered timber, its flats and what is bent round its edges. The edges wear (`<name>_arris`), the flats do not. Wear is read off
        Cycles' Pointiness, which lives on the corners, so every flat gets two hairline frames, 1.5 mm each: worn at the arris, fading, clean field."""
        from core.mats import M as named
        vs, field, rim = [np.asarray(v, float) for v in vs], [], []
        for f in flat:
            P = np.array([vs[i] for i in f])
            u, v = P[1] - P[0], P[3] - P[0]
            lu, lv = np.linalg.norm(u), np.linalg.norm(v)
            t = min(.0015, min(lu, lv) / 6)
            if t < .0004:                                     # a mere fillet: all of it is edge
                rim.append(list(f)); continue
            u, v, last = u / lu, v / lv, list(f)
            for k in (1, 2):
                new = [len(vs) + i for i in range(4)]
                vs += [p + k * t * (a * u + b * v) for p, (a, b) in zip(P, ((1, 1), (-1, 1), (-1, -1), (1, -1)))]
                rim += [[last[i], last[(i + 1) % 4], new[(i + 1) % 4], new[i]] for i in range(4)]
                last = new
            field.append(last)
        k = len(self.m)
        self.add(vs, field + rim + bent, mat, None, False, M)
        self.m[k + len(field):] = [self.slot(named(f"{mat.name}_arris"))] * (len(rim) + len(bent))
        self.s[len(self.s) - len(bent):] = [smooth] * len(bent)
        return self

    def round_box(self, c, h, b, seg, mat, M=None):
        """Box with half sizes h whose every edge and corner is turned to radius b in `seg` flats. Rings of a rounded rectangle, stacked from the
        bottom up: one closed skin, the six flat faces first, then what is round."""
        a, n = np.linspace(0, math.pi / 2, seg + 1), 4 * (seg + 1)
        sg = np.repeat(((1, 1), (-1, 1), (-1, -1), (1, -1)), seg + 1, 0)
        ang = np.concatenate([a + q * math.pi / 2 for q in range(4)])
        vs, ring = [], []
        for sz, phi in [(-1, p) for p in a] + [(1, p) for p in a[::-1]]:
            pole = phi < 1e-9                                 # the ring has shrunk to the four corners of the flat
            xy = sg * (h[0] - b, h[1] - b) + b * math.sin(phi) * np.stack([np.cos(ang), np.sin(ang)], 1)
            ring.append([len(vs) + (i // (seg + 1) if pole else i) for i in range(n)])
            vs += [(c[0] + x, c[1] + y, c[2] + sz * (h[2] - b + b * math.cos(phi))) for x, y in (xy[::seg + 1] if pole else xy)]
        flat, bent = [ring[0][::seg + 1][::-1], ring[-1][::seg + 1]], []
        for l, (r0, r1) in enumerate(zip(ring, ring[1:])):
            for i in range(n):
                j = (i + 1) % n
                f = list(dict.fromkeys((r0[i], r0[j], r1[j], r1[i])))
                if len(f) > 2:
                    (flat if l == seg and i % (seg + 1) == seg else bent).append(f)
        if mat is not None and mat.name in ARRIS:
            return self.board(vs, flat, bent, mat, True, M)
        self.add(vs, flat + bent, mat, None, False, M)
        self.s[len(self.s) - len(bent):] = [True] * len(bent)      # the flats stay flat
        return self

    def worn_block(self, c, s, mat, seed=0, r0=.010, r1=.040, step=.018):
        """Box whose arrises are eroded by noise: broken, spalled stone edges."""
        for P, flip in self.worn_faces(c, s, seed, r0, r1, step):
            self.grid(P, mat, flip=flip)
        return self

    @staticmethod
    def worn_faces(c, s, seed=0, r0=.010, r1=.040, step=.018):
        """The five open faces of such a block as grids."""
        from mathutils import noise
        h = np.array(s) / 2
        off = Vector((seed * 7.31, seed * 3.17, seed * 1.73))
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            n = [max(2, int(s[k] / step)) for k in o]
            for sg in (-1, 1):
                if ax == 2 and sg < 0:
                    continue                                  # bedded face
                P = np.empty((n[0] + 1, n[1] + 1, 3))
                for i in range(n[0] + 1):
                    for j in range(n[1] + 1):
                        p = np.empty(3)
                        p[ax], p[o[0]], p[o[1]] = sg * h[ax], (2 * i / n[0] - 1) * h[o[0]], (2 * j / n[1] - 1) * h[o[1]]
                        v = Vector(p) * 11 + off
                        a = noise.noise(v) * .6 + noise.noise(v * 2.7) * .4
                        r = min(r0 + (r1 - r0) * max(0, a - .06) * 2.6, h.min() * .9)
                        q = np.clip(p, -(h - r), h - r)
                        d = p - q
                        l = np.linalg.norm(d)
                        P[i, j] = q + d / l * r if l > 1e-9 else p
                yield P + np.array(c), (sg > 0) == (ax == 1)

    def tube(self, path, r, mat, n=8, closed=False, caps=True, M=None, smooth=True, up=(0, 0, 1)):
        """Sweep a circle (radius scalar or per-point) along a polyline."""
        P = np.asarray(path, float)
        k = len(P)
        if k < 2:
            return self
        if closed:
            tn = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        else:
            tn = np.gradient(P, axis=0)
        tn /= np.maximum(np.linalg.norm(tn, axis=1, keepdims=True), 1e-9)
        ref = np.array(up, float)
        if abs(tn[0] @ ref) > .95:
            ref = np.array((1.0, 0, 0)) if abs(tn[0][0]) < .9 else np.array((0, 1.0, 0))
        nrm = np.cross(tn[0], ref)
        nrm /= np.linalg.norm(nrm)
        Ns = np.empty_like(P)
        for i in range(k):
            nrm = nrm - tn[i] * (nrm @ tn[i])
            l = np.linalg.norm(nrm)
            nrm = nrm / l if l > 1e-6 else Ns[i - 1]
            Ns[i] = nrm
        Bs = np.cross(tn, Ns)
        R = np.broadcast_to(np.asarray(r, float), (k,))
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        ring = Ns[:, None] * np.cos(a)[None, :, None] + Bs[:, None] * np.sin(a)[None, :, None]
        vs = (P[:, None] + ring * R[:, None, None]).reshape(-1, 3)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        fs, uv = [], []
        for i in range(k if closed else k - 1):
            j = (i + 1) % k
            for q in range(n):
                p = (q + 1) % n
                fs.append((i * n + q, i * n + p, j * n + p, j * n + q))
                u0, u1, v0 = q / n, (q + 1) / n, L[i]
                v1 = L[j] if j else L[-1]
                uv.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self.add(vs, fs, mat, uv, smooth, M)
        if caps and not closed:
            self.add(vs[:n], [tuple(range(n))[::-1]], mat, None, False, M)
            self.add(vs[-n:], [tuple(range(n))], mat, None, False, M)
        return self

    def cyl(self, a, b, r, mat, n=16, r2=None, caps=True, M=None, smooth=True):
        return self.tube([a, b], [r, r if r2 is None else r2], mat, n, False, caps, M, smooth)

    def lathe(self, prof, mat, n=24, M=None, smooth=True, a0=0.0, a1=360.0):
        """Revolve (r, z) profile about Z."""
        full = abs(a1 - a0) >= 359.9
        a = np.radians(np.linspace(a0, a1, n, endpoint=not full))
        P = np.asarray(prof, float)
        vs = np.stack([P[:, None, 0] * np.cos(a), P[:, None, 0] * np.sin(a), np.repeat(P[:, None, 1], n, 1)], -1).reshape(-1, 3)
        fs, uv = [], []
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        for i in range(len(P) - 1):
            for q in range(n if full else n - 1):
                p = (q + 1) % n
                fs.append((i * n + q, i * n + p, (i + 1) * n + p, (i + 1) * n + q))
                uv.append([(q / n, L[i]), ((q + 1) / n, L[i]), ((q + 1) / n, L[i + 1]), (q / n, L[i + 1])])
        return self.add(vs, fs, mat, uv, smooth, M)

    def grid(self, P, mat, smooth=True, closed_u=False, closed_v=False, M=None, uv=None, mask=None, flip=False):
        """P[i][j] -> xyz array; faces between neighbours. mask[i][j] False drops a cell."""
        P = np.asarray(P, float)
        a, b = P.shape[:2]
        fs, uvs = [], []
        for i in range(a if closed_u else a - 1):
            for j in range(b if closed_v else b - 1):
                if mask is not None and not mask[i][j]:
                    continue
                i1, j1 = (i + 1) % a, (j + 1) % b
                f = (i * b + j, i1 * b + j, i1 * b + j1, i * b + j1)
                if uv is not None:
                    q = [uv[i][j], uv[i + 1][j], uv[i + 1][j + 1], uv[i][j + 1]]
                else:
                    q = [(i / (a - 1 or 1), j / (b - 1 or 1)), ((i + 1) / (a - 1 or 1), j / (b - 1 or 1)),
                         ((i + 1) / (a - 1 or 1), (j + 1) / (b - 1 or 1)), (i / (a - 1 or 1), (j + 1) / (b - 1 or 1))]
                fs.append(f[::-1] if flip else f)
                uvs.append(q[::-1] if flip else q)
        return self.add(P.reshape(-1, 3), fs, mat, uvs, smooth, M)

    def prism(self, poly, d, mat, M=None, holes=(), side=None, back=True):
        """Extrude a CCW 2D polygon (XY) by d along +Z, with optional holes."""
        loops = [list(poly)] + [list(h) for h in holes]
        pts = [p for l in loops for p in l]
        tri = tessellate_polygon([[Vector((*p, 0)) for p in l] for l in loops])
        n = len(pts)
        vs = [(*p, d) for p in pts] + [(*p, 0.0) for p in pts]
        fs, uv = [], []
        for t in tri:
            a, b, c = (Vector(pts[i]) for i in t)
            if (b - a).cross(c - a) < 0:
                t = t[::-1]
            fs.append(tuple(t)); uv.append([pts[i] for i in t])
            if back:
                fs.append(tuple(i + n for i in t[::-1])); uv.append([pts[i] for i in t[::-1]])
        self.add(vs, fs, mat, uv, False, M)
        fs, uv, o = [], [], 0
        for li, l in enumerate(loops):
            k = len(l)
            ar = sum(l[i][0] * l[(i + 1) % k][1] - l[(i + 1) % k][0] * l[i][1] for i in range(k))
            for i in range(k):
                a, b = o + i, o + (i + 1) % k
                f = (a + n, b + n, b, a)
                ln = math.dist(pts[a], pts[b])
                f = f if (ar > 0) == (li == 0) else f[::-1]
                fs.append(f); uv.append([(0, 0), (ln, 0), (ln, d), (0, d)])
            o += k
        return self.add(vs, fs, side or mat, uv, False, M)

    def rect_wall(self, w, h, holes, mat, M=None, depth=0.0, reveal=None):
        """Wall in XZ facing -Y spanning [0,w]x[0,h] with rectangular holes
        (x0, z0, x1, z1); cell decomposition keeps every face a clean quad."""
        xs = sorted({0.0, w, *[k for q in holes for k in (q[0], q[2]) if 0 < k < w]})
        zs = sorted({0.0, h, *[k for q in holes for k in (q[1], q[3]) if 0 < k < h]})
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if any(q[0] < cx < q[2] and q[1] < cz < q[3] for q in holes):
                    continue
                a, b, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
                self.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), mat, ((a, c), (b, c), (b, d), (a, d)), M)
        if depth:
            rm = reveal or mat
            for x0, z0, x1, z1 in holes:
                y = depth
                self.quad((x0, 0, z0), (x1, 0, z0), (x1, y, z0), (x0, y, z0), rm, ((0, 0), (x1 - x0, 0), (x1 - x0, y), (0, y)), M)
                self.quad((x0, 0, z1), (x0, y, z1), (x1, y, z1), (x1, 0, z1), rm, ((0, 0), (0, y), (x1 - x0, y), (x1 - x0, 0)), M)
                self.quad((x0, 0, z0), (x0, y, z0), (x0, y, z1), (x0, 0, z1), rm, ((0, 0), (y, 0), (y, z1 - z0), (0, z1 - z0)), M)
                self.quad((x1, 0, z0), (x1, 0, z1), (x1, y, z1), (x1, y, z0), rm, ((0, 0), (0, z1 - z0), (y, z1 - z0), (y, 0)), M)
        return self

    def compact(self):
        """Forget the points no face uses."""
        P = np.concatenate(self.v)
        used = np.zeros(len(P), bool); used[np.unique(np.concatenate([np.array(f) for f in self.f]))] = True
        at = np.cumsum(used) - 1
        self.v, self.nv, self.f = [P[used]], int(used.sum()), [at[f].tolist() for f in self.f]
        return self

    # -- commit ----------------------------------------------------------------
    def dedupe(self, co):
        """Drop faces that coincide with an earlier one (butt joints, shared
        corners): coincident surfaces z-fight in a path tracer."""
        q = np.round(co * 2e4).astype(np.int64)
        seen, keep, spans, at = set(), [], [], 0
        for i, f in enumerate(self.f):
            k = tuple(sorted(map(tuple, q[f].tolist())))
            if k not in seen:
                seen.add(k); keep.append(i); spans.append((at, at + len(f)))
            at += len(f)
        if len(keep) < len(self.f):
            self.uv = [u for a, b in spans for u in self.uv[a:b]]
            self.f, self.m, self.s = ([l[i] for i in keep] for l in (self.f, self.m, self.s))

    def mesh(self, name, crease=None):
        me = bpy.data.meshes.new(name)
        if self.nv:
            co = np.concatenate(self.v)
            self.dedupe(co)
            cnt = np.array([len(f) for f in self.f], np.int32)
            loops = np.fromiter((i for f in self.f for i in f), np.int32, int(cnt.sum()))
            me.vertices.add(len(co)); me.vertices.foreach_set("co", co.astype(np.float32).ravel())
            me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops)
            me.polygons.add(len(cnt))
            me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(cnt)[:-1]].astype(np.int32))
            me.uv_layers.new(name="UV")
            me.uv_layers[0].uv.foreach_set("vector", np.asarray(self.uv, np.float32).ravel())
            me.polygons.foreach_set("material_index", np.asarray(self.m, np.int32))
            for m in self.slots:
                me.materials.append(m)
            me.update(calc_edges=True)
            me.polygons.foreach_set("use_smooth", np.asarray(self.s, bool))
            me.validate()
            if crease is not None:
                me.set_sharp_from_angle(angle=math.radians(crease))
        return me

    def obj(self, name, coll, M=None, crease=40):
        o = bpy.data.objects.new(name, self.mesh(name, crease))
        if M is not None:
            o.matrix_world = M
        coll.objects.link(o)
        return o


def micro(o, px=1.0):
    """Cycles dices this object to `px` pixel triangles at render time and moves them by the material's height map. The viewport,
    the sweeps and the audit see the plain cage."""
    m = o.modifiers.new("Micropolygons", "SUBSURF")
    m.subdivision_type, m.levels, m.render_levels = "SIMPLE", 0, 1
    m.use_adaptive_subdivision, m.adaptive_space, m.adaptive_pixel_size = True, "PIXEL", px
    o.pass_index = DICED.index(o.name) + 1                    # so a rendered picture can be asked whether it is there (core/patches.py)
    return o


def relief(name, coll, grids, px, M=None, frame_=None):
    """A bounded patch of micropolygon relief: `grids` = [(points, material, uv or None, flip, mask or None)]; a material may be
    (first, second, cells of the second), so one unbroken sheet can wear both. Every sheet is a manifold: no loose points, no cells that meet in one corner only. Vertex attribute `diced` is 1 inside and falls to
    0 over the two outermost cells of every grid (and of every hole in it), and the shaders move nothing where it is 0 (core/mats.py bounded):
    seams stay shut and no other object wearing the material is displaced."""
    g, tap = Geo(), []
    if frame_ is not None:
        g.M = frame_
    for P, mat, uv, flip, mask in grids:
        P = np.asarray(P, float)
        a, b = P.shape[:2]
        ok = np.ones((a - 1, b - 1), bool) if mask is None else np.array(mask, bool)
        while True:                                           # two cells touching in one corner: fill in a third
            p_, q_, r_, s_ = ok[:-1, :-1], ok[1:, 1:], ok[1:, :-1], ok[:-1, 1:]
            i, j = np.nonzero(p_ & q_ & ~r_ & ~s_); u, w = np.nonzero(r_ & s_ & ~p_ & ~q_)
            if not len(i) and not len(u):
                break
            ok[i + 1, j] = True; ok[u, w] = True
        q = np.pad(ok, 1)                                     # a vertex counts as inside when all four cells round it do
        v = q[1:, 1:] & q[:-1, 1:] & q[1:, :-1] & q[:-1, :-1]
        e = np.pad(v, 1)
        w = v & e[2:, 1:-1] & e[:-2, 1:-1] & e[1:-1, 2:] & e[1:-1, :-2]
        two = mat if isinstance(mat, tuple) else None
        g.grid(P, two[0] if two else mat, uv=uv, flip=flip, mask=ok)
        n, k = int(ok.sum()), g.nv - a * b                    # leave out the points no cell uses
        fs = np.array(g.f[len(g.f) - n:]) - k
        used = np.zeros(a * b, bool); used[np.unique(fs)] = True
        at = np.cumsum(used) - 1 + k
        g.v[-1], g.nv, g.f[len(g.f) - n:] = g.v[-1][used], k + int(used.sum()), at[fs].tolist()
        if two:
            k = g.slot(two[1])
            g.m[len(g.m) - n:] = [k if second else m0 for m0, second in zip(g.m[len(g.m) - n:], np.asarray(two[2], bool)[ok])]      # grid() writes its cells row by row
        tap.append((.5 * v + .5 * w).ravel()[used])
    o = g.obj(name, coll, M)
    t = np.concatenate(tap).astype(np.float32)
    if len(t) != len(o.data.vertices):
        raise RuntimeError(f"{name}: relief lost vertices")
    o.data.attributes.new("diced", "FLOAT", "POINT").data.foreach_set("value", t)
    return micro(o, px)


def inst(me, name, coll, M, color=None):
    """Linked-mesh duplicate."""
    o = bpy.data.objects.new(name, me if isinstance(me, bpy.types.Mesh) else me.data)
    o.matrix_world = M
    if color:
        o.color = color
    coll.objects.link(o)
    return o


def key(o, path, frames, interp="BEZIER"):
    """Insert keyframes from [(frame, value)] and set interpolation."""
    for f, v in frames:
        setattr(o, path, v)
        o.keyframe_insert(path, frame=f)
    ad = o.animation_data
    for fc in fcurves(ad):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = interp
                if interp == "BEZIER":
                    k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            fc.update()


def fcurves(ad):
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for l in act.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
