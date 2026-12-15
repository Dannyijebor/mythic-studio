import bpy, bmesh, math, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _build_unified_body(name, h, w):
    """Single manifold anime humanoid via Blender Skin + Subdivision Surface."""
    pts = [
        (0, 0, 0.50*h),      # 0 pelvis
        (0, 0, 0.62*h),      # 1 spine
        (0, 0, 0.77*h),      # 2 chest
        (0, 0, 0.84*h),      # 3 neck
        (0, 0, 0.90*h),      # 4 head base
        (0, 0, 1.03*h),      # 5 head top
        ( 0.16*h*w, 0, 0.81*h), ( 0.21*h*w, 0, 0.59*h), ( 0.24*h*w, 0, 0.39*h), ( 0.255*h*w, 0, 0.30*h),
        (-0.16*h*w, 0, 0.81*h), (-0.21*h*w, 0, 0.59*h), (-0.24*h*w, 0, 0.39*h), (-0.255*h*w, 0, 0.30*h),
        ( 0.075*h, 0, 0.48*h), ( 0.08*h, 0, 0.27*h), ( 0.08*h, 0, 0.06*h), ( 0.08*h, -0.10*h, 0.03*h),
        (-0.075*h, 0, 0.48*h), (-0.08*h, 0, 0.27*h), (-0.08*h, 0, 0.06*h), (-0.08*h, -0.10*h, 0.03*h),
    ]
    edges = [
        (0,1),(1,2),(2,3),(3,4),(4,5),
        (2,6),(6,7),(7,8),(8,9),
        (2,10),(10,11),(11,12),(12,13),
        (0,14),(14,15),(15,16),(16,17),
        (0,18),(18,19),(19,20),(20,21),
    ]
    radii = [
        (0.105*h*w, 0.090*h*w), (0.092*h*w, 0.080*h*w), (0.125*h*w, 0.092*h*w),
        (0.034*h, 0.034*h), (0.068*h, 0.068*h), (0.084*h, 0.082*h),
        (0.044*h, 0.044*h), (0.036*h, 0.036*h), (0.028*h, 0.028*h), (0.034*h, 0.020*h),
        (0.044*h, 0.044*h), (0.036*h, 0.036*h), (0.028*h, 0.028*h), (0.034*h, 0.020*h),
        (0.055*h, 0.055*h), (0.045*h, 0.045*h), (0.034*h, 0.034*h), (0.040*h, 0.040*h),
        (0.055*h, 0.055*h), (0.045*h, 0.045*h), (0.034*h, 0.034*h), (0.040*h, 0.040*h),
    ]
    mesh = bpy.data.meshes.new(name + "_BodyMesh")
    mesh.from_pydata(pts, edges, [])
    mesh.update()
    obj = bpy.data.objects.new(name + "_Body", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    skin = obj.modifiers.new("Skin", "SKIN")
    skin.use_smooth_shade = True
    bpy.context.view_layer.update()
    sk = mesh.skin_vertices[0].data
    for i, (rx, ry) in enumerate(radii):
        sk[i].radius = (rx, ry)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2; sub.render_levels = 2
    bpy.ops.object.modifier_apply(modifier="Skin")
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    for p in obj.data.polygons: p.use_smooth = True
    return obj, pts

def _build_hair(name, style, h, hair_m):
    L.add_sphere(name + "_HairCap", (0, 0.012*h, 0.975*h), 0.095*h, hair_m, scale=(1.04, 1.02, 0.88))
    if style == "long":
        L.add_cube(name + "_HairBack", (0, 0.055*h, 0.82*h), (0.16*h, 0.045*h, 0.34*h), hair_m, rot=(math.radians(-6),0,0))
        for sx in (-1,1):
            L.add_cube(f"{name}_HairSide{sx}", (0.09*h*sx, 0.0, 0.84*h), (0.04*h, 0.045*h, 0.24*h), hair_m)
    elif style == "ponytail":
        L.add_sphere(name + "_HairTie", (0, 0.075*h, 0.985*h), 0.03*h, hair_m)
        L.add_cone(name + "_Pony", (0, 0.14*h, 0.84*h), 0.055*h, 0.012*h, 0.30*h, hair_m, rot=(math.radians(-24),0,0), verts=8)
    elif style == "bob":
        L.add_sphere(name + "_HairBob", (0, 0.008*h, 0.95*h), 0.102*h, hair_m, scale=(1.02, 0.95, 0.82))
    elif style == "wild":
        for i in range(7):
            ang = -0.75 + i*0.25
            L.add_cone(f"{name}_Wild{i}", (math.sin(ang)*0.065*h, 0.04*h, 1.035*h), 0.024*h, 0.002*h, 0.12*h, hair_m, rot=(math.radians(-26), ang*0.6, 0), verts=6)
    elif style == "medium":
        L.add_cube(name + "_HairMed", (0, 0.055*h, 0.87*h), (0.15*h, 0.035*h, 0.16*h), hair_m, rot=(math.radians(-5),0,0))
    else:
        for i in range(5):
            ang = -0.55 + i*0.275
            L.add_cone(f"{name}_Spike{i}", (math.sin(ang)*0.06*h, 0.04*h, 1.035*h), 0.024*h, 0.002*h, 0.11*h, hair_m, rot=(math.radians(-26), ang*0.6, 0), verts=6)
    for i, sx in enumerate((-1,1)):
        L.add_cone(f"{name}_Bang{i}", (0.042*h*sx, -0.075*h, 0.995*h), 0.02*h, 0.002*h, 0.095*h, hair_m, rot=(math.radians(150), math.radians(12*sx), 0), verts=6)

def _build_weapon(name, kind, h, metal_m, acc_m, glow_m):
    if kind == "katana":
        L.add_cube(name + "_Blade", (0, -0.24*h, 0.16*h), (0.012*h, 0.004*h, 0.52*h), metal_m)
        L.add_cube(name + "_Guard", (0, -0.02*h, 0.01*h), (0.08*h, 0.016*h, 0.016*h), acc_m)
        L.add_cyl(name + "_Grip", (0, 0.04*h, -0.01*h), 0.010*h, 0.14*h, acc_m)
    elif kind == "staff":
        L.add_cyl(name + "_Shaft", (0, 0, 0.16*h), 0.010*h, 1.15*h, acc_m)
        L.add_torus(name + "_Ring", (0, 0, 0.74*h), 0.055*h, 0.008*h, metal_m)
        L.add_sphere(name + "_Orb", (0, 0, 0.74*h), 0.032*h, glow_m)
    elif kind == "spear":
        L.add_cyl(name + "_Shaft", (0, 0, 0.18*h), 0.009*h, 1.25*h, acc_m)
        L.add_cone(name + "_Tip", (0, 0, 0.82*h), 0.028*h, 0.002*h, 0.18*h, metal_m, verts=6)
    elif kind == "twin_daggers":
        L.add_cube(name + "_Dag", (0, -0.20*h, 0.08*h), (0.010*h, 0.004*h, 0.24*h), metal_m)
    elif kind == "gauntlets":
        L.add_sphere(name + "_Gaunt", (0, 0, 0), 0.055*h, metal_m)
    elif kind == "fan":
        L.add_cone(name + "_Fan", (0, -0.04*h, 0.04*h), 0.15*h, 0.015*h, 0.025*h, acc_m, rot=(math.radians(75),0,0), verts=12)
    elif kind == "lantern_chain":
        L.add_torus(name + "_Chain", (0, 0, -0.03*h), 0.035*h, 0.005*h, metal_m)
        L.add_sphere(name + "_Lamp", (0, -0.02*h, -0.10*h), 0.04*h, glow_m)
    else:
        L.add_cyl(name + "_Rod", (0, 0, 0.12*h), 0.008*h, 0.36*h, metal_m)

def build_char(CFG):
    L.reset()
    name = CFG.get("name", "Hero"); h = float(CFG.get("height", 1.75))
    w = 0.92 if CFG.get("build") == "slim" else (1.06 if CFG.get("build") == "broad" else 1.0)
    c = CFG.get("colors", {})
    skin = L.toon_mat(name + "_skin", c.get("skin", [0.95, 0.82, 0.72]), 0.82)
    hair = L.toon_mat(name + "_hair", c.get("hair", [0.08, 0.08, 0.16]), 0.55)
    top  = L.toon_mat(name + "_top", c.get("top", [0.16, 0.30, 0.72]), 0.55)
    bot  = L.toon_mat(name + "_bottom", c.get("bottom", [0.09, 0.09, 0.16]), 0.55)
    acc  = L.toon_mat(name + "_accent", c.get("accent", [0.85, 0.25, 0.20]), 0.52)
    dark = L.toon_mat(name + "_inner", [0.06, 0.06, 0.08], 0.55)
    white = L.emit_mat(name + "_eye_w", [0.98, 0.98, 1.0], 0.8)
    iris = L.emit_mat(name + "_eye_i", c.get("accent", [0.2, 0.65, 1.0]), 1.25)
    pupil = L.emit_mat(name + "_eye_p", [0.02, 0.02, 0.04], 0.05)
    mouth_m = L.emit_mat(name + "_mouth", [0.35, 0.08, 0.10], 0.25)
    metal = L.toon_mat(name + "_metal", [0.72, 0.76, 0.85], 0.32)
    glow = L.emit_mat(name + "_glow", c.get("accent", [0.5, 0.85, 1.0]), 3.0)

    body, pts = _build_unified_body(name, h, w)
    body.data.materials.append(skin)

    # ---- Rigid facial objects (parented to head later) ----
    L.add_sphere(name + "_HeadFace", (0, -0.01*h, 0.955*h), 0.092*h, skin, scale=(0.96, 0.98, 1.05))
    L.add_cone(name + "_Nose", (0, -0.102*h, 0.942*h), 0.008*h, 0.002*h, 0.022*h, skin, rot=(math.radians(90),0,0), verts=6)
    for sx in (-1, 1):
        L.add_sphere(f"{name}_Ear{sx}", (0.092*h*sx, 0.005*h, 0.952*h), 0.018*h, skin)
        L.add_sphere(f"{name}_Sclera{sx}", (0.039*h*sx, -0.082*h, 0.962*h), 0.024*h, white, scale=(0.85, 0.28, 1.20))
        L.add_sphere(f"{name}_Iris{sx}", (0.039*h*sx, -0.090*h, 0.961*h), 0.015*h, iris, scale=(1.0, 0.25, 1.18))
        L.add_sphere(f"{name}_Pupil{sx}", (0.039*h*sx, -0.095*h, 0.961*h), 0.0075*h, pupil, scale=(1.0, 0.22, 1.15))
        L.add_sphere(f"{name}_Shine{sx}", (0.034*h*sx, -0.097*h, 0.971*h), 0.0045*h, white)
        L.add_cube(f"{name}_Brow{sx}", (0.039*h*sx, -0.092*h, 0.990*h), (0.038*h, 0.008*h, 0.006*h), hair, rot=(0, math.radians(-8*sx), 0))
    L.add_sphere(name + "_Mouth", (0, -0.092*h, 0.922*h), 0.014*h, mouth_m, scale=(1.25, 0.32, 0.55))
    L.add_sphere(name + "_MouthCornerL", (0.016*h, -0.091*h, 0.924*h), 0.006*h, mouth_m, scale=(1.0, 0.3, 0.45))
    L.add_sphere(name + "_MouthCornerR", (-0.016*h, -0.091*h, 0.924*h), 0.006*h, mouth_m, scale=(1.0, 0.3, 0.45))
    _build_hair(name, CFG.get("hair_style", "spiky"), h, hair)

    # ---- Rigid clothing/outfit parts ----
    L.add_torus(name + "_Belt", (0, 0, 0.51*h), 0.105*h*w, 0.016*h, acc)
    L.add_cube(name + "_Buckle", (0, -0.092*h, 0.51*h), (0.045*h, 0.016*h, 0.036*h), metal)
    L.add_torus(name + "_Collar", (0, 0, 0.835*h), 0.052*h, 0.020*h, acc)
    fashion = set(CFG.get("fashion", []) + CFG.get("extras", []))
    if "coat" in fashion or "haori" in fashion:
        L.add_sphere(name + "_CoatTorso", (0, 0.01*h, 0.68*h), 0.135*h*w, top, scale=(1.02, 0.72, 1.18))
        for sx in (-1, 1):
            L.add_cube(f"{name}_CoatTail{sx}", (0.085*h*sx, 0.02*h, 0.36*h), (0.095*h, 0.045*h, 0.26*h), top, rot=(math.radians(-6),0,math.radians(6*sx)))
    if "kimono_sleeves" in fashion:
        for sx in (-1, 1):
            L.add_cone(f"{name}_Sleeve{sx}", (0.17*h*w*sx, 0, 0.65*h), 0.065*h, 0.042*h, 0.24*h, top, rot=(0, math.radians(16*sx), 0), verts=10)
    if "armor_plate" in fashion:
        L.add_sphere(name + "_ChestPlate", (0, -0.045*h, 0.72*h), 0.115*h*w, metal, scale=(1.0, 0.42, 0.80))
        for sx in (-1, 1):
            L.add_sphere(f"{name}_Pauldron{sx}", (0.155*h*w*sx, 0, 0.815*h), 0.055*h, metal, scale=(1.1, 0.9, 0.65))
    if "arm_guard" in fashion or "gauntlets" in fashion:
        for sx in (-1, 1):
            L.add_sphere(f"{name}_Bracer{sx}", (0.19*h*w*sx, 0, 0.60*h), 0.042*h, metal)
    if any(k in fashion for k in ("cape", "hooded_cloak", "cloak")):
        L.add_cube(name + "_Cape", (0, 0.085*h, 0.62*h), (0.24*h*w, 0.015*h, 0.42*h), acc, rot=(math.radians(-7),0,0))
    if "scarf" in fashion:
        L.add_torus(name + "_Scarf", (0, 0, 0.84*h), 0.050*h, 0.022*h, acc)
    if "mask" in fashion:
        L.add_sphere(name + "_Mask", (0, -0.085*h, 0.945*h), 0.075*h, dark, scale=(0.95, 0.35, 0.72))
    if "goggles" in fashion:
        for sx in (-1, 1):
            L.add_torus(f"{name}_Goggle{sx}", (0.039*h*sx, -0.095*h, 1.00*h), 0.028*h, 0.007*h, metal, rot=(math.radians(90),0,0))
    if "ribbon" in fashion:
        L.add_sphere(name + "_RibbonKnot", (0, 0.065*h, 0.95*h), 0.026*h, acc)
    if "shrine_skirt" in fashion:
        L.add_cone(name + "_Skirt", (0, 0, 0.40*h), 0.145*h*w, 0.095*h*w, 0.22*h, acc, verts=12)
    if "robe" in fashion:
        L.add_cone(name + "_Robe", (0, 0, 0.36*h), 0.15*h*w, 0.10*h*w, 0.32*h, top, verts=12)
    for s, sx in (("L", 1), ("R", -1)):
        L.add_sphere(name + "_ShoulderBall" + s, (0.15*h*w*sx, 0, 0.805*h), 0.042*h, top)
        L.add_cube(name + "_Boot" + s, (0.08*h*sx, -0.04*h, 0.045*h), (0.065*h, 0.13*h, 0.075*h), acc)

    # ---- Weapon (origin at grip; parented to hand.R later) ----
    if CFG.get("weapon"):
        _build_weapon(name + "_Weapon", CFG.get("weapon"), h, metal, acc, glow)

    # Save skeleton joint metadata for rig
    meta = {"joints": [[p[0], p[1], p[2]] for p in pts], "height": h, "width_scale": w}
    m = bpy.data.objects.new(name + "_SkeletonMeta", None)
    bpy.context.collection.objects.link(m)
    m["skeleton_json"] = json.dumps(meta)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"], CFG.get("weapon", ""), CFG.get("hair_style", ""))

def build_prop(CFG):
    L.reset()
    kind = CFG.get("kind", "lantern")
    wood = L.toon_mat("wood", [0.35,0.22,0.12], 0.5)
    metal = L.toon_mat("metal", [0.68,0.72,0.80], 0.35)
    glow = L.emit_mat("glow", [1.0,0.82,0.45], 4.0)
    if kind == "sword":
        L.add_cube("Blade", (0,0,0.55), (0.04,0.01,0.55), metal)
        L.add_cube("Guard", (0,0,0.27), (0.16,0.025,0.025), metal)
        L.add_cyl("Grip", (0,0,0.14), 0.015,0.16, wood)
    elif kind == "staff":
        L.add_cyl("Shaft", (0,0,0.85), 0.018,1.7, wood)
        L.add_sphere("Orb", (0,0,1.75), 0.07, glow)
    else:
        L.add_cyl("Base", (0,0,0.04), 0.09,0.04, metal)
        L.add_cyl("Frame", (0,0,0.18), 0.06,0.24, metal, verts=8)
        L.add_sphere("Light", (0,0,0.18), 0.05, glow)
        L.add_torus("Handle", (0,0,0.34), 0.07,0.008, metal)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])
