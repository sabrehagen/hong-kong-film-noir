#!/usr/bin/env python3
"""Frame-Locked Time-Shifted Audio Master & 35mm Camera SFX Builder (Zero-Loss Freeze Snapshot).

Standalone optional post-production audio module — zero edits to `audio/build_noir_audio.py` or
any read-only audio source directory.

Because the Zero-Loss Freeze-Frame Pushed Tri-X 1600 snapshot inserts +22 freeze frames
(+0.7333 s @ 30 fps) at source `f0906` so zero frames of the downward tilt to the street are
lost, every timeline event after `f0906` shifts by exactly `+22` frames:
  - All 70 footsteps, door unlatch/slam, vehicle pass-bys (KF3627, MINIBUS, LD7281, TX3), and
    final armchair sit-down stay frame-locked to the exact millisecond of the 1,822-frame cut.
  - VO Line 2 (`exterior_03`) shifts to the resume frame (`906 + 22 = 928`, 30.90 s), creating a
    natural 0.73 s dialogue-free spotlight for the close-mic 35mm SLR shutter snap (30.167 s)
    and rising Canon EOS 3000N xenon flash capacitor recharge whine (30.27 s -> 32.28 s).
  - Supports three integration modes:
      * `--audio-builder auto|v4|v3|base|/path/to/builder.py` (synthesizes the full shifted
        soundtrack from `camera_timeline.json`, auto-using multi-stem `build_noir_audio_v{4,3}.py`
        when available locally or falling back cleanly to the tracked `audio/build_noir_audio.py`)
      * `--base-audio path/to/shifted_base.wav` (layers the camera SFX + EBU R128 mastering onto
        any pre-rendered shifted 60.733 s WAV)
      * `--sfx-only` (renders only the isolated 48 kHz / 24-bit stereo shutter + flash recharge WAV)
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, sosfiltfilt

SR = 48000
LUFS, LUFS_TOL, PEAK_MAX = -16.0, 0.3, -1.0
UA = {"User-Agent": "asset-fetch/1.0"}

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
MANIFEST_PATH = HERE / "sfx_manifest.json"
DEFAULT_SFX_DIR = REPO / "renders" / "camera_snapshot" / "sfx_raw"


def seconds(frame: float, fps: float) -> float:
    """When a frame comes on screen. Frames count from 1, time from 0."""
    return (frame - 1) / fps


def sha256_file(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load_sfx_manifest() -> list[dict[str, Any]]:
    return json.loads(MANIFEST_PATH.read_text())


def fetch_sfx(
    sfx_dir: Path | str | None = None,
    check_only: bool = False,
) -> Path:
    """Ensure the 3 Sonniss GDC studio camera WAVs are present, SHA-256 verified, and 48 kHz mono.

    Every download is checked against the exact `remote_bytes` and `remote_sha256` in
    `sfx_manifest.json` before resampling to 48 kHz / 24-bit mono via `ffmpeg` soxr.
    """
    target = Path(sfx_dir) if sfx_dir is not None else default_sfx_dir()
    manifest = load_sfx_manifest()

    if check_only:
        missing = []
        for entry in manifest:
            p = target / entry["file"]
            if not (
                p.is_file()
                and p.stat().st_size == entry["pcm48k_bytes"]
                and sha256_file(p) == entry["pcm48k_sha256"]
            ):
                missing.append(entry["file"])
        if missing:
            raise FileNotFoundError(
                f"Missing or unverified 48 kHz camera SFX in {target}: {missing}. "
                f"Run: python3 extras/camera_snapshot/apply_snapshot.py fetch-sfx --sfx-dir {target}"
            )
        print(f"[snapshot-sfx] Verified {len(manifest)}/{len(manifest)} locked camera WAVs in {target}")
        return target

    target.mkdir(parents=True, exist_ok=True)
    for entry in manifest:
        dst = target / entry["file"]
        if (
            dst.is_file()
            and dst.stat().st_size == entry["pcm48k_bytes"]
            and sha256_file(dst) == entry["pcm48k_sha256"]
        ):
            continue

        url = entry["url"]
        if not url.startswith("https://"):
            raise RuntimeError(f"Refusing non-HTTPS SFX URL: {url}")

        with tempfile.TemporaryDirectory(dir=target, prefix=".sfx_fetch_") as td:
            raw_p = Path(td) / f"raw_{entry['file']}"
            res_p = Path(td) / entry["file"]
            n = 0
            h = hashlib.sha256()
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as resp, open(raw_p, "wb") as out_f:
                while chunk := resp.read(1 << 20):
                    n += len(chunk)
                    if n > entry["remote_bytes"]:
                        break
                    h.update(chunk)
                    out_f.write(chunk)
            if n != entry["remote_bytes"] or h.hexdigest() != entry["remote_sha256"]:
                raise RuntimeError(
                    f"{entry['file']}: remote download did not match locked manifest "
                    f"(got {n} bytes / {h.hexdigest()[:12]}, "
                    f"want {entry['remote_bytes']} bytes / {entry['remote_sha256'][:12]})"
                )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(raw_p),
                    "-af", f"aresample={SR}:resampler=soxr:precision=28",
                    "-ac", "1", "-c:a", "pcm_s24le", str(res_p),
                ],
                check=True,
            )
            info = sf.info(str(res_p))
            if info.samplerate != SR or info.channels != 1 or info.frames == 0:
                raise RuntimeError(f"{entry['file']}: unexpected resampled audio format ({info})")
            os.replace(res_p, dst)
            print(f"[snapshot-sfx] Fetched & verified {entry['file']} -> {dst}")

    return target


# ---------------------------------------------------------------------------
# Self-contained DSP helpers (zero hard dependency on untracked v3/v4 audio scripts)
# ---------------------------------------------------------------------------
def butter_filter(x: np.ndarray, cutoff: float | tuple[float, float], btype: str, order: int = 3) -> np.ndarray:
    nyq = SR * 0.5
    if isinstance(cutoff, (tuple, list)):
        wn = [max(10.0, min(nyq * 0.96, float(c))) / nyq for c in cutoff]
    else:
        wn = max(10.0, min(nyq * 0.96, float(cutoff))) / nyq
    sos = butter(order, wn, btype=btype, output="sos")
    if x.ndim == 1:
        return sosfiltfilt(sos, x).astype(np.float32)
    out = np.empty_like(x)
    for c in range(x.shape[1]):
        out[:, c] = sosfiltfilt(sos, x[:, c])
    return out


def low_shelf(x: np.ndarray, fc: float, gain_db: float) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / math.sqrt(2.0)
    sa = 2.0 * math.sqrt(A) * alpha
    b0 = A * ((A + 1.0) - (A - 1.0) * cw + sa)
    b1 = 2.0 * A * ((A - 1.0) - (A + 1.0) * cw)
    b2 = A * ((A + 1.0) - (A - 1.0) * cw - sa)
    a0 = (A + 1.0) + (A - 1.0) * cw + sa
    a1 = -2.0 * ((A - 1.0) + (A + 1.0) * cw)
    a2 = (A + 1.0) + (A - 1.0) * cw - sa
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return lfilter(b, a, x, axis=0).astype(np.float32)


def peaking_eq(x: np.ndarray, fc: float, gain_db: float, q: float = 1.0) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * q)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * cw
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cw
    a2 = 1.0 - alpha / A
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return lfilter(b, a, x, axis=0).astype(np.float32)


def rms_normalize(x: np.ndarray, target_dbfs: float = -24.0) -> np.ndarray:
    r = float(np.sqrt(np.mean(x.astype(np.float64) ** 2) + 1e-12))
    target = 10.0 ** (target_dbfs / 20.0)
    return (x * (target / r)).astype(np.float32)


def fade_edges(x: np.ndarray, fade_in_s: float = 0.02, fade_out_s: float = 0.04) -> np.ndarray:
    x = x.copy()
    n = len(x)
    fi = min(int(fade_in_s * SR), n // 2)
    fo = min(int(fade_out_s * SR), n // 2)
    if fi > 1:
        w = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, fi, dtype=np.float32))
        x[:fi] *= w[:, None] if x.ndim == 2 else w
    if fo > 1:
        w = 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, fo, dtype=np.float32))
        x[-fo:] *= w[:, None] if x.ndim == 2 else w
    return x


def pan_mono(x_mono: np.ndarray, pan: float | np.ndarray) -> np.ndarray:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi * 0.25)
    L = x_mono * np.cos(ang).astype(np.float32)
    R = x_mono * np.sin(ang).astype(np.float32)
    return np.stack([L, R], axis=1).astype(np.float32)


def add_at(buf: np.ndarray, clip: np.ndarray, t_s: float, gain: float = 1.0) -> None:
    i0 = int(round(t_s * SR))
    if i0 >= len(buf) or i0 + len(clip) <= 0:
        return
    src0 = max(0, -i0)
    dst0 = max(0, i0)
    n = min(len(clip) - src0, len(buf) - dst0)
    if n > 0:
        buf[dst0 : dst0 + n] += clip[src0 : src0 + n] * gain


def pitch_resample(x: np.ndarray, ratio: float) -> np.ndarray:
    if abs(ratio - 1.0) < 1e-4:
        return x
    n_out = max(16, int(round(len(x) / ratio)))
    pos = np.linspace(0.0, len(x) - 1, n_out, dtype=np.float64)
    if x.ndim == 1:
        return np.interp(pos, np.arange(len(x), dtype=np.float64), x).astype(np.float32)
    return np.stack(
        [np.interp(pos, np.arange(len(x), dtype=np.float64), x[:, c]) for c in range(x.shape[1])],
        axis=1,
    ).astype(np.float32)


def kowloon_alley_reverb(x_st: np.ndarray, mix: float = 0.06) -> np.ndarray:
    tL = [(0.028, 0.30), (0.053, 0.24), (0.089, 0.18), (0.131, 0.13), (0.179, 0.08), (0.215, 0.05)]
    tR = [(0.034, 0.29), (0.061, 0.23), (0.097, 0.17), (0.143, 0.12), (0.191, 0.08), (0.227, 0.04)]
    n = len(x_st)
    in_L, in_R = x_st[:, 0], x_st[:, 1]
    wL = np.zeros(n, dtype=np.float32)
    wR = np.zeros(n, dtype=np.float32)
    for d, g in tL:
        k = int(d * SR)
        if k < n:
            wL[k:] += (0.72 * in_L[:-k] + 0.28 * in_R[:-k]) * g
    for d, g in tR:
        k = int(d * SR)
        if k < n:
            wR[k:] += (0.72 * in_R[:-k] + 0.28 * in_L[:-k]) * g
    wet = butter_filter(np.stack([wL, wR], axis=1), (180.0, 4800.0), "band", order=2)
    return (x_st + wet * mix).astype(np.float32)


def measure_r128(path: Path) -> tuple[float, float, float]:
    """Return (integrated_LUFS, LRA_LU, true_peak_dBTP) via ffmpeg ebur128."""
    err = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    err = err[err.rindex("Summary:") :]
    return tuple(
        float(re.search(rf"{k}:\s+(\S+) {u}", err)[1])
        for k, u in (("I", "LUFS"), ("LRA", "LU"), ("Peak", "dBFS"))
    )


def loudnorm_master(mix: np.ndarray, out_path: Path) -> tuple[float, float, float]:
    """Two-pass linear EBU R128 mastering (-16.0 LUFS / <= -1.5 dBTP) with atomic replace."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out_path.parent, prefix=".snap_master_") as td:
        raw, done = Path(td, "raw.wav"), Path(td, "mix.wav")
        sf.write(str(raw), np.clip(mix, -0.98, 0.98), SR, subtype="PCM_24")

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
        loud, lra, peak = measure_r128(done)
        if not (abs(loud - LUFS) <= LUFS_TOL and peak <= PEAK_MAX):
            raise SystemExit(f"Loudness/peak out of spec: {loud} LUFS, {peak} dBTP")
        os.replace(done, out_path)
    return loud, lra, peak


# ---------------------------------------------------------------------------
# Camera SFX synthesis & zero-loss timeline freeze shifting
# ---------------------------------------------------------------------------
def shift_timeline_for_freeze(
    tl: dict[str, Any],
    snap_frame: int = 906,
    inserted_frames: int = 22,
) -> dict[str, Any]:
    """Return a deep copy of `camera_timeline.json` with all frames > `snap_frame` shifted by +`inserted_frames`.

    Also shifts `hero_frames["exterior_03"]` to `snap_frame + inserted_frames` so VO Line 2 begins
    cleanly right as frozen time resumes (leaving a 0.73 s dialogue-free spotlight for the shutter
    snap and xenon flash capacitor onset).
    """
    out = copy.deepcopy(tl)
    fps = float(out["fps"])
    out["frames"] = int(out["frames"]) + inserted_frames
    out["duration_s"] = out["frames"] / fps

    def sh(f: int | None) -> int | None:
        if f is None:
            return None
        return int(f) + inserted_frames if int(f) > snap_frame else int(f)

    if "hero_frames" in out:
        out["hero_frames"] = {k: sh(v) for k, v in out["hero_frames"].items()}
        if "exterior_03" in out["hero_frames"]:
            out["hero_frames"]["exterior_03"] = snap_frame + inserted_frames

    if "door" in out:
        out["door"] = {k: sh(v) for k, v in out["door"].items()}
    if "lookdown" in out:
        out["lookdown"] = {k: sh(v) for k, v in out["lookdown"].items()}
    if "seated" in out:
        seated = {}
        for k, v in out["seated"].items():
            seated[k] = [sh(x) for x in v] if isinstance(v, list) else sh(v)
        out["seated"] = seated

    for step in out.get("footsteps", []):
        step["frame"] = sh(step["frame"])

    for veh in out.get("vehicle_passbys", []):
        for k in ("enter_frame", "peak_frame", "exit_frame", "splash_frame"):
            if k in veh:
                veh[k] = sh(veh[k])

    for pts in out.get("traffic", {}).values():
        for pt in pts:
            pt["frame"] = sh(pt["frame"])

    for bl in out.get("blinks", []):
        for k in ("close_start_frame", "closed_frame", "open_end_frame"):
            if k in bl:
                bl[k] = sh(bl[k])

    return out


def default_sfx_dir() -> Path:
    """Resolve default gitignored cache dir for the 3 locked camera SFX WAVs."""
    local = REPO / "renders" / "camera_snapshot" / "sfx_raw"
    env_root = os.environ.get("HK_REPO_ROOT")
    if env_root:
        env_dir = Path(env_root) / "renders" / "camera_snapshot" / "sfx_raw"
        if env_dir.is_dir() and not local.is_dir():
            return env_dir
    return local


def _require_sfx_files(sdir: Path) -> None:
    missing = [e["file"] for e in load_sfx_manifest() if not (sdir / e["file"]).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing camera SFX WAV(s) in {sdir}: {missing}. "
            f"Run `python3 extras/camera_snapshot/apply_snapshot.py fetch-sfx --sfx-dir {sdir}` "
            f"or pass `--fetch-sfx`."
        )


def build_camera_snapshot_sfx(
    sfx_dir: Path | str | None = None,
    snap_t: float = 30.1667,
    charge_delay_s: float = 0.105,
    charge_pitch: float = 0.85,
    charge_src_end_s: float = 1.71,
    auto_fetch: bool = False,
) -> tuple[np.ndarray, float, dict[str, Any]]:
    """Build close-mic stereo 35mm SLR shutter snap + Canon EOS 3000N xenon flash recharge clip.

    Returns `(clip_stereo, onset_offset_s, info_dict)` where `onset_offset_s` is the exact time
    inside `clip_stereo` where the shutter transient hits so `add_at(buf, clip, snap_t - onset_s)`
    locks the mechanical shutter click to `f0906` to the millisecond.
    """
    sdir = Path(sfx_dir) if sfx_dir is not None else default_sfx_dir()
    if auto_fetch:
        sdir = fetch_sfx(sdir, check_only=False)
    _require_sfx_files(sdir)

    # 1. Vintage 192 kHz mechanical 35mm shutter snap (SoundHolder old_cam6 event 8: 14.132..14.320 s)
    cam6, sr6 = sf.read(str(sdir / "old_cam6_shutter_192k.wav"), dtype="float32")
    if cam6.ndim > 1:
        cam6 = cam6.mean(axis=1)
    if sr6 != SR:
        raise ValueError(f"old_cam6_shutter_192k.wav must be {SR} Hz, got {sr6} Hz")
    shutter_mech = cam6[int(14.132 * SR) : int(14.320 * SR)].copy()
    shutter_mech = fade_edges(shutter_mech, 0.002, 0.025)
    shutter_mech = butter_filter(shutter_mech, (90.0, 17500.0), "band", order=2)
    shutter_mech = peaking_eq(shutter_mech, 3400.0, +2.0, q=1.0)
    shutter_mech = shutter_mech / (np.max(np.abs(shutter_mech)) + 1e-6)

    # 2. SLR reflex mirror slap / camera body resonance (Nikon D5500 event 0: 0.026..0.220 s)
    nikon, srn = sf.read(str(sdir / "nikon_d5500_shutter.wav"), dtype="float32")
    if nikon.ndim > 1:
        nikon = nikon.mean(axis=1)
    if srn != SR:
        raise ValueError(f"nikon_d5500_shutter.wav must be {SR} Hz, got {srn} Hz")
    shutter_body = nikon[int(0.026 * SR) : int(0.220 * SR)].copy()
    shutter_body = fade_edges(shutter_body, 0.002, 0.030)
    shutter_body = low_shelf(butter_filter(shutter_body, (85.0, 6500.0), "band", order=2), 260.0, +2.2)
    shutter_body = shutter_body / (np.max(np.abs(shutter_body)) + 1e-6)

    # Align both layers on their exact first strong transient peak (> 0.35 of max)
    pk_m = int(np.argmax(np.abs(shutter_mech) > 0.35))
    pk_b = int(np.argmax(np.abs(shutter_body) > 0.35))
    lead = max(pk_m, pk_b, int(0.015 * SR))
    n_shutter = lead + max(len(shutter_mech) - pk_m, len(shutter_body) - pk_b) + int(0.05 * SR)
    shutter_mono = np.zeros(n_shutter, dtype=np.float32)
    shutter_mono[lead - pk_m : lead - pk_m + len(shutter_mech)] += shutter_mech * 0.82
    shutter_mono[lead - pk_b : lead - pk_b + len(shutter_body)] += shutter_body * 0.44
    shutter_mono = shutter_mono / (np.max(np.abs(shutter_mono)) + 1e-6) * 0.92

    # 3. Canon EOS 3000N xenon flash capacitor recharge whine (0.00..1.71 s @ 0.85x -> 2.012 s)
    flash_raw, srf = sf.read(str(sdir / "canon_eos_3000n_flash_charge.wav"), dtype="float32")
    if flash_raw.ndim > 1:
        flash_raw = flash_raw.mean(axis=1)
    if srf != SR:
        raise ValueError(f"canon_eos_3000n_flash_charge.wav must be {SR} Hz, got {srf} Hz")
    flash_seg = flash_raw[: int(charge_src_end_s * SR)].copy()
    flash_whine = pitch_resample(flash_seg, charge_pitch)
    flash_whine = butter_filter(flash_whine, (1800.0, 13800.0), "band", order=3)

    n_w = len(flash_whine)
    env_w = np.ones(n_w, dtype=np.float32)
    fi = int(0.016 * SR)
    env_w[:fi] = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, fi, dtype=np.float32))
    t_w = np.arange(n_w, dtype=np.float32) / SR
    tail_lift = 1.0 + 0.65 * np.clip((t_w - 0.55) / 1.10, 0.0, 1.0)
    fo_start = int(max(0.0, (n_w / SR) - 0.72) * SR)
    fo_n = n_w - fo_start
    if fo_n > 1:
        u = np.linspace(0.0, 1.0, fo_n, dtype=np.float32)
        env_w[fo_start:] = (0.5 + 0.5 * np.cos(math.pi * u)) ** 1.4
    flash_whine = rms_normalize(flash_whine * env_w * tail_lift, target_dbfs=-23.5)

    whine_start = lead + int(round(charge_delay_s * SR))
    n_total = max(len(shutter_mono), whine_start + len(flash_whine)) + int(0.35 * SR)

    sh_st = pan_mono(shutter_mono, +0.08)
    wh_st = pan_mono(flash_whine, +0.11)
    dry = np.zeros((n_total, 2), dtype=np.float32)
    dry[: len(sh_st)] += sh_st
    dry[whine_start : whine_start + len(wh_st)] += wh_st

    wet = kowloon_alley_reverb(dry, mix=0.06)
    info = {
        "snap_t_s": round(snap_t, 4),
        "onset_offset_s": round(lead / SR, 4),
        "shutter_dur_s": round(len(shutter_mono) / SR, 3),
        "whine_start_s": round(snap_t + charge_delay_s, 3),
        "whine_end_s": round(snap_t + charge_delay_s + len(flash_whine) / SR, 3),
        "whine_dur_s": round(len(flash_whine) / SR, 3),
        "charge_pitch": charge_pitch,
    }
    return wet, lead / SR, info


def _load_audio_builder(builder: str) -> tuple[Any, Path]:
    """Load an audio builder module (`auto`, `v4`, `v3`, `base`, or explicit path)."""
    audio_root = Path(os.environ.get("HK_REPO_ROOT") or REPO) / "audio"
    repo_audio = REPO / "audio"

    def find_named(fname: str) -> Path | None:
        for base in (audio_root, repo_audio):
            cand = base / fname
            if cand.is_file():
                return cand
        return None

    if builder == "auto":
        path = (
            find_named("build_noir_audio_v4.py")
            or find_named("build_noir_audio_v3.py")
            or find_named("build_noir_audio.py")
        )
    elif builder == "v4":
        path = find_named("build_noir_audio_v4.py")
    elif builder == "v3":
        path = find_named("build_noir_audio_v3.py")
    elif builder == "base":
        path = find_named("build_noir_audio.py")
    else:
        path = Path(builder)

    if path is None or not path.is_file():
        raise FileNotFoundError(f"Audio builder '{builder}' not found (checked {audio_root} and {repo_audio})")

    spec = importlib.util.spec_from_file_location(f"_hk_audio_builder_{path.stem}", str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, path


def _focus_envelope(n_samples: int, snap_t: float, depth_db: float, hold_s: float, recover_s: float) -> np.ndarray:
    t_axis = np.arange(n_samples, dtype=np.float32) / SR
    dip_depth = 1.0 - 10.0 ** (-abs(depth_db) / 20.0)
    down = np.clip((t_axis - (snap_t - 0.02)) / 0.12, 0.0, 1.0)
    down = down * down * (3.0 - 2.0 * down)
    up = np.clip((t_axis - (snap_t + hold_s)) / recover_s, 0.0, 1.0)
    up = up * up * (3.0 - 2.0 * up)
    return (1.0 - dip_depth * down * (1.0 - up)).astype(np.float32)


def build_freeze_audio_master(
    tl_raw: dict[str, Any],
    out_path: Path,
    sfx_dir: Path | str | None = None,
    snap_frame: int = 906,
    inserted_frames: int = 22,
    audio_builder: str = "auto",
    base_audio_path: Path | None = None,
    vo_engine: str = "elevenlabs",
    vo_gain_db: float = 1.5,
    sfx_gain: float = 1.15,
    isolated_out: Path | None = None,
    auto_fetch_sfx: bool = False,
) -> dict[str, Any]:
    """Build frame-locked 60.733 s (1,822-frame) soundtrack with 35mm camera shutter + flash recharge."""
    tl = shift_timeline_for_freeze(tl_raw, snap_frame=snap_frame, inserted_frames=inserted_frames)
    fps = float(tl["fps"])
    dur = float(tl["duration_s"])
    snap_t = seconds(snap_frame, fps)

    cam_sfx, onset_s, cam_info = build_camera_snapshot_sfx(
        sfx_dir=sfx_dir,
        snap_t=snap_t,
        charge_delay_s=0.105,
        charge_pitch=0.85,
        charge_src_end_s=1.71,
        auto_fetch=auto_fetch_sfx,
    )
    if isolated_out is not None:
        isolated_out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(isolated_out), np.clip(cam_sfx, -0.98, 0.98), SR, subtype="PCM_24")

    print(
        f"[snapshot-audio] Building frame-locked {dur:.3f}s ({tl['frames']} frames, "
        f"+{inserted_frames} freeze frames at f{snap_frame}) soundtrack..."
    )
    print(f"[snapshot-audio] Camera hero SFX: {json.dumps(cam_info)}")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    if base_audio_path is not None:
        base_sig, base_sr = sf.read(str(base_audio_path), dtype="float32", always_2d=True)
        if base_sr != SR or base_sig.shape[1] != 2:
            raise ValueError(f"{base_audio_path}: expected 48 kHz stereo WAV, got {base_sr} Hz {base_sig.shape[1]}ch")
        # Gently dip single stereo bus during dialogue-free freeze window before VO Line 2 enters
        focus_env = _focus_envelope(len(base_sig), snap_t, depth_db=2.2, hold_s=0.60, recover_s=0.35)
        stem_camera = np.zeros_like(base_sig)
        add_at(stem_camera, cam_sfx, snap_t - onset_s, sfx_gain)
        mix = base_sig * focus_env[:, None] + stem_camera * 0.64
        mix = butter_filter(mix, 28.0, "high", order=2)
        mix = fade_edges(mix, 0.15, 0.45)
        builder_used = f"base_wav:{base_audio_path}"
    else:
        mod, builder_path = _load_audio_builder(audio_builder)
        builder_used = str(builder_path)
        with tempfile.TemporaryDirectory(dir=out_path.parent, prefix=".snap_audio_") as td:
            stems_dir = Path(td, "stems")
            base_wav = Path(td, "base_shifted.wav")

            # Check whether this builder supports multi-stem export (v3/v4) vs single-bus (tracked base)
            import inspect

            sig_params = inspect.signature(mod.build_mix).parameters
            if "stems_dir" in sig_params:
                mod.build_mix(tl, base_wav, vo_gain_db=vo_gain_db, vo_close=True, stems_dir=stems_dir)
                stem_amb, _ = sf.read(str(stems_dir / "stem_amb.wav"), dtype="float32")
                stem_events, _ = sf.read(str(stems_dir / "stem_events.wav"), dtype="float32")
                stem_foley, _ = sf.read(str(stems_dir / "stem_foley.wav"), dtype="float32")
                stem_vo, _ = sf.read(str(stems_dir / "stem_vo.wav"), dtype="float32")

                focus_env = _focus_envelope(len(stem_amb), snap_t, depth_db=2.8, hold_s=0.85, recover_s=0.78)
                stem_amb = stem_amb * focus_env[:, None]
                stem_events = stem_events * (0.65 + 0.35 * focus_env[:, None])

                stem_camera = np.zeros_like(stem_amb)
                add_at(stem_camera, cam_sfx, snap_t - onset_s, sfx_gain)
                mix = (stem_amb + stem_events + stem_foley + stem_vo + stem_camera) * 0.64
            else:
                mod.build_mix(tl, base_wav, vo_engine=vo_engine, vo_gain_db=vo_gain_db, vo_close=True)
                base_sig, _ = sf.read(str(base_wav), dtype="float32", always_2d=True)
                focus_env = _focus_envelope(len(base_sig), snap_t, depth_db=2.2, hold_s=0.60, recover_s=0.35)
                stem_camera = np.zeros_like(base_sig)
                add_at(stem_camera, cam_sfx, snap_t - onset_s, sfx_gain)
                mix = base_sig * focus_env[:, None] + stem_camera * 0.64

            mix = butter_filter(mix, 28.0, "high", order=2)
            mix = fade_edges(mix, 0.15, 0.45)

    loud, lra, peak = loudnorm_master(mix, out_path)
    print(f"[snapshot-audio] WROTE MASTER: {out_path} ({dur:.3f}s @ {SR}Hz 24-bit stereo)")
    print(f"  builder={builder_used}  I={loud:.1f} LUFS  LRA={lra:.1f} LU  true_peak={peak:.1f} dBTP")
    return {
        "out": str(out_path),
        "duration_s": round(dur, 4),
        "frames": int(tl["frames"]),
        "inserted_frames": inserted_frames,
        "builder": builder_used,
        "lufs": loud,
        "lra": lra,
        "true_peak_dbtp": peak,
        "camera_sfx": cam_info,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Frame-locked time-shifted audio builder for the optional 35mm camera snapshot cut"
    )
    ap.add_argument("--timeline", default=None, help="Path to camera_timeline.json")
    ap.add_argument("--out", required=True, help="Output 48 kHz / 24-bit WAV path")
    ap.add_argument("--sfx-dir", default=str(default_sfx_dir()), help="Directory containing 48 kHz camera SFX WAVs")
    ap.add_argument("--fetch-sfx", action="store_true", help="Auto-download & SHA-256 verify missing camera SFX")
    ap.add_argument("--sfx-only", action="store_true", help="Write only the isolated shutter + flash recharge WAV")
    ap.add_argument("--isolated", default=None, help="Optional sidecar path for isolated camera SFX WAV")
    ap.add_argument("--audio-builder", default="auto", help="Base builder: auto | v4 | v3 | base | /path/to/script.py")
    ap.add_argument("--base-audio", default=None, help="Optional pre-rendered shifted 60.733 s stereo WAV")
    ap.add_argument("--vo-engine", default="elevenlabs", choices=("elevenlabs", "qwen3", "kokoro"))
    ap.add_argument("--vo-gain-db", type=float, default=1.5)
    ap.add_argument("--sfx-gain", type=float, default=1.15)
    ap.add_argument("--snap-frame", type=int, default=906)
    ap.add_argument("--inserted", type=int, default=22)
    args = ap.parse_args()

    if args.sfx_only:
        snap_t = seconds(args.snap_frame, 30.0)
        cam_sfx, _, cam_info = build_camera_snapshot_sfx(
            sfx_dir=args.sfx_dir, snap_t=snap_t, auto_fetch=args.fetch_sfx
        )
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), np.clip(cam_sfx, -0.98, 0.98), SR, subtype="PCM_24")
        print(f"[snapshot-audio] Wrote isolated camera SFX to {out}: {json.dumps(cam_info)}")
        return

    if not args.timeline:
        ap.error("--timeline is required unless --sfx-only is set")
    tl_raw = json.loads(Path(args.timeline).read_text())
    build_freeze_audio_master(
        tl_raw=tl_raw,
        out_path=Path(args.out),
        sfx_dir=args.sfx_dir,
        snap_frame=args.snap_frame,
        inserted_frames=args.inserted,
        audio_builder=args.audio_builder,
        base_audio_path=Path(args.base_audio) if args.base_audio else None,
        vo_engine=args.vo_engine,
        vo_gain_db=args.vo_gain_db,
        sfx_gain=args.sfx_gain,
        isolated_out=Path(args.isolated) if args.isolated else None,
        auto_fetch_sfx=args.fetch_sfx,
    )


if __name__ == "__main__":
    main()
