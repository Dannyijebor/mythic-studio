import bpy, sys, json, math, os, random
from mathutils import Vector

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG["mode"]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def toon_mat(name, rgb, shade=0.48):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.9
    try: bsdf.inputs["Specular IOR Level"].default_value = 0.12
    except: pass
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs[1].default_value = (rgb[0]*shade, rgb[1]*shade, rgb[2]*shade, 1)
    mix.inputs[2].default_value = (rgb[0], rgb[1], rgb[2], 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    try:
        bsdf.inputs["Emission Color"].default_value = (rgb[0]*0.25, rgb[1]*0.25, rgb[2]*0.25, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.35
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

def add_sphere(name, loc, rad, m, scale=(1,1,1), seg=16, ring=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=rad, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale; o.data.materials.append(m); return o

def add_cyl(name, loc, rad, dep, m, rot=(0,0,0), verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=dep, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_cube(name, loc, size, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if isinstance(size,(int,float)): size=(size,size,size)
    o.scale = size; o.data.materials.append(m); return o

def add_cone(name, loc, r1, r2, dep, m, rot=(0,0,0), verts=10):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=dep, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def add_torus(name, loc, major, minor, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o

def build_weapon(name, kind, h, hand_x, hand_z, hair_m, metal_m, acc_m, glow_m):
    x = hand_x
    if kind == "katana":
        add_cube(name+"_Blade", (x+0.03*h, -0.03*h, hand_z+0.28*h), (0.015*h, 0.006*h, 0.56*h), metal_m, rot=(0,0,math.radians(-8)))
        add_cube(name+"_Guard", (x+0.02*h, -0.02*h, hand_z+0.02*h), (0.09*h, 0.018*h, 0.018*h), acc_m)
        add_cyl(name+"_Grip", (x+0.015*h, -0.02*h, hand_z-0.07*h), 0.012*h, 0.15*h, acc_m)
        add_cube(name+"_Sheath", (x-0.08*h, 0.08*h, 0.42*h), (0.022*h, 0.03*h, 0.55*h), hair_m, rot=(math.radians(18),0,math.radians(14)))
    elif kind == "staff":
        add_cyl(name+"_Shaft", (x+0.03*h, -0.02*h, 0.62*h), 0.012*h, 1.15*h, acc_m)
        add_torus(name+"_StaffRing", (x+0.03*h, -0.02*h, 1.20*h), 0.065*h, 0.010*h, metal_m)
        add_sphere(name+"_StaffOrb", (x+0.03*h, -0.02*h, 1.20*h), 0.035*h, glow_m)
    elif kind == "spear":
        add_cyl(name+"_Shaft", (x+0.03*h, -0.02*h, 0.62*h), 0.010*h, 1.35*h, acc_m)
        add_cone(name+"_Blade", (x+0.03*h, -0.02*h, 1.34*h), 0.035*h, 0.002*h, 0.24*h, metal_m, rot=(math.pi,0,0), verts=6)
    elif kind == "twin_daggers":
        add_cube(name+"_Dag1", (x+0.02*h, -0.03*h, hand_z+0.05*h), (0.015*h, 0.006*h, 0.26*h), metal_m)
        add_cube(name+"_Dag2", (x-0.25*h, -0.03*h, hand_z+0.05*h), (0.015*h, 0.006*h, 0.26*h), metal_m)
    elif kind == "gauntlets":
        add_sphere(name+"_GauntR", (x+0.04*h, -0.02*h, hand_z), 0.065*h, metal_m)
        add_sphere(name+"_GauntL", (x-0.34*h, -0.02*h, hand_z), 0.065*h, metal_m)
    elif kind == "fan":
        add_cone(name+"_Fan", (x+0.02*h, -0.05*h, hand_z+0.04*h), 0.18*h, 0.02*h, 0.035*h, acc_m, rot=(math.radians(70),0,math.radians(-20)), verts=12)
    elif kind == "lantern_chain":
        add_torus(name+"_Chain", (x+0.02*h, -0.02*h, hand_z-0.06*h), 0.045*h, 0.007*h, metal_m)
        add_sphere(name+"_LantGlow", (x+0.03*h, -0.04*h, hand_z-0.16*h), 0.045*h, glow_m)
    else:
        add_cyl(name+"_Rod", (x+0.02*h, -0.02*h, hand_z+0.15*h), 0.010*h, 0.42*h, metal_m)

def build_hair(name, style, h, hair_m):
    add_sphere(name+"_HairCap", (0,0.015*h,0.935*h), 0.142*h, hair_m, scale=(1.02,1.02,0.88))
    if style == "long":
        add_cube(name+"_HairBack", (0,0.085*h,0.73*h), (0.24*h,0.065*h,0.44*h), hair_m, rot=(math.radians(-8),0,0))
        for sx in (-1,1):
            add_cube(f"{name}_HairSide{sx}", (0.13*h*sx,0.01*h,0.78*h), (0.055*h,0.07*h,0.36*h), hair_m, rot=(0,math.radians(6*sx),0))
    elif style == "ponytail":
        add_sphere(name+"_HairTie", (0,0.10*h,0.91*h), 0.045*h, hair_m)
        add_cone(name+"_Pony", (0,0.19*h,0.75*h), 0.085*h, 0.015*h, 0.42*h, hair_m, rot=(math.radians(-28),0,0), verts=8)
    elif style == "bob":
        add_sphere(name+"_HairBob", (0,0.01*h,0.88*h), 0.15*h, hair_m, scale=(1.02,0.92,0.78))
    elif style == "wild":
        for i in range(9):
            ang = -0.9 + i*0.225
            add_cone(f"{name}_Wild{i}", (math.sin(ang)*0.10*h,0.05*h,0.97*h), 0.035*h, 0.003*h, 0.19*h, hair_m,
                     rot=(math.radians(-30), ang*0.8, 0), verts=6)
    elif style == "medium":
        add_cube(name+"_HairMed", (0,0.08*h,0.80*h), (0.22*h,0.05*h,0.24*h), hair_m, rot=(math.radians(-6),0,0))
    else:
        for i in range(7):
            ang = -0.75 + i*0.25
            add_cone(f"{name}_Spike{i}", (math.sin(ang)*0.085*h,0.06*h,0.97*h), 0.032*h, 0.003*h, 0.16*h, hair_m,
                     rot=(math.radians(-28), ang*0.6, 0), verts=6)
    for i, sx in enumerate((-1, 1)):
        add_cone(f"{name}_Bang{i}", (0.06*h*sx, -0.08*h, 0.955*h), 0.028*h, 0.003*h, 0.13*h, hair_m,
                 rot=(math.radians(140), math.radians(15*sx), 0), verts=6)

def build_char():
    reset()
    name = CFG.get("name", "Hero"); h = float(CFG.get("height", 1.75))
    w = 0.92 if CFG.get("build") == "slim" else (1.06 if CFG.get("build") == "broad" else 1.0)
    cols = CFG.get("colors", {})
    skin = toon_mat(name+"_skin", cols.get("skin",[0.95,0.82,0.72]), 0.76)
    hair = toon_mat(name+"_hair", cols.get("hair",[0.08,0.08,0.16]), 0.46)
    top  = toon_mat(name+"_top",  cols.get("top",[0.16,0.30,0.72]), 0.46)
    bot  = toon_mat(name+"_bottom", cols.get("bottom",[0.09,0.09,0.16]), 0.46)
    acc  = toon_mat(name+"_accent", cols.get("accent",[0.85,0.25,0.20]), 0.44)
    dark = toon_mat(name+"_inner", [0.06,0.06,0.08], 0.5)
    white= emit_mat(name+"_eye_w", [0.98,0.98,1.0], 0.75)
    eye_col = cols.get("accent",[0.2,0.55,0.95])
    iris = emit_mat(name+"_eye_i", eye_col, 1.15)
    pupil= emit_mat(name+"_eye_p", [0.02,0.02,0.04], 0.05)
    mouth= emit_mat(name+"_mouth", [0.28,0.07,0.09], 0.25)
    metal= toon_mat(name+"_metal", [0.68,0.72,0.80], 0.34)
    glow = emit_mat(name+"_weapon_glow", cols.get("accent",[0.5,0.85,1.0]), 3.2)

    # Head + face
    add_sphere(name+"_Head", (0,0,0.90*h), 0.132*h, skin, scale=(0.96,1.0,1.06))
    add_sphere(name+"_Chin", (0,-0.025*h,0.855*h), 0.085*h, skin, scale=(0.9,0.9,0.8))
    for sx in (-1,1):
        add_sphere(f"{name}_Ear{sx}", (0.128*h*sx,0,0.90*h), 0.022*h, skin)
        add_sphere(f"{name}_Sclera{sx}", (0.052*h*sx,-0.118*h,0.91*h), 0.033*h, white, scale=(0.92,0.32,1.28))
        add_sphere(f"{name}_Iris{sx}", (0.052*h*sx,-0.131*h,0.908*h), 0.021*h, iris, scale=(1.0,0.30,1.28))
        add_sphere(f"{name}_Pupil{sx}", (0.052*h*sx,-0.137*h,0.908*h), 0.010*h, pupil, scale=(1.0,0.28,1.25))
        add_sphere(f"{name}_Shine{sx}", (0.044*h*sx,-0.140*h,0.923*h), 0.007*h, white)
        add_sphere(f"{name}_Shine2{sx}", (0.060*h*sx,-0.140*h,0.898*h), 0.004*h, white)
        add_cube(f"{name}_Lash{sx}", (0.052*h*sx,-0.128*h,0.932*h), (0.056*h,0.012*h,0.010*h), hair,
                 rot=(0, math.radians(-10*sx), 0))
        add_cube(f"{name}_Brow{sx}", (0.052*h*sx,-0.126*h,0.952*h), (0.055*h,0.012*h,0.009*h), hair,
                 rot=(0, math.radians(-12*sx), 0))
    add_cone(name+"_Nose", (0,-0.136*h,0.885*h), 0.010*h, 0.002*h, 0.025*h, skin, rot=(math.radians(90),0,0), verts=6)
    add_sphere(name+"_Mouth", (0,-0.128*h,0.850*h), 0.018*h, mouth, scale=(1.35,0.35,0.75))
    build_hair(name, CFG.get("hair_style", "spiky"), h, hair)

    # Neck + torso + outfit
    add_cyl(name+"_Neck", (0,0,0.81*h), 0.034*h, 0.075*h, skin)
    add_sphere(name+"_Chest", (0,0,0.66*h), 0.155*h*w, top, scale=(1.0,0.62,1.25))
    add_sphere(name+"_Waist", (0,0,0.54*h), 0.12*h*w, top, scale=(1.0,0.62,0.8))
    add_sphere(name+"_Hips", (0,0,0.48*h), 0.135*h*w, bot, scale=(1.0,0.65,0.8))
    add_torus(name+"_Belt", (0,0,0.51*h), 0.128*h*w, 0.018*h, acc)
    add_cube(name+"_Buckle", (0,-0.12*h,0.51*h), (0.055*h,0.02*h,0.045*h), metal)

    fashion = set(CFG.get("fashion", []) + CFG.get("extras", []))
    # Inner collar
    add_cyl(name+"_Collar", (0,0,0.795*h), 0.055*h, 0.055*h, acc)
    if "coat" in fashion or "haori" in fashion:
        add_cube(name+"_CoatBack", (0,0.06*h,0.55*h), (0.29*h*w,0.022*h,0.47*h), top, rot=(math.radians(-6),0,0))
        for sx in (-1,1):
            add_cube(f"{name}_CoatFront{sx}", (0.10*h*sx,-0.115*h,0.58*h), (0.10*h,0.02*h,0.42*h), top, rot=(0,0,math.radians(4*sx)))
            add_cube(f"{name}_CoatTail{sx}", (0.13*h*sx,0.02*h,0.34*h), (0.13*h,0.055*h,0.30*h), top, rot=(math.radians(-8),0,math.radians(8*sx)))
    if "kimono_sleeves" in fashion:
        for sx in (-1,1):
            add_cone(f"{name}_Sleeve{sx}", (0.20*h*w*sx,0,0.62*h), 0.08*h, 0.05*h, 0.30*h, top, rot=(0,math.radians(15*sx),0), verts=10)
    if "armor_plate" in fashion:
        add_sphere(name+"_ChestPlate", (0,-0.04*h,0.69*h), 0.145*h*w, metal, scale=(1.0,0.45,0.85))
        for sx in (-1,1):
            add_sphere(f"{name}_Pauldron{sx}", (0.19*h*w*sx,0,0.79*h), 0.075*h, metal, scale=(1.1,0.9,0.65))
            add_cube(f"{name}_Tasset{sx}", (0.10*h*sx,-0.06*h,0.44*h), (0.11*h,0.025*h,0.14*h), metal)
    if "shoulder_guard" in fashion or "arm_guard" in fashion:
        for sx in (-1,1):
            add_sphere(f"{name}_ShGuard{sx}", (0.19*h*w*sx,0,0.78*h), 0.052*h, acc)
    if "cape" in fashion or "hooded_cloak" in fashion:
        add_cube(name+"_Cape", (0,0.115*h,0.58*h), (0.35*h*w,0.018*h,0.54*h), acc, rot=(math.radians(-9),0,0))
        add_torus(name+"_CapeClasp", (0,-0.07*h,0.80*h), 0.045*h, 0.010*h, metal)
    if "scarf" in fashion:
        add_torus(name+"_Scarf", (0,0,0.805*h), 0.070*h, 0.032*h, acc)
        add_cube(name+"_ScarfTail", (0.09*h,0.07*h,0.66*h), (0.055*h,0.02*h,0.30*h), acc, rot=(math.radians(-14),0,math.radians(10)))
    if "mask" in fashion:
        add_sphere(name+"_Mask", (0,-0.11*h,0.88*h), 0.105*h, dark, scale=(0.95,0.35,0.75))
    if "goggles" in fashion:
        for sx in (-1,1):
            add_torus(f"{name}_Goggle{sx}", (0.052*h*sx,-0.132*h,0.945*h), 0.035*h, 0.010*h, metal, rot=(math.radians(90),0,0))
    if "ribbon" in fashion:
        add_sphere(name+"_RibbonKnot", (0,0.09*h,0.89*h), 0.035*h, acc)
        for sx in (-1,1):
            add_cube(f"{name}_Ribbon{sx}", (0.08*h*sx,0.13*h,0.76*h), (0.045*h,0.015*h,0.28*h), acc, rot=(math.radians(-20),0,math.radians(14*sx)))
    if "shrine_skirt" in fashion:
        add_cone(name+"_Skirt", (0,0,0.36*h), 0.20*h*w, 0.12*h*w, 0.26*h, acc, verts=12)
    if "robe" in fashion:
        add_cone(name+"_Robe", (0,0,0.32*h), 0.21*h*w, 0.13*h*w, 0.40*h, top, verts=12)
    if "chain" in fashion:
        add_torus(name+"_ChainBelt", (0,0,0.50*h), 0.15*h*w, 0.012*h, metal, rot=(math.radians(10),0,0))

    # Arms
    for side, sx in (("L",1),("R",-1)):
        x = 0.195*h*w*sx
        add_sphere(name+"_Shld"+side, (x,0,0.78*h), 0.048*h, top)
        add_cyl(name+"_UA"+side, (x,0,0.67*h), 0.037*h, 0.22*h, top, rot=(0, math.radians(12*sx),0))
        add_cyl(name+"_FA"+side, (x+0.04*h*sx,0,0.47*h), 0.032*h, 0.22*h, acc, rot=(0, math.radians(8*sx),0))
        add_sphere(name+"_Glove"+side if "gloves" in fashion else name+"_Hand"+side,
                   (x+0.06*h*sx,0,0.34*h), 0.042*h, acc if "gloves" in fashion else skin)

    # Legs/boots
    for side, sx in (("L",1),("R",-1)):
        x = 0.062*h*sx
        add_cyl(name+"_Thigh"+side, (x,0,0.33*h), 0.052*h, 0.28*h, bot)
        add_cyl(name+"_Shin"+side, (x,0,0.14*h), 0.040*h, 0.24*h, bot)
        add_cube(name+"_Boot"+side, (x,-0.035*h,0.035*h), (0.072*h,0.155*h,0.075*h), acc)
        add_cube(name+"_BootCuff"+side, (x,0,0.22*h), (0.085*h,0.085*h,0.035*h), metal if "boots" in fashion else acc)

    weapon = CFG.get("weapon", "")
    build_weapon(name, weapon, h, -0.24*h*w, 0.34*h, hair, metal, acc, glow)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"], weapon, CFG.get("hair_style", ""))

def build_prop():
    reset()
    kind = CFG.get("kind", "lantern")
    wood = toon_mat("wood", [0.35,0.22,0.12], 0.5)
    metal= toon_mat("metal", [0.68,0.72,0.80], 0.35)
    glow = emit_mat("glow", [1.0,0.82,0.45], 5.0)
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
        add_torus("Handle", (0,0,0.34), 0.07, 0.008, metal)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])

def import_asset(path):
    if not path or not os.path.exists(path):
        return []
    before = set(bpy.data.objects)
    try:
        if path.endswith((".gltf", ".glb")):
            bpy.ops.import_scene.gltf(filepath=path)
        elif path.endswith(".fbx"):
            bpy.ops.import_scene.fbx(filepath=path)
        elif path.endswith(".blend"):
            with bpy.data.libraries.load(path, link=False) as (df, dt):
                dt.objects = df.objects
            for obj in dt.objects:
                if obj:
                    bpy.context.collection.objects.link(obj)
    except Exception as e:
        print("IMPORT_WARN", path, e)
    return [o for o in bpy.data.objects if o not in before]

def bbox_height(objs):
    minz, maxz = 1e9, -1e9
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            minz = min(minz, co.z); maxz = max(maxz, co.z)
    return max(0.1, maxz - minz) if maxz > minz else 1.0

def place_asset_objs(objs, loc, rot_z, target_height):
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        return
    # compute bounding box center & height
    mins = Vector((1e9,1e9,1e9)); maxs = Vector((-1e9,-1e9,-1e9))
    for o in meshes:
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            mins.x=min(mins.x,co.x); mins.y=min(mins.y,co.y); mins.z=min(mins.z,co.z)
            maxs.x=max(maxs.x,co.x); maxs.y=max(maxs.y,co.y); maxs.z=max(maxs.z,co.z)
    size = maxs - mins
    height = max(0.1, size.z)
    scale = target_height / height
    center = (mins + maxs) / 2.0
    # create empty parent, scale/rotate/position
    bpy.ops.object.empty_add(location=loc)
    parent = bpy.context.active_object
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (scale, scale, scale)
    for o in meshes:
        if o.parent is None:
            o.parent = parent
            o.matrix_parent_inverse = parent.matrix_world.inverted()
    # shift so base sits at loc z and centered horizontally
    for o in meshes:
        if o.parent == parent:
            o.location -= center
    parent.location = (loc[0], loc[1], loc[2] + target_height * 0.0)

def build_env():
    reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    pal = CFG.get("palette", {}) or {}
    ground_rgb = pal.get("ground", [0.12, 0.15, 0.13])
    accent_rgb = pal.get("accent", [0.8, 0.55, 0.25])
    sky_rgb = pal.get("sky", [0.02, 0.03, 0.08])

    ground = toon_mat("ground", ground_rgb, 0.5)
    stone  = toon_mat("stone",  [0.36,0.36,0.42], 0.46)
    darkstone = toon_mat("darkstone", [0.16,0.16,0.20], 0.46)
    wood   = toon_mat("wood",   [0.30,0.18,0.09], 0.46)
    leaf   = toon_mat("leaf",   [0.07,0.32,0.12] if etype in ("forest","shrine") else [0.22,0.30,0.12], 0.44)
    blossom= toon_mat("blossom",[0.95,0.45,0.65], 0.44)
    glow   = emit_mat("glow", accent_rgb, 4.5)
    water  = toon_mat("water", [0.02,0.08,0.12], 0.12)
    try: water.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.4
    except: pass

    # Ground
    add_cube("Ground", (0,0,-0.06), (80,80,0.12), ground)

    # World / HDRI
    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World"); bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdri = CFG.get("hdri")
    if hdri and os.path.exists(hdri):
        env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
        try:
            env_tex.image = bpy.data.images.load(hdri, check_existing=True)
        except Exception as e:
            print("HDRI_LOAD_WARN", e)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(rnd.uniform(0, 360)))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env_tex.inputs["Vector"])
        nt.links.new(env_tex.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.75
    else:
        bg.inputs["Color"].default_value = (sky_rgb[0], sky_rgb[1], sky_rgb[2], 1)
        bg.inputs["Strength"].default_value = 0.8
        add_sphere("Moon", (12, 22, 14), 2.0, emit_mat("moon", [0.9,0.92,1.0], 4.0), seg=12, ring=8)
    nt.links.new(bg.outputs[0], out.inputs[0])

    # Import Poly Haven models
    models = CFG.get("models", []) or []
    for m in models:
        objs = import_asset(m.get("path"))
        if not objs:
            continue
        kind = (m.get("kind") or "prop").lower()
        if "tree" in kind:
            target_h = rnd.uniform(3.5, 6.5)
        elif "rock" in kind or "boulder" in kind:
            target_h = rnd.uniform(0.8, 2.2)
        elif "lantern" in kind:
            target_h = rnd.uniform(1.0, 1.5)
        elif "statue" in kind:
            target_h = rnd.uniform(2.4, 3.6)
        else:
            target_h = rnd.uniform(1.2, 2.6)
        ang = rnd.uniform(-1.2, 1.2)
        dist = rnd.uniform(3.2, 7.5)
        loc = (math.sin(ang)*dist, 1.5 + math.cos(ang)*dist*0.45, 0.0)
        place_asset_objs(objs, loc, rnd.uniform(0, 6.28), target_h)

    # Procedural environment details
    def tree(x,y,s=1.0, blossom=False):
        add_cyl(f"T_trunk_{x:.1f}_{y:.1f}", (x,y,1.25*s), 0.14*s, 2.5*s, wood, verts=7)
        lm = blossom if blossom else leaf
        add_cone(f"T_l1_{x:.1f}_{y:.1f}", (x,y,2.7*s), 1.15*s, 0.15*s, 1.7*s, lm, verts=7)
        add_cone(f"T_l2_{x:.1f}_{y:.1f}", (x,y,3.6*s), 0.78*s, 0.08*s, 1.4*s, lm, verts=7)
        add_cone(f"T_l3_{x:.1f}_{y:.1f}", (x,y,4.3*s), 0.45*s, 0.04*s, 1.1*s, lm, verts=7)

    def torii(x,y,s=1.0):
        for sx in (-1,1):
            add_cyl(f"ToriiP{sx}_{x:.1f}", (x+1.1*s*sx, y, 1.7*s), 0.14*s, 3.4*s, toon_mat(f"torii_red_{x:.1f}", [0.75,0.10,0.10], 0.45), verts=8)
        add_cube(f"ToriiTop_{x:.1f}", (x, y, 3.45*s), (3.0*s, 0.28*s, 0.24*s), darkstone)
        add_cube(f"ToriiTop2_{x:.1f}", (x, y, 3.15*s), (2.6*s, 0.18*s, 0.14*s), toon_mat(f"torii_red2_{x:.1f}", [0.75,0.10,0.10], 0.45))

    def tower(x,y,rad=1.8,h=9.0,tiers=2):
        add_cyl(f"Tower_{x}_{y}", (x,y,h/2), rad, h, stone, verts=10)
        for t in range(tiers):
            z = h - 0.5 + t*1.8
            add_cone(f"Roof_{x}_{y}_{t}", (x,y,z), rad*(1.55 - t*0.15), 0.12, 1.9, darkstone, verts=12)
        add_cube(f"Win_{x}_{y}", (x-rad*0.97,y,h*0.62), (0.05,0.55,0.9), glow)

    def lantern_post(x,y,z=0.0):
        add_cyl(f"LanPost_{x:.1f}_{y:.1f}", (x,y,0.7), 0.05, 1.4, wood, verts=6)
        add_cube(f"LanTop_{x:.1f}", (x,y,1.48), (0.32,0.32,0.06), darkstone)
        add_sphere(f"LanGlow_{x:.1f}", (x,y,1.28), 0.14, glow, seg=10, ring=6)

    def arch(x,y,s=1.0):
        for sx in (-1,1):
            add_cube(f"ArchCol{sx}_{x:.1f}", (x+1.0*s*sx,y,1.6*s), (0.45*s,0.45*s,3.2*s), stone)
        add_cube(f"ArchTop_{x:.1f}", (x,y,3.4*s), (2.6*s,0.5*s,0.45*s), stone)

    if etype == "bell_tower":
        tower(0, 5.5, 2.3, 11.5, tiers=3)
        add_torus("BellRing", (0,5.5,8.6), 1.6, 0.14, glow, rot=(math.radians(90),0,0))
        add_sphere("Bell", (0,5.5,8.6), 0.7, darkstone, scale=(0.8,0.8,1.2))
        lantern_post(-2.4,-1.8); lantern_post(2.4,-1.8)
        for _ in range(8):
            tree(rnd.uniform(-14,14), rnd.uniform(-10,-2), rnd.uniform(0.7,1.2), blossom=(rnd.random()<0.3))
    elif etype == "ruins":
        for _ in range(7):
            x,y = rnd.uniform(-9,9), rnd.uniform(-4,9)
            add_cyl(f"Pillar_{x:.1f}", (x,y,rnd.uniform(1.1,2.4)), 0.36, rnd.uniform(2.2,4.8), stone, verts=9)
        arch(-2.8, 5.5, 1.0); arch(2.8, 6.5, 1.1)
        add_torus("MagicCircle", (0,0,0.06), 2.2, 0.045, glow)
        add_torus("MagicCircle2", (0,0,0.07), 1.5, 0.030, glow)
        lantern_post(-3.2,-2.0); lantern_post(3.2,-2.0)
        for _ in range(5):
            tree(rnd.uniform(-14,14), rnd.uniform(-12,12), rnd.uniform(0.5,0.9))
    elif etype == "castle":
        tower(-4.5,6,1.8,8.2,2); tower(4.5,6,1.8,8.2,2); tower(0,9,2.5,12.2,3)
        for sx in (-1,1):
            add_cube(f"Wall{sx}", (sx*3.0,6.0,2.2), (4.8,0.6,4.4), stone)
            for i in range(4):
                add_cube(f"Crenel{sx}_{i}", (sx*3.0 - 1.8 + i*1.2,6.0,4.55), (0.6,0.65,0.7), stone)
        lantern_post(-2.4,-1.8); lantern_post(2.4,-1.8)
        for _ in range(5):
            tree(rnd.uniform(-12,12), rnd.uniform(-9,1), rnd.uniform(0.5,0.95))
    elif etype == "citadel":
        for sx in (-1,1):
            tower(sx*4.5,6,2.0,10,3)
        tower(0,10,2.7,13.5,3)
        for sx in (-1,0,1):
            add_cube(f"Bridge{sx}", (sx*2.2,0,0.06), (2.0,7.0,0.12), darkstone)
        for sx in (-1,1):
            add_cube(f"BridgeRail{sx}", (sx*3.2,0,0.55), (0.18,7.0,1.0), stone)
        add_torus("CitadelRing", (0,0,0.08), 2.6, 0.05, glow)
    elif etype == "forest":
        for _ in range(18):
            tree(rnd.uniform(-15,15), rnd.uniform(-12,14), rnd.uniform(0.75,1.35), blossom=(rnd.random()<0.22))
        for _ in range(6):
            x,y = rnd.uniform(-10,10), rnd.uniform(-8,8)
            add_cube(f"PathStone_{x:.1f}", (x,y,0.03), (rnd.uniform(0.6,1.2),rnd.uniform(0.5,0.9),0.06), stone,
                     rot=(0,0,rnd.uniform(0,3.14)))
    elif etype == "shrine":
        torii(0, 3.8, 1.1); torii(0, 6.8, 0.9)
        add_cube("ShrinePath", (0,3.0,0.04), (2.4,9.0,0.08), stone)
        for _ in range(10):
            tree(rnd.uniform(-13,13), rnd.uniform(-8,12), rnd.uniform(0.7,1.2), blossom=True)
        lantern_post(-2.0,1.5); lantern_post(2.0,1.5); lantern_post(-2.0,5.2); lantern_post(2.0,5.2)
    elif etype == "salt_marsh":
        add_cube("Water", (0,0,0.02), (42,42,0.03), water)
        add_torus("MarshRing", (0,0,0.05), 2.3, 0.04, glow)
        for _ in range(10):
            x,y = rnd.uniform(-12,12), rnd.uniform(-10,12)
            if abs(x) < 2.2: continue
            tree(x,y,rnd.uniform(0.6,1.1), blossom=False)
        for _ in range(8):
            x,y = rnd.uniform(-8,8), rnd.uniform(-6,8)
            add_cone(f"Reed_{x:.1f}", (x,y,0.45), 0.04, 0.01, 0.9, leaf, verts=5)
    elif etype == "cliff":
        add_cube("CliffL", (-6,0,-1.0), (7,14,3.0), stone)
        add_cube("CliffR", (6,0,-1.0), (7,14,3.0), stone)
        add_cube("CliffPath", (0,0,-0.08), (5,14,0.16), darkstone)
        add_cube("CloudSea", (0,6,-4.0), (60,60,0.2), water)
        lantern_post(-2.4,-1.5); lantern_post(2.4,-1.5)
        for _ in range(4):
            tree(rnd.uniform(-11,11), rnd.uniform(-8,8), rnd.uniform(0.6,1.0), blossom=False)
    elif etype == "bridge":
        add_cube("BridgeDeck", (0,0,0.05), (3.2,16,0.2), darkstone)
        for sx in (-1,1):
            add_cube(f"BridgeBeam{sx}", (sx*1.5,0,0.65), (0.18,16,1.1), stone)
        add_cube("BridgeWater", (0,0,-2.0), (50,50,0.2), water)
        lantern_post(-1.3,4.5); lantern_post(1.3,4.5); lantern_post(-1.3,-4.5); lantern_post(1.3,-4.5)
    else: # village
        for _ in range(5):
            x,y = rnd.uniform(-9,9), rnd.uniform(-7,9)
            if abs(x) < 2.2 and abs(y) < 2.5: continue
            add_cube(f"House_{x:.1f}_{y:.1f}", (x,y,1.15), (2.4,2.8,2.3), stone)
            add_cone(f"Roof_{x:.1f}_{y:.1f}", (x,y,2.95), 2.3, 0.12, 1.5, darkstone, verts=4)
            add_cube(f"Win_{x:.1f}", (x, y-1.42, 1.4), (0.55,0.06,0.55), glow)
        lantern_post(-2.0,-1.8); lantern_post(2.0,-1.8)
        for _ in range(5):
            tree(rnd.uniform(-13,13), rnd.uniform(-10,10), rnd.uniform(0.6,1.05), blossom=(rnd.random()<0.3))

    # Weather particles (small emissive spheres)
    weather = CFG.get("weather", "")
    if weather in ("fireflies", "embers", "petals", "snow", "sparks"):
        col = {"fireflies": [0.8,1.0,0.4], "embers": [1.0,0.45,0.15],
               "petals": [1.0,0.65,0.75], "snow": [0.9,0.95,1.0], "sparks": [1.0,0.85,0.4]}.get(weather, [1,1,1])
        pm = emit_mat("particles_" + weather, col, 2.8)
        for i in range(28):
            add_sphere(f"Particle{i}", (rnd.uniform(-9,9), rnd.uniform(-5,7), rnd.uniform(0.3,4.2)),
                       0.025 if weather != "petals" else 0.045, pm, seg=6, ring=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, "hdri=", bool(hdri), "models=", len(models))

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
    hips = bn("hips", (0,0,0.48*h), (0,0,0.60*h), root)
    spine = bn("spine", (0,0,0.60*h), (0,0,0.78*h), hips)
    chest = bn("chest", (0,0,0.78*h), (0,0,0.86*h), spine)
    neck = bn("neck", (0,0,0.86*h), (0,0,0.91*h), chest)
    head = bn("head", (0,0,0.91*h), (0,0,1.03*h), neck)
    bn("jaw", (0,-0.04*h,0.87*h), (0,-0.13*h,0.84*h), head)
    for s, sx in (("L",1),("R",-1)):
        sh = bn("shoulder."+s, (0.04*h*sx,0,0.84*h), (0.15*h*sx,0,0.80*h), chest)
        ua = bn("upper_arm."+s, (0.15*h*sx,0,0.80*h), (0.19*h*sx,0,0.56*h), sh)
        fa = bn("forearm."+s, (0.19*h*sx,0,0.56*h), (0.23*h*sx,0,0.36*h), ua)
        bn("hand."+s, (0.23*h*sx,0,0.36*h), (0.25*h*sx,0,0.28*h), fa)
        th = bn("thigh."+s, (0.06*h*sx,0,0.48*h), (0.065*h*sx,0,0.27*h), hips)
        sh2 = bn("shin."+s, (0.065*h*sx,0,0.27*h), (0.065*h*sx,0,0.05*h), th)
        bn("foot."+s, (0.065*h*sx,0,0.05*h), (0.065*h*sx,-0.14*h,0.02*h), sh2)
    bpy.ops.object.mode_set(mode="OBJECT")

    vgroups = {}
    for bname in ["hips","spine","chest","head","jaw","neck","upper_arm.L","forearm.L","hand.L",
                  "upper_arm.R","forearm.R","hand.R","thigh.L","shin.L","foot.L",
                  "thigh.R","shin.R","foot.R"]:
        vgroups[bname] = body.vertex_groups.new(name=bname)

    for v in body.data.vertices:
        co = body.matrix_world @ v.co
        x, y, z = co.x / h, co.y / h, co.z / h
        # back capes/coats stay with torso/hips
        if y > 0.09 and 0.25 < z < 0.82:
            grp = "chest" if z > 0.62 else ("spine" if z > 0.50 else "hips")
        elif 0.80 < z < 0.875 and y < -0.03 and abs(x) < 0.085:
            grp = "jaw"
        elif z > 0.865:
            grp = "head"
        elif z > 0.80 and abs(x) < 0.10:
            grp = "neck"
        elif z > 0.76:
            grp = "chest"
        elif z > 0.58:
            grp = "spine"
        elif z > 0.44:
            if abs(x) > 0.13:
                grp = "forearm." + ("L" if x >= 0 else "R")
            else:
                grp = "hips"
        elif z > 0.27:
            if abs(x) > 0.14:
                grp = "hand." + ("L" if x >= 0 else "R")
            elif abs(x) < 0.12:
                grp = "thigh." + ("L" if x >= 0 else "R")
            else:
                grp = "forearm." + ("L" if x >= 0 else "R")
        else:
            if abs(x) > 0.14:
                grp = "hand." + ("L" if x >= 0 else "R")
            else:
                grp = "shin." + ("L" if x >= 0 else "R")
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

    for f in range(1, frames + 1):
        t = f / max(1, frames) * 2 * math.pi
        if action == "talk":
            kf("head", f, rot=(math.sin(t*1.6)*0.06, 0, math.sin(t*0.8)*0.09))
            kf("jaw", f, rot=(abs(math.sin(t*3.0))*0.38, 0, 0))
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("upper_arm.L", f, rot=(0.15*math.sin(t), 0.28 + math.sin(t)*0.10, 0))
            kf("upper_arm.R", f, rot=(-0.12*math.sin(t), -0.28 - math.sin(t)*0.10, 0))
            kf("forearm.R", f, rot=(-0.15, 0, 0))
        elif action == "walk":
            kf("thigh.L", f, rot=(math.sin(t)*0.65, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t+math.pi)*0.65, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t+0.6))*0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t+math.pi+0.6))*0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t+math.pi)*0.5, 0, 0))
            kf("upper_arm.R", f, rot=(math.sin(t)*0.5, 0, 0))
            kf("hips", f, loc=(0, 0, abs(math.sin(t))*0.025))
            kf("head", f, rot=(0,0,math.sin(t)*0.05))
        elif action == "cast":
            kf("upper_arm.R", f, rot=(-1.25 + math.sin(t)*0.12, 0, 0.15))
            kf("forearm.R", f, rot=(-0.65, 0, 0))
            kf("upper_arm.L", f, rot=(-0.4, 0.3, 0))
            kf("chest", f, rot=(-0.08*math.sin(t), 0, 0))
            kf("head", f, rot=(-0.12 + math.sin(t)*0.04, 0, 0))
            kf("jaw", f, rot=(abs(math.sin(t*2.4))*0.30, 0, 0))
        elif action == "combat":
            swing = math.sin(t*2)
            kf("upper_arm.R", f, rot=(-1.3*abs(swing), 0, 0.38*swing))
            kf("forearm.R", f, rot=(-0.75*abs(swing), 0, 0))
            kf("chest", f, rot=(0, 0, 0.30*swing))
            kf("thigh.L", f, rot=(0.38*abs(swing), 0, 0))
            kf("thigh.R", f, rot=(-0.38*abs(swing), 0, 0))
            kf("jaw", f, rot=(0.18, 0, 0))
        else:
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("head", f, rot=(math.sin(t*0.7)*0.05, 0, math.sin(t*0.5)*0.06))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action)

def aim_camera(cam, pos, target):
    cam.location = Vector(pos)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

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
                obj.location = (obj.location.x + c["loc"][0], obj.location.y + c["loc"][1], obj.location.z + c["loc"][2])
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
                    obj.location = (obj.location.x + p["loc"][0], obj.location.y + p["loc"][1], obj.location.z + p["loc"][2])
    bpy.context.view_layer.update()

    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.8,0.8,1.0])
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = emit_mat("vfx_magic", acc, 5.0)
        add_torus("VFX_Ring1", (1.5, -0.8, 0.08), 1.15, 0.022, m)
        add_torus("VFX_Ring2", (1.5, -0.8, 0.10), 0.75, 0.016, m)
        add_torus("VFX_Ring3", (-1.5, 0.4, 0.08), 0.65, 0.015, m)
    elif vfx == "energy_aura":
        m = emit_mat("vfx_aura", acc, 4.0)
        # thin rings behind/around antagonist weapon, never opaque center
        add_torus("VFX_AuraRing1", (1.55, 0.15, 1.15), 0.55, 0.018, m, rot=(math.radians(18),0,0))
        add_torus("VFX_AuraRing2", (1.55, 0.15, 1.45), 0.38, 0.014, m, rot=(math.radians(-25),0,0))
        add_torus("VFX_AuraRing3", (-1.5, 0.0, 1.25), 0.35, 0.012, m, rot=(math.radians(12),0,0))
    elif vfx in ("petals", "fireflies", "embers", "sparks", "snow"):
        pass  # already in env

    # Camera
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    frames = int(CFG.get("frames", 12))
    shot_type = CFG.get("shot_type", "wide")
    p_loc = Vector((-1.5, 0.0, 1.0)); a_loc = Vector((1.5, 0.0, 1.0))

    if shot_type == "proto":
        cam_d.lens = 55
        aim_camera(cam, (-2.7, -2.5, 1.72), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (-2.55, -2.35, 1.68), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 2.6; cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "anta":
        cam_d.lens = 55
        aim_camera(cam, (2.7, -2.5, 1.78), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (2.55, -2.35, 1.72), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 2.6; cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "action":
        cam_d.lens = 28
        aim_camera(cam, (-3.4, -4.0, 1.15), (0.0, 0.0, 1.05))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (3.2, -3.8, 1.30), (0.0, 0.0, 1.10))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam.rotation_euler.rotate_axis("Z", math.radians(6))
    elif shot_type == "medium":
        cam_d.lens = 38
        aim_camera(cam, (-2.6, -4.6, 1.75), (0.0, 0.0, 1.25))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (-2.1, -4.0, 1.72), (0.0, 0.0, 1.28))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    else:  # wide
        cam_d.lens = float(CFG.get("lens", 28))
        move = CFG.get("camera_move", "dolly_in")
        if move == "dolly_in":
            aim_camera(cam, (0, -8.4, 2.55), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            aim_camera(cam, (0, -5.4, 2.45), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        elif move == "pan_left":
            aim_camera(cam, (2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            aim_camera(cam, (-2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        else:
            for f, ang in [(1, -0.35), (frames, 0.35)]:
                pos = (math.sin(ang)*7.2, -math.cos(ang)*7.2, 2.5)
                aim_camera(cam, pos, (0, 0, 1.2))
                cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 7.0; cam_d.dof.aperture_fstop = 4.0

    # Lights: key + fill + rim based on preset/palette
    lmode = CFG.get("lighting", "moonlit")
    key_col = (0.65, 0.80, 1.0) if lmode == "moonlit" else ((1.0, 0.55, 0.25) if lmode == "firelit" else ((1.0, 0.62, 0.45) if lmode == "twilight" else (1.0, 0.94, 0.82)))
    rim_col = (0.35, 0.85, 1.0) if lmode == "moonlit" else (1.0, 0.35, 0.20)
    key_energy = 3.0 if lmode != "sunlit" else 4.0

    kd = bpy.data.lights.new("Key", "SUN"); kd.energy = key_energy; kd.color = key_col
    ko = bpy.data.objects.new("Key", kd); bpy.context.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(52), 0, math.radians(35 if lmode != "twilight" else -45))

    # Rim/back area lights behind characters
    for idx, (loc, tgt, col, en) in enumerate([
        ((2.2, 2.2, 2.8), (0, 0, 1.3), rim_col, 450.0),
        ((-2.2, 2.0, 2.6), (0, 0, 1.3), tuple(1-c for c in rim_col), 220.0),
    ]):
        ld = bpy.data.lights.new(f"Rim{idx}", "AREA"); ld.energy = en; ld.color = col; ld.size = 2.0
        lo = bpy.data.objects.new(f"Rim{idx}", ld); bpy.context.collection.objects.link(lo)
        aim_camera(lo, loc, tgt)

    fd = bpy.data.lights.new("Fill", "AREA"); fd.energy = 90.0; fd.color = (0.85, 0.90, 1.0); fd.size = 3.0
    fo = bpy.data.objects.new("Fill", fd); bpy.context.collection.objects.link(fo)
    aim_camera(fo, (0, -4.5, 2.2), (0, 0, 1.2))

    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 10))
    sc.cycles.use_denoising = True
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in [l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else "None"
    except Exception:
        pass

    # Safe Freestyle ink outline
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
        ls.linestyle.thickness = 1.45
        sc.render.use_freestyle = True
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

def import_asset(path):
    if not path or not os.path.exists(path):
        return []
    before = set(bpy.data.objects)
    try:
        if path.endswith((".gltf", ".glb")):
            bpy.ops.import_scene.gltf(filepath=path)
        elif path.endswith(".fbx"):
            bpy.ops.import_scene.fbx(filepath=path)
        elif path.endswith(".blend"):
            with bpy.data.libraries.load(path, link=False) as (df, dt):
                dt.objects = df.objects
            for obj in dt.objects:
                if obj:
                    bpy.context.collection.objects.link(obj)
    except Exception as e:
        print("IMPORT_WARN", path, e)
    return [o for o in bpy.data.objects if o not in before]

def bbox_height(objs):
    minz, maxz = 1e9, -1e9
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            minz = min(minz, co.z); maxz = max(maxz, co.z)
    return max(0.1, maxz - minz) if maxz > minz else 1.0

def place_asset_objs(objs, loc, rot_z, target_height):
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        return
    # compute bounding box center & height
    mins = Vector((1e9,1e9,1e9)); maxs = Vector((-1e9,-1e9,-1e9))
    for o in meshes:
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            mins.x=min(mins.x,co.x); mins.y=min(mins.y,co.y); mins.z=min(mins.z,co.z)
            maxs.x=max(maxs.x,co.x); maxs.y=max(maxs.y,co.y); maxs.z=max(maxs.z,co.z)
    size = maxs - mins
    height = max(0.1, size.z)
    scale = target_height / height
    center = (mins + maxs) / 2.0
    # create empty parent, scale/rotate/position
    bpy.ops.object.empty_add(location=loc)
    parent = bpy.context.active_object
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (scale, scale, scale)
    for o in meshes:
        if o.parent is None:
            o.parent = parent
            o.matrix_parent_inverse = parent.matrix_world.inverted()
    # shift so base sits at loc z and centered horizontally
    for o in meshes:
        if o.parent == parent:
            o.location -= center
    parent.location = (loc[0], loc[1], loc[2] + target_height * 0.0)

def build_env():
    reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    pal = CFG.get("palette", {}) or {}
    ground_rgb = pal.get("ground", [0.12, 0.15, 0.13])
    accent_rgb = pal.get("accent", [0.8, 0.55, 0.25])
    sky_rgb = pal.get("sky", [0.02, 0.03, 0.08])

    ground = toon_mat("ground", ground_rgb, 0.5)
    stone  = toon_mat("stone",  [0.36,0.36,0.42], 0.46)
    darkstone = toon_mat("darkstone", [0.16,0.16,0.20], 0.46)
    wood   = toon_mat("wood",   [0.30,0.18,0.09], 0.46)
    leaf   = toon_mat("leaf",   [0.07,0.32,0.12] if etype in ("forest","shrine") else [0.22,0.30,0.12], 0.44)
    blossom= toon_mat("blossom",[0.95,0.45,0.65], 0.44)
    glow   = emit_mat("glow", accent_rgb, 4.5)
    water  = toon_mat("water", [0.02,0.08,0.12], 0.12)
    try: water.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.4
    except: pass

    # Ground
    add_cube("Ground", (0,0,-0.06), (80,80,0.12), ground)

    # World / HDRI
    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World"); bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdri = CFG.get("hdri")
    if hdri and os.path.exists(hdri):
        env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
        try:
            env_tex.image = bpy.data.images.load(hdri, check_existing=True)
        except Exception as e:
            print("HDRI_LOAD_WARN", e)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(rnd.uniform(0, 360)))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env_tex.inputs["Vector"])
        nt.links.new(env_tex.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.75
    else:
        bg.inputs["Color"].default_value = (sky_rgb[0], sky_rgb[1], sky_rgb[2], 1)
        bg.inputs["Strength"].default_value = 0.8
        add_sphere("Moon", (12, 22, 14), 2.0, emit_mat("moon", [0.9,0.92,1.0], 4.0), seg=12, ring=8)
    nt.links.new(bg.outputs[0], out.inputs[0])

    # Import Poly Haven models
    models = CFG.get("models", []) or []
    for m in models:
        objs = import_asset(m.get("path"))
        if not objs:
            continue
        kind = (m.get("kind") or "prop").lower()
        if "tree" in kind:
            target_h = rnd.uniform(3.5, 6.5)
        elif "rock" in kind or "boulder" in kind:
            target_h = rnd.uniform(0.8, 2.2)
        elif "lantern" in kind:
            target_h = rnd.uniform(1.0, 1.5)
        elif "statue" in kind:
            target_h = rnd.uniform(2.4, 3.6)
        else:
            target_h = rnd.uniform(1.2, 2.6)
        ang = rnd.uniform(-1.2, 1.2)
        dist = rnd.uniform(3.2, 7.5)
        loc = (math.sin(ang)*dist, 1.5 + math.cos(ang)*dist*0.45, 0.0)
        place_asset_objs(objs, loc, rnd.uniform(0, 6.28), target_h)

    # Procedural environment details
    def tree(x,y,s=1.0, blossom=False):
        add_cyl(f"T_trunk_{x:.1f}_{y:.1f}", (x,y,1.25*s), 0.14*s, 2.5*s, wood, verts=7)
        lm = blossom if blossom else leaf
        add_cone(f"T_l1_{x:.1f}_{y:.1f}", (x,y,2.7*s), 1.15*s, 0.15*s, 1.7*s, lm, verts=7)
        add_cone(f"T_l2_{x:.1f}_{y:.1f}", (x,y,3.6*s), 0.78*s, 0.08*s, 1.4*s, lm, verts=7)
        add_cone(f"T_l3_{x:.1f}_{y:.1f}", (x,y,4.3*s), 0.45*s, 0.04*s, 1.1*s, lm, verts=7)

    def torii(x,y,s=1.0):
        for sx in (-1,1):
            add_cyl(f"ToriiP{sx}_{x:.1f}", (x+1.1*s*sx, y, 1.7*s), 0.14*s, 3.4*s, toon_mat(f"torii_red_{x:.1f}", [0.75,0.10,0.10], 0.45), verts=8)
        add_cube(f"ToriiTop_{x:.1f}", (x, y, 3.45*s), (3.0*s, 0.28*s, 0.24*s), darkstone)
        add_cube(f"ToriiTop2_{x:.1f}", (x, y, 3.15*s), (2.6*s, 0.18*s, 0.14*s), toon_mat(f"torii_red2_{x:.1f}", [0.75,0.10,0.10], 0.45))

    def tower(x,y,rad=1.8,h=9.0,tiers=2):
        add_cyl(f"Tower_{x}_{y}", (x,y,h/2), rad, h, stone, verts=10)
        for t in range(tiers):
            z = h - 0.5 + t*1.8
            add_cone(f"Roof_{x}_{y}_{t}", (x,y,z), rad*(1.55 - t*0.15), 0.12, 1.9, darkstone, verts=12)
        add_cube(f"Win_{x}_{y}", (x-rad*0.97,y,h*0.62), (0.05,0.55,0.9), glow)

    def lantern_post(x,y,z=0.0):
        add_cyl(f"LanPost_{x:.1f}_{y:.1f}", (x,y,0.7), 0.05, 1.4, wood, verts=6)
        add_cube(f"LanTop_{x:.1f}", (x,y,1.48), (0.32,0.32,0.06), darkstone)
        add_sphere(f"LanGlow_{x:.1f}", (x,y,1.28), 0.14, glow, seg=10, ring=6)

    def arch(x,y,s=1.0):
        for sx in (-1,1):
            add_cube(f"ArchCol{sx}_{x:.1f}", (x+1.0*s*sx,y,1.6*s), (0.45*s,0.45*s,3.2*s), stone)
        add_cube(f"ArchTop_{x:.1f}", (x,y,3.4*s), (2.6*s,0.5*s,0.45*s), stone)

    if etype == "bell_tower":
        tower(0, 5.5, 2.3, 11.5, tiers=3)
        add_torus("BellRing", (0,5.5,8.6), 1.6, 0.14, glow, rot=(math.radians(90),0,0))
        add_sphere("Bell", (0,5.5,8.6), 0.7, darkstone, scale=(0.8,0.8,1.2))
        lantern_post(-2.4,-1.8); lantern_post(2.4,-1.8)
        for _ in range(8):
            tree(rnd.uniform(-14,14), rnd.uniform(-10,-2), rnd.uniform(0.7,1.2), blossom=(rnd.random()<0.3))
    elif etype == "ruins":
        for _ in range(7):
            x,y = rnd.uniform(-9,9), rnd.uniform(-4,9)
            add_cyl(f"Pillar_{x:.1f}", (x,y,rnd.uniform(1.1,2.4)), 0.36, rnd.uniform(2.2,4.8), stone, verts=9)
        arch(-2.8, 5.5, 1.0); arch(2.8, 6.5, 1.1)
        add_torus("MagicCircle", (0,0,0.06), 2.2, 0.045, glow)
        add_torus("MagicCircle2", (0,0,0.07), 1.5, 0.030, glow)
        lantern_post(-3.2,-2.0); lantern_post(3.2,-2.0)
        for _ in range(5):
            tree(rnd.uniform(-14,14), rnd.uniform(-12,12), rnd.uniform(0.5,0.9))
    elif etype == "castle":
        tower(-4.5,6,1.8,8.2,2); tower(4.5,6,1.8,8.2,2); tower(0,9,2.5,12.2,3)
        for sx in (-1,1):
            add_cube(f"Wall{sx}", (sx*3.0,6.0,2.2), (4.8,0.6,4.4), stone)
            for i in range(4):
                add_cube(f"Crenel{sx}_{i}", (sx*3.0 - 1.8 + i*1.2,6.0,4.55), (0.6,0.65,0.7), stone)
        lantern_post(-2.4,-1.8); lantern_post(2.4,-1.8)
        for _ in range(5):
            tree(rnd.uniform(-12,12), rnd.uniform(-9,1), rnd.uniform(0.5,0.95))
    elif etype == "citadel":
        for sx in (-1,1):
            tower(sx*4.5,6,2.0,10,3)
        tower(0,10,2.7,13.5,3)
        for sx in (-1,0,1):
            add_cube(f"Bridge{sx}", (sx*2.2,0,0.06), (2.0,7.0,0.12), darkstone)
        for sx in (-1,1):
            add_cube(f"BridgeRail{sx}", (sx*3.2,0,0.55), (0.18,7.0,1.0), stone)
        add_torus("CitadelRing", (0,0,0.08), 2.6, 0.05, glow)
    elif etype == "forest":
        for _ in range(18):
            tree(rnd.uniform(-15,15), rnd.uniform(-12,14), rnd.uniform(0.75,1.35), blossom=(rnd.random()<0.22))
        for _ in range(6):
            x,y = rnd.uniform(-10,10), rnd.uniform(-8,8)
            add_cube(f"PathStone_{x:.1f}", (x,y,0.03), (rnd.uniform(0.6,1.2),rnd.uniform(0.5,0.9),0.06), stone,
                     rot=(0,0,rnd.uniform(0,3.14)))
    elif etype == "shrine":
        torii(0, 3.8, 1.1); torii(0, 6.8, 0.9)
        add_cube("ShrinePath", (0,3.0,0.04), (2.4,9.0,0.08), stone)
        for _ in range(10):
            tree(rnd.uniform(-13,13), rnd.uniform(-8,12), rnd.uniform(0.7,1.2), blossom=True)
        lantern_post(-2.0,1.5); lantern_post(2.0,1.5); lantern_post(-2.0,5.2); lantern_post(2.0,5.2)
    elif etype == "salt_marsh":
        add_cube("Water", (0,0,0.02), (42,42,0.03), water)
        add_torus("MarshRing", (0,0,0.05), 2.3, 0.04, glow)
        for _ in range(10):
            x,y = rnd.uniform(-12,12), rnd.uniform(-10,12)
            if abs(x) < 2.2: continue
            tree(x,y,rnd.uniform(0.6,1.1), blossom=False)
        for _ in range(8):
            x,y = rnd.uniform(-8,8), rnd.uniform(-6,8)
            add_cone(f"Reed_{x:.1f}", (x,y,0.45), 0.04, 0.01, 0.9, leaf, verts=5)
    elif etype == "cliff":
        add_cube("CliffL", (-6,0,-1.0), (7,14,3.0), stone)
        add_cube("CliffR", (6,0,-1.0), (7,14,3.0), stone)
        add_cube("CliffPath", (0,0,-0.08), (5,14,0.16), darkstone)
        add_cube("CloudSea", (0,6,-4.0), (60,60,0.2), water)
        lantern_post(-2.4,-1.5); lantern_post(2.4,-1.5)
        for _ in range(4):
            tree(rnd.uniform(-11,11), rnd.uniform(-8,8), rnd.uniform(0.6,1.0), blossom=False)
    elif etype == "bridge":
        add_cube("BridgeDeck", (0,0,0.05), (3.2,16,0.2), darkstone)
        for sx in (-1,1):
            add_cube(f"BridgeBeam{sx}", (sx*1.5,0,0.65), (0.18,16,1.1), stone)
        add_cube("BridgeWater", (0,0,-2.0), (50,50,0.2), water)
        lantern_post(-1.3,4.5); lantern_post(1.3,4.5); lantern_post(-1.3,-4.5); lantern_post(1.3,-4.5)
    else: # village
        for _ in range(5):
            x,y = rnd.uniform(-9,9), rnd.uniform(-7,9)
            if abs(x) < 2.2 and abs(y) < 2.5: continue
            add_cube(f"House_{x:.1f}_{y:.1f}", (x,y,1.15), (2.4,2.8,2.3), stone)
            add_cone(f"Roof_{x:.1f}_{y:.1f}", (x,y,2.95), 2.3, 0.12, 1.5, darkstone, verts=4)
            add_cube(f"Win_{x:.1f}", (x, y-1.42, 1.4), (0.55,0.06,0.55), glow)
        lantern_post(-2.0,-1.8); lantern_post(2.0,-1.8)
        for _ in range(5):
            tree(rnd.uniform(-13,13), rnd.uniform(-10,10), rnd.uniform(0.6,1.05), blossom=(rnd.random()<0.3))

    # Weather particles (small emissive spheres)
    weather = CFG.get("weather", "")
    if weather in ("fireflies", "embers", "petals", "snow", "sparks"):
        col = {"fireflies": [0.8,1.0,0.4], "embers": [1.0,0.45,0.15],
               "petals": [1.0,0.65,0.75], "snow": [0.9,0.95,1.0], "sparks": [1.0,0.85,0.4]}.get(weather, [1,1,1])
        pm = emit_mat("particles_" + weather, col, 2.8)
        for i in range(28):
            add_sphere(f"Particle{i}", (rnd.uniform(-9,9), rnd.uniform(-5,7), rnd.uniform(0.3,4.2)),
                       0.025 if weather != "petals" else 0.045, pm, seg=6, ring=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, "hdri=", bool(hdri), "models=", len(models))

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
    hips = bn("hips", (0,0,0.48*h), (0,0,0.60*h), root)
    spine = bn("spine", (0,0,0.60*h), (0,0,0.78*h), hips)
    chest = bn("chest", (0,0,0.78*h), (0,0,0.86*h), spine)
    neck = bn("neck", (0,0,0.86*h), (0,0,0.91*h), chest)
    head = bn("head", (0,0,0.91*h), (0,0,1.03*h), neck)
    bn("jaw", (0,-0.04*h,0.87*h), (0,-0.13*h,0.84*h), head)
    for s, sx in (("L",1),("R",-1)):
        sh = bn("shoulder."+s, (0.04*h*sx,0,0.84*h), (0.15*h*sx,0,0.80*h), chest)
        ua = bn("upper_arm."+s, (0.15*h*sx,0,0.80*h), (0.19*h*sx,0,0.56*h), sh)
        fa = bn("forearm."+s, (0.19*h*sx,0,0.56*h), (0.23*h*sx,0,0.36*h), ua)
        bn("hand."+s, (0.23*h*sx,0,0.36*h), (0.25*h*sx,0,0.28*h), fa)
        th = bn("thigh."+s, (0.06*h*sx,0,0.48*h), (0.065*h*sx,0,0.27*h), hips)
        sh2 = bn("shin."+s, (0.065*h*sx,0,0.27*h), (0.065*h*sx,0,0.05*h), th)
        bn("foot."+s, (0.065*h*sx,0,0.05*h), (0.065*h*sx,-0.14*h,0.02*h), sh2)
    bpy.ops.object.mode_set(mode="OBJECT")

    vgroups = {}
    for bname in ["hips","spine","chest","head","jaw","neck","upper_arm.L","forearm.L","hand.L",
                  "upper_arm.R","forearm.R","hand.R","thigh.L","shin.L","foot.L",
                  "thigh.R","shin.R","foot.R"]:
        vgroups[bname] = body.vertex_groups.new(name=bname)

    for v in body.data.vertices:
        co = body.matrix_world @ v.co
        x, y, z = co.x / h, co.y / h, co.z / h
        # back capes/coats stay with torso/hips
        if y > 0.09 and 0.25 < z < 0.82:
            grp = "chest" if z > 0.62 else ("spine" if z > 0.50 else "hips")
        elif 0.80 < z < 0.875 and y < -0.03 and abs(x) < 0.085:
            grp = "jaw"
        elif z > 0.865:
            grp = "head"
        elif z > 0.80 and abs(x) < 0.10:
            grp = "neck"
        elif z > 0.76:
            grp = "chest"
        elif z > 0.58:
            grp = "spine"
        elif z > 0.44:
            if abs(x) > 0.13:
                grp = "forearm." + ("L" if x >= 0 else "R")
            else:
                grp = "hips"
        elif z > 0.27:
            if abs(x) > 0.14:
                grp = "hand." + ("L" if x >= 0 else "R")
            elif abs(x) < 0.12:
                grp = "thigh." + ("L" if x >= 0 else "R")
            else:
                grp = "forearm." + ("L" if x >= 0 else "R")
        else:
            if abs(x) > 0.14:
                grp = "hand." + ("L" if x >= 0 else "R")
            else:
                grp = "shin." + ("L" if x >= 0 else "R")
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

    for f in range(1, frames + 1):
        t = f / max(1, frames) * 2 * math.pi
        if action == "talk":
            kf("head", f, rot=(math.sin(t*1.6)*0.06, 0, math.sin(t*0.8)*0.09))
            kf("jaw", f, rot=(abs(math.sin(t*3.0))*0.38, 0, 0))
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("upper_arm.L", f, rot=(0.15*math.sin(t), 0.28 + math.sin(t)*0.10, 0))
            kf("upper_arm.R", f, rot=(-0.12*math.sin(t), -0.28 - math.sin(t)*0.10, 0))
            kf("forearm.R", f, rot=(-0.15, 0, 0))
        elif action == "walk":
            kf("thigh.L", f, rot=(math.sin(t)*0.65, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t+math.pi)*0.65, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t+0.6))*0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t+math.pi+0.6))*0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t+math.pi)*0.5, 0, 0))
            kf("upper_arm.R", f, rot=(math.sin(t)*0.5, 0, 0))
            kf("hips", f, loc=(0, 0, abs(math.sin(t))*0.025))
            kf("head", f, rot=(0,0,math.sin(t)*0.05))
        elif action == "cast":
            kf("upper_arm.R", f, rot=(-1.25 + math.sin(t)*0.12, 0, 0.15))
            kf("forearm.R", f, rot=(-0.65, 0, 0))
            kf("upper_arm.L", f, rot=(-0.4, 0.3, 0))
            kf("chest", f, rot=(-0.08*math.sin(t), 0, 0))
            kf("head", f, rot=(-0.12 + math.sin(t)*0.04, 0, 0))
            kf("jaw", f, rot=(abs(math.sin(t*2.4))*0.30, 0, 0))
        elif action == "combat":
            swing = math.sin(t*2)
            kf("upper_arm.R", f, rot=(-1.3*abs(swing), 0, 0.38*swing))
            kf("forearm.R", f, rot=(-0.75*abs(swing), 0, 0))
            kf("chest", f, rot=(0, 0, 0.30*swing))
            kf("thigh.L", f, rot=(0.38*abs(swing), 0, 0))
            kf("thigh.R", f, rot=(-0.38*abs(swing), 0, 0))
            kf("jaw", f, rot=(0.18, 0, 0))
        else:
            kf("chest", f, rot=(math.sin(t)*0.03, 0, 0))
            kf("head", f, rot=(math.sin(t*0.7)*0.05, 0, math.sin(t*0.5)*0.06))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action)

def aim_camera(cam, pos, target):
    cam.location = Vector(pos)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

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
                obj.location = (obj.location.x + c["loc"][0], obj.location.y + c["loc"][1], obj.location.z + c["loc"][2])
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
                    obj.location = (obj.location.x + p["loc"][0], obj.location.y + p["loc"][1], obj.location.z + p["loc"][2])
    bpy.context.view_layer.update()

    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.8,0.8,1.0])
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = emit_mat("vfx_magic", acc, 5.0)
        add_torus("VFX_Ring1", (1.5, -0.8, 0.08), 1.15, 0.022, m)
        add_torus("VFX_Ring2", (1.5, -0.8, 0.10), 0.75, 0.016, m)
        add_torus("VFX_Ring3", (-1.5, 0.4, 0.08), 0.65, 0.015, m)
    elif vfx == "energy_aura":
        m = emit_mat("vfx_aura", acc, 4.0)
        # thin rings behind/around antagonist weapon, never opaque center
        add_torus("VFX_AuraRing1", (1.55, 0.15, 1.15), 0.55, 0.018, m, rot=(math.radians(18),0,0))
        add_torus("VFX_AuraRing2", (1.55, 0.15, 1.45), 0.38, 0.014, m, rot=(math.radians(-25),0,0))
        add_torus("VFX_AuraRing3", (-1.5, 0.0, 1.25), 0.35, 0.012, m, rot=(math.radians(12),0,0))
    elif vfx in ("petals", "fireflies", "embers", "sparks", "snow"):
        pass  # already in env

    # Camera
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    frames = int(CFG.get("frames", 12))
    shot_type = CFG.get("shot_type", "wide")
    p_loc = Vector((-1.5, 0.0, 1.0)); a_loc = Vector((1.5, 0.0, 1.0))

    if shot_type == "proto":
        cam_d.lens = 55
        aim_camera(cam, (-2.7, -2.5, 1.72), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (-2.55, -2.35, 1.68), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 2.6; cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "anta":
        cam_d.lens = 55
        aim_camera(cam, (2.7, -2.5, 1.78), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (2.55, -2.35, 1.72), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 2.6; cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "action":
        cam_d.lens = 28
        aim_camera(cam, (-3.4, -4.0, 1.15), (0.0, 0.0, 1.05))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (3.2, -3.8, 1.30), (0.0, 0.0, 1.10))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam.rotation_euler.rotate_axis("Z", math.radians(6))
    elif shot_type == "medium":
        cam_d.lens = 38
        aim_camera(cam, (-2.6, -4.6, 1.75), (0.0, 0.0, 1.25))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        aim_camera(cam, (-2.1, -4.0, 1.72), (0.0, 0.0, 1.28))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    else:  # wide
        cam_d.lens = float(CFG.get("lens", 28))
        move = CFG.get("camera_move", "dolly_in")
        if move == "dolly_in":
            aim_camera(cam, (0, -8.4, 2.55), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            aim_camera(cam, (0, -5.4, 2.45), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        elif move == "pan_left":
            aim_camera(cam, (2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            aim_camera(cam, (-2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        else:
            for f, ang in [(1, -0.35), (frames, 0.35)]:
                pos = (math.sin(ang)*7.2, -math.cos(ang)*7.2, 2.5)
                aim_camera(cam, pos, (0, 0, 1.2))
                cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = 7.0; cam_d.dof.aperture_fstop = 4.0

    # Lights: key + fill + rim based on preset/palette
    lmode = CFG.get("lighting", "moonlit")
    key_col = (0.65, 0.80, 1.0) if lmode == "moonlit" else ((1.0, 0.55, 0.25) if lmode == "firelit" else ((1.0, 0.62, 0.45) if lmode == "twilight" else (1.0, 0.94, 0.82)))
    rim_col = (0.35, 0.85, 1.0) if lmode == "moonlit" else (1.0, 0.35, 0.20)
    key_energy = 3.0 if lmode != "sunlit" else 4.0

    kd = bpy.data.lights.new("Key", "SUN"); kd.energy = key_energy; kd.color = key_col
    ko = bpy.data.objects.new("Key", kd); bpy.context.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(52), 0, math.radians(35 if lmode != "twilight" else -45))

    # Rim/back area lights behind characters
    for idx, (loc, tgt, col, en) in enumerate([
        ((2.2, 2.2, 2.8), (0, 0, 1.3), rim_col, 450.0),
        ((-2.2, 2.0, 2.6), (0, 0, 1.3), tuple(1-c for c in rim_col), 220.0),
    ]):
        ld = bpy.data.lights.new(f"Rim{idx}", "AREA"); ld.energy = en; ld.color = col; ld.size = 2.0
        lo = bpy.data.objects.new(f"Rim{idx}", ld); bpy.context.collection.objects.link(lo)
        aim_camera(lo, loc, tgt)

    fd = bpy.data.lights.new("Fill", "AREA"); fd.energy = 90.0; fd.color = (0.85, 0.90, 1.0); fd.size = 3.0
    fo = bpy.data.objects.new("Fill", fd); bpy.context.collection.objects.link(fo)
    aim_camera(fo, (0, -4.5, 2.2), (0, 0, 1.2))

    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 10))
    sc.cycles.use_denoising = True
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in [l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else "None"
    except Exception:
        pass

    # Safe Freestyle ink outline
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
        ls.linestyle.thickness = 1.45
        sc.render.use_freestyle = True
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
