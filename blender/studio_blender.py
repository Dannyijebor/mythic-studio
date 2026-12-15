import bpy, sys, json, math, os, random

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG["mode"]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def toon_mat(name, rgb, shade=0.45, rim=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    try: bsdf.inputs["Specular IOR Level"].default_value = 0.08
    except: pass
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.52
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs[1].default_value = (rgb[0]*shade, rgb[1]*shade, rgb[2]*shade, 1)
    mix.inputs[2].default_value = (rgb[0], rgb[1], rgb[2], 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    try:
        bsdf.inputs["Emission Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
        bsdf.inputs["Emission Strength"].default_value = 0.22
    except: pass
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m

def emit_mat(name, rgb, strength=4.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m

def add_sphere(name, loc, rad, m, scale=(1,1,1), seg=20, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=rad, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(m); return o

def add_cyl(name, loc, rad, dep, m, rot=(0,0,0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=dep, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_cube(name, loc, size, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if isinstance(size,(int,float)): size=(size,size,size)
    o.scale = size; o.data.materials.append(m); return o

def add_cone(name, loc, r1, r2, dep, m, rot=(0,0,0), verts=12):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=dep, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_ico(name, loc, rad, m, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=rad, location=loc)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_torus(name, loc, major, minor, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def build_char():
    reset()
    name = CFG.get("name", "Hero"); h = float(CFG.get("height", 1.75))
    w = 0.92 if CFG.get("build") == "slim" else (1.06 if CFG.get("build") == "broad" else 1.0)
    cols = CFG.get("colors", {})
    skin = toon_mat(name+"_skin", cols.get("skin",[0.95,0.82,0.72]), 0.72)
    hair = toon_mat(name+"_hair", cols.get("hair",[0.08,0.08,0.16]), 0.45)
    top  = toon_mat(name+"_top",  cols.get("top",[0.16,0.30,0.72]), 0.45)
    bot  = toon_mat(name+"_bottom", cols.get("bottom",[0.09,0.09,0.16]), 0.45)
    acc  = toon_mat(name+"_accent", cols.get("accent",[0.85,0.25,0.20]), 0.45)
    white= emit_mat(name+"_eye_w", [0.98,0.98,1.0], 0.7)
    iris = emit_mat(name+"_eye_i", cols.get("accent",[0.2,0.55,0.95]), 1.2)
    dark = emit_mat(name+"_eye_p", [0.02,0.02,0.04], 0.1)
    mouth= emit_mat(name+"_mouth", [0.22,0.05,0.07], 0.2)
    metal= toon_mat(name+"_metal", [0.68,0.72,0.80], 0.35)

    # Anime proportions: bigger head + big eyes
    add_sphere(name+"_Head", (0,0,0.90*h), 0.135*h, skin, scale=(0.96,1.0,1.06))
    add_sphere(name+"_EarL", (0.128*h,0,0.90*h), 0.022*h, skin)
    add_sphere(name+"_EarR", (-0.128*h,0,0.90*h), 0.022*h, skin)
    for sx in (-1, 1):
        add_sphere(f"{name}_Sclera{sx}", (0.052*h*sx, -0.115*h, 0.905*h), 0.032*h, white, scale=(0.95,0.35,1.25))
        add_sphere(f"{name}_Iris{sx}",   (0.052*h*sx, -0.128*h, 0.903*h), 0.020*h, iris, scale=(1.0,0.32,1.25))
        add_sphere(f"{name}_Pupil{sx}",  (0.052*h*sx, -0.133*h, 0.903*h), 0.010*h, dark, scale=(1.0,0.30,1.25))
        add_sphere(f"{name}_Shine{sx}",  (0.044*h*sx, -0.136*h, 0.916*h), 0.006*h, white)
        add_cube(f"{name}_Brow{sx}", (0.052*h*sx, -0.122*h, 0.945*h), (0.052*h,0.010*h,0.008*h), hair,
                 rot=(0, math.radians(-8*sx), 0))
    add_sphere(name+"_Mouth", (0, -0.118*h, 0.855*h), 0.018*h, mouth, scale=(1.4,0.4,0.8))

    # Layered spiky hair
    add_sphere(name+"_HairCap", (0,0.015*h,0.938*h), 0.142*h, hair, scale=(1.02,1.02,0.88))
    for i in range(7):
        ang = -0.75 + i*0.25
        sp = add_cone(f"{name}_Spike{i}", (math.sin(ang)*0.085*h, 0.06*h, 0.97*h),
                      0.032*h, 0.003*h, 0.16*h, hair, verts=6)
        sp.rotation_euler[0] = math.radians(-28)
        sp.rotation_euler[1] = ang*0.6
    for i, sx in enumerate((-1, 1)):
        add_cone(f"{name}_Bang{i}", (0.06*h*sx, -0.08*h, 0.955*h),
                 0.028*h, 0.003*h, 0.13*h, hair, rot=(math.radians(140), math.radians(15*sx), 0), verts=6)

    add_cyl(name+"_Neck", (0,0,0.81*h), 0.034*h, 0.07*h, skin)
    add_sphere(name+"_Chest", (0,0,0.65*h), 0.155*h*w, top, scale=(1.0,0.62,1.25))
    add_sphere(name+"_Hips", (0,0,0.49*h), 0.135*h*w, bot, scale=(1.0,0.65,0.80))
    add_torus(name+"_Belt", (0,0,0.50*h), 0.13*h*w, 0.016*h, acc)
    # Coat / cape
    add_cube(name+"_Coat", (0, 0.055*h, 0.55*h), (0.26*h*w, 0.02*h, 0.44*h), top, rot=(math.radians(-6),0,0))
    add_cube(name+"_ShoulderL", (0.16*h*w, 0, 0.79*h), (0.10*h, 0.11*h, 0.06*h), acc)
    add_cube(name+"_ShoulderR", (-0.16*h*w, 0, 0.79*h), (0.10*h, 0.11*h, 0.06*h), acc)

    for side, sx in (("L",1),("R",-1)):
        x = 0.19*h*w*sx
        add_sphere(name+"_Shld"+side, (x,0,0.78*h), 0.050*h, top)
        add_cyl(name+"_UA"+side, (x,0,0.67*h), 0.038*h, 0.22*h, top, rot=(0, math.radians(12*sx),0))
        add_cyl(name+"_FA"+side, (x+0.04*h*sx,0,0.46*h), 0.032*h, 0.22*h, acc, rot=(0, math.radians(8*sx),0))
        add_sphere(name+"_Hand"+side, (x+0.06*h*sx,0,0.33*h), 0.040*h, skin)
    for side, sx in (("L",1),("R",-1)):
        x = 0.062*h*sx
        add_cyl(name+"_Thigh"+side, (x,0,0.33*h), 0.052*h, 0.28*h, bot)
        add_cyl(name+"_Shin"+side,  (x,0,0.13*h), 0.040*h, 0.24*h, bot)
        add_cube(name+"_Boot"+side,  (x,-0.035*h,0.03*h), (0.070*h,0.15*h,0.065*h), acc)

    extras = CFG.get("extras", [])
    if "cape" in extras:
        add_cube(name+"_Cape", (0, 0.105*h, 0.58*h), (0.34*h*w, 0.018*h, 0.52*h), acc, rot=(math.radians(-9),0,0))
    if "sword" in extras:
        add_cube(name+"_Blade", (0.28*h, -0.02*h, 0.36*h), (0.020*h,0.008*h,0.52*h), metal)
        add_cube(name+"_Guard", (0.28*h, -0.02*h, 0.63*h), (0.11*h,0.022*h,0.022*h), acc)
    if "staff" in extras:
        add_cyl(name+"_Staff", (0.28*h, -0.02*h, 0.55*h), 0.012*h, 0.92*h, metal)
        add_sphere(name+"_Orb", (0.28*h, -0.02*h, 1.04*h), 0.058*h, emit_mat(name+"_orb", acc.color if hasattr(acc,'color') else [0.4,0.8,1.0], 3.0))

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"])

def build_env():
    reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    ground = toon_mat("ground", [0.10,0.15,0.11] if etype in ("forest","village") else [0.14,0.13,0.19], 0.5)
    stone  = toon_mat("stone",  [0.38,0.38,0.46], 0.45)
    wood   = toon_mat("wood",   [0.28,0.16,0.08], 0.45)
    leaf   = toon_mat("leaf",   [0.08,0.35,0.13], 0.42)
    glow   = emit_mat("glow",   [0.45,0.85,1.0], 4.5)
    moon   = emit_mat("moon",   [0.95,0.95,1.0], 5.0)

    add_cube("Ground", (0,0,-0.05), (60,60,0.1), ground)
    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World"); bpy.context.scene.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get("Background")
    sky_col = (0.015,0.025,0.085,1) if etype in ("bell_tower","ruins","forest") else (0.06,0.10,0.20,1)
    if bg:
        bg.inputs[0].default_value = sky_col
        bg.inputs[1].default_value = 0.7

    # Distant moon
    add_sphere("Moon", (12, 22, 14), 2.2, moon, seg=16, ring=10)

    def tree(x,y,s=1.0):
        add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x,y,1.2*s), 0.14*s, 2.4*s, wood, verts=8)
        add_cone(f"Leaf1_{x:.1f}_{y:.1f}", (x,y,2.7*s), 1.1*s, 0.15*s, 1.8*s, leaf, verts=8)
        add_cone(f"Leaf2_{x:.1f}_{y:.1f}", (x,y,3.6*s), 0.75*s, 0.1*s, 1.5*s, leaf, verts=8)

    def tower(x,y,rad=1.7,h=9.0):
        add_cyl(f"Tower_{x}_{y}", (x,y,h/2), rad, h, stone, verts=12)
        add_cone(f"Roof_{x}_{y}", (x,y,h+1.5), rad*1.35, 0.15, 3.0, stone, verts=12)
        add_cube(f"Slit_{x}_{y}", (x-rad*0.98,y,h*0.65), (0.05, 0.6, 1.0), glow)

    if etype == "bell_tower":
        tower(0, 5.5, 2.2, 11.0)
        add_torus("BellRing", (0,5.5,8.5), 1.6, 0.15, glow, rot=(math.radians(90),0,0))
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
    else:
        for _ in range(5):
            x,y = rnd.uniform(-10,10), rnd.uniform(-8,8)
            add_cube(f"House_{x:.1f}", (x,y,1.2), (2.4,2.8,2.4), stone)
            add_cone(f"RoofH_{x:.1f}", (x,y,3.1), 2.2, 0.1, 1.5, wood, verts=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"])

def build_prop():
    reset()
    kind = CFG.get("kind", "sword")
    wood = toon_mat("wood", [0.35,0.22,0.12], 0.5)
    metal= toon_mat("metal", [0.68,0.72,0.80], 0.35)
    glow = emit_mat("glow", [0.7,0.9,1.0], 5.0)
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

def rig_char():
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    h = float(CFG.get("height", 1.75))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes: return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    body = bpy.context.active_object; body.name = "CharacterBody"

    bpy.ops.object.armature_add(location=(0,0,0))
    arm = bpy.context.active_object; arm.name = "Rig"
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb): eb.remove(b)

    def bn(n, hd, tl, par=None):
        b = eb.new(n); b.head = hd; b.tail = tl
        if par: b.parent = par
        return b

    root = bn("root", (0,0,0), (0,0,0.08))
    hips = bn("hips", (0,0,0.49*h), (0,0,0.60*h), root)
    spine = bn("spine", (0,0,0.60*h), (0,0,0.78*h), hips)
    chest = bn("chest", (0,0,0.78*h), (0,0,0.86*h), spine)
    neck = bn("neck", (0,0,0.86*h), (0,0,0.91*h), chest)
    head = bn("head", (0,0,0.91*h), (0,0,1.03*h), neck)
    bn("jaw", (0, -0.04*h, 0.87*h), (0, -0.13*h, 0.84*h), head)
    for s, sx in (("L",1),("R",-1)):
        sh = bn("shoulder."+s, (0.04*h*sx,0,0.84*h), (0.15*h*sx,0,0.80*h), chest)
        ua = bn("upper_arm."+s, (0.15*h*sx,0,0.80*h), (0.19*h*sx,0,0.56*h), sh)
        fa = bn("forearm."+s, (0.19*h*sx,0,0.56*h), (0.23*h*sx,0,0.36*h), ua)
        bn("hand."+s, (0.23*h*sx,0,0.36*h), (0.25*h*sx,0,0.28*h), fa)
        th = bn("thigh."+s, (0.06*h*sx,0,0.49*h), (0.065*h*sx,0,0.27*h), hips)
        sh2 = bn("shin."+s, (0.065*h*sx,0,0.27*h), (0.065*h*sx,0,0.05*h), th)
        bn("foot."+s, (0.065*h*sx,0,0.05*h), (0.065*h*sx,-0.14*h,0.02*h), sh2)

    bpy.ops.object.mode_set(mode="OBJECT")

    vgroups = {}
    for bname in ["hips","spine","chest","head","jaw","upper_arm.L","forearm.L","hand.L",
                  "upper_arm.R","forearm.R","hand.R","thigh.L","shin.L","foot.L",
                  "thigh.R","shin.R","foot.R"]:
        vgroups[bname] = body.vertex_groups.new(name=bname)

    for v in body.data.vertices:
        co = body.matrix_world @ v.co
        z, x, y = co.z / h, co.x / h, co.y / h
        if 0.82 < z < 0.885 and y < -0.06:
            grp = "jaw"
        elif z > 0.86: grp = "head"
        elif z > 0.76: grp = "chest"
        elif z > 0.58: grp = "spine"
        elif z > 0.44: grp = "hips"
        elif z > 0.27:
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

def animate_char():
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm: return
    action = CFG.get("action", "talk")
    frames = int(CFG.get("frames", 12))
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
            kf("head", f, rot=(math.sin(t*1.6)*0.06, 0, math.sin(t*0.8)*0.09))
            kf("jaw", f, rot=(abs(math.sin(t*3.0))*0.35, 0, 0))
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("upper_arm.L", f, rot=(0, 0.25 + math.sin(t)*0.10, 0))
            kf("upper_arm.R", f, rot=(0, -0.25 - math.sin(t)*0.10, 0))
        elif action == "walk":
            kf("thigh.L", f, rot=(math.sin(t)*0.65, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t+math.pi)*0.65, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t+0.6))*0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t+math.pi+0.6))*0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t+math.pi)*0.5, 0, 0))
            kf("upper_arm.R", f, rot=(math.sin(t)*0.5, 0, 0))
            kf("hips", f, loc=(0, 0, abs(math.sin(t))*0.02))
        elif action == "combat":
            swing = math.sin(t*2)
            kf("upper_arm.R", f, rot=(-1.2*abs(swing), 0, 0.35*swing))
            kf("forearm.R", f, rot=(-0.7*abs(swing), 0, 0))
            kf("chest", f, rot=(0, 0, 0.28*swing))
            kf("thigh.L", f, rot=(0.35*abs(swing), 0, 0))
            kf("thigh.R", f, rot=(-0.35*abs(swing), 0, 0))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action)

def render_scene():
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])
    for c in CFG.get("chars", []):
        if not os.path.exists(c["blend"]): continue
        with bpy.data.libraries.load(c["blend"], link=False) as (df, dt):
            dt.objects = df.objects; dt.actions = df.actions
        imported_objs = [o for o in (dt.objects or []) if o]
        imported_acts = [a for a in (dt.actions or []) if a]
        for obj in imported_objs: bpy.context.collection.objects.link(obj)
        for obj in imported_objs:
            if obj.type == "ARMATURE" and imported_acts:
                if obj.animation_data is None: obj.animation_data_create()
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
                if obj.parent is None:
                    obj.location = (obj.location.x + p["loc"][0],
                                    obj.location.y + p["loc"][1],
                                    obj.location.z + p["loc"][2])
    bpy.context.view_layer.update()

    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        add_torus("VFX_Circle", (0,0,0.08), 2.4, 0.05, emit_mat("vfx_m", [0.3,0.8,1.0], 6.0))
    elif vfx == "energy_aura":
        add_sphere("VFX_Aura", (0,0,1.0), 0.72, emit_mat("vfx_a", [1.0,0.35,0.2], 5.0), scale=(0.9,0.9,1.2))

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    frames = int(CFG.get("frames", 12))
    shot_type = CFG.get("shot_type", "wide")
    if shot_type == "proto":
        cam_d.lens = 50
        cam.location = (-1.1, -2.6, 1.55); cam.rotation_euler = (math.radians(84), 0, math.radians(-24))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        cam.location = (-1.25, -2.4, 1.52); cam.keyframe_insert("location", frame=frames)
    elif shot_type == "anta":
        cam_d.lens = 50
        cam.location = (1.1, -2.6, 1.55); cam.rotation_euler = (math.radians(84), 0, math.radians(24))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        cam.location = (1.25, -2.4, 1.52); cam.keyframe_insert("location", frame=frames)
    else:
        cam_d.lens = float(CFG.get("lens", 28))
        move = CFG.get("camera_move", "dolly_in")
        if move == "dolly_in":
            cam.location = (0,-8.0,2.4); cam.rotation_euler = (math.radians(83),0,0)
            cam.keyframe_insert("location", frame=1)
            cam.location = (0,-5.2,2.4); cam.keyframe_insert("location", frame=frames)
        elif move == "pan_left":
            cam.location = (2.4,-6.5,2.4); cam.rotation_euler = (math.radians(83),0,0)
            cam.keyframe_insert("location", frame=1)
            cam.location = (-2.4,-6.5,2.4); cam.keyframe_insert("location", frame=frames)
        else:
            for f, ang in [(1,-0.35),(frames,0.35)]:
                cam.location = (math.sin(ang)*7.0, -math.cos(ang)*7.0, 2.4)
                cam.rotation_euler = (math.radians(83),0,ang)
                cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

    lmode = CFG.get("lighting", "moonlit")
    ld = bpy.data.lights.new("Key","SUN")
    lo = bpy.data.objects.new("Key", ld)
    bpy.context.collection.objects.link(lo)
    if lmode == "moonlit":
        ld.energy = 2.4; ld.color = (0.65,0.80,1.0); lo.rotation_euler = (math.radians(55),0,math.radians(30))
    elif lmode == "firelit":
        ld.energy = 3.8; ld.color = (1.0,0.52,0.22); lo.rotation_euler = (math.radians(70),0,math.radians(-30))
    elif lmode == "sunlit":
        ld.energy = 4.5; ld.color = (1.0,0.95,0.85); lo.rotation_euler = (math.radians(48),0,math.radians(-40))
    else:
        ld.energy = 3.0; ld.color = (1.0,0.65,0.45); lo.rotation_euler = (math.radians(75),0,math.radians(55))

    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 8))
    sc.cycles.use_denoising = True
    sc.render.resolution_x = int(CFG.get("width", 512))
    sc.render.resolution_y = int(CFG.get("height", 288))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")

    # Anime flat color + ink outlines (safe for Blender 4.2+)
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    sc.render.use_freestyle = False
    try:
        vl = bpy.context.view_layer
        if not vl.freestyle_settings.linesets:
            ls = vl.freestyle_settings.linesets.new("InkLine")
        else:
            ls = vl.freestyle_settings.linesets[0]
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("InkStyle")
        ls.select_silhouette = True
        ls.select_border = True
        ls.select_crease = True
        ls.linestyle.color = (0.0, 0.0, 0.0)
        ls.linestyle.thickness = 1.6
        sc.render.use_freestyle = True
    except Exception as e:
        print("FREESTYLE_WARN:", e)
        sc.render.use_freestyle = False
    except Exception as e:
        print("FREESTYLE_WARN:", e)
        sc.render.use_freestyle = False

    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"], shot_type)

if MODE == "char": build_char()
elif MODE == "env": build_env()
elif MODE == "prop": build_prop()
elif MODE == "rig": rig_char()
elif MODE == "anim": animate_char()
elif MODE == "render": render_scene()
else:
    print("UNKNOWN_MODE", MODE); sys.exit(1)
