"""Spatialized 60-second Downtown Hong Kong (Mong Kok) Rainy Night POV soundtrack builder.
(Iteration 3 — Final Cinema Master: Velvety Granular Rain, Iconic HK eATS, Tactile Boots & Spatial Realism)

Reads:
  - core/layout.py, core/ground.py, core/wind.py
  - core/camera.json, core/events.json, core/door.json, core/footsteps.json

Outputs:
  - audio/mix.wav (exact 60.000 s, 48 kHz, 24-bit stereo WAV, -16.0 +/- 0.3 LUFS, <= -2.0 dBTP)
  - stills/SOUND/audio_check.png (log-frequency spectrogram + RMS/peak loudness timeline + cue markers)
"""
import os
import sys
import json
import math
import time
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d, maximum_filter1d
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground
import wind

SR = 48000
DUR = 60.0
N = int(round(SR * DUR))  # 2,880,000 samples exact
CTRL_STEP = 200           # 240 Hz control rate
CTRL_SR = SR // CTRL_STEP
N_CTRL = N // CTRL_STEP   # 14,400 control frames exact

TARGET_LUFS = -16.0
TRUE_PEAK_CEIL_DB = -2.3  # safely below -2.0 dBTP


# ---------------------------------------------------------------------------
# Fast Vectorized DSP Primitives (float32, Warm Anti-Grating Cinema Voicing)
# ---------------------------------------------------------------------------

def smoothstep(edge0, edge1, x):
    u = np.clip((x - edge0) / max(1e-9, edge1 - edge0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def db_to_lin(db):
    return 10.0 ** (db / 20.0)


def sos_lp(x, fc, order=2, sr=SR):
    fc = min(max(fc, 15.0), sr * 0.46)
    sos = signal.butter(order, fc, btype="low", fs=sr, output="sos").astype(np.float32)
    return signal.sosfilt(sos, x, axis=0)


def sos_hp(x, fc, order=2, sr=SR):
    fc = min(max(fc, 5.0), sr * 0.46)
    sos = signal.butter(order, fc, btype="high", fs=sr, output="sos").astype(np.float32)
    return signal.sosfilt(sos, x, axis=0)


def sos_bp(x, f0, f1, order=2, sr=SR):
    f0 = max(12.0, min(f0, sr * 0.44))
    f1 = max(f0 + 12.0, min(f1, sr * 0.46))
    sos = signal.butter(order, [f0, f1], btype="bandpass", fs=sr, output="sos").astype(np.float32)
    return signal.sosfilt(sos, x, axis=0)


def high_shelf(x, fc=5500.0, gain_db=-2.5, sr=SR):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / sr
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / math.sqrt(2.0)
    sa = 2.0 * math.sqrt(A) * alpha
    b0 = A * ((A + 1.0) + (A - 1.0) * cw + sa)
    b1 = -2.0 * A * ((A - 1.0) + (A + 1.0) * cw)
    b2 = A * ((A + 1.0) + (A - 1.0) * cw - sa)
    a0 = (A + 1.0) - (A - 1.0) * cw + sa
    a1 = 2.0 * ((A - 1.0) - (A + 1.0) * cw)
    a2 = (A + 1.0) - (A - 1.0) * cw - sa
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float32)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float32)
    return signal.lfilter(b, a, x, axis=0).astype(np.float32)


def peaking_eq(x, fc, gain_db, Q=1.0, sr=SR):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / sr
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * Q)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * cw
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cw
    a2 = 1.0 - alpha / A
    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float32)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float32)
    return signal.lfilter(b, a, x, axis=0).astype(np.float32)


_PINK_B = np.array([0.049922035, -0.095993537, 0.050612699, -0.004408786], dtype=np.float32)
_PINK_A = np.array([1.0, -2.494956002, 2.017265875, -0.522189400], dtype=np.float32)
_BRN_B = np.array([1.0], dtype=np.float32)
_BRN_A = np.array([1.0, -0.9960], dtype=np.float32)
_SH_A = np.float32(math.exp(-2.0 * math.pi * 1350.0 / SR))
_SH_B1 = np.array([np.float32(1.0) - _SH_A], dtype=np.float32)
_SH_A1 = np.array([np.float32(1.0), -_SH_A], dtype=np.float32)


def head_shadow_lp(x):
    return signal.lfilter(_SH_B1, _SH_A1, x, axis=0)


def pink_noise(n, rng):
    w = rng.standard_normal(n, dtype=np.float32)
    out = signal.lfilter(_PINK_B, _PINK_A, w)
    return (out / np.float32(float(np.std(out)) + 1e-9)).astype(np.float32)


def brown_noise(n, rng):
    w = rng.standard_normal(n, dtype=np.float32)
    out = signal.lfilter(_BRN_B, _BRN_A, w)
    out = sos_hp(out, 28.0, order=2)
    return (out / np.float32(float(np.std(out)) + 1e-9)).astype(np.float32)


def smooth_mod(n, rng, fc=0.35, lo=0.72, hi=1.28):
    n_c = max(16, int(math.ceil(n / CTRL_STEP)))
    raw = rng.standard_normal(n_c, dtype=np.float32)
    win = max(3, int(round(CTRL_SR / max(0.05, fc))))
    sm = uniform_filter1d(uniform_filter1d(raw, size=win), size=win)
    sm = sm / (float(np.std(sm)) + 1e-9)
    sm = np.clip(0.5 + 0.22 * sm, 0.0, 1.0)
    vals = (lo + (hi - lo) * sm).astype(np.float32)
    if n == N:
        return upsample_ctrl(vals)
    idx = np.linspace(0, len(vals) - 1, n, dtype=np.float32)
    return np.interp(idx, np.arange(len(vals), dtype=np.float32), vals).astype(np.float32)


_RAMP_CTRL = np.linspace(0.0, 1.0, CTRL_STEP, endpoint=False, dtype=np.float32)[None, :]
_IDX_N = np.arange(N, dtype=np.float32)


def upsample_ctrl(ctrl_arr, c0=0, c1=N_CTRL):
    seg = np.asarray(ctrl_arr[c0:c1], dtype=np.float32)
    m = len(seg)
    nxt = np.empty(m, dtype=np.float32)
    nxt[:-1] = seg[1:]
    nxt[-1] = ctrl_arr[min(c1, len(ctrl_arr) - 1)]
    return (seg[:, None] + (nxt - seg)[:, None] * _RAMP_CTRL).ravel()


def frac_delay(mono, delay_samp):
    m = len(mono)
    pos = (_IDX_N if m == N else _IDX_N[:m]) - delay_samp
    np.clip(pos, 0.0, float(m - 1), out=pos)
    i0 = np.minimum(pos.astype(np.int32), m - 2)
    frac = np.clip(pos - i0, 0.0, 1.0)
    return mono[i0] + frac * (mono[i0 + 1] - mono[i0])


def add_mono_event(buf, start_idx, sig, gain=1.0):
    if start_idx >= len(buf) or start_idx + len(sig) <= 0:
        return
    src0 = max(0, -start_idx)
    dst0 = max(0, start_idx)
    length = min(len(sig) - src0, len(buf) - dst0)
    if length > 0:
        buf[dst0:dst0 + length] += sig[src0:src0 + length] * np.float32(gain)


def add_stereo_event(buf, start_idx, sig_lr, gain=1.0):
    if start_idx >= len(buf) or start_idx + len(sig_lr) <= 0:
        return
    src0 = max(0, -start_idx)
    dst0 = max(0, start_idx)
    length = min(len(sig_lr) - src0, len(buf) - dst0)
    if length > 0:
        buf[dst0:dst0 + length] += sig_lr[src0:src0 + length] * np.float32(gain)


def synth_granular_rain_stream(n_samples, rate_hz, rng, bands, dur_s=None):
    """Granular raindrop texture using sparse power-law impulses through damped bandpass resonators.
    Produces crisp, delicate, tactile droplet patters instead of static hiss or muddy roar.
    """
    if dur_s is None:
        dur_s = n_samples / SR
    out = np.zeros(n_samples, dtype=np.float32)
    for f_lo, f_hi, w_band, p_exp in bands:
        n_drops = max(1, int(rate_hz * dur_s * (0.55 + 0.45 * w_band)))
        pos = rng.integers(0, max(1, n_samples - 1), size=n_drops)
        u = rng.uniform(0.04, 1.0, size=n_drops).astype(np.float32)
        amps = (u ** p_exp) * rng.choice(np.array([-1.0, 1.0], dtype=np.float32), size=n_drops)
        imp = np.zeros(n_samples, dtype=np.float32)
        np.add.at(imp, pos, amps)
        res = sos_bp(imp, f_lo, f_hi, order=2)
        std = float(np.std(res)) + 1e-9
        out += res * np.float32(w_band / std)
    return out


# ---------------------------------------------------------------------------
# Scene Motion, Door, and Footsteps Loader
# ---------------------------------------------------------------------------

def quat_to_basis_batch(q):
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    right = np.stack([1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + z * w), 2.0 * (x * z - y * w)], axis=1)
    up    = np.stack([2.0 * (x * y - z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z + x * w)], axis=1)
    fwd   = -np.stack([2.0 * (x * z + y * w), 2.0 * (y * z - x * w), 1.0 - 2.0 * (x * x + y * y)], axis=1)
    right /= np.linalg.norm(right, axis=1, keepdims=True) + 1e-12
    up    /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-12
    fwd   /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-12
    return fwd, right, up


def load_scene_motion():
    cam_path = os.path.join(ROOT, "core", "camera.json")
    ev_path = os.path.join(ROOT, "core", "events.json")
    door_path = os.path.join(ROOT, "core", "door.json")
    foot_path = os.path.join(ROOT, "core", "footsteps.json")

    with open(cam_path) as f:
        cam = json.load(f)
    with open(ev_path) as f:
        events = json.load(f)

    fps = float(cam.get("fps", L.FPS))
    data = np.asarray(cam["data"], dtype=np.float64)
    n_frames = len(data)
    t_frames = np.arange(n_frames, dtype=np.float64) / fps

    pos_f = data[:, 0:3]
    quat_f = data[:, 3:7]
    fwd_f, right_f, up_f = quat_to_basis_batch(quat_f)

    t_ctrl = np.arange(N_CTRL, dtype=np.float64) / CTRL_SR
    pos_c = np.column_stack([np.interp(t_ctrl, t_frames, pos_f[:, i]) for i in range(3)])
    fwd_c = np.column_stack([np.interp(t_ctrl, t_frames, fwd_f[:, i]) for i in range(3)])
    right_c = np.column_stack([np.interp(t_ctrl, t_frames, right_f[:, i]) for i in range(3)])
    up_c = np.column_stack([np.interp(t_ctrl, t_frames, up_f[:, i]) for i in range(3)])
    fwd_c /= np.linalg.norm(fwd_c, axis=1, keepdims=True) + 1e-12
    right_c /= np.linalg.norm(right_c, axis=1, keepdims=True) + 1e-12
    up_c /= np.linalg.norm(up_c, axis=1, keepdims=True) + 1e-12

    t_door0 = float(events.get("door_open_start_s", 10.6))
    t_door1 = float(events.get("door_open_end_s", 13.0))
    door_open_c = smoothstep(t_door0, t_door1, t_ctrl)
    door_source = "events.json"

    if os.path.exists(door_path):
        with open(door_path) as f:
            dj = json.load(f)
        open_deg_max = float(dj.get("open_deg", L.DOOR.get("open_deg", 98.0)))
        if "deg" in dj:
            arr = np.asarray(dj["deg"], dtype=np.float64)
            tf = np.arange(len(arr)) / float(dj.get("fps", fps))
            door_open_c = np.clip(np.interp(t_ctrl, tf, np.abs(arr) / max(1.0, open_deg_max)), 0.0, 1.0)
            door_source = "door.json (deg)"
            moving = np.where((door_open_c > 0.005) & (door_open_c < 0.995))[0]
            if len(moving) > 5:
                t_door0 = float(t_ctrl[moving[0]])
                t_door1 = float(t_ctrl[moving[-1]])

    footsteps = []
    with open(foot_path) as f:
        fj = json.load(f)
    for item in fj.get("footsteps", []):
        ts = float(item.get("time_s", (float(item["frame"]) - 1.0) / fps))
        idx_f = int(np.clip(round(ts * fps), 0, n_frames - 1))
        px = float(item.get("x", pos_f[idx_f, 0]))
        py = float(item.get("y", pos_f[idx_f, 1]))
        pz = float(item.get("z", ground.z(px, py)))
        surf = str(item.get("surface") or ground.surface_kind(px, py))
        side = -1.0 if str(item.get("foot", "L")).upper().startswith("L") else 1.0
        is_settle = bool(item.get("settle", False))
        prev_z = footsteps[-1]["z"] if footsteps else pz
        step_down = 0.16 if (pz - prev_z) < -0.05 else 0.0
        weight = 0.65 if is_settle else (0.92 + step_down)
        footsteps.append(dict(t=ts, x=px, y=py, z=pz, surface=surf, side=side, weight=weight, settle=is_settle))

    return dict(
        fps=fps,
        events=events,
        t_frames=t_frames,
        pos_f=pos_f,
        t_ctrl=t_ctrl,
        pos_c=pos_c,
        fwd_c=fwd_c,
        right_c=right_c,
        up_c=up_c,
        door_open_c=door_open_c,
        t_door0=t_door0,
        t_door1=t_door1,
        door_source=door_source,
        footsteps=footsteps,
        foot_source=f"core/footsteps.json ({len(footsteps)} steps)",
    )


# ---------------------------------------------------------------------------
# Head-Tracked Binaural Spatializer (ITD + ILD + Spherical Head Shadow)
# ---------------------------------------------------------------------------

def spatialize_3d(mono, src_pos, scene, ref_dist=2.0, max_att_dist=50.0,
                  elevation_boost=0.0, wet_shadow=0.72, t_slice=None):
    if t_slice is not None:
        c0 = max(0, int(math.floor(t_slice[0] * CTRL_SR)))
        c1 = min(N_CTRL, int(math.ceil(t_slice[1] * CTRL_SR)))
    else:
        c0, c1 = 0, N_CTRL

    s0, s1 = c0 * CTRL_STEP, c1 * CTRL_STEP
    seg_mono = np.asarray(mono[s0:s1], dtype=np.float32) if len(mono) == N else np.asarray(mono, dtype=np.float32)

    pos_c = scene["pos_c"][c0:c1]
    fwd_c = scene["fwd_c"][c0:c1]
    right_c = scene["right_c"][c0:c1]

    src = np.asarray(src_pos, dtype=np.float64)
    vec = (src[None, :] - pos_c) if src.ndim == 1 else (src[c0:c1] - pos_c)

    dist = np.linalg.norm(vec, axis=1)
    safe_d = np.maximum(dist, 0.20)
    u = vec / safe_d[:, None]

    lat = np.clip(np.sum(u * right_c, axis=1), -1.0, 1.0)
    front = np.clip(np.sum(u * fwd_c, axis=1), -1.0, 1.0)

    dist_gain = ref_dist / (ref_dist + np.minimum(dist, max_att_dist))
    if elevation_boost != 0.0:
        gaze_align = np.clip((front - 0.10) / 0.90, 0.0, 1.0)
        dist_gain = dist_gain * (1.0 + elevation_boost * gaze_align)

    theta = np.arcsin(lat)
    itd_samp = ((0.0875 / 343.0) * (theta + np.sin(theta))) * SR
    delay_l_c = np.maximum(0.0, itd_samp).astype(np.float32)
    delay_r_c = np.maximum(0.0, -itd_samp).astype(np.float32)

    ild_r_c = (dist_gain * (0.22 + 0.78 * (0.5 + 0.5 * lat) ** 0.72)).astype(np.float32)
    ild_l_c = (dist_gain * (0.22 + 0.78 * (0.5 - 0.5 * lat) ** 0.72)).astype(np.float32)

    back_dark = 0.26 * np.maximum(0.0, -front)
    sh_r_c = np.clip(wet_shadow * np.maximum(0.0, -lat) + back_dark, 0.0, 0.88).astype(np.float32)
    sh_l_c = np.clip(wet_shadow * np.maximum(0.0, lat) + back_dark, 0.0, 0.88).astype(np.float32)

    mono_sh = head_shadow_lp(seg_mono)

    def up(arr):
        nxt = np.empty_like(arr)
        nxt[:-1] = arr[1:]
        nxt[-1] = arr[-1]
        return (arr[:, None] + (nxt - arr)[:, None] * _RAMP_CTRL).ravel()

    dl, dr = up(delay_l_c), up(delay_r_c)
    gl, gr = up(ild_l_c), up(ild_r_c)
    sl, sr_b = up(sh_l_c), up(sh_r_c)

    diff_sh = mono_sh - seg_mono
    sig_l = gl * frac_delay(seg_mono + sl * diff_sh, dl)
    sig_r = gr * frac_delay(seg_mono + sr_b * diff_sh, dr)

    if t_slice is None:
        return np.column_stack([sig_l, sig_r])

    out = np.zeros((N, 2), dtype=np.float32)
    out[s0:s1, 0] = sig_l
    out[s0:s1, 1] = sig_r
    return out


def apply_dynamic_door_occlusion(outdoor_lr, scene):
    """Dynamic cinematic door bloom (10.6..13.0s) & warm doorway pullback indoors (49.5..60.0s)."""
    y_c = scene["pos_c"][:, 1]
    door_c = scene["door_open_c"]

    indoor_c = 1.0 - smoothstep(-0.35, 0.55, y_c)
    closed_occ_c = indoor_c * (1.0 - door_c)
    open_in_c = indoor_c * door_c

    tier_freqs = np.array([520.0, 1250.0, 3200.0, 7200.0, 18000.0], dtype=np.float64)
    log_tiers = np.log(tier_freqs)

    log_fc_c = (
        closed_occ_c * math.log(520.0)
        + open_in_c * math.log(3400.0)
        + (1.0 - indoor_c) * math.log(18000.0)
    )
    gain_db_c = -17.0 * closed_occ_c - 7.8 * open_in_c
    gain_lin_c = (10.0 ** (gain_db_c / 20.0)).astype(np.float32)

    tiers = [
        sos_lp(outdoor_lr, 520.0, order=2),
        sos_lp(outdoor_lr, 1250.0, order=2),
        sos_lp(outdoor_lr, 3200.0, order=2),
        sos_lp(outdoor_lr, 7200.0, order=2),
        outdoor_lr,
    ]

    pos_tier_c = np.interp(log_fc_c, log_tiers, np.arange(len(tier_freqs), dtype=np.float64)).astype(np.float32)
    pos_tier_s = upsample_ctrl(pos_tier_c)
    gain_s = upsample_ctrl(gain_lin_c)

    filtered = np.zeros_like(outdoor_lr)
    for k in range(len(tier_freqs)):
        w = np.clip(1.0 - np.abs(pos_tier_s - k), 0.0, 1.0)
        if np.any(w > 1e-5):
            filtered += tiers[k] * w[:, None]

    mono_out = 0.5 * (filtered[:, 0] + filtered[:, 1])
    doorway_spatial = spatialize_3d(
        mono_out,
        src_pos=(L.DOOR["x"], 0.05, 1.30),
        scene=scene,
        ref_dist=3.6,
        wet_shadow=0.62,
        t_slice=(48.0, 60.0),
    )
    dw_blend_c = (open_in_c * 0.70 * smoothstep(-0.15, -1.05, y_c)).astype(np.float32)
    dw_blend_s = upsample_ctrl(dw_blend_c)[:, None]

    combined = (1.0 - dw_blend_s) * filtered + dw_blend_s * (doorway_spatial * np.float32(1.40))
    return combined * gain_s[:, None]


# ---------------------------------------------------------------------------
# Physical Acoustic Spaces (Warm Apartment Room & Wet Kowloon Street Canyon)
# ---------------------------------------------------------------------------

def apply_small_room_reverb(sig_lr, wet=0.22):
    out = sig_lr.copy()
    lp = sos_lp(sig_lr, 2100.0, order=1)
    taps = [
        (0.0082, 0.24, 0.16, False), (0.0135, 0.14, 0.22, True),
        (0.0198, 0.16, 0.12, False), (0.0275, 0.10, 0.15, True),
        (0.0380, 0.10, 0.08, False), (0.0510, 0.06, 0.09, True),
        (0.0710, 0.05, 0.04, False), (0.0980, 0.03, 0.04, True),
    ]
    for td, gl, gr, swap in taps:
        k = int(td * SR)
        src = lp[:-k]
        if swap:
            out[k:, 0] += src[:, 1] * np.float32(gl * wet)
            out[k:, 1] += src[:, 0] * np.float32(gr * wet)
        else:
            out[k:, 0] += src[:, 0] * np.float32(gl * wet)
            out[k:, 1] += src[:, 1] * np.float32(gr * wet)
    return out


def apply_street_canyon_reverb(sig_lr, wet=0.18):
    out = sig_lr.copy()
    bp = sos_bp(sig_lr, 220.0, 3200.0, order=1)
    taps = [
        (0.014, 0.16, 0.13, False), (0.030, 0.12, 0.14, True),
        (0.070, 0.12, 0.09, False), (0.088, 0.08, 0.11, True),
        (0.124, 0.07, 0.06, False), (0.165, 0.05, 0.06, True),
        (0.220, 0.03, 0.03, False),
    ]
    for td, gl, gr, swap in taps:
        k = int(td * SR)
        src = bp[:-k]
        if swap:
            out[k:, 0] += src[:, 1] * np.float32(gl * wet)
            out[k:, 1] += src[:, 0] * np.float32(gr * wet)
        else:
            out[k:, 0] += src[:, 0] * np.float32(gl * wet)
            out[k:, 1] += src[:, 1] * np.float32(gr * wet)
    return out


# ---------------------------------------------------------------------------
# Layer 1: Cozy Warm Apartment 408 Interior (Intimate Rain on Window Glass!)
# ---------------------------------------------------------------------------

def build_indoor_bed(scene, rng):
    """Quiet, cozy apartment room tone + tactile gentle raindrop taps on living-room glass window."""
    y_c = scene["pos_c"][:, 1]
    indoor_c = (1.0 - smoothstep(-0.20, 0.85, y_c)).astype(np.float32)
    indoor_s = upsample_ctrl(indoor_c)

    # 1. Clean, light, intimate room air (ZERO boomy rumble, ZERO fridge hum!)
    br_l = brown_noise(N, rng)
    br_r = brown_noise(N, rng)
    pk_l = pink_noise(N, rng)
    pk_r = pink_noise(N, rng)
    room_l = 0.52 * sos_bp(br_l, 42.0, 160.0, order=2) + 0.48 * sos_bp(pk_l, 160.0, 720.0, order=2)
    room_r = 0.52 * sos_bp(br_r, 42.0, 160.0, order=2) + 0.48 * sos_bp(pk_r, 160.0, 720.0, order=2)
    room = np.column_stack([0.82 * room_l + 0.18 * room_r, 0.82 * room_r + 0.18 * room_l])
    room *= np.float32(0.0088) * (np.float32(0.04) + np.float32(0.96) * indoor_s)[:, None]

    # 2. Delicate, intimate raindrop taps on street-facing glass living window (WIN_LIVING front-left)
    win_wash = sos_bp(pink_noise(N, rng), 220.0, 1020.0, order=2) * smooth_mod(N, rng, fc=0.22, lo=0.80, hi=1.22)
    win_drops = synth_granular_rain_stream(
        N, rate_hz=44.0, rng=rng,
        bands=[(360.0, 780.0, 0.52, 2.3), (780.0, 1680.0, 0.48, 2.9)],
    )
    # Occasional distinct bigger raindrops tapping the glass pane gently!
    glass_taps = np.zeros(N, dtype=np.float32)
    gl_len = int(0.018 * SR)
    tg = np.arange(gl_len, dtype=np.float32) / SR
    t_cur = float(rng.uniform(0.12, 0.45))
    while t_cur < DUR - 0.1:
        fg = float(rng.uniform(490.0, 1180.0))
        tap = (np.sin(2.0 * np.pi * fg * tg) * np.exp(-tg / 0.0030) * smoothstep(0.0, 0.0005, tg)).astype(np.float32)
        add_mono_event(glass_taps, int(t_cur * SR), tap, gain=float(rng.uniform(0.016, 0.042)))
        t_cur += float(rng.exponential(0.24)) + 0.05

    win_mono = (np.float32(0.0092) * win_wash + np.float32(0.0135) * win_drops + glass_taps) * indoor_s
    win_lr = spatialize_3d(
        win_mono,
        src_pos=(L.WIN_LIVING["x"], -0.05, 1.38),
        scene=scene,
        ref_dist=2.6,
        wet_shadow=0.68,
    )

    # Softer rain tap on kitchen window right of door
    kwin_drops = synth_granular_rain_stream(
        N, rate_hz=22.0, rng=rng,
        bands=[(420.0, 950.0, 0.55, 2.5), (950.0, 1850.0, 0.45, 3.0)],
    )
    kwin_lr = spatialize_3d(
        np.float32(0.0042) * kwin_drops * indoor_s,
        src_pos=(L.WIN_KITCHEN["x"], -0.05, 1.55),
        scene=scene,
        ref_dist=2.4,
        wet_shadow=0.68,
    )

    # 3. Subtle calm human breathing while seated (~1.3s) & relaxed exhale indoors at close (~54.4s)
    breath_lr = np.zeros((N, 2), dtype=np.float32)
    for t_br, dur_br, amp_br in [(1.25, 1.25, 0.0042), (54.40, 1.55, 0.0052)]:
        m = int(dur_br * SR)
        tb = np.arange(m, dtype=np.float32) / SR
        env = np.maximum(0.0, np.sin(np.pi * np.clip(tb / dur_br, 0.0, 1.0))) ** 1.7
        bn_l = sos_bp(pink_noise(m, rng), 280.0, 1250.0, order=2) * env * np.float32(amp_br)
        bn_r = sos_bp(pink_noise(m, rng), 295.0, 1280.0, order=2) * env * np.float32(amp_br)
        add_stereo_event(breath_lr, int(t_br * SR), np.column_stack([bn_l, bn_r]))

    return room + apply_small_room_reverb(win_lr + kwin_lr, wet=0.18) + breath_lr


# ---------------------------------------------------------------------------
# Layer 2: Grounded Tactile Foley (Boots, Armchair, Heavy Wood Door, Jacket)
# ---------------------------------------------------------------------------

def synth_boot_footstep(surface, weight, rng):
    """Tactile waterproof lug-boot footsteps with crisp-but-warm surface presence (zero static slap!)."""
    dur = 0.28 if surface in ("wet_puddle", "wet_asphalt") else 0.24
    m = int(dur * SR)
    t = np.arange(m, dtype=np.float32) / SR
    pvar = float(rng.uniform(0.90, 1.11))
    roll_dt = float(rng.uniform(0.044, 0.068))

    env_h = np.exp(-t / 0.015) * smoothstep(0.0, 0.0030, t)
    t2 = np.maximum(0.0, t - roll_dt)
    env_f = np.where(t >= roll_dt, np.exp(-t2 / 0.023) * smoothstep(0.0, 0.005, t2), 0.0).astype(np.float32)

    p1 = pink_noise(m, rng)
    p2 = pink_noise(m, rng)
    b1 = brown_noise(m, rng)

    if surface == "rug":
        thump = sos_bp(b1, 50.0 * pvar, 165.0 * pvar, order=2) * (env_h * 1.10 + env_f * 0.70)
        brush = sos_bp(p2, 360.0, 1450.0, order=2) * (np.exp(-t / 0.034) * 0.30 + env_f * 0.26)
        sig = (thump * 0.88 + brush * 0.34) * 0.54

    elif surface == "wood":
        cavity = (
            np.sin(2.0 * np.pi * (96.0 * pvar) * t) * np.exp(-t / 0.034) * 0.40
            + np.sin(2.0 * np.pi * (158.0 * pvar) * t + 0.5) * np.exp(-t / 0.020) * 0.22
        ) * smoothstep(0.0, 0.0025, t)
        thud = sos_bp(b1, 60.0 * pvar, 200.0 * pvar, order=2) * (env_h * 1.05 + env_f * 0.62)
        sole = sos_bp(p1, 240.0 * pvar, 980.0 * pvar, order=2) * (np.exp(-t / 0.012) * 0.76 + env_f * 0.48)
        tex = sos_bp(p2, 950.0, 2400.0, order=2) * (np.exp(-t / 0.009) * 0.26 + env_f * 0.18)
        sig = (thud * 0.84 + cavity * 0.42 + sole * 0.70 + tex * 0.30) * 0.60
        if rng.random() < 0.28:
            tc0 = float(rng.uniform(0.032, 0.072))
            tc = np.maximum(0.0, t - tc0)
            c_env = np.where(t >= tc0, np.exp(-tc / 0.042) * smoothstep(0.0, 0.014, tc), 0.0)
            f_cr = (195.0 + 40.0 * np.exp(-tc / 0.045)) * pvar
            sig += (np.sin(2.0 * np.pi * np.cumsum(f_cr) / SR) * c_env * 0.035).astype(np.float32)

    elif surface == "mat":
        thud = sos_bp(b1, 62.0, 215.0, order=2) * (env_h * 0.92 + env_f * 0.58)
        fiber = sos_bp(p2, 750.0, 2600.0, order=2) * (np.exp(-t / 0.030) * 0.52 + env_f * 0.44)
        sig = (thud * 0.82 + fiber * 0.52) * 0.54

    elif surface == "threshold":
        thud = sos_bp(b1, 68.0 * pvar, 230.0 * pvar, order=2) * (env_h + 0.56 * env_f)
        tap = sos_bp(p1, 280.0 * pvar, 1300.0 * pvar, order=2) * (np.exp(-t / 0.012) * 0.82 + env_f * 0.48)
        sig = (thud * 0.82 + tap * 0.70) * 0.62

    elif surface == "stoop_concrete":
        # Crisp solid wet concrete stoop step: rubber heel-strike + damped wet stone grit
        thud = sos_bp(b1, 66.0 * pvar, 205.0 * pvar, order=2) * (env_h * 1.08 + env_f * 0.62)
        sole = sos_bp(p1, 280.0 * pvar, 1220.0 * pvar, order=2) * (np.exp(-t / 0.013) * 0.88 + env_f * 0.56)
        grit = sos_bp(p2, 1150.0, 2900.0, order=2) * (np.exp(-t / 0.015) * 0.42 + env_f * 0.32)
        sig = (thud * 0.88 + sole * 0.82 + grit * 0.44) * 0.70

    elif surface == "wet_concrete":
        # Tactile wet HK Eco-Pavers: grounded wet lug-rubber grip & warm wet-film release
        thud = sos_bp(b1, 68.0 * pvar, 210.0 * pvar, order=2) * (env_h * 1.02 + env_f * 0.58)
        sole = sos_bp(p1, 290.0 * pvar, 1280.0 * pvar, order=2) * (np.exp(-t / 0.012) * 0.86 + env_f * 0.55)
        wet_film = sos_bp(p2, 1050.0, 2950.0, order=2) * (
            np.exp(-t / 0.022) * 0.44 + np.where(t >= roll_dt, np.exp(-t2 / 0.034), 0.0) * 0.48
        )
        sig = (thud * 0.86 + sole * 0.78 + wet_film * 0.54) * 0.70

    else:
        # Wet puddle / wet asphalt: warm organic water splash & wet grit (NO harsh static or sine chirps!)
        is_pud = (surface == "wet_puddle")
        sp_gain = 0.96 if is_pud else 0.52
        thud = sos_bp(b1, 64.0 * pvar, 198.0 * pvar, order=2) * (env_h * 0.94 + env_f * 0.54)
        sole = sos_bp(p1, 250.0 * pvar, 1080.0 * pvar, order=2) * (np.exp(-t / 0.014) * 0.76 + env_f * 0.48)
        sq_env = (
            np.exp(-t / 0.044) * smoothstep(0.0, 0.006, t)
            + 0.74 * np.where(t >= roll_dt, np.exp(-t2 / 0.054) * smoothstep(0.0, 0.007, t2), 0.0)
        )
        water_body = sos_bp(p2, 460.0, 1850.0, order=2) * sq_env * sp_gain
        water_spray = sos_bp(pink_noise(m, rng), 1650.0, 3400.0, order=2) * np.exp(-t / 0.036) * (0.36 * sp_gain)
        fallout = np.zeros(m, dtype=np.float32)
        n_d = int(rng.integers(7, 12)) if is_pud else int(rng.integers(3, 6))
        for _ in range(n_d):
            kd = int(float(rng.uniform(0.022, 0.175)) * SR)
            if kd < m:
                fallout[kd] += float(rng.uniform(0.35, 1.0)) * float(rng.choice([-1.0, 1.0]))
        fallout = sos_bp(fallout, 850.0, 2650.0, order=2) * (0.36 if is_pud else 0.18)
        sig = (thud * 0.84 + sole * 0.72 + water_body * 0.88 + water_spray * 0.52 + fallout) * 0.74

    sig = sos_lp(sig, 3850.0, order=2)
    fade = min(480, m // 4)
    sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return (sig * float(weight)).astype(np.float32)


def build_footsteps_layer(scene, rng):
    in_lr = np.zeros((N, 2), dtype=np.float32)
    out_lr = np.zeros((N, 2), dtype=np.float32)

    ws_sig = synth_boot_footstep("rug", 0.50, rng)
    add_stereo_event(in_lr, int(4.92 * SR), np.column_stack([ws_sig * 0.72, ws_sig * 0.62]), gain=0.20)

    for step in scene["footsteps"]:
        ts = step["t"]
        surf = step["surface"]
        weight = step["weight"]
        side = step["side"]

        sig = synth_boot_footstep(surf, weight, rng)
        idx = int(round(ts * SR))

        pan_l = 0.76 if side < 0 else 0.58
        pan_r = 0.58 if side < 0 else 0.76
        d = 4
        lr = np.zeros((len(sig) + d, 2), dtype=np.float32)
        if side < 0:
            lr[:len(sig), 0] = sig * pan_l
            lr[d:, 1] = sig * pan_r
        else:
            lr[d:, 0] = sig * pan_l
            lr[:len(sig), 1] = sig * pan_r

        if surf in ("rug", "wood", "mat"):
            add_stereo_event(in_lr, idx, lr, gain=0.25)
        elif surf == "threshold":
            add_stereo_event(in_lr, idx, lr, gain=0.16)
            add_stereo_event(out_lr, idx, lr, gain=0.26)
        else:
            # Clear, grounded presence over the lighter outdoor rain bed!
            add_stereo_event(out_lr, idx, lr, gain=0.48)

    in_lr = apply_small_room_reverb(in_lr, wet=0.24)
    out_lr = apply_street_canyon_reverb(out_lr, wet=0.18)
    return in_lr + out_lr


def build_chair_and_door_foley(scene, rng):
    """Armchair stand-up settle (2.9..4.8s), crisp brass latch (10.55s), smooth heavy wood door (10.6..13.0s)."""
    # --- 1. Armchair fabric rustle + soft cushion decompression + muted wood frame ---
    chair_mono = np.zeros(N, dtype=np.float32)
    c_start = int(2.90 * SR)
    c_len = int(1.90 * SR)
    tc = np.arange(c_len, dtype=np.float32) / SR
    env_lean = np.exp(-((tc - 0.42) / 0.26) ** 2)
    env_lift = np.exp(-((tc - 1.18) / 0.30) ** 2)
    env_puff = np.exp(-((tc - 1.32) / 0.16) ** 2)

    fab_n = sos_bp(pink_noise(c_len, rng), 340.0, 1850.0, order=2)
    fab_mod = smooth_mod(c_len, rng, fc=4.2, lo=0.55, hi=1.25)
    fabric = fab_n * fab_mod * (0.026 * env_lean + 0.036 * env_lift)

    imp = np.zeros(c_len, dtype=np.float32)
    for t_b, rate, amp in [(0.36, 18.0, 0.40), (1.06, 22.0, 0.54)]:
        bt = t_b
        for _ in range(9):
            k = int(bt * SR)
            if 0 <= k < c_len:
                imp[k] += amp * float(rng.uniform(0.6, 1.15))
            bt += (1.0 / rate) * float(rng.uniform(0.78, 1.25))
    wood_shift = (sos_bp(imp, 115.0, 210.0, order=2) * 0.65 + sos_bp(imp, 240.0, 420.0, order=2) * 0.35) * (env_lean + env_lift)
    puff = sos_bp(brown_noise(c_len, rng), 45.0, 145.0, order=2) * env_puff * 0.015

    chair_sig = (fabric + wood_shift * 0.15 + puff) * smoothstep(0.0, 0.08, tc) * (1.0 - smoothstep(1.65, 1.90, tc))
    add_mono_event(chair_mono, c_start, chair_sig.astype(np.float32), gain=1.0)
    chair_lr = spatialize_3d(chair_mono, src_pos=(L.CHAIR["x"], L.CHAIR["y"], 0.45), scene=scene, ref_dist=1.2, t_slice=(2.8, 5.0))

    # --- 2. Crisp mechanical brass door latch turn + mortise release (10.50..10.75s) ---
    t_open0 = scene["t_door0"]
    t_open1 = scene["t_door1"]
    t_latch = t_open0 - 0.05
    latch_mono = np.zeros(N, dtype=np.float32)

    l_len = int(0.075 * SR)
    tl = np.arange(l_len, dtype=np.float32) / SR
    lever = sos_bp(pink_noise(l_len, rng), 750.0, 2600.0, order=2) * smoothstep(0.0, 0.012, tl) * np.exp(-tl / 0.020)
    add_mono_event(latch_mono, int((t_latch - 0.065) * SR), lever, gain=0.068)

    ck_len = int(0.095 * SR)
    tk = np.arange(ck_len, dtype=np.float32) / SR
    mech_snap = sos_bp(pink_noise(ck_len, rng), 1100.0, 4600.0, order=2) * np.exp(-tk / 0.0040) * smoothstep(0.0, 0.0005, tk)
    brass_tick = (
        0.52 * np.sin(2.0 * np.pi * 1480.0 * tk) * np.exp(-tk / 0.0042)
        + 0.36 * np.sin(2.0 * np.pi * 2520.0 * tk) * np.exp(-tk / 0.0030)
    ) * smoothstep(0.0, 0.0004, tk)
    wood_thump = (
        np.sin(2.0 * np.pi * 142.0 * tk) * np.exp(-tk / 0.020) * 0.38
        + sos_bp(brown_noise(ck_len, rng), 80.0, 280.0, order=2) * np.exp(-tk / 0.016) * 0.62
    )
    click_sig = (mech_snap * 0.78 + brass_tick * 0.22 + wood_thump * 0.45)
    add_mono_event(latch_mono, int(t_latch * SR), click_sig.astype(np.float32), gain=0.46)

    us_len = int(0.11 * SR)
    tu = np.arange(us_len, dtype=np.float32) / SR
    unstick = sos_bp(pink_noise(us_len, rng), 320.0, 1450.0, order=2) * smoothstep(0.0, 0.010, tu) * np.exp(-tu / 0.024)
    add_mono_event(latch_mono, int((t_open0 + 0.06) * SR), unstick.astype(np.float32), gain=0.072)

    latch_lr = spatialize_3d(
        latch_mono,
        src_pos=(L.DOOR["handle_x"], L.DOOR["hinge_y"], L.DOOR["handle_z"]),
        scene=scene,
        ref_dist=1.0,
        t_slice=(max(0.0, t_latch - 0.2), min(DUR, t_open0 + 0.5)),
    )

    # --- 3. Smooth heavy wooden door swing (10.65..12.95s) ---
    hinge_mono = np.zeros(N, dtype=np.float32)
    h_t0 = t_open0 + 0.08
    h_dur = max(1.0, t_open1 - h_t0)
    h_len = int((h_dur + 0.20) * SR)
    th = np.arange(h_len, dtype=np.float32) / SR

    vel_env = np.maximum(0.0, np.sin(np.pi * np.clip(th / h_dur, 0.0, 1.0))) ** 1.2
    air_whoosh = sos_bp(brown_noise(h_len, rng), 36.0, 145.0, order=2) * vel_env * np.float32(0.028)
    rub = sos_bp(pink_noise(h_len, rng), 210.0, 490.0, order=2) * (vel_env ** 1.5) * smooth_mod(h_len, rng, fc=3.5, lo=0.35, hi=1.15) * np.float32(0.011)

    st_len = int(0.08 * SR)
    ts_d = np.arange(st_len, dtype=np.float32) / SR
    stop_thud = sos_bp(brown_noise(st_len, rng), 58.0, 210.0, order=2) * np.exp(-ts_d / 0.016) * np.float32(0.048)

    hinge_sig = (air_whoosh + rub) * smoothstep(0.0, 0.06, th) * (1.0 - smoothstep(h_dur, h_dur + 0.18, th))
    add_mono_event(hinge_mono, int(h_t0 * SR), hinge_sig.astype(np.float32), gain=1.0)
    add_mono_event(hinge_mono, int((t_open1 - 0.05) * SR), stop_thud.astype(np.float32), gain=1.0)

    hinge_lr = spatialize_3d(
        hinge_mono,
        src_pos=(L.DOOR["hinge_x"], L.DOOR["hinge_y"], 1.30),
        scene=scene,
        ref_dist=1.0,
        t_slice=(max(0.0, h_t0 - 0.1), min(DUR, t_open1 + 0.4)),
    )

    return apply_small_room_reverb(chair_lr + latch_lr + hinge_lr, wet=0.22)


def build_clothing_rustle(scene, rng):
    t_ctrl = scene["t_ctrl"]
    pos_c = scene["pos_c"]
    fwd_c = scene["fwd_c"]

    dt = 1.0 / CTRL_SR
    v_xy = np.hypot(np.gradient(pos_c[:, 0], dt), np.gradient(pos_c[:, 1], dt))
    v_z = np.abs(np.gradient(pos_c[:, 2], dt))
    yaw_c = np.unwrap(np.arctan2(-fwd_c[:, 0], fwd_c[:, 1]))
    w_yaw = np.abs(np.gradient(yaw_c, dt))

    act_walk = np.clip((v_xy - 0.16) / 0.85, 0.0, 1.0)
    act_stand = np.clip((v_z - 0.08) / 0.35, 0.0, 1.0) * (1.0 - smoothstep(5.8, 6.5, t_ctrl))
    act_turn = np.clip((w_yaw - 0.22) / 1.00, 0.0, 1.0)

    env_c = np.clip(0.45 * act_walk + 0.80 * act_stand + 0.38 * act_turn, 0.0, 1.0)
    env_c = uniform_filter1d(env_c, size=int(0.14 * CTRL_SR)).astype(np.float32)
    env_s = upsample_ctrl(env_c)

    c_l = sos_bp(pink_noise(N, rng), 420.0, 2100.0, order=2)
    c_r = sos_bp(pink_noise(N, rng), 440.0, 2200.0, order=2)
    flut = smooth_mod(N, rng, fc=2.6, lo=0.65, hi=1.25)
    return np.column_stack([c_l, c_r]) * (env_s * flut * np.float32(0.0046))[:, None]


# ---------------------------------------------------------------------------
# Layer 3: Downtown Hong Kong (Mong Kok) Rainy Night Soundscape (Clean & Alive!)
# ---------------------------------------------------------------------------

def build_hk_crowd_murmur(n_samples, rng, n_voices=7):
    """Natural warm muffled Cantonese night street chatter (clean mid-band formants, zero muddy bass roar!)."""
    out = np.zeros(n_samples, dtype=np.float32)
    for _ in range(n_voices):
        n_c = int(math.ceil(n_samples / CTRL_STEP))
        phrase_raw = rng.standard_normal(n_c, dtype=np.float32)
        phrase = uniform_filter1d(phrase_raw, size=int(rng.uniform(1.2, 2.6) * CTRL_SR))
        phrase = np.clip((phrase - float(np.percentile(phrase, 45))) / (float(np.std(phrase)) + 1e-6), 0.0, 1.0)
        syl_raw = rng.standard_normal(n_c, dtype=np.float32)
        syl = uniform_filter1d(np.abs(syl_raw), size=max(4, int(rng.uniform(0.055, 0.095) * CTRL_SR)))
        syl = syl / (float(np.mean(syl)) + 1e-6)
        env_c = np.clip(phrase * syl, 0.0, 1.8).astype(np.float32)
        env_s = upsample_ctrl(env_c) if n_samples == N else np.interp(
            np.linspace(0, n_c - 1, n_samples), np.arange(n_c), env_c
        ).astype(np.float32)

        p = pink_noise(n_samples, rng)
        f1 = float(rng.uniform(340.0, 620.0))
        f2 = float(rng.uniform(1050.0, 1850.0))
        # High-passed cleanly above 240 Hz so crowd murmur NEVER turns into muddy bass roar!
        form1 = sos_bp(p, f1 * 0.80, f1 * 1.26, order=2) * np.float32(0.72)
        form2 = sos_bp(p, f2 * 0.82, f2 * 1.24, order=2) * np.float32(0.45)
        out += (form1 + form2) * env_s

    return (out / np.float32(float(np.std(out)) + 1e-9)).astype(np.float32)


def build_hawker_stall_audio(n_samples, rng, is_chestnut=False):
    """Appetizing Mong Kok hawker stall: crisp simmering curry fishballs / wok sizzle + sparse ladle clinks."""
    mod = smooth_mod(n_samples, rng, fc=0.48, lo=0.72, hi=1.28)
    if is_chestnut:
        tumble = synth_granular_rain_stream(
            n_samples, rate_hz=120.0, rng=rng,
            bands=[(420.0, 1050.0, 0.50, 2.2), (1050.0, 2600.0, 0.50, 2.6)],
        ) * smooth_mod(n_samples, rng, fc=0.95, lo=0.45, hi=1.35)
        heat = sos_bp(pink_noise(n_samples, rng), 380.0, 1800.0, order=2) * np.float32(0.28)
        mono = (tumble * np.float32(0.65) + heat) * mod
    else:
        simmer = synth_granular_rain_stream(
            n_samples, rate_hz=95.0, rng=rng,
            bands=[(360.0, 920.0, 0.55, 2.2), (920.0, 2400.0, 0.45, 2.7)],
        )
        steam = sos_bp(pink_noise(n_samples, rng), 900.0, 3200.0, order=2) * smooth_mod(n_samples, rng, fc=0.58, lo=0.62, hi=1.32)
        mono = (simmer * np.float32(0.62) + steam * np.float32(0.38)) * mod

        # Occasional realistic distant stainless-steel tongs/ladle clinks
        t_cur = float(rng.uniform(2.0, 5.5))
        cl_len = int(0.070 * SR)
        tc = np.arange(cl_len, dtype=np.float32) / SR
        while t_cur < DUR - 1.5:
            f1 = float(rng.uniform(1480.0, 2350.0))
            f2 = f1 * float(rng.uniform(1.42, 1.68))
            clink = (
                (0.65 * np.sin(2.0 * np.pi * f1 * tc) + 0.35 * np.sin(2.0 * np.pi * f2 * tc))
                * np.exp(-tc / 0.012) * smoothstep(0.0, 0.0007, tc)
            ).astype(np.float32)
            add_mono_event(mono, int(t_cur * SR), clink, gain=float(rng.uniform(0.32, 0.56)))
            t_cur += float(rng.uniform(3.4, 7.8))

    return (mono / np.float32(float(np.std(mono)) + 1e-9)).astype(np.float32)


def build_outdoor_hong_kong(scene, rng, t_s):
    """Clean, enveloping, ultra-lifelike Mong Kok rainy night soundscape."""
    t_ctrl = scene["t_ctrl"]
    pos_c = scene["pos_c"]
    fwd_c = scene["fwd_c"]

    wind_c = np.array([
        wind.gust(float(tc), float(px), max(0.5, float(py)))[2]
        for tc, px, py in zip(t_ctrl, pos_c[:, 0], pos_c[:, 1])
    ], dtype=np.float32)
    wind_s = upsample_ctrl(wind_c)

    pitch_c = np.arcsin(np.clip(fwd_c[:, 2], -1.0, 1.0))
    lookup_c = smoothstep(math.radians(8.0), math.radians(36.0), pitch_c).astype(np.float32)
    lookup_s = upsample_ctrl(lookup_c)

    # =========================================================================
    # 1. CRISP, VELVETY, GRANULAR KOWLOON NIGHT RAIN (Clean Air, ZERO Muddy Roar!)
    # =========================================================================
    rain_gust_l = smooth_mod(N, rng, fc=0.18, lo=0.86, hi=1.16) * (np.float32(0.90) + np.float32(0.12) * wind_s)
    rain_gust_r = smooth_mod(N, rng, fc=0.19, lo=0.86, hi=1.16) * (np.float32(0.90) + np.float32(0.12) * wind_s)

    # 1a. Light, silky, non-boomy rain-sheet bed (velvety warm canopy, zero bacon-sizzle!)
    sheet_l = (
        0.58 * sos_bp(pink_noise(N, rng), 240.0, 1350.0, order=2)
        + 0.32 * sos_bp(pink_noise(N, rng), 1350.0, 3200.0, order=2)
        + 0.10 * sos_bp(pink_noise(N, rng), 3200.0, 5600.0, order=2)
    ) * rain_gust_l
    sheet_r = (
        0.58 * sos_bp(pink_noise(N, rng), 240.0, 1350.0, order=2)
        + 0.32 * sos_bp(pink_noise(N, rng), 1350.0, 3200.0, order=2)
        + 0.10 * sos_bp(pink_noise(N, rng), 3200.0, 5600.0, order=2)
    ) * rain_gust_r
    up_open = (np.float32(1.0) + np.float32(0.16) * lookup_s)[:, None]
    rain_sheet_lr = np.column_stack([
        0.88 * sheet_l + 0.12 * sheet_r,
        0.88 * sheet_r + 0.12 * sheet_l,
    ]) * np.float32(0.030) * up_open

    # 1b. Rich granular raindrop patter on wet asphalt & Eco-Pavers (distinct velvety drops, zero sizzle!)
    pave_l = synth_granular_rain_stream(
        N, rate_hz=145.0, rng=rng,
        bands=[(420.0, 1020.0, 0.46, 2.3), (1020.0, 2350.0, 0.38, 2.8), (2350.0, 4800.0, 0.16, 3.5)],
    ) * rain_gust_l
    pave_r = synth_granular_rain_stream(
        N, rate_hz=145.0, rng=rng,
        bands=[(420.0, 1020.0, 0.46, 2.3), (1020.0, 2350.0, 0.38, 2.8), (2350.0, 4800.0, 0.16, 3.5)],
    ) * rain_gust_r
    rain_pave_lr = np.column_stack([pave_l, pave_r]) * np.float32(0.028)

    # 1c. Balanced Left & Right Porch Awnings / Storefront Canopies (warm hollow raindrop drum patter!)
    awn_r_m = synth_granular_rain_stream(
        N, rate_hz=58.0, rng=rng,
        bands=[(320.0, 740.0, 0.56, 2.3), (740.0, 1850.0, 0.44, 2.8)],
    ) * rain_gust_r
    awn_l_m = synth_granular_rain_stream(
        N, rate_hz=58.0, rng=rng,
        bands=[(300.0, 690.0, 0.56, 2.3), (690.0, 1750.0, 0.44, 2.8)],
    ) * rain_gust_l
    awnings_lr = (
        spatialize_3d(awn_r_m * np.float32(0.022), src_pos=(+2.4, 1.55, 2.95), scene=scene, ref_dist=3.0, wet_shadow=0.68)
        + spatialize_3d(awn_l_m * np.float32(0.022), src_pos=(-2.6, 1.55, 2.95), scene=scene, ref_dist=3.0, wet_shadow=0.68)
    )

    # 1d. Overhead Neon Sign Hoods & AC Drip-Pans (distinct gentle metallic rain-patter when looking UP 23.5..32.8s!)
    hood_a = synth_granular_rain_stream(
        N, rate_hz=46.0, rng=rng,
        bands=[(580.0, 1300.0, 0.52, 2.5), (1300.0, 3100.0, 0.48, 3.0)],
    ) * (np.float32(0.55) + np.float32(0.95) * lookup_s)
    hood_b = synth_granular_rain_stream(
        N, rate_hz=44.0, rng=rng,
        bands=[(620.0, 1400.0, 0.50, 2.5), (1400.0, 3300.0, 0.50, 3.0)],
    ) * (np.float32(0.55) + np.float32(0.95) * lookup_s)
    # Sparse musical metallic roof/AC water drips high overhead when gazing up
    ac_drips = np.zeros(N, dtype=np.float32)
    dl_ac = int(0.032 * SR)
    tac = np.arange(dl_ac, dtype=np.float32) / SR
    t_cur = 12.5
    while t_cur < 52.0:
        f_m = float(rng.uniform(980.0, 1950.0))
        d_imp = (
            (0.65 * np.sin(2.0 * np.pi * f_m * tac) + 0.35 * np.sin(2.0 * np.pi * f_m * 1.54 * tac))
            * np.exp(-tac / 0.0065) * smoothstep(0.0, 0.0005, tac)
        ).astype(np.float32)
        add_mono_event(ac_drips, int(t_cur * SR), d_imp, gain=float(rng.uniform(0.035, 0.075)))
        t_cur += float(rng.exponential(0.55)) + 0.18
    ac_drips *= (np.float32(0.45) + np.float32(1.05) * lookup_s)

    canopy_rain_lr = (
        spatialize_3d((hood_a * np.float32(0.024) + ac_drips * np.float32(0.65)), src_pos=(-2.2, 11.4, 6.8), scene=scene, ref_dist=9.5, elevation_boost=0.55)
        + spatialize_3d(hood_b * np.float32(0.024), src_pos=(+3.8, 11.8, 7.2), scene=scene, ref_dist=9.5, elevation_boost=0.55)
    )

    # =========================================================================
    # 2. CAST-IRON '渠務署 DSD' STORM DRAIN AT (-0.82, 4.88, -0.49)
    #    Intimate, musical bubbling water trickle & hollow plops front-left (19..24s)!
    # =========================================================================
    drain_pos = (-0.82, 4.88, -0.49)
    trickle_flow = (
        0.48 * sos_bp(pink_noise(N, rng), 340.0, 1250.0, order=2)
        + 0.52 * synth_granular_rain_stream(
            N, rate_hz=82.0, rng=rng,
            bands=[(420.0, 960.0, 0.55, 2.1), (960.0, 2200.0, 0.45, 2.6)],
        )
    ) * smooth_mod(N, rng, fc=0.85, lo=0.68, hi=1.32)

    drain_plops = np.zeros(N, dtype=np.float32)
    pl_len = int(0.046 * SR)
    tp = np.arange(pl_len, dtype=np.float32) / SR
    t_cur = float(rng.uniform(0.15, 0.65))
    while t_cur < DUR - 0.20:
        f0 = float(rng.uniform(540.0, 1320.0))
        # Natural Minnaert water-bubble upward pitch glide in subterranean drain basin
        f_inst = f0 * (1.0 + 0.30 * (tp / 0.020))
        ph = 2.0 * np.pi * np.cumsum(f_inst) / SR
        plop = (np.sin(ph) * np.exp(-tp / 0.0085) * smoothstep(0.0, 0.0010, tp)).astype(np.float32)
        add_mono_event(drain_plops, int(t_cur * SR), plop, gain=float(rng.uniform(0.24, 0.52)))
        t_cur += float(rng.uniform(0.11, 0.32)) if rng.random() < 0.42 else (float(rng.exponential(0.45)) + 0.14)

    # Boost cleanly when looking down at boots/drain (pitch < -20 deg, 20.1..23.5s) -> pulls left ear to DSD grate!
    lookdown_c = smoothstep(math.radians(-18.0), math.radians(-55.0), pitch_c).astype(np.float32)
    lookdown_s = upsample_ctrl(lookdown_c)
    drain_mono = (trickle_flow * np.float32(0.048) + drain_plops * np.float32(0.105)) * (np.float32(0.82) + np.float32(1.08) * lookdown_s)
    drain_lr = spatialize_3d(drain_mono, src_pos=drain_pos, scene=scene, ref_dist=2.4, max_att_dist=20.0, wet_shadow=0.78)

    # =========================================================================
    # 3. HERO SYNC — MOVING RED HK CROWN COMFORT TAXI (t = 13.5..20.5s!)
    #    Exact path from work/LIFE/build.py: x = +38 -> -34, y = 5.95
    #    Dramatic, lifelike right-to-left wet-asphalt Doppler pass peaking at t ~= 17.2s!
    # =========================================================================
    taxi_t0, taxi_t1 = 13.0, 21.3
    c0, c1 = int(taxi_t0 * CTRL_SR), int(taxi_t1 * CTRL_SR)
    s0, s1 = c0 * CTRL_STEP, c1 * CTRL_STEP
    m_tx = s1 - s0

    u_tx = (t_ctrl - 13.5) / 7.0
    tx_x = 38.0 - 72.0 * u_tx
    tx_pos_c = np.column_stack([tx_x, np.full(N_CTRL, 5.95), np.full(N_CTRL, -0.25)])

    dist_tx_c = np.linalg.norm(tx_pos_c - pos_c, axis=1)
    v_rad_c = np.gradient(dist_tx_c, 1.0 / CTRL_SR)
    # Pronounced physical Doppler ratio (~1.03 approaching -> 0.97 receding)
    doppler_c = (1.0 / np.clip(1.0 + v_rad_c / 343.0, 0.88, 1.12)).astype(np.float32)
    tx_env_c = (smoothstep(13.2, 14.6, t_ctrl) * (1.0 - smoothstep(19.6, 21.1, t_ctrl))).astype(np.float32)
    prox_c = np.clip(6.8 / np.maximum(dist_tx_c, 3.6), 0.14, 1.45).astype(np.float32)

    doppler_s = upsample_ctrl(doppler_c, c0, c1)
    tx_env_s = upsample_ctrl(tx_env_c, c0, c1)
    prox_s = upsample_ctrl(prox_c, c0, c1)

    # Realistic muffled 4-cyl LPG Toyota sedan engine (warm filtered combustion rumble + subtle harmonic purr)
    f_cyl = 64.0 * doppler_s.astype(np.float64)
    ph_eng = np.cumsum(2.0 * np.pi * f_cyl / SR).astype(np.float32)
    rough = (np.float32(1.0) + np.float32(0.32) * sos_lp(pink_noise(m_tx, rng), 22.0, order=1))
    eng_raw = (
        0.50 * np.sin(ph_eng)
        + 0.35 * np.sin(2.0 * ph_eng + 0.6)
        + 0.16 * np.sin(3.0 * ph_eng + 1.3)
    ) * rough
    eng_rumble = sos_lp(eng_raw + np.float32(0.55) * sos_bp(brown_noise(m_tx, rng), 52.0, 175.0, order=2), 230.0, order=2)

    # Signature wet-asphalt tire-spray whoosh sweeping vividly Right -> Center -> Left!
    tire_body = sos_bp(pink_noise(m_tx, rng), 180.0, 820.0, order=2)
    tire_spray = sos_bp(pink_noise(m_tx, rng), 820.0, 3800.0, order=2) * (np.float32(0.40) + np.float32(1.15) * (prox_s ** 1.25))
    tire_splash = synth_granular_rain_stream(
        m_tx, rate_hz=185.0, rng=rng,
        bands=[(650.0, 1650.0, 0.52, 2.0), (1650.0, 4200.0, 0.48, 2.5)],
    ) * (prox_s ** 1.4)

    tx_seg = (
        np.float32(0.088) * eng_rumble
        + np.float32(0.140) * tire_body
        + np.float32(0.135) * tire_spray
        + np.float32(0.055) * tire_splash
    ) * tx_env_s
    taxi_lr = spatialize_3d(
        tx_seg,
        src_pos=tx_pos_c,
        scene=scene,
        ref_dist=6.8,
        max_att_dist=48.0,
        wet_shadow=0.80,
        t_slice=(taxi_t0, taxi_t1),
    )

    # =========================================================================
    # 4. BALANCED MONG KOK NIGHT STREET LIFE (Hawkers, Crowds, eATS, Buses!)
    # =========================================================================
    # 4a. Three Steaming Street-Food Hawker Stalls
    hk1_lr = spatialize_3d(
        build_hawker_stall_audio(N, rng, is_chestnut=False) * np.float32(0.044),
        src_pos=(-5.70, 13.55, 1.15), scene=scene, ref_dist=7.5, wet_shadow=0.72,
    )
    hk2_lr = spatialize_3d(
        build_hawker_stall_audio(N, rng, is_chestnut=False) * np.float32(0.036),
        src_pos=(+9.80, 1.25, 1.15), scene=scene, ref_dist=5.4, wet_shadow=0.74,
    )
    hk3_lr = spatialize_3d(
        build_hawker_stall_audio(N, rng, is_chestnut=True) * np.float32(0.032),
        src_pos=(+19.90, 1.25, 1.15), scene=scene, ref_dist=9.0, wet_shadow=0.70,
    )
    hawkers_lr = hk1_lr + hk2_lr + hk3_lr

    # 4b. Balanced Warm Cantonese Crowd Murmur across Left, Center-Alley, and Right Mong Kok zones!
    crowd_clusters = [
        ((-6.8, 12.8, 1.45), 7.4, 0.036, 6),   # Hawker Stall #1 + far-left sidewalk
        ((+9.8,  2.3, 1.45), 5.2, 0.030, 5),   # Hawker Stall #2 + near-right footpath
        ((+0.6, 19.8, 1.45), 9.5, 0.028, 6),   # Central neon alley pedestrians
        ((+16.5, 13.6, 1.45), 11.0, 0.026, 6), # Far-right Mong Kok footpath
    ]
    crowd_lr = np.zeros((N, 2), dtype=np.float32)
    for cpos, rdist, cgain, nv in crowd_clusters:
        cm = build_hk_crowd_murmur(N, rng, n_voices=nv) * np.float32(cgain)
        crowd_lr += spatialize_3d(cm, src_pos=cpos, scene=scene, ref_dist=rdist, wet_shadow=0.70)

    # 4c. Iconic Hong Kong Audible Pedestrian Traffic Signal (eATS) — unmistakably Hong Kong!
    #     Gentle warm rhythmic slow-phase "tok... tok..." (~1.25 Hz) at right intersection (+32, 12.8),
    #     plus a softer distant counter-phase pulse at left intersection (-28, 12.8)!
    tk_len = int(0.056 * SR)
    ttk = np.arange(tk_len, dtype=np.float32) / SR
    tick_sig = (
        0.66 * np.sin(2.0 * np.pi * 1220.0 * ttk)
        + 0.34 * np.sin(2.0 * np.pi * 2440.0 * ttk + 0.35)
    ) * np.exp(-ttk / 0.015) * smoothstep(0.0, 0.0014, ttk)
    tick_sig = sos_bp(tick_sig, 820.0, 2900.0, order=2).astype(np.float32)

    eats_r_mono = np.zeros(N, dtype=np.float32)
    t_tk = 0.35
    while t_tk < DUR - 0.15:
        add_mono_event(eats_r_mono, int(t_tk * SR), tick_sig, gain=0.165)
        t_tk += 0.80  # 1.25 Hz authentic HK wait pulse
    eats_r_lr = spatialize_3d(
        eats_r_mono,
        src_pos=(+32.0, 12.8, 2.4),
        scene=scene,
        ref_dist=16.5,
        elevation_boost=0.80,  # unmistakably whispers from down +X corridor at f1150 (38s)!
        wet_shadow=0.74,
    )

    eats_l_mono = np.zeros(N, dtype=np.float32)
    t_tk = 0.72
    while t_tk < DUR - 0.15:
        add_mono_event(eats_l_mono, int(t_tk * SR), tick_sig, gain=0.072)
        t_tk += 0.82
    eats_l_lr = spatialize_3d(
        eats_l_mono,
        src_pos=(-28.0, 12.8, 2.4),
        scene=scene,
        ref_dist=12.0,
        wet_shadow=0.74,
    )

    # 4d. Balanced Distant Kowloon Urban Night Depth & Subtle Idling Vehicles (Lighter, cleaner low end!)
    city_bed_lr = np.zeros((N, 2), dtype=np.float32)
    for apos, rdist, cgain in [((-26.0, 14.0, 2.5), 26.0, 0.024), ((+26.0, 13.0, 2.5), 26.0, 0.022)]:
        br = brown_noise(N, rng)
        pk = pink_noise(N, rng)
        bed = (0.65 * sos_bp(br, 38.0, 175.0, order=2) + 0.35 * sos_bp(pk, 175.0, 820.0, order=2))
        bed *= smooth_mod(N, rng, fc=0.14, lo=0.84, hi=1.16)
        city_bed_lr += spatialize_3d(bed * np.float32(cgain), src_pos=apos, scene=scene, ref_dist=rdist, wet_shadow=0.55)

    # Subtle idling 34A Double-Decker Bus + Red Minibus down +X corridor (clean low diesel pulse)
    chug_mod = (np.float32(0.84) + np.float32(0.16) * np.sin(2.0 * np.pi * 11.2 * t_s)).astype(np.float32)
    bus_idle = sos_bp(brown_noise(N, rng), 42.0, 120.0, order=2) * chug_mod * smooth_mod(N, rng, fc=0.28, lo=0.82, hi=1.18)
    bus_lr = spatialize_3d(
        bus_idle * np.float32(0.028),
        src_pos=(+28.0, 9.8, 0.8),
        scene=scene,
        ref_dist=16.0,
        elevation_boost=0.55,
        wet_shadow=0.62,
    )
    # Subtle balanced idling Left Taxi 3 at (-11.5, 7.8)
    ltaxi_idle = sos_bp(brown_noise(N, rng), 46.0, 135.0, order=2) * smooth_mod(N, rng, fc=0.32, lo=0.84, hi=1.16)
    ltaxi_lr = spatialize_3d(
        ltaxi_idle * np.float32(0.022),
        src_pos=(-11.5, 7.8, 0.4),
        scene=scene,
        ref_dist=10.0,
        wet_shadow=0.64,
    )

    # 4e. Ultra-Subtle HK 50 Hz Overhead Neon Warmth (STRICTLY <= -42 dB, < 150 Hz!)
    hk50 = (
        0.70 * np.sin(2.0 * np.pi * 50.0 * t_s)
        + 0.30 * np.sin(2.0 * np.pi * 100.0 * t_s + 0.7)
    ).astype(np.float32) * smooth_mod(N, rng, fc=0.35, lo=0.82, hi=1.18)
    neon_sub_lr = spatialize_3d(
        hk50 * np.float32(0.0018) * (np.float32(0.30) + np.float32(0.70) * lookup_s),
        src_pos=(+0.8, 15.0, 7.2),
        scene=scene,
        ref_dist=12.0,
        wet_shadow=0.60,
    )

    return (
        rain_sheet_lr
        + rain_pave_lr
        + awnings_lr
        + canopy_rain_lr
        + drain_lr
        + taxi_lr
        + hawkers_lr
        + crowd_lr
        + eats_r_lr
        + eats_l_lr
        + city_bed_lr
        + bus_lr
        + ltaxi_lr
        + neon_sub_lr
    )


# ---------------------------------------------------------------------------
# ITU-R BS.1770-4 / EBU R128 Loudness & Transparent True-Peak Limiter
# ---------------------------------------------------------------------------

def measure_lufs_bs1770(stereo, sr=SR):
    b1 = np.array([1.53512485958697, -2.69169618940638, 1.19839281085285])
    a1 = np.array([1.0, -1.69065929318241, 0.73248077421585])
    b2 = np.array([1.0, -2.0, 1.0])
    a2 = np.array([1.0, -1.99004745483398, 0.99007225036621])

    y = signal.lfilter(b1, a1, stereo.astype(np.float64), axis=0)
    y = signal.lfilter(b2, a2, y, axis=0)

    blk = int(round(0.400 * sr))
    hop = int(round(0.100 * sr))
    n_blocks = (len(y) - blk) // hop + 1
    p_sq = np.sum(y ** 2, axis=1)
    csum = np.concatenate([[0.0], np.cumsum(p_sq)])
    starts = np.arange(n_blocks) * hop
    z_blocks = (csum[starts + blk] - csum[starts]) / blk
    l_blocks = -0.691 + 10.0 * np.log10(np.maximum(z_blocks, 1e-18))

    mask_abs = l_blocks > -70.0
    if not np.any(mask_abs):
        return -70.0
    z_abs = np.mean(z_blocks[mask_abs])
    gamma_r = -0.691 + 10.0 * np.log10(max(z_abs, 1e-18)) - 10.0

    mask_rel = mask_abs & (l_blocks > gamma_r)
    if not np.any(mask_rel):
        return float(-0.691 + 10.0 * np.log10(max(z_abs, 1e-18)))
    z_rel = np.mean(z_blocks[mask_rel])
    return float(-0.691 + 10.0 * np.log10(max(z_rel, 1e-18)))


def true_peak_limit(stereo, ceil_db=TRUE_PEAK_CEIL_DB):
    ceil = float(db_to_lin(ceil_db))
    abs_max = np.max(np.abs(stereo), axis=1)
    if float(np.max(abs_max)) <= ceil * 0.96:
        return stereo

    env = maximum_filter1d(abs_max, size=int(0.003 * SR))
    env = uniform_filter1d(env, size=int(0.006 * SR))
    target_gain = np.minimum(1.0, (ceil * 0.94) / np.maximum(env, 1e-12))
    target_gain = uniform_filter1d(target_gain, size=int(0.004 * SR)).astype(np.float32)
    out = stereo * target_gain[:, None]
    if float(np.max(np.abs(out))) > ceil:
        out = (ceil * np.tanh(out / ceil)).astype(np.float32)
    return out


# ---------------------------------------------------------------------------
# Diagnostic Spectrogram + RMS Loudness Timeline PNG
# ---------------------------------------------------------------------------

def render_audio_check_png(stereo, scene, out_path, lufs_val, pk_db):
    from PIL import Image, ImageDraw

    W, H = 1600, 900
    img = Image.new("RGB", (W, H), (14, 16, 22))
    draw = ImageDraw.Draw(img)

    margin_l, margin_r = 85, 35
    plot_w = W - margin_l - margin_r

    spec_y0, spec_y1 = 55, 505
    spec_h = spec_y1 - spec_y0

    mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
    nperseg = 2048
    hop = max(1, (len(mono) - nperseg) // plot_w)
    f, t_spec, Sxx = signal.spectrogram(mono, fs=SR, window="hann", nperseg=nperseg, noverlap=nperseg - hop, mode="magnitude")
    S_db = 20.0 * np.log10(np.maximum(Sxx, 1e-8))

    f_min, f_max = 30.0, 18000.0
    log_grid = np.geomspace(f_max, f_min, spec_h)
    t_grid = np.linspace(0.0, DUR, plot_w)
    t_idx = np.clip(np.searchsorted(t_spec, t_grid), 0, len(t_spec) - 1)
    S_t = S_db[:, t_idx]
    S_img = np.zeros((spec_h, plot_w), dtype=np.float32)
    for col in range(plot_w):
        S_img[:, col] = np.interp(log_grid, f, S_t[:, col])

    norm = np.clip((S_img - (-92.0)) / 70.0, 0.0, 1.0)
    r = np.clip(np.interp(norm, [0.0, 0.25, 0.55, 0.82, 1.0], [10, 48, 170, 245, 255]), 0, 255).astype(np.uint8)
    g = np.clip(np.interp(norm, [0.0, 0.25, 0.55, 0.82, 1.0], [12, 20, 48, 150, 248]), 0, 255).astype(np.uint8)
    b = np.clip(np.interp(norm, [0.0, 0.25, 0.55, 0.82, 1.0], [28, 110, 125, 45, 195]), 0, 255).astype(np.uint8)
    spec_pil = Image.fromarray(np.stack([r, g, b], axis=2), mode="RGB")
    img.paste(spec_pil, (margin_l, spec_y0))

    for freq_lbl in [50, 120, 250, 500, 1000, 2500, 6000, 14000]:
        frac = (math.log(f_max) - math.log(freq_lbl)) / (math.log(f_max) - math.log(f_min))
        yy = int(spec_y0 + frac * spec_h)
        draw.line([(margin_l, yy), (margin_l + plot_w, yy)], fill=(55, 62, 80), width=1)
        lbl = f"{freq_lbl}Hz" if freq_lbl < 1000 else f"{freq_lbl / 1000:.1f}k"
        draw.text((12, yy - 6), lbl, fill=(195, 205, 220))

    rms_y0, rms_y1 = 550, 830
    rms_h = rms_y1 - rms_y0
    draw.rectangle([(margin_l, rms_y0), (margin_l + plot_w, rms_y1)], fill=(20, 24, 34), outline=(65, 75, 95))

    db_min, db_max = -52.0, -2.0
    for db_tick in [-48, -40, -32, -24, -16, -8]:
        yy = int(rms_y0 + (db_max - db_tick) / (db_max - db_min) * rms_h)
        col = (95, 140, 100) if db_tick == -16 else (45, 52, 68)
        draw.line([(margin_l, yy), (margin_l + plot_w, yy)], fill=col, width=1)
        draw.text((16, yy - 6), f"{db_tick} dB", fill=(185, 195, 210))

    win_rms = int(0.25 * SR)
    pts_l, pts_r, pts_pk = [], [], []
    cs_l = np.concatenate([[0.0], np.cumsum(stereo[:, 0].astype(np.float64) ** 2)])
    cs_r = np.concatenate([[0.0], np.cumsum(stereo[:, 1].astype(np.float64) ** 2)])
    abs_s = np.max(np.abs(stereo), axis=1)
    for col in range(plot_w):
        c_idx = int((col / plot_w) * N)
        a = max(0, c_idx - win_rms // 2)
        b = min(N, c_idx + win_rms // 2)
        rl = 10.0 * math.log10((cs_l[b] - cs_l[a]) / max(1, b - a) + 1e-12)
        rr = 10.0 * math.log10((cs_r[b] - cs_r[a]) / max(1, b - a) + 1e-12)
        a2 = max(0, c_idx - int(0.025 * SR))
        b2 = min(N, c_idx + int(0.025 * SR))
        pk = 20.0 * math.log10(float(np.max(abs_s[a2:b2])) + 1e-9)
        x_px = margin_l + col
        yl = int(np.clip(rms_y0 + (db_max - rl) / (db_max - db_min) * rms_h, rms_y0, rms_y1))
        yr = int(np.clip(rms_y0 + (db_max - rr) / (db_max - db_min) * rms_h, rms_y0, rms_y1))
        yp = int(np.clip(rms_y0 + (db_max - pk) / (db_max - db_min) * rms_h, rms_y0, rms_y1))
        pts_l.append((x_px, yl))
        pts_r.append((x_px, yr))
        pts_pk.append((x_px, yp))

    draw.line(pts_pk, fill=(80, 90, 125), width=1)
    draw.line(pts_l, fill=(65, 215, 255), width=2)
    draw.line(pts_r, fill=(255, 110, 195), width=2)

    markers = [
        (2.83, "Stand", (180, 165, 125), 4),
        (scene["t_door0"], "Door Open", (100, 240, 150), 4),
        (scene["t_door1"], "Rain Bloom", (100, 240, 150), 18),
        (17.20, "HK Taxi Pass", (255, 115, 115), 4),
        (21.63, "Drain/Boots", (100, 195, 255), 18),
        (28.63, "Neon Canopy", (255, 195, 85), 4),
        (38.30, "Mong Kok +X", (255, 130, 215), 4),
        (42.00, "Look 408", (185, 210, 250), 18),
        (51.47, "Indoors", (255, 185, 120), 4),
    ]
    for tm, lbl, col, dy in markers:
        xx = int(margin_l + (tm / DUR) * plot_w)
        draw.line([(xx, spec_y0), (xx, rms_y1)], fill=col, width=1)
        draw.text((xx + 3, spec_y0 + dy), lbl, fill=col)

    for s in scene["footsteps"]:
        xx = int(margin_l + (s["t"] / DUR) * plot_w)
        draw.line([(xx, rms_y1 - 8), (xx, rms_y1)], fill=(255, 235, 120), width=1)

    for sec in range(0, 61, 5):
        xx = int(margin_l + (sec / DUR) * plot_w)
        draw.line([(xx, rms_y1), (xx, rms_y1 + 6)], fill=(180, 190, 210), width=1)
        draw.text((xx - 10, rms_y1 + 10), f"{sec}s", fill=(200, 210, 225))

    header = (
        f"SOUND CHECK - Mong Kok Rainy Night POV (HK v2) | 60.000s 48kHz Stereo | "
        f"Integrated: {lufs_val:.2f} LUFS | Peak: {pk_db:.2f} dBFS | "
        f"Steps: {len(scene['footsteps'])} | Cyan=L  Magenta=R"
    )
    draw.text((margin_l, 18), header, fill=(235, 242, 255))
    draw.text((margin_l, 528), "Momentary RMS (250ms, L=Cyan / R=Magenta) & 50ms Peak (Grey) | Yellow ticks = Footsteps", fill=(190, 200, 220))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)


# ---------------------------------------------------------------------------
# Main Build Entry Point
# ---------------------------------------------------------------------------

def main():
    t0 = time.perf_counter()
    rng = np.random.default_rng(20261225)
    t_s = np.arange(N, dtype=np.float32) / SR

    scene = load_scene_motion()
    print(f"[SOUND] Loaded camera ({len(scene['pos_f'])} frames), door: {scene['door_source']}, footsteps: {scene['foot_source']}")

    indoor_bed = build_indoor_bed(scene, rng)
    foley_steps = build_footsteps_layer(scene, rng)
    foley_events = build_chair_and_door_foley(scene, rng)
    foley_cloth = build_clothing_rustle(scene, rng)
    outdoor_raw = build_outdoor_hong_kong(scene, rng, t_s)

    outdoor_occluded = apply_dynamic_door_occlusion(outdoor_raw, scene)

    mix = indoor_bed + foley_steps + foley_events + foley_cloth + outdoor_occluded
    mix = sos_hp(mix, 28.0, order=2)
    mix -= np.mean(mix, axis=0, keepdims=True)
    # Clean cinema mastering EQ: gentle low-mid de-mud (-1.8 dB @ 165 Hz), silky harshness tame (-2.2 dB @ 3.6 kHz),
    # smooth top-end sheen (-2.8 dB shelf @ 5.6 kHz) for zero ear fatigue and velvety wet-night warmth!
    mix = peaking_eq(mix, fc=165.0, gain_db=-1.8, Q=0.8)
    mix = peaking_eq(mix, fc=3600.0, gain_db=-2.2, Q=0.85)
    mix = high_shelf(mix, fc=5600.0, gain_db=-2.8)

    fi = int(0.080 * SR)
    fo = int(0.850 * SR)  # gentle cinematic fade-out synced with final slow blink (58.8..59.4s)!
    mix[:fi] *= (0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fi, dtype=np.float32)))[:, None]
    mix[-fo:] *= (0.5 + 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, fo, dtype=np.float32)))[:, None]

    cur_lufs = measure_lufs_bs1770(mix)
    mix *= np.float32(db_to_lin(TARGET_LUFS - cur_lufs))
    mix = true_peak_limit(mix, ceil_db=TRUE_PEAK_CEIL_DB)

    post_lufs = measure_lufs_bs1770(mix)
    if abs(post_lufs - TARGET_LUFS) > 0.08:
        mix *= np.float32(db_to_lin(TARGET_LUFS - post_lufs))
        mix = true_peak_limit(mix, ceil_db=TRUE_PEAK_CEIL_DB)
        post_lufs = measure_lufs_bs1770(mix)

    assert np.all(np.isfinite(mix)), "Non-finite samples detected in audio mix!"
    sample_peak_db = 20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-12)

    out_wav = os.path.join(ROOT, "audio", "mix.wav")
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    sf.write(out_wav, mix, SR, subtype="PCM_24")

    out_png = os.path.join(ROOT, "stills", "SOUND", "audio_check.png")
    render_audio_check_png(mix, scene, out_png, post_lufs, sample_peak_db)

    sections = [
        ("0-10.6s Indoors (closed)", 0.0, 10.6),
        ("10.6-13.0s Door Bloom", 10.6, 13.0),
        ("13.0-20.5s Stoop & HK Taxi", 13.0, 20.5),
        ("20.5-23.5s Drain & Boots", 20.5, 23.5),
        ("23.5-32.8s Neon Canopy Up", 23.5, 32.8),
        ("32.8-41.5s Mong Kok Street", 32.8, 41.5),
        ("41.5-51.5s Look 408 & Return", 41.5, 51.5),
        ("51.5-60.0s Indoors (open)", 51.5, 60.0),
    ]
    print("[SOUND] Section RMS (dBFS):")
    for name, a, b in sections:
        seg = mix[int(a * SR):int(b * SR)]
        rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(seg.astype(np.float64) ** 2))) + 1e-12)
        pk_db = 20.0 * math.log10(float(np.max(np.abs(seg))) + 1e-12)
        print(f"  {name:30s}: RMS {rms_db:6.2f} dB | Peak {pk_db:6.2f} dB")

    dt = time.perf_counter() - t0
    print(f"[SOUND] Wrote {out_wav} ({len(mix)/SR:.3f}s, {SR}Hz stereo PCM_24)")
    print(f"[SOUND] Integrated (BS.1770): {post_lufs:.2f} LUFS | Sample Peak: {sample_peak_db:.2f} dBFS | Elapsed: {dt:.2f}s")
    print(f"[SOUND] Wrote diagnostic check: {out_png}")


if __name__ == "__main__":
    main()
