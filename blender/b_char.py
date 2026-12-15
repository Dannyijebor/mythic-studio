import bpy, math, os, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _import_glb_objects(path):
    before = set(bpy.data.objects.keys())
    before_acts = set(bpy.data.actions.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    new_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
    new_acts = [bpy.data.actions[n] for n in bpy.data.actions.keys() if n not in before_acts]
    return new_objs, new_acts

def _tint_mat(mat, tint, strength=0.45):
    if not mat.use_nodes: return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf: return
    bi = bsdf.inputs.get("Base Color")
    if not bi: return
    if bi.is_linked:
        src = bi.links[0].from_socket
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = strength
        mix.inputs[2].default_value = (tint[0], tint[1], tint[2], 1)
        nt.links.new(src, mix.inputs[1])
        nt.links.new(mix.outputs[0], bi)
    else:
        c = bi.default_value
        bi.default_value = (c[0]*(1-strength)+tint[0]*strength,
                            c[1]*(1-strength)+tint[1]*strength,
                            c[2]*(1-strength)+tint[2]*strength, 1)

def _make_fallback_action(arm):
    if arm is None: return
    if arm.animation_data is None: arm.animation_data_create()
    act = bpy.data.actions.new("Fallback_Idle")
    act.use_fake_user = True
    for f in range(1, 13):
        t = (f - 1) / 11.0 * 2 * math.pi
        for bname in ("Spine", "Chest", "Head", "Hips"):
            pb = arm.pose.bones.get(bname)
            if pb:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (math.sin(t) * 0.04, 0, math.sin(t*0.7) * 0.03)
                pb.keyframe_insert("rotation_euler", frame=f)
    arm.animation_data.action = act

def build_char(CFG):
    L.reset()
    role = CFG.get("role", "protagonist")
    name = CFG.get("name", "Hero")
    h_target = float(CFG.get("height", 1.75))
    colors = CFG.get("colors", {})
    glb = CFG["glb"]
    anim_files = CFG.get("animations_glb") or []
    if isinstance(anim_files, str):
        anim_files = [anim_files]

    # 1) Import character GLB (armature + mesh)
    _import_glb_objects(glb)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes in {glb}")

    # 2) Import all animation GLBs, keep actions, remove extra objects
    for af in anim_files:
        if not af or not os.path.exists(af):
            continue
        new_objs, new_acts = _import_glb_objects(af)
        for a in new_acts:
            a.use_fake_user = True
        # Remove only armature/mesh objects brought in by the animation GLB,
        # keep all actions.
        for o in list(new_objs):
            if o.name in bpy.data.objects:
                bpy.data.objects.remove(o, do_unlink=True)

    # 3) Normalize scale and ground feet
    bpy.context.view_layer.update()
    mins, maxs, cur_h = L.compute_bbox(meshes)
    if cur_h <= 0.001:
        raise RuntimeError(f"zero-height character from {glb}")
    sf = h_target / cur_h
    roots = [o for o in bpy.data.objects if o.parent is None]
    for r in roots:
        r.scale = (r.scale.x * sf, r.scale.y * sf, r.scale.z * sf)
    bpy.context.view_layer.update()
    mins, maxs, _ = L.compute_bbox(meshes)
    dz = -mins.z
    for r in roots:
        r.location.z += dz
    bpy.context.view_layer.update()

    # 4) Tint materials toward story palette
    tint = colors.get("top", [0.7, 0.8, 1.0])
    accent = colors.get("accent", [1.0, 0.8, 0.3])
    for mat in bpy.data.materials:
        if mat.name.startswith(("ground","stone","leaf","blossom","torii","mountain","sky","glow","part","moon","stage","water","wood","fog")):
            continue
        try:
            if role == "protagonist":
                _tint_mat(mat, tint, 0.32)
            elif role == "antagonist":
                _tint_mat(mat, accent, 0.42)
        except Exception:
            pass

    # 5) Tag actor hierarchy
    L.tag_actor(roots, role)

    # 6) Ensure at least one action exists
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    for a in list(bpy.data.actions):
        a.use_fake_user = True
    if not bpy.data.actions and arm:
        _make_fallback_action(arm)
    elif arm and arm.animation_data and arm.animation_data.action is None and bpy.data.actions:
        arm.animation_data.action = bpy.data.actions[0]

    print("CHAR_SAVED", CFG["out"], role, name,
          "actions:", len(bpy.data.actions), [a.name for a in bpy.data.actions][:6])
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])

def build_prop(CFG):
    L.reset()
    kind = CFG.get("kind", "lantern")
    wood = L.toon_mat("wood", [0.35, 0.22, 0.12], 0.5)
    metal = L.toon_mat("metal", [0.68, 0.72, 0.80], 0.35)
    glow = L.emit_mat("glow", [1.0, 0.82, 0.45], 4.0)
    if kind == "sword":
        L.add_cube("Blade", (0, 0, 0.55), (0.04, 0.01, 0.55), metal)
        L.add_cube("Guard", (0, 0, 0.27), (0.16, 0.025, 0.025), metal)
        L.add_cyl("Grip", (0, 0, 0.14), 0.015, 0.16, wood)
    elif kind == "staff":
        L.add_cyl("Shaft", (0, 0, 0.85), 0.018, 1.7, wood)
        L.add_sphere("Orb", (0, 0, 1.75), 0.07, glow)
    else:
        L.add_cyl("Base", (0, 0, 0.04), 0.09, 0.04, metal)
        L.add_cyl("Frame", (0, 0, 0.18), 0.06, 0.24, metal, verts=8)
        L.add_sphere("Light", (0, 0, 0.18), 0.05, glow)
        L.add_torus("Handle", (0, 0, 0.34), 0.07, 0.008, metal)
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])
