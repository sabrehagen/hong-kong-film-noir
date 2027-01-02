"""Traffic: Crown Comfort taxis (modules/taxi.py), a red-roof public light bus, KMB-style double-decker and delivery scooters.

Vehicle space: +X forward, +Y left, Z up, origin on the ground mid-wheelbase.
"""
import math, random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from core import drive, world as W
from core.geo import Geo, T, Rz, Rx, Ry, S, fcurves, frame, inst
from core.mats import M, printed
from modules import taxi
from modules.buses import WHEELS, bus_wheel, decker, minibus
from modules.taxi import AX_F, AX_R, HALF, WH, XF, XR
from core.nt import NT

ip = np.interp


def ellipse_tube(g, cx, cz, a, b, r, m, M_):
    g.tube([(cx + a * math.cos(t), 0, cz + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], r, m, 6, closed=True, M=M_)


def plate(name, w, h):
    g = Geo()
    g.box((0, 0, -.004), (w, h, .008), M("trim_black"), bev=.002)
    g.quad((-w / 2, -h / 2, .0015), (w / 2, -h / 2, .0015), (w / 2, h / 2, .0015), (-w / 2, h / 2, .0015), *printed("plate_" + name))
    return g.mesh("plate_" + name)


def shell(g, rows, m, n=28, e=.62, u=1.0):
    """A moulded body along x: rows of (x, half width, bottom, top), rounded rectangles in between, drawn shut at both ends. `u`: how square its underside is."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, q = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** np.where(np.sin(a) < 0, e * u, e)
    rows = np.array(rows, float)
    t = np.linspace(0, len(rows) - 1, 6 * (len(rows) - 1) + 1)      # Catmull-Rom through the rows: no fold shows where one was drawn
    k = np.clip(t.astype(int), 0, len(rows) - 2); f = (t - k)[:, None]
    p = np.vstack([2 * rows[0] - rows[1], rows, 2 * rows[-1] - rows[-2]])
    r = .5 * (2 * p[k + 1] + (p[k + 2] - p[k]) * f + (2 * p[k] - 5 * p[k + 1] + 4 * p[k + 2] - p[k + 3]) * f ** 2 + (3 * p[k + 1] - p[k] - 3 * p[k + 2] + p[k + 3]) * f ** 3)
    P = np.stack([np.repeat(r[:, :1], n, 1), r[:, 1:2] * c, (r[:, 2:3] + r[:, 3:4]) / 2 + (r[:, 3:4] - r[:, 2:3]) / 2 * q], -1)
    end = lambda R: np.stack([R + (R.mean(0) - R) * k for k in (1, .5)])
    return g.grid(np.concatenate([end(P[0]), P, end(P[-1])[::-1]]), m, closed_v=True)


def bow(*pts, n=6):
    """Points of a tube bent smoothly through the given ones."""
    p = np.array([2 * np.array(pts[0]) - pts[1], *pts, 2 * np.array(pts[-1]) - pts[-2]], float)
    out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p, p[1:], p[2:], p[3:]) for t in np.linspace(0, 1, n, endpoint=False)]
    return [*out, p[-2]]


def scooter(fairing="car_dark", leans=-1):
    """Delivery scooter as every tea house has one: leg shield and flat floor, twelve-inch wheels on cast spokes, a disc in front and a drum behind, stepped saddle, milk crate on its rack. +X forward. `leans`: the
    side it has been let down on, 1 left, -1 right: there its stand is out."""
    g = Geo()
    bk, ty, rd, ch, al, st, tr = (M(n) for n in ("black_plastic", "tyre", fairing, "chrome", "alu", "steel_dark", "trim_black"))
    XA, XB, R = .62, -.60, .257                               # axles, radius of a tyre
    for x in (XA, XB):
        m = T(x, 0, R) @ Rx(90)
        g.lathe([(.148, .040), (.158, .050), (.190, .058), (.222, .054), (.243, .036), (.254, .017), (R, 0), (.254, -.017), (.243, -.036), (.222, -.054), (.190, -.058), (.158, -.050), (.148, -.040)], ty, 48, m)
        g.lathe([(.150, .043), (.156, .046), (.158, .041), (.150, .037), (.140, .030), (.129, .021), (.126, 0), (.129, -.021), (.140, -.030), (.150, -.037), (.158, -.041), (.156, -.046), (.150, -.043)], al, 48, m)      # a rim one looks into: flange, bead seat, well
        g.lathe([(.0001, .046), (.018, .046), (.022, .040), (.036, .034), (.040, .022), (.040, -.022), (.036, -.034), (.022, -.040), (.018, -.046), (.0001, -.046)], al, 24, m)
        for i in range(5):                                    # each spoke a tapered casting with a rib down its back, swept a little
            q = m @ Rz(72 * i + (18 if x > 0 else -6))
            g.prism([(.030, -.019), (.080, -.0125), (.134, -.004), (.134, .021), (.080, .0085), (.030, .015)], .020, al, q @ T(0, 0, -.010), back=True)
            for sg in (1, -1):
                g.tube([(.034, -.002, sg * .010), (.080, -.002, sg * .0115), (.131, .0085, sg * .010)], (.0062, .0050, .0042), al, 6, M=q)
        w = np.linspace(.004, .040, 6)                        # grooves across the shoulders of the tread, swept back
        for i in range(44):
            for sg in (1, -1):
                f = 2 * math.pi / 44 * (i + (.5 if sg > 0 else 0)) + w[:, None] * 2.2 + np.array((-.0095, .0095))
                r_ = (ip(w, (0, .017, .036, .054), (R, .254, .243, .222)) + .0003)[:, None]
                g.grid(np.stack([x + r_ * np.cos(f), sg * np.repeat(w[:, None], 2, 1), R + r_ * np.sin(f)], -1), tr, flip=sg > 0)
        g.cyl((x, -.098, R), (x, .098, R), .0075, ch, 10)
        for sg in (1, -1):
            g.cyl((x, sg * .092, R), (x, sg * .106, R), .0145, ch, 6, smooth=False)
        g.tube([(x - .112, -.030, R - .078), (x - .130, -.046, R - .090)], .0030, tr, 6)      # valve
    d = T(XA, -.047, R) @ Rx(90)                              # front brake: a drilled disc on its carrier, the caliper behind the leg
    g.lathe([(.060, .002), (.098, .002), (.098, -.002), (.060, -.002), (.060, .002)], ch, 40, d); g.lathe([(.064, .0005), (.040, .0045), (.034, -.002)], al, 20, d)
    for i in range(20):
        g.lathe([(.0034, .0023), (.0001, .0023)], tr, 6, d @ Rz(18 * i) @ T((.072, .087)[i % 2], 0, 0))
    g.box((XA - .092, -.048, R + .030), (.050, .036, .074), bk, T(XA - .092, 0, R + .030) @ Ry(-16) @ T(.092 - XA, 0, -R - .030), bev=.010)
    g.lathe([(.040, .040), (.066, .036), (.070, .030), (.070, .008), (.052, .004)], al, 28, T(XB, 0, R) @ Rx(90))      # drum brake behind
    # telescopic fork, raked: chromed stanchions out of cast sliders, dust seals, both in one yoke under the cowl
    leg = lambda t, y: (XA - .026 - .318 * t, y, R + .948 * t)
    for sg in (1, -1):
        y = sg * .083
        g.tube([(XA, y, R - .012), leg(.02, y), leg(.10, y), leg(.215, y)], (.017, .0195, .0190, .0185), al, 14); g.cyl(leg(.205, y), leg(.232, y), .0215, tr, 14); g.cyl(leg(.22, y), leg(.42, y), .0135, ch, 14)
        g.box((XA + .001, y, R), (.044, .024, .044), al, bev=.010)
    g.box(leg(.405, 0), (.060, .196, .034), bk, bev=.010); g.cyl((.468, 0, .640), (.412, 0, 1.000), .019, bk, 12)      # and its stem, up inside the shield
    # front mudguard, close over the tyre, on two stays
    arc = lambda x, r, t0, t1, w, n: [[(x + (r + .020 * math.cos(f)) * math.cos(t), w * math.sin(f) / math.sin(1.35), R + (r + .020 * math.cos(f)) * math.sin(t)) for f in np.linspace(-1.35, 1.35, 13)] for t in np.radians(np.linspace(t0, t1, n))]
    P = arc(XA, .268, 47, 158, .066, 26)
    g.grid(P, rd)
    g.grid([[(XA + (x - XA) * .986, y * .95, R + (z - R) * .986) for x, y, z in p] for p in P], tr, flip=True); g.tube([p[0] for p in P] + [p[-1] for p in P[::-1]], .0030, rd, 6, closed=True)
    for sg in (1, -1):
        g.tube([(XA + .060, sg * .066, R + .215), (XA + .012, sg * .078, R + .040)], .0045, bk, 6)
    # leg shield: one pressing from the nose over the wheel to the floor, dished behind, with a rolled edge
    z = np.linspace(.285, .975, 24)
    nose = ip(z, (.285, .40, .50, .555, .61, .70, .80, .90, .975), (.322, .334, .385, .445, .505, .528, .512, .470, .432))
    edge = ip(z, (.285, .40, .56, .70, .80, .90, .975), (.292, .300, .338, .368, .380, .382, .376))
    wide = ip(z, (.285, .40, .52, .62, .72, .82, .90, .975), (.120, .172, .196, .200, .186, .152, .112, .072))
    for _ in range(3):
        nose, edge, wide = (np.r_[v[:1], (v[:-2] + 2 * v[1:-1] + v[2:]) / 4, v[-1:]] for v in (nose, edge, wide))
    a = np.linspace(-math.pi / 2, math.pi / 2, 25)
    out = np.stack([edge[:, None] + (nose - edge)[:, None] * np.cos(a) ** 1.15, wide[:, None] * np.sin(a), np.repeat(z[:, None], 25, 1)], -1)
    back = np.stack([edge[:, None] - .014 + np.minimum(.022, (nose - edge)[:, None] * .5) * np.cos(a), wide[:, None] * np.sin(a) * .985, np.repeat(z[:, None], 25, 1)], -1)
    g.grid(out, rd, flip=True); g.grid(back, bk)
    g.tube([*out[:, 0], *out[-1, 1:-1], *out[::-1, -1], *out[0, 1:-1][::-1]], .0068, bk, 8, closed=True)
    g.box((.338, 0, .690), (.052, .200, .150), bk, bev=.020, seg=2); g.box((.311, 0, .752), (.004, .186, .006), tr); g.lathe([(.010, 0), (.010, .005), (.0001, .006)], ch, 14, T(.312, .062, .800) @ Ry(-90))      # glove box and its lid, the key beside it
    g.tube(bow((.352, 0, .845), (.318, 0, .838), (.306, 0, .815), (.316, 0, .800), n=4), .0045, ch, 8)      # bag hook
    for sg in (1, -1):                                        # winkers let into the shield
        m = T(.459, sg * .137, .752) @ Rz(44 * sg) @ Ry(84) @ S(.74, 1.35, 1)
        g.lathe([(.029, -.010), (.029, .003), (.026, .005)], ch, 24, m); g.lathe([(.026, .003), (.020, .010), (.0001, .013)], M("tail_amber"), 24, m)
    # floor: pressed pan, ribbed mat, painted sills running from the shield up into the tail
    shell(g, [(-.115, .130, .290, .338), (-.02, .166, .284, .340), (.14, .170, .282, .340), (.27, .150, .284, .338), (.315, .110, .292, .334)], bk, 24, .35)
    shell(g, [(-.10, .070, .215, .300), (.05, .085, .205, .300), (.20, .075, .225, .300), (.28, .050, .262, .300)], bk, 20, .5)
    for i in range(7):
        g.box((.095, (i - 3) * .041, .3415), (.330, .017, .008), tr, bev=.003)
    for sg in (1, -1):
        g.tube(bow((.300, sg * .132, .312), (.215, sg * .163, .312), (.050, sg * .172, .314), (-.090, sg * .164, .326), (-.170, sg * .152, .372), (-.215, sg * .142, .430)), .0165, rd, 12)
    # tail: the box under the saddle, seams where its panels meet, dark skirts under it
    shell(g, [(-.020, .100, .345, .540), (-.050, .128, .338, .690), (-.110, .148, .345, .752), (-.220, .160, .385, .768), (-.360, .164, .455, .776), (-.500, .155, .525, .776), (-.640, .128, .592, .768), (-.750, .086, .648, .750), (-.798, .052, .675, .735)], rd, 32, .60, .8)
    for sg in (1, -1):
        side = lambda x, z_: (x, sg * (ip(x, (-.75, -.64, -.50, -.36, -.22, -.11, -.05), (.086, .128, .155, .164, .160, .148, .128)) * (1 - abs((z_ - ip(x, (-.75, -.50, -.22, -.05), (.70, .650, .577, .514))) / ip(x, (-.75, -.50, -.22, -.05), (.051, .1255, .1915, .176))) ** 3.2) ** .31 + .0005), z_)
        g.tube([side(x, z_) for x, z_ in bow((-.105, .500), (-.260, .560), (-.460, .640), (-.690, .706))], .0026, tr, 5)
        g.box((-.415, sg * .1665, .612), (.060, .004, .020), M("tail_amber"), T(-.415, 0, .612) @ Ry(-22) @ T(.415, 0, -.612), bev=.0015)      # side reflector
        shell(g, [(-.090, .016, .330, .400), (-.180, .026, .335, .450), (-.330, .028, .390, .520), (-.450, .014, .480, .560)], bk, 14)
        g.v[-1] = g.v[-1] + (0, sg * .110, 0)
    # saddle: nose, dip for the rider, a step, the pillion; piped along the seam
    seat = [(.035, .050, .752, .778), (.005, .086, .750, .800), (-.080, .122, .754, .808), (-.200, .142, .758, .806), (-.320, .146, .762, .812), (-.390, .144, .764, .846), (-.450, .140, .766, .866), (-.560, .130, .768, .868), (-.660, .108, .766, .856), (-.705, .070, .768, .826)]
    shell(g, seat, bk, 30, .58, .45)
    rim = [(x, w * .985, z0 + .010) for x, w, z0, _ in seat]
    g.tube(bow(*[(x, y, z_) for x, y, z_ in rim], *[(x, -y, z_) for x, y, z_ in rim[::-1]], n=4), .0040, tr, 6, closed=True)
    g.tube(bow((-.394, .143, .815), (-.392, .100, .850), (-.390, 0, .858), (-.392, -.100, .850), (-.394, -.143, .815)), .0030, tr, 5)      # stitched across at the step
    # power unit swinging behind the floor: crankcase, finned barrel, belt case on the left, silencer with its heat shield on the right, a spring to each side
    g.box((-.315, 0, .285), (.240, .150, .140), al, bev=.026, seg=2)
    for i in range(7):
        g.box((-.150 - .0125 * i, 0, .285), (.0045, .112, .104), al, bev=.0015)
    case = [(-.225 + .064 * math.cos(t), .288 + .064 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 14)] + [(-.600 + .078 * math.cos(t), .262 + .078 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 16)]
    side = frame(Vector((0, 0, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))      # outline in x and z, thickness towards -Y
    g.prism(case, .052, al, side @ T(0, 0, -.140)); g.prism([(x_ * .90 - .041, .275 + (z_ - .275) * .80) for x_, z_ in case], .008, bk, side @ T(0, 0, -.148))
    for x, z_ in ((-.235, .335), (-.235, .240), (-.420, .338), (-.420, .222), (-.640, .312), (-.640, .212)):
        g.cyl((x, .140, z_), (x, .150, z_), .0065, ch, 6, smooth=False)
    g.tube(bow((-.165, -.050, .240), (-.180, -.112, .205), (-.270, -.138, .208), (-.390, -.140, .240)), .0125, st, 10)
    can = T(-.380, -.142, .238) @ Ry(-83)                     # rises towards the tail
    g.lathe([(.012, -.030), (.030, .000), (.045, .040), (.047, .070), (.047, .400), (.041, .425), (.022, .432), (.020, .428)], bk, 26, can); g.lathe([(.0125, .420), (.0125, .462), (.0095, .462), (.0095, .420)], tr, 12, can)
    g.grid([[(( .0545) * math.cos(t), .0545 * math.sin(t), h) for t in np.linspace(1.0, 2.6, 9)] for h in np.linspace(.095, .355, 12)], ch, M=can @ Rz(180), flip=True)
    for i in range(6):
        g.box((0, .0552, .125 + i * .040), (.040, .002, .010), tr, can @ Rz(180) @ Rz(13), bev=.0008)
    for sg in (1, -1):
        lo, hi = Vector((-.560, sg * .112, .290)), Vector((-.440, sg * .124, .600))
        m = frame(lo, *(lambda w: (w.orthogonal().normalized(), w.cross(w.orthogonal()).normalized(), w))((hi - lo).normalized()))
        l = (hi - lo).length
        g.cyl(lo, lo.lerp(hi, .55), .0140, bk, 12); g.cyl(lo.lerp(hi, .5), hi, .0065, ch, 10); g.cyl(lo.lerp(hi, .16), lo.lerp(hi, .19), .0255, bk, 14); g.cyl(lo.lerp(hi, .86), lo.lerp(hi, .89), .0255, bk, 14)
        g.tube([(.0205 * math.cos(t), .0205 * math.sin(t), l * (.19 + .67 * t / 44)) for t in np.linspace(0, 44, 92)], .0036, ch, 6, M=m)      # seven coils
        for p in (lo, hi):
            g.cyl((p.x, p.y - .014, p.z), (p.x, p.y + .014, p.z), .013, bk, 10)
    g.grid(arc(XB, .266, 62, 148, .052, 20), bk)              # hugger, and the flap that carries the plate
    g.prism([(-.100, .640), (-.100, .470), (-.074, .425), (.074, .425), (.100, .470), (.100, .640)], .010, bk, frame(Vector((-.826, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for sg in (1, -1):
        g.tube([(-.700, sg * .055, .650), (-.822, sg * .060, .610)], .0075, bk, 8)
    # handlebar in its cowl: lamp, clocks, grips, levers, mirrors
    P = []
    for y in np.linspace(-1, 1, 21):                          # the cowl, across the machine
        k = math.sqrt(max(0, 1 - abs(y) ** 2.6)); w_, h_ = .020 + .062 * k, .016 + .044 * k
        P.append([(.398 + .012 * k + w_ * math.cos(t) * (1.12 if math.cos(t) > 0 else .80), .172 * y, 1.026 + .010 * k + h_ * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 22, endpoint=False)])
    g.grid(P, rd, closed_v=True, flip=True)
    for q, f in ((P[0], False), (P[-1], True)):
        g.grid([q, [tuple(np.mean(q, 0))] * 22], bk, closed_v=True, flip=not f)
    lamp = T(.507, 0, 1.031) @ Ry(84)
    g.lathe([(.0001, -.034), (.034, -.026), (.050, -.006), (.052, .002)], ch, 28, lamp @ S(.80, 1.18, 1)); g.lathe([(.054, -.034), (.060, -.004), (.056, .006), (.050, .004)], ch, 28, lamp @ S(.80, 1.18, 1)); g.lathe([(.052, .002), (.036, .010), (.0001, .014)], M("clear_lens"), 28, lamp @ S(.80, 1.18, 1))
    g.box((.335, 0, 1.062), (.050, .150, .014), tr, T(.335, 0, 1.062) @ Ry(-38) @ T(-.335, 0, -1.062), bev=.005)
    for sg in (1, -1):
        g.tube(bow((.398, sg * .150, 1.028), (.388, sg * .230, 1.030), (.360, sg * .320, 1.018), (.318, sg * .440, .998)), .0110, ch, 12)
        a_, b_ = np.array((.352, sg * .345, 1.0135)), np.array((.314, sg * .452, .9960))
        rib = np.linspace(0, 1, 23)
        g.tube([a_ + (b_ - a_) * q for q in rib], [.0168 + .0014 * (i % 2) for i in range(23)], bk, 14); g.cyl(a_ - (b_ - a_) * .05, a_ + (b_ - a_) * .02, .0235, bk, 16)
        g.box((.374, sg * .298, 1.024), (.036, .046, .034), bk, T(.374, sg * .298, 0) @ Rz(-19 * sg) @ T(-.374, -sg * .298, 0), bev=.008)      # switches and perch
        g.tube(bow((.394, sg * .300, 1.020), (.412, sg * .335, 1.014), (.396, sg * .390, 1.006), (.366, sg * .440, .997)), (np.linspace(.0062, .0042, 19)), ch, 8)
        g.tube(bow((.396, sg * .292, 1.018), (.440, sg * .230, 1.075), (.452, sg * .130, 1.060), (.436, sg * .070, 1.000), n=5), .0030, tr, 6)      # cable
        g.tube(bow((.380, sg * .280, 1.036), (.388, sg * .300, 1.120), (.392, sg * .345, 1.215), (.398, sg * .366, 1.292)), .0052, ch, 8)
        m = T(.402, sg * .370, 1.328) @ Rz(-9 * sg) @ Ry(-90)
        g.lathe([(.0001, -.022), (.026, -.018), (.043, -.006), (.0465, .004), (.044, .007)], bk, 26, m @ S(.92, 1.22, 1)); g.lathe([(.0435, .0055), (.0001, .0062)], M("mirror"), 26, m @ S(.92, 1.22, 1))
    # tail lamp in its bezel, winkers on their stalks
    g.box((-.792, 0, .702), (.046, .205, .080), bk, bev=.018, seg=2); g.box((-.811, 0, .702), (.032, .180, .056), M("bus_tail"), bev=.012)
    for sg in (1, -1):
        g.cyl((-.700, sg * .070, .650), (-.715, sg * .128, .648), .0075, bk, 8); g.box((-.720, sg * .136, .648), (.052, .040, .042), M("tail_amber"), bev=.012); g.box((-.700, sg * .136, .648), (.020, .043, .045), bk, bev=.008)
    # rack: two rails, three rungs, two struts a side down to the frame
    for y in (-.13, .13):
        g.tube(bow((-.500, y, .872), (-.545, y, .899), (-.700, y, .902), (-.970, y, .902), n=4), .0085, ch, 10)
        for p, q in (((-.905, y, .900), (-.700, y * .72, .735)), ((-.600, y, .900), (-.520, y * 1.02, .775))):
            g.cyl(p, q, .0070, ch, 8); g.box(q, (.034, .008, .030), ch, bev=.003)
    for x in (-.590, -.760, -.950):
        g.cyl((x, -.13, .902), (x, .13, .902), .0070, ch, 8)
    # lattice crate, clamped through its floor, its corners stiffened
    c, (cx, cz) = M("bin_grey"), (-.76, .915)
    for z_ in np.linspace(0, .30, 6):
        t = .028 if z_ > .29 else .020
        for sg in (1, -1):
            g.box((cx, sg * .225, cz + z_ + .010 - t / 2), (.44, .012, t), c); g.box((cx + sg * .215, 0, cz + z_ + .010 - t / 2), (.012, .45, t), c)
    for sg in (1, -1):
        for t in np.linspace(-1, 1, 9):
            g.box((cx + t * .205, sg * .225, cz + .15), (.013, .0118, .30), c); g.box((cx + sg * .215, t * .21, cz + .15), (.0118, .013, .30), c)
        for s_ in (1, -1):
            g.box((cx + s_ * .207, sg * .217, cz + .150), (.026, .026, .322), c, bev=.006)
        g.box((cx, sg * .225, cz + .245), (.130, .0116, .060), c, bev=.004)      # hand hold
        g.box((cx + sg * .100, 0, cz - .004), (.030, .290, .008), st, bev=.002); g.lathe([(.009, 0), (.009, .006), (.0001, .008)], ch, 6, T(cx + sg * .100, .13, cz), smooth=False)
    g.box((cx, 0, cz + .10), (.405, .425, .20), M("bag_black"), bev=.05, seg=3)
    for y in (-.09, .10):                                     # and what is in it lashed down
        g.tube(bow((cx - .214, y, cz + .238), (cx - .150, y, cz + .213), (cx, y, cz + .205), (cx + .150, y, cz + .213), (cx + .214, y, cz + .238), n=4), .0045, tr, 6)
    # it leans on its side stand
    k = math.tan(math.radians(5 if leans > 0 else 4))
    g.cyl((-.010, leans * .085, .235), (-.075, leans * .196, .196 * k + .012), .0085, bk, 10); g.box((-.082, leans * .200, .200 * k + .005), (.060, .034, .008), bk, bev=.002)
    g.tube([(.020, leans * .100, .232), (-.060, leans * .165, .115)], .0035, ch, 6)
    return g.mesh("scooter_" + fairing, 32)


# ---- traffic ---------------------------------------------------------------------
PLATES = {"KF3627": "kf", "LD7281": "ld", "TX3": "jn", "TX4": "gt", "TX5": "hl", "TX7": "ev", "MINIBUS": "mk", "DECKER": "jf",
          "SCOOTER_0": "vb", "SCOOTER_1": "tr", "SCOOTER_2": "wb", "SCOOTER_3": "ud", "SCOOTER_4": "rc"}
SCOOTERS = ((5.82, 3.77, 0, 1), (7.0, 11.28, 0, 3), (-1.15, 11.30, 0, 6), (20.5, 3.6, 0, 6), (39.5, 11.3, 0, -4))      # the last stands well down the street: the kerb before the Golden Dragon belongs to the queue (modules/people.py)
STANDS = {2: (.48, 10.98, 0, -4)}                             # where one of them really stands. The third was left across the mouth of the alley, before the only lit wet ground one sees from the door of #408 (f0470): it has been pushed along to the kerb of the
# dispensary, a hand from the traffic and a hand from the man in dark (x 1.04). Its old slot above stays reserved while the crowd is drawn, so nobody in it moves


def knots(v, tol):
    """The frames (0-based) to key so that straight lines between them never leave v by more than `tol`: split where they miss by most, until none does."""
    keep, todo = {0, len(v) - 1}, [(0, len(v) - 1)]
    while todo:
        a, b = todo.pop()
        e = np.abs(v[a:b + 1] - np.linspace(v[a], v[b], b - a + 1))
        i = a + int(e.argmax())
        if e[i - a] > tol:
            keep.add(i); todo += [(a, i), (i, b)]
    return np.array(sorted(keep))


def bake(o, path, V, tol=1e-7):
    """Linear keys from an (N, 3) array, one row a frame, as few as hold every frame of every channel to within `tol`."""
    o.keyframe_insert(path, frame=1)
    for fc in fcurves(o.animation_data):
        if fc.data_path != path:
            continue
        v = np.asarray(V, np.float32)[:, fc.array_index]      # what Blender will keep of it: that is what has to fit
        i = knots(v.astype(float), tol)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(i))
        fc.keyframe_points.foreach_set("co", np.stack([i + 1, v[i]], 1).astype(np.float32).ravel())
        fc.keyframe_points.foreach_set("interpolation", np.ones(len(i), np.int32))
        fc.update()


def drive_root(o, name, dz=0.0):
    """Key an object along a core.drive track, sitting on its tyres: it heaves, rolls and pitches with the road under them."""
    t = drive.track(name)
    z, roll, pitch = drive.stand(name)
    o.rotation_mode = "XYZ"
    bake(o, "location", np.stack([t["x"], t["y"], z + dz], 1), 2e-5)
    bake(o, "rotation_euler", np.stack([roll, pitch, t["h"]], 1), 5e-6)
    return t


def turn(o, who, ax, y, shoe=drive.CAB):
    """Key one wheel: up and down with whatever its own tyre stands on, steered round the centre the whole car turns about, rolled as far as its hub has gone. Its mesh shows its outer face to -Y: on the left it is mounted
    the other way round, and turns the other way."""
    lift, steer, spin = drive.wheel(who, ax, y, shoe)
    o.rotation_mode = "XYZ"                                  # Rz(steer) after Ry(spin)
    bake(o, "rotation_euler", np.stack([0 * spin, spin * (1 if y < 0 else -1), steer + (0 if y < 0 else math.pi)], 1), 2e-5)
    bake(o, "location", np.stack([0 * lift + ax, 0 * lift + y, shoe[1] + lift], 1), 4e-5)


def pedal(o, name):
    """Hand the brake signal to the lamp materials: red channel of the object colour, 1 = running, 0 = braking."""
    b = drive.braking(name)
    bake(o, "color", np.stack([1 - b, 1 + 0 * b, 1 + 0 * b, 1 + 0 * b], 1), 1e-4)


WIPED = ((.86, -.50), (.86, .06))                             # foot of each wiper (x, y): what its blade sweeps stays all but clear


BOOT = 1.075                                                   # drops to the square metre, boot against bonnet, as counted on the finished skin


REAR = 640.0, 200.0                                            # drops to the square metre that the glass behind the driver wears over and above the rest: fine ones, and ones that have run together


def bead_nodes():
    """Rain standing on the coachwork, drop by drop: domes on roof, bonnet and boot, hanging tears on the flanks and the side glass, next to
    nothing inside the arc of the wipers. Scattered over the car's own skin, so they ride with it."""
    ng = bpy.data.node_groups.new("GN_CoachBeads", "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        ng.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    k = NT(ng)
    gi, go = k.n("NodeGroupInput").outputs, k.n("NodeGroupOutput")
    pick = None
    for nm in ("cab_red", "taxi_red", "taxi_silver", "car_glass", "car_glass_rear", "bumper"):
        s = k.n("GeometryNodeMaterialSelection", {"Material": M(nm)}).outputs[0]
        pick = s if pick is None else k.n("FunctionNodeBooleanMath", {0: pick, 1: s}, operation="OR").outputs[0]
    pane = k.n("FunctionNodeBooleanMath", {q: k.n("GeometryNodeMaterialSelection", {"Material": M(nm)}).outputs[0] for q, nm in enumerate(("car_glass", "car_glass_rear"))}, operation="OR").outputs[0]
    pane = k.mul(pane, 1.0)                                   # 1 on the glass, 0 on the paint
    bump_mat = k.mul(k.n("GeometryNodeMaterialSelection", {"Material": M("bumper")}).outputs[0], 1.0)
    silver = k.mul(k.n("GeometryNodeMaterialSelection", {"Material": M("taxi_silver")}).outputs[0], 1.0)
    p = k.n("GeometryNodeInputPosition").outputs[0]
    nrm = k.n("GeometryNodeInputNormal").outputs[0]
    x, y, z = k.xyz(p)
    nx, _, nz = k.xyz(nrm)
    up = k.step(nz, .25, .75)
    shelf = k.step(nz, .60, .85)                              # horizontal top shelf of the bumper catches rain; vertical face sheds it
    roof_runoff = k.lerp(k.mul(silver, up), 1.0, .65)         # flat silver roof sheds slightly more water than the bonnet
    bump_keep = k.lerp(bump_mat, 1.0, k.mul(shelf, .85))
    clean = None                                              # the swept fans on the windscreen
    for fx, fy in WIPED:
        d = k.m("SQRT", k.add(k.pow(k.sub(x, fx), 2), k.pow(k.sub(y, fy), 2)))
        a = k.mul(k.m("LESS_THAN", d, .66), k.m("GREATER_THAN", k.sub(y, fy), -.06))
        clean = a if clean is None else k.m("MAXIMUM", clean, a)
    screen = k.mul(k.m("GREATER_THAN", nx, .45), k.mul(k.m("GREATER_THAN", x, .10), k.m("GREATER_THAN", z, 1.0)))
    clump = k.step(k.noise(p, 7, 4, .6), .30, .62, .25, 1.0)
    side_ = k.mul(silver, k.sub(1.0, up))                     # the silver pillars lean back into the rain: twice the drops of a door
    dens = k.mul(k.mul(k.add(k.lerp(up, 330.0, 950.0), k.mul(side_, 340.0)), clump), k.sub(1.0, k.mul(k.mul(screen, clean), .94)))
    lid = k.lerp(k.mul(k.m("LESS_THAN", x, -1.60), up), 1.0, BOOT)      # the clumps happen to fall a little thinner on the boot: as many to the hand there as on the bonnet
    dens = k.mul(k.mul(dens, lid), k.mul(roof_runoff, bump_keep))
    dens = k.mul(dens, k.step(nz, -.60, -.10))                # nothing hangs from the underside
    dens = k.mul(dens, k.sub(1.0, k.mul(pane, .60)))          # glass sheds most of what lands on it
    pts = k.n("GeometryNodeDistributePointsOnFaces", {"Mesh": gi["Geometry"], "Selection": pick, "Density": dens, "Seed": 11}, distribute_method="RANDOM")
    idx = k.n("GeometryNodeInputIndex").outputs[0]
    rnd = lambda a, b, s: k.n("FunctionNodeRandomValue", {"Min": a, "Max": b, "ID": idx, "Seed": s}, data_type="FLOAT").outputs[0]
    size = k.add(.0018, k.mul(k.pow(rnd(0.0, 1.0, 3), 2.2), .0036))      # owner-approved rain bead scale across hood, fenders, roof & bumper shelf
    ball = k.n("GeometryNodeSetMaterial", {"Geometry": k.n("GeometryNodeSetShadeSmooth", {0: k.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 2}).outputs[0]}).outputs[0], "Material": M("rain_glint")}).outputs[0]
    ins = k.n("GeometryNodeInstanceOnPoints", {"Points": pts.outputs["Points"], "Instance": ball, "Rotation": pts.outputs["Rotation"],
                                              "Scale": k.comb(k.mul(size, rnd(.85, 1.2, 5)), k.mul(size, rnd(.9, 1.5, 6)), k.mul(size, .62))}).outputs[0]
    fat = k.n("GeometryNodeDistributePointsOnFaces", {"Mesh": gi["Geometry"], "Selection": pick, "Density": k.mul(k.mul(k.mul(k.mul(k.mul(k.lerp(up, 80.0, 300.0), lid), k.mul(roof_runoff, bump_keep)), k.step(k.noise(p, 5, 3, .6), .28, .60, .35, 1.0)), k.mul(k.sub(1.0, k.mul(screen, clean)), k.step(nz, -.30, .10))), k.sub(1.0, pane)), "Seed": 29}, distribute_method="RANDOM")
    r_ = k.lerp(k.pow(rnd(0.0, 1.0, 31), 1.6), .0035, .0062)  # owner-approved coalesced beads on bonnet, fenders, bumper top shelf & roof
    dome = k.n("GeometryNodeSetMaterial", {"Geometry": k.n("GeometryNodeSetShadeSmooth", {0: k.n("GeometryNodeMeshIcoSphere", {"Radius": 1.0, "Subdivisions": 3}).outputs[0]}).outputs[0], "Material": M("rain_glint")}).outputs[0]
    turn = k.n("FunctionNodeRotateRotation", {"Rotation": fat.outputs["Rotation"], "Rotate By": k.comb(0.0, 0.0, rnd(0.0, 6.283, 32))}, rotation_space="LOCAL").outputs[0]
    big = k.n("GeometryNodeInstanceOnPoints", {"Points": fat.outputs["Points"], "Instance": dome, "Rotation": turn, "Scale": k.comb(k.mul(r_, rnd(.80, 1.10, 33)), k.mul(r_, rnd(.95, 1.55, 34)), k.mul(r_, .40))}).outputs[0]
    # the rear door and the quarter light stand in the same rain and have no driver to show (face attribute `rear_glass`, modules/taxi.py door_glass): twice as many fine drops as a door wears, and among them some that have run together. A scatter of
    # their own: the others keep their numbers, and with them their places and sizes, and the glass before the driver is as clear as it was
    rear = k.m("GREATER_THAN", k.n("GeometryNodeInputNamedAttribute", {"Name": "rear_glass"}, data_type="FLOAT").outputs["Attribute"], .5)
    more = []
    for many, seed, lo, hi, e, sub in ((REAR[0], 47, .0018, .0046, 2.0, ball), (REAR[1], 53, .0036, .0058, 1.4, dome)):
        q = k.n("GeometryNodeDistributePointsOnFaces", {"Mesh": gi["Geometry"], "Selection": rear, "Density": k.mul(k.step(k.noise(p, 9, 4, .6), .30, .62, .40, 1.0), many), "Seed": seed}, distribute_method="RANDOM")
        s_ = k.lerp(k.pow(rnd(0.0, 1.0, seed + 1), e), lo, hi)
        more.append(k.n("GeometryNodeInstanceOnPoints", {"Points": q.outputs["Points"], "Instance": sub, "Rotation": q.outputs["Rotation"], "Scale": k.comb(k.mul(s_, rnd(.82, 1.12, seed + 2)), k.mul(s_, rnd(.92, 1.45, seed + 3)), k.mul(s_, .52))}).outputs[0])
    # and the runs: a drop lets go, wanders down the skin it is on and stops, a thin torn tail behind a heavy head
    skin = k.n("GeometryNodeSeparateGeometry", {"Geometry": gi["Geometry"], "Selection": pick}, domain="FACE").outputs["Selection"]
    upright = k.mul(k.step(k.m("ABSOLUTE", nz), .86, .55), k.m("GREATER_THAN", z, .52))
    seed_ = k.n("GeometryNodeDistributePointsOnFaces", {"Mesh": gi["Geometry"], "Selection": pick, "Density": k.mul(k.mul(upright, k.sub(1.0, k.mul(screen, clean))), 26.0), "Seed": 5}, distribute_method="RANDOM").outputs["Points"]
    line = k.n("GeometryNodeCurvePrimitiveLine", {"Start": (0, 0, 0), "End": (0, 0, -1)}).outputs[0]
    L_ = k.add(.05, k.mul(k.pow(rnd(0.0, 1.0, 21), 1.8), .30))
    rows = k.n("GeometryNodeRealizeInstances", {"Geometry": k.n("GeometryNodeInstanceOnPoints", {"Points": seed_, "Instance": line, "Scale": k.comb(1.0, 1.0, L_)}).outputs[0]}).outputs[0]
    rows = k.n("GeometryNodeResampleCurve", {"Curve": rows, "Count": 28}).outputs[0]
    pp = k.n("GeometryNodeInputPosition").outputs[0]
    sc_ = lambda v, q: k.n("ShaderNodeVectorMath", {0: v, 1: q}, operation="MULTIPLY").outputs[0]
    wx = k.mul(k.sub(k.noise(sc_(pp, (31, 31, 17)), 1.0, 3, .6), .5), .034)
    led = k.n("ShaderNodeVectorMath", {0: pp, 1: k.comb(wx, k.mul(wx, .8), 0.0)}, operation="ADD").outputs[0]
    on = k.n("GeometryNodeProximity", {"Geometry": skin, "Sample Position": led}, target_element="FACES").outputs["Position"]
    rows = k.n("GeometryNodeSetPosition", {"Geometry": rows, "Position": on}).outputs[0]
    t = k.n("GeometryNodeSplineParameter").outputs["Factor"]
    torn = k.step(k.noise(sc_(pp, (90, 90, 62)), 1.0, 2), .40, .54, .22, 1.0)
    wide = k.mul(k.add(k.mul(k.lerp(k.pow(t, 1.5), .00045, .00125), torn), k.mul(k.step(t, .90, .985), .0013)), k.step(t, 1.0, .985))
    ring_ = k.n("GeometryNodeCurvePrimitiveCircle", {"Resolution": 6, "Radius": 1.0}).outputs[0]
    runs_ = k.n("GeometryNodeCurveToMesh", {"Curve": rows, "Profile Curve": ring_, "Scale": wide}).outputs[0]
    runs_ = k.n("GeometryNodeSetMaterial", {"Geometry": k.n("GeometryNodeSetShadeSmooth", {0: runs_}).outputs[0], "Material": M("rain_bead")}).outputs[0]
    both = k.n("GeometryNodeJoinGeometry")
    for q in (*more, ins, big, runs_):                        # the newest link comes first out of the join: these go in before the rest, and the rest keep their places in the row, by which each drop knows how bright its glint is (core/mats.py rain_glint)
        ng.links.new(q, both.inputs[0])
    k.set(go.inputs[0], both.outputs[0])
    return ng


def build(coll):
    # traffic that never comes near: platoons riding ahead of the double-decker and of TX4, 60 to 260 m off; and two stragglers behind TX3
    rr = random.Random(99)
    far = (("DECKER", [(12.5 + i * 8.6 + rr.uniform(-1, 1), .47 + rr.uniform(-.03, .03), 0) for i in range(20)]), ("TX3", [(-20.0, -.01, .15), (-46.5, .012, -.2)]),
           ("TX4", [(33.0 + i * 9.4 + rr.uniform(-1.7, 1.7), rr.uniform(.0, .045), rr.uniform(-.20, .20)) for i in range(17)]))      # no two drivers keep the same distance or hold quite the same line; .15 m between the lanes is all there is to play with, and as much between the near lane and the scooter parked at its kerb
    four = [(ax, sg * HALF) for ax in (AX_F, AX_R) for sg in (1, -1)]
    six = {nm: [(ax, sg * (yw - .035), drive.bus_tyre(rw, w_, sg)) for ax, w_ in axs for sg in (1, -1)] for nm, (rw, yw, axs) in WHEELS.items()}
    drive.warm({**{nm: four for nm in drive.CARS}, **six, **{(nm, *q): four for nm, spots in far for q in spots}})
    body, wh, hair = taxi.body(), taxi.wheel(), taxi.driver_hair()
    top, seats = taxi.roof_box(), {k: taxi.seats_badge(k) for k in ("front", "rear", "wing")}
    pl = {(v, e): plate(f"{v}_{e}", *((.24, .19) if v in ("vb", "tr", "wb", "ud", "rc") else (.36, .215))) for n, v in PLATES.items() for e in ("f", "r") if e == "r" or n in drive.CARS}      # only the cabs ever show their noses

    def child(me, name, root, m):
        o = inst(me, name, coll, Matrix())
        o.parent = root
        o.matrix_basis = m
        return o
    for nm in drive.CARS:
        root = bpy.data.objects.new(f"TAXI_{nm}", None)
        coll.objects.link(root)
        child(body, f"TAXI_{nm}_body", root, Matrix()); child(top, f"TAXI_{nm}_roofbox", root, Matrix())
        if nm in ("KF3627", "LD7281", "TX3", "TX4"):          # near enough to see that the man at the wheel has hair, and not a cap: one head of it for the four
            o = bpy.data.objects.new(f"TAXI_{nm}_hair", hair); coll.objects.link(o)
            o.parent = root
        if nm in ("KF3627", "LD7281"):                        # the two that come close
            w_ = child(body, f"BEADS_{nm}", root, Matrix())
            md = w_.modifiers.new("Beads", "NODES"); md.node_group, md.show_viewport = bpy.data.node_groups.get("GN_CoachBeads") or bead_nodes(), False      # without its beads this is a second copy of the coachwork: visibility rays pass it by name
            w_.visible_shadow = w_.visible_diffuse = False
        for k in ("front", "rear") + (("wing",) if nm == "LD7281" else ()):
            child(seats[k], f"TAXI_{nm}_seats_{k}", root, Matrix())
        drive_root(root, nm)
        pedal(bpy.data.objects[f"TAXI_{nm}_body"], nm)
        for ax, y in four:
            turn(child(wh, f"TAXI_{nm}_wheel{'F' if ax > 0 else 'R'}{'L' if y > 0 else 'R'}", root, T(ax, y, WH)), nm, ax, y)
        child(pl[PLATES[nm], "f"], f"TAXI_{nm}_plateF", root, frame(Vector((XF + .075, -.27, .462)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))))
        child(pl[PLATES[nm], "r"], f"TAXI_{nm}_plateR", root, frame(Vector((XR - .016, 0, .778)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for nm, me, x, z in (("MINIBUS", minibus(), -3.186, .890), ("DECKER", decker(), -5.616, .765)):
        o = inst(me, nm, coll, Matrix())
        drive_root(o, nm)
        pedal(o, nm)
        rw, _, axs = WHEELS[nm]
        for i, (ax, y, shoe) in enumerate(six[nm]):
            turn(child(bus_wheel(rw, axs[i // 2][1]), f"{nm}_wheel{i // 2}{'L' if y > 0 else 'R'}", o, T(ax, y, rw)), nm, ax, y, shoe)
        child(pl[PLATES[nm], "r"], nm + "_plateR", o, frame(Vector((x - .034, 0, z)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
    for nm, spots in far:
        t = drive.track(nm)
        flat = bpy.data.objects.new(f"PLATOON_{nm}", None)    # only the leader's way along the street is shared, never its nose-dive: every follower rides its own bit of road
        coll.objects.link(flat)
        flat.rotation_mode = "XYZ"
        bake(flat, "location", np.stack([t["x"], t["y"], 0 * t["x"]], 1), 2e-5); bake(flat, "rotation_euler", np.stack([0 * t["h"], 0 * t["h"], t["h"]], 1), 1e-6)
        for i, (dx, dy, dh) in enumerate(spots):
            o, who = child(body, f"FARCAR_{nm}_{i:02d}", flat, T(dx, dy, 0) @ Rz(dh)), (nm, dx, dy, dh)
            z, roll, pitch = drive.stand(who)
            o.rotation_mode = "XYZ"
            bake(o, "location", np.stack([0 * z + dx, 0 * z + dy, z], 1), 2e-5); bake(o, "rotation_euler", np.stack([roll, pitch, 0 * z + math.radians(dh)], 1), 5e-6)
            child(top, f"FARCAR_{nm}_{i:02d}_roofbox", o, Matrix())
            for ax, y in four:
                turn(child(wh, f"FARCAR_{nm}_{i:02d}_wheel{'F' if ax > 0 else 'R'}{'L' if y > 0 else 'R'}", o, T(ax, y, WH)), who, ax, y)
    sc, sv = scooter(), scooter("scooter_silver", 1)
    for i, (x, y, z, h) in enumerate(STANDS.get(i, q) for i, q in enumerate(SCOOTERS)):
        o = inst(sc if i else sv, f"SCOOTER_{i}", coll, T(x, y, z) @ Rz(h) @ Rx(-5 if i == 0 else 4))
        child(pl[PLATES[f"SCOOTER_{i}"], "r"], f"SCOOTER_{i}_plateR", o, frame(Vector((-.842, 0, .545)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))))
