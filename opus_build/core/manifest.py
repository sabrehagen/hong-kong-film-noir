"""Provenance: source, artwork, font and asset hashes with atomic JSON updates
under fcntl locks. `stale()` recomputes everything, so any edited input is caught."""
import ast, contextlib, fcntl, hashlib, json, os, re, time
from . import paths
from .vendor import files as vendored

PATH = f"{paths.PUBLISH}/manifest.json"
SHARED_SRC = ["core/paths.py", "core/props.py", "core/world.py", "core/geo.py", "core/nt.py", "core/kit.py", "core/vendor.py", "core/signs_data.py", "core/assets.lock.json", "render/build.py"]
ROOTS = {"materials": ["core/mats.py", "core/art.py", "core/art_home.py"], "assemble": ["render/assemble.py"]}      # every other stage starts from its own module
PACKAGES = ("core", "modules", "render", "post")
_asts = {}


def imports(rel):
    """Dotted names one source file imports, at any depth, read off its syntax tree (never a pattern match on the text)."""
    p = f"{paths.ROOT}/{rel}"
    if (rel, sha(p)) not in _asts:
        with open(p, "rb") as h:
            t = ast.parse(h.read(), rel)
        pkg, out = os.path.dirname(rel).split("/"), set()
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                out |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                base = pkg[:len(pkg) - n.level + 1] if n.level else []
                b = ".".join([*base, *([n.module] if n.module else [])])
                out |= {b} | {f"{b}.{a.name}" for a in n.names}
        _asts[rel, sha(p)] = out
    return _asts[rel, sha(p)]


def closure(files):
    """Every project source a stage really runs, followed import by import (nested ones included), so an edit to a module
    another one borrows from can never leave the borrower looking up to date. Materials are linked by name, not baked in:
    geometry does not follow core/mats.py."""
    seen, todo = set(), list(files)
    while todo:
        p = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        for n in imports(p):
            q = n.replace(".", "/") + ".py"
            if q.split("/")[0] in PACKAGES and q != "core/mats.py" and os.path.exists(f"{paths.ROOT}/{q}"):
                todo.append(q)
    return sorted(seen)


RENDER_CODE = ["render/shoot.py", "render/assemble.py", "render/meter.py", "core/texcache.py"]       # anything here invalidates EXRs
GRADE_CODE = ["post/grade.py", "post/exposure.json", "core/gait.py", "core/shake.py", "core/world.py"]          # anything here only means a re-grade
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


def metering():
    """Digest of everything that decides what the light meter reads: its own code, the render settings, the device it renders on (device() in render/shoot.py), the texture cache and its policy, and log_mean() itself."""
    from . import texcache
    with open(f"{paths.ROOT}/post/grade.py") as h:
        src = h.read()
    fn = next(ast.get_source_segment(src, n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "log_mean")
    return hashlib.sha256((code(["render/meter.py", "render/meter.sh", "render/assemble.py", "render/shoot.py"]) + texcache.policy_digest() + fn).encode()).hexdigest()


def listing(d, ext):
    return sorted(f"{d}/{f}" for f in os.listdir(d) if f.endswith(ext))


# which vendored folders each stage reads; geometry modules only use the sign stroke maps (.json), never the paint
VENDOR = {"materials": ("ph", "cc0_polyhaven", "cc0_ambientcg", "cc0_grime_v2"), "interior": ("cc0_polyhaven/models",), "stalls": ("cc0_polyhaven/models",), "home": ("cc0_polyhaven/models",),
          "people": ("mpfb",), "vehicles": ("mpfb",), "atmos": ("vdb_steam/sim",)}


MODELS_IN = ("interior", "nearside", "farside", "canopy", "home", "distance", "stalls")      # everything that places a scanned model, or a tenement with scanned air conditioners


def sources(module):
    own = closure(ROOTS.get(module, [f"modules/{module}.py"]))
    out = {s: sha(f"{paths.ROOT}/{s}") for s in sorted({*SHARED_SRC, *own})}
    out["assets/tex/*"] = tree(listing(paths.TEX, (".png", ".json") if module == "materials" else (".json",)))
    if "core/art.py" in own:                                  # the lettering is only as fresh as the type it is set in
        out["assets/fonts/*"] = tree(f"{paths.FONTS}/{x}" for x in sorted(os.listdir(paths.FONTS)))
    if "core/shake.py" in own:                                # tracked camera motion is an input like any other
        out["assets/shake/*"] = tree(listing(paths.ROOT + "/assets/shake", (".json",)))
    if module == "materials":                                 # the 4K maps the last build really read: their bytes, not just the lock's promise of them
        out["assets/cc0_r12"] = tree(p for p in (f"{paths.ROOT}/{q}" for q in load().get("materials", {}).get("inputs", [])) if os.path.exists(p))
    if module in MODELS_IN:
        out["assets/cc0_r12/models"] = tree(os.path.join(r, f) for r, _, fs in os.walk(f"{paths.ROOT}/assets/cc0_r12/models") for f in fs if f.endswith(".blend"))
    if module in ("people", "body"):                          # fitted garments: their meshes and bindings
        from . import garments
        out["assets/cc0_r12/garments"] = tree(p for p in garments.files() if not p.endswith(".png"))
    if module == "ground":
        out["assets/cc0_r12/relief"] = sha(f"{paths.ROOT}/assets/cc0_r12/polyhaven/gravel_concrete_03/gravel_concrete_03_disp_4k.exr")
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


def libraries():
    """One digest over every library the master links, taken from the bytes on disk (not from the memo): the master alone does not change when a library does."""
    man, rows = load(), {}
    for m in sorted(k for k in man if "file" in man[k] and k != "assemble"):
        with open(f"{paths.PUBLISH}/{man[m]['file']}", "rb") as f:
            h = hashlib.file_digest(f, "sha256").hexdigest()
        if h != man[m]["sha256"]:
            raise RuntimeError(f"{man[m]['file']} is not the published build")
        rows[man[m]["file"]] = h
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def scene():
    """The scene as it renders: the master and every library behind it. Whatever is measured or proved on the scene carries this digest."""
    return hashlib.sha256((sha(f"{paths.PUBLISH}/master.blend") + libraries()).encode()).hexdigest()


def frame_key(**settings):
    """What an EXR depends on: the exact master, every library behind it, Blender build, render code, which pictures are read whole and the copies of the rest, settings, and which frame it is."""
    from . import texcache
    return dict(blender=blender(), master=sha(f"{paths.PUBLISH}/master.blend"), libraries=libraries(), code=code(RENDER_CODE), texcache=texcache.policy_digest(), **settings)


def frame_stamp(exr):
    return load(exr + ".json")


def reusable(exr, key):
    """Stamp matches the wanted key AND the pixels on disk are the ones stamped."""
    old = frame_stamp(exr)
    return os.path.exists(exr) and all(old.get(k) == v for k, v in key.items()) and old.get("sha256") == sha(exr)


def leftovers(*dirs):
    """Backup and temporary files that should never survive a run."""
    return sorted(os.path.join(r, f) for d in dirs for r, _, fs in os.walk(d) for f in fs if ".tmp" in f or f.startswith(".ready.") or re.search(r"\.blend\d+$", f))


def stamp_frame(exr, key, **found):
    dump(exr + ".json", dict(key, sha256=sha(exr), **found))
