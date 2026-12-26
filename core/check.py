"""Validates publish/<AREA>.blend files (and full assembled scene budgets) and provides link() for core/assemble.py."""
import bpy, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def link(area, path):
    """Links collection <area> (and World if area == 'LIGHT') from path."""
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        if area not in src.collections:
            raise ValueError(f"Collection '{area}' not found in {path} (found: {src.collections})")
        dst.collections = [area]
        if area == "LIGHT" and src.worlds:
            dst.worlds = [src.worlds[0]]
    col = bpy.data.collections[area]
    world = bpy.data.worlds[0] if (area == "LIGHT" and bpy.data.worlds) else None
    return col, world


def count_ao_nodes_recursive(node_tree, visited=None):
    """Recursively count ShaderNodeAmbientOcclusion nodes across top-level trees AND nested node groups."""
    if node_tree is None:
        return 0
    if visited is None:
        visited = set()
    key = node_tree.as_pointer()
    if key in visited:
        return 0
    visited.add(key)
    cnt = 0
    for n in node_tree.nodes:
        if n.type == "AMBIENT_OCCLUSION":
            cnt += 1
        elif n.type == "GROUP" and getattr(n, "node_tree", None) is not None:
            cnt += count_ao_nodes_recursive(n.node_tree, visited)
    return cnt


def collect_materials(obs):
    """Collect materials across ALL renderable object types (MESH, CURVE, FONT, SURFACE, META)."""
    mats = set()
    for o in obs:
        if o.type in ("MESH", "CURVE", "FONT", "SURFACE", "META"):
            for ms in o.material_slots:
                if ms.material:
                    mats.add(ms.material)
    return mats


def check_assembled_scene():
    """Validate aggregate scene-wide budgets across the full assembled scene."""
    sys.path.insert(0, os.path.join(ROOT, "core"))
    import assemble
    sc, _ = assemble.build()
    obs = list(sc.objects)
    mats = collect_materials(obs)
    lights = [o for o in obs if o.type == "LIGHT"]
    diff_only = [o for o in lights if o.visible_diffuse and not o.visible_glossy]
    ao_nodes = sum(count_ao_nodes_recursive(m.node_tree) for m in mats if m.node_tree)
    print(
        f"CHECK SCENE: {len(obs)} objects, {len(mats)} mats (mesh+curve+font), "
        f"{len(lights)} lights ({len(diff_only)} diffuse-only), shader_ao={ao_nodes}"
    )
    fails = []
    if ao_nodes > 0:
        fails.append(f"scene-wide shader_ao={ao_nodes} (must be 0)")
    if len(lights) > 55:
        fails.append(f"scene-wide light budget exceeded: {len(lights)} > 55")
    if len(diff_only) > 8:
        fails.append(f"scene-wide diffuse-only light budget exceeded: {len(diff_only)} > 8")
    if len(mats) > 450:
        fails.append(f"scene-wide material budget exceeded: {len(mats)} > 450")
    if fails:
        for f in fails:
            print("  FAIL:", f)
        sys.exit(1)
    print("CHECK SCENE: PASS")


def main():
    av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not av:
        sys.exit("usage: check.py -- AREA [path.blend] | --scene")
    if av[0] == "--scene":
        check_assembled_scene()
        return
    area = av[0]
    path = av[1] if len(av) > 1 else os.path.join(ROOT, "publish", f"{area}.blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, world = link(area, path)
    bpy.context.scene.collection.children.link(col)
    obs = list(col.all_objects)
    cams = [o.name for o in obs if o.type == "CAMERA"]
    suns = [o.name for o in obs if o.type == "LIGHT" and o.data.type == "SUN" and area != "LIGHT"]
    miss = []
    for im in bpy.data.images:
        if im.source in ("FILE", "SEQUENCE", "MOVIE") and im.users and not im.packed_file:
            p = bpy.path.abspath(im.filepath, library=im.library)
            if not os.path.isfile(p):
                miss.append(f"{im.name}->{im.filepath}")
    tris = sum(len(o.data.polygons) for o in obs if o.type == "MESH" and o.data)
    meshes = [o for o in obs if o.type == "MESH" and o.data]
    uniq_meshes = len(set(o.data for o in meshes))
    lights = [o for o in obs if o.type == "LIGHT"]
    drivers = sum(len(o.animation_data.drivers) for o in obs if o.animation_data)
    mats = collect_materials(obs)
    ao_nodes = sum(count_ao_nodes_recursive(m.node_tree) for m in mats if m.node_tree)
    size_mb = os.path.getsize(path) / 1e6
    print(
        f"CHECK {area}: {len(obs)} objects ({uniq_meshes} uniq meshes, {len(mats)} mats, "
        f"{len(lights)} lights, drivers={drivers}, shader_ao={ao_nodes}), ~{tris} polys, "
        f"size={size_mb:.2f}MB, world={bool(world)}"
    )
    fails = []
    if len(obs) == 0:
        fails.append("empty collection")
    if cams:
        fails.append(f"stray cameras: {cams}")
    if suns:
        fails.append(f"stray SUN lights: {suns}")
    if drivers > 0:
        fails.append(f"non-zero drivers: {drivers}")
    if ao_nodes > 0:
        fails.append(f"raytraced ShaderNodeAmbientOcclusion budget exceeded: {ao_nodes} (must be 0)")
    if size_mb > 22.0:
        fails.append(f".blend size budget exceeded: {size_mb:.2f} MB > 22.0 MB")
    if area != "LIGHT" and len(lights) > 10:
        fails.append(f"non-LIGHT module light budget exceeded: {len(lights)} > 10 (centralize in LIGHT)")
    if len(mats) > 100:
        fails.append(f"per-area material budget exceeded: {len(mats)} > 100")
    if miss:
        fails.append(f"missing textures: {miss[:6]}")
    if fails:
        for f in fails:
            print("  FAIL:", f)
        sys.exit(1)
    print(f"CHECK {area}: PASS")


if __name__ == "__main__":
    main()
