"""Tiled, mip-mapped copies (.tx) of the pictures the master uses: Cycles then reads from disk only the tiles a frame looks at.

A mip level is an average. That is right for a colour, wrong for a height or a mask that a shader still has to threshold: the flecks of the trousers and the grit of
the paving went soft by 6 to 9 % (R14). The scans that do that, right under the camera, are listed in WHOLE. They get no copy, so Cycles loads them as they are; everything else is read through its copy.
Measured in R15 at 256 samples, Shots 02 and 06: trousers and boots lose nothing (1.141 of Gold either way), a card holds 3.1 to 3.9 GB less.

  blender -b --factory-startup -P core/texcache.py            convert what is missing or out of date, then check the lot

Blender names a .tx after the path of its picture and tells by file dates when to make it again. Here every copy is tied to the sha256 of the picture it was made from (publish/.tx/made_from.json); audit.py holds all of them against the pictures on disk.
Which pictures are read whole, how the others are converted and what is in the cache decide what a pixel looks like: policy_digest() is the fingerprint of all that, and every EXR, the light meter and the bounce proof carry it.
"""
import collections, concurrent.futures as cf, hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest, paths

DIR = f"{paths.PUBLISH}/.tx"
STAMP = f"{DIR}/made_from.json"
MAKETX = ("--command", "maketx", "--cache-dir")                # what Blender is asked for, the folder follows


WHOLE = ("denim_fabric_06_diff_4k.jpg", "denim_fabric_06_disp_4k.exr", "denim_fabric_06_displacement_4k.jpg", "denim_fabric_displacement_4k.jpg",      # the trousers of Shot 02
         "Concrete049_2K-JPG_Color.jpg", "Concrete049_2K-JPG_Displacement.jpg", "gravel_concrete_03_disp_4k.exr", "gravel_concrete_03_diff_4k.jpg",      # paving, blisters, kerb
         "male_casualsuit01_diffuse.png", "male_casualsuit01_normal.png", "brick_wall_04_disp_2k.jpg")      # the cut of the trousers, the broken brick. 300 MB in all


def pictures(whole=False):
    """{absolute path: sha256} of every image a shader of the open file can reach, but for those that must be read whole (or only those)."""
    import bpy
    got = set()
    for t in [d.node_tree for c in (bpy.data.materials, bpy.data.worlds, bpy.data.lights) for d in c if d.node_tree] + list(bpy.data.node_groups):
        for n in t.nodes:
            im = getattr(n, "image", None)
            if im is not None and im.source == "FILE" and im.filepath:
                p = os.path.realpath(bpy.path.abspath(im.filepath, library=im.library))
                if (os.path.basename(p) in WHOLE) == whole:
                    got.add(p)
    with cf.ThreadPoolExecutor(16) as ex:
        return dict(zip(sorted(got), ex.map(manifest.sha, sorted(got))))


def policy_digest():
    """sha256 over what stands between a picture on disk and the texels a shader gets: this file, the list of pictures read whole, the conversion command and, once a cache has been built, what it was made from
    and every copy in it by name and size. Without bpy, so any python may ask."""
    rows = [f"code {manifest.sha(f'{paths.ROOT}/core/texcache.py')}", *(f"whole {n}" for n in sorted(WHOLE)), "maketx " + " ".join(MAKETX)]
    if os.path.exists(STAMP):
        rows += [f"from {os.path.relpath(p, paths.ROOT)} {h}" for p, h in sorted(manifest.load(STAMP).items())]
        rows += [f"copy {f} {os.path.getsize(f'{DIR}/{f}')}" for f in sorted(os.listdir(DIR)) if f.endswith(".tx")]
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def strays():
    """Copies on disk of pictures that are to be read whole: Blender would use them without a word."""
    return sorted(f for f in os.listdir(DIR) if f.endswith(".tx") and f.startswith(tuple(n + "." for n in WHOLE))) if os.path.isdir(DIR) else []


def copies():
    """{file name of a picture: number of .tx made for pictures of that name}"""
    return collections.Counter(f.rsplit(".0-", 1)[0] for f in os.listdir(DIR) if f.endswith(".tx")) if os.path.isdir(DIR) else collections.Counter()


def stale(pics=None):
    """Pictures without an up-to-date copy."""
    pics = pictures() if pics is None else pics
    made, have, want = manifest.load(STAMP), copies(), collections.Counter(os.path.basename(p) for p in pics)
    return [p for p, h in pics.items() if made.get(p) != h or have[os.path.basename(p)] < want[os.path.basename(p)]]


def use(scene):
    """Render `scene` from the copies."""
    import bpy
    bpy.context.preferences.filepaths.texture_cache_directory = DIR
    scene.render.use_texture_cache, scene.render.use_auto_generate_texture_cache = True, False


if __name__ == "__main__":
    import bpy
    from render.assemble import MASTER, open_master
    open_master()
    os.makedirs(DIR, exist_ok=True)
    pics = pictures()
    for f in strays():
        os.remove(f"{DIR}/{f}")
    old = stale(pics)
    if old:
        names = {os.path.basename(p) for p in old}
        for f in os.listdir(DIR):
            if f.endswith(".tx") and f.rsplit(".0-", 1)[0] in names:
                os.remove(f"{DIR}/{f}")
        subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", MASTER, *MAKETX, DIR], check=True, stdout=subprocess.DEVNULL, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""})
        for f in strays():
            os.remove(f"{DIR}/{f}")
        manifest.dump(STAMP, pics)
    left = stale(pics)
    if left:
        raise RuntimeError(f"no fresh .tx for {left[:5]}")
    size = sum(os.path.getsize(f"{DIR}/{f}") for f in os.listdir(DIR)) / 1e9
    print(f"[tx] {len(pics)} pictures, {len(old)} converted, {size:.2f} GB; {len(pictures(True))} read whole", flush=True)
