"""Single source of truth for the street layout (pure data, no bpy).

Metres, Z up. X runs along the street, +Y crosses the road from #408 to the
far side. The #408 frontage is a 22 degree chamfered corner: `door(u, v, z)`
maps frontage coordinates (u along the wall, v out of the wall) to world.
Traffic keeps left: +X traffic uses the far lane, -X traffic the near lane.
"""
import math

FPS, FRAMES, RES = 30, 1800, (1920, 1080)
SHOTS = (385, 650, 860, 1060, 1150, 1260)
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
LEAF_MAIN, LEAF_SIDE = 0.80, 0.44
HALL_HW, HALL_L = 0.86, 12.0
HALL_SKEW = math.tan(math.radians(32))  # the hall follows the block, not the chamfer

ALLEY = (-2.9, 0.35)                  # gap in the far side frontage


def door(u, v, z=0.0):
    return (U[0] * u + V[0] * v, U[1] * u + V[1] * v, z)


RAIL_Y, RAIL_X = 3.90, (-5.7, -2.80)
RAIL_X2 = (2.95, 4.90)                # resumes past the crossing; hidden from the doorway by the pier
CART_N = (3.15, 2.12)                 # near-side hawker cart centre
CART_F = (-5.45, 11.70)                # far-side hawker cart centre

# Footprints pedestrians must clear: (x0, y0, x1, y1)
SOLIDS = {
    "far_wall_l": (-34, WALL_F - .02, ALLEY[0], 60), "far_wall_r": (ALLEY[1], WALL_F - .02, 92, 60),
    "near_wall": (CORNER_U * U[0], -20, 92, WALL_N), "siumei_counter": (-4.5, WALL_F - .18, -2.9, 14), "fish_tanks": (8.7, WALL_F - .75, 15.4, 14),
    "cart_near": (1.92, 1.74, 4.38, 2.54), "cart_far": (-6.68, 11.29, -4.22, 12.11), "cart_chestnut": (10.80, 1.86, 12.40, 2.56),
    "boxes_far_r": (-3.66, 11.27, -2.30, 11.85), "boxes_far_l": (-7.54, 11.15, -6.68, 11.67), "boxes_near": (1.10, 1.10, 2.0, 2.70), "fish_near": (.62, 1.24, 1.10, 1.96),
    "guardrail": (RAIL_X[0], RAIL_Y - .05, RAIL_X[1], RAIL_Y + .05), "guardrail_2": (RAIL_X2[0], RAIL_Y - .05, RAIL_X2[1], RAIL_Y + .05), "tarp_pole": (4.80, 3.09, 4.90, 3.19),
}

# --- camera -----------------------------------------------------------------
# frame, x, y, z, heading (deg CCW from +X), pitch (deg up), roll
_d = door
CAM = [
    (1,    *_d(-3.55, -3.60, HALL_Z + 1.62), 60.0, -4.0, 0.0),
    (70,   *_d(-3.35, -3.55, HALL_Z + 1.62), 20.0, -6.0, 0.0),
    (130,  *_d(-2.00, -3.62, HALL_Z + 1.62), 22.0, -3.0, 0.0),
    (190,  *_d(0.05, -3.60, HALL_Z + 1.63), 28.0, -2.0, 0.0),
    (240,  *_d(1.28, -2.95, HALL_Z + 1.62), 126.0, -2.0, 0.0),
    (310,  *_d(0.50, -1.95, HALL_Z + 1.63), 134.0, -4.0, 0.0),
    (350,  *_d(0.04, -1.52, HALL_Z + 1.63), 112.0, -4.5, 0.0),
    (385,  *_d(-0.40, -1.06, HALL_Z + 1.62), 98.0, -4.6, 0.0),
    (440,  *_d(-0.05, 0.40, HALL_Z + 1.52), 98.0, -9.0, 0.0),
    (500,  -0.55, 1.90, 1.66, 95.0, -20.0, 0.0),
    (570,  -0.62, 3.65, 1.62, 91.0, -55.0, 0.0),
    (650,  -0.62, 4.08, 1.36, 90.0, -88.5, -2.0),
    (735,  -0.30, 3.80, 1.64, 90.0, -20.0, 0.0),
    (860,  0.00, 3.95, 1.66, 89.0, 31.7, 0.0),
    (960,  -0.70, 2.60, 1.66, 90.0, 9.0, 0.0),
    (1060, -1.20, 1.45, 1.66, 90.0, 0.4, 0.0),
    (1105, -1.30, 2.70, 1.65, 50.0, -1.5, 0.0),
    (1150, -2.10, 3.84, 1.66, 8.4, -2.9, 0.0),
    (1200, -3.60, 3.86, 1.65, -8.0, -1.0, 0.0),
    (1260, -5.10, 3.66, 1.66, -25.5, -0.6, 0.0),
    (1350, -2.60, 2.70, 1.65, -40.0, -6.0, 0.0),
    (1420, *_d(-0.10, 1.75, 1.66), -66.0, -8.0, 0.0),
    (1475, *_d(-0.04, 0.35, HALL_Z + 1.60), -68.0, -5.0, 0.0),
    (1540, *_d(0.45, -1.45, HALL_Z + 1.62), -46.0, -3.0, 0.0),
    (1620, *_d(1.25, -3.05, HALL_Z + 1.62), -95.0, -3.0, 0.0),
    (1690, *_d(-0.40, -3.60, HALL_Z + 1.62), -158.0, -4.0, 0.0),
    (1800, *_d(-3.20, -3.55, HALL_Z + 1.62), 128.0, -3.0, 0.0),
]


def cam_at(frame):
    for row in CAM:
        if row[0] == frame:
            return row[1:]
    raise KeyError(frame)


HOLD = 5                              # the walker pauses for a third of a second on each hero beat


def cam_keys():
    """CAM with a short dwell around every hero frame (no smear in the stills)."""
    out = []
    for row in CAM:
        out += [(row[0] + d, *row[1:]) for d in ((-HOLD, 0, HOLD) if row[0] in SHOTS else (0,))]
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
