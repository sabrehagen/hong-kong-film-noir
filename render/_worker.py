"""Single persistent-data Blender render worker for a slice of frames."""
import bpy, sys, os, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(n, d=None): return av[av.index("--" + n) + 1] if "--" + n in av else d

out_dir = opt("out")
frames_str = opt("frames", "")
frames = [int(x) for x in frames_str.split(",") if x.strip()]
spp = int(opt("spp", 48))
scale = int(opt("scale", 100))
threads = int(opt("threads", 32))
wid = opt("wid", "0")
fmt = opt("fmt", "exr")

os.makedirs(out_dir, exist_ok=True)
t0 = time.time()
sc, cam = assemble.build()
settings.apply(sc, "final", spp=spp, blur=True, threads=threads)
sc.render.resolution_percentage = scale
sc.render.use_persistent_data = True
if fmt == "exr":
    settings.exr(sc, layers=False)
    ext = ".exr"
else:
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    ext = ".jpg"

print(f"[W{wid}] Scene loaded in {time.time()-t0:.1f}s, rendering {len(frames)} frames ({scale}% @ {spp}spp, {threads}t)", flush=True)
for idx, f in enumerate(frames):
    dst = os.path.join(out_dir, f"f{f:04d}{ext}")
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        continue
    tmp = os.path.join(out_dir, f".tmp_w{wid}_f{f:04d}{ext}")
    sc.frame_set(f)
    sc.view_settings.exposure = 0.0 if fmt == "exr" else cam[f - 1][9]
    sc.render.filepath = tmp
    tf = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, dst)
    print(f"[W{wid}] f{f:04d} ({idx+1}/{len(frames)}) {time.time()-tf:.1f}s", flush=True)
print(f"[W{wid}] COMPLETE", flush=True)
os._exit(0)
