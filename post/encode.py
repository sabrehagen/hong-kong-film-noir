"""Develop rendered scene-linear EXR frames with post/eye.py in parallel and encode final H.264 BT.709 MP4 + spatial AAC audio.
Usage:
  python3 post/encode.py --exr render/frames --audio audio/mix.wav --out neon-city-pov.mp4 [--first 1 --last 1800 --jobs 16]
"""
import os, sys, re, time, subprocess
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

FF = "ffmpeg"
VF = "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"
X264 = "-c:v libx264 -preset slow -crf 16 -tune film -profile:v high -level 4.2 -g 60 -bf 3 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv".split()


def work(job):
    import cv2
    cv2.setNumThreads(2)
    import exrio, eye, adapt
    f, p = job
    rgb, _ = exrio.read(p)
    y = eye.finish(rgb, adapt.state(f))
    return f, y.shape[1::-1], np.rint(np.clip(y, 0.0, 1.0) * 65280.0).astype("<u2").tobytes()


def measure_lufs(audio_path):
    r = subprocess.run(
        [FF, "-hide_banner", "-i", audio_path, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True
    ).stderr
    s = r[r.rindex("Summary"):]
    i_lufs = float(re.search(r"I:\s+(-?[\d.]+)", s).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+)", s).group(1))
    return i_lufs, peak


def main():
    av = sys.argv[1:]
    o = lambda n, d=None: av[av.index("--" + n) + 1] if "--" + n in av else d
    exr_dir = o("exr", os.path.join(ROOT, "render", "frames"))
    out = o("out", os.path.join(ROOT, "neon-city-pov.mp4"))
    au = o("audio")
    a0 = int(o("first", 1))
    a1 = int(o("last", 1800))
    jobs_n = int(o("jobs", 16))

    import adapt
    adapt.build_eye_curve()

    jobs = [(f, os.path.join(exr_dir, f"f{f:04d}.exr")) for f in range(a0, a1 + 1)]
    miss = [f for f, p in jobs if not os.path.exists(p)]
    if miss:
        sys.exit(f"{len(miss)} missing EXR frames, first few: {miss[:10]}")

    snd, af = [], []
    if au and os.path.exists(au):
        i_lufs, pk = measure_lufs(au)
        gain = -16.0 - i_lufs
        print(f"Audio {au}: {i_lufs:.2f} LUFS, peak {pk:.2f} dB -> applying {gain:+.2f} dB", flush=True)
        snd = ["-ss", f"{(a0 - 1) / 30.0:.4f}", "-i", au]
        af = ["-map", "0:v", "-map", "1:a", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.80:attack=2:release=60:level=disabled", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest"]

    t0 = time.time()
    ff = None
    tmp = out + ".part.mp4"
    with Pool(jobs_n) as pool:
        for i, (f, (w, h), buf) in enumerate(pool.imap(work, jobs, chunksize=2)):
            if ff is None:
                cmd = [
                    FF, "-v", "error", "-y",
                    "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                    *snd, "-vf", VF, *X264, *af, "-movflags", "+faststart", tmp,
                ]
                ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            ff.stdin.write(buf)
            if (i + 1) % 60 == 0 or (i + 1) == len(jobs):
                el = time.time() - t0
                print(f"ENCODED {i+1}/{len(jobs)} (f{f:04d}) | {el/(i+1):.2f}s/f | elapsed {el:.0f}s", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg encoding failed")
    os.replace(tmp, out)
    print(f"DONE {out} ({os.path.getsize(out)/1e6:.1f} MB) in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
