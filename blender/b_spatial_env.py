import bpy, math, os, random, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L
from b_cine_camera import _pbr_mat, _load_hdri_world, _build_city_assets

def _import_polyhaven(path, loc, rot_z, target_h):
    objs = L.import_asset(path)
    if not objs:
        return []
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        return objs
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    try:
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    except Exception:
        pass
    bpy.context.view_layer.update()
    mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            mins.x = min(mins.x, co.x); mins.y = min(mins.y, co.y); mins.z = min(mins.z, co.z)
            maxs.x = max(maxs.x, co.x); maxs.y = max(maxs.y, co.y); maxs.z = max(maxs.z, co.z)
    h = max(0.1, maxs.z - mins.z)
    s = min(8.0, target_h / h)
    cx = (mins.x + maxs.x) / 2.0; cy = (mins.y + maxs.y) / 2.0
    bpy.ops.object.empty_add(location=(loc[0], loc[1], loc[2]))
    parent = bpy.context.active_object
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (s, s, s)
    for o in meshes:
        o.parent = parent
        from mathutils import Matrix
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = (-cx, -cy, -mins.z)
    return objs

def build_env(CFG):
    L.reset()
    spatial = CFG.get("spatial", {}) or {}
    seed = int(CFG.get("seed", 1))
    rnd = random.Random(seed)
    etype = CFG.get("type") or spatial.get("env_type", "city")
    pal = CFG.get("palette", {}) or {}

    # World: real downloaded HDRI or stylized sky gradient (never a fog cube)
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    sky_path = (spatial.get("sky") or {}).get("path")
    _load_hdri_world(world, sky_path, strength=0.8)

    # Base ground
    is_city = spatial.get("is_city", etype in ("city", "village", "citadel", "castle", "bridge"))
    if is_city:
        _build_city_assets(spatial, seed)
    else:
        grass_rgb = pal.get("ground", [0.10, 0.16, 0.09])
        ground = _pbr_mat("natural_ground", grass_rgb, 0.92)
        stage = _pbr_mat("clear_stage", [min(1, grass_rgb[0]+0.05), min(1, grass_rgb[1]+0.06), min(1, grass_rgb[2]+0.04)], 0.85)
        L.add_cube("GroundBase", (0, 0, -0.20), (140, 140, 0.40), ground)
        L.add_cyl("ActingPad", (0, 0, -0.015), 5.6, 0.05, stage, verts=48)

        # Story-aligned natural set pieces grounded outside acting zone
        stone = _pbr_mat("stone", [0.42, 0.42, 0.47], 0.8)
        wood = _pbr_mat("wood", [0.30, 0.18, 0.09], 0.85)
        leaf = _pbr_mat("leaf", [0.08, 0.30, 0.10], 0.8)
        blossom = _pbr_mat("blossom", [0.95, 0.55, 0.72], 0.75)
        torii_red = _pbr_mat("torii", [0.78, 0.12, 0.12], 0.65)
        glow = _pbr_mat("lantern_glow", [1.0, 0.85, 0.5], 0.2, 0, [1.0, 0.82, 0.45], 4.5)

        def tree(x, y, s=1.0, bl=False):
            lm = blossom if bl else leaf
            L.add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x, y, 1.2*s), 0.14*s, 2.4*s, wood, verts=8)
            L.add_cone(f"Crown1_{x:.1f}_{y:.1f}", (x, y, 2.6*s), 0.95*s, 0.12*s, 1.6*s, lm, verts=9)
            L.add_cone(f"Crown2_{x:.1f}_{y:.1f}", (x, y, 3.4*s), 0.65*s, 0.08*s, 1.3*s, lm, verts=9)

        def torii(x, y, s=1.0):
            for sx in (-1, 1):
                L.add_cyl(f"TP{sx}_{x:.1f}", (x + 1.1*s*sx, y, 1.75*s), 0.13*s, 3.5*s, torii_red, verts=10)
            L.add_cube(f"TT_{x:.1f}", (x, y, 3.55*s), (3.0*s, 0.26*s, 0.22*s), stone)
            L.add_cube(f"TT2_{x:.1f}", (x, y, 3.25*s), (2.6*s, 0.16*s, 0.13*s), torii_red)

        def lpost(x, y):
            L.add_cyl(f"LP_{x:.1f}_{y:.1f}", (x, y, 0.8), 0.05, 1.6, wood, verts=8)
            L.add_sphere(f"LG_{x:.1f}_{y:.1f}", (x, y, 1.45), 0.16, glow, seg=12, ring=8)

        lpost(-3.6, 1.6); lpost(3.6, 1.6)
        if etype == "shrine":
            torii(0, 7.8, 1.2); torii(0, 11.5, 1.0)
            L.add_cube("Path", (0, 5.5, 0.02), (2.4, 12.0, 0.08), stone)
            for _ in range(10):
                tree(rnd.choice([-1, 1]) * rnd.uniform(6.0, 14.0), rnd.uniform(5.0, 15.0), rnd.uniform(0.8, 1.3), bl=True)
        elif etype == "ruins":
            for _ in range(8):
                x, y = rnd.choice([-1, 1]) * rnd.uniform(5.5, 13.0), rnd.uniform(5.0, 14.0)
                L.add_cyl(f"Pillar_{x:.1f}", (x, y, rnd.uniform(1.7, 2.8)), 0.36, rnd.uniform(3.4, 5.6), stone, verts=10)
            for _ in range(6):
                tree(rnd.choice([-1, 1]) * rnd.uniform(6.5, 14.0), rnd.uniform(6.0, 14.0), rnd.uniform(0.7, 1.1))
        elif etype == "castle":
            for sx in (-1, 1):
                L.add_cyl(f"Tower{sx}", (sx * 7.5, 11.0, 5.0), 2.0, 10.0, stone, verts=12)
                L.add_cone(f"Roof{sx}", (sx * 7.5, 11.0, 11.0), 2.5, 0.15, 2.5, stone, verts=12)
            for _ in range(5):
                tree(rnd.choice([-1, 1]) * rnd.uniform(6.0, 12.0), rnd.uniform(4.0, 12.0), rnd.uniform(0.7, 1.0))
        else:  # forest / cliff / marsh / bell_tower
            for _ in range(16):
                tree(rnd.choice([-1, 1]) * rnd.uniform(5.5, 15.0), rnd.uniform(3.5, 16.0), rnd.uniform(0.8, 1.4), bl=(rnd.random() < 0.2))
            if etype == "bell_tower":
                L.add_cyl("BellTower", (0, 13.0, 5.5), 2.2, 11.0, stone, verts=12)
                L.add_cone("BellRoof", (0, 13.0, 12.0), 2.8, 0.15, 2.6, stone, verts=12)

    # Import real downloaded Poly Haven PBR models into background slots (grounded, scaled)
    slots = spatial.get("slots", {}).get("background_ring", [])
    models = (spatial.get("assembly_models") or [])
    for i, m in enumerate(models[:5]):
        p = m.get("path")
        if not p or not os.path.exists(p):
            continue
        kw = (m.get("keyword") or "tree").lower()
        if any(k in kw for k in ("building", "house")):
            th = rnd.uniform(5.0, 9.0)
        elif any(k in kw for k in ("tree", "pine")):
            th = rnd.uniform(3.8, 6.5)
        elif any(k in kw for k in ("statue", "column", "tower")):
            th = rnd.uniform(2.8, 4.5)
        elif any(k in kw for k in ("lamp", "lantern")):
            th = rnd.uniform(1.5, 2.4)
        else:
            th = rnd.uniform(1.2, 2.8)
        slot = slots[i % len(slots)] if slots else (8 + i * 3, 12 + i * 2)
        sx, sy = slot
        _import_polyhaven(p, (sx, max(6.0, sy), 0.0), rnd.uniform(0, 6.28), th)

    # Distant mountains for outdoor depth (no enclosing fog cube!)
    if not is_city:
        m_far = _pbr_mat("mount_far", [0.11, 0.15, 0.22], 0.95)
        for i in range(9):
            ang = i * math.tau / 9 + 0.3
            r = 52 + rnd.uniform(-4, 4)
            x, y = math.cos(ang) * r, math.sin(ang) * r * 0.5 + 20
            h = 14 + (i % 3) * 4 + rnd.uniform(0, 4)
            L.add_cone(f"Mount_{i}", (x, y, h / 2 - 1), 14 + rnd.uniform(0, 4), 1.2, h, m_far, verts=8)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, "city=", is_city, "models=", len(models), "sky=", bool(sky_path))
