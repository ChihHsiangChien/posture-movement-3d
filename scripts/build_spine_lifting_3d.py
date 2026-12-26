import bpy
import math
import os
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.expanduser("~/workspace/blender/spine-lifting-3d")
RENDER_DIR = os.path.join(ROOT, "renders")
EXPORT_DIR = os.path.join(ROOT, "exports")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

# Character faces +Y. X is left-right, Z is up. Sagittal motion is in the YZ plane.

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.armatures):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)
    for scene in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(scene)

def material(name, color, roughness=0.62, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

MAT = {}

def make_materials():
    MAT.update({
        "bone": material("Bone_Ivory", (0.74, 0.68, 0.56), 0.58),
        "bone_dark": material("Bone_Shadow", (0.55, 0.51, 0.44), 0.7),
        "cervical": material("Vertebra_Cervical_Grey", (0.72, 0.76, 0.79), 0.55),
        "thoracic": material("Vertebra_Thoracic_Pink", (0.94, 0.58, 0.64), 0.55),
        "lumbar": material("Vertebra_Lumbar_Peach", (0.96, 0.74, 0.55), 0.55),
        "disc": material("Intervertebral_Disc_BlueGrey", (0.45, 0.62, 0.72), 0.48),
        "rib": material("Rib_Yellow", (0.92, 0.76, 0.28), 0.52),
        "pelvis": material("Pelvis_Cream", (0.80, 0.73, 0.58), 0.58),
        "skull": material("Skull_Grey", (0.43, 0.47, 0.51), 0.62),
        "dark": material("Cavity_Dark", (0.035, 0.035, 0.04), 0.85),
        "box": material("Load_Box_Yellow", (0.95, 0.65, 0.08), 0.55),
        "box_edge": material("Load_Box_Edge", (0.55, 0.34, 0.04), 0.65),
        "kettlebell": material("Kettlebell_Blue", (0.10, 0.32, 0.55), 0.38, 0.15),
        "chair": material("Chair_Teal", (0.16, 0.38, 0.42), 0.55),
        "red": material("Neutral_Line_Red", (0.85, 0.05, 0.03), 0.35, emission=(1, 0.03, 0.02), emission_strength=1.6),
        "ground": material("Studio_Ground", (0.075, 0.07, 0.065), 0.9),
        "grid": material("Studio_Grid", (0.22, 0.20, 0.17), 0.85),
        "muscle": material("Muscle_Red", (0.62, 0.10, 0.10), 0.52),
        "muscle_dark": material("Muscle_DarkRed", (0.42, 0.055, 0.065), 0.58),
        "nerve": material("Nerve_Yellow", (0.98, 0.72, 0.08), 0.38, emission=(1.0, 0.62, 0.03), emission_strength=0.55),
        "cord": material("SpinalCord_CreamYellow", (0.96, 0.82, 0.42), 0.45, emission=(0.9, 0.65, 0.15), emission_strength=0.25),
    })

def link_obj(obj, collection):
    collection.objects.link(obj)
    return obj

def finish_mesh(obj, mat=None, smooth=True):
    if obj.type == 'MESH':
        if mat:
            obj.data.materials.append(mat)
        if smooth:
            for poly in obj.data.polygons:
                poly.use_smooth = True
    return obj

def primitive_cube(collection, name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("SoftEdges", 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Move from scene collection to target collection.
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    link_obj(obj, collection)
    return finish_mesh(obj, mat, smooth=False)

def primitive_sphere(collection, name, loc, scale, mat, rot=(0, 0, 0), segments=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=max(8, segments // 2), location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    link_obj(obj, collection)
    return finish_mesh(obj, mat)

def primitive_cylinder(collection, name, loc, radius, depth, mat, rot=(0, 0, 0), scale=(1, 1, 1), vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    link_obj(obj, collection)
    return finish_mesh(obj, mat)

def primitive_cone(collection, name, loc, radius1, radius2, depth, mat, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radius1, radius2=radius2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    link_obj(obj, collection)
    return finish_mesh(obj, mat)

def primitive_torus(collection, name, loc, major_radius, minor_radius, mat, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_segments=36, minor_segments=12, major_radius=major_radius, minor_radius=minor_radius, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    link_obj(obj, collection)
    return finish_mesh(obj, mat)

def quat_from_to(a, b):
    return Vector(a).normalized().rotation_difference(Vector(b).normalized())

def cylinder_between(collection, name, a, b, radius, mat, vertices=18):
    a, b = Vector(a), Vector(b)
    mid = (a + b) * 0.5
    length = (b - a).length
    obj = primitive_cylinder(collection, name, mid, radius, length, mat, vertices=vertices)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = quat_from_to((0, 0, 1), b - a)
    return obj

def capsule_between(collection, name, a, b, radius, mat):
    parts = [cylinder_between(collection, name + "_Shaft", a, b, radius, mat)]
    parts.append(primitive_sphere(collection, name + "_EndA", a, (radius, radius, radius), mat, segments=18))
    parts.append(primitive_sphere(collection, name + "_EndB", b, (radius, radius, radius), mat, segments=18))
    return join_parts(parts, name)

def tube_curve(collection, name, points, radius, mat):
    curve = bpy.data.curves.new(name + "_Curve", 'CURVE')
    curve.dimensions = '3D'
    curve.resolution_u = 8
    curve.bevel_depth = radius
    curve.bevel_resolution = 4
    spline = curve.splines.new('BEZIER')
    spline.bezier_points.add(len(points) - 1)
    for bp, point in zip(spline.bezier_points, points):
        bp.co = point
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, curve)
    link_obj(obj, collection)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.object
    obj.name = name
    return finish_mesh(obj, mat)

def join_parts(parts, name):
    parts = [p for p in parts if p is not None]
    for part in parts:
        bpy.ops.object.select_all(action='DESELECT')
        part.select_set(True)
        bpy.context.view_layer.objects.active = part
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(parts) == 1:
        parts[0].name = name
        return parts[0]
    bpy.ops.object.select_all(action='DESELECT')
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    # Put the origin at the local construction origin.
    cursor = bpy.context.scene.cursor
    old_cursor = cursor.location.copy()
    cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR', center='MEDIAN')
    cursor.location = old_cursor
    return obj

def parent_to_bone(obj, armature, bone_name):
    obj.parent = armature
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = Matrix.Translation((0, -armature.data.bones[bone_name].length, 0))
    obj.location = (0, 0, 0)
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0, 0, 0)
    obj.scale = (1, 1, 1)
    return obj

def orientation_matrix(origin, y_axis):
    y = Vector(y_axis).normalized()
    x_ref = Vector((1, 0, 0))
    if abs(y.dot(x_ref)) > 0.92:
        x_ref = Vector((0, 1, 0))
    x = (x_ref - y * x_ref.dot(y)).normalized()
    z = x.cross(y).normalized()
    # Re-orthogonalize x so the basis is right-handed and clean.
    x = y.cross(z).normalized()
    o = Vector(origin)
    return Matrix((
        (x.x, y.x, z.x, o.x),
        (x.y, y.y, z.y, o.y),
        (x.z, y.z, z.z, o.z),
        (0.0, 0.0, 0.0, 1.0),
    ))

def neutral_spine_points(offset):
    points = []
    for i in range(25):
        t = i / 24.0
        # Gentle natural curves: lumbar slightly forward, thoracic back, cervical forward.
        y = 0.012 * math.sin(t * math.pi * 2.15 - 0.35)
        z = 0.98 + 0.52 * t
        points.append(Vector(offset) + Vector((0, y, z)))
    return points

SPINE_NAMES = [f"L{i}" for i in range(5, 0, -1)] + [f"T{i}" for i in range(12, 0, -1)] + [f"C{i}" for i in range(7, 0, -1)]

def build_armature(collection, prefix, offset):
    offset = Vector(offset)
    spine = neutral_spine_points(offset)
    hip_center = offset + Vector((0, 0, 0.94))
    neck = spine[-1]
    head_top = neck + Vector((0, 0.015, 0.24))
    joints = {
        "Pelvis": (hip_center, spine[0], None),
    }
    parent = "Pelvis"
    for i, name in enumerate(SPINE_NAMES):
        joints[name] = (spine[i], spine[i + 1], parent)
        parent = name
    joints["Head"] = (neck, head_top, "C1")
    for side, sx in (("L", -1), ("R", 1)):
        shoulder = offset + Vector((sx * 0.205, 0.0, 1.465))
        elbow = offset + Vector((sx * 0.235, -0.01, 1.145))
        wrist = offset + Vector((sx * 0.245, 0.0, 0.805))
        hand_tip = offset + Vector((sx * 0.245, 0.015, 0.665))
        joints[f"UpperArm_{side}"] = (shoulder, elbow, "T1")
        joints[f"Forearm_{side}"] = (elbow, wrist, f"UpperArm_{side}")
        joints[f"Hand_{side}"] = (wrist, hand_tip, f"Forearm_{side}")
        hip = offset + Vector((sx * 0.105, 0.0, 0.94))
        knee = offset + Vector((sx * 0.115, 0.012, 0.49))
        ankle = offset + Vector((sx * 0.12, 0.0, 0.095))
        toe = offset + Vector((sx * 0.12, 0.19, 0.045))
        joints[f"Thigh_{side}"] = (hip, knee, "Pelvis")
        joints[f"Shin_{side}"] = (knee, ankle, f"Thigh_{side}")
        joints[f"Foot_{side}"] = (ankle, toe, f"Shin_{side}")

    arm_data = bpy.data.armatures.new(prefix + "_ArmatureData")
    arm = bpy.data.objects.new(prefix + "_Armature", arm_data)
    link_obj(arm, collection)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    edit_bones = {}
    for name, (head, tail, parent_name) in joints.items():
        eb = arm_data.edit_bones.new(name)
        eb.head = head
        eb.tail = tail
        eb.use_connect = False
        eb.matrix = orientation_matrix(head, tail - head)
        # Setting matrix can move head/tail in some versions; restore exact joints.
        eb.head = head
        eb.tail = tail
        if parent_name:
            eb.parent = edit_bones[parent_name]
        edit_bones[name] = eb
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.show_in_front = False
    arm_data.display_type = 'STICK'
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return arm, joints, spine

def vertebra_mesh(collection, name, bone_name, length):
    if bone_name.startswith('L'):
        mat, width, depth, body_h = MAT["lumbar"], 0.058, 0.040, 0.020
        spinous_len, transverse = 0.040, 0.040
    elif bone_name.startswith('T'):
        mat, width, depth, body_h = MAT["thoracic"], 0.046, 0.034, 0.017
        spinous_len, transverse = 0.052, 0.038
    else:
        mat, width, depth, body_h = MAT["cervical"], 0.034, 0.027, 0.013
        spinous_len, transverse = 0.030, 0.030
    mid = length * 0.5
    parts = []
    # Vertebral body: local -Z is anterior, +Z posterior, +Y along the spine.
    body = primitive_cylinder(collection, name + "_Body", (0, mid, -depth * 0.28), 1.0, body_h, mat,
                              rot=(math.radians(90), 0, 0), scale=(width * 0.5, depth * 0.5, 1.0), vertices=28)
    parts.append(body)
    # Neural arch.
    arch_points = [(-width*0.42, mid, -0.002), (-width*0.48, mid, depth*0.55),
                   (0, mid, depth*0.82), (width*0.48, mid, depth*0.55), (width*0.42, mid, -0.002)]
    parts.append(tube_curve(collection, name + "_Arch", arch_points, 0.0062, mat))
    # Spinous and transverse processes.
    parts.append(capsule_between(collection, name + "_Spinous", (0, mid, depth*0.72),
                                 (0, mid - length*0.55, depth*0.72 + spinous_len), 0.0065, mat))
    for sx in (-1, 1):
        parts.append(capsule_between(collection, name + f"_Transverse{sx}",
                                     (sx*width*0.38, mid, depth*0.42),
                                     (sx*(width*0.5 + transverse), mid + 0.004, depth*0.62), 0.0052, mat))
    # Disc at the top of this segment, except above C1.
    if bone_name != 'C1':
        disc = primitive_cylinder(collection, name + "_Disc", (0, length + 0.0015, -depth*0.28), 1.0, 0.0055, MAT["disc"],
                                  rot=(math.radians(90), 0, 0), scale=(width*0.46, depth*0.46, 1.0), vertices=28)
        parts.append(disc)
    return join_parts(parts, name)

def rib_pair_mesh(collection, name, index):
    # index 0 = T12 (shortest lower rib), 11 = T1.
    t = index / 11.0
    width = 0.145 + 0.065 * math.sin(math.pi * (0.18 + 0.72 * t))
    front_z = -(0.105 + 0.085 * math.sin(math.pi * (0.15 + 0.75 * t)))
    drop = 0.035 + 0.045 * (1.0 - t)
    parts = []
    for sx in (-1, 1):
        points = [
            (sx * 0.026, 0.008, 0.026),
            (sx * width * 0.72, -0.004, 0.030),
            (sx * width, -drop * 0.45, -0.035),
            (sx * width * 0.82, -drop * 0.82, front_z * 0.78),
            (sx * 0.045, -drop, front_z),
        ]
        parts.append(tube_curve(collection, name + f"_{'L' if sx<0 else 'R'}", points, 0.0072, MAT["rib"]))
    return join_parts(parts, name)

def pelvis_mesh(collection, name):
    parts = []
    for sx in (-1, 1):
        ilium = primitive_sphere(collection, name + f"_Ilium{sx}", (sx*0.105, 0.075, 0.018),
                                 (0.088, 0.105, 0.034), MAT["pelvis"], rot=(math.radians(8), sx*math.radians(-14), sx*math.radians(10)), segments=28)
        parts.append(ilium)
        parts.append(capsule_between(collection, name + f"_Ischium{sx}", (sx*0.105, 0.005, 0.010),
                                     (sx*0.082, -0.105, 0.045), 0.021, MAT["pelvis"]))
        parts.append(capsule_between(collection, name + f"_Pubic{sx}", (sx*0.095, -0.010, -0.020),
                                     (sx*0.018, -0.075, -0.072), 0.016, MAT["pelvis"]))
        parts.append(primitive_sphere(collection, name + f"_Acetabulum{sx}", (sx*0.105, 0.0, 0.0),
                                      (0.043, 0.043, 0.043), MAT["pelvis"], segments=22))
    sacrum = primitive_cone(collection, name + "_Sacrum", (0, 0.035, 0.045), 0.055, 0.018, 0.145, MAT["lumbar"],
                            rot=(math.radians(102), 0, 0), scale=(1.0, 0.62, 1.0))
    parts.append(sacrum)
    return join_parts(parts, name)

def skull_mesh(collection, name):
    parts = []
    parts.append(primitive_sphere(collection, name + "_Cranium", (0, 0.118, 0.012), (0.083, 0.104, 0.096), MAT["skull"], segments=32))
    parts.append(primitive_sphere(collection, name + "_Face", (0, 0.045, -0.052), (0.066, 0.072, 0.058), MAT["skull"], segments=28))
    parts.append(primitive_cube(collection, name + "_UpperTeeth", (0, 0.002, -0.082), (0.058, 0.026, 0.026), MAT["bone"], bevel=0.006))
    # Mandible as a U-shaped tube.
    jaw_points = [(-0.058, 0.035, -0.018), (-0.062, -0.018, -0.045), (-0.038, -0.035, -0.082),
                  (0, -0.038, -0.092), (0.038, -0.035, -0.082), (0.062, -0.018, -0.045), (0.058, 0.035, -0.018)]
    parts.append(tube_curve(collection, name + "_Mandible", jaw_points, 0.011, MAT["skull"]))
    for sx in (-1, 1):
        parts.append(primitive_sphere(collection, name + f"_Eye{sx}", (sx*0.033, 0.062, -0.104), (0.017, 0.020, 0.010), MAT["dark"], segments=18))
        parts.append(capsule_between(collection, name + f"_Zygomatic{sx}", (sx*0.064, 0.052, -0.020),
                                     (sx*0.052, 0.038, -0.088), 0.007, MAT["skull"]))
    parts.append(primitive_cone(collection, name + "_Nasal", (0, 0.035, -0.108), 0.013, 0.004, 0.030, MAT["dark"],
                                rot=(math.radians(-90), 0, 0), scale=(0.75, 1.0, 1.0)))
    return join_parts(parts, name)

def long_bone_mesh(collection, name, length, radius, double=False, side=1):
    parts = []
    if double:
        for dx in (-0.018, 0.018):
            parts.append(capsule_between(collection, name + f"_Shaft{dx}", (dx, 0.025, 0), (dx, length-0.025, 0), radius*0.72, MAT["bone"]))
    else:
        parts.append(capsule_between(collection, name + "_Shaft", (0, 0.025, 0), (0, length-0.025, 0), radius, MAT["bone"]))
    parts.append(primitive_sphere(collection, name + "_Proximal", (0, 0.012, 0), (radius*1.75, radius*1.25, radius*1.55), MAT["bone"], segments=22))
    parts.append(primitive_sphere(collection, name + "_Distal", (0, length-0.012, 0), (radius*1.85, radius*1.20, radius*1.55), MAT["bone"], segments=22))
    if name.startswith("Thigh"):
        parts.append(primitive_sphere(collection, name + "_FemoralHead", (-side*0.035, 0.018, 0), (0.030, 0.030, 0.030), MAT["bone"], segments=22))
        parts.append(capsule_between(collection, name + "_Neck", (0, 0.020, 0), (-side*0.032, 0.018, 0), 0.018, MAT["bone"]))
    return join_parts(parts, name)

def hand_mesh(collection, name, length, side):
    parts = [primitive_cube(collection, name + "_Palm", (0, length*0.34, 0), (0.072, length*0.58, 0.024), MAT["bone"], bevel=0.010)]
    for i, dx in enumerate((-0.027, -0.009, 0.009, 0.027)):
        finger_len = length * (0.34 if i in (1, 2) else 0.28)
        parts.append(capsule_between(collection, name + f"_Finger{i}", (dx, length*0.60, 0),
                                     (dx*1.08, length*0.60 + finger_len, -0.004), 0.0065, MAT["bone"]))
    parts.append(capsule_between(collection, name + "_Thumb", (side*0.034, length*0.28, -0.004),
                                 (side*0.058, length*0.55, -0.010), 0.0075, MAT["bone"]))
    return join_parts(parts, name)

def foot_mesh(collection, name, length, side):
    parts = []
    parts.append(primitive_cube(collection, name + "_Heel", (0, 0.018, -0.018), (0.072, 0.085, 0.055), MAT["bone"], bevel=0.014))
    parts.append(primitive_cube(collection, name + "_Forefoot", (0, length*0.62, -0.030), (0.082, length*0.72, 0.038), MAT["bone"], bevel=0.014))
    for i, dx in enumerate((-0.030, -0.015, 0.0, 0.015, 0.030)):
        toe_len = 0.045 if i == (0 if side < 0 else 4) else 0.034
        parts.append(capsule_between(collection, name + f"_Toe{i}", (dx, length*0.92, -0.038),
                                     (dx, length*0.92 + toe_len, -0.042), 0.0075, MAT["bone"]))
    return join_parts(parts, name)

def shoulder_girdle_mesh(collection, name):
    parts = []
    for sx in (-1, 1):
        parts.append(capsule_between(collection, name + f"_Clavicle{sx}", (sx*0.018, 0.010, -0.105),
                                     (sx*0.205, -0.018, -0.018), 0.009, MAT["bone"]))
        scapula = primitive_cone(collection, name + f"_Scapula{sx}", (sx*0.125, -0.075, 0.055), 0.075, 0.012, 0.155,
                                 MAT["bone"], rot=(math.radians(180), 0, sx*math.radians(8)), scale=(1.0, 0.28, 1.0))
        parts.append(scapula)
    parts.append(primitive_cube(collection, name + "_Sternum", (0, -0.105, -0.155), (0.045, 0.190, 0.020), MAT["bone"], bevel=0.008))
    return join_parts(parts, name)

def load_box_mesh(collection, name):
    parts = [primitive_cube(collection, name + "_Body", (0, 0, 0), (0.32, 0.25, 0.32), MAT["box"], bevel=0.018)]
    for sx in (-1, 1):
        parts.append(primitive_cube(collection, name + f"_SideStrip{sx}", (sx*0.162, 0, 0), (0.012, 0.255, 0.325), MAT["box_edge"], bevel=0.004))
        parts.append(primitive_torus(collection, name + f"_Handle{sx}", (sx*0.175, 0, 0.065), 0.045, 0.010, MAT["box_edge"],
                                     rot=(0, math.radians(90), 0), scale=(1, 1, 0.72)))
    parts.append(primitive_cube(collection, name + "_TopStrip", (0, 0, 0.162), (0.325, 0.050, 0.012), MAT["box_edge"], bevel=0.004))
    return join_parts(parts, name)

def kettlebell_mesh(collection, name):
    parts = [primitive_sphere(collection, name + "_Bell", (0, 0, -0.030), (0.100, 0.100, 0.105), MAT["kettlebell"], segments=32)]
    # Handle arch upright: torus default ring lies in the horizontal
    # XY plane (lying flat); rotate 90 deg about X so the ring stands
    # in the XZ plane, arch up, top bar along X for the grip.
    parts.append(primitive_torus(collection, name + "_Handle", (0, 0, 0.082), 0.075, 0.016, MAT["dark"],
                                 rot=(math.radians(90), 0, 0), scale=(1, 1.0, 0.72)))
    # No base block: bell bottom itself contacts the ground.
    return join_parts(parts, name)

def chair_mesh(collection, name):
    """Simple teaching chair; origin at floor centre under the seat.
    Seat top at z=0.45, backrest toward -Y (behind the sitter)."""
    mat = MAT.get("chair") or bpy.data.materials.get("Chair_Teal") or material("Chair_Teal", (0.16, 0.38, 0.42), 0.55)
    parts = [primitive_cube(collection, name + "_Seat", (0, 0, 0.428), (0.46, 0.42, 0.045), mat, bevel=0.012)]
    parts.append(primitive_cube(collection, name + "_Back", (0, -0.225, 0.72), (0.44, 0.040, 0.52), mat, bevel=0.012))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(primitive_cylinder(collection, name + f"_Leg{sx}{sy}",
                                            (sx * 0.20, sy * 0.18, 0.205), 0.021, 0.41, MAT.get("dark") or mat))
        parts.append(primitive_cylinder(collection, name + f"_BackPost{sx}",
                                        (sx * 0.20, -0.225, 0.72), 0.018, 0.56, MAT.get("dark") or mat))
    parts.append(primitive_cube(collection, name + "_Stretcher", (0, 0.18, 0.14), (0.40, 0.025, 0.025), MAT.get("dark") or mat))
    return join_parts(parts, name)

def red_line_mesh(collection, name):
    """Straight red neutral rod. Unit tube along +Y from the origin;
    apply_pose orients/stretches it as one rigid dowel anchored
    tangent to the thoracic kyphosis apex (T6-T8), direction
    following the thoracic tangent, fixed length; neutral ends sit
    close to occiput and sacrum, deviation moves one end away."""
    return tube_curve(collection, name, [(0, 0, 0), (0, 0.5, 0), (0, 1, 0)], 0.0085, MAT["red"])

def arrow_mesh(collection, name):
    parts = [cylinder_between(collection, name + "_Shaft", (0, 0, 0), (0, 0.255, 0), 0.016, MAT["red"])]
    parts.append(primitive_cone(collection, name + "_Head", (0, 0.305, 0), 0.052, 0.0, 0.105, MAT["red"],
                                rot=(math.radians(-90), 0, 0)))
    return join_parts(parts, name)


def build_anatomy_layers(collection, prefix, arm, joints):
    """Optional simplified muscle and nerve layers, named for GLB/Three.js toggles."""
    layers = []
    def add(obj, bone_name):
        parent_to_bone(obj, arm, bone_name)
        obj.hide_viewport = True
        obj.hide_render = True
        layers.append(obj)
        return obj
    # Erector spinae, spinal cord and nerve roots follow every vertebra.
    for name in SPINE_NAMES:
        head, tail, _ = joints[name]
        length = (tail - head).length
        if name[0] in "LT":
            for sx in (-1, 1):
                muscle = capsule_between(collection, f"{prefix}_Muscle_ErectorSpinae_{name}_{sx}",
                                         (sx*0.038, -0.004, 0.058), (sx*0.038, length+0.004, 0.058),
                                         0.0165, MAT["muscle_dark"])
                add(muscle, name)
        cord = capsule_between(collection, f"{prefix}_Nerve_SpinalCord_{name}",
                               (0, -0.003, 0.020), (0, length+0.003, 0.020), 0.009, MAT["cord"])
        add(cord, name)
        if name[0] in "LT":
            for sx in (-1, 1):
                root = capsule_between(collection, f"{prefix}_Nerve_Root_{name}_{sx}",
                                       (0, length*0.5, 0.020), (sx*0.082, length*0.5-0.012, -0.018),
                                       0.0038, MAT["nerve"])
                add(root, name)
    # Trunk muscles.
    for sx in (-1, 1):
        glute = primitive_sphere(collection, f"{prefix}_Muscle_Gluteus_{sx}", (sx*0.112, 0.015, 0.082),
                                 (0.088, 0.098, 0.047), MAT["muscle"], segments=26)
        add(glute, "Pelvis")
        trap = primitive_sphere(collection, f"{prefix}_Muscle_Trapezius_{sx}", (sx*0.105, 0.015, 0.075),
                                (0.115, 0.135, 0.026), MAT["muscle"], segments=24)
        add(trap, "T3")
    abdomen = primitive_cube(collection, f"{prefix}_Muscle_Abdominals", (0, 0.085, -0.105),
                             (0.145, 0.300, 0.035), MAT["muscle"], bevel=0.018)
    add(abdomen, "L2")
    # Limb muscles and sciatic nerve. For downward limb bones local +Z is anterior.
    for side_name, sx in (("L", -1), ("R", 1)):
        thigh_len = (joints[f"Thigh_{side_name}"][1] - joints[f"Thigh_{side_name}"][0]).length
        quad = capsule_between(collection, f"{prefix}_Muscle_Quadriceps_{side_name}",
                               (0, 0.045, 0.052), (0, thigh_len-0.055, 0.042), 0.041, MAT["muscle"])
        add(quad, f"Thigh_{side_name}")
        ham = capsule_between(collection, f"{prefix}_Muscle_Hamstrings_{side_name}",
                              (0, 0.040, -0.050), (0, thigh_len-0.045, -0.040), 0.037, MAT["muscle_dark"])
        add(ham, f"Thigh_{side_name}")
        sciatic = capsule_between(collection, f"{prefix}_Nerve_Sciatic_{side_name}",
                                  (0, 0.010, -0.032), (0, thigh_len-0.010, -0.030), 0.006, MAT["nerve"])
        add(sciatic, f"Thigh_{side_name}")
        shin_len = (joints[f"Shin_{side_name}"][1] - joints[f"Shin_{side_name}"][0]).length
        calf = capsule_between(collection, f"{prefix}_Muscle_Calf_{side_name}",
                               (0, 0.045, -0.043), (0, shin_len*0.58, -0.032), 0.034, MAT["muscle"])
        add(calf, f"Shin_{side_name}")
        arm_len = (joints[f"UpperArm_{side_name}"][1] - joints[f"UpperArm_{side_name}"][0]).length
        deltoid = primitive_sphere(collection, f"{prefix}_Muscle_Deltoid_{side_name}", (0, 0.018, 0),
                                   (0.058, 0.070, 0.058), MAT["muscle"], segments=24)
        add(deltoid, f"UpperArm_{side_name}")
        biceps = capsule_between(collection, f"{prefix}_Muscle_Biceps_{side_name}",
                                 (0, 0.055, 0.034), (0, arm_len-0.055, 0.030), 0.029, MAT["muscle"])
        add(biceps, f"UpperArm_{side_name}")
        triceps = capsule_between(collection, f"{prefix}_Muscle_Triceps_{side_name}",
                                  (0, 0.050, -0.034), (0, arm_len-0.050, -0.030), 0.030, MAT["muscle_dark"])
        add(triceps, f"UpperArm_{side_name}")
    return layers

def build_character(collection, prefix, offset):
    arm, joints, spine = build_armature(collection, prefix, offset)
    meshes = {}
    # Spine, ribs and head.
    for name in SPINE_NAMES:
        head, tail, _ = joints[name]
        length = (tail - head).length
        mesh = vertebra_mesh(collection, f"{prefix}_{name}_Vertebra", name, length)
        parent_to_bone(mesh, arm, name)
        meshes[name] = mesh
    for idx, name in enumerate([f"T{i}" for i in range(12, 0, -1)]):
        rib = rib_pair_mesh(collection, f"{prefix}_{name}_Ribs", idx)
        parent_to_bone(rib, arm, name)
        meshes[name + "_Ribs"] = rib
    pelvis = pelvis_mesh(collection, prefix + "_Pelvis")
    parent_to_bone(pelvis, arm, "Pelvis")
    meshes["Pelvis"] = pelvis
    skull = skull_mesh(collection, prefix + "_Skull")
    parent_to_bone(skull, arm, "Head")
    meshes["Head"] = skull
    girdle = shoulder_girdle_mesh(collection, prefix + "_ShoulderGirdle")
    parent_to_bone(girdle, arm, "T1")
    meshes["ShoulderGirdle"] = girdle

    limb_specs = [
        ("UpperArm", 0.020, False), ("Forearm", 0.017, True),
        ("Thigh", 0.027, False), ("Shin", 0.022, False),
    ]
    for side_name, side in (("L", -1), ("R", 1)):
        for bone_base, radius, double in limb_specs:
            bone_name = f"{bone_base}_{side_name}"
            head, tail, _ = joints[bone_name]
            mesh = long_bone_mesh(collection, f"{prefix}_{bone_name}", (tail-head).length, radius, double=double, side=side)
            parent_to_bone(mesh, arm, bone_name)
            meshes[bone_name] = mesh
        hand_name = f"Hand_{side_name}"
        head, tail, _ = joints[hand_name]
        hand = hand_mesh(collection, f"{prefix}_{hand_name}", (tail-head).length, side)
        parent_to_bone(hand, arm, hand_name)
        meshes[hand_name] = hand
        foot_name = f"Foot_{side_name}"
        head, tail, _ = joints[foot_name]
        foot = foot_mesh(collection, f"{prefix}_{foot_name}", (tail-head).length, side)
        parent_to_bone(foot, arm, foot_name)
        meshes[foot_name] = foot

    layers = build_anatomy_layers(collection, prefix, arm, joints)
    box = load_box_mesh(collection, prefix + "_LoadBox")
    kettlebell = kettlebell_mesh(collection, prefix + "_Kettlebell")
    chair = chair_mesh(collection, prefix + "_Chair")
    line = red_line_mesh(collection, prefix + "_NeutralLine")
    line_b = red_line_mesh(collection, prefix + "_NeutralLine_B")
    arrow = arrow_mesh(collection, prefix + "_HipForceArrow")
    return {
        "prefix": prefix, "offset": Vector(offset), "armature": arm, "joints": joints,
        "meshes": meshes, "layers": layers, "box": box, "kettlebell": kettlebell, "chair": chair, "line": line, "line_b": line_b, "arrow": arrow,
    }


MODES = {
    "SquatLift": {
        "load": "box", "hip0": (-0.32, 0.58), "hip1": (-0.03, 1.00),
        "trunk0": 48, "trunk1": 5, "curve0": 0.012, "curve1": 0.004,
        "neck0": 8, "neck1": 2, "load_y0": 0.30, "load_y1": 0.20,
    },
    "Deadlift": {
        "load": "kettlebell", "hip0": (-0.42, 0.72), "hip1": (-0.03, 1.00),
        "trunk0": 58, "trunk1": 5, "curve0": 0.012, "curve1": 0.004,
        "neck0": 10, "neck1": 2, "load_y0": 0.30, "load_y1": 0.20,
    },
    "WrongLift": {
        "load": "box", "hip0": (-0.30, 0.92), "hip1": (-0.03, 1.00),
        "trunk0": 75, "trunk1": 8, "curve0": 0.155, "curve1": 0.030,
        "neck0": 34, "neck1": 8, "load_y0": 0.30, "load_y1": 0.20,
    },
}

def clamp(v, a, b):
    return max(a, min(b, v))

def lerp(a, b, t):
    return a + (b - a) * t

def smoothstep(t):
    t = clamp(t, 0, 1)
    return t * t * (3 - 2 * t)

def ik_2d(a, b, l1, l2, bend_sign):
    # a/b are (y,z); returns the joint (y,z). Positive bend puts knee forward,
    # negative bend puts elbow backward for the arm configuration used here.
    ay, az = a
    by, bz = b
    dy, dz = by - ay, bz - az
    dist = clamp(math.hypot(dy, dz), abs(l1-l2)+0.001, l1+l2-0.001)
    uy, uz = dy / math.hypot(dy, dz), dz / math.hypot(dy, dz)
    x = (l1*l1 - l2*l2 + dist*dist) / (2*dist)
    h = math.sqrt(max(0.0, l1*l1 - x*x))
    py, pz = -uz * bend_sign, uy * bend_sign
    return (ay + uy*x + py*h, az + uz*x + pz*h)

def pose_points(char, mode_name, raw_t):
    m = MODES[mode_name]
    t = smoothstep(raw_t)
    offset = char["offset"]
    hip_y = lerp(m["hip0"][0], m["hip1"][0], t)
    hip_z = lerp(m["hip0"][1], m["hip1"][1], t)
    trunk_deg = lerp(m["trunk0"], m["trunk1"], t)
    trunk = Vector((0, math.sin(math.radians(trunk_deg)), math.cos(math.radians(trunk_deg))))
    pelvis_base = offset + Vector((0, hip_y, hip_z)) + trunk * 0.04
    shoulder_center = pelvis_base + trunk * 0.52
    curve = lerp(m["curve0"], m["curve1"], t)
    dorsal = Vector((0, -math.cos(math.radians(trunk_deg)), math.sin(math.radians(trunk_deg))))
    spine_points = []
    for i in range(25):
        u = i / 24.0
        # Quadratic Bezier from pelvis to neck. The control point is displaced
        # dorsally; wrong lifting therefore bows away from the red chord.
        control = (pelvis_base + shoulder_center) * 0.5 + dorsal * (curve * 2.0)
        point = (1-u)*(1-u)*pelvis_base + 2*(1-u)*u*control + u*u*shoulder_center
        # Preserve a hint of natural regional curvature in correct poses.
        natural = 0.008 * math.sin(u * math.pi * 2.15 - 0.35) * (1.0 - clamp(curve / 0.08, 0, 1))
        point += dorsal * natural
        spine_points.append(point)
    neck_deg = trunk_deg + lerp(m["neck0"], m["neck1"], t)
    head_dir = Vector((0, math.sin(math.radians(neck_deg)), math.cos(math.radians(neck_deg))))
    head_top = spine_points[-1] + head_dir * 0.24

    load_y = lerp(m["load_y0"], m["load_y1"], t)
    if m["load"] == "box":
        load_center = offset + Vector((0, load_y, lerp(0.185, 0.705, t)))
        hand_y, hand_z = load_y, load_center.z - offset.z + 0.155
    else:
        load_center = offset + Vector((0, load_y, lerp(0.205, 0.685, t)))
        hand_y, hand_z = load_y, load_center.z - offset.z + 0.205

    points = {
        "Pelvis": (offset + Vector((0, hip_y, hip_z)), spine_points[0]),
        "Head": (spine_points[-1], head_top),
    }
    for i, name in enumerate(SPINE_NAMES):
        points[name] = (spine_points[i], spine_points[i+1])
    for side_name, sx in (("L", -1), ("R", 1)):
        hip_joint = (hip_y, hip_z)
        ankle = (0.0, 0.095)
        knee = ik_2d(hip_joint, ankle, 0.455, 0.455, 1)
        points[f"Thigh_{side_name}"] = (
            offset + Vector((sx*0.105, hip_y, hip_z)),
            offset + Vector((sx*0.115, knee[0], knee[1])),
        )
        points[f"Shin_{side_name}"] = (
            offset + Vector((sx*0.115, knee[0], knee[1])),
            offset + Vector((sx*0.12, ankle[0], ankle[1])),
        )
        points[f"Foot_{side_name}"] = (
            offset + Vector((sx*0.12, 0.0, 0.095)),
            offset + Vector((sx*0.12, 0.19, 0.045)),
        )
        shoulder = shoulder_center + Vector((sx*0.205, 0, -0.035))
        shoulder_yz = (shoulder.y - offset.y, shoulder.z - offset.z)
        elbow = ik_2d(shoulder_yz, (hand_y, hand_z), 0.325, 0.345, -1)
        wrist = offset + Vector((sx*0.245, hand_y, hand_z))
        hand_tip = wrist + Vector((0, 0.015, -0.14))
        points[f"UpperArm_{side_name}"] = (shoulder, offset + Vector((sx*0.235, elbow[0], elbow[1])))
        points[f"Forearm_{side_name}"] = (offset + Vector((sx*0.235, elbow[0], elbow[1])), wrist)
        points[f"Hand_{side_name}"] = (wrist, hand_tip)
    return {
        "t": t, "points": points, "pelvis_base": pelvis_base, "shoulder_center": shoulder_center,
        "trunk_dir": trunk, "load_center": load_center, "hip": offset + Vector((0, hip_y, hip_z)),
        "mode": m,
    }

def set_bone_pose(arm, bone_name, head, tail, twist_deg=0.0):
    pb = arm.pose.bones[bone_name]
    mat = orientation_matrix(head, tail - head)
    if twist_deg:
        # Pronation/supination: rotate around the bone long axis (local Y).
        mat = mat @ Matrix.Rotation(math.radians(twist_deg), 4, 'Y')
    pb.matrix = mat
    bpy.context.view_layer.update()
    return pb

def set_object_transform(obj, location, y_axis=None, scale=(1, 1, 1)):
    obj.location = location
    if y_axis is not None:
        mat = orientation_matrix((0, 0, 0), y_axis)
        obj.rotation_mode = 'QUATERNION'
        obj.rotation_quaternion = mat.to_quaternion()
    obj.scale = scale

def pronation_objects(char):
    """Radius + hand mesh objects (the parts that move in pronation)."""
    prefix = char.get("prefix", "Skeleton")
    objs = []
    for side in ("L", "R"):
        for suffix in (f"_Forearm_{side}_radius", f"_Hand_{side}"):
            obj = bpy.data.objects.get(prefix + suffix)
            if obj is not None:
                objs.append(obj)
    return objs

def apply_pronation(char, pose, frame=None, keyframe=False):
    """True forearm pronation/supination: the radius and hand rotate
    about the ulna axis (capitellum/radial-head centre -> ulnar head),
    while the ulna mesh stays stable with the forearm bone. The whole
    forearm is NOT twisted. pose["pronation"][side] is anatomical
    degrees: + = pronation (palm turns posterior/inferior, distal
    radius crosses in front of the ulna), - = supination."""
    pronation = pose.get("pronation", {})
    prefix = char.get("prefix", "Skeleton")
    for side, sx in (("L", -1), ("R", 1)):
        elbow, wrist = pose["points"][f"Forearm_{side}"]
        frame_mat = orientation_matrix(elbow, wrist - elbow)
        # Axis endpoints in forearm-bone local coordinates, measured
        # from the BodyParts3D rest meshes: proximal = radial head
        # centre, distal = ulnar head centre.
        prox = frame_mat @ Vector((sx * 0.0071, 0.0081, 0.0103))
        dist = frame_mat @ Vector((-sx * 0.0109, 0.2123, 0.0252))
        axis = (dist - prox).normalized()
        deg = pronation.get(side, 0.0)
        # Right pronation rotates -angle about elbow->wrist, left mirrors.
        rot = (Matrix.Translation(prox)
               @ Matrix.Rotation(math.radians(-sx * deg), 4, axis)
               @ Matrix.Translation(-prox))
        for suffix in (f"_Forearm_{side}_radius", f"_Hand_{side}"):
            obj = bpy.data.objects.get(prefix + suffix)
            if obj is None:
                continue
            obj.rotation_mode = 'QUATERNION'
            obj.location = (0, 0, 0)
            obj.rotation_quaternion = (1, 0, 0, 0)
            obj.scale = (1, 1, 1)
            bpy.context.view_layer.update()
            if deg:
                obj.matrix_world = rot @ obj.matrix_world
                bpy.context.view_layer.update()
            if keyframe:
                obj.keyframe_insert(data_path="location", frame=frame)
                obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
                obj.keyframe_insert(data_path="scale", frame=frame)

def apply_pose(char, mode_name, raw_t, frame=None, keyframe=False):
    pose = pose_points(char, mode_name, raw_t)
    arm = char["armature"]
    order = ["Pelvis"] + SPINE_NAMES + ["Head"]
    for side in ("L", "R"):
        order += [f"UpperArm_{side}", f"Forearm_{side}", f"Hand_{side}",
                  f"Thigh_{side}", f"Shin_{side}", f"Foot_{side}"]
    twists = pose.get("twists", {})
    for bone_name in order:
        head, tail = pose["points"][bone_name]
        pb = set_bone_pose(arm, bone_name, head, tail, twists.get(bone_name, 0.0))
        if keyframe:
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            pb.keyframe_insert(data_path="scale", frame=frame)
    apply_pronation(char, pose, frame=frame, keyframe=keyframe)
    m = pose["mode"]
    # Loads.
    char["box"].hide_viewport = char["box"].hide_render = (m["load"] != "box")
    char["kettlebell"].hide_viewport = char["kettlebell"].hide_render = (m["load"] != "kettlebell")
    set_object_transform(char["box"], pose["load_center"])
    kb_scale = pose.get("load_scale", 1.0)
    set_object_transform(char["kettlebell"], pose["load_center"],
                         scale=(kb_scale, kb_scale, kb_scale))
    chair = char.get("chair")
    if chair is not None:
        # Chair only for SitToStand; GolfersLift is a free single-leg
        # balance pick with no chair (teacher's order 2026-12-26).
        chair.hide_viewport = chair.hide_render = not (m["load"] == "chair")
        set_object_transform(chair, pose.get("chair_center", pose["load_center"]))
        chair.rotation_mode = 'XYZ'
        chair.rotation_euler = (0, 0, math.radians(pose.get("chair_rot_z", 0)))
    # Straight red neutral rod: one rigid dowel anchored tangent to
    # the thoracic kyphosis apex, never bent, never through the
    # occiput or sacrum (see pose_points in build_realistic_v2.py).
    rod = pose.get("neutral_rod")
    if rod:
        rod_start, rod_end = rod[0], rod[1]
        set_object_transform(char["line"], rod_start, rod_end - rod_start,
                             (1, (rod_end - rod_start).length, 1))
        char["line"].hide_viewport = char["line"].hide_render = False
        if char.get("line_b") is not None:
            char["line_b"].hide_viewport = char["line_b"].hide_render = True
            set_object_transform(char["line_b"], rod_start, rod_end - rod_start,
                                 (0.001, 0.001, 0.001))
    else:  # legacy fallback
        line_start = pose["pelvis_base"] - pose["trunk_dir"] * 0.10
        line_end = pose["shoulder_center"] + pose["trunk_dir"] * 0.16
        set_object_transform(char["line"], line_start, line_end - line_start,
                             (1, (line_end - line_start).length, 1))
    # Hip force arrow, strongest in mid-lift and absent in the wrong pose.
    # Arrow tail anchored on the posterior pelvis (not floating beside
    # it) at a constant readable size; absent only in the wrong pose.
    arrow_scale = 0.0 if mode_name in ("WrongLift", "GolfersLift") else 0.70
    arrow_start = pose["hip"] + Vector((0.160, -0.090, -0.030))
    arrow_dir = Vector((0, 0.30, 1.0))
    set_object_transform(char["arrow"], arrow_start, arrow_dir, (arrow_scale, arrow_scale, arrow_scale))
    char["arrow"].hide_viewport = char["arrow"].hide_render = arrow_scale <= 0.01
    if keyframe:
        for obj in (char["box"], char["kettlebell"], char.get("chair"), char["line"], char.get("line_b"), char["arrow"]):
            if obj is None:
                continue
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            obj.keyframe_insert(data_path="scale", frame=frame)
            obj.keyframe_insert(data_path="hide_render", frame=frame)
    bpy.context.view_layer.update()
    return pose

def assign_action(obj, action_name):
    if not obj.animation_data:
        obj.animation_data_create()
    action = bpy.data.actions.get(action_name) or bpy.data.actions.new(action_name)
    action.use_fake_user = True
    obj.animation_data.action = action
    return action

def create_actions(char):
    animated = [char["armature"], char["box"], char["kettlebell"], char["line"], char["arrow"]]
    animated += pronation_objects(char)  # radius/hand pronation keyframes
    if char.get("line_b") is not None:
        animated.append(char["line_b"])
    if char.get("chair") is not None:
        animated.append(char["chair"])
    for mode_name in MODES:
        mode_actions = {}
        for obj in animated:
            mode_actions[obj.name] = assign_action(obj, f"{mode_name}_{obj.name}")
        for frame in range(1, 122, 4):
            raw_t = (frame - 1) / 96.0  # lift over frames 1-97, hold to 121
            apply_pose(char, mode_name, clamp(raw_t, 0, 1), frame=frame, keyframe=True)
        for obj in animated:
            track = obj.animation_data.nla_tracks.new()
            track.name = mode_name
            strip = track.strips.new(mode_name, 1, mode_actions[obj.name])
            strip.frame_start = 1
            strip.frame_end = 121
            track.mute = True
    # Leave the file in a readable mid-squat pose with SquatLift selected.
    for obj in animated:
        assign_action(obj, f"SquatLift_{obj.name}")
    bpy.context.scene.frame_set(49)
    apply_pose(char, "SquatLift", 0.5)

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def build_environment(collection, prefix, camera_specs):
    ground = primitive_cube(collection, prefix + "_Ground", (0, 0, -0.025), (7, 7, 0.05), MAT["ground"])
    ground.scale = (1, 1, 1)
    for i in range(-6, 7):
        primitive_cube(collection, prefix + f"_GridX{i}", (i*0.5, 0, 0.002), (0.008, 6.0, 0.004), MAT["grid"])
        primitive_cube(collection, prefix + f"_GridY{i}", (0, i*0.5, 0.003), (6.0, 0.008, 0.004), MAT["grid"])
    # Backdrop.
    primitive_cube(collection, prefix + "_BackdropBack", (0, -1.95, 1.35), (7, 0.05, 2.8), MAT["ground"])
    primitive_cube(collection, prefix + "_BackdropSide", (-1.95, 0, 1.35), (0.05, 7, 2.8), MAT["ground"])
    lights = []
    for name, loc, energy, size, color in (
        ("Key", (2.6, 2.2, 3.2), 210, 2.4, (1.0, 0.94, 0.86)),
        ("Fill", (-2.8, 1.4, 2.0), 95, 2.8, (0.82, 0.90, 1.0)),
        ("Rim", (-1.8, -2.4, 2.8), 150, 1.8, (1.0, 0.82, 0.70)),
    ):
        data = bpy.data.lights.new(prefix + "_" + name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        data.color = color
        obj = bpy.data.objects.new(prefix + "_" + name, data)
        obj.location = loc
        link_obj(obj, collection)
        look_at(obj, (0, 0, 0.9))
        lights.append(obj)
    cameras = {}
    for name, loc, target, lens in camera_specs:
        data = bpy.data.cameras.new(prefix + "_" + name)
        data.lens = lens
        data.clip_start = 0.05
        data.clip_end = 30
        obj = bpy.data.objects.new(prefix + "_" + name, data)
        obj.location = loc
        link_obj(obj, collection)
        look_at(obj, target)
        cameras[name] = obj
    return cameras

def setup_scene(scene, collection, camera):
    if collection.name not in scene.collection.children:
        scene.collection.children.link(collection)
    scene.camera = camera
    scene.frame_start = 1
    scene.frame_end = 121
    scene.render.fps = 24
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 10
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new(scene.name + "_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.018, 0.017, 0.016, 1)
    bg.inputs[1].default_value = 0.55
    scene.world = world

def render_scene(scene, camera, filepath, frame=None):
    bpy.context.window.scene = scene
    scene.camera = camera
    if frame is not None:
        scene.frame_set(frame)
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print("RENDERED", filepath)

def select_action_set(char, mode_name):
    objs = [char["armature"], char["box"], char["kettlebell"], char.get("chair"),
            char["line"], char.get("line_b"), char["arrow"]]
    objs += pronation_objects(char)
    for obj in objs:
        if obj is not None:
            assign_action(obj, f"{mode_name}_{obj.name}")


def fix_glb_scene_roots(path):
    """Blender's exporter can emit a wrong single scene root when the file has
    multiple scenes; point the GLB scene at the actual character roots."""
    import json, struct
    data = open(path, 'rb').read()
    json_len = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20+json_len])
    names = [node.get('name', '') for node in gltf['nodes']]
    roots = [names.index(name) for name in (
        'Skeleton_Armature', 'Skeleton_LoadBox', 'Skeleton_Kettlebell',
        'Skeleton_Chair', 'Skeleton_NeutralLine', 'Skeleton_HipForceArrow')
        if name in names]
    main_scene = gltf['scenes'][gltf.get('scene', 0)]
    main_scene['nodes'] = roots
    # Drop empty scenes (Blender importer chokes on null node lists).
    gltf['scenes'] = [main_scene]
    gltf['scene'] = 0
    encoded = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    encoded += b' ' * ((4 - len(encoded) % 4) % 4)
    rest = data[20+json_len:]
    out = data[:12] + struct.pack('<I', len(encoded)) + b'JSON' + encoded + rest
    out = out[:8] + struct.pack('<I', len(out)) + out[12:]
    open(path, 'wb').write(out)
    print('GLB_SCENE_ROOTS', roots)

def main():
    clear_scene()
    make_materials()
    main_scene = bpy.context.scene
    main_scene.name = "SpineLifting_Main"
    # Remove the default collection link content expectations by using our own collections.
    main_collection = bpy.data.collections.new("Main_Character")
    main_scene.collection.children.link(main_collection)
    compare_collection = bpy.data.collections.new("Compare_Characters")

    char = build_character(main_collection, "Skeleton", (0, 0, 0))
    main_cameras = build_environment(main_collection, "Main", [
        ("Camera_Side", (3.35, 0.05, 1.02), (0, 0.02, 0.88), 52),
        ("Camera_Front", (0.0, 3.55, 1.08), (0, 0.0, 0.88), 52),
        ("Camera_Perspective", (2.45, 2.65, 1.72), (0, 0.02, 0.86), 50),
    ])
    setup_scene(main_scene, main_collection, main_cameras["Camera_Perspective"])
    bpy.context.window.scene = main_scene
    create_actions(char)

    compare_scene = bpy.data.scenes.new("SpineLifting_Compare")
    compare_scene.collection.children.link(compare_collection)
    bpy.context.window.scene = compare_scene
    correct = build_character(compare_collection, "Correct", (0, -0.88, 0))
    wrong = build_character(compare_collection, "Wrong", (0, 0.88, 0))
    compare_cameras = build_environment(compare_collection, "Compare", [
        ("Camera_CompareSide", (4.15, 0.0, 1.05), (0, 0.0, 0.86), 46),
        ("Camera_ComparePerspective", (3.15, 2.75, 1.78), (0, 0.0, 0.84), 46),
    ])
    setup_scene(compare_scene, compare_collection, compare_cameras["Camera_CompareSide"])
    bpy.context.window.scene = compare_scene
    apply_pose(correct, "SquatLift", 0.45)
    apply_pose(wrong, "WrongLift", 0.45)

    # Custom properties document the rig and teaching intent inside the .blend.
    main_scene["project"] = "Blender true-3D remake of the 2021 lifting-posture skeleton series"
    main_scene["actions"] = "SquatLift, Deadlift, WrongLift; 121 frames at 24 fps"
    main_scene["rig_note"] = "24 individually posed vertebrae (L5-C1), pelvis, skull, ribs, arms and legs; baked FK keyframes for GLB compatibility"
    main_scene["model_note"] = "Procedural stylized anatomy built in Blender; teaching simplification, not a medical model"

    blend_path = os.path.join(ROOT, "spine_lifting_3d.blend")
    bpy.context.window.scene = main_scene
    select_action_set(char, "SquatLift")
    main_scene.frame_set(49)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("SAVED", blend_path)

    # Preview renders.
    render_specs = [
        ("SquatLift", 49, "Camera_Side", "squat_mid_side.png"),
        ("SquatLift", 49, "Camera_Perspective", "squat_mid_perspective.png"),
        ("SquatLift", 97, "Camera_Front", "squat_finish_front.png"),
        ("Deadlift", 49, "Camera_Side", "deadlift_mid_side.png"),
        ("WrongLift", 49, "Camera_Side", "wrong_mid_side.png"),
    ]
    for mode_name, frame, camera_name, filename in render_specs:
        select_action_set(char, mode_name)
        render_scene(main_scene, main_cameras[camera_name], os.path.join(RENDER_DIR, filename), frame=frame)
    render_scene(compare_scene, compare_cameras["Camera_CompareSide"],
                 os.path.join(RENDER_DIR, "compare_side.png"), frame=1)

    # Export the main character and its actions to GLB.
    bpy.context.window.scene = main_scene
    select_action_set(char, "SquatLift")
    main_scene.frame_set(49)
    hidden_states = {obj.name: obj.hide_viewport for obj in main_collection.all_objects}
    for obj in main_collection.all_objects:
        if "_Muscle_" in obj.name or "_Nerve_" in obj.name or obj.name.endswith(("Kettlebell", "HipForceArrow")):
            obj.hide_viewport = False
            obj.hide_render = False
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = char["armature"]
    for layer_collection in bpy.context.view_layer.layer_collection.children:
        if layer_collection.collection == main_collection:
            bpy.context.view_layer.active_layer_collection = layer_collection
    bpy.ops.object.select_all(action='DESELECT')
    for obj in main_collection.all_objects:
        if not obj.name.startswith("Main_Grid") and not obj.name.startswith("Main_Backdrop") and obj.name != "Main_Ground":
            obj.select_set(True)
    glb_path = os.path.join(EXPORT_DIR, "spine_lifting_3d.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=True,
        export_animation_mode='NLA_TRACKS',
        export_frame_range=False,
        export_force_sampling=True,
        export_skins=True,
        export_morph=False,
    )
    print("EXPORTED", glb_path)
    fix_glb_scene_roots(glb_path)
    import json
    params_path = os.path.join(EXPORT_DIR, "motion_params.json")
    with open(params_path, "w", encoding="utf-8") as fh:
        json.dump({"fps": 24, "frames": 121, "lift_frames": [1, 97], "modes": MODES}, fh, ensure_ascii=False, indent=2)
    print("EXPORTED", params_path)
    for obj in main_collection.all_objects:
        obj.hide_viewport = hidden_states[obj.name]
    # Save again so the delivered .blend opens on the main scene / squat action.
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("DONE", blend_path, glb_path)

if __name__ == "__main__":
    main()
