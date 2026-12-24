"""Maximize dual RTX 4090 GPU throughput for the 1800-frame EXR render.
Spawns `per_gpu` parallel Cycles OptiX workers on GPU 0 and `per_gpu` on GPU 1 (default 2 per GPU = 4 OptiX workers)
using unified core/manifest.py provenance, POSIX-atomic locks, --python-exit-code 1, and full post-render
OpenImageIO EXR decode verification.

Usage:
  python3 render/dual_gpu_render.py --out render/frames --per-gpu 2 --spp 32 --scale 100
"""
import os, sys, time, subprocess, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import manifest, layout as L

BLENDER = os.path.join(ROOT, "tools", "blender", "blender")
GPU_WORKER = os.path.join(ROOT, "render", "gpu_worker.py")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(ROOT, "render", "frames"))
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int, default=L.FRAMES)
    p.add_argument("--frames", default="")
    p.add_argument("--gpus", default="0,1")
    p.add_argument("--per-gpu", type=int, default=2)
    p.add_argument("--spp", type=int, default=32)
    p.add_argument("--scale", type=int, default=100)
    args = p.parse_args()

    gpus = [g.strip() for g in args.gpus.split(",") if g.strip()]
    man, purged = manifest.ensure_manifest(args.out, args.spp, args.scale, "gpu", gpus=gpus, purge_on_mismatch=True)
    manifest.cleanup_stale_locks_and_temps(args.out)

    if args.frames:
        all_frames = [int(x) for x in args.frames.split(",") if x.strip()]
    else:
        all_frames = list(range(args.first, args.last + 1))

    exp_w = int(round(L.RES[0] * args.scale / 100.0))
    exp_h = int(round(L.RES[1] * args.scale / 100.0))
    expected_shape = (exp_h, exp_w)
    todo = [
        f for f in all_frames
        if not manifest.is_valid_exr(os.path.join(args.out, f"f{f:04d}.exr"), verify_decode=True, expected_shape=expected_shape)
    ]
    total_workers = len(gpus) * args.per_gpu
    print(
        f"Dual-GPU OptiX Launch [manifest={man['hash']}, blender={man['blender_version']}]: "
        f"{len(all_frames) - len(todo)}/{len(all_frames)} done, {len(todo)} remaining across "
        f"{total_workers} workers ({args.per_gpu}/GPU on GPUs {gpus}, {exp_w}x{exp_h})",
        flush=True,
    )
    if not todo:
        print("All frames already rendered and verified!")
        return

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
                BLENDER, "-b", "-Y", "--factory-startup", "--python-exit-code", "1",
                "--python", GPU_WORKER, "--",
                "--out", args.out,
                "--frames", ",".join(str(x) for x in b),
                "--spp", str(args.spp),
                "--scale", str(args.scale),
                "--tag", tag,
                "--managed",
            ]
            lf = open(os.path.join(log_dir, f"{tag}.log"), "w")
            procs.append((tag, subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=env), lf))
            time.sleep(1.0)

    start_done = len(all_frames) - len(todo)
    while True:
        alive = sum(1 for _, pr, _ in procs if pr.poll() is None)
        done_now = sum(1 for f in all_frames if manifest.is_valid_exr(os.path.join(args.out, f"f{f:04d}.exr"), verify_decode=False))
        el = time.time() - t_start
        session_done = max(0, done_now - start_done)
        rate = session_done / max(1.0, el) * 60.0
        eta = (len(all_frames) - done_now) / (rate / 60.0) / 60.0 if rate > 0 else 0.0
        print(
            f"GPU-PROGRESS {done_now}/{len(all_frames)} ({100*done_now/len(all_frames):.1f}%) | "
            f"alive={alive}/{len(procs)} | rate={rate:.1f} f/min | elapsed={el/60:.1f}m | eta={eta:.1f}m",
            flush=True,
        )
        if alive == 0:
            break
        time.sleep(5)

    rc = 0
    for tag, pr, lf in procs:
        lf.close()
        if pr.returncode != 0:
            print(f"!! Worker {tag} exited with code {pr.returncode}", flush=True)
            rc = 1

    # Mandatory final OpenImageIO decode + shape audit over every requested frame!
    bad = [
        f for f in all_frames
        if not manifest.is_valid_exr(os.path.join(args.out, f"f{f:04d}.exr"), verify_decode=True, expected_shape=expected_shape)
    ]
    if bad:
        print(f"!! FINAL EXR AUDIT FAILED: {len(bad)} missing/corrupt/wrong-res frames: {bad[:12]}", flush=True)
        rc = 1
    else:
        print(f"FINAL EXR AUDIT PASS: {len(all_frames)}/{len(all_frames)} frames verified ({exp_w}x{exp_h})", flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
