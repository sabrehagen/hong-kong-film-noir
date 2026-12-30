"""Provenance: source, artwork, font and asset hashes with atomic JSON updates
under fcntl locks. `stale()` recomputes everything, so any edited input is caught, and
`settled()` does it once more after a build, so one edited while it ran is caught too.

  python3 -m core.manifest stage DIR      (in opus_build) a private copy of publish/ beside it, for HK_PUBLISH_DIR
  python3 -m core.manifest promote DIR    the finished one takes the place of what is published, the manifest last
"""
import ast, contextlib, fcntl, hashlib, json, os, re, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
from . import paths
from .vendor import files as vendored

BEGAN = time.time()                                          # render/build.py imports this module before any that builds something: a source written later is not the one that is running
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


def sha(path, fresh=False):
    """sha256 of a file, remembered by its date and size; `fresh` reads the bytes again whatever those say."""
    st = os.stat(path)
    k = (path, st.st_mtime_ns, st.st_size)
    if fresh or k not in _memo:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        _memo[k] = h.hexdigest()
    return _memo[k]


def digest(hashes):
    """One digest over many files, {path: sha256}: name and content."""
    h = hashlib.sha256()
    for p in sorted(hashes):
        h.update(os.path.relpath(p, paths.ROOT).encode() + bytes.fromhex(hashes[p]))
    return h.hexdigest()


def tree(files):
    return digest({p: sha(p) for p in files})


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


def reads(module, maps=None):
    """{row of the manifest: files behind it}: everything that building `module` depends on. `maps`: the 4K scans the build turned out to read (materials), if not those on record."""
    own = closure(ROOTS.get(module, [f"modules/{module}.py"]))
    out = {s: [f"{paths.ROOT}/{s}"] for s in sorted({*SHARED_SRC, *own})}
    out["assets/tex/*"] = listing(paths.TEX, (".png", ".json") if module == "materials" else (".json",))
    if "core/art.py" in own:                                  # the lettering is only as fresh as the type it is set in
        out["assets/fonts/*"] = [f"{paths.FONTS}/{x}" for x in sorted(os.listdir(paths.FONTS))]
    if "core/shake.py" in own:                                # tracked camera motion is an input like any other
        out["assets/shake/*"] = listing(paths.ROOT + "/assets/shake", (".json",))
    if module == "materials":                                 # the 4K maps the last build really read: their bytes, not just the lock's promise of them
        out["assets/cc0_r12"] = [p for p in (f"{paths.ROOT}/{q}" for q in (load().get("materials", {}).get("inputs", []) if maps is None else maps)) if os.path.exists(p)]
    if module in MODELS_IN:
        out["assets/cc0_r12/models"] = [os.path.join(r, f) for r, _, fs in os.walk(f"{paths.ROOT}/assets/cc0_r12/models") for f in fs if f.endswith(".blend")]
    if module in ("people", "body"):                          # fitted garments: their meshes and bindings
        from . import garments
        out["assets/cc0_r12/garments"] = [p for p in garments.files() if not p.endswith(".png")]
    if module == "ground":
        out["assets/cc0_r12/relief"] = [f"{paths.ROOT}/assets/cc0_r12/polyhaven/gravel_concrete_03/gravel_concrete_03_disp_4k.exr"]
    if module in VENDOR:
        out["assets/vendored"] = [p for p in vendored() if os.path.relpath(p, paths.ROOT + "/assets").startswith(VENDOR[module])]
    if module == "people":                                    # simulated ponchos are inputs like any other artwork
        out["assets/cloth/*.npz"] = listing(paths.ROOT + "/assets/cloth", (".npz",)) if os.path.isdir(paths.ROOT + "/assets/cloth") else []
    return out


MADE = ("assets/vendored", "assets/cloth/*.npz")              # rows a build may add to itself: a scan it was the first to ask for, a poncho it was the first to need (and throw away)


def looked(module, maps=None, fresh=False):
    """{row: {file: sha256}} for reads()."""
    rows = reads(module, maps)
    with ThreadPoolExecutor(8) as ex:
        got = {p: ex.submit(sha, p, fresh) for v in rows.values() for p in v}
        return {k: {p: got[p].result() for p in v} for k, v in rows.items()}


def sources(module, seen=None):
    """{row: digest} as it stands in the manifest: a source by its own sha256, every list of files by one digest."""
    out = {k: v.get(f"{paths.ROOT}/{k}") or digest(v) for k, v in (seen or looked(module)).items()}
    if module == "assemble":                                  # the master is only as fresh as what it links
        man = load()
        out["libraries"] = hashlib.sha256("".join(man[m]["sha256"] for m in sorted(man) if "sha256" in man[m] and m != "assemble").encode()).hexdigest()
    return out


def settled(module, before, maps=None):
    """Hash everything `module` was built from once more, from the bytes, and raise if any of it is not what it was when the build began. Returns looked() for the record."""
    after, odd = looked(module, maps, fresh=True), []
    late = lambda p: os.stat(p).st_ctime > BEGAN
    for row in {**before, **after}:
        a, b = before.get(row, {}), after.get(row, {})
        odd += [p for p in b if p in a and a[p] != b[p] or p.endswith(".py") and late(p)]      # a source that was changed and changed back was not the one that ran
        if row not in MADE:
            odd += [p for p in b if p not in a and late(p)]    # new to the list is fine for a scan that has been lying there all along
            odd += [p for p in a if p not in b and not os.path.exists(p)]
    if odd:
        raise RuntimeError(f"{module}: {len(odd)} inputs changed while it was being built, nothing is published: {sorted({os.path.relpath(p, paths.ROOT) for p in odd})[:6]}. Build it again")
    return after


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


def flush(path):
    """The bytes of a file, or the names in a folder, are on the disk."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def install(tmp, final):
    """A finished file takes its place in one go: its bytes are on the disk before its name points at them, and the name is before anything is said about it."""
    flush(tmp)
    os.replace(tmp, final)
    flush(os.path.dirname(os.path.abspath(final)))


def dump(path, d):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1, sort_keys=True)
    install(tmp, path)


def clone(src, dst, want=None, mode=0o664):
    """A copy that shares nothing anybody could write through: blocks lent until one side changes where the disk can do that (FICLONE), else bytes. Its date comes with it (Blender goes by the
    date of a texture copy, core/texcache.py). Read back and held against `want` before it gets its name. Returns its sha256."""
    tmp = f"{dst}.{os.getpid()}.tmp"
    try:
        try:
            with open(src, "rb") as a, open(tmp, "wb") as b:
                fcntl.ioctl(b, 0x40049409, a.fileno())
        except OSError:
            shutil.copyfile(src, tmp)
        got = sha(tmp, fresh=True)
        if got != (want or sha(src, fresh=True)):
            raise RuntimeError(f"{src}: the copy is not what was asked for")
        os.chmod(tmp, mode)
        t = os.stat(src)
        os.utime(tmp, ns=(t.st_atime_ns, t.st_mtime_ns))
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return got


def update(key, value):
    with lock("manifest"):
        d = load()
        d[key] = value
        dump(PATH, d)


def record(module, path, secs, seen=None, **extra):
    """`seen`: what settled() found, so that the inputs on record are the ones that were checked."""
    update(module, dict(file=os.path.basename(path), sha256=sha(path, fresh=True), bytes=os.path.getsize(path), seconds=round(secs, 2),
                        blender=blender(), built=time.strftime("%Y-%m-%dT%H:%M:%S"), sources=sources(module, seen), **extra))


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
    """The sidecar of an EXR: the key it was rendered from, the hash of the file, and what was found out about it (frame_key_sha256: the number in its own header, core/pass_schema.py; the sign-rear proof has a key and
    a number of its own). checks/record.py copies it whole into the manifest."""
    h, twice = sha(exr, fresh=True), {"sha256", *key} & set(found)
    if twice or found.get("exr_sha256", h) != h:
        raise RuntimeError(f"{exr}: {f'{sorted(twice)} said twice' if twice else 'not the file whose header was sealed'}")
    dump(exr + ".json", dict(key, sha256=h, **found))


# ---- generations ---------------------------------------------------------------
def published(d):
    """Everything a build leaves for the next one, by name: libraries and master, the checksums of the last painting, the texture cache."""
    return sorted({e["file"] for e in load(f"{d}/manifest.json").values() if "file" in e} | {f for f in os.listdir(d) if re.fullmatch(r"\.art\w*\.sum", f)} | {f".tx/{f}" for f in (os.listdir(f"{d}/.tx") if os.path.isdir(f"{d}/.tx") else ()) if not f.endswith(".tmp")})


def stage(gen):
    """Start a generation: a new folder beside publish/ (so that //../assets/... in a library means the same in both) with private copies of what is there. Whatever goes wrong in it, publish/ stays as it is."""
    home = paths.CANONICAL_PUBLISH
    if os.path.dirname(gen) != paths.ROOT or not re.fullmatch(r"\.gen_[\w-]+", os.path.basename(gen)):
        raise RuntimeError(f"{gen}: a generation is a folder {paths.ROOT}/.gen_*")
    os.makedirs(f"{gen}/.tx")
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda f: clone(f"{home}/{f}", f"{gen}/{f}"), published(home)))
    base = clone(f"{home}/manifest.json", f"{gen}/manifest.json") if os.path.exists(f"{home}/manifest.json") else None
    dump(f"{gen}/.base.json", dict(manifest=base, began=time.strftime("%Y-%m-%dT%H:%M:%S")))


def promote(gen):
    """Publish a finished generation: every file is what its own manifest says and nobody has published in between; then the files move over, the manifest last. Cut short, the old manifest stands beside new files, stale() sees it, and the
    next run builds again: a mixture is never taken for a scene."""
    home, man = paths.CANONICAL_PUBLISH, load(f"{gen}/manifest.json")
    odd = [e["file"] for e in man.values() if "file" in e and sha(f"{gen}/{e['file']}", fresh=True) != e["sha256"]]
    if odd or not man:
        raise RuntimeError(f"{gen}: {odd or 'no manifest'}: not what was built, nothing is published")
    now = f"{home}/manifest.json"
    if load(f"{gen}/.base.json").get("manifest") != (sha(now, fresh=True) if os.path.exists(now) else None):
        raise RuntimeError(f"{home} has changed since {gen} was started from it, nothing is published")
    os.makedirs(f"{home}/.tx", exist_ok=True)
    keep = published(gen)
    for f in sorted(keep, key=lambda f: f.endswith("made_from.json")):
        install(f"{gen}/{f}", f"{home}/{f}")
    for f in set(published(home)) - set(keep):
        if f.startswith(".tx/"):
            os.remove(f"{home}/{f}")
    install(f"{gen}/manifest.json", now)
    shutil.rmtree(gen)


if __name__ == "__main__":
    dict(stage=stage, promote=promote)[sys.argv[1]](os.path.abspath(sys.argv[2]))
