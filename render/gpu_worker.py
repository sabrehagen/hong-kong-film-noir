"""High-throughput Cycles OptiX GPU worker for dual RTX 4090 parallel rendering.
Uses FULL 2K textures, GPU-accelerated OpenImageDenoise, persistent BVH/texture cache,
unified core/manifest.py provenance + full EXR decode verification, and POSIX-atomic
per-frame lock files so multiple GPU workers across GPU 0 & GPU 1 can render disjoint
slices of the 1800-frame film safely at maximum throughput.

Usage:
  CUDA_VISIBLE_DEVICES=0 ./tools/blender/blender -b -Y --factory-startup --python render/gpu_worker.py -- \
      --out render/frames --frames 847,848,... --spp 32 --tag gpu0_w0
"""
import bpy, sys, os, time, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings, manifest


def query_gpu_vram_mib():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True, timeout=2.0,
        )
        return "/".join(x.strip() for x in out.splitlines() if x.strip())
    except Exception:
        return "n/a"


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
managed = "--managed" in av

os.makedirs(out_dir, exist_ok=True)
if not managed:
    manifest.ensure_manifest(out_dir, spp, scale, device_mode, purge_on_mismatch=True)
    manifest.cleanup_stale_locks_and_temps(out_dir)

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

exp_w = int(round(sc.render.resolution_x * scale / 100.0))
exp_h = int(round(sc.render.resolution_y * scale / 100.0))
expected_shape = (exp_h, exp_w)

print(f"[{tag}] {device_mode.upper()} ready ({used}) in {time.time()-t0:.1f}s | gpu_oidn={sc.cycles.denoising_use_gpu} | {len(frames)} target frames ({exp_w}x{exp_h})", flush=True)

done_cnt = 0
t_run = time.time()
dg = bpy.context.evaluated_depsgraph_get()
for f in frames:
    dst = os.path.join(out_dir, f"f{f:04d}.exr")
    if manifest.is_valid_exr(dst, verify_decode=False):
        continue
    lock_p = os.path.join(out_dir, f".lock_f{f:04d}")
    if os.path.exists(lock_p) and manifest.lock_is_stale(lock_p):
        try:
            os.remove(lock_p)
        except OSError:
            pass
    if not manifest.acquire_lock(lock_p, tag):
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
        if not manifest.is_valid_exr(tmp, verify_decode=True, expected_shape=expected_shape):
            raise RuntimeError(f"[{tag}] f{f:04d} failed OpenImageIO EXR decode validation ({expected_shape})")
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
