"""Our optical spread and grain against Blender's own, on the same renders at the same point of the grade.

  blender -b --factory-startup -P checks/optics_ab.py -- EXR_DIR OUT_DIR

A  ours as shipped: thin three-term halation, one shared-layer grain (post/grade.py)
R  ours as it was up to R11: the same three terms, two to three times as strong
B  native Glare "Fog Glow" (High) in place of all our spread, energy and tint matched on an impulse; our grain
C  native Fog Glow as a neutral lens glow of the same total energy; our grain
D  native "Film Grain" (35 mm Portra 400), which brings its own halation, in place of both ours: never two halations, never two grains

Writes .ab_sheet.png (Gold, A, R, B, C, D for Shots 01, 03, 05 and i03; checks/report.py letters it as ab_optics_glare_grain.jpg) and ab_optics.json. Only the result of a comparison
is used: the film itself is graded by post/grade.py.

Processors only. The compositor and the one-sample renders that drive it need no card, so none is held and no lease either: before it does anything the script starts its Blender
again (same process, same arguments) with the cards hidden from CUDA and every graphics loader pointed at Mesa's software driver, and at the end it proves that it holds no device.
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

# the EGL line is the one that counts: with the GLX and LIBGL ones alone a forced graphics context still opens on the NVIDIA card (measured, Blender 5.3.1)
SOFTWARE = dict(CUDA_VISIBLE_DEVICES="", __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/50_mesa.json", VK_DRIVER_FILES="/usr/share/vulkan/icd.d/lvp_icd.json",
                __GLX_VENDOR_LIBRARY_NAME="mesa", LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe")


def cards():
    """NVIDIA device files this process has open."""
    out = set()
    for f in os.listdir("/proc/self/fd"):
        try:
            out.add(os.readlink(f"/proc/self/fd/{f}"))
        except OSError:                                       # the handle listdir() itself was using
            pass
    return sorted(p for p in out if p.startswith("/dev/nvidia"))


if any(os.environ.get(k) != v for k, v in SOFTWARE.items()):  # loaders read these once, when they are first used: a fresh image of the program is the only certain way
    try:
        os.rmdir(bpy.app.tempdir)                             # an exec skips Blender's own tidying up
    except OSError:
        pass
    sys.stdout.flush()
    os.execve(bpy.app.binary_path, [bpy.app.binary_path, *sys.argv[1:]], {**{k: v for k, v in os.environ.items() if k != "OCIO"}, **SOFTWARE})      # OCIO: Blender has set it to its own config by now
import numpy as np
import OpenImageIO as oiio
from core.paths import GOLD
from post import grade as G

EXR, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
TMP = f"{OUT}/.ab.{os.getpid()}"
FRAMES = ((540, GOLD, 0, (900, 60, 560, 315)), (906, GOLD, 2, (980, 760, 560, 315)), (1150, GOLD, 4, (40, 40, 560, 315)), (420, os.path.dirname(GOLD) + "/hk_interior_v1", 2, (740, 60, 560, 315)))
TOTAL = np.sum([w for _, w in G.RINGS], 0)                          # what our three terms add up to, per channel
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device, s.cycles.samples = "CPU", 1
s.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(s.camera)
s.render.compositor_device = "CPU"
s.view_settings.view_transform = "Raw"
s.render.image_settings.file_format, s.render.image_settings.color_depth = "OPEN_EXR", "32"
lib = f"{bpy.utils.resource_path('LOCAL')}/datafiles/assets/nodes/compositing_nodes_essentials.blend"
with bpy.data.libraries.load(lib) as (src, dst):
    dst.node_groups = ["Film Grain"]


def write(p, a):
    b = oiio.ImageBuf(oiio.ImageSpec(a.shape[1], a.shape[0], 3, oiio.FLOAT)); b.set_pixels(oiio.ROI(), np.ascontiguousarray(a, np.float32)); b.write(p)


def native(a, kind):
    """One pass of a float picture through Blender's compositor."""
    p = f"{TMP}.in.exr"; write(p, a)
    im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"
    t = bpy.data.node_groups.new("ab", "CompositorNodeTree")
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    i, o = t.nodes.new("CompositorNodeImage"), t.nodes.new("NodeGroupOutput"); i.image = im
    if kind == "fog":
        n = t.nodes.new("CompositorNodeGlare")
        for k, v in dict(Type="Fog Glow", Quality="High", Threshold=.55, Smoothness=.10, Strength=1.0, Size=.18).items():
            n.inputs[k].default_value = v
        t.links.new(i.outputs["Image"], n.inputs["Image"]); t.links.new(n.outputs["Glare"], o.inputs[0])
    else:
        n = t.nodes.new("CompositorNodeGroup"); n.node_tree = bpy.data.node_groups["Film Grain"]
        n.inputs["Preset"].default_value = "35 mm Portra 400"
        t.links.new(i.outputs["Image"], n.inputs["Input"]); t.links.new(n.outputs[0], o.inputs[0])
    e = s.compositor_effects.new("ab")
    e.node_group, s.render.use_compositing = t, True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a.shape[1], a.shape[0], 100
    s.render.filepath = f"{TMP}.out.exr"
    bpy.ops.render.render(write_still=True)
    out = oiio.ImageBuf(s.render.filepath).get_pixels(oiio.FLOAT)[..., :3]
    bpy.data.images.remove(im); s.compositor_effects.clear(); bpy.data.node_groups.remove(t)
    for q in (p, s.render.filepath):
        os.remove(q)
    return out


dot = np.zeros((1080, 1920, 3), np.float32); dot[520:560, 940:980] = 4.0
hot = np.maximum(dot - .55, 0); hot = hot / (1 + .12 * hot)
UNIT = float(native(dot, "fog").sum() / hot.sum())            # how much Fog Glow gives back for the light that is over the threshold
fog = lambda tint: lambda x, u: x + native(x, "fog") * (np.asarray(tint, np.float32) / UNIT)
R11 = ((2.5, (.095, .050, .044)), (9, (.078, .042, .036)), (60, (.006, .004, .003)))
VARIANTS = {"A ours": {}, "R ours, R11": dict(spread=lambda x, u: G.halation(x, u, R11)), "B Fog Glow, matched": dict(spread=fog(TOTAL)), "C Fog Glow, neutral": dict(spread=fog((TOTAL.mean(),) * 3)), "D Film Grain 35 mm Portra 400": dict(spread=lambda x, u: x, grain=0.0)}


def luma(a):
    return a @ np.array((.299, .587, .114)) * 255


def texture(a):
    """RMS of what is finer than 5 pixels on ground that belongs to no edge, in levels (checks/crops.py)."""
    g = luma(a).astype(np.float32)
    m = G.blur(g[..., None], 1.4)[..., 0]
    e = np.hypot(np.gradient(m, axis=0), np.gradient(m, axis=1)) < 4
    return float(np.sqrt(np.mean((g - m)[e & (m > 14) & (m < 236)] ** 2)))


def halo(a):
    """Median luma 5 to 10 pixels away from saturated red tubes."""
    r = (a[..., 0] > .88) & (a[..., 0] > 1.4 * a[..., 1]) & (a[..., 0] > 1.5 * a[..., 2])
    k = lambda n: G.blur(r[..., None].astype(np.float32), n)[..., 0] > .002
    ring = k(3.3) & ~k(1.7)
    return float(np.median(luma(a)[ring])) if ring.sum() > 500 else None


rows, tiles = {}, []
for f, folder, i, (x, y, w, h) in FRAMES:
    rgb, z = G.read(f"{EXR}/f{f:04d}.exr")
    gold = oiio.ImageBuf(sorted(glob.glob(folder + "/0*.png"))[i]).get_pixels(oiio.FLOAT)[..., :3]
    k = gold.shape[1] / 1920
    pics, line = {"GOLD": gold}, [gold[round(y * k):round((y + h) * k), round(x * k):round((x + w) * k)]]
    for name, kw in VARIANTS.items():
        a, _ = G.grade(rgb, f, G.timeline_ev(f), 0.0, *G.timing(f)[1:], z=z, punch=G.print_punch(f), **kw)
        if name.startswith("D"):
            a = np.clip(native(a.astype(np.float32), "grain"), 0, 1)
        pics[name] = a; line.append(a[y:y + h, x:x + w])
    tiles.append(line)
    rows[f] = {n: dict(p10=round(float(np.percentile(luma(a), 10)), 1), median=round(float(np.median(luma(a))), 1), p90=round(float(np.percentile(luma(a), 90)), 1), texture=round(texture(a), 2), halo_5_10px=halo(a) and round(halo(a), 1),
                       **(dict(sign_g_over_r=round(float(a[800:910, 1040:1560, 1].sum() / a[800:910, 1040:1560, 0].sum()), 4)) if f == 906 and n != "GOLD" else {})) for n, a in pics.items()}
    for n, v in rows[f].items():
        print("[ab]", f, n, v, flush=True)
names = ["GOLD", *VARIANTS]
ext = {n: float(np.median([rows[f][n]["p10"] for f in (540, 906, 1150)])) for n in names[1:]}
err = {n: round(float(np.mean([abs(np.log(rows[f][n]["texture"] / rows[f]["GOLD"]["texture"])) for f in rows]) + np.mean([abs(rows[f][n]["halo_5_10px"] - rows[f]["GOLD"]["halo_5_10px"]) / 100 for f in rows if rows[f][n]["halo_5_10px"] and rows[f]["GOLD"]["halo_5_10px"]])), 3) for n in names[1:]}
ok = {n: bool(.27 <= rows[906][n]["sign_g_over_r"] <= .33) for n in names[1:]}
best = min((n for n in ok if ok[n]), key=err.get, default="A ours")
W_, H_, BAR = 560, 315, 34                                   # the bar is lettered by checks/report.py: the OpenImageIO in Blender has no font rendering
sheet = np.full((BAR + len(tiles) * (H_ + 6), 6 * (W_ + 6), 3), .06, np.float32)
for a, line in enumerate(tiles):
    for b, t in enumerate(line):
        q = oiio.ImageBuf(oiio.ImageSpec(t.shape[1], t.shape[0], 3, oiio.FLOAT)); q.set_pixels(oiio.ROI(), np.ascontiguousarray(t, np.float32))
        if t.shape[1] != W_:
            q = oiio.ImageBufAlgo.resize(q, roi=oiio.ROI(0, W_, 0, H_))
        y0, x0 = BAR + a * (H_ + 6), b * (W_ + 6)
        sheet[y0:y0 + H_, x0:x0 + W_] = np.clip(q.get_pixels(oiio.FLOAT)[:H_, :W_, :3], 0, 1)
if cards():
    raise RuntimeError(f"this comparison is to run on the processors alone, but it holds {cards()}")
G.write(f"{OUT}/.ab_sheet.png", sheet)
with open(f"{OUT}/ab_optics.json", "w") as h:
    json.dump(dict(frames=rows, exterior_p10=ext, distance_to_gold=err, crimson_ok=ok, closest=best, fog_glow_energy=round(UNIT, 4)), h, indent=1)
print("[ab] exterior p10", ext, "\n[ab] distance to Gold (texture + halo)", err, "\n[ab] closest:", best)
print("[ab] on the processors alone: no NVIDIA device open")
