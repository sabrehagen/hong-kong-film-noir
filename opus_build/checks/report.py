"""Photometrics (Gold vs render), EXR validation and contact sheet.

  python3 checks/report.py STILLS_DIR EXR_DIR      (host python: cv2 + numpy)
"""
import glob, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest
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
# Hard gates. A road that stops mirroring the street, a door pane gone milky, a sign gone orange or a lifted black can never pass again.
ROAD_BAND = (.80, 1.25)                                       # share of road pixels >= 128, over Gold's
ROAD_ONLY = (.45, 1.60)
GLITTER = 22
ROAD_SHOTS = (540, 744, 1060, 1150, 1260)
PANE = ((800, 294, 944, 474), (754, 250, 870, 422))           # glass of the green door in i02: render, Gold (x0, y0, x1, y1 on their own pixels)
PANE_I03 = ((815, 130, 1095, 360), (735, 125, 940, 330))        # the same pane from the hall, i03
SIGN = (1040, 800, 1560, 910)                                 # red strokes of the hero sign at f906
CLOTH = (((700, 860, 830, 1040), (620, 830, 740, 930)), ((1020, 830, 1140, 1040), (940, 800, 1090, 920)))      # trouser cloth and nothing else at f744, clear of pockets, boots and paving: left leg, right leg (render, Gold, on their own pixels)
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
        m = f"{d}/{nm}.road.npy"                               # written by checks/road.py from the depth pass: only real carriageway, whatever stands in front of it
        if os.path.exists(m):
            g = cv2.cvtColor(cv2.imread(f"{d}/{nm}.jpg"), cv2.COLOR_BGR2GRAY)[np.load(m)]
            rows[nm]["opus"].update(road_only_px=int(g.size), road_only_med=float(np.median(g)), road_only_pct128=round(float((g >= 128).mean() * 100), 2))
        print(nm, "\n   gold", rows[nm]["gold"], "\n   opus", rows[nm]["opus"])
    sheet(tag, ims, n)
if os.path.exists(f"{d}/.ab_sheet.png"):                      # checks/optics_ab.py: six columns of 566, four rows of 321 under a bar of 34
    ab = cv2.imread(f"{d}/.ab_sheet.png")
    dist = json.load(open(f"{d}/ab_optics.json"))["distance_to_gold"]
    for i, t in enumerate(("GOLD", *(f"{k}  |  {v:.3f}" for k, v in dist.items()))):
        cv2.putText(ab, t, (i * 566 + 8, 23), cv2.FONT_HERSHEY_SIMPLEX, .6, (235, 235, 235), 1, cv2.LINE_AA)
    for i, t in enumerate(("Shot 01", "Shot 03", "Shot 05", "i03")):
        for c, w in ((0, 4), (255, 1)):
            cv2.putText(ab, t, (8, 34 + i * 321 + 305), cv2.FONT_HERSHEY_SIMPLEX, .6, (c, c, c), w, cv2.LINE_AA)
    cv2.imwrite(f"{d}/ab_optics_glare_grain.jpg", ab, [cv2.IMWRITE_JPEG_QUALITY, 94])
from checks.crops import TARGET, below, micro, ratios, sheet as crop_sheet
F, C = ratios(d)
crop_sheet(d, C)
rows["micro_texture"] = dict(target=TARGET, frames=F, surfaces=C, below_target=below(F, C))
print("[micro] frames  ", F, "\n[micro] surfaces", C, "\n[micro] below", TARGET, rows["micro_texture"]["below_target"])
pre = manifest.load(f"{d}/presharp_micro.json")               # checks/crops.py --presharp: the same measure before post/grade.py adds its acutance. Told, not gated
if pre and pre.get("grade") != manifest.code(manifest.GRADE_CODE):
    raise RuntimeError("presharp_micro.json was measured on another grade: run render/final.sh presharp again")
rows["micro_texture_presharp"] = dict({k: pre[k] for k in ("target", "frames", "surfaces", "below_target")},
                                      drawn_by_grade={k: round(v / max(pre[t][k], 1e-3) - 1, 3) for t, q in (("frames", F), ("surfaces", C)) for k, v in q.items()}) if pre else None      # drawn_by_grade: how much of the finished texture is sharpening
if pre:
    print("[micro, not sharpened] frames  ", pre["frames"], "\n[micro, not sharpened] surfaces", pre["surfaces"], "\n[micro, not sharpened] below", TARGET, pre["below_target"])
G = {}
for f in ROAD_SHOTS:
    o, g = (rows[f"f{f:04d}_dev"][k]["road_pct128"] for k in ("opus", "gold"))
    G[f"road {f}"] = (o, round(g * ROAD_BAND[0], 2), round(g * ROAD_BAND[1], 2))
    if "road_only_pct128" in rows[f"f{f:04d}_dev"]["opus"]:   # and the carriageway alone, without the cars and people the window also holds
        G[f"road only {f}"] = (rows[f"f{f:04d}_dev"]["opus"]["road_only_pct128"], round(g * ROAD_ONLY[0], 2), round(g * ROAD_ONLY[1], 2))
G["gutter glitter 744"] = (rows["f0744_dev"]["opus"]["road_adjP90"], GLITTER, 40)      # step from pixel to pixel on the wet gravel at his feet: Gold has 28, a dead black sheet has 14


def ribbons(im):
    """The gutter under him at f744: do its reflections hang together? Of all bright pixels (luma 128 up) in the strip of water, the share that belongs to patches of more than 50 pixels touching
    by side or corner; and how much of the strip the emerald sign fills. A mirror that trembles gives ribbons (Gold 47 % and 2.6 %), a rough one a shower of sparks (R14: 13 % and .1 %)."""
    q = im[0:150, 614:1920]
    l = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY)
    a = cv2.connectedComponentsWithStats((l >= 128).astype(np.uint8), connectivity=8)[2][1:, 4]
    b, g, r = (q[..., i].astype(int) for i in range(3))
    return dict(connected=round(float(a[a > 50].sum() / max(a.sum(), 1) * 100), 1), green=round(float(((g >= 90) & (g > 1.25 * r) & (g > 1.05 * b)).mean() * 100), 2))


q = ribbons(cv2.imread(f"{d}/f0744_dev.jpg"))
rows["f0744_gutter"] = dict(opus=q, gold=ribbons(cv2.resize(cv2.imread(sorted(glob.glob(GOLD + "/0*.png"))[1]), (1920, 1080), interpolation=cv2.INTER_CUBIC)))
G["gutter reflections connected 744"], G["gutter emerald 744"] = (q["connected"], 28, 75), (q["green"], .7, 4)


# --- diagnostics: written down for whoever tunes the picture, no gate reads them
def hot(im):
    """What the bright share of the road window at f1150 is made of: one mirror image that carries the whole gate, or light all over the street? The share of all pixels
    of luma 128 and up that hangs together in the largest patch, and in how many of the 24 cells (6 rows by 4) at least 2 % of the pixels are that bright."""
    x0, y0, x1, y1 = ROAD[1150]
    m = (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] >= 128).astype(np.uint8)
    a = cv2.connectedComponentsWithStats(m, connectivity=8)[2][1:, 4]
    h, w = m.shape
    return dict(largest_patch_pct=round(float(a.max() / a.sum() * 100), 1) if len(a) else 0.0, hot_cells_of_24=sum(bool(m[i * h // 6:(i + 1) * h // 6, j * w // 4:(j + 1) * w // 4].mean() >= .02) for i in range(6) for j in range(4)))


rows["f1150_hot"] = dict(opus=hot(load(f"{d}/f1150_dev.jpg")), gold=hot(load(sorted(glob.glob(GOLD + "/0*.png"))[4])))
q, g = cv2.imread(f"{d}/f0744_dev.jpg"), cv2.imread(sorted(glob.glob(GOLD + "/0*.png"))[1])
cloth = [(micro(q[a[1]:a[3], a[0]:a[2]])[0], micro(g[b[1]:b[3], b[0]:b[2]])[0]) for a, b in CLOTH]
rows["f0744_trouser_micro"] = {k: dict(opus=round(o, 2), gold=round(v, 2), ratio=round(o / max(v, 1e-3), 3)) for k, (o, v) in zip(("left", "right"), cloth)}
print("[diag] f1150 hot", rows["f1150_hot"], "\n[diag] f0744 trouser cloth", rows["f0744_trouser_micro"])


def pane(im, box):
    x0, y0, x1, y1 = box
    g = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(float)
    p = np.percentile(g, (5, 50, 95, 98))
    return dict(spread=p[2] - p[0], median=p[1], soft_std=float(cv2.GaussianBlur(g, (0, 0), 3).std()), glint=p[3] - p[1])


q = pane(cv2.imread(f"{d}/i02_kitchenette.jpg"), PANE[0])
rows["i02_door_glass"] = dict(opus={k: round(v, 2) for k, v in q.items()}, gold={k: round(v, 2) for k, v in pane(cv2.imread(sorted(glob.glob(os.path.dirname(GOLD) + "/hk_interior_v1/0*.png"))[1]), PANE[1]).items()})
G["door glass spread"], G["door glass median"], G["door glass soft std"], G["door glass glint"] = (round(q["spread"], 1), 80, 135), (round(q["median"], 1), 50, 85), (round(q["soft_std"], 2), 19, 99), (round(q["glint"], 1), 65, 255)
def grain(im, box):
    """How a pane breaks up what is behind it: overall range, middle grey, and what is finer than two pixels: rolled glass glitters softly, foil does not."""
    x0, y0, x1, y1 = box
    g = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(float)
    p = np.percentile(g, (5, 50, 95))
    return dict(spread=round(float(p[2] - p[0]), 1), median=float(p[1]), fine=round(float((g - cv2.GaussianBlur(g, (0, 0), 2)).std()), 2))


q = grain(cv2.imread(f"{d}/i03_hallway.jpg"), PANE_I03[0])
rows["i03_door_glass"] = dict(opus=q, gold=grain(cv2.imread(sorted(glob.glob(os.path.dirname(GOLD) + "/hk_interior_v1/0*.png"))[2]), PANE_I03[1]))
G["hall glass spread"], G["hall glass median"], G["hall glass fine"] = (q["spread"], 55, 130), (q["median"], 40, 80), (q["fine"], 8, 22)
G["road median 1060"] = (rows["f1060_dev"]["opus"]["road_med"], 42, 80)
b_, g_, r_ = cv2.split(cv2.imread(f"{d}/f0906_dev.jpg")[SIGN[1]:SIGN[3], SIGN[0]:SIGN[2]].astype(float))
G["hero sign crimson g/r"] = (round(float(g_.sum() / r_.sum()), 4), .27, .36)
G["hero sign red pixels"] = (int(((r_ >= 180) & (r_ > 1.25 * b_)).sum()), 25000, 10 ** 6)
G["exterior p10 (median of six)"] = (float(np.median([rows[f"f{f:04d}_dev"]["opus"]["p10"] for f in SHOTS])), 18, 21)
rows["gates"] = {k: dict(value=v, low=a, high=b, passed=bool(a <= v <= b)) for k, (v, a, b) in G.items()}
rows["photometric_pass"] = all(v["passed"] for v in rows["gates"].values())
for k, v in rows["gates"].items():
    print("[gate]", "ok  " if v["passed"] else "MISS", k, v["value"], f"[{v['low']} .. {v['high']}]")
json.dump(rows, open(f"{d}/photometrics.json", "w"), indent=1)
