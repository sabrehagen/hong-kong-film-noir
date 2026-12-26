"""Stage 3 (Blender): render frames of publish/master.blend to EXR.

  blender -b --factory-startup -P render/shoot.py -- OUT FRAMES [--spp N] [--pct N] [--force]

FRAMES is "385,650" or a range "280-460[:step]". Each frame takes an fcntl lock, renders to a private .tmp file, is decoded and
validated, then moved into place, so parallel workers and restarts are safe and
a half-written EXR can never be seen. A sidecar stamp records the master hash,
render code hash, samples and size; a frame is reused only if all of them match.
"""
import argparse, fcntl, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import manifest, world as W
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


def shoot(s, frame, out, size, key, force=False):
    final = f"{out}/f{frame:04d}.exr"
    with open(f"{out}/.f{frame:04d}.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        if not force and manifest.reusable(final, key) and valid(final, size):
            print(f"[skip] f{frame:04d} matches master, build, code, settings and pixel hash", flush=True)
            return
        tmp = f"{out}/.f{frame:04d}.{os.getpid()}.tmp.exr"
        t = time.time()
        s.frame_set(frame)
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        if not valid(tmp, size):
            raise RuntimeError(f"f{frame:04d}: rendered EXR failed validation")
        if os.path.exists(final + ".json"):                   # never leave an old stamp beside a new image
            os.remove(final + ".json")
        os.replace(tmp, final)
        manifest.stamp_frame(final, key)
        print(f"[shot] f{frame:04d} {time.time() - t:.1f}s", flush=True)


def claim(out, run, frame):
    """Shared queue: the first worker of this run to create the ticket owns the frame."""
    try:
        os.close(os.open(f"{out}/.claim.{run}.{frame:04d}", os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


def frames(spec):
    """"385,650" or "280-460" or "280-460:2" -> list of frame numbers."""
    out = []
    for p in spec.split(","):
        if "-" in p:
            r, _, st = p.partition(":")
            a, b = map(int, r.split("-"))
            out += range(a, b + 1, int(st or 1))
        else:
            out.append(int(p))
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out"); a.add_argument("frames"); a.add_argument("--spp", type=int, default=RENDER["samples"])
    a.add_argument("--pct", type=int, default=RENDER["percentage"]); a.add_argument("--res", help="WxH, overrides --pct"); a.add_argument("--force", action="store_true"); a.add_argument("--run", help="queue ticket shared by the workers of one run")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    s, dt = open_master()
    print(f"[master] opened in {dt:.2f}s", flush=True)
    res = tuple(map(int, a.res.split("x"))) if a.res else None
    settings(s, a.spp, a.pct, res)
    device()
    os.makedirs(a.out, exist_ok=True)
    size = res[::-1] if res else (W.RES[1] * a.pct // 100, W.RES[0] * a.pct // 100)
    key = manifest.frame_key(spp=a.spp, size=list(size))
    for f in frames(a.frames):
        if a.run and not claim(a.out, a.run, f):
            continue
        shoot(s, f, a.out, size, key, a.force)
