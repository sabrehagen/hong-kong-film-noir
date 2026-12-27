"""Downloaded CC0 inputs: 4K scans, models and MakeHuman packs, fetched once over plain HTTPS from their publishers.

  python3 core/fetch.py            fetch what is missing, check everything against core/assets.lock.json

The files are large and stay out of git (assets/cc0_r12). The lock file is in git: address, licence and sha256 of each file,
so a fresh checkout ends up with the same bytes or stops. Archives are unpacked member by member: no absolute path, no "..",
only pictures and mesh text. Nothing that is downloaded is ever executed.
"""
import concurrent.futures as cf
import hashlib, json, os, sys, urllib.request, zipfile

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


def get(url, dst):
    if os.path.exists(dst):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = f"{dst}.{os.getpid()}.tmp"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(tmp, "wb") as f:
        while b := r.read(1 << 20):
            f.write(b)
    os.replace(tmp, dst)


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


def unpack(z, into):
    with zipfile.ZipFile(z) as f:
        for i in f.infolist():
            n = os.path.normpath(i.filename)
            if i.is_dir() or n.startswith(("/", "..")) or not n.lower().endswith(KEEP):
                continue
            dst = os.path.join(into, n)
            if not os.path.exists(dst) or os.path.getsize(dst) != i.file_size:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with f.open(i) as a, open(dst + ".tmp", "wb") as b:
                    b.write(a.read())
                os.replace(dst + ".tmp", dst)


def members(z):
    """One digest over everything unpacked from an archive: names and bytes."""
    d, h = os.path.dirname(z), hashlib.sha256()
    for r, _, fs in sorted(os.walk(d)):
        for f in sorted(fs):
            p = os.path.join(r, f)
            if p != z:
                h.update(os.path.relpath(p, d).encode() + bytes.fromhex(sha(p)))
    return h.hexdigest()


def check():
    """No network: every locked file is there, every byte of it and of what was unpacked from it is as locked."""
    old = json.load(open(LOCK))
    with cf.ThreadPoolExecutor(16) as ex:
        bad = [k for k, ok in zip(old, ex.map(lambda k: os.path.exists(f"{OUT}/{k}") and sha(f"{OUT}/{k}") == old[k]["sha256"] and ("members" not in old[k] or members(f"{OUT}/{k}") == old[k]["members"]), old)) if not ok]
    if bad:
        sys.exit(f"[fetch] missing or changed: {bad[:8]} ... run core/fetch.py")
    print(f"[fetch] {len(old)} files as locked")


def main():
    old = json.load(open(LOCK)) if os.path.exists(LOCK) else {}
    if old and all(os.path.exists(f"{OUT}/{k}") for k in old):
        jobs = [(v["url"], k) for k, v in old.items()]
    else:
        jobs = [(f"https://ambientcg.com/get?file={a}_4K-PNG.zip", f"ambientcg/{a}/pack.zip") for a in AMBIENT]
        jobs += [(f"https://files.makehumancommunity.org/asset_packs/{m}.zip", f"makehuman/{m.split('/')[0]}/pack.zip") for m in MAKEHUMAN]
        with cf.ThreadPoolExecutor(8) as ex:
            jobs += [j for r in ex.map(lambda f: f[0](f[1]), [(texture, t) for t in TEX] + [(model, m) for m in MODELS]) for j in r]
    jobs += [j for j in ((f"https://openaccess-cdn.clevelandart.org/{a}/{a}_print.jpg", f"museum/{n}.jpg") for n, a in MUSEUM.items()) if j[1] not in old]
    with cf.ThreadPoolExecutor(10) as ex:
        list(ex.map(lambda j: get(j[0], f"{OUT}/{j[1]}"), jobs))
    for _, k in jobs:
        if k in old and sha(f"{OUT}/{k}") != old[k]["sha256"]:      # nothing is unpacked from an archive that is not the locked one
            sys.exit(f"[fetch] {k} is not the file in core/assets.lock.json")
        if k.endswith("pack.zip"):
            unpack(f"{OUT}/{k}", os.path.dirname(f"{OUT}/{k}"))
    lock = {k: dict(url=u, licence="CC0-1.0", bytes=os.path.getsize(f"{OUT}/{k}"), sha256=sha(f"{OUT}/{k}")) for u, k in sorted(jobs, key=lambda j: j[1])}
    for k in lock:
        if k.endswith("pack.zip"):
            lock[k]["members"] = members(f"{OUT}/{k}")
    bad = [k for k, v in old.items() if lock.get(k, v)["sha256"] != v["sha256"]]
    if bad:
        sys.exit(f"[fetch] these files are not the ones in core/assets.lock.json: {bad}")
    if lock != old:
        with open(LOCK + ".tmp", "w") as f:
            json.dump(lock, f, indent=1)
        os.replace(LOCK + ".tmp", LOCK)
    print(f"[fetch] {len(lock)} files, {sum(v['bytes'] for v in lock.values()) / 1e9:.2f} GB, all as locked")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
