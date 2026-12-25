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
ROAD = {385: (.17, .66, .42, .86), 650: (.32, .0, 1, .27), 1060: (.0, .84, 1, 1), 1150: (.36, .56, .50, 1), 1260: (.0, .62, .07, .80)}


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
gold = sorted(glob.glob(GOLD + "/0*.png"))
rows, tiles = {}, []
for f, gp in zip(SHOTS, gold):
    im = load(f"{d}/f{f:04d}_dev.jpg")
    rows[f"f{f:04d}"] = dict(gold=stats(load(gp), f), opus=stats(im, f))
    tiles.append(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA))
    print(f"f{f:04d}", "\n   gold", rows[f"f{f:04d}"]["gold"], "\n   opus", rows[f"f{f:04d}"]["opus"])
cv2.imwrite(f"{d}/contact_sheet.jpg", np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]), [cv2.IMWRITE_JPEG_QUALITY, 93])
json.dump(rows, open(f"{d}/photometrics.json", "w"), indent=1)
