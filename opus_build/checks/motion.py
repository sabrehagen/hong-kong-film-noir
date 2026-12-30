"""Temporal proof on graded frames, and proof that the clips are made of exactly those frames.

  python3 checks/motion.py OUT.json CLIPDIR=a-b [CLIPDIR=a-b ...] [BURSTDIR=burst:f1,f2,...] [--clips DIR]

flicker  exposure pumping lifts the whole picture for one frame. The four
         neighbours are first turned into the frame's own view with the known head
         rotation (core/gait.py), so panning across bright and dark cannot pose as
         a pump; then the MEDIAN over 192x108 of the fourth difference, in per cent
         of local luma, is the blip. A door or taxi crossing cannot shift a median.
         Each clip is re-tested with 3 % one-frame blinks injected along its length
         and the detector must catch every one, dark frames and fast turns included.
shimmer  on short bursts at the exterior beats, where the walker stands still:
         mean second difference of luma at half resolution. Rain and steam move;
         anything that buzzes (noise, unstable denoising) shows up here.
freeze   a picture that stands still although time goes on. The grade gives every frame new grain, so nothing ever repeats to the bit; at 192x108 the
         grain is .8 levels and the quietest real frame of the film changes by 2. Locally: a patch the turning head should have moved, and did not.
         Whole frames and patches held back under new grain are injected along the clip and must all be caught.
blinks   counted in the pictures, not in the schedule: the light has to go and come back as the lids of core/gait.py close and open, and at no other time.
lineage  (whole film) every frame is followed back to its render: the stamp beside the EXR names this frame and this scene, the EXR is the stamped one, no
         picture is there twice. The digest runs over all of them in order.
clips    (whole film) film, doorway and look-down clip lie beside OUT.json or in DIR. Each is hashed, its time stamps have to be k/30 s without a gap, and
         every decoded frame has to be the graded frame of that number: nearer to it than to the one before and the one after, no patch out of date.
Object popping is proved on the scene itself in checks/audit.py.
"""
import concurrent.futures as cf, fractions, hashlib, json, os, subprocess, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import gait, manifest, paths, world as W

LIMIT, SHIMMER = 1.8, 9.0                                    # per cent, luma levels
K = np.array([1, -4, 6, -4, 1]) / 6
GW, GH = 192, 108
CLIPS = {"film_motion.mp4": (1, W.FRAMES), "doorway_motion.mp4": (410, 560), "lookdown_motion.mp4": (632, 868)}      # what render/final.sh --gate cuts, and from which frames
TILES = (24, 12)                                             # patches of the 192x108 picture, 8 x 9 of its pixels each
# measured on the 1,800 frames of R20, in luma levels; in brackets the nearest honest value, then what the fault itself gives
STILL = 1.35                                                 # change of a whole frame (2.0 | held under new grain .8)
STUCK, SHOULD, PATCH = 1.35, 5.0, 6                          # tiles that changed less than STUCK where the turn of the head alone asks for more than SHOULD: so many in one piece (3 | a held patch has all it covers: under some 3 x 3 tiles, 107 x 120 pixels of the film, it can pass)
SHUT, SLIP = .5, .9                                          # share of the light a closed lid takes (.70 at least), agreement with the lid curve (.97 at least)
SAME, OFF, NEARER = 5.0, 4.0, .9                             # clip against its frame: mean error (3.1), worst tile at 192x108 (1.5), error over that against the neighbours (.72 | 1 and more)
LATE, PIECE = 2.0, 4                                         # tiles that fit the frame before or after better by LATE levels: so many in one piece (0)


def luma(d, fs, size):
    out = []
    for f in fs:
        im = cv2.imread(f"{d}/f{f:04d}_dev.jpg")
        if im is None:
            raise SystemExit(f"missing frame {f} in {d}")
        out.append(cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), size, interpolation=cv2.INTER_AREA))
    return np.stack(out)


BL = gait.blink_curve() > 0
VIEW = np.array([W.basis(*c[3:6]) for c in gait.get()["cam"]])                # right, up, forward per frame
_fx = W.FPX * GW
_x, _y = np.meshgrid(np.arange(GW) + .5 - GW / 2, GH / 2 - np.arange(GH) - .5)
RAYS = np.stack([_x / _fx, _y / _fx, np.ones_like(_x)], -1).reshape(-1, 3)
VOID = -1e6


def turned(im, g, f):
    """Frame g's picture as the head pose of frame f would have seen it."""
    d = RAYS @ VIEW[f - 1] @ VIEW[g - 1].T
    z = np.maximum(d[:, 2], 1e-3)
    u, v = d[:, 0] / z * _fx + GW / 2 - .5, GH / 2 - .5 - d[:, 1] / z * _fx
    return cv2.remap(im, u.astype(np.float32).reshape(GH, GW), v.astype(np.float32).reshape(GH, GW), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=VOID)      # cubic avoids bilinear highlight bleed into dark medians on the -4/6 neighbours


def blip(S, i, first):
    """Global one-frame brightness blip (%) at S[i]; S[0] is film frame `first`."""
    f = first + i
    r = sum(k * (S[i] if j == 0 else turned(S[i + j], f + j, f)) for j, k in zip(range(-2, 3), K))
    r = (r / np.maximum(S[i], 3))[np.abs(r) < 1e4]
    return 100 * abs(float(np.median(r)))


def awake(f):
    """No deliberate eye blink anywhere in the five-frame window."""
    return not BL[f - 3:f + 2].any()


def flicker(S, first):
    return np.array([blip(S, i, first) if awake(first + i) else 0.0 for i in range(2, len(S) - 2)])


small = lambda d: cv2.resize(d.astype(np.float32), TILES, interpolation=cv2.INTER_AREA)


def piece(m):
    """Size of the largest connected group of set tiles."""
    return int(cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)[2][1:, cv2.CC_STAT_AREA].max(initial=0))


def held(a, b, f):
    """(change of the whole picture, largest patch that did not follow the head) from a, frame f - 1, to b, frame f."""
    w = turned(a, f - 1, f)                                   # what lay outside the last picture (VOID, and the ringing round it) asks for nothing
    moved, due = np.abs(b - a), small(np.abs(np.where(np.abs(w - 128) > 200, a, w) - a))
    return float(moved.mean()), piece((small(moved) < STUCK) & (due > SHOULD)), due


def freezes(S, p):
    """The quietest step, the largest stuck patch and how many injected stand-stills were caught."""
    rng, quiet, stuck, hits, n = np.random.default_rng(0), (9e9, 0), (0, 0), 0, 0
    still = lambda q: q[0] < STILL or q[1] >= PATCH
    for i in range(1, len(S)):
        f = p + i
        if BL[f - 2:f].any():
            continue
        c, k, due = held(S[i - 1], S[i], f)
        quiet, stuck = min(quiet, (c, f)), max(stuck, (k, f))
        if i % 25 == 0:                                       # the last picture once more, with grain of its own: all of it, and three by three tiles where the head turns most
            old = S[i - 1] + rng.normal(0, 1, S[i].shape).astype(np.float32)
            hits, n = hits + still(held(S[i - 1], old, f)), n + 1
            least = cv2.erode(due, np.ones((3, 3)), borderType=cv2.BORDER_CONSTANT, borderValue=0)
            y, x = np.unravel_index(least.argmax(), least.shape)
            if least[y, x] > SHOULD:
                q = S[i].copy()
                at = np.s_[(y - 1) * 9:(y + 2) * 9, (x - 1) * 8:(x + 2) * 8]
                q[at] = old[at]
                hits, n = hits + still(held(S[i - 1], q, f)), n + 1
    return quiet, stuck, hits, n


def blinks(S, p):
    """(blinks due, those the pictures show, frames that go dark with open eyes)."""
    m, bl = S.mean((1, 2)), gait.blink_curve()[p - 1:p - 1 + len(S)]
    shut, due, seen, i = bl > 0, 0, 0, 1
    while i < len(S):
        if not shut[i] or shut[i - 1]:
            i += 1; continue
        j = i
        while j < len(S) and shut[j]:
            j += 1
        b = bl[i:j]
        if b.max() > .9:
            after = m[j] if j < len(S) else m[i - 1]
            gone = 1 - m[i:j] / np.linspace(m[i - 1], after, j - i + 2)[1:-1]
            due += 1
            seen += bool(gone[b >= .9].min() > SHUT and np.corrcoef(gone, b)[0, 1] > SLIP)
        i = j
    dark = [p + int(k) for k in np.nonzero(~shut)[0] if m[k] < .6 * np.median([m[q] for q in range(max(0, k - 8), min(len(S), k + 9)) if not shut[q]])]
    return due, seen, dark


def lineage(d, fs):
    """From graded frame to render, in order: {frames, digest, scene keys, ok, wrong}."""
    want = dict(master=manifest.sha(f"{paths.PUBLISH}/master.blend"), libraries=manifest.libraries())
    jpg, exr = ([f"{d}/f{f:04d}{x}" for f in fs] for x in ("_dev.jpg", ".exr"))
    with cf.ThreadPoolExecutor(16) as ex:
        pic, raw = (list(ex.map(lambda q: manifest.sha(q) if os.path.exists(q) else None, l)) for l in (jpg, exr))
    st, bad = [manifest.frame_stamp(q) for q in exr], []
    for f, s, h in zip(fs, st, raw):
        why = "no stamp" if not s else "not rendered" if h is None else f"stamped as frame {s.get('frame')}" if s.get("frame") != f else "not the picture that was stamped" if s.get("sha256") != h else ", ".join(
            f"another {k}" for k in want if s.get(k) != want[k])
        if why:
            bad.append(f"f{f:04d}: {why}")
    bad += [f"{len(fs) - len(set(q))} {n} are there twice" for n, q in (("graded pictures", pic), ("renders", raw)) if len(set(q)) < len(fs)]
    bad += [f"frames of more than one {k}" for k in ("blender", "code", "texcache", "size", "device") if len({json.dumps(s.get(k)) for s in st}) > 1]
    rows = [[f, a, b, s.get("frame_key_sha256")] for f, a, b, s in zip(fs, pic, raw, st)]
    return dict(frames=len(fs), first=fs[0], last=fs[-1], sha256=hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(), **want, headers=sum(bool(r[3]) for r in rows), wrong=bad[:8], wrong_total=len(bad), ok=not bad)


def planes(w, h, *src):
    """The luma plane of every picture ffmpeg reads from `src`, as the encoder is given it and as a player gets it: 8 bit, video range, no colour conversion."""
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", *src, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    try:
        while len(b := p.stdout.read(w * h)) == w * h:
            yield np.frombuffer(b, np.uint8).reshape(h, w)
        if b or p.wait():
            raise RuntimeError(f"ffmpeg gave up on {src}")
    finally:
        p.stdout.close(); p.kill(); p.wait()


def clip(path, d, a, b, have):
    """One clip against frames a to b of folder d, where the frames have[0] to have[1] lie."""
    if not os.path.exists(path):
        return dict(first=a, last=b, wrong=["the clip is missing"], ok=False)
    if d is None:
        return dict(first=a, last=b, wrong=["no graded frames to hold it against"], ok=False)
    F, n = fractions.Fraction, b - a + 1
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name,profile,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,sample_aspect_ratio,avg_frame_rate,"
                                   "r_frame_rate,time_base,start_pts,duration_ts,bit_rate:packet=dts:frame=pts,duration", "-of", "json", path], check=True, capture_output=True, text=True).stdout)
    v, (h, w) = q["streams"][0], cv2.imread(f"{d}/f{a:04d}_dev.jpg").shape[:2]
    shown, sent = ([x for x in q["packets_and_frames"] if x["type"] == k] for k in ("frame", "packet"))
    tb, at, dts = F(v["time_base"]), [f.get("pts") for f in shown], [f.get("dts") for f in sent]
    r = dict(sha256=manifest.sha(path), bytes=os.path.getsize(path), first=a, last=b, frames=len(at), duration_s=round(float(v.get("duration_ts", 0) * tb), 6), stream=v)
    bad = []
    if len(q["streams"]) != 1 or (v["codec_name"], v["pix_fmt"], v["width"], v["height"], v.get("sample_aspect_ratio", "1:1")) != ("h264", "yuv420p", w, h, "1:1"):
        bad.append(f"not one {w} x {h} H.264 stream, 4:2:0, square pixels")
    if len(at) != n:
        bad.append(f"{len(at)} frames, wanted {n}")
    late = [k for k, (t, f) in enumerate(zip(at, shown)) if t is None or t * tb != F(k, W.FPS) or f.get("duration") is None or f["duration"] * tb != F(1, W.FPS)]
    if late or F(v["avg_frame_rate"]) != W.FPS or F(v["r_frame_rate"]) != W.FPS or v.get("duration_ts", 0) * tb != F(n, W.FPS) or None in dts or any(y <= x for x, y in zip(dts, dts[1:])):
        bad.append(f"time stamps are not k/{W.FPS} s from 0 on" + (f", first at frame {a + late[0]}" if late else ""))
    if bad:
        return dict(r, wrong=bad, ok=False)
    lo, hi = max(have[0], a - 1), min(have[1], b + 1)
    src = planes(w, h, "-framerate", str(W.FPS), "-start_number", str(lo), "-i", f"{d}/f%04d_dev.jpg", "-frames:v", str(hi - lo + 1), "-vf", "format=yuv420p,extractplanes=y")
    tiny = lambda x: cv2.resize(x.astype(np.float32), (GW, GH), interpolation=cv2.INTER_AREA)
    J = {f: (x, tiny(x)) for f, x in zip(range(lo, a + 1), src)}
    mean, tile, near, old, same = (0.0, 0), (0.0, 0), (0.0, 0), (0, 0), []
    for f, x in zip(range(a, b + 1), planes(w, h, "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough", "-vf", "extractplanes=y")):
        if f < hi:
            y = next(src); J[f + 1] = y, tiny(y)
        e, t = float(cv2.absdiff(x, J[f][0]).mean()), tiny(x)
        own = small(np.abs(t - J[f][1]))
        mean, tile = max(mean, (e, f)), max(tile, (float(own.max()), f))
        for g in (f - 1, f + 1):
            if g in J:
                near = max(near, (e / max(float(cv2.absdiff(x, J[g][0]).mean()), 1e-6), f))
                old = max(old, (piece(own - small(np.abs(t - J[g][1])) > LATE), f))
        if f - 1 in J:
            if small(cv2.absdiff(J[f][0], J[f - 1][0])).min() < .3:      # not even the grain is new
                same.append(f)
            del J[f - 1]
    r.update(mean_error=round(mean[0], 2), worst_tile=round(tile[0], 2), against_neighbours=round(near[0], 3), late_patch_tiles=old[0])
    bad += [f"f{q[1]:04d}: {t}" for q, lim, t in ((mean, SAME, "not the graded frame"), (tile, OFF, "a patch is not that of the graded frame"), (near, NEARER, "as near to the frame before or after as to its own")) if q[0] > lim]
    if old[0] >= PIECE:
        bad.append(f"f{old[1]:04d}: a patch belongs to the frame before or after")
    if same:
        bad.append(f"f{same[0]:04d}: the graded picture repeats the one before it in places ({len(same)} frames)")
    return dict(r, wrong=bad, ok=not bad)


args = sys.argv[2:]
WHERE = os.path.dirname(os.path.abspath(sys.argv[1]))
if "--clips" in args:
    i = args.index("--clips"); WHERE = args[i + 1]; del args[i:i + 2]
res, ok, folders = {}, True, []
for a in args:
    d, spec = a.split("=")
    nm = d.rstrip("/").split("/")[-1]
    if spec.startswith("burst:"):
        for c in map(int, spec[6:].split(",")):
            S = luma(d, range(c - 4, c + 5), (427, 240))
            v = float(np.abs(S[1:-1] - (S[:-2] + S[2:]) / 2).mean())
            g = float(flicker(luma(d, range(c - 4, c + 5), (GW, GH)), c - 4).max())
            res[f"beat_{c}"] = dict(shimmer=round(v, 2), shimmer_limit=SHIMMER, max_global_flicker_pct=round(g, 3), ok=v < SHIMMER and g < LIMIT)
            ok &= res[f"beat_{c}"]["ok"]
        continue
    p, q = map(int, spec.split("-"))
    S = luma(d, range(p, q + 1), (GW, GH))
    fl = flicker(S, p)
    pos, hits = [k for k in range(5, len(S) - 5, 5) if awake(p + k)], 0
    for k in pos:
        keep = S[k].copy()
        S[k] = keep * 1.03
        hits += blip(S, k, p) > LIMIT
        S[k] = keep
    r = dict(frames=len(S), first=p, last=q, max_global_flicker_pct=round(float(fl.max()), 3), flicker_frame=p + 2 + int(fl.argmax()), limit_pct=LIMIT, injected_3pct_blinks_caught=f"{hits}/{len(pos)}",
             luma_min=round(float(S.mean((1, 2)).min()), 2), luma_max=round(float(S.mean((1, 2)).max()), 2))
    r["eye_blinks"] = int((np.diff(BL[p - 1:q].astype(int)) == 1).sum())
    (quiet, qf), (stuck, sf), caught, tried = freezes(S, p)
    due, seen, dark = blinks(S, p)
    r.update(blinks_seen=f"{seen}/{due}", dark_with_open_eyes=dark[:8], min_frame_change=round(quiet, 2), quietest_frame=qf, frame_change_limit=STILL, stuck_patch_tiles=stuck, stuck_patch_frame=sf, stuck_patch_limit=PATCH,
             injected_freezes_caught=f"{caught}/{tried}")
    r["ok"] = bool(fl.max() < LIMIT and hits == len(pos) and quiet >= STILL and stuck < PATCH and caught == tried and seen == due and not dark)
    res[nm] = r
    ok &= r["ok"]
    folders.append((p, q, d))
whole = next((d for p, q, d in folders if (p, q) == (1, W.FRAMES)), None)
if whole:
    res["lineage"] = lineage(whole, range(1, W.FRAMES + 1))
    ok &= res["lineage"]["ok"]
todo = {n: s for n, s in CLIPS.items() if whole or os.path.exists(f"{WHERE}/{n}")}      # a whole film without its three clips is no proof; without a film only what is there is looked at
if todo:
    with cf.ThreadPoolExecutor(3) as ex:
        jobs = {}
        for n, (a, b) in todo.items():
            p, q, d = next((x for x in folders if x[0] <= a and b <= x[1]), (0, 0, None))
            jobs[n] = ex.submit(clip, f"{WHERE}/{n}", d, a, b, (p, q))
        res["clips"] = {n: j.result() for n, j in jobs.items()}
    twins = len({c.get("sha256", n) for n, c in res["clips"].items()}) < len(todo)
    ok &= all(c["ok"] for c in res["clips"].values()) and not twins
res["pass"] = bool(ok)
res["scene"] = manifest.scene()      # which film this proves
with open(sys.argv[1] + ".tmp", "w") as h:
    json.dump(res, h, indent=1)
    h.flush(); os.fsync(h.fileno())
os.replace(sys.argv[1] + ".tmp", sys.argv[1])
print("MOTION", json.dumps(res))
for n, v in [*res.get("clips", {}).items(), ("lineage", res.get("lineage", {}))]:
    for q in v.get("wrong", []):
        print("[motion]", n, q, file=sys.stderr)
sys.exit(0 if ok else 1)
