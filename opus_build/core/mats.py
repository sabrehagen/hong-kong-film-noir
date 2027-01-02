"""Material library: every material in the film is defined here once, written
to publish/lib_materials.blend, and linked by the geometry modules.

House rules: no ShaderNodeAmbientOcclusion, no drivers, no light-path tricks.
Wetness is physical: dark, low-roughness films over rough substrates.
"""
import bpy, math, os
from . import paths, world as W
from .signs_data import SIGNS, TUBE_D
from .vendor import local
from .nt import NT

_img = {}


def image(path, data=False):
    """One datablock per file AND per reading of it: the same map asked for as colour and as data is two images, never one in the wrong space."""
    path = local(path)
    k = (path, bool(data))
    if k in _img:
        return _img[k]
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    if im.colorspace_settings.interop_id != ("data" if data else "srgb_rec709_display"):
        raise RuntimeError(f"{path}: read as {im.colorspace_settings.interop_id}")
    if os.path.basename(path).startswith("sign_") and not data:
        im.alpha_mode = "STRAIGHT"
    _img[k] = im
    return im


AMBIENT = {"Asphalt031", "Asphalt033", "Concrete034", "Rust009"}
SCANS = {"american_walnut_veneer", "herringbone_parquet", "denim_fabric_04", "fabric_leather_01", "brushed_concrete_04",
         "concrete_pavers_02", "brick_pavement", "brick_wall_04", "green_metal_rust", "metal_grate_rusty"}


def ph(name, kind):
    """Scanned map by asset name; kind is Diffuse, Rough or Displacement."""
    if name in AMBIENT:
        k = {"Diffuse": "Color", "Rough": "Roughness"}.get(kind, kind)
        return image(f"{paths.CC0_AC}/{name}/{name}_2K-JPG_{k}.jpg", kind != "Diffuse")
    if name in SCANS:
        k = {"Diffuse": "diff", "Rough": "rough", "Displacement": "disp"}[kind]
        return image(f"{paths.CC0_PH}/textures/{name}/{name}_{k}_2k.jpg", kind != "Diffuse")
    ext = "png" if kind == "Displacement" else "jpg"
    return image(f"{paths.PH}/{name}/{name}_{kind}_2k.{ext}", kind != "Diffuse")


def hd(name, kind="Displacement"):
    """4K scan fetched by core/fetch.py: heights and normals are float EXR, colour and roughness 8 bit."""
    d = f"{paths.ROOT}/assets/cc0_r12"
    if os.path.isdir(f"{d}/ambientcg/{name}"):
        k = {"Diffuse": "Color", "Rough": "Roughness", "nor_gl": "NormalGL"}.get(kind, kind)
        return image(f"{d}/ambientcg/{name}/{name}_4K-PNG_{k}.png", kind != "Diffuse")
    k, e = {"Diffuse": ("diff", "jpg"), "Rough": ("rough", "jpg"), "Displacement": ("disp", "exr"), "nor_gl": ("nor_gl", "exr")}[kind]
    return image(f"{d}/polyhaven/{name}/{name}_{k}_4k.{e}", kind != "Diffuse")


def bounded(k, h, lo, hi, amp):
    """Height h as true displacement of at most +-amp metres, clamped between its levels lo and hi, and only where a patch was cut for it (`diced`)."""
    q = k.n("ShaderNodeMapRange", {"Value": h, "From Min": lo, "From Max": hi, "To Min": -amp, "To Max": amp}, clamp=True).outputs["Result"]
    return k.mul(q, k.n("ShaderNodeAttribute", attribute_name="diced").outputs["Fac"])


def garment(name, kind):
    """diffuse, normal or ao map of a fitted MakeHuman garment (core/garments.py)."""
    return image(f"{paths.ROOT}/assets/cc0_r12/makehuman/makehuman_system_assets/clothes/{name}/{name}_{kind}.png", kind != "diffuse")


def flat(k, h, dist, nrm=(0, 0, 1)):
    """Normal of a water skin lying level over whatever is under it: only its own waves tilt it."""
    return k.bump(h, 1.0, dist, k.comb(*nrm))


def gr(name, kind="Displacement"):
    """Map from the grime pack (both naming schemes): Diffuse, Rough, Displacement or nor_gl."""
    d = f"{paths.GRIME}/polyhaven/{name}"
    if os.path.isdir(d):
        res = "4k" if name in ("denim_fabric", "denim_fabric_06", "cotton_jersey", "rough_linen", "poly_wool_herringbone") else "2k"
        k = {"Diffuse": "diffuse", "Rough": "rough", "Displacement": "displacement"}.get(kind, kind)
        return image(f"{d}/{name}_{k}_{res}.jpg", kind != "Diffuse")
    res, k = "4K" if name.startswith("Fabric") else "2K", {"Diffuse": "Color", "Rough": "Roughness", "nor_gl": "NormalGL"}.get(kind, kind)
    return image(f"{paths.GRIME}/ambientcg/{name}/{name}_{res}-JPG_{k}.jpg", kind != "Diffuse")


def lv(k, im, v, lo, hi, box=True):
    """A scan as a 0..1 mask between two of its own levels (0..255)."""
    return k.step(k.n("ShaderNodeRGBToBW", {0: k.img(im, v, box)}).outputs[0], lo / 255, hi / 255)


def smears(k, v, box=True):
    """Hand smears, wiped dirt and dried splashes: 0 clean .. 1 dull."""
    return k.m("MAXIMUM", lv(k, gr("SurfaceImperfections003", "Opacity"), v, 32, 62, box), k.mul(lv(k, gr("SurfaceImperfections013", "Opacity"), k.map(v, 1.7, (.3, .6, .1)), 26, 86, box), .9))      # levels are the scans' own: median to 95th percentile


def runs(k, v, box=True):
    """Rain on an upright face from the leak scans: (streak film, standing beads)."""
    film = k.m("MAXIMUM", k.sub(1.0, lv(k, gr("Leaking012A", "Rough"), v, 9, 33, box)), k.mul(lv(k, gr("Leaking019C", "Rough"), k.map(v, 1.3, (.2, 0, .5)), 4, 24, box), .8))
    beads = k.m("MAXIMUM", lv(k, gr("Leaking012A"), v, 5, 34, box), lv(k, gr("Leaking013A"), k.map(v, .8, (.4, .1, 0)), 6, 30, box))
    return film, beads


def facets(k, p, sc, deg):
    """Random tilt per grain: horizontal part of the normal of a wet stone chip lying up to `deg` off level."""
    t = 2 * math.tan(math.radians(deg))
    return k.n("ShaderNodeVectorMath", {0: k.voro(p, sc, "Color"), 1: (t, t, 0), 2: (-t / 2, -t / 2, 0)}, operation="MULTIPLY_ADD").outputs[0]


def facing(k, b):
    """The lean, `b` strong, towards whoever looks: of all the slopes of a stirred film one sees at a low angle mostly those turned to the eye, so what stands high over the street comes down into it."""
    return k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeNewGeometry").outputs["Incoming"], 1: (1, 1, 0)}, operation="MULTIPLY").outputs[0], "Scale": b}, operation="SCALE").outputs[0]


def chop(k, p, sc, t):
    """The tilt of a skin of water the rain keeps moving: as wide a scatter as facets() gives, but it swings over from one lean to the next without an edge, so a sign lies in it
    in curling ribbons that hang together and not in chips. `t` is the tangent across the full range of the noise, whose middle two thirds span about a quarter of it."""
    return k.n("ShaderNodeVectorMath", {0: k.noise(p, sc, 1, .5, .4, color=True), 1: (t, t, 0), 2: (-t / 2, -t / 2, 0)}, operation="MULTIPLY_ADD").outputs[0]


def meniscus(k, p, near):
    """Height of the film over wet gravel, in the units of flat(): it climbs every chipping and sags between them, stirred by the rain. One unbroken
    skin, so what it mirrors comes back as a net of curved glints that hangs together. Dies away with distance, where it is roughness (near = 1 close to)."""
    q = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 34, 2, .5, color=True), "Scale": .010}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    over = k.mul(k.voro(q, 96, feature="SMOOTH_F1"), -2.1)     # 10 mm stones
    return k.mul(k.add(over, k.mul(k.noise(p, 58, 2, .5, .6), 2.9)), near)


def voro2(k, v, sc, out="Distance"):
    """Voronoi cells of the xy plane. Cut through the 3D pattern instead, most spots lie above or below the face and are never seen."""
    return k.n("ShaderNodeTexVoronoi", {"Vector": v, "Scale": sc, "Randomness": 1.0}, voronoi_dimensions="2D", feature="F1").outputs[out]


def rain_rings(k, p, clock, cells, near=None):
    """Rings of falling drops: each cell of each size re-fires on its own clock. `near`: where it is 1, at his feet, a ring opens three quarters as far, with finer crests and a thinner rim: three or four clear circles, which one can still count between the signs."""
    rings = None
    for sc, off in cells:
        q = k.map(p, sc, (off * 7, off * 3, 0))
        d, cc = k.voro(q, 1.0), k.xyz(k.voro(q, 1.0, "Color"))
        ph_ = k.m("FRACT", k.add(k.add(clock, off), k.mul(cc[1], 7.0)))
        rr = k.mul(ph_, .40 if near is None else k.lerp(near, .40, .30))
        wave = k.m("SINE", k.mul(k.sub(d, rr), 125.0 if near is None else k.lerp(near, 125.0, 160.0)))
        env = k.mul(k.step(k.m("ABSOLUTE", k.sub(d, k.mul(rr, .80))), .105 if near is None else k.lerp(near, .105, .10), .0), k.mul(k.sub(1.0, k.mul(ph_, .8)), k.step(cc[0], .46, .50)))      # three or four hairline crests
        g = k.mul(wave, env)
        rings = g if rings is None else k.add(rings, g)
    return rings


def rain_clock(k):
    t = k.n("ShaderNodeValue", label="rain_clock")            # keyed value, no driver
    t.outputs[0].default_value = 0.0; t.outputs[0].keyframe_insert("default_value", frame=1)
    t.outputs[0].default_value = 2.4 * W.FRAMES / W.FPS; t.outputs[0].keyframe_insert("default_value", frame=W.FRAMES)
    return t.outputs[0]


def tilted(k, nrm, vec, w):
    """Normal `nrm` leaned by `vec` with weight w."""
    s = k.n("ShaderNodeVectorMath", {0: vec, "Scale": w}, operation="SCALE").outputs[0]
    return k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: nrm, 1: s}, operation="ADD").outputs[0]}, operation="NORMALIZE").outputs[0]


def drawn_out(k, nrm, w, sx, sy=1.34):
    """Normal `nrm` with its lean across the line of sight (x, for whoever looks down at the kerb) cut to `sx`, and the lean along it made `sy` times as strong, where w is 1: what lies in the water is drawn out towards him and not spread sideways."""
    q = k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: nrm, 1: k.comb(sx, sy, 1.0)}, operation="MULTIPLY").outputs[0]}, operation="NORMALIZE").outputs[0]
    return k.n("ShaderNodeMix", {0: w, 4: nrm, 5: q}, data_type="VECTOR").outputs[1]


def lanes(k, p):
    """Where tyres have dragged the water off the near lane by the cafe: 1 in the all but drained strips, 0 in the glossy ones between them, a hand or two wide and yards long, running the way one walks up to them (Shot 05).
    Asphalt and pools ask the same question of the same noise, so a strip runs on from one into the other. From nine metres on the strips are too narrow to tell, and the film is one again."""
    q = k.map(p, rot=(0, 0, -.235))
    return k.mul(k.step(k.add(k.mul(k.noise(k.map(q, (.30, 4.6, 1)), 1.0, 2, .5), .72), k.mul(k.noise(k.map(q, (1.0, 15, 1)), 1.0, 2, .6), .28)), .600, .505), closeup(k, 9.5, 7.0))


def closeup(k, far=3.4, near=2.0):
    """1 where single grains can be resolved, 0 where they average out into the roughness (texture LOD)."""
    return k.step(k.n("ShaderNodeCameraData").outputs["View Distance"], far, near)


def grey(k, col, lo, hi):
    """Detail of a scan as a 0..1 mask, whatever its own colour."""
    return k.step(k.n("ShaderNodeRGBToBW", {0: col}).outputs[0], lo, hi)


def tex(name, data=False):
    return image(f"{paths.TEX}/{name}.png", data)


def new(name):
    if name in bpy.data.materials:
        raise ValueError("duplicate material name: " + name)
    m = bpy.data.materials.new(name)
    m.use_fake_user = True
    if m.node_tree is None:
        m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, NT(m.node_tree)


def out(k, surf=None, vol=None, disp=None, mid=0.0):
    """`disp` is a height in metres: true displacement where the mesh is diced finely enough (core/geo.py micro), bump for what is finer still."""
    o = k.n("ShaderNodeOutputMaterial")
    if disp is not None:
        k.set(o.inputs["Displacement"], k.n("ShaderNodeDisplacement", {"Height": disp, "Midlevel": mid, "Scale": 1.0}, space="WORLD"))
        next(m for m in bpy.data.materials if m.node_tree == k.t).displacement_method = "BOTH"
    if surf is not None:
        k.set(o.inputs["Surface"], surf)
    if vol is not None:
        k.set(o.inputs["Volume"], vol)


def bsdf(k, color, rough=0.5, metal=0.0, normal=None, ior=1.45, coat=0.0, coat_r=0.05, emit=None, estr=0.0,
         alpha=None, trans=None, sheen=0.0, coat_n=None, sss=None, coat_ior=None, spec=None):
    i = {"Base Color": color, "Roughness": rough, "Metallic": metal, "IOR": ior, "Coat Weight": coat, "Coat Roughness": coat_r,
         "Sheen Weight": sheen}
    if normal is not None: i["Normal"] = normal
    if coat_n is not None: i["Coat Normal"] = coat_n
    if coat_ior is not None: i["Coat IOR"] = coat_ior
    if spec is not None: i["Specular IOR Level"] = spec       # .5 is what the IOR says; under water it is a tenth of that
    if emit is not None: i["Emission Color"] = emit; i["Emission Strength"] = estr
    if alpha is not None: i["Alpha"] = alpha
    if trans is not None: i["Transmission Weight"] = trans
    if sss is not None: i["Subsurface Weight"] = sss; i["Subsurface Scale"] = 0.02
    return k.n("ShaderNodeBsdfPrincipled", i)


def simple(name, color, rough=0.5, metal=0.0, grime=0.25, scale=6.0, bump=0.0, wet=0.0, **kw):
    """Uniform material broken up with object-space grime and rain film."""
    m, k = new(name)
    v = k.obj()
    g = k.noise(v, scale, 5, .6)
    c = k.mix(k.step(g, .35, .75), tuple(x * (1 - grime) for x in color), color)
    r = k.lerp(k.noise(v, scale * 2.3, 3), max(.03, rough * .65 - wet * .3), min(1, rough * 1.3))
    n = k.bump(k.noise(v, scale * 14, 3), bump, .002) if bump else None
    if wet:
        d = k.voro(v, 95, rand=1.0)
        n = k.bump(k.step(d, .38, .10), wet, .0016, n)
    out(k, bsdf(k, c, r, metal, n, **kw))
    return m


def cloth_of(name, cols, scale):
    """Plain cotton whose colour is picked per object: one mesh, a street of different men."""
    m, k = new(name)
    p, q = k.obj(), k.mul(k.rnd(), len(cols) - .001)
    c = cols[0]
    for i, o in enumerate(cols[1:], 1):
        c = k.mix(k.m("GREATER_THAN", q, float(i)), c, o)
    v = k.map(p, 3.0)
    w = lv(k, gr("cotton_jersey"), v, 60, 190)
    c = k.tint(k.tint(c, k.mix(w, (.78, .78, .78), (1.18, 1.18, 1.18))), k.mix(k.noise(p, 6, 5, .66), (.74, .74, .74), (1.18, 1.18, 1.18)))
    out(k, bsdf(k, c, .88, 0, k.bump(k.add(k.img(gr("cotton_jersey"), v, True), k.mul(k.noise(p, scale, 4), 1.6)), .9, .0018), sheen=.06))


def pbr(name, folder, scale=0.5, tint=(1, 1, 1), rmul=1.0, radd=0.0, nstr=1.0, streak=0.0, damp=0.0, dirt=(.05, .035, .022), uv=False, val=1.0, film=0.0, soot=0.0):
    """Box-projected Poly Haven set + vertical rain streaks + damp patches."""
    m, k = new(name)
    p = k.uv() if uv else k.obj()
    v = k.map(p, scale)
    c = k.img(ph(folder, "Diffuse"), v, not uv)
    c = k.tint(c, tuple(t * val for t in tint))
    rg = k.img(ph(folder, "Rough"), v, not uv)
    r = k.add(k.mul(rg, rmul), radd)
    h = k.img(ph(folder, "Displacement"), v, not uv)
    if streak:
        sv = k.map(p, (3.2, 3.2, .16))
        s = k.step(k.noise(sv, 2.0, 6, .62), .46, .72)
        b = k.step(k.noise(p, .9, 5, .6), .40, .70)
        f = k.mul(k.m("ADD", k.mul(s, .65), k.mul(b, .45), clamp=True), streak)
        c = k.mix(f, c, dirt)
    if soot:                                                  # decades of exhaust and black mould, heaviest in runs
        a = k.step(k.noise(k.map(p, (1.0, 1.0, .30)), 1.5, 8, .72), .44, .64)
        b = k.step(k.noise(k.map(p, (1, 1, .55)), 8.5, 7, .74), .47, .66)
        c = k.mix(k.mul(k.m("ADD", k.mul(a, .70), k.mul(b, .50), clamp=True), soot), c, (.020, .0165, .0125))
        flk = k.step(k.noise(p, 3.1, 8, .74), .640, .655)      # render blown to bare grey cement
        c = k.mix(k.mul(flk, .75), c, k.mix(k.noise(p, 40, 4), (.060, .052, .043), (.150, .130, .108)))
        h = k.sub(h, k.mul(flk, .8))
    if damp:
        w = k.mul(k.step(k.noise(p, 1.3, 4), .40, .62), damp)
        c = k.mix(w, c, k.tint(c, (.5, .47, .45)))
        r = k.lerp(w, r, .16)
    if film:
        flat = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .8, .95)
        pud = k.mul(flat, k.step(k.add(k.mul(k.noise(p, 1.5, 3), .7), k.mul(k.noise(p, 8, 3), .3)), .455, .510))
        c = k.mix(k.mul(pud, .55), c, k.tint(c, (.35, .34, .32)))
        cn = k.bump(k.add(k.mul(k.noise(p, 24, 3, .55, .5), 1.4), k.mul(k.noise(p, 95, 2, .5), k.lerp(pud, .8, .1))), 1.0, k.lerp(pud, .0017, .0007))
        out(k, bsdf(k, c, r, 0, k.bump(h, nstr, k.lerp(pud, .012, .003)), coat=k.lerp(pud, film, 1.0), coat_r=k.lerp(pud, k.lerp(k.noise(p, 11, 3), .045, .12), .020), coat_n=cn))
        return m
    out(k, bsdf(k, c, r, 0, k.bump(h, nstr, .012)))
    return m


def facade(name, tint, over="concrete_wall_007", scale=.42, val=1.0, soot=.70, peel=.5):
    """Decades of Mong Kok weather on render: grey-cream cement paint, chalked and blotched, patched in raw cement, blown to
    the plaster, black mould spreading in clouds and dripping in short uneven runs, rust under the fixings, rain sheen."""
    m, k = new(name)
    p = k.obj()
    v, v2 = k.map(p, scale), k.map(p, scale * .62, (.31, .17, .55))
    lum = lambda im, vec, lo, hi: grey(k, k.img(im, vec, True), lo, hi)
    n1, n2, n3 = k.noise(p, 1.1, 8, .70), k.noise(p, 5.2, 8, .72), k.noise(p, 19, 7, .74)
    paint = k.mix(lum(gr(over, "Diffuse"), v, .10, .42), (.150, .138, .118), (.375, .350, .300))
    paint = k.tint(paint, k.mix(k.noise(p, .55, 5, .62), (.74, .76, .78), (1.20, 1.14, 1.04)))
    raw = k.mix(lum(gr("concrete_wall_006", "Diffuse"), v2, .08, .36), (.085, .082, .077), (.235, .225, .205))
    a = k.step(k.add(k.add(k.mul(n1, .52), k.mul(n2, .33)), k.mul(n3, .15)), .470, .515)      # where the last coat of paint has gone
    pl, plh = k.img(gr("rough_plaster_broken", "Diffuse"), k.map(p, scale * .9, (.7, .2, .4)), True), k.img(gr("rough_plaster_broken"), k.map(p, scale * .9, (.7, .2, .4)), True)
    b = k.step(k.add(k.mul(k.noise(p, .75, 7, .72, .4), .7), k.mul(n2, .3)), .555, .570)      # where the plaster itself has let go
    c = k.mix(k.mul(a, peel), paint, raw)
    lip = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.add(k.add(k.mul(n1, .52), k.mul(n2, .33)), k.mul(n3, .15)), .468)), .010, .002), peel)      # the curled edge of the paint film
    c = k.mix(k.mul(lip, .55), c, (.42, .40, .35))
    c = k.mix(k.mul(b, .85), c, k.tint(pl, (.72, .66, .58)))
    c = k.tint(c, tuple(t * val for t in tint))
    cloud = k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, .55)), 1.5, 9, .74), .62), k.mul(n2, .38)), .455, .600)      # mould and soot in clouds
    drip = k.mul(k.step(k.noise(k.map(p, (7.5, 7.5, .42)), 1.6, 7, .70, .5), .50, .66), k.step(k.noise(p, 1.3, 5, .66), .40, .60))      # short, broken, never ruler straight
    film, beads = runs(k, k.map(p, .85))
    dirt = k.mul(k.m("ADD", k.add(k.mul(cloud, .74), k.mul(drip, .42)), k.mul(film, .30), clamp=True), soot)
    c = k.mix(k.mul(dirt, .90), c, k.mix(n3, (.018, .017, .015), (.055, .050, .044)))
    c = k.mix(k.mul(k.mul(k.step(n3, .50, .62), k.step(k.noise(k.map(p, (1, 1, .4)), 2.2, 7, .7), .54, .66)), .60), c, (.120, .054, .020))        # rust weeping from the rebar
    c = k.mix(k.mul(k.step(k.noise(p, 13, 6, .75), .56, .70), .26), c, (.034, .040, .026))                           # algae speckle
    c = k.tint(c, k.mix(k.noise(p, 75, 4, .72), (.80, .80, .80), (1.20, 1.20, 1.20)))
    trowel = k.step(k.m("ABSOLUTE", k.sub(k.noise(p, 17, 5, .66, .6), .5)), .045, .008)      # pale arrises the trowel left in the plaster
    lift_, held = k.m("FRACT", k.mul(k.xyz(p)[2], 1 / .61)), k.step(k.noise(p, 2.7, 5, .66), .40, .58)      # and here and there the boards of the formwork: a dark joint with a pale lip over it
    c = k.mix(k.mul(k.m("MAXIMUM", trowel, k.mul(k.mul(k.step(lift_, .020, .032), k.step(lift_, .060, .044)), held)), .20), c, k.tint(c, (1.90, 1.84, 1.74)))
    c = k.mix(k.mul(k.mul(k.step(lift_, .022, .012), held), .36), c, k.tint(c, (.42, .40, .38)))
    grit = k.add(k.add(k.mul(k.img(gr(over), v, True), .6), k.mul(k.img(gr("Plaster007"), k.map(p, 1.6, (.2, .4, .1)), True), .5)), k.mul(k.noise(p, 90, 5, .7), .35))
    h = k.add(k.sub(k.add(k.mul(grit, 1.0), k.mul(k.mul(plh, b), 1.4)), k.mul(k.add(k.mul(a, peel), k.mul(b, 1.6)), .75)), k.mul(lip, .5))
    wet = k.m("MAXIMUM", k.mul(film, .8), k.mul(k.step(n1, .52, .64), .5))
    out(k, bsdf(k, c, k.lerp(wet, k.lerp(n2, .78, .96), k.lerp(n2, .34, .62)), 0, k.bump(h, 1.0, .011), coat=k.mul(wet, .40), coat_r=.20, coat_n=k.bump(k.add(k.mul(beads, 1.0), k.mul(h, .5)), .8, .003)))
    return m


def leak_decal(name, tone, dens):
    """Stain that hangs below a ledge, bracket or air conditioner. Each quad sits in its own unit UV
    cell: u runs across the stain, v up it; the whole-number part picks which piece of the scans it shows."""
    m, k = new(name)
    u, v, _ = k.xyz(k.uv())
    x, t, cu, cv = k.m("FRACT", u), k.m("FRACT", v), k.m("FLOOR", u), k.m("FLOOR", v)
    w = k.comb(k.add(k.mul(cu, .317), k.mul(x, .85)), k.add(k.mul(cv, .371), k.mul(t, .8)), 0)
    film = k.sub(1.0, lv(k, gr("Leaking012A", "Rough"), w, 8, 36, False))
    bead = lv(k, gr("Leaking019C", "Rough"), k.map(w, 1.2, (.3, 0, 0)), 3, 22, False)
    soft = k.step(k.noise(k.map(w, (6.5, .55, 1)), 2.0, 7, .72), .36, .66)
    side = k.step(k.add(k.m("MINIMUM", x, k.sub(1.0, x)), k.mul(k.sub(k.noise(k.map(w, (1, .4, 1)), 9, 4), .5), .16)), .0, .20)
    fade = k.mul(k.pow(k.add(t, k.mul(k.sub(soft, .5), .35)), 1.35), k.step(t, 1.0, .97))
    a = k.mul(k.m("ADD", k.mul(soft, .80), k.add(k.mul(film, .50), k.mul(bead, .45)), clamp=True), k.mul(k.mul(fade, side), dens))
    c = k.mix(k.noise(w, 7, 5), tone, tuple(q * .35 for q in tone))
    out(k, bsdf(k, c, .62, 0, alpha=k.m("ADD", a, 0.0, clamp=True)))
    return m


def rust(name, tone=(.17, .065, .03), dark=(.035, .022, .018), amount=.5, wet=.25):
    m, k = new(name)
    p = k.pos() if name in ("steel_rust", "steel_case") else k.obj()      # fixed steel: world axes, so rain always runs down whatever way the part was modelled
    a = k.step(k.noise(p, 7, 6, .65), .5 - amount * .4, .78 - amount * .3)
    f = k.noise(p, 60, 4)
    sc = k.img(ph("Rust009", "Diffuse"), k.map(p, 1.6), True)
    cs, ch = k.img(gr("rust_coarse_01", "Diffuse"), k.map(p, 1.1), True), k.img(gr("rust_coarse_01"), k.map(p, 1.1), True)
    c = k.mix(a, k.mix(k.img(gr("Metal063", "Rough"), k.map(p, 1.4), True), tuple(x * .5 for x in dark), tuple(x * 2.0 for x in dark)),
              k.mix(.62, k.mix(f, tone, tuple(x * .45 for x in tone)), k.tint(k.mix(k.noise(p, 3, 4), sc, cs), tuple(min(1, x * 3.4) for x in tone))))
    film, beads = runs(k, k.map(p, 1.5))
    c = k.mix(k.mul(film, .55), c, tuple(x * .30 for x in tone))
    r = k.lerp(a, k.lerp(smears(k, k.map(p, 1.2)), .56, .74), k.lerp(wet, .92, .62))
    h = k.add(k.add(k.mul(k.noise(p, 60, 6, .75), .6), k.img(ph("Rust009", "Displacement"), k.map(p, 1.6), True)), k.mul(ch, .8))
    out(k, bsdf(k, c, r, k.lerp(a, .22, .0), k.bump(h, .95, .0065), coat=k.mul(k.m("MAXIMUM", k.mul(film, .35), beads), .30), coat_r=k.lerp(beads, .38, .16), coat_n=k.bump(beads, .8, .0025)))      # rain runs down the rust in a dull skin, not in bright bars
    return m


def paint_chip(name, color, under=(.30, .24, .17), rustc=(.13, .05, .025), chips=.55, rough=.42, scale=5.0, z_wear=0.0, edge_wear=0.0, sockets=()):
    """Layered peeling enamel over primer over rust/timber with lifted edges. `edge_wear`: how far the arrises of a moulding are rubbed through, to the pale primer and no deeper.
    `sockets`: heights of the iron rings on a downpipe, under which the rust has run."""
    m, k = new(name)
    p = k.obj()
    n1 = k.noise(p, scale, 7, .66, .35)
    n2 = k.noise(k.map(p, 1, (3, 1, 7)), scale * 2.6, 6, .6)
    t = k.add(k.mul(n1, .65), k.mul(n2, .35))
    if z_wear:
        t = k.add(t, k.mul(k.step(k.xyz(p)[2], .9, .0), z_wear))
    rubbed = k.add(t, k.mul(k.mul(k.step(k.n("ShaderNodeNewGeometry").outputs["Pointiness"], .545, .575), k.step(k.noise(p, 23, 5, .70), .40, .58)), edge_wear * .25)) if edge_wear else t
    a = k.step(rubbed, chips, chips + .015)
    b = k.step(t, chips + .045, chips + .07)
    lum = k.noise(p, 2.2, 5, .6)
    pc = k.mix(lum, tuple(x * .55 for x in color), tuple(min(1, x * 1.35) for x in color))
    sm = smears(k, k.map(p, 1.35))
    film, beads = runs(k, k.map(p, 1.7))
    pc = k.mix(k.mul(sm, .48), pc, tuple(x * .30 for x in color))                       # ground-in dirt, never one clean tone
    pc = k.mix(k.mul(film, .60), pc, (.050, .024, .010))                                # rust-brown water marks down the paint
    rt = k.tint(k.img(gr("rusty_metal_05", "Diffuse"), k.map(p, 1.9), True), tuple(min(1, x * 5) for x in rustc))
    c = k.mix(b, k.mix(a, pc, under), k.mix(.6, rustc, rt))
    if sockets:                                               # only the pipes on the front of #408 stand at these heights in their own space (modules/home.py)
        px_, py_, pz_ = k.xyz(p)
        run_ = k.noise(k.map(p, (46, 46, 1.6)), 1.0, 4, .62, .3)
        weep = None
        for s in sockets:
            d_ = k.add(k.sub(s, pz_), k.mul(k.sub(k.noise(p, 52, 4, .7), .5), .030))
            l_ = k.add(.088, k.mul(k.step(run_, .46, .72), .34))      # dense and whole at the ring, then a few crooked threads, no two of a length
            w_ = k.mul(k.step(d_, l_, k.mul(l_, .62)), k.step(d_, -.035, -.020))
            weep = w_ if weep is None else k.m("MAXIMUM", weep, w_)
        weep = k.mul(weep, k.mul(k.step(k.m("ABSOLUTE", k.add(py_, .10)), .16, .12), k.step(pz_, 1.75, 1.65)))
        c = k.mix(k.mul(weep, .93), c, k.mix(k.step(k.noise(p, 30, 5, .68), .34, .64), (.026, .017, .012), (.098, .041, .021)))
    h = k.add(k.add(k.mul(k.sub(1.0, a), 1.0), k.mul(k.noise(p, 70, 4), .20)), k.mul(k.img(gr("Metal063"), k.map(p, 1.6), True), .35))
    out(k, bsdf(k, c, k.lerp(a, k.lerp(sm, rough, min(1, rough + .34)), .84), 0, k.bump(h, .95, .0028), coat=k.mul(beads, .8), coat_r=.05, coat_n=k.bump(beads, .9, .0022)))
    return m


def emit(name, color, strength, tex_name=None, falloff=False):
    m, k = new(name)
    c = k.img(tex(tex_name), k.uv()) if tex_name else color
    if tex_name and color is not None:                        # the picture seen by the colour of its lamp
        c = k.tint(c, color)
    out(k, k.n("ShaderNodeEmission", {"Color": c, "Strength": strength}))
    return m


def sign_lit(name, s, strength, tint=(1, .90, .72)):
    """Backlit acrylic: warm transmission through the painted face + gloss."""
    m, k = new(name)
    im = tex("sign_" + s)
    im.alpha_mode = "CHANNEL_PACKED"
    c = k.img(im, k.uv())
    p = k.obj()
    u, v, _ = k.xyz(k.uv())
    old = s in CANYON or s == "clock_l"
    age = AGE.get(s, 1.0)                                     # how much of the street's weather has reached it
    by = (lambda f: f) if age == 1.0 else (lambda f: k.mul(f, age))
    drip = k.mul(k.step(k.noise(k.map(p, (16, 1.1, 1)), 1.0, 5, .62), .56, .74), k.step(k.noise(p, 1.6, 3), .38, .60))      # rust runs off the frame
    c = k.mix(k.mul(drip, .72), c, k.tint(c, (.40, .20, .075)))
    c = k.mix(k.mul(k.step(k.noise(p, 3.2, 6, .66), .50, .80), .45), c, k.tint(c, (.70, .55, .32)))
    if s == "menu":
        c = k.mix(.82, c, k.img(im, k.uv()))                 # wiped down every night: only a breath of the stains above
    lamp = 1.0
    if old:                                                   # tin box: rust curtain off the top rail, soot in the corners, tired tubes
        fl = k.step(k.add(k.mul(k.noise(p, 24, 8, .74), .7), k.mul(k.noise(k.map(p, (1, .35, 1)), 7, 6, .7), .3)), .575, .600)
        c = k.mix(by(k.mul(fl, .80)), c, (.60, .55, .44))         # vinyl lettering lifting off in flakes, acrylic showing through
        run = k.mul(k.step(k.noise(k.map(p, (34, .8, 1)), 1.0, 6, .66), .47, .66), k.step(k.add(v, k.mul(k.noise(k.map(p, (22, .3, 1)), 1.0, 3), .75)), .92, 1.30))
        c = k.mix(by(k.mul(run, .88)), c, (.110, .042, .012))
        px = k.xyz(p)[0]
        cell = k.m("FLOOR", k.mul(px, 21.0)); fr_ = k.sub(k.m("FRACT", k.mul(px, 21.0)), .5)
        rnd = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(cell, 2.3, 0)}, noise_dimensions="3D").outputs[1])
        reach = k.add(.98, k.mul(k.pow(rnd[0], 2.2), -.62))      # each weep has its own length, thins as it goes and ends in a bead
        body_ = k.mul(k.step(v, reach, k.add(reach, .10)), k.step(k.m("ABSOLUTE", k.add(fr_, k.mul(k.sub(k.noise(k.map(p, (3, 7, 1)), 1.0, 3), .5), .55))), k.lerp(k.step(v, reach, 1.0), .10, .34), .04))
        c = k.mix(by(k.mul(k.mul(body_, k.step(rnd[1], .28, .34)), .84)), c, (.085, .030, .0085))
        c = k.mix(by(k.mul(k.step(k.add(v, k.mul(k.noise(p, 3.1, 6, .7), .9)), .85, 1.55), .62)), c, k.tint(c, (.66, .44, .20)))      # nicotine and heat, worst under the lid
        film, beads = runs(k, k.map(k.comb(k.xyz(p)[0], k.xyz(p)[1], 0), 1.1), False)
        c = k.mix(by(k.mul(film, .42)), c, k.tint(c, (.42, .28, .15)))
        eu, ev = k.m("MINIMUM", u, k.sub(1.0, u)), k.m("MINIMUM", v, k.sub(1.0, v))
        black_, in_, way_ = SOOT.get(s, (1.0, 1.0, 0.0))
        rim_ = k.m("MINIMUM", k.mul(eu, 1.6), ev)
        if way_:                                              # one end, one corner has had more of it than the rest
            rim_ = k.add(rim_, k.mul(k.sub(k.noise(k.map(p, 1, (way_, .4 * way_, 0)), 1.9, 3, .55), .5), .16))
        edge = k.step(k.add(k.mul(rim_, 1 / in_), k.mul(k.noise(k.map(p, 1, (way_, 0, way_)) if way_ else p, 11, 8, .74), .12)), .165, .065)
        rt = k.tint(k.img(gr("rusty_metal_05", "Diffuse"), k.map(p, 1.3), True), (.42, .32, .24))
        c = k.mix(by(k.mul(edge, .86 * black_)), c, k.mix(k.step(k.noise(p, 21, 6, .7), .42, .60), k.tint(c, (.16, .10, .05)), rt))
        mould = k.step(k.noise(p, 15, 7, .72), .56, .69)
        c = k.mix(by(k.mul(mould, .46)), c, k.tint(c, (.36, .27, .16)))
        c = k.tint(c, k.mix(by(smears(k, k.map(p, .8))), (1.06, 1.06, 1.06), (.60, .55, .46)))
        x, y, _ = k.xyz(p)
        long_ = x if s in ("wingon_v", "bank_v", "siumei_v") else y
        tube = k.m("ABSOLUTE", k.sub(k.m("FRACT", k.add(k.mul(long_, 2.9), .5)), .5))      # the bright bar of each tube behind the acrylic
        lamp = k.mul(k.lerp(k.step(tube, .42, .02), .62, 1.30), k.lerp(k.step(k.noise(p, .85, 2), .38, .60), .48, 1.18))
        lamp = k.mul(lamp, k.lerp(k.step(k.m("MINIMUM", eu, ev), .0, .16 * in_), 1 - .58 * age * black_, 1.0))
        lamp = k.mul(lamp, k.lerp(edge, 1.0, 1 - .55 * age * black_))
    e = k.tint(c, tint)
    g = k.n("ShaderNodeEmission", {"Color": e, "Strength": k.mul(lamp, strength) if old else strength})
    dirt = smears(k, k.map(p, 1.1))
    drops = k.add(k.step(k.voro(p, 64), .30, .08), k.mul(k.noise(p, 24, 3), .6))
    b = bsdf(k, k.tint(c, (.55, .55, .55)), k.lerp(dirt, .28, .70), 0, k.bump(k.add(k.noise(p, 45, 6, .7), k.mul(dirt, .5)), .35, .002), coat=k.lerp(dirt, .9, .45), coat_r=k.lerp(dirt, .05, .085), coat_n=k.bump(drops, .7, .0020))      # dull with soot, but running wet all the same: the street's tubes still find a glint in the dirtiest of them
    out(k, k.n("ShaderNodeAddShader", {0: g, 1: b}))
    return m


# What floating letters do to the board behind them, in metres of the artwork: `face`, how far their faces stand off it, and `sink`, how much lower they hang than they are painted (core/kit.py FLOAT and SINK; modules/canopy.py GOURD,
# over the size of its letter); `eye`, where Shot 03 looks from, from the middle of the artwork (core/rig.py sign_key, pawn_key). `aura`: strength of the red they leak on to the enamel; `reach`: how far it gets, `bunch`: how much of it stays by
# the stroke (.5: all of it alike). The hero's is what it was in R22, a faint rim drawn in with the shorter throw, and its shadow is the one Cycles casts, on wet oxblood: nothing is painted there.
# `shade`: only for the gourd, too black for a cast shadow to show in its glow. `lift` and `lamp`: the backs of its letter and the lamp that rakes it; `hard`: how much of the glow is put out there, `soft`: how far the edge of that is blurred
FLOATS = {"seafood": dict(face=.115, sink=0.0, eye=(.736, -3.115, 10.177), aura=.48, reach=.061, bunch=.5, low=.350),
          "ngaap": dict(face=.059, sink=0.0, eye=(.600, -6.095, 9.802), aura=1.80, reach=.200, bunch=1.30, low=None, shade=dict(lift=.024, lamp=(-8.918, 7.047, 10.558), hard=.80, soft=.014))}


def letter_light(k, im, X, Y, w, h, q):
    """The red that closed floating letters leak on to the board under them at X, Y, metres from the middle of the artwork: 1 beside a stroke, dying out over q["reach"]. The stroke map ends at the rim, so it is blurred here: every sample
    of a pixel looks it up somewhere else, and it lies round the letters as one sees them from the kerb. With q["shade"] it is weaker where the letter stands between the board and its lamp, from its back up to its face."""
    def on(x, y):
        v = k.add(k.mul(k.add(y, q["sink"]), 1 / h), .5)
        a = k.step(k.img(im, k.comb(k.add(k.mul(x, 1 / w), .5), v, 0), alpha=True, ext="CLIP")[1], .0005, .0030)
        return k.mul(a, k.step(v, q["low"] - .005, q["low"] + .005)) if q["low"] else a      # not the green line under the red one
    to = lambda at, z: [k.add(k.mul(p, 1 - z / at[2]), t * z / at[2]) for p, t in ((X, at[0]), (Y, at[1]))]      # z over the board, on the way from here to there

    def near(at, z, r, bunch, salt):                          # there, but for a random step of up to r
        r_, a_, _ = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.map(k.pos(), salt)}, noise_dimensions="3D").outputs[1])
        r_, a_ = k.mul(k.pow(r_, bunch), r), k.mul(a_, 2 * math.pi)
        x, y = to(at, z)
        return on(k.add(x, k.mul(k.m("COSINE", a_), r_)), k.add(y, k.mul(k.m("SINE", a_), r_)))
    glow, s = near(q["eye"], q["face"], q["reach"], q["bunch"], 7919.0), q.get("shade")
    if s:
        dark = None
        for i in range(4):
            d = near(s["lamp"], s["lift"] + (q["face"] * 1.08 - s["lift"]) * i / 3, s["soft"], .5, 5381.0)
            dark = d if dark is None else k.m("MAXIMUM", dark, d)
        glow = k.mul(glow, k.sub(1.0, k.mul(dark, s["hard"])))
    return glow


def sign_board(name, s, glow=0.0, gc=(1, .03, .02), dry=.38, drops=.045, sub_green=False, floats=None):
    """Corroded enamel board behind neon: strokes are lit by their own tubes
    (alpha = stroke map), the dark steel field only by the street. `dry` is the shine of the enamel between the drops, `drops` what they catch of the tubes.
    `sub_green`: the English line is open green glass in front of the board (core/kit.py bent_letters). Nothing of it is painted: its half of the stroke map (core/art.py spill), never over .45, is the light it throws on the
    wet enamel behind it, under the same coat of water and the same drops as everywhere.
    The red line over it floats a hand off that board (core/kit.py FLOAT), and what is seen past it is enamel in its shadow: none of the paint the artwork has there, and no glow in the shape of the letters."""
    m, k = new(name)
    im = tex("sign_" + s)
    im.alpha_mode = "CHANNEL_PACKED"                          # alpha carries the stroke map, colour must survive where it is 0
    c, stroke = k.img(im, k.uv(), alpha=True)
    p = k.obj()
    q = k.comb(k.xyz(p)[0], k.xyz(p)[1], 0)
    cor = k.step(k.add(k.mul(k.noise(p, 4.5, 8, .72), .7), k.mul(lv(k, gr("Metal064", "Rough"), k.map(q, .8), 60, 210, False), .3)), .42, .60)
    lum = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
    if sub_green:
        ghost = k.mul(k.step(k.xyz(k.uv())[1], .31, .36), k.m("MAXIMUM", k.step(stroke, .0008, .0030), k.step(k.xyz(c)[0], .055, .085)))      # the red characters printed under the floating ones
        c = k.mix(ghost, c, k.tint(k.mix(k.noise(p, 7, 6, .68), (.74, .74, .74), (1.26, 1.26, 1.26)), (.0276, .0020, .0026)))      # the same oxblood as round them, on the average of the artwork
    film, beads = runs(k, k.map(q, .95), False)
    # enamel gone chalky over black steel, rust blooming through from the back and off every fixing
    scan = k.img(gr("rust_coarse_01", "Diffuse"), k.map(q, .55), False)
    dark = k.tint(k.img(gr("Metal063", "Diffuse"), k.map(q, .7), False), (.16, .115, .10))
    ux, uy, _ = k.xyz(k.uv())
    rim_ = k.m("MINIMUM", k.m("MINIMUM", ux, k.sub(1.0, ux)), k.mul(k.m("MINIMUM", uy, k.sub(1.0, uy)), .55))
    where = k.m("MAXIMUM", k.step(k.add(rim_, k.mul(k.sub(k.noise(p, 9, 6, .7), .5), .06)), .050, .012), k.mul(k.step(k.voro(k.map(q, 2.1), 1.0), .16, .05), .8))      # it rusts from the edges, the seams and round the fixings; the field keeps its colour
    cor = k.mul(cor, k.lerp(where, .10, 1.0))
    lo_, hi_ = (.62, 1.05) if sub_green else (.72, 1.22)
    field = k.tint(c, k.mix(k.noise(p, 5, 6, .68), (lo_,) * 3, (hi_,) * 3))      # vitreous enamel, the colour it was fired. The hero's lies under a lamp of its own: a shade deeper
    if sub_green:                                             # the hero's oxblood has gone nearly black with age: a night board, and what red there is belongs to the letters
        field = k.tint(field, (.58, 1.65, 1.35))
    field = k.mix(k.mul(cor, .78), field, k.tint(scan, (.135, .080, .060)))
    field = k.mix(k.mul(film, .34), field, k.tint(c, (.30, .28, .26)))
    text = k.step(lum, .22, .40)
    chip = k.step(k.noise(p, 26, 8, .74), .600, .625)
    paint = k.mix(k.mul(chip, .85), k.tint(c, k.mix(smears(k, k.map(q, 1.3), False), (1, 1, 1), (.62, .56, .48))), (.05, .028, .018))
    paint = k.mix(k.mul(film, .45), paint, k.tint(c, (.42, .34, .27)))      # where the leaks run the letters are as wet and as dirty as the board
    # rain standing on the face: columns of beads 1-2 cm across, bright where the tubes hit them
    big = k.mul(k.step(k.voro(k.map(q, (46, 58, 1)), 1.0, rand=.85), .34, .12), k.step(k.noise(k.map(q, (9, 2.2, 1)), 1.0, 5), .34, .56))
    small = k.step(k.voro(k.map(q, (105, 120, 1)), 1.0), .32, .10)
    wet = k.m("MAXIMUM", k.m("MAXIMUM", big, k.mul(small, .7)), beads)
    h = k.add(k.add(k.mul(k.noise(p, 60, 6, .75), .5), k.mul(cor, .7)), k.mul(k.img(gr("rust_coarse_01"), k.map(q, .55), False), .8))
    ink, ink_e, base_n = k.tint(paint, (1, .80, .56)), k.mul(text, k.lerp(film, .52, .34)), k.bump(h, .9, .0045)
    if sub_green:
        cjk = k.step(uy, .31, .36)                            # the empty enamel between the two lines: red light above it, green below
        low = k.sub(1.0, cjk)
    b = bsdf(k, k.mix(text, field, paint), k.lerp(cor, .44 if sub_green else .30, .74), 0, base_n, spec=0 if sub_green else None, coat=k.lerp(wet, dry, 1.0), coat_r=k.lerp(wet, .22, .030), coat_n=k.bump(k.add(k.mul(wet, 1.0), k.mul(h, .18)), 1.0, .0060), emit=ink, estr=ink_e)      # the lettering glows under the water, not in front of it
    gx, gy, _ = k.xyz(q)
    cx = k.add(k.mul(gx, 15.0), k.mul(k.sub(k.noise(k.map(q, (2.2, 3.1, 1)), 1.0, 3), .5), .9)); cid = k.m("FLOOR", cx)
    r1 = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(cid, 3.7, 0)}, noise_dimensions="3D").outputs[1])
    cy = k.add(k.mul(gy, 17.0), k.mul(r1[0], 9.0)); r2 = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(cid, k.m("FLOOR", cy), 1)}, noise_dimensions="3D").outputs[1])
    dx = k.mul(k.sub(k.m("FRACT", cx), k.add(.36, k.mul(r1[1], .28))), 6.7); dy = k.mul(k.sub(k.m("FRACT", cy), k.add(.20, k.mul(r2[1], .35))), 5.0)      # cm from the drop
    dot = k.mul(k.step(k.m("SQRT", k.add(k.mul(dx, dx), k.mul(k.mul(dy, dy), .55))), k.add(.46, k.mul(r2[0], .72)), k.add(.16, k.mul(r2[0], .40))), k.step(r2[2], .30, .32))
    chain = k.m("MAXIMUM", dot, k.mul(k.mul(k.step(k.m("ABSOLUTE", dx), .42, .12), k.step(k.noise(k.map(q, (15, 1.6, 1)), 1.0, 3), .40, .56)), .42))
    if not sub_green:                                         # floating letters are shut behind: theirs would be a glow without a lamp
        halo = k.mul(k.mul(stroke, k.sub(1.0, k.mul(text, .8))), k.mul(k.add(k.lerp(wet, .02, .16), k.mul(chain, .25)), k.lerp(cor, 1.0, .36)))      # tube light on the board, caught by every drop
    if sub_green:                                             # with no glow behind them the drops are all there is to see: they gather in drifts and leave places bare
        chain = k.mul(chain, k.step(k.noise(k.map(q, (6.5, 2.6, 1)), 1.0, 4, .6), .36, .60, .12, 1.0))
    caught = k.mul(k.mul(k.m("MAXIMUM", chain, k.mul(small, .5)), k.sub(1.0, k.mul(text, .4))), glow * drops)      # drops out on the dark enamel pick the tubes up too, in the shadow of a floating letter as well
    hue, lit_ = k.mix(text, k.mix(.5, gc, (1, .13, .030)), (1, .62, .34)), caught if sub_green else k.add(k.mul(halo, glow), caught)
    if sub_green:
        spill = k.mul(k.mul(k.step(stroke, .03, .45), low), k.sub(1.0, k.mul(text, .85)))      # green light lying on the enamel behind the open glass, caught by whatever rain stands in it
        hue, lit_ = k.mix(low, hue, (.015, 1.0, .11)), k.add(lit_, k.mul(spill, k.mul(k.add(k.lerp(wet, .05, .30), k.mul(chain, .35)), k.lerp(cor, 1.0, .45))))
    s_ = k.n("ShaderNodeAddShader", {0: b, 1: k.n("ShaderNodeEmission", {"Color": hue, "Strength": lit_})})
    if floats:                                                # what little light the closed letters still leak on to the enamel, dying out two fingers from their edge
        leak_ = letter_light(k, im, k.xyz(p)[0], k.xyz(p)[1], SIGNS[s]["w"], SIGNS[s]["h"], floats)
        s_ = k.n("ShaderNodeAddShader", {0: s_, 1: k.n("ShaderNodeEmission", {"Color": (1, .035, .014), "Strength": k.mul(k.mul(leak_, k.lerp(wet, .8, 1.6)), floats["aura"])})})
    out(k, s_)
    return m


def gourd_enamel(name="gourd_enamel", q=None):
    """The board of the pawnbroker's gourd under the coin of Shot 03 (modules/canopy.py GOURD): enamel gone nearly black, wet all over, and on it the red of its floating letter with the soft shadow that letter throws."""
    q = q or FLOATS["ngaap"]
    m, k = new(name)
    im = tex("sign_ngaap"); im.alpha_mode = "CHANNEL_PACKED"
    p = k.obj(); x, y, _ = k.xyz(p)
    size = .96 * .86                                          # of the letter against its artwork, and .03 * .86 is how far it hangs under the middle
    X, Y = k.mul(x, 1 / size), k.mul(k.add(y, .03 * .86), 1 / size)
    glow_ = letter_light(k, im, X, Y, SIGNS["ngaap"]["w"], SIGNS["ngaap"]["h"], q)
    v = k.comb(x, y, 0)
    film, beads = runs(k, k.map(v, .95), False)
    small = k.step(k.voro(k.map(v, (105, 120, 1)), 1.0), .32, .10)
    trail_ = k.mul(k.step(k.voro(k.map(v, (62, 9.5, 1)), 1.0), .30, .10), k.step(k.noise(k.map(v, (11, 3.0, 1)), 1.0, 4), .42, .58))      # and every so often one has let go and drawn its tail down the enamel, a finger long
    wet = k.m("MAXIMUM", k.m("MAXIMUM", k.mul(small, .7), beads), k.mul(trail_, .85))
    c = k.mix(k.step(k.noise(p, 7, 6, .66), .34, .70), (.0020, .0009, .0011), (.0064, .0019, .0021))
    c = k.mix(k.mul(k.step(k.noise(p, 21, 7, .74), .60, .66), .6), c, (.016, .007, .004))      # a little rust, blooming through
    h = k.add(k.mul(k.noise(p, 60, 6, .75), .5), k.mul(film, .4))
    b = bsdf(k, c, .42, 0, k.bump(h, .9, .0035), spec=.05, coat=k.lerp(wet, .10, 1.0), coat_r=k.lerp(wet, .22, .030), coat_n=k.bump(k.add(wet, k.mul(h, .18)), 1.0, .0050))
    lit_ = k.mul(glow_, k.mul(k.lerp(wet, .44, 1.5), q["aura"]))
    out(k, k.n("ShaderNodeAddShader", {0: b, 1: k.n("ShaderNodeEmission", {"Color": (1, .035, .014), "Strength": lit_})}))
    return m


def decal(name, s, rough=.35, estr=0.0, tint=(1, 1, 1), metal=0.0, has_alpha=True):
    m, k = new(name)
    c, a = k.img(tex("sign_" + s), k.uv(), alpha=True, ext="CLIP")
    out(k, bsdf(k, k.tint(c, tint), rough, metal, None, emit=c if estr else None, estr=estr, alpha=a if has_alpha else None))
    return m


def door_paint(name, color, xs, zs, chips=.628, head=1.0, packed=.50, crisp=.0026, edge_wear=.0, brush=(.62, 1.32), soil=(.42, .45), primer=0.0, clump=0.0, arris=0.0, low=0.0, grain=0.0):
    """Bottle-green oil paint letting go of old boards. Where it goes is read from a scan of weathered,
    flaking paint, helped along near the joinery lines xs/zs and the kick zone; under it, grey primer and planks.
    `head` is what is left of the colour on the top rail, over z 2.06, where soot has gathered and no hand ever wiped. `brush`: how dark the furrows and how light the ridges
    of the brushwork stand on the panels; `soil`: how much of the paint lies under smears and under rain marks; `primer`: how much further than the wood the pale undercoat shows round a chip, whose broken lip then catches the lamp. `clump`: how
    far the wear of the kick zone and of the mouldings is gathered into a few places, with quiet paint between them. `arris`: how far the crown and the outer fillet of the mouldings, where they look up at the hall lamps, are rubbed
    smooth by sleeves and dusters: two unbroken bright lines round the panel. Only what stands over 32.5 mm off the middle of the leaf and faces upwards, so no flat of the leaf has any of it. `low`: how far the wear has sunk down the leaf: nobody
    reaches the top rail, where the paint is whole, and everybody kicks the mouldings of the lower panel, where it hangs in rags. `grain`: how strongly the hand of the painter stands in the paint, upright strokes a finger and a few bristles wide."""
    m, k = new(name)
    p = k.obj()
    x, y, z = k.xyz(p)
    d = None
    for v, ls in ((x, xs), (z, zs)):
        for q in ls:
            e = k.m("ABSOLUTE", k.sub(v, q))
            d = e if d is None else k.m("MINIMUM", d, e)
    R = (0, 1.5707963, 0)                                     # flakes run with the boards: upright
    vp = k.map(p, .72, (.21, .43, .37), R)
    sc, sh = k.img(hd("wood_peeling_paint_weathered", "Diffuse"), vp, True), k.img(hd("wood_peeling_paint_weathered"), vp, True)
    sr, _, sb = k.xyz(sc)                                     # exposed wood is redder than the blue paint of the scan
    flake = k.step(k.sub(sr, sb), -.004, .050)
    vw = k.map(p, .55, (.1, .2, .15))
    wood, wh = k.img(gr("worn_planks", "Diffuse"), vw, True), k.img(gr("worn_planks"), vw, True)
    n1, n2 = k.noise(p, 5.5, 8, .72, .35), k.noise(k.map(p, 1, (3, 1, 7)), 33, 6, .7)
    t = k.add(k.add(k.mul(n1, .56), k.mul(n2, .36)), k.mul(flake, .08))
    t = k.add(t, k.mul(k.step(d, .055, .0), k.lerp(k.step(k.noise(p, 2.4, 5, .66), .38, .60), .050, .110)))
    if clump:                                                 # down the two sides of the sunk panel nothing ever rubs: the paint has let go in lengths of a hand or two, and between them it is whole
        shut_ = k.mul(k.step(k.m("MINIMUM", k.m("ABSOLUTE", k.sub(x, xs[1])), k.m("ABSOLUTE", k.sub(x, xs[-2]))), .062, .034), k.mul(k.step(z, zs[1] + .030, zs[1] + .100), k.step(z, zs[2] - .030, zs[2] - .100)))
        t = k.sub(t, k.mul(k.mul(shut_, k.step(k.noise(k.comb(k.mul(x, 1.7), .4, z), 5.4, 3, .60, .2), .575, .475)), .062))
    dx_ = dz_ = None
    for q in xs:
        e = k.m("ABSOLUTE", k.sub(x, q)); dx_ = e if dx_ is None else k.m("MINIMUM", dx_, e)
    for q in zs:
        e = k.m("ABSOLUTE", k.sub(z, q)); dz_ = e if dz_ is None else k.m("MINIMUM", dz_, e)
    t = k.add(t, k.mul(k.mul(k.step(dx_, .095, .0), k.step(dz_, .095, .0)), k.mul(.085, k.lerp(k.step(z, 1.55, 1.75), k.lerp(k.step(k.noise(k.map(p, 1, (4.1, 0, 2.3)), 2.3, 3, .55), .40, .60), .40, 1.50), k.lerp(k.step(x, .48, .56), k.lerp(k.step(x, .045, .080), 1.25, .25), k.lerp(k.step(x, .950, .985), .90, .05)))) if clump else .085))      # knocked corners: but never all of them, nor as hard
    ragged_ = k.mul(k.sub(k.noise(p, 7.5, 5, .68), .5), .30)
    kick = k.step(k.add(z, ragged_), .35, .07)                # shoes, trolleys, a wet mop: nothing above the shin
    spot_ = 1.0
    if clump:                                                 # shoes and the mop find the same few places every time; what lies between them has lost its shine and hardly any paint
        spot_ = k.lerp(k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, .8), (.13, 0, .31)), 4.6, 4, .60), .72), k.mul(k.noise(p, 14, 4, .66, .3), .28)), .475, .575), 1.0 - clump, 1.0)
        kick = k.mul(kick, spot_)
    t = k.add(t, k.mul(kick, .118))
    if low:
        reach_ = k.step(k.add(z, k.mul(ragged_, .35)), 1.62, 2.02)      # over the lock the knocks get fewer, over the pane there are none
        sunk_ = k.mul(k.step(d, .046, .010), k.mul(k.mul(k.step(z, zs[1] - .060, zs[1] - .015), k.step(z, zs[2] + .060, zs[2] + .015)), k.step(k.noise(p, 6.2, 4, .62, .35), .34, .54)))
        t = k.add(k.sub(t, k.mul(reach_, .110 * low)), k.mul(sunk_, .046 * low))
    hand = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.add(z, k.mul(ragged_, .5)), 1.06)), .30, .07), k.step(k.add(x, k.mul(ragged_, .3)), xs[-1] - .24, xs[-1] - .05)) if xs[-1] > .5 else 0.0      # and where forty years of hands have pushed it, round the lock
    t = k.add(t, k.mul(hand, .042))
    worn_ = k.m("MAXIMUM", k.m("MAXIMUM", kick, k.mul(k.step(d, .050, .006), .55)), k.mul(hand, .60))      # flecks keep to the places that get knocked; the open boards carry a thin scatter of them
    up_ = k.comb(k.add(x, k.mul(k.sub(k.noise(p, 60, 3), .5), .016)), k.add(k.mul(z, .42), k.mul(k.sub(k.noise(p, 47, 3), .5), .014)), 0)      # upright like the grain, none of them round
    if clump:                                                 # along the kick rail shoes and buckets strike from in front, and what they knock off is broad and ragged, longer than it is high: no fringe of upright slivers there
        low_ = k.step(k.add(z, k.mul(k.sub(k.noise(p, 9, 3, .6), .5), .05)), .285, .235)
        up_ = k.n("ShaderNodeMix", {0: low_, 4: up_, 5: k.comb(k.add(k.mul(x, .50), k.mul(k.sub(k.noise(p, 31, 4, .7), .5), .040)), k.add(k.mul(z, .82), k.mul(k.sub(k.noise(p, 27, 4, .7, .4), .5), .040)), 0)}, data_type="VECTOR").outputs[1]
    fleck = None
    for sc_, r0, r1, few, many in ((45, .30, .20, .955, .80), (120, .33, .22, .965, .78)):
        cc_ = k.xyz(voro2(k, up_, sc_, "Color"))
        q = k.mul(k.mul(k.step(voro2(k, up_, sc_), r0, r1), k.m("GREATER_THAN", cc_[0], k.lerp(worn_, few, many))), k.lerp(cc_[1], chips + .016, chips + .070))
        fleck = q if fleck is None else k.m("MAXIMUM", fleck, q)
    t = k.m("MAXIMUM", t, k.mul(fleck, k.mul(k.step(k.noise(p, 3.4, 5, .66), .40, .50), k.lerp(low_, 1.0, k.step(k.noise(k.map(p, (1, 1, .4), (.7, 0, .2)), 5.2, 4, .6), .50, .58)) if clump else 1.0)))
    if low:
        t = k.sub(t, k.mul(reach_, .060 * low))               # nor any fleck
    if clump:                                                 # the bead under the pane is young paint, and no foot ever reached it
        t = k.sub(t, k.mul(k.mul(k.step(k.m("ABSOLUTE", y), .0215, .0245), k.step(k.m("ABSOLUTE", k.sub(z, 1.165)), .075, .045)), .060))
    crown_ = k.step(k.noise(p, 23, 5, .70), .34, .54)
    if clump:
        crown_ = k.mul(crown_, k.step(k.add(k.mul(k.noise(p, 8.5, 4, .62, .2), .7), k.mul(k.noise(p, 27, 4, .68), .3)), .520, .575))      # rubbed in short uneven lengths, not in a line round the panel
    rubbed = k.add(t, k.mul(k.mul(k.step(k.m("ABSOLUTE", y), .0275, .0335), crown_), k.mul(k.sub(1.0, reach_), edge_wear * .25) if low else edge_wear * .25)) if edge_wear else t      # `edge_wear`: how far the crowns of the mouldings, all that stands prouder than 27 mm off the middle of the leaf, are rubbed through: to the pale primer and no deeper. Read off the height and not off `Pointiness`, which on a skin diced this fine is noise
    line_ = k.mul(k.mul(k.step(k.m("ABSOLUTE", y), .0320, .0328), k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .12, .42)), k.mul(k.mul(k.step(z, 1.05, 1.00), arris), k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, .9), (.3, 0, .8)), 7.0, 3, .58, .3), .74), k.mul(k.noise(p, 31, 4, .66), .26)), .40, .56, .30, 1.0))) if arris else 0.0      # the strips are 1 to 7 mm wide, under a pixel to two at f420: it has to be the whole strip or nothing is seen
    if arris:
        rubbed = k.add(rubbed, k.mul(line_, k.lerp(k.step(k.noise(p, 13, 4, .62, .3), .40, .62), 0.072, 0.144)))
    a = k.step(rubbed, chips, chips + .012)                   # top coat gone
    b = k.step(t, chips + .040 + primer, chips + .056 + primer)      # primer gone too
    sm = smears(k, k.map(p, 1.1))
    film, _ = runs(k, k.map(p, 1.2))
    lum = k.noise(p, 2.6, 7, .68)
    pc = k.mix(lum, tuple(q * .50 for q in color), tuple(q * 1.55 for q in color))
    pc = k.tint(pc, k.mix(sh, (brush[0],) * 3, (brush[1],) * 3))                 # brush marks and crazing carry the light
    if grain:
        hand_ = k.add(k.mul(k.noise(k.map(p, (1, 1, .16)), 46, 4, .66, .25), .52), k.mul(k.noise(k.map(p, (1, 1, .10), (.3, 0, .7)), 128, 4, .70), .48))
        pc = k.tint(pc, k.mix(k.step(hand_, .36, .64), (1 - .42 * grain,) * 3, (1 + .52 * grain,) * 3))
    pc = k.mix(k.mul(sm, soil[0]), pc, (.040, .036, .024)); pc = k.mix(k.mul(film, soil[1]), pc, (.030, .021, .012))
    pc = k.mix(k.mul(k.step(d, .020, .0), packed), pc, tuple(q * .26 for q in color))      # dirt packed in the mouldings
    pc = k.mix(k.mul(hand, .42), pc, tuple(q * .34 + .004 for q in color))      # skin grease
    if head < 1:
        pc = k.tint(pc, k.mix(k.step(z, 2.00, 2.06), (1, 1, 1), (head,) * 3))
    c = k.mix(b, k.mix(a, pc, k.mix(k.noise(p, 40, 5), (.550, .490, .365), (.450, .385, .270)) if primer else k.mix(k.noise(p, 40, 5), (.520, .445, .310), (.300, .235, .150))), k.tint(wood, (1.25, 1.02, .74)))
    h = k.add(k.add(k.mul(k.sub(1.0, a), 1.2), k.mul(sh, .7)), k.add(k.mul(k.mul(wh, b), .8), k.mul(k.noise(p, 95, 5, .7), .18)))
    glaze, gr_ = k.mul(k.sub(1.0, a), k.lerp(sm, .52, .10)), k.lerp(hand, .17, .11)
    if primer:                                                # the lip of a chip: a millimetre of thick old enamel, broken clean, which no smear has dulled
        lip_ = k.mul(k.step(rubbed, chips - .020, chips - .003), k.sub(1.0, a))
        glaze, gr_ = k.lerp(lip_, glaze, 1.0), k.lerp(lip_, gr_, .07)
    if arris:
        glaze, gr_ = k.lerp(line_, glaze, 0.95), k.lerp(line_, gr_, .15)
    out(k, bsdf(k, c, k.lerp(a, k.lerp(sm, .34, .70), .86), 0, k.bump(h, 1.0, crisp), coat=glaze, coat_r=gr_, coat_n=k.bump(k.add(k.mul(sh, 1.0), k.mul(k.noise(p, 26, 5, .7), .7)), .8, .0022)), disp=bounded(k, h, .25, 2.0, .00022))      # the paint film really stands proud of the bare wood
    return m


def poncho(name, color, clear=.25, transl=.35, film=0.0, frost=0.0, hood=0.0):
    """Thin wet PVC rain cape: long soft pleats from the shoulder to the hem with a crisp light along each, water running
    down them in threads, fine drops between; the lamps behind it glow through. `film` (0..1): how much it is seen for what it is, a sheet of wet plastic a tenth of a millimetre thick: the light of the stall comes through it cool and not brown,
    what runs down it gathers in fewer, fatter beads and tracks, and every crease it was packed with keeps a hard thin light. `frost` (0..1): how milky the sheet is. Embossed film scatters what it mirrors, so the long bars of light down its folds go wide and dim,
    the rivulets break up into short ones, and what stays sharp and small is the rain standing on it. `hood`: how much of the hair one sees through the hood, which is otherwise closed."""
    m, k = new(name)
    p, by, fz_, dz_ = k.obj(), lambda a, b: a + (b - a) * film, lambda a, b: a + (b - a) * frost, lambda a, b: a + (b - a) * frost * .12      # dz_: the rain that stands on it is as coarse on a milky sheet as on a clear one. Drawn finer it falls between the pixels six metres off, and the sheet is waxed cloth
    ridge = lambda v, sc, d=2: k.sub(1.0, k.mul(k.m("ABSOLUTE", k.sub(k.noise(v, sc, d, .5, .5), .5)), 2.0))
    pleat = k.pow(ridge(k.map(p, (1, 1, .075)), 6.5, 1), 3)
    crease = k.pow(ridge(k.map(p, (1, 1, .30)), 17, 2), 6)   # the sheet remembers how it was packed
    sheet = k.bump(k.add(k.add(k.mul(pleat, .19), k.add(k.mul(crease, by(.26, .34)), k.mul(k.noise(k.map(p, (1, 1, .16)), 44, 2, .5), .13))), k.mul(k.pow(k.voro(k.map(p, (1, 1, .42)), 8.5, feature="SMOOTH_F1"), 1.4), .8)), k.lerp(k.mul(k.m("GREATER_THAN", k.xyz(k.uv())[0], 8.0), k.step(k.xyz(p)[2], 1.22, 1.30)), 1.0, .35), .0075)      # the folds themselves are cloth now (core/cloth.py); this is only what the film adds, and any more of `pleat` draws foil stripes from the shoulder to the hem
    pick = lambda v, sc, q: k.m("GREATER_THAN", k.xyz(k.voro(v, sc, "Color"))[1], q)
    lv_, t_ = k.map(p, (1, 1, by(.055, .070))), by(58, 37)
    thread = k.mul(k.mul(k.step(k.voro(lv_, t_), by(.17, .145), by(.07, .055)), pick(lv_, t_, fz_(by(.50, .60), .70))), k.step(k.noise(k.map(p, (1, 1, fz_(.35, .85))), fz_(9, 13), 4), fz_(.40, .46), fz_(.58, .60)))      # rivulets, 10-20 cm long
    fine = k.m("MAXIMUM", k.mul(k.mul(k.step(k.voro(p, dz_(by(150, 112), 205)), .31, .14), pick(p, dz_(by(150, 112), 205), fz_(by(.22, .40), .22))), k.step(k.noise(p, 6, 4), .28, .48)), k.mul(k.step(k.voro(p, dz_(by(84, 61), 118)), fz_(.25, .30), fz_(.13, .17)), pick(p, dz_(by(84, 61), 118), fz_(by(.38, .55), .10))))
    lined = k.m("GREATER_THAN", k.xyz(k.uv())[0], 8.0)       # hoods are lined (modules/people.py hood)
    soft = k.mul(lined, k.step(k.xyz(p)[2], 1.22, 1.30))     # of what is lined, the hood and the collar: not the welded laps and the hem, which wear the same mark
    inner = k.m("MAXIMUM", k.m("GREATER_THAN", k.xyz(k.uv())[0], 11.0), k.mul(soft, k.n("ShaderNodeNewGeometry").outputs["Backfacing"]))      # what one sees of a hood from within, thrown back (modules/people.py thrown_back) or round a face: a damp dark lining. Under warm lamps anything paler and smoother than that is taken for a bare shoulder
    wet = k.mul(k.m("MAXIMUM", thread, k.mul(fine, .7)), k.lerp(soft, 1.0, .30))
    wetn = k.bump(wet, 1.0, .0030, sheet)
    c = k.mix(k.noise(p, 4, 3, .5, .7), tuple(x * .82 for x in color), tuple(min(1, x * 1.18) for x in color))
    c = k.tint(c, k.mix(pleat, (.92, .92, .92), (1.12, 1.12, 1.12)))
    c = k.mix(k.m("MAXIMUM", k.mul(thread, by(.18, .05)), k.mul(fine, by(.36, .22))), c, (.70, .69, .66))
    tl = tuple(min(1, x * 2.6 + q) for x, q in zip(color, (by(.105, .160), by(.086, .170), by(.062, .180))))      # a sheet this thin is never quite black against a lamp: it glows a little, and warm
    tr = k.n("ShaderNodeBsdfTransparent", {"Color": tuple(by(.62, .76) + by(.36, .24) * min(1, x * 2.2) for x in color) + (1,)})
    transl, clear = k.lerp(inner, k.lerp(lined, min(1.0, transl * 1.22), transl * .22), transl * .05), k.lerp(lined, clear, k.mul(k.sub(1.0, inner), hood))
    under = k.n("ShaderNodeMixShader", {0: transl, 1: k.n("ShaderNodeBsdfDiffuse", {"Color": k.tint(c, k.mix(inner, k.mix(lined, (1, 1, 1), (.62, .62, .62)), (.270, .302, .348))), "Normal": sheet}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (*tl, 1), "Normal": sheet})})
    see = k.mul(k.m("MAXIMUM", k.sub(1.0, k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.50, "Normal": sheet}).outputs[0], 2.2)), .0), k.mul(k.sub(1.0, k.mul(pleat, .5)), clear))
    body = k.n("ShaderNodeMixShader", {0: see, 1: under, 2: tr})
    gloss = k.n("ShaderNodeBsdfAnisotropic", {"Color": k.mix(inner, (1, 1, 1), (.66, .74, .86)), "Roughness": k.m("MAXIMUM", k.lerp(wet, k.lerp(k.noise(p, 5, 3), fz_(by(.105, .085), .165), fz_(by(.175, .150), .260)), fz_(.018, .070)), k.m("MAXIMUM", k.mul(k.step(k.xyz(p)[2], 1.33, 1.39), .19), k.mul(soft, k.lerp(inner, .30, .40)))), "Normal": wetn})      # collar and thrown-back hood are duller: they roll, and polished they are crumpled foil
    turn_ = k.mul(k.step(k.n("ShaderNodeLayerWeight", {"Blend": .5, "Normal": sheet}).outputs["Facing"], .42, .96), k.mul(k.sub(1.0, lined), k.step(k.xyz(p)[2], 1.36, 1.28)))      # the flank of a fold, where the sheet turns away from the eye: under the collar only, and never on what is lined
    fr = k.m("ADD", k.m("ADD", k.m("MINIMUM", k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.52, "Normal": wetn}).outputs[0], 1.05), k.lerp(inner, 1.0, .055)), k.mul(wet, k.lerp(soft, fz_(by(.27, .42), .46), k.lerp(inner, .12, .07)))), k.add(k.mul(turn_, fz_(.25, .11)), k.mul(k.mul(crease, k.sub(1.0, lined)), fz_(by(0.0, .06), .04))), clamp=True)      # the sheet itself only shines, most of all along the flanks of its folds; the hard lights belong to the drops and threads on it
    out(k, k.n("ShaderNodeMixShader", {0: fr, 1: body, 2: gloss}))
    return m


def canvas(name, lo, hi):
    """Proofed cotton: a matt weave gone dark where the rain has got in, beading where it has not, a dull shine on wet shoulders. Nothing shows through it."""
    m, k = new(name)
    p, uv = k.obj(), k.uv()
    v = k.map(p, 3.4)
    we = lv(k, gr("rough_linen"), v, 60, 190)
    c = k.tint(k.mix(we, lo, hi), k.mix(k.noise(p, 4.5, 6, .66), (.66, .66, .66), (1.24, 1.24, 1.24)))
    z = k.xyz(p)[2]
    up = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["Normal"])[2], .05, .60)
    run = k.step(k.noise(k.map(p, (1, 1, .09)), 15, 5, .62), .50, .66)
    wt = k.m("MAXIMUM", up, k.m("MAXIMUM", k.mul(run, .8), k.step(k.add(z, k.mul(k.noise(p, 8, 5, .7), .22)), .74, .58)))
    c = k.mix(k.mul(wt, .62), c, k.tint(c, (.34, .34, .35)))
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    c = k.mix(k.mul(k.step(pt, .51, .57), .4), c, k.tint(c, (1.9, 1.85, 1.75)))
    pick = lambda sc, q: k.m("GREATER_THAN", k.xyz(k.voro(p, sc, "Color"))[1], q)
    bd = k.mul(k.m("MAXIMUM", k.mul(k.step(k.voro(p, 140), .30, .14), pick(140, .38)), k.mul(k.step(k.voro(p, 78), .25, .13), pick(78, .54))), k.step(k.noise(p, 6, 4), .40, .56))
    gn = k.nmap(k.img(garment("male_casualsuit05", "normal"), uv), 1.3)
    h = k.add(k.add(k.mul(k.img(gr("rough_linen"), v, True), .8), k.mul(k.noise(k.map(p, (1, 1, .4)), 9, 5, .6, .8), 2.6)), k.mul(k.noise(p, 34, 4, .6), 1.15))
    n = k.bump(h, 1.0, .0026, gn)
    out(k, bsdf(k, c, k.lerp(wt, .88, .60), 0, n, sheen=.05, coat=k.m("MAXIMUM", k.mul(wt, .30), bd), coat_r=k.lerp(bd, .30, .04), coat_n=k.bump(bd, 1.0, .0030, n)))


def glass(name, tint=(.9, .95, .93), rough=.02, drops=0.0, opacity=.10, refl=1.0):
    """Architectural/car glazing: fresnel gloss over tinted transparency."""
    m, k = new(name)
    p = k.obj()
    n = None
    if drops:
        d1 = k.step(k.voro(p, 62), .42, .12)
        d2 = k.step(k.voro(k.map(p, 1, (4, 2, 9)), 140), .36, .10)
        gate = k.step(k.noise(p, 11, 3), .42, .60)
        h = k.add(k.mul(d1, gate), k.mul(d2, .5))
        n = k.bump(h, drops, .0025)
    fr = k.n("ShaderNodeFresnel", {"IOR": 1.5, **({"Normal": n} if n is not None else {})}).outputs[0]
    g = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": rough, **({"Normal": n} if n is not None else {})})
    t = k.n("ShaderNodeBsdfTransparent", {"Color": tint})
    base = t
    if opacity:
        df = k.n("ShaderNodeBsdfDiffuse", {"Color": (.30, .28, .25, 1)})
        f = opacity if not drops else k.add(opacity, k.mul(h, .10))
        base = k.n("ShaderNodeMixShader", {0: f, 1: t, 2: df})
    ent = k.sub(1.0, k.n("ShaderNodeNewGeometry").outputs["Backfacing"])  # thin-pane: no internal reflection
    out(k, k.n("ShaderNodeMixShader", {0: k.m("ADD", k.mul(k.mul(fr, ent), refl), .01, clamp=True), 1: base, 2: g}))
    return m




def build_ground():
    # ---- asphalt: scanned gravel in black bitumen, really displaced; a thin draining film over it, and pools that are their own surface ------
    m, k = new("asphalt")
    p = k.pos()
    x, y, z = k.xyz(p)
    deep = k.n("ShaderNodeAttribute", attribute_name="deep").outputs["Fac"]      # metres of standing water above this point (core/world.py pool)
    cl = closeup(k)
    far_shore = k.mul(k.sub(1.0, cl), k.mul(k.sub(k.noise(p, 28, 3, .6), .5), .45))      # from further off the shoreline breaks into hand-wide fingers
    soak = k.step(k.add(k.add(k.n("ShaderNodeAttribute", attribute_name="shore").outputs["Fac"], k.mul(k.sub(k.noise(p, 9, 5, .62), .5), .7)), far_shore), .12, .88)      # ground that drinks from a pool: no edge between wet and wetter
    v = k.map(p, .40, (0, 0, 0), (0, 0, .35))                 # the scan is 2.5 m wide
    a7, h7 = k.img(hd("asphalt_07", "Diffuse"), v), k.sub(k.img(hd("asphalt_07"), v), .5)
    a13, h13 = k.img(hd("Road013A", "Diffuse"), k.map(p, .36, (.3, .7, 0))), k.sub(k.img(hd("Road013A"), k.map(p, .36, (.3, .7, 0))), .5)
    # trench reinstatements, a coarser mix, ironed into the old course by forty years of tyres: one runs into the other over a metre and more, there is no joint to see. The strip along the kerb (y under 5, all
    # that the look-down at the gutter ever meets) is the old course and nothing else, to the last bit
    laid = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, .62, 4, .55, color=True), "Scale": 1.7}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    crown = k.step(k.add(y, k.mul(k.sub(k.noise(p, 1.3, 4, .6), .5), .9)), 5.25, 6.60)
    patch = k.mul(crown, k.step(k.add(k.mul(k.noise(k.map(laid, (.34, .62, 1)), 1.0, 4, .55), .70), k.mul(k.noise(laid, 1.9, 5, .60), .30)), .36, .62))
    warp = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 60, 2, .5, color=True), "Scale": .006}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    s1, i1 = k.voro(warp, 88), k.xyz(k.voro(warp, 88, "Color"))      # 9-12 mm chippings rolled into the scan's finer mix
    dome = k.m("MAXIMUM", k.mul(k.sub(1.0, k.pow(k.mul(s1, 1.6), 2)), k.step(i1[1], .15, .85)), 0.0)
    c = k.mix(patch, k.tint(a7, k.mix(crown, (1, 1, 1), (.84, .835, .83))), k.tint(a13, (.90, .885, .87)))      # as dark as each other but for a third of a stop
    c = k.tint(c, k.mix(cl, (.66, .63, .59), (.150, .144, .138)))
    stone = k.mix(k.step(i1[0], .55, .98), (.0085, .0082, .0080), k.mix(i1[2], (.046, .043, .040), (.092, .082, .069)))
    c = k.mix(k.mul(k.step(dome, .30, .72), .62), c, stone)
    grime = k.step(k.noise(p, 1.1, 7, .66), .38, .68)
    c = k.mix(k.mul(grime, .55), c, (.0048, .0046, .0044))
    # cracks: a settlement crack along the gutter by the drain, alligatoring elsewhere, tar bands over old joints
    wp = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 2.4, 5, .6, color=True), "Scale": .55}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    ed = k.voro(wp, .62, feature="DISTANCE_TO_EDGE")
    crack = k.mul(k.step(ed, .014, .003), k.step(k.noise(p, .5, 2), .44, .54))
    wob = k.add(k.mul(k.sub(k.noise(p, 3.6, 5, .62), .5), .42), k.mul(k.sub(k.noise(p, 17, 4, .6), .5), .05))
    f1 = k.step(k.m("ABSOLUTE", k.sub(y, k.add(4.55, wob))), k.add(.0060, k.mul(k.noise(p, 9, 4), .013)), .0025)
    f2 = k.step(k.m("ABSOLUTE", k.sub(k.sub(x, k.mul(k.sub(y, 4.45), .75)), k.add(-.30, k.mul(wob, .8)))), k.add(.0050, k.mul(k.noise(p, 11, 4), .011)), .0020)
    crack = k.m("MAXIMUM", crack, k.mul(k.m("MAXIMUM", f1, f2), k.mul(k.step(x, -.72, -.60), k.mul(k.step(x, 1.3, .9), k.step(y, 5.4, 4.9)))))
    band = k.mul(k.step(k.voro(wp, .23, feature="DISTANCE_TO_EDGE"), .034, .028), k.step(k.noise(p, .3, 2), .50, .53))
    c = k.mix(k.mul(k.m("MAXIMUM", crack, k.mul(band, .8)), .95), c, (.0018, .0018, .0018))
    silt = k.mul(k.step(deep, .001, .008), k.step(k.add(k.mul(k.noise(p, 1.9, 5, .6), .7), k.mul(k.noise(p, 14, 5, .7), .3)), .36, .60))      # fine grey-brown silt settled under standing water
    c = k.mix(k.mul(silt, .62), c, k.mix(k.noise(p, 60, 4), (.030, .026, .020), (.092, .080, .062)))
    c = k.mix(k.mul(soak, .7), c, k.tint(c, (.42, .41, .40)))
    gr_ = (k.noise(p, 260, 3, .72), k.noise(p, 150, 2, .6))      # crushed granite: the grey wanders from grain to grain, here and there pale quartz
    c = k.mix(cl, c, k.tint(c, k.mix(k.step(gr_[0], .32, .68), (.66, .66, .66), (1.42, 1.42, 1.42)))); c = k.mix(k.mul(cl, k.step(gr_[1], .66, .74, 0, .30)), c, (.110, .098, .082))
    # seen from a few steps away the crown is no dry island between the pools. Everything `off` rules is exactly nothing within 2.4 m: the look-down at the gutter (f744, nothing further than 2.2 m) never meets it
    off = k.mul(closeup(k, 2.4, 4.4), k.step(deep, .0030, .0))
    east = k.step(x, -.8, 3.5)                                # towards the gold sign of the cafe (f1150) the film lies otherwise than before #408: no grain of it stirs by itself any more, the skin heaves as one (roll_), so a sign comes back as ribbons and not as chaff. The change is spread over four metres of road, on tarmac and pools alike, so no shot can see where it happens. Everything it rules is under `off`: the look-down at the gutter never meets it
    glare_ = k.mul(off, k.mul(k.step(x, -1.0, -2.4), k.step(y, 5.0, 5.9)))      # under the far stall the film is thinner by what the tyres have carried off: its lights lie in the road and do not flood it
    old_ = k.mul(off, k.mul(k.step(x, 12.0, 8.5), k.step(y, 5.1, 5.9)))      # the older, paler wearing course, polished grey: one surface from the front of #408 to well past the hawker's stall
    c = k.tint(c, k.mix(k.m("MAXIMUM", k.mul(old_, k.lerp(east, .72, .34)), k.mul(closeup(k, 7.5, 11.0), k.lerp(east, 1.0, .42))), (1, 1, 1), (2.16, 2.16, 2.16)))      # and at ten metres and more one looks along the stones, which are pale, not down between them
    lx, ly = k.add(x, k.mul(k.sub(k.noise(p, .8, 4, .6, .3), .5), 2.4)), k.add(y, k.mul(k.sub(k.noise(p, 1.1, 4, .6, .8), .5), 1.6))
    lee = k.mul(off, k.mul(k.mul(k.step(lx, -3.2, .2), k.step(lx, 5.2, 1.6)), k.mul(k.step(ly, 5.1, 6.7), k.step(ly, 8.7, 6.9))))      # the drained crown of the near lane before #408: whoever looks across it has the flank of a taxi in the mirror, not the shops, so what one sees there is the stone itself, dulled by tyres
    wside_ = k.mul(off, k.step(x, -2.3, -3.6))                # up by the guardrail, where whoever looks back at #408 has the crimson of the shops in the kerb lane: the film lies stiller there
    deep_ = k.step(y, 18.5, 23.5)                             # far up the alley the ground is rough old concrete with a mere damp on it: no lamp at the far end draws a white scrap in it
    # over that crown, on the side of it that Shot 04 looks across, the rain lies in thin torn sheets all the same, an arm to a man long: dark stone under them, and in their ripples the lamps of the far shops, over the roof of whatever stands there
    torn = k.mul(k.mul(lee, k.step(lx, -1.7, -.5)), k.lerp(k.step(k.add(k.add(k.mul(k.noise(k.map(p, (.55, 1.35, 1)), .56, 4, .58, .4), .66), k.mul(k.noise(p, 2.3, 4, .60), .26)), k.mul(k.noise(p, 7.8, 2, .5), .08)), .335, .440), .55, .92))      # between the sheets a mere skin of it, never bare stone: the signs hang on in it as a glow
    c = k.tint(c, k.mix(lee, (1, 1, 1), (1.28,) * 3)); c = k.tint(c, k.mix(torn, (1, 1, 1), (.60, .595, .59)))
    c = k.tint(c, k.mix(cl, (1, 1, 1), (2.72, 2.50, 2.23)))    # straight down one looks into the wet stone itself, not at what lies on it
    c = k.tint(c, k.mix(deep_, (1, 1, 1), (.40, .40, .40)))
    # relief in metres
    h = k.sub(k.add(k.mul(k.lerp(patch, h7, h13), k.lerp(patch, .0065, .0080)), k.mul(k.sub(dome, .35), .0040)), k.mul(crack, .0125))
    # film on the crown: rain still running off. It fills the pores and lies level over the stones; only its own ripples and, close to, the
    # shoulders of the chippings tilt it (6 degrees at most), so a lamp up the street stays one long streak
    under = k.step(deep, .0, .0030)
    turn = k.step(x, 1.4, 6.0)                                # the wind lies across the road before #408 and along it further down: it comes round over a few metres, there is no line on the ground
    swell, worm = k.noise(p, 5.5, 2, .5, .5), k.m("ABSOLUTE", k.sub(k.noise(k.map(p, (1, 1.15, 1)), 23, 1, .45, 2.2), .5))
    comb_ = k.lerp(turn, k.noise(k.map(p, (7.0, 30, 1)), 1.0, 3, .55, .9), k.noise(k.map(p, (34, 7.5, 1)), 1.0, 3, .55, .9))
    sheet = k.mul(off, k.step(k.add(k.add(k.mul(k.noise(k.map(p, (.42, 1, 1)), 1.9, 4, .58, .4), .60), k.mul(k.noise(p, 7.0, 4, .60), .27)), k.mul(k.noise(p, 24, 2, .5), .13)), .495, .530))      # tyres drag the water along the lane in broken sheets, a hand to a yard long
    mid = k.mul(closeup(k, 18.0, 6.0), k.sub(1.0, closeup(k, 3.6, 2.2)))      # the middle distance: exactly nothing within 2.2 m, so the look-down at his boots never sees it
    cn = flat(k, k.add(k.add(k.mul(swell, 1.6), k.mul(worm, k.lerp(k.mul(off, east), k.lerp(cl, -4.2, k.step(x, -.64, -.78, -1.7, -.70)), -1.3))), k.add(k.add(k.mul(comb_, 1.9), k.mul(dome, k.lerp(cl, .30, .46))), k.add(k.add(meniscus(k, p, k.mul(cl, .42)), k.mul(k.noise(k.map(p, (22, 62, 22)), 1.0, 1, .4, .5), k.mul(cl, k.step(x, -.64, -.78, 2.6, 1.5)))), k.mul(rain_rings(k, p, rain_clock(k), ((5.2, .11), (9.0, .63)), cl), k.mul(k.m("MAXIMUM", cl, k.mul(mid, k.lerp(k.mul(off, east), .60, .24))), 1.7))))), k.mul(k.mul(k.lerp(soak, .0012, .0010), k.lerp(closeup(k, 5.0, 2.6), .60, 1.0)), k.sub(1.0, k.mul(off, k.lerp(east, .62, k.lerp(closeup(k, 9.5, 7.0), .74, .84))))))      # from further off only the long swell of the film still tilts what it mirrors
    cn = tilted(k, cn, facets(k, p, 170, 20), k.mul(k.mul(cl, k.sub(1.0, under)), k.step(k.noise(p, 6.3, 4, .6), .36, .56, .0, .86)))      # here and there a wet chip stands clear of the film and throws one hard spark
    cn = tilted(k, cn, facets(k, p, 235, 12), k.mul(k.mul(cl, k.sub(1.0, under)), k.step(k.xyz(k.voro(p, 235, "Color"))[2], .60, .66, .0, .88)))      # and one grain in three of crushed granite between the signs is clean and wet, and pricks the dark with a point of light
    cn = tilted(k, cn, facets(k, p, 62, 14), k.mul(k.mul(mid, k.mul(k.sub(1.0, off), k.sub(1.0, under))), k.step(k.noise(p, 5.1, 4, .6), .40, .60, .0, .32)))      # further up the street the coarser stones still do
    rose_ = k.mul(cl, k.mul(k.step(x, -.60, -.50), k.step(x, -.14, -.22)))      # between the gold and the emerald lies the red of the hero sign, and it comes back as a dim rose column, half of it soaked up by the grit
    jade_ = k.step(x, -.36, -.16)                             # the emerald sign lies in the gutter from here on: the most saturated light of all, so drawn out the furthest
    cn = drawn_out(k, cn, cl, k.lerp(jade_, .62, .38), k.lerp(jade_, 1.34, 1.50))
    # from there on what the eye parts is no longer the ripple but the stone: traffic has laid each one long side to the lane, at its own small tilt, and each mirrors one lamp or none. Ripples finer than a
    # pixel only melt every sign into one tan bloom; stones two or three pixels wide leave it in splinters, all the way up the street
    n7 = closeup(k, 11.0, 7.0)
    stir = k.mul(k.mul(k.mul(off, k.lerp(sheet, 1.0, .45)), k.lerp(east, .18, k.lerp(n7, .17, 0.070))), k.lerp(wside_, 1.0, .45))
    cn = tilted(k, cn, facets(k, k.map(p, (.44, 1, 1)), 108, 11), k.mul(n7, stir))      # a stone under a film leans a few degrees and no more: past that every one is a mirror of its own, and the street comes back as confetti
    cn = tilted(k, cn, facets(k, k.map(p, (.32, 1, 1)), 42, 9), k.mul(k.sub(1.0, n7), stir))
    cn = tilted(k, cn, chop(k, k.map(p, (.40, 1, 1)), 44, 2.0), k.mul(k.mul(k.mul(off, k.lerp(n7, .38, 1.0)), k.lerp(sheet, 1.0, .45)), k.mul(k.lerp(east, .24, 0.050), k.lerp(wside_, 1.0, .66))))      # what breaks the signs up instead is the skin itself on the move; far off it only blurs, and the tail lamps keep their long red streaks
    roll_ = k.mul(k.mul(off, east), k.mul(k.lerp(n7, .50, 1.0), k.lerp(sheet, 1.0, .60)))
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", roll_, .0), 4: cn, 5: tilted(k, cn, k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (.46, 1.50, 1)), 17, 1.0), 1: (1.35, .52, 0)}, operation="MULTIPLY").outputs[0], k.mul(roll_, .13))}, data_type="VECTOR").outputs[1]      # down by the cafe the tyres have combed the skin along the lane, and it heaves in long narrow rolls: a sign lies in it as a few upright ribbons with dark road between them. Chosen, not added at weight nought: west of the door the normal is the old one to the last bit
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", torn, .0), 4: cn, 5: tilted(k, cn, k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (.50, 1.0, 1)), 62, 1.0), 1: chop(k, k.map(p, (.60, 1, 1)), 140, .70)}, operation="ADD").outputs[0], 1: (.06, 1.35, 0)}, operation="MULTIPLY").outputs[0], 1: facing(k, k.mul(k.step(y, 5.7, 7.3, .28, .40), closeup(k, 7.0, 6.0)))}, operation="ADD").outputs[0], torn)}, data_type="VECTOR").outputs[1]
    cn = drawn_out(k, cn, k.mul(off, k.sub(1.0, east)), .55, 1.06)      # before #408 one looks across the road: what the far shops leave in it runs out towards him in upright streaks, and no fleck of it lies across the lane like a scrap of foil
    cn = drawn_out(k, cn, k.mul(off, east), 1.10, .58)        # and down by the cafe one looks along it: the letters of the sign stay side by side in the film
    lane_ = k.mul(k.mul(off, east), lanes(k, p))              # the strips the tyres have all but drained
    prick_ = k.mul(k.mul(k.mul(off, east), closeup(k, 13.0, 9.0)), k.step(k.xyz(k.voro(k.map(p, (.70, 1, 1), (1.3, .4, 0)), 150, "Color"))[2], .80, .84))      # the drizzle stands on the grit in points a few millimetres wide, each with one lamp in it
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", prick_, .0), 4: cn, 5: tilted(k, cn, facets(k, k.map(p, (.70, 1, 1), (1.3, .4, 0)), 150, 19), prick_)}, data_type="VECTOR").outputs[1]
    spark_ = k.mul(k.mul(k.mul(off, east), n7), k.step(k.xyz(k.voro(k.map(p, (.60, 1, 1), (3.1, 1.7, 0)), 92, "Color"))[2], 0.900, 0.960))      # one stone in twelve stands clear of it, clean and wet, and throws one spark
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", spark_, .0), 4: cn, 5: tilted(k, cn, facets(k, k.map(p, (.60, 1, 1), (3.1, 1.7, 0)), 92, 27), spark_)}, data_type="VECTOR").outputs[1]
    film_ = k.step(k.add(k.mul(k.noise(p, 2.1, 5, .64), .7), k.mul(k.noise(p, 11, 4, .6), .3)), .30, .56)
    w2 = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 9, 2, .5, color=True), "Scale": .09}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    curl = k.step(k.m("ABSOLUTE", k.sub(k.noise(w2, 21, 2, .50, .5), .5)), .115, .030)      # the film stands in curling ridges two or three centimetres apart, with half-drained black troughs between
    oil = k.mul(k.step(k.noise(p, 1.7, 4, .6, 1.2), .60, .74), k.mul(k.step(k.m("ABSOLUTE", k.sub(y, 4.9)), 1.3, .5), k.step(x, -5.0, -2.5)))      # diesel rainbow by the drain
    gilt_ = k.mul(cl, k.step(x, -.64, -.78))                  # under the gold sign the stirred third of the film spreads a light by a hand and no more: the threads of it run together into one soft pool with a hot heart
    def lobe(r0, r1):                                         # the same wet stone seen through two thirds of still film and one third that the rain keeps stirring
        s = bsdf(k, c, k.lerp(deep_, k.lerp(i1[2], .20, .46), .90), 0, None, ior=1.52, coat=k.mul(k.lerp(k.m("MAXIMUM", soak, k.mul(curl, film_)), k.lerp(cl, .88, .86), k.lerp(cl, .98, 1.0)), k.mul(k.mul(k.mul(k.sub(1.0, under), k.sub(1.0, k.mul(deep_, .94))), k.sub(1.0, k.mul(glare_, .55))), k.sub(1.0, k.mul(lane_, .38)))), coat_r=k.m("MAXIMUM", k.lerp(k.mul(off, east), k.lerp(k.m("MAXIMUM", soak, film_), *((k.lerp(gilt_, r0, .125), k.lerp(gilt_, r1, .105)) if r0 > .1 else (r0, r1))), k.lerp(spark_, k.lerp(lane_, k.m("MAXIMUM", r0, k.lerp(closeup(k, 9.5, 7.0), .105, .058)), k.lerp(prick_, max(r0, .150), max(r0, .040))), max(r0, .030))), k.m("MAXIMUM", k.m("MAXIMUM", k.mul(torn, .10), k.mul(k.mul(cl, k.step(x, -.64, -.78)), .060)), k.mul(deep_, .42))), coat_n=cn, coat_ior=k.lerp(off, k.lerp(cl, 1.36, k.lerp(k.mul(rose_, k.sub(1.0, k.mul(jade_, .80))), k.lerp(jade_, k.step(x, -.64, -.78, 1.390, 1.420), 1.335), 1.228)), k.lerp(torn, k.lerp(east, 1.35, k.lerp(k.m("MAXIMUM", prick_, spark_), 1.41, 2.00)), 1.80)))      # street water carries a skin of oil and rubber
        # bitumen seen through water: the step from 1.33 to 1.52 mirrors a tenth of what dry stone does. Left at that of dry stone it lays a tan bloom over the whole carriageway
        k.set(s.inputs["Specular IOR Level"], k.mul(k.lerp(under, k.lerp(k.m("MAXIMUM", curl, k.step(dome, .45, .75)), .05, .20), .03), k.sub(1.0, deep_))); k.set(s.inputs["Diffuse Roughness"], .35)
        k.set(s.inputs["Thin Film Thickness"], k.mul(oil, k.lerp(k.noise(p, 3.1, 3, .6, 2.0), 240.0, 520.0))); k.set(s.inputs["Thin Film IOR"], 1.48)
        return s
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(k.lerp(lee, k.lerp(k.mul(off, east), k.lerp(cl, .38, .24), k.lerp(closeup(k, 10.0, 7.5), .40, .315)), k.lerp(torn, .54, .22)), k.sub(1.0, k.mul(sheet, .42))), 1: lobe(.030, .015), 2: lobe(.33, .25)}), disp=h)

    # ---- standing water: a real, level surface in the hollows (modules/ground.py), clear over black, ringed by every drop that lands in it ----
    m, k = new("water")
    p = k.pos()
    cl = closeup(k)
    shallow = k.step(k.n("ShaderNodeAttribute", attribute_name="deep").outputs["Fac"], .0135, .0020)      # a skin this thin climbs every stone it covers (meniscus)
    east = k.step(k.xyz(p)[0], .0, 3.2)                       # as on the asphalt round it
    calm = k.mul(closeup(k, 2.4, 4.4), east)                  # five metres off a ring is one bright crumb: down by the cafe they fade into the film, or they grind every sign in the gutter to chaff. Exactly nothing within 2.4 m and west of the door
    rake_ = k.mul(calm, closeup(k, 8.6, 6.6))                 # where he walks up to it (Shot 05) the tyres have dragged the skin out along the lane: it lies flatter, a light in it runs out towards him, and streaks of it are all but dry. A lit sign stands in it as upright ribbons with dark road between, not as one crusted sheet of gold
    dry_ = k.mul(calm, lanes(k, p))
    rose_ = k.mul(k.mul(cl, k.mul(k.step(k.xyz(p)[0], -.60, -.50), k.step(k.xyz(p)[0], -.14, -.22))), k.sub(1.0, k.step(k.xyz(p)[0], -.36, -.16, .0, .80)))      # as on the asphalt: a dim rose column with a soft heart, no scarlet foil
    amber_ = k.mul(cl, k.step(k.xyz(p)[0], -.64, -.78))      # under the gold sign the drizzle strikes less: wrinkles a shade shallower, and the thin glass up there comes back as short soft glints with a hot middle and not as a tangle of wire
    rings = rain_rings(k, p, rain_clock(k), ((4.6, 0.0), (6.1, .37), (8.3, .71), (12.0, .19), (17.0, .53)), cl)
    fret = k.mul(k.noise(k.map(p, (13, 37, 13)), 1.0, 2, .45, .5), k.mul(closeup(k, 3.4, 2.2), k.lerp(rose_, k.lerp(amber_, .52, .12), .30)))      # at his feet the rain beats the skin into short dashes a finger wide and a few millimetres deep, lying across the line of sight: they carry a sign as a thousand glints, where long curls would crumple it into foil. Exactly nothing from 3.4 m on
    stipple = rain_rings(k, p, rain_clock(k), ((26.0, .27), (41.0, .81)))      # and the drizzle between the drops one can count: rings a thumbnail wide, which prick a sign with light instead of curling it
    n = flat(k, k.add(fret, k.add(k.add(k.add(k.mul(k.noise(p, 3.2, 2, .5, .4), k.lerp(calm, 2.4, k.lerp(rake_, 5.0, 5.2))), k.mul(k.noise(k.map(p, (1, .5, 1)), 9.5, 2, .5, .6), k.mul(calm, k.lerp(rake_, 1.8, 1.35)))), k.add(k.mul(k.noise(p, 19, 2, .5, .7), k.lerp(calm, k.lerp(cl, 1.15, .16), k.lerp(rake_, .80, .22))), k.add(k.mul(k.noise(p, 47, 1, .5, .5), k.lerp(calm, k.lerp(cl, .30, .07), .13)), k.add(k.mul(k.noise(k.map(p, (48, 120, 48)), 1.0, 1, .5, .4), k.mul(cl, .09)), k.mul(k.noise(p, 205, 1, .5, .3), k.mul(cl, .020)))))), k.add(k.add(k.mul(rings, k.lerp(calm, k.lerp(cl, 1.0, 5.0), k.lerp(rake_, .62, .18))), k.mul(stipple, k.mul(cl, k.lerp(rose_, k.lerp(amber_, .50, .12), .28)))), k.add(k.mul(k.noise(k.map(p, (21, 40, 21)), 1.0, 1, .4, .5), k.mul(cl, k.lerp(amber_, .40, .24))), meniscus(k, p, k.mul(cl, k.lerp(shallow, .08, .55))))))), .00105)      # close to, a pool is a dark mirror that hardly heaves. What breaks a sign in it is small, wrinkles of the size of the chippings and the thin rings of the drops: loose glints that thin out towards the dry side, no foil and no paper cut-out
    jade_ = k.step(k.xyz(p)[0], -.36, -.16)                   # as on the asphalt
    n = drawn_out(k, n, cl, k.lerp(jade_, .56, .42), k.lerp(jade_, 1.06, 1.46))
    chip_ = k.mul(k.mul(cl, shallow), k.step(k.xyz(k.voro(p, 235, "Color"))[2], .88, .92))      # where the water thins out over the stones one clean grain in ten stands through it, and pricks the dark between two signs with a point of light
    n = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", chip_, .0), 4: n, 5: tilted(k, n, facets(k, p, 235, 13), chip_)}, data_type="VECTOR").outputs[1]
    away = closeup(k, 6.5, 10.0)                              # no pool in this rain is one mirror: gusts and drops keep beating islands of it rough, so a sign lies in it in pieces. Again nothing within 2.4 m
    beat = k.mul(closeup(k, 2.4, 4.4), k.step(k.add(k.add(k.mul(k.noise(k.map(p, (.62, 1, 1)), 4.4, 3, .55, .5), .72), k.mul(k.noise(p, 15, 3, .6), .28)), k.add(k.mul(away, .06), k.mul(east, .020))), k.lerp(east, .505, .512), k.lerp(east, .560, .552)))
    n = tilted(k, n, facets(k, k.map(p, (.40, 1, 1)), 70, 9), k.mul(beat, k.mul(k.lerp(away, .95, 1.12), k.lerp(east, .20, k.lerp(rake_, .36, .04)))))
    n = tilted(k, n, chop(k, k.map(p, (.40, 1, 1)), 42, 2.6), k.mul(k.mul(beat, k.lerp(closeup(k, 16.0, 7.0), .38, 1.0)), k.lerp(east, .24, k.lerp(rake_, .13, .04))))
    roll_ = k.mul(k.mul(beat, east), k.lerp(closeup(k, 16.0, 7.0), .50, 1.0))
    n = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", roll_, .0), 4: n, 5: tilted(k, n, k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (1, .55, 1)), 17, 1.0), 1: (1.35, .52, 0)}, operation="MULTIPLY").outputs[0], k.mul(roll_, .13))}, data_type="VECTOR").outputs[1]      # and it heaves in the same hand-wide rolls as the film round it
    n = drawn_out(k, n, calm, 1.10, k.lerp(rake_, .60, .80))      # seen along the lane, as the film round it
    n = drawn_out(k, n, k.mul(closeup(k, 2.4, 4.4), k.sub(1.0, east)), .60, 1.04)      # and across it before #408
    stood_ = k.mul(k.mul(calm, closeup(k, 12.0, 8.5)), k.step(k.xyz(k.voro(k.map(p, (.70, 1, 1), (1.3, .4, 0)), 150, "Color"))[2], .87, .91))      # and the drizzle stands on it in the same points as on the grit round it (asphalt prick_), each with one lamp in it: what lies dark between two signs is never quite black
    n = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", stood_, .0), 4: n, 5: tilted(k, n, facets(k, k.map(p, (.70, 1, 1), (1.3, .4, 0)), 150, 19), stood_)}, data_type="VECTOR").outputs[1]
    spray_ = k.mul(k.mul(calm, closeup(k, 7.5, 9.5)), k.step(k.xyz(k.voro(p, 62, "Color"))[1], .90, .93))      # from nine metres on single points are too small to tell: there it is the crowns of the drops that stand in it, a thumbnail wide
    n = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", spray_, .0), 4: n, 5: tilted(k, n, facets(k, p, 62, 17), spray_)}, data_type="VECTOR").outputs[1]
    wx_, wy_, _ = k.xyz(p)
    yard_ = k.mul(closeup(k, 2.4, 4.4), k.mul(k.step(wx_, -5.8, -4.4), k.step(wy_, 4.28, 4.05)))      # and what stands on the footway before #408 moves with the film on the bricks round it (paver): one water, no black hole cut out along the joints. Exactly nothing within 2.4 m and on the road
    down_ = k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeNewGeometry").outputs["Incoming"])[0]), .62, .84)      # as on the bricks (paver along_)
    wl_ = k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeMix", {0: down_, 4: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (.60, 1.1, 1)), 24, 1.0), 1: chop(k, k.map(p, (.60, 1, 1), (.3, .7, 0)), 75, .30)}, operation="ADD").outputs[0], 1: (.12, .70, 0)}, operation="MULTIPLY").outputs[0], 5: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (1, .50, 1)), 22, 1.0), 1: (1.35, .30, 0)}, operation="MULTIPLY").outputs[0], "Scale": k.lerp(k.step(wy_, 2.95, 2.35), .22, 1.10)}, operation="SCALE").outputs[0]}, data_type="VECTOR").outputs[1], 1: facing(k, k.mul(k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeNewGeometry").outputs["Incoming"])[0]), .62, .84), .16))}, operation="ADD").outputs[0]
    n = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", yard_, .0), 4: n, 5: tilted(k, n, wl_, yard_)}, data_type="VECTOR").outputs[1]
    stood_ = k.m("MAXIMUM", stood_, spray_)
    gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": k.tint(k.tint(k.mix(calm, (1, 1, 1), (.98,) * 3), k.mix(dry_, (1, 1, 1), (.43,) * 3)), k.mix(k.mul(closeup(k, 2.4, 4.4), k.step(k.xyz(p)[0], -1.0, -2.4)), (1, 1, 1), (.83,) * 3)), "Roughness": k.lerp(k.mul(beat, k.lerp(east, .35, .55)), k.lerp(calm, k.lerp(cl, .030, k.lerp(amber_, .044, .060)), k.lerp(rake_, .105, .050)), k.lerp(calm, k.lerp(k.mul(yard_, k.sub(1.0, down_)), .200, .110), k.lerp(rake_, .150, .070))), "Anisotropy": k.mul(rake_, .58), "Tangent": k.comb(-.272, .962, 0.0), "Normal": n})
    halo_ = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": k.lerp(calm, k.lerp(amber_, .175, .105), .34), "Normal": n})      # the finest drizzle pricks the skin between the ripples: a seventh of what it mirrors spreads, so every sign keeps a bright core and dies away round it instead of ending like a paper cut-out. At his feet only
    gl = k.n("ShaderNodeMixShader", {0: k.m("MAXIMUM", k.mul(cl, k.lerp(rose_, k.lerp(amber_, .20, .46), .44)), k.mul(calm, k.lerp(closeup(k, 10.0, 7.5), .22, .14))), 1: gl, 2: halo_})
    tr = k.n("ShaderNodeBsdfTransparent", {"Color": k.mix(yard_, (.80, .80, .78), (.98, .98, .97))})
    ior_ = k.lerp(yard_, k.lerp(calm, k.lerp(cl, 1.36, k.lerp(rose_, k.lerp(jade_, k.lerp(amber_, 1.480, 1.560), 1.368), 1.250)), k.lerp(stood_, k.lerp(rake_, 1.53, 1.46), 2.00)), 1.80)
    ior_ = k.lerp(k.mul(yard_, k.n("ShaderNodeNewGeometry").outputs["Backfacing"]), ior_, k.m("DIVIDE", 1.0, ior_))      # a sheet, not the face of a solid: what the brick under it throws back leaves through it as it came in. Taken for the inside of a block of glass it held back every look flatter than 34 degrees, and the brick lay black in its pool
    out(k, k.n("ShaderNodeMixShader", {0: k.n("ShaderNodeFresnel", {"IOR": ior_, "Normal": n}), 1: tr, 2: gl}))

    # ---- lane paint: worn thermoplastic ----------------------------------------
    for nm, col in (("lane_white", (.46, .44, .40)), ("lane_yellow", (.50, .31, .035))):
        m, k = new(nm)
        p = k.pos()
        w = k.add(k.mul(k.noise(p, 13, 7, .7), .7), k.mul(k.noise(p, 2.2, 4), .3))
        al = k.step(w, .60, .49)
        g = k.noise(p, 40, 4)
        s = bsdf(k, k.tint(k.mix(g, col, tuple(c * .4 for c in col)), (.8, .8, .8)), k.lerp(g, .12, .42), 0, k.bump(g, .6, .004), alpha=al)
        out(k, s)

    # ---- EcoPaver: exposed-aggregate concrete from the scan, stone by stone, under a real film of rain ----
    m, k = new("paver")
    p = k.pos()
    tone = k.n("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    v = k.map(p, 1.75, (.13, .29, 0), (0, 0, .5))
    cl = closeup(k)
    outer_ = k.step(k.m("ABSOLUTE", k.add(k.xyz(p)[0], .62)), .24, .46)      # where he stands at the kerb: between his boots the film is torn by them, and the stone is scuffed smoother; to either side of him both are as the rain left them
    ag, agh = k.mix(k.lerp(cl, .24, k.step(k.noise(p, 2.7, 5, .62, .4), .34, .66, k.lerp(outer_, .30, .12), k.lerp(outer_, .48, .32))), k.img(gr("Concrete049", "Diffuse"), v), k.mix(cl, (0.222, 0.181, 0.142), (0.214, 0.188, 0.156))), k.img(gr("Concrete049"), v)      # drawn a quarter of the way to its own mean, underfoot further, here more and there less: soaked stone loses contrast, and underfoot the scan alone reads as speckle
    off = closeup(k, 2.4, 4.4)
    c = k.tint(ag, k.mix(k.add(.5, k.mul(k.sub(tone, .5), k.lerp(off, 1.0, .66))), (.24, .215, .172), (.70, .620, .485)))      # soaked, one brick is nearer to the next than underfoot
    c = k.mix(k.step(agh, .52, .80, 0, k.lerp(cl, .13, .06)), c, k.tint(ag, (1.20, 1.10, .92)))              # quartz and granite chips stand proud and pale
    pv6, pv6h = k.img(gr("pavement_06", "Diffuse"), k.map(p, 2.1, (.2, .5, 0), (0, 0, 1.1))), k.img(gr("cobblestone_pavement"), k.map(p, 1.3, (.6, .1, 0), (0, 0, .4)))
    c = k.tint(c, k.mix(grey(k, pv6, .06, .26), (.66, .63, .58), (1.24, 1.20, 1.14)))
    n1 = k.noise(p, 1.7, 8, .68)
    dirt = k.step(k.add(k.mul(n1, .7), k.mul(k.noise(p, 11, 6, .7), .3)), .43, .62)
    c = k.mix(k.mul(dirt, .66), c, (.020, .016, .011))
    c = k.mix(k.mul(k.step(k.noise(p, 3.4, 6, .7), .56, .72), .5), c, (.030, .031, .017))  # algae where nobody treads
    gd, gi = voro2(k, p, 3.6), k.xyz(voro2(k, p, 3.6, "Color"))      # eight old gum spots to the square metre
    gum = k.mul(k.step(k.add(gd, k.add(k.mul(k.sub(k.noise(p, 30, 3), .5), .060), k.mul(k.sub(k.noise(p, 92, 4, .68, .4), .5), .046))), k.add(.040, k.mul(gi[0], .050)), k.add(.029, k.mul(gi[0], .050))), k.step(gi[0], .38, .40))      # trodden out of the round, its edge eaten by the brush of a thousand soles
    c = k.mix(k.mul(gum, .92), c, k.mix(k.pow(gi[1], 1.6), (.0062, .0060, .0058), (.034, .031, .027)))
    crk = k.mul(k.step(k.voro(k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 6, 5, .6, color=True), "Scale": .12}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], 2.6, feature="DISTANCE_TO_EDGE"), .010, .002), k.step(k.noise(p, 1.3, 3), .52, .60))
    c = k.mix(k.mul(crk, .9), c, (.004, .004, .004))
    spall = k.step(k.noise(p, 19, 6, .74), .655, .675)
    c = k.mix(k.mul(spall, .75), c, k.tint(ag, (.55, .50, .42)))
    px, py, pz = k.xyz(p)                                      # the water lies where the footway has really settled (core/world.py path_z)
    pz = k.lerp(off, pz, k.add(k.mul(k.m("SINE", k.add(k.mul(px, 1.05), k.mul(k.m("SINE", k.mul(py, .6)), 1.7))), .0042), k.mul(k.m("SINE", k.add(k.sub(k.mul(px, 2.6), k.mul(py, 2.2)), .8)), .0026)))      # from further off by the long waves of the ground itself (path_z), not by the top of each brick: water knows no bricks
    basin = k.sub(k.add(k.mul(pz, -34.0), k.add(k.mul(k.sub(k.noise(p, 1.1, 4, .55, .5), .5), .62), k.mul(k.sub(k.noise(p, 5.5, 3), .5), .30))), k.mul(k.sub(pv6h, .5), .10))
    pud = k.step(basin, k.lerp(off, .015, -.02), k.lerp(off, .105, .22))
    wet = k.step(k.add(k.add(k.mul(k.noise(p, .9, 4), .65), k.mul(k.noise(p, 7, 5), .35)), k.mul(k.sub(tone, .5), k.lerp(off, .18, .09))), .26, .48)      # and every brick drinks differently
    c = k.mix(k.mul(k.m("MAXIMUM", wet, pud), .72), c, k.tint(c, (.30, .285, .265)))
    # relief: stones 1 mm proud, cracks, spalls; the film drowns it only in the hollows
    rel = k.sub(k.sub(k.add(k.mul(agh, 1.0), k.add(k.mul(pv6h, .45), k.mul(gum, .5))), k.mul(spall, .9)), k.mul(crk, 1.5))
    film = k.noise(p, 24, 3, .58, .5)
    rip = k.noise(p, 88, 3, .55, .4)
    roll = k.noise(p, 4.2, 2, .5, .5)
    calm = k.add(k.add(k.mul(roll, 1.6), k.mul(k.noise(p, 9, 2, .5, .5), .8)), k.add(k.mul(film, .34), k.mul(rip, k.lerp(cl, .12, .05))))
    thin = k.add(k.add(k.mul(roll, 1.9), k.mul(film, k.lerp(cl, 1.05, 1.10))), k.add(k.mul(rip, k.lerp(cl, .30, .26)), k.mul(rel, k.lerp(cl, .16, .36))))
    bead = k.mul(k.m("MAXIMUM", k.step(k.voro(p, 82), .34, .02), k.mul(k.step(k.voro(p, 175), .34, .02), .55)), k.mul(k.step(k.noise(p, 6.5, 4, .6), .42, .60), k.sub(1.0, pud)))
    # further off (exactly nothing within 2.4 m) every brick lies in one skin of running water, level in some courses and combed by the rain in others: long broken ribbons of whatever burns over the footway.
    # Past the hawker's stall (x over 1.5, y under 3.6: the walking line of Shot 05, the far half of Shot 06) the footway has sunk and the film stands on it: whole bricks lie under still water and carry the crimson and
    # the amber of the street, the joints between them black
    fore = k.m("MAXIMUM", k.step(py, 3.05, 2.45), k.step(px, 2.0, .7))      # before #408 the same water reaches on west past the foot of the steps, from the doorstep to the kerb: one sheet of it on dark brick, thinner here and deeper there, with the street lying in it
    strip = k.step(px, -.4, .3)
    apron = k.step(k.add(py, k.mul(k.sub(k.noise(p, 1.3, 3), .5), .5)), 2.95, 2.35)      # the yard proper, before the steps
    walk = k.mul(k.sub(1.0, apron), k.step(px, 1.2, 2.4))     # the line people walk past the stall
    side_ = k.step(k.add(py, k.mul(k.sub(k.noise(p, 2.1, 4, .62, .9), .5), 1.5)), 3.50, 2.95)      # hard by the stall its bulbs lie in the film; out along the kerb the tail lamps down the street do, in long stripes. The one runs into the other in patches
    east = k.mul(off, k.mul(k.step(px, -5.8, -4.4), k.step(py, 4.28, 4.05)))      # and all the way out to the kerb
    kerb_ = k.mul(east, k.mul(k.step(px, .3, -.4), k.step(py, 2.45, 3.05)))      # the strip between the guardrail and the yard: the tail lamps of whoever waits there glow in it
    brim_ = k.m("MAXIMUM", fore, k.mul(k.step(px, 6.0, 3.6), .85))      # the kerb side of the walk, from the steps to past the queue, lies as low as the yard
    stand = k.mul(east, k.step(k.add(k.add(k.mul(k.noise(p, 1.6, 3, .55, .4), .62), k.mul(k.noise(p, 6.5, 4, .62), .24)), k.mul(k.sub(tone, .5), .05)), k.lerp(brim_, .32, .20), k.lerp(brim_, .52, .44)))      # it shelves: no brick is under and its neighbour dry
    outer_ = k.step(k.m("ABSOLUTE", k.add(px, .62)), .24, .46)      # where he stands at the kerb: between his boots the film is torn by them, to either side of him it lies whole
    cn_h, cn_d = k.add(k.lerp(pud, thin, calm), k.mul(bead, k.lerp(cl, .10, .45))), k.mul(k.mul(k.lerp(pud, k.lerp(wet, .0018, .0011), .0010), k.lerp(cl, .80, k.lerp(outer_, .50, 1.55))), k.mul(k.lerp(closeup(k, 5.0, 2.6), .50, 1.0), k.sub(1.0, k.mul(off, .35))))
    kside_ = k.mul(k.mul(k.mul(off, k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeNewGeometry").outputs["Incoming"])[0]), .62, .84)), k.mul(k.step(py, 2.75, 3.00), k.step(py, 4.28, 4.18))), k.mul(k.step(px, -.9, -.4), k.step(px, 3.7, 3.1)))      # the kerb side of the walk, seen down the street: there the film has drained into the joints, and the crowns of the bricks stand out of it
    flood = k.mul(k.mul(stand, off), k.sub(1.0, k.mul(k.mul(kside_, k.step(px, 1.2, 2.0)), .55)))
    gleam_ = k.mul(kside_, k.step(px, 2.1, 1.3))               # and nearer the door the same strip is black stone under a skin of oil and rain: the signs burn in it, and where none of them lies it is nearly night                                 # where it stands, water lies level: it knows nothing of how each brick was set, and runs on over their edges and the joints between them (joint_silt)
    cn = k.n("ShaderNodeMix", {0: flood, 4: k.bump(cn_h, 1.0, cn_d), 5: k.bump(cn_h, 1.0, cn_d, k.comb(0.0, 0.0, 1.0))}, data_type="VECTOR").outputs[1]
    chipg = k.mul(k.mul(k.m("MAXIMUM", cl, k.mul(closeup(k, 10.0, 5.0), .75)), k.sub(1.0, pud)), k.step(k.noise(p, 6.1, 4, .6), k.lerp(cl, .38, .47), k.lerp(cl, .62, .60), k.lerp(cl, .45, .10), 1.0))      # underfoot the sparks keep to small wet clumps, with quiet stone between them
    cn = tilted(k, cn, facets(k, p, 240, 5), k.mul(chipg, .30))
    ribbon = k.mul(off, k.step(k.add(k.add(k.mul(k.noise(p, 2.3, 4, .60, .4), .66), k.mul(k.noise(p, 9.5, 3, .6), .22)), k.mul(k.sub(tone, .5), .07)), .36, .42))
    cn = tilted(k, cn, facets(k, k.map(p, (1, .60, 1)), 64, 6), k.mul(k.mul(k.mul(off, k.sub(1.0, pud)), k.lerp(ribbon, .50, .16)), k.mul(k.sub(1.0, k.mul(stand, .55)), k.lerp(east, 1.0, .60))))
    along_ = k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeNewGeometry").outputs["Incoming"])[0]), .62, .84)      # 1 for whoever looks down the street, 0 for whoever stands in the door and looks across it: of a film that heaves all ways each sees the slopes that tip towards him, and a sign runs out towards either
    still_ = k.mul(k.mul(along_, k.sub(1.0, apron)), k.step(px, 4.6, 2.8))      # where nobody has walked for a while, along the kerb west of the queue: the film has come to rest there, and the signs over the walk stand in it
    lean = k.n("ShaderNodeMix", {0: along_, 4: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (.60, 1.1, 1)), 24, 1.0), 1: chop(k, k.map(p, (.60, 1, 1), (.3, .7, 0)), 75, .30)}, operation="ADD").outputs[0], 1: (.12, .70, 0)}, operation="MULTIPLY").outputs[0], 5: k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (1, .50, 1)), 22, 1.0), 1: (1.35, .30, 0)}, operation="MULTIPLY").outputs[0]}, data_type="VECTOR").outputs[1]      # the film runs down the street and heaves along it: every sign ahead is drawn out towards whoever walks here into a long broken stripe
    pick = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", east, 0.0), 4: cn, 5: tilted(k, tilted(k, cn, lean, k.mul(east, k.lerp(along_, 1.0, k.lerp(still_, k.add(k.lerp(walk, k.lerp(apron, k.lerp(stand, .16, .25), k.lerp(stand, .95, 1.25)), k.lerp(side_, k.lerp(stand, .20, .31), k.lerp(stand, .50, .66))), k.mul(k.sub(1.0, apron), k.lerp(side_, 0.38, 0.15))), k.lerp(stand, .24, .17))))), k.n("ShaderNodeVectorMath", {0: facing(k, k.mul(k.mul(along_, k.sub(1.0, k.mul(still_, .35))), k.lerp(walk, k.lerp(kerb_, k.lerp(apron, .07, .19), k.mul(still_, .58)), k.lerp(side_, .03, .36)))), 1: k.comb(0.0, k.mul(k.mul(along_, k.mul(walk, side_)), -.13), 0.0)}, operation="ADD").outputs[0], k.mul(east, k.lerp(apron, .85, 1.0)))}, data_type="VECTOR")      # chosen, not added at weight nought: outside this strip the normal is the old one to the last bit
    cn = pick.outputs[1]
    # every brick of the walk was laid by hand and has sunk its own way since: a degree or two, and each catches another stretch of the lit street ahead
    set_ = k.comb(k.mul(k.sub(tone, .5), .30), k.mul(k.sub(k.m("FRACT", k.mul(tone, 7.31)), .5), .12), 0.0)
    laid_ = k.mul(k.mul(k.mul(east, k.sub(1.0, apron)), k.sub(1.0, kerb_)), k.mul(k.lerp(k.mul(walk, k.sub(1.0, side_)), k.lerp(stand, .55, .24), .12), k.sub(1.0, k.mul(k.mul(along_, k.step(px, 1.9, 1.0)), .62))))      # but less of it along the kerb, looked at down the street: there the film lies over most of them alike, and a sign runs on from brick to brick
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", laid_, .0), 4: cn, 5: tilted(k, cn, set_, laid_)}, data_type="VECTOR").outputs[1]
    glint_ = k.mul(k.mul(east, closeup(k, 10.0, 5.0)), k.step(k.xyz(k.voro(p, 118, "Color"))[2], k.lerp(walk, .82, .91), k.lerp(walk, .88, .95)))      # here and there a wet chip of granite stands through the film and throws one spark
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", glint_, .0), 4: cn, 5: tilted(k, cn, facets(k, p, 118, 27), glint_)}, data_type="VECTOR").outputs[1]
    lie_ = k.mul(k.mul(k.mul(east, along_), k.mul(k.sub(1.0, apron), k.step(px, 1.9, 1.1))), k.step(k.add(k.mul(k.noise(k.map(p, (.62, 1.15, 1), (2.3, 1.1, 0)), 1.0, 2, .50), .84), k.mul(k.noise(p, 7.5, 3, .6), .16)), .455, .535))      # and two or three sheets of it along the kerb lie dead level, bricks and joints and all (joint_silt asks the same): seen down the street the red and the white of the signs stand in them
    flat_ = tilted(k, flat(k, k.add(k.mul(k.noise(p, 5.2, 2, .5, .4), 1.5), k.mul(k.noise(p, 27, 2, .5, .5), .22)), .00060), k.n("ShaderNodeVectorMath", {0: chop(k, k.map(p, (1, .50, 1)), 19, 1.0), 1: (1.25, .24, 0)}, operation="MULTIPLY").outputs[0], .17)
    cn = k.n("ShaderNodeMix", {0: k.m("GREATER_THAN", lie_, .0), 4: cn, 5: k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeMix", {0: lie_, 4: cn, 5: flat_}, data_type="VECTOR").outputs[1]}, operation="NORMALIZE").outputs[0]}, data_type="VECTOR").outputs[1]
    lit_ = k.step(px, .7, 2.3)                                # towards the stall the bulbs under its eave lie on the bricks
    speck, mid_ = k.xyz(k.voro(p, 290, "Color")), closeup(k, 10.0, 5.0)      # single stones still tell at five metres
    c = k.tint(c, k.mix(cl, k.mix(off, (1.28, 1.26, 1.24), (1.55, 1.54, 1.52)), (4.05, 4.20, 4.12)))
    c = k.mix(k.mul(mid_, k.step(speck[0], k.lerp(cl, .80, .70), k.lerp(cl, .88, .78), 0, k.lerp(cl, .34, k.lerp(outer_, .30, .52)))), c, k.mix(cl, (.030, .036, .046), (.028, .027, .028))); c = k.mix(k.mul(mid_, k.step(speck[1], k.lerp(cl, .91, .86), k.lerp(cl, .96, .91), 0, k.lerp(cl, .17, k.lerp(outer_, .07, .20)))), c, (.27, .215, .145))      # blue-black and tan aggregate       # soaked through: seen low, wet stone is all reflection
    c = k.tint(c, k.mix(k.mul(k.mul(east, walk), k.sub(1.0, kerb_)), (1, 1, 1), (1.38,) * 3))      # the line people walk is washed cleaner than the rest: paler stone, with the sky on it
    c = k.mix(k.mul(k.mul(k.mul(east, k.lerp(strip, .5, 1.0)), k.lerp(fore, 1.0, .80)), k.lerp(k.step(tone, .15, .60), .40, 1.0)), c, k.tint(c, k.mix(lit_, (1.10, 1.07, 1.03), (1.24, 1.19, 1.13)))); c = k.mix(k.mul(stand, .30), c, k.tint(c, (.66, .64, .60)))      # the high bricks shed their water and keep the lamplight, the sunk ones drown
    c = k.mix(k.mul(k.mul(east, lit_), k.lerp(fore, .25, .0)), c, k.tint(c, (1.30, 1.27, 1.21)))
    c = k.mix(k.mul(east, k.sub(1.0, fore)), c, k.tint(c, (.98,1.01,1.05)))      # soaked granite under a street of lamps: grey, not tan
    c = k.mix(k.mul(k.mul(east, fore), .85), c, k.tint(c, k.mix(apron, (.96,.985,1.01), (.435,.450,.475))))      # brick that has stood in water since the afternoon: a shade darker and cooler under the film, and no more. The stall, the crates and the queue keep the lamps off most of it, so it has the sky to live on: darkened any further it goes dead
    c = k.mix(k.mul(k.mul(cl, outer_), k.lerp(k.m("MAXIMUM", wet, pud), .80, .30)), c, k.tint(c, (.55, .56, .585)))      # to either side of his boots even the brick that has drunk least is dark with rain
    over_ = k.mul(k.mul(k.mul(east, fore), k.sub(1.0, along_)), k.sub(1.0, apron))      # out of the door he looks across the walk, with the lit shops before him: the bricks there have drunk all evening too, and lie as dark as the yard
    c = k.mix(over_, c, k.tint(c, (.60, .61, .63)))
    drunk = k.mul(east, k.step(k.add(k.mul(k.noise(p, 1.15, 4, .58, .5), .78), k.mul(k.noise(p, 7.5, 3, .6), .22)), .45, .57))      # patches a yard wide, without an edge, where the ground has had its fill: smoother film all along the strip, and before the steps darker stone under it
    c = k.mix(k.mul(k.mul(drunk, fore), .60), c, k.tint(c, (.80,) * 3))
    soaked = k.mul(east, k.step(k.add(k.mul(k.noise(p, 1.15, 4, .58, .5), .78), k.mul(k.noise(p, 7.5, 3, .6), .22)), .34, .54))      # round every such patch the film thins out over the courses that still stand clear of it: broken, but shining all the way across the walk
    c = k.tint(c, k.mix(east, (1, 1, 1), (.95, 1.03, 1.13)))  # the lamps are amber enough: the stone itself is cold
    c = k.tint(c, k.mix(k.mul(still_, east), (1, 1, 1), (.96, 1.00, 1.05)))      # and by the kerb, where the film has come to rest, it lives on what stands in it
    c = k.mix(k.mul(lie_, .55), c, k.tint(c, (.55, .55, .56)))
    c = k.mix(gleam_, c, k.tint(c, (.52, .525, .54)))
    top_ = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .84, .992)
    sheen_ = k.mul(east, top_)                                # and what the film leaves bare is soaked stone, which shines by itself; on the tops only, or every chamfer would draw its brick in chalk
    out(k, bsdf(k, c, k.lerp(sheen_, k.lerp(agh, .74, .48), k.lerp(agh, .50, .30)), 0, k.bump(rel, 1.0, k.lerp(cl, .0036, .0056)), ior=1.45, coat=k.mul(k.mul(k.lerp(pud, k.lerp(wet, .92, 1.0), 1.0), k.sub(1.0, k.mul(k.mul(cl, k.sub(1.0, outer_)), .30))), k.lerp(k.mul(flood, .85), top_, 1.0)),      # chamfers drain: no mirror on them, but where the water stands over the brick
                coat_r=k.lerp(lie_, k.lerp(stand, k.lerp(pud, k.lerp(ribbon, k.lerp(soaked, k.lerp(wet, k.lerp(off, k.lerp(outer_, .130, .062), .085), k.lerp(cl, .060, k.lerp(outer_, .078, .046))), k.lerp(k.mul(cl, k.sub(1.0, outer_)), .034, .062)), .022), .020), k.lerp(along_, k.lerp(drunk, .110, .068), k.lerp(k.mul(east, apron), k.lerp(kerb_, k.lerp(k.mul(walk, side_), .022, .048), k.lerp(stand, .052, .026)), .024))), .030), coat_n=cn, coat_ior=k.lerp(east, k.lerp(off, k.lerp(cl, 1.42, k.lerp(outer_, 1.33, 1.52)), 1.52), k.lerp(along_, k.lerp(over_, 1.78, 1.62), k.lerp(gleam_, k.lerp(apron, 2.25, 1.90), 2.75))), spec=k.lerp(sheen_, k.lerp(off, .10, .30), k.lerp(over_, k.lerp(fore, .80, .74), .46))))      # through the film the stone itself mirrors next to nothing

    # sand/grout bed under the pavers: black, always holding water
    m, k = new("paver_bed")
    p = k.pos()
    g_ = k.img(gr("Concrete049"), k.map(p, 2.4))
    out(k, bsdf(k, k.mix(g_, (.006, .0055, .005), (.034, .028, .021)), .75, 0, k.bump(g_, .9, .006), coat=.55, coat_r=k.lerp(k.noise(p, 4, 3), .16, .34), coat_n=k.bump(k.add(k.noise(p, 26, 3), k.mul(g_, .5)), .8, .0016)))

    m, k = new("joint_silt")                                  # what fills the joints: wet sand and cement, black silt, moss where nobody walks, a bead of water lying in it
    p = k.pos()
    g_ = k.img(gr("Concrete049"), k.map(p, 5.2))
    n = k.noise(p, 3.1, 6, .68)
    c = k.mix(k.step(k.add(n, k.mul(k.sub(g_, .5), .3)), .36, .62), (.020, .018, .015), (.048, .042, .032))
    c = k.mix(k.mul(k.step(k.noise(p, 1.4, 5, .7), .56, .70), .75), c, (.018, .026, .009))
    wt = k.step(k.noise(p, 2.3, 5, .6, .4), .40, .60)
    # out on the footway before #408 the film over the bricks runs on across the joints wherever it stands (paver: the same noise, so the two are one water). Nothing of it within 2.4 m, and nothing indoors
    jx, jy, _ = k.xyz(p)
    low_ = k.mul(k.mul(closeup(k, 2.4, 4.4), k.mul(k.step(jx, -5.8, -4.4), k.mul(k.step(jy, 4.28, 4.05), k.step(jy, .30, .60)))), k.step(k.add(k.mul(k.noise(p, 1.6, 3, .55, .4), .62), k.mul(k.noise(p, 6.5, 4, .62), .24)), .30, .44))
    along_ = k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeNewGeometry").outputs["Incoming"])[0]), .62, .84)
    lie_ = k.mul(k.mul(k.mul(k.mul(closeup(k, 2.4, 4.4), k.mul(k.step(jx, -5.8, -4.4), k.step(jy, 4.28, 4.05))), along_), k.mul(k.step(jy, 2.60, 3.05), k.step(jx, 1.9, 1.1))), k.step(k.add(k.mul(k.noise(k.map(p, (.62, 1.15, 1), (2.3, 1.1, 0)), 1.0, 2, .50), .84), k.mul(k.noise(p, 7.5, 3, .6), .16)), .455, .535))      # the level sheets along the kerb (paver)
    low_ = k.m("MAXIMUM", low_, lie_)
    low_ = k.mul(low_, k.sub(1.0, k.mul(k.mul(k.mul(along_, closeup(k, 2.4, 4.4)), k.mul(k.mul(k.step(jy, 2.75, 3.00), k.step(jy, 4.28, 4.18)), k.mul(k.step(jx, -.9, -.4), k.step(jx, 3.7, 3.1)))), .62)))      # but on the kerb side they have run dry of it: dark troughs between the bricks
    level_ = tilted(k, k.bump(k.add(k.mul(k.noise(p, 4.2, 2, .5, .5), 1.6), k.mul(k.noise(p, 24, 3, .58, .5), .5)), 1.0, .0010, k.comb(0.0, 0.0, 1.0)), facing(k, k.mul(k.mul(along_, k.sub(1.0, lie_)), .17)), low_)
    out(k, bsdf(k, k.tint(c, k.mix(wt, (1, 1, 1), (.5, .5, .5))), .82, 0, k.bump(k.add(g_, k.noise(p, 130, 4, .7)), 1.0, .0030), coat=k.lerp(low_, k.lerp(wt, .25, 1.0), .94), coat_r=k.lerp(low_, k.lerp(wt, .22, .045), .046), coat_ior=k.lerp(low_, 1.5, 1.80),
                coat_n=k.n("ShaderNodeMix", {0: low_, 4: k.bump(k.noise(p, 34, 2), .6, .0012), 5: level_}, data_type="VECTOR").outputs[1], spec=.10))

    # tactile blister tiles: dyed-through yellow concrete, glazed with rain ----------------
    m, k = new("tactile")
    p = k.pos()
    tone = k.n("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    v = k.map(p, 1.9, (.37, .11, 0), (0, 0, .2))
    ag, agh = k.img(gr("Concrete049", "Diffuse"), v), k.img(gr("Concrete049"), v)
    n = k.noise(p, 4.6, 8, .70)
    c = k.mix(k.step(k.noise(p, 30, 5, .66), .28, .72), (.205, .116, .0125), (.300, .178, .0230))
    c = k.tint(c, k.mix(grey(k, ag, .05, .34), (.78, .74, .68), (1.14, 1.13, 1.09)))
    c = k.tint(c, k.mix(tone, (.76, .72, .66), (1.14, 1.10, 1.0)))
    pits = k.m("MAXIMUM", k.step(k.add(k.mul(k.noise(p, 72, 5, .74), .6), k.mul(agh, .4)), k.lerp(closeup(k), .455, .480), k.lerp(closeup(k), .410, .432)), k.step(k.noise(p, 34, 7, .76), .380, .345))                   # sand blown out of the surface, soot in the holes
    stud = k.step(k.xyz(k.obj())[2], .0008, .0038)            # the crowns are rubbed clean by soles and keep their colour; what is black gathers round their feet
    c = k.mix(k.mul(pits, k.lerp(stud, k.lerp(closeup(k), .52, .66), k.lerp(closeup(k), .22, .44))), c, (.026, .018, .010))
    c = k.tint(c, k.mix(stud, (.86, .83, .78), (1.07, 1.06, 1.03)))
    c = k.mix(k.step(n, .48, .68, 0, .50), c, (.052, .040, .020))
    chip = k.step(k.add(k.noise(p, 17, 8, .74), k.mul(k.sub(.5, agh), .10)), .615, .630)
    c = k.mix(chip, c, k.tint(ag, (.45, .38, .26)))
    tx, ty, _ = k.xyz(p)
    lowz = k.step(k.xyz(k.obj())[2], .0014, -.0006)          # water stands between the domes
    pool = k.mul(lowz, k.step(k.add(k.noise(p, 3.6, 5, .6), k.mul(k.step(tx, -.75, -1.45), .10)), .43, .52))
    c = k.mix(k.mul(pool, k.lerp(closeup(k), .66, .46)), c, k.tint(c, k.mix(closeup(k), (.24, .21, .16), (.40, .37, .31))))
    rel = k.sub(k.add(k.mul(agh, .45), k.mul(k.noise(p, 110, 4, .6), .28)), k.add(k.mul(pits, .55), k.mul(chip, 1.1)))
    film = k.add(k.mul(k.noise(p, 26, 2, .5, .5), 1.9), k.mul(k.noise(p, 84, 2, .45, .4), .62))      # rounded lenses of water: hard little glints, no frosting
    bead = k.mul(k.m("MAXIMUM", k.step(k.voro(p, 88), .34, .02), k.mul(k.step(k.voro(p, 180), .34, .02), .55)), k.mul(k.step(k.noise(p, 7.5, 4, .6), .40, .58), k.sub(1.0, pool)))
    cn = k.bump(k.add(k.lerp(pool, k.add(film, k.mul(rel, .20)), k.mul(film, .60)), k.mul(bead, 1.9)), 1.0, k.lerp(pool, .0017, .0010))
    cl = closeup(k)
    foot_ = k.mul(k.step(k.xyz(k.obj())[2], .0030, .0002), k.step(k.noise(p, 6.0, 4, .6, .3), .44, .60))
    damp_ = k.step(k.add(k.mul(k.noise(p, 3.1, 5, .62, .5), .75), k.mul(k.noise(p, 23, 3, .6), .25)), .500, .610)
    sz_ = k.xyz(k.obj())[2]
    rim_ = k.mul(k.mul(k.step(sz_, .0008, .0026), k.step(sz_, .0076, .0066)), k.step(k.noise(p, 13, 4, .62, .4), .28, .46))      # the shoulder of a dome keeps its film, in broken arcs; the crown is rubbed dry
    film_ = k.m("MAXIMUM", k.m("MAXIMUM", foot_, damp_), rim_)
    c = k.tint(c, k.mix(cl, (.62, .60, .57), (1, 1, 1)))      # from across the street a day of soles and tyres greys it
    cn = tilted(k, cn, facets(k, p, 190, 17), k.mul(k.mul(cl, k.sub(1.0, pool)), k.step(k.noise(p, 7.3, 4, .6), .38, .60, .08, .40)))
    # it climbs the feet of the domes and hangs in the joints, leaning all ways: here and there, a hand wide, it lies towards him, and there the tube over the balcony breaks up in it
    hang_ = k.mul(cl, k.step(k.add(k.mul(k.noise(p, 5.4, 4, .60, .7), .74), k.mul(k.noise(p, 31, 3, .6), .26)), .470, .600))
    # no varnish: what hangs there wets each grain of the sand by itself. Pits as fine as a grain break the skin, and between them it glitters in points
    sand_ = k.step(k.add(k.mul(k.noise(p, 330, 3, .74), .62), k.mul(k.voro(p, 260), .50)), .40, .64)
    cn = tilted(k, cn, k.n("ShaderNodeVectorMath", {0: chop(k, p, 64, .95), 1: (0.0, -.26, 0.0)}, operation="ADD").outputs[0], k.mul(hang_, .44))
    cn = tilted(k, cn, facets(k, p, 185, 26), k.mul(cl, k.mul(k.sub(1.0, pool), k.mul(k.sub(1.0, k.mul(rim_, .8)), k.lerp(hang_, .12, .20)))))
    film_ = k.m("MAXIMUM", film_, k.mul(hang_, .84))
    film_ = k.mul(film_, k.lerp(k.mul(cl, k.sub(1.0, pool)), 1.0, k.lerp(sand_, 1.0, k.lerp(k.m("MAXIMUM", hang_, rim_), .58, .96))))
    c = k.tint(c, k.mix(k.mul(cl, k.sub(1.0, pool)), (1, 1, 1), k.mix(sand_, (1.42, 1.39, 1.33), (1.08, 1.07, 1.03))))
    rel = k.sub(rel, k.mul(k.mul(cl, sand_), .18))
    c = k.mix(k.mul(k.mul(cl, k.mul(k.step(sz_, .0034, .0012), k.step(sz_, -.0002, .0006))), k.step(k.noise(p, 19, 5, .68, .2), .30, .56, .18, .58)), c, (.030, .021, .010))      # black grime packed round the foot of every dome, where no sole and no broom gets at it
    out(k, bsdf(k, c, k.lerp(agh, .74, .54), 0, k.bump(rel, .95, .0030), coat=k.m("MAXIMUM", k.lerp(pool, k.lerp(cl, .55, k.lerp(film_, .34, .96)), 1.0), k.mul(cl, bead)), coat_r=k.lerp(pool, k.lerp(cl, k.lerp(k.noise(p, 9, 4), .10, .16), k.lerp(film_, k.lerp(k.noise(p, 9, 4), .060, .120), k.lerp(k.noise(p, 9, 4), .020, .040))), .022), coat_n=cn, coat_ior=k.lerp(cl, 1.333, 1.70), spec=k.lerp(cl, .10, .26)))      # dyed concrete, opaque and dull as soap: the low spots, the feet of the domes and broken arcs of their shoulders hold a film that glistens, and a drop stands here and there

    # hazard-painted kerb: diagonal yellow/black, chipped to concrete ------------------
    for nm, haz in (("kerb_hazard", True), ("kerb", False)):
        m, k = new(nm)
        p = k.pos()
        x, y, z = k.xyz(p)
        v = k.map(p, .7)
        cc = k.tint(k.img(ph("chipped_concrete", "Diffuse"), v, True), (.40, .36, .31))
        h = k.img(ph("chipped_concrete", "Displacement"), v, True)
        t = k.add(k.mul(k.noise(p, 8, 7, .7, .3), .72), k.mul(k.noise(p, 30, 4), .28))
        g = k.noise(p, 3, 5)
        bare, stripe = 1.0, 0.0
        if haz:
            w = k.m("FRACT", k.mul(k.add(k.add(x, k.mul(y, -.95)), k.mul(z, .7)), 2.05))
            frayed_ = k.add(w, k.mul(k.sub(k.noise(p, 34, 6, .66), .5), .046))      # sixty years of repainting over flaking paint: no edge of a stripe runs straight for longer than a hand
            stripe = k.step(frayed_, .49, .505)
            brink_ = k.m("MAXIMUM", k.step(k.m("ABSOLUTE", k.sub(w, .4975)), .070, .010), k.step(k.m("ABSOLUTE", k.sub(k.m("FRACT", k.add(w, .5)), .5)), .070, .010))      # 1 along the edges of the stripes, where one coat ends on another and both let go
            pc = k.mix(stripe, k.mix(g, (.215, .112, .009), (.325, .178, .018)), k.mix(k.step(k.noise(p, 21, 5, .7), .34, .66), (.0120, .0118, .0115), (.0300, .0285, .0260)))      # and the black has weathered to the grey of slate
            chip = k.m("MAXIMUM", k.step(k.add(t, k.step(y, 4.215, 4.170, 0, .035)), .565, .577), k.mul(k.step(k.add(k.noise(p, 26, 7, .74), k.mul(k.sub(t, .5), .6)), .592, .606), .95))
            chip = k.m("MAXIMUM", chip, k.step(k.add(k.noise(p, 24, 6, .68), k.mul(brink_, .085)), .612, .624))      # bitten away in a few places, most on the footway side where feet and trolleys strike it, freckled everywhere
            pc = k.mix(k.step(k.noise(p, 12, 6, .7), .40, .68, 0, .72), pc, (.022, .016, .010))
            c = k.mix(chip, pc, cc)
            hh = k.add(k.mul(k.sub(1, chip), .8), k.mul(h, .7))
            v4, bare = k.map(p, 1.1, (.2, .7, 0)), chip
            c = k.mix(chip, pc, k.tint(k.img(hd("gravel_concrete_03", "Diffuse"), v4, True), (.78, .59, .39)))      # under the paint: broken, open-grained concrete that swallows the rain
            hh = k.add(hh, k.mul(chip, k.mul(k.img(hd("gravel_concrete_03"), v4, True), .8)))
        else:
            c, hh = k.mix(k.step(g, .4, .7, 0, .7), cc, (.025, .02, .016)), h
        wt_ = k.step(k.noise(p, 2.1, 4), .38, .6)
        out(k, bsdf(k, c, k.lerp(bare, k.lerp(wt_, .5, .30), .74) if haz else k.lerp(wt_, .5, .30), 0, k.bump(k.add(hh, k.mul(k.noise(p, 40, 4), .3)), .85, .005),
                    coat=k.mul(k.mul(k.lerp(wt_, .70, .98), k.lerp(bare, 1.0, .12)), k.lerp(stripe, 1.0, .74)) if haz else k.lerp(wt_, .65, .92), coat_r=k.lerp(stripe, k.lerp(k.noise(p, 11, 3), .020, .055), k.lerp(k.step(k.noise(p, 27, 4, .66), .40, .62), .30, .11)) if haz else k.lerp(k.noise(p, 11, 3), .035, .10), coat_ior=1.333 if haz else 1.42, spec=.10 if haz else None,
                    coat_n=tilted(k, k.bump(k.add(k.add(k.mul(k.noise(p, 34, 3, .55, .5), .80), k.mul(k.noise(p, 120, 2, .5), .62)), k.mul(hh, .22)), 1.0, .0019), facets(k, p, 230, 12 if haz else 26), k.mul(closeup(k), .25 if haz else .7))), disp=bounded(k, k.add(hh, k.mul(k.noise(p, 40, 4), .3)), .25, 1.45, .00065))

    m, k = new("kerb_broken")                                # the inside of a kerb stone, and the mortar at its foot: open-grained, sandy, warmer than the weathered skin. It drinks the rain: damp in the hollows, a film on it only here and there
    p = k.pos()
    v = k.map(p, 1.1, (.2, .7, 0))
    h = k.img(hd("gravel_concrete_03"), v, True)
    damp = k.step(k.add(k.mul(k.noise(p, 7, 5, .62, .2), .75), k.mul(h, .25)), .40, .60)
    c = k.tint(k.img(hd("gravel_concrete_03", "Diffuse"), v, True), (1.10, .80, .50))
    c = k.tint(c, k.mix(damp, (1, 1, 1), (.56, .52, .46)))
    c = k.mix(k.step(k.noise(p, 46, 6, .74), .58, .70, 0, .55), c, (.020, .016, .011))      # soot in the pores
    out(k, bsdf(k, c, k.lerp(damp, .84, .62), 0, k.bump(k.add(h, k.mul(k.noise(p, 120, 4, .7), .45)), .95, .0052), coat=k.lerp(damp, .06, .62), coat_r=k.lerp(k.noise(p, 11, 3), .09, .20), coat_ior=1.333, coat_n=k.bump(k.add(h, k.noise(p, 60, 3)), .9, .0026), spec=.14),
        disp=bounded(k, k.add(h, k.mul(k.noise(p, 40, 4), .3)), .25, 1.45, .00065))

    # corroded cast iron -------------------------------------------------------------
    for nm, lift in (("cast_iron", 1.0), ("cast_iron_wet", 1.0)):      # the wet one is the street drain: soaked black, a skin of rain running over it, its grain throwing sparks. The other is the wok and the hob
        m, k = new(nm)
        p = k.pos()
        a = k.step(k.noise(p, 9, 7, .7), .47, .68)
        lit = lambda q: tuple(x * lift for x in q)
        c = k.mix(k.mul(a, .5), lit((.013, .0125, .012)), k.mix(k.noise(p, 60, 3), lit((.050, .023, .012)), lit((.024, .014, .010))))
        gv = k.map(p, 2.6)
        c = k.mix(k.mul(k.step(k.noise(p, 5, 5, .7), .42, .60), .45), c, k.tint(k.img(ph("metal_grate_rusty", "Diffuse"), gv, True), lit((.15, .12, .105))))
        wet_ = nm == "cast_iron_wet"
        cn = k.bump(k.add(k.noise(p, 40, 4, .6, .5), k.mul(k.noise(p, 120, 2), .8)), 1.0, .0026 if wet_ else .0021)
        if wet_:
            cn = tilted(k, cn, facets(k, p, 240, 20), k.mul(closeup(k), .75))
        out(k, bsdf(k, c, k.lerp(a, .20, .50), k.lerp(a, .75, .05), k.bump(k.add(k.noise(p, 75, 6, .75), k.mul(k.img(ph("metal_grate_rusty", "Rough"), gv, True), .5)), .85, .0035), coat=.85 if wet_ else 1.0, coat_r=k.lerp(k.noise(p, 9, 3), .045, .095) if wet_ else k.lerp(k.noise(p, 9, 3), .025, .07), coat_ior=1.9 if wet_ else 1.6, coat_n=cn))
    m, k = new("iron_worn")                                 # the crowns of the raised letters on the drainage cover: the same pitted iron, rubbed grey by soles, a skin of rain in the pits
    p = k.pos()
    a = k.step(k.noise(p, 9, 7, .7), .47, .68)
    pit = k.step(k.noise(p, 150, 4, .7), .40, .60)
    c = k.mix(pit, (.026, .021, .018), (.125, .112, .100))
    c = k.mix(k.mul(a, .45), c, (.060, .032, .019))
    cn = k.bump(k.add(k.noise(p, 40, 4, .6, .5), k.mul(k.noise(p, 120, 2), .8)), 1.0, .0020)
    out(k, bsdf(k, c, k.lerp(pit, .55, .36), k.lerp(pit, .20, .80), k.bump(k.noise(p, 150, 5, .75), .8, .0022), coat=.80, coat_r=k.lerp(k.noise(p, 9, 3), .05, .10), coat_ior=1.7, coat_n=cn))
    m, k = new("pit")
    out(k, bsdf(k, (.004, .004, .004), .3))
    for nm, lo, hi, vn in (("leaf_y", (.30, .17, .014), (.56, .40, .050), (.62, .50, .16)), ("leaf_b", (.085, .026, .008), (.25, .090, .022), (.34, .17, .07))):
        m, k = new(nm)                                       # drowned leaf: midrib, side veins, brown rot from the edge in, one skin of water. UV runs along and across the blade
        p, uv = k.obj(), k.uv()
        t, s, _ = k.xyz(uv)
        a_ = k.m("ABSOLUTE", k.sub(s, .5))
        rib = k.step(a_, .040, .010)
        side_ = k.step(k.m("ABSOLUTE", k.sub(k.m("FRACT", k.sub(k.mul(t, 8.0), k.mul(a_, 5.2))), .5)), .10, .02)
        net = k.step(k.voro(k.map(uv, (34, 22, 1)), 1.0, feature="DISTANCE_TO_EDGE"), .10, .02)
        vein = k.m("MAXIMUM", rib, k.m("MAXIMUM", k.mul(side_, .75), k.mul(net, .30)))
        rot = k.step(k.add(k.mul(a_, .9), k.mul(k.noise(p, 90, 5, .7), .55)), .46, .72)
        c = k.mix(k.noise(p, 60, 4), lo, hi)
        c = k.mix(k.mul(rot, .8), c, tuple(x * .22 for x in lo)); c = k.mix(k.mul(vein, .55), c, vn)
        out(k, bsdf(k, c, .30, 0, k.bump(k.sub(k.mul(k.noise(p, 40, 3), .5), vein), .9, .0010), coat=1.0, coat_r=.03, coat_n=k.bump(k.noise(p, 55, 2), .6, .0012), sss=.05))


def build_arch():
    facade("render_a", (1.0, .92, .78), "concrete_wall_007", val=.98)
    facade("render_b", (.96, .91, .81), "concrete_wall_008", .36, .94, peel=.8)
    facade("render_c", (1.0, .90, .74), "concrete_wall_007", .50, .92, peel=.85)
    facade("render_dark", (.74, .68, .60), "concrete_wall_007", .5, .66, peel=.9)
    leak_decal("leak_soot", (.022, .018, .012), .60); leak_decal("leak_rust", (.110, .040, .012), .85)
    m, k = new("step_stone")                                # worn terrazzo steps under running rain: chipped, pale where feet have rubbed it, one moving sheet of water on every tread that lies deeper here than there and has no shore
    p = k.obj()
    v = k.map(p, .9)
    ag, agh = k.img(gr("Concrete049", "Diffuse"), v, True), k.img(gr("Concrete049"), v, True)
    up = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .55, .90)
    chip = k.xyz(k.voro(p, 95, "Color"))
    c = k.tint(ag, k.mix(k.noise(p, 2.2, 6, .68), (.32, .275, .222), (.78, .69, .555)))
    c = k.mix(k.step(chip[0], .60, .70, 0, k.lerp(up, .24, .22)), c, k.mix(chip[1], (.026, .020, .016), (.360, .280, .200)))      # terrazzo: every third chip tells, black or pale
    c = k.mix(k.mul(k.step(k.noise(p, 4.5, 7, .72), .47, .68), .40), c, (.016, .013, .009))
    run_ = k.mul(k.sub(1.0, up), k.step(k.noise(k.map(p, (9, 9, .7)), 1.0, 6, .66), .42, .62))
    c = k.mix(k.mul(run_, .72), c, (.012, .010, .007))
    c = k.mix(k.mul(k.sub(1.0, up), k.mul(k.step(k.noise(p, 6, 5), .48, .66), .5)), c, (.026, .032, .014))
    wave = k.add(k.add(k.mul(k.noise(p, 5.5, 3, .5, .4), 1.5), k.mul(k.noise(p, 21, 3, .55, .5), .62)), k.mul(k.noise(p, 78, 3, .55, .4), .16))
    drop = k.step(k.voro(p, 58), .22, .02)
    pool = k.step(k.add(k.mul(k.noise(p, 2.6, 4), .7), k.mul(agh, .3)), .40, .56)
    c = k.tint(c, k.mix(up, (.94, .94, .94), (.70, .705, .70))); c = k.mix(k.mul(k.mul(pool, up), .46), c, k.tint(c, (.36, .345, .32)))      # soaked under the deeper water: dark stone with the street lying in it
    grit = k.sub(k.mul(k.voro(p, 95), -.9), k.mul(k.step(k.noise(p, 17, 6, .74), .585, .625), 1.3))      # the aggregate stands out of the cement on treads and risers alike, and bites are gone from both
    c = k.mix(k.mul(k.step(k.noise(p, 17, 6, .74), .590, .620), k.lerp(up, .72, .34)), c, k.mix(chip[2], (.014, .011, .008), (.190, .150, .106)))
    face = k.sub(1.0, up)                                     # the risers: cement kicked pale in a hundred places, wet black between, no two spans of them alike
    c = k.mix(k.mul(k.mul(face, k.step(k.add(k.mul(k.noise(p, 8.5, 6, .72, .5), .72), k.mul(k.noise(p, 41, 4, .7), .28)), .48, .62)), .72), c, k.tint(ag, k.mix(k.noise(p, 23, 4, .7), (.36, .32, .255), (1.60, 1.42, 1.14))))
    tong = k.step(k.add(k.mul(k.noise(k.map(p, (8.0, 8.0, 1.5)), 1.0, 6, .68, .4), .75), k.mul(k.noise(p, 15, 4, .66), .25)), .43, .53)      # rain hangs down them in black tongues a hand wide
    c = k.mix(k.mul(k.mul(face, tong), .95), c, (.0085, .0080, .0064))
    nose = k.mul(k.step(k.n("ShaderNodeNewGeometry").outputs["Pointiness"], .512, .555), k.step(k.noise(p, 14, 5, .7), .30, .52))      # and the nosing every sole has polished: pale, and the first thing on the flight to catch a lamp
    c = k.mix(k.mul(nose, .40), c, k.tint(ag, (1.30, 1.18, .98)))
    cn = k.bump(k.add(k.add(wave, k.mul(drop, 1.5)), k.add(k.mul(k.mul(agh, k.sub(1.0, pool)), .14), k.mul(k.mul(grit, face), .55))), 1.0, k.lerp(up, .0024, .0010))
    out(k, bsdf(k, c, k.lerp(agh, .62, .42), 0, k.bump(k.add(k.add(agh, k.mul(k.noise(p, 30, 5, .7), .6)), k.mul(grit, k.lerp(up, .9, .45))), 1.0, .0036), coat=k.lerp(up, .80, 1.0), coat_r=k.lerp(nose, k.lerp(up, k.lerp(pool, .050, .014), k.lerp(pool, .036, .013)), .016), coat_n=cn, coat_ior=k.lerp(up, 1.55, 2.10)))
    pbr("hall_wall", "beige_wall_001", .5, (1.0, .72, .34), .7, 0, .7, .30, 0, (.16, .085, .03), val=1.0)
    pbr("room_wall", "beige_wall_001", .5, (1.0, .84, .62), .9, 0, .6, .12, 0, (.18, .11, .05), val=.95)
    pbr("ceiling", "beige_wall_001", .4, (1.0, .88, .64), .9, 0, .5, .25, 0, (.2, .12, .05), val=.9)
    pbr("wood_floor", "old_wood_floor", .45, (.9, .72, .55), .7, 0, .8)
    pbr("wood_dark", "dark_wooden_planks", .7, (.8, .56, .4), .7, 0, .8)
    pbr("brick", "brick_wall_001", .62, (.80, .42, .30), .8, 0, 1.4, .35, .3)

    # celadon 2 cm mosaic; where it has spalled down to the brick the wall itself is broken open (modules/home.py), nothing of that is painted ---------------------------------
    for nm, pale in (("mosaic", 1.0), ("mosaic_plain", 1.0), ("mosaic_porch", 1.45)):      # out of the rain, the cheek of the porch keeps its paler glaze
        m, k = new(nm)
        p = k.obj()
        x, y, z = k.xyz(p)
        geoN = k.xyz(k.n("ShaderNodeTexCoord").outputs["Normal"])
        side = k.m("GREATER_THAN", k.m("ABSOLUTE", geoN[0]), .7)
        uvv = k.comb(k.lerp(side, x, y), z, 0)
        br = k.n("ShaderNodeTexBrick", {"Vector": uvv, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1.0,
                 "Mortar Size": .0015 if nm == "mosaic" else .0011, "Mortar Smooth": .15, "Brick Width": .0225, "Row Height": .0225}, offset=0.0, squash=1.0)
        cell = k.n("ShaderNodeTexWhiteNoise", {"Vector": k.n("ShaderNodeVectorMath", {0: k.map(uvv, 1 / .0225)}, operation="FLOOR").outputs[0]}, noise_dimensions="3D").outputs
        rv, rc = cell[0], k.xyz(cell[1])
        tile = k.mix(k.step(rv, .04, .96), (.113, .182, .096), (.212, .289, .163))      # one firing, near enough: they differ as neighbours do and not like a chessboard
        tile = k.tint(tile, k.mix(k.step(k.add(k.mul(k.noise(p, 135, 5, .78), .62), k.mul(k.noise(p, 430, 2, .6), .38)), .33, .67), (.44, .47, .44), (1.60, 1.56, 1.58)))      # fired glass is never one flat colour: clouds, pinholes and seeds in every tile
        tile = k.mix(k.step(rc[1], .90, .92, 0, .33), tile, (.420, .430, .285))
        tile = k.mix(k.step(rc[2], .92, .94, 0, .42), tile, (.080, .128, .080))
        mort = br.outputs["Fac"]
        c = k.mix(mort, tile, k.mix(k.step(k.add(k.mul(k.noise(p, 3.1, 5, .66), .74), k.mul(k.noise(p, 38, 4, .7), .26)), .43, .57), (.020, .018, .012), (.310, .272, .192)))      # the pointing is black where water runs and still pale where it does not
        lost = k.step(k.add(k.noise(p, 2.4, 6, .7), k.mul(rv, .16)), .735, .742)
        c = k.mix(lost, c, (.17, .145, .11))
        sv = k.map(p, (3.0, 3.0, .13))
        st = k.m("MAXIMUM", k.step(k.noise(sv, 2.2, 6, .62), .47, .74), k.mul(k.step(z, .95, .05), k.step(k.noise(p, 3, 5), .28, .55)))
        c = k.mix(k.mul(st, .36), c, (.034, .032, .018))
        pu_ = k.lerp(side, x, y); px_ = k.mul(k.lerp(.55, pu_, k.mul(k.m("ROUND", k.mul(pu_, 1 / .0225)), .0225)), 15.0); ci_ = k.m("FLOOR", px_)
        rn_ = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(ci_, 7.1, 0)}, noise_dimensions="3D").outputs[1])
        wob_ = k.mul(k.sub(k.noise(k.map(p, (2.2, 2.2, 5.5)), 1.0, 4), .5), .9)
        cen_ = k.m("ABSOLUTE", k.add(k.sub(k.m("FRACT", px_), .5), wob_))
        for top_, ln_ in ((3.88, 1.9), (2.96, 1.5), (1.24, 1.05)):      # weeps start under the string course, the lintel line and at the very drip of the sills; each has its own length, narrows on the way down and dies in a bead
            dn_ = k.sub(top_, z)
            reach_ = k.mul(k.pow(rn_[0], 1.7), ln_)
            dr_ = k.mul(k.mul(k.step(dn_, 0.0, .04), k.step(dn_, k.add(reach_, .06), reach_)), k.step(cen_, k.lerp(k.step(dn_, 0.0, reach_), .46, .07), .02))
            c = k.mix(k.mul(k.mul(dr_, k.step(rn_[1], .34, .38)), .70), c, k.mix(rn_[2], (.010, .013, .006), (.030, .037, .012)))
        damp = k.step(k.add(z, k.mul(k.noise(k.map(p, (1, 1, .45)), 3.4, 7, .68), -1.25)), .16, -.26)      # rising damp and algae above the pavement
        c = k.mix(k.mul(k.mul(k.mul(k.step(z, .52, 1.18), k.step(z, 1.262, 1.232)), k.step(k.noise(k.map(p, (1, 1, .22)), 5.5, 6, .68), .42, .66)), .26), c, (.016, .017, .010))      # soot and moss washed down from under the sill
        c = k.mix(k.mul(damp, k.lerp(mort, .34, .40) if nm == "mosaic" else .38), c, k.mix(k.noise(p, 14, 4), (.016, .021, .010), (.050, .054, .028)))
        # moss and black slime where the wall never dries: a tidemark along the foot of it, long tongues down from the sills and behind the feet of the downpipes
        u_ = k.lerp(side, x, y)
        tongue = k.noise(k.map(k.comb(u_, z, 0), (7.5, .62, 1)), 1.0, 7, .70, .4)
        pipe_ = k.step(k.m("MINIMUM", k.m("ABSOLUTE", k.sub(x, 1.50)), k.m("ABSOLUTE", k.add(x, 2.225))), .42, .08)
        lick_ = k.noise(k.map(k.comb(u_, z, 0), (11.0, .80, 1), (3.7, 0, 0)), 1.0, 5, .66, .5)      # and between them the glaze is still whole, and wet
        wick_ = k.m("MAXIMUM", k.mul(k.step(k.add(z, k.mul(k.sub(tongue, .5), -2.1)), .74, .08), k.lerp(k.step(lick_, .40, .58), k.step(z, .34, .06), 1.0)), k.m("MAXIMUM", k.mul(k.mul(k.step(tongue, .44, .58), k.step(z, .30, 1.20)), k.step(z, 1.265, 1.235)), k.mul(k.mul(pipe_, k.step(tongue, .38, .60)), k.step(z, 1.70, .35))))
        moss = k.mul(k.mul(wick_, k.sub(1.0, side)), k.step(k.add(k.mul(k.noise(p, 21, 6, .74), .7), k.mul(mort, .20)), .21, .37))
        c = k.mix(k.mul(moss, k.lerp(mort, .58, .62) if nm == "mosaic" else .59), c, k.mix(k.step(k.noise(p, 90, 4, .7), .40, .66), (.0085, .0105, .0050), (.050, .058, .016)))
        # the last hand's breadths over the pavement: what every shoe, wheel and gutter has splashed up it for sixty years, near black at the bottom and torn along its upper edge, single splashes above that
        rise_ = k.add(z, k.add(k.mul(k.sub(k.noise(k.map(k.comb(u_, z, 0), (1, .55, 1)), 6.5, 6, .70, .3), .5), -.62), k.mul(k.sub(k.noise(p, 34, 5, .72), .5), -.16)))
        if nm == "mosaic":                                    # what comes out of the feet of the downpipes kicks up off the paving and dries on the wall in lopsided fans, further out to the side the water runs
            fans_ = None
            for x0_, left_, right_, high_ in ((1.50, .20, .62, .24), (-2.225, .50, .24, .22)):
                e_ = k.sub(x, x0_)
                f_ = k.mul(k.mul(k.step(e_, -left_, 0.0), k.step(e_, right_, 0.0)), high_)
                fans_ = f_ if fans_ is None else k.m("MAXIMUM", fans_, f_)
            rise_ = k.sub(rise_, k.mul(k.mul(fans_, k.sub(1.0, side)), k.lerp(k.noise(k.map(k.comb(u_, z, 0), (1, .30, 1)), 13, 4, .64, .3), .35, 1.45)))
            rise_ = k.add(rise_, k.mul(k.sub(k.noise(k.comb(u_, 4.7, 0), 1.35, 2, .5), .5), .22))      # and along the rest of it the tidemark stands a hand higher here than there
        mud_ = k.m("MAXIMUM", k.step(rise_, .270, .085), k.mul(k.mul(k.step(voro2(k, k.comb(u_, z, 0), 24), .26, .12), k.m("GREATER_THAN", k.xyz(voro2(k, k.comb(u_, z, 0), 24, "Color"))[0], .55)), k.step(z, .52, .20)))
        c = k.mix(k.mul(mud_, k.lerp(mort, .58 if nm == "mosaic" else .72, .84)), c, k.mix(k.step(k.noise(p, 60, 4, .7), .44, .66), (.0085, .0080, .0055), (.030, .029, .015)))
        c = k.mix(k.mul(k.step(k.noise(p, .8, 4), .45, .7), .45), c, k.tint(c, (.75, .62, .40)))
        if nm == "mosaic":                                    # between the door and the downpipes, over a man's waist, the lamp of #408 rakes the wall: sixty years of rain off the string course have drawn it with grey, upright and uneven. It ends short of the pipes
            bay_ = k.mul(k.mul(k.step(x, .10, .24), k.step(x, 1.35, 1.20)), k.mul(k.step(z, 1.20, 1.55), k.step(z, 3.60, 3.00)))
            wash_ = k.step(k.add(k.mul(k.noise(k.map(p, (7.0, 7.0, .34)), 1.5, 6, .66, .3), .78), k.mul(k.noise(p, 9, 5, .70), .22)), .43, .60)
            c = k.mix(k.mul(k.mul(bay_, k.lerp(wash_, .12, 1.0)), .68), c, k.tint(c, (.42, .41, .38)))
            plume_ = k.mul(k.mul(k.mul(k.step(x, 1.72, 2.05), k.step(x, 3.02, 2.80)), k.step(z, .62, .30)), k.step(k.add(k.mul(k.noise(k.map(k.comb(u_, z, 0), (9.0, .70, 1), (1.3, 0, 0)), 1.0, 6, .68, .4), .8), k.mul(k.noise(p, 30, 4, .7), .2)), .40, .58))      # under the broken place the wall is never dry: the bricks let go by the day what they drink by night, and moss hangs down from them
            splash_ = k.mul(k.mul(k.step(fans_, .03, .12), k.sub(1.0, side)), k.mul(k.step(rise_, .34, .22), k.step(k.add(k.mul(k.noise(k.map(k.comb(u_, z, 0), (1, .6, 1)), 17, 6, .74, .6), .7), k.mul(k.noise(p, 70, 4, .7), .3)), .48, .62)))      # grit out of the gutter, dried pale on the black
            c = k.mix(k.mul(splash_, .80), c, k.mix(k.noise(p, 90, 3), (.062, .046, .028), (.165, .128, .084)))
            c = k.mix(k.mul(plume_, k.lerp(mort, .50, .72)), c, k.mix(k.step(k.noise(p, 75, 4, .7), .40, .66), (.0080, .0095, .0045), (.036, .046, .014)))
            c = k.mix(k.mul(k.mul(mort, bay_), .55), c, (.021, .020, .014))      # the lamp washes the glaze pale, not the joints: they lie back from it and hold water
            dry_ = k.mul(k.mul(mort, k.step(z, 1.30, 1.16)), k.sub(1.0, k.m("ADD", k.m("ADD", k.mul(moss, .8), mud_), damp, clamp=True)))
            c = k.mix(k.mul(dry_, k.step(k.noise(p, 2.6, 5, .66, .4), .46, .66, .10, .55)), c, (.240, .222, .170))      # the pointing under the sill still shows pale wherever no wet hangs over it
            c = k.tint(c, k.mix(k.mul(k.step(z, 1.30, 1.16), k.sub(1.0, mort)), (1, 1, 1), k.mix(rc[2], (.72, .75, .84), (1.42, 1.46, 1.58))))      # and glaze against glaze: one tile drinks, the next has kept its skin
            c = k.tint(c, (.690, .820, .840))                  # out in the rain the glaze is soaked: a deeper, colder emerald. The glaze only: the cheek of the porch keeps its warmth
        ht = k.m("SUBTRACT", k.sub(1.0, k.mul(mort, .9)), k.mul(lost, .9))
        rough = k.lerp(k.m("MAXIMUM", mort, lost), k.lerp(rc[0], .08, .30), .75)
        # every tile set by hand at its own slight angle, rain sheeting over the glaze: they catch the street one by one
        film, bd = runs(k, k.map(p, .9))
        low_ = k.step(k.add(z, k.mul(k.sub(k.noise(p, 4.0, 4, .6), .5), .30)), 1.34, 1.16) if nm == "mosaic" else 0.0      # under the sill, where no lamp but the street reaches: no two tiles lie in one plane any more
        set_ = k.n("ShaderNodeVectorMath", {0: cell[1], 1: (.20, .20, .20), 2: (-.10, -.10, -.10)}, operation="MULTIPLY_ADD").outputs[0]
        gl_ = k.sub(1.0, k.m("MAXIMUM", mort, lost))
        cn = tilted(k, k.bump(k.add(k.add(k.mul(bd, 1.0), k.mul(ht, .55)), k.mul(k.noise(p, 150, 3, .6), .35)), .9, .0026), set_, k.mul(gl_, k.lerp(low_, 1.0, 2.05)) if nm == "mosaic" else gl_)
        out(k, bsdf(k, k.tint(c, k.mix(rc[1], (.93 * pale,) * 3, (1.07 * pale,) * 3)), rough, 0, k.bump(k.add(ht, k.mul(k.noise(p, 210, 4, .7), .22)), .9, .0016), coat=k.mul(gl_, k.lerp(k.m("MAXIMUM", k.mul(k.m("MAXIMUM", film, st), .6), moss), 1.0, .85)), coat_r=k.lerp(low_, k.lerp(rc[0], .026, .072), k.lerp(k.step(rc[0], .50, .74), .012, .105)) if nm == "mosaic" else k.lerp(rc[0], .026, .072), coat_n=cn, coat_ior=k.lerp(low_, 1.6, 1.72) if nm == "mosaic" else 1.6))

    # hallway floor: small cream tiles with dark inserts
    m, k = new("hall_floor")
    p = k.obj()
    x, y, z = k.xyz(p)
    cu = k.map(p, 1 / .075)
    ch = k.n("ShaderNodeTexBrick", {"Vector": k.comb(x, y, 0), "Color1": (.50, .38, .20, 1), "Color2": (.42, .30, .15, 1), "Mortar": (.10, .07, .035, 1), "Scale": 1, "Mortar Size": .0025, "Brick Width": .075, "Row Height": .075}, offset=0.0)
    fr = k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: cu, 1: (.5, .5, 0)}, operation="ADD").outputs[0]}, operation="FRACTION").outputs[0]
    fx, fy, _ = k.xyz(fr)
    dd = k.add(k.m("ABSOLUTE", k.sub(fx, .5)), k.m("ABSOLUTE", k.sub(fy, .5)))
    cell = k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeVectorMath", {0: cu, 1: (.5, .5, 0)}, operation="ADD").outputs[0]}, operation="FLOOR").outputs[0]
    cx, cy, _ = k.xyz(cell)
    odd = k.m("GREATER_THAN", k.m("FLOORED_MODULO", k.add(cx, cy), 2.0), .5)
    ins = k.mul(k.step(dd, .27, .25), odd)
    c = k.mix(ins, ch.outputs[0], (.045, .035, .022))
    c = k.mix(k.step(k.noise(p, 2.2, 6, .65), .42, .75, 0, .6), c, (.07, .042, .018))
    out(k, bsdf(k, c, k.lerp(k.noise(p, 5, 4), .14, .42), 0, k.bump(ch.outputs["Fac"], -.5, .002)))

    rust("steel_rust", (.088, .037, .020), (.024, .017, .013), .56)
    rust("steel_dark", (.10, .045, .025), (.016, .013, .012), .42, .35)
    rust("steel_case", (.030, .0165, .0105), (.0135, .0120, .0112), .40, .34)
    door_paint("door_green", (.0520, .1320, .0720), (0, .125, .905, 1.03), (0, .24, .92, 1.16, 2.10, 2.26), .614, head=.328, packed=.2, crisp=.0042, edge_wear=.5, brush=(.44, 1.68), soil=(.26, .27), primer=.046, clump=.72, arris=1.0, low=1.0, grain=1.0)
    door_paint("door_green_p", (.0195, .0600, .0375), (0, .125, .755, .88), (0, .24, .92, 1.16, 2.10, 2.26), .580)      # the street-side leaf has had more weather
    door_paint("door_green_b", (.0165, .0510, .0315), (0, .055, .340, .395), (0, .20, .88, 1.08, 2.17, 2.29), .640)
    paint_chip("frame_green", (.0150, .048, .031), (.20, .14, .08), (.10, .04, .02), chips=.585, scale=5.5, edge_wear=.35)
    paint_chip("rail_black", (.012, .012, .012), (.14, .052, .022), (.20, .080, .03), .54, .22, 9)
    paint_chip("pipe_cream", (.33, .27, .185), (.15, .062, .025), (.10, .038, .016), .565, .45, 6, sockets=(.35, 1.55))
    paint_chip("pipe_grey", (.16, .14, .115), (.13, .055, .024), (.09, .035, .015), .55, .45, 6)
    paint_chip("metal_box", (.20, .165, .115), (.12, .06, .03), (.09, .036, .016), .595, .34, 7)
    paint_chip("mail_brown", (.105, .078, .048), (.17, .10, .05), (.07, .03, .015), .60, .34, 7)
    paint_chip("mail_porch", (.19, .16, .12), (.17, .10, .05), (.13, .050, .020), .575, .44, 7)      # the boxes on the porch: the same enamel weathered to a grey brown, rust at every lip
    paint_chip("window_frame", (.19, .155, .11), (.12, .055, .03), (.07, .03, .015), .56, .45, 9)
    paint_chip("shutter", (.13, .11, .09), (.12, .055, .03), (.07, .03, .015), .57, .45, 5)
    paint_chip("rail_yellow", (.52, .30, .018), (.10, .045, .02), (.05, .022, .012), .565, .25, 8)
    paint_chip("rail_blk2", (.010, .010, .010), (.12, .05, .02), (.09, .04, .02), .585, .25, 8)
    simple("bronze_dark", (.075, .046, .022), .42, .85, .5, 18, .4)
    m, k = new("spall_edge")
    p = k.obj()
    c = k.mix(k.step(k.noise(p, 26, 6, .74), .32, .68), (.125, .106, .080), (.235, .196, .144))
    c = k.mix(k.step(k.noise(p, 9, 6, .7), .40, .62, 0, .42), c, (.016, .014, .010))      # raked out and wet, sooty in patches; what broke last is still pale
    sog_ = k.step(k.add(k.mul(k.noise(p, 7.5, 5, .66, .3), .72), k.mul(k.noise(p, 33, 4, .7), .28)), .40, .58)      # the raw edge drinks what runs down the glaze: a skin of it here and there, with the lamps in it
    c = k.mix(k.mul(sog_, .45), c, k.tint(c, (.52, .50, .48)))
    hs_ = k.add(k.noise(p, 90, 5, .7), k.mul(k.voro(p, 160), .45))
    out(k, bsdf(k, c, k.lerp(sog_, .80, .52), 0, k.bump(hs_, 1.0, .005), coat=k.mul(sog_, .72), coat_r=.11, coat_n=k.bump(hs_, .8, .0022)), disp=bounded(k, k.add(k.noise(p, 90, 5, .7), k.mul(k.voro(p, 160), .8)), .45, 1.10, .00075))
    m, k = new("brick_solid")                                # common reds with their faces blown: craters, dragged clay, soot, and rain soaking down from the course above
    p = k.obj()
    x, y, z = k.xyz(p)
    tone = k.xyz(k.voro(k.map(p, (4.6, .01, 13.8)), 1.0, "Color", rand=.6))
    bw, bh = k.map(k.uv(), 1.05, (.13, .28, 0)), k.map(k.uv(), 1.9, (.41, .07, 0))
    g4 = k.img(hd("gravel_concrete_03"), bh)                 # 4K broken concrete: the grit of a face that has spalled
    fired_ = k.mul(k.step(k.add(k.mul(k.noise(p, 11, 6, .72, .9), .72), k.mul(k.noise(p, 52, 4, .7), .28)), .435, .645), k.step(k.img(gr("Concrete049"), bw), .64, .76, .45, 1.0))      # clouds of the kiln and grit in them. Nothing photographed off a wall: a scan of brickwork brings its own joints along, and they stood across these bricks as a second, paler bond
    crag = k.add(k.mul(k.m("ABSOLUTE", k.sub(k.noise(p, 34, 7, .74, .6), .5)), 2.6), k.mul(k.voro(p, 58, feature="SMOOTH_F1"), .55))      # ridges and bitten hollows
    c = k.tint(k.mix(k.step(tone[0], .10, .90), (.226, .072, .044), (.500, .176, .110)), k.mix(fired_, (.34, .30, .28), (1.55, 1.42, 1.32)))
    c = k.tint(c, k.mix(k.step(k.noise(p, 120, 6, .78), .34, .66), (.58, .56, .54), (1.44, 1.40, 1.36)))      # sand and burnt grog in the clay
    c = k.mix(k.step(crag, .36, .10, 0, .52), c, (.032, .013, .009))
    c = k.mix(k.step(k.noise(p, 12, 6, .7), .48, .72, 0, .46), c, (.034, .026, .020))
    c = k.mix(k.step(k.noise(p, 30, 5, .7), .64, .72, 0, .45), c, (.20, .165, .125))
    soak_ = k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, .16)), 13, 5, .66), .75), k.mul(tone[1], .25)), .42, .60)      # some bricks drink, others do not
    foot_ = k.step(k.add(z, k.mul(k.sub(k.noise(k.map(p, (1, 1, .5)), 5.5, 6, .68), .5), -.55)), .74, .34)      # and all of them towards the pavement, where the wall draws the wet up: near black there, a little green
    c = k.mix(k.mul(soak_, .48), c, k.tint(c, (.46, .45, .45)))
    c = k.mix(k.mul(foot_, .62), c, k.tint(c, (.40, .43, .42)))
    high_ = k.step(k.add(z, k.mul(k.sub(k.noise(p, 7, 4, .6), .5), .16)), .60, .76)      # the upper courses, that the lamps find first: as wet as the rest, a damp maroon and no bright orange
    c = k.tint(c, k.mix(high_, (1, 1, 1), (.70, .64, .70)))
    hb = k.add(k.add(k.mul(crag, .62), k.mul(k.noise(p, 95, 5, .74), .62)), k.add(k.sub(k.mul(k.img(gr("Concrete049"), bw), .86), .30), k.mul(g4, .55)))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", soak_, foot_), .80, .46), 0, k.bump(hb, 1.0, .0074), coat=k.mul(k.m("MAXIMUM", soak_, foot_), .62), coat_r=.15, coat_n=k.bump(k.add(hb, k.mul(k.noise(p, 70, 3), .4)), .8, .0030)), disp=bounded(k, hb, .75, 1.75, .00075))
    simple("brass", (.52, .34, .12), .32, 1.0, .55, 22, .3)
    # the wall lamps of #408: lacquered brass gone to old bronze-brown since it was last polished, darker still in every hollow, rubbed back to metal along the rolled rims; satin, so that the lamp lies on it broad and brown and not as a yellow stripe on black
    m, k = new("brass_sconce")
    p = k.obj()
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    deep, high = k.step(pt, .492, .455), k.mul(k.step(pt, .512, .560), k.step(k.noise(p, 34, 5, .7), .30, .56))
    tarn = k.step(k.add(k.mul(k.noise(p, 17, 6, .72), .66), k.mul(k.noise(p, 85, 4, .7), .34)), .40, .62)
    c = k.mix(tarn, (.290, .158, .053), (.142, .073, .026))
    c = k.mix(k.mul(deep, .70), c, (.048, .024, .010)); c = k.mix(k.mul(high, .55), c, (.520, .315, .115))
    out(k, bsdf(k, c, k.lerp(high, k.lerp(tarn, .38, .50), .32), k.lerp(k.m("MAXIMUM", tarn, deep), 1.0, .86), k.bump(k.add(k.mul(k.noise(p, 60, 5, .7), .6), k.mul(k.noise(p, 230, 3, .6), .25)), .55, .0007)))
    # the feet of the two table lamps: turned brass that is still gone over with a cloth
    m, k = new("brass_lamp")
    p = k.obj()
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    deep, tarn = k.step(pt, .490, .445), k.step(k.add(k.mul(k.noise(p, 15, 6, .7), .7), k.mul(k.noise(p, 70, 4, .7), .3)), .48, .70)
    c = k.mix(k.mul(tarn, .45), (.700, .440, .155), (.400, .225, .078)); c = k.mix(k.mul(deep, .75), c, (.150, .078, .028))
    out(k, bsdf(k, c, k.lerp(tarn, .27, .40), 1.0, k.bump(k.noise(p, 120, 4, .6), .25, .0004)))
    glass("glass_post", (.80, .86, .84), .05, 0, .25)
    simple("rivet", (.11, .085, .070), .40, .75, .5, 40, .4, .3)
    simple("brass_dull", (.58, .36, .12), .38, .35, .45, 22, .3)
    m, k = new("brass_bright")                               # lock plate, hinges and house numbers: brushed brass nobody has polished since it was screwed on, brown in the corners, olive where the wet stands, still yellow where fingers pass
    p = k.obj()
    z = k.xyz(p)[2]
    leaf = k.step(z, .16, .24)                                # on the door (the numbers have their own axes, no taller than this): the plate every hand has greased is dimmer than the figures one reads from the street
    brush = k.noise(k.map(p, (9, 9, 420)), 1.0, 4, .72)
    tarn = k.step(k.add(k.add(k.mul(k.noise(p, 26, 6, .74), .62), k.mul(k.noise(p, 95, 4, .7), .26)), k.mul(leaf, .10)), .40, .62)
    c = k.mix(k.lerp(leaf, .72, .52), (.80, .50, .165), k.mix(leaf, (.205, .118, .042), (.300, .182, .066)))      # the figures have gone to old bronze under their lamp
    c = k.tint(c, k.mix(k.step(brush, .34, .66), (.78, .77, .74), (1.20, 1.18, 1.14)))
    c = k.mix(k.mul(tarn, k.lerp(leaf, .70, .74)), c, k.mix(k.step(k.noise(p, 13, 5, .7), .42, .62), (.092, .054, .022), (.082, .074, .038)))
    out(k, bsdf(k, c, k.lerp(tarn, k.lerp(brush, .26, .40), .62), k.lerp(tarn, k.lerp(leaf, .60, .90), .55), k.bump(k.add(k.mul(brush, .55), k.mul(k.noise(p, 70, 5, .7), .6)), .55, k.lerp(leaf, .0011, .00028))))      # the plate is pressed sheet, smooth under its tarnish; only the cast figures have a skin
    simple("chrome", (.66, .66, .66), .10, 1.0, .12, 12); simple("chrome_dull", (.52, .51, .50), .18, 1.0, .25, 10); simple("chrome_satin", (.86, .84, .80), .36, .55, .15, 12)
    simple("alu", (.42, .41, .39), .34, 1.0, .35, 9, .15)
    simple("black_plastic", (.018, .018, .018), .38, 0, .3, 20, .2)
    simple("cable", (.010, .009, .009), .42)
    simple("lamp_shade", (.62, .42, .18), .8, emit=(1, .50, .15), estr=1.7)
    simple("plaster_white", (.42, .38, .32), .7, 0, .5, 3, .3)
    glass("win_dark", (.10, .10, .11), .03, 0, .10)
    glass("win_shop", (.86, .90, .88), .02, 0, .015)
    glass("win_wire", (.62, .60, .44), .25, .9, .35)
    # street window from inside and out: clean pane, runs of rain that scatter a little light
    m, k = new("win_rain")
    p = k.obj()
    run = k.mul(k.step(k.voro(k.map(p, (1, 1, .055)), 60), .30, .08), k.step(k.noise(k.map(p, (6, 6, .8)), 2.0, 3), .40, .62))
    run = k.m("MAXIMUM", run, k.mul(k.step(k.noise(k.map(p, (74, 74, 1.6), (.3, 0, .7)), 1.0, 4, .66), .56, .70), .55))      # and between them the thin threads the last ones left, straight down
    w = run                                                   # only the film the runs leave: the drops themselves are real (core/water.py)
    ent = k.sub(1.0, k.n("ShaderNodeNewGeometry").outputs["Backfacing"])
    fr = k.mul(k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0], ent), .10)
    n = k.bump(k.add(run, k.mul(k.noise(k.map(p, (40, 40, 1.1)), 1.0, 3, .6), .35)), .8, .0015)      # what runs down is a lens too: a sign behind it is drawn out into upright threads
    b = k.n("ShaderNodeMixShader", {0: k.add(.010, k.mul(w, .18)), 1: k.n("ShaderNodeBsdfPrincipled", {"Base Color": k.mix(w, (.95, .96, .94), (.80, .82, .82)), "Roughness": k.mul(w, .10), "IOR": 1.08, "Transmission Weight": 1.0, "Thin Wall": True, "Normal": n}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.92, .93, .92, 1)})})
    dash_ = k.mul(k.step(k.noise(k.map(p, (165, 165, 15), (.2, 0, .9)), 1.0, 2, .5), .640, .700), k.step(k.noise(k.map(p, (7, 7, 1.5), (.6, 0, .1)), 1.0, 3, .6), .36, .56))      # and what has just struck it: dashes a finger's breadth long and a few hairs wide, milky with air, which the lamp on this side picks out one by one
    b = k.n("ShaderNodeMixShader", {0: k.mul(dash_, .46), 1: b, 2: k.n("ShaderNodeBsdfDiffuse", {"Color": (.86, .87, .88, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: fr, 1: b, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .03})}))
    # cathedral glass, hammered on one side with a faint rolled diamond: every pebble is a small lens on the street
    m, k = new("door_glass")                                 # hammered safety glass: tall soft pebbles, lit through by whatever really burns across the wet street: the roast-meat box, the pawnbroker's coin and his bat
    p = k.obj()
    x, _, z = k.xyz(p)
    peb = k.add(k.mul(k.voro(k.map(p, (1, .2, .58)), 62, feature="SMOOTH_F1", rand=1.0), 1.0), k.mul(k.voro(k.map(p, (1, .2, .56), (0, 0, 0), (.3, .1, .2)), 170, feature="SMOOTH_F1", rand=1.0), .26))
    # seen along the pane (the open leaf of i04, 53 to 72 degrees off its normal) every pebble turns light back inside the glass at its far face, and a sign comes through as doubled flakes. There the
    # blast coarsens: nothing at all of that at the 10 degrees i02 and i03 look at it from (1 - cos = .015), all of it from 63 degrees on. Inside the slab the angle is taken back out through Snell, so both faces agree
    cos_ = k.sub(1.0, k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"])
    cos_ = k.lerp(k.n("ShaderNodeNewGeometry").outputs["Backfacing"], cos_, k.m("SQRT", k.m("MAXIMUM", k.sub(1.0, k.mul(k.sub(1.0, k.mul(cos_, cos_)), 1.40 ** 2)), 0.0)))
    graze = k.step(k.sub(1.0, cos_), .25, .55)
    sway = k.add(x, k.mul(k.sub(k.noise(k.map(p, (9, 1, 6.5)), 1.0, 3, .60), .5), .034))
    rope_ = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.noise(k.map(k.comb(sway, 0, z), (23, 1, 1.7)), 1.0, 3, .58, .5), .5)), .060, .006), k.step(k.add(k.mul(k.noise(k.map(p, (6, 1, 4.2)), 1.0, 4, .62), .70), k.mul(k.noise(k.map(p, (34, 1, 26)), 1.0, 3, .60), .30)), .47, .60))      # rain running down the street side: a few crooked threads that wander, thin out and end where they like, each a soft tall lens
    n = k.bump(k.add(k.add(k.mul(peb, -1.0), k.mul(rope_, k.lerp(graze, .20, .18))), k.mul(k.noise(k.map(p, (1, 1, .7)), 260, 3), .060)), 1.0, k.lerp(graze, .0025, .0019))      # small seeds between the pebbles: each lens throws its own small picture of a sign, and those are the glints. Fewer seeds or a smoother face and they turn to foil (i03 fine, 22 at most), more and they melt into one ball of light
    grime = k.step(k.noise(k.map(p, (1, 1, .5)), 7, 7, .7), .46, .74)
    dye = k.mix(k.mul(grime, .5), k.mix(graze, (.82, .845, .810), (.76, .89, .98)), k.mix(graze, (.42, .39, .33), (.48, .53, .56)))      # sixty years of soot on the street side: grey glass, so a lit sign box is a glow and not a hole burnt in the door
    ro = k.lerp(graze, k.lerp(k.noise(p, 14, 3), .052, .080), .20)                # sand-blasted on the street side: a lamp behind it blooms, it does not break into needles
    slab = k.n("ShaderNodeBsdfPrincipled", {"Base Color": dye, "Roughness": ro, "IOR": 1.40, "Transmission Weight": 1.0, "Specular Tint": (.10, .10, .10, 1), "Normal": n})      # no dispersion: a pane this thin parts no colours the eye could see, and every scale above zero makes the sampler pick one primary a ray, which comes back as magenta, cyan and yellow confetti
    along = k.n("ShaderNodeVectorTransform", {0: (1, 0, 0)}, vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD").outputs[0]
    drawn = k.n("ShaderNodeBsdfGlass", {"Color": dye, "Roughness": .16, "Anisotropy": .50, "Tangent": along, "IOR": 1.34, "Normal": n})      # rolled glass smears light along the roll: upright streaks
    trough_ = k.mix(k.step(peb, .16, .66), (1.0, 1.0, 1.0), (.60, .62, .65))      # soot has settled in the valleys between the pebbles; along the pane one looks down all their length
    frost = k.n("ShaderNodeMixShader", {0: k.lerp(graze, .35, .52), 1: k.n("ShaderNodeBsdfTranslucent", {"Color": k.mix(graze, k.mix(k.step(z, 1.72, 1.36), (.86, .74, .60), (.70, .86, .58)), k.tint((.74, .96, 1.06), trough_)), "Normal": n}), 2: k.n("ShaderNodeBsdfDiffuse", {"Color": k.mix(graze, k.mix(k.step(z, 1.72, 1.36), (.62, .54, .44), (.43, .59, .34)), k.tint((.60, .86, .96), trough_)), "Normal": n})})
    out(k, k.n("ShaderNodeMixShader", {0: k.m("MAXIMUM", k.add(k.lerp(grime, .012, .024), k.step(z, 1.72, 1.36, .0, .044)), k.mul(graze, k.mul(k.lerp(k.n("ShaderNodeNewGeometry").outputs["Backfacing"], k.lerp(grime, .09, 0.070), k.lerp(grime, .82, .65)), k.step(peb, .10, .62, .76, 1.12)))), 1: k.n("ShaderNodeMixShader", {0: k.lerp(graze, .12, .32), 1: slab, 2: drawn}), 2: frost}))      # the less it glows of itself, the deeper its corners and the clearer the wire in them. Only its lower half, where the street throws its splash and nothing burns behind it, is a shade milkier: any more and i02 loses the black between its lamps. Along the pane (i04) the eye meets the whole depth of the blasting at once: there it is frosted glass, pale and a little cold, and not a brown sheet
    simple("wire_steel", (.60, .575, .54), .32, .72, .06, 60, .2)      # the wire itself is real (modules/home.py): a millimetre and a half of galvanising gone grey, so both diagonals of the net take the hall lamp alike, neither flares, and it is just paler than the dark of the pane
    glass("win_clear", (.92, .93, .90), .02, 0, .02, refl=.6)


FACE = dict(gain=.70, fall=(.0095, .125), rain=1.0, run=(1.42, .42), blot=(.66, 1.30), body=.94)           # faces of the floating letters: three eighths of a stop under the rest, so that the glass round them stands out


def build_lights_mats():
    simple("silicone", (.012, .012, .013), .34, 0, .3, 40, .15); simple("porcelain_knob", (.62, .58, .50), .16, 0, .4, 40, coat=.8, coat_r=.06); simple("ht_cable", (.050, .012, .010), .40, 0, .35, 60)
    # a real drop of water: it bends whatever burns behind it. On paint there is nothing behind it but the paint, so what one sees is the light it throws back
    for nm, more in (("rain_bead", .42), ("rain_on_glass", .16)):      # on the window a drop is only a lens: what gloss it has is a trifle less than water has, or the lamps of the room lie in every one of them, a pane full of dots
        m, k = new(nm)
        fr = k.m("ADD", k.n("ShaderNodeFresnel", {"IOR": 1.333}).outputs[0], k.mul(more, k.step(k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"], .10, .75)), clamp=True) if more else k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.333}).outputs[0], .92)
        out(k, k.n("ShaderNodeMixShader", {0: fr, 1: k.n("ShaderNodeBsdfRefraction", {"Color": (.98, .98, .98, 1), "Roughness": .0, "IOR": 1.333}), 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .02})}))
    m, k = new("rain_glint")                                # the same drop standing on a car. What it mirrors of a lamp is a point a hundredth of its own width, which no sampling finds: it is painted near the crown of the dome instead, a few drops very bright, most hardly at all
    fr = k.m("ADD", k.n("ShaderNodeFresnel", {"IOR": 1.333}).outputs[0], k.mul(.42, k.step(k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"], .10, .75)), clamp=True)
    drop = k.n("ShaderNodeMixShader", {0: fr, 1: k.n("ShaderNodeBsdfRefraction", {"Color": (.98, .98, .98, 1), "Roughness": .0, "IOR": 1.333}), 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .02})})
    who = k.rnd()
    at_ = k.n("ShaderNodeVectorMath", {0: k.obj(), 1: k.comb(k.m("MULTIPLY_ADD", k.m("FRACT", k.mul(who, 17.0)), .6, -.3), k.m("MULTIPLY_ADD", k.m("FRACT", k.mul(who, 53.0)), .6, -.3), .93)}, operation="DISTANCE").outputs["Value"]
    out(k, k.n("ShaderNodeAddShader", {0: drop, 1: k.n("ShaderNodeEmission", {"Color": k.mix(k.m("FRACT", k.mul(who, 91.0)), (1, .74, .50), (.90, .95, 1)), "Strength": k.mul(k.step(at_, .44, .24), k.mul(k.pow(k.m("FRACT", k.mul(who, 7.0)), 3.0), 1.35))})}))
    m.cycles.emission_sampling = "NONE"
    simple("board_paint", (.040, .010, .009), .30, 0, .5, 9, .3, .25); simple("pawn_board", (.026, .0064, .0058), .80, 0, .5, 9, .3, spec=.03)      # the second for the ring at the mouth of the alley: gone quite matt, or it is a mirror for the lamp that hangs in there before it and the letter drowns
    m, k = new("gold_leaf")                                 # beaten gilt sheet: every hammer facet a small mirror, soot in the hollows, brass where it is rubbed
    p = k.obj()
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    deep, high = k.step(pt, .497, .462), k.step(pt, .504, .535)
    g = k.step(k.add(k.mul(k.noise(p, 5, 8, .74), .7), k.mul(k.noise(p, 21, 5, .7), .3)), .46, .62)
    c = k.mix(k.mul(g, .45), k.mix(k.noise(p, 9, 4, .6), (.78, .48, .12), (.84, .58, .17)), (.20, .120, .032))
    c = k.mix(k.mul(deep, .80), c, (.085, .040, .010)); c = k.mix(k.mul(high, .8), c, (1.0, .88, .52))
    film, bd = runs(k, k.map(p, 1.4), False)
    c = k.mix(k.mul(film, .30), c, (.16, .095, .040))
    dr = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 70), .32, .05), k.step(k.noise(p, 5, 4), .42, .60)), bd)
    h = k.add(k.mul(k.voro(p, 19, feature="SMOOTH_F1"), .55), k.mul(k.noise(p, 60, 5, .66), .12))
    # the big coin over the lane (it is modelled round its own middle; the cafe's dragon stands metres from its origin) has a red bat burning a hand above it. Tilt the leaf too far and it soaks up nothing but
    # that: one flat orange. Beaten shallower and polished harder it mirrors the glass only where the glass is, and between the tubes one sees old gold. It gives no light of its own: what rakes it is its lamp (core/rig.py pawn_spot)
    big_ = k.step(k.n("ShaderNodeVectorMath", {0: p}, operation="LENGTH").outputs["Value"], 1.6, 1.2)
    c = k.mix(k.mul(big_, .80), c, k.tint(c, (1.0, .92, .66)))
    px_, py_, pz_ = k.xyz(p)
    from_ = lambda y: k.n("ShaderNodeVectorMath", {0: k.comb(px_, k.add(py_, y), 0.0)}, operation="LENGTH").outputs["Value"]      # from the middle of the disc, and of its cash-coin boss (modules/canopy.py COIN_Y)
    lee_ = k.mul(k.mul(big_, k.step(from_(.34), .380, .400)), k.mul(k.step(from_(0.0), .776, .752), k.step(pz_, -.012, -.004)))      # the sheet round the boss as far as the rim: neither boss, rim nor the side of the case
    c = k.mix(lee_, c, k.tint(c, (1.0, .95, .68)))
    boss_ = k.mul(big_, k.step(from_(.34), .372, .356))      # the cash coin in the middle: soot packed hard against the feet of its characters, their tops rubbed bright, so that they read from the street
    c = k.mix(k.mul(k.mul(deep, boss_), .72), c, (.022, .010, .003)); c = k.mix(k.mul(k.mul(high, boss_), .55), c, (1.0, .92, .66))
    cr_ = k.m("ABSOLUTE", k.sub(k.mul(k.noise(p, 17, 4, .66), 2.0), 1.0))      # leaf laid by hand over beaten sheet: 0 along its creases, which branch and wander like those of foil that was crumpled and smoothed out again
    c = k.mix(k.mul(k.mul(g, big_), k.lerp(lee_, .45, .15)), c, k.tint(c, (.46, .40, .34)))      # sixty years in the hollows of it
    c = k.mix(k.mul(k.mul(lee_, k.step(cr_, .15, .01)), .55), c, k.tint(c, (.34, .25, .17)))      # and on the sheet most of them in the creases
    face_ = k.mul(big_, k.mul(k.voro(p, 20, rand=.9), -.24))      # the planishing hammer: flats two fingers wide, 50 mm from one to the next, that meet in an edge
    base_n = k.bump(k.add(k.add(h, face_), k.add(k.mul(k.voro(p, 46, feature="SMOOTH_F1"), .10), k.mul(lee_, k.mul(cr_, 1.4)))), 1.0, k.lerp(big_, .060, .030))
    blow = k.voro(p, 20, "Color", rand=.9); b0, b1, b2 = k.xyz(blow)
    base_n = tilted(k, base_n, k.comb(k.mul(k.sub(b0, .5), .21), 0.0, k.mul(k.sub(b1, .5), .21)), k.mul(big_, k.lerp(lee_, 1.0, .74)))      # no two blows fell alike: each flat leans its own way and mirrors its own piece of the street, one flashes and its neighbour is dark
    q0, q1, _ = k.xyz(k.voro(p, 60, "Color", rand=1.0))
    base_n = tilted(k, base_n, k.comb(k.mul(k.sub(q0, .5), .50), 0.0, k.mul(k.pow(q1, 4.0), -.85)), k.mul(lee_, .80))      # one small flat in five hangs its face down to the lane and to the lamp under the coin: those are the sparks. All lean away from the bat, so they are gold and not red
    crest = k.mul(big_, k.step(k.voro(p, 20, rand=.9), .34, .10))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", g, deep), k.lerp(big_, .15, k.lerp(lee_, k.lerp(crest, k.lerp(b2, .095, .23), .070), k.lerp(k.step(cr_, .04, .22), .44, .20))), k.lerp(big_, .40, .27)), k.lerp(big_, .92, .93), base_n, coat=k.lerp(dr, .25, 1.0), coat_r=k.lerp(dr, .12, .03), coat_n=k.bump(dr, .9, .003), emit=k.tint(c, k.mix(big_, (1, .84, .50), (1, .73, .34))), estr=k.lerp(big_, k.lerp(deep, k.lerp(high, .006, .014), .001), k.lerp(deep, k.lerp(high, .008, .018), .002))))
    m, k = new("bat_red")                                   # the bat: deep ruby enamel, ribbed like a wing. It hardly glows by itself: what one sees of it is the light of the glass that burns over it, strongest close by the tubes and nearly black in the middle of the belly
    p = k.obj()
    x, y, _ = k.xyz(p)
    fold = k.m("ABSOLUTE", k.m("SINE", k.mul(k.m("ARCTAN2", k.sub(y, .65), k.add(k.m("ABSOLUTE", x), .02)), 7.0)))
    lit = k.mul(k.lerp(fold, .62, 1.15), k.lerp(k.noise(p, 7, 4), .75, 1.2))
    out(k, bsdf(k, (.054, .0005, .0002), .30, spec=.08, coat=.08, coat_r=.08, coat_n=k.bump(k.step(k.voro(p, 70), .30, .06), .8, .003), emit=(1, .0050, .0020), estr=k.mul(lit, .005)))      # little varnish left on it: under a full coat it mirrored the grey of the sky and the red went to plum
    emit("blind_glow", (1, .55, .22), .10)
    emit("win_warm", (1.0, .82, .58), .85, "curtain")
    emit("win_dim", None, .45, "curtain")
    emit("bulb", (1, .50, .155), 28)
    m, k = new("bulb_eave")                                  # the bare lamps along the eave of the near stall: the hottest thing under it. A filament in clear glass: white gold in the middle, amber where the glass turns away
    core_ = k.pow(k.sub(1.0, k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]), 2.2)
    out(k, k.n("ShaderNodeEmission", {"Color": k.mix(core_, (1, .350, .068), (1, .480, .130)), "Strength": k.lerp(core_, 5.5, 27.0)}))
    emit("bulb_far", (1, .50, .155), 28)
    emit("lantern", (1, .56, .22), 4.2)
    emit("tube_cool", (1, .94, .80), 12)
    emit("tube_warm", (1, .80, .50), 14); emit("lamp_diffuser", (1, .84, .60), 1.9)
    # glass tubing: a hot, paler column of gas inside a jacket that saturates towards its edge and still mirrors the street
    for nm, core, rim, hi, lo, dirt in (("neon_red", (1, .0540, .0220), (1, .0062, .0035), 48.0, 23.0, .52),      # incandescent coral-red core, crimson ruby jacket (measured at f906 in checks/report.py)
                                        ("neon_green", (.28, 1, .46), (.004, 1, .090), 8.8, 1.2, .80), ("neon_gold", (1, .64, .22), (1, .34, .038), 38.0, 19.0, .48), ("neon_gold_dim", (1, .50, .115), (1, .33, .034), 6.4, 3.2, .60),      # and turned down, for the small double ring at the mouth of the alley
                                        ("neon_bat", (1, .22, .052), (1, .0090, .0034), 12.0, 4.6, .35), ("neon_coin", (1, .55, .16), (1, .34, .040), 3.0, 1.15, .75),
                                        ("neon_green_gourd", (.12, 1, .30), (.004, 1, .07), 5.2, 1.0, .75),      # the pawnbroker's gourd has its own green: the border of the big seafood sign is not to be touched
                                        ("neon_green_english", (.095, 1, .235), (.004, 1, .085), 5.0, 1.35, .55)):      # and so has JENEY LOBSTER SEAFOOD under its red line: letters a hand high, deeper and less hot than the border, or their strokes would run together
        m, k = new(nm)
        p = k.obj()
        fc = k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
        if nm == "neon_bat":                                  # seen from the kerb, half along itself: no point of an upright length of glass faces the eye there, and by the facing alone ears and finger bones never showed their gas. All of it lies in the plane of the sign, so
            n_, v_ = k.n("ShaderNodeTexCoord").outputs["Normal"], k.n("ShaderNodeVectorTransform", {0: k.n("ShaderNodeNewGeometry").outputs["Incoming"]}, vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT").outputs[0]      # its axis is square to the normal and to z:
            dot = lambda a, b: k.n("ShaderNodeVectorMath", {0: a, 1: b}, operation="DOT_PRODUCT").outputs["Value"]
            nx_, ny_, _ = k.xyz(n_)
            al_ = dot(k.n("ShaderNodeVectorMath", {0: k.comb(ny_, k.mul(nx_, -1.0), 0.0)}, operation="NORMALIZE").outputs[0], v_)      # what of the view runs along the tube is taken out, and the core is equally wide whichever way a length is bent
            fc = k.sub(1.0, k.m("DIVIDE", k.m("ABSOLUTE", dot(n_, v_)), k.m("SQRT", k.m("MAXIMUM", k.sub(1.0, k.mul(al_, al_)), .04))))
        t = k.step(fc, *((.0, .18) if nm == "neon_bat" else (.02, .40)))                             # the gas column barely paler than its jacket: ruby glass swallows everything but the red
        # forty years over a wet road: the phosphor has gone patchy, soot and diesel have settled along the top of every length and round its ties, rain has run it down in smudges
        a0, a1, b0, b1, w_patch, w_soot, w_drip = (.78, 1.12, .82, 1.10, .70, .60, .70) if nm == "neon_green_english" else (.66, 1.16, .74, 1.12, None, .70, .80)      # the small letters were bent again later: a dead patch there would cost a stroke
        phos = k.mul(k.lerp(k.step(k.noise(p, 2.8, 4, .6), .32, .68), a0, a1), k.lerp(k.step(k.noise(p, 17, 3, .6), .30, .70), b0, b1))
        patch_ = k.step(k.add(k.mul(k.noise(p, 10.5, 5, .66), .62), k.mul(k.noise(p, 39, 4, .7), .38)), .49, .64)
        ny = k.xyz(k.n("ShaderNodeTexCoord").outputs["Normal"])[1]      # the sign's own up
        soot = k.mul(k.step(ny, .10, .85), k.lerp(k.noise(p, 23, 4, .7), .35, 1.0))
        drip = k.mul(k.step(ny, -.35, -.95), k.step(k.noise(p, 31, 3), .48, .62))
        veil = k.m("MAXIMUM", patch_ if w_patch is None else k.mul(patch_, w_patch), k.m("MAXIMUM", k.mul(soot, w_soot), k.mul(drip, w_drip)))
        thru = k.mul(phos, k.sub(1.0, k.mul(veil, dirt)))
        g = k.n("ShaderNodeEmission", {"Color": k.mix(k.m("MAXIMUM", t, k.mul(veil, .75)), core, rim), "Strength": k.mul(thru, k.lerp(t, hi, lo))})
        wetn = k.bump(k.m("MAXIMUM", k.step(k.voro(p, 260), .34, .10), k.mul(k.noise(p, 70, 3), .5)), .7, .0008)
        gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": k.lerp(veil, .035, .26), "Normal": wetn})
        out(k, k.n("ShaderNodeAddShader", {0: g, 1: k.n("ShaderNodeMixShader", {0: k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5, "Normal": wetn}).outputs[0], .8), 1: k.n("ShaderNodeBsdfDiffuse", {"Color": k.mix(veil, (.004, .004, .004), (.050, .040, .030))}), 2: gl})}))
    # channel letters: flashed acrylic lit only by the tube round its own rim. Every sign has a map of the distance to that tube
    # (core/art.py, alpha of its artwork); the face falls off with it like light from a line h behind the acrylic, so broad strokes go dark in the middle
    HUE = {"red": ((1, .0165, .0090), (.24, .008, .006)), "green": ((.012, 1, .10), (.006, .20, .05)), "gold": ((1, .36, .035), (.34, .16, .03)), "white": ((1, .80, .55), (.5, .45, .36))}
    GAIN = {"red": 1.12, "green": 1.1, "gold": .75, "white": 1.0}      # the glass has to outshine what it lights
    def acrylic(k, col, body, e, st, rain=0.0):
        p = k.obj()
        q = k.map(p, (1, 1, 0))
        tired = k.mul(k.lerp(k.noise(p, 3.4, 4), .74, 1.14), k.lerp(k.noise(q, 38, 4, .7), .88, 1.06))
        soot = k.mul(k.step(k.noise(k.map(p, (26, 2.0, 1)), 1.0, 5, .66), .50, .72), .45)
        drops = k.m("MAXIMUM", k.mul(k.step(k.voro(q, 74), .30, .08), k.step(k.noise(q, 7, 4), .40, .56)), k.mul(k.step(k.voro(q, 150), .28, .08), .6))
        if rain:                                              # the face of the look-up's letters, close enough to read: forty years of rain have washed it in streaks, and it is mottled where water stands in it
            run_ = k.step(k.add(k.mul(k.noise(k.map(p, (30, 1.5, 1)), 1.0, 6, .68), .68), k.mul(k.noise(k.map(p, (9, 4.5, 1)), 1.0, 5, .66), .32)), .40, .60)
            blot = k.step(k.noise(p, 15, 6, .70), .36, .64)
            worn = k.mul(k.lerp(run_, *FACE["run"]), k.lerp(blot, *FACE["blot"]))
            tired, body = k.mul(tired, worn), k.tint(body, k.comb(*(k.mul(worn, FACE["body"]),) * 3))      # most of what one sees of a face is the light of its own tube on it
        out(k, bsdf(k, body, k.lerp(soot, .20, .5), coat=.9, coat_r=.05, coat_n=k.bump(drops, .9, .0026), emit=col, estr=k.mul(k.mul(k.mul(tired, k.sub(1.0, soot)), e), st)))
    for nm, s_ in SIGNS.items():
        hues = {r_["neon"] for r_ in s_["rows"] if r_["neon"]}
        if hues:
            m, k = new("letter_" + nm)
            im = tex("sign_" + nm); im.alpha_mode = "CHANNEL_PACKED"
            _, near_ = k.img(im, k.uv(), alpha=True)
            d_ = k.mul(k.sub(1.0, near_), TUBE_D)
            h_, far_ = (.011, .20) if nm == "kamwah05" else FACE["fall"] if nm in FLOATS else (.010, .14)      # the cafe's gold sign keeps its full face: its mirror image is half the light on the carriageway at f1150
            fall = k.add(far_, k.mul(1 - far_, k.m("DIVIDE", h_ * h_, k.add(h_ * h_, k.mul(d_, d_)))))
            hue = sorted(hues)[0]
            acrylic(k, *HUE[hue], fall, 2.6 * GAIN[hue] * (.55 if nm == "clock05" else FACE["gain"] if nm in FLOATS else 1.0), FACE["rain"] if nm in FLOATS else 0.0)      # broad strokes: at full strength the clockmaker's letters drown their own outline
    for hue in HUE:
        m, k = new(f"letter_{hue}_side")
        acrylic(k, *HUE[hue], k.lerp(k.step(k.xyz(k.uv())[1], .0, .050), .10, .42), 2.6 * GAIN[hue])
    for nm, core, rim, hi, lo in (("neon_red_new", (1, .0340, .0190), (1, .0062, .0036), 190, 102), ("neon_green_new", (.08, 1, .58), (.01, 1, .42), 74, 35), ("neon_gold_new", (1, .62, .20), (1, .32, .026), 65, 29)):      # freshly gassed tubes slung high over the road: what the gutter mirrors when he looks down
        m, k = new(nm)
        t = k.step(k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"], .02, .40)
        out(k, k.n("ShaderNodeEmission", {"Color": k.mix(t, core, rim), "Strength": k.lerp(t, hi, lo)}))
    emit("neon_white", (1, .80, .55), 3.6)
    emit("tail_red", (1, .03, .008), 11)
    emit("head_warm", (1, .82, .54), 16)
    emit("amber", (1, .34, .02), 5)
    emit("led_amber", (1, .50, .06), 5)
    emit("goods", None, .55, "goods")
    m, k = new("goods_lit")
    c = k.img(tex("goods"), k.uv())
    c = k.mix(k.lerp(k.step(k.noise(k.obj(), 3.1, 3), .42, .58), .00, .10), c, (.66, .60, .50))      # a few boxes are mostly white card
    c = k.tint(c, (.90, .84, .74))                            # seen by tired tubes through forty years of varnish on the shelves
    out(k, bsdf(k, c, .42, emit=c, estr=.045))
    m, k = new("goods_med")                                   # the same sheet on the shelves of the dispensary: new white card under cold tubes, no varnish. The whole number in u is the tint of the card (modules/farside.py brand)
    uv = k.uv()
    c, n_ = k.tint(k.img(tex("goods"), uv), (.90, .94, 1.04)), k.m("FLOOR", k.xyz(uv)[0])
    for i, q in enumerate(((.70, .93, .78), (.70, .86, 1.0), (1.0, .78, .80), (1.0, .93, .66)), 1):
        c = k.tint(c, k.mix(k.m("COMPARE", n_, float(i), .5), (1, 1, 1), q))
    c = k.tint(c, k.mix(k.noise(k.obj(), 3.1, 3), (.82, .82, .82), (1.06, 1.06, 1.06)))
    out(k, bsdf(k, c, .42, emit=c, estr=.045))
    # far facades: every window, curtain, stain and air conditioner of a building 80-450 m away, drawn on metric UVs
    for nm, cw, ch, ww, wh, wall_, lit, dim, bright in (("lod_tong", 1.95, 3.05, .70, .50, (.165, .128, .096), .30, .24, 1.25), ("lod_tong_b", 2.10, 3.05, .74, .48, (.200, .172, .135), .27, .24, 1.15),
                                                        ("lod_tower", 2.35, 2.95, .34, .32, (.070, .070, .074), .16, .20, 1.1), ("lod_tower_b", 1.75, 2.95, .34, .32, (.090, .084, .082), .16, .22, 1.1)):
        m, k = new(nm)
        uv = k.uv()
        u, v, _ = k.xyz(uv)
        a, b = k.mul(u, 1 / cw), k.mul(v, 1 / ch)
        fu, fv = k.m("FRACT", a), k.m("FRACT", b)
        cid = k.comb(k.m("FLOOR", a), k.m("FLOOR", b), 0)
        wn = lambda s: k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.n("ShaderNodeVectorMath", {0: cid, 1: (s, s * 1.7, 0)}, operation="ADD").outputs[0]}, noise_dimensions="3D").outputs[1])
        q, q2 = wn(0), wn(17.3)
        bid = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", k.mul(u, 1 / 128)), k.m("FLOOR", k.mul(v, 1 / 256)), 0)}, noise_dimensions="3D").outputs[1])
        inx = k.step(k.m("ABSOLUTE", k.sub(fu, .5)), ww / 2, ww / 2 - .02)
        iny = k.step(k.m("ABSOLUTE", k.sub(fv, .56)), wh / 2, wh / 2 - .02)
        win = k.mul(inx, iny)
        mull = k.step(k.m("ABSOLUTE", k.sub(k.m("FRACT", k.mul(k.sub(fu, .5 - ww / 2), 3 / ww)), .5)), .455, .47)
        curt = k.m("GREATER_THAN", k.m("ABSOLUTE", k.sub(fu, k.lerp(q2[0], .5 - ww / 2, .5 + ww / 2))), k.mul(q2[1], ww * .55))
        on, half = k.m("LESS_THAN", q[0], lit), k.m("LESS_THAN", q[0], lit + dim)
        tone = k.mix(k.m("LESS_THAN", q[1], .75), k.mix(q[2], (.66, .86, 1.0), (.80, 1.0, .92)), k.mix(q[2], (1, .60, .25), (1, .80, .52)))
        # behind every pane a real room as far as the eye can tell: the ray is followed on into a box as wide and high as the cell and `deep` m deep (interior mapping),
        # and shaded by what it meets there: a lamp on the ceiling, bare side walls, a dark floor, a cupboard, a door and a picture on the back wall
        ge = k.n("ShaderNodeNewGeometry").outputs
        nx, ny, _ = k.xyz(ge["True Normal"]); ix, iy, iz = k.xyz(ge["Incoming"])
        ru, rv, rd = k.mul(k.add(k.mul(k.mul(ny, -1.0), ix), k.mul(nx, iy)), -1.0), k.mul(iz, -1.0), k.m("MAXIMUM", k.add(k.mul(nx, ix), k.mul(ny, iy)), .02)
        deep_ = k.lerp(q2[1], 2.2, 4.2)
        pu, pv = k.mul(fu, cw), k.mul(fv, ch)
        far = lambda p_, r_, size: k.m("DIVIDE", k.lerp(k.m("GREATER_THAN", r_, 0.0), k.mul(p_, -1.0), k.sub(size, p_)), k.lerp(k.m("LESS_THAN", k.m("ABSOLUTE", r_), 1e-4), r_, 1e-4))
        tu, tv, td = k.m("ABSOLUTE", far(pu, ru, cw)), k.m("ABSOLUTE", far(pv, rv, ch)), k.m("DIVIDE", deep_, rd)
        t_ = k.m("MINIMUM", td, k.m("MINIMUM", tu, tv))
        hu, hv, hd_ = k.mul(k.add(pu, k.mul(ru, t_)), 1 / cw), k.mul(k.add(pv, k.mul(rv, t_)), 1 / ch), k.m("DIVIDE", k.mul(rd, t_), deep_)
        back, flat_ = k.m("LESS_THAN", k.sub(td, t_), 1e-3), k.m("LESS_THAN", k.sub(tv, t_), 1e-3)
        ceil_ = k.mul(flat_, k.m("GREATER_THAN", hv, .5))
        bulb_ = k.m("EXPONENT", k.mul(k.add(k.pow(k.mul(k.sub(hu, .5), cw), 2), k.pow(k.mul(k.sub(hd_, .5), deep_), 2)), -3.2))
        fall = k.m("DIVIDE", 1.0, k.add(1.0, k.mul(k.add(k.add(k.pow(k.mul(k.sub(hu, .5), cw), 2), k.pow(k.mul(k.sub(hd_, .5), deep_), 2)), k.pow(k.mul(k.sub(hv, .92), ch), 2)), .42)))
        box_ = lambda a0, a1, b0, b1: k.mul(k.mul(k.m("GREATER_THAN", hu, a0), k.m("LESS_THAN", hu, a1)), k.mul(k.m("GREATER_THAN", hv, b0), k.m("LESS_THAN", hv, b1)))
        cup_ = k.mul(back, box_(k.mul(q2[0], .5), k.add(k.mul(q2[0], .5), .34), .0, k.lerp(q[1], .35, .72)))
        art_ = k.mul(back, box_(k.add(k.mul(q2[2], .4), .12), k.add(k.mul(q2[2], .4), .34), .55, .74))
        alb = k.lerp(flat_, k.lerp(back, .62, .80), k.lerp(ceil_, .22, .95))
        alb = k.lerp(cup_, k.lerp(art_, alb, .30), .16)
        room = k.mul(k.add(k.mul(k.mul(alb, fall), 1.9), k.mul(k.mul(ceil_, bulb_), 5.0)), k.lerp(curt, 1.0, k.lerp(k.noise(k.map(uv, (9, .8, 1)), 2.0, 2), .30, .60)))      # drawn curtains hang in front of it all and only glow
        lamp = k.mul(k.mul(win, k.sub(1.0, k.mul(mull, .8))), k.mul(room, k.m("MAXIMUM", k.mul(on, k.lerp(q2[2], .35, 1.0)), k.mul(half, .10))))
        rec = k.mul(k.step(k.m("ABSOLUTE", k.sub(fu, .5)), ww / 2 + .05, ww / 2 + .02), k.step(k.m("ABSOLUTE", k.sub(fv, .56)), wh / 2 + .05, wh / 2 + .02))
        sill = k.mul(inx, k.step(k.m("ABSOLUTE", k.sub(fv, .56 - wh / 2 - .035)), .022, .012))
        acb = k.mul(k.mul(k.m("LESS_THAN", q2[2], .42), k.step(k.m("ABSOLUTE", k.sub(fu, .62)), .13, .12)), k.step(k.m("ABSOLUTE", k.sub(fv, .19)), .075, .065))
        run = k.step(k.noise(k.map(uv, (1.1, .055, 1)), 2.0, 8, .70), .42, .66)
        under = k.mul(k.mul(inx, k.step(fv, .29, .02)), k.step(k.noise(k.map(uv, (3, .5, 1)), 2.0, 5), .40, .60))
        base = k.tint(k.mix(k.noise(uv, .35, 7, .68), tuple(x * .55 for x in wall_), tuple(x * 1.35 for x in wall_)), k.mix(bid[0], (.60, .62, .66), (1.25, 1.12, .95)))
        base = k.mix(k.mul(k.m("MAXIMUM", run, under), .78), base, (.012, .010, .009))
        c = k.mix(sill, base, k.tint(base, (1.7, 1.6, 1.5))); c = k.mix(acb, c, (.185, .175, .160))
        c = k.mix(k.mul(rec, .9), c, (.010, .010, .011))
        glass_ = k.mul(win, k.sub(1.0, on))
        h = k.sub(k.add(k.mul(sill, .5), k.mul(acb, 1.0)), k.mul(rec, 1.0))
        out(k, bsdf(k, c, k.lerp(glass_, .85, .12), 0, k.bump(h, 1.0, .20), emit=tone, estr=k.mul(lamp, bright)))
    simple("cage_far", (.055, .040, .030), .7, .2, .5, 3)
    emit("lamp_far", (1, .74, .44), 30)
    for nm, a_, b_ in (("shop_far", (1, .66, .33), 1.9), ("shop_far_cool", (.86, .98, 1.0), 1.7)):       # stocked, lit interiors behind far glazing
        m, k = new(nm)
        uv = k.uv()
        c = k.img(tex("goods"), k.map(uv, (3.2, 2.2, 1)))
        u, v, _ = k.xyz(uv)
        west_ = k.step(k.xyz(k.pos())[0], -37.0, -41.0)        # the last shops up the road, which only the window of the living room looks at, from forty metres and through the rain: a few bulbs over the shelves of each, not a wall of light
        bulbs_ = k.step(k.voro(k.map(k.pos(), (.62, .62, .62), (.2, .4, .1)), 1.0), .30, .06)
        out(k, k.n("ShaderNodeEmission", {"Color": k.tint(k.mix(k.lerp(west_, .42, .06), c, (1, 1, 1)), k.mix(west_, a_, (1, .56, .24))), "Strength": k.mul(k.mul(k.lerp(k.noise(k.map(uv, (9, 3, 1)), 1.0, 4), .25, 1.5), b_), k.lerp(west_, 1.0, k.lerp(bulbs_, .16, 1.5)))}))
    m, k = new("pave_far")
    p = k.pos()
    br = k.n("ShaderNodeTexBrick", {"Vector": p, "Color1": (.040, .034, .027, 1), "Color2": (.090, .078, .062, 1), "Mortar": (.008, .007, .006, 1), "Scale": 1.0, "Mortar Size": .006, "Brick Width": .4, "Row Height": .2})
    out(k, bsdf(k, br.outputs[0], .5, coat=.95, coat_r=.09, coat_n=k.bump(k.noise(p, 8, 4), .8, .004)))


CANYON = {"siumei_v", "kamwah_big", "wingon_v", "ice_l", "bank_v", "mingwah_l", "wingon"}         # old tubes, nicotine-yellowed acrylic
SOOT = {"siumei_v": (.38, .70, 0.0), "kamwah_big": (.62, .55, 3.1), "ice_l": (.34, 1.25, 7.7), "wingon_v": (.74, .60, 12.3), "bank_v": (.95, 1.10, 0.0), "mingwah_l": (.50, .80, 19.1), "clock_l": (.45, .65, 23.9)}      # how black the heat of its own tubes has burnt the border of each old box, how far in from the frame, and which way: no two were hung in the same year
AGE = {"wingon": .30}                                         # the dispensary washes its fascia: the same tubes and the same rain, a third of the rust
LIT = {"siumei_v": .29, "kamwah_big": .26, "wingon_v": .30, "ice_l": .58, "bank_v": .17, "mingwah_l": .20, "clock_l": .16,
       "wingon05": 1.0, "ice05": 1.0, "wingon": .92, "siumei_shop": 1.25, "manlee": 1.45, "takhing": 1.2,
       "kamwah_fascia": .90, "chestnut": 1.8, "menu": 1.55, "medicine": 1.5, "store": 1.5, "noodle": 1.5, "phone": 1.5, "jewel": 1.4}
GR, GG, GY = (1, .0075, .0045), (.02, 1, .22), (1, .40, .05)
NEON = {"seafood": (3.4, GR), "gdragon": (3.4, GR), "mingwah": (2.0, GR), "clock05": (.90, GY), "siumei05": (3.2, GR), "kamwah05": (.85, GY), "teahouse": (3.0, GR),
        "far_mahjong": (2.8, GR), "far_hotel": (1.7, GG), "far_noodle": (1.9, GY), "far_sauna": (2.6, GR), "far_tea": (1.7, GG), "far_salon": (2.6, GR), "ngaap": (3.0, GR), "ice_n": (2.8, GR)}
DECALS = {"no408": 0}


def build_signs():
    for s, e in LIT.items():
        sign_lit("sg_" + s, s, e, (1, .97, .90) if s == "wingon" else (1, .90, .75) if s in ("bank_v", "mingwah_l", "ice_l") else (1, .70, .35) if s in CANYON else (1, .86, .62))
    for s, (e, col) in NEON.items():
        sign_board("sg_" + s, s, e, col, sub_green=s == "seafood", **({"mingwah": dict(dry=.20, drops=.028), "seafood": dict(dry=.10, drops=.025, floats=FLOATS["seafood"])}.get(s, {})))      # Ming Wah hangs under its own lintel, out of most of the rain
    gourd_enamel()
    from .signs_data import CARDS, CARD_ROWS, CARD_SHEET, card
    m, k = new("sg_cards")                                    # one sheet for all that is only printed: plates, transfers, box labels (core/signs_data.py CARDS)
    c, a = k.img(tex("sign_cards"), k.uv(), alpha=True, ext="CLIP")
    row_ = lambda j: 1 - (sum(CARD_ROWS[:j]) + 8 * j - 4) / CARD_SHEET[1]
    v = k.xyz(k.uv())[1]
    glow = k.lerp(k.m("LESS_THAN", v, row_(1)), .05, .03)      # lamps over the rear plates, street light on the rest
    o_, f_ = k.obj(), card("taxi_fare")
    fare_ = k.mul(k.mul(k.m("GREATER_THAN", k.xyz(k.uv())[0], f_[0]), k.m("LESS_THAN", k.xyz(k.uv())[0], f_[2])), k.m("GREATER_THAN", v, f_[1]))      # the tariff on the front doors: a film of the night's road on it, thickest along its foot, cut by what runs down off the glass. Every figure still reads
    soil_ = k.mul(fare_, k.m("MAXIMUM", k.mul(k.step(k.add(k.mul(k.noise(k.map(o_, (1, 1, .22)), 21, 5, .68), .7), k.mul(k.noise(o_, 60, 4, .7), .3)), .46, .66), .34), k.mul(k.step(k.add(k.xyz(o_)[2], k.mul(k.noise(o_, 15, 4, .66), .07)), .665, .600), .42)))
    c_ = k.mix(soil_, c, k.tint(c, (.46, .41, .34)))
    out(k, bsdf(k, c_, k.lerp(fare_, .3, .42), 0, None, emit=c_, estr=glow, alpha=a, coat=k.lerp(soil_, .85, .55), coat_r=k.lerp(fare_, .03, k.lerp(soil_, .035, .22)), coat_n=k.bump(k.m("MAXIMUM", k.mul(k.step(k.voro(o_, 170), .30, .12), k.step(k.noise(o_, 12, 3), .46, .60)), k.mul(fare_, k.step(k.voro(o_, 118), .30, .10))), k.lerp(fare_, .4, .8), .0012)))
    m.cycles.emission_sampling = "NONE"                      # a breath of glow on a hundred cards is no lamp: as sampled lights they reshuffle the light tree whenever a printed box moves (HALL_crates, f894)
    for s, e in DECALS.items():
        decal("sg_" + s, s, estr=e, metal=1.0 if s == "no408" else 0, rough=.3, tint=(1, 1, 1))
    sign_lit("sg_taxi_roof", "taxi_roof", 1.7, (1, .90, .74)); sign_lit("sg_taxi_end", "taxi_end", 1.35, (1, .88, .70))
    sign_lit("sg_taxi_hire", "taxi_hire", 2.6, (1, .9, .8))
    sign_lit("sg_bus_dest", "bus_dest", 3.2, (1, .9, .7))
    sign_lit("sg_dd_dest", "dd_dest", 3.8, (1, .9, .7))


CAB_RED = (.245, .0046, .0076)


def build_vehicles():
    # halogen unit: the bulb is real; the bowl carries what a traced reflection of it would be, hot in the middle, broken into flutes, mirror-dark at the rim
    emit("head_bulb", (1, .84, .58), 120)
    def well(name, hot, wide, cold, tone=(1, .86, .62), edge=(1, .72, .42), spread=(26.0, 3.6)):
        """Chrome reflector: what a traced image of the filament would be, broken into stepped facets, mirror-dark at the rim."""
        m, k = new(name)
        u, v, _ = k.xyz(k.uv())
        fa = k.mul(k.m("ABSOLUTE", k.m("SINE", k.mul(u, 17))), k.lerp(k.m("ABSOLUTE", k.m("SINE", k.mul(v, 11))), .45, 1.0))
        r2 = k.add(k.pow(k.mul(u, 1.10), 2), k.pow(k.mul(v, 1.10), 2))
        st = k.add(k.add(k.mul(k.m("EXPONENT", k.mul(r2, -spread[0])), hot), k.mul(k.mul(k.m("EXPONENT", k.mul(r2, -spread[1])), k.lerp(fa, .45, 1.0)), wide)), k.mul(k.mul(fa, k.step(r2, 1.7, .7)), cold))
        b = bsdf(k, (.66, .65, .62), .09, 1.0, k.bump(fa, .6, .0024))
        out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": k.mix(k.m("EXPONENT", k.mul(r2, -3.0)), edge, tone), "Strength": st}), 1: b}))
    well("bowl_chrome", .10, .14, .05)
    # tail lamp wells (modules/taxi.py lamp_well): the bulb's image sits low in the middle, its light falls off over the steps, and each of the six pressed chambers shows a smaller, dimmer image of it in its own dish. Nothing is lit that is not behind a lens
    for nm, base, hot, sp, side_ in (("tail_bowl", .14, 92.0, 9.4, .020), ("tail_bowl_dim", .09, 10.0, 7.4, .055), ("tail_bowl_off", .035, .0, 2.0, .0)):
        m, k = new(nm)
        u, v, _ = k.xyz(k.uv())
        ox_, oy_, oz_ = k.xyz(k.obj())                        # no two bulbs sit alike in their wells: each cell (modules/taxi.py CELL) has its hot spot a little elsewhere and of its own width, and burns within a seventh of its neighbours
        cq = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", k.mul(k.sub(k.m("ABSOLUTE", oy_), .3045), 1 / .1715)), k.m("GREATER_THAN", oz_, .779), k.add(k.m("GREATER_THAN", oy_, 0.0), 4.3))}, noise_dimensions="3D").outputs[1])
        cu, cv = (k.sub(k.mul(k.m("FRACT", k.mul(q, n_)), 2.0), 1.0) for q, n_ in ((u, 1.5), (v, 1.0)))      # where in its chamber a point lies
        dish = k.m("EXPONENT", k.mul(k.add(k.mul(cu, cu), k.mul(k.mul(cv, cv), .8)), -2.6))
        flute = k.pow(k.m("ABSOLUTE", k.m("SINE", k.mul(u, 8 * math.pi))), .6)
        u, v = k.add(u, k.mul(k.sub(cq[0], .5), .30)), k.add(v, k.mul(k.sub(cq[1], .5), .22))
        r2 = k.add(k.pow(k.m("ABSOLUTE", k.mul(u, k.lerp(cq[2], .92, 1.18))), 2.4), k.pow(k.m("ABSOLUTE", k.mul(k.add(v, .10), k.lerp(cq[0], 1.12, .92))), 2.4))
        fl_ = k.mul(k.lerp(flute, .62, 1.16), k.lerp(dish, .70, 1.14))
        st = k.add(base, k.mul(hot, k.add(k.m("EXPONENT", k.mul(r2, -sp)), k.mul(k.mul(dish, k.m("EXPONENT", k.mul(r2, -1.15))), side_))))
        tone = (1, .76, .46)
        if nm == "tail_bowl_off":                             # the reversing lamp is dark: silvering that catches what leaks over from the red chambers beside it and above it, and one soft level gleam where the street lies in the trough between its two rows of dishes
            st = k.add(k.mul(k.step(k.m("ABSOLUTE", v), .34, .0), .52), k.add(base, k.mul(k.step(k.add(u, k.mul(v, .5)), .2, 1.3), .30)))
            tone = k.mix(k.step(k.m("ABSOLUTE", v), .50, .05), (1, .17, .10), (1, .66, .46))
        st = k.mul(k.mul(st, fl_), k.mul(k.lerp(cq[1], .86, 1.14), k.lerp(k.xyz(k.n("ShaderNodeObjectInfo").outputs["Color"])[0], 2.10, 1.05)) if nm == "tail_bowl" else k.lerp(cq[1], .86, 1.14))
        out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": tone, "Strength": st}), 1: bsdf(k, (.62, .60, .56) if nm != "tail_bowl_off" else (.50, .40, .34), .12, 1.0, k.bump(fl_, .5, .0018))}))
    m, k = new("head_bowl")                                  # a big square halogen unit at full burn: the filament's image, a blaze that fills the bowl to its corners, amber where it dies at the rim
    u, v, _ = k.xyz(k.uv())
    fa = k.mul(k.m("ABSOLUTE", k.m("SINE", k.mul(u, 17))), k.lerp(k.m("ABSOLUTE", k.m("SINE", k.mul(v, 11))), .45, 1.0))
    r2, r5 = k.add(k.pow(u, 2), k.pow(v, 2)), k.add(k.pow(k.m("ABSOLUTE", u), 5), k.pow(k.m("ABSOLUTE", v), 5))
    st = k.add(k.mul(k.m("EXPONENT", k.mul(r2, -13.0)), 36.0), k.mul(k.add(k.mul(k.m("EXPONENT", k.mul(r2, -4.9)), 4.4), k.mul(k.m("EXPONENT", k.mul(r5, -1.9)), .26)), k.lerp(fa, .10, 1.0)))      # hot in the middle and falling away from it all the way out, or the lens is a lit card; as much light in all as ever, the wet road counts on it
    out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": k.mix(k.m("EXPONENT", k.mul(r2, -2.6)), (1, .36, .075), (1, .73, .39)), "Strength": st}), 1: bsdf(k, (.42, .41, .39), .09, 1.0, k.bump(fa, .6, .0024))}))
    m.cycles.emission_sampling = "NONE"                      # the beam itself is a lamp of core/rig.py
    emit("amber_bulb", (1, .64, .28), 10); M("amber_bulb").cycles.emission_sampling = "NONE"
    m, k = new("repeater_amber")                            # the little lamp on the shoulder of the wing. Nobody is turning, so it is out: dyed acrylic over a dark well, brown in itself, with the street on its polish and a little of it let in between the flutes
    p = k.obj()
    fl = k.m("ABSOLUTE", k.m("SINE", k.mul(k.xyz(p)[0], 620)))      # upright flutes, five millimetres apart
    out(k, bsdf(k, k.mix(fl, (.300, .070, .0040), (.850, .270, .0180)), .16, 0, k.bump(fl, .6, .0009), ior=1.49, coat=1.0, coat_r=.035, coat_ior=1.49, coat_n=k.bump(k.noise(p, 90, 2), .10, .0010), trans=.20))
    # coachwork: enamel under a film of road dirt, wiped by sleeves and rain, water standing in beads and running down the flanks
    m, k = new("taxi_red")                                   # cherry lacquer a hand deep: dark dyed red under a coat as smooth as glass; dirt only on the sills and the lower half of the bumpers. The rain on it is real (modules/vehicles.py)
    p = k.obj()
    z = k.xyz(p)[2]
    low = lambda a, b: k.step(k.add(z, k.mul(k.noise(p, 7, 7, .72), .11)), a, b)      # thick to the knee, thinning out under the door handles; nothing at all over .80
    mud = k.m("MAXIMUM", k.mul(low(.68, .32), k.step(k.noise(p, 34, 6, .78), .38, .68)), k.mul(k.mul(k.step(k.voro(p, 150), .26, .12), low(.42, .31)), .8))
    flung = k.mul(low(.80, .44), k.mul(k.step(k.noise(k.map(p, (.95, 1, 8.5)), 3.6, 7, .72, .3), .44, .62), k.step(k.noise(p, 41, 5, .76), .32, .56)))      # what the front wheel throws along the sills: thin grey streaks drawn out aft by the slipstream, and a fine spatter over them
    mud = k.m("MAXIMUM", mud, k.m("MAXIMUM", k.mul(flung, .90), k.mul(k.mul(k.step(k.voro(p, 118), .24, .12), k.step(k.noise(k.map(p, (.6, 1, 1)), 6.0, 4), .44, .60)), k.mul(low(.76, .46), .70))))
    c = k.mix(k.noise(p, 1.8, 4), tuple(q * .98 for q in CAB_RED), tuple(q * 1.02 for q in CAB_RED))
    c = k.mix(k.mul(mud, .64), c, k.mix(k.noise(p, 90, 4), (.068, .062, .054), (.145, .132, .114)))      # road grey, a wet film the red still shows through
    pick = k.m("GREATER_THAN", k.xyz(k.voro(p, 190, "Color"))[0], .80)
    fine = k.mul(k.step(k.voro(p, 190), .24, .10), pick)      # only the finest drizzle is painted: a millimetre or two
    cn = k.bump(fine, k.lerp(k.step(z, .90, .80), .10, .32), .0010, k.bump(k.noise(p, 2.6, 2), .06, .02))      # pressed steel is never quite flat
    out(k, bsdf(k, c, k.lerp(mud, k.lerp(k.noise(p, 3, 3), .14, .24), .80), 0, None, coat=k.lerp(mud, 1.0, .25), coat_r=k.lerp(mud, k.lerp(k.noise(p, 5, 3), .010, .025), .35), coat_n=cn, coat_ior=1.52))
    m, k = new("cab_red")                                    # the same lacquer after a night on the road, for the coachwork of the cabs alone: taxi_red itself is in the kitchenette (frozen). The bonnet is no longer a clean mirror, and the flanks are grey to the door handles
    p = k.obj()
    z = k.xyz(p)[2]
    low = lambda a, b: k.step(k.add(z, k.mul(k.noise(p, 7, 7, .72), .11)), a, b)      # thick to the knee, thinning out under the door handles; nothing at all over .80
    mud = k.m("MAXIMUM", k.mul(low(.60, .34), k.step(k.noise(p, 34, 6, .78), .34, .66)), k.mul(k.mul(k.step(k.voro(p, 150), .26, .12), low(.42, .31)), .8))
    flung = k.mul(low(.60, .44), k.mul(k.step(k.noise(k.map(p, (.95, 1, 8.5)), 3.6, 7, .72, .3), .40, .60), k.step(k.noise(p, 41, 5, .76), .32, .56)))      # what the front wheel throws along the sills: thin grey streaks drawn out aft by the slipstream, and a fine spatter over them
    mud = k.m("MAXIMUM", mud, k.m("MAXIMUM", k.mul(flung, .90), k.mul(k.mul(k.step(k.voro(p, 118), .24, .12), k.step(k.noise(k.map(p, (.6, 1, 1)), 6.0, 4), .44, .60)), k.mul(low(.60, .44), .70))))
    # below the rubbing strip the wheels have thrown the road at it: thickest just behind each arch, thinning out aft in short uneven tongues, gritty, and cut again by the clean tracks of what runs down off the doors
    px = k.xyz(p)[0]
    fan = None
    for wx, far_ in ((1.07, 2.12), (-1.72, 1.05)):            # the front wheel throws it the whole length of both sills, as far as the arch of the rear one
        t_ = k.mul(k.step(px, wx + .05, wx - .03), k.step(px, wx - far_, wx - .10))
        fan = t_ if fan is None else k.m("MAXIMUM", fan, t_)
    sill_ = low(.60, .40)
    foot_ = k.step(k.add(z, k.mul(k.sub(k.noise(k.map(p, (1, 1, .4)), 4.6, 5, .66), .5), .17)), .435, .315)      # the bottom quarter of the doors, its upper edge as ragged as the splashes that made it
    tongue = k.mul(k.step(k.noise(k.map(p, (1, 1, 2.2)), 3.4, 5, .66, .4), .42, .55), k.m("MAXIMUM", fan, k.mul(foot_, .85)))      # what stays on is gathered: short tongues behind either arch and along the foot of the doors, clean red between them
    grit_ = k.mul(k.step(k.add(k.mul(k.noise(k.map(p, (.80, 1, 1.9)), 6.2, 7, .74, .4), .66), k.mul(k.noise(p, 58, 5, .76), .34)), k.lerp(tongue, .58, .38), k.lerp(tongue, .72, .58)), k.lerp(tongue, .30, 1.0))
    fleck_ = k.mul(k.step(k.voro(p, 96), .27, .14), k.m("GREATER_THAN", k.xyz(k.voro(p, 96, "Color"))[1], k.lerp(tongue, .90, .30)))
    track = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.noise(k.map(p, (13, 13, .50)), 1.0, 3, .60, .3), .5)), .044, .012), k.step(k.noise(p, 5.5, 3), .36, .56))
    spray = k.mul(k.mul(sill_, k.m("MAXIMUM", grit_, k.mul(fleck_, .9))), k.sub(1.0, k.mul(track, .85)))
    mud = k.m("MAXIMUM", k.mul(k.mul(mud, k.sub(1.0, k.mul(track, .55))), k.lerp(sill_, 1.0, k.lerp(tongue, .34, .90))), k.mul(spray, .95))
    c = k.mix(k.noise(p, 1.8, 4), tuple(q * .98 for q in CAB_RED), tuple(q * 1.02 for q in CAB_RED))
    c = k.mix(k.mul(mud, k.lerp(sill_, .60, .58)), c, k.mix(k.noise(p, 90, 4), k.mix(sill_, (.068, .062, .054), (.052, .042, .032)), k.mix(sill_, (.145, .132, .114), (.150, .124, .094))))      # road grey, a wet film the red still shows through
    nest = k.mul(k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, .55)), 4.4, 2, .50, .3), .84), k.mul(k.noise(p, 34, 4, .7), .16)), k.lerp(fan, .585, .500), k.lerp(fan, .630, .560)), k.step(k.add(z, k.mul(k.sub(k.noise(p, 15, 4, .66), .5), .16)), .455, .350))      # and the grit itself, tan and dry on top: it gathers in clots a hand wide along the foot of the doors, with the odd grain in between
    speck_ = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 86), .34, .20), k.m("GREATER_THAN", k.xyz(k.voro(p, 86, "Color"))[1], k.lerp(nest, .975, .22))), k.mul(k.step(k.voro(p, 170), .36, .22), k.m("GREATER_THAN", k.xyz(k.voro(p, 170, "Color"))[2], k.lerp(nest, .955, .16))))
    speck_ = k.m("MAXIMUM", speck_, k.mul(nest, k.step(k.add(k.mul(k.noise(p, 62, 6, .76), .7), k.mul(k.noise(p, 19, 4, .6), .3)), .47, .57)))      # where a wheel has thrown a whole handful it has dried into one crust, cracked and eaten at the edges
    speck_ = k.mul(k.mul(speck_, low(.56, .46)), k.sub(1.0, k.mul(track, .5)))
    c = k.mix(k.mul(speck_, k.lerp(nest, .80, .90)), c, k.mix(k.noise(p, 60, 2), (.205, .164, .106), (.325, .272, .188)))
    top_ = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .50, .86)      # bonnet and boot lid: owner-approved R22 mirror-wet clearcoat over the deep red lacquer, keeping road dirt on the flanks
    pick = k.m("GREATER_THAN", k.xyz(k.voro(p, 190, "Color"))[0], .80)
    fine = k.mul(k.step(k.voro(p, 190), .24, .10), pick)      # only the finest drizzle is painted: a millimetre or two
    dull_ = k.add(.35, k.mul(k.step(k.add(k.mul(k.noise(k.map(p, (.55, 1.3, 1)), 2.6, 6, .66), .7), k.mul(k.noise(p, 17, 5, .7), .3)), .38, .62), .65))      # traffic film on the vertical flanks
    cn = k.bump(fine, k.lerp(k.step(z, .90, .80), .10, .32), .0010, k.bump(k.noise(p, 2.6, 2), .06, .02))      # pressed steel is never quite flat (exact R22 bonnet coat normal)
    out(k, bsdf(k, c, k.lerp(mud, k.lerp(k.noise(p, 3, 3), .14, .24), .80), 0, None, coat=k.lerp(k.m("MAXIMUM", mud, speck_), k.lerp(top_, k.lerp(dull_, 1.0, .78), 1.0), .22), coat_r=k.lerp(k.m("MAXIMUM", mud, speck_), k.lerp(top_, k.lerp(dull_, .020, .100), k.lerp(k.noise(p, 5, 3), .010, .025)), .38), coat_n=cn, coat_ior=1.52))
    for nm, col, dull in (("bus_red", (.330, .0085, .0090), .12), ("bus_cream", (.76, .58, .35), .18), ("dd_silver", (.58, .44, .33), .15), ("scooter_silver", (.44, .45, .45), .10), ("scooter_red", (.20, .012, .012), .2), ("car_dark", (.03, .032, .04), .2)):
        m, k = new(nm)
        p = k.obj()
        x, y, z = k.xyz(p)
        up = k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["True Normal"])[2], .35, .80)      # beads sit on roofs and lids; flanks carry runs
        sm = smears(k, k.map(p, .55))
        film, bd = runs(k, k.map(p, 1.15))
        gate = k.step(k.noise(p, 5, 4), .36, .62)
        beads = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 92), .33, .11), gate), k.mul(k.step(k.voro(p, 205), .32, .12), .7))
        beads = k.m("MAXIMUM", k.mul(beads, k.lerp(up, .65, 1.0)), k.mul(bd, k.sub(1.0, up)))
        mud = k.mul(k.step(k.add(z, k.mul(k.noise(p, 7, 7, .72), .34)), .70, .36), k.step(k.noise(p, 34, 6, .78), .30, .60))
        spat = k.mul(k.step(k.voro(p, 150), .26, .12), k.step(k.add(z, k.mul(k.noise(p, 5, 4), .40)), .95, .48))      # flung road dirt
        mud = k.m("MAXIMUM", mud, k.mul(spat, .8))
        soot = k.mul(k.step(k.noise(k.map(p, (1.6, 1.6, .16)), 2.4, 7, .7), .44, .68), .35 + dull * .5)
        c = k.mix(k.noise(p, 1.8, 4), tuple(q * .78 for q in col), col)
        c = k.tint(c, k.mix(k.noise(p, 240, 4, .7), (.90, .90, .90), (1.08, 1.08, 1.08)))
        c = k.mix(k.mul(k.m("MAXIMUM", k.mul(sm, .5), soot), .35 + dull * .55), c, tuple(q * .20 + .008 for q in col))
        c = k.mix(k.mul(film, .20 + dull * .4), c, (.045, .030, .018))
        if nm == "bus_cream":                                 # diesel soot off the roof and road spray off the wheels, drawn down the cream in uneven upright runs
            pull_ = k.mul(k.step(k.add(k.mul(k.noise(k.map(p, (11, 11, .42)), 1.0, 6, .68, .3), .74), k.mul(k.noise(k.map(p, (34, 34, 1.3)), 1.0, 4, .66), .26)), .46, .62), k.step(k.noise(p, 1.9, 4, .6), .34, .60))
            c = k.mix(k.mul(pull_, .50), c, (.115, .078, .046)); c = k.mix(k.mul(k.step(k.add(z, k.mul(k.noise(p, 3.4, 6, .7), .7)), 1.35, .55), .40), c, k.tint(c, (.42, .36, .29)))
        c = k.mix(k.mul(mud, .84), c, (.042, .029, .019))
        gloss = k.m("ADD", k.mul(sm, .55), k.mul(mud, .8), clamp=True)
        bn = k.bump(beads, .85, .0016, k.bump(k.noise(p, 3.2, 3), .10, .02))
        out(k, bsdf(k, c, k.lerp(gloss, .34, .82), 0, k.bump(k.add(k.noise(p, 90, 5, .7), k.mul(mud, .8)), .30, .0012), coat=k.m("MAXIMUM", k.lerp(gloss, 1.0 - dull * .45, .10), beads), coat_r=k.lerp(gloss, max(.028, .045 + dull * .06), .30), coat_n=bn, coat_ior=1.5))
    emit("saloon_lamp", (1, .74, .44), 9.0)
    m, k = new("saloon_lining")                              # nicotine-yellow laminate, itself lit by the tubes
    p = k.obj()
    c = k.tint(k.mix(k.noise(p, 3, 5), (.36, .27, .16), (.52, .41, .26)), k.mix(smears(k, k.map(p, .8)), (1, 1, 1), (.6, .55, .46)))
    out(k, bsdf(k, c, .55, emit=k.tint(c, (1, .72, .42)), estr=.65))
    simple("seat_blue", (.030, .060, .125), .8, 0, .4, 18, .4); simple("seat_red", (.150, .022, .022), .8, 0, .4, 18, .4)
    m, k = new("taxi_silver")                                # silver metallic lacquer, wet. The panel under it is Class-A (modules/taxi.py): nothing painted here is as wide as a hand, or it is read as a dent
    p = k.obj()
    pick = k.m("GREATER_THAN", k.xyz(k.voro(p, 170, "Color"))[0], .4)
    c = k.mix(k.noise(p, 2.4, 4), (.296, .296, .293), (.312, .310, .306))
    c = k.mix(k.mul(k.step(k.noise(p, 420, 2, .6), .56, .78), .36), c, (.53, .526, .515))      # the flake in it
    flat_ = k.step(k.xyz(k.n("ShaderNodeTexCoord").outputs["Normal"])[2], .45, .85)      # road film settles where a panel lies open to the sky; the pillars and the doors are washed clean
    dry_ = k.mul(k.step(k.add(k.mul(k.noise(p, 3.4, 5, .64), .7), k.mul(k.noise(k.map(p, (1, 1, .35)), 17, 4, .66), .3)), .40, .62), k.lerp(flat_, .12, .60))
    out(k, bsdf(k, k.tint(c, k.mix(dry_, (1, 1, 1), (.80, .79, .77))), k.lerp(dry_, .430, .540), .76, None, coat=k.lerp(dry_, 1.0, .70), coat_r=k.lerp(dry_, .050, .130), coat_n=k.bump(k.mul(k.step(k.voro(p, 170), .30, .12), pick), .30, .0012), coat_ior=1.62))      # the coat bends round the drops and nothing else: deep enough a lacquer for the roof and the quarter panel to carry the street round their curve unbroken
    for nm, tint_ in (("car_glass", 1.0), ("car_glass_rear", .30)):                                 # tinted safety glass crowded with rain: drops of four sizes, each a lens with a lit rim, and a few that have run
        m, k = new(nm)
        p = k.obj()
        pick = lambda sc, q: k.m("GREATER_THAN", k.xyz(k.voro(p, sc, "Color"))[0], q)
        dr = None
        for sc, r0, r1, q, amp in ((30, .22, .11, .58, 1.0), (58, .28, .12, .36, .95), (105, .31, .13, .22, .8), (190, .33, .15, .18, .55)):
            d_ = k.mul(k.mul(k.step(k.voro(p, sc), r0, r1), pick(sc, q)), amp)
            dr = d_ if dr is None else k.m("MAXIMUM", dr, d_)
        film, rb = runs(k, k.map(p, 1.3))
        dr = k.m("MAXIMUM", dr, k.mul(rb, .8))
        gx, gy, gz = k.xyz(p)                                      # two wipers have just crossed the windscreen: inside their arcs only a fresh sprinkle, a ridge of pushed water along the edge
        arc = None
        for oy, rad in ((.46, .60), (-.18, .60)):
            q = k.n("ShaderNodeVectorMath", {0: k.comb(0, gy, k.mul(gz, 1.35)), 1: k.comb(0, oy, .96 * 1.35)}, operation="DISTANCE").outputs["Value"]
            arc = q if arc is None else k.m("MINIMUM", arc, q)
        front = k.step(gx, .16, .24)
        swept, ridge = k.mul(front, k.step(arc, .600, .585)), k.mul(front, k.mul(k.step(arc, .585, .598), k.step(arc, .622, .606)))
        fresh = k.mul(k.step(k.voro(p, 88), .20, .09), pick(88, .66))
        dr = k.m("MAXIMUM", k.lerp(swept, dr, fresh), k.mul(ridge, k.step(k.noise(p, 60, 3), .38, .55)))
        rear = nm == "car_glass_rear"
        if rear:
            film, runs_ = k.mul(film, k.sub(1.0, k.mul(swept, .9))), .12
        else:                                                 # on the doors the rain runs down in ropes: a lamp or a lit shop front lying across the pane is cut into upright lengths. No wiper reaches them
            side_ = k.step(k.m("ABSOLUTE", k.xyz(k.n("ShaderNodeTexCoord").outputs["Normal"])[1]), .55, .75)
            film, runs_ = k.mul(film, k.sub(1.0, k.mul(k.mul(swept, k.sub(1.0, side_)), .9))), k.lerp(side_, .12, .30)
        n = k.bump(k.add(dr, k.mul(film, runs_)), 1.0, .0021 if rear else .0046)      # the back window faces the signs: painted drops no deeper than this only blur them, the standing beads (modules/vehicles.py) do the breaking up
        t = k.n("ShaderNodeBsdfTransparent", {"Color": k.mix(dr, tuple(q * tint_ for q in (.80, .82, .81)), tuple(q * tint_ for q in (.62, .64, .63)))})      # tinted a shade: he is seen through it, and so is the street that lies in it
        df = k.n("ShaderNodeMixShader", {0: .5, 1: k.n("ShaderNodeBsdfDiffuse", {"Color": (.78, .75, .70, 1), "Normal": n}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.86, .83, .78, 1), "Normal": n})})
        ent = k.sub(1.0, k.n("ShaderNodeNewGeometry").outputs["Backfacing"])
        gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": k.lerp(dr, .015, .05), "Normal": n})
        fr = k.m("ADD", k.mul(k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.55 if rear else 1.50, "Normal": n}).outputs[0], ent), k.lerp(dr, .85, 1.15) if rear else k.mul(k.lerp(dr, .78, 1.08), k.lerp(side_, 1.0, .46))), .015 if rear else .004, clamp=True)      # neither the signs behind nor the lamps over the footway may lie in it brighter than the man at the wheel
        out(k, k.n("ShaderNodeMixShader", {0: fr, 1: k.n("ShaderNodeMixShader", {0: k.add(.010, k.mul(dr, .10)), 1: t, 2: df}), 2: gl}))
    m, k = new("bus_glass")                                 # dark-tinted, rain-streaked, filmed with traffic dirt; the lit saloon glows through
    p = k.obj()
    film, bd = runs(k, k.map(p, 1.0))
    sm = smears(k, k.map(p, .6))
    dr = k.m("MAXIMUM", bd, k.mul(k.step(k.voro(p, 120), .30, .10), k.step(k.noise(p, 6, 3), .45, .6)))
    n = k.bump(k.add(dr, k.mul(film, .5)), .9, .0028)
    ent = k.sub(1.0, k.n("ShaderNodeNewGeometry").outputs["Backfacing"])
    df = k.n("ShaderNodeBsdfDiffuse", {"Color": (.085, .072, .055, 1)})
    tr = k.n("ShaderNodeBsdfTransparent", {"Color": k.mix(k.m("MAXIMUM", film, dr), (.46, .45, .43), (.27, .26, .24))})
    b = k.n("ShaderNodeMixShader", {0: k.add(.020, k.mul(sm, .12)), 1: tr, 2: df})
    gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": k.lerp(sm, .02, .16), "Normal": n})
    out(k, k.n("ShaderNodeMixShader", {0: k.m("ADD", k.mul(k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.52, "Normal": n}).outputs[0], ent), .95), .012, clamp=True), 1: b, 2: gl}))
    m, k = new("lamp_glass")                                # clear pressed lens: upright optical flutes two centimetres apart, two cuts across, rain on the outside
    p = k.obj()
    _, y, z = k.xyz(p)
    fl = k.m("ABSOLUTE", k.m("SINE", k.mul(y, 150)))
    cut = k.step(k.m("ABSOLUTE", k.sub(k.m("PINGPONG", k.sub(z, .706), .061), .0)), .0030, .0006)
    dr = k.mul(k.step(k.voro(p, 130), .33, .10), k.step(k.noise(p, 14, 3), .42, .58))
    n = k.bump(k.add(k.add(k.mul(k.pow(fl, .7), 1.6), k.mul(cut, -.8)), k.mul(dr, .6)), .8, .0016)
    up_ = k.n("ShaderNodeVectorTransform", {0: (0, 0, 1)}, vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD").outputs[0]
    out(k, k.n("ShaderNodeBsdfGlass", {"Color": (.98, .97, .94, 1), "Roughness": .045, "Anisotropy": .60, "Tangent": up_, "IOR": 1.52, "Normal": n}))
    simple("throat", (.0035, .0035, .0035), .9, spec=.1)       # the radiator behind the grille: no light comes back
    m, k = new("car_chrome")
    p = k.obj()
    dr = k.mul(k.step(k.voro(p, 170), .30, .10), k.step(k.noise(p, 9, 3), .44, .60))
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 11, 5), .50, .78), (.86, .86, .85), (.62, .61, .59)), k.lerp(k.noise(p, 14, 3), .025, .075), 1.0, k.bump(dr, .5, .0014)))
    m, k = new("tyre")                                      # wet rubber
    p = k.obj()
    wet_ = k.step(k.noise(p, 9, 5, .65), .30, .62)
    c = k.mix(k.step(k.noise(p, 24, 5, .6), .35, .75), (.0140, .0132, .0128), (.0260, .0240, .0225))
    out(k, bsdf(k, c, k.lerp(k.noise(p, 55, 3), .48, .74), 0, k.bump(k.noise(p, 330, 3), .5, .002), coat=k.lerp(wet_, .45, .75), coat_r=k.lerp(wet_, .16, .07), coat_n=k.bump(k.noise(p, 60, 4), .35, .002)))
    m, k = new("hubcap")                                    # satin silver paint, brake dust and road film in the dish
    p = k.obj()
    ox, _, oz = k.xyz(p)
    rad = k.m("SQRT", k.add(k.mul(ox, ox), k.mul(oz, oz)))
    dust = k.m("ADD", k.mul(k.step(k.noise(p, 26, 6, .7), .40, .72), .55), k.mul(k.m("MAXIMUM", k.step(rad, .092, .060), k.step(rad, .190, .206)), .25), clamp=True)
    flung_ = k.mul(k.step(k.add(rad, k.mul(k.sub(k.noise(p, 15, 6, .70), .5), .14)), .135, .215), k.step(k.noise(p, 48, 5, .74), .36, .62))      # brake dust and road spray, thick at the rim and thinning in towards the badge
    dr = k.mul(k.step(k.voro(p, 170), .33, .08), k.step(k.noise(p, 18, 3), .42, .58))
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    sunk_, rub_ = k.step(pt, .497, .455), k.mul(k.step(pt, .503, .545), k.step(k.noise(p, 38, 5, .7), .30, .56))      # brake dust lies in the slots and round their roots, the ribs between them are rubbed bright
    c = k.mix(k.m("MAXIMUM", k.mul(dust, .55), k.mul(flung_, .78)), k.mix(k.noise(p, 7, 4), (.330, .328, .320), (.450, .446, .435)), (.092, .079, .063))
    c = k.mix(k.mul(sunk_, .82), c, (.026, .022, .018)); c = k.mix(k.mul(rub_, .70), c, (.700, .690, .670))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", dust, sunk_), k.lerp(rub_, .30, .20), .54), k.lerp(k.m("MAXIMUM", dust, sunk_), .88, .45), k.bump(k.noise(p, 160, 4, .7), .25, .0008), coat=.7, coat_r=.06, coat_n=k.bump(dr, .8, .0018)))
    m, k = new("bumper")                                    # black polyurethane in the rain: beads crowd along it and the film between them is here still, there dragged dull, so a lamp behind draws a broken line along its top edge and never a ruled one
    p = k.obj()
    lie = k.step(k.add(k.mul(k.noise(k.map(p, (1, 1, 2.2)), 9, 5, .64), .70), k.mul(k.noise(p, 38, 4, .7), .30)), .40, .60)
    bd = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 96), .34, .11), k.step(k.noise(p, 7, 4), .38, .58)), k.mul(k.step(k.voro(p, 210), .33, .12), .6))
    c = k.mix(k.step(k.noise(p, 9, 5, .6), .35, .75), (.0084, .0081, .0078), (.0106, .0102, .0098)); c = k.mix(k.mul(lie, k.lerp(k.step(k.xyz(k.n("ShaderNodeNewGeometry").outputs["Normal"])[2], .30, .85), .14, .34)), c, (.0220, .0212, .0202))      # and a breath of road film where it has dried
    out(k, bsdf(k, c, k.lerp(lie, .26, .42), 0, k.bump(k.noise(p, 160, 4, .7), .25, .0008), coat=1.0, coat_r=k.lerp(bd, k.lerp(lie, .014, .036), .016), coat_n=k.bump(k.add(bd, k.mul(k.noise(p, 17, 2, .45), .50)), .8, .0013), coat_ior=1.74))
    simple("trim_black", (.012, .012, .012), .35)
    simple("seat_dark", (.03, .028, .026), .8)
    m, k = new("bus_tail")                                  # big ribbed lens with its bulb burning behind the middle (UV is metric across each lens)
    ox, oy, oz = k.xyz(k.obj())
    cell = k.mul(k.pow(k.m("ABSOLUTE", k.m("SINE", k.mul(oz, 190))), .5), k.pow(k.m("ABSOLUTE", k.m("SINE", k.mul(oy, 160))), .5))
    pedal = k.xyz(k.n("ShaderNodeObjectInfo").outputs["Color"])[0]      # 1 running, 0 braking (modules/vehicles.py)
    out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": k.mix(cell, (1, .012, .005), (1, .034, .012)), "Strength": k.mul(k.add(.40, k.mul(cell, .75)), k.lerp(pedal, 21.0, 6.3))}), 1: bsdf(k, (.28, .008, .008), .12, normal=k.bump(cell, .5, .003), coat=1.0, coat_r=.04)}))
    # moulded acrylic, dyed through: prisms inside, rain outside, the lit well showing through
    for nm, dye, body in (("tail_lens", (.84, .027, .022), (.20, .004, .004)), ("tail_amber", (.95, .20, .014), (.36, .080, .006)), ("clear_lens", (.80, .70, .62), (.20, .165, .135))):      # the dyes let a few hundredths of the other colours through: nothing where the lamp is dim, a pale core where one looks straight into the bulb
        m, k = new(nm)
        p = k.obj()
        _, oy, oz = k.xyz(p)
        ry, rz = k.m("ABSOLUTE", k.m("SINE", k.mul(oy, math.pi / .0135))), k.m("ABSOLUTE", k.m("SINE", k.mul(oz, math.pi / .0120)))      # the very ribs of the moulding: modules/taxi.py PRISM
        cell = k.mul(k.step(ry, .10, .78), k.lerp(k.step(rz, .10, .72), .34, 1.0))
        block = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", k.mul(oy, 1 / .0135)), k.m("FLOOR", k.mul(oz, 1 / .0120)), 1.7)}, noise_dimensions="3D").outputs[1])[0]      # each prism is cut at an angle of its own: one passes the bulb on, its neighbour rather less of it
        dr = k.mul(k.step(k.voro(p, 120), .33, .06), k.step(k.noise(p, 12, 3), .40, .58))
        n = k.bump(k.add(k.mul(k.noise(p, 260, 2), .2), dr), .8, .0016)
        low_ = .30 if nm == "clear_lens" else .085
        cl = k.n("ShaderNodeBsdfTransparent", {"Color": k.tint(k.mix(cell, tuple(x * low_ * (1.0 if x > .5 or nm == "clear_lens" else .25) for x in dye), dye), k.mix(block, (.70, .70, .70), (1.0, 1.0, 1.0)))})      # down in a groove the dye is thick
        df = k.n("ShaderNodeMixShader", {0: .5, 1: k.n("ShaderNodeBsdfDiffuse", {"Color": (*body, 1), "Normal": n}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (*(min(1, x * 1.6) for x in body), 1), "Normal": n})})
        gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .035, "Normal": n})
        out(k, k.n("ShaderNodeMixShader", {0: k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5, "Normal": n}).outputs[0], .9), 1: k.n("ShaderNodeMixShader", {0: k.add(.085, k.mul(smears(k, k.map(p, 2)), .10)), 1: cl, 2: df}), 2: gl}))
    # cab trim, seen by its own dome lamp
    emit("cab_dome", (1, .74, .44), 3.5); emit("cab_dash", (1, .60, .27), 9.0); emit("cab_meter", (1, .10, .02), 3.0)
    simple("cab_vinyl", (.200, .135, .080), .62, 0, .35, 9, .3); simple("cab_cover", (.060, .056, .052), .86, 0, .25, 11, .5); cloth_of("cab_collar", ((.30, .30, .28), (.24, .23, .20), (.34, .33, .31)), 12); simple("cab_lining", (.42, .37, .29), .85, 0, .2, 6); cloth_of("coat_white", ((.20, .20, .19), (.17, .17, .165)), 8); cloth_of("shirt_driver", ((.18, .22, .28), (.25, .245, .23), (.105, .125, .115), (.235, .165, .140), (.16, .15, .11)), 10)
    m, k = new("tail_dark")
    out(k, bsdf(k, (.20, .008, .008), .12, normal=k.bump(k.voro(k.obj(), 70, rand=.2), .5, .003), emit=(1, .03, .01), estr=.55))
    m, k = new("amber_lens")                                # clear ribbed corner lens: one sees the lit amber bulb through it, drawn out by the ribs, and its glow on the walls of the housing
    p = k.obj()
    _, y, z = k.xyz(p)
    fl = k.m("ABSOLUTE", k.m("SINE", k.mul(z, 215)))
    n = k.bump(k.add(k.mul(fl, .7), k.step(k.voro(p, 130), .32, .08)), .9, .0020)
    d2 = k.add(k.pow(k.mul(k.sub(k.m("ABSOLUTE", y), .795), 27), 2), k.pow(k.mul(k.sub(z, .768), 17), 2))
    sp, wide_ = k.m("EXPONENT", k.mul(d2, -1.6)), k.m("EXPONENT", k.mul(d2, -.28))
    glow_ = k.n("ShaderNodeEmission", {"Color": k.mix(sp, (1, .42, .10), (1, .66, .30)), "Strength": k.mul(k.lerp(fl, .50, 1.0), k.add(k.mul(sp, 3.2), k.mul(wide_, .45)))})
    see = k.n("ShaderNodeMixShader", {0: .55, 1: k.n("ShaderNodeAddShader", {0: glow_, 1: k.n("ShaderNodeBsdfDiffuse", {"Color": k.mix(fl, (.045, .034, .022), (.17, .13, .085)), "Normal": n})}), 2: k.n("ShaderNodeBsdfTransparent", {"Color": (.90, .86, .78, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: k.m("ADD", k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5, "Normal": n}).outputs[0], .9), .03), 1: see, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, .98, .95, 1), "Roughness": .04, "Normal": n})}))
    m.cycles.emission_sampling = "NONE"
    m, k = new("lens_white")                                # opal acrylic roof box
    out(k, bsdf(k, (.70, .66, .58), .25, sss=.3, emit=(1, .78, .48), estr=.55))
    simple("mirror", (.80, .80, .80), .02, 1.0, .05)

def build_props():
    # striped awning: polythene tarp, translucent and wet
    for nm, a, b in (("tarp_green", (.022, .105, .058), (.40, .34, .22)), ("tarp_red", (.182, .0088, .0102), (.160, .0080, .0094))):
        m, k = new(nm)
        p = k.obj()
        u = k.xyz(k.uv())
        st = k.step(k.m("FRACT", k.mul(u[0], 1.0)), .495, .505)
        c = k.mix(st, a, b)
        d = k.step(k.noise(k.map(p, (3, 3, .8)), 3, 6, .65), .42, .72)
        c = k.mix(k.mul(d, .55), c, (.04, .026, .015))
        wet_ = 0.0
        if nm == "tarp_red":                                  # the cafe's: heavy canvas, soaked since the afternoon. Soot has run down it in streaks, and between them the rain stands on it
            run_ = k.step(k.add(k.mul(k.noise(k.map(p, (10, 10, .9)), 1.0, 5, .66, .3), .75), k.mul(k.noise(p, 14, 5, .7), .25)), .44, .62)
            c = k.mix(k.mul(run_, .62), c, (.020, .011, .009)); wet_ = k.lerp(run_, .70, .25)
        n = k.bump(k.step(k.voro(p, 105), .36, .1), .4, .0016, k.bump(k.noise(p, 5, 5, .6, .6), .8, .03))
        s = bsdf(k, c, k.lerp(k.noise(p, 6, 3), .16, .42), 0, n, coat=wet_, coat_r=.09)
        out(k, k.n("ShaderNodeMixShader", {0: .20 if nm == "tarp_red" else .34, 1: s, 2: k.n("ShaderNodeBsdfTranslucent", {"Color": c, "Normal": n})}))
    # brushed stainless, dented, greasy
    m, k = new("stainless")
    p = k.obj()
    br = k.noise(k.map(p, (3, 3, 240)), 1.0, 4, .7)
    scr = k.m("MAXIMUM", k.step(k.noise(k.map(p, (5, 95, 95), (0, 0, 0), (.2, .1, .5)), 1.0, 5, .75), .63, .70), k.step(k.noise(k.map(p, (80, 6, 80), (0, 0, 0), (.1, .3, -.4)), 1.0, 5, .75), .64, .71))
    g = k.step(k.noise(p, 3.0, 8, .72), .50, .72)
    run = k.mul(k.step(k.noise(k.map(p, (17, 17, .9)), 1.0, 6, .68), .54, .68), k.step(k.noise(p, 2.2, 4), .42, .60))      # sauce and rust running from the seams
    c = k.mix(k.mul(g, .34), k.mix(br, (.40, .39, .375), (.62, .605, .575)), (.21, .17, .125))
    c = k.mix(k.mul(run, .62), c, (.095, .050, .022)); c = k.mix(k.mul(scr, .45), c, (.80, .78, .74))
    wet = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 72), .31, .08), k.step(k.noise(p, 6, 4), .42, .58)), k.step(k.noise(p, 2.6, 5, .6), .57, .62))
    dent = k.bump(k.add(k.add(k.mul(k.noise(p, 4.2, 2), 7), k.mul(k.voro(p, 11, feature="SMOOTH_F1"), 2.0)), k.add(k.mul(br, .10), k.mul(scr, .10))), .50, .0055)
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", k.mul(g, .6), run), k.lerp(br, .12, .24), .42), k.lerp(run, 1.0, .55), dent, coat=k.lerp(wet, .05, .95), coat_r=.04, coat_n=k.bump(wet, .8, .0030)))
    # foam boxes: EPS bead texture, rust weeping, grime
    m, k = new("styrofoam")
    p = k.obj()
    v = k.voro(p, 320)
    r1 = k.step(k.add(k.mul(k.noise(k.map(p, (6, 6, .9)), 1.6, 6, .65), .6), k.mul(k.noise(p, 9, 5, .7), .4)), .520, .640)
    c = k.mix(k.mul(r1, .58), k.mix(k.noise(p, 2.1, 6, .7), (.335, .322, .292), (.445, .430, .390)), k.mix(k.noise(p, 17, 4), (.215, .088, .024), (.330, .175, .060)))      # rust weeping off the crate nails, nothing worse
    c = k.mix(k.step(k.noise(p, 4, 6, .66), .42, .70, 0, .38), c, (.150, .118, .078))
    drip = k.mul(k.step(k.noise(k.map(p, (26, 26, 1.1)), 1.0, 4, .6), .60, .70), k.step(k.noise(p, 3.1, 3), .40, .58))      # fish water and rust, run down and dried
    c = k.mix(k.mul(drip, .48), c, (.135, .072, .026))
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    c = k.mix(k.mul(k.step(pt, .505, .545), k.step(k.noise(p, 26, 5, .7), .40, .60)), c, (.105, .080, .052))      # edges rubbed grey by every hand and hook
    b = bsdf(k, c, k.lerp(k.noise(p, 6, 3), .28, .6), 0, k.bump(k.add(k.add(v, k.mul(k.noise(p, 30, 4), .9)), k.mul(k.step(k.voro(p, 23), .16, .06), -1.6)), .6, .0013), sss=.08, coat=.34, coat_r=.12, coat_n=k.bump(k.step(k.voro(p, 105), .30, .10), .7, .0018))
    out(k, b)
    simple("pot_clay", (.24, .085, .040), .7, 0, .4, 12, .3)
    simple("leaf_green", (.050, .130, .035), .45, 0, .5, 20)
    simple("tape", (.46, .30, .06), .3)
    simple("crate_green", (.020, .145, .065), .42, 0, .5, 12, .2, .2)
    simple("crate_red", (.30, .014, .014), .42, 0, .5, 12, .2, .2)
    simple("crate_blue", (.020, .055, .20), .42, 0, .5, 12, .2, .2)
    simple("basket_yellow", (.50, .32, .02), .42, 0, .5, 12, .2, .2)
    simple("bucket_red", (.36, .014, .012), .30, 0, .4, 8)
    simple("bin_grey", (.13, .125, .115), .40, 0, .5, 7, .2, .2)
    m, k = new("fishball")
    p = k.obj()
    c = k.mix(k.step(k.noise(p, 26, 5, .7), .32, .68), (.36, .105, .010), (.78, .400, .062))
    out(k, bsdf(k, c, .30, 0, k.bump(k.noise(p, 130, 4, .7), .6, .0016), sss=.14, coat=1.0, coat_r=.028, coat_ior=1.55, coat_n=k.bump(k.noise(p, 60, 3), .5, .002)))      # fried skin under curry gravy
    m, k = new("siumai")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 38, 5, .7), .34, .66), (.50, .27, .022), (.86, .60, .150)), .32, 0, k.bump(k.noise(p, 110, 4, .7), .6, .0018), sss=.14, coat=1.0, coat_r=.04, coat_ior=1.52))
    m, k = new("waffle")
    p = k.obj()
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    web = k.mul(k.step(pt, .496, .462), k.step(k.xyz(p)[2], 1.70, 1.45))      # batter thin and shadowed between the bubbles; what hangs in the roast shop's window over the way wears the same crust and has no web
    crown = k.step(pt, .512, .565)                            # and the iron has browned the top of each
    c = k.mix(k.step(k.noise(p, 27, 5, .72), .32, .68), (.46, .180, .032), (.86, .52, .15))
    c = k.mix(k.mul(crown, k.lerp(k.step(k.noise(p, 44, 4, .7), .34, .64), .30, .72)), c, (.440, .165, .036)); c = k.mix(k.mul(web, .78), c, (.150, .050, .011))
    toast = k.step(k.add(k.mul(k.noise(p, 9, 3, .6), .75), k.mul(k.noise(p, 62, 4, .7), .25)), .44, .64)      # the iron is hotter in the middle than at the hinge: some bubbles pale, some nearly burnt, one side of a sheet darker than the other
    c = k.mix(k.mul(toast, .62), c, k.tint(c, (.60, .44, .30))); c = k.mix(k.mul(k.step(k.noise(p, 150, 3, .7), .60, .74), k.lerp(toast, .12, .50)), c, (.170, .056, .013))      # and freckles where the sugar caught
    fat = k.step(k.noise(p, 31, 4, .65), .40, .66)        # brushed with oil: a broken sheen, not a varnish
    out(k, bsdf(k, c, k.lerp(fat, .56, .38), 0, k.bump(k.add(k.noise(p, 90, 5, .72), k.mul(k.noise(p, 340, 3, .7), .35)), .8, .0022), sss=.03, coat=k.lerp(fat, .10, .50), coat_r=k.lerp(k.noise(p, 70, 3), .14, .30)))
    simple("curry", (.40, .17, .02), .08, 0, .3, 9)
    m, k = new("roast")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 9, 5), (.12, .022, .008), (.36, .095, .022)), .16, 0, k.bump(k.noise(p, 14, 4), .5, .01), coat=.85, sss=.03))      # mahogany, and lacquered with its own fat
    m, k = new("roast_dark")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 11, 5), (.16, .022, .008), (.44, .10, .022)), .14, 0, k.bump(k.noise(p, 16, 4), .5, .008), coat=.6, coat_r=.08))
    m, k = new("charsiu")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 14, 5), (.16, .012, .008), (.38, .045, .018)), .18, 0, k.bump(k.noise(p, 22, 4), .5, .008), coat=.7, coat_r=.06, sss=.02))
    m, k = new("tile_white")
    p = k.obj()
    bk = k.n("ShaderNodeTexBrick", {"Vector": k.uv(), "Color1": (.62, .58, .48, 1), "Color2": (.55, .50, .40, 1), "Mortar": (.22, .16, .10, 1), "Scale": 1, "Mortar Size": .004, "Brick Width": .10, "Row Height": .10}, offset=0.0)
    out(k, bsdf(k, k.tint(k.mix(k.step(k.noise(p, 4, 5), .5, .8, 0, .6), bk.outputs[0], (.28, .15, .05)), (.55, .55, .55)), .22))
    m, k = new("fish")                                      # wet mackerel on ice. UV: along the body, round it from the back
    p = k.obj()
    t, a, _ = k.xyz(k.uv())
    bk_ = k.m("COSINE", k.mul(a, 6.2831853))                 # 1 along the back, -1 at the belly
    bar = k.step(k.add(k.m("SINE", k.add(k.mul(t, 88), k.mul(k.noise(p, 34, 3), 5.0))), k.mul(bk_, 1.6)), .75, 1.35)
    flank = k.mix(k.noise(p, 60, 4), (.40, .43, .45), (.70, .72, .72))
    c = k.mix(k.step(bk_, .10, .62), flank, (.115, .150, .160))
    c = k.mix(k.mul(k.mul(bar, k.step(bk_, .1, .55)), .62), c, (.035, .050, .056))
    c = k.mix(k.step(bk_, -.45, -.85), c, (.86, .84, .79))
    c = k.mix(k.mul(k.step(k.m("ABSOLUTE", k.sub(t, .205)), .010, .003), .8), c, (.10, .055, .045))      # gill
    sc = k.voro(k.map(k.uv(), (150, 46, 1)), 1.0, rand=.35)
    irid = k.mix(k.noise(p, 22, 3), (1.05, .92, .98), (.90, 1.03, 1.10))
    out(k, bsdf(k, k.tint(c, irid), .20, k.lerp(k.step(bk_, -.5, .7), .72, .25), k.bump(sc, .5, .0012), coat=1.0, coat_r=.04, coat_n=k.bump(k.step(k.voro(p, 120), .30, .08), .7, .0016)))
    m, k = new("ice")
    p = k.obj()
    out(k, bsdf(k, (.74, .82, .86), .05, 0, k.bump(k.voro(p, 85), .6, .006), sss=.25, coat=1.0, coat_r=.02))
    simple("kettle_tin", (.50, .49, .46), .22, 1.0, .4, 9, .1)
    simple("cardboard", (.30, .20, .11), .8, 0, .4, 8, .3)
    simple("bag_plastic", (.40, .03, .03), .2)
    simple("food_white", (.70, .66, .56), .5)


def build_people():
    poncho("pon_dark", (.104, .116, .132), .38, .62, 1.0, .60)      # smoked, not black: lit from behind it is grey and one sees arms in it
    poncho("pon_black", (.062, .070, .083), .38, .60, .8, .60)
    poncho("pon_olive", (.262, .232, .176), .38, .68, 1.0, .60)      # a pale warm olive gone beige in the wash
    poncho("pon_clear", (.188, .192, .190), .46, .46, 0.0, .62, .30)
    poncho("pon_navy", (.024, .032, .054), .20, .19)
    canvas("canvas_olive", (.038, .033, .020), (.135, .115, .070)); canvas("canvas_navy", (.012, .015, .024), (.045, .055, .080)); canvas("canvas_dark", (.016, .015, .0145), (.062, .058, .054))
    m, k = new("skin")                                      # pores, stubble shadow, blotch and rain damp over the scan-based head
    p = k.obj()
    c = k.mix(k.noise(p, 15, 6, .66), (.195, .099, .061), (.319, .180, .115))
    c = k.mix(k.step(k.noise(p, 34, 5, .7), .50, .70, 0, .55), c, (.355, .149, .102))      # flushed patches
    c = k.mix(k.step(k.noise(p, 90, 4, .7), .58, .72, 0, .38), c, (.167, .089, .060))      # freckles, spots
    c = k.tint(c, k.mix(k.noise(p, 420, 3, .7), (.80, .79, .78), (1.16, 1.16, 1.16)))
    pore = k.voro(p, 620)
    oil = k.step(k.noise(p, 24, 5, .65), .42, .62)
    dew = k.step(k.voro(p, 210), .22, .08)
    out(k, bsdf(k, c, k.lerp(oil, .57, .76), 0, k.bump(k.add(k.add(k.mul(pore, .9), k.mul(k.noise(p, 300, 3), .5)), k.mul(k.noise(p, 60, 4, .6), 1.2)), .6, .0009), coat=k.lerp(oil, .14, .03), coat_r=.34, coat_n=k.bump(dew, .5, .0008), sss=.07))
    from . import heads
    u0, v0, u1, v1 = heads.CROP
    for q_, nm in enumerate(heads.SKINS):                     # photographed faces: pores, capillaries, stubble and lips are the scan's; the rain and the lamplight are ours. Tungsten warms them enough: the scans are cooled by a twelfth, or a man under stall bulbs turns to orange plastic
        m, k = new(f"skin_{q_}")
        p = k.obj()
        uv = k.map(k.uv(), (1 / (u1 - u0), 1 / (v1 - v0), 1), (-u0 / (u1 - u0), -v0 / (v1 - v0), 0))
        c = k.img(image(heads.skin(nm)), uv)
        lum = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
        c = k.tint(c, k.mix(k.noise(p, 9, 4), (.572, .567, .562), (.744, .747, .749)))
        cu, cv, _ = k.xyz(uv)                                 # where on the face we are, from the scan's own picture: heads stand at 1.5 m in the crowd and at the wheel, and measured from their object's origin the lines of the forehead ran over cheeks, throats and napes
        fz, fy = k.sub(.112, k.mul(k.sub(cu, .57), .319)), k.mul(k.sub(cv, .45), .615)
        tz = k.mul(k.step(k.m("ABSOLUTE", fy), .030, .010), k.step(fz, .085, .105))      # forehead, bridge and tip of the nose: where a face shines
        tz = k.m("MAXIMUM", tz, k.mul(k.step(k.m("ABSOLUTE", k.sub(k.m("ABSOLUTE", fy), .036)), .016, .004), k.mul(k.step(k.m("ABSOLUTE", k.sub(fz, .098)), .016, .004), .8)))      # and over the cheekbones
        c = k.mix(k.mul(k.step(k.m("ABSOLUTE", k.sub(k.m("ABSOLUTE", fy), .038)), .024, .006), k.mul(k.step(k.m("ABSOLUTE", k.sub(fz, .086)), .026, .008), .20)), c, k.tint(c, (1.08, .93, .89)))      # heat of the pans in the cheeks
        oil = k.step(k.noise(p, 24, 5, .65), .40, .62)
        dew = k.mul(k.step(k.voro(p, 230), .24, .08), k.step(k.noise(p, 30, 3), .45, .60))
        big = k.lerp(tz, .55, 1.0)                            # pores: open on the nose, close on the cheeks, stretched along the skin's own creases
        pore = k.mul(k.step(k.voro(k.map(p, (1, 1, .72)), 540), .42, .06), big)
        fine = k.voro(k.map(p, (1, .8, 1.3)), 1250)
        rel = k.sub(k.add(k.mul(lum, 2.2), k.add(k.mul(fine, .28), k.mul(k.noise(p, 280, 3), .22))), k.mul(pore, .75))
        ay = k.m("ABSOLUTE", fy)
        ln = lambda v, w0, w1: k.step(k.m("ABSOLUTE", k.m("SINE", v)), w0, w1)
        brow_ = k.mul(ln(k.add(k.mul(fz, 560), k.mul(k.noise(p, 26, 2), 5.0)), .30, .0), k.mul(k.step(fz, .148, .156), k.step(ay, .046, .026)))
        crow = k.mul(ln(k.add(k.mul(k.m("ARCTAN2", k.sub(fz, .1115), k.sub(ay, .040)), 9.0), k.mul(k.noise(p, 60, 2), 1.2)), .34, .0), k.mul(k.step(ay, .047, .052), k.mul(k.step(ay, .068, .060), k.step(k.m("ABSOLUTE", k.sub(fz, .1115)), .016, .006))))
        fold = k.mul(k.step(k.m("ABSOLUTE", k.sub(ay, k.add(.0215, k.mul(k.sub(.088, fz), .42)))), .0022, .0), k.mul(k.step(fz, .056, .064), k.step(fz, .090, .084)))
        rel = k.sub(rel, k.mul(k.add(k.add(brow_, crow), k.mul(fold, 1.6)), 1.5))
        wax = q_ == 4                                         # the hawker: a hand's breadth under four bare bulbs any shine on him turns to wax. Steam has left him matt: rougher, less oil, hardly less colour, every pore open; and the light goes into him as into anybody else, or he is wax
        c = k.tint(c, (.900, .935, .975) if wax else (1.045, .995, .945))      # blood under it, in him as in everybody else: cooled any further he was grey behind the steam, and the crowd were shop dummies
        if wax:                                               # no light gets round into the sockets and under the cheeks from bulbs over his brow, and he shaved at noon: what the lamps level out, the skin has to hold
            orb = k.mul(k.mul(k.step(ay, .007, .025), k.step(ay, .057, .035)), k.mul(k.step(fz, .092, .110), k.step(fz, .140, .121)))      # fading out over a centimetre and more: with an edge to it, it was paint round the eyes
            jaw = k.mul(k.step(fz, .078, .062), k.step(k.noise(k.map(p, (1, 1, .6)), 900, 2, .7), .36, .66))
            c = k.tint(k.mix(k.mul(jaw, .34), c, k.tint(c, (.60, .62, .66))), k.mix(k.m("MAXIMUM", k.mul(orb, .46), k.mul(fold, .78)), (1, 1, 1), (.46, .41, .40)))
        rf = k.add(k.lerp(tz, k.lerp(oil, .44, .74), k.lerp(oil, .31, .56)), k.add(k.mul(k.sub(k.noise(p, 150, 4, .7), .5), .30), k.add(k.mul(k.sub(k.noise(p, 620, 3, .7), .5), .32), k.mul(pore, .10)))) if wax else k.lerp(tz, k.lerp(oil, .46, .62), k.lerp(oil, .33, .45))
        s = bsdf(k, k.mix(k.mul(pore, .46 if wax else .30), c, k.tint(c, (.70, .60, .54))), rf, 0, k.bump(rel, .90, .0021 if wax else .0013), coat=k.m("MAXIMUM", k.mul(tz, .22), k.lerp(oil, .11, .02)) if wax else k.m("MAXIMUM", k.mul(tz, .55), k.lerp(oil, .28, .08)), coat_r=k.lerp(tz, .36, .30) if wax else k.lerp(tz, .28, .20), coat_n=k.bump(k.add(dew, k.mul(pore, -.5)), .7, .0010), ior=1.42, sss=.17 if wax else .27)
        s.subsurface_method = "RANDOM_WALK_SKIN"
        k.set(s.inputs["Subsurface Radius"], (1.0, .35, .17)); k.set(s.inputs["Subsurface Scale"], .0032 if wax else .0060); k.set(s.inputs["Subsurface Anisotropy"], .8)
        out(k, s)
    m, k = new("hair_strand")                                 # single wet hairs (Curves): black with the faintest brown where the light comes through
    s = k.n("ShaderNodeBsdfHairPrincipled", {"Color": (.012, .0085, .0065, 1), "Roughness": .22, "Radial Roughness": .32, "Coat": .35, "IOR": 1.50, "Random Roughness": .35})
    out(k, s)
    simple("lip", (.235, .105, .078), .36, 0, .2, 40, sss=.15)
    simple("eye_white", (.52, .49, .45), .08); simple("iris", (.018, .010, .007), .06)
    m, k = new("hair")
    p = k.obj()
    st, cl = k.noise(k.map(p, (1, 1, .055)), 260, 3, .6), k.noise(k.map(p, (1, 1, .10)), 46, 4, .62, .6)      # strands, and the wet clumps they gather into
    c = k.mix(k.mul(st, k.lerp(cl, .5, 1.0)), (.0034, .0027, .0022), (.034, .023, .016))
    out(k, bsdf(k, c, k.lerp(cl, .68, .46), 0, k.bump(k.add(k.mul(st, 1.0), k.mul(cl, 1.6)), 1.0, .0036), ior=1.50))
    m, k = new("jumper")
    p = k.obj()
    v = k.map(p, 2.4)
    out(k, bsdf(k, k.tint(k.mix(lv(k, gr("cotton_jersey"), v, 60, 190), (.030, .029, .031), (.085, .082, .086)), k.mix(k.noise(p, 6, 5), (.7, .7, .7), (1.2, 1.2, 1.2))), .92, 0, k.bump(k.add(k.img(gr("cotton_jersey"), v, True), k.mul(k.noise(p, 11, 4), 2.0)), 1.0, .002), sheen=.1))
    for nm, scan, lo, hi in (("trouser", "denim_fabric_06", (.006, .0062, .0075), (.044, .045, .052)), ("trouser_b", "poly_wool_herringbone", (.022, .018, .014), (.105, .090, .072))):
        m, k = new(nm)
        p = k.obj()
        v = k.map(p, 1.5)
        w = lv(k, gr(scan), v, 74, 170)
        c = k.tint(k.mix(w, lo, hi), k.mix(k.noise(p, 5, 6, .66), (.62, .62, .62), (1.3, 1.3, 1.3)))
        jl = k.step(k.n("ShaderNodeRGBToBW", {0: k.img(garment("male_casualsuit01", "diffuse"), k.uv())}).outputs[0], .018, .125)      # whiskers, seams and wear of the scanned pair
        c = k.tint(c, k.mix(jl, (.45, .45, .46), (1.7, 1.7, 1.68)))
        gn = k.nmap(k.img(garment("male_casualsuit01", "normal"), k.uv()), 1.2)
        soak = k.step(k.add(k.xyz(p)[2], k.mul(k.noise(p, 9, 5, .7), .22)), .42, .22)
        c = k.mix(k.mul(soak, .7), c, k.tint(c, (.28, .28, .30)))
        out(k, bsdf(k, c, k.lerp(soak, .90, .50), 0, k.bump(k.add(k.img(gr(scan), v, True), k.mul(k.noise(k.map(p, (1, 1, .5)), 13, 5, .65, .8), 3.0)), 1.0, .0022, gn), sheen=.08))
    simple("shoe_white", (.34, .31, .265), .58, 0, .55, 12)
    simple("shoe_dark", (.018, .017, .016), .45, 0, .4, 12, coat=.6, coat_r=.28); simple("shoe_grey", (.105, .108, .112), .55, 0, .5, 14, .3, coat=.4, coat_r=.16); simple("shoe_tan", (.120, .072, .036), .50, 0, .5, 14, .3, coat=.5, coat_r=.14)
    for nm, col in (("bag_black", (.0290, .0290, .0320)), ("bag_grey", (.046, .046, .050))):      # coated cordura: basket weave, scuffs, rain sitting on the pile
        m, k = new(nm)
        p = k.obj()
        v = k.map(p, 3.2)
        we = lv(k, gr("poly_wool_herringbone"), v, 74, 180)
        lh = k.img(ph("fabric_leather_01", "Displacement"), k.map(p, 5.0), True)
        sm = smears(k, k.map(p, 2.2))
        pt = k.step(k.n("ShaderNodeNewGeometry").outputs["Pointiness"], .505, .57)
        c = k.tint(col, k.mix(we, (.45, .45, .45), (1.7, 1.7, 1.7)))
        c = k.mix(k.mul(sm, .40), c, (.060, .056, .050)); c = k.mix(k.mul(pt, .55), c, (.085, .082, .078))
        bd = k.mul(k.m("MAXIMUM", k.step(k.voro(p, 62), .26, .13), k.step(k.voro(p, 135), .29, .13)), k.step(k.noise(p, 9, 4), .38, .56))
        c = k.mix(k.mul(bd, .10), c, (.56, .53, .49)); c = k.tint(c, k.mix(k.noise(p, 230, 3, .7), (.62, .62, .62), (1.42, 1.42, 1.42)))
        out(k, bsdf(k, c, k.lerp(sm, .66, .88), 0, k.bump(k.add(k.add(we, k.mul(lh, .7)), k.mul(k.noise(p, 12, 5, .6, .8), 2.2)), 1.0, .0022), coat=k.m("MAXIMUM", bd, k.lerp(sm, .16, .05)), coat_r=k.lerp(bd, .40, .035), coat_n=k.bump(bd, 1.0, .0034)))
    simple("apron", (.46, .42, .35), .75, 0, .35, 6)
    simple("steamer", (.42, .255, .110), .62, 0, .55, 46, .35)      # split bamboo, tanned by steam
    simple("steamer_rim", (.255, .140, .055), .55, 0, .6, 60, .35)
    for nm, scan, lo, hi in (("apron_dark", "denim_fabric_06", (.0055, .0070, .0100), (.026, .031, .040)), ("smock", "cotton_jersey", (.0085, .0110, .0180), (.038, .048, .070)), ("shirt_work", "cotton_jersey", (.034, .036, .039), (.215, .208, .193)), ("shirt_check", "Fabric083", (.009, .0095, .013), (.034, .035, .043)), ("cap_cloth", "rough_linen", (.040, .036, .030), (.150, .132, .105))):
        m, k = new(nm)
        p = k.obj()
        v = k.map(p, 2.2 if nm != "shirt_check" else 5.5)
        w_ = lv(k, gr(scan, "Diffuse" if nm == "shirt_check" else "Displacement"), v, 60, 190)
        c = k.tint(k.mix(w_, lo, hi), k.mix(k.noise(p, 5, 6, .66), (.62, .62, .62), (1.25, 1.25, 1.25)))
        st_ = k.step(k.noise(p, 8, 7, .72), .52, .70)
        c = k.mix(k.mul(st_, .5), c, (.060, .036, .018))
        damp = 0.0
        if nm == "shirt_work":                                # steam and sweat: it has gone dark down in the folds and in blots on the shoulders, and the ridges have dried pale
            pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
            damp = k.m("MAXIMUM", k.mul(k.step(pt, .502, .476), .85), k.mul(k.step(k.add(k.noise(p, 5.5, 5, .7), k.mul(k.sub(k.xyz(p)[2], 1.25), .35)), .52, .66), .75))
            c = k.tint(k.mix(damp, c, k.tint(c, (.40, .41, .44))), k.mix(k.step(pt, .505, .535), (1, 1, 1), (1.32, 1.30, 1.26)))
        out(k, bsdf(k, c, k.lerp(damp, .92, .66) if nm == "shirt_work" else .9, 0, k.bump(k.add(k.img(gr(scan), v, True), k.mul(k.noise(k.map(p, (1, 1, .5)), 11, 5, .65, .8), 1.2 if "shirt" in nm else 3.0)), 1.0, .0036 if nm == "shirt_work" else .0026, k.nmap(k.img(garment("male_casualsuit01", "normal"), k.uv()), 1.5) if "shirt" in nm else None), sheen=.04))
    # umbrella cloth: taut woven polyester, UV in metres on every gore, so each panel carries its own run of the check and the seams break it
    for nm, t, col in (("umb_plaid", "plaid_a", None), ("umb_plaid_b", "plaid_b", None), ("umb_black", None, (.0125, .0130, .0165))):
        m, k = new(nm)
        p, uv = k.obj(), k.uv()
        c = k.tint(k.img(tex(t), k.map(uv, 1 / .16)), (.56, .55, .55)) if t else col
        warp = k.mul(k.m("ABSOLUTE", k.m("SINE", k.mul(k.xyz(uv)[0], 5200))), k.m("ABSOLUTE", k.m("SINE", k.mul(k.xyz(uv)[1], 5200))))
        pick = lambda sc, q: k.m("GREATER_THAN", k.xyz(k.voro(p, sc, "Color"))[0], q)
        dr = k.m("MAXIMUM", k.mul(k.step(k.voro(p, 58), .27, .09), pick(58, .45)), k.mul(k.mul(k.step(k.voro(p, 120), .32, .12), pick(120, .30)), .7))      # beads standing on the proofing
        crease = k.mul(k.noise(k.map(p, (1, 1, 2)), 4.5, 3), .5)
        s = bsdf(k, c, .46, 0, k.bump(k.add(k.mul(warp, .15), crease), .6, .0010), coat=k.lerp(dr, .35, 1.0), coat_r=k.lerp(dr, .16, .03), coat_n=k.bump(k.add(dr, k.mul(crease, .4)), .9, .0026), sheen=.06)
        out(k, k.n("ShaderNodeMixShader", {0: .03, 1: s, 2: k.n("ShaderNodeBsdfTranslucent", {"Color": c if t else (*col, 1)})}))
    m, k = new("umb_clear")                                  # clear vinyl: nothing but its reflections, its drops and the creases it was folded in
    p = k.obj()
    dr = k.m("MAXIMUM", k.step(k.voro(p, 60), .30, .10), k.mul(k.step(k.voro(p, 130), .32, .12), .6))
    n = k.bump(k.add(dr, k.mul(k.noise(p, 6, 4), 1.2)), .8, .0028)
    fr = k.m("ADD", k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.52, "Normal": n}).outputs[0], .62), k.mul(dr, .05), clamp=True)      # under the signs any more of it is a red mirror, and nobody sees the vinyl
    body = k.n("ShaderNodeMixShader", {0: k.add(.05, k.mul(dr, .10)), 1: k.n("ShaderNodeBsdfTransparent", {"Color": k.mix(dr, (.90, .92, .91), (.70, .72, .71))}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.85, .86, .85, 1), "Normal": n})})
    out(k, k.n("ShaderNodeMixShader", {0: fr, 1: body, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .065, "Normal": n})}))

    # POV wardrobe: washed charcoal twill + matte-wet boots ------------------------------
    m, k = new("twill")                                     # washed-black work twill, the 4K scan's weave at true gauge, soaked at the cuffs
    p, uv = k.obj(), k.uv()
    _, hgt, _ = k.xyz(uv)                                     # height up the leg in the rest pose
    v = k.map(uv, 3.94, (0, 0, 0), (0, 0, .6))              # the scan is 25.4 cm wide
    wd, wh = k.img(hd("denim_fabric_06", "Diffuse"), v), k.img(hd("denim_fabric_06"), v)
    weave = lv(k, gr("denim_fabric_06"), v, 74, 162, False)
    slub = lv(k, gr("denim_fabric", "Displacement"), k.map(uv, 3.4, (.3, .1, 0)), 60, 200, False)
    ug = k.n("ShaderNodeUVMap", uv_map="Garment").outputs[0]  # the scanned pair itself: its whiskers, honeycombs, seams and rubbed knees, read as light and dark on our charcoal
    on = k.step(k.n("ShaderNodeVectorMath", {0: ug}, operation="LENGTH").outputs["Value"], .01, .02)
    shin = k.mul(on, k.step(hgt, .44, .34))                   # below the knee only, and only on the cloth itself: there the dye has washed out furthest and the folds over the boot carry the light. The seated knees of i01 (hgt over .50) never meet it. Looking down at the kerb he hardly does either: what fills f744 is the cloth over the knee (thigh)
    thigh = k.step(hgt, .56, .7)                         # over the knee, all that is seen of them when he looks down at the kerb (hgt .60 to .90 at f744): washed and rubbed a good stop paler than the knees themselves, which are what one sees from the armchair (.51 to .62) and stay charcoal under the lamp
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]   # mesh curvature: ridges, seams and flap edges rub pale, valleys stay dark
    worn, deep = k.step(pt, .505, .560), k.step(pt, .495, .440)
    fade = k.noise(p, 6, 7, .66)
    kerb = k.step(k.xyz(k.pos())[1], 2.6, 3.4)               # out in the street (f744) the cloth is an arm from the eye under hard lamps: thread against thread stands softer there, or it turns to chalk. In the armchair, y under 0, it is what it was to the last bit
    weave, slub_ = k.lerp(kerb, weave, k.add(.13, k.mul(weave, .60))), k.lerp(kerb, slub, k.add(.20, k.mul(slub, .60)))
    c = k.mix(k.pow(weave, 1.2), k.mix(thigh, (.0062, .0068, .0077), (.0420, .0425, .0425)), k.mix(shin, k.mix(thigh, (.0820, .0855, .0875), (.1000, .1005, .0985)), (.1440, .1535, .1620)))
    c = k.tint(c, k.mix(slub_, (.78, .78, .78), (1.16, 1.16, 1.16)))
    c = k.mix(k.mul(k.step(k.n("ShaderNodeRGBToBW", {0: wd}).outputs[0], .045, .13), k.lerp(thigh, .30, .10)), c, (.150, .148, .145))     # flecks of undyed weft
    c = k.tint(c, k.mix(k.step(fade, .34, .70), k.mix(thigh, (.68, .68, .70), (.56, .57, .57)), k.mix(thigh, (1.22, 1.21, 1.19), (1.38, 1.38, 1.36))))
    c = k.mix(k.mul(worn, k.lerp(shin, .62, .82)), c, k.mix(weave, k.mix(shin, k.mix(thigh, (.055, .056, .055), (.090, .090, .088)), (.096, .098, .098)), k.mix(shin, k.mix(thigh, (.170, .168, .160), (.165, .163, .157)), (.275, .272, .262))))
    c = k.mix(k.mul(deep, k.m("MAXIMUM", k.lerp(shin, .60, .76), k.mul(thigh, .74))), c, (.0050, .0050, .0055))
    wick = k.step(k.add(hgt, k.mul(k.noise(uv, 13, 7, .7), .20)), .345, .225)              # rain climbing from the pavement
    spat = k.mul(k.step(k.voro(uv, 74), .30, .20), k.step(k.xyz(k.voro(uv, 74, "Color"))[0], k.step(hgt, .05, .95, .30, .93), k.step(hgt, .05, .95, .32, .95)))
    wt = k.m("MAXIMUM", wick, k.mul(spat, .85))
    c = k.mix(k.mul(wt, .70), c, k.tint(c, k.mix(shin, (.26, .26, .28), (.60, .62, .66))))
    lint = k.step(k.noise(k.map(uv, (60, 420, 1), (0, 0, 0), (0, 0, .7)), 1.0, 3), .735, .76)
    c = k.mix(k.mul(lint, .30), c, (.17, .165, .155))
    h = k.add(k.add(k.mul(wh, .80), k.mul(slub, .34)), k.mul(k.noise(p, 30, 7, .70, .5), .45))
    jl = k.step(k.n("ShaderNodeRGBToBW", {0: k.img(garment("male_casualsuit01", "diffuse"), ug)}).outputs[0], .018, .125)
    c = k.mix(on, k.tint(c, k.mix(thigh, (.50, .53, .57), (1.15, 1.20, 1.20))), k.tint(c, k.mix(k.lerp(kerb, jl, k.add(.09, k.mul(jl, .70))), k.mix(thigh, (.160, .180, .182), (.300, .345, .335)), k.mix(thigh, (1.62, 2.05, 1.95), (2.22, 2.60, 2.45)))))
    c = k.tint(c, k.mix(shin, (1, 1, 1), (2.15, 2.10, 2.02)))      # half of what one sees of black twill is its shine, so the dye has to give twice for the hem to gain half a stop
    # The same cloth in the street, as Gold Shot 02 has it: charcoal, dyed deep. A fold that stands up is a shade paler, a crease a shade darker (`fold`, written by modules/body.py: 1 on a crest,
    # 0 in a crease, .5 on what is sewn on flat). All of it behind the kerb gate: the armchair sees none
    fold = k.n("ShaderNodeAttribute", attribute_name="fold").outputs["Fac"]
    ux, uy, _ = k.xyz(uv)
    side = k.n("ShaderNodeAttribute", attribute_name="side").outputs["Fac"]      # -1 left leg, 1 right: the pull runs from the crotch down to the outside of the knee
    def pull(a, b, wave, o, left, right):                                  # long folds drawn slantwise over the thigh, one flowing into the next: (its tone, as `fold` has it but about 0, its relief)
        t = k.add(k.mul(k.add(k.mul(ux, a), k.mul(k.mul(uy, side), b)), 1 / wave), k.add(k.mul(k.noise(k.map(uv, (1, .7, 1), (o, o, 0)), 3.4, 2, .4), 1.9), k.lerp(k.step(side, -1.0, 1.0), left, right)))
        q = k.m("FRACT", t)
        up_ = k.step(k.noise(k.map(uv, (1, .55, 1), (o, 3 * o, 0)), 5.0, 1), .36, .56)      # none runs all the way
        swell = k.mul(k.step(q, .0, .58), k.step(q, 1.0, .58))      # round on the crest and round in the hollow: heavy cotton has no edges
        return k.mul(up_, k.sub(k.lerp(swell, .06, .86), .5)), k.mul(up_, swell)
    legs = k.n("ShaderNodeAttribute", attribute_name="w").outputs["Fac"]
    over = k.mul(k.mul(on, k.step(hgt, .47, .56)), legs)      # from the knee up his cloth hangs smooth in the round; what the kerb sees of its pull is relief, not shape. `hgt` is folded back at the knee, so the skin weight `w` (0 on the shin, 1 on the thigh) keeps it off the cuffs, which have real folds
    (ta, pa), (tb, pb) = pull(-.64, .77, .120, 1.3, .20, .30), pull(-.90, .44, .165, 4.1, .55, .10)
    pl = k.add(k.mul(pa, .65), k.mul(pb, .45))
    fold = k.lerp(k.mul(over, .90), fold, k.add(.46, k.add(k.mul(ta, .85), k.mul(tb, .75))))
    # Heavy cotton duck, dyed charcoal in the piece: one solid cloth, matte, the same tone from thigh to hem. Close to, a tight plain weave, one thread over, one under; from an arm away only a tooth in the light. No marbling, no ribs:
    # what wear there is sits on the sewn edges, and the dust of the street in one or two places about the knee and the shin. The folds are drawn by the light that falls on them, hardly by the dye
    near = closeup(k, 1.45, .95)                              # at the hem a thread is less than a pixel: there it goes back into the cloth
    x_, y_ = (k.add(k.mul(q, math.pi / .00086), k.mul(k.noise(k.map(uv, s, (o, o, 0)), 1.0, 2), 2.4)) for q, s, o in ((ux, (900, 30, 1), 2.7), (uy, (30, 900, 1), 7.1)))      # no two threads spun alike
    duck = k.add(.5, k.mul(k.mul(k.mul(k.m("SINE", x_), k.m("SINE", y_)), .5), k.lerp(near, .15, 1.0)))
    # and what tells washed canvas from fleece an arm away: slubs. Every so often a thread is spun thick, runs a finger's length through the cloth and stands out of it, some with the warp, some with the weft
    yarn = k.mul(k.add(k.step(k.noise(k.map(uv, (880, 52, 1), (1.7, .4, 0)), 1.0, 2, .60), .34, .66), k.step(k.noise(k.map(uv, (52, 880, 1), (.6, 2.9, 0)), 1.0, 2, .60), .34, .66)), .5)
    rub = k.add(fold, k.mul(k.sub(fade, .5), .12))
    s_ = k.mix(duck, (.0412, .0430, .0388), (.0631, .0658, .0595))
    s_ = k.tint(s_, k.mix(yarn, (.88, .88, .88), (1.12, 1.12, 1.12)))
    s_ = k.tint(s_, k.mix(k.step(fade, .32, .70), (.95, .95, .95), (1.05, 1.05, 1.05)))
    s_ = k.tint(s_, k.mix(k.mul(jl, on), (.97, .97, .97), (1.06, 1.06, 1.06)))
    s_ = k.tint(s_, k.mix(k.step(rub, .05, .95), (.40, .42, .41), (1.24, 1.21, 1.20)))
    s_ = k.mix(k.mul(deep, .62), s_, (.0110, .0117, .0101))
    s_ = k.mix(k.mul(k.step(rub, .38, .10), .72), s_, (.0086, .0091, .0079))      # the bottom of a crease is a narrow dark line, not a shade
    fray = k.noise(p, 120, 5, .66, .4)                        # an edge wears through in one place and keeps its dye in the next
    s_ = k.mix(k.mul(k.mul(k.step(rub, .74, 1.08), k.step(k.add(k.mul(fray, .55), k.mul(yarn, .45)), .45, .62)), .48), s_, (.1240, .1270, .1115))      # the shoulder of a fold rubs through first, thread by thread
    s_ = k.mix(k.mul(k.step(k.add(worn, k.sub(fray, .5)), .32, .74), k.lerp(on, .84, .36)), s_, k.mix(k.step(fray, .34, .66), (.0420, .0430, .0378), (.1640, .1685, .1480)))      # seams, hems, the edge of a flap
    s_ = k.tint(s_, k.mix(k.step(legs, .0, .16), (1.005, 1, .995), k.mix(on, (1.005, 1, .985), (.945, 1, .988))))      # the lamps are redder on the thigh than down at the hem; he bought one pair, not two
    right = k.step(side, -1.0, 1.0)
    spot = k.n("ShaderNodeVectorMath", {0: k.comb(k.mul(k.sub(ux, .100), 1 / .060), k.mul(k.sub(hgt, k.lerp(right, .605, .530)), 1 / .056), 0)}, operation="LENGTH").outputs["Value"]
    grime = k.mul(k.mul(on, k.lerp(right, .50, 1.0)), k.mul(k.step(k.sub(k.mul(k.noise(uv, 34, 5, .70, .4), 1.9), spot), .16, .46), k.step(k.noise(uv, 88, 5, .72, .5), .47, .58)))      # where he has knelt, the right knee more than the left, and nowhere else: flecks and smears, with clean cloth between them
    nap = k.noise(uv, 230, 5, .74, .5)
    scuff = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.noise(uv, 118, 1.5, .5, .3), .5)), .036, .008), k.step(nap, .45, .59))      # broken fibres, curled up on the face of it
    speck = k.mul(k.step(k.voro(uv, 330), .24, .10), k.step(k.xyz(k.voro(uv, 330, "Color"))[0], .74, .86))
    s_ = k.mix(k.mul(grime, k.add(k.step(nap, .42, .62, .03, .26), k.m("MAXIMUM", k.mul(scuff, .30), k.mul(speck, .46)))), s_, (.2070, .2080, .1760))
    s_ = k.mix(k.mul(wt, .34), s_, k.tint(s_, (.44, .45, .47)))      # rain darkens cotton
    c = k.mix(kerb, c, k.tint(k.tint(s_, k.mix(k.step(k.noise(uv, 46, 5, .72, .6), .36, .64), (.82, .82, .83), (1.18, 1.17, 1.15))), (1.14, 1.19, 1.25)))      # washed a hundred times: it has gone pale unevenly, a thumb wide, and no crest of a fold runs on unbroken like silk
    gn = k.n("ShaderNodeNormalMap", {"Color": k.img(garment("male_casualsuit01", "normal"), ug), "Strength": k.mul(on, k.lerp(kerb, 2.1, .70))}, uv_map="Garment").outputs[0]
    h = k.add(h, k.mul(jl, k.mul(on, .55)))
    h = k.lerp(kerb, h, k.add(k.add(k.mul(duck, .125), k.mul(yarn, .105)), k.add(k.mul(nap, .075), k.mul(k.mul(jl, on), .10))))      # tight and flat: only the thread stands, a thick one a little further than the rest
    s = bsdf(k, c, k.lerp(kerb, k.lerp(wt, .88, .50), k.lerp(wt, .95, k.lerp(k.mul(k.add(duck, yarn), .5), .94, .84))), 0, k.bump(h, 1.0, k.lerp(shin, .0021, .0029), k.bump(k.mul(pl, k.mul(over, kerb)), 1.0, .0165, gn)), sheen=k.lerp(kerb, .07, .045), coat=k.mul(wt, k.lerp(kerb, .18, .0)), coat_r=.28, spec=k.lerp(kerb, .5, .14))      # in the street the cloth only scatters: no gloss, no bloom
    k.set(s.inputs["Diffuse Roughness"], k.lerp(kerb, .65, .85)); k.set(s.inputs["Sheen Roughness"], k.lerp(kerb, .45, .50)); k.set(s.inputs["Sheen Tint"], k.mix(kerb, (1, 1, 1), (1.0, 1.0, .88)))
    out(k, s)
    m, k = new("stitch")
    out(k, bsdf(k, (.032, .031, .030), .80))
    simple("sock", (.020, .020, .021), .95, 0, .3, 90, .7)
    m, k = new("webbing")                                    # flat woven nylon tape
    p = k.obj()
    w = k.mul(k.m("ABSOLUTE", k.m("SINE", k.mul(k.xyz(p)[1], 2600))), k.m("ABSOLUTE", k.m("SINE", k.mul(k.xyz(p)[0], 2100))))
    out(k, bsdf(k, k.mix(w, (.036, .036, .037), (.147, .146, .143)), .55, 0, k.bump(w, .8, .0006), coat=.2, coat_r=.25))
    m, k = new("rain_drop")                                  # a standing drop: clear, dark at the foot, one hard glint
    fr = k.n("ShaderNodeFresnel", {"IOR": 1.55}).outputs[0]
    b = k.n("ShaderNodeMixShader", {0: .16, 1: k.n("ShaderNodeBsdfTransparent", {"Color": (.80, .79, .77, 1)}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.9, .88, .84, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: k.m("ADD", fr, .06, clamp=True), 1: b, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .02})}))
    simple("eyelet", (.30, .28, .26), .34, .95, .5, 60, .2, .3)
    m, k = new("boot")                                      # oiled nubuck gone hard: scanned grain, scuffs through to grey, mud in the creases, a skin of rain
    p = k.obj()
    v = k.map(p, 4.2)
    g = grey(k, k.img(hd("fabric_leather_01", "Diffuse"), v, True), .060, .187)
    gh = k.img(hd("fabric_leather_01"), v, True)
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    edge, deep = k.step(pt, .51, .58), k.step(pt, .49, .42)
    sm = smears(k, k.map(p, 3.2))
    sc = k.step(k.add(k.mul(k.noise(p, 44, 8, .76), .7), k.mul(k.noise(k.map(p, (1, 5, 1)), 26, 6, .7), .3)), .575, .60)
    c = k.mix(g, (.0150, .0158, .0138), (.0560, .0580, .0500))      # the lamps over the kerb are amber: neutral leather has to start out a shade colder than it is to look, and no more, or it is navy
    c = k.mix(k.mul(sm, .18), c, (.0660, .0690, .0620)); c = k.mix(k.mul(sc, .36), c, (.1350, .1410, .1280)); c = k.mix(k.mul(edge, k.step(k.noise(p, 21, 4, .7), .32, .60, .16, .62)), c, (.1700, .1840, .1800))
    c = k.mix(k.mul(k.m("MAXIMUM", deep, k.step(k.add(k.xyz(p)[2], k.mul(k.noise(p, 30, 5), .05)), .062, .030)), .55), c, (.0120, .0150, .0155))
    lh = k.img(hd("Leather034C"), k.map(p, 5.0, (.1, .3, .2)), True)      # coarser hide over the scanned grain
    grain = k.bump(k.add(k.add(k.add(k.mul(gh, 1.2), k.mul(lh, .6)), k.mul(sc, -.4)), k.mul(k.noise(k.map(p, (1, 3.2, 1)), 16, 5, .65, .6), .3)), 1.0, .0022)
    beads = k.mul(k.step(k.voro(p, 175), .31, .12), k.step(k.noise(p, 15, 4), .40, .54))
    fleck = k.mul(k.m("MAXIMUM", k.step(k.voro(p, 120), .20, .12), k.mul(k.step(k.voro(p, 58), .22, .15), k.step(k.noise(p, 9, 3), .50, .60))), k.step(k.xyz(p)[2], .135, .040))      # street mud flung up by the last step
    c = k.mix(k.mul(fleck, .38), c, (.0760, .0860, .0860))
    c = k.tint(c, (.56, .71, .74))                            # soaked through: charcoal, and colder than it is to look, under lamps as amber as these
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", k.m("MAXIMUM", sm, sc), fleck), .46, .84), 0, grain, spec=.26, coat=k.lerp(beads, .20, .90), coat_r=k.lerp(beads, .30, .045), coat_n=k.bump(beads, .9, .0016, grain)))      # `spec`: under the rain the hide itself throws hardly any lamplight back, the film does; what one sees of it is its own colour
    m, k = new("boot_mesh")
    p = k.obj()
    w = k.voro(p, 310, rand=.35)                              # spacer knit: close, soft knots, a good 3 mm apart
    out(k, bsdf(k, k.mix(k.step(w, .20, .52), (.0920, .1030, .1055), (.0050, .0058, .0062)), .82, 0, k.bump(w, 1.0, .003)))
    m, k = new("boot_rubber")
    p = k.obj()
    n = k.noise(p, 38, 7, .72)
    x_, y_, z_ = k.xyz(p)
    toe = k.mul(k.step(y_, .195, .235), k.step(z_, .040, .052))      # the top of the toe cap holds the deeper film of rain; bumper, welt and lugs are only wet
    c = k.mix(k.step(n, .42, .66), (.0180, .0186, .0170), (.0700, .0720, .0650))
    c = k.tint(c, k.mix(toe, (.72, .84, .92), (.74, .88, .97)))      # wet black rubber, no browner than the leather over it
    r = k.add(k.m("POWER", k.mul(k.m("ABSOLUTE", x_), 1 / .034), 2.0), k.m("POWER", k.mul(k.m("ABSOLUTE", k.sub(y_, .279)), 1 / .019), 2.0))      # and is rubbed grey in one place, where every kerb and stair catches it
    c = k.mix(k.mul(k.mul(toe, k.step(r, 1.0, .05)), k.step(n, .34, .60, .40, 1.0)), c, (.0520, .0610, .0640))
    bead = k.mul(k.m("MAXIMUM", k.step(k.voro(p, 185), .31, .10), k.mul(k.step(k.voro(p, 330), .30, .10), .6)), k.step(k.noise(p, 17, 4, .6), .42, .58))      # drops standing on the film: they break up whatever lies in it
    skin_ = k.bump(k.add(bead, k.mul(k.noise(p, 62, 3, .55, .5), .55)), .85, .0014)
    out(k, bsdf(k, c, k.lerp(n, .50, .85), 0, k.bump(k.noise(p, 130, 5, .7), .5, .0012), coat=k.lerp(bead, k.lerp(toe, .32, .40), 1.0), coat_r=k.lerp(bead, k.lerp(toe, .19, .15), .036), coat_n=skin_, spec=.26))
    m, k = new("lace")
    p = k.obj()
    w = k.m("ABSOLUTE", k.m("SINE", k.mul(k.add(k.xyz(p)[0], k.xyz(p)[1]), 900)))
    out(k, bsdf(k, k.mix(w, (.0220, .0246, .0254), (.0460, .0512, .0528)), .58, 0, k.bump(w, .5, .0010)))


def build_atmos():
    # hawker steam: billowing density from warped noise inside a tapered column.
    # Generated coordinates drive it so one material serves each stall.
    for nm, dens, seed in (("steam", 4.8, 0.0), ("steam_b", .85, 4.0), ("exhaust", 4.6, 9.0), ("spray", 2.6, 2.0)):
        m, k = new(nm)
        g = k.n("ShaderNodeTexCoord").outputs["Generated"]
        o = k.obj()
        x, y, z = k.xyz(g)
        t = k.n("ShaderNodeValue", label="time")
        t.outputs[0].default_value = seed
        t.outputs[0].keyframe_insert("default_value", frame=1)
        t.outputs[0].default_value = seed - .40 * W.FRAMES / W.FPS
        t.outputs[0].keyframe_insert("default_value", frame=W.FRAMES)
        mv = k.n("ShaderNodeVectorMath", {0: o, 1: k.comb(k.mul(t.outputs[0], .25), 0, t.outputs[0])}, operation="ADD").outputs[0]
        warp = k.n("ShaderNodeVectorMath", {0: mv, 1: k.n("ShaderNodeVectorMath", {0: k.noise(mv, 1.6, 3, .5, color=True), "Scale": .55}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
        nse = k.noise(warp, 2.9, 7, .62)
        rx = k.m("ABSOLUTE", k.sub(k.mul(x, 2), 1))
        ry = k.m("ABSOLUTE", k.sub(k.mul(y, 2), 1))
        rad = k.m("SQRT", k.add(k.pow(rx, 2), k.pow(ry, 2)))
        env = k.mul(k.step(rad, 1.0, .15), k.mul(k.step(z, 0, .06), k.step(z, .95, .12)))
        d = k.mul(k.pow(k.step(k.add(k.add(k.mul(nse, .72), k.mul(k.noise(warp, 7.5, 4, .60, .9), .28)), k.mul(env, .11)), .545, .665), 1.35), env)
        vol = k.n("ShaderNodeVolumePrincipled", {"Color": (.97, .93, .85, 1), "Density": k.mul(d, dens), "Anisotropy": .58})
        out(k, None, vol)
    # simulated plumes (OpenVDB): the fluid's own density, breathing slowly as warped noise drifts up through it
    for nm, dens, col, ani, sp in (("steam_vdb", 7.0, (.985, .955, .925, 1), .72, .55), ("steam_vdb_thin", 6.5, (.985, .960, .930, 1), .72, .42), ("exhaust_vdb", 6.0, (.72, .75, .78, 1), .45, .30), ("mist_vdb", 3.4, (.80, .81, .82, 1), .60, .30)):
        m, k = new(nm)
        t = k.n("ShaderNodeValue", label="time")
        t.outputs[0].default_value = 0.0; t.outputs[0].keyframe_insert("default_value", frame=1)
        t.outputs[0].default_value = sp * W.FRAMES / W.FPS; t.outputs[0].keyframe_insert("default_value", frame=W.FRAMES)
        d = k.n("ShaderNodeAttribute", attribute_name="density").outputs["Fac"]
        p = k.pos()
        mv = k.n("ShaderNodeVectorMath", {0: p, 1: k.comb(k.mul(t.outputs[0], .12), 0, k.mul(t.outputs[0], -1.0))}, operation="ADD").outputs[0]
        w_ = k.n("ShaderNodeVectorMath", {0: mv, 1: k.n("ShaderNodeVectorMath", {0: k.noise(mv, 2.6, 1, .55, color=True), "Scale": .30}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
        b_ = k.lerp(k.step(k.noise(w_, 5.6, 5, .66), .47, .66), .0, 2.0)      # torn into wisps, clear air between them
        if nm == "mist_vdb":                                  # what a tyre beats up hangs closer together and is torn finer than steam: a grain in it, no billows
            b_ = k.lerp(k.step(k.noise(w_, 13.0, 5, .70), .40, .68), .30, 1.75)
        out(k, None, k.n("ShaderNodeVolumePrincipled", {"Color": col, "Density": k.mul(k.mul(d, b_), dens), "Anisotropy": ani, "Density Attribute": ""}))
    m, k = new("mist")
    out(k, None, k.n("ShaderNodeVolumeScatter", {"Color": (.84, .87, .92, 1), "Density": .0027, "Anisotropy": .55}))
    m, k = new("mist_far")                                  # the wall of rain up the street
    out(k, None, k.n("ShaderNodeVolumeScatter", {"Color": (.86, .87, .90, 1), "Density": .0028, "Anisotropy": .50}))
    # rain streaks / splash droplets: thin water, mostly forward transmission
    m, k = new("rain")                                      # a drop drawn out by the shutter: clear, thinning to nothing at its edges and both ends
    p = k.pos()
    x, y, z = k.xyz(p)
    fc = k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    t, _, _ = k.xyz(k.uv())
    ends = k.mul(k.step(t, .0, .22), k.step(t, 1.0, .55))
    a_ = k.mul(k.mul(k.pow(k.sub(1.0, fc), 1.4), ends), .34)      # some 10 % over the whole streak
    from .world import DRY, V
    for (x0, y0), (x1, y1), h_ in DRY:                        # it does not fall through the canvas of a stall
        a_ = k.mul(a_, k.sub(1.0, k.mul(k.mul(k.mul(k.m("GREATER_THAN", x, x0), k.m("LESS_THAN", x, x1)), k.mul(k.m("GREATER_THAN", y, y0), k.m("LESS_THAN", y, y1))), k.m("LESS_THAN", z, h_))))
    w = k.n("ShaderNodeMixShader", {0: .45, 1: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, .98, .95, 1), "Roughness": .10}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (1, .97, .92, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: a_, 1: k.n("ShaderNodeBsdfTransparent"), 2: w}))
    m, k = new("water_sheet")                               # torn aerated water: holes and streaks along the throw
    uv = k.uv()
    t = k.add(k.mul(k.noise(k.map(uv, (5, 16, 1)), 1.0, 5, .62, .6), .72), k.mul(k.noise(k.map(uv, (14, 34, 1)), 1.0, 3), .28))
    u, v, _ = k.xyz(uv)
    a = k.step(t, .47, .58)
    n = k.bump(t, .7, .010)
    s = k.n("ShaderNodeMixShader", {0: .42, 1: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .10, "Normal": n}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.92, .94, .96, 1), "Normal": n})})
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(a, .62), 1: k.n("ShaderNodeBsdfTransparent"), 2: s}))
    m, k = new("spray_streak")                              # a drop smeared by a 1/60 s shutter: mostly clear, with a hard glint of every lamp it passes and a little of the light that comes through it
    fr = k.m("ADD", k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.333}).outputs[0], 1.6), .06, clamp=True)
    t_ = k.n("ShaderNodeBsdfTranslucent", {"Color": (.96, .96, .96, 1)}); g_ = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .05}); rf = k.n("ShaderNodeBsdfRefraction", {"Color": (.98, .98, .98, 1), "Roughness": .02, "IOR": 1.333})
    body = k.n("ShaderNodeMixShader", {0: .55, 1: rf, 2: t_})
    edge_ = k.mul(k.pow(k.sub(1.0, k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]), 1.3), .52)      # feathered: a streak has no outline, and a thousand of them make a mist one sees the wheel through
    out(k, k.n("ShaderNodeMixShader", {0: edge_, 1: k.n("ShaderNodeBsdfTransparent"), 2: k.n("ShaderNodeMixShader", {0: fr, 1: body, 2: g_})}))
    m, k = new("splash")                                    # drops thrown off the ground: clear water, a glint of whatever lamp it passes and hardly any white of its own
    b = k.n("ShaderNodeMixShader", {0: .5, 1: k.n("ShaderNodeBsdfTranslucent", {"Color": (.30, .288, .27, 1)}), 2: k.n("ShaderNodeBsdfDiffuse", {"Color": (.15, .147, .140, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: .42, 1: b, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .10})}))
    m, k = new("droplet")
    wt = k.n("ShaderNodeMixShader", {0: .5, 1: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .16}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.95, .95, .93, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: .82, 1: k.n("ShaderNodeBsdfTransparent"), 2: wt}))


ARRIS_V = (.0080, .0616, .0954, .1487)


def lacquer(name, a, b, rough=.20, coat=.80, edges=1.0, tint=1.0, coat_r=.038, grain=True, chair_dark=None):
    """Oxblood rosewood after fifty years. UV comes from the member itself (core/geo.py timber): U along its length, V round it, so
    the figure of the scanned boards always runs with the piece. Clear lacquer that still mirrors the lamps, rubbed through along
    the arrises, dulled where hands and dusters go; every member is a slightly different board. `coat_r` is the lacquer's own roughness; `grain` is the 7 to 11 mm
    figure one still makes out across a room, left off where the kitchen of R15 is to stay as it was. `chair_dark` multiplies the colour on the easy chair alone (`chair_tint`,
    modules/interior.py marked): its bent arms are stained to espresso, and nothing else that wears this lacquer changes."""
    m, k = new(name)
    p, uv = k.obj(), k.uv()
    u, v, _ = k.xyz(uv)
    wt = lv(k, gr("wood_table_worn", "Diffuse"), k.map(uv, (1.1, 1.1, 1)), 5.4, 16.3, False)      # thresholds are the 5th and 95th percentile of each scan, linear
    w98 = lv(k, gr("Wood098", "Diffuse"), k.map(uv, (1.5, 1.5, 1), (.31, .12, 0)), 30.3, 50.7, False)
    wn = lv(k, hd("rosewood_veneer1", "Diffuse"), k.map(uv, (.55, .80, 1), (.2, .5, 0), (0, 0, math.pi / 2)), 5.2, 22.8, False)      # 4K rosewood veneer, its figure turned to run with the member
    ch_ = lv(k, hd("lacquered_cherry_wood", "Diffuse"), k.map(uv, (.95, .95, 1), (.4, .1, 0)), 1.9, 6.4, False)
    f_ = k.add(k.add(k.mul(wt, .16), k.mul(w98, .20)), k.add(k.mul(wn, .42), k.mul(ch_, .22)))
    fibre = k.noise(k.map(uv, (9, 330, 1)), 1.0, 4, .70)         # fibre along the length
    pore = k.step(k.noise(k.map(uv, (30, 760, 1)), 1.0, 3, .66), .59, .70)
    c = k.mix(k.step(f_, .14, .86), a, b)
    c = k.tint(c, k.mix(k.step(fibre, .34, .66), (.80, .78, .76), (1.20, 1.18, 1.16)))      # the pores are filled: the fibre only shows as tone
    if grain:
        c = k.tint(c, k.mix(k.step(k.noise(k.map(uv, (5, 120, 1)), 1.0, 3, .6), .30, .70), (.78, .77, .75), (1.24, 1.22, 1.19)))
    board = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", k.mul(k.noise(k.map(uv, (.08, .5, 1)), 1.0, 1), 9)), 1.3, 0)}, noise_dimensions="3D").outputs[1])[0]
    c = k.tint(c, k.mix(board, (.84, .82, .80), (1.16, 1.14, 1.11)))
    c = k.mix(k.mul(pore, .26), c, tuple(x * .30 for x in a))
    sm = smears(k, k.map(p, .95))
    scr = k.step(k.noise(k.map(uv, (7, 150, 1), (0, 0, 0), (0, 0, .22)), 1.0, 5, .75), .640, .695)
    c = k.mix(k.mul(sm, .10), c, (.070, .036, .024))
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    bare = k.mul(k.mul(k.step(pt, .510, .565), k.step(k.noise(p, 21, 6, .72), .34, .56)), .9 * edges)      # lacquer gone from the edges, paler wood showing
    c = k.mix(k.mul(bare, .78), c, tuple(min(1, q) for q in (b[0] * 1.5 + .110, b[1] * 1.8 + .058, b[2] * 1.8 + .026)))
    c = k.mix(k.mul(scr, .26), c, tuple(x * 1.5 for x in b))
    if chair_dark:
        chair = k.n("ShaderNodeAttribute", attribute_name="chair_tint").outputs["Fac"]
        c = k.tint(c, k.mix(chair, (1.0, 1.0, 1.0), chair_dark))
        # Fifty years of sleeves and palms on good varnish: smooth and satin, worn thin to a warm amber along its arrises and over the crown of the bend, with hairlines one sees only where a lamp runs along them. Nothing in it goes deeper
        # than the varnish. Dings cut as relief, in any size the eye can part, turn the arm to bark. In metres along the stave and round it (modules/interior.py stave; ARRIS_V is where its four corners come in that)
        _, py, pz = k.xyz(p)
        elbow = k.step(k.n("ShaderNodeVectorMath", {0: k.comb(0, py, pz), 1: k.comb(0, -.185, .490)}, operation="DISTANCE").outputs["Value"], .260, .050)
        rv = k.m("MODULO", v, 1.7); flat = k.comb(u, rv, 0)
        streak = k.step(k.noise(k.map(flat, (4.5, 150, 1)), 1.0, 5, .64, .5), .32, .68)      # the figure of the stave itself, dark vessels and warmer wood between
        vessel = k.step(k.noise(k.map(flat, (22, 640, 1)), 1.0, 3, .66), .60, .72)
        ar = None
        for c_ in ARRIS_V:
            e_ = k.m("ABSOLUTE", k.sub(rv, c_)); ar = e_ if ar is None else k.m("MINIMUM", ar, e_)
        palm = k.mul(k.step(ar, .0120, .0), k.lerp(k.step(k.noise(k.map(flat, (11, 30, 1)), 1.0, 4, .6), .30, .70), .35, 1.0))
        c = k.tint(c, k.mix(k.mul(chair, streak), (1, 1, 1), (1.62, 1.50, 1.36))); c = k.mix(k.mul(chair, k.mul(vessel, .42)), c, (.0070, .0030, .0018))
        c = k.mix(k.mul(chair, k.mul(palm, k.lerp(elbow, .30, .46))), c, k.mix(streak, (.066, .0225, .0095), (.112, .0400, .0165)))      # rubbed warm, never to bare wood
        dull = k.mul(chair, k.m("MAXIMUM", k.mul(elbow, k.lerp(k.noise(k.map(flat, (9, 16, 1)), 1.0, 4, .6), .20, .62)), k.mul(lv(k, gr("SurfaceImperfections013", "Opacity"), k.map(flat, 2.6, (.1, .4, 0)), 26, 96, False), .40)))
        ar_ = k.add(ar, k.mul(k.sub(k.noise(k.map(flat, (60, 200, 1)), 1.0, 3, .6), .5), .0036))      # not ruled with a pencil
        rub_ = k.mul(k.step(ar_, .0078, .0008), k.lerp(k.step(k.noise(k.map(flat, (16, 9, 1)), 1.0, 4, .66), .36, .62), k.lerp(elbow, .18, .40), 1.0))      # lacquer worn thin: the wood glows through it, and it dies away over a finger's breadth
        edge_ = k.mul(k.step(ar_, .0034, .0005), k.step(k.add(k.noise(k.map(flat, (30, 8, 1)), 1.0, 4, .66), k.mul(elbow, .10)), .44, .58))
        hairs = k.m("MAXIMUM", k.step(k.noise(k.map(flat, (10, 520, 1), (.3, .1, 0), (0, 0, .07)), 1.0, 2, .7), .660, .700), k.mul(k.step(k.noise(k.map(flat, (430, 16, 1), (.1, .6, 0), (0, 0, -.16)), 1.0, 2, .7), .670, .710), .8))
        hairs = k.mul(hairs, k.mul(k.lerp(elbow, .40, 1.0), k.step(k.noise(k.map(flat, (17, 21, 1), (.7, .2, 0)), 1.0, 3, .6), .42, .60)))
        c = k.mix(k.mul(chair, k.mul(rub_, .40)), c, (.158, .0560, .0200))
        c = k.mix(k.mul(chair, k.mul(edge_, .74)), c, k.mix(k.noise(flat, 120, 3, .6), (.150, .0530, .0195), (.310, .1210, .0440)))      # the sheen of a worn edge: warm wood close under the lacquer
        c = k.mix(k.mul(chair, k.mul(hairs, .34)), c, (.200, .0900, .0440))
        fleck = k.mul(k.step(ar_, .0056, .0022), k.mul(k.step(k.noise(k.map(flat, (62, 260, 1), (.2, .8, 0)), 1.0, 3, .66), .600, .655), k.step(k.noise(k.map(flat, (8, 5, 1), (.5, .1, 0)), 1.0, 3, .6), .40, .56)))      # and here and there along the edge a grain of it gone through to honey-coloured wood: a fleck of colour, not a hole
        c = k.mix(k.mul(chair, k.mul(fleck, .62)), c, (.340, .1420, .0520))
        dull = k.m("MAXIMUM", dull, k.mul(chair, k.m("MAXIMUM", k.mul(edge_, .30), k.mul(hairs, .55))))
        sunk = k.mul(chair, k.add(k.mul(hairs, .045), k.add(k.mul(vessel, .040), k.mul(k.sub(1.0, streak), .030))))      # a twentieth of a millimetre, where anything is
    r_ = k.lerp(k.m("ADD", k.mul(sm, .55), k.mul(k.m("MAXIMUM", bare, scr), .55), clamp=True), rough * 1.6, .62)
    h = k.sub(k.add(k.add(k.mul(k.img(gr("Wood098"), k.map(uv, (1.5, 1.5, 1), (.31, .12, 0)), False), .35), k.mul(k.img(hd("lacquered_cherry_wood"), k.map(uv, (.95, .95, 1), (.4, .1, 0))), .9)), k.mul(fibre, .22)), k.add(k.mul(pore, .30), k.mul(scr, .5)))
    orange, sag_ = k.noise(p, 210, 2, .5), k.noise(p, 9, 2, .5)      # brushed varnish: a fine skin over slow waves, so a lamp lies in it broad and a little broken
    n_ = k.bump(h, .9, .0012)
    cw = k.lerp(k.m("MAXIMUM", k.mul(sm, .7), bare), coat, coat * .2)
    cr = k.lerp(k.m("MAXIMUM", k.mul(sm, .7), k.mul(scr, .7)), coat_r, .20)
    cn = k.bump(k.add(k.add(k.mul(sag_, 2.6), k.mul(orange, .16)), k.sub(k.mul(fibre, .12), k.mul(k.add(pore, scr), .16))), .6, .0011)
    if chair_dark:                                            # satin where he holds it, and still lacquer everywhere
        r_, cw, cr = k.lerp(dull, r_, .46), k.lerp(dull, cw, coat * .62), k.lerp(dull, cr, .15)
        n_, cn = k.bump(k.mul(sunk, -1.0), 1.0, .0014, n_), k.bump(k.mul(sunk, -1.0), 1.0, .0012, cn)
    out(k, bsdf(k, c, r_, 0, n_, coat=cw, coat_r=cr, coat_ior=1.62, coat_n=cn))


def picture(name, rough=.6, scale=(1, 1, 1), tint=(1, 1, 1), bump=None, coat=0.0, cloth=False, art=None):
    """Painted artwork from assets/tex/home_<name>.png on UVs."""
    m, k = new(name)
    v = k.map(k.uv(), scale)
    c = k.tint(k.img(tex("home_" + (art or name)), v), tint)
    p = k.obj()
    n = k.bump(k.noise(p, 90, 4), .3, .001) if bump is None else k.bump(k.voro(p, bump), .5, .0015)
    out(k, bsdf(k, c, rough, 0, n, coat=coat, coat_r=.05, sheen=.3 if cloth else 0))


def shade(name, col, warm, strength, ribs=0, hot=.45, spread=.32, trans=.55, trans_col=None, core=0.0, pleat=0.0, trough=.58):
    """Lamp shade: thin diffuser lit by the real lamp inside, plus the hot patch of the
    bulb showing through at height `hot` (UV v) and dying towards both rims. `trans_col` is the colour of the light it lets
    through where that is not the colour it shows: silk is dark by day and honey against a lamp. `core` draws that light together round
    the bulb: more of it at its height, less and redder towards the rims, the same in all. `pleat`: how much further the back of a fold shuts the light in than the plain ribs do, most of all towards the top rim. `trough`: what is left of the glow in the groove between two ribs."""
    m, k = new(name)
    p = k.obj()
    u, v, _ = k.xyz(k.uv())
    bulb = k.m("EXPONENT", k.mul(-1.0, k.pow(k.mul(k.sub(v, hot), 1 / spread), 2)))
    g = k.n("ShaderNodeLayerWeight", {"Blend": .45}).outputs["Facing"]
    e = k.mul(k.mul(k.lerp(bulb, .16, 1.0), k.lerp(k.pow(g, .7), 1.0, .22)), strength)
    n = k.noise(p, 34, 5, .65)
    c = k.mix(k.mul(k.step(n, .45, .75), .35), col, tuple(x * .55 for x in col))
    if ribs:                                                  # pleats: every fold shades its neighbour
        rib = k.m("ABSOLUTE", k.m("SINE", k.mul(u, 3.14159 * ribs)))
        e = k.mul(e, k.lerp(rib, trough, 1.10)); c = k.tint(c, k.mix(rib, (1.07 * trough, 1.035 * trough, trough), (1, 1, 1)))
    hotc = k.mix(bulb, warm, (1, min(1, warm[1] * 1.42), warm[2] * 2.1))
    b = bsdf(k, c, .30 if not ribs else .85, coat=.6 if not ribs else 0, coat_r=.08)
    through = c
    if trans_col is not None:
        through = k.mix(k.mul(k.step(n, .45, .75), .35), trans_col, tuple(x * .55 for x in trans_col))
        if ribs:
            through = k.tint(through, k.mix(rib, (.62, .60, .58), (1, 1, 1)))
    if core:
        near_ = k.m("EXPONENT", k.mul(-1.0, k.pow(k.mul(k.sub(v, hot), 1 / .20), 2)))
        if pleat:
            up_ = k.step(v, hot, .92)
            through = k.tint(through, k.mix(k.pow(rib, .8), k.mix(up_, (1 - .30 * pleat, 1 - .33 * pleat, 1 - .36 * pleat), (1 - .58 * pleat, 1 - .62 * pleat, 1 - .66 * pleat)), (1 + .16 * pleat,) * 3))
        through = k.tint(through, k.mix(near_, (1 - .30 * core, 1 - .42 * core, 1 - .55 * core), (1 + .50 * core, 1 + .46 * core, 1 + .40 * core)))
        e = k.mul(e, k.lerp(near_, 1 - .45 * core, 1 + .85 * core))
    t = k.n("ShaderNodeBsdfTranslucent", {"Color": through})
    s = k.n("ShaderNodeMixShader", {0: trans, 1: b, 2: t})
    out(k, k.n("ShaderNodeAddShader", {0: s, 1: k.n("ShaderNodeEmission", {"Color": hotc, "Strength": e})}))


def build_interior():
    """#408: Oriental heritage flat."""
    # Chinese lacquer over rosewood: ox blood, near black in the figure, with a deep closed shine; the wood is only pale where an edge has been rubbed through
    ROS, RED, FRET = ((.0450, .0112, .0068), (.1700, .0390, .0205)), ((.0560, .0128, .0084), (.196, .0440, .0256)), ((.0400, .0110, .0058), (.1550, .0440, .0205))
    SCREEN = (.0480, .0125, .0062), (.1880, .0500, .0220)
    lacquer("rosewood", *ROS)
    lacquer("blind_wood", *ROS, edges=0.0)                    # slats of the venetian blinds: bare 8-corner boxes, all edge to Pointiness, which wore them orange from end to end. core/geo.py TIMBER must know the name, or the figure runs across the slat
    lacquer("rosewood_k", *ROS, grain=False)                 # the kitchen counter, signed off as it is: nothing done to the others reaches it
    lacquer("rosewood_red", *RED, .22, .95, 0.0)      # broad panels: no vertices along an edge to read wear from
    lacquer("rail_wood", (.0560, .0105, .0066), (.2350, .0450, .0250), .18, 1.0, 1.0, grain=False)      # the chair rail: what every hand and every chair back has touched
    lacquer("fretwork", *FRET, .26, .10, coat_r=.30)          # bars dull with sixty years of dusting: the bowl lamp of the back room hangs an arm and a half from the arch, and any polish on their flats throws it back as bare white pine
    # the chamfers of a member (core/geo.py box): the same lacquer, broken along the arris where sleeves and dusters have been at it
    lacquer("rosewood_arris", *ROS, edges=.32); lacquer("rosewood_red_arris", *RED, .22, .95, .30); lacquer("fretwork_arris", *FRET, .30, .13, .24, coat_r=.28)
    lacquer("rosewood_mould", *ROS, edges=.25, chair_dark=(.34, .39, .21))      # and the drawn mouldings; the arms of the easy chair, bent of the same stock, are darker
    # the screen to the nook (modules/interior.py keyed_screen) hangs clear of any bowl lamp: its bars kept their satin polish, and the wall light and the table lamp run along them
    lacquer("screen_fret", *SCREEN, .18, .48, coat_r=.16); lacquer("screen_fret_arris", *SCREEN, .20, .48, .24, coat_r=.16)
    lacquer("teak_bent", (.0720, .0270, .0110), (.2500, .0960, .0400), .16, .90)      # honey teak, steam bent, polished by sleeves
    m, k = new("brass_aged")                                # campaign brackets: hammered, never polished again, brown in the hollows
    p = k.obj()
    dn = k.voro(p, 64, feature="SMOOTH_F1")
    pat = k.step(k.add(k.mul(k.noise(p, 34, 6, .72), .7), k.mul(dn, .3)), .40, .62)
    out(k, bsdf(k, k.mix(pat, (.86, .56, .20), (.24, .145, .056)), k.lerp(pat, .19, .40), k.lerp(pat, 1.0, .90), k.bump(k.add(k.mul(dn, 1.0), k.mul(k.noise(p, 130, 3), .12)), .85, .0021)))
    # tabletop: walnut-figured rosewood under worn satin lacquer, the grain lying along each board
    for nm, ax in (("tabletop", 0), ("tabletop_x", 1)):
        m, k = new(nm)
        x, y, z = k.xyz(k.obj())
        dn_ = k.sub(z, .42)                                   # below the top the figure turns the corner and runs on down the edge
        x_, y_ = k.add(x, dn_), k.add(y, dn_)
        al, ac = (y_, x_) if ax == 0 else (x_, y_)
        bd = k.m("FLOOR", k.add(k.mul(ac, 1 / .300), .13))
        rnd = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(bd, 3.3, 7.1)}, noise_dimensions="3D").outputs[1])
        q = k.comb(k.add(al, k.mul(rnd[0], 5.0)), k.add(ac, k.mul(rnd[1], 3.0)), 0)
        wn, wd = lv(k, hd("rosewood_veneer1", "Diffuse"), k.map(q, (.50, .62, 1), (.1, .3, 0), (0, 0, math.pi / 2)), 5.2, 22.8, False), lv(k, gr("wood_table_worn", "Diffuse"), k.map(q, (1.0, 1.4, 1)), 5.4, 16.3, False)
        lines = k.noise(k.map(q, (2.2, 95, 1)), 1.0, 6, .74, .35)
        cath = k.m("ABSOLUTE", k.m("SINE", k.add(k.mul(ac, 150), k.mul(k.noise(k.map(q, (1.6, 7, 1)), 1.0, 4, .6), 16))))      # cathedral figure
        pore = k.step(k.noise(k.map(q, (14, 520, 1)), 1.0, 3, .7), .60, .72)
        fig = k.add(k.add(k.mul(wn, .52), k.mul(wd, .14)), k.add(k.mul(k.step(lines, .32, .68), .14), k.mul(cath, .02)))
        c = k.mix(k.step(fig, .16, .84), (.0340, .0122, .0078), (.2120, .0830, .0490))
        c = k.tint(c, k.mix(k.lerp(rnd[2], .34, .70) if ax else rnd[2], (.66, .64, .62), (1.24, 1.20, 1.14)))      # the cross boards at the ends were cut from one plank: side by side they must not read as slats
        fl = k.noise(k.map(q, (9, 230, 1)), 1.0, 3, .72)
        c = k.tint(c, k.mix(k.step(fl, .36, .64), (.58, .55, .53), (1.34, 1.24, 1.16)))
        hair = k.noise(k.map(q, (15, 300, 1), (.3, .1, 0)), 1.0, 3, .74)      # bundles of vessels, each a pixel or two wide from the armchair: what tells planed wood from a picture of it. Any finer and they fall between the pixels
        c = k.tint(c, k.mix(k.step(hair, .40, .60), (.52, .505, .49), (1.60, 1.46, 1.35)))
        c = k.tint(c, k.mix(k.step(k.noise(k.map(q, (5, 120, 1)), 1.0, 3, .6), .30, .70), (.78, .77, .75), (1.24, 1.22, 1.19)))      # and the figure one makes out from the armchair
        c = k.mix(k.mul(pore, .62), c, (.0080, .0032, .0024))
        p2 = k.comb(x, y, 0)
        sm = smears(k, k.map(p2, 1.05), False)
        rv = k.n("ShaderNodeVectorMath", {0: p2, 1: k.comb(3.42, 1.78, 0)}, operation="DISTANCE").outputs["Value"]
        ring = k.m("MAXIMUM", k.step(k.m("ABSOLUTE", k.sub(rv, .043)), .0032, .0010), k.step(k.m("ABSOLUTE", k.sub(k.n("ShaderNodeVectorMath", {0: p2, 1: k.comb(3.52, 1.16, 0)}, operation="DISTANCE").outputs["Value"], .036)), .0030, .0010))
        worn_ = k.step(k.noise(p2, 6.5, 8, .74), .60, .70)
        scr = k.m("MAXIMUM", k.step(k.noise(k.map(p2, (3.5, 120, 1), (0, 0, 0), (0, 0, .5)), 1.0, 4, .75), .650, .700), k.step(k.noise(k.map(p2, (110, 3.0, 1), (0, 0, 0), (0, 0, .25)), 1.0, 4, .75), .655, .705))
        c = k.mix(k.mul(scr, .40), c, (.230, .110, .060))          # a lifetime of cups and mah-jong
        c = k.mix(k.mul(worn_, .42), c, k.tint(c, (1.45, 1.38, 1.31))); c = k.mix(k.mul(ring, .55), c, (.230, .150, .105)); c = k.mix(k.mul(sm, .10), c, (.10, .06, .035))
        craze = k.mul(k.step(k.voro(k.n("ShaderNodeVectorMath", {0: p2, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p2, 22, 3, .6, color=True), "Scale": .02}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], 62, feature="DISTANCE_TO_EDGE"), .050, .015), k.step(k.noise(p2, 3.2, 5), .46, .62))      # varnish gone to alligator skin
        c = k.mix(k.mul(craze, .55), c, (.012, .005, .003))
        h = k.sub(k.add(k.mul(lines, .5), k.mul(k.noise(p2, 9, 3), 1.6)), k.add(k.mul(pore, .8), k.mul(craze, .9)))
        hc_ = k.img(hd("lacquered_cherry_wood"), k.map(q, (1.0, 1.0, 1)))
        h = k.add(h, k.add(k.mul(hc_, 1.4), k.mul(k.sub(hair, .5), .55)))
        c = k.tint(c, (.90, .86, .84)) if ax else c            # the end boards took the stain a little deeper: the same rosewood, a shade darker and no greyer
        fine_ = k.m("MAXIMUM", k.step(k.noise(k.map(p2, (4.5, 330, 1), (.7, .2, 0), (0, 0, .36)), 1.0, 3, .72), .665, .700), k.step(k.noise(k.map(p2, (300, 5.0, 1), (.1, .9, 0), (0, 0, -.30)), 1.0, 3, .72), .672, .706))      # hairlines in the varnish, a tenth of a millimetre wide: a lamp catches one here and one there
        grit_ = k.step(k.noise(k.map(q, (34, 260, 1), (.5, .2, 0)), 1.0, 3, .72), .56, .70)      # open pores, a few millimetres long, that no coat ever filled
        cross_ = k.mul(k.step(k.noise(k.map(p2, (70, 9.0, 1), (.4, .1, 0), (0, 0, .22)), 1.0, 4, .72), .600, .680), k.step(k.noise(p2, 4.2, 4, .6, .3), .46, .60))      # and short rubs across the grain, in drifts, where cups and a tray are pushed about
        fleck_ = k.step(k.noise(k.map(q, (21, 200, 1), (.9, .6, .2)), 1.0, 3, .72), .595, .640)      # silvery rays between the vessels, where the varnish has worn thin enough to show them
        c = k.mix(k.mul(grit_, .72), c, (.0100, .0038, .0026)); c = k.mix(k.mul(fleck_, .58), c, (.285, .155, .096)); c = k.mix(k.mul(cross_, .44), c, (.240, .125, .078))
        nq_ = k.map(q, (26, 62, 1), (.3, .8, 0)); nick_ = k.mul(k.step(k.voro(nq_, 1.0), .25, .15), k.step(k.xyz(k.voro(nq_, 1.0, "Color"))[0], .87, .90))      # nicks of the kind a ring, a watch strap, a dropped tile leaves: a few millimetres long, down to the pale wood
        c = k.mix(k.mul(nick_, .74), c, (.460, .280, .170))
        h = k.sub(h, k.add(k.mul(grit_, .55), k.mul(cross_, .30)))
        c = k.mix(k.mul(fine_, .20 if ax else .26), c, (.200, .096, .054))      # the varnish over all this was rubbed down by hand, coat upon coat: it lies over the grain and does not follow it, only the long waves of the pad and the hairlines tilt it (coat_n), so a lamp pools in it
        kept = k.mul(k.step(k.noise(p2, 3.3, 5, .62), .42, .58), k.sub(1.0, k.m("MAXIMUM", worn_, k.mul(sm, .8))))      # where no cup ever stood the varnish is as it was brushed on: there the lamps lie in it hard and small
        rubbed_ = k.mul(k.step(k.add(k.mul(k.noise(p2, 8.5, 5, .66, .4), .75), k.mul(k.noise(p2, 31, 4, .68), .25)), .560, .640), .42)      # and round the book and the tray, where things are set down and slid about, satin islands with an edge one can see
        geo_ = k.n("ShaderNodeNewGeometry")                   # the rounded lip of every board, where sleeves and trays have gone over it for fifty years: rubbed to pale wood in short lengths, and polished where it is not
        up_ = k.xyz(geo_.outputs["True Normal"])[2]
        lip_ = k.m("MAXIMUM", k.mul(k.step(up_, .990, .930), k.step(up_, .06, .24)), k.mul(k.step(geo_.outputs["Pointiness"], .512, .548), k.mul(k.step(up_, .9999, .990), k.step(up_, .10, .30))))
        bare_ = k.mul(lip_, k.step(k.add(k.mul(k.noise(k.comb(x, y, 0), 15, 5, .68, .3), .7), k.mul(k.noise(k.comb(x, y, 0), 62, 4, .7), .3)), .44, .56))
        c = k.mix(k.mul(bare_, .74), c, k.mix(k.noise(k.comb(x, y, 0), 90, 3), (.300, .165, .090), (.520, .320, .190)))
        out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", sm, worn_), .26, .50), 0, k.bump(h, .9, .0012), coat=k.lerp(k.m("MAXIMUM", k.mul(worn_, .55), k.mul(sm, .3)), .94 if ax else 1.0, .64), coat_ior=k.lerp(kept, 1.90, 2.25), spec=.20, coat_r=k.lerp(k.m("MAXIMUM", k.m("MAXIMUM", k.mul(sm, .7), k.mul(craze, .6)), k.m("MAXIMUM", ring, k.m("MAXIMUM", scr, k.m("MAXIMUM", lv(k, gr("SurfaceImperfections013", "Opacity"), k.map(p2, 1.9, (.1, .4, 0)), 26, 96, False), rubbed_)))), k.lerp(kept, .038, .020), .110), coat_n=k.bump(k.sub(k.add(k.mul(k.noise(p2, 5.5, 2, .45), 1.5), k.mul(k.noise(k.map(q, (1.2, 5.0, 1)), 3.0, 2, .5), .55)), k.add(k.mul(k.m("MAXIMUM", scr, k.mul(fine_, .8)), .22), k.add(k.mul(grit_, .10), k.mul(cross_, .14)))), .8, .0009)), disp=bounded(k, h, .6, 2.6, .00026))
    # plum-blossom wallpaper: 2.12 x 2.65 m repeat, distemper on rag paper, dead matte, stained by the climate
    for wp_, dim_, proud_ in (("wallpaper", 1.0, .0032), ("wallpaper_nook", .62, .0038)):      # the nook has had the dining lamp and the cook's smoke for forty years
     m, k = new(wp_)
     calm = (lambda was, now: now) if wp_ == "wallpaper" else (lambda was, now: was)      # whatever runs upright is held back on the open paper of the rooms, or it reads as boards; the nook, behind its screen, is as it was
     uv = k.uv()
     x, z, _ = k.xyz(uv)
     c = k.img(tex("home_wallpaper"), k.map(uv, (1 / 2.12, 1 / 2.65, 1)))
     fib, plh = k.img(gr("rough_linen"), k.map(uv, 3.1), False), k.img(gr("Plaster007"), k.map(uv, .62), False)
     pld = lv(k, gr("Plaster007", "Diffuse"), k.map(uv, .62), 120, 235, False)
     n1 = k.noise(uv, 1.7, 8, .70)
     tide_v = k.add(k.mul(n1, .8), k.mul(z, .10))
     ring = k.step(k.m("ABSOLUTE", k.sub(tide_v, .505)), .016, .003)                      # brown tide lines where damp stopped
     damp = k.step(tide_v, .50, .57)
     top = k.step(k.add(z, k.mul(k.noise(k.map(uv, (3.2, 1.1, 1)), 1.0, 7, .7), .9)), 2.55, 3.05)      # leaks from the cornice
     c = k.tint(c, k.mix(pld, (.86, .80, .72), (1.08, 1.07, 1.05)))
     c = k.mix(k.mul(damp, .34), c, k.tint(c, (.72, .60, .42))); c = k.mix(k.mul(ring, .34), c, (.190, .112, .052)); c = k.mix(k.mul(top, .42), c, k.tint(c, (.60, .47, .30)))
     c = k.tint(c, k.mix(k.add(k.mul(k.noise(uv, 112, 4, .74), .46), k.mul(k.noise(uv, 205, 3, .72), .54)), (.30, .28, .24), (1.70, 1.69, 1.66)))      # soft mottle of old distemper, no weave
     weep = k.mul(k.step(k.noise(k.map(uv, (26, .9, 1)), 1.0, 6, .68), .48, .66), k.step(k.noise(uv, 2.3, 5, .6), .40, .60))      # thin tea-coloured runs
     c = k.mix(k.mul(weep, calm(.34, .18)), c, k.tint(c, (.62, .48, .32)))
     spot = smears(k, k.map(uv, .9), False)
     c = k.mix(k.mul(spot, .15), c, (.150, .098, .055))
     seam = k.m("ABSOLUTE", k.sub(k.m("FRACT", k.add(k.mul(x, 1 / .53), .5)), .5))
     lift = k.mul(k.step(seam, .030, .001), k.step(k.noise(k.map(uv, (.6, 2.6, 1)), 2.0, 4), .44, .62))      # edges of the drops curling away
     c = k.mix(k.mul(k.step(seam, .0045, .0012), calm(.75, .40)), c, (.055, .034, .018))
     film_ = k.m("MAXIMUM", k.sub(1.0, lv(k, gr("Leaking012A", "Rough"), k.map(uv, .8), 9, 33, False)), k.mul(lv(k, gr("Leaking019C", "Rough"), k.map(uv, 1.1, (.2, .5, 0)), 4, 24, False), .8))
     ragged = k.mul(k.sub(k.noise(k.map(uv, (3.0, 1.6, 1)), 2.0, 7, .70), .5), .34)
     rub = k.step(k.add(z, ragged), 1.16, .93)               # shoulders, chair backs and dusters, a hand above the rail
     trim = k.n("ShaderNodeAttribute", attribute_name="trim_edge").outputs["Fac"]      # .72 beside a casing, the chair rail or the picture rail, 1 in the angle between two of them, 0 from 14 cm on (modules/interior.py trim_edge) and wherever nobody wrote it
     fray = k.add(ragged, k.mul(k.sub(k.noise(uv, 17, 6, .72), .5), .50))
     tide = k.pow(k.m("MAXIMUM", k.add(trim, k.mul(k.mul(fray, 1.15), k.step(trim, .0, .30))), .0), .75)      # soot and old paste, thickest in the angle, frayed on its way out; on the open paper it is nothing, not next to nothing
     ceil_ = k.step(k.add(z, k.mul(ragged, 1.1)), 2.10, 2.58)
     gutter = k.mul(k.step(seam, .050, .004), k.step(k.noise(k.map(uv, (1, 2.2, 1)), 2.4, 5, .66), .36, .62))
     dirt_ = k.m("MAXIMUM", k.m("MAXIMUM", k.mul(rub, .62), k.mul(tide, .80)), k.m("MAXIMUM", k.mul(ceil_, .60), k.mul(gutter, calm(.50, .27))))
     dirt_ = k.m("ADD", dirt_, k.mul(k.mul(film_, k.step(z, 1.2, 2.5)), calm(.34, .19)), clamp=True)
     c = k.mix(dirt_, c, k.tint(c, (.40, .285, .165)))
     c = k.mix(k.mul(k.step(tide, .55, 1.05), .42), c, k.tint(c, (.42, .34, .25)))      # and a dark line of it packed against the wood itself
     fibre_ = k.sub(k.mul(k.noise(k.map(uv, (1, 1, 1), (0, 0, 0), (0, 0, .6)), 255, 2, .7), 1.0), .5)
     c = k.tint(c, k.mix(k.add(.5, k.mul(k.add(fibre_, k.mul(k.sub(fib, .5), .2)), 1.3)), (.62, .60, .56), (1.38, 1.36, 1.32)))      # rag fibres in the sheet
     c = k.tint(c, k.mix(k.step(k.noise(k.map(uv, (57, 7, 1)), 1.0, 4, .62), .30, .70), (calm(.85, .92),) * 3, (calm(1.15, 1.08),) * 3))      # brush widths of the size under it, a finger wide and upright
     h = k.add(k.add(k.mul(fib, .12), k.mul(plh, 1.6)), k.add(k.mul(lift, calm(3.4, 1.9)), k.add(k.mul(k.noise(uv, 7, 5, .6), 1.8), k.mul(k.noise(uv, 200, 4, .7), .55))))
     h = k.add(h, k.mul(k.sub(k.img(hd("Wallpaper002B"), k.map(uv, .82, (.3, .2, 0))), .5), .55))      # blisters, mould bloom and lifted paper of a real wall
     if wp_ == "wallpaper_nook":                              # read from the armchair, five metres off: the mottle that still tells there is a finger's breadth wide, damp drawn into the rag and dried again
         c = k.tint(c, k.mix(k.step(k.add(k.mul(k.noise(uv, 116, 4, .74, .3), .58), k.mul(k.noise(uv, 215, 3, .72), .42)), .37, .63), (.85, .84, .81), (1.14, 1.135, 1.12)))
     out(k, bsdf(k, k.tint(c, tuple(q_ * dim_ for q_ in ((.97, .96, 1.05) if wp_ == "wallpaper" else (.95, .955, 1.10)))), k.lerp(spot, .82, .95), 0, k.bump(h, 1.0, proud_), sheen=.06))
    # herringbone teak from the parquet scan: oil worn through along the walking line, scuffs and dull wax everywhere
    m, k = new("parquet")
    p = k.obj()
    v = k.map(p, .62)
    c = k.img(hd("herringbone_parquet", "Diffuse"), v)
    bl = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
    # the laid pattern itself: 70 x 280 mm blocks at 45 degrees, each its own cut of teak, tarred joints
    WB, N = .070, 4
    a_, b_, _ = k.xyz(k.map(p, 1 / WB, (.31, .17, 0), (0, 0, .7853982)))
    fl, fr_ = (lambda t: k.m("FLOOR", t)), (lambda t: k.m("FRACT", t))
    ia, ib = fl(a_), fl(b_)
    m_ = k.m("FLOORED_MODULO", k.sub(ia, ib), 2.0 * N)
    hz = k.m("LESS_THAN", m_, N - .5)
    al1, al2 = k.add(m_, fr_(a_)), k.add(k.sub(2.0 * N - 1, m_), fr_(b_))      # distance along the block, in widths
    along, across = k.lerp(hz, al2, al1), k.lerp(hz, fr_(a_), fr_(b_))
    ident = k.comb(k.lerp(hz, ia, k.sub(ia, m_)), k.lerp(hz, k.sub(ib, k.sub(2.0 * N - 1, m_)), ib), hz)
    rnd = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": ident}, noise_dimensions="3D").outputs[1])
    edge_ = k.m("MINIMUM", k.m("MINIMUM", across, k.sub(1.0, across)), k.m("MINIMUM", along, k.sub(N, along)))
    joint = k.step(edge_, .075, .022)
    vein = k.noise(k.comb(k.add(k.mul(along, .42), k.mul(rnd[1], 31)), k.add(k.mul(across, 7.5), k.mul(rnd[2], 17)), rnd[0]), 1.0, 5, .70, .7)
    c = k.tint(k.mix(rnd[0], (.150, .060, .0230), (.540, .262, .106)), k.mix(k.step(bl, .06, .30), (.66, .62, .58), (1.34, 1.30, 1.24)))
    c = k.tint(c, k.mix(k.step(k.add(k.mul(vein, .6), k.mul(k.noise(k.comb(k.add(k.mul(along, 1.5), k.mul(rnd[2], 9)), k.add(k.mul(across, 24), k.mul(rnd[1], 5)), 0), 1.0, 3, .7), .4)), .36, .64), (.32, .29, .27), (1.72, 1.66, 1.56)))
    c = k.mix(k.mul(joint, .88), c, (.010, .006, .004))
    fg = lv(k, gr("wood_floor_deck", "Diffuse"), k.map(p, 1.1, (.2, 0, 0), (0, 0, .7853982)), 30, 150)
    c = k.tint(c, k.mix(fg, (.62, .60, .58), (1.36, 1.33, 1.28)))
    w = k.step(k.noise(p, 1.4, 8, .70), .40, .66)
    sm = smears(k, k.map(p, .7), False)
    c = k.mix(k.mul(w, .28), c, (.040, .023, .013)); c = k.mix(k.mul(sm, .12), c, (.105, .062, .038))
    h = k.add(k.sub(k.add(k.mul(vein, .55), k.mul(rnd[1], .35)), k.mul(joint, 1.1)), k.mul(k.img(gr("wood_table_worn"), k.map(p, 1.6), True), .35))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", w, sm), k.mul(k.img(hd("herringbone_parquet", "Rough"), v), .75), .78), 0, k.bump(h, 1.0, .0046), coat_n=k.bump(h, 1.0, .0034), coat=k.lerp(k.m("MAXIMUM", sm, k.mul(joint, .7)), .74, .22), coat_r=k.lerp(sm, .095, .30)))      # wax walked to a shine; blocks cupped and proud of one another, joints open
    # cream octagons with bottle-green diamonds, ochre border strips drawn as geometry
    m, k = new("foyer_tile")
    p = k.obj()
    x, y, _ = k.xyz(p)
    s_ = .104
    fx, fy = k.sub(k.m("FRACT", k.mul(x, 1 / s_)), .5), k.sub(k.m("FRACT", k.mul(y, 1 / s_)), .5)
    ax, ay = k.m("ABSOLUTE", fx), k.m("ABSOLUTE", fy)
    corner = k.add(ax, ay)                                   # 1.0 at the tile corner
    dia = k.step(corner, .775, .785)
    gt = k.m("MAXIMUM", k.mul(k.step(k.m("MAXIMUM", ax, ay), .478, .487), k.sub(1.0, dia)), k.step(k.m("ABSOLUTE", k.sub(corner, .775)), .022, .012))
    cell = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.n("ShaderNodeVectorMath", {0: k.map(p, (1 / s_, 1 / s_, 0))}, operation="FLOOR").outputs[0]}, noise_dimensions="3D").outputs[1])
    c = k.mix(cell[0], (0.784, 0.663, 0.475), (0.880, 0.851, 0.633))
    c = k.mix(dia, c, k.mix(cell[1], (.012, .050, .030), (.026, .085, .050)))
    c = k.mix(gt, c, (.042, .027, .015))                     # sixty years of mop water in the joints
    ware = k.step(k.noise(p, 2.4, 6, .66), .42, .70)
    c = k.tint(c, k.mix(k.mul(cell[1], k.sub(1.0, dia)), (1.06, 1.06, 1.06), (.86, .83, .77)))      # fired in many batches, and no two have aged alike
    c = k.mix(k.mul(ware, .22), c, (.11, .066, .032))
    c = k.mix(k.mul(k.step(k.add(k.m("MAXIMUM", ax, ay), k.mul(k.sub(k.noise(p, 26, 5, .7), .5), .16)), .40, .50), .26), c, k.tint(c, (.50, .42, .32)))      # dirt creeps in over every edge from the joint
    sm = smears(k, k.map(p, .9), False)
    c = k.mix(k.mul(sm, .24), c, (.095, .062, .034))
    c = k.tint(c, k.mix(k.noise(p, 130, 5, .72), (.80, .79, .77), (1.16, 1.16, 1.16)))
    pit = k.step(k.noise(p, 85, 6, .75), .66, .70)
    c = k.mix(k.mul(pit, .8), c, (.055, .036, .020))
    aisle_ = k.step(k.m("ABSOLUTE", k.sub(k.add(x, k.mul(k.sub(k.noise(p, 1.1, 3), .5), .30)), .36)), .52, .16)      # the line everybody walks, from the arch to the door
    trod = k.mul(k.m("MAXIMUM", k.mul(k.step(k.add(k.noise(p, 1.3, 5, .62), k.mul(k.sub(cell[2], .5), .10)), .40, .60), .55), k.mul(aisle_, k.lerp(cell[2], .72, 1.0))), k.sub(1.0, gt))      # forty years of soles have waxed some of them more than others: a warm, low shine that breaks at every joint
    c = k.mix(k.mul(trod, .16), c, k.tint(c, (1.10, .96, .74)))
    # each octagon lies in its bed at a tilt of its own, two degrees at most, and its glaze is drawn down a little to the joint: so the light of the hall lies on them broad and satin, on each a little otherwise
    dome_ = k.bump(k.mul(k.add(k.mul(fx, fx), k.mul(k.mul(fy, fy), 2.2)), k.mul(k.sub(dia, 1.0), k.lerp(cell[2], .10, 1.0))), 1.0, k.lerp(aisle_, .0015, .0010), k.bump(k.add(k.mul(k.noise(p, 2.3, 2, .5), 1.0), k.mul(k.noise(p, 7.5, 2, .5), .30)), 1.0, .0060))      # drawn down hard on some and hardly on others, and the bed under all of them has sunk in long waves: a lamp lies over five or six tiles and not as one dot on each
    lay = tilted(k, dome_, k.n("ShaderNodeVectorMath", {0: k.comb(cell[0], cell[1], 0), 1: (1.8, 3.4, 0), 2: (-.9, -1.7, 0)}, operation="MULTIPLY_ADD").outputs[0], k.mul(k.sub(1.0, dia), k.lerp(aisle_, .040, .024)))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", ware, sm), .24, k.lerp(trod, .74, .52)), 0, k.bump(k.sub(k.add(k.mul(k.noise(p, 40, 5, .7), .30), k.mul(k.img(gr("Plaster007"), k.map(p, 1.4), False), .30)), k.add(gt, k.mul(pit, .5))), .9, .0019), coat=k.mul(k.lerp(sm, k.lerp(trod, .74, 1.0), .30), k.sub(1.0, k.mul(gt, .92))), coat_r=k.lerp(k.mul(sm, k.lerp(trod, 1.0, .45)), k.lerp(trod, k.lerp(cell[1], .110, .180), k.lerp(cell[1], .060, .110)), .26), coat_n=lay, coat_ior=1.54))
    simple("border_ochre", (.50, .270, .072), .24, 0, .35, 14, .2, coat=.45, coat_r=.14)
    simple("foyer_cream", (.66, .55, .365), .30, 0, .20, 9, .2, coat=.45, coat_r=.16)      # the plain course outside the ochre one: the ware of the octagons without their diamonds
    picture("porcelain", .10, (2.0, 3.0, 1), (.92, .95, 1.0), coat=1.0)
    picture("porcelain_b", .10, (2.0, 4.2, 1), (.94, .96, 1.0), coat=1.0); picture("porcelain_c", .12, (2.0, 4.6, 1), (.96, .95, .92), coat=1.0)
    m, k = new("porcelain_stand")                            # the umbrella stand in the foyer: big blue peonies on a white ground, read from the far end of the hall. Only the flowered field of the artwork, turned over at its edges, its paper white and its blue as deep as cobalt goes
    u, v, _ = k.xyz(k.uv())
    p = k.obj()
    c = k.img(tex("home_porcelain"), k.comb(u, k.add(.352, k.mul(k.sub(k.xyz(p)[2], .440), 1.29)), 0))      # once round and once up the wall, from rule to rule: blooms as wide as a hand
    c = k.mix(k.step(k.xyz(c)[0], .20, .40), k.mix(k.step(k.xyz(c)[0], .010, .115), (.012, .040, .300), (.170, .285, .690)), (.820, .840, .830))
    c = k.tint(c, k.mix(k.noise(p, 9, 5, .6), (.90, .90, .88), (1.04, 1.04, 1.04)))
    out(k, bsdf(k, c, .10, 0, k.bump(k.noise(p, 90, 4), .3, .001), coat=1.0, coat_r=.05))
    picture("tin_floral", .38, (1.0, 1.0, 1), (.62, .30, .22), art="wallpaper")
    picture("rug", .95, cloth=True, bump=420)
    picture("scroll", .75); picture("landscape", .75); picture("landscape_nook", .75)
    m, k = new("fu")                                         # the plaque by the door: red satin paper on board, and on it the character and its scrolls laid in leaf that was brushed on by hand and has gone to old gold
    p, uv = k.obj(), k.uv()
    c = k.img(tex("home_fu"), uv)
    leaf_ = k.step(k.xyz(c)[1], .10, .30)                     # linear green: next to nothing in the red, a third and more in the gold
    u_, v_, _ = k.xyz(uv)
    st_ = k.noise(k.comb(k.mul(k.add(u_, v_), 9.0), k.mul(k.sub(u_, v_), 210.0), 0), 1.0, 4, .70, .4)      # the strokes of the brush run slantwise across it
    dull_ = k.step(k.add(k.mul(k.noise(uv, 9, 5, .66), .7), k.mul(k.noise(uv, 54, 4, .7), .3)), .42, .62)
    red_ = k.tint(c, k.mix(k.step(k.add(k.mul(k.noise(uv, 130, 4, .72), .6), k.mul(k.noise(uv, 7, 5, .62), .4)), .36, .64), (.66, .60, .58), (1.22, 1.16, 1.12)))
    gold_ = k.tint(k.tint(c, k.mix(k.step(st_, .34, .66), (.86, .80, .66), (1.72, 1.62, 1.36))), k.mix(k.mul(dull_, .60), (1.0, 1.0, 1.0), (.66, .58, .46)))
    h_ = k.add(k.mul(leaf_, 1.0), k.add(k.mul(k.mul(leaf_, st_), .55), k.mul(k.noise(uv, 260, 3, .7), .22)))
    out(k, bsdf(k, k.mix(leaf_, red_, gold_), k.lerp(leaf_, k.lerp(k.noise(uv, 24, 5, .68), .30, .58), k.lerp(dull_, k.lerp(st_, .20, .38), .52)), k.mul(leaf_, k.lerp(dull_, .52, .30)), k.bump(h_, .8, .0007), coat=k.mul(k.sub(1.0, leaf_), .22), coat_r=.24))
    m, k = new("book")                                       # the paperback on the table: cheap yellow stock, a landscape printed in black ink that has to hold at four metres, the title in red. The ink is told from the red by the red channel, which is high in paper and title alike
    c = k.img(tex("home_book"), k.uv())
    ink_ = k.step(k.xyz(c)[0], .46, .14)                     # linear: the stock lies at .50, the title at .36, a pale wash at .30, full ink under .05
    warm_ = k.step(k.sub(k.xyz(c)[0], k.mul(k.xyz(c)[1], 2.6)), .0, .12)      # 1 on the title and its rule
    c = k.mix(k.mul(ink_, k.sub(1.0, warm_)), c, k.tint(c, (.30, .29, .31)))
    c = k.tint(c, k.mix(warm_, (1.03, 1.02, 1.0), (1.10, .86, .86)))
    p = k.obj()
    out(k, bsdf(k, c, .55, 0, k.bump(k.noise(p, 90, 4), .3, .001)))
    m, k = new("fabric")                                    # figured brocade, satin pattern standing off a ribbed ground
    tint_, box_ = (k.n("ShaderNodeAttribute", attribute_name=q).outputs["Fac"] for q in ("chair_tint", "chair_boxing"))      # the easy chair by the window (modules/interior.py marked): old olive gold where one sits and leans, browner on the boxing; the other chairs have neither
    uv, uw = k.map(k.uv(), (2.6, 2.6, 1)), k.map(k.uv(), (1.55, 1.55, 1), (.23, .41, 0))
    c, h = k.mix(tint_, k.img(tex("home_fabric"), uv), k.img(tex("home_fabric"), uw)), k.lerp(tint_, k.img(tex("home_fabric_h", True), uv), k.img(tex("home_fabric_h", True), uw))      # and its figure is drawn larger: a damask for a big chair
    c = k.tint(c, k.mix(k.noise(k.uv(), 420, 3, .7), (.74, .74, .74), (1.24, 1.24, 1.24)))
    c = k.mix(k.mul(smears(k, k.map(k.uv(), 1.3), False), .22), c, (.085, .055, .028))
    pat = k.step(h, .30, .60)
    c = k.tint(c, k.mix(tint_, (1.0, 1.0, 1.0), k.mix(box_, (1.98, 2.00, 1.62), (1.32, 1.14, .66))))
    grey_ = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]       # on the easy chair the flowers have faded into their ground: a damask in two tones of old olive gold, a little darker on the boxing
    two_ = k.tint(k.comb(*(k.lerp(k.step(h, .22, .66), .082, .160),) * 3), k.mix(box_, (1.16, .785, .300), (.93, .605, .228)))
    c = k.mix(k.mul(tint_, .40), c, k.tint(k.comb(grey_, grey_, grey_), (1.14, .785, .34))); c = k.mix(k.mul(tint_, .52), c, two_)
    out(k, bsdf(k, c, k.lerp(pat, .88, .50), 0, k.bump(k.add(k.mul(h, 1.0), k.mul(k.noise(k.uv(), 10, 4), 1.6)), 1.0, .0024), sheen=.30))
    m, k = new("rice_paper")                                # behind the lattice: mulberry paper gone the colour of tea, long fibres in it, a quarter of the lamplight coming through
    p = k.obj()
    fb = k.m("MAXIMUM", k.step(k.noise(k.map(p, (90, 90, 760), (0, 0, 0), (.5, .4, 0)), 1.0, 3, .6), .56, .70), k.step(k.noise(k.map(p, (640, 640, 80), (.3, .1, .2), (-.3, .2, 0)), 1.0, 3, .6), .58, .72))
    c = k.tint((.24, .145, .065), k.mix(k.noise(p, 7, 6, .68), (.80, .78, .74), (1.20, 1.21, 1.22)))
    c = k.mix(k.mul(fb, .30), c, k.tint(c, (1.45, 1.42, 1.34)))
    n = k.bump(k.add(fb, k.mul(k.noise(p, 420, 3, .6), .5)), .6, .0004)
    out(k, k.n("ShaderNodeMixShader", {0: .25, 1: bsdf(k, c, .90, 0, n), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": c, "Normal": n})}))
    m, k = new("umb_foyer")                                 # his own umbrella, furled in the stand: black proofed cloth, dry, with the dull shine of the folds
    p = k.obj()
    fold = k.noise(k.map(p, (1, 1, .14)), 64, 4, .6)
    c = k.tint((.026, .027, .032), k.mix(fold, (.72, .72, .72), (1.26, 1.26, 1.26)))
    n = k.bump(k.add(fold, k.mul(k.noise(p, 900, 2, .5), .12)), .7, .0014)
    out(k, bsdf(k, c, .46, 0, n, coat=.45, coat_r=.20, coat_n=n, sheen=.06))
    m, k = new("lacework")
    ph_, a = k.img(tex("home_lace"), k.uv(), alpha=True)      # the photograph itself: every thread's own light and shade, nothing at all between them
    p = k.obj()
    th = k.noise(p, 1500, 2, .6)
    c = k.tint(ph_, k.mix(k.step(k.noise(p, 5, 5), .35, .70), (.86, .93, 1.00), (.73, .76, .78)))
    b = bsdf(k, c, .88, 0, k.bump(k.add(k.add(k.mul(a, .8), k.mul(k.n("ShaderNodeRGBToBW", {0: ph_}).outputs[0], 1.6)), k.mul(th, .2)), 1.0, .0016), alpha=k.step(a, .42, .72), sheen=.35)      # the cut-out runs through the middle of a thread's soft edge: any lower and the finer holes, two pixels wide from the armchair, fill up with half-lit cotton
    out(k, b)
    m, k = new("cushion")                                   # needlecord on a linen ground, sat on for years
    uv = k.uv()
    x, y, _ = k.xyz(uv)
    rib = k.m("ABSOLUTE", k.m("SINE", k.add(k.mul(x, 520), k.mul(k.noise(uv, 9, 3), 2.2))))
    li, crease = k.img(gr("rough_linen"), k.map(uv, 5.0), False), k.noise(k.map(uv, (1, .6, 1)), 6.5, 6, .62, .8)
    c = k.mix(k.mul(k.pow(rib, .7), k.lerp(li, .55, 1.0)), (.045, .0125, .0080), (.190, .048, .026))
    c = k.mix(k.mul(k.step(k.noise(uv, 8, 6, .7), .50, .72), .4), c, (.200, .085, .052))
    out(k, bsdf(k, c, .92, 0, k.bump(k.add(k.add(k.mul(rib, .5), k.mul(li, .45)), k.mul(crease, 5.0)), 1.0, .0026), sheen=.35))
    m, k = new("celadon")                                  # crackled jade-green glaze
    p = k.obj()
    ed = k.voro(p, 34, feature="DISTANCE_TO_EDGE")
    c = k.mix(k.noise(p, 9, 3), (.225, .315, .215), (.36, .45, .315))
    c = k.mix(k.step(ed, .022, .004), c, (.085, .105, .065))
    out(k, bsdf(k, c, .14, coat=1.0, coat_r=.04, sss=.05))
    m, k = new("terrazzo")                                  # marble chips of three sizes in stained cement, polish long gone
    p = k.obj()
    wob = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 60, 4, .6, color=True), "Scale": .0075}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    pal = lambda q: k.mix(k.step(q[0], .24, .25), (.030, .019, .013), k.mix(k.step(q[0], .50, .51), (.170, .066, .035), k.mix(k.step(q[0], .68, .69), (.165, .125, .088), k.mix(k.step(q[0], .87, .88), (.800, .700, .550), (.045, .038, .033)))))
    c = k.mix(k.img(gr("Concrete049"), k.map(p, 5.0), True), (.300, .222, .152), (.470, .372, .268))
    relief = k.mul(k.noise(p, 240, 4, .7), .3)
    for sc, th, seed in ((190, .34, .0), (105, .40, .37), (62, .385, .71)):
        q_ = k.map(wob, 1, (seed, seed * 2, seed * 3))
        d, cc = k.voro(q_, sc), k.xyz(k.voro(q_, sc, "Color"))
        chip = k.mul(k.step(d, th, th * .90), k.step(cc[2], .14, .18))
        vein = k.tint(pal(cc), k.mix(k.noise(p, 150, 5, .7), (.70, .70, .70), (1.25, 1.25, 1.25)))
        c = k.mix(chip, c, vein); relief = k.add(relief, k.mul(chip, .35))
    sm = smears(k, k.map(p, 1.2))
    st_ = k.step(k.noise(p, 6.5, 8, .72), .50, .70)
    c = k.mix(k.mul(st_, .34), c, k.tint(c, (.44, .33, .21))); c = k.mix(k.mul(sm, .10), c, (.090, .058, .034))      # tea, soy and oil
    out(k, bsdf(k, c, k.lerp(sm, .42, .78), 0, k.bump(relief, 1.0, .0016), coat=k.lerp(sm, .16, .03), coat_r=k.lerp(k.noise(p, 9, 4), .10, .34)))
    m, k = new("mosaic_green")                             # 29 mm sage, celadon and putty tiles laid out of the box, forty years of frying behind them
    uv = k.uv()
    s2 = 1 / .046
    u, v, _ = k.xyz(k.map(uv, s2))
    fx, fy = k.m("FRACT", u), k.m("FRACT", v)
    ed = k.m("MINIMUM", k.m("MINIMUM", fx, k.sub(1.0, fx)), k.m("MINIMUM", fy, k.sub(1.0, fy)))
    q = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", u), k.m("FLOOR", v), 0)}, noise_dimensions="3D").outputs[1])
    ch = k.m("FLOORED_MODULO", k.add(k.add(k.m("FLOOR", u), k.m("FLOOR", v)), k.m("GREATER_THAN", q[2], .80)), 2.0)
    c = k.mix(ch, k.mix(q[0], (.060, .118, .076), (.170, .250, .165)), k.mix(q[1], (.330, .325, .235), (.500, .470, .345)))
    c = k.tint(c, k.mix(k.noise(uv, 120, 5, .7), (.66, .68, .66), (1.30, 1.28, 1.24)))
    gt = k.step(k.add(ed, k.mul(k.sub(k.noise(uv, 95, 4), .5), .045)), .046, .026)
    grease = k.step(k.add(k.noise(uv, 3.6, 8, .70), k.mul(k.step(v, 24.0, 2.0), .10)), .48, .68)
    c = k.mix(gt, c, k.mix(grease, (.115, .092, .060), (.045, .030, .018)))
    c = k.mix(k.mul(grease, .52), c, (.140, .088, .036))
    chipd = k.mul(k.step(k.noise(uv, 24, 7, .75), .660, .675), .9)
    c = k.mix(chipd, c, (.150, .125, .092))
    sm = smears(k, k.map(uv, 1.1), False)
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", k.m("MAXIMUM", gt, chipd), sm), k.lerp(q[2], .16, .34), .78), 0, k.bump(k.sub(k.sub(k.add(k.mul(q[2], .45), k.mul(k.noise(uv, 40, 3), .35)), gt), chipd), .9, .0019), coat=k.lerp(k.m("MAXIMUM", sm, gt), .42, .03), coat_r=k.lerp(grease, .09, .30)))
    m, k = new("coir")
    p = k.obj()
    f1, f2 = k.noise(k.map(p, (60, 420, 200), (0, 0, 0), (0, 0, .5)), 1.0, 4, .7), k.noise(k.map(p, (420, 70, 200), (0, 0, 0), (0, 0, .3)), 1.0, 4, .7)
    h = k.m("MAXIMUM", f1, f2)                               # crossing fibres
    c = k.mix(k.step(h, .42, .72), (.215, .118, .052), (.820, .510, .235))
    c = k.mix(k.mul(k.step(k.noise(p, 7, 6, .7), .46, .68), .28), c, (.045, .030, .020))
    out(k, bsdf(k, c, .97, 0, k.bump(h, 1.0, .0045), sheen=.15))
    m, k = new("clay_pot")                                  # coarse stoneware: iron specks, thumbed slip, soot climbing from the flame
    p = k.obj()
    _, _, z = k.xyz(p)
    gn, sp = k.noise(p, 75, 8, .74), k.voro(p, 330)
    c = k.mix(k.noise(p, 7, 7, .68), (.120, .044, .020), (.300, .118, .050))
    c = k.tint(c, k.mix(gn, (.66, .64, .62), (1.32, 1.30, 1.26))); c = k.mix(k.step(sp, .20, .12), c, (.030, .016, .010))
    soot = k.step(k.add(z, k.mul(k.sub(k.noise(k.map(p, (1, 1, .4)), 24, 6, .7), .5), .085)), W.HALL_Z + 1.092, W.HALL_Z + 1.044)
    c = k.mix(k.mul(soot, .86), c, (.0085, .0070, .0060))
    drip = k.step(k.add(z, k.mul(k.noise(k.map(p, (1, 1, .15)), 26, 4, .6), .060)), W.HALL_Z + 1.128, W.HALL_Z + 1.136)      # a warm tenmoku glaze poured over the shoulder
    c = k.mix(k.mul(drip, .60), c, k.mix(k.noise(p, 34, 5, .7), (.080, .027, .009), (.225, .088, .026)))
    out(k, bsdf(k, c, k.lerp(k.noise(p, 11, 5), .46, .74), 0, k.bump(k.add(k.mul(gn, k.lerp(drip, 1.0, .4)), k.mul(k.step(sp, .2, .12), -.6)), .7, .0014), coat=k.lerp(drip, k.lerp(soot, .30, .05), .90), coat_r=k.lerp(drip, .26, .09)))
    m, k = new("stove_enamel")                              # cream enamel: burnt grease baked on round the ring, chips, rust at every edge
    p = k.obj()
    x, y, z = k.xyz(p)
    bx, by = k.sub(x, W.REAR[0] + .41), k.sub(y, W.STOVE_Y)
    rd = k.m("SQRT", k.add(k.mul(bx, bx), k.mul(by, by)))
    nn, fine = k.noise(p, 19, 8, .74), k.noise(p, 80, 6, .72)
    burn = k.mul(k.step(k.add(rd, k.mul(k.sub(nn, .5), .10)), .185, .075), k.step(z, W.HALL_Z + .930, W.HALL_Z + .985))
    drip = k.mul(k.step(k.noise(k.map(p, (34, 34, 3.2)), 1.0, 7, .7), .50, .66), k.step(k.noise(p, 5, 4), .36, .58))
    sm = smears(k, k.map(p, 2.6))
    chip = k.step(k.add(k.mul(nn, .6), k.mul(fine, .4)), .580, .592)
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    edge = k.mul(k.step(pt, .505, .56), k.step(nn, .36, .58))      # enamel knocked off every corner
    c = k.mix(k.noise(p, 9, 5), (.300, .245, .160), (.500, .430, .305))
    c = k.mix(k.mul(k.step(k.noise(p, 6.5, 8, .74), .44, .66), .72), c, (.165, .098, .040))      # cooked-on fat, gone to varnish
    c = k.mix(k.mul(sm, .45), c, (.120, .072, .034)); c = k.mix(k.mul(drip, .82), c, (.070, .034, .012)); c = k.mix(k.mul(burn, .95), c, k.mix(fine, (.010, .007, .005), (.070, .032, .013)))
    chip = k.m("MAXIMUM", chip, edge)
    c = k.mix(chip, c, k.mix(fine, (.026, .014, .009), (.165, .064, .024)))
    out(k, bsdf(k, c, k.lerp(k.m("MAXIMUM", k.m("MAXIMUM", chip, burn), sm), .24, .80), 0, k.bump(k.add(k.sub(k.mul(drip, .6), k.mul(chip, 1.3)), k.mul(k.mul(burn, fine), 1.2)), 1.0, .0022), coat=k.lerp(k.m("MAXIMUM", burn, sm), .55, .04), coat_r=.12))
    simple("enamel_cream", (.55, .47, .32), .28, 0, .5, 9, .1)
    m, k = new("jade_glass")                                # pressed bottle-green glass, thick at the foot, ash ground into the cuts
    p = k.obj()
    ash = k.step(k.noise(p, 60, 5, .7), .50, .68)
    b = bsdf(k, k.mix(k.mul(ash, .55), (.010, .042, .022), (.115, .105, .085)), k.lerp(ash, .05, .6), 0, coat=1.0, coat_r=.03, coat_ior=1.55)
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(k.sub(1.0, ash), .45), 1: b, 2: k.n("ShaderNodeBsdfPrincipled", {"Base Color": (.30, .62, .40, 1), "Roughness": .03, "IOR": 1.55, "Transmission Weight": 1.0, "Transmission Dispersion Scale": .5, "Transmission Dispersion Abbe Number": 36.0})}))      # lead glass: its cut edges split the lamp
    simple("lamp_black", (.012, .011, .010), .30)
    simple("bakelite", (.014, .011, .010), .26, 0, .5, 22, .15, coat=.8, coat_r=.10)
    simple("palm_leaf", (.150, .340, .090), .22, 0, .5, 26)
    simple("blossom_dry", (.86, .78, .62), .7, 0, .3, 30)
    simple("twig", (.085, .050, .028), .8, 0, .3, 30)
    simple("neck_towel", (.150, .128, .100), .92, 0, .3, 60, .5); simple("cotton_towel", (.52, .46, .35), .9, 0, .3, 60, .5)
    simple("bamboo", (.40, .23, .09), .55, 0, .35, 40)
    simple("radio_cloth", (.84, .68, .42), .9, 0, .34, 420, .9)
    simple("dial", (.30, .215, .095), .42, emit=(1, .60, .20), estr=.07)
    shade("shade_silk", (.046, .031, .0145), (1, .43, .115), .34, ribs=66, hot=.40, spread=.28, trans=.5, trans_col=(.240, .172, .088), core=1.30, pleat=1.05)      # it is this one that lights the palm and the planter: through the silk, not by a glow painted on it, which would burn the pleats away
    shade("shade_silk_win", (.050, .034, .0075), (1, .45, .095), 1.2, ribs=66, hot=.40, spread=.34, trans=.5)      # the one in the window, read from across the street
    shade("shade_amber", (.115, .052, .0165), (1, .46, .125), 1.35, ribs=14, hot=.40, spread=.22, trough=.30)
    shade("shade_milk", (.070, .054, .034), (1, .56, .23), 1.7, hot=.55, spread=.40)
    m, k = new("shade_flute")                               # acid-etched glass in ten flutes: three parts in five let the lamp through, blurred, the rest is lit up from inside by it. The bulb is a soft white core in the middle, the bell round it cream and amber to its very lip, and at the sides one just sees the wall behind
    p = k.obj()
    u, v, _ = k.xyz(k.uv())
    fl = k.add(.5, k.mul(.5, k.m("COSINE", k.mul(u, 6.2831853 * 10))))
    back = k.pow(fl, .80)                                     # 1 across the back of a flute, 0 in the narrow groove (modules/interior.py bell_shade)
    lip = k.step(v, .88, 1.0)                                 # the rolled mouth was fire-polished after the etching: clearer, and all the light that runs down inside the glass comes out there
    etch = k.add(k.mul(k.noise(p, 420, 3, .7), .55), k.mul(k.noise(p, 1400, 2, .6), .45))
    slow = k.noise(p, 34, 3)
    n = k.bump(k.add(k.mul(etch, .34), k.mul(slow, .5)), .8, .0010)
    # `Thin Wall`: a ray goes through each skin and straight on, it is never inside a solid. So one sheet without a thickness and a bell with two skins look alike, and neither can shut the light in and go black along its edge. Next to nothing is swallowed on
    # the way: from the middle of the hall one looks through four skins, and any more colour than this in each of them is smoke in all
    clear = k.n("ShaderNodeBsdfPrincipled", {"Base Color": k.mix(back, (.80, .600, .370), (1.0, .945, .830)), "Roughness": k.lerp(lip, .30, .20), "IOR": 1.48, "Transmission Weight": 1.0, "Thin Wall": True, "Normal": n,
                                             "Coat Weight": .60, "Coat Roughness": .09, "Coat IOR": 1.50, "Coat Normal": k.bump(slow, .5, .0008)})      # the coat is the skin of the glass itself: it mirrors the hall in long soft lights down every flute
    glow = k.n("ShaderNodeBsdfTranslucent", {"Color": k.mix(back, (.205, .120, .052), (.470, .335, .185)), "Normal": n})
    # what the etching keeps of the lamp and hands on from flake to flake, all the way round: fullest at the height of the bulb, honey towards the neck, gathered in the thickness of the glass where one looks along it and in the lip
    along = k.pow(k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"], 3.0)
    lamp_ = k.m("EXPONENT", k.mul(-1.0, k.pow(k.mul(k.sub(v, .56), 1 / .50), 2)))
    st = k.mul(k.mul(k.lerp(lamp_, .30, 1.0), k.lerp(back, .27, 1.0)), k.mul(k.add(1.0, k.add(k.mul(along, .45), k.mul(lip, .95))), k.lerp(etch, .90, 1.10)))
    lit_ = k.n("ShaderNodeEmission", {"Color": k.mix(k.mul(lamp_, back), (1, .440, .130), (1, .640, .300)), "Strength": k.mul(st, .225)})
    out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeMixShader", {0: k.lerp(lip, .40, .30), 1: clear, 2: glow}), 1: lit_}))
    m.cycles.emission_sampling = "NONE"                      # it lights nothing by itself: the room has the lamp (core/rig.py)
    emit("lamp_core", (1, .80, .50), 26)
    shade("shade_corridor", (.26, .17, .08), (1, .55, .19), 2.3, hot=.6, spread=.6)
    facade("corridor_dado", (.95, .74, .46), "painted_concrete", .5, 1.0, soot=.40, peel=.35)
    m, k = new("shade_globe")                               # opal schoolhouse globe with its lamp burning: full in the middle, a shade warmer and dimmer at the rim
    fc = k.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]
    out(k, bsdf(k, (.30, .24, .16), .16, coat=1.0, coat_r=.04, emit=k.mix(fc, (1, .74, .42), (1, .50, .19)), estr=k.lerp(k.pow(fc, 1.4), 2.3, .75)))
    m, k = new("flame_blue")                                # gas burning in a soft ring: a pale blue root, a clear violet veil above it, hardly there at the tips. UV: round the ring, up the flame
    uv = k.uv()
    u, v, _ = k.xyz(uv)
    jet = k.m("ABSOLUTE", k.m("SINE", k.mul(u, 3.14159265 * 26)))
    lick = k.lerp(k.noise(k.map(uv, (26, 1.4, 1)), 1.0, 3, .6), .55, 1.25)
    a_ = k.mul(k.mul(k.m("EXPONENT", k.mul(v, -2.6)), k.step(v, k.mul(lick, .95), k.mul(lick, .35))), k.lerp(k.pow(jet, .7), .30, 1.0))
    fl = k.n("ShaderNodeEmission", {"Color": k.mix(k.step(v, .02, .55), (.10, .36, 1), (.20, .16, .80)), "Strength": 1.5})
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(a_, .55), 1: k.n("ShaderNodeBsdfTransparent"), 2: fl}))
    emit("tube_kitchen", (1, .70, .36), 5.5)


MODELS = ("ArmChair_01", "calathea_orbifolia_01", "industrial_caged_sconce", "industrial_wall_lamp", "tea_set_01", "antique_ceramic_vase_01", "brass_pan_01", "brass_pot_01", "ceramic_vase_01", "chinese_cabinet", "chinese_commode", "chinese_tea_table", "plastic_crate_01", "plastic_crate_02", "plastic_crate_03")


def build_models():
    """Shaders of the CC0 scanned models, re-homed here as cc_<model>_<n> with vendored maps."""
    from .props import HD, source, wanted
    for name in (*MODELS, *HD):
        with bpy.data.libraries.load(source(name), link=False) as (src, dst):
            dst.materials = list(src.materials)
        for n, m in enumerate(dst.materials):
            if m is None:
                continue
            if not wanted(name, m.name):
                bpy.data.materials.remove(m)
                continue
            org = m.name
            m.name, m.use_fake_user = f"cc_{name}_{n}", True
            for nd in m.node_tree.nodes:
                if nd.bl_idname == "ShaderNodeTexImage" and nd.image:
                    f = os.path.basename(nd.image.filepath.replace("\\", "/"))
                    nd.image.filepath = f"{os.path.dirname(source(name))}/textures/{f}" if name in HD else local(f"{paths.CC0_PH}/models/{name}/textures/{f}")
            if name in RECOLOUR and any(l.to_socket.name == "Base Color" for l in m.node_tree.links):      # some packs carry a stray viewport material
                RECOLOUR[name](m, NT(m.node_tree), org)


def _base(m):
    bs = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    return bs, next(l.from_socket for l in m.node_tree.links if l.to_node == bs and l.to_socket.name == "Base Color")


def _bergere(m, k, org):
    """Scanned armchair: grey cloth becomes old gold tapestry, black frame becomes rosewood."""
    bs, c = _base(m)
    lum = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
    wood = k.step(lum, .115, .060)
    p = k.obj()
    fh = k.img(tex("home_fabric_h", True), k.map(p, 2.6), True)
    tap = k.mix(.12, k.img(tex("home_fabric"), k.map(p, 2.6), True), (.30, .215, .105))      # the same brocade as his own chair
    cloth = k.tint(k.tint(tap, k.mix(grey(k, c, .10, .42), (.42, .42, .42), (1.45, 1.45, 1.45))), (.92, .74, .56))
    ros = k.mix(grey(k, c, .004, .075), (.026, .0075, .0044), (.190, .060, .030))
    k.set(bs.inputs["Base Color"], k.mix(wood, cloth, ros))
    k.set(bs.inputs["Roughness"], k.lerp(wood, k.lerp(k.step(fh, .3, .6), .90, .54), .27))
    old_n = bs.inputs["Normal"].links[0].from_socket if bs.inputs["Normal"].is_linked else None
    k.set(bs.inputs["Normal"], k.bump(fh, k.lerp(wood, .9, .0), .0022, old_n))
    k.set(bs.inputs["Coat Weight"], k.mul(wood, .5)); k.set(bs.inputs["Coat Roughness"], .15)


def _celadon(m, k, org):
    """Scanned tea set under a crackled celadon glaze; the painted sprigs ghost through."""
    bs, c = _base(m)
    p = k.obj()
    ed = k.voro(p, 48, feature="DISTANCE_TO_EDGE")
    g = k.tint(k.mix(k.noise(p, 26, 4), (.38, .56, .46), (.58, .76, .66)), k.mix(.5, (1, 1, 1), c))
    g = k.mix(k.mul(k.step(ed, .030, .004), .55), g, (.16, .19, .11))
    k.set(bs.inputs["Base Color"], g)
    k.set(bs.inputs["Roughness"], .16); k.set(bs.inputs["Coat Weight"], 1.0); k.set(bs.inputs["Coat Roughness"], .045)


def _lamp(m, k, org):
    if org.endswith("_glass"):                                # the ribbed glass, lit from inside
        bs, _ = _base(m)
        k.set(bs.inputs["Emission Color"], (1, .44, .13, 1)); k.set(bs.inputs["Emission Strength"], .85)


def _book(m, k, org):
    """The scanned volumes rebound for the flat: faded cloth boards and a gilt rule or two; the pack's modern jackets show only as wear, never as letters."""
    bs, c = _base(m)
    p, uv = k.obj(), k.uv()
    n = int("".join(q for q in org if q.isdigit())[-2:])
    tone = ((.150, .078, .036), (.165, .094, .044), (.034, .040, .050), (.110, .034, .024), (.060, .050, .034))[(n * 7) % 5]
    paper = k.step(k.n("ShaderNodeRGBToBW", {0: c}).outputs[0], .55, .75)      # page blocks and end papers stay paper
    sat = k.n("ShaderNodeSeparateColor", {0: c}, mode="HSV").outputs[1]
    paper = k.mul(paper, k.step(sat, .22, .08))
    cl = k.tint(tone, k.mix(k.noise(p, 38, 6, .7), (.55, .54, .52), (1.45, 1.42, 1.36)))
    we = k.img(gr("rough_linen"), k.map(uv, 9.0), False)
    k.set(bs.inputs["Base Color"], k.mix(k.mul(k.step(paper, .30, .62), .94), k.tint(cl, k.mix(we, (.62, .62, .62), (1.36, 1.36, 1.36))), (.50, .405, .255)))
    k.set(bs.inputs["Roughness"], .78)


RECOLOUR = {"decorative_book_set_01": _book, "ArmChair_01": _bergere, "tea_set_01": _celadon, "industrial_wall_lamp": _lamp}


SPARE = """cc_ArmChair_01_0 corridor_dado door_green_p hall_wall shade_corridor shoe_grey shoe_tan
amber bag_plastic basket_yellow blind_glow bowl_chrome brick cab_collar cap_cloth cc_antique_ceramic_vase_01_0 cc_brass_pan_01_0 cc_ceramic_vase_01_0 cc_industrial_caged_sconce_0 cc_korean_public_payphone_01_1 cc_old_tyre_1
cc_plastic_crate_01_0 cc_plastic_monobloc_chair_01_1 cc_potted_plant_01_2 cc_tea_set_01_1 cc_throw_pillows_01_1 celadon crate_green crate_red droplet exhaust goods hall_floor kettle_tin lamp_black led_amber
letter_teahouse letter_white_side lip scooter_red sg_medicine sg_ngaap sg_no408 sg_teahouse skin smock spray steam tail_red water_sheet
wood_floor""".split()


def build_driver_mats():
    """Hero materials of the taxi driver: washed dark tobacco work shirt, ribbed vest, horn buttons, SSS head/hands skin, dry hair curves & wet cornea eyes."""
    from . import heads
    bw = lambda k, c: k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
    suit = "male_casualsuit01"

    m, k = new("cab_driver_shirt")
    p, uv = k.obj(), k.uv()
    v = k.map(uv, 7.6, (0, 0, 0), (0, 0, .03))                # the scan is 25.4 cm wide, the pattern pieces 1.9 to 2.1 m to the unit
    weave, wh = lv(k, gr("denim_fabric_06"), v, 74, 162, False), k.img(hd("denim_fabric_06"), v)
    slub = lv(k, gr("rough_linen"), k.map(uv, 5.2, (.3, .1, 0)), 60, 190, False)
    own = k.step(bw(k, k.img(garment(suit, "diffuse"), uv)), .040, .084)      # the scanned shirt's own wear, read as light and dark on our dye
    ao = bw(k, k.img(garment(suit, "ao"), uv))                # baked shade in the crook of the elbow, under the arm and the collar
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    worn, deep = k.step(pt, .508, .570), k.step(pt, .494, .435)      # the crowns of the folds, the seams and the edges rub pale; the valleys keep their dye
    fade, sweat = k.noise(p, 7, 7, .66), k.step(k.noise(p, 4.2, 4, .6), .42, .66)
    c = k.mix(k.pow(weave, 1.15), (.0270, .0205, .0145), (.1180, .0920, .0640))
    c = k.tint(c, k.mix(slub, (.80, .80, .80), (1.15, 1.15, 1.15)))
    c = k.tint(c, k.mix(own, (.62, .61, .60), (1.20, 1.20, 1.19)))
    c = k.tint(c, k.mix(k.step(fade, .34, .70), (.86, .855, .85), (1.10, 1.095, 1.08)))
    c = k.mix(k.mul(worn, .28), c, k.mix(weave, (.0620, .0505, .0370), (.1720, .1430, .1060)))
    c = k.mix(k.mul(deep, .62), c, (.0125, .0098, .0074))
    c = k.tint(c, k.mix(k.step(ao, .42, .97), (.42, .39, .37), (1, 1, 1)))
    lint = k.step(k.noise(k.map(uv, (60, 420, 1), (0, 0, 0), (0, 0, .7)), 1.0, 3), .738, .765)
    c = k.mix(k.mul(lint, .22), c, (.155, .145, .125))
    gn = k.nmap(k.img(garment(suit, "normal"), uv), 1.15)
    crumple = k.add(k.mul(k.noise(k.map(uv, (1, 1.5, 1)), 34, 6, .62, .8), 1.0), k.mul(k.noise(uv, 95, 4, .6, .5), .45))
    n = k.bump(k.add(k.mul(wh, .85), k.mul(slub, .35)), .85, .0011, k.bump(crumple, .55, .0034, gn))
    r = k.lerp(worn, k.lerp(weave, .94, .80), .70)
    r = k.lerp(k.mul(k.step(ao, .95, .60), .5), r, .97)
    s = bsdf(k, c, k.sub(r, k.mul(sweat, .05)), 0, n, ior=1.46, spec=.36, sheen=k.lerp(worn, .19, .27))
    k.set(s.inputs["Sheen Roughness"], .42); k.set(s.inputs["Sheen Tint"], (.92, .80, .66))
    out(k, s)

    m, k = new("cab_driver_collar")
    p, uv = k.obj(), k.uv()
    x, y, _ = k.xyz(uv)
    band = k.step(y, .44, .46)
    rib = k.add(.5, k.mul(k.m("SINE", k.mul(x, 2 * 3.14159265 / .0026)), .5))
    knit = lv(k, gr("cotton_jersey"), k.map(uv, 4.6), 60, 190, False)
    c = k.mix(knit, (.074, .074, .073), (.150, .149, .145))
    c = k.tint(c, k.mix(k.mul(band, k.sub(1.0, rib)), (1, 1, 1), (.52, .52, .53)))
    c = k.tint(c, k.mix(k.noise(p, 9, 5, .62), (.76, .75, .73), (1.16, 1.15, 1.12)))
    n = k.bump(k.add(k.mul(k.img(gr("cotton_jersey"), k.map(uv, 4.6)), .8), k.add(k.mul(k.mul(band, rib), 1.1), k.mul(k.noise(p, 60, 4), .5))), .9, .0012)
    out(k, bsdf(k, c, .90, 0, n, spec=.32, sheen=.18))

    m, k = new("cab_driver_btn")
    p = k.obj()
    c = k.mix(k.step(k.noise(k.map(p, (1, 1, .3)), 210, 4, .6, 1.2), .36, .64), (.0120, .0075, .0045), (.0720, .0450, .0250))
    out(k, bsdf(k, c, .44, 0, k.bump(k.noise(p, 900, 2), .2, .0002), ior=1.52, coat=.12, coat_r=.22))

    m, k = new("cab_driver_skin")
    p, uv = k.obj(), k.uv()
    c = k.img(image(heads.hand_skin()), uv)
    lum = bw(k, c)
    fu, fv, _ = k.xyz(uv)
    face = k.step(fu, 1.60, 1.61); ay = k.m("ABSOLUTE", k.sub(fv, .4815))
    tz = k.mul(k.mul(k.step(ay, .050, .018), k.step(fu, 1.760, 1.785)), k.step(fu, 1.885, 1.872))
    tz = k.m("MAXIMUM", tz, k.mul(k.mul(k.step(k.m("ABSOLUTE", k.sub(ay, .066)), .026, .006), k.step(k.m("ABSOLUTE", k.sub(fu, 1.848)), .020, .006)), .8))
    c = k.tint(k.tint(c, k.mix(k.noise(p, 9, 4), (.572, .567, .562), (.744, .747, .749))), (.90, .955, 1.03))
    c = k.tint(c, k.mix(k.step(k.noise(p, 38, 5, .66), .40, .68), (.90, .88, .87), (1.06, 1.05, 1.03)))
    c = k.mix(k.step(k.noise(p, 120, 3, .6), .70, .78, 0, .35), c, k.tint(c, (.62, .54, .50)))
    pt = k.n("ShaderNodeNewGeometry").outputs["Pointiness"]
    hand = k.sub(1.0, face)
    knob, dip = k.mul(k.step(pt, .520, .600), hand), k.mul(k.step(pt, .485, .400), hand)
    c = k.tint(c, k.mix(knob, (1, 1, 1), (1.05, .93, .88))); c = k.tint(c, k.mix(dip, (1, 1, 1), (.66, .54, .49)))
    oil = k.step(k.noise(p, 26, 5, .65), .40, .64)
    pore = k.step(k.voro(p, 760), .40, .06)
    grain = k.add(k.mul(k.noise(p, 520, 3, .6), .34), k.mul(k.noise(p, 190, 4, .6), .26))
    rel = k.sub(k.add(k.mul(lum, k.lerp(face, 7.0, 3.4)), grain), k.mul(pore, .20))
    n = k.bump(rel, .80, k.lerp(face, .00035, .0005))
    rough = k.lerp(face, k.lerp(knob, k.lerp(oil, .70, .58), .56), k.lerp(tz, k.lerp(oil, .66, .56), k.lerp(oil, .56, .48)))
    coat = k.lerp(face, k.lerp(oil, .02, .05), k.lerp(tz, k.lerp(oil, .03, .05), .09))
    s = bsdf(k, k.mix(k.mul(pore, .10), c, k.tint(c, (.78, .70, .65))), rough, 0, n, coat=coat, coat_r=.45, ior=1.42, sss=.14)
    s.subsurface_method = "RANDOM_WALK_SKIN"
    k.set(s.inputs["Subsurface Radius"], (1.0, .32, .14)); k.set(s.inputs["Subsurface Scale"], .0052); k.set(s.inputs["Subsurface Anisotropy"], .8)
    out(k, s)

    m, k = new("cab_driver_hair")
    p, info = k.obj(), k.n("ShaderNodeHairInfo")
    r1 = info.outputs["Random"]; r2, r3 = (k.m("FRACT", k.mul(r1, q)) for q in (37.7, 113.1))
    c = k.mix(k.mul(k.step(r3, .962, .970), .75), k.mix(r1, (.0030, .0021, .0016), (.0190, .0125, .0086)), (.110, .104, .096))
    strand = k.n("ShaderNodeBsdfHairPrincipled", {"Color": c, "Roughness": k.lerp(r2, .37, .47), "Radial Roughness": .50, "Coat": 0.0, "IOR": 1.40, "Random Roughness": .15})
    soot = bsdf(k, k.mix(k.noise(k.map(p, (1, 1, .3)), 420, 3, .6), (.0035, .0027, .0021), (.0120, .0088, .0066)), .92, 0, None, spec=.04)
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(info.outputs["Is Strand"], .36), 1: soot, 2: strand}))

    m, k = new("cab_driver_eye")
    x, y, _ = k.xyz(k.uv()); x, y = (k.mul(k.sub(q, .5), 32.0) for q in (x, y))
    r = k.m("SQRT", k.add(k.mul(x, x), k.mul(y, y))); a = k.m("ARCTAN2", y, x)
    fib = k.noise(k.comb(k.mul(a, 7.0), k.mul(r, .55), 0.0), 2.2, 4, .65)
    iris = k.mix(fib, (.0150, .0070, .0036), (.0620, .0290, .0130)); iris = k.tint(iris, k.mix(k.step(r, 2.4, 4.0), (1.25, 1.15, 1.0), (.90, .90, .90)))
    iris = k.mix(k.step(r, 4.5, 5.7), iris, (.0090, .0060, .0045)); iris = k.mix(k.step(r, 2.25, 1.95), iris, (.0012, .0011, .0010))
    vein = k.mul(k.step(k.m("ABSOLUTE", k.sub(k.noise(k.comb(x, y, 0.0), .42, 5, .62, 1.2), .5)), .030, .004), k.step(r, 7.0, 11.0))
    white = k.mix(k.step(r, 6.5, 13.0), (.440, .400, .355), (.330, .225, .185)); white = k.mix(k.mul(vein, .45), white, (.260, .070, .050))
    out(k, bsdf(k, k.mix(k.step(r, 5.6, 6.1), iris, white), .38, 0, None, coat=1.0, coat_r=.02))


def build_all():
    for f in (build_models, build_interior, build_ground, build_arch, build_lights_mats, build_signs, build_vehicles, build_props, build_people, build_driver_mats, build_atmos):
        f()
    for n in SPARE:                                           # shaders no module wears any more: a name that comes back into use fails loudly in M()
        m = bpy.data.materials.get(n)
        if m is not None:
            bpy.data.materials.remove(m)


_linked = {}


def printed(name, uv=None):
    """Material and UVs of a printed card: uv in 0..1 of the card itself, nested any way the mesh kernel takes it."""
    from .signs_data import card
    u0, v0, u1, v1 = card(name)
    put = lambda q: (u0 + (u1 - u0) * q[0], v0 + (v1 - v0) * q[1]) if not hasattr(q[0], "__len__") else [put(p) for p in q]
    return M("sg_cards"), put(uv if uv is not None else [(0, 0), (1, 0), (1, 1), (0, 1)])


def M(name):
    """Fetch a material inside a module build (linked from the library)."""
    if name not in _linked:
        if name in bpy.data.materials and bpy.data.materials[name].library is None:
            _linked[name] = bpy.data.materials[name]
        else:
            raise KeyError("material not in library: " + name)
    return _linked[name]


def link_library(path):
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.materials = list(src.materials)
    for m in dst.materials:
        _linked[m.name] = m
