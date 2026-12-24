"""High-throughput Cycles OptiX GPU worker for dual RTX 4090 parallel rendering.
Uses FULL 2K textures, GPU-accelerated OpenImageDenoise, persistent BVH/texture cache,
and atomic per-frame lock files so multiple GPU workers across GPU 0 & GPU 1 (+ optional CPU)
can chew through disjoint slices of the 1800-frame film at maximum speed!

Usage:
  CUDA_VISIBLE_DEVICES=0 ./tools/blender/blender -b -Y --factory-startup --python render/gpu_worker.py -- \
      --out render/frames --frames 847,848,... --spp 32 --tag gpu0_w0
"""
import bpy, sys, os, time, json, hashlib, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings

EXR_MAGIC = b"\x76\x2f\x31\x01"


def is_valid_exr(path):
    if not os.path.isfile(path) or os.path.getsize(path) <= 10000:
        return False
    try:
        with open(path, "rb") as fh:
            return fh.read(4) == EXR_MAGIC
    except OSError:
        return False


def compute_build_manifest(spp, scale, device_mode):
    h = hashlib.sha256()
    files = sorted(
        [os.path.join(ROOT, "publish", f) for f in os.listdir(os.path.join(ROOT, "publish")) if f.endswith(".blend")]
        + [os.path.join(ROOT, "core", f) for f in ("camera.json", "settings.py", "assemble.py", "luminance.json")]
    )
    entries = {}
    for p in files:
        if os.path.isfile(p):
            st = os.stat(p)
            fh_h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    fh_h.update(chunk)
            digest = fh_h.hexdigest()[:16]
            rel = os.path.relpath(p, ROOT)
            entries[rel] = {"size": st.st_size, "sha256_16": digest}
            h.update(f"{rel}:{st.st_size}:{digest}\n".encode())
    h.update(f"spp={spp}|scale={scale}|device={device_mode}\n".encode())
    return {"hash": h.hexdigest()[:24], "spp": spp, "scale": scale, "device": device_mode, "files": entries}


def query_gpu_vram_mib():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True, timeout=2.0,
        )
        return "/".join(x.strip() for x in out.splitlines() if x.strip())
    except Exception:
        return "n/a"


def lock_is_stale(lock_p):
    try:
        txt = open(lock_p).read().strip()
        pid = int(txt.split(":")[-1])
        os.kill(pid, 0)
        return False
    except (OSError, ValueError):
        return True

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(n, d=None): return av[av.index("--" + n) + 1] if "--" + n in av else d

out_dir = opt("out", os.path.join(ROOT, "render", "frames"))
frames_arg = opt("frames", "")
if frames_arg:
    frames = [int(x) for x in frames_arg.split(",") if x.strip()]
else:
    first = int(opt("first", 1))
    last = int(opt("last", 1800))
    step = int(opt("step", 1))
    frames = list(range(first, last + (1 if step > 0 else -1), step))

spp = int(opt("spp", 32))
scale = int(opt("scale", 100))
tag = opt("tag", "gpu")
gpu_denoise = opt("gpu_denoise", "1") != "0"
device_mode = opt("device", "gpu").lower()
cpu_threads = int(opt("threads", 42 if device_mode == "cpu" else 8))

os.makedirs(out_dir, exist_ok=True)
t0 = time.time()
sc, cam = assemble.build()
settings.apply(sc, "final", spp=spp, blur=True, threads=cpu_threads)

if device_mode == "cpu":
    sc.cycles.device = "CPU"
    sc.cycles.denoising_use_gpu = False
    used = [f"CPU:{cpu_threads}t"]
else:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    used = []
    for d in prefs.devices:
        d.use = (d.type == "OPTIX")
        if d.use:
            used.append(f"{d.type}:{d.name}")
    if not used:
        sys.exit(f"[{tag}] No OPTIX GPU found!")
    sc.cycles.device = "GPU"
    sc.cycles.denoising_use_gpu = gpu_denoise
sc.cycles.use_auto_tile = False
sc.render.use_simplify = False
sc.render.resolution_percentage = scale
sc.render.use_persistent_data = True
settings.exr(sc, layers=False)

print(f"[{tag}] {device_mode.upper()} ready ({used}) in {time.time()-t0:.1f}s | gpu_oidn={sc.cycles.denoising_use_gpu} | {len(frames)} target frames", flush=True)

done_cnt = 0
t_run = time.time()
dg = bpy.context.evaluated_depsgraph_get()
for f in frames:
    dst = os.path.join(out_dir, f"f{f:04d}.exr")
    if is_valid_exr(dst):
        continue
    lock_p = os.path.join(out_dir, f".lock_f{f:04d}")
    if os.path.exists(lock_p) and lock_is_stale(lock_p):
        try:
            os.remove(lock_p)
        except OSError:
            pass
    try:
        fd = os.open(lock_p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{tag}:{os.getpid()}\n".encode())
        os.close(fd)
    except FileExistsError:
        continue

    tmp = os.path.join(out_dir, f".tmp_{tag}_f{f:04d}.exr")
    try:
        ts = time.time()
        sc.frame_set(f)
        dg.update()
        sync_s = time.time() - ts
        sc.view_settings.exposure = 0.0
        sc.render.filepath = tmp
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        render_s = time.time() - tr
        if not is_valid_exr(tmp):
            raise RuntimeError(f"[{tag}] f{f:04d} invalid EXR output")
        os.replace(tmp, dst)
        done_cnt += 1
        dt = sync_s + render_s
        rate = done_cnt / max(1.0, time.time() - t_run) * 60.0
        vram = query_gpu_vram_mib() if device_mode != "cpu" else "cpu"
        print(f"[{tag}] f{f:04d} {dt:.2f}s (sync={sync_s:.2f}s, render={render_s:.2f}s, vram={vram}MiB, done={done_cnt}, rate={rate:.1f} f/min)", flush=True)
    finally:
        for p in (lock_p, tmp):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass

print(f"[{tag}] COMPLETE ({done_cnt} frames in {time.time()-t_run:.1f}s)", flush=True)
os._exit(0)
