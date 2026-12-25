"""Well-lit inspection still of the seafood sign's rear: opaque corroded casing,
stiffeners and trusses, no lettering or glow. Neutral work-lights replace the
street rig because the wall sits 1.6 m behind the sign."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from render.assemble import assemble, settings
from render.shoot import device

out = sys.argv[sys.argv.index("--") + 1]
s, _ = assemble(["canopy"], light=False)
bpy.context.view_layer.update()
keep = [o for o in s.objects if "SEAFOOD" in o.name]
c = bpy.data.collections["CANOPY"]
s.collection.children.unlink(c)
for o in keep:
    s.collection.objects.link(o)
bpy.context.view_layer.update()
sg = next(o for o in keep if o.name.startswith("SIGN"))
ctr, n = sg.matrix_world.translation, (sg.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
r = Vector((0, 0, 1)).cross(-n)
cam = s.camera; cam.animation_data_clear()
cam.location = ctr - n * 5.2 + r * 1.5 + Vector((0, 0, .7))
cam.rotation_euler = (ctr - Vector((0, 0, .05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
for i, (d, u, e, sz) in enumerate(((-5, -3.5, 420, 2.5), (-4.5, 4, 300, 2.0), (-2.5, 0, 90, 1.2))):
    L = bpy.data.lights.new(f"work_{i}", "AREA"); L.energy, L.size, L.color = e, sz, (1, .95, .88)
    o = bpy.data.objects.new(f"work_{i}", L); s.collection.objects.link(o)
    o.location = ctr + n * d + r * u + Vector((0, 0, 2.4 if i < 2 else -1.6)); o.rotation_euler = (ctr - o.location).to_track_quat("-Z", "Y").to_euler()
settings(s, 96, 75); device(False)
s.frame_set(1)
s.render.filepath = out
bpy.ops.render.render(write_still=True)
