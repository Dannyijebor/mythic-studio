import bpy, sys, json, math, os, random
from mathutils import Vector

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG["mode"]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, rgb, rough=0.75, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit > 0:
            try:
                bsdf.inputs["Emission Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
                bsdf.inputs["Emission Strength"].default_value = emit
            except Exception:
                pass
    return m

def add_sphere(name, loc, rad, m, scale=(1,1,1), seg=20, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=rad, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    o.data.materials.append(m); return o

def add_cyl(name, loc, rad, dep, m, rot=(0,0,0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=dep, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_cube(name, loc, size, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if isinstance(size,(int,float)): size=(size,size,size)
    o.scale = size; o.data.materials.append(m); return o

def add_cone(name, loc, r1, r2, dep, m, verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=dep, location=loc)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_ico(name, loc, rad, m, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=rad, location=loc)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_torus(name, loc, major, minor, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

# ---------- BUILD CHARACTER ----------
def build_char():
    reset()
    name = CFG.get("name", "Hero")
    h = float(CFG.get("height", 1.75))
    w = 0.93 if CFG.get("build") == "slim" else (1.10 if CFG.get("build") == "broad" else 1.0)
    cols = CFG.get("colors", {})
    skin = mat(name+"_skin", cols.get("skin",[0.93,0.80,0.70]), 0.7)
    hair = mat(name+"_hair", cols.get("hair",[0.1,0.1,0.2]), 0.65)
    top  = mat(name+"_top",  cols.get("top",[0.2,0.3,0.7]), 0.75)
    bot  = mat(name+"_bottom", cols.get("bottom",[0.1,0.1,0.2]), 0.8)
    acc  = mat(name+"_accent", cols.get("accent",[0.8,0.2,0.2]), 0.5)
    dark = mat(name+"_eye", [0.05,0.05,0.08], 0.2)
    white= mat(name+"_eyew", [0.95,0.95,0.98], 0.2)
    metal= mat(name+"_metal", [0.6,0.62,0.68], 0.3, 1.0)

    # Anime proportions: larger head, clean stylized limbs
    add_sphere(name+"_Head", (0,0,0.90*h), 0.125*h, skin, scale=(0.95,1.0,1.08))
    # Eyes
    for sx in (-1, 1):
        add_sphere(f"{name}_EyeW{sx}", (0.048*h*sx, -0.10*h, 0.915*h), 0.028*h, white, scale=(1,0.4,1.2))
        add_sphere(f"{name}_Eye{sx}",  (0.048*h*sx, -0.115*h, 0.915*h), 0.016*h, dark, scale=(1,0.4,1.3))
    # Hair cap + spikes
    add_sphere(name+"_Hair", (0,0.01*h,0.935*h), 0.132*h, hair, scale=(1.0,1.0,0.85))
    for i in range(5):
        ang = -0.6 + i*0.3
        add_cone(f"{name}_HairSpike{i}", (math.sin(ang)*0.08*h, 0.06*h, 0.96*h),
                 0.03*h, 0.005*h, 0.14*h, hair, verts=8).rotation_euler[0] = math.radians(-25)

    add_cyl(name+"_Neck", (0,0,0.81*h), 0.036*h, 0.08*h, skin)
    add_sphere(name+"_Torso", (0,0,0.66*h), 0.16*h*w, top, scale=(1.0,0.62,1.25))
    add_sphere(name+"_Hips", (0,0,0.50*h), 0.145*h*w, bot, scale=(1.0,0.66,0.85))
    add_torus(name+"_Belt", (0,0,0.51*h), 0.14*h*w, 0.015*h, acc)

    for side, sx in (("L",1),("R",-1)):
        x = 0.20*h*w*sx
        add_cyl(name+"_UA"+side, (x,0,0.68*h), 0.040*h, 0.24*h, top, rot=(0, math.radians(14*sx),0))
        add_sphere(name+"_Elbow"+side, (x+0.03*h*sx,0,0.56*h), 0.036*h, skin)
        add_cyl(name+"_FA"+side, (x+0.05*h*sx,0,0.45*h), 0.032*h, 0.22*h, skin, rot=(0, math.radians(10*sx),0))
        add_sphere(name+"_Hand"+side, (x+0.08*h*sx,0,0.33*h), 0.042*h, skin)

    for side, sx in (("L",1),("R",-1)):
        x = 0.065*h*sx
        add_cyl(name+"_Thigh"+side, (x,0,0.34*h), 0.055*h, 0.28*h, bot)
        add_cyl(name+"_Shin"+side,  (x,0,0.13*h), 0.042*h, 0.26*h, bot)
        add_cube(name+"_Foot"+side,  (x,-0.04*h,0.025*h), (0.075*h,0.15*h,0.05*h), acc)

    extras = CFG.get("extras", [])
    if "cape" in extras:
        add_cube(name+"_Cape", (0, 0.10*h, 0.60*h), (0.32*h*w, 0.015*h, 0.48*h), acc, rot=(math.radians(-10),0,0))
    if "sword" in extras:
        add_cube(name+"_SwordBlade", (0.28*h, -0.02*h, 0.36*h), (0.022*h,0.008*h,0.50*h), metal)
        add_cube(name+"_SwordGuard", (0.28*h, -0.02*h, 0.62*h), (0.11*h,0.02*h,0.02*h), acc)
    if "staff" in extras:
        add_cyl(name+"_Staff", (0.28*h, -0.02*h, 0.55*h), 0.012*h, 0.90*h, metal)
        add_sphere(name+"_StaffOrb", (0.28*h, -0.02*h, 1.02*h), 0.055*h, acc, scale=(1,1,1))

    # Shape keys for facial expression on head
    head_obj = bpy.data.objects.get(name+"_Head")
    if head_obj:
        head_obj.shape_key_add(name="Basis")
        sk = head_obj.shape_key_add(name="Surprised")
        for v in sk.data:
            v.co.z += 0.008*h * (v.co.z / (0.125*h + 0.01))

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"])

# ---------- BUILD ENVIRONMENT ----------
def build_env():
    reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    ground = mat("ground", [0.12,0.17,0.10] if etype in ("forest","village") else [0.16,0.15,0.20], 0.95)
    stone  = mat("stone",  [0.38,0.38,0.44], 0.85)
    wood   = mat("wood",   [0.28,0.17,0.09], 0.90)
    leaf   = mat("leaf",   [0.09,0.34,0.12], 0.80)
    glow   = mat("glow",   [0.6,0.85,1.0], 0.2, 0.0, emit=3.0)

    add_cube("Ground", (0,0,-0.05), (50,50,0.1), ground)
    # Sky world
    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World")
        bpy.context.scene.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get("Background")
    sky_col = (0.02,0.03,0.08,1) if etype in ("bell_tower","ruins","forest") else (0.08,0.12,0.22,1)
    if bg:
        bg.inputs[0].default_value = sky_col
        bg.inputs[1].default_value = 0.7

    def tree(x,y,s=1.0):
        add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x,y,1.2*s), 0.15*s, 2.4*s, wood, verts=8)
        add_ico(f"Leaf_{x:.1f}_{y:.1f}", (x,y,2.7*s), 1.05*s, leaf, sub=1)

    def tower(x,y,rad=1.7,h=9.0):
        add_cyl(f"Tower_{x}_{y}", (x,y,h/2), rad, h, stone, verts=12)
        add_cone(f"Roof_{x}_{y}", (x,y,h+1.5), rad*1.35, 0.15, 3.0, stone, verts=12)

    if etype == "bell_tower":
        tower(0, 5, 2.2, 11.0)
        add_torus("BellRing", (0,5,8.5), 1.6, 0.15, glow, rot=(math.radians(90),0,0))
        for _ in range(10): tree(rnd.uniform(-14,14), rnd.uniform(-10,-2), rnd.uniform(0.6,1.1))
    elif etype == "ruins":
        for _ in range(8):
            x,y = rnd.uniform(-9,9), rnd.uniform(-6,9)
            add_cyl(f"Pillar_{x:.1f}", (x,y,rnd.uniform(1.2,2.4)), 0.38, rnd.uniform(2.4,4.8), stone, verts=10)
        add_torus("MagicCircle", (0,0,0.05), 2.2, 0.05, glow)
        for _ in range(6): tree(rnd.uniform(-14,14), rnd.uniform(-12,12), rnd.uniform(0.5,0.9))
    elif etype == "castle":
        tower(-4,6,1.8,8); tower(4,6,1.8,8); tower(0,9,2.4,12)
        for _ in range(6): tree(rnd.uniform(-12,12), rnd.uniform(-8,2), rnd.uniform(0.5,1.0))
    elif etype == "forest":
        for _ in range(22): tree(rnd.uniform(-16,16), rnd.uniform(-14,14), rnd.uniform(0.7,1.4))
    elif etype == "salt_marsh":
        add_cube("Pool", (0,-2,0.01), (12,10,0.02), glow)
        for _ in range(12): tree(rnd.uniform(-14,14), rnd.uniform(-10,10), rnd.uniform(0.5,0.9))
    else: # village
        for _ in range(5):
            x,y = rnd.uniform(-10,10), rnd.uniform(-8,8)
            add_cube(f"House_{x:.1f}", (x,y,1.2), (2.4,2.8,2.4), stone)
            add_cone(f"RoofH_{x:.1f}", (x,y,3.1), 2.2, 0.1, 1.5, wood, verts=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"])

# ---------- BUILD PROP ----------
def build_prop():
    reset()
    kind = CFG.get("kind", "sword")
    wood = mat("wood", [0.35,0.22,0.12], 0.9)
    metal= mat("metal", [0.65,0.68,0.75], 0.25, 1.0)
    glow = mat("glow", [0.8,0.9,1.0], 0.2, 0.0, emit=4.0)
    if kind == "sword":
        add_cube("Blade", (0,0,0.55), (0.04,0.01,0.55), metal)
        add_cube("Guard", (0,0,0.27), (0.16,0.025,0.025), metal)
        add_cyl("Grip", (0,0,0.14), 0.015, 0.16, wood)
    elif kind == "staff":
        add_cyl("Shaft", (0,0,0.85), 0.018, 1.7, wood)
        add_sphere("Orb", (0,0,1.75), 0.07, glow)
    else:
        add_cyl("Base", (0,0,0.04), 0.09, 0.04, metal)
        add_cyl("Frame", (0,0,0.18), 0.06, 0.24, metal, verts=8)
        add_sphere("Light", (0,0,0.18), 0.05, glow)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])

# ---------- RIG CHARACTER ----------
def rig_char():
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    h = float(CFG.get("height", 1.75))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        print("NO_MESHES"); return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "CharacterBody"

    bpy.ops.object.armature_add(location=(0,0,0))
    arm = bpy.context.active_object
    arm.name = "Rig"
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb): eb.remove(b)

    def bn(n, hd, tl, par=None):
        b = eb.new(n); b.head = hd; b.tail = tl
        if par: b.parent = par
        return b

    root = bn("root", (0,0,0), (0,0,0.08))
    hips = bn("hips", (0,0,0.50*h), (0,0,0.60*h), root)
    spine = bn("spine", (0,0,0.60*h), (0,0,0.78*h), hips)
    chest = bn("chest", (0,0,0.78*h), (0,0,0.86*h), spine)
    neck = bn("neck", (0,0,0.86*h), (0,0,0.92*h), chest)
    head = bn("head", (0,0,0.92*h), (0,0,1.02*h), neck)
    for s, sx in (("L",1),("R",-1)):
        sh = bn("shoulder."+s, (0.04*h*sx,0,0.84*h), (0.15*h*sx,0,0.80*h), chest)
        ua = bn("upper_arm."+s, (0.15*h*sx,0,0.80*h), (0.20*h*sx,0,0.56*h), sh)
        fa = bn("forearm."+s, (0.20*h*sx,0,0.56*h), (0.24*h*sx,0,0.36*h), ua)
        hd = bn("hand."+s, (0.24*h*sx,0,0.36*h), (0.26*h*sx,0,0.28*h), fa)
        th = bn("thigh."+s, (0.065*h*sx,0,0.50*h), (0.07*h*sx,0,0.28*h), hips)
        sh2 = bn("shin."+s, (0.07*h*sx,0,0.28*h), (0.07*h*sx,0,0.05*h), th)
        ft = bn("foot."+s, (0.07*h*sx,0,0.05*h), (0.07*h*sx,-0.14*h,0.02*h), sh2)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Deterministic vertex groups by position (avoids bone-heat failures)
    vgroups = {}
    for bname in ["hips","spine","chest","head","upper_arm.L","forearm.L","hand.L",
                  "upper_arm.R","forearm.R","hand.R","thigh.L","shin.L","foot.L",
                  "thigh.R","shin.R","foot.R"]:
        vgroups[bname] = body.vertex_groups.new(name=bname)

    for v in body.data.vertices:
        co = body.matrix_world @ v.co
        z, x = co.z / h, co.x / h
        if z > 0.86: grp = "head"
        elif z > 0.76: grp = "chest"
        elif z > 0.58: grp = "spine"
        elif z > 0.44: grp = "hips"
        elif z > 0.28:
            side = "L" if x >= 0 else "R"
            grp = "thigh."+side if abs(x) < 0.12 else "forearm."+side
        else:
            side = "L" if x >= 0 else "R"
            grp = "shin."+side if abs(x) < 0.12 else "hand."+side
        vgroups[grp].add([v.index], 1.0, "REPLACE")

    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    body.parent = arm

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("RIG_SAVED", CFG["out"])

# ---------- ANIMATE CHARACTER ----------
def animate_char():
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm: print("NO_ARM"); return
    action = CFG.get("action", "talk")
    frames = int(CFG.get("frames", 48))
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones: pb.rotation_mode = "XYZ"

    def kf(name, f, rot=None, loc=None):
        pb = arm.pose.bones.get(name)
        if not pb: return
        if rot is not None:
            pb.rotation_euler = rot; pb.keyframe_insert("rotation_euler", frame=f)
        if loc is not None:
            pb.location = loc; pb.keyframe_insert("location", frame=f)

    for f in range(1, frames+1):
        t = f / frames * 2 * math.pi
        if action == "talk":
            kf("head", f, rot=(math.sin(t*1.4)*0.05, 0, math.sin(t)*0.08))
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("upper_arm.L", f, rot=(0, 0.25 + math.sin(t)*0.08, 0))
            kf("upper_arm.R", f, rot=(0, -0.25 - math.sin(t)*0.08, 0))
        elif action == "walk":
            kf("thigh.L", f, rot=(math.sin(t)*0.65, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t+math.pi)*0.65, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t+0.6))*0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t+math.pi+0.6))*0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t+math.pi)*0.5, 0, 0))
            kf("upper_arm.R", f, rot=(math.sin(t)*0.5, 0, 0))
        elif action == "combat":
            swing = math.sin(t*2) if f > frames*0.35 else 0
            kf("upper_arm.R", f, rot=(-1.1*abs(swing), 0, 0.3*swing))
            kf("forearm.R", f, rot=(-0.6*abs(swing), 0, 0))
            kf("chest", f, rot=(0, 0, 0.25*swing))
            kf("thigh.L", f, rot=(0.35*abs(swing), 0, 0))
            kf("thigh.R", f, rot=(-0.35*abs(swing), 0, 0))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action)

# ---------- BUILD & RENDER SCENE ----------
def render_scene():
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])

    for c in CFG.get("chars", []):
        if not os.path.exists(c["blend"]):
            continue
        with bpy.data.libraries.load(c["blend"], link=False) as (df, dt):
            dt.objects = df.objects
            dt.actions = df.actions
        imported_objs = [o for o in (dt.objects or []) if o]
        imported_acts = [a for a in (dt.actions or []) if a]
        for obj in imported_objs:
            bpy.context.collection.objects.link(obj)
        for obj in imported_objs:
            if obj.type == "ARMATURE" and imported_acts:
                if obj.animation_data is None:
                    obj.animation_data_create()
                obj.animation_data.action = imported_acts[0]
            if obj.parent is None:
                obj.location = (obj.location.x + c["loc"][0],
                                obj.location.y + c["loc"][1],
                                obj.location.z + c["loc"][2])
                obj.rotation_euler = c["rot"]
    bpy.context.view_layer.update()

    for p in CFG.get("props", []):
        if not os.path.exists(p["blend"]): continue
        with bpy.data.libraries.load(p["blend"], link=False) as (df, dt):
            dt.objects = df.objects
        for obj in dt.objects:
            if obj:
                bpy.context.collection.objects.link(obj)
                obj.location = (obj.location.x + p["loc"][0],
                                obj.location.y + p["loc"][1],
                                obj.location.z + p["loc"][2])

    # VFX (engine 20)
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = mat("vfx_glow", [0.3,0.8,1.0], 0.2, 0.0, emit=5.0)
        add_torus("VFX_Circle", (0,0,0.08), 2.4, 0.04, m)
    elif vfx == "energy_aura":
        m = mat("vfx_aura", [0.9,0.3,0.2], 0.2, 0.0, emit=4.0)
        add_sphere("VFX_Aura", (0,0,1.0), 0.7, m, scale=(0.9,0.9,1.2))

    # Camera (engine 16/17)
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam_d.lens = float(CFG.get("lens", 35))
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 6.0
    cam_d.dof.aperture_fstop = 2.8

    frames = int(CFG.get("frames", 48))
    move = CFG.get("camera_move", "dolly_in")
    if move == "dolly_in":
        cam.location = (0,-7.5,2.3); cam.rotation_euler = (math.radians(82),0,0)
        cam.keyframe_insert("location", frame=1)
        cam.location = (0,-4.2,2.3); cam.keyframe_insert("location", frame=frames)
    elif move == "pan_left":
        cam.location = (2.8,-6.5,2.3); cam.rotation_euler = (math.radians(82),0,0)
        cam.keyframe_insert("location", frame=1)
        cam.location = (-2.8,-6.5,2.3); cam.keyframe_insert("location", frame=frames)
    elif move == "orbit":
        for f, ang in [(1,-0.45),(frames,0.45)]:
            cam.location = (math.sin(ang)*6.8, -math.cos(ang)*6.8, 2.4)
            cam.rotation_euler = (math.radians(82),0,ang)
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)

    # Lighting (engine 18)
    lmode = CFG.get("lighting", "moonlit")
    ld = bpy.data.lights.new("Key","SUN")
    lo = bpy.data.objects.new("Key", ld)
    bpy.context.collection.objects.link(lo)
    if lmode == "moonlit":
        ld.energy = 2.2; ld.color = (0.65,0.78,1.0)
        lo.rotation_euler = (math.radians(55),0,math.radians(30))
    elif lmode == "firelit":
        ld.energy = 3.5; ld.color = (1.0,0.52,0.22)
        lo.rotation_euler = (math.radians(70),0,math.radians(-30))
    elif lmode == "sunlit":
        ld.energy = 4.5; ld.color = (1.0,0.95,0.85)
        lo.rotation_euler = (math.radians(48),0,math.radians(-40))
    else: # twilight
        ld.energy = 2.8; ld.color = (1.0,0.65,0.45)
        lo.rotation_euler = (math.radians(75),0,math.radians(55))

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = int(CFG.get("frames", 48))
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 12))
    sc.cycles.use_denoising = True
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"])

if MODE == "char": build_char()
elif MODE == "env": build_env()
elif MODE == "prop": build_prop()
elif MODE == "rig": rig_char()
elif MODE == "anim": animate_char()
elif MODE == "render": render_scene()
else:
    print("UNKNOWN_MODE", MODE); sys.exit(1)
