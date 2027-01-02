"""Single source of truth for the street layout (pure data, no bpy).

Metres, Z up. X runs along the street, +Y crosses the road from #408 to the
far side. The #408 frontage is a 10 degree chamfered corner: `door(u, v, z)`
maps frontage coordinates (u along the wall, v out of the wall) to world.
Traffic keeps left: +X traffic uses the far lane, -X traffic the near lane.
"""
import functools, heapq, itertools, math

import numpy as np

FPS, FRAMES, RES = 30, 1800, (1920, 1080)
SHUTTER = .36                         # of a frame: 12 ms. The renderer and everything that draws its own motion blur read it here
SHOTS = (540, 744, 906, 1060, 1150, 1260)          # exterior hero beats 01..06
INTERIOR = (78, 355, 420, 470)                   # interior hero beats 01..04
DOOR = dict(open_start=422, open_peak=460, close_start=1548, close_end=1612)      # the curve between these is swing() in modules/home.py
LOOKDOWN = (678, 813)                 # both boots stay planted through this whole window
STANCE = (-0.62, 3.74)                # ankle line while looking down
WAIT = (468, 490)                     # both boots stand a pace inside the front door while it swings
PLANTED = (664, 944)                  # both boots stand still at the kerb for Shots 02 and 03: down at the water, up at the signs
FOCAL, SENSOR = 26.7, 36.0            # one POV lens for the whole take
FPX = FOCAL / SENSOR                  # focal length in frame widths

THETA = math.radians(10.0)
U = (math.cos(THETA), math.sin(THETA))
V = (-math.sin(THETA), math.cos(THETA))

HALL_Z = 0.40                         # hallway floor above the pavement
ROAD_Z = -0.12
KERB_N, KERB_F = 4.30, 10.60          # road edges
LANE_Y = 7.00                         # centre line
WALL_F = 13.80                        # far building line
CORNER_U = 2.30                       # chamfer meets the street line here
WALL_N = CORNER_U * U[1]              # near building line (y)
X0, X1 = -34.0, 92.0                  # built extent of the street

# #408 is one solid building from the first frame to the last: one door, one porch, one flight of steps, one hallway. Nothing in it moves but the leaf
DOOR_X, DOOR_H, PORCH = (-0.34, 1.02), 2.32, 0.24       # masonry opening along the wall (interior left is +X) and how deep the tiled reveal is
INDOORS = ((1, 500), (1500, 1800))      # frames spent inside #408, where dim polished surfaces need more light samples
LEAF, SWING, JAMB = 1.03, 95.0, 0.875  # the green door hangs on the interior left (hinge at JAMB) and swings in; shut, it reaches from -0.155 to 0.875
HALL_X, ARCH_X = (-0.38, 1.10), (-0.31, 1.03)      # tiled hallway and fretwork arch
HALL_N = HALL_X[0]                    # its right-hand wall, papered, unpierced
STEPS = (-1.18, 0.50)                 # stone steps, extent along the wall (frontage u)
SEAT = dict(hip=(1.755, 1.42, .53), feet=(2.27, .145), stool=.228, back=(2.06, .115), draw=((133, 147), (141, 156)), rise=(152, 206), sit=(1744, 1774), centre=(1.665, 1.42),
            rest={-1: 2.275, 1: 2.255}, toe={-1: 9.0, 1: -11.0}, splay={-1: 9.5, 1: 11.0}, lift={-1: (1762, 1776), 1: (1768, 1782)})      # at ease on the stool, left (-1) and right: ankle x, toes and knees fallen outward (degrees), and when each boot goes back up at the end
# eyes: (first frame of closing, frames to close, frames held, frames to open); none within 12 frames of a hero beat
BLINKS = ((41, 4, 1, 6), (108, 4, 1, 6), (196, 4, 1, 6), (292, 4, 1, 6), (392, 4, 1, 7), (497, 5, 1, 8), (640, 4, 1, 6), (838, 4, 1, 6), (992, 4, 1, 6), (1202, 4, 1, 6), (1452, 4, 1, 6), (1785, 13, 3, 0))
# --- #408, in frontage space: X = -u (interior left), Y = -v (into the building) ---
FOYER = (0.33, 3.55)                  # y range, room side of the door frame (PORCH + 9 cm of timber) to fretwork arch
LIVING = (1.175, 0.30, 5.40, 3.55)     # x0, y0, x1, y1: window room
REAR = (-1.22, 3.67, 4.35, 7.95)      # kitchenette side, open to the living room
OPENING = (2.15, 4.30)                # broad opening between the two (x range)
NOOK = (5.50, 1.90, 7.35, 4.05)       # dining nook behind the lattice screen
WINDOWS = ((1.80, 1.32, 3.14, 2.74), (3.36, 1.32, 5.22, 2.74))
CEIL = 2.62
STOVE_Y = 4.62                        # gas ring on the kitchen counter

ALLEY = (-2.9, 0.35)                  # gap in the far side frontage


def home(x, y, z=0.0):
    """Interior/frontage coordinates to world."""
    return door(-x, -y, z)


# --- the ground itself: one height function for everything that stands, rolls, splashes or is laid on it ------------------------
LANES = (5.33, 7.35, 8.92)                                    # centre lines the traffic keeps to
TRACK = .735                                                  # wheel to centre line
DIPS = ((-2.9, 5.98, 1.9, .50, .027), (.25, 5.02, 1.25, .46, .028), (-4.3, 7.15, 1.2, .38, .020), (4.1, 5.08, 1.4, .30, .020), (4.6, 6.25, 2.6, .50, .023), (9.5, 5.95, 3.0, .55, .025), (3.4, 7.9, 1.9, .40, .019),
        (15.5, 6.5, 3.4, .55, .025), (-8.2, 6.7, 2.2, .60, .023), (-5.2, 9.3, 2.2, .50, .022), (7.0, 9.4, 2.6, .45, .020), (23, 6.0, 4.0, .60, .025))      # where a trench has settled: middle, half axes, depth (m)
GUTTER, FLOW = .0085, .0042                                     # m of water running along both kerbs; how far rain still arriving stands above the spill level
PADS = ((1.2, .4, 5.0, 2.75), (-7.6, 11.0, -3.0, 13.8), (10.5, 1.5, 12.8, 2.9))      # stall pitches: carts and boxes have bedded themselves level (x0, y0, x1, y1)
_fade = lambda d, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((d - a) / (b - a), 0, 1))


def sag(x, y):
    """How far the carriageway has sunk below its designed crown (m, positive down): long swells left by settling trenches,
    ruts pressed by sixty years of double-deckers, nothing at the kerbs, where the gutter was relaid."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    sw = .0060 * np.sin(.83 * x + .9 * np.sin(.41 * y + .3)) * np.sin(.95 * y + .7 + .5 * np.sin(.37 * x)) + .0044 * np.sin(2.05 * x - 1.3 * y + 1.1 * np.sin(.7 * x + 1.2)) + .0026 * np.sin(4.3 * x + 2.9 * y + 2.0)
    rut = 0.0
    for q, c in enumerate(LANES):
        for sg in (-1, 1):
            wob = .05 * np.sin(.31 * x + q + sg)
            rut = np.maximum(rut, (.0110 + .0032 * np.sin(.57 * x + 2.1 * q + 1.7 * sg)) * np.exp(-((y - c - sg * TRACK - wob) / .20) ** 2))
    dip = sum(d * np.exp(-(((x - a) / u) ** 2 + ((y - b) / v) ** 2) ** 1.5) for a, b, u, v, d in DIPS)
    return (sw + rut) * _fade(np.minimum(y - KERB_N, KERB_F - y), .06, .75) + dip * _fade(np.minimum(y - KERB_N, KERB_F - y), .0, .30)


def bed_z(x, y):
    """The carriageway as the last resurfacing left it and the traffic has pressed it since."""
    t = np.clip((np.asarray(y, float) - KERB_N) / (KERB_F - KERB_N), 0, 1)
    return ROAD_Z + .055 * np.sin(np.pi * t) - sag(x, y)


# And as gangs with shovels have patched it. Each row is a warped oval: middle, half axes, height in metres, turn in degrees
RELAID = ((3.56, 5.45, .36, .12, -.017, 5), (2.98, 5.26, .22, .09, -.015, -10), (3.02, 5.49, .30, .14, -.026, 8), (2.30, 5.36, .20, .10, -.014, -6), (1.97, 5.24, .26, .11, -.013, 9), (2.88, 5.06, .24, .09, -.013, 12),
          (3.98, 5.50, .32, .11, -.015, -8), (4.47, 5.62, .46, .17, -.026, 7), (4.86, 5.41, .32, .13, -.021, -10), (5.62, 5.68, .46, .16, -.018, 6), (6.45, 5.72, .62, .17, -.016, 5), (7.55, 5.42, .60, .15, -.015, -7),
          (8.60, 6.42, .66, .21, -.022, 8), (9.90, 6.56, 1.05, .34, -.027, -5), (11.10, 6.74, .55, .24, -.019, 4), (11.55, 5.52, .85, .19, -.016, 5), (12.70, 6.72, .95, .24, -.018, -5),      # hollows: trenches under the near lane filled by hand, each holding its own shallow sheet of rain
          (3.50, 5.00, .060, .30, .024, 24), (3.93, 5.17, .085, .24, .026, -31), (4.34, 4.98, .055, .25, .024, 9), (4.80, 5.12, .110, .22, .022, -38), (4.10, 5.17, .44, .045, .018, 8), (2.56, 5.24, .080, .40, .026, -22), (3.22, 5.30, .060, .34, .026, 15), (2.72, 4.86, .50, .055, .016, 7), (9.75, 5.98, .070, .32, .022, 12), (10.75, 6.02, .075, .32, .024, -10), (14.75, 6.46, .080, .34, .020, 8))      # ribs: tarmac that did not sink with the rest, cutting one long pool into many


def ovals(rows, x, y):
    """Summed height of such ovals. Their outlines wander: no two shores are alike and none is a curve one could draw."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.zeros(np.broadcast(x, y).shape)
    for a, b, u, v, h, turn in rows:
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        k = min(1.0, min(u, v) / .10)                         # a narrow one wanders less
        p = x - a + k * (.060 * np.sin(8.3 * y + 3 * a) + .035 * np.sin(23 * y - 9 * x + a))
        q = y - b + k * (.036 * np.sin(6.1 * x + 5 * b) + .020 * np.sin(17 * x + 11 * y + b))
        z = z + h * np.exp(-(((c * p + s * q) / u) ** 2 + ((c * q - s * p) / v) ** 2) ** 1.5)
    return z


SHORE = .20                                                   # m of ground beside every pool that capillarity keeps soaked


class SurfaceField:
    """A carriageway and the rain that stands on it. Height goes in, everything else follows from it on first use and is read-only: there is nothing here to patch, and a second road is a second field."""

    def __init__(self, z):
        self.z = z

    @functools.cached_property
    def pool(self):
        """Standing water: every hollow filled to its own spill level, both gutters running full.
        A priority flood from the edges of a 5 cm grid. x, y, ground, level; dry where level < ground."""
        xs, ys = np.arange(-16, 34.001, .05), np.linspace(KERB_N, KERB_F, 127)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        g = self.z(X, Y)
        n, m = g.shape
        lv, G, seen, q = np.full(g.shape, np.inf), g.tolist(), np.zeros(g.shape, bool), []
        edge = [(i, j) for i in range(n) for j in (0, m - 1)] + [(i, j) for i in (0, n - 1) for j in range(1, m - 1)]
        for i, j in edge:
            lv[i, j] = max(G[i][j], ROAD_Z + GUTTER); seen[i, j] = True
            heapq.heappush(q, (lv[i, j], i, j))
        while q:
            h, i, j = heapq.heappop(q)
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < n and 0 <= b < m and not seen[a, b]:
                    seen[a, b] = True
                    lv[a, b] = max(G[a][b], h)
                    heapq.heappush(q, (lv[a, b], a, b))
        wet = lv - g > .0015                                  # rain keeps coming: each pool stands FLOW over its brim, creeps up its own shores and runs off in a skin that thins out over half a metre
        front = list(zip(*np.nonzero(wet)))
        lv = np.where(wet, lv + FLOW, g - .02)
        for t in range(1, 11):
            nxt, skin = [], FLOW * (1 - t / 11)
            for i, j in front:
                for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if 0 <= a < n and 0 <= b < m and not wet[a, b] and G[a][b] < lv[i, j]:
                        wet[a, b] = True; lv[a, b] = min(lv[i, j], G[a][b] + skin); nxt.append((a, b))
            front = nxt
        return _sealed(xs, ys, g, lv)

    def cell(self, x, y):
        """Indices of the nearest point of that grid, and whether (x, y) is on it at all."""
        xs, ys = self.pool[:2]
        return (np.clip(np.round((x - xs[0]) / .05).astype(int), 0, len(xs) - 1), np.clip(np.round((y - ys[0]) / (ys[1] - ys[0])).astype(int), 0, len(ys) - 1),
                (x > xs[0]) & (x < xs[-1]) & (y > ys[0]) & (y < ys[-1]))

    def depth(self, x, y):
        """Metres of standing water at (x, y), 0 on the crown and off the grid."""
        g, lv = self.pool[2:]
        i, j, on = self.cell(np.asarray(x, float), np.asarray(y, float))
        return np.where(on, np.maximum((lv - g)[i, j], 0), 0.0)

    @functools.cached_property
    def near(self):
        xs, ys, g, lv = self.pool
        d = np.where(lv > g, 0.0, np.inf)                     # chamfer distance to the nearest wet cell, metres
        a, b = .05, ys[1] - ys[0]
        for _ in range(int(SHORE / .04) + 2):
            for q, w in (((slice(1, None), slice(None)), a), ((slice(None), slice(1, None)), b)):
                o = tuple(slice(None, -1) if s == slice(1, None) else s for s in q)
                d[q] = np.minimum(d[q], d[o] + w); d[o] = np.minimum(d[o], d[q] + w)
        return _sealed(1 - _fade(d, 0, SHORE))[0]

    def shore(self, x, y):
        """1 in the water and at its edge, falling to 0 over SHORE metres of ground beside it."""
        (xs, ys), S = self.pool[:2], self.near
        x, y = np.asarray(x, float), np.asarray(y, float)
        u, v = np.clip((x - xs[0]) / .05, 0, len(xs) - 1.001), np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001)
        i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
        return np.where((x > xs[0]) & (x < xs[-1]), (S[i, j] * (1 - v) + S[i, j + 1] * v) * (1 - u) + (S[i + 1, j] * (1 - v) + S[i + 1, j + 1] * v) * u, 0.0)


def _sealed(*arrays):
    for a in arrays:
        a.flags.writeable = False
    return arrays


BED = SurfaceField(bed_z)                                     # the road before the patches: only what the patches themselves are measured by


def road_z(x, y):
    """The carriageway as it lies there and is drawn. A hollow goes as deep as it was dug; a rib comes up to where the water used to stand and a few grains over it, never as a sill across the road.
    Nothing west of x = 1.55 was touched: not the look-down at his boots, nor what Shots 01 and 04 see."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    xs, ys, g, lv = BED.pool
    i, j = np.clip((x - xs[0]) / .05, 0, len(xs) - 1.001), np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001)
    a, b = i.astype(int), j.astype(int); i, j = i - a, j - b
    old = lambda p, q: np.maximum(lv[p, q] - g[p, q], 0)
    stood = (old(a, b) * (1 - j) + old(a, b + 1) * j) * (1 - i) + (old(a + 1, b) * (1 - j) + old(a + 1, b + 1) * j) * i
    return bed_z(x, y) + np.minimum(ovals(RELAID, x, y), stood + .0030) * _fade(x, 1.55, 1.75)


ROAD = SurfaceField(road_z)
depth, shore = ROAD.depth, ROAD.shore


def pool():
    return ROAD.pool


def path_z(x, y):
    """Settled footway: +-3..8 mm of long waves, level where he stands to look down, at the steps and under the stalls."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = .0042 * np.sin(1.05 * x + 1.7 * np.sin(.6 * y)) + .0026 * np.sin(2.6 * x - 2.2 * y + .8) + .0013 * np.sin(5.1 * x + 4.4 * y)
    k = _fade(np.maximum(np.abs(x - STANCE[0]) / .42, np.abs(y - STANCE[1]) / .50), 1.0, 2.2)
    v = x * V[0] + y * V[1]
    k = k * np.where(y < (KERB_N + KERB_F) / 2, _fade(v, 1.0, 1.7), 1.0)
    for x0, y0, x1, y1 in PADS:
        d = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(y0 - y, y - y1), 0))
        k = k * _fade(d, .0, .55)
    return z * k


def ground(x, y):
    """Height of the street surface at (x, y): the only place it is defined. Steps and floors belong to core/gait.py."""
    y = np.asarray(y, float)
    on = (y > KERB_N) & (y < KERB_F)
    return np.where(on, road_z(x, y) if on.any() else 0.0, path_z(x, y))


# --- what a tyre meets ----------------------------------------------------------------------------------------------------------
# The road is one thing and what has been laid in and on it another: modules/ground.py and modules/distance.py build all of this from the very numbers given here
GRATE = (-1.56, 4.20, -1.04, 4.53)                            # the drain in the near gutter, x0, y0, x1, y1 of its casting: the asphalt stops at it
_zt = -.098                                                   # top of the iron
IRON = [(((GRATE[0] + GRATE[2]) / 2, GRATE[1] + .014, _zt - .02), (GRATE[2] - GRATE[0], .028, .04), .004, None), (((GRATE[0] + GRATE[2]) / 2, GRATE[3] - .014, _zt - .02), (GRATE[2] - GRATE[0], .028, .04), .004, None),
        ((GRATE[0] + .014, (GRATE[1] + GRATE[3]) / 2, _zt - .02), (.028, GRATE[3] - GRATE[1], .04), .004, None), ((GRATE[2] - .014, (GRATE[1] + GRATE[3]) / 2, _zt - .02), (.028, GRATE[3] - GRATE[1], .04), .004, None)] \
    + [((q + .001, GRATE[1] + .208, _zt - .022), (.024, .216, .034), .005, (q, GRATE[1] + .2)) for i in range(9) for q in (GRATE[0] + .028 + (i + .5) * (GRATE[2] - GRATE[0] - .056) / 9,)] \
    + [(((GRATE[0] + GRATE[2]) / 2, GRATE[1] + .076, _zt - .018), (GRATE[2] - GRATE[0] - .05, .076, .036), .005, None)]      # frame, nine bars turned -4 degrees about a point, name plate: middle, size, chamfer, that point. The bars are cast in one piece with the frame: they run on into it at the road and in under the plate at the kerb, chamfers and all, so no slot ends in a black line
COVERS = ((-3.4, 5.5, .33), (1.4, 5.75, .30), (6.4, 7.9, .33), (12, 5.6, .33))      # manholes: middle, radius
RIM = lambda r: [(r, -.02), (r, .004), (r - .02, .006), (r - .024, -.001), (r - .034, -.001), (r - .038, .005), (.0001, .005)]      # their section, over a point 3 mm above the road in the middle
LUG = (.045, .028, .012, .0085)                               # the pattern on them: pitch, length, breadth, top; every second one turned the other way, 45 degrees
PAINT = [(x, x + 1.5, LANE_Y + .42, .10, "lane_white") for x in itertools.accumulate([2.6] * 45, initial=-30) if not 2.2 < x < 8.5] \
    + [(1.2, 80, 4.56, .09, "lane_yellow"), (-30, -2.4, 4.56, .09, "lane_yellow"), (-30, 80, 10.36, .09, "lane_yellow")]      # stripes: from x to x, middle, width, colour; the dashes are worn away where the cabs cut across
BEYOND = ((X1 - .5, 345.0), (-165.0, X0 + .5))                # past both ends of the block the road runs on as one plain slab, half a metre and more over the end of the laid sheet
SLAB, SLAB_PAINT = ROAD_Z + .02, ((4.56, 10.36), .045, ROAD_Z + .026)      # its height; its stripes: middles, half width, height


@functools.cache
def sheet():
    """The asphalt as it is laid: grid lines and heights of its corners, finer near the hero area, finest where the ribs of RELAID stand."""
    xs = np.unique(np.concatenate([np.arange(X0, -8, .8), np.arange(-8, 16, .06), np.arange(2.2, 5.3, .03), np.arange(16, X1 + 1, .8)]))
    ys = np.linspace(KERB_N, KERB_F, 100)
    xs = np.unique(np.r_[xs[np.abs(xs - GRATE[0]) > .05], GRATE[0], GRATE[2]]); xs = np.unique(np.round(xs, 4))
    ys = np.unique(np.round(np.r_[ys[np.abs(ys - GRATE[3]) > .05], GRATE[3]], 4))
    return _sealed(xs, ys, road_z(*np.meshgrid(xs, ys, indexing="ij")))


@functools.cache
def stripe(row):
    """One of PAINT as laid: where its quads meet, and the height of both edges there."""
    xa, xb, y, w = row[:4]
    n = max(1, int((xb - xa) / .16))
    x = np.array([xa + (xb - xa) * i / n for i in range(n + 1)])
    return _sealed(x, road_z(x[:, None], np.array([y - w / 2, y + w / 2])) + .0038)      # just clear of the tallest displaced stones: the shader wears it through


def _quads(xs, ys, Z, x, y):
    """Height of a grid of quads at (x, y), each split from its first corner to its third, as Blender splits them."""
    i, j = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2), np.clip(np.searchsorted(ys, y, "right") - 1, 0, len(ys) - 2)
    u, v = (x - xs[i]) / (xs[i + 1] - xs[i]), (y - ys[j]) / (ys[j + 1] - ys[j])
    a, c = Z[i, j], Z[i + 1, j + 1]
    return np.where(u >= v, a + u * (Z[i + 1, j] - a) + v * (c - Z[i + 1, j]), a + v * (Z[i, j + 1] - a) + u * (c - Z[i, j + 1]))


def _layers(x, y):
    """(asphalt, highest solid thing) at flat arrays of points in the carriageway. -inf: nothing."""
    xs, ys, Z = sheet()
    iron = (x >= GRATE[0]) & (x <= GRATE[2]) & (y <= GRATE[3])
    road, laid = np.full(len(x), -np.inf), (x >= xs[0]) & (x <= xs[-1]) & ~iron
    if laid.any():
        road[laid] = _quads(xs, ys, Z, x[laid], y[laid])
    top, x0, x1 = road.copy(), x.min(), x.max()

    def lay(m, z):
        top[m] = np.maximum(top[m], z)
    for a, b in BEYOND:
        m = (x >= a) & (x <= b)
        if m.any():
            road[m] = np.maximum(road[m], SLAB); lay(m, np.where((np.abs(y[m, None] - SLAB_PAINT[0]) <= SLAB_PAINT[1]).any(1), SLAB_PAINT[2], SLAB))
    for q in {r[2:4] for r in PAINT}:
        on = np.nonzero(np.abs(y - q[0]) <= q[1] / 2)[0]
        for r in PAINT if len(on) else ():
            if r[2:4] == q and r[0] <= x1 and r[1] >= x0 and len(m := on[(x[on] >= r[0]) & (x[on] <= r[1])]):
                lay(m, _quads(stripe(r)[0], np.array([q[0] - q[1] / 2, q[0] + q[1] / 2]), stripe(r)[1], x[m], y[m]))
    for cx, cy, r in COVERS:
        m = np.nonzero(np.hypot(x - cx, y - cy) <= r)[0] if cx - r <= x1 and cx + r >= x0 else ()
        if len(m):
            p, q, z = x[m] - cx, y[m] - cy, float(road_z(cx, cy)) + .003
            a = np.arctan2(q, p) % (math.pi / 20) - math.pi / 40
            f = np.hypot(p, q) * np.cos(a) / math.cos(math.pi / 40)      # forty flats, not a circle
            sec = np.array(RIM(r)[:0:-1])
            h = np.where(f <= r, np.interp(f, *sec.T), -np.inf)
            i, j = np.round(p / LUG[0]), np.round(q / LUG[0])
            s = np.where((i + j) % 2, 1, -1) * math.sqrt(.5); u, v = p - i * LUG[0], q - j * LUG[0]
            lug = (np.abs(u * math.sqrt(.5) + v * s) <= LUG[1] / 2) & (np.abs(v * math.sqrt(.5) - u * s) <= LUG[2] / 2) & (np.maximum(np.abs(i), np.abs(j)) <= 6) & ((i * LUG[0]) ** 2 + (j * LUG[0]) ** 2 < (r - .06) ** 2)
            lay(m, z + np.where(lug, LUG[3], h))
    m = np.nonzero(iron)[0]
    if len(m):
        for c, size, bev, pin in IRON:
            p, q = x[m] - c[0], y[m] - c[1]
            if pin:                                           # turned -4 degrees about that point
                e, s = math.cos(math.radians(4)), math.sin(math.radians(4))
                u, v = x[m] - pin[0], y[m] - pin[1]
                p, q = e * u - s * v + pin[0] - c[0], s * u + e * v + pin[1] - c[1]
            d = np.minimum(size[0] / 2 - np.abs(p), size[1] / 2 - np.abs(q))
            lay(m, np.where(d >= 0, c[2] + size[2] / 2 - np.maximum(bev - d, 0), -np.inf))
        for i in range(12):                                   # the dimples cast along its road side
            d = np.hypot(x[m] - (GRATE[0] + .035 + i * .041), y[m] - (GRATE[3] - .014))
            lay(m, np.where(d <= .006, _zt + np.interp(d, (0, .004, .006), (.0025, .002, 0)), -np.inf))
    return road, top


def support_z(x, y):
    """Top of the highest solid thing at (x, y) of the street as built: the laid asphalt, its paint, the four manhole covers with their pattern, the iron of the drain, the plain slab beyond both ends.
    -inf over an open slot of the drain: there is nothing there to stand on."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    out, on = np.empty(x.shape), (y >= KERB_N) & (y <= KERB_F)
    if on.any():
        out[on] = _layers(x[on], y[on])[1]
    if not on.all():
        out[~on] = path_z(x[~on], y[~on])
    return out


def water_depth(x, y):
    """Metres of water over the highest solid thing at (x, y). Paint and iron stand in the pool they lie in, and out of it by as much as they are thick; over the drain there is none, least of all over a slot."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    out, on = np.array(ROAD.depth(x, y)), (y > KERB_N) & (y < KERB_F)
    if on.any():
        (road, top), (i, j, _), (g, lv) = _layers(x[on], y[on]), ROAD.cell(x[on], y[on]), ROAD.pool[2:]
        out[on] = np.where(np.isneginf(road), 0.0, np.where((top > road) & (out[on] > 0), np.maximum(lv[i, j] - top, 0), out[on]))
    return out


def door(u, v, z=0.0):
    return (U[0] * u + V[0] * v, U[1] * u + V[1] * v, z)


RAIL_Y, RAIL_X = 4.06, (-11.0, -3.2)       # kerb guardrail: it ends short of where he stands to look down, and of everything Shots 02 to 05 see
CART_N = (3.15, 1.90)                 # near-side hawker cart centre
CART_F = (-5.45, 11.70)                # far-side hawker cart centre
DRY = (((CART_N[0] - 1.75, WALL_N), (CART_N[0] + 1.85, 3.0), 2.5), ((CART_F[0] - 1.8, 10.3), (CART_F[0] + 2.0, 12.2), 2.5), ((10.4, .8), (12.8, 3.2), 2.4), ((-9.8, 12.7), (-4.4, 13.9), 4.3))      # under canvas: ((x0, y0), (x1, y1), height)

# Footprints pedestrians must clear: (x0, y0, x1, y1)
SOLIDS = {
    "far_wall_l": (-34, WALL_F - .02, ALLEY[0], 60), "far_wall_r": (ALLEY[1], WALL_F - .02, 92, 60),
    "near_wall": (CORNER_U * U[0], -20, 92, WALL_N), "siumei_counter": (-4.5, WALL_F - .18, -2.9, 14), "fish_tanks": (8.7, WALL_F - .75, 15.4, 14),
    "cart_near": (1.92, 1.52, 4.38, 2.32), "cart_far": (-6.68, 11.29, -4.22, 12.11), "cart_chestnut": (10.80, 1.86, 12.40, 2.56),
    "boxes_far_r": (-3.66, 11.27, -2.30, 11.85), "boxes_far_l": (-7.54, 11.15, -6.68, 11.67), "boxes_near": (1.36, 1.45, 2.14, 2.64), "boxes_near_b": (1.36, .55, 2.92, 1.50), "fish_near": (1.40, .82, 2.05, 1.52),
    "guardrail": (RAIL_X[0], RAIL_Y - .05, RAIL_X[1], RAIL_Y + .05), "west_posts": (-13.4, -.6, -13.2, -.3), "tarp_pole": (4.80, 3.09, 4.90, 3.19),
    "gas_far": (-4.16, 11.62, -3.80, 11.98), "gas_near": (4.48, 1.52, 4.84, 1.88), "hydrant": (6.47, 3.60, 6.78, 3.92), "chair": (12.70, 1.38, 13.36, 2.62), "near_wall_kit": (5.34, .50, 7.34, 1.20),
}

# --- camera -----------------------------------------------------------------
# Owner-approved Cut 7: an unhurried walk that never stops for a still. Base path only: core/gait.py runs smooth curves through these keys and
# adds what each footfall does to the head.
_d, _h, _f = door, lambda x, y, z: home(x, y, HALL_Z + z), HALL_Z
_n = 90 + math.degrees(THETA)         # heading of the view straight out of the front door
# where the eye is at each hero beat, to the millimetre: x, y, z, heading (deg CCW from +X), pitch (deg up), roll
MARKS = {
    355: (0.6514, -7.0500, 1.9507, _n + 354.557, -5.392, 0.0),
    420: (0.3849, -4.1888, 1.9214, _n + 359.924, -7.424, 0.0),
    470: (*_h(0.600, 1.570, 1.530), _n + 358.2, -4.4, 0.0),         # a pace short of the leaf, which is still coming round: the whole of the seafood sign stands clear between its edge and the right-hand jamb
    540: (-0.1776, -1.1578, 1.9797, _n + 360.023, -3.004, 0.0),
    744: (-0.6170, 3.8666, 1.4631, 450.148, -83.947, -0.958),
    906: (-0.6200, 3.8000, 1.6500, 444.2, 30.5, 0.0),
    1060: (-1.2056, 1.4468, 1.6565, 449.930, 0.325, 0.0),
    1150: (-2.1011, 3.8435, 1.6595, 368.509, -2.943, 0.0),
    1260: (-5.3011, 3.8007, 1.6205, 333.007, 0.418, 0.0),
}
CAM = [                               # frame, x, y, z
    (1,    *_h(1.40, 1.42, 1.110)),   # sunk back in the armchair, feet up on the stool: knees, tea table, the room, the rain
    (124,  *_h(1.40, 1.42, 1.110)),
    (150,  *_h(1.62, 1.43, 1.190)),   # feet back, weight forward over them, and up
    (180,  *_h(1.98, 1.46, 1.390)),
    (208,  *_h(2.12, 1.56, 1.610)),
    (233,  *_h(2.44, 2.40, 1.610)),
    (259,  *_h(2.70, 3.62, 1.610)),
    (292,  *_h(2.33, 5.18, 1.610)),
    (320,  *_h(1.64, 6.64, 1.600)),   # round the yoke-back chair into a smooth arc past the kitchenette
    (337,  *_h(1.01, 7.19, 1.575)),
    (355,  *MARKS[355][:3]),
    (375,  *_h(0.45, 6.34, 1.555)),
    (404,  *_h(0.36, 4.90, 1.540)),
    (420,  *MARKS[420][:3]),          # an easier pace past the lamp
    (430,  *_h(0.36, 3.73, 1.520)),
    (445,  *_h(0.42, 2.83, 1.525)),   # the door lets itself open: he slows for it and waits a pace off while it comes round
    (457,  *_h(0.54, 2.08, 1.530)),
    (470,  *MARKS[470][:3]),
    (488,  *_h(0.60, 1.55, 1.535)),
    (516,  *_h(0.47, 1.38, 1.560)),
    (540,  *MARKS[540][:3]),
    (554,  *_h(0.37, 0.58, 1.580)),   # out through the middle of it and down the steps
    (568,  *_h(0.37, 0.00, 1.560)),
    (587,  *_h(0.37, -0.50, 1.420)),
    (604,  *_h(0.33, -1.00, 1.240)),
    (617,  *_h(0.27, -1.52, 1.222)),
    (633,  -0.49, 2.32, 1.620),
    (649,  -0.59, 3.22, 1.620),
    (664,  -0.62, 3.80, 1.620),       # the kerb: both feet planted, only then down, then up
    (690,  -0.62, 3.80, 1.620),
    (732,  -0.62, 3.865, 1.470),
    (744,  *MARKS[744][:3]),
    (756,  -0.62, 3.865, 1.470),
    (802,  -0.62, 3.80, 1.620),
    (906,  *MARKS[906][:3]),
    (944,  -0.62, 3.80, 1.650),
    (1060, *MARKS[1060][:3]),         # backing off until the street stands in front of him
    (1105, -1.36, 2.72, 1.650),
    (1150, *MARKS[1150][:3]),
    (1200, -3.74, 3.72, 1.640),
    (1250, *MARKS[1260][:3]),
    (1260, *MARKS[1260][:3]),
    (1286, -5.30, 3.80, 1.620),
    (1322, -4.10, 3.30, 1.630),
    (1358, -2.76, 2.74, 1.630),
    # home again, up the same steps and through the same door; it swings shut behind
    (1404, *_d(-0.34, 2.00, 1.63)),
    (1446, *_d(-0.34, 1.05, 1.61)),
    (1472, *_d(-0.34, 0.42, 1.79)),
    (1498, *_d(-0.34, -0.26, _f + 1.58)),
    (1542, *_h(0.34, 2.25, 1.610)),
    (1582, *_h(0.36, 3.95, 1.610)),
    (1620, *_h(1.02, 4.78, 1.610)),
    (1656, *_h(2.38, 4.76, 1.610)),
    (1690, *_h(2.72, 3.52, 1.610)),
    (1720, *_h(2.40, 2.26, 1.600)),
    (1744, *_h(2.06, 1.52, 1.560)),   # in front of the chair, down into it, and the feet go back up
    (1760, *_h(1.86, 1.44, 1.250)),
    (1774, *_h(1.40, 1.42, 1.115)),
    (1800, *_h(1.40, 1.42, 1.110)),
]
HEADING = [(1, _n + 90), (55, _n + 90.5), (95, _n + 87.5), (122, _n + 78), (152, _n + 86), (185, _n + 95), (212, _n + 106), (245, _n + 158), (277, _n + 229), (304, _n + 292), (325, _n + 332), (340, _n + 349.5), (355, MARKS[355][3]), (375, _n + 357.2), (396, _n + 359.3),
           (420, MARKS[420][3]), (446, _n + 360), (470, MARKS[470][3]), (505, _n + 359.2), (540, MARKS[540][3]), (586, _n + 363), (615, _n + 356), (658, 450), (744, MARKS[744][3]), (820, 450), (906, MARKS[906][3]),
           (985, 449.6), (1030, 450), (1060, MARKS[1060][3]), (1066, 449), (1106, 407), (1143, 370.5), (1150, MARKS[1150][3]), (1157, 366.5), (1200, 326), (1250, MARKS[1260][3]), (1260, MARKS[1260][3]), (1288, 331), (1345, 312), (1408, _n + 181), (1468, _n + 178),
           (1538, _n + 173), (1582, _n + 170), (1624, _n + 122), (1660, _n + 56), (1692, _n + 10), (1722, _n + 16), (1748, _n + 66), (1774, _n + 90), (1800, _n + 90.2)]
PITCH = [(1, -7.9), (85, -7.9), (122, -4.2), (155, -13.5), (185, -12), (212, -7.2), (275, -5.2), (355, MARKS[355][4]), (420, MARKS[420][4]), (440, -7.4), (470, MARKS[470][4]), (540, MARKS[540][4]), (588, -9.5), (648, -10.5),
         (676, -11.5), (728, -82.5), (744, MARKS[744][4]), (760, -82.5), (806, -5), (845, 14), (906, MARKS[906][4]), (925, 30), (985, 11), (1060, MARKS[1060][4]), (1105, -1.4), (1150, MARKS[1150][4]), (1205, -2.2),
         (1260, MARKS[1260][4]), (1345, -4.5), (1425, -7.8), (1485, -4.8), (1560, -4.8), (1660, -4.8), (1730, -6.4), (1756, -13), (1776, -8.5), (1800, -9.2)]
ROLL = [(1, 0), (690, 0), (731, -1), (744, MARKS[744][5]), (760, -1), (804, 0), (1800, 0)]
LEAN = [(1, 0, 0), (432, 0, 0), (458, .062, .085), (496, .062, .085), (526, 0, 0), (1800, 0, 0)]      # waiting for the leaf he leans out past it: his feet stay this much (m) nearer the middle of the hall and further back from the door
GAZE = 18                             # frames in which his eyes settle on a hero view, and leave it again
WHIP = (1315, 1325, 1352, 1406)       # the cab goes by: his head snaps round to it, holds it, and comes back

# The sight lines the built street was set out by. Signs, coin, gourd and the leaves in the water hang where these say (project, unproject), so
# they are part of #408's street like any wall: they stay when the walk past them changes. Never retime these rows
SURVEY = {
    92: (*_h(1.40, 1.42, 1.11), _n + 90, -7.9, 0.0),
    540: (*_h(0.38, 1.11, 1.58), _n + 360, -2.9, 0.0),
    744: (-0.62, 3.865, 1.46, 450.0, -84.0, -1.0),
    906: (0.00, 3.95, 1.66, 447.6, 31.1, 0.0),
    1060: (-1.20, 1.45, 1.66, 450.0, 0.4, 0.0),
    1150: (-2.10, 3.84, 1.66, 368.4, -2.9, 0.0),
    1260: (-5.30, 3.80, 1.62, 333.0, 0.4, 0.0),
}


def cam_at(frame):
    return SURVEY[frame]


def basis(heading, pitch, roll=0.0):
    h, p = math.radians(heading), math.radians(pitch)
    f = (math.cos(h) * math.cos(p), math.sin(h) * math.cos(p), math.sin(p))
    r = (math.sin(h), -math.cos(h), 0.0)
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    if roll:
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        r, u = tuple(c * a + s * b for a, b in zip(r, u)), tuple(c * b - s * a for a, b in zip(r, u))
    return r, u, f


def project(frame, p, W=1664, H=936):
    """World point -> Gold-pixel coordinates (x, y, depth) along the sight lines of a surveyed frame."""
    x, y, z, h, pi, ro = cam_at(frame)
    r, u, f = basis(h, pi, ro)
    d = (p[0] - x, p[1] - y, p[2] - z)
    dot = lambda a, b: sum(i * j for i, j in zip(a, b))
    dep = dot(d, f)
    k = FPX * W / dep
    return W / 2 + dot(d, r) * k, H / 2 - dot(d, u) * k, dep


def unproject(frame, px, py, axis, value, W=1664, H=936):
    """Gold pixel -> world point where the ray crosses the plane `axis`=value."""
    x, y, z, h, pi, ro = cam_at(frame)
    r, u, f = basis(h, pi, ro)
    a, b = (px - W / 2) / (FPX * W), (H / 2 - py) / (FPX * W)
    d = [f[i] + a * r[i] + b * u[i] for i in range(3)]
    o = (x, y, z)
    t = (value - o[axis]) / d[axis]
    return tuple(o[i] + t * d[i] for i in range(3)), t
