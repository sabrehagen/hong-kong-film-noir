"""Tiled, mip-mapped copies (.tx) of every picture the master uses: Cycles then reads from disk only the tiles a frame looks at. Image memory falls by some 85 %,
fine texture by 6 to 9 %: the light meter and the bounce proof use the copies, the stills do not (render/shoot.py).

  blender -b --factory-startup -P core/texcache.py            convert what is missing or out of date, then check the lot

Blender names a .tx after the path of its picture and tells by file dates when to make it again. Here every copy is tied to the sha256 of the picture it was made from (publish/.tx/made_from.json); audit.py holds all of them against the pictures on disk.
"""
import collections, concurrent.futures as cf, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest, paths

DIR = f"{paths.PUBLISH}/.tx"
STAMP = f"{DIR}/made_from.json"


def pictures():
    """{absolute path: sha256} of every image a shader of the open file can reach."""
    import bpy
    got = set()
    for t in [d.node_tree for c in (bpy.data.materials, bpy.data.worlds, bpy.data.lights) for d in c if d.node_tree] + list(bpy.data.node_groups):
        for n in t.nodes:
            im = getattr(n, "image", None)
            if im is not None and im.source == "FILE" and im.filepath:
                got.add(os.path.realpath(bpy.path.abspath(im.filepath, library=im.library)))
    with cf.ThreadPoolExecutor(16) as ex:
        return dict(zip(sorted(got), ex.map(manifest.sha, sorted(got))))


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
    old = stale(pics)
    if old:
        names = {os.path.basename(p) for p in old}
        for f in os.listdir(DIR):
            if f.endswith(".tx") and f.rsplit(".0-", 1)[0] in names:
                os.remove(f"{DIR}/{f}")
        subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", MASTER, "--command", "maketx", "--cache-dir", DIR], check=True, stdout=subprocess.DEVNULL, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""})
        manifest.dump(STAMP, pics)
    left = stale(pics)
    if left:
        raise RuntimeError(f"no fresh .tx for {left[:5]}")
    size = sum(os.path.getsize(f"{DIR}/{f}") for f in os.listdir(DIR)) / 1e9
    print(f"[tx] {len(pics)} pictures, {len(old)} converted, {size:.2f} GB", flush=True)
