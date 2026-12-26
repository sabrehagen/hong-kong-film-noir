"""Near side beyond #408: the lane of shops the corridor shot walks into, plus
the dark tenements behind the camera that only ever appear in reflections."""
import random
import numpy as np
from core import world as W
from core.geo import Geo, T, Rz
from core.kit import Parts, shopfront, tenement
from core.mats import M
from modules.farside import awning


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
            for z in np.linspace(.1, 2.7, 27):
                g.box((4.0, -.04, z), (3.3, .04, .092), M("shutter"), bev=.013)
            g.box((4.0, -.10, 2.92), (3.5, .24, .36), M("shutter"), bev=.02)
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
    # behind the camera: closes the street for reflections and the opening frames
    x = -8.0                                                  # clear of the dining nook
    for j in range(3):
        w = 9.5
        Mw = T(x, -2.25, 0) @ Rz(180)
        tenement(f"BACK_{j}", coll, parts, Mw, w, 7, M(("render_c", "render_a", "render_b")[j]), 400 + j, 3.7, 3.05, .3, 2.0)
        shopfront(f"BACKSHOP_{j}", coll, Mw @ T(.3, .02, 0), w - .6, 2.8, 1.7, ("goods", "cafe", "goods")[j], 410 + j)
        x -= w
