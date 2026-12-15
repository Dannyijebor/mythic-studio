import bpy, math, os, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _import_actor(blend_path, role, loc, rot_z):
    if not os.path.exists(blend_path): return None, []
    before_objs = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(blend_path, link=False) as (df, dt):
        dt.objects = df.objects
        dt.actions = df.actions
    imported_objs = []
    for obj in bpy.data.objects:
        if obj.name not in before_objs:
            imported_objs.append(obj)
    # Reassign the newest action to the armature
    arm = next((o for o in imported_objs if o.type == "ARMATURE"), None)
    if arm:
        new_actions = [a for a in bpy.data.actions if a.name not in []]  # all actions present
        # prefer action with our prefix or the last-loaded
        prefix = role.lower() + "_"
        our_actions = [a for a in bpy.data.actions if a.name.lower().startswith(prefix)]
        if not our_actions:
            our_actions = [a for a in bpy.data.actions if role in a.name.lower()]
        chosen = our_actions[-1] if our_actions else (bpy.data.actions[-1] if bpy.data.actions else None)
        if chosen:
            if arm.animation_data is None:
                arm.animation_data_create()
            arm.animation_data.action = chosen
    # Move the actor hierarchy (roots only) to the blocking position
    roots = [o for o in imported_objs if o.parent is None]
    for r in roots:
        r.location = (r.location.x + loc[0], r.location.y + loc[1], r.location.z + loc[2])
        r.rotation_euler.x = r.rotation_euler.x
        r.rotation_euler.y = r.rotation_euler.y
        r.rotation_euler.z = r.rotation_euler.z + rot_z
        r["actor_role"] = role
    bpy.context.view_layer.update()
    return arm, imported_objs

def _actor_head(objs):
    """Find the head bone world position, or fallback to top of bbox."""
    arm = next((o for o in objs if o.type == "ARMATURE"), None)
    if arm:
        for bname in arm.pose.bones.keys():
            if "head" in bname.lower() and "top" not in bname.lower():
                pb = arm.pose.bones[bname]
                return arm.matrix_world @ pb.head
    mins, maxs, h = L.compute_bbox(objs)
    if mins is None:
        return Vector((0, 0, 1.5))
    return Vector(((mins.x+maxs.x)/2, (mins.y+maxs.y)/2, maxs.z - h * 0.08))

def _actor_center(objs):
    mins, maxs, h = L.compute_bbox(objs)
    if mins is None:
        return Vector((0, 0, 1.0)), 1.75
    return Vector(((mins.x+maxs.x)/2, (mins.y+maxs.y)/2, (mins.z+maxs.z)/2)), h

def _compute_camera_for_shot(shot_type, proto_objs, anta_objs):
    p_head = _actor_head(proto_objs)
    a_head = _actor_head(anta_objs)
    p_center, p_h = _actor_center(proto_objs)
    a_center, a_h = _actor_center(anta_objs)

    if shot_type == "proto":
        # Close-up 3/4 of protagonist head: camera at front-right, ~2.2m away, 55mm
        target = p_head + Vector((0, 0, 0.02))
        sp = target + Vector((+1.55, -1.75, 0.12))
        ep = target + Vector((+1.35, -1.55, 0.08))
        return sp, ep, target, 55
    if shot_type == "anta":
        target = a_head + Vector((0, 0, 0.02))
        sp = target + Vector((-1.55, -1.75, 0.12))
        ep = target + Vector((-1.35, -1.55, 0.08))
        return sp, ep, target, 55
    if shot_type == "action":
        target = Vector(((p_center.x+a_center.x)/2, (p_center.y+a_center.y)/2, max(p_h, a_h) * 0.55))
        sp = Vector((-2.8, -4.8, 1.35))
        ep = Vector((2.4, -4.5, 1.30))
        return sp, ep, target, 28
    if shot_type == "medium":
        target = p_head + Vector((0, 0, -0.10))
        sp = target + Vector((+2.25, -2.55, 0.18))
        ep = target + Vector((+2.05, -2.35, 0.14))
        return sp, ep, target, 40
    # wide two-shot: frame both actors full body
    target = Vector(((p_center.x+a_center.x)/2, (p_center.y+a_center.y)/2, 1.0))
    sp = Vector((-0.35, -6.4, 1.95))
    ep = Vector((0.30, -5.9, 1.90))
    return sp, ep, target, 32

def _pull_in_if_blocked(sp, ep, target, ignore_role):
    sp = Vector(sp); ep = Vector(ep); target = Vector(target)
    for _ in range(4):
        if not L.is_occluded(sp, target, ignore_roles={ignore_role}):
            break
        sp = target + (sp - target) * 0.78
    for _ in range(4):
        if not L.is_occluded(ep, target, ignore_roles={ignore_role}):
            break
        ep = target + (ep - target) * 0.78
    return sp, ep

def render_scene(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])

    chars = CFG.get("chars", [])
    proto_objs, anta_objs = [], []
    proto_blend = next((c for c in chars if c.get("role") == "protagonist"), None)
    anta_blend = next((c for c in chars if c.get("role") == "antagonist"), None)
    if proto_blend:
        _, proto_objs = _import_actor(proto_blend["blend"], "protagonist", proto_blend["loc"], proto_blend["rot"][2])
    if anta_blend:
        _, anta_objs = _import_actor(anta_blend["blend"], "antagonist", anta_blend["loc"], anta_blend["rot"][2])

    # Subtle VFX (thin rings, never opaque center)
    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.8, 0.8, 1.0])
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = L.emit_mat("vfx_magic", acc, 3.5)
        L.add_torus("VFX_FloorRing1", (0, 0, 0.05), 1.85, 0.012, m, major_seg=40, minor_seg=6)
        L.add_torus("VFX_FloorRing2", (0, 0, 0.06), 1.40, 0.010, m, major_seg=40, minor_seg=6)
    elif vfx == "energy_aura":
        m = L.emit_mat("vfx_aura", acc, 2.8)
        L.add_torus("VFX_AuraA", (0, 0, 0.08), 2.15, 0.008, m, major_seg=36, minor_seg=6)
        L.add_torus("VFX_AuraB", (0, 0, 0.10), 1.85, 0.006, m, major_seg=36, minor_seg=6)

    # Compute camera framing based on shot type + actor bounding boxes
    shot_type = CFG.get("shot_type", "wide")
    sp, ep, target, lens = _compute_camera_for_shot(
        shot_type,
        proto_objs or [bpy.data.objects[0]],  # fallback so compute doesn't crash
        anta_objs or [bpy.data.objects[0]],
    )
    ignore_role = "protagonist" if shot_type == "proto" else ("antagonist" if shot_type == "anta" else None)
    if ignore_role:
        sp, ep = _pull_in_if_blocked(sp, ep, target, ignore_role)

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam_d.lens = lens
    frames = int(CFG.get("frames", 12))
    L.aim(cam, sp, target); cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
    L.aim(cam, ep, target); cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    L.smooth_keys(cam)

    # Depth of field: focus on target distance
    if shot_type in ("proto", "anta", "medium", "wide"):
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = (Vector(sp) - Vector(target)).length
        cam_d.dof.aperture_fstop = 2.4 if shot_type in ("proto", "anta") else 4.0

    # Three-point lighting tuned to story mood
    lmode = CFG.get("lighting", "moonlit")
    key_col = (0.85, 0.90, 1.0) if lmode == "moonlit" else ((1.0, 0.75, 0.55) if lmode == "firelit" else ((1.0, 0.82, 0.70) if lmode == "twilight" else (1.0, 0.96, 0.88)))
    key_d = bpy.data.lights.new("Key", "SUN")
    key_d.energy = 2.8
    key_d.color = key_col
    key_d.angle = math.radians(8)
    key_o = bpy.data.objects.new("Key", key_d)
    bpy.context.collection.objects.link(key_o)
    key_o.rotation_euler = (math.radians(46), 0, math.radians(30))

    fill_d = bpy.data.lights.new("Fill", "AREA")
    fill_d.energy = 280.0
    fill_d.color = (0.85, 0.92, 1.0)
    fill_d.size = 4.0
    fill_o = bpy.data.objects.new("Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    L.aim(fill_o, (-2.5, -3.5, 2.4), (0, 0, 1.2))

    rim_d = bpy.data.lights.new("Rim", "AREA")
    rim_d.energy = 360.0
    rim_d.color = (0.55, 0.82, 1.0) if lmode == "moonlit" else (1.0, 0.6, 0.35)
    rim_d.size = 2.5
    rim_o = bpy.data.objects.new("Rim", rim_d)
    bpy.context.collection.objects.link(rim_o)
    L.aim(rim_o, (1.8, 2.5, 2.8), (0, 0, 1.3))

    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 16))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.denoising_prefilter = "FAST"
    except Exception as e:
        print("DENOISE_WARN", e)
    sc.cycles.use_animated_seed = False
    sc.cycles.max_bounces = 4
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    except Exception:
        pass

    # Freestyle ink outline
    sc.render.use_freestyle = False
    if CFG.get("freestyle", True):
        try:
            vl = bpy.context.view_layer
            if not vl.freestyle_settings.linesets:
                ls = vl.freestyle_settings.linesets.new("InkLine")
            else:
                ls = vl.freestyle_settings.linesets[0]
            if getattr(ls, "linestyle", None) is None:
                ls.linestyle = bpy.data.linestyles.new("InkStyle")
            ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
            ls.linestyle.color = (0.0, 0.0, 0.0)
            ls.linestyle.thickness = 1.0
            sc.render.use_freestyle = True
            try: bpy.context.view_layer.use_freestyle = True
            except Exception: pass
        except Exception as e:
            print("FREESTYLE_WARN:", e)

    print("RENDER_START", CFG["out_dir"], shot_type, "lens=", lens, "cam_dist=",
          round((Vector(sp) - Vector(target)).length, 2))
    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"], shot_type)
