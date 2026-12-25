"""CC0 scanned models as linked meshes: local geometry, shaders from the library."""
import bpy
import numpy as np
from mathutils import Vector
from . import paths
from .geo import S, T, inst
from .mats import M

_cache = {}


def _load(name, only=None):
    key = (name, only)
    if key not in _cache:
        with bpy.data.libraries.load(f"{paths.CC0_PH}/models/{name}/{name}_2k.blend", link=False) as (src, dst):
            dst.objects, dst.materials = list(src.objects), list(src.materials)
        mats = {m: M(f"cc_{name}_{n}") for n, m in enumerate(dst.materials)}

        def world(o):
            k = o.matrix_basis.copy()
            while o.parent:
                k = o.parent.matrix_basis @ o.matrix_parent_inverse @ k
                o = o.parent
            return k
        out = []
        for o in dst.objects:
            if o is not None and o.type == "MESH" and (only is None or any(q in o.name for q in only)):
                for i, m in enumerate(o.data.materials):
                    o.data.materials[i] = mats[m]
                o.data.name = f"cc_{o.name}".replace("ArmChair", "Bergere")
                out.append((o.data, world(o), [Vector(c) for c in o.bound_box]))
        for o in list(dst.objects):
            if o is not None:
                bpy.data.objects.remove(o)
        for m in mats:
            bpy.data.materials.remove(m)
        P = np.array([w @ c for _, w, b in out for c in b])
        lo, hi = P.min(0), P.max(0)
        seat = T(-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])      # stands on z=0, centred
        _cache[key] = [(me, seat @ w) for me, w, _ in out], hi - lo
    return _cache[key]


def prop(name, tag, coll, m, h=None, w=None, only=None):
    """Place a model (or the parts whose names contain one of `only`) at matrix m, scaled to height h or width w."""
    parts, dim = _load(name, only)
    k = h / dim[2] if h else w / dim[0] if w else 1.0
    return [inst(me, f"{tag}_{i}", coll, m @ S(k) @ q) for i, (me, q) in enumerate(parts)]
