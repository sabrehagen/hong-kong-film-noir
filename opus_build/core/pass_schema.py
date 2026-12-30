"""What the passes of a rendered frame mean, and which frame a file says it is.

Kept apart from the probe (core/patches.py) on purpose: whoever builds the sheets, links them, renders them or asks for them reads the numbers here, so the way a
picture is questioned can change without a single library going out of date. No bpy, no project imports, OpenImageIO only when a file is really opened.

Every OpenEXR part of a frame carries hkFrameSHA256: the sha256 of the complete key the frame was rendered from. A sidecar can be copied or written again; the
number inside the picture cannot be changed without changing the picture's own checksum. Pictures rendered before that have none, and never get one afterwards.
"""
import concurrent.futures as cf, contextlib, hashlib, json, os, re

PASS_SCHEMA_VERSION = 1                                       # up by one when the order below or the meaning of a pass changes: every EXR is out of date then
DICED = ("ROAD_asphalt", "KERB_hero", "HOME_spall", "INT_tabletop", "DOOR_paint")
DICED_INDEX = {name: i for i, name in enumerate(DICED, 1)}    # object index in the EXR; 0 is everything else
EXR_KEY_ATTR = "hkFrameSHA256"
UNDATED = "1970:01:01 00:00:00"                               # for a file without any date: never the clock on the wall
_KEY = re.compile(r"[0-9a-f]{64}")


def frame_key_sha256(payload):
    """sha256 over the canonical JSON of everything a frame depends on. The same number for a payload in memory and one read back from a sidecar."""
    if not isinstance(payload, dict) or not payload:
        raise ValueError("a frame key is made from a filled dict")
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@contextlib.contextmanager
def _threads(oiio, n):
    """n threads for OpenImageIO and OpenEXR in here, whatever it was before afterwards."""
    old = {k: oiio.get_int_attribute(k) for k in ("threads", "exr_threads")}
    try:
        for k in old:
            oiio.attribute(k, n)
        yield
    finally:
        for k, v in old.items():
            oiio.attribute(k, v)


def _parts(path, pixels=True):
    """[(header, pixels in the format they are stored in)] of every part of an EXR."""
    import OpenImageIO as oiio
    f, out = oiio.ImageInput.open(path), []
    if f is None:
        raise IOError(f"{path}: {oiio.geterror()}")
    try:
        while f.seek_subimage(len(out), 0):
            sp = oiio.ImageSpec(f.spec())
            if sp.format.basetype not in (oiio.HALF, oiio.FLOAT) or sp.channelformats:
                raise IOError(f"{path}: part {len(out)} is neither all half nor all float")
            a = f.read_image(len(out), 0, 0, sp.nchannels, sp.format) if pixels else None
            if pixels and a is None:
                raise IOError(f"{path}: part {len(out)}: {f.geterror()}")
            out.append((sp, a))
    finally:
        f.close()
    if not out or len(out) != out[0][0].get_int_attribute("oiio:subimages", 1):
        raise IOError(f"{path}: {len(out)} parts can be read, the header promises {out[0][0].get_int_attribute('oiio:subimages', 1) if out else 'some'}")
    return out


def _layout(sp):
    return sp.width, sp.height, sp.x, sp.y, sp.full_x, sp.full_y, sp.full_width, sp.full_height, str(sp.format), tuple(sp.channelnames)


def _header(sp):
    return {a.name: (str(a.type), a.value) for a in sp.extra_attribs if a.name not in (EXR_KEY_ATTR, "DateTime")}


def _bits(a):
    return a.view(f"u{a.itemsize}")                           # as whole numbers: NaN equals itself and -0 is not 0


def _file_sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _sync(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def stamp_exr_header(exr_path, frame_key, *, threads=8):
    """Write `frame_key` into the header of every part of the EXR, prove on the new file that nothing else has changed, then put it in the place of the old one. The same picture and key give the same bytes every time.

    Raises, and leaves the file as it was, if anything differs or if the picture already belongs to another key. Returns {"frame_key_sha256", "exr_sha256", "parts"}."""
    import OpenImageIO as oiio
    if not isinstance(frame_key, str) or not _KEY.fullmatch(frame_key):
        raise ValueError(f"not a frame key: {frame_key!r}")
    path = os.path.abspath(os.fspath(exr_path))
    d, b = os.path.split(path)
    tmp = f"{d}/.{b.lstrip('.').removesuffix('.exr')}.{os.getpid()}.hk.tmp.exr"      # render/final.sh sweeps .f*.tmp.exr after a killed run
    try:
        with cf.ThreadPoolExecutor(2) as side, _threads(oiio, threads):
            old = _parts(path)
            first = next((sp.get_string_attribute("Date") for sp, _ in old if sp.get_string_attribute("Date")), UNDATED)      # Blender dates the first part only
            new = []
            for n, (sp, _) in enumerate(old):
                was = sp.get_string_attribute(EXR_KEY_ATTR)
                if was not in ("", frame_key):
                    raise ValueError(f"{path}: part {n} was rendered from key {was}: a picture is never given another one")
                q = oiio.ImageSpec(sp)
                q.attribute(EXR_KEY_ATTR, frame_key)
                q.attribute("DateTime", sp.get_string_attribute("Date") or sp.get_string_attribute("DateTime") or first)      # left out, OpenImageIO writes the present second and no two copies are alike
                new.append(q)
            out = oiio.ImageOutput.create(tmp)
            if out is None or not out.open(tmp, tuple(new)):
                raise IOError(f"{tmp}: {out.geterror() if out else oiio.geterror()}")
            try:
                for n, (_, a) in enumerate(old):
                    if (n and not out.open(tmp, new[n], "AppendSubimage")) or not out.write_image(a):
                        raise IOError(f"{tmp}: part {n}: {out.geterror()}")
            finally:
                shut = out.close()
            if not shut:
                raise IOError(f"{tmp}: {out.geterror()}")
            disk, sha = side.submit(_sync, tmp), side.submit(_file_sha, tmp)      # both run beside the check below; the new file moves only when all three are through
            got = _parts(tmp)
            if len(got) != len(old):
                raise IOError(f"{path}: {len(old)} parts went in, {len(got)} came out")
            for n, ((s0, a0), (s1, a1), q) in enumerate(zip(old, got, new)):
                bad = [k for k in (EXR_KEY_ATTR, "DateTime") if s1.get_string_attribute(k) != q.get_string_attribute(k)]
                bad += ["layout"] * (_layout(s0) != _layout(s1)) + ["header"] * (_header(s0) != _header(s1))
                bad += ["pixels"] * (a0.dtype != a1.dtype or a0.shape != a1.shape or not (_bits(a0) == _bits(a1)).all())
                if bad:
                    raise IOError(f"{path}: part {n} did not survive the new header: {', '.join(bad)}")
            disk.result(); sha = sha.result()
        os.chmod(tmp, os.stat(path).st_mode & 0o7777)
        os.replace(tmp, path)
        _sync(d)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return {"frame_key_sha256": frame_key, "exr_sha256": sha, "parts": len(old)}


def verify_exr_header(exr_path, expected_key=None):
    """Read the headers alone (a few milliseconds) and say which key the picture was rendered from: {"ok", "frame_key_sha256" (None without one), "parts"}. Parts that disagree raise, and so does,
    once `expected_key` is given, any picture that does not carry exactly that key in every part."""
    path = os.fspath(exr_path)
    keys = [sp.get_string_attribute(EXR_KEY_ATTR) for sp, _ in _parts(path, pixels=False)]
    if len(set(keys)) != 1 or (keys[0] and not _KEY.fullmatch(keys[0])):
        raise ValueError(f"{path}: the parts do not agree on one frame key: {keys}")
    if expected_key is not None and keys[0] != expected_key:
        raise ValueError(f"{path}: rendered from key {keys[0] or 'unknown'}, wanted {expected_key}")
    return {"ok": bool(keys[0]), "frame_key_sha256": keys[0] or None, "parts": len(keys)}
