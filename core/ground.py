"""Shared ground height function z(x, y) for Night Apartment to Neon City POV.
Guarantees zero floating shoes/props across interior floor, stoop steps, wet sidewalk, curb, asphalt road, and neon alley.
Pure Python + math (no bpy).
"""
import math
import layout as L


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def z(x, y):
    # Inside apartment
    if y <= 0.0:
        return 0.0

    # Stoop zone directly outside door
    st = L.STOOP
    if st["x0"] <= x <= st["x1"] and y <= st["step2_y1"]:
        if y <= st["landing_y1"]:
            return st["landing_z"]
        elif y <= st["step1_y1"]:
            return st["step1_z"]
        else:
            return st["sidewalk_z"]

    # Near sidewalk (0 <= y <= 4.60)
    if y <= L.SIDEWALK_NEAR["y1"]:
        base = L.SIDEWALK_NEAR["z"]
        # Gentle urban sidewalk micro-undulation & shallow hero puddle depression
        wave = 0.004 * math.sin(x * 0.7) * math.cos(y * 0.9)
        pd = L.PUDDLE_HERO
        d2 = ((x - pd["x"]) / pd["rx"]) ** 2 + ((y - pd["y"]) / pd["ry"]) ** 2
        puddle = -0.008 * max(0.0, 1.0 - d2) if d2 < 1.0 else 0.0
        # Keep stoop edge clean
        stoop_fade = _smoothstep(1.6, 2.3, y) if (st["x0"] - 0.3 <= x <= st["x1"] + 0.3) else 1.0
        return base + (wave + puddle) * stoop_fade

    # Asphalt street (4.60 < y < 12.80)
    if y < L.ROAD["y1"]:
        y0, y1 = L.ROAD["y0"], L.ROAD["y1"]
        u = (y - y0) / (y1 - y0)  # 0 at near curb, 1 at far curb
        crown = L.ROAD["crown"] * math.sin(math.pi * u)
        und = 0.005 * math.sin(x * 0.45 + 1.1) * math.sin(y * 0.6)
        return L.ROAD["z"] + crown + und

    # Far sidewalk / alley apron (y >= 12.80)
    al = L.NEON_ALLEY
    if al["x0"] <= x <= al["x1"] and y >= L.SIDEWALK_FAR["y0"]:
        t = _smoothstep(12.8, 15.2, y)
        return L.ROAD["z"] * (1.0 - t) + al["z"] * t
    return L.SIDEWALK_FAR["z"] + 0.003 * math.sin(x * 0.6) * math.cos(y * 0.8)


def surface_kind(x, y):
    """Returns surface material category for footstep audio and shoe contact."""
    if y <= -0.10:
        if -2.8 <= x <= -0.8 and -4.5 <= y <= -1.9:
            return "rug"
        if abs(x) <= 0.42 and -0.95 <= y <= -0.40:
            return "mat"
        return "wood"
    if y <= 0.05:
        return "threshold"
    st = L.STOOP
    if st["x0"] <= x <= st["x1"] and y <= st["step2_y1"]:
        return "stoop_concrete"
    if y <= L.SIDEWALK_NEAR["y1"]:
        pd = L.PUDDLE_HERO
        d2 = ((x - pd["x"]) / pd["rx"]) ** 2 + ((y - pd["y"]) / pd["ry"]) ** 2
        if d2 < 1.15:
            return "wet_puddle"
        return "wet_concrete"
    return "wet_asphalt"
