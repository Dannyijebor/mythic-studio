import bpy, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

PATTERNS = {
    "talk":   ["talk", "idle", "stand", "breathe"],
    "idle":   ["idle", "stand", "breathe"],
    "walk":   ["walk", "walking"],
    "run":    ["run", "running", "jog"],
    "jump":   ["jump", "leap", "vault"],
    "wave":   ["wave", "greet", "hello", "thumbsup"],
    "combat": ["attack", "chop", "slice", "punch", "melee", "swing", "strike", "throw"],
    "cast":   ["cast", "throw", "spell", "magic", "attack"],
}

def _resolve_action(want):
    names = [a.name for a in bpy.data.actions]
    for pat in PATTERNS.get(want, ["idle"]):
        for nm in names:
            if pat in nm.lower():
                return bpy.data.actions[nm]
    if names:
        return bpy.data.actions[names[0]]
    return None

def _remap_to_frames(action, frames):
    try:
        a0, a1 = action.frame_range
    except Exception:
        return
    if a1 <= a0: return
    span = a1 - a0
    tspan = frames - 1
    if tspan <= 0: return
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            t = (kp.co.x - a0) / span
            kp.co.x = 1 + t * tspan
            kp.handle_left.x = 1 + ((kp.handle_left.x - a0) / span) * tspan
            kp.handle_right.x = 1 + ((kp.handle_right.x - a0) / span) * tspan
        fc.update()

def rig_char(CFG):
    # No procedural rigging - just verify the imported armature has bones.
    bpy.ops.wm.open_mainfile(filepath=CFG["char_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        raise RuntimeError(f"No armature found in {CFG['char_blend']}")
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("RIG_VERIFIED", CFG["out"], "bones=", len(arm.data.bones),
          "actions=", [a.name for a in bpy.data.actions][:6])

def animate_char(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["rig_blend"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not arm:
        print("NO_ARM"); return
    want = CFG.get("action", "talk")
    frames = int(CFG.get("frames", 12))
    action = _resolve_action(want)
    if action is None:
        print("NO_ACTIONS"); return

    # Duplicate so remapping doesn't mutate the base action
    new_action = action.copy()
    new_action.name = f"{CFG.get('role', 'char')}_{CFG.get('action', 'idle')}_{CFG.get('frames', 12)}f"
    new_action.use_fake_user = True
    _remap_to_frames(new_action, frames)

    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = new_action

    # Scene range
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames

    # Subtle head hover for talking beats if no dedicated talk clip
    if want == "talk" and "talk" not in action.name.lower():
        head_bones = [b for b in arm.pose.bones if "head" in b.name.lower()]
        for pb in head_bones:
            pb.rotation_mode = "XYZ"
            for f in range(1, frames + 1):
                t = f / max(1, frames) * 2 * math.pi
                pb.rotation_euler.x += math.sin(t) * 0.03
                pb.rotation_euler.z += math.sin(t * 0.7) * 0.02
                pb.keyframe_insert("rotation_euler", frame=f)

    # Ensure all bones use quaternion-friendly Euler
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("ANIM_SAVED", CFG["out"], "action:", new_action.name, "from:", action.name)
