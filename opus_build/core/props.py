"""CC0 scanned models as linked meshes: local geometry, shaders from the library."""
import bpy
import numpy as np
from mathutils import Vector
from . import paths
from .fetch import MODELS
from .geo import S, T, inst
from .mats import M

HD = MODELS                                                  # {model: resolution} of the packs core/fetch.py brings in; everything else comes from the shared CC0 folder
ONLY = {"decorative_book_set_01": ("hardcover_01_cover23", "hardcover_01_cover41", "hardcover_01_cover15", "hardcover_01_cover47", "hardcover_01_cover62"), "rollershutter_door": ("rollershutter_door",),
        "fire_hydrant": ("fire_hydrant_aged",), "exterior_aircon_unit": ("rusted_01", "rusted_02")}               # of a pack with dozens of materials only these are taken
_cache = {}


def source(name):
    return f"{paths.ROOT}/assets/cc0_r12/models/{name}/{name}_{HD[name]}.blend" if name in HD else f"{paths.CC0_PH}/models/{name}/{name}_2k.blend"


def wanted(name, mat):
    return name not in ONLY or any(mat.endswith(q) for q in ONLY[name])


def _load(name, only=None):
    key = (name, only)
    if key not in _cache:
        with bpy.data.libraries.load(source(name), link=False) as (src, dst):
            dst.objects, dst.materials = list(src.objects), list(src.materials)
        mats = {m: f"cc_{name}_{n}" for n, m in enumerate(dst.materials) if m is not None and wanted(name, m.name)}

        def world(o):
            k = o.matrix_basis.copy()
            while o.parent:
                k = o.parent.matrix_basis @ o.matrix_parent_inverse @ k
                o = o.parent
            return k
        out = []
        for o in dst.objects:
            if o is not None and o.type == "MESH" and (only is None or any(q in o.name for q in only)):
                if not all(m in mats for m in o.data.materials):
                    continue
                for i, m in enumerate(o.data.materials):
                    o.data.materials[i] = M(mats[m])
                o.data.name = f"cc_{o.name}".replace("ArmChair", "Bergere")
                out.append((o.data, world(o), [Vector(c) for c in o.bound_box]))
        for o in list(dst.objects):
            if o is not None:
                bpy.data.objects.remove(o)
        for m in dst.materials:
            if m is not None:
                bpy.data.materials.remove(m)
        P = np.array([w @ c for _, w, b in out for c in b])
        lo, hi = P.min(0), P.max(0)
        seat = T(-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])      # stands on z=0, centred
        _cache[key] = [(me, seat @ w) for me, w, _ in out], hi - lo
    return _cache[key]


def baked(name, mesh, M_=None, only=None, mat=None):
    """The parts of a model joined into one mesh in its own seat (standing on z = 0, centred), moved by M_; `mat` re-covers it."""
    parts, _ = _load(name, only)
    V, F, UV, mi, slots, n = [], [], [], [], [], 0
    for me, q in parts:
        X = np.array((M_ or T()) @ q)
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        V.append(co.reshape(-1, 3) @ X[:3, :3].T + X[:3, 3])
        F += [[n + i for i in p.vertices] for p in me.polygons]; n += len(me.vertices)
        u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.uv.foreach_get("vector", u); UV.append(u)
        for m in me.materials:
            if (mat or m) not in slots:
                slots.append(mat or m)
        mi += [slots.index(mat or me.materials[p.material_index]) for p in me.polygons]
    out = bpy.data.meshes.new(mesh)
    out.from_pydata(np.concatenate(V).tolist(), [], F)
    out.uv_layers.new(name="UVMap").uv.foreach_set("vector", np.concatenate(UV))
    for m in slots:
        out.materials.append(m)
    out.polygons.foreach_set("material_index", mi); out.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    out.set_sharp_from_angle(angle=.7)
    out.update()
    return out


def prop(name, tag, coll, m, h=None, w=None, only=None):
    """Place a model (or the parts whose names contain one of `only`) at matrix m, scaled to height h or width w."""
    parts, dim = _load(name, only)
    k = h / dim[2] if h else w / dim[0] if w else 1.0
    return [inst(me, f"{tag}_{i}", coll, m @ S(k) @ q) for i, (me, q) in enumerate(parts)]
