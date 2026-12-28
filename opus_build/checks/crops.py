"""1:1 (100 % zoom) Gold | render crop sheet of the twelve surfaces the judges inspect, and
the flat-surface micro-texture ratio that catches smooth, plastic-looking CG. Neither picture is ever
resampled before it is measured: the render is read at its own 1920 x 1080 pixels, Gold at the 1664 x 936 it was
painted on, and the sheet shows both exactly so: every tile is 384 x 280 pixels cut straight out of its picture, checked back
against it after the sheet has been written (PNG, lossless; the JPEG beside it is for looking at).

  python3 checks/crops.py STILLS_DIR        writes surface_crops_1to1.png and .jpg
  python3 checks/crops.py DIR --presharp OUT.json [--exr EXR_DIR]      only measures: DIR holds the same stills graded with post/grade.py --no-sharpen (render/final.sh presharp)

Ratio: on pixels that belong to no edge (gradient of the 5x5 mean under EDGE levels per
pixel), the RMS of luma minus its 5x5 mean, render over Gold. 1.0 = as much fine texture.
"""
import argparse, glob, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest
from core.paths import GOLD

FULL, NATIVE, EDGE, TARGET = (1920, 1080), (1664, 936), 5.0, .88
HOUSE = os.path.dirname(GOLD) + "/hk_interior_v1"
CW, CH = 384, 280
# title, still, Gold set, index, top left corner in the render (1920 x 1080), top left corner in Gold (1664 x 936)
WINDOWS = [("1 Wall behind neon", "f0906_dev", GOLD, 2, (1276, 118), (1106, 102)), ("2 Sign black backing", "f0906_dev", GOLD, 2, (1280, 705), (1110, 610)),
           ("3 Pants and boots", "f0744_dev", GOLD, 1, (754, 618), (653, 536)), ("4 Pavers and kerb", "f0744_dev", GOLD, 1, (236, 418), (205, 362)),
           ("5 Hawker, steam, capes", "f1150_dev", GOLD, 4, (1536, 438), (1280, 327)), ("6 Street canyon", "f1150_dev", GOLD, 4, (814, 238), (705, 206)),
           ("7 Coffee table", "i01_living", HOUSE, 0, (580, 650), (568, 656)), ("8 Kitchen benchtop", "i02_kitchenette", HOUSE, 1, (1475, 617), (1278, 535)),
           ("9 Wallpaper, wired door glass", "i03_hallway", HOUSE, 2, (537, 238), (431, 202)),
           ("10 Broken brick by the door", "f1260_dev", GOLD, 5, (1500, 780), (1230, 556)), ("11 Taxi nose and plate", "f0540_dev", GOLD, 0, (890, 650), (665, 560)), ("12 Dining nook", "i01_living", HOUSE, 0, (310, 190), (255, 240))]      # 7 looks at wood against wood: his knees, which Gold does not show, begin at the foot of it


def gold(folder, i):
    return cv2.resize(cv2.imread(sorted(glob.glob(folder + "/0*.png"))[i]), FULL, interpolation=cv2.INTER_CUBIC)


def native(folder, i):
    """Gold as it is on disk."""
    im = cv2.imread(sorted(glob.glob(folder + "/0*.png"))[i])
    if im.shape[1::-1] != NATIVE:
        raise ValueError(f"{folder}/{i}: Gold is {im.shape}, expected {NATIVE}")
    return im


def ours(path):
    im = cv2.imread(path)
    if im.shape[1::-1] != FULL:
        raise ValueError(f"{path}: {im.shape}, expected {FULL}")
    return im


def patch(im, at):
    """CH x CW pixels, untouched."""
    t = im[at[1]:at[1] + CH, at[0]:at[0] + CW]
    if t.shape != (CH, CW, 3):
        raise ValueError(f"window {at} leaves the picture {im.shape}")
    return t.copy()


def micro(im):
    """RMS fine texture (levels) on flat ground, and the share of pixels that counts as flat."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = cv2.blur(g, (5, 5))
    grad = np.hypot(cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=3)) / 8
    flat = (grad < EDGE) & (m > 14) & (m < 236)
    return float(np.sqrt(np.mean((g - m)[flat] ** 2))) if flat.sum() > 200 else 0.0, float(flat.mean())


def ratios(d):
    """{still: ratio} for whole frames and {window: ratio} for the surfaces."""
    F, C = {}, {}
    names = [("f0540_dev", GOLD, 0), ("f0744_dev", GOLD, 1), ("f0906_dev", GOLD, 2), ("f1060_dev", GOLD, 3), ("f1150_dev", GOLD, 4), ("f1260_dev", GOLD, 5),
             ("i01_living", HOUSE, 0), ("i02_kitchenette", HOUSE, 1), ("i03_hallway", HOUSE, 2), ("i04_threshold", HOUSE, 3)]
    for n, f, i in names:
        F[n] = round(micro(ours(f"{d}/{n}.jpg"))[0] / micro(native(f, i))[0], 3)
    for t, n, f, i, a, b in WINDOWS:
        C[t] = round(micro(patch(ours(f"{d}/{n}.jpg"), a))[0] / max(micro(patch(native(f, i), b))[0], 1e-3), 3)
    return F, C


def sheet(d, C):
    tiles, put = [], []
    for q, (t, n, f, i, at, bt) in enumerate(WINDOWS):
        a, b = patch(native(f, i), bt), patch(ours(f"{d}/{n}.jpg"), at)
        bar = np.full((30, 2 * CW + 4, 3), 24, np.uint8)
        cv2.putText(bar, f"{t}  |  GOLD   {os.path.basename(os.path.abspath(d)).upper()} (1:1)   micro {C[t]:.2f}", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .55, (235, 235, 235), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, np.hstack([a, np.full((CH, 4, 3), 235, np.uint8), b])]))
        y, x = q // 3 * (CH + 30) + 30, q % 3 * (2 * CW + 12)
        put += [(y, x, a), (y, x + CW + 4, b)]
    gap = np.full((tiles[0].shape[0], 8, 3), 10, np.uint8)
    im = np.vstack([np.hstack([tiles[k], gap, tiles[k + 1], gap, tiles[k + 2]]) for k in range(0, len(tiles), 3)])
    cv2.imwrite(f"{d}/surface_crops_1to1.png", im); cv2.imwrite(f"{d}/surface_crops_1to1.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])
    back = cv2.imread(f"{d}/surface_crops_1to1.png")
    if not all(np.array_equal(back[y:y + CH, x:x + CW], t) for y, x, t in put):
        raise RuntimeError("a tile on the crop sheet is not the pixels it was cut from")


def below(*tables):
    return sorted(k for t in tables for k, v in t.items() if v < TARGET)


def presharp(d, out, exr=None):
    """The same ratios on stills the grade has not sharpened, with what they were made of: checks/report.py lays them beside those of the finished pictures."""
    F, C = ratios(d)
    made = {f: manifest.frame_stamp(f"{exr}/{f}").get("sha256") for f in sorted(os.listdir(exr)) if f.startswith("f") and f.endswith(".exr")} if exr else {}
    manifest.dump(out, dict(target=TARGET, frames=F, surfaces=C, below_target=below(F, C), grade=manifest.code(manifest.GRADE_CODE), exr=made))
    return F, C


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--presharp", metavar="OUT.json", help="DIR holds unsharpened stills: write their ratios there and no sheet")
    ap.add_argument("--exr", help="folder of the EXRs they were graded from")
    a = ap.parse_args()
    if a.presharp:
        F, C = presharp(a.dir, a.presharp, a.exr)
    else:
        F, C = ratios(a.dir)
        sheet(a.dir, C)
    tag = "micro, not sharpened" if a.presharp else "micro"
    print(f"[{tag}] frames", F)
    print(f"[{tag}] surfaces", C)
