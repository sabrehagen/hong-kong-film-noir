"""Starter smooth first-person camera path (core/camera.json + core/events.json + core/gaze.json) for Night Apartment to Neon City POV.
Will be further refined with high-frequency human gait, saccades, gaze-leads-head, and strict no-hands / door-lever framing checks.
"""
import os, sys, json, math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L, ground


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


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def interp_keys(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            if isinstance(v0, (tuple, list)):
                return [a + (b - a) * u for a, b in zip(v0, v1)]
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def generate():
    # Keyframes: (time_s, (x, y, eye_above_ground, yaw_deg, pitch_deg, roll_deg, focus_m, ev))
    # Note: yaw=0 -> +Y (out door toward neon street), yaw=-90 -> +X (right), yaw=-180 -> -Y (back at own apartment)
    keys = [
        (0.0,  (-1.75, -4.15, 1.17, -14.0, -24.0, 0.0, 1.6, 0.8)),   # Seated in armchair, knees & coffee table in view
        (2.8,  (-1.75, -4.15, 1.17, -18.0, -14.0, 0.2, 2.2, 0.8)),   # Slight glance up toward window blinds/door
        (4.2,  (-1.70, -3.85, 1.48, -22.0, -6.0, -0.5, 3.0, 0.8)),   # Standing up
        (5.5,  (-1.60, -3.55, 1.68, -28.0, -3.0, 0.0, 3.6, 0.7)),    # Upright, oriented toward door
        (8.0,  (-0.82, -2.35, 1.68, -26.0, -4.0, 0.3, 2.8, 0.6)),    # Walking across hardwood floor
        (10.4, (-0.06, -0.82, 1.68, -4.0,   4.0, 0.0, 2.0, 0.5)),    # Arriving at door, looking slightly up/out glass (lever out of frame!)
        (12.2, (-0.04, -0.78, 1.68,  2.0,   5.0, 0.0, 6.0, 0.2)),    # Door swings open, neon spills in! Eyes stay up on doorway
        (13.6, (-0.02, -0.20, 1.68,  0.0,  -4.0, 0.0, 8.0, -0.1)),   # Stepping through doorway onto threshold
        (15.2, (0.00,   0.92, 1.68,  2.0, -14.0, 0.0, 3.5, -0.2)),   # On stoop landing, glancing down toward steps
        (16.8, (-0.05,  1.88, 1.68,  4.0, -12.0, 0.0, 4.0, -0.3)),   # Down stoop steps onto wet sidewalk
        (19.2, (-0.42,  3.75, 1.68,  6.0, -18.0, 0.0, 2.5, -0.3)),   # Walking to wet sidewalk curb/puddle
        (20.4, (-0.45,  3.85, 1.68,  4.0, -66.0, 0.0, 1.65, -0.2)),  # Looking straight down at shoes & neon puddle!
        (23.5, (-0.45,  3.85, 1.68,  2.0, -63.0, 0.2, 1.65, -0.2)),  # Taking in fractured neon reflections by shoes
        (25.8, (-0.45,  3.85, 1.68, -4.0,  10.0, 0.0, 14.0, -0.4)),  # Lifting head across glistening wet street
        (28.5, (-0.45,  3.85, 1.68, -8.0,  38.0, 0.3, 18.0, -0.5)),  # Looking UP into towering glowing neon canyon!
        (32.5, (-0.45,  3.85, 1.68,  4.0,  34.0, -0.3, 20.0, -0.5)), # Panning gaze gently across upper neon signs & wires
        (35.0, (-0.45,  3.85, 1.68, -32.0,  4.0, 0.0, 15.0, -0.4)),  # Lowering to street level: glowing 24h laundromat
        (38.0, (-0.45,  3.85, 1.68, -86.0, -2.0, 0.0, 9.0, -0.3)),   # Looking down neon street: vending machine, parked car, streetlamps
        (41.5, (-0.45,  3.85, 1.68, -168.0, 2.0, 0.0, 5.5, -0.2)),   # Turning around: own weathered brick apartment & glowing warm open door!
        (43.5, (-0.45,  3.85, 1.68, -174.0, -4.0, 0.0, 4.5, -0.1)),  # Pause looking at warm apartment doorway
        (46.5, (-0.18,  2.15, 1.68, -176.0, -10.0, 0.0, 3.0, 0.0)),  # Walking back across wet sidewalk toward stoop
        (49.0, (-0.02,  0.85, 1.68, -179.0, -5.0, 0.0, 2.8, 0.2)),   # Up stoop steps toward open door
        (51.2, (0.00,  -0.55, 1.68, -176.0, -4.0, 0.0, 3.5, 0.5)),   # Back inside apartment over doormat
        (53.5, (-0.15, -1.25, 1.68, -148.0, -6.0, 0.0, 3.2, 0.7)),   # Eye adapts, glancing toward warm kitchenette & living room
        (56.8, (-0.25, -1.35, 1.68, -195.0, -5.0, 0.0, 3.6, 0.8)),   # Glancing across warm living area, armchair, floor lamp
        (60.0, (-0.25, -1.35, 1.68, -178.0, -4.0, 0.0, 3.5, 0.8)),   # Resting calm gaze inside home, slow final blink
    ]

    # Natural blink centers (seconds) and durations
    blinks = [
        (2.4, 0.16), (6.8, 0.15), (11.2, 0.16), (17.5, 0.15),
        (24.2, 0.17), (31.0, 0.16), (37.2, 0.15), (43.0, 0.16),
        (49.8, 0.15), (54.8, 0.17), (59.0, 0.48),  # Slow final blink
    ]

    def blink_val(t):
        b = 0.0
        for tc, dur in blinks:
            dt = abs(t - tc)
            if dt < dur:
                u = 1.0 - dt / dur
                b = max(b, u * u * (3.0 - 2.0 * u))
        return b

    # Compute walking speed to add subtle realistic 2-peak gait bob & breathing
    data = []
    gaze = []
    pos_prev = None
    step_phase = 0.0
    for f in range(1, L.FRAMES + 1):
        t = (f - 1) / L.FPS
        x, y, eye_h, yaw, pitch, roll, foc, ev = interp_keys(keys, t)

        # Walking speed for stride bob (~1.85 Hz step rate when moving)
        if pos_prev is not None:
            dist = math.hypot(x - pos_prev[0], y - pos_prev[1])
            speed = dist * L.FPS
        else:
            speed = 0.0
        pos_prev = (x, y)
        walk_w = min(1.0, max(0.0, (speed - 0.12) / 0.55))
        step_phase += (1.85 * 2.0 * math.pi / L.FPS) * (0.2 + 0.8 * walk_w)

        # Two vertical peaks per full stride + subtle lateral sway + calm breathing
        bob_z = 0.022 * walk_w * math.sin(step_phase) + 0.004 * math.sin(0.24 * 2.0 * math.pi * t)
        sway_x = 0.015 * walk_w * math.cos(step_phase * 0.5)
        micro_yaw = 0.45 * math.sin(0.51 * t + 0.7) + 0.22 * math.sin(1.31 * t)
        micro_pitch = 0.35 * math.sin(0.43 * t + 1.2) - 0.6 * walk_w * math.sin(step_phase)
        micro_roll = 0.35 * walk_w * math.cos(step_phase * 0.5)

        gz = ground.z(x, y)
        z = gz + eye_h + bob_z
        q = euler_to_quat_blender(yaw + micro_yaw, pitch + micro_pitch, roll + micro_roll)
        b = blink_val(t)
        data.append([
            round(x + sway_x, 5), round(y, 5), round(z, 5),
            round(q[0], 6), round(q[1], 6), round(q[2], 6), round(q[3], 6),
            L.EYE["hfov_deg"], round(foc, 3), round(ev, 3), round(b, 4),
        ])
        # Subtle gaze lead offset in degrees (gx, gy)
        gaze.append([round(1.2 * math.sin(0.9 * t), 2), round(0.8 * math.cos(0.7 * t), 2)])

    with open(os.path.join(ROOT, "core", "camera.json"), "w") as fp:
        json.dump({"fps": L.FPS, "frames": L.FRAMES, "data": data}, fp)
    with open(os.path.join(ROOT, "core", "gaze.json"), "w") as fp:
        json.dump({"fps": L.FPS, "gaze_deg": gaze}, fp)

    events = {
        "seated": [1, 90],
        "stand_up": [90, 165],
        "walk_to_door": [165, 312],
        "open_door": [312, 405],
        "step_out_stoop": [405, 525],
        "walk_to_curb": [525, 600],
        "look_down_shoes": [600, 710],
        "look_up_neon_canyon": [710, 990],
        "pan_street_and_home": [990, 1305],
        "walk_back_inside": [1305, 1536],
        "indoor_adapt_and_end": [1536, 1800],
        "door_open_start_s": 10.6,
        "door_open_end_s": 13.0,
    }
    with open(os.path.join(ROOT, "core", "events.json"), "w") as fp:
        json.dump(events, fp, indent=2)
    print(f"Wrote core/camera.json ({len(data)} frames), core/gaze.json, core/events.json")


if __name__ == "__main__":
    generate()
