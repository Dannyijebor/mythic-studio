import bpy, math, os, sys, json, traceback, random
from mathutils import Vector
from pathlib import Path

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG["mode"]

# ---------- helpers ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat_pbr(name, rgb, rough=0.7, metal=0.0, emit=None, emit_str=0.0):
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
            except Exception: pass
    return m

def add_cyl(name, loc, r, d, m, rot=(0,0,0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_cube(name, loc, size, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if isinstance(size,(int,float)): size=(size,size,size)
    o.scale = size; o.data.materials.append(m); return o

def add_cone(name, loc, r1, r2, d, m, rot=(0,0,0), verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_sphere(name, loc, r, m, scale=(1,1,1), seg=16, ring=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(m); return o

def add_torus(name, loc, maj, minr, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=minr, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def aim(obj, pos, target):
    obj.location = Vector(pos)
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z","Y").to_euler()

def import_glb(path):
    before = set(bpy.data.objects.keys())
    before_acts = set(bpy.data.actions.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
    acts = [bpy.data.actions[n] for n in bpy.data.actions.keys() if n not in before_acts]
    # Link new objects
    for o in objs:
        if not o.users_collection:
            try: bpy.context.collection.objects.link(o)
            except Exception: pass
    return objs, acts

def link_new(root_files_before):
    cur = set(bpy.data.objects.keys())
    new = cur - root_files_before
    return [bpy.data.objects[n] for n in new if n in bpy.data.objects]

# ---------- mode: VILLAGE ----------
def build_village(CFG):
    reset()
    pal = CFG["style"]["palette"]
    # World: dark night + real HDRI if available
    wd = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
    hdri = CFG.get("hdri")
    if hdri and os.path.exists(hdri):
        try:
            img = bpy.data.images.load(hdri, check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexEnvironment"); tex.image = img
            tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, math.radians(120))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
            nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.35
        except Exception as e:
            print("HDRI_WARN", e)
            bg.inputs["Color"].default_value = (pal["sky"][0], pal["sky"][1], pal["sky"][2], 1)
    else:
        bg.inputs["Color"].default_value = (pal["sky"][0], pal["sky"][1], pal["sky"][2], 1)
    nt.links.new(bg.outputs[0], out.inputs[0])

    # Ground: red-brown African dirt
    dirt = mat_pbr("dirt", pal["ground"], 0.92)
    dirt_dark = mat_pbr("dirt_path", [0.28, 0.16, 0.09], 0.95)
    add_cyl("Ground", (0, 4, -0.15), 60, 0.30, dirt, verts=48)
    # Path from square to well (dirt lighter strip)
    add_cube("PathSquareToWell", (0, -0.5, -0.01), (3.0, 8.0, 0.04), dirt_dark)

    mud = mat_pbr("mud_wall", pal["mud"], 0.88)
    thatch = mat_pbr("thatch", pal["thatch"], 0.82)
    wood = mat_pbr("wood", [0.28, 0.16, 0.08], 0.85)
    leaf = mat_pbr("leaf", [0.10, 0.28, 0.10], 0.8)
    stone = mat_pbr("stone", [0.38, 0.36, 0.34], 0.85)
    glow = mat_pbr("glow_runes", [0.35, 0.70, 1.0], 0.2, 0.0, [0.35, 0.70, 1.0], 6.0)
    lantern_glow = mat_pbr("lantern", [1.0, 0.85, 0.55], 0.2, 0.0, [1.0, 0.82, 0.45], 5.0)

    def hut(x, y, name="hut", s=1.0, door_angle=0.0):
        wall = add_cyl(f"{name}_wall", (x, y, 1.5*s), 2.0*s, 3.0*s, mud, verts=14)
        roof = add_cone(f"{name}_roof", (x, y, 3.6*s), 2.4*s, 0.15*s, 1.8*s, thatch, verts=14)
        # door frame
        door = add_cube(f"{name}_door", (x + math.sin(door_angle)*2.02*s, y + math.cos(door_angle)*2.02*s, 1.0*s),
                        (1.0*s, 0.15*s, 1.8*s), wood, rot=(0, 0, door_angle))
        # tiny glow inside door
        add_cube(f"{name}_doorglow", (x + math.sin(door_angle)*1.98*s, y + math.cos(door_angle)*1.98*s, 1.0*s),
                 (0.7*s, 0.05*s, 1.3*s), lantern_glow, rot=(0, 0, door_angle))
        return wall, roof

    # 12 huts around square (matching directives: Chief -9,5; Mama 10,3; Tobi -10,-5; plus filler)
    hut(-9, 5, "chief_hut", 1.15, door_angle=0.5)
    hut(10, 3, "mama_hut", 0.95, door_angle=-0.6)
    hut(-10, -5, "tobi_hut", 0.85, door_angle=0.2)
    # filler huts around square
    extra = [
        (-13, 10), (-8, 14), (3, 15), (10, 12), (14, 6), (13, -2), (10, -8), (-12, -9), (-14, 0), (5, -12)
    ]
    for i, (x, y) in enumerate(extra):
        hut(x, y, f"hut_{i}", 1.0, door_angle=math.atan2(-x, -y))

    # Baobab tree at (0, 12)
    add_cyl("baobab_trunk", (0, 12, 2.5), 1.6, 5.0, wood, verts=16)
    for i, ang in enumerate([0, 1.2, 2.4, 3.6, 4.8, 6.0]):
        add_cyl(f"baobab_branch_{i}",
                (math.sin(ang)*1.4, 12 + math.cos(ang)*1.4, 5.5 + (i%2)*0.5),
                0.45, 3.5, wood, rot=(math.radians(60), 0, ang), verts=10)
        add_sphere(f"baobab_canopy_{i}",
                   (math.sin(ang)*3.5, 12 + math.cos(ang)*3.5, 7.4),
                   1.8, leaf, scale=(1.3, 1.3, 0.9), seg=14, ring=8)

    # Stone Well at (0, 4)
    well_stone = mat_pbr("well_stone", [0.42, 0.40, 0.38], 0.9)
    well_dark = mat_pbr("well_inner", [0.02, 0.02, 0.03], 0.6)
    add_cyl("well_wall", (0, 4, 0.6), 1.15, 1.2, well_stone, verts=20)
    add_cyl("well_inner", (0, 4, 0.65), 0.95, 1.0, well_dark, verts=20)
    # Wooden frame
    for sx in (-1, 1):
        add_cyl(f"well_post_{sx}", (sx*1.15, 4, 1.8), 0.08, 2.4, wood, verts=8)
    add_cyl("well_crossbar", (0, 4, 3.0), 0.07, 2.6, wood, rot=(0, math.radians(90), 0), verts=8)
    add_cyl("well_rope", (0, 4, 2.2), 0.03, 1.6, wood, verts=6)
    add_cyl("well_bucket", (0, 4, 1.4), 0.15, 0.35, wood, verts=10)
    # Glowing runes around the well wall (small toruses)
    for i in range(6):
        ang = i * math.tau / 6
        rune = add_torus(f"well_rune_{i}", (math.cos(ang)*1.20, 4 + math.sin(ang)*1.20, 1.05),
                         0.15, 0.02, glow, rot=(math.radians(90), 0, ang))
    # Supernatural rim light inside well
    light_d = bpy.data.lights.new("well_light", "POINT")
    light_d.energy = 300
    light_d.color = (0.4, 0.75, 1.0)
    light_d.shadow_soft_size = 0.5
    light_o = bpy.data.objects.new("well_light", light_d)
    bpy.context.collection.objects.link(light_o)
    light_o.location = (0, 4, 0.9)

    # Lantern poles around square
    for i, (x, y) in enumerate([(-4,-6), (4,-6), (-4,-1), (4,-1), (-6,3), (6,3)]):
        add_cyl(f"lantern_pole_{i}", (x, y, 1.5), 0.06, 3.0, wood, verts=8)
        add_sphere(f"lantern_globe_{i}", (x, y, 3.05), 0.28, lantern_glow, seg=12, ring=8)
        ld = bpy.data.lights.new(f"lantern_light_{i}", "POINT")
        ld.energy = 80; ld.color = (1.0, 0.82, 0.45)
        lo = bpy.data.objects.new(f"lantern_light_{i}", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (x, y, 3.0)

    # Grass tufts scattered outside village core
    rnd = random.Random(42)
    for i in range(40):
        ang = rnd.uniform(0, math.tau); r = rnd.uniform(10, 20)
        gx, gy = math.cos(ang)*r, math.sin(ang)*r + 4
        add_cone(f"grass_{i}", (gx, gy, 0.15), 0.12, 0.01, 0.35, leaf, verts=5)

    # Rocks
    for i in range(8):
        ang = rnd.uniform(0, math.tau); r = rnd.uniform(8, 18)
        rx, ry = math.cos(ang)*r, math.sin(ang)*r + 4
        add_sphere(f"rock_{i}", (rx, ry, 0.25), rnd.uniform(0.3, 0.7), stone, scale=(1.4, 1.0, 0.7))

    # Fog volume (low density, only around village)
    fog_mat = bpy.data.materials.new("fog_vol")
    fog_mat.use_nodes = True
    nt = fog_mat.node_tree; nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value = 0.006
    vol.inputs["Color"].default_value = (0.6, 0.55, 0.45, 1)
    nt.links.new(vol.outputs[0], out_n.inputs["Volume"])
    fog_cube = add_cube("FogVillage", (0, 4, 5), (55, 55, 18), fog_mat)

    # Ambient moonlight
    sun_d = bpy.data.lights.new("MoonKey", "SUN")
    sun_d.energy = 1.6; sun_d.color = (0.55, 0.72, 1.0); sun_d.angle = math.radians(3)
    sun_o = bpy.data.objects.new("MoonKey", sun_d)
    bpy.context.collection.objects.link(sun_o)
    aim(sun_o, (-10, -14, 14), (0, 4, 1.0))

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("VILLAGE_SAVED", CFG["out"])

# ---------- mode: CHICKEN (procedural rigged General Koko) ----------
def build_chicken(CFG):
    reset()
    white = mat_pbr("feather", CFG["tint"], 0.75)
    red = mat_pbr("comb", [0.85, 0.10, 0.10], 0.5)
    yellow = mat_pbr("beak", [0.92, 0.72, 0.15], 0.4)
    black = mat_pbr("black_tip", [0.05, 0.05, 0.06], 0.7)
    gold = mat_pbr("gold_chain", [1.0, 0.85, 0.35], 0.15, 1.0, [1.0, 0.80, 0.30], 2.5)

    # body
    body = add_sphere("body", (0, 0, 0.35), 0.28, white, scale=(1.2, 1.5, 1.0))
    # head + neck
    neck = add_cyl("neck", (0, 0.18, 0.55), 0.07, 0.18, white, verts=10)
    head = add_sphere("head", (0, 0.24, 0.68), 0.11, white)
    # comb
    for i, z in enumerate([0.72, 0.76, 0.80]):
        add_sphere(f"comb_{i}", (0, 0.22, z), 0.045, red, scale=(0.4, 1.0, 1.2))
    # beak
    add_cone("beak", (0, 0.32, 0.68), 0.04, 0.005, 0.09, yellow, rot=(math.radians(90), 0, 0), verts=8)
    # eyes
    for sx in (-1, 1):
        add_sphere(f"eye_{sx}", (sx*0.06, 0.28, 0.71), 0.022, black)
    # wings
    for sx in (-1, 1):
        add_sphere(f"wing_{sx}", (sx*0.28, 0, 0.38), 0.20, white, scale=(0.4, 1.0, 1.2))
    # tail feathers
    for i in range(4):
        ang = -0.5 + i*0.33
        add_cone(f"tail_{i}", (math.sin(ang)*0.1, -0.28 - i*0.03, 0.42 + i*0.05),
                 0.06, 0.005, 0.28, white, rot=(math.radians(-70), 0, 0), verts=8)
        add_sphere(f"tailtip_{i}", (math.sin(ang)*0.1, -0.40, 0.55 + i*0.04), 0.035, black)
    # legs
    for sx in (-1, 1):
        add_cyl(f"leg_{sx}", (sx*0.08, 0, 0.12), 0.025, 0.24, yellow, verts=6)
        add_cyl(f"foot_{sx}", (sx*0.08, 0, 0.01), 0.06, 0.02, yellow, verts=8)
    # gold chain (General Koko's signature)
    add_torus("chain", (0, 0.10, 0.45), 0.14, 0.020, gold, rot=(math.radians(90), 0, 0))
    add_sphere("chain_pendant", (0, 0.28, 0.30), 0.05, gold)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHICKEN_SAVED", CFG["out"])

# ---------- mode: RENDER SHOT ----------
def render_shot(CFG):
    """Build village + characters + camera + lights for one shot and render frames."""
    bpy.ops.wm.open_mainfile(filepath=CFG["village_blend"])
    scene = CFG["shot"]

    # Link characters for this shot
    char_blends = CFG.get("char_blends", {})
    positions = CFG.get("positions", {})
    for role in scene.get("chars_on", []):
        bpath = char_blends.get(role)
        if not bpath or not os.path.exists(bpath):
            continue
        before = set(bpy.data.objects.keys())
        with bpy.data.libraries.load(bpath, link=False) as (df, dt):
            dt.objects = df.objects
            dt.actions = df.actions
        new = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
        # link to collection
        for o in new:
            if not o.users_collection:
                try: bpy.context.collection.objects.link(o)
                except Exception: pass
        # armature action pick: first action named role_*
        arm = next((o for o in new if o.type == "ARMATURE"), None)
        acts = [a for a in bpy.data.actions if a.name.lower().startswith(role + "_")]
        if arm and acts:
            if arm.animation_data is None: arm.animation_data_create()
            arm.animation_data.action = acts[-1]
        # place at position from episode
        pos = positions.get(role, [0, -5, 0])
        roots = [o for o in new if o.parent is None]
        for r in roots:
            r.location.x += pos[0]
            r.location.y += pos[1]
            r.location.z += pos[2]

    # Camera
    cam = scene.get("camera")
    frames = int(scene["duration"] * 24)  # 24fps
    cam_d = bpy.data.cameras.new("ShotCam")
    cam_o = bpy.data.objects.new("ShotCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpy.context.scene.camera = cam_o
    if cam:
        cam_d.lens = float(cam.get("lens", 35))
        sp = Vector(cam["start"]); ep = Vector(cam["end"]); tgt = Vector(cam["target"])
        # smooth 4-key move (no ping-pong)
        keys = [(1, sp), (max(2, frames//3), sp.lerp(ep, 0.33)), (max(3, 2*frames//3), sp.lerp(ep, 0.66)), (frames, ep)]
        for f, pos in keys:
            aim(cam_o, pos, tgt)
            cam_o.keyframe_insert("location", frame=f)
            cam_o.keyframe_insert("rotation_euler", frame=f)
        # DOF
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = (sp - tgt).length
        cam_d.dof.aperture_fstop = 2.2 if cam.get("lens", 35) >= 50 else 4.0
    else:
        # text card shot - render black frame
        cam_o.location = (0, -100, 0)

    # Animator: apply character animation cycles per shot (walking, idle, talk, etc.)
    # We use a simple approach: pre-keyed actions from the character import are used directly.
    # Some shots need the actor to face the target.
    for role in scene.get("chars_on", []):
        pos = positions.get(role, [0, -5, 0])
        tgt_x, tgt_y = (0, 4) if role != "chief_bumbala" else (0, 4)
        # rotate root to face target
        # find the top-level empty/root object
        for o in bpy.data.objects:
            if o.type == "MESH" and o.parent is None and "actor_role" in o:
                pass
        # simpler: rotate top-level objects
    # (Rotation to face target is handled by build_shot in pipeline by setting rotation_euler at load time — for now identity is fine)

    # Render settings
    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 8))
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "FAST"
    except Exception: pass
    sc.cycles.use_animated_seed = False
    sc.cycles.max_bounces = 4
    sc.render.resolution_x = int(CFG.get("width", 540))
    sc.render.resolution_y = int(CFG.get("height", 960))
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.render.image_settings.file_format = "PNG"
    out_dir = CFG["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    sc.render.filepath = os.path.join(out_dir, "frame_")
    try:
        sc.view_settings.view_transform = "Filmic"
    except Exception: pass

    print(f"RENDER_START shot={scene['shot']} frames={frames} res={sc.render.resolution_x}x{sc.render.resolution_y} samples={sc.cycles.samples}")
    bpy.ops.render.render(animation=True)
    print(f"RENDER_DONE shot={scene['shot']} frames={frames}")

if MODE == "village":
    build_village(CFG)
elif MODE == "chicken":
    build_chicken(CFG)
elif MODE == "render_shot":
    render_shot(CFG)
else:
    print("UNKNOWN MODE", MODE); sys.exit(1)
