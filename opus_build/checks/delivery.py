"""Proof on the finished sound, and on the finished film, that they are what may be handed over. It reads the files themselves and shares no code with
what made them.

  python3 checks/delivery.py --audio MIX.wav|FILM.mp4 [--video FILM.mp4] [--timeline camera_timeline.json] --out OUT.json
  python3 checks/delivery.py --self-test [--timeline camera_timeline.json] [--out OUT.json]

Ends with 0 when every check holds and with 1 when one does not; what cannot be read or measured does not hold.

sound      one stereo stream at 48 kHz, 60 s, finite, no clipping, EBU R128 loudness and true peak.
stereo     every second of it (1 s windows, half a second apart): both channels alive and in balance, and a real difference between them.
dropouts   the level over 50 ms, sample by sample, against the half second around it. A pause in the speech falls back to the rain, a hole falls through it.
timeline   (--timeline) the plan itself is sound, and the mix was made from it: both clacks of the door latch and all footfalls together (one alone drowns in the
           rain, the average over all of them does not) stand on their frames, frame f at (f - 1) / fps. A mix that is one frame late is 33 ms off; 5 are allowed.
film       (--video) 1,800 decoded frames on a clean 1/30 s grid, native size, sRGB on BT.709 written in the tags, as long as its sound; and what is heard in
           it is the mix given as --audio, second by second: left, right and the difference. A clip without sound is a preview and never passes.

The self-test mixes the real Cut 7 twice in a scratch directory, from the timeline and from the builder's own copy of it, with the takes on disk. Both have to
pass and to be the same file. Then faults are put in, one at a time, and each has to be caught by the check that is there for it.
"""
import argparse, ast, concurrent.futures as cf, hashlib, json, math, os, re, shutil, signal, subprocess, sys, tempfile
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILDER, CUT7 = f"{REPO}/audio/build_noir_audio.py", f"{REPO}/docs/rounds/opus-r21/camera_timeline.json"
SR, FPS, FRAMES, SECONDS = 48000, 30, 1800, 60.0
# in brackets: the Cut 7 master of R21
LENGTH = .05                                                 # s either way
LOUD, LOUD_TOL, PEAK = -16.0, 1.0, -1.0                      # LUFS, LU either way, dBTP (-16.0, -1.6)
FLAT = 2                                                     # samples in a row at full scale (0)
ALIVE, BALANCE = -50.0, 12.0                                 # quietest second of a channel, dBFS (-32.6); one channel over the other, dB (4.5)
SIDE, SIDE_MID = -55.0, -35.0                                # difference of the channels over their sum, dB: in every second (-45.3: the voice, alone, close to the ear) and in the middle one of all seconds (-24.6)
WIN, HOP, EDGE = 2400, 1200, 24000                           # samples: 50 ms, 25 ms, and the half second at either end where the fades are
DROP, SILENT = 25.0, -50.0                                   # dB under the half second around it (21.9), or so quiet as nothing here is, dBFS (-39.8)
SLIP, CLACK, TREAD = 5.0, 12.0, 2.5                          # ms off its frame (.1, .1 and 1); dB a latch stands out of the 200 ms around it (20); dB the average footfall does (4.4, and 1.1 when the mix was made for other steps)
DRIFT = .040                                                 # s between picture and sound
SAME = dict(L=(.995, .10), R=(.995, .10), side=(.95, .32))   # film against mix in one window: agreement at zero lag, error over signal
HUSH, LEAN = -60.0, .10                                      # error allowed where there is next to nothing to compare, dBFS; dB the balance may change
TAGS = dict(color_primaries="bt709", color_transfer="iec61966-2-1", color_space="bt709", color_range="tv")
HEROES = {"KF3627", "MINIBUS", "LD7281", "TX3"}              # who may be heard going by
SURFACES = {"wood", "tile", "stairs", "stone", "puddle"}
db = lambda p: 10 * np.log10(np.maximum(p, 1e-15))           # of a mean square


class Book(list):
    def check(self, name, ok, got, want):
        """One line of the report. `got` is plain data; a number that is not finite never holds."""
        flat = [got] if not isinstance(got, (list, tuple, dict)) else list(got.values()) if isinstance(got, dict) else list(got)
        sane = all(math.isfinite(v) for v in flat if isinstance(v, float))
        self.append(dict(name=name, ok=bool(ok) and sane, got=got if sane else repr(got), want=want))

    def attempt(self, name, stage, *a):
        """Run a stage; when it breaks down, that is a line of the report as well."""
        try:
            return stage(self, *a)
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, subprocess.CalledProcessError) as e:
            said = getattr(e, "stderr", None) or f"{type(e).__name__}: {e}"
            self.append(dict(name=name, ok=False, got=(said if isinstance(said, str) else said.decode(errors="replace")).strip().splitlines()[-1], want="can be measured"))

    failed = property(lambda self: [r["name"] for r in self if not r["ok"]])


def run(*cmd, text=True, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=text, check=True, **kw)


def sha(path):
    with open(path, "rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def streams(path, kind):
    return [s for s in json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", path).stdout)["streams"] if s["codec_type"] == kind]


# --- sound ----------------------------------------------------------------------------------------------------------------------
def decode(path, channels):
    raw = run("ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-c:a", "pcm_f32le", "-f", "f32le", "-", text=False).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, channels).astype(np.float64)


def r128(path):
    """Integrated loudness (LUFS) and true peak (dBTP)."""
    err = run("ffmpeg", "-nostats", "-i", path, "-map", "0:a:0", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-").stderr
    err = err[err.rindex("Summary:"):]
    return tuple(float(re.search(rf"{k}:\s+(\S+) {u}", err)[1]) for k, u in (("I", "LUFS"), ("Peak", "dBFS")))


def longest(mask):
    """Length of the longest run of True."""
    e = np.flatnonzero(np.diff(np.r_[0, mask.astype(np.int8), 0]))
    return int((e[1::2] - e[::2]).max()) if len(e) else 0


def each_second(x):
    """Per 1 s window: left and right (dBFS), difference over sum (dB), agreement of the channels (1 = the same, -1 = turned over)."""
    out = []
    for i in range(0, len(x) - SR + 1, SR // 2):
        l, r = x[i:i + SR].T
        out.append((db((l * l).mean()), db((r * r).mean()), db(((l - r) ** 2).mean()) - db(((l + r) ** 2).mean()), (l * r).sum() / max(math.sqrt((l * l).sum() * (r * r).sum()), 1e-12)))
    return np.array(out)


def holes(x):
    """([(channel, second it begins, seconds, dB under what is around it)], the deepest natural dip in dB). Every position of the window is looked at, so
    50 ms of nothing cannot fall between two of them."""
    n, found, dip = len(x), [], 0.0
    if n < 2 * EDGE + SR:
        raise ValueError("too short to look for dropouts")
    near = np.r_[-10:-2, 3:11]                                # 75 to 250 ms before and after, in hops: a hole of 100 ms does not weigh on its own yardstick
    for c in range(x.shape[1]):
        e = np.cumsum(np.r_[0, x[:, c] ** 2])
        lev = db((e[WIN:] - e[:-WIN]) / WIN)                  # [i]: the 50 ms from sample i on
        grid = lev[::HOP]
        around = np.median(grid[np.clip(np.arange(len(grid))[:, None] + near, 0, len(grid) - 1)], axis=1)
        under = np.interp(np.arange(len(lev)), np.arange(len(grid)) * HOP, around) - lev
        bad = (under >= DROP) | (lev <= SILENT)
        bad[:EDGE] = bad[n - EDGE - WIN + 1:] = False
        ends = np.flatnonzero(np.diff(np.r_[0, bad.astype(np.int8), 0]))
        for a, b in zip(ends[::2], ends[1::2]):
            found.append(("LR"[c], round(a / SR, 3), round((b - a - 1 + WIN) / SR, 3), round(float(under[a:b].max()), 1)))
        dip = max(dip, float(under[EDGE:n - EDGE - WIN + 1].max()))
    return found, round(dip, 2)


def sound(book, path, tag=""):
    """All checks on one sound track. Returns it decoded, for those that compare it with something."""
    s = streams(path, "audio")
    form = [(int(q["sample_rate"]), int(q["channels"])) for q in s]
    book.check(tag + "one stereo stream at 48 kHz", form == [(SR, 2)], form, [(SR, 2)])
    if not form:
        raise ValueError("there is no sound in it")
    x = decode(path, form[0][1])
    finite = bool(np.isfinite(x).all())
    book.check(tag + "every sample is a number", finite and len(x) > 0, finite, True)
    book.check(tag + "60 s long", abs(len(x) / form[0][0] - SECONDS) <= LENGTH, round(len(x) / form[0][0], 4), [SECONDS - LENGTH, SECONDS + LENGTH])
    if not finite or not len(x) or form[0] != (SR, 2):
        raise ValueError("nothing here to measure")
    loud, peak = r128(path)
    book.check(tag + "loudness (LUFS)", abs(loud - LOUD) <= LOUD_TOL, loud, [LOUD - LOUD_TOL, LOUD + LOUD_TOL])
    book.check(tag + "true peak (dBTP)", peak <= PEAK, peak, f"<= {PEAK}")
    flat = max(longest(np.abs(x[:, c]) >= .9999) for c in (0, 1))
    book.check(tag + "no run of clipped samples", flat <= FLAT, flat, f"<= {FLAT}")
    w = each_second(x)
    low, lean = w[:, :2].min(0), np.abs(w[:, 0] - w[:, 1])
    book.check(tag + "both channels alive in every second (dBFS)", (low >= ALIVE).all(), low.round(1).tolist(), f">= {ALIVE}")
    book.check(tag + "channels in balance in every second (dB)", lean.max() <= BALANCE, round(float(lean.max()), 2), f"<= {BALANCE}")
    book.check(tag + "left and right differ in every second (dB)", w[:, 2].min() >= SIDE and np.median(w[:, 2]) >= SIDE_MID, dict(least=round(float(w[:, 2].min()), 1), middle=round(float(np.median(w[:, 2])), 1), windows=len(w)), dict(least=SIDE, middle=SIDE_MID))
    book.check(tag + "no channel is turned over (correlation)", w[:, 3].min() > 0, round(float(w[:, 3].min()), 3), "> 0")
    h, dip = holes(x)
    book.check(tag + "no dropout of 50 ms or more", not h, dict(found=h[:20], count=len(h), deepest_dip_db=dip), dict(count=0, under_db=DROP, silent_dbfs=SILENT))
    return x


# --- timeline -------------------------------------------------------------------------------------------------------------------
def plan(book, tl):
    """The timeline by itself."""
    clock = [tl["fps"], tl["frames"], tl["duration_s"], tl.get("clock", {}).get("first_frame", 1)]
    book.check("timeline: fps, frames, seconds, first frame", clock == [FPS, FRAMES, SECONDS, 1], clock, [FPS, FRAMES, SECONDS, 1])
    D, K, S = tl["door"], tl["lookdown"], tl["seated"]
    runs = [[D["open_start_frame"], D["open_peak_frame"], *([D["open_settle_frame"]] if "open_settle_frame" in D else []), D["close_start_frame"], D["close_end_frame"]], [K["plant_frame"], K["release_frame"]],
            [S["rise_start_frame"], S["standing_frame"], S["sit_start_frame"], *S.get("boots_up_frames", [])]]
    book.check("timeline: beats in order", all(1 <= r[0] and r[-1] <= FRAMES and r == sorted(set(r)) for r in runs), runs, f"rising, 1..{FRAMES}")
    f = [q["frame"] for q in tl["footsteps"]]
    odd = [q["frame"] for q in tl["footsteps"] if q["side"] not in ("L", "R") or q["surface"] not in SURFACES]
    book.check("timeline: footfalls", f and f == sorted(set(f)) and 1 <= f[0] and f[-1] <= FRAMES and not odd, dict(count=len(f), odd=odd), "in order, each with a side and a surface")
    v = tl["vehicle_passbys"]
    names = [q["name"] for q in v]
    book.check("timeline: only the approved four go by", len(set(names)) == len(names) and {*names} <= HEROES and all(1 <= q["enter_frame"] <= q["peak_frame"] <= q["exit_frame"] <= FRAMES for q in v), names, sorted(HEROES))


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def envelope(x, win):
    """Level (dB) of the `win` samples centred on each sample."""
    e = np.cumsum(np.r_[0, x * x])
    i = np.arange(len(x))
    return db((e[np.minimum(i + win // 2, len(x))] - e[np.maximum(i - win // 2, 0)]) / win)


def in_step(book, tl, x):
    """Does the mix stand on this timeline? Frame f is on screen from (f - 1) / fps."""
    m, at = x.mean(1), lambda f: round((f - 1) * SR / tl["fps"])
    clack = envelope(band(m, 4000, 10000), 576)               # the brass of the latch rings where neither rain nor timber has much
    for name, f in (("opens", tl["door"]["open_start_frame"]), ("falls home", tl["door"]["close_end_frame"])):
        w = clack[at(f) - SR // 10:at(f) + SR // 10 + 1]
        off, out = (int(w.argmax()) - SR // 10) / SR * 1000, float(w.max() - np.median(w))
        book.check(f"in step: the latch {name} on f{f} (ms off, dB out)", abs(off) <= SLIP and out >= CLACK, [round(off, 2), round(out, 1)], [f"+/- {SLIP}", f">= {CLACK}"])
    tread, lag = envelope(band(m, 400, 3000), 480), np.arange(-100, 101)
    hits = np.array([at(q["frame"]) for q in tl["footsteps"]])
    mean = tread[np.clip(hits[:, None] + lag * (SR // 1000), 0, len(m) - 1)].mean(0)
    off, out = int(lag[mean.argmax()]), float(mean.max() - np.median(mean[np.abs(lag) > 40]))
    book.check(f"in step: {len(hits)} footfalls together (ms off, dB out)", abs(off) <= SLIP and out >= TREAD, [off, round(out, 2)], [f"+/- {SLIP}", f">= {TREAD}"])


# --- film -----------------------------------------------------------------------------------------------------------------------
def picture(book, path, size):
    """The picture of a film. Returns (second of its first frame, seconds it lasts)."""
    s = streams(path, "video")
    book.check("film: one picture stream", len(s) == 1, len(s), 1)
    q = s[0]
    form = [q["codec_name"], q["width"], q["height"], q.get("sample_aspect_ratio", "1:1"), q["pix_fmt"], q.get("field_order", "progressive")]
    book.check("film: H.264, native size, square pixels", form == ["h264", *size, "1:1", "yuv420p", "progressive"], form, ["h264", *size, "1:1", "yuv420p", "progressive"])
    rate = [q["r_frame_rate"], q["avg_frame_rate"]]
    book.check("film: 30 frames a second", rate == [f"{FPS}/1"] * 2, rate, [f"{FPS}/1"] * 2)
    tags = {k: q.get(k, "not said") for k in TAGS}
    book.check("film: sRGB on BT.709 in the tags", tags == TAGS, tags, TAGS)
    p = run("ffprobe", "-v", "error", "-threads", 8, "-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time", "-of", "csv=p=0", path)
    t = np.array([float(v.strip(",")) for v in p.stdout.split()])
    book.check("film: 1,800 frames decode without a complaint", len(t) == FRAMES and not p.stderr.strip(), dict(frames=len(t), errors=p.stderr.strip()[-200:]), dict(frames=FRAMES, errors=""))
    late = float(np.abs(t - t[0] - np.arange(len(t)) / FPS).max())
    book.check("film: a frame every 1/30 s, none twice, none left out (s off)", late <= .001, round(late, 6), "<= 0.001")
    return float(t[0]), len(t) / FPS


def together(book, t0, long, start, samples):
    gap = dict(start=round(start - t0, 4), length=round(samples / SR - long, 4), end=round(start + samples / SR - t0 - long, 4))
    book.check("film: picture and sound begin, last and end together (s)", max(map(abs, gap.values())) <= DRIFT, gap, f"+/- {DRIFT}")


def same(book, film, mix):
    """What the film plays is this mix, on one clock and with one gain: neither is fitted here."""
    n = min(len(film), len(mix))
    view = lambda x: dict(L=x[:n, 0], R=x[:n, 1], side=x[:n, 0] - x[:n, 1])
    a, b, bad, seen, worst = view(mix), view(film), [], 0, {k: [1.0, 0.0] for k in SAME}
    starts = range(0, n - SR + 1, SR // 2)
    for i in starts:
        lean = []
        for k, (agree, err) in SAME.items():
            p, q = a[k][i:i + SR], b[k][i:i + SR]
            P, Q, E = (p * p).mean(), (q * q).mean(), ((p - q) ** 2).mean()
            if db(P) > -55:
                got = [float((p * q).mean() / max(math.sqrt(P * Q), 1e-15)), math.sqrt(E / P)]
                worst[k] = [min(worst[k][0], got[0]), max(worst[k][1], got[1])]
                ok = got[0] >= agree and got[1] <= err
                if k != "side":
                    lean.append(db(P) - db(Q))
            else:
                ok = db(E) <= HUSH
            if not ok:
                bad.append((i / SR, k))
        if len(lean) == 2:
            seen += 1
            if abs(lean[0] - lean[1]) > LEAN:
                bad.append((i / SR, "balance"))
    book.check("film: it plays this mix in every second (agreement, error)", len(starts) > 0 and not bad, dict(windows=len(starts), with_both_channels=seen, differ=bad[:20], count=len(bad), **{k: [round(v, 5) for v in w] for k, w in worst.items()}), SAME)


# --- the whole proof ------------------------------------------------------------------------------------------------------------
def prove(audio, video=None, timeline=None, size=(1920, 1080)):
    book = Book()
    x = book.attempt("the sound can be read", sound, audio)
    if timeline:
        tl = None
        try:
            with open(timeline) as h:
                tl = json.load(h)
        except (OSError, ValueError) as e:
            book.check("the timeline can be read", False, str(e), "JSON")
        if tl is not None:
            book.attempt("the timeline is complete", plan, tl)
            if x is not None:
                book.attempt("the mix can be held against the timeline", in_step, tl, x)
    if video:
        seen = book.attempt("the picture can be read", picture, video, size)
        own = os.path.realpath(video) == os.path.realpath(audio)
        y = x if own else book.attempt("the film can be heard", sound, video, "film: ")
        if seen and y is not None:
            book.attempt("the film has a clock", lambda b: together(b, *seen, float(streams(video, "audio")[0]["start_time"]), len(y)))
            if not own and x is not None:
                same(book, y, x)
    files = {k: dict(name=os.path.basename(p), sha256=sha(p) if os.path.isfile(p) else None) for k, p in (("audio", audio), ("video", video), ("timeline", timeline)) if p}
    return dict(ok=not book.failed and bool(book), files=files, ffmpeg=run("ffmpeg", "-version").stdout.splitlines()[0], checks=list(book))


def write(path, data):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as h:
        json.dump(data, h, indent=1, allow_nan=False)
    os.replace(tmp, path)


# --- self-test ------------------------------------------------------------------------------------------------------------------
def encode(path, x, codec="pcm_s24le"):
    run("ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", SR, "-ac", 2, "-i", "-", "-c:a", codec, path, text=False, input=x.astype("<f4").tobytes())
    return path


def tree(*roots):
    """Everything in the source folders: names, times and content."""
    return {p: (os.stat(p).st_mtime_ns, sha(p)) for r in roots for d, _, fs in os.walk(r) for p in sorted(f"{d}/{f}" for f in fs)}


def mixer():
    """A Python that can run the builder."""
    for p in dict.fromkeys(filter(None, (os.environ.get("AUDIO_PY"), sys.executable, shutil.which("python3"), "/usr/bin/python3"))):
        if subprocess.run([p, "-c", "import numpy, scipy, soundfile"], capture_output=True).returncode == 0:
            return p
    raise SystemExit("[delivery] no Python with numpy, scipy and soundfile: set AUDIO_PY")


def gaps(x, long, seed):
    """Holes put in all along the mix, at odd places and in turn on the left, the right and both: (how many, how many were found, how many were found that are not there)."""
    rng, spots = np.random.default_rng(seed), np.arange(1.0, 58.6, 1.5)
    y, put = x.copy(), []
    for k, t in enumerate(spots):
        a, ch = int((t + rng.random()) * SR), ((0,), (1,), (0, 1))[k % 3]
        y[a:a + round(long * SR), ch] = 0
        put += [("LR"[c], a / SR) for c in ch]
    found = holes(y)[0]
    hit = lambda p, h: h[0] == p[0] and h[1] < p[1] + long and h[1] + h[2] > p[1]
    return len(put), sum(any(hit(p, h) for h in found) for p in put), sum(not any(hit(p, h) for p in put) for h in found)


def self_test(timeline):
    book, py = Book(), mixer()
    with open(timeline) as h:
        tl = json.load(h)
    with open(BUILDER) as h:
        uses = {(a.name if isinstance(n, ast.Import) else n.module or "").split(".")[0] for n in ast.walk(ast.parse(h.read())) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    net = sorted(uses & {"urllib", "http", "requests", "httpx", "aiohttp", "socket", "websockets", "elevenlabs"})
    book.check("the builder has nothing to call anybody with", not net, net, [])
    sources = [f"{REPO}/audio/{d}" for d in ("voice_reference", "auditions_elevenlabs", "cc0_library")] + [os.environ.get("ELEVEN_VO_DIR") or f"{os.environ.get('NOIR_AUDIO_CACHE') or REPO + '/audio/.cache'}/noir_vo_stern2"]
    before = tree(*sources)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))     # so that the scratch directory goes even then
    with tempfile.TemporaryDirectory(prefix="hk-delivery-") as T, cf.ThreadPoolExecutor(8) as pool:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("ELEVENLABS", "ELEVEN_API", "XI_API"))} | dict(DECODE_CACHE=f"{T}/decoded", CUDA_VISIBLE_DEVICES="", PYTHONDONTWRITEBYTECODE="1")

        def mix(name, *extra):
            p = subprocess.run([py, BUILDER, "--vo-engine", "elevenlabs", "--out", f"{T}/{name}.wav", *extra], capture_output=True, text=True, env=env)
            if p.returncode:
                raise SystemExit(f"[delivery] the builder failed:\n{p.stdout}{p.stderr}")
            return p.stdout + p.stderr
        # --- two mixes at once, into one empty cache
        logs = dict(zip(("timeline", "fallback"), pool.map(lambda a: mix(*a), (("timeline", "--timeline", timeline), ("fallback",)))))
        own = json.loads(run(py, "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); import build_noir_audio as b; print(json.dumps(b.default_timeline()))", os.path.dirname(BUILDER), env=env).stdout)
        steps = {k: [(q["frame"], q["side"], q["surface"]) for q in t["footsteps"]] for k, t in (("timeline", tl), ("fallback", own))}
        book.check("the builder's own Cut 7 has the footfalls of the timeline", steps["timeline"] == steps["fallback"], {k: len(v) for k, v in steps.items()}, "the same, one by one")
        apart = [k for k in ("fps", "frames", "duration_s", "hero_frames", "lookdown", "vehicle_passbys") if own[k] != tl[k]] + [f"{k}.{q}" for k in ("door", "seated") for q in tl[k] if own[k].get(q) != tl[k][q]]
        book.check("and its beats and pass-bys", not apart, apart, [])
        for k, log in logs.items():
            late, n = log.count("LATE"), [int(v) for v in re.findall(r"(\d+) footfalls", log)]
            book.check(f"{k} mix: every line in time, every footfall in", late == 0 and n == [len(tl["footsteps"])], dict(late=late, footfalls=n), dict(late=0, footfalls=[len(tl["footsteps"])]))
        sums = {k: sha(f"{T}/{k}.wav") for k in logs}
        book.check("both mixes are the same file", len({*sums.values()}) == 1, sums, "one sha256")
        # --- the real thing passes
        good = f"{T}/timeline.wav"
        clean = list(pool.map(lambda a: prove(*a), ((good, None, timeline), (f"{T}/fallback.wav", None, timeline), (good,), (f"{T}/fallback.wav",))))
        for name, r in zip(("mix from the timeline, against it", "mix from the fallback, against the timeline", "mix from the timeline, by itself", "mix from the fallback, by itself"), clean):
            book.check(f"accepted: {name}", r["ok"], [c["name"] for c in r["checks"] if not c["ok"]], [])
        # --- and nothing else
        x = decode(good, 2)
        hole, mute, mono, hot = x.copy(), x.copy(), np.repeat(x.mean(1, keepdims=True), 2, 1), x.copy()
        hole[22 * SR:22 * SR + SR // 10] = 0
        mute[:, 1] = 0
        k = int(np.abs(x).max(1).argmax())
        hot[k - 960:k + 960] *= 1.25 / np.abs(x).max()         # 40 ms: the loudness does not notice
        slip = np.roll(x, SR // FPS, axis=0)
        faults = (("100 ms of nothing at 22 s", hole, "no dropout of 50 ms or more"), ("right channel mute", mute, "both channels alive in every second (dBFS)"), ("both channels the same", mono, "left and right differ in every second (dB)"),
                  ("a peak over full scale", hot, "true peak (dBTP)"), ("cut off at 58 s", x[:58 * SR], "60 s long"), ("one frame late", slip, "in step: the latch opens"))

        def fault(j):
            name, y, by = faults[j]
            p = encode(f"{T}/fault{j}.wav", y, "pcm_f32le")
            return [prove(p, None, timeline if by.startswith("in step") else None) for _ in range(2)]
        for (name, _, by), (r, again) in zip(faults, pool.map(fault, range(len(faults)))):
            bad = [c["name"] for c in r["checks"] if not c["ok"]]
            book.check(f"caught: {name}", any(b.startswith(by) for b in bad) and r == again, bad, f"{by} (twice the same)")
        for long in (.050, .100, .400):
            put, got, extra = gaps(x, long, 408)
            book.check(f"caught: holes of {long * 1000:.0f} ms all along the mix", put == got and extra == 0, dict(put=put, found=got, elsewhere=extra), "each one, and no other")
        wrong = json.loads(json.dumps(tl))
        wrong["vehicle_passbys"].append(dict(wrong["vehicle_passbys"][-1], name="FARCAR_TX3_01"))
        b = Book()
        plan(b, wrong)
        book.check("caught: a follower goes by", b.failed == ["timeline: only the approved four go by"], b.failed, "timeline: only the approved four go by")
        # --- film: a test card in the place of the picture
        card = lambda p, *tags: run("ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=1920x1080:r={FPS}:d={SECONDS}", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", 30, "-threads", 16, *tags, p) and p
        srgb = ("-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709", "-color_range", "tv")
        tagged, plain = pool.map(lambda a: card(*a), ((f"{T}/tagged.mp4", *srgb), (f"{T}/plain.mp4",)))

        def film(name, pic, wav, *cut):
            snd = ("-i", wav, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k", "-threads", 1) if wav else ("-map", "0:v")
            run("ffmpeg", "-y", "-v", "error", "-i", pic, *snd, "-c:v", "copy", *cut, f"{T}/{name}.mp4")
            return prove(good, f"{T}/{name}.mp4", timeline)
        swap, brief = encode(f"{T}/swap.wav", np.where(((np.arange(len(x)) >= 20 * SR) & (np.arange(len(x)) < 32 * SR))[:, None], x[:, ::-1], x)), encode(f"{T}/brief.wav", x[:len(x) - SR // 10])
        films = (("film", tagged, good, None), ("no colour in the tags", plain, good, "film: sRGB on BT.709 in the tags"), ("a frame missing", tagged, good, "film: 1,800 frames decode without a complaint", "-frames:v", FRAMES - 1),
                 ("sound 100 ms short", tagged, brief, "film: picture and sound begin, last and end together (s)"), ("left and right swapped from 20 to 32 s", tagged, swap, "film: it plays this mix in every second (agreement, error)"), ("no sound", tagged, None, "the film can be heard"))
        for (name, _, _, by, *_), r in zip(films, pool.map(lambda j: film(f"film{j}", *films[j][1:3], *films[j][4:]), range(len(films)))):
            bad = [f"{c['name']}: {c['got']}" if by is None else c["name"] for c in r["checks"] if not c["ok"]]
            book.check("accepted: a film with this sound" if by is None else f"caught: a film, {name}", r["ok"] if by is None else by in bad, bad, by or [])
    book.check("the scratch directory is gone", not os.path.exists(T), os.path.exists(T), False)
    after = tree(*sources)
    book.check("recordings and takes are as they were", before == after and len(before) > 0, dict(files=len(before), touched=[os.path.relpath(p, REPO) for p in {*before, *after} if before.get(p) != after.get(p)]), "nothing touched")
    return dict(ok=not book.failed, builder=sha(BUILDER), timeline=sha(timeline), mix=sums["timeline"], checks=list(book), clean=clean[0]["checks"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", help="the mix, or a film that has it")
    ap.add_argument("--video", help="the film")
    ap.add_argument("--timeline", help="camera_timeline.json the mix was made from")
    ap.add_argument("--size", default="1920x1080", help="of the picture (default: native, %(default)s)")
    ap.add_argument("--out", help="where the report goes")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        r = self_test(a.timeline or CUT7)
    elif a.audio and a.out:
        r = prove(a.audio, a.video, a.timeline, tuple(int(v) for v in a.size.split("x")))
    else:
        ap.error("--audio and --out, or --self-test")
    if a.out:
        write(a.out, r)
    for c in r["checks"]:
        print(f"[delivery] {'PASS' if c['ok'] else 'FAIL'}  {c['name']}  {json.dumps(c['got'], ensure_ascii=False)}" + ("" if c["ok"] else f"  wanted {json.dumps(c['want'], ensure_ascii=False)}"))
    print(f"[delivery] {'PASS' if r['ok'] else 'FAIL'}: {sum(c['ok'] for c in r['checks'])} of {len(r['checks'])}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
