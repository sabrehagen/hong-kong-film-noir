"""Photometrics (Gold vs render), EXR validation and contact sheet.

  python3 checks/report.py STILLS_DIR EXR_DIR      (host python: cv2 + numpy)
"""
import glob, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.paths import GOLD
from core.world import SHOTS

W, H = 1440, 810
# matched road windows (fractions x0,y0,x1,y1), identical for Gold and render
ROAD = {540: (.17, .66, .42, .86), 744: (.32, .0, 1, .27), 1060: (.0, .84, 1, 1), 1150: (.36, .56, .50, 1), 1260: (.0, .62, .07, .80)}


def load(p):
    return cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_AREA)


def stats(im, f):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(float)
    b, _, r = (im[..., i].astype(float).mean() for i in range(3))
    o = dict(p10=np.percentile(g, 10), med=np.median(g), p90=np.percentile(g, 90), RB=r / b, adjP90=np.percentile(np.abs(np.diff(g, axis=1)), 90))
    if f in ROAD:
        x0, y0, x1, y1 = ROAD[f]
        q = g[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
        o.update(road_med=np.median(q), road_pct128=(q >= 128).mean() * 100, road_adjP90=np.percentile(np.abs(np.diff(q, axis=1)), 90))
    return {k: round(float(v), 2) for k, v in o.items()}


d = sys.argv[1]
INT = ("i01_living", "i02_kitchenette", "i03_hallway", "i04_threshold")


def sheet(name, tiles, n):
    tiles = [cv2.resize(t, (960, 540), interpolation=cv2.INTER_AREA) for t in tiles]
    cv2.imwrite(f"{d}/{name}.jpg", np.vstack([np.hstack(tiles[i:i + n]) for i in range(0, len(tiles), n)]), [cv2.IMWRITE_JPEG_QUALITY, 93])


rows = {}
for tag, golds, files, frames, n in (("contact_sheet", sorted(glob.glob(GOLD + "/0*.png")), [f"f{f:04d}_dev" for f in SHOTS], SHOTS, 3),
                                     ("interior_contact_sheet", sorted(glob.glob(os.path.dirname(GOLD) + "/hk_interior_v1/0*.png")), INT, [None] * 4, 2)):
    ims = []
    for f, nm, gp in zip(frames, files, golds):
        ims.append(load(f"{d}/{nm}.jpg"))
        rows[nm] = dict(gold=stats(load(gp), f), opus=stats(ims[-1], f))
        print(nm, "\n   gold", rows[nm]["gold"], "\n   opus", rows[nm]["opus"])
    sheet(tag, ims, n)
from checks.crops import TARGET, ratios, sheet as crop_sheet
F, C = ratios(d)
crop_sheet(d, C)
rows["micro_texture"] = dict(target=TARGET, frames=F, surfaces=C, below_target=sorted(k for k, v in {**F, **C}.items() if v < TARGET))
print("[micro] frames  ", F, "\n[micro] surfaces", C, "\n[micro] below", TARGET, rows["micro_texture"]["below_target"])
json.dump(rows, open(f"{d}/photometrics.json", "w"), indent=1)
