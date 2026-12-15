import bpy, math, os, sys
from mathutils import Vector
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def render_scene(CFG):
    bpy.ops.wm.open_mainfile(filepath=CFG["env_blend"])

    for c in CFG.get("chars", []):
        if not os.path.exists(c["blend"]):
            continue
        with bpy.data.libraries.load(c["blend"], link=False) as (df, dt):
            dt.objects = df.objects
            dt.actions = df.actions
        imported_objs = [o for o in (dt.objects or []) if o]
        imported_acts = [a for a in (dt.actions or []) if a]
        for obj in imported_objs:
            bpy.context.collection.objects.link(obj)
        for obj in imported_objs:
            if obj.type == "ARMATURE" and imported_acts:
                if obj.animation_data is None:
                    obj.animation_data_create()
                obj.animation_data.action = imported_acts[0]
            if obj.parent is None:
                obj.location = (obj.location.x + c["loc"][0],
                                obj.location.y + c["loc"][1],
                                obj.location.z + c["loc"][2])
                obj.rotation_euler = c["rot"]
    bpy.context.view_layer.update()

    for p in CFG.get("props", []):
        if not os.path.exists(p["blend"]):
            continue
        with bpy.data.libraries.load(p["blend"], link=False) as (df, dt):
            dt.objects = df.objects
        for obj in dt.objects:
            if obj:
                bpy.context.collection.objects.link(obj)
                if obj.parent is None:
                    obj.location = (obj.location.x + p["loc"][0],
                                    obj.location.y + p["loc"][1],
                                    obj.location.z + p["loc"][2])
    bpy.context.view_layer.update()

    pal = CFG.get("palette", {}) or {}
    acc = pal.get("accent", [0.8, 0.8, 1.0])
    vfx = CFG.get("vfx", "")
    if vfx == "magic_circle":
        m = L.emit_mat("vfx_magic", acc, 5.0)
        L.add_torus("VFX_Ring1", (1.5, -0.8, 0.08), 1.15, 0.022, m)
        L.add_torus("VFX_Ring2", (1.5, -0.8, 0.10), 0.75, 0.016, m)
        L.add_torus("VFX_Ring3", (-1.5, 0.4, 0.08), 0.65, 0.015, m)
    elif vfx == "energy_aura":
        m = L.emit_mat("vfx_aura", acc, 4.0)
        L.add_torus("VFX_AuraRing1", (1.55, 0.15, 1.15), 0.55, 0.018, m, rot=(math.radians(18), 0, 0))
        L.add_torus("VFX_AuraRing2", (1.55, 0.15, 1.45), 0.38, 0.014, m, rot=(math.radians(-25), 0, 0))
        L.add_torus("VFX_AuraRing3", (-1.5, 0.0, 1.25), 0.35, 0.012, m, rot=(math.radians(12), 0, 0))

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    frames = int(CFG.get("frames", 10))
    shot_type = CFG.get("shot_type", "wide")

    if shot_type == "proto":
        cam_d.lens = 55
        L.aim(cam, (-2.7, -2.5, 1.72), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, (-2.55, -2.35, 1.68), (-1.5, 0.0, 1.52))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = 2.6
        cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "anta":
        cam_d.lens = 55
        L.aim(cam, (2.7, -2.5, 1.78), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, (2.55, -2.35, 1.72), (1.5, 0.0, 1.58))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = 2.6
        cam_d.dof.aperture_fstop = 2.4
    elif shot_type == "action":
        cam_d.lens = 28
        L.aim(cam, (-3.4, -4.0, 1.15), (0.0, 0.0, 1.05))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, (3.2, -3.8, 1.30), (0.0, 0.0, 1.10))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    elif shot_type == "medium":
        cam_d.lens = 38
        L.aim(cam, (-2.6, -4.6, 1.75), (0.0, 0.0, 1.25))
        cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
        L.aim(cam, (-2.1, -4.0, 1.72), (0.0, 0.0, 1.28))
        cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
    else:
        cam_d.lens = float(CFG.get("lens", 28))
        move = CFG.get("camera_move", "dolly_in")
        if move == "dolly_in":
            L.aim(cam, (0, -8.4, 2.55), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            L.aim(cam, (0, -5.4, 2.45), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        elif move == "pan_left":
            L.aim(cam, (2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=1); cam.keyframe_insert("rotation_euler", frame=1)
            L.aim(cam, (-2.6, -6.6, 2.5), (0, 0, 1.20))
            cam.keyframe_insert("location", frame=frames); cam.keyframe_insert("rotation_euler", frame=frames)
        else:
            for f, ang in [(1, -0.35), (frames, 0.35)]:
                pos = (math.sin(ang) * 7.2, -math.cos(ang) * 7.2, 2.5)
                L.aim(cam, pos, (0, 0, 1.2))
                cam.keyframe_insert("location", frame=f)
                cam.keyframe_insert("rotation_euler", frame=f)
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = 7.0
        cam_d.dof.aperture_fstop = 4.0

    lmode = CFG.get("lighting", "moonlit")
    key_col = (0.65, 0.80, 1.0) if lmode == "moonlit" else ((1.0, 0.55, 0.25) if lmode == "firelit" else ((1.0, 0.62, 0.45) if lmode == "twilight" else (1.0, 0.94, 0.82)))
    rim_col = (0.35, 0.85, 1.0) if lmode == "moonlit" else (1.0, 0.35, 0.20)
    key_energy = 3.0 if lmode != "sunlit" else 4.0

    kd = bpy.data.lights.new("Key", "SUN")
    kd.energy = key_energy
    kd.color = key_col
    ko = bpy.data.objects.new("Key", kd)
    bpy.context.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(52), 0, math.radians(35 if lmode != "twilight" else -45))

    for idx, (loc, tgt, col, en) in enumerate([
        ((2.2, 2.2, 2.8), (0, 0, 1.3), rim_col, 450.0),
        ((-2.2, 2.0, 2.6), (0, 0, 1.3), tuple(1 - c for c in rim_col), 220.0),
    ]):
        ld = bpy.data.lights.new(f"Rim{idx}", "AREA")
        ld.energy = en
        ld.color = col
        ld.size = 2.0
        lo = bpy.data.objects.new(f"Rim{idx}", ld)
        bpy.context.collection.objects.link(lo)
        L.aim(lo, loc, tgt)

    fd = bpy.data.lights.new("Fill", "AREA")
    fd.energy = 90.0
    fd.color = (0.85, 0.90, 1.0)
    fd.size = 3.0
    fo = bpy.data.objects.new("Fill", fd)
    bpy.context.collection.objects.link(fo)
    L.aim(fo, (0, -4.5, 2.2), (0, 0, 1.2))

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = frames
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(CFG.get("samples", 4))
    sc.cycles.use_denoising = bool(CFG.get("denoise", False))
    sc.render.resolution_x = int(CFG.get("width", 512))
    sc.render.resolution_y = int(CFG.get("height", 288))
    sc.render.resolution_percentage = 100
    sc.render.fps = int(CFG.get("fps", 24))
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(CFG["out_dir"], "frame_")
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
    except Exception:
        pass

    sc.render.use_freestyle = False
    if CFG.get("freestyle", False):
        try:
            vl = bpy.context.view_layer
            if not vl.freestyle_settings.linesets:
                ls = vl.freestyle_settings.linesets.new("InkLine")
            else:
                ls = vl.freestyle_settings.linesets[0]
            if getattr(ls, "linestyle", None) is None:
                ls.linestyle = bpy.data.linestyles.new("InkStyle")
            ls.select_silhouette = True
            ls.select_border = True
            ls.select_crease = True
            ls.linestyle.color = (0.0, 0.0, 0.0)
            ls.linestyle.thickness = 1.45
            sc.render.use_freestyle = True
        except Exception as e:
            print("FREESTYLE_WARN:", e)
            sc.render.use_freestyle = False

    print("RENDER_START", CFG["out_dir"], shot_type, "frames=", frames, "samples=", sc.cycles.samples)
    bpy.ops.render.render(animation=True)
    print("RENDER_DONE", CFG["out_dir"], shot_type)
