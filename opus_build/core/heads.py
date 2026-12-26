"""Street heads cut from the CC0 MakeHuman base mesh (MPFB extension data).

Only the head and neck are kept: everything below the collar, hands and arms
included, is discarded before a single vertex reaches Blender. Units metres,
facing +X, chin near z=0 like the old sculpted head.
"""
import gzip, os, shutil
import numpy as np
from . import paths

SRC = next((p for p in (os.path.expanduser(f"~/.config/blender/{v}/extensions/user_default/mpfb/data") for v in ("5.3", "5.2")) if os.path.isdir(p)), "")      # only needed once: the files used are vendored into LOCAL
LOCAL = paths.ROOT + "/assets/mpfb"
FILES = {"base.obj": "3dobjs/base.obj", **{f"{t}.target.gz": f"targets/macrodetails/{t}.target.gz" for t in ("asian-male-young", "asian-female-young", "asian-male-old", "asian-female-old")}}
JOINTS = tuple(f"joint-{s}-{j}" for s in "lr" for j in ("shoulder", "elbow", "hand"))
_c = {}


def vendor():
    os.makedirs(LOCAL, exist_ok=True)
    for k, v in FILES.items():
        if not os.path.exists(f"{LOCAL}/{k}"):
            shutil.copyfile(f"{SRC}/{v}", f"{LOCAL}/{k}.tmp")
            os.replace(f"{LOCAL}/{k}.tmp", f"{LOCAL}/{k}")


def base():
    if "base" not in _c:
        vendor()
        V, UV, F, g = [], [], {}, None
        for l in open(f"{LOCAL}/base.obj"):
            p = l.split()
            if not p:
                continue
            if p[0] == "v":
                V.append([float(x) for x in p[1:4]])
            elif p[0] == "vt":
                UV.append([float(x) for x in p[1:3]])
            elif p[0] == "g":
                g = p[1]
            elif p[0] == "f" and (g in ("body", "helper-l-eye", "helper-r-eye") or g in JOINTS):
                F.setdefault(g, []).append([[int(q) - 1 for q in c.split("/")[:2]] for c in p[1:]])
        _c["base"] = np.array(V), np.array(UV), F
    return _c["base"]


def target(name):
    if name not in _c:
        V = base()[0]
        d = np.zeros_like(V)
        with gzip.open(f"{LOCAL}/{name}.target.gz", "rt") as f:
            for l in f:
                p = l.split()
                if len(p) == 4 and p[0].isdigit():
                    d[int(p[0])] = [float(x) for x in p[1:]]
        _c[name] = d
    return _c[name]


def head(mix, collar=-.045, whole=False):
    """mix: {target: weight}. Returns skin (verts, faces, uvs) and eyes (verts, faces, uvs)."""
    V, UV, F = base()
    P = V + sum(w * target(t) for t, w in mix.items())
    P = np.stack([P[:, 2], P[:, 0], P[:, 1]], 1) * .1          # MakeHuman: y up, z forward, decimetres
    eye = np.unique([c[0] for f in F["helper-l-eye"] + F["helper-r-eye"] for c in f])
    ctr = P[eye].mean(0)
    P = P - np.array((ctr[0] - .066, 0, ctr[2] - .112))       # eyes 11 cm above the chin line
    if whole:
        return P, F

    def cut(fs, keep):
        fs = [f for f in fs if keep is None or all(P[c[0], 2] > keep and abs(P[c[0], 1]) < .098 for c in f)]
        ids = sorted({c[0] for f in fs for c in f})
        at = {v: i for i, v in enumerate(ids)}
        return P[ids], [tuple(at[c[0]] for c in f) for f in fs], [[tuple(UV[c[1]]) for c in f] for f in fs]
    return cut(F["body"], collar), cut(F["helper-l-eye"] + F["helper-r-eye"], None)


def garment(mix, upper, fore, cuff=.70, hem=-.62):
    """A long-sleeved top cut from the body mesh and posed at shoulder and elbow: directions of the upper arm and forearm
    for the left side (+Y), one pair per side. Sleeves stop at `cuff` of the forearm: no wrist, no hand is ever kept.
    Returns verts and quads, still skin tight, plus the two cuff rings' centres."""
    P, F = head(mix, whole=True)
    ctr = lambda n: P[np.unique([c[0] for f in F[n] for c in f])].mean(0)
    unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
    ramp = lambda t, a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))

    def turn(a, b):                                           # shortest rotation taking a to b
        v, c = np.cross(a, b), float(a @ b)
        K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0)))
        return np.eye(3) + K + K @ K / (1 + c)
    Q, keep, cuffs = P.copy(), (P[:, 2] > hem) & ((P[:, 2] < -.056) | (np.hypot(P[:, 0] + .010, P[:, 1]) > .076) & (P[:, 2] < -.005)), []
    for s, sg, u_, f_ in (("l", 1, upper[0], fore[0]), ("r", -1, upper[1], fore[1])):
        S, E, H = (ctr(f"joint-{s}-{j}") for j in ("shoulder", "elbow", "hand"))
        d1, L1, d2, L2 = unit(E - S), np.linalg.norm(E - S), unit(H - E), np.linalg.norm(H - E)
        t1, t2 = (P - S) @ d1 / L1, (P - E) @ d2 / L2
        r1 = np.linalg.norm(P - S - np.clip(t1, 0, 1)[:, None] * d1 * L1, axis=1)
        r2 = np.linalg.norm(P - E - np.clip(t2, 0, 1.3)[:, None] * d2 * L2, axis=1)
        arm = (P[:, 1] * sg > .10) & (np.minimum(r1, r2) < .105) & (P[:, 2] > hem + .1)
        w1 = np.where(arm, ramp(t1, -.12, .34), 0)
        w2 = np.where(arm & (t1 > .6), ramp(t2, -.20, .20), 0)
        R1 = turn(d1, unit(u_)); A = (P - S) @ R1.T + S
        E1 = R1 @ (E - S) + S
        R2 = turn(R1 @ d2, unit(f_)); C = (A - E1) @ R2.T + E1
        Q = Q + w1[:, None] * (A - P)
        Q = Q + w2[:, None] * (C - A)
        keep &= ~((t2 > cuff) & (P[:, 1] * sg > .2))
        cuffs.append(E1 + unit(f_) * L2 * cuff)
    fs = [[c[0] for c in f] for f in F["body"] if all(keep[c[0]] for c in f)]
    ids = sorted({i for f in fs for i in f}); at = {v: i for i, v in enumerate(ids)}
    return Q[ids], [tuple(at[i] for i in f) for f in fs], cuffs


if __name__ == "__main__":
    for m in ({"asian-male-young": 1}, {"asian-female-young": 1}):
        (v, f, u), (e, ef, eu) = head(m)
        print(m, len(v), len(f), v.min(0).round(3), v.max(0).round(3), "eyes", len(e), e.min(0).round(3), e.max(0).round(3))
