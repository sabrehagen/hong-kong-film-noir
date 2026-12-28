"""Stage 1 (Blender): build one or more modules into Zstd .blend libraries.

  blender -b --factory-startup -P render/build.py -- <module>|materials|all
"""
import importlib, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from core import mats, paths, manifest

MODULES = ["ground", "home", "interior", "farside", "nearside", "distance", "canopy", "vehicles", "stalls", "people", "body", "atmos"]


def wipe():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections, bpy.data.images, bpy.data.node_groups,
              bpy.data.cameras, bpy.data.lights, bpy.data.actions, bpy.data.libraries):
        for d in list(c):
            c.remove(d)
    mats._img.clear(); mats._linked.clear()
    if "core.props" in sys.modules:
        sys.modules["core.props"]._cache.clear()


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
        extra = {}
        if name == "materials":
            extra["inputs"] = sorted({os.path.relpath(bpy.path.abspath(i.filepath), paths.ROOT) for i in bpy.data.images if "cc0_r12" in i.filepath and i.users})
            manifest.update("materials", dict(manifest.load().get("materials", {}), inputs=extra["inputs"]))
            count = len(blocks & set(bpy.data.materials))
            if count > 396:                                   # the audit draws the line at 400
                raise RuntimeError(f"{count} materials: prune core/mats.py SPARE before adding more")
        manifest.record(name, final, time.time() - t, **extra)
    print(f"[build] {name}: {os.path.getsize(final) / 1e6:.2f} MB in {time.time() - t:.1f}s", flush=True)


WORKERS = int(os.environ.get("BUILD_WORKERS", 12))
SLOW = ("people", "interior", "ground", "canopy", "vehicles", "home", "body", "farside")               # start the long ones first


def pool(names):
    """One Blender per module, WORKERS at a time. Raises if any of them fails."""
    todo, live, bad = sorted(names, key=lambda n: SLOW.index(n) if n in SLOW else len(SLOW)), {}, []
    while todo or live:
        while todo and len(live) < WORKERS:
            n = todo.pop(0)
            log = tempfile.TemporaryFile("w+")                # a file, not a pipe: a chatty child can never block
            live[n] = log, subprocess.Popen([bpy.app.binary_path, "-t", "16", "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", n],
                                       stdout=log, stderr=subprocess.STDOUT)
        for n, (log, p) in list(live.items()):
            if p.poll() is not None:
                log.seek(0)
                t = log.read()
                print("\n".join(l for l in t.splitlines() if "[build]" in l) if p.returncode == 0 else t, flush=True)
                bad += [n] * (p.returncode != 0)
                del live[n]
        time.sleep(.05)
    if bad:
        raise RuntimeError(f"build failed: {bad}")


def main(want, force):
    """`all` rebuilds only what its hashed inputs say is out of date, materials first, the rest side by side."""
    if want != ["all"]:
        for n in want:
            build(n)
        return
    if force or manifest.stale(["materials"]):
        build("materials")
    dirty = [n for n in MODULES if force or manifest.stale([n])]
    print(f"[build] up to date: {', '.join(n for n in ['materials'] + MODULES if n not in dirty)}", flush=True)
    pool(dirty)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    main([a for a in argv if a != "--force"], "--force" in argv)
