#!/usr/bin/env python3
"""Bootstrap every external CC0/PDM asset for a fresh clone of hong-kong-film-noir.

Usage:
    python3 scripts/fetch_assets.py              # download missing files & verify SHA-256
    python3 scripts/fetch_assets.py --check      # offline SHA-256 check of all locked assets + tools
    python3 scripts/fetch_assets.py --skip-audio # skip audio/cc0_library/
    python3 scripts/fetch_assets.py --skip-r12   # skip opus_build/core/fetch.py
    python3 scripts/fetch_assets.py --enrich-lock  # pin length & SHA-256 of archives the lock knows only by their contents

Reads:
  - assets/bootstrap.lock.json  (Poly Haven models/textures/HDRI, AmbientCG packs, audio/cc0_library/)
  - opus_build/core/fetch.py    (267 SHA-256 locked R12+ CC0 textures, models, MakeHuman & museum art)

Stdlib only. Every download is checked against the length and SHA-256 in the lock before it gets its name or is opened.
An archive with a path out of itself, a link or two members for one file is refused whole; of the others only the locked
files are unpacked, to a private folder, and installed once each of them has its locked SHA-256. Nothing downloaded is ever
executed, and nothing but --enrich-lock writes the lock.
"""
import argparse
import concurrent.futures as cf
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LOCK = REPO / "assets" / "bootstrap.lock.json"
sys.path.insert(0, str(REPO / "opus_build"))
from core import fetch, vendor  # noqa: E402  the same rules for both locks, the same Blender for every script


@contextlib.contextmanager
def download(url: str, dst: Path, spec: dict | None = None, retries: int = 3):
    """core/fetch.py download(), tried again when the network (not the content) is at fault."""
    for attempt in range(1, retries + 1):
        got = fetch.download(url, str(dst), spec)
        try:
            tmp = got.__enter__()
            break
        except OSError as err:
            if attempt == retries:
                raise RuntimeError(f"Failed downloading {url}: {err}") from err
            time.sleep(2 * attempt)
    try:
        yield tmp
    finally:
        got.__exit__(None, None, None)


def fetch_direct(root: Path, rel: str, spec: dict) -> tuple[str, str]:
    dst = root / rel
    if fetch.is_locked(dst, spec):
        return ("ok", rel)
    with download(spec["url"], dst, spec) as tmp:
        os.replace(tmp, dst)
    return ("fetched", rel)


def unpack_wanted(archive: str, wanted: dict[str, dict], into: str) -> None:
    """The locked files of an archive, by base name, each with its locked length and SHA-256."""
    with zipfile.ZipFile(archive) as zf:
        for info, base in fetch.safe(zf, lambda n: os.path.basename(n) if os.path.basename(n) in wanted else None):
            with zf.open(info) as src, open(os.path.join(into, base), "xb") as dst:
                shutil.copyfileobj(src, dst)
    bad = [fn for fn, m in wanted.items() if not fetch.is_locked(os.path.join(into, fn), m)]
    if bad:
        raise RuntimeError(f"{archive}: missing or not the locked files: {bad}")


def fetch_zip_pack(root: Path, rel_dir: str, spec: dict) -> tuple[str, str]:
    out_dir = root / rel_dir
    wanted: dict[str, dict] = spec["files"]
    if all(fetch.is_locked(out_dir / fn, m) for fn, m in wanted.items()):
        return ("ok", rel_dir)
    if not {"bytes", "sha256"} <= set(spec):
        raise RuntimeError(f"{rel_dir}: its archive has no length and SHA-256 in {LOCK.name}, so it is not opened (--enrich-lock pins them)")
    out_dir.mkdir(parents=True, exist_ok=True)
    with download(spec["url"], out_dir / "pack.zip", spec) as archive, tempfile.TemporaryDirectory(prefix=".unpack.", dir=out_dir) as td:
        unpack_wanted(archive, wanted, td)
        for fn in wanted:
            os.replace(os.path.join(td, fn), out_dir / fn)
    return ("fetched", rel_dir)


def enrich_lock(root: Path, workers: int) -> None:
    """Pin the archives themselves. Each is fetched to a temporary folder and opened there; it counts only if every file the lock names in it
    has its locked SHA-256, in the archive and where it is installed. All of them or none: installed files are read, never written."""
    lock = json.loads(LOCK.read_text())
    todo = {k: v for k, v in lock["zips"].items() if not {"bytes", "sha256"} <= set(v)}

    def pin(item):
        rel_dir, spec = item
        bad = [fn for fn, m in spec["files"].items() if not fetch.is_locked(root / rel_dir / fn, m)]
        if bad:
            raise RuntimeError(f"{rel_dir}: installed files are not the locked ones: {bad}")
        with tempfile.TemporaryDirectory(prefix="hk_zip_") as td, download(spec["url"], Path(td) / "pack.zip") as archive:
            os.mkdir(f"{td}/files")
            unpack_wanted(archive, spec["files"], f"{td}/files")
            return rel_dir, {"bytes": os.path.getsize(archive), "sha256": fetch.sha(archive)}

    with cf.ThreadPoolExecutor(workers) as ex:
        for rel_dir, outer in ex.map(pin, sorted(todo.items())):
            lock["zips"][rel_dir].update(outer)
            print(f"[bootstrap] {rel_dir}: archive {outer['bytes']} bytes, {outer['sha256']}", flush=True)
    if todo:
        tmp = LOCK.with_name(f"{LOCK.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(lock, indent=1, sort_keys=True))
        os.replace(tmp, LOCK)
    print(f"[bootstrap] {len(todo)} archives pinned, {len(lock['zips']) - len(todo)} were already")


def check_locked(root: Path, lock: dict, skip_audio: bool) -> list[str]:
    bad = [f"archive without length and SHA-256 in the lock: {d}" for d, spec in lock["zips"].items() if not {"bytes", "sha256"} <= set(spec)]
    checks = []
    for rel, spec in lock["files"].items():
        if skip_audio and rel.startswith("audio/"):
            continue
        checks.append((rel, root / rel, spec["bytes"], spec["sha256"]))
    for rel_dir, spec in lock["zips"].items():
        for fn, m in spec["files"].items():
            rel = f"{rel_dir}/{fn}"
            checks.append((rel, root / rel, m["bytes"], m["sha256"]))

    def verify_one(item):
        rel, p, want_bytes, want_sha = item
        if not p.exists():
            return f"missing: {rel}"
        if not fetch.is_locked(p, {"bytes": want_bytes, "sha256": want_sha}):
            return f"mismatch: {rel}"
        return None

    with cf.ThreadPoolExecutor(16) as ex:
        for err in ex.map(verify_one, checks):
            if err:
                bad.append(err)
    return bad


def check_tools(root: Path) -> None:
    try:
        print(f"[tools] blender: {vendor.blender()}")
    except RuntimeError as err:
        print(f"[tools] WARNING: {err}")
    mpfb_local = root / "opus_build" / "assets" / "mpfb" / "base.obj"
    mpfb_ext = next((p for p in (Path.home() / f".config/blender/{v}/extensions/user_default/mpfb/data" for v in ("5.3", "5.2")) if p.is_dir()), None)
    if mpfb_local.exists():
        print(f"[tools] mpfb: vendored ({mpfb_local})")
    elif mpfb_ext:
        print(f"[tools] mpfb: extension installed ({mpfb_ext})")
    else:
        print("[tools] WARNING: MPFB2 Blender extension not found (install from https://extensions.blender.org/add-ons/mpfb/)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch or verify all external CC0/PDM assets for hong-kong-film-noir.")
    ap.add_argument("--check", action="store_true", help="Offline SHA-256 verification only (no downloads)")
    ap.add_argument("--root", type=Path, default=REPO, help="Target repository root (default: this checkout)")
    ap.add_argument("--skip-audio", action="store_true", help="Skip audio/cc0_library/")
    ap.add_argument("--skip-r12", action="store_true", help="Skip opus_build/core/fetch.py")
    ap.add_argument("--workers", type=int, default=8, help="Concurrent download workers")
    ap.add_argument("--enrich-lock", action="store_true", help="Pin length & SHA-256 of archives that have none, after checking what is in them")
    ap.add_argument("--only", nargs="*", help="Only fetch/check keys starting with these prefixes (for testing)")
    args = ap.parse_args()

    if args.enrich_lock:
        enrich_lock(args.root, args.workers)
        return
    lock = json.loads(LOCK.read_text())
    if args.only:
        prefixes = tuple(args.only)
        lock = {
            "files": {k: v for k, v in lock["files"].items() if k.startswith(prefixes)},
            "zips": {k: v for k, v in lock["zips"].items() if k.startswith(prefixes)},
        }

    total_files = sum(1 for k in lock["files"] if not (args.skip_audio and k.startswith("audio/")))
    total_zips = len(lock["zips"])
    total_zip_maps = sum(len(v["files"]) for v in lock["zips"].values())

    if args.check:
        bad = check_locked(args.root, lock, args.skip_audio)
        if bad:
            sys.exit(f"[bootstrap] {len(bad)} missing/mismatched assets (first 8): {bad[:8]}\nRun: python3 scripts/fetch_assets.py")
        print(f"[bootstrap] {total_files} direct files + {total_zips} AmbientCG packs ({total_zip_maps} maps) verified as locked")
        if not args.skip_r12 and not args.only:
            subprocess.run([sys.executable, str(args.root / "opus_build" / "core" / "fetch.py"), "--check"], check=True)
        check_tools(args.root)
        return

    direct_jobs = [(rel, spec) for rel, spec in sorted(lock["files"].items()) if not (args.skip_audio and rel.startswith("audio/"))]
    zip_jobs = sorted(lock["zips"].items())
    fetched_f = fetched_z = 0

    with cf.ThreadPoolExecutor(args.workers) as ex:
        futs_f = [ex.submit(fetch_direct, args.root, rel, spec) for rel, spec in direct_jobs]
        futs_z = [ex.submit(fetch_zip_pack, args.root, rel, spec) for rel, spec in zip_jobs]
        for fut in cf.as_completed(futs_f):
            st, rel = fut.result()
            if st == "fetched":
                fetched_f += 1
                print(f"[bootstrap] fetched {rel}", flush=True)
        for fut in cf.as_completed(futs_z):
            st, rel = fut.result()
            if st == "fetched":
                fetched_z += 1
                print(f"[bootstrap] unpacked {rel}", flush=True)

    print(f"[bootstrap] shared+audio ready ({total_files} files [{fetched_f} new], {total_zips} packs [{fetched_z} new])")
    if not args.skip_r12 and not args.only:
        subprocess.run([sys.executable, str(args.root / "opus_build" / "core" / "fetch.py")], check=True)
    check_tools(args.root)


if __name__ == "__main__":
    main()
