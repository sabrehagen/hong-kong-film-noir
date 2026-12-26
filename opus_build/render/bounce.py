"""Does the light in the room jump when a set piece changes over? For every move the same view is rendered twice from
the published master, once with the pieces in place and once without, and compared in linear light.

  blender -b --factory-startup -P render/bounce.py -- OUT.json
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from core import manifest, paths, world as W
from post.grade import LUM, read
from render.assemble import open_master, settings
from render.shoot import device

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
RES, SPP, NX, NY = (320, 180), 192, 8, 5
key = dict(master_sha256=manifest.sha(f"{paths.PUBLISH}/master.blend"), code=manifest.code(["render/bounce.py", "render/assemble.py", "post/grade.py"]))
old = manifest.load(out)
if all(old.get(k) == v for k, v in key.items()):
    print("[skip] bounce proof matches master and code")
    sys.exit(0)
s, _ = open_master()
settings(s, SPP, res=RES)
s.render.use_motion_blur = False
device()


def shot(f, objs, present):
    s.frame_set(f)
    for o in objs:
        for q in (o, *o.children):
            q.hide_render = not present
    s.render.filepath = tmp = f"{out}.{os.getpid()}.tmp.exr"
    bpy.ops.render.render(write_still=True)
    a = read(tmp)[0]
    os.remove(tmp)
    for o in objs:
        for q in (o, *o.children):
            q.hide_render = False
    return a @ LUM


named = lambda *p: [o for o in s.objects if o.type == "MESH" and o.name.startswith(p)]
hall = named("HALL_partition")
porch = named("HALL_porch", "HALL_crates")                     # stowed below ground outside their scene
steps = named("HALL_steps")
moves = {}
# (label, frame where the pieces still stand in their place, pieces)
for tag, f, objs in ((f"partition_up_f{W.FLY[0][0]}-{W.FLY[0][1]}", W.FLY[0][0], hall), (f"partition_down_f{W.FLY[1][0]}-{W.FLY[1][1]}", W.FLY[1][1], hall),
                     (f"porch_in_f{W.SETS[0][0]}-{W.SETS[0][1]}", W.SETS[0][1], porch), (f"porch_out_f{W.SETS[1][0]}-{W.SETS[1][1]}", W.SETS[1][0], porch)):
    a, b = shot(f, objs, True), shot(f, objs, False)
    h, w = a.shape[0] // NY, a.shape[1] // NX
    tile = lambda q: q[:h * NY, :w * NX].reshape(NY, h, NX, w).mean((1, 3))
    d = np.log2((tile(b) + 2e-3) / (tile(a) + 2e-3))
    moves[tag] = dict(frame=f, pieces=sorted(o.name for o in objs), mean_stops=round(float(np.log2(b.mean() / a.mean())), 4), worst_tile_stops=round(float(np.abs(d).max()), 4))
    print("[bounce]", tag, moves[tag]["mean_stops"], moves[tag]["worst_tile_stops"], flush=True)
manifest.dump(out, dict(key, moves=moves, res=list(RES), spp=SPP))
