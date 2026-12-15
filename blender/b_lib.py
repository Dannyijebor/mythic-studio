import bpy, os, math
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def toon_mat(name, rgb, shade=0.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    try: bsdf.inputs["Specular IOR Level"].default_value = 0.10
    except: pass
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs[1].default_value = (rgb[0]*shade, rgb[1]*shade, rgb[2]*shade, 1)
    mix.inputs[2].default_value = (min(1, rgb[0]*1.15), min(1, rgb[1]*1.15), min(1, rgb[2]*1.15), 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    try:
        bsdf.inputs["Emission Color"].default_value = (rgb[0]*0.18, rgb[1]*0.18, rgb[2]*0.18, 1)
        bsdf.inputs["Emission Strength"].default_value = 0.25
    except: pass
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m

def emit_mat(name, rgb, strength=3.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m

def add_sphere(n, loc, r, m, scale=(1,1,1), seg=16, ring=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.active_object; o.name = n; o.scale = scale; o.data.materials.append(m); return o

def add_cyl(n, loc, r, d, m, rot=(0,0,0), verts=14):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = n; o.data.materials.append(m); return o

def add_cube(n, loc, size, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = n
    if isinstance(size, (int, float)): size = (size, size, size)
    o.scale = size; o.data.materials.append(m); return o

def add_cone(n, loc, r1, r2, d, m, rot=(0,0,0), verts=12):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = n; o.data.materials.append(m); return o

def add_torus(n, loc, maj, minr, m, rot=(0,0,0), major_seg=32, minor_seg=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=minr, location=loc,
                                     rotation=rot, major_segments=major_seg, minor_segments=minor_seg)
    o = bpy.context.active_object; o.name = n; o.data.materials.append(m); return o

def aim(obj, pos, target):
    obj.location = Vector(pos)
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def smooth_keys(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

def import_asset(path):
    if not path or not os.path.exists(path): return []
    before = set(bpy.data.objects)
    try:
        if path.endswith((".gltf", ".glb")):
            bpy.ops.import_scene.gltf(filepath=path)
        elif path.endswith(".fbx"):
            bpy.ops.import_scene.fbx(filepath=path)
        elif path.endswith(".blend"):
            with bpy.data.libraries.load(path, link=False) as (df, dt):
                dt.objects = df.objects
            for o in dt.objects:
                if o: bpy.context.collection.objects.link(o)
    except Exception as e:
        print("IMPORT_WARN", path, e)
    return [o for o in bpy.data.objects if o not in before]

def place_background_objs(objs, loc, rot_z, target_h):
    """Ground model at z=0, scale to target_h, center horizontally."""
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes: return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    try: bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    except Exception: pass
    bpy.context.view_layer.update()
    mins = Vector((1e9,1e9,1e9)); maxs = Vector((-1e9,-1e9,-1e9))
    for o in meshes:
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            mins.x = min(mins.x, co.x); mins.y = min(mins.y, co.y); mins.z = min(mins.z, co.z)
            maxs.x = max(maxs.x, co.x); maxs.y = max(maxs.y, co.y); maxs.z = max(maxs.z, co.z)
    h = max(0.1, maxs.z - mins.z)
    s = min(4.0, target_h / h)
    cx = (mins.x + maxs.x) / 2.0; cy = (mins.y + maxs.y) / 2.0
    bpy.ops.object.empty_add(location=(0,0,0))
    parent = bpy.context.active_object
    parent.location = Vector(loc)
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (s, s, s)
    for o in meshes:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = Vector((-cx, -cy, -mins.z))

def compute_bbox(objs):
    """World bbox of all MESH objects in list."""
    mins = Vector((1e9, 1e9, 1e9)); maxs = Vector((-1e9, -1e9, -1e9))
    any_mesh = False
    for o in objs:
        if o.type != "MESH": continue
        any_mesh = True
        for c in o.bound_box:
            co = o.matrix_world @ Vector(c)
            mins.x = min(mins.x, co.x); mins.y = min(mins.y, co.y); mins.z = min(mins.z, co.z)
            maxs.x = max(maxs.x, co.x); maxs.y = max(maxs.y, co.y); maxs.z = max(maxs.z, co.z)
    if not any_mesh:
        return None, None, 0.0
    center = Vector(((mins.x+maxs.x)/2, (mins.y+maxs.y)/2, (mins.z+maxs.z)/2))
    return mins, maxs, maxs.z - mins.z

def tag_actor(objs, role):
    for o in objs:
        o["actor_role"] = role

def get_actor_role(obj):
    cur = obj
    while cur is not None:
        if "actor_role" in cur.keys():
            return cur["actor_role"]
        cur = cur.parent
    return None

def frame_distance(target_height, fill_fraction, lens_mm, sensor_h=20.25):
    import math as _m
    vfov = 2.0 * _m.atan(sensor_h / (2.0 * lens_mm))
    return (target_height / (2.0 * fill_fraction)) / _m.tan(vfov / 2.0)

def is_occluded(cam_pos, target, ignore_roles=set()):
    from mathutils import Vector as V
    origin = V(cam_pos)
    direction = V(target) - origin
    dist = direction.length
    if dist < 0.3: return False
    direction.normalize()
    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(deps, origin, direction, distance=dist - 0.5)
    if not hit or obj is None: return False
    if any(k in obj.name for k in ("Ground","Stage","VFX_","Particle","Mountain","Part","Sky")):
        return False
    role = get_actor_role(obj)
    if role and role in ignore_roles:
        return False
    return True
