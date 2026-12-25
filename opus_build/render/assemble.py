"""Stage 2 (Blender): link every published module into one master scene."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import manifest, paths, rig, world as W
from render.build import MODULES


def settings(s, spp=64, pct=75):
    s.render.engine = "CYCLES"
    s.frame_start, s.frame_end = 1, W.FRAMES
    s.render.fps = W.FPS
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *W.RES, pct
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = spp, True, .008
    c.use_light_tree = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 9, 3, 4, 7
    c.transparent_max_bounces, c.volume_bounces = 28, 1
    c.sample_clamp_indirect, c.sample_clamp_direct, c.blur_glossy = 9.0, 0.0, .2
    c.caustics_reflective = c.caustics_refractive = False
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_input_passes, c.denoising_prefilter = "RGB_ALBEDO_NORMAL", "ACCURATE"
    c.denoising_use_gpu = True
    s.view_settings.view_transform = "Raw"
    s.render.use_persistent_data = True
    s.render.use_motion_blur = False
    vl = s.view_layers[0]
    vl.use_pass_z = True
    im = s.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format, im.color_depth, im.exr_codec = "OPEN_EXR_MULTILAYER", "16", "ZIP"


def assemble(only=None, light=True):
    t = time.time()
    for d in list(bpy.data.objects):
        bpy.data.objects.remove(d)
    for d in list(bpy.data.collections):
        bpy.data.collections.remove(d)
    s = bpy.context.scene
    s.name = "HK_POV"
    for m in only or MODULES:
        p = f"{paths.PUBLISH}/mod_{m}.blend"
        if not os.path.exists(p):
            print("missing", m); continue
        with bpy.data.libraries.load(p, link=True) as (src, dst):
            dst.collections = [m.upper()]
        s.collection.children.link(dst.collections[0])
    rig.world(s)
    rig.camera(s)
    if light:
        rig.lights(s)
    settings(s)
    return s, time.time() - t


if __name__ == "__main__":
    s, dt = assemble()
    out = f"{paths.PUBLISH}/master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    manifest.record("assemble", out, dt)
    print(f"[assemble] {dt:.2f}s")
