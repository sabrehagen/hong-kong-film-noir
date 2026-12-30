"""Vendored read-only inputs: every Poly Haven file the build touches is copied
into assets/ph once, so the published libraries only hold relative paths inside
this tree. The tools and the simulations are inputs of the same kind: which Blender is ours, and which
bytes assets/cloth and assets/vdb_steam/sim must hold. Stdlib only; safe to import from Blender or host Python.

  python3 -m core.vendor        (in opus_build) the tools every script of the pipeline starts, one a line: Blender, the Python inside it, the host's Python
"""
import hashlib, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from . import paths

LOCAL = paths.ROOT + "/assets"
ROOTS = {paths.PH: "ph", paths.CC0_PH: "cc0_polyhaven", paths.CC0_AC: "cc0_ambientcg", paths.GRIME: "cc0_grime_v2"}
BLENDER = ("5.3.1", "6dba84d904e6")                            # version and build hash: another build draws other pixels and gives every simulation another name
SIMULATIONS = f"{paths.REPO}/fidelity/simulation_baseline.json"


_fresh = set()                                                # verified against the shared original in this process


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def local(path):
    """Shared asset path -> path of its vendored copy (created or refreshed atomically)."""
    root = next((r for r in ROOTS if path.startswith(r + "/")), None)
    if root is None:
        return path
    dst = f"{LOCAL}/{ROOTS[root]}{path[len(root):]}"
    if dst in _fresh:
        return dst
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(path) or sha(dst) != sha(path):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = f"{dst}.{os.getpid()}.tmp"
        shutil.copyfile(path, tmp)
        os.replace(tmp, dst)
    _fresh.add(dst)
    return dst


def files():
    return sorted(os.path.join(r, f) for d in (*ROOTS.values(), "mpfb", "vdb_steam/sim") for r, _, fs in os.walk(f"{LOCAL}/{d}") for f in fs if not f.endswith(".tmp"))


# ---- simulations ---------------------------------------------------------------
def read_only():
    """HK_SIM_READONLY=1: the simulations are what fidelity/simulation_baseline.json says. Nothing is solved, baked or thrown away."""
    return os.environ.get("HK_SIM_READONLY") == "1"


def sealed(found=(), folder=None):
    """Raise unless `found` (files under assets/), or everything in `folder`, are simulations pinned as in use, byte for byte. A folder must hold all that is pinned in it and nothing else."""
    with open(SIMULATIONS) as f:
        base = json.load(f)
    if base["schema"] != "hk-simulation-baseline/1" or base["root"] != os.path.basename(paths.ROOT):
        raise RuntimeError(f"{SIMULATIONS}: not a baseline this code can read")
    pins, rel = {r["path"]: r for r in base["files"] if r["active"]}, lambda p: os.path.relpath(p, paths.ROOT)
    if folder:
        want = {p for p in pins if os.path.dirname(p) == rel(folder)}
        odd = sorted(want ^ {rel(f"{folder}/{f}") for f in (os.listdir(folder) if os.path.isdir(folder) else ())}) if want else [rel(folder)]
    else:
        want = {rel(p) for p in found}
        odd = sorted(want - set(pins))
    if not odd:
        same = lambda p: os.path.isfile(q := f"{paths.ROOT}/{p}") and os.path.getsize(q) == pins[p]["bytes"] and sha(q) == pins[p]["sha256"]
        with ThreadPoolExecutor(16) as ex:
            odd = [p for p, ok in zip(sorted(want), ex.map(same, sorted(want))) if not ok]
    if odd:
        raise RuntimeError(f"HK_SIM_READONLY=1: missing, changed or not pinned in fidelity/simulation_baseline.json: {odd[:4]} ({len(odd)} in all). Restore the pinned files; a new simulation needs a new baseline")


# ---- tools ---------------------------------------------------------------------
def build(binary):
    """(version, build hash) a Blender says it is, or None if it does not run."""
    try:
        out = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    got = [re.search(p, out, re.M) for p in (r"^Blender (\S+)", r"build hash: (\w+)")]
    return tuple(m and m[1] for m in got)


def blender():
    """The Blender of this project: BLENDER_BIN if that is set, else the first of the known places that holds the pinned build. A named one that is another build is refused, not replaced."""
    named, seen = os.environ.get("BLENDER_BIN"), {}
    for spot in [named] if named else [*(f"{r}/tools/blender/blender" for r in dict.fromkeys((paths.REPO, paths.SHARED, paths._LEGACY))), "blender"]:
        p = shutil.which(spot)
        if p:
            seen[p] = build(p)
            if seen[p] == BLENDER:
                return os.path.abspath(p)
    raise RuntimeError(f"no Blender {' '.join(BLENDER)} ({f'found {seen}' if seen else 'none found'}). Unpack it to tools/blender or set BLENDER_BIN")


def python(binary):
    """The Python that ships with that Blender: the only one with its OpenImageIO, and the only one whose ast.dump() gives the simulations their names."""
    p = os.environ.get("BLENDER_PY") or f"{os.path.dirname(os.path.realpath(binary))}/{BLENDER[0].rsplit('.', 1)[0]}/python/bin/python3.13"
    if not os.access(p, os.X_OK):
        raise RuntimeError(f"no Python at {p}")
    return p


def host():
    """The Python that paints and measures (OpenCV, Pillow)."""
    p = shutil.which(os.environ.get("HOST_PY") or os.path.expanduser("~/media-env/bin/python")) or (None if os.environ.get("HOST_PY") else shutil.which("python3"))
    if not p:
        raise RuntimeError(f"no Python at HOST_PY={os.environ.get('HOST_PY')}")
    return p


if __name__ == "__main__":
    try:
        b = blender()
        print(b, python(b), host(), sep="\n")
    except RuntimeError as e:
        sys.exit(f"[tools] {e}")
