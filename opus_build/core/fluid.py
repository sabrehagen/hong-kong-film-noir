"""Steam, tyre mist and exhaust: Mantaflow gas simulations baked once to OpenVDB sequences.

No operator is called: with cache type REPLAY the solver writes its cache while the scene is stepped frame by frame. What is kept is one
small .vdb a frame, density only, trimmed of its invisible haze, in assets/vdb_steam/sim/<name>_<hash>/. The hash covers the recipe, the Blender
build and the parameters, so a changed recipe re-bakes and an unchanged one never does. Under HK_SIM_READONLY=1 (every render) nothing bakes at all:
the sequences are the ones pinned in fidelity/simulation_baseline.json, byte for byte, or the stage stops.

  CUDA_VISIBLE_DEVICES= blender -b --factory-startup -P core/fluid.py -- [name ...]
"""
import ast, hashlib, json, math, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from core import paths, vendor

OUT = paths.ROOT + "/assets/vdb_steam/sim"
FPS = 30
# domain size (m) and origin of its floor centre; emitters (x, y, z, radius, height, velocity, density, temperature); lean of a rising plume (metres sideways per metre up); warm-up and kept frames
SIMS = {
    # a row of boiling pots under a canvas roof: vapour leaves the rims fast, leans with the draught, rolls along under the awning
    "wok": dict(size=(2.6, 1.7, 1.5), res=192, warm=70, keep=120, lean=(-.58, .40), roof=1.30, buoy=2.7, dissolve=26, vort=.16, noise=(2, 1.2),
                pots=((.06, -.20, .02, .075, .03, (.10, .05, .72), 1.0, 2.3), (.20, -.10, .02, .060, .03, (-.08, .10, .60), .75, 2.1), (-.30, -.17, .02, .070, .03, (-.12, .06, .64), .85, 2.1), (-.42, -.04, .02, .050, .03, (-.05, .12, .52), .60, 1.9),
                      (.66, -.02, .02, .060, .03, (-.10, .14, .50), .55, 1.8))),
    # exhaust condensing on a cold night: slow puffs that drop, then lift and smear out behind the bumper
    "exhaust": dict(size=(2.4, 1.3, 1.1), res=176, warm=60, keep=120, lean=(-.50, .20), roof=None, buoy=1.3, dissolve=38, vort=.10, noise=(2, 1.2),
                    pots=((.98, 0, .20, .034, .05, (-1.5, 0, -.10), 1.2, 1.1),), pulse=9),
}


def key(name):
    """Digest of what makes a simulation what it is: the body of bake() (read off the syntax tree, comments apart), its parameters and the Blender build."""
    import bpy
    with open(os.path.abspath(__file__)) as f:
        fn = next(n for n in ast.parse(f.read()).body if isinstance(n, ast.FunctionDef) and n.name == "bake")
    return hashlib.sha256(ast.dump(fn).encode() + json.dumps(SIMS[name], sort_keys=True).encode() + f"{FPS} {bpy.app.version_string} {bpy.app.build_hash.decode()}".encode()).hexdigest()[:12]


def folder(name):
    return f"{OUT}/{name}_{key(name)}"


def ready(name):
    """Is it there? bake() asks this before it touches anything, so raising here is what keeps a pinned cache from being baked again or cleared out (bake() itself is hashed, see key(): not a token of it may change)."""
    d = folder(name)
    if vendor.read_only():
        vendor.sealed(folder=d)
    return os.path.exists(f"{d}/meta.json") and len([f for f in os.listdir(d) if f.endswith(".vdb")]) == SIMS[name]["keep"]


def verify(name):
    """Decode a whole sequence and hold it against its recipe; raises on the first thing that is wrong. Returns its files."""
    import openvdb as vdb
    d, c = folder(name), SIMS[name]
    with open(f"{d}/meta.json") as f:
        m = json.load(f)
    vx, want = max(c["size"]) / c["res"] / c.get("noise", (1,))[0], [f"{name}_{i:04d}.vdb" for i in range(1, c["keep"] + 1)]
    if (m["name"], m["frames"]) != (name, c["keep"]) or not np.allclose(m["size"], c["size"]) or not np.isclose(m["voxel"], vx) or not np.allclose(m["origin"], (-c["size"][0] / 2, -c["size"][1] / 2, -.05)):
        raise ValueError(f"meta.json does not match the recipe: {m}")
    if sorted(f for f in os.listdir(d) if f.endswith(".vdb")) != want:
        raise ValueError("files missing or left over")
    mass, step, first, last = [], [], None, None
    shape = [int(round(q / vx)) + 1 for q in c["size"]]
    for f in want:
        g = vdb.read(f"{d}/{f}", "density")
        if g.gridClass != vdb.GridClass.FOG_VOLUME or not g.activeVoxelCount() or not np.allclose(g.transform.voxelSize(), vx):
            raise ValueError(f"{f}: not a fog grid at {vx} m")
        lo, hi = g.evalActiveVoxelBoundingBox()
        a = np.empty([hi[q] - lo[q] + 1 for q in range(3)], np.float32)
        g.copyToArray(a, ijk=lo)
        if not np.isfinite(a).all() or a.min() < 0 or a.max() <= 0:
            raise ValueError(f"{f}: bad density")
        mass.append(float(a.sum()))
        b = np.zeros(shape, np.float32)
        g.copyToArray(b)
        if last is not None:
            step.append(float(np.abs(b - last).sum()))        # how much the picture of the plume changes from one frame to the next, voxel by voxel
        first, last = b if first is None else first, b
    d_ = np.abs(np.diff(mass)) / np.mean(mass)
    if abs(mass[0] - mass[-1]) / np.mean(mass) > max(.02, 1.5 * d_.max()):
        raise ValueError("the loop has a seam: its mass jumps")
    if float(np.abs(first - last).sum()) > 1.25 * max(step):
        raise ValueError(f"the loop has a seam: the last frame does not run into the first ({np.abs(first - last).sum() / max(step):.2f} of the largest step)")
    return want


def bake(name):
    """Simulate `name` if its cache is missing. Returns its folder."""
    import bpy, openvdb as vdb
    dst = folder(name)
    if ready(name):
        return dst
    c = SIMS[name]
    for d in (bpy.data.objects, bpy.data.meshes):
        for o in list(d):
            d.remove(o)
    s = bpy.context.scene
    s.render.fps, s.frame_start, s.frame_end = FPS, 1, c["warm"] + c["keep"]
    s.gravity = tuple(-9.81 * q for q in (*c["lean"], 1.0))      # force fields can only be made by an operator: the draught is a tilt of "up" instead
    work = tempfile.mkdtemp(prefix="fluid_")

    def box(nm, lo, hi):
        v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        me = bpy.data.meshes.new(nm)
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new(nm, me)
        s.collection.objects.link(o)
        return o

    def drum(nm, x, y, z, r, h, n=28):
        v = [(x + r * math.cos(a), y + r * math.sin(a), q) for q in (z, z + h) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        me = bpy.data.meshes.new(nm)
        me.from_pydata(v, [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
        o = bpy.data.objects.new(nm, me)
        s.collection.objects.link(o)
        return o
    sx, sy, sz = c["size"]
    dom = box("domain", (-sx / 2, -sy / 2, -.05), (sx / 2, sy / 2, sz - .05))
    ds_m = dom.modifiers.new("Fluid", "FLUID"); ds_m.fluid_type = "DOMAIN"
    ds = ds_m.domain_settings
    ds.domain_type, ds.resolution_max, ds.use_adaptive_domain = "GAS", c["res"], False
    ds.vorticity, ds.use_noise = c["vort"], "noise" in c
    if "noise" in c:                                          # wavelet turbulence: curls half a voxel wide laid over the solved flow
        ds.noise_scale, ds.noise_strength, ds.noise_pos_scale, ds.noise_time_anim = *c["noise"], 2.0, .1
    ds.alpha, ds.beta = c["buoy"] * .25, c["buoy"]
    ds.use_dissolve_smoke, ds.dissolve_speed, ds.use_dissolve_smoke_log = True, c["dissolve"], True
    ds.timesteps_min, ds.timesteps_max, ds.cfl_condition = 1, 3, 4.0
    ds.cache_type, ds.cache_data_format, ds.openvdb_cache_compress_type = "REPLAY", "OPENVDB", "BLOSC"
    ds.cache_directory, ds.cache_frame_start, ds.cache_frame_end = work, 1, s.frame_end
    for w in ("use_collision_border_front", "use_collision_border_back", "use_collision_border_left", "use_collision_border_right", "use_collision_border_top"):
        setattr(ds, w, False)
    ds.use_collision_border_bottom = True
    rng = np.random.default_rng(7)
    for i, (x, y, z, r, h, v, dens, temp) in enumerate(c["pots"]):
        o = drum(f"pot{i}", x, y, z, r, h)
        m = o.modifiers.new("Fluid", "FLUID"); m.fluid_type = "FLOW"
        f = m.flow_settings
        f.flow_type, f.flow_behavior, f.density, f.temperature = "SMOKE", "INFLOW", dens, temp
        f.use_initial_velocity, f.velocity_coord = True, v
        f.surface_distance, f.volume_density = .6, 1.0
        t = 1
        while t < s.frame_end:                                # nothing boils evenly
            k = rng.uniform(.35, 1.25)
            if c.get("pulse"):
                k *= 1.0 if (t // c["pulse"]) % 2 else .30
            f.density = dens * k
            f.keyframe_insert("density", frame=t)
            f.velocity_coord = tuple(q * (.75 + .35 * k) + rng.normal(0, .10) for q in v)
            f.keyframe_insert("velocity_coord", frame=t)
            t += int(c.get("pulse") or rng.integers(5, 13))
    if c["roof"]:                                             # the awning, pitched towards the street
        me = bpy.data.meshes.new("roof")
        z = c["roof"]
        me.from_pydata([(-sx, -sy, z + .16), (sx, -sy, z + .16), (sx, sy, z - .14), (-sx, sy, z - .14)] + [(-sx, -sy, z + .22), (sx, -sy, z + .22), (sx, sy, z - .08), (-sx, sy, z - .08)], [],
                       [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        o = bpy.data.objects.new("roof", me); s.collection.objects.link(o)
        m = o.modifiers.new("Fluid", "FLUID"); m.fluid_type = "EFFECTOR"
        m.effector_settings.surface_distance = .5
    dg = bpy.context.evaluated_depsgraph_get()
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg.update()
        if f % 20 == 0:
            print(f"[fluid] {name} {f}/{s.frame_end}", flush=True)
    up, data = c.get("noise", (1,))[0], f"{work}/{'noise' if 'noise' in c else 'data'}"
    src = {int(f.split("_")[-1].split(".")[0]): f"{data}/{f}" for f in os.listdir(data) if f.endswith(".vdb")}
    names = [g.name for g in vdb.readAllGridMetadata(src[s.frame_end])]
    grid = next(n for n in ("density_noise", "density") if n in names)
    tmp = f"{dst}.{os.getpid()}.tmp"
    os.makedirs(tmp, exist_ok=True)
    top = []
    vx = max(c["size"]) / c["res"] / up
    shape, fade, w0 = [int(round(q / vx)) + 1 for q in c["size"]], 24, c["warm"] + 1

    def density(f):
        a = np.zeros(shape, np.float32)
        vdb.read(src[f], grid).copyToArray(a, ijk=(0, 0, 0))
        return a
    for i in range(c["keep"]):
        a, w = density(w0 + i), (i - (c["keep"] - fade) + 1) / (fade + 1)
        if w > 0:                                             # the last second melts into what came before the first frame: the loop has no seam
            a = a * (1 - w) + density(w0 + i - c["keep"]) * w
        a[a < .012] = 0
        top.append(float(np.percentile(a[a > 0], 98)) if (a > 0).any() else 0.0)
        o = vdb.FloatGrid(0.0)
        o.copyFromArray(a, tolerance=2e-3)
        o.transform = vdb.createLinearTransform(voxelSize=vx)
        o.name, o.gridClass, o.saveFloatAsHalf = "density", vdb.GridClass.FOG_VOLUME, True
        vdb.write(f"{tmp}/{name}_{i + 1:04d}.vdb", grids=[o])
    with open(f"{tmp}/meta.json", "w") as f:
        json.dump(dict(name=name, frames=c["keep"], peak=round(float(np.median(top)), 4), size=c["size"], voxel=vx, origin=[-sx / 2, -sy / 2, -.05]), f)
    for old in os.listdir(OUT):                               # superseded bakes
        if old.startswith(name + "_") and f"{OUT}/{old}" != tmp:
            shutil.rmtree(f"{OUT}/{old}")
    os.replace(tmp, dst)
    shutil.rmtree(work)
    print(f"[fluid] {name}: {c['keep']} frames, {sum(os.path.getsize(f'{dst}/{f}') for f in os.listdir(dst)) / 1e6:.1f} MB", flush=True)
    return dst


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    os.chdir(tempfile.gettempdir())                           # the solver drops its noise tile wherever it is started
    for n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None) or SIMS:
        bake(n)
        print(f"[fluid] {n}: {len(verify(n))} grids verified", flush=True)
