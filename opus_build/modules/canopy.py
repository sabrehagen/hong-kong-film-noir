"""Overhead neon canopy. Signs are solved from the hero compositions (Gold
pixel -> world plane) so one physical set serves every shot. All plumb: only a
heading is ever given, never pitch or roll.

海鮮酒家 / JENEY LOBSTER SEAFOOD exists exactly once, far side, single-sided.
"""
import math, random
import numpy as np
from mathutils import Matrix, Vector
from core import paths, water, world as W
from core.geo import Geo, T, Rz, S, frame
from core.kit import Parts, cable, channel_letters, facing, letter_backs, place, regas, sign, spec, truss
from core.mats import M

SEAFOOD = dict(loc=(2.25, 12.20, 4.36), face=-113.0, k=.87)


WRIST, CLAWS = (.425, .345), ((.690, -.090), (.430, -.175), (.135, -.205))      # of the bat's right wing: where its finger bones start, and the points of the wing they run out to


def bat(s=1.0, n=6):
    """Outline of the pawnbroker's bat in XY, clockwise, wingspan 2*s: a head with two upright ears, clear in the dip between high wrists, arched wings, three scallops a side, a short round belly.
    Every stretch is one bend of the glass (a quadratic arc of n steps, or straight) between two kinks, and the kinks stay crisp, turned over a mandrel no thicker than the tube: ears, wrists, claws."""
    half = [((0, .222), None), ((.052, .232), None), ((.118, .400), (.075, .310)), ((.158, .222), (.156, .310)), ((.196, .112), (.158, .146)), (WRIST, (.330, .085)), ((1.0, .0), (.870, .375)),
            (CLAWS[0], (.830, .135)), (CLAWS[1], (.560, .070)), (CLAWS[2], (.300, .035)), ((0, -.262), (.085, -.262))]      # (kink, control point of the bend that leads to it)
    run, kinks = [half[0][0]], set()
    for (a, _), (b, c) in zip(half[:-1], half[1:]):
        run += [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, b)) for t in np.linspace(0, 1, n + 1)[1:]] if c else [b]
        kinks.add(len(run) - 1)
    out = run[:1]
    for i in range(1, len(run) - 1):
        K, e = np.array(run[i]), [np.array(run[j]) - run[i] for j in (i - 1, i + 1)]
        A, B = (K + d * min(.45, .018 / np.linalg.norm(d)) for d in e)
        out += [tuple(A), tuple(.25 * A + .5 * K + .25 * B), tuple(B)] if i in kinks else [run[i]]
    out.append(run[-1])
    return [(x * s, y * s) for x, y in out] + [(-x * s, y * s) for x, y in out[::-1][1:-1]]


def smooth(P, n=6):
    """Closed Catmull-Rom."""
    P = np.array(P); k = len(P); out = []
    for i in range(k):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % k], P[(i + 2) % k]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def ring(r, n=48):
    return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


GOURD = dict(k=.86, drop=1.68, face=-96, proud=(.028, .057))      # the one under the coin of Shot 03: size, how far its middle hangs below that of the coin, heading, back and face of its floating letter. Its lamp rakes it flatter than the hero sign is raked: this far off the board its shadow falls as far, for its size, as theirs


def own(name, other):
    """Material `name` of the library, or `other` where the library is older than it."""
    try:
        return M(name)
    except KeyError:
        return M(other)


def ngaap_tubes(g, x, y, k, slim=False, proud=(0, .040)):
    """押. `proud`: (back, face) of the letter over the board; with a back above 0 it floats, as on the hero sign (core/kit.py)."""
    lift, d = proud
    channel_letters(g, "ngaap", -.002, d, k, (x, y), slim=slim, lift=lift)
    if lift:
        letter_backs(g, "ngaap", -.002, lift, .006, k, (x, y))


COIN_Y, HOLE, FIELD = -.34, .102, .362                       # cash coin on the big one: middle, half its square hole, radius of its lettered field
BAT_S, BAT_K, BAT_Y = .69, 1.15, .298                         # half its span, how much taller it stands than its outline is drawn (one looks up at it), height of its middle: claws a hand inside the rim, belly 44 mm clear of the boss
WELL = ((.1370, .0220), (.1350, .0420), (.1290, .0640), (.1265, .0662), (.1170, .0668), (.1140, .0640), (.1010, .0420), (.0985, .0390))      # struck lip round the square hole, from its foot on the field to the edge of the shaft: half its width, height. A ridge with a bevel either way: whatever the lamp under the coin sends up, one of them throws it down into the lane
WELL_Z = .006                                                 # floor of the shaft, a good 55 mm under the crest: from the kerb its upper cheek hides a quarter of it
MOAT = .50                                                    # how deep the ground beside a struck stroke has to lie to have kept its black
BONE_R, BONE_Z = .0092, .006                                  # glass of the finger bones, and how far its middle lies over that of the outline: clear of the enamel, low enough that the lip of the tray still keeps its red off the leaf
BAT_Z, TRAY = .052, .039                                      # height of its glass over the coin, and of the blackened steel tray it burns in: the lip ends at the back of the tube, so most of its red goes out to the street and a good quarter of it (29 %, measured against no tray at all) lies on the gilt close by the wings


def struck(x, y):
    """0 to 1: how high 永興通寶 stands at coin points x, y (top, bottom, right, left of the hole), and how deep the punch has sunk the ground round it."""
    import OpenImageIO as oiio
    a = oiio.ImageBuf(f"{paths.TEX}/sign_coin_face.png").get_pixels(oiio.FLOAT)[::-1, :, 3]      # .74 m square, bottom row first
    n = a.shape[0]

    def soft(q, m):                                           # two box means of 2 m + 1 pixels
        for _ in range(4):
            c = np.cumsum(np.pad(q, ((m + 1, m), (0, 0)), mode="edge"), 0)
            q = ((c[2 * m + 1:] - c[:-2 * m - 1]) / (2 * m + 1)).T
        return q
    face = np.clip(soft(a, 1) * 1.7 - .62, 0, 1)              # the stroke a hair leaner than it is drawn, so that the counters of 寶 (twenty strokes in a hand's breadth) stay open
    crown = soft(a, max(1, round(.0040 / .74 * n)))           # and rounded over its back: a flat top is one mirror, and with the lamp under the coin in it 寶 was one glare
    moat = np.clip(soft(a, max(1, round(.0070 / .74 * n))) * 2.6, 0, 1) * (1 - face)
    face = face * (.62 + .38 * crown)
    i, j = np.clip((y - COIN_Y + .37) / .74 * n - .5, 0, n - 1.001), np.clip((x + .37) / .74 * n - .5, 0, n - 1.001)
    i0, j0 = i.astype(int), j.astype(int); u, v = i - i0, j - j0
    at = lambda q: (q[i0, j0] * (1 - v) + q[i0, j0 + 1] * v) * (1 - u) + (q[i0 + 1, j0] * (1 - v) + q[i0 + 1, j0 + 1] * v) * u
    return at(face), at(moat)


def coin():
    """Hammered gilt coin, cash-coin boss and a red bent-tube bat."""
    g = Geo()
    gl = M("gold_leaf")
    R = .82
    from mathutils import noise
    g.lathe([(R - .058, .021), (R - .050, .0265), (R - .004, .0285), (R + .010, .0215), (R + .02, .007), (R + .02, -.16), (.0001, -.16)], gl, 96)      # the rim under the gold tube stands as high as the sheet that runs out on to it: no step for the lamp to throw a black crescent from
    bt = np.array([(x, y * BAT_K + BAT_Y) for x, y in bat(BAT_S)])
    e0, e1 = bt, np.roll(bt, -1, 0)
    na, nr = 560, 150                                          # beaten disc: dents, a raised bat and the cash-coin boss, all one skin
    A, Q = np.meshgrid(np.linspace(0, 2 * math.pi, na + 1), np.linspace(.002, 1, nr) ** .75 * (R - .05), indexing="ij")
    X, Y = Q * np.cos(A), Q * np.sin(A)
    d, y0, y1 = e1 - e0, e0[:, 1], e1[:, 1]
    def outline(X, Y):                                         # how far from the outline of the bat, and is it inside
        p = np.stack([X, Y], -1)[..., None, :]
        t = np.clip(((p - e0) * d).sum(-1) / (d * d).sum(-1), 0, 1)
        cr = ((y0 > p[..., 1]) != (y1 > p[..., 1])) & (p[..., 0] < (e1[:, 0] - e0[:, 0]) * (p[..., 1] - y0) / np.where(y1 == y0, 1e-9, y1 - y0) + e0[:, 0])
        return np.sqrt((((p - e0) - t[..., None] * d) ** 2).sum(-1)).min(-1), cr.sum(-1) % 2 == 1
    dist, ins = map(np.concatenate, zip(*(outline(X[i:i + 16], Y[i:i + 16]) for i in range(0, len(X), 16))))      # sixteen spokes at a time: all 561 against every edge at once took 269 MB an array
    ins &= dist > .004                                         # enamel stops under the glass
    rise = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
    def beaten(x, y):                                          # planishing-hammer facets: shallow bowls meeting in soft ridges
        s = 7.5
        w = Vector((x * s + .35 * noise.noise(Vector((x * 5, y * 5, 2))), y * s, 1.3))
        d1, d2 = noise.voronoi(w)[0][:2]
        return .016 * min(1, d1 / .75) ** 2 - .006 * math.exp(-((d2 - d1) / .10) ** 2) + .007 * noise.noise(Vector((x * 3, y * 3, 7)))
    skin = lambda X, Y: np.array([[beaten(x, y) for x, y in zip(u, v)] for u, v in zip(X, Y)])
    Z = skin(X, Y)
    e = rise((Q / (R - .05) - .955) / .045)                     # a low struck rim: it is a flat medallion, not a dish, and the sheet is dressed down on to it all round
    Z = (Z + .012 * rise(Q / (R - .05) * 16 - 15)) * (1 - e) + .0262 * e
    ribs = .006 * np.abs(np.sin(np.arctan2(Y - BAT_Y - .28 * BAT_K, np.abs(X) + 1e-6) * 9))
    Z += np.where(ins, .026 * rise(dist / .040) - ribs * rise(dist / .05), 0)
    def boss(Z, X, Y):                                         # 28 mm proud of the coin, a raised ring round its edge, the hammering all but polished out of it
        qc = np.hypot(X, Y - COIN_Y)
        up = rise((.375 - qc) / .010)
        return Z * (1 - .85 * up) + .028 * up + .022 * rise((qc - .300) / .012) * rise((FIELD - qc) / .012)
    Z = boss(Z, X, Y) - .009 * rise((.356 - np.hypot(X, Y - COIN_Y)) / .010)      # the skin sinks away under the lettered field laid on it
    cell = ins[:-1, :-1] & ins[1:, 1:]
    cut = np.maximum(np.abs(X), np.abs(Y - COIN_Y)) < .118     # nothing behind the square hole but its shaft
    g.grid(np.stack([X, Y, Z], -1), gl, mask=~cell & ~(cut[:-1, :-1] & cut[1:, :-1] & cut[:-1, 1:] & cut[1:, 1:])); g.grid(np.stack([X, Y, Z], -1), M("bat_red"), mask=cell)      # the bat is enamelled over the gilt
    g.tube([(x, y, .07) for x, y in ring(R - .015, 64)], .010, M("neon_coin"), 7, closed=True)
    cy = COIN_Y
    g.lathe([(.3640, .0310), (.3760, .0265), (.3830, .0130), (.3835, -.0120)], M("bronze_dark"), 96, T(0, cy, 0))      # blackened bevel where boss and coin meet
    well(g, cy)
    A, Q = np.meshgrid(np.linspace(-.37, .37, 289), np.linspace(cy - .37, cy + .37, 289), indexing="ij")      # the lettered field: cells of 2.6 mm of the same gilt, 永興通寶 standing 10 mm out of a ground sunk 6 mm round every stroke
    face, moat = struck(A, Q)
    ok = (np.maximum(np.abs(A), np.abs(Q - cy)) > HOLE) & (np.hypot(A, Q - cy) <= FIELD)
    P, ok = np.stack([A, Q, boss(skin(A, Q), A, Q) + .0015 + .010 * face - .0060 * moat], -1), ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
    mid = lambda q: (q[:-1, :-1] + q[1:, :-1] + q[:-1, 1:] + q[1:, 1:]) / 4
    sunk = (mid(moat) > MOAT) & (mid(face) < .30)             # what the punch sank has never been rubbed bright: blackened like the bevel round the boss, a dark edge to every stroke whichever way the lamp lies
    g.grid(P, gl, mask=ok & ~sunk); g.grid(P, M("bronze_dark"), mask=ok & sunk)
    g.tube([(x, y, BAT_Z) for x, y in bt], .0108, M("neon_bat"), 10, closed=True)
    lip = [offset(bt, d) for d in (.0165, .0205)]             # the tray: a wall of blackened steel right round the glass, standing on the leaf. What burns inside it shows red, what lies outside stays gold
    g.grid(np.stack([np.column_stack([lip[i], np.full(len(bt), z)]) for i, z in ((0, -.012), (0, TRAY), (1, TRAY), (1, -.012))], 1), M("trim_black"), smooth=False, closed_u=True)
    q = lambda x, y, z=.009: np.array((x * BAT_S, y * BAT_S * BAT_K + BAT_Y, BAT_Z + z))
    for sx in (-1, 1):                                       # finger bones: glass nearly as stout as that of the outline, fanning out from the wrist to the points of the wing, where it turns down through the enamel. Two a wing, as in Gold
        for (x, y), bow in zip(CLAWS[:2], (.040, .018)):
            a, b = q(sx * WRIST[0], WRIST[1], BONE_Z), q(sx * x, y, BONE_Z)
            P = [a * (1 - t) + b * t + np.array((sx * bow, 0, .004)) * math.sin(math.pi * t) for t in np.linspace(.045, .955, 12)]
            g.tube([P[0] - (0, 0, .020), P[0] - (0, 0, .004), *P[1:-1], P[-1] - (0, 0, .004), P[-1] - (0, 0, .020)], BONE_R, M("neon_bat"), 10)
        g.tube([q(sx * .046, .096), q(sx * .070, .106), q(sx * .094, .122)], .0066, M("neon_bat"), 6)      # his eyes, two dashes of glass
    return g


def well(g, cy):
    """The square hole of the cash coin: a struck lip of the same gilt with a bevel down into the hole, and the blackened shaft behind it. Every side is beaten by hand: none of its edges runs quite true."""
    r, n = random.Random(408), 9
    u = np.linspace(-1, 1, n + 1)[:-1]
    sq = np.array([(t, -1) for t in u] + [(1, t) for t in u] + [(-t, 1) for t in u] + [(-1, -t) for t in u], float)
    wob = np.array([[r.uniform(-1, 1) for _ in range(2)] for _ in sq])
    ring_ = lambda h, z, k: np.column_stack([sq * (h + k * .0010 * wob[:, :1]) + (0, cy), z + k * .0009 * wob[:, 1]])
    lip = np.stack([ring_(h, z, 0 < i < len(WELL) - 1) for i, (h, z) in enumerate(WELL)])
    g.grid(lip, M("gold_leaf"), smooth=False, closed_v=True, flip=True)
    h, z = WELL[-1]
    g.grid(np.stack([ring_(h, z, 0), ring_(h - .002, WELL_Z, 0)]), M("bronze_dark"), smooth=False, closed_v=True, flip=True)
    g.quad(*((x * h, cy + y * h, WELL_Z + .0005) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))), M("bronze_dark"))


def offset(P, d):
    """Closed clockwise outline moved d outwards, mitred at its kinks (never more than two and a half times d)."""
    P = np.asarray(P, float)
    e = np.roll(P, -1, 0) - P
    n = np.stack([-e[:, 1], e[:, 0]], -1) / np.linalg.norm(e, axis=1, keepdims=True)      # of the edge that leaves each point; its left is the outside
    m = n + np.roll(n, 1, 0)
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6)
    return P + m * d / np.maximum((m * n).sum(1, keepdims=True), .4)


def inset(P, d, flat=9):
    """Closed counter-clockwise outline moved d inwards, its normals smoothed over `flat` points: a second tube bent alongside the first, never across it."""
    P = np.array(P)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    n = np.stack([-t[:, 1], t[:, 0]], -1)
    n = sum(np.roll(n, s, 0) for s in range(-(flat // 2), flat // 2 + 1))
    return [tuple(q) for q in P + n / np.linalg.norm(n, axis=1, keepdims=True) * d]


def gourd_line(k):
    """Outline of the gourd, counter-clockwise."""
    out = [(0, .86), (.12, .825), (.172, .72), (.138, .605), (.108, .545), (.155, .500), (.29, .488), (.43, .515), (.56, .505), (.66, .425), (.700, .30), (.665, .165), (.585, .075), (.555, -.04), (.585, -.18), (.57, -.35), (.48, -.53), (.31, -.67), (.14, -.735), (0, -.75)]      # stopper, two round shoulders, a waist, the belly
    P = smooth([(x * k, y * k) for x, y in out] + [(-x * k, y * k) for x, y in out[::-1][1:-1]], 6)
    A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    return P if A > 0 else P[::-1]


def gourd(k=1.0, tube_mat="neon_green_gourd", slim=False, glass=1.0, proud=(0, .040), board="board_paint"):
    """押 inside the pawnbroker's gourd: green double border on a dark board. `tube_mat`: regas() (core/kit.py) knows both greens. `slim`: see channel_letters; `proud`: see ngaap_tubes.
    `glass`: thickness of the green tubes over the 23 mm they are everywhere else; their backs keep the same distance from the board. `board`: what it is painted with. "gourd_enamel" is near-black and carries the
    red glow and the shadow of the floating letter: it is drawn for GOURD and fits no other (core/mats.py)."""
    g, P = Geo(), gourd_line(k)
    big = [(x * 1.07, y * 1.06) for x, y in P]
    g.prism(big, .16, M("steel_case"), T(0, 0, -.16))
    g.prism([(x * 1.03, y * 1.03) for x, y in P], .006, own(board, "board_paint"))
    for q in (P, inset(P, .048 * k)):                         # .92 of the outline: one glass inside the other
        g.tube([(x, y, .055 - .0115 * (1 - glass)) for x, y in q], .0115 * glass, M(tube_mat), 10, closed=True)
    ngaap_tubes(g, 0, -.03 * k, .96 * k, slim, proud)
    return g


def bat_ring(wing=.72, r=.44, col="gold", bcol="red", board="board_paint"):
    """Bat over a ringed 押: the alley-mouth and corridor pawn signs. `col` "gold_dim": gold glass turned down, for the small ring, whose two tubes stand so close about the letter that at full strength they drown it. `board`: "pawn_board" is the matt one that goes with them."""
    g, bd = Geo(), own(board, "board_paint")
    g.lathe([(.0001, 0), (r + .05, 0), (r + .06, -.03), (r + .06, -.13), (.0001, -.13)], bd, 48)
    for q in (r, r - .045):
        g.tube([(x, y, .05) for x, y in ring(q, 56)], .0088, own("neon_" + col, "neon_gold"), 7, closed=True)
    ngaap_tubes(g, 0, 0, r * 1.58)                            # Gold's proportion, two thirds of the ring: at r = .40 its glass reaches .291, the inner ring begins at .346 (.436 and .546 at .60)
    y0 = r + .310 * wing                                      # the one outline of coin() again, its belly 20 mm behind the edge of the ring's board and clear of the ring's glass
    B = [(x, y + y0) for x, y in bat(wing)]
    g.prism(B[::-1], .05, bd, T(0, 0, -.06))
    g.tube([(x, y, .05) for x, y in B], .0095, M("neon_" + bcol), 7, closed=True)
    for sx in (-1, 1):
        for (x, y), bow in zip(CLAWS[:2], (.05, .02)):
            g.tube([(sx * WRIST[0] * wing, y0 + WRIST[1] * wing, .05), (sx * ((WRIST[0] + x) / 2 + bow) * wing, y0 + (WRIST[1] + y) / 2 * wing, .052), (sx * x * wing, y0 + y * wing, .05)], .006, M("neon_" + bcol), 5)
    return g


# The masonry of both building lines, as modules/farside.py, nearside.py and home.py lay it out: where a house begins (x), its width, its lowest floor band, storey height, storeys, window bay
# (0: drawn by lot there, only the spandrels are sure). Between -2.9 and .35 on the far side there is the mouth of the alley, and no wall
HOUSES = dict(far=((-34, 18, 3.7, 3.1, 7, 0), (-16, 11.1, 4.6, 3.05, 8, 1.88), (-4.9, 2.0, 4.6, 3.05, 2, 1.5), (.35, 7.95, 3.6, 3.05, 9, 1.92), (8.3, 7.6, 3.6, 3.1, 7, 1.85), (15.9, 72, 3.7, 3.1, 6, 0)),
              near=((-36, 28, 3.7, 3.05, 7, 0), (-7.5, 9.76, 3.9, 3.05, 6, 0), (2.27, 7.2, 3.7, 3.05, 7, 1.95), (9.47, 9.0, 3.7, 3.05, 7, 1.95), (18.47, 71, 3.7, 3.05, 7, 0)))


def front(side, x):
    """y of the wall at x: the far line is straight, the near one turns back along the chamfer of #408 and drops behind it."""
    return W.WALL_F if side == "far" else -2.25 if x < -7.6 else min(W.WALL_N, x * W.U[1] / W.U[0])


def moor(side, x, z, slide=True, m=.12):
    """The nearest masonry to (x, z) on a building line, as a point 40 mm inside it: a pier or a spandrel, m clear of every window opening, never the open mouth of the alley, never the sky over a roof.
    `slide`: it may go aside to the next pier; if not, only up or down to the spandrel."""
    best = None
    for x0, w, z0, fh, n, bay in HOUSES[side]:
        u, v = min(max(x, x0 + m), x0 + w - m), min(max(z, z0), z0 + n * fh + .55)
        f, q = divmod(v - z0, fh)
        opts, a, b = [(u, v)], .85 - m, 2.27 + m              # an opening reaches from .85 to 2.27 m over its floor
        if f < n and a < q < b:
            opts = [(u, v + (a if q - a < b - q else b) - q)]
            if bay and slide:
                k, half = int((w - .5) / bay), min(1.45, bay - .42) / 2 + m
                s = (u - x0 - (w - k * bay) / 2) / bay
                c = x0 + (w - k * bay) / 2 + (min(max(math.floor(s), 0), k - 1) + .5) * bay      # middle of the window that is in the way, if it is
                opts += [(u, v)] if abs(u - c) >= half else [(c + (half if u > c else -half), v)]
        for p in opts:
            d = math.hypot(p[0] - x, p[1] - z)
            if best is None or d < best[0]:
                best = d, p
    x, z = best[1]
    return Vector((x, front(side, x) + (.04 if side == "far" else -.04), z))


def shoe(g, p, along, d, r=.017, up=(0, 0, 1)):
    """What closes the end of a lattice girder of width d at p: a welded square that ties its four chords to each other and to the post, stanchion or sign that stands between them."""
    x = Vector(along).normalized()
    y = Vector(up).cross(x)
    y = (y if y.length > .05 else Vector((0, 1, 0)).cross(x)).normalized()
    z, p, q = x.cross(y), Vector(p), d / 2 + r * .6           # the axes of truss() (core/kit.py)
    for i in (-1, 1):
        g.cyl(p + y * q + z * (d / 2 * i), p - y * q + z * (d / 2 * i), r * .86, M("steel_rust"), 6, smooth=False)
        g.cyl(p + z * q + y * (d / 2 * i), p - z * q + y * (d / 2 * i), r * .80, M("steel_rust"), 6, smooth=False)


def wall_plate(g, side, x, z, w, bolt=.009):
    """The steel a girder or a guy rod is bolted to the masonry with: a square w wide on the face of the wall, a bolt by the middle of each side, clear of the chords. No wider than moor() keeps from the windows."""
    y, o = front(side, x), -1 if side == "far" else 1         # o: out of the wall
    g.box((x, y + o * .004, z), (w, .012, w), M("steel_rust"), bev=.003)
    for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        u, v = x + i * w * .39, z + j * w * .39
        g.cyl((u, y, v), (u, y + o * (.010 + bolt), v), bolt, M("steel_rust"), 6)


def across(g, z, yl, yr, d=.22, r=.014):
    """A light lattice girder from cheek to cheek of the alley mouth, yl and yr deep on its left and right: behind every sign of the look-up, in front of nothing but the sky. Both ends run 40 mm into the masonry
    of the corner pier, through a welded shoe and a bolted plate. Returns the point at t (0 left, 1 right) on its lower front chord."""
    a, b = Vector((W.ALLEY[0], yl, z)), Vector((W.ALLEY[1], yr, z))
    u, w = (b - a).normalized(), d + .07
    truss(g, a - u * .04, b + u * .04, d, None, "steel_rust", r)
    for p, o in ((a, 1), (b, -1)):
        shoe(g, p + u * (o * .022), u, d, r)
        g.box((p.x + o * .004, p.y, z), (.014, w, w), M("steel_rust"), bev=.003)
        for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            q = Vector((p.x, p.y + i * w * .41, z + j * w * .41))
            g.cyl(q, q + Vector((o * .021, 0, 0)), .009, M("steel_rust"), 6)
    return lambda t: a + (b - a) * t + Vector((0, -d / 2, -d / 2))


def transformers(g, m, w, h, depth):
    """Seats for the two transformer cases on the blank back of a sign and ends for their leads (the cases and the leads are those of core/kit.py sign(), which stand 35 mm off the steel): a pair of channels from rail to rail behind each case,
    an ear with its bolt over and under it on either channel, and a gland box under the lower edge that takes the lead in. m: the sign's own frame; depth: of its case."""
    st, zb = M("steel_rust"), -depth - .006
    for x in (-.22, .27):
        for sx in (-1, 1):
            u = x * w + sx * .115
            g.box((u, -.18 * h, zb - .0165), (.038, .36 * h + .020, .041), st, m, bev=.003)
            for sy in (-1, 1):
                v = -.18 * h + sy * .124
                g.box((u, v, zb - .040), (.044, .052, .009), st, m, bev=.002)
                g.cyl(m @ Vector((u, v + sy * .010, zb - .040)), m @ Vector((u, v + sy * .010, zb - .054)), .008, M("steel_dark"), 6)
        g.box((x * w + .2, -h * .5 - (.02 * h + .010) / 2 + .003, zb - .018), (.085, .02 * h + .022, .052), M("steel_case"), m, bev=.004)


def hang(coll, name, me, loc, face, wall_y=None, w=1.0, h=1.0, dbl=True, k=1.0, slim=False, depth=.30, case=False, disc=0.0):
    """Place a sign and carry it on lattice arms back to its own building. `depth`: how far behind its face its back lies; `case`: it is one of core/kit.py sign(), with transformers on the back; `disc`: it is round, of this radius, and hangs in a square frame."""
    o = place(me, "SIGN_" + name, coll, loc, face)
    o.matrix_world = o.matrix_world @ S(k)
    if wall_y is None:
        return o
    g = Geo()
    m = o.matrix_world
    if slim:                                                  # single outrigger pipe and a stay, for small signs
        a = m @ Vector((0, h * .5, -.10))
        g.cyl(a, (a.x + .02, wall_y, a.z + .02), .024, M("steel_rust"), 10); g.cyl((a.x, a.y, a.z), (a.x, wall_y, a.z + .9), .008, M("steel_dark"), 6)
        for xx in (-.12, .12):
            q = m @ Vector((xx / k, h * .42, -.10)); g.cyl(q, (q.x, q.y, a.z), .010, M("steel_rust"), 6)
        g.obj("TRUSS_" + name, coll)
        return o
    side = "far" if wall_y > W.LANE_Y else "near"
    for zz in ((h * .42, -h * .42) if dbl else (h * .5 + .12,)):
        A = [m @ Vector((xx, zz, -min(.30, depth + .004) if dbl else -.25)) for xx in (-w * .38, w * .38)]      # from the back of the case itself, whatever its depth, or from the rail along its top
        B = [moor(side, a.x, a.z) for a in A]                 # each arm runs back to masonry: over the mouth of the alley to its nearer corner, over a roof down to the parapet
        if abs(B[0].x - B[1].x) < .24:                        # both to one corner: the arm that starts nearer to it lands a hand further in, so they never cross
            i = min((0, 1), key=lambda i: abs(A[i].x - B[i].x))
            B[i].x += math.copysign(.24, B[i].x - A[1 - i].x)
        for a, b in zip(A, B):
            at = [(z0, fh) for x0, wd, z0, fh, n, _ in HOUSES[side] if x0 <= a.x <= x0 + wd and a.z <= z0 + n * fh + .8]
            post = False
            if at:                                            # where there is a house it runs straight back: aside, it would come round in front of a sign that hangs across the street
                if a.z > at[0][0] and math.hypot(a.x - b.x, a.z - b.z) > .01:      # to a window: a stanchion stands across the opening there, bolted to the spandrels over and under it
                    z0, fh = at[0]
                    f, y = z0 + (a.z - z0) // fh * fh, front(side, a.x)
                    g.cyl((a.x, y, f + .62), (a.x, y, f + 2.50), .026, M("steel_rust"), 8)
                    post = True
                b.x, b.y, b.z = a.x, front(side, a.x) + (.04 if side == "far" else -.04), a.z
            if abs(wall_y - a.y) > .25:                       # both ends of every arm are closed: on the sign, and on the stanchion or the wall
                truss(g, a, b, .22, None, "steel_rust", .017)
                shoe(g, a, b - a, .22)
                shoe(g, a + (b - a) * ((front(side, b.x) - a.y) / (b.y - a.y)), b - a, .22)
                if not post:
                    wall_plate(g, side, b.x, b.z, .26)
    zr, zu = (-depth - .10, -depth - .02) if disc else (-.16, -.16)      # the rail along the top, and the uprights under it: in the case of a box, right behind the back of a disc
    a, b = m @ Vector((-w * .5, h * .5 + .10, zr)), m @ Vector((w * .5, h * .5 + .10, zr))
    truss(g, a, b, .18, None, "steel_rust", .015)
    shoe(g, a, b - a, .18, .015); shoe(g, b, b - a, .18, .015)
    for xx in (-w * .45, w * .45):                           # guy rods to the wall above
        a = m @ Vector((xx, h * .5, zu))
        q = moor(side, a.x + .3 * (1 if xx < 0 else -1), a.z + abs(wall_y - a.y) * .8 + .4, False)
        g.cyl(a, q, .009, M("steel_dark"), 6)
        wall_plate(g, side, q.x, q.z, .07, .005)
        c = m @ Vector((xx, -h * .5, zu))
        g.cyl(m @ Vector((xx, h * .5 + .20, zu)) if disc else a, c, .02, M("steel_rust"), 6)
    if disc:                                                  # a round sign does not reach the corners of its frame: a sill closes that, and two bars across its back carry it, cleated on
        g.cyl(m @ Vector((-w * .45 - .03, -h * .5 + .03, zu)), m @ Vector((w * .45 + .03, -h * .5 + .03, zu)), .02, M("steel_rust"), 6)
        for yy in (-h * .42, h * .42):
            g.cyl(m @ Vector((-w * .45 - .03, yy, -depth - .012)), m @ Vector((w * .45 + .03, yy, -depth - .012)), .018, M("steel_rust"), 6)
            e = math.sqrt(max(disc * disc - yy * yy, 0)) * .72
            for xx in (-e, 0, e):
                g.box((xx, yy, -depth - .006), (.060, .090, .016), M("steel_rust"), m, bev=.003)
    if case:
        transformers(g, m, w, h, depth)
    g.obj("TRUSS_" + name, coll)
    return o


def strip_lamp(coll, name, o, h, x, y, L=.60):
    """A two-foot cool-white tube over the face of a painted box, on two straps hooked over its top edge: housing behind the glass, lamp-holders, a flex back into the case.
    `y`: height of the tube in the sign's own frame, clear of the lettering; nothing of it touches the face or the lattice behind the top edge."""
    g = Geo()
    sc, al = M("steel_case"), M("alu")
    g.box((x, y + .012, .052), (L + .080, .048, .030), sc, bev=.004)
    g.cyl((x - L / 2, y, .088), (x + L / 2, y, .088), .013, M("tube_cool"), 12)
    for sx in (-1, 1):
        g.cyl((x + sx * (L / 2 - .016), y, .088), (x + sx * (L / 2 + .002), y, .088), .0138, al, 12)
        g.box((x + sx * (L / 2 + .012), y + .002, .082), (.018, .034, .046), sc, bev=.003)
        xx, top = x + sx * L * .33, h / 2 + .008
        g.box((xx, top, .012), (.024, .005, .104), sc)
        g.box((xx, (top + y + .030) / 2, .0615), (.024, top - y - .030 + .005, .005), sc)
    e = x + L / 2 + .040
    g.tube([(e - .012, y + .014, .052), (e + .035, y + .030, .050), (e + .050, h / 2 - .02, .040), (e + .048, h / 2 + .012, .010), (e + .045, h / 2 + .012, -.040)], .0045, M("cable"), 6)
    return g.obj("LAMP_" + name, coll, o.matrix_world.copy())


TIES = ((12.35, 14.20, 14.20, .22), (9.30, 14.60, 14.20, .22), (7.76, 14.60, 14.20, .16))      # height, how deep in the alley its left and right ends stand, width of the girder
STRIPS = {"bank_v": (-.02, .885), "mingwah_l": (.03, .425)}      # x and y of the tube on its box, metres from the middle of the face
FACES = []                                                    # lettered faces the Shot 03 look-up has to read


def lettered(o, w, h):
    q = [W.project(906, o.matrix_world @ Vector((x * w / 2, y * h / 2, .03))) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    FACES.append((np.array([p[:2] for p in q]), max(p[2] for p in q)))
    return o


def crosses(a, b, pad=10, sag=0.0):
    """Does steel from a to b (or a cable that sags) pass in front of a lettered face in the look-up?"""
    for t in np.linspace(0, 1, 40):
        x, y, d = W.project(906, [p + (q - p) * t - (sag * 4 * t * (1 - t) if i == 2 else 0) for i, (p, q) in enumerate(zip(a, b))])
        for q, near in FACES:
            e = np.roll(q, -1, 0) - q
            s = e[:, 0] * (y - q[:, 1]) - e[:, 1] * (x - q[:, 0])
            n = np.hypot(*e.T) * pad
            if 0 < d < near and ((s > -n).all() or (s < n).all()):
                return True
    return False


def shades(a, b, sag):
    """Does a cable from a to b, close by, draw its own shadow over the letters of the hero sign? There shall be no line there but theirs."""
    from core.rig import LIGHTS
    lamp = Vector(next(l[2] for l in LIGHTS if l[0] == "sign_key"))
    m, k = facing(SEAFOOD["loc"], SEAFOOD["face"]).inverted(), SEAFOOD["k"]
    o = m @ lamp
    for t in np.linspace(0, 1, 160):
        p = m @ Vector([p_ + (q - p_) * t - (sag * 4 * t * (1 - t) if i == 2 else 0) for i, (p_, q) in enumerate(zip(a, b))])
        if 0 < p.z < 1.5:
            f = o.z / (o.z - p.z)
            x, y = o.x + (p.x - o.x) * f, o.y + (p.y - o.y) * f
            if abs(x) < 2.16 * k and -.42 * k < y < .78 * k:
                return True
    return False


def rooms():
    """The cages that stand out further than a cable is carried clear of the wall (modules/farside.py BUILT_OUT), as boxes: lowest corner, highest corner."""
    from modules.farside import BUILT_OUT
    for (x0, w, z0, fh, _, bay), out in zip(HOUSES["far"][3:5], BUILT_OUT.values()):
        ww = min(1.45, bay - .42)
        for (f, b), d in out.items():
            x, z = x0 + (w - int((w - .5) / bay) * bay) / 2 + b * bay + (bay - ww) / 2, z0 + f * fh + .85
            yield Vector((x - .25, W.WALL_F - d - .15, z - .18)), Vector((x + ww + .25, W.WALL_F, z + 1.65))


def hook(side, p, posts=()):
    """What the end of a slack cable near p is made off to: (the point, where its own bar leaves the wall or None). The nearest post or bracket head within reach, or else a bar let into the masonry for it,
    long enough to hold the cable clear of the window cages and air conditioners."""
    p = Vector(p)
    q = min((Vector((x, y, min(max(p.z, z0), z1))) for x, y, z0, z1 in posts), key=lambda q: (q - p).length, default=None) if side == "far" else None
    if q is not None and (q - p).length < 1.2:
        return q, None
    a = moor(side, p.x, p.z)
    y = front(side, a.x)
    return Vector((a.x, y + math.copysign(min(max(abs(p.y - y), .64), .95), W.LANE_Y - y), a.z)), a


def outrigger(g, side, a, q):
    """The bar a cable is tied to, from masonry at a to the cable at q, the stay that holds it up or props it, and the upright on the wall that both are bolted to."""
    g.cyl(a, q + (q - a).normalized() * .03, .013, M("steel_rust"), 6)
    s = min((moor(side, a.x, a.z + e, False) for e in (.42, -.42)), key=lambda s: abs(abs(s.z - a.z) - .42))
    g.cyl(s, a + (q - a) * .86, .007, M("steel_rust"), 5)
    y, e = front(side, a.x), math.copysign(.06, s.z - a.z)
    g.cyl((a.x, y, a.z - e), (a.x, y, s.z + e), .015, M("steel_rust"), 6)
    for z in (a.z, s.z):
        wall_plate(g, side, a.x, z, .10, .006)


def solve(frame_no, px, py, axis, v):
    return W.unproject(frame_no, px, py, axis, v)[0]


def build(coll):
    from core.rig import LIGHTS
    parts = Parts()
    YF = W.WALL_F
    me = lambda n, d=.26, **k: parts.get(("s", n), lambda: sign(n, d, **k).mesh("sign_" + n, 35))
    # --- the hero, once -----------------------------------------------------
    o = hang(coll, "SEAFOOD_JENEY_LOBSTER", me("seafood", .34), SEAFOOD["loc"], SEAFOOD["face"], YF, 4.6, 1.95, k=SEAFOOD["k"], depth=.34, case=True)
    g = Geo()                                                 # the rain on it is an object of its own (water.on_face), nothing of the sign: what the shower left everywhere, and the drops that hang about the strokes
    g.add(*water.rain_mesh(4.6, 1.95, "enamel", 7, .05, SEAFOOD["k"])[:2], M("rain_bead"), None, True)
    g.obj("RAIN_SEAFOOD", coll, o.matrix_world.copy(), crease=180).visible_shadow = False
    # --- Shot 03 canyon, far side buildings -------------------------------------
    for n, px, py, y, face, dy in (("kamwah_big", 270, 300, 11.6, -55, 0), ("siumei_v", 455, 112, 12.3, -50, 0), ("wingon_v", 588, 366, 12.0, -66, 0),
                                   ("bank_v", 1165, 285, 12.2, -124, 0), ("mingwah_l", 1435, 175, 12.3, -120, 0), ("clock_l", 1115, 520, 12.0, -106, 0)):
        p = solve(906, px, py, 1, y)
        s = spec(n)
        k = .88 if n == "kamwah_big" else 1
        o = lettered(hang(coll, n, me(n, .30), p, face, YF, s["w"], s["h"], dbl=s["h"] < 1.5, k=k, case=True), s["w"], s["h"])
        if n in STRIPS:
            strip_lamp(coll, n, o, s["h"], *STRIPS[n])
    hang(coll, "ice_l", me("ice_l", .28), (-4.45, 12.5, 6.68), -68, YF, 1.75, 1.0, depth=.28, case=True)      # above the Shot 01/04 frame line
    p = solve(906, 760, 268, 1, 11.9)
    lettered(hang(coll, "pawn_coin", coin().mesh("pawn_coin", 35), p, -92, YF, 1.5, 1.5, depth=.16, disc=.84), 1.4, 1.4)
    q = (p[0], p[1], p[2] - GOURD["drop"])
    lettered(place(gourd(GOURD["k"], glass=.84, proud=GOURD["proud"], board="gourd_enamel").mesh("pawn_gourd", 35), "SIGN_pawn_gourd", coll, q, GOURD["face"]), 1.2, 1.3)      # a finer stroke than the other two gourds: beside the coin the full tube bled into one fat green band
    g = Geo()
    for sx in (-.3, .3):
        g.cyl((p[0] + sx, p[1] + .1, p[2] - .6), (p[0] + sx, p[1] + .1, p[2] - 1.3), .012, M("steel_dark"), 6)
    # what ties the two to the street: three girders across the alley mouth behind them, over the coin, where it meets the gourd, and behind the belly of the gourd. Their heights are the ones at which no steel
    # crosses a lit window of the skyline at f906: found with the matrix of the scene camera, which its sway holds 9 px off W.project(). Two rods carry the frame of the coin from the top one, a strut stays the gourd to the bottom one
    top, _, low = (across(g, *q) for q in TIES)
    mc, mg = facing(p, -92), facing(q, GOURD["face"])
    for x, t in ((-.66, .62), (.66, .93)):
        a, b = mc @ Vector((x, .85 + .09, -.26)), top(t)
        g.cyl(a, b, .009, M("steel_dark"), 6)
        for e in (a, b):
            g.box(tuple(e), (.050, .050, .030), M("steel_rust"), bev=.003)
    a, b = mg @ Vector((0, .20, -.165)), low(.80)
    g.cyl(a, b, .013, M("steel_rust"), 6)
    g.box((0, .20, -.168), (.110, .110, .016), M("steel_rust"), mg, bev=.003); g.box(tuple(b), (.050, .050, .040), M("steel_rust"), bev=.003)
    # --- the big pawn sign strung across the alley: Shots 01 and 04. It hangs 8 m in, so the
    # Shot 03 look-up (which has its own coin and gourd) passes clean over it.
    px, py, pz, pk = -1.32, 22.0, 3.66, 1.42
    o = place(bat_ring(.66, .40, "gold_dim", board="pawn_board").mesh("pawn_alley", 35), "SIGN_pawn_alley", coll, (px, py, pz), -90)
    o.matrix_world = o.matrix_world @ S(pk)
    for zz in (pz + .15, pz + 1.02):
        g.cyl((W.ALLEY[0], py + .22, zz), (W.ALLEY[1], py + .22, zz), .026, M("steel_rust"), 8)
    for q in range(6):
        x0_, w_ = W.ALLEY[0], (W.ALLEY[1] - W.ALLEY[0]) / 6
        g.cyl((x0_ + w_ * q, py + .22, pz + (.15 if q % 2 else 1.02)), (x0_ + w_ * (q + 1), py + .22, pz + (1.02 if q % 2 else .15)), .014, M("steel_rust"), 5)
    g.obj("CANOPY_frames", coll)
    # --- corridor: Shots 05 and 06 ----------------------------------------------------
    for n, fr, px, py, x, face, wy, k in (("gdragon", 1150, 250, 158, 9.6, -145, YF, .90), ("kamwah05", 1150, 706, 226, 18.0, 180, YF, 1), ("wingon05", 1150, 968, 128, 22.0, 180, W.WALL_N, 1),
                                          ("ice05", 1150, 1186, 104, 12.0, 180, W.WALL_N, .67), ("siumei05", 1150, 1127, 214, 13.6, 180, W.WALL_N, 1), ("clock05", 1150, 1506, 62, 3.4, 178, W.WALL_N, .52)):
        p = solve(fr, px, py, 0, x)
        s = spec(n)
        o = hang(coll, n, me(n, .24), p, face, wy, s["w"], s["h"], k=k, depth=.24, case=True)
        if n == "gdragon":
            water.on_face(coll, "gdragon", s["w"], s["h"], "enamel", 11, o.matrix_world.copy(), M("rain_bead"), k=k)
    p = solve(1150, 553, 146, 0, 13.0)
    hang(coll, "pawn_corridor", bat_ring(.78, .60, "gold", "gold").mesh("pawn_corridor", 35), p, 180, YF, 1.0, .6, depth=.13, disc=.66)
    # low cantilever just past the Shot 05 camera: frames Shot 06, stays above Shot 05 and behind the Shot 01 pillar
    hang(coll, "pawn_shield", gourd(1.0, "neon_green").mesh("pawn_shield", 35), (3.00, 3.80, 4.18), 180, W.WALL_N, 1.0, 1.72, k=.37, slim=True)
    # --- west end: what the living-room window looks out on: a hawker's stall square to it, two small signs on posts behind it
    from modules.farside import awning
    g = Geo()
    g.M = Rz(90)                                              # local x = world y, local y = -world x
    for n, px, py, x, k in (("clock05", 1487.3, 159.4, -10.95, .277), ("ice_n", 1350.2, 178.4, -11.60, .352)):      # one whole sign per pane: at f0078 the left one is clear from 1518 to 1626 px and the right one from 1674 to 1786, between the palm, the mullion and the jamb
        p = solve(92, px, py, 0, x)
        o = place(me(n, .24), "SIGN_west_" + n, coll, p, 0)
        o.matrix_world = o.matrix_world @ S(k)
        for e in (-.5, .5):
            g.cyl((p[1] + e * k, .11 - x, 0), (p[1] + e * k, .11 - x, p[2] + .05), .013, M("steel_dark"), 6)
    awning(g, -1.6, 3.7, 2.18, 10.9, 1.66, 9.2, "tarp_green", 13, .16, .07, 5, .03)
    g.box((1.05, 11.02, .99), (5.2, .04, 1.98), M("wood_dark"))      # boarded at the back: under the canvas one sees its own lamplight, not the shops up the road
    g.cyl((-1.5, 9.45, 1.645), (3.6, 9.45, 1.645), .012, M("alu"), 6)
    for i in range(16):                                       # a lamp every 30 cm, so set out that two hang free in the right pane at f0078 (1702 and 1763 px) and one in the left, between the shade and the mullion
        x = -1.225 + i * .30
        g.cyl((x, 9.45, 1.64), (x, 9.45, 1.50), .004, M("cable"), 5); g.lathe([(.0001, .058), (.012, .057), (.013, .033), (.0001, .032)], M("trim_black"), 12, T(x, 9.45, 1.465) @ S(1.4))
        g.lathe([(.0105, .034), (.0125, .024), (.0180, .012), (.0235, .001), (.0260, -.010), (.0250, -.021), (.0195, -.031), (.0105, -.037), (.0001, -.039)], M("bulb_eave"), 20, T(x, 9.45, 1.465) @ S(1.4))
    for x in (-1.5, 3.6):
        g.cyl((x, 9.25, 0), (x, 9.25, 1.66), .018, M("alu"), 8)
    g.M = T()
    g.obj("WEST_street", coll)
    # --- cross-street signs slung over the near lane; the kerb look-down catches them in the film
    g = Geo()
    truss(g, (-4.1, 8.40, 10.05), (4.9, 8.40, 10.05), .26, None, "steel_rust", .018)
    for x in (-4.1, 4.9):                                    # it runs a hand past its outer hangers: both ends are closed like any other
        shoe(g, (x, 8.40, 10.05), (1, 0, 0), .26, .018)
    for x in (-3.9, .35, 4.7):
        g.cyl((x, 8.40, 10.15), moor("far", x, 12.4), .012, M("steel_dark"), 6); truss(g, (x, 8.40, 10.05), moor("far", x, 10.05), .24, None, "steel_rust", .015)
    g.obj("GANTRY", coll)
    for n, x, z, k in (("kamwah05", -2.10, 9.30, .70), ("siumei05", 1.35, 9.20, .74)):
        o = place(regas(sign(n, .24, slim=True).mesh("sign_" + n, 35), f"sign_{n}_new"), "SIGN_gantry_" + n, coll, (x, 8.25, z), -90); o.matrix_world = o.matrix_world @ S(k)
    green = {"neon_red": "neon_green", "letter_ngaap": "letter_green_side", "letter_red_side": "letter_green_side"}      # this one is green throughout: red strokes inside the green border turned its pool in the gutter orange
    place(regas(parts.get("gourd_g", lambda: gourd(1.0, "neon_green", slim=True).mesh("pawn_gantry", 35)), "pawn_gantry_new", swap=green), "SIGN_gantry_pawn", coll, (3.55, 8.10, 9.15), -90)
    # --- receding corridor and lane signage (shared meshes): depth sparkle and wet-road streaks
    r = random.Random(41)
    pool = {0: ("far_hotel", "far_sauna", "far_noodle"), 1: ("far_mahjong", "far_tea", "far_salon")}
    x = 48.0                                                 # all of it behind the 296C: nothing hangs in front of the bus
    for i in range(5):                                       # each business stays on its own side of the road
        side = i % 2
        n = pool[side][(i // 2) % 3]
        y = r.uniform(10.2, 12.4) if side else r.uniform(1.5, 2.6)
        o = place(me(n, .24), "SIGN_" + n, coll, (x, y, (4.4, 6.6, 8.2, 5.6)[(i // 2) % 4] + r.uniform(-.3, .3)), 180)
        o.matrix_world = o.matrix_world @ S(r.uniform(.95, 1.2))
        x += r.uniform(5.0, 7.0)
    # --- bracing and cable tangle: every root in masonry, every cable made off to steel or to masonry at both ends ------------------------------------------------------
    g = Geo()
    r = random.Random(12)
    posts = []                                               # what a cable may be tied to: x, y, and from where to where the post stands
    for x, z, y1 in ((-5.4, 7.6, 11.4), (-4.67, 9.0, 11.7), (.62, 8.5, 11.9), (1.5, 6.55, 11.6), (3.37, 7.35, 11.7), (5.3, 8.7, 11.8), (.62, 10.6, 11.9)):      # storey-high bays of the canopy steelwork, each on a pier between the windows
        while y1 < YF - .4 and any(crosses((x + e, YF, z + q), (x + e, y1, z + q)) for q in (-.15, 0, .85, 1.0) for e in (-.13, .13)):
            y1 += .1                                         # cut back until every sign it passes reads clean
        if y1 >= YF - .4:
            continue
        for zz in (z, z + .85):
            truss(g, (x, YF + .04, zz), (x, y1, zz), .24, None, "steel_rust", .017)
            shoe(g, (x, y1, zz), (0, -1, 0), .24); wall_plate(g, "far", x, zz, .28)      # the post at its end is welded in
        for q in range(4):
            ya, yb = YF + (y1 - YF) * q / 4, YF + (y1 - YF) * (q + 1) / 4
            g.cyl((x, ya, z), (x, yb, z + .85), .013, M("steel_rust"), 5); g.cyl((x, ya, z + .85), (x, yb, z), .013, M("steel_rust"), 5)
        g.cyl((x, y1, z - .15), (x, y1, z + 1.0), .024, M("steel_rust"), 6)
        posts.append((x, y1, z - .10, z + .95))
    for i in range(11):
        z = r.uniform(5.2, 12.5)
        x = r.uniform(-4.5, 6)
        dx, run = r.uniform(-.6, .6), r.uniform(1.2, 2.6)
        if W.ALLEY[0] < x < W.ALLEY[1]:                      # there is no wall behind it: five of them used to hang in the mouth of the alley, fixed to nothing
            continue
        a = moor("far", x, z)
        while run > .5 and any(crosses((a.x + e, YF, a.z), (a.x + dx + e, YF - run, a.z)) for e in (-.11, .11)):
            dx, run = dx * .9, run * .9
        if run > .5:
            truss(g, a, (a.x + dx, YF - run, a.z), .20, None, "steel_rust", .015)
            shoe(g, (a.x + dx, YF - run, a.z), (dx, -run - .04, 0), .20, .015); wall_plate(g, "far", a.x, a.z, .24)
            e = Vector((dx, -run - .04, 0)).normalized()     # to its lower chord, a hand from the end
            posts.append((a.x + dx - e.y * .10 - e.x * .06, YF - run + e.x * .10 - e.y * .06, a.z - .10, a.z - .10))

    built = list(rooms())

    def strung(side, a, b, sag, thick):
        """A slack cable between the two supports nearest to a and b, unless it would slice across a sign, through the light that lies on the hero's or through a room somebody has built out over the street."""
        (p, pa), (q, qa) = hook(side, a, posts), hook(side, b, posts)
        L = (q - p).length
        if L < 1.0:
            return
        sag *= min(1.0, L / math.dist(a, b))
        if crosses(p, q, sag=sag) or shades(p, q, sag) or any(crosses(o, e) for o, e in ((pa, p), (qa, q)) if o):
            return
        if side == "far" and any(all(u <= v <= w for u, v, w in zip(lo, p + (q - p) * t - Vector((0, 0, sag * 4 * t * (1 - t))), hi)) for lo, hi in built for t in np.linspace(0, 1, 60)):
            return
        for o, e in ((pa, p), (qa, q)):
            if o:
                outrigger(g, side, o, e)
        cable(g, p, q, sag, thick)
    for i in range(44):
        x, z = r.uniform(-8, 9), r.uniform(5.0, 13)
        a = (x, YF - r.uniform(.1, 1.8), z)
        b = (x + r.uniform(-5, 5), YF - r.uniform(.1, 1.8), z + r.uniform(-1.4, 1.4))
        strung("far", a, b, r.uniform(.1, .8), r.choice((.007, .010, .014)))
    for i in range(16):                                      # across the road, from masonry to masonry
        x, z = r.uniform(-7, 40), r.uniform(8.0, 13)
        a, b, sag = moor("far", x, z), moor("near", x + r.uniform(-4, 4), z + r.uniform(-1, 1)), r.uniform(.5, 1.4)
        if not crosses(a, b, sag=sag) and not shades(a, b, sag):      # one of these used to cut the right wing of the pawn bat
            cable(g, a, b, sag, .010, n=22)
    for i in range(16):
        x, z = r.uniform(3, 40), r.uniform(4.6, 9)
        strung("near", (x, W.WALL_N + r.uniform(.1, 1.4), z), (x + r.uniform(2, 7), W.WALL_N + r.uniform(.1, 1.4), z + r.uniform(-.8, .8)), r.uniform(.1, .5), .010)
    # bamboo scaffold poles by the corridor flank, tied back to the wall at every lift that meets a spandrel
    for i in range(7):
        x = 7.2 + i * 1.15
        g.cyl((x, W.WALL_N + .5, 3.4), (x + .1, W.WALL_N + .5, 11), .022, M("steel_dark"), 6)
        for z in (3.62, 6.92, 9.12, 10.22):
            g.cyl((x + .03, W.WALL_N - .04, z), (x + .03, W.WALL_N + .53, z), .018, M("steel_dark"), 6)
    for z in np.arange(3.6, 11, 1.1):
        g.cyl((6.8, W.WALL_N + .53, z), (14.6, W.WALL_N + .53, z + .05), .020, M("steel_dark"), 6)
    # catenary lamps: a fixture for every street light in the rig, its weight pulling the wire into a shallow V
    for nm_, _, (lx, ly, lz), *_r in LIGHTS:
        if nm_.startswith("street_"):
            for side in ("far", "near"):
                cable(g, moor(side, lx, lz + .75), (lx, ly, lz + .20), .06, .010, n=12)
            g.box((lx, ly, lz + .16), (.62, .26, .10), M("pipe_grey"), bev=.03); g.box((lx, ly, lz + .095), (.50, .18, .035), M("lantern"), bev=.01)
    g.obj("CANOPY_steel_cables", coll)
