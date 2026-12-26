"""Report Rec.709 display measurements for the six developed HK street stills.

Run python3 work/LIGHT/measure.py path/to/stills/f*_dev.jpg after post/still.py.
The crop edges truncate to integer pixels, matching the original R7 audit.
"""
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

LUMA = np.array([.2126, .7152, .0722])
ROAD = {
    385: (.17, .32, .777, .905),
    650: (.40, .90, 0., .15),
    1060: (.05, .41, .875, .986),
    1150: (.455, .49, .72, .95),
}


def measure(path):
    frame = int(re.search(r"f(\d{4})", Path(path).stem)[1])
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=float)
    h, w = rgb.shape[:2]
    luma = rgb @ LUMA

    def balance(crop):
        red, _, blue = crop.mean(axis=(0, 1))
        return f"median={np.median(crop @ LUMA):.2f} R:B={red/blue:.4f}"

    fields = [f"f{frame:04d} {w}x{h}", balance(rgb)]
    if frame == 1150:
        fields.append("right 52% " + balance(rgb[:, int(.48*w):]))
    if frame in ROAD:
        x0, x1, y0, y1 = ROAD[frame]
        road = luma[int(h*y0):int(h*y1), int(w*x0):int(w*x1)]
        med, p90, p99 = np.percentile(road, [50, 90, 99])
        adjacent = np.concatenate([np.abs(np.diff(road, axis=i)).ravel() for i in (0, 1)])
        fields.append(f"road median={med:.2f} P90={p90:.2f} P99={p99:.2f} "
                      f">=128={np.mean(road >= 128):.2%} adjP90={np.percentile(adjacent, 90):.2f}")
    return " | ".join(fields)


if __name__ == "__main__":
    for still in sorted(sys.argv[1:]):
        print(measure(still))
