import bpy, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

def rig_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    h = float(CFG.get("height", 1.75))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "CharacterBody"

    bpy.ops.object.armature_add(location=(0, 0, 0))
    arm = bpy.context.active_object
    arm.name = "Rig"
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb):
        eb.remove(b)

    def bn(n, hd, tl, par=None):
        b = eb.new(n)
        b.head = hd
        b.tail = tl
        if par:
            b.parent = par
        return b

    root = bn("root", (0, 0, 0), (0, 0, 0.08))
    hips = bn("hips", (0, 0, 0.48 * h), (0, 0, 0.60 * h), root)
    spine = bn("spine", (0, 0, 0.60 * h), (0, 0, 0.78 * h), hips)
    chest = bn("chest", (0, 0, 0.78 * h), (0, 0, 0.86 * h), spine)
    neck = bn("neck", (0, 0, 0.86 * h), (0, 0, 0.91 * h), chest)
    head = bn("head", (0, 0, 0.91 * h), (0, 0, 1.03 * h), neck)
    bn("jaw", (0, -0.04 * h, 0.87 * h), (0, -0.13 * h, 0.84 * h), head)
    for s, sx in (("L", 1), ("R", -1)):
        sh = bn("shoulder." + s, (0.04 * h * sx, 0, 0.84 * h), (0.15 * h * sx, 0, 0.80 * h), chest)
        ua = bn("upper_arm." + s, (0.15 * h * sx, 0, 0.80 * h), (0.19 * h * sx, 0, 0.56 * h), sh)
        fa = bn("forearm." + s, (0.19 * h * sx, 0, 0.56 * h), (0.23 * h * sx, 0, 0.36 * h), ua)
        bn("hand." + s, (0.23 * h * sx, 0, 0.36 * h), (0.25 * h * sx, 0, 0.28 * h), fa)
        th = bn("thigh." + s, (0.06 * h * sx, 0, 0.48 * h), (0.065 * h * sx, 0, 0.27 * h), hips)
        sh2 = bn("shin." + s, (0.065 * h * sx, 0, 0.27 * h), (0.065 * h * sx, 0, 0.05 * h), th)
        bn("foot." + s, (0.065 * h * sx, 0, 0.05 * h), (0.065 * h * sx, -0.14 * h, 0.02 * h), sh2)
    bpy.ops.object.mode_set(mode="OBJECT")

    vgroups = {}
    for bname in ["hips", "spine", "chest", "head", "jaw", "neck",
                  "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R",
                  "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]:
        vgroups[bname] = body.vertex_groups.new(name=bname)

    for v in body.data.vertices:
        co = body.matrix_world @ v.co
        x, y, z = co.x / h, co.y / h, co.z / h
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

def animate_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        return
    action = CFG.get("action", "talk")
    frames = int(CFG.get("frames", 10))
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    def kf(name, f, rot=None, loc=None):
        pb = arm.pose.bones.get(name)
        if not pb:
            return
        if rot is not None:
            pb.rotation_euler = rot
            pb.keyframe_insert("rotation_euler", frame=f)
        if loc is not None:
            pb.location = loc
            pb.keyframe_insert("location", frame=f)

    for f in range(1, frames + 1):
        t = f / max(1, frames) * 2 * math.pi
        if action == "talk":
            kf("head", f, rot=(math.sin(t * 1.6) * 0.06, 0, math.sin(t * 0.8) * 0.09))
            kf("jaw", f, rot=(abs(math.sin(t * 3.0)) * 0.38, 0, 0))
            kf("chest", f, rot=(math.sin(t) * 0.03, 0, 0))
            kf("upper_arm.L", f, rot=(0.15 * math.sin(t), 0.28 + math.sin(t) * 0.10, 0))
            kf("upper_arm.R", f, rot=(-0.12 * math.sin(t), -0.28 - math.sin(t) * 0.10, 0))
            kf("forearm.R", f, rot=(-0.15, 0, 0))
        elif action == "walk":
            kf("thigh.L", f, rot=(math.sin(t) * 0.65, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t + math.pi) * 0.65, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t + 0.6)) * 0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t + math.pi + 0.6)) * 0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t + math.pi) * 0.5, 0, 0))
            kf("upper_arm.R", f, rot=(math.sin(t) * 0.5, 0, 0))
            kf("hips", f, loc=(0, 0, abs(math.sin(t)) * 0.025))
            kf("head", f, rot=(0, 0, math.sin(t) * 0.05))
        elif action == "cast":
            kf("upper_arm.R", f, rot=(-1.25 + math.sin(t) * 0.12, 0, 0.15))
            kf("forearm.R", f, rot=(-0.65, 0, 0))
            kf("upper_arm.L", f, rot=(-0.4, 0.3, 0))
            kf("chest", f, rot=(-0.08 * math.sin(t), 0, 0))
            kf("head", f, rot=(-0.12 + math.sin(t) * 0.04, 0, 0))
            kf("jaw", f, rot=(abs(math.sin(t * 2.4)) * 0.30, 0, 0))
        elif action == "combat":
            swing = math.sin(t * 2)
            kf("upper_arm.R", f, rot=(-1.3 * abs(swing), 0, 0.38 * swing))
            kf("forearm.R", f, rot=(-0.75 * abs(swing), 0, 0))
            kf("chest", f, rot=(0, 0, 0.30 * swing))
            kf("thigh.L", f, rot=(0.38 * abs(swing), 0, 0))
            kf("thigh.R", f, rot=(-0.38 * abs(swing), 0, 0))
            kf("jaw", f, rot=(0.18, 0, 0))
        else:
            kf("chest", f, rot=(math.sin(t) * 0.03, 0, 0))
            kf("head", f, rot=(math.sin(t * 0.7) * 0.05, 0, math.sin(t * 0.5) * 0.06))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action)
