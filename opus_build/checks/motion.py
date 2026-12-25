"""Exposure-flicker check of the graded doorway clip.

  python3 checks/motion.py FRAMES_DIR OUT.json      (host python: cv2 + numpy)

Exposure pumping moves the whole picture, so flicker is the MEDIAN signed residual
of a 32x18 grid against the mean of the two neighbouring frames. A door leaf or
taxi crossing part of the frame cannot shift the median; a global blink always
does. The detector is first run on this clip with a 3 % one-frame exposure blink
injected and must catch it.

Object popping is not judged from pixels: a glazing bar sweeping past the lens is
indistinguishable from a pop on a grid. checks/audit.py proves it on the scene
instead (no visibility keys, no teleports, no rotation snaps, all 1,800 frames).
"""
import glob, json, sys
import cv2
import numpy as np

LIMIT = .60


def flicker(S):
    return np.abs(np.median((S[1:-1] - (S[:-2] + S[2:]) / 2).reshape(len(S) - 2, -1), 1))


fs = sorted(glob.glob(sys.argv[1] + "/f*_dev.jpg"))
n = [int(p[-12:-8]) for p in fs]
S = np.stack([cv2.resize(cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2GRAY), (32, 18), interpolation=cv2.INTER_AREA).astype(float) for p in fs])
fl = flicker(S)
hits = 0
for k in range(5, len(S) - 5, 5):                            # sensitivity along the whole clip
    P = S.copy()
    P[k] *= 1.03
    hits += flicker(P)[k - 1] > LIMIT
tests = len(range(5, len(S) - 5, 5))
m, local = S.mean((1, 2)), np.abs(S[1:-1] - (S[:-2] + S[2:]) / 2).mean((1, 2))
out = dict(frames=len(fs), first=n[0], last=n[-1], gaps=int(sum(b - a != 1 for a, b in zip(n, n[1:]))), luma_min=round(float(m.min()), 2), luma_max=round(float(m.max()), 2),
           max_global_flicker=round(float(fl.max()), 3), flicker_frame=n[1 + int(fl.argmax())], limit=LIMIT, injected_3pct_blinks_caught=f"{hits}/{tests}",
           largest_local_change=round(float(local.max()), 2), largest_local_change_frame=n[1 + int(local.argmax())])
out["pass"] = bool(out["gaps"] == 0 and hits == tests and fl.max() < LIMIT)
json.dump(out, open(sys.argv[2], "w"), indent=1)
print("MOTION", json.dumps(out))
sys.exit(0 if out["pass"] else 1)
