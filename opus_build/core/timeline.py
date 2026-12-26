"""stills/<round>/camera_timeline.json for the sound team: beats, door, footsteps,
passing vehicles and the camera track, all read from the same plans the scene uses."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from core import drive, gait, world as W


def export(path):
    p = gait.get()
    cam, spd = p["cam"], p["speed"]
    inside = lambda q: q[0] * W.V[0] + q[1] * W.V[1] < -W.PORCH
    steps = [dict(frame=int(f) + 1, side="L" if sd < 0 else "R", surface=gait.surface(x, y), pos=[round(float(v), 3) for v in (x, y, z)]) for f, sd, x, y, z in p["falls"]]
    cars = []
    for n in list(drive.CARS) + list(drive.HEAVY):
        t = drive.track(n)
        d = np.stack([t["x"], t["y"]], 1) - cam[:, :2]
        r = np.hypot(*d.T)
        h = np.radians(cam[:, 3])
        for i in range(1, len(r) - 1):                        # local minima of range, closer than 12 m and actually moving
            if r[i] <= r[max(0, i - 25):i + 26].min() and r[i] < 12 and t["speed"][i] > .6:
                a = b = i
                while a > 0 and r[a - 1] < 20 and t["speed"][a - 1] > .2: a -= 1
                while b < len(r) - 1 and r[b + 1] < 20 and t["speed"][b + 1] > .2: b += 1
                rel = math.sin(h[i]) * d[i, 0] - math.cos(h[i]) * d[i, 1]      # + = right of the listener
                gut = np.where(np.abs(t["y"][a:b + 1] - 5.35) < .55)[0]        # wheels in the kerbside water
                cars.append(dict(name=n, enter_frame=a + 1, peak_frame=i + 1, exit_frame=b + 1, side="R" if rel > 0 else "L", speed_mps=round(float(t["speed"][i]), 2),
                                 splash_frame=W.SHOTS[0] if n == "KF3627" else int(a + gut[np.abs(gut + a - i).argmin()] + 1) if len(gut) and t["speed"][i] > 1.5 else None, min_range_m=round(float(r[i]), 2)))
                break
    D = W.DOOR
    out = dict(fps=W.FPS, frames=W.FRAMES, duration_s=W.FRAMES / W.FPS,
               hero_frames={**{f"interior_0{i + 1}": f for i, f in enumerate(W.INTERIOR)}, **{f"exterior_0{i + 1}": f for i, f in enumerate(W.SHOTS)}},
               door=dict(open_start_frame=D["open_start"], open_peak_frame=D["open_peak"], close_start_frame=D["close_start"], close_end_frame=D["close_end"]),
               lookdown=dict(plant_frame=W.LOOKDOWN[0], release_frame=W.LOOKDOWN[1]), seated=dict(rise_start_frame=W.SEAT["rise"][0], standing_frame=W.SEAT["rise"][1], sit_start_frame=W.SEAT["sit"][0]), footsteps=steps, vehicle_passbys=sorted(cars, key=lambda c: c["peak_frame"]),
               blinks=[dict(close_start_frame=a, closed_frame=a + c - 1, open_end_frame=min(W.FRAMES, a + c + h + o) if o else None) for a, c, h, o in W.BLINKS],
               camera_track=[dict(frame=f, pos=[round(float(v), 4) for v in cam[f - 1, :3]], heading_deg=round(float(cam[f - 1, 3] % 360), 2), pitch_deg=round(float(cam[f - 1, 4]), 2),
                                  speed_mps=round(float(spd[f - 1]), 3), indoors=bool(inside(cam[f - 1]))) for f in range(1, W.FRAMES + 1, 5)])
    h = np.radians(cam[:, 3])                                  # every vehicle, continuously: how far, how fast, on which side, and how deep its tyres stand
    out["traffic"] = {n: [dict(frame=f, range_m=round(float(q[0]), 2), pan=round(float(q[1]), 3), speed_mps=round(float(q[2]), 2), water_mm=round(float(q[3]) * 1000, 1)) for f, q in zip(range(1, W.FRAMES + 1, 5), Q[::5]) if q[0] < 45]
                      for n in list(drive.CARS) + list(drive.HEAVY) for t in (drive.track(n),) for d in (np.stack([t["x"], t["y"]], 1) - cam[:, :2],) for rg in (np.maximum(np.hypot(*d.T), 1e-3),)
                      for Q in (np.stack([rg, (np.sin(h) * d[:, 0] - np.cos(h) * d[:, 1]) / rg, t["speed"], W.depth(t["rear"][:, 0], t["rear"][:, 1] - drive.W.TRACK)], 1),)}
    tmp = path + ".tmp"
    json.dump(out, open(tmp, "w"), indent=1)
    os.replace(tmp, path)
    return out


if __name__ == "__main__":
    o = export(sys.argv[1])
    print("[timeline]", len(o["footsteps"]), "footsteps,", len(o["vehicle_passbys"]), "pass-bys,", len(o["camera_track"]), "camera samples")
