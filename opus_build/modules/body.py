"""POV body: boots and washed cargo trousers ONLY. No torso, arms, hands, wrists
or sleeves exist anywhere in this module; checks/audit.py enforces it.

Each leg is a rigid-skinned pair (shin+boot, thigh) keyed from the camera path so
the feet plant while walking. Local axes: +Y forward, origin on the ground.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from core import gait, garments, world as W
from core.geo import Geo, T, Rz, Rx, S, fcurves, frame
from core.mats import M


def nz(a, z, s):
    return (math.sin(a * 3 + z * 17 + s) * .5 + math.sin(a * 5 - z * 31 + 2.1 * s) * .3 + math.sin(a * 2 + z * 47 + s * 3.3) * .35)


SOLE, AFT, WIDE = .322, .0187, 1.23                          # length of a boot; how far its heel stands behind the origin (the risers of #408 leave the toe no more room: what the boot gains it gains behind the ankle); its breadth over the last as first drawn


def boot(side):
    g = Geo()
    g.M = T(0, -AFT, 0)                                       # everything below is measured from the back of the heel
    B, Rb, Ms, Lc = M("boot"), M("boot_rubber"), M("boot_mesh"), M("lace")      # low trail shoe: stitched nubuck over mesh
    L, KW, KH = SOLE, WIDE, 1.09                              # a heavy boot, half as broad over its lugs as it is long, as in Gold Shot 02; not so much higher
    # a sturdy trail last, 154 mm of bare forefoot (173 mm over the lugs), read off Gold Shot 02: a full heel (147 mm), a bridge that is only just
    # drawn in on the inside (133 mm), the ball far back, and from there one long oval to a toe narrower than the heel
    _tk = np.array((0.00, 0.04, 0.09, 0.15, 0.21, 0.29, 0.36, 0.42, 0.48, 0.56, 0.64, 0.71, 0.79, 0.86, 0.92, 0.96, 1.00))
    _ik = np.array((0.000, 0.037, 0.0505, 0.0580, 0.0595, 0.0565, 0.0520, 0.0502, 0.0518, 0.0578, 0.0628, 0.0624, 0.0572, 0.0500, 0.0398, 0.0272, 0.000)) * KW
    _ok = np.array((0.000, 0.037, 0.0510, 0.0585, 0.0602, 0.0592, 0.0580, 0.0580, 0.0594, 0.0616, 0.0620, 0.0602, 0.0552, 0.0480, 0.0374, 0.0250, 0.000)) * KW
    def _slopes(xk, yk):
        h_, d_ = np.diff(xk), np.diff(yk) / np.diff(xk)
        m_ = np.zeros_like(xk)
        for j in range(1, len(xk) - 1):
            if d_[j - 1] * d_[j] > 0:
                w1, w2 = 2 * h_[j] + h_[j - 1], h_[j] + 2 * h_[j - 1]
                m_[j] = (w1 + w2) / (w1 / d_[j - 1] + w2 / d_[j])
        m_[0], m_[-1] = d_[0], d_[-1]
        return m_
    _im, _om = _slopes(_tk, _ik), _slopes(_tk, _ok)
    def half(t, inner):                                     # sole outline half width, heel t=0 -> toe t=1
        t = min(max(float(t), 0.0), 1.0)
        yk, mk = (_ik, _im) if inner else (_ok, _om)
        if t < 0.04:
            return max(.0015, float(yk[1]) * math.sqrt(max(0.0, 1.0 - ((0.04 - t) / 0.04) ** 2)))
        if t > 0.96:
            return max(.0015, float(yk[-2]) * math.sqrt(max(0.0, 1.0 - ((t - 0.96) / 0.04) ** 2)))
        i = min(max(int(np.searchsorted(_tk, t, side="right")) - 1, 0), len(_tk) - 2)
        h_ = _tk[i + 1] - _tk[i]
        s = (t - _tk[i]) / h_
        v = (2 * s**3 - 3 * s**2 + 1) * yk[i] + (s**3 - 2 * s**2 + s) * h_ * mk[i] + (-2 * s**3 + 3 * s**2) * yk[i + 1] + (s**3 - s**2) * h_ * mk[i + 1]
        return max(.0015, float(v))
    ts = np.r_[np.linspace(0, .10, 30), np.linspace(.105, .90, 170), np.linspace(.905, 1, 36)]
    rim = [(half(t, side < 0), t * L) for t in ts] + [(-half(t, side > 0), t * L) for t in ts[::-1][1:-1]]
    n = len(rim)
    def ring(k, z, dy=0):
        return [(p[0] * k, L * .5 + (p[1] - L * .5) * (1 + (k - 1) * .55) + dy, z(p) if callable(z) else z) for p in rim]
    toe = lambda p: .0135 * max(0, (p[1] / L - .72) / .28) ** 2
    st, ey = M("stitch"), M("eyelet")
    # outsole: a cupped rubber unit on blocky trail lugs; from above their ends show all round the edge
    R2 = np.array(rim)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(R2, axis=0).T))]
    tip = np.clip((R2[:, 1] / L - .885) / .05, 0, 1)
    beat = np.sin(arc / arc[-1] * 2 * math.pi * round(arc[-1] / (.0152 * KW)))      # 11 mm of block, 8 of gap, all the way round
    def lug(k, z, amp):
        r = np.array(ring(k, z)); d = r - np.array((0, L * .5, 0)); d[:, 2] = 0
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        w = np.clip(beat * 5.5 + .95, 0, 1)
        w += (.62 - w) * tip                                  # none round the tip: there the rubber runs on as one smooth bumper
        return r + d * (amp * KW * w)[:, None]
    P = [lug(k, lambda p, z=z: z * KH + toe(p), amp) for k, z, amp in ((.96, .0, .0), (1.006, .001, .0050), (1.016, .0085, .0062), (1.016, .0165, .0056), (1.012, .0188, .0040), (1.012, .0198, .0), (1.020, .0215, .0), (1.022, .0300, .0), (1.013, .0345, .0), (.98, .0352, .0), (.86, .0365, .0))]
    g.grid(np.array(P).transpose(1, 0, 2), Rb, closed_u=True)
    # upper: one analytic skin over the last, t from heel to toe, q across it from the outer welt to the inner
    HT = ((0, .30, .38, .46, .54, .62, .70, .78, .86, .93, 1.0), (.150, .146, .1395, .1335, .1235, .1090, .0935, .0820, .0745, .0690, .0615))      # KH over the foot, less at the ankle: the collar stays under the hem
    ZW = .0335 * KH                                           # the welt, where the upper meets the sole
    def skin(t, q, off=0.0):
        def raw(t, q):
            t = min(max(t, 0), 1)
            a, b = half(t, side < 0), half(t, side > 0)
            f = q * math.pi / 2
            end = math.sqrt(max(0, 1 - (max(0, t - .80) / .205) ** 2.5))
            z0 = ZW + toe((0, t * L))
            h = z0 + (float(np.interp(t, *HT)) - ZW) * max(.02, end)
            w = (a if q > 0 else b) + (.0018 + .0018 * math.exp(-((t - .68) / .18) ** 2)) * math.sin(abs(q) * math.pi) * (1 if t < .8 else end)      # contoured upper: follows the last, fills out over the forefoot
            m, mid = -side * math.sin(f), math.exp(-((t - .52) / .13) ** 2)      # m: 1 = the inside of the foot
            h += mid * .010 * m                               # the instep is a ridge, and it runs over the big toe's side: from there the shoe drops steeply to the welt
            w += .0030 * math.exp(-((t - .655) / .060) ** 2) * max(0, m) * math.cos(f) ** .5      # the ball stands out over the sole
            z = z0 + (h - z0) * max(0, math.cos(f)) ** (.40 + .34 * min(1, max(0, (t - .62) / .26)))      # straight up at the sides and flat across the top; rounder only over the toes
            z += .0032 * math.exp(-((t - .655) / .050) ** 2 - ((m - .62) / .30) ** 2)      # its joint, under the leather
            z += .0007 * math.exp(-((t - .73) / .035) ** 2) * math.cos(f) * math.sin(t * 175 + 2.0 * math.sin(q * 3))      # two soft creases where the toes bend
            return np.array((w * math.copysign(abs(math.sin(f)) ** .70, q), t * L * .985 + .002, z))
        p = raw(t, q)
        if off:
            e = .004
            a_, b_ = raw(t + e, q) - raw(t - e, q), raw(t, q + e) - raw(t, q - e)
            nn = np.cross(a_, b_); l_ = np.linalg.norm(nn)
            nn = nn / l_ if l_ > 1e-12 else np.array((0, 0, 1.))
            c_ = p - np.array((0, L * .45, .02))
            p = p + nn * off * (1 if nn @ c_ > 0 else -1)
        return p
    def flipped(P):                                           # make every panel face away from the foot
        P = np.array(P); a, b = P[len(P) // 2, len(P[0]) // 2], P[len(P) // 2 + 1, len(P[0]) // 2]
        c = P[len(P) // 2, len(P[0]) // 2 + 1]
        return bool(np.cross(b - a, c - a) @ (a - np.array((0, L * .45, .02))) < 0)
    def lay(fn, nu, nv, off, m, edge=.0011, sew=(), rims=(0, 1, 2, 3)):
        """Panel (u, v) -> (t, q) laid on the skin with a turned edge; `sew` = seam lines as (axis, value) in uv, sewn stitch by stitch."""
        P = [[skin(*fn(u, v), off * (.35 + .65 * min(1, min(u, 1 - u) * nu * .8 + .0, min(v, 1 - v) * nv * .8))) for v in np.linspace(0, 1, nv)] for u in np.linspace(0, 1, nu)]
        g.grid(P, m, flip=flipped(P))
        P = np.array(P)
        E = (P[0], P[-1], P[:, 0], P[:, -1])
        for k in rims:
            if edge:
                g.tube([tuple(p) for p in E[k]], edge, m, 5)
        for ax, val in sew:
            Lp = [skin(*(fn(val, s) if ax == 0 else fn(s, val)), off + .0006) for s in np.linspace(0, 1, 2 * (nv if ax == 0 else nu))]
            ln = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(Lp[:-1], Lp[1:])])]
            Lp = np.array(Lp)
            for q in np.arange(.001, ln[-1] - .0024, .0036):
                g.tube([[np.interp(q + d, ln, Lp[:, k]) for k in range(3)] for d in (0, .0012, .0024)], .00066, st, 4)
    A_ = lambda s: math.copysign(min(1, abs(s)) ** (1 / .70), s)      # s: how far across the foot as one sees it from above, -1 to 1
    Q_ = lambda s: 2 / math.pi * math.asin(A_(s))
    # Everything below is read off Gold Shot 02 in (t, s). The throat is a real hole in the skin, arched in front, and the tongue lies down in it
    HOLE, STAY = (.590, .068, .430), (.590, .146, .660)       # the opening and the outer edge of what is sewn round it: where the arch begins, how far it reaches forward, half width
    def arch(k, u, back=.25, flare=0.0):                      # u 0..1: up one side of the throat, round the front and down the other
        t0, at, as_ = k
        if .25 < u < .75:
            f = (u - .5) * 2 * math.pi
            return t0 + at * math.cos(f), as_ * math.sin(f)
        r = (.25 - u if u < .25 else u - .75) / .25
        return t0 - (t0 - back) * r, math.copysign(as_ + flare * r, u - .5)
    ts_ = np.r_[np.linspace(0, .80, 74), .80 + .20 * np.sin(np.linspace(0, math.pi / 2, 24)[1:])]
    qs_ = np.linspace(-1, 1, 65)
    U = [[skin(t, q) for q in qs_] for t in ts_]
    inside = lambda t, q: .27 < t < HOLE[0] + .095 and abs(math.sin(q * math.pi / 2)) ** .70 < .53 * math.sqrt(max(0, 1 - max(0, (t - HOLE[0]) / .095) ** 2))
    g.grid(U, B, flip=flipped(U), mask=[[not inside((ts_[i] + ts_[i + 1]) / 2, (qs_[j] + qs_[j + 1]) / 2) for j in range(64)] for i in range(len(ts_) - 1)])
    lay(lambda u, v: (.255 + .425 * u, Q_(-.58 + 1.16 * v)), 40, 26, -.0065, Ms, 0)      # knitted tongue, padded, sunk between the stays
    # toe cap: one moulded rand, scalloped over the toes, running back along both sides into the welt
    CAP = np.array([(-1.0, .500), (-.90, .560), (-.82, .643), (-.75, .715), (-.685, .775), (-.61, .825), (-.54, .856), (-.47, .867), (-.40, .863), (-.34, .851), (-.28, .844), (.03, .844), (.10, .850), (.17, .868), (.25, .884), (.34, .887), (.43, .875), (.52, .838), (.60, .790), (.68, .765), (.76, .735), (.82, .655), (.87, .580), (.93, .530), (1.0, .500)])
    cap = lambda s: float(np.interp(s * -side, CAP[:, 0], CAP[:, 1]))      # the second hump stands over the big toe
    lay(lambda u, v: (cap(2 * u - 1) + (.990 - cap(2 * u - 1)) * v ** .8, Q_(2 * u - 1)), 121, 24, .0042, Rb, .0011, sew=((1, .085),), rims=(2,))
    lay(lambda u, v: (.966 + .032 * math.sin(v * math.pi / 2), -.70 + 1.40 * u), 48, 12, .0062, Rb, .0016)      # and the sole folded up over the tip of it
    for s in (-1, 1):
        lay(lambda u, v: (.10 + .45 * u, s * Q_(1 - v * (.115 + .02 * math.cos(u * 11)))), 44, 7, .0026, B, rims=(3,))      # rand of the waist
        lay(lambda u, v: (.300 + .400 * u, s * Q_(.62 + .33 * v)), 40, 14, .0007, M("sock"), 0)      # dark lining in the windows between the ribs
        for t0, fwd, w0, w1 in ((.612, .098, .030, .050), (.588, .000, .026, .046), (.500, .040, .026, .046), (.478, -.046, .024, .044), (.392, .022, .026, .046), (.372, -.060, .024, .040)):      # ribs of the quarter: from every lace loop two of them splay down to the welt
            lay(lambda u, v: (t0 + fwd * u ** 1.5 + (v - .5) * (w0 + (w1 - w0) * u ** 2), s * Q_(.615 + .35 * u)), 16, 7, .0040, B, .0009, rims=(2, 3))
        lay(lambda u, v: (.02 + .20 * u, s * Q_(.995 - .50 * v)), 14, 10, .0030, B, sew=((0, .9),), rims=(1, 3))
    def stay(u, v):
        (t0, s0), (t1, s1) = arch(HOLE, u), arch(STAY, u, flare=.05)
        return t0 + (t1 - t0) * v, Q_(s0 + (s1 - s0) * v)
    lay(stay, 120, 9, .0060, B, .0013, sew=((1, .84),))      # eyestay: one thick piece round the whole throat
    E = [[skin(*stay(u, 0), o) for o in (.0040, -.0010, -.0060)] for u in np.linspace(0, 1, 120)]      # its inner edge is turned down on to the tongue
    g.grid(E, B); g.grid(E, B, flip=True)
    # lace keeper: a folded tab over the front of the throat, two bright threads in it
    lay(lambda u, v: (.640 + .070 * u, Q_(-.105 + .21 * v)), 9, 8, .0092, B, .0012)
    for x in (-.022, .022):
        g.tube([skin(t, Q_(x * 1.4), .0106) for t in (.672, .688)], .0008, ey, 5)
    rows = [.630, .553, .476, .399, .322]
    for t in rows:
        for s in (-1, 1):                                     # low loops of webbing on the stay, a wire in the eye of each
            lay(lambda u, v: (t + (v - .5) * (.034 - .008 * u), s * Q_(.625 - .225 * u)), 10, 6, .0084, B, .0010)
            c = skin(t, s * Q_(.405), .0084); e = skin(t, s * Q_(.48), .0084) - c; e /= np.linalg.norm(e)
            g.tube([tuple(c + e * (-.0030 * math.cos(x)) + np.array((0, .0042 * math.sin(x), 0))) for x in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .00075, ey, 6, closed=True)
    def cord(P):                                              # round braided lace, a good 5 mm of it
        P = np.array(P); Q = np.array([(1 - x) ** 3 * P[0] + 3 * (1 - x) ** 2 * x * P[1] + 3 * (1 - x) * x * x * P[2] + x ** 3 * P[3] for x in np.linspace(0, 1, 19)])
        g.tube(Q, .0030, Lc, 12)
    A = lambda i, s, o=.0088, x=.420: skin(rows[i], s * Q_(x), o)
    cord((A(0, -1), skin(rows[0] + .012, Q_(-.15), .0125), skin(rows[0] + .012, Q_(.15), .0125), A(0, 1)))
    for i in range(len(rows) - 1):
        for s in (-1, 1):                                     # criss-cross, one side always riding over the other
            o = .0100 + .0078 * ((s > 0) == (i % 2 == 0))
            t0, t1 = rows[i], rows[i + 1]
            cord((A(i, s), skin(t0 * .66 + t1 * .34, s * Q_(.16), o), skin(t0 * .34 + t1 * .66, -s * Q_(.16), o), A(i + 1, -s)))
    ak = AFT + .062                                           # padded ankle collar, as wide as the ankle in it and no wider: it goes up inside the trousers
    sh = []
    for i in range(44):
        a = 2 * math.pi * i / 44
        row = []
        for t in np.linspace(0, 1, 13):
            pad_ = .0034 * abs(math.sin(t * 2.5 * math.pi)) * (t > .2)
            row.append(((.0385 + .0025 * t + pad_) * math.cos(a), ak + .010 - .004 * t + (.043 - .002 * t + pad_) * math.sin(a), .098 + .061 * t + .002 * t * math.sin(a)))
        sh.append(row)
    g.grid(sh, B, closed_u=True)
    g.tube([(p[-1][0] * .97, p[-1][1], p[-1][2]) for p in sh], .0062, Ms, 8, closed=True)
    g.lathe([(.034, .140), (.0340, .166), (.0315, .180), (.0270, .189), (.0001, .192)], M("sock"), 28, T(0, ak + .008, 0) @ S(1, 1.06, 1))      # dark ribbed sock filling the collar
    r_ = random.Random(77 + side)                             # rain standing on the leather: real drops, 1 to 3 mm, a few run together
    for i in range(240):
        t, s = r_.uniform(.36, .975), r_.uniform(-.93, .93)
        if t < HOLE[0] + .08 and abs(s) < .68:
            continue
        q = Q_(s)
        lift = .0042 if t > cap(s) else 0.0                   # on the cap it stands higher than on the bare vamp
        k = r_.choice((.00065, .00075, .0009, .0011, .00135, .00165))
        p, p2 = skin(t, q, lift + .0002), skin(t, q, lift + .0022)
        nn = (p2 - p) / np.linalg.norm(p2 - p)
        m_ = Matrix.Translation(p) @ Vector(nn).to_track_quat("Z", "Y").to_matrix().to_4x4()
        g.lathe([(k * 1.02, -.0010), (k, .0002), (k * .80, k * .42), (k * .42, k * .62), (.0001, k * .68)], M("rain_drop"), 9, m_)
    return g


NA, NZ = 132, 224                                         # columns round the leg, rows up it
FIT = {-1: .214, 1: .170}                                 # hem height each leg is cut, fitted and gridded at
CUFF = {-1: .198, 1: .190}                                # where the hem hangs: both boots show laces, tongue and arch waist; the collar stays inside
RIDE = {-1: (.026, .026), 1: (.020, .020)}                # how far the hem is dragged back on the ankle: as fitted, as worn
KNEE = .52                                                # rest-pose knee height above the sole


def crumple(a, z, z0, side):
    """What two hand-breadths of cloth too many do on top of a boot: heavy cotton does not break, it flows. Two families of long swells lie aslant and run into each other, as round on the crest as in the hollow.
    a: angle round the leg, z: height, z0: the hem. Metres off the smooth leg, about 0 on average, and nothing at all from a hand under the knee up."""
    p = np.stack([.088 * np.cos(a), .088 * np.sin(a), z - z0], -1)
    n = lambda f, o: np.array([noise.noise(Vector(q)) for q in p * f + (o + (3.7 if side > 0 else -6.1), 1.9 * o, .6 * o * side)])
    out = np.zeros(len(a))
    for nx, ny, wave, amp, o in ((.85 * side, -.45, .135, -.0078, 1.0), (-.80 * side, -.25, .112, .0052, 5.0)):
        t = (p[:, 0] * nx + p[:, 1] * ny + p[:, 2]) / wave + .60 * n(5.5, o)      # the planes the swells lie in, never quite flat
        out += amp * (.85 + .8 * np.tanh(1.2 * n(5.0, o + 20))) * np.cos(2 * np.pi * t)
    k = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    return out * (.35 + .65 * k((z - z0) / .025)) * (1 - k((z - .31) / .12))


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
    g_ = np.where(h > .72, 1.0, 2.1) - .8 * loose            # but under the knee the cloth is loose, and what is loose falls in rounder folds
    lay = .022 * np.tanh(g_ * dev / .022)
    ij = np.array([(f[i - 1], f[i]) for f in F for i in range(len(f))]); ij = np.r_[ij, ij[:, ::-1]]
    many = np.maximum(np.bincount(ij[:, 0], minlength=len(h)), 1)
    for _ in range(32):                                       # every crease a scanner drew too sharp is eased into its neighbours
        lay = lay + .6 * loose * (np.bincount(ij[:, 0], lay[ij[:, 1]], len(h)) / many - lay)
    rn = base + lay
    rn = rn + crumple(a, z, z0, side)
    fold = .5 + .5 * np.tanh((rn - base) / .0085)             # 1 on the crest of a fold, 0 in the crease: `twill` (core/mats.py) rubs the one and leaves the dye in the other
    q = 1 + 1.3 * np.exp(-((z - z0) / .10) ** 2) * ((np.abs(np.cos(a)) ** 3.4 + np.abs(np.sin(a)) ** 3.4) ** (-1 / 3.4) - 1)      # the hem lies across the boot, broad in front and square at the corners, not round like a pipe
    q = q * seat(a, z)
    x, y = x * rn * q / np.maximum(rr, 1e-6), y * rn * q / np.maximum(rr, 1e-6)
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
    for l in garments.rims(F):                                # double-turned hem, a finger thick; the cut edge at the waist is closed below
        if P[l, 2].mean() < z0 + .08:
            g.tube([tuple(P[i]) for i in l[::2]], .0024, tw, 6, closed=True)
    G = sample(P)
    u_ = np.stack([np.cos(2 * np.pi * np.arange(NA) / NA), np.sin(2 * np.pi * np.arange(NA) / NA), 0 * np.arange(NA)], 1)
    I_ = ctr[None] + u_[:, None] * (R_ - .0030)[..., None]
    j0 = int((.64 - z0) / (z1 - z0) * n)
    g.grid(I_[:, j0:], tw, closed_u=True, mask=np.array([[c_[i] > .15] * (NZ - j0 - 1) for i in range(NA)]), uv=[[(i / NA * .44, zs[j]) for j in range(j0, NZ)] for i in range(NA + 1)])
    top = I_[:, -2]; c = top.mean(0)
    g.grid([[tuple(p), tuple(c + (p - c) * .6 + np.array((0, 0, .02))), tuple(c + np.array((0, 0, .03)))] for p in np.concatenate([top, top[:1]])], tw, flip=True)
    return G, U, F, fold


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
        top_ = [surf(c + (-1 + 2 * i / nu) * cols, J(zb))[0] for i in range(nu + 1)]
        for a_, b_ in ((Q[:, 0], np.array(base)), (np.array(top_), Q[:, -1])):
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
    bag = lambda s, t: .0015 + .0085 * (1 - abs(s) ** 7) ** .5 * min(1, t / .10) ** .5 * (1 - .30 * t) + .0022 * math.sin(s * 9 + t * 5 + seed) + .0035 * math.exp(-((abs(s) - .30) / .05) ** 2) * (abs(s) < .5)
    patch(.067, z0_, z1_, bag)
    zf = z1_ - .066
    flap = lambda s, t: (.0118 * (1 - .26 * t) + .0036 * math.sin(s * 4.2 + seed * 2) * (1 - t) ** .7 + .0016 * math.sin(s * 11 + t * 5)) * (1 - t ** 4) + .0015
    patch(.072, zf, z1_ + .010, flap, 44, 16, curl=.0035)
    for s in (-.52, .52):                                     # hidden press studs show as dimples and a washer
        p, d = surf(c + s * .072 / .44 * n, J(zf + .014))
        q = p + d * .0150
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
        P, scan, faces, fold = denim(g, side)
        pocket(g, P, side, .590, .770, side * 2)
        o = g.obj(f"BODY_trouser_{nm}", coll, crease=60)
        n_ = sum(map(len, faces))                             # second UV set: where each corner lies on the scanned garment (0, 0 on what was sewn on)
        vi = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", vi)
        if not np.array_equal(vi[:n_], np.concatenate(faces)):
            raise RuntimeError("the scan's faces moved: its UVs would land on the wrong cloth")
        q = np.zeros((len(vi), 2), np.float32); q[:n_] = np.concatenate(scan)
        o.data.uv_layers.new(name="Garment").uv.foreach_set("vector", q.ravel())
        z = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", z)
        t = np.clip((z[2::3] - (KNEE - .10)) / .20, 0, 1)
        o.data.attributes.new("w", "FLOAT", "POINT").data.foreach_set("value", t * t * (3 - 2 * t))
        q = np.full(len(z) // 3, .5, np.float32); q[:len(fold)] = fold      # what is sewn on lies flat
        o.data.attributes.new("fold", "FLOAT", "POINT").data.foreach_set("value", q)
        o.data.attributes.new("side", "FLOAT", "POINT").data.foreach_set("value", np.full(len(q), side, np.float32))
        o.modifiers.new("Skin", "NODES").node_group = skin_nodes(*bones)
    animate(coll)


def animate(coll):
    """Pose the legs from core/gait.py. Boots are written straight from the footstep
    plan; shins and thighs follow by two-bone IK to the pelvis. Knees point where he walks; with his feet up they
    are let fall outward, each leg rolled about its own line from hip to ankle, so nothing is lifted, stretched or pulled off the stool."""
    p = gait.get()
    B, a, b = p["pelvis"], *W.LOOKDOWN
    obs = {o.name: o for o in coll.objects}
    for side, nm in ((-1, "L"), (1, "R")):
        keys = {k: [] for k in ("boot", "shin", "thigh")}
        F = p["feet"][side]
        boots = [Matrix.Translation((x, y, z + .004)) @ Rz(math.degrees(h) - 90) @ T(0, -.062, 0) for x, y, z, h, t in F]
        ball = .69 * SOLE - AFT                               # where the sole bends
        boots = [m @ T(0, ball, 0) @ Rx(-float(q)) @ T(0, -ball, 0) for m, q in zip(boots, p["pitch"][side])]
        for i, m in enumerate(boots):                         # rolling over the ball of the foot must not press toe or heel through the floor (nobody rolls sitting down)
            if p["seated"][i] > .5:
                continue
            up = 0.0
            for pt in ((0, SOLE + .010 - AFT, .0135), (0, .903 * SOLE - AFT, .0050), (0, -AFT, .0), (.052 * WIDE, .766 * SOLE - AFT, .0), (-.052 * WIDE, .766 * SOLE - AFT, .0)):      # the foremost lug and the spring of the toe, heel, both sides of the ball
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
