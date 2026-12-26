"""Real walking camera motion, optically tracked: "Walk To The Store" from Ian Hubert / Nathan Vegdahl's Camera Shakify (data CC0).

Only the numbers are used. `vendor()` parses them out of the read-only original (the file is never executed) into a small JSON inside
this tree; `micro()` turns them into what is left of a hand-carried walk once a human head has steadied it: no drift, no big bounce,
just the irregularity a synthetic gait cannot have.

  python -m core.shake        refresh assets/shake/walk.json
"""
import ast, json, os
import numpy as np
from . import paths, world as W

SRC = os.path.join(os.path.dirname(paths.PH.split("/assets/")[0] + "/assets/x"), "blender_extensions/camera_shakify/shake_data.py")
LOCAL = paths.ROOT + "/assets/shake/walk.json"
GAIN, TURN = .19, .45                                         # share of the hand-held original the eye still sees; the inner ear cancels more of the turning than of the shift
AXES = ("location", "rotation_euler")


def vendor():
    with open(SRC) as f:
        t = ast.parse(f.read())
    d = next(ast.literal_eval(n.value) for n in t.body if isinstance(n, ast.Assign) and n.targets[0].id == "SHAKE_LIST")
    name, fps, ch = d["WALK_TO_THE_STORE"]
    out = dict(source="github.com/EatTheFuture/camera_shakify shake_data.py WALK_TO_THE_STORE", licence="CC0-1.0", fps=fps,
               channels={f"{a}_{i}": [round(v, 6) for _, v in ch[a, i]] for a in AXES for i in range(3) if (a, i) in ch})
    os.makedirs(os.path.dirname(LOCAL), exist_ok=True)
    tmp = f"{LOCAL}.{os.getpid()}.tmp"
    json.dump(out, open(tmp, "w"))
    os.replace(tmp, LOCAL)
    return out


def _low(v, s):
    r = int(3 * s)
    g = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.convolve(np.pad(v, r, "reflect"), g / g.sum(), "valid")


def micro(n):
    """(n, 6): right, up, back in metres, pitch, yaw, roll in degrees, one row a film frame, zero mean and already scaled."""
    d = json.load(open(LOCAL))
    out = np.zeros((n, 6))
    for k, (a, i) in enumerate((a, i) for a in AXES for i in range(3)):
        v = np.array(d["channels"].get(f"{a}_{i}", [0.0, 0.0]), float)
        m = int(len(v) / d["fps"] * W.FPS)
        v = np.interp(np.arange(m) / W.FPS * d["fps"], np.arange(len(v)), v)      # 24 to 30 frames a second
        v = _low(v - _low(v, .55 * W.FPS), .9)                # drift and slow wander out, sensor jitter out
        x = 20                                                # loop with a two-thirds of a second cross-fade
        w = np.linspace(0, 1, x)
        v = np.r_[v[-x:] * (1 - w) + v[:x] * w, v[x:-x]]
        out[:, k] = np.tile(v, n // len(v) + 1)[:n] * GAIN * (1 if k < 3 else TURN * np.degrees(1))
    return out


if __name__ == "__main__":
    vendor()
    m = micro(W.FRAMES)
    print("rms mm", (m[:, :3].std(0) * 1000).round(2), "peak mm", (np.abs(m[:, :3]).max(0) * 1000).round(1), "rms deg", m[:, 3:].std(0).round(3), "peak deg", np.abs(m[:, 3:]).max(0).round(3))
