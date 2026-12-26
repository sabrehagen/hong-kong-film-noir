"""Toyota Crown Comfort YXS10 (lofted shell, cut arches, glazed greenhouse),
red-roof public light bus, KMB-style double-decker and delivery scooters.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import drive, world as W
from core.geo import Geo, T, Rz, Rx, Ry, S, fcurves, frame, inst
from core.mats import M

AX_F, AX_R, WR = 1.40, -1.385, .312
XF, XR = 2.25, -2.40
ip = np.interp


def zt(x):
    return ip(x, [-2.40, -2.34, -2.20, -1.62, -1.45, .90, 1.02, 1.55, 2.02, 2.18, 2.25], [.875, .935, .962, .990, .960, .950, .966, .930, .874, .836, .768])


def hw(x):
    w = .848 - .030 * max(0, (x - 1.0) / 1.25) ** 2 - .026 * max(0, (-1.2 - x) / 1.2) ** 2
    w += .013 * (math.exp(-((x - AX_F) / .34) ** 2) + math.exp(-((x - AX_R) / .34) ** 2))      # fender swell
    for e, r in ((XF - x, .36), (x - XR, .27)):
        if e < r:
            w -= r * .66 * (1 - math.sqrt(max(0, 1 - ((r - e) / r) ** 2)))
    return w


def section(x):
    """Half cross-section, centre top to sill, dense enough to carry creases."""
    w, z = hw(x), zt(x)
    pts = [(0, z + .042), (w * .30, z + .037), (w * .60, z + .020), (w - .15, z - .001), (w - .085, z - .010), (w - .050, z - .020), (w - .026, z - .038), (w - .014, z - .062)]
    zs = np.linspace(z - .085, .215, 30)
    for q in zs:
        t = (q - .60) / .35
        y = w - .016 * t * t - (.012 if q < .505 else 0) * min(1, (.505 - q) / .02 if q < .505 else 0) - .050 * max(0, (.36 - q) / .15) ** 2
        pts.append((y, q))
    return pts


def side_y(x, z):
    s = section(x)[7:]
    zs = [p[1] for p in s][::-1]
    return float(ip(z, zs, [p[0] for p in s][::-1]))


def wheel():
    g = Geo()
    ty, hc, bk = M("tyre"), M("hubcap"), M("trim_black")
    m = Rx(90)
    prof = [(.205, .072), (.235, .088), (.275, .092), (.298, .084), (.308, .070), (.312, .035), (.3125, .012), (.3125, -.012), (.312, -.035), (.308, -.070), (.298, -.084), (.275, -.092), (.235, -.088), (.205, -.072)]
    g.lathe(prof, ty, 56, m)
    for i in range(56):                                      # tread sipes
        a = 2 * math.pi * i / 56
        g.box((0, 0, 0), (.004, .15, .010), bk, Ry(math.degrees(a)) @ T(0, 0, .3095))
    # 15 inch steel cover: rolled lip, deep dish, raised hub with ten pressed vents
    g.lathe([(.208, .068), (.207, .082), (.200, .087), (.191, .082), (.182, .062), (.160, .044), (.132, .038), (.108, .042), (.086, .056), (.066, .072), (.050, .078), (.0001, .080)], hc, 64, Rx(90))
    for i in range(10):
        g.box((0, 0, 0), (.020, .007, .034), bk, Ry(36 * i) @ T(0, -.0405, .146) @ Rx(-6), bev=.004)
    g.lathe([(.034, .078), (.032, .088), (.020, .092), (.0001, .093)], hc, 24, Rx(90)); g.tube([(.171 * math.cos(a), -.056, .171 * math.sin(a)) for a in np.linspace(0, 6.283, 48, endpoint=False)], .0022, M("chrome"), 5, closed=True)
    g.lathe([(.205, .05), (.205, -.07), (.10, -.07)], bk, 32, Rx(90))
    return g.mesh("wheel_crown", 32)


def ellipse_tube(g, cx, cz, a, b, r, m, M_):
    g.tube([(cx + a * math.cos(t), 0, cz + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], r, m, 6, closed=True, M=M_)


def greenhouse(g):
    """Cabin as one rounded shell: stacked rounded-rectangle outlines whose columns
    follow the pillars, so every window edge is a clean grid line and the glass is
    properly curved round the corners. Returns nothing; adds shell, glass, trims."""
    sil, bk, chrome, glass = M("taxi_silver"), M("trim_black"), M("chrome"), M("car_glass")
    nf, nc, ns = 14, 5, 56                                    # columns: half screen, corner, side
    side = np.linspace(0, 1, ns + 1)
    snap = (.030, .462, .498, .845, .868, .962)               # A, B, C pillar lines as fractions of the side
    for q in snap:
        side[int(np.abs(side - q).argmin())] = q

    def outline(v):
        e = v ** 1.15                                         # slight barrel in the pillars
        xf, xr = 1.045 + (.435 - 1.045) * e, -1.70 + (-1.255 + 1.70) * e
        b, rc = .812 + (.622 - .812) * e + .012 * math.sin(math.pi * v), .115 + .045 * v
        z = .955 + .478 * v
        bow, P = .055, []
        for t in np.linspace(0, 1, nf + 1)[:-1]:              # screen, centre to corner (left half, +y)
            y = t * (b - rc)
            P.append((xf + bow * (1 - (y / b) ** 2), y))
        x0 = xf + bow * (1 - ((b - rc) / b) ** 2)
        for t in np.linspace(0, 1, nc + 1)[:-1]:
            a = t * math.pi / 2
            P.append((x0 - rc + rc * math.cos(a), b - rc + rc * math.sin(a)))
        xs0, xs1 = x0 - rc, xr + rc
        for t in side[:-1]:
            P.append((xs0 + (xs1 - xs0) * t, b + .010 * math.sin(math.pi * t)))
        for t in np.linspace(0, 1, nc + 1)[:-1]:
            a = t * math.pi / 2
            P.append((xs1 - rc * math.sin(a), b - rc + rc * math.cos(a)))
        for t in np.linspace(1, 0, nf + 1):
            y = t * (b - rc)
            P.append((xs1 - rc - .040 * (1 - (y / b) ** 2) + .040 * (1 - ((b - rc) / b) ** 2), y))
        return [(x, y, z) for x, y in P]
    vs = np.unique(np.round(np.r_[np.linspace(0, .075, 3), np.linspace(.075, .885, 12), np.linspace(.885, 1, 4)], 5))
    half = np.array([outline(v) for v in vs]).transpose(1, 0, 2)          # [column][level]
    v0, v1 = int(np.abs(vs - .075).argmin()), int(np.abs(vs - .885).argmin())
    c0 = nf + nc
    col = lambda q: c0 + int(np.abs(side - q).argmin())
    n = len(half)
    WIN = [(0, nf + 2)] + [(col(a), col(b)) for a, b in ((.030, .462), (.498, .845), (.868, .962))] + [(n - 1 - nf - 2, n - 1)]
    is_glass = np.zeros((n - 1, len(vs) - 1), bool)
    for a, b in WIN:
        is_glass[a:b, v0:v1] = True
    ctr = np.array((-.33, 0, 0))
    for sg in (1, -1):
        P = half.copy()
        P[..., 1] *= sg
        g.grid(P, sil, mask=~is_glass, flip=sg > 0)
        d = P - ctr
        d[..., 2] = 0
        d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-6)
        g.grid(P - d * .007, glass, mask=is_glass, flip=sg > 0)
        for k, (a, b) in enumerate(WIN):                      # rubber then thin bright trim round each light
            ends = (k == 0, k == len(WIN) - 1)
            path = [P[c, v0] for c in range(a, b + 1)] + ([] if ends[1] else [P[b, q] for q in range(v0 + 1, v1 + 1)]) + [P[c, v1] for c in range(b - (0 if ends[1] else 1), a - 1, -1)]
            if not ends[0] and not ends[1]:
                path += [P[a, q] for q in range(v1 - 1, v0 - 1, -1)]
            if ends[1]:
                path = [P[c, v0] for c in range(b, a - 1, -1)] + [P[a, q] for q in range(v0 + 1, v1 + 1)] + [P[c, v1] for c in range(a + 1, b + 1)]
            O = np.array([d[int(np.argmin(np.abs(half - np.array((p[0], abs(p[1]), p[2]))).sum(2)) // half.shape[1]), 0] for p in path])
            g.tube(np.array(path) - O * .002, .0085, bk, 6); g.tube(np.array(path) + O * .0045, .0042, chrome, 6)
        # roof: the top outline drawn inwards to a crowned centre line
        ring, cl = P[:, -1], np.array([(np.clip(p[0], -.98, .22), 0, 0) for p in P[:, -1]])
        rows = []
        for t in np.linspace(0, 1, 13):
            q = ring * (1 - t) + (cl + np.array((0, 0, ring[0, 2]))) * t
            q[:, 2] = ring[:, 2] + .064 * math.sin(t * math.pi / 2) ** .62
            rows.append(q)
        g.grid(np.array(rows).transpose(1, 0, 2), sil, flip=sg > 0)
        g.tube(P[nf + 2:n - nf - 2, -1] + d[nf + 2:n - nf - 2, -1] * .006 + np.array((0, 0, .004)), .0075, chrome, 6)      # drip rail
        g.tube([p + d[i, 0] * .006 for i, p in enumerate(P[:, 0])], .0060, chrome, 6)                                      # belt moulding
        for v in np.linspace(.20, .84, 9):                    # rear screen heater lines
            lv = int(np.abs(vs - (.075 + .81 * v)).argmin())
            g.tube(P[n - 1 - nf:n, lv] - d[n - 1 - nf:n, lv] * .012, .0007, M("seat_dark"), 4)


def taxi_body():
    g = Geo()
    red, bk, chrome, bump = M("taxi_red"), M("trim_black"), M("chrome"), M("bumper")
    xs = np.unique(np.round(np.r_[np.linspace(XR, -2.2, 9), np.linspace(-2.2, 2.0, 170), np.linspace(2.0, XF, 11)], 4))
    half = np.array([[(x, y, z) for y, z in section(x)] for x in xs])
    R_arch = .350
    for sg in (1, -1):
        P = half.copy()
        P[..., 1] *= sg
        mask = np.ones((P.shape[0] - 1, P.shape[1] - 1), bool)
        for ax in (AX_F, AX_R):
            c = np.array((ax, .315))
            d = P[:, 7:, [0, 2]] - c
            r = np.linalg.norm(d, axis=2)
            rim = (r > R_arch * .90) & (r < R_arch * 1.055)
            sc = np.where(rim, R_arch / np.maximum(r, 1e-6), 1)
            P[:, 7:, 0] = c[0] + d[..., 0] * sc
            P[:, 7:, 2] = np.where(rim, c[1] + d[..., 1] * sc, P[:, 7:, 2])
            r2 = np.linalg.norm(P[..., [0, 2]] - c, axis=2)
            ctr = (r2[:-1, :-1] + r2[1:, :-1] + r2[1:, 1:] + r2[:-1, 1:]) / 4
            col = np.arange(P.shape[1] - 1)[None] >= 7
            mask &= ~((ctr < R_arch - .003) & col)
        q = (P[:-1, :-1] + P[1:, 1:]) / 2                     # open the deck under the cabin: seats and dash show, not a red table
        mask &= ~((q[..., 0] > -1.62) & (q[..., 0] < .97) & (np.abs(q[..., 1]) < .77) & (q[..., 2] > .90))
        g.grid(P, red, mask=mask, flip=sg > 0)
        # arch lips and dark wells
        for ax in (AX_F, AX_R):
            pts = []
            for a in np.linspace(-14, 194, 40):
                x, z = ax + R_arch * math.cos(math.radians(a)), .315 + R_arch * math.sin(math.radians(a))
                pts.append((x, sg * (side_y(x, max(z, .22)) + .001), z))
            g.tube(pts, .0085, red, 6)
            g.lathe([(.345, 0), (.345, .32), (.0001, .32)], bk, 28, T(ax, sg * .845, .315) @ Rx(90 * sg))
    for i, fl in ((0, True), (-1, False)):                   # end caps
        s = half[i]
        prof = [tuple(p) for p in s] + [(p[0], -p[1], p[2]) for p in s[::-1]]
        n = len(prof)
        K = np.array([[prof[j], prof[n - 1 - j]] for j in range(n // 2)])
        g.grid(K, red, flip=not fl)
    g.box((0, 0, .245), (4.1, 1.45, .10), bk)
    # shut lines, waist line, mouldings, handles
    def line(pts, r=.0036, m=bk):
        for sg in (1, -1):
            g.tube([(x, sg * (side_y(x, z) - .0008), z) for x, z in pts], r, m, 5)
    zz = lambda a, b, n=14: np.linspace(a, b, n)
    line([(.93 - .02 * (z > .8), z) for z in zz(.90, .25)])
    line([(-.115, z) for z in zz(.90, .25)])
    line([(-1.02, z) for z in zz(.90, .655, 8)] + [(AX_R + .375 * math.cos(math.radians(a)), .315 + .375 * math.sin(math.radians(a))) for a in np.linspace(62, 6, 9)])
    line([(x, .262) for x in np.linspace(-.98, .93, 20)])
    for x0, x1 in ((-.99, -.135), (-.095, .905), (.96, 1.02), (1.79, 2.13), (-2.20, -1.77)):
        for sg in (1, -1):
            n = 10
            Q = [[(x, sg * (side_y(x, .50) + d), .50 + h) for h, d in ((-.026, .001), (-.022, .011), (.022, .011), (.026, .001))] for x in np.linspace(x0, x1, n)]
            g.grid(Q, bk, flip=sg < 0)
            g.tube([(x, sg * (side_y(x, .50) + .012), .50) for x in np.linspace(x0, x1, n)], .0035, chrome, 5)
    for xh in (.02, -.90):
        for sg in (1, -1):
            y = sg * side_y(xh, .80)
            g.box((xh, y, .80), (.135, .012, .040), bk, bev=.004)
            g.box((xh, y + sg * .014, .806), (.120, .016, .020), chrome, bev=.005)
    # bonnet / boot shut lines
    for sg in (1, -1):
        g.tube([(x, sg * (hw(x) - .135), zt(x) + .0005) for x in np.linspace(.98, 2.16, 16)], .003, bk, 5)
        g.tube([(x, sg * (hw(x) - .115), zt(x) - .0005) for x in np.linspace(-1.70, -2.32, 10)], .003, bk, 5)
    greenhouse(g)
    # TAXI roof box with faces front and rear
    g.box((-.24, 0, 1.547), (.10, .30, .022), bk, bev=.006)
    poly = [(-.215, 0), (.215, 0), (.185, .125), (-.185, .125)]
    Mr = frame(Vector((-.24 + .045, 0, 1.558)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.prism(poly, .09, M("food_white"), Mr @ T(0, 0, -.09))
    for sx, a in ((1, 1), (-1, -1)):
        x = -.24 + sx * .0465
        q = [(-.215, 0), (.215, 0), (.185, .125), (-.185, .125)]
        g.add([(x, a * p[0], 1.558 + p[1]) for p in q], [(0, 1, 2, 3)], M("sg_taxi_roof"), [[(.0, 0), (1, 0), (.93, 1), (.07, 1)]])
    # --- nose ------------------------------------------------------------------
    xf = XF
    F = frame(Vector((xf, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))   # (y, z, out)
    g.box((0, .690, .012), (1.56, .185, .05), bk, F, bev=.01)
    g.box((0, .690, .036), (.66, .165, .02), chrome, F, bev=.008)
    g.box((0, .690, .044), (.62, .130, .02), bk, F, bev=.004)
    for i in range(17):
        g.box(((i - 8) * .0364, .690, .055), (.0095, .128, .014), chrome, F)
    for z in (.660, .720):
        g.box((0, z, .056), (.61, .005, .014), chrome, F)
    for a, b in ((.044, .030), (.017, .030), (.040, .012)):
        ellipse_tube(g, 0, 0, a, b, .0038, chrome, F @ T(0, .694 + (.012 if b == .012 else 0), .068) @ Rx(90))
    for sg in (1, -1):
        c = sg * .545
        g.box((c, .690, .030), (.424, .188, .05), chrome, F, bev=.014)
        g.box((c, .690, .048), (.396, .160, .024), M("head_lamp"), F, bev=.012)
        g.box((c, .690, .068), (.404, .168, .008), M("lamp_glass"), F, bev=.004)
        g.box((sg * .782, .690, -.050), (.070, .150, .15), chrome, F, bev=.018); g.box((sg * .787, .690, -.040), (.066, .120, .145), M("tail_amber"), F, bev=.018)
    # --- tail --------------------------------------------------------------------
    B = frame(Vector((XR, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))  # (-y, z, out)
    g.box((0, .715, .008), (1.54, .215, .04), bk, B, bev=.012)
    for sg in (1, -1):
        g.box((sg * .532, .717, .022), (.500, .205, .030), chrome, B, bev=.010)
        for q, xc in enumerate((.3735, .5365, .6950)):
            g.box((sg * xc, .717, .034), (.146, .186, .012), bk, B, bev=.004)
            g.box((sg * xc, .765, .039), (.130, .076, .014), M("tail_amber" if q == 2 else "tail_lens"), B, bev=.008)
            g.box((sg * xc, .669, .039), (.130, .080, .014), M("tail_lens"), B, bev=.008)
        g.box((sg * .800, .715, -.055), (.028, .185, .13), M("tail_lens"), B, bev=.01)
    g.box((0, .718, .030), (.560, .205, .030), chrome, B, bev=.010)
    g.box((0, .715, .040), (.520, .180, .024), bk, B, bev=.006)
    g.box((0, .814, .052), (.30, .014, .020), chrome, B, bev=.004)
    for a, b in ((.042, .028), (.016, .028), (.038, .011)):
        ellipse_tube(g, 0, 0, a, b, .0034, chrome, B @ T(0, .862 + (.011 if b == .011 else 0), .012) @ Rx(90))
    g.box((-.13, .862, .013), (.02, .02, .016), chrome, B, bev=.006)
    for s, c, w, h, z in (("taxi_toyota", -.555, .26, .05, .862), ("taxi_crown", .50, .36, .043, .855), ("taxi_yxs", .60, .18, .05, .595)):
        g.quad((c - w / 2, z - h / 2, .046 if s == "taxi_yxs" else .010), (c + w / 2, z - h / 2, .046 if s == "taxi_yxs" else .010), (c + w / 2, z + h / 2, .046 if s == "taxi_yxs" else .010), (c - w / 2, z + h / 2, .046 if s == "taxi_yxs" else .010), M("sg_" + s), M=B)
    # --- bumpers: black upper, crimson valance -----------------------------------------
    for fr, sx, x0 in ((F, 1, XF), (B, -1, XR)):
        prof = [(-.10, .585), (.045, .585), (.082, .570), (.090, .545), (.090, .455), (.082, .440), (.070, .435), (.062, .300), (.030, .235), (-.10, .225)]
        n = 33
        P = []
        for i in range(n):
            t = -1 + 2 * i / (n - 1)
            y = t * .845
            k = 1 - abs(t)
            back = .30 * max(0, 1 - k / .16) ** 2 * 1.0 + .018 * t * t
            P.append([(y, z, o - back) for o, z in prof])
        P = np.array(P)
        g.grid(P[:, :6], bump, M=fr)
        g.grid(P[:, 5:], red, M=fr)
        g.box((0, .512, .094), (1.36, .012, .008), chrome, fr)
    g.quad((-.70, .245, .078), (-.44, .245, .078), (-.44, .435, .084), (-.70, .435, .084), M("sg_taxi_seats"), M=F)
    g.quad((-.66, .315, .085), (-.36, .315, .085), (-.36, .520, .096), (-.66, .520, .096), M("sg_taxi_seats"), M=B)
    g.cyl((XR - .02, .50, .235), (XR + .4, .50, .25), .024, M("steel_dark"), 12)
    # --- fender mirrors on chrome stalks, just behind the headlamps ------------------------
    for sg in (1, -1):
        bx, by, bz = 1.60, sg * .735, zt(1.60) - .004
        g.lathe([(.030, 0), (.026, .010), (.010, .016)], chrome, 16, T(bx, by, bz))
        g.tube([(bx, by, bz), (bx + .012, by + sg * .035, bz + .085), (bx + .004, by + sg * .075, bz + .160)], .0085, chrome, 10)
        m = T(bx + .004, by + sg * .085, bz + .205) @ Ry(90)
        g.lathe([(.0001, .062), (.030, .057), (.052, .040), (.064, .014), (.066, 0), (.060, -.004), (.0001, -.004)], chrome, 24, m @ S(1.0, 1.45, 1))
    # decals
    for sg in (1, -1):
        def dec(s, xc, zc, w, h):
            a, b = (xc - w / 2, xc + w / 2) if sg < 0 else (xc + w / 2, xc - w / 2)
            y = lambda x, z: sg * (side_y(x, z) + .0022)
            n = 6
            rows = [[(a + (b - a) * i / n, y(a + (b - a) * i / n, z), z) for z in np.linspace(zc - h / 2, zc + h / 2, n + 1)] for i in range(n + 1)]
            g.grid(rows, M("sg_" + s), uv=[[(i / n, j / n) for j in range(n + 1)] for i in range(n + 1)])
        dec("taxi_door", -.560, .715, .31, .325)
        dec("taxi_fare", .405, .690, .500, .290)
        dec("taxi_seats", 1.045, .660, .200, .150)
    # --- cabin ----------------------------------------------------------------------------
    sd = M("seat_dark")
    g.box((-.95, 0, .62), (.55, 1.32, .30), sd, bev=.06); g.box((-1.26, 0, .92), (.16, 1.32, .52), sd, Ry(0), bev=.05)
    g.box((.86, 0, .85), (.40, 1.50, .20), sd, bev=.05)
    g.box((-1.50, 0, .88), (.34, 1.44, .08), sd, bev=.02)
    for sg in (1, -1):
        g.box((-.35, sg * .735, .74), (2.3, .05, .40), sd, bev=.02)
    for y in (.36, -.36):
        g.box((.20, y, .62), (.50, .50, .26), sd, bev=.06); g.box((-.08, y, .93), (.13, .50, .58), sd, T(-.08, 0, .9) @ Ry(-9) @ T(.08, 0, -.9), bev=.05)
        g.box((-.13, y, 1.27), (.08, .26, .15), sd, bev=.03)
    g.tube([(.56 + .07 * math.sin(a), -.36 + .18 * math.cos(a), .93 + .16 * math.sin(a)) for a in np.linspace(0, 6.283, 24, endpoint=False)], .012, sd, 6, closed=True)
    # driver: head and shoulders only
    g.lathe([(.0001, .30), (.06, .29), (.085, .24), (.092, .17), (.075, .10), (.05, .04), (.05, 0)], M("hair"), 16, T(.10, -.36, 1.05))
    g.lathe([(.055, .40), (.16, .34), (.215, .22), (.20, 0)], M("trouser"), 16, T(.06, -.36, .70) @ S(.62, 1, 1))
    # FOR HIRE flag low in the nearside screen corner
    m = frame(Vector((.835, .47, 1.035)), Vector((0, 1, 0)), Vector((-.35, 0, .936)), Vector((.936, 0, .35)))
    g.box((0, 0, 0), (.250, .180, .016), bk, m, bev=.004)
    g.quad((-.118, -.082, .010), (.118, -.082, .010), (.118, .082, .010), (-.118, .082, .010), M("sg_taxi_hire"), M=m)
    for y0 in (-.42, .12):                                   # wipers
        P = []
        for dy, z in ((0, .966), (.12, 1.020), (.25, 1.056), (.44, 1.070)):      # laid on the curved screen, outside the glass
            v = (z - .955) / .478
            P.append((1.045 - .61 * v ** 1.15 + .055 * (1 - ((y0 + dy) / .78) ** 2) + .012, y0 + dy, z))
        g.tube(P, .005, sd, 5)
    g.tube([(-1.75, .60, .975), (-1.95, .62, 1.670)], .0022, chrome, 5)
    for a in g.v:                                            # plan-view sweep: nose and tail curve back to the corners, lamps, bumper and all
        for x0, x1, k in ((1.71, XF, .155), (-1.76, XR, .085)):
            t = np.clip((a[:, 0] - x0) / (x1 - x0), 0, 1)
            a[:, 0] -= math.copysign(k, x1) * t * t * (3 - 2 * t) * (np.abs(a[:, 1]) / .80) ** 2.4
    return g.mesh("taxi_crown_body", 32)


def plate(name, w, h):
    g = Geo()
    g.box((0, 0, -.004), (w, h, .008), M("trim_black"), bev=.002)
    g.quad((-w / 2, -h / 2, .0015), (w / 2, -h / 2, .0015), (w / 2, h / 2, .0015), (-w / 2, h / 2, .0015), M("sg_plate_" + name))
    return g.mesh("plate_" + name)


def minibus():
    g = Geo()
    cr, rd, gl, bk, ch = M("bus_cream"), M("bus_red"), M("bus_glass"), M("trim_black"), M("chrome")
    def sec(x, inset=0):
        pts = []
        for y, z in ((.0, 2.66), (.5, 2.65), (.78, 2.60), (.93, 2.50), (.985, 2.36), (1.0, 2.24), (1.015, 1.9), (1.03, 1.35), (1.03, .9), (1.01, .55), (.97, .36)):
            pts.append((y, z))
        return pts
    xs = np.r_[np.linspace(-3.2, -3.0, 6), np.linspace(-2.8, 2.6, 30), np.linspace(2.75, 3.2, 8)]
    for sg in (1, -1):
        P = []
        for x in xs:
            e = min(x + 3.2, .22)
            k = 1 - .055 * (1 - math.sqrt(max(0, 1 - ((.22 - e) / .22) ** 2)))
            fz = max(0, (x - 2.6) / .6)
            P.append([(x, sg * y * k * (1 - .05 * fz ** 2), z if z < 1 else 1 + (z - 1) * (1 - .10 * fz ** 2) * (1 - .015 * (1 - e / .22))) for y, z in sec(x)])
        P = np.array(P)
        g.grid(P[:, :6], rd, flip=sg > 0)
        g.grid(P[:, 5:], cr, flip=sg > 0)
    for i in (0, -1):
        s = P[i]
        Q = np.array([[p, (p[0], -p[1], p[2])] for p in s])
        g.grid(Q[:6], rd, flip=(i == 0) != (sg > 0)); g.grid(Q[5:], cr, flip=(i == 0) != (sg > 0))
    for sg in (1, -1):                                       # side glazing
        for k in range(6):
            x = -2.55 + k * .86
            g.box((x, sg * 1.012, 1.79), (.80, .03, .76), bk, bev=.03); g.box((x, sg * 1.022, 1.79), (.74, .03, .70), gl, bev=.03)
        g.box((0, sg * 1.036, 1.16), (5.6, .012, .035), rd)
        for ax in (2.05, -1.85):
            g.lathe([(.36, 0), (.36, .3), (.001, .3)], bk, 24, T(ax, sg * 1.035, .36) @ Rx(90 * sg))
    B = frame(Vector((-3.2, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    # rear face: three windows, dest box, lamps, plate, lettering
    g.box((0, 1.82, .006), (.78, .74, .03), bk, B, bev=.04); g.box((0, 1.82, .014), (.70, .66, .03), gl, B, bev=.04)
    for sg in (1, -1):
        g.box((sg * .70, 1.82, .004), (.42, .74, .03), bk, B, bev=.04); g.box((sg * .70, 1.82, .012), (.36, .66, .03), gl, B, bev=.04)
        g.box((sg * .77, .93, .02), (.36, .24, .05), ch, B, bev=.02)
        g.box((sg * .84, .98, .036), (.16, .10, .05), M("tail_amber"), B, bev=.012); g.box((sg * .69, .93, .036), (.13, .19, .05), M("tail_lens"), B, bev=.012)
        g.box((sg * .84, .87, .036), (.16, .09, .05), M("tail_lens"), B, bev=.012)
    g.box((0, 2.42, .02), (1.20, .30, .10), bk, B, bev=.03)
    g.quad((-.53, 2.29, .072), (.53, 2.29, .072), (.53, 2.55, .072), (-.53, 2.55, .072), M("sg_bus_dest"), M=B)
    g.quad((-.86, 1.27, .008), (.86, 1.27, .008), (.86, 1.39, .008), (-.86, 1.39, .008), M("sg_bus_side"), M=B)
    ellipse_tube(g, 0, 0, .075, .05, .007, ch, B @ T(0, 1.13, .02) @ Rx(90)); ellipse_tube(g, 0, 0, .028, .05, .006, ch, B @ T(0, 1.13, .02) @ Rx(90))
    g.box((0, .93, .010), (.44, .24, .03), bk, B, bev=.02)
    g.box((0, .50, .05), (2.0, .22, .16), cr, B, bev=.05); g.box((0, .50, .134), (1.7, .06, .01), rd, B)
    g.box((0, .70, .004), (1.9, .02, .02), bk, B)
    # nose
    F = frame(Vector((3.18, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    g.box((0, 1.72, .0), (1.80, .80, .05), gl, F, bev=.05); g.box((0, .5, .05), (2.0, .24, .16), cr, F, bev=.05)
    for sg in (1, -1):
        g.box((sg * .72, .86, .03), (.30, .20, .05), M("head_warm"), F, bev=.03)
    for i in range(7):                                       # riders in silhouette
        x = -2.4 + i * .72
        for y in (-.55, .5):
            g.lathe([(.0001, .26), (.07, .23), (.095, .14), (.07, .02), (.17, -.08), (.21, -.30)], M("trouser"), 12, T(x, y, 1.55))
    me = g.mesh("minibus", 34)
    return me


def decker():
    g = Geo()
    si, rd, gl, bk = M("dd_silver"), M("bus_red"), M("bus_glass"), M("trim_black")
    g.box((0, 0, 2.30), (11.2, 2.50, 4.0), si, bev=.16)
    g.box((0, 0, 4.12), (10.9, 2.44, .42), rd, bev=.14)
    for sg in (1, -1):
        for z, h in ((1.62, .92), (3.40, .84)):
            g.box((0, sg * 1.245, z), (10.4, .04, h), gl, bev=.03)
            for i in range(8):
                g.box((-4.6 + i * 1.32, sg * 1.27, z), (.07, .02, h), bk)
        for ax in (3.3, -3.0):
            g.lathe([(.5, 0), (.5, .3), (.001, .3)], bk, 24, T(ax, sg * 1.256, .5) @ Rx(90 * sg))
    B = frame(Vector((-5.6, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    g.box((0, 3.42, .01), (2.16, .92, .04), gl, B, bev=.08); g.box((0, 2.16, .01), (2.16, .60, .04), bk, B, bev=.08)
    g.box((.0, 3.18, .04), (1.10, .40, .04), bk, B, bev=.02)
    g.quad((-.52, 3.0, .064), (.52, 3.0, .064), (.52, 3.36, .064), (-.52, 3.36, .064), M("sg_dd_dest"), M=B)
    g.box((0, 1.05, .02), (2.3, .9, .04), rd, B, bev=.06)
    for sg in (1, -1):
        for z in (1.05, 1.28):
            g.lathe([(.085, 0), (.080, .03), (.001, .035)], M("tail_lens"), 18, B @ T(sg * 1.03, z, .04))
        g.lathe([(.05, 0), (.045, .02), (.001, .025)], M("tail_lens"), 14, B @ T(sg * 1.05, 4.05, .02))
    g.box((0, .52, .03), (2.45, .30, .08), bk, B, bev=.03)
    return g.mesh("double_decker", 34)


def scooter():
    """Rear-view hero: delivery scooter with crate. +X forward."""
    g = Geo()
    bk, ty, rd, ch = M("black_plastic"), M("tyre"), M("car_dark"), M("chrome")
    for x in (.62, -.60):
        g.lathe([(.14, .045), (.19, .058), (.235, .050), (.255, .022), (.257, 0), (.255, -.022), (.235, -.050), (.19, -.058), (.14, -.045)], ty, 36, T(x, 0, .257) @ Rx(90))
        g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(90)); g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(-90))
    P = []
    for t, (hw_, z0, z1) in zip(np.linspace(0, 1, 7), ((.05, .66, .76), (.12, .58, .80), (.155, .50, .82), (.165, .42, .82), (.16, .36, .80), (.14, .32, .70), (.10, .30, .52))):
        x = -.80 + t * .85
        P.append([(x, hw_ * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)), (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)])
    g.grid(P, rd, closed_v=True, flip=False)
    g.box((-.28, 0, .855), (.70, .28, .09), bk, bev=.04)
    g.box((.17, 0, .33), (.50, .34, .07), bk, bev=.03)
    P = [[(.42 + .12 * t - .05 * math.cos(a) , .20 * math.sin(a) * (1 - .25 * t), .34 + .66 * t) for a in np.linspace(-1.5, 1.5, 12)] for t in np.linspace(0, 1, 8)]
    g.grid(P, rd)
    g.tube([(.62, 0, .26), (.50, 0, .74), (.43, 0, 1.02)], .030, bk, 10)
    g.box((.62, 0, .47), (.30, .13, .05), rd, bev=.02)
    g.box((.50, 0, .98), (.13, .26, .15), rd, bev=.04)
    g.tube([(.36, -.34, 1.02), (.42, -.18, 1.06), (.44, 0, 1.03), (.42, .18, 1.06), (.36, .34, 1.02)], .014, ch, 8)
    for sg in (1, -1):
        g.cyl((.36, sg * .34, 1.02), (.31, sg * .46, .995), .019, bk, 10)
        g.tube([(.42, sg * .24, 1.05), (.42, sg * .30, 1.20), (.42, sg * .36, 1.30)], .006, ch, 6)
        g.lathe([(.055, 0), (.050, .014), (.001, .018)], ch, 18, T(.42, sg * .375, 1.33) @ Ry(90) @ S(1, 1.3, 1))
        g.box((-.72, sg * .125, .66), (.05, .055, .045), M("tail_amber"), bev=.012)
    # tail lamp, plate, mudguard
    g.box((-.80, 0, .70), (.05, .19, .065), M("tail_lens"), bev=.015)
    g.box((-.83, 0, .47), (.012, .20, .34), bk, Ry(0), bev=.004)
    g.cyl((-.95, -.14, .30), (-.35, -.13, .24), .042, M("steel_dark"), 14)
    # rack and lattice crate
    for y in (-.13, .13):
        g.cyl((-.98, y, .90), (-.40, y, .90), .010, ch, 8)
    c, (cx, cz) = M("bin_grey"), (-.76, .915)
    for z in np.linspace(0, .30, 6):
        for sg in (1, -1):
            g.box((cx, sg * .225, cz + z), (.44, .012, .022), c); g.box((cx + sg * .215, 0, cz + z), (.012, .45, .022), c)
    for sg in (1, -1):
        for t in np.linspace(-1, 1, 7):
            g.box((cx + t * .205, sg * .225, cz + .15), (.018, .012, .31), c); g.box((cx + sg * .215, t * .21, cz + .15), (.012, .018, .31), c)
    g.box((cx, 0, cz + .10), (.42, .43, .2), M("bag_black"), bev=.05)
    return g.mesh("scooter", 32)


# ---- traffic ---------------------------------------------------------------------
PLATES = {"KF3627": "kf", "LD7281": "ld", "TX3": "jn", "TX4": "gt", "TX5": "hl", "TX7": "ev", "MINIBUS": "mk", "DECKER": "jf",
          "SCOOTER_0": "vb", "SCOOTER_1": "tr", "SCOOTER_2": "wb", "SCOOTER_3": "ud", "SCOOTER_4": "rc"}
SCOOTERS = ((6.15, 3.60, 0, 3), (7.0, 11.28, 0, 3), (-1.15, 11.30, 0, 6), (20.5, 3.6, 0, 6), (9.5, 11.3, 0, -4))


def bake(o, path, V, still=1e-7):
    """Per-frame linear keys from an (N, 3) array, constant runs collapsed."""
    o.keyframe_insert(path, frame=1)
    for fc in fcurves(o.animation_data):
        if fc.data_path != path:
            continue
        v = np.asarray(V, np.float32)[:, fc.array_index]
        keep = np.ones(len(v), bool)
        keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > still) | (np.abs(v[2:] - v[1:-1]) > still)
        i = np.where(keep)[0]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(i))
        fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32))
        fc.update()


def drive_root(o, name, dz=0.0):
    """Key an object along a core.drive track."""
    t = drive.track(name)
    o.rotation_mode = "XYZ"
    bake(o, "location", np.stack([t["x"], t["y"], drive.road_level(t["y"]) + dz], 1))
    bake(o, "rotation_euler", np.stack([np.zeros(W.FRAMES), np.zeros(W.FRAMES), t["h"]], 1))
    return t


def build(coll):
    body, wh = taxi_body(), wheel()
    pl = {(v, e): plate(f"{v}_{e}", *((.24, .19) if v in ("vb", "tr", "wb", "ud", "rc") else (.36, .215))) for v in PLATES.values() for e in ("f", "r")}

    def child(me, name, root, m):
        o = inst(me, name, coll, Matrix())
        o.parent = root
        o.matrix_basis = m
        return o
    for nm in drive.CARS:
        root = bpy.data.objects.new(f"TAXI_{nm}", None)
        coll.objects.link(root)
        child(body, f"TAXI_{nm}_body", root, Matrix())
        t = drive_root(root, nm)
        for ax in (AX_F, AX_R):
            for sg in (1, -1):
                o = child(wh, f"TAXI_{nm}_wheel{'F' if ax > 0 else 'R'}{'L' if sg > 0 else 'R'}", root, T(ax, sg * .735, WR))
                o.rotation_mode = "XYZ"                      # Rz(steer) after Ry(spin)
                sp = t["travel"] / WR * (1 if sg < 0 else -1)
                bake(o, "rotation_euler", np.stack([np.zeros(len(sp)), sp, (t["steer"] if ax > 0 else 0 * sp) + (0 if sg < 0 else math.pi)], 1))
        child(pl[PLATES[nm], "f"], f"TAXI_{nm}_plateF", root, frame(Vector((XF + .099, -.02, .405)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
        child(pl[PLATES[nm], "r"], f"TAXI_{nm}_plateR", root, frame(Vector((XR - .060, 0, .712)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for nm, me, x, z in (("MINIBUS", minibus(), -3.2, .935), ("DECKER", decker(), -5.6, .76)):
        o = inst(me, nm, coll, Matrix())
        drive_root(o, nm)
        child(pl[PLATES[nm], "r"], nm + "_plateR", o, frame(Vector((x - .034, 0, z)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    sc = scooter()
    for i, (x, y, z, h) in enumerate(SCOOTERS):
        o = inst(sc, f"SCOOTER_{i}", coll, T(x, y, z) @ Rz(h) @ Rx(-5 if i == 0 else 4))
        child(pl[PLATES[f"SCOOTER_{i}"], "r"], f"SCOOTER_{i}_plateR", o, frame(Vector((-.842, 0, .545)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
