"""Is every patch of micropolygon relief really in the picture?

Cycles dices these objects at render time and can lose one without a word (R12: the broken brick was missing from Shot 06 while its cage was in
order and the same frame had rendered well an hour before). So the picture itself is asked. The five objects carry a pass index, every EXR stores
it per pixel, and wherever a ray from the camera meets the cage of a patch first, the pixel must bear that patch's number at that patch's depth.
render/shoot.py asks after every frame and renders it again if the answer is no; checks/audit.py asks the finished stills.

Scene.ray_cast walks all 45,000 to 65,000 instances of the street for every ray, 11 to 16 ms each. class Rays looks through their boxes first and casts at the few that are in the way, nearest first: the
same answers in a tenth of the time. HK_PATCHES_REF=1 asks Scene.ray_cast itself, ray by ray as ever.
"""
import os
import numpy as np
from core.pass_schema import DICED, DICED_INDEX, PASS_SCHEMA_VERSION      # noqa: F401  core/geo.py and checks/audit.py take DICED from here

COPIES = ("BEADS_",)                                          # carriers of the drops on a cab: with the drops off, as they are for the viewport, each is an exact second copy of its coachwork
THROUGH = ("ROAD_water", "RAIN", "SPRAY", "BEADS")           # clear water does not hide what lies under it, neither from the eye nor from the index pass, when one looks down into it
MUST = {540: ("ROAD_asphalt", "KERB_hero", "DOOR_paint"), 744: ("ROAD_asphalt", "KERB_hero"), 1060: ("ROAD_asphalt",), 1150: ("ROAD_asphalt", "KERB_hero"), 1260: ("ROAD_asphalt", "HOME_spall"),
        470: ("ROAD_asphalt", "KERB_hero", "DOOR_paint"), 355: ("DOOR_paint", "INT_tabletop"), 420: ("DOOR_paint",), 78: ("INT_tabletop",), 906: ()}      # the sheets every still has to show; one that cannot be asked about counts as missing
SHARE, LEAST = .93, 40                                        # rain, spray and hair in front of single points are no reason for a new frame


def candidates(s, n):
    """For one patch after the other: (name, points of its cage, pixel x, pixel y, depth, the n of them to ask about) at the current frame."""
    dg = s.view_layers[0].depsgraph
    cam = s.camera.evaluated_get(dg)
    M = np.array(cam.matrix_world.normalized())
    w, h = s.render.resolution_x * s.render.resolution_percentage // 100, s.render.resolution_y * s.render.resolution_percentage // 100
    f = cam.data.lens / cam.data.sensor_width * w
    shift_x, shift_y = cam.data.shift_x, cam.data.shift_y
    cur = s.frame_current
    sh = s.render.motion_blur_shutter * .5 if s.render.use_motion_blur else 0.0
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
        x, y = w / 2 + q[:, 0] / z * f - shift_x * w, h / 2 - q[:, 1] / z * f + shift_y * w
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
                x2, y2 = w / 2 + q2[:, 0] / z2 * f - shift_x * w, h / 2 - q2[:, 1] / z2 * f + shift_y * w
                vis &= (cos > .24) & (np.hypot(x2 - x, y2 - y) <= 2.5)
        ok = np.nonzero((-q[:, 2] > .05) & (-q[:, 2] < 25) & (x > 3) & (x < w - 3) & (y > 3) & (y < h - 3) & vis)[0]
        yield name, p, x, y, z, np.random.default_rng(7).permutation(ok)[:n]


class Rays:
    """Scene.ray_cast at the frame that is current when this is made: every instance of the depsgraph, those that move with the rest, its box in world space; then the exact ray of Blender at each box that is
    hit, nearest first. Good until the next frame_set.

    Where two objects lie within the rounding of a float of each other (the edge of a puddle: one ray in tens of thousands) there is no telling from here which of them Scene.ray_cast takes, so it is asked.
    The COPIES are left out altogether. Nothing but the order of the view layer keeps Scene.ray_cast from meeting the copy before the coachwork, taking it for water by its name, and stepping .6 mm on,
    through both, to a road that no picture shows. Cycles never sees that second body: it has the drops there instead, and they hide nothing (THROUGH)."""
    def __init__(self, s, dg):
        self.scene, self.dg, self.asked = s, dg, 0
        self.shapes, self.items, self.trees, self.inverse, box = {}, [], {}, {}, []
        for i in dg.object_instances:
            o = i.object
            if o.type != "MESH" or o.data is None:            # a curve or a text comes as the mesh that stands for it
                continue
            og = o.original
            k = og.as_pointer(), o.data.as_pointer()
            if k not in self.shapes:
                e = og.evaluated_get(dg)
                own = e.type == "MESH" and e.data is not None and e.data.as_pointer() == k[1]      # if not, geometry nodes made this mesh, and no object can be asked for it
                self.shapes[k] = None if og.name.startswith(COPIES) else (e if own else None, o.data, len(box), og.name)
                box.append([tuple(c) for c in o.bound_box])
            if self.shapes[k] is None:
                continue
            self.items.append((k, i.matrix_world.copy()))
        m = np.array([q for _, q in self.items], np.float64).reshape(-1, 4, 4)
        b = np.array(box, np.float64).reshape(-1, 8, 3)[[self.shapes[k][2] for k, _ in self.items]]
        b = np.einsum("nij,nkj->nki", m[:, :3, :3], b) + m[:, None, :3, 3]
        self.lo, self.hi = (b.min(1) - 1e-4).T.copy(), (b.max(1) + 1e-4).T.copy()      # x, y and z apart: fewer passes over memory
        self.pad = np.empty((4, len(self.items)))             # scratch rows, the same for every ray

    def tree(self, k):
        """The triangles Blender itself cuts the mesh into, for a mesh that belongs to no object."""
        if k not in self.trees:
            from mathutils.bvhtree import BVHTree
            me = self.shapes[k][1]
            me.calc_loop_triangles()
            v, t = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
            me.vertices.foreach_get("co", v); me.loop_triangles.foreach_get("vertices", t)
            self.trees[k] = BVHTree.FromPolygons(v.reshape(-1, 3).tolist(), t.reshape(-1, 3).tolist(), all_triangles=True)
        return self.trees[k]

    def cast(self, o, d):
        """(hit, where, name of the object)"""
        near, far, u, w = self.pad
        near.fill(-np.inf); far.fill(np.inf)
        for a in range(3):
            v = 1 / (d[a] if abs(d[a]) > 1e-12 else 1e-12)
            enter, leave = (self.lo[a], self.hi[a]) if v > 0 else (self.hi[a], self.lo[a])
            np.subtract(enter, o[a], out=u); np.multiply(u, v, out=u); np.maximum(near, u, out=near)
            np.subtract(leave, o[a], out=w); np.multiply(w, v, out=w); np.minimum(far, w, out=far)
        c = np.nonzero((far >= near) & (far >= 0))[0]
        found, best = [], np.inf
        for j in c[np.argsort(near[c])].tolist():
            if near[j] > best + 1e-4:
                break
            k, m = self.items[j]
            if j not in self.inverse:
                q = m.inverted_safe()
                self.inverse[j] = q, q.to_3x3()
            q, turn = self.inverse[j]
            e, _, _, called = self.shapes[k]
            if e is not None:
                hit, p, _, _ = e.ray_cast(q @ o, turn @ d)
            else:
                p = self.tree(k).ray_cast(q @ o, turn @ d)[0]
                hit = p is not None
            if hit:
                p = m @ p
                found.append(((p - o).length, called, p))
                best = min(best, found[-1][0])
        if not found:
            return False, None, None
        t, name, at = min(found, key=lambda q: q[0])
        if any(n != name and q < t + 1e-6 * (1 + t) for q, n, _ in found):
            self.asked += 1
            _, p, _, _, ob, _ = self.scene.ray_cast(self.dg, o, d)
            if ob is not None and not ob.name.startswith(COPIES):
                name, at = ob.name, p
        return True, at, name


def expected(s, n=500):
    """{patch: [(pixel x, pixel y, depth)]} for points of its cage that nothing hides at the current frame."""
    from mathutils import Vector
    eye = s.camera.evaluated_get(s.view_layers[0].depsgraph).matrix_world.translation.copy()
    asked = candidates(s, n)
    if os.environ.get("HK_PATCHES_REF") == "1":
        def cast(o, d):
            hit, at, _, _, ob, _ = s.ray_cast(s.view_layers[0].depsgraph, o, d)
            return hit, at, ob.name if hit else None
    else:
        asked = list(asked)                                   # the door leaf turns the clock forward and back again: every such step first, then one set of boxes for all rays
        cast = Rays(s, s.view_layers[0].depsgraph).cast if any(len(q[-1]) for q in asked) else None
    out = {}
    for name, p, x, y, z, pick in asked:
        rows = []
        for i in pick:
            d, o_ = (Vector(p[i]) - eye).normalized(), eye
            for _ in range(24):
                hit, at, met = cast(o_, d)
                if not hit or not met.startswith(THROUGH) or (met == "ROAD_water" and d.z > -.6):      # at a low angle water is a mirror and hides its bed
                    break
                o_ = at + d * .0006
            if hit and met == name and (at - Vector(p[i])).length < .02:
                rows.append((int(x[i]), int(y[i]), float(z[i])))
        out[name] = rows
    return out


def decode(path):
    """One reading of an EXR for everything that is asked of it here: {"rgb": combined picture, "depth", "index": object index}. Raises if a part cannot be read or is not there."""
    import OpenImageIO as oiio
    f, ch, n = oiio.ImageInput.open(path), {}, 0
    if f is None:
        raise IOError(f"{path}: {oiio.geterror()}")
    try:
        while f.seek_subimage(n, 0):
            sp = f.spec()
            if not all("Noisy" in c for c in sp.channelnames):
                a = f.read_image(n, 0, 0, sp.nchannels, oiio.FLOAT)
                if a is None:
                    raise IOError(f"{path}: {f.geterror()}")
                ch.update({c: a[..., k] for k, c in enumerate(sp.channelnames)})
            n += 1
    finally:
        f.close()
    pick = lambda *keys: next((ch[c] for key in keys for c in ch if key in c), None)
    got = dict(depth=pick("Depth"), index=pick("IndexOB", "Object Index"))
    rgb = [pick(f"Combined.{c}") for c in "RGB"]
    if any(a is None for a in (*rgb, *got.values())):
        raise IOError(f"{path}: a pass is missing, there are {sorted(ch)}")
    return dict(got, rgb=np.stack(rgb, -1))


def sound(got, size):
    """True when a decoded frame has the wanted (h, w), a finite picture and no NaN in its depth: the rule of post/grade.py read()."""
    return got["rgb"].shape[:2] == tuple(size) and bool(np.isfinite(got["rgb"]).all()) and not np.isnan(got["depth"]).any()


def covered(frame, want):
    """{patch: (points asked, share that shows the patch where it belongs)}, only for patches with enough points in view. `frame` is an EXR or what decode() made of one."""
    got = frame if isinstance(frame, dict) else decode(frame)
    ix, z = got["index"], got["depth"]
    out = {}
    for name, rows in want.items():
        if len(rows) < LEAST:
            continue
        x, y, d = np.array(rows).T
        x, y = x.astype(int), y.astype(int)
        good = np.zeros(len(d), bool)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                good |= (np.abs(ix[y + a, x + b] - DICED_INDEX[name]) < .5) & (np.abs(z[y + a, x + b] - d) < .05 + .02 * d)
        out[name] = (len(d), round(float(good.mean()), 3))
    return out


def missing(cov, frame=None):
    return [f"{k}: only {s:.0%} of {n} points" for k, (n, s) in cov.items() if s < SHARE] + [f"{k}: nowhere to be seen" for k in MUST.get(frame, ()) if k not in cov]
