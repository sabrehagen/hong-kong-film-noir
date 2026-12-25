"""Stage 1 (Blender): build one or more modules into Zstd .blend libraries.

  blender -b --factory-startup -P render/build.py -- <module>|materials|all
"""
import importlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import mats, paths, manifest

MODULES = ["ground", "home", "interior", "farside", "nearside", "canopy", "vehicles", "stalls", "people", "body", "atmos"]


def wipe():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.images, bpy.data.node_groups,
              bpy.data.cameras, bpy.data.lights, bpy.data.actions, bpy.data.libraries):
        for d in list(c):
            c.remove(d)
    mats._img.clear(); mats._linked.clear()


def build(name):
    t = time.time()
    wipe()
    final = f"{paths.PUBLISH}/{'lib_materials' if name == 'materials' else 'mod_' + name}.blend"
    tmp = final.replace(".blend", f".{os.getpid()}.tmp.blend")
    with manifest.lock(name):
        if name == "materials":
            mats.build_all()
            blocks = set(bpy.data.materials)
        else:
            mats.link_library(f"{paths.PUBLISH}/lib_materials.blend")
            coll = bpy.data.collections.new(name.upper())
            importlib.import_module("modules." + name).build(coll)
            blocks = {coll}
        bpy.data.libraries.write(tmp, blocks, path_remap="RELATIVE_ALL", fake_user=True, compress=True)
        os.replace(tmp, final)
        manifest.record(name, final, time.time() - t)
    print(f"[build] {name}: {os.path.getsize(final) / 1e6:.2f} MB in {time.time() - t:.1f}s", flush=True)


def main(want, force):
    """`all` rebuilds only what its hashed inputs say is out of date."""
    for n in ["materials"] + MODULES if want == ["all"] else want:
        if want == ["all"] and not force and not manifest.stale([n]):
            print(f"[build] {n}: up to date", flush=True)
            continue
        build(n)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    main([a for a in argv if a != "--force"], "--force" in argv)
