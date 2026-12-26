"""Toyota Crown Comfort YXS10 (lofted shell, cut arches, glazed greenhouse),
red-roof public light bus, KMB-style double-decker and delivery scooters.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import world as W
from core.geo import Geo, T, Rz, Rx, Ry, S, frame, inst, key
from core.mats import M

AX_F, AX_R, WR = 1.40, -1.385, .312
XF, XR = 2.25, -2.40
ip = np.interp


def zt(x):
    return ip(x, [-2.40, -2.34, -2.20, -1.62, -1.45, .90, 1.02, 1.55, 2.02, 2.18, 2.25], [.875, .935, .962, .990, .960, .950, .968, .938, .892, .862, .800])


def hw(x):
    w = .848 - .030 * max(0, (x - 1.0) / 1.25) ** 2 - .026 * max(0, (-1.2 - x) / 1.2) ** 2
    for e, r in ((XF - x, .205), (x - XR, .165)):
        if e < r:
            w -= r * .62 * (1 - math.sqrt(max(0, 1 - ((r - e) / r) ** 2)))
    return w


def section(x):
    """Half cross-section, centre top to sill, dense enough to carry creases."""
    w, z = hw(x), zt(x)
    pts = [(0, z + .026), (w * .30, z + .023), (w * .60, z + .013), (w - .15, z - .001), (w - .085, z - .010), (w - .050, z - .020), (w - .026, z - .038), (w - .014, z - .062)]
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
    # pressed steel wheel cover, dished with 14 slots and a raised hub
    g.lathe([(.207, .070), (.205, .080), (.196, .083), (.186, .074), (.160, .062), (.120, .060), (.100, .067), (.070, .080), (.055, .083), (.0001, .084)], hc, 56, Rx(90))
    for i in range(14):
        a = 360 * i / 14
        g.box((0, 0, 0), (.026, .008, .020), bk, Ry(a) @ T(0, -.0655, .148), bev=.003)
    g.lathe([(.030, .083), (.028, .090), (.0001, .091)], hc, 20, Rx(90))
    g.lathe([(.205, .05), (.205, -.07), (.10, -.07)], bk, 32, Rx(90))
    return g.mesh("wheel_crown", 32)


def ellipse_tube(g, cx, cz, a, b, r, m, M_):
    g.tube([(cx + a * math.cos(t), 0, cz + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], r, m, 6, closed=True, M=M_)


def taxi_body():
    g = Geo()
    red, sil, bk, chrome, bump, glass = M("taxi_red"), M("taxi_silver"), M("trim_black"), M("chrome"), M("bumper"), M("car_glass")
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
    line([(-1.02 + .0 * z, z) for z in zz(.90, .655, 8)] + [(AX_R + .375 * math.cos(math.radians(a)), .315 + .375 * math.sin(math.radians(a))) for a in np.linspace(62, 6, 9)])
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
    # --- greenhouse ---------------------------------------------------------
    rail = lambda sg: [(-1.655, sg * .800, .968), (-1.27, sg * .628, 1.468), (.40, sg * .628, 1.475), (1.015, sg * .800, .955)]
    for sg in (1, -1):
        o = Vector((0, sg * .805, .945))
        top = Vector((0, sg * .632, 1.475))
        up = (top - o).normalized()
        x_ax = Vector((1, 0, 0)) if sg < 0 else Vector((-1, 0, 0))
        nrm = x_ax.cross(up)
        Ms = frame(o, x_ax, up, nrm)
        H = (top - o).length
        f = 1 if sg < 0 else -1
        out = [(1.03, 0), (.43, H), (-1.28, H), (-1.67, 0)]
        w1 = [(.850, .040), (.395, H - .042), (-.055, H - .042), (-.055, .040)]
        w2 = [(-.150, .040), (-.150, H - .042), (-.985, H - .042), (-1.060, .040)]
        w3 = [(-1.135, .040), (-1.060, H - .042), (-1.170, H - .042), (-1.330, .040)]
        P2 = lambda L: [(f * x, y) for x, y in L]
        ccw = lambda L: L if sum(L[i][0] * L[(i + 1) % len(L)][1] - L[(i + 1) % len(L)][0] * L[i][1] for i in range(len(L))) > 0 else L[::-1]
        holes = [ccw(P2(w)) for w in (w1, w2, w3)]
        g.prism(ccw(P2(out)), .016, sil, Ms @ T(0, 0, -.016), holes)
        for w in (w1, w2, w3):
            q = P2(w)
            g.tube([(x, y, .002) for x, y in q + q[:1]], .0065, bk, 5, M=Ms)
            g.prism(ccw(q), .003, glass, Ms @ T(0, 0, -.011))
        g.tube([(f * .845, .012, .006), (f * -1.45, .012, .006)], .006, chrome, 6, M=Ms)
        g.box((f * -.1025, H / 2 - .005, .001), (.055, H - .09, .004), bk, Ms)
    # screens (slightly bowed)
    def screen(b, t, wb, wt, bow, sgx, heat):
        nU, nV = 15, 8
        def pt(u, v):
            y = (wb * (1 - v) + wt * v) * u
            x = b[0] * (1 - v) + t[0] * v + sgx * bow * (1 - u * u)
            return (x, y, b[1] * (1 - v) + t[1] * v + .004 * math.sin(v * math.pi))
        us, vs = np.linspace(-1, 1, nU), np.linspace(0, 1, nV)
        P = np.array([[pt(u, v) for v in vs] for u in us])
        g.grid(P, glass, flip=sgx < 0)
        edge = [pt(u, 0) for u in us] + [pt(1, v) for v in vs[1:]] + [pt(u, 1) for u in us[::-1][1:]] + [pt(-1, v) for v in vs[::-1][1:]]
        g.tube([(p[0] + sgx * .004, p[1], p[2]) for p in edge], .0125, bk, 6)
        g.tube([(p[0] + sgx * .012, p[1] * .985, p[2]) for p in edge], .0045, chrome, 5)
        for s2 in (1, -1):                                   # body-colour A/C pillar faces
            a = [pt(s2, v) for v in vs]
            e = [(p[0] - sgx * .035, s2 * (abs(p[1]) + .045), p[2] - .003) for p in a]
            g.grid([[p, q] for p, q in zip(a, e)], sil, flip=(s2 > 0) == (sgx > 0))
        if heat:
            for v in np.linspace(.18, .88, 11):
                g.tube([(pt(u, v)[0] - sgx * .004, *pt(u, v)[1:]) for u in np.linspace(-.86, .86, 9)], .0008, M("seat_dark"), 4)
        return pt
    fs = screen((1.030, .965), (.412, 1.470), .735, .585, .055, 1, False)
    rs = screen((-1.690, .975), (-1.275, 1.465), .730, .585, .045, -1, True)
    # roof
    us, vs = np.linspace(-1, 1, 23), np.linspace(0, 1, 26)
    P = []
    for u in us:
        row = []
        for v in vs:
            x = .440 + (-1.305 - .440) * v
            e = 1 - abs(u) ** 3.0
            f = 1 - abs(2 * v - 1) ** 4.0
            row.append((x + (.045 * (1 - u * u)) * (1 if v < .5 else -1) * abs(2 * v - 1) ** 3, u * .640, 1.465 + .070 * min(1, e * 1.3) ** .7 * min(1, f * 1.5) ** .7 + .020 * (1 - u * u) * f))
        P.append(row)
    g.grid(P, sil, flip=False)
    for sg in (1, -1):                                       # drip rails
        g.tube([(x, sg * .643, 1.471) for x in np.linspace(.43, -1.29, 8)], .008, chrome, 6)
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
    for i in range(23):
        g.box(((i - 11) * .0268, .690, .055), (.0055, .128, .014), chrome, F)
    for z in (.660, .720):
        g.box((0, z, .056), (.61, .005, .014), chrome, F)
    for a, b in ((.044, .030), (.017, .030), (.040, .012)):
        ellipse_tube(g, 0, 0, a, b, .0038, chrome, F @ T(0, .694 + (.012 if b == .012 else 0), .068) @ Rx(90))
    for sg in (1, -1):
        c = sg * .545
        g.box((c, .690, .030), (.400, .172, .05), chrome, F, bev=.012)
        g.box((c, .690, .046), (.372, .146, .030), M("head_lamp"), F, bev=.010)
        for q in (-1, 1):
            g.tube([(c + q * .088 + .066 * math.cos(a), .690 + .064 * math.sin(a), .0605) for a in np.linspace(0, 6.283, 26, endpoint=False)], .0045, chrome, 6, closed=True, M=F)
        for i in range(9):
            g.box((c + (i - 4) * .042, .690, .061), (.0025, .142, .004), M("lamp_glass"), F)
        g.box((c, .690, .066), (.380, .152, .010), M("lamp_glass"), F, bev=.004)
        g.box((sg * .782, .690, -.050), (.070, .150, .15), chrome, F, bev=.018); g.box((sg * .787, .690, -.040), (.066, .120, .145), M("tail_amber"), F, bev=.018)
    # --- tail --------------------------------------------------------------------
    B = frame(Vector((XR, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))  # (-y, z, out)
    g.box((0, .715, .008), (1.54, .215, .04), bk, B, bev=.012)
    for sg in (1, -1):
        for x0, x1, m0, m1 in ((.292, .455, "tail_lens", "tail_dark"), (.463, .610, "tail_lens", "tail_dark"), (.618, .772, "tail_amber", "tail_lens")):
            c, w = sg * (x0 + x1) / 2, x1 - x0
            g.box((c, .766, .030), (w, .088, .032), M(m1 if m0 != "tail_amber" else "tail_amber"), B, bev=.007)
            g.box((c, .668, .030), (w, .092, .032), M("tail_lens"), B, bev=.007)
        g.box((sg * .532, .717, .047), (.488, .006, .006), chrome, B)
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
    g.cyl((XR - .02, .50, .235), (XR + .4, .50, .25), .024, M("rust_pipe") if False else M("steel_dark"), 12)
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
        dec("taxi_door", -.585, .712, .27, .285)
        dec("taxi_fare", .420, .665, .355, .200)
        dec("taxi_seats", 1.045, .660, .200, .150)
    # --- cabin ----------------------------------------------------------------------------
    sd = M("seat_dark")
    g.box((-.95, 0, .62), (.55, 1.32, .30), sd, bev=.06); g.box((-1.26, 0, .92), (.16, 1.32, .52), sd, Ry(0), bev=.05)
    g.box((.93, 0, .82), (.42, 1.40, .20), bk, bev=.04)
    for y in (.36, -.36):
        g.box((.20, y, .62), (.50, .50, .26), sd, bev=.06); g.box((-.08, y, .93), (.13, .50, .58), sd, T(-.08, 0, .9) @ Ry(-9) @ T(.08, 0, -.9), bev=.05)
        g.box((-.13, y, 1.27), (.08, .26, .15), sd, bev=.03)
    g.tube([(.56 + .07 * math.sin(a), -.36 + .18 * math.cos(a), .98 + .16 * math.sin(a)) for a in np.linspace(0, 6.283, 24, endpoint=False)], .012, bk, 6, closed=True)
    # driver: head and shoulders only
    g.lathe([(.0001, .30), (.06, .29), (.085, .24), (.092, .17), (.075, .10), (.05, .04), (.05, 0)], M("hair"), 16, T(.10, -.36, 1.05))
    g.lathe([(.055, .40), (.16, .34), (.215, .22), (.20, 0)], M("trouser"), 16, T(.06, -.36, .70) @ S(.62, 1, 1))
    # FOR HIRE flag low in the nearside screen corner
    m = frame(Vector((.835, .47, 1.035)), Vector((0, 1, 0)), Vector((-.35, 0, .936)), Vector((.936, 0, .35)))
    g.box((0, 0, 0), (.250, .180, .016), bk, m, bev=.004)
    g.quad((-.118, -.082, .010), (.118, -.082, .010), (.118, .082, .010), (-.118, .082, .010), M("sg_taxi_hire"), M=m)
    for y0 in (-.42, .12):                                   # wipers
        g.tube([(1.045, y0, .975), (.93, y0 + .25, 1.052), (.90, y0 + .44, 1.062)], .005, bk, 5)
    g.tube([(-1.75, .60, .975), (-1.95, .62, 1.670)], .0022, chrome, 5)
    return g.mesh("taxi_crown_body", 32)


def plate(name, w, h):
    g = Geo()
    g.box((0, 0, -.004), (w, h, .008), M("trim_black"), bev=.002)
    g.quad((-w / 2, -h / 2, .0015), (w / 2, -h / 2, .0015), (w / 2, h / 2, .0015), (-w / 2, h / 2, .0015), M("sg_" + name))
    return g.mesh("plate_" + name)


def minibus():
    g = Geo()
    cr, rd, gl, bk, ch = M("bus_cream"), M("bus_red"), M("bus_glass"), M("trim_black"), M("chrome")
    L, Wd, H = 6.4, 2.06, 2.62
    n = 40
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
    g.quad((-.17, .835, .03), (.17, .835, .03), (.17, 1.035, .03), (-.17, 1.035, .03), M("sg_plate_mt"), M=B)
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
    g.quad((-.17, .66, .045), (.17, .66, .045), (.17, .86, .045), (-.17, .86, .045), M("sg_plate_mt"), M=B)
    return g.mesh("double_decker", 34)


def scooter():
    """Rear-view hero: delivery scooter with crate. +X forward."""
    g = Geo()
    bk, ty, rd, ch = M("black_plastic"), M("tyre"), M("car_dark"), M("chrome")
    for x in (.62, -.60):
        g.lathe([(.14, .045), (.19, .058), (.235, .050), (.255, .022), (.257, 0), (.255, -.022), (.235, -.050), (.19, -.058), (.14, -.045)], ty, 36, T(x, 0, .257) @ Rx(90))
        g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(90)); g.lathe([(.145, .035), (.05, .04), (.001, .045)], M("alu"), 24, T(x, 0, .257) @ Rx(-90))
    n = 12                                                    # tail fairing loft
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
    m = frame(Vector((-.842, 0, .545)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0)))
    g.quad((-.105, -.083, 0), (.105, -.083, 0), (.105, .083, 0), (-.105, .083, 0), M("sg_plate_vb"), M=m)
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
# name -> ([(frame, x, y, heading)], front plate, rear plate). Far lane runs +X, near lane -X.
# Order along each lane never changes, so headway (checked every frame by checks/audit.py) is by design.
TRAFFIC = {
    "KF3627": ([(1, 30, 5.34, 180), (262, 22, 5.34, 180), (300, 15.2, 5.36, 179), (332, 8.4, 6.35, 172), (360, 4.0, 7.45, 196), (385, .72, 6.70, 221), (400, -.80, 6.36, 205), (418, -2.9, 5.80, 192), (445, -6.2, 5.45, 182), (470, -9.6, 5.4, 180), (560, -26, 5.4, 180), (640, -58, 5.4, 180), (760, -92, 5.4, 180), (1800, -96, 5.4, 180)], "plate_kf", None),
    "TX5": ([(1, 62, 5.35, 180), (600, 58, 5.35, 180), (690, 30, 5.35, 180), (775, -6, 5.35, 180), (880, -48, 5.35, 180), (1000, -78, 5.35, 180), (1800, -84, 5.35, 180)], "plate_mt", None),
    "TX3": ([(1, 78, 5.25, 180), (1090, 70, 5.25, 180), (1150, 50, 5.25, 180), (1260, 12.2, 5.25, 180), (1340, -4, 5.3, 180), (1480, -40, 5.35, 180), (1800, -58, 5.35, 180)], "plate_mt", None),
    "LD7281": ([(1, -30, 8.9, 0), (930, -22, 8.9, 0), (1030, -.2, 8.92, 0), (1060, .72, 8.90, 0), (1108, 2.8, 7.80, -21), (1150, 5.0, 6.95, -5), (1200, 7.9, 7.45, 9), (1260, 11.2, 8.4, 5), (1500, 17.0, 8.7, 0), (1800, 29.5, 8.8, 0)], None, "plate_ld"),
    "TX4": ([(1, 20.6, 7.28, 0), (1150, 22.9, 7.28, 0), (1260, 27.4, 7.32, 0), (1500, 35.6, 7.4, 0), (1800, 50, 7.4, 0)], None, "plate_mt"),
    "TX7": ([(1, 27.4, 7.24, 0), (1150, 29.6, 7.24, 0), (1260, 34.4, 7.28, 0), (1500, 42.6, 7.4, 0), (1800, 57, 7.4, 0)], None, "plate_mt"),
}
HEAVY = {"MINIBUS": [(1, 13.0, 9.0), (1060, 14.2, 9.0), (1150, 15.0, 9.0), (1260, 18.8, 8.98), (1500, 27.2, 8.98), (1800, 41.4, 8.98)],
         "DECKER": [(1, 35.6, 9.05), (1150, 38.8, 9.05), (1260, 43.4, 9.05), (1500, 51.6, 9.05), (1800, 66, 9.05)]}
SCOOTERS = ((6.1, 3.72, 0, 3), (8.05, 13.2, 0, 86), (-2.05, 12.55, 0, 18), (20.5, 3.6, 0, 6), (9.5, 11.3, 0, -4))


def build(coll):
    body, wh = taxi_body(), wheel()
    pl = {n: plate(n, w, h) for n, w, h in (("plate_kf", .36, .215), ("plate_ld", .36, .215), ("plate_mt", .36, .215))}
    for nm, (keys, pf, pr) in TRAFFIC.items():
        root = bpy.data.objects.new(f"TAXI_{nm}", None)
        coll.objects.link(root)
        def child(me, name, m):
            o = inst(me, name, coll, Matrix())
            o.parent = root
            o.matrix_basis = m
            return o
        child(body, f"TAXI_{nm}_body", Matrix())
        dist = np.r_[0, np.cumsum([math.hypot(keys[i + 1][1] - keys[i][1], keys[i + 1][2] - keys[i][2]) for i in range(len(keys) - 1)])]
        for ax in (AX_F, AX_R):
            for sg in (1, -1):
                o = child(wh, f"TAXI_{nm}_wheel{'F' if ax > 0 else 'R'}{'L' if sg > 0 else 'R'}", T(ax, sg * .735, WR) @ (Matrix() if sg < 0 else Rz(180)))
                o.rotation_mode = "XYZ"
                e = o.rotation_euler.copy()
                key(o, "rotation_euler", [(k[0], (e[0], e[1] + (d / WR) * (1 if sg < 0 else -1), e[2])) for k, d in zip(keys, dist)], "LINEAR")
        if pf:
            child(pl[pf], f"TAXI_{nm}_plateF", frame(Vector((XF + .099, -.02, .405)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
        if pr:
            child(pl[pr], f"TAXI_{nm}_plateR", frame(Vector((XR - .060, 0, .712)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
        rz = lambda y: W.ROAD_Z + .055 * math.sin(math.pi * (y - W.KERB_N) / (W.KERB_F - W.KERB_N)) + .002
        key(root, "location", [(f, (x, y, rz(y))) for f, x, y, h in keys])
        key(root, "rotation_euler", [(f, (0, 0, math.radians(h))) for f, x, y, h in keys])
    for nm, me in (("MINIBUS", minibus()), ("DECKER", decker())):
        ks = HEAVY[nm]
        o = inst(me, nm, coll, Matrix())
        key(o, "location", [(f, (x, y, W.ROAD_Z + .04)) for f, x, y in ks])
    sc = scooter()
    for i, (x, y, z, h) in enumerate(SCOOTERS):
        inst(sc, f"SCOOTER_{i}", coll, T(x, y, z) @ Rz(h) @ Rx(-5 if i == 0 else 4))
