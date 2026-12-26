"""Near side beyond #408: the lane of shops the corridor shot walks into, plus
the dark tenements behind the camera that only ever appear in reflections."""
import random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rx, Rz
from core.kit import Parts, shopfront, tenement
from core.mats import M
from core.props import prop
from modules.farside import awning


def street_kit(coll):
    """What stands about in a Mong Kok street, all scanned (CC0). Footprints are in core/world.py SOLIDS, so nobody walks through it."""
    z = lambda x, y: float(W.path_z(x, y))
    for i, (n, x, y, a, h) in enumerate((("propane_tank", -3.98, 11.80, 20, .56), ("propane_tank", 4.66, 1.70, 75, .56), ("fire_hydrant", 6.62, 3.76, 200, .80), ("plastic_monobloc_chair_01", 13.02, 1.72, 118, .82), ("metal_stool_01", 13.05, 2.42, 0, .62),
                                         ("utility_box_01", 5.62, W.WALL_N + .26, 180, 1.12), ("cardboard_box_01", 6.32, W.WALL_N + .34, 12, .32), ("cardboard_box_01", 6.35, W.WALL_N + .32, 98, .30))):
        up = .315 if i == 7 else 0
        prop(n, f"KIT_{n}_{i}", coll, T(x, y, z(x, y) + up) @ Rz(a), h=h)
    prop("old_tyre", "KIT_tyre", coll, T(7.02, W.WALL_N + .17, .0) @ Rz(4) @ Rx(-9), h=.60)
    prop("korean_public_payphone_01", "KIT_payphone", coll, T(.60, W.WALL_F - .135, .96), h=.74)
    for i, (x, zz) in enumerate(((15.6, 3.42), (27.4, 6.46))):      # iron fire escapes up the far side of the canyon
        prop("modular_fire_escape", f"KIT_escape_{i}", coll, T(x, W.WALL_F - .70, zz), h=9.76)


def build(coll):
    parts = Parts()
    r = random.Random(33)
    cx = W.CORNER_U * W.U[0]
    x, i = cx, 0
    Y = W.WALL_N
    while x < 90:
        w = (7.2, 9.0)[i % 2] if i < 2 else r.uniform(8, 13)
        Mw = T(x + w, Y, 0) @ Rz(180)
        tenement(f"NEAR_{i}", coll, parts, Mw, w, r.randrange(7, 11), M(("render_b", "render_a", "render_c")[i % 3]), 200 + i, 3.7, 3.05, .27, 1.95, True)
        if i == 0:                                           # blank tiled flank + shutter behind the hawker
            g = Geo()
            g.quad((0, 0, 0), (w, 0, 0), (w, 0, 3.75), (0, 0, 3.75), M("render_b"), ((0, 0), (w, 0), (w, 3.75), (0, 3.75)))
            for q in (2.92, 4.0, 5.08):                       # three scanned roller shutters, boxes and all
                prop("rollershutter_door", f"NEAR_shutter_{q:.0f}", coll, Mw @ T(q, -.004, 0), w=1.08, only=("rollershutter_door",))
            for q, m in ((1.9, "pipe_cream"), (6.1, "steel_rust"), (6.35, "pipe_cream")):
                g.cyl((q, -.12, 0), (q, -.12, 3.8), .05, M(m), 12)
            g.obj("NEAR_flank", coll, Mw)
        elif x < 62:
            shopfront(f"NEARSHOP_{i}", coll, Mw @ T(.3, .02, 0), w - .6, 2.8, 1.7, ("cafe", "goods", "cafe")[i % 3], 300 + i)
            g = Geo()
            g.box((w / 2, -.12, 3.22), (w, .3, .9), M(("render_dark", "render_c", "taxi_red")[i % 3]), bev=.02)
            awning(g, .4, w - .4, 3.0, -.1, 2.62, -1.1, ("tarp_green", "tarp_red")[i % 2], 10, .16, .06, i)
            g.obj(f"NEARSHOP_{i}_dress", coll, Mw)
        x += w; i += 1
    street_kit(coll)
    # behind the camera: closes the street for reflections and the opening frames
    x = -8.0                                                  # clear of the dining nook
    for j in range(3):
        w = 9.5
        Mw = T(x, -2.25, 0) @ Rz(180)
        tenement(f"BACK_{j}", coll, parts, Mw, w, 7, M(("render_c", "render_a", "render_b")[j]), 400 + j, 3.7, 3.05, .3, 2.0)
        shopfront(f"BACKSHOP_{j}", coll, Mw @ T(.3, .02, 0), w - .6, 2.8, 1.7, ("goods", "cafe", "goods")[j], 410 + j)
        x -= w
