"""Does the light in the room jump when a set piece changes over? For every move the view at its first AND its last frame is
rendered twice from the published master, with every piece where it stood before and where it stands after, and compared
in linear light: the door, the traffic and the camera are wherever they are at that frame.

  blender -b --factory-startup -P render/bounce.py -- OUT.json [--run ID]
  python3 render/bounce.py OUT.json --check
  python3 render/bounce.py OUT.json --merge ID
"""
import argparse, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest, paths, texcache, world as W

RES, SPP, NX, NY = (320, 180), 288, 8, 5
WINDOWS = {
    f"partition_up_f{W.FLY[0][0]}-{W.FLY[0][1]}": W.FLY[0],
    f"partition_down_f{W.FLY[1][0]}-{W.FLY[1][1]}": W.FLY[1],
    f"porch_in_f{W.SETS[0][0]}-{W.SETS[0][1]}": W.SETS[0],
    f"porch_out_f{W.SETS[1][0]}-{W.SETS[1][1]}": W.SETS[1],
    f"guardrail_in_f{W.RAIL_IN[0]}-{W.RAIL_IN[1]}": W.RAIL_IN,
}


def proof_key():
    """What this proof is a proof of: the scene, the code that measured it and the textures it was rendered from. OUT.json carries it, and so does every part of a sharded run."""
    return dict(scene=manifest.scene(), code=manifest.code(["render/bounce.py", "render/assemble.py", "post/grade.py"]), texcache=texcache.policy_digest())


def part_path(run, tag, f):
    return f"{paths.PUBLISH}/.bounce.{run}.{tag}.f{f}.part"


def claim_job(run, tag, f):
    """Shared queue: the first worker of this run to create the ticket owns (tag, f)."""
    try:
        os.close(os.open(f"{paths.PUBLISH}/.bounce.{run}.{tag}.f{f}.claim", os.O_CREAT | os.O_EXCL))
        return True
    except FileExistsError:
        return False


def format_move(tag, ends, moved):
    return "[bounce] " + tag + " " + " ".join(f"{k} mean {e['mean_stops']} worst {e['worst_tile_stops']} {e['worst_tile']}" for k, e in ends.items()) + " " + ",".join(moved)


def part_faults(rec, tag, f, key):
    """Why a part may not go into the proof: [] if it is of this window and frame, of this scene, code and texture cache, at this size and sample count."""
    want = dict(key, tag=tag, frame=f, res=list(RES), spp=SPP)
    return [f"{tag}:f{f} {k} {str(rec.get(k))[:16]} is not {str(v)[:16]}" for k, v in want.items() if rec.get(k) != v] + [f"{tag}:f{f} has no {k}" for k in ("end", "pieces") if not rec.get(k)]


def build_moves(parts):
    moves = {}
    for tag, (f0, f1) in WINDOWS.items():
        ends = {f"f{f}": parts[(tag, f)]["end"] for f in (f0, f1)}
        moved = parts[(tag, f0)]["pieces"]
        if moved != parts[(tag, f1)]["pieces"]:               # the two ends must speak of one and the same change
            raise RuntimeError(f"bounce: {tag} moves {moved} at f{f0} but {parts[(tag, f1)]['pieces']} at f{f1}")
        moves[tag] = dict(
            ends=ends,
            pieces=moved,
            mean_stops=max((e["mean_stops"] for e in ends.values()), key=abs),
            worst_tile_stops=max(e["worst_tile_stops"] for e in ends.values()),
        )
        print(format_move(tag, ends, moved), flush=True)
    return moves


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--run", help="shared queue run ID: claim and render (window, frame) pairs into publish/.bounce.*")
    ap.add_argument("--check", action="store_true", help="exit 0 if OUT.json already matches scene, code and texture cache")
    ap.add_argument("--merge", help="merge completed --run parts into OUT.json and clean up scratch files")
    a = ap.parse_args(argv)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    key = proof_key()
    old = manifest.load(a.out)
    up_to_date = all(old.get(k) == v for k, v in key.items())

    if a.check:
        if up_to_date:
            print("[skip] bounce proof matches scene, code and texture cache", flush=True)
            sys.exit(0)
        sys.exit(1)

    if a.merge:
        if up_to_date:
            print("[skip] bounce proof matches scene, code and texture cache", flush=True)
            for p in glob.glob(f"{paths.PUBLISH}/.bounce.{a.merge}.*"):
                try:
                    os.remove(p)
                except OSError:
                    pass
            sys.exit(0)
        parts, missing = {}, []
        for tag, (f0, f1) in WINDOWS.items():
            for f in (f0, f1):
                pp = part_path(a.merge, tag, f)
                if not os.path.exists(pp):
                    missing.append(f"{tag}:f{f}")
                else:
                    parts[(tag, f)] = json.load(open(pp))
        if missing:
            raise RuntimeError(f"bounce merge missing {len(missing)} parts: {missing}")
        odd = [q for (tag, f), rec in parts.items() for q in part_faults(rec, tag, f, key)]
        if odd:
            raise RuntimeError(f"bounce merge refuses {len(odd)} mismatches: {odd[:6]}")
        moves = build_moves(parts)
        manifest.dump(a.out, dict(key, moves=moves, res=list(RES), spp=SPP))
        for p in glob.glob(f"{paths.PUBLISH}/.bounce.{a.merge}.*"):
            try:
                os.remove(p)
            except OSError:
                pass
        sys.exit(0)

    if up_to_date:
        print("[skip] bounce proof matches scene, code and texture cache", flush=True)
        sys.exit(0)

    import bpy
    import numpy as np
    from post.grade import LUM, read
    from render.assemble import open_master, settings
    from render.shoot import device

    s, _ = open_master()
    settings(s, SPP, res=RES)
    s.render.use_motion_blur = False
    device()
    texcache.use(s)
    # before and after are compared sample by sample: the same random numbers in both, no denoiser and no early stopping to answer each picture's noise in its own way
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_animated_seed = False
    s.cycles.seed = 0

    pieces = [o for o in s.objects if o.type == "MESH" and o.name.startswith("HALL_")]      # their crates ride on them
    place = {}
    for tag, w in WINDOWS.items():                                # where every piece stands before and after the change
        for f in w:
            s.frame_set(f)
            place[tag, f] = {o.name: o.location.copy() for o in pieces}
    for o in pieces:
        o.animation_data_clear()

    def shot(f, where):
        """Everything as it is at frame f, the set pieces as given."""
        s.frame_set(f)
        for o in pieces:
            o.location = where[o.name]
        s.render.filepath = tmp = f"{a.out}.{os.getpid()}.tmp.exr"
        try:
            bpy.ops.render.render(write_still=True)
            img = read(tmp)[0]
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        return img @ LUM

    def measure(tag, f0, f1, f):
        before, after = place[tag, f0], place[tag, f1]
        moved = sorted(n for n in before if (before[n] - after[n]).length > 1e-4)
        im_a, im_b = shot(f, before), shot(f, after)
        h, w = im_a.shape[0] // NY, im_a.shape[1] // NX
        tile = lambda q: q[:h * NY, :w * NX].reshape(NY, h, NX, w).mean((1, 3))
        d = np.log2((tile(im_b) + 2e-3) / (tile(im_a) + 2e-3))
        end = dict(
            mean_stops=round(float(np.log2(im_b.mean() / im_a.mean())), 4),
            worst_tile_stops=round(float(np.abs(d).max()), 4),
            worst_tile=[int(q) for q in np.unravel_index(np.abs(d).argmax(), d.shape)],
        )
        return end, moved

    if a.run:
        os.makedirs(paths.PUBLISH, exist_ok=True)
        for tag, (f0, f1) in WINDOWS.items():
            for f in (f0, f1):
                if not claim_job(a.run, tag, f):
                    continue
                end, moved = measure(tag, f0, f1, f)
                manifest.dump(part_path(a.run, tag, f), dict(key, tag=tag, frame=f, res=list(RES), spp=SPP, end=end, pieces=moved))
                print(f"[bounce] {tag} f{f} mean {end['mean_stops']} worst {end['worst_tile_stops']} {end['worst_tile']}", flush=True)
    else:
        parts = {}
        for tag, (f0, f1) in WINDOWS.items():
            for f in (f0, f1):
                end, moved = measure(tag, f0, f1, f)
                parts[(tag, f)] = dict(tag=tag, frame=f, end=end, pieces=moved)
        moves = build_moves(parts)
        manifest.dump(a.out, dict(key, moves=moves, res=list(RES), spp=SPP))


if __name__ == "__main__":
    main()
