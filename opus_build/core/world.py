"""Single source of truth for the street layout (pure data, no bpy).

Metres, Z up. X runs along the street, +Y crosses the road from #408 to the
far side. The #408 frontage is a 22 degree chamfered corner: `door(u, v, z)`
maps frontage coordinates (u along the wall, v out of the wall) to world.
Traffic keeps left: +X traffic uses the far lane, -X traffic the near lane.
"""
import math

FPS, FRAMES, RES = 30, 1800, (1920, 1080)
SHOTS = (540, 744, 906, 1060, 1150, 1260)          # exterior hero beats 01..06
INTERIOR = (78, 355, 420, 470)                   # interior hero beats 01..04
DOOR = dict(open_start=424, open_peak=466, close_start=1548, close_end=1612)
LOOKDOWN = (678, 813)                 # both boots stay planted through this whole window
STANCE = (-0.62, 3.74)                # ankle line while looking down
FOCAL, SENSOR = 26.7, 36.0            # one POV lens for the whole take
FPX = FOCAL / SENSOR                  # focal length in frame widths

THETA = math.radians(22.0)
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

DOOR_W, DOOR_H, PORCH = 1.30, 2.32, 0.50
LEAF = 1.26                           # one leaf, hinged on the interior left (+X), swinging inward
HALL_HW = 0.86                        # foyer half width
SEAT = dict(hip=(1.24, 1.42, .52), feet=(1.93, .150), back=(1.62, .115), draw=((133, 147), (141, 156)), rise=(152, 206), sit=(1748, 1786), centre=(1.38, 1.42))
# eyes: (first frame of closing, frames to close, frames held, frames to open); none within 12 frames of a hero beat
BLINKS = ((41, 4, 1, 6), (108, 4, 1, 6), (196, 4, 1, 6), (292, 4, 1, 6), (392, 4, 1, 7), (497, 5, 1, 8), (640, 4, 1, 6), (838, 4, 1, 6), (992, 4, 1, 6), (1202, 4, 1, 6), (1452, 4, 1, 6), (1785, 13, 3, 0))
# --- #408, in frontage space: X = -u (interior left), Y = -v (into the building) ---
FOYER = (0.59, 3.55)                  # y range, door frame to fretwork arch
LIVING = (0.98, 0.30, 5.40, 3.55)     # x0, y0, x1, y1: window room
REAR = (-1.65, 3.67, 4.35, 7.35)      # kitchenette side, open to the living room
OPENING = (1.95, 4.30)                # broad opening between the two (x range)
NOOK = (5.50, 1.90, 7.35, 3.62)       # dining nook behind the lattice screen
WINDOWS = ((1.42, 1.32, 3.00, 2.74), (3.25, 1.32, 5.12, 2.74))
CEIL = 2.62

ALLEY = (-2.9, 0.35)                  # gap in the far side frontage


def home(x, y, z=0.0):
    """Interior/frontage coordinates to world."""
    return door(-x, -y, z)


def door(u, v, z=0.0):
    return (U[0] * u + V[0] * v, U[1] * u + V[1] * v, z)


RAIL_Y, RAIL_X = 3.90, (-5.7, -2.80)
CART_N = (3.15, 2.12)                 # near-side hawker cart centre
CART_F = (-5.45, 11.70)                # far-side hawker cart centre

# Footprints pedestrians must clear: (x0, y0, x1, y1)
SOLIDS = {
    "far_wall_l": (-34, WALL_F - .02, ALLEY[0], 60), "far_wall_r": (ALLEY[1], WALL_F - .02, 92, 60),
    "near_wall": (CORNER_U * U[0], -20, 92, WALL_N), "siumei_counter": (-4.5, WALL_F - .18, -2.9, 14), "fish_tanks": (8.7, WALL_F - .75, 15.4, 14),
    "cart_near": (1.92, 1.74, 4.38, 2.54), "cart_far": (-6.68, 11.29, -4.22, 12.11), "cart_chestnut": (10.80, 1.86, 12.40, 2.56),
    "boxes_far_r": (-3.66, 11.27, -2.30, 11.85), "boxes_far_l": (-7.54, 11.15, -6.68, 11.67), "boxes_near": (1.10, 1.10, 2.0, 2.70), "fish_near": (.62, 1.24, 1.10, 1.96),
    "guardrail": (RAIL_X[0], RAIL_Y - .05, RAIL_X[1], RAIL_Y + .05), "west_posts": (-13.4, -.6, -13.2, -.3), "tarp_pole": (4.80, 3.09, 4.90, 3.19),
}

# --- camera -----------------------------------------------------------------
# frame, x, y, z, heading (deg CCW from +X), pitch (deg up), roll.  Base path only:
# core/gait.py adds footfall-locked bob, sway, roll and breathing on top.
_d, _h, _f = door, lambda x, y, z: home(x, y, HALL_Z + z), HALL_Z
CAM = [
    # seated in the armchair: own knees and the tea table, up to the room, across to the rain
    (1,    *_h(1.21, 1.42, 1.14), 198.0, -35.0, 0.0),
    (28,   *_h(1.21, 1.42, 1.14), 199.0, -34.0, 0.0),
    (56,   *_h(1.22, 1.42, 1.145), 202.0, -3.6, 0.0),
    (92,   *_h(1.22, 1.42, 1.145), 202.0, -3.6, 0.0),
    (114,  *_h(1.22, 1.42, 1.14), 180.0, 1.5, 0.0),
    (134,  *_h(1.24, 1.42, 1.135), 194.0, -14.0, 0.0),
    # feet back, weight forward over them, and up
    (160,  *_h(1.60, 1.44, 0.99), 201.0, -38.0, 0.0),
    (184,  *_h(1.74, 1.48, 1.34), 204.0, -27.0, 0.0),
    (206,  *_h(1.70, 1.52, 1.61), 210.0, -9.0, 0.0),
    (218,  *_h(1.70, 1.56, 1.62), 214.0, -7.0, 0.0),
    (243,   *_h(2.10, 2.44, 1.62), 262.0, -5.0, 0.0),
    (270,   *_h(2.62, 3.62, 1.62), 300.0, -4.0, 0.0),
    (300,  *_h(1.72, 4.90, 1.62), 356.0, -4.0, 0.0),
    (328,  *_h(0.66, 5.86, 1.62), 414.0, -5.0, 0.0),
    (355,  *_h(-0.20, 6.26, 1.55), 470.5, -5.2, 0.0),
    (387,  *_h(-0.07, 5.25, 1.58), 472.0, -6.5, 0.0),
    (420,  *_h(0.00, 4.20, 1.52), 472.0, -7.5, 0.0),
    (447,  *_h(0.02, 3.62, 1.49), 472.0, -6.2, 0.0),
    (470,  *_h(0.03, 3.05, 1.46), 471.5, -5.2, 0.0),
    (505,  *_h(0.24, 2.14, 1.60), 465.0, -4.8, 0.0),
    # out through the door
    (540,  *_d(-0.47, -1.18, _f + 1.62), 458.6, -4.6, 0.0),
    (582,  *_d(-0.14, 0.28, _f + 1.56), 458.0, -9.0, 0.0),
    (622,  -0.50, 2.08, 1.64, 453.0, -11.0, 0.0),
    # stop at the kerb, plant both feet, only then look down
    (658,  -0.62, 3.80, 1.63, 450.0, -11.0, 0.0),
    (684,  -0.62, 3.80, 1.63, 450.0, -13.0, 0.0),
    (731,  -0.62, 3.88, 1.51, 450.0, -83.0, -1.0),
    (744,  -0.62, 3.88, 1.50, 450.0, -84.0, -1.0),
    (760,  -0.62, 3.88, 1.51, 450.0, -82.0, -1.0),
    (804,  -0.62, 3.80, 1.63, 450.0, -6.0, 0.0),
    (817,  -0.60, 3.80, 1.64, 450.0, 4.0, 0.0),
    (860,  -0.14, 3.90, 1.66, 449.0, 22.0, 0.0),
    (906,  0.00, 3.95, 1.66, 447.6, 31.1, 0.0),
    (983,  -0.70, 2.60, 1.66, 450.0, 9.0, 0.0),
    (1060,  -1.20, 1.45, 1.66, 450.0, 0.4, 0.0),
    (1105,  -1.30, 2.70, 1.65, 410.0, -1.5, 0.0),
    (1150,  -2.10, 3.84, 1.66, 368.4, -2.9, 0.0),
    (1200,  -3.60, 3.86, 1.65, 352.0, -1.0, 0.0),
    (1260, -5.10, 3.66, 1.66, 334.5, -0.6, 0.0),
    (1350, -2.60, 2.70, 1.65, 320.0, -6.0, 0.0),
    # home again; the door swings shut behind
    (1420, *_d(-0.10, 1.75, 1.66), 294.0, -8.0, 0.0),
    (1475, *_d(-0.02, 0.35, _f + 1.60), 292.0, -5.0, 0.0),
    (1540, *_h(0.00, 2.20, 1.62), 292.0, -4.0, 0.0),
    (1578, *_h(0.05, 3.80, 1.62), 286.0, -4.0, 0.0),
    (1618, *_h(0.85, 4.80, 1.62), 240.0, -4.0, 0.0),
    (1652, *_h(2.42, 4.70, 1.62), 172.0, -4.0, 0.0),
    (1688, *_h(2.62, 3.56, 1.62), 118.0, -4.0, 0.0),
    (1722, *_h(2.20, 2.50, 1.62), 122.0, -5.0, 0.0),
    (1748, *_h(1.68, 1.54, 1.58), 176.0, -9.0, 0.0),
    (1768, *_h(1.60, 1.44, 1.10), 192.0, -24.0, 0.0),
    (1786, *_h(1.24, 1.42, 1.12), 202.0, -8.0, 0.0),
    (1800, *_h(1.23, 1.42, 1.11), 203.0, -11.0, 0.0),
]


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
        out += [(row[0] + d, *row[1:]) for d in ((-HOLD, 0, HOLD) if row[0] in SHOTS else (-2, 0, 2) if row[0] in INTERIOR[1:3] else (0,))]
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
