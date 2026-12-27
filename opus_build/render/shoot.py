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
from core import manifest, patches, paths, world as W
from post.grade import read
from render.assemble import RENDER, open_master, quality, settings


def device():
    if os.environ.get("HK_DEVICE") == "CPU":                  # the light meter may use the processors when the cards belong to somebody else; the stills never do (their stamp names the device)
        bpy.context.scene.cycles.device, bpy.context.scene.cycles.denoising_use_gpu = "CPU", False
        return
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = RENDER["device"]
    p.refresh_devices()
    for d in p.devices:
        d.use = d.type == RENDER["device"]
    if not any(d.use for d in p.devices):
        raise RuntimeError("no OptiX device visible")
    bpy.context.scene.cycles.device = "GPU"


def room(need=int(os.environ.get("NEED_MB", 14336)), wait=1800):
    """Wait, before every frame, until the card this worker owns has `need` MB to spare. Nobody else's work is ever touched to get them."""
    import subprocess
    if os.environ.get("HK_DEVICE") == "CPU":
        return
    g, t = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0], 0
    mine = 0
    while True:
        free = int(subprocess.run(["nvidia-smi", "-i", g, "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True).stdout.split()[0])
        apps = subprocess.run(["nvidia-smi", "-i", g, "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
        mine = sum(int(l.split(",")[1]) for l in apps.splitlines() if l.split(",")[0].strip() == str(os.getpid()))      # what this process already holds counts as its own
        if free + mine >= need:
            return
        if t >= wait:
            raise RuntimeError(f"GPU {g}: only {free} MB free after {wait} s")
        time.sleep(15); t += 15


def valid(path, size):
    """True when the EXR decodes, is finite and has the requested (h, w)."""
    try:
        return read(path)[0].shape[:2] == size
    except Exception:
        return False


def shoot(s, frame, out, size, key, force=False, spp=RENDER["samples"]):
    final = f"{out}/f{frame:04d}.exr"
    with open(f"{out}/.f{frame:04d}.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        if not force and manifest.reusable(final, key) and valid(final, size):
            print(f"[skip] f{frame:04d} matches master, build, code, settings and pixel hash", flush=True)
            return
        if os.path.exists(f"{paths.PUBLISH}/.gpu_hold"):
            raise SystemExit("[shot] the owner has asked for the GPUs back: stopping before the next frame")
        room()
        tmp = f"{out}/.f{frame:04d}.{os.getpid()}.tmp.exr"
        t = time.time()
        s.frame_set(frame)
        s.cycles.samples, s.cycles.adaptive_threshold = quality(frame, spp)
        s.render.filepath = tmp
        want = patches.expected(s)
        for go in range(3):
            bpy.ops.render.render(write_still=True)
            if not valid(tmp, size):
                raise RuntimeError(f"f{frame:04d}: rendered EXR failed validation")
            cov = patches.covered(tmp, want)
            lost = patches.missing(cov, frame)
            if not lost:
                break
            print(f"[shot] f{frame:04d} LOST {'; '.join(lost)}: rendering it again from a clean session", flush=True)
            s.render.use_persistent_data = False              # nothing changed, so a kept session would hand back the same hole
        s.render.use_persistent_data = True
        if lost:
            raise RuntimeError(f"f{frame:04d}: relief is missing from the picture three times running: {lost}")
        if os.path.exists(final + ".json"):                   # never leave an old stamp beside a new image
            os.remove(final + ".json")
        os.replace(tmp, final)
        manifest.stamp_frame(final, key, relief=cov, attempts=go + 1)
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
    s.render.use_texture_cache = False                        # pictures in full: read through the tiled copies the 1:1 crops lose 6 to 9 % of their fine texture (R14: trousers .89 of Gold against .98), and the cards have room for all of it
    os.makedirs(a.out, exist_ok=True)
    size = res[::-1] if res else (W.RES[1] * a.pct // 100, W.RES[0] * a.pct // 100)
    key = manifest.frame_key(spp=a.spp, size=list(size), device=s.cycles.device)
    for f in frames(a.frames):
        if a.run and not claim(a.out, a.run, f):
            continue
        shoot(s, f, a.out, size, dict(key, frame=f, spp=quality(f, a.spp)[0]), a.force, a.spp)
