"""Provenance: source, artwork, font and asset hashes with atomic JSON updates
under fcntl locks. `stale()` recomputes everything, so any edited input is caught."""
import contextlib, fcntl, hashlib, json, os, re, time
from . import paths
from .vendor import files as vendored

PATH = f"{paths.PUBLISH}/manifest.json"
SHARED_SRC = ["core/paths.py", "core/props.py", "core/world.py", "core/geo.py", "core/nt.py", "core/kit.py", "core/vendor.py", "core/signs_data.py", "render/build.py"]
OWN = {"materials": ["core/mats.py", "core/art.py", "core/art_home.py"], "assemble": ["render/assemble.py", "core/rig.py", "modules/vehicles.py", "modules/taxi.py"],
       "people": ["modules/people.py", "modules/vehicles.py"], "atmos": ["modules/atmos.py", "modules/vehicles.py", "core/plumes.py"], "nearside": ["modules/nearside.py", "modules/farside.py"],
       "canopy": ["modules/canopy.py", "core/rig.py"], "body": ["modules/body.py", "core/gait.py"], "interior": ["modules/interior.py", "modules/home.py"]}
OWN["vehicles"] = ["modules/vehicles.py", "modules/taxi.py", "modules/buses.py", "core/drive.py", "core/heads.py"]
OWN["people"] = ["modules/people.py", "modules/vehicles.py", "modules/taxi.py", "core/cloth.py", "core/heads.py"]
for _m in ("vehicles", "atmos", "people"):
    OWN.setdefault(_m, [f"modules/{_m}.py"])
    OWN[_m] += ["core/drive.py", "core/gait.py"]
OWN["assemble"] += ["core/gait.py", "core/drive.py"]
RENDER_CODE = ["render/shoot.py", "render/assemble.py", "render/meter.py"]       # anything here invalidates EXRs
GRADE_CODE = ["post/grade.py", "post/exposure.json", "core/gait.py", "core/world.py"]          # anything here only means a re-grade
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


def tree(files):
    """One digest over many files (name + content)."""
    h = hashlib.sha256()
    for p in sorted(files):
        h.update(os.path.relpath(p, paths.ROOT).encode() + bytes.fromhex(sha(p)))
    return h.hexdigest()


def code(rel):
    return tree(f"{paths.ROOT}/{r}" for r in rel)


def listing(d, ext):
    return sorted(f"{d}/{f}" for f in os.listdir(d) if f.endswith(ext))


# which vendored folders each stage reads; geometry modules only use the sign stroke maps (.json), never the paint
VENDOR = {"materials": ("ph", "cc0_polyhaven", "cc0_ambientcg", "cc0_grime_v2"), "interior": ("cc0_polyhaven/models",), "stalls": ("cc0_polyhaven/models",), "home": ("cc0_polyhaven/models",),
          "people": ("mpfb",), "vehicles": ("mpfb",), "atmos": ("vdb_steam",)}


def sources(module):
    own = OWN.get(module, [f"modules/{module}.py"])
    out = {s: sha(f"{paths.ROOT}/{s}") for s in SHARED_SRC + own}
    out["assets/tex/*"] = tree(listing(paths.TEX, (".png", ".json") if module == "materials" else (".json",)))
    if module in VENDOR:
        out["assets/vendored"] = tree(p for p in vendored() if os.path.relpath(p, paths.ROOT + "/assets").startswith(VENDOR[module]))
    if module == "people":                                    # simulated ponchos are inputs like any other artwork
        out["assets/cloth/*.npz"] = tree(listing(paths.ROOT + "/assets/cloth", (".npz",))) if os.path.isdir(paths.ROOT + "/assets/cloth") else ""
    if module == "assemble":                                  # the master is only as fresh as what it links
        man = load()
        out["libraries"] = hashlib.sha256("".join(man[m]["sha256"] for m in sorted(man) if "sha256" in man[m] and m != "assemble").encode()).hexdigest()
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


def load(path=PATH):
    return json.load(open(path)) if os.path.exists(path) else {}


def dump(path, d):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1, sort_keys=True)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)


def update(key, value):
    with lock("manifest"):
        d = load()
        d[key] = value
        dump(PATH, d)


def record(module, path, secs, **extra):
    update(module, dict(file=os.path.basename(path), sha256=sha(path), bytes=os.path.getsize(path), seconds=round(secs, 2),
                        blender=blender(), built=time.strftime("%Y-%m-%dT%H:%M:%S"), sources=sources(module), **extra))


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
        if e.get("blender") != blender():
            bad.append((m, "other Blender build"))
        now = sources(m)
        bad += [(m, k) for k in now if e["sources"].get(k) != now[k]]
    return bad


# ---- frames --------------------------------------------------------------------
def blender():
    import bpy
    return f"{bpy.app.version_string} {bpy.app.build_hash.decode()}"


def frame_key(**settings):
    """What an EXR depends on: the exact master, Blender build, render code and settings."""
    return dict(blender=blender(), master=sha(f"{paths.PUBLISH}/master.blend"), code=code(RENDER_CODE), **settings)


def frame_stamp(exr):
    return load(exr + ".json")


def reusable(exr, key):
    """Stamp matches the wanted key AND the pixels on disk are the ones stamped."""
    old = frame_stamp(exr)
    return os.path.exists(exr) and all(old.get(k) == v for k, v in key.items()) and old.get("sha256") == sha(exr)


def leftovers(*dirs):
    """Backup and temporary files that should never survive a run."""
    return sorted(os.path.join(r, f) for d in dirs for r, _, fs in os.walk(d) for f in fs if ".tmp" in f or f.startswith(".ready.") or re.search(r"\.blend\d+$", f))


def stamp_frame(exr, key):
    dump(exr + ".json", dict(key, sha256=sha(exr)))
