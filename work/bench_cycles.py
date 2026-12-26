"""Experiment B: De-risk Blender 5.2.6 LTS Cycles rendering on CPU (threads/scaling), OIDN, EXR output, and neon wet-surface lighting."""
import bpy, time, os, sys, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "stills", "bench")
os.makedirs(OUT, exist_ok=True)

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
threads = int(av[av.index("--threads") + 1]) if "--threads" in av else 0
scale = int(av[av.index("--scale") + 1]) if "--scale" in av else 100
spp = int(av[av.index("--spp") + 1]) if "--spp" in av else 48
tag = av[av.index("--tag") + 1] if "--tag" in av else f"t{threads}_s{scale}_spp{spp}"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
if threads > 0:
    sc.render.threads_mode = "FIXED"
    sc.render.threads = threads
else:
    sc.render.threads_mode = "AUTO"

sc.cycles.samples = spp
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.04
sc.cycles.adaptive_min_samples = 16
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
sc.cycles.denoising_prefilter = "ACCURATE"
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 4
sc.cycles.glossy_bounces = 4
sc.cycles.use_light_tree = True
sc.cycles.sample_clamp_indirect = 10.0

sc.render.resolution_x = 1920
sc.render.resolution_y = 1080
sc.render.resolution_percentage = scale
sc.view_settings.view_transform = "AgX"

# Dark night world
w = bpy.data.worlds.new("Night")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.015, 0.02, 0.045, 1.0)
bg.inputs[1].default_value = 0.5

# Wet asphalt plane with procedural puddles
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 8, 0))
ground = bpy.context.active_object
gm = bpy.data.materials.new("WetAsphalt")
gm.use_nodes = True
nt = gm.node_tree
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.04, 0.042, 0.048, 1.0)
tex = nt.nodes.new("ShaderNodeTexNoise")
tex.inputs["Scale"].default_value = 2.5
tex.inputs["Detail"].default_value = 8.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.42
ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1.0)
ramp.color_ramp.elements[1].position = 0.58
ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
ground.data.materials.append(gm)

# Wet brick walls & neon tubes
def add_box(loc, dim, color, rough=0.6, emit=None, emit_str=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.scale = dim
    m = bpy.data.materials.new("M")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = emit_str
    o.data.materials.append(m)
    return o

add_box((-4.5, 10, 4), (2, 16, 8), (0.08, 0.06, 0.06), 0.7)
add_box((4.5, 10, 4), (2, 16, 8), (0.06, 0.07, 0.08), 0.7)
# Neon signs
add_box((-3.3, 9, 3.2), (0.12, 1.8, 0.14), (1, 0.1, 0.5), 0.1, (1.0, 0.08, 0.45), 35.0)
add_box((3.3, 11, 4.2), (0.12, 0.16, 2.4), (0.05, 0.9, 1.0), 0.1, (0.05, 0.9, 1.0), 38.0)
add_box((-3.3, 13, 5.2), (0.12, 0.16, 2.0), (1.0, 0.45, 0.05), 0.1, (1.0, 0.45, 0.05), 32.0)

# Camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 24.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
cam_obj.location = (0, 0, 1.65)
cam_obj.rotation_euler = (math.radians(88), 0, 0)
sc.camera = cam_obj

# Save JPEG & EXR test
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "16"
sc.render.image_settings.exr_codec = "DWAA"
sc.render.filepath = os.path.join(OUT, f"bench_{tag}.exr")
t0 = time.time()
bpy.ops.render.render(write_still=True)
t1 = time.time()

sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
bpy.data.images["Render Result"].save_render(os.path.join(OUT, f"bench_{tag}.jpg"))
print(f"BENCH {tag}: {t1 - t0:.2f}s  threads={threads or 'AUTO'}  scale={scale}%  spp={spp}", flush=True)
