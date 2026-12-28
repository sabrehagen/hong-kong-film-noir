"""The two buses in the Shot 05 canyon, built as subdivision surfaces: a red-top public
light bus (16 seats, Coaster pattern) and a low-floor KMB double-decker on route 296C.

Vehicle space: +X forward, +Y left, Z up, origin on the ground at mid length.
"""
import math, random
import numpy as np
from mathutils import Vector
from core.geo import Geo, T, Rx, Ry, Rz, S, frame
from core.mats import M, printed
from modules.taxi import rim_curve, subd

ip = np.interp


class Coach:
    """Quad cage lofted up a rounded plan outline; windows are masked cells, so gaskets and glass share its edges."""

    def __init__(self, front, rear, half, xcols, zs, rc=.16, bow=(.05, .03), nf=6, nc=3):
        self.zs, self.nf, self.nc, self.xc = np.array(zs, float), nf, nc, np.array(xcols, float)
        cols = []
        for z in self.zs:
            xf, xr, b = front(z), rear(z), half(z)
            r, P = min(rc, b * .4), []
            for t in np.linspace(0, 1, nf + 1)[:-1]:
                y = t * (b - r); P.append((xf - bow[0] * (y / b) ** 2, y))
            x0 = xf - bow[0] * ((b - r) / b) ** 2
            for t in np.linspace(0, 1, nc + 1)[:-1]:
                a = t * math.pi / 2; P.append((x0 - r + r * math.cos(a), b - r + r * math.sin(a)))
            lo, hi = xr + bow[1] + r, x0 - r
            for x in self.xc:
                P.append((min(hi, max(lo, x)), b))
            x1 = xr + bow[1] * ((b - r) / b) ** 2
            for t in np.linspace(0, 1, nc + 1)[:-1]:
                a = t * math.pi / 2; P.append((x1 + r - r * math.sin(a), b - r + r * math.cos(a)))
            for t in np.linspace(1, 0, nf + 1):
                y = t * (b - r); P.append((xr + bow[1] * (y / b) ** 2, y))
            cols.append([(x, y, z) for x, y in P])
        self.half = np.array(cols).transpose(1, 0, 2)
        self.n = len(self.half)
        self.P = np.concatenate([self.half, self.half[-2:0:-1] * (1, -1, 1)])
        self.N = len(self.P)
        self.wins = []

    def side(self, x):                                        # column index of a side line
        return self.nf + self.nc + int(np.abs(self.xc - x).argmin())

    def window(self, a, b, z0, z1, both=True, wrap=False):
        """Opening between columns a..b (half indexing) and heights z0..z1; wrap = one light straight across nose or tail."""
        j0, j1 = int(np.abs(self.zs - z0).argmin()), int(np.abs(self.zs - z1).argmin())
        self.wins.append((a, b, j0, j1, both, wrap))

    def build(self, g, paint, glass, gasket, roof, trim=None, levels=2, arches=()):
        P, N, n = self.P, self.N, self.n
        hole = np.zeros((N, len(self.zs) - 1), bool)
        for a, b, j0, j1, both, wrap in self.wins:
            for i in range(a, b):
                hole[i, j0:j1] = True
                if both:
                    hole[(N - 1 - i) % N, j0:j1] = True
        top = P[:, -1]
        cx = np.clip(top[:, 0], *roof[1])
        R = [P[:, j] for j in range(P.shape[1])]
        for t, h in roof[0]:
            q = top * (1 - t); q[:, 0] = top[:, 0] * (1 - t) + cx * t; q[:, 2] = top[:, 2] + h; R.append(q)
        A = np.stack(R, 1)
        mk = np.ones((N, A.shape[1] - 1), bool); mk[:, :hole.shape[1]] = ~hole
        v, f = subd(A, mk, levels, closed_u=True)
        for ax, R in arches:                                  # wheel openings: pull the nearest vertices onto the arch, drop what is inside
            dx, dz = v[:, 0] - ax[0], v[:, 2] - ax[1]
            q = np.hypot(dx, dz)
            on = (np.abs(v[:, 1]) > .55) & (np.abs(q - R) < .055)
            k = np.where(on, R / np.maximum(q, 1e-6), 1)
            v[:, 0], v[:, 2] = ax[0] + dx * k, ax[1] + dz * k
            q = np.hypot(v[:, 0] - ax[0], v[:, 2] - ax[1])
            f = [p for p in f if not (abs(v[p[0]][1]) > .55 and np.mean([q[i] for i in p]) < R - .004)]
        c = np.array([v[list(q)].mean(0) for q in f])
        idx = np.array([paint[0](p) for p in c])
        for k, m in enumerate(paint[1]):
            fs = [q[::-1] for q, i in zip(f, idx) if i == k]
            if fs:
                g.add(v, fs, M(m), None, True)
        ctr = np.array((0.0, 0, 0)); d = P - ctr; d[..., 2] = 0
        nrm = np.zeros_like(P)                                # outward normals of the outline
        t_ = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        nrm[..., 0], nrm[..., 1] = t_[..., 1], -t_[..., 0]
        nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-9)
        if (nrm * d).sum() < 0:
            nrm = -nrm
        v, f = subd(P - nrm * .014, hole, levels, closed_u=True)
        g.add(v, [q[::-1] for q in f], M(glass), None, True)
        for a, b, j0, j1, both, wrap in self.wins:
            cols = list(range(a, b + 1))
            sides = [cols] + ([[(N - c) % N for c in cols]] if both else [])
            if wrap:                                          # across the centre line: join both halves into one loop
                sides = [list(range(-b, b + 1))] if a == 0 else [list(range(a, N - a + 1))]
            for cs in sides:
                lp = [P[c % N, j0] for c in cs] + [P[cs[-1] % N, j] for j in range(j0 + 1, j1 + 1)] + [P[c % N, j1] for c in cs[-2::-1]] + [P[cs[0] % N, j] for j in range(j1 - 1, j0, -1)]
                nn = [nrm[c % N, j0] for c in cs] + [nrm[cs[-1] % N, j] for j in range(j0 + 1, j1 + 1)] + [nrm[c % N, j1] for c in cs[-2::-1]] + [nrm[cs[0] % N, j] for j in range(j1 - 1, j0, -1)]
                q, o = rim_curve(lp, True, levels), rim_curve(nn, True, levels)
                g.tube(q - o * .002, gasket, M("trim_black"), 7, closed=True)
                if trim:
                    g.tube(q + o * gasket * .8, gasket * .30, M(trim), 5, closed=True)


def rider(g, x, y, z, seed, m="trouser"):
    """Head and shoulders above a seat back; nothing below."""
    r = random.Random(seed)
    k = r.uniform(.94, 1.05)
    A = T(x + r.uniform(-.03, .03), y + r.uniform(-.04, .04), z) @ Rz(r.uniform(-20, 20)) @ S(k)
    g.lathe([(.0001, .262), (.045, .256), (.078, .225), (.090, .170), (.084, .110), (.062, .060), (.050, .030), (.052, .0)], M("hair"), 18, A @ S(1.08, .92, 1))
    g.lathe([(.058, .035), (.105, .0), (.180, -.045), (.215, -.12), (.220, -.30), (.0001, -.30)], M(m), 20, A @ S(.62, 1, 1))


def seat(g, x, y, z, h=.62, w=.44, m="seat_blue"):
    g.box((x, y, z + h / 2), (.085, w, h), M(m), Ry(0), bev=.030); g.box((x + .22, y, z + .02), (.42, w, .10), M(m), bev=.030)
    g.tube([(x - .02, y - w * .38, z + h - .02), (x - .02, y - w * .30, z + h + .045), (x - .02, y + w * .30, z + h + .045), (x - .02, y + w * .38, z + h - .02)], .012, M("alu"), 6)


def tight(edges, xs=(), e=.075):
    """Side lines for a run of windows: each opening gets a close second line inside its edges, so subdivision keeps the corners square."""
    q = list(xs)
    for a, b in edges:
        q += [a, a - e, b + e, b]
    return sorted(set(round(v, 4) for v in q), reverse=True)


def wheelset(g, x, y, r, w=.22):
    """What stays with the body: dark wells and their lips. The wheels are their own meshes and turn (modules/vehicles.py)."""
    for sg in (1, -1):
        m = T(x, sg * y, r) @ Rx(90 * sg)
        g.lathe([(r + .075, .004), (r + .075, .30), (.0001, .30)], M("trim_black"), 40, m)
        g.tube([(x + (r + .080) * math.cos(a), sg * (y + .004), r + (r + .080) * math.sin(a)) for a in np.linspace(-.35, math.pi + .35, 34)], .016, M("bumper"), 7)


def bus_wheel(r, w=.22):
    """Steel disc wheel on its hub, outer face towards -Y, centred on its axle."""
    g = Geo()
    m = T(0, -.0, 0) @ Rx(90)
    g.lathe([(r * .62, -.010), (r * .70, -.022), (r * .93, -.020), (r, .006), (r, w), (r * .6, w)], M("tyre"), 56, m @ S(1, 1, -1))
    g.lathe([(r * .62, -.008), (r * .58, .020), (r * .50, .045), (r * .34, .030), (r * .24, -.010), (r * .10, -.022), (.0001, -.024)], M("hubcap"), 40, m @ S(1, 1, -1))
    for q in range(8):
        a = q * math.pi / 4
        g.lathe([(.016, 0), (.014, -.018), (.0001, -.020)], M("steel_dark"), 8, m @ S(1, 1, -1) @ T(r * .40 * math.cos(a), r * .40 * math.sin(a), .034))
        for q2 in (.52, .555):
            g.lathe([(.011, .0), (.0001, .001)], M("trim_black"), 7, m @ S(1, 1, -1) @ T(r * q2 * math.cos(a + .39), r * q2 * math.sin(a + .39), .040))      # hand holes: they show that it turns
    return g.mesh(f"bus_wheel_{round(r * 1000)}_{round(w * 100)}", 34)


WHEELS = {"MINIBUS": (.355, 1.018, ((2.02, .22), (-1.86, .22))), "DECKER": (.49, 1.238, ((2.95, .28), (-2.72, .50), (-3.92, .28)))}      # radius, outer face, (axle x, width)


def lens(g, B, y, z, w, h, m, out=.0, chambers=1):
    """Lamp chamber: black bezel, faceted lens standing proud of it."""
    g.box((y, z, out + .004), (w + .020, h + .020, .022), M("trim_black"), B, bev=.007)
    for i in range(chambers):
        ww = w / chambers
        g.box((y - w / 2 + (i + .5) * ww, z, out + .016), (ww - .008, h - .004, .020), M(m), B, bev=.007)


def minibus():
    """公共小巴: Toyota Coaster shell, cream over a red roof, dull with kerb spray."""
    g = Geo()
    L = 3.18
    front = lambda z: L - .62 * max(0, (z - 1.10) / 1.5) ** 1.5 - .05 * max(0, (.7 - z) / .4) ** 2
    rear = lambda z: -L + .10 * max(0, (z - 1.2) / 1.4) ** 1.6
    half = lambda z: ip(z, [.34, .42, .60, 1.15, 1.45, 2.10, 2.28, 2.42], [.955, .995, 1.018, 1.030, 1.026, .965, .930, .845])
    lights = ((2.08, 1.30), (1.22, .52), (.44, -.26), (-.34, -1.04), (-1.12, -1.82), (-1.90, -2.62))
    zs = [.34, .38, .46, .54, .62, .72, .84, .96, 1.18, 1.36, 1.42, 1.485, 1.75, 2.015, 2.08, 2.14, 2.22, 2.32, 2.42]
    c = Coach(front, rear, half, tight(lights, (2.44, 2.28, 1.80, 1.62, -1.5, -2.10, -2.24, -2.76)), zs, .17, (.16, .035), 10, 3)
    c.window(0, 11, 1.42, 2.14, True, True)                   # wrap-round windscreen
    for a, b in lights:
        c.window(c.side(a), c.side(b), 1.42, 2.08)
    n = c.n
    c.window(n - 1 - 7, n - 1, 1.42, 2.08, True, True); c.window(n - 1 - 10, n - 1 - 8, 1.42, 2.08)      # big rear light, a quarter light each side of it
    rule = lambda p: 1 if p[2] > 2.14 else 0           # the painted roof comes down to the window line
    c.build(g, (rule, ("bus_cream", "bus_red")), "bus_glass", .017, ([(.12, .085), (.30, .150), (.58, .185), (.82, .196), (1.0, .200)], (-2.3, 1.9)), arches=(((2.02, .355), .455), ((-1.86, .355), .455)))
    cr, rd, bk, ch, al = M("bus_cream"), M("bus_red"), M("trim_black"), M("chrome"), M("alu")
    # drip rail, waist strip, door seams, sliding-door track
    for sg in (1, -1):
        g.tube([(x, sg * (half(2.23) + .012), 2.235) for x in np.linspace(-2.95, 2.30, 24)], .012, rd, 6)
        g.tube([(x, sg * (half(1.20) + .003), 1.20) for x in np.linspace(-3.0, 2.85, 24)], .009, rd, 6)
        for x in ((1.26, .48) if sg > 0 else (2.04,)):
            g.tube([(x, sg * (half(z) + .001), z) for z in np.linspace(.50, 2.20, 16)], .0045, bk, 5)
        g.box((-.5, sg * (half(1.28) + .003), 1.285), (2.4, .010, .022), al, bev=.002) if sg > 0 else None
        for x in np.arange(-2.6, 2.2, .8):                    # rivets and jacking marks along the skirt
            g.lathe([(.010, 0), (.0001, .004)], al, 8, T(x, sg * (half(.55) + .001), .55) @ Rx(-90 * sg))
        # door mirrors on long arms
        g.tube([(2.45, sg * .98, 2.05), (2.72, sg * 1.14, 2.02), (2.78, sg * 1.20, 1.86)], .013, bk, 8); g.box((2.78, sg * 1.21, 1.70), (.075, .17, .30), bk, bev=.030); g.box((2.741, sg * 1.21, 1.70), (.004, .145, .27), M("mirror"), bev=.001)
        g.box((-3.0, sg * .90, .26), (.012, .30, .30), bk, bev=.004)
    wheelset(g, 2.02, 1.018, .355); wheelset(g, -1.86, 1.018, .355)
    g.box((0, 0, .36), (5.9, 1.86, .10), bk)
    # rear: tailgate seams, box over the roof line, script, clusters, plate recess, bumper
    B = frame(Vector((-L, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    R = lambda y, z: -(rear(z) + L) - .035 * (y / 1.0) ** 2   # skin offset along B's +Z
    seam = lambda pts: g.tube([(y, z, R(y, z) + .001) for y, z in pts], .0050, bk, 5, M=B)
    seam([(-.76, z) for z in np.linspace(.70, 2.18, 14)]); seam([(.76, z) for z in np.linspace(.70, 2.18, 14)]); seam([(y, .70) for y in np.linspace(-.76, .76, 14)]); seam([(-.05, z) for z in np.linspace(1.42, 2.08, 9)])
    g.box((-.05, 1.75, R(0, 1.75) - .001), (.060, .68, .012), cr, B, bev=.003)
    on = lambda y, z, o: (y, z, R(y, z) + o)
    g.tube([on(y, 2.168 - .030 * (abs(y) / .86) ** 6, .008) for y in np.linspace(-.86, .86, 25)], .0095, rd, 7, M=B)      # rain gutter across the back, over the rubber it was bedded in
    g.tube([on(y, 2.154 - .030 * (abs(y) / .86) ** 6, .003) for y in np.linspace(-.86, .86, 25)], .0050, bk, 5, M=B)
    g.lathe([(.024, -.004), (.024, .010), (.017, .016), (.0001, .018)], bk, 18, B @ T(*on(.16, 1.372, 0)))      # rear wiper at rest along the foot of the glass: boss, bent arm, blade in its spring frame
    g.tube(rim_curve([on(.16, 1.372, .014), on(.10, 1.400, .026), on(-.06, 1.448, .024), on(-.20, 1.476, .017)], False, 2), .0055, bk, 6, M=B)
    g.tube([on(y, 1.476 - .012 * (y + .20) ** 2, .012) for y in np.linspace(-.50, .10, 9)], .0050, bk, 5, M=B); g.tube([on(y, 1.470 - .012 * (y + .20) ** 2, .002) for y in np.linspace(-.52, .12, 9)], .0032, bk, 4, M=B)
    kick = [[on(y, z, o) for z, o in ((.612, .0015), (.614, .0045), (.664, .0045), (.666, .0015))] for y in np.linspace(-.74, .74, 17)]
    g.grid(kick, al, M=B)                                     # scuffed kick plate over the bumper, riveted on
    for y in np.linspace(-.70, .70, 9):
        g.lathe([(.0070, .0040), (.0055, .0068), (.0001, .0078)], al, 8, B @ T(*on(y, .639, 0)))
    g.box((0, 2.44, -.18), (1.34, .30, .42), rd, B, bev=.10); g.box((0, 2.445, .030), (1.12, .235, .022), bk, B, bev=.03)
    g.quad((-.53, 2.335, .0425), (.53, 2.335, .0425), (.53, 2.555, .0425), (-.53, 2.555, .0425), M("sg_bus_dest"), M=B)
    g.grid([[(y, z, R(y, z) + .0035) for z in (1.235, 1.352)] for y in np.linspace(-.84, .84, 15)], printed("bus_side")[0], M=B, uv=printed("bus_side", [[(i / 14, q) for q in (0, 1)] for i in range(15)])[1])
    for a, b, dz in ((.075, .046, 0), (.027, .046, 0), (.066, .018, .017)):
        g.tube([(a * math.cos(t), 1.085 + b * math.sin(t) + dz, R(0, 1.08) + .008) for t in np.linspace(0, 6.283, 28, endpoint=False)], .0052, ch, 7, closed=True, M=B)
    g.box((0, .90, R(0, .9) - .004), (.66, .27, .016), bk, B, bev=.02); g.box((0, 1.045, R(0, 1.0) + .020), (.50, .035, .05), cr, B, bev=.012)
    g.box((0, 1.022, R(0, 1.0) + .034), (.18, .008, .012), M("lens_white"), B)      # plate lamp
    for sg in (1, -1):
        o = R(.80, .95)
        g.box((sg * .815, .905, o - .012), (.335, .395, .040), bk, B, bev=.030)
        lens(g, B, sg * .815, 1.030, .285, .085, "tail_amber", o + .008)
        lens(g, B, sg * .815, .925, .285, .105, "bus_tail", o + .008, 2); lens(g, B, sg * .74, .815, .135, .080, "bus_tail", o + .008); lens(g, B, sg * .89, .815, .135, .080, "lens_white", o + .008)
        g.box((sg * .55, .455, .046), (.13, .050, .010), M("tail_dark"), B, bev=.004)
    P = []
    for y in np.linspace(-1.03, 1.03, 25):                    # rolled steel bumper, returned round the corners
        e = max(0, (abs(y) - .84) / .19)
        P.append([(y, z, R(y, .5) + o - .16 * e * e) for z, o in ((.335, -.02), (.345, .050), (.40, .078), (.52, .080), (.585, .062), (.60, -.02))])
    v, f = subd(np.array(P), None, 1); g.add(v, f, cr, None, True, B)
    g.cyl((-L - .02, .62, .30), (-L + .3, .62, .30), .030, M("steel_dark"), 14)
    # nose
    F = frame(Vector((L, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.box((0, .92, -.02), (1.30, .16, .05), bk, F, bev=.03); g.box((0, .50, .02), (1.96, .26, .16), cr, F, bev=.06)
    for sg in (1, -1):
        g.box((sg * .72, .90, -.05), (.36, .20, .06), M("head_warm"), F, bev=.04); g.box((sg * .93, .90, -.14), (.08, .19, .10), M("amber_lens"), F, bev=.03)
        g.tube([(sg * .10, 1.40, -.08), (sg * .42, 1.62, -.17), (sg * .66, 1.80, -.30)], .008, bk, 6, M=F)
    g.box((0, 2.44, -.80), (1.30, .30, .40), rd, F, bev=.10); g.quad((-.53, 2.335, -.594), (.53, 2.335, -.594), (.53, 2.555, -.594), (-.53, 2.555, -.594), M("sg_bus_dest"), M=F)
    # roof: air-conditioning pod and vents
    g.box((.35, 0, 2.655), (1.70, 1.10, .17), cr, bev=.06)
    for q in range(9):
        g.box((-.30 + q * .16, 0, 2.744), (.05, .92, .010), bk)
    g.box((-1.55, 0, 2.625), (.55, .60, .07), al, bev=.03)
    # saloon: warm tubes, linings, seats four abreast, grab rails, riders
    g.box((-.3, 0, 2.292), (4.8, 1.30, .014), M("saloon_lining"))
    for y in (-.42, .42):
        g.box((-.35, y, 2.272), (4.2, .075, .020), M("saloon_lamp"), bev=.006)
    g.box((-.2, 0, .82), (5.3, 1.84, .03), M("trim_black"))
    for sg in (1, -1):
        g.box((-.3, sg * .985, 1.12), (5.0, .010, .56), M("saloon_lining"))
        g.tube([(x, sg * .30, 2.14) for x in np.linspace(-2.6, 1.6, 6)], .013, ch, 8)
    r = random.Random(5)
    for i in range(6):
        x = -2.55 + i * .78
        for y in (-.70, -.27, .30, .72):
            seat(g, x, y, .96, .60, .40)
            if r.random() < .66:
                rider(g, x + .12, y, 1.46, i * 7 + int(y * 10), r.choice(("trouser", "jumper", "trouser_b", "pon_dark")))
        if i % 2:
            g.cyl((x + .30, .02, .82), (x + .30, .02, 2.28), .014, ch, 10)
    seat(g, 1.80, .55, .96); rider(g, 1.92, .55, 1.50, 3)
    return g.mesh("minibus", 34)


def decker():
    """KMB low-floor double-decker: champagne body, red roof line, dark glazing over two lit saloons."""
    g = Geo()
    L = 5.60
    front = lambda z: L - .10 * max(0, (z - 1.0) / 3.2) ** 2 - .16 * max(0, (z - 3.7) / .6) ** 2
    rear = lambda z: -L + .05 * max(0, (z - 1.0) / 3.2) ** 2 + .10 * max(0, (z - 3.8) / .5) ** 2
    half = lambda z: ip(z, [.30, .42, .9, 3.75, 4.02, 4.18, 4.28], [1.200, 1.235, 1.250, 1.246, 1.225, 1.165, 1.060])
    pil = [(4.6, 3.42), (3.32, 2.10), (2.00, .78), (.68, -.54), (-.64, -1.86), (-1.96, -3.18), (-3.28, -4.50)]
    zs = [.30, .36, .48, .62, .78, .94, 1.10, 1.18, 1.26, 1.33, 1.70, 1.77, 2.03, 2.10, 2.18, 2.45, 2.72, 2.92, 2.99, 3.32, 3.65, 3.72, 3.80, 3.95, 4.10, 4.20, 4.28]
    c = Coach(front, rear, half, tight(pil, (5.0, 3.75, 2.55, 2.75, 3.15, -2.4, -2.9, -3.7, -4.2, -4.75, -5.2)), zs, .20, (.12, .035), 10, 3)
    c.window(0, 12, 1.26, 2.45, True, True); c.window(0, 12, 2.92, 3.72, True, True)
    for a, b in pil:
        c.window(c.side(a), c.side(b), 1.26, 2.10); c.window(c.side(a), c.side(b), 2.92, 3.72)
    n = c.n
    c.window(n - 1 - 9, n - 1, 2.92, 3.72, True, True); c.window(n - 1 - 7, n - 1, 1.70, 2.10, True, True)
    rule = lambda p: 1 if p[2] > 4.04 or (p[2] < .62) else 0
    c.build(g, (rule, ("dd_silver", "bus_red")), "bus_glass", .018, ([(.10, .055), (.28, .100), (.60, .125), (1.0, .135)], (-4.6, 4.6)), arches=(((2.95, .49), .60), ((-2.72, .49), .60), ((-3.92, .49), .60)))
    bk, rd, si, ch, al = M("trim_black"), M("bus_red"), M("dd_silver"), M("chrome"), M("alu")
    for sg in (1, -1):
        for z in (2.56, 2.84, 1.14):
            g.tube([(x, sg * (half(z) + .002), z) for x in np.linspace(-5.2, 5.0, 20)], .010, rd if z > 1.2 else al, 6)
        g.quad(*[(x, sg * (half(2.70) + .004), z) for x, z in ((-3.6, 2.58), (2.6, 2.58), (2.6, 2.82), (-3.6, 2.82))][::sg], M("goods_lit"), ((0, .2), (3, .2), (3, .32), (0, .32)))
        g.tube([(5.35, sg * 1.16, 2.62), (5.72, sg * 1.24, 2.60), (5.78, sg * 1.29, 2.36)], .017, bk, 8); g.box((5.78, sg * 1.29, 2.10), (.10, .22, .46), bk, bev=.04); g.box((5.727, sg * 1.29, 2.10), (.004, .19, .42), M("mirror"))
    wheelset(g, 2.95, 1.238, .49); wheelset(g, -2.72, 1.238, .49); wheelset(g, -3.92, 1.238, .49)
    g.box((0, 0, .34), (10.8, 2.3, .10), bk)
    B = frame(Vector((-L, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    R = lambda y, z: -(rear(z) + L) - .035 * (y / 1.2) ** 2
    # route number in its glazed box, high under the roof line
    g.box((0, 3.905, R(0, 3.9) + .000), (1.16, .30, .050), bk, B, bev=.03); g.quad((-.50, 3.775, R(0, 3.9) + .0262), (.50, 3.775, R(0, 3.9) + .0262), (.50, 4.035, R(0, 3.9) + .0262), (-.50, 4.035, R(0, 3.9) + .0262), M("sg_dd_dest"), M=B)
    # engine bay: hinged louvred door, vents, seams, notices
    g.box((0, 1.08, R(0, 1.08) - .004), (1.72, .92, .020), rd, B, bev=.03)
    for q in range(13):
        z = .74 + q * .055
        g.box((0, z, R(0, z) + .012), (1.34, .010, .030), bk, B @ T(0, z, 0) @ Rx(-32) @ T(0, -z, 0))
    for y in (-.80, .80):
        for z in (.75, 1.42):
            g.box((y, z, R(y, z) + .016), (.05, .09, .014), al, B, bev=.004)
    for s_ in (-1, 1):                                        # corner intakes
        for q in range(9):
            g.box((s_ * 1.03, 1.70 + q * .05, R(1.0, 1.8) + .002), (.26, .026, .012), bk, B)
    for za, zb in ((2.80, 2.92), (3.72, 3.80), (1.60, 1.70), (2.10, 2.20)):      # black painted window bands right across the tail
        g.grid([[(y, z, R(y, z) + .0045) for z in np.linspace(za, zb, 3)] for y in np.linspace(-1.16, 1.16, 21)], bk, M=B)
    for sg in (1, -1):
        for za, zb in ((2.92, 3.72), (1.70, 2.10)):
            y0, y1 = (1.00, 1.19) if za > 2.5 else (.86, 1.19)
            g.grid([[(sg * y, z, R(y, z) + .0045) for z in np.linspace(za, zb, 5)] for y in np.linspace(y0, y1, 4)], bk, M=B, flip=sg < 0)
    seam = lambda pts: g.tube([(y, z, R(y, z) + .002) for y, z in pts], .0055, bk, 5, M=B)
    seam([(y, 2.52) for y in np.linspace(-1.1, 1.1, 14)]); seam([(y, 1.60) for y in np.linspace(-1.1, 1.1, 14)]); seam([(-.95, z) for z in np.linspace(2.52, 4.1, 12)]); seam([(.95, z) for z in np.linspace(2.52, 4.1, 12)])
    for sg in (1, -1):
        o = R(1.02, 1.1) + .004
        g.box((sg * 1.035, 1.15, o), (.225, .80, .030), bk, B, bev=.05)
        for z, m in ((1.45, "tail_amber"), (1.27, "bus_tail"), (1.09, "bus_tail"), (.89, "lens_white")):
            g.lathe([(.082, 0), (.082, .020), (.074, .030), (.0001, .036)], M(m), 26, B @ T(sg * 1.035, z, o + .010)); g.lathe([(.092, .004), (.092, .022), (.083, .024)], ch, 26, B @ T(sg * 1.035, z, o + .008))
        for z in (4.12, 2.62):
            g.lathe([(.070, 0), (.067, .016), (.0001, .026)], M("bus_tail"), 20, B @ T(sg * 1.06, z, R(1.06, z) + .004))
        g.box((sg * .62, .47, R(.6, .5) + .068), (.16, .05, .012), M("tail_dark"), B, bev=.004); g.box((sg * 1.0, .22, .02), (.46, .30, .012), bk, B, bev=.004)
    g.box((0, .50, R(0, .5) + .01), (2.42, .28, .12), bk, B, bev=.05); g.box((0, .60, R(0, .5) + .072), (2.30, .020, .006), M("lane_yellow"), B)
    g.box((0, .765, R(0, .76) + .030), (.62, .20, .012), bk, B, bev=.01)
    # nose
    F = frame(Vector((L, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.box((0, 2.68, -.03), (1.7, .36, .05), bk, F, bev=.03); g.quad((-.75, 2.53, -.002), (.75, 2.53, -.002), (.75, 2.83, -.002), (-.75, 2.83, -.002), M("sg_dd_dest"), M=F)
    for sg in (1, -1):
        g.box((sg * .86, .84, .0), (.40, .20, .05), M("head_warm"), F, bev=.04); g.tube([(sg * .1, 1.24, .02), (sg * .5, 1.8, .0), (sg * .75, 2.2, -.02)], .011, bk, 6, M=F)
    g.box((-4.35, 0, 4.44), (1.9, 1.7, .16), si, bev=.06)
    # two saloons
    for zf, zc, rows in ((.82, 2.30, 8), (2.60, 3.98, 10)):
        g.box((0, 0, zf), (10.6, 2.40, .04), bk); g.box((0, 0, zc), (10.4, 1.9, .02), M("saloon_lining"))
        for y in (-.62, .62):
            g.box((0, y, zc - .022), (9.6, .09, .022), M("saloon_lamp"), bev=.006)
        for sg in (1, -1):
            g.box((0, sg * 1.20, zf + .22), (10.2, .012, .42), M("saloon_lining"))
        r = random.Random(int(zf * 10))
        for i in range(rows):
            x = -4.9 + i * .92
            for y in (-.92, -.45, .45, .92):
                seat(g, x, y, zf + .34, .66, .42, "seat_red" if zf > 2 else "seat_blue")
                if r.random() < .52:
                    rider(g, x + .12, y, zf + .90, i * 11 + int(y * 10) + int(zf * 100), r.choice(("trouser", "jumper", "trouser_b", "pon_dark", "pon_olive")))
            if i % 2 == 0:
                for y in (-.20, .20):
                    g.cyl((x + .3, y, zf), (x + .3, y, zc), .017, M("rail_yellow"), 10)
    return g.mesh("double_decker", 34)
