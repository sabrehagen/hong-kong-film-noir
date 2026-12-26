"""Unified render provenance manifest, atomic inode-safe frame locking, and EXR verification.
Single source of truth imported by both render/dual_gpu_render.py and render/gpu_worker.py.
"""
import os, sys, glob, json, time, hashlib, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER_BIN = os.path.join(ROOT, "tools", "blender", "blender")
EXR_MAGIC = b"\x76\x2f\x31\x01"
_TMP_FRAME_RE = re.compile(r"^\.tmp_.+_f(\d{4})\.exr$")
_VER_RE = re.compile(r"Blender\s+(\d+\.\d+\.\d+)")
_CACHED_BLENDER_VER = None


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def blender_version_str():
    """Return the exact Blender version string (e.g. '5.2.6') identically whether called from
    inside Blender (bpy) or from system Python (launcher)."""
    global _CACHED_BLENDER_VER
    if _CACHED_BLENDER_VER is not None:
        return _CACHED_BLENDER_VER
    try:
        import bpy
        _CACHED_BLENDER_VER = ".".join(str(x) for x in bpy.app.version)
        return _CACHED_BLENDER_VER
    except Exception:
        pass
    if os.path.isfile(BLENDER_BIN):
        try:
            out = subprocess.check_output([BLENDER_BIN, "--version"], text=True, timeout=10.0)
            m = _VER_RE.search(out)
            if m:
                _CACHED_BLENDER_VER = m.group(1)
                return _CACHED_BLENDER_VER
        except Exception:
            pass
    raise RuntimeError(f"Unable to determine Blender version from bpy or {BLENDER_BIN} --version")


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
    """Atomically create a non-empty lock file using temp-file + fsync + POSIX os.link().
    No concurrent worker can ever observe a zero-byte lock file."""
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
    """Return True ONLY if the lock file is older than grace_s AND its owning PID is dead/unparseable."""
    try:
        st = os.stat(lock_p)
        age = time.time() - st.st_mtime
        if age < grace_s:
            return False
        txt = open(lock_p).read().strip()
        if not txt:
            return True
        parts = txt.split(":")
        pid = int(parts[1]) if len(parts) >= 2 else int(parts[-1])
        os.kill(pid, 0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        try:
            return (time.time() - os.stat(lock_p).st_mtime) >= grace_s
        except OSError:
            return False


def try_reclaim_stale_lock(lock_p, tag, grace_s=6.0):
    """Race-safe stale-lock reclamation: atomically rename-aside the verified stale lock inode
    only if its inode hasn't changed, then immediately acquire a fresh lock via os.link().
    Never unlinks a newly acquired live lock belonging to another worker!"""
    try:
        st0 = os.stat(lock_p)
    except FileNotFoundError:
        return acquire_lock(lock_p, tag)
    if not lock_is_stale(lock_p, grace_s=grace_s):
        return False
    # Re-verify inode right before moving aside so a concurrent replacement is never unlinked
    reclaim_p = f"{lock_p}.reclaim.{os.getpid()}.{time.time_ns()}"
    try:
        st1 = os.stat(lock_p)
        if st1.st_ino != st0.st_ino or not lock_is_stale(lock_p, grace_s=grace_s):
            return False
        os.rename(lock_p, reclaim_p)
        # Confirm we actually moved the exact stale inode, not a brand-new live lock
        st_moved = os.stat(reclaim_p)
        if st_moved.st_ino != st0.st_ino:
            # Unexpected swap: restore immediately if lock_p is absent and bail
            try:
                os.link(reclaim_p, lock_p)
            except OSError:
                pass
            return False
        os.remove(reclaim_p)
    except (FileNotFoundError, OSError):
        if os.path.exists(reclaim_p):
            try:
                os.remove(reclaim_p)
            except OSError:
                pass
        return False
    return acquire_lock(lock_p, tag)


def cleanup_stale_locks_and_temps(out_dir, grace_s=6.0):
    """Remove only dead-PID lock files (past grace_s) and .tmp_*.exr files that do not belong to a live lock."""
    live_frames = set()
    for lp in glob.glob(os.path.join(out_dir, ".lock_f*")):
        if ".creating." in lp or ".reclaim." in lp:
            continue
        if lock_is_stale(lp, grace_s=grace_s):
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
            if (time.time() - os.stat(tp).st_mtime) > grace_s:
                os.remove(tp)
        except OSError:
            pass


def build_manifest(spp, scale, device_mode, gpus=None):
    """Compute a complete SHA-256 build manifest covering published blends, ALL imported core
    modules, camera/eye/luminance configs, post/render scripts, ALL generated textures in
    assets/tex/**, HDRIs, Poly Haven asset fingerprint, and exact Blender version."""
    h = hashlib.sha256()
    pub_dir = os.path.join(ROOT, "publish")
    core_files = [
        "camera.json", "eye.json", "luminance.json",
        "layout.py", "ground.py", "check.py", "settings.py",
        "assemble.py", "bkit.py", "manifest.py",
    ]
    tex_files = []
    tex_root = os.path.join(ROOT, "assets", "tex")
    if os.path.isdir(tex_root):
        for dp, _, fns in sorted(os.walk(tex_root)):
            for fn in sorted(fns):
                if fn.lower().endswith((".png", ".jpg", ".jpeg", ".exr", ".hdr", ".tif", ".tiff")):
                    tex_files.append(os.path.join(dp, fn))
    exact_hash_files = sorted(
        [os.path.join(pub_dir, f) for f in os.listdir(pub_dir) if f.endswith(".blend")]
        + [os.path.join(ROOT, "core", f) for f in core_files]
        + [
            os.path.join(ROOT, "render", "gpu_worker.py"),
            os.path.join(ROOT, "post", "eye.py"),
            os.path.join(ROOT, "post", "adapt.py"),
        ]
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

    # Exact SHA-256 digest over all generated sign/street textures in assets/tex/**
    tex_h = hashlib.sha256()
    for fp in tex_files:
        st = os.stat(fp)
        d16 = _sha256_file(fp)
        rel = os.path.relpath(fp, ROOT)
        tex_h.update(f"{rel}:{st.st_size}:{d16}\n".encode())
    tex_digest = tex_h.hexdigest()[:16]
    h.update(f"assets/tex:{len(tex_files)}:{tex_digest}\n".encode())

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

    bver = blender_version_str()
    h.update(f"blender={bver}|spp={spp}|scale={scale}|device={device_mode}\n".encode())
    return {
        "hash": h.hexdigest()[:24],
        "blender_version": bver,
        "spp": int(spp),
        "scale": int(scale),
        "device": str(device_mode),
        "gpus": list(gpus) if gpus is not None else [],
        "generated_tex": {"count": len(tex_files), "sha256_16": tex_digest},
        "ph_assets": {"count": ph_count, "fingerprint_16": ph_digest},
        "files": entries,
    }


def ensure_manifest(out_dir, spp, scale, device_mode, gpus=None, purge_on_mismatch=True):
    """Coordinate via directory-level .manifest.lock, check/write _manifest.json atomically,
    and purge stale EXRs on mismatch only when no live frame locks are active."""
    os.makedirs(out_dir, exist_ok=True)
    mlock = os.path.join(out_dir, ".manifest.lock")
    acquired = False
    for _ in range(30):
        if acquire_lock(mlock, "manifest") or try_reclaim_stale_lock(mlock, "manifest", grace_s=6.0):
            acquired = True
            break
        time.sleep(0.2)
    if not acquired:
        raise RuntimeError(f"Could not acquire directory manifest lock {mlock}")
    try:
        manifest = build_manifest(spp, scale, device_mode, gpus=gpus)
        man_path = os.path.join(out_dir, "_manifest.json")
        purged = 0
        if os.path.isfile(man_path):
            try:
                prev = json.load(open(man_path))
            except Exception:
                prev = {}
            if prev.get("hash") != manifest["hash"] and purge_on_mismatch:
                live_locks = [
                    lp for lp in glob.glob(os.path.join(out_dir, ".lock_f*"))
                    if not lock_is_stale(lp, grace_s=6.0)
                ]
                if live_locks:
                    raise RuntimeError(f"Refusing to purge {out_dir} while {len(live_locks)} live worker locks exist")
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
    finally:
        if os.path.exists(mlock):
            try:
                os.remove(mlock)
            except OSError:
                pass
