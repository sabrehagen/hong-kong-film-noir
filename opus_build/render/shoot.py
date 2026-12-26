"""Stage 3 (Blender): render frames from the linked scene to EXR.

  blender -b --factory-startup -P render/shoot.py -- OUT FRAMES [--spp N] [--pct N] [--only a,b] [--cpu]
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from render.assemble import assemble, settings


def device(cpu):
    p = bpy.context.preferences.addons["cycles"].preferences
    if not cpu:
        p.compute_device_type = "OPTIX"
        p.refresh_devices()
        for d in p.devices:
            d.use = d.type == "OPTIX"
        bpy.context.scene.cycles.device = "GPU"


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out"); a.add_argument("frames"); a.add_argument("--spp", type=int, default=64)
    a.add_argument("--pct", type=int, default=75); a.add_argument("--only"); a.add_argument("--cpu", action="store_true")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    s, dt = assemble(a.only.split(",") if a.only else None)
    print(f"[assemble] {dt:.2f}s", flush=True)
    settings(s, a.spp, a.pct)
    device(a.cpu)
    os.makedirs(a.out, exist_ok=True)
    for f in map(int, a.frames.split(",")):
        s.frame_set(f)
        s.render.filepath = f"{a.out}/f{f:04d}.exr"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[shot] f{f:04d} {time.time() - t:.1f}s", flush=True)
