"""Safe 1-frame de-risk benchmark for Cycles OptiX on GPU 1 (low-VRAM budget: texture_limit_render=1024, CPU OIDN, tiled framebuffer)."""
import bpy, sys, os, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
tex_lim = av[av.index("--texlim") + 1] if "--texlim" in av else "1024"
frame = int(av[av.index("--frame") + 1]) if "--frame" in av else 1060

sc, cam = assemble.build()
settings.apply(sc, "final", spp=32, blur=True, threads=16)

# Configure OptiX on the single visible GPU (CUDA_VISIBLE_DEVICES=1)
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.refresh_devices()
used = []
for d in prefs.devices:
    d.use = (d.type == "OPTIX")
    if d.use:
        used.append(f"{d.type}:{d.name}")
sc.cycles.device = "GPU"
sc.cycles.denoising_use_gpu = False  # Keep OIDN on CPU so 0 extra VRAM spike
sc.cycles.use_auto_tile = True
sc.cycles.tile_size = 1024
sc.render.use_simplify = True
sc.cycles.texture_limit_render = tex_lim
sc.render.resolution_percentage = 100
settings.exr(sc, layers=False)

out_dir = os.path.join(ROOT, "stills", "bench_gpu1")
os.makedirs(out_dir, exist_ok=True)
sc.frame_set(frame)
sc.view_settings.exposure = 0.0
out_p = os.path.join(out_dir, f"f{frame:04d}_optix_{tex_lim}.exr")
sc.render.filepath = out_p

print("GPU DEVICES:", used, "tex_limit:", tex_lim, flush=True)
t0 = time.time()
bpy.ops.render.render(write_still=True)
t1 = time.time()
print(f"GPU1 OPTIX f{frame:04d} ({tex_lim}): {t1 - t0:.2f}s", flush=True)
# Second frame warm persistent test!
sc.frame_set(frame + 1)
sc.render.filepath = os.path.join(out_dir, f"f{frame+1:04d}_optix_{tex_lim}.exr")
t2 = time.time()
bpy.ops.render.render(write_still=True)
t3 = time.time()
print(f"GPU1 OPTIX WARM f{frame+1:04d} ({tex_lim}): {t3 - t2:.2f}s", flush=True)
os._exit(0)
