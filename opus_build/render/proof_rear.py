"""Well-lit inspection still of the seafood sign's rear, taken from the published
master.blend: opaque corroded casing, stiffeners and trusses, no lettering or
glow. Neutral work-lights replace the street rig because the wall sits 1.6 m
behind the sign.

  blender -b --factory-startup -P render/proof_rear.py -- OUT.exr

The picture is the eleventh EXR of a round and as accountable as the ten stills: OUT.exr carries the sha256 of its key in every part (core/pass_schema.py), OUT.exr.json the key itself.
"""
import fcntl, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector
from core import manifest, paths, texcache
from core.pass_schema import PASS_SCHEMA_VERSION, frame_key_sha256, stamp_exr_header
from render.assemble import RENDER, open_master, settings
from render.shoot import bears, device, held, valid

SPP, SIZE = 96, (1080, 1920)


def payload(device="GPU"):
    """Everything the pixels of the proof depend on, like frame_payload() in render/shoot.py. Pose, lights and what stays in view are written in this file, so its hash stands for them."""
    return dict(blender=manifest.blender(), master=manifest.sha(f"{paths.PUBLISH}/master.blend"), libraries=manifest.libraries(), code=manifest.code(["render/proof_rear.py", "render/assemble.py", "render/shoot.py"]),
                texcache=texcache.policy_digest(), spp=SPP, size=list(SIZE), device=device, frame=1, adaptive_threshold=RENDER["adaptive_threshold"], shutter=RENDER["shutter"], profile="rear", pass_schema=PASS_SCHEMA_VERSION)


def sweep(out):
    """What a killed run left: its own half-made picture, under the name used now and the one used up to R21 (which the grade would have taken for a picture), and half a sidecar."""
    d, b = os.path.split(os.path.abspath(out))
    stem = glob.escape(b.removesuffix(".exr"))
    for p in (f".{stem}.*.tmp.exr", f"{stem}.exr.*.tmp.exr", f"{stem}.exr.json.*.tmp"):
        for f in glob.glob(p, root_dir=glob.escape(d), include_hidden=True):
            os.remove(f"{d}/{f}")


def rear(s):
    """Nothing but the sign, seen from behind under three work lights."""
    keep = [o for o in s.objects if "SEAFOOD" in o.name]
    place = {o.name: o.matrix_world.copy() for o in keep}
    for c in list(s.collection.children):                    # everything else leaves the view, nothing is rebuilt
        s.collection.children.unlink(c)
    for o in keep:
        s.collection.objects.link(o)
    bpy.context.view_layer.update()
    sg = next(o for o in keep if o.name.startswith("SIGN"))
    m = place[sg.name]
    ctr, n = m.translation, (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    r = Vector((0, 0, 1)).cross(-n)
    cam = s.camera
    cam.animation_data_clear()
    cam.location = ctr - n * 5.2 + r * 1.5 + Vector((0, 0, .7))
    cam.rotation_euler = (ctr - Vector((0, 0, .05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for i, (d, u, e, sz) in enumerate(((-5, -3.5, 420, 2.5), (-4.5, 4, 300, 2.0), (-2.5, 0, 90, 1.2))):
        L = bpy.data.lights.new(f"work_{i}", "AREA")
        L.energy, L.size, L.color = e, sz, (1, .95, .88)
        o = bpy.data.objects.new(f"work_{i}", L)
        s.collection.objects.link(o)
        o.location = ctr + n * d + r * u + Vector((0, 0, 2.4 if i < 2 else -1.6))
        o.rotation_euler = (ctr - o.location).to_track_quat("-Z", "Y").to_euler()


def main(out):
    key = payload("CPU" if os.environ.get("HK_DEVICE") == "CPU" else "GPU")      # the choice device() makes
    number = frame_key_sha256(key)
    sweep(out)
    if manifest.reusable(out, dict(key, frame_key_sha256=number)) and bears(out, number) and valid(out, SIZE):
        print("[skip] proof matches master and code")
        return
    if held():
        raise SystemExit("[shot] the owner has asked for the GPUs back: no sign-rear proof")
    s, _ = open_master()
    rear(s)
    settings(s, SPP, 100)
    s.render.use_stamp = False
    device()
    texcache.use(s)
    s.frame_set(1)
    d, b = os.path.split(os.path.abspath(out))
    tmp = f"{d}/.{b.removesuffix('.exr')}.{os.getpid()}.tmp.exr"      # hidden: the grade takes every proof*.exr it sees
    s.render.filepath = tmp
    try:
        bpy.ops.render.render(write_still=True)
        seal = stamp_exr_header(tmp, number)
        if not valid(tmp, SIZE):
            raise RuntimeError("proof EXR failed validation")
        if os.path.exists(out + ".json"):                     # never leave an old stamp beside a new image
            os.remove(out + ".json")
        os.replace(tmp, out)
        manifest.stamp_frame(out, key, frame_key_sha256=number, exr_sha256=seal["exr_sha256"])
    finally:
        sweep(out)
    print("[shot] proof_seafood_rear")


if __name__ == "__main__":
    target = sys.argv[sys.argv.index("--") + 1]
    with open(f"{os.path.dirname(os.path.abspath(target))}/.{os.path.basename(target).removesuffix('.exr')}.lock", "w") as lk:      # one at a time, so that sweep() never takes a living run's file
        fcntl.flock(lk, fcntl.LOCK_EX)
        main(target)
