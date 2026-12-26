"""Which pixels of a still are carriageway: read from the depth pass and the camera, not from a rectangle on the picture.

  $BPY checks/road.py STILLS_DIR EXR_DIR      (Blender's python: it has OpenImageIO)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from core import gait, world as W
from post.grade import read


def mask(exr, frame):
    _, z = read(exr)
    h, w = z.shape[:2]
    x, y, ez, hd, pt, ro = gait.get()["cam"][frame - 1]
    r, u, f = (np.array(v) for v in W.basis(hd, pt, ro))
    a, b = np.meshgrid((np.arange(w) + .5 - w / 2) / (W.FPX * w), (h / 2 - np.arange(h) - .5) / (W.FPX * w))
    p = np.array((x, y, ez)) + (f + a[..., None] * r + b[..., None] * u) * z.reshape(h, w)[..., None]      # Cycles depth runs along the view axis
    return (np.abs(p[..., 2] - W.road_z(p[..., 0], p[..., 1])) < .03) & (p[..., 1] > W.KERB_N + .02) & (p[..., 1] < W.KERB_F - .02) & (p[..., 0] > W.X0) & (p[..., 0] < 45)


if __name__ == "__main__":
    d, x = sys.argv[1:3]
    for f in (540, 744, 1060, 1150, 1260):
        m = mask(f"{x}/f{f:04d}.exr", f)
        tmp = f"{d}/.f{f:04d}.{os.getpid()}.npy"
        np.save(tmp, m)
        os.replace(tmp, f"{d}/f{f:04d}_dev.road.npy")
        print(f"[road] f{f:04d} carriageway {m.mean() * 100:.1f} % of the frame", flush=True)
