"""Material library: every material in the film is defined here once, written
to publish/lib_materials.blend, and linked by the geometry modules.

House rules: no ShaderNodeAmbientOcclusion, no drivers, no light-path tricks.
Wetness is physical: dark, low-roughness films over rough substrates.
"""
import bpy, os
from . import paths, world as W
from .signs_data import SIGNS
from .vendor import local
from .nt import NT

_img = {}


def image(path, data=False):
    path = local(path)
    if path in _img:
        return _img[path]
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    if os.path.basename(path).startswith("sign_") and not data:
        im.alpha_mode = "STRAIGHT"
    _img[path] = im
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


def out(k, surf=None, vol=None):
    o = k.n("ShaderNodeOutputMaterial")
    if surf is not None:
        k.set(o.inputs["Surface"], surf)
    if vol is not None:
        k.set(o.inputs["Volume"], vol)


def bsdf(k, color, rough=0.5, metal=0.0, normal=None, ior=1.45, coat=0.0, coat_r=0.05, emit=None, estr=0.0,
         alpha=None, trans=None, sheen=0.0, coat_n=None, sss=None, coat_ior=None):
    i = {"Base Color": color, "Roughness": rough, "Metallic": metal, "IOR": ior, "Coat Weight": coat, "Coat Roughness": coat_r,
         "Sheen Weight": sheen}
    if normal is not None: i["Normal"] = normal
    if coat_n is not None: i["Coat Normal"] = coat_n
    if coat_ior is not None: i["Coat IOR"] = coat_ior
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


def rust(name, tone=(.17, .065, .03), dark=(.035, .022, .018), amount=.5, wet=.25):
    m, k = new(name)
    p = k.obj()
    a = k.step(k.noise(p, 7, 6, .65), .5 - amount * .4, .78 - amount * .3)
    f = k.noise(p, 60, 4)
    sc = k.img(ph("Rust009", "Diffuse"), k.map(p, 1.6), True)
    c = k.mix(a, dark, k.mix(.55, k.mix(f, tone, tuple(x * .45 for x in tone)), k.tint(sc, tuple(min(1, x * 3.2) for x in tone))))
    r = k.lerp(a, .32, k.lerp(wet, .85, .42))
    out(k, bsdf(k, c, r, k.lerp(a, .55, .0), k.bump(k.add(k.mul(k.noise(p, 45, 5, .7), .5), k.img(ph("Rust009", "Displacement"), k.map(p, 1.6), True)), .7, .005)))
    return m


def paint_chip(name, color, under=(.30, .24, .17), rustc=(.13, .05, .025), chips=.55, rough=.42, scale=5.0, z_wear=0.0):
    """Layered peeling enamel over primer over rust/timber with lifted edges."""
    m, k = new(name)
    p = k.obj()
    n1 = k.noise(p, scale, 7, .66, .35)
    n2 = k.noise(k.map(p, 1, (3, 1, 7)), scale * 2.6, 6, .6)
    t = k.add(k.mul(n1, .65), k.mul(n2, .35))
    if z_wear:
        t = k.add(t, k.mul(k.step(k.xyz(p)[2], .9, .0), z_wear))
    a = k.step(t, chips, chips + .015)
    b = k.step(t, chips + .045, chips + .07)
    lum = k.noise(p, 2.2, 5, .6)
    pc = k.mix(lum, tuple(x * .55 for x in color), tuple(min(1, x * 1.35) for x in color))
    c = k.mix(b, k.mix(a, pc, under), rustc)
    h = k.add(k.mul(k.sub(1.0, a), 1.0), k.mul(k.noise(p, 70, 4), .18))
    out(k, bsdf(k, c, k.lerp(a, rough, .78), 0, k.bump(h, .9, .0025)))
    return m


def emit(name, color, strength, tex_name=None, falloff=False):
    m, k = new(name)
    c = k.img(tex(tex_name), k.uv()) if tex_name else color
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
    old = s in CANYON or s == "menu"
    drip = k.mul(k.step(k.noise(k.map(p, (16, 1.1, 1)), 1.0, 5, .62), .56, .74), k.step(k.noise(p, 1.6, 3), .38, .60))      # rust runs off the frame
    c = k.mix(k.mul(drip, .72), c, k.tint(c, (.40, .20, .075)))
    c = k.mix(k.mul(k.step(k.noise(p, 3.2, 6, .66), .50, .80), .45), c, k.tint(c, (.70, .55, .32)))
    lamp = 1.0
    if old:                                                   # tin box: rust curtain off the top rail, soot in the corners, tired tubes
        run = k.mul(k.step(k.noise(k.map(p, (34, .8, 1)), 1.0, 6, .66), .47, .66), k.step(k.add(v, k.mul(k.noise(k.map(p, (22, .3, 1)), 1.0, 3), .75)), .92, 1.30))
        c = k.mix(k.mul(run, .85), c, (.125, .048, .013))
        eu, ev = k.m("MINIMUM", u, k.sub(1.0, u)), k.m("MINIMUM", v, k.sub(1.0, v))
        edge = k.step(k.add(k.m("MINIMUM", k.mul(eu, 1.6), ev), k.mul(k.noise(p, 9, 6, .7), .10)), .150, .045)
        c = k.mix(k.mul(edge, .78), c, k.tint(c, (.19, .115, .055)))
        mould = k.step(k.noise(p, 15, 7, .72), .57, .70)
        c = k.mix(k.mul(mould, .42), c, k.tint(c, (.34, .24, .13)))
        x, y, _ = k.xyz(p)
        long_ = x if s in ("wingon_v", "bank_v", "siumei_v") else y
        tube = k.m("ABSOLUTE", k.sub(k.m("FRACT", k.add(k.mul(long_, 2.9), .5)), .5))      # the bright bar of each tube behind the acrylic
        lamp = k.mul(k.lerp(k.step(tube, .42, .02), .62, 1.30), k.lerp(k.step(k.noise(p, .85, 2), .38, .60), .48, 1.18))
        lamp = k.mul(lamp, k.lerp(k.step(k.m("MINIMUM", eu, ev), .0, .16), .50, 1.0))
    e = k.tint(c, tint)
    g = k.n("ShaderNodeEmission", {"Color": e, "Strength": k.mul(lamp, strength) if old else strength})
    b = bsdf(k, k.tint(c, (.55, .55, .55)), .30, 0, None, coat=1.0, coat_r=.06, coat_n=k.bump(k.add(k.step(k.voro(p, 70), .30, .08), k.noise(p, 24, 3)), .5, .0014))
    out(k, k.n("ShaderNodeAddShader", {0: g, 1: b}))
    return m


def sign_board(name, s, glow=0.0, gc=(1, .03, .02)):
    """Corroded enamel board behind neon: strokes are lit by their own tubes
    (alpha = stroke map), the dark steel field only by the street."""
    m, k = new(name)
    im = tex("sign_" + s)
    im.alpha_mode = "CHANNEL_PACKED"                          # alpha carries the stroke map, colour must survive where it is 0
    c, stroke = k.img(im, k.uv(), alpha=True)
    p = k.obj()
    cor = k.step(k.noise(p, 6, 6, .66), .46, .72)
    lum = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
    field = k.mix(k.mul(cor, .7), k.tint(c, (.55, .55, .55)), (.030, .014, .010))
    b = bsdf(k, k.mix(k.step(lum, .22, .40), field, c), k.lerp(cor, .16, .55), 0, k.bump(k.add(k.noise(p, 60, 3), k.mul(cor, .8)), .4, .002))
    text = k.step(lum, .22, .40)
    e = k.n("ShaderNodeEmission", {"Color": k.mix(text, gc, k.tint(c, (1, .82, .60))), "Strength": k.add(k.mul(k.mul(stroke, k.sub(1.0, text)), glow), k.mul(text, 1.9))})
    out(k, k.n("ShaderNodeAddShader", {0: b, 1: e}))
    return m


def decal(name, s, rough=.35, estr=0.0, tint=(1, 1, 1), metal=0.0, has_alpha=True):
    m, k = new(name)
    c, a = k.img(tex("sign_" + s), k.uv(), alpha=True, ext="CLIP")
    out(k, bsdf(k, k.tint(c, tint), rough, metal, None, emit=c if estr else None, estr=estr, alpha=a if has_alpha else None))
    return m


def door_paint(name, color, xs, zs, chips=.60):
    """Bottle-green enamel on the scanned rusty-paint sheet. It lets go first along arrises,
    rails and the kick zone (distance to the joinery lines xs/zs), not in mid panel."""
    m, k = new(name)
    p = k.obj()
    x, y, z = k.xyz(p)
    d = None
    for v, ls in ((x, xs), (z, zs)):
        for q in ls:
            e = k.m("ABSOLUTE", k.sub(v, q))
            d = e if d is None else k.m("MINIMUM", d, e)
    v = k.map(p, .9, (.13, .4, .27))
    sc, sh = k.img(ph("green_metal_rust", "Diffuse"), v, True), k.img(ph("green_metal_rust", "Displacement"), v, True)
    rs = grey(k, k.tint(sc, (1.0, .25, 0)), .10, .22)            # its rust runs, separated from the green
    n1, n2 = k.noise(p, 7.5, 7, .68, .35), k.noise(k.map(p, 1, (3, 1, 7)), 31, 5, .65)
    t = k.add(k.add(k.mul(n1, .60), k.mul(n2, .40)), k.mul(k.step(d, .055, .0), k.lerp(k.step(k.noise(p, 2.1, 4, .6), .40, .62), .015, .150)))      # worn where hands and boots go, sound elsewhere
    t = k.add(t, k.mul(k.step(z, .34, .0), .055))
    a = k.step(t, chips, chips + .012)
    b = k.step(t, chips + .048, chips + .066)
    lum = k.noise(p, 2.6, 6, .62)
    pc = k.tint(k.mix(lum, tuple(q * .55 for q in color), tuple(q * 1.45 for q in color)), k.mix(grey(k, sc, .02, .10), (.55, .55, .55), (1.3, 1.3, 1.3)))
    pc = k.mix(k.mul(rs, .55), pc, (.075, .034, .014))
    pc = k.mix(k.mul(k.step(d, .020, .0), .45), pc, tuple(q * .28 for q in color))      # dirt packed in the mouldings
    un = k.mix(k.noise(p, 40, 4), (.27, .205, .125), (.125, .080, .042))
    c = k.mix(b, k.mix(a, pc, un), k.mix(k.noise(p, 55, 3), (.085, .036, .016), (.040, .020, .011)))
    h = k.add(k.add(k.sub(1.0, a), k.mul(sh, .35)), k.mul(k.noise(p, 85, 4), .16))
    out(k, bsdf(k, c, k.lerp(a, k.lerp(lum, .26, .46), .80), 0, k.bump(h, .9, .0022), coat=k.mul(k.sub(1.0, a), .25), coat_r=.14))
    return m


def poncho(name, color, clear=.25, transl=.35):
    """Thin wet PVC sheet: see-through where it hangs free, sharp vertical fold glints,
    water runs the full length. The clothes underneath are real geometry."""
    m, k = new(name)
    p = k.obj()
    w = k.noise(p, 5, 3, .5, .7)
    ridge = lambda v, sc, d=2: k.sub(1.0, k.mul(k.m("ABSOLUTE", k.sub(k.noise(v, sc, d, .5, .9), .5)), 2.0))
    fold = k.pow(ridge(k.map(p, (1, 1, .16)), 6.5), 6)
    crease = k.pow(ridge(k.map(p, (1, 1, .60)), 17), 9)       # sharp vinyl creases catch the neon
    crumple = k.pow(ridge(k.map(p, (1, 1, .85), (3, 5, 1)), 41), 7)
    crinkle = k.bump(k.add(k.add(k.mul(fold, .55), k.mul(crease, .34)), k.mul(crumple, .13)), 1.0, .0085)
    beads = k.mul(k.step(k.voro(p, 105), .36, .14), k.step(k.noise(p, 8, 3), .36, .56))
    runs = k.step(k.voro(k.map(p, (1, 1, .10)), 46), .30, .10)
    wetn = k.bump(k.m("MAXIMUM", beads, runs), .70, .0013, crinkle)
    c = k.mix(w, tuple(x * .70 for x in color), tuple(min(1, x * 1.25) for x in color))
    c = k.mix(k.mul(crease, .30), c, tuple(min(1, x * 2.1 + .02) for x in color))
    b = bsdf(k, c, k.lerp(w, .16, .30), 0, crinkle, ior=1.54, coat=1.0, coat_r=.045, coat_n=wetn, coat_ior=1.62)
    t = k.n("ShaderNodeBsdfTranslucent", {"Color": tuple(min(1, x * 1.5) for x in color) + (1,), "Normal": crinkle})
    s = k.n("ShaderNodeMixShader", {0: transl, 1: b, 2: t})
    tr = k.n("ShaderNodeBsdfTransparent", {"Color": tuple(.55 + .42 * min(1, x * 2.2) for x in color) + (1,)})
    fr = k.n("ShaderNodeFresnel", {"IOR": 1.5, "Normal": crinkle}).outputs[0]
    see = k.mul(k.m("MAXIMUM", k.sub(1.0, k.mul(fr, 3.0)), 0.0), k.mul(k.sub(1.0, k.mul(fold, .7)), clear))
    out(k, k.n("ShaderNodeMixShader", {0: see, 1: s, 2: tr}))
    return m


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


RUT = .075                                                    # how much deeper that hollow sits


def build_ground():
    # ---- asphalt: near-black wet bitumen + aggregate under a thin rippled film ------
    m, k = new("asphalt")
    p = k.pos()
    x, y, z = k.xyz(p)
    v = k.map(p, .46)
    a4, a2 = k.img(ph("asphalt_04", "Diffuse"), v), k.img(ph("Asphalt033", "Diffuse"), k.map(p, .52, (.3, .7, 0)))
    h4, h2 = k.img(ph("asphalt_04", "Displacement"), v), k.img(ph("Asphalt033", "Displacement"), k.map(p, .52, (.3, .7, 0)))
    patch = k.step(k.xyz(k.voro(k.map(p, (.16, .34, 1)), 1.0, "Color"))[0], .60, .62)
    c = k.mix(patch, a4, k.tint(a2, (.62, .61, .60)))
    h = k.lerp(patch, h4, h2)
    hero = k.mul(k.step(y, 6.1, 5.0), k.mul(k.step(x, -3.2, -2.2), k.step(x, 2.6, 1.6)))      # kerbside pool the walker looks down into
    stone = k.xyz(k.voro(p, 150, "Color"))
    c = k.tint(c, k.mix(k.step(y, 5.1, 6.3), (.056, .053, .051), (.165, .155, .143)))      # crown of the road is worn pale
    chip = k.mix(hero, (.200, .188, .170), (.060, .056, .052))      # bright chippings in the carriageway, dark bitumen at the kerb
    c = k.mix(k.step(stone[0], .74, .92, 0, .62), c, chip)
    c = k.mix(k.step(k.xyz(k.voro(p, 62, "Color"))[1], .80, .95, 0, k.lerp(hero, .55, .15)), c, (.008, .0075, .007))
    grime = k.step(k.noise(p, 1.1, 7, .66), .38, .68)
    c = k.mix(k.mul(grime, .72), c, (.0055, .0050, .0046))
    wp = k.n("ShaderNodeVectorMath", {0: p, 1: k.n("ShaderNodeVectorMath", {0: k.noise(p, 2.4, 5, .6, color=True), "Scale": .55}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]
    ed = k.voro(wp, .62, feature="DISTANCE_TO_EDGE")
    crack = k.mul(k.step(ed, .012, .002), k.step(k.noise(p, .5, 2), .47, .56))
    # settlement crack along the gutter by the DSD drain, forking towards the kerb
    wob = k.add(k.mul(k.sub(k.noise(p, 3.6, 5, .62), .5), .42), k.mul(k.sub(k.noise(p, 17, 4, .6), .5), .05))
    f1 = k.step(k.m("ABSOLUTE", k.sub(y, k.add(4.55, wob))), .0070, .0015)
    f2 = k.step(k.m("ABSOLUTE", k.sub(k.sub(x, k.mul(k.sub(y, 4.45), .75)), k.add(-.30, k.mul(wob, .8)))), .0060, .0012)
    crack = k.m("MAXIMUM", crack, k.mul(k.m("MAXIMUM", f1, f2), k.mul(k.step(x, -.72, -.60), k.mul(k.step(x, 1.3, .9), k.step(y, 5.4, 4.9)))))
    c = k.mix(k.mul(crack, .9), c, (.002, .002, .002))
    # standing water: low-frequency basins plus both gutters, stone pokes through
    lo = k.add(k.mul(k.noise(p, .55, 4, .55, .4), .7), k.mul(k.noise(p, 2.6, 4, .6), .3))
    gut = k.m("MAXIMUM", k.step(y, 5.60, 4.45), k.step(y, 9.70, 10.50))
    lvl = k.sub(k.add(lo, k.mul(gut, .10)), k.mul(k.sub(h, .5), .11))
    rut = k.mul(k.mul(k.step(y, 5.35, 5.85), k.step(y, 8.3, 7.3)), k.mul(k.step(x, -7.5, -6.0), k.step(x, 4.2, 2.6)))      # wheel-worn hollow in front of the cafe holds water
    lvl = k.add(lvl, k.mul(rut, RUT))
    pud = k.step(lvl, .515, .555)
    c = k.mix(k.mul(pud, .35), c, (.0060, .0058, .0057))
    # raindrop rings: each cell re-fires on its own clock (keyed value, no driver)
    t = k.n("ShaderNodeValue", label="rain_clock")
    t.outputs[0].default_value = 0.0; t.outputs[0].keyframe_insert("default_value", frame=1)
    t.outputs[0].default_value = 2.4 * W.FRAMES / W.FPS; t.outputs[0].keyframe_insert("default_value", frame=W.FRAMES)
    rings = None
    for sc, off in ((4.6, 0.0), (7.4, .37)):
        q = k.map(p, sc, (off * 7, off * 3, 0))
        d, cc = k.voro(q, 1.0), k.xyz(k.voro(q, 1.0, "Color"))
        ph_ = k.m("FRACT", k.add(k.add(t.outputs[0], off), k.mul(cc[1], 7.0)))
        rr = k.mul(ph_, .40)
        wave = k.m("SINE", k.mul(k.sub(d, rr), 78.0))
        env = k.mul(k.step(k.m("ABSOLUTE", k.sub(d, rr)), .12, .0), k.mul(k.sub(1.0, k.mul(ph_, .7)), k.step(cc[0], .40, .46)))
        g = k.mul(wave, env)
        rings = g if rings is None else k.add(rings, g)
    swell, film = k.noise(p, 13, 2, .5, .8), k.noise(p, 31, 2, .5, .6)   # 7 / 3 cm wavelets
    # height in units of `dist` (1.0-2.4 mm): gentle +-3..9 degree facets, never a blur
    v31 = k.map(p, 1.35, (.2, .1, 0), (0, 0, .7))              # fine aggregate standing through the film: the road's wet sparkle
    h31, c31 = k.img(ph("Asphalt031", "Displacement"), v31), k.img(ph("Asphalt031", "Diffuse"), v31)
    c = k.tint(c, k.mix(grey(k, c31, .08, .42), (.50, .50, .50), (1.75, 1.72, 1.66)))
    grit = k.mul(k.add(k.mul(k.sub(h31, .5), 4.6), k.mul(k.step(stone[1], .55, .95), 1.7)), k.sub(1.0, k.mul(hero, .35)))
    skin = k.lerp(pud, k.add(k.add(k.mul(swell, 1.9), k.mul(film, 1.15)), k.add(k.mul(h, .42), grit)),
                  k.add(k.add(k.mul(swell, k.lerp(hero, 1.35, .80)), k.mul(film, k.lerp(hero, .42, .30))), k.mul(rings, k.lerp(hero, .35, .40))))
    cn = k.bump(k.sub(skin, k.mul(crack, 2.0)), 1.0, k.lerp(pud, .0011, .0008))
    base_n = k.bump(k.sub(k.add(k.mul(h, .75), k.mul(stone[1], .35)), k.mul(crack, .9)), 1.0, .0042, cn)
    dry = k.step(k.add(k.mul(k.noise(p, 46, 4, .66, .4), .72), k.mul(k.noise(p, 9, 3), .28)), .475, .525)   # proud stone islands: thinner film
    cw = k.lerp(pud, k.lerp(dry, .95, .84), 1.0)
    cr = k.lerp(pud, k.lerp(film, .070, .140), k.lerp(hero, k.lerp(film, .080, .125), .062))
    out(k, bsdf(k, c, k.lerp(pud, k.lerp(stone[2], .30, .55), .10), 0, base_n, ior=1.45, coat=cw, coat_r=cr, coat_n=cn, coat_ior=k.lerp(hero, 1.90, 1.42)))   # oily film over bitumen

    # ---- lane paint: worn thermoplastic ----------------------------------------
    for nm, col in (("lane_white", (.255, .240, .212)), ("lane_yellow", (.50, .31, .035))):
        m, k = new(nm)
        p = k.pos()
        w = k.add(k.mul(k.noise(p, 13, 7, .7), .7), k.mul(k.noise(p, 2.2, 4), .3))
        al = k.step(w, .565, .455)
        g = k.noise(p, 40, 4)
        s = bsdf(k, k.tint(k.mix(g, col, tuple(c * .4 for c in col)), (.8, .8, .8)), k.lerp(g, .12, .42), 0, k.bump(g, .6, .004), alpha=al)
        out(k, s)

    # ---- EcoPaver: exposed-aggregate concrete, wet, gum, oil ----------------------
    m, k = new("paver")
    p = k.pos()
    r = k.n("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    sp = k.xyz(k.voro(p, 430, "Color"))
    c = k.mix(k.step(sp[0], .50, .92), (.138, .114, .081), (.365, .300, .208))
    c = k.mix(k.step(sp[1], .82, .95, 0, .8), c, (.028, .024, .022))
    c = k.mix(k.step(sp[2], .93, .99, 0, .7), c, (.34, .27, .17))
    c = k.tint(c, k.mix(r, (.72, .66, .56), (1.62, 1.46, 1.18)))
    scan = grey(k, k.img(ph("Concrete034", "Diffuse"), k.map(p, 1.35, (0, 0, 0), (0, 0, .4))), .08, .42)      # scanned concrete breaks up the aggregate
    c = k.tint(c, k.mix(scan, (.62, .61, .60), (1.18, 1.16, 1.12)))
    vp, vb = k.map(p, .55, (.21, .33, 0), (0, 0, .11)), k.map(p, 1.6, (.4, .2, 0), (0, 0, .9))
    c = k.tint(c, k.mix(grey(k, k.img(ph("concrete_pavers_02", "Diffuse"), vp), .10, .34), (.48, .46, .43), (1.42, 1.38, 1.30)))
    grit = k.add(k.mul(k.img(ph("brick_pavement", "Displacement"), vb), .55), k.mul(k.img(ph("concrete_pavers_02", "Displacement"), k.map(p, 2.2, (.7, .1, 0), (0, 0, .5))), .55))
    spall = k.step(k.noise(p, 19, 6, .74), .655, .675)
    c = k.mix(k.mul(spall, .8), c, k.mix(sp[0], (.052, .045, .036), (.17, .15, .12)))
    dirt = k.step(k.noise(p, 1.7, 7, .66), .40, .68)
    c = k.mix(k.mul(dirt, .74), c, (.016, .013, .010))
    gd = k.voro(p, 3.3)
    gi = k.xyz(k.voro(p, 3.3, "Color"))[0]
    gum = k.mul(k.step(k.add(gd, k.mul(k.noise(p, 30, 2), .02)), k.add(.040, k.mul(gi, .035)), k.add(.028, k.mul(gi, .035))), k.step(gi, .45, .47))
    c = k.mix(k.mul(gum, .85), c, (.012, .011, .011))
    wet = k.step(k.add(k.mul(k.noise(p, .9, 4), .65), k.mul(k.noise(p, 7, 4), .35)), .38, .56)
    rough = k.lerp(wet, k.lerp(sp[0], .22, .46), k.lerp(sp[1], .055, .20))
    c = k.mix(k.mul(wet, .38), c, k.tint(c, (.35, .33, .31)))
    film = k.noise(p, 26, 4, .62, .5)
    hh = k.sub(k.add(k.lerp(wet, k.add(k.mul(sp[0], .55), k.mul(k.noise(p, 120, 3), .5)), k.add(k.mul(film, .55), k.mul(sp[0], .20))), k.mul(grit, .9)), k.mul(spall, .9))
    px, py, _ = k.xyz(p)
    near = k.m("EXPONENT", k.mul(-3.2, k.add(k.pow(k.mul(k.sub(px, -1.35), .9), 2), k.pow(k.mul(k.sub(py, 3.85), 1.6), 2))))      # low spot by the drain
    basin = k.add(k.add(k.mul(k.noise(p, .95, 4, .55, .5), .72), k.mul(k.noise(p, 5.5, 3), .28)), k.mul(near, .16))
    pud = k.step(basin, .492, .530)
    c = k.mix(k.mul(pud, .62), c, k.tint(c, (.30, .29, .28)))
    fine = k.sub(k.add(k.add(k.add(k.mul(film, 1.2), k.mul(k.noise(p, 90, 2, .5, .4), .9)), k.mul(sp[0], .55)), k.mul(grit, 1.2)), k.mul(spall, 1.1))
    calm = k.add(k.mul(k.noise(p, 9, 2, .5, .5), 1.2), k.mul(film, .28))
    cn = k.bump(k.lerp(pud, fine, calm), 1.0, k.lerp(pud, .0019, .0008))
    out(k, bsdf(k, c, k.add(rough, .14), 0, k.bump(hh, .75, k.lerp(pud, .0032, .0012), cn), ior=1.42, coat=k.lerp(pud, k.lerp(wet, .66, .90), 1.0),
                coat_r=k.lerp(pud, k.lerp(wet, .20, .125), k.lerp(film, .050, .085)), coat_n=cn))

    # sand/grout bed under the pavers
    m, k = new("paver_bed")
    p = k.pos()
    out(k, bsdf(k, k.mix(k.noise(p, 9, 5), (.012, .010, .009), (.045, .036, .028)), k.lerp(k.noise(p, 2, 3), .08, .5), 0, k.bump(k.noise(p, 50, 4), .6, .004)))

    # tactile blister tiles ---------------------------------------------------------
    m, k = new("tactile")
    p = k.pos()
    r = k.n("ShaderNodeAttribute", attribute_name="tone", attribute_type="INSTANCER").outputs["Fac"]
    n = k.noise(p, 5, 7, .68)
    c = k.mix(k.noise(p, 45, 4), (.300, .148, .012), (.470, .255, .026))
    c = k.mix(k.step(k.xyz(k.voro(p, 420, "Color"))[0], .80, .95, 0, .55), c, (.10, .07, .035))
    c = k.tint(c, k.mix(r, (.78, .74, .7), (1.15, 1.1, 1.0)))
    v = k.map(p, 1.1, (.2, .6, 0))
    scan = k.img(ph("concrete_pavers_02", "Displacement"), k.map(p, 2.4, (.1, .3, 0)))
    c = k.mix(k.step(n, .36, .62, 0, .84), c, (.034, .021, .010))
    c = k.mix(k.step(k.add(k.mul(k.noise(p, 60, 4, .7), .5), k.mul(scan, .5)), .52, .40, 0, .70), c, (.030, .019, .010))      # soot packed in the pores
    chip = k.step(k.add(k.noise(p, 21, 6, .7), k.mul(k.sub(.5, scan), .10)), .625, .645)
    c = k.mix(chip, c, k.mix(k.xyz(k.voro(p, 330, "Color"))[0], (.070, .060, .048), (.21, .185, .15)))
    tx, ty, _ = k.xyz(p)
    shine = k.step(k.add(k.noise(p, 2.2, 4, .6), k.mul(k.step(tx, -.75, -1.45), .16)), .50, .60)
    out(k, bsdf(k, c, k.lerp(k.step(k.noise(p, 3, 4), .38, .60), .48, .30), 0, k.bump(k.add(k.add(k.noise(p, 95, 4, .7), k.mul(chip, -1.2)), k.mul(k.noise(p, 30, 4, .6, .5), .9)), .8, .0030), coat=k.lerp(shine, .80, 1.0), coat_r=k.lerp(shine, .10, .045),
                coat_n=k.bump(k.add(k.mul(k.noise(p, 28, 3, .55, .5), 1.4), k.mul(k.noise(p, 95, 2, .5), k.lerp(shine, .9, .2))), 1.0, k.lerp(shine, .0019, .0011))))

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
        if haz:
            w = k.m("FRACT", k.mul(k.add(k.add(x, k.mul(y, -.95)), k.mul(z, .7)), 2.05))
            stripe = k.step(w, .49, .505)
            pc = k.mix(stripe, k.mix(g, (.27, .148, .014), (.40, .235, .030)), (.010, .010, .010))
            chip = k.step(t, .535, .55)
            pc = k.mix(k.step(k.noise(p, 12, 6, .7), .40, .68, 0, .72), pc, (.022, .016, .010))
            c = k.mix(chip, pc, cc)
            hh = k.add(k.mul(k.sub(1, chip), .8), k.mul(h, .7))
        else:
            c, hh = k.mix(k.step(g, .4, .7, 0, .7), cc, (.025, .02, .016)), h
        out(k, bsdf(k, c, k.lerp(k.step(k.noise(p, 2.1, 4), .38, .6), .5, .30), 0, k.bump(k.add(hh, k.mul(k.noise(p, 40, 4), .3)), .85, .005),
                    coat=k.lerp(k.step(k.noise(p, 2.1, 4), .38, .6), .66, .90), coat_r=k.lerp(k.noise(p, 11, 3), .04, .11),
                    coat_n=k.bump(k.add(k.add(k.mul(k.noise(p, 28, 3, .55, .5), 1.4), k.mul(k.noise(p, 95, 2, .5), .9)), k.mul(hh, .5)), 1.0, .0021)))

    # corroded cast iron -------------------------------------------------------------
    m, k = new("cast_iron")
    p = k.pos()
    a = k.step(k.noise(p, 9, 7, .7), .47, .68)
    c = k.mix(a, (.020, .018, .017), k.mix(k.noise(p, 60, 3), (.085, .036, .016), (.040, .020, .012)))
    gv = k.map(p, 2.6)
    c = k.mix(k.mul(k.step(k.noise(p, 5, 5, .7), .42, .60), .7), c, k.tint(k.img(ph("metal_grate_rusty", "Diffuse"), gv, True), (.26, .20, .17)))
    out(k, bsdf(k, c, k.lerp(a, .20, .50), k.lerp(a, .75, .05), k.bump(k.add(k.noise(p, 75, 6, .75), k.mul(k.img(ph("metal_grate_rusty", "Rough"), gv, True), .5)), .85, .0035), coat=.85, coat_r=k.lerp(k.noise(p, 9, 3), .04, .10),
                coat_n=k.bump(k.add(k.noise(p, 40, 4, .6, .5), k.mul(k.noise(p, 120, 2), .8)), 1.0, .0021)))
    m, k = new("pit")
    out(k, bsdf(k, (.004, .004, .004), .3))
    simple("leaf_y", (.42, .28, .03), .35, grime=.5, scale=30, wet=.3)
    simple("leaf_b", (.16, .055, .014), .35, grime=.5, scale=30, wet=.3)


def build_arch():
    pbr("render_a", "Concrete034", .30, (1.0, .80, .60), .85, .02, 1.0, .85, .35, (.045, .026, .015), val=.90, soot=.82)
    pbr("render_b", "chipped_concrete", .30, (1.0, .83, .64), .85, .02, 1.2, .80, .35, (.040, .024, .014), val=.90, soot=.82)
    pbr("render_c", "beige_wall_001", .30, (.86, .66, .47), .9, 0, 1.2, .95, .25, (.040, .024, .014), val=.72, soot=.82)
    pbr("render_dark", "brushed_concrete_04", .35, (.72, .56, .42), .8, .02, 1.0, .9, .3, (.022, .014, .009), val=.34)
    pbr("step_stone", "chipped_concrete", .55, (.62, .54, .44), .55, .12, 1.3, .55, .85, (.028, .018, .010), val=.62, film=.85)
    pbr("hall_wall", "beige_wall_001", .5, (1.0, .84, .50), .7, 0, .7, .30, 0, (.16, .085, .03), val=1.0)
    pbr("room_wall", "beige_wall_001", .5, (1.0, .84, .62), .9, 0, .6, .12, 0, (.18, .11, .05), val=.95)
    pbr("ceiling", "beige_wall_001", .4, (1.0, .88, .64), .9, 0, .5, .25, 0, (.2, .12, .05), val=.9)
    pbr("wood_floor", "old_wood_floor", .45, (.9, .72, .55), .7, 0, .8)
    pbr("wood_dark", "dark_wooden_planks", .7, (.8, .56, .4), .7, 0, .8)
    pbr("brick", "brick_wall_001", .62, (.80, .42, .30), .8, 0, 1.4, .35, .3)

    # celadon 2 cm mosaic with spalls down to brick ---------------------------------
    for nm, spots in (("mosaic", [(1.26, 1.92, .09), (-1.34, 1.36, .13), (-1.86, .80, .13), (-1.50, .58, .10), (.40, 3.42, .22), (-1.75, 3.35, .26), (3.9, 1.2, .30)]), ("mosaic_plain", [])):
        m, k = new(nm)
        p = k.obj()
        x, y, z = k.xyz(p)
        geoN = k.xyz(k.n("ShaderNodeTexCoord").outputs["Normal"])
        side = k.m("GREATER_THAN", k.m("ABSOLUTE", geoN[0]), .7)
        uvv = k.comb(k.lerp(side, x, y), z, 0)
        br = k.n("ShaderNodeTexBrick", {"Vector": uvv, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1.0,
                 "Mortar Size": .0011, "Mortar Smooth": .15, "Brick Width": .0225, "Row Height": .0225}, offset=0.0, squash=1.0)
        cell = k.n("ShaderNodeTexWhiteNoise", {"Vector": k.n("ShaderNodeVectorMath", {0: k.map(uvv, 1 / .0225)}, operation="FLOOR").outputs[0]}, noise_dimensions="3D").outputs
        rv, rc = cell[0], k.xyz(cell[1])
        tile = k.mix(rv, (.118, .175, .112), (.245, .305, .200))
        tile = k.mix(k.step(rc[1], .84, .86, 0, .9), tile, (.330, .355, .255))
        tile = k.mix(k.step(rc[2], .93, .95, 0, .85), tile, (.070, .098, .062))
        mort = br.outputs["Fac"]
        c = k.mix(mort, tile, (.115, .098, .072))
        lost = k.step(k.add(k.noise(p, 2.4, 6, .7), k.mul(rv, .16)), .735, .742)
        c = k.mix(lost, c, (.17, .145, .11))
        sv = k.map(p, (3.0, 3.0, .13))
        st = k.m("MAXIMUM", k.step(k.noise(sv, 2.2, 6, .62), .47, .74), k.mul(k.step(z, .95, .05), k.step(k.noise(p, 3, 5), .28, .55)))
        c = k.mix(k.mul(st, .74), c, (.026, .021, .012))
        damp = k.step(k.add(z, k.mul(k.noise(k.map(p, (1, 1, .45)), 3.4, 7, .68), -1.05)), .02, -.34)      # rising damp and algae above the pavement
        c = k.mix(k.mul(damp, .88), c, k.mix(k.noise(p, 14, 4), (.010, .013, .007), (.032, .034, .018)))
        c = k.mix(k.mul(k.step(k.noise(p, .8, 4), .45, .7), .45), c, k.tint(c, (.75, .62, .40)))
        ht = k.m("SUBTRACT", k.sub(1.0, k.mul(mort, .9)), k.mul(lost, .9))
        rough = k.lerp(k.m("MAXIMUM", mort, lost), k.lerp(rc[0], .08, .30), .75)
        if spots:
            wob = k.add(k.mul(k.noise(p, 7, 5, .65), .30), k.mul(rv, .035))
            f = None
            for sx, sz, sr in spots:
                dd = k.m("SQRT", k.add(k.pow(k.sub(x, sx), 2), k.pow(k.mul(k.sub(z, sz), 1.15), 2)))
                q = k.step(k.add(dd, k.sub(wob, .16)), sr + .010, sr)
                f = q if f is None else k.m("MAXIMUM", f, q)
            bv = k.comb(x, z, 0)
            bk = k.n("ShaderNodeTexBrick", {"Vector": bv, "Color1": (.120, .050, .034, 1), "Color2": (.265, .108, .064, 1), "Mortar": (.200, .172, .135, 1), "Scale": 1.0,
                     "Mortar Size": .006, "Mortar Smooth": .4, "Bias": 0, "Brick Width": .215, "Row Height": .072})
            bc = k.mix(k.step(k.noise(p, 11, 6, .7), .42, .72, 0, .55), bk.outputs[0], (.060, .042, .030))
            c = k.mix(f, c, bc)
            rough = k.lerp(f, rough, .72)
            ht = k.lerp(f, k.add(ht, 1.2), k.sub(k.mul(k.noise(p, 40, 5), 1.3), k.mul(bk.outputs["Fac"], 1.1)))
        out(k, bsdf(k, c, rough, 0, k.bump(ht, .9, .0016)))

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
    door_paint("door_green", (.0150, .050, .031), (0, .125, .891, 1.016), (0, .24, .92, 1.16, 2.10, 2.26))
    door_paint("door_green_b", (.0150, .050, .031), (0, .055, .340, .395), (0, .20, .88, 1.08, 2.17, 2.29))
    paint_chip("frame_green", (.0150, .048, .031), (.20, .14, .08), (.10, .04, .02), chips=.615, scale=5.5)
    paint_chip("rail_black", (.012, .012, .012), (.14, .052, .022), (.20, .080, .03), .60, .22, 9)
    paint_chip("pipe_cream", (.33, .27, .185), (.15, .062, .025), (.10, .038, .016), .565, .45, 6)
    paint_chip("pipe_grey", (.16, .14, .115), (.13, .055, .024), (.09, .035, .015), .55, .45, 6)
    paint_chip("metal_box", (.20, .165, .115), (.12, .06, .03), (.09, .036, .016), .595, .34, 7)
    paint_chip("mail_brown", (.105, .078, .048), (.17, .10, .05), (.07, .03, .015), .60, .34, 7)
    paint_chip("window_frame", (.19, .155, .11), (.12, .055, .03), (.07, .03, .015), .56, .45, 9)
    paint_chip("shutter", (.13, .11, .09), (.12, .055, .03), (.07, .03, .015), .57, .45, 5)
    paint_chip("rail_yellow", (.52, .30, .018), (.10, .045, .02), (.05, .022, .012), .565, .25, 8)
    paint_chip("rail_blk2", (.010, .010, .010), (.12, .05, .02), (.09, .04, .02), .585, .25, 8)
    simple("bronze_dark", (.075, .046, .022), .42, .85, .5, 18, .4)
    m, k = new("spall_edge")
    p = k.obj()
    c = k.mix(k.noise(p, 26, 5, .7), (.090, .074, .055), (.27, .235, .185))
    c = k.mix(k.step(k.noise(p, 9, 6, .7), .45, .68, 0, .75), c, (.050, .044, .034))
    out(k, bsdf(k, c, .8, 0, k.bump(k.add(k.noise(p, 90, 5, .7), k.mul(k.voro(p, 160), .8)), 1.0, .005)))
    m, k = new("brick_solid")
    p = k.obj()
    x, y, z = k.xyz(p)
    tone = k.xyz(k.voro(k.map(p, (4.6, .01, 13.8)), 1.0, "Color", rand=.6))[0]
    bw = k.map(k.uv(), 1.05, (.13, .28, 0))
    c = k.tint(k.mix(tone, (.150, .050, .031), (.330, .118, .066)), k.mix(grey(k, k.img(ph("brick_wall_04", "Diffuse"), bw), .05, .36), (.48, .44, .42), (1.40, 1.30, 1.22)))
    c = k.mix(k.step(k.noise(p, 12, 6, .7), .45, .72, 0, .7), c, (.060, .045, .034))
    c = k.mix(k.step(k.noise(p, 30, 5, .7), .60, .70, 0, .6), c, (.22, .19, .15))
    out(k, bsdf(k, c, k.lerp(k.noise(p, 7, 3), .40, .85), 0, k.bump(k.add(k.noise(p, 65, 6, .72), k.mul(k.img(ph("brick_wall_04", "Displacement"), bw), .8)), 1.0, .005)))
    simple("brass", (.52, .34, .12), .32, 1.0, .55, 22, .3)
    simple("brass_dull", (.58, .36, .12), .38, .35, .45, 22, .3)
    simple("chrome", (.66, .66, .66), .10, 1.0, .12, 12)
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
    bead = k.mul(k.step(k.voro(p, 85), .26, .10), k.step(k.noise(p, 9, 3), .45, .60))
    w = k.m("MAXIMUM", run, bead)
    ent = k.sub(1.0, k.n("ShaderNodeNewGeometry").outputs["Backfacing"])
    fr = k.mul(k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0], ent), .10)
    b = k.n("ShaderNodeMixShader", {0: k.add(.015, k.mul(w, .30)), 1: k.n("ShaderNodeBsdfTransparent", {"Color": (.92, .93, .90, 1)}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.60, .62, .62, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: fr, 1: b, 2: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .03})}))
    # hammered frosted door light: neon outside smears into soft coloured blooms
    m, k = new("door_glass")
    p = k.obj()
    n = k.bump(k.add(k.mul(k.noise(k.map(p, (1, 1, .22)), 120, 3, .6), 1.0), k.mul(k.voro(p, 210), .55)), .75, .0016)      # fine seeded ripple, drawn vertically
    rf = k.n("ShaderNodeBsdfRefraction", {"Color": (.66, .67, .64, 1), "Roughness": .30, "IOR": 1.13, "Normal": n})
    tl = k.n("ShaderNodeBsdfTranslucent", {"Color": (.34, .36, .35, 1), "Normal": n})
    gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .12, "Normal": n})
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(k.n("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0], .8), 1: k.n("ShaderNodeMixShader", {0: .40, 1: rf, 2: k.n("ShaderNodeMixShader", {0: .45, 1: tl, 2: k.n("ShaderNodeBsdfDiffuse", {"Color": (.34, .33, .29, 1), "Normal": n})})}), 2: gl}))
    glass("win_clear", (.92, .93, .90), .02, 0, .02, refl=.6)


def build_lights_mats():
    simple("board_paint", (.040, .010, .009), .30, 0, .5, 9, .3, .25)
    m, k = new("gold_leaf")                                 # hammered bronze-gilt coin
    p = k.obj()
    d = k.voro(p, 24)
    g = k.step(k.noise(p, 5, 6, .65), .42, .72)
    out(k, bsdf(k, k.mix(k.mul(g, .80), (.40, .250, .068), (.060, .032, .010)), k.lerp(g, .26, .48), .62, k.bump(k.add(k.mul(k.voro(p, 58), .5), k.mul(k.noise(p, 130, 4), .25)), .8, .006), emit=(1, .52, .12), estr=.012))
    emit("blind_glow", (1, .55, .22), .10)
    emit("win_warm", None, 1.55, "curtain")
    emit("win_dim", None, .45, "curtain")
    emit("bulb", (1, .56, .20), 27)
    emit("bulb_far", (1, .56, .20), 12)
    emit("lantern", (1, .56, .22), 4.2)
    emit("tube_cool", (.86, 1, .92), 16)
    emit("tube_warm", (1, .80, .50), 14)
    emit("neon_red", (1, .016, .011), 34)
    emit("neon_green", (.02, 1, .20), 13)
    emit("neon_gold", (1, .44, .055), 17)
    emit("neon_white", (1, .80, .55), 3.6)
    emit("tail_red", (1, .03, .008), 11)
    emit("head_warm", (1, .82, .54), 16)
    emit("amber", (1, .34, .02), 5)
    emit("led_amber", (1, .50, .06), 5)
    emit("goods", None, .55, "goods")
    m, k = new("goods_lit")
    c = k.img(tex("goods"), k.uv())
    out(k, bsdf(k, c, .35, emit=c, estr=.12))
    for t in ("tower", "tower_b"):
        m, k = new("sky_" + t)
        c = k.img(tex(t), k.uv())
        lum = k.n("ShaderNodeRGBToBW", {0: c}).outputs[0]
        e = k.mix(k.step(lum, .06, .12), (0, 0, 0), c)
        out(k, bsdf(k, (.085, .072, .062), .8, emit=k.mix(1.0, e, (.0100, .0076, .0066), "ADD"), estr=2.6))


CANYON = {"siumei_v", "kamwah_big", "wingon_v", "ice_l", "bank_v", "mingwah_l"}         # old tubes, nicotine-yellowed acrylic
LIT = {"siumei_v": .29, "kamwah_big": .26, "wingon_v": .27, "ice_l": .30, "bank_v": .25, "mingwah_l": .26, "clock_l": .34,
       "wingon05": 1.0, "ice05": 1.0, "clock06": 1.3, "wingon": 2.3, "siumei_shop": 2.0, "manlee": 1.45, "takhing": 1.2,
       "kamwah_fascia": 1.3, "chestnut": 1.8, "menu": .80, "medicine": 1.5, "store": 1.5, "noodle": 1.5, "phone": 1.5, "jewel": 1.4}
GR, GG, GY = (1, .012, .008), (.02, 1, .22), (1, .40, .05)
NEON = {"seafood": (3.4, GR), "gdragon": (3.4, GR), "mingwah": (3.8, GR), "clock05": (2.4, GY), "siumei05": (3.2, GR), "kamwah05": (2.2, GY), "teahouse": (3.0, GR),
        "far_mahjong": (2.8, GR), "far_hotel": (1.7, GG), "far_noodle": (1.9, GY), "far_sauna": (2.6, GR), "far_tea": (1.7, GG), "far_salon": (2.6, GR), "ngaap": (3.0, GR), "ice_n": (2.8, GR)}
DECALS = {"taxi_door": .05, "taxi_seats": .08, "taxi_fare": .10,
          "taxi_toyota": .05, "taxi_crown": .05, "taxi_yxs": .05, "bus_side": .05, "seafood_box": 0, "lobster_box": 0, "no408": 0, "dsd": 0}


def cast_plate(name, s):
    """Cast-iron cover plate: lettering is relief in corroded iron, crowns rubbed bright."""
    m, k = new(name)
    p = k.obj()
    _, a = k.img(tex("sign_" + s), k.uv(), alpha=True, ext="CLIP")
    r = k.step(k.noise(p, 14, 6, .7), .42, .68)
    c = k.mix(r, (.013, .012, .0115), (.050, .022, .011))
    c = k.mix(k.mul(a, k.step(k.noise(p, 60, 4), .30, .62)), c, (.165, .148, .128))
    rel = k.add(k.mul(a, 1.0), k.mul(k.noise(p, 80, 5, .7), .22))
    cn = k.bump(k.add(rel, k.mul(k.noise(p, 45, 3), .25)), 1.0, .0022)
    out(k, bsdf(k, c, k.lerp(r, .24, .55), k.lerp(r, .7, .1), k.bump(rel, 1.0, .0030), coat=.85, coat_r=.06, coat_n=cn))


def build_signs():
    for s, e in LIT.items():
        sign_lit("sg_" + s, s, e, (1, .97, .90) if s == "wingon" else (1, .66, .28) if s in CANYON else (1, .86, .62))
    for s, (e, col) in NEON.items():
        sign_board("sg_" + s, s, e, col)
    cast_plate("sg_dsd", "dsd")
    for s in SIGNS:
        if s.startswith("plate_"):
            decal("sg_" + s, s, estr=.26 if s.endswith("_r") else .15, rough=.3)
    for s, e in DECALS.items():
        if s == "dsd":
            continue
        decal("sg_" + s, s, estr=e, metal=1.0 if s == "no408" else 0, rough=.3, tint=(1, 1, 1))
    sign_lit("sg_taxi_roof", "taxi_roof", 3.4, (1, .93, .80))
    sign_lit("sg_taxi_hire", "taxi_hire", 2.6, (1, .9, .8))
    sign_lit("sg_bus_dest", "bus_dest", 3.2, (1, .9, .7))
    sign_lit("sg_dd_dest", "dd_dest", 3.8, (1, .9, .7))


def build_vehicles():
    # large rectangular halogen: hot filament, faceted parabola, vertical flutes, warm falloff
    m, k = new("head_lamp")
    ox, oy, oz = k.xyz(k.obj())
    dy = k.mul(k.sub(k.m("ABSOLUTE", oy), .568), .58)
    dz = k.sub(oz, .767)
    d = k.m("SQRT", k.add(k.mul(dy, dy), k.mul(dz, dz)))
    flute = k.add(.55, k.mul(k.m("ABSOLUTE", k.m("SINE", k.mul(oy, 165))), .45))
    s_ = k.mul(k.add(k.add(2.4, k.mul(k.step(d, .095, .020), 9.0)), k.mul(k.step(d, .040, .006), 34.0)), flute)
    col = k.mix(k.step(d, .012, .085), (1, .84, .56), (1, .60, .25))
    n = k.bump(k.m("SINE", k.mul(oy, 165)), .4, .002)
    out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": col, "Strength": s_}), 1: bsdf(k, (.42, .40, .36), .12, .85, n)}))
    # crimson enamel: base + clearcoat, road film, beaded water in the coat
    for nm, col in (("taxi_red", (.270, .0078, .010)), ("bus_red", (.26, .014, .016)), ("bus_cream", (.76, .57, .28)), ("dd_silver", (.30, .22, .20)), ("scooter_red", (.20, .012, .012)), ("car_dark", (.03, .032, .04))):
        m, k = new(nm)
        p = k.obj()
        z = k.xyz(p)[2]
        beads = k.step(k.voro(p, 78), .34, .10)
        beads2 = k.step(k.voro(k.map(p, 1, (5, 3, 1)), 170), .36, .10)
        gate = k.step(k.noise(p, 5, 4), .36, .62)
        bn = k.bump(k.add(k.mul(beads, gate), k.mul(beads2, .55)), .42, .0011)
        mud = k.mul(k.step(k.add(z, k.mul(k.noise(p, 7, 6, .7), .26)), .60, .36), k.step(k.noise(p, 34, 6, .78), .34, .60))
        spat = k.mul(k.step(k.voro(p, 150), .26, .12), k.step(k.add(z, k.mul(k.noise(p, 5, 4), .40)), .82, .42))      # flung road dirt
        mud = k.m("MAXIMUM", mud, k.mul(spat, .8))
        c = k.mix(k.mul(mud, .72), k.mix(k.noise(p, 1.8, 4), tuple(x * .8 for x in col), col), (.045, .030, .020))
        out(k, bsdf(k, c, k.lerp(mud, .30, .75), 0, None, coat=k.lerp(mud, 1.0, .15), coat_r=.060, coat_n=bn))
    m, k = new("taxi_silver")
    p = k.obj()
    bn = k.bump(k.add(k.step(k.voro(p, 90), .40, .10), k.mul(k.step(k.voro(p, 190), .36, .1), .4)), .5, .0022)
    out(k, bsdf(k, (.36, .355, .35), .34, .72, None, coat=1.0, coat_r=.05, coat_n=bn))
    glass("car_glass", (.70, .73, .71), .015, .55, .03, refl=.85)
    glass("bus_glass", (.24, .24, .23), .02, .4, .05)
    glass("lamp_glass", (.96, .96, .94), .03, .3, .02)
    simple("tyre", (.014, .013, .013), .62, 0, .4, 24, .7)
    simple("hubcap", (.46, .465, .47), .34, .55, .30, 18, .1, .2)
    simple("bumper", (.020, .019, .018), .33, 0, .3, 9, .2, .3)
    simple("trim_black", (.012, .012, .012), .35)
    simple("seat_dark", (.03, .028, .026), .8)
    m, k = new("tail_lens")                                # bulb glow pooled in each pocket behind a prismatic lens
    ox, oy, oz = k.xyz(k.obj())
    ay = k.m("ABSOLUTE", oy)
    dy = None
    for c in (.3735, .5365, .6950):
        q = k.m("ABSOLUTE", k.sub(ay, c))
        dy = q if dy is None else k.m("MINIMUM", dy, q)
    dz = k.m("MINIMUM", k.m("ABSOLUTE", k.sub(oz, .825)), k.m("ABSOLUTE", k.sub(oz, .732)))
    r2 = k.add(k.pow(k.mul(dy, 15.0), 2), k.pow(k.mul(dz, 24.0), 2))
    hot = k.m("EXPONENT", k.mul(r2, -1.6))
    cell = k.mul(k.pow(k.m("ABSOLUTE", k.m("SINE", k.mul(oz, 175))), .5), k.pow(k.m("ABSOLUTE", k.m("SINE", k.mul(oy, 150))), .5))
    e = k.mul(k.add(.9, k.mul(hot, 13.0)), k.add(.35, k.mul(cell, .75)))
    col = k.mix(hot, (1, .008, .004), (1, .075, .020))
    out(k, k.n("ShaderNodeAddShader", {0: k.n("ShaderNodeEmission", {"Color": col, "Strength": e}), 1: bsdf(k, (.30, .008, .008), .10, normal=k.bump(cell, .5, .003))}))
    m, k = new("tail_dark")
    out(k, bsdf(k, (.20, .008, .008), .12, normal=k.bump(k.voro(k.obj(), 70, rand=.2), .5, .003), emit=(1, .03, .01), estr=.55))
    m, k = new("amber_lens")                                # clear prismatic corner lens over an amber bulb
    ox, oy, oz = k.xyz(k.obj())
    fl = k.m("ABSOLUTE", k.m("SINE", k.mul(oz, 260)))
    out(k, bsdf(k, (.62, .30, .055), .10, 0, k.bump(fl, .5, .002), coat=1.0, coat_r=.03, emit=(1, .36, .05), estr=.55))
    m, k = new("lens_white")                                # opal acrylic roof box
    out(k, bsdf(k, (.70, .66, .58), .25, sss=.3, emit=(1, .80, .52), estr=1.15))
    simple("mirror", (.80, .80, .80), .02, 1.0, .05)
    m, k = new("tail_amber")
    out(k, bsdf(k, (.45, .13, .01), .12, normal=k.bump(k.voro(k.obj(), 70, rand=.2), .5, .003), emit=(1, .20, .012), estr=.22))


def build_props():
    # striped awning: polythene tarp, translucent and wet
    for nm, a, b in (("tarp_green", (.030, .135, .078), (.50, .45, .34)), ("tarp_red", (.27, .012, .014), (.24, .011, .013))):
        m, k = new(nm)
        p = k.obj()
        u = k.xyz(k.uv())
        st = k.step(k.m("FRACT", k.mul(u[0], 1.0)), .495, .505)
        c = k.mix(st, a, b)
        d = k.step(k.noise(k.map(p, (3, 3, .8)), 3, 6, .65), .42, .72)
        c = k.mix(k.mul(d, .55), c, (.04, .026, .015))
        n = k.bump(k.step(k.voro(p, 105), .36, .1), .4, .0016, k.bump(k.noise(p, 5, 5, .6, .6), .8, .03))
        s = bsdf(k, c, k.lerp(k.noise(p, 6, 3), .16, .42), 0, n)
        out(k, k.n("ShaderNodeMixShader", {0: .34, 1: s, 2: k.n("ShaderNodeBsdfTranslucent", {"Color": c, "Normal": n})}))
    # brushed stainless, dented, greasy
    m, k = new("stainless")
    p = k.obj()
    br = k.noise(k.map(p, (2, 2, 160)), 3, 3)
    g = k.step(k.noise(p, 3.4, 7, .68), .42, .74)
    c = k.mix(k.mul(g, .55), (.60, .59, .575), (.235, .200, .160))
    out(k, bsdf(k, c, k.lerp(g, k.lerp(br, .26, .40), .52), k.lerp(g, .86, .60), k.bump(k.add(k.mul(k.noise(p, 3.5, 3), 5), k.mul(br, .1)), .35, .006)))
    # foam boxes: EPS bead texture, rust weeping, grime
    m, k = new("styrofoam")
    p = k.obj()
    v = k.voro(p, 170)
    r1 = k.step(k.add(k.mul(k.noise(k.map(p, (6, 6, .9)), 1.6, 6, .65), .6), k.mul(k.noise(p, 9, 5, .7), .4)), .485, .60)
    c = k.mix(r1, (.60, .565, .49), (.30, .145, .045))
    c = k.mix(k.step(k.noise(p, 4, 6, .66), .44, .74, 0, .8), c, (.17, .125, .08))
    b = bsdf(k, c, k.lerp(k.noise(p, 6, 3), .28, .6), 0, k.bump(k.add(v, k.mul(k.noise(p, 30, 4), .9)), .5, .003), sss=.12)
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
    c = k.mix(k.noise(p, 30, 4), (.62, .30, .045), (.76, .46, .10))
    out(k, bsdf(k, c, .22, sss=.25))
    m, k = new("siumai")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 40, 4), (.66, .44, .07), (.78, .60, .20)), .28, sss=.25))
    m, k = new("waffle")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 25, 4), (.58, .26, .055), (.84, .50, .14)), .38, sss=.15))
    simple("curry", (.40, .17, .02), .08, 0, .3, 9)
    m, k = new("roast")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 9, 5), (.26, .045, .012), (.66, .24, .055)), .16, 0, k.bump(k.noise(p, 14, 4), .5, .01), sss=.1))
    m, k = new("roast_dark")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 11, 5), (.16, .022, .008), (.44, .10, .022)), .14, 0, k.bump(k.noise(p, 16, 4), .5, .008), coat=.6, coat_r=.08))
    m, k = new("charsiu")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.noise(p, 14, 5), (.34, .020, .012), (.66, .095, .035)), .18, 0, k.bump(k.noise(p, 22, 4), .5, .008), coat=.7, coat_r=.06, sss=.08))
    m, k = new("tile_white")
    p = k.obj()
    bk = k.n("ShaderNodeTexBrick", {"Vector": k.uv(), "Color1": (.62, .58, .48, 1), "Color2": (.55, .50, .40, 1), "Mortar": (.22, .16, .10, 1), "Scale": 1, "Mortar Size": .004, "Brick Width": .10, "Row Height": .10}, offset=0.0)
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 4, 5), .5, .8, 0, .6), bk.outputs[0], (.28, .15, .05)), .22))
    m, k = new("fish")
    p = k.obj()
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 26, 4), .4, .7), (.10, .13, .15), (.42, .44, .43)), .16, .45, k.bump(k.voro(p, 160), .4, .002)))
    m, k = new("ice")
    p = k.obj()
    out(k, bsdf(k, (.74, .82, .86), .05, 0, k.bump(k.voro(p, 85), .6, .006), sss=.25, coat=1.0, coat_r=.02))
    simple("kettle_tin", (.50, .49, .46), .22, 1.0, .4, 9, .1)
    simple("cardboard", (.30, .20, .11), .8, 0, .4, 8, .3)
    simple("bag_plastic", (.40, .03, .03), .2)
    simple("food_white", (.70, .66, .56), .5)


def build_people():
    poncho("pon_dark", (.042, .044, .050), .13, .14)
    poncho("pon_black", (.018, .021, .028), .10, .10)
    poncho("pon_olive", (.205, .182, .118), .15, .24)
    poncho("pon_clear", (.46, .47, .46), .52, .42)
    poncho("pon_navy", (.022, .034, .066), .12, .14)
    m, k = new("skin")                                      # pores, blotch and rain damp over the scan-based head
    p = k.obj()
    c = k.mix(k.noise(p, 17, 5, .6), (.300, .170, .112), (.420, .262, .185))
    c = k.mix(k.step(k.noise(p, 42, 4), .56, .74, 0, .4), c, (.36, .16, .11))
    pore = k.voro(p, 620)
    oil = k.step(k.noise(p, 22, 5, .65), .38, .64)
    dew = k.step(k.voro(p, 210), .22, .08)
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 75, 4, .7), .60, .74, 0, .30), c, (.20, .105, .070)), k.lerp(oil, .30, .62), 0, k.bump(k.add(k.mul(pore, .7), k.mul(k.noise(p, 300, 3), .5)), .45, .0008), coat=.30, coat_r=k.lerp(oil, .14, .34), coat_n=k.bump(dew, .5, .0008), sss=.12))
    simple("lip", (.27, .095, .080), .36, 0, .2, 40, sss=.15)
    simple("eye_white", (.52, .49, .45), .08); simple("iris", (.018, .010, .007), .06)
    m, k = new("hair")
    p = k.obj()
    st = k.noise(k.map(p, (1, 1, .06)), 190, 2, .5)
    out(k, bsdf(k, k.mix(st, (.0040, .0032, .0028), (.017, .012, .0095)), k.lerp(st, .34, .60), 0, k.bump(st, .8, .0016), ior=1.35))
    simple("jumper", (.060, .058, .062), .85, 0, .4, 14, .4)
    simple("trouser", (.020, .020, .024), .7, 0, .3, 9, .2)
    simple("trouser_b", (.060, .052, .044), .7, 0, .3, 9, .2)
    simple("shoe_white", (.50, .47, .42), .5, 0, .5, 12)
    simple("shoe_dark", (.018, .017, .016), .45, 0, .4, 12)
    simple("bag_black", (.016, .016, .018), .42, 0, .3, 24, .6, .25)
    simple("bag_grey", (.05, .05, .055), .5, 0, .3, 24, .6, .25)
    simple("apron", (.46, .42, .35), .75, 0, .35, 6)
    for nm, t in (("umb_plaid", "plaid_a"), ("umb_plaid_b", "plaid_b")):
        m, k = new(nm)
        p = k.obj()
        c = k.tint(k.img(tex(t), k.map(p, 1.75)), (1.55, 1.46, 1.38))
        n = k.bump(k.step(k.voro(p, 85), .38, .1), .45, .0018)
        s = bsdf(k, c, .34, 0, n)
        out(k, k.n("ShaderNodeMixShader", {0: .22, 1: s, 2: k.n("ShaderNodeBsdfTranslucent", {"Color": c})}))
    m, k = new("umb_black")
    p = k.obj()
    n = k.bump(k.step(k.voro(p, 80), .38, .1), .6, .002)
    out(k, bsdf(k, (.016, .017, .022), .26, 0, n))
    m, k = new("umb_clear")
    p = k.obj()
    dr = k.step(k.voro(p, 70), .40, .12)
    n = k.bump(k.add(dr, k.mul(k.noise(p, 6, 3), 1.5)), .7, .0025)
    s = bsdf(k, (.62, .62, .60), .10, 0, n, alpha=k.add(.30, k.mul(dr, .30)))
    out(k, k.n("ShaderNodeMixShader", {0: .25, 1: s, 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.6, .6, .57, 1)})}))

    # POV wardrobe: washed charcoal twill + matte-wet boots ------------------------------
    m, k = new("twill")                                     # washed charcoal twill on the denim scan's weave
    p, uv = k.obj(), k.uv()
    v = k.map(uv, 5.2)
    weave = grey(k, k.img(ph("denim_fabric_04", "Diffuse"), v), .05, .24)
    fade = k.noise(p, 7, 6, .62)
    c = k.mix(weave, (.0040, .0052, .0066), (.0470, .0580, .0700))
    c = k.tint(c, k.mix(k.step(fade, .34, .70), (.62, .62, .64), (1.25, 1.25, 1.25)))
    wt = k.step(k.add(k.xyz(p)[2], k.mul(k.noise(p, 9, 4), .22)), .36, .16)
    c = k.mix(k.mul(wt, .65), c, (.0050, .0055, .0065))
    h = k.add(k.mul(k.img(ph("denim_fabric_04", "Displacement"), v), .5), k.mul(k.noise(p, 26, 5, .6, .5), 1.0))
    out(k, bsdf(k, c, k.lerp(wt, .82, .46), 0, k.bump(h, .9, .0026), sheen=.06))
    m, k = new("stitch")
    out(k, bsdf(k, (.030, .029, .029), .8))
    m, k = new("boot")                                      # waxed black leather, scanned grain, under a skin of rain
    p = k.obj()
    v = k.map(p, 5.5)
    g = grey(k, k.img(ph("fabric_leather_01", "Diffuse"), v, True), .10, .30)
    c = k.mix(g, (.0075, .0075, .0082), (.030, .029, .029))
    grain = k.bump(k.img(ph("fabric_leather_01", "Displacement"), v, True), 1.0, .0034, k.bump(k.add(k.noise(p, 34, 3), k.mul(k.noise(k.map(p, (1, 3.2, 1)), 16, 4, .6, .6), .8)), .5, .0042))
    drops = k.bump(k.mul(k.step(k.voro(p, 165), .30, .10), k.step(k.noise(p, 14, 3), .40, .58)), .8, .0012, grain)
    out(k, bsdf(k, k.mix(k.step(k.noise(p, 11, 5, .65), .44, .70, 0, .55), c, (.036, .030, .024)), k.lerp(g, .55, .74), 0, grain, coat=.16, coat_r=k.lerp(k.noise(p, 9, 3), .10, .26), coat_n=drops))
    m, k = new("boot_mesh")
    p = k.obj()
    out(k, bsdf(k, (.016, .016, .016), .7, 0, k.bump(k.voro(p, 330, rand=.2), .9, .002)))
    simple("boot_rubber", (.013, .012, .012), .48, 0, .4, 30, .5, .3)
    simple("lace", (.022, .021, .021), .75, 0, .3, 120, .5)


def build_atmos():
    # hawker steam: billowing density from warped noise inside a tapered column.
    # Generated coordinates drive it so one material serves each stall.
    for nm, dens, seed in (("steam", 4.8, 0.0), ("steam_b", 1.7, 4.0), ("exhaust", 4.6, 9.0), ("spray", 2.2, 2.0)):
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
    m, k = new("mist")
    out(k, None, k.n("ShaderNodeVolumeScatter", {"Color": (.84, .87, .92, 1), "Density": .0056, "Anisotropy": .5}))
    # rain streaks / splash droplets: thin water, mostly forward transmission
    m, k = new("rain")
    tr = k.n("ShaderNodeBsdfTransparent")
    gl = k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, .97, .93, 1), "Roughness": .22})
    tl = k.n("ShaderNodeBsdfTranslucent", {"Color": (1, .96, .90, 1)})
    w = k.n("ShaderNodeMixShader", {0: .5, 1: gl, 2: tl})
    out(k, k.n("ShaderNodeMixShader", {0: .34, 1: tr, 2: w}))
    m, k = new("water_sheet")                               # torn aerated water: holes and streaks along the throw
    uv = k.uv()
    t = k.add(k.mul(k.noise(k.map(uv, (5, 16, 1)), 1.0, 5, .62, .6), .72), k.mul(k.noise(k.map(uv, (14, 34, 1)), 1.0, 3), .28))
    u, v, _ = k.xyz(uv)
    a = k.step(t, .47, .58)
    n = k.bump(t, .7, .010)
    s = k.n("ShaderNodeMixShader", {0: .42, 1: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .10, "Normal": n}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.92, .94, .96, 1), "Normal": n})})
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(a, .62), 1: k.n("ShaderNodeBsdfTransparent"), 2: s}))
    m, k = new("droplet")
    wt = k.n("ShaderNodeMixShader", {0: .5, 1: k.n("ShaderNodeBsdfAnisotropic", {"Color": (1, 1, 1, 1), "Roughness": .16}), 2: k.n("ShaderNodeBsdfTranslucent", {"Color": (.95, .95, .93, 1)})})
    out(k, k.n("ShaderNodeMixShader", {0: .82, 1: k.n("ShaderNodeBsdfTransparent"), 2: wt}))


def lacquer(name, a, b, wear=.12, rough=.24, coat=.55):
    """Oiled rosewood: straight dark figure along the longest local axis, worn arrises, old lacquer."""
    m, k = new(name)
    p = k.obj()
    v = k.map(p, 1.25, (0, 0, 0), (0, 1.5707963, 0))        # scan grain runs along U: stand it up
    fig = grey(k, k.img(ph("american_walnut_veneer", "Diffuse"), v, True), .14, .27)
    fine = k.noise(k.map(p, (170, 170, 6)), 1.4, 3, .6)
    c = k.mix(fig, a, b)
    c = k.mix(k.mul(k.step(fine, .52, .74), .55), c, tuple(x * .45 for x in a))
    c = k.mix(k.step(k.noise(p, 34, 6, .74), .690, .712, 0, wear * 5), c, (.26, .14, .07))
    out(k, bsdf(k, c, k.lerp(k.noise(p, 7, 4), rough * .7, rough * 1.9), 0, k.bump(k.add(k.mul(fine, .5), k.mul(fig, .5)), .25, .0012), coat=coat, coat_r=.14))


def picture(name, rough=.6, scale=(1, 1, 1), tint=(1, 1, 1), bump=None, coat=0.0, cloth=False, art=None):
    """Painted artwork from assets/tex/home_<name>.png on UVs."""
    m, k = new(name)
    v = k.map(k.uv(), scale)
    c = k.tint(k.img(tex("home_" + (art or name)), v), tint)
    p = k.obj()
    n = k.bump(k.noise(p, 90, 4), .3, .001) if bump is None else k.bump(k.voro(p, bump), .5, .0015)
    out(k, bsdf(k, c, rough, 0, n, coat=coat, coat_r=.05, sheen=.3 if cloth else 0))


def shade(name, col, warm, strength, ribs=0, hot=.45, spread=.32, trans=.55):
    """Lamp shade: thin diffuser lit by the real lamp inside, plus the hot patch of the
    bulb showing through at height `hot` (UV v) and dying towards both rims."""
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
        e = k.mul(e, k.lerp(rib, .58, 1.10)); c = k.tint(c, k.mix(rib, (.62, .60, .58), (1, 1, 1)))
    hotc = k.mix(bulb, warm, (1, min(1, warm[1] * 1.42), warm[2] * 2.1))
    b = bsdf(k, c, .30 if not ribs else .85, coat=.6 if not ribs else 0, coat_r=.08)
    t = k.n("ShaderNodeBsdfTranslucent", {"Color": c})
    s = k.n("ShaderNodeMixShader", {0: trans, 1: b, 2: t})
    out(k, k.n("ShaderNodeAddShader", {0: s, 1: k.n("ShaderNodeEmission", {"Color": hotc, "Strength": e})}))


def build_interior():
    """#408: Oriental heritage flat."""
    lacquer("rosewood", (.042, .0118, .0066), (.140, .040, .0205))
    lacquer("rosewood_red", (.060, .0125, .0084), (.170, .038, .023), .10, .28, .45)
    # plum-blossom wallpaper: 1.06 x 1.59 m repeat, damp tide marks above the chair rail
    m, k = new("wallpaper")
    uv = k.uv()
    x, z, _ = k.xyz(uv)
    c = k.img(tex("home_wallpaper"), k.map(uv, (1 / 1.06, 1 / 1.59, 1)))
    d = k.mul(k.step(k.add(z, k.mul(k.noise(k.map(uv, (2.2, 2.2, 1)), 2.0, 6, .65), .55)), 1.42, 1.10), .55)
    c = k.mix(d, c, k.tint(c, (.62, .47, .30)))
    out(k, bsdf(k, k.tint(c, (.64, .565, .52)), k.lerp(k.noise(uv, 5, 4), .5, .8), 0, k.bump(k.add(k.noise(uv, 260, 3), k.mul(k.noise(uv, 5, 3), 2.0)), .35, .0014)))
    # herringbone teak from the parquet scan, oiled dark and worn along the walking line
    m, k = new("parquet")
    p = k.obj()
    v = k.map(p, .62)
    c = k.img(ph("herringbone_parquet", "Diffuse"), v)
    c = k.tint(k.mix(.72, c, c, "MULTIPLY"), (1.12, .60, .34))
    w = k.step(k.noise(p, 1.4, 6, .65), .40, .72)
    c = k.mix(k.mul(w, .35), c, (.045, .024, .012))
    h = k.img(ph("herringbone_parquet", "Displacement"), v)
    out(k, bsdf(k, c, k.lerp(w, k.mul(k.img(ph("herringbone_parquet", "Rough"), v), .55), .50), 0, k.bump(h, .8, .0025), coat=.35, coat_r=.18))
    # cream octagons with bottle-green diamonds, ochre border strips drawn as geometry
    m, k = new("foyer_tile")
    p = k.obj()
    x, y, _ = k.xyz(p)
    s_ = .104
    fx, fy = k.sub(k.m("FRACT", k.mul(x, 1 / s_)), .5), k.sub(k.m("FRACT", k.mul(y, 1 / s_)), .5)
    ax, ay = k.m("ABSOLUTE", fx), k.m("ABSOLUTE", fy)
    corner = k.add(ax, ay)                                   # 1.0 at the tile corner
    dia = k.step(corner, .775, .785)
    gr = k.m("MAXIMUM", k.mul(k.step(k.m("MAXIMUM", ax, ay), .478, .487), k.sub(1.0, dia)), k.step(k.m("ABSOLUTE", k.sub(corner, .775)), .022, .012))
    cell = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.n("ShaderNodeVectorMath", {0: k.map(p, (1 / s_, 1 / s_, 0))}, operation="FLOOR").outputs[0]}, noise_dimensions="3D").outputs[1])
    c = k.mix(cell[0], (.46, .365, .225), (.60, .49, .32))
    c = k.mix(dia, c, k.mix(cell[1], (.012, .050, .030), (.026, .085, .050)))
    c = k.mix(gr, c, (.115, .075, .040))
    ware = k.step(k.noise(p, 2.4, 6, .66), .44, .74)
    c = k.mix(k.mul(ware, .5), c, (.11, .066, .032))
    out(k, bsdf(k, c, k.lerp(ware, .10, .42), 0, k.bump(k.sub(k.mul(k.noise(p, 40, 3), .12), gr), .6, .0016), coat=.4, coat_r=.08))
    simple("border_ochre", (.40, .205, .060), .28, 0, .4, 14, .2)
    picture("porcelain", .10, (2.0, 3.0, 1), (.92, .95, 1.0), coat=1.0)
    picture("porcelain_tall", .10, (2.0, 1.6, 1), (.92, .95, 1.0), coat=1.0, art="porcelain")
    picture("tin_floral", .38, (1.0, 1.0, 1), (.62, .30, .22), art="wallpaper")
    picture("rug", .95, cloth=True, bump=420)
    picture("scroll", .75); picture("landscape", .75); picture("fu", .45); picture("book", .55)
    picture("fabric", .85, (2.2, 2.2, 1), cloth=True, bump=520)
    m, k = new("lacework")
    c, a = k.img(tex("home_lace"), k.uv(), alpha=True)
    p = k.obj()
    th = k.noise(p, 900, 2, .6)                              # crochet thread: soft edge, relief, a little see-through
    c = k.mix(k.step(a, .10, .55), (.80, .74, .62), c)
    out(k, bsdf(k, k.tint(c, k.mix(th, (.86, .78, .64), (1.25, 1.17, 1.02))), .9, 0, k.bump(k.add(a, k.mul(th, .6)), .9, .0016), alpha=k.m("MAXIMUM", k.mul(k.step(a, .08, .60), .97), k.mul(k.step(k.voro(p, 420, rand=.25), .30, .46), .62)), sheen=.4))
    m, k = new("cushion")
    x, y, _ = k.xyz(k.uv())
    w = k.m("ABSOLUTE", k.m("SINE", k.mul(x, 95)))
    out(k, bsdf(k, k.mix(k.pow(w, .5), (.075, .018, .011), (.235, .066, .036)), .85, 0, k.bump(w, .6, .003), sheen=.4))
    m, k = new("celadon")                                  # crackled jade-green glaze
    p = k.obj()
    ed = k.voro(p, 34, feature="DISTANCE_TO_EDGE")
    c = k.mix(k.noise(p, 9, 3), (.225, .315, .215), (.36, .45, .315))
    c = k.mix(k.step(ed, .022, .004), c, (.085, .105, .065))
    out(k, bsdf(k, c, .14, coat=1.0, coat_r=.04, sss=.05))
    m, k = new("terrazzo")
    p = k.obj()
    a, b = k.voro(p, 74, "Color"), k.voro(p, 74)
    q = k.xyz(a)
    chip = k.mix(k.step(q[0], .33, .34), (.105, .060, .036), k.mix(k.step(q[0], .66, .67), (.46, .37, .25), (.24, .20, .15)))
    c = k.mix(k.step(b, .42, .50), chip, (.36, .29, .20))
    out(k, bsdf(k, c, .22, coat=.4, coat_r=.1))
    m, k = new("mosaic_green")                             # 29 mm sea-green and cream chequer
    uv = k.uv()
    s2 = 1 / .029
    u, v, _ = k.xyz(k.map(uv, s2))
    fx, fy = k.m("FRACT", u), k.m("FRACT", v)
    ed = k.m("MINIMUM", k.m("MINIMUM", fx, k.sub(1.0, fx)), k.m("MINIMUM", fy, k.sub(1.0, fy)))
    q = k.xyz(k.n("ShaderNodeTexWhiteNoise", {"Vector": k.comb(k.m("FLOOR", u), k.m("FLOOR", v), 0)}, noise_dimensions="3D").outputs[1])
    ch = k.m("FLOORED_MODULO", k.add(k.m("FLOOR", u), k.m("FLOOR", v)), 2.0)
    c = k.mix(ch, k.mix(q[0], (.085, .180, .115), (.180, .290, .190)), k.mix(q[1], (.46, .42, .28), (.60, .55, .38)))
    gr = k.step(ed, .055, .035)
    c = k.mix(gr, c, (.17, .135, .085))
    c = k.mix(k.step(k.noise(uv, 5, 5, .65), .5, .8, 0, .5), c, (.14, .085, .035))
    out(k, bsdf(k, c, k.lerp(q[2], .08, .24), 0, k.bump(k.sub(k.mul(q[2], .25), gr), .7, .0016), coat=.5, coat_r=.06))
    m, k = new("coir")
    p = k.obj()
    h = k.noise(p, 330, 3, .7)
    out(k, bsdf(k, k.mix(h, (.050, .024, .010), (.235, .125, .055)), .95, 0, k.bump(h, 1.0, .006)))
    simple("teak_bent", (.115, .045, .018), .30, 0, .35, 16, .1)
    simple("clay_pot", (.27, .095, .040), .42, 0, .45, 14, .4)
    simple("enamel_cream", (.55, .47, .32), .28, 0, .5, 9, .1)
    simple("jade_glass", (.035, .13, .055), .08)
    simple("lamp_black", (.012, .011, .010), .30)
    simple("palm_leaf", (.050, .155, .036), .34, 0, .5, 26)
    simple("blossom_dry", (.62, .47, .36), .7, 0, .3, 30)
    simple("twig", (.085, .050, .028), .8, 0, .3, 30)
    simple("cotton_towel", (.52, .46, .35), .9, 0, .3, 60, .5)
    simple("bamboo", (.40, .23, .09), .55, 0, .35, 40)
    simple("radio_cloth", (.30, .21, .10), .9, 0, .4, 240, .8)
    simple("dial", (.60, .48, .24), .35, emit=(1, .62, .22), estr=.35)
    shade("shade_silk", (.046, .031, .0145), (1, .43, .115), .50, ribs=66, hot=.40, spread=.34, trans=.5)
    shade("shade_milk", (.050, .037, .021), (1, .48, .155), .80, hot=.55, spread=.40)
    shade("shade_globe", (.055, .041, .024), (1, .52, .19), .85, hot=.45, spread=.50)
    m, k = new("flame_blue")                                # gas: a blue skirt fading to nothing, violet at the tip
    _, v, _ = k.xyz(k.uv())
    fl = k.n("ShaderNodeEmission", {"Color": k.mix(v, (.05, .20, 1), (.30, .16, .85)), "Strength": 3.4})
    out(k, k.n("ShaderNodeMixShader", {0: k.mul(k.pow(k.sub(1.0, v), 1.5), .62), 1: k.n("ShaderNodeBsdfTransparent"), 2: fl}))
    emit("tube_kitchen", (1, .70, .36), 5.5)


MODELS = ("ArmChair_01", "calathea_orbifolia_01", "industrial_caged_sconce", "industrial_wall_lamp", "tea_set_01", "antique_ceramic_vase_01", "brass_pan_01", "brass_pot_01", "ceramic_vase_01", "chinese_cabinet", "chinese_commode", "chinese_tea_table", "plastic_crate_01", "plastic_crate_02", "plastic_crate_03")


def build_models():
    """Shaders of the CC0 scanned models, re-homed here as cc_<model>_<n> with vendored maps."""
    for name in MODELS:
        with bpy.data.libraries.load(f"{paths.CC0_PH}/models/{name}/{name}_2k.blend", link=False) as (src, dst):
            dst.materials = list(src.materials)
        for n, m in enumerate(dst.materials):
            org = m.name
            m.name, m.use_fake_user = f"cc_{name}_{n}", True
            for nd in m.node_tree.nodes:
                if nd.bl_idname == "ShaderNodeTexImage" and nd.image:
                    f = os.path.basename(nd.image.filepath.replace("\\", "/"))
                    nd.image.filepath = local(f"{paths.CC0_PH}/models/{name}/textures/{f}")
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
    tap = k.mix(.50, k.img(tex("home_fabric"), k.map(p, 5.4), True), (.30, .215, .105))
    cloth = k.tint(k.tint(tap, k.mix(grey(k, c, .10, .42), (.42, .42, .42), (1.45, 1.45, 1.45))), (.92, .74, .56))
    ros = k.mix(grey(k, c, .004, .075), (.026, .0075, .0044), (.190, .060, .030))
    k.set(bs.inputs["Base Color"], k.mix(wood, cloth, ros))
    k.set(bs.inputs["Roughness"], k.lerp(wood, .86, .27))
    k.set(bs.inputs["Coat Weight"], k.mul(wood, .5)); k.set(bs.inputs["Coat Roughness"], .15)


def _celadon(m, k, org):
    """Scanned tea set under a crackled celadon glaze; the painted sprigs ghost through."""
    bs, c = _base(m)
    p = k.obj()
    ed = k.voro(p, 85, feature="DISTANCE_TO_EDGE")
    g = k.tint(k.mix(k.noise(p, 26, 4), (.44, .60, .40), (.66, .80, .55)), c)
    g = k.mix(k.mul(k.step(ed, .030, .004), .55), g, (.16, .19, .11))
    k.set(bs.inputs["Base Color"], g)
    k.set(bs.inputs["Roughness"], .16); k.set(bs.inputs["Coat Weight"], 1.0); k.set(bs.inputs["Coat Roughness"], .045)


def _lamp(m, k, org):
    if org.endswith("_glass"):                                # the ribbed glass, lit from inside
        bs, _ = _base(m)
        k.set(bs.inputs["Emission Color"], (1, .56, .22, 1)); k.set(bs.inputs["Emission Strength"], 3.6)


RECOLOUR = {"ArmChair_01": _bergere, "tea_set_01": _celadon, "industrial_wall_lamp": _lamp}


def build_all():
    for f in (build_models, build_interior, build_ground, build_arch, build_lights_mats, build_signs, build_vehicles, build_props, build_people, build_atmos):
        f()


_linked = {}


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
