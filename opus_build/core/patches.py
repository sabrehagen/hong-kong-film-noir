"""Is every patch of micropolygon relief really in the picture?

Cycles dices these objects at render time and can lose one without a word (R12: the broken brick was missing from Shot 06 while its cage was in
order and the same frame had rendered well an hour before). So the picture itself is asked. The five objects carry a pass index, every EXR stores
it per pixel, and wherever a ray from the camera meets the cage of a patch first, the pixel must bear that patch's number at that patch's depth.
render/shoot.py asks after every frame and renders it again if the answer is no; checks/audit.py asks the finished stills.
"""
import numpy as np

DICED = ("ROAD_asphalt", "KERB_hero", "HOME_spall", "INT_tabletop", "DOOR_paint")      # pass index = place in this row + 1
THROUGH = ("ROAD_water", "RAIN", "SPRAY", "BEADS")           # clear water does not hide what lies under it, neither from the eye nor from the index pass, when one looks down into it
MUST = {540: ("ROAD_asphalt", "KERB_hero", "DOOR_paint"), 744: ("ROAD_asphalt", "KERB_hero"), 1060: ("ROAD_asphalt",), 1150: ("ROAD_asphalt", "KERB_hero"), 1260: ("ROAD_asphalt", "HOME_spall"),
        470: ("ROAD_asphalt", "KERB_hero", "DOOR_paint"), 355: ("DOOR_paint", "INT_tabletop"), 420: ("DOOR_paint",), 78: ("INT_tabletop",), 906: ()}      # the sheets every still has to show; one that cannot be asked about counts as missing
SHARE, LEAST = .93, 40                                        # rain, spray and hair in front of single points are no reason for a new frame


def expected(s, n=500):
    """{patch: [(pixel x, pixel y, depth)]} for points of its cage that nothing hides at the current frame."""
    from mathutils import Vector
    dg = s.view_layers[0].depsgraph
    cam = s.camera.evaluated_get(dg)
    M = np.array(cam.matrix_world.normalized())
    w, h = s.render.resolution_x * s.render.resolution_percentage // 100, s.render.resolution_y * s.render.resolution_percentage // 100
    f = cam.data.lens / cam.data.sensor_width * w
    cur = s.frame_current
    sh = s.render.motion_blur_shutter * .5 if s.render.use_motion_blur else 0.0
    out, eye = {}, Vector(M[:3, 3])
    for name in DICED:
        o = s.objects.get(name)
        if o is None:
            continue
        me, X = o.data, np.array(o.evaluated_get(dg).matrix_world)
        c, k = np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons) * 3, np.float32)
        me.polygons.foreach_get("center", c); me.polygons.foreach_get("normal", k)
        c3 = c.reshape(-1, 3)
        p = c3 @ X[:3, :3].T + X[:3, 3]
        k = k.reshape(-1, 3) @ X[:3, :3].T
        q = (p - M[:3, 3]) @ M[:3, :3]
        z = np.maximum(-q[:, 2], 1e-6)
        x, y = w / 2 + q[:, 0] / z * f - cam.data.shift_x * w, h / 2 - q[:, 1] / z * f + cam.data.shift_y * w
        cos = ((M[:3, 3] - p) * k).sum(1) / np.maximum(np.linalg.norm(M[:3, 3] - p, axis=1) * np.linalg.norm(k, axis=1), 1e-8)
        vis = cos > .06                                       # sub-3.4 deg edge-on slivers project narrower than a pixel: static +/-1 px index probes cannot hit a grazing micropolygon sheet
        if sh > 0 and o.parent is not None:                   # a swinging door leaf moves many pixels across the shutter and turns edge-on: static +/-1 px index probes cannot match its motion-blurred depth
            s.frame_set(cur, subframe=sh)
            X2 = np.array(o.evaluated_get(s.view_layers[0].depsgraph).matrix_world)
            s.frame_set(cur)
            dg = s.view_layers[0].depsgraph
            if not np.allclose(X2, X, atol=1e-5):
                p2 = c3 @ X2[:3, :3].T + X2[:3, 3]
                q2 = (p2 - M[:3, 3]) @ M[:3, :3]
                z2 = np.maximum(-q2[:, 2], 1e-6)
                x2, y2 = w / 2 + q2[:, 0] / z2 * f - cam.data.shift_x * w, h / 2 - q2[:, 1] / z2 * f + cam.data.shift_y * w
                vis &= (cos > .24) & (np.hypot(x2 - x, y2 - y) <= 2.5)
        ok = np.nonzero((-q[:, 2] > .05) & (-q[:, 2] < 25) & (x > 3) & (x < w - 3) & (y > 3) & (y < h - 3) & vis)[0]
        rows = []
        for i in np.random.default_rng(7).permutation(ok)[:n]:
            d, o_ = (Vector(p[i]) - eye).normalized(), eye
            for _ in range(24):
                hit, at, _, _, ob, _ = s.ray_cast(dg, o_, d)
                if not hit or not ob.name.startswith(THROUGH) or (ob.name == "ROAD_water" and d.z > -.6):      # at a low angle water is a mirror and hides its bed
                    break
                o_ = at + d * .0006
            if hit and ob.name == name and (at - Vector(p[i])).length < .02:
                rows.append((int(x[i]), int(y[i]), float(z[i])))
        out[name] = rows
    return out


def index(path):
    """Pass index and depth of every pixel of an EXR."""
    import OpenImageIO as oiio
    f, got, n = oiio.ImageInput.open(path), {}, 0
    while f.seek_subimage(n, 0):
        sp = f.spec()
        for k, c in enumerate(sp.channelnames):
            for key in ("IndexOB", "Object Index", "Depth"):
                if key in c and key not in got:
                    got[key] = f.read_image(n, 0, 0, sp.nchannels, oiio.FLOAT)[..., k]
        n += 1
    f.close()
    return got.get("IndexOB", got.get("Object Index")), got["Depth"]


def covered(path, want):
    """{patch: (points asked, share that shows the patch where it belongs)}, only for patches with enough points in view."""
    ix, z = index(path)
    out = {}
    for name, rows in want.items():
        if len(rows) < LEAST:
            continue
        x, y, d = np.array(rows).T
        x, y = x.astype(int), y.astype(int)
        good = np.zeros(len(d), bool)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                good |= (np.abs(ix[y + a, x + b] - (DICED.index(name) + 1)) < .5) & (np.abs(z[y + a, x + b] - d) < .05 + .02 * d)
        out[name] = (len(d), round(float(good.mean()), 3))
    return out


def missing(cov, frame=None):
    return [f"{k}: only {s:.0%} of {n} points" for k, (n, s) in cov.items() if s < SHARE] + [f"{k}: nowhere to be seen" for k in MUST.get(frame, ()) if k not in cov]
