import bpy, math, json, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

def _dist_point_segment(p, a, b):
    ab = b - a
    t = 0.0
    denom = ab.length_squared
    if denom > 1e-9:
        t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length

def _bone_parent(obj, arm, bone_name):
    bpy.context.view_layer.update()
    bone = arm.data.bones.get(bone_name)
    if not bone:
        obj.parent = arm
        return
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    # Preserve world transform relative to bone tail/head
    bone_tail_world = arm.matrix_world @ bone.tail_local
    obj.matrix_parent_inverse = (arm.matrix_world @ bone.matrix_local).inverted()
    # Blender bone parenting places origin at bone tail; offset accordingly
    parent_mat = arm.matrix_world @ bone.matrix_local
    tail_offset = bone.length
    # Easier: compute current world matrix and set matrix_parent_inverse
    world_before = obj.matrix_world.copy()
    obj.matrix_parent_inverse = (arm.matrix_world @ bone.matrix_local).inverted()
    # Undo tail shift so object stays exactly where it was built
    obj.matrix_parent_inverse.translation -= Vector((0, tail_offset, 0)) * 0
    obj.matrix_world = world_before

def rig_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    meta_obj = next((o for o in bpy.data.objects if "SkeletonMeta" in o.name), None)
    if meta_obj and "skeleton_json" in meta_obj:
        meta = json.loads(meta_obj["skeleton_json"])
        pts = [Vector(p) for p in meta["joints"]]
        h = float(meta.get("height", CFG.get("height", 1.75)))
        w = float(meta.get("width_scale", 1.0))
    else:
        h = float(CFG.get("height", 1.75)); w = 1.0
        pts = [Vector((0,0,0.50*h)), Vector((0,0,0.62*h)), Vector((0,0,0.77*h)),
               Vector((0,0,0.84*h)), Vector((0,0,0.90*h)), Vector((0,0,1.03*h)),
               Vector((0.16*h*w,0,0.81*h)), Vector((0.21*h*w,0,0.59*h)), Vector((0.24*h*w,0,0.39*h)), Vector((0.255*h*w,0,0.30*h)),
               Vector((-0.16*h*w,0,0.81*h)), Vector((-0.21*h*w,0,0.59*h)), Vector((-0.24*h*w,0,0.39*h)), Vector((-0.255*h*w,0,0.30*h)),
               Vector((0.075*h,0,0.48*h)), Vector((0.08*h,0,0.27*h)), Vector((0.08*h,0,0.06*h)), Vector((0.08*h,-0.10*h,0.03*h)),
               Vector((-0.075*h,0,0.48*h)), Vector((-0.08*h,0,0.27*h)), Vector((-0.08*h,0,0.06*h)), Vector((-0.08*h,-0.10*h,0.03*h))]

    # Create armature matching skeleton joints
    bpy.ops.object.armature_add(location=(0, 0, 0))
    arm = bpy.context.active_object; arm.name = "Rig"
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in list(eb): eb.remove(b)
    def bn(n, a, b, par=None):
        bo = eb.new(n); bo.head = a; bo.tail = b
        if par: bo.parent = par
        return bo

    root = bn("root", Vector((0,0,0)), Vector((0,0,0.1)))
    hips = bn("hips", pts[0], pts[1], root)
    spine = bn("spine", pts[1], pts[2], hips)
    chest = bn("chest", pts[2], pts[3], spine)
    neck = bn("neck", pts[3], pts[4], chest)
    head = bn("head", pts[4], pts[5], neck)
    bn("jaw", Vector((0, -0.03*h, 0.94*h)), Vector((0, -0.09*h, 0.91*h)), head)
    sh_l = bn("shoulder.L", pts[2], pts[6], chest)
    ua_l = bn("upper_arm.L", pts[6], pts[7], sh_l)
    fa_l = bn("forearm.L", pts[7], pts[8], ua_l)
    bn("hand.L", pts[8], pts[9], fa_l)
    sh_r = bn("shoulder.R", pts[2], pts[10], chest)
    ua_r = bn("upper_arm.R", pts[10], pts[11], sh_r)
    fa_r = bn("forearm.R", pts[11], pts[12], ua_r)
    bn("hand.R", pts[12], pts[13], fa_r)
    th_l = bn("thigh.L", pts[14], pts[15], hips)
    sh2_l = bn("shin.L", pts[15], pts[16], th_l)
    bn("foot.L", pts[16], pts[17], sh2_l)
    th_r = bn("thigh.R", pts[18], pts[19], hips)
    sh2_r = bn("shin.R", pts[19], pts[20], th_r)
    bn("foot.R", pts[20], pts[21], sh2_r)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Segment list for deterministic smooth weighting of unified Body
    segs = [
        ("hips", pts[0], pts[1]), ("spine", pts[1], pts[2]), ("chest", pts[2], pts[3]),
        ("neck", pts[3], pts[4]), ("head", pts[4], pts[5]),
        ("upper_arm.L", pts[6], pts[7]), ("forearm.L", pts[7], pts[8]), ("hand.L", pts[8], pts[9]),
        ("upper_arm.R", pts[10], pts[11]), ("forearm.R", pts[11], pts[12]), ("hand.R", pts[12], pts[13]),
        ("thigh.L", pts[14], pts[15]), ("shin.L", pts[15], pts[16]), ("foot.L", pts[16], pts[17]),
        ("thigh.R", pts[18], pts[19]), ("shin.R", pts[19], pts[20]), ("foot.R", pts[20], pts[21]),
    ]
    body = next((o for o in bpy.data.objects if o.name.endswith("_Body")), None)
    if body:
        vgs = {name: body.vertex_groups.new(name=name) for name, _, _ in segs}
        for v in body.data.vertices:
            co = body.matrix_world @ v.co
            dists = sorted(((_dist_point_segment(co, a, b), name) for name, a, b in segs), key=lambda x: x[0])
            d1, n1 = dists[0]; d2, n2 = dists[1]
            w1 = 1.0 / (d1**4 + 1e-6); w2 = 1.0 / (d2**4 + 1e-6)
            tot = w1 + w2
            vgs[n1].add([v.index], w1 / tot, "REPLACE")
            if (w2 / tot) > 0.05:
                vgs[n2].add([v.index], w2 / tot, "REPLACE")
        mod = body.modifiers.new("Armature", "ARMATURE"); mod.object = arm
        body.parent = arm
        # Smooth slightly to prevent creases
        sub = body.modifiers.new("Smooth", "SMOOTH"); sub.factor = 0.25; sub.iterations = 1

    # Bone-parent every other object cleanly by name
    for obj in list(bpy.data.objects):
        if obj in (arm, body) or obj.type == "ARMATURE" or "SkeletonMeta" in obj.name:
            continue
        n = obj.name
        bone_target = "chest"
        if "Weapon" in n:
            bone_target = "hand.R"
        elif any(k in n for k in ("Head", "Hair", "Eye", "Sclera", "Iris", "Pupil", "Shine", "Brow", "Mouth", "Nose", "Ear", "Mask", "Goggle")):
            bone_target = "head"
        elif "Scarf" in n or "Collar" in n:
            bone_target = "neck"
        elif any(k in n for k in ("Sleeve", "Pauldron", "ShoulderBall")):
            bone_target = "upper_arm.L" if n.endswith("L") or "_L" in n or "L_" in n else "upper_arm.R"
        elif "Bracer" in n:
            bone_target = "forearm.L" if n.endswith("L") or "L" in n else "forearm.R"
        elif any(k in n for k in ("Boot", "Skirt", "Robe", "CoatTail")):
            bone_target = "hips" if ("Skirt" in n or "Robe" in n) else ("foot.L" if n.endswith("L") else "foot.R")
        elif "Belt" in n or "Buckle" in n or "Cape" in n or "CoatTorso" in n or "ChestPlate" in n:
            bone_target = "chest"
        # Keep original world location when parenting to bone
        bpy.context.view_layer.update()
        world_before = obj.matrix_world.copy()
        obj.parent = arm
        obj.parent_type = "BONE"
        obj.parent_bone = bone_target
        # Compute parent matrix so obj stays in place
        b = arm.data.bones.get(bone_target)
        if b:
            # bone parent origin is bone tail in pose; set inverse to preserve world transform
            obj.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local).inverted()
            obj.matrix_world = world_before

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("RIG_SAVED", CFG["out"])

def animate_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm: return
    action = CFG.get("action", "talk")
    expr = CFG.get("expression", "smile")
    frames = int(CFG.get("frames", 8))
    audio_env = CFG.get("audio_env") or [0.5] * frames
    if not isinstance(audio_env, list) or not audio_env:
        audio_env = [0.5] * frames
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    def kf(name, f, rot=None, loc=None):
        pb = arm.pose.bones.get(name)
        if not pb: return
        if rot is not None:
            pb.rotation_euler = rot; pb.keyframe_insert("rotation_euler", frame=f)
        if loc is not None:
            pb.location = loc; pb.keyframe_insert("location", frame=f)

    # Facial child objects (parented to head/jaw)
    mouth = next((o for o in bpy.data.objects if o.name.endswith("_Mouth")), None)
    mc_l = next((o for o in bpy.data.objects if o.name.endswith("_MouthCornerL")), None)
    mc_r = next((o for o in bpy.data.objects if o.name.endswith("_MouthCornerR")), None)
    brow_l = next((o for o in bpy.data.objects if o.name.endswith("_Brow-1") or o.name.endswith("_Brow1") or ("_Brow" in o.name and o.location.x > 0)), None)
    brow_r = next((o for o in bpy.data.objects if "_Brow" in o.name and o.location.x < 0), None)

    # Save base facial positions
    def base_loc(o):
        if not o: return Vector((0,0,0))
        return o.location.copy()
    mouth_base = base_loc(mouth)
    mcl_base = base_loc(mc_l); mcr_base = base_loc(mc_r)
    bl_base = base_loc(brow_l); br_base = base_loc(brow_r)

    for f in range(1, frames + 1):
        t = f / max(1, frames) * 2 * math.pi
        env = float(audio_env[min(f - 1, len(audio_env) - 1)])
        # Base talk/listen/idle subtle motion
        if action.startswith("talk"):
            kf("spine", f, rot=(0.03, 0, math.sin(t * 0.5) * 0.04))
            kf("chest", f, rot=(math.sin(t) * 0.03, 0, math.sin(t * 0.7) * 0.03))
            kf("head", f, rot=(math.sin(t * 1.2) * 0.05, 0, math.sin(t * 0.8) * 0.08))
            kf("jaw", f, rot=(env * 0.28, 0, 0))
            kf("upper_arm.L", f, rot=(0.10 * math.sin(t), 0.18 + 0.08 * math.sin(t * 0.7), 0))
            kf("forearm.L", f, rot=(-0.15, 0, 0))
            kf("upper_arm.R", f, rot=(-0.25 - env * 0.45, -0.15, 0.15 * math.sin(t)))
            kf("forearm.R", f, rot=(-0.55 - env * 0.35, 0, 0))
        elif action.startswith("listen"):
            kf("chest", f, rot=(0.02 * math.sin(t), 0, 0))
            kf("head", f, rot=(0.06 + 0.04 * math.sin(t * 2), 0, 0.05 * math.sin(t)))
            kf("jaw", f, rot=(0.02, 0, 0))
            kf("upper_arm.L", f, rot=(0, 0.14, 0))
            kf("upper_arm.R", f, rot=(0, -0.14, 0))
            kf("forearm.L", f, rot=(-0.12, 0, 0))
            kf("forearm.R", f, rot=(-0.12, 0, 0))
        elif action == "walk":
            kf("hips", f, loc=(0, 0, abs(math.sin(t)) * 0.025), rot=(0, 0, math.sin(t) * 0.06))
            kf("thigh.L", f, rot=(math.sin(t) * 0.55, 0, 0))
            kf("thigh.R", f, rot=(math.sin(t + math.pi) * 0.55, 0, 0))
            kf("shin.L", f, rot=(max(0, math.sin(t + 0.5)) * 0.55, 0, 0))
            kf("shin.R", f, rot=(max(0, math.sin(t + math.pi + 0.5)) * 0.55, 0, 0))
            kf("upper_arm.L", f, rot=(math.sin(t + math.pi) * 0.4, 0.12, 0))
            kf("upper_arm.R", f, rot=(math.sin(t) * 0.4, -0.12, 0))
            kf("head", f, rot=(0.03 * math.sin(t * 2), 0, 0.03 * math.sin(t)))
        elif action.startswith("cast"):
            kf("chest", f, rot=(-0.04, 0, 0.05 * math.sin(t)))
            kf("head", f, rot=(-0.06 + 0.04 * math.sin(t), 0, 0))
            kf("jaw", f, rot=(env * 0.30, 0, 0))
            kf("upper_arm.R", f, rot=(-1.15 + 0.1 * math.sin(t), -0.2, 0.1))
            kf("forearm.R", f, rot=(-0.55, 0, 0))
            kf("upper_arm.L", f, rot=(-0.35, 0.3, 0))
            kf("forearm.L", f, rot=(-0.4, 0, 0))
        elif action == "combat":
            sw = math.sin(t * 1.6)
            kf("hips", f, rot=(0, 0, 0.12 * sw))
            kf("chest", f, rot=(0.08, 0, 0.25 * sw))
            kf("thigh.L", f, rot=(0.35 + 0.15 * abs(sw), 0, 0))
            kf("thigh.R", f, rot=(-0.25 - 0.15 * abs(sw), 0, 0))
            kf("shin.L", f, rot=(0.25, 0, 0))
            kf("shin.R", f, rot=(0.20, 0, 0))
            kf("upper_arm.R", f, rot=(-1.15 * abs(sw) - 0.2, -0.25, 0.45 * sw))
            kf("forearm.R", f, rot=(-0.7 * abs(sw), 0, 0))
            kf("upper_arm.L", f, rot=(-0.45, 0.35, -0.25 * sw))
            kf("forearm.L", f, rot=(-0.55, 0, 0))
            kf("head", f, rot=(0.05, 0, 0.06 * sw))
            kf("jaw", f, rot=(0.18, 0, 0))
        else:
            kf("chest", f, rot=(0.025 * math.sin(t), 0, 0))
            kf("head", f, rot=(0.03 * math.sin(t), 0, 0.03 * math.sin(t * 0.5)))
            kf("upper_arm.L", f, rot=(0, 0.1, 0))
            kf("upper_arm.R", f, rot=(0, -0.1, 0))

        # Facial acting: smile / angry / surprised + mouth from audio envelope
        if mouth:
            mouth.scale.z = 0.55 + env * 1.65
            mouth.keyframe_insert("scale", frame=f)
        smile_lift = 0.005 if expr == "smile" else (-0.002 if expr == "angry" else 0.0)
        if mc_l:
            mc_l.location = mcl_base + Vector((0.002 if expr == "smile" else 0, 0, smile_lift))
            mc_l.keyframe_insert("location", frame=f)
        if mc_r:
            mc_r.location = mcr_base + Vector((-0.002 if expr == "smile" else 0, 0, smile_lift))
            mc_r.keyframe_insert("location", frame=f)
        brow_dz = 0.010 if expr == "surprised" else (0.004 if expr == "smile" else (-0.005 if expr == "angry" else 0.0))
        brow_ang = -0.20 if expr == "angry" else (0.12 if expr in ("surprised","smile") else 0.0)
        if brow_l:
            brow_l.location = bl_base + Vector((0, 0, brow_dz))
            brow_l.rotation_euler = (0, brow_ang, 0)
            brow_l.keyframe_insert("location", frame=f); brow_l.keyframe_insert("rotation_euler", frame=f)
        if brow_r:
            brow_r.location = br_base + Vector((0, 0, brow_dz))
            brow_r.rotation_euler = (0, -brow_ang, 0)
            brow_r.keyframe_insert("location", frame=f); brow_r.keyframe_insert("rotation_euler", frame=f)

    bpy.ops.object.mode_set(mode="OBJECT")
    import b_lib as L
    L.smooth_keys(arm)
    for o in bpy.data.objects:
        if o is not arm:
            L.smooth_keys(o)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], action, expr)
