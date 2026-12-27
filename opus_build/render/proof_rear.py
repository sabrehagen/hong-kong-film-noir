"""Well-lit inspection still of the seafood sign's rear, taken from the published
master.blend: opaque corroded casing, stiffeners and trusses, no lettering or
glow. Neutral work-lights replace the street rig because the wall sits 1.6 m
behind the sign.

  blender -b --factory-startup -P render/proof_rear.py -- OUT.exr
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from core import manifest, paths, texcache
from render.assemble import open_master, settings
from render.shoot import device, valid

out = sys.argv[sys.argv.index("--") + 1]
key = dict(blender=manifest.blender(), master=manifest.sha(f"{paths.PUBLISH}/master.blend"), libraries=manifest.libraries(), code=manifest.code(["render/proof_rear.py", "render/assemble.py"]), spp=96, size=[1080, 1920])
if manifest.reusable(out, key) and valid(out, (1080, 1920)):
    print("[skip] proof matches master and code")
    sys.exit(0)
s, _ = open_master()
keep = [o for o in s.objects if "SEAFOOD" in o.name]
place = {o.name: o.matrix_world.copy() for o in keep}
for c in list(s.collection.children):                        # everything else leaves the view, nothing is rebuilt
    s.collection.children.unlink(c)
for o in keep:
    s.collection.objects.link(o)
bpy.context.view_layer.update()
sg = next(o for o in keep if o.name.startswith("SIGN"))
m = place[sg.name]
ctr, n = m.translation, (m.to_3x3() @ Vector((0, 0, 1))).normalized()
r = Vector((0, 0, 1)).cross(-n)
cam = s.camera
cam.animation_data_clear()
cam.location = ctr - n * 5.2 + r * 1.5 + Vector((0, 0, .7))
cam.rotation_euler = (ctr - Vector((0, 0, .05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
for i, (d, u, e, sz) in enumerate(((-5, -3.5, 420, 2.5), (-4.5, 4, 300, 2.0), (-2.5, 0, 90, 1.2))):
    L = bpy.data.lights.new(f"work_{i}", "AREA")
    L.energy, L.size, L.color = e, sz, (1, .95, .88)
    o = bpy.data.objects.new(f"work_{i}", L)
    s.collection.objects.link(o)
    o.location = ctr + n * d + r * u + Vector((0, 0, 2.4 if i < 2 else -1.6))
    o.rotation_euler = (ctr - o.location).to_track_quat("-Z", "Y").to_euler()
settings(s, 96, 100)
device()
texcache.use(s)
s.frame_set(1)
tmp = f"{out}.{os.getpid()}.tmp.exr"
s.render.filepath = tmp
bpy.ops.render.render(write_still=True)
if not valid(tmp, (1080, 1920)):
    raise RuntimeError("proof EXR failed validation")
os.replace(tmp, out)
manifest.stamp_frame(out, key)
print("[shot] proof_seafood_rear")
