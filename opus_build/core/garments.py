"""Real clothes: MakeHuman community garments (CC0), fitted in plain numpy to the same body the heads come from.

A garment is an .obj plus an .mhclo that ties each of its vertices to three body vertices with weights and an offset. `fitted` puts it on
the hm08 base mesh with the figure's own morphs applied, before anything is cropped or posed; the body itself is only ever used as a tape
measure and never published. UVs stay per corner, subdivision keeps them. Metres, facing +X, chin near z = 0 (core/heads.py).
"""
import math, os
import bpy
import numpy as np
from . import heads, paths

PACK = paths.ROOT + "/assets/cc0_r12/makehuman/makehuman_system_assets/clothes"
_c = {}


def parse(name):
    """(bindings I, weights, offsets, scale rows, faces, uv faces) of one garment, checked against its own mesh."""
    if ("p", name) in _c:
        return _c["p", name]
    d = f"{PACK}/{name}"
    I, w, o, sc, on = [], [], [], {}, False
    with open(f"{d}/{name}.mhclo") as f:
        for l in f:
            p = l.split()
            if not p or p[0].startswith("#"):
                continue
            if p[0] == "verts":
                on = True
            elif p[0] in ("x_scale", "y_scale", "z_scale"):
                sc[p[0]] = int(p[1]), int(p[2]), float(p[3])
            elif p[0] == "basemesh" and p[1] != "hm08":
                raise ValueError(f"{name}: made for {p[1]}")
            elif on and p[0].lstrip("-").isdigit():
                if len(p) == 1:
                    I.append([int(p[0])] * 3); w.append((1.0, 0.0, 0.0)); o.append((0.0, 0.0, 0.0))
                elif len(p) == 9:
                    I.append([int(q) for q in p[:3]]); w.append([float(q) for q in p[3:6]]); o.append([float(q) for q in p[6:]])
                else:
                    raise ValueError(f"{name}: binding with {len(p)} fields")
            elif on:
                break
    n, uv, F, U = 0, [], [], []
    with open(f"{d}/{name}.obj") as f:
        for l in f:
            p = l.split()
            if not p:
                continue
            if p[0] == "v":
                n += 1
            elif p[0] == "vt":
                uv.append([float(q) for q in p[1:3]])
            elif p[0] == "f":
                c = [q.split("/") for q in p[1:]]
                F.append([int(q[0]) - 1 for q in c]); U.append([int(q[1]) - 1 for q in c])
    I, w = np.array(I), np.array(w, float)
    if len(I) != n or np.abs(w.sum(1) - 1).max() > .003 or I.min() < 0:
        raise ValueError(f"{name}: {len(I)} bindings for {n} vertices, weights off by {np.abs(w.sum(1) - 1).max():.4f}")
    uv = np.array(uv)
    _c["p", name] = I, w, np.array(o, float), sc, F, [uv[q] for q in U]
    return _c["p", name]


def fitted(name, mix):
    """The garment on this body, standing in the base pose: vertices, faces, uv per corner, and the body's joints in the same space."""
    k = name, tuple(sorted(mix.items()))
    if k in _c:
        return _c[k]
    I, w, o, sc, F, U = parse(name)
    B = heads.base()[0] + sum(a * heads.target(t) for t, a in mix.items())      # decimetres, y up
    size = np.ones(3)
    for i, a in enumerate(("x_scale", "y_scale", "z_scale")):
        p, q, ref = sc[a]
        size[i] = abs(B[p, i] - B[q, i]) / ref
    P = np.einsum("ij,ijk->ik", w, B[I]) + o * size
    if not np.isfinite(P).all():
        raise ValueError(f"{name}: does not fit")
    turn = lambda a: np.stack([a[:, 2], a[:, 0], a[:, 1]], 1) * .1
    body, G = heads.head(mix, whole=True)
    s = body[0] - turn(B[:1])[0]                              # the same shift that puts the eyes where heads.head() has them
    J = {n[6:]: body[np.unique([c[0] for f in G[n] for c in f])].mean(0) for n in G if n.startswith("joint-")}
    _c[k] = turn(P) + s, F, U, J
    return _c[k]


def pieces(F, n):
    """Label of the connected piece each vertex belongs to, 0 = the largest."""
    par = np.arange(n)
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for f in F:
        for b in f[1:]:
            par[find(f[0])] = find(b)
    r = np.array([find(i) for i in range(n)])
    ids, cnt = np.unique(r, return_counts=True)
    order = {k: i for i, k in enumerate(ids[np.argsort(-cnt)])}
    return np.array([order[k] for k in r])


def pick(V, F, U, keep):
    """Faces whose corners are all in `keep`, renumbered."""
    f = [i for i, q in enumerate(F) if all(keep[j] for j in q)]
    ids = np.unique(np.concatenate([F[i] for i in f])); at = np.full(len(V), -1); at[ids] = np.arange(len(ids))
    return V[ids], [tuple(int(at[j]) for j in F[i]) for i in f], [U[i] for i in f]


def smooth(V, F, U, levels=2):
    """Catmull-Clark with the UVs carried along corner by corner."""
    me = bpy.data.meshes.new("cage")
    me.from_pydata(V.tolist(), [], F)
    me.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.concatenate(U).astype(np.float32).ravel())
    o = bpy.data.objects.new("cage", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("Subdivision", "SUBSURF")
    md.levels = md.render_levels = levels
    md.uv_smooth, md.boundary_smooth = "PRESERVE_BOUNDARIES", "PRESERVE_CORNERS"
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh()
    a = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", a)
    u = np.empty(len(m.loops) * 2, np.float32); m.uv_layers[0].uv.foreach_get("vector", u); u = u.reshape(-1, 2)
    f, k, out = [], 0, []
    for p in m.polygons:
        f.append(tuple(p.vertices)); out.append(u[k:k + len(f[-1])]); k += len(f[-1])
    ev.to_mesh_clear()
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return a.reshape(-1, 3).astype(float), f, out


def rims(F):
    """Boundary loops of a mesh, longest first."""
    e = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            e[a, b] = 1
    nxt = {a: b for a, b in e if (b, a) not in e}
    out = []
    while nxt:
        a, _ = next(iter(nxt.items())); l = [a]
        while l[-1] in nxt:
            b = nxt.pop(l[-1])
            if b == a:
                break
            l.append(b)
        out.append(l)
    return sorted(out, key=len, reverse=True)


def leg(side, mix, name="male_casualsuit01", levels=2, top=.99):
    """One trouser leg taken off the body and hung straight: x forward, y left of the leg's own axis, z from the hem (0) over the knee (.5)
    to the hip joint (1). side +1 is the wearer's left. The folds are the ones its maker modelled."""
    k = "leg", side, tuple(sorted(mix.items())), name, levels, top
    if k in _c:
        return _c[k]
    V, F, U, J = fitted(name, mix)
    s = "l" if side > 0 else "r"
    hip, knee, ank = J[f"{s}-upper-leg"], J[f"{s}-knee"], J[f"{s}-ankle"]
    if name == "male_casualsuit05":
        lab = pieces(F, len(V)); low = [i for i in range(lab.max() + 1) if V[lab == i, 2].min() < knee[2]]
        V, F, U = pick(V, F, U, np.isin(lab, low))
    V, F, U = pick(V, F, U, (V[:, 2] < hip[2] + .06) & (V[:, 1] * side > -.004) & (np.abs(V[:, 1]) < .30) & (V[:, 2] < hip[2] + .02 + 0 * V[:, 2]))
    V, F, U = smooth(V, F, U, levels)
    z0 = V[:, 2].min()
    ax = np.stack([np.interp(V[:, 2], (ank[2], knee[2], hip[2]), (ank[i], knee[i], hip[i])) for i in (0, 1)], 1)
    h = np.interp(V[:, 2], (z0, knee[2], hip[2]), (0, .5, 1.0), right=None)
    out = np.column_stack([V[:, :2] - ax, h])
    V, F, U = pick(out, F, U, h <= top)
    _c[k] = V, F, U
    return _c[k]


def arms(V, J, upper, fore):
    """Bend a garment at shoulder and elbow: directions of upper arm and forearm, left then right. Returns the vertices, how much each
    belongs to an arm, and the two cuff centres."""
    unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))

    def turn(a, b):
        v, c = np.cross(a, b), float(a @ b)
        K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
        return np.eye(3) + K + K @ K / (1 + c)
    Q, W, cuffs = V.copy(), np.zeros(len(V)), []
    for s, sg, u_, f_ in (("l", 1, upper[0], fore[0]), ("r", -1, upper[1], fore[1])):
        S, E, H = (J[f"{s}-{j}"] for j in ("shoulder", "elbow", "hand"))
        d1, L1, d2, L2 = unit(E - S), np.linalg.norm(E - S), unit(H - E), np.linalg.norm(H - E)
        t1, t2 = (V - S) @ d1 / L1, (V - E) @ d2 / L2
        r1 = np.linalg.norm(V - S - np.clip(t1, 0, 1)[:, None] * d1 * L1, axis=1)
        r2 = np.linalg.norm(V - E - np.clip(t2, 0, 1.3)[:, None] * d2 * L2, axis=1)
        arm = (V[:, 1] * sg > .10) & (np.minimum(r1, r2) < .125)
        w1, w2 = np.where(arm, ramp(t1, -.18, .36), 0), np.where(arm & (t1 > .6), ramp(t2, -.22, .22), 0)
        R1 = turn(d1, unit(u_)); A = (V - S) @ R1.T + S
        E1 = R1 @ (E - S) + S
        R2 = turn(R1 @ d2, unit(f_)); C = (A - E1) @ R2.T + E1
        Q = Q + w1[:, None] * (A - V)
        Q = Q + w2[:, None] * (C - A)
        W = np.maximum(W, w1)
        far = arm & (t2 > .80)
        cuffs.append(Q[far].mean(0) if far.any() else E1 + unit(f_) * L2 * .9)
    return Q, W, cuffs


def coat(mix, upper, fore, drop=.26, levels=2):
    """The field jacket, let down `drop` metres into a raincoat, arms posed. Returns {"coat" | "shirt": (V, F, UV)} and the cuff centres."""
    V, F, U, J = fitted("male_casualsuit05", mix)
    lab, knee = pieces(F, len(V)), J["l-knee"][2]
    Q, W, cuffs = arms(V, J, upper, fore)
    waist = J["pelvis"][2] + .10
    low = np.clip((waist - Q[:, 2]) / max(waist - V[lab == 0, 2].min(), 1e-6), 0, 1) * (1 - np.clip(W * 4, 0, 1))
    Q[:, 2] -= drop * low ** 1.1
    a = np.arctan2(Q[:, 1], Q[:, 0])
    flare = 1 + .16 * low + .030 * low * np.sin(7 * a + 1.3) + .018 * low * np.sin(12 * a)
    Q[:, 0] = (Q[:, 0] - J["pelvis"][0]) * flare + J["pelvis"][0]; Q[:, 1] *= flare
    out = {}
    for tag, sel in (("coat", lab == 0), ("shirt", np.isin(lab, [i for i in range(1, lab.max() + 1) if V[lab == i, 2].min() > knee]))):
        if sel.any():
            out[tag] = smooth(*pick(Q, F, U, sel), levels)
    return out, cuffs, J


def files():
    return [f"{PACK}/{n}/{f}" for n in ("male_casualsuit01", "male_casualsuit05") for f in sorted(os.listdir(f"{PACK}/{n}")) if f.endswith((".obj", ".mhclo", ".png"))]
