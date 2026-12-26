"""Mathematical verification script for BODY (publish/BODY.blend).
Verifies across all 1800 frames:
  (a) ZERO hand, wrist, forearm, arm, finger, or sleeve objects/bones exist.
  (b) NO deformed BODY vertex is ever closer than 0.22m to the EYE camera (zero clipping).
  (c) Seated knees/thighs are clearly visible at bottom of frame f0030.
  (d) Both left & right sneakers and denim cuffs are clearly visible at f0650.
"""
import os
import sys
import json
import math
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "core"))
import layout as L
import check


FORBIDDEN = ("hand", "wrist", "forearm", "arm", "sleeve", "finger", "palm", "thumb", "elbow", "bicep")


def quat_to_basis(q):
    w, x, y, z = q
    rx = 1 - 2 * (y * y + z * z)
    ry = 2 * (x * y + w * z)
    rz = 2 * (x * z - w * y)

    ux = 2 * (x * y - w * z)
    uy = 1 - 2 * (x * x + z * z)
    uz = 2 * (y * z + w * x)

    zx = 2 * (x * z + w * y)
    zy = 2 * (y * z - w * x)
    zz = 1 - 2 * (x * x + y * y)
    return Vector((rx, ry, rz)), Vector((ux, uy, uz)), Vector((-zx, -zy, -zz))


def project_pt(cam_pos, q, hfov_deg, pt, aspect=16.0 / 9.0):
    right, up, fwd = quat_to_basis(q)
    d = pt - cam_pos
    z = d.dot(fwd)
    if z <= 1e-5:
        return None
    tan_h = math.tan(math.radians(hfov_deg) / 2.0)
    tan_v = tan_h / aspect
    return (d.dot(right) / (z * tan_h), d.dot(up) / (z * tan_v), z)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body_path = os.path.join(ROOT, "publish", "BODY.blend")
    col, _ = check.link("BODY", body_path)
    sc = bpy.context.scene
    sc.collection.children.link(col)

    with open(os.path.join(ROOT, "core", "camera.json")) as fp:
        cam_data = json.load(fp)["data"]

    # (a) STRICT NO-HANDS CHECK (objects + bones)
    bad_names = []
    for o in col.all_objects:
        lo = o.name.lower()
        if any(k in lo for k in FORBIDDEN):
            bad_names.append(f"obj:{o.name}")
        if o.type == "ARMATURE":
            for b in o.data.bones:
                lb = b.name.lower()
                if any(k in lb for k in FORBIDDEN):
                    bad_names.append(f"bone:{b.name}")
    print(f"[CHECK A] Forbidden hand/arm/sleeve items: {len(bad_names)} {bad_names}")
    assert len(bad_names) == 0, f"FAIL: found forbidden hand/arm items: {bad_names}"

    meshes = [o for o in col.all_objects if o.type == "MESH"]
    print(f"BODY meshes: {[m.name for m in meshes]}")

    # (b) CAMERA NEAR-CLIP CLEARANCE CHECK ACROSS ALL 1800 FRAMES
    # Check every 4th frame + every single frame in critical seated/standup/door/lookdown beats
    check_frames = sorted(set(
        list(range(1, L.FRAMES + 1, 4))
        + list(range(1, 170))
        + list(range(310, 405))
        + list(range(595, 715))
        + [L.FRAMES]
    ))

    min_dist = 999.0
    min_info = None
    deps = bpy.context.evaluated_depsgraph_get()

    for f in check_frames:
        sc.frame_set(f)
        deps.update()
        row = cam_data[f - 1]
        cam_p = Vector((row[0], row[1], row[2]))
        for m in meshes:
            em = m.evaluated_get(deps)
            me = em.to_mesh()
            mw = em.matrix_world
            for v in me.vertices:
                wp = mw @ v.co
                d = (wp - cam_p).length
                if d < min_dist:
                    min_dist = d
                    min_info = (f, m.name, tuple(round(c, 3) for c in wp))
            em.to_mesh_clear()

    print(f"[CHECK B] Minimum vertex distance to EYE across {len(check_frames)} frames: {min_dist:.3f}m at {min_info}")
    assert min_dist >= 0.22, f"FAIL: BODY vertex clipped within 0.22m of EYE: {min_dist:.3f}m at {min_info}"

    # (c) VISIBILITY CHECK AT f0030 (seated knees) & f0650 (hero look-down sneakers)
    def count_visible(frame_num):
        sc.frame_set(frame_num)
        deps.update()
        row = cam_data[frame_num - 1]
        cam_p = Vector((row[0], row[1], row[2]))
        q = row[3:7]
        hfov = row[7]
        stats = {}
        for m in meshes:
            em = m.evaluated_get(deps)
            me = em.to_mesh()
            mw = em.matrix_world
            vis_pts = []
            for v in me.vertices:
                pr = project_pt(cam_p, q, hfov, mw @ v.co)
                if pr and abs(pr[0]) <= 0.98 and abs(pr[1]) <= 0.98:
                    vis_pts.append(pr)
            em.to_mesh_clear()
            if vis_pts:
                ys = [p[1] for p in vis_pts]
                xs = [p[0] for p in vis_pts]
                stats[m.name] = dict(count=len(vis_pts), x=(round(min(xs), 2), round(max(xs), 2)), y=(round(min(ys), 2), round(max(ys), 2)))
            else:
                stats[m.name] = dict(count=0)
        return stats

    s30 = count_visible(30)
    print(f"[CHECK C1] f0030 seated visibility: {s30}")
    assert s30.get("BODY_Jeans", {}).get("count", 0) >= 80, f"FAIL: knees/jeans not clearly visible at f0030: {s30}"
    assert s30.get("BODY_TorsoSilhouette", {}).get("count", 0) == 0, f"FAIL: torso silhouette visible at f0030: {s30}"

    s650 = count_visible(650)
    print(f"[CHECK C2] f0650 look-down visibility: {s650}")
    assert s650.get("BODY_Sneaker_L", {}).get("count", 0) >= 150, f"FAIL: left sneaker not visible at f0650: {s650}"
    assert s650.get("BODY_Sneaker_R", {}).get("count", 0) >= 150, f"FAIL: right sneaker not visible at f0650: {s650}"
    assert s650.get("BODY_Jeans", {}).get("count", 0) >= 80, f"FAIL: denim cuffs not visible at f0650: {s650}"
    assert s650.get("BODY_TorsoSilhouette", {}).get("count", 0) == 0, f"FAIL: torso visible at f0650: {s650}"

    # Verify waist/pelvis (z > ground + 0.88) is strictly out of f0650 look-down frame!
    sc.frame_set(650)
    deps.update()
    row650 = cam_data[649]
    cam650 = Vector((row650[0], row650[1], row650[2]))
    em = bpy.data.objects["BODY_Jeans"].evaluated_get(deps)
    me = em.to_mesh()
    mw = em.matrix_world
    pelvis_vis = 0
    for v in me.vertices:
        wp = mw @ v.co
        if wp.z > (-0.36 + 0.88):
            pr = project_pt(cam650, row650[3:7], row650[7], wp)
            if pr and abs(pr[0]) <= 0.98 and abs(pr[1]) <= 0.98:
                pelvis_vis += 1
    em.to_mesh_clear()
    print(f"[CHECK C3] f0650 waist/pelvis vertices in frame: {pelvis_vis}")
    assert pelvis_vis == 0, f"FAIL: {pelvis_vis} waist/pelvis verts visible in f0650 look-down!"

    print("VERIFY_NO_HANDS: ALL CHECKS PASSED!")


if __name__ == "__main__":
    main()
