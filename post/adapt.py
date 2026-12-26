"""Dark-adapted ocular exposure & pupil trajectory (`core/eye.json`) from `core/luminance.json` and `core/camera.json`.
Models realistic human dark/light adaptation:
- Dim warm apartment (~+0.85 EV, dilated ~5.8mm pupil)
- Brief dazzle/adaptation transition when opening door into bright neon night (~0.8s lag)
- Outdoor neon street & wet reflections (~-0.30 EV, pupil ~4.4mm)
- Smooth re-adaptation returning indoors (~1.8s lag)
"""
import os, sys, json, math
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build_eye_curve():
    cam_path = os.path.join(ROOT, "core", "camera.json")
    with open(cam_path) as fp:
        cam = json.load(fp)["data"]
    n = len(cam)

    # Optional measured scene luminance table from LIGHT/assembled EXR probe
    lum_path = os.path.join(ROOT, "core", "luminance.json")
    measured = {}
    if os.path.exists(lum_path):
        try:
            with open(lum_path) as fp:
                lj = json.load(fp)
            if "frames" in lj and isinstance(lj["frames"], dict):
                measured = {int(k): float(v) for k, v in lj["frames"].items()}
        except Exception:
            pass

    target_ev = np.zeros(n, dtype=np.float64)
    if len(measured) >= 4:
        ks = sorted(measured.keys())
        vs = [measured[k] for k in ks]
        target_ev = np.interp(np.arange(1, n + 1), ks, vs)
    else:
        for i, row in enumerate(cam):
            target_ev[i] = float(row[9])

    # Asymmetric ocular adaptation filter: brighter light adapts faster (~0.9s), darker adapts slower (~2.2s)
    ev = np.zeros(n, dtype=np.float64)
    ev[0] = target_ev[0]
    dt = 1.0 / 30.0
    for i in range(1, n):
        diff = target_ev[i] - ev[i - 1]
        tau = 0.85 if diff < 0 else 2.0  # lower EV = brighter scene -> faster constriction
        alpha = 1.0 - math.exp(-dt / tau)
        ev[i] = ev[i - 1] + alpha * diff

    lag = np.clip(ev - target_ev, -1.5, 2.5)  # positive lag = eye still bright-adapted (brief dazzle)
    # Crisp street-photography pupil diameter (mm): ~1.40-1.60mm outdoors/doorway (f/12-f/16 sharp foreground pier + deep street),
    # widening gently to ~1.85-2.10mm indoors so Doorway Reveal (f0385) keeps #408/mailboxes/green door razor-sharp (<=1.65mm).
    pupil_mm = np.clip(1.42 + 0.45 * (ev - (-0.2)), 1.32, 2.25)

    out = {
        "frames": n,
        "ev": [round(float(x), 4) for x in ev],
        "target_ev": [round(float(x), 4) for x in target_ev],
        "lag": [round(float(x), 4) for x in lag],
        "pupil_mm": [round(float(x), 3) for x in pupil_mm],
    }
    out_path = os.path.join(ROOT, "core", "eye.json")
    with open(out_path, "w") as fp:
        json.dump(out, fp)
    print(f"Wrote {out_path}: ev [{ev.min():+.2f}, {ev.max():+.2f}], pupil [{pupil_mm.min():.1f}, {pupil_mm.max():.1f}] mm", flush=True)
    return out


def state(frame):
    """Returns per-frame state dict for post/eye.finish()."""
    if not hasattr(state, "_cache"):
        with open(os.path.join(ROOT, "core", "camera.json")) as fp:
            cam = json.load(fp)["data"]
        ej_path = os.path.join(ROOT, "core", "eye.json")
        if not os.path.exists(ej_path):
            build_eye_curve()
        with open(ej_path) as fp:
            ej = json.load(fp)
        state._cache = (cam, ej)
    cam, ej = state._cache
    idx = max(0, min(len(cam) - 1, int(frame) - 1))
    row = cam[idx]
    return dict(
        frame=int(frame),
        hfov=float(row[7]),
        ev=float(ej["ev"][idx]),
        blink=float(row[10]),
        over=max(0.0, float(ej["lag"][idx])),
    )


if __name__ == "__main__":
    build_eye_curve()
