"""Maximize dual RTX 4090 GPU throughput (+ optional CPU workers) for remaining 1800-frame EXR render.
Spawns `per_gpu` parallel Cycles OptiX workers on GPU 0 and `per_gpu` on GPU 1 (default 2 per GPU = 4 OptiX workers)
so GPU raytracing overlaps with Blender frame sync / OIDN / EXR I/O for near-100% dual-GPU utilization!

Usage:
  python3 render/dual_gpu_render.py --out render/frames --per-gpu 2 --spp 32 --scale 100
"""
import os, sys, time, glob, json, hashlib, subprocess, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.path.join(ROOT, "tools", "blender", "blender")
GPU_WORKER = os.path.join(ROOT, "render", "gpu_worker.py")
EXR_MAGIC = b"\x76\x2f\x31\x01"


def is_valid_exr(path):
    if not os.path.isfile(path) or os.path.getsize(path) <= 10000:
        return False
    try:
        with open(path, "rb") as fh:
            return fh.read(4) == EXR_MAGIC
    except OSError:
        return False


def lock_is_stale(lock_p):
    try:
        txt = open(lock_p).read().strip()
        pid = int(txt.split(":")[-1])
        os.kill(pid, 0)
        return False
    except (OSError, ValueError):
        return True


def build_manifest(spp, scale, gpus):
    h = hashlib.sha256()
    pub_dir = os.path.join(ROOT, "publish")
    files = sorted(
        [os.path.join(pub_dir, f) for f in os.listdir(pub_dir) if f.endswith(".blend")]
        + [os.path.join(ROOT, "core", f) for f in ("camera.json", "settings.py", "assemble.py", "luminance.json")]
    )
    entries = {}
    for p in files:
        if os.path.isfile(p):
            st = os.stat(p)
            fh_h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    fh_h.update(chunk)
            digest = fh_h.hexdigest()[:16]
            rel = os.path.relpath(p, ROOT)
            entries[rel] = {"size": st.st_size, "sha256_16": digest}
            h.update(f"{rel}:{st.st_size}:{digest}\n".encode())
    h.update(f"spp={spp}|scale={scale}|device=gpu\n".encode())
    return {"hash": h.hexdigest()[:24], "spp": spp, "scale": scale, "device": "gpu", "gpus": gpus, "files": entries}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(ROOT, "render", "frames"))
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int, default=1800)
    p.add_argument("--gpus", default="0,1")
    p.add_argument("--per-gpu", type=int, default=2)
    p.add_argument("--spp", type=int, default=32)
    p.add_argument("--scale", type=int, default=100)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    # Build-manifest provenance check: never mix stale EXRs from a different build into a production sequence!
    gpus = [g.strip() for g in args.gpus.split(",") if g.strip()]
    manifest = build_manifest(args.spp, args.scale, gpus)
    man_path = os.path.join(args.out, "_manifest.json")
    if os.path.isfile(man_path):
        prev = json.load(open(man_path))
        if prev.get("hash") != manifest["hash"]:
            print(f"MANIFEST CHANGED ({prev.get('hash')} -> {manifest['hash']}): purging stale EXRs in {args.out}", flush=True)
            for p in glob.glob(os.path.join(args.out, "f*.exr")):
                try:
                    os.remove(p)
                except OSError:
                    pass
    with open(man_path, "w") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)

    # Clean ONLY stale locks (dead PIDs) and partial tmp files — never delete live worker locks!
    for f in glob.glob(os.path.join(args.out, ".lock_f*")):
        if lock_is_stale(f):
            try:
                os.remove(f)
            except OSError:
                pass
    for f in glob.glob(os.path.join(args.out, ".tmp_*")):
        try:
            os.remove(f)
        except OSError:
            pass

    all_frames = list(range(args.first, args.last + 1))
    todo = [f for f in all_frames if not is_valid_exr(os.path.join(args.out, f"f{f:04d}.exr"))]
    total_workers = len(gpus) * args.per_gpu
    print(f"Dual-GPU OptiX Launch: {len(all_frames) - len(todo)}/{len(all_frames)} done, {len(todo)} remaining across {total_workers} workers ({args.per_gpu}/GPU on GPUs {gpus})", flush=True)
    if not todo:
        print("All frames already rendered!")
        return

    # Interleave remaining frames across all GPU workers so every worker gets balanced indoor/outdoor load
    buckets = [todo[i::total_workers] for i in range(total_workers)]
    log_dir = os.path.join(args.out, "_logs_gpu")
    os.makedirs(log_dir, exist_ok=True)

    procs = []
    t_start = time.time()
    widx = 0
    for g in gpus:
        for slot in range(args.per_gpu):
            b = buckets[widx]
            tag = f"gpu{g}_w{slot}"
            widx += 1
            if not b:
                continue
            env = os.environ.copy()
            env["CUDA_VISIBLE_DEVICES"] = g
            cmd = [
                BLENDER, "-b", "-Y", "--factory-startup",
                "--python", GPU_WORKER, "--",
                "--out", args.out,
                "--frames", ",".join(str(x) for x in b),
                "--spp", str(args.spp),
                "--scale", str(args.scale),
                "--tag", tag,
            ]
            lf = open(os.path.join(log_dir, f"{tag}.log"), "w")
            procs.append((tag, subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=env), lf))
            time.sleep(1.5)  # Stagger startup slightly so initial texture reads don't stampede disk

    start_done = len(all_frames) - len(todo)
    while True:
        alive = sum(1 for _, pr, _ in procs if pr.poll() is None)
        done_now = sum(1 for f in all_frames if is_valid_exr(os.path.join(args.out, f"f{f:04d}.exr")))
        el = time.time() - t_start
        session_done = max(0, done_now - start_done)
        rate = session_done / max(1.0, el) * 60.0
        eta = (len(all_frames) - done_now) / (rate / 60.0) / 60.0 if rate > 0 else 0.0
        print(f"GPU-PROGRESS {done_now}/{len(all_frames)} ({100*done_now/len(all_frames):.1f}%) | alive={alive}/{len(procs)} | rate={rate:.1f} f/min | elapsed={el/60:.1f}m | eta={eta:.1f}m", flush=True)
        if alive == 0:
            break
        time.sleep(10)

    rc = 0
    for tag, pr, lf in procs:
        lf.close()
        if pr.returncode != 0:
            print(f"!! Worker {tag} exited with code {pr.returncode}", flush=True)
            rc = 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
