import bpy, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _find_bone(arm, keywords, exclude=()):
    for b in arm.pose.bones:
        n = b.name.lower().replace("mixamorig", "")
        if any(k in n for k in keywords) and not any(e in n for e in exclude):
            return b
    return None

def _set_rot(pb, f, rx=0, ry=0, rz=0):
    if not pb:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (rx, ry, rz)
    pb.keyframe_insert("rotation_euler", frame=f)

def _set_loc(pb, f, x=0, y=0, z=0):
    if not pb:
        return
    pb.location = (x, y, z)
    pb.keyframe_insert("location", frame=f)

def _make_action(arm, name, action, frames, role="protagonist"):
    """Build guaranteed smooth full-body animation for real FBX/GLB armatures."""
    if arm.animation_data is None:
        arm.animation_data_create()
    if arm.animation_data.action:
        arm.animation_data.action.use_fake_user = True

    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    arm.animation_data.action = act

    hips = _find_bone(arm, ["hips", "pelvis"])
    spine = _find_bone(arm, ["spine1", "spine", "chest"])
    head = _find_bone(arm, ["head"], exclude=["top"])
    l_arm = _find_bone(arm, ["leftarm", "left_arm", "upperarm_l", "l_upperarm", "shoulder.l"])
    r_arm = _find_bone(arm, ["rightarm", "right_arm", "upperarm_r", "r_upperarm", "shoulder.r"])
    l_fore = _find_bone(arm, ["leftforearm", "left_forearm", "lowerarm_l", "l_forearm"])
    r_fore = _find_bone(arm, ["rightforearm", "right_forearm", "lowerarm_r", "r_forearm"])
    l_thigh = _find_bone(arm, ["leftupleg", "left_thigh", "thigh.l", "l_thigh", "upperleg_l"])
    r_thigh = _find_bone(arm, ["rightupleg", "right_thigh", "thigh.r", "r_thigh", "upperleg_r"])
    l_shin = _find_bone(arm, ["leftleg", "left_shin", "calf.l", "l_shin", "lowerleg_l"])
    r_shin = _find_bone(arm, ["rightleg", "right_shin", "calf.r", "r_shin", "lowerleg_r"])

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    # Ensure the armature is selected & active before switching to POSE mode
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    for f in range(1, frames + 1):
        t = (f - 1) / max(1, frames - 1) * 2.0 * math.pi
        if action in ("walk", "walking", "talk_walk", "run", "running"):
            speed = 1.0 if action in ("run", "running") else 0.72
            amp = 0.75 if action in ("run", "running") else 0.50
            _set_rot(l_thigh, f, rx=math.sin(t) * amp)
            _set_rot(r_thigh, f, rx=math.sin(t + math.pi) * amp)
            _set_rot(l_shin, f, rx=max(0.0, math.sin(t + 0.6)) * (0.65 if speed > 0.8 else 0.45))
            _set_rot(r_shin, f, rx=max(0.0, math.sin(t + math.pi + 0.6)) * (0.65 if speed > 0.8 else 0.45))
            _set_rot(l_arm, f, rx=math.sin(t + math.pi) * 0.45, ry=0.15)
            _set_rot(r_arm, f, rx=math.sin(t) * 0.45, ry=-0.15)
            _set_rot(l_fore, f, rx=-0.25)
            _set_rot(r_fore, f, rx=-0.25)
            _set_rot(spine, f, rx=0.06, rz=math.sin(t) * 0.08)
            _set_loc(hips, f, z=abs(math.sin(t)) * 0.03)
            _set_rot(head, f, rz=math.sin(t) * 0.04)
        elif action in ("talk", "idle", "stand", "listen"):
            _set_rot(spine, f, rx=0.03 * math.sin(t), rz=0.04 * math.sin(t * 0.6))
            _set_rot(head, f, rx=0.04 * math.sin(t * 1.2), rz=0.07 * math.sin(t * 0.8))
            _set_rot(l_arm, f, rx=0.12 * math.sin(t), ry=0.25 + 0.10 * math.sin(t))
            _set_rot(r_arm, f, rx=-0.15 * math.sin(t), ry=-0.25 - 0.10 * math.sin(t))
            _set_rot(l_fore, f, rx=-0.35 + 0.10 * math.sin(t * 1.3))
            _set_rot(r_fore, f, rx=-0.45 - 0.15 * math.sin(t * 1.3))
            _set_rot(l_thigh, f, rx=0.02)
            _set_rot(r_thigh, f, rx=-0.02)
        elif action in ("wave", "greet"):
            _set_rot(r_arm, f, rx=-2.2, rz=-0.35 + 0.25 * math.sin(t * 2.0))
            _set_rot(r_fore, f, rx=-0.35, rz=0.2 * math.sin(t * 2.0))
            _set_rot(l_arm, f, ry=0.15)
            _set_rot(head, f, rz=-0.08)
            _set_rot(spine, f, rx=0.02)
        elif action in ("jump", "leap"):
            jump = math.sin((f - 1) / max(1, frames - 1) * math.pi)
            _set_loc(hips, f, z=jump * 0.45)
            _set_rot(l_thigh, f, rx=0.35 * jump)
            _set_rot(r_thigh, f, rx=0.35 * jump)
            _set_rot(l_shin, f, rx=-0.55 * jump)
            _set_rot(r_shin, f, rx=-0.55 * jump)
            _set_rot(l_arm, f, rx=-0.8 * jump)
            _set_rot(r_arm, f, rx=-0.8 * jump)
        elif action in ("combat", "attack", "cast", "cast_combat"):
            sw = math.sin(t * 1.5)
            _set_rot(spine, f, rx=0.08, rz=0.22 * sw)
            _set_rot(r_arm, f, rx=-1.2 * abs(sw) - 0.2, rz=0.35 * sw, ry=-0.25)
            _set_rot(r_fore, f, rx=-0.8 * abs(sw))
            _set_rot(l_arm, f, rx=-0.4, ry=0.35, rz=-0.2 * sw)
            _set_rot(l_fore, f, rx=-0.55)
            _set_rot(l_thigh, f, rx=0.25 + 0.15 * abs(sw))
            _set_rot(r_thigh, f, rx=-0.20 - 0.15 * abs(sw))
            _set_rot(l_shin, f, rx=0.25)
            _set_rot(r_shin, f, rx=0.20)
            _set_rot(head, f, rz=0.06 * sw)
        else:
            _set_rot(spine, f, rx=0.03 * math.sin(t))
            _set_rot(head, f, rx=0.03 * math.sin(t))
            _set_rot(l_arm, f, ry=0.12)
            _set_rot(r_arm, f, ry=-0.12)

    try:
        bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass
    L.smooth_keys(arm)
    return act

def rig_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        raise RuntimeError(f"No armature in {CFG['char_blend']}")
    # Make sure we're in OBJECT mode with the armature active
    try:
        bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("RIG_READY", CFG["out"], "bones=", len(arm.data.bones))

def animate_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        raise RuntimeError("NO_ARM")
    role = CFG.get("role", "protagonist")
    action = CFG.get("action", "talk")
    frames = int(CFG.get("frames", 24))
    _make_action(arm, f"{role}_{action}_{frames}f", action, frames, role)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], role, action, "frames=", frames)
