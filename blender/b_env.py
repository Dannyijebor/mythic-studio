import bpy, math, os, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def build_env(CFG):
    L.reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    pal = CFG.get("palette", {}) or {}
    ground_rgb = pal.get("ground", [0.14, 0.17, 0.15])
    accent_rgb = pal.get("accent", [0.8, 0.55, 0.25])
    sky_rgb = pal.get("sky", [0.03, 0.04, 0.10])

    ground = L.toon_mat("ground", ground_rgb, 0.65)
    stage_mat = L.toon_mat("stage_floor", [min(1, ground_rgb[0]+0.08), min(1, ground_rgb[1]+0.08), min(1, ground_rgb[2]+0.10)], 0.6)
    stone = L.toon_mat("stone", [0.45, 0.45, 0.52], 0.55)
    darkstone = L.toon_mat("darkstone", [0.20, 0.20, 0.25], 0.55)
    wood = L.toon_mat("wood", [0.36, 0.22, 0.11], 0.6)
    leaf = L.toon_mat("leaf", [0.09, 0.38, 0.14], 0.55)
    blossom = L.toon_mat("blossom", [0.98, 0.48, 0.68], 0.52)
    glow = L.emit_mat("glow", accent_rgb, 3.2)
    water = L.toon_mat("water", [0.02, 0.08, 0.14], 0.15)

    # Base terrain
    L.add_cube("Ground", (0, 0, -0.08), (90, 90, 0.16), ground)
    # Flat clean acting stage at origin (radius 5.2m)
    L.add_cyl("ActingStage", (0, 0, -0.02), 5.4, 0.10, stage_mat, verts=32)
    L.add_torus("StageTrim", (0, 0, 0.03), 5.35, 0.05, stone, major_seg=48)

    # HDRI world
    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World")
        bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdri = CFG.get("hdri")
    loaded = False
    if hdri and os.path.exists(hdri):
        try:
            img = bpy.data.images.load(hdri, check_existing=True)
            et = nt.nodes.new("ShaderNodeTexEnvironment"); et.image = img
            tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, math.radians(180 + rnd.uniform(-20, 20)))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], et.inputs["Vector"])
            nt.links.new(et.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.65
            loaded = True
        except Exception as e:
            print("HDRI_WARN", e)
    if not loaded:
        bg.inputs["Color"].default_value = (sky_rgb[0], sky_rgb[1], sky_rgb[2], 1)
        bg.inputs["Strength"].default_value = 0.75
        L.add_sphere("Moon", (14, 26, 16), 2.2, L.emit_mat("moon", [0.92, 0.94, 1.0], 3.5), seg=12, ring=8)
    nt.links.new(bg.outputs[0], out.inputs[0])

    # Background-only CC0 Poly Haven models (y >= 6.5m, outside acting stage)
    models = CFG.get("models", []) or []
    for m in models[:2]:
        objs = L.import_asset(m.get("path"))
        if not objs: continue
        kind = (m.get("kind") or "rock").lower()
        if "tree" in kind: th = rnd.uniform(4.2, 6.2)
        elif "statue" in kind: th = rnd.uniform(2.2, 3.0)
        elif "lantern" in kind: th = rnd.uniform(1.1, 1.4)
        elif "rock" in kind or "boulder" in kind: th = rnd.uniform(0.7, 1.4)
        else: th = rnd.uniform(1.4, 2.4)
        ang = math.radians(rnd.uniform(-55, 55))
        dist = rnd.uniform(5.0, 8.5)
        bx = math.sin(ang) * dist
        by = 6.0 + math.cos(ang) * dist * 0.8
        L.place_background_objs(objs, (bx, by, 0.0), rnd.uniform(0, 6.28), th)

    torii_red = L.toon_mat("torii_red", [0.78, 0.12, 0.12], 0.5)

    def tree(x, y, s=1.0, bl=False):
        L.add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x, y, 1.25*s), 0.13*s, 2.5*s, wood, verts=7)
        lm = blossom if bl else leaf
        L.add_cone(f"L1_{x:.1f}_{y:.1f}", (x, y, 2.7*s), 1.05*s, 0.15*s, 1.6*s, lm, verts=7)
        L.add_cone(f"L2_{x:.1f}_{y:.1f}", (x, y, 3.5*s), 0.72*s, 0.08*s, 1.3*s, lm, verts=7)
        L.add_cone(f"L3_{x:.1f}_{y:.1f}", (x, y, 4.2*s), 0.42*s, 0.04*s, 1.0*s, lm, verts=7)

    def safe_pos(min_r=6.4):
        for _ in range(30):
            x = rnd.uniform(-14, 14); y = rnd.uniform(-12, 16)
            if math.hypot(x, y) >= min_r and abs(x) > 2.2:
                return x, y
        return 8.0, 8.0

    def torii(x, y, s=1.0):
        for sx in (-1,1):
            L.add_cyl(f"TP{sx}_{x:.1f}", (x + 1.1*s*sx, y, 1.75*s), 0.13*s, 3.5*s, torii_red, verts=8)
        L.add_cube(f"TT_{x:.1f}", (x, y, 3.55*s), (3.0*s, 0.26*s, 0.22*s), darkstone)
        L.add_cube(f"TT2_{x:.1f}", (x, y, 3.25*s), (2.6*s, 0.16*s, 0.13*s), torii_red)

    def tower(x, y, rad=1.8, h=9.0, tiers=2):
        L.add_cyl(f"Tower_{x}_{y}", (x, y, h/2), rad, h, stone, verts=10)
        for t in range(tiers):
            L.add_cone(f"Roof_{x}_{y}_{t}", (x, y, h - 0.4 + t*1.8), rad*(1.5 - t*0.14), 0.12, 1.9, darkstone, verts=12)
        L.add_cube(f"Win_{x}_{y}", (x - rad*0.97, y, h*0.62), (0.05, 0.55, 0.9), glow)

    def lpost(x, y):
        L.add_cyl(f"LP_{x:.1f}_{y:.1f}", (x, y, 0.75), 0.05, 1.5, wood, verts=6)
        L.add_cube(f"LT_{x:.1f}", (x, y, 1.54), (0.30, 0.30, 0.06), darkstone)
        L.add_sphere(f"LG_{x:.1f}", (x, y, 1.32), 0.13, glow, seg=10, ring=6)

    # Flanking lanterns outside acting radius
    lpost(-3.4, 1.8); lpost(3.4, 1.8)

    if etype == "bell_tower":
        tower(0, 10.5, 2.2, 11.0, 3)
        L.add_torus("BellRing", (0, 10.5, 8.4), 1.5, 0.12, glow, rot=(math.radians(90),0,0))
        for _ in range(8):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.8, 1.3), bl=(rnd.random()<0.3))
    elif etype == "ruins":
        for _ in range(7):
            x, y = rnd.uniform(-12, 12), rnd.uniform(6.0, 14.0)
            L.add_cyl(f"Pillar_{x:.1f}_{y:.1f}", (x, y, rnd.uniform(1.5, 2.8)), 0.34, rnd.uniform(3.0, 5.2), stone, verts=9)
        for _ in range(5):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype == "castle" or etype == "citadel":
        tower(-5.0, 10.0, 1.9, 8.5, 2); tower(5.0, 10.0, 1.9, 8.5, 2); tower(0, 13.0, 2.5, 12.0, 3)
        for sx in (-1, 1):
            L.add_cube(f"Wall{sx}", (sx*3.0, 10.0, 2.3), (4.6, 0.6, 4.6), stone)
        for _ in range(4):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype == "forest":
        for _ in range(16):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.8, 1.35), bl=(rnd.random()<0.25))
    elif etype == "shrine":
        torii(0, 6.8, 1.15); torii(0, 10.5, 0.95)
        for _ in range(9):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.8, 1.25), bl=True)
    elif etype == "salt_marsh":
        L.add_cube("Water", (0, 4, -0.12), (70, 70, 0.08), water)
        for _ in range(9):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype == "cliff":
        L.add_cube("CliffL", (-8, 2, -0.9), (6, 22, 2.2), stone)
        L.add_cube("CliffR", (8, 2, -0.9), (6, 22, 2.2), stone)
        L.add_cube("CloudSea", (0, 12, -4.5), (90, 90, 0.2), water)
        for _ in range(4):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.6, 1.0))
    elif etype == "bridge":
        L.add_cube("BridgeDeck", (0, 0, -0.01), (6.2, 24, 0.14), stage_mat)
        for sx in (-1, 1):
            L.add_cube(f"Beam{sx}", (sx*3.0, 0, 0.65), (0.22, 24, 1.2), stone)
        L.add_cube("BWater", (0, 4, -2.5), (70, 70, 0.2), water)
    else:  # village
        for _ in range(5):
            x = rnd.choice([-1, 1]) * rnd.uniform(7.5, 13.0)
            y = rnd.uniform(4.0, 13.0)
            L.add_cube(f"House_{x:.1f}_{y:.1f}", (x, y, 1.2), (2.6, 3.0, 2.4), stone)
            L.add_cone(f"Roof_{x:.1f}_{y:.1f}", (x, y, 3.05), 2.4, 0.12, 1.5, darkstone, verts=4)
            L.add_cube(f"Win_{x:.1f}", (x, y - 1.52, 1.4), (0.55, 0.06, 0.55), glow)
        for _ in range(5):
            x, y = safe_pos(); tree(x, y, rnd.uniform(0.7, 1.1), bl=(rnd.random()<0.3))

    # Subtle background/side weather particles (never in acting zone)
    weather = CFG.get("weather", "")
    if weather in ("fireflies", "embers", "petals", "snow", "sparks", "rain"):
        col = {"fireflies":[0.85,1.0,0.45],"embers":[1.0,0.5,0.2],"petals":[1.0,0.68,0.8],
               "snow":[0.92,0.96,1.0],"sparks":[1.0,0.88,0.45],"rain":[0.65,0.82,1.0]}.get(weather,[1,1,1])
        pm = L.emit_mat("part_" + weather, col, 2.2)
        for i in range(24):
            px = rnd.choice([-1, 1]) * rnd.uniform(2.5, 9.0)
            py = rnd.uniform(-1.0, 9.0)
            pz = rnd.uniform(0.5, 4.5)
            L.add_sphere(f"Part{i}", (px, py, pz), 0.018 if weather!="petals" else 0.032, pm, seg=6, ring=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, bool(hdri), len(models))
