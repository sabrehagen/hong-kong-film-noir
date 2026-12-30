"""stills/<round>/camera_timeline.json for the sound team: beats, door, footsteps,
passing vehicles and the camera track, all read from the same plans the scene uses.

Every *_frame counts from 1, as Blender does, and frame f comes on screen at (f - 1) / fps seconds: frame 1 is the first sample of
the sound. The names of the beats are the ones audio/build_noir_audio.py reads, so nothing has to be derived twice.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from core import drive, gait, world as W

RATE = 48000                                                 # of the sound: one frame is RATE / FPS samples
HEROES = ("KF3627", "MINIBUS", "LD7281", "TX3")              # the four that are heard going by, as approved with Cut 7. Whatever else comes near (the cars that follow them, FARCAR_*, pass while he is still indoors) is traffic, not an event
NEAR, HEARD = 12.0, 20.0                                     # metres: a pass comes at least this close, and lasts for as long as it is this close
SETTLE = 7                                                   # frames from the furthest swing of the leaf to its rest: swing() in modules/home.py
STRIDE = 5                                                   # frames between two samples of the camera and of the traffic


def bearing(cam, t):
    """Where a vehicle is for the listener, per frame: range (m), and the sine of its bearing (-1 left .. +1 right)."""
    d, h = np.stack([t["x"], t["y"]], 1) - cam[:, :2], np.radians(cam[:, 3])
    r = np.hypot(*d.T)
    return r, (np.sin(h) * d[:, 0] - np.cos(h) * d[:, 1]) / np.maximum(r, 1e-3)


def passby(name, cam):
    """The first time a vehicle really goes by (nearest within NEAR, and moving), or None."""
    t = drive.track(name)
    (r, pan), v = bearing(cam, t), t["speed"]
    for i in range(1, len(r) - 1):
        if r[i] < NEAR and v[i] > .6 and r[i] <= r[max(0, i - 25):i + 26].min():
            a = b = i
            while a > 0 and r[a - 1] < HEARD and v[a - 1] > .2: a -= 1
            while b < len(r) - 1 and r[b + 1] < HEARD and v[b + 1] > .2: b += 1
            gut = np.where(np.abs(t["y"][a:b + 1] - 5.35) < .55)[0]        # wheels in the kerbside water
            wet = W.SHOTS[0] if name == "KF3627" else int(a + gut[np.abs(gut + a - i).argmin()] + 1) if len(gut) and v[i] > 1.5 else None
            return dict(name=name, enter_frame=a + 1, peak_frame=i + 1, exit_frame=b + 1, side="R" if pan[i] > 0 else "L", speed_mps=round(float(v[i]), 2), splash_frame=wet, min_range_m=round(float(r[i]), 2))
    return None


def traffic(name, cam):
    """One vehicle for as long as it is within 45 m: how far, on which side, how fast, and how deep its tyres stand."""
    t = drive.track(name)
    r, pan = bearing(cam, t)
    mm = W.depth(t["rear"][:, 0], t["rear"][:, 1] - W.TRACK) * 1000
    return [dict(frame=i + 1, range_m=round(float(r[i]), 2), pan=round(float(pan[i]), 3), speed_mps=round(float(t["speed"][i]), 2), water_mm=round(float(mm[i]), 1)) for i in range(0, W.FRAMES, STRIDE) if r[i] < 45]


def door():
    """The timber door. It is latched again at close_end_frame."""
    D = W.DOOR
    return dict(open_start_frame=D["open_start"], open_peak_frame=D["open_peak"], open_settle_frame=D.get("open_settle", D["open_peak"] + SETTLE), close_start_frame=D["close_start"], close_end_frame=D["close_end"])


def seated():
    """Out of the armchair and back into it; boots_up_frames: the left and then the right boot is back on the footstool."""
    Q = W.SEAT
    out = dict(rise_start_frame=Q["rise"][0], standing_frame=Q["rise"][1], sit_start_frame=Q["sit"][0], settled_frame=Q["sit"][1])
    if "lift" in Q:
        out["boots_up_frames"] = [Q["lift"][-1][1], Q["lift"][1][1]]
    return out


def collect():
    p = gait.get()
    cam, spd = p["cam"], p["speed"]
    inside = cam[:, 0] * W.V[0] + cam[:, 1] * W.V[1] < -W.PORCH
    passes = [q for q in (passby(n, cam) for n in HEROES) if q]
    return dict(fps=W.FPS, frames=W.FRAMES, duration_s=W.FRAMES / W.FPS,
                clock=dict(first_frame=1, seconds="(frame - 1) / fps", sample_rate=RATE, samples_per_frame=RATE // W.FPS),
                hero_frames={**{f"interior_0{i + 1}": f for i, f in enumerate(W.INTERIOR)}, **{f"exterior_0{i + 1}": f for i, f in enumerate(W.SHOTS)}},
                door=door(), lookdown=dict(plant_frame=W.LOOKDOWN[0], release_frame=W.LOOKDOWN[1]), seated=seated(),
                footsteps=[dict(frame=int(f) + 1, side="L" if sd < 0 else "R", surface=gait.surface(x, y), pos=[round(float(v), 3) for v in (x, y, z)]) for f, sd, x, y, z in p["falls"]],
                vehicle_passbys=sorted(passes, key=lambda c: c["peak_frame"]),
                blinks=[dict(close_start_frame=a, closed_frame=a + c - 1, open_end_frame=min(W.FRAMES, a + c + h + o) if o else None) for a, c, h, o in W.BLINKS],
                camera_track=[dict(frame=i + 1, pos=[round(float(v), 4) for v in cam[i, :3]], heading_deg=round(float(cam[i, 3] % 360), 2), pitch_deg=round(float(cam[i, 4]), 2),
                                   speed_mps=round(float(spd[i]), 3), indoors=bool(inside[i])) for i in range(0, W.FRAMES, STRIDE)],
                traffic={n: traffic(n, cam) for n in (*drive.CARS, *drive.HEAVY)})


def export(path):
    out, tmp = collect(), f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w") as h:
            json.dump(out, h, indent=1, allow_nan=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return out


if __name__ == "__main__":
    o = export(sys.argv[1])
    print("[timeline]", len(o["footsteps"]), "footsteps,", len(o["vehicle_passbys"]), "pass-bys,", len(o["camera_track"]), "camera samples")
