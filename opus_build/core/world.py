"""Single source of truth for the street layout (pure data, no bpy).

Metres, Z up. X runs along the street, +Y crosses the road from #408 to the
far side. The #408 frontage is a 10 degree chamfered corner: `door(u, v, z)`
maps frontage coordinates (u along the wall, v out of the wall) to world.
Traffic keeps left: +X traffic uses the far lane, -X traffic the near lane.
"""
import math

FPS, FRAMES, RES = 30, 1800, (1920, 1080)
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
LEAF, SWING, JAMB = 1.03, 95.0, 0.875  # the narrow green door hangs on the interior left (hinge at JAMB) and swings in
HALL_X, ARCH_X = (-1.97, 1.10), (-0.31, 1.03)      # tiled foyer and fretwork arch
HALL_N = -0.38                        # papered partition that makes the foyer a narrow hall with the green door dead centre
PORCH_X = (-1.22, 0.10)               # clear width of the street door as Shot 06 sees it, narrower than the opening the hall needs
SETS = ((874, 894), (1584, 1604))     # porch front, right-hand steps and crates change over while he looks up at the signs, and back once he is indoors
RAIL_IN = (1190, 1206)                # the kerb guardrail of Shot 06 rises while he glances round at the door of #408
FLY = ((441, 450), (1692, 1706), 3.0)  # it is a flown set wall: up while he glances at the key dish, down again while he is in the window room
FLOWN = {"HALL_partition": FLY[:2], "HALL_street_neon": FLY[:1], "HALL_guardrail": (RAIL_IN,)}      # everything else called HALL_* moves in SETS
STEPS = (-1.24, 1.72)                 # stone steps, extent along the wall (frontage u)
SEAT = dict(hip=(1.70, 1.42, .50), feet=(2.25, .125), stool=.205, back=(2.06, .115), draw=((133, 147), (141, 156)), rise=(152, 206), sit=(1748, 1786), centre=(1.665, 1.42))
# eyes: (first frame of closing, frames to close, frames held, frames to open); none within 12 frames of a hero beat
BLINKS = ((41, 4, 1, 6), (108, 4, 1, 6), (196, 4, 1, 6), (292, 4, 1, 6), (392, 4, 1, 7), (497, 5, 1, 8), (640, 4, 1, 6), (838, 4, 1, 6), (992, 4, 1, 6), (1202, 4, 1, 6), (1452, 4, 1, 6), (1785, 13, 3, 0))
# --- #408, in frontage space: X = -u (interior left), Y = -v (into the building) ---
FOYER = (0.45, 3.55)                  # y range, door frame to fretwork arch
LIVING = (1.175, 0.30, 5.40, 3.55)     # x0, y0, x1, y1: window room
REAR = (-1.22, 3.67, 4.35, 7.95)      # kitchenette side, open to the living room
OPENING = (2.15, 4.30)                # broad opening between the two (x range)
NOOK = (5.50, 1.90, 7.35, 3.62)       # dining nook behind the lattice screen
WINDOWS = ((1.80, 1.32, 3.14, 2.74), (3.36, 1.32, 5.22, 2.74))
CEIL = 2.62
STOVE_Y = 4.62                        # gas ring on the kitchen counter

ALLEY = (-2.9, 0.35)                  # gap in the far side frontage


def home(x, y, z=0.0):
    """Interior/frontage coordinates to world."""
    return door(-x, -y, z)


CORR = 53.0                                                   # the common corridor leaves the foyer on this bias


def corridor(s):
    """Middle of the diagonal common corridor, s metres in (interior x, y)."""
    c, q = math.cos(math.radians(CORR)), math.sin(math.radians(CORR))
    return HALL_X[0] - .10 - q * s + c * .50, 1.05 + c * s + q * .50


def door(u, v, z=0.0):
    return (U[0] * u + V[0] * v, U[1] * u + V[1] * v, z)


RAIL_Y, RAIL_X = 3.96, (-11.0, -6.5)
CART_N = (3.15, 1.90)                 # near-side hawker cart centre
CART_F = (-5.45, 11.70)                # far-side hawker cart centre

# Footprints pedestrians must clear: (x0, y0, x1, y1)
SOLIDS = {
    "far_wall_l": (-34, WALL_F - .02, ALLEY[0], 60), "far_wall_r": (ALLEY[1], WALL_F - .02, 92, 60),
    "near_wall": (CORNER_U * U[0], -20, 92, WALL_N), "siumei_counter": (-4.5, WALL_F - .18, -2.9, 14), "fish_tanks": (8.7, WALL_F - .75, 15.4, 14),
    "cart_near": (1.92, 1.52, 4.38, 2.32), "cart_far": (-6.68, 11.29, -4.22, 12.11), "cart_chestnut": (10.80, 1.86, 12.40, 2.56),
    "boxes_far_r": (-3.66, 11.27, -2.30, 11.85), "boxes_far_l": (-7.54, 11.15, -6.68, 11.67), "boxes_near": (1.36, 1.45, 2.14, 2.64), "boxes_near_b": (1.36, .55, 2.92, 1.50), "fish_near": (1.40, .82, 2.05, 1.52),
    "guardrail_06": (-5.9, 4.01, 1.65, 4.11), "guardrail": (RAIL_X[0], RAIL_Y - .05, RAIL_X[1], RAIL_Y + .05), "west_posts": (-13.4, -.6, -13.2, -.3), "tarp_pole": (4.80, 3.09, 4.90, 3.19),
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
    (134,  *_h(1.53, 1.42, 1.165), _n + 82, -16.0, 0.0),
    # feet back, weight forward over them, and up
    (160,  *_h(1.96, 1.44, 1.165), _n + 89, -38.0, 0.0),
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
