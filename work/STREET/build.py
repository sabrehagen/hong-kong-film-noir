"""Build wet Kowloon paving, gutters, drains and crowned asphalt for publish/STREET.blend."""
import bpy, bmesh, os, sys, math, random, subprocess, json
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, ground, bkit

TEX_DIR = os.path.join(ROOT, "assets", "tex")


def ensure_textures():
    needed = [
        "hk_ecopaver_albedo.png", "hk_ecopaver_rough.png", "hk_ecopaver_bump.png",
        "hk_tactile_albedo.png", "hk_tactile_rough.png", "hk_tactile_bump.png",
        "hk_curb_stripe_v2_diff.png", "hk_curb_stripe_v2_rough.png", "hk_curb_stripe_v2_bump.png",
        "hk_drain_dsd_albedo.png", "hk_drain_dsd_rough.png", "hk_drain_dsd_bump.png",
        "hk_drain_leaf_0.png", "hk_drain_leaf_1.png", "hk_drain_leaf_2.png",
        "hk_drain_leaf_0_bump.png", "hk_drain_leaf_1_bump.png", "hk_drain_leaf_2_bump.png",
    ]
    if not all(os.path.isfile(os.path.join(TEX_DIR, f)) for f in needed):
        script = os.path.join(ROOT, "work", "STREET", "make_street_tex.py")
        subprocess.run(["python3", script], check=True)


def _smoothstep(e0, e1, x):
    if e1 == e0:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# Storm drain locations (shared by road_z clearance, road cutout, and drain builders)
ROAD_DRAINS = [
    ("STREET_drain_hero", -0.77, 4.97),
    ("STREET_drain_east",  3.15, 4.88),  # Second road gully further down the gutter (0.64x0.46m)
]


def _drain_bounds(name, cx, cy):
    """Return exact (x0, x1, y0, y1) footprint for a road storm drain (single source of truth)."""
    if name == "STREET_drain_hero":
        w, y0, y1 = 0.80, 4.62, 5.32
    else:
        w, y0, y1 = 0.64, cy - 0.24, cy + 0.22
    return cx - w * 0.5, cx + w * 0.5, y0, y1

# Relocated street manhole (well clear of Shot 04 foreground road x=0..1.5, y=6..9!)
MANHOLE_POS = (-10.5, 7.8)

# Shallow connected depressions at the three mirror points and along the curb.
# The same field sets the geometry and wetness, so circular waves cannot cross dry grit.
BASINS = (
    (-.107, 5.379, .29, .19), (.551, 5.381, .32, .20),
    (1.027, 5.459, .30, .19), (.235, 5.118, .36, .21),
    (.778, 5.176, .27, .18),
)
WHEEL_RUTS = (6.15, 7.65, 9.65, 11.15)


def gutter_basin(x, y):
    if not (-.36 < x < 1.45 and 4.8 < y < 5.75):
        return 0.
    dx = .021 * math.sin(22*y + 4*x) + .009 * math.sin(45*x - 33*y)
    dy = .017 * math.sin(17*x + 8*y) + .009 * math.cos(36*x + 31*y)
    d = min(math.hypot((x + dx - cx)/rx, (y + dy - cy)/ry) for cx, cy, rx, ry in BASINS)
    return (1. - _smoothstep(.58, 1.18, d)) * _smoothstep(-.36, -.27, x)


def road_z(x, y):
    """Crowned Kowloon asphalt road matching ground.z, leveled cleanly at storm drains and Shot 02
    gutter basins, with real deterministic physical micro-relief (±4.5..6.5 mm puddle basins &
    coarse asphalt micro-undulation) across the hero road lanes so grazing Cycles reflections
    physically shatter into glittering high-frequency micro-contrast instead of smearing under OIDN.
    """
    from math import sin, cos
    u = max(0.0, min(1.0, (y - L.ROAD["y0"]) / (L.ROAD["y1"] - L.ROAD["y0"])))
    base = L.ROAD["z"] + L.ROAD["crown"] * sin(math.pi * u)
    base += 0.0030 * sin(0.45 * x + 1.1) * sin(0.6 * y)
    rut = min(abs(y - center) for center in WHEEL_RUTS)
    base -= .0038 * (1. - _smoothstep(.05, .44, rut))
    x0, x1, y0, y1 = _drain_bounds(*ROAD_DRAINS[0])
    d_hero = math.hypot(max(0., x0-x, x-x1), max(0., y0-y, y-y1))
    base = -0.4955 + (base + 0.4955) * _smoothstep(0.04, 0.45, d_hero)

    # Smooth envelope: full physical relief across hero lanes (x=-18..+18, y=4.68..12.72),
    # gently tapered at curbs and Shot 02 near-vertical close-up gutter so basins & curbs seat cleanly.
    curb_env = _smoothstep(4.64, 4.92, y) * (1.0 - _smoothstep(12.50, 12.78, y))
    x_env = _smoothstep(-24.0, -17.5, x) * (1.0 - _smoothstep(17.5, 24.0, x))
    hero_env = curb_env * (0.25 + 0.75 * x_env)

    # Damp micro-undulation slightly in Shot 02 close-up vertical zone (-1.4..+1.7, y<5.75) while
    # keeping full ±4.5..6.5mm physical relief across all grazing lanes (Shots 01, 04, 05, 06)!
    s2_dx = max(0.0, max(-1.35 - x, x - 1.65))
    s2_dy = max(0.0, y - 5.65)
    s2_fade = 0.24 + 0.76 * _smoothstep(0.05, 0.65, math.hypot(s2_dx, s2_dy))

    # 1) Macro puddle-basin & settled-carriageway undulation (±3.8 mm, wavelength ~1.3..2.8 m)
    basin_undul = (
        0.0026 * sin(0.82 * x + 0.58 * y + 0.4) * cos(0.95 * y - 0.36 * x)
        + 0.0017 * sin(1.72 * x - 1.32 * y + 1.3)
    )
    # 2) Coarse asphalt micro-undulation & roller-ripple (±2.6 mm, wavelength ~18..55 cm)
    # Resolved on the ~5 cm hero road grid -> creates 2..5 deg real geometric normal facets for Cycles!
    micro_relief = (
        0.00145 * sin(5.15 * x + 2.55 * y + 0.3) * cos(6.75 * y - 1.15 * x)
        + 0.00105 * cos(11.2 * y + 4.25 * x + 0.7) * sin(9.10 * x - 5.35 * y)
        + 0.00072 * sin(21.0 * x + 10.6 * y - 0.5) * cos(17.4 * y - 4.10 * x)
        + 0.00044 * cos(33.5 * x - 26.5 * y + 1.1) * sin(28.5 * y + 13.8 * x)
    )
    relief = max(-0.0065, min(0.0065, (basin_undul + micro_relief) * hero_env * s2_fade))

    # Damp relief strictly to 0 around every storm drain perimeter seat
    for drain in ROAD_DRAINS:
        x0, x1, y0, y1 = _drain_bounds(*drain)
        dist = math.hypot(max(0.0, x0 - x, x - x1), max(0.0, y0 - y, y - y1))
        relief *= _smoothstep(0.01, 0.22, dist)
    z = base + relief
    return z + (-.495 - z) * gutter_basin(x, y)


def _load_outdoor_footsteps():
    """Load outdoor camera footstep contact patches (y >= 0.0) from core/footsteps.json
    so 3D footpath settlement undulation damps strictly to 0.000mm under every shoe contact!
    """
    pts = [(0.32, 3.98), (0.32, 4.18)]  # Hero Shot 02 standing boot patch
    fp = os.path.join(ROOT, "core", "footsteps.json")
    if os.path.isfile(fp):
        try:
            with open(fp, "r") as f:
                data = json.load(f)
            for st in data.get("footsteps", []):
                if st.get("y", -1.0) >= 0.0 and st.get("y", 99.0) <= 4.60:
                    pts.append((float(st["x"]), float(st["y"])))
        except Exception:
            pass
    return pts


FOOTSTEP_SPOTS = _load_outdoor_footsteps()


def sidewalk_near_z(x, y):
    """Authentic 3D uneven Hong Kong Eco-Paver near footpath height z(x, y) (y = 0.0..4.52):
    - Adds realistic ±4..9 mm vertical paver-settlement undulation so streetlights & wet patches
      break unevenly across real settled Mong Kok pavement instead of a flat CAD slab!
    - Smoothly damped to STRICTLY 0.000 mm at:
        * apartment building wall (y <= 0.18)
        * stoop steps & landing apron
        * near curb edge (y >= 4.40)
        * 3D yellow tactile blister strip zone (x = -2.20..+2.20, y = 4.02..4.42)
        * every outdoor camera footstep contact patch & Shot 02 standing boots!
    """
    st = L.STOOP
    if st["x0"] <= x <= st["x1"] and y <= st["step2_y1"]:
        return st["sidewalk_z"]

    base_z = ground.z(x, max(y, 0.001))

    # 1) Apartment wall y=0 & near curb edge y=4.48 damping
    env = _smoothstep(0.18, 0.58, y) * (1.0 - _smoothstep(4.00, 4.40, y))
    if env <= 1e-5:
        return base_z

    # 2) Stoop steps apron damping (strictly 0 around stoop perimeter)
    sx_d = max(0.0, max(st["x0"] - x, x - st["x1"]))
    sy_d = max(0.0, y - st["step2_y1"])
    s_dist = math.hypot(sx_d, sy_d)
    if s_dist < 0.70:
        env *= _smoothstep(0.28, 0.70, s_dist)

    # 3) Tactile blister strip zone damping (x in [-2.60, +2.60], y in [4.22, 4.50])
    tx_d = max(0.0, max(-2.60 - x, x - 2.60))
    ty_d = max(0.0, max(4.22 - y, y - 4.50))
    t_dist = math.hypot(tx_d, ty_d)
    if t_dist < 0.38:
        env *= _smoothstep(0.10, 0.38, t_dist)

    # 4) Camera footstep contact patches & Shot 02 boot stance (strictly 0.000 mm under feet!)
    for fx, fy in FOOTSTEP_SPOTS:
        df = math.hypot(x - fx, y - fy)
        if df < 0.72:
            env *= _smoothstep(0.36, 0.72, df)
            if env <= 1e-5:
                return base_z

    # 5) Vending machine footprint (3.35, 0.62)
    dv = math.hypot(x - L.VENDING["x"], y - L.VENDING["y"])
    if dv < 0.95:
        env *= _smoothstep(0.55, 0.95, dv)

    if env <= 1e-5:
        return base_z

    # Multi-scale settled Hong Kong Eco-Paver undulation (±4..9 mm)
    u_broad = (
        0.0048 * math.sin(x * 0.62 + 0.5) * math.cos(y * 1.15 - 0.3)
        + 0.0036 * math.cos(x * 1.38 - y * 1.65 + 1.2)
    )
    u_local = (
        0.0028 * math.sin(x * 2.85 + y * 2.40 + 0.7)
        + 0.0020 * math.cos(x * 4.40 - y * 3.90 - 0.9)
    )
    dz = max(-0.009, min(0.009, u_broad + u_local))
    return base_z + dz * env


def sidewalk_far_z(x, y):
    """Authentic 3D uneven Hong Kong Eco-Paver far footpath height z(x, y) (y = 12.82..15.25):
    - ±4..9 mm vertical paver-settlement undulation smoothly damped to 0.000 mm at far curb,
      opposite shopfront walls, and neon cross-alley apron!
    """
    base_z = ground.z(x, y)
    env = _smoothstep(12.96, 13.34, y) * (1.0 - _smoothstep(14.68, 15.05, y))
    if env <= 1e-5:
        return base_z

    al = L.NEON_ALLEY
    ax_d = max(0.0, max(al["x0"] - x, x - al["x1"]))
    if ax_d < 0.65:
        env *= _smoothstep(0.22, 0.65, ax_d)
    if env <= 1e-5:
        return base_z

    u_broad = (
        0.0046 * math.sin(x * 0.58 - 0.9) * math.cos(y * 1.25 + 0.4)
        + 0.0034 * math.cos(x * 1.44 + y * 1.55 - 0.6)
    )
    u_local = (
        0.0026 * math.sin(x * 2.95 - y * 2.20 + 1.4)
        + 0.0019 * math.cos(x * 4.30 + y * 3.60 + 0.3)
    )
    dz = max(-0.009, min(0.009, u_broad + u_local))
    return base_z + dz * env


def make_grid_surface(name, col, xs, ys, z_fn, mat, skip_cell_fn=None, uv_scale=(1.0, 1.0)):
    """Create a conformal ground mesh following z_fn(x, y) exactly, skipping cutout cells where skip_cell_fn returns True."""
    bm = bmesh.new()
    nx, ny = len(xs), len(ys)
    vgrid = [[None] * nx for _ in range(ny)]
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            vgrid[j][i] = bm.verts.new((x, y, z_fn(x, y)))
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for j in range(ny - 1):
        for i in range(nx - 1):
            cx = 0.5 * (xs[i] + xs[i + 1])
            cy = 0.5 * (ys[j] + ys[j + 1])
            if skip_cell_fn and skip_cell_fn(cx, cy):
                continue
            v00 = vgrid[j][i]
            v10 = vgrid[j][i + 1]
            v11 = vgrid[j + 1][i + 1]
            v01 = vgrid[j + 1][i]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x * uv_scale[0], co.y * uv_scale[1])

    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)

    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def nonuniform_axis(a, b, hero_a, hero_b, step_hero, step_far):
    pts = []
    x = a
    while x < hero_a - 1e-4:
        pts.append(x)
        d = min(step_far, max(step_hero, (hero_a - x) * 0.25))
        x = min(hero_a, x + d)
    n = max(2, int(round((hero_b - hero_a) / step_hero)))
    for i in range(n + 1):
        pts.append(hero_a + (hero_b - hero_a) * (i / n))
    x = hero_b
    while x < b - 1e-4:
        d = min(step_far, max(step_hero, (x - hero_b + step_hero) * 0.28))
        x = min(b, x + d)
        pts.append(x)
    out = []
    for p in sorted(pts):
        if not out or p - out[-1] > 1e-4:
            out.append(p)
    return out


def animate_shader_value(nt, node_name, action_name, frame_start=1, val_start=0.0, frame_end=1800, val_end=30.0):
    """Blender 5.2 LTS slotted action + channelbag linear keyframe track on a ShaderNodeValue (zero drivers)."""
    ad = nt.animation_data or nt.animation_data_create()
    act = bpy.data.actions.new(action_name)
    slot = act.slots.new(nt.id_type, nt.name)
    act.layers.new("Layer").strips.new(type="KEYFRAME")
    ad.action = act
    ad.action_slot = slot
    bag = act.layers[0].strips[0].channelbag(slot, ensure=True)
    fc = bag.fcurves.new(f'nodes["{node_name}"].outputs[0].default_value')
    fc.keyframe_points.add(2)
    fc.keyframe_points[0].co = (float(frame_start), float(val_start))
    fc.keyframe_points[0].interpolation = "LINEAR"
    fc.keyframe_points[1].co = (float(frame_end), float(val_end))
    fc.keyframe_points[1].interpolation = "LINEAR"
    fc.update()


def add_hero_concentric_ripples(nt, pos_sock, time_sock):
    """Twelve staggered impact trains, with overlapping fronts at frame 650."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos_sock, sep.inputs["Vector"])
    pos_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], pos_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], pos_xy.inputs["Y"])
    pos_xy.inputs["Z"].default_value = 0.0

    # x, y, final radius, wavelength, cycles/s, phase at f650, relative amplitude
    hero_ripples = [
        (-.151, 5.387, .080, .013, 1.14, .73, .94),
        (-.067, 5.358, .067, .010, 1.43, .61, .80),
        ( .479, 5.358, .065, .012, 1.20, .58, .90),
        ( .559, 5.387, .079, .014, 1.06, .74, .94),
        ( .664, 5.421, .055, .011, 1.37, .43, .87),
        ( .968, 5.441, .074, .013, 1.17, .66, .94),
        (1.043, 5.423, .058, .011, 1.39, .53, .82),
        (1.125, 5.479, .040, .010, 1.51, .71, .76),
        ( .122, 5.123, .069, .012, 1.31, .64, .91),
        ( .206, 5.137, .078, .014, 1.03, .71, .90),
        ( .340, 5.085, .048, .009, 1.69, .50, .73),
        ( .755, 5.165, .062, .012, 1.27, .59, .85),
    ]
    t_f650 = 649.0 / 30.0

    acc = None
    for n, (cx, cy, r_max, wl, rate, age650, amp) in enumerate(hero_ripples):
        assert .025 <= r_max <= .080 and gutter_basin(cx, cy) > .95
        dist = nt.nodes.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        dist.name = f"STREET_impact_{n:02d}"
        dist.inputs[1].default_value = (cx, cy, 0.0)
        nt.links.new(pos_xy.outputs["Vector"], dist.inputs[0])

        phi = (age650 - t_f650 * rate) % 1.0
        tm = nt.nodes.new("ShaderNodeMath"); tm.operation = "MULTIPLY"; tm.inputs[1].default_value = rate
        nt.links.new(time_sock, tm.inputs[0])
        ta = nt.nodes.new("ShaderNodeMath"); ta.operation = "ADD"; ta.inputs[1].default_value = phi
        nt.links.new(tm.outputs["Value"], ta.inputs[0])
        age = nt.nodes.new("ShaderNodeMath"); age.operation = "FRACT"
        nt.links.new(ta.outputs["Value"], age.inputs[0])
        age_s = age.outputs["Value"]

        api = nt.nodes.new("ShaderNodeMath"); api.operation = "MULTIPLY"; api.inputs[1].default_value = math.pi
        nt.links.new(age_s, api.inputs[0])
        life = nt.nodes.new("ShaderNodeMath"); life.operation = "SINE"
        nt.links.new(api.outputs["Value"], life.inputs[0])

        r_front = nt.nodes.new("ShaderNodeMapRange")
        r_front.inputs["From Min"].default_value = 0.0; r_front.inputs["From Max"].default_value = 1.0
        r_front.inputs["To Min"].default_value = 0.025; r_front.inputs["To Max"].default_value = r_max
        r_front.clamp = True
        nt.links.new(age_s, r_front.inputs["Value"])
        rf_s = r_front.outputs["Result"]
        life_s = life.outputs["Value"]

        # delta = d - r_front (0 at outer expanding crest, negative inside the ring train)
        delta = nt.nodes.new("ShaderNodeMath"); delta.operation = "SUBTRACT"
        nt.links.new(dist.outputs["Value"], delta.inputs[0])
        nt.links.new(rf_s, delta.inputs[1])

        band = wl * 2.65  # ~2.5 crisp damped concentric water rings per raindrop!
        e_out = nt.nodes.new("ShaderNodeMapRange")
        e_out.inputs["From Min"].default_value = -0.004; e_out.inputs["From Max"].default_value = 0.004
        e_out.inputs["To Min"].default_value = 1.0; e_out.inputs["To Max"].default_value = 0.0; e_out.clamp = True
        nt.links.new(delta.outputs["Value"], e_out.inputs["Value"])

        e_in = nt.nodes.new("ShaderNodeMapRange")
        e_in.inputs["From Min"].default_value = -band; e_in.inputs["From Max"].default_value = -0.002
        e_in.inputs["To Min"].default_value = 0.0; e_in.inputs["To Max"].default_value = 1.0; e_in.clamp = True
        nt.links.new(delta.outputs["Value"], e_in.inputs["Value"])

        # Smooth damping toward impact center so outer ring crest is sharpest and inner rings trail cleanly
        e_in.interpolation_type = "SMOOTHSTEP"

        e_core = nt.nodes.new("ShaderNodeMapRange")
        e_core.inputs["From Min"].default_value = 0.0; e_core.inputs["From Max"].default_value = 0.004
        e_core.inputs["To Min"].default_value = 0.0; e_core.inputs["To Max"].default_value = 1.0; e_core.clamp = True
        nt.links.new(dist.outputs["Value"], e_core.inputs["Value"])

        k_mul = nt.nodes.new("ShaderNodeMath"); k_mul.operation = "MULTIPLY"
        k_mul.inputs[1].default_value = (2.0 * math.pi) / wl
        nt.links.new(delta.outputs["Value"], k_mul.inputs[0])
        sin_w = nt.nodes.new("ShaderNodeMath"); sin_w.operation = "SINE"
        nt.links.new(k_mul.outputs["Value"], sin_w.inputs[0])

        m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
        nt.links.new(e_out.outputs["Result"], m1.inputs[0])
        nt.links.new(e_in.outputs["Result"], m1.inputs[1])

        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
        nt.links.new(m1.outputs["Value"], m2.inputs[0])
        nt.links.new(e_core.outputs["Result"], m2.inputs[1])

        m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"
        nt.links.new(m2.outputs["Value"], m3.inputs[0])
        nt.links.new(life_s, m3.inputs[1])

        m4 = nt.nodes.new("ShaderNodeMath"); m4.operation = "MULTIPLY"
        nt.links.new(m3.outputs["Value"], m4.inputs[0])
        nt.links.new(sin_w.outputs["Value"], m4.inputs[1])

        m5 = nt.nodes.new("ShaderNodeMath"); m5.operation = "MULTIPLY"; m5.inputs[1].default_value = amp
        nt.links.new(m4.outputs["Value"], m5.inputs[0])

        if acc is None:
            acc = m5.outputs["Value"]
        else:
            add_n = nt.nodes.new("ShaderNodeMath"); add_n.operation = "ADD"
            nt.links.new(acc, add_n.inputs[0])
            nt.links.new(m5.outputs["Value"], add_n.inputs[1])
            acc = add_n.outputs["Value"]

    return acc


def remap(nt, signal, low, high, start, end, smooth=False):
    node = nt.nodes.new("ShaderNodeMapRange")
    if smooth:
        node.interpolation_type = "SMOOTHSTEP"
    for name, value in zip(("From Min", "From Max", "To Min", "To Max"), (low, high, start, end)):
        node.inputs[name].default_value = value
    node.clamp = True
    nt.links.new(signal, node.inputs["Value"])
    return node.outputs["Result"]


def texture_triplet(nt, prefix, vector):
    out = []
    for role in ("albedo", "rough", "bump"):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bkit._load_img(os.path.join(TEX_DIR, f"hk_{prefix}_{role}.png"),
                                    "sRGB" if role == "albedo" else "Non-Color")
        nt.links.new(vector, node.inputs["Vector"])
        out.append(node.outputs["Color"])
    return out


def surface_bump(nt, height, amplitude, name, previous=None, strength=1.0):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.name = name
    if isinstance(strength, (int, float)):
        bump.inputs["Strength"].default_value = float(strength)
    else:
        nt.links.new(strength, bump.inputs["Strength"])
    bump.inputs["Distance"].default_value = amplitude
    nt.links.new(height, bump.inputs["Height"])
    if previous is not None:
        nt.links.new(previous, bump.inputs["Normal"])
    return bump.outputs["Normal"]


def make_mortar():
    """Recessed dark wet sand/mortar joints with rain-slick clearcoat sheen and coarse grains."""
    mat = bkit.make_simple_pbr("STREET_damp_bedding", color=(.010, .010, .009), rough=.34, coat=.72, reuse=False)
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Coat IOR"].default_value = 1.333
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    moss = nt.nodes.new("ShaderNodeTexNoise")
    moss.inputs["Scale"].default_value = 13.
    nt.links.new(pos, moss.inputs["Vector"])
    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 375.
    grit.inputs["Detail"].default_value = 2.
    nt.links.new(pos, grit.inputs["Vector"])
    tone = nt.nodes.new("ShaderNodeMix")
    tone.data_type = "RGBA"
    tone.inputs[6].default_value = (.010, .010, .009, 1.)
    tone.inputs[7].default_value = (.005, .008, .005, 1.)
    nt.links.new(remap(nt, moss.outputs["Fac"], .36, .61, 0., 1.), tone.inputs["Factor"])
    nt.links.new(tone.outputs[2], bs.inputs["Base Color"])
    nt.links.new(remap(nt, grit.outputs["Fac"], .32, .65, .065, .145), bs.inputs["Coat Roughness"])
    nt.links.new(surface_bump(nt, grit.outputs["Fac"], .0028, "STREET_bed_grit"), bs.inputs["Normal"])
    return mat


def make_hk_ecopaver_sidewalk_mat(name, linked=False):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    if not linked:
        scaled = nt.nodes.new("ShaderNodeVectorMath")
        scaled.operation = "SCALE"
        scaled.inputs["Scale"].default_value = 1/1.6
        nt.links.new(uv, scaled.inputs[0])
        uv = scaled.outputs[0]
    color, rough, height = texture_triplet(nt, "ecopaver", uv)
    if linked:
        # Per-paver variation driven by Geometry Nodes Instance attribute `paver_seed`
        seed_attr = nt.nodes.new("ShaderNodeAttribute")
        seed_attr.attribute_type = "INSTANCER"
        seed_attr.attribute_name = "paver_seed"
        random_brick = seed_attr.outputs["Fac"]
    else:
        random_brick = nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"]
    # World-space wet sheen patch modulation so puddles glisten organically across Eco-Pavers
    wet_patch = nt.nodes.new("ShaderNodeTexNoise")
    wet_patch.inputs["Scale"].default_value = 1.55
    wet_patch.inputs["Detail"].default_value = 5.0
    wet_patch.inputs["Roughness"].default_value = 0.60
    nt.links.new(pos, wet_patch.inputs["Vector"])

    # Coarse mineral granite aggregate micro-grit & subtle dark Mong Kok gum/oil stains
    agg_grit = nt.nodes.new("ShaderNodeTexNoise")
    agg_grit.inputs["Scale"].default_value = 185.0
    agg_grit.inputs["Detail"].default_value = 4.0
    agg_grit.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, agg_grit.inputs["Vector"])

    gum_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    gum_vor.inputs["Scale"].default_value = 3.1
    gum_vor.inputs["Randomness"].default_value = 0.94
    nt.links.new(pos, gum_vor.inputs["Vector"])
    gum_seed = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(gum_vor.outputs["Color"], gum_seed.inputs["Vector"])
    gum_spot = nt.nodes.new("ShaderNodeMath"); gum_spot.operation = "MULTIPLY"
    nt.links.new(remap(nt, gum_vor.outputs["Distance"], 0.04, 0.14, 1.0, 0.0, smooth=True), gum_spot.inputs[0])
    nt.links.new(remap(nt, gum_seed.outputs["X"], 0.80, 0.92, 0.0, 1.0, smooth=True), gum_spot.inputs[1])

    oil_n = nt.nodes.new("ShaderNodeTexNoise")
    oil_n.inputs["Scale"].default_value = 2.4
    oil_n.inputs["Detail"].default_value = 4.0
    nt.links.new(pos, oil_n.inputs["Vector"])
    stain_m = nt.nodes.new("ShaderNodeMath"); stain_m.operation = "MAXIMUM"
    nt.links.new(gum_spot.outputs["Value"], stain_m.inputs[0])
    nt.links.new(remap(nt, oil_n.outputs["Fac"], 0.66, 0.82, 0.0, 0.42, smooth=True), stain_m.inputs[1])

    # Cool-neutral wet charcoal-grey HK concrete (eliminates R10 pinkish-brown cast; slight lift for Gold midtones!)
    charcoal = nt.nodes.new("ShaderNodeMix")
    charcoal.data_type = "RGBA"
    charcoal.blend_type = "MULTIPLY"
    charcoal.inputs["Factor"].default_value = 1.0
    charcoal.inputs[7].default_value = (0.94, 1.01, 1.12, 1.0)
    nt.links.new(color, charcoal.inputs[6])
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    nt.links.new(charcoal.outputs[2], tint.inputs[0])
    nt.links.new(remap(nt, random_brick, 0., 1., .84, 1.18), tint.inputs["Scale"])

    # Darken localized trodden gum & street oil stains cleanly
    gum_mix = nt.nodes.new("ShaderNodeMix"); gum_mix.data_type = "RGBA"
    gum_mix.inputs[7].default_value = (0.014, 0.015, 0.016, 1.0)
    nt.links.new(stain_m.outputs["Value"], gum_mix.inputs["Factor"])
    nt.links.new(tint.outputs[0], gum_mix.inputs[6])
    nt.links.new(gum_mix.outputs[2], bs.inputs["Base Color"])

    nt.links.new(remap(nt, rough, .04, .46, .20, .46), bs.inputs["Roughness"])
    bs.inputs["IOR"].default_value = 1.46
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.56
    bs.inputs["Coat IOR"].default_value = 1.333
    # Glossy wet clearcoat (Coat Weight 0.52..0.76, Coat Roughness 0.06..0.14) modulated by rain patches & paver_seed
    wet_sig = nt.nodes.new("ShaderNodeMix")
    wet_sig.data_type = "FLOAT"
    wet_sig.inputs["Factor"].default_value = 0.50
    nt.links.new(rough, wet_sig.inputs[2])
    nt.links.new(wet_patch.outputs["Fac"], wet_sig.inputs[3])
    wet_var = nt.nodes.new("ShaderNodeMix")
    wet_var.data_type = "FLOAT"
    wet_var.inputs["Factor"].default_value = 0.24
    nt.links.new(wet_sig.outputs[0], wet_var.inputs[2])
    nt.links.new(random_brick, wet_var.inputs[3])
    nt.links.new(remap(nt, wet_var.outputs[0], .20, .62, .76, .52, smooth=True), bs.inputs["Coat Weight"])
    nt.links.new(remap(nt, wet_var.outputs[0], .20, .62, .060, .138, smooth=True), bs.inputs["Coat Roughness"])

    # Gritty coarse concrete aggregate bump on BOTH Normal & Coat Normal so wet water film sparkles under rainlight!
    normal = surface_bump(nt, height, .0038 if linked else .0050, "STREET_concrete_grain")
    normal = surface_bump(nt, agg_grit.outputs["Fac"], .0022, "STREET_paver_micro_agg", normal, strength=0.78)
    nt.links.new(normal, bs.inputs["Normal"])
    coat_n = surface_bump(nt, height, .0016, "STREET_wet_grain", strength=0.82)
    coat_n = surface_bump(nt, agg_grit.outputs["Fac"], .0011, "STREET_wet_micro_agg", coat_n, strength=0.62)
    nt.links.new(coat_n, bs.inputs["Coat Normal"])
    return mat


def build_ecopavers(col, bed):
    """Single Geometry Nodes `Instance on Points` field driving all 4,111 chipped Eco-Pavers
    from 32 beveled mesh variants (replaces 4,111 individual Blender objects with 1 GN field!).
    """
    rng = random.Random(48109)
    mat = make_hk_ecopaver_sidewalk_mat("STREET_charcoal_block", linked=True)

    # Hidden helper sub-collection holding the 32 chipped paver mesh prototypes
    vcol = bpy.data.collections.new("STREET_PaverVariants")
    col.children.link(vcol)
    vcol.hide_viewport = True
    vcol.hide_render = True

    for idx in range(32):
        bm = bmesh.new()
        corners = [(-.1,-.05), (.1,-.05), (.1,.05), (-.1,.05)]
        chip = rng.randrange(4)
        outline = []
        for j, (x, y) in enumerate(corners):
            bevel = rng.uniform(.005, .016) if j == chip else rng.uniform(.002, .004)
            for k in (-1, 1):
                u, v = corners[(j+k)%4]
                outline.append((x + (u-x)*bevel/abs(u-x or 1), y + (v-y)*bevel/abs(v-y or 1)))
        rings = [[bm.verts.new((x,y,z)) for x,y in outline] for z in (-.032,0.)]
        # Break the top shoulder at one corner while keeping the footing square.
        for v in rings[1][2*chip:2*chip+2]:
            v.co.z -= rng.uniform(.001, .004)
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[1])
        for j in range(8):
            bm.faces.new((rings[0][j-1], rings[0][j], rings[1][j], rings[1][j-1]))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=rng.uniform(.0018,.0028),
                        segments=3, affect="EDGES", clamp_overlap=True)
        layer = bm.loops.layers.uv.new("UVMap")
        # Inset the UV islands within different cells of the street atlas.
        # The instanced bricks have real joints, so never sample a painted seam.
        row, column = (idx*7)%16, (idx*3 + idx//16)%8
        for face in bm.faces:
            for lp in face.loops:
                x,y,z = lp.vert.co
                u = (column+.5-.5*(row%2) + x*4.72) / 8
                v = 1-(row+.5-y*8.95)/16
                lp[layer].uv = (u,v)
        me = bpy.data.meshes.new(f"STREET_block_{idx:02d}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        vo = bpy.data.objects.new(f"STREET_PaverVar_{idx:02d}", me)
        vo.hide_viewport = True
        vo.hide_render = True
        vcol.objects.link(vo)

    make_grid_surface("STREET_bedding", col, [-5.5 + .05*k for k in range(391)],
                      [4.48*j/90 for j in range(91)], lambda x,y: sidewalk_near_z(x,y)-.004, bed)

    # Collect all 4,111 Eco-Paver point-cloud transforms & per-instance attributes
    pts = []
    rot_z_vals = []
    tilt_x_vals = []
    tilt_y_vals = []
    scale_vals = []
    variant_vals = []
    seed_vals = []

    for row in range(43):
        # Row 40 spans y=4.162..4.262 cleanly right up to the shallow 3-row tactile strip (y=4.27..4.48)!
        y = .052 + row*.104 + (.004 if row >= 41 else 0.)
        intervals = [(-5.5,14.)] if row < 41 else [(-5.5,-2.),(2.,14.)]
        for left,right in intervals:
            x0 = left - .102*(row%2)
            while x0 < right:
                xa, xb = max(x0, left), min(x0+.204, right)
                x0 += .204
                if xb-xa < .012:
                    continue
                x = (xa+xb)*.5
                top = sidewalk_near_z(x, y)
                variant_vals.append(rng.randrange(32))
                pts.append((x, y, top + rng.uniform(-.00055,.00055)))
                scale_vals.extend(((xb-xa-.004)/.200, 1.0, 1.0))
                tilt_x_vals.append(math.radians(rng.uniform(-.45,.45)))
                tilt_y_vals.append(math.radians(rng.uniform(-.45,.45)))
                rot_z_vals.append(rng.uniform(-.0017,.0017))
                seed_vals.append(rng.random())

    count = len(pts)
    pme = bpy.data.meshes.new("STREET_EcoPaver_Points")
    pme.from_pydata(pts, [], [])
    pme.update()

    def _set_attr(attr_name, data_type, values):
        attr = pme.attributes.new(attr_name, data_type, "POINT")
        field = "vector" if data_type == "FLOAT_VECTOR" else "value"
        attr.data.foreach_set(field, values)

    _set_attr("paver_rot_z", "FLOAT", rot_z_vals)
    _set_attr("paver_tilt_x", "FLOAT", tilt_x_vals)
    _set_attr("paver_tilt_y", "FLOAT", tilt_y_vals)
    _set_attr("paver_scale", "FLOAT_VECTOR", scale_vals)
    _set_attr("paver_variant", "INT", variant_vals)
    _set_attr("paver_seed", "FLOAT", seed_vals)

    field_obj = bpy.data.objects.new("STREET_EcoPaver_Field", pme)
    col.objects.link(field_obj)

    # Blender 5.2 Geometry Nodes graph: Collection Info -> Instance on Points -> Scale -> Rotate -> Store Named Attribute
    mod = field_obj.modifiers.new("STREET_EcoPaver_GN", "NODES")
    ng = bpy.data.node_groups.new("STREET_EcoPaver_GN_Tree", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    mod.node_group = ng

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")

    n_col = ng.nodes.new("GeometryNodeCollectionInfo")
    n_col.inputs["Collection"].default_value = vcol
    n_col.inputs["Separate Children"].default_value = True
    n_col.inputs["Reset Children"].default_value = True

    def _named_attr(attr_name, dtype):
        na = ng.nodes.new("GeometryNodeInputNamedAttribute")
        na.data_type = dtype
        na.inputs["Name"].default_value = attr_name
        return na.outputs["Attribute"]

    a_var = _named_attr("paver_variant", "INT")
    a_tx = _named_attr("paver_tilt_x", "FLOAT")
    a_ty = _named_attr("paver_tilt_y", "FLOAT")
    a_rz = _named_attr("paver_rot_z", "FLOAT")
    a_sc = _named_attr("paver_scale", "FLOAT_VECTOR")
    a_seed = _named_attr("paver_seed", "FLOAT")

    n_iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    n_iop.inputs["Pick Instance"].default_value = True
    ng.links.new(n_in.outputs["Geometry"], n_iop.inputs["Points"])
    ng.links.new(n_col.outputs["Instances"], n_iop.inputs["Instance"])
    ng.links.new(a_var, n_iop.inputs["Instance Index"])

    n_scale = ng.nodes.new("GeometryNodeScaleInstances")
    n_scale.inputs["Local Space"].default_value = True
    ng.links.new(n_iop.outputs["Instances"], n_scale.inputs["Instances"])
    ng.links.new(a_sc, n_scale.inputs["Scale"])

    n_comb = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(a_tx, n_comb.inputs["X"])
    ng.links.new(a_ty, n_comb.inputs["Y"])
    ng.links.new(a_rz, n_comb.inputs["Z"])

    n_e2r = ng.nodes.new("FunctionNodeEulerToRotation")
    ng.links.new(n_comb.outputs["Vector"], n_e2r.inputs["Euler"])

    n_rot = ng.nodes.new("GeometryNodeRotateInstances")
    n_rot.inputs["Local Space"].default_value = True
    ng.links.new(n_scale.outputs["Instances"], n_rot.inputs["Instances"])
    ng.links.new(n_e2r.outputs["Rotation"], n_rot.inputs["Rotation"])

    n_store = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    n_store.data_type = "FLOAT"
    n_store.domain = "INSTANCE"
    n_store.inputs["Name"].default_value = "paver_seed"
    ng.links.new(n_rot.outputs["Instances"], n_store.inputs["Geometry"])
    ng.links.new(a_seed, n_store.inputs["Value"])

    ng.links.new(n_store.outputs["Geometry"], n_out.inputs["Geometry"])
    print(f"STREET {count} Geometry Nodes Eco-Paver instances, 32 chipped variants, 1 field object, 4 mm joints")


def make_hk_tactile_yellow_mat(name):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bs = nt.nodes["Principled BSDF"]
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    color, rough, height = texture_triplet(nt, "tactile", nt.nodes.new("ShaderNodeTexCoord").outputs["UV"])
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "tactile_attr"
    channels = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], channels.inputs["Color"])
    crown, seed = channels.outputs[0], channels.outputs[1]

    # World-space dirt & rain-wetness variation across tactile tiles so grooves trap gritty silt
    # while wet dome crowns & damp deck patches catch crisp glistening rain speculars!
    grime_n = nt.nodes.new("ShaderNodeTexNoise")
    grime_n.inputs["Scale"].default_value = 26.0
    grime_n.inputs["Detail"].default_value = 5.0
    grime_n.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, grime_n.inputs["Vector"])

    wet_n = nt.nodes.new("ShaderNodeTexNoise")
    wet_n.inputs["Scale"].default_value = 1.9
    wet_n.inputs["Detail"].default_value = 4.0
    nt.links.new(pos, wet_n.inputs["Vector"])

    # Neutralize warm orange cast slightly toward authentic wet HK ochre-mustard concrete
    ochre_bal = nt.nodes.new("ShaderNodeMix")
    ochre_bal.data_type = "RGBA"
    ochre_bal.blend_type = "MULTIPLY"
    ochre_bal.inputs["Factor"].default_value = 1.0
    ochre_bal.inputs[7].default_value = (0.94, 0.99, 1.04, 1.0)
    nt.links.new(color, ochre_bal.inputs[6])

    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    nt.links.new(ochre_bal.outputs[2], tint.inputs[0])
    nt.links.new(remap(nt, seed, 0., 1., .84, 1.10), tint.inputs["Scale"])

    # Recessed groove dirt around dome roots vs cleaner wiped dome crowns
    recess_mask = nt.nodes.new("ShaderNodeMath"); recess_mask.operation = "MULTIPLY"
    nt.links.new(remap(nt, crown, 0.0, 0.42, 1.0, 0.0, smooth=True), recess_mask.inputs[0])
    nt.links.new(remap(nt, grime_n.outputs["Fac"], 0.30, 0.72, 0.25, 0.85, smooth=True), recess_mask.inputs[1])

    root_scale = nt.nodes.new("ShaderNodeVectorMath")
    root_scale.operation = "SCALE"
    nt.links.new(tint.outputs[0], root_scale.inputs[0])
    nt.links.new(remap(nt, crown, 0.0, 0.60, 0.78, 1.12), root_scale.inputs["Scale"])

    dirt_mix = nt.nodes.new("ShaderNodeMix"); dirt_mix.data_type = "RGBA"
    dirt_mix.inputs[7].default_value = (0.042, 0.036, 0.020, 1.0)  # realistic dark wet silt in recessed grooves
    nt.links.new(recess_mask.outputs["Value"], dirt_mix.inputs["Factor"])
    nt.links.new(root_scale.outputs[0], dirt_mix.inputs[6])
    nt.links.new(dirt_mix.outputs[2], bs.inputs["Base Color"])

    # Damp concrete base roughness (rougher in grimy grooves, slightly sleeker on wiped wet domes)
    r_base = remap(nt, rough, .12, .40, .22, .44)
    r_mix = nt.nodes.new("ShaderNodeMix"); r_mix.data_type = "FLOAT"
    r_mix.inputs[3].default_value = 0.56
    nt.links.new(recess_mask.outputs["Value"], r_mix.inputs["Factor"])
    nt.links.new(r_base, r_mix.inputs[2])
    nt.links.new(r_mix.outputs[0], bs.inputs["Roughness"])

    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.56
    # Wet clearcoat specular catchlights (Coat Weight ~0.72 on domes/wet film, Coat Roughness ~0.08)
    cw_wet = nt.nodes.new("ShaderNodeMix"); cw_wet.data_type = "FLOAT"
    cw_wet.inputs["Factor"].default_value = 0.32
    nt.links.new(remap(nt, crown, .0, .65, .64, .78, smooth=True), cw_wet.inputs[2])
    nt.links.new(remap(nt, wet_n.outputs["Fac"], .25, .75, .62, .80, smooth=True), cw_wet.inputs[3])
    nt.links.new(cw_wet.outputs[0], bs.inputs["Coat Weight"])

    cr_wet = nt.nodes.new("ShaderNodeMix"); cr_wet.data_type = "FLOAT"
    cr_wet.inputs["Factor"].default_value = 0.35
    nt.links.new(remap(nt, crown, .0, .75, .105, .072, smooth=True), cr_wet.inputs[2])
    nt.links.new(remap(nt, grime_n.outputs["Fac"], .28, .72, .068, .115, smooth=True), cr_wet.inputs[3])
    nt.links.new(cr_wet.outputs[0], bs.inputs["Coat Roughness"])

    bs.inputs["Coat IOR"].default_value = 1.333
    norm = surface_bump(nt, height, .0032, "STREET_mustard_grit")
    norm = surface_bump(nt, grime_n.outputs["Fac"], .0014, "STREET_tactile_silt", norm, strength=0.65)
    nt.links.new(norm, bs.inputs["Normal"])
    coat_n = surface_bump(nt, height, .00135, "STREET_blister_film", strength=0.82)
    nt.links.new(coat_n, bs.inputs["Coat Normal"])
    return mat


def make_hk_curb_stripe_mat(name):
    """Authentic 45-deg DIAGONAL chipped yellow-and-black hazard stripes over rough, heavily pitted,
    crumbling grey concrete! Zero green/red diffuse tint, gritty wet concrete roughness & micro-pitting.
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["IOR"].default_value = 1.333

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ti_c = nt.nodes.new("ShaderNodeTexImage")
    ti_c.image = bkit._load_img(os.path.join(TEX_DIR, "hk_curb_stripe_v2_diff.png"), "sRGB")
    nt.links.new(tc.outputs["UV"], ti_c.inputs["Vector"])

    ti_r = nt.nodes.new("ShaderNodeTexImage")
    ti_r.image = bkit._load_img(os.path.join(TEX_DIR, "hk_curb_stripe_v2_rough.png"), "Non-Color")
    nt.links.new(tc.outputs["UV"], ti_r.inputs["Vector"])

    ti_b = nt.nodes.new("ShaderNodeTexImage")
    ti_b.image = bkit._load_img(os.path.join(TEX_DIR, "hk_curb_stripe_v2_bump.png"), "Non-Color")
    nt.links.new(tc.outputs["UV"], ti_b.inputs["Vector"])

    # 3D displaced/chipped concrete gouge vertex attribute (`curb_chip.R`) strips away yellow/black paint
    # to reveal rough raw grey aggregate concrete chunks right inside the 3D broken gouges!
    attr_cc = nt.nodes.new("ShaderNodeAttribute")
    attr_cc.attribute_name = "curb_chip"
    sep_cc = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_cc.outputs["Color"], sep_cc.inputs["Color"])

    chip3d_m = nt.nodes.new("ShaderNodeMapRange")
    chip3d_m.inputs["From Min"].default_value = 0.08; chip3d_m.inputs["From Max"].default_value = 0.34
    chip3d_m.inputs["To Min"].default_value = 0.0; chip3d_m.inputs["To Max"].default_value = 1.0; chip3d_m.clamp = True
    nt.links.new(sep_cc.outputs["Red"], chip3d_m.inputs["Value"])

    # Strictly neutral world-space damp grime variation (zero color tint!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]
    n_var = nt.nodes.new("ShaderNodeTexNoise")
    n_var.inputs["Scale"].default_value = 1.6; n_var.inputs["Detail"].default_value = 5.0
    nt.links.new(pos, n_var.inputs["Vector"])
    v_rmp = nt.nodes.new("ShaderNodeMapRange")
    v_rmp.inputs["From Min"].default_value = 0.25; v_rmp.inputs["From Max"].default_value = 0.78
    v_rmp.inputs["To Min"].default_value = 0.58; v_rmp.inputs["To Max"].default_value = 0.84; v_rmp.clamp = True
    nt.links.new(n_var.outputs["Fac"], v_rmp.inputs["Value"])

    mix_d = nt.nodes.new("ShaderNodeMix"); mix_d.data_type = "RGBA"; mix_d.blend_type = "MULTIPLY"
    mix_d.inputs["Factor"].default_value = 1.0
    nt.links.new(ti_c.outputs["Color"], mix_d.inputs[6])
    nt.links.new(v_rmp.outputs["Result"], mix_d.inputs[7])

    # Raw broken grey aggregate concrete inside 3D displaced curb gouges (coarse speckled stone!)
    n_cmic = nt.nodes.new("ShaderNodeTexNoise")
    n_cmic.inputs["Scale"].default_value = 115.0; n_cmic.inputs["Detail"].default_value = 8.0
    n_cmic.inputs["Roughness"].default_value = 0.74
    nt.links.new(pos, n_cmic.inputs["Vector"])
    vor_agg = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_agg.inputs["Scale"].default_value = 180.0
    nt.links.new(pos, vor_agg.inputs["Vector"])
    cmic = nt.nodes.new("ShaderNodeMix"); cmic.data_type = "FLOAT"; cmic.inputs["Factor"].default_value = 0.5
    nt.links.new(n_cmic.outputs["Fac"], cmic.inputs[2])
    nt.links.new(vor_agg.outputs["Distance"], cmic.inputs[3])

    raw_conc_c = nt.nodes.new("ShaderNodeMix"); raw_conc_c.data_type = "RGBA"
    raw_conc_c.inputs[6].default_value = (0.068, 0.066, 0.062, 1.0)
    raw_conc_c.inputs[7].default_value = (0.215, 0.208, 0.194, 1.0)
    nt.links.new(cmic.outputs[0], raw_conc_c.inputs["Factor"])

    mix_3d_chip = nt.nodes.new("ShaderNodeMix"); mix_3d_chip.data_type = "RGBA"
    nt.links.new(chip3d_m.outputs["Result"], mix_3d_chip.inputs["Factor"])
    nt.links.new(mix_d.outputs[2], mix_3d_chip.inputs[6])
    nt.links.new(raw_conc_c.outputs[2], mix_3d_chip.inputs[7])
    nt.links.new(mix_3d_chip.outputs[2], bsdf.inputs["Base Color"])

    # Physical Water Fresnel on hazard curb so Shot 02 stays crisp charcoal/mustard (zero neon washout!)
    fres_cb = nt.nodes.new("ShaderNodeFresnel")
    fres_cb.inputs["IOR"].default_value = 1.333
    nt.links.new(geom.outputs["Normal"], fres_cb.inputs["Normal"])
    fres_cb_t = nt.nodes.new("ShaderNodeMapRange")
    fres_cb_t.inputs["From Min"].default_value = 0.04; fres_cb_t.inputs["From Max"].default_value = 0.16
    fres_cb_t.inputs["To Min"].default_value = 0.0; fres_cb_t.inputs["To Max"].default_value = 1.0; fres_cb_t.clamp = True
    nt.links.new(fres_cb.outputs["Fac"], fres_cb_t.inputs["Value"])

    # Wet storm curb roughness (0.20..0.42 painted, 0.44 rough broken raw concrete gouges!)
    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["From Min"].default_value = 0.14; rmp_r.inputs["From Max"].default_value = 0.56
    rmp_r.inputs["To Min"].default_value = 0.20; rmp_r.inputs["To Max"].default_value = 0.42; rmp_r.clamp = True
    nt.links.new(ti_r.outputs["Color"], rmp_r.inputs["Value"])

    mix_r_3d = nt.nodes.new("ShaderNodeMix"); mix_r_3d.data_type = "FLOAT"
    mix_r_3d.inputs[3].default_value = 0.46
    nt.links.new(chip3d_m.outputs["Result"], mix_r_3d.inputs["Factor"])
    nt.links.new(rmp_r.outputs["Result"], mix_r_3d.inputs[2])
    nt.links.new(mix_r_3d.outputs[0], bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        sp_cb = nt.nodes.new("ShaderNodeMapRange")
        sp_cb.inputs["From Min"].default_value = 0.0; sp_cb.inputs["From Max"].default_value = 1.0
        sp_cb.inputs["To Min"].default_value = 0.36; sp_cb.inputs["To Max"].default_value = 0.58; sp_cb.clamp = True
        nt.links.new(fres_cb_t.outputs["Result"], sp_cb.inputs["Value"])
        nt.links.new(sp_cb.outputs["Result"], bsdf.inputs["Specular IOR Level"])

    if "Coat Weight" in bsdf.inputs:
        # Glistening rain-drenched wet film over BOTH painted hazard stripes and broken concrete chips.
        cw_cb = nt.nodes.new("ShaderNodeMapRange")
        cw_cb.inputs["From Min"].default_value = 0.0; cw_cb.inputs["From Max"].default_value = 1.0
        cw_cb.inputs["To Min"].default_value = 0.88; cw_cb.inputs["To Max"].default_value = 0.99; cw_cb.clamp = True
        nt.links.new(fres_cb_t.outputs["Result"], cw_cb.inputs["Value"])

        cw_3d = nt.nodes.new("ShaderNodeMix"); cw_3d.data_type = "FLOAT"
        cw_3d.inputs[3].default_value = 0.86
        nt.links.new(chip3d_m.outputs["Result"], cw_3d.inputs["Factor"])
        nt.links.new(cw_cb.outputs["Result"], cw_3d.inputs[2])
        nt.links.new(cw_3d.outputs[0], bsdf.inputs["Coat Weight"])

        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.333

        cr_c = nt.nodes.new("ShaderNodeMapRange")
        cr_c.inputs["From Min"].default_value = 0.0; cr_c.inputs["From Max"].default_value = 1.0
        cr_c.inputs["To Min"].default_value = 0.062; cr_c.inputs["To Max"].default_value = 0.125; cr_c.clamp = True
        nt.links.new(chip3d_m.outputs["Result"], cr_c.inputs["Value"])
        nt.links.new(cr_c.outputs["Result"], bsdf.inputs["Coat Roughness"])

    # Heavy pitted crumbling concrete normal + chipped paint-film step + coarse fractured aggregate micro-bump!
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.6, 2.6, 2.6)
    nt.links.new(pos, mp.inputs["Vector"])
    nor_p = os.path.join(bkit.ASSETS_PH, "chipped_concrete", "chipped_concrete_nor_gl_2k.jpg")
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bkit._load_img(nor_p, "Non-Color")
    nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.90
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])

    bp_paint = nt.nodes.new("ShaderNodeBump")
    bp_paint.inputs["Strength"].default_value = 0.96
    bp_paint.inputs["Distance"].default_value = 0.0065
    nt.links.new(ti_b.outputs["Color"], bp_paint.inputs["Height"])
    nt.links.new(nm.outputs["Normal"], bp_paint.inputs["Normal"])

    bp_agg = nt.nodes.new("ShaderNodeBump")
    bp_agg.inputs["Strength"].default_value = 0.80
    bp_agg.inputs["Distance"].default_value = 0.0040
    nt.links.new(cmic.outputs[0], bp_agg.inputs["Height"])
    nt.links.new(bp_paint.outputs["Normal"], bp_agg.inputs["Normal"])
    nt.links.new(bp_agg.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        bp_coat_mic = nt.nodes.new("ShaderNodeBump")
        bp_coat_mic.inputs["Strength"].default_value = 0.44
        bp_coat_mic.inputs["Distance"].default_value = 0.0018
        nt.links.new(cmic.outputs[0], bp_coat_mic.inputs["Height"])
        nt.links.new(surface_bump(nt, ti_b.outputs["Color"], .0016, "STREET_curb_film"), bp_coat_mic.inputs["Normal"])
        nt.links.new(bp_coat_mic.outputs["Normal"], bsdf.inputs["Coat Normal"])
    return mat


def make_hk_drain_dsd_mat(name):
    """Dark wet rusted sand-cast iron nameplate shader with raised 3D embossed '渠務署 DSD' lettering!
    Pairs geometric 3D embossed vertex relief with 2048px hk_drain_dsd_{albedo,rough,bump}.png & foundry pitting!
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]

    ti_c = nt.nodes.new("ShaderNodeTexImage")
    ti_c.image = bkit._load_img(os.path.join(TEX_DIR, "hk_drain_dsd_albedo.png"), "sRGB")
    ti_r = nt.nodes.new("ShaderNodeTexImage")
    ti_r.image = bkit._load_img(os.path.join(TEX_DIR, "hk_drain_dsd_rough.png"), "Non-Color")
    ti_b = nt.nodes.new("ShaderNodeTexImage")
    ti_b.image = bkit._load_img(os.path.join(TEX_DIR, "hk_drain_dsd_bump.png"), "Non-Color")
    for ti in (ti_c, ti_r, ti_b):
        nt.links.new(tc.outputs["UV"], ti.inputs["Vector"])

    # Dark heavily corroded wet cast-iron nameplate (Base Color ~(0.035..0.048) linear — NOT satin pewter!)
    mul_dc = nt.nodes.new("ShaderNodeMix"); mul_dc.data_type = "RGBA"; mul_dc.blend_type = "MULTIPLY"
    mul_dc.inputs["Factor"].default_value = 1.0
    mul_dc.inputs[7].default_value = (0.56, 0.52, 0.49, 1.0)
    nt.links.new(ti_c.outputs["Color"], mul_dc.inputs[6])

    n_corr = nt.nodes.new("ShaderNodeTexNoise")
    n_corr.inputs["Scale"].default_value = 22.0; n_corr.inputs["Detail"].default_value = 8.0
    n_corr.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, n_corr.inputs["Vector"])

    vor_pit = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_pit.inputs["Scale"].default_value = 240.0
    nt.links.new(pos, vor_pit.inputs["Vector"])

    # Heavy dark ferric-oxide rust in recesses, foundry pits & corroded letter shoulders
    recess_m = nt.nodes.new("ShaderNodeMapRange")
    recess_m.inputs["From Min"].default_value = 0.22; recess_m.inputs["From Max"].default_value = 0.68
    recess_m.inputs["To Min"].default_value = 1.0; recess_m.inputs["To Max"].default_value = 0.35; recess_m.clamp = True
    nt.links.new(ti_b.outputs["Color"], recess_m.inputs["Value"])

    pit_speck = nt.nodes.new("ShaderNodeMapRange")
    pit_speck.inputs["From Min"].default_value = 0.0; pit_speck.inputs["From Max"].default_value = 0.42
    pit_speck.inputs["To Min"].default_value = 0.90; pit_speck.inputs["To Max"].default_value = 0.0; pit_speck.clamp = True
    nt.links.new(vor_pit.outputs["Distance"], pit_speck.inputs["Value"])

    rust_patch = remap(nt, n_corr.outputs["Fac"], 0.44, 0.72, 0.0, 0.68, smooth=True)
    rust_comb = nt.nodes.new("ShaderNodeMath"); rust_comb.operation = "MAXIMUM"
    nt.links.new(pit_speck.outputs["Result"], rust_comb.inputs[0])
    nt.links.new(rust_patch, rust_comb.inputs[1])

    rust_pit_f = nt.nodes.new("ShaderNodeMath"); rust_pit_f.operation = "MULTIPLY"
    nt.links.new(recess_m.outputs["Result"], rust_pit_f.inputs[0])
    nt.links.new(rust_comb.outputs["Value"], rust_pit_f.inputs[1])

    mix_dsd_rust = nt.nodes.new("ShaderNodeMix"); mix_dsd_rust.data_type = "RGBA"
    mix_dsd_rust.inputs[7].default_value = (0.048, 0.024, 0.014, 1.0)  # dark wet corroded iron-oxide rust
    nt.links.new(rust_pit_f.outputs["Value"], mix_dsd_rust.inputs["Factor"])
    nt.links.new(mul_dc.outputs[2], mix_dsd_rust.inputs[6])
    nt.links.new(mix_dsd_rust.outputs[2], bsdf.inputs["Base Color"])

    # Heavily corroded dark cast iron: Metallic ~0.72 on worn cast iron, dropping to 0.30 in rusty oxide pockets
    met_r = nt.nodes.new("ShaderNodeMapRange")
    met_r.inputs["From Min"].default_value = 0.28; met_r.inputs["From Max"].default_value = 0.80
    met_r.inputs["To Min"].default_value = 0.68; met_r.inputs["To Max"].default_value = 0.76; met_r.clamp = True
    nt.links.new(ti_b.outputs["Color"], met_r.inputs["Value"])
    met_rust = nt.nodes.new("ShaderNodeMix"); met_rust.data_type = "FLOAT"
    met_rust.inputs[3].default_value = 0.28
    nt.links.new(rust_pit_f.outputs["Value"], met_rust.inputs["Factor"])
    nt.links.new(met_r.outputs["Result"], met_rust.inputs[2])
    nt.links.new(met_rust.outputs[0], bsdf.inputs["Metallic"])

    # Roughness: dark corroded cast iron (~0.34 base, up to 0.56 in rusty cavities — NOT satin pewter!)
    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.inputs["From Min"].default_value = 0.22; rmp_r.inputs["From Max"].default_value = 0.68
    rmp_r.inputs["To Min"].default_value = 0.30; rmp_r.inputs["To Max"].default_value = 0.44; rmp_r.clamp = True
    nt.links.new(ti_r.outputs["Color"], rmp_r.inputs["Value"])
    r_rust = nt.nodes.new("ShaderNodeMix"); r_rust.data_type = "FLOAT"
    r_rust.inputs[3].default_value = 0.58
    nt.links.new(rust_pit_f.outputs["Value"], r_rust.inputs["Factor"])
    nt.links.new(rmp_r.outputs["Result"], r_rust.inputs[2])
    nt.links.new(r_rust.outputs[0], bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48

    if "Coat Weight" in bsdf.inputs:
        # Wet rain film over corroded cast iron: Coat ~0.65 (0.58..0.72), Coat Roughness 0.085..0.140
        cw_dsd = nt.nodes.new("ShaderNodeMapRange")
        cw_dsd.inputs["From Min"].default_value = 0.28; cw_dsd.inputs["From Max"].default_value = 0.82
        cw_dsd.inputs["To Min"].default_value = 0.58; cw_dsd.inputs["To Max"].default_value = 0.72; cw_dsd.clamp = True
        nt.links.new(ti_b.outputs["Color"], cw_dsd.inputs["Value"])
        nt.links.new(cw_dsd.outputs["Result"], bsdf.inputs["Coat Weight"])
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.333
        cr_dsd = nt.nodes.new("ShaderNodeMapRange")
        cr_dsd.inputs["From Min"].default_value = 0.28; cr_dsd.inputs["From Max"].default_value = 0.82
        cr_dsd.inputs["To Min"].default_value = 0.145; cr_dsd.inputs["To Max"].default_value = 0.085; cr_dsd.clamp = True
        nt.links.new(ti_b.outputs["Color"], cr_dsd.inputs["Value"])
        nt.links.new(cr_dsd.outputs["Result"], bsdf.inputs["Coat Roughness"])

    # Super-crisp raised embossed bump + heavy sand-cast corrosion pitting micro-bump
    bp_emb = nt.nodes.new("ShaderNodeBump")
    bp_emb.inputs["Strength"].default_value = 1.0
    bp_emb.inputs["Distance"].default_value = 0.0022
    nt.links.new(ti_b.outputs["Color"], bp_emb.inputs["Height"])

    bp_pit = nt.nodes.new("ShaderNodeBump")
    bp_pit.inputs["Strength"].default_value = 0.88
    bp_pit.inputs["Distance"].default_value = 0.0016
    nt.links.new(vor_pit.outputs["Distance"], bp_pit.inputs["Height"])
    nt.links.new(bp_emb.outputs["Normal"], bp_pit.inputs["Normal"])
    bp_corr = surface_bump(nt, n_corr.outputs["Fac"], 0.0014, "STREET_dsd_corrosion", bp_pit.outputs["Normal"], strength=0.72)
    nt.links.new(bp_corr, bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(surface_bump(nt, vor_pit.outputs["Distance"], .00075, "STREET_dsd_film",
                                  bp_emb.outputs["Normal"], strength=0.72), bsdf.inputs["Coat Normal"])
    return mat


def make_wet_asphalt_mat(name, is_alley=False, is_patch=False):
    """Damp aggregate substrate below an independent water interface."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, sep.inputs["Vector"])

    def load_asph(tex_id, scale):
        d = os.path.join(bkit.ASSETS_PH, tex_id)
        files = sorted(os.listdir(d))
        def fnd(ks):
            for k in ks:
                for f in files:
                    fl = f.lower()
                    if k in fl and (fl.endswith(".jpg") or fl.endswith(".png")):
                        return os.path.join(d, f)
            return None
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, 1.0)
        nt.links.new(pos, mp.inputs["Vector"])
        td = nt.nodes.new("ShaderNodeTexImage"); td.image = bkit._load_img(fnd(["diffuse", "diff"]), "sRGB")
        tr = nt.nodes.new("ShaderNodeTexImage"); tr.image = bkit._load_img(fnd(["rough"]), "Non-Color")
        for t in (td, tr):
            nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return td, tr

    td1, tr1 = load_asph("asphalt_02", 0.78 if not is_patch else 1.15)
    td2, tr2 = load_asph("asphalt_04", 0.56 if not is_patch else 0.88)

    n_mix = nt.nodes.new("ShaderNodeTexNoise")
    n_mix.inputs["Scale"].default_value = 0.34
    n_mix.inputs["Detail"].default_value = 6.0
    nt.links.new(pos, n_mix.inputs["Vector"])

    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = "RGBA"
    nt.links.new(n_mix.outputs["Fac"], mc.inputs["Factor"])
    nt.links.new(td1.outputs["Color"], mc.inputs[6])
    nt.links.new(td2.outputs["Color"], mc.inputs[7])

    mr = nt.nodes.new("ShaderNodeMix"); mr.data_type = "FLOAT"
    nt.links.new(n_mix.outputs["Fac"], mr.inputs["Factor"])
    nt.links.new(tr1.outputs["Color"], mr.inputs[2])
    nt.links.new(tr2.outputs["Color"], mr.inputs[3])

    dark = nt.nodes.new("ShaderNodeValToRGB")
    dark.color_ramp.elements[0].position = .05
    dark.color_ramp.elements[0].color = (.010, .010, .011, 1.)
    dark.color_ramp.elements[1].position = .45
    dark.color_ramp.elements[1].color = (.018, .018, .020, 1.)
    nt.links.new(mc.outputs[2], dark.inputs["Fac"])
    col_out = dark.outputs["Color"]

    # Charcoal aggregate varies mostly in slope, with sparse lighter facets.
    stone = nt.nodes.new("ShaderNodeTexVoronoi")
    stone.inputs["Scale"].default_value = 140. if not is_patch else 165.
    nt.links.new(pos, stone.inputs["Vector"])
    seed = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(stone.outputs["Color"], seed.inputs["Vector"])
    # Fracture the chip outlines instead of reproducing round Voronoi cells.
    fracture = nt.nodes.new("ShaderNodeTexNoise")
    fracture.inputs["Scale"].default_value = 195.
    fracture.inputs["Detail"].default_value = 2.
    nt.links.new(pos, fracture.inputs["Vector"])
    edges = nt.nodes.new("ShaderNodeMath")
    edges.operation = "ADD"
    nt.links.new(stone.outputs["Distance"], edges.inputs[0])
    nt.links.new(remap(nt, fracture.outputs["Fac"], .30, .70, -.34, .34), edges.inputs[1])
    facet = remap(nt, edges.outputs[0], .34, .59, 1., 0., smooth=True)
    quartz = nt.nodes.new("ShaderNodeMath")
    quartz.operation = "MULTIPLY"
    nt.links.new(facet, quartz.inputs[0])
    nt.links.new(remap(nt, seed.outputs["X"], .90, .99, 0., 1., smooth=True), quartz.inputs[1])
    mineral = nt.nodes.new("ShaderNodeMix")
    mineral.data_type = "RGBA"
    mineral.inputs[7].default_value = (.030, .031, .032, 1.)
    nt.links.new(quartz.outputs[0], mineral.inputs["Factor"])
    nt.links.new(col_out, mineral.inputs[6])
    col_out = mineral.outputs[2]

    # --- FADED, RAIN-WORN DASHED WHITE CENTER LANE MARKINGS (y=8.65, x=-30..+45, w=0.14m, 2.2m dash / 3.0m gap) ---
    paint_mask_sock = None
    white_dash_sock = None
    if not is_alley and not is_patch:
        sub_y = nt.nodes.new("ShaderNodeMath"); sub_y.operation = "SUBTRACT"; sub_y.inputs[1].default_value = 8.65
        nt.links.new(sep.outputs["Y"], sub_y.inputs[0])
        abs_y = nt.nodes.new("ShaderNodeMath"); abs_y.operation = "ABSOLUTE"
        nt.links.new(sub_y.outputs["Value"], abs_y.inputs[0])
        band_y = nt.nodes.new("ShaderNodeMapRange")
        band_y.inputs["From Min"].default_value = 0.074; band_y.inputs["From Max"].default_value = 0.084
        band_y.inputs["To Min"].default_value = 1.0; band_y.inputs["To Max"].default_value = 0.0; band_y.clamp = True
        nt.links.new(abs_y.outputs["Value"], band_y.inputs["Value"])

        # Gate strictly to x = -30..+45
        gate_x0 = nt.nodes.new("ShaderNodeMapRange")
        gate_x0.inputs["From Min"].default_value = -30.5; gate_x0.inputs["From Max"].default_value = -29.8
        gate_x0.inputs["To Min"].default_value = 0.0; gate_x0.inputs["To Max"].default_value = 1.0; gate_x0.clamp = True
        nt.links.new(sep.outputs["X"], gate_x0.inputs["Value"])
        gate_x1 = nt.nodes.new("ShaderNodeMapRange")
        gate_x1.inputs["From Min"].default_value = 44.8; gate_x1.inputs["From Max"].default_value = 45.5
        gate_x1.inputs["To Min"].default_value = 1.0; gate_x1.inputs["To Max"].default_value = 0.0; gate_x1.clamp = True
        nt.links.new(sep.outputs["X"], gate_x1.inputs["Value"])
        gate_x = nt.nodes.new("ShaderNodeMath"); gate_x.operation = "MULTIPLY"
        nt.links.new(gate_x0.outputs["Result"], gate_x.inputs[0])
        nt.links.new(gate_x1.outputs["Result"], gate_x.inputs[1])

        # 1.9m dashes / 1.9m gaps (period = 3.8m, add_x = 60.8 -> crisp dashes at x=-3.8..-1.9, 0.0..1.9, 3.8..5.7
        # framing cleanly right across Shot 04 in front of Hero Taxi 1 & down Shot 05 corridor!)
        add_x = nt.nodes.new("ShaderNodeMath"); add_x.operation = "ADD"; add_x.inputs[1].default_value = 60.8
        nt.links.new(sep.outputs["X"], add_x.inputs[0])
        mod_x = nt.nodes.new("ShaderNodeMath"); mod_x.operation = "MODULO"; mod_x.inputs[1].default_value = 3.8
        nt.links.new(add_x.outputs["Value"], mod_x.inputs[0])
        dash_x = nt.nodes.new("ShaderNodeMapRange")
        dash_x.inputs["From Min"].default_value = 1.86; dash_x.inputs["From Max"].default_value = 1.94
        dash_x.inputs["To Min"].default_value = 1.0; dash_x.inputs["To Max"].default_value = 0.0; dash_x.clamp = True
        nt.links.new(mod_x.outputs["Value"], dash_x.inputs["Value"])

        cl_m1 = nt.nodes.new("ShaderNodeMath"); cl_m1.operation = "MULTIPLY"
        nt.links.new(band_y.outputs["Result"], cl_m1.inputs[0])
        nt.links.new(dash_x.outputs["Result"], cl_m1.inputs[1])
        cl_mask = nt.nodes.new("ShaderNodeMath"); cl_mask.operation = "MULTIPLY"
        nt.links.new(cl_m1.outputs["Value"], cl_mask.inputs[0])
        nt.links.new(gate_x.outputs["Value"], cl_mask.inputs[1])

        # Distressed chipped road paint with dark coal-black bitumen aggregate biting through!
        n_wear = nt.nodes.new("ShaderNodeTexNoise")
        n_wear.inputs["Scale"].default_value = 4.8; n_wear.inputs["Detail"].default_value = 9.0
        n_wear.inputs["Roughness"].default_value = 0.74
        nt.links.new(pos, n_wear.inputs["Vector"])

        n_chip = nt.nodes.new("ShaderNodeTexNoise")
        n_chip.inputs["Scale"].default_value = 34.0; n_chip.inputs["Detail"].default_value = 9.0
        n_chip.inputs["Roughness"].default_value = 0.78
        nt.links.new(pos, n_chip.inputs["Vector"])

        wear_comb = nt.nodes.new("ShaderNodeMix"); wear_comb.data_type = "FLOAT"
        wear_comb.inputs["Factor"].default_value = 0.52
        nt.links.new(n_wear.outputs["Fac"], wear_comb.inputs[2])
        nt.links.new(n_chip.outputs["Fac"], wear_comb.inputs[3])

        # Sharp asphalt stone pebbles poking cleanly through chipped thermoplastic paint!
        grit_poke = nt.nodes.new("ShaderNodeMapRange")
        grit_poke.inputs["From Min"].default_value = 0.18; grit_poke.inputs["From Max"].default_value = 0.54
        grit_poke.inputs["To Min"].default_value = 0.34; grit_poke.inputs["To Max"].default_value = 1.0; grit_poke.clamp = True
        nt.links.new(stone.outputs["Distance"], grit_poke.inputs["Value"])

        wear_f = nt.nodes.new("ShaderNodeMapRange")
        wear_f.inputs["From Min"].default_value = 0.30; wear_f.inputs["From Max"].default_value = 0.54
        wear_f.inputs["To Min"].default_value = 0.18; wear_f.inputs["To Max"].default_value = 0.98; wear_f.clamp = True
        nt.links.new(wear_comb.outputs[0], wear_f.inputs["Value"])

        w_g = nt.nodes.new("ShaderNodeMath"); w_g.operation = "MULTIPLY"
        nt.links.new(wear_f.outputs["Result"], w_g.inputs[0])
        nt.links.new(grit_poke.outputs["Result"], w_g.inputs[1])

        w_paint = nt.nodes.new("ShaderNodeMath"); w_paint.operation = "MULTIPLY"
        nt.links.new(cl_mask.outputs["Value"], w_paint.inputs[0])
        nt.links.new(w_g.outputs["Value"], w_paint.inputs[1])
        white_dash_sock = w_paint.outputs["Value"]

        # Weathered Hong Kong double-yellow no-stopping curb lines:
        # - Far curb (y=12.48 & 12.62), cleanly broken across the Neon Alley mouth (x=-1.25..+2.85)!
        # - Near curb (y=4.76 & 4.90), gated outside Shot 02 hero puddle (|x| > 2.6) so Shot 02 stays pure dark bitumen
        #   while Shot 01 & Shot 05 corridor show crisp weathered double-yellow curb lines!
        def make_y_line(y_center, half_w=0.036):
            sy = nt.nodes.new("ShaderNodeMath"); sy.operation = "SUBTRACT"; sy.inputs[1].default_value = y_center
            nt.links.new(sep.outputs["Y"], sy.inputs[0])
            ay = nt.nodes.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"
            nt.links.new(sy.outputs["Value"], ay.inputs[0])
            rg = nt.nodes.new("ShaderNodeMapRange")
            rg.inputs["From Min"].default_value = half_w - 0.008; rg.inputs["From Max"].default_value = half_w + 0.008
            rg.inputs["To Min"].default_value = 1.0; rg.inputs["To Max"].default_value = 0.0; rg.clamp = True
            nt.links.new(ay.outputs["Value"], rg.inputs["Value"])
            return rg.outputs["Result"]

        # Far double-yellow (break across alley mouth x=-1.25..+2.85)
        dy_f1 = make_y_line(12.48, 0.036)
        dy_f2 = make_y_line(12.62, 0.036)
        ym_far = nt.nodes.new("ShaderNodeMath"); ym_far.operation = "MAXIMUM"
        nt.links.new(dy_f1, ym_far.inputs[0]); nt.links.new(dy_f2, ym_far.inputs[1])

        al_sub = nt.nodes.new("ShaderNodeMath"); al_sub.operation = "SUBTRACT"; al_sub.inputs[1].default_value = 0.80
        nt.links.new(sep.outputs["X"], al_sub.inputs[0])
        al_abs = nt.nodes.new("ShaderNodeMath"); al_abs.operation = "ABSOLUTE"
        nt.links.new(al_sub.outputs["Value"], al_abs.inputs[0])
        al_skip = nt.nodes.new("ShaderNodeMapRange")
        al_skip.inputs["From Min"].default_value = 1.98; al_skip.inputs["From Max"].default_value = 2.18
        al_skip.inputs["To Min"].default_value = 0.0; al_skip.inputs["To Max"].default_value = 1.0; al_skip.clamp = True
        nt.links.new(al_abs.outputs["Value"], al_skip.inputs["Value"])

        ym_far_g = nt.nodes.new("ShaderNodeMath"); ym_far_g.operation = "MULTIPLY"
        nt.links.new(ym_far.outputs["Value"], ym_far_g.inputs[0])
        nt.links.new(al_skip.outputs["Result"], ym_far_g.inputs[1])

        # Near double-yellow (gated strictly outside Shot 02 hero puddle x in [-2.6..+2.6]!)
        dy_n1 = make_y_line(4.76, 0.036)
        dy_n2 = make_y_line(4.90, 0.036)
        ym_near = nt.nodes.new("ShaderNodeMath"); ym_near.operation = "MAXIMUM"
        nt.links.new(dy_n1, ym_near.inputs[0]); nt.links.new(dy_n2, ym_near.inputs[1])

        ax_s2 = nt.nodes.new("ShaderNodeMath"); ax_s2.operation = "ABSOLUTE"
        nt.links.new(sep.outputs["X"], ax_s2.inputs[0])
        s2_skip = nt.nodes.new("ShaderNodeMapRange")
        s2_skip.inputs["From Min"].default_value = 2.45; s2_skip.inputs["From Max"].default_value = 2.95
        s2_skip.inputs["To Min"].default_value = 0.0; s2_skip.inputs["To Max"].default_value = 1.0; s2_skip.clamp = True
        nt.links.new(ax_s2.outputs["Value"], s2_skip.inputs["Value"])

        ym_near_g = nt.nodes.new("ShaderNodeMath"); ym_near_g.operation = "MULTIPLY"
        nt.links.new(ym_near.outputs["Value"], ym_near_g.inputs[0])
        nt.links.new(s2_skip.outputs["Result"], ym_near_g.inputs[1])

        ym_all = nt.nodes.new("ShaderNodeMath"); ym_all.operation = "MAXIMUM"
        nt.links.new(ym_far_g.outputs["Value"], ym_all.inputs[0])
        nt.links.new(ym_near_g.outputs["Value"], ym_all.inputs[1])

        y_wear = nt.nodes.new("ShaderNodeMath"); y_wear.operation = "MULTIPLY"
        nt.links.new(ym_all.outputs["Value"], y_wear.inputs[0])
        nt.links.new(w_g.outputs["Value"], y_wear.inputs[1])
        y_gate = nt.nodes.new("ShaderNodeMath"); y_gate.operation = "MULTIPLY"
        nt.links.new(y_wear.outputs["Value"], y_gate.inputs[0])
        nt.links.new(gate_x.outputs["Value"], y_gate.inputs[1])
        y_soft = nt.nodes.new("ShaderNodeMath"); y_soft.operation = "MULTIPLY"; y_soft.inputs[1].default_value = 0.84
        nt.links.new(y_gate.outputs["Value"], y_soft.inputs[0])
        yellow_line_sock = y_soft.outputs["Value"]

        pm_all = nt.nodes.new("ShaderNodeMath"); pm_all.operation = "MAXIMUM"
        nt.links.new(w_paint.outputs["Value"], pm_all.inputs[0])
        nt.links.new(yellow_line_sock, pm_all.inputs[1])
        paint_mask_sock = pm_all.outputs["Value"]
    else:
        yellow_line_sock = None

    # =====================================================================
    # AUTHENTIC KOWLOON STREET DIRT: GUTTER SILT, OIL DRIP TRACKS, TAR CRACKS!
    # =====================================================================
    # 1) DIRTY BROWN-OCHRE GUTTER SILT & STREET MUD (streamlined single-noise evaluation)
    mp_silt = nt.nodes.new("ShaderNodeMapping")
    mp_silt.inputs["Scale"].default_value = (0.75, 2.2, 1.0) if not is_alley else (2.2, 0.75, 1.0)
    nt.links.new(pos, mp_silt.inputs["Vector"])
    n_silt1 = nt.nodes.new("ShaderNodeTexNoise")
    n_silt1.inputs["Scale"].default_value = 1.35
    n_silt1.inputs["Detail"].default_value = 6.0
    n_silt1.inputs["Roughness"].default_value = 0.66
    n_silt1.inputs["Distortion"].default_value = 0.50
    nt.links.new(mp_silt.outputs["Vector"], n_silt1.inputs["Vector"])
    silt_sig = n_silt1.outputs["Fac"]

    if not is_alley:
        silt_near = nt.nodes.new("ShaderNodeMapRange")
        silt_near.inputs["From Min"].default_value = 4.60; silt_near.inputs["From Max"].default_value = 5.75
        silt_near.inputs["To Min"].default_value = 0.92; silt_near.inputs["To Max"].default_value = 0.0; silt_near.clamp = True
        nt.links.new(sep.outputs["Y"], silt_near.inputs["Value"])

        silt_far = nt.nodes.new("ShaderNodeMapRange")
        silt_far.inputs["From Min"].default_value = 11.95; silt_far.inputs["From Max"].default_value = 12.82
        silt_far.inputs["To Min"].default_value = 0.0; silt_far.inputs["To Max"].default_value = 0.90; silt_far.clamp = True
        nt.links.new(sep.outputs["Y"], silt_far.inputs["Value"])

        silt_gut = nt.nodes.new("ShaderNodeMath"); silt_gut.operation = "MAXIMUM"
        nt.links.new(silt_near.outputs["Result"], silt_gut.inputs[0])
        nt.links.new(silt_far.outputs["Result"], silt_gut.inputs[1])

        silt_gut_patch = nt.nodes.new("ShaderNodeMapRange")
        silt_gut_patch.inputs["From Min"].default_value = 0.42; silt_gut_patch.inputs["From Max"].default_value = 0.76
        silt_gut_patch.inputs["To Min"].default_value = 0.04; silt_gut_patch.inputs["To Max"].default_value = 0.30; silt_gut_patch.clamp = True
        nt.links.new(silt_sig, silt_gut_patch.inputs["Value"])

        silt_g_val = nt.nodes.new("ShaderNodeMath"); silt_g_val.operation = "MULTIPLY"
        nt.links.new(silt_gut.outputs["Value"], silt_g_val.inputs[0])
        nt.links.new(silt_gut_patch.outputs["Result"], silt_g_val.inputs[1])

        silt_mid = nt.nodes.new("ShaderNodeMapRange")
        silt_mid.inputs["From Min"].default_value = 0.62; silt_mid.inputs["From Max"].default_value = 0.84
        silt_mid.inputs["To Min"].default_value = 0.0; silt_mid.inputs["To Max"].default_value = 0.16; silt_mid.clamp = True
        nt.links.new(silt_sig, silt_mid.inputs["Value"])

        silt_all = nt.nodes.new("ShaderNodeMath"); silt_all.operation = "MAXIMUM"
        nt.links.new(silt_g_val.outputs["Value"], silt_all.inputs[0])
        nt.links.new(silt_mid.outputs["Result"], silt_all.inputs[1])
        silt_sock = silt_all.outputs["Value"]
    else:
        silt_al = nt.nodes.new("ShaderNodeMapRange")
        silt_al.inputs["From Min"].default_value = 0.56; silt_al.inputs["From Max"].default_value = 0.80
        silt_al.inputs["To Min"].default_value = 0.0; silt_al.inputs["To Max"].default_value = 0.25; silt_al.clamp = True
        nt.links.new(silt_sig, silt_al.inputs["Value"])
        silt_sock = silt_al.outputs["Result"]

    mix_silt = nt.nodes.new("ShaderNodeMix"); mix_silt.data_type = "RGBA"
    mix_silt.inputs[7].default_value = (0.010, 0.009, 0.008, 1.0)  # deep wet oil-black gutter silt (NEVER dusty clay!)
    nt.links.new(silt_sock, mix_silt.inputs["Factor"])
    nt.links.new(col_out, mix_silt.inputs[6])
    col_out = mix_silt.outputs[2]

    # 2) DARK DIESEL / OIL DRIP TRACKS & TIRE RUBBER SCUFFS DOWN LANE CENTERS (y ≈ 6.4, 9.6)
    oil_slick_sock = None
    if not is_alley:
        def lane_band(y_ctr, half_w):
            sy = nt.nodes.new("ShaderNodeMath"); sy.operation = "SUBTRACT"; sy.inputs[1].default_value = y_ctr
            nt.links.new(sep.outputs["Y"], sy.inputs[0])
            ay = nt.nodes.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"
            nt.links.new(sy.outputs["Value"], ay.inputs[0])
            rg = nt.nodes.new("ShaderNodeMapRange")
            rg.inputs["From Min"].default_value = 0.0; rg.inputs["From Max"].default_value = half_w
            rg.inputs["To Min"].default_value = 1.0; rg.inputs["To Max"].default_value = 0.0; rg.clamp = True
            nt.links.new(ay.outputs["Value"], rg.inputs["Value"])
            return rg.outputs["Result"]

        lb1 = lane_band(6.40, 0.92)
        lb2 = lane_band(9.60, 0.96)
        lb_all = nt.nodes.new("ShaderNodeMath"); lb_all.operation = "MAXIMUM"
        nt.links.new(lb1, lb_all.inputs[0])
        nt.links.new(lb2, lb_all.inputs[1])

        mp_oil = nt.nodes.new("ShaderNodeMapping")
        mp_oil.inputs["Scale"].default_value = (0.38, 1.55, 1.0)
        nt.links.new(pos, mp_oil.inputs["Vector"])
        n_oil = nt.nodes.new("ShaderNodeTexNoise")
        n_oil.inputs["Scale"].default_value = 1.65
        n_oil.inputs["Detail"].default_value = 5.0
        n_oil.inputs["Roughness"].default_value = 0.64
        n_oil.inputs["Distortion"].default_value = 0.55
        nt.links.new(mp_oil.outputs["Vector"], n_oil.inputs["Vector"])
        oil_sig = n_oil.outputs["Fac"]

        oil_r = nt.nodes.new("ShaderNodeMapRange")
        oil_r.inputs["From Min"].default_value = 0.40; oil_r.inputs["From Max"].default_value = 0.72
        oil_r.inputs["To Min"].default_value = 0.0; oil_r.inputs["To Max"].default_value = 0.76; oil_r.clamp = True
        nt.links.new(oil_sig, oil_r.inputs["Value"])

        oil_m = nt.nodes.new("ShaderNodeMath"); oil_m.operation = "MULTIPLY"
        nt.links.new(lb_all.outputs["Value"], oil_m.inputs[0])
        nt.links.new(oil_r.outputs["Result"], oil_m.inputs[1])

        mix_oil = nt.nodes.new("ShaderNodeMix"); mix_oil.data_type = "RGBA"
        mix_oil.inputs[7].default_value = (0.011, 0.011, 0.013, 1.0)  # grimy diesel/carbon oil stain
        nt.links.new(oil_m.outputs["Value"], mix_oil.inputs["Factor"])
        nt.links.new(col_out, mix_oil.inputs[6])
        col_out = mix_oil.outputs[2]

        # Tighter isolated greasy/iridescent oil slick spots inside lane centers
        slick_r = nt.nodes.new("ShaderNodeMapRange")
        slick_r.inputs["From Min"].default_value = 0.58; slick_r.inputs["From Max"].default_value = 0.76
        slick_r.inputs["To Min"].default_value = 0.0; slick_r.inputs["To Max"].default_value = 1.0; slick_r.clamp = True
        nt.links.new(oil_sig, slick_r.inputs["Value"])

        slick_m = nt.nodes.new("ShaderNodeMath"); slick_m.operation = "MULTIPLY"
        nt.links.new(lb_all.outputs["Value"], slick_m.inputs[0])
        nt.links.new(slick_r.outputs["Result"], slick_m.inputs[1])
        oil_slick_sock = slick_m.outputs["Value"]

    # 3) TAR-SEALED ALLIGATOR CRACKS (Voronoi DISTANCE_TO_EDGE Scale=1.6 & 4.2, domain-warped by Noise!)
    n_cwarp = nt.nodes.new("ShaderNodeTexNoise")
    n_cwarp.inputs["Scale"].default_value = 2.6
    n_cwarp.inputs["Detail"].default_value = 5.0
    n_cwarp.inputs["Roughness"].default_value = 0.60
    nt.links.new(pos, n_cwarp.inputs["Vector"])

    sub_cw = nt.nodes.new("ShaderNodeVectorMath"); sub_cw.operation = "SUBTRACT"
    sub_cw.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(n_cwarp.outputs["Color"], sub_cw.inputs[0])

    sc_cw = nt.nodes.new("ShaderNodeVectorMath"); sc_cw.operation = "SCALE"
    sc_cw.inputs["Scale"].default_value = 0.15
    nt.links.new(sub_cw.outputs["Vector"], sc_cw.inputs[0])

    pos_crk = nt.nodes.new("ShaderNodeVectorMath"); pos_crk.operation = "ADD"
    nt.links.new(pos, pos_crk.inputs[0])
    nt.links.new(sc_cw.outputs["Vector"], pos_crk.inputs[1])

    vor_crk1 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_crk1.feature = "DISTANCE_TO_EDGE"
    vor_crk1.inputs["Scale"].default_value = 1.6
    vor_crk1.inputs["Randomness"].default_value = 0.92
    nt.links.new(pos_crk.outputs["Vector"], vor_crk1.inputs["Vector"])

    crk1_m = nt.nodes.new("ShaderNodeMapRange")
    crk1_m.inputs["From Min"].default_value = 0.001; crk1_m.inputs["From Max"].default_value = 0.0055
    crk1_m.inputs["To Min"].default_value = 1.0; crk1_m.inputs["To Max"].default_value = 0.0; crk1_m.clamp = True
    nt.links.new(vor_crk1.outputs["Distance"], crk1_m.inputs["Value"])

    # Macro alligator crack cluster mask so sparse secondary cracks appear ONLY in localized worn zones
    n_czone = nt.nodes.new("ShaderNodeTexNoise")
    n_czone.inputs["Scale"].default_value = 0.36; n_czone.inputs["Detail"].default_value = 4.0
    nt.links.new(pos, n_czone.inputs["Vector"])

    czone_m = nt.nodes.new("ShaderNodeMapRange")
    czone_m.inputs["From Min"].default_value = 0.56; czone_m.inputs["From Max"].default_value = 0.72
    czone_m.inputs["To Min"].default_value = 0.0; czone_m.inputs["To Max"].default_value = 1.0; czone_m.clamp = True
    nt.links.new(n_czone.outputs["Fac"], czone_m.inputs["Value"])

    vor_crk2 = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_crk2.feature = "DISTANCE_TO_EDGE"
    vor_crk2.inputs["Scale"].default_value = 4.2
    vor_crk2.inputs["Randomness"].default_value = 0.94
    nt.links.new(pos_crk.outputs["Vector"], vor_crk2.inputs["Vector"])

    crk2_raw = nt.nodes.new("ShaderNodeMapRange")
    crk2_raw.inputs["From Min"].default_value = 0.001; crk2_raw.inputs["From Max"].default_value = 0.006
    crk2_raw.inputs["To Min"].default_value = 1.0; crk2_raw.inputs["To Max"].default_value = 0.0; crk2_raw.clamp = True
    nt.links.new(vor_crk2.outputs["Distance"], crk2_raw.inputs["Value"])

    crk2_m = nt.nodes.new("ShaderNodeMath"); crk2_m.operation = "MULTIPLY"
    nt.links.new(crk2_raw.outputs["Result"], crk2_m.inputs[0])
    nt.links.new(czone_m.outputs["Result"], crk2_m.inputs[1])

    # Break primary cracks cleanly with macro noise so they appear as authentic sparse road fractures
    crk1_brk = nt.nodes.new("ShaderNodeMapRange")
    crk1_brk.inputs["From Min"].default_value = 0.46; crk1_brk.inputs["From Max"].default_value = 0.62
    crk1_brk.inputs["To Min"].default_value = 0.0; crk1_brk.inputs["To Max"].default_value = 1.0; crk1_brk.clamp = True
    nt.links.new(n_czone.outputs["Fac"], crk1_brk.inputs["Value"])

    crk1_mod = nt.nodes.new("ShaderNodeMath"); crk1_mod.operation = "MULTIPLY"
    nt.links.new(crk1_m.outputs["Result"], crk1_mod.inputs[0])
    nt.links.new(crk1_brk.outputs["Result"], crk1_mod.inputs[1])

    crk_all = nt.nodes.new("ShaderNodeMath"); crk_all.operation = "MAXIMUM"
    nt.links.new(crk1_mod.outputs["Value"], crk_all.inputs[0])
    nt.links.new(crk2_m.outputs["Value"], crk_all.inputs[1])
    crack_sock = crk_all.outputs["Value"]

    # Hero sharp dark branching asphalt crack near Shot 02 gutter (warped organically by pos_crk!)
    if not is_alley and not is_patch:
        sep_cw = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(pos_crk.outputs["Vector"], sep_cw.inputs["Vector"])

        def _gutter_crack_seg(x_a, y_a, x_b, y_b, width_m=0.0085):
            # Signed distance to finite warped segment (x_a,y_a)->(x_b,y_b) using fast line equation + box gate
            dx, dy = x_b - x_a, y_b - y_a
            seg_len = math.hypot(dx, dy)
            nx, ny = -dy / seg_len, dx / seg_len
            tx, ty = dx / seg_len, dy / seg_len
            # d_perp = |(x - x_a)*nx + (y - y_a)*ny|
            sx = nt.nodes.new("ShaderNodeMath"); sx.operation = "SUBTRACT"; sx.inputs[1].default_value = x_a
            nt.links.new(sep_cw.outputs["X"], sx.inputs[0])
            sy = nt.nodes.new("ShaderNodeMath"); sy.operation = "SUBTRACT"; sy.inputs[1].default_value = y_a
            nt.links.new(sep_cw.outputs["Y"], sy.inputs[0])
            px_n = nt.nodes.new("ShaderNodeMath"); px_n.operation = "MULTIPLY"; px_n.inputs[1].default_value = nx
            nt.links.new(sx.outputs["Value"], px_n.inputs[0])
            py_n = nt.nodes.new("ShaderNodeMath"); py_n.operation = "MULTIPLY"; py_n.inputs[1].default_value = ny
            nt.links.new(sy.outputs["Value"], py_n.inputs[0])
            d_add = nt.nodes.new("ShaderNodeMath"); d_add.operation = "ADD"
            nt.links.new(px_n.outputs["Value"], d_add.inputs[0]); nt.links.new(py_n.outputs["Value"], d_add.inputs[1])
            d_abs = nt.nodes.new("ShaderNodeMath"); d_abs.operation = "ABSOLUTE"
            nt.links.new(d_add.outputs["Value"], d_abs.inputs[0])
            line_m = remap(nt, d_abs.outputs["Value"], width_m * 0.35, width_m, 1.0, 0.0, smooth=True)
            # t_along = (x - x_a)*tx + (y - y_a)*ty in [0, seg_len]
            px_t = nt.nodes.new("ShaderNodeMath"); px_t.operation = "MULTIPLY"; px_t.inputs[1].default_value = tx
            nt.links.new(sx.outputs["Value"], px_t.inputs[0])
            py_t = nt.nodes.new("ShaderNodeMath"); py_t.operation = "MULTIPLY"; py_t.inputs[1].default_value = ty
            nt.links.new(sy.outputs["Value"], py_t.inputs[0])
            t_add = nt.nodes.new("ShaderNodeMath"); t_add.operation = "ADD"
            nt.links.new(px_t.outputs["Value"], t_add.inputs[0]); nt.links.new(py_t.outputs["Value"], t_add.inputs[1])
            g0 = remap(nt, t_add.outputs["Value"], -0.02, 0.04, 0.0, 1.0, smooth=True)
            g1 = remap(nt, t_add.outputs["Value"], seg_len - 0.04, seg_len + 0.02, 1.0, 0.0, smooth=True)
            gm = nt.nodes.new("ShaderNodeMath"); gm.operation = "MULTIPLY"
            nt.links.new(g0, gm.inputs[0]); nt.links.new(g1, gm.inputs[1])
            out_m = nt.nodes.new("ShaderNodeMath"); out_m.operation = "MULTIPLY"
            nt.links.new(line_m, out_m.inputs[0]); nt.links.new(gm.outputs["Value"], out_m.inputs[1])
            return out_m.outputs["Value"]

        # Main sharp dark fracture emerging from curb gutter beside drain (-0.22, 4.70) -> (0.88, 5.18) + Y-branch -> (0.50, 4.72)
        hc_main = _gutter_crack_seg(-0.22, 4.70, 0.88, 5.18, width_m=0.0072)
        hc_fork = _gutter_crack_seg( 0.28, 4.92, 0.50, 4.72, width_m=0.0058)
        hc_both = nt.nodes.new("ShaderNodeMath"); hc_both.operation = "MAXIMUM"
        nt.links.new(hc_main, hc_both.inputs[0]); nt.links.new(hc_fork, hc_both.inputs[1])
        crk_hero = nt.nodes.new("ShaderNodeMath"); crk_hero.operation = "MAXIMUM"
        nt.links.new(crack_sock, crk_hero.inputs[0]); nt.links.new(hc_both.outputs["Value"], crk_hero.inputs[1])
        crack_sock = crk_hero.outputs["Value"]

    # For utility cold-patch slabs (is_patch=True): add hand-poured glossy black tar-sealant perimeter seam!
    if is_patch:
        tc_p = nt.nodes.new("ShaderNodeTexCoord")
        sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc_p.outputs["UV"], sep_uv.inputs["Vector"])
        # Distance from nearest UV edge (0 at perimeter, 0.5 at center)
        sub_u1 = nt.nodes.new("ShaderNodeMath"); sub_u1.operation = "SUBTRACT"; sub_u1.inputs[0].default_value = 1.0
        nt.links.new(sep_uv.outputs["X"], sub_u1.inputs[1])
        du = nt.nodes.new("ShaderNodeMath"); du.operation = "MINIMUM"
        nt.links.new(sep_uv.outputs["X"], du.inputs[0])
        nt.links.new(sub_u1.outputs["Value"], du.inputs[1])

        sub_v1 = nt.nodes.new("ShaderNodeMath"); sub_v1.operation = "SUBTRACT"; sub_v1.inputs[0].default_value = 1.0
        nt.links.new(sep_uv.outputs["Y"], sub_v1.inputs[1])
        dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "MINIMUM"
        nt.links.new(sep_uv.outputs["Y"], dv.inputs[0])
        nt.links.new(sub_v1.outputs["Value"], dv.inputs[1])

        dedge = nt.nodes.new("ShaderNodeMath"); dedge.operation = "MINIMUM"
        nt.links.new(du.outputs["Value"], dedge.inputs[0])
        nt.links.new(dv.outputs["Value"], dedge.inputs[1])

        tar_rim = nt.nodes.new("ShaderNodeMapRange")
        tar_rim.inputs["From Min"].default_value = 0.015; tar_rim.inputs["From Max"].default_value = 0.075
        tar_rim.inputs["To Min"].default_value = 1.0; tar_rim.inputs["To Max"].default_value = 0.0; tar_rim.clamp = True
        nt.links.new(dedge.outputs["Value"], tar_rim.inputs["Value"])

        crk_patch = nt.nodes.new("ShaderNodeMath"); crk_patch.operation = "MAXIMUM"
        nt.links.new(crack_sock, crk_patch.inputs[0])
        nt.links.new(tar_rim.outputs["Result"], crk_patch.inputs[1])
        crack_sock = crk_patch.outputs["Value"]

    mix_crk = nt.nodes.new("ShaderNodeMix"); mix_crk.data_type = "RGBA"
    mix_crk.inputs[7].default_value = (0.008, 0.008, 0.009, 1.0)  # near-black shiny bitumen tar-sealant!
    nt.links.new(crack_sock, mix_crk.inputs["Factor"])
    nt.links.new(col_out, mix_crk.inputs[6])
    col_out = mix_crk.outputs[2]

    # --- RESTORE WEATHERED FADED WHITE CENTER LANE DASHES (y=8.65) & DOUBLE-YELLOW CURB LINES ---
    if white_dash_sock is not None:
        # Grime-darkened worn off-white thermoplastic paint (crisp & readable in Shot 04, chipped stone biting through!)
        w_tint = nt.nodes.new("ShaderNodeMix"); w_tint.data_type = "RGBA"
        w_tint.inputs[6].default_value = (0.26, 0.255, 0.24, 1.0)
        w_tint.inputs[7].default_value = (0.42, 0.41, 0.38, 1.0)
        nt.links.new(n_mix.outputs["Fac"], w_tint.inputs["Factor"])

        mix_wd = nt.nodes.new("ShaderNodeMix"); mix_wd.data_type = "RGBA"
        nt.links.new(white_dash_sock, mix_wd.inputs["Factor"])
        nt.links.new(col_out, mix_wd.inputs[6])
        nt.links.new(w_tint.outputs[2], mix_wd.inputs[7])
        col_out = mix_wd.outputs[2]

    if yellow_line_sock is not None:
        mix_yl = nt.nodes.new("ShaderNodeMix"); mix_yl.data_type = "RGBA"
        mix_yl.inputs[7].default_value = (0.185, 0.122, 0.022, 1.0)  # rain-darkened weathered HK double-yellow curb paint
        nt.links.new(yellow_line_sock, mix_yl.inputs["Factor"])
        nt.links.new(col_out, mix_yl.inputs[6])
        col_out = mix_yl.outputs[2]

    # Multi-scale irregular puddle breakup + wheel-rut/crown variation so specular puddle pools
    # occupy ~25-32% in Shot 01, ~10-15% in Shot 04, ~14-18% in Shot 05, <=12% in Shot 06!
    mp_pud = nt.nodes.new("ShaderNodeMapping")
    mp_pud.inputs["Scale"].default_value = (0.62, 1.25, 1.0) if not is_alley else (1.25, 0.62, 1.0)
    nt.links.new(pos, mp_pud.inputs["Vector"])

    n_pud_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_pud_macro.inputs["Scale"].default_value = 0.34
    n_pud_macro.inputs["Detail"].default_value = 5.0
    n_pud_macro.inputs["Roughness"].default_value = 0.60
    n_pud_macro.inputs["Distortion"].default_value = 0.42
    nt.links.new(mp_pud.outputs["Vector"], n_pud_macro.inputs["Vector"])

    n_pud_med = nt.nodes.new("ShaderNodeTexNoise")
    n_pud_med.inputs["Scale"].default_value = 1.65
    n_pud_med.inputs["Detail"].default_value = 5.0
    n_pud_med.inputs["Roughness"].default_value = 0.66
    nt.links.new(pos, n_pud_med.inputs["Vector"])

    n_pud_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_pud_fine.inputs["Scale"].default_value = 5.2
    n_pud_fine.inputs["Detail"].default_value = 4.0
    n_pud_fine.inputs["Roughness"].default_value = 0.68
    nt.links.new(pos, n_pud_fine.inputs["Vector"])

    pud_m1 = nt.nodes.new("ShaderNodeMix"); pud_m1.data_type = "FLOAT"
    pud_m1.inputs["Factor"].default_value = 0.36
    nt.links.new(n_pud_macro.outputs["Fac"], pud_m1.inputs[2])
    nt.links.new(n_pud_med.outputs["Fac"], pud_m1.inputs[3])

    pud_noise = nt.nodes.new("ShaderNodeMix"); pud_noise.data_type = "FLOAT"
    pud_noise.inputs["Factor"].default_value = 0.22
    nt.links.new(pud_m1.outputs[0], pud_noise.inputs[2])
    nt.links.new(n_pud_fine.outputs["Fac"], pud_noise.inputs[3])

    # Restrained topographic bias: gutters + narrow wheel ruts - center crown drainage shedding!
    if not is_alley:
        gut_near = remap(nt, sep.outputs["Y"], 4.64, 5.46, 0.092, 0.0, smooth=True)
        gut_far = remap(nt, sep.outputs["Y"], 11.98, 12.76, 0.0, 0.088, smooth=True)
        topo_bias = nt.nodes.new("ShaderNodeMath"); topo_bias.operation = "MAXIMUM"
        nt.links.new(gut_near, topo_bias.inputs[0])
        nt.links.new(gut_far, topo_bias.inputs[1])
        bias_sock = topo_bias.outputs["Value"]

        # Narrow subtle wheel-rut basins (y ≈ 6.15, 7.65, 9.65, 11.15) — never flood entire carriageway!
        for y_rut in WHEEL_RUTS:
            sy_r = nt.nodes.new("ShaderNodeMath"); sy_r.operation = "SUBTRACT"; sy_r.inputs[1].default_value = y_rut
            nt.links.new(sep.outputs["Y"], sy_r.inputs[0])
            ay_r = nt.nodes.new("ShaderNodeMath"); ay_r.operation = "ABSOLUTE"
            nt.links.new(sy_r.outputs["Value"], ay_r.inputs[0])
            rut_b = remap(nt, ay_r.outputs["Value"], 0.04, 0.36, 0.068, 0.0, smooth=True)
            mx_b = nt.nodes.new("ShaderNodeMath"); mx_b.operation = "MAXIMUM"
            nt.links.new(bias_sock, mx_b.inputs[0])
            nt.links.new(rut_b, mx_b.inputs[1])
            bias_sock = mx_b.outputs["Value"]

        # Raised road crown center (y ≈ 8.70) sheds standing water so dark damp asphalt crowns break glare!
        sy_cr = nt.nodes.new("ShaderNodeMath"); sy_cr.operation = "SUBTRACT"; sy_cr.inputs[1].default_value = 8.70
        nt.links.new(sep.outputs["Y"], sy_cr.inputs[0])
        ay_cr = nt.nodes.new("ShaderNodeMath"); ay_cr.operation = "ABSOLUTE"
        nt.links.new(sy_cr.outputs["Value"], ay_cr.inputs[0])
        crown_shed = remap(nt, ay_cr.outputs["Value"], 0.0, 1.35, -0.048, 0.0, smooth=True)
        add_cr = nt.nodes.new("ShaderNodeMath"); add_cr.operation = "ADD"
        nt.links.new(bias_sock, add_cr.inputs[0]); nt.links.new(crown_shed, add_cr.inputs[1])
        bias_sock = add_cr.outputs["Value"]

        # Preserve localized Shot 02 gutter puddle pocket right beside the DSD drain (x ≈ 0.48, y ≈ 5.16)
        if not is_patch:
            dx_s2 = nt.nodes.new("ShaderNodeMath"); dx_s2.operation = "SUBTRACT"; dx_s2.inputs[1].default_value = 0.48
            nt.links.new(sep.outputs["X"], dx_s2.inputs[0])
            dx_n = nt.nodes.new("ShaderNodeMath"); dx_n.operation = "DIVIDE"; dx_n.inputs[1].default_value = 1.05
            nt.links.new(dx_s2.outputs["Value"], dx_n.inputs[0])
            dx_sq = nt.nodes.new("ShaderNodeMath"); dx_sq.operation = "MULTIPLY"
            nt.links.new(dx_n.outputs["Value"], dx_sq.inputs[0]); nt.links.new(dx_n.outputs["Value"], dx_sq.inputs[1])

            dy_s2 = nt.nodes.new("ShaderNodeMath"); dy_s2.operation = "SUBTRACT"; dy_s2.inputs[1].default_value = 5.16
            nt.links.new(sep.outputs["Y"], dy_s2.inputs[0])
            dy_n = nt.nodes.new("ShaderNodeMath"); dy_n.operation = "DIVIDE"; dy_n.inputs[1].default_value = 0.46
            nt.links.new(dy_s2.outputs["Value"], dy_n.inputs[0])
            dy_sq = nt.nodes.new("ShaderNodeMath"); dy_sq.operation = "MULTIPLY"
            nt.links.new(dy_n.outputs["Value"], dy_sq.inputs[0]); nt.links.new(dy_n.outputs["Value"], dy_sq.inputs[1])

            d2_s2 = nt.nodes.new("ShaderNodeMath"); d2_s2.operation = "ADD"
            nt.links.new(dx_sq.outputs["Value"], d2_s2.inputs[0]); nt.links.new(dy_sq.outputs["Value"], d2_s2.inputs[1])
            s2_boost = remap(nt, d2_s2.outputs["Value"], 0.0, 1.35, 0.042, 0.0, smooth=True)
            add_s2 = nt.nodes.new("ShaderNodeMath"); add_s2.operation = "ADD"
            nt.links.new(bias_sock, add_s2.inputs[0]); nt.links.new(s2_boost, add_s2.inputs[1])
            bias_sock = add_s2.outputs["Value"]
        else:
            # Raised utility cold-patches shed standing water
            sub_p = nt.nodes.new("ShaderNodeMath"); sub_p.operation = "SUBTRACT"; sub_p.inputs[1].default_value = 0.08
            nt.links.new(bias_sock, sub_p.inputs[0])
            bias_sock = sub_p.outputs["Value"]
    else:
        # Alley central drainage channel
        sx_a = nt.nodes.new("ShaderNodeMath"); sx_a.operation = "SUBTRACT"; sx_a.inputs[1].default_value = 0.80
        nt.links.new(sep.outputs["X"], sx_a.inputs[0])
        ax_a = nt.nodes.new("ShaderNodeMath"); ax_a.operation = "ABSOLUTE"
        nt.links.new(sx_a.outputs["Value"], ax_a.inputs[0])
        bias_sock = remap(nt, ax_a.outputs["Value"], 0.0, 1.15, 0.075, 0.0, smooth=True)

    pud_sig = nt.nodes.new("ShaderNodeMath"); pud_sig.operation = "ADD"
    nt.links.new(pud_noise.outputs[0], pud_sig.inputs[0])
    nt.links.new(bias_sock, pud_sig.inputs[1])

    # Narrow irregular puddle pools vs dark rough damp asphalt crowns!
    signal = pud_sig.outputs[0]
    basin_sock = None
    if is_patch:
        drainage = nt.nodes.new("ShaderNodeMath")
        drainage.operation = "MINIMUM"
        nt.links.new(signal, drainage.inputs[0])
        nt.links.new(remap(nt, tar_rim.outputs["Result"], 0., 1., .480, .645), drainage.inputs[1])
        signal = drainage.outputs[0]
    if not is_alley and not is_patch:
        # Guarantee a water surface over level Shot 02 gutter basin floors (preserving Shot 02 optical realism!).
        basin = nt.nodes.new("ShaderNodeAttribute")
        basin.attribute_name = "STREET_basin"
        basin_sock = basin.outputs["Fac"]
        floor = nt.nodes.new("ShaderNodeMath")
        floor.operation = "MAXIMUM"
        nt.links.new(signal, floor.inputs[0])
        nt.links.new(remap(nt, basin_sock, 0., 1., .460, .665), floor.inputs[1])
        signal = floor.outputs[0]
    # Narrowed puddle smoothstep (0.545..0.605) so bright specular pools sit cleanly inside dark rough damp crowns!
    puddle_mask = remap(nt, signal, .545, .605, 0.0, 1.0, smooth=True)
    puddle_mask.node.name = "STREET_puddle_mask"

    # Submerged binder absorbs slightly more light. Waves never modulate its color.
    pud_dark_sc = nt.nodes.new("ShaderNodeVectorMath"); pud_dark_sc.operation = "SCALE"
    nt.links.new(col_out, pud_dark_sc.inputs[0])
    nt.links.new(remap(nt, puddle_mask, 0.0, 1.0, 1.0, 0.85), pud_dark_sc.inputs["Scale"])
    nt.links.new(pud_dark_sc.outputs[0], bsdf.inputs["Base Color"])

    bsdf.inputs["IOR"].default_value = 1.38
    # Keep damp tarmac base specular active for gritty stone sparkle, fading smoothly under standing puddles.
    nt.links.new(remap(nt, puddle_mask, .0, .82, .34, .10), bsdf.inputs["Specular IOR Level"])
    bsdf.inputs["Coat IOR"].default_value = 1.333

    # --- RESOLVED MULTI-SCALE WET TARMAC & GRAZING RIPPLE OCTAVES (3.6/m, 9.5/m, 24/m, 68/m, 165/m) ---
    # Mid-Scale Octave M1 (3.6/m, ~28 cm undulating wet tarmac): RESOLVES CLEANLY at 5-18m grazing angles!
    wet_mid_4 = nt.nodes.new("ShaderNodeTexNoise")
    wet_mid_4.inputs["Scale"].default_value = 3.6
    wet_mid_4.inputs["Detail"].default_value = 1.0
    wet_mid_4.inputs["Roughness"].default_value = 0.58
    wet_mid_4.inputs["Distortion"].default_value = 0.18
    nt.links.new(pos, wet_mid_4.inputs["Vector"])

    # Mid-Scale Octave M2 (9.5/m, ~10.5 cm coarse rain-ripple & tarmac roll): shatters grazing neon reflections!
    wet_mid_9 = nt.nodes.new("ShaderNodeTexNoise")
    wet_mid_9.inputs["Scale"].default_value = 9.5
    wet_mid_9.inputs["Detail"].default_value = 1.0
    wet_mid_9.inputs["Roughness"].default_value = 0.58
    nt.links.new(pos, wet_mid_9.inputs["Vector"])

    # Octave A (24/m, ~4.2 cm tarmac gravel undulations)
    tarmac_mac = nt.nodes.new("ShaderNodeTexNoise")
    tarmac_mac.inputs["Scale"].default_value = 24.0
    tarmac_mac.inputs["Detail"].default_value = 0.5
    nt.links.new(pos, tarmac_mac.inputs["Vector"])

    # Octave B (68/m, ~1.5 cm angular crushed-stone pebbles)
    agg_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    agg_vor.inputs["Scale"].default_value = 68.0
    agg_vor.inputs["Randomness"].default_value = 0.92
    nt.links.new(pos, agg_vor.inputs["Vector"])

    # Octave C (165/m, ~6 mm fine mineral aggregate for close-up Shot 02 & Shot 05 foreground)
    agg_fine = nt.nodes.new("ShaderNodeTexNoise")
    agg_fine.inputs["Scale"].default_value = 165.0
    agg_fine.inputs["Detail"].default_value = 1.5
    agg_fine.inputs["Roughness"].default_value = 0.62
    nt.links.new(pos, agg_fine.inputs["Vector"])

    def wet_range(texture, damp, submerged):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "FLOAT"
        nt.links.new(puddle_mask, mix.inputs["Factor"])
        for i, limits in enumerate((damp, submerged), 2):
            nt.links.new(remap(nt, texture, .25, .85, *limits), mix.inputs[i])
        return mix.outputs[0]

    # Damp rough asphalt crowns: Coat 0.16..0.30, Roughness 0.30..0.46, Coat Roughness 0.125..0.180
    # Specular standing puddle pools: Coat 0.94..1.00, Roughness 0.14..0.22, Coat Roughness 0.025..0.055
    coat = wet_range(mr.outputs[0], (.30, .16), (1.00, .94))
    if oil_slick_sock is not None:
        coat_oil = nt.nodes.new("ShaderNodeMix"); coat_oil.data_type = "FLOAT"
        coat_oil.inputs[3].default_value = 0.88
        oil_c_f = nt.nodes.new("ShaderNodeMath"); oil_c_f.operation = "MULTIPLY"
        oil_c_f.inputs[1].default_value = 0.28
        nt.links.new(oil_slick_sock, oil_c_f.inputs[0])
        nt.links.new(oil_c_f.outputs["Value"], coat_oil.inputs["Factor"])
        nt.links.new(coat, coat_oil.inputs[2])
        coat = coat_oil.outputs[0]
    nt.links.new(coat, bsdf.inputs["Coat Weight"])
    rough_sock = wet_range(mr.outputs[0], (.30, .46), (.14, .22))

    # Slightly higher roughness on worn road markings outside puddles so chipped lane dashes read crisply
    if paint_mask_sock is not None:
        dry_paint = nt.nodes.new("ShaderNodeMath"); dry_paint.operation = "MULTIPLY"
        nt.links.new(paint_mask_sock, dry_paint.inputs[0])
        nt.links.new(remap(nt, puddle_mask, 0.0, 0.65, 1.0, 0.0), dry_paint.inputs[1])
        mix_pr = nt.nodes.new("ShaderNodeMix"); mix_pr.data_type = "FLOAT"
        mix_pr.inputs[3].default_value = 0.58
        nt.links.new(dry_paint.outputs["Value"], mix_pr.inputs["Factor"])
        nt.links.new(rough_sock, mix_pr.inputs[2])
        rough_sock = mix_pr.outputs[0]
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])

    # Discontinuous wet Coat Roughness (0.125..0.180 rough damp crowns, 0.025..0.055 crisp puddle pools)
    coat_rough = wet_range(mr.outputs[0], (.125, .180), (.025, .055))
    if oil_slick_sock is not None:
        cr_oil = nt.nodes.new("ShaderNodeMix"); cr_oil.data_type = "FLOAT"
        cr_oil.inputs[3].default_value = 0.032
        oil_r_f = nt.nodes.new("ShaderNodeMath"); oil_r_f.operation = "MULTIPLY"
        oil_r_f.inputs[1].default_value = 0.28
        nt.links.new(oil_slick_sock, oil_r_f.inputs[0])
        nt.links.new(oil_r_f.outputs["Value"], cr_oil.inputs["Factor"])
        nt.links.new(coat_rough, cr_oil.inputs[2])
        coat_rough = cr_oil.outputs[0]
        if "Coat Tint" in bsdf.inputs:
            # Very subtle iridescent petrol/motor-oil sheen inside lane-center oil slick spots
            n_iri = nt.nodes.new("ShaderNodeTexNoise")
            n_iri.inputs["Scale"].default_value = 3.5; n_iri.inputs["Detail"].default_value = 3.0
            nt.links.new(pos, n_iri.inputs["Vector"])
            iri_col = nt.nodes.new("ShaderNodeValToRGB")
            iri_col.color_ramp.elements[0].position = 0.30
            iri_col.color_ramp.elements[0].color = (0.86, 0.96, 1.00, 1.0)
            iri_col.color_ramp.elements[1].position = 0.70
            iri_col.color_ramp.elements[1].color = (1.00, 0.87, 0.95, 1.0)
            nt.links.new(n_iri.outputs["Fac"], iri_col.inputs["Fac"])
            iri_f = nt.nodes.new("ShaderNodeMath"); iri_f.operation = "MULTIPLY"
            iri_f.inputs[1].default_value = 0.22
            nt.links.new(oil_slick_sock, iri_f.inputs[0])
            ct_mix = nt.nodes.new("ShaderNodeMix"); ct_mix.data_type = "RGBA"
            ct_mix.inputs[6].default_value = (1.0, 1.0, 1.0, 1.0)
            nt.links.new(iri_f.outputs["Value"], ct_mix.inputs["Factor"])
            nt.links.new(iri_col.outputs["Color"], ct_mix.inputs[7])
            nt.links.new(ct_mix.outputs[2], bsdf.inputs["Coat Tint"])
    nt.links.new(coat_rough, bsdf.inputs["Coat Roughness"])

    # --- UNIFIED COAT NORMAL + SHADING NORMAL CHAIN (SHATTERED GRAZING SPARKLE + CRISP SHOT 02 BASINS!) ---
    # High-contrast multi-scale bump shatters grazing reflections across Shots 01, 04, 05, 06 into
    # glittering high-frequency micro-contrast (adjP90 >= 22-34!) while damping cleanly to ~0.04 inside
    # Shot 02's 3 level `STREET_basin` impact-ring pools!
    mid4_str = remap(nt, puddle_mask, 0.0, 1.0, 0.96, 0.72, smooth=True)
    mid9_str = remap(nt, puddle_mask, 0.0, 1.0, 0.96, 0.74, smooth=True)
    coat_mac_str = remap(nt, puddle_mask, 0.0, 1.0, 0.92, 0.46, smooth=True)
    coat_vor_str = remap(nt, puddle_mask, 0.0, 1.0, 0.86, 0.38, smooth=True)
    coat_fin_str = remap(nt, puddle_mask, 0.0, 1.0, 0.64, 0.20, smooth=True)
    bf_c = None
    if basin_sock is not None:
        bf_c = remap(nt, basin_sock, 0.12, 0.72, 0.0, 1.0, smooth=True)
        def _damp_in_basin(sig, floor_val):
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs[3].default_value = floor_val
            nt.links.new(bf_c, mx.inputs["Factor"]); nt.links.new(sig, mx.inputs[2])
            return mx.outputs[0]
        mid4_str = _damp_in_basin(mid4_str, 0.04)
        mid9_str = _damp_in_basin(mid9_str, 0.05)
        coat_mac_str = _damp_in_basin(coat_mac_str, 0.05)
        coat_vor_str = _damp_in_basin(coat_vor_str, 0.05)
        coat_fin_str = _damp_in_basin(coat_fin_str, 0.04)

    coat_n = surface_bump(nt, wet_mid_4.outputs["Fac"], 0.0085, "STREET_wet_mid_4m", strength=mid4_str)
    coat_n = surface_bump(nt, wet_mid_9.outputs["Fac"], 0.0062, "STREET_wet_mid_9m", coat_n, strength=mid9_str)
    coat_n = surface_bump(nt, tarmac_mac.outputs["Fac"], 0.0058, "STREET_coat_tarmac_macro", coat_n, strength=coat_mac_str)
    coat_n = surface_bump(nt, agg_vor.outputs["Distance"], 0.0036, "STREET_coat_aggregate", coat_n, strength=coat_vor_str)
    coat_n = surface_bump(nt, agg_fine.outputs["Fac"], 0.0018, "STREET_coat_fine_grit", coat_n, strength=coat_fin_str)

    # Subtle thermoplastic paint-thickness edge on worn center dashes
    if white_dash_sock is not None:
        coat_n = surface_bump(nt, white_dash_sock, 0.0014, "STREET_paint_step", coat_n, strength=0.48)

    # Tar-crack crevice interruption in the wet asphalt & clearcoat film (includes Shot 02 hero branching crack!)
    recess = remap(nt, crack_sock, 0.0, 1.0, 1.0, 0.0)
    coat_crk_str = remap(nt, puddle_mask, 0.0, 1.0, 0.78, 0.28, smooth=True)
    coat_n = surface_bump(nt, recess, 0.0030, "N_asphalt", coat_n, strength=coat_crk_str)

    # Pure keyframed rain_time (1..1800, ZERO Python drivers!) for puddle raindrop impact rings & capillary motion
    rain_t = nt.nodes.new("ShaderNodeValue")
    rain_t.name = "rain_time"
    animate_shader_value(nt, rain_t.name, f"{name}_rain_time", val_end=59.96666667)

    # Animated 4D capillary rain ripples across all shallow puddles & Shot 02 basins
    cap = nt.nodes.new("ShaderNodeTexNoise")
    cap.noise_dimensions = "4D"
    cap.inputs["Scale"].default_value = 88.0
    cap.inputs["Detail"].default_value = 0.5
    nt.links.new(pos, cap.inputs["Vector"])
    nt.links.new(remap(nt, rain_t.outputs[0], 0.0, 60.0, 0.0, 3.2), cap.inputs["W"])
    cap_str = remap(nt, puddle_mask, .08, .60, .24, 1.0, smooth=True)
    coat_n = surface_bump(nt, cap.outputs["Fac"], .00135, "STREET_puddle_capillary", coat_n, strength=cap_str)
    cap_dist = remap(nt, n_pud_med.outputs["Fac"], .32, .68, .00115, .00150)
    if bf_c is not None:
        # Keep Shot 02 basin capillary amplitude crisp & subtle so hero concentric rings dominate!
        cap_bs = nt.nodes.new("ShaderNodeMix"); cap_bs.data_type = "FLOAT"; cap_bs.inputs[3].default_value = 0.00078
        nt.links.new(bf_c, cap_bs.inputs["Factor"]); nt.links.new(cap_dist, cap_bs.inputs[2])
        cap_dist = cap_bs.outputs[0]
    nt.links.new(cap_dist, coat_n.node.inputs["Distance"])

    # World-space concentric raindrop ripple breakup across ALL carriageway puddles (outside Shot 02 hero basins)
    # so grazing puddle pools in Shots 01, 04, 05, 06 shatter with real rain-impact sparkle!
    vor_rain = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_rain.inputs["Scale"].default_value = 3.2
    vor_rain.inputs["Randomness"].default_value = 0.96
    nt.links.new(pos, vor_rain.inputs["Vector"])
    vr_seed = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vor_rain.outputs["Color"], vr_seed.inputs["Vector"])
    vr_k = nt.nodes.new("ShaderNodeMath"); vr_k.operation = "MULTIPLY"; vr_k.inputs[1].default_value = 38.0
    nt.links.new(vor_rain.outputs["Distance"], vr_k.inputs[0])
    vr_tm = nt.nodes.new("ShaderNodeMath"); vr_tm.operation = "MULTIPLY"; vr_tm.inputs[1].default_value = 4.2
    nt.links.new(rain_t.outputs[0], vr_tm.inputs[0])
    vr_ph = nt.nodes.new("ShaderNodeMath"); vr_ph.operation = "ADD"
    nt.links.new(vr_tm.outputs["Value"], vr_ph.inputs[0])
    nt.links.new(remap(nt, vr_seed.outputs["X"], 0.0, 1.0, 0.0, 6.283), vr_ph.inputs[1])
    vr_arg = nt.nodes.new("ShaderNodeMath"); vr_arg.operation = "SUBTRACT"
    nt.links.new(vr_k.outputs["Value"], vr_arg.inputs[0])
    nt.links.new(vr_ph.outputs["Value"], vr_arg.inputs[1])
    vr_sin = nt.nodes.new("ShaderNodeMath"); vr_sin.operation = "SINE"
    nt.links.new(vr_arg.outputs["Value"], vr_sin.inputs[0])
    vr_env = remap(nt, vor_rain.outputs["Distance"], 0.04, 0.36, 1.0, 0.0, smooth=True)
    vr_wave = nt.nodes.new("ShaderNodeMath"); vr_wave.operation = "MULTIPLY"
    nt.links.new(vr_sin.outputs["Value"], vr_wave.inputs[0])
    nt.links.new(vr_env, vr_wave.inputs[1])
    vr_str = remap(nt, puddle_mask, 0.15, 0.72, 0.0, 0.85, smooth=True)
    if bf_c is not None:
        vr_nob = nt.nodes.new("ShaderNodeMix"); vr_nob.data_type = "FLOAT"; vr_nob.inputs[3].default_value = 0.0
        nt.links.new(bf_c, vr_nob.inputs["Factor"]); nt.links.new(vr_str, vr_nob.inputs[2])
        vr_str = vr_nob.outputs[0]
    coat_n = surface_bump(nt, vr_wave.outputs["Value"], 0.0020, "STREET_road_rain_rings", coat_n, strength=vr_str)

    if not is_alley and not is_patch:
        rings = add_hero_concentric_ripples(nt, pos, rain_t.outputs[0])
        ring_str = remap(nt, puddle_mask, 0.18, 0.72, 0.0, 0.92, smooth=True)
        coat_n = surface_bump(nt, rings, .00038, "STREET_impact_waves", coat_n, strength=ring_str)

    # Bind Coat Normal == Normal 1:1 so Cycles' Denoising Normal AOV preserves EVERY crisp wet-tarmac sparkle & raindrop ring!
    nt.links.new(coat_n, bsdf.inputs["Coat Normal"])
    nt.links.new(coat_n, bsdf.inputs["Normal"])
    return mat


def make_cast_iron_mat(name):
    """Multi-layer wet cast-iron shader for HK road gully drain & manhole:
    - Wet dark polished cast-iron top edges (normal.z high) catching subtle neon glints
    - Dark rusty-umber recesses along vertical rib walls & crevices
    - Pitted sand-cast metal micro-bump + Poly Haven rusty_metal_02 normal
    """
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pos = geom.outputs["Position"]
    nor = geom.outputs["Normal"]
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nor, sep_n.inputs["Vector"])

    # Top face polish mask (top surfaces of ribs & frame are traffic-worn dark iron; side slots are rusty!)
    top_m = nt.nodes.new("ShaderNodeMapRange")
    top_m.inputs["From Min"].default_value = 0.45; top_m.inputs["From Max"].default_value = 0.92
    top_m.inputs["To Min"].default_value = 0.0; top_m.inputs["To Max"].default_value = 1.0; top_m.clamp = True
    nt.links.new(sep_n.outputs["Z"], top_m.inputs["Value"])

    # World-space sand-cast pitting & rust mottling
    n_rust = nt.nodes.new("ShaderNodeTexNoise")
    n_rust.inputs["Scale"].default_value = 14.0; n_rust.inputs["Detail"].default_value = 8.0
    n_rust.inputs["Roughness"].default_value = 0.65
    nt.links.new(pos, n_rust.inputs["Vector"])

    n_pit = nt.nodes.new("ShaderNodeTexVoronoi")
    n_pit.inputs["Scale"].default_value = 165.0
    nt.links.new(pos, n_pit.inputs["Vector"])

    # Load Poly Haven rusty_metal_02 diffuse & normal
    d = os.path.join(bkit.ASSETS_PH, "rusty_metal_02")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.8, 2.8, 2.8)
    nt.links.new(pos, mp.inputs["Vector"])

    # Heavily corroded dark wet cast iron (Base Color ~(0.045, 0.042, 0.040), Metallic 0.72, Roughness 0.34, Coat 0.65!)
    col_rust = nt.nodes.new("ShaderNodeValToRGB")
    col_rust.color_ramp.elements[0].position = 0.25
    col_rust.color_ramp.elements[0].color = (0.026, 0.024, 0.022, 1.0)  # deep corroded charcoal iron in vertical slots
    col_rust.color_ramp.elements[1].position = 0.74
    col_rust.color_ramp.elements[1].color = (0.042, 0.036, 0.030, 1.0)  # oxidized dark cast iron
    nt.links.new(n_rust.outputs["Fac"], col_rust.inputs["Fac"])

    mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (0.046, 0.043, 0.040, 1.0)  # dark wet corroded cast-iron bar crowns (NOT satin pewter!)
    nt.links.new(top_m.outputs["Result"], mix_c.inputs["Factor"])
    nt.links.new(col_rust.outputs["Color"], mix_c.inputs[6])

    # Heavy rusty edge wear & corroded iron-oxide mottling inside foundry pits and rib shoulders
    pit_sp = nt.nodes.new("ShaderNodeMapRange")
    pit_sp.inputs["From Min"].default_value = 0.0; pit_sp.inputs["From Max"].default_value = 0.40
    pit_sp.inputs["To Min"].default_value = 0.95; pit_sp.inputs["To Max"].default_value = 0.0; pit_sp.clamp = True
    nt.links.new(n_pit.outputs["Distance"], pit_sp.inputs["Value"])

    rust_gate = nt.nodes.new("ShaderNodeMapRange")
    rust_gate.inputs["From Min"].default_value = 0.36; rust_gate.inputs["From Max"].default_value = 0.72
    rust_gate.inputs["To Min"].default_value = 0.35; rust_gate.inputs["To Max"].default_value = 1.00; rust_gate.clamp = True
    nt.links.new(n_rust.outputs["Fac"], rust_gate.inputs["Value"])

    edge_rust = remap(nt, sep_n.outputs["Z"], 0.35, 0.88, 0.72, 0.18, smooth=True)
    rust_pit_m = nt.nodes.new("ShaderNodeMath"); rust_pit_m.operation = "MAXIMUM"
    rp_mul = nt.nodes.new("ShaderNodeMath"); rp_mul.operation = "MULTIPLY"
    nt.links.new(pit_sp.outputs["Result"], rp_mul.inputs[0])
    nt.links.new(rust_gate.outputs["Result"], rp_mul.inputs[1])
    re_mul = nt.nodes.new("ShaderNodeMath"); re_mul.operation = "MULTIPLY"
    nt.links.new(edge_rust, re_mul.inputs[0])
    nt.links.new(remap(nt, n_rust.outputs["Fac"], 0.42, 0.74, 0.0, 0.75, smooth=True), re_mul.inputs[1])
    nt.links.new(rp_mul.outputs["Value"], rust_pit_m.inputs[0])
    nt.links.new(re_mul.outputs["Value"], rust_pit_m.inputs[1])

    mix_pit_rust = nt.nodes.new("ShaderNodeMix"); mix_pit_rust.data_type = "RGBA"
    mix_pit_rust.inputs[7].default_value = (0.052, 0.026, 0.015, 1.0)  # dark wet corroded ferric-oxide rust
    nt.links.new(rust_pit_m.outputs["Value"], mix_pit_rust.inputs["Factor"])
    nt.links.new(mix_c.outputs[2], mix_pit_rust.inputs[6])
    nt.links.new(mix_pit_rust.outputs[2], bsdf.inputs["Base Color"])

    # Dark corroded cast-iron Metallic = 0.72 on bare iron (0.68 slots -> 0.76 bar crowns, 0.28 in rusty oxide!)
    mix_met = nt.nodes.new("ShaderNodeMix"); mix_met.data_type = "FLOAT"
    mix_met.inputs[2].default_value = 0.68
    mix_met.inputs[3].default_value = 0.76
    nt.links.new(top_m.outputs["Result"], mix_met.inputs["Factor"])
    met_rust = nt.nodes.new("ShaderNodeMix"); met_rust.data_type = "FLOAT"
    met_rust.inputs[3].default_value = 0.28
    nt.links.new(rust_pit_m.outputs["Value"], met_rust.inputs["Factor"])
    nt.links.new(mix_met.outputs[0], met_rust.inputs[2])
    nt.links.new(met_rust.outputs[0], bsdf.inputs["Metallic"])

    # Roughness: dark corroded cast iron (~0.34 bar crowns, 0.44 slots, 0.58 rusty pits — NOT satin pewter!)
    r_top = nt.nodes.new("ShaderNodeMapRange")
    r_top.inputs["From Min"].default_value = 0.2; r_top.inputs["From Max"].default_value = 0.8
    r_top.inputs["To Min"].default_value = 0.31; r_top.inputs["To Max"].default_value = 0.42; r_top.clamp = True
    nt.links.new(n_rust.outputs["Fac"], r_top.inputs["Value"])

    mix_r = nt.nodes.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"
    mix_r.inputs[2].default_value = 0.46
    nt.links.new(top_m.outputs["Result"], mix_r.inputs["Factor"])
    nt.links.new(r_top.outputs["Result"], mix_r.inputs[3])
    r_corr = nt.nodes.new("ShaderNodeMix"); r_corr.data_type = "FLOAT"
    r_corr.inputs[3].default_value = 0.58
    nt.links.new(rust_pit_m.outputs["Value"], r_corr.inputs["Factor"])
    nt.links.new(mix_r.outputs[0], r_corr.inputs[2])
    nt.links.new(r_corr.outputs[0], bsdf.inputs["Roughness"])

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat IOR"].default_value = 1.333
        nt.links.new(remap(nt, rust_pit_m.outputs[0], 0., .65, .70, .58), bsdf.inputs["Coat Weight"])
        nt.links.new(remap(nt, n_rust.outputs["Fac"], .30, .68, .085, .145), bsdf.inputs["Coat Roughness"])

    # Oxide remains heavily pitted under a wet rain film spanning the corroded iron cavities.
    nor_p = os.path.join(d, "rusty_metal_02_nor_gl_2k.jpg")
    base_nor = None
    if os.path.isfile(nor_p):
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bkit._load_img(nor_p, "Non-Color")
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.92
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        base_nor = nm.outputs["Normal"]

    pit_height = remap(nt, rust_pit_m.outputs[0], 0., .62, 1., 0.)
    normal = surface_bump(nt, pit_height, .0020, "STREET_iron_cavities", base_nor)
    normal = surface_bump(nt, n_rust.outputs["Fac"], .0024, "STREET_foundry_scale", normal)
    nt.links.new(normal, bsdf.inputs["Normal"])
    nt.links.new(surface_bump(nt, n_rust.outputs["Fac"], .0011, "STREET_rib_film"), bsdf.inputs["Coat Normal"])
    return mat


def make_leaf_mat(idx):
    """Realistic damp curled dark-olive/brown autumn leaf shader (soft botanical damp sheen, ZERO plastic glare!)."""
    mat = bpy.data.materials.new(f"STREET_wet_leaf_{idx}")
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    ti = nt.nodes.new("ShaderNodeTexImage")
    ti.image = bkit._load_img(os.path.join(TEX_DIR, f"hk_drain_leaf_{idx}.png"), "sRGB")
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = bkit._load_img(os.path.join(TEX_DIR, f"hk_drain_leaf_{idx}_bump.png"), "Non-Color")
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["IOR"].default_value = 1.38

    # Soft organic damp leaf roughness (0.38..0.54) broken up by leaf veins + moisture blotches
    n_moist = nt.nodes.new("ShaderNodeTexNoise")
    n_moist.inputs["Scale"].default_value = 18.0
    n_moist.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n_moist.inputs["Vector"])

    r_leaf = nt.nodes.new("ShaderNodeMapRange")
    r_leaf.inputs["From Min"].default_value = 0.20; r_leaf.inputs["From Max"].default_value = 0.80
    r_leaf.inputs["To Min"].default_value = 0.28; r_leaf.inputs["To Max"].default_value = 0.44; r_leaf.clamp = True
    nt.links.new(tb.outputs["Color"], r_leaf.inputs["Value"])
    nt.links.new(r_leaf.outputs["Result"], bsdf.inputs["Roughness"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.08
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.003
    if "Coat Weight" in bsdf.inputs:
        cw_l = nt.nodes.new("ShaderNodeMapRange")
        cw_l.inputs["From Min"].default_value = 0.25; cw_l.inputs["From Max"].default_value = 0.78
        cw_l.inputs["To Min"].default_value = 0.82; cw_l.inputs["To Max"].default_value = 0.92; cw_l.clamp = True
        nt.links.new(n_moist.outputs["Fac"], cw_l.inputs["Value"])
        nt.links.new(cw_l.outputs["Result"], bsdf.inputs["Coat Weight"])
        if "Coat IOR" in bsdf.inputs:
            bsdf.inputs["Coat IOR"].default_value = 1.333
        cr_l = nt.nodes.new("ShaderNodeMapRange")
        cr_l.inputs["From Min"].default_value = 0.25; cr_l.inputs["From Max"].default_value = 0.78
        cr_l.inputs["To Min"].default_value = 0.12; cr_l.inputs["To Max"].default_value = 0.075; cr_l.clamp = True
        nt.links.new(n_moist.outputs["Fac"], cr_l.inputs["Value"])
        nt.links.new(cr_l.outputs["Result"], bsdf.inputs["Coat Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0022
    nt.links.new(tb.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Coat Normal"])
    return mat


def _add_curb_block_to_bm(bm, uvl, xa_g, xb_g, y_inner, y_outer, zt, zb, is_near, mode="stripe", chip_col_layer=None):
    """Append one smoothly rounded bullnose concrete HK curb block into bmesh with exact 1:1 metric UV mapping!
    - For `stripe` mode: exact 1.28m (U) x 0.32m (V) metric UVs -> crisp 45-deg diagonal yellow/black hazard stripes!
    - For Shot 02 hero curb blocks (x overlapping -1.2..+1.6): fine X (~1.6cm) + top-face Y subdivision sculpting
      ACTUAL 3D DISPLACED / CHIPPED CONCRETE GOUGES along the top edge (y=4.48..4.64, x=-0.8..+1.2) and writing
      vertex color `curb_chip` so broken gouges expose rough raw grey aggregate concrete chunks!
    """
    r = 0.022
    is_shot02_hero = is_near and (xb_g > -1.3 and xa_g < 1.7)
    is_hero = is_near and (xb_g > -2.5 and xa_g < 3.5)

    if is_near:
        yc = y_outer - r
        zc = zt - r
        if is_shot02_hero:
            # Fine top-face subdivision (5 strips across y_inner..yc + bullnose arc) for real 3D chunked gouges!
            prof = [
                (y_inner, zt),
                (y_inner + (yc - y_inner) * 0.25, zt),
                (y_inner + (yc - y_inner) * 0.50, zt),
                (y_inner + (yc - y_inner) * 0.75, zt),
                (yc, zt),
                (yc + r * math.sin(math.pi * 0.167), zc + r * math.cos(math.pi * 0.167)),
                (yc + r * math.sin(math.pi * 0.333), zc + r * math.cos(math.pi * 0.333)),
                (y_outer, zc),
                (y_outer, zc - 0.032),
                (y_outer, zb),
                (y_inner, zb),
            ]
            v_coords = [0.00, 0.110, 0.220, 0.330, 0.440, 0.475, 0.510, 0.545, 0.645, 1.00, 1.00]
            smooth_ks = (4, 5, 6)
        else:
            prof = [
                (y_inner, zt),
                (yc, zt),
                (yc + r * math.sin(math.pi * 0.167), zc + r * math.cos(math.pi * 0.167)),
                (yc + r * math.sin(math.pi * 0.333), zc + r * math.cos(math.pi * 0.333)),
                (y_outer, zc),
                (y_outer, zb),
                (y_inner, zb),
            ]
            v_coords = [0.00, 0.440, 0.475, 0.510, 0.545, 1.00, 1.00]
            smooth_ks = (1, 2, 3)
    else:
        yc = y_inner + r
        zc = zt - r
        prof = [
            (y_outer, zt),
            (yc, zt),
            (yc - r * math.sin(math.pi * 0.167), zc + r * math.cos(math.pi * 0.167)),
            (yc - r * math.sin(math.pi * 0.333), zc + r * math.cos(math.pi * 0.333)),
            (y_inner, zc),
            (y_inner, zb),
            (y_outer, zb),
        ]
        v_coords = [0.00, 0.440, 0.475, 0.510, 0.545, 1.00, 1.00]
        smooth_ks = (1, 2, 3)

    if is_shot02_hero:
        n_sub = max(12, int(round((xb_g - xa_g) / 0.016)))
    elif is_hero:
        n_sub = max(1, int(round((xb_g - xa_g) / 0.065)))
    else:
        n_sub = 1
    xs_sub = [xa_g + (xb_g - xa_g) * (i / float(n_sub)) for i in range(n_sub + 1)]

    # Art-directed 3D chunked concrete gouges along Shot 02 hazard curb (x = -1.2..+1.3, y = 4.48..4.64)
    # Matching 02_hk_v2_pavement_shoes.png: big spalled raw concrete corner right beside the DSD drain (x1=-0.37)!
    # Format: (cx, rx, side, depth_z, depth_y, y_reach)
    hero_gouges = [
        (-0.24, 0.165, "front", 0.020, 0.026, 0.105),  # Hero spalled concrete corner right next to DSD drain.
        ( 0.26, 0.115, "front", 0.015, 0.018, 0.078),  # Rugged bullnose chip on center yellow/black stripe!
        ( 0.72, 0.095, "front", 0.013, 0.016, 0.068),  # Center-right curb edge gouge!
        ( 1.08, 0.110, "front", 0.015, 0.018, 0.078),  # Deep right-side curb edge gouge!
        (-0.42, 0.095, "back",  0.009, 0.000, 0.048),  # Crumbled back top edge meeting yellow tactile strip!
        ( 0.68, 0.105, "back",  0.010, 0.000, 0.052),  # Back edge broken concrete notch!
    ]

    rings = []
    ring_chips = []
    for xi, px in enumerate(xs_sub):
        ring = []
        chips = []
        for ki, (py, pz) in enumerate(prof):
            dy_chip, dz_chip, chip_amt = 0.0, 0.0, 0.0
            if is_shot02_hero and ki < len(prof) - 2:
                # Jagged rock-fracture multi-frequency noise for realistic broken aggregate facets
                j1 = math.sin(px * 43.7 + py * 61.3 + ki * 1.9)
                j2 = math.cos(px * 97.1 - py * 83.5)
                j3 = math.sin(px * 173.0 + py * 131.0)
                jag = 0.62 + 0.24 * j1 + 0.16 * j2 + 0.10 * j3  # ~0.2..1.1 jagged chunk modulation

                for gcx, grx, gside, gdz, gdy, gy_reach in hero_gouges:
                    dx_n = abs(px - gcx) / grx
                    if dx_n < 1.15:
                        wx = max(0.0, 1.0 - (dx_n * dx_n))
                        if gside == "front":
                            # Affects bullnose & outer top face (y_outer - gy_reach .. y_outer) and upper face (pz > zc - 0.035)
                            wy = max(0.0, 1.0 - max(0.0, (y_outer - py) / gy_reach))
                            wz = 1.0 if pz >= zc - 0.005 else max(0.0, 1.0 - (zc - pz) / 0.036)
                            w = wx * (wy ** 1.25) * wz * max(0.15, jag)
                            if w > 0.02:
                                dz_chip -= gdz * w
                                dy_chip -= gdy * w * (1.0 if ki >= 4 else 0.35)
                                chip_amt = max(chip_amt, min(1.0, w * 1.85))
                        else:
                            # Affects back top edge (y_inner .. y_inner + gy_reach)
                            wy = max(0.0, 1.0 - max(0.0, (py - y_inner) / gy_reach))
                            wz = 1.0 if pz >= zt - 0.004 else 0.0
                            w = wx * (wy ** 1.35) * wz * max(0.15, jag)
                            if w > 0.02:
                                dz_chip -= gdz * w
                                dy_chip += 0.005 * w
                                chip_amt = max(chip_amt, min(1.0, w * 1.75))

                # Continuous organic micro-spalling along the hero bullnose so zero CAD-straight lines remain
                if ki in (4, 5, 6, 7):
                    w1 = math.sin(px * 19.3 + ki * 1.4) * math.cos(px * 7.7 - 0.5)
                    w2 = math.sin(px * 41.0 - ki * 0.8)
                    spall = max(0.0, w1 * 0.7 + w2 * 0.3 - 0.12)
                    dz_chip -= 0.0050 * spall
                    dy_chip -= 0.0042 * spall
                    chip_amt = max(chip_amt, min(0.75, spall * 0.90))
            elif is_hero and ki in (1, 2, 3, 4):
                w1 = math.sin(px * 19.3 + ki * 1.4) * math.cos(px * 7.7 - 0.5)
                w2 = math.sin(px * 41.0 - ki * 0.8)
                spall = max(0.0, w1 * 0.7 + w2 * 0.3 - 0.15)
                dz_chip = -0.0055 * spall
                dy_chip = -0.0045 * spall
                chip_amt = min(0.65, spall * 0.80)
            elif is_hero and ki == 0:
                spall_b = max(0.0, math.sin(px * 23.0 + 1.2) * math.cos(px * 11.0) - 0.25)
                dz_chip = -0.0032 * spall_b

            ring.append(bm.verts.new((px, py + dy_chip, pz + dz_chip)))
            chips.append(chip_amt)
        rings.append(ring)
        ring_chips.append(chips)

    n_prof = len(prof)
    for si in range(n_sub):
        r_a, r_b = rings[si], rings[si + 1]
        c_a, c_b = ring_chips[si], ring_chips[si + 1]
        u0 = xs_sub[si] / 1.28
        u1 = xs_sub[si + 1] / 1.28
        for k in range(n_prof):
            kn = (k + 1) % n_prof
            if is_near:
                f = bm.faces.new((r_a[k], r_b[k], r_b[kn], r_a[kn]))
                c_vals = (c_a[k], c_b[k], c_b[kn], c_a[kn])
            else:
                f = bm.faces.new((r_b[k], r_a[k], r_a[kn], r_b[kn]))
                c_vals = (c_b[k], c_a[k], c_a[kn], c_b[kn])
            # Keep broken 3D chipped facets crisp/faceted (flat-shaded where deeply chipped, smooth on intact bullnose!)
            is_chipped_face = max(c_vals) > 0.22
            f.smooth = (k in smooth_ks) and (not is_chipped_face)
            f.loops[0][uvl].uv = (u0, v_coords[k])
            f.loops[1][uvl].uv = (u1, v_coords[k])
            f.loops[2][uvl].uv = (u1, v_coords[kn])
            f.loops[3][uvl].uv = (u0, v_coords[kn])
            if chip_col_layer is not None:
                for li, lp in enumerate(f.loops):
                    cv = c_vals[li]
                    lp[chip_col_layer] = (cv, cv, 0.0, 1.0)

    fa = bm.faces.new(rings[0][::-1] if is_near else rings[0])
    fb = bm.faces.new(rings[-1] if is_near else rings[-1][::-1])
    for fe in (fa, fb):
        fe.smooth = False
        for lp in fe.loops:
            lp[uvl].uv = (0.04, 0.04)
            if chip_col_layer is not None:
                lp[chip_col_layer] = (0.0, 0.0, 0.0, 1.0)


def build_curb_blocks(col, y_inner, y_outer, x_start, x_end, mat_stripe, mat_plain, is_near=True, alley_gap=None):
    """Segmented rounded-bullnose concrete HK curb blocks (y = 4.48..4.64 on near sidewalk):
    - Continuous 45-deg DIAGONAL chipped yellow/black hazard curb blocks across -12..+14 with 3D chunked concrete gouges!
    - Plain weathered wet concrete kerb blocks far out.
    """
    segs = []
    if is_near:
        x = x_start
        while x < -12.0 - 1e-3:
            nx = min(-12.0, x + 3.2)
            segs.append((x, nx, "plain"))
            x = nx
        x = -12.0
        while x < 14.0 - 1e-3:
            nx = min(14.0, x + 1.12)
            segs.append((x, nx, "stripe"))
            x = nx
        x = 14.0
        while x < x_end - 1e-3:
            nx = min(x_end, x + 3.2)
            segs.append((x, nx, "plain"))
            x = nx
    else:
        x = x_start
        while x < x_end - 1e-3:
            step = 1.20 if -10.0 <= x <= 12.0 else 3.2
            nx = min(x_end, x + step)
            segs.append((x, nx, "plain"))
            x = nx

    bms = {"stripe": bmesh.new(), "plain": bmesh.new()}
    uvs = {k: bm.loops.layers.uv.new("UVMap") for k, bm in bms.items()}
    chips = {k: bm.loops.layers.color.new("curb_chip") for k, bm in bms.items()}

    for xa, xb, kind in segs:
        cx = 0.5 * (xa + xb)
        if alley_gap and alley_gap[0] < cx < alley_gap[1]:
            continue
        gap = 0.004
        xa_g, xb_g = xa + gap, xb - gap
        if xb_g <= xa_g + 0.02:
            continue
        zt = ground.z(cx, y_inner - 0.04 if is_near else y_outer + 0.04) + 0.005
        zb = L.ROAD["z"] - 0.06
        _add_curb_block_to_bm(bms[kind], uvs[kind], xa_g, xb_g, y_inner, y_outer, zt, zb, is_near, mode=kind, chip_col_layer=chips[kind])

    tag = "near" if is_near else "far"
    mats = {"stripe": mat_stripe, "plain": mat_plain}
    for kind, bm in bms.items():
        if not bm.faces:
            bm.free()
            continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"STREET_curb_{tag}_{kind}_me")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats[kind])
        o = bpy.data.objects.new(f"STREET_curb_{tag}_{kind}", me)
        col.objects.link(o)


def build_hk_tactile_strip(col, mat_tactile, mat_seam):
    """Shallow authentic 3-row HK mustard tactile blister strip (21 cm deep: y=4.27..4.48, x=-2.0..+2.0).
    19 square 210x210mm concrete tiles (3x3 raised beveled blisters per tile, 70mm isotropic pitch)
    letting 3D wet Eco-Pavers step right up to y=4.27 cleanly!
    """
    x_start = -2.0
    y0, y1 = 4.27, 4.48
    n_tiles = 19
    tile_w, tile_d = 4.0 / n_tiles, y1 - y0
    gap = 0.00175
    bevel = 0.0040
    slab_lift = 0.0020  # Flush at ground.z + 2mm (zero clipping with boots or curb!)
    slab_skirt = -0.012

    # 1) Dark wet mortar bedding strip underneath the tiles so 2mm tile seams are solid dark grooves
    bm_bed = bmesh.new()
    bx_pts = [x_start + (n_tiles * tile_w) * (i / 22.0) for i in range(23)]
    by_pts = [y0 + tile_d * (j / 4.0) for j in range(5)]
    top_g = [[bm_bed.verts.new((px, py, ground.z(px, py) - 0.0020)) for px in bx_pts] for py in by_pts]
    for j in range(len(by_pts) - 1):
        for i in range(len(bx_pts) - 1):
            f = bm_bed.faces.new((top_g[j][i], top_g[j][i + 1], top_g[j + 1][i + 1], top_g[j + 1][i]))
            f.smooth = False
    bmesh.ops.recalc_face_normals(bm_bed, faces=bm_bed.faces)
    me_bed = bpy.data.meshes.new("STREET_tactile_bed_me")
    bm_bed.to_mesh(me_bed)
    bm_bed.free()
    me_bed.materials.append(mat_seam)
    col.objects.link(bpy.data.objects.new("STREET_tactile_bed", me_bed))

    # Cast domes into the deck.
    rng = random.Random(202602)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    col_layer = bm.loops.layers.color.new("tactile_attr")

    def set_face_attrs(f, uv_fn, attr_fn):
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = uv_fn(co)
            r, g, b = attr_fn(co)
            lp[col_layer] = (r, g, b, 1.0)

    for ti in range(n_tiles):
        tx0 = x_start + ti * tile_w
        tx1 = tx0 + tile_w
        tile_seed = rng.random()
        # Subtle natural ±0.35mm per-tile micro-settlement (still strictly flush within ±0.35mm of ground.z+2mm!)
        tile_dz = rng.uniform(-0.00035, 0.00035)

        # Tile inner deck coordinates & beveled outer lip coordinates
        ix0, ix1 = tx0 + gap + bevel, tx1 - gap - bevel
        iy0, iy1 = y0 + gap + bevel, y1 - gap - bevel
        ox0, ox1 = tx0 + gap, tx1 - gap
        oy0, oy1 = y0 + gap, y1 - gap

        # Short perimeter edges let local chips break up the bevel.
        nx_d, ny_d = 20, 20
        deck_xs = [ox0, ix0] + [ix0 + (ix1 - ix0) * (k / float(nx_d)) for k in range(1, nx_d)] + [ix1, ox1]
        deck_ys = [oy0, iy0] + [iy0 + (iy1 - iy0) * (k / float(ny_d)) for k in range(1, ny_d)] + [iy1, oy1]
        nxs, nys = len(deck_xs), len(deck_ys)

        v_deck = [[None] * nxs for _ in range(nys)]
        v_skirt = [[None] * nxs for _ in range(nys)]
        for j, py in enumerate(deck_ys):
            for i, px in enumerate(deck_xs):
                is_outer = (i in (0, nxs - 1)) or (j in (0, nys - 1))
                # Organic chipped concrete micro-wobble along outer tile mortar edges (NO razor-straight CAD grid!)
                dx_w, dy_w, z_drop = 0.0, 0.0, 0.0
                if is_outer:
                    z_drop = -0.0016 - 0.0007 * abs(math.sin(px * 31.0 + py * 23.0 + ti * 2.1))
                    if rng.random() < .10:
                        z_drop -= rng.uniform(.0015, .0040)
                    if i in (0, nxs - 1):
                        dx_w = 0.0014 * math.sin(py * 47.0 + ti * 3.7) * (1.0 if i == 0 else -1.0)
                    if j in (0, nys - 1):
                        dy_w = 0.0014 * math.sin(px * 41.0 + ti * 2.3) * (1.0 if j == 0 else -1.0)
                wx, wy = px + dx_w, py + dy_w
                pz = ground.z(wx, wy) + slab_lift + tile_dz + z_drop
                v_deck[j][i] = bm.verts.new((wx, wy, pz))
                if is_outer:
                    v_skirt[j][i] = bm.verts.new((wx, wy, ground.z(wx, wy) + slab_skirt))

        def tile_uv(co, _tx0=tx0, _y0=y0):
            return (max(0.0, min(1.0, (co.x - _tx0) / tile_w)), max(0.0, min(1.0, (co.y - _y0) / tile_d)))

        # Create deck + chamfer bevel faces
        for j in range(nys - 1):
            for i in range(nxs - 1):
                f = bm.faces.new((v_deck[j][i], v_deck[j][i + 1], v_deck[j + 1][i + 1], v_deck[j + 1][i]))
                is_bev = (i in (0, nxs - 2)) or (j in (0, nys - 2))
                f.smooth = is_bev
                eb = 1.0 if is_bev else 0.0
                set_face_attrs(f, tile_uv, lambda co, _ts=tile_seed, _eb=eb: (0.0, _ts, _eb))

        # Perimeter vertical skirt faces (tucked cleanly -10mm into sidewalk so zero light leak or floating!)
        perim = []
        for i in range(nxs):
            perim.append((0, i))
        for j in range(1, nys):
            perim.append((j, nxs - 1))
        for i in range(nxs - 2, -1, -1):
            perim.append((nys - 1, i))
        for j in range(nys - 2, 0, -1):
            perim.append((j, 0))
        np_len = len(perim)
        for k in range(np_len):
            j0, i0 = perim[k]
            j1, i1 = perim[(k + 1) % np_len]
            f = bm.faces.new((v_deck[j1][i1], v_deck[j0][i0], v_skirt[j0][i0], v_skirt[j1][i1]))
            f.smooth = False
            set_face_attrs(f, tile_uv, lambda co, _ts=tile_seed: (0.0, _ts, 1.0))

        # --- 3x3 GRID OF 3D RAISED TRUNCATED-CONE / FLATTENED-DOME TACTILE BLISTERS ---
        # Exact 3 authentic HK rows (~70mm isotropic pitch, diameter ~33mm, height ~4.6mm) aligned 1:1 with hk_tactile maps!
        n_seg = 24
        n_grid = 3
        pitch_x = tile_w / float(n_grid)
        pitch_y = tile_d / float(n_grid)
        rings_spec = [
            (0.0168, -0.0006, 0.00),  # tucked cleanly into tile slab (zero gap)
            (0.0160,  0.0006, 0.14),  # 32.0mm base fillet
            (0.0134,  0.0025, 0.72),  # truncated-cone shoulder
            (0.0098,  0.00375, 0.92),
            (0.0052,  0.00442, 0.96),  # smoothly beveled flattened-dome top rim
        ]
        crown_h = 0.00465  # 4.65mm peak flattened-dome center!

        for bj in range(n_grid):
            by = y0 + (bj + 0.5) * pitch_y
            for bi in range(n_grid):
                bx = tx0 + (bi + 0.5) * pitch_x
                z0_b = ground.z(bx, by) + slab_lift + tile_dz
                # Slight organic wear jitter per blister (±0.15mm height wear on walked-on blisters!)
                wear_h = rng.uniform(-0.00018, 0.00012)
                v_rings = []
                for rad, hz, _ in rings_spec:
                    ring = []
                    for s in range(n_seg):
                        ang = s * (2.0 * math.pi / n_seg)
                        vx = bx + rad * math.cos(ang)
                        vy = by + rad * math.sin(ang)
                        vz = z0_b + hz + (wear_h if hz > 0.002 else 0.0)
                        ring.append(bm.verts.new((vx, vy, vz)))
                    v_rings.append(ring)
                v_top = bm.verts.new((bx, by, z0_b + crown_h + wear_h))

                # Connect profile rings
                for ri in range(len(v_rings) - 1):
                    r_lo, r_hi = v_rings[ri], v_rings[ri + 1]
                    a_lo, a_hi = rings_spec[ri][2], rings_spec[ri + 1][2]
                    for s in range(n_seg):
                        sn = (s + 1) % n_seg
                        f = bm.faces.new((r_lo[s], r_lo[sn], r_hi[sn], r_hi[s]))
                        f.smooth = True
                        for li, lp in enumerate(f.loops):
                            lp[uvl].uv = tile_uv(lp.vert.co)
                            ar = a_lo if li < 2 else a_hi
                            lp[col_layer] = (ar, tile_seed, 0.0, 1.0)

                # Smooth flattened-dome top cap fan
                r_last = v_rings[-1]
                for s in range(n_seg):
                    sn = (s + 1) % n_seg
                    f = bm.faces.new((r_last[s], r_last[sn], v_top))
                    f.smooth = True
                    for li, lp in enumerate(f.loops):
                        lp[uvl].uv = tile_uv(lp.vert.co)
                        ar = 0.96 if li < 2 else 1.0
                        lp[col_layer] = (ar, tile_seed, 0.0, 1.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("STREET_tactile_strip_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_tactile)
    o = bpy.data.objects.new("STREET_tactile_strip", me)
    col.objects.link(o)
    return o


def _add_rounded_cast_bar(bm, x0, x1, y0, y1, z_bot, z_top, r_top=0.006):
    """Build one heavy cast-iron bar with a smooth rounded top crown & tapered lower casting draft!"""
    # Cross section in YZ (bar runs along X) or XZ (if y1-y0 > x1-x0)
    along_x = (x1 - x0) >= (y1 - y0)
    if along_x:
        w = y1 - y0
        r = min(r_top, w * 0.32)
        draft = 0.003  # authentic foundry casting taper
        prof_yz = [
            (y0 + draft, z_bot),
            (y1 - draft, z_bot),
            (y1, z_top - r),
            (y1 - r * 0.28, z_top - r * 0.28),
            (y1 - r, z_top),
            (y0 + r, z_top),
            (y0 + r * 0.28, z_top - r * 0.28),
            (y0, z_top - r),
        ]
        # Slight end bevel along X
        xs = [x0, x0 + 0.004, x1 - 0.004, x1]
        rings = []
        for idx, px in enumerate(xs):
            shrink = 0.002 if idx in (0, 3) else 0.0
            ring = []
            for py, pz in prof_yz:
                pz_s = pz - shrink if pz > 0.5 * (z_bot + z_top) else pz
                ring.append(bm.verts.new((px, py, pz_s)))
            rings.append(ring)
    else:
        w = x1 - x0
        r = min(r_top, w * 0.32)
        draft = 0.003
        prof_xz = [
            (x0 + draft, z_bot),
            (x1 - draft, z_bot),
            (x1, z_top - r),
            (x1 - r * 0.28, z_top - r * 0.28),
            (x1 - r, z_top),
            (x0 + r, z_top),
            (x0 + r * 0.28, z_top - r * 0.28),
            (x0, z_top - r),
        ]
        ys = [y0, y0 + 0.004, y1 - 0.004, y1]
        rings = []
        for idx, py in enumerate(ys):
            shrink = 0.002 if idx in (0, 3) else 0.0
            ring = []
            for px, pz in prof_xz:
                pz_s = pz - shrink if pz > 0.5 * (z_bot + z_top) else pz
                ring.append(bm.verts.new((px, py, pz_s)))
            rings.append(ring)

    n = len(rings[0])
    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for k in range(n):
            kn = (k + 1) % n
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def build_hk_storm_drain(col, prefix, cx, cy, mat_iron, mat_iron_dsd, mat_basin, mat_grit, is_hero=False):
    """Cast-iron gully with beveled ribs, embossed plate and recessed catch basin."""
    x0, x1, y0, y1 = _drain_bounds(prefix, cx, cy)
    z_top = -0.495 if is_hero else (road_z(cx, cy) + 0.001)  # 100% flush with gutter level z = -0.495!
    sc_g = 1.25 if is_hero else 1.0
    frame_t = 0.036 * (1.15 if is_hero else 1.0)
    bar_h = 0.048 * (1.25 if is_hero else 1.0)  # Heavy cast-iron depth!

    bm = bmesh.new()
    # Heavy outer cast-iron perimeter frame (4 thick rounded wet cast-iron bars, flush at z_top = -0.495!)
    _add_rounded_cast_bar(bm, x0, x1, y0, y0 + frame_t + 0.028 * sc_g, z_top - bar_h - 0.008, z_top + 0.001, r_top=0.007)
    _add_rounded_cast_bar(bm, x0, x1, y1 - frame_t, y1, z_top - bar_h - 0.008, z_top + 0.001, r_top=0.007)
    _add_rounded_cast_bar(bm, x0, x0 + frame_t, y0 + frame_t * 0.7, y1 - frame_t * 0.7, z_top - bar_h - 0.008, z_top + 0.001, r_top=0.007)
    _add_rounded_cast_bar(bm, x1 - frame_t, x1, y0 + frame_t * 0.7, y1 - frame_t * 0.7, z_top - bar_h - 0.008, z_top + 0.001, r_top=0.007)

    # Inner recessed grate frame seat
    ix0, ix1 = x0 + frame_t + 0.005, x1 - frame_t - 0.005
    iy0, iy1 = y0 + frame_t + 0.032 * sc_g, y1 - frame_t - 0.005
    inner_f = 0.016 * (1.15 if is_hero else 1.0)
    _add_rounded_cast_bar(bm, ix0, ix1, iy0, iy0 + inner_f, z_top - bar_h, z_top, r_top=0.006)
    _add_rounded_cast_bar(bm, ix0, ix1, iy1 - inner_f, iy1, z_top - bar_h, z_top, r_top=0.006)
    _add_rounded_cast_bar(bm, ix0, ix0 + inner_f, iy0, iy1, z_top - bar_h, z_top, r_top=0.006)
    _add_rounded_cast_bar(bm, ix1 - inner_f, ix1, iy0, iy1, z_top - bar_h, z_top, r_top=0.006)

    # Divider bar separating lower embossed '渠務署 DSD' cast-iron lip from upper vertical slotted grate!
    sx0, sx1 = ix0 + inner_f, ix1 - inner_f
    plate_y0 = iy0 + inner_f
    plate_y1 = plate_y0 + (0.172 if is_hero else 0.114)
    _add_rounded_cast_bar(bm, sx0 - 0.005, sx1 + 0.005, plate_y1 - 0.010, plate_y1 + 0.014, z_top - bar_h, z_top - 0.0005, r_top=0.006)

    # Heavy VERTICAL cast-iron slotted bars (running along Y perpendicular to curb!) -> deep pitch-black water slots!
    sy0, sy1 = plate_y1 + 0.012, iy1 - inner_f
    n_slots = 11 if is_hero else 12
    rib_w = 0.026 if is_hero else 0.020
    for j in range(1, n_slots):
        bx = sx0 + (sx1 - sx0) * (j / float(n_slots))
        _add_rounded_cast_bar(bm, bx - rib_w / 2.0, bx + rib_w / 2.0, sy0 - 0.005, sy1 + 0.005, z_top - bar_h, z_top - 0.0005, r_top=0.007)

    # Recessed structural cast-iron cross-rib underneath the vertical bars
    by_mid = 0.5 * (sy0 + sy1)
    _add_rounded_cast_bar(bm, sx0, sx1, by_mid - 0.010, by_mid + 0.010, z_top - bar_h, z_top - 0.020, r_top=0.004)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{prefix}_grate_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_iron)
    col.objects.link(bpy.data.objects.new(f"{prefix}_grate", me))

    # --- TRUE 3D GEOMETRICALLY EMBOSSED CAST-IRON '渠務署 DSD' NAMEPLATE INSIDE LOWER FRAME LIP! ---
    px0, px1 = sx0 - 0.002, sx1 + 0.002
    py0, py1 = plate_y0 - 0.002, plate_y1 - 0.006
    bm_p = bmesh.new()
    uvl_p = bm_p.loops.layers.uv.new("UVMap")

    # Read hk_drain_dsd_bump.png natively via Blender's image API + numpy (guaranteed in --factory-startup!)
    # to sculpt super-crisp +4.5mm raised 3D embossed '渠務署 DSD' cast-iron lettering vertices!
    nx_p, ny_p = (560, 128) if is_hero else (8, 4)
    h_grid = None
    if is_hero:
        import numpy as _np
        b_img = bpy.data.images.load(os.path.join(TEX_DIR, "hk_drain_dsd_bump.png"), check_existing=True)
        bw_i, bh_i = b_img.size[0], b_img.size[1]
        pix = _np.empty(bw_i * bh_i * 4, dtype=_np.float32)
        b_img.pixels.foreach_get(pix)
        # Blender image pixels are bottom-to-top (row 0 = v=0, row bh_i-1 = v=1)!
        gray = pix[0::4].reshape((bh_i, bw_i))
        ys_idx = _np.clip((_np.linspace(0, bh_i - 1, ny_p + 1)).astype(_np.int32), 0, bh_i - 1)
        xs_idx = _np.clip((_np.linspace(0, bw_i - 1, nx_p + 1)).astype(_np.int32), 0, bw_i - 1)
        h_grid = gray[ys_idx[:, None], xs_idx[None, :]]

    vgrid = [[None] * (nx_p + 1) for _ in range(ny_p + 1)]
    for j in range(ny_p + 1):
        v = j / float(ny_p)  # v=0 at curb-side bottom (py0), v=1 at grate-side top (py1) -> reads upright from f0650!
        py = py0 + (py1 - py0) * v
        for i in range(nx_p + 1):
            u = i / float(nx_p)
            px = px0 + (px1 - px0) * u
            dz_emb = 0.0
            if h_grid is not None:
                hv = float(h_grid[j, i])
                dz_emb = max(0.0, (hv - 0.28) / 0.66) * 0.0045  # +4.5mm super-crisp 3D raised cast-iron lettering!
            vgrid[j][i] = bm_p.verts.new((px, py, z_top - 0.0038 + dz_emb))

    for j in range(ny_p):
        for i in range(nx_p):
            f = bm_p.faces.new((vgrid[j][i], vgrid[j][i + 1], vgrid[j + 1][i + 1], vgrid[j + 1][i]))
            f.smooth = True
            f.loops[0][uvl_p].uv = (i / float(nx_p), j / float(ny_p))
            f.loops[1][uvl_p].uv = ((i + 1) / float(nx_p), j / float(ny_p))
            f.loops[2][uvl_p].uv = ((i + 1) / float(nx_p), (j + 1) / float(ny_p))
            f.loops[3][uvl_p].uv = (i / float(nx_p), (j + 1) / float(ny_p))

    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    me_p = bpy.data.meshes.new(f"{prefix}_dsd_plate_me")
    bm_p.to_mesh(me_p)
    bm_p.free()
    me_p.materials.append(mat_iron_dsd if is_hero else mat_iron)
    col.objects.link(bpy.data.objects.new(f"{prefix}_dsd_plate", me_p))

    # Solid dark cast-iron backing block right under the nameplate so zero light leaks underneath
    bkit.add_box(f"{prefix}_plate_back", col, px0 - 0.005, px1 + 0.005, py0 - 0.005, py1 + 0.005, z_top - bar_h, z_top - 0.004, mat_iron)

    # Deep pitch-black wet catch-basin void below the vertical drain slots (0.55m deep so zero asphalt peeks through!)
    pool = bkit.make_simple_pbr(prefix+"_pool_mat", color=(.001,.001,.001), rough=.048)
    pool.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.333
    bkit.add_box(prefix+"_pool", col, x0, x1, y0, y1, z_top-.128, z_top-.082, pool)
    depth = 0.55
    bkit.add_box(f"{prefix}_basin_bot", col, x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, z_top - depth, z_top - depth + 0.04, mat_basin)
    bkit.add_box(f"{prefix}_basin_w1", col, x0 - 0.04, x0 + 0.015, y0 - 0.04, y1 + 0.04, z_top - depth, z_top - 0.01, mat_basin)
    bkit.add_box(f"{prefix}_basin_w2", col, x1 - 0.015, x1 + 0.04, y0 - 0.04, y1 + 0.04, z_top - depth, z_top - 0.01, mat_basin)
    bkit.add_box(f"{prefix}_basin_w3", col, x0, x1, y0 - 0.04, y0 + 0.015, z_top - depth, z_top - 0.01, mat_basin)
    bkit.add_box(f"{prefix}_basin_w4", col, x0, x1, y1 - 0.015, y1 + 0.04, z_top - depth, z_top - 0.01, mat_basin)

    # Subtle dark wet street grit tucked strictly along the outer cast-iron corners
    rng = random.Random(173 if is_hero else 324)
    bm_g = bmesh.new()
    for gi in range(20):
        gx = rng.uniform(x0 - 0.03, x1 + 0.03)
        gy = rng.uniform(y0 - 0.01, y0 + 0.04) if gi < 12 else rng.uniform(y1 - 0.03, y1 + 0.03)
        gr = rng.uniform(0.003, 0.009)
        gz = z_top - 0.002
        ret = bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=gr)
        for v in ret["verts"]:
            v.co.x = gx + v.co.x * rng.uniform(0.8, 1.4)
            v.co.y = gy + v.co.y * rng.uniform(0.8, 1.4)
            v.co.z = gz + v.co.z * 0.40
    me_g = bpy.data.meshes.new(f"{prefix}_grit_me")
    bm_g.to_mesh(me_g)
    bm_g.free()
    me_g.materials.append(mat_grit)
    col.objects.link(bpy.data.objects.new(f"{prefix}_grit", me_g))


def build_manhole(col, cx, cy, mat_iron, mat_tar_rim=None):
    """Detailed circular cast-iron manhole cover at L.STEAM_MANHOLE with dark tar/grime collar."""
    z0 = road_z(cx, cy) + 0.0025
    if mat_tar_rim is not None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.47, depth=0.012, location=(cx, cy, z0 - 0.006))
        grim = bpy.context.active_object
        grim.name = "STREET_manhole_grime_rim"
        grim.data.name = grim.name + "_me"
        grim.data.materials.append(mat_tar_rim)
        bkit.link_obj(grim, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.41, depth=0.020, location=(cx, cy, z0 - 0.007))
    ring = bpy.context.active_object
    ring.name = "STREET_manhole_collar"
    ring.data.name = ring.name + "_me"
    ring.data.materials.append(mat_iron)
    bkit.link_obj(ring, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.355, depth=0.018, location=(cx, cy, z0 - 0.002))
    lid = bpy.context.active_object
    lid.name = "STREET_manhole_lid"
    lid.data.name = lid.name + "_me"
    lid.data.materials.append(mat_iron)
    bkit.link_obj(lid, col)

    for ri in range(12):
        ang = ri * (math.pi / 6.0)
        rx = cx + math.cos(ang) * 0.20
        ry = cy + math.sin(ang) * 0.20
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, ry, z0 + 0.007))
        rb = bpy.context.active_object
        rb.name = f"STREET_manhole_rib_{ri}"
        rb.data.name = rb.name + "_me"
        rb.scale = (0.24, 0.016, 0.006)
        rb.rotation_euler = (0.0, 0.0, ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        rb.data.materials.append(mat_iron)
        bkit.link_obj(rb, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.075, depth=0.008, location=(cx, cy, z0 + 0.007))
    ctr = bpy.context.active_object
    ctr.name = "STREET_manhole_center"
    ctr.data.name = ctr.name + "_me"
    ctr.data.materials.append(mat_iron)
    bkit.link_obj(ctr, col)


def build_asphalt_patch(col, name, x0, x1, y0, y1, z_lift, mat_patch, seed=101):
    """3D cold-patch asphalt utility repair slab / trench patch draped conformally over road_z(x, y):
    - Slightly raised (+3..5 mm) interior plateau with subtle uneven hand-rolled tarmac micro-lumpiness
    - Irregular jackhammer-cut perimeter jitter (±2..4 cm)
    - 5 cm beveled perimeter shoulder sloping smoothly down to road_z - 4 mm (zero floating edges!)
    - Normalized 0..1 UVs so the shader renders a glossy black poured-bitumen tar-seal seam around the cut!
    """
    rng = random.Random(seed)
    w, d = x1 - x0, y1 - y0
    nx = max(6, int(round(w / 0.26)))
    ny = max(6, int(round(d / 0.26)))

    # Smooth low-freq perimeter jitter along edges so patch looks hand-cut, never CAD-perfect
    def edge_jitter(u, v):
        jx = 0.032 * math.sin(v * 9.5 + seed) + 0.018 * math.cos(v * 21.0 + seed * 1.7)
        jy = 0.032 * math.cos(u * 8.8 + seed * 0.6) + 0.018 * math.sin(u * 19.0 + seed * 2.1)
        return jx, jy

    # Build grid with extra narrow bevel rings near u=0, 0.05, ..., 0.95, 1.0
    us = [0.0, 0.045] + [0.045 + (0.91 * i) / (nx - 2) for i in range(1, nx - 2)] + [0.955, 1.0]
    vs = [0.0, 0.045] + [0.045 + (0.91 * j) / (ny - 2) for j in range(1, ny - 2)] + [0.955, 1.0]

    bm = bmesh.new()
    vgrid = [[None] * len(us) for _ in range(len(vs))]
    for j, v in enumerate(vs):
        for i, u in enumerate(us):
            jx, jy = edge_jitter(u, v)
            px = x0 + u * w + jx
            py = y0 + v * d + jy
            # Distance from boundary in UV space -> bevel transition
            edge_d = min(u, 1.0 - u, v, 1.0 - v)
            if edge_d <= 1e-4:
                dz = -0.0040  # tucked cleanly into road mesh
            elif edge_d < 0.05:
                t = edge_d / 0.05
                dz = -0.0040 * (1.0 - t) + z_lift * t
            else:
                lump = 0.0014 * math.sin(px * 4.2 + seed) * math.cos(py * 3.8 - seed)
                dz = z_lift + lump
            pz = road_z(px, py) + dz
            vgrid[j][i] = bm.verts.new((px, py, pz))

    uvl = bm.loops.layers.uv.new("UVMap")
    for j in range(len(vs) - 1):
        for i in range(len(us) - 1):
            f = bm.faces.new((vgrid[j][i], vgrid[j][i + 1], vgrid[j + 1][i + 1], vgrid[j + 1][i]))
            f.smooth = True
            f.loops[0][uvl].uv = (us[i], vs[j])
            f.loops[1][uvl].uv = (us[i + 1], vs[j])
            f.loops[2][uvl].uv = (us[i + 1], vs[j + 1])
            f.loops[3][uvl].uv = (us[i], vs[j + 1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_me")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_patch)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def build_utility_cover(col, name, cx, cy, kind, mat_iron, mat_tar_rim, yaw_rad=0.0):
    """Weathered recessed cast-iron Kowloon utility cover (WSD circular valve / HK Electric cable pit)
    seated flush at z = road_z(cx, cy) + 0.002 with a dark tar/grime collar rim!
    """
    z0 = road_z(cx, cy) + 0.002
    bm_rim = bmesh.new()
    bm_ir = bmesh.new()

    if kind == "wsd_circle":
        # Circular WSD (Water Supplies Dept) valve cover (radius 0.22 m)
        r_out, r_in = 0.22, 0.175
        bmesh.ops.create_cone(bm_rim, cap_ends=True, cap_tris=False, segments=28,
                              radius1=r_out + 0.045, radius2=r_out + 0.025, depth=0.010)
        for v in bm_rim.verts:
            v.co.z += z0 - 0.004
        # Outer frame collar
        bmesh.ops.create_cone(bm_ir, cap_ends=True, cap_tris=False, segments=28,
                              radius1=r_out, radius2=r_out - 0.006, depth=0.014)
        for v in bm_ir.verts:
            v.co.z += z0 - 0.005
        # Recessed plate + raised cross-tread ribs
        ret_lid = bmesh.ops.create_cone(bm_ir, cap_ends=True, cap_tris=False, segments=24,
                                        radius1=r_in, radius2=r_in - 0.004, depth=0.010)
        for v in ret_lid["verts"]:
            v.co.z += z0 - 0.002
        for ri in range(6):
            ang = ri * (math.pi / 3.0)
            ret = bmesh.ops.create_cube(bm_ir, size=1.0)
            for v in ret["verts"]:
                lx, ly, lz = v.co.x * 0.13, v.co.y * 0.014, v.co.z * 0.004
                rx = lx * math.cos(ang) - ly * math.sin(ang) + math.cos(ang) * 0.085
                ry = lx * math.sin(ang) + ly * math.cos(ang) + math.sin(ang) * 0.085
                v.co = Vector((rx, ry, z0 + 0.0035 + lz))
    else:
        # Rectangular HK Electric double-leaf cast-iron utility cable cover (0.68 x 0.44 m)
        w, d = (0.68, 0.44) if kind == "hke_large" else (0.62, 0.40)
        # Dark tar/grime perimeter collar slightly sloped into asphalt
        ret_r = bmesh.ops.create_cube(bm_rim, size=1.0)
        for v in ret_r["verts"]:
            s = 1.0 if v.co.z < 0 else 0.94
            v.co = Vector((v.co.x * (w + 0.09) * s, v.co.y * (d + 0.09) * s, z0 - 0.0035 + v.co.z * 0.009))
        # Outer cast-iron frame
        ret_f = bmesh.ops.create_cube(bm_ir, size=1.0)
        for v in ret_f["verts"]:
            v.co = Vector((v.co.x * w, v.co.y * d, z0 - 0.004 + v.co.z * 0.012))
        # Twin recessed triangular/rectangular iron cover plates with raised anti-slip tread bars
        for sx in (-1.0, 1.0):
            ret_p = bmesh.ops.create_cube(bm_ir, size=1.0)
            pw, pd = w * 0.44, d * 0.82
            for v in ret_p["verts"]:
                v.co = Vector((sx * w * 0.235 + v.co.x * pw, v.co.y * pd, z0 - 0.001 + v.co.z * 0.008))
            for ty in (-0.11, -0.04, 0.04, 0.11):
                ret_b = bmesh.ops.create_cube(bm_ir, size=1.0)
                for v in ret_b["verts"]:
                    v.co = Vector((sx * w * 0.235 + v.co.x * (pw * 0.80), ty + v.co.y * 0.015, z0 + 0.0035 + v.co.z * 0.0035))

    # Apply yaw + world XY translation to both meshes
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    for bm_part, suffix, mat in ((bm_rim, "_rim", mat_tar_rim), (bm_ir, "_iron", mat_iron)):
        for v in bm_part.verts:
            wx = cx + v.co.x * ca - v.co.y * sa
            wy = cy + v.co.x * sa + v.co.y * ca
            v.co.x, v.co.y = wx, wy
        bmesh.ops.recalc_face_normals(bm_part, faces=bm_part.faces)
        for f in bm_part.faces:
            f.smooth = False
        me = bpy.data.meshes.new(name + suffix + "_me")
        bm_part.to_mesh(me)
        bm_part.free()
        me.materials.append(mat)
        col.objects.link(bpy.data.objects.new(name + suffix, me))


def build_gutter_debris(col, mat_paper, mat_twig, mat_pebble, mat_carton):
    """Realistic Kowloon wet-gutter clutter strictly along curb gutters (y=4.64..5.18 & y=12.40..12.74)
    and around the DSD storm drain — keeping center driving lanes completely clear!
    Includes:
    - Damp soggy crumpled receipts & paper scraps (matte-wet muted grey-beige)
    - Small wet crooked twigs / broken branches
    - Tiny coarse gravel / grit pebbles & gutter silt clumps
    - Two flattened crushed drink cartons / cups tucked cleanly against the curbs!
    """
    rng = random.Random(8521)

    # 1) Pale cutout paper scraps REMOVED from Shot 02 curb/drain & Shot 04 foreground!
    #    (Only subtle dark waterlogged twigs, fine dark gutter pebbles & distant crushed cartons remain.)
    # 2) Small wet crooked twigs / broken branches tucked along curbs & far gutters
    bm_tw = bmesh.new()
    twig_spots = [
        (-3.10, 4.78, 0.19,  0.28),
        (-1.85, 4.84, 0.16, -0.92),
        ( 3.20, 4.76, 0.18,  0.52),
        ( 5.45, 4.82, 0.21, -0.25),
        ( 8.60, 4.76, 0.19,  0.80),
        (13.40, 4.80, 0.20, -0.38),
        (17.10, 4.78, 0.18,  0.64),
        (-4.50, 12.64, 0.20,  0.22),
        (-1.70, 12.60, 0.16, -0.48),
        ( 3.40, 12.64, 0.18,  0.34),
        ( 7.80, 12.62, 0.22, -0.72),
        (14.50, 12.60, 0.19,  0.15),
    ]
    for ti, (tx, ty, tlen, yaw) in enumerate(twig_spots):
        ca, sa = math.cos(yaw), math.sin(yaw)
        segs = 5
        rad = rng.uniform(0.0022, 0.0042)
        rings = []
        for s in range(segs + 1):
            f_s = s / float(segs)
            lx = (f_s - 0.5) * tlen
            ly = 0.012 * math.sin(f_s * math.pi * 1.4 + ti)
            wx = tx + lx * ca - ly * sa
            wy = ty + lx * sa + ly * ca
            wz = road_z(wx, wy) + rad + 0.002 * math.sin(f_s * math.pi)
            r_cur = rad * (1.0 - 0.45 * f_s)
            ring = []
            for k in range(5):
                ang = k * (2.0 * math.pi / 5.0)
                nx_v = -sa * math.cos(ang)
                ny_v = ca * math.cos(ang)
                nz_v = math.sin(ang)
                ring.append(bm_tw.verts.new((wx + nx_v * r_cur, wy + ny_v * r_cur, wz + nz_v * r_cur)))
            rings.append(ring)
        for s in range(segs):
            for k in range(5):
                kn = (k + 1) % 5
                f = bm_tw.faces.new((rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]))
                f.smooth = True
    bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
    me_tw = bpy.data.meshes.new("STREET_gutter_twigs_me")
    bm_tw.to_mesh(me_tw)
    bm_tw.free()
    me_tw.materials.append(mat_twig)
    col.objects.link(bpy.data.objects.new("STREET_gutter_twigs", me_tw))

    # 3) Tiny coarse gravel / grit pebbles & gutter silt clumps (~220 pebbles strictly along curb gutters!)
    bm_peb = bmesh.new()
    # Concentrated cluster around Shot 02 gutter & DSD drain (-2.2..+2.8, y=4.68..5.14) + distributed along street gutters
    for pi in range(230):
        if pi < 95:
            gx = rng.uniform(-2.1, 2.9)
            gy = rng.uniform(4.67, 4.82)  # strictly tucked in the dark curb gutter seam (not scattered across puddle!)
        elif pi < 165:
            gx = rng.uniform(-8.5, 22.0)
            gy = rng.uniform(4.68, 5.12)
        else:
            gx = rng.uniform(-7.5, 22.0)
            gy = rng.uniform(12.42, 12.72)
        # Skip directly inside the open cast-iron drain slots so pebbles rest on curb/road/rim, never floating in slots!
        in_drain = False
        for dname, dx, dy in ROAD_DRAINS:
            bx0, bx1, by0, by1 = _drain_bounds(dname, dx, dy)
            if (bx0 - 0.04) < gx < (bx1 + 0.04) and (by0 - 0.02) < gy < (by1 + 0.04):
                in_drain = True
                break
        if in_drain:
            continue
        gr = rng.uniform(0.004, 0.014)
        gz = road_z(gx, gy) + gr * 0.36
        ret = bmesh.ops.create_icosphere(bm_peb, subdivisions=1, radius=gr)
        sx, sy, sz = rng.uniform(0.75, 1.55), rng.uniform(0.75, 1.50), rng.uniform(0.32, 0.62)
        for v in ret["verts"]:
            v.co.x = gx + v.co.x * sx
            v.co.y = gy + v.co.y * sy
            v.co.z = gz + v.co.z * sz
    me_peb = bpy.data.meshes.new("STREET_gutter_pebbles_me")
    bm_peb.to_mesh(me_peb)
    bm_peb.free()
    me_peb.materials.append(mat_pebble)
    col.objects.link(bpy.data.objects.new("STREET_gutter_pebbles", me_peb))

    # 4) Two flattened crushed drink cartons / cups tucked cleanly against the curbs (far & near)
    carton_spots = [
        (-2.85, 12.60, 0.118, 0.068, 0.022,  0.26),  # crushed juice carton tucked against far curb
        ( 4.65,  4.75, 0.105, 0.074, 0.024, -0.44),  # squashed paper drink cup tucked against near curb
    ]
    bm_ct = bmesh.new()
    for ci, (cx, cy, cl, cw, ch, yaw) in enumerate(carton_spots):
        ca, sa = math.cos(yaw), math.sin(yaw)
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0)
        bmesh.ops.subdivide_edges(sub, edges=list(sub.edges), cuts=2, use_grid_fill=True)
        for v in sub.verts:
            u, wv, zv = v.co.x, v.co.y, v.co.z  # -0.5..+0.5
            # Squashed center crease + flared crushed ends
            pinch = 0.55 + 0.45 * abs(u * 2.0)
            dent = 0.004 * math.sin(u * 8.0 + ci * 2.0) * math.cos(wv * 6.0)
            lx = u * cl
            ly = wv * cw * (1.0 + 0.18 * (1.0 - abs(u * 2.0)))
            wx = cx + lx * ca - ly * sa
            wy = cy + lx * sa + ly * ca
            wz = road_z(wx, wy) + (zv + 0.5) * ch * pinch + max(0.0, dent) + 0.001
            v.co = Vector((wx, wy, wz))
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
        for f in sub.faces:
            f.smooth = True
        # Copy into bm_ct
        vmap = {v: bm_ct.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm_ct.faces.new([vmap[v] for v in f.verts])
            nf.smooth = True
        sub.free()

    me_ct = bpy.data.meshes.new("STREET_gutter_cartons_me")
    bm_ct.to_mesh(me_ct)
    bm_ct.free()
    me_ct.materials.append(mat_carton)
    col.objects.link(bpy.data.objects.new("STREET_gutter_cartons", me_ct))


def build_fallen_leaves(col, leaf_mats):
    """Smooth subdivided (7x9) curved & rain-plastered damp autumn leaves draped organically on the
    drain grate, curb, herringbone pavers & gutter (varied widths ±25%, mixed flat/curled profiles!).
    """
    base_meshes = []
    # 6 distinct natural profiles mixing rain-flattened broad damp leaves with cupped & curled ones
    curl_profiles = [
        (0.0038, 0.0024,  0.0020, 0.168, 0.170),  # 0: broad rain-plastered flat damp leaf
        (0.0105, 0.0055,  0.0040, 0.146, 0.175),  # 1: medium gently cupped wet leaf
        (0.0140, 0.0060, -0.0050, 0.120, 0.168),  # 2: narrower curled-edge wet leaf
        (0.0026, 0.0032, -0.0022, 0.174, 0.160),  # 3: wide flattened damp leaf w/ slight tip lift
        (0.0075, 0.0085,  0.0055, 0.136, 0.178),  # 4: asymmetric arched twisted wet leaf
        (0.0048, 0.0022, -0.0016, 0.160, 0.154),  # 5: soft damp broad-oval leaf
    ]
    nx, ny = 7, 9
    for vi, (cup_a, arch_a, twist_a, w_m, l_m) in enumerate(curl_profiles):
        bm = bmesh.new()
        verts = []
        for j in range(ny):
            v = j / float(ny - 1)  # 0..1
            row = []
            for i in range(nx):
                u = i / float(nx - 1) - 0.5  # -0.5..+0.5
                # Central midrib crease + gentle edge cup + longitudinal natural arch + asymmetric twist
                mid_v = abs(u) * (0.0025 if cup_a < 0.005 else 0.0055)
                cup = cup_a * (u * u * 3.6) * math.sin(v * math.pi)
                arch = arch_a * math.sin(v * math.pi) * (1.0 - 0.5 * abs(u))
                twist = twist_a * u * math.sin((v - 0.35) * math.pi)
                z = max(0.0005, mid_v + cup + arch + twist)
                row.append(bm.verts.new((u * w_m, (v - 0.5) * l_m, z)))
            verts.append(row)
        uvl = bm.loops.layers.uv.new("UVMap")
        for j in range(ny - 1):
            for i in range(nx - 1):
                f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
                f.smooth = True
                f.loops[0][uvl].uv = (i / float(nx - 1), j / float(ny - 1))
                f.loops[1][uvl].uv = ((i + 1) / float(nx - 1), j / float(ny - 1))
                f.loops[2][uvl].uv = ((i + 1) / float(nx - 1), (j + 1) / float(ny - 1))
                f.loops[3][uvl].uv = (i / float(nx - 1), (j + 1) / float(ny - 1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"STREET_leaf_mesh_{vi}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(leaf_mats[vi % len(leaf_mats)])
        base_meshes.append(me)

    # Art-directed glossy dark wet curled olive & chestnut leaves (matching 02_hk_v2_pavement_shoes.png!):
    # (x, y, scale, w_mult, l_mult, z_mult, yaw_rad, variant_idx, z_extra, tilt_x, tilt_y)
    # Note: variant_idx % 3 -> 0 = chestnut brown, 1 = wet olive green, 2 = dark wet bronze-umber
    hero_spots = [
        # Two leaves spanning the grate bars + scattered rain-plastered wet autumn leaves along the Shot 02 gutter!
        (-.549, 5.17, .92, .94, 1.08, .12,  .46, 1, .00024, 0., 0.),
        (-.683, 5.06, 1.04, .96, 1.09, .20, -.61, 0, .00024, 0., 0.),
        ( .621, 4.95, .86, .94, 1.08, .15, -.82, 2, .00026, 0., 0.),
        (-.185, 4.74, .82, .96, 1.05, .16,  .95, 0, .00028, 0., 0.),
        ( .190, 4.76, .78, .92, 1.10, .14, -1.25, 1, .00028, 0., 0.),
        ( .935, 4.82, .88, .98, 1.04, .16,  .32, 2, .00028, 0., 0.),
        (-.980, 4.86, .84, .94, 1.06, .15, -2.10, 1, .00028, 0., 0.),
        (-.365, 5.24, .76, .95, 1.05, .14,  1.68, 0, .00026, 0., 0.),
    ]

    rng = random.Random(4082)
    extra_spots = []
    for _ in range(18):
        lx = rng.uniform(-6.5, 7.5)
        ly = rng.choice([rng.uniform(0.9, 2.5), rng.uniform(3.4, 5.10)])
        if -1.2 <= lx <= 1.2 and ly < 1.85:
            continue
        # Keep Shot 02 sidewalk, boots & yellow tactile strip clean of stray leaves
        if -2.65 <= lx <= 2.65 and 3.10 <= ly <= 4.65:
            continue
        if -1.25 < lx < 1.48 and 4.60 < ly < 5.68:
            continue
        extra_spots.append((
            lx, ly, rng.uniform(0.62, 0.92),
            rng.uniform(0.78, 1.18), rng.uniform(0.88, 1.12), rng.uniform(0.50, 1.10),
            rng.uniform(0, 2 * math.pi),
            rng.randint(0, len(base_meshes) - 1), 0.003,
            rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04),
        ))

    # Extra rain-plastered wet leaves tucked directly into the dirty curb gutters (near & far)!
    for gi in range(20):
        if gi < 12:
            lx = rng.uniform(-5.5, 14.5)
            ly = rng.uniform(4.70, 5.14)
        else:
            lx = rng.uniform(-6.0, 14.5)
            ly = rng.uniform(12.42, 12.70)
        if -1.25 < lx < 1.48 and 4.60 < ly < 5.68:
            continue
        # Skip right over open drain slots & embossed DSD nameplate
        if any(
            (_drain_bounds(dname, dx, dy)[0] - 0.06) < lx < (_drain_bounds(dname, dx, dy)[1] + 0.06)
            and (_drain_bounds(dname, dx, dy)[2] - 0.02) < ly < (_drain_bounds(dname, dx, dy)[3] + 0.06)
            for dname, dx, dy in ROAD_DRAINS
        ):
            continue
        extra_spots.append((
            lx, ly, rng.uniform(0.66, 1.04),
            rng.uniform(0.80, 1.24), rng.uniform(0.84, 1.12), rng.uniform(0.32, 0.65),
            rng.uniform(0, 2 * math.pi),
            rng.choice([0, 3, 5]), 0.0025,
            rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03),
        ))

    for idx, (lx, ly, sc, wm, lm, zm, yaw, vi, z_ex, tx, ty) in enumerate(hero_spots + extra_spots):
        if 4.66 <= ly <= 12.74:
            lz = road_z(lx, ly) + z_ex
        elif ly <= 4.52:
            lz = sidewalk_near_z(lx, ly) + z_ex
        elif ly >= 12.82:
            lz = sidewalk_far_z(lx, ly) + z_ex
        else:
            lz = ground.z(lx, ly) + z_ex
        o = bpy.data.objects.new(f"STREET_leaf_{idx:02d}", base_meshes[vi])
        if idx < len(hero_spots):
            # Sculpt realistic 3D curled/cupped wet leaf margins & midrib arch over the grate bars / asphalt
            # so leaves catch organic curved wet specular highlights instead of reading like flat paper cutouts!
            o.data = o.data.copy()
            for vert in o.data.vertices:
                x, y, _ = vert.co
                dx, dy = x * sc * wm, y * sc * lm
                px = lx + dx * math.cos(yaw) - dy * math.sin(yaw)
                py = ly + dy * math.cos(yaw) + dx * math.sin(yaw)
                support = -.4955 if idx < 2 else road_z(px, py)
                u_n = abs(dx) / max(0.035, 0.08 * sc * wm)
                v_n = (dy / max(0.045, 0.085 * sc * lm))
                # Natural upward edge cup (+4..7mm on grate leaves, +3mm on asphalt leaf) + midrib crease + wavy margin
                cup_h = (0.0068 if idx < 2 else 0.0038) * (u_n * u_n) * max(0.0, 1.0 - 0.45 * v_n * v_n)
                arch_h = (0.0032 if idx < 2 else 0.0018) * max(0.0, 1.0 - v_n * v_n)
                twist_h = (0.0022 if idx == 1 else -0.0018) * (dx / 0.06) * math.sin(v_n * 1.4)
                wave_h = 0.0011 * math.sin(dy * 72.0 + idx * 1.7) * u_n
                # Slight organic sag into the drain slot gap for the two grate leaves
                crease = 0.0008 * math.exp(-abs(dx) / 0.005) + max(0.0, cup_h + arch_h + twist_h + wave_h)
                vert.co.z = (support + z_ex + crease - lz) / (sc * zm)
            o.data.update()
        o.location = (lx, ly, lz)
        o.rotation_euler = (tx, ty, yaw)
        o.scale = (sc * wm, sc * lm, sc * zm)
        col.objects.link(o)


def build():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.cycles.device = "CPU"
    col = bkit.make_collection("STREET")

    # --- MATERIALS (all prefixed STREET_) ---
    mat_sw = make_hk_ecopaver_sidewalk_mat("STREET_hk_ecopaver_wet")
    mat_tactile = make_hk_tactile_yellow_mat("STREET_hk_tactile_yellow")
    mortar = make_mortar()
    mat_curb_stripe = make_hk_curb_stripe_mat("STREET_curb_hk_stripe")
    mat_curb_plain = bkit.load_ph_pbr(
        "STREET_curb_plain", "chipped_concrete",
        uv_scale=(1.2, 1.2), color_mult=(0.44, 0.42, 0.40),
        rough_mul=0.45, bump_strength=0.75, wet=True, puddle_amount=0.78,
    )
    mat_road = make_wet_asphalt_mat("STREET_asphalt_substrate", is_alley=False, is_patch=False)
    mat_patch = make_wet_asphalt_mat("STREET_asphalt_patch", is_alley=False, is_patch=True)
    mat_alley = make_wet_asphalt_mat("STREET_asphalt_alley", is_alley=True, is_patch=False)
    mat_iron = make_cast_iron_mat("STREET_cast_iron_wet")
    mat_iron_dsd = make_hk_drain_dsd_mat("STREET_cast_iron_dsd")
    mat_tar_rim = bkit.make_simple_pbr("STREET_tar_grime_rim", color=(0.010, 0.010, 0.011), rough=0.22, coat=0.45)
    mat_basin = bkit.make_simple_pbr("STREET_catch_basin", color=(0.001, 0.001, 0.001), rough=0.90)
    mat_grit = bkit.make_simple_pbr("STREET_gutter_grit", color=(0.012, 0.011, 0.010), rough=0.72, coat=0.12)
    mat_paper = bkit.make_simple_pbr("STREET_gutter_paper", color=(0.055, 0.050, 0.044), rough=0.52, coat=0.40)
    mat_twig = bkit.make_simple_pbr("STREET_gutter_twig", color=(0.036, 0.025, 0.017), rough=0.42, coat=0.48)
    mat_carton = bkit.make_simple_pbr("STREET_gutter_carton", color=(0.16, 0.14, 0.11), rough=0.50, coat=0.38)
    leaf_mats = [make_leaf_mat(i) for i in range(3)]

    SW = L.SIDEWALK_NEAR
    RD = L.ROAD
    SF = L.SIDEWALK_FAR
    AL = L.NEON_ALLEY
    ST = L.STOOP

    # Use the same atlas on the distant footpath. Only the hero footpath has geometry per brick.
    build_ecopavers(col, mortar)
    for side, bounds in [("west",(SW["x0"],-5.5)), ("east",(14.,SW["x1"]))]:
        xs = nonuniform_axis(*bounds, bounds[0], bounds[1], .4, .4)
        make_grid_surface("STREET_walk_"+side, col, xs, [4.48*j/24 for j in range(25)],
                          sidewalk_near_z, mat_sw)
    build_hk_tactile_strip(col, mat_tactile, mortar)

    # --- 2. NEAR CURB BLOCKS (continuous 45-deg DIAGONAL chipped yellow/black hazard curb y = 4.48..4.64, ZERO apron!) ---
    build_curb_blocks(col, 4.48, 4.64, SW["x0"], SW["x1"], mat_curb_stripe, mat_curb_plain, is_near=True)

    # --- 3. HEAVY 3D CAST-IRON '渠務署 DSD' ROAD GULLY DRAINS ---
    drains = ROAD_DRAINS
    for dname, dx, dy in drains:
        build_hk_storm_drain(col, dname, dx, dy, mat_iron, mat_iron_dsd, mat_basin, mat_grit, is_hero=(dname == "STREET_drain_hero"))

    # --- 4. SUBDIVIDED UNDULATING OIL-BLACK WET KOWLOON ASPHALT ROAD (x = -50..+65, y = 4.55..12.85) ---
    # Fine ~5.2 cm grid across FULL hero road lanes (x = -18..+18) + 1.25 cm Shot 02 close-up zone
    xs_rd = nonuniform_axis(RD["x0"], max(RD["x1"], 65.0), -18., 18., .052, .30)
    for i in range(281):
        xs_rd.append(-1.6 + .0125*i)
    for dname, dx, dy in drains:
        bx0, bx1, by0, by1 = _drain_bounds(dname, dx, dy)
        xs_rd.extend([bx0, bx1])
    xs_rd = sorted(set(round(v, 4) for v in xs_rd))

    ys_rd = nonuniform_axis(4.55, 12.85, 4.62, 5.94, .0125, .048)
    for ey in (4.55, 4.60, 4.62, 4.64, 5.08, 5.10, 5.32, 12.74, 12.80, 12.85):
        ys_rd.append(ey)
    for dname, dx, dy in drains:
        bx0, bx1, by0, by1 = _drain_bounds(dname, dx, dy)
        ys_rd.extend([by0, by1])
    ys_rd = sorted(set(round(v, 4) for v in ys_rd))

    def skip_drains(cx, cy):
        for dname, dx, dy in drains:
            bx0, bx1, by0, by1 = _drain_bounds(dname, dx, dy)
            if bx0 < cx < bx1 and by0 < cy < by1:
                return True
        return False

    # ONE unified opaque rain-soaked coal-black wet asphalt surface (ZERO standing_water sheet or binary cutouts!)
    road = make_grid_surface("STREET_asphalt_substrate", col, xs_rd, ys_rd, road_z, mat_road, skip_cell_fn=skip_drains)
    basin = road.data.attributes.new("STREET_basin", "FLOAT", "POINT")
    basin.data.foreach_set("value", [gutter_basin(v.co.x, v.co.y) for v in road.data.vertices])

    # --- 4b. 3D PATCHED ASPHALT UTILITY TRENCHES / COLD-PATCH REPAIR SLABS (clear of Shot 02 & Shot 04 foreground!) ---
    build_asphalt_patch(col, "STREET_patch_trench_west", -9.20, -7.60, 5.40, 11.40, 0.0024, mat_patch, seed=101)
    build_asphalt_patch(col, "STREET_patch_mid_east",     4.80,  6.40, 7.20,  9.80, 0.0024, mat_patch, seed=207)
    build_asphalt_patch(col, "STREET_patch_gutter_east",  3.50,  4.80, 5.45,  6.35, 0.0022, mat_patch, seed=313)
    build_asphalt_patch(col, "STREET_patch_corridor",    16.20, 18.00, 6.20,  9.00, 0.0026, mat_patch, seed=419)

    # --- 5. RELOCATED CAST-IRON MANHOLE (-10.5, 7.8) & UTILITY COVERS (clean Shot 04 foreground road!) ---
    build_manhole(col, MANHOLE_POS[0], MANHOLE_POS[1], mat_iron, mat_tar_rim=mat_tar_rim)
    build_utility_cover(col, "STREET_util_wsd_1", -6.80, 6.80, "wsd_circle", mat_iron, mat_tar_rim, yaw_rad=0.18)
    build_utility_cover(col, "STREET_util_hke_1",  7.80, 6.35, "hke_large",  mat_iron, mat_tar_rim, yaw_rad=-0.04)
    build_utility_cover(col, "STREET_util_hke_2", 11.40, 6.15, "hke_med",    mat_iron, mat_tar_rim, yaw_rad=0.05)

    # --- 6. FAR GREY HK ECO-PAVER SIDEWALK (3D ±4-9mm settlement undulation, y = 12.82..15.25) & FAR CURB ---
    xs_sf = nonuniform_axis(SF["x0"], SF["x1"], -12.0, 18.0, 0.30, 1.8)
    ys_sf = [12.82 + (15.25 - 12.82) * (j / 10.0) for j in range(11)]

    def skip_alley_apron(cx, cy):
        return (AL["x0"] + 0.02 < cx < AL["x1"] - 0.02)

    make_grid_surface("STREET_sidewalk_far", col, xs_sf, ys_sf, sidewalk_far_z, mat_sw, skip_cell_fn=skip_alley_apron)
    build_curb_blocks(col, 12.74, 12.90, SF["x0"], SF["x1"], mat_curb_plain, mat_curb_plain, is_near=False, alley_gap=(AL["x0"], AL["x1"]))

    # --- 7. WET NEON CROSS-ALLEY PAVING (x = -1.25..2.85, y = 12.78..58.0) ---
    xs_al = [AL["x0"] - 0.05 + (AL["x1"] - AL["x0"] + 0.10) * (i / 10.0) for i in range(11)]
    ys_al = nonuniform_axis(12.78, AL["y1"], 12.78, 22.0, 0.65, 1.8)
    make_grid_surface("STREET_neon_alley_paving", col, xs_al, ys_al, ground.z, mat_alley)

    # --- 8. WET AUTUMN LEAVES & DIRTY KOWLOON GUTTER DEBRIS (SOGGY PAPER, TWIGS, GRIT, CRUSHED CARTONS) ---
    build_fallen_leaves(col, leaf_mats)
    build_gutter_debris(col, mat_paper, mat_twig, mat_grit, mat_carton)

    # Batch tiny static non-attribute meshes (manhole parts, drain basins, utility covers, leaves)
    # while strictly preserving GeoNodes paver field/variants, animated road/patches, and vertex-attribute meshes!
    def _exclude_from_batch(o):
        n = o.name
        if n.startswith((
            "STREET_EcoPaver", "STREET_PaverVar",
            "STREET_asphalt", "STREET_patch", "STREET_neon_alley",
            "STREET_curb", "STREET_tactile", "STREET_bedding",
            "STREET_walk_", "STREET_sidewalk_far", "STREET_drain_hero_dsd_plate",
        )):
            return True
        return False

    merged, created, pruned = bkit.batch_static_meshes(col, "STREET_batch", exclude_fn=_exclude_from_batch)
    print(f"STREET static batch: merged={merged} -> {created} batches (pruned {pruned} empties)", flush=True)

    bkit.publish("STREET", col)


if __name__ == "__main__":
    build()
