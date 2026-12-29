"""Temporal proof on graded frames.

  python3 checks/motion.py OUT.json CLIPDIR=a-b [CLIPDIR=a-b ...] [BURSTDIR=burst:f1,f2,...]

flicker  exposure pumping lifts the whole picture for one frame. The four
         neighbours are first turned into the frame's own view with the known head
         rotation (core/gait.py), so panning across bright and dark cannot pose as
         a pump; then the MEDIAN over 192x108 of the fourth difference, in per cent
         of local luma, is the blip. A door or taxi crossing cannot shift a median.
         Each clip is re-tested with 3 % one-frame blinks injected along its length
         and the detector must catch every one, dark frames and fast turns included.
shimmer  on short bursts at the exterior beats, where the walker stands still:
         mean second difference of luma at half resolution. Rain and steam move;
         anything that buzzes (noise, unstable denoising) shows up here.
Object popping is proved on the scene itself in checks/audit.py.
"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import gait, manifest, paths, world as W

LIMIT, SHIMMER = 1.8, 9.0                                    # per cent, luma levels
K = np.array([1, -4, 6, -4, 1]) / 6
GW, GH = 192, 108


def luma(d, fs, size):
    out = []
    for f in fs:
        im = cv2.imread(f"{d}/f{f:04d}_dev.jpg")
        if im is None:
            raise SystemExit(f"missing frame {f} in {d}")
        out.append(cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), size, interpolation=cv2.INTER_AREA))
    return np.stack(out)


BL = gait.blink_curve() > 0
VIEW = np.array([W.basis(*c[3:6]) for c in gait.get()["cam"]])                # right, up, forward per frame
_fx = W.FPX * GW
_x, _y = np.meshgrid(np.arange(GW) + .5 - GW / 2, GH / 2 - np.arange(GH) - .5)
RAYS = np.stack([_x / _fx, _y / _fx, np.ones_like(_x)], -1).reshape(-1, 3)
VOID = -1e6


def turned(im, g, f):
    """Frame g's picture as the head pose of frame f would have seen it."""
    d = RAYS @ VIEW[f - 1] @ VIEW[g - 1].T
    z = np.maximum(d[:, 2], 1e-3)
    u, v = d[:, 0] / z * _fx + GW / 2 - .5, GH / 2 - .5 - d[:, 1] / z * _fx
    return cv2.remap(im, u.astype(np.float32).reshape(GH, GW), v.astype(np.float32).reshape(GH, GW), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=VOID)      # cubic avoids bilinear highlight bleed into dark medians on the -4/6 neighbours


def blip(S, i, first):
    """Global one-frame brightness blip (%) at S[i]; S[0] is film frame `first`."""
    f = first + i
    r = sum(k * (S[i] if j == 0 else turned(S[i + j], f + j, f)) for j, k in zip(range(-2, 3), K))
    r = (r / np.maximum(S[i], 3))[np.abs(r) < 1e4]
    return 100 * abs(float(np.median(r)))


def awake(f):
    """No deliberate eye blink anywhere in the five-frame window."""
    return not BL[f - 3:f + 2].any()


def flicker(S, first):
    return np.array([blip(S, i, first) if awake(first + i) else 0.0 for i in range(2, len(S) - 2)])


res, ok = {}, True
for a in sys.argv[2:]:
    d, spec = a.split("=")
    nm = d.rstrip("/").split("/")[-1]
    if spec.startswith("burst:"):
        for c in map(int, spec[6:].split(",")):
            S = luma(d, range(c - 4, c + 5), (427, 240))
            v = float(np.abs(S[1:-1] - (S[:-2] + S[2:]) / 2).mean())
            g = float(flicker(luma(d, range(c - 4, c + 5), (GW, GH)), c - 4).max())
            res[f"beat_{c}"] = dict(shimmer=round(v, 2), shimmer_limit=SHIMMER, max_global_flicker_pct=round(g, 3), ok=v < SHIMMER and g < LIMIT)
            ok &= res[f"beat_{c}"]["ok"]
        continue
    p, q = map(int, spec.split("-"))
    S = luma(d, range(p, q + 1), (GW, GH))
    fl = flicker(S, p)
    pos, hits = [k for k in range(5, len(S) - 5, 5) if awake(p + k)], 0
    for k in pos:
        keep = S[k].copy()
        S[k] = keep * 1.03
        hits += blip(S, k, p) > LIMIT
        S[k] = keep
    r = dict(frames=len(S), first=p, last=q, max_global_flicker_pct=round(float(fl.max()), 3), flicker_frame=p + 2 + int(fl.argmax()), limit_pct=LIMIT, injected_3pct_blinks_caught=f"{hits}/{len(pos)}",
             luma_min=round(float(S.mean((1, 2)).min()), 2), luma_max=round(float(S.mean((1, 2)).max()), 2))
    r["eye_blinks"] = int((np.diff(BL[p - 1:q].astype(int)) == 1).sum())
    r["ok"] = bool(fl.max() < LIMIT and hits == len(pos))
    res[nm] = r
    ok &= r["ok"]
res["pass"] = bool(ok)
res["scene"] = manifest.scene()      # which film this proves
json.dump(res, open(sys.argv[1], "w"), indent=1)
print("MOTION", json.dumps(res))
sys.exit(0 if ok else 1)
