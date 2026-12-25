"""Vendored read-only inputs: every Poly Haven file the build touches is copied
into assets/ph once, so the published libraries only hold relative paths inside
this tree. Stdlib only; safe to import from Blender or host Python."""
import os, shutil
from . import paths

LOCAL = paths.ROOT + "/assets"
ROOTS = {paths.PH: "ph", paths.CC0_PH: "cc0_polyhaven", paths.CC0_AC: "cc0_ambientcg"}


def local(path):
    """Shared asset path -> path of its vendored copy (created or refreshed atomically)."""
    root = next((r for r in ROOTS if path.startswith(r + "/")), None)
    if root is None:
        return path
    dst = f"{LOCAL}/{ROOTS[root]}{path[len(root):]}"
    a = os.stat(path)
    if not os.path.exists(dst) or os.path.getsize(dst) != a.st_size:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = f"{dst}.{os.getpid()}.tmp"
        shutil.copyfile(path, tmp)
        os.replace(tmp, dst)
    return dst


def files():
    return sorted(os.path.join(r, f) for d in (*ROOTS.values(), "mpfb") for r, _, fs in os.walk(f"{LOCAL}/{d}") for f in fs if not f.endswith(".tmp"))
