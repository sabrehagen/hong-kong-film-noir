"""Render settings for Night Apartment to Neon City POV.
Uses Cycles CPU on the Dual EPYC 7B12 (256 threads) — avoids colliding with GPU vLLM workloads while delivering fast, clean path-traced frames with OIDN denoising.
"""
import bpy
import os

LOOK = dict(
    use_light_tree=True,
    caustics_reflective=False,
    caustics_refractive=False,
    blur_glossy=0.05,
    max_bounces=6,
    diffuse_bounces=3,
    glossy_bounces=3,
    transmission_bounces=6,
    transparent_max_bounces=16,
    volume_bounces=2,
    volume_step_rate=2.0,
    volume_max_steps=128,
    sample_clamp_direct=0.0,
    sample_clamp_indirect=12.0,
    light_sampling_threshold=0.01,
    use_adaptive_sampling=True,
    use_denoising=True,
    denoiser="OPENIMAGEDENOISE",
    denoising_use_gpu=False,
    denoising_input_passes="RGB_ALBEDO_NORMAL",
    denoising_prefilter="ACCURATE",
    denoising_quality="HIGH",
    pixel_filter_type="BLACKMAN_HARRIS",
    filter_width=1.5,
    use_auto_tile=False,
)

QUALITY = dict(
    draft=(32, 0.05, 12),
    still=(64, 0.025, 16),
    final=(64, 0.025, 16),
)


def configure_device(sc, threads=0):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if threads and threads > 0:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = int(threads)
    else:
        sc.render.threads_mode = "AUTO"


def apply(sc, quality="draft", spp=None, blur=True, threads=0):
    configure_device(sc, threads=threads)
    c = sc.cycles
    for k, v in LOOK.items():
        if hasattr(c, k):
            setattr(c, k, v)
    n, th, mn = QUALITY[quality]
    c.samples = spp or n
    c.adaptive_threshold = th
    c.adaptive_min_samples = min(mn, c.samples)
    c.seed = 0
    c.use_animated_seed = True
    r = sc.render
    r.use_motion_blur = blur
    r.motion_blur_shutter = 0.5
    r.motion_blur_position = "CENTER"
    r.use_persistent_data = True
    r.use_compositing = False
    r.use_sequencer = False
    r.hair_type = "STRAND"
    sc.cycles_curves.shape = "RIBBONS"
    sc.cycles_curves.subdivisions = 2


def exr(sc, layers=False):
    """Scene-linear Rec.709 half-float EXR for post/eye.py development."""
    i = sc.render.image_settings
    vl = sc.view_layers[0]
    vl.cycles.denoising_store_passes = layers
    if layers:
        i.media_type = "MULTI_LAYER_IMAGE"
        i.file_format = "OPEN_EXR_MULTILAYER"
    else:
        i.media_type = "IMAGE"
        i.file_format = "OPEN_EXR"
        i.color_mode = "RGB"
    i.color_depth = "16"
    i.exr_codec = "DWAA"
    i.quality = 95
    sc.render.film_transparent = False
    sc.render.dither_intensity = 0
