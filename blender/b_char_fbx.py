import bpy, math, os, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_lib as L

def _import_char_file(path):
    before = set(bpy.data.objects.keys())
    before_acts = set(bpy.data.actions.keys())
    ext = Path(path).suffix.lower()
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        raise RuntimeError(f"Unsupported char format {ext}")
    objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before]
    acts = [bpy.data.actions[n] for n in bpy.data.actions.keys() if n not in before_acts]
    return objs, acts

def _tint_materials(meshes, tint, strength=0.35):
    seen = set()
    for o in meshes:
        for slot in o.material_slots:
            mat = slot.material
            if not mat or mat.name in seen:
                continue
            seen.add(mat.name)
            if not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            bi = bsdf.inputs.get("Base Color")
            if not bi:
                continue
            if bi.is_linked:
                src = bi.links[0].from_socket
                mix = nt.nodes.new("ShaderNodeMixRGB")
                mix.blend_type = "MIX"
                mix.inputs["Fac"].default_value = strength
                mix.inputs[2].default_value = (tint[0], tint[1], tint[2], 1)
                nt.links.new(src, mix.inputs[1])
                nt.links.new(mix.outputs[0], bi)
            else:
                c = bi.default_value
                bi.default_value = (
                    c[0] * (1 - strength) + tint[0] * strength,
                    c[1] * (1 - strength) + tint[1] * strength,
                    c[2] * (1 - strength) + tint[2] * strength,
                    1,
                )

def _add_accessories(name, role, arm, colors, h):
    """Add grounded stylized armor/cape/weapon parented to existing bones."""
    tint = colors.get("accent", [0.9, 0.7, 0.25]) if role == "protagonist" else colors.get("accent", [0.85, 0.15, 0.15])
    metal = L.toon_mat(name + "_ArmorMat", [0.62, 0.66, 0.74], 0.35)
    cloth = L.toon_mat(name + "_CapeMat", tint, 0.65)
    glow = L.emit_mat(name + "_GlowMat", colors.get("top", [0.5, 0.8, 1.0]), 3.0)
    added = []

    def parent_to_bone(obj, bone_name):
        bone = arm.data.bones.get(bone_name) if arm else None
        if not bone:
            return
        bpy.context.view_layer.update()
        world = obj.matrix_world.copy()
        obj.parent = arm
        obj.parent_type = "BONE"
        obj.parent_bone = bone_name
        obj.matrix_parent_inverse = (arm.matrix_world @ bone.matrix_local).inverted()
        obj.matrix_world = world

    # Cape / coat back
    if arm:
        # find chest/spine bone
        chest = next((b.name for b in arm.data.bones if any(k in b.name.lower() for k in ("chest", "spine", "uppertorso"))), None)
        head = next((b.name for b in arm.data.bones if "head" in b.name.lower()), None)
        hand_r = next((b.name for b in arm.data.bones if "hand" in b.name.lower() and ("r" in b.name.lower()[-12:] or "right" in b.name.lower())), None)
        if not hand_r:
            hand_r = next((b.name for b in arm.data.bones if "hand" in b.name.lower()), None)

        # Cape behind torso
        if chest:
            cape = L.add_cube(name + "_Cape", (0, 0.14 * h, 0.58 * h), (0.34 * h, 0.025 * h, 0.50 * h), cloth, rot=(math.radians(-10), 0, 0))
            parent_to_bone(cape, chest)
            added.append(cape)

        # Chest armor plate
        if chest and role == "antagonist":
            plate = L.add_sphere(name + "_ChestPlate", (0, -0.06 * h, 0.70 * h), 0.15 * h, metal, scale=(1.0, 0.48, 0.82))
            parent_to_bone(plate, chest)
            added.append(plate)

        # Weapon in right hand
        if hand_r:
            if role == "protagonist":
                blade = L.add_cube(name + "_Blade", (0, -0.25 * h, 0.15 * h), (0.015 * h, 0.005 * h, 0.58 * h), metal)
                guard = L.add_cube(name + "_Guard", (0, -0.02 * h, 0.0), (0.09 * h, 0.018 * h, 0.018 * h), cloth)
                parent_to_bone(blade, hand_r)
                parent_to_bone(guard, hand_r)
                added += [blade, guard]
            else:
                shaft = L.add_cyl(name + "_Staff", (0, 0, 0.18 * h), 0.012 * h, 1.15 * h, metal)
                orb = L.add_sphere(name + "_Orb", (0, 0, 0.76 * h), 0.04 * h, glow)
                parent_to_bone(shaft, hand_r)
                parent_to_bone(orb, hand_r)
                added += [shaft, orb]

        # Head circlet / crown
        if head and role == "antagonist":
            crown = L.add_torus(name + "_Crown", (0, 0, 0.06 * h), 0.085 * h, 0.012 * h, metal)
            parent_to_bone(crown, head)
            added.append(crown)
    return added

def build_char(CFG):
    L.reset()
    role = CFG.get("role", "protagonist")
    name = CFG.get("name", "Hero")
    h_target = float(CFG.get("height", 1.78))
    colors = CFG.get("colors", {})
    path = CFG["path"]

    objs, acts = _import_char_file(path)
    for a in acts:
        a.use_fake_user = True
    if not bpy.data.actions and acts:
        pass
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if not meshes:
        raise RuntimeError(f"No meshes imported from {path}")

    # Normalize height & ground feet at z=0
    bpy.context.view_layer.update()
    mins, maxs, cur_h = L.compute_bbox(meshes)
    if cur_h < 0.05:
        raise RuntimeError(f"degenerate height {cur_h} from {path}")
    sf = h_target / cur_h
    roots = [o for o in bpy.data.objects if o.parent is None]
    for r in roots:
        r.scale = (r.scale.x * sf, r.scale.y * sf, r.scale.z * sf)
    bpy.context.view_layer.update()
    mins, maxs, _ = L.compute_bbox(meshes)
    cx = (mins.x + maxs.x) / 2.0
    cy = (mins.y + maxs.y) / 2.0
    dz = -mins.z
    # Center x/y at origin and ground feet at z=0 so downstream placement is predictable
    for r in roots:
        r.location.x -= cx
        r.location.y -= cy
        r.location.z += dz
    bpy.context.view_layer.update()

    # Diagnostic bbox after centering
    _mins2, _maxs2, _h2 = L.compute_bbox(meshes)
    if _mins2:
        print(f"CHAR_BBOX {role}: x=[{_mins2.x:.2f},{_maxs2.x:.2f}] "
              f"y=[{_mins2.y:.2f},{_maxs2.y:.2f}] z=[{_mins2.z:.2f},{_maxs2.z:.2f}] h={_h2:.2f}")

    # Tint to role palette
    tint = colors.get("top", [0.25, 0.4, 0.75]) if role == "protagonist" else colors.get("accent", [0.7, 0.12, 0.12])
    _tint_materials(meshes, tint, 0.30)

    # Add accessories/weapon
    _add_accessories(name, role, arm, colors, h_target)

    # Tag actor hierarchy
    for r in roots:
        r["actor_role"] = role

    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("CHAR_SAVED", CFG["out"], role, name,
          "bones=", len(arm.data.bones) if arm else 0,
          "actions=", len(bpy.data.actions), [a.name for a in bpy.data.actions][:6])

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
    bpy.ops.wm.save_as_mainfile(filepath=CFG["out"])
    print("PROP_SAVED", CFG["out"])
