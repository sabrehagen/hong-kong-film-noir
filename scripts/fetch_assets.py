#!/usr/bin/env python3
"""Bootstrap every external CC0/PDM asset for a fresh clone of hong-kong-film-noir.

Usage:
    python3 scripts/fetch_assets.py              # download missing files & verify SHA-256
    python3 scripts/fetch_assets.py --check      # offline SHA-256 check of all locked assets + tools
    python3 scripts/fetch_assets.py --skip-audio # skip audio/cc0_library/
    python3 scripts/fetch_assets.py --skip-r12   # skip opus_build/core/fetch.py

Reads:
  - assets/bootstrap.lock.json  (Poly Haven models/textures/HDRI, AmbientCG packs, audio/cc0_library/)
  - opus_build/core/fetch.py    (267 SHA-256 locked R12+ CC0 textures, models, MakeHuman & museum art)

Stdlib only. Archives are unpacked member by member with path traversal checks and SHA-256
verification against the lock file; nothing downloaded is ever executed.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LOCK = REPO / "assets" / "bootstrap.lock.json"
UA = {"User-Agent": "hk-noir-bootstrap/1.0"}


def sha256(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(url: str, dst: Path, retries: int = 3) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f"{dst.name}.{os.getpid()}.tmp")
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=180) as resp, open(tmp, "wb") as out:
                while chunk := resp.read(1 << 20):
                    out.write(chunk)
            os.replace(tmp, dst)
            return
        except Exception as err:
            last_err = err
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed downloading {url}: {last_err}")


def fetch_direct(root: Path, rel: str, spec: dict) -> tuple[str, str]:
    dst = root / rel
    if dst.exists() and dst.stat().st_size == spec["bytes"] and sha256(dst) == spec["sha256"]:
        return ("ok", rel)
    download(spec["url"], dst)
    got = sha256(dst)
    if got != spec["sha256"]:
        dst.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 mismatch for {rel}: got {got}, expected {spec['sha256']}")
    return ("fetched", rel)


def fetch_zip_pack(root: Path, rel_dir: str, spec: dict) -> tuple[str, str]:
    out_dir = root / rel_dir
    wanted: dict[str, dict] = spec["files"]
    if all((out_dir / fn).exists() and (out_dir / fn).stat().st_size == m["bytes"] and sha256(out_dir / fn) == m["sha256"] for fn, m in wanted.items()):
        return ("ok", rel_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hk_zip_") as td:
        zpath = Path(td) / "pack.zip"
        download(spec["url"], zpath)
        extracted = set()
        with zipfile.ZipFile(zpath) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                norm = os.path.normpath(info.filename)
                if norm.startswith(("/", "..")):
                    continue
                base = os.path.basename(norm)
                if base not in wanted:
                    continue
                dst = out_dir / base
                tmp = dst.with_name(f"{base}.{os.getpid()}.tmp")
                with zf.open(info) as src, open(tmp, "wb") as dst_f:
                    shutil.copyfileobj(src, dst_f)
                os.replace(tmp, dst)
                extracted.add(base)
        missing = sorted(set(wanted) - extracted)
        if missing:
            raise RuntimeError(f"Archive {spec['url']} missing expected files: {missing}")
    for fn, m in wanted.items():
        got = sha256(out_dir / fn)
        if got != m["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch for {rel_dir}/{fn}: got {got}, expected {m['sha256']}")
    return ("fetched", rel_dir)


def check_locked(root: Path, lock: dict, skip_audio: bool) -> list[str]:
    bad: list[str] = []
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
        if p.stat().st_size != want_bytes or sha256(p) != want_sha:
            return f"mismatch: {rel}"
        return None

    with cf.ThreadPoolExecutor(16) as ex:
        for err in ex.map(verify_one, checks):
            if err:
                bad.append(err)
    return bad


def check_tools(root: Path) -> None:
    bl = os.environ.get("BLENDER_BIN") or next(
        (p for p in (str(root / "tools/blender/blender"), "/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender", shutil.which("blender")) if p and os.path.isfile(p)),
        None,
    )
    if bl:
        print(f"[tools] blender: {bl}")
    else:
        print("[tools] WARNING: Blender 5.3.1 not found on PATH or tools/blender/blender (install Blender 5.3.1 and set BLENDER_BIN)")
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
    ap.add_argument("--only", nargs="*", help="Only fetch/check keys starting with these prefixes (for testing)")
    args = ap.parse_args()

    lock = json.load(open(LOCK))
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
