"""Vendored read-only inputs: every Poly Haven file the build touches is copied
into assets/ph once, so the published libraries only hold relative paths inside
this tree. Stdlib only; safe to import from Blender or host Python."""
import hashlib, os, shutil
from . import paths

LOCAL = paths.ROOT + "/assets"
ROOTS = {paths.PH: "ph", paths.CC0_PH: "cc0_polyhaven", paths.CC0_AC: "cc0_ambientcg", paths.GRIME: "cc0_grime_v2", paths.VDB: "vdb_steam"}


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
    return sorted(os.path.join(r, f) for d in (*ROOTS.values(), "mpfb") for r, _, fs in os.walk(f"{LOCAL}/{d}") for f in fs if not f.endswith(".tmp"))
