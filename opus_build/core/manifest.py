"""Provenance: source/asset hashes, atomic JSON updates under fcntl locks."""
import contextlib, fcntl, hashlib, json, os, time
from . import paths

PATH = f"{paths.PUBLISH}/manifest.json"
SHARED_SRC = ["core/world.py", "core/geo.py", "core/nt.py", "core/mats.py", "core/signs_data.py"]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sources(module):
    own = {"materials": [], "assemble": ["render/assemble.py", "core/rig.py"]}.get(module, [f"modules/{module}.py"])
    out = {s: sha(f"{paths.ROOT}/{s}") for s in SHARED_SRC + own}
    out["assets/tex/signs.json"] = sha(f"{paths.TEX}/signs.json")
    return out


@contextlib.contextmanager
def lock(name):
    os.makedirs(paths.PUBLISH, exist_ok=True)
    with open(f"{paths.PUBLISH}/.{name}.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def load():
    return json.load(open(PATH)) if os.path.exists(PATH) else {}


def update(key, value):
    with lock("manifest"):
        d = load()
        d[key] = value
        tmp = f"{PATH}.{os.getpid()}.tmp"
        with open(tmp, "w") as f:
            json.dump(d, f, indent=1, sort_keys=True)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, PATH)


def record(module, path, secs):
    import bpy
    update(module, dict(file=os.path.basename(path), sha256=sha(path), bytes=os.path.getsize(path), seconds=round(secs, 2),
                        blender=bpy.app.version_string, built=time.strftime("%Y-%m-%dT%H:%M:%S"), sources=sources(module)))
