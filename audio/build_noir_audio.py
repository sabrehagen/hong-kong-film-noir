#!/usr/bin/env python3
"""
Cinema-grade Film Noir + CC0/Public Domain Hong Kong Kowloon POV Soundscape Builder.

Replaces harsh synthetic noise with ear-verified CC0 / Public Domain studio WAVs &
real Hong Kong / Asian field recordings (audio/cc0_library/), plus a high-fidelity
gravelly Film Noir private detective voiceover:
  - Default (`--vo-engine qwen3`): Qwen3-TTS-12Hz-1.7B-VoiceDesign + 1.7B-Base
    speaker-locked noir detective clone with gentle 24 kHz studio ribbon-mic EQ,
    dark-room plate, and smooth sidechain ducking.
  - Legacy fallback (`--vo-engine kokoro`): Kokoro-82M ONNX (`0.78*am_onyx + 0.22*bm_george`).
  - Final film voice (`--vo-engine elevenlabs`): the approved ElevenLabs "Stern 2" takes (audio/voice_reference/README.md),
    read from disk, close-mic at +1.5 dB. Nothing here ever calls the ElevenLabs API.

Every event is placed from the camera timeline; without --timeline the owner-approved Cut 7 is used, which gives the same mix to
the bit as docs/rounds/opus-r21/camera_timeline.json. Frame 1 is t = 0 (seconds() below is the only place where frames become time), and
what is lined up with a frame is the loudest moment of the recording, not the start of its file.

The recordings and the takes are only ever read. The mix replaces --out in one piece, and only when its loudness is right.

Usage:
    python3 audio/build_noir_audio.py [--vo-engine qwen3|kokoro|elevenlabs] [--timeline path/to/camera_timeline.json] [--out audio/mix_noir_qwen3_preview.wav]
"""
import argparse
import functools
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt, lfilter, sosfilt, sosfiltfilt

SR = 48000
ROOT = Path(os.environ.get("HK_REPO_ROOT") or Path(__file__).resolve().parent.parent)
LIB = ROOT / "audio" / "cc0_library"
SCRATCH_VO = Path(os.environ.get("NOIR_AUDIO_CACHE") or (ROOT / "audio" / ".cache"))
KOKORO_PY = Path(os.environ.get("KOKORO_PY") or (SCRATCH_VO / "tts_venv" / "bin" / "python"))
KOKORO_MODEL = Path(os.environ.get("KOKORO_MODEL") or (SCRATCH_VO / "kokoro_models" / "kokoro-v1.0.onnx"))
KOKORO_VOICES = Path(os.environ.get("KOKORO_VOICES") or (SCRATCH_VO / "kokoro_models" / "voices-v1.0.bin"))
QWEN_PY = Path(os.environ.get("QWEN_PY") or (SCRATCH_VO / "qwen_tts_venv" / "bin" / "python"))
ELEVEN_VO_DIR = Path(os.environ.get("ELEVEN_VO_DIR") or (SCRATCH_VO / "noir_vo_stern2"))
VOICE_REF = ROOT / "audio" / "voice_reference"
QWEN_VO_DIR = Path(os.environ.get("QWEN_VO_DIR") or (SCRATCH_VO / "noir_vo_qwen3"))
DECODE_CACHE = Path(os.environ.get("DECODE_CACHE") or (SCRATCH_VO / "cc0_decoded_48k"))
SOURCES = (LIB, VOICE_REF, ROOT / "audio" / "auditions_elevenlabs", ELEVEN_VO_DIR)  # never written to
STERN2_SHA256 = (  # the approved takes, line 0 to 3
    "e3ba31ea434a5183ab244d24666b7ad0ef6b1d45b85afd7db5da7b21a8dee917",
    "6918e2f85940a26c33282a956d91efe28188207dac20629b34d0173d285b7aeb",
    "9656767fc3c12a98bfc2b6fb1e34a3d9ee00cd071edd936a8fd5719c3d34bc2b",
    "04e8393e0713df2e339acfa478fd7f98eddaf9adbf26def1086143fea2ad2191",
)
LUFS, LUFS_TOL, PEAK_MAX = -16.0, 0.3, -1.0  # what a finished mix has to measure: LUFS, LU either way, dBTP


def seconds(frame: float, fps: float) -> float:
    """When a frame comes on screen. Frames count from 1, time from 0."""
    return (frame - 1) / fps


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def writable(folder: Path) -> Path:
    """The folder, unless it lies in one of the source trees."""
    for src in SOURCES:
        if folder.resolve().is_relative_to(src.resolve()):
            raise PermissionError(f"{folder} belongs to the sources in {src}, which are read-only")
    return folder


# ---------------------------------------------------------------------------
# Audio loading & DSP helpers
# ---------------------------------------------------------------------------
@functools.cache
def _decoder() -> str:
    return subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=True).stdout.splitlines()[0]


def _replace(path: Path, data: bytes):
    """Put a whole file in place at once: a reader sees the old one or the new one, never half of one."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as h:
            h.write(data)
            h.flush()
            os.fsync(h.fileno())
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def load_audio(filename: str, stereo: bool = True) -> np.ndarray:
    """Load any CC0 library asset resampled cleanly to 48 kHz float32.

    A decoded copy is named after what it was made from (content of the source, format, decoder) and has its own SHA-256 beside it,
    written last. One that is missing, cut short or altered is decoded again.
    """
    src = LIB / filename
    if not src.exists():
        raise FileNotFoundError(f"Missing CC0 asset: {src}")
    ch = 2 if stereo else 1
    key = sha256(f"{sha256(src.read_bytes())} pcm_s16le {ch}ch {SR}Hz {_decoder()}".encode())
    cached = writable(DECODE_CACHE) / f"{src.stem}_{ch}ch_48k_{key[:16]}.wav"
    seal = cached.with_suffix(".sha256")
    data = cached.read_bytes() if cached.exists() and seal.exists() else None
    if data is None or sha256(data) != seal.read_text().strip():
        DECODE_CACHE.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=DECODE_CACHE, prefix=".decode_") as td:
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ar", str(SR), "-ac", str(ch), "-c:a", "pcm_s16le", f"{td}/48k.wav"],
                check=True,
            )
            data = Path(td, "48k.wav").read_bytes()
        _replace(cached, data)
        _replace(seal, sha256(data).encode())
    x, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    if sr != SR or x.shape[1] != ch or not len(x):
        raise ValueError(f"{cached}: {len(x)} samples, {x.shape[1]} channels at {sr} Hz")
    return x if stereo else x[:, 0]


def butter_filter(x: np.ndarray, cutoff, btype: str, order: int = 4) -> np.ndarray:
    nyq = SR * 0.5
    if isinstance(cutoff, (tuple, list)):
        wn = [max(10.0, min(nyq * 0.95, c)) / nyq for c in cutoff]
    else:
        wn = max(10.0, min(nyq * 0.95, cutoff)) / nyq
    sos = butter(order, wn, btype=btype, output="sos")
    if x.ndim == 1:
        return sosfiltfilt(sos, x).astype(np.float32)
    out = np.empty_like(x)
    for c in range(x.shape[1]):
        out[:, c] = sosfiltfilt(sos, x[:, c])
    return out


def rms_normalize(x: np.ndarray, target_dbfs: float = -24.0) -> np.ndarray:
    r = float(np.sqrt(np.mean(x * x) + 1e-12))
    target = 10.0 ** (target_dbfs / 20.0)
    return (x * (target / r)).astype(np.float32)


def fade_edges(x: np.ndarray, fade_in_s: float = 0.02, fade_out_s: float = 0.04) -> np.ndarray:
    x = x.copy()
    n = len(x)
    fi = min(int(fade_in_s * SR), n // 2)
    fo = min(int(fade_out_s * SR), n // 2)
    if fi > 1:
        w = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, fi, dtype=np.float32))
        x[:fi] *= w[:, None] if x.ndim == 2 else w
    if fo > 1:
        w = 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, fo, dtype=np.float32))
        x[-fo:] *= w[:, None] if x.ndim == 2 else w
    return x


def slice_loop(x: np.ndarray, start_s: float, dur_s: float, crossfade_s: float = 1.2) -> np.ndarray:
    """Extract a seamless stereo loop of exact length dur_s starting at start_s."""
    n_out = int(round(dur_s * SR))
    s0 = int(start_s * SR) % max(1, len(x) - SR)
    seg = x[s0:]
    if len(seg) >= n_out:
        return seg[:n_out].copy()
    # Crossfade tile cleanly
    xf = min(int(crossfade_s * SR), len(seg) // 3)
    out = np.zeros((n_out, x.shape[1]), dtype=np.float32) if x.ndim == 2 else np.zeros(n_out, dtype=np.float32)
    pos = 0
    first = True
    while pos < n_out:
        chunk = x if not first else seg
        first = False
        if pos == 0:
            take = min(len(chunk), n_out)
            out[:take] = chunk[:take]
            pos += take
        else:
            ov = min(xf, pos, len(chunk) // 2)
            rem = min(len(chunk) - ov, n_out - pos)
            if rem <= 0:
                break
            w = np.linspace(0.0, 1.0, ov, dtype=np.float32)
            if x.ndim == 2:
                w = w[:, None]
            out[pos - ov : pos] = out[pos - ov : pos] * (1.0 - w) + chunk[:ov] * w
            out[pos : pos + rem] = chunk[ov : ov + rem]
            pos += rem
    return out


def pan_mono(x_mono: np.ndarray, pan: float | np.ndarray) -> np.ndarray:
    """Constant-power stereo panning (-1.0 left .. +1.0 right)."""
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi * 0.25)
    L = x_mono * np.cos(ang).astype(np.float32)
    R = x_mono * np.sin(ang).astype(np.float32)
    return np.stack([L, R], axis=1).astype(np.float32)


def add_at(buf: np.ndarray, clip: np.ndarray, t_s: float, gain: float = 1.0):
    i0 = int(round(t_s * SR))
    if i0 >= len(buf) or i0 + len(clip) <= 0:
        return
    src0 = max(0, -i0)
    dst0 = max(0, i0)
    n = min(len(clip) - src0, len(buf) - dst0)
    if n > 0:
        buf[dst0 : dst0 + n] += clip[src0 : src0 + n] * gain


def loudest_s(x: np.ndarray, win_s: float, within_s: float | None = None) -> float:
    """Seconds from the start of a clip to the middle of its loudest `win_s` window (searched in the first `within_s`)."""
    p = (x.astype(np.float64) ** 2).sum(axis=1) if x.ndim == 2 else x.astype(np.float64) ** 2
    if within_s is not None:
        p = p[: int(within_s * SR)]
    w = max(1, min(int(win_s * SR), len(p)))
    cs = np.cumsum(np.r_[0.0, p])
    return (int(np.argmax(cs[w:] - cs[:-w])) + w / 2) / SR


def hit_at(buf: np.ndarray, clip: np.ndarray, t_s: float, gain: float = 1.0, win_s: float = 0.012, within_s: float | None = None):
    """Mix a clip in so that its loudest moment, not its first sample, falls on t_s."""
    add_at(buf, clip, t_s - loudest_s(clip, win_s, within_s), gain)


def extract_onsets(x_mono: np.ndarray, min_gap_s: float = 0.25, pre_s: float = 0.03, post_s: float = 0.26, thresh_frac: float = 0.22):
    """Automatically extract clean individual foley hits (footsteps/splashes) from a studio WAV."""
    hop = int(0.015 * SR)
    n_hops = (len(x_mono) - hop) // hop
    env = np.array([np.sqrt(np.mean(x_mono[i * hop : (i + 1) * hop] ** 2)) for i in range(n_hops)], dtype=np.float32)
    thr = max(float(env.max()) * thresh_frac, 1e-4)
    hits = []
    last_i = -int(min_gap_s / 0.015)
    for i in range(1, len(env) - 1):
        if env[i] > thr and env[i] >= env[i - 1] and env[i] >= env[i + 1] and (i - last_i) * 0.015 >= min_gap_s:
            c = i * hop
            a = max(0, c - int(pre_s * SR))
            b = min(len(x_mono), c + int(post_s * SR))
            seg = fade_edges(x_mono[a:b].copy(), 0.008, 0.05)
            # Normalize per-hit peak so footsteps have consistent believable weight
            pk = float(np.max(np.abs(seg)) + 1e-6)
            hits.append((seg / pk).astype(np.float32))
            last_i = i
    return hits


def passing_source_stereo(
    x_mono: np.ndarray,
    pan_start: float,
    pan_end: float,
    peak_frac: float = 0.5,
    min_gain: float = 0.08,
    brightness_far_hz: float = 950.0,
    brightness_near_hz: float = 7500.0,
) -> np.ndarray:
    """
    Shape a mono voice/vehicle/passerby clip so it moves past the listener:
    soft & air-absorbed in the distance -> close/present/crisp as it passes -> soft & muffled receding.
    """
    n = len(x_mono)
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    # Smooth bell proximity curve (0 far -> 1 closest -> 0 far)
    dist_sq = ((t - peak_frac) / 0.28) ** 2
    prox = 1.0 / (1.0 + dist_sq)
    # Taper ends smoothly to zero
    win = np.maximum(0.0, np.sin(math.pi * t)) ** 0.75
    prox_env = np.clip(min_gain + (1.0 - min_gain) * prox, 0.0, 1.0) * win
    # Air absorption crossfade between distant LPF and close crisp signal
    far_sig = butter_filter(x_mono, brightness_far_hz, "low", order=3)
    near_sig = butter_filter(x_mono, brightness_near_hz, "low", order=2)
    shaped = far_sig * (1.0 - prox) + near_sig * prox
    shaped *= prox_env
    # Smooth S-curve stereo pan across the head
    pan_curve = pan_start + (pan_end - pan_start) * (0.5 - 0.5 * np.cos(math.pi * t))
    return pan_mono(shaped, pan_curve)


def time_varying_door_muffle(stereo_sig: np.ndarray, openness: np.ndarray) -> np.ndarray:
    """Crossfade smoothly between muffled indoor-heard exterior (LPF 520 Hz) and full open street."""
    muffled = butter_filter(stereo_sig, 520.0, "low", order=4) * 0.24
    op = openness[:, None].astype(np.float32)
    return muffled * (1.0 - op) + stereo_sig * op


def simple_plate_reverb(x_mono: np.ndarray, rt60_mix: float = 0.14) -> np.ndarray:
    """Subtle dark-room noir vocal ambience (short early reflections + warm damped tail)."""
    n = len(x_mono)
    wet_L = np.zeros(n, dtype=np.float32)
    wet_R = np.zeros(n, dtype=np.float32)
    taps_L = [(0.017, 0.36), (0.031, 0.26), (0.049, 0.19), (0.073, 0.13), (0.107, 0.08)]
    taps_R = [(0.021, 0.34), (0.037, 0.24), (0.056, 0.18), (0.081, 0.12), (0.119, 0.07)]
    for d, g in taps_L:
        k = int(d * SR)
        if k < n:
            wet_L[k:] += x_mono[:-k] * g
    for d, g in taps_R:
        k = int(d * SR)
        if k < n:
            wet_R[k:] += x_mono[:-k] * g
    wet = np.stack([wet_L, wet_R], axis=1)
    wet = butter_filter(wet, (160.0, 2600.0), "band", order=2)
    dry = np.stack([x_mono, x_mono], axis=1)
    return (dry + wet * rt60_mix).astype(np.float32)


# ---------------------------------------------------------------------------
# Film Noir Private Detective Voiceover (Qwen3-TTS 1.7B default, Kokoro fallback) — 60.0 s (1800 frames)
# ---------------------------------------------------------------------------
NOIR_LINES = [
    # What he says; vo_cues() decides when
    (
        "Eleven-thirty in Kowloon, and the rain still won't quit. "
        "Three days ago, a woman left a brass key and a matchbook from Jeney Lobster Seafood on my desk — "
        "said her brother vanished right outside number four-oh-eight."
    ),
    (
        "Everybody on this block swears they didn't see a thing. "
        "Funny how fast neon washes a memory straight down the storm drain."
    ),
    (
        "Wing On Dispensary. Kam Wah Cafe. "
        "A hundred glowing signs staring down at the street, and not one witness willing to talk. "
        "Except the cook by the fishball cart — he gave me a name."
    ),
    (
        "Someone's still paying the rent on room four-oh-eight. "
        "And tonight, I'm collecting the rest of the story."
    ),
]


def _ensure_qwen3_lines() -> Path:
    """Return directory containing speaker-consistent Qwen3-TTS 1.7B WAVs (generating via Base clone if missing)."""
    final_dir = QWEN_VO_DIR / "final_lines"
    final_dir.mkdir(parents=True, exist_ok=True)
    if all((final_dir / f"line_{i}.wav").exists() for i in range(len(NOIR_LINES))):
        return final_dir

    anchor_wav = QWEN_VO_DIR / "noir_voice_anchor.wav"
    anchor_txt = QWEN_VO_DIR / "noir_voice_anchor.txt"
    if not anchor_wav.exists() or not anchor_txt.exists():
        raise FileNotFoundError(
            f"Missing Qwen3-TTS noir voice anchor at {anchor_wav}. Run voice casting first or pass --vo-engine kokoro."
        )

    # Phonetic spelling verified by ear: "Yenay" gives smooth Hungarian Ye-ne-ii / Yenay with zero stagger
    qwen_texts = [t.replace("Jeney", "Yenay") for t in NOIR_LINES]
    helper = f"""
import gc, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel

out = subprocess.check_output(["nvidia-smi", "--query-gpu=index,memory.free", "--format=csv,noheader,nounits"], text=True)
cands = sorted([(int(l.split(",")[1].strip()), int(l.split(",")[0].strip())) for l in out.strip().splitlines()], reverse=True)
if cands[0][0] < 12288:
    sys.exit("Insufficient GPU VRAM (<12 GB free) for Qwen3-TTS-1.7B.")
device = f"cuda:{{cands[0][1]}}"
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map=device, dtype=torch.bfloat16, attn_implementation="sdpa")
prompt = model.create_voice_clone_prompt(ref_audio={str(anchor_wav)!r}, ref_text={anchor_txt.read_text().strip()!r}, x_vector_only_mode=False)
lines = {json.dumps(qwen_texts)}
seeds = [202, 202, 101, 101]
for i, (text, seed) in enumerate(zip(lines, seeds)):
    torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    wavs, sr = model.generate_voice_clone(text=text, language="English", voice_clone_prompt=prompt, non_streaming_mode=True, temperature=0.75, top_p=0.9)
    sf.write(f"{final_dir}/line_{{i}}.wav", wavs[0], sr)
del model; gc.collect(); torch.cuda.empty_cache()
"""
    subprocess.run([str(QWEN_PY), "-c", helper], check=True)
    return final_dir


def _ensure_kokoro_lines() -> Path:
    """Return directory containing legacy Kokoro-82M ONNX WAVs."""
    vo_dir = SCRATCH_VO / "noir_vo_lines"
    vo_dir.mkdir(parents=True, exist_ok=True)
    spec_path = vo_dir / "lines_spec.json"
    spec = {
        "lines": NOIR_LINES,
        "voice": "0.78*am_onyx+0.22*bm_george",
        "speed": 0.87,
        "pronunciations": {"Jeney": "jˈɛnɛiː"},  # smooth Hungarian Ye-ne-ii (no word-break stagger)
    }
    need_gen = True
    if spec_path.exists():
        try:
            if json.loads(spec_path.read_text()) == spec and all((vo_dir / f"line_{i}.wav").exists() for i in range(len(NOIR_LINES))):
                need_gen = False
        except Exception:
            pass

    if need_gen:
        helper = f"""
import json, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro({str(KOKORO_MODEL)!r}, {str(KOKORO_VOICES)!r})
v = 0.78 * k.get_voice_style("am_onyx") + 0.22 * k.get_voice_style("bm_george")
lines = {json.dumps(NOIR_LINES)}
overrides = {{"Jeney": "jˈɛnɛiː"}}
for i, text in enumerate(lines):
    if any(word in text for word in overrides):
        phones = k.tokenizer.phonemize(text, lang="en-us")
        for word, ipa in overrides.items():
            if word in text:
                old = k.tokenizer.phonemize(word, lang="en-us")
                phones = phones.replace(old, ipa)
        samples, sr = k.create(phones, voice=v, speed=0.87, is_phonemes=True)
    else:
        samples, sr = k.create(text, voice=v, speed=0.87, lang="en-us")
    sf.write(f"{vo_dir}/line_{{i}}.wav", samples, sr)
"""
        subprocess.run([str(KOKORO_PY), "-c", helper], check=True)
        spec_path.write_text(json.dumps(spec, indent=2))
    return vo_dir


def _elevenlabs_takes() -> list[Path]:
    """The approved "Stern 2" takes, from the cache or from audio/voice_reference, known by their SHA-256. Never generates: a missing take is an error.

    Point ELEVEN_VO_DIR at another read (line_0.mp3 .. line_3.mp3) to mix that one instead.
    """
    n = range(len(NOIR_LINES))
    approved = lambda takes: all(p.exists() and sha256(p.read_bytes()) == h for p, h in zip(takes, STERN2_SHA256))
    named = [ELEVEN_VO_DIR / f"line_{i}.mp3" for i in n]
    if "ELEVEN_VO_DIR" in os.environ:
        if gone := [str(p) for p in named if not p.exists()]:
            raise FileNotFoundError(f"Missing ElevenLabs takes: {gone}")
        if not approved(named):
            print(f"  [VO/elevenlabs] {ELEVEN_VO_DIR} is not the approved Stern 2 read")
        return named
    for takes in (named, [VOICE_REF / f"stern2_line_{i}.mp3" for i in n]):
        if approved(takes):
            return takes
    raise FileNotFoundError(f"The approved Stern 2 takes are neither in {ELEVEN_VO_DIR} nor in {VOICE_REF}")


def tighten_pauses(x: np.ndarray, max_pause_s: float | None, thresh_db: float = -38.0, edge_s: float = 0.04) -> np.ndarray:
    """Trim leading/trailing silence and, if max_pause_s is set, shorten longer internal pauses (no time-stretch)."""
    hop = int(0.01 * SR)
    n = len(x) // hop
    loud = np.abs(x[: n * hop]).reshape(n, hop).max(axis=1) > 10.0 ** (thresh_db / 20.0)
    idx = np.flatnonzero(loud)
    if len(idx) == 0:
        return x
    edge = int(edge_s * SR)
    pieces, start = [], max(0, idx[0] * hop - edge)
    if max_pause_s is not None:
        for a, b in zip(idx[:-1], idx[1:]):
            gap_a, gap_b = (a + 1) * hop, b * hop
            excess = (gap_b - gap_a) - int(max_pause_s * SR)
            if excess > 0:
                # Cut from the middle of the pause so word tails and breaths survive
                cut = (gap_a + gap_b - excess) // 2
                pieces.append(fade_edges(x[start:cut], 0.0, 0.01))
                start = cut + excess
    pieces.append(x[start : min(len(x), (idx[-1] + 1) * hop + edge)])
    pieces[1:] = [fade_edges(p, 0.01, 0.0) for p in pieces[1:]]
    return np.concatenate(pieces)


def close_mic_compress(x: np.ndarray, ratio: float = 2.5, thresh_dbfs: float = -24.0) -> np.ndarray:
    """Even out word-to-word level (10 ms attack / 140 ms release) so the voice stays close; overall RMS is preserved."""
    hop = int(0.005 * SR)
    n = len(x) // hop + 1
    lvl = np.sqrt(np.pad(x, (0, n * hop - len(x))).reshape(n, hop).astype(np.float64) ** 2).mean(axis=1) + 1e-6
    env = np.empty(n)
    prev = lvl[0]
    at, rel = math.exp(-5 / 10), math.exp(-5 / 140)
    for i, v in enumerate(lvl):
        k = at if v > prev else rel
        prev = env[i] = k * prev + (1 - k) * v
    over = np.maximum(0.0, 20 * np.log10(env) - thresh_dbfs)
    gain = 10 ** (-over * (1 - 1 / ratio) / 20)
    y = x * np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, gain)
    return (y * np.sqrt(np.mean(x**2) / (np.mean(y**2) + 1e-12))).astype(np.float32)


def vo_cues(tl: dict) -> list[tuple[float, float]]:
    """(start, latest end) in seconds of the four lines, tied to what the camera does rather than to the clock."""
    hero, door = tl["hero_frames"], tl["door"]
    t = lambda f: seconds(f, tl["fps"])
    by = min(tl["vehicle_passbys"], key=lambda v: v.get("min_range_m") or 99.0)      # the taxi that nearly brushes him
    return [
        (0.55, t(door["open_start_frame"]) - 0.15),                                      # in the armchair, done before the latch goes
        (t(hero["exterior_01"]) + 0.23, t(tl["lookdown"]["release_frame"]) - 0.25),      # out of the door, down to the storm drain at his feet
        (t(hero["exterior_03"]), t(by.get("splash_frame") or by["peak_frame"]) - 0.90),  # the signs overhead and across the road, done before the splash
        (t(by["exit_frame"]) + 1.0, t(door_beats(door)["slam"]) - 0.15),                 # home up the steps; the slam is the full stop
    ]


def synthesize_noir_vo(
    duration_s: float,
    cues: list[tuple[float, float]],
    vo_engine: str = "qwen3",
    close: bool = False,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Generate/load the hardboiled private detective monologue and process with noir ribbon-mic EQ.

    Returns the voice, the ducking curve and how many lines run past the end of their window.
    """
    if vo_engine == "elevenlabs":
        takes = _elevenlabs_takes()
    elif vo_engine in ("qwen3", "kokoro"):
        vo_dir = _ensure_qwen3_lines() if vo_engine == "qwen3" else _ensure_kokoro_lines()
        takes = [vo_dir / f"line_{i}.wav" for i in range(len(NOIR_LINES))]
    else:
        raise ValueError(f"Unsupported --vo-engine {vo_engine!r} (expected 'qwen3', 'kokoro' or 'elevenlabs')")

    n_total = int(round(duration_s * SR))
    vo_mono = np.zeros(n_total, dtype=np.float32)

    late = 0
    free = 0.35                                              # no line starts before this, or before the one ahead of it is over
    for i, (raw_p, (t_start, t_end)) in enumerate(zip(takes, cues)):
        with tempfile.TemporaryDirectory() as td:            # the takes' own folder is only ever read
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_p), "-ar", str(SR), "-ac", "1", f"{td}/48k.wav"], check=True)
            clip, _ = sf.read(f"{td}/48k.wav", dtype="float32")
        if vo_engine == "elevenlabs":
            # Line 0 must finish before the door opens, so its long sentence pauses are capped
            clip = tighten_pauses(clip, 0.18 if i == 0 else None)
        clip = fade_edges(clip, 0.015, 0.05)
        ts = max(free, min(t_start, t_end - len(clip) / SR))
        te = ts + len(clip) / SR
        free = te + 0.30
        clip = rms_normalize(clip, target_dbfs=-19.5 if vo_engine == "kokoro" else -19.2)
        add_at(vo_mono, clip, ts, 1.0)
        over = te > t_end + 0.005
        late += over
        print(f"  [VO/{vo_engine} line {i}] {ts:5.2f}s -> {te:5.2f}s ({te - ts:.2f}s), window {t_start:.2f}..{t_end:.2f}s" + ("  LATE" if over else ""))

    if vo_engine != "kokoro":
        # Mastering-grade Film Noir cinema ribbon-mic EQ chain tuned for Qwen3-TTS's rich 24 kHz spectrum:
        # Preserves natural chest grit, human breath intimacy, and silky airy close-mic presence without muffling!
        vo_eq = butter_filter(vo_mono, 68.0, "high", order=3)
        chest = butter_filter(vo_eq, (95.0, 200.0), "band", order=2)
        presence = butter_filter(vo_eq, (1800.0, 3600.0), "band", order=2)
        air = butter_filter(vo_eq, (4500.0, 8800.0), "band", order=2)
        vo_eq = vo_eq + 0.14 * chest + 0.18 * presence + 0.10 * air
        # Silky vintage studio roll-off at 10.5 kHz (retains full close-mic realism, smooths only extreme top)
        vo_eq = butter_filter(vo_eq, 10500.0, "low", order=2)
        # Subtle analog tube warmth
        vo_eq = np.tanh(vo_eq * 1.15) / 1.15
        # Intimate dark-room noir plate (slightly tighter/closer than legacy Kokoro mix)
        if close:
            # "Against the ear": steadier level, more 2-5 kHz articulation, almost no room
            vo_eq = close_mic_compress(vo_eq)
            vo_eq = vo_eq + 0.22 * butter_filter(vo_eq, (2000.0, 5000.0), "band", order=2)
        vo_stereo = simple_plate_reverb(vo_eq, rt60_mix=0.04 if close else 0.09)
    else:
        # Classic Film Noir ribbon-mic EQ chain (legacy Kokoro-82M):
        vo_eq = butter_filter(vo_mono, 75.0, "high", order=3)
        chest = butter_filter(vo_eq, (95.0, 210.0), "band", order=2)
        presence = butter_filter(vo_eq, (1500.0, 3200.0), "band", order=2)
        vo_eq = vo_eq + 0.32 * chest + 0.25 * presence
        vo_eq = butter_filter(vo_eq, 6800.0, "low", order=2)
        vo_eq = np.tanh(vo_eq * 1.35) / 1.35
        vo_stereo = simple_plate_reverb(vo_eq, rt60_mix=0.11)

    # Smooth sidechain ducking envelope (1.0 when silent, 0.70 when detective speaks)
    env = np.abs(vo_mono)
    # Fast O(N) 0.35s moving average via cumsum (instantaneous vs direct convolve!)
    win_n = int(0.35 * SR)
    pad_l = win_n // 2
    pad_r = win_n - pad_l
    cs = np.cumsum(np.pad(env.astype(np.float64), (pad_l, pad_r), mode="edge"))
    sm = ((cs[win_n:] - cs[:-win_n]) / win_n).astype(np.float32)
    speech_act = np.clip((sm - 0.004) / 0.025, 0.0, 1.0)
    duck = (1.0 - (0.42 if close else 0.30) * speech_act).astype(np.float32)
    return vo_stereo, duck, late


# ---------------------------------------------------------------------------
# The owner-approved Cut 7 (60.0 s, 1800 frames @ 30 fps): what is mixed when no camera_timeline.json is passed. Every beat, footfall
# and pass-by is the one in docs/rounds/opus-r21/camera_timeline.json; opus_build/checks/delivery.py --self-test compares the two.
# ---------------------------------------------------------------------------
CUT7_STEPS = (                                               # all 70 footfalls: surface, then side and frame
    ("wood", "R147 L156 R218 L237 R255 L273 R290 L305 R319 L334 R348 L374 R391 L408"),
    ("tile", "R427 L443 R459 L468 R517 L548"),
    ("stairs", "R565 L581 R593"),
    ("stone", "L605 R620 L637"),
    ("puddle", "R653 L664"),
    ("stone", "R966 L986 R1004 L1022 R1044 L1081 R1101 L1120"),
    ("puddle", "R1136 L1156"),
    ("stone", "R1173 L1189 R1205 L1220 R1236 L1249 R1300 L1318 R1337 L1355 R1370 L1384 R1401 L1430"),
    ("stairs", "R1450 L1462 R1475"),
    ("tile", "L1495 R1514 L1531 R1548"),
    ("wood", "L1565 R1584 L1607 R1630 L1648 R1670 L1687 R1705 L1722 R1738 L1747"),
)


def default_timeline() -> dict:
    return {
        "fps": 30,
        "frames": 1800,
        "duration_s": 60.0,
        "hero_frames": {"interior_01": 78, "interior_02": 355, "interior_03": 420, "interior_04": 470, "exterior_01": 540, "exterior_02": 744, "exterior_03": 906, "exterior_04": 1060, "exterior_05": 1150, "exterior_06": 1260},
        "door": {"open_start_frame": 422, "open_peak_frame": 460, "open_settle_frame": 467, "close_start_frame": 1548, "close_end_frame": 1612},
        "lookdown": {"plant_frame": 678, "release_frame": 813},
        "seated": {"rise_start_frame": 152, "standing_frame": 206, "sit_start_frame": 1744, "settled_frame": 1774, "boots_up_frames": [1776, 1782]},
        "footsteps": [{"frame": int(q[1:]), "side": q[0], "surface": surf} for surf, run in CUT7_STEPS for q in run.split()],
        "vehicle_passbys": [
            {"name": "KF3627", "enter_frame": 516, "peak_frame": 588, "exit_frame": 674, "side": "L", "speed_mps": 4.11, "splash_frame": 540, "min_range_m": 6.0},
            {"name": "MINIBUS", "enter_frame": 643, "peak_frame": 716, "exit_frame": 886, "side": "L", "speed_mps": 7.39, "splash_frame": None, "min_range_m": 5.08},
            {"name": "LD7281", "enter_frame": 924, "peak_frame": 1018, "exit_frame": 1491, "side": "L", "speed_mps": 3.96, "splash_frame": None, "min_range_m": 6.43},
            {"name": "TX3", "enter_frame": 1272, "peak_frame": 1337, "exit_frame": 1396, "side": "L", "speed_mps": 8.57, "splash_frame": 1337, "min_range_m": 2.26},
        ],
    }


def door_beats(door: dict) -> dict:
    """Frames of the heavy timber door. Timelines name the start and end of each swing and, since R22, where the open leaf comes to
    rest (7 frames after its furthest); the rest follows from its own weight in Cut 7: free of the frame 6 frames after the
    latch goes; home 60 frames after it is let go (it rebounds half a degree) and latched 4 later, at close_end_frame."""
    a, c = door["open_start_frame"], door["close_start_frame"]
    slam = min(door["close_end_frame"], c + 60)
    return dict(unlatch=a, free=a + 6, stop=door["open_peak_frame"], settle=door.get("open_settle_frame", door["open_peak_frame"] + 7), close=c, slam=slam, latch=door.get("latch_frame", slam + 4))


def sit_beats(tl: dict) -> dict:
    """Frames of the closing sit-down: he lowers himself from his last footfall, is down 30 frames later, then the left and the right boot go up on the stool."""
    q = tl.get("seated", {})
    a = min([q.get("sit_start_frame", tl["frames"] - 56)] + [int(p["frame"]) for p in tl["footsteps"][-1:]])
    boots = q.get("boots_up_frames", [a + 32, a + 38])
    return dict(sit=a, settled=q.get("settled_frame", a + 30), boot_L=boots[0], boot_R=boots[1])


def measure(path: Path) -> tuple[float, float, float]:
    """Integrated loudness (LUFS), loudness range (LU) and true peak (dBTP) of a finished file, EBU R128."""
    err = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    err = err[err.rindex("Summary:"):]
    return tuple(float(re.search(rf"{k}:\s+(\S+) {u}", err)[1]) for k, u in (("I", "LUFS"), ("LRA", "LU"), ("Peak", "dBFS")))


def build_mix(tl: dict, out_path: Path, vo_engine: str = "qwen3", vo_gain_db: float = 0.0, vo_close: bool = False):
    writable(out_path.parent)
    if lent := [k for k in default_timeline() if k not in tl]:
        print(f"Not in this timeline, taken from Cut 7: {', '.join(lent)}")
    tl = {**default_timeline(), **tl}
    if tl.get("clock", {}).get("first_frame", 1) != 1:
        raise ValueError(f"this timeline does not count its frames from 1: {tl['clock']}")
    fps = float(tl["fps"])
    frames = int(tl["frames"])
    dur = float(tl.get("duration_s", frames / fps))
    n_total = int(round(dur * SR))
    t_axis = np.arange(n_total, dtype=np.float32) / SR

    at = functools.partial(seconds, fps=fps)

    beats, sit, hero = door_beats(tl["door"]), sit_beats(tl), tl["hero_frames"]
    t_open0, t_open1 = at(beats["unlatch"]), at(beats["stop"])
    t_close0, t_close1 = at(beats["close"]), at(beats["slam"])

    # Smooth outdoor exposure curve (0 = indoors behind closed door, 1 = fully outdoors)
    open_up = np.clip((t_axis - t_open0) / max(0.25, t_open1 - t_open0), 0.0, 1.0)
    open_up = open_up * open_up * (3.0 - 2.0 * open_up)
    close_dn = np.clip((t_close1 - t_axis) / max(0.25, t_close1 - t_close0), 0.0, 1.0)
    close_dn = close_dn * close_dn * (3.0 - 2.0 * close_dn)
    outdoor_env = (open_up * close_dn).astype(np.float32)
    indoor_env = (1.0 - outdoor_env).astype(np.float32)

    # Separate stereo stems so VO sidechain ducks ambience gently without ducking close foley/door/steps
    bed_amb = np.zeros((n_total, 2), dtype=np.float32)
    bed_events = np.zeros((n_total, 2), dtype=np.float32)
    bed_foley = np.zeros((n_total, 2), dtype=np.float32)

    print("1/7 Loading real CC0/PD rain & Hong Kong street ambience beds...")
    # A. Indoor rain on roof/window + quiet apartment night tone (warm, zero harsh hiss)
    rain_in_1 = slice_loop(load_audio("rain_indoor_roof.wav", stereo=True), 0.5, dur)
    rain_in_1 = butter_filter(rms_normalize(rain_in_1, -30.0), (90.0, 1900.0), "band", order=3)
    night_room = slice_loop(load_audio("night_urban_air.wav", stereo=True), 0.2, dur)
    night_room = butter_filter(rms_normalize(night_room, -37.0), (60.0, 850.0), "band", order=3)
    bed_amb += (rain_in_1 + night_room) * indoor_env[:, None]

    # B. Silky natural outdoor rain (real wet surface + Taipei night rain walk + CN rainy bus stop)
    # Carefully shaped with gentle high shelf attenuation above 7.5 kHz so it NEVER sounds like jarring static!
    rain_wet = slice_loop(load_audio("rain_wet_surface.wav", stereo=True), 1.0, dur)
    rain_wet = butter_filter(rms_normalize(rain_wet, -27.5), (140.0, 6800.0), "band", order=3)

    rain_taipei = slice_loop(load_audio("rain_taipei_walk.mp3", stereo=True), 8.0, dur)
    rain_taipei = butter_filter(rms_normalize(rain_taipei, -28.0), (160.0, 7200.0), "band", order=2)

    rain_street = slice_loop(load_audio("rain_busstop_cn.wav", stereo=True), 12.0, dur)
    rain_street = butter_filter(rms_normalize(rain_street, -26.5), (90.0, 5800.0), "band", order=2)

    # C. Real Hong Kong Kowloon street hum (Tai Kok Tsui + Times Square HK, subtle urban pulse)
    hk_tkt = slice_loop(load_audio("hk_taikoktsui.mp3", stereo=True), 5.0, dur)
    hk_tkt = butter_filter(rms_normalize(hk_tkt, -30.5), (120.0, 4800.0), "band", order=2)

    outdoor_bed = rain_wet * 0.52 + rain_taipei * 0.45 + rain_street * 0.50 + hk_tkt * 0.36
    bed_amb += time_varying_door_muffle(outdoor_bed, outdoor_env)

    # D. DSD Storm Drain gurgle peaking specifically during Shot 02 kerb look-down beat!
    t_drain = at(hero["exterior_02"])
    drain_raw = slice_loop(load_audio("drain_wet_cars.wav", stereo=True), 10.0, dur)
    drain_raw = butter_filter(rms_normalize(drain_raw, -26.5), (180.0, 3000.0), "band", order=2)
    drain_env = np.exp(-0.5 * ((t_axis - t_drain) / 2.4) ** 2).astype(np.float32) * outdoor_env
    # Drain sits slightly left of the viewer's feet (matching Gold Shot 02!)
    drain_stereo = np.stack([drain_raw[:, 0] * 1.15, drain_raw[:, 1] * 0.72], axis=1)
    bed_events += drain_stereo * (drain_env[:, None] * 0.40)

    print("2/7 Layering wooden door open/creak/close foley...")
    door_wood = load_audio("door_wood_open_close.wav", stereo=False)
    door_latch = load_audio("door_latch.wav", stereo=False)
    door_creak = load_audio("door_creak.wav", stereo=False)

    # Door open: the brass latch lets go -> the heavy leaf breaks free of its frame -> hinge creak through the swing -> a dull stop -> at rest
    latch_hit = fade_edges(rms_normalize(door_latch, -19.0), 0.005, 0.04)
    open_pull = fade_edges(rms_normalize(door_wood[int(0.45 * SR) : int(1.65 * SR)], -17.5), 0.015, 0.12)
    creak_seg = fade_edges(rms_normalize(door_creak[int(3.25 * SR) : int(3.95 * SR)], -25.5), 0.04, 0.12)
    stop_thud = butter_filter(door_wood[int(3.60 * SR) : int(4.10 * SR)], (45.0, 420.0), "band", order=2)
    stop_thud = fade_edges(stop_thud / (np.max(np.abs(stop_thud)) + 1e-6), 0.01, 0.20)
    hit_at(bed_foley, pan_mono(latch_hit, -0.25), t_open0, 0.95)
    hit_at(bed_foley, pan_mono(open_pull, -0.35), at(beats["free"]), 1.05, within_s=0.40)
    hit_at(bed_foley, pan_mono(creak_seg, -0.38), 0.5 * (at(beats["free"]) + t_open1), 0.75, win_s=0.20)
    hit_at(bed_foley, pan_mono(stop_thud, -0.40), t_open1, 0.16)
    hit_at(bed_foley, pan_mono(stop_thud, -0.40), at(beats["settle"]), 0.05)

    # Door close at return indoors: creak as it swings to, the slam, then the latch dropping home
    close_slam = fade_edges(rms_normalize(door_wood[int(3.45 * SR) : int(4.35 * SR)], -17.0), 0.01, 0.10)
    hit_at(bed_foley, pan_mono(creak_seg, -0.30), 0.5 * (t_close0 + t_close1), 0.55, win_s=0.20)
    hit_at(bed_foley, pan_mono(close_slam, -0.25), t_close1, 1.05)
    hit_at(bed_foley, pan_mono(latch_hit, -0.22), at(beats["latch"]), 0.50)

    print("3/7 Syncing 1:1 surface-matched footsteps (wood -> tile -> stairs -> wet stone/puddle)...")
    hits_wood = extract_onsets(load_audio("feet_wood_creak.wav", stereo=False), min_gap_s=0.35, post_s=0.22)
    hits_stone = extract_onsets(load_audio("feet_stone.wav", stereo=False), min_gap_s=0.35, post_s=0.20)
    hits_stairs = extract_onsets(load_audio("feet_stairs.wav", stereo=False), min_gap_s=0.28, post_s=0.22)
    hits_water = extract_onsets(load_audio("feet_water.wav", stereo=False), min_gap_s=0.35, post_s=0.28)
    rng = np.random.default_rng(408)
    for idx, step in enumerate(tl.get("footsteps", [])):
        t_step = at(step["frame"])
        surf = step.get("surface", "stone")
        pan_s = -0.14 if step.get("side", "L") == "L" else 0.14
        if surf == "wood" and hits_wood:
            seg = hits_wood[idx % len(hits_wood)]
            seg = butter_filter(seg, (70.0, 3200.0), "band", order=2)
            gain = 0.20 * (0.88 + 0.24 * rng.random())
        elif surf == "stairs" and hits_stairs:
            seg = hits_stairs[idx % len(hits_stairs)]
            seg = butter_filter(seg, (80.0, 4200.0), "band", order=2)
            gain = 0.22 * (0.88 + 0.24 * rng.random())
        elif surf == "puddle" and hits_water:
            seg = hits_water[idx % len(hits_water)]
            seg = butter_filter(seg, (180.0, 5800.0), "band", order=2)
            gain = 0.24 * (0.90 + 0.20 * rng.random())
        else:
            seg = hits_stone[idx % len(hits_stone)] if hits_stone else hits_wood[0]
            seg = butter_filter(seg, (110.0, 4600.0), "band", order=2)
            gain = (0.16 if surf == "tile" else 0.21) * (0.88 + 0.24 * rng.random())
        hit_at(bed_foley, pan_mono(seg, pan_s), t_step, gain, win_s=0.004, within_s=0.075)

    # Closing sit-down: the frame of the armchair takes his weight, the cushion gives, then one boot after the other goes up on the footstool
    chair = butter_filter(door_creak[int(8.25 * SR) : int(9.25 * SR)], (240.0, 1700.0), "band", order=2)
    chair = fade_edges(rms_normalize(chair, -33.0), 0.12, 0.25)
    soft = [butter_filter(h, (55.0, hz), "band", order=2) for h, hz in ((hits_wood[0], 260.0), (hits_wood[1], 620.0), (hits_wood[2], 560.0))]
    cushion, boot_l, boot_r = (h / (np.max(np.abs(h)) + 1e-6) for h in soft)
    hit_at(bed_foley, pan_mono(chair, 0.05), 0.5 * (at(sit["sit"]) + at(sit["settled"])), 0.90, win_s=0.10)
    hit_at(bed_foley, pan_mono(cushion, 0.0), at(sit["settled"]), 0.13, within_s=0.075)
    hit_at(bed_foley, pan_mono(boot_l, -0.12), at(sit["boot_L"]), 0.10, within_s=0.075)
    hit_at(bed_foley, pan_mono(boot_r, 0.12), at(sit["boot_R"]), 0.10, within_s=0.075)

    print("4/7 Adding Doppler-panned cars driving past, bus diesel, wet tire splashes, and car horns...")
    car2 = load_audio("car_passby_2.wav", stereo=False)
    car_med = load_audio("car_passby_med.wav", stereo=False)
    bus_idle = load_audio("bus_idle.wav", stereo=False)
    splash1 = load_audio("splash_1.wav", stereo=False)
    splash_multi = load_audio("splash_several.wav", stereo=False)
    horn_beeps = load_audio("horn_beeps_1.wav", stereo=False)
    horn_dop = load_audio("horn_doppler.wav", stereo=False)
    horn_assort = load_audio("horn_assorted.wav", stereo=False)

    passby_clips = [
        fade_edges(rms_normalize(car2[int(8.7 * SR) : int(14.1 * SR)], -21.0), 0.35, 0.55),
        fade_edges(rms_normalize(car_med[int(11.0 * SR) : int(18.0 * SR)], -21.0), 0.45, 0.65),
    ]
    splash_clips = [
        fade_edges(rms_normalize(splash1[int(0.32 * SR) : int(1.30 * SR)], -21.0), 0.04, 0.22),
        fade_edges(rms_normalize(splash_multi[int(1.85 * SR) : int(3.05 * SR)], -21.0), 0.05, 0.25),
        fade_edges(rms_normalize(splash1[int(2.02 * SR) : int(3.00 * SR)], -21.0), 0.04, 0.22),
    ]

    for vi, veh in enumerate(tl["vehicle_passbys"]):
        side = veh.get("side", "L")
        p0, p1 = (-0.85, 0.85) if side == "L" else (0.85, -0.85)
        raw_car = passby_clips[vi % len(passby_clips)]
        raw_car = butter_filter(raw_car, (55.0, 3800.0), "band", order=2)
        # The recording's own swell and the proximity curve peak together, and that peak is the frame he is abeam of us
        own = loudest_s(raw_car, 0.40) / (len(raw_car) / SR)
        car_st = passing_source_stereo(raw_car, p0, p1, peak_frac=own, min_gain=0.06, brightness_far_hz=650.0, brightness_near_hz=4200.0)
        hit_at(bed_events, car_st, at(veh["peak_frame"]), 0.88, win_s=0.40)

        # Wet road tire spray splash right as the taxi cuts through the gutter puddle; vehicles that miss the water have none
        if veh.get("splash_frame") is not None:
            sp = butter_filter(splash_clips[vi % len(splash_clips)], (260.0, 5600.0), "band", order=2)
            sp_st = passing_source_stereo(sp, p0 * 0.55, p1 * 0.55, peak_frac=0.42, min_gain=0.10, brightness_far_hz=1200.0, brightness_near_hz=6000.0)
            hit_at(bed_events, sp_st, at(veh["splash_frame"]), 0.85, win_s=0.05)

    # Low diesel rumble of the red minibus & 296C KMB bus in the Shot 05 corridor
    t_s5 = at(hero["exterior_05"])
    bus_seg = fade_edges(rms_normalize(bus_idle[: int(10.0 * SR)], -25.0), 1.5, 2.0)
    bus_seg = butter_filter(bus_seg, (45.0, 520.0), "band", order=2)
    add_at(bed_events, pan_mono(bus_seg, -0.42), max(t_open1, t_s5 - 4.5), 0.72)

    # Authentic Kowloon car horns (3 distinct moments: doorway taxi double-tap, mid-street distant horn, corridor passing horn)
    h_short = fade_edges(rms_normalize(horn_beeps[int(0.18 * SR) : int(0.76 * SR)], -22.5), 0.015, 0.05)
    h_short = butter_filter(h_short, (320.0, 3200.0), "band", order=2)
    h_double = fade_edges(rms_normalize(horn_beeps[int(0.46 * SR) : int(0.92 * SR)], -23.0), 0.015, 0.05)
    h_double = butter_filter(h_double, (300.0, 2900.0), "band", order=2)
    h_dop = fade_edges(rms_normalize(horn_dop[int(1.45 * SR) : int(3.25 * SR)], -24.5), 0.08, 0.25)
    h_dop = butter_filter(h_dop, (280.0, 2400.0), "band", order=2)

    add_at(bed_events, pan_mono(h_short, 0.45), t_open1 + 1.35, 0.58)
    add_at(bed_events, pan_mono(h_double, -0.58), min(dur - 8.0, t_drain + 4.4), 0.46)
    add_at(bed_events, passing_source_stereo(h_dop, -0.70, 0.50, peak_frac=0.45, brightness_far_hz=900.0, brightness_near_hz=2600.0), min(dur - 6.0, t_s5 + 2.8), 0.52)

    print("5/7 Adding dynamic passing voices (soft -> present -> soft) & hawker calls + food stall steam...")
    mkt = load_audio("asian_market_walk.mp3", stereo=False)
    tkt = load_audio("hk_taikoktsui.mp3", stereo=False)
    out_vox = load_audio("outdoor_voices.wav", stereo=False)
    steam = load_audio("steam_hiss.wav", stereo=False)

    # 5 distinct passerby voice / chatter flybys sweeping soft -> close/present -> soft across the stereo field!
    passerby_specs = [
        # (source, src_start_s, clip_dur_s, timeline_t_s, pan_from, pan_to, gain)
        (mkt, 19.5, 4.4, t_open1 + 2.1, -0.90, 0.78, 0.82),    # Couple chatting walking L->R right after stepping outside
        (tkt, 14.0, 4.6, t_drain + 2.2, 0.88, -0.82, 0.78),    # Cantonese passersby R->L near kerb
        (out_vox, 6.0, 4.2, t_drain + 6.5, -0.85, 0.85, 0.70), # Umbrella walkers L->R under canopy
        (mkt, 48.0, 4.8, t_s5 - 2.2, 0.85, -0.80, 0.88),       # Lively Asian street chatter & hawker calling out near stall!
        (mkt, 76.0, 4.5, min(dur - 6.8, t_s5 + 4.8), -0.80, 0.85, 0.76),  # Passing voices as turning back to #408
    ]
    for src, s0, cdur, t_place, p0, p1, g in passerby_specs:
        i0 = int(s0 * SR) % max(1, len(src) - int(cdur * SR))
        seg = src[i0 : i0 + int(cdur * SR)].copy()
        seg = butter_filter(rms_normalize(seg, -23.0), (200.0, 5200.0), "band", order=2)
        st = passing_source_stereo(seg, p0, p1, peak_frac=0.50, min_gain=0.05, brightness_far_hz=820.0, brightness_near_hz=5200.0)
        add_at(bed_events, st, t_place, g)

    # Dedicated hawker calling out + warm curry-fishball/siu-mai steamer hiss near stalls (Shots 01/04/05/06)
    hawker_call_1 = fade_edges(rms_normalize(mkt[int(22.0 * SR) : int(25.2 * SR)], -22.0), 0.12, 0.28)
    hawker_call_1 = butter_filter(hawker_call_1, (260.0, 4800.0), "band", order=2)
    hawker_call_2 = fade_edges(rms_normalize(mkt[int(28.5 * SR) : int(32.0 * SR)], -22.0), 0.12, 0.30)
    hawker_call_2 = butter_filter(hawker_call_2, (260.0, 4800.0), "band", order=2)
    add_at(bed_events, pan_mono(hawker_call_1, -0.58), t_open1 + 0.8, 0.65)
    add_at(bed_events, pan_mono(hawker_call_2, 0.56), t_s5 - 0.6, 0.78)

    steam_seg = fade_edges(rms_normalize(steam[int(1.0 * SR) : int(10.0 * SR)], -30.5), 1.4, 1.8)
    steam_seg = butter_filter(steam_seg, (900.0, 5600.0), "band", order=2)
    add_at(bed_events, pan_mono(steam_seg, 0.52), max(t_open1, t_s5 - 3.5), 0.55)

    # Ensure outdoor events also respect indoor occlusion cleanly!
    bed_events = time_varying_door_muffle(bed_events, outdoor_env)

    engine_label = {
        "qwen3": "Qwen3-TTS 1.7B VoiceDesign+Base",
        "kokoro": "Kokoro-82M ONNX (legacy)",
        "elevenlabs": f"ElevenLabs eleven_v4 takes from disk, {ELEVEN_VO_DIR.name}",
    }[vo_engine]
    print(f"6/7 Synthesizing Film Noir Private Detective Voiceover ({engine_label})...")
    vo_stereo, duck, late = synthesize_noir_vo(dur, vo_cues(tl), vo_engine=vo_engine, close=vo_close)

    print("7/7 Mastering stereo mix with sidechain ducking & EBU R128 (-16.0 LUFS / -1.5 dBTP)...")
    # Gentle sidechain ducking on ambience & distant events when detective speaks; foley (door/steps) stays present!
    mix = bed_amb * duck[:, None] + bed_events * (0.55 + 0.45 * duck[:, None]) + bed_foley * 0.92 + vo_stereo * 1.15 * 10 ** (vo_gain_db / 20)
    mix = fade_edges(mix, 0.15, 0.45)

    # Write the pre-master, run two-pass ffmpeg loudnorm to exact -16.0 LUFS / -1.5 dBTP, measure, and only then put it in place
    if over := int((np.abs(mix) > 0.98).any(axis=1).sum()):
        print(f"  [mix] {over} samples clipped before mastering")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_path.parent, prefix=".mix_") as td:
        raw, done = Path(td, "raw.wav"), Path(td, "mix.wav")
        sf.write(str(raw), np.clip(mix, -0.98, 0.98), SR, subtype="PCM_24")

        # The limiter overshoots its ceiling by a few hundredths of a dB, so it is set 0.1 dB under the -1.5 dBTP that is promised
        p1 = subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw), "-af", f"loudnorm=I={LUFS}:TP=-1.6:LRA=9:print_format=json", "-f", "null", "-"],
            capture_output=True,
            text=True,
            check=True,
        )
        js_str = p1.stderr[p1.stderr.rfind("{") : p1.stderr.rfind("}") + 1]
        stats = json.loads(js_str)
        ln_filter = (
            f"loudnorm=I={LUFS}:TP=-1.6:LRA=9:linear=true:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", ln_filter, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(done)],
            check=True,
        )
        loud, lra, peak = measure(done)
        if not (abs(loud - LUFS) <= LUFS_TOL and peak <= PEAK_MAX):
            raise SystemExit(f"not written: {loud} LUFS (wanted {LUFS} +/- {LUFS_TOL}), true peak {peak} dBTP (at most {PEAK_MAX})")
        os.replace(done, out_path)
    print(f"WROTE MASTER: {out_path} ({dur:.2f}s @ {SR}Hz 24-bit stereo)")
    print(f"  I: {loud:.1f} LUFS   LRA: {lra:.1f} LU   true peak: {peak:.1f} dBTP")
    print(f"  {len(tl['footsteps'])} footfalls, {len(tl['vehicle_passbys'])} pass-bys, {late} voice lines past their window")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", type=str, default=None, help="Path to camera_timeline.json exported by Opus-R3+")
    ap.add_argument("--vo-engine", type=str, choices=["qwen3", "kokoro", "elevenlabs"], default="qwen3", help="Voiceover synthesis engine (default: qwen3)")
    ap.add_argument("--out", type=str, default=str(ROOT / "audio" / "mix_noir_qwen3_preview.wav"))
    ap.add_argument("--vo-gain-db", type=float, default=None, help="Extra voiceover level in dB (default: 1.5 for elevenlabs, the approved mix; 0 otherwise)")
    ap.add_argument("--vo-close", action=argparse.BooleanOptionalAction, default=None, help="Close-mic voice: steadier level, more presence, drier, deeper ducking (default: on for elevenlabs, the approved mix)")
    args = ap.parse_args()
    approved = args.vo_engine == "elevenlabs"
    gain_db = args.vo_gain_db if args.vo_gain_db is not None else (1.5 if approved else 0.0)
    close = args.vo_close if args.vo_close is not None else approved
    if args.timeline:                                        # one that was asked for and is not there is an error, never quietly Cut 7
        tl = json.loads(Path(args.timeline).read_text())
        print(f"Loaded timeline from {args.timeline}: {tl.get('frames')} frames @ {tl.get('fps')} fps")
    else:
        tl = default_timeline()
        print(f"Using the built-in Cut 7 timeline: {tl['frames']} frames ({tl['duration_s']:.1f}s)")
    build_mix(tl, Path(args.out), vo_engine=args.vo_engine, vo_gain_db=gain_db, vo_close=close)


if __name__ == "__main__":
    main()
