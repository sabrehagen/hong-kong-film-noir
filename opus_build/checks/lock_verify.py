"""Layer 0: the eight owner locks (fidelity/locks.md) as executable, fail-closed predicates. CPU only; writes nothing but --out.

  blender --background opus_build/publish/master.blend --python opus_build/checks/lock_verify.py -- \\
      --pins fidelity/lock_pins.json --stills opus_build/stills/r21 --out /tmp/lock_report.json [--only 1,6] [--self-test]

Every lock is measured again from the open scene, the files on disk and the pixels, then judged against fidelity/lock_pins.json. Nothing of the
project is imported: neither the audit's verdicts nor the builder's own helpers are taken on trust. One evidence record a lock comes back, with
what was observed, what failed and a digest over the record, the pins and this file. A measurement that raises, is missing or is not finite fails its lock.

  --self-test    damages the scene in memory (and copies of files in a temporary folder), one lock at a time: each damage must be caught for its own
                 reason, and the lock must hold again once the damage is taken back.
  --write-pins   seals a new reference. Refuses unless the scene, art_home.py, the paintings and the stills are the sealed generation named in SEAL.

Exit 0: all eight locks hold (and every control was caught). 1: a lock is broken. 2: not certified (locks left out or no --stills). 3: the verifier itself failed.
"""
import argparse, ast, contextlib, glob, hashlib, json, math, os, re, shutil, struct, subprocess, sys, tempfile, time, traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
VERSION = "hk-locks/1"                                         # what is measured and how: pins made by another version are not comparable
LOCKS = ("hero_sign_seafood", "crop8_kitchen_benchtop", "seated_pov_knees", "three_locked_paintings", "no_hands_no_handles_zero_slide", "physical_architecture", "photometric_gates_intact", "static_408_architecture")
SEAL = dict(commit="898faba", round="r21", master_sha256="db9e709e38dea6e48a9f490c03bf0ed9eb82705a949831b5078bda06493db7c5",
            paintings={"home_scroll.png": "e099f2975aca45430768aad34c27e5d42cd99ccd52151029633b96aa1870e906", "home_landscape_nook.png": "adf27ee06d85445578c56f37b8ae7351f647672f56a4058d77cc8b4cc73a63b2",
                       "home_landscape.png": "78fc3e5c6c29fd80265c9600aa1b5faf0aaa274fbc8b0df8b10a7aa947d33e58"},      # as the hill-climbing specification lists them, read off the approved artwork
            art_home_sha256="c16d3f7051c0bb0a7740aeca0bba35df0c834c7074b043167b01e934256d7703")      # core/art_home.py in 898faba

SIGN, RAIN = "SIGN_SEAFOOD_JENEY_LOBSTER", "RAIN_SEAFOOD"
AIR = ("RAIN", "MIST", "STEAM", "SPRAY", "EXHAUST")           # may stand between the eye and the sign, if it really is weather:
WET = re.compile(r"^(rain|spray|splash|mist|steam|exhaust)")   # in the atmosphere collection or on the two signs, and made of nothing but this
FRAMES, FPS = 1800, 30
LOOK, HERO_LOOK = (678, 813), 744                              # both boots stay down; the still taken there
MOVERS = re.compile(r"^(POV$|BODY_|PED_|VENDOR_|UMB|TAXI_|DECKER|MINIBUS|PLATOON_|FARCAR_|SCOOTER_|BEADS_|RAIN_|SPRAY_|MIST_|STEAM_|EXHAUST_|FLAME|L_|BRAKE_)")
STAND = re.compile(r"^(HOME_(?!up_)|HOME_up_wall$|DOOR_|INT_(walls|floors|joinery|foyer_lights|kitchenette)$|GUARDRAIL$|CRATE_|STALL_near_)")      # what #408 is built of, and what stands at its kerb
LEAF = ("DOOR_main_hinge", "DOOR_main", "DOOR_paint", "DOOR_glass")
FLOWN = re.compile(r"HALL_|flown|proxy|set_?piece|bounce_|swap_", re.I)
LIMB = re.compile(r"hand(?!rail)|finger|thumb|palm(?!_leaf)|wrist|forearm|elbow|sleeve|glove|(?<![a-z])arm(?![a-z])", re.I)
GRIP = re.compile(r"handle|knob|lever|latch", re.I)
SKIN = re.compile(r"^(skin|face$|cab_driver_skin$)")
OPS_OK = {"bpy.ops.render.render", "bpy.ops.wm.save_as_mainfile", "bpy.ops.wm.open_mainfile"}
BANNED = {"ShaderNodeLightPath": "light_path", "ShaderNodeAmbientOcclusion": "raytraced_ao"}


# =============================== digests ===============================================================
def sha(path, _memo={}):
    st = os.stat(path)
    k = os.path.realpath(path), st.st_mtime_ns, st.st_size
    if k not in _memo:
        with open(path, "rb") as f:
            _memo[k] = hashlib.file_digest(f, "sha256").hexdigest()
    return _memo[k]


class Digest:
    """SHA-256 over named fields: every name, type, shape and buffer goes in behind its own length, so no two inputs can run into each other."""
    def __init__(self):
        self.h = hashlib.sha256()

    def _b(self, b):
        self.h.update(struct.pack("<Q", len(b))); self.h.update(b)

    def put(self, name, v):
        self._b(name.encode())
        if isinstance(v, np.ndarray):
            v = np.ascontiguousarray(v); v = v.astype(v.dtype.newbyteorder("<"), copy=False)
            self._b(f"array {v.dtype.str} {v.shape}".encode()); self._b(v.tobytes())
        elif isinstance(v, (bool, np.bool_)):
            self._b(b"bool"); self._b(b"1" if v else b"0")
        elif isinstance(v, int):
            self._b(b"int"); self._b(str(v).encode())
        elif isinstance(v, float):
            self._b(b"float"); self._b(struct.pack("<d", v))
        elif isinstance(v, str):
            self._b(b"str"); self._b(v.encode())
        elif v is None:
            self._b(b"none")
        elif isinstance(v, (list, tuple)):
            self._b(f"list {len(v)}".encode())
            for q in v:
                self.put("", q)
        else:
            raise TypeError(f"cannot digest {name}: {type(v)}")
        return self

    def hex(self):
        return self.h.hexdigest()


KIND = {"FLOAT": ("value", 1, np.float32), "INT": ("value", 1, np.int32), "BOOLEAN": ("value", 1, bool), "FLOAT_VECTOR": ("vector", 3, np.float32), "FLOAT2": ("vector", 2, np.float32),
        "FLOAT_COLOR": ("color", 4, np.float32), "BYTE_COLOR": ("color", 4, np.float32), "INT8": ("value", 1, np.int32), "INT32_2D": ("value", 2, np.int32), "INT16_2D": ("value", 2, np.int32),
        "QUATERNION": ("value", 4, np.float32)}


def attribute(a):
    f, n, t = KIND[a.data_type]                                # an attribute of a kind not listed raises: it cannot be vouched for
    v = np.empty(len(a.data) * n, t); a.data.foreach_get(f, v)
    return v


def mesh_digest(me):
    """Everything a mesh is: positions, edges, corners, polygons, every UV layer, sharp flags, material indices and any other attribute, the slots by name, shape keys and custom normals."""
    d = Digest()
    for k in ("vertices", "edges", "polygons", "loops"):
        d.put(k, len(getattr(me, k)))
    for k in ("loop_start", "loop_total"):
        v = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get(k, v); d.put(k, v)
    for a in sorted(me.attributes, key=lambda a: a.name):
        if not a.name.startswith((".select", ".hide", ".uv_select", ".sculpt")):      # what an editor remembers, never what a render sees
            d.put(a.name, f"{a.data_type}/{a.domain}").put(a.name, attribute(a))
    d.put("uv_active", me.uv_layers.active.name if me.uv_layers.active else None).put("uv_render", [u.name for u in me.uv_layers if u.active_render])
    d.put("slots", [m.name if m else None for m in me.materials]).put("custom_normals", bool(me.has_custom_normals))
    for b in (me.shape_keys.key_blocks if me.shape_keys else ()):
        v = np.empty(len(me.vertices) * 3, np.float32); b.data.foreach_get("co", v); d.put(b.name, v)
    return d.hex()


UI = {"rna_type", "location", "location_absolute", "width", "height", "dimensions", "select", "hide", "show_options", "show_preview", "show_texture", "color_tag", "use_custom_color", "label", "parent", "inputs", "outputs",
      "internal_links", "panel_states", "warning_propagation", "node_preview", "is_active", "active_index"}
MAT_FIELDS = ("name", "displacement_method", "surface_render_method", "use_backface_culling", "use_backface_culling_shadow", "use_transparent_shadow", "thickness_mode", "volume_intersection_method", "max_vertex_displacement")


def image_digest(i):
    """What a picture brings to a shader: its bytes on disk and how they are read. Where the file lies does not matter."""
    if i.source != "FILE" or i.packed_file:
        raise ValueError(f"image {i.name}: {i.source}, packed {bool(i.packed_file)}: only files on disk can be vouched for")
    return Digest().put("bytes", sha(image_path(i))).put("space", i.colorspace_settings.name).put("alpha", i.alpha_mode).hex()


def image_path(i):
    return os.path.realpath(bpy.path.abspath(i.filepath, library=i.library))


def rna(d, x, depth=0):
    """All settings of a node (or of a ramp, curve or mapping inside it) in the order of their names."""
    if depth > 5:
        raise ValueError(f"{x}: nested too deep")
    for p in sorted(x.bl_rna.properties, key=lambda p: p.identifier):
        k = p.identifier
        if k in UI or k.startswith("bl_") or (depth == 0 and k in ("color", "type")):
            continue
        v = getattr(x, k)
        if p.type == "POINTER":
            if v is None or not isinstance(v, bpy.types.ID):
                d.put(k, v is not None)
                if v is not None:
                    rna(d, v, depth + 1)
            elif isinstance(v, bpy.types.Image):
                d.put(k, image_digest(v))
            elif isinstance(v, bpy.types.NodeTree):
                d.put(k, tree_digest(v))
            else:
                d.put(k, f"{v.id_type}:{v.name}")
        elif p.type == "COLLECTION":
            v = list(v); d.put(k, len(v))
            for q in v:
                rna(d, q, depth + 1)
        elif p.type == "ENUM" and p.is_enum_flag:
            d.put(k, sorted(v))
        else:
            d.put(k, list(v) if getattr(p, "is_array", False) else v)


def socket(d, s):
    d.put("socket", s.identifier).put("type", s.bl_idname).put("enabled", bool(s.enabled))
    if hasattr(s, "default_value"):
        v = s.default_value
        if isinstance(v, bpy.types.ID):
            v = image_digest(v) if isinstance(v, bpy.types.Image) else f"{v.id_type}:{v.name}"
        d.put("value", list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v)


def tree_digest(t, trail=()):
    """A node tree with all its groups: nodes by name with every setting and socket value, and the links between them."""
    if t in trail:
        raise ValueError(f"{t.name}: node group contains itself")
    d = Digest().put("tree", t.bl_idname)
    for n in sorted(t.nodes, key=lambda n: n.name):
        d.put("node", n.name).put("id", n.bl_idname)
        if n.bl_idname in ("NodeFrame",):
            continue
        rna(d, n)
        for side in (n.inputs, n.outputs):
            d.put("sockets", len(side))
            for s in side:
                socket(d, s)
    d.put("links", sorted("|".join((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier, str(l.is_muted), str(l.is_valid))) for l in t.links))
    return d.hex()


def material_digest(m):
    d = Digest()
    for k in MAT_FIELDS:
        d.put(k, getattr(m, k))
    for k in ("emission_sampling", "use_bump_map_correction", "volume_sampling", "volume_interpolation", "volume_step_rate"):
        d.put("cycles." + k, getattr(m.cycles, k))
    return d.put("tree", tree_digest(m.node_tree) if m.node_tree else None).hex()


# =============================== geometry ==============================================================
def arr(m):
    return np.array(m, np.float64)


def coords(me):
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3).astype(np.float64)


class Mesh:
    """Plain arrays of a mesh."""
    def __init__(self, me):
        n = len(me.polygons)
        self.me, self.co = me, coords(me)
        self.mat, self.start, self.total, self.corner = np.empty(n, np.int32), np.empty(n, np.int32), np.empty(n, np.int32), np.empty(len(me.loops), np.int32)
        me.polygons.foreach_get("material_index", self.mat); me.polygons.foreach_get("loop_start", self.start); me.polygons.foreach_get("loop_total", self.total); me.loops.foreach_get("vertex_index", self.corner)
        self.names = [m.name if m else "" for m in me.materials]

    def of(self, test):
        """Polygons whose material name passes the test."""
        return np.where(np.isin(self.mat, [i for i, n in enumerate(self.names) if test(n)]))[0]

    def loops(self, polys):
        return np.concatenate([np.arange(self.start[p], self.start[p] + self.total[p]) for p in polys]) if len(polys) else np.empty(0, int)

    def faces(self, polys=None):
        return [tuple(int(v) for v in self.corner[self.start[p]:self.start[p] + self.total[p]]) for p in (range(len(self.start)) if polys is None else polys)]

    def uv(self):
        v = np.empty(len(self.me.loops) * 2, np.float32); self.me.uv_layers.active.uv.foreach_get("vector", v)
        return v.reshape(-1, 2)

    def digest(self, polys, uv=False):
        """The polygons of one material alone: their corners in space, in order, and their UVs."""
        l = self.loops(polys)
        d = Digest().put("corners", self.total[polys]).put("co", self.co[self.corner[l]].astype(np.float32))
        return (d.put("uv", self.uv()[l]) if uv else d).hex()


def on_view(layer):
    """Names of the objects that really reach a render: no collection above them is excluded or switched off."""
    out, todo = set(), [layer.layer_collection]
    while todo:
        c = todo.pop()
        if c.exclude or c.collection.hide_render or c.holdout or c.indirect_only:
            continue
        out |= {o.name for o in c.collection.objects}
        todo += c.children
    return out


RAYS = ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow")


def seen(o, shown):
    """An object's visibility as text: '' when nothing hides it."""
    return ",".join([k for k in RAYS if not getattr(o, k)] + [k for k in ("hide_render", "hide_viewport", "is_holdout", "is_shadow_catcher") if getattr(o, k)] + ([] if o.name in shown else ["not in the rendered layer"]))


@contextlib.contextmanager
def bench(objects):
    """A small scene with only these objects: the whole film goes by in a second."""
    s = bpy.data.scenes.new("lock_bench")
    try:
        for o in objects:
            s.collection.objects.link(o)
        yield s
    finally:
        bpy.data.scenes.remove(s)


def played(objects):
    """World matrices of the objects on every frame of the film, evaluated: (frame, object, 4, 4)."""
    out = np.empty((FRAMES, len(objects), 4, 4))
    with bench(objects) as s:
        for f in range(1, FRAMES + 1):
            s.frame_set(f); dg = s.view_layers[0].depsgraph
            for i, o in enumerate(objects):
                out[f - 1, i] = arr(o.evaluated_get(dg).matrix_world)
    return out


def turning(M):
    """Largest turn between neighbouring frames, degrees: (value, object index, frame)."""
    R = M[:, :, :3, :3]; k = np.linalg.norm(R[..., 0], axis=-1)
    a = np.degrees(np.arccos(np.clip((np.einsum("fnij,fnij->fn", R[1:], R[:-1]) / (k[1:] * k[:-1]) - 1) / 2, -1, 1)))
    f, i = np.unravel_index(a.argmax(), a.shape)
    return float(a[f, i]), int(i), int(f) + 2


def fcurves(ad):
    return [fc for l in ad.action.layers for s in l.strips for b in s.channelbags for fc in b.fcurves] if ad and ad.action else []


# =============================== the context ===========================================================
class Ctx:
    """The open scene and the files beside it. Controls point single paths at damaged copies."""
    def __init__(self, stills):
        self.scene, self.stills = bpy.context.scene, os.path.abspath(stills) if stills else None
        self.root, self.tex, self.art_home, self.report_py = ROOT, f"{ROOT}/assets/tex", f"{ROOT}/core/art_home.py", f"{ROOT}/checks/report.py"
        self.gold, self.master = {}, bpy.data.filepath
        self.sign_frames, self.pins = None, None

    def at(self, f):
        self.scene.frame_set(f)
        return bpy.context.evaluated_depsgraph_get()

    def libraries(self):
        return {os.path.basename(p): sha(p) for p in sorted(os.path.realpath(bpy.path.abspath(l.filepath)) for l in bpy.data.libraries)}

    def weather(self):
        """Names that are allowed to be looked through: the atmosphere collection and the drops on the two signs, proved by what they are made of."""
        c = bpy.data.collections.get("ATMOS")
        o_ = [o for o in (c.all_objects if c else ()) if o.name.startswith(AIR)] + [o for o in map(bpy.data.objects.get, (RAIN, "RAIN_gdragon")) if o]
        return {o.name for o in o_ if all(m and WET.match(m.name) for m in getattr(o.data, "materials", ()))}

    def first_hit(self, dg, eye, to, through, over=.05):
        """What a ray from the eye meets first on its way to a point (and a little beyond), weather left out: (object name or None, distance short of the point)."""
        o, d, n = eye.copy(), (to - eye).normalized(), 0
        while n < 200:
            ok, loc, _, _, ob, _ = self.scene.ray_cast(dg, o, d, distance=(to - o).length + over)
            if not ok:
                return None, None
            if ob.name not in through:
                return ob.name, (loc - to).length
            o = loc + d * .003; n += 1
        return "endless weather", None


# =============================== 1 · the hero sign ======================================================
def emitters(m):
    """Nodes of a material that send light out through its surface or volume. Followed back from the output through mixes, reroutes and groups; what is linked counts as lit."""
    if m is None or m.node_tree is None:
        return []
    out = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    if out is None:
        return ["no output"]
    lit = lambda n, k: n.inputs[k].is_linked or (max(n.inputs[k].default_value[:3]) if hasattr(n.inputs[k].default_value, "__len__") else n.inputs[k].default_value) > 0
    todo, done, hot = [(l.from_node, l.from_socket.identifier, ()) for k in ("Surface", "Volume") for l in out.inputs[k].links if not l.is_muted], set(), []
    while todo:
        n, sock, stack = todo.pop()
        if (n, sock, stack) in done:
            continue
        done.add((n, sock, stack)); t = n.bl_idname
        if (t == "ShaderNodeEmission" and lit(n, "Strength") and lit(n, "Color")) or t == "ShaderNodeBackground" or (t in ("ShaderNodeBsdfPrincipled", "ShaderNodeVolumePrincipled") and lit(n, "Emission Strength") and lit(n, "Emission Color")) \
                or (t == "ShaderNodeVolumePrincipled" and lit(n, "Blackbody Intensity")):
            hot.append(f"{m.name}:{n.name}")
        if t == "ShaderNodeGroup":
            for q in n.node_tree.nodes:
                if q.bl_idname == "NodeGroupOutput" and q.is_active_output:
                    todo += [(l.from_node, l.from_socket.identifier, stack + (n,)) for i in q.inputs if i.identifier == sock for l in i.links if not l.is_muted]
        elif t == "NodeGroupInput":
            todo += [(l.from_node, l.from_socket.identifier, stack[:-1]) for i in (stack[-1].inputs if stack else ()) if i.identifier == sock for l in i.links if not l.is_muted]
        else:
            todo += [(l.from_node, l.from_socket.identifier, stack) for i in n.inputs if i.type == "SHADER" or t == "NodeReroute" for l in i.links if not l.is_muted]
    return hot


def decode(path):
    """An 8-bit picture, top row first, exactly as stored: (H, W, channels) uint8."""
    c = oiio.ImageSpec(); c.attribute("oiio:UnassociatedAlpha", 1)
    f = oiio.ImageInput.open(path, c)
    if f is None:
        raise IOError(f"{path}: {oiio.geterror()}")
    try:
        s = f.spec()
        if s.format.basetype != oiio.UINT8:
            raise ValueError(f"{path}: not 8 bits a channel")
        a = f.read_image(0, 0, 0, s.nchannels, oiio.UINT8)
        if a is None or f.geterror():
            raise IOError(f"{path}: does not decode")
        return np.asarray(a).reshape(s.height, s.width, s.nchannels)
    finally:
        f.close()


def rgb_digest(path):
    a = decode(path)
    if a.shape[2] < 3:
        raise ValueError(f"{path}: {a.shape[2]} channels")
    return dict(size=[a.shape[1], a.shape[0]], channels=a.shape[2], rgb8_sha256=hashlib.sha256(a[..., :3].tobytes()).hexdigest(), alpha_sha256=hashlib.sha256(a[..., 3].tobytes()).hexdigest() if a.shape[2] == 4 else None)


def the_picture(m, start):
    """The one image file of a material whose name begins so."""
    p = {image_path(n.image) for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image and os.path.basename(n.image.filepath).startswith(start)}
    if len(p) != 1:
        raise ValueError(f"{m.name}: {len(p)} pictures called {start}*")
    return p.pop()


ENGLISH = (-1.75, 1.75, -.70, -.44)                            # where JENEY LOBSTER SEAFOOD stands on the face (sign metres): x0, x1, y0, y1


def sign_rays(ctx, o, f, half):
    dg = ctx.at(f)
    mw, cam, far = o.matrix_world.copy(), ctx.scene.camera, ctx.weather()
    eye, inv = cam.matrix_world.translation.copy(), cam.matrix_world.inverted()
    fpx = cam.data.lens / cam.data.sensor_width; asp = ctx.scene.render.resolution_x / ctx.scene.render.resolution_y
    px = lambda p: (lambda q: (.5 + q.x / -q.z * fpx, .5 - q.y / -q.z * fpx * asp))(inv @ p)
    cs = [px(mw @ Vector((a * half[0], b * half[1], 0))) for a in (-1, 1) for b in (-1, 1)]
    got = {}
    for k, pts in (("face", [((i / 20 - 1) * (half[0] - .06), (j / 6 - 1) * (half[1] - .06)) for i in range(41) for j in range(13)]), ("english", [(-1.75 + 3.5 * i / 24, y) for i in range(25) for y in (-.64, -.56, -.48)])):
        hits = [ctx.first_hit(dg, eye, mw @ Vector((x, y, .006)), far) for x, y in pts]
        off = [h for h in hits if h[0] != o.name]              # only the sign itself counts: standing close to it is no excuse
        got[k], got[k + "_of"] = len(hits) - len(off), len(hits)
        if off:
            got.setdefault("blocked_by", {})[k] = sorted({str(h[0]) for h in off})
            got[k + "_old_rule"] = len(hits) - len(off) + sum(h[1] is not None and h[1] < .16 for h in off)      # what the audit's 160 mm allowance would have said
    return dict(got, box=[round(v, 4) for v in (min(c[0] for c in cs), max(c[0] for c in cs), min(c[1] for c in cs), max(c[1] for c in cs))])


def observe_sign(ctx):
    signs = sorted({o.name for o in ctx.scene.objects if o.type == "MESH" and ((o.name.startswith("SIGN") and "SEAFOOD" in o.name) or any(m and m.name == "sg_seafood" for m in o.data.materials))})
    out = dict(signs=signs, inputs={})
    if signs != [SIGN]:
        return out
    ctx.at(1)
    o, shown = bpy.data.objects[SIGN], on_view(ctx.scene.view_layers[0])
    M, mw = Mesh(o.data), o.matrix_world.copy()
    up, nrm = (mw.to_3x3() @ Vector((0, 1, 0))).normalized(), (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
    fp = M.of(lambda n: n == "sg_seafood")
    quad = M.co[M.corner[M.loops(fp)]]; uv = M.uv()[M.loops(fp)]
    out.update(matrix=arr(mw).round(7).tolist(), plumb=[abs(up.z - 1), abs(nrm.z)], hidden=seen(o, shown), parent=o.parent.name if o.parent else None, moves=len(fcurves(o.animation_data)) + len(o.constraints) + len(o.modifiers), slots=M.names)
    # the border, and nothing standing up out of the English line
    green = M.of(lambda n: n == "neon_green")
    out["green_border"] = dict(polygons=len(green), sha256=M.digest(green))
    x0, x1, y0, y1 = ENGLISH
    ctr = np.add.reduceat(M.co[M.corner], M.start) / M.total[:, None]
    inband = np.where((ctr[:, 0] > x0) & (ctr[:, 0] < x1) & (ctr[:, 1] > y0) & (ctr[:, 1] < y1) & (ctr[:, 2] > quad[:, 2].max() + 1e-5))[0]
    out["english_relief"] = dict(materials=sorted({M.names[i] for i in M.mat[inband]}), highest_mm=round(float((M.co[M.corner[M.loops(inband)]][:, 2].max() - quad[:, 2].max()) * 1000), 2) if len(inband) else 0.0)
    # the gap: lowest cream pixel of the English line, carried through the face's own UVs, to the crown of the inner green tube under it
    pic = the_picture(bpy.data.materials["sg_seafood"], "sign_seafood")
    a = decode(pic); lum = a[..., :3] @ np.array((.2126, .7152, .0722)) / 255
    row = np.where((lum > .40).sum(1) > 6)[0].max() + 1
    k = np.polyfit(uv[:, 1], quad[:, 1], 1)
    text = float(np.polyval(k, 1 - row / a.shape[0]))
    runs = [M.co[M.corner[M.start[p]:M.start[p] + M.total[p]]] for p in green]
    crown = max(float(q[:, 1].max()) for q in runs if q[:, 1].max() < text + .3 and q[:, 1].max() < y1 and q[:, 0].min() < x1 and q[:, 0].max() > x0)
    out["english_to_tube_gap_mm"] = round((text - crown) * mw.to_scale().y * 1000, 3)
    out["artwork"] = rgb_digest(pic)
    coat = [n.inputs["Coat Weight"] for n in bpy.data.materials["sg_seafood"].node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
    out["wet_enamel"] = bool(coat) and any(c.is_linked or c.default_value > 0 for c in coat)
    r = ctx.scene.objects.get(RAIN)
    out["rain"] = dict(matrix=arr(r.matrix_world).round(7).tolist(), vertices=len(r.data.vertices), hidden=seen(r, shown)) if r else None
    # behind the enamel: every object within the sign's footprint, every polygon whose shader gives light
    inv, back = arr(mw.inverted()), {}
    for q in ctx.scene.objects:
        if q.type != "MESH" or not q.data.materials or not len(q.data.polygons):
            continue
        X = inv @ arr(q.matrix_world)
        b = arr(q.bound_box) @ X[:3, :3].T + X[:3, 3]
        if (b[:, 0].min() > 2.4 or b[:, 0].max() < -2.4 or b[:, 1].min() > 1.1 or b[:, 1].max() < -1.1 or b[:, 2].min() > -.004 or b[:, 2].max() < -.60) or np.ptp(b, axis=0).max() > 14:
            continue
        hot = {m.name: emitters(m) for m in q.data.materials if m}
        if any(hot.values()):
            N = Mesh(q.data); w = N.co @ X[:3, :3].T + X[:3, 3]
            for p in N.of(lambda n: hot.get(n)):
                v = w[N.corner[N.start[p]:N.start[p] + N.total[p]]]
                if v[:, 2].min() < -.0045 and v[:, 2].max() > -.60 and (np.abs(v[:, 0]) < 2.3).any() and (np.abs(v[:, 1]) < 1.0).any():
                    back.setdefault(q.name, set()).update(hot[N.names[N.mat[p]]])
    out["rear_emissive"] = {k_: sorted(v) for k_, v in back.items()}
    g = [q for q in ctx.scene.objects if q.name.startswith("SIGN_gdragon")]
    out["golden_dragon"] = dict(objects=[q.name for q in g])
    if len(g) == 1:
        G = Mesh(g[0].data); f_ = G.co[G.corner[G.loops(G.of(lambda n: n == "sg_gdragon"))]]; lo, hi = f_.min(0), f_.max(0)
        dg = ctx.at(1150); eye, far = ctx.scene.camera.matrix_world.translation.copy(), ctx.weather()
        hits = [ctx.first_hit(dg, eye, g[0].matrix_world @ Vector((lo[0] + (hi[0] - lo[0]) * (.05 + .9 * i / 8), lo[1] + (hi[1] - lo[1]) * (.05 + .9 * j / 4), hi[2] + .004)), far)[0] for i in range(9) for j in range(5)]
        out["golden_dragon"].update(own_mesh=g[0].data != o.data, y=round(g[0].matrix_world.translation.y, 3), artwork=rgb_digest(the_picture(bpy.data.materials["sg_gdragon"], "sign_gdragon")), clear_in_shot05=hits.count(g[0].name), rays=len(hits), hidden=seen(g[0], shown))
    half = (np.ptp(M.co[M.corner[M.loops(M.of(lambda n: n == "steel_case"))]], axis=0) / 2)[:2]
    old = ctx.sign_frames or {}
    out["frames"] = {str(f): old.get(str(f)) or sign_rays(ctx, o, f, half) for f in (470, 540, 906, 1060)}
    out["inputs"][os.path.relpath(pic, REPO)] = sha(pic)
    return out


def judge_sign(o, p, bad):
    if o["signs"] != [SIGN]:
        return bad("sign_count", f"expected exactly {SIGN}, found {o['signs']}")
    if not close(o["matrix"], p["matrix"], 1e-6) or o["parent"] or o["moves"]:
        bad("sign_transform", f"moved, parented or given modifiers: {o['matrix']}, {o['parent']}, {o['moves']}")
    if max(o["plumb"]) > 1e-6 or o["matrix"][1][3] <= p["kerb_far_y"]:
        bad("sign_plumb", o["plumb"])
    if o["hidden"]:
        bad("sign_hidden", o["hidden"])
    if o["slots"] != p["slots"] or o["green_border"] != p["green_border"]:
        bad("green_border", "border tubes or material slots differ from the seal")
    if set(o["english_relief"]["materials"]) - set(p["english_relief"]["materials"]) or o["english_relief"]["highest_mm"] > p["english_relief"]["highest_mm"] + .1:
        bad("raised_english", o["english_relief"])
    if abs(o["english_to_tube_gap_mm"] - p["english_to_tube_gap_mm"]) > p["gap_tolerance_mm"]:
        bad("english_gap", f"{o['english_to_tube_gap_mm']} mm, sealed {p['english_to_tube_gap_mm']} +- {p['gap_tolerance_mm']}")
    if o["artwork"] != p["artwork"]:
        bad("sign_artwork", o["artwork"])
    if not o["wet_enamel"]:
        bad("wet_enamel", "sg_seafood has lost its coat")
    if o["rain"] is None or o["rain"]["hidden"] != p["rain"]["hidden"] or not close(o["rain"]["matrix"], p["rain"]["matrix"], 1e-6) or o["rain"]["vertices"] < p["rain"]["min_vertices"]:
        bad("sign_rain", RAIN + " missing, hidden, moved or thinned out")
    if len(o["rear_emissive"]) > p["rear_emissive_nodes"]:
        bad("rear_emission", o["rear_emissive"])
    g, q = o["golden_dragon"], p["golden_dragon"]
    if len(g["objects"]) != 1 or not g.get("own_mesh") or g["y"] <= p["kerb_far_y"] or g["hidden"] or g["artwork"] != q["artwork"] or g["artwork"]["rgb8_sha256"] == o["artwork"]["rgb8_sha256"] or g["clear_in_shot05"] < q["min_clear_rays"]:
        bad("golden_dragon", g)
    for f in p["frames"]:
        r = o["frames"].get(str(f))
        if r is None:
            bad("sign_rays", "not measured", f); continue
        if (r["face"], r["face_of"]) != (p["face_rays"], p["face_rays"]):
            bad("face_rays", f"{r['face']}/{r['face_of']} {r.get('blocked_by', {}).get('face')}", f)
        if (r["english"], r["english_of"]) != (p["english_rays"], p["english_rays"]):
            bad("english_rays", f"{r['english']}/{r['english_of']} {r.get('blocked_by', {}).get('english')}", f)
        if not (r["box"][0] > 0 and r["box"][1] < 1 and r["box"][2] > 0 and r["box"][3] < 1):
            bad("sign_framing", r["box"], f)


# =============================== 2 · the kitchen bench ==================================================
KITCHEN = "INT_kitchenette"
CROP_BOX, CROP_GRID = (.7682, .5713, .9682, .8306), (20, 12)


def crop_view(ctx):
    """The rays of crop #8 as they left the sealed camera at f355: origin, corner direction, and the steps across and up."""
    ctx.at(355)
    c = ctx.scene.camera; m = c.matrix_world.copy(); _, br, bl, tl = c.data.view_frame(scene=ctx.scene); R = arr(m.to_3x3())
    return dict(eye=arr(m.translation).round(6).tolist(), corner=(R @ arr(bl)).round(8).tolist(), across=(R @ arr(br - bl)).round(8).tolist(), up=(R @ arr(tl - bl)).round(8).tolist())


def first_layer(ctx, view):
    """What stands in the crop, ray by ray: object, material, distance."""
    dg = ctx.at(355)
    eye, b, u, v = (np.array(view[k]) for k in ("eye", "corner", "across", "up"))
    x0, y0, x1, y1 = CROP_BOX; ob_, mt_, ids, mats, far = [], [], [], [], []
    for j in range(CROP_GRID[1]):
        for i in range(CROP_GRID[0]):
            d = Vector(b + u * (x0 + (x1 - x0) * (i + .5) / CROP_GRID[0]) + v * (1 - y0 - (y1 - y0) * (j + .5) / CROP_GRID[1])).normalized()
            ok, loc, _, n, ob, _ = ctx.scene.ray_cast(dg, Vector(eye), d)
            on = ob.name if ok else "nothing"
            me = ob.evaluated_get(dg).data if ok and ob.type == "MESH" else None
            mn = me.materials[me.polygons[n].material_index].name if me and n < len(me.polygons) and len(me.materials) else ""
            for q, l, r in ((on, ob_, ids), (mn, mt_, mats)):
                if q not in l:
                    l.append(q)
                r.append(l.index(q))
            far.append(round((loc - Vector(eye)).length * 1000, 2) if ok else -1.0)
    return dict(objects=ob_, materials=mt_, object=ids, material=mats, distance_mm=far)


def observe_kitchen(ctx):
    o = ctx.scene.objects.get(KITCHEN)
    if o is None or o.type != "MESH":
        return dict(missing=True, inputs={})
    dg, shown = ctx.at(355), on_view(ctx.scene.view_layers[0])
    e = o.evaluated_get(dg)
    view = ctx.pins["locks"][LOCKS[1]]["view"] if ctx.pins else crop_view(ctx)      # always the sealed eye, wherever the camera has gone since
    hit = first_layer(ctx, view)
    mats = [m for m in o.data.materials if m]
    mats += [m for m in (bpy.data.materials.get(n) for n in hit["materials"] if n) if m and m not in mats]      # whatever else the crop shows
    out = dict(matrix=arr(o.matrix_world).round(7).tolist(), hidden=seen(o, shown), counts=[len(getattr(o.data, k)) for k in ("vertices", "edges", "polygons", "loops")],
               transform_sha256=Digest().put("matrix", arr(o.matrix_world).astype(np.float32)).put("parent", o.parent.name if o.parent else None).put("animated", len(fcurves(o.animation_data))).put("constraints", len(o.constraints)).put("color", list(o.color)).hex(),
               modifiers=[m.type for m in o.modifiers], authored_sha256=mesh_digest(o.data), evaluated_sha256=mesh_digest(e.data), materials={m.name: material_digest(m) for m in mats}, view=view, first_layer=hit, blender=blender(), inputs={})
    out["slots_from_mesh"] = all(q.link == "DATA" for q in o.material_slots)
    if ctx.stills:
        out["crop"] = pixel_worker(dict(job="crop", still=f"{ctx.stills}/i02_kitchenette.jpg", box=CROP_BOX, ref=(ctx.pins or {}).get("locks", {}).get(LOCKS[1], {}).get("crop_reference")))
    return out


def judge_kitchen(o, p, bad):
    if o.get("missing"):
        return bad("kitchen_missing", KITCHEN)
    if o["blender"] != p["blender"]:
        bad("toolchain", f"measured with Blender {o['blender']}, sealed with {p['blender']}: evaluated geometry cannot be compared")
    if o["transform_sha256"] != p["transform_sha256"] or o["hidden"] or not o["slots_from_mesh"]:
        bad("kitchen_transform", f"moved, animated or hidden: {o['hidden']}")
    if o["authored_sha256"] != p["authored_sha256"] or o["counts"] != p["counts"] or o["modifiers"]:
        bad("kitchen_authored", f"geometry, UVs, flags or slots changed: {o['counts']}, sealed {p['counts']}")
    if o["evaluated_sha256"] != p["evaluated_sha256"]:
        bad("kitchen_evaluated", "evaluated mesh changed")
    odd = sorted(k for k in set(p["materials"]) | set(o["materials"]) if o["materials"].get(k) != p["materials"].get(k))
    if odd:
        bad("kitchen_material", odd)
    a, b = o["first_layer"], p["first_layer"]
    names = lambda q: [(q["objects"][i], q["materials"][j]) for i, j in zip(q["object"], q["material"])]
    n = sum(x != y or abs(s - t) > .1 for x, y, s, t in zip(names(a), names(b), a["distance_mm"], b["distance_mm"])) + abs(len(a["object"]) - len(b["object"]))
    if n:
        bad("crop_contents", f"{n} of {len(b['object'])} rays into the crop meet something else: {sorted(set(a['objects']) ^ set(b['objects'])) or 'same objects, moved or other materials'}")
    c = o.get("crop")
    if c is None:
        bad.pending("crop pixels need --stills")
    elif c["sealed_max_dE00"] > p["crop_reference"]["max_dE00"] or c["sealed_max_dEV"] > p["crop_reference"]["max_dEV"]:
        bad("crop_pixels", c)


# =============================== 3 · the seated knees ===================================================
def observe_knees(ctx):
    room, out = [], {}
    for o in ctx.scene.objects:
        if o.type == "MESH" and o.name.startswith(("INT_", "HOME_frontage")) and len(o.data.polygons):
            M = Mesh(o.data); X = arr(o.matrix_world); room.append(BVHTree.FromPolygons((M.co @ X[:3, :3].T + X[:3, 3]).tolist(), M.faces()))
    faces = {}
    gx, gy = 192, 108
    for f in (1, 28, 78, 92):
        dg = ctx.at(f)
        c = ctx.scene.camera; m = c.matrix_world.copy(); _, br, bl, tl = c.data.view_frame(scene=ctx.scene); eye, R = m.translation, m.to_3x3()
        legs = []
        for s in "LR":
            e = bpy.data.objects[f"BODY_trouser_{s}"].evaluated_get(dg); X = arr(e.matrix_world)
            faces.setdefault(s, Mesh(e.data).faces())
            legs.append((s, BVHTree.FromPolygons((coords(e.data) @ X[:3, :3].T + X[:3, 3]).tolist(), faces[s])))
        n = dict(L=0, R=0)
        for ix in range(gx):
            for iy in range(gy // 2):                          # lower half of the frame; the grid of the sealed baseline
                d = (R @ (bl + (br - bl) * ((ix + .5) / gx) + (tl - bl) * ((iy + .5) / gy))).normalized()
                hit = min(((q[3], s) for s, t in legs for q in (t.ray_cast(eye, d, 2.5),) if q[0]), default=None)
                if hit and not any(t.ray_cast(eye, d, hit[0])[0] for t in room):
                    n[hit[1]] += 1
        out[str(f)] = {s: round(100 * v / (gx * gy), 2) for s, v in n.items()}
    shown = on_view(ctx.scene.view_layers[0])
    return dict(screen_pct=out, hidden={s: seen(bpy.data.objects[f"BODY_trouser_{s}"], shown) for s in "LR"}, grid=[gx, gy], inputs={})


def judge_knees(o, p, bad):
    if any(o["hidden"].values()) or o["grid"] != p["grid"]:
        bad("knee_hidden", o["hidden"])
    for f, want in p["screen_pct"].items():
        for s in "LR":
            v = o["screen_pct"].get(f, {}).get(s)
            if v is None or not v >= p["floor_pct"]:
                bad("knee_floor", f"{s} {v} %, at least {p['floor_pct']} %", int(f))
            elif abs(v - want[s]) > p["tolerance_pct"]:
                bad("knee_pose", f"{s} {v} %, sealed {want[s]} +- {p['tolerance_pct']} %", int(f))


# =============================== 4 · the paintings ======================================================
PAINTINGS = ("home_scroll.png", "home_landscape_nook.png", "home_landscape.png")


def observe_art(ctx):
    files = {n: rgb_digest(f"{ctx.tex}/{n}") for n in (*PAINTINGS, "home_wallpaper.png")}
    users, hang, stray = {}, {}, []
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.bl_idname == "ShaderNodeTexImage" and n.image and os.path.basename(n.image.filepath) in PAINTINGS:
                b = os.path.basename(n.image.filepath); users.setdefault(b, set()).add(m.name)
                if image_path(n.image) != os.path.realpath(f"{ROOT}/assets/tex/{b}"):
                    stray.append(n.image.filepath)
    shown = on_view(ctx.scene.view_layers[0]); names = set().union(*users.values()) if users else set()
    ctx.at(1)
    for o in ctx.scene.objects:
        if o.type == "MESH":
            for m in {x.name for x in o.data.materials if x and x.name in names}:
                M = Mesh(o.data); p = M.of(lambda n: n == m)
                if len(p):
                    hang[f"{o.name}:{m}"] = dict(polygons=len(p), centre=[round(float(v), 4) for v in (arr(o.matrix_world) @ np.r_[M.co[M.corner[M.loops(p)]].mean(0), 1])[:3]], sha256=M.digest(p, uv=True), hidden=seen(o, shown))
    return dict(art_home_sha256=sha(ctx.art_home), files=files, materials={b: {m: material_digest(bpy.data.materials[m]) for m in sorted(v)} for b, v in sorted(users.items())}, placements=dict(sorted(hang.items())), stray=stray, inputs={"core/art_home.py": sha(ctx.art_home)})


def judge_art(o, p, bad):
    if o["art_home_sha256"] != p["art_home_sha256"]:
        bad("art_home_source", f"core/art_home.py is {o['art_home_sha256'][:16]}, sealed {p['art_home_sha256'][:16]}")
    for n in PAINTINGS:
        if o["files"].get(n) != p["files"][n]:
            bad("painting_pixels", f"{n}: {o['files'].get(n)}")
    if o["stray"] or o["materials"] != p["materials"]:
        bad("painting_material", o["stray"] or "shader or assignment changed")
    for k in sorted(set(o["placements"]) | set(p["placements"])):
        a, b = o["placements"].get(k), p["placements"].get(k)
        if a is None or b is None or a["hidden"] or {q: a[q] for q in ("polygons", "sha256")} != {q: b[q] for q in ("polygons", "sha256")} or not close(a["centre"], b["centre"], 1e-3):
            bad("painting_placement", f"{k}: {'gone' if a is None else 'not in the seal' if b is None else 'moved, hidden or its UVs changed'}")


# =============================== 5 · limbs, hardware, boots =============================================
def lumps(M, polys):
    """Vertex positions of each connected piece of these polygons."""
    f = M.faces(polys); e = np.array([(a, b) for q in f for a, b in zip(q, q[1:])]); lab = np.arange(len(M.co))
    while True:
        lo = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy()
        np.minimum.at(new, e[:, 0], lo); np.minimum.at(new, e[:, 1], lo); new = new[new]
        if (new == lab).all():
            break
        lab = new
    v = np.unique(e)
    return [M.co[v[lab[v] == k]] for k in np.unique(lab[v])]


def observe_limbs(ctx):
    s = ctx.scene; ctx.at(1)
    named = lambda rx: sorted({f"{k}:{x.name}" for k in ("objects", "meshes", "collections", "hair_curves", "node_groups", "materials") for x in getattr(bpy.data, k) if rx.search(x.name)} | {f"groups:{g.name}" for o in s.objects for g in getattr(o, "vertex_groups", ()) if rx.search(g.name)})
    body = sorted((o.name, o.type, (o.data.name if o.data else ""), o.parent.name if o.parent else "") for o in s.objects if o.name.startswith("BODY"))
    skin, hands = {}, None
    for me in {o.data for o in s.objects if o.type == "MESH"}:
        if any(m and SKIN.search(m.name) for m in me.materials):
            M = Mesh(me); p = M.of(SKIN.search)
            if len(p):
                skin[me.name] = round(float(M.co[M.corner[M.loops(p)]][:, 2].min()), 3)
                if me.name == "taxi_crown_body":               # a driver is a head with its neck and two hands on the rim of the wheel, and nothing else of him is bare
                    q = lumps(M, p)
                    head = [v for v in q if .18 < np.ptp(v[:, 2]) < .34 and v[:, 2].min() > 1.10]
                    grip = [v for v in q if (v.min(0) > (.22, -.68, .92)).all() and (v.max(0) < (.62, -.04, 1.24)).all() and len(v) > 60]
                    hands = dict(on_wheel=len(grip), heads=len(head), pieces=len(q))
    cabs = sorted(o.name for o in s.objects if o.type == "MESH" and o.data.name == "taxi_crown_body" and not o.name.startswith("BEADS_"))
    foreign = {}
    for o in s.objects:                                        # the bead carriers hold a second car body that only their node group keeps out of the picture
        if o.name.startswith("BEADS_"):
            md = [m for m in o.modifiers if m.type == "NODES"]
            keep = [m.show_viewport for m in md]
            try:
                for m in md:
                    m.show_viewport = m.show_render
                g = o.evaluated_get(ctx.at(1060)).evaluated_geometry()
                me = g.mesh
                N = Mesh(me) if me is not None and len(me.polygons) else None
                foreign[o.name] = int((~np.isin(N.mat, [i for i, n in enumerate(N.names) if n.startswith("rain")])).sum()) if N else 0
            finally:
                for m, k in zip(md, keep):
                    m.show_viewport = k
    door = {n: mesh_digest(bpy.data.objects[n].data) if n in s.objects and bpy.data.objects[n].data else None for n in LEAF[1:]}
    parts = sorted(o.name for o in s.objects if o.name in LEAF or (o.parent and o.parent.name in (*LEAF, "DOOR_main_jamb")))
    boots = [bpy.data.objects[f"BODY_boot_{k}"] for k in "LR"]
    rigid = [o.name for o in boots if o.modifiers or o.constraints or o.parent or o.data.shape_keys]
    P = played([*boots, s.camera])
    pts = np.array([(0, 0, 0, 1), (0, .30, 0, 1), (.05, .20, 0, 1), (*ANKLE, 1)], float).T      # heel, toe, ball; ankle
    W = np.einsum("fnij,jk->fnki", P[LOOK[0] - 1:LOOK[1], :2, :3], pts[:, :3])
    slide = np.linalg.norm(W - W[:1], axis=-1) * 1000
    f, i, k = np.unravel_index(slide.argmax(), slide.shape)
    ank = (P[HERO_LOOK - 1, :2, :3] @ pts[:, 3]).mean(0)
    limb, grab = named(LIMB), named(GRIP)
    kids = sorted(o.name for o in s.objects if o.parent == s.camera)
    return dict(limb_names=limb, handle_names=grab, camera_children=kids, body=[list(b) for b in body], body_materials=sorted({m.name for o in s.objects if o.name.startswith("BODY") and o.type == "MESH" for m in o.data.materials if m}),
                skin_lowest_z=dict(sorted(skin.items())), driver=hands, cabs=len(cabs), bead_carrier_foreign_faces=foreign, door_parts=parts, door_meshes=door, boots_deformed=rigid,
                boot_slide_mm=float(slide.max()), boot_slide_at=[boots[i].name, ("heel", "toe", "ball")[k], int(f) + LOOK[0]], lookdown_eye_to_ankle_cm=round(float(np.hypot(*(P[HERO_LOOK - 1, 2, :2, 3] - ank[:2]))) * 100, 2), inputs={})


ANKLE = (0.0, .062, 0.0)                                       # in the boot's own frame: the middle of the ankle over the sole


def judge_limbs(o, p, bad):
    limb = [n for n in o["limb_names"] if n not in p["allowed_limb_names"]]
    low = {n: z for n, z in o["skin_lowest_z"].items() if z < p["skin_min_z_m"] and n not in p["seated_figures"]}
    pov = [b for b in o["body"] if b not in p["body"]] + [b for b in p["body"] if b not in o["body"]]
    odd = sorted(set(o["body_materials"]) - set(p["body_materials"]))
    o["forbidden_limb_frames"] = FRAMES if limb or low or pov or odd or o["camera_children"] else 0      # nothing in the street is keyed in or out: what exists is there on every frame
    if o["forbidden_limb_frames"] != p["forbidden_limb_frames"]:
        bad("forbidden_limb", limb or low or pov or odd or o["camera_children"])
    grab = [n for n in o["handle_names"] if n not in p["allowed_handle_names"]]
    fit = o["door_parts"] != p["door_parts"] or o["door_meshes"] != p["door_meshes"]
    o["handle_frames"] = FRAMES if grab or fit else 0
    if grab:
        bad("handle", grab)
    if fit:
        bad("door_fingerprint", f"the leaf, its paint or its glass is not the sealed mesh: {[k for k in p['door_meshes'] if o['door_meshes'].get(k) != p['door_meshes'][k]] or o['door_parts']}")
    if o["driver"] != p["driver"] or o["cabs"] < p["min_cabs"]:
        bad("driver_hands", f"{o['driver']} on {o['cabs']} cabs, sealed {p['driver']}")
    if o["bead_carrier_foreign_faces"] != p["bead_carrier_foreign_faces"]:
        bad("bead_carrier", o["bead_carrier_foreign_faces"])
    if o["boots_deformed"] or not o["boot_slide_mm"] < p["max_boot_slide_mm"]:
        bad("boot_slide", f"{o['boot_slide_mm']:.4f} mm (less than {p['max_boot_slide_mm']} mm allowed) {o['boot_slide_at']} {o['boots_deformed']}")
    lo, hi = p["lookdown_eye_to_ankle_cm"]
    if not lo <= o["lookdown_eye_to_ankle_cm"] <= hi:
        bad("lookdown_eye", o["lookdown_eye_to_ankle_cm"], HERO_LOOK)


# =============================== 6 · physical light and architecture ====================================
def every_id():
    """All data-blocks of the file, whatever their type, each once: shape keys, grease pencil, scenes, cameras, anything."""
    out = {}
    for k in dir(bpy.data):
        c = getattr(bpy.data, k)
        if isinstance(c, bpy.types.bpy_prop_collection):
            for x in c:
                if isinstance(x, bpy.types.ID):
                    out[x.as_pointer()] = x
    return list(out.values())


def trees_of(x):
    """Node trees a data-block carries inside itself, and those its modifiers and compositor effects use."""
    out = [t for t in (getattr(x, k, None) for k in ("node_tree",)) if t]
    out += [m.node_group for m in getattr(x, "modifiers", ()) if getattr(m, "node_group", None)] if isinstance(x, bpy.types.Object) else []
    out += [e.node_group for e in getattr(x, "compositor_effects", ()) if e.node_group]
    return out + ([x] if isinstance(x, bpy.types.NodeTree) else [])


def walk(t, path=(), trail=()):
    """(path, node) of every node of a tree and of the groups inside it, to any depth."""
    if t.as_pointer() in trail:
        return
    for n in t.nodes:
        yield (*path, n.name), n
        g = getattr(n, "node_tree", None)
        if g is not None:
            yield from walk(g, (*path, f"{n.name}<{g.name}>"), (*trail, t.as_pointer()))


def drivers(ids):
    out = []
    for x in ids:
        for y in (x, *trees_of(x)):
            a = getattr(y, "animation_data", None)
            if a:
                out += [f"{y.id_type}:{y.name}.{d.data_path}" for d in a.drivers]
    return sorted(set(out))


def operator_calls(root):
    """bpy.ops calls in the project's sources, read off the syntax tree, aliases and getattr included."""
    out = []
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in ("assets", "publish", "stills", "__pycache__") and not d.startswith(".")]
        for f in sorted(fs):
            if not f.endswith(".py"):
                continue
            p = f"{r}/{f}"
            with open(p, "rb") as h:
                t = ast.parse(h.read(), p)
            names = {"bpy": "bpy"}
            for n in ast.walk(t):
                if isinstance(n, ast.Import):
                    names.update({a.asname: a.name for a in n.names if a.asname and a.name.split(".")[0] == "bpy"})
                elif isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "bpy":
                    names.update({a.asname or a.name: f"{n.module}.{a.name}" for a in n.names})

            def full(n):
                if isinstance(n, ast.Name):
                    return names.get(n.id)
                b = full(n.value) if isinstance(n, ast.Attribute) else None
                return f"{b}.{n.attr}" if b else None
            for n in ast.walk(t):                              # `o = bpy.ops` and the like
                if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and (full(n.value) or "").startswith("bpy.ops"):
                    names[n.targets[0].id] = full(n.value)
            for n in ast.walk(t):
                q = full(n.func) if isinstance(n, ast.Call) else None
                if q and q.startswith("bpy.ops") and q not in OPS_OK:
                    out.append(f"{os.path.relpath(p, root)}:{n.lineno} {q}")
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr" and len(n.args) > 1 and (full(n.args[0]) or "").startswith("bpy") and not (isinstance(n.args[1], ast.Constant) and n.args[1].value != "ops") and full(n.args[0]) != "bpy.data" and "checks/" not in p:
                    out.append(f"{os.path.relpath(p, root)}:{n.lineno} getattr({full(n.args[0])}, ...)")
    return out


def pedal(v, law):
    """0..1 a frame: how hard a vehicle brakes, worked out from its measured speed alone."""
    dec = -np.convolve(np.pad(np.gradient(v) * FPS, 2, "edge"), np.ones(5) / 5, "valid")
    p, on, held = np.clip((dec - law["onset"]) / law["span"], 0, 1), np.empty(len(v)), 0.0
    for i in range(len(v)):
        held = 1.0 if p[i] > .5 or v[i] < law["stand"] else held if v[i] < law["creep"] and dec[i] > -.20 else 0.0
        on[i] = max(p[i], held)
    out = on.copy()
    for i in range(1, len(v)):
        out[i] = out[i - 1] + (on[i] - out[i - 1]) * (law["rise"] if on[i] > out[i - 1] else law["fall"])
    return out


LAW = dict(onset=.28, span=.45, stand=.34, creep=.55, rise=.62, fall=.34, ratio=15 / 4.5)
RUNNING = dict(TAXI_LD7281=4.2, TAXI_TX4=4.2, TAXI_TX7=4.2, MINIBUS=2.1, DECKER=2.4)      # watts of a tail lamp when nobody brakes


def brake_lamps(ctx):
    """Every BRAKE_ lamp against the deceleration of the vehicle it hangs on: largest error, share of the running power."""
    lamps = sorted((o for o in ctx.scene.objects if o.name.startswith("BRAKE_") and o.type == "LIGHT"), key=lambda o: o.name)
    cars = sorted({o.parent for o in lamps if o.parent}, key=lambda o: o.name)
    P = played(cars); out, odd = {}, [o.name for o in lamps if not o.parent or o.parent.name not in RUNNING]
    for i, c in enumerate(cars):
        fwd = P[:, i, :3, 0] / np.linalg.norm(P[:, i, :3, 0], axis=1)[:, None]
        want = pedal(np.abs(np.einsum("fi,fi->f", np.gradient(P[:, i, :3, 3], axis=0) * FPS, fwd)), LAW)
        for o in lamps:
            if o.parent == c and c.name in RUNNING:
                fc = fcurves(o.data.animation_data)
                if o.animation_data or len(fc) != 1 or fc[0].data_path != "energy":
                    odd.append(o.name); continue
                E = RUNNING[c.name] * (1 + (LAW["ratio"] - 1) * want)
                out[o.name] = round(float(np.abs(np.array([fc[0].evaluate(f) for f in range(1, FRAMES + 1)]) - E).max() / RUNNING[c.name]), 4)
    return out, sorted(set(odd))


def walkers(ctx):
    """Largest turn a frame of a pedestrian's leg about the hip, degrees: the stride poses are shape keys, blended as they are keyed."""
    worst = (0.0, "", 0)
    for me in {o.data for o in ctx.scene.objects if o.type == "MESH" and o.data.shape_keys}:
        M = Mesh(me); sk = me.shape_keys; kb = list(sk.key_blocks)
        X = []
        for b in kb:
            v = np.empty(len(me.vertices) * 3, np.float32); b.data.foreach_get("co", v); X.append(v.reshape(-1, 3))
        shoe = np.unique(M.corner[M.loops(M.of(lambda n: n.startswith("shoe")))]); side = X[0][shoe, 1] > 0
        fc = {c.data_path: c for c in fcurves(sk.animation_data)}
        w = np.array([[fc[f'key_blocks["{b.name}"].value'].evaluate(f) if f'key_blocks["{b.name}"].value' in fc else b.value for b in kb[1:]] for f in range(1, FRAMES + 1)])
        if not len(shoe) or not len(fc):
            raise ValueError(f"{me.name}: no shoes or no stride to measure")
        for s in (True, False):
            q = np.array([x[shoe[side == s]].mean(0) for x in X], float)      # the shoe, pose by pose
            c = q[0] + w @ (q[1:] - q[0]); a = np.degrees(np.arctan2(c[:, 0], .93 - c[:, 2])); d = np.abs(np.diff(a))
            worst = max(worst, (round(float(d.max()), 2), me.name, int(d.argmax()) + 2))
    return worst


def observe_physical(ctx):
    s, ids = ctx.scene, every_id(); ctx.at(1)
    lights = [o for o in s.objects if o.type == "LIGHT"]
    banned, met = {v: set() for v in BANNED.values()}, 0
    for x in ids:
        for t in trees_of(x):
            for path, n in walk(t, (f"{x.id_type}:{x.name}",)):
                met += 1
                if n.bl_idname in BANNED:
                    banned[BANNED[n.bl_idname]].add("/".join(path))
    legs = [bpy.data.objects[f"BODY_{p}_{k}"] for p in ("thigh", "shin", "boot") for k in "LR"]
    turn, i, f = turning(played(legs)); lamps, odd = brake_lamps(ctx); ped = walkers(ctx)
    return dict(materials=len(bpy.data.materials), lights=len(lights), diffuse_only_lights=sorted(o.name for o in lights if not o.visible_glossy), data_blocks=len(ids), nodes_visited=met, missing_data=sorted(x.name for x in ids if x.is_missing),
                animated_lights=sorted(o.name for o in lights if not o.name.startswith("BRAKE_") and any(d and (d.action or len(d.nla_tracks) or len(d.drivers)) for d in (o.animation_data, o.data.animation_data, o.data.node_tree.animation_data if o.data.node_tree else None))),
                glossy_only=sorted(o.name for o in s.objects if o.type in ("LIGHT", "MESH") and o.visible_glossy and not o.visible_camera and not o.visible_diffuse), light_path=sorted(banned["light_path"]), raytraced_ao=sorted(banned["raytraced_ao"]),
                drivers=drivers(ids), compositor=sum(len(q.compositor_effects) for q in bpy.data.scenes), operator_calls=operator_calls(ctx.root), brake_error=lamps, brake_odd=odd,
                max_leg_swing_deg_per_frame=round(turn, 2), max_leg_swing_at=[legs[i].name, f], max_pedestrian_leg_deg_per_frame=ped[0], max_pedestrian_leg_at=list(ped[1:]), inputs={})


def judge_physical(o, p, bad):
    if not 0 < o["materials"] <= p["max_materials"]:
        bad("materials", f"{o['materials']}, at most {p['max_materials']} (hard cap {p['hard_cap_materials']})")
    if len(o["diffuse_only_lights"]) > p["max_diffuse_only_lights"]:
        bad("diffuse_only", o["diffuse_only_lights"])
    for k, c in (("animated_lights", "animated_light"), ("light_path", "light_path"), ("raytraced_ao", "raytraced_ao"), ("drivers", "driver"), ("glossy_only", "glossy_strip"), ("operator_calls", "operator_edit"), ("missing_data", "missing_data")):
        if len(o[k]) > p[k]:
            bad(c, o[k][:6])
    if o["compositor"] > p["compositor"]:
        bad("compositor", "effects in the compositor: halation and grain belong to post/grade.py")
    if o["brake_odd"] or sorted(o["brake_error"]) != p["brake_lamps"] or max(o["brake_error"].values()) > p["max_brake_error"]:
        bad("brake_law", o["brake_odd"] or {k: v for k, v in o["brake_error"].items() if v > p["max_brake_error"]} or sorted(o["brake_error"]))
    if o["nodes_visited"] < p["min_nodes_visited"]:
        bad("graph_walk", f"only {o['nodes_visited']} nodes seen")
    if not 0 < o["max_leg_swing_deg_per_frame"] <= p["max_leg_swing_deg_per_frame"]:
        bad("leg_swing", f"{o['max_leg_swing_deg_per_frame']} deg", o["max_leg_swing_at"][1])
    if not 0 < o["max_pedestrian_leg_deg_per_frame"] <= p["max_leg_swing_deg_per_frame"]:
        bad("pedestrian_gait", f"{o['max_pedestrian_leg_deg_per_frame']} deg {o['max_pedestrian_leg_at']}")


# =============================== 7 · the photometric gates ==============================================
SEMANTICS = ("W", "H", "ROAD", "ROAD_BAND", "ROAD_ONLY", "GLITTER", "ROAD_SHOTS", "PANE", "PANE_I03", "SIGN")
STILLS = {540: "f0540_dev", 744: "f0744_dev", 906: "f0906_dev", 1060: "f1060_dev", 1150: "f1150_dev", 1260: "f1260_dev", 78: "i01_living", 355: "i02_kitchenette", 420: "i03_hallway", 470: "i04_threshold"}
GOLD = {540: "hk_v2/01_*", 744: "hk_v2/02_*", 906: "hk_v2/03_*", 1060: "hk_v2/04_*", 1150: "hk_v2/05_*", 1260: "hk_v2/06_*", 78: "hk_interior_v1/01_*", 355: "hk_interior_v1/02_*", 420: "hk_interior_v1/03_*", 470: "hk_interior_v1/04_*"}


def plain(v):
    return {str(k): plain(q) for k, q in v.items()} if isinstance(v, dict) else [plain(q) for q in v] if isinstance(v, (tuple, list)) else v


def gates_in_source(path):
    """Windows and bounds as checks/report.py states them, read off its syntax tree, never run: (constants, {gate: [low, high]}, names built per road shot)."""
    with open(path, "rb") as f:
        t = ast.parse(f.read(), path)
    const, gates, built = {}, {}, []
    value = lambda n: eval(compile(ast.Expression(n), path, "eval"), {"__builtins__": {}}, dict(const))      # literals, the constants above them, and arithmetic
    for n in t.body:
        if isinstance(n, ast.Assign):
            for tg in n.targets:
                pairs = list(zip(tg.elts, n.value.elts)) if isinstance(tg, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(tg.elts) == len(n.value.elts) else [(tg, n.value)]
                for a, v in pairs:
                    if isinstance(a, ast.Name) and a.id in SEMANTICS:
                        if a.id in const:
                            raise ValueError(f"{a.id} is set twice")
                        const[a.id] = value(v)
    for n in ast.walk(t):
        if isinstance(n, ast.Assign):
            for tg in n.targets:
                for a, v in (list(zip(tg.elts, n.value.elts)) if isinstance(tg, ast.Tuple) and isinstance(n.value, ast.Tuple) else [(tg, n.value)]):
                    if isinstance(a, ast.Subscript) and isinstance(a.value, ast.Name) and a.value.id == "G":
                        if isinstance(a.slice, ast.Constant):
                            if a.slice.value in gates:
                                raise ValueError(f"gate {a.slice.value} is set twice")
                            gates[a.slice.value] = [float(value(q)) for q in v.elts[1:]]
                        else:
                            built.append(ast.unparse(a.slice))
    return plain(const), gates, sorted(built)


def read_exr(path):
    f = oiio.ImageInput.open(path)
    if f is None:
        raise IOError(f"{path}: {oiio.geterror()}")
    out, n = dict(parts=0, finite=True, sizes=set()), 0
    try:
        while f.seek_subimage(n, 0):
            sp = f.spec(); a = f.read_image(n, 0, 0, sp.nchannels, oiio.FLOAT); n += 1
            if a is None or f.geterror():
                raise IOError(f"{path}: part {n} does not decode")
            out["sizes"].add((sp.width, sp.height))
            names = [c.split(".", 1)[-1] for c in sp.channelnames]
            out["finite"] &= bool(np.isfinite(a).all())
            if "Combined.R" in names:
                a = a.reshape(sp.height, sp.width, sp.nchannels)[..., :3]; out["lit"] = round(float((a.max(2) > 1e-4).mean()), 3); out["mean"] = round(float(a.mean()), 5)
            if "Depth.Z" in names:
                out["depth_min"], out["near_share"] = round(float(a.min()), 3), round(float((a < 1e3).mean()), 4)
    finally:
        f.close()
    return dict(out, parts=n, sizes=sorted(map(list, out["sizes"])))


def exr_evidence(d, frames, _memo={}):
    def one(name):
        p = f"{d}/exr/{name}.exr"
        try:
            k = os.path.realpath(p), sha(p)
            if k not in _memo:
                _memo[k] = read_exr(p)
            with open(p + ".json") as f:
                st = json.load(f)
            return name, dict(_memo[k], sha256=sha(p), stamp={q: st.get(q) for q in ("sha256", "master", "libraries", "spp", "size", "frame", "blender")})
        except (OSError, ValueError) as e:
            return name, dict(error=f"{type(e).__name__}: {e}")
    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, frames))


def pixel_worker(job):
    """Pixels are measured by host python (cv2), by this same file: Blender's own python has no OpenCV. No answer is a failure."""
    cand = [os.environ.get("HOST_PY"), os.path.expanduser("~/media-env/bin/python"), shutil.which("python3")]
    py = next((p for p in cand if p and os.access(p, os.X_OK)), None)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")} | {"PYTHONDONTWRITEBYTECODE": "1", "CUDA_VISIBLE_DEVICES": ""}
    r = subprocess.run([py, os.path.abspath(__file__), "--pixel-worker"], input=json.dumps(job), capture_output=True, text=True, env=env, timeout=600)
    if r.returncode:
        raise RuntimeError("pixel worker: " + (r.stderr.strip().split("\n") or ["?"])[-1])
    return json.loads(r.stdout)


def observe_photometric(ctx):
    const, gates, built = gates_in_source(ctx.report_py)
    out = dict(source=dict(constants=const, gates=gates, built=built), inputs={"checks/report.py": sha(ctx.report_py)})
    if not ctx.stills:
        return out
    with open(f"{ctx.stills}/photometrics.json") as f:
        ph = json.load(f)
    out["reported"] = {k: [v["value"], v["low"], v["high"]] for k, v in ph["gates"].items()}
    gold = {str(f): ctx.gold.get(f) or (sorted(glob.glob(f"{REPO}/docs/references/{g}.png")) or [None])[0] for f, g in GOLD.items()}
    out["gold_sha256"] = {f: sha(p) if p else None for f, p in gold.items()}
    out["measured"] = pixel_worker(dict(job="gates", stills=ctx.stills, names={str(k): v for k, v in STILLS.items()}, gold=gold, semantics=ctx.pins["locks"][LOCKS[6]]["semantics"] if ctx.pins else const))
    out["exr"] = exr_evidence(ctx.stills, [f"f{f:04d}" for f in STILLS] + ["proof_seafood_rear"])
    out["master_sha256"], out["libraries_digest"] = sha(ctx.master), hashlib.sha256(json.dumps(ctx.libraries(), sort_keys=True).encode()).hexdigest()
    mf = f"{os.path.dirname(ctx.master)}/manifest.json"
    rec = {}
    if os.path.exists(mf):
        with open(mf) as f:
            rec = json.load(f).get("stills/" + os.path.basename(os.path.realpath(ctx.stills)), {})
    out["unrecorded"] = sorted(n for n in [f"{v}.jpg" for v in STILLS.values()] + ["proof_seafood_rear.jpg"] if not os.path.exists(f"{ctx.stills}/{n}") or rec.get("files", {}).get(n) != sha(f"{ctx.stills}/{n}"))
    out["inputs"].update({os.path.basename(p): sha(p) for p in [f"{ctx.stills}/photometrics.json"]})
    return out


def judge_photometric(o, p, bad):
    s, want = o["source"], p["gates"]
    if s["constants"] != p["semantics"]:
        bad("gate_semantics", {k: s["constants"].get(k) for k in p["semantics"] if s["constants"].get(k) != p["semantics"][k]})
    if s["gates"] != p["source_gates"] or s["built"] != p["source_built"]:
        bad("gate_bounds_source", {k: s["gates"].get(k, "gone") for k in set(p["source_gates"]) | set(s["gates"]) if s["gates"].get(k) != p["source_gates"].get(k)} or s["built"])
    if "reported" not in o:
        return bad.pending("gates, masks and the 11 EXRs need --stills")
    r, m = o["reported"], o["measured"]
    if len(want) != 24 or set(r) != set(want) or set(m["gates"]) != set(want):
        bad("gate_names", sorted(set(r) ^ set(want)) or sorted(set(m["gates"]) ^ set(want)))
    for f, h in p["gold_sha256"].items():
        if o["gold_sha256"].get(f) != h:
            bad("gold_digest", f"Gold for f{f} is not the sealed reference", int(f))
    for k, (lo, hi) in want.items():
        rv, mv = r.get(k), m["gates"].get(k)
        if rv is None or mv is None:
            continue
        if rv[1:] != [lo, hi] or mv[1:] != [lo, hi]:
            bad("gate_bounds", f"{k}: reported {rv[1:]}, measured {mv[1:]}, sealed {[lo, hi]}")
        if not (isinstance(rv[0], (int, float)) and math.isfinite(rv[0]) and abs(rv[0] - mv[0]) <= 1e-6):
            bad("gate_value", f"{k}: reported {rv[0]}, the pixels say {mv[0]}")
        if not lo <= mv[0] <= hi:
            bad("gate_missed", f"{k}: {mv[0]} outside [{lo}, {hi}]")
    for f, c in p["road_mask_share"].items():
        if abs(m["road_mask_share"].get(f, -1) - c) > p["road_mask_tolerance"]:
            bad("road_mask", f"{m['road_mask_share'].get(f)} of the frame, sealed {c}", int(f))
    if o["unrecorded"]:
        bad("still_record", f"not the stills the manifest records: {o['unrecorded']}")
    if sorted(o["exr"]) != sorted(p["exr"]):
        bad("exr_missing", sorted(set(p["exr"]) ^ set(o["exr"])))
    for n, w in p["exr"].items():
        e = o["exr"].get(n, dict(error="not looked at"))
        why = [e["error"]] if "error" in e else [t for t, ok in (("size", e["sizes"] == [w["size"]]), ("not finite", e["finite"]), ("parts", e["parts"] == w["parts"]), ("black", e.get("lit", 0) > .02), ("no depth", e.get("depth_min", -1) > 0 and e.get("near_share", 0) > .02),
                 ("stamp is for other pixels", e["stamp"]["sha256"] == e["sha256"]), ("rendered from another master", e["stamp"]["master"] == o["master_sha256"]), ("rendered from other libraries", e["stamp"]["libraries"] == o["libraries_digest"]),
                 ("samples", e["stamp"]["spp"] == w["spp"]), ("frame", e["stamp"]["frame"] == w["frame"] or (n == "proof_seafood_rear" and w["frame"] is None and e["stamp"]["frame"] == 1)), ("Blender build", e["stamp"]["blender"] == p["blender"])) if not ok]
        if why:
            bad("exr_missing" if "error" in e else "exr", f"{n}: {', '.join(why)}")
    b = m["rear"]
    if b["clipped_px"] > p["rear_proof"]["max_clipped_px"] or b["emerald_px"] > p["rear_proof"]["max_emerald_px"] or b["crimson_px"] > p["rear_proof"]["max_crimson_px"]:
        bad("rear_proof", f"something glows on the back of the sign: {b}")


# =============================== 8 · #408 stands still ==================================================
def flown(objects):
    """Built things that could move, turn, hide or be swapped at any frame: {name: why}. Whatever is not a known mover is a building."""
    def keyed(x):
        a = getattr(x, "animation_data", None)
        return ([f"{c.data_path}[{c.array_index}]" for c in fcurves(a)] + ["NLA"] * bool(len(a.nla_tracks)) + ["driver"] * bool(len(a.drivers))) if a else []
    out = {}
    for o in objects:
        if MOVERS.match(o.name):
            continue
        q = o
        while q is not None:
            why = keyed(q) + keyed(q.data) + keyed(getattr(q.data, "shape_keys", None)) + [c.type for c in q.constraints]
            if q.name == LEAF[0] and o.name in LEAF:           # the leaf turns on its hinge: about the upright axis, and the other two channels stay where they are
                still = lambda i: (lambda v: max(v) - min(v) < 1e-6)([fc.evaluate(f) for fc in fcurves(q.animation_data) if fc.data_path == "rotation_euler" and fc.array_index == i for f in range(1, FRAMES + 1, 3)] or [0])
                why = [w for w in why if w != "rotation_euler[2]" and not (w in ("rotation_euler[0]", "rotation_euler[1]") and still(int(w[-2])))]
            if why or (q is not o and MOVERS.match(q.name)):
                out[o.name] = f"{q.name}: {', '.join(sorted(set(why))) or 'rides on it'}"
                break
            q = q.parent
    return out


def observe_static(ctx):
    s = ctx.scene; ctx.at(1)
    shown = on_view(s.view_layers[0]); rest = {}
    objs = sorted((o for o in s.objects if STAND.match(o.name)), key=lambda o: o.name)
    for o in objs:
        b = arr(o.bound_box)
        rest[o.name] = dict(matrix=arr(o.matrix_world)[:3].round(6).ravel().tolist(), parent=o.parent.name if o.parent else None, mesh=o.data.name if o.data else None, bounds=[*b.min(0).round(4).tolist(), *b.max(0).round(4).tolist()] if o.type == "MESH" else None, hidden=seen(o, shown))
    moved, leaf = {}, []
    jamb, hinge = bpy.data.objects.get("DOOR_main_jamb"), bpy.data.objects.get(LEAF[0])
    for f in (1, 78, 355, 420, 445, 460, 470, 540, 744, 906, 1060, 1150, 1260, 1580, 1800):
        ctx.at(f)
        for o in objs:
            if o.name not in LEAF and np.abs(arr(o.matrix_world)[:3].ravel() - rest[o.name]["matrix"]).max() > 1e-5:
                moved.setdefault(o.name, f)
        if jamb and hinge:
            L = arr(jamb.matrix_world.inverted() @ hinge.matrix_world)
            leaf.append([f, round(math.degrees(math.atan2(L[1, 0], L[0, 0])), 3), round(float(max(np.abs(L[2, :2]).max(), np.abs(L[:2, 2]).max(), abs(L[2, 2] - 1))), 7), np.round(L[:3, 3], 6).tolist(),
                         {n: arr(bpy.data.objects[a].matrix_world.inverted() @ bpy.data.objects[n].matrix_world)[:3].round(5).ravel().tolist() for a, n in (("DOOR_main_hinge", "DOOR_main"), ("DOOR_main", "DOOR_paint"), ("DOOR_main", "DOOR_glass")) if a in s.objects and n in s.objects}])
    fu = {}
    for m in bpy.data.materials:
        if m.node_tree and any(n.bl_idname == "ShaderNodeTexImage" and n.image and os.path.basename(n.image.filepath) == "home_fu.png" for n in m.node_tree.nodes):
            for o in s.objects:
                if o.type == "MESH" and any(x == m for x in o.data.materials):
                    M = Mesh(o.data); p = M.of(lambda n: n == m.name)
                    if len(p):
                        fu[o.name] = [round(float(v), 4) for v in (arr(o.matrix_world) @ np.r_[M.co[M.corner[M.loops(p)]].mean(0), 1])[:3]]
    d = bpy.data.objects.get("DOOR_main")
    view, glass = {}, bpy.data.objects.get("DOOR_glass")
    for f in (355, 420) if glass else ():                      # through the wired pane: what lies beyond it, and how far
        dg = ctx.at(f); eye = s.camera.matrix_world.translation.copy(); b = arr(glass.bound_box); lo, hi = b.min(0), b.max(0); near, first = 1e9, {}
        for i in range(5):
            for j in range(5):
                t = glass.matrix_world @ Vector((lo[0] + (hi[0] - lo[0]) * (.1 + .2 * i), (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * (.1 + .2 * j)))
                o_, dr, thru = eye.copy(), (t - eye).normalized(), False
                for _ in range(200):
                    ok, loc, _, _, ob, _ = s.ray_cast(dg, o_, dr)
                    if ok and (ob.name == "DOOR_glass" or ob.name in ctx.weather()):
                        thru |= ob.name == "DOOR_glass"; o_ = loc + dr * .003; continue
                    break
                if ok and thru:
                    near = min(near, (loc - t).length); first[ob.name] = first.get(ob.name, 0) + 1
        view[str(f)] = dict(rays_through=sum(first.values()), nearest_m=round(near, 2), nearest=first)
    names = sorted({f"{k}:{x.name}" for k in ("objects", "meshes", "collections", "materials", "node_groups") for x in getattr(bpy.data, k) if FLOWN.search(x.name)})
    gm = bpy.data.materials.get("door_glass")
    return dict(rest=rest, moved=moved, leaf=leaf, leaf_bounds_width_m=round(float(np.ptp(arr(d.bound_box)[:, 0])), 4) if d else None, leaves=sorted(f"{o.name}:{o.data.name}" for o in s.objects if o.type == "MESH" and o.data.name.startswith("door_leaf")), flown=flown(s.objects), named=names, plaque=fu, through_glass=view,
                glass_glows=emitters(gm) if gm else ["no door_glass"], swap_code=[p for p in ("render/bounce.py",) if os.path.exists(f"{ctx.root}/{p}")], inputs={})


def judge_static(o, p, bad):
    if o["named"] or o["swap_code"]:
        bad("hall_objects", (o["named"] + o["swap_code"])[:6])
    o["flown_set_pieces"] = len(o["flown"])
    if len(o["flown"]) > p["flown_set_pieces"] or o["moved"]:
        bad("flown", dict(list({**o["flown"], **{k: f"moved by f{f}" for k, f in o["moved"].items()}}.items())[:6]))
    for n, w in p["rest"].items():
        g = o["rest"].get(n)
        if g is None:
            bad("missing_part", n); continue
        if g["hidden"] != w["hidden"]:
            bad("hidden_part", f"{n}: {g['hidden'] or 'shown'}")
        if not close(g["matrix"], w["matrix"], p["tolerance_m"]) or g["parent"] != w["parent"]:
            bad("rest_transform", f"{n} is not where it was sealed")
        if (g["bounds"] is None) != (w["bounds"] is None) or (w["bounds"] and not close(g["bounds"], w["bounds"], p["bounds_tolerance_m"])):
            bad("part_size", f"{n}: {g['bounds']}")
    if not o["leaf"] or o["leaves"] != p["leaves"] or o["leaf_bounds_width_m"] is None or abs(o["leaf_bounds_width_m"] - p["leaf_bounds_width_m"]) > .001:
        bad("door_leaf", f"{o['leaves']} {o['leaf_bounds_width_m']} m")
    for f, ang, tilt, at, rel in o["leaf"]:
        if tilt > 1e-5 or not close(at, p["leaf_rest"][1], 1e-5) or set(rel) != set(p["leaf_rest"][2]) or not all(close(rel[k], v, 2e-5) for k, v in p["leaf_rest"][2].items()):
            bad("leaf_axis", "the leaf does more than turn about its upright hinge, or its glass and paint do not ride with it", f); break
    if o["leaf"] and not (abs(o["leaf"][0][1] - p["leaf_rest"][0]) < .01 and np.ptp([q[1] for q in o["leaf"]]) > 45):
        bad("leaf_swing", [q[:2] for q in o["leaf"]])
    if sorted(o["plaque"]) != sorted(p["plaque"]) or not all(close(o["plaque"][k], v, .001) for k, v in p["plaque"].items()):
        bad("plaque", o["plaque"])
    if o["glass_glows"]:
        bad("proxy_board", o["glass_glows"])
    for f in p["glass_frames"]:
        v = o["through_glass"].get(str(f))
        if v is None or v["rays_through"] < p["min_glass_rays"] or v["nearest_m"] < p["min_beyond_glass_m"]:
            bad("proxy_board", f"behind the wired glass: {v}", f)


# =============================== verdicts ===============================================================
STAGES = dict(zip(LOCKS, ((observe_sign, judge_sign), (observe_kitchen, judge_kitchen), (observe_knees, judge_knees), (observe_art, judge_art), (observe_limbs, judge_limbs), (observe_physical, judge_physical), (observe_photometric, judge_photometric), (observe_static, judge_static))))


def close(a, b, tol):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and bool(np.isfinite(a).all()) and bool((np.abs(a - b) <= tol).all())


def finite(x):
    """No NaN and no infinity anywhere in the evidence."""
    return all(map(finite, x.values())) if isinstance(x, dict) else all(map(finite, x)) if isinstance(x, (list, tuple)) else not isinstance(x, float) or math.isfinite(x)


class Failures(list):
    def __init__(self):
        self.waiting = []

    def __call__(self, code, detail, frame=None):
        self.append(dict(code=code, detail=detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False, default=str)[:600], **({} if frame is None else dict(frame=frame))))

    def pending(self, why):
        self.waiting.append(why)


def verify(ctx, name):
    """One signed-off record: what was seen, whether it holds, and why not."""
    t, bad, o = time.time(), Failures(), {}
    try:
        o = STAGES[name][0](ctx)
        if not finite(o):
            bad("not_finite", "a measurement is not a number")
        STAGES[name][1](o, ctx.pins["locks"][name], bad)
    except Exception as e:                                     # what cannot be measured is not in order
        bad("unevaluable", f"{type(e).__name__}: {e} ({traceback.extract_tb(e.__traceback__)[-1].lineno})")
    rec = dict(number=LOCKS.index(name) + 1, id=name, status="FAIL" if bad else "PENDING" if bad.waiting else "PASS", failures=list(bad), pending=bad.waiting, observed=o, seconds=round(time.time() - t, 1))
    return rec


def sign_off(rec, base):
    """The digest that ties a record to the pins, the scene and the verifier that produced it."""
    q = dict({k: v for k, v in rec.items() if k != "seconds"}, **base)
    return dict(rec, evidence_sha256=hashlib.sha256(json.dumps(q, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest())


def blender():
    return f"{bpy.app.version_string} {bpy.app.build_hash.decode()}"


# =============================== negative controls ======================================================
@contextlib.contextmanager
def own_mesh(name):
    """A private copy of an object's mesh in its place, taken away again afterwards."""
    o = bpy.data.objects[name]; old = o.data; new = old.copy(); o.data = new
    try:
        yield new
    finally:
        o.data = old; bpy.data.meshes.remove(new)


@contextlib.contextmanager
def added(o):
    bpy.context.scene.collection.objects.link(o)
    try:
        yield o
    finally:
        d = o.data; bpy.data.objects.remove(o)
        if d is not None and d.users == 0:
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights).remove(d)


@contextlib.contextmanager
def set_to(x, k, v):
    old = getattr(x, k); old = old.copy() if hasattr(old, "copy") else old
    setattr(x, k, v)
    try:
        yield
    finally:
        setattr(x, k, old)


def board(name, corners, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UV")
    if mat:
        me.materials.append(mat)
    return bpy.data.objects.new(name, me)


def on_sign(x, y, z, r):
    """Corners of a small square board in front of (z > 0) or behind the hero sign, z in real metres."""
    m = bpy.data.objects[SIGN].matrix_world; k = m.to_scale().x
    return [m @ Vector((x + a * r, y + b * r, z / k)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


@contextlib.contextmanager
def glowing():
    m = bpy.data.materials.new("lock_probe_glow")
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    e, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(e.outputs[0], o.inputs["Surface"])
    try:
        yield m
    finally:
        bpy.data.materials.remove(m)


@contextlib.contextmanager
def ctl_blocker(ctx, td):
    ctx.scene.frame_set(906); m = bpy.data.objects[SIGN].matrix_world; eye = ctx.scene.camera.matrix_world.translation; hit = m @ Vector((0, .1, .006)); n = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    p = hit + (eye - hit) * (.120 / (eye - hit).dot(n))        # on the line of sight, 120 mm clear of the enamel
    k = m.inverted() @ p
    with added(board("PROBE_blocker", on_sign(k.x, k.y, .120, .10))):
        yield


@contextlib.contextmanager
def ctl_glow_back(ctx, td):
    with glowing() as g, added(board("PROBE_back", on_sign(.3, .2, -.30, .15), g)):
        yield


@contextlib.contextmanager
def ctl_gap(ctx, td):
    with own_mesh(SIGN) as me:                                 # the inner green tube comes up to 30 mm under the lettering: enough for the old > 25 mm rule
        M = Mesh(me); v = np.unique(M.corner[M.loops(M.of(lambda n: n == "neon_green"))]); up = (.1418 - .030) / bpy.data.objects[SIGN].matrix_world.to_scale().y
        for i in v:
            if me.vertices[int(i)].co.y < -.80 and abs(me.vertices[int(i)].co.x) < 2.2:
                me.vertices[int(i)].co.y += up
        yield


@contextlib.contextmanager
def ctl_same_kitchen(ctx, td):
    with own_mesh(KITCHEN):
        yield


@contextlib.contextmanager
def ctl_kitchen_uv(ctx, td):
    with own_mesh(KITCHEN) as me:
        u = me.uv_layers.active.uv; i = next(i for i in range(1000, len(u)) if tuple(u[i].vector) != tuple(u[i + 1].vector))
        a, b = u[i].vector.copy(), u[i + 1].vector.copy(); u[i].vector, u[i + 1].vector = b, a
        yield


@contextlib.contextmanager
def ctl_kitchen_shader(ctx, td):
    n = next(n for n in bpy.data.materials["terrazzo"].node_tree.nodes if n.bl_idname == "ShaderNodeMath" and not n.inputs[1].is_linked)
    with set_to(n.inputs[1], "default_value", n.inputs[1].default_value + .01):
        yield


@contextlib.contextmanager
def ctl_kitchen_front(ctx, td):
    v = ctx.pins["locks"][LOCKS[1]]["view"]; e, b, u, w = (Vector(v[k]) for k in ("eye", "corner", "across", "up")); q = lambda x, y: e + (b + u * x + w * (1 - y)).normalized() * .8
    with added(board("INT_probe_card", [q(.80, .70), q(.86, .70), q(.86, .62), q(.80, .62)])):
        yield


@contextlib.contextmanager
def ctl_knees(ctx, td):
    bones = [bpy.data.objects[f"BODY_{p}_{s}"] for p in ("thigh", "shin") for s in "LR"]; keep = [o.delta_location.copy() for o in bones]
    try:
        lo, hi = 0.0, .12
        for _ in range(9):                                     # sink the legs until the smaller knee fills about 1.1 % of the picture
            d = (lo + hi) / 2
            for o, k in zip(bones, keep):
                o.delta_location = k - Vector((0, 0, d))
            least = min(min(v.values()) for v in observe_knees(ctx)["screen_pct"].values())
            if 1.05 <= least <= 1.20:
                break
            lo, hi = (d, hi) if least > 1.1 else (lo, d)
        yield
    finally:
        for o, k in zip(bones, keep):
            o.delta_location = k


@contextlib.contextmanager
def ctl_pixel(ctx, td):
    d = f"{td}/tex"; os.makedirs(d, exist_ok=True)
    for n in (*PAINTINGS, "home_wallpaper.png"):
        a = np.ascontiguousarray(decode(f"{ROOT}/assets/tex/{n}")).copy()
        if n == "home_scroll.png":
            a[a.shape[0] // 2, a.shape[1] // 2, 1] ^= 1        # one pixel, one step of green
        s = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], oiio.UINT8); w = oiio.ImageOutput.create(f"{d}/{n}"); w.open(f"{d}/{n}", s); w.write_image(a); w.close()
    with set_to(ctx, "tex", d):
        yield


@contextlib.contextmanager
def ctl_art_source(ctx, td):
    p = f"{td}/art_home.py"; shutil.copyfile(ctx.art_home, p)
    with open(p, "ab") as f:
        f.write(b"\n")
    with set_to(ctx, "art_home", p):
        yield


@contextlib.contextmanager
def ctl_painting_uv(ctx, td):
    with own_mesh("INT_nook") as me:
        M = Mesh(me); l = M.loops(M.of(lambda n: n == "landscape_nook")); u = me.uv_layers.active.uv
        a = [u[int(i)].vector.copy() for i in l]
        for i, v in zip(l, a[1:] + a[:1]):
            u[int(i)].vector = v
        yield


@contextlib.contextmanager
def rekeyed(fc, change):
    """Keys of a curve moved by `change(frame, value)`, and put back one by one: update() may lay the keys out anew, so none is held on to."""
    old = [k.co[1] for k in fc.keyframe_points]
    def lay(v):
        for i, q in enumerate(v):
            fc.keyframe_points[i].co[1] = q
        fc.update()
    lay([change(k.co[0], v) for k, v in zip(fc.keyframe_points, old)])
    try:
        yield
    finally:
        lay(old)


@contextlib.contextmanager
def ctl_slide(ctx, td):
    fc = next(c for c in fcurves(bpy.data.objects["BODY_boot_L"].animation_data) if c.data_path == "location" and c.array_index == 1)
    f = [k.co[0] for k in fc.keyframe_points]; a, b = max(q for q in f if q <= LOOK[0]), min(q for q in f if q >= LOOK[1])
    if any(a < q < b for q in f):
        raise ValueError("the boot is keyed inside the look-down")
    with rekeyed(fc, lambda q, v: v + (.001 * (b - a) / (LOOK[1] - LOOK[0]) if q >= b else 0)):      # he creeps forward one millimetre between the first and the last frame of the look-down
        yield


@contextlib.contextmanager
def ctl_handle(ctx, td):
    d = bpy.data.objects["DOOR_main"]; o = board("DOOR_lever_brass", [Vector((.9, .05, 1.0)), Vector((1.0, .05, 1.0)), Vector((1.0, .05, 1.02)), Vector((.9, .05, 1.02))])
    with added(o):
        o.parent = d; yield


@contextlib.contextmanager
def ctl_hidden_knob(ctx, td):
    with own_mesh("DOOR_main") as me:                          # a knob under an innocent name: part of the leaf's own mesh
        n = len(me.vertices); me.vertices.add(4); me.edges.add(4); me.loops.add(4); me.polygons.add(1)
        for i, c in enumerate(((.95, .05, 1.0), (.99, .05, 1.0), (.99, .05, 1.04), (.95, .05, 1.04))):
            me.vertices[n + i].co = c; me.loops[len(me.loops) - 4 + i].vertex_index = n + i
        me.polygons[len(me.polygons) - 1].loop_start = len(me.loops) - 4; me.update(calc_edges=True)
        yield


@contextlib.contextmanager
def ctl_hand(ctx, td):
    with added(board("POV_hand_R", [Vector((0, 0, 1)), Vector((.1, 0, 1)), Vector((.1, .1, 1)), Vector((0, .1, 1))])):
        yield


@contextlib.contextmanager
def ctl_light_path(ctx, td):
    inner, outer = bpy.data.node_groups.new("lock_probe_inner", "ShaderNodeTree"), bpy.data.node_groups.new("lock_probe_outer", "ShaderNodeTree")
    inner.nodes.new("ShaderNodeLightPath"); outer.nodes.new("ShaderNodeGroup").node_tree = inner
    t = bpy.data.materials["terrazzo"].node_tree; g = t.nodes.new("ShaderNodeGroup"); g.node_tree = outer      # two groups deep inside a linked material
    try:
        yield
    finally:
        t.nodes.remove(g); bpy.data.node_groups.remove(outer); bpy.data.node_groups.remove(inner)


@contextlib.contextmanager
def ctl_driver(ctx, td):
    k = bpy.data.shape_keys[0]; k.driver_add("eval_time")
    try:
        yield
    finally:
        k.driver_remove("eval_time")


@contextlib.contextmanager
def ctl_seventh_fill(ctx, td):
    o = bpy.data.objects.new("L_sky_fill_9", bpy.data.lights.new("L_sky_fill_9", "AREA")); o.visible_glossy = False
    with added(o):
        yield


@contextlib.contextmanager
def ctl_brake(ctx, td):
    fc = fcurves(bpy.data.objects["BRAKE_MINIBUS_L"].data.animation_data)[0]; top = max(k.co[1] for k in fc.keyframe_points)
    with rekeyed(fc, lambda f, v: v * .5 if v == top else v):      # at full pedal one lamp lights up only half
        yield


@contextlib.contextmanager
def ctl_operator(ctx, td):
    d = f"{td}/src/modules"; os.makedirs(d)
    with open(f"{d}/probe.py", "w") as f:
        f.write("from bpy import ops as o\no.mesh.subdivide()\n")
    with set_to(ctx, "root", f"{td}/src"):
        yield


def stills_copy(ctx, td, name):
    """The stills folder again, as links to the real files, so that single files can be replaced."""
    d = f"{td}/{name}/{os.path.basename(ctx.stills)}"; os.makedirs(d + "/exr")
    for f in os.listdir(ctx.stills):
        if os.path.isfile(f"{ctx.stills}/{f}"):
            os.symlink(f"{ctx.stills}/{f}", f"{d}/{f}")
    for f in os.listdir(ctx.stills + "/exr"):
        os.symlink(f"{ctx.stills}/exr/{f}", f"{d}/exr/{f}")
    return d


def replaced(p, text):
    os.remove(p)
    with open(p, "w") as f:
        f.write(text)


def ctl_gates(name, change):
    @contextlib.contextmanager
    def ctl(ctx, td):
        d = stills_copy(ctx, td, name)
        with open(f"{ctx.stills}/photometrics.json") as f:
            ph = json.load(f)
        change(ph["gates"], d); replaced(f"{d}/photometrics.json", json.dumps(ph))
        with set_to(ctx, "stills", d):
            yield
    return ctl


@contextlib.contextmanager
def ctl_bounds_source(ctx, td):
    with open(ctx.report_py) as f:
        t = f.read()
    a = ", .27, .36)"
    if t.count(a) != 1:
        raise ValueError("the crimson gate is not where it was")
    with open(f"{td}/report.py", "w") as f:
        f.write(t.replace(a, ", .27, .46)"))
    with set_to(ctx, "report_py", f"{td}/report.py"):
        yield


@contextlib.contextmanager
def ctl_gold(ctx, td):
    p = sorted(glob.glob(f"{REPO}/docs/references/{GOLD[1060]}.png"))[0]; q = f"{td}/gold.png"; shutil.copyfile(p, q)
    with open(q, "ab") as f:
        f.write(b"\0")
    with set_to(ctx, "gold", {1060: q}):
        yield


@contextlib.contextmanager
def ctl_hall(ctx, td):
    with added(board("HALL_partition", [Vector((-40, -40, 0)), Vector((-39, -40, 0)), Vector((-39, -40, 2)), Vector((-40, -40, 2))])):
        yield


@contextlib.contextmanager
def ctl_rail(ctx, td):
    with set_to(bpy.data.objects["GUARDRAIL"], "hide_render", True):
        yield


@contextlib.contextmanager
def ctl_carried(ctx, td):
    c = bpy.data.objects["CRATE_01_0"].constraints.new("COPY_LOCATION")      # an innocent-looking constraint: the crate could be flown in
    try:
        yield
    finally:
        bpy.data.objects["CRATE_01_0"].constraints.remove(c)


@contextlib.contextmanager
def ctl_glass(ctx, td):
    with set_to(bpy.data.objects["DOOR_glass"], "delta_rotation_euler", (0, 0, .05)):
        yield


@contextlib.contextmanager
def ctl_board(ctx, td):
    ctx.scene.frame_set(355); g = bpy.data.objects["DOOR_glass"]; eye = ctx.scene.camera.matrix_world.translation; b = arr(g.bound_box); c = g.matrix_world @ Vector((b.min(0) + b.max(0)) / 2)
    d = (c - eye).normalized(); r = d.cross(Vector((0, 0, 1))).normalized(); p = c + d * .8
    with added(board("FAR_lorry", [p - r - Vector((0, 0, 1)), p + r - Vector((0, 0, 1)), p + r + Vector((0, 0, 1)), p - r + Vector((0, 0, 1))])):
        yield


def other_master(g, d):
    with open(f"{d}/exr/f0540.exr.json") as f:
        st = json.load(f)
    replaced(f"{d}/exr/f0540.exr.json", json.dumps(dict(st, master="0" * 64)))


@contextlib.contextmanager
def ctl_no_report(ctx, td):
    d = stills_copy(ctx, td, "none"); os.remove(f"{d}/photometrics.json")
    with set_to(ctx, "stills", d):
        yield


@contextlib.contextmanager
def ctl_beads(ctx, td):
    with set_to(bpy.data.objects["BEADS_KF3627"].modifiers["Beads"], "show_render", False):
        yield


def drop_rear(g, d):
    os.remove(f"{d}/exr/proof_seafood_rear.exr")


CONTROLS = (                                                   # (lock, what is done, how, the codes that must come up, codes that may come up with them)
    (1, "a board 120 mm in front of the sign (inside the audit's 160 mm allowance)", ctl_blocker, {"face_rays"}, {"english_rays"}),
    (1, "a glowing panel on the back", ctl_glow_back, {"rear_emission"}, set()),
    (1, "30 mm between the lettering and the tube (the audit asks for more than 25)", ctl_gap, {"english_gap", "green_border"}, {"raised_english"}),
    (2, "two UV corners of the kitchen mesh swapped", ctl_kitchen_uv, {"kitchen_authored", "kitchen_evaluated"}, set()),
    (2, "one constant in the granite's shader turned by .01", ctl_kitchen_shader, {"kitchen_material"}, set()),
    (2, "a card held into the crop", ctl_kitchen_front, {"crop_contents"}, set()),
    (3, "knees sunk to about 1.1 % of the picture (the audit's floor is 1.0 %)", ctl_knees, {"knee_floor"}, {"knee_pose"}),
    (4, "one pixel of the scroll one step greener", ctl_pixel, {"painting_pixels"}, set()),
    (4, "one byte more in core/art_home.py", ctl_art_source, {"art_home_source"}, set()),
    (4, "the nook painting's UV corners passed round", ctl_painting_uv, {"painting_placement"}, set()),
    (5, "a boot that slides 1.0 mm (the audit allows 2.0)", ctl_slide, {"boot_slide"}, set()),
    (5, "a lever on the door", ctl_handle, {"handle", "door_fingerprint"}, set()),
    (5, "a knob hidden in the leaf's own mesh", ctl_hidden_knob, {"door_fingerprint"}, set()),
    (5, "a hand of the walker", ctl_hand, {"forbidden_limb"}, set()),
    (5, "a bead carrier that shows its car body, driver and all", ctl_beads, {"bead_carrier"}, set()),
    (6, "a Light Path node two groups deep", ctl_light_path, {"light_path"}, set()),
    (6, "a driver on a shape key", ctl_driver, {"driver"}, set()),
    (6, "a seventh diffuse-only fill", ctl_seventh_fill, {"diffuse_only"}, set()),
    (6, "a brake lamp at half its power", ctl_brake, {"brake_law"}, set()),
    (6, "a mesh operator under another name", ctl_operator, {"operator_edit"}, set()),
    (7, "a wider bound in photometrics.json", ctl_gates("bound", lambda g, d: g["hero sign crimson g/r"].update(high=.46)), {"gate_bounds"}, set()),
    (7, "a wider bound in checks/report.py", ctl_bounds_source, {"gate_bounds_source"}, set()),
    (7, "a value touched up in photometrics.json", ctl_gates("value", lambda g, d: g["road 744"].update(value=g["road 744"]["value"] + .5)), {"gate_value"}, set()),
    (7, "a gate traded for another name", ctl_gates("name", lambda g, d: g.update({"road 1261": g.pop("road 1260")})), {"gate_names"}, set()),
    (7, "another Gold picture", ctl_gold, {"gold_digest"}, set()),
    (7, "no EXR of the sign's back", ctl_gates("rear", drop_rear), {"exr_missing"}, set()),
    (7, "a still rendered from another master", ctl_gates("stale", other_master), {"exr"}, set()),
    (7, "no photometrics.json at all", ctl_no_report, {"unevaluable"}, set()),
    (8, "a HALL_ object", ctl_hall, {"hall_objects"}, set()),
    (8, "the guardrail hidden from the render", ctl_rail, {"hidden_part"}, set()),
    (8, "a crate on a constraint", ctl_carried, {"flown"}, {"rest_transform"}),
    (8, "glass that turns by itself", ctl_glass, {"rest_transform", "leaf_axis"}, set()),
    (8, "a painted lorry 0.8 m behind the door glass", ctl_board, {"proxy_board"}, set()),
)


def self_test(ctx, base):
    """Every damage caught for its own reason and gone when it is undone. The untouched records must hold first."""
    rows, td = [], tempfile.mkdtemp(prefix="hk_locks_")
    good = {r["id"]: r for r in base}
    same = lambda a, b: json.dumps(a["observed"], sort_keys=True, default=str) == json.dumps(b["observed"], sort_keys=True, default=str)
    try:
        with ctl_same_kitchen(ctx, td):                        # copying a mesh must not by itself look like a change
            r = verify(ctx, LOCKS[1])
        rows.append(dict(lock=2, control="an untouched copy of the kitchen mesh (must hold)", caught=r["status"] == "PASS", codes=[f["code"] for f in r["failures"]], restored=True, positive=True))
        print(f"[control] {'ok  ' if rows[-1]['caught'] else 'BAD '} 2 {rows[-1]['control']}", flush=True)
        for n, (i, what, how, must, may) in enumerate(CONTROLS):
            name = LOCKS[i - 1]; t = time.time(); d = f"{td}/{n}"; os.makedirs(d)
            if i == 1:                                         # 2,400 rays are cast once; the controls look from Shot 03 alone
                ctx.sign_frames = {f: v for f, v in good[name]["observed"]["frames"].items() if f != "906"}
            try:
                try:
                    with how(ctx, d):
                        r = verify(ctx, name)
                except Exception as e:
                    r = dict(status="ERROR", failures=[dict(code="control_broken", detail=f"{type(e).__name__}: {e}")], observed={})
                back = verify(ctx, name)
            finally:
                ctx.sign_frames = None
            codes = {f["code"] for f in r["failures"]}
            ok = r["status"] == "FAIL" and must <= codes and codes <= must | may
            whole = back["status"] == "PASS" and same(back, good[name])
            row = dict(lock=i, control=what, caught=ok, codes=sorted(codes), restored=whole, details=[f["detail"][:200] for f in r["failures"]][:4])
            if how is ctl_blocker and ok:
                q = r["observed"]["frames"]["906"]; row["old_rule"] = f"{q.get('face_old_rule')}/{q['face_of']} by the 160 mm allowance: the audit would have passed it"
            if how is ctl_knees and ok:
                row["old_rule"] = f"smallest knee {min(min(v.values()) for v in r['observed']['screen_pct'].values())} %: over the audit's 1.0 %"
            rows.append(row)
            print(f"[control] {'ok  ' if ok and whole else 'BAD '} {i} {what} -> {', '.join(sorted(codes)) or 'NOT CAUGHT'}{'' if whole else '  NOT RESTORED'}  [{row['details'][0][:110] if row['details'] else ''}] {time.time() - t:.1f}s", flush=True)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    neg = [r for r in rows if not r.get("positive")]
    locks = {i for i in range(1, 9) if any(r["lock"] == i for r in neg) and all(r["caught"] and r["restored"] for r in neg if r["lock"] == i)}
    return dict(passed=all(r["caught"] and r["restored"] for r in rows) and len(locks) == 8, locks_caught=len(locks), controls=len(neg), controls_caught=sum(r["caught"] for r in neg), restored=sum(r["restored"] for r in neg), rows=rows)


# =============================== sealing ================================================================
def seal(ctx):
    """New pins from the sealed generation, and from nothing else."""
    with open(f"{ctx.stills}/metrics.json") as f:
        met = json.load(f)
    head = subprocess.run(["git", "-C", REPO, "show", f"{SEAL['commit']}:opus_build/core/art_home.py"], capture_output=True, check=True).stdout
    odd = [k for k, ok in (("master.blend", sha(ctx.master) == SEAL["master_sha256"] == met["master_sha256"]), ("stills", os.path.basename(ctx.stills) == SEAL["round"]), ("art_home.py", sha(ctx.art_home) == SEAL["art_home_sha256"] == hashlib.sha256(head).hexdigest()),
                           ("audit", met["fails"] == [] and met["blender"] == blender()), *((n, rgb_digest(f"{ctx.tex}/{n}")["rgb8_sha256"] == h) for n, h in SEAL["paintings"].items())) if not ok]
    if odd:
        raise SystemExit(f"[locks] not the sealed generation, nothing pinned: {odd}")
    S, K, N, A, L, P, G, H = (STAGES[n][0](ctx) for n in LOCKS)
    if G["exr"]["f0540"]["stamp"]["master"] != SEAL["master_sha256"]:
        raise SystemExit("[locks] the EXRs belong to another master")
    ref = pixel_worker(dict(job="crop", still=f"{ctx.stills}/i02_kitchenette.jpg", box=CROP_BOX, ref=None))
    locks = {
        LOCKS[0]: dict(object=SIGN, matrix=S["matrix"], kerb_far_y=10.60, slots=S["slots"], green_border=S["green_border"], english_relief=S["english_relief"], english_to_tube_gap_mm=round(S["english_to_tube_gap_mm"], 1), gap_tolerance_mm=.1, artwork=S["artwork"],
                       rain=dict(matrix=S["rain"]["matrix"], hidden=S["rain"]["hidden"], min_vertices=S["rain"]["vertices"] // 2), rear_emissive_nodes=0, golden_dragon=dict(artwork=S["golden_dragon"]["artwork"], min_clear_rays=S["golden_dragon"]["rays"]), frames=[470, 540, 906, 1060], face_rays=533, english_rays=75),
        LOCKS[1]: dict({k: K[k] for k in ("blender", "matrix", "transform_sha256", "counts", "authored_sha256", "evaluated_sha256", "materials", "view", "first_layer")}, object=KITCHEN,
                       crop_reference=dict(still=os.path.relpath(f"{ctx.stills}/i02_kitchenette.jpg", REPO), still_sha256=sha(f"{ctx.stills}/i02_kitchenette.jpg"), region="i02:kitchen_benchtop_locked", box=list(CROP_BOX), grid=ref["grid"], tile_means_linear_rgb=ref["tile_means"], max_dE00=ref["max_dE00"], max_dEV=ref["max_dEV"])),
        LOCKS[2]: dict(screen_pct=N["screen_pct"], grid=N["grid"], floor_pct=1.5, tolerance_pct=.15),
        LOCKS[3]: dict(art_home_sha256=A["art_home_sha256"], files={n: A["files"][n] for n in PAINTINGS}, unlocked_reference={"home_wallpaper.png": A["files"]["home_wallpaper.png"]}, materials=A["materials"], placements=A["placements"]),
        LOCKS[4]: dict(forbidden_limb_frames=0, handle_frames=0, allowed_limb_names=[], allowed_handle_names=L["handle_names"], kitchen_knobs_and_ring_pulls="part of INT_kitchenette, frozen by lock 2", body=L["body"], body_materials=L["body_materials"], skin_min_z_m=1.35,
                       seated_figures=["DRAGON_interior", "PHARM_interior", "taxi_crown_body"], driver=L["driver"], driver_hands_on_wheel=L["driver"]["on_wheel"], min_cabs=6, bead_carrier_foreign_faces=L["bead_carrier_foreign_faces"], door_parts=L["door_parts"], door_meshes=L["door_meshes"],
                       max_boot_slide_mm=.0005, lookdown_frames=list(LOOK), lookdown_eye_to_ankle_cm=[8.0, 15.0]),
        LOCKS[5]: dict(max_materials=396, hard_cap_materials=400, max_diffuse_only_lights=6, animated_lights=0, light_path=0, raytraced_ao=0, drivers=0, glossy_only=0, operator_calls=0, missing_data=0, compositor=0, brake_lamps=sorted(P["brake_error"]), brake_law=LAW, brake_running_w=RUNNING, max_brake_error=.02,
                       min_nodes_visited=P["nodes_visited"] // 2, max_leg_swing_deg_per_frame=20.0),
        LOCKS[6]: dict(blender=blender(), semantics=G["source"]["constants"], source_gates=G["source"]["gates"], source_built=G["source"]["built"], gates={k: v[1:] for k, v in G["reported"].items()}, gold_sha256=G["gold_sha256"], road_mask_share=G["measured"]["road_mask_share"], road_mask_tolerance=.05,
                       exr={n: dict(size=[1920, 1080], parts=e["parts"], spp=e["stamp"]["spp"], frame=e["stamp"]["frame"]) for n, e in G["exr"].items()}, rear_proof=dict(max_clipped_px=0, max_emerald_px=0, max_crimson_px=G["measured"]["rear"]["crimson_px"] * 3 // 2)),
        LOCKS[7]: dict(flown_set_pieces=0, hall_objects=0, tolerance_m=1e-5, bounds_tolerance_m=.005, rest=H["rest"], leaves=H["leaves"], leaf_bounds_width_m=H["leaf_bounds_width_m"], leaf_rest=H["leaf"][0][1:2] + H["leaf"][0][3:], plaque=H["plaque"], glass_frames=[355, 420], min_glass_rays=25, min_beyond_glass_m=3.0),
    }
    return dict(schema="hk-lock-pins/1", measurement=VERSION, status=f"pinned from the sealed post-R21 generation {SEAL['commit']}; read-only input of checks/lock_verify.py and checks/compare_local.py, changed only on the owner's word",
                baseline=dict(commit=SEAL["commit"], round=SEAL["round"], blender=blender(), master_sha256=sha(ctx.master), libraries=ctx.libraries(), stills={f"{v}.jpg": sha(f"{ctx.stills}/{v}.jpg") for v in STILLS.values()}), locks=locks)


def dump(path, d):
    """JSON with short lists on one line each: the pins are read by people too."""
    def lay(x, ind):
        if isinstance(x, dict) and x:
            return "{\n" + ",\n".join(" " * (ind + 1) + json.dumps(str(k), ensure_ascii=False) + ": " + lay(v, ind + 1) for k, v in x.items()) + "\n" + " " * ind + "}"
        return json.dumps(x, ensure_ascii=False, allow_nan=False)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        f.write(lay(json.loads(json.dumps(d, default=str)), 0) + "\n")
    os.replace(tmp, path)


# =============================== host python: pixels ====================================================
def pixels_main():
    """The 24 gates measured again from the finished stills, in the windows the pins hold. Written from the definitions, not imported from checks/report.py."""
    sys.path.insert(0, HERE)
    import cv2
    import compare_local as cl
    job = json.load(sys.stdin)
    if job["job"] == "crop":
        c = cl.cut(cl.picture(job["still"], "still"), job["box"])
        out = dict(crop_px=list(cl.pixels(job["box"])), grid=list(cl.LOCK_GRID), tile_means=cl.tile_means(c, *cl.LOCK_GRID), max_dE00=cl.LOCK_DE_MAX, max_dEV=cl.LOCK_EV_MAX)
        return dict(cl.sealed_crop(c, job["ref"]), crop_px=out["crop_px"]) if job["ref"] else out
    q, d = job["semantics"], job["stills"]
    W, H = q["W"], q["H"]
    full = {f: cl.picture(f"{d}/{n}.jpg", f"still {n}") for f, n in job["names"].items()}
    gold = {f: cl.picture(p, f"Gold f{f}", None) for f, p in job["gold"].items()}
    small = lambda im: cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    grey = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    r2 = lambda v, n=2: round(float(v), n)

    def road(im, f):
        x0, y0, x1, y1 = q["ROAD"][f]
        return grey(small(im)).astype(float)[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
    G, share = {}, {}
    for f in map(str, q["ROAD_SHOTS"]):
        g = r2((road(gold[f], f) >= 128).mean() * 100)
        G[f"road {f}"] = [r2((road(full[f], f) >= 128).mean() * 100), r2(g * q["ROAD_BAND"][0]), r2(g * q["ROAD_BAND"][1])]
        m = np.load(f"{d}/{job['names'][f]}.road.npy", allow_pickle=False)
        if m.shape != (H, W) or m.dtype != bool:
            if m.shape != full[f].shape[:2] or m.dtype != bool:
                raise ValueError(f"road mask f{f}: {m.shape} {m.dtype}")
        v = grey(full[f])[m]; share[f] = r2(m.mean(), 4)
        G[f"road only {f}"] = [r2((v >= 128).mean() * 100), r2(g * q["ROAD_ONLY"][0]), r2(g * q["ROAD_ONLY"][1])]
    G["gutter glitter 744"] = [r2(np.percentile(np.abs(np.diff(road(full["744"], "744"), axis=1)), 90)), q["GLITTER"], 40]
    s = full["744"][0:150, 614:1920]
    a = cv2.connectedComponentsWithStats((grey(s) >= 128).astype(np.uint8), connectivity=8)[2][1:, 4]
    b, g, r = (s[..., i].astype(int) for i in range(3))
    G["gutter reflections connected 744"] = [r2(a[a > 50].sum() / max(a.sum(), 1) * 100, 1), 28, 75]
    G["gutter emerald 744"] = [r2(((g >= 90) & (g > 1.25 * r) & (g > 1.05 * b)).mean() * 100), .7, 4]
    cut = lambda im, w: grey(im[w[1]:w[3], w[0]:w[2]]).astype(float)
    p = cut(full["355"], q["PANE"][0]); lo, mid, hi, top = np.percentile(p, (5, 50, 95, 98))
    G["door glass spread"], G["door glass median"] = [r2(hi - lo, 1), 80, 135], [r2(mid, 1), 50, 85]
    G["door glass soft std"], G["door glass glint"] = [r2(cv2.GaussianBlur(p, (0, 0), 3).std()), 19, 99], [r2(top - mid, 1), 65, 255]
    p = cut(full["420"], q["PANE_I03"][0]); lo, mid, hi = np.percentile(p, (5, 50, 95))
    G["hall glass spread"], G["hall glass median"], G["hall glass fine"] = [r2(hi - lo, 1), 55, 130], [float(mid), 40, 80], [r2((p - cv2.GaussianBlur(p, (0, 0), 2)).std()), 8, 22]
    G["road median 1060"] = [r2(np.median(road(full["1060"], "1060"))), 42, 80]
    x0, y0, x1, y1 = q["SIGN"]
    b, g, r = cv2.split(full["906"][y0:y1, x0:x1].astype(float))
    G["hero sign crimson g/r"] = [r2(g.sum() / r.sum(), 4), .27, .36]
    G["hero sign red pixels"] = [int(((r >= 180) & (r > 1.25 * b)).sum()), 25000, 10 ** 6]
    G["exterior p10 (median of six)"] = [float(np.median([r2(np.percentile(grey(small(full[f])).astype(float), 10)) for f in ("540", "744", "906", "1060", "1150", "1260")])), 18, 21]
    b, g, r = (cl.picture(f"{d}/proof_seafood_rear.jpg", "rear proof")[..., i].astype(int) for i in range(3))
    return dict(gates=G, road_mask_share=share, rear=dict(clipped_px=int((np.maximum(np.maximum(b, g), r) >= 250).sum()), emerald_px=int(((g >= 110) & (g > 1.4 * r)).sum()), crimson_px=int(((r >= 150) & (r > 1.6 * g) & (r > 1.6 * b)).sum())))


# =============================== main ===================================================================
def tracked(path):
    """Is the reference the one that is committed? On record for the reader of the report."""
    r = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--ignored", "--", path], capture_output=True, text=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    return "unknown" if r.returncode else {"": "committed", "??": "untracked", "!!": "ignored"}.get(r.stdout[:2].strip() if r.stdout else "", "modified")


def main(argv):
    ap = argparse.ArgumentParser(prog="lock_verify.py")
    ap.add_argument("--pins", default=f"{REPO}/fidelity/lock_pins.json"); ap.add_argument("--stills"); ap.add_argument("--out"); ap.add_argument("--only")
    ap.add_argument("--pins-sha256", help="refuse any other reference than this one"); ap.add_argument("--self-test", action="store_true"); ap.add_argument("--write-pins", action="store_true")
    a = ap.parse_args(argv)
    if a.out and os.path.exists(a.out):
        os.remove(a.out)                                       # an old report never stands in for a new one
    if not bpy.data.filepath or not bpy.data.libraries:
        raise RuntimeError("open publish/master.blend first: blender --background opus_build/publish/master.blend --python ...")
    ctx = Ctx(a.stills)
    if a.write_pins:
        if os.path.exists(a.pins):
            raise SystemExit(f"[locks] {a.pins} exists: a reference is never overwritten. Remove it by hand if the owner has asked for a new one.")
        dump(a.pins, seal(ctx)); print(f"[locks] sealed {a.pins} {sha(a.pins)}")
    with open(a.pins) as f:
        ctx.pins = json.load(f)
    if ctx.pins.get("schema") != "hk-lock-pins/1" or ctx.pins.get("measurement") != VERSION or tuple(ctx.pins["locks"]) != LOCKS or (a.pins_sha256 and a.pins_sha256 != sha(a.pins)):
        raise RuntimeError("the pins are of another schema, measurement version or digest, or a lock is missing")
    only = sorted({int(x) for x in a.only.split(",")}) if a.only else list(range(1, 9))
    base = dict(measurement=VERSION, verifier_sha256=sha(os.path.abspath(__file__)), comparator_sha256=sha(f"{HERE}/compare_local.py"), pins_sha256=sha(a.pins), pins_state=tracked(a.pins), master=os.path.relpath(ctx.master, REPO), master_sha256=sha(ctx.master), libraries=ctx.libraries(),
                blender=blender(), stills=os.path.relpath(ctx.stills, REPO) if ctx.stills else None)
    recs = []
    for i in only:
        r = sign_off(verify(ctx, LOCKS[i - 1]), base); recs.append(r)
        print(f"[lock {i}] {r['status']:7s} {r['id']}  {r['seconds']}s" + "".join(f"\n          {f['code']}{' f%d' % f['frame'] if 'frame' in f else ''}: {f['detail'][:300]}" for f in r["failures"]) + "".join(f"\n          pending: {w}" for w in r["pending"]), flush=True)
    held = sum(r["status"] == "PASS" for r in recs)
    test = None
    if a.self_test:
        if held == 8:
            test = self_test(ctx, recs)
        else:
            test = dict(passed=False, reason="the untouched scene does not hold all eight locks: controls prove nothing")
    code = 1 if any(r["status"] == "FAIL" for r in recs) or (test and not test["passed"]) else 0 if held == 8 else 2
    rep = dict(schema="hk-lock-report/1", verdict={0: "PASS", 1: "FAIL", 2: "NOT CERTIFIED"}[code], locks_held=f"{held}/8", generated=time.strftime("%Y-%m-%dT%H:%M:%S%z"), **base, locks=recs, self_test=test)
    if a.out:
        dump(a.out, rep)
    print(f"[locks] {rep['verdict']}: {held}/8 locks hold" + (f"; negative controls: {test.get('locks_caught', 0)}/8 locks, {test.get('controls_caught', 0)}/{test.get('controls', 0)} caught, {test.get('restored', 0)} restored" if test else "") + (f"  ({a.out})" if a.out else ""), flush=True)
    return code


if __name__ == "__main__":
    if "--pixel-worker" in sys.argv:
        print(json.dumps(pixels_main(), allow_nan=False))
        sys.exit(0)
    sys.dont_write_bytecode = True
    try:                                                       # Blender carries on after a script that dies: say so with the exit code instead
        import bpy
        import OpenImageIO as oiio
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        rc = main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    except SystemExit as e:
        if e.code not in (0, None) and not isinstance(e.code, int):
            print(e.code, file=sys.stderr)
        rc = e.code if isinstance(e.code, int) else 0 if e.code is None else 3
    except BaseException:
        traceback.print_exc(); print("[locks] VERIFIER FAILED: nothing is certified"); rc = 3
    sys.stdout.flush(); sys.stderr.flush()
    sys.exit(rc)
