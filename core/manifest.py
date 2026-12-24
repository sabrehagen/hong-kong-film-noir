"""Unified render provenance manifest, atomic frame locking, and EXR verification.
Single source of truth imported by both render/dual_gpu_render.py and render/gpu_worker.py.
"""
import os, sys, glob, json, time, hashlib, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXR_MAGIC = b"\x76\x2f\x31\x01"
_TMP_FRAME_RE = re.compile(r"^\.tmp_.+_f(\d{4})\.exr$")


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _blender_version_str():
    try:
        import bpy
        return ".".join(str(x) for x in bpy.app.version)
    except Exception:
        ver_dir = glob.glob(os.path.join(ROOT, "tools", "blender", "*.*"))
        return os.path.basename(sorted(ver_dir)[-1]) if ver_dir else "unknown"


def is_valid_exr(path, verify_decode=False, expected_shape=None):
    """Validate OpenEXR magic header and optionally verify full decodable RGB pixels via OpenImageIO."""
    if not os.path.isfile(path) or os.path.getsize(path) <= 10000:
        return False
    try:
        with open(path, "rb") as fh:
            if fh.read(4) != EXR_MAGIC:
                return False
    except OSError:
        return False
    if not verify_decode:
        return True
    try:
        sys.path.insert(0, os.path.join(ROOT, "post"))
        import exrio
        import numpy as np
        arr, _ = exrio.read(path)
        if arr is None or arr.ndim != 3 or arr.shape[2] != 3:
            return False
        if arr.shape[0] <= 0 or arr.shape[1] <= 0:
            return False
        if expected_shape is not None and (arr.shape[0], arr.shape[1]) != tuple(expected_shape):
            return False
        if not np.isfinite(arr).all():
            return False
        return True
    except Exception:
        return False


def acquire_lock(lock_p, tag):
    """Atomically create a non-empty lock file using temp-file + POSIX os.link().
    Because the content is flushed before linking into place, no concurrent worker can ever
    observe a zero-byte lock file.
    """
    pid = os.getpid()
    tmp_p = f"{lock_p}.creating.{pid}.{time.time_ns()}"
    try:
        with open(tmp_p, "wb") as fh:
            fh.write(f"{tag}:{pid}:{time.time():.3f}\n".encode())
            fh.flush()
            os.fsync(fh.fileno())
        os.link(tmp_p, lock_p)
        return True
    except FileExistsError:
        return False
    finally:
        if os.path.exists(tmp_p):
            try:
                os.remove(tmp_p)
            except OSError:
                pass


def lock_is_stale(lock_p, grace_s=6.0):
    """Return True only if lock file is older than grace_s and its owning PID is dead."""
    try:
        st = os.stat(lock_p)
        age = time.time() - st.st_mtime
        txt = open(lock_p).read().strip()
        if not txt:
            return age > grace_s
        parts = txt.split(":")
        pid = int(parts[1]) if len(parts) >= 2 else int(parts[-1])
        os.kill(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    except FileNotFoundError:
        return True
    except (OSError, ValueError):
        try:
            return (time.time() - os.stat(lock_p).st_mtime) > grace_s
        except OSError:
            return True


def cleanup_stale_locks_and_temps(out_dir):
    """Remove only dead-PID lock files and .tmp_*.exr files that do not belong to a live lock."""
    live_frames = set()
    for lp in glob.glob(os.path.join(out_dir, ".lock_f*")):
        if lock_is_stale(lp):
            try:
                os.remove(lp)
            except OSError:
                pass
        else:
            bn = os.path.basename(lp)
            if len(bn) >= 11 and bn.startswith(".lock_f"):
                live_frames.add(bn[7:11])
    for tp in glob.glob(os.path.join(out_dir, ".tmp_*")):
        bn = os.path.basename(tp)
        m = _TMP_FRAME_RE.match(bn)
        if m and m.group(1) in live_frames:
            continue
        try:
            if (time.time() - os.stat(tp).st_mtime) > 6.0:
                os.remove(tp)
        except OSError:
            pass


def build_manifest(spp, scale, device_mode, gpus=None):
    """Compute a complete SHA-256 build manifest covering published blends, core pipeline,
    camera/eye/luminance configs, post/render scripts, generated textures, HDRIs, and Blender version.
    """
    h = hashlib.sha256()
    pub_dir = os.path.join(ROOT, "publish")
    exact_hash_files = sorted(
        [os.path.join(pub_dir, f) for f in os.listdir(pub_dir) if f.endswith(".blend")]
        + [
            os.path.join(ROOT, "core", f)
            for f in ("camera.json", "eye.json", "luminance.json", "settings.py", "assemble.py", "bkit.py", "manifest.py")
        ]
        + [
            os.path.join(ROOT, "render", "gpu_worker.py"),
            os.path.join(ROOT, "post", "eye.py"),
        ]
        + glob.glob(os.path.join(ROOT, "assets", "hk_signs", "*.*"))
        + glob.glob(os.path.join(ROOT, "assets", "hk_street", "*.*"))
        + glob.glob(os.path.join(ROOT, "assets", "hdri", "*.*"))
    )
    entries = {}
    for p in exact_hash_files:
        if os.path.isfile(p):
            st = os.stat(p)
            digest = _sha256_file(p)
            rel = os.path.relpath(p, ROOT)
            entries[rel] = {"size": st.st_size, "sha256_16": digest}
            h.update(f"{rel}:{st.st_size}:{digest}\n".encode())

    # Fingerprint Poly Haven library texture files cleanly by path + size + mtime_ns
    ph_root = os.path.join(ROOT, "assets", "ph")
    ph_count = 0
    ph_h = hashlib.sha256()
    if os.path.isdir(ph_root):
        for dp, _, fns in sorted(os.walk(ph_root)):
            for fn in sorted(fns):
                if fn.lower().endswith((".jpg", ".jpeg", ".png", ".exr", ".hdr", ".blend")):
                    fp = os.path.join(dp, fn)
                    st = os.stat(fp)
                    rel = os.path.relpath(fp, ROOT)
                    ph_h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns}\n".encode())
                    ph_count += 1
    ph_digest = ph_h.hexdigest()[:16]
    h.update(f"assets/ph:{ph_count}:{ph_digest}\n".encode())

    bver = _blender_version_str()
    h.update(f"blender={bver}|spp={spp}|scale={scale}|device={device_mode}\n".encode())
    return {
        "hash": h.hexdigest()[:24],
        "blender_version": bver,
        "spp": int(spp),
        "scale": int(scale),
        "device": str(device_mode),
        "gpus": list(gpus) if gpus is not None else [],
        "ph_assets": {"count": ph_count, "fingerprint_16": ph_digest},
        "files": entries,
    }


def ensure_manifest(out_dir, spp, scale, device_mode, gpus=None, purge_on_mismatch=True):
    """Check and atomically write _manifest.json in out_dir, purging stale EXRs on mismatch."""
    os.makedirs(out_dir, exist_ok=True)
    manifest = build_manifest(spp, scale, device_mode, gpus=gpus)
    man_path = os.path.join(out_dir, "_manifest.json")
    purged = 0
    if os.path.isfile(man_path):
        try:
            prev = json.load(open(man_path))
        except Exception:
            prev = {}
        if prev.get("hash") != manifest["hash"] and purge_on_mismatch:
            print(f"MANIFEST CHANGED ({prev.get('hash')} -> {manifest['hash']}): purging stale EXRs in {out_dir}", flush=True)
            for p in glob.glob(os.path.join(out_dir, "f*.exr")):
                try:
                    os.remove(p)
                    purged += 1
                except OSError:
                    pass
    tmp_m = f"{man_path}.{os.getpid()}.tmp"
    with open(tmp_m, "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
    os.replace(tmp_m, man_path)
    return manifest, purged
