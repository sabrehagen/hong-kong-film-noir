"""Stage 3 (Blender): render frames of publish/master.blend to EXR.

  blender -b --factory-startup -P render/shoot.py -- OUT FRAMES [--spp N] [--pct N] [--force]

Each frame takes an fcntl lock, renders to a private .tmp file, is decoded and
validated, then moved into place, so parallel workers and restarts are safe and
a half-written EXR can never be seen. Valid existing frames are skipped.
"""
import argparse, fcntl, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import world as W
from post.grade import read
from render.assemble import RENDER, open_master, settings


def device():
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = RENDER["device"]
    p.refresh_devices()
    for d in p.devices:
        d.use = d.type == RENDER["device"]
    if not any(d.use for d in p.devices):
        raise RuntimeError("no OptiX device visible")
    bpy.context.scene.cycles.device = "GPU"


def valid(path, size):
    """True when the EXR decodes, is finite and has the requested (h, w)."""
    try:
        return read(path)[0].shape[:2] == size
    except Exception:
        return False


def shoot(s, frame, out, size, force=False):
    final = f"{out}/f{frame:04d}.exr"
    with open(f"{out}/.f{frame:04d}.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        if not force and os.path.exists(final) and valid(final, size):
            print(f"[skip] f{frame:04d} already valid", flush=True)
            return
        tmp = f"{out}/.f{frame:04d}.{os.getpid()}.tmp.exr"
        t = time.time()
        s.frame_set(frame)
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        if not valid(tmp, size):
            raise RuntimeError(f"f{frame:04d}: rendered EXR failed validation")
        os.replace(tmp, final)
        print(f"[shot] f{frame:04d} {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out"); a.add_argument("frames"); a.add_argument("--spp", type=int, default=RENDER["samples"])
    a.add_argument("--pct", type=int, default=RENDER["percentage"]); a.add_argument("--force", action="store_true")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    s, dt = open_master()
    print(f"[master] opened in {dt:.2f}s", flush=True)
    settings(s, a.spp, a.pct)
    device()
    os.makedirs(a.out, exist_ok=True)
    size = (W.RES[1] * a.pct // 100, W.RES[0] * a.pct // 100)
    for f in map(int, a.frames.split(",")):
        shoot(s, f, a.out, size, a.force)
