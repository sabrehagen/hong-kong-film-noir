"""Shared gentle urban night breeze / draft function for curtains, hanging banners, steam wisps, damp litter, and sound."""
import math


def gust(t, x=0.0, y=0.0):
    """Returns (vx, vy, strength) in m/s at time t (seconds) and position (x, y)."""
    # Gentle night breeze channeling along the street (+X) and slightly down the neon alley (-Y)
    base = 0.55 + 0.35 * math.sin(0.37 * t + 0.4) + 0.22 * math.sin(0.83 * t + 0.12 * x - 0.07 * y)
    pulse = 0.18 * math.sin(1.75 * t + 0.25 * x + 0.19 * y)
    s = max(0.05, base + pulse)
    # Indoors is much calmer unless near open doorway
    if y < -0.25:
        s *= 0.18
    ang = math.radians(18.0 + 14.0 * math.sin(0.23 * t))
    return s * math.cos(ang), -s * math.sin(ang) * 0.4, s
