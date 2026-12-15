import bpy, math, os, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def build_env(CFG):
    L.reset()
    rnd = random.Random(CFG.get("seed", 1))
    etype = CFG.get("type", "ruins")
    pal = CFG.get("palette", {}) or {}
    ground_rgb = pal.get("ground", [0.12, 0.15, 0.13])
    accent_rgb = pal.get("accent", [0.8, 0.55, 0.25])
    sky_rgb = pal.get("sky", [0.02, 0.03, 0.08])
    ground = L.toon_mat("ground", ground_rgb, 0.5)
    stone = L.toon_mat("stone", [0.36, 0.36, 0.42], 0.46)
    darkstone = L.toon_mat("darkstone", [0.16, 0.16, 0.20], 0.46)
    wood = L.toon_mat("wood", [0.30, 0.18, 0.09], 0.46)
    leaf = L.toon_mat("leaf", [0.07, 0.32, 0.12] if etype in ("forest", "shrine") else [0.22, 0.30, 0.12], 0.44)
    blossom = L.toon_mat("blossom", [0.95, 0.45, 0.65], 0.44)
    glow = L.emit_mat("glow", accent_rgb, 4.5)
    water = L.toon_mat("water", [0.02, 0.08, 0.12], 0.12)
    try:
        water.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.4
    except Exception:
        pass

    L.add_cube("Ground", (0, 0, -0.06), (80, 80, 0.12), ground)

    wd = bpy.context.scene.world
    if wd is None:
        wd = bpy.data.worlds.new("World")
        bpy.context.scene.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    hdri = CFG.get("hdri")
    loaded = False
    if hdri and os.path.exists(hdri):
        try:
            img = bpy.data.images.load(hdri, check_existing=True)
            et = nt.nodes.new("ShaderNodeTexEnvironment")
            et.image = img
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, math.radians(rnd.uniform(0, 360)))
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], et.inputs["Vector"])
            nt.links.new(et.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.75
            loaded = True
        except Exception as e:
            print("HDRI_WARN", e)
    if not loaded:
        bg.inputs["Color"].default_value = (sky_rgb[0], sky_rgb[1], sky_rgb[2], 1)
        bg.inputs["Strength"].default_value = 0.8
        L.add_sphere("Moon", (12, 22, 14), 2.0, L.emit_mat("moon", [0.9, 0.92, 1.0], 4.0), seg=12, ring=8)
    nt.links.new(bg.outputs[0], out.inputs[0])

    models = CFG.get("models", []) or []
    for m in models:
        objs = L.import_asset(m.get("path"))
        if not objs:
            continue
        kind = (m.get("kind") or "prop").lower()
        if "tree" in kind:
            th = rnd.uniform(3.5, 6.5)
        elif "rock" in kind or "boulder" in kind:
            th = rnd.uniform(0.8, 2.2)
        elif "lantern" in kind:
            th = rnd.uniform(1.0, 1.5)
        elif "statue" in kind:
            th = rnd.uniform(2.4, 3.6)
        else:
            th = rnd.uniform(1.2, 2.6)
        ang = rnd.uniform(-1.2, 1.2)
        dist = rnd.uniform(3.2, 7.5)
        L.place_objs(objs, (math.sin(ang) * dist, 1.5 + math.cos(ang) * dist * 0.45, 0.0), rnd.uniform(0, 6.28), th)

    torii_red = L.toon_mat("torii_red", [0.75, 0.10, 0.10], 0.45)

    def tree(x, y, s=1.0, bl=False):
        L.add_cyl(f"Trunk_{x:.1f}_{y:.1f}", (x, y, 1.25 * s), 0.14 * s, 2.5 * s, wood, verts=7)
        lm = blossom if bl else leaf
        L.add_cone(f"L1_{x:.1f}_{y:.1f}", (x, y, 2.7 * s), 1.15 * s, 0.15 * s, 1.7 * s, lm, verts=7)
        L.add_cone(f"L2_{x:.1f}_{y:.1f}", (x, y, 3.6 * s), 0.78 * s, 0.08 * s, 1.4 * s, lm, verts=7)
        L.add_cone(f"L3_{x:.1f}_{y:.1f}", (x, y, 4.3 * s), 0.45 * s, 0.04 * s, 1.1 * s, lm, verts=7)

    def torii(x, y, s=1.0):
        for sx in (-1, 1):
            L.add_cyl(f"TP{sx}_{x:.1f}", (x + 1.1 * s * sx, y, 1.7 * s), 0.14 * s, 3.4 * s, torii_red, verts=8)
        L.add_cube(f"TT_{x:.1f}", (x, y, 3.45 * s), (3.0 * s, 0.28 * s, 0.24 * s), darkstone)
        L.add_cube(f"TT2_{x:.1f}", (x, y, 3.15 * s), (2.6 * s, 0.18 * s, 0.14 * s), torii_red)

    def tower(x, y, rad=1.8, h=9.0, tiers=2):
        L.add_cyl(f"Tower_{x}_{y}", (x, y, h / 2), rad, h, stone, verts=10)
        for t in range(tiers):
            L.add_cone(f"Roof_{x}_{y}_{t}", (x, y, h - 0.5 + t * 1.8), rad * (1.55 - t * 0.15), 0.12, 1.9, darkstone, verts=12)
        L.add_cube(f"Win_{x}_{y}", (x - rad * 0.97, y, h * 0.62), (0.05, 0.55, 0.9), glow)

    def lpost(x, y):
        L.add_cyl(f"LP_{x:.1f}_{y:.1f}", (x, y, 0.7), 0.05, 1.4, wood, verts=6)
        L.add_cube(f"LT_{x:.1f}", (x, y, 1.48), (0.32, 0.32, 0.06), darkstone)
        L.add_sphere(f"LG_{x:.1f}", (x, y, 1.28), 0.14, glow, seg=10, ring=6)

    def arch(x, y, s=1.0):
        for sx in (-1, 1):
            L.add_cube(f"AC{sx}_{x:.1f}", (x + 1.0 * s * sx, y, 1.6 * s), (0.45 * s, 0.45 * s, 3.2 * s), stone)
        L.add_cube(f"AT_{x:.1f}", (x, y, 3.4 * s), (2.6 * s, 0.5 * s, 0.45 * s), stone)

    if etype == "bell_tower":
        tower(0, 5.5, 2.3, 11.5, 3)
        L.add_torus("BellRing", (0, 5.5, 8.6), 1.6, 0.14, glow, rot=(math.radians(90), 0, 0))
        L.add_sphere("Bell", (0, 5.5, 8.6), 0.7, darkstone, scale=(0.8, 0.8, 1.2))
        lpost(-2.4, -1.8); lpost(2.4, -1.8)
        for _ in range(8):
            tree(rnd.uniform(-14, 14), rnd.uniform(-10, -2), rnd.uniform(0.7, 1.2), bl=(rnd.random() < 0.3))
    elif etype == "ruins":
        for _ in range(7):
            x, y = rnd.uniform(-9, 9), rnd.uniform(-4, 9)
            L.add_cyl(f"Pillar_{x:.1f}", (x, y, rnd.uniform(1.1, 2.4)), 0.36, rnd.uniform(2.2, 4.8), stone, verts=9)
        arch(-2.8, 5.5, 1.0); arch(2.8, 6.5, 1.1)
        L.add_torus("MagicCircle", (0, 0, 0.06), 2.2, 0.045, glow)
        L.add_torus("MagicCircle2", (0, 0, 0.07), 1.5, 0.030, glow)
        lpost(-3.2, -2.0); lpost(3.2, -2.0)
        for _ in range(5):
            tree(rnd.uniform(-14, 14), rnd.uniform(-12, 12), rnd.uniform(0.5, 0.9))
    elif etype == "castle":
        tower(-4.5, 6, 1.8, 8.2, 2); tower(4.5, 6, 1.8, 8.2, 2); tower(0, 9, 2.5, 12.2, 3)
        for sx in (-1, 1):
            L.add_cube(f"Wall{sx}", (sx * 3.0, 6.0, 2.2), (4.8, 0.6, 4.4), stone)
            for i in range(4):
                L.add_cube(f"Crenel{sx}_{i}", (sx * 3.0 - 1.8 + i * 1.2, 6.0, 4.55), (0.6, 0.65, 0.7), stone)
        lpost(-2.4, -1.8); lpost(2.4, -1.8)
        for _ in range(5):
            tree(rnd.uniform(-12, 12), rnd.uniform(-9, 1), rnd.uniform(0.5, 0.95))
    elif etype == "citadel":
        for sx in (-1, 1):
            tower(sx * 4.5, 6, 2.0, 10, 3)
        tower(0, 10, 2.7, 13.5, 3)
        for sx in (-1, 0, 1):
            L.add_cube(f"Bridge{sx}", (sx * 2.2, 0, 0.06), (2.0, 7.0, 0.12), darkstone)
        for sx in (-1, 1):
            L.add_cube(f"BRail{sx}", (sx * 3.2, 0, 0.55), (0.18, 7.0, 1.0), stone)
        L.add_torus("CitadelRing", (0, 0, 0.08), 2.6, 0.05, glow)
    elif etype == "forest":
        for _ in range(18):
            tree(rnd.uniform(-15, 15), rnd.uniform(-12, 14), rnd.uniform(0.75, 1.35), bl=(rnd.random() < 0.22))
        for _ in range(6):
            x, y = rnd.uniform(-10, 10), rnd.uniform(-8, 8)
            L.add_cube(f"Path_{x:.1f}", (x, y, 0.03), (rnd.uniform(0.6, 1.2), rnd.uniform(0.5, 0.9), 0.06), stone, rot=(0, 0, rnd.uniform(0, 3.14)))
    elif etype == "shrine":
        torii(0, 3.8, 1.1); torii(0, 6.8, 0.9)
        L.add_cube("ShrinePath", (0, 3.0, 0.04), (2.4, 9.0, 0.08), stone)
        for _ in range(10):
            tree(rnd.uniform(-13, 13), rnd.uniform(-8, 12), rnd.uniform(0.7, 1.2), bl=True)
        lpost(-2.0, 1.5); lpost(2.0, 1.5); lpost(-2.0, 5.2); lpost(2.0, 5.2)
    elif etype == "salt_marsh":
        L.add_cube("Water", (0, 0, 0.02), (42, 42, 0.03), water)
        L.add_torus("MarshRing", (0, 0, 0.05), 2.3, 0.04, glow)
        for _ in range(10):
            x, y = rnd.uniform(-12, 12), rnd.uniform(-10, 12)
            if abs(x) < 2.2:
                continue
            tree(x, y, rnd.uniform(0.6, 1.1), bl=False)
        for _ in range(8):
            x, y = rnd.uniform(-8, 8), rnd.uniform(-6, 8)
            L.add_cone(f"Reed_{x:.1f}", (x, y, 0.45), 0.04, 0.01, 0.9, leaf, verts=5)
    elif etype == "cliff":
        L.add_cube("CliffL", (-6, 0, -1.0), (7, 14, 3.0), stone)
        L.add_cube("CliffR", (6, 0, -1.0), (7, 14, 3.0), stone)
        L.add_cube("CliffPath", (0, 0, -0.08), (5, 14, 0.16), darkstone)
        L.add_cube("CloudSea", (0, 6, -4.0), (60, 60, 0.2), water)
        lpost(-2.4, -1.5); lpost(2.4, -1.5)
        for _ in range(4):
            tree(rnd.uniform(-11, 11), rnd.uniform(-8, 8), rnd.uniform(0.6, 1.0), bl=False)
    elif etype == "bridge":
        L.add_cube("BridgeDeck", (0, 0, 0.05), (3.2, 16, 0.2), darkstone)
        for sx in (-1, 1):
            L.add_cube(f"Beam{sx}", (sx * 1.5, 0, 0.65), (0.18, 16, 1.1), stone)
        L.add_cube("BWater", (0, 0, -2.0), (50, 50, 0.2), water)
        lpost(-1.3, 4.5); lpost(1.3, 4.5); lpost(-1.3, -4.5); lpost(1.3, -4.5)
    else:
        for _ in range(5):
            x, y = rnd.uniform(-9, 9), rnd.uniform(-7, 9)
            if abs(x) < 2.2 and abs(y) < 2.5:
                continue
            L.add_cube(f"House_{x:.1f}_{y:.1f}", (x, y, 1.15), (2.4, 2.8, 2.3), stone)
            L.add_cone(f"Roof_{x:.1f}_{y:.1f}", (x, y, 2.95), 2.3, 0.12, 1.5, darkstone, verts=4)
            L.add_cube(f"Win_{x:.1f}", (x, y - 1.42, 1.4), (0.55, 0.06, 0.55), glow)
        lpost(-2.0, -1.8); lpost(2.0, -1.8)
        for _ in range(5):
            tree(rnd.uniform(-13, 13), rnd.uniform(-10, 10), rnd.uniform(0.6, 1.05), bl=(rnd.random() < 0.3))

    weather = CFG.get("weather", "")
    if weather in ("fireflies", "embers", "petals", "snow", "sparks", "rain"):
        col = {"fireflies": [0.8, 1.0, 0.4], "embers": [1.0, 0.45, 0.15],
               "petals": [1.0, 0.65, 0.75], "snow": [0.9, 0.95, 1.0],
               "sparks": [1.0, 0.85, 0.4], "rain": [0.6, 0.8, 1.0]}.get(weather, [1, 1, 1])
        pm = L.emit_mat("part_" + weather, col, 2.8)
        for i in range(28):
            L.add_sphere(f"Part{i}", (rnd.uniform(-9, 9), rnd.uniform(-5, 7), rnd.uniform(0.3, 4.2)),
                         0.025 if weather != "petals" else 0.045, pm, seg=6, ring=4)

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ENV_SAVED", CFG["out"], etype, bool(hdri), len(models))
