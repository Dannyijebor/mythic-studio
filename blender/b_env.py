import bpy, math, os, random, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _sky_world(world, sky_rgb, horizon_rgb, strength=0.55):
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    e0 = ramp.color_ramp.elements[0]; e1 = ramp.color_ramp.elements[1]
    e0.position = 0.35; e0.color = (horizon_rgb[0], horizon_rgb[1], horizon_rgb[2], 1)
    e1.position = 0.85; e1.color = (sky_rgb[0], sky_rgb[1], sky_rgb[2], 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])

def build_env(CFG):
    L.reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "village")
    pal = CFG.get("palette", {}) or {}
    ground_rgb = pal.get("ground", [0.16, 0.20, 0.14])
    accent_rgb = pal.get("accent", [0.9, 0.6, 0.25])
    sky_rgb = pal.get("sky", [0.05, 0.08, 0.18])

    # Cohesive stylized materials
    ground_base = L.toon_mat("ground_base", [ground_rgb[0]*0.9, ground_rgb[1]*0.9, ground_rgb[2]*0.9], 0.75)
    ground_stage = L.toon_mat("ground_stage", [min(1, ground_rgb[0]+0.12), min(1, ground_rgb[1]+0.10), min(1, ground_rgb[2]+0.10)], 0.65)
    stone = L.toon_mat("stone", [0.52, 0.52, 0.58], 0.6)
    darkstone = L.toon_mat("darkstone", [0.22, 0.22, 0.28], 0.6)
    wood = L.toon_mat("wood", [0.38, 0.24, 0.12], 0.65)
    leaf = L.toon_mat("leaf", [0.10, 0.42, 0.15], 0.55)
    leaf_dark = L.toon_mat("leaf_dark", [0.06, 0.28, 0.10], 0.55)
    blossom = L.toon_mat("blossom", [0.98, 0.52, 0.72], 0.52)
    mountain = L.toon_mat("mountain", [0.14, 0.18, 0.22], 0.85)
    mountain_far = L.toon_mat("mountain_far", [0.10, 0.13, 0.18], 0.9)
    water = L.toon_mat("water", [0.05, 0.15, 0.20], 0.18)
    try: water.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.4
    except: pass
    torii_red = L.toon_mat("torii_red", [0.82, 0.14, 0.14], 0.5)
    glow = L.emit_mat("glow", accent_rgb, 3.4)

    # World: gradient sky (horizon warmer, zenith deeper)
    horizon = (sky_rgb[0]*1.15 + 0.06, sky_rgb[1]*1.10 + 0.06, sky_rgb[2]*1.05 + 0.04)
    _sky_world(bpy.context.scene.world or bpy.data.worlds.new("W"), sky_rgb, horizon, strength=0.55)
    if bpy.context.scene.world is None:
        bpy.context.scene.world = bpy.data.worlds[-1]

    # Ground: two-tone tiered terrain (base + lighter stage)
    L.add_cube("Ground", (0, 0, -0.15), (120, 120, 0.30), ground_base)
    L.add_cyl("ActingStage", (0, 0, -0.02), 5.6, 0.10, ground_stage, verts=48)
    L.add_torus("StageTrim", (0, 0, 0.03), 5.55, 0.05, stone, major_seg=48, minor_seg=6)
    # Subtle outer ring
    L.add_torus("StageOuter", (0, 0, 0.025), 8.0, 0.06, stone, major_seg=56, minor_seg=6)

    # Distant mountain silhouettes (layered for depth)
    for i in range(10):
        ang = i * math.tau / 10
        r = 46 + rnd.uniform(-3, 3)
        x, y = math.cos(ang) * r, math.sin(32 + ang) * r * 0.35 + 22
        hh = 9 + (i % 3) * 3 + rnd.uniform(0, 2.5)
        mat = mountain_far if i % 2 == 0 else mountain
        L.add_cone(f"Mountain_far{i}", (x, y, hh/2 - 1.5), 12 + rnd.uniform(0, 4), 0.8, hh, mat, verts=8)
    for i in range(6):
        ang = i * math.tau / 6 + 0.3
        r = 26 + rnd.uniform(-2, 2)
        x, y = math.cos(ang) * r * 0.85, math.sin(ang) * r * 0.85 + 8
        hh = 5 + rnd.uniform(0, 2.5)
        L.add_cone(f"Mountain_mid{i}", (x, y, hh/2 - 1.0), 7.5 + rnd.uniform(0, 2), 0.5, hh, mountain, verts=7)

    # Bright sky disc (moon or sun depending on story)
    sky_disc = L.emit_mat("sky_disc", [0.98, 0.95, 0.85] if "sun" in CFG.get("lighting", "") else [0.92, 0.95, 1.0], 4.5)
    L.add_sphere("SkyDisc", (-14, 30, 16), 2.4, sky_disc, seg=16, ring=10)

    # Story-aligned background set pieces (all outside acting radius 6.5m)
    def safe_pos(min_r=7.5):
        for _ in range(30):
            x = rnd.uniform(-16, 16); y = rnd.uniform(6.5, 20)
            if math.hypot(x, y) >= min_r and abs(x) > 2.5:
                return x, y
        return 10.0, 12.0

    def tree(x, y, s=1.0, bl=False):
        lm = blossom if bl else (leaf if rnd.random() < 0.7 else leaf_dark)
        L.add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x, y, 1.15*s), 0.12*s, 2.3*s, wood, verts=7)
        L.add_cone(f"L1_{x:.1f}_{y:.1f}", (x, y, 2.5*s), 0.95*s, 0.14*s, 1.5*s, lm, verts=7)
        L.add_cone(f"L2_{x:.1f}_{y:.1f}", (x, y, 3.3*s), 0.65*s, 0.08*s, 1.3*s, lm, verts=7)
        L.add_cone(f"L3_{x:.1f}_{y:.1f}", (x, y, 4.0*s), 0.38*s, 0.04*s, 0.9*s, lm, verts=7)

    def rock(x, y, s=1.0):
        import bmesh
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.6*s, location=(x, y, 0.35*s))
        o = bpy.context.active_object; o.name = f"Rock_{x:.1f}_{y:.1f}"
        o.scale = (1.3, 0.9, 0.7)
        o.data.materials.append(stone)

    def torii(x, y, s=1.0):
        for sx in (-1, 1):
            L.add_cyl(f"TP{sx}_{x:.1f}", (x + 1.1*s*sx, y, 1.7*s), 0.13*s, 3.4*s, torii_red, verts=8)
        L.add_cube(f"TT_{x:.1f}", (x, y, 3.45*s), (3.0*s, 0.26*s, 0.22*s), darkstone)
        L.add_cube(f"TT2_{x:.1f}", (x, y, 3.15*s), (2.6*s, 0.16*s, 0.13*s), torii_red)

    def tower(x, y, rad=1.8, h=9.0, tiers=2):
        L.add_cyl(f"Tower_{x}_{y}", (x, y, h/2), rad, h, stone, verts=10)
        for t in range(tiers):
            L.add_cone(f"Roof_{x}_{y}_{t}", (x, y, h - 0.4 + t*1.8), rad*(1.5 - t*0.14), 0.12, 1.9, darkstone, verts=12)
        L.add_cube(f"Win_{x}_{y}", (x - rad*0.97, y, h*0.62), (0.06, 0.55, 0.9), glow)

    def lpost(x, y):
        L.add_cyl(f"LP_{x:.1f}_{y:.1f}", (x, y, 0.75), 0.05, 1.5, wood, verts=6)
        L.add_cube(f"LT_{x:.1f}", (x, y, 1.54), (0.30, 0.30, 0.06), darkstone)
        L.add_sphere(f"LG_{x:.1f}", (x, y, 1.32), 0.14, glow, seg=10, ring=6)

    # Flanking lamps outside acting radius
    lpost(-3.6, 1.5); lpost(3.6, 1.5)

    if etype == "bell_tower":
        tower(0, 12.0, 2.2, 11.0, 3)
        L.add_torus("BellRing", (0, 12.0, 8.4), 1.5, 0.12, glow, rot=(math.radians(90), 0, 0))
        for _ in range(9):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.8, 1.3), bl=(rnd.random()<0.3))
    elif etype == "ruins":
        for _ in range(8):
            x, y = rnd.uniform(-13, 13), rnd.uniform(7.0, 15.0)
            L.add_cyl(f"Pillar_{x:.1f}_{y:.1f}", (x, y, rnd.uniform(1.6, 2.8)), 0.34, rnd.uniform(3.2, 5.5), stone, verts=9)
            L.add_cube(f"PillarCap_{x:.1f}", (x, y, rnd.uniform(3.2, 5.5)+0.6), (0.9, 0.9, 0.25), darkstone)
        for _ in range(6):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype in ("castle", "citadel"):
        tower(-6.0, 12.0, 2.0, 9.0, 2); tower(6.0, 12.0, 2.0, 9.0, 2); tower(0, 15.0, 2.6, 13.0, 3)
        for sx in (-1, 1):
            L.add_cube(f"Wall{sx}", (sx*3.5, 12.0, 2.3), (5.0, 0.6, 4.6), stone)
            for i in range(5):
                L.add_cube(f"Crenel{sx}_{i}", (sx*3.5 - 2.0 + i*1.0, 12.0, 4.65), (0.55, 0.65, 0.65), stone)
        for _ in range(4):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype == "forest":
        for _ in range(18):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.85, 1.4), bl=(rnd.random()<0.25))
        for _ in range(6):
            x, y = safe_pos(6.8); rock(x, y, rnd.uniform(0.6, 1.4))
    elif etype == "shrine":
        torii(0, 7.5, 1.2); torii(0, 11.5, 1.0)
        L.add_cube("ShrinePath", (0, 5.5, 0.04), (2.2, 12.0, 0.10), stone)
        for _ in range(11):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.8, 1.3), bl=True)
    elif etype == "salt_marsh":
        L.add_cube("Water", (0, 6, -0.10), (80, 80, 0.06), water)
        for _ in range(10):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.1))
        for _ in range(6):
            x, y = safe_pos(6.5); rock(x, y, 0.8)
    elif etype == "cliff":
        L.add_cube("CliffL", (-9, 4, -0.9), (7, 24, 2.2), stone)
        L.add_cube("CliffR", (9, 4, -0.9), (7, 24, 2.2), stone)
        L.add_cube("CloudSea", (0, 14, -5.0), (100, 100, 0.2), water)
        for _ in range(5):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.7, 1.1))
    elif etype == "bridge":
        L.add_cube("BridgeDeck", (0, 0, -0.02), (6.5, 28, 0.16), ground_stage)
        for sx in (-1, 1):
            L.add_cube(f"Beam{sx}", (sx*3.2, 0, 0.7), (0.22, 28, 1.2), stone)
        L.add_cube("BWater", (0, 6, -2.8), (80, 80, 0.2), water)
        lpost(-2.9, 4.2); lpost(2.9, 4.2); lpost(-2.9, -4.2); lpost(2.9, -4.2)
    else:  # village
        for _ in range(5):
            x = rnd.choice([-1, 1]) * rnd.uniform(8.5, 14.0)
            y = rnd.uniform(5.0, 14.0)
            L.add_cube(f"House_{x:.1f}_{y:.1f}", (x, y, 1.25), (2.8, 3.2, 2.5), stone)
            L.add_cone(f"Roof_{x:.1f}_{y:.1f}", (x, y, 3.15), 2.5, 0.12, 1.5, darkstone, verts=4)
            L.add_cube(f"Win_{x:.1f}", (x, y - 1.62, 1.4), (0.55, 0.06, 0.55), glow)
        for _ in range(6):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.7, 1.15), bl=(rnd.random()<0.35))

    # Subtle atmospheric particles (only far from acting zone)
    weather = CFG.get("weather", "")
    if weather in ("fireflies", "embers", "petals", "snow", "sparks", "rain"):
        col = {"fireflies":[0.85,1.0,0.45],"embers":[1.0,0.5,0.2],"petals":[1.0,0.7,0.82],
               "snow":[0.92,0.96,1.0],"sparks":[1.0,0.88,0.45],"rain":[0.65,0.82,1.0]}.get(weather,[1,1,1])
        pm = L.emit_mat("part_" + weather, col, 2.0)
        for i in range(30):
            px = rnd.choice([-1, 1]) * rnd.uniform(3.5, 11.0)
            py = rnd.uniform(2.0, 12.0)
            pz = rnd.uniform(0.5, 5.5)
            L.add_sphere(f"Part{i}", (px, py, pz), 0.015 if weather != "petals" else 0.028, pm, seg=6, ring=4)

    # Simple distance fog cube behind camera plane for atmospheric depth
    fog_mat = bpy.data.materials.new("fog_volume")
    fog_mat.use_nodes = True
    nt = fog_mat.node_tree; nt.nodes.clear()
    fo = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (horizon[0]*0.9, horizon[1]*0.9, horizon[2]*0.9, 1)
    vol.inputs["Density"].default_value = 0.008
    nt.links.new(vol.outputs[0], fo.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=90, location=(0, 30, 20))
    fog = bpy.context.active_object; fog.name = "Fog"
    fog.data.materials.append(fog_mat)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, "style: stylized_sky_gradient_no_photo_hdri")
