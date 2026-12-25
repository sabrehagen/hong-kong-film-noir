"""Provenance: source, artwork and asset hashes with atomic JSON updates under
fcntl locks. `stale()` recomputes everything, so any edited input is caught."""
import contextlib, fcntl, hashlib, json, os, time
from . import paths
from .vendor import files as vendored

PATH = f"{paths.PUBLISH}/manifest.json"
SHARED_SRC = ["core/paths.py", "core/world.py", "core/geo.py", "core/nt.py", "core/kit.py", "core/vendor.py", "core/signs_data.py", "render/build.py"]
OWN = {"materials": ["core/mats.py", "core/art.py"], "artwork": ["core/art.py", "core/signs_data.py"], "assemble": ["render/assemble.py", "core/rig.py", "modules/vehicles.py"],
       "stills": ["render/shoot.py", "render/shoot.sh", "post/grade.py", "render/assemble.py", "core/rig.py"],
       "people": ["modules/people.py", "modules/vehicles.py"], "atmos": ["modules/atmos.py", "modules/vehicles.py"], "nearside": ["modules/nearside.py", "modules/farside.py"]}
_memo = {}


def sha(path):
    st = os.stat(path)
    k = (path, st.st_mtime_ns, st.st_size)
    if k not in _memo:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        _memo[k] = h.hexdigest()
    return _memo[k]


def tree(paths_):
    """One digest over many files (name + content)."""
    h = hashlib.sha256()
    for p in sorted(paths_):
        h.update(os.path.relpath(p, paths.ROOT).encode() + bytes.fromhex(sha(p)))
    return h.hexdigest()


def artwork():
    return sorted(f"{paths.TEX}/{f}" for f in os.listdir(paths.TEX) if f.endswith((".png", ".json")))


def sources(module):
    own = OWN.get(module, [f"modules/{module}.py"])
    out = {s: sha(f"{paths.ROOT}/{s}") for s in SHARED_SRC + own}
    out["assets/tex/*"] = tree(artwork())
    if module in ("materials", "home"):
        out["assets/ph/*"] = tree(vendored())
    return out


@contextlib.contextmanager
def lock(name):
    os.makedirs(paths.PUBLISH, exist_ok=True)
    with open(f"{paths.PUBLISH}/.{name.replace('/', '_')}.lock", "w") as f:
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


def record(module, path, secs, **extra):
    import bpy
    update(module, dict(file=os.path.basename(path), sha256=sha(path), bytes=os.path.getsize(path), seconds=round(secs, 2),
                        blender=bpy.app.version_string, built=time.strftime("%Y-%m-%dT%H:%M:%S"), sources=sources(module), **extra))


def stale(modules):
    """[(module, reason)] for every published file that no longer matches its inputs."""
    man, bad = load(), []
    for m in modules:
        e = man.get(m)
        if e is None:
            bad.append((m, "missing")); continue
        f = f"{paths.PUBLISH}/{e['file']}"
        if not os.path.exists(f) or sha(f) != e["sha256"]:
            bad.append((m, "binary changed"))
        now = sources(m)
        bad += [(m, k) for k in now if e["sources"].get(k) != now[k]]
    return bad
