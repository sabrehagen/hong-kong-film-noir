"""Fast Workbench/Cycles clay motion preview across the 60s film (step=3 -> 10fps preview mp4) to catch any clipping, sliding, or framing bugs BEFORE full render."""
import bpy, sys, os, time, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(n, d=None): return av[av.index("--" + n) + 1] if "--" + n in av else d

step = int(opt("step", 10))
out_dir = os.path.join(ROOT, opt("out", "stills/motion_preview"))
os.makedirs(out_dir, exist_ok=True)

sc, cam = assemble.build()
settings.apply(sc, "draft", spp=16, blur=False, threads=128)
sc.render.resolution_x = 640
sc.render.resolution_y = 360
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
sc.render.use_persistent_data = True

frames = list(range(1, 1801, step))
t0 = time.time()
for i, f in enumerate(frames):
    sc.frame_set(f)
    sc.view_settings.exposure = cam[f - 1][9]
    sc.render.filepath = os.path.join(out_dir, f"p{i:04d}.jpg")
    bpy.ops.render.render(write_still=True)
    if (i + 1) % 20 == 0 or (i + 1) == len(frames):
        print(f"PREVIEW {i+1}/{len(frames)} (f{f:04d}) elapsed {time.time()-t0:.1f}s", flush=True)

mp4 = os.path.join(out_dir, "preview.mp4")
fps = 30.0 / step
subprocess.run([
    "ffmpeg", "-v", "error", "-y", "-framerate", f"{fps:.3f}",
    "-i", os.path.join(out_dir, "p%04d.jpg"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", mp4
], check=True)
print(f"WROTE {mp4} ({len(frames)} frames in {time.time()-t0:.1f}s)", flush=True)
os._exit(0)
