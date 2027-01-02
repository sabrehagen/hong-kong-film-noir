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


def normals(v, f):
    """Smooth vertex normals, pointing out of the head."""
    n, q = np.zeros_like(v), np.array([(a[0], a[i], a[i + 1]) for a in f for i in range(1, len(a) - 1)])
    c = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])
    for i in range(3):
        np.add.at(n, q[:, i], c)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n * (1 if (n * (v - v.mean(0))).sum() > 0 else -1)


# what lies under the skin and the base mesh only hints at: (x, y, z) of its middle on the left half of the head, its half size along x, y and z, how proud it stands (m, negative: a hollow)
BONES = (((.046, .056, .088), (.018, .016, .010), .0027),      # cheekbone
         ((.044, .047, .056), (.016, .014, .015), -.0030),      # the hollow under it
         ((-.004, .058, .040), (.016, .016, .013), .0026),      # the corner of the jaw
         ((.034, .044, .020), (.026, .016, .0075), .0016),      # the edge of it, on its way to the chin
         ((.024, .038, .002), (.026, .018, .0080), -.0042),     # and the soft hollow behind that edge
         ((.079, .0, .012), (.014, .013, .010), .0014),         # the chin
         ((.074, .029, .134), (.014, .018, .0060), .0014),      # the ridge the brow sits on
         ((.052, .060, .138), (.018, .014, .017), -.0024),      # the temple
         # and the flesh on them, or a cheek seen from behind the ear is one flat board from there to the chin
         ((.018, .066, .095), (.022, .011, .0065), .0017),      # the arch that runs from the cheekbone back to the ear
         ((.016, .061, .062), (.015, .014, .017), .0019),       # the muscle he chews with, over the corner of the jaw
         ((.031, .056, .058), (.008, .014, .019), -.0016),      # its front edge
         ((.067, .035, .083), (.013, .012, .011), .0016),       # the cheek proper, under the eye
         ((.060, .037, .036), (.014, .012, .010), .0013),       # what hangs beside the mouth
         ((.003, .070, .078), (.006, .010, .022), -.0013))      # and the crease before the ear
CORDS = (((118, .052), (38, -.052), .17, .0034),                # sternomastoid, from behind the ear to the collar bone: bearing and height where it begins and ends, half its width (rad), how proud
         ((158, .050), (146, -.040), .20, .0022),               # the trapezius, one column either side of the nape
         ((180, .050), (180, -.006), .13, -.0026),              # and the furrow between the two
         ((180, -.014), (180, -.034), .20, .0030),              # the last bone of the neck, where the collar lies
         ((74, .030), (62, -.040), .26, -.0024))                # the hollow before the muscle
NECK = (-.026, 0.0)                                           # its axis


def sculpt(v, f, k=1.0):
    """The bones of a face and the cords of a neck, laid on the skin of a smooth head along its normals. A tube carries a mannequin's head; a neck has two muscles down its sides, a furrow behind and a jaw hanging over it."""
    n, d = normals(v, f), np.zeros(len(v))
    for (x, y, z), (a, b, c), h in BONES:
        for s in (1, -1) if y else (1,):
            d += h * np.exp(-((v[:, 0] - x) / a) ** 2 - ((v[:, 1] - s * y) / b) ** 2 - ((v[:, 2] - z) / c) ** 2)
    a, r = np.arctan2(v[:, 1] - NECK[1], v[:, 0] - NECK[0]), np.hypot(v[:, 0] - NECK[0], v[:, 1] - NECK[1])
    low = np.clip((.064 - v[:, 2]) / .022, 0, 1) * np.clip((.088 - r) / .016, 0, 1)      # only what belongs to the neck
    for (b0, z0), (b1, z1), w, h in CORDS:
        t = np.clip((z0 - v[:, 2]) / (z0 - z1), -.2, 1.2); b = np.radians(b0 + (b1 - b0) * np.clip(t, 0, 1)); on = np.clip((t + .2) / .2, 0, 1) * np.clip((1.2 - t) / .2, 0, 1)
        for s in (1, -1) if b0 < 180 else (1,):
            u = np.remainder(a - s * b + np.pi, 2 * np.pi) - np.pi
            d += h * low * on * np.exp(-(u / w) ** 2)
    return v + n * (k * d)[:, None]


def stout(v, k):
    """The same neck, `k` times as thick from under the jaw down, and with the slope of two shoulder muscles at its foot: the scans are of slight people, and a slight neck in the ring of a hood is a stalk."""
    o = v[:, :2] - NECK; r, b = np.hypot(*o.T), np.abs(np.arctan2(o[:, 1], o[:, 0]))
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    on = ease((.066 - v[:, 2]) / .040) * ease((.092 - r) / .020)      # nothing of the jaw
    wing = .0075 * ease((.024 - v[:, 2]) / .046) * np.exp(-((b - 1.75) / .62) ** 2)
    v = v.copy(); v[:, :2] = NECK + o * (1 + on * ((k - 1) + wing / np.maximum(r, 1e-6)))[:, None]
    return v


def hollowed(v, deep):
    """The line of a nape: under the back of the skull it goes in (`deep`, m, at its deepest), and from there out again to the last bone of the neck, where the collar lies. The scan runs from the one to the other in a straight post."""
    o = v[:, :2] - NECK; r, b = np.hypot(*o.T), np.abs(np.arctan2(o[:, 1], o[:, 0]))
    on = np.exp(-((v[:, 2] - .008) / np.where(v[:, 2] > .008, .026, .024)) ** 2) * np.clip((b - 1.55) / .95, 0, 1) ** 1.5 * np.clip((.094 - r) / .014, 0, 1)
    v = v.copy(); v[:, :2] = NECK + o * (1 - deep * on / np.maximum(r, 1e-6))[:, None]
    return v


if __name__ == "__main__":
    for m in ({"asian-male-young": 1}, {"asian-female-young": 1}):
        (v, f, u), (e, ef, eu) = head(m)
        print(m, len(v), len(f), v.min(0).round(3), v.max(0).round(3), "eyes", len(e), e.min(0).round(3), e.max(0).round(3))
