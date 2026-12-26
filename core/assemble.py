"""Master scene assembler for Night Apartment to Neon City POV.
Links publish/<AREA>.blend (one collection per area) + greybox stand-ins for any unpublished area.
Usage:
  ./tools/blender/blender -b -Y --factory-startup --python core/assemble.py -- --frames 60,420,660,900,1200,1740 --out stills/test [--scale 50 --spp 32 --threads 64 --exr --clay --only A,B --skip A,B --with AREA=path.blend --cam x,y,z,yaw,pitch[,hfov] --save path.blend]
"""
import bpy, sys, os, json, math, time
from mathutils import Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, ground, settings, check

AREAS = [
    "SHELL", "DOOR", "LIVING", "KITCHEN", "PROPS",
    "FACADE", "STREET", "NEON_SHOPS", "STREET_PROPS", "SKYLINE",
    "LIGHT", "BODY", "LIFE",
]

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(n, d=None): return av[av.index("--" + n) + 1] if "--" + n in av else d
def opts(n): return [av[i + 1] for i, x in enumerate(av) if x == "--" + n]

only_arg = opt("only")
only = only_arg.split(",") if only_arg else AREAS
skip = set((opt("skip") or "").split(","))
over = dict(x.split("=", 1) for x in opts("with"))
PROBLEMS = []

def problem(t):
    PROBLEMS.append(t)
    print("!!", t, flush=True)


def greybox(sc, have):
    def mat(n, c, emit=None, emit_s=0.0, rough=0.6):
        key = f"gb_{n}"
        m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*c, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if emit:
            bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_s
        return m

    def box(area, n, x0, x1, y0, y1, z0, z1, c, emit=None, emit_s=0.0, rough=0.6):
        if area in have:
            return
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        me = bpy.data.meshes.new("gb_" + n)
        me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        me.materials.append(mat(f"{area}_{n}", c, emit, emit_s, rough))
        sc.collection.objects.link(bpy.data.objects.new("gb_" + n, me))

    R, D, WL, WK = L.ROOM, L.DOOR, L.WIN_LIVING, L.WIN_KITCHEN
    wt = L.WALL_T
    wall_c = (0.38, 0.35, 0.32)
    box("SHELL", "floor", R["x0"], R["x1"], R["y0"], 0.0, -0.1, 0.0, (0.22, 0.14, 0.09), rough=0.45)
    box("SHELL", "ceil", R["x0"], R["x1"], R["y0"], 0.0, R["ceil"], R["ceil"] + 0.12, wall_c)
    box("SHELL", "left", R["x0"] - 0.12, R["x0"], R["y0"], 0.0, 0.0, R["ceil"], wall_c)
    box("SHELL", "right", R["x1"], R["x1"] + 0.12, R["y0"], 0.0, 0.0, R["ceil"], wall_c)
    H = L.HALL
    box("SHELL", "far1", R["x0"], H["x0"], R["y0"] - 0.12, R["y0"], 0.0, R["ceil"], wall_c)
    box("SHELL", "far2", H["x1"], R["x1"], R["y0"] - 0.12, R["y0"], 0.0, R["ceil"], wall_c)
    box("SHELL", "far3", H["x0"], H["x1"], R["y0"] - 0.12, R["y0"], H["h"], R["ceil"], wall_c)
    box("SHELL", "hall_end", H["x0"] - 0.4, H["x1"] + 0.4, R["y0"] - H["depth"], R["y0"] - H["depth"] + 0.12, 0.0, R["ceil"], (0.25, 0.22, 0.20))

    xs = [R["x0"], WL["x"] - WL["w"] / 2, WL["x"] + WL["w"] / 2, -D["w"] / 2, D["w"] / 2, WK["x"] - WK["w"] / 2, WK["x"] + WK["w"] / 2, R["x1"]]
    for i in (0, 2, 4, 6):
        box("SHELL", f"front{i}", xs[i], xs[i + 1], -wt, 0.0, 0.0, R["ceil"], wall_c)
    for q, a in ((WL, 1), (WK, 5)):
        box("SHELL", f"sill{a}", xs[a], xs[a + 1], -wt, 0.0, 0.0, q["z0"], wall_c)
        box("SHELL", f"head{a}", xs[a], xs[a + 1], -wt, 0.0, q["z1"], R["ceil"], wall_c)
    box("SHELL", "doorhead", xs[3], xs[4], -wt, 0.0, D["h"], R["ceil"], wall_c)

    # Living & kitchen greyboxes
    C = L.CHAIR
    box("LIVING", "chair_seat", C["x"] - 0.38, C["x"] + 0.38, C["y"] - 0.4, C["y"] + 0.35, 0.1, C["seat_z"], (0.18, 0.20, 0.24))
    box("LIVING", "table", -2.28, -1.76, -3.18, -2.18, 0.36, 0.42, (0.24, 0.14, 0.09))
    box("LIVING", "sofa", -3.55, -2.65, -3.55, -1.55, 0.05, 0.78, (0.28, 0.26, 0.24))
    K = L.KITCHEN
    box("KITCHEN", "c_back", *K["back_run_x"], -wt - K["depth"], -wt, 0.0, K["counter_z"], (0.35, 0.33, 0.30))
    box("KITCHEN", "c_right", R["x1"] - K["depth"], R["x1"], *K["right_run_y"], 0.0, K["counter_z"], (0.35, 0.33, 0.30))
    box("KITCHEN", "fridge", 3.65, 4.38, -4.55, -3.75, 0.0, 1.85, (0.55, 0.56, 0.58))

    # Facade & stoop
    ST = L.STOOP
    box("FACADE", "stoop0", ST["x0"], ST["x1"], ST["landing_y0"], ST["landing_y1"], -0.4, ST["landing_z"], (0.28, 0.27, 0.26))
    box("FACADE", "stoop1", ST["x0"], ST["x1"], ST["landing_y1"], ST["step1_y1"], -0.4, ST["step1_z"], (0.28, 0.27, 0.26))
    BO = L.BUILDING_OWN
    box("FACADE", "own_upper", BO["x0"], BO["x1"], -0.35, 0.0, R["ceil"], BO["h"], (0.22, 0.13, 0.11))
    box("FACADE", "own_l", BO["x0"], R["x0"], -0.35, 0.0, -0.4, R["ceil"], (0.22, 0.13, 0.11))
    box("FACADE", "own_r", R["x1"], BO["x1"], -0.35, 0.0, -0.4, R["ceil"], (0.22, 0.13, 0.11))

    # Wet sidewalk & road
    SW = L.SIDEWALK_NEAR
    box("STREET", "sw_near", SW["x0"], SW["x1"], SW["y0"], SW["y1"], -0.6, SW["z"], (0.12, 0.12, 0.13), rough=0.18)
    RD = L.ROAD
    box("STREET", "road", RD["x0"], RD["x1"], RD["y0"], RD["y1"], -0.7, RD["z"], (0.05, 0.05, 0.06), rough=0.12)
    SF = L.SIDEWALK_FAR
    box("STREET", "sw_far", SF["x0"], SF["x1"], SF["y0"], SF["y1"], -0.6, SF["z"], (0.12, 0.12, 0.13), rough=0.18)

    # Opposite neon shops & alley walls
    SR, SL, AL = L.SHOP_RAMEN, L.SHOP_LAUNDROMAT, L.NEON_ALLEY
    box("NEON_SHOPS", "ramen_bldg", SR["x0"], SR["x1"], SR["y_face"], SR["y_face"] + SR["depth"], -0.4, SR["h"], (0.10, 0.09, 0.10))
    box("NEON_SHOPS", "laund_bldg", SL["x0"], SL["x1"], SL["y_face"], SL["y_face"] + SL["depth"], -0.4, SL["h"], (0.09, 0.10, 0.12))
    box("NEON_SHOPS", "alley_l", -9.0, AL["x0"], AL["y0"] + 6.0, AL["y1"], -0.5, 22.0, (0.08, 0.08, 0.09))
    box("NEON_SHOPS", "alley_r", AL["x1"], 11.0, AL["y0"] + 6.0, AL["y1"], -0.5, 22.0, (0.08, 0.08, 0.09))
    # Placeholder neon signs so even greybox looks neon!
    box("NEON_SHOPS", "sign_pink", -3.2, -1.6, 14.5, 14.7, 3.4, 4.1, (1, 0.1, 0.5), emit=(1.0, 0.1, 0.5), emit_s=28.0)
    box("NEON_SHOPS", "sign_cyan", 3.1, 3.3, 14.1, 14.7, 3.6, 7.2, (0.05, 0.9, 1.0), emit=(0.05, 0.9, 1.0), emit_s=30.0)
    box("NEON_SHOPS", "sign_amber", -1.4, -1.2, 16.5, 17.5, 4.5, 8.5, (1.0, 0.45, 0.05), emit=(1.0, 0.45, 0.05), emit_s=26.0)
    box("NEON_SHOPS", "sign_cyan2", 2.6, 2.8, 20.0, 21.2, 5.0, 10.5, (0.1, 0.75, 1.0), emit=(0.1, 0.75, 1.0), emit_s=26.0)

    # Vending machine placeholder
    V = L.VENDING
    box("STREET_PROPS", "vending", V["x"] - V["w"] / 2, V["x"] + V["w"] / 2, V["y"] - V["d"] / 2, V["y"] + V["d"] / 2, V["z"], V["z"] + V["h"], (0.6, 0.8, 0.9), emit=(0.6, 0.85, 1.0), emit_s=6.0)


def inspect(area, objs):
    for o in [x for x in objs if x]:
        if o.type == "CAMERA":
            o.hide_render = True
            problem(f"{area}: stray camera {o.name} (ignored)")
        elif o.type == "LIGHT" and o.data.type == "SUN" and area != "LIGHT":
            o.hide_render = True
            problem(f"{area}: SUN light {o.name} switched off")
        elif o.type == "MESH" and any(not math.isfinite(x) for r in o.matrix_world for x in r):
            o.hide_render = True
            problem(f"{area}: {o.name} has broken transform")


def keys(id_, path, frames, cols):
    ad = id_.animation_data or id_.animation_data_create()
    if not ad.action:
        act = bpy.data.actions.new(id_.name + "_a")
        slot = act.slots.new(id_.id_type, id_.name)
        act.layers.new("l").strips.new(type="KEYFRAME")
        ad.action = act
        ad.action_slot = slot
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    for i, vals in enumerate(cols):
        fc = bag.fcurves.new(path, index=i)
        fc.keyframe_points.add(len(frames))
        fc.keyframe_points.foreach_set("co", [x for f, v in zip(frames, vals) for x in (f, v)])
        fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))
        fc.update()


def eye(sc):
    cam_path = os.path.join(ROOT, opt("camera", "core/camera.json"))
    with open(cam_path) as fp:
        j = json.load(fp)["data"]
    cam = bpy.data.cameras.new("EYE")
    o = bpy.data.objects.new("EYE", cam)
    sc.collection.objects.link(o)
    sc.camera = o
    cam.clip_start = 0.02
    cam.clip_end = 2500.0
    cam.sensor_width = 36.0
    o.rotation_mode = "QUATERNION"
    fr = list(range(1, len(j) + 1))
    c = list(zip(*j))
    keys(o, "location", fr, c[:3])
    keys(o, "rotation_quaternion", fr, c[3:7])
    keys(cam, "lens", fr, [[18.0 / math.tan(math.radians(a) / 2.0) for a in c[7]]])
    keys(cam, "dof.focus_distance", fr, [c[8]])
    try:
        with open(os.path.join(ROOT, "core", "eye.json")) as fp:
            ej = json.load(fp)
        pu = ej["pupil_mm"]
        assert len(pu) == len(j)
        for r, v in zip(j, ej.get("ev", [])):
            r[9] = v
    except Exception:
        pu = [5.5] * len(j)  # night pupil ~5.5mm
    cam.dof.use_dof = True
    cam.dof.aperture_blades = 0
    keys(cam, "dof.aperture_fstop", fr, [[18.0 / math.tan(math.radians(a) / 2.0) / p for a, p in zip(c[7], pu)]])
    return j


def build(areas=None, grey=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    have = []
    tm = []
    for a in AREAS:
        if a not in (areas or only) or a in skip:
            continue
        p = over.get(a) or os.path.join(ROOT, "publish", a + ".blend")
        p = p if os.path.isabs(p) else os.path.join(ROOT, p)
        if not os.path.exists(p):
            if a in over:
                problem(f"{a}: {p} does not exist")
            continue
        t = time.time()
        try:
            col, w = check.link(a, p)
            if not len(col.all_objects):
                raise ValueError("collection is empty")
            inspect(a, list(col.all_objects))
            sc.collection.children.link(col)
            col.hide_render = False
            have.append(a)
            if a == "LIGHT":
                if w:
                    sc.world = w
                else:
                    problem("LIGHT: no World in file")
        except Exception as x:
            problem(f"{a}: NOT USED, greybox instead. {x}")
        tm.append(f"{a}:{time.time() - t:.1f}s")

    # Heal relative image paths if needed
    for im in bpy.data.images:
        if not (im.library and im.source in ("FILE", "SEQUENCE", "MOVIE") and im.users and not im.packed_file):
            continue
        abs_p = bpy.path.abspath(im.filepath, library=im.library)
        if not os.path.isfile(abs_p):
            q = im.filepath.replace("\\", "/")
            if "assets/" in q:
                alt = os.path.join(ROOT, "assets", q.split("assets/", 1)[1])
                if os.path.isfile(alt):
                    im.filepath = alt
                    continue
            problem(f"missing texture: {im.name} -> {im.filepath}")

    print("ASSEMBLED:", " ".join(have) or "(none)", "| grey:", " ".join(a for a in AREAS if a not in have), flush=True)
    if grey and "--nogrey" not in av:
        greybox(sc, have)

    if "LIGHT" not in have or not sc.world:
        w = bpy.data.worlds.new("gb_night")
        sc.world = w
        bg = w.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.015, 0.022, 0.055, 1.0)
        bg.inputs[1].default_value = 0.45
        # Starter warm apartment floor lamp light
        lp = bpy.data.lights.new("gb_lamp", "POINT")
        lp.energy = 65.0
        lp.color = (1.0, 0.72, 0.42)
        lp.shadow_soft_size = 0.22
        lo = bpy.data.objects.new("gb_lamp", lp)
        lo.location = (L.FLOOR_LAMP["x"], L.FLOOR_LAMP["y"], L.FLOOR_LAMP["z"])
        sc.collection.objects.link(lo)

    j = eye(sc)
    sc.frame_start, sc.frame_end, sc.render.fps = 1, L.FRAMES, L.FPS
    sc.render.resolution_x, sc.render.resolution_y = L.RES
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    settings.apply(sc)
    sc["have"] = " ".join(have)
    return sc, j


def free_cam(sc, v):
    e = sc.camera
    e.animation_data_clear()
    e.data.animation_data_clear()
    e.location = v[:3]
    e.data.angle = math.radians(v[5] if len(v) > 5 else 78.0)
    e.data.dof.use_dof = False
    e.rotation_quaternion = Quaternion((0, 0, 1), math.radians(v[3])) @ Quaternion((1, 0, 0), math.radians(90.0 + v[4]))


if __name__ == "__main__":
    t0 = time.time()
    sc, cam = build()
    threads = int(opt("threads", 0))
    settings.apply(sc, opt("q", "draft"), int(opt("spp", 0)) or None, "--noblur" not in av, threads=threads)
    sc.render.resolution_percentage = int(opt("scale", 50))
    print(f"built in {time.time() - t0:.1f}s", flush=True)
    if "--clay" in av:
        m = bpy.data.materials.new("clay")
        bpy.context.view_layer.material_override = m
    if opt("save"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, opt("save")))
        sys.exit(0)
    out = os.path.join(ROOT, opt("out", "stills/tmp"))
    os.makedirs(out, exist_ok=True)
    ext = ".exr" if "--exr" in av else ".jpg"
    if ext == ".exr":
        settings.exr(sc, "--layers" in av)
    else:
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 92
    jobs = [(int(f), c) for c in (opts("cam") or [None]) for f in opt("frames", "60").split(",")]
    bad = 0
    for f, fc in jobs:
        sc.frame_set(f)
        sc.view_settings.exposure = cam[f - 1][9]
        name = f"f{f:04d}"
        if fc:
            v = [float(x) for x in fc.split(",")]
            free_cam(sc, v)
            name = "cam_" + fc.replace(",", "_") + f"_f{f:04d}"
            sc.view_settings.exposure = float(opt("ev", 0.0))
        sc.render.filepath = os.path.join(out, name + ext)
        t = time.time()
        try:
            bpy.ops.render.render(write_still=True)
            print(f"STILL {sc.render.filepath} {time.time() - t:.1f}s", flush=True)
        except RuntimeError as x:
            bad += 1
            problem(f"frame {f} failed: {str(x)[:200]}")
    if PROBLEMS:
        print(f"{len(PROBLEMS)} PROBLEMS:")
        for x in PROBLEMS:
            print("  !!", x)
    sys.stdout.flush()
    os._exit(1 if bad else 0)
