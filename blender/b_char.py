import bpy, math, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def build_hair(name, style, h, hair_m):
    L.add_sphere(name + "_HairCap", (0, 0.015 * h, 0.935 * h), 0.142 * h, hair_m, scale=(1.02, 1.02, 0.88))
    if style == "long":
        L.add_cube(name + "_HairBack", (0, 0.085 * h, 0.73 * h), (0.24 * h, 0.065 * h, 0.44 * h), hair_m, rot=(math.radians(-8), 0, 0))
        for sx in (-1, 1):
            L.add_cube(f"{name}_HairSide{sx}", (0.13 * h * sx, 0.01 * h, 0.78 * h), (0.055 * h, 0.07 * h, 0.36 * h), hair_m, rot=(0, math.radians(6 * sx), 0))
    elif style == "ponytail":
        L.add_sphere(name + "_HairTie", (0, 0.10 * h, 0.91 * h), 0.045 * h, hair_m)
        L.add_cone(name + "_Pony", (0, 0.19 * h, 0.75 * h), 0.085 * h, 0.015 * h, 0.42 * h, hair_m, rot=(math.radians(-28), 0, 0), verts=8)
    elif style == "bob":
        L.add_sphere(name + "_HairBob", (0, 0.01 * h, 0.88 * h), 0.15 * h, hair_m, scale=(1.02, 0.92, 0.78))
    elif style == "wild":
        for i in range(9):
            ang = -0.9 + i * 0.225
            L.add_cone(f"{name}_Wild{i}", (math.sin(ang) * 0.10 * h, 0.05 * h, 0.97 * h), 0.035 * h, 0.003 * h, 0.19 * h, hair_m, rot=(math.radians(-30), ang * 0.8, 0), verts=6)
    elif style == "medium":
        L.add_cube(name + "_HairMed", (0, 0.08 * h, 0.80 * h), (0.22 * h, 0.05 * h, 0.24 * h), hair_m, rot=(math.radians(-6), 0, 0))
    else:
        for i in range(7):
            ang = -0.75 + i * 0.25
            L.add_cone(f"{name}_Spike{i}", (math.sin(ang) * 0.085 * h, 0.06 * h, 0.97 * h), 0.032 * h, 0.003 * h, 0.16 * h, hair_m, rot=(math.radians(-28), ang * 0.6, 0), verts=6)
    for i, sx in enumerate((-1, 1)):
        L.add_cone(f"{name}_Bang{i}", (0.06 * h * sx, -0.08 * h, 0.955 * h), 0.028 * h, 0.003 * h, 0.13 * h, hair_m, rot=(math.radians(140), math.radians(15 * sx), 0), verts=6)

def build_weapon(name, kind, h, x, hz, hair_m, metal_m, acc_m, glow_m):
    if kind == "katana":
        L.add_cube(name + "_Blade", (x + 0.03 * h, -0.03 * h, hz + 0.28 * h), (0.015 * h, 0.006 * h, 0.56 * h), metal_m, rot=(0, 0, math.radians(-8)))
        L.add_cube(name + "_Guard", (x + 0.02 * h, -0.02 * h, hz + 0.02 * h), (0.09 * h, 0.018 * h, 0.018 * h), acc_m)
        L.add_cyl(name + "_Grip", (x + 0.015 * h, -0.02 * h, hz - 0.07 * h), 0.012 * h, 0.15 * h, acc_m)
        L.add_cube(name + "_Sheath", (x - 0.08 * h, 0.08 * h, 0.42 * h), (0.022 * h, 0.03 * h, 0.55 * h), hair_m, rot=(math.radians(18), 0, math.radians(14)))
    elif kind == "staff":
        L.add_cyl(name + "_Shaft", (x + 0.03 * h, -0.02 * h, 0.62 * h), 0.012 * h, 1.15 * h, acc_m)
        L.add_torus(name + "_StaffRing", (x + 0.03 * h, -0.02 * h, 1.20 * h), 0.065 * h, 0.010 * h, metal_m)
        L.add_sphere(name + "_StaffOrb", (x + 0.03 * h, -0.02 * h, 1.20 * h), 0.035 * h, glow_m)
    elif kind == "spear":
        L.add_cyl(name + "_Shaft", (x + 0.03 * h, -0.02 * h, 0.62 * h), 0.010 * h, 1.35 * h, acc_m)
        L.add_cone(name + "_Blade", (x + 0.03 * h, -0.02 * h, 1.34 * h), 0.035 * h, 0.002 * h, 0.24 * h, metal_m, rot=(math.pi, 0, 0), verts=6)
    elif kind == "twin_daggers":
        L.add_cube(name + "_Dag1", (x + 0.02 * h, -0.03 * h, hz + 0.05 * h), (0.015 * h, 0.006 * h, 0.26 * h), metal_m)
        L.add_cube(name + "_Dag2", (x - 0.25 * h, -0.03 * h, hz + 0.05 * h), (0.015 * h, 0.006 * h, 0.26 * h), metal_m)
    elif kind == "gauntlets":
        L.add_sphere(name + "_GauntR", (x + 0.04 * h, -0.02 * h, hz), 0.065 * h, metal_m)
        L.add_sphere(name + "_GauntL", (x - 0.34 * h, -0.02 * h, hz), 0.065 * h, metal_m)
    elif kind == "fan":
        L.add_cone(name + "_Fan", (x + 0.02 * h, -0.05 * h, hz + 0.04 * h), 0.18 * h, 0.02 * h, 0.035 * h, acc_m, rot=(math.radians(70), 0, math.radians(-20)), verts=12)
    elif kind == "lantern_chain":
        L.add_torus(name + "_Chain", (x + 0.02 * h, -0.02 * h, hz - 0.06 * h), 0.045 * h, 0.007 * h, metal_m)
        L.add_sphere(name + "_LantGlow", (x + 0.03 * h, -0.04 * h, hz - 0.16 * h), 0.045 * h, glow_m)
    else:
        L.add_cyl(name + "_Rod", (x + 0.02 * h, -0.02 * h, hz + 0.15 * h), 0.010 * h, 0.42 * h, metal_m)

def build_char(CFG):
    L.reset()
    name = CFG.get("name", "Hero")
    h = float(CFG.get("height", 1.75))
    w = 0.92 if CFG.get("build") == "slim" else (1.06 if CFG.get("build") == "broad" else 1.0)
    c = CFG.get("colors", {})
    skin = L.toon_mat(name + "_skin", c.get("skin", [0.95, 0.82, 0.72]), 0.76)
    hair = L.toon_mat(name + "_hair", c.get("hair", [0.08, 0.08, 0.16]), 0.46)
    top  = L.toon_mat(name + "_top", c.get("top", [0.16, 0.30, 0.72]), 0.46)
    bot  = L.toon_mat(name + "_bottom", c.get("bottom", [0.09, 0.09, 0.16]), 0.46)
    acc  = L.toon_mat(name + "_accent", c.get("accent", [0.85, 0.25, 0.20]), 0.44)
    dark = L.toon_mat(name + "_inner", [0.06, 0.06, 0.08], 0.5)
    white = L.emit_mat(name + "_eye_w", [0.98, 0.98, 1.0], 0.75)
    iris = L.emit_mat(name + "_eye_i", c.get("accent", [0.2, 0.55, 0.95]), 1.15)
    pupil = L.emit_mat(name + "_eye_p", [0.02, 0.02, 0.04], 0.05)
    mouth = L.emit_mat(name + "_mouth", [0.28, 0.07, 0.09], 0.25)
    metal = L.toon_mat(name + "_metal", [0.68, 0.72, 0.80], 0.34)
    glow = L.emit_mat(name + "_weapon_glow", c.get("accent", [0.5, 0.85, 1.0]), 3.2)

    L.add_sphere(name + "_Head", (0, 0, 0.90 * h), 0.132 * h, skin, scale=(0.96, 1.0, 1.06))
    L.add_sphere(name + "_Chin", (0, -0.025 * h, 0.855 * h), 0.085 * h, skin, scale=(0.9, 0.9, 0.8))
    for sx in (-1, 1):
        L.add_sphere(f"{name}_Ear{sx}", (0.128 * h * sx, 0, 0.90 * h), 0.022 * h, skin)
        L.add_sphere(f"{name}_Sclera{sx}", (0.052 * h * sx, -0.118 * h, 0.91 * h), 0.033 * h, white, scale=(0.92, 0.32, 1.28))
        L.add_sphere(f"{name}_Iris{sx}", (0.052 * h * sx, -0.131 * h, 0.908 * h), 0.021 * h, iris, scale=(1.0, 0.30, 1.28))
        L.add_sphere(f"{name}_Pupil{sx}", (0.052 * h * sx, -0.137 * h, 0.908 * h), 0.010 * h, pupil, scale=(1.0, 0.28, 1.25))
        L.add_sphere(f"{name}_Shine{sx}", (0.044 * h * sx, -0.140 * h, 0.923 * h), 0.007 * h, white)
        L.add_cube(f"{name}_Lash{sx}", (0.052 * h * sx, -0.128 * h, 0.932 * h), (0.056 * h, 0.012 * h, 0.010 * h), hair, rot=(0, math.radians(-10 * sx), 0))
        L.add_cube(f"{name}_Brow{sx}", (0.052 * h * sx, -0.126 * h, 0.952 * h), (0.055 * h, 0.012 * h, 0.009 * h), hair, rot=(0, math.radians(-12 * sx), 0))
    L.add_cone(name + "_Nose", (0, -0.136 * h, 0.885 * h), 0.010 * h, 0.002 * h, 0.025 * h, skin, rot=(math.radians(90), 0, 0), verts=6)
    L.add_sphere(name + "_Mouth", (0, -0.128 * h, 0.850 * h), 0.018 * h, mouth, scale=(1.35, 0.35, 0.75))
    build_hair(name, CFG.get("hair_style", "spiky"), h, hair)

    L.add_cyl(name + "_Neck", (0, 0, 0.81 * h), 0.034 * h, 0.075 * h, skin)
    L.add_sphere(name + "_Chest", (0, 0, 0.66 * h), 0.155 * h * w, top, scale=(1.0, 0.62, 1.25))
    L.add_sphere(name + "_Waist", (0, 0, 0.54 * h), 0.12 * h * w, top, scale=(1.0, 0.62, 0.8))
    L.add_sphere(name + "_Hips", (0, 0, 0.48 * h), 0.135 * h * w, bot, scale=(1.0, 0.65, 0.8))
    L.add_torus(name + "_Belt", (0, 0, 0.51 * h), 0.128 * h * w, 0.018 * h, acc)
    L.add_cube(name + "_Buckle", (0, -0.12 * h, 0.51 * h), (0.055 * h, 0.02 * h, 0.045 * h), metal)
    L.add_cyl(name + "_Collar", (0, 0, 0.795 * h), 0.055 * h, 0.055 * h, acc)

    fashion = set(CFG.get("fashion", []) + CFG.get("extras", []))
    if "coat" in fashion or "haori" in fashion:
        L.add_cube(name + "_CoatBack", (0, 0.06 * h, 0.55 * h), (0.29 * h * w, 0.022 * h, 0.47 * h), top, rot=(math.radians(-6), 0, 0))
        for sx in (-1, 1):
            L.add_cube(f"{name}_CoatFront{sx}", (0.10 * h * sx, -0.115 * h, 0.58 * h), (0.10 * h, 0.02 * h, 0.42 * h), top, rot=(0, 0, math.radians(4 * sx)))
            L.add_cube(f"{name}_CoatTail{sx}", (0.13 * h * sx, 0.02 * h, 0.34 * h), (0.13 * h, 0.055 * h, 0.30 * h), top, rot=(math.radians(-8), 0, math.radians(8 * sx)))
    if "kimono_sleeves" in fashion:
        for sx in (-1, 1):
            L.add_cone(f"{name}_Sleeve{sx}", (0.20 * h * w * sx, 0, 0.62 * h), 0.08 * h, 0.05 * h, 0.30 * h, top, rot=(0, math.radians(15 * sx), 0), verts=10)
    if "armor_plate" in fashion:
        L.add_sphere(name + "_ChestPlate", (0, -0.04 * h, 0.69 * h), 0.145 * h * w, metal, scale=(1.0, 0.45, 0.85))
        for sx in (-1, 1):
            L.add_sphere(f"{name}_Pauldron{sx}", (0.19 * h * w * sx, 0, 0.79 * h), 0.075 * h, metal, scale=(1.1, 0.9, 0.65))
            L.add_cube(f"{name}_Tasset{sx}", (0.10 * h * sx, -0.06 * h, 0.44 * h), (0.11 * h, 0.025 * h, 0.14 * h), metal)
    if "arm_guard" in fashion:
        for sx in (-1, 1):
            L.add_sphere(f"{name}_ShGuard{sx}", (0.19 * h * w * sx, 0, 0.78 * h), 0.052 * h, acc)
    if "cape" in fashion or "hooded_cloak" in fashion or "cloak" in fashion:
        L.add_cube(name + "_Cape", (0, 0.115 * h, 0.58 * h), (0.35 * h * w, 0.018 * h, 0.54 * h), acc, rot=(math.radians(-9), 0, 0))
        L.add_torus(name + "_CapeClasp", (0, -0.07 * h, 0.80 * h), 0.045 * h, 0.010 * h, metal)
    if "scarf" in fashion:
        L.add_torus(name + "_Scarf", (0, 0, 0.805 * h), 0.070 * h, 0.032 * h, acc)
        L.add_cube(name + "_ScarfTail", (0.09 * h, 0.07 * h, 0.66 * h), (0.055 * h, 0.02 * h, 0.30 * h), acc, rot=(math.radians(-14), 0, math.radians(10)))
    if "mask" in fashion:
        L.add_sphere(name + "_Mask", (0, -0.11 * h, 0.88 * h), 0.105 * h, dark, scale=(0.95, 0.35, 0.75))
    if "goggles" in fashion:
        for sx in (-1, 1):
            L.add_torus(f"{name}_Goggle{sx}", (0.052 * h * sx, -0.132 * h, 0.945 * h), 0.035 * h, 0.010 * h, metal, rot=(math.radians(90), 0, 0))
    if "ribbon" in fashion:
        L.add_sphere(name + "_RibbonKnot", (0, 0.09 * h, 0.89 * h), 0.035 * h, acc)
        for sx in (-1, 1):
            L.add_cube(f"{name}_Ribbon{sx}", (0.08 * h * sx, 0.13 * h, 0.76 * h), (0.045 * h, 0.015 * h, 0.28 * h), acc, rot=(math.radians(-20), 0, math.radians(14 * sx)))
    if "shrine_skirt" in fashion:
        L.add_cone(name + "_Skirt", (0, 0, 0.36 * h), 0.20 * h * w, 0.12 * h * w, 0.26 * h, acc, verts=12)
    if "robe" in fashion:
        L.add_cone(name + "_Robe", (0, 0, 0.32 * h), 0.21 * h * w, 0.13 * h * w, 0.40 * h, top, verts=12)
    if "chain" in fashion:
        L.add_torus(name + "_ChainBelt", (0, 0, 0.50 * h), 0.15 * h * w, 0.012 * h, metal, rot=(math.radians(10), 0, 0))

    for s, sx in (("L", 1), ("R", -1)):
        x = 0.195 * h * w * sx
        L.add_sphere(name + "_Shld" + s, (x, 0, 0.78 * h), 0.048 * h, top)
        L.add_cyl(name + "_UA" + s, (x, 0, 0.67 * h), 0.037 * h, 0.22 * h, top, rot=(0, math.radians(12 * sx), 0))
        L.add_cyl(name + "_FA" + s, (x + 0.04 * h * sx, 0, 0.47 * h), 0.032 * h, 0.22 * h, acc, rot=(0, math.radians(8 * sx), 0))
        L.add_sphere((name + "_Glove" + s) if "gloves" in fashion else (name + "_Hand" + s), (x + 0.06 * h * sx, 0, 0.34 * h), 0.042 * h, acc if "gloves" in fashion else skin)
    for s, sx in (("L", 1), ("R", -1)):
        x = 0.062 * h * sx
        L.add_cyl(name + "_Thigh" + s, (x, 0, 0.33 * h), 0.052 * h, 0.28 * h, bot)
        L.add_cyl(name + "_Shin" + s, (x, 0, 0.14 * h), 0.040 * h, 0.24 * h, bot)
        L.add_cube(name + "_Boot" + s, (x, -0.035 * h, 0.035 * h), (0.072 * h, 0.155 * h, 0.075 * h), acc)
        L.add_cube(name + "_BootCuff" + s, (x, 0, 0.22 * h), (0.085 * h, 0.085 * h, 0.035 * h), metal if "boots" in fashion else acc)

    build_weapon(name, CFG.get("weapon", ""), h, -0.24 * h * w, 0.34 * h, hair, metal, acc, glow)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"], CFG.get("weapon", ""), CFG.get("hair_style", ""))

def build_prop(CFG):
    L.reset()
    kind = CFG.get("kind", "lantern")
    wood = L.toon_mat("wood", [0.35, 0.22, 0.12], 0.5)
    metal = L.toon_mat("metal", [0.68, 0.72, 0.80], 0.35)
    glow = L.emit_mat("glow", [1.0, 0.82, 0.45], 5.0)
    if kind == "sword":
        L.add_cube("Blade", (0, 0, 0.55), (0.04, 0.01, 0.55), metal)
        L.add_cube("Guard", (0, 0, 0.27), (0.16, 0.025, 0.025), metal)
        L.add_cyl("Grip", (0, 0, 0.14), 0.015, 0.16, wood)
    elif kind == "staff":
        L.add_cyl("Shaft", (0, 0, 0.85), 0.018, 1.7, wood)
        L.add_sphere("Orb", (0, 0, 1.75), 0.07, glow)
    else:
        L.add_cyl("Base", (0, 0, 0.04), 0.09, 0.04, metal)
        L.add_cyl("Frame", (0, 0, 0.18), 0.06, 0.24, metal, verts=8)
        L.add_sphere("Light", (0, 0, 0.18), 0.05, glow)
        L.add_torus("Handle", (0, 0, 0.34), 0.07, 0.008, metal)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])
