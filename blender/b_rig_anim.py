import bpy, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

PATTERNS = {
    "talk":   ["emote_talk", "talk", "emote_yes", "emote_cheer", "yes", "thumbsup", "idle"],
    "idle":   ["idle", "stand", "tpose"],
    "walk":   ["walking", "walk"],
    "run":    ["running", "run", "jog"],
    "jump":   ["jump_full", "jump", "vault", "leap"],
    "wave":   ["emote_wave", "wave", "cheer", "dance", "thumbsup"],
    "combat": ["1h_melee_attack", "2h_melee_attack", "attack", "chop", "slice", "stab", "punch", "swing", "melee"],
    "cast":   ["spellcast", "cast", "throw", "shoot", "raise", "interact", "punch"],
}

def _resolve_action(want, arm):
    names = [a.name for a in bpy.data.actions]
    bones = set(arm.pose.bones.keys()) if arm else set()

    def has_matching_bones(a):
        try:
            for fc in a.fcurves[:5]:
                if "pose.bones[" in fc.data_path:
                    b = fc.data_path.split('pose.bones["')[1].split('"]')[0]
                    if b in bones:
                        return True
            return False
        except Exception:
            return False

    # First pass: match pattern AND matching bones (best)
    for pat in PATTERNS.get(want, ["idle"]):
        for a in bpy.data.actions:
            if pat in a.name.lower() and has_matching_bones(a):
                return a
    # Second pass: match pattern only
    for pat in PATTERNS.get(want, ["idle"]):
        for a in bpy.data.actions:
            if pat in a.name.lower():
                return a
    # Fallback: any action with matching bones
    for a in bpy.data.actions:
        if has_matching_bones(a):
            return a
    if bpy.data.actions:
        return bpy.data.actions[0]
    return None

def _remap_to_frames(action, frames):
    try:
        a0, a1 = action.frame_range
    except Exception:
        return
    if a1 <= a0: return
    span = a1 - a0
    tspan = max(1, frames - 1)
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            t = (kp.co.x - a0) / span
            kp.co.x = 1 + t * tspan
            kp.handle_left.x = 1 + ((kp.handle_left.x - a0) / span) * tspan
            kp.handle_right.x = 1 + ((kp.handle_right.x - a0) / span) * tspan
        fc.update()

def rig_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        raise RuntimeError(f"No armature found in {CFG['char_blend']}")
    for a in bpy.data.actions:
        a.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("RIG_VERIFIED", CFG["out"], "bones=", len(arm.data.bones),
          "actions=", len(bpy.data.actions), [a.name for a in bpy.data.actions][:8])

def animate_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        raise RuntimeError("NO_ARM")
    want = CFG.get("action", "talk")
    role = CFG.get("role", "char")
    frames = int(CFG.get("frames", 12))

    action = _resolve_action(want, arm)
    if action is None:
        # create a minimal idle so pipeline never sees empty animation
        if arm.animation_data is None: arm.animation_data_create()
        action = bpy.data.actions.new("Fallback_Idle")
        action.use_fake_user = True
        for f in range(1, frames + 1):
            t = (f - 1) / max(1, frames - 1) * 2 * math.pi
            for bname in ("Spine", "Chest", "Head", "Hips"):
                pb = arm.pose.bones.get(bname)
                if pb:
                    pb.rotation_mode = "XYZ"
                    pb.rotation_euler = (math.sin(t) * 0.04, 0, math.sin(t*0.7) * 0.03)
                    pb.keyframe_insert("rotation_euler", frame=f)
        print("ANIM_FALLBACK", CFG["out"])
        bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
        return

    new_action = action.copy()
    new_action.name = f"{role}_{want}_{frames}f"
    new_action.use_fake_user = True
    _remap_to_frames(new_action, frames)

    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = new_action
    # Do NOT switch rotation_mode — glTF actions usually key rotation_quaternion
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], "new:", new_action.name, "from:", action.name)
