"""Stage 2 (Blender): link every published module into publish/master.blend, the
single scene that rendering and auditing both open."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import manifest, paths, rig, world as W
from core.pass_schema import DICED, DICED_INDEX
from render.build import MODULES

MASTER = f"{paths.PUBLISH}/master.blend"
RENDER = dict(engine="CYCLES", device="OPTIX", samples=256, percentage=100, adaptive_threshold=.0045, samples_indoors=768, adaptive_threshold_indoors=.0016, max_bounces=9, diffuse_bounces=3, glossy_bounces=4,
              transmission_bounces=7, transparent_max_bounces=28, volume_bounces=4, volume_biased=True, sample_clamp_indirect=32.0, blur_glossy=.05, denoiser="OPENIMAGEDENOISE",
              motion_blur=True, shutter=W.SHUTTER, dicing_rate=1.0, offscreen_dicing_scale=8.0, max_subdivisions=7, passes="RGB_ALBEDO_NORMAL", prefilter="ACCURATE", codec="ZIP", depth="16",
              filter_width=.90)      # px, Blackman-Harris: 1.5 (the default) smears every grain over its neighbours


def settings(s, spp=RENDER["samples"], pct=RENDER["percentage"], res=None):
    R, c = RENDER, s.cycles
    s.render.engine = R["engine"]
    s.frame_start, s.frame_end = 1, W.FRAMES
    s.render.fps = W.FPS
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *(res or W.RES), 100 if res else pct
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = spp, True, R["adaptive_threshold"]
    c.use_light_tree = True
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", R["filter_width"]
    for k in ("max_bounces", "diffuse_bounces", "glossy_bounces", "transmission_bounces", "transparent_max_bounces", "volume_bounces", "volume_biased", "sample_clamp_indirect", "blur_glossy"):
        setattr(c, k, R[k])
    c.sample_clamp_direct = 0.0
    c.dicing_rate, c.offscreen_dicing_scale, c.max_subdivisions = R["dicing_rate"], R["offscreen_dicing_scale"], R["max_subdivisions"]
    c.caustics_reflective = c.caustics_refractive = False
    c.use_denoising, c.denoiser = True, R["denoiser"]
    c.denoising_input_passes, c.denoising_prefilter, c.denoising_use_gpu = R["passes"], R["prefilter"], True
    s.view_settings.view_transform = "Raw"
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = R["motion_blur"], R["shutter"]
    s.render.motion_blur_position = "CENTER"
    s.view_layers[0].use_pass_z = s.view_layers[0].use_pass_object_index = True
    im = s.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format, im.color_depth, im.exr_codec = "OPEN_EXR_MULTILAYER", R["depth"], R["codec"]


def quality(frame, spp=RENDER["samples"]):
    """(samples, adaptive threshold) of a frame: indoors three times the light samples, stopped later. In proportion when a preview asks for fewer."""
    if any(a <= frame <= b for a, b in W.INDOORS):
        return spp * RENDER["samples_indoors"] // RENDER["samples"], RENDER["adaptive_threshold_indoors"]
    return spp, RENDER["adaptive_threshold"]


def numbered(s, whole=True):
    """Every sheet of relief wears the object index its pixels will be asked for (core/pass_schema.py), and nothing else wears one. Looks, and touches nothing: a library built under another numbering stops here, not after an
    hour of rendering."""
    got = {o.name: o.pass_index for o in s.objects if o.pass_index or o.name in DICED}
    odd = {n: i for n, i in got.items() if DICED_INDEX.get(n) != i} | {n: None for n in DICED if whole and n not in got}
    if odd:
        raise RuntimeError(f"object indices of the linked libraries do not follow core/pass_schema.py: {odd}")


def assemble(only=None, light=True):
    """Link module collections into the current (emptied) file."""
    t = time.time()
    for c in (bpy.data.objects, bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for d in list(c):
            c.remove(d)
    s = bpy.context.scene
    s.name = "HK_POV"
    for m in only or MODULES:
        p = f"{paths.PUBLISH}/mod_{m}.blend"
        if not os.path.exists(p):
            raise FileNotFoundError(p)
        with bpy.data.libraries.load(p, link=True) as (src, dst):
            dst.collections = [m.upper()]
        s.collection.children.link(dst.collections[0])
    numbered(s, whole=not only)
    rig.world(s)
    rig.camera(s)
    if light:
        rig.lights(s)
    settings(s)
    return s, time.time() - t


def publish():
    bpy.context.preferences.filepaths.save_version = 0       # no .blend1 backups beside the master
    s, dt = assemble()
    tmp = f"{paths.PUBLISH}/.master.{os.getpid()}.tmp.blend"
    with manifest.lock("assemble"):
        bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, relative_remap=True)
        for lib in bpy.data.libraries:                        # portable: every library sits beside the master
            lib.filepath = "//" + os.path.basename(lib.filepath)
        os.remove(tmp)                                        # a fresh name each time, so Blender has nothing to back up
        bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, relative_remap=False)
        os.replace(tmp, MASTER)
        manifest.record("assemble", MASTER, dt, render=RENDER)
    return dt


def own_colours():
    """Colours come from the very OpenColorIO config that ships with this Blender. The file is what counts: a Blender started by another inherits it through the environment."""
    c = bpy.data.colorspace
    return not c.is_failed_opencolorio_config and os.path.realpath(c.ocio_config_path) == os.path.realpath(f"{bpy.utils.resource_path('LOCAL')}/datafiles/colormanagement/config.ocio")


def open_master():
    """Open the published master; returns (scene, seconds)."""
    t = time.time()
    bpy.ops.wm.open_mainfile(filepath=MASTER, load_ui=False)
    if not own_colours():
        raise RuntimeError(f"colour management comes from {bpy.data.colorspace.ocio_config_path}: unset OCIO")
    miss = [l.filepath for l in bpy.data.libraries if not os.path.exists(bpy.path.abspath(l.filepath))]
    if miss:
        raise FileNotFoundError(f"master.blend: missing libraries {miss}")
    return bpy.context.scene, time.time() - t


if __name__ == "__main__":
    if "--force" in sys.argv or manifest.stale(["assemble"]):
        print(f"[assemble] {publish():.2f}s")
    else:
        print("[assemble] up to date")
