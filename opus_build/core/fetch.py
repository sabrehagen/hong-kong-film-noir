"""Downloaded CC0 inputs: 4K scans, models and MakeHuman packs, fetched once over plain HTTPS from their publishers.

  python3 core/fetch.py            fetch what is missing or damaged; everything ends up as core/assets.lock.json says, or the script stops
  python3 core/fetch.py --check    no network: is everything there, byte for byte?
  python3 core/fetch.py --relock   after TEX, MODELS, ... below have changed: ask the publishers for what is new and write it into the lock

The files are large and stay out of git (assets/cc0_r12). The lock file is in git: address, licence, length and sha256 of each file, so a fresh checkout ends up with the same bytes or stops. Only --relock writes it.
A download counts once its length and checksum are the locked ones, and not before: until then it has no name and no archive is opened. An archive with an absolute path, a "..", a link or two members for one file is
refused whole; of the others only pictures and mesh text are unpacked, into a folder of their own, and moved into place when all of it together has the locked checksum. Nothing that is downloaded is ever executed.
"""
import concurrent.futures as cf
import contextlib, hashlib, json, os, shutil, stat, sys, tempfile, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + "/assets/cc0_r12"
LOCK = ROOT + "/core/assets.lock.json"
UA = {"User-Agent": "asset-fetch/1.0"}
KEEP = (".png", ".jpg", ".exr", ".obj", ".mhclo", ".mhmat", ".txt", ".thumb")

# Poly Haven 4K scans: {id: maps}; diffuse and roughness are 8 bit anyway (jpg), heights and normals come as float EXR
TEX = {k: ("Diffuse", "Displacement", "nor_gl", "Rough") for k in
       ("asphalt_07", "gravel_concrete_03", "wood_peeling_paint_weathered", "herringbone_parquet", "denim_fabric_06", "fabric_leather_01", "lacquered_cherry_wood", "rosewood_veneer1")}
MODELS = {**{k: "4k" for k in ("chinese_armchair", "chinese_stool", "chinese_screen_panels", "brass_pot_02", "throw_pillows_01", "exterior_aircon_unit", "rollershutter_door", "fire_hydrant")},      # stand close to the lens
          **{k: "2k" for k in ("potted_plant_01", "propane_tank", "korean_public_payphone_01", "plastic_monobloc_chair_01", "metal_stool_01", "modular_fire_escape", "utility_box_01",
                               "old_tyre", "cardboard_box_01")}, "decorative_book_set_01": "1k"}
AMBIENT = ("Road013A", "Wallpaper002B", "Leather034C")
MUSEUM = {"scroll": "1985.71.4", "landscape": "1962.157.3", "landscape_nook": "1955.37.8", "lace": "1919.732"}      # The Cleveland Museum of Art, Open Access (CC0): three Qing ink landscapes and a piece of Spanish bobbin lace, by accession number
MAKEHUMAN = ("makehuman_system_assets/makehuman_system_assets_cc0", "pants01/pants01_cc0", "suits01/suits01_cc0", "suits02/suits02_cc0")      # photographed skins, and garments cut for the same body (core/garments.py)


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def is_locked(p, v):
    return os.path.isfile(p) and os.path.getsize(p) == v["bytes"] and sha(p) == v["sha256"]


@contextlib.contextmanager
def download(url, dst, v=None):
    """The bytes behind `url` under a private name beside `dst`, gone again afterwards unless moved. With `v`, only if length and sha256 are the ones in it: the network is never trusted to have stopped at the right place."""
    if not url.startswith("https://"):
        raise RuntimeError(f"{url}: not https")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = f"{dst}.{os.getpid()}.tmp"
    try:
        n, h = 0, hashlib.sha256()
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(tmp, "wb") as f:
            while b := r.read(1 << 20):
                n += len(b)
                if v and n > v["bytes"]:
                    break
                h.update(b); f.write(b)
            told = r.headers.get("Content-Length")
        if told and n < int(told) and not (v and n > v["bytes"]):
            raise ConnectionError(f"{url} broke off after {n} of {told} bytes")
        if v and (n, h.hexdigest()) != (v["bytes"], v["sha256"]):
            raise RuntimeError(f"{url} is not the locked file ({n} bytes, {v['bytes']} wanted; {h.hexdigest()[:12]}, {v['sha256'][:12]} wanted)")
        yield tmp
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def api(name):
    with urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{name}", headers=UA), timeout=60) as r:
        return json.load(r)


def texture(name):
    d, out = api(name), []
    for m in TEX[name]:
        q = d[m]["4k"]
        q = q["exr"] if m in ("Displacement", "nor_gl") else q["jpg"]
        out.append((q["url"], f"polyhaven/{name}/{os.path.basename(q['url'])}"))
    return out


def model(name):
    r = MODELS[name]
    q = api(name)["blend"][r]["blend"]
    return [(q["url"], f"models/{name}/{name}_{r}.blend")] + [(v["url"], f"models/{name}/{k}") for k, v in q["include"].items()]


def safe(f, pick):
    """[(member, relative path to unpack it to)] of an open archive; `pick` names that path, or None to leave the member where it is. Raises if any member, wanted or not, tries to be anything but a plain file
    or folder below its archive, or if two of them want to be the same file (upper and lower case alike)."""
    out, seen = [], set()
    for i in f.infolist():
        n, kind = i.filename, stat.S_IFMT(i.external_attr >> 16)
        if n.startswith("/") or "\\" in n or ":" in n.split("/")[0] or ".." in n.split("/") or "\0" in i.orig_filename or kind not in (0, stat.S_IFREG, stat.S_IFDIR) or i.flag_bits & 1:
            raise RuntimeError(f"{f.filename}: refused, member {n!r} is a path out of the archive, a link or not a plain file")
        to = None if i.is_dir() else pick(os.path.normpath(n))
        if to is None:
            continue
        if to.lower() in seen:
            raise RuntimeError(f"{f.filename}: refused, two members for {to!r}")
        seen.add(to.lower())
        out.append((i, to))
    return out


def unpack(z, into):
    """Into an empty folder, never over anything."""
    with zipfile.ZipFile(z) as f:
        for i, to in safe(f, lambda n: n if n.lower().endswith(KEEP) else None):
            dst = os.path.join(into, to)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with f.open(i) as a, open(dst, "xb") as b:
                shutil.copyfileobj(a, b)


def contents(d, but=()):
    return sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs if os.path.join(r, f) not in but)


def members(z, d=None):
    """One digest over everything unpacked from an archive: names and bytes."""
    d, h = d or os.path.dirname(z), hashlib.sha256()
    for r, _, fs in sorted(os.walk(d)):
        for f in sorted(fs):
            p = os.path.join(r, f)
            if p != z:
                h.update(os.path.relpath(p, d).encode() + bytes.fromhex(sha(p)))
    return h.hexdigest()


def as_locked(k, v):
    p = f"{OUT}/{k}"
    return is_locked(p, v) and ("members" not in v or members(p) == v["members"])


def read_lock():
    """The lock, complete: a length, a checksum and an address for every file, a checksum over the members of every archive, and all that is asked for at the top of this file, no more and no less."""
    with open(LOCK) as f:
        lock = json.load(f)
    bad = [k for k, v in lock.items() if not {"url", "bytes", "sha256", "licence"} <= set(v) or k.endswith("pack.zip") != ("members" in v) or os.path.normpath(k) != k or k.startswith(("/", ".."))]
    have = {"/".join(k.split("/")[:2]) for k in lock}
    want = {f"polyhaven/{t}" for t in TEX} | {f"models/{m}" for m in MODELS} | {f"ambientcg/{a}" for a in AMBIENT} | {f"makehuman/{m.split('/')[0]}" for m in MAKEHUMAN} | {f"museum/{n}.jpg" for n in MUSEUM}
    if bad or have != want:
        sys.exit(f"[fetch] core/assets.lock.json is incomplete: {bad[:4] or sorted(have ^ want)[:4]}. New assets: core/fetch.py --relock")
    return lock


def check():
    """No network: every locked file is there, every byte of it and of what was unpacked from it is as locked."""
    old = read_lock()
    with cf.ThreadPoolExecutor(16) as ex:
        bad = [k for k, ok in zip(old, ex.map(lambda q: as_locked(*q), old.items())) if not ok]
    if bad:
        sys.exit(f"[fetch] missing or changed: {bad[:8]} ... run core/fetch.py")
    print(f"[fetch] {len(old)} files as locked")


def restore(k, v):
    """One file, or one archive and what is in it, exactly as locked. Raises before anything that is there now is touched."""
    p = f"{OUT}/{k}"
    if as_locked(k, v):
        return False
    with contextlib.nullcontext(p) if is_locked(p, v) else download(v["url"], p, v) as got:
        if "members" in v:
            d = os.path.dirname(p)
            with tempfile.TemporaryDirectory(prefix=".unpack.", dir=OUT) as new:
                unpack(got, new)
                if members(p, new) != v["members"]:
                    raise RuntimeError(f"{k}: the archive is the locked one, what is in it is not")
                extra = set(contents(d, (p, got))) - set(contents(new)) if os.path.isdir(d) else ()
                if extra:
                    raise RuntimeError(f"{d} holds files that are in no archive: {sorted(extra)[:4]}. Move them away first")
                for f in contents(new):
                    os.makedirs(os.path.dirname(f"{d}/{f}"), exist_ok=True)
                    os.replace(f"{new}/{f}", f"{d}/{f}")
        if got != p:
            os.replace(got, p)
    return True


def main():
    lock = read_lock()
    with cf.ThreadPoolExecutor(10) as ex:
        new = sum(ex.map(lambda q: restore(*q), lock.items()))
    print(f"[fetch] {len(lock)} files, {sum(v['bytes'] for v in lock.values()) / 1e9:.2f} GB, all as locked, {new} of them fetched or repaired")


def relock():
    """Write the lock for the lists at the top of this file. What is in it already stays as it is: a publisher who has changed a file has made another file, and that takes a person to accept."""
    old = json.load(open(LOCK)) if os.path.exists(LOCK) else {}
    jobs = [(f"https://ambientcg.com/get?file={a}_4K-PNG.zip", f"ambientcg/{a}/pack.zip") for a in AMBIENT]
    jobs += [(f"https://files.makehumancommunity.org/asset_packs/{m}.zip", f"makehuman/{m.split('/')[0]}/pack.zip") for m in MAKEHUMAN]
    jobs += [(f"https://openaccess-cdn.clevelandart.org/{a}/{a}_print.jpg", f"museum/{n}.jpg") for n, a in MUSEUM.items()]
    with cf.ThreadPoolExecutor(8) as ex:
        jobs += [j for r in ex.map(lambda f: f[0](f[1]), [(texture, t) for t in TEX] + [(model, m) for m in MODELS]) for j in r]
    lock = {}
    for u, k in sorted(jobs, key=lambda j: j[1]):
        p = f"{OUT}/{k}"
        if k in old:
            restore(k, old[k]); lock[k] = old[k]
            continue
        with download(u, p) as got:
            if k.endswith("pack.zip"):
                unpack(got, os.path.dirname(p))
            os.replace(got, p)
        lock[k] = dict(url=u, licence="CC0-1.0", bytes=os.path.getsize(p), sha256=sha(p), **(dict(members=members(p)) if k.endswith("pack.zip") else {}))
        print(f"[fetch] new in the lock: {k}")
    if lock != old:
        with open(LOCK + ".tmp", "w") as f:
            json.dump(lock, f, indent=1)
        os.replace(LOCK + ".tmp", LOCK)
    print(f"[fetch] {len(lock)} files locked, {len(set(old) - set(lock))} dropped")


if __name__ == "__main__":
    check() if "--check" in sys.argv else relock() if "--relock" in sys.argv else main()
