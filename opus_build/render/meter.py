"""Pre-meter the film: tiny renders of master.blend every STEP frames, log-mean
luminance smoothed over time, written to post/exposure.json. Grading reads this
curve, so exposure can never pump or flicker between neighbouring frames.

  blender -b --factory-startup -P render/meter.py [-- part I N | merge N]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from core import manifest, paths, texcache, world as W
from post.grade import EXPOSURE, log_mean, read
from render.assemble import open_master, settings
from render.shoot import device

STEP, SIGMA = 12, 5.0
SPP, PCT = 12, 12                                             # samples, and percent of the full picture
CONSTRICT, DILATE = .32, 1.05                                # iris time constants, seconds

def measure(frames):
    s, _ = open_master()
    settings(s, SPP, PCT)
    s.render.use_motion_blur = False
    device()
    texcache.use(s)
    tmp, out = f"{paths.PUBLISH}/.meter.{os.getpid()}.tmp.exr", {}
    for f in frames:
        s.frame_set(f)
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        out[f] = log_mean(read(tmp)[0])
    os.remove(tmp)
    return out


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fr = sorted({*range(1, W.FRAMES + 1, STEP), W.FRAMES, *W.SHOTS, *W.INTERIOR})
    part = lambda i, n: f"{paths.PUBLISH}/.meter.part{i}of{n}.json"
    key = dict(scene=manifest.scene(), master=manifest.sha(f"{paths.PUBLISH}/master.blend"), blender=manifest.blender(), code=manifest.metering(), texcache=texcache.policy_digest(),
               grid=dict(step=STEP, metered=len(fr), first=fr[0], last=fr[-1], spp=SPP, size=[W.RES[1] * PCT // 100, W.RES[0] * PCT // 100], motion_blur=False),      # which frames were read, and how coarsely
               device="CPU" if os.environ.get("HK_DEVICE") == "CPU" else "GPU")      # the choice device() makes: shares off two kinds of device never mix, and the curve says which one read it. meter.sh takes a curve off either as up to date
    if a and a[0] == "part":                                  # part I N: one interleaved share of the samples
        i, n = map(int, a[1:])
        json.dump(dict(key, log_mean=measure(fr[i::n])), open(part(i, n), "w"))
        sys.exit(0)
    if a and a[0] == "merge":
        got = {}
        for i in range(int(a[1])):
            p = json.load(open(part(i, int(a[1]))))
            os.remove(part(i, int(a[1])))
            if any(p.get(k) != v for k, v in key.items()):    # a share left behind by an earlier scene, meter, texture cache or device
                raise RuntimeError(f"meter share {i} of {a[1]} was read from something else")
            got.update({int(k): v for k, v in p["log_mean"].items()})
    else:
        got = measure(fr)
    m = [got[f] for f in fr]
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
    k = np.unique(np.r_[every[::3], W.FRAMES, W.SHOTS, W.INTERIOR])
    out = dict(key, step=STEP, sigma=SIGMA, frames=k.tolist(), log_mean=np.round(2 ** c[k - 1], 6).tolist())
    t = f"{EXPOSURE}.{os.getpid()}.tmp"
    json.dump(out, open(t, "w"))
    os.replace(t, EXPOSURE)
    print(f"[meter] {len(fr)} samples, max step {np.abs(np.diff(c)).max():.4f} stops/frame")
