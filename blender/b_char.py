import bpy, math, os, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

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

def _import_glb(path):
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o.name not in before]

def build_char(CFG):
    L.reset()
    role = CFG.get("role", "protagonist")
    name = CFG.get("name", "Hero")
    h_target = float(CFG.get("height", 1.75))
    colors = CFG.get("colors", {})
    glb = CFG.get("glb")
    anim_glb = CFG.get("animations_glb")

    imported = _import_glb(glb)
    # If no actions came with the character, try importing a separate animations file
    if not bpy.data.actions and anim_glb and os.path.exists(anim_glb):
        before_objs = set(bpy.data.objects.keys())
        bpy.ops.import_scene.gltf(filepath=anim_glb)
        # keep the new actions, delete the new armature/meshes
        for o in list(bpy.data.objects):
            if o.name not in before_objs:
                bpy.data.objects.remove(o, do_unlink=True)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not meshes:
        raise RuntimeError(f"No meshes imported from {glb}")

    # Normalize scale to target height
    mins, maxs, cur_h = L.compute_bbox(meshes)
    if cur_h <= 0.001:
        raise RuntimeError(f"zero-height character from {glb}")
    sf = h_target / cur_h
    roots = [o for o in bpy.data.objects if o.parent is None]
    for r in roots:
        r.scale = (r.scale.x * sf, r.scale.y * sf, r.scale.z * sf)
    bpy.context.view_layer.update()

    # Translate so feet sit on z=0
    mins, maxs, _ = L.compute_bbox(meshes)
    dz = -mins.z
    for r in roots:
        r.location.z += dz
    bpy.context.view_layer.update()

    # Tint materials to match story palette
    tint = (colors.get("top", [0.7, 0.8, 1.0]))
    accent = colors.get("accent", [1.0, 0.8, 0.3])
    for mat in bpy.data.materials:
        if mat.name.startswith(("ground","stone","leaf","blossom","torii","mountain","sky","glow","part","moon","stage","water","wood")):
            continue
        try:
            _tint_mat(mat, tint, strength=0.35 if role == "protagonist" else 0.0)
            if role == "antagonist":
                _tint_mat(mat, accent, strength=0.45)
        except Exception:
            pass

    # Tag the whole actor hierarchy with role for camera occlusion logic
    L.tag_actor(roots, role)

    # Persist the action as fake-user so it survives save/load
    for a in list(bpy.data.actions):
        a.use_fake_user = True

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"], role, name, "actions:", [a.name for a in bpy.data.actions][:6])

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
