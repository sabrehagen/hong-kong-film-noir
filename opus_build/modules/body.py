"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree
from core import gait, garments, world as W
from core.geo import Geo, T, Rz, Rx, S, fcurves
from core.mats import M


def nz(a, z, s):
    return (math.sin(a * 3 + z * 17 + s) * .5 + math.sin(a * 5 - z * 31 + 2.1 * s) * .3 + math.sin(a * 2 + z * 47 + s * 3.3) * .35)


SOLE, AFT, WIDE = .368, .026, .170                            # length of a boot; how far its heel stands behind the origin; its breadth over the lugs at the ball (the sole without them is .42 of its length: a last, not an egg)
LUG = .0076                                                   # how far the lugs of the outsole stand out from under it


def boot(side):
    """A mid trail boot on a real last: waisted on the inside, nearly straight on the outside, the toe swung in to the big toe; walls that stand up from a stepped sole and turn over, short and firm, into a flat vamp.
    The upper is one closed sheet over that last. What is sewn or moulded on to it is drawn in the flat (metres along the shoe, metres up from the welt) as distance fields, so every layer has its true thickness,
    a cut edge and its own leather, and where two bands meet the corner between them is filled as in a moulding."""
    g = Geo()
    g.M = T(0, -AFT, 0)                                       # everything below is measured from the back of the heel
    B, Rb, Ms, Lc, st, ey, Sk, Wb = (M(n) for n in ("boot", "boot_rubber", "boot_mesh", "lace", "stitch", "eyelet", "sock", "webbing"))
    L, IN, BW = SOLE, -side, WIDE - 2 * LUG                   # IN: which way x runs towards the inside of the foot; BW: breadth of the sole itself
    ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    hump = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
    pc = gait._pchip
    # --- the last: half width and middle line of the sole (shares of its breadth), heel t = 0 to toe t = 1. Inner edge = middle + half, outer = middle - half
    TK = (0, .05, .12, .20, .29, .37, .44, .51, .58, .65, .71, .78, .85, .92, 1)
    HK = (.326, .344, .358, .360, .360, .366, .386, .420, .460, .490, .498, .482, .442, .386, .330)
    CK = (0, 0, 0, -.004, -.020, -.032, -.032, -.020, -.002, .010, .016, .026, .040, .054, .064)
    def ends(t):                                              # both ends are blunt: nearly straight across, with round corners
        return np.clip(1 - np.clip((.085 - t) / .085, 0, 1) ** 2.3, 0, 1) ** (1 / 2.3) * np.clip(1 - np.clip((t - .865) / .135, 0, 1) ** 2.5, 0, 1) ** (1 / 2.35)
    half, mid = lambda t: BW * pc(t, TK, HK) * ends(t), lambda t: BW * pc(t, TK, CK)
    w = np.linspace(0, math.pi, 4001); t_ = (1 - np.cos(w)) / 2
    def rim(sgn, t):
        return np.stack([mid(t) + sgn * half(t), t * L], 1)
    R_ = np.r_[rim(-1, t_), rim(1, t_)[::-1][1:-1]]           # heel, outer edge, toe, inner edge: x runs towards the inside
    a_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[R_, R_[:1]], axis=0), axis=1))]
    def edge(s, off=0.0):                                     # the outline by its length, and straight out from it
        s = np.remainder(s, a_[-1]); q = lambda s: np.stack([np.interp(np.remainder(s, a_[-1]), a_, np.r_[R_[:, k], R_[0, k]]) for k in (0, 1)], -1)
        d = q(s + .0030) - q(s - .0030); d /= np.linalg.norm(d, axis=-1, keepdims=True)
        return q(s) + np.stack([-d[..., 1], d[..., 0]], -1) * np.asarray(off)[..., None]
    spring = lambda y: .0170 * np.clip((y / L - .72) / .28, 0, 1) ** 2 + .0030 * np.clip((.07 - y / L) / .07, 0, 1) ** 2      # the toe springs clear of the ground, the heel is bevelled
    top_ = lambda y: .0345 + .0065 * ss((.56 - y / L) / .34)   # the sole is thicker under the heel
    out = lambda p, z: np.stack([p[..., 0] * IN, p[..., 1], z], -1)
    def put(P, m, closed=False, toward=None):                 # a sheet, turned to face away from `toward`
        P = np.asarray(P); i, j = P.shape[0] // 2, P.shape[1] // 2
        n_ = np.cross(P[i + 1, j] - P[i, j], P[i, j + 1] - P[i, j]) if P.shape[1] > j + 1 else np.cross(P[i + 1, j] - P[i, j], P[i, j] - P[i, j - 1])
        g.grid(P, m, closed_u=closed, flip=bool(n_ @ (P[i, j] - np.asarray(toward)) < 0))
    # --- the sole: outsole, a groove, the midsole, and the step of the welt the upper stands on
    s = np.linspace(0, a_[-1], 560, endpoint=False)
    tip = ss((edge(s)[:, 1] / L - .925) / .03)                # round the tip the rubber runs up smooth on to the toe
    arch = .0045 * hump(edge(s)[:, 1] / L, .43, .07)
    P = []
    for d, z, k in ((-.020, .0040, 1), (-.0020, .0040, 1), (.0000, .0058, 1), (.0012, .50, 0), (.0008, .600, 0), (-.0010, .615, 0), (-.0010, .645, 0), (.0012, .665, 0), (.0022, .80, 0), (.0020, .945, 0), (.0008, .990, 0), (-.0010, 1.0, 0), (-.0150, 1.005, 0)):
        p = edge(s, d + .0058 * tip * (d > -.002)); h = top_(p[:, 1])
        P.append(out(p, (z + arch if k else z * h) + spring(p[:, 1])))
    put(np.array(P).transpose(1, 0, 2), Rb, True, (0, L * .5, .02))
    put(np.stack([P[0], P[0] * (.05, 1, 1)], 1), Rb, True, (0, L * .5, .10))
    # its lugs: cleated blocks, long and short by turns, each leaning the way it has to grip, drafted towards the top and cut off square
    n = int(round(a_[-1] / .0215 / 2)) * 2; pitch = a_[-1] / n
    for i in range(n):
        s0 = (i + .5) * pitch; y = float(edge(s0)[1]) / L
        if y > .955:
            continue
        big, rake = i % 2 == 0, (-.0045 if y > .5 else .0045) * (1 if s0 < np.interp(.999, t_, a_[:len(t_)]) else -1)
        w_, h_, d_ = (.0080, .0265, LUG) if big else (.0070, .0205, LUG * .84)
        d_ = d_ * (1 - .45 * float(ss((y - .88) / .08))); rows = []
        for u, e in ((-1, 0), (-1, .55), (-.86, 1), (-.3, 1), (.3, 1), (.86, 1), (1, .55), (1, 0)):
            row = []
            for d, z in ((-.020, .0006), (.72, .0006), (1.0, .0030), (1.0, .46), (.90, .74), (.46, .97), (-.004, 1.0)):
                if abs(d) >= .4:
                    d = d_ * d * (1 if e == 1 else .80 if e else -.25)
                zz = z if z < .0035 else h_ * z - .0010 * (e < 1)
                p = edge(np.array([s0 + u * w_ * (1 - .16 * zz / h_) + rake * (zz / h_ - .4)]), np.array([d]))[0]
                row.append(out(p, zz + float(spring(p[1]))))
            rows.append(row)
        put(rows, Rb, False, tuple(out(edge(np.array([s0]), np.array([-.012]))[0], .012)))
    # --- the upper as first lasted: a section at every t, from the crown down both walls to the welt, laid out evenly by its length
    yi, yf = .0050, .0030
    inset = lambda t: .0074 - .0050 * ss((t - .88) / .10)
    t_in = np.linspace(0, 1, 20001); e_ = np.r_[0, np.cumsum(np.hypot(np.diff(half(t_in)) + np.diff(mid(t_in)), np.diff(t_in) * L))]
    tt = np.interp(np.linspace(0, e_[-1], 560), e_, t_in)     # close together where the outline turns
    f = np.linspace(0, math.pi / 2, 260)
    H_ = pc(tt, (0, .05, .12, .20, .28, .35, .42, .50, .58, .65, .72, .80, .87, .94, 1), (.151, .1530, .1500, .1430, .1470, .1530, .1400, .1205, .1030, .0895, .0800, .0730, .0690, .0655, .0620))
    b_ = pc(tt, (0, .30, .48, .60, .68, .85, 1), (.50, .58, .74, .66, .52, .46, .50))      # how squarely the wall turns over into the top
    lean = pc(tt, (0, .18, .30, .48, .60, .70, .85, 1), (.16, .24, .33, .40, .31, .19, .14, .12))      # how far it leans in on the way up
    def section(sgn):
        C, S_ = np.cos(f)[None] ** b_[:, None], np.sin(f)[None] ** .66
        y = yi + tt * (L - yi - yf); z0 = top_(y) + spring(y) - .0006
        drop = 1 - .50 * np.clip((tt - .865) / .135, 0, 1) ** 2.4      # the toe box: level, then down a short front
        hh = (H_ - z0 + spring(y)) * drop
        x = (half(tt) - inset(tt) * np.minimum(1, ends(tt) * 1.5))[:, None] * S_ * (1 - lean[:, None] * C ** 1.3)
        x = x + (.0020 * ends(tt) + .0026 * hump(tt, .665, .05) * (sgn > 0))[:, None] * np.sin(math.pi * C) * np.sin(f)      # the wall fills out, most over the joint of the big toe
        hh = hh[:, None] + sgn * np.sin(f)[None] * (.0060 * hump(tt, .50, .12) + .0035 * hump(tt, .86, .11))[:, None]      # the instep is a ridge nearer the inside, and the big toe lies higher than the little one
        x = np.clip(x, 0, None) * sgn + mid(tt)[:, None] + .0035 * hump(tt, .48, .14)[:, None] * C
        yy = y[:, None] + (.0070 * ss((.16 - tt) / .16))[:, None] * C ** .8 - (.0035 * hump(tt, 0, .05))[:, None] * np.sin(math.pi * np.clip(C * 1.5, 0, 1))      # the back of the heel swells out and then leans in to the tendon
        return np.stack([np.broadcast_to(x, C.shape), np.broadcast_to(yy, C.shape), z0[:, None] + hh * C], -1)
    NR = 150; Q, girth = [], []
    for sgn in (-1, 1):
        q = section(sgn); l = np.concatenate([np.zeros((len(tt), 1)), np.cumsum(np.linalg.norm(np.diff(q, axis=1), axis=2), 1)], 1)
        girth.append(l[:, -1]); u = np.linspace(0, 1, NR + 1)
        Q.append(np.stack([np.stack([np.interp(u * l[i, -1], l[i], q[i, :, k]) for k in range(3)], 1) for i in range(len(tt))]))
    X = np.concatenate([Q[0][:, ::-1], Q[1][:, 1:]], 1)        # [along, across]: outer welt, crown, inner welt
    nt, nr = X.shape[:2]
    rho = np.linspace(-1, 1, nr); G_ = np.where(rho < 0, np.array(girth[0])[:, None], np.array(girth[1])[:, None])
    r, up = rho[None] * G_, (1 - np.abs(rho))[None] * G_       # metres from the crown (+ inside), metres up from the welt
    t, y = np.broadcast_to(tt[:, None], r.shape), X[..., 1]
    my, mr = (np.maximum(np.linalg.norm(np.gradient(X, axis=a), axis=2), 2e-5) for a in (0, 1))
    N = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    q = np.concatenate([N[6:0:-1, ::-1], N, N[-2:-8:-1, ::-1]]); q[6] = q[-7] = 0      # over both tips the sheet runs on into its other half
    k = ss(np.minimum(np.arange(nt), np.arange(nt)[::-1]) / 14)[:, None, None]
    N = sum(q[6 + o:6 + o + nt] * h for o, h in zip(range(-6, 7), np.hanning(15)[1:-1])) * (1 - k) + np.nan_to_num(N) * 6 * k
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    if (N[nt // 2, nr // 2, 2]) < 0:
        N = -N
    # --- what is sewn on, as distances in the flat: + inside a piece, - outside, in metres
    def even(F):                                              # any drawn shape, by its own slope
        gy, gr = np.gradient(F); return F / np.maximum(np.hypot(gy / my, gr / mr), 1e-3)
    def join(a, b, k=.006):                                   # two bands run into one with a fillet
        h = np.clip(k - np.abs(a - b), 0, None) / k; return np.maximum(a, b) + h * h * k / 4
    def block(y0, r0, hy, hr, rad):
        a, b = np.abs(y - y0) - hy + rad, np.abs(r - r0) - hr + rad
        return rad - np.hypot(np.clip(a, 0, None), np.clip(b, 0, None)) - np.minimum(np.maximum(a, b), 0)
    def band(pts, w0, w1):                                    # along a bent line (y, r), w0 to w1 half as wide
        k = np.linspace(0, 1, 15)[:, None]; a, b, c = np.array(pts); q = (1 - k) ** 2 * a + 2 * k * (1 - k) * b + k * k * c
        best = np.full(r.shape, -9.0)
        for i in range(14):
            d = q[i + 1] - q[i]; v = np.clip(((y - q[i, 0]) * d[0] + (r - q[i, 1]) * d[1]) / (d @ d), 0, 1)
            best = np.maximum(best, w0 + (w1 - w0) * (i + v) / 14 - np.hypot(y - q[i, 0] - v * d[0], r - q[i, 1] - v * d[1]))
        return best
    lip = lambda d, w_=.0016: ss(d / w_ + .5)                 # a cut edge, 1.6 mm from the one level to the other
    FRONT, HW = .652 * L, .0275                               # the throat: where its arch ends, half its width
    hw = HW - .0015 * ss((.56 - t) / .16)
    a, b = y - FRONT + .020, np.abs(r) - hw + .020
    throat = .020 - np.hypot(np.clip(a, 0, None), np.clip(b, 0, None)) - np.minimum(np.maximum(a, b), 0)
    throat = np.minimum(throat, y - .378 * L)
    stay = np.minimum(throat + .0140, y - .372 * L)
    line = pc(y / L, (0, .05, .13, .215, .29, .35, .40), (.1455, .1440, .1270, .1175, .1260, .1400, .1520))      # the top line: high on the tendon, low under the ankle bones, up again to the tongue
    cuff = np.clip(even(X[..., 2] - line), -.04, .04); pit = np.minimum(cuff, .392 * L - y)
    rand = pc(t, (0, .25, .45, .55, .63, .70, .77, .82, 1), (.016, .015, .0150, .0165, .0200, .0260, .0340, .0340, .0340)) - up
    exo = join(stay, rand, .010)
    for sg in (-1, 1):                                        # the cage of the quarter: from every lace loop a broad band sweeps down to the welt
        for y0, y1, bow, w0, w1 in ((.628, .720, .035, .0060, .0070), (.548, .588, .030, .0052, .0078), (.468, .470, .018, .0052, .0080), (.388, .345, -.010, .0052, .0085)):
            g1 = float(np.interp(y1, tt, girth[int(sg > 0)])); r0, r1 = .032, g1 - .006
            exo = join(exo, band(((y0 * L, sg * r0), ((y0 * .35 + y1 * .65 + bow) * L, sg * (r0 * .5 + r1 * .5)), (y1 * L, sg * r1)), w0, w1), .009)
    counter = even(np.minimum((.245 - t) * L - .32 * up, .062 + .10 * (y - .02) - up))      # the heel counter
    exo = join(exo, counter, .012)
    CAP = np.array([(-1.0, .560), (-.93, .610), (-.86, .668), (-.79, .722), (-.71, .778), (-.63, .818), (-.55, .842), (-.47, .851), (-.38, .849), (-.31, .838), (-.24, .832), (.02, .832), (.10, .838), (.17, .856), (.25, .870), (.34, .873), (.43, .863), (.52, .836), (.61, .795), (.70, .742), (.79, .680), (.87, .620), (.94, .570), (1.0, .540)])
    k = np.linspace(-1, 1, 401); c_ = np.interp(k, CAP[:, 0], CAP[:, 1]); c_ = np.convolve(np.pad(c_, 9, "edge"), np.hanning(19) / np.hanning(19).sum(), "valid")
    s_ = (X[..., 0] - mid(tt)[:, None]) / (BW * pc(np.minimum(tt, .86), TK, HK) - .0074)[:, None]
    cap = np.where(t > .5, even((t - np.interp(np.clip(s_, -1, 1), k, c_)) * L), -.02); cap = np.clip(cap, -.02, .02)      # the toe cap, scalloped over the toes as in Gold Shot 02: its second hump stands over the big toe
    exo = join(exo, cap, .008)                                # the rand runs on under it
    bump = np.minimum((y - .952 * L + 1.0 * (X[..., 0] - mid(tt)[:, None]) ** 2), .0350 - np.abs(X[..., 0] - mid(tt)[:, None]))      # the sole folded up over the tip: a flat-topped bumper
    wing = np.interp(np.abs(r), np.linspace(.032, .088, 9), L * (.628 + .092 * np.linspace(0, 1, 9) ** .8 + .012 * np.sin(np.linspace(0, math.pi, 9))))      # where the foremost band runs: the mesh begins under it
    knit = (y < wing) * (np.abs(r) > .026) * ss((-cuff - .013 + .05 * ss((y / L - .34) / .06)) / .005) * (t > .04)
    ROWS = [.628, .570, .512, .454, .404]
    loops = np.max([block(q * L, sg * (HW + .0060), .0042, .0085, .0020) for q in ROWS for sg in (-1, 1)], 0)
    tab = block(FRONT + .0010, .0015, .0110, .0068, .0020)
    groove = lambda d, at_: np.exp(-((d - at_) / .0007) ** 2)
    # --- and the height of it all over the last
    H = .0034 * lip(exo) + .0011 * hump(exo, .0014, .0010) * (t > .10) * (up > .004) - .0014 * ss(-exo / .004) * knit      # the cage stands 4 mm over the mesh in its windows
    H += .0022 * lip(cap) * (1 - lip(bump)) + .0010 * hump(cap, .0012, .0010) * (bump < 0)      # the cap rides on the rand, with a rolled edge
    H -= .0006 * (groove(cap, .0042) + groove(cap, .0068)) * (bump < -.002) + .0005 * groove(throat, -.0108) * (t < .66) * (y > .38 * L) + .0006 * (groove(counter, .0036) + groove(counter, .0060)) * (up > .016)
    H += .0060 * lip(bump, .0012)
    H += .0040 * ss((-cuff - .001) / .006) * ss((.021 + cuff) / .007) * ss((.40 - t) / .03) * (1 - lip(exo))       # the padding round the ankle
    H -= .0011 * (hump(t, .705, .0085) + .8 * hump(t, .742, .0075)) * ss((.040 - np.abs(r)) / .016) * (1 - lip(cap)) * (.6 + .4 * np.sin(r * 130 + 1))      # where the toes bend it has creased, and softly
    k = ss((throat + .0008) / .0026); pad = -.0078 + .0052 * np.clip(1 - (r / hw) ** 2, 0, 1) ** .8
    H = H * (1 - k) + pad * k                                 # the tongue: padded, and sunk between the stays
    H += .0026 * lip(loops, .0014)
    k = lip(tab, .0014); H = H * (1 - k) + np.maximum(H, .0052) * k
    rnd = np.array([noise.noise(Vector((float(a), float(b), side * 3.1))) for a, b in zip((y * 42).ravel(), (r * 42).ravel())]).reshape(r.shape)
    H += .00045 * rnd * (k < .5) * (bump < 0)                 # leather that has been wet and dried on a foot
    fade = ss(up / .0016); H = H * fade - .0004 * (1 - fade)  # everything is cemented down at the welt
    Z = X + N * H[..., None]
    cell = lambda A: (A[:-1, :-1] + A[1:, :-1] + A[:-1, 1:] + A[1:, 1:]) / 4
    c = [cell(A) for A in (exo, cap, bump, throat, loops, tab, np.where(t < .41, pit, -1), t)]
    mat = np.where(cell(knit * 1.0) > .5, 4, 0); mat[(c[0] > 0) | (c[1] > 0)] = 0; mat[c[3] > .0010] = 1; mat[c[2] > -.0002] = 2; mat[(c[4] > 0) | (c[5] > 0)] = 3
    mat[(c[6] > -.0220) & (c[7] < .41) & (c[3] < 0)] = 0      # the padding under the collar is leather too
    keep = c[6] < .0004
    i, j = np.meshgrid(np.arange(nt - 1), np.arange(nr - 1), indexing="ij"); F_ = np.stack([i * nr + j, (i + 1) * nr + j, (i + 1) * nr + j + 1, i * nr + j + 1], -1)
    if (np.cross(X[nt // 2 + 1, nr // 2] - X[nt // 2, nr // 2], X[nt // 2, nr // 2 + 1] - X[nt // 2, nr // 2])[2] * IN) < 0:
        F_ = F_[..., ::-1]
    used = np.unique(F_[keep]); new = np.full(nt * nr, -1); new[used] = np.arange(len(used)); base = g.nv
    g.add((Z * (IN, 1, 1)).reshape(-1, 3)[used], [], B)
    for m_, q in zip((B, Ms, Rb, B, Sk), range(5)):              # one sheet, four stuffs
        fs = new[F_[keep & (mat == q)]] + base; n_ = len(fs)
        g.f += fs.tolist(); g.uv += [(0.0, 0.0)] * (4 * n_); g.m += [g.slot(m_)] * n_; g.s += [True] * n_
    # --- by hand on top of it
    def on(i, j, off=0.0):                                    # a point of the finished sheet by its place in the grid
        i, j = np.clip(i, 0, nt - 1.001), np.clip(j, 0, nr - 1.001); a, b = int(i), int(j); u, v = i - a, j - b
        q = lambda A: (A[a, b] * (1 - u) + A[a + 1, b] * u) * (1 - v) + (A[a, b + 1] * (1 - u) + A[a + 1, b + 1] * u) * v
        return (q(Z) + q(N) * off) * (IN, 1, 1)
    def place(ty, rr):                                        # and that place from t and metres off the crown
        i = float(np.interp(ty, tt, np.arange(nt))); G = float(np.interp(ty, tt, girth[int(rr > 0)])); return i, (rr / G + 1) / 2 * (nr - 1)
    at = lambda ty, rr, off=0.0: on(*place(ty, rr), off)
    def trace(D, lv, start, ok, step=.0006):                  # walk along D = lv from the grid point nearest to `start`, both ways
        gy, gr = np.gradient(D); gy, gr = gy / my, gr / mr
        i0, j0 = place(*start); I, J = np.meshgrid(np.arange(nt), np.arange(nr), indexing="ij")
        q = np.abs(D - lv) * 40 + np.hypot((I - i0) * .0007, (J - j0) * .0007) + 9 * ~ok
        s0 = np.array(np.unravel_index(int(q.argmin()), q.shape), float); both = []
        for way in (1, -1):
            p, path = s0.copy(), []
            for _ in range(2400):
                a, b = int(min(max(p[0], 0), nt - 2)), int(min(max(p[1], 0), nr - 2)); u, v = p[0] - a, p[1] - b
                bl = lambda A: (A[a, b] * (1 - u) + A[a + 1, b] * u) * (1 - v) + (A[a, b + 1] * (1 - u) + A[a + 1, b + 1] * u) * v
                if not ok[a, b]:
                    break
                n_ = np.array((bl(gy), bl(gr))); n_ /= max(np.linalg.norm(n_), 1e-9); e = np.clip(lv - bl(D), -.0004, .0004)
                d = np.array((-n_[1], n_[0])) * step * way + n_ * e
                p = p + d / (my[a, b], mr[a, b]); path.append(p.copy())
                if len(path) > 40 and np.hypot(*((p - s0) * (my[a, b], mr[a, b]))) < step:
                    return path, True
            both.append(path)
        return both[1][::-1] + both[0], False
    def sew(D, lv, start, ok):                                # saddle stitch, thread by thread in its groove
        path, _ = trace(D, lv, start, ok)
        q = np.array([on(*p, .0003) for p in path]) if len(path) > 8 else np.zeros((2, 3)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        for s in np.arange(.001, l[-1] - .003, .0038):
            g.tube([[np.interp(s + d, l, q[:, k]) for k in range(3)] for d in (0, .0013, .0026)], .00058, st, 4)
    for lv in (.0042, .0068):
        sew(cap, lv, (.84, 0), (bump < -.003) & (up > .003))
    sew(throat, -.0108, (.55, .034), (t < .665) & (t > .34) & (loops < -.001) & (tab < -.001)); sew(throat, -.0108, (.55, -.034), (t < .665) & (t > .34) & (loops < -.001) & (tab < -.001))
    for lv in (.0036, .0060):
        for sg in (-1, 1):
            sew(counter, lv, (.15, sg * .05), (up > .0165) & (pit < -.004) & (r * sg > 0))
    path, _ = trace(pit, .0, (.20, .050), (t < .60))           # the collar: a fat roll of soft leather round the ankle, lowest under the ankle bones
    q = np.array([on(*p) for p in path]); q = np.r_[q, q[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; k = np.linspace(0, l[-1], 110, endpoint=False)      # even steps, and the last no nearer to the first than any other
    q = np.stack([np.convolve(np.pad(np.interp(k, l, q[:, h]), 3, "wrap"), np.ones(7) / 7, "valid") for h in range(3)], 1); c_ = q.mean(0)
    q = np.roll(q, -int(q[:, 1].argmin()), 0); g.tube([tuple(p) for p in q], .0068, B, 10, closed=True)
    put(np.stack([q + (c_ - q) * k * (1, 1, 0) + (0, 0, dz) for k, dz in ((.02, .002), (.10, -.004), (.16, -.022), (.20, -.045))], 1), Sk, True, q[len(q) // 2] * 2 - c_)
    g.lathe([(.0300, .085), (.0305, .125), (.0300, .158), (.0290, .174), (.0255, .184), (.0001, .188)], Sk, 32, T(0, AFT + .050, 0) @ S(1, 1.42, 1))      # dark ribbed sock filling it
    w_, k_ = np.linspace(-1, 1, 17), np.linspace(0, 1, 15)    # the tongue comes up out of the lacing, a padded tab that lies against the shin
    a = at(.42, 0, -.001); mid_ = lambda k: a + np.array((0, -.052 * k + .016 * k * k, .030 * k + .010 * k * k)); q_ = lambda k: .0205 * (1 - max(0, (k - .80) / .20) ** 3 * .45)
    for o in (1, 0):
        put([[mid_(k) + np.array((q_(k) * q, -.0070 * q * q, -.0060 * q * q)) + np.array((0, .5, .86)) * o * .0066 * (1 - abs(q) ** 5) ** .5 * (1 - max(0, (k - .88) / .12) ** 2) ** .5 for q in w_] for k in k_], Ms, False, a + ((0, -.03, -.05) if o else (0, .03, .10)))
    g.tube([at(.004, x, .0012 + .0055 * math.sin(math.pi * k)) for k, x in zip(np.linspace(0, 1, 9), np.linspace(.0005, .0300, 9))], .0021, Wb, 6)      # pull loop at the back
    for x in (-.0022, .0022):                                 # two bright threads in the keeper
        g.tube([at(q, x + .0015, .0004) for q in (.653, .668)], .0007, ey, 5)
    def cord(P, rad=.0030):                                  # round braided lace, near enough 6 mm of it
        P = np.array(P); k = np.linspace(0, 1, 23)[:, None]
        g.tube((1 - k) ** 3 * P[0] + 3 * (1 - k) ** 2 * k * P[1] + 3 * (1 - k) * k * k * P[2] + k ** 3 * P[3], rad, Lc, 12)
    eye = lambda i, sg, off=.0012, x=HW - .0010: at(ROWS[i], sg * x, 0) * (1, 1, 0) + (0, 0, at(ROWS[i], sg * (HW + .006), 0)[2] + off)
    for i in range(len(ROWS)):
        for sg in (-1, 1):                                    # a wire in the mouth of every loop
            p = at(ROWS[i], sg * (HW + .0023), .0006); e = at(ROWS[i], sg * (HW + .006), .0006) - p; e /= np.linalg.norm(e)
            g.tube([tuple(p + e * (.0022 * math.cos(x)) + np.array((0, .0036 * math.sin(x), 0))) for x in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .0007, ey, 6, closed=True)
            cord((eye(i, sg), eye(i, sg, .0004, HW + .001), eye(i, sg, -.0010, HW + .0035), eye(i, sg, -.0026, HW + .006)))      # and the lace going into it
    for i, d in ((0, .010), (len(ROWS) - 1, -.008)):
        cord((eye(i, -1), eye(i, -1, .0030, .010) + (0, d, 0), eye(i, 1, .0030, .010) + (0, d, 0), eye(i, 1)))
    for i in range(len(ROWS) - 1):
        for sg in (-1, 1):                                    # criss-cross, one side always riding over the other
            o = .0016 + .0056 * ((sg > 0) == (i % 2 == 0)); a, b = eye(i, sg), eye(i + 1, -sg)
            cord((a, a * .68 + b * .32 + (0, 0, o), a * .32 + b * .68 + (0, 0, o), b))
    r_ = random.Random(77 + side)                             # rain standing on the leather: real drops, 1 to 3 mm, a few run together
    for _ in range(300):
        ty, s1 = r_.uniform(.36, .965), r_.uniform(-.93, .93)
        i, j = place(ty, s1 * .9 * float(np.interp(ty, tt, girth[int(s1 > 0)]))); a, b = int(i), int(j)
        if throat[a, b] > -.002 or loops[a, b] > -.002 or tab[a, b] > -.002 or up[a, b] < .006:
            continue
        k = r_.choice((.00065, .00075, .0009, .0011, .00135, .00165)); nn = Vector(N[a, b] * (IN, 1, 1))
        g.lathe([(k * 1.02, -.0010), (k, .0002), (k * .80, k * .42), (k * .42, k * .62), (.0001, k * .68)], M("rain_drop"), 9, Matrix.Translation(on(i, j, .0002)) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return g


NA, NZ = 132, 224                                         # columns round the leg, rows up it
FIT = {-1: .214, 1: .170}                                 # hem height each leg is cut, fitted and gridded at
CUFF = {-1: .198, 1: .190}                                # where the hem hangs: both boots show laces, tongue and arch waist; the collar stays inside
HEM = .0125                                                # and how far above its edge it is sewn
RIDE = {-1: (.026, .026), 1: (.020, .020)}                # how far the hem is dragged back on the ankle: as fitted, as worn
PAINTED = .18                                             # `twill` (core/mats.py) draws a pull over the thigh in bump and dye, as strong as its attribute `w`. The cloth has that pull in the round now: a trace of the drawn one is enough
STRAIGHT = (.50, .86)                                     # cosine of the bend of the knee: tight up to 60 degrees, slack from 31 on. Looking down at the kerb both knees are above .87 on every frame
KNEE = .52                                                # rest-pose knee height above the sole


GIRTH = .088                                              # radius the folds are drawn at: one degree round the leg is 1.5 mm
# The creases themselves, each one drawn: (points along the crest as (degrees from the front of the leg, + towards the outseam; height), how high it stands, how wide it is, both in mm).
# It is steep on the right-hand side of the way it is drawn and runs out gently on the left.
CUFFS = {                                                 # below the knee, always there: rings of 30 to 60 mm that the cloth is pressed into on top of the boot. They die against the tongue and at the outseam
    -1: (((( 14, .268), ( 46, .256), ( 88, .272)), 7.0, 14), (((-34, .246), (-58, .241), (-88, .258)), 5.0, 12), ((( 26, .330), ( 56, .306), ( 98, .322)), 6.5, 16), (((-56, .306), (-76, .298), (-102, .316)), 4.5, 13)),
    1: (((( 14, .228), ( 50, .215), ( 90, .232)), 7.0, 14), (((-42, .220), (-66, .217), (-94, .234)), 5.0, 12), ((( 24, .282), ( 56, .264), ( 98, .290)), 6.5, 16), (((-60, .280), (-82, .272), (-104, .292)), 4.5, 13))}
HANG = {                                                  # the standing leg as a net of flat planes: canvas does not roll, it breaks. Each line is an edge where two planes meet: (degrees from the front, + towards the outseam; height; mm off the
    # straight-hung leg) from point to point, and how crisp it is (1: folded and rubbed, 0: only leaning over). Whatever lies between the lines is flat. No two run side by side: what pulls at the corner of the pocket fans out from it, and
    # every line dies somewhere else
    -1: ((((64, .440, 0), (34, .488, 5), (8, .512, 8), (-20, .545, 12), (-42, .610, 10), (-57, .710, 0)), 1), (((30, .430, -1), (2, .450, -4), (-24, .484, -9), (-46, .545, -8), (-62, .640, 0)), .6),
         (((58, .290, 0), (26, .325, 6), (0, .375, 6), (-15, .430, 0)), 1), (((-62, .345, 0), (-46, .300, 6), (-22, .272, 4), (0, .264, 0)), 1),
         (((3, .660, 0), (-14, .668, 7), (-31, .696, 7), (-41, .750, 0)), 1), (((-1, .698, -3), (-16, .708, -4), (-29, .742, -2)), .5),
         # and the short ones, a finger long, that only stiff cloth has: the full pocket hangs from its lower corner, and out of that corner two breaks snap across the thigh, one down to the knee and a longer one up towards the crotch, with a hollow between
         # them; over the tongue of the boot the hem has broken once
         (((21, .590, 1), (10, .571, 11), (-1, .561, 13), (-13, .553, 9.7)), 1), (((21, .595, 1), (8, .607, 9), (-5, .621, 11), (-17, .641, 8.5), (-27, .658, 7.5)), 1), (((13, .589, 0), (-3, .591, -.5), (-15, .597, 3.5)), .8), (((25, .238, 0), (9, .249, 4), (-9, .242, 4), (-23, .230, 1.5)), 1),
         # shorter still, and dead sharp: what radiates from the corner of the pocket straight down over the knee, and what the back of the knee has pinched into the inside of the leg every time he sat down. They stop where the long ones pass
         (((24, .584, .5), (19, .562, 6), (13, .541, 5.5), (9, .521, 0)), 1), (((38, .586, 0), (41, .561, 5), (36, .536, 5), (27, .515, 0)), 1), (((-94, .536, 0), (-77, .523, 6.5), (-59, .521, 6), (-41, .531, 0)), 1), (((-90, .492, 0), (-71, .481, 6), (-53, .487, 4.5), (-39, .499, 0)), 1),
         (((-88, .585, 0), (-74, .571, 5), (-62, .571, 4.5), (-53, .581, 0)), 1), (((12, .318, 1), (24, .340, 6), (37, .350, 5), (51, .346, 0)), 1), (((-34, .408, 0), (-22, .391, 4.5), (-9, .386, 4), (3, .392, 1)), 1)),
    1: ((((8, .212, 0), (-12, .240, 10), (-40, .268, 17), (-60, .300, 14), (-76, .380, 0)), 1), (((4, .290, -5), (-26, .325, -9), (-50, .370, -7), (-62, .470, 0)), .5), (((-24, .330, -2), (0, .405, 9), (22, .430, 11), (46, .410, 9), (74, .360, 0)), 1), (((14, .320, -6), (44, .310, -6)), .4),
        (((-10, .410, 6), (-20, .480, 7), (-32, .560, 5), (-50, .640, 0)), .9), (((-34, .470, -3), (-46, .560, -2)), .3), (((50, .490, 0), (24, .552, 5), (3, .586, 10.5), (-16, .606, 10), (-36, .640, 7.5), (-56, .700, 0)), 1), (((-1, .620, -4), (-14, .648, -6.5), (-31, .686, -6), (-44, .750, 0)), .5),
        (((-4, .690, 0), (-16, .700, 6), (-28, .735, 4), (-34, .775, 0)), 1), (((64, .256, -3), (46, .240, 1.8), (27, .246, 1.6), (12, .266, -3)), 1),
        (((23, .583, .5), (17, .560, 6.5), (16, .537, 6), (21, .512, 0)), 1), (((36, .585, 0), (40, .557, 5.5), (37, .530, 5), (30, .508, 0)), 1), (((-95, .528, 0), (-78, .514, 6.5), (-60, .511, 6), (-43, .520, 0)), 1), (((-91, .481, 0), (-73, .470, 6), (-56, .474, 5), (-41, .488, 0)), 1),
        (((-86, .574, 0), (-73, .561, 5), (-62, .560, 4.5), (-54, .568, 0)), 1), (((-8, .350, 2), (5, .338, 6), (19, .341, 5.5), (33, .352, 0)), 1), (((26, .472, 0), (16, .456, 5), (4, .449, 4.5), (-7, .453, 0)), 1))}
STILL = [(x, z) for x in (24, 60, 100) for z in (.600, .690, .780)] + [(x, z) for x in (-116, 116) for z in (.18, .30, .42, .54, .66, .78, .90)] + [(x, z) for x in (-90, -60, -30, 0, 30, 60, 90) for z in (.186, .90)]      # and what keeps still: the pocket, four plies thick; the seams behind; the hem on its boot; the thigh out of sight


def pleats(a, z, side, lines):
    """Heavy cotton duck breaks: between one crease and the next it stays nearly flat. Every line is a crest a few millimetres round with one short steep flank, a hollow under that, and one long shallow flank; it rises out of the cloth at one
    end and dies in it at the other. Where two long ones meet the higher one carries on, and the fine ones (under 6.5 mm) ride on their flanks. a: angle round the leg, z: height. Metres off the smooth leg, and where the dye has gone:
    1 along a crest, -1 in a hollow, 0 on the flat."""
    P = np.stack([np.remainder(side * (np.pi / 2 - a) + np.pi, 2 * np.pi) - np.pi, z / GIRTH], 1) * GIRTH
    n = lambda q, f, o: np.array([noise.noise(Vector((x * f + o, y * f - o, side * 2.3 + o))) for x, y in q])
    up, fine, down, crest, hollow = (np.zeros(len(P)) for _ in range(5))
    L = [(np.array([(math.radians(t) * GIRTH, y) for t, y in pts]), h * 1e-3, w * 1e-3) for pts, h, w in lines]
    box = lambda P, q, m: np.where(((P > q.min(0) - m) & (P < q.max(0) + m)).all(1))[0]
    near = box(P, np.concatenate([q for q, _, _ in L]), .075)
    p = P[near]
    P[near] = p + np.stack([n(p, 9, 1.7), n(p, 9, 8.2)], 1) * .009 + np.stack([n(p, 26, 3.1), n(p, 26, 5.9)], 1) * .0022      # nobody's trousers were ever creased with a ruler
    for i, (q, h, w) in enumerate(L):
        k = np.linspace(0, len(q) - 1, 25)
        c = np.stack([np.interp(k, range(len(q)), q[:, j]) for j in (0, 1)], 1)
        for _ in range(12):
            c[1:-1] = c[1:-1] / 2 + (c[:-2] + c[2:]) / 4
        m = box(P, c, 2.2 * w); p, j = P[m], np.arange(len(m))
        d = np.diff(c, axis=0); l = np.linalg.norm(d, axis=1); d /= l[:, None]
        r = p[:, None] - c[None, :-1]
        t = np.clip((r * d).sum(2), 0, l)
        r = r - t[..., None] * d
        g = np.linalg.norm(r, axis=2).argmin(1); r = r[j, g]
        off, left = np.linalg.norm(r, axis=1), d[g, 0] * r[:, 1] - d[g, 1] * r[:, 0] > 0
        u = (np.r_[0, np.cumsum(l)][g] + t[j, g]) / l.sum()   # 0 to 1 along the line
        e = np.clip(u / .30, 0, 1) * np.clip((1 - u) / .34, 0, 1); e = e * (2 - e) * (1 + .5 * n(p, 14, 11 + 3 * i))
        w = np.where(left, 1.70, .66) * w * (.70 + .30 * e)
        s = 1 - (np.sqrt((off / w) ** 2 + .010) - .1) / .905  # a tent with a round ridge, and at its foot it runs out into the cloth
        s = h * e * np.where(s > .12, s, np.clip(s + .12, 0, None) ** 2 / .48)
        if h > .00645:
            o = up[m]; up[m] = np.maximum(o, s) + .0006 * np.clip(1 - np.abs(o - s) / .0024, 0, 1) ** 2 * np.minimum(1, np.minimum(o, s) / .0012)      # the valley where they join is a round one
        else:
            fine[m] += s
        q = e * np.exp(-((off - 1.30 * w) / (.60 * w)) ** 2) * ~left
        down[m] += .50 * h * q
        crest[m], hollow[m] = np.maximum(crest[m], min(1, h / .009) * e * np.exp(-(off / .0042) ** 2)), np.maximum(hollow[m], 130 * h * q)
    return up + fine - np.minimum(down, .006), np.clip(crest - hollow * (1 - crest), -1, 1)


def crumple(a, z, z0, side):
    """What two hand-breadths of cloth too many do on top of a boot, before the creases of CUFFS break it: two families of long swells lie aslant and run into each other, narrow on the crest and flat in the hollow.
    a: angle round the leg, z: height, z0: the hem. Metres off the smooth leg, about 0 on average, and nothing at all from a hand under the knee up; and the rub of the creases (pleats)."""
    p = np.stack([.088 * np.cos(a), .088 * np.sin(a), z - z0], -1)
    n = lambda f, o: np.array([noise.noise(Vector(q)) for q in p * f + (o + (3.7 if side > 0 else -6.1), 1.9 * o, .6 * o * side)])
    out = np.zeros(len(a))
    for nx, ny, wave, amp, o in ((.85 * side, -.45, .135, .0034, 1.0), (-.80 * side, -.25, .112, .0024, 5.0)):
        t = (p[:, 0] * nx + p[:, 1] * ny + p[:, 2]) / wave + .60 * n(5.5, o)      # the planes the swells lie in, never quite flat
        q = np.abs(np.remainder(t, 1) - .5) * 2               # 0 on the crest, 1 in the hollow
        out += amp * (.85 + .8 * np.tanh(1.2 * n(5.0, o + 20))) * (2 * np.exp(-(np.sqrt(q * q + .02) - .14) * 2.6) - .75)
    k = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    d, rub = pleats(a, z, side, CUFFS[side])
    m = (.25 + .75 * k((z - z0) / .035)) * (1 - k((z - .385) / .055))
    return out * (.35 + .65 * k((z - z0) / .025)) * (1 - k((z - .31) / .12)) + d * m, rub * m


def planes(side, step=.002):
    """The net of HANG[side], spanned with triangles and laid out flat: (x: metres round the leg from its front, z: heights, metres off the leg by x and z, and the rub of it as in pleats)."""
    pts, edges, crisp = [Vector((math.radians(x) * GIRTH, z)) for x, z in STILL], [], []
    for line, k in HANG[side]:
        q = np.array([(math.radians(x) * GIRTH, z, h * 1e-3) for x, z, h in line])
        edges += [(len(pts) + i, len(pts) + i + 1) for i in range(len(q) - 1)]; pts += [Vector(p[:2]) for p in q]
        crisp.append((q[:, :2], q[:, 2], k))
    V, _, F, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
    V, H = np.array([tuple(v) for v in V]), np.zeros(len(V))
    for q, h, _ in crisp:                                     # where two lines cross, the one that stands out further has it
        for a, b, ha, hb in zip(q[:-1], q[1:], h[:-1], h[1:]):
            t = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); v = ha + (hb - ha) * t
            on = np.linalg.norm(V - a - t[:, None] * (b - a), axis=1) < 2e-5; H = np.where(on & (np.abs(v) > np.abs(H)), v, H)
    x, z = np.arange(-.23, .23 + step / 2, step), np.arange(.17, .96, step)
    X = np.stack(np.meshgrid(x, z, indexing="ij"), -1); d, soft = np.zeros(X.shape[:2]), np.zeros(X.shape[:2])
    for f in F:
        (a, b, c), h = V[list(f)], H[list(f)]
        u, v = np.moveaxis((X - a) @ np.linalg.inv(np.array((b - a, c - a))), -1, 0)
        i = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9); d[i] = (h[0] + u * (h[1] - h[0]) + v * (h[2] - h[0]))[i]
    for q, _, k in crisp:
        for a, b in zip(q[:-1], q[1:]):
            t = np.clip(((X - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            soft = np.maximum(soft, k * np.exp(-(np.linalg.norm(X - a - t[..., None] * (b - a), axis=2) / .019) ** 2))
    def blur(g, s):
        r = int(4 * s / step) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) * step / s) ** 2); k /= k.sum()
        for ax in (0, 1):
            g = np.apply_along_axis(lambda l: np.convolve(np.pad(l, r, "edge"), k, "valid"), ax, g)
        return g
    d = blur(d, .0060) * (1 - soft) + blur(d, .0019) * soft      # a pressed crease is 2 mm round, one that only leans over is half a finger: wider than that and heavy canvas looks poured
    g = blur(d, .0019); lap = (np.gradient(np.gradient(g, step, axis=0), step, axis=0) + np.gradient(np.gradient(g, step, axis=1), step, axis=1))
    return x, z, d, np.clip(-lap / 40, -.60, 1), [(q, k) for q, _, k in crisp if k >= .8]


def hang(q, n, P, rim, side):
    """How far every point moves outwards when the leg is straight, and the rub of the folds it hangs in then. Standing, the cloth forgets the shape the knee has pressed into it: it falls in straight lines from the knee to the hem where it lies on
    the boot, broken into the planes of HANG. q: all points, the first n of them the cloth itself; P: the cloth as a grid; rim: the points of the hem."""
    k = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    c = P.mean(0); h = c[:, 2]
    at = lambda z: np.stack([np.interp(z, h, c[:, i]) for i in (0, 1)], -1)
    turn = lambda d: np.remainder(side * (np.pi / 2 - np.arctan2(d[..., 1], d[..., 0])) + np.pi, 2 * np.pi) - np.pi      # radians from the front, + towards the outseam
    A = np.radians(np.arange(-180, 180, 2.0)); ring = lambda a, r: np.interp(A, a[(o := np.argsort(a))], r[o], period=2 * np.pi)
    w_ = lambda s, m: (lambda g: g / g.sum())(np.exp(-.5 * (np.arange(-m, m + 1) / s) ** 2))
    round_ = lambda R, s: np.stack([np.convolve(np.pad(r, 60, "wrap"), w_(s, 60), "valid") for r in np.atleast_2d(R)])      # s: steps of two degrees
    up_ = lambda R, s: np.stack([np.convolve(np.pad(r, 60, "edge"), w_(s, 60), "valid") for r in R.T], 1)
    d = P[..., :2] - c[None, :, :2]; own = np.stack([ring(turn(d[:, j]), np.hypot(*d[:, j].T)) for j in range(len(h))])      # rows: height, columns: A
    Z = np.arange(CUFF[side] - .012, .985, .004)
    own = np.stack([np.interp(Z, h, own[:, i]) for i in range(len(A))], 1)
    full = up_(round_(own, 11), 8)
    U = np.stack([np.cos(np.pi / 2 - side * A), np.sin(np.pi / 2 - side * A)], -1)
    e = rim[:, :2] - at(rim[:, 2]); foot, zh, zk = round_(ring(turn(e), np.hypot(*e.T)), 2.5)[0], rim[:, 2].mean(), .60
    knee = at(zk) + U * np.array([np.interp(zk, Z, full[:, i]) for i in range(len(A))])[:, None]
    hem = at(zh) + U * foot[:, None]
    B = full.copy()
    for j, z in enumerate(Z):
        if z < zk:
            t = min(1, (zk - z) / (zk - zh)); d = knee + (hem - knee) * t - at(z)
            B[j] = ring(turn(d), np.hypot(*d.T))
    B = up_(B, 4) + .011 * (k((Z - zh) / .10) * (1 - k((Z - .56) / .15)))[:, None] * k((np.abs(np.degrees(A)) - 18) / 40)      # cut full: at the sides it stands off the shin
    def look(R, a, z):
        i, j = (a + np.pi) / np.radians(2), np.clip((z - Z[0]) / .004, 0, len(Z) - 1.001)
        i0, j0 = np.floor(i).astype(int), j.astype(int); u, v = i - i0, j - j0; m = len(A)
        return (R[j0, i0 % m] * (1 - u) + R[j0, (i0 + 1) % m] * u) * (1 - v) + (R[j0 + 1, i0 % m] * (1 - u) + R[j0 + 1, (i0 + 1) % m] * u) * v
    d = q[:, :2] - at(q[:, 2]); a, r, z, own_ = turn(d), np.hypot(*d.T), q[:, 2], np.arange(len(q)) < n
    x, zs, net, rub, crisp = planes(side)
    f = lambda s, w, o: np.array([noise.noise(Vector((x * w + o, y * w - o, side * 2.3 + o))) for x, y in s])
    warp = np.stack([a * GIRTH, z], 1); warp = np.stack([f(warp, 9, 1.7), f(warp, 9, 8.2)], 1) * .007 + np.stack([f(warp, 30, 3.1), f(warp, 30, 5.9)], 1) * .0016      # nobody's trousers were ever creased with a ruler
    s, near, to = np.stack([a * GIRTH, z], 1) + warp, np.full(len(q), 1.0), np.zeros((len(q), 2))
    for line, _ in crisp:                                     # the weave closes up along a pressed edge: the points of the cloth crowd to it, so that it is drawn as sharp as it is
        for u, v in zip(line[:-1], line[1:]):
            e = u + np.clip((s - u) @ (v - u) / ((v - u) @ (v - u)), 0, 1)[:, None] * (v - u) - s; l = np.linalg.norm(e, axis=1); i = l < near
            near[i], to[i] = l[i], e[i]
    to *= (.55 * np.clip(1 - near / .009, 0, 1) * own_)[:, None]
    s, a, z, near = s + to, a + to[:, 0] / GIRTH, z + to[:, 1], near - np.linalg.norm(to, axis=1)
    def grid(g):
        i, j = np.clip((s[:, 0] - x[0]) / .002, 0, len(x) - 1.001), np.clip((s[:, 1] - zs[0]) / .002, 0, len(zs) - 1.001)
        i0, j0 = i.astype(int), j.astype(int); u, v = i - i0, j - j0
        return (g[i0, j0] * (1 - u) + g[i0 + 1, j0] * u) * (1 - v) + (g[i0, j0 + 1] * (1 - u) + g[i0 + 1, j0 + 1] * u) * v
    seen = (1 - k((np.abs(np.degrees(a)) - 112) / 34)) * (1 - k((z - .84) / .10))      # behind and high up it stays as it was fitted
    e = rim[:, :2] - at(rim[:, 2]); y = z - np.interp(a, A, ring(turn(e), rim[:, 2]), period=2 * np.pi)      # how far above the hem
    goal = look(B, a, z) + grid(net) * k((y - HEM) / .025) - .0036 * k(y / HEM) * (1 - k((y - HEM - .004) / .05)) - .0008 * np.exp(-((y - HEM) / .0016) ** 2)      # the hem is two plies turned up and sewn: it keeps its edge, and over the seam the single cloth falls in
    inner = ~own_ & (a < 0) & (z > .60)                       # the gusset stays under it
    r1 = np.where(own_, goal, np.where(inner, goal - .0040, r + goal - look(own, a, z)))      # the cloth itself goes there; what is sewn on goes with the cloth it was laid on
    aim = np.column_stack([at(z) + np.stack([np.cos(np.pi / 2 - side * a), np.sin(np.pi / 2 - side * a)], -1) * r1[:, None], z])
    lie = grid(net); worn = (.8 * grid(rub) + np.where(lie > 0, 7, 27) * lie + (1.9 * np.exp(-(near / .0023) ** 2) * np.clip(.72 + 1.4 * f(s, 60, 4.4), 0, 1) - .50 * np.exp(-((near - .0070) / .0034) ** 2)) * k(lie / .0035)) * k((y - HEM) / .025) + .55 * np.exp(-(y / .0025) ** 2) - .5 * np.exp(-((y - HEM) / .0018) ** 2)
    return (aim - q) * seen[:, None], worn, seen


def hung(q, n, P, faces, rub, side):
    """The two things `build` writes on every point: `slack`, the way it goes when the leg is straight (metres), and `fold`: 1 on the crest of a fold, 0 in the hollow; `twill` (core/mats.py) rubs the one and leaves the dye in the other."""
    rim = next(l for l in garments.rims(faces) if q[l, 2].mean() < CUFF[side] + .05)
    off, fresh, seen = hang(q, n, P, q[rim], side)
    sewn = np.where((np.arange(len(q)) >= n) & (q[:, 2] < CUFF[side] + .05))[0]      # the hem and its thread go where the cloth beside them goes
    tree = KDTree(n)
    for i in range(n):
        tree.insert(q[i], i)
    tree.balance()
    off[sewn] = [off[tree.find(q[i])[1]] for i in sewn]
    fold = np.full(len(q), .5)                                # what is sewn on lies flat
    rub = fresh[:n] * seen[:n] + rub * (1 - seen[:n])
    fold[:n] = .46 + np.where(rub > 0, .54, .46) * rub       # the flat of the cloth keeps its dye: seen from above it takes more of the lamps than a roll did
    return off, np.clip(fold, 0, 1.25)


def refine(F, U, sel, *q):
    """One step of Catmull-Clark on the faces `sel`, for every per-vertex row in `q` (angles come as sine and cosine). The rest of the mesh keeps each of its points; where the two meet its faces take the new points into their
    edges. Returns faces, corner UVs and the longer rows."""
    Q = np.stack(q, 1); n = len(Q); E, side_, C, S = {}, {}, {}, set()
    for i in np.where(sel)[0]:
        C[i] = len(C)
        for a, b in zip(F[i], F[i][1:] + F[i][:1]):
            e = (min(a, b), max(a, b)); E.setdefault(e, len(E)); side_.setdefault(e, []).append(i)
    use = {}
    for i, f in enumerate(F):                                 # an edge that another, unrefined face shares is split but not eased
        if i not in C:
            for a, b in zip(f, f[1:] + f[:1]):
                S.add((min(a, b), max(a, b)))
    c = np.array([Q[list(F[i])].mean(0) for i in C])
    held = {v for e in E if e in S or len(side_[e]) < 2 for v in e}
    m = np.array([(Q[a] + Q[b]) / 2 if (a, b) in S or len(side_[a, b]) < 2 else (Q[a] + Q[b] + c[C[side_[a, b][0]]] + c[C[side_[a, b][1]]]) / 4 for a, b in E])
    for (a, b), k in E.items():
        for v, w in ((a, b), (b, a)):
            use.setdefault(v, []).append((Q[v] + Q[w]) / 2)
    fc = {}
    for i in C:
        for v in F[i]:
            fc.setdefault(v, []).append(c[C[i]])
    O = Q.copy()
    for v, r in use.items():
        if v not in held:
            k = len(r); O[v] = (np.mean(fc[v], 0) + 2 * np.mean(r, 0) + (k - 3) * Q[v]) / k
    ne, nc = n, n + len(E)
    F2, U2 = [], []
    for i, f in enumerate(F):
        u, k = np.asarray(U[i]), len(f)
        ed = [E.get((min(a, b), max(a, b))) for a, b in zip(f, f[1:] + f[:1])]
        if i in C:
            um = u.mean(0)
            for j in range(k):
                F2.append((f[j], ne + ed[j], nc + C[i], ne + ed[j - 1])); U2.append(np.array([u[j], (u[j] + u[(j + 1) % k]) / 2, um, (u[j] + u[j - 1]) / 2]))
        else:
            fi, ui = [], []
            for j in range(k):
                fi.append(f[j]); ui.append(u[j])
                if ed[j] is not None:
                    fi.append(ne + ed[j]); ui.append((u[j] + u[(j + 1) % k]) / 2)
            F2.append(tuple(fi)); U2.append(np.array(ui))
    return F2, U2, *np.concatenate([O, m, c]).T


def denim(g, side):
    """The trousers themselves: one leg of a scanned pair of jeans (MakeHuman CC0, core/garments.py), fitted to his body, hung straight and
    let out to the bagginess and hem he wears them at. Returns the cloth resampled as a grid (columns round, rows up) for whatever is sewn on it,
    and the UVs of the scan, corner by corner."""
    from mathutils.bvhtree import BVHTree
    V, F, U = garments.leg(-side, {"asian-male-young": .9})
    z0, z1 = FIT[side], .99
    h = V[:, 2]
    z = np.interp(h, (0, .5, 1.0), (z0, KNEE, .985))
    x, y = -V[:, 1], V[:, 0].copy()
    b = np.linspace(0, 1, 41)
    near = lambda q: np.abs(h - q) < .030
    cx, cy = (np.array([(v[near(q)].max() + v[near(q)].min()) / 2 for q in b]) for v in (x, y))
    k = np.ones(5) / 5
    cx, cy = (np.convolve(np.pad(c, 2, "edge"), k, "valid") for c in (cx, cy))
    x, y = x - np.interp(h, b, cx), y - np.interp(h, b, cy)
    low = lambda z: (lambda t: t * t * (3 - 2 * t))(np.clip((KNEE - .09 - z) / .15, 0, 1))      # 1 at the shin, 0 from a hand under the knee: the leg is cut loose down there, and stands on the boot in folds. What shows from the armchair is not touched
    calf = lambda z: (lambda t: t * t * (3 - 2 * t))(np.clip((.48 - z) / .14, 0, 1))      # under the knee, and only there, the leg is cut narrower
    bag = lambda z: np.exp(-((z - z0 - .10) / .08) ** 2)
    seat = lambda a, z: 1 - .17 * low(z) * np.maximum(0, -np.sin(a))      # what is let out goes to the front and the sides, not behind the calf
    want = lambda z: .0575 + .0220 * np.exp(-((z - z0) / .07) ** 2) + .017 * np.minimum(1, (z - z0) / .22) + .010 * np.maximum(0, (z - .30) / .7) + .0045 * np.exp(-((z - KNEE) / .12) ** 2) + low(z) * (.0125 + .0092 * bag(z)) - .005 * calf(z)
    have = np.array([np.hypot(x[near(q)], y[near(q)] / 1.08).mean() for q in b])
    s = np.convolve(np.pad(want(np.interp(b, (0, .5, 1.0), (z0, KNEE, .985))) / have, 2, "edge"), k, "valid")
    s = np.interp(h, b, s)
    x, y = x * s, y * s
    a, rr = np.arctan2(y, x), np.hypot(x, y)                  # let-out cloth hangs in deeper folds than it was scanned with: what departs from the smooth leg is taken further
    H_ = lambda a: np.stack([np.ones_like(a), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], -1)
    co = np.array([np.linalg.lstsq(H_(a[near(q)]), rr[near(q)], rcond=None)[0] for q in b])
    base = (H_(a) * np.stack([np.interp(h, b, np.convolve(np.pad(co[:, i], 2, "edge"), k, "valid")) for i in range(5)], -1)).sum(-1)
    dev = rr - base
    loose = np.clip((.47 - z) / .11, 0, 1); loose = loose * loose * (3 - 2 * loose)      # 0 from under the knee up: what shows from the armchair is left alone
    g_ = np.where(h > .72, 1.0, 2.1) - .8 * loose - .85 * loose ** 3 * (1 - np.clip(1.4 * np.sin(a), 0, 1) * np.clip((z0 + .055 - z) / .04, 0, 1))      # but on the shin it is the creases drawn above that count, not the scan's; in front the hem keeps its cut and covers the collar of the boot
    lay = .022 * np.tanh(g_ * dev / .022)
    ij = np.array([(f[i - 1], f[i]) for f in F for i in range(len(f))]); ij = np.r_[ij, ij[:, ::-1]]
    many = np.maximum(np.bincount(ij[:, 0], minlength=len(h)), 1)
    ease = np.clip(2.7 * loose, 0, .6) + .5 * np.clip((z - .64) / .03, 0, 1) * np.clip((.80 - z) / .03, 0, 1)
    for _ in range(7):                                        # a crease the scanner drew too sharp is eased into its neighbours, and no more than that
        lay = lay + ease * (np.bincount(ij[:, 0], lay[ij[:, 1]], len(h)) / many - lay)
    fz = np.array([z[list(f)].mean() for f in F])             # what the armchair shows (.446 to .619) keeps the scan's own mesh to the point: `twill` reads its curvature
    F, U, ca, sa, z, base, lay = refine([tuple(f) for f in F], U, (fz < .43) | (fz > .64) & (fz < .80), np.cos(a), np.sin(a), z, base, lay)
    a = np.arctan2(sa, ca)
    rn = base + lay
    d, rub = crumple(a, z, z0, side)
    rn = rn + d
    q = 1 + 1.3 * np.exp(-((z - z0) / .10) ** 2) * ((np.abs(np.cos(a)) ** 3.4 + np.abs(np.sin(a)) ** 3.4) ** (-1 / 3.4) - 1)      # the hem lies across the boot, broad in front and square at the corners, not round like a pipe
    q = q * seat(a, z)
    x, y = np.cos(a) * rn * q, np.sin(a) * rn * q
    if side < 0:                                              # on the left leg a roll and the corner of the hem met behind the inner ankle and stuck out as a shelf: taken in there, and only there
        ease = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
        x *= 1 - .38 * low(z) * ease((np.cos(a) - .08) / .46) * ease((.68 - np.sin(a)) / .68)
    t = (z - z0) / (z1 - z0)
    yc = lambda z, t: .050 + .018 * t - RIDE[side][0] * np.exp(-((z - z0) / .10) ** 2) - low(z) * (.0200 + .0100 * bag(z))      # the hem rides back on the ankle, clear of the laces; what the leg is let out hangs behind and at the sides
    P = np.column_stack([x, y + yc(z, t), z + .006 * np.sin(np.arctan2(y, x) * 2 + side) * (1 - t) ** 5])
    a = np.arctan2(P[:, 1] - yc(z, t), P[:, 0])
    # where the two legs were one garment the cut edges are laid down on the leg's own smooth shape, and a gusset lies just under them
    n = NZ - 1
    zs = z0 + (z1 - z0) * np.arange(NZ) / n
    ctr = np.stack([0 * zs, yc(zs, np.arange(NZ) / n), zs], 1)
    c_ = np.array([-side * math.cos(2 * math.pi * i / NA) for i in range(NA)])      # 1 = the inside of the leg

    def sample(P):
        tree, G = BVHTree.FromPolygons(P.tolist(), F), np.empty((NA, NZ, 3))
        for i in range(NA):
            u = Vector((math.cos(2 * math.pi * i / NA), math.sin(2 * math.pi * i / NA), 0))
            for j in range(NZ):
                d = tree.ray_cast(Vector(ctr[j]), u, .20)[3]
                w = float(want(zs[j]))
                if d is None or (zs[j] > .60 and c_[i] > -.1):
                    d = min(d or w, w * 1.06)
                G[i, j] = ctr[j] + np.array(u) * d
        return G
    R_ = np.linalg.norm(sample(P) - ctr[None], axis=2)
    for _ in range(60):
        R_ = .5 * R_ + .125 * (np.roll(R_, 1, 0) + np.roll(R_, -1, 0) + np.pad(R_, ((0, 0), (1, 0)), "edge")[:, :-1] + np.pad(R_, ((0, 0), (0, 1)), "edge")[:, 1:])
    q, w = np.remainder(a, 2 * np.pi) / (2 * np.pi) * NA, np.clip((z - z0) / (z1 - z0) * n, 0, n)
    lim = R_[q.astype(int) % NA, np.round(w).astype(int)]
    rr = np.hypot(P[:, 0], P[:, 1] - yc(z, t))
    m_ = np.clip((np.cos(a) * -side + .05) / .25, 0, 1) * np.clip((z - .57) / .08, 0, 1)
    k_ = 1 + m_ * (np.minimum(lim, rr) / np.maximum(rr, 1e-6) - 1)
    P[:, 0] *= k_; P[:, 1] = yc(z, t) + (P[:, 1] - yc(z, t)) * k_
    if CUFF[side] != z0:                                      # the hem rides up and back from where it was fitted; from the knee up not one point moves
        w_ = np.clip((KNEE - P[:, 2]) / (KNEE - z0), 0, 1); w_ = w_ * w_ * (3 - 2 * w_)
        back = (RIDE[side][1] - RIDE[side][0]) * np.exp(-(np.maximum(P[:, 2] - z0, 0) / .10) ** 2)
        P[:, 1] -= back * w_; P[:, 2] += (CUFF[side] - z0) * w_
    metric = []
    for f in F:                                               # twill runs true: metres round the leg and up it, never torn at the back seam
        q = np.array([a[i] for i in f]); q = q[0] + np.remainder(q - q[0] + np.pi, 2 * np.pi) - np.pi
        metric.append([(w * .070, .48 + abs(P[i, 2] - .48)) for w, i in zip(q, f)])      # `twill` (core/mats.py) reads its wear off this height and bleaches whatever lies under .44: now that he sees his own cuffs, the scale is folded back below the knee, true to gauge, and shin and hem wear the charcoal of the thigh
    tw = M("twill")
    g.add(P, F, tw, metric, True)
    for l in garments.rims(F):                                # the hem: two plies turned up, an edge 3 mm thick, and one row of thread; the cut edge at the waist is closed below
        if P[l, 2].mean() < z0 + .08:
            g.tube([tuple(P[i]) for i in l[::2]], .0016, tw, 6, closed=True)
            tree, L_ = BVHTree.FromPolygons(P.tolist(), F), P[l + l[:1]]
            c = P[l].mean(0); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L_, axis=0), axis=1))]
            def on(t):                                        # the thread: HEM above the edge, on the face of the cloth
                p = np.array([np.interp(t, d, L_[:, i]) for i in range(3)]); u = np.array((p[0] - c[0], p[1] - c[1], 0)); u /= np.linalg.norm(u)
                h = tree.ray_cast(Vector((*(p[:2] + u[:2] * .03), p[2] + HEM)), Vector(-u), .06)[0]
                return None if h is None else np.array(h) + u * .0004
            for t in np.arange(0, d[-1] - .003, .0042):
                q = [on(t + o) for o in (0, .0014, .0028)]
                if all(v is not None for v in q) and max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1])) < .003:
                    g.tube(q, .0006, M("stitch"), 4)
    G = sample(P)
    u_ = np.stack([np.cos(2 * np.pi * np.arange(NA) / NA), np.sin(2 * np.pi * np.arange(NA) / NA), 0 * np.arange(NA)], 1)
    I_ = ctr[None] + u_[:, None] * (R_ - .0030)[..., None]
    j0 = int((.64 - z0) / (z1 - z0) * n)
    g.grid(I_[:, j0:], tw, closed_u=True, mask=np.array([[c_[i] > .15] * (NZ - j0 - 1) for i in range(NA)]), uv=[[(i / NA * .44, zs[j]) for j in range(j0, NZ)] for i in range(NA + 1)])
    top = I_[:, -2]; c = top.mean(0)
    g.grid([[tuple(p), tuple(c + (p - c) * .6 + np.array((0, 0, .02))), tuple(c + np.array((0, 0, .03)))] for p in np.concatenate([top, top[:1]])], tw, flip=True)
    return G, U, F, rub


def pocket(g, P, side, z0_, z1_, seed):
    """Bellows cargo pocket on the outseam: pleated bag with a box pleat, bartacks, and a square flap whose
    corners curl. Everything is laid on the cloth, so it takes the leg's own folds."""
    n, m = P.shape[:2]
    J = lambda z: int(round((z - FIT[side]) / (.99 - FIT[side]) * (m - 1)))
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

    def patch(hw, za, zb, prof, nu=34, nv=30, inset=.006):
        """Sheet hw metres either side of the outseam between heights za..zb, standing prof(s, t) off the cloth."""
        cols = hw / .44 * n * 1.02
        Q, uv = [], []
        for i in range(nu + 1):
            s = -1 + 2 * i / nu
            row, ur = [], []
            for j in range(nv + 1):
                t = j / nv
                p, d = surf(c + s * cols, J(za) + (J(zb) - J(za)) * t)
                row.append(p + d * prof(s, t)); ur.append((.17 + s * hw + seed, za + (zb - za) * t))
            Q.append(row); uv.append(ur)
        Q = np.array(Q)
        g.grid(Q, tw, uv=uv)
        rim = [Q[i, 0] for i in range(nu + 1)] + [Q[-1, j] for j in range(1, nv + 1)] + [Q[i, -1] for i in range(nu - 1, -1, -1)] + [Q[0, j] for j in range(nv - 1, 0, -1)]
        g.tube(rim, .0019, tw, 6, closed=True)                # turned edge
        base = [surf(c + (-1 + 2 * i / nu) * cols, J(za))[0] for i in range(nu + 1)]
        top_ = [surf(c + (-1 + 2 * i / nu) * cols, J(zb))[0] for i in range(nu + 1)]
        for a_, b_ in ((Q[:, 0], np.array(base)), (np.array(top_), Q[:, -1])):
            g.grid(np.stack([a_, b_], 1), tw)
        for off in (inset, inset + .005):                     # twin-needle stitching, thread by thread
            ku, kv = off / hw, off / (zb - za)
            up_ = np.arange(off, zb - za - off + 1e-6, (.180 - 2 * off) / 29) / (zb - za)      # stitch length as on the full pattern
            path = [(s, kv) for s in np.linspace(-1 + ku, 1 - ku, 40)] + [(1 - ku, t) for t in up_] + [(-1 + ku, t) for t in up_[::-1]]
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
    cut = (z1_ - z0_) / .180                                  # the bag is cut from one pattern, .18 long: its lower corner is what one sees of it from the armchair
    bag = lambda s, t: (lambda t: .0015 + .0085 * (1 - abs(s) ** 7) ** .5 * min(1, t / .10) ** .5 * (1 - .30 * t) + .0022 * math.sin(s * 9 + t * 5 + seed) + .0035 * math.exp(-((abs(s) - .30) / .05) ** 2) * (abs(s) < .5))(t * cut)
    patch(.067, z0_, z1_, bag, nv=round(30 * cut))
    # The flap: two plies of duck, turned in and topstitched: a round edge 3.6 mm thick. It hangs free of the bag on three sides, and what is under it lies in its shadow
    hw, za, zb, THICK, RC, SR = .072, z1_ - .081, z1_ + .027, .0036, .007, .018
    H, cols = zb - za, hw / .44 * n * 1.02
    def rise(x, y):                                           # height of its face over the cloth; x: metres from the outseam, y: metres up from its lower edge
        s, t = min(1, abs(x) / hw), min(1, max(0, y / H))
        e = SR - math.hypot(max(0, SR - hw + abs(x)), max(0, SR - y)) if max(SR - hw + abs(x), SR - y) > 0 else SR      # how far in from the nearest free edge, SR and more counting as SR
        k = .0122 + .0016 * s ** 6 + (.0040 + .0030 * math.sin(x * 58 + seed * 2)) * (1 - t) ** 1.6 + .0045 * max(0, s - .70) / .30 * max(0, .40 - t) / .40 + .0008 * math.sin(x * 150 + y * 60)
        q = za + y - z0_                                      # and never less than its own thickness and a little air over whatever the bag does under it
        q = bag(x / .067, q / (z1_ - z0_)) + THICK + .0014 if abs(x) < .067 and q < z1_ - z0_ else 0.0
        k = (k + q + math.sqrt((k - q) ** 2 + .0015 ** 2)) / 2
        k -= .0026 * math.exp(-((e - .0058) / .0017) ** 2) + .0014 * math.exp(-((e - .0118) / .0015) ** 2)      # the two rows of stitching draw it in, and leave a bead along the edge
        return .0040 + (k - .0040) * (1 - t ** 5)
    def at(x, y, k):
        p, d = surf(c + x / hw * cols, J(za) + (J(zb) - J(za)) * y / H)
        return p + d * k
    lip = np.r_[0, .0013, np.arange(.0030, .0150, .0012)]      # rows lie close where it is sewn
    ys = np.r_[lip, np.linspace(.0195, H, 15)]
    def edge(y):                                              # half width at height y: the corners are cut round
        return hw - RC + math.sqrt(max(0, RC ** 2 - max(0, RC - y) ** 2))
    def across(y):
        w = edge(y); q = np.r_[w - lip, np.linspace(w - .0195, 0, 11)]
        return np.r_[-q, q[-2::-1]]
    uvf = lambda x, y: (.17 + x + seed, za + y)
    Q = [[at(x, y, rise(x, y)) for x in across(y)] for y in ys]
    g.grid(Q, tw, uv=[[uvf(x, y) for x in across(y)] for y in ys], flip=True)
    ang = np.linspace(0, math.pi / 2, 7)[1:-1]
    rim = [(-edge(y), y) for y in ys[::-1] if y > RC] + [(-hw + RC - RC * math.cos(q), RC - RC * math.sin(q)) for q in np.r_[0, ang, math.pi / 2]]
    rim += [(x, 0.0) for x in np.linspace(-hw + RC, hw - RC, 34)[1:-1]] + [(-x, y) for x, y in rim[::-1]]
    R_ = np.array(rim); tn = np.gradient(R_, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    inn = np.stack([-tn[:, 1], tn[:, 0]], 1)                  # into the flap
    g.tube([at(x, y, rise(x, y) - THICK / 2 + .0008) for x, y in rim], THICK / 2, tw, 6)
    g.grid([[at(x + i_[0] * o, y + i_[1] * o * (y < H - .001), rise(x, y) - THICK + d_) for o, d_ in ((0, .0004), (.0050, 0), (.0160, -.0002))] for (x, y), i_ in zip(rim, inn)], tw, uv=[[uvf(x, y + .005 * j) for j in range(3)] for x, y in rim])      # its under side
    for off in (.0058, .0118):                                # and the thread in its groove
        r = SR - off
        path = [(-hw + off, y) for y in np.linspace(H - .004, SR, 30)] + [(-hw + SR - r * math.cos(q), SR - r * math.sin(q)) for q in np.linspace(0, math.pi / 2, 9)[1:]]
        path += [(x, off) for x in np.linspace(-hw + SR, 0, 16)[1:]]; path += [(-x, y) for x, y in path[-2::-1]]
        L_ = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(path[:-1], path[1:])])]
        for l in np.arange(.001, L_[-1] - .003, .0046):
            pts = [[np.interp(l + o, L_, [q[i] for q in path]) for i in (0, 1)] for o in (0, .0016, .0032)]
            g.tube([at(x, y, rise(x, y) + .0005) for x, y in pts], .00075, st, 4)


TRIM = {-1: (.03, .05), 1: (.04, .12)}                        # how much narrower the last hand-breadth of the leg is worn: all round, and on the inside besides
BREAK = {-1: (.030, .028, .0), 1: (.042, .026, .15)}          # standing, the hem falls forward over the arch of the boot and breaks there: how far forward in front, how far down all round (m), and which way the foot points (+ outwards)


def trim(q, off, side):
    """Below .36 m, and nowhere above, the leg closes on the boot, most on the inside, where one looks down past the hem on to the edge of the sole. And cloth of this weight does not stop in the air over the ankle: on a straight leg it slides
    down and forward until it lies over the arch, covers the collar and the upper laces, and leaves the front of the boot to be seen. That is all in the way it hangs: a bent leg pulls it back up. q: all points, off: their way to the straight-hung leg; where they stand and where they hang are both taken in, so the folds come along."""
    k = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    w, h = q + off, np.linspace(CUFF[side] + .02, .37, 20)
    c = np.array([(w[np.abs(w[:, 2] - z) < .012, :2].max(0) + w[np.abs(w[:, 2] - z) < .012, :2].min(0)) / 2 for z in h])
    def taken(p):
        m = np.stack([np.interp(p[:, 2], h, np.convolve(np.pad(c[:, i], 3, "edge"), np.ones(7) / 7, "valid")) for i in (0, 1)], 1); d = p[:, :2] - m
        inside = k((-side * d[:, 0] / np.maximum(np.linalg.norm(d, axis=1), 1e-6) + .35) / 1.2)
        out = p.copy(); out[:, :2] = m + d * (1 - k((.36 - p[:, 2]) / .15) * (TRIM[side][0] + TRIM[side][1] * inside))[:, None]
        return np.where((p[:, 2:] < .36), out, p)
    a, b, (fwd, down, toe) = taken(q), taken(w), BREAK[side]
    m = np.stack([np.interp(b[:, 2], h, c[:, i]) for i in (0, 1)], 1); d = b[:, :2] - m; ahead = np.array((side * toe, math.sqrt(1 - toe * toe)))
    s, face = np.clip((.36 - b[:, 2]) / (.36 - CUFF[side]), 0, 1.06), k((d @ ahead / np.maximum(np.linalg.norm(d, axis=1), 1e-6) + .45) / 1.45)
    b[:, :2] += ahead * ((fwd * k(s) * s + .0055 * np.exp(-((s - .80) / .11) ** 2) - .0050 * np.exp(-((s - .50) / .13) ** 2)) * face)[:, None]      # hollow over the shin, full where it breaks
    b[:, 2] -= down * k(s)
    return a, np.where(q[:, 2:] < .36, b - a, off)


def skin_nodes(shin, thigh):
    """Two-bone linear blend skinning in Geometry Nodes (weight attribute `bend`). Before that the cloth takes up its slack (vector attribute `slack`): all of it on a straight leg, none on a bent one, where the
    knee pulls the cloth tight. Sitting down (a right angle and more) not one point is moved."""
    from core.nt import NT
    ng = bpy.data.node_groups.new("GN_LegSkin", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput"), k.n("NodeGroupOutput")
    p = k.n("GeometryNodeInputPosition").outputs[0]
    w = k.n("GeometryNodeInputNamedAttribute", data_type="FLOAT"); w.inputs["Name"].default_value = "bend"
    wv = next(o for o in w.outputs if o.enabled and o.name == "Attribute")
    ois = [k.n("GeometryNodeObjectInfo", {"Object": ob}, transform_space="RELATIVE") for ob in (shin, thigh)]
    ax = []
    for oi in ois:
        q = k.n("FunctionNodeTransformDirection"); k.set(q.inputs[0], (0, 0, 1)); k.set(q.inputs[1], oi.outputs["Transform"]); ax.append(q.outputs[0])
    slack = k.n("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR"); slack.inputs["Name"].default_value = "slack"
    straight = k.n("ShaderNodeMapRange", {0: k.n("ShaderNodeVectorMath", {0: ax[0], 1: ax[1]}, operation="DOT_PRODUCT").outputs["Value"], 1: STRAIGHT[0], 2: STRAIGHT[1], 3: 0.0, 4: 1.0}, interpolation_type="SMOOTHSTEP").outputs[0]
    sc = k.n("ShaderNodeVectorMath", operation="SCALE"); k.set(sc.inputs[0], next(o for o in slack.outputs if o.enabled and o.name == "Attribute")); k.set(sc.inputs["Scale"], straight)
    p = k.n("ShaderNodeVectorMath", {0: p, 1: sc.outputs[0]}, operation="ADD").outputs[0]
    out = []
    for oi, off in zip(ois, (0.0, -KNEE)):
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
        P, scan, faces, rub = denim(g, side)
        pocket(g, P, side, .590, .745, side * 2)
        o = g.obj(f"BODY_trouser_{nm}", coll, crease=60)
        n_ = sum(map(len, faces))                             # second UV set: where each corner lies on the scanned garment (0, 0 on what was sewn on)
        vi = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", vi)
        if not np.array_equal(vi[:n_], np.concatenate(faces)):
            raise RuntimeError("the scan's faces moved: its UVs would land on the wrong cloth")
        q = np.zeros((len(vi), 2), np.float32); q[:n_] = np.concatenate(scan)
        o.data.uv_layers.new(name="Garment").uv.foreach_set("vector", q.ravel())
        z = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", z)
        q = z.reshape(-1, 3).astype(float)
        off, fold = hung(q, len(rub), P, faces, rub, side)
        q, off = trim(q, off, side)
        o.data.vertices.foreach_set("co", q.astype(np.float32).ravel())
        o.data.attributes.new("slack", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", off.astype(np.float32).ravel())
        t = np.clip((z[2::3] - (KNEE - .10)) / .20, 0, 1); t = t * t * (3 - 2 * t)
        o.data.attributes.new("bend", "FLOAT", "POINT").data.foreach_set("value", t)
        o.data.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", PAINTED * t)
        o.data.attributes.new("fold", "FLOAT", "POINT").data.foreach_set("value", fold.astype(np.float32))
        o.data.attributes.new("side", "FLOAT", "POINT").data.foreach_set("value", np.full(len(fold), side, np.float32))
        o.modifiers.new("Skin", "NODES").node_group = skin_nodes(*bones)
    animate(coll)


def clear(F, seated):
    """The footstep plan (core/gait.py) sets every boot on the middle of its stair for a shorter last than this one. On the three steps of #408 (treads of 30 cm, each nosing 2 cm proud of its riser) a boot this long stands as anybody's does:
    whichever end points into the house stops short of the nosing behind it, the heel by 5 mm, the toe by 19 (it has to roll over the ball and up past it), and the rest hangs over the edge. Planted frames move by one constant each; a swing is carried from the one to the next as far as it has travelled."""
    V_, U_, t = np.array(W.V), np.array(W.U), F[:, 4]
    v, u = F[:, :2] @ V_, F[:, :2] @ U_
    fwd = np.stack([np.cos(F[:, 3]), np.sin(F[:, 3])], 1); c, s = fwd @ V_, np.abs(fwd @ U_)
    toe, heel = SOLE + .009 - AFT - .062, AFT + .062 + LUG
    near = v + np.minimum(c * toe - .030 * s, -c * heel - .045 * s)      # how near the sole comes to the house
    k = np.floor((v + .5 * (toe - heel) * c) / .30)
    still = (t == 0) | (seated > .5)
    need = np.where(still & (W.STEPS[0] < u) & (u < W.STEPS[1]) & (k >= 1) & (k <= 3) & (v < 1.3), np.maximum(0, .30 * k + np.where(c < 0, .0390, .0255) - near), 0.0)
    i = np.where(still)[0]
    for a, b in zip(i[:-1], i[1:]):
        if b > a + 1 and max(need[a], need[b]) > 0:
            d = F[b, :2] - F[a, :2]; e = np.clip((F[a:b + 1, :2] - F[a, :2]) @ d / max(d @ d, 1e-9), 0, 1)
            if c[a] < 0:                                      # on the way up it keeps its distance until the toe is over the edge
                e = np.clip((e - .35) / .65, 0, 1) ** 2 * (3 - 2 * np.clip((e - .35) / .65, 0, 1))
            need[a:b + 1] = need[a] * (1 - e) + need[b] * e
    return np.column_stack([F[:, :2] + need[:, None] * V_, F[:, 2:]])


def animate(coll):
    """Pose the legs from core/gait.py. Boots are written straight from the footstep
    plan; shins and thighs follow by two-bone IK to the pelvis. Knees point where he walks; with his feet up they
    are let fall outward, each leg rolled about its own line from hip to ankle, so nothing is lifted, stretched or pulled off the stool."""
    p = gait.get()
    B, a, b = p["pelvis"], *W.LOOKDOWN
    obs = {o.name: o for o in coll.objects}
    for side, nm in ((-1, "L"), (1, "R")):
        keys = {k: [] for k in ("boot", "shin", "thigh")}
        F = clear(p["feet"][side], p["seated"])
        boots = [Matrix.Translation((x, y, z + .004)) @ Rz(math.degrees(h) - 90) @ T(0, -.062, 0) for x, y, z, h, t in F]
        ball = .69 * SOLE - AFT                               # where the sole bends
        boots = [m @ T(0, ball, 0) @ Rx(-float(q)) @ T(0, -ball, 0) for m, q in zip(boots, p["pitch"][side])]
        for i, m in enumerate(boots):                         # rolling over the ball of the foot must not press toe or heel through the floor (nobody rolls sitting down)
            if p["seated"][i] > .5:
                continue
            up = 0.0
            for pt in ((0, SOLE + .009 - AFT, .0165), (0, .91 * SOLE - AFT, .0060), (0, -AFT, .0), (.42 * WIDE, .74 * SOLE - AFT, .0), (-.42 * WIDE, .74 * SOLE - AFT, .0)):      # the bumper and the spring of the toe, heel, both sides of the ball
                q = m @ Vector(pt)
                z_, v_ = gait.ground_z(q.x, q.y), q.x * W.V[0] + q.y * W.V[1]
                if pt[1] > .2 and v_ < .92:                   # every stone step stands two centimetres proud of its riser: a toe on its way up has to clear that too
                    z_ = max(z_, gait.ground_z(q.x - .02 * W.V[0], q.y - .02 * W.V[1]))
                d_ = z_ + .0025 - q.z
                if d_ >= .035 and v_ < .92:                   # over the stairs that much is the next step up, which the foot has not reached; behind them it is the hall floor, and it holds
                    d_ = W.HALL_Z + .0025 - q.z if v_ < .02 else 0.0
                up = max(up, d_)
            if up:
                boots[i] = Matrix.Translation((0, 0, up)) @ m
        ank = np.array([m @ Vector((0, .062, .09)) for m in boots])
        hd = B[:, 2]
        hip = p["hip"] + np.stack([np.sin(hd) * gait.HIP_HW * side, -np.cos(hd) * gait.HIP_HW * side, 0 * hd], 1)
        yaw = gait._smooth((np.unwrap(F[:, 3]) + hd) / 2, 3.0)      # knees point between toes and pelvis, and never snap
        yaw[a - 1:b] = (F[a - 1:b, 3] + hd[a - 1:b]) / 2
        l1, l2 = .43, .46
        unit = lambda v: v / np.linalg.norm(v)
        for f in range(W.FRAMES):
            kd = np.array((math.cos(yaw[f]), math.sin(yaw[f]), 0))
            d = hip[f] - ank[f]
            D = min(np.linalg.norm(d), .886)
            ca = max(-1, min(1, (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)))
            dn = d / np.linalg.norm(d)
            q, hinge = unit(kd - dn * (kd @ dn)), np.array((kd[1], -kd[0], 0))      # hinge axis fixed to the walker's right: valid standing or seated
            w = float(p["splay"][side][f])
            if w > 1e-4:
                right = np.array((math.sin(hd[f]), -math.cos(hd[f]), 0))
                q_up = unit(np.array((0, 0, 1.)) - dn * dn[2])
                q_out = right * side
                q_out = unit(q_out - dn * (q_out @ dn) - q_up * (q_out @ q_up))
                rad = math.radians(W.SEAT["splay"][side]) * w
                q_seat = q_up * math.cos(rad) + q_out * math.sin(rad)
                h_seat = unit(np.cross(dn, q_seat)); h_seat = h_seat if h_seat @ right > 0 else -h_seat
                q, hinge = unit(q * (1 - w) + q_seat * w), unit(hinge * (1 - w) + h_seat * w)
            knee = ank[f] + (dn * ca + q * math.sqrt(1 - ca * ca)) * l1

            def aim(o, tip, base_z):
                zz = tip - o
                zz = zz / np.linalg.norm(zz)
                yy = np.cross(zz, hinge)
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
