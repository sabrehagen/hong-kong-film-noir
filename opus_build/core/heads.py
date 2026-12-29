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


def _blur(a, ax, r=7):
    c = np.cumsum(np.insert(np.pad(a, [(r, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge").astype(np.float64), 0, 0, axis=ax), axis=ax)
    n = a.shape[ax]
    return ((np.take(c, np.arange(n) + 2 * r + 1, ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)).astype(np.float32)


def hand_skin(name="old_asian_male"):
    """The head, the neck and the two hands with their wrists out of the photographed body (MakeHuman system assets, CC0) in the body's own UV layout; every other pixel is one flat skin tone. Returns its path."""
    dst = f"{LOCAL}/skin_driver.png"
    if not os.path.exists(dst):
        import OpenImageIO as oiio
        from core import garments
        from modules.people import MIX
        from modules.taxi import Pate, WHO
        v, G = head(MIX[WHO], whole=True); uv = np.asarray(base()[1]); J = garments.fitted("male_casualsuit01", MIX[WHO])[3]
        d = f"{paths.ROOT}/assets/cc0_r12/makehuman/makehuman_system_assets/skins/{name}"
        b = oiio.ImageBuf(f"{d}/{next(f for f in sorted(os.listdir(d)) if f.endswith('.png'))}").get_pixels(oiio.FLOAT)[..., :3]
        h, w = b.shape[:2]
        keep = np.zeros((h, w), np.float32)
        def part(q):
            p = v[[c[0] for c in q]].mean(0)
            s = "l" if p[1] > 0 else "r"; E, W = J[f"{s}-elbow"], J[f"{s}-hand"]; t = (p - E) @ (W - E) / ((W - E) @ (W - E))
            arm = t > .66 and np.linalg.norm(p - E - np.clip(t, 0, 1.8) * (W - E)) < .115
            w_ = uv[[c[1] for c in q]].mean(0)
            return arm or (abs(p[1]) < .100 and -.050 < p[2]) or (abs(p[1]) < .085 and -.115 < p[2] < .06 and w_[0] < .60 and w_[1] > .78)
        for q in G["body"]:
            if part(q):
                P = uv[[c[1] for c in q]] * (w, -h) + (0, h)
                x0, y0 = np.maximum(np.floor(P.min(0)).astype(int) - 7, 0); x1, y1 = np.minimum(np.ceil(P.max(0)).astype(int) + 8, (w, h))
                keep[y0:y1, x0:x1] = 1                       # quads are a few pixels across: their boxes with a margin are the mask
        tone = np.median(b[keep > 0], 0)
        o = np.where(keep[..., None] > 0, b, tone)
        # the scalp is dyed under his hair, coming on over a finger's breadth from the hairline: no ground of another colour shows between the hairs at the temples
        pate, dye = Pate(MIX[WHO]), np.zeros((h, w), np.float32)
        (v_, f_, u_), _ = head(MIX[WHO])
        for q, t in zip(f_, u_):
            P = np.array(t) * (w, -h) + (0, h); c = v_[list(q)].mean(0)
            if abs(c[1]) < .0790 and c[2] > .06:
                x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int) + 1
                dye[y0:y1, x0:x1] = np.maximum(dye[y0:y1, x0:x1], np.clip((pate.inside(c)[0] + .001) / .011, 0, 1))
        for _ in range(3):
            for ax in (0, 1):
                dye = _blur(dye, ax)
        o = o * (1 - dye[..., None] * (.84, .86, .87))
        im = oiio.ImageBuf(oiio.ImageSpec(w, h, 3, "uint8")); im.set_pixels(oiio.ROI(0, w, 0, h, 0, 1, 0, 3), o.astype(np.float32))
        if not im.write(dst + ".tmp.png"):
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
