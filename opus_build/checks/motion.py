"""Temporal proof on graded frames.

  python3 checks/motion.py OUT.json CLIPDIR=a-b [CLIPDIR=a-b ...] [BURSTDIR=burst:f1,f2,...]

flicker  exposure pumping moves the whole picture, so it is the MEDIAN signed
         residual of a 32x18 grid against the mean of the two neighbours. A door
         or taxi crossing the frame cannot shift the median; a blink always does.
         Each clip is re-tested with 3 % one-frame blinks injected along its
         length and the detector must catch every one.
shimmer  on short bursts at the exterior beats, where the walker stands still:
         mean second difference of luma at half resolution. Rain and steam move;
         anything that buzzes (noise, unstable denoising) shows up here.
Object popping is proved on the scene itself in checks/audit.py.
"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.gait import blink_curve

LIMIT, SHIMMER = .60, 9.0


def luma(d, fs, size):
    out = []
    for f in fs:
        im = cv2.imread(f"{d}/f{f:04d}_dev.jpg")
        if im is None:
            raise SystemExit(f"missing frame {f} in {d}")
        out.append(cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), size, interpolation=cv2.INTER_AREA).astype(np.float32))
    return np.stack(out)


BL = blink_curve() > 0


def flicker(S, first=None):
    """Median residual per inner frame; triples touching a deliberate eye blink are skipped."""
    v = np.abs(np.median((S[1:-1] - (S[:-2] + S[2:]) / 2).reshape(len(S) - 2, -1), 1))
    if first is not None:
        b = BL[first - 1:first - 1 + len(S)]
        v = np.where(b[:-2] | b[1:-1] | b[2:], 0, v)
    return v


res, ok = {}, True
for a in sys.argv[2:]:
    d, spec = a.split("=")
    nm = d.rstrip("/").split("/")[-1]
    if spec.startswith("burst:"):
        for c in map(int, spec[6:].split(",")):
            S = luma(d, range(c - 4, c + 5), (427, 240))
            v = float(np.abs(S[1:-1] - (S[:-2] + S[2:]) / 2).mean())
            g = float(flicker(S).max())
            res[f"beat_{c}"] = dict(shimmer=round(v, 2), shimmer_limit=SHIMMER, max_global_flicker=round(g, 3), ok=v < SHIMMER and g < LIMIT)
            ok &= res[f"beat_{c}"]["ok"]
        continue
    p, q = map(int, spec.split("-"))
    S = luma(d, range(p, q + 1), (32, 18))
    fl = flicker(S, p)
    pos = [k for k in range(5, len(S) - 5, 5) if not BL[p - 1 + k - 1:p - 1 + k + 2].any()]
    hits = 0
    for k in pos:
        P = S.copy(); P[k] *= 1.03
        hits += flicker(P)[k - 1] > LIMIT
    r = dict(frames=len(S), first=p, last=q, max_global_flicker=round(float(fl.max()), 3), flicker_frame=p + 1 + int(fl.argmax()), limit=LIMIT, injected_3pct_blinks_caught=f"{hits}/{len(pos)}",
             luma_min=round(float(S.mean((1, 2)).min()), 2), luma_max=round(float(S.mean((1, 2)).max()), 2))
    r["eye_blinks"] = int((np.diff(BL[p - 1:q].astype(int)) == 1).sum())
    r["ok"] = bool(fl.max() < LIMIT and hits == len(pos))
    res[nm] = r
    ok &= r["ok"]
res["pass"] = bool(ok)
json.dump(res, open(sys.argv[1], "w"), indent=1)
print("MOTION", json.dumps(res))
sys.exit(0 if ok else 1)
