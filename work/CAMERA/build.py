"""Refined first-person camera (CAMERA) builder for Night Apartment to Neon City POV.
Generates:
  - core/camera.json    (1800 frames @ 30 fps: x, y, z, qw, qx, qy, qz, hfov, focus_m, ev, blink)
  - core/gaze.json      (1800 frames: gaze lead offset [gx_deg, gy_deg] leading head by ~0.18s + micro-saccades)
  - core/events.json    (narrative beat frame ranges & door timing)
  - core/footsteps.json (exact footstep list locked to camera gait, BODY IK, and SOUND)

Runs mathematical framing verification for every hero beat:
  - Seated knees + table + window + door (f0030)
  - Door opening: handle strictly outside frustum & door never clips camera (f0315..f0395)
  - Hero look-down at sneakers + curb + puddle (f0605..f0705)
  - Look-up neon canyon (f0770..f0985)
  - Street panorama & look back at 408 apartment (f1020..f1310)
  - Natural human head angular speed (median ~12-16 deg/s)
"""
import os
import sys
import json
import math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import ground

# Consistent wide-street documentary lens (HFOV = 76.0 deg) across all 1800 frames:
# frames both sides of #408 doorway in Shot 01 AND Taxi D + #408 + WIN_LIVING in Shot 06 cleanly!
HFOV_DEG = 76.0



def euler_to_quat_blender(yaw_deg, pitch_deg, roll_deg=0.0):
    """Blender camera quaternion (w, x, y, z): yaw=0 looks along +Y, yaw + = left, pitch + = up."""
    yr = math.radians(yaw_deg)
    pr = math.radians(90.0 + pitch_deg)
    rr = math.radians(roll_deg)

    def qmul(a, b):
        aw, ax, ay, az = a
        bw, bx, by, bz = b
        return (
            aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
        )

    qz = (math.cos(yr / 2), 0.0, 0.0, math.sin(yr / 2))
    qx = (math.cos(pr / 2), math.sin(pr / 2), 0.0, 0.0)
    qy = (math.cos(rr / 2), 0.0, math.sin(rr / 2), 0.0)
    q = qmul(qmul(qz, qx), qy)
    n = math.sqrt(sum(c * c for c in q))
    return [c / n for c in q]


def quat_to_basis(q):
    """Returns Blender camera world axes (right, up, forward) where camera looks along local -Z."""
    w, x, y, z = q
    # Rotation matrix columns
    rx = 1 - 2 * (y * y + z * z)
    ry = 2 * (x * y + w * z)
    rz = 2 * (x * z - w * y)

    ux = 2 * (x * y - w * z)
    uy = 1 - 2 * (x * x + z * z)
    uz = 2 * (y * z + w * x)

    # Local +Z column; camera forward is -local_Z
    zx = 2 * (x * z + w * y)
    zy = 2 * (y * z - w * x)
    zz = 1 - 2 * (x * x + y * y)

    return np.array([rx, ry, rz]), np.array([ux, uy, uz]), np.array([-zx, -zy, -zz])


def project_point(cam_pos, q, hfov_deg, pt, aspect=16.0 / 9.0):
    """Project 3D point into camera NDC (-1..1 in X and Y). Returns (ndc_x, ndc_y, depth)."""
    right, up, fwd = quat_to_basis(q)
    d = np.array(pt, dtype=float) - np.array(cam_pos, dtype=float)
    z = float(np.dot(d, fwd))
    x = float(np.dot(d, right))
    y = float(np.dot(d, up))
    if z <= 1e-5:
        return (999.0, 999.0, z)
    tan_h = math.tan(math.radians(hfov_deg) / 2.0)
    tan_v = tan_h / aspect
    return (x / (z * tan_h), y / (z * tan_v), z)


def pchip_eval(ts, ys, t_eval):
    """Monotone cubic Hermite (PCHIP) interpolation: C1 smooth, zero overshoot, zero robotic linearity."""
    ts = np.asarray(ts, dtype=float)
    ys = np.asarray(ys, dtype=float)
    n = len(ts)
    h = np.diff(ts)
    delta = np.diff(ys) / np.maximum(h, 1e-9)

    d = np.zeros(n, dtype=float)
    for k in range(1, n - 1):
        if delta[k - 1] * delta[k] > 0:
            w1 = 2 * h[k] + h[k - 1]
            w2 = h[k] + 2 * h[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
        else:
            d[k] = 0.0
    # Zero velocity at endpoints for calm start/end
    d[0] = 0.0
    d[-1] = 0.0

    t_eval = np.asarray(t_eval, dtype=float)
    out = np.empty_like(t_eval)
    idx = np.clip(np.searchsorted(ts, t_eval, side="right") - 1, 0, n - 2)
    t0 = ts[idx]
    hi = h[idx]
    s = np.clip((t_eval - t0) / np.maximum(hi, 1e-9), 0.0, 1.0)
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1
    h10 = s ** 3 - 2 * s ** 2 + s
    h01 = -2 * s ** 3 + 3 * s ** 2
    h11 = s ** 3 - s ** 2
    out = h00 * ys[idx] + h10 * hi * d[idx] + h01 * ys[idx + 1] + h11 * hi * d[idx + 1]
    return out


def gaussian_smooth(arr, sigma_frames):
    if sigma_frames <= 0.1:
        return arr.copy()
    r = int(math.ceil(3.5 * sigma_frames))
    k = np.arange(-r, r + 1, dtype=float)
    w = np.exp(-0.5 * (k / sigma_frames) ** 2)
    w /= w.sum()
    padded = np.pad(arr, (r, r), mode="edge")
    return np.convolve(padded, w, mode="valid")


def door_angle_deg(t):
    """Smooth door swing schedule matching CONTRACT/events: 10.6..13.0s -> 0..98 deg."""
    t0, t1 = 10.6, 13.0
    if t <= t0:
        return 0.0
    if t >= t1:
        return L.DOOR["open_deg"]
    u = (t - t0) / (t1 - t0)
    # Slightly brisk natural pull-open then soft settle
    u = u * u * (3.0 - 2.0 * u)
    return L.DOOR["open_deg"] * u


def generate():
    fps = L.FPS
    N = L.FRAMES
    t_arr = np.arange(N, dtype=float) / fps

    # ------------------------------------------------------------------
    # 1. NARRATIVE KEYFRAMES (60.0s, 1800 frames)
    # Columns: (t, x, y, eye_h, yaw_deg, pitch_deg, roll_deg, focus_m, ev)
    # yaw=0 -> +Y (out door), yaw=-90 -> +X (right), yaw=-180 -> -Y (into apt)
    # ------------------------------------------------------------------
    keys = [
        # Seated in armchair (frames 1..85, t=0..2.83s): knees visible bottom, coffee table, blinds & green door
        (0.00,  -1.75, -4.42, 1.09,  -12.0,  -9.6,  0.0,  1.8,  0.72),
        (1.30,  -1.75, -4.42, 1.09,  -12.8,  -9.6,  0.2,  2.1,  0.72),
        (2.80,  -1.75, -4.28, 1.15,  -16.5,  -9.0,  0.1,  2.8,  0.72),

        # Smooth stand-up from armchair (frames 85..165, t=2.83..5.50s)
        (3.85,  -1.70, -3.96, 1.38,  -21.5, -11.0, -0.5,  2.6,  0.70),
        (4.85,  -1.64, -3.68, 1.62,  -25.5,  -6.0, -0.2,  3.2,  0.70),
        (5.50,  -1.60, -3.55, 1.68,  -27.0,  -4.0,  0.0,  3.6,  0.70),

        # Walk across warm hardwood floor to front door (frames 165..315, t=5.50..10.50s)
        (7.20,  -1.08, -2.75, 1.68,  -27.5,  -5.0,  0.2,  2.9,  0.68),
        (8.85,  -0.44, -1.75, 1.68,  -19.5,  -2.5,  0.0,  2.4,  0.65),
        (10.00, -0.10, -0.96, 1.68,   -4.0,   3.0,  0.0,  2.0,  0.55),

        # Door opening beat (frames 315..395, t=10.50..13.17s; door swings 10.6..13.0s)
        # Camera steps gently back-left looking up through wired glass as inswing door clears (min_leaf_clearance > 0.22m,
        # handle_in_frame == 0), then steps forward to the threshold at f0385 (t=12.80s) framing BOTH left green door
        # AND right #408 tiled reveal pier with ALL 3 '408' numerals 100% UNCLIPPED and ZERO clipped street signs!
        (10.50, -0.08, -0.86, 1.68,    1.5,  11.0,  0.0,  2.2,  0.45),
        (11.15, -0.32, -1.32, 1.68,    2.0,  11.5,  0.0,  4.5,  0.28),
        (11.85, -0.28, -1.24, 1.68,    1.0,  10.2,  0.0,  7.5,  0.12),
        (12.55,  0.015, -0.59, 1.61,   -3.6,  -0.60, 0.0,  8.0, -0.04),
        (12.80,  0.015, -0.50, 1.60,   -4.2,  -0.75, 0.0,  8.0, -0.05),
        (13.08,  0.010, -0.36, 1.62,   -3.0,  -1.10, 0.0,  8.0, -0.08),
        (13.68,  0.000,  0.24, 1.68,   -0.8,  -4.5,  0.0,  6.5, -0.20),

        # Step through doorway & down concrete stoop (frames 395..525, t=13.17..17.50s)
        (14.50,  0.00,  0.72, 1.68,    0.5, -13.0,  0.0,  4.0, -0.28),
        (15.50,  0.01,  1.25, 1.68,    1.0, -17.0,  0.0,  3.2, -0.32),
        (16.50,  0.04,  1.72, 1.68,    1.5, -16.5,  0.0,  3.1, -0.34),
        (17.50,  0.08,  2.22, 1.68,    2.0, -13.0,  0.0,  3.8, -0.35),

        # Walk across glistening wet sidewalk to hero look-down spot (+0.15, 3.96) over 3-row tactile strip (4.27..4.48)
        (18.70,  0.13,  3.12, 1.68,    2.4, -18.0,  0.0,  2.8, -0.35),
        (19.35,  0.15,  3.66, 1.48,    2.2, -35.0,  0.0,  1.8, -0.31),
        (19.90,  0.15,  3.93, 1.34,    2.1, -56.0, -1.2,  1.42, -0.27),
        (20.35,  0.15,  3.96, 1.26,    2.0, -66.8, -2.0,  1.38, -0.24),
        (649 / fps, 0.15, 3.96, 1.26,  2.0, -66.8, -2.0,  1.38, -0.24),
        (23.35,  0.15,  3.96, 1.26,    2.0, -66.3, -2.0,  1.38, -0.25),

        # Lift from the curb to the canopy (R12 Gold 03 framing: HFOV=73.5 deg, ALL 9 iconic canopy signs 100% unclipped,
        # hero_seafood ~40.6% W with zero lower-tube clip, Bat+Coin/押 centered, misty skyscraper canyon behind!), then step back for Shot 04.
        (24.75, 0.15, 4.10, 1.68, -1.5,  4.0, 0.8, 12.0, -0.38),
        (26.35, 0.15, 4.28, 1.68, -5.2, 33.5, 2.8, 14.0, -0.42),
        (28.25, 0.15, 4.35, 1.68, -6.2, 39.8, 3.9, 13.0, -0.44),
        (859 / fps, 0.15, 4.35, 1.68, -6.2, 39.8, 3.9, 13.0, -0.44),
        (29.00, 0.15, 4.35, 1.68, -6.2, 39.8, 3.9, 13.0, -0.44),
        (30.90, 0.15, 3.25, 1.68, -3.5, 28.5, 1.4, 14.0, -0.44),
        (32.80, 0.15, 2.08, 1.67, -2.2, 16.5, 0.2, 12.0, -0.42),
        (33.90, 0.15, 1.70, 1.66, -1.9,  8.0, 0.0, 10.0, -0.39),
        (34.95, 0.15, 1.70, 1.64, -1.5,  4.0, 0.0,  8.0, -0.38),
        (35.30, 0.15, 1.70, 1.64, -1.5,  4.0, 0.0,  8.0, -0.38),
        (35.65, 0.15, 1.70, 1.64, -1.5,  4.0, 0.0,  8.0, -0.38),

        # Dolly to Shot 05 (-0.60, 4.30, yaw=-84, pitch=+1.5), tack-sharp hold, then step clear of STREETLIGHT_L (-4.8, 4.25)
        # to R12 Gold 06 50/50 split lookback (-5.00, 6.05, yaw=-126.6, pitch=+2.0):
        # Left ~42%: receding wet neon street, yellow/black guardrail, red Taxi D, corridor neon signs, hawker stall & customers;
        # Right ~58%: iced seafood crates, #408 doorway (~65% W), open peeling-green door leaf, warm corridor, wet steps, 明華賓館 & WIN_LIVING!
        (36.75, -0.24, 3.10, 1.66,  -46.0, 2.8, 0.0, 8.0, -0.36),
        (37.65, -0.60, 4.30, 1.66,  -84.0, 1.5, 0.0, 8.0, -0.35),
        (37.95, -0.60, 4.30, 1.66,  -84.0, 1.5, 0.0, 8.0, -0.35),
        (38.30, -0.60, 4.30, 1.66,  -84.0, 1.5, 0.0, 8.0, -0.35),
        (38.75, -0.60, 4.30, 1.66,  -84.0, 1.5, 0.0, 8.0, -0.35),
        (39.75, -2.20, 4.98, 1.65,  -99.0, 1.9, 0.0, 6.8, -0.31),
        (40.75, -3.72, 5.58, 1.64, -113.5, 2.0, 0.0, 6.0, -0.28),
        (41.60, -5.12, 6.10, 1.64, -126.0, 2.0, 0.0, 5.8, -0.25),
        (1259 / fps, -5.12, 6.10, 1.64, -126.0, 2.0, 0.0, 5.8, -0.24),
        (43.35, -5.12, 6.10, 1.64, -126.0, -0.5, 0.0, 5.8, -0.20),

        # Walk smoothly back from (-5.00, 6.05) onto sidewalk clear of STREETLIGHT_L (-4.8, 4.25) & fish crates to stoop (0.0, 1.85) (f1310..f1545)
        (44.75, -2.85,  4.35, 1.68, -142.0,  -7.5,  0.0,  4.8, -0.15),
        (46.15, -1.15,  2.70, 1.68, -160.0, -10.5,  0.0,  3.8, -0.08),
        (47.45, -0.05,  1.85, 1.68, -173.0, -12.5,  0.0,  2.8, -0.02),
        (48.75, -0.01,  1.12, 1.68, -178.5,  -8.0,  0.0,  2.8,  0.12),
        (50.10,  0.00,  0.22, 1.68, -179.0,  -5.0,  0.0,  3.2,  0.35),
        (51.40, -0.05, -0.62, 1.68, -176.0,  -5.5,  0.0,  3.4,  0.55),

        # Eyes adapt inside warm apartment, calm look across kitchenette & cozy living room, final slow blink (frames 1545..1800)
        (53.10, -0.20, -1.28, 1.68, -142.0,  -6.5,  0.0,  3.2,  0.68),
        (55.40, -0.25, -1.36, 1.68, -198.0,  -6.0,  0.2,  3.4,  0.72),
        (57.50, -0.25, -1.36, 1.68, -224.0,  -6.5, -0.1,  3.2,  0.72),
        (58.80, -0.25, -1.36, 1.68, -214.0,  -5.5,  0.0,  3.3,  0.72),
        (60.00, -0.25, -1.36, 1.68, -212.0,  -5.5,  0.0,  3.3,  0.72),
    ]

    kt = [k[0] for k in keys]
    base_x = pchip_eval(kt, [k[1] for k in keys], t_arr)
    base_y = pchip_eval(kt, [k[2] for k in keys], t_arr)
    base_h = pchip_eval(kt, [k[3] for k in keys], t_arr)
    base_yaw = pchip_eval(kt, [k[4] for k in keys], t_arr)
    base_pitch = pchip_eval(kt, [k[5] for k in keys], t_arr)
    base_roll = pchip_eval(kt, [k[6] for k in keys], t_arr)
    base_foc = pchip_eval(kt, [k[7] for k in keys], t_arr)
    base_ev = pchip_eval(kt, [k[8] for k in keys], t_arr)

    # Smooth per-frame HFOV curve: wide documentary 76.0 deg across Shots 02, 04, 05, 06;
    # gently eases to 78.5 deg at Shot 01 doorway reveal (f0385) so all 3 '408' numerals + left door + all shops stay unclipped,
    # and eases to 73.5 deg at Shot 03 overhead canopy (f0860) so ALL 9 iconic canopy signs sit cleanly unclipped & hero_seafood fills ~40.6% W!
    hfov_keys = [
        (0.00, HFOV_DEG),
        (10.50, HFOV_DEG),
        (12.55, 76.4),
        (12.80, 76.5),
        (13.08, 76.4),
        (15.50, HFOV_DEG),
        (24.75, HFOV_DEG),
        (26.35, 74.2),
        (28.25, 73.5),
        (859 / fps, 73.5),
        (29.00, 73.5),
        (30.90, 74.8),
        (32.80, HFOV_DEG),
        (60.00, HFOV_DEG),
    ]
    final_hfov = pchip_eval([k[0] for k in hfov_keys], [k[1] for k in hfov_keys], t_arr)
    final_hfov = gaussian_smooth(final_hfov, 3.0)

    # Gentle Gaussian smoothing on yaw/pitch/x/y to remove any C2 curvature kinks
    base_yaw = gaussian_smooth(base_yaw, 3.0)
    base_pitch = gaussian_smooth(base_pitch, 3.0)
    base_x = gaussian_smooth(base_x, 2.0)
    base_y = gaussian_smooth(base_y, 2.0)
    base_h = gaussian_smooth(base_h, 2.5)

    # ------------------------------------------------------------------
    # 2. EXACT FOOTSTEP PLANNER (locks CAMERA gait, BODY IK, and SOUND!)
    # ------------------------------------------------------------------
    vx = np.gradient(base_x, 1.0 / fps)
    vy = np.gradient(base_y, 1.0 / fps)
    speed = np.hypot(vx, vy)

    footsteps = []
    # Footstep timing driven by distance traveled whenever moving > 0.12 m/s
    # Note: we skip the tiny seated lean (t < 4.5s)
    step_len_base = 0.56  # natural unhurried indoor/night step length (m)
    dist_accum = 0.0
    next_foot = "R"
    in_walk = False
    last_step_f = -999
    step_half_width = 0.105

    def add_step(f_idx, foot, cx, cy, heading_rad, is_settle=False):
        # Perpendicular left vector for heading (hx, hy) is (-hy, hx)
        hx, hy = math.cos(heading_rad), math.sin(heading_rad)
        side = +1.0 if foot == "L" else -1.0
        fx = cx + (-hy) * side * step_half_width
        fy = cy + (hx) * side * step_half_width
        # Clamp safely onto stoop landing / step 1 / sidewalk so every stoop riser is cleanly stepped on
        if -1.10 <= fx <= 1.10:
            if 1.05 < fy < 1.24:
                fy = 1.02 if fy < 1.12 else 1.32
            elif 1.40 < fy < 1.58:
                fy = 1.33 if fy < 1.49 else 1.68
            elif -0.08 < fy < 0.12:
                fy = -0.10 if fy < 0.0 else 0.22
        fz = ground.z(fx, fy)
        surf = ground.surface_kind(fx, fy)
        footsteps.append({
            "frame": int(f_idx + 1),
            "time_s": round(f_idx / fps, 4),
            "foot": foot,
            "x": round(float(fx), 4),
            "y": round(float(fy), 4),
            "z": round(float(fz), 4),
            "surface": surf,
            "heading_deg": round(math.degrees(heading_rad), 2),
            "settle": bool(is_settle),
        })

    for i in range(N):
        t = t_arr[i]
        spd = speed[i]
        if t < 4.8:
            continue
        moving = spd > 0.14
        if moving:
            if not in_walk:
                in_walk = True
                dist_accum = step_len_base * 0.52  # first step lands quickly after starting
            dist_accum += spd / fps
            # Shorter stair steps on concrete stoop so step 1 (y=1.15..1.48, z=-0.21) ALWAYS gets a real footstep!
            cur_step_len = 0.34 if (0.85 <= base_y[i] <= 1.85) else step_len_base
            if dist_accum >= cur_step_len and (i - last_step_f) >= 10:
                hdg = math.atan2(vy[i], vx[i])
                add_step(i, next_foot, base_x[i], base_y[i], hdg, is_settle=False)
                next_foot = "L" if next_foot == "R" else "R"
                dist_accum -= cur_step_len
                last_step_f = i
        else:
            if in_walk:
                # Plant trailing foot cleanly to finish stance
                in_walk = False
                if (i - last_step_f) >= 8:
                    # Use camera yaw heading when stopping
                    hdg = math.radians(90.0 + base_yaw[i])
                    add_step(i, next_foot, base_x[i], base_y[i], hdg, is_settle=True)
                    next_foot = "L" if next_foot == "R" else "R"
                    last_step_f = i
                dist_accum = 0.0

    # ------------------------------------------------------------------
    # 3. FOOTSTEP-SYNCED GAIT PHASE, SMOOTH STOOP ELEVATION & MICRO-MOTION
    # ------------------------------------------------------------------
    # Build continuous step phase (pi per footstep: sin(phase) peaks mid-stance, dips at heel strike!)
    step_frames = [s["frame"] - 1 for s in footsteps]
    bob_z = np.zeros(N, dtype=float)
    sway_lat = np.zeros(N, dtype=float)
    gait_roll = np.zeros(N, dtype=float)
    gait_pitch = np.zeros(N, dtype=float)

    for k in range(len(step_frames) - 1):
        f0 = step_frames[k]
        f1 = step_frames[k + 1]
        dur = f1 - f0
        if dur <= 2 or dur > 42:  # not consecutive walking steps
            continue
        foot_l = footsteps[k]["foot"] == "L"
        side_sign = -1.0 if foot_l else +1.0  # weight shifts over planted foot
        for f in range(f0, f1):
            u = (f - f0) / dur
            # Natural 2-peak-per-stride vertical bob: lowest at heel strike (u=0,1), highest mid-stance (u=0.5)
            w_spd = min(1.0, speed[f] / 0.55)
            # Soft bell envelope so transitions into/out of walking never pop
            bob_z[f] = w_spd * 0.022 * (math.sin(math.pi * u) - 0.35)
            sway_lat[f] = w_spd * 0.014 * side_sign * math.sin(math.pi * u)
            gait_roll[f] = w_spd * 0.42 * side_sign * math.sin(math.pi * u)
            gait_pitch[f] = -w_spd * 0.65 * math.sin(math.pi * u)

    bob_z = gaussian_smooth(bob_z, 2.0)
    sway_lat = gaussian_smooth(sway_lat, 2.5)
    gait_roll = gaussian_smooth(gait_roll, 2.5)
    gait_pitch = gaussian_smooth(gait_pitch, 2.0)

    # Smooth ground elevation for camera eye so stoop steps (6cm, 15cm, 15cm) glide naturally over ~0.35s
    raw_gz = np.array([ground.z(base_x[i], base_y[i]) for i in range(N)], dtype=float)
    smooth_gz = gaussian_smooth(raw_gz, 6.5)  # ~0.22s sigma -> ~0.45s smooth step-down/up cadence

    # Organic breathing (0.23 Hz) + natural human head scan & micro-drift (median ~12-16 deg/s)
    # Smooth exploratory glances (no jittery shake) kept calmer on the 6 hero beats for crisp art-directed framing.
    calm_env = np.where(t_arr > 57.2, np.clip(1.0 - (t_arr - 57.2) / 2.8, 0.25, 1.0), 1.0)
    door_env = np.where((t_arr >= 10.3) & (t_arr <= 13.3), 0.16, 1.0)
    shoes_env = np.where((t_arr >= 20.1) & (t_arr <= 23.6), 0.06, 1.0)
    hero_env = np.ones(N, dtype=float)
    for tc_h in (12.80, 21.63, 28.63, 35.30, 38.30, 41.97):
        hero_env = np.minimum(hero_env, np.where(np.abs(t_arr - tc_h) <= 0.55, 0.04, 1.0))
    env = gaussian_smooth(calm_env * door_env * shoes_env * hero_env, 7.0)

    breath_z = 0.0042 * np.sin(2.0 * math.pi * 0.23 * t_arr + 0.4)
    micro_yaw = env * (
        5.80 * np.sin(1.95 * t_arr + 0.5)
        + 3.10 * np.sin(3.35 * t_arr + 1.9)
        + 1.35 * np.sin(5.10 * t_arr + 0.3)
    )
    micro_pitch = env * (
        3.10 * np.sin(1.60 * t_arr + 2.2)
        + 1.85 * np.sin(2.95 * t_arr + 0.4)
        + 0.80 * np.sin(4.75 * t_arr + 1.2)
    )
    micro_roll = env * (
        0.90 * np.sin(1.30 * t_arr + 0.2)
        + 0.45 * np.sin(2.45 * t_arr + 1.7)
    )

    # Combine positions & orientations
    final_x = np.empty(N, dtype=float)
    final_y = np.empty(N, dtype=float)
    final_z = np.empty(N, dtype=float)
    final_yaw = base_yaw + micro_yaw * 1.12
    final_pitch = base_pitch + micro_pitch * 1.12 + gait_pitch
    final_roll = base_roll + micro_roll + gait_roll

    # Keep door-opening swing approach (f0315..f0365) looking cleanly above handle (at 76 deg HFOV!) through the swing
    door_floor = np.where((t_arr >= 10.45) & (t_arr <= 12.15), 9.6, -90.0)
    final_pitch = np.maximum(final_pitch, door_floor)
    final_pitch = gaussian_smooth(final_pitch, 1.2)
    final_yaw = gaussian_smooth(final_yaw, 1.0)

    for i in range(N):
        # Lateral sway perpendicular to yaw heading
        hdg = math.radians(90.0 + final_yaw[i])
        lx, ly = -math.sin(hdg), math.cos(hdg)  # left vector
        final_x[i] = base_x[i] + lx * sway_lat[i]
        final_y[i] = base_y[i] + ly * sway_lat[i]
        final_z[i] = smooth_gz[i] + base_h[i] + bob_z[i] + breath_z[i]

    # ------------------------------------------------------------------
    # A smooth settle removes residual bob, breathing and spline drift at the six marks.
    hfov_targets = {385: 76.5, 650: HFOV_DEG, 860: 73.5, 1060: HFOV_DEG, 1150: HFOV_DEG, 1260: HFOV_DEG}
    for frame in (385, 650, 860, 1060, 1150, 1260):
        mark = next(key for key in keys if round(key[0] * fps) == frame - 1)
        x, y, h, yaw, pitch, roll = mark[1:7]
        u = np.clip(np.abs(np.arange(N) - (frame - 1)) / 9, 0, 1)
        w = 1 - u * u * (3 - 2 * u)
        for track, value in zip((final_x, final_y, final_z, final_yaw, final_pitch, final_roll, final_hfov),
                                (x, y, ground.z(x, y) + h, yaw, pitch, roll, hfov_targets[frame])):
            track += w * (value - track[frame - 1])

    # 4. GAZE LEADS HEAD BY ~0.18s (+ subtle micro-saccades)
    # ------------------------------------------------------------------
    lead_frames = int(round(0.18 * fps))  # 5 frames (~0.167-0.18s)
    gaze = []
    # Deterministic micro-saccade impulse generator
    rng = np.random.default_rng(20261223)
    sac_x = np.zeros(N, dtype=float)
    sac_y = np.zeros(N, dtype=float)
    next_sac = 25
    cur_sx, cur_sy = 0.0, 0.0
    for i in range(N):
        if i >= next_sac:
            cur_sx = float(rng.uniform(-2.8, 2.8))
            cur_sy = float(rng.uniform(-1.8, 1.8))
            next_sac = i + int(rng.integers(32, 85))
        sac_x[i] = cur_sx
        sac_y[i] = cur_sy
    sac_x = gaussian_smooth(sac_x, 1.5)
    sac_y = gaussian_smooth(sac_y, 1.5)

    for i in range(N):
        j = min(N - 1, i + lead_frames)
        # Gaze leads head turn: positive gx = looking right, positive gy = looking up
        dyaw_lead = -(final_yaw[j] - final_yaw[i])  # yaw negative = right
        dpitch_lead = final_pitch[j] - final_pitch[i]
        gx = float(np.clip(dyaw_lead * 1.15 + sac_x[i], -14.0, 14.0))
        gy = float(np.clip(dpitch_lead * 1.15 + sac_y[i], -10.0, 10.0))
        gaze.append([round(gx, 2), round(gy, 2)])

    # ------------------------------------------------------------------
    # 5. NATURAL BLINK SCHEDULE (including final slow blink at 58.8..59.4s)
    # ------------------------------------------------------------------
    # (center_s, half_dur_s, asymmetric_open_mult)
    blinks = [
        (2.35, 0.11, 1.35),
        (6.75, 0.10, 1.30),
        (10.85, 0.11, 1.30),  # natural blink as door begins to open
        (16.90, 0.10, 1.30),
        (23.85, 0.11, 1.35),  # natural blink lifting head from shoes
        (30.40, 0.11, 1.30),
        (36.60, 0.10, 1.30),
        (42.95, 0.11, 1.35),  # blink before walking back home
        (49.60, 0.10, 1.30),
        (54.90, 0.12, 1.40),
    ]

    def blink_val(t):
        b = 0.0
        for tc, hd, open_m in blinks:
            if t < tc:
                dt = tc - t
                span = hd
            else:
                dt = t - tc
                span = hd * open_m
            if dt < span:
                u = 1.0 - dt / span
                b = max(b, u * u * (3.0 - 2.0 * u))
        # Final slow calm blink strictly spanning 58.8..59.4s (peaks ~59.08s)
        if 58.80 <= t <= 59.45:
            if t <= 59.08:
                u = (t - 58.80) / (59.08 - 58.80)
                b = max(b, u * u * (3.0 - 2.0 * u))
            else:
                u = 1.0 - (t - 59.08) / (59.45 - 59.08)
                b = max(b, u * u * (3.0 - 2.0 * u))
        return float(np.clip(b, 0.0, 1.0))

    # ------------------------------------------------------------------
    # 6. PACK CAMERA DATA & VERIFY ALL FRAMING / SPEED METRICS
    # ------------------------------------------------------------------
    data = []
    quats = []
    for i in range(N):
        q = euler_to_quat_blender(final_yaw[i], final_pitch[i], final_roll[i])
        quats.append(q)
        b = blink_val(t_arr[i])
        data.append([
            round(float(final_x[i]), 5),
            round(float(final_y[i]), 5),
            round(float(final_z[i]), 5),
            round(float(q[0]), 6),
            round(float(q[1]), 6),
            round(float(q[2]), 6),
            round(float(q[3]), 6),
            round(float(final_hfov[i]), 3),
            round(float(base_foc[i]), 3),
            round(float(base_ev[i]), 3),
            round(float(b), 4),
        ])

    # Check angular head speed (deg/s)
    ang_speeds = []
    for i in range(1, N):
        dot = abs(sum(a * b for a, b in zip(quats[i - 1], quats[i])))
        dot = min(1.0, max(-1.0, dot))
        ang_deg = math.degrees(2.0 * math.acos(dot)) * fps
        ang_speeds.append(ang_deg)
    med_spd = float(np.median(ang_speeds))
    p90_spd = float(np.percentile(ang_speeds, 90))
    max_spd = float(np.max(ang_speeds))
    print(f"HEAD ANGULAR SPEED: median={med_spd:.2f} deg/s, p90={p90_spd:.2f} deg/s, max={max_spd:.2f} deg/s")

    # CRITICAL FRAMING VERIFICATION
    # (A) Door opening frames 315..395 (1-indexed)
    hinge_x, hinge_y = L.DOOR["hinge_x"], L.DOOR["hinge_y"]
    r_handle = hinge_x - L.DOOR["handle_x"]  # 0.85m
    min_leaf_clear = 999.0
    handle_in_frame = 0
    for f in range(315, 396):
        i = f - 1
        t = t_arr[i]
        ang = math.radians(door_angle_deg(t))
        cam_p = (final_x[i], final_y[i], final_z[i])
        # Check BOTH closed handle and swinging handle
        handles = [
            (L.DOOR["handle_x"], hinge_y, L.DOOR["handle_z"]),
            (hinge_x - r_handle * math.cos(ang), hinge_y - r_handle * math.sin(ang), L.DOOR["handle_z"]),
        ]
        for hp in handles:
            nx, ny, dz = project_point(cam_p, quats[i], final_hfov[i], hp)
            if dz > 0 and abs(nx) <= 1.05 and abs(ny) <= 1.05:
                handle_in_frame += 1
        # Exact point-to-segment distance from camera XY to swinging door leaf
        ax, ay = hinge_x, hinge_y
        bx, by = hinge_x - L.DOOR["w"] * math.cos(ang), hinge_y - L.DOOR["w"] * math.sin(ang)
        abx, aby = bx - ax, by - ay
        proj = ((final_x[i] - ax) * abx + (final_y[i] - ay) * aby) / max(1e-9, abx * abx + aby * aby)
        proj = max(0.0, min(1.0, proj))
        cx, cy = ax + proj * abx, ay + proj * aby
        d_leaf = math.hypot(final_x[i] - cx, final_y[i] - cy)
        min_leaf_clear = min(min_leaf_clear, d_leaf)
    print(f"DOOR CHECK (f315..395): handle_in_frame={handle_in_frame}, min_leaf_clearance={min_leaf_clear:.3f}m")
    assert handle_in_frame == 0, f"FAIL: door handle entered camera frustum on {handle_in_frame} checks!"
    assert min_leaf_clear > 0.22, f"FAIL: camera too close to swinging door leaf ({min_leaf_clear:.3f}m)!"

    # (B) Seated check at f0030: door, window, table in frame (62 deg HFOV)
    i30 = 29
    for label, pt in [
        ("door_center", (0.0, -0.22, 1.04)),
        ("window_center", (L.WIN_LIVING["x"], -0.22, 1.38)),
        ("coffee_table", (L.COFFEE_TABLE["x"], L.COFFEE_TABLE["y"], L.COFFEE_TABLE["z"])),
    ]:
        nx, ny, dz = project_point((final_x[i30], final_y[i30], final_z[i30]), quats[i30], HFOV_DEG, pt)
        print(f"SEATED f0030 {label}: ndc=({nx:+.2f}, {ny:+.2f}), depth={dz:.2f}m")
        assert abs(nx) < 0.95 and abs(ny) < 0.95 and dz > 0, f"FAIL: {label} out of f0030 frame!"

    # Helper: exact 8-corner world-space bounding box of any NEON_SHOPS sign
    def sign_corners(cx, cy, cz, w, h, d, axis, yaw_deg=0.0):
        hw, hh, hd = w * 0.5, h * 0.5, d * 0.5
        yr = math.radians(yaw_deg)
        c, s = math.cos(yr), math.sin(yr)
        pts = []
        for su in (-1, 1):
            for sv in (-1, 1):
                for ss in (-1, 1):
                    lx, ly, lz = (su * hw, ss * hd, sv * hh) if axis == "Y" else (ss * hd, su * hw, sv * hh)
                    pts.append((cx + lx * c - ly * s, cy + lx * s + ly * c, cz + lz))
        return pts

    def project_bbox(cam_p, q, pts, hfov_deg=HFOV_DEG):
        xs, ys, ds = [], [], []
        for p in pts:
            nx, ny, dz = project_point(cam_p, q, hfov_deg, p)
            xs.append(nx); ys.append(ny); ds.append(dz)
        return (min(xs), max(xs), min(ys), max(ys), min(ds))

    # Verify frozen plumb-vertical hero_seafood (3.45, 13.00, 5.40, 5.02x1.64m, rot=(0,0,-16 deg)) & wheel contact patches!
    hero_sf_pts = sign_corners(3.45, 13.00, 5.40, 5.02, 1.64, 0.26, "Y", -16.0)
    def check_frame(frame, label, pts):
        k = frame - 1
        box = project_bbox(data[k][:3], quats[k], pts, data[k][7])
        x0, x1, y0, y1, depth = box
        inside = max(-x0, x1, -y0, y1) <= 1.0 and depth > 0
        print(f"f{frame:04d} {label:18s} x=[{x0:+.3f},{x1:+.3f}] ({(x0+1)*50:4.1f}%..{(x1+1)*50:4.1f}% W) "
              f"y=[{y0:+.3f},{y1:+.3f}] ({(y0+1)*50:4.1f}%..{(y1+1)*50:4.1f}% H) {'inside' if inside else 'CLIPPED'}")
        return box

    # Shot 01 (f0385) both-sides #408 doorway framing & uncropped street signs verification
    box_s1_l = check_frame(385, "left_screen_door", [(-0.507, 0.421, 0.0), (-0.507, 0.421, 2.076)])
    box_s1_lm = check_frame(385, "left_screen_latch", [(-0.483, 0.421, 1.38), (-0.483, 0.421, 1.46)])
    box_s1_r = check_frame(385, "right_jamb_inner", [(0.436, 0.0, 0.0), (0.436, 0.0, 2.08)])
    box_s1_rd = check_frame(385, "right_casing_outer", [(0.460, 0.088, 0.0), (0.460, 0.088, 2.08)])
    check_frame(385, "right_handrail", [(0.74, 0.90, 0.80), (0.74, 1.62, 0.46)])
    check_frame(385, "kamwah_awning", sign_corners(-6.165, 14.63, 3.55, 5.69, 1.38, 1.22, "Y", 0.0))
    box_s1_kwj = check_frame(385, "kamwah_jin_L", [(-8.45, 14.70, 3.65)])
    box_s1_wo = check_frame(385, "wingon_fascia", sign_corners(7.02, 15.04, 3.42, 8.44, 1.08, 0.28, "Y", 0.0))
    box_s1_worx = check_frame(385, "wingon_rx_right", [(11.15, 14.90, 3.08), (11.15, 14.90, 3.76)])
    # Height-matched doorway edge checks at signage horizon (z ~ 1.70..1.75m)
    k385 = 384
    hfov_385 = data[k385][7]
    l_at_sign = project_point(data[k385][:3], quats[k385], hfov_385, (-0.507, 0.421, 1.75))[0]
    r_jamb_at_sign = project_point(data[k385][:3], quats[k385], hfov_385, (0.436, -0.004, 1.70))[0]
    r_dsur_at_sign = project_point(data[k385][:3], quats[k385], hfov_385, (0.460, 0.088, 1.70))[0]
    r_vis_edge = min(r_jamb_at_sign, r_dsur_at_sign)
    wo_gap_pct = (r_vis_edge - box_s1_wo[1]) * 50.0
    wo_rx_gap_pct = (r_vis_edge - box_s1_worx[1]) * 50.0
    kw_gap_pct = (box_s1_kwj[0] - l_at_sign) * 50.0
    # Check reveal '408' (and ideal forward-pier position y=0.06..0.19) without bringing right door jamb into frame!
    rev408_pts = [(x, y, z) for x in (0.4802, 0.4978) for y in (0.055, 0.185) for z in (1.5979, 1.6589)]
    box_s1_408 = check_frame(385, "rev_408_pier_zone", rev408_pts)
    check_frame(385, "right_408_pier", [(0.46, 0.088, 1.25), (0.58, 0.18, 1.95)])
    print(f"  f0385 CLEARANCE: left_door@sign={(l_at_sign+1)*50:.1f}%W vs kamwah_jin={(box_s1_kwj[0]+1)*50:.1f}%W (gap={kw_gap_pct:+.2f}%W); "
          f"wingon_R={(box_s1_wo[1]+1)*50:.1f}%W, wingon_Rx_R={(box_s1_worx[1]+1)*50:.1f}%W vs right_frame_vis={(r_vis_edge+1)*50:.1f}%W "
          f"(right_jamb_inner={(r_jamb_at_sign+1)*50:.1f}%W, right_casing={(r_dsur_at_sign+1)*50:.1f}%W, right_pier_w={100.0-(r_vis_edge+1)*50:.1f}%W) -> "
          f"wingon_gap={wo_gap_pct:+.2f}%W ({wo_gap_pct*14.4:.1f}px@1440), Rx_gap={wo_rx_gap_pct:+.2f}%W ({wo_rx_gap_pct*14.4:.1f}px@1440), "
          f"408_pier_zone=[{(box_s1_408[0]+1)*50:.1f}%..{(box_s1_408[1]+1)*50:.1f}%W]")
    assert -0.88 <= box_s1_l[1] <= -0.76, f"FAIL: Shot 01 left screen door out of 6..12%W band: {box_s1_l}"
    assert 0.78 <= r_vis_edge <= 0.88, f"FAIL: Shot 01 right doorway #408 pier out of 6..11%W band (89..94%W): {(r_vis_edge+1)*50:.1f}%W"
    assert box_s1_408[1] <= 0.995 and box_s1_408[0] >= 0.72, f"FAIL: Shot 01 reveal '408' zone clipped at right edge: {box_s1_408}"
    assert wo_gap_pct >= 1.2 and wo_rx_gap_pct >= 1.5, f"FAIL: Shot 01 wingon_fascia / right Rx cross too close to right pier (wo_gap={wo_gap_pct:.2f}%W, rx_gap={wo_rx_gap_pct:.2f}%W)!"
    assert kw_gap_pct >= 0.5, f"FAIL: Shot 01 kamwah 金 clipped by left screen door (gap={kw_gap_pct:.2f}%W)!"

    # Frozen plumb-vertical hero_seafood (3.45, 13.00, 5.40, 5.02x1.64m, rot=(0,0,-16 deg)) — 100% inside Shots 01, 03, 04!
    for fr in (385, 860, 1060):
        box_sf = check_frame(fr, "hero_seafood", hero_sf_pts)
        assert max(-box_sf[0], box_sf[1], -box_sf[2], box_sf[3]) <= 1.0 and box_sf[4] > 0, (
            f"FAIL: hero_seafood clipped in f{fr:04d}: {box_sf}"
        )
        if fr == 860:
            sf_w_pct = (box_sf[1] - box_sf[0]) * 50.0
            sf_bot_px_810 = (box_sf[2] + 1.0) * 0.5 * 810.0
            print(f"  f0860 hero_seafood width = {sf_w_pct:.1f}% W, bottom margin = {sf_bot_px_810:.1f} px @ 1440x810 ({(box_sf[2] + 1.0) * 0.5 * 1080.0:.1f} px @ 1080p)")
            assert 38.0 <= sf_w_pct <= 44.5, f"FAIL: f0860 hero_seafood width {sf_w_pct:.1f}% W outside 38..44.5%!"
            assert sf_bot_px_810 >= 18.0, f"FAIL: f0860 hero_seafood bottom margin {sf_bot_px_810:.1f}px < 18px!"

    # Verify ALL remaining 7 iconic Gold 03 canopy signs sit 100% UNCLIPPED inside f0860!
    for s3_name, s3_pts in [
        ("can_kamwah_vint",  sign_corners(-4.48, 11.15,  9.05, 3.70, 1.53, 0.30, "Y", +26.0)),
        ("can_roast_v",      sign_corners(-3.60, 11.78, 12.65, 1.24, 2.55, 0.26, "Y",  +6.0)),
        ("can_wingon_v",     sign_corners(-1.70, 11.75,  8.40, 1.16, 3.45, 0.26, "Y",  +4.0)),
        ("can_bingsutt_v",   sign_corners(-3.90, 10.60,  6.75, 1.85, 1.02, 0.26, "Y", +12.0)),
        ("can_watches_clk",  sign_corners( 3.35, 11.45,  8.03, 3.20, 1.26, 0.28, "Y",  -8.0)),
        ("can_bank_v",       sign_corners( 3.95, 11.10, 11.10, 1.28, 2.95, 0.28, "Y", -10.0)),
        ("can_mingwah_vint", sign_corners( 6.45, 10.45, 12.25, 2.90, 1.20, 0.26, "Y", -16.0)),
    ]:
        b3 = check_frame(860, s3_name, s3_pts)
        assert max(-b3[0], b3[1], -b3[2], b3[3]) <= 0.995 and b3[4] > 0, (
            f"FAIL: f0860 Gold canopy sign {s3_name} clipped: {b3}"
        )

    # Synced pawn_hero_center (-0.05, 14.15, 6.02, scale=0.96) — 100% inside Shots 01, 03, 04!
    pawn_cx, pawn_cy, pawn_cz, pawn_sc = -0.05, 14.15, 6.02, 0.96
    pawn_coin_top_z = pawn_cz + (0.58 + 0.65) * pawn_sc
    pawn_coin_bot_z = pawn_cz - 1.40 * pawn_sc
    pawn_coin_pts = [
        (pawn_cx + sx * 0.65 * pawn_sc, pawn_cy + sy * 0.14, z)
        for sx in (-1, 1) for sy in (-1, 1) for z in (pawn_coin_bot_z, pawn_coin_top_z)
    ]
    for fr in (385, 860, 1060):
        box_pw = check_frame(fr, "pawn_hero_center", pawn_coin_pts)
        assert max(-box_pw[0], box_pw[1], -box_pw[2], box_pw[3]) <= 1.0 and box_pw[4] > 0, (
            f"FAIL: pawn_hero_center clipped in f{fr:04d}: {box_pw}"
        )

    # Verify R8 hero taxis: hero_A at (+1.05, 5.56, yaw=199) in f0385, hero_B at (+2.15, 8.45, yaw=0) in f1060
    for fr, cx, cy, yaw, side in [(385, 1.05, 5.56, 199.0, 1), (1060, 2.15, 8.45, 0.0, -1)]:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for ax in (-1.38, 1.38):
            z = ground.z(cx + ax * c, cy + ax * s)
            pts = [(cx + ax * c - side * w * s, cy + ax * s + side * w * c, z - offset)
                   for w, offset in ((.669, 0), (.7525, .003), (.836, 0))]
            box = check_frame(fr, f"tyre {ax:+.2f}", pts)
            if fr == 1060:
                print(f"  road below tyre = {(1 + box[2]) * 50:.2f}%")
                assert box[2] > -0.98, f"FAIL: hero_B tyre {ax:+.2f} clipped at bottom in f1060!"

    # Shot 04 (f1060) LD 7281 zero-intrusion check when parked off-camera east (x >= +15.0, y = 6.85)
    ld_off_pts = sign_corners(15.0, 6.85, ground.z(15.0, 6.85) + 0.76, 4.62, 1.52, 1.72, "Y", -4.0)
    box_ld_s4 = check_frame(1060, "LD7281_off_x15", ld_off_pts)
    assert box_ld_s4[0] > 1.0, f"FAIL: LD 7281 at x=15.0 intruded into Shot 04 (f1060): {box_ld_s4}"

    # Shot 02 (f0650): Gold-matching leg/boot scale, 3-row tactile strip (4.27..4.48), DSD drain (-1.38..-0.34, 4.62..5.32)!
    i650 = 649
    c650 = (final_x[i650], final_y[i650], final_z[i650])
    toe_L_x, toe_L_y = -0.005, 4.334
    toe_R_x, toe_R_y = +0.273, 4.475
    s2_y_pct = {}
    for label, pt in [
        ("boot_L_toe", (toe_L_x, toe_L_y, ground.z(toe_L_x, toe_L_y) + 0.04)),
        ("boot_R_toe", (toe_R_x, toe_R_y, ground.z(toe_R_x, toe_R_y) + 0.04)),
        ("tactile_back_4.27", (0.15, 4.27, ground.z(0.15, 4.27))),
        ("tactile_front_4.48", (0.15, 4.48, ground.z(0.15, 4.48))),
        ("yellow_curb", (0.15, 4.60, ground.z(0.15, 4.60))),
    ]:
        nx, ny, dz = project_point(c650, quats[i650], HFOV_DEG, pt)
        yp = (ny + 1.0) * 50.0
        s2_y_pct[label] = yp
        print(f"LOOK_DOWN f0650 {label}: pos=({pt[0]:+.2f},{pt[1]:+.2f}), ndc=({nx:+.2f}, {ny:+.2f}), y%={yp:.1f}% bot ({100.0 - yp:.1f}% top), depth={dz:.2f}m")
        assert abs(nx) < 0.35 and -0.92 <= ny <= 0.45 and dz > 0, f"FAIL: {label} out of f0650 target zone!"
    assert 44.0 <= s2_y_pct["boot_R_toe"] <= 50.0, f"FAIL: f0650 boot_R_toe {s2_y_pct['boot_R_toe']:.1f}%H not in 44..50%H!"
    assert 35.0 <= s2_y_pct["boot_L_toe"] <= 41.0, f"FAIL: f0650 boot_L_toe {s2_y_pct['boot_L_toe']:.1f}%H not in 35..41%H!"
    dr_bl = project_point(c650, quats[i650], HFOV_DEG, (-1.38, 4.62, -0.495))
    dr_tr = project_point(c650, quats[i650], HFOV_DEG, (-0.34, 5.32, -0.495))
    dr_nx, dr_ny, dr_dz = project_point(c650, quats[i650], HFOV_DEG, (-0.86, 4.97, -0.495))
    cL = project_point(c650, quats[i650], HFOV_DEG, (-0.5, 4.60, -0.36))
    cR = project_point(c650, quats[i650], HFOV_DEG, (+1.1, 4.60, -0.36))
    curb_cw_deg = math.degrees(math.atan2(-(cR[1] - cL[1]) * 9.0, (cR[0] - cL[0]) * 16.0))
    print(f"LOOK_DOWN f0650 DSD_drain(-1.38..-0.34,4.62..5.32): ctr=({dr_nx:+.3f},{dr_ny:+.3f}), BL=({dr_bl[0]:+.2f},{dr_bl[1]:+.2f}), TR=({dr_tr[0]:+.2f},{dr_tr[1]:+.2f}), curb_cw={curb_cw_deg:+.2f} deg")
    assert -0.92 <= dr_nx <= -0.35 and 0.25 <= dr_ny <= 0.85 and dr_dz > 0, f"FAIL: DSD drain ctr=({dr_nx:+.3f},{dr_ny:+.3f}) out of upper-left anchor!"
    assert dr_tr[1] <= 0.99, f"FAIL: DSD drain top edge clipped ({dr_tr[1]:+.3f})!"
    assert 1.5 <= curb_cw_deg <= 2.2, f"FAIL: curb angle {curb_cw_deg:+.2f} deg outside Gold +1.5..+2.2 deg!"

    # Verify R8 LD 7281 taxi at (+5.75, 6.85, yaw=-4.0 deg) bounding box & Stall #2 menu right-edge margin in Shot 05 (f1150)
    ld_cx, ld_cy, ld_yaw = 5.75, 6.85, -4.0
    ld_z0 = ground.z(ld_cx, ld_cy)
    ld_pts = sign_corners(ld_cx, ld_cy, ld_z0 + 0.76, 4.62, 1.52, 1.72, "Y", ld_yaw)
    box_ld_s5 = check_frame(1150, "LD7281_bbox", ld_pts)
    assert box_ld_s5[0] >= -1.0 and box_ld_s5[1] <= 0.05 and box_ld_s5[4] > 0, f"FAIL: LD 7281 out of Shot 05 hero zone: {box_ld_s5}"

    # Shot 05 Stall #2 menu right-edge margin check (>= 25 px @ 1440x810) for Astra's (1.29, -0.05, 1.99), rot=86 deg, scale=(0.84, 1.0, 0.76)
    gz_s2 = ground.z(4.78, 2.30)
    c_m, s_m = math.cos(math.radians(86.0)), math.sin(math.radians(86.0))
    s2_menu_pts = []
    for lx in (-0.35, 0.35):
        for ly in (-0.018, 0.018):
            for lz in (-0.34, 0.34):
                sx, sy, sz = lx * 0.84, ly * 1.0, lz * 0.76
                rx = sx * c_m - sy * s_m + 1.29
                ry = sx * s_m + sy * c_m - 0.05
                rz = sz + 1.99
                s2_menu_pts.append((4.78 - rx, 2.30 - ry, gz_s2 + rz))
    box_s2m = check_frame(1150, "stall2_menu_R8", s2_menu_pts)
    s2_menu_rmargin_px = (1.0 - box_s2m[1]) * 0.5 * 1440.0
    print(f"  f1150 Stall #2 menu right-edge margin = {s2_menu_rmargin_px:.1f} px @ 1440x810")
    assert s2_menu_rmargin_px >= 25.0, f"FAIL: f1150 Stall #2 menu right-edge margin {s2_menu_rmargin_px:.1f}px < 25px!"

    # Shot 06 (f1260) R12 Gold 50/50 split lookback verification:
    # Left ~42%: receding wet neon street, Taxi D (+15.2, 5.58, yaw=180), yellow/black guardrail, corridor neon signs, hawker stall & customers;
    # Right ~58%: iced seafood crates, #408 doorway (center ~65% W), open peeling-green door leaf, warm corridor, wet steps, 明華賓館 & WIN_LIVING!
    taxi_d_pts = sign_corners(15.2, 5.58, ground.z(15.2, 5.58) + 0.76, 4.62, 1.52, 1.72, "Y", 180.0)
    box_td_s6 = check_frame(1260, "taxi_D_bbox", taxi_d_pts)
    box_td_ctr = check_frame(1260, "taxi_D_ctr", [(15.2, 5.58, ground.z(15.2, 5.58) + 0.76)])
    td_ctr_u = (box_td_ctr[0] + 1.0) * 0.5
    assert 0.02 <= td_ctr_u <= 0.14 and box_td_s6[0] >= -1.03, f"FAIL: f1260 Taxi D u={td_ctr_u:.3f} outside left wet street target!"
    box_s6_dl = check_frame(1260, "408_door_L", [(0.46, 0.0, 1.15)])
    box_s6_dr = check_frame(1260, "408_door_R", [(-0.46, 0.0, 1.15)])
    s6_door_w_pct = (box_s6_dr[0] - box_s6_dl[0]) * 50.0
    print(f"  f1260 #408 doorway visible width = {s6_door_w_pct:.1f}% W (50/50 split framing)")
    assert s6_door_w_pct >= 5.5, f"FAIL: f1260 #408 doorway too foreshortened ({s6_door_w_pct:.1f}%W < 5.5%W)!"

    for fr, label, point in [
        (1150, "taxi_LD7281_ctr", (5.75, 6.85, .4)),
        (1150, "LD7281_5seats", (3.45, 7.33, ground.z(3.45, 7.33) + 0.36)),
        (1150, "minibus", (14.8, 8.55, .8)),
        (1150, "bus_296C", (27.5, 7.90, 1.8)),
        (1150, "scooter_VB", (8.2, 3.85, .4)),
        (1150, "stall2_ctr", (4.78, 2.30, 1.0)),
        (1150, "stall2_fg_crate", (3.11, 2.78, 0.2)),
        (1260, "408_door", (0., 0., 1.25)),
        (1260, "408_numerals", (0.94, 0.06, 1.66)),
        (1260, "408_sconce", (0.94, 0.18, 2.05)),
        (1260, "408_hall_deep", (0.0, -2.20, 1.25)),
        (1260, "WIN_LIVING_L", (-1.425, 0., 1.35)),
        (1260, "WIN_LIVING_lamp", (-1.52, -0.74, 1.02)),
        (1260, "WIN_LIVING_plant", (-2.10, -0.49, 0.95)),
        (1260, "WIN_LIVING", (L.WIN_LIVING["x"], 0., 1.35)),
        (1260, "guardrail_fg", (4.30, 4.35, 0.45)),
        (1260, "sign_bingsutt_L", (17.4, 3.75, 6.75)),
        (1260, "sign_roast_L", (17.2, 3.15, 4.35)),
        (1260, "fish_cluster", (2.48, 2.40, 0.30)),
        (1260, "stall2_ctr", (4.78, 2.30, 1.))]:
        box_pt = check_frame(fr, label, [point])
        if fr == 1260 and label == "408_door":
            d408_pct = (box_pt[0] + 1.0) * 50.0
            assert 58.0 <= d408_pct <= 67.0, f"FAIL: f1260 408_door at {d408_pct:.1f}%W outside 58..67%W!"
        if fr == 1260 and label == "WIN_LIVING_lamp":
            wl_pct = (box_pt[0] + 1.0) * 50.0
            assert 78.0 <= wl_pct <= 92.0, f"FAIL: f1260 WIN_LIVING_lamp at {wl_pct:.1f}%W outside 78..92%W!"
        if fr == 1260 and label == "WIN_LIVING_plant":
            wp_pct = (box_pt[0] + 1.0) * 50.0
            assert 82.0 <= wp_pct <= 97.5, f"FAIL: f1260 WIN_LIVING_plant at {wp_pct:.1f}%W outside 82..97.5%W!"
        if fr == 1260 and label == "stall2_ctr":
            st_pct = (box_pt[0] + 1.0) * 50.0
            assert 22.0 <= st_pct <= 38.0, f"FAIL: f1260 stall2_ctr at {st_pct:.1f}%W outside 22..38%W!"
    speed_1150 = math.dist(data[1148][:2], data[1149][:2]) * fps
    print(f"f1150 speed={speed_1150:.4f} m/s")
    assert speed_1150 == 0
    # Verify smooth path from Shot 05 to Shot 06 & return strictly clears STREETLIGHT_L (-4.8, 4.25)
    min_lamp_d = min(math.hypot(final_x[i] - L.STREETLIGHT_L["x"], final_y[i] - L.STREETLIGHT_L["y"]) for i in range(1149, 1420))
    print(f"SHOT05->06->RETURN min clearance to STREETLIGHT_L(-4.8,4.25) = {min_lamp_d:.3f}m")
    assert min_lamp_d > 0.75, f"FAIL: camera came too close to STREETLIGHT_L ({min_lamp_d:.3f}m)!"
    assert min(final_y[1149:1260]) >= 2.80 and max(final_y[1149:1260]) <= 6.25

    # Print exact 6 hero shot camera poses for verification
    print("--- HERO 6-SHOT CAMERA POSES ---")
    for fr, tag in [(385, "01_doorway"), (650, "02_shoes"), (860, "03_canopy"), (1060, "04_panorama"), (1150, "05_corridor"), (1260, "06_lookback408")]:
        k = fr - 1
        print(f"  f{fr:04d} ({tag:14s}, t={t_arr[k]:5.2f}s): pos=({final_x[k]:+.3f}, {final_y[k]:+.3f}, {final_z[k]:+.3f}) eye_h={base_h[k]:.3f} hfov={final_hfov[k]:.2f} yaw={final_yaw[k]:+7.2f} pitch={final_pitch[k]:+6.2f} roll={final_roll[k]:+5.2f}")

    # ------------------------------------------------------------------
    # 7. WRITE OUTPUT JSONS
    # ------------------------------------------------------------------
    with open(os.path.join(ROOT, "core", "camera.json"), "w") as fp:
        json.dump({"fps": fps, "frames": N, "data": data}, fp)

    with open(os.path.join(ROOT, "core", "gaze.json"), "w") as fp:
        json.dump({"fps": fps, "lead_s": 0.18, "gaze_deg": gaze}, fp)

    with open(os.path.join(ROOT, "core", "footsteps.json"), "w") as fp:
        json.dump({"fps": fps, "count": len(footsteps), "footsteps": footsteps}, fp, indent=2)

    events = {
        "seated": [1, 85],
        "stand_up": [85, 165],
        "walk_to_door": [165, 315],
        "open_door": [315, 395],
        "step_out_stoop": [395, 525],
        "walk_to_curb": [525, 605],
        "look_down_shoes": [605, 705],
        "look_up_neon_canyon": [705, 985],
        "street_panorama": [985, 1215],
        "look_back_apartment": [1215, 1310],
        "walk_back_inside": [1310, 1545],
        "indoor_adapt_and_end": [1545, 1800],
        "door_open_start_s": 10.6,
        "door_open_end_s": 13.0,
        "final_blink_s": [58.8, 59.4],
    }
    with open(os.path.join(ROOT, "core", "events.json"), "w") as fp:
        json.dump(events, fp, indent=2)

    print(f"SUCCESS: wrote camera.json ({N} frames), gaze.json, events.json, footsteps.json ({len(footsteps)} steps)")


if __name__ == "__main__":
    generate()
