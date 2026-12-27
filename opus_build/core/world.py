"""Single source of truth for the street layout (pure data, no bpy).

Metres, Z up. X runs along the street, +Y crosses the road from #408 to the
far side. The #408 frontage is a 10 degree chamfered corner: `door(u, v, z)`
maps frontage coordinates (u along the wall, v out of the wall) to world.
Traffic keeps left: +X traffic uses the far lane, -X traffic the near lane.
"""
import math

import numpy as np

FPS, FRAMES, RES = 30, 1800, (1920, 1080)
SHUTTER = .36                         # of a frame: 12 ms. The renderer and everything that draws its own motion blur read it here
SHOTS = (540, 744, 906, 1060, 1150, 1260)          # exterior hero beats 01..06
INTERIOR = (78, 355, 420, 470)                   # interior hero beats 01..04
DOOR = dict(open_start=432, open_peak=464, close_start=1548, close_end=1612)
LOOKDOWN = (678, 813)                 # both boots stay planted through this whole window
STANCE = (-0.62, 3.74)                # ankle line while looking down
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

DOOR_X, DOOR_H, PORCH = (-1.40, 1.02), 2.32, 0.36       # opening along the wall (interior left is +X)
INDOORS = ((1, 500), (1500, 1800))      # frames spent inside #408, where dim polished surfaces need more light samples
LEAF, SWING, JAMB = 1.03, 95.0, 0.875  # the narrow green door hangs on the interior left (hinge at JAMB) and swings in
HALL_X, ARCH_X = (-1.97, 1.10), (-0.31, 1.03)      # tiled foyer and fretwork arch
HALL_N = -0.38                        # papered partition that makes the foyer a narrow hall with the green door dead centre
PORCH_X = (-1.22, 0.10)               # clear width of the street door as Shot 06 sees it, narrower than the opening the hall needs
SETS = ((874, 894), (1584, 1604))     # porch front, right-hand steps and crates change over while he looks up at the signs, and back once he is indoors
RAIL_IN = (1190, 1206)                # the kerb guardrail of Shot 06 rises while he glances round at the door of #408
FLY = ((440, 449), (1692, 1706), 3.0)  # it is a flown set wall: up while he glances at the key dish, down again while he is in the window room
FLOWN = {"HALL_partition": FLY[:2], "HALL_street_neon": FLY[:1], "HALL_guardrail": (RAIL_IN,), "HALL_crates": SETS[:1]}      # everything else called HALL_* moves in SETS; the crates stay once they have come: nobody looks there again, and white boxes going away would be seen on the ceiling indoors
STEPS = (-1.24, 1.72)                 # stone steps, extent along the wall (frontage u)
SEAT = dict(hip=(1.755, 1.42, .53), feet=(2.27, .125), stool=.228, back=(2.06, .115), draw=((133, 147), (141, 156)), rise=(152, 206), sit=(1748, 1786), centre=(1.665, 1.42))
# eyes: (first frame of closing, frames to close, frames held, frames to open); none within 12 frames of a hero beat
BLINKS = ((41, 4, 1, 6), (108, 4, 1, 6), (196, 4, 1, 6), (292, 4, 1, 6), (392, 4, 1, 7), (497, 5, 1, 8), (640, 4, 1, 6), (838, 4, 1, 6), (992, 4, 1, 6), (1202, 4, 1, 6), (1452, 4, 1, 6), (1785, 13, 3, 0))
# --- #408, in frontage space: X = -u (interior left), Y = -v (into the building) ---
FOYER = (0.45, 3.55)                  # y range, door frame to fretwork arch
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


CORR = 53.0                                                   # the common corridor leaves the foyer on this bias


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


def road_z(x, y):
    t = np.clip((np.asarray(y, float) - KERB_N) / (KERB_F - KERB_N), 0, 1)
    return ROAD_Z + .055 * np.sin(np.pi * t) - sag(x, y)


_pool = {}


def pool():
    """Standing water on the carriageway: every hollow of road_z filled to its own spill level, both gutters running full.
    A priority flood from the edges of a 5 cm grid. Returns x, y, ground, level; dry where level < ground."""
    if not _pool:
        import heapq
        xs, ys = np.arange(-16, 34.001, .05), np.linspace(KERB_N, KERB_F, 127)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        g = road_z(X, Y)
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
        _pool.update(x=xs, y=ys, ground=g, level=lv)
    return _pool["x"], _pool["y"], _pool["ground"], _pool["level"]


def depth(x, y):
    """Metres of standing water at (x, y), 0 on the crown and off the grid."""
    xs, ys, g, lv = pool()
    x, y = np.asarray(x, float), np.asarray(y, float)
    i = np.clip(np.round((x - xs[0]) / .05).astype(int), 0, len(xs) - 1); j = np.clip(np.round((y - ys[0]) / (ys[1] - ys[0])).astype(int), 0, len(ys) - 1)
    return np.where((x > xs[0]) & (x < xs[-1]) & (y > ys[0]) & (y < ys[-1]), np.maximum((lv - g)[i, j], 0), 0.0)


SHORE = .20                                                   # m of ground beside every pool that capillarity keeps soaked


def shore(x, y):
    """1 in the water and at its edge, falling to 0 over SHORE metres of ground beside it."""
    if "shore" not in _pool:
        xs, ys, g, lv = pool()
        near = np.where(lv > g, 0.0, np.inf)                  # chamfer distance to the nearest wet cell, metres
        a, b = .05, ys[1] - ys[0]
        for _ in range(int(SHORE / .04) + 2):
            for q, d in (((slice(1, None), slice(None)), a), ((slice(None), slice(1, None)), b)):
                o = tuple(slice(None, -1) if s == slice(1, None) else s for s in q)
                near[q] = np.minimum(near[q], near[o] + d); near[o] = np.minimum(near[o], near[q] + d)
        _pool["shore"] = 1 - _fade(near, 0, SHORE)
    xs, ys, S = _pool["x"], _pool["y"], _pool["shore"]
    x, y = np.asarray(x, float), np.asarray(y, float)
    u, v = np.clip((x - xs[0]) / .05, 0, len(xs) - 1.001), np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001)
    i, j = u.astype(int), v.astype(int); u, v = u - i, v - j
    return np.where((x > xs[0]) & (x < xs[-1]), (S[i, j] * (1 - v) + S[i, j + 1] * v) * (1 - u) + (S[i + 1, j] * (1 - v) + S[i + 1, j + 1] * v) * u, 0.0)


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
    return np.where((y > KERB_N) & (y < KERB_F), road_z(x, y), path_z(x, y))


def corridor(s):
    """Middle of the diagonal common corridor, s metres in (interior x, y)."""
    c, q = math.cos(math.radians(CORR)), math.sin(math.radians(CORR))
    return HALL_X[0] - .10 - q * s + c * .50, 1.05 + c * s + q * .50


def door(u, v, z=0.0):
    return (U[0] * u + V[0] * v, U[1] * u + V[1] * v, z)


RAIL_Y, RAIL_X = 3.96, (-11.0, -6.5)
CART_N = (3.15, 1.90)                 # near-side hawker cart centre
CART_F = (-5.45, 11.70)                # far-side hawker cart centre
DRY = (((CART_N[0] - 1.75, WALL_N), (CART_N[0] + 1.85, 3.0), 2.5), ((CART_F[0] - 1.8, 10.3), (CART_F[0] + 2.0, 12.2), 2.5), ((10.4, .8), (12.8, 3.2), 2.4), ((-9.8, 12.7), (-4.4, 13.9), 4.3))      # under canvas: ((x0, y0), (x1, y1), height)

# Footprints pedestrians must clear: (x0, y0, x1, y1)
SOLIDS = {
    "far_wall_l": (-34, WALL_F - .02, ALLEY[0], 60), "far_wall_r": (ALLEY[1], WALL_F - .02, 92, 60),
    "near_wall": (CORNER_U * U[0], -20, 92, WALL_N), "siumei_counter": (-4.5, WALL_F - .18, -2.9, 14), "fish_tanks": (8.7, WALL_F - .75, 15.4, 14),
    "cart_near": (1.92, 1.52, 4.38, 2.32), "cart_far": (-6.68, 11.29, -4.22, 12.11), "cart_chestnut": (10.80, 1.86, 12.40, 2.56),
    "boxes_far_r": (-3.66, 11.27, -2.30, 11.85), "boxes_far_l": (-7.54, 11.15, -6.68, 11.67), "boxes_near": (1.36, 1.45, 2.14, 2.64), "boxes_near_b": (1.36, .55, 2.92, 1.50), "fish_near": (1.40, .82, 2.05, 1.52),
    "guardrail_06": (-5.9, 4.01, 1.65, 4.11), "guardrail": (RAIL_X[0], RAIL_Y - .05, RAIL_X[1], RAIL_Y + .05), "west_posts": (-13.4, -.6, -13.2, -.3), "tarp_pole": (4.80, 3.09, 4.90, 3.19),
    "gas_far": (-4.16, 11.62, -3.80, 11.98), "gas_near": (4.48, 1.52, 4.84, 1.88), "hydrant": (6.47, 3.60, 6.78, 3.92), "chair": (12.70, 1.38, 13.36, 2.62), "near_wall_kit": (5.34, .50, 7.34, 1.20),
}

# --- camera -----------------------------------------------------------------
# frame, x, y, z, heading (deg CCW from +X), pitch (deg up), roll.  Base path only:
# core/gait.py adds footfall-locked bob, sway, roll and breathing on top.
_d, _h, _f = door, lambda x, y, z: home(x, y, HALL_Z + z), HALL_Z
_n = 90 + math.degrees(THETA)         # heading of the view straight out of the front door
CAM = [
    # sunk back in the armchair, feet up on the stool: knees, tea table, the room, the rain
    (1,    *_h(1.40, 1.42, 1.11), _n + 86, -33.0, 0.0),
    (28,   *_h(1.40, 1.42, 1.11), _n + 87, -31.0, 0.0),
    (56,   *_h(1.40, 1.42, 1.11), _n + 90, -7.9, 0.0),
    (92,   *_h(1.40, 1.42, 1.11), _n + 90, -7.9, 0.0),
    (114,  *_h(1.41, 1.42, 1.115), _n + 68, 1.5, 0.0),
    (134,  *_h(1.53, 1.42, 1.200), _n + 82, -16.0, 0.0),            # sitting up as he takes his feet off the stool
    # feet back, weight forward over them, and up
    (160,  *_h(1.96, 1.44, 1.200), _n + 89, -38.0, 0.0),
    (184,  *_h(2.14, 1.48, 1.34), _n + 92, -27.0, 0.0),
    (206,  *_h(2.10, 1.52, 1.61), _n + 98, -9.0, 0.0),
    (214,  *_h(2.10, 1.56, 1.62), _n + 102, -7.0, 0.0),
    (237,  *_h(2.44, 2.40, 1.62), _n + 146, -5.0, 0.0),
    (263,  *_h(2.72, 3.60, 1.62), _n + 184, -4.0, 0.0),
    (296, *_h(2.36, 5.25, 1.62), _n + 243, -4.0, 0.0),
    (328, *_h(1.52, 6.80, 1.61), _n + 302, -5.0, 0.0),
    (355,  *_h(0.58, 7.05, 1.55), _n + 354.5, -5.4, 0.0),
    (387,  *_h(0.45, 5.70, 1.58), _n + 359, -6.0, 0.0),
    (420,  *_h(0.35, 4.20, 1.52), _n + 360, -7.4, 0.0),
    # a glance down left at the keys on the chest while the door lets itself open
    (437,  *_h(0.32, 3.89, 1.53), _n + 408, -38.0, 0.0),            # a glance down at the keys on the chest while the door lets itself open
    (450,  *_h(0.26, 3.66, 1.50), _n + 407.5, -37.0, 0.0),
    (470,  *_h(0.18, 3.42, 1.42), _n + 358.2, -6.8, 0.0),
    (505,  *_h(-0.08, 2.74, 1.56), _n + 358.5, -5.4, 0.0),
    # out through the door
    (540,  *_h(-0.17, 2.04, 1.58), _n + 360, -2.9, 0.0),
    (576,  *_d(0.18, -0.549, _f + 1.585), _n + 358, -8.0, 0.0),
    (589,  *_d(0.10, 0.164, _f + 1.402), _n + 356, -11.0, 0.0),
    (615,  *_d(-0.04, 1.074, 1.626), 454.5, -11.5, 0.0),
    (629,  -0.44, 1.92, 1.63, 453.0, -11.0, 0.0),
    (644,  -0.54, 2.80, 1.64, 451.5, -11.0, 0.0),
    # stop at the kerb, plant both feet, only then look down
    (655,  -0.60, 3.50, 1.64, 450.0, -11.0, 0.0),
    (665,  -0.62, 3.80, 1.63, 450.0, -11.0, 0.0),
    (684,  -0.62, 3.80, 1.63, 450.0, -13.0, 0.0),
    (731,  -0.62, 3.865, 1.47, 450.0, -83.0, -1.0),
    (744,  -0.62, 3.865, 1.46, 450.0, -84.0, -1.0),
    (760,  -0.62, 3.865, 1.47, 450.0, -82.0, -1.0),
    (804,  -0.62, 3.80, 1.63, 450.0, -6.0, 0.0),
    (817,  -0.60, 3.80, 1.64, 450.0, 4.0, 0.0),
    (860,  -0.14, 3.90, 1.66, 449.0, 22.0, 0.0),
    (906,  0.00, 3.95, 1.66, 447.6, 31.1, 0.0),
    (983,  -0.70, 2.60, 1.66, 450.0, 9.0, 0.0),
    (1060,  -1.20, 1.45, 1.66, 450.0, 0.4, 0.0),
    (1105,  -1.30, 2.70, 1.65, 410.0, -1.5, 0.0),
    (1150,  -2.10, 3.84, 1.66, 368.4, -2.9, 0.0),
    (1186, -2.95, 3.62, 1.65, 312.0, -3.0, 0.0),            # a look round at his own front door as he backs away
    (1212, -3.90, 3.62, 1.65, 309.5, -2.4, 0.0),
    (1260, -5.30, 3.80, 1.62, 333.0, 0.4, 0.0),
    (1350, -2.45, 2.62, 1.65, 314.0, -6.0, 0.0),
    # home again; the door swings shut behind
    (1403, *_d(0.6000, 1.9912, 1.64), _n + 181, -8.0, 0.0),
    (1447, *_d(0.6200, 1.0544, 1.62), _n + 180, -7.0, 0.0),
    (1470, *_d(0.6212, 0.4812, 1.80), _n + 178, -5.0, 0.0),
    (1496, *_d(0.5842, -0.2402, _f + 1.59), _n + 174, -4.0, 0.0),
    (1540, *_h(-0.05, 2.30, 1.62), _n + 172, -4.0, 0.0),
    (1578, *_h(0.34, 3.90, 1.62), _n + 174, -4.0, 0.0),
    (1618, *_h(0.92, 4.72, 1.62), _n + 128, -4.0, 0.0),
    (1652, *_h(2.38, 4.80, 1.62), _n + 60, -4.0, 0.0),
    (1688, *_h(2.74, 3.56, 1.62), _n + 6, -4.0, 0.0),
    (1722, *_h(2.42, 2.34, 1.62), _n + 10, -5.0, 0.0),
    (1748, *_h(2.10, 1.54, 1.56), _n + 64, -9.0, 0.0),
    (1768, *_h(2.00, 1.44, 1.14), _n + 80, -24.0, 0.0),
    (1786, *_h(1.42, 1.42, 1.12), _n + 90, -8.0, 0.0),
    (1800, *_h(1.415, 1.42, 1.115), _n + 91, -11.0, 0.0),
]


# the glance at the key dish turns the head on its own clock, slower than the body walks and clear of both stills: even speed
# with soft ends, so the whole rotation stays under 4.5 degrees a frame. (frame, value)
GLANCE = {"heading": [(416, _n + 360), (425, _n + 360), (440, _n + 408.5), (451, _n + 407.5), (465, _n + 358.2), (474, _n + 358.2)],
          "pitch": [(416, -7.4), (429, -7.4), (441, -38.5), (449, -38.0), (462, -6.8), (474, -6.8)]}


def cam_at(frame):
    for row in CAM:
        if row[0] == frame:
            return row[1:]
    raise KeyError(frame)


HOLD = 5                              # the walker pauses for a third of a second on each hero beat


def cam_keys():
    """CAM with a short dwell around every hero beat (no smear in the stills)."""
    out = []
    for row in CAM:
        out += [(row[0] + d, *row[1:]) for d in ((-HOLD, 0, HOLD) if row[0] in SHOTS else (-5, 0, 4) if row[0] == INTERIOR[3] else (-4, 0, 4) if row[0] == INTERIOR[2] else (-3, 0, 4) if row[0] == INTERIOR[1] else (0,))]
    return out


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
    """World point -> Gold-pixel coordinates (x, y, depth) for a hero frame."""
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
