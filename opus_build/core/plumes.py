"""Hawker-scale versions of the ASWF OpenVDB smoke simulations.

The originals are 20 cm voxel studio grids; a wok's steam is a metre high, so they are box-averaged to
about 200 voxels tall, levelled to a 0..1-ish density and trimmed of their invisible haze. That
keeps every curl the camera can resolve and makes Cycles' per-frame volume set-up ten times cheaper.
"""
import hashlib, os
import numpy as np
from . import paths
from .vendor import local

OUT = paths.ROOT + "/assets/vdb_steam/baked"
STEP = {"smoke": 2, "smoke2": 3}


def bake(name):
    """Returns (path, height in file units, (x, z) of the source at the foot of the plume)."""
    import openvdb as vdb
    src = local(f"{paths.VDB}/openvdb_aswf/{name}.vdb")
    key = hashlib.sha256(open(src, "rb").read() + open(os.path.abspath(__file__), "rb").read()).hexdigest()[:12]
    dst, meta = f"{OUT}/{name}_{key}.vdb", f"{OUT}/{name}_{key}.npy"
    if not os.path.exists(dst) or not os.path.exists(meta):
        os.makedirs(OUT, exist_ok=True)
        g = vdb.read(src, "density")
        lo, hi = g.evalActiveVoxelBoundingBox()
        a = np.zeros([hi[i] - lo[i] + 1 for i in range(3)], np.float32)
        g.copyToArray(a, ijk=lo)
        k = STEP[name]
        a = a[tuple(slice(0, n // k * k) for n in a.shape)]
        a = a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, a.shape[2] // k, k).mean((1, 3, 5))
        a = np.clip(a / np.percentile(a[a > a.max() * .004], 90), 0, 2.2) ** .8
        a[a < .035] = 0
        foot = a[:, :max(4, a.shape[1] // 14)].sum(1)
        i, j = np.meshgrid(np.arange(a.shape[0]), np.arange(a.shape[2]), indexing="ij")
        w = foot.sum() or 1
        out = vdb.FloatGrid(0.0)
        out.copyFromArray(a, tolerance=1e-4)
        out.name, out.gridClass, out.transform = "density", vdb.GridClass.FOG_VOLUME, vdb.createLinearTransform(voxelSize=1.0)
        tmp = f"{dst}.{os.getpid()}.tmp.vdb"
        vdb.write(tmp, grids=[out])
        np.save(meta + ".tmp.npy", np.array((a.shape[1], (foot * i).sum() / w, (foot * j).sum() / w)))
        os.replace(meta + ".tmp.npy", meta); os.replace(tmp, dst)
        for f in os.listdir(OUT):                             # superseded bakes
            if f.startswith(name + "_") and key not in f:
                os.remove(f"{OUT}/{f}")
    h, x, z = np.load(meta)
    return dst, float(h), (float(x), float(z))
