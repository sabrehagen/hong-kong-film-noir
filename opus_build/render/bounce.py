"""Does the light in the room jump when a set piece changes over? For every move the view at its first AND its last frame is
rendered twice from the published master, with every piece where it stood before and where it stands after, and compared
in linear light: the door, the traffic and the camera are wherever they are at that frame.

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
RES, SPP, NX, NY = (320, 180), 288, 8, 5
key = dict(master_sha256=manifest.sha(f"{paths.PUBLISH}/master.blend"), code=manifest.code(["render/bounce.py", "render/assemble.py", "post/grade.py"]))
old = manifest.load(out)
if all(old.get(k) == v for k, v in key.items()):
    print("[skip] bounce proof matches master and code")
    sys.exit(0)
s, _ = open_master()
settings(s, SPP, res=RES)
s.render.use_motion_blur = False
device()


pieces = [o for o in s.objects if o.type == "MESH" and o.name.startswith("HALL_")]      # their crates ride on them
windows = {f"partition_up_f{W.FLY[0][0]}-{W.FLY[0][1]}": W.FLY[0], f"partition_down_f{W.FLY[1][0]}-{W.FLY[1][1]}": W.FLY[1], f"porch_in_f{W.SETS[0][0]}-{W.SETS[0][1]}": W.SETS[0],
           f"porch_out_f{W.SETS[1][0]}-{W.SETS[1][1]}": W.SETS[1], f"guardrail_in_f{W.RAIL_IN[0]}-{W.RAIL_IN[1]}": W.RAIL_IN}
place = {}
for tag, w in windows.items():                                # where every piece stands before and after the change
    for f in w:
        s.frame_set(f)
        place[tag, f] = {o.name: o.location.copy() for o in pieces}
for o in pieces:
    o.animation_data_clear()


def shot(f, where):
    """Everything as it is at frame f, the set pieces as given."""
    s.frame_set(f)
    for o in pieces:
        o.location = where[o.name]
    s.render.filepath = tmp = f"{out}.{os.getpid()}.tmp.exr"
    bpy.ops.render.render(write_still=True)
    a = read(tmp)[0]
    os.remove(tmp)
    return a @ LUM


moves = {}
for tag, (f0, f1) in windows.items():
    before, after = place[tag, f0], place[tag, f1]
    moved = sorted(n for n in before if (before[n] - after[n]).length > 1e-4)
    ends = {}
    for f in (f0, f1):
        a, b = shot(f, before), shot(f, after)
        h, w = a.shape[0] // NY, a.shape[1] // NX
        tile = lambda q: q[:h * NY, :w * NX].reshape(NY, h, NX, w).mean((1, 3))
        d = np.log2((tile(b) + 2e-3) / (tile(a) + 2e-3))
        ends[f"f{f}"] = dict(mean_stops=round(float(np.log2(b.mean() / a.mean())), 4), worst_tile_stops=round(float(np.abs(d).max()), 4), worst_tile=[int(q) for q in np.unravel_index(np.abs(d).argmax(), d.shape)])
    moves[tag] = dict(ends=ends, pieces=moved, mean_stops=max((e["mean_stops"] for e in ends.values()), key=abs), worst_tile_stops=max(e["worst_tile_stops"] for e in ends.values()))
    print("[bounce]", tag, " ".join(f"{k} mean {e['mean_stops']} worst {e['worst_tile_stops']} {e['worst_tile']}" for k, e in ends.items()), ",".join(moved), flush=True)
manifest.dump(out, dict(key, moves=moves, res=list(RES), spp=SPP))
