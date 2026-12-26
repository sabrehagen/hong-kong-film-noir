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
JOINTS = tuple(f"joint-{s}-{j}" for s in "lr" for j in ("shoulder", "elbow", "hand", "upper-leg", "knee", "ankle")) + ("joint-pelvis",)
_c = {}


def vendor():
    os.makedirs(LOCAL, exist_ok=True)
    for k, v in FILES.items():
        if not os.path.exists(f"{LOCAL}/{k}"):
            shutil.copyfile(f"{SRC}/{v}", f"{LOCAL}/{k}.tmp")
            os.replace(f"{LOCAL}/{k}.tmp", f"{LOCAL}/{k}")


SKINS = ("young_asian_male", "young_asian_female", "middleage_asian_male", "middleage_asian_female", "old_asian_male")
CROP = (.6250, .1740, 1.0, .8640)                             # the head's patch of the body scan (u0, v0, u1, v1 from the bottom left); nothing else is kept


def skin(name):
    """Photographic head texture (MakeHuman system assets, CC0), cut down to the head alone. Returns its path."""
    dst = f"{LOCAL}/skin_{name}.png"
    if not os.path.exists(dst):
        import OpenImageIO as oiio
        d = f"{paths.ROOT}/assets/cc0_r12/makehuman/makehuman_system_assets/skins/{name}"
        b = oiio.ImageBuf(f"{d}/{next(f for f in sorted(os.listdir(d)) if f.endswith('.png'))}")
        w, h = b.spec().width, b.spec().height
        c = oiio.ImageBufAlgo.cut(b, oiio.ROI(round(CROP[0] * w), round(CROP[2] * w), round((1 - CROP[3]) * h), round((1 - CROP[1]) * h), 0, 1, 0, 3))
        if not c.write(dst + ".tmp.png"):
            raise IOError(oiio.geterror())
        os.replace(dst + ".tmp.png", dst)
    return dst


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


if __name__ == "__main__":
    for m in ({"asian-male-young": 1}, {"asian-female-young": 1}):
        (v, f, u), (e, ef, eu) = head(m)
        print(m, len(v), len(f), v.min(0).round(3), v.max(0).round(3), "eyes", len(e), e.min(0).round(3), e.max(0).round(3))
