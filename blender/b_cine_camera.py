import bpy, math, os, sys, json, random
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _import_blend_objects(path):
    if not path or not os.path.exists(path):
        return []
    before = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(path, link=False) as (df, dt):
        dt.objects = df.objects
        dt.actions = df.actions
    new_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
    # CRITICAL: library-loaded objects are NOT auto-linked to any collection.
    # Without linking, Cycles will not render them.
    linked = 0
    for obj in new_objs:
        try:
            if not obj.users_collection:
                bpy.context.collection.objects.link(obj)
                linked += 1
        except Exception as e:
            print("LINK_WARN", obj.name, e)
    print(f"LINKED {linked}/{len(new_objs)} objects from {Path(path).name}")
    return new_objs

def _load_hdri_world(world, hdri_path, strength=0.8):
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if hdri_path and os.path.exists(hdri_path):
        try:
            img = bpy.data.images.load(hdri_path, check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexEnvironment")
            tex.image = img
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, math.radians(35))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
        except Exception as e:
            print("HDRI_WARN", e)
            bg.inputs["Color"].default_value = (0.08, 0.12, 0.20, 1)
    else:
        bg.inputs["Color"].default_value = (0.08, 0.12, 0.20, 1)
    nt.links.new(bg.outputs[0], out.inputs[0])

def _pbr_mat(name, rgb, rough=0.6, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit:
            try:
                bsdf.inputs["Emission Color"].default_value = (emit[0], emit[1], emit[2], 1)
                bsdf.inputs["Emission Strength"].default_value = emit_str
            except Exception:
                pass
    return m

def _build_city_assets(spatial, seed):
    """Fallback/detail real grounded city: buildings, road, sidewalk, cars, lamps, NPCs."""
    rnd = random.Random(seed)
    if not spatial.get("is_city"):
        return
    # Ground + asphalt road + sidewalks
    grass = _pbr_mat("ground_grass", [0.11, 0.16, 0.10], 0.92)
    asphalt = _pbr_mat("asphalt", [0.055, 0.06, 0.07], 0.82)
    concrete = _pbr_mat("sidewalk", [0.34, 0.35, 0.37], 0.8)
    line_mat = _pbr_mat("road_line", [0.95, 0.92, 0.80], 0.5, 0, [1, 0.95, 0.8], 0.4)

    L.add_cube("GroundBase", (0, 10, -0.20), (120, 120, 0.40), grass)
    L.add_cube("Road", (0, 12, -0.03), (9.0, 90, 0.06), asphalt)
    L.add_cube("SidewalkL", (-6.5, 12, 0.0), (3.5, 90, 0.12), concrete)
    L.add_cube("SidewalkR", (6.5, 12, 0.0), (3.5, 90, 0.12), concrete)
    L.add_cube("ActingPad", (0, 0, -0.015), (8.2, 9.0, 0.05), concrete)
    # Road dashed center line
    for i in range(12):
        L.add_cube(f"RoadDash{i}", (0, -4 + i * 4.5, 0.012), (0.16, 1.6, 0.012), line_mat)

    # Detailed PBR buildings (grounded at z=0)
    window_mat = _pbr_mat("win_lit", [0.85, 0.78, 0.55], 0.2, 0, [1.0, 0.85, 0.45], 3.2)
    window_dark = _pbr_mat("win_dark", [0.08, 0.12, 0.18], 0.12, 0.3)
    bcolors = [[0.22, 0.24, 0.28], [0.30, 0.24, 0.20], [0.18, 0.22, 0.26], [0.26, 0.20, 0.22], [0.20, 0.24, 0.20]]
    slots = spatial.get("slots", {}).get("left_buildings", []) + spatial.get("slots", {}).get("right_buildings", []) + spatial.get("slots", {}).get("back_buildings", [])
    for i, (bx, by) in enumerate(slots):
        bw = rnd.uniform(5.5, 8.5); bd = rnd.uniform(5.0, 8.0); bh = rnd.uniform(9.0, 18.0)
        m = _pbr_mat(f"bldg_{i}", bcolors[i % len(bcolors)], 0.78)
        L.add_cube(f"BldgBody_{i}", (bx, by, bh / 2), (bw, bd, bh), m)
        L.add_cube(f"BldgRoof_{i}", (bx, by, bh + 0.25), (bw + 0.4, bd + 0.4, 0.5), concrete)
        # Windows grid facing street
        rows = max(3, int(bh / 2.7))
        cols = max(2, int(bw / 2.2))
        face_x = 1 if bx < 0 else -1
        for r_i in range(rows):
            for c_i in range(cols):
                wz = 1.7 + r_i * 2.6
                wy = by - bd / 2 + 0.9 + c_i * ((bd - 1.8) / max(1, cols - 1))
                wx = bx + face_x * (bw / 2 + 0.03)
                wmat = window_mat if rnd.random() < 0.55 else window_dark
                L.add_cube(f"Win_{i}_{r_i}_{c_i}", (wx, wy, wz), (0.06, 1.05, 1.45), wmat)

    # Street lamps (realistic poles + glowing head)
    pole_mat = _pbr_mat("pole_metal", [0.10, 0.11, 0.13], 0.45, 0.8)
    lamp_glow = _pbr_mat("lamp_glow", [1.0, 0.86, 0.55], 0.1, 0, [1.0, 0.82, 0.45], 6.0)
    for i, (lx, ly) in enumerate(spatial.get("slots", {}).get("street_lamps", [])[:6]):
        L.add_cyl(f"LampPole_{i}", (lx, ly, 2.4), 0.07, 4.8, pole_mat, verts=10)
        arm_dir = -1 if lx > 0 else 1
        L.add_cube(f"LampArm_{i}", (lx + arm_dir * 0.55, ly, 4.85), (1.1, 0.08, 0.08), pole_mat)
        L.add_sphere(f"LampHead_{i}", (lx + arm_dir * 1.05, ly, 4.72), 0.22, lamp_glow, seg=12, ring=8)

    # Detailed PBR cars (body, cabin, glass, wheels, headlights, taillights)
    car_colors = [[0.35, 0.05, 0.06], [0.08, 0.20, 0.42], [0.12, 0.13, 0.15], [0.55, 0.52, 0.48], [0.14, 0.32, 0.18]]
    glass = _pbr_mat("car_glass", [0.05, 0.10, 0.16], 0.05, 0.5)
    tire = _pbr_mat("tire", [0.025, 0.025, 0.03], 0.85)
    headlight = _pbr_mat("headlight", [1.0, 0.95, 0.75], 0.1, 0, [1.0, 0.92, 0.70], 8.0)
    taillight = _pbr_mat("taillight", [1.0, 0.08, 0.05], 0.1, 0, [1.0, 0.1, 0.05], 6.0)
    for i, (cx, cy, crot) in enumerate(spatial.get("slots", {}).get("cars", [])[:3]):
        cm = _pbr_mat(f"car_body_{i}", car_colors[i % len(car_colors)], 0.28, 0.55)
        L.add_cube(f"CarBody_{i}", (cx, cy, 0.62), (1.85, 4.3, 0.68), cm, rot=(0, 0, crot))
        L.add_cube(f"CarCabin_{i}", (cx, cy - 0.15, 1.12), (1.55, 2.1, 0.55), glass, rot=(0, 0, crot))
        for wx in (-0.86, 0.86):
            for wy in (-1.35, 1.35):
                L.add_cyl(f"CarWheel_{i}_{wx}_{wy}", (cx + wx, cy + wy, 0.34), 0.33, 0.22, tire,
                          rot=(0, math.radians(90), crot), verts=14)
        fwd = 2.16
        for sx in (-0.62, 0.62):
            L.add_cube(f"Headlight_{i}_{sx}", (cx + sx, cy + fwd, 0.62), (0.34, 0.06, 0.16), headlight, rot=(0, 0, crot))
            L.add_cube(f"Taillight_{i}_{sx}", (cx + sx, cy - fwd, 0.66), (0.34, 0.06, 0.14), taillight, rot=(0, 0, crot))

    # Distant skyline silhouettes
    sky_mat = _pbr_mat("skyline", [0.05, 0.07, 0.12], 0.9)
    for i, (sx, sy) in enumerate(spatial.get("slots", {}).get("background_ring", [])):
        h = rnd.uniform(14, 32)
        L.add_cube(f"Skyline_{i}", (sx * 1.6, sy * 1.4 + 10, h / 2 - 1), (rnd.uniform(8, 14), rnd.uniform(8, 14), h), sky_mat)

def _clear_los(cam_pos, target, actor_roles):
    o = Vector(cam_pos); d = Vector(target) - o
    dist = d.length
    if dist < 0.4:
        return True
    d.normalize()
    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(deps, o, d, distance=dist - 0.4)
    if not hit or obj is None:
        return True
    if any(k in obj.name for k in ("Ground", "Road", "Sidewalk", "ActingPad", "Stage", "VFX_", "Part")):
        return True
    role = L.get_actor_role(obj)
    if role and role in actor_roles:
        return True
    return False

def render_scene(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])
    spatial = CFG.get("spatial", {}) or {}
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    sky_path = (spatial.get("sky") or {}).get("path") or CFG.get("hdri")
    _load_hdri_world(world, sky_path, strength=CFG.get("sky_strength", 0.75))

    # Import actors + assign actions
    actors = {}
    for c in CFG.get("chars", []):
        role = c.get("role", "protagonist")
        objs = _import_blend_objects(c["blend"])
        if not objs:
            continue
        arm = next((o for o in objs if o.type == "ARMATURE"), None)
        # choose matching role action
        want_prefix = (role + "_").lower()
        acts = [a for a in bpy.data.actions if a.name.lower().startswith(want_prefix)]
        if not acts:
            acts = [a for a in bpy.data.actions if role in a.name.lower()]
        if arm and acts:
            if arm.animation_data is None:
                arm.animation_data_create()
            arm.animation_data.action = acts[-1]
            try:
                if arm.data.pose_position != "POSE":
                    arm.data.pose_position = "POSE"
            except Exception:
                pass
        roots = [o for o in objs if o.parent is None]
        for r in roots:
            r.location = (r.location.x + c["loc"][0], r.location.y + c["loc"][1], r.location.z + c["loc"][2])
            r.rotation_euler = (r.rotation_euler.x, r.rotation_euler.y, r.rotation_euler.z + c["rot"][2])
            r["actor_role"] = role
        actors[role] = objs
    bpy.context.view_layer.update()

    # Diagnostic: log actor bounding boxes so we can see placement in log
    for _role, _objs in actors.items():
        _mins, _maxs, _h = L.compute_bbox(_objs)
        if _mins:
            print(f"ACTOR_BBOX {_role}: x=[{_mins.x:.2f},{_maxs.x:.2f}] "
                  f"y=[{_mins.y:.2f},{_maxs.y:.2f}] z=[{_mins.z:.2f},{_maxs.z:.2f}] h={_h:.2f}")
        else:
            print(f"ACTOR_BBOX {_role}: EMPTY")

    # Build city/details if applicable
    _build_city_assets(spatial, int(CFG.get("seed", 1)))

    # Camera from spatial map stations
    shot_type = CFG.get("shot_type", "wide_two")
    stations = spatial.get("camera_stations", {})
    st = stations.get(shot_type) or stations.get("wide_two") or {
        "pos_start": [-0.35, -6.2, 1.95], "pos_end": [0.35, -5.7, 1.9], "target": [0, 0.2, 1.15], "lens": 32
    }
    # Adjust close-ups based on real actor head bbox if available
    p_objs = actors.get("protagonist", [])
    a_objs = actors.get("antagonist", [])
    if shot_type == "proto" and p_objs:
        mins, maxs, h = L.compute_bbox(p_objs)
        if mins:
            head = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, maxs.z - 0.14))
            st = {"pos_start": [head.x + 0.55, head.y - 1.55, head.z + 0.05],
                  "pos_end": [head.x + 0.42, head.y - 1.40, head.z + 0.03],
                  "target": [head.x, head.y, head.z - 0.04], "lens": 68}
    elif shot_type == "anta" and a_objs:
        mins, maxs, h = L.compute_bbox(a_objs)
        if mins:
            head = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, maxs.z - 0.14))
            st = {"pos_start": [head.x - 0.55, head.y - 1.55, head.z + 0.05],
                  "pos_end": [head.x - 0.42, head.y - 1.40, head.z + 0.03],
                  "target": [head.x, head.y, head.z - 0.04], "lens": 68}

    # Occlusion-safe check (engine 33 uses spatial + raycast)
    sp = Vector(st["pos_start"]); ep = Vector(st["pos_end"]); tgt = Vector(st["target"])
    ignore = {"protagonist", "antagonist"} if shot_type in ("wide_two", "follow_back", "establishing", "action") else ({shot_type} if shot_type in ("proto", "anta") else set())
    for _ in range(4):
        if _clear_los(sp, tgt, ignore):
            break
        sp = tgt + (sp - tgt) * 0.80 + Vector((0, 0, 0.25))
    for _ in range(4):
        if _clear_los(ep, tgt, ignore):
            break
        ep = tgt + (ep - tgt) * 0.80 + Vector((0, 0, 0.25))

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam_d.lens = float(st.get("lens", 35))
    cam_d.sensor_width = 36.0
    frames = int(CFG.get("frames", 24))

    # Smooth 4-key Bezier camera move over full shot (no ping-pong)
    p_mid1 = sp.lerp(ep, 0.33) + Vector((0, 0, 0.06))
    p_mid2 = sp.lerp(ep, 0.66) + Vector((0, 0, 0.03))
    keys = [(1, sp), (max(2, frames // 3), p_mid1), (max(3, 2 * frames // 3), p_mid2), (frames, ep)]
    for f, pos in keys:
        L.aim(cam, pos, tgt)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    L.smooth_keys(cam)

    # Depth of field
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = (sp - tgt).length
    cam_d.dof.aperture_fstop = 1.8 if shot_type in ("proto", "anta") else (2.8 if shot_type == "follow_back" else 4.0)

    # Cinematic lighting: HDRI + sun + fill + rim
    lcfg = spatial.get("lighting", {})
    sun_d = bpy.data.lights.new("SunKey", "SUN")
    sun_d.energy = float(lcfg.get("sun_energy", 3.8))
    sun_d.color = (1.0, 0.94, 0.86)
    sun_d.angle = math.radians(2.5)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    bpy.context.collection.objects.link(sun_o)
    # Aim from front-above-left (camera side) so actor faces and ground are lit
    L.aim(sun_o, (-8.0, -10.0, 14.0), (0.0, 0.0, 1.0))

    fill_d = bpy.data.lights.new("Fill", "AREA")
    fill_d.energy = 320.0; fill_d.color = (0.85, 0.92, 1.0); fill_d.size = 6.0
    fill_o = bpy.data.objects.new("Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    L.aim(fill_o, (-4.5, -5.0, 4.2), (0, 0, 1.2))

    rim_d = bpy.data.lights.new("Rim", "AREA")
    rim_d.energy = 480.0; rim_d.color = (0.55, 0.78, 1.0); rim_d.size = 3.0
    rim_o = bpy.data.objects.new("Rim", rim_d)
    bpy.context.collection.objects.link(rim_o)
    L.aim(rim_o, (3.5, 4.0, 3.6), (0, 0, 1.3))

    # Subtle VFX (thin rings only)
    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.4, 0.8, 1.0])
    vfx = CFG.get("vfx", "")
    if vfx in ("magic_circle", "energy_aura"):
        m = L.emit_mat("vfx_ring", acc, 2.8)
        L.add_torus("VFX_RingFloor", (0, 0, 0.04), 1.9, 0.010, m, major_seg=40, minor_seg=6)
        L.add_torus("VFX_RingFloor2", (0, 0, 0.05), 1.45, 0.007, m, major_seg=40, minor_seg=6)

    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 20))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "FAST"
    except Exception:
        pass
    sc.cycles.use_animated_seed = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            sc.view_settings.view_transform = "Filmic"
        except Exception:
            pass

    # No giant fog cube (that caused the tilted gray walls)
    print("RENDER_START", CFG["out_dir"], shot_type, "lens=", cam_d.lens, "frames=", frames)
    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"], shot_type)
