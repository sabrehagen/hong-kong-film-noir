"""Parallel multi-worker Cycles CPU renderer for Night Apartment to Neon City POV.
Spawns N Blender workers across the 256-thread Dual EPYC machine (each pinned to 256//N threads, persistent_data=True!)
so 1800 frames render cleanly, resumable (skips existing valid EXRs), and writes live progress + periodic developed preview JPGs!

Usage:
  python3 render/parallel_render.py --out render/frames --first 1 --last 1800 --step 1 --workers 8 --threads 32 --spp 48 --scale 100
"""
import os, sys, time, json, glob, shutil, subprocess, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.path.join(ROOT, "tools", "blender", "blender")

WORKER_SCRIPT = os.path.join(ROOT, "render", "_worker.py")


def read_mem_available_gib():
    try:
        with open("/proc/meminfo") as fp:
            for line in fp:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024.0 * 1024.0)
    except Exception:
        pass
    return None


def read_numa_nodes_free_gib():
    """Return {node_id: free_gib} for online NUMA nodes, or {} if unavailable."""
    nodes = {}
    for p in sorted(glob.glob("/sys/devices/system/node/node*/meminfo")):
        try:
            nid = int(os.path.basename(os.path.dirname(p)).replace("node", ""))
            free_kb = 0
            file_kb = 0
            with open(p) as fp:
                for line in fp:
                    parts = line.split()
                    if len(parts) < 4:
                        continue
                    if parts[2] == "MemFree:":
                        free_kb = int(parts[3])
                    elif parts[2] in ("Active(file):", "Inactive(file):"):
                        file_kb += int(parts[3])
            nodes[nid] = (free_kb + 0.5 * file_kb) / (1024.0 * 1024.0)
        except Exception:
            continue
    return nodes


def select_safe_workers(req_workers, req_threads, mem_per_worker_gib, reserve_gib, no_mem_cap):
    """Cap worker count to avoid host/NUMA OOM (e.g. while vLLM is running) and rebalance threads."""
    ncpus = os.cpu_count() or 256
    workers = max(1, req_workers)
    threads = max(1, req_threads)
    mem_avail = read_mem_available_gib()
    if mem_avail is not None and not no_mem_cap:
        budget = min(mem_avail - reserve_gib, mem_avail * 0.60)
        max_safe = max(1, int(budget // mem_per_worker_gib))
        # Prefer an even worker count on 2-socket machines so CPU sockets stay balanced.
        if max_safe > 2 and max_safe % 2 == 1:
            max_safe -= 1
        if workers > max_safe:
            new_threads = max(1, ncpus // max_safe)
            print(
                f"[MEM-GUARD] Capping workers {workers} -> {max_safe} "
                f"(MemAvailable={mem_avail:.1f} GiB, reserve={reserve_gib:.0f} GiB, "
                f"est={mem_per_worker_gib:.1f} GiB/worker); rebalancing threads {threads} -> {new_threads}",
                flush=True,
            )
            workers = max_safe
            threads = new_threads
        else:
            print(
                f"[MEM-GUARD] {workers} workers x {threads}t OK "
                f"(est {workers * mem_per_worker_gib:.1f} GiB <= budget {max(0.0, budget):.1f} GiB, "
                f"MemAvailable={mem_avail:.1f} GiB)",
                flush=True,
            )
    return workers, threads


def assign_numa_nodes(num_workers, est_worker_gib):
    """Assign each worker to a NUMA node balancing both CPU sockets and per-node free RAM."""
    nodes = read_numa_nodes_free_gib()
    if not nodes or not shutil.which("numactl"):
        return [None] * num_workers
    nids = sorted(nodes.keys())
    # If all nodes have enough local RAM for an even split, alternate sockets for best CPU balance;
    # otherwise greedily place workers on whichever node currently has the most headroom.
    per_node_even = ((num_workers + len(nids) - 1) // len(nids)) * est_worker_gib
    if all(nodes[n] >= per_node_even + 12.0 for n in nids):
        return [nids[i % len(nids)] for i in range(num_workers)]
    rem = dict(nodes)
    counts = {n: 0 for n in nids}
    assigned = []
    for _ in range(num_workers):
        best = max(nids, key=lambda n: (rem[n] >= est_worker_gib + 8.0, -counts[n], rem[n]))
        assigned.append(best)
        rem[best] -= est_worker_gib
        counts[best] += 1
    return assigned


def write_worker_script():
    os.makedirs(os.path.dirname(WORKER_SCRIPT), exist_ok=True)
    code = r'''"""Single persistent-data Blender render worker for a slice of frames."""
import bpy, sys, os, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import assemble, settings

av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(n, d=None): return av[av.index("--" + n) + 1] if "--" + n in av else d

out_dir = opt("out")
frames_str = opt("frames", "")
frames = [int(x) for x in frames_str.split(",") if x.strip()]
spp = int(opt("spp", 48))
scale = int(opt("scale", 100))
threads = int(opt("threads", 32))
wid = opt("wid", "0")
fmt = opt("fmt", "exr")

os.makedirs(out_dir, exist_ok=True)
t0 = time.time()
sc, cam = assemble.build()
settings.apply(sc, "final", spp=spp, blur=True, threads=threads)
sc.render.resolution_percentage = scale
sc.render.use_persistent_data = True
if fmt == "exr":
    settings.exr(sc, layers=False)
    ext = ".exr"
else:
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    ext = ".jpg"

print(f"[W{wid}] Scene loaded in {time.time()-t0:.1f}s, rendering {len(frames)} frames ({scale}% @ {spp}spp, {threads}t)", flush=True)
for idx, f in enumerate(frames):
    dst = os.path.join(out_dir, f"f{f:04d}{ext}")
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        continue
    tmp = os.path.join(out_dir, f".tmp_w{wid}_f{f:04d}{ext}")
    sc.frame_set(f)
    sc.view_settings.exposure = 0.0 if fmt == "exr" else cam[f - 1][9]
    sc.render.filepath = tmp
    tf = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, dst)
    print(f"[W{wid}] f{f:04d} ({idx+1}/{len(frames)}) {time.time()-tf:.1f}s", flush=True)
print(f"[W{wid}] COMPLETE", flush=True)
os._exit(0)
'''
    with open(WORKER_SCRIPT, "w") as fp:
        fp.write(code)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(ROOT, "render", "frames"))
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int, default=1800)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--threads", type=int, default=32)
    p.add_argument("--spp", type=int, default=48)
    p.add_argument("--scale", type=int, default=100)
    p.add_argument("--fmt", default="exr", choices=["exr", "jpg"])
    p.add_argument("--mem-per-worker", type=float, default=10.0, help="Estimated peak GiB per Blender worker (default 10.0)")
    p.add_argument("--reserve-gb", type=float, default=64.0, help="Minimum host RAM headroom to preserve in GiB (default 64.0)")
    p.add_argument("--no-mem-cap", action="store_true", help="Disable automatic memory-based worker cap")
    args = p.parse_args()

    write_worker_script()
    os.makedirs(args.out, exist_ok=True)
    # Remove any partial temp frames left behind by an interrupted run
    for stale in glob.glob(os.path.join(args.out, ".tmp_w*_f*")):
        try:
            os.remove(stale)
        except OSError:
            pass

    workers, threads = select_safe_workers(
        args.workers, args.threads, args.mem_per_worker, args.reserve_gb, args.no_mem_cap
    )

    ext = ".exr" if args.fmt == "exr" else ".jpg"
    all_frames = list(range(args.first, args.last + 1, args.step))
    todo = [f for f in all_frames if not (os.path.exists(os.path.join(args.out, f"f{f:04d}{ext}")) and os.path.getsize(os.path.join(args.out, f"f{f:04d}{ext}")) > 10000)]
    print(f"Total target frames: {len(all_frames)}, remaining to render: {len(todo)} with {workers} workers x {threads} threads", flush=True)
    if not todo:
        print("All frames already rendered!")
        return

    # Interleave frames across workers so every worker gets a balanced mix of indoor/outdoor frames!
    buckets = [todo[i::workers] for i in range(workers)]
    numa_plan = assign_numa_nodes(len(buckets), args.mem_per_worker)
    procs = []
    log_dir = os.path.join(args.out, "_logs")
    os.makedirs(log_dir, exist_ok=True)
    t_start = time.time()

    for wid, b in enumerate(buckets):
        if not b:
            continue
        f_arg = ",".join(str(x) for x in b)
        numa_node = numa_plan[wid]
        numa_prefix = (
            # Use --preferred (NOT --membind) so allocations spill to the peer NUMA node
            # instead of triggering CONSTRAINT_MEMORY_POLICY OOM when one node is busy (e.g. vLLM).
            ["numactl", f"--cpunodebind={numa_node}", f"--preferred={numa_node}"]
            if numa_node is not None
            else []
        )
        cmd = [
            *numa_prefix,
            BLENDER, "-b", "-Y", "--factory-startup",
            "--python", WORKER_SCRIPT, "--",
            "--out", args.out,
            "--frames", f_arg,
            "--spp", str(args.spp),
            "--scale", str(args.scale),
            "--threads", str(threads),
            "--wid", str(wid),
            "--fmt", args.fmt,
        ]
        lf = open(os.path.join(log_dir, f"worker_{wid}.log"), "w")
        procs.append((wid, subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT), lf))

    # Monitor until all workers exit
    while True:
        alive = sum(1 for _, pr, _ in procs if pr.poll() is None)
        done_now = sum(1 for f in all_frames if os.path.exists(os.path.join(args.out, f"f{f:04d}{ext}")) and os.path.getsize(os.path.join(args.out, f"f{f:04d}{ext}")) > 10000)
        el = time.time() - t_start
        rendered_session = max(0, done_now - (len(all_frames) - len(todo)))
        rate = rendered_session / max(1.0, el)
        eta = (len(all_frames) - done_now) / rate if rate > 0 else 0
        print(f"PROGRESS {done_now}/{len(all_frames)} ({100*done_now/len(all_frames):.1f}%) | alive={alive} | rate={rate*60:.1f} f/min | elapsed={el/60:.1f}m | eta={eta/60:.1f}m", flush=True)
        if alive == 0:
            break
        time.sleep(15)

    rc = 0
    for wid, pr, lf in procs:
        lf.close()
        if pr.returncode != 0:
            print(f"!! Worker {wid} exited with code {pr.returncode}", flush=True)
            rc = 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
