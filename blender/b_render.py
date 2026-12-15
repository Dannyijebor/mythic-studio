import bpy, math, os, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _clear_occluders(cam_pos, target, max_dist):
    """Engine 35: return True if line of sight is clear (uses ray_cast)."""
    origin = Vector(cam_pos)
    direction = (Vector(target) - origin)
    dist = direction.length
    if dist < 0.2:
        return True
    direction.normalize()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hit, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(depsgraph, origin, direction, distance=dist - 0.35)
    if not hit:
        return True
    # Ignore ground/stage/particles/vfx
    if obj and any(k in obj.name for k in ("Ground", "ActingStage", "StageTrim", "VFX_", "Part")):
        return True
    return False

def _safe_cam_pos(start_pos, end_pos, target):
    """Pull camera closer/lift until line of sight to target is clear."""
    s = Vector(start_pos); e = Vector(end_pos); t = Vector(target)
    for attempt in range(4):
        factor = 1.0 - attempt * 0.18
        sp = t + (s - t) * factor
        ep = t + (e - t) * factor
        if _clear_occluders(sp, t, (sp - t).length) and _clear_occluders(ep, t, (ep - t).length):
            return tuple(sp), tuple(ep)
        # Try lifting camera slightly
        sp2 = sp + Vector((0, 0, 0.35 + attempt * 0.15))
        ep2 = ep + Vector((0, 0, 0.35 + attempt * 0.15))
        if _clear_occluders(sp2, t, (sp2 - t).length) and _clear_occluders(ep2, t, (ep2 - t).length):
            return tuple(sp2), tuple(ep2)
    return (0.0, -4.2, 1.85), (0.0, -4.0, 1.82)

def render_scene(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])

    # Load characters with actions + bone-parented parts
    for c in CFG.get("chars", []):
        if not os.path.exists(c["blend"]): continue
        with bpy.data.libraries.load(c["blend"], link=False) as (df, dt):
            dt.objects = df.objects; dt.actions = df.actions
        imported_objs = [o for o in (dt.objects or []) if o]
        imported_acts = [a for a in (dt.actions or []) if a]
        for obj in imported_objs: bpy.context.collection.objects.link(obj)
        roots = []
        for obj in imported_objs:
            if obj.type == "ARMATURE" and imported_acts:
                if obj.animation_data is None: obj.animation_data_create()
                obj.animation_data.action = imported_acts[0]
                roots.append(obj)
            if obj.parent is None and "SkeletonMeta" not in obj.name:
                roots.append(obj)
        for obj in roots:
            # Move whole character hierarchy by delta
            obj.location = (obj.location.x + c["loc"][0],
                            obj.location.y + c["loc"][1],
                            obj.location.z + c["loc"][2])
            obj.rotation_euler = c["rot"]
    bpy.context.view_layer.update()

    # Subtle VFX (never opaque blobs in center)
    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.8, 0.8, 1.0])
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = L.emit_mat("vfx_magic", acc, 3.0)
        L.add_torus("VFX_RingFloor1", (0, 0, 0.04), 1.65, 0.012, m, major_seg=36, minor_seg=6)
        L.add_torus("VFX_RingFloor2", (0, 0, 0.05), 1.25, 0.009, m, major_seg=36, minor_seg=6)
        L.add_torus("VFX_RingHand", (1.12, -0.08, 1.12), 0.28, 0.008, m, rot=(math.radians(20),0,0), major_seg=24, minor_seg=6)
    elif vfx == "energy_aura":
        m = L.emit_mat("vfx_aura", acc, 2.6)
        L.add_torus("VFX_Aura1", (1.12, -0.05, 1.08), 0.32, 0.007, m, rot=(math.radians(18),0,0), major_seg=24, minor_seg=6)
        L.add_torus("VFX_Aura2", (-1.05, -0.05, 1.08), 0.26, 0.006, m, rot=(math.radians(-18),0,0), major_seg=24, minor_seg=6)

    # Camera + occlusion-safe framing
    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    frames = int(CFG.get("frames", 8))
    shot_type = CFG.get("shot_type", "wide")

    proto = Vector((-1.05, 0.0, 1.52))
    anta = Vector((1.05, 0.0, 1.56))
    mid = Vector((0.0, 0.0, 1.15))

    if shot_type == "proto":
        cam_d.lens = 55
        target = proto
        sp, ep = _safe_cam_pos((-2.15, -2.15, 1.58), (-2.05, -1.98, 1.56), target)
        L.aim(cam, sp, target); cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, ep, target); cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (Vector(sp) - target).length; cam_d.dof.aperture_fstop = 2.8
    elif shot_type == "anta":
        cam_d.lens = 55
        target = anta
        sp, ep = _safe_cam_pos((2.15, -2.15, 1.62), (2.05, -1.98, 1.60), target)
        L.aim(cam, sp, target); cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, ep, target); cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (Vector(sp) - target).length; cam_d.dof.aperture_fstop = 2.8
    elif shot_type == "action":
        cam_d.lens = 30
        target = Vector((0.0, 0.0, 1.10))
        sp, ep = _safe_cam_pos((-2.2, -4.2, 1.55), (1.8, -4.0, 1.50), target)
        L.aim(cam, sp, target); cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, ep, target); cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    else:  # wide two-shot
        cam_d.lens = 32
        target = mid
        sp, ep = _safe_cam_pos((-0.25, -5.4, 1.92), (0.25, -4.9, 1.88), target)
        L.aim(cam, sp, target); cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, ep, target); cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (Vector(sp) - target).length; cam_d.dof.aperture_fstop = 4.0
    L.smooth_keys(cam)

    # Balanced 3-point + HDRI lighting
    lmode = CFG.get("lighting", "moonlit")
    key_col = (0.85, 0.90, 1.0) if lmode == "moonlit" else ((1.0, 0.75, 0.55) if lmode == "firelit" else ((1.0, 0.80, 0.68) if lmode == "twilight" else (1.0, 0.96, 0.88)))
    key_d = bpy.data.lights.new("Key", "SUN"); key_d.energy = 2.6; key_d.color = key_col; key_d.angle = math.radians(12)
    key_o = bpy.data.objects.new("Key", key_d); bpy.context.collection.objects.link(key_o)
    key_o.rotation_euler = (math.radians(48), 0, math.radians(28))

    fd = bpy.data.lights.new("Fill", "AREA"); fd.energy = 260.0; fd.color = (0.85, 0.92, 1.0); fd.size = 4.0
    fo = bpy.data.objects.new("Fill", fd); bpy.context.collection.objects.link(fo)
    L.aim(fo, (-2.5, -3.5, 2.4), (0, 0, 1.2))

    rd = bpy.data.lights.new("Rim", "AREA"); rd.energy = 320.0; rd.color = (0.55, 0.82, 1.0) if lmode == "moonlit" else (1.0, 0.6, 0.35); rd.size = 2.5
    ro = bpy.data.objects.new("Rim", rd); bpy.context.collection.objects.link(ro)
    L.aim(ro, (1.8, 2.5, 2.8), (0, 0, 1.3))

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
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x = int(CFG.get("width", 640))
    sc.render.resolution_y = int(CFG.get("height", 360))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
        sc.view_settings.gamma = 1.0
    except Exception:
        pass

    # Clean anime Freestyle ink outline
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
            ls.linestyle.thickness = 1.15
            sc.render.use_freestyle = True
        except Exception as e:
            print("FREESTYLE_WARN:", e)
            sc.render.use_freestyle = False

    print("RENDER_START", CFG["out_dir"], shot_type, "frames=", frames, "samples=", sc.cycles.samples)
    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"], shot_type)
