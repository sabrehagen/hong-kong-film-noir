"""Tiled, mip-mapped copies (.tx) of the pictures the master uses: Cycles then reads from disk only the tiles a frame looks at.

A mip level is an average. That is right for a colour, wrong for a height or a mask that a shader still has to threshold: the flecks of the trousers and the grit of
the paving went soft by 6 to 9 % (R14). The scans that do that, right under the camera, are listed in WHOLE. They get no copy, so Cycles loads them as they are; everything else is read through its copy.
Measured in R15 at 256 samples, Shots 02 and 06: trousers and boots lose nothing (1.141 of Gold either way), a card holds 3.1 to 3.9 GB less.

  blender -b --factory-startup -P core/texcache.py            convert what is missing or out of date, then check the lot

Blender takes a .tx only if its date is that of its picture, to the second, and otherwise reads the picture without a word (measured, 5.3.1): other pixels, 3 to 4 GB more on a card. So every copy is given that date, and use() and
the audit stop at one that has another. And every copy is tied to the sha256 of the picture it was made from, to the way it is read (colour or data, alpha) and to its own
bytes (publish/.tx/made_from.json); audit.py holds all of them against the disk. Copies outlive the folder they are in: .tx_store/ keeps one of each, read-only and under the checksum of its content. What comes out of it is a copy
again, never a link, so nothing that happens to a cache in use can reach the store or another generation.
Which pictures are read whole, how the others are converted and what is in the cache decide what a pixel looks like: policy_digest() is the fingerprint of all that, and every EXR, the light meter and the bounce proof carry it.
"""
import concurrent.futures as cf, hashlib, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest, paths, vendor

DIR = f"{paths.PUBLISH}/.tx"
STAMP = f"{DIR}/made_from.json"
STORE = f"{paths.ROOT}/.tx_store"
MAKETX = ("--command", "maketx", "--cache-dir")                # what Blender is asked for, the folder follows
CONVERTER = " ".join((*vendor.BLENDER, *MAKETX))
ALPHA = {"STRAIGHT": "unassociated", "PREMUL": "associated", "CHANNEL_PACKED": "channel_packed", "NONE": "ignore"}      # an image datablock's word for it, and the one in the header of a copy


WHOLE = ("denim_fabric_06_diff_4k.jpg", "denim_fabric_06_disp_4k.exr", "denim_fabric_06_displacement_4k.jpg", "denim_fabric_displacement_4k.jpg",      # the trousers of Shot 02
         "Concrete049_2K-JPG_Color.jpg", "Concrete049_2K-JPG_Displacement.jpg", "gravel_concrete_03_disp_4k.exr", "gravel_concrete_03_diff_4k.jpg",      # paving, blisters, kerb
         "male_casualsuit01_diffuse.png", "male_casualsuit01_normal.png", "brick_wall_04_disp_2k.jpg")      # the cut of the trousers, the broken brick. 300 MB in all


def rel(p):
    return os.path.relpath(p, paths.ROOT)


def sums(files):
    """{path: sha256}, sixteen at a time."""
    files = sorted(files)
    with cf.ThreadPoolExecutor(16) as ex:
        return dict(zip(files, ex.map(manifest.sha, files)))


def reached():
    """(absolute path, image) of every picture a shader of the open file can reach."""
    import bpy
    for t in [d.node_tree for c in (bpy.data.materials, bpy.data.worlds, bpy.data.lights) for d in c if d.node_tree] + list(bpy.data.node_groups):
        for n in t.nodes:
            im = getattr(n, "image", None)
            if im is not None and im.source == "FILE" and im.filepath:
                yield os.path.realpath(bpy.path.abspath(im.filepath, library=im.library)), im


def pictures(whole=False):
    """{absolute path: sha256} of every image a shader of the open file can reach, but for those that must be read whole (or only those)."""
    return sums({p for p, _ in reached() if (os.path.basename(p) in WHOLE) == whole})


def ways():
    """{absolute path: {(plain data?, alpha)}}: how the shaders read each picture. Every way needs a copy of its own."""
    out = {}
    for p, im in reached():
        out.setdefault(p, set()).add((im.colorspace_settings.is_data, ALPHA[im.alpha_mode]))
    return out


def on_disk():
    return sorted(f for f in os.listdir(DIR) if f.endswith(".tx")) if os.path.isdir(DIR) else []


def stamp():
    """What the cache was made from. A stamp from before R22 knows pictures only: absolute path and sha256."""
    s = manifest.load(STAMP)
    return s if "copies" in s else dict(pictures={rel(p): h for p, h in s.items()}, whole={}, copies={}, converter=CONVERTER)


def policy_digest():
    """sha256 over what stands between a picture on disk and the texels a shader gets: this file, the list of pictures read whole, the conversion command and, once a cache has been built, what it was made from,
    the bytes of every copy in it and those of every picture that is read whole. Without bpy, so any python may ask."""
    rows = [f"code {manifest.sha(f'{paths.ROOT}/core/texcache.py')}", *(f"whole {n}" for n in sorted(WHOLE)), "maketx " + " ".join(MAKETX)]
    if os.path.exists(STAMP):
        s = stamp()
        rows += [f"from {p} {h}" for p, h in sorted(s["pictures"].items())]
        rows += [f"read {rel(p)} {h}" for p, h in sums(f"{paths.ROOT}/{q}" for q in s["whole"]).items()]
        rows += [f"copy {os.path.basename(p)} {h}" for p, h in sums(f"{DIR}/{f}" for f in on_disk()).items()]
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def strays():
    """Copies nobody ordered: of pictures that are to be read whole (Blender would use them without a word), or not on the stamp."""
    known = stamp()["copies"]
    return [f for f in on_disk() if f.startswith(tuple(n + "." for n in WHOLE)) or (known and f not in known)]


def accepted(name, picture):
    """Would Blender read this copy, or pass it over for the picture?"""
    try:
        return os.stat(f"{DIR}/{name}").st_mtime_ns // 10**9 == os.stat(picture).st_mtime_ns // 10**9
    except OSError:
        return False


def stale(pics=None):
    """Pictures that are not what the stamp says, that lack a copy for one of the ways they are read, or whose copy is no longer the bytes that were made or would be passed over."""
    pics = pictures() if pics is None else pics
    s, need = stamp(), ways()
    now = sums(f"{DIR}/{f}" for f in on_disk())
    good = {(c["from"], c["data"], c["alpha"]) for n, c in s["copies"].items() if now.get(f"{DIR}/{n}") == c["sha256"] and accepted(n, f"{paths.ROOT}/{c['from']}")}
    return [p for p, h in pics.items() if s["pictures"].get(rel(p)) != h or any((rel(p), *w) not in good for w in need[p])] + [p for p, h in pictures(True).items() if s["whole"].get(rel(p)) != h]


def use(scene):
    """Render `scene` from the copies: all of them, or not at all."""
    import bpy
    over = [n for n, c in stamp()["copies"].items() if not accepted(n, f"{paths.ROOT}/{c['from']}")]
    if over:
        raise RuntimeError(f"Blender would pass over {len(over)} copies, their date is not that of their picture: {over[:4]}. Run core/texcache.py")
    bpy.context.preferences.filepaths.texture_cache_directory = DIR
    scene.render.use_texture_cache, scene.render.use_auto_generate_texture_cache = True, False


# ---- making them -----------------------------------------------------------------
def origin(name):
    """(absolute path of the picture, plain data?, alpha): maketx writes into every copy what it is one of, in one form for EXR and in another for TIFF."""
    import OpenImageIO as oiio
    f = oiio.ImageInput.open(f"{DIR}/{name}")
    if f is None:
        oiio.geterror()
        return None
    sp = f.spec()
    f.close()
    got = [sp.get_string_attribute(f"blender:Source{k}") for k in ("File", "ColorSpace", "Alpha")]
    if not got[0]:
        m = re.fullmatch(r"(.*) \(colorspace: ([^,]+)(?:, .*)?, alpha: (\w+)\)", sp.get_string_attribute("DocumentName"))
        if not m:
            return None
        got = m.groups()
    return got[0], got[1] == "data", got[2]


def address(p, h, way):
    """Where the store keeps the copy of picture `p` with content `h`. The path is part of it, because it is part of the name Blender looks for."""
    return f"{STORE}/keys/{hashlib.sha256(json.dumps([CONVERTER, p, h, *way]).encode()).hexdigest()}.json"


def restore(p, h, way):
    """Fetch a copy from the store. False if it has none, or one that is not the bytes it is filed under any more."""
    try:
        k = manifest.load(address(p, h, way))
        manifest.clone(f"{STORE}/objects/{k['sha256']}.tx", f"{DIR}/{k['name']}", want=k["sha256"])
    except (KeyError, OSError, ValueError, RuntimeError):
        return False
    return True


def keep(p, h, way, name, content):
    obj = f"{STORE}/objects/{content}.tx"
    if not os.path.exists(obj) or manifest.sha(obj) != content:
        manifest.clone(f"{DIR}/{name}", obj, want=content, mode=0o444)
    if manifest.load(address(p, h, way)) != dict(name=name, sha256=content):
        manifest.dump(address(p, h, way), dict(name=name, sha256=content))


def refresh(master):
    """Bring the cache up to date with the open file. Returns (pictures, copies converted, copies fetched from the store)."""
    import bpy
    if manifest.blender() != " ".join(vendor.BLENDER):
        raise RuntimeError(f"Blender {manifest.blender()} does not make the copies of {' '.join(vendor.BLENDER)}")
    for d in (DIR, f"{STORE}/objects", f"{STORE}/keys"):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(".tmp"):                            # a killed run's
                os.remove(f"{d}/{f}")
    pics, need, old = pictures(), ways(), stamp()
    wanted = {(p, *w) for p in pics for w in need[p]}

    def census(fits):
        """{(picture, data?, alpha): name} of the copies that are wanted and that `fits` accepts, the newest if there are two. The rest goes."""
        names, out = sorted(on_disk(), key=lambda f: -os.stat(f"{DIR}/{f}").st_mtime_ns), {}
        now = sums(f"{DIR}/{f}" for f in names)
        with cf.ThreadPoolExecutor(16) as ex:
            for f, o in zip(names, ex.map(origin, names)):
                if o in wanted and o not in out and fits(f, o, now[f"{DIR}/{f}"]):
                    out[o] = f
                else:
                    os.remove(f"{DIR}/{f}")
        return out, now
    same = lambda f, o, h: old["converter"] == CONVERTER and old["pictures"].get(rel(o[0])) == pics[o[0]] and (not old["copies"] or old["copies"].get(f, {}).get("sha256") == h)
    have, now = census(same)
    with cf.ThreadPoolExecutor(8) as ex:
        lack = sorted(wanted - set(have))
        fetched = sum(ex.map(lambda o: restore(o[0], pics[o[0]], o[1:]), lack))
    made = len(lack) - fetched
    if made:
        subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", master, *MAKETX, DIR], check=True, stdout=subprocess.DEVNULL, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""})
        moved = [p for p in sorted({o[0] for o in lack}) if manifest.sha(p, fresh=True) != pics[p]]
        if moved:
            raise RuntimeError(f"pictures changed while they were being converted: {moved[:5]}")
    if lack:
        have, now = census(lambda *_: True)
    if set(have) != wanted:
        raise RuntimeError(f"no fresh .tx for {sorted(wanted - set(have))[:5]}")
    for o, f in have.items():                                 # one out of the store, or of a picture that was put back or touched since
        if not accepted(f, o[0]):
            t = os.stat(o[0]).st_mtime_ns
            os.utime(f"{DIR}/{f}", ns=(t, t))
    manifest.dump(STAMP, dict(converter=CONVERTER, pictures={rel(p): h for p, h in pics.items()}, whole={rel(p): h for p, h in pictures(True).items()},
                              copies={f: dict(zip(("from", "data", "alpha"), (rel(o[0]), *o[1:])), sha256=now[f"{DIR}/{f}"], bytes=os.path.getsize(f"{DIR}/{f}")) for o, f in have.items()}))
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda q: keep(q[0][0], pics[q[0][0]], q[0][1:], q[1], now[f"{DIR}/{q[1]}"]), have.items()))
    return pics, made, fetched


if __name__ == "__main__":
    from render.assemble import MASTER, open_master
    open_master()
    with manifest.lock("texcache"):
        pics, made, fetched = refresh(MASTER)
        left = stale(pics) + strays()
    if left:
        raise RuntimeError(f"not in order after all: {left[:5]}")
    size = sum(os.path.getsize(f"{DIR}/{f}") for f in on_disk()) / 1e9
    print(f"[tx] {len(pics)} pictures, {made} copies converted, {fetched} from the store, {size:.2f} GB; {len(pictures(True))} read whole", flush=True)
