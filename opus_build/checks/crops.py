"""1:1 (100 % zoom) Gold | render crop sheet of the nine surfaces the judges inspect, and
the flat-surface micro-texture ratio that catches smooth, plastic-looking CG. Everything is measured
and shown at the pixel grid Gold was painted on (1664 x 936): Gold is never resampled, the render is
averaged down to it.

  python3 checks/crops.py STILLS_DIR        writes surface_crops_1to1.jpg

Ratio: on pixels that belong to no edge (gradient of the 5x5 mean under EDGE levels per
pixel), the RMS of luma minus its 5x5 mean, render over Gold. 1.0 = as much fine texture.
"""
import glob, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.paths import GOLD

FULL, NATIVE, EDGE, TARGET = (1920, 1080), (1664, 936), 5.0, .88
HOUSE = os.path.dirname(GOLD) + "/hk_interior_v1"
# title, still, Gold set, index, window (x, y) in the 1920 x 1080 frame of a 384 x 280 px crop on the native grid
WINDOWS = [("1 Wall behind neon", "f0906_dev", GOLD, 2, 1276, 118), ("2 Sign black backing", "f0906_dev", GOLD, 2, 1335, 618), ("3 Pants and boots", "f0744_dev", GOLD, 1, 754, 618),
           ("4 Pavers and kerb", "f0744_dev", GOLD, 1, 236, 418), ("5 Steam and stall", "f1150_dev", GOLD, 4, 1215, 458), ("6 Street canyon", "f1150_dev", GOLD, 4, 814, 238),
           ("7 Table and knees", "i01_living", HOUSE, 0, 296, 617), ("8 Kitchen benchtop", "i02_kitchenette", HOUSE, 1, 1475, 617), ("9 Wallpaper and door", "i03_hallway", HOUSE, 2, 154, 357)]
CW, CH = 384, 280


def gold(folder, i):
    return cv2.resize(cv2.imread(sorted(glob.glob(folder + "/0*.png"))[i]), FULL, interpolation=cv2.INTER_CUBIC)


def native(folder, i):
    """Gold as it is on disk."""
    im = cv2.imread(sorted(glob.glob(folder + "/0*.png"))[i])
    if im.shape[1::-1] != NATIVE:
        raise ValueError(f"{folder}/{i}: Gold is {im.shape}, expected {NATIVE}")
    return im


def ours(path):
    return cv2.resize(cv2.imread(path), NATIVE, interpolation=cv2.INTER_AREA)


def spot(x, y):
    """Top left corner of a window on the native grid."""
    return min(round(x * NATIVE[0] / FULL[0]), NATIVE[0] - CW), min(round(y * NATIVE[1] / FULL[1]), NATIVE[1] - CH)


def micro(im):
    """RMS fine texture (levels) on flat ground, and the share of pixels that counts as flat."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = cv2.blur(g, (5, 5))
    grad = np.hypot(cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=3)) / 8
    flat = (grad < EDGE) & (m > 14) & (m < 236)
    return float(np.sqrt(np.mean((g - m)[flat] ** 2))) if flat.sum() > 200 else 0.0, float(flat.mean())


def ratios(d):
    """{still: ratio} for whole frames and {window: ratio} for the nine surfaces."""
    F, C = {}, {}
    names = [("f0540_dev", GOLD, 0), ("f0744_dev", GOLD, 1), ("f0906_dev", GOLD, 2), ("f1060_dev", GOLD, 3), ("f1150_dev", GOLD, 4), ("f1260_dev", GOLD, 5),
             ("i01_living", HOUSE, 0), ("i02_kitchenette", HOUSE, 1), ("i03_hallway", HOUSE, 2), ("i04_threshold", HOUSE, 3)]
    for n, f, i in names:
        F[n] = round(micro(ours(f"{d}/{n}.jpg"))[0] / micro(native(f, i))[0], 3)
    for t, n, f, i, x, y in WINDOWS:
        x, y = spot(x, y)
        q = lambda im: im[y:y + CH, x:x + CW]
        C[t] = round(micro(q(ours(f"{d}/{n}.jpg")))[0] / max(micro(q(native(f, i)))[0], 1e-3), 3)
    return F, C


def sheet(d, C):
    tiles = []
    for t, n, f, i, x, y in WINDOWS:
        x, y = spot(x, y)
        a, b = native(f, i)[y:y + CH, x:x + CW], ours(f"{d}/{n}.jpg")[y:y + CH, x:x + CW]
        bar = np.full((30, 2 * CW + 4, 3), 24, np.uint8)
        cv2.putText(bar, f"{t}  |  GOLD   {os.path.basename(os.path.abspath(d)).upper()} (1:1)   micro {C[t]:.2f}", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .55, (235, 235, 235), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, np.hstack([a, np.full((CH, 4, 3), 235, np.uint8), b])]))
    gap = np.full((tiles[0].shape[0], 8, 3), 10, np.uint8)
    rows = [np.hstack([tiles[k], gap, tiles[k + 1], gap, tiles[k + 2]]) for k in (0, 3, 6)]
    cv2.imwrite(f"{d}/surface_crops_1to1.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 95])


if __name__ == "__main__":
    d = sys.argv[1]
    F, C = ratios(d)
    sheet(d, C)
    print("[micro] frames", F)
    print("[micro] surfaces", C)
