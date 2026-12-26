"""Develop one or more scene-linear EXRs with post/eye.py to PNG/JPG for inspection or QA."""
import os, sys, re, json
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import exrio, eye, adapt


def load_cam_state(frame):
    try:
        return adapt.state(frame)
    except Exception:
        return dict(frame=frame, hfov=78.0, ev=0.0, blink=0.0, over=0.0)


def develop_file(path, out_path=None, ev_override=None):
    m = re.search(r"f(\d{4})", os.path.basename(path))
    f = int(m.group(1)) if m else 1
    st = load_cam_state(f)
    if ev_override is not None:
        st["ev"] = ev_override
    rgb, _ = exrio.read(path)
    y = eye.finish(rgb, st)
    out = out_path or os.path.splitext(path)[0] + "_dev.jpg"
    Image.fromarray(np.clip(np.rint(y * 255.0), 0, 255).astype(np.uint8)).save(out, quality=94)
    print(f"DEV {out} (f={f}, ev={st['ev']:+.2f}, blink={st['blink']:.2f})", flush=True)
    return out


if __name__ == "__main__":
    ev = None
    paths = []
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--ev":
            ev = float(sys.argv[i + 1]); i += 2
        else:
            paths.append(sys.argv[i]); i += 1
    for p in paths:
        develop_file(p, ev_override=ev)
