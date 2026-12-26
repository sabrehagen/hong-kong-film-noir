"""Ultra-fast dual-RTX-4090 OptiX 6-shot contact-sheet renderer for rapid 9.5/10 hill-climbing.
Renders 6 frames (3 on GPU 0, 3 on GPU 1 in parallel — ~15–20 seconds total!), develops with
post/still.py (exact adapt.state + post/eye.py), and stitches a 2400x900 3x2 contact sheet.

Usage:
  python3 render/render_contact_gpu.py --out stills/hk_v2_r1 [--frames 385,650,860,1060,1150,1260 --spp 48 --scale 60]
"""
import os, sys, time, subprocess, argparse
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.path.join(ROOT, "tools", "blender", "blender")
GPU_WORKER = os.path.join(ROOT, "render", "gpu_worker.py")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--frames", default="385,650,860,1060,1150,1260")
    p.add_argument("--spp", type=int, default=48)
    p.add_argument("--scale", type=int, default=60)
    p.add_argument("--gpus", default="auto")
    args = p.parse_args()

    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]

    if args.gpus == "auto":
        q = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=index,memory.free", "--format=csv,noheader,nounits"],
            text=True,
        )
        gpu_ids = [int(ln.split(",")[0].strip()) for ln in q.splitlines() if ln.strip() and int(ln.split(",")[1].strip()) >= 14000]
    elif args.gpus.lower() == "cpu":
        gpu_ids = []
    else:
        gpu_ids = [int(x.strip()) for x in args.gpus.split(",") if x.strip()]

    # Always force fresh renders of the requested frames
    for f in frames:
        for fn in (f"f{f:04d}.exr", f"f{f:04d}_dev.jpg", f".lock_f{f:04d}"):
            fp = os.path.join(out_dir, fn)
            if os.path.exists(fp):
                os.remove(fp)

    t0 = time.time()
    procs = []
    if gpu_ids:
        print(f"Using GPU(s): {gpu_ids}", flush=True)
        # Spawn 1 persistent OptiX worker per available GPU
        gpu_buckets = {g: [] for g in gpu_ids}
        for idx, f in enumerate(frames):
            gpu_buckets[gpu_ids[idx % len(gpu_ids)]].append(f)

        for gpu_id, flist in gpu_buckets.items():
            if not flist:
                continue
            env = os.environ.copy()
            env["CUDA_VISIBLE_DEVICES"] = str(gpu_id)
            f_csv = ",".join(str(x) for x in flist)
            tag = f"cs_g{gpu_id}"
            cmd = [
                BLENDER, "-b", "-Y", "--factory-startup",
                "--python", GPU_WORKER, "--",
                "--out", out_dir,
                "--frames", f_csv,
                "--spp", str(args.spp),
                "--scale", str(args.scale),
                "--tag", tag,
            ]
            procs.append((f_csv, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)))
            time.sleep(0.3)
    else:
        threads_per = max(16, (os.cpu_count() or 64) // max(1, len(frames)))
        print(f"No GPU with >=14 GiB free VRAM; falling back to {len(frames)} parallel CPU workers ({threads_per} threads each)", flush=True)
        for f in frames:
            tag = f"cs_cpu_f{f}"
            cmd = [
                BLENDER, "-b", "-Y", "--factory-startup",
                "--python", GPU_WORKER, "--",
                "--device", "cpu",
                "--threads", str(threads_per),
                "--out", out_dir,
                "--frames", str(f),
                "--spp", str(args.spp),
                "--scale", str(args.scale),
                "--tag", tag,
            ]
            procs.append((str(f), subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
            time.sleep(0.2)

    for f_csv, pr in procs:
        out, _ = pr.communicate()
        if pr.returncode != 0:
            print(f"FAIL frames {f_csv}:\n{out[-1500:]}", flush=True)
            sys.exit(1)
        lines = [ln for ln in out.splitlines() if "COMPLETE" in ln or "DONE " in ln or "f0" in ln]
        for ln in lines[-4:]:
            print(ln, flush=True)

    print(f"ALL {len(frames)} GPU EXRs rendered in {time.time() - t0:.1f}s", flush=True)

    exrs = [os.path.join(out_dir, f"f{f:04d}.exr") for f in frames]
    subprocess.run(["python3", os.path.join(ROOT, "post", "still.py"), *exrs], check=True)

    tile_w, tile_h = 800, 450
    sheet = Image.new("RGB", (tile_w * 3, tile_h * 2))
    for idx, f in enumerate(frames[:6]):
        im = Image.open(os.path.join(out_dir, f"f{f:04d}_dev.jpg")).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(im, ((idx % 3) * tile_w, (idx // 3) * tile_h))
    sheet_path = os.path.join(out_dir, "contact_sheet.jpg")
    sheet.save(sheet_path, quality=94)
    print(f"STITCHED {sheet_path} (total {time.time() - t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
