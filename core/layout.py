"""MASTER FLOOR & STREET PLAN — Night Apartment to Neon City POV.
Metres, Z up. Origin = centre of apartment front exit door threshold, at finished interior floor level (z=0), on the OUTSIDE face of the building wall (y=0).
+Y = out onto stoop, sidewalk, street, and neon cross-alley.
-Y = back into the apartment.
+X = right when standing inside looking out the door.
No bpy here. Every module imports this file so coordinates never drift.
"""

FPS, FRAMES = 30, 1800
RES = (1920, 1080)

def frame(t):
    return 1 + int(round(t * FPS))

# --- APARTMENT INTERIOR (y < 0) ---
ROOM = dict(x0=-3.6, x1=4.4, y0=-5.66, y1=-0.22, ceil=2.65)
WALL_T = 0.22  # exterior masonry wall y = -0.22 .. 0.0

DOOR = dict(
    x=0.0, w=0.92, h=2.08,
    hinge_x=+0.46, hinge_y=-0.20,
    handle_x=-0.39, handle_z=0.98,
    open_deg=98.0,  # inswing toward +X into apartment
    glass_z0=1.05, glass_z1=1.92,  # wired/frosted glass upper pane letting neon glow bleed in
)

WIN_LIVING = dict(x=-2.25, w=1.65, z0=0.65, z1=2.12)   # street-facing window left of door, with blinds
WIN_KITCHEN = dict(x=3.00, w=1.15, z0=1.05, z1=2.08)   # street-facing window right of door, over sink
HALL = dict(x0=-0.75, x1=0.35, h=2.10, wall="y0", depth=2.5)

CHAIR = dict(x=-1.75, y=-4.15, face_deg=8.0, seat_z=0.43, arm_z=0.62)
SOFA = dict(x=-3.05, y=-2.55)
COFFEE_TABLE = dict(x=-2.02, y=-2.68, z=0.42, w=0.52, d=1.02, rot_deg=-3.0)
FLOOR_LAMP = dict(x=-2.55, y=-4.55, z=1.52)  # warm 2700K tungsten pool near armchair
KITCHEN = dict(back_run_x=(1.75, 4.4), right_run_y=(-3.7, -0.22), counter_z=0.91, depth=0.62, fridge=(4.02, -4.15))
DINING = dict(x=2.05, y=-3.35)
MAT_IN = dict(x=0.0, y=-0.68, w=0.78, d=0.46)
WALK_LANE_IN = [(-1.70, -3.65), (-0.75, -2.55), (-0.12, -1.25), (-0.04, -0.82)]

# --- STOOP & OWN APARTMENT BUILDING FACADE (y = 0 .. 1.8) ---
STOOP = dict(
    x0=-1.15, x1=1.15,
    landing_y0=0.0, landing_y1=1.15, landing_z=-0.06,
    step1_y1=1.48, step1_z=-0.21,
    step2_y1=1.80, sidewalk_z=-0.36,
)
BUILDING_OWN = dict(x0=-11.0, x1=13.0, y_face=0.0, y_back=-10.0, h=14.5, stories=4)

# --- NEAR SIDEWALK, STREET & FAR SIDEWALK ---
SIDEWALK_NEAR = dict(x0=-45.0, x1=45.0, y0=0.0, y1=4.60, z=-0.36)
ROAD = dict(x0=-50.0, x1=50.0, y0=4.60, y1=12.80, z=-0.50, crown=0.03)
SIDEWALK_FAR = dict(x0=-45.0, x1=45.0, y0=12.80, y1=15.20, z=-0.36)

# Puddle & hero look-down spot on near sidewalk
LOOK_DOWN_SPOT = dict(x=-0.45, y=3.85, z=-0.36)
PUDDLE_HERO = dict(x=-0.52, y=3.98, rx=0.65, ry=0.42)

# Street furniture & vehicles
VENDING = dict(x=3.35, y=0.62, w=1.18, d=0.78, h=1.92, z=-0.36)  # glowing retro vending machine on near sidewalk
STREETLIGHT_L = dict(x=-4.8, y=4.25, z=-0.36, h=6.4)
STREETLIGHT_R = dict(x=9.5, y=4.25, z=-0.36, h=6.4)
STREETLIGHT_FAR_L = dict(x=-9.2, y=13.15, z=-0.36, h=6.4)
STREETLIGHT_FAR_R = dict(x=7.2, y=13.15, z=-0.36, h=6.4)
CAR_LEFT = dict(x=-7.4, y=6.35, z=-0.49, yaw_deg=2.5)
CAR_RIGHT = dict(x=8.4, y=6.40, z=-0.49, yaw_deg=-1.5)
SCOOTER = dict(x=5.4, y=1.35, z=-0.36, yaw_deg=118.0)
STEAM_MANHOLE = dict(x=0.8, y=8.2, z=-0.47)

# --- OPPOSITE BUILDINGS & HERO NEON ALLEY (y >= 15.2) ---
SHOP_RAMEN = dict(x0=-9.0, x1=-1.2, y_face=15.2, depth=8.0, h=18.5)        # warm amber/pink ramen/noodle shop + 5 stories
NEON_ALLEY = dict(x0=-1.2, x1=2.8, y0=15.2, y1=58.0, z=-0.44)             # deep glowing neon canyon directly ahead!
SHOP_LAUNDROMAT = dict(x0=2.8, x1=11.5, y_face=15.2, depth=8.0, h=19.5)   # cool cyan 24h laundromat/arcade + 5 stories

# Street flanking buildings left & right
BLOCK_FAR_L = dict(x0=-42.0, x1=-9.0, y_face=15.2, h=22.0)
BLOCK_FAR_R = dict(x0=11.5, x1=42.0, y_face=15.2, h=21.0)
BLOCK_NEAR_L = dict(x0=-42.0, x1=-11.0, y_face=0.0, h=16.0)
BLOCK_NEAR_R = dict(x0=13.0, x1=42.0, y_face=0.0, h=17.0)

# --- WALK PATH OUTSIDE ---
WALK_OUT = [
    (0.0, 0.0),
    (0.0, 0.85),
    (0.0, 1.32),
    (-0.08, 1.98),
    (-0.28, 2.95),
    (-0.45, 3.85),
]

# --- EYE & CAMERA DEFAULTS ---
EYE = dict(stand=1.68, sit=1.17, hfov_deg=78.0)
