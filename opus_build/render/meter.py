"""Pre-meter the film: tiny renders of master.blend every STEP frames, log-mean
luminance smoothed over time, written to post/exposure.json. Grading reads this
curve, so exposure can never pump or flicker between neighbouring frames.

  blender -b --factory-startup -P render/meter.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from core import manifest, paths, world as W
from post.grade import EXPOSURE, log_mean, read
from render.assemble import MASTER, open_master, settings
from render.shoot import device

STEP, SIGMA = 12, 5.0
CONSTRICT, DILATE = .32, 1.05                                # iris time constants, seconds

if __name__ == "__main__":
    s, _ = open_master()
    settings(s, 12, 12)
    s.render.use_motion_blur = False
    device()
    fr = sorted({*range(1, W.FRAMES + 1, STEP), W.FRAMES, *W.SHOTS})
    m, tmp = [], f"{paths.PUBLISH}/.meter.{os.getpid()}.tmp.exr"
    for f in fr:
        s.frame_set(f)
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        m.append(log_mean(read(tmp)[0]))
    os.remove(tmp)
    every = np.arange(1, W.FRAMES + 1)
    c = np.interp(every, fr, np.log2(m))
    r = int(3 * SIGMA)
    g = np.exp(-.5 * (np.arange(-r, r + 1) / SIGMA) ** 2)
    c = np.convolve(np.pad(c, r, "edge"), g / g.sum(), "valid")
    e = c.copy()                                             # the pupil closes fast on bright neon and opens slowly in the dark
    for i in range(1, len(c)):
        tau = CONSTRICT if c[i] > e[i - 1] else DILATE
        e[i] = e[i - 1] + (c[i] - e[i - 1]) * (1 - np.exp(-1 / (W.FPS * tau)))
    c = e
    k = np.unique(np.r_[every[::3], W.FRAMES, W.SHOTS])
    out = dict(master=manifest.sha(MASTER), step=STEP, sigma=SIGMA, frames=k.tolist(), log_mean=np.round(2 ** c[k - 1], 6).tolist())
    t = f"{EXPOSURE}.{os.getpid()}.tmp"
    json.dump(out, open(t, "w"))
    os.replace(t, EXPOSURE)
    print(f"[meter] {len(fr)} samples, max step {np.abs(np.diff(c)).max():.4f} stops/frame")
