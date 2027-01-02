"""Pedestrians, customers and vendors. Rain ponchos drape over everything from shoulder to shin; the hawkers wear long
sleeves and stand with their arms behind their backs. No hand or bare skin below the neck is modelled at all."""
import math, os, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import cloth, garments, heads, world as W
from core.geo import Geo, T, Rx, Ry, Rz, S, fcurves, inst, key
from core.mats import M


def hairline(a, style):
    """Lower edge of the hair (unit sphere height) at angle a from the nose."""
    t = abs((a + math.pi) % (2 * math.pi) - math.pi) / math.pi
    lo = {"short": -.55, "bob": -.80, "long": -1.25, "crop": -.36}[style]
    f = lambda x, p, q: max(0, min(1, (x - p) / (q - p))) ** 2 * (3 - 2 * max(0, min(1, (x - p) / (q - p))))
    if style == "crop":                                       # a barber's cut follows the stubble in the photographed scalps: up a little to the corners of the brow, then down over the temples to the sideburns in one long curve, and round behind the ears; nowhere level
        d = t * 180
        return .600 + .050 * f(d, 6, 40) + .060 * math.exp(-((d - 33) / 10) ** 2) - .570 * f(d, 46, 86) + (lo - .080) * f(d, 86, 110) + (.010 * math.sin(3 * a + .9) + .007 * math.sin(8 * a + 2.1)) * (1 - f(d, 66, 90))
    side = {"short": .02}.get(style, lo * .75)
    return .50 + (side - .50) * f(t, .27, .37) + (lo - side) * f(t, .47, .60)


MIX = ({"asian-male-young": .9}, {"asian-female-young": 1.0}, {"asian-male-old": .55, "asian-male-young": .45}, {"asian-female-old": .5, "asian-female-young": .5},
       {"asian-male-young": .5, "asian-female-young": .5}, {"asian-male-old": .85})


def head_frame(z, tilt=0.0, turn=0.0, lean=0.0):
    return T(.004, 0, z) @ Rz(turn) @ Ry(tilt) @ Rx(lean)


SKIN_OF = (0, 1, 2, 3, 1, 4)                                 # which photographed face each of MIX wears


BROAD = .0065                                                # how much more room (m) the collar and the thrown-back hood of a thick-necked man leave round it
_neck = {}
NAPE, THROAT = ((.815, .800), (.030, .045)), ((.925, .500), (.018, .060))      # plain skin in the photographed head (core/heads.py CROP, from its bottom left): middle and half size of a patch behind, and of one in front


def own_neck(who, v, f, uv):
    """The corners of a head's faces in the photograph. From the collar bones up to the nape the scan's skin belongs to another piece of the body's own layout, which core/heads.py does not keep: there the picture began again from the
    other side and every bare neck wore a patchwork of lips, stubble and lettering. These faces take plain skin, the nape's behind and the throat's in front, folded back and forth so that it has no seam."""
    if who not in _neck:
        par = {}
        def root(a):
            while par.setdefault(a, a) != a:
                par[a] = par[par[a]]; a = par[a]
            return a
        for q in uv:
            for c in q[1:]:
                par[root(c)] = root(q[0])
        own = [root(q[0]) for q in uv]; face = max(set(own), key=own.count)
        fold = lambda x: abs((x + 1) % 4 - 2) - 1             # -1..1..-1
        (u0, v0, u1, v1), out = heads.CROP, []
        for q, c, o in zip(f, uv, own):
            if o == face:
                out.append(c); continue
            (cx, cy), (hx, hy) = NAPE if np.mean([v[i][0] for i in q]) < -.020 else THROAT
            a0 = math.atan2(v[q[0]][1], v[q[0]][0] + .024)
            row = []
            for i in q:
                a = math.atan2(v[i][1], v[i][0] + .024); a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi
                row.append((u0 + (u1 - u0) * (cx + hx * fold(v[i][2] / .030)), v0 + (v1 - v0) * (cy + hy * fold(a / .80))))
            out.append(row)
        _neck[who] = out
    return _neck[who]


# a face as a lamp overhead finds it: (middle on the left half: x, y, z), (half size along x, y, z), how proud (m, negative: a hollow). The base head is as good as flat between its brow and its mouth, and core/heads.py only gives it its bones
LINES = (((.087, .0300, .1232), (.020, .0165, .0052), -.0036),      # between lid and brow: the eye lies under the edge of its socket
         ((.083, .0150, .1140), (.016, .0052, .0095), -.0036),      # its inner corner, beside the bridge of the nose
         ((.088, .0270, .1350), (.018, .0190, .0050), .0022),       # the edge itself
         ((.091, .0000, .1180), (.012, .0060, .0130), .0016),       # the bridge
         ((.081, .0290, .1010), (.016, .0120, .0030), .0010),       # the bag under the eye
         ((.081, .0250, .0955), (.016, .0140, .0036), -.0024),      # and the trough under that
         ((.088, .0185, .0665), (.016, .0036, .0065), -.0026),      # where the wing of the nose meets the cheek
         ((.081, .0225, .0590), (.016, .0036, .0070), -.0022),      # the line from there to the corner of the mouth
         ((.079, .0265, .0500), (.016, .0038, .0065), -.0015),
         ((.080, .0300, .0610), (.016, .0060, .0100), .0016),       # the cheek that hangs over it
         ((.083, .0245, .0435), (.014, .0045, .0040), -.0013),      # the corner of the mouth
         ((.090, .0000, .0345), (.014, .0130, .0036), -.0018))      # under the lower lip


def lined(v, f, k=1.0):
    """LINES laid on a head that is seen from near by, along its normals."""
    n, d = heads.normals(v, f), np.zeros(len(v))
    for (x, y, z), (a, b, c), h in LINES:
        for s_ in (1, -1) if y else (1,):
            d += h * np.exp(-((v[:, 0] - x) / a) ** 2 - ((v[:, 1] - s_ * y) / b) ** 2 - ((v[:, 2] - z) / c) ** 2)
    return v + n * (k * d)[:, None]


def head(g, z, hair="short", who=0, tilt=0.0, turn=0.0, lean=0.0, locks=True, neat=False, strands=None, damp=False, open_neck=0.0, neck=1.0, nape=0.0):
    """MakeHuman head facing +X, chin near height z, with a photographed face, brows, eyes and a hair cap. Returns the cap (head space).
    `strands` collects real hairs (arrays of points) for a Curves object instead of modelled locks. `damp`: the cap stops short of the forehead and
    only hairs, thinning out, make the hairline; what falls over the brow hangs in a few wet locks with skin between them. `neck`: how much thicker than the scan's. `nape`: how much further down (m) the hair goes behind, drawn together
    towards the middle of it and thinning out, and the neck under it hollows as a neck does below a skull."""
    m = head_frame(z, tilt, turn, lean)
    (v, f, uv), (ev, ef, _) = heads.head(MIX[who % len(MIX)])
    uv = own_neck(who % len(MIX), v, f, uv)
    hooded = locks is False and open_neck > 0
    bare = locks is True or strands is not None               # out in the rain with nothing on it, not under a hood and not behind a shop window
    if bare:                                                  # near enough to see the cage in the line of a cheek and a jaw: rounded off, and then what is under the skin comes through again
        v, f, uv = garments.smooth(v, f, uv, 1 if not damp else 2)
        v = heads.sculpt(v, f, 1.0 if strands is not None else .8)
        if strands is not None:                               # no two lived in alike: the old ones carry all of it
            v = lined(v, f, (.85, .55, 1.0, .80, .60, 1.15)[who % len(MIX)])
    skin_ = M(f"skin_{SKIN_OF[who % len(MIX)]}")
    if neck != 1:
        v = heads.stout(v, neck)
    if nape:
        v = heads.hollowed(v, .0095)
    if open_neck:                                             # inside a collar the neck goes straight down, as thick as `open_neck` (radius, m) by the time it gets there: what the scan has of the shoulders would stand out through the film
        o_ = v[:, :2] - (-.024, 0); l_ = np.hypot(*o_.T)
        if damp or neat or hooded:
            k_ = np.clip((.016 - v[:, 2]) / .040, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); room = open_neck
        else:                                                 # a hood lies round this one: it spreads towards the shoulders as a neck does, and only inside the roll of the hood it is held in
            k_ = 1.0; room = np.interp(v[:, 2], (-.045, -.030, -.018, -.006, .006, .020), (open_neck, open_neck + .0015, open_neck + .0060, open_neck + .0125, open_neck + .022, .2)) + BROAD * (neck > 1)
        fit = np.minimum(1, room / np.maximum(l_, 1e-6))
        if neck > 1:                                          # and it goes over into the slope of the shoulders without a corner
            x = (room - l_) / .0035; fit = (room - .0035 * np.logaddexp(0, x)) / np.maximum(l_, 1e-6); fit = np.minimum(1, np.where(x > 12, 1, fit))
        v = v.copy(); v[:, :2] = (-.024, 0) + o_ * (1 - k_ + k_ * fit)[:, None]
    if bare:                                                  # a neck bends: its foot stays with the shoulders, the skull goes where he looks, and nothing between them breaks
        k_ = np.clip((v[:, 2] + .045) / .070, 0, 1)[:, None]; k_ = k_ * k_ * (3 - 2 * k_); X_ = np.array(m)
        g.add((v @ X_[:3, :3].T + X_[:3, 3]) * k_ + (v + (.004, 0, z)) * (1 - k_), f, skin_, uv, True)
    else:
        g.add(v, f, skin_, uv, True, M=m)
    ec = np.array([ev[list(q)].mean(0) for q in ef])
    side = np.sign(ec[:, 1])
    pole = np.array([[ev[ev[:, 1] * s_ > 0].max(0)[0], np.mean(ev[ev[:, 1] * s_ > 0][:, 1]), np.mean(ev[ev[:, 1] * s_ > 0][:, 2])] for s_ in side])
    iris = np.linalg.norm(ec - pole, axis=1) < .0078
    for mk, mt in ((~iris, "eye_white"), (iris, "iris")):
        g.add(ev, [q for q, k in zip(ef, mk) if k], M(mt), None, True, M=m)
    for s in (-1, 1):                                        # brows laid on the skin
        P = []
        for t in np.linspace(0, 1, 9):
            y, zb = s * (.0145 + .0345 * t), .1335 + .0055 * math.sin(math.pi * (.15 + .7 * t)) - .004 * t
            near = v[np.argsort(np.abs(v[:, 1] - y) + np.abs(v[:, 2] - zb) + 9 * (v[:, 0] < .03))[:4]]
            P.append((near[:, 0].mean() - .0008, y, zb))
        g.tube([(p[0] - .0011, *p[1:]) for p in P] if strands is not None or hooded else P, [(.0009 + .0014 * math.sin(math.pi * min(1, .2 + .8 * t))) * (.62 if strands is not None or hooded else 1) for t in np.linspace(0, 1, 9)], M("hair"), 6, M=m)
        if strands is not None:                               # and hair by hair on whoever is near: upright at the root, swept outward
            rb = np.random.default_rng(who * 5 + s + 2); n_ = 230; t = rb.random(n_) ** .85; P = np.array(P)
            o = np.stack([np.interp(t, np.linspace(0, 1, 9), P[:, i]) for i in range(3)], 1); o[:, 2] += rb.normal(0, .0013, n_) * (1.15 - .6 * t); o[:, 0] += .0004
            d_ = np.stack([-.10 - .55 * t, s * (.35 + .75 * t), .95 - 1.05 * t + rb.normal(0, .16, n_)], 1); d_ /= np.linalg.norm(d_, axis=1, keepdims=True)
            q = np.linspace(0, 1, 14)[None, :, None]; X_ = np.array(m); q = o[:, None] + d_[:, None] * q * rb.uniform(.0045, .0085, (n_, 1, 1)) + np.array((.0016, 0, -.0010)) * np.sin(np.pi * q * .8)
            strands.append(q @ X_[:3, :3].T + X_[:3, 3])
    H = []
    c0 = np.array((-.010, 0, .104))                          # the cap rides on the real skull, never inside it
    sk = v[(v[:, 2] > .035) & ((np.abs(v[:, 1]) < .079) | (v[:, 2] > .150))] - c0
    rs = np.linalg.norm(sk, axis=1)
    us = sk / rs[:, None]
    nu = 44
    for i in range(nu + 1):
        a = 2 * math.pi * i / nu
        lim = hairline(a, hair) + .035 * math.sin(a * 31) * math.sin(a * 7 + 1)      # uneven wet ends
        if bare and hair in ("short", "crop"):                # and at the nape a finger's breadth more, for its longest tips: wet hair reaches for the collar
            lim -= {"short": .235, "crop": .120}[hair] * (1 - float(brow_side(a))) * (.45 + .55 * max(0, -math.cos(a)))
            if hair == "crop":                                # and before the ears it runs down into a sideburn, one a little longer than the other
                lim -= (.20 if a < math.pi else .16) * (1.45 if damp else 1) * math.exp(-((math.degrees(min(a, 2 * math.pi - a)) - 79) / 9.5) ** 2)
            if nape:                                          # no barber leaves it level: lowest beside the middle of the neck, and from there up to the backs of the ears in two long curves
                b_ = abs(abs(a - math.pi) - .13); lim -= nape / .126 * math.exp(-(b_ / .64) ** 2) * (1 + .16 * math.sin(5 * a + who))
        row = []
        for j in range(16):
            q = 1 - (1 - lim) * j / 15
            r = math.sqrt(max(0, 1 - max(q, -.42) ** 2)) * (1 - .22 * max(0, (-.42 - q) / .83))      # below the jaw wet hair hangs in towards the neck
            k = ((1.045 if bare else 1.075) if hair != "crop" else 1.030) + .018 * math.sin(a * 9 + j * .7) + .014 * math.sin(a * 27) + .06 * max(0, -math.cos(a)) * (1 - abs(q)) * (hair not in ("short", "crop"))
            row.append((r * math.cos(a) * .101 * k - .010, r * math.sin(a) * .082 * k, .104 + max(q, -1) * .121 * 1.04 + (0 if q > -1 else (q + 1) * .13)))
        H.append(row)
    H = np.array(H) - c0
    rh = np.linalg.norm(H, axis=2)
    need = np.array([[rs[np.argsort(-(us @ (h / r)))[:6]].max() + (.0065 if hair != "crop" else .0030) for h, r in zip(a, b)] for a, b in zip(H, rh)])
    cap = H * (np.maximum(rh, need) / rh)[..., None]
    if bare:
        return rained_through(g, cap, c0, m, who, hair, neat, damp, strands, (v, f), nape, (.004, 0, z))
    if hooded:                                                # what the solver laid the hood over (`cap`) is a thick head of hair, and stays as it was. What is under it now lies flat to the skull, wet and pressed by the film, and the nape is free
        whole, cap = cap, nestled(H * (np.minimum(need + .0015, np.maximum(rh, need)) / rh)[..., None], c0, hair, (v, f))
    solid = cap
    if damp or hooded:                                                 # its edge over the forehead is drawn back under the hair, a finger's breadth and never in a straight line
        a = np.linspace(0, 2 * math.pi, nu + 1)
        q = np.arange(16)[None] / 15 * (15 - brow_side(a) * ((.0135 if damp else .0050) + .0020 * np.sin(a * 11 + who) + .0015 * np.sin(a * 23)) / row_step(cap))[:, None]
        j = np.minimum(q.astype(int), 14); f_ = (q - j)[..., None]; i = np.arange(nu + 1)[:, None]
        solid = cap[i, j] * (1 - f_) + cap[i, j + 1] * f_
    g.grid(solid * (.965 if strands is not None else 1.0) + c0, M("hair"), M=m)
    if hooded:                                                # what shows of it in the opening: wet ends over the forehead and the temples, no two as long
        F_ = feathered(cap, c0, who, "short", 7, (v, f), True, Locks(nu + 1, 16, who, "short")); a_ = np.abs(np.arctan2(F_[:, 0, 1], F_[:, 0, 0])); F_ = F_[a_ < 1.25]
        rf = np.random.default_rng(who + 95); F_ = F_[rf.permutation(len(F_))[:420]]; o_ = F_[:, :1]; F_ = o_ + (F_ - o_) * rf.uniform(1.1, 2.6, (len(F_), 1, 1)) * (1, 1, .9)
        q_ = skin_field((v, f), c0)(np.arctan2(F_[..., 1], F_[..., 0]), F_[..., 2]); l_ = np.hypot(F_[..., 0], F_[..., 1]); F_[..., :2] *= (np.maximum(l_ * 0 + q_ + .0008, np.minimum(l_, q_ + .0026)) / np.maximum(l_, 1e-6))[..., None]
        for q_, w_ in zip(F_, rf.choice((.00035, .0005, .0007, .0010), len(F_))):
            g.tube(q_ + c0, [w_, w_, w_, w_ * .9, w_ * .8, w_ * .55, w_ * .2], M("hair"), 4, M=m)
        return (whole + c0).reshape(-1, 3), np.concatenate([(cap + c0).reshape(-1, 3), v[(v[:, 2] > .030) & (v[:, 0] < .030)]])
    if strands is not None:
        strands.append(hairs(cap, c0, np.array(m), who, hair, neat, damp, (v, f)))
        return (cap + c0).reshape(-1, 3)
    rr = random.Random(who * 31 + 7)                         # rain-soaked locks lying over the cap, some escaping the hairline
    n_u, n_v = cap.shape[:2]
    lk = M("hair")
    for q in range(0 if not locks else locks if locks is not True else 760 if hair != "short" else 620):      # none under a hood
        i0, dr = rr.uniform(0, n_u - 1), rr.uniform(-2.2, 2.2)
        j0, j1 = rr.uniform(0, 5), n_v - 1 + rr.uniform(-3, .0)
        out_, ph = rr.choice((.0012, .003, .005, .008, .011)) * rr.uniform(.7, 1.2), rr.uniform(0, 6.28)
        if neat:                                              # cropped: lies close and stops at the hairline
            out_, j1 = out_ * .45, min(j1, n_v - 1.4)
        L = []
        for t in np.linspace(0, 1, 9):
            u, v_ = (i0 + dr * t * t + .35 * math.sin(4 * t + ph)) % (n_u - 1), j0 + (j1 - j0) * t
            a_, b_ = int(u), min(n_v - 2, int(v_))
            fu, fv = u - a_, v_ - b_
            p_ = (cap[a_, b_] * (1 - fu) + cap[a_ + 1, b_] * fu) * (1 - fv) + (cap[a_, b_ + 1] * (1 - fu) + cap[a_ + 1, b_ + 1] * fu) * fv
            L.append(p_ * (1 + out_ / np.linalg.norm(p_)) + c0)
        if rr.random() < .55 and not neat:                    # tip drips past the hem and clings to skin or collar
            d_ = L[-1] - L[-2]
            L += [L[-1] + d_ * .8 + np.array((0, 0, -.006)), L[-1] + d_ * 1.3 + np.array((0, 0, -.018))]
        w_ = rr.choice((.0005, .0007, .0010, .0014, .0020))
        g.tube(L, [w_ * (.55 + .45 * math.sin(math.pi * min(1, .15 + .8 * t))) * (1 - .75 * max(0, t - .7) / .3) for t in np.linspace(0, 1, len(L))], lk, 5, M=m)
    return (cap + c0).reshape(-1, 3)


def nestled(cap, c0, hair, skull):
    """Wet hair does not stand round a neck like the rim of a helmet: from the ears down it lies closer and closer, until at its hem it is on the skin. What hangs over the brow stays where it was."""
    from mathutils.bvhtree import BVHTree
    v, f = skull; v = v - c0
    keep = (np.abs(v[:, 1]) < .0785) | (v[:, 2] > .046)       # without the ears: hair falls behind them
    tree = BVHTree.FromPolygons(v.tolist(), [tuple(q) for q in f if keep[list(q)].all()])
    nu, nv = cap.shape[:2]; out = cap.copy()
    on, reach, by = {"crop": (.0022, .60, 1.0), "short": (.0030, .36, 1.0), "bob": (.0075, .45, .72), "long": (.0085, .42, .66)}[hair]
    for i in range(nu):
        a_ = 2 * math.pi * i / (nu - 1); s_ = 1 - float(brow_side(a_))
        if hair == "crop":                                    # cut short over the temples, it lies on them as it does behind the ears: only what hangs over the brow stands off
            s_ = max(s_, float(np.clip((abs((a_ + math.pi) % (2 * math.pi) - math.pi) - .72) / .34, 0, 1)) ** 1.5)
        for j in range(nv):
            t = min(1, max(0, (j / (nv - 1) - reach) / (1 - reach))); t = t * t * (3 - 2 * t) * s_ * by
            x, y, z_ = cap[i, j]; l = math.hypot(x, y)
            if t <= 0 or l < 1e-6:
                continue
            u = Vector((x / l, y / l, 0)); h = tree.ray_cast(Vector((0, 0, max(z_, -.140))) + u * .3, -u, .3)
            r = .3 - h[3] if h[0] else .054                   # below the scan there is only the collar
            out[i, j, :2] *= (l * (1 - t) + min(l, r + on) * t) / l
    for _ in range(2):
        out[:, 6:-1] = .5 * out[:, 6:-1] + .25 * (out[:, 5:-2] + out[:, 7:])
        q = out[:-1]; out[:-1, 4:] = (.5 * q + .25 * (np.roll(q, 1, 0) + np.roll(q, -1, 0)))[:, 4:]; out[-1] = out[0]
    return out


class Locks:
    """Rain gathers a head of hair into strings: some thirty of them round the head, each with a width, a lift and an end of its own. `rise`: how far a point of the cap stands out for lying on the back of one, or sinks in the gap between
    two; `end`: where, in rows of the cap, a hair that lies there stops. They come to points, no two at one height."""
    def __init__(self, nu, nv, who, hair):
        r = np.random.default_rng(who * 13 + 41)
        n = {"crop": 46, "short": 31, "bob": 27, "long": 25}[hair]
        w = r.uniform(.45, 1.55, n)
        self.e, self.nu, self.nv, self.n, self.hair = np.r_[0, np.cumsum(w)] / w.sum(), nu, nv, n, hair
        self.lift, self.cut, self.ph = r.uniform(-.35, 1.0, n), r.uniform(0, 1, n) ** 1.5, r.uniform(0, 6.28, 3)

    def at(self, u, v):
        """Which one, and how far from its middle (-1..1)."""
        t = np.asarray(v, float) / (self.nv - 1); x = np.asarray(u, float) / (self.nu - 1)
        x = (x + .012 * np.sin(5 * t + self.ph[0]) * t + .008 * np.sin(2 * np.pi * 3 * x + 6 * t + self.ph[1]) * t + .006 * np.sin(2 * np.pi * 7 * x + self.ph[2])) % 1.0
        k = np.clip(np.searchsorted(self.e, x, side="right") - 1, 0, self.n - 1)
        return k, (x - self.e[k]) / (self.e[k + 1] - self.e[k]) * 2 - 1

    def rise(self, u, v):
        k, d = self.at(u, v); t = np.clip(np.asarray(v, float) / (self.nv - 1), 0, 1)
        a, b = {"crop": (.0016, .0014), "short": (.0044, .0042), "bob": (.0044, .0034), "long": (.0048, .0036)}[self.hair]
        on = np.clip((t - .10) / .55, 0, 1); on = on * on * (3 - 2 * on)
        return a * (.35 + .65 * t) * on * (.55 - 1.45 * np.abs(d) ** 2.2) + b * self.lift[k] * (1 - np.abs(d) ** 2) * np.sin(np.pi * np.clip(t * 1.02, 0, 1)) * on

    def end(self, u, st):
        k, d = self.at(u, np.full(np.shape(u), self.nv - 1.0))
        a, b = {"crop": (.0060, .0040), "short": (.0260, .0150), "bob": (.0230, .0170), "long": (.0260, .0190)}[self.hair]
        return self.nv - 1 - (a * self.cut[k] + b * np.abs(d) ** 1.4) / st


def rained_through(g, cap, c0, m, who, hair, neat, damp, strands, skull, nape=0.0, foot=(0, 0, 0)):
    """The hair of a bare head: a dark ground close to the skull, which ends well short of the hairline and nowhere in a straight line, and over it the hairs themselves (`strands`), or modelled strings where nobody will count them.
    `nape`: it goes on down the neck (head), and lies on a neck that bends: `foot` is where that stands."""
    cap = nestled(cap, c0, hair, skull); nu, nv = cap.shape[:2]
    L, st = Locks(nu, nv, who, hair), np.maximum(row_step(cap), .002)
    U, Q = np.linspace(0, nu - 1, 4 * (nu - 1) + 1), np.linspace(0, 1, 40)[None]
    a = U / (nu - 1) * 2 * np.pi; sd = brow_side(a); su = np.interp(U, np.arange(nu), st)
    d = L.at(U, np.full(len(U), nv - 1.0))[1]
    b0, b1 = {"crop": (.0036, .0012), "short": (.0040, .0050), "bob": (.0120, .0100), "long": (.0130, .0110)}[hair]
    end = L.end(U, su) - (b0 + b1 * np.abs(d) ** 1.5) / su
    if strands is not None:                                   # where somebody may count them it ends in teeth, no two as long, and only hairs go on from there: an even edge is the rim of a helmet
        q = np.random.default_rng(who * 23 + 9).random((2, len(U))) ** 1.6; q[:, -1] = q[:, 0]; end = end - ({"crop": .0035, "short": .0020}.get(hair, 0) + .0088 * q[0] + .0035 * q[1] * (np.abs((a + np.pi) % (2 * np.pi) - np.pi) < 2.0)) * {"crop": .85, "short": 1.0, "bob": .7, "long": .6}[hair] / su
        if nape:                                              # down the neck it is a shadow between the hairs, and that frays further up
            end = end - .0030 * np.exp(-((np.abs(a - np.pi) - .1) / .8) ** 2) * q[1] / su
    back = (.0085 if damp else .0085) - ((.0050 if damp else .0035) * np.clip((np.abs((a + np.pi) % (2 * np.pi) - np.pi) - .80) / .35, 0, 1) if hair == "crop" else 0)
    if damp:                                                  # under the lamp of a stall, an arm's length from his face: there the edge of it is single hairs and skin, over the temples more than over the brow
        t_ = np.random.default_rng(who * 29 + 3).random(len(U)) ** 1.4; t_[-1] = t_[0]; back = back + .0030 + .0085 * t_ * np.clip((np.abs((a + np.pi) % (2 * np.pi) - np.pi) - .45) / .35, .35, 1)
    brow = nv - 1 - (back + .0020 * np.sin(a * 11 + who) + .0015 * np.sin(a * 23)) / su
    v = np.clip((end * (1 - sd) + brow * sd)[:, None] * Q, 0, nv - 1.001); u = np.broadcast_to(np.minimum(U, nu - 1.001)[:, None], v.shape)
    i, j = u.astype(int), v.astype(int); fi, fj = (u - i)[..., None], (v - j)[..., None]
    P = (cap[i, j] * (1 - fi) + cap[i + 1, j] * fi) * (1 - fj) + (cap[i, j + 1] * (1 - fi) + cap[i + 1, j + 1] * fi) * fj
    l = np.maximum(np.linalg.norm(P, axis=2), 1e-6); P = P * (1 + (L.rise(u, v) - (.0034 if strands is not None else 0)) / l)[..., None]; P[-1] = P[0]
    X = np.array(m); lay = (lambda q: q @ X[:3, :3].T + X[:3, 3]) if not nape else (lambda q: (lambda k: (q @ X[:3, :3].T + X[:3, 3]) * k + (q + foot) * (1 - k))((lambda t: t * t * (3 - 2 * t))(np.clip((q[..., 2:] + .045) / .070, 0, 1))))      # where a point of the head comes to lie: low on the neck it follows the skin (head)
    g.grid(lay(P + c0), M("hair"))
    out = (cap * (1 + .004 / np.linalg.norm(cap, axis=2))[..., None] + c0).reshape(-1, 3)      # what a hat has to clear
    if strands is not None:
        from mathutils.kdtree import KDTree
        G = lay(P + c0).reshape(-1, 3); S_ = lay(hairs(cap, c0, np.eye(4), who, hair, neat, damp, skull, L, nape))
        kd = KDTree(len(G)); [kd.insert(q, i) for i, q in enumerate(G.tolist())]; kd.balance()
        strands.append(S_[[kd.find(q)[2] < .0105 for q in S_[:, 0].tolist()]])      # a hair grows out of a scalp: none is rooted further off than that
        return out
    r, lk = random.Random(who * 31 + 7), M("hair")            # those who walk: strings lying along the locks, some a little way out over the nape
    for q in range(620):
        u0, dr, j0 = r.uniform(0, nu - 1), r.uniform(-1.2, 1.2), r.uniform(0, 5)
        j1 = min(nv - 1.01, float(L.end(np.array([u0]), np.interp([u0], np.arange(nu), st))[0]) + r.uniform(-1.2, .5))
        off, w, S_ = r.choice((.0008, .002, .004)), r.choice((.0005, .0007, .0010, .0014)), []
        for t in np.linspace(0, 1, 8):
            u_, v_ = (u0 + dr * t * t) % (nu - 1), j0 + (j1 - j0) * t; i, j = int(u_), min(nv - 2, int(v_)); a, b = u_ - i, v_ - j
            p = (cap[i, j] * (1 - a) + cap[i + 1, j] * a) * (1 - b) + (cap[i, j + 1] * (1 - a) + cap[i + 1, j + 1] * a) * b
            S_.append(p * (1 + (off * (1 - .6 * t) + float(L.rise(u_, v_))) / np.linalg.norm(p)) + c0)
        g.tube(S_, [w * (.6 + .4 * math.sin(math.pi * min(1, .15 + .8 * t))) * (1 - .75 * max(0, t - .7) / .3) for t in np.linspace(0, 1, 8)], lk, 5, M=m)
    return out


def brow_side(a):
    """1 over the forehead and the temples, falling to 0 before the ears (a: angle from the nose)."""
    t = np.clip((1.80 - np.abs((np.asarray(a) + np.pi) % (2 * np.pi) - np.pi)) / .35, 0, 1)
    return t * t * (3 - 2 * t)


def row_step(cap):
    """Metres between the last rows of a hair cap, column by column."""
    return np.linalg.norm(cap[:, -1] - cap[:, -3], axis=1) / 2


def skin_field(skull, c0):
    """How far the skin stands from the middle of the skull, by bearing and height about c0, without the ears: hair lies behind them. Returns the field as a function of arrays (bearing, height)."""
    from mathutils.bvhtree import BVHTree
    v = skull[0] - c0; keep = (np.abs(v[:, 1]) < .0785) | (v[:, 2] > .046)
    tree = BVHTree.FromPolygons(v.tolist(), [tuple(q) for q in skull[1] if keep[list(q)].all()])
    A, Z = np.linspace(-math.pi, math.pi, 121), np.linspace(-.132, .112, 62)
    R = np.array([[next((.3 - h[3] for h in [tree.ray_cast(Vector((.3 * math.cos(a), .3 * math.sin(a), z)), Vector((-math.cos(a), -math.sin(a), 0)))] if h[0]), np.nan) for z in Z] for a in A])
    for j in range(R.shape[1]):                               # where a ray goes by, what the one next to it found
        ok = R[:, j] > .042; R[:, j] = np.interp(np.arange(len(A)), np.nonzero(ok)[0], R[ok, j]) if ok.any() else .060
    for _ in range(2):                                        # the rim of the hole an ear leaves is no edge a hair would know of
        R = .5 * R + .25 * (np.roll(R, 1, 0) + np.roll(R, -1, 0))

    def at(a, z):
        a = np.remainder(np.asarray(a) + math.pi, 2 * math.pi) - math.pi
        i, j = np.clip((a - A[0]) / (A[1] - A[0]), 0, len(A) - 1.001), np.clip((z - Z[0]) / (Z[1] - Z[0]), 0, len(Z) - 1.001)
        p, q = i.astype(int), j.astype(int); fa, fb = i - p, j - q
        return (R[p, q] * (1 - fa) + R[p + 1, q] * fa) * (1 - fb) + (R[p, q + 1] * (1 - fa) + R[p + 1, q + 1] * fa) * fb
    return at


def feathered(cap, c0, who, style, K, skull, damp, L):
    """Where hair ends, it thins out. All round the head a finger's breadth of short fine ones stands below the last row of the cap, fewer and fewer of them, and lies on the skin itself: run together towards the middle of the nape and down it to
    a point or two, swept back behind the ears, down before them into a sideburn, and over the forehead forward and to the side. No cap has such an edge and no brush paints one. (n, K, 3) about c0."""
    r, (nu, nv) = np.random.default_rng(who * 11 + 57), cap.shape[:2]
    n = {"crop": 15000, "short": 11000, "bob": 2600, "long": 2400}[style]
    a0 = r.uniform(-math.pi, math.pi, n); t = np.abs(a0)
    u = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1); i = u.astype(int); fi = u - i
    ramp = lambda x, p, q: np.clip((x - p) / (q - p), 0, 1) ** 2 * (3 - 2 * np.clip((x - p) / (q - p), 0, 1))
    nape, front = ramp(t, 2.05, 2.55), 1 - ramp(t, .95, 1.22); side = 1 - nape - front
    row = np.clip(L.end(u, np.maximum(row_step(cap), .002)[np.round(u).astype(int)]) * (1 - front) + (nv - 1) * front, 0, nv - 1.001); j = row.astype(int); fj = row - j      # where the long ones over it stop
    hem = (cap[i, j, 2] * (1 - fi) + cap[i + 1, j, 2] * fi) * (1 - fj) + (cap[i, j + 1, 2] * (1 - fi) + cap[i + 1, j + 1, 2] * fi) * fj
    sway = .5 + .5 * np.sin(a0 * 9 + who) * np.sin(a0 * 4.3 + 2 * who)      # nowhere as deep as next to it
    down = np.minimum(r.exponential(1, n) * (.0032 + .0026 * sway) * (1 + .5 * nape), .0095) - .0060
    if style in ("crop", "short"):                           # they begin well up under the long ones, or a stripe of scalp shows between the two
        down = np.where(np.random.default_rng(who * 11 + 58).random(n) < .52 * (1 - front), np.random.default_rng(who * 11 + 59).uniform({"crop": -.0175, "short": -.0130}[style], .0010, n), down)
    keep = r.random(n) < np.where(front > .5, .90 if damp else .62 if style == "crop" else .46, 1.0)
    swirl = -1 if who % 2 else 1
    lean = nape * (-np.sign(a0) * (.55 + .35 * np.sin(t * 7 + who)) * ramp(np.pi - t, .05, .5) + .10 * swirl) + side * np.sign(a0) * np.where(t > 1.62, .62, -.16) + front * swirl * (.55 + .45 * np.sin(a0 * 3 + who))      # sideways for every step down
    lean = lean + r.normal(0, .24, n) * (1 + .6 * front)
    ln = (nape * .0200 + side * .0165 + front * (.0140 if damp else .0105)) * r.uniform(.45, 1.35, n) * (1 - .035 * down * 1e3) * (1.25 if style == "short" else 1.0)
    bunch = np.round(a0 * 15 + r.normal(0, .22, n)) / 15       # wet: they come together at their tips, three or four dozen to a point
    s = np.linspace(0, 1, K)[None]
    skin = skin_field(skull, c0)
    z = (hem - down)[:, None] - ln[:, None] * s / np.sqrt(1 + lean ** 2)[:, None]
    q0 = np.maximum(skin(a0, hem - down), .040)[:, None]
    a = a0[:, None] + ln[:, None] * (lean / np.sqrt(1 + lean ** 2))[:, None] * (s + .35 * s * s) / q0 + (bunch - a0)[:, None] * r.uniform(.2, .75, (n, 1)) * s ** 1.5
    q = skin(a, z) + .0004 + (.0005 + .0015 * r.random((n, 1)) ** 3) * np.sin(np.pi * np.minimum(1, .08 + s)) + .0006 * (r.random((n, 1)) < .08) * s
    P = np.stack([q * np.cos(a), q * np.sin(a), z], -1)
    return P[keep & (P[:, -1, 2] + c0[2] > -.012)]


def burns(cap, c0, who, K, skull):
    """Temples and sideburns of a short cut, (n, K, 3) about c0: from a hand's breadth up the side of the head hairs of every length lie down and a little back over the edge of it, close together above and single below, so that from the
    corner of the brow to the lobe of the ear there is no line, only less and less hair on more and more skin."""
    r, (nu, nv) = np.random.default_rng(who * 17 + 5), cap.shape[:2]
    n = 5200; sg = r.choice((-1, 1), n); a0 = sg * np.where(r.random(n) < .55, r.normal(1.36, .13, n), r.uniform(.78, 1.66, n)); a0 = np.clip(a0, -1.72, 1.72)
    u = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1); i = u.astype(int); fi = u - i
    hem = cap[i, -1, 2] * (1 - fi) + cap[i + 1, -1, 2] * fi
    z0 = hem + .016 - .021 * r.beta(1.7, 1.5, n)              # where it grows
    ln = r.uniform(.006, .017, n) * (1 + .35 * np.exp(-((np.abs(a0) - 1.38) / .12) ** 2)) * (.72 + .28 * np.sin(a0 * 31 + who))
    lean = np.sign(a0) * (.34 + .30 * np.sin(a0 * 6 + who)) + r.normal(0, .22, n); lean = np.where(np.abs(a0) < 1.08, lean * .4 - np.sign(a0) * .25, lean)      # forward over the corner of the brow, back towards the ear
    s = np.linspace(0, 1, K)[None]; skin = skin_field(skull, c0)
    z = z0[:, None] - ln[:, None] * s / np.sqrt(1 + lean ** 2)[:, None]
    q0 = np.maximum(skin(a0, z0), .040)[:, None]; tip = np.round(a0 * 21 + r.normal(0, .25, n)) / 21
    a = a0[:, None] + ln[:, None] * (lean / np.sqrt(1 + lean ** 2))[:, None] * (s + .4 * s * s) / q0 + (tip - a0)[:, None] * r.uniform(.2, .8, (n, 1)) * s ** 1.5
    on = np.hypot(cap[i, :, 0], cap[i, :, 1]); lift = np.array([np.interp(zz, cap[k, ::-1, 2], o[::-1]) for zz, k, o in zip(z0, i, on)])[:, None]      # above the edge they start on the hair that is there
    sk = skin(a, z); q = sk + .0005 + np.maximum(0, lift - q0) * (1 - s) ** 1.5 * (z0 > hem)[:, None] + (.0006 + .0022 * r.random((n, 1)) ** 2) * np.sin(np.pi * np.minimum(1, .1 + s))
    return np.stack([q * np.cos(a), q * np.sin(a), z], -1)


def tapered(cap, c0, who, K, skull, L, deep):
    """The nape of a short cut that has grown out a month, (n, K, 3) about c0: out of the last finger's breadth of the hair some go on down the neck, most of them hardly at all and a few to its foot, lying on the skin and drawn towards the two
    cords beside the middle of it. So from far off hair turns into neck over the height of a thumb, and nobody can say where."""
    r, (nu, nv), n = np.random.default_rng(who * 37 + 19), cap.shape[:2], 12500
    a0 = np.pi + r.choice((-1, 1), n) * np.abs(r.normal(.10, .50, n)); a0 = np.clip(a0, np.pi - 1.22, np.pi + 1.22)
    u = a0 / (2 * np.pi) * (nu - 1); i = np.minimum(u.astype(int), nu - 2); fi = (u - i)[:, None]; st = np.maximum(row_step(cap), .002)[i]
    v = np.clip(L.end(u, st) - r.uniform(.000, .0210, n) ** 1.0 / st, 0, nv - 1.001); j = v.astype(int); fj = (v - j)[:, None]
    P0 = (cap[i, j] * (1 - fi) + cap[i + 1, j] * fi) * (1 - fj) + (cap[i, j + 1] * (1 - fi) + cap[i + 1, j + 1] * fi) * fj
    off = a0 - np.pi; mid = np.exp(-(off / .72) ** 2); ln = .0090 + (.0200 + .55 * deep) * r.beta(1.05, 2.1, n) * (.25 + .75 * mid) * (1 + .22 * np.sin(off * 13 + who))
    goal = np.sign(off) * .15; lean = np.clip(goal - off, -.35, .35) * r.uniform(.1, .7, n) + r.normal(0, .035, n); tip = np.round((off + lean) * 24 + r.normal(0, .3, n)) / 24
    s = np.linspace(0, 1, K)[None]; z = P0[:, 2:] - ln[:, None] * s; a = a0[:, None] + (lean * .6 + (tip - off) * .4)[:, None] * s ** 1.3
    sk = np.maximum(skin_field(skull, c0)(a, z), .040); q0 = np.hypot(P0[:, 0], P0[:, 1])[:, None]
    q = sk + .0005 + np.maximum(0, q0 - sk[:, :1]) * (1 - s) ** 1.6 + (.0004 + .0016 * r.random((n, 1)) ** 2) * np.sin(np.pi * np.minimum(1, .08 + .92 * s))
    P = np.stack([q * np.cos(a), q * np.sin(a), z], -1)
    return P[P[:, -1, 2] + c0[2] > -.020]


def temples(cap, c0, who, K, skull):
    """What steam leaves of the front of a short cut: fine single hairs all along its edge from temple to temple, each with its own way to lie, half of them stuck to the skin. They fill the gaps between the wet locks with a shade that thins out
    downwards, so that those no longer stand there like the teeth of a comb. (n, K, 3) about c0."""
    r, (nu, nv), n = np.random.default_rng(who * 43 + 7), cap.shape[:2], 5200
    a0 = r.uniform(-1.58, 1.58, n); u = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1); i = u.astype(int); fi = (u - i)[:, None]; st = np.maximum(row_step(cap), .002)[i]
    v = np.clip(nv - 1 - (.0025 + .0150 * r.random(n)) / st, 0, nv - 1.001); j = v.astype(int); fj = (v - j)[:, None]
    P0 = (cap[i, j] * (1 - fi) + cap[i + 1, j] * fi) * (1 - fj) + (cap[i, j + 1] * (1 - fi) + cap[i + 1, j + 1] * fi) * fj
    out_ = np.clip((np.abs(a0) - .70) / .40, 0, 1); ln = (.0070 + .0210 * r.beta(1.2, 2.6, n)) * (1 - .25 * out_)
    lean = np.where(out_ > .5, np.sign(a0) * r.uniform(-.10, .75, n), (-1 if who % 2 else 1) * r.uniform(-.25, .95, n)) + r.normal(0, .22, n)
    s = np.linspace(0, 1, K)[None]; c_ = np.sqrt(1 + lean ** 2); z = P0[:, 2:] - (ln / c_)[:, None] * (s + .15 * s * s); q0 = np.hypot(P0[:, 0], P0[:, 1])[:, None]
    a = a0[:, None] + (ln * lean / c_)[:, None] * (s + .5 * s * s) / np.maximum(q0, .04)
    sk = np.maximum(skin_field(skull, c0)(a, z), .040); q = sk + .0006 + np.maximum(0, q0 - sk[:, :1]) * (1 - s) ** 1.5 + (.0004 + .0030 * r.random((n, 1)) ** 2.5) * np.sin(np.pi * np.minimum(1, .08 + .92 * s))
    return np.stack([q * np.cos(a), q * np.sin(a), z], -1)


def wisps(cap, c0, who, style, K, skull, L):
    """What the rain has pulled out of the edge of it: strings of half a dozen to a dozen hairs, as long as a finger is wide or as a finger is long, down the nape, behind the ears, over them and down before them, each run together to a point that
    lies on the skin and with bare skin between it and the next. Seen against a lamp they are what tells a head of hair from a cap. (n, K, 3) about c0."""
    r, (nu, nv) = np.random.default_rng(who * 19 + 71), cap.shape[:2]
    m = {"crop": 170, "short": 210, "bob": 90, "long": 80}[style]; low = style in ("crop", "short")
    a_ = r.choice((-1, 1), m) * (np.where(r.random(m) < .56, r.uniform(2.02, 3.14, m), r.uniform(1.00, 2.02, m)) if low else r.uniform(.95, 1.75, m))
    l_ = np.where(np.abs(a_) > 2.02, r.uniform(.011, .036, m), r.uniform(.009, .027, m)) * {"crop": .74, "short": 1.0, "bob": 1.2, "long": 1.4}[style]
    k = r.integers(5, 15, m); g = np.repeat(np.arange(m), k); n = len(g)
    a0 = a_[g] + r.normal(0, .020, n); u = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1); i = np.minimum(u.astype(int), nu - 2); fi = u - i; st = np.maximum(row_step(cap), .002)[i]
    v = np.clip(L.end(u, st) - r.uniform(.001, .010, n) / st, 0, nv - 1.001); j = v.astype(int); fj = v - j
    P0 = (cap[i, j] * (1 - fi)[:, None] + cap[i + 1, j] * fi[:, None]) * (1 - fj)[:, None] + (cap[i, j + 1] * (1 - fi)[:, None] + cap[i + 1, j + 1] * fi[:, None]) * fj[:, None]
    s = np.linspace(0, 1, K)[None]; skin = skin_field(skull, c0); ln = l_[g] * r.uniform(.70, 1.08, n)
    lean = (np.where(np.abs(a_) > 2.02, -np.sign(a_) * r.uniform(-.25, .65, m), np.sign(a_) * r.uniform(-.35, .60, m)) + r.normal(0, .15, m))[g]
    z = P0[:, 2:] - ln[:, None] * s; q0 = np.hypot(P0[:, 0], P0[:, 1])[:, None]
    tip = a_[g] + lean * ln / .055 + r.normal(0, .010, n)
    a = a0[:, None] + (tip - a0)[:, None] * s ** 1.25 + r.uniform(-.05, .05, m)[g][:, None] * np.sin(np.pi * s)
    sk = np.maximum(skin(a, z), .040); q = sk + .0006 + np.maximum(0, q0 - sk[:, :1]) * (1 - s) ** 1.4 + (r.uniform(.0004, .0042, m)[g] * r.uniform(.6, 1.2, n))[:, None] * np.sin(np.pi * np.minimum(1, .06 + s * .94))
    P = np.stack([q * np.cos(a), q * np.sin(a), z], -1)
    return P[P[:, -1, 2] + c0[2] > -.014]


def forelocks(cap, c0, who, damp, K, skull):
    """The front of a short cut, (n, K, 3) points about c0. Wet locks of a few dozen hairs, each lock with its own length, lean and place, fall from behind the hairline over the
    brow and lie on the skin itself (`skull`: vertices and faces of the head), round to the temples, where they are cut short. Skin shows between them; no two end level."""
    from mathutils.bvhtree import BVHTree
    r = np.random.default_rng(who + 92)
    nu, nv = cap.shape[:2]
    n, side = (2600 if damp else 1500), -1 if who % 2 else 1
    tree = BVHTree.FromPolygons((skull[0] - c0).tolist(), [tuple(q) for q in skull[1]])
    A, Z = np.linspace(-1.6, 1.6, 65), np.linspace(.0, .125, 51)      # how far the skin stands from the middle of the skull, by bearing and height
    R = np.array([[next((.3 - h[3] for h in [tree.ray_cast(Vector((.3 * math.cos(a), .3 * math.sin(a), z)), Vector((-math.cos(a), -math.sin(a), 0)))] if h[0]), .0) for z in Z] for a in A])

    def skin(a, z):
        i, j = np.clip((a - A[0]) / (A[1] - A[0]), 0, len(A) - 1.001), np.clip((z - Z[0]) / (Z[1] - Z[0]), 0, len(Z) - 1.001)
        a_, b_ = i.astype(int), j.astype(int); fa, fb = i - a_, j - b_
        return (R[a_, b_] * (1 - fa) + R[a_ + 1, b_] * fa) * (1 - fb) + (R[a_, b_ + 1] * (1 - fa) + R[a_ + 1, b_ + 1] * fa) * fb
    a0 = r.uniform(-1.12, 1.12, n)
    u, v = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1), r.uniform(8.0, 13.2 if damp else 14.2, n)
    i, j = u.astype(int), v.astype(int); fi, fj = (u - i)[:, None], (v - j)[:, None]
    root = (cap[i, j] * (1 - fi) + cap[i + 1, j] * fi) * (1 - fj) + (cap[i, j + 1] * (1 - fi) + cap[i + 1, j + 1] * fi) * fj
    line = cap[i, -1, 2] * (1 - fi[:, 0]) + cap[i + 1, -1, 2] * fi[:, 0]      # the hairline under each root
    lk = np.round(a0 * 7.5 + r.normal(0, .20, n)).astype(int) + 32
    at, long_, lean = r.uniform(-.42, .42, 64)[lk], r.uniform(.45, 1.20, 64)[lk] ** 2, r.uniform(-.3, 2.6, 64)[lk]
    goal = (lk - 32 + at) / 7.5
    if damp:                                                  # hair that has been steamed all evening parts into strings, a match to a finger wide, each split again towards its tip; every one ends where it likes, and between them single hairs hang by themselves
        e = np.r_[-1.4, -1.4 + np.cumsum(r.uniform(.018, .100, 60))]
        lk = np.clip(np.searchsorted(e, a0 + r.normal(0, .022, n)) - 1, 0, 58)
        fork = lk * 3 + r.integers(0, 3, n)
        long_ = (r.choice((.10, .25, .45, .70, 1.05), 60) * r.uniform(.8, 1.2, 60))[lk] * r.uniform(.45, 1.15, 180)[fork] * r.uniform(.62, 1.0, n)
        goal = ((e[:-1] + e[1:]) / 2)[lk] + r.uniform(-.030, .030, 180)[fork]; lean = r.uniform(-.6, 2.4, 60)[lk] + r.uniform(-.5, .5, 180)[fork]
        lone = r.random(n) < .30
        goal, long_, lean = np.where(lone, a0 + r.normal(0, .06, n), goal), np.where(lone, r.uniform(0, 1.35, n), long_), np.where(lone, r.uniform(-1.5, 3, n), lean)
    t = np.clip((np.abs(a0) - .55) / .55, 0, 1); t = 1 - .75 * t * t * (3 - 2 * t)
    ln = ((.003 + .038 * long_) if damp else (.005 + .018 * long_)) * t * (r.uniform(.72, 1.06, n) if damp else r.uniform(.45, 1.15, n))
    s = np.linspace(0, 1, K)[None]
    a = np.arctan2(root[:, 1], root[:, 0])[:, None]
    a = a + (goal - a0)[:, None] * r.uniform(.45, .92, (n, 1)) * s ** 1.2 + side * .11 * (lean * t * r.uniform(.5, 1.3, n))[:, None] * s ** 2
    z = root[:, 2:] - (root[:, 2] - line + ln)[:, None] * (s * .80 + .20 * s ** 2)
    k = np.clip(s * 1.6, 0, 1); k = k * k * (3 - 2 * k)
    on = skin(a, z)
    q = np.maximum(np.hypot(root[:, 0], root[:, 1])[:, None] * (1 - k) + (on + .0016) * k, on + .0010) + .0042 * np.sin(np.pi * np.minimum(1, s * 1.08)) * r.uniform(.2, 1.3, (n, 1))
    return np.stack([q * np.cos(a), q * np.sin(a), z], -1) + r.normal(0, .0003, (n, K, 3)) * s[..., None]


def hairs(cap, c0, X, who, style, neat, damp, skull, L, nape=0.0):
    """Wet hair, one by one: rooted all over the scalp, combed the way the cap falls, drawn together into clumps towards the tips.
    Returns (n, 14, 3) points in the figure's own space."""
    r = np.random.default_rng(who * 7 + 3)
    n, K = (15000 if style in ("short", "crop") else 21000), 14
    nu, nv = cap.shape[:2]
    top = nv - 1 - (1.2 if neat else 0)

    def path(i0, j0, j1, dr, off, ph):                        # points along the cap surface: (n, K, 3)
        t = np.linspace(0, 1, K)[None]
        u = (i0[:, None] + dr[:, None] * t * t + .22 * np.sin(4 * t + ph[:, None])) % (nu - 1)
        v = np.clip(j0[:, None] + (j1 - j0)[:, None] * t, 0, nv - 1.001)
        u = (u + (-1 if who % 2 else 1) * 11.0 * np.exp(-(v / 2.6) ** 1.3)) % (nu - 1)      # it turns out of a whorl, not out of a point
        a, b = u.astype(int), v.astype(int)
        fu, fv = (u - a)[..., None], (v - b)[..., None]
        P = (cap[a, b] * (1 - fu) + cap[a + 1, b] * fu) * (1 - fv) + (cap[a, b + 1] * (1 - fu) + cap[a + 1, b + 1] * fu) * fv
        up = off[:, None] * (.25 + .75 * np.sin(np.pi * np.minimum(1, .12 + .70 * t)))
        return P * (1 + ((up * .62 + L.rise(u, v)) / np.linalg.norm(P, axis=2))[..., None])
    i0, j0 = r.uniform(0, nu - 1, n), np.minimum(r.exponential(4.2, n), nv - 4)
    j1 = np.minimum(top, nv - 1 + r.uniform(-3.4, 0, n))
    e_, s_ = L.end(i0, np.maximum(row_step(cap), .002)[np.round(i0).astype(int)]), brow_side(i0 / (nu - 1) * 2 * np.pi)
    lone = r.random(n) < .11                                  # every hair stops where the string it lies in does, but one in nine goes a little further on by itself
    j1 = np.minimum(top + .9, (e_ + np.where(lone, r.uniform(0, 2.2, n), -np.minimum(r.exponential(1, n) * {"crop": .85, "short": .65}.get(style, .45), 3.2))) * (1 - s_) + j1 * s_)      # and none of them where the next one does: over the last three fingers there is less and less hair, and the scalp comes through
    if damp:                                                  # the hairline itself: over a finger's breadth fewer and fewer hairs reach any further
        j1 = j1 - brow_side(i0 / (nu - 1) * 2 * np.pi) * np.minimum(np.random.default_rng(who + 90).exponential(.0026, n), .0110) / row_step(cap)[np.round(i0).astype(int)]
    P = path(i0, j0, np.maximum(j1, j0 + 2), r.normal(0, 1.7, n), r.choice((.0006, .0016, .0032, .0055, .0085), n) * (.5 if neat else 1), r.uniform(0, 6.3, n))
    k_, d_ = L.at(i0, np.minimum(j1, nv - 1.0)); mid = (i0 - d_ * (L.e[k_ + 1] - L.e[k_]) / 2 * (nu - 1)) % (nu - 1)
    G = path(mid, np.minimum(j0, 8), np.maximum(j1, j0 + 2), 0 * i0, np.full(n, .0012), 0 * i0)      # the middle of its own string
    t = np.linspace(0, 1, K)[None, :, None]
    w = r.uniform(.45, .92, n)[:, None, None] * t ** 1.3 * np.where(lone, .15, .62)[:, None, None]       # the tips stick together
    P = P * (1 - w) + G * w + r.normal(0, .00045, (n, K, 3)) * t
    q = r.random(n) < .09                                     # over the crown they lie across one another, turned about the whorl: no parting star, no bald pole
    P[q] = path(i0[q], r.uniform(0, .5, q.sum()), r.uniform(4, 8, q.sum()), r.uniform(5, 11, q.sum()), r.choice((.0010, .0022, .0036, .0060), q.sum()), r.uniform(0, 6.3, q.sum()))
    if not neat:                                              # runaway tips cling to nape and collar
        k = r.random(n) < .10
        k &= ~q; P[k, -1] = P[k, -2] + (P[k, -2] - P[k, -3]) * r.uniform(.6, 1.6, k.sum())[:, None] + np.array((0, 0, -.004))
    if damp:                                                  # and short ones rooted right up to it, a few at the line itself, close together a thumb's breadth behind
        h, k = np.random.default_rng(who + 91), 10500
        a = h.uniform(-1.62, 1.62, k); ih = (a / (2 * np.pi) * (nu - 1)) % (nu - 1); st = row_step(cap)[np.round(ih).astype(int)]
        jr = nv - 1.3 - (.024 * np.sqrt(h.random(k)) + .0022 * (1 + np.sin(a * 9 + who)) + .0012 * np.sin(a * 25)) / st
        P = np.concatenate([P, path(ih, jr, jr + np.minimum(h.uniform(.007, .019, k) / st, (nv - 1 - jr) * h.uniform(.45, 1.0, k)), h.normal(-.7 if who % 2 else .7, .8, k), h.choice((.0006, .0012, .0024), k), h.uniform(0, 6.3, k))])
    wild = np.random.default_rng(who + 93).random(len(P)) < .030      # rain flattens hair, never all of it: here and there one stands off the rest in a bow, or its tip has sprung loose
    b_ = np.random.default_rng(who + 94).uniform(.004, .013, (wild.sum(), 1)); P[wild] *= (1 + b_ * np.sin(np.pi * np.linspace(.05, .95, K))[None] ** 1.2 / np.linalg.norm(P[wild], axis=2))[..., None]
    P = np.concatenate([P, feathered(cap, c0, who, style, K, skull, damp, L), wisps(cap, c0, who, style, K, skull, L)] + ([burns(cap, c0, who, K, skull)] if style == "crop" else []) + ([tapered(cap, c0, who, K, skull, L, nape)] if nape else []) + ([temples(cap, c0, who, K, skull)] if damp else []))
    if style == "crop":
        P = np.concatenate([P, forelocks(cap, c0, who, damp, K, skull)]) + c0
        return P @ X[:3, :3].T + X[:3, 3]
    # a fringe: combed forward and to one side, clumped by the rain, each strand of its own length; no hard line where the hair begins
    m_ = 1500
    a0 = r.uniform(-1.12, 1.12, m_); side = -1 if who % 2 else 1
    iu = (a0 / (2 * np.pi) * (nu - 1)) % (nu - 1)
    root = np.minimum(nv - 1.001, r.uniform(8.0, 14.2, m_))
    ln = (.030 + .5 * np.maximum(0, .020 - np.abs(a0 - side * .35) * .012)) * r.uniform(.45, 1.15, m_) * (.75 if neat else 1.15)
    clump = np.round(a0 * 13 + r.normal(0, .25, m_)) / 13
    i_, j_ = iu.astype(int), root.astype(int); fi, fj = (iu - i_)[:, None], (root - j_)[:, None]
    R0 = (cap[i_, j_] * (1 - fi) + cap[(i_ + 1) % nu, j_] * fi) * (1 - fj) + (cap[i_, np.minimum(j_ + 1, nv - 1)] * (1 - fi) + cap[(i_ + 1) % nu, np.minimum(j_ + 1, nv - 1)] * fi) * fj
    s_ = np.linspace(0, 1, K)[None, :]
    y = R0[:, 1:2] + (clump - a0)[:, None] * .080 * s_ ** 1.2 + side * .010 * s_ ** 2 * r.uniform(.4, 1.3, (m_, 1))
    drop = ((nv - 1 - root) * .0042 + ln)[:, None]
    z = R0[:, 2:] - drop * (s_ * .80 + .20 * s_ ** 2)
    brow = .0905 - 3.3 * y ** 2                               # how far the forehead stands out, from the middle of the skull
    x = np.maximum(R0[:, :1] * (1 - s_ ** 2) + (brow + .0065) * s_ ** 2, R0[:, :1] + (brow + .0035 - R0[:, :1]) * np.clip(s_ * 2.5, 0, 1)) + .0055 * np.sin(np.pi * np.minimum(1, s_ * 1.1)) * r.uniform(.3, 1.4, (m_, 1))
    F_ = np.stack([x, y, z], -1) + r.normal(0, .0004, (m_, K, 3)) * s_[..., None]
    P = np.concatenate([P, F_]) + c0
    return P @ X[:3, :3].T + X[:3, 3]


def hat(g, kind, mt, cap, m, seed):
    """Something on a bare head, sitting on the hair and not in it (`cap`: the hair cap in head space, `m`: the head's frame): a "cap" of six panels with a curved peak, a "flat" cap pulled forward on to its short stiff one, a "bucket" of
    waxed cotton with its brim turned down against the rain."""
    mt, bk = M(mt), M("trim_black")
    c = np.array((-.010, 0, .104)); ax = np.array((.1165, .0965, .136))
    q = cap[cap[:, 2] > .150] - c; ax = ax * max(1, np.linalg.norm(q / ax, axis=1).max()) + .0045
    r = random.Random(seed * 7 + 1); p1 = r.uniform(0, 6.28); n = 48
    A = np.linspace(0, 2 * math.pi, n, endpoint=False)
    low = lambda a: .152 + .010 * math.cos(a) - c[2]          # its band: above the brows, a finger lower at the nape
    P = []
    for a in A:
        row = []
        for t in np.linspace(0, 1, 15):
            h = low(a) + (ax[2] - low(a)) * math.sin(t * math.pi / 2); w = math.sqrt(max(0, 1 - (h / ax[2]) ** 2))
            if kind == "bucket":                              # straight sides and a flat lid, a little sunk
                w0 = math.sqrt(max(0, 1 - (low(a) / ax[2]) ** 2)); w = w0 * (1 - .13 * min(1, t / .62)) * (1 if t < .62 else math.sqrt(max(0, 1 - ((t - .62) / .38) ** 2.4))); h = low(a) + (ax[2] - .016 - low(a)) * min(1, t / .62) ** .9 + .014 * max(0, (t - .62) / .38) ** .6
            if kind == "flat":                                # full at the sides, pulled down forward
                w = w * (1 + .13 * math.sin(math.pi * min(1, t * 1.25)) ** .8); h -= .012 * t + .016 * t * max(0, math.cos(a)) * w
            e = 1 + (.012 * abs(math.sin(3 * a)) ** .5 - .008) * math.sin(math.pi * t) * (kind == "cap") + .010 * math.sin(3 * a + p1 + 4 * t) * t * (kind != "cap")
            row.append(c + (ax[0] * w * math.cos(a) * e, ax[1] * w * math.sin(a) * e, h))
        P.append(row)
    P = np.array(P); g.grid(P, mt, closed_u=True, M=m, flip=False)
    g.tube([tuple(p) for p in P[:, 0]], .0024, mt if kind != "cap" else bk, 6, closed=True, M=m)
    if kind == "cap":
        g.lathe([(.007, -.002), (.006, .003), (.0001, .005)], mt, 10, m @ T(*(c + (0, 0, ax[2]))))
    reach, arc = {"cap": (.072, 62), "flat": (.040, 66), "bucket": (.050, 180)}[kind]
    B = np.radians(np.linspace(-arc, arc, 33 if kind != "bucket" else 49)); Q = []
    for a in B:
        o = c + np.array((ax[0] * math.cos(a), ax[1] * math.sin(a), 0)) * math.sqrt(1 - (low(a) / ax[2]) ** 2) + (0, 0, low(a) + .002)
        k = reach * (math.cos(a / math.radians(arc) * math.pi / 2) ** .55 if kind != "bucket" else 1 + .10 * math.sin(2 * a + p1))
        w = np.array((math.cos(a) if kind == "bucket" else 1.0, math.sin(a) * (1 if kind == "bucket" else .10), 0))
        drop = (lambda t: -(.75 * t + .10 * math.sin(3 * a + p1) * t * t)) if kind == "bucket" else (lambda t: -.22 * t - .30 * t * t - (.35 * math.sin(a) ** 2) * t)
        Q.append([o + w * (-.004 + (k + .004) * t) + (0, 0, k * drop(t)) for t in np.linspace(0, 1, 8)])
    Q = np.array(Q); g.grid(Q, mt, M=m, flip=True); g.grid(Q - (0, 0, .0028), bk if kind != "bucket" else mt, M=m)
    g.tube([tuple(p) for p in Q[:, -1] - (0, 0, .0014)], .0022, mt, 6, M=m)


def easy(seed, k=1.0, way=None):
    """Nobody waits like a tailor's dummy: weight on one hip, that shoulder low, the trunk turned a little on the pelvis, the bag pulling its side down. Feet stay where they are. Returns what this does to points.
    `way` = (hip out to the left m, left shoulder up per m, trunk turned left deg, stoop m[, seat back m]) for those the lens comes close to. Whoever bows puts his seat out behind him as far as his head goes forward, or he falls over."""
    r = random.Random(seed * 19 + 3)
    sg = 1 if r.random() < .5 else -1
    A, sh, tw, fw, bk = sg * r.uniform(.016, .030) * k, -sg * r.uniform(.028, .050) * k, sg * math.radians(r.uniform(4, 10)) * k, r.uniform(-.004, .020) * k, .0
    if way:
        A, sh, tw, fw = way[0], way[1], math.radians(way[2]), way[3]; bk = way[4] if len(way) > 4 else .0

    def bend(a):
        a = np.array(a, float); z = np.clip(a[..., 2], 0, 1.75)
        t = np.clip((z - .55) / .95, 0, 1); t = t * t * (3 - 2 * t)
        c, s = np.cos(tw * t), np.sin(tw * t)
        x, y = a[..., 0] * c - a[..., 1] * s, a[..., 0] * s + a[..., 1] * c
        a[..., 2] += sh * y * t * np.clip(1 - (z - 1.42) / .10, 0, 1)      # shoulders slope, the head stays level
        a[..., 0], a[..., 1] = x + fw * t - bk * np.sin(np.pi * np.clip(z / 1.50, 0, 1)), y + A * np.sin(np.pi * np.clip(z / 1.50, 0, 1)) ** 1.0 - A * .55 * t
        return a
    return bend


def at_ease(g, seed, k=1.0, way=None):
    """A figure as `easy` has it stand."""
    bend = easy(seed, k, way)
    g.v = [bend(a) for a in g.v]
    if getattr(g, "hair", None):
        g.hair = [bend(a) for a in g.hair]
    return g


def hair_curves(name, strands, M_=None):
    """Strands -> one native Curves datablock, 0.09 mm at the root, thinning to nothing."""
    P = np.concatenate(strands)
    if M_ is not None:
        X = np.array(M_); P = P @ X[:3, :3].T + X[:3, 3]
    h = bpy.data.hair_curves.new(name)
    h.add_curves([P.shape[1]] * len(P))
    h.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    t = np.linspace(0, 1, P.shape[1])
    h.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", np.tile(.000048 * (1 - .70 * t ** 2), len(P)).astype(np.float32))
    h.materials.append(M("hair_strand"))
    return h


def cover(d, uc, rc, clear):
    """How far a hood has to stand from the middle of the skull so that no hair comes within `clear` of it (d: its points about that middle; uc, rc: bearings and distances of the hair)."""
    u = d / np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
    return np.array([(lambda near: np.where(near.any(1), np.where(near, rc[None], 0).max(1) + clear, 0))(q @ uc.T > .985) for q in u])


def spread_(a, n):
    """The largest of each point and its neighbours, n rings of them, and then evened out: a lift that begins nowhere and ends nowhere."""
    for _ in range(n):
        q = np.pad(a, 1, "edge"); a = np.max([q[1:-1, 1:-1], q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]], axis=0)
    for _ in range(2 * n):
        q = np.pad(a, 1, "edge"); a = .4 * q[1:-1, 1:-1] + .15 * (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:])
    return a


def eased(d, uc, rc, seed):
    """A wet hood as it hangs when nobody has touched it for a while. The solver gathers it over the crown in a dozen sharp pleats, like a shower cap, and stands the rest on the shoulders like a bucket. Film as heavy as this lies round on the
    head, is drawn from the brow back and down in two or three long soft folds to either side of its seam, falls in under the back of the skull as far as the hair lets it, and is gathered there, where it is sewn to the collar. `d`: its points in
    the head's frame about the middle of the skull."""
    r = random.Random(seed * 53 + 11); d, (n, m) = d.copy(), d.shape[:2]
    brim = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1])[:, None] / 8.0, 0, 1); brim = brim * brim * (3 - 2 * brim)      # the drawcord holds its edge where it was
    crown = np.clip((np.arange(m) / (m - 1.0) - .80) / .14, 0, 1)[None]; brim = brim + (1 - brim) * crown * crown * (3 - 2 * crown)      # up to the crown, where both its edges end in the seam
    q0 = d.copy()
    for _ in range(14):
        q0[(0, 1, -2, -1), 9:-1] = .5 * q0[(0, 1, -2, -1), 9:-1] + .25 * (q0[(0, 1, -2, -1), 8:-2] + q0[(0, 1, -2, -1), 10:])
    def rest(d, k):
        for _ in range(k):
            q = np.pad(d, ((1, 1), (1, 1), (0, 0)), "edge"); l = .25 * (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) - d; l[:, (0, -1)] = 0
            d = d + .8 * l
            d[:, -1] = d[:, -2].mean(0) * 1.0006
        for j in range(m - 10, m - 1):                        # round the crown the grid runs together into one point: rings, evened out along themselves
            for _ in range(10):
                d[1:-1, j] = .5 * d[1:-1, j] + .25 * (d[:-2, j] + d[2:, j])
        d[:, -1] = d[:, -2].mean(0) * 1.0006
        return d
    d = rest(d, 40)
    z, o = d[..., 2] + .104, np.array((-.014, 0)); h = np.hypot(d[..., 0] - o[0], d[..., 1]); th = np.arctan2(d[..., 1], d[..., 0] - o[0])
    want = np.interp(z, (-.060, -.020, .008, .034, .062, .095), (.112, .102, .096, .097, .106, .160))      # how far from the middle of the neck it would hang by itself
    bk, sd = np.clip(-np.cos(th), 0, 1), np.abs(np.sin(th)) ** 2
    want = want + bk ** 1.4 * np.interp(z, (-.060, -.030, .010, .050, .080), (.030, .027, .020, .009, 0)) + sd * np.interp(z, (-.060, -.020, .020, .060), (.018, .016, .009, 0))      # behind, its own weight draws it straight down to the shoulders
    h1 = np.minimum(h, want + .22 * (h - want)); h1 = np.maximum(h1, want * np.clip((.050 - z) / .035, 0, 1) * np.clip((bk + sd - .3) / .4, 0, 1)) * brim + h * (1 - brim)
    i, j = np.meshgrid(np.linspace(-1, 1, n), np.arange(m) / (m - 1.0), indexing="ij")      # round from one edge of the opening to the other, and up from the collar to the crown
    low = np.where(z > .004, np.exp(-((z - .004) / .058) ** 2), np.exp(-((z - .004) / .040) ** 2)); gather, c = np.zeros((n, m)), -.90
    while c < .88:                                            # gathers at the collar: each with a width, a depth and a height of its own, gone by the time they reach the swell of the head
        c += r.uniform(.15, .31); w, k, lean = r.uniform(.050, .095), r.uniform(.0042, .0105), r.uniform(-1.3, 1.3)
        u = (i - c - lean * (z - .006)) / w; gather += k * (np.exp(-np.abs(u) ** 1.9) - .55 * np.exp(-((np.abs(u) - 1.55) / .7) ** 2))
    h1 = h1 + gather * low * brim
    d[..., 0], d[..., 1] = o[0] + h1 * np.cos(th), h1 * np.sin(th)
    fold = np.zeros((n, m))
    for s_ in (-1, 1):
        for k in range(3):                                    # from the brow back and down to the nape
            j0, sl, w, a = .93 - .15 * k + r.uniform(-.03, .03), r.uniform(.60, .80) - .10 * k, r.uniform(.042, .070), r.uniform(.0046, .0086)
            x = np.clip((.97 - s_ * i) / .86, 0, 1.15); u = (j - (j0 - sl * x ** 1.10 - .03 * np.sin(4 * x + 2 * k))) / (w * (1 - .35 * x))
            fold += a * np.clip((s_ * i) / .16, 0, 1) * np.exp(-((x - .52) / .46) ** 2) * (np.exp(-np.abs(u) ** 1.9) - .55 * np.exp(-((u + 1.7) / .9) ** 2))
    fold += .0016 * np.exp(-(i / .026) ** 2) * np.clip((j - .25) / .1, 0, 1) * np.clip((.97 - j) / .05, 0, 1)      # the seam down its middle
    q_ = [r.uniform(0, 6.28) for _ in range(4)]; fold += .0042 * np.sin(4.1 * i + 5.3 * j + q_[0]) * np.sin(2.3 * i - 4.4 * j + q_[1]) + .0024 * np.sin(8.7 * i + 3.1 * j + q_[2]) * np.sin(7.9 * j + q_[3])      # it is nobody's measure: fuller here, slacker there
    way = r.choice((-1, 1))
    for c, w, a, x0, tilt, wide in ((r.uniform(.50, .56), .060, r.uniform(.0044, .0066), way * r.uniform(.22, .36), way * r.uniform(.42, .60), r.uniform(.20, .28)), (r.uniform(.34, .40), .050, r.uniform(.0060, .0088), -way * r.uniform(.05, .20), -way * r.uniform(.28, .46), r.uniform(.20, .30)),
                                    (r.uniform(.22, .27), .040, r.uniform(.0040, .0064), way * r.uniform(.15, .40), way * r.uniform(.20, .40), r.uniform(.16, .24))):      # and what is too much of it drags: a few crooked folds, each slanting down from one side towards the nape and dying out there. None goes round: that would be the rim of a helmet
        u = (j - c - tilt * (i - x0) + .30 * (i - x0) ** 2) / w; fold += a * np.exp(-((i - x0) / wide) ** 2) * (np.exp(-np.abs(u) ** 1.9) - .75 * np.exp(-((u + 1.6) / .8) ** 2))
    l = np.linalg.norm(d, axis=2); d = d * ((l + fold * brim * np.clip((.93 - j) / .12, 0, 1)) / np.maximum(l, 1e-9))[..., None]
    d = d * brim[..., None] + q0 * (1 - brim[..., None])
    for _ in range(5):
        l = np.linalg.norm(d, axis=2); lack = np.maximum(0, cover(d, uc, rc, .0075) - l) * (np.arange(m) > 9)
        if lack.max() <= 0:
            break
        d = d * ((l + np.maximum(spread_(lack, 3), lack * (_ == 4))) / np.maximum(l, 1e-9))[..., None]
    return d


def seated(W_, over, rows=11, soft=1.7, foot_=(.146, .158)):
    """The foot of a raised hood, run out into the cape it is sewn to: its lowest rows leave the neck, flare and come down on the shoulders (`over`: the cape or coat as a BVH), the last one a hair under the
    film. No rim stands free, from behind or from the side; under the chin the two edges come together. Rows from `rows` up, all that lies over hair, stay where the cloth solver left them."""
    n = W_.shape[0]
    A = [math.radians(47 + 266 * i / (n - 1)) for i in range(n)]
    down = lambda x, y: over.ray_cast(Vector((x, y, 1.64)), Vector((0, 0, -1)))[0]
    wing = lambda b: foot_[1] + (foot_[0] - foot_[1]) * max(0, -math.cos(b)) ** 3
    foot = lambda b, k: np.array((foot_[0] * k * math.cos(b) - .022, wing(b) * k * math.sin(b)))
    reach = []
    for a in A:                                               # as wide as the shoulders carry it: past the nape the cape falls away, and a wider rim would stand out over nothing
        k = .50
        while k < 1 and (h := down(*foot(a, k + .02))) and h.z > 1.402:
            k += .02
        reach.append(k)
    reach = np.array([min(reach[max(0, i - 3):i + 4]) for i in range(n)])
    for _ in range(3):
        reach = np.convolve(np.pad(reach, 3, "edge"), np.ones(7) / 7, "valid")
    zs = np.zeros((n, rows))
    for i, a in enumerate(A):
        side = 1 if a < math.pi else -1
        for j in range(rows):
            q = (1 - j / rows) ** soft
            b = a - side * math.radians(30) * max(0, 1 - abs(math.degrees(a if side > 0 else 2 * math.pi - a) - 47) / 50) * q * q      # only the edges of the opening, and only at their foot
            x, y = W_[i, j, :2] * (1 - q) + foot(b, reach[i]) * q
            h = max((w.z for w in (down(x + e, y + f) for e, f in ((0, 0), (.012, 0), (-.012, 0), (0, .012), (0, -.012))) if w), default=0)      # it bridges the pleats it lies on
            W_[i, j, :2] = x, y; zs[i, j] = max(h, 1.385)
    for _ in range(3):                                        # one line along the whole of its foot, and never under what it lies on
        zs = np.maximum(zs, np.apply_along_axis(lambda c: np.convolve(np.pad(c, 2, "edge"), np.ones(5) / 5, "valid"), 0, zs))
    for j in range(rows):
        q = (1 - j / rows) ** soft
        W_[:, j, 2] = np.maximum(W_[:, j, 2] * (1 - q) + (zs[:, j] + .002) * q, zs[:, j] + .0035) if j else zs[:, j] - .0025
    return W_


def cowl(W_, over, seed, pack):
    """The foot of a cape's own hood. It is sewn into the neckline and there is more film than neck: it comes down from the nape, rolls out a little and lies on the cape itself (`over`), a hand long behind, two fingers under the straps of a pack,
    following every slope of it. So there is no rim anywhere, only one layer going over into the next. Rows above it stay where they were hung."""
    r = random.Random(seed * 7 + 29); p = [r.uniform(0, 6.28) for _ in range(4)]; n, m = W_.shape[0], 9
    A = np.radians(np.linspace(47, 313, n)); D = np.stack([np.cos(A), np.sin(A), 0 * A], 1); bk = np.clip(-np.cos(A), 0, 1); sd = np.abs(np.sin(A))
    L = (.034 + .030 * bk ** 1.5 - (.012 if pack else -.010) * sd ** 2) * (1 + .14 * np.sin(3 * A + p[0]) + .09 * np.sin(7 * A + p[1]))
    q = np.array([over.find_nearest(Vector(((.098 + .020 * b) * d[0] - .012, .112 * d[1], 1.452 - .010 * b)))[0] for d, b in zip(D, bk)]); rows, ways_ = [], []
    even = lambda x, k: [x.__setitem__(slice(1, -1), (x[:-2] + 2 * x[1:-1] + x[2:]) / 4) for _ in range(k)] and x
    q = even(q, 4)
    for _ in range(m):
        N = np.array([over.find_nearest(Vector(v))[1] for v in q]); N *= np.sign((N * (D + (0, 0, .6))).sum(1, keepdims=True)); N = even(N, 10); N /= np.linalg.norm(N, axis=1, keepdims=True)
        rows.append(q); ways_.append(N)
        t = D * .55 + (0, 0, -1.0); t = t - (t * N).sum(1, keepdims=True) * N; t /= np.linalg.norm(t, axis=1, keepdims=True)
        q = q + t * (L / (m - 1))[:, None]; q = even(np.array([over.find_nearest(Vector(v))[0] for v in q]), 2)
    S_, N = np.array(rows), np.array(ways_); t = np.linspace(0, 1, m)[:, None]
    h = .0040 + (.0062 + .0024 * np.sin(5 * A + p[2]) + .0012 * np.sin(9 * A + p[3]))[None] * np.sin(np.pi * np.clip(.18 + .80 * t, 0, 1)) ** 1.2; h[-1] = .0004; h[-2] *= .72      # fullest just under the neck; its edge lies flat and is turned under
    F = S_ + N * h[..., None]; W_ = W_.copy(); W_[:, :m] = F[::-1].transpose(1, 0, 2)
    up = F[0] - F[1]; up = up * (1, 1, 0) * .3 + (0, 0, 1); up /= np.linalg.norm(up, axis=1, keepdims=True)
    top = 16
    for j in range(m, top):                                   # and from the neckline up it goes over into what hangs from the head
        q = 1 - (j - m + 1) / (top - m + 1); q = q * q * (3 - 2 * q); W_[:, j] = W_[:, j] * (1 - q) + (F[0] + up * .0055 * (j - m + 1)) * q
    for _ in range(5):
        W_[:, m - 2:top + 3] = .5 * W_[:, m - 2:top + 3] + .25 * (W_[:, m - 3:top + 2] + W_[:, m - 1:top + 4])
    i, j = np.linspace(-1, 1, n)[:, None], np.arange(W_.shape[1])[None]; f, c = 0.0, -.86
    while c < .84:                                            # gathered into the neckline: folds that start at the seam, open upwards and are lost over the swell of the head, each with a width, a depth and a lean of its own
        c += r.uniform(.13, .30); w, k, lean, high = r.uniform(.034, .064), r.uniform(.0032, .0086), r.uniform(-.0150, .0150), r.uniform(5.0, 10.0)
        u = (i - c - lean * (j - 10)) / (w * (1 + .045 * np.clip(j - 9, 0, 30))); f = f + k * np.exp(-((j - 15) / high) ** 2) * np.clip((j - 4) / 5, 0, 1) * (np.exp(-np.abs(u) ** 1.9) - .60 * np.exp(-((np.abs(u) - 1.55) / .7) ** 2))
    u = W_[..., :2] + (.016, 0); u /= np.linalg.norm(u, axis=2, keepdims=True); W_[..., :2] += u * (f * np.clip((1 - np.abs(i)) / .12, 0, 1))[..., None]
    return W_


def hood(g, mt, cap, look, seed, over, sewn=None):
    """Hood worn up: it is cut round the hair (14 mm of air everywhere) in the head's own frame, so it turns, nods and
    tips with the head; only its hem stays with the collar, let into the shoulders of what it belongs to (`over`). The face opening is hemmed with a drawcord."""
    m = head_frame(1.490, *look)
    c0 = np.array((-.010, 0, .104))
    cap, flat = cap                                           # the hair it was settled over, and the hair and the ears that are really under it
    d = cap - c0
    rc = np.linalg.norm(d, axis=1)
    uc = d / rc[:, None]
    r = random.Random(seed * 17 + 3)
    p1, p2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
    Q = []
    for i in range(41):
        a = math.radians(47 + (313 - 47) * i / 40)            # opening faces +X
        row = []
        for t in np.linspace(0, 1, 26):
            el = math.radians(-46 + 134 * t)                  # from the collar up and over the crown
            u = np.array((math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)))
            front = max(0, math.cos(a)) * (1 - max(0, t - .75) / .25)
            rr = .122 + .012 * (1 - t) + .034 * front + .010 * math.exp(-((el - .5) / .5) ** 2) * (math.cos(a) < -.2)
            near = uc @ u > .955
            if near.any():
                rr = max(rr, float(rc[near].max()) + .014)
            rr += .0040 * math.sin(6 * a + 5 * t + p1) + .0030 * math.sin(11 * a - 7 * t + p2) + .0045 * math.sin(3 * a + 13 * t) * (1 - t)
            row.append(c0 + u * rr * np.array((1.0, .96, 1.0)))
        Q.append(row)
    Q = np.array(Q)
    k = np.ones(3) / 3
    for _ in range(2):                                        # cloth bridges, it does not trace
        P_ = np.concatenate([Q[:1], Q, Q[-1:]])
        Q = np.maximum(np.linalg.norm(Q - c0, axis=2), np.linalg.norm((P_[:-2] + P_[1:-1] + P_[2:]) / 3 - c0, axis=2))[..., None] * ((Q - c0) / np.linalg.norm(Q - c0, axis=2, keepdims=True)) + c0
    X = np.array(m)
    W_ = Q @ X[:3, :3].T + X[:3, 3]
    ts = np.linspace(0, 1, 26)
    for j in range(5):                                        # the lowest rows settle onto the shoulders
        q = (1 - ts[j] / ts[5]) ** 1.5
        for i in range(41):
            a = math.radians(47 + (313 - 47) * i / 40)
            base = np.array((.128 * math.cos(a) - .012, .118 * math.sin(a), 1.425 + .010 * math.sin(5 * a + p1)))
            W_[i, j] = W_[i, j] * (1 - q) + base * q
    # and then it is cloth: twice the grid, let go over the hair, the brow and the shoulders. It sinks onto the crown, falls in behind the neck and creases where it meets the collar
    W_ = np.stack([np.stack([np.interp(np.linspace(0, 25, 51), range(26), W_[i, :, q]) for q in range(3)], -1) for i in range(41)])
    W_ = np.stack([np.stack([np.interp(np.linspace(0, 40, 81), range(41), W_[:, j, q]) for q in range(3)], -1) for j in range(51)], 1)
    pins = np.zeros(W_.shape[:2]); pins[:, :7] = 1.0; pins[:, 7:12] = np.linspace(.5, .06, 5)
    pins[:, 12:] = .004                                       # a breath of stiffness everywhere; the drawcord holds the brim to the brow, and the brim holds the crown
    for i, w in enumerate((.42, .22, .10, .05)):
        pins[i, 12:] = pins[-1 - i, 12:] = w
    pins[:, -9:] = np.maximum(pins[:, -9:], np.linspace(.006, .10, 9))
    Us = np.array([[(math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)) for b in np.linspace(-1.45, 1.55, 26)] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)])      # one closed solid: skull and hair together
    rad = 1 / np.sqrt((Us[..., 0] / .094) ** 2 + (Us[..., 1] / .074) ** 2 + (Us[..., 2] / .122) ** 2)
    for i in range(40):
        near = Us[i] @ uc.T > .97
        rad[i] = np.maximum(rad[i], np.where(near, rc[None], 0).max(1))
    skull = (Us * rad[..., None] + c0) @ X[:3, :3].T + X[:3, 3]
    trunk = np.array([[(.060 * k * math.cos(a) * .95 - .012, .060 * k * math.sin(a), z) for z, k in ((1.34, 2.3), (1.37, 1.9), (1.40, 1.6), (1.43, 1.2), (1.47, .95), (1.53, .90))] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)])
    soft = cloth.settle(W_, pins, [(skull.reshape(-1, 3), cloth.shell(40, 26)), (trunk.reshape(-1, 3), cloth.shell(40, 6))], .5)
    d = soft @ X[:3, :3] - X[:3, 3] @ X[:3, :3] - c0           # back in the head's frame: 7 mm clear of every hair, whatever the solver let through
    rc = np.linalg.norm(flat - c0, axis=1); uc = (flat - c0) / rc[:, None]
    d = eased(d, uc, rc, seed)
    W_ = (d + c0) @ X[:3, :3].T + X[:3, 3]
    W_ = seated(W_, over, 12, 1.5) if sewn is None else cowl(W_, over, seed, sewn)      # a coat's hood is a cowl that lies out on the shoulders, a cape's is part of the cape
    d = (W_ - X[:3, 3]) @ X[:3, :3] - c0; l = np.linalg.norm(d, axis=2); lack = np.maximum(0, cover(d, uc, rc, .0060) - l) * (np.arange(l.shape[1]) > 3)      # nor does the foot of it touch the ends of long hair
    if lack.max() > 0:
        d = d * ((l + np.maximum(lack, spread_(lack, 1))) / l)[..., None]; W_ = (d + c0) @ X[:3, :3].T + X[:3, 3]
    lined = [[(9.0, 9.0)] * W_.shape[1]] * W_.shape[0]        # two layers and a hem: the shader lets next to no light through it (core/mats.py poncho)
    g.grid(W_, mt, uv=lined)
    rim = [tuple(p) for p in W_[0]] + [tuple(p) for p in W_[-1][::-1]]
    g.tube(rim, .0042, mt, 6)
    for s, e in ((-1, W_[0][6]), (1, W_[-1][6])):             # drawcord ends
        g.tube([tuple(e), (e[0] + .012, e[1] * .9, e[2] - .035), (e[0] + .016, e[1] * .86, e[2] - .085)], .0019, M("lace"), 5)
    return W_


GAIT, SPEED, POSES = 30, .84, 6                               # frames per cycle, m/s, shape keys


def leg_pose(phase, stride):
    """Foot offset, lift and pitch for one leg of a walk cycle (phase in turns)."""
    if not stride:
        return 0.0, 0.0, 0.0
    t = phase % 1.0
    if t < .58:                                              # planted, carried back under the body
        return stride * (.2436 - .4872 * t / .58), 0.0, 0.0
    q = (t - .58) / .42
    e = q * q * (3 - 2 * q)
    return stride * (-.2436 + .4872 * e), .085 * math.sin(math.pi * q), 22 * math.sin(math.pi * q) * (1 - q)


def stance(seed, stride, phase):
    """Feet of a figure: {side: (dx, lift)}; standing people rest on one leg."""
    if stride:
        return {s: leg_pose(phase + (.5 if s > 0 else 0), stride)[:2] for s in (-1, 1)}
    r = random.Random(seed * 7 + 1)
    return {-1: (r.uniform(-.05, .09), 0.0), 1: (r.uniform(-.07, .06), 0.0)}


HERO, STILL = (264, 128), (176, 76)                          # solver grids: the six capes nearest the lens, and everyone else who stands


def drapes(seed, hem, pack, stride=0.0, grid=STILL, stand=None):
    """Simulated poncho grids for a figure: one, or POSES of them round the stride. `stand` poses the body under the sheet: feet, which forearm is carried
    high (lean, -1 the right, +1 the left), how far the shoulders turn, how much lower the left one hangs, how stiff the film is."""
    if stand:
        if "cloth" in stand:                                  # the same pattern as somebody else's, taken off him and hung on this one
            return [rehung(drapes(seed, hem, pack, stride, grid, STANDS[stand["cloth"]])[0], STANDS[stand["cloth"]], stand, hem)]
        return cloth.drape([stand["feet"]], hem, stand["lean"], stand["turn"], stand["drop"], bool(pack), stand["stiff"], GAIT // POSES, grid=grid)
    r = random.Random(seed * 13 + 5)
    poses = [stance(seed, stride, q / GAIT) for q in range(GAIT)] if stride else [stance(seed, 0, 0)]
    return cloth.drape(poses, hem, r.uniform(-.9, .9), r.uniform(-9, 9), r.uniform(-.022, .022), bool(pack), r.uniform(.35, .9), GAIT // POSES, **({} if stride else dict(grid=grid)))


def rehung(P, old, new, hem, steps=90):
    """A cape solved on one body (`old`, an entry of STANDS), put on another: first it is carried along with the trunk, the shoulders and the legs to where the new one has them, then it is let go over him and hangs itself out again. The yoke stays
    on the shoulders, every thread keeps its length, and nothing passes through core/cloth.py collider(). Solved here on every build, in numpy and always the same way, so there is no file of it to pin in fidelity/simulation_baseline.json."""
    from mathutils.bvhtree import BVHTree
    NU, NV = P.shape[:2]; P = P.astype(float); ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    top = lambda s: np.array(Rz(s["turn"]) @ Rx(s["lean"] * 5) @ Ry(3 + 2 * abs(s["lean"])))[:3, :3]
    B = cloth._bell(hem, NU, NV); lv = np.linalg.norm(np.diff(B, axis=1), axis=2); lu = np.linalg.norm(np.roll(B, -1, 0) - B, axis=2); down = np.r_[0, np.cumsum(lv[0])]
    w = (ease((P[..., 2] - .48) / .45) * ease((down - .04) / .11)[None])[..., None]; mid = np.array((0, 0, 1.43)); x = P * (1 - w) + ((P - mid) @ (top(new) @ top(old).T).T + mid) * w      # about the pit of the neck: the collar stays where the head is
    sd = np.tanh(P[..., 1] / .07); x[..., 2] -= (new["drop"] - old["drop"]) * sd * w[..., 0]
    t = np.clip((.86 - P[..., 2]) / .76, 0, 1); x[..., 0] += t * sum((.5 + .5 * s * sd) * (new["feet"][s][0] - old["feet"][s][0]) for s in (-1, 1))
    hold = (1 - ease((down - .17) / .16))[None, :, None]; home = x.copy()      # what lies on the shoulders
    g = cloth.collider(new["feet"], new["lean"], new["turn"], new["drop"], False); V = np.concatenate(g.v); V = V + (mid - top(new) @ mid) * ease((V[:, 2:] - .48) / .45); tree = BVHTree.FromPolygons(V.tolist(), [tuple(f) for f in g.f]); bpy.data.materials.remove(bpy.data.materials["_collider"])
    A, H = np.linspace(-math.pi, math.pi, 121), np.linspace(.0, 1.44, 97)      # how far the body reaches, by bearing and height
    R = np.array([[next((.7 - h[3] for h in [tree.ray_cast(Vector((.7 * math.cos(a), .7 * math.sin(a), z)), Vector((-math.cos(a), -math.sin(a), 0)))] if h[0]), .02) for z in H] for a in A])
    def out(x):
        a, z = (np.arctan2(x[..., 1], x[..., 0]) + math.pi) / (A[1] - A[0]), np.clip(x[..., 2] / H[1], 0, len(H) - 1.001)
        a = np.clip(a, 0, len(A) - 1.001); i, j = a.astype(int), z.astype(int); fa, fb = a - i, z - j; r = np.hypot(x[..., 0], x[..., 1])
        need = (R[i, j] * (1 - fa) + R[i + 1, j] * fa) * (1 - fb) + (R[i, j + 1] * (1 - fa) + R[i + 1, j + 1] * fa) * fb + .011
        x[..., :2] *= (1 + np.maximum(0, need / np.maximum(r, 1e-6) - 1) * (1 - hold[..., 0]))[..., None]
    even, odd = np.arange(0, NU, 2), np.arange(1, NU, 2)
    for n in range(steps):                                    # no swing in it: it only sinks to where it can hang
        x[..., 2] -= .0024 * (1 - n / steps) + .0004
        for _ in range(3):
            for i in (even, odd):                             # round the body ...
                k = (i + 1) % NU; d = x[k] - x[i]; l = np.maximum(np.linalg.norm(d, axis=2), 1e-9); d = d * (.42 * (l - lu[i]) / l)[..., None]; x[i] += d; x[k] -= d
            x = x + .06 * (.5 * (np.roll(x, 2, 0) + np.roll(x, -2, 0)) - x)      # film does not fold on itself tighter than a thumb
            out(x); x = x * (1 - hold) + home * hold
            for j in range(1, NV):                            # ... and down it, from the collar
                d = x[:, j] - x[:, j - 1]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-9); c = d * ((l - lv[:, j - 1]) / l)[:, None]; h = hold[0, j, 0]; x[:, j] -= c * (1 - h)
    out(x)
    return x.astype(np.float32)


def ironed(P, n):
    """Taubin's filter, n rounds: takes out the crumple finer than a few cells that makes film look like fur and leaves every real fold as deep as it was."""
    P = P.astype(float)
    for _ in range(n):
        for k in (.50, -.53):
            L = .25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0)) - .5 * P
            L[:, 1:-1] += .25 * (P[:, :-2] + P[:, 2:])
            L[:, 1:-1] -= .5 * P[:, 1:-1]
            L[:, (0, -1)] = 0
            P = P + k * L
    return P


def loosened(P):
    """The solver gathers three metres of film into a collar a hand wide, and it hangs from there in thirty close pipes, like a curtain. Wet PVC is too stiff for that: it bridges them and falls from the shoulders in a few
    broad folds. Round the figure everything narrower than a dozenth of the way fades out, all but a thirtieth of it at the shoulders and a tenth at the hem; the broad folds, the elbows and the hang of the hem stay the solver's."""
    F = np.fft.rfft(P.astype(float), axis=0)
    n, t = np.arange(len(F))[:, None], np.linspace(0, 1, P.shape[1])[None]
    k = np.clip((n - (5.5 + 2.5 * t)) / (6.5 + 3.0 * t), 0, 1); k = k * k * (3 - 2 * k)
    return np.fft.irfft(F * (1 - (.97 - .07 * t) * k)[..., None], P.shape[0], axis=0)


def cut(P, z):
    """The same cape cut off at height z, a hand's breadth of play in it: the rows it had are spread over what is left. Or, with `z` a list of (bearing deg, how far up m, half its width deg): the same cape with its hem drawn up there,
    where the bag or the arm under it has taken some of its length."""
    out = np.empty_like(P)
    for i, c in enumerate(P):
        a = 2 * math.pi * i / len(P)
        if isinstance(z, (list, tuple)):
            w = math.degrees(math.atan2(c[-1, 1], c[-1, 0])); h = c[-1, 2] + sum(k * math.exp(-(((w - b + 180) % 360 - 180) / hw) ** 2) for b, k, hw in z)
        else:
            h = z + .018 * math.sin(a + .7) + .009 * math.sin(3 * a + 2.0)
        low = np.nonzero(c[:, 2] < h)[0]
        e = P.shape[1] - 1.0 if not len(low) or not low[0] else low[0] - (h - c[low[0], 2]) / (c[low[0] - 1, 2] - c[low[0], 2])
        j = np.linspace(0, e, P.shape[1])
        out[i] = np.stack([np.interp(j, np.arange(P.shape[1]), c[:, q]) for q in range(3)], 1)
    return out


def finer(P):
    """Twice the grid: Catmull-Rom midpoints round the body and down it."""
    def fine(A, closed):
        a, b, c, d = (np.roll(A, 1, 0), A, np.roll(A, -1, 0), np.roll(A, -2, 0))
        mid = (-a + 9 * b + 9 * c - d) / 16
        if not closed:
            mid[0], mid[-2], mid = (A[0] + A[1]) / 2, (A[-2] + A[-1]) / 2, mid[:-1]
        out = np.empty((len(A) + len(mid), *A.shape[1:]))
        out[::2], out[1::2] = A, mid
        return out
    return fine(fine(P.astype(float), True).transpose(1, 0, 2), False).transpose(1, 0, 2)


def crisp(P, seed, pack, amp=.55):
    """A closer look at a simulated sheet: twice the grid, then what the solver was too coarse for. A few long soft folds hang from
    the shoulder points, the lifted elbow and the pack straps, and the film keeps, faintly, the creases it was packed with. Nothing here is sharp or evenly spaced: narrow ridges side by side read as pleated foil."""
    P = finer(P)
    tu, tv = np.roll(P, -1, 0) - np.roll(P, 1, 0), np.gradient(P, axis=1)
    N = np.cross(tu, tv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    N *= np.sign((N[..., :2] * P[..., :2]).sum(-1, keepdims=True) + 1e-9)
    r = random.Random(seed * 5 + 2)
    d = np.zeros(P.shape[:2])
    pts = [(.02, s * .185, 1.375, r.randint(3, 5), 1.0, .46) for s in (-1, 1)] + [(.09, r.choice((-1, 1)) * .235, 1.09, 4, .9, .34)]
    if pack:
        pts += [(x, s * .108, z, 5, .60, .20) for s in (-1, 1) for x, z in ((.13, 1.32), (-.11, 1.41))] + [(-.20, s * .15, .94, 4, .9, .30) for s in (-1, 1)]
    a_ = np.arctan2(P[..., 1], P[..., 0])
    for x, y, z, n, k, L in pts:
        du = np.remainder(a_ - math.atan2(y, x) + math.pi, 2 * math.pi) - math.pi
        u, v = du * .24, P[..., 2] - z
        q = np.hypot(u, v); th = np.arctan2(v, u)
        fan = np.sin(n * th + r.uniform(0, 6.3) + 1.2 * np.sin(2 * th + r.uniform(0, 6.3)))
        d += k * .0085 * fan * np.minimum(q / .12, 1) ** 1.5 * np.exp(-(q / L) ** 1.6)
    hang = [(r.uniform(-math.pi, math.pi), r.uniform(.16, .30), r.uniform(.55, 1.0), r.uniform(-.35, .35), r.uniform(.72, 1.25)) for _ in range(8)]      # where the sheet hangs free it falls in a handful of soft folds, no two as wide, as deep or as long, none quite upright
    for a0, w, k, lean, z0 in hang:
        t = np.clip((z0 - P[..., 2]) / .75, 0, 1); t = t * t * (3 - 2 * t)
        du = np.remainder(a_ - a0 - lean * (z0 - P[..., 2]) + math.pi, 2 * math.pi) - math.pi
        d += k * .036 * t * (np.exp(-(du / w) ** 2) - .45 * np.exp(-((np.abs(du) - 1.7 * w) / (.8 * w)) ** 2))
    s1, s2 = r.uniform(0, 50), r.uniform(0, 50)
    from mathutils import noise
    for i in range(P.shape[0]):
        for j in range(4, P.shape[1]):
            x, y, z = P[i, j]
            n1 = noise.noise(Vector((x * 3.4 + s1, y * 3.4, z * 1.1 + 1.3 * math.sin(x * 3 + s2))))
            n2 = noise.noise(Vector((x * 9 + 1.3 * z, y * 9 + s2, z * 5.5 + s1)))
            d[i, j] += .0130 * n1 + .0020 * (.30 - abs(n2) * 1.7)
    d *= amp * np.clip((np.arange(P.shape[1]) - 3) / 8, 0, 1)
    return P + N * d[..., None]


def tailored(P, fall):
    """What the solver leaves out of a cape seen from close by. It holds film off the body all round like a bell; wet PVC lies on the shoulders, is drawn tight from there to the elbow that carries it, breaks over that elbow and hangs from
    it plumb, in a few folds that begin where it is held. `fall`: slim (how close it comes to the body, 1 as the shoulders are wide), elbows (bearing deg, height, reach m, and how much of that the film keeps below it: half, or next to none where a fist holds it up and it drops in under that), folds (bearing and height where one begins, where it ends, half its
    width in m at either end, how proud) and nips (short creases: bearing, height, slope, length, depth)."""
    P = P.astype(float)
    P[..., 2] = .15 * P[..., 2] + .85 * np.minimum.accumulate(P[..., 2], axis=1)      # where the solver left the film doubled up on itself like a blister, it lies down
    z = P[..., 2]; R = np.hypot(P[..., 0], P[..., 1]); a = np.arctan2(P[..., 1], P[..., 0])
    away = lambda b: np.remainder(a - np.radians(b) + math.pi, 2 * math.pi) - math.pi
    H = (.25, .45, .70, .95, 1.10, 1.22, 1.32, 1.38, 1.42, 1.45, 1.475)
    side, front = (np.interp(z, H, v) * fall["slim"] for v in ((.330, .310, .285, .270, .268, .262, .240, .205, .160, .105, .075), (.315, .290, .258, .235, .228, .215, .185, .150, .120, .090, .072)))
    room = np.sqrt((side * np.sin(a)) ** 2 + (front * np.cos(a)) ** 2)
    for b, ze, reach, *keep in fall["elbows"]:
        up = np.exp(-(np.clip(z - ze, 0, 9) / .092) ** 1.30)      # taut from the shoulder: next to straight, a little hollow
        room = room + reach * np.exp(-(away(b) / .44) ** 2) * np.where(z > ze, up, 1 - (1 - (keep[0] if keep else .50)) * np.clip((ze - z) / .24, 0, 1) ** .85)
    over = R - room
    R2 = room + np.where(over > 0, .16 * over, over)          # what stands further out than that comes in, all but a sixth of it
    k = .010; R2 = np.where(np.abs(over) < k, room + over - .84 * (over + k) ** 2 / (4 * k), R2)      # (and eases into it: no edge where it begins)
    d = np.zeros_like(R)
    for b0, z0, b1, z1, w0, w1, proud, *steep in fall["folds"]:       # a ridge with a rounded crest and a wider hollow on one side of it: film folds over, it does not ripple
        t = np.clip((z0 - z) / (z0 - z1), 0, 1)
        u = away(b0 + (b1 - b0) * t ** .85) * R2 / (w0 + (w1 - w0) * t)
        if steep:                                             # one that has fallen over: next to a wall on this side (+1 to its right as one looks at it), a long slope on the other
            u = u * (1.18 + .46 * np.tanh(2.2 * u * steep[0]))
        on = np.clip((z0 + .03 - z) / .16, 0, 1); on = on * on * (3 - 2 * on) * (1 - .35 * np.clip((z1 + .12 - z) / .12, 0, 1))
        d += proud * on * (np.exp(-np.abs(u) ** 1.7) - .62 * np.exp(-((u - 1.75) / .85) ** 2) - .30 * np.exp(-((u + 1.9) / 1.1) ** 2))
    for b, ze, slope, l, h in fall["nips"]:
        u, v = away(b) * R2, z - ze
        c, q = math.cos(math.radians(slope)), math.sin(math.radians(slope)); u, v = u * c + v * q, -u * q + v * c
        v = v - .9 * u * u / l
        d += h * np.exp(-(u / (.5 * l)) ** 4) * (np.exp(-np.abs(v / .009) ** 1.4) - .8 * np.exp(-((v + .020) / .012) ** 2))
    R2 = np.maximum(R2 + d * np.clip((1.45 - z) / .07, 0, 1), np.minimum(R, .060))
    P[..., :2] *= (R2 / np.maximum(R, 1e-6))[..., None]
    l = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1)      # the rows it had, spread evenly over what is left
    l = l * .85 + .15 * l[:, -1:] * np.linspace(0, 1, P.shape[1])[None]
    for i in range(len(P)):
        t = np.linspace(0, l[i, -1], P.shape[1])
        P[i] = np.stack([np.interp(t, l[i], P[i, :, q]) for q in range(3)], 1)
    for _ in range(2):
        P[:, 1:-1] = .5 * P[:, 1:-1] + .25 * (P[:, :-2] + P[:, 2:]); P = .5 * P + .25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    return P


def hemmed(P, seed, k=1.0, still=True):
    """The last half metre of a cape. Nothing that hangs free in wind and rain ends in a ruled line: the film swings out on the lee side and is blown against the shins on the other, falls from the knees in a handful of flutes that open towards
    the hem, none as wide or as deep as the next, breaks across where a knee or the wet weight of it stops a fold, and its edge rises and dips with all of that. The same for every pose, column by column, so strides still blend."""
    r = random.Random(seed * 29 + 3); P = P.astype(float); z, R = P[..., 2], np.hypot(P[..., 0], P[..., 1])
    a = 2 * math.pi * np.arange(len(P))[:, None] / len(P) + math.atan2(P[0, -1, 1], P[0, -1, 0]); a = a if np.cross(P[0, -1, :2], P[len(P) // 8, -1, :2]) > 0 else -a      # the bearing each column was cut for
    away = lambda b: np.remainder(a - b + math.pi, 2 * math.pi) - math.pi
    up = z - z[:, -1:]; wind = r.uniform(-math.pi, math.pi); d = .020 * k * np.cos(away(wind)) * np.clip(1 - up / .52, 0, 1) ** 1.5
    b = r.uniform(0, 6.28); end = b + 2 * math.pi
    while b < end - .25:
        w, high, h, lean = r.uniform(.085, .190), r.uniform(.20, .56), r.uniform(.011, .027) * k, r.uniform(-.55, .55)
        t = np.clip(1 - up / high, 0, 1); t = t * t * (3 - 2 * t); u = away(b + lean * up) / (w * (.62 + .38 * t))
        d = d + h * t * (np.exp(-np.abs(u) ** 1.8) - .50 * np.exp(-((u - 1.7) / .9) ** 2))
        b += w * r.uniform(2.3, 4.3)
    for _ in range(6 if still else 3):                        # where a fold is stopped: short, slanting, a finger wide
        b0, z0, sl, l, h = r.uniform(-math.pi, math.pi), r.uniform(.12, .46), math.radians(r.choice((-1, 1)) * r.uniform(18, 58)), r.uniform(.10, .22), r.uniform(.004, .0085) * k
        u, v = away(b0) * R, up - z0; u, v = u * math.cos(sl) + v * math.sin(sl), -u * math.sin(sl) + v * math.cos(sl); v = v - .8 * u * u / l
        d = d + h * np.exp(-(u / (.5 * l)) ** 4) * (np.exp(-np.abs(v / .013) ** 1.6) - .8 * np.exp(-((v + .028) / .017) ** 2))
    d = np.maximum(d, -.012 * k)
    p = [r.uniform(0, 6.28) for _ in range(5)]; lift = k * sum(h * np.sin(n * a + q) for h, n, q in zip((.0150, .0105, .0085, .0050, .0035), (1, 2, 3, 5, 8), p)) + .42 * d[:, -1:]
    lift = np.maximum(lift, -.024 * k)
    P[..., :2] *= (1 + d / np.maximum(R, .05))[..., None]; P[..., 2] += lift * np.clip(1 - up / .40, 0, 1) ** 1.4
    return P


def bearings(P):
    """The bearing each column of a cape was cut for, whatever the wind and the stride have made of it since: a fold that goes by it stays on its piece of film from pose to pose."""
    a = 2 * math.pi * np.arange(len(P))[:, None] / len(P) + math.atan2(P[0, -1, 1], P[0, -1, 0])
    return a if np.cross(P[0, -1, :2], P[len(P) // 8, -1, :2]) > 0 else 2 * a[0] - a


def gathered(P, seed, k=1.0, slim=.0):
    """Three metres of film round a body a metre round have to go somewhere. A cape that only widens to its hem is a cone of sheet metal; wet PVC takes itself up: it falls from the shoulders in a dozen gathers, some from the yoke, some only from the
    hip, each a blunt crest over a tight hollow, no two as wide, as deep or as upright, two here and there run into one on the way down. Between them it comes in to the body (`slim`: by how much of its breadth at the hem). And because every gather takes
    up length, the hem goes with them: higher where the film stands out, lower in between, and it hangs down by a hand in the three or four corners the sheet was cut with. `k`: how deep."""
    r = random.Random(seed * 31 + 17); P = P.astype(float); z, R = P[..., 2], np.hypot(P[..., 0], P[..., 1]); a = bearings(P)
    away = lambda b: np.remainder(a - b + math.pi, 2 * math.pi) - math.pi; ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    foot = float(z[:, -1].mean()); t = np.clip((1.33 - z) / (1.33 - foot), 0, 1.15); d, b = np.zeros_like(R), r.uniform(0, 6.28); end = b + 2 * math.pi
    while b < end - .18:
        w = r.choice((r.uniform(.075, .115), r.uniform(.105, .180))); t0 = r.choice((-.02, .05, .16, .38)) + r.uniform(0, .10); h = r.uniform(.022, .044) * (.66 + 2.6 * w) * k; lean = r.uniform(-.30, .30); bow = r.uniform(-.10, .10)
        on = np.clip((t - t0) / (1.02 - t0), 0, 1.1); on = on * on / (on + .16) * 1.16; on = on * (1 - r.uniform(0, .35) * ease((t - .80) / .25)); u = away(b + lean * (t - .6) + bow * np.sin(np.pi * t)) / (w * (.78 + .34 * t)); u = u * (1.10 + .26 * np.tanh(1.8 * u) * r.choice((-1, 1)))
        d = d + h * on * (np.exp(-np.sqrt(u * u + .05) ** 1.45 + .11) - .74 * np.exp(-((u - 1.66) / .70) ** 2) - .56 * np.exp(-((u + 1.68) / .76) ** 2))
        b += w * r.uniform(2.5, 3.9)
    d = np.where(d < 0, -.036 * k * np.tanh(-d / (.036 * k)), .070 * np.tanh(d / .070))      # neither a pipe nor a wing
    p = [r.uniform(0, 6.28) for _ in range(3)]; hem_ = k ** .5; low = hem_ * (.017 * np.sin(a + p[0]) + .012 * np.sin(2 * a + p[1]) + .010 * np.sin(5 * a + p[2])); c = r.uniform(0, 6.28)
    for i in range(r.choice((3, 4))):
        c += r.uniform(1.25, 2.05); low = low - hem_ * r.uniform(.020, .046) * np.exp(-np.abs(away(c) / r.uniform(.20, .34)) ** 1.5)
    P[..., :2] *= (1 + (d - slim * R * ease((t - .15) / .85)) / np.maximum(R, .05))[..., None]
    P[..., 2] += (low + .80 * d[:, -1:]) * np.clip(1 - (z - z[:, -1:]) / .46, 0, 1) ** 1.5
    return P


def off_the_legs(P, legs, stride, seed, air=.009):
    """Film lies against a knee and a shin, it is never cut by them: where one of the trouser legs he really wears (shod) comes through the sheet or near it, the sheet goes round it in one soft swell."""
    from mathutils.bvhtree import BVHTree
    q = Geo(); P = P.astype(float); R = np.maximum(np.hypot(P[..., 0], P[..., 1]), 1e-6); D = np.zeros_like(R)
    for s in (-1, 1):
        wear(q, shank(s, legs[s], stride), s, M("trouser"), seed)
    tree = BVHTree.FromPolygons(np.concatenate(q.v).tolist(), [tuple(f) for f in q.f])
    for i, k in zip(*np.nonzero(P[..., 2] < .93)):
        u = Vector((P[i, k, 0] / R[i, k], P[i, k, 1] / R[i, k], 0)); h = tree.ray_cast(Vector((0, 0, P[i, k, 2])) + u * .7, -u, .7)[3]
        D[i, k] = .7 - h if h is not None else 0
    n = 3 if len(P) < 300 else 5; W_ = np.concatenate([D[-3 * n:], D, D[:3 * n]]); W_ = np.maximum(spread_(W_, n), spread_(W_, 1))[3 * n:-3 * n]; want = np.maximum(W_, D) + air
    P[..., :2] *= (np.where(want > air, want + .006 * np.logaddexp(0, (R - want) / .006), R) / R)[..., None]
    return P


def drawn(P, pulls, presses=(), a=None):
    """Weight, drawn into a cape. `pulls`: folds that begin where the film is held and die where nothing holds it any more, each (bearing deg and height of its one end, of its other, how far it bows to the left of that way in m, half its width in m
    at either end, how proud it stands): a crest no thicker than the film folded on itself, a hollow close under it on one side and a shallow one on the other, fading out at both ends. They may lie aslant, cross one another and hang between two points
    like a swag. `presses`: where something under or on the film holds it out or lets it fall in (bearing deg, height, half width deg, half height m, how far out). `a`: the bearing of every column, for those who walk: then a fold stays on its piece of
    film from stride to stride."""
    P = P.astype(float); z, R = P[..., 2], np.hypot(P[..., 0], P[..., 1]); a = np.arctan2(P[..., 1], P[..., 0]) if a is None else a; d = np.zeros_like(R)
    away = lambda b: np.remainder(a - math.radians(b) + math.pi, 2 * math.pi) - math.pi
    for b, h, wb, wh, k in presses:
        d = d + k * np.exp(-(away(b) / math.radians(wb)) ** 2 - ((z - h) / wh) ** 2)
    for b0, z0, b1, z1, bow, w0, w1, k in pulls:
        x, y = math.radians(b1 - b0) * .30, z1 - z0; l = math.hypot(x, y); x, y = x / l, y / l
        u, v = away(b0) * .30, z - z0; t = (u * x + v * y) / l; e = -u * y + v * x - bow * 4 * np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1)); w = w0 + (w1 - w0) * np.clip(t, 0, 1); q = np.abs(e) / w
        on = np.clip((t + .04) / .16, 0, 1); off = np.clip((1.04 - t) / .34, 0, 1); on = on * on * (3 - 2 * on) * off * off * (3 - 2 * off)
        d = d + k * on * (np.exp(-np.sqrt(q * q + .10) ** 1.45 + .19) - .50 * np.exp(-((e / w - 1.9) / .95) ** 2) - .24 * np.exp(-((e / w + 2.1) / 1.15) ** 2))
    d = d * np.clip((1.40 - z) / .10, 0, 1)
    P[..., :2] *= (np.maximum(R + d, np.minimum(R, .070)) / np.maximum(R, 1e-6))[..., None]
    return ironed(P, 4)                                       # no fold runs along the grid: what its steps leave on a slanting one goes, the fold stays


def strained(seed, n=7):
    """Pulls for one of the crowd, out of his own dice: from the points of the shoulders, an elbow and the hips aslant to the hem, two across where a knee stops them. Nothing is repeated round him."""
    r, out = random.Random(seed * 37 + 11), []
    b = r.uniform(-180, 180)
    for i in range(n):
        b += r.uniform(36, 66); z0 = r.choice((1.36, 1.22, 1.04, .92)) + r.uniform(-.05, .05); l = r.uniform(.34, .62)
        out.append((b, z0, b + r.choice((-1, 1)) * r.uniform(12, 46), z0 - l, r.uniform(-.045, .045), r.uniform(.017, .023), r.uniform(.026, .040), r.uniform(.013, .022)))
    for i in range(3):
        b0, z0 = r.uniform(-180, 180), r.uniform(.44, .72); out.append((b0, z0, b0 + r.choice((-1, 1)) * r.uniform(30, 52), z0 + r.uniform(-.09, .09), r.uniform(.015, .045) * r.choice((-1, 1)), .018, .026, r.uniform(.009, .014)))
    return out


def welted(g, P, mt, cols):
    """Where a cape is welded: a flat lap a finger wide from the collar over the shoulder to the hem down each of the columns `cols`, and the turned hem itself."""
    n = P * (1, 1, 0) + (0, 0, .08); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    two = [(9.0, 9.0)]
    for i in cols:
        Q = np.array([P[(i + k) % len(P), 5:] + n[(i + k) % len(P), 5:] * h for k, h in ((-2, -.001), (-1, .0014), (0, .0018), (1, .0014), (2, -.001))])
        g.grid(Q, mt, uv=[two * Q.shape[1]] * len(Q))
    Q = np.array([P[:, j] + n[:, j] * h for j, h in ((-4, -.0008), (-4, .0012), (-2, .0016), (-1, .0012), (-1, -.0010))])
    g.grid(Q, mt, closed_v=True, uv=[two * (Q.shape[1] + 1)] * len(Q))


def thrown_back(g, mt, over, seed, long_, wide=0.0, snug=0.0):
    """A hood nobody wears: an empty bag of film, laid back. It rolls over loosely at the neck and lies down on the shoulders and between them (`over`: what it lies on) in two or three broad flat laps, each a hand's breadth and hung like a
    swag from one side of the neck to the other, its rim turned under. No crumple: thin film polished by the rain turns every ridge finer than a finger into a white scratch. `long_`: how far down the back its tip comes; `wide`: how much further from the neck its roll stands; `snug` (0..1): how close it has sunk against the nape,
    limp and a little lower on one side, so that from there the line of the back goes straight on down. A stiff one stands off it like a horse collar."""
    r = random.Random(seed * 41 + 5); p1, p2, p3 = (r.uniform(0, 6.28) for _ in range(3)); lop = r.uniform(-.25, .25)
    n, m = 121, 44
    A = np.radians(np.linspace(40, 320, n)); D = np.stack([np.cos(A), np.sin(A), 0 * A], 1)
    bk = np.clip(-np.cos(A - lop), 0, 1)
    L = .040 + .030 * np.sin(A) ** 2 + (long_ - .040) * bk ** 1.3
    q = np.array([over.find_nearest(Vector(((.094 - .012 * snug) * d[0] - .010, (.098 - .006 * snug) * d[1], 1.462)))[0] for d in D])
    rows, ways_ = [q], []
    for _ in range(m):                                        # down over the shoulders, a step at a time
        N = np.array([over.find_nearest(Vector(p))[1] for p in q]); N *= np.sign((N * (D + (0, 0, .6))).sum(1, keepdims=True))
        for _ in range(16):
            N[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4
        N /= np.linalg.norm(N, axis=1, keepdims=True); ways_.append(N)
        t = D * .55 + (0, 0, -1.0); t = t - (t * N).sum(1, keepdims=True) * N; t /= np.linalg.norm(t, axis=1, keepdims=True)
        q = q + t * (L / m)[:, None]
        q = np.array([over.find_nearest(Vector(p))[0] for p in q])
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        rows.append(q)
    ways_.append(ways_[-1]); S_, N = np.array(rows), np.array(ways_)      # (m + 1, n, 3)
    t = np.linspace(0, 1, m + 1)[:, None]; b_, a_ = bk[None], A[None]
    sag = t * (1.10 - .45 * b_ ** 1.2) + .035 * np.sin(a_ * 2 + p1) * b_      # one lap is one value of this: low in the middle of the back, high at the sides of the neck
    lap = lambda c, up, dn: np.exp(-np.abs(np.where(sag < c, (sag - c) / up, (sag - c) / dn)) ** 2.0)      # it rises slowly from under the one above and turns in underneath
    laps = ((.17, .13, .085, .0095), (.42, .13, .080, .0110), (.69, .12, .075, .0080)) if long_ > .15 else ((.20, .14, .09, .0100), (.52, .15, .09, .0085))      # what hangs over a pack is shorter by one
    h = .0095 + .0045 * np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)) + b_ ** .8 * sum(k * (1 + .22 * math.sin(p2 + 2.1 * i)) * lap(c + .03 * math.sin(p3 + 1.7 * i), up, dn) for i, (c, up, dn, k) in enumerate(laps))
    h = h + .0022 * np.sin(2 * a_ + 2.2 * t + p3) * t * (1 - t) * 4
    h = h + (.0150 if long_ > .15 else .0110) * b_ ** 1.6 * np.exp(-((t - .40) / .30) ** 2)      # there is a head's room in it still: it bags between the shoulders
    for k in range(4):                                        # and is drawn from either side of the neck to the low point of the bag: two soft pulls on each side, no two alike
        sd = 1 if k % 2 else -1; w0 = math.pi - sd * (1.15 - .42 * (k // 2) + r.uniform(-.10, .10)); u = (a_ - (w0 + sd * (.62 - .14 * (k // 2)) * t ** .8)) / (.110 + .03 * (k // 2))
        h = h + r.uniform(.0030, .0052) * np.clip(t / .12, 0, 1) * np.clip((.92 - t) / .35, 0, 1) * (np.exp(-np.abs(u) ** 1.8) - .6 * np.exp(-((u - sd * 1.7) / .9) ** 2))
    h = h * (1 - .32 * t ** 4) * (1 - snug * b_ * (.62 * np.exp(-(t / .42) ** 2) + .18))
    top = S_ + N * h[..., None]
    f = np.linspace(0, math.pi, 7)[1:]                        # its rim: folded round, and a hand's breadth of the layer below
    w, dn = N[-1], S_[-1] - S_[-3]; dn /= np.linalg.norm(dn, axis=1, keepdims=True); hh = h[-1][:, None] / 2 - .0006
    rim = [S_[-1] + w * (hh + .0006) + w * hh * math.cos(x) + dn * hh * math.sin(x) for x in f]
    neck = []
    for rr, zz in ((.0610, 1.444), (.0632, 1.462), (.0662, 1.478), (.0705, 1.4885), (.0762, 1.4925), (.0826, 1.4895), (.0885, 1.4815)):      # from inside the collar up and over: a loose roll, not a stand
        o_ = max(0.0, (rr - .0632) / .0253)
        zz = zz - .019 * (1 - bk) - (.0042 * np.sin(A * 2 + p2) + .0026 * np.sin(A * 5 + p1)) * (rr > .064) - .0050 * o_ * bk; rr = rr + wide + .0100 * o_ * bk ** 1.5 + .0016 * np.sin(A * 4 + p3) * o_
        if snug:
            rr = .0632 + wide + (rr - .0632 - wide) * (1 - .62 * snug * bk ** .6) if o_ else rr; zz = zz + snug * bk ** .8 * (.0090 - (.0040 * (1 + np.sin(A + p1)) + .0030 * np.sin(3 * A + p2)) * o_ ** .5)
        neck.append(np.stack([rr * np.cos(A) * 1.10 - .014, rr * np.sin(A) * 1.06, zz], 1))
    G = np.array([*neck, *top[2:], *rim])
    for _ in range(3):
        G[1:-1] = .5 * G[1:-1] + .25 * (G[:-2] + G[2:]); G[:, 1:-1] = .5 * G[:, 1:-1] + .25 * (G[:, :-2] + G[:, 2:])
    G = G.transpose(1, 0, 2)
    g.grid(G, mt, uv=[[(12.0, 9.0)] * G.shape[1]] * len(G))      # its lining is what one sees (core/mats.py poncho: over 8 lined, over 11 the inside of it)
    for e in (G[0], G[-1]):
        g.tube([tuple(p) for p in e[:-2]], .0026, mt, 6)
        c = e[10]; o = c * (1, 1, 0); o = o / np.linalg.norm(o)      # drawcord ends
        g.tube([tuple(c + o * .004), tuple(c + o * .012 + (0, 0, -.030)), tuple(c + o * .016 + (0, 0, -.078))], .0018, M("lace"), 5)
    return G


def wear(g, C, side, mat, seed, let_out=1.0):
    """One leg of the scanned jeans (core/garments.py) on a posed leg: C runs from hip to ankle. Same vertices for every pose, so strides can be shape keys."""
    V, F, U = garments.leg(side, MIX[seed % len(MIX)], levels=1)
    C = np.asarray(C, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    q = (1 - V[:, 2]) * s[-1] * 1.035                         # the hem breaks over the shoe
    P = np.stack([np.interp(q, s, C[:, i]) for i in range(3)], 1)
    P += np.maximum(q - s[-1], 0)[:, None] * (C[-1] - C[-2]) / np.linalg.norm(C[-1] - C[-2])
    tan = np.gradient(C, axis=0)
    t = -np.stack([np.interp(q, s, tan[:, i]) for i in range(3)], 1); t /= np.linalg.norm(t, axis=1, keepdims=True)
    f = np.array((1.0, 0, 0)) - t * t[:, :1]; f /= np.linalg.norm(f, axis=1, keepdims=True)
    l = np.cross(t, f)
    k = np.clip((q / s[-1] - .45) / .40, 0, 1)[:, None]       # wet cuffs hang wide and heavy, down over the heel of the shoe: a fifth more cloth from the calf on
    g.add(P + (f * V[:, :1] + l * V[:, 1:2]) * (let_out + .21 * k * k * (3 - 2 * k)), F, mat, U, True)


def strap(up=0.0, wide=0.0):
    """Left shoulder strap of a daypack, from the top corner of the bag over the shoulder and down the chest: `up`, how much higher the bag is worn; `wide`, how much further out it crosses the shoulder (a raised hood takes the place by the neck)."""
    return ((-.172, .082 + .3 * wide, 1.262 + up), (-.128, .096 + .6 * wide, 1.350 + .6 * up), (-.060, .111 + wide, 1.446), (.058, .113 + wide, 1.424), (.150, .112 + .4 * wide, 1.30), (.166, .108, 1.22))


WEBBING = ((.12, .150, 1.06), (.0, .185, .99), (-.12, .160, .985))      # and what goes back from it round the ribs


def straps(P, pack, wide=0.0):
    """The pack's harness bites into the cape: a groove a hand wide under each strap, the film bunched up along both its edges."""
    if not pack:
        return P
    S_ = np.array(strap(0.0, wide) + WEBBING)
    pts = np.concatenate([S_[:-1] + (S_[1:] - S_[:-1]) * t for t in np.linspace(0, 1, 12, endpoint=False)])
    pts = np.concatenate([pts, pts * (1, -1, 1)])
    Q = P.reshape(-1, 3)
    d = np.full(len(Q), 9.0)
    for a in range(0, len(Q), 20000):
        q = Q[a:a + 20000]
        d[a:a + 20000] = np.sqrt(((q[:, None] - pts[None]) ** 2).sum(-1)).min(1)
    n = Q * (1, 1, 0); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    slack = .5 + .5 * np.sin(41 * Q[:, 2] + 9 * Q[:, 1] + 3.0 * np.sin(17 * Q[:, 2] + 5 * Q[:, 0]))      # the film is gathered under the webbing by handfuls, not rolled like a seam
    k = -.0215 * np.exp(-(d / .0235) ** 2) + (.0085 + (.0105 * slack - .0025) * np.clip((1.36 - Q[:, 2]) / .07, 0, 1)) * np.exp(-((d - .047) / .0145) ** 2)      # (none of it up where a hood lies over the strap)
    up = np.clip((Q[:, 2] - .9) / .1, 0, 1)
    return (Q + n * (k * up)[:, None]).reshape(P.shape)


# a trainer in slices, from the welt to the collar: height, its heel and its toe (m along the foot, ankle at 0), how wide against the sole. The heel counter stands all but upright, the vamp runs down from the tongue to a low toe box
UPPER = np.array(((.018, -.0855, .1800, 1.00), (.026, -.0880, .1810, 1.01), (.034, -.0890, .1780, 1.00), (.041, -.0888, .1690, .975), (.046, -.0880, .1540, .945), (.050, -.0872, .1350, .925), (.054, -.0864, .1140, .905), (.059, -.0855, .0920, .895),
                  (.063, -.0840, .0770, .900), (.067, -.0825, .0650, .915), (.071, -.0812, .0560, .940), (.075, -.0808, .0490, .965), (.0775, -.0800, .0460, .955), (.0785, -.0775, .0430, .905), (.0750, -.0745, .0400, .850), (.0620, -.0735, .0390, .830)))
LINING = 13                                                   # from this slice on it is the inside of the collar
TRIM = {"shoe_white": ("shoe_dark", "trim_black", "shoe_dark", "lace")}      # by upper: midsole, tread, heel tab and stripes, laces. A pale shoe on a pale sole is a lump of clay at three metres


def shank(s, leg, stride):
    """The line a trouser leg follows from the hip to the ankle, for one leg of a stance (shod)."""
    dx, lift, _, *more = leg; out_ = more[0] if more else 0.0
    knee = (dx * .45 + (.05 + .7 * lift if stride or lift else 0), s * (.080 + .6 * out_), .50 + .5 * lift)
    ankle = (dx - .020 - .012 * (lift > 0), s * (.085 + out_), .075 + lift)
    return np.array([np.array((0, s * .075, .86)) * (1 - t) ** 2 + 2 * np.array(knee) * t * (1 - t) + np.array(ankle) * t * t for t in np.linspace(0, 1, 14)])


def shod(g, pose, seed, trousers, shoes, r, legs=None, stride=0.0, bob=0.0):
    """Jeans and shoes on both legs of a stance. A leg is (dx, lift, pitch) and, for those who stand at their ease, how far out it is set (m) and how far its toes are turned out (degrees)."""
    legs = legs or {s: (*pose[s], 0.0) for s in (-1, 1)}
    tm, sm = M(trousers), M(shoes)
    mid, tread, tab, lace = (M(n) for n in TRIM.get(shoes, ("trim_black", "trim_black", "trim_black", "lace")))
    for s in (-1, 1):
        dx, lift, pit, *more = legs[s]
        out_, turn = more or (0.0, 0.0)
        toe = r.uniform(-9, 9) + s * turn
        wear(g, shank(s, legs[s], stride), s, tm, seed)
        m = T(dx, s * (.085 + out_), .012 + lift - bob) @ Ry(pit) @ Rz(toe)

        def ring(x0, x1, k, n=44):                            # one closed outline, heel to toe and back: half round behind, fullest at the ball and there straighter on the inside, a blunt toe
            P = []
            for b in np.linspace(0, 2 * math.pi, n, endpoint=False):
                t, side = .5 - .5 * math.cos(b), 1 if b < math.pi else -1
                x = x0 + (x1 - x0) * t
                w = .0335 + (.0150 - .006 * (s * side < 0)) * math.sin(math.pi * min(1, max(0, ((x + .088) / .272 - .22) / .88)) ** .9)
                he, to = .034 / (x1 - x0), .056 / (x1 - x0)
                e = math.sqrt(max(0, 1 - max(0, (he - t) / he) ** 2)) * math.sqrt(max(0, 1 - max(0, (t - 1 + to) / to) ** 2.3))
                P.append((x, side * w * e * k))
            return np.array(P)
        L = np.array([np.c_[ring(x0, x1, k), np.full(44, z)] for z, x0, x1, k in UPPER])
        g.grid(L[:LINING + 1], sm, closed_v=True, M=m, flip=False)
        g.grid(L[LINING:], M("trim_black"), closed_v=True, M=m, flip=False)
        for z0, z1, o0, o1, mt in ((-.0085, .0030, .0010, .0024, tread), (.0030, .0215, .0040, .0034, mid)):      # tread, then the wall of the midsole, a welt's breadth proud of the upper; its top edge rolls in to it
            R = [np.c_[ring(-.0885 - o, .1825 + o, 1 + o / .036), np.full(44, z)] for z, o in ((z0, o0 - .006), (z0, o0), (z1, o1), (z1 + .0008, o1 - .0012), (z1 + .0008, -.006))]
            g.grid(R, mt, closed_v=True, M=m, flip=False)
        g.add(np.c_[ring(-.0885 + .005, .1825 - .005, .86), np.full(44, -.0085)], [tuple(range(44))], tread, None, False, m)

        def on(b, z, off):                                    # a point of the upper: how far round (0 heel, 22 toe), how high, how proud
            i = np.interp(z, UPPER[:LINING, 0], np.arange(LINING)); a_, f_ = min(int(i), LINING - 2), i - min(int(i), LINING - 2)
            c = lambda q: L[a_, int(q) % 44] * (1 - f_) + L[a_ + 1, int(q) % 44] * f_
            w = b - math.floor(b); q = c(math.floor(b)) * (1 - w) + c(math.floor(b) + 1) * w
            u = c(math.floor(b) + 1) - c(math.floor(b)); u = np.array((u[1], -u[0], 0)); u /= max(np.linalg.norm(u), 1e-9)
            return q + u * off * (1 if u @ (q * (1, 1, 0) - (.03, 0, 0)) > 0 else -1)
        g.grid([[on(b, z, .0012) for z in np.linspace(.022, .0770, 9)] for b in np.linspace(-3.4, 3.4, 9)], tab, M=m, flip=True)      # heel tab
        for side in (1, -1):
            for b0 in (12.2, 14.0, 15.8):                     # three stripes from the laces down and back to the welt
                g.grid([[on(side * (b0 - 2.6 * (1 - t) + e), .0215 + .0345 * t, .0009) for t in np.linspace(0, 1, 6)] for e in (-.40, .40)], tab, M=m, flip=side < 0)
        zt = lambda x: float(np.interp(-x, -UPPER[1:LINING - 1, 2], UPPER[1:LINING - 1, 0]))      # the ridge of the vamp
        g.grid([[(x, y, zt(x) + .0018 - 6.0 * y * y) for y in np.linspace(-.0165, .0165, 7)] for x in np.linspace(.046, .128, 9)], M("trim_black") if tab is not mid or shoes != "shoe_white" else sm, M=m)      # tongue
        for q_ in range(6):                                   # laces across it
            x_ = .052 + q_ * .0135
            g.tube([(x_ - .003, -.0215, zt(x_) - .0045), (x_, -.010, zt(x_) + .0030), (x_ + .001, 0, zt(x_) + .0040), (x_, .010, zt(x_) + .0030), (x_ + .003, .0215, zt(x_) - .0045)], .0021, lace, 5, M=m)


def rained_on(g, P, seed, n, up=.25):
    """Drops standing on a sheet or a bag where it faces the sky: n domes 2 to 5 mm across, thickest on the shoulders, the bigger ones drawn out down the slope."""
    r = np.random.default_rng(seed * 101 + 9)
    P = np.asarray(P, float)
    a, b, c = P[:-1, :-1], P[1:, :-1], P[:-1, 1:]
    N = np.cross(b - a, c - a); A = np.linalg.norm(N, axis=2); N = N / np.maximum(A, 1e-12)[..., None]
    mid = P.reshape(-1, 3).mean(0)
    N *= np.sign(((a - mid) * (1, 1, .4) * N).sum(-1, keepdims=True) + 1e-9)
    w = (A * np.clip(N[..., 2] - up + .30, .04, 1) ** 1.5 * (A > 1e-9)).ravel(); w /= w.sum()
    q = r.choice(len(w), n, p=w); i, j = np.unravel_index(q, A.shape)
    u, v = r.random((n, 1)), r.random((n, 1))
    o = a[i, j] + (b - a)[i, j] * u + (c - a)[i, j] * v * (1 - u)      # inside the cell's own triangle: on the cloth, not over it
    nn = N[i, j]
    dn = np.array((0, 0, -1.0)) + nn * nn[:, 2:]; l = np.linalg.norm(dn, axis=1, keepdims=True)
    dn = np.where(l > .05, dn / np.maximum(l, 1e-9), np.cross(nn, (1.0, 0, 0))); dn /= np.linalg.norm(dn, axis=1, keepdims=True)
    sd = np.cross(nn, dn)
    k = .0009 + .0016 * r.random((n, 1)) ** 2.4
    long = 1 + 1.1 * np.clip(l, 0, 1) * (k > .0018)
    ph = np.linspace(0, 2 * math.pi, 7, endpoint=False)
    V = [o[:, None] + k[:, None] * rr * (np.cos(ph)[None, :, None] * dn[:, None] * long[:, None] + np.sin(ph)[None, :, None] * sd[:, None]) + (k * h)[:, None] * nn[:, None] for rr, h in ((1.03, -.25), (.84, .38), (.44, .62))]
    V = np.concatenate([np.concatenate(V, 1), (o + nn * k * .70)[:, None]], 1).reshape(-1, 3)
    F = [f for m in range(0, 22 * n, 22) for t in range(7) for f in ((m + t, m + (t + 1) % 7, m + 7 + (t + 1) % 7, m + 7 + t), (m + 7 + t, m + 7 + (t + 1) % 7, m + 14 + (t + 1) % 7, m + 14 + t), (m + 14 + t, m + 14 + (t + 1) % 7, m + 21))]
    g.add(V, F, M("rain_drop"), None, True)


# daypacks by figure (seed): width, height and depth against the pattern, how far what is in it has slumped to the bottom, how much higher (m) it is worn, and how much closer (m) it lies to the back. Nobody in the far queue bought the same one;
# all of them grow away from the back they hang on, never into it
BAGS = {3: (1.07, .92, 1.10, 1.8, -.012), 5: (.86, .86, .90, .6, .058), 7: (.97, 1.02, .88, 2.3, -.056, .017)}
FRONTS = {1: "round", 5: "lid", 7: "tall"}                    # and no two of those who stand near each other the same face: one deep pocket under a long arched zip, a lid strapped down over the mouth, one tall pocket with its zip beside it; everybody else, two pouches


def satchel(g, mat, tree, seed, at=112, z=.845):
    """A shoulder bag instead of a pack, over the cape (`tree`): it hangs at the left hip, `at` degrees round from the front, its one strap drawn across back and chest to the other shoulder. A flap with two straps over a soft body."""
    b, bk, wb = M(mat), M("trim_black"), M("webbing")
    way = lambda a: Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    out_ = lambda a, h: (lambda q: q[3] if q[0] else .20)(tree.ray_cast(Vector((0, 0, h)), way(a)))
    r0 = float(np.mean([out_(at + da, z + dz) for da in (-22, 0, 22) for dz in (-.08, 0, .08)]))
    m = T(*(way(at) * (r0 + .042)).xy, z) @ Rz(at) @ Rx(-5) @ Ry(3)      # +X out of the hip, +Y towards his back
    hx, hy, hz = .052, .176, .132
    pw = lambda v, k: math.copysign(abs(v) ** k, v)
    def skin(a, v, grow=0.0):                                 # sagging, squarer at the foot than at the top
        c, q = math.cos(v), math.sin(v)
        k = 1 + .10 * -q
        return ((hx + grow) * pw(c, .55) * pw(math.cos(a), .55) * (1 + .18 * -q) + .0035 * math.sin(4 * a + 3 * v), (hy + grow) * pw(c, .34) * pw(math.sin(a), .42) * k, (hz + grow) * pw(q, .42) - .010 * (1 - (math.sin(a)) ** 2) * (q > 0))
    g.grid([[skin(a, v) for v in np.linspace(-math.pi / 2, math.pi / 2, 21)] for a in np.linspace(0, 2 * math.pi, 41)], b, M=m)
    top = [(-hx * .7, hz - .004), (-hx * .2, hz + .0035), (hx * .45, hz + .001), (hx + .003, hz * .72), (hx + .0085, hz * .30), (hx + .0100, -.030), (hx + .0095, -.052)]      # the flap: from the back edge over the top and two thirds down the front
    P = [[(x + .0025 * math.sin(9 * y + i), y * (1 + .02 * i / 6), h + (.012 * (abs(y) / hy) ** 3 if i == 6 else 0)) for i, (x, h) in enumerate(top)] for y in np.linspace(-hy * .985, hy * .985, 25)]
    g.grid(P, b, M=m, flip=True); g.tube([p[-1] for p in P], .0028, bk, 6, M=m)
    for y in (-.095, .095):
        g.grid([[(x + .0022, y + d, h) for x, h in top[3:] + [(hx + .0085, -.088)]] for d in (-.011, .011)], wb, M=m, flip=True)
        g.box((hx + .0125, y, -.040), (.006, .030, .022), M("alu"), m, bev=.0018)
    way_ = np.array(((at + 34, z + .118), (at + 48, z + .20), (at + 76, z + .335), (at + 104, z + .455), (at + 128, z + .545), (at + 148, z + .588), (at + 172, z + .588), (at + 200, z + .520), (at + 228, z + .400), (at + 262, z + .270), (at + 300, z + .165), (at + 324, z + .118)))
    t = np.linspace(0, len(way_) - 1, 78)
    A, H = (np.interp(t, np.arange(len(way_)), way_[:, k]) for k in (0, 1))
    for _ in range(6):
        A[1:-1], H[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4, (H[:-2] + 2 * H[1:-1] + H[2:]) / 4
    for i in range(len(A)):                                   # over the shoulder it lies where the shoulder is, and that one may be low
        while H[i] > 1.36 and not ((q := tree.ray_cast(Vector((0, 0, H[i])), way(A[i])))[0] and q[3] < .19):
            H[i] -= .006
    for _ in range(3):
        H[1:-1] = np.minimum(H[1:-1], (H[:-2] + 2 * H[1:-1] + H[2:]) / 4)
    P = np.array([way(a) * (out_(a, h) + .004) + Vector((0, 0, h)) for a, h in zip(A, H)])
    P[0], P[-1] = m @ Vector((-.004, hy * .93, hz * .72)), m @ Vector((-.004, -hy * .93, hz * .72))
    for _ in range(30):                                       # under load it spans every hollow
        Q = (P[:-2] + P[2:]) / 2
        far = np.linalg.norm(Q[:, :2], axis=1) > np.linalg.norm(P[1:-1, :2], axis=1)
        P[1:-1] = np.where(far[:, None], P[1:-1] * .4 + Q * .6, P[1:-1])
    tn = np.gradient(P, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    n = P * (1, 1, 0) + (0, 0, .10) * np.clip((P[:, 2:] - 1.30) / .12, 0, 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    sd = np.cross(tn, n); sd /= np.linalg.norm(sd, axis=1, keepdims=True); n = np.cross(sd, tn)
    g.grid([[p + q * w + k * h for w, h in ((-.019, -.002), (-.018, .0022), (.018, .0022), (.019, -.002))] for p, q, k in zip(P, sd, n)], wb)
    i = 60
    g.box((0, 0, 0), (.030, .046, .007), M("alu"), Matrix.Translation(P[i] + n[i] * .004) @ Matrix((tn[i], sd[i], np.cross(tn[i], sd[i]))).transposed().to_4x4(), bev=.002)      # slider


def figure(seed, mat, pack=None, hood_up=False, hair="short", shoes="shoe_dark", trousers="trouser", hem=.42, stride=0.0, phase=0.0, sheet=None, look=None, yoke=False, grid=STILL, stand=None, sling=None, neck=1.0, nape=0.0, snug=0.0):
    """Poncho figure facing +X, ~1.70 m tall: cloth-simulated PVC over real clothes.
    Topology is identical for every phase, so walk poses stack as shape keys."""
    r = random.Random(seed)
    g = Geo()
    ph = [r.uniform(0, 6.283) for _ in range(6)]
    pose = stand["feet"] if stand else stance(seed, stride, phase)
    legs = (stand or {}).get("legs") or {s: (*pose[s], leg_pose(phase + (.5 if s > 0 else 0), stride)[2]) for s in (-1, 1)}
    bob = -.012 * math.cos(4 * math.pi * phase) if stride else 0.0
    g.M = T(0, 0, bob)
    wide = .036 if hood_up else .012
    P = sheet if sheet is not None else straps(crisp(loosened(ironed(drapes(seed, hem, pack, stride, grid, stand)[0], 10 if grid == HERO else 7)), seed, bool(pack), .70 if grid == HERO else .80), pack and "fall" not in (stand or {}), wide)
    if "cut" in (stand or {}):
        P = cut(P, stand["cut"])
    if "hitch" in (stand or {}):
        P = cut(P, stand["hitch"])
    if "fall" in (stand or {}):
        P = straps(tailored(P, stand["fall"]), pack, wide)
    if stride:                                                # a gather is a hand wide: on the solver's own grid it would be three facets
        P = finer(P)
    P = hemmed(P, seed, (stand or {}).get("hem", 1.0), not stride)
    P = gathered(P, seed, *(stand or {}).get("gather", (2.35, .13) if stride else (2.0, .09)))
    if "load" in (stand or {}):
        P = drawn(P, *stand["load"])
    else:                                                     # columns keep their bearings from stride to stride (hemmed), and so do the folds
        P = drawn(P, strained(seed), a=bearings(P))
    P = off_the_legs(P, legs, stride, seed)
    look = look or (r.uniform(-3, 13), r.uniform(-24, 24) * (not stride), r.uniform(-6, 6))      # chin down against the rain, heads turned
    mt = M(mat)
    g.grid(P, mt, closed_u=True, flip=True)
    if grid == HERO:
        rained_on(g, P[:, 6:], seed, 1200)
        welted(g, P, mt, [int(len(P) * q) for q in (.27, .74)])
    # clothes under the sheet: seen through the wet PVC
    from mathutils.bvhtree import BVHTree
    nu, nv = P.shape[:2]
    tree = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), [(i * nv + j, (i + 1) % nu * nv + j, (i + 1) % nu * nv + j + 1, i * nv + j + 1) for i in range(nu) for j in range(nv - 1)])
    J_ = []
    for a in np.linspace(0, 2 * math.pi, 41):                 # jumper: always 14 mm inside the sheet, whatever fold lies against it
        row = []
        for z in np.linspace(1.455, .74, 30):
            zs = (.74, .80, .92, 1.10, 1.30, 1.36, 1.40, 1.46)      # shoulders close in to a crew neck that stays inside the lowered hood
            rr = 1.0
            d = Vector((np.interp(z, zs, (.086, .100, .092, .098, .098, .080, .050, .044)) * math.cos(a), np.interp(z, zs, (.143, .166, .152, .163, .160, .110, .054, .048)) * math.sin(a), 0))
            u = d.normalized()
            hit = min((h[3] for h in (tree.ray_cast(Vector((0, 0, z + dz)), Matrix.Rotation(t, 3, "Z") @ u) for t in (-.10, 0, .10) for dz in (-.012, 0, .012)) if h[0]), default=9)
            row.append(tuple(u * max(.020, min(rr * d.length, hit - .014)) + Vector((0, 0, z))))
        J_.append(row)
    g.grid(J_, M("jumper"))
    if yoke:                                                 # shoulder yoke: a second layer over the shoulders with a welted, scalloped edge
        nu_, nv_ = P.shape[:2]
        jy = np.array([np.interp(.335 + .030 * math.cos(2 * 2 * math.pi * i_ / nu_), np.cumsum(np.r_[0, np.linalg.norm(np.diff(P[i_], axis=0), axis=1)]), np.arange(nv_)) for i_ in range(nu_)])
        at_ = lambda A, i, q: A[i, int(q)] * (1 - q % 1) + A[i, min(int(q) + 1, nv_ - 1)] * (q % 1)
        n_ = P * (1, 1, 0); n_ = n_ / np.maximum(np.linalg.norm(n_, axis=2, keepdims=True), 1e-6)
        Y_ = np.array([[at_(P, i_, q) + (at_(n_, i_, q) * .8 + np.array((0, 0, .6))) * (.0030 + .0045 * (q / jy[i_]) ** 3) for q in np.linspace(2, jy[i_], 56)] for i_ in range(nu_)])
        g.grid(Y_, mt, closed_u=True, flip=True)
        g.tube([tuple(p) for p in Y_[:, -1]], .0026, mt, 6, closed=True)
    if hood_up:
        hood_ = hood(g, mt, head(g, 1.490, "short", seed, *look, locks=False, open_neck=.0560), look, seed, tree, bool(pack))      # long hair is tucked down the collar
    else:
        hood_ = thrown_back(g, mt, tree if not yoke else BVHTree.FromPolygons(Y_.reshape(-1, 3).tolist(), [(i * 56 + j, (i + 1) % nu * 56 + j, (i + 1) % nu * 56 + j + 1, i * 56 + j + 1) for i in range(nu) for j in range(55)]), seed, .120 if pack else .185, BROAD * (neck > 1), snug)
        g.hair = [] if not stride else None                   # whoever stands still is near enough to count hairs
        head(g, 1.500, hair, seed, *look, strands=g.hair, open_neck=.0555, neck=neck, nape=nape)
    hood_t = BVHTree.FromPolygons(hood_.reshape(-1, 3).tolist(), [(i * hood_.shape[1] + j, (i + 1) * hood_.shape[1] + j, (i + 1) * hood_.shape[1] + j + 1, i * hood_.shape[1] + j + 1) for i in range(hood_.shape[0] - 1) for j in range(hood_.shape[1] - 1)])
    shod(g, pose, seed, trousers, shoes, r, legs, stride, bob)
    if sling:
        satchel(g, sling, tree, seed)
    if pack:                                                 # daypack over the poncho
        b = M(pack)
        rp = random.Random(seed * 23 + 11)
        wd, hi, dp, slump, up_, *in_ = BAGS.get(seed, (1.0, 1.0, 1.0, 1.0, 0.0))
        m = T(-.205 + sum(in_), 0, 1.115 + up_) @ Ry(-4) @ Rx(rp.uniform(-3.5, 3.5)) @ T(.0425, 0, 0) @ S(dp, wd, hi) @ T(-.0425, 0, 0)      # sized about the panel that lies on the back
        full = lambda z: (1 - slump * .12 * z / .22) / (1 - .12 * z / .22)      # how much wider than the pattern it bellies at height z: its straps go with it

        def pillow(c, s_, e=.42, sag=0.0):                    # stuffed fabric volume: superellipsoid with a little slump
            P_ = []
            for i in range(41):
                a = 2 * math.pi * i / 40
                row = []
                for t in np.linspace(-1, 1, 21):
                    b_ = t * math.pi / 2
                    pw = lambda v, k: math.copysign(abs(v) ** k, v)
                    cx, cy, cz = pw(math.cos(b_), e) * pw(math.cos(a), e), pw(math.cos(b_), e) * pw(math.sin(a), e), pw(math.sin(b_), e)
                    k = 1 + sag * (-cz) * .12
                    row.append((c[0] + s_[0] / 2 * cx * k + .004 * math.sin(9 * a + 5 * t), c[1] + s_[1] / 2 * cy * k, c[2] + s_[2] / 2 * cz))
                P_.append(row)
            g.grid(P_, b, M=m)
            if grid == HERO:
                rained_on(g, np.array(P_)[:, 1:-1] @ np.array(m)[:3, :3].T + np.array(m)[:3, 3], seed + len(g.f) % 97, 170, .10)
        def face(y, z, off=.002):                             # a point of the front of the bag itself
            q = 1 - min(1, abs(y / .1475) ** (2 / .46) + abs(z / .22) ** (2 / .46))
            return (-.050 - .0925 * q ** .23 * (1 - slump * z / .22 * .12) - off, y, z)

        def zipper(P_, pull, seam=.0062):                     # a zip under its flap: a lap of the cloth, the dark line under it, a cord on the slider
            P_ = np.array(P_); c_ = np.array((-.02, 0, 0)); n_ = P_ - c_; n_ /= np.linalg.norm(n_, axis=1, keepdims=True); tn_ = np.gradient(P_, axis=0); tn_ /= np.linalg.norm(tn_, axis=1, keepdims=True); w_ = np.cross(n_, tn_)
            g.grid([[p + w * a_ * seam + n * h_ for a_, h_ in ((-1.0, -.0010), (-.7, .0016), (.2, .0024), (.75, .0014), (1.0, -.0010))] for p, w, n in zip(P_, w_, n_)], b, M=m)
            g.tube(P_ - w_ * seam * .95, .0013, M("trim_black"), 5, M=m)
            p = P_[int(pull * (len(P_) - 1))]; n = n_[int(pull * (len(P_) - 1))]
            g.box(tuple(p + n * .004), (.004, .007, .011), M("alu"), m, bev=.0012); g.tube([tuple(p + n * .005 + (0, 0, -.004)), tuple(p + n * .009 + (0, .003, -.020)), tuple(p + n * .006 + (0, .005, -.040))], .0014, M("webbing"), 5, M=m)

        pillow((-.050, 0, 0), (.185, .295, .44), .46, slump)
        front = FRONTS.get(seed, "two")
        if front == "round":
            pillow((-.131, 0, -.094), (.076, .246, .188), .46, slump)
            zipper([face(.124 * math.cos(a) * (1 - .10 * math.sin(a)), -.012 + .176 * math.sin(a)) for a in np.linspace(.02, math.pi - .02, 41)], .80)
            zipper([(-.131 - .036 * (1 - abs(y / .123) ** 4.3) ** .23, y, -.026 - .020 * (y / .12) ** 2 + .006 * math.sin(14 * y)) for y in np.linspace(-.108, .108, 25)], .14)
            g.box(face(0, .075, .0015), (.0035, .030, .040), M("trim_black"), m @ T(*face(0, .075, .0015)) @ Rx(45) @ T(*(-np.array(face(0, .075, .0015)))), bev=.001)      # lash tab
        elif front == "lid":
            pillow((-.056, 0, .158), (.214, .304, .118), .52); pillow((-.128, 0, -.070), (.066, .222, .190), .44, slump)
            for y_ in (-.068, .068):
                P_ = [(-.166, .150), (-.169, .118), (-.166, .085), (-.163, .040), (-.166, -.010), (-.166, -.060)]
                g.grid([[(x, y_ + d, z_) for x, z_ in P_] for d in (-.0095, .0095)], M("webbing"), M=m, flip=True)
                g.box((-.169, y_, .058), (.008, .026, .024), M("trim_black"), m, bev=.002)
        elif front == "tall":
            pillow((-.130, .012, -.030), (.070, .176, .318), .44, slump * .6)
            zipper([face(-.104 + .010 * math.sin(3 * t), .150 - .285 * t, .003) for t in np.linspace(0, 1, 27)], .10)
            zipper([(-.130 - .0345 * (1 - abs((y - .012) / .088) ** 4.5) ** .23, y, .088 + .004 * math.sin(30 * y)) for y in np.linspace(-.062, .086, 19)], .85)
        else:
            pillow((-.135, 0, -.085), (.075, .235, .20), .40, slump); pillow((-.122, 0, .100), (.060, .210, .105), .40)
            for z0_, w0 in ((.205, .13), (-.005, .11)):       # welted zips
                g.tube([(-.05 - (.098 if z0_ < .1 else .088) * math.cos(a), w0 * 1.02 * math.sin(a), z0_ - .02) for a in np.linspace(-1.35, 1.35, 17)], .0036, M("trim_black"), 6, M=m)
            zipper([(-.128 - .018 * (1 - (y / .105) ** 2) ** .5, y, .150 + .008 * (1 - (y / .1) ** 2)) for y in np.linspace(-.096, .096, 15)], .2); zipper([(-.150 - .016 * (1 - (y / .105) ** 2) ** .5, y, .010 + .006 * (1 - (y / .1) ** 2)) for y in np.linspace(-.094, .094, 15)], .78)
        g.tube([(-.040 - .012 * math.sin(a), .050 * math.cos(a) * (1 + .12 * math.sin(a)), .212 + .046 * math.sin(a) ** .8) for a in np.linspace(0, math.pi, 13)], .0078, b, 8, M=m)
        for s in (-1, 1):                                     # side straps drawn over the bag, and what is left of the shoulder strap hanging from its buckle: nobody's two tails are the same length
            L_, sw = rp.uniform(.07, .19), rp.uniform(-.03, .03)
            for z_ in (.085, -.095):
                g.grid([[(x, s * full(z_) * (.1475 + .0035 - .055 * max(0, (abs(x + .05) - .055) / .05) ** 2), z_ + dz) for dz in (-.0075, .0075)] for x in np.linspace(-.125, .02, 9)], M("webbing"), M=m, flip=s < 0)
            g.box((-.055, s * .1530 * full(.085), .085), (.026, .006, .021), M("trim_black"), m, bev=.0018)
            Q_ = [(.028 - .012 * t, s * (.128 * full(-.185) + .010 * math.sin(2.2 * t)) + sw * t * t, -.185 - L_ * t) for t in np.linspace(0, 1, 8)]
            g.grid([[(x, y - s * .0005, z), (x - .0145, y + s * .0025, z - .002)] for x, y, z in Q_], M("webbing"), M=m, flip=s > 0)
            g.box((.020, s * .1290 * full(-.185), -.186), (.024, .007, .017), M("trim_black"), m, bev=.002)
        for s in (-1, 1):                                     # the straps: sewn to the top of the bag, padded over the shoulder and down the chest, a flat band from there round the ribs and back to its lower corner. A strap that ended on the chest stood off it like a cut end of rubber
            on_bag = [tuple(m @ Vector(q)) for q in ((.016, s * .066, .120), (.030, s * .070, .190))]; off_bag = [tuple(m @ Vector(q)) for q in ((.030, s * .118, -.165), (.008, s * .112, -.180))]
            W_ = np.array([*on_bag, *(np.array(strap(up_ + .22 * (hi - 1), wide)[1:5]) * (1, s, 1)), *(np.array(((.172, .112, 1.20), (.152, .140, 1.11), (.085, .172, 1.035), (.0, .186, .990), (-.075, .178, .975))) * (1, s, 1)), *off_bag])
            l_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]; t = np.linspace(0, l_[-1], 84); Pn = np.stack([np.interp(t, l_, W_[:, i]) for i in range(3)], 1)
            for _ in range(8):
                Pn[1:-1] = .5 * Pn[1:-1] + .25 * (Pn[:-2] + Pn[2:])
            ramp = lambda x, p, q: np.clip((x - p) / (q - p), 0, 1) ** 2 * (3 - 2 * np.clip((x - p) / (q - p), 0, 1))
            sink = ramp(t, l_[6] - .010, l_[6] + .060)      # under the arm the cape falls over it, and keeps it covered as far as the back of the bag: a piece that came up again on the way was a dark dash on his side
            lie = ramp(t, .055, .115) * np.maximum(ramp(l_[-1] - t, .040, .110), sink)      # held by the bag at its upper end, by the film from there on
            Nn = Pn - np.array((-.02, 0, 0)); Nn[:, 2] = .9 * np.clip((Pn[:, 2] - 1.33) / .08, 0, 1) * np.linalg.norm(Nn[:, :2], axis=1); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
            for go in range(3):
                for i in range(len(Pn)):
                    at, n_, _, far = tree.find_nearest(Vector(Pn[i])); n_ = np.array(n_) * math.copysign(1, np.array(n_) @ (np.array(at) - (-.02, 0, 1.20)))
                    if far < .12:
                        Pn[i] = Pn[i] * (1 - lie[i]) + (np.array(at) + n_ * .0015) * lie[i]; Nn[i] = Nn[i] * (1 - .7 * lie[i]) + n_ * .7 * lie[i]
                for _ in range(5):
                    Pn[1:-1] = .5 * Pn[1:-1] + .25 * (Pn[:-2] + Pn[2:]); Nn[1:-1] = .5 * Nn[1:-1] + .25 * (Nn[:-2] + Nn[2:])
                Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
            Pn = Pn - Nn * (.024 * sink)[:, None]; lie = lie * (1 - sink)
            for _ in range(40):                               # drawn tight under there, whatever the folds over it do
                Pn[1:-1] += (.25 * (Pn[:-2] + Pn[2:]) - .5 * Pn[1:-1]) * sink[1:-1, None]
            for i in np.nonzero(sink > .5)[0]:                # and at no point nearer than a finger's breadth to the film
                at, n_, _, far = tree.find_nearest(Vector(Pn[i])); n_ = np.array(n_) * math.copysign(1, np.array(n_) @ (np.array(at) - (-.02, 0, 1.20))); Pn[i] -= n_ * max(0, .010 * sink[i] + (Pn[i] - np.array(at)) @ n_)
            tn = np.gradient(Pn, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
            sd = np.cross(tn, Nn); sd /= np.linalg.norm(sd, axis=1, keepdims=True)
            thin = ramp(t, l_[5] + .050, l_[5] + .125)           # where the padding stops, a hand under the collar bone
            wdt, hgt = 1 - .58 * thin - .35 * ramp(.05 - t, 0, .05), (1 - .74 * thin)
            pad = ((-.0245, .0004), (-.0225, .0062), (-.013, .0092), (0, .0098), (.013, .0092), (.0225, .0062), (.0245, .0004))      # across it: a rounded edge, a flat back
            Wb = np.array([[p + q * w * k for w, _ in pad] for p, q, k in zip(Pn, sd, wdt)]); up_h = np.zeros(len(Wb))
            for i in range(len(Wb)):                          # all of its width comes down on the film: it is not a hoop that comes up through it here and there
                n_ = Vector(Nn[i]); hit = []
                for j in range(len(pad)):
                    h_ = tree.ray_cast(Vector(Wb[i, j]) + n_ * .040, -n_, .075); hit.append((h_[3] - .040) if h_[0] else 0.0)
                hit = np.array(hit); hit = np.minimum(hit, hit.mean() + .004)
                Wb[i] -= Nn[i] * ((hit - .0008) * lie[i])[:, None]
                if not hood_up:                               # thrown back the hood falls over them, and presses them flat
                    up_h[i] = any(hood_t.ray_cast(Vector(Wb[i, j]) - n_ * .012, n_, .060)[0] is not None for j in (0, 3, 6))
            for _ in range(4):
                up_h = np.maximum(up_h, np.convolve(np.pad(up_h, 1, "edge"), (.25, .5, .25), "valid"))
            for _ in range(2):
                Wb[1:-1] = .5 * Wb[1:-1] + .25 * (Wb[:-2] + Wb[2:])
            Wb = Wb + Nn[:, None] * (np.array([h for _, h in pad])[None] * (hgt * (1 - .78 * up_h))[:, None])[..., None]
            g.grid(Wb, b, flip=s < 0)
            g.grid(Wb[:, ::-1] - Nn[:, None] * .0006 - (Wb[:, ::-1] - Wb[:, 3:4]) * .03, b, flip=s < 0)      # its back, for where it leaves the bag
            for j in (1, 5):
                g.tube(Wb[:, j] + Nn * .0004, .0011, M("trim_black"), 4)
    return g




IN_POCKETS = (((-.10, .26, -.96), (.30, -.34, -.89)), ((-.12, -.25, -.96), (.32, .33, -.89)))      # (upper arm, forearm), left and right: elbows out a little, cuffs down in the coat's own pockets


FIST = .535                                                   # how far down its pole an umbrella is held (m from where the canopy turns on it)


def holding(mix, at, sg):
    """(upper arm, forearm) of whoever holds something at `at` (garment space) on side `sg`: the elbow hangs, a little out from the ribs. The forearm ends short of it by half a fist."""
    J = garments.fitted("male_casualsuit05", mix)[3]; s = "l" if sg > 0 else "r"
    S_, E, H = (J[f"{s}-{j}"] for j in ("shoulder", "elbow", "hand")); l1, l2 = np.linalg.norm(E - S_), np.linalg.norm(H - E)
    unit = lambda v: v / max(np.linalg.norm(v), 1e-9); f = unit(np.array((.6, 0, .6)))
    for _ in range(12):
        w = np.asarray(at) - f * .040; v = w - S_; l = float(np.clip(np.linalg.norm(v), abs(l1 - l2) + .02, l1 + l2 - .01)); v = unit(v)
        c = (l1 * l1 + l * l - l2 * l2) / (2 * l1 * l); out = np.array((-.45, sg * .42, -1.0)); out = unit(out - (out @ v) * v)
        e = S_ + v * l1 * c + out * l1 * math.sqrt(max(0, 1 - c * c)); f = unit(S_ + v * l - e)
    return unit(e - S_), f


def coat(seed, mat, hood_up=False, hair="short", shoes="shoe_dark", trousers="trouser", look=None, on=None, pole=None):
    """Somebody in a long waterproof coat: the scanned field jacket let down to the thigh, hands deep in its pockets (the sleeves end inside
    them and nothing is modelled past the cuff), jeans and shoes below. Facing +X. `pole` (a point of it and which way it runs, up): that of an umbrella. One forearm comes up to it, the cuff is drawn down over the fist, and the pole goes
    through the cloth: it is held, and there is no hand to be seen."""
    r = random.Random(seed)
    g = Geo()
    mix = MIX[seed % len(MIX)]
    up, fo = [a[0] for a in IN_POCKETS], [a[1] for a in IN_POCKETS]
    me = T(.045, 0, 1.500)
    if pole:
        side = 1 if pole[0][1] > 0 else -1; at_ = np.array(pole[0], float) - (.045, 0, 1.500); up[side < 0], fo[side < 0] = holding(mix, at_, side)
    parts, cuffs, J = garments.coat(mix, up, fo)
    mt = M(mat)
    look = look or (r.uniform(-3, 13), r.uniform(-24, 24), r.uniform(-6, 6))
    V, F, U = parts["coat"]
    g.add(V, F, mt, U, True, M=me)
    for l in garments.rims(F)[:3]:
        g.tube([tuple(me @ Vector(V[i])) for i in l[::2]], .0030, mt, 6, closed=True)      # turned hem, cuffs
    if pole:                                                  # the end of that sleeve: over the knuckles, bunched where the fingers close under it, the edge turned in against the pole
        f_ = fo[side < 0]; c_ = np.array(pole[0], float); ax = np.asarray(pole[1], float); ax = ax / np.linalg.norm(ax); x_ = f_ - (f_ @ ax) * ax; x_ /= np.linalg.norm(x_); y_ = np.cross(ax, x_)
        root = c_ - f_ * .085; rows = []
        for t in np.linspace(0, 1, 21):                       # rings from inside the cuff to the end of the fist: round like the wrist, then as high as four fingers and not as wide
            o = root + f_ * (.085 + .040) * t; k = np.clip((t - .25) / .35, 0, 1); k = k * k * (3 - 2 * k); end = math.sqrt(max(0, 1 - max(0, (t - .66) / .34) ** 3.2)); ring = []
            z_ = np.cross(f_, y_); z_ = z_ * np.sign(z_ @ ax) * (1 - k) + ax * k; z_ /= np.linalg.norm(z_)
            for a in np.linspace(0, 2 * math.pi, 36, endpoint=False):
                e = lambda v, q: math.copysign(abs(v) ** q, v); crease = 1 + (.050 * math.sin(3 * a + 31 * t) + .035 * math.sin(5 * a - 47 * t)) * math.sin(math.pi * min(1, t * 1.15)) * (t < .9)
                ring.append(o + (y_ * e(math.cos(a), .85) * (.0425 - .0065 * k) + z_ * e(math.sin(a), .80) * (.0425 + .0060 * k)) * max(end, .02) * crease)
            rows.append(ring)
        g.grid(np.array(rows), mt, closed_v=True)
        g.lathe([(.0001, -.108), (.0085, -.107), (.0118, -.102), (.0122, -.070), (.0112, -.030), (.0100, .030), (.0085, .062), (.0060, .066)], M("trim_black"), 14, Matrix.Translation(Vector(c_)) @ Vector(ax).to_track_quat("Z", "Y").to_matrix().to_4x4())      # the grip of the umbrella, its foot below the fist
    for c, sg in zip(cuffs, (1, -1)):                         # patch pockets, stretched by what is in them; each cuff goes in under a welt
        p = np.array(me @ Vector(c))
        if pole and sg == side:                               # the pocket he has taken it out of hangs flat where the other one is
            p = np.array(me @ Vector(cuffs[side > 0])) * (1, -1, 1); p[1] -= sg * .012
        P_ = []
        for i in range(29):
            a = 2 * math.pi * i / 28
            row = []
            for t in np.linspace(-1, 1, 17):
                e = lambda v, k: math.copysign(abs(v) ** k, v)
                b = t * math.pi / 2
                row.append((p[0] + .010 + .082 * e(math.cos(b), .55) * e(math.cos(a), .60), p[1] + sg * (.004 + .046 * e(math.cos(b), .60) * e(math.sin(a), .75)), p[2] - .050 + .098 * e(math.sin(b), .60) + .010 * math.cos(a)))
            P_.append(row)
        g.grid(P_, mt)
    n0 = np.linspace(0, 1, 15)
    fr = V[(V[:, 0] > 0) & (np.abs(V[:, 1]) < .09)]           # storm flap: a double strip down the front from collar to hem, over where the jacket hung open
    Z = np.linspace(-.105, V[:, 2].min() + .03, 34)
    Q = []
    for y in np.linspace(-.062, .062, 13):
        row = []
        for z in Z:
            d = fr[np.abs(fr[:, 2] - z) < .025]
            row.append(tuple(me @ Vector((float(np.percentile(d[:, 0], 92)) + .007 - 3.0 * y * y if len(d) else .10, y, z))))
        Q.append(row)
    g.grid(Q, mt)
    for e in (Q[0], Q[-1]):
        g.tube(e, .0022, mt, 5)
    for k in range(6):
        g.lathe([(.0075, 0), (.0068, .0022), (.0001, .0030)], M("rivet"), 12, Matrix.Translation(Vector(Q[3][3 + k * 5]) + Vector((.001, 0, 0))) @ Ry(90))
    g.hair = [] if not hood_up else None
    if hood_up:
        from mathutils.bvhtree import BVHTree
        hood(g, mt, head(g, 1.490, "short", seed, *look, locks=False, open_neck=.0560), look, seed, BVHTree.FromPolygons([me @ Vector(q) for q in V], [tuple(q) for q in F]))
    else:
        c = head(g, 1.500, hair, seed, *look, strands=g.hair)
        if on:
            hat(g, *on, c, head_frame(1.500, *look), seed)
    if "shirt" in parts:                                      # what he wears underneath stays 12 mm inside the coat wherever the coat is; it shows at the collar
        from mathutils.bvhtree import BVHTree
        v, f, u = parts["shirt"]
        v = v @ np.array(me)[:3, :3].T + np.array(me)[:3, 3]
        n, C, T_ = 0, [], []
        for a in g.v:
            C.append(np.asarray(a)); n += len(a)
        tree = BVHTree.FromPolygons(np.concatenate(C).tolist(), [tuple(q) for q, m_ in zip(g.f, g.m) if g.slots[m_] == mt])
        for i, p in enumerate(v):
            l = float(np.hypot(p[0], p[1]))
            h = tree.ray_cast(Vector((0, 0, p[2])), Vector((p[0], p[1], 0)).normalized())
            if h[0] is not None and h[3] - .012 < l:
                v[i, :2] *= max(h[3] - .012, .004) / l
        keep = v[:, 2] > 1.16
        g.add(*garments.pick(v, f, u, keep)[:2], M("jumper"), garments.pick(v, f, u, keep)[2], True)
    pose = stance(seed, 0.0, 0.0)
    shod(g, pose, seed, trousers, shoes, r)
    return g


def walker(name, *args, offset=0, **kw):
    """Walking figure: POSES phases as shape keys driven by plain cyclic keyframes."""
    sheets = drapes(args[0], args[7], args[2], 1.0)
    me = figure(*args, stride=1.0, phase=0.0, sheet=sheets[0], **kw).mesh(name, 50)
    o = bpy.data.objects.new(name + "_tmp", me)
    o.shape_key_add(name="phase_0")
    n = len(me.vertices)
    for q in range(1, POSES):
        co = np.concatenate(figure(*args, stride=1.0, phase=q / POSES, sheet=sheets[q], **kw).v).astype(np.float32)
        assert len(co) == n, name
        o.shape_key_add(name=f"phase_{q}").data.foreach_set("co", co.ravel())
    sk = me.shape_keys
    for q in range(1, POSES):
        kb = sk.key_blocks[q]
        for d, v in ((q - 1, 0.0), (q, 1.0), (q + 1, 0.0), (q - 1 + POSES, 0.0)):
            kb.value = v
            kb.keyframe_insert("value", frame=1 + offset + d * GAIT / POSES)
    for fc in fcurves(sk.animation_data):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")
    bpy.data.objects.remove(o)
    return me


SHAFT = (.130, .090)                                         # the pole stands before the shoulder, never through the head
SLEEVE = (.166, .145)                                         # a sleeve that comes up to it needs the breadth of a forearm between the pole and the coat
GRIP = (.158, .132)                                          # and a hand further out for those who stoop and turn their faces to its side; a hood wants more room yet


def umbrella(mat, R=.56, seed=0):
    """Eight gores cut and sewn: every panel is stretched straight between its two ribs and dished between hub and hem, the
    seams stand up a little, the hem is folded over and scallops inwards between the tips. Origin on the canopy's axis."""
    g = Geo()
    c, al, bk = M(mat), M("alu"), M("trim_black")
    nu, nv = 17, 25
    rib = lambda t: (R * math.sin(1.18 * t) / math.sin(1.18), .262 * (1 - t ** 2.05) - .012 * t)      # fibreglass rib bent into its bow
    ts = np.linspace(.0, 1, nv) ** .92
    for q in range(8):
        a0, a1 = q * math.pi / 4, (q + 1) * math.pi / 4
        P, uv = [], []
        run = np.r_[0, np.cumsum([math.dist(rib(a), rib(b)) for a, b in zip(ts[:-1], ts[1:])])]
        for i in range(nu):
            s = i / (nu - 1)
            row, ur = [], []
            for t, l in zip(ts, run):
                x, z = rib(max(t, .012))
                A, B_ = np.array((x * math.cos(a0), x * math.sin(a0))), np.array((x * math.cos(a1), x * math.sin(a1)))
                b = 4 * s * (1 - s)
                xy = (A * (1 - s) + B_ * s) * (1 - .045 * b * t ** 5)      # chord between the ribs, hem cut hollow
                z_ = z - .017 * b * math.sin(math.pi * min(1, t * .93)) - .004 * b * t ** 6 + .0022 * (1 - min(1, min(s, 1 - s) * 22)) * (t > .05)
                row.append((*xy, z_)); ur.append(((s - .5) * 2 * x * math.sin(math.pi / 8) + .31 * q, l + .07 * q))
            P.append(row); uv.append(ur)
        g.grid(P, c, uv=uv)
        g.tube([p[-1] for p in P], .0026, c, 6)               # folded hem
    for q in range(8):
        a = q * math.pi / 4
        at = lambda t, dz=0.0: (rib(t)[0] * math.cos(a), rib(t)[0] * math.sin(a), rib(t)[1] + dz)
        g.tube([at(t, -.0045) for t in np.linspace(.03, 1.0, 14)], .0021, al, 6)
        k = .50
        g.tube([(.013 * math.cos(a), .013 * math.sin(a), -.075), at(k, -.010)], .0019, al, 5); g.lathe([(.0036, -.004), (.0036, .004)], al, 8, T(*at(k, -.008)))
        e = np.array(at(1.0)); u = np.array((math.cos(a), math.sin(a), -.42)); u /= np.linalg.norm(u)
        g.tube([e - u * .006, e + u * .010, e + u * .017], [.0030, .0030, .0040], bk, 8)      # rib tips
    g.lathe([(.0135, -.100), (.0135, -.060), (.0165, -.056), (.0165, -.048), (.007, -.044)], bk, 16)      # runner
    g.lathe([(.020, .246), (.024, .254), (.016, .262), (.0075, .266), (.0060, .292), (.0040, .322), (.0001, .324)], bk, 16)      # crown cap and ferrule
    g.cyl((0, 0, -.60), (0, 0, .255), .0052, al, 10)
    return g.mesh("umbrella_" + mat, 60)


def creased(v, f, J, up, fo, s_):
    """What a shirt does on an arm that works: the cloth is drawn tight over the elbow and lies in slack rolls inside it, a few long drags run from the shoulder seam down the sleeve and from the armpit across the chest."""
    n = np.zeros_like(v)
    q = [(a[0], a[i], a[i + 1]) for a in f for i in range(1, len(a) - 1)]; q = np.array(q)
    c = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]])
    for i in range(3):
        np.add.at(n, q[:, i], c)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    d = np.zeros(len(v))
    for sg, s, a, b in ((1, "l", up[0], fo[0]), (-1, "r", up[1], fo[1])):
        a, b = (np.asarray(x, float) / np.linalg.norm(x) for x in (a, b))
        S0 = J[f"{s}-shoulder"] + (.030, 0, 0); la = np.linalg.norm(J[f"{s}-elbow"] - J[f"{s}-shoulder"]); E = S0 + a * la
        in_ = b - a; in_ /= max(np.linalg.norm(in_), 1e-6)    # the hollow of the elbow
        ta, tb = (v - S0) @ a, (v - E) @ b
        near = np.clip((.105 - np.minimum(np.linalg.norm(v - S0 - np.clip(ta, 0, la)[:, None] * a, axis=1), np.linalg.norm(v - E - np.clip(tb, 0, .24)[:, None] * b, axis=1))) / .03, 0, 1) * (v[:, 1] * sg > .11)
        half = a + b; half /= np.linalg.norm(half); along = (v - E) @ half      # m along the sleeve from the elbow
        side = np.clip((v - E) @ in_ / .05, -1, 1)
        ax = np.cross(a, in_); ax /= max(np.linalg.norm(ax), 1e-6); w = (v - E) @ ax
        roll = np.exp(-(along / .085) ** 2) * np.clip(.35 + .65 * side, 0, 1)
        d += near * roll * (.0030 * np.sin(2 * np.pi * (along + .25 * w) / .038 + s_ + sg) + .0022 * np.sin(2 * np.pi * (along - .45 * w) / .057 + 2.3 * s_))
        drag = np.clip(-along / la, 0, 1); drag = np.exp(-((drag - .62) / .30) ** 2)
        d += near * drag * .0036 * np.sin(2 * np.pi * (w * .85 + along * .34) / .047 + 2 * s_) * np.clip(.6 + .4 * side, 0, 1)
        t = v - (S0 + np.array((.02, -sg * .045, -.085)))      # from the armpit to the middle button
        u = t @ np.array((0, -sg * .86, -.50)); x = t @ np.array((0, sg * .50, -.86))
        d += (np.abs(v[:, 1]) < .15) * (n[:, 0] > .1) * np.exp(-((u - .045) / .060) ** 2) * .0040 * np.exp(-(x / .055) ** 2) * np.sin(2 * np.pi * x / .040 + s_)
    from mathutils import noise
    a = np.zeros(len(v)); arm = np.zeros(len(v)); sag = np.zeros(len(v))      # and what no two sleeves have alike: washed soft, the cloth hangs in a few slack folds that run down the arm and round it, deepest under the elbow where its own weight collects
    for sg, s, u_, f_ in ((1, "l", up[0], fo[0]), (-1, "r", up[1], fo[1])):
        u_, f_ = (np.asarray(x, float) / np.linalg.norm(x) for x in (u_, f_)); S0 = J[f"{s}-shoulder"] + (.030, 0, 0); la = np.linalg.norm(J[f"{s}-elbow"] - J[f"{s}-shoulder"]); E = S0 + u_ * la
        ta, tb = (v - S0) @ u_, (v - E) @ f_; ra, rb = np.linalg.norm(v - S0 - np.clip(ta, 0, la)[:, None] * u_, axis=1), np.linalg.norm(v - E - np.clip(tb, 0, .26)[:, None] * f_, axis=1)
        w = np.clip((.118 - np.minimum(ra, rb)) / .035, 0, 1) * np.clip((v[:, 1] * sg - .085) / .05, 0, 1); low = rb < ra; ax, o, t = np.where(low[:, None], f_, u_), np.where(low[:, None], E, S0), np.where(low, la + np.clip(tb, 0, .3), np.clip(ta, -.06, la))
        q = v - o; q = q - (q * ax).sum(1, keepdims=True) * ax; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
        for i in np.nonzero(w > .01)[0]:
            x, y, z = q[i]; c, h = float(t[i]), 17.3 * sg + s_
            n1 = noise.noise(Vector((x * 1.35 + h, y * 1.35 + c * 7.5, z * 1.35 + c * 5.0))); n2 = noise.noise(Vector((x * 2.2 - c * 10, y * 2.2 + h, z * 2.2 + c * 17)))
            a[i] += w[i] * min(1, max(0, (c - .02) / .09)) * (.0074 * n1 + .0046 * (.25 - math.sqrt(n1 * n1 + .004)) + (.0034 * n2 + .0022 * (.25 - math.sqrt(n2 * n2 + .006))) * (.45 + .55 * math.exp(-((c - la) / .09) ** 2)))
        sag = np.maximum(sag, w * np.exp(-((t - la) / .11) ** 2) * np.clip(-q[:, 2], 0, 1)); arm = np.maximum(arm, w)
    dice = random.Random(int(s_ * 10) + 77)
    def ridge(x, y, x0, y0, x1, y1, w, h):                    # one crease of a shirt that has been slept in and steamed since: a crest with a hollow close under it, drawn out at both ends
        l = math.hypot(x1 - x0, y1 - y0); c, q = (x1 - x0) / l, (y1 - y0) / l; t = ((x - x0) * c + (y - y0) * q) / l; e = (-(x - x0) * q + (y - y0) * c) / w; on = np.clip(t / .22, 0, 1) * np.clip((1 - t) / .35, 0, 1)
        return h * on * on * (3 - 2 * on) * (np.exp(-np.abs(e) ** 1.5) - .60 * np.exp(-((e - 1.7) / .85) ** 2) - .20 * np.exp(-((e + 1.9) / 1.0) ** 2))
    for sg, s, u_, f_ in ((1, "l", up[0], fo[0]), (-1, "r", up[1], fo[1])):
        u_, f_ = (np.asarray(x, float) / np.linalg.norm(x) for x in (u_, f_)); S0 = J[f"{s}-shoulder"] + (.030, 0, 0); la = np.linalg.norm(J[f"{s}-elbow"] - J[f"{s}-shoulder"]); E = S0 + u_ * la
        ta, tb = (v - S0) @ u_, (v - E) @ f_; ra, rb = np.linalg.norm(v - S0 - np.clip(ta, 0, la)[:, None] * u_, axis=1), np.linalg.norm(v - E - np.clip(tb, 0, .26)[:, None] * f_, axis=1); low = rb < ra
        on = np.clip((.118 - np.minimum(ra, rb)) / .035, 0, 1) * np.clip((v[:, 1] * sg - .095) / .05, 0, 1); t = np.where(low, la + np.clip(tb, 0, .3), np.clip(ta, -.06, la)); o = np.where(low[:, None], E + np.clip(tb, 0, .3)[:, None] * f_, S0 + np.clip(ta, 0, la)[:, None] * u_)
        x = np.array((1.0, 0, 0)); x = x - (x @ u_) * u_; x /= np.linalg.norm(x); y = np.cross(u_, x); ph = np.arctan2((v - o) @ y, (v - o) @ x)
        for i in range(13):                                   # down the sleeve and round it, short ones crowding at the elbow
            t0 = la * dice.uniform(.10, .75) if i < 5 else la + dice.uniform(-.075, .060) if i < 10 else la + dice.uniform(.06, .17); p0 = dice.uniform(-math.pi, math.pi); turn = dice.choice((-1, 1)) * (dice.uniform(.5, 1.1) if i < 5 else dice.uniform(1.1, 2.0))
            a = a + on * ridge(np.remainder(ph - p0 + math.pi, 2 * math.pi) - math.pi, (t - t0) / .058, -turn / 2, -dice.uniform(.5, .9), turn / 2, dice.uniform(.3, .9), dice.uniform(.17, .25), dice.uniform(.0045, .0075))
    bear, rn = np.arctan2(v[:, 1], v[:, 0] - .012), np.hypot(v[:, 0] - .012, v[:, 1]); neck = np.clip((v[:, 2] + .115) / .030, 0, 1) * np.clip((.118 - rn) / .030, 0, 1)      # the collar: limp with steam, softly buckled where the towel and the apron string have lain on it
    for i in range(9):
        b0, h0 = dice.uniform(-math.pi, math.pi), dice.uniform(-.085, -.040); a = a + neck * ridge((np.remainder(bear - b0 + math.pi, 2 * math.pi) - math.pi) * 1.4, (v[:, 2] - h0) / .055, -dice.uniform(.1, .5), -.55, dice.uniform(.1, .5), .6, 1.7 * dice.uniform(.10, .16), .42 * dice.uniform(.0035, .0060))
    for i in range(7):                                        # and across the front and the shoulders of it, from the seams
        sg = dice.choice((-1, 1)); y0, z0 = sg * dice.uniform(.06, .17), dice.uniform(-.20, -.075); a = a + (1 - arm) * (1 - neck) * (n[:, 0] > -.2) * ridge(v[:, 1] / .058, v[:, 2] / .058, y0 / .058, z0 / .058, (y0 - sg * dice.uniform(.02, .07)) / .058, (z0 - dice.uniform(.07, .13)) / .058, dice.uniform(.13, .20), dice.uniform(.0040, .0070))
    for i in np.nonzero((arm < .99) & (n[:, 2] < .9))[0]:     # over the chest and the back it only hangs
        x, y, z = v[i]; a[i] += (1 - arm[i]) * .0052 * noise.noise(Vector((x * 9 + s_, y * 9 + .9 * z, z * 3.0))) * np.clip((-.02 - z) / .06, 0, 1)
    return v + n * (d + a)[:, None] - np.c_[0 * sag, 0 * sag, .014 * sag]


def limp(v, f, n=14):
    """A collar that has stood in steam since noon has no edges left: the scan's pressed folds and sharp points round the neck are evened out into soft rolls (Taubin's filter on the mesh, so it loses no width), the rest of the shirt stays as it is."""
    w = np.clip((v[:, 2] + .135) / .040, 0, 1) * np.clip((.135 - np.hypot(v[:, 0] - .012, v[:, 1])) / .035, 0, 1); w = (w * w * (3 - 2 * w))[:, None]
    e = np.array([(a[i - 1], a[i]) for a in f for i in range(len(a))]); e = np.r_[e, e[:, ::-1]]; many = np.maximum(np.bincount(e[:, 0], minlength=len(v)), 1)[:, None]
    for _ in range(n):
        for k in (.60, -.62):
            v = v + k * w * (np.stack([np.bincount(e[:, 0], v[e[:, 1], i], len(v)) for i in range(3)], 1) / many - v)
    return v


def worn_in(v):
    """And it no longer stands round his neck like a box: after a night over the pans the two fronts of the collar have sunk in against the throat, lower than they were sewn, the left one further than the right, and its points lie down on the chest."""
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    o = v[:, :2] - (-.018, 0); r, b = np.hypot(*o.T), np.arctan2(o[:, 1], o[:, 0]); front = ease((1.75 - np.abs(b)) / .70); left = .5 + .5 * np.tanh(o[:, 1] / .03)
    w = ease((v[:, 2] + .112) / .062) * ease((.136 - r) / .034) * front; want = .0665 + .0065 * np.sin(3.1 * b + .6) * ease((v[:, 2] + .09) / .05) + .16 * np.clip(-.030 - v[:, 2], 0, .09)
    v = v.copy(); v[:, :2] = (-.018, 0) + o * (1 - w * (.70 + .12 * left) * np.maximum(0, r - want) / np.maximum(r, 1e-6))[:, None]
    v[:, 2] -= w * (.0060 + .0075 * left + .0045 * np.sin(2.3 * b + 1.1)) + .0050 * ease((v[:, 2] + .03) / .05) * ease((.11 - r) / .03)
    return v


def vendor(seed=5, look=(24, -14, 5), arms=(((-.16, .20, -.97), (-.42, -.66, -.62)), ((-.20, -.17, -.97), (-.44, .62, -.65))), shirt="smock", hair="short", lean=7, side=3.5, twist=0.0, damp=False):
    """Hawker at work: a washed-out work shirt cut for his body, a size too big, a canvas apron tied over it and a towel round the neck; chin down, watching the pans, one shoulder
    dropped, arms down behind the pots or folded at the back. The sleeves end there, and nothing is modelled past them."""
    from mathutils.bvhtree import BVHTree
    g = Geo()
    Z = 1.500
    up, fo = [a[0] for a in arms], [a[1] for a in arms]
    V, F, U, J = garments.fitted("male_casualsuit01", MIX[seed % len(MIX)])      # a real work shirt (MakeHuman CC0), its folds, placket and cuffs as they were made
    V, F, U = garments.pick(V, F, U, V[:, 2] > J["pelvis"][2] - .02)
    V, _, cuffs = garments.arms(V, J, up, fo)
    c_ = V[np.abs(V[:, 1]) < .18].mean(0)
    k = 1 + .10 * np.clip((-.22 - V[:, 2]) / .26, 0, 1) * (np.abs(V[:, 1]) < .22)      # a size too big: it hangs from the chest
    V[:, 0] = (V[:, 0] - c_[0]) * k + c_[0]; V[:, 1] *= k
    v, f, u = garments.smooth(V, F, U, 2)
    s_ = seed * 3.7
    v = v + np.array((.030, 0, 0))
    v = limp(creased(v, f, J, up, fo, s_), f)
    if damp:
        v = limp(worn_in(v), f, 8)
    g.add(v, f, M(shirt), u, True, M=T(0, 0, Z))
    for l in garments.rims(f):                                # the sleeves are closed a finger inside the cuff: there is nobody in them
        q = v[l]
        if len(l) > 12 and abs(q[:, 1].mean()) > .12:
            c = q.mean(0); a = np.array(fo[0 if c[1] > 0 else 1], float); a /= np.linalg.norm(a)
            ring = [tuple(p * .94 + c * .06 - a * .012 + (0, 0, Z)) for p in q]
            g.add(ring + [tuple(c - a * .014 + (0, 0, Z))], [(i_, (i_ + 1) % len(ring), len(ring)) for i_ in range(len(ring))], M("trim_black"))
            g.tube([tuple(p + (0, 0, Z)) for p in q[::3]], .0024, M(shirt), 5, closed=True)
    tree = BVHTree.FromPolygons((v + (0, 0, Z)).tolist(), f)

    def on(y, z, off=.010):                                   # lay a point on the front of the cloth
        h = [tree.ray_cast(Vector((.9, y + a, z + b)), Vector((-1, 0, 0)))[0] for a in (-.02, 0, .02) for b in (-.02, 0, .02)]
        return max([q.x for q in h if q and .02 < q.x < .26] or [.120]) + off
    ap = M("apron_dark")
    Q = np.array([[(0, u * (.098 + .115 * min(1, max(0, t - .16) * 3.2) ** .8), 1.315 - .66 * t) for t in np.linspace(0, 1, 30)] for u in np.linspace(-1, 1, 41)])
    X = np.array([[on(y * .92, max(z, .97), .014) for _, y, z in row] for row in Q])
    for _ in range(10):                                       # stiff canvas spans the folds underneath, then falls straight from the belly
        X[1:-1] = np.maximum(X[1:-1], (X[:-2] + X[2:]) / 2); X[:, 1:-1] = np.maximum(X[:, 1:-1], (X[:, :-2] + X[:, 2:]) / 2)
    u_, t_ = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 30), indexing="ij")
    X += .010 * np.clip((t_ - .45) / .5, 0, 1) * np.sin(u_ * 7.5 + s_) + .0035 * np.sin(u_ * 3 + t_ * 9 + s_) - .024 * np.abs(u_) ** 3 + .075 * np.clip((t_ - .52) / .48, 0, 1)
    Q[..., 0] = X
    g.grid(Q, ap)
    for e in (Q[:, 0], Q[0], Q[-1]):
        g.tube([tuple(p) for p in e], .0036, ap, 6)
    pk = Q[11:30, 13:20] + np.array((.007, 0, 0))
    g.grid(pk, ap); g.tube([tuple(p) for p in pk[:, 0]], .0028, ap, 5)
    for sg in (-1, 1):
        L = [(on(sg * (.096 - .022 * t), 1.315 + .10 * t, .009), sg * (.096 - .022 * t), 1.315 + .10 * t) for t in np.linspace(0, 1, 7)]
        g.tube(L + [(.012, sg * .074, 1.445), (-.055, sg * .050, 1.452), (-.085, 0, 1.450)], .0072, ap, 6)
        w = [(on(sg * y, 1.045, .008), sg * y, 1.045 - .1 * (y - .16)) for y in np.linspace(.17, .20, 3)]
        g.tube(w + [(.02, sg * .205, 1.035), (-.08, sg * .165, 1.035)], .0060, ap, 6)      # waist ties
    skin_ = f"skin_{SKIN_OF[seed % len(MIX)]}"                # the foot of his neck, of the same skin as the rest of him: down inside the collar, spreading to the shoulders; and what he wears under the shirt
    A_ = np.linspace(0, 2 * math.pi, 41)
    (u0, v0, u1, v1), (cx, cy) = heads.CROP, NAPE[0]
    foot = [(.0555, .052), (.0558, .034), (.0563, .016), (.0575, -.002), (.0600, -.020), (.0640, -.036)]
    if damp:                                                  # his collar is open: between its fronts one sees as far as the round neck of the vest
        foot += [(.0672, -.046), (.0705, -.056), (.0740, -.066)]
    g.grid([[(-.020 + rr * .98 * math.cos(a), rr * math.sin(a), Z - .052 + max(dz, -.036 - .030 * max(0, math.cos(a)) ** 2)) for rr, dz in foot] for a in A_], M(skin_),
           uv=[[(u0 + (u1 - u0) * (THROAT[0][0] + .012 * math.sin(i * .5)), v0 + (v1 - v0) * (THROAT[0][1] + .050 * math.sin(a))) if damp and math.cos(a) > -.35 else (u0 + (u1 - u0) * (cx + .028 * math.sin(i * .35)), v0 + (v1 - v0) * (cy + .030 * math.cos(2 * a))) for i in range(len(foot))] for a in A_])
    a_, z_ = np.radians(np.linspace(-62, 62, 33)), np.linspace(1.408, 1.21, 22)
    wall = np.array([[(lambda h: h[3] if h[0] else .16)(tree.ray_cast(Vector((-.005, 0, z)), Vector((math.cos(a), math.sin(a), 0)))) for z in z_] for a in a_])
    wall = np.array([[wall[max(0, i - 2):i + 3, max(0, j - 2):j + 3].min() - .006 for j in range(22)] for i in range(33)]); wall = np.minimum(wall, np.interp(z_, (1.21, 1.36, 1.395, 1.408), (.150, .112, .084, .074))[None])
    for _ in range(4):
        wall[1:-1] = np.minimum(wall[1:-1], (wall[:-2] + 2 * wall[1:-1] + wall[2:]) / 4); wall[:, 1:-1] = np.minimum(wall[:, 1:-1], (wall[:, :-2] + 2 * wall[:, 1:-1] + wall[:, 2:]) / 4)
    brim = (lambda a, t: -.030 * math.cos(a) ** 6 * t) if not damp else (lambda a, t: (-.0190 + .034 * min(1, abs(a + .05) / .95) ** 2.3) * t * t)      # a scooped neck, not a cut across
    vest = np.array([[(-.005 + wall[i, j] * math.cos(a), wall[i, j] * math.sin(a), z + brim(a, 1 - j / 21)) for j, z in enumerate(z_)] for i, a in enumerate(a_)]); g.grid(vest, M("jumper"))
    if damp:
        g.tube([tuple(q) for q in vest[:, 0]], .0026, M("jumper"), 6)      # its ribbed edge
    # a towel round his neck, folded once along its length and soft with use: it lies on the collar behind, comes down over both lapels, one end is tucked in behind the bib, the other hangs over it
    def lie(b, r_):                                           # what a cloth dropped from above comes down on, at this bearing and this far from the middle of the neck
        x, y = -.018 + r_ * math.cos(math.radians(b)), r_ * math.sin(math.radians(b)); h = tree.ray_cast(Vector((x, y, 1.62)), Vector((0, 0, -1)))[0]
        return (x, y, h.z if h and h.z > 1.34 else 1.42)
    way_ = [(on(y, z, .004), y, z) for y, z in ((.058, 1.285), (.064, 1.322), (.072, 1.360), (.076, 1.396))]
    way_ += [lie(b, r_) for b, r_ in ((72, .092), (92, .090), (114, .086), (136, .082), (160, .080), (184, .080), (208, .081), (232, .084), (254, .088), (274, .091), (292, .093))]
    way_ += [(on(y, z, .004), y, z) for y, z in ((-.076, 1.390), (-.071, 1.345), (-.064, 1.298), (-.058, 1.250), (-.055, 1.205))]
    P = np.array(way_, float); run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    P = np.stack([np.interp(np.linspace(0, run[-1], 110), run, P[:, i]) for i in range(3)], 1)
    for _ in range(14):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    out_ = P - np.array((-.018, 0, 0)); out_[:, 2] = .085 * np.clip((P[:, 2] - 1.375) / .05, 0, 1); out_ /= np.linalg.norm(out_, axis=1, keepdims=True)
    bi = np.cross(tg, out_); bi /= np.linalg.norm(bi, axis=1, keepdims=True)
    q_ = np.linspace(-1, 1, 21); l_ = np.linspace(0, 1, len(P)); sw = s_ * 1.3
    half = .0290 + .0035 * np.sin(9 * l_ + sw) + .0020 * np.sin(23 * l_ + 1.7 * sw) - .006 * np.exp(-((l_ - .5) / .20) ** 2)      # gathered behind the neck, spread on the chest
    T_ = P[:, None] + bi[:, None] * (q_[None] * half[:, None])[..., None]
    bib = BVHTree.FromPolygons(np.concatenate([Q.reshape(-1, 3)]).tolist(), [(i * 30 + j, (i + 1) * 30 + j, (i + 1) * 30 + j + 1, i * 30 + j + 1) for i in range(40) for j in range(29)])
    rest = np.empty_like(T_); lift = np.empty(T_.shape[:2])
    for i in range(len(P)):                                   # every thread of it comes down on what is there: shirt and collar, and on the right the bib too
        for j in range(21):
            at, n_, _, far = tree.find_nearest(Vector(T_[i, j])); n_ = np.array(n_) * (1 if np.array(n_) @ out_[i] > 0 else -1)
            rest[i, j] = np.array(at) if far < .035 else T_[i, j]
            if l_[i] > .72:
                h_ = bib.ray_cast(Vector((.6, rest[i, j, 1], rest[i, j, 2])), Vector((-1, 0, 0)))
                if h_[0] and h_[0].x > rest[i, j, 0]:
                    rest[i, j] = h_[0]
    for _ in range(9):                                        # stiff enough to span a button and the edge of a lapel
        rest[1:-1] = .5 * rest[1:-1] + .25 * (rest[:-2] + rest[2:]); rest[:, 1:-1] = .5 * rest[:, 1:-1] + .25 * (rest[:, :-2] + rest[:, 2:])
    ph = 1.1 * np.sin(5 * l_ + sw) + 2.2 * l_
    h = .0074 + .0026 * np.cos(q_[None] * 5.2 + ph[:, None]) + .0011 * np.cos(q_[None] * 9.5 - 1.6 * ph[:, None]) + .0011 * np.sin(38 * l_ + sw)[:, None] * (1 - np.abs(q_[None]))
    h = h * (1 - np.abs(q_[None]) ** 3) ** .8 + .0008        # thick in the middle and rolled off to its edges: terry has no corner
    up = rest + out_[:, None] * h[..., None]
    g.grid(np.concatenate([up, rest[:, ::-1] - out_[:, None] * .001], 1), M("neck_towel"), closed_v=True)
    for e in (0, -1):                                         # its ends are hemmed
        g.tube([tuple(p) for p in up[e]], .0030, M("neck_towel"), 6)
    g.hair = []
    head(g, Z, "crop" if hair == "short" else hair, seed, *look, neat=True, strands=g.hair, damp=damp, open_neck=.0575)      # `damp`: hair wet from the steam, for the one the lens looks in the face
    bend = T(0, 0, .95) @ Rz(twist) @ Rx(side) @ Ry(lean) @ T(0, 0, -.95)      # bowed over the counter from the waist, `side` low on the right, the trunk turned `twist` to the left of the feet
    X = np.array(bend)
    g.v = [np.asarray(a, float) @ X[:3, :3].T + X[:3, 3] for a in g.v]
    g.hair = [a @ X[:3, :3].T + X[:3, 3] for a in g.hair]
    tm = M("trouser")
    for sg in (-1, 1):                                        # legs behind the cart
        g.tube([(-.045, sg * .078, .93), (-.015, sg * .086, .50), (-.03, sg * .092, .06)], [.086, .072, .060], tm, 16)
        g.box((.03, sg * .092, .035), (.26, .088, .070), M("trim_black"), bev=.022)
    return g


def lane_y(x):
    """Far-side walking line: behind the hawker by the shopfronts, clear of the tanks beyond."""
    t = min(1, max(0, (x + 3.2) / 2.6))
    return 13.11 - .59 * t * t * (3 - 2 * t)


# how the people the lens comes close to stand (drapes, at_ease). The two with a canopy carry it in the right hand: that forearm up under the cape, that shoulder with it, the head leant clear of the
# pole. The third waits with everything on the left leg; the clear film at the far stall holds hers in the left. The free foot is wherever it is comfortable, never beside the other
STANDS = {
    "dark_pack": dict(feet={-1: (-.015, 0.0), 1: (.115, 0.0)}, lean=-.80, turn=-7.0, drop=.020, stiff=.48, way=(-.040, -.115, -9.0, .034), gather=(.85, .03)),
    "olive": dict(feet={-1: (.125, 0.0), 1: (-.020, 0.0)}, lean=.55, turn=8.0, drop=.026, stiff=.62, way=(.046, -.150, 8.0, .022), gather=(1.2, .04)),
    "black_pack": dict(feet={-1: (.020, 0.0), 1: (-.095, 0.0)}, lean=-.62, turn=6.0, drop=.018, stiff=.42, way=(-.034, -.022, 7.0, .042), gather=(1.05, .05)),
    "olive_pack": dict(feet={-1: (.100, 0.0), 1: (-.030, 0.0)}, legs={-1: (.135, 0.0, 0.0, .014, 15.0), 1: (-.040, 0.0, 0.0, .004, 7.0)}, lean=.72, turn=-5.0, drop=.022, stiff=.55, way=(.042, -.120, -9.0, .046, .044), hitch=((-172, .050, 40), (-60, .020, 30)), gather=(1.7, .06)),      # bowed to the pans to see what is left in them, the bag sunk down into the small of his back; it has taken a little of his cape up with it
    "clear_pack": dict(feet={-1: (-.020, 0.0), 1: (.105, 0.0)}, legs={-1: (-.020, 0.0, 0.0, -.022, 4.0), 1: (.075, 0.0, 0.0, .030, 26.0)}, lean=.68, turn=6.0, drop=-.018, stiff=.50, way=(.036, .050, -8.0, .010), hitch=((112, .095, 34),), gather=(1.7, .06)),      # she carries hers on one arm: over that hip the hem hangs a hand higher
    # the one between those two at the far stall is nobody's twin: the pattern of "olive" cut off at the knee and hung on a body of his own (rehung). Both soles flat, the left a step out towards the counter and to the side, so that from over the
    # road one sees daylight between two legs; his weight back on the right one, that hip out, the right shoulder down with it, the trunk leant in over the left foot, a shoulder bag low on the hip
    "black_sling": dict(cloth="olive", cut=.515, feet={-1: (-.050, 0.0), 1: (.085, 0.0)}, legs={-1: (-.050, 0.0, 0.0, .010, 16.0), 1: (.085, 0.0, 0.0, .034, 13.0)}, lean=-.34, turn=11.0, drop=-.026, stiff=.50, way=(-.050, .135, 8.0, .040, .038), gather=(1.3, .10)),
    "coat_olive": dict(way=(-.036, .110, 9.0, .026)), "dark": dict(way=(.034, -.110, -8.0, .018)), "navy": dict(way=(.032, -.100, 7.0, .028)),
}


# and how their capes hang on them (tailored): where an elbow holds the film up, and the folds that fall from there. Each has its own; nothing goes round at one spacing. Side by side before one counter it is the outline that tells two people apart, so no two
# arms do the same thing: hers hangs heavy from a low elbow, with the fist round the pole a second, smaller corner high in front; he beside the scooter has his fist up under the collar bone and the film drops plumb from there; the one between them
# keeps his right arm in and has the left one in his pocket, wide; at the far stall one leans a forearm on the counter, one carries hers folded before her, and one has his right hand on the strap
FALLS = {
    "dark_pack": dict(slim=.93, elbows=((-62, .965, .112, .42), (-14, 1.270, .030, .2), (92, 1.13, .020)),
                      # hers is the back the lens comes closest to, and near black: only a flank that leans to the bulbs or to the signs down the street shows that it is wet film. So the folds are deep, no two alike, and a few long hard creases run across them
                      folds=((-66, 1.01, -61, .30, .022, .062, .046, 1), (-20, 1.24, -6, .30, .018, .078, .032), (-88, 1.03, -97, .30, .020, .050, .044, 1), (-102, 1.37, -110, .30, .020, .064, .046, 1), (-124, 1.18, -136, .30, .022, .046, .036, 1), (-150, .98, -166, .30, .028, .064, .048, -1),
                             (177, .94, 168, .30, .024, .050, .042, -1), (86, 1.11, 70, .30, .02, .07, .026), (102, 1.24, 116, .30, .02, .05, .026), (128, 1.30, 142, .30, .02, .05, .028), (18, 1.22, 24, .30, .03, .05, .018)),
                      nips=((-84, 1.045, 38, .110, .0045), (-94, .975, 22, .080, .0035), (-34, 1.215, -38, .110, .0055), (-92, 1.300, 52, .130, .006), (-94, .940, 77, .420, .0060), (-128, .780, -74, .380, .0055), (-148, .660, 68, .300, .0050))),
    "olive": dict(slim=.90, elbows=((-46, 1.14, .012, 1.9), (64, 1.030, .100)),
                  folds=((-50, 1.15, -33, .28, .020, .066, .028), (-72, 1.20, -92, .28, .016, .046, .026), (-112, 1.34, -122, .28, .020, .070, .022), (-150, 1.18, -162, .28, .024, .050, .020), (-25, 1.24, -14, .28, .022, .060, .022),
                         (60, .99, 50, .28, .02, .07, .034), (80, 1.02, 104, .28, .018, .050, .026), (150, 1.26, 138, .28, .03, .06, .020)),
                  nips=((-78, 1.195, 40, .100, .005), (-90, 1.250, 52, .090, .004), (-34, 1.190, -38, .110, .006), (76, 1.03, -20, .12, .008))),
    # the one beside the scooter shows its right flank: under the bag nothing holds the film out, so it comes in and falls plumb from there and from the shoulder, in soft pipes of every width, and keeps none of the barrel of what is under it
    "black_pack": dict(slim=.83, elbows=((-26, 1.285, .092, .05), (58, .970, .050)),
                       folds=((-160, .92, -163, .33, .020, .040, .034, 1), (-139, .91, -136, .33, .018, .046, .030, -1), (-178, .90, -180, .33, .022, .038, .030), (160, .91, 163, .33, .020, .044, .030, -1), (139, .97, 137, .33, .018, .040, .026, 1),
                              (-56, 1.24, -52, .33, .020, .056, .030, 1), (-28, 1.29, -22, .33, .018, .050, .030), (-82, 1.17, -86, .33, .016, .040, .028), (-101, 1.38, -106, .33, .018, .044, .030, 1), (-121, 1.16, -122, .33, .020, .036, .026, -1),
                              (58, .96, 48, .33, .02, .062, .032), (98, 1.18, 108, .33, .02, .045, .026), (18, 1.20, 15, .33, .03, .05, .020)),
                       nips=((-88, 1.300, 56, .120, .005), (-44, 1.265, -36, .100, .005), (74, .990, -24, .110, .007), (-112, .700, -66, .260, .0040))),
    "olive_pack": dict(slim=.95, elbows=((-44, 1.030, .058), (30, 1.215, .050)),
                       folds=((-46, 1.02, -34, .28, .020, .062, .034), (-66, 1.08, -84, .28, .016, .052, .030), (-120, 1.36, -138, .28, .020, .075, .026), (-146, .88, -100, .34, .020, .052, .034), (-172, .88, -176, .28, .030, .050, .026), (-14, 1.24, -6, .28, .022, .050, .020),
                              (30, 1.20, 20, .28, .02, .07, .032), (58, 1.22, 86, .28, .018, .06, .028), (120, 1.30, 134, .28, .02, .05, .022)),
                       nips=((-72, 1.055, 24, .110, .007), (-88, 1.140, 42, .110, .006), (-30, 1.070, -26, .110, .006), (52, 1.24, -20, .12, .007))),
    "clear_pack": dict(slim=.94, elbows=((24, 1.170, .070), (-100, 1.010, .040), (80, 1.060, .030)),
                       folds=((168, .93, 116, .34, .020, .054, .036), (-128, 1.02, -182, .20, .026, .070, .034), (-98, 1.00, -112, .20, .020, .056, .032), (150, .96, 142, .20, .028, .050, .026), (100, 1.30, 118, .20, .018, .066, .024), (24, 1.15, 14, .20, .02, .07, .030),
                              (62, 1.14, 84, .20, .018, .05, .026), (-50, 1.20, -40, .20, .024, .05, .020), (-172, .62, -146, .20, .020, .055, .024)),
                       nips=((-116, 1.045, 26, .110, .007), (-146, .560, -26, .150, .009), (-156, .500, -14, .110, .006), (62, 1.14, -24, .11, .006))),
    "black_sling": dict(slim=.92, elbows=((-70, 1.185, .030), (38, 1.030, .056)),
                        folds=((-66, 1.17, -48, .50, .020, .052, .028), (-92, 1.20, -118, .50, .018, .052, .030), (-150, 1.10, -160, .50, .024, .050, .022), (142, 1.28, 128, .50, .022, .060, .024), (38, 1.02, 28, .50, .02, .06, .030), (172, 1.05, 166, .50, .028, .045, .024), (122, 1.33, 116, .50, .018, .040, .022, 1), (-170, 1.28, -164, .50, .020, .044, .026, -1)),
                        nips=((-90, 1.185, 24, .120, .009), (56, 1.05, -20, .12, .009))),
}
for k_, v_ in FALLS.items():
    STANDS[k_]["fall"] = v_


# and what each of them carries does to it (drawn): pulls, then presses. Under the foot of a pack the film is pushed out and hangs between its two lower corners in a swag or two; from the corner that bears the most the long folds run aslant to the
# hem, others cross them from the strap under the arm; lower down a knee or a calf stops them, never at one height
LOADS = {
    "dark_pack": (((-151, .905, -94, .36, .055, .0170, .0340, .0250), (-160, .890, -130, .40, -.030, .0150, .0300, .0200), (-176, .885, -183, .37, .018, .0170, .0340, .0220), (163, .890, 142, .36, -.045, .0160, .0320, .0220),
                   (-149, .880, -207, .895, .110, .0170, .0170, .0150), (-94, 1.030, -143, .640, -.055, .0150, .0240, .0150), (-84, .860, -118, .480, .045, .0150, .0280, .0150),
                   (-114, 1.370, -72, 1.110, -.030, .0150, .0240, .0130), (-92, 1.370, -54, 1.180, .030, .0140, .0220, .0100),
                   (-136, .490, -96, .560, .040, .0180, .0280, .0110), (-30, 1.240, -52, .700, .045, .0160, .0320, .0190), (-58, 1.300, -76, 1.020, -.020, .0150, .0230, .0110)),
                  ((180, .825, 34, .050, .0240), (-122, .530, 20, .070, -.0160), (-166, .480, 17, .060, .0140), (-88, .600, 16, .080, .0120))),
    "olive": (((-108, 1.330, -150, .860, .050, .0160, .0300, .0190), (-82, 1.120, -128, .480, -.055, .0160, .0340, .0200), (-60, 1.080, -92, .380, .045, .0170, .0340, .0190), (-152, 1.200, -110, .700, .040, .0160, .0280, .0160), (-172, 1.000, -142, .400, -.030, .0170, .0340, .0200),
               (-130, .600, -82, .520, -.040, .0180, .0270, .0150), (-166, .460, -124, .530, .030, .0170, .0260, .0130), (52, 1.120, 88, .560, .040, .0160, .0320, .0180)),
              ((-118, .560, 18, .070, .0150), (-152, .500, 18, .070, -.0150), (-82, .480, 16, .060, -.0110))),
    "black_pack": (((-151, .905, -133, .420, .018, .0170, .0340, .0190), (-167, .890, -160, .400, -.012, .0165, .0330, .0180), (178, .885, 176, .410, .010, .0170, .0340, .0180), (157, .890, 149, .430, -.016, .0170, .0340, .0160), (-148, .880, -208, .890, .080, .0190, .0190, .0090),
                    (-66, 1.060, -84, .540, -.022, .0170, .0310, .0150), (-98, 1.210, -103, .560, .016, .0165, .0320, .0150), (-106, 1.370, -80, 1.110, -.020, .0160, .0250, .0080), (-40, 1.150, -52, .640, .020, .0175, .0330, .0125),
                    (-120, .560, -88, .500, -.022, .0195, .0290, .0075)),
                   ((180, .825, 33, .050, .0110), (-112, .540, 19, .080, -.0120), (-72, .520, 17, .080, .0100))),
    "olive_pack": (((-150, .885, -98, .380, .055, .0190, .0390, .0270), (-162, .870, -134, .400, -.035, .0180, .0360, .0230), (-176, .870, -188, .420, .020, .0190, .0380, .0240), (164, .875, 146, .420, -.040, .0180, .0360, .0220), (-148, .855, -208, .865, .105, .0190, .0190, .0150),
                    (-88, 1.050, -140, .620, -.055, .0180, .0310, .0190), (-112, 1.360, -80, 1.040, -.030, .0170, .0280, .0160), (-70, 1.060, -106, .600, .045, .0180, .0330, .0190),
                    (-138, .530, -90, .610, .040, .0200, .0290, .0170), (-184, .470, -146, .450, -.030, .0190, .0280, .0140)),
                   ((180, .815, 32, .052, .0200), (-126, .560, 20, .075, -.0190), (-160, .520, 17, .065, .0160), (-96, .560, 16, .080, .0150))),
    "clear_pack": (((-150, .965, -110, .380, .050, .0180, .0370, .0240), (154, .965, 126, .400, -.045, .0180, .0370, .0240), (-168, .950, -180, .360, .022, .0180, .0350, .0220), (170, .950, 157, .480, .020, .0170, .0320, .0180), (-152, .935, -206, .945, .095, .0190, .0190, .0150),
                    (110, 1.040, 152, .600, .050, .0170, .0300, .0170), (-102, 1.060, -148, .620, -.045, .0170, .0300, .0170), (126, 1.330, 102, 1.050, .025, .0160, .0260, .0140), (-126, 1.330, -98, 1.060, .022, .0160, .0260, .0140),
                    (140, .540, 188, .470, -.040, .0190, .0280, .0160), (-176, .420, -134, .500, .030, .0180, .0270, .0140)),
                   ((180, .905, 30, .050, .0210), (150, .500, 18, .070, -.0160), (-158, .480, 18, .065, .0150))),
    "black_sling": (((112, .760, 84, .520, .022, .0190, .0330, .0230), (134, .770, 142, .520, -.016, .0190, .0330, .0220), (190, 1.300, 166, .540, -.060, .0210, .0460, .0300), (172, 1.180, 150, .760, .050, .0180, .0330, .0220), (214, 1.180, 196, .530, .035, .0210, .0450, .0270), (230, 1.060, 222, .540, -.020, .0190, .0380, .0180),
                     (154, 1.370, 112, 1.090, -.035, .0170, .0280, .0160), (98, 1.350, 66, 1.000, .035, .0170, .0290, .0170), (188, .860, 150, .690, .030, .0180, .0240, .0170)),
                    ((112, .655, 30, .045, .0180), (178, .640, 18, .080, -.0140))),
}
for k_, v_ in LOADS.items():
    STANDS[k_]["load"] = v_


def keep_shared():
    """assets/cloth is not only ours: modules/interior.py lets its lace fall with the same solver, often at the same moment. Our own settled sheets are hoods
    (81 x 51, see hood()); any other, and whatever a live process is still writing, is marked as used so that cloth.prune() leaves it alone."""
    for n in os.listdir(cloth.CACHE):
        f = f"{cloth.CACHE}/{n}"
        if n.endswith(".tmp.npz"):
            other = os.path.exists(f"/proc/{n.split('.')[-3]}")
        else:
            other = n.startswith("hood_") and n.endswith(".npz") and np.load(f)["g"].shape[:2] != (81, 51)
        if other:
            cloth.USED.add(f)


CAST = {
    "dark_pack": lambda: figure(1, "pon_dark", "bag_black", False, "long", "shoe_white", hem=.31, look=(15, -30, -7), grid=HERO, stand=STANDS["dark_pack"]),
    "olive": lambda: figure(2, "pon_olive", None, False, "short", "shoe_white", "trouser", .26, look=(13, -21, 6), grid=HERO, yoke=True, stand=STANDS["olive"], neck=1.04, nape=.012, snug=.55),
    "black_pack": lambda: figure(3, "pon_black", "bag_black", True, "short", "shoe_dark", hem=.35, look=(9, 13, 5), grid=HERO, stand=STANDS["black_pack"]),
    "clear": lambda: figure(4, "pon_clear", None, True, "long", "shoe_dark", "trouser_b", .22),
    "clear_pack": lambda: figure(5, "pon_clear", "bag_black", False, "long", "shoe_white", hem=.20, look=(11, -22, -6), grid=HERO, stand=STANDS["clear_pack"]),
    "navy": lambda **k: coat(6, "canvas_navy", True, "short", "shoe_dark", "trouser", look=(8, 6, -3), **k),
    "olive_pack": lambda: figure(7, "pon_olive", "bag_grey", True, "bob", "shoe_dark", "trouser", .30, look=(12, -17, -5), grid=HERO, stand=STANDS["olive_pack"]),
    "dark": lambda **k: coat(10, "canvas_dark", False, "short", "shoe_dark", "trouser_b", **k),
    "coat_olive": lambda **k: coat(8, "canvas_olive", False, "short", "shoe_white", "trouser", look=(12, 14, 4), **k),
    "black_sling": lambda: figure(14, "pon_black", None, False, "crop", "shoe_white", "trouser_b", .26, look=(13, 15, -5), grid=HERO, stand=STANDS["black_sling"], sling="bag_grey", neck=1.03, nape=.030, snug=1.0),
    # bare heads in a row under the lanterns of the Golden Dragon looked like one man five times over: three of them have come out in something
    "coat_flat": lambda **k: coat(9, "canvas_dark", False, "crop", "shoe_dark", "trouser", look=(10, 12, 3), on=("flat", "bag_grey"), **k),
    "coat_cap": lambda **k: coat(12, "canvas_navy", False, "short", "shoe_white", "trouser_b", look=(8, -16, -4), on=("cap", "canvas_navy"), **k),
    "coat_bucket": lambda **k: coat(11, "canvas_olive", False, "crop", "shoe_dark", "trouser", look=(6, 10, 2), on=("bucket", "canvas_olive"), **k),
}


def ease_of(k):
    """How one of them stands (arguments of `easy`; the shoulder of whoever carries a pack drops furthest)."""
    return list(CAST).index(k) + 1, 1.25 if "pack" in k else 1.0, STANDS.get(k, {}).get("way")


def cast(only=None):
    """Everybody who stands still, as geometry, each settled on the hip he rests on."""
    return {k: at_ease(CAST[k](), *ease_of(k)) for k in CAST if only is None or k in only}


COATS = ("navy", "dark", "coat_olive", "coat_flat", "coat_cap", "coat_bucket")      # they have sleeves: under a canopy one of them goes up to its pole. A cape hides what holds it


def under_canopy(k, a, b):
    """One of the coats with a forearm up to the pole that runs from `a` up to `b` (in the figure's own space, as he stands)."""
    bend, p = easy(*ease_of(k)), [np.array(q, float) for q in (a, b)]
    for i, q in enumerate((np.array(a, float), np.array(b, float))):      # where those points were before he shifted his weight
        for _ in range(12):
            p[i] = p[i] + q - bend(p[i])
    return at_ease(CAST[k](pole=(p[0], p[1] - p[0])), *ease_of(k))


def build(coll):
    r = random.Random(8)
    F = cast()
    HAIR = {k: hair_curves("hair_" + k, g.hair) for k, g in F.items() if getattr(g, "hair", None)}
    F = {k: g.mesh("person_" + k, 50) for k, g in F.items()}
    HOODED = {"black_pack": 3, "clear": 4, "navy": 6, "olive_pack": 7}
    for k in HOODED:
        F[k]["hood_up"] = 1                                   # checks/audit.py tests these for hair outside the hood
    F["walk_navy"] = walker("person_walk_navy", 16, "pon_navy", None, True, "short", "shoe_dark", "trouser", .50)
    F["walk_clear"] = walker("person_walk_clear", 18, "pon_clear", None, True, "bob", "shoe_white", "trouser", .48, offset=6)
    F["walk_black"] = walker("person_walk_black", 19, "pon_black", "bag_grey", False, "short", "shoe_white", "trouser_b", .50, offset=13)
    F["walk_olive"] = walker("person_walk_olive", 20, "pon_olive", None, True, "long", "shoe_dark", "trouser", .47, offset=18)
    for k in ("walk_navy", "walk_clear", "walk_olive"):
        F[k]["hood_up"] = 1
    U = {m: umbrella(m) for m in ("umb_black", "umb_clear", "umb_plaid", "umb_plaid_b")}
    n = [0]
    placed = []                                              # (track, has umbrella)

    def person(kind, x, y, h, umb=None, s=1.0, path=None, tilt=None, lift=.07, hand=1, spin=None, grip=SHAFT):
        i = n[0]; n[0] += 1
        root = bpy.data.objects.new(f"PED_{i:03d}", None)
        coll.objects.link(root)
        sway = Ry(r.uniform(-1.5, 4.5)) @ Rx(r.uniform(-2.5, 2.5)) if path is None else Ry(2.0)
        me = F[kind]
        if umb:
            grip = SLEEVE if kind in COATS and grip is SHAFT else grip
            lx, ly = tilt or (r.uniform(-.11, .11), r.uniform(-.12, .12))      # canopy lean in world axes
            q = Rz(-h) @ Vector((lx, ly, 1)).normalized()
            stem = T(grip[0] * s, grip[1] * s * hand, (1.775 + lift) * s) @ q.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Rz(r.uniform(0, 45) if spin is None else spin)
            if kind in COATS:
                to = (S(s) @ sway).inverted() @ stem
                me = under_canopy(kind, to @ Vector((0, 0, -FIST)), to @ Vector((0, 0, -FIST + .1))).mesh(f"person_{kind}_{i:03d}", 50)
                if kind in HOODED:
                    me["hood_up"] = 1
        o = inst(me, f"PED_{i:03d}_{kind}", coll, S(s) @ sway); o.parent = root
        if kind in HAIR:
            hr_ = bpy.data.objects.new(f"PED_{i:03d}_hair", HAIR[kind]); coll.objects.link(hr_); hr_.parent = root; hr_.matrix_basis = S(s) @ sway
        if umb:
            u = inst(U[umb], f"PED_{i:03d}_umbrella", coll, stem); u.parent = root
        root.location = (x, y, float(W.ground(x, y)))
        root.rotation_euler = (0, 0, math.radians(h))
        if path is not None:
            key(root, "location", [(f, (px, py, float(W.ground(px, py)))) for f, px, py, _ in path], "LINEAR")
            key(root, "rotation_euler", [(f, (0, 0, math.radians(a))) for f, _, _, a in path], "LINEAR")
        else:                                                # weight shifting, not a statue
            root.keyframe_insert("rotation_euler", frame=1)
            for fc in fcurves(root.animation_data):
                m = fc.modifiers.new("NOISE")
                m.scale, m.strength, m.phase = 95 + 7 * (i % 5), (.022 if fc.array_index < 2 else .07), i * 7.7 + 31 * fc.array_index
        return root

    ts = np.linspace(1, W.FRAMES, 61)
    still = lambda x, y: np.repeat(np.array([[x, y]], float), len(ts), 0)

    def fixed(kind, x, y, h, umb=None, s=1.0, room=None, nudge=(0.0, 0.0), **k):
        placed.append((still(x, y), bool(umb) if room is None else room))      # `room` False: he asks for no more of it than somebody without a canopy
        person(kind, x + nudge[0], y + nudge[1], h, umb, s, **k)      # `nudge`: a step aside after his place was taken, so that the crowd drawn round it stays as it was
    # near stall queue: the Shot 05 trio, seen from the front three-quarter in Shot 06
    fixed("dark_pack", 2.90, 2.78, -44, "umb_plaid", 1.0, tilt=(-.16, .10), lift=-.03, hand=-1, grip=GRIP)
    # these two step closer to the counter without hiding behind each other: keeps the trio readable while opening the kerb-side wet paving reflections in Shots 05 and 06
    fixed("olive", 3.52, 3.09, -58, None, .97, nudge=(.02, -.14))
    fixed("black_pack", 4.405, 3.46, -74, "umb_black", 1.02, nudge=(.00, -.09), tilt=(-.06, .16), lift=-.05, hand=-1, grip=(.168, .168))
    AT_WORK = (((.16, .14, -.98), (.40, -.22, -.89)), ((.18, -.12, -.98), (.42, .24, -.87)))      # both forearms down behind the pots, busy: the sleeves end below the rims
    AT_WOK = (((.06, .13, -.99), (.36, -.56, -.75)), ((.40, -.26, -.88), (.80, .14, -.58)))      # the right one reaching over the wok, elbow out, the left one low across the apron: both sleeves end behind the pots and the waffle rack
    vms = {"near": vendor(5, (27, -9, 4), AT_WOK, shirt="shirt_work", lean=12, side=6.0, twist=-13.0, damp=True), "far": vendor(2, (21, -18, 4), AT_WORK, shirt="shirt_work", lean=9), "chestnut": vendor(3, (18, 10, -4), shirt="shirt_check")}
    vhr = {k: hair_curves("hair_vendor_" + k, g.hair) for k, g in vms.items()}
    vms = {k: g.mesh("vendor_" + k, 50) for k, g in vms.items()}
    for nm, x, y, h in (("near", 4.48, 1.12, 150), ("far", -5.62, 12.45, -96), ("chestnut", 11.75, 1.40, 120)):
        vm = vms[nm]
        placed.append((still(x, y), False))
        inst(vm, "VENDOR_" + nm, coll, T(x, y, .0) @ Rz(h))
        hr_ = bpy.data.objects.new(f"VENDOR_{nm}_hair", vhr[nm]); coll.objects.link(hr_); hr_.matrix_world = T(x, y, .0) @ Rz(h)
    fixed("clear", 11.08, 3.08, -80); fixed("dark", 12.18, 3.10, -104)
    # far stall queue: a hood clear of the menu board, then a bare head turned to the cook and an umbrella at the far end of the counter, three loads at three heights. Shots 01 and 04 look through the gap between them at the hawker's face, his baskets
    # and a pan of fish balls, and through it the stall mirrors in the road
    fixed("olive_pack", -5.92, 10.80, 84, None, .955, nudge=(-.02, .06)); fixed("black_sling", -4.98, 10.76, 150, None, 1.025, nudge=(.47, .10)); fixed("clear_pack", -4.02, 10.84, 122, "umb_plaid_b", .965, nudge=(.40, -.03), tilt=(.07, -.09), lift=-.05, grip=GRIP)
    fixed("navy", -8.32, 11.02, 38, "umb_black", 1.02, False, (.057, -.047), tilt=(-.02, .09), spin=.5, grip=(.150, .150))      # tipped to the shops, inside the kerb, a flat of its hem to the next canopy; `room` and `spin` leave the dice for the crowd below as they were
    # far-side foot traffic: one file at one pace, so spacing never changes
    x = -30.0
    kinds = ("walk_navy", "walk_clear", "walk_black", "walk_olive")
    i = 0
    while x < 86:
        fr = list(range(1, W.FRAMES, GAIT)) + [W.FRAMES]
        px = [x - SPEED * (f - 1) / 30 for f in fr]
        path = [(f, q, lane_y(q), 180 + math.degrees(math.atan2(-(lane_y(q + .2) - lane_y(q - .2)), .4)) * -1) for f, q in zip(fr, px)]
        u = (None, "umb_black", None, "umb_clear", None, "umb_plaid")[i % 6] if px[-1] > .4 else None      # no room for a canopy behind the hawker
        xs = x - SPEED * (ts - 1) / 30
        placed.append((np.stack([xs, [lane_y(q) for q in xs]], 1), bool(u)))
        person("walk_navy" if n[0] == 38 else kinds[i % 4], x, lane_y(x), 180, u, r.uniform(.95, 1.03), path)      # number 38 passes behind the round mirror of a parked scooter as Shot 05 looks that way: against a pale cape it was a hole punched in him, so he wears a dark one
        x += r.choice((1.75, 2.1, 2.6, 3.4)); i += 1
    # Everyone else waits. Rejection against solids, scooters and every other track,
    # with room for both bodies and canopies; checks/audit.py re-proves it on the meshes.
    from modules.vehicles import SCOOTERS
    PARKED = (*SCOOTERS, (9.5, 11.3, 0, -4))                  # a scooter used to stand here: its slot stays reserved while the crowd is drawn, then three people get it (below)
    R_BODY, R_UMB, R_HEAD = .50, .785, .16                    # canopies are held off the shoulder: their reach counts from the person

    TARPS = ((1.45, .9, 5.0, 3.35), (10.45, 1.2, 12.75, 3.15), (-7.35, 10.65, -3.4, 12.75))      # low canvas: hoods only

    def clear(p, umb):
        if umb and any(((p[:, 0] > a - R_UMB) & (p[:, 0] < c + R_UMB) & (p[:, 1] > b - R_UMB) & (p[:, 1] < d + R_UMB)).any() for a, b, c, d in TARPS):
            return False
        for x0, y0, x1, y1 in W.SOLIDS.values():
            dx, dy = np.maximum(np.maximum(x0 - p[:, 0], p[:, 0] - x1), 0), np.maximum(np.maximum(y0 - p[:, 1], p[:, 1] - y1), 0)
            if (np.hypot(dx, dy) < (R_UMB if umb else R_BODY)).any():
                return False
        for sx, sy, _, sh in PARKED:
            c, q = math.cos(math.radians(sh)), math.sin(math.radians(sh))
            u, v = (p[:, 0] - sx) * c + (p[:, 1] - sy) * q, -(p[:, 0] - sx) * q + (p[:, 1] - sy) * c
            if ((np.abs(u) < 1.05 + R_BODY) & (np.abs(v) < .50 + R_BODY)).any():
                return False
        far = p[:, 1] > W.LANE_Y
        if (np.where(far, W.KERB_F + .15 + R_BODY - p[:, 1], p[:, 1] - (W.KERB_N - .15 - R_BODY)) > 0).any():
            return False
        for q, u in placed:
            need = 2 * R_UMB if umb and u else R_UMB + R_HEAD if umb or u else 2 * R_BODY
            if (np.hypot(*(p - q).T) < max(need, 2 * R_BODY)).any():
                return False
        return True

    ks = ("navy", "olive_pack", "clear", "clear_pack", "dark", "coat_olive", "black_pack")
    us = ("umb_black", None, "umb_clear", None, "umb_plaid_b", None, "umb_plaid")

    # five at the dispensary (and two under the lanterns next door, who only wear something else), by number. The dice put five hooded backs in a row there: two of them now talk, face to face, two stand half behind each other, and there are a plaid canopy and a clear one, held out towards the kerb where
    # the file along the shops passes clear of them. Changed after their places were drawn, so nobody else moves: who, turned to, stepped aside, canopy and how it is held
    INSTEAD = {57: dict(kind="dark", h=24, s=1.035), 58: dict(h=190, s=.955, umb="umb_clear", nudge=(.20, -.28), tilt=(-.02, .16), spin=21.0, lift=.03, grip=(.168, .168)), 59: dict(kind="olive", h=152, s=1.02, nudge=(-.22, .13)),      # she half before his shoulder, 38 degrees between them, under a clear canopy tipped back to the shop: tipped to the road it held up a mirror to every sign over it
               60: dict(h=152, s=.95, umb="umb_plaid", nudge=(-.10, -.26), tilt=(-.03, -.10), spin=12.0, lift=.02, grip=GRIP), 61: dict(kind="coat_olive", h=216, umb="umb_clear", nudge=(.02, -.18), tilt=(.05, -.07), spin=27.0, grip=(.168, .168)),
               102: dict(kind="coat_cap"), 104: dict(kind="coat_bucket"), 105: dict(kind="dark", h=264, umb="umb_black", tilt=(-.02, -.17), spin=5.0, grip=(.168, .168))}

    def crowd(x, y, h, jx=.5, jy=.35):
        k, u = ks[r.randrange(7)], us[r.randrange(7)]
        for n_ in range(500):
            s_ = min(1.6, n_ / 60)
            px, py = x + r.uniform(-jx, jx) * s_, y + r.uniform(-jy, jy) * s_
            if n_ == 250:
                u = None
            if clear(still(px, py), bool(u)):
                q = dict(kind=k, h=h + r.uniform(-14, 14), umb=u, s=r.uniform(.94, 1.04), room=bool(u)) | INSTEAD.get(n[0], {})
                return fixed(q.pop("kind"), px, py, q.pop("h"), **q)
    for i in range(9):                                       # waiting along the far kerb and at the dispensary
        crowd(1.2 + i * .85, 11.35, r.choice((86, 94, 170, 10)), .4, .30)
    for x, y, h in ((-7.9, 11.3, 60), (-9.0, 11.6, 100), (-10.3, 11.4, 84), (-12.0, 11.6, 95), (-13.6, 11.5, 90)):
        crowd(x, y, h)
    # the alley: knots of one to three who wait together, never a file along the wall. On either side 2.5 to 4.5 m of bare wet setts lie between one knot and the next, the wet middle of its mouth, which
    # Shot 01 looks down, stays free, and every canopy keeps a hand clear of the shop fronts, its pole held well off the face. These people throw dice of their own: the crowd after them finds the dice
    # (9735 words further on) and the numbering just as the file of 36 who used to stand here left them, so not one of it moves
    dice, r, n_ = r, random.Random(36), n[0]
    for k, x, y, h, u in (
            ("coat_olive", -2.40, 15.64, 278, None), ("black_pack", -2.27, 16.80, 264, "umb_plaid_b"), ("olive", -2.24, 18.08, 262, "umb_plaid_b"),      # left wall
            ("clear", -1.58, 22.45, 318, None), ("olive_pack", -1.22, 23.40, 262, "umb_plaid"),
            ("clear_pack", -1.95, 27.40, 273, None),
            ("navy", -2.20, 30.95, 250, None), ("black_pack", -1.75, 32.00, 285, "umb_plaid_b"),
            ("coat_olive", -2.10, 36.30, 283, None), ("navy", -1.55, 37.20, 230, None),
            ("olive_pack", -1.90, 41.00, 283, None),
            ("clear_pack", -.33, 14.90, 66, "umb_clear"), ("dark", -.20, 16.02, 214, None),      # right wall: she looks up the street, he in under her canopy at her
            ("navy", -.30, 19.40, 86, "umb_clear"), ("clear", -.22, 20.45, 205, None),
            ("olive_pack", -.55, 24.90, 99, "umb_clear"),
            ("dark", -.50, 28.60, 79, "umb_plaid"), ("black_pack", -.95, 29.65, 40, None),
            ("coat_olive", -.45, 33.50, 87, None), ("navy", -.75, 34.50, 93, "umb_plaid"),
            ("olive_pack", -.55, 38.20, 102, None), ("coat_olive", -.60, 39.35, 96, "umb_clear")):
        fixed(k, x, y, h, u, r.uniform(.94, 1.04), grip=(.168, .168))
    r = dice
    r.getrandbits(32 * 9735); n[0] = n_ + 36
    for i in range(14):                                      # shoulder to shoulder outside the Golden Dragon: Shot 05's left edge
        crowd(5.3 + i * .55, 11.4 if i % 3 else 12.4, r.choice((80, 100, 60, 250, 180, 6)), .35, .25)
    for i in range(44):                                      # Golden Dragon side and beyond
        crowd(8.4 + i * .66, 11.45, r.choice((92, 84, 176, 4, 268)), .5, .40)
    for x, y, h in ((8.2, 3.1, 0), (9.5, 2.6, 6), (14.8, 3.1, 0), (15.7, 2.1, 180), (17.1, 3.1, 170), (18.5, 2.1, 0), (22.4, 3.0, 180), (24, 2.2, 0), (26, 3.1, 0), (28, 2.6, 180), (31, 2.8, 0), (33, 2.4, 0)):
        crowd(x, y, h)
    # and the three under their canopies before the Golden Dragon, in the slot kept free above. They come last, so nobody else moves
    for k, x, h, u, tl, sp in (("coat_flat", 8.50, 268, "umb_black", (.02, -.08), 9), ("clear", 9.38, 92, None, None, None), ("dark", 10.24, 272, "umb_clear", (-.02, -.08), 31)):
        fixed(k, x, 11.32, h, u, .98, tilt=tl, spin=sp)
    # and behind them a second row, each seen past a shoulder of the first from Shot 05, so that the lit window has a crowd before it and not a file. There is half a metre between the first row's backs and the people who walk by along the
    # fish tanks (y 12.05, their canopies 11.87): a coat or a cape fits in it turned to the road or to the glass, with a bare head or a hood. One more stands in front, his canopy held out over the kerb
    for k, x, y, h, u, s_, tl, sp in (
            ("dark", 9.80, 11.69, 50, None, .96, None, None), ("coat_olive", 11.40, 11.72, 250, None, 1.01, None, None), ("coat_bucket", 11.77, 11.17, 268, "umb_plaid_b", .99, (-.02, -.14), 17),
            ("navy", 12.30, 11.74, 310, None, .96, None, None), ("coat_cap", 12.90, 11.66, 250, None, .985, None, None), ("olive", 14.30, 11.75, 310, None, .95, None, None),
            ("coat_olive", 15.57, 11.76, 230, None, .97, None, None), ("dark", 16.50, 11.69, 50, None, 1.00, None, None)):
        fixed(k, x, y, h, u, s_, tilt=tl, spin=sp, grip=(.168, .168))
    keep_shared()
    cloth.prune()
