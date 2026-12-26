"""Realistic v2: BodyParts3D anatomical meshes rigged with the shared
lifting-motion parameters. Geometry: BodyParts3D, (c) The Database Center
for Life Science, CC BY 4.0. See ../ATTRIBUTION.md.
Run: blender --background --python build_realistic_v2.py
"""
import bpy, csv, importlib.util, json, math, os, zipfile
from collections import defaultdict
from mathutils import Matrix, Vector

ROOT = os.path.expanduser("~/workspace/blender/spine-lifting-3d")
SRC = os.path.join(ROOT, "source", "bodyparts3d")
RENDER_DIR = os.path.join(ROOT, "renders")
EXPORT_DIR = os.path.join(ROOT, "exports")

spec = importlib.util.spec_from_file_location(
    "v1", os.path.join(ROOT, "scripts", "build_spine_lifting_3d.py"))
v1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v1)
MAT = v1.MAT

# ---------------------------------------------------------------- source data
def load_index(txt):
    idx = defaultdict(list)
    with open(os.path.join(SRC, txt), encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            idx[row["name"]].append(row["element file id"])
    return idx

PARTOF = load_index("partof_element_parts.txt")
ISA = load_index("isa_element_parts.txt")
ZIPS = {
    "partof": zipfile.ZipFile(os.path.join(SRC, "partof_BP3D_4.0_obj_99.zip")),
    "isa": zipfile.ZipFile(os.path.join(SRC, "isa_BP3D_4.0_obj_99.zip")),
}
ZIP_DIR = {"partof": "partof_BP3D_4.0_obj_99", "isa": "isa_BP3D_4.0_obj_99"}

def to_blender(v):
    # Source: millimetres, left side +X, anterior -Y, up +Z, feet below 0.
    # Blender character: left side -X, anterior +Y, spine centred near y=0.
    return Vector((-v[0] / 1000.0, -v[1] / 1000.0 - 0.055, v[2] / 1000.0 + 0.070))

_mesh_cache = {}
def element_mesh(archive, fid):
    key = (archive, fid)
    if key in _mesh_cache:
        return _mesh_cache[key]
    text = ZIPS[archive].read(f"{ZIP_DIR[archive]}/{fid}.obj").decode("utf-8", "ignore")
    verts, faces = [], []
    for line in text.splitlines():
        if line.startswith("v "):
            verts.append(to_blender(tuple(map(float, line.split()[1:4]))))
        elif line.startswith("f "):
            idx = [int(p.split("/")[0]) - 1 for p in line.split()[1:]]
            for i in range(1, len(idx) - 1):
                faces.append((idx[0], idx[i], idx[i + 1]))
    _mesh_cache[key] = (verts, faces)
    return verts, faces

def concept_mesh(archive, name):
    index = PARTOF if archive == "partof" else ISA
    if name not in index:
        print("MISSING_CONCEPT", archive, name); return [], []
    verts, faces = [], []
    for fid in index[name]:
        v, f = element_mesh(archive, fid)
        base = len(verts); verts.extend(v)
        faces.extend(tuple(i + base for i in face) for face in f)
    return verts, faces

# ------------------------------------------------------------------- rig rest
SPINE_NAMES = v1.SPINE_NAMES
# Vertebral centroids measured from the BodyParts3D meshes (y_src, z_src mm).
CENTROIDS = [
    (-55, 934), (-64, 964), (-68, 991), (-68, 1019), (-63, 1046),      # L5-L1
    (-55, 1078), (-46, 1107), (-38, 1134), (-33, 1164), (-29, 1190),   # T12-T8
    (-26, 1219), (-26, 1247), (-29, 1275), (-35, 1301), (-44, 1325),   # T7-T3
    (-55, 1347), (-60, 1362),                                           # T2-T1
    (-67, 1379), (-72, 1392), (-72, 1406), (-72, 1421), (-68, 1435),   # C7-C3
    (-69, 1452), (-68, 1471),                                           # C2-C1
]
CENT = [Vector((0, -y / 1000.0 - 0.055, z / 1000.0 + 0.070)) for y, z in CENTROIDS]
SPINE_PTS = [CENT[0] - (CENT[1] - CENT[0]) / 2]
SPINE_PTS += [(CENT[i] + CENT[i + 1]) / 2 for i in range(23)]
SPINE_PTS.append(CENT[-1] + (CENT[-1] - CENT[-2]) / 2)

def rest_joints(offset):
    o = Vector(offset)
    joints = {"Pelvis": (o + Vector((0, 0, 0.890)), o + SPINE_PTS[0], None)}
    parent = "Pelvis"
    for i, name in enumerate(SPINE_NAMES):
        joints[name] = (o + SPINE_PTS[i], o + SPINE_PTS[i + 1], parent); parent = name
    joints["Head"] = (o + SPINE_PTS[-1], o + SPINE_PTS[-1] + Vector((0, 0.010, 0.190)), "C1")
    for side, sx in (("L", -1), ("R", 1)):
        shoulder = o + Vector((sx * 0.160, 0.027, 1.380))  # humeral head centre / glenoid
        elbow = o + Vector((sx * 0.225, 0.010, 1.090))
        wrist = o + Vector((sx * 0.250, 0.035, 0.870))
        joints[f"UpperArm_{side}"] = (shoulder, elbow, "T1")
        joints[f"Forearm_{side}"] = (elbow, wrist, f"UpperArm_{side}")
        joints[f"Hand_{side}"] = (wrist, o + Vector((sx * 0.275, 0.075, 0.720)), f"Forearm_{side}")
        hip = o + Vector((sx * 0.088, 0.023, 0.891))  # femoral head centre / acetabulum
        knee = o + Vector((sx * 0.085, 0.035, 0.440))
        ankle = o + Vector((sx * 0.075, 0.025, 0.075))
        joints[f"Thigh_{side}"] = (hip, knee, "Pelvis")
        joints[f"Shin_{side}"] = (knee, ankle, f"Thigh_{side}")
        joints[f"Foot_{side}"] = (ankle, o + Vector((sx * 0.085, 0.200, 0.035)), f"Shin_{side}")
    return joints

def build_armature(collection, prefix, offset):
    joints = rest_joints(offset)
    data = bpy.data.armatures.new(prefix + "_ArmatureData")
    arm = bpy.data.objects.new(prefix + "_Armature", data)
    v1.link_obj(arm, collection)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    edit = {}
    for name, (head, tail, parent) in joints.items():
        eb = data.edit_bones.new(name)
        eb.head, eb.tail, eb.use_connect = head, tail, False
        eb.matrix = v1.orientation_matrix(head, tail - head)
        eb.head, eb.tail = head, tail
        if parent: eb.parent = edit[parent]
        edit[name] = eb
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    return arm, joints

# ------------------------------------------------------------- mesh placement
def add_mesh(collection, name, verts, faces, mat, arm, bone, joints, offset,
             decimate=0.0, hidden=False):
    if not verts or not faces:
        print("EMPTY_MESH", name); return None
    head, tail, _ = joints[bone]
    rest = v1.orientation_matrix(head, tail - head)
    inv = rest.inverted()
    local = [tuple(inv @ (Vector(offset) + v)) for v in verts]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(local, [], faces); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    v1.link_obj(obj, collection)
    if mat: mesh.materials.append(mat)
    for poly in mesh.polygons: poly.use_smooth = True
    if decimate:
        mod = obj.modifiers.new("Decimate", 'DECIMATE'); mod.ratio = decimate
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    v1.parent_to_bone(obj, arm, bone)
    if hidden: obj.hide_viewport = obj.hide_render = True
    return obj

def add_concept(collection, name, archive, concept, mat, arm, bone, joints,
                offset, decimate=0.0, hidden=False):
    verts, faces = concept_mesh(archive, concept)
    return add_mesh(collection, name, verts, faces, mat, arm, bone, joints,
                    offset, decimate, hidden)

def add_sliced(collection, name, archive, concept, mat, arm, joints, offset,
               bands, decimate=0.0, hidden=True):
    """Split a long trunk muscle/cord into z-bands, each rigidly following
    the nearest vertebra so it bends with the spine instead of staying rigid.
    bands: list of (z_min, z_max, bone)."""
    verts, faces = concept_mesh(archive, concept)
    made = []
    for z0, z1, bone in bands:
        keep = [f for f in faces
                if z0 <= sum(verts[i].z for i in f) / 3.0 < z1]
        if not keep: continue
        used = sorted({i for f in keep for i in f})
        remap = {old: new for new, old in enumerate(used)}
        obj = add_mesh(collection, f"{name}_{bone}", [verts[i] for i in used],
                       [tuple(remap[i] for i in f) for f in keep], mat, arm,
                       bone, joints, offset, decimate, hidden)
        if obj: made.append(obj)
    return made

VERTEBRA_CONCEPTS = {
    "L5": "fifth lumbar vertebra", "L4": "fourth lumbar vertebra",
    "L3": "third lumbar vertebra", "L2": "second lumbar vertebra",
    "L1": "first lumbar vertebra",
    "T12": "twelfth thoracic vertebra", "T11": "eleventh thoracic vertebra",
    "T10": "tenth thoracic vertebra", "T9": "ninth thoracic vertebra",
    "T8": "eighth thoracic vertebra", "T7": "seventh thoracic vertebra",
    "T6": "sixth thoracic vertebra", "T5": "fifth thoracic vertebra",
    "T4": "fourth thoracic vertebra", "T3": "third thoracic vertebra",
    "T2": "second thoracic vertebra", "T1": "first thoracic vertebra",
    "C7": "seventh cervical vertebra", "C6": "sixth cervical vertebra",
    "C5": "fifth cervical vertebra", "C4": "fourth cervical vertebra",
    "C3": "third cervical vertebra", "C2": "axis", "C1": "atlas",
}
DISC_CONCEPTS = {
    "L5": "fifth lumbar intervertebral symphysis",
    "L4": "fourth lumbar intervertebral symphysis",
    "L3": "third lumbar intervertebral symphysis",
    "L2": "second lumbar intervertebral symphysis",
    "L1": "first lumbar intervertebral symphysis",
    "T11": "eleventh thoracic intervertebral symphysis",
    "T10": "tenth thoracic intervertebral symphysis",
    "T9": "ninth thoracic intervertebral symphysis",
    "T8": "eighth thoracic intervertebral symphysis",
    "T7": "seventh thoracic intervertebral symphysis",
    "T6": "sixth thoracic intervertebral symphysis",
    "T5": "fifth thoracic intervertebral symphysis",
    "T4": "fourth thoracic intervertebral symphysis",
    "T3": "third thoracic intervertebral symphysis",
    "T2": "second thoracic intervertebral symphysis",
    "T1": "first thoracic intervertebral symphysis",
    "C7": "seventh cervical intervertebral symphysis",
    "C6": "sixth cervical intervertebral symphysis",
    "C5": "fifth cervical intervertebral symphysis",
    "C4": "fourth cervical intervertebral symphysis",
    "C3": "third cervical intervertebral symphysis",
    "C2": "intervertebral disk of axis",
}
RIB_WORDS = ["first", "second", "third", "fourth", "fifth", "sixth",
             "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
HAND_BONES = ["scaphoid", "lunate", "triquetral", "pisiform", "trapezium",
              "trapezoid", "capitate", "hamate",
              "first metacarpal bone", "second metacarpal bone",
              "third metacarpal bone", "fourth metacarpal bone",
              "fifth metacarpal bone"]
FINGERS = ["thumb", "index finger", "middle finger", "ring finger", "little finger"]
FOOT_BONES = ["calcaneus", "talus", "cuboid bone", "medial cuneiform bone",
              "intermediate cuneiform bone", "lateral cuneiform bone",
              "first metatarsal bone", "second metatarsal bone",
              "third metatarsal bone", "fourth metatarsal bone",
              "fifth metatarsal bone"]
TOES = ["big toe", "second toe", "third toe", "fourth toe", "little toe"]

def build_skeleton(collection, prefix, arm, joints, offset):
    dec = 0.34  # web-weight; shape checked in renders
    for name in SPINE_NAMES:
        mat = MAT["lumbar"] if name[0] == "L" else MAT["thoracic"] if name[0] == "T" else MAT["cervical"]
        add_concept(collection, f"{prefix}_{name}_Vertebra", "partof",
                    VERTEBRA_CONCEPTS[name], mat, arm, name, joints, offset, dec)
        if name in DISC_CONCEPTS:
            add_concept(collection, f"{prefix}_{name}_Disc", "partof",
                        DISC_CONCEPTS[name], MAT["disc"], arm, name, joints, offset, dec)
    for i, word in enumerate(RIB_WORDS):
        bone = f"T{i + 1}"
        for side in ("left", "right"):
            add_concept(collection, f"{prefix}_{bone}_Rib_{side[0].upper()}",
                        "partof", f"{side} {word} rib", MAT["rib"], arm, bone,
                        joints, offset, dec)
    add_concept(collection, f"{prefix}_Sternum", "partof", "sternum",
                MAT["bone"], arm, "T4", joints, offset, dec)
    for side in ("left", "right"):
        s = side[0].upper()
        add_concept(collection, f"{prefix}_Clavicle_{s}", "partof",
                    f"{side} clavicle", MAT["bone"], arm, "T1", joints, offset, dec)
        add_concept(collection, f"{prefix}_Scapula_{s}", "partof",
                    f"{side} scapula", MAT["bone"], arm, "T3", joints, offset, dec)
        add_concept(collection, f"{prefix}_HipBone_{s}", "partof",
                    f"{side} hip bone", MAT["pelvis"], arm, "Pelvis", joints, offset, dec)
    add_concept(collection, f"{prefix}_Sacrum", "partof", "sacrum",
                MAT["lumbar"], arm, "Pelvis", joints, offset, dec)
    # Skull excluding the mandible element, then the mandible rotated
    # closed around the TMJ (source pose has the jaw hanging open).
    skull_v, skull_f = [], []
    for fid in PARTOF["skull"]:
        if fid == PARTOF["mandible"][0]:
            continue
        v, f = element_mesh("partof", fid)
        base = len(skull_v); skull_v.extend(v)
        skull_f.extend(tuple(i + base for i in face) for face in f)
    add_mesh(collection, f"{prefix}_Skull", skull_v, skull_f, MAT["skull"],
             arm, "Head", joints, offset, 0.28)
    mand_v, mand_f = concept_mesh("partof", "mandible")
    pivot = Vector((0, 0.035, 1.550)); ang = 0.22
    ca, sa = math.cos(ang), math.sin(ang)
    closed = []
    for v in mand_v:
        dy, dz = v.y - pivot.y, v.z - pivot.z
        closed.append(Vector((v.x, pivot.y + dy * ca - dz * sa,
                              pivot.z + dy * sa + dz * ca)))
    add_mesh(collection, f"{prefix}_Mandible", closed, mand_f, MAT["skull"],
             arm, "Head", joints, offset, 0.28)
    for side in ("left", "right"):
        s = side[0].upper()
        add_concept(collection, f"{prefix}_UpperArm_{s}", "partof",
                    f"{side} humerus", MAT["bone"], arm, f"UpperArm_{s}", joints, offset, dec)
        for bone_name in ("radius", "ulna"):
            add_concept(collection, f"{prefix}_Forearm_{s}_{bone_name}", "partof",
                        f"{side} {bone_name}", MAT["bone"], arm, f"Forearm_{s}", joints, offset, dec)
        hand_v, hand_f = [], []
        concepts = [f"{side} {b}" for b in HAND_BONES]
        concepts += [f"{part} phalanx of {side} {f}"
                     for f in FINGERS for part in ("proximal", "middle", "distal")
                     if not (f == "thumb" and part == "middle")]
        for concept in concepts:
            v, f = concept_mesh("partof", concept)
            base = len(hand_v); hand_v.extend(v)
            hand_f.extend(tuple(i + base for i in face) for face in f)
        add_mesh(collection, f"{prefix}_Hand_{s}", hand_v, hand_f, MAT["bone"],
                 arm, f"Hand_{s}", joints, offset, dec)
        add_concept(collection, f"{prefix}_Thigh_{s}", "partof",
                    f"{side} femur", MAT["bone"], arm, f"Thigh_{s}", joints, offset, dec)
        add_concept(collection, f"{prefix}_Patella_{s}", "partof",
                    f"{side} patella", MAT["bone"], arm, f"Thigh_{s}", joints, offset, dec)
        for bone_name in ("tibia", "fibula"):
            add_concept(collection, f"{prefix}_Shin_{s}_{bone_name}", "partof",
                        f"{side} {bone_name}", MAT["bone"], arm, f"Shin_{s}", joints, offset, dec)
        foot_v, foot_f = [], []
        concepts = [f"{side} {b}" for b in FOOT_BONES]
        concepts.append(f"navicular bone of {side} foot")
        concepts += [f"{part} phalanx of {side} {t}"
                     for t in TOES for part in ("proximal", "middle", "distal")
                     if not (t == "big toe" and part == "middle")]
        for concept in concepts:
            v, f = concept_mesh("partof", concept)
            base = len(foot_v); foot_v.extend(v)
            foot_f.extend(tuple(i + base for i in face) for face in f)
        add_mesh(collection, f"{prefix}_Foot_{s}", foot_v, foot_f, MAT["bone"],
                 arm, f"Foot_{s}", joints, offset, dec)

# (concept template with {side}, parent bone template with {s}, material key)
MUSCLES = [
    ("{side} gluteus maximus", "Thigh_{s}", "muscle"),
    ("{side} gluteus medius", "Pelvis", "muscle"),
    ("{side} gluteus minimus", "Pelvis", "muscle_dark"),
    ("{side} iliacus", "Pelvis", "muscle_dark"),
    ("{side} psoas major", "Pelvis", "muscle_dark"),
    ("{side} tensor fasciae latae", "Thigh_{s}", "muscle"),
    ("{side} sartorius", "Thigh_{s}", "muscle"),
    ("{side} gracilis", "Thigh_{s}", "muscle_dark"),
    ("{side} adductor longus", "Thigh_{s}", "muscle_dark"),
    ("{side} adductor magnus", "Thigh_{s}", "muscle_dark"),
    ("{side} pectineus", "Thigh_{s}", "muscle_dark"),
    ("{side} rectus femoris", "Thigh_{s}", "muscle"),
    ("{side} vastus lateralis", "Thigh_{s}", "muscle"),
    ("{side} vastus medialis", "Thigh_{s}", "muscle"),
    ("{side} vastus intermedius", "Thigh_{s}", "muscle_dark"),
    ("long head of {side} biceps femoris", "Thigh_{s}", "muscle_dark"),
    ("short head of {side} biceps femoris", "Thigh_{s}", "muscle_dark"),
    ("{side} semitendinosus", "Thigh_{s}", "muscle_dark"),
    ("{side} semimembranosus", "Thigh_{s}", "muscle_dark"),
    ("lateral head of {side} gastrocnemius", "Shin_{s}", "muscle"),
    ("medial head of {side} gastrocnemius", "Shin_{s}", "muscle"),
    ("{side} soleus", "Shin_{s}", "muscle_dark"),
    ("{side} tibialis anterior", "Shin_{s}", "muscle"),
    ("{side} tibialis posterior", "Shin_{s}", "muscle_dark"),
    ("{side} fibularis longus", "Shin_{s}", "muscle"),
    ("{side} fibularis brevis", "Shin_{s}", "muscle_dark"),
    ("{side} extensor digitorum longus", "Shin_{s}", "muscle"),
    ("{side} flexor digitorum longus", "Shin_{s}", "muscle_dark"),
    ("{side} popliteus", "Shin_{s}", "muscle_dark"),
    ("acromial part of {side} deltoid", "UpperArm_{s}", "muscle"),
    ("clavicular part of {side} deltoid", "UpperArm_{s}", "muscle"),
    ("spinal part of {side} deltoid", "UpperArm_{s}", "muscle"),
    ("long head of {side} biceps brachii", "UpperArm_{s}", "muscle"),
    ("short head of {side} biceps brachii", "UpperArm_{s}", "muscle"),
    ("long head of {side} triceps brachii", "UpperArm_{s}", "muscle_dark"),
    ("lateral head of {side} triceps brachii", "UpperArm_{s}", "muscle_dark"),
    ("medial head of {side} triceps brachii", "UpperArm_{s}", "muscle_dark"),
    ("{side} brachialis", "UpperArm_{s}", "muscle_dark"),
    ("{side} coracobrachialis", "UpperArm_{s}", "muscle_dark"),
    ("{side} brachioradialis", "Forearm_{s}", "muscle"),
    ("humeral head of {side} pronator teres", "Forearm_{s}", "muscle"),
    ("{side} flexor carpi radialis", "Forearm_{s}", "muscle"),
    ("humeral head of {side} flexor carpi ulnaris", "Forearm_{s}", "muscle_dark"),
    ("{side} extensor carpi radialis longus", "Forearm_{s}", "muscle"),
    ("{side} extensor carpi radialis brevis", "Forearm_{s}", "muscle"),
    ("{side} extensor digitorum", "Forearm_{s}", "muscle_dark"),
    ("{side} pectoralis minor", "T3", "muscle_dark"),
    ("{side} serratus anterior", "T5", "muscle"),
    ("{side} rhomboid major", "T4", "muscle_dark"),
    ("{side} rhomboid minor", "T3", "muscle_dark"),
    ("{side} levator scapulae", "T1", "muscle_dark"),
    ("{side} infraspinatus muscle", "T3", "muscle"),
    ("{side} supraspinatus", "T2", "muscle"),
    ("{side} teres major", "T4", "muscle_dark"),
    ("{side} teres minor", "T3", "muscle_dark"),
    ("ascending part of {side} trapezius", "T6", "muscle"),
    ("transverse part of {side} trapezius", "T3", "muscle"),
    ("descending part of {side} trapezius", "C4", "muscle"),
    ("{side} external oblique", "L2", "muscle"),
]
ERECTOR = ["{side} longissimus thoracis", "{side} iliocostalis lumborum",
           "{side} iliocostalis thoracis", "{side} spinalis thoracis",
           "{side} semispinalis thoracis", "{side} longissimus cervicis",
           "{side} iliocostalis cervicis", "{side} semispinalis cervicis"]

def spine_bands(z_lo=0.80, z_hi=1.56):
    bands = []
    pts = SPINE_PTS
    for i, name in enumerate(SPINE_NAMES):
        bands.append((pts[i].z, pts[i + 1].z, name))
    bands[0] = (z_lo, bands[0][1], bands[0][2])
    bands[-1] = (bands[-1][0], z_hi, bands[-1][2])
    return bands

# Muscle layer removed 2026-12-17 per user instruction (avoid
# misunderstanding/fine-tuning burden). Skeleton + nerve/cord only.
# Set True only if the muscle layer is explicitly requested again.
BUILD_MUSCLES = False

def build_muscles_nerves(collection, prefix, arm, joints, offset):
    if not BUILD_MUSCLES:
        build_nerves(collection, prefix, arm, joints, offset)
        return
    for template, bone_t, mat_key in MUSCLES:
        for side in ("left", "right"):
            s = side[0].upper()
            concept = template.format(side=side)
            label = concept.replace(" ", "_").replace("-", "_")
            add_concept(collection, f"{prefix}_Muscle_{label}", "isa", concept,
                        MAT[mat_key], arm, bone_t.format(s=s), joints, offset,
                        0.31, hidden=True)
    for side in ("left", "right"):
        add_concept(collection, f"{prefix}_Muscle_{side}_pectoralis_major",
                    "partof", f"{side} pectoralis major", MAT["muscle"], arm,
                    "T3", joints, offset, 0.31, hidden=True)
    bands = spine_bands()
    for template in ERECTOR:
        for side in ("left", "right"):
            concept = template.format(side=side)
            label = concept.replace(" ", "_")
            add_sliced(collection, f"{prefix}_Muscle_{label}", "isa", concept,
                       MAT["muscle_dark"], arm, joints, offset, bands, 0.31)
    build_nerves(collection, prefix, arm, joints, offset)

def build_nerves(collection, prefix, arm, joints, offset):
    # Spinal cord: real canal centreline approximated inside the vertebral
    # canal, sliced per vertebra so it follows the curve.
    cord_pts = []
    for i, name in enumerate(SPINE_NAMES):
        c = CENT[i]
        cord_pts.append(Vector((0, c.y - 0.012, c.z)))
    for i, name in enumerate(SPINE_NAMES):
        a = cord_pts[i]
        b = cord_pts[i + 1] if i + 1 < len(cord_pts) else a + Vector((0, 0, 0.02))
        head, tail, _ = joints[name]
        inv = v1.orientation_matrix(head, tail - head).inverted()
        seg = v1.capsule_between(collection, f"{prefix}_Nerve_SpinalCord_{name}",
                                 tuple(inv @ (Vector(offset) + a)),
                                 tuple(inv @ (Vector(offset) + b)),
                                 0.0085, MAT["cord"])
        v1.parent_to_bone(seg, arm, name)
        seg.hide_viewport = seg.hide_render = True
        if name[0] in "LT":
            for sx in (-1, 1):
                root = v1.capsule_between(
                    collection, f"{prefix}_Nerve_Root_{name}_{sx}",
                    tuple(inv @ (Vector(offset) + a)),
                    tuple(inv @ (Vector(offset) + a + Vector((sx * 0.085, 0.030, -0.018)))),
                    0.0035, MAT["nerve"])
                v1.parent_to_bone(root, arm, name)
                root.hide_viewport = root.hide_render = True

def build_character(collection, prefix, offset):
    arm, joints = build_armature(collection, prefix, offset)
    build_skeleton(collection, prefix, arm, joints, offset)
    build_muscles_nerves(collection, prefix, arm, joints, offset)
    box = v1.load_box_mesh(collection, prefix + "_LoadBox")
    kettlebell = v1.kettlebell_mesh(collection, prefix + "_Kettlebell")
    chair = v1.chair_mesh(collection, prefix + "_Chair")
    line = v1.red_line_mesh(collection, prefix + "_NeutralLine")
    line_b = None  # straight neutral rod is a single object
    arrow = v1.arrow_mesh(collection, prefix + "_HipForceArrow")
    return {"prefix": prefix, "offset": Vector(offset), "armature": arm,
            "joints": joints, "box": box, "kettlebell": kettlebell,
            "chair": chair, "ball": None, "line": line, "line_b": line_b,
            "arrow": arrow}

def copy_character(collection, prefix, offset, source):
    """Linked-duplicate the main character (shared mesh data) for compare."""
    arm, joints = build_armature(collection, prefix, offset)
    src_arm = source["armature"]
    for obj in list(src_arm.children):
        dup = obj.copy()  # shares mesh data
        dup.name = prefix + obj.name[len(source["prefix"]):]
        v1.link_obj(dup, collection)
        v1.parent_to_bone(dup, arm, obj.parent_bone)
        dup.hide_viewport, dup.hide_render = obj.hide_viewport, obj.hide_render
    box = v1.load_box_mesh(collection, prefix + "_LoadBox")
    kettlebell = v1.kettlebell_mesh(collection, prefix + "_Kettlebell")
    chair = v1.chair_mesh(collection, prefix + "_Chair")
    line = v1.red_line_mesh(collection, prefix + "_NeutralLine")
    line_b = None  # straight neutral rod is a single object
    arrow = v1.arrow_mesh(collection, prefix + "_HipForceArrow")
    return {"prefix": prefix, "offset": Vector(offset), "armature": arm,
            "joints": joints, "box": box, "kettlebell": kettlebell,
            "chair": chair, "ball": None, "line": line, "line_b": line_b,
            "arrow": arrow}

# --------------------------------------------------------------------- motion
MODES = {
    "SquatLift": {"load": "box", "hip0": (-0.30, 0.46), "hip1": (-0.02, 0.89),
                  "trunk0": 48, "trunk1": 5, "curve0": 0.010, "curve1": 0.003,
                  "neck0": 4, "neck1": 2, "load_y0": 0.25, "load_y1": 0.19, "pronation_deg": 65},
    "Deadlift": {"load": "kettlebell", "hip0": (-0.30, 0.54), "hip1": (-0.02, 0.87),
                 "trunk0": 58, "trunk1": 5, "curve0": 0.010, "curve1": 0.003,
                 "neck0": 8, "neck1": 2, "load_y0": 0.22, "load_y1": 0.13, "stance": "sumo", "pronation_deg": 65},
    "WrongLift": {"load": "box", "hip0": (-0.26, 0.78), "hip1": (-0.02, 0.89),
                  "trunk0": 86, "trunk1": 8, "curve0": 0.170, "curve1": 0.025,
                  "neck0": 26, "neck1": 8, "load_y0": 0.27, "load_y1": 0.19, "pronation_deg": 65},
    # Sit on a chair (seat top z=0.45, chair centre y=-0.24), lean forward,
    # then stand; hands rest on thighs then hang free. No load.
    "SitToStand": {"load": "chair", "hip0": (-0.30, 0.52), "hip1": (-0.02, 0.89),
                   "trunk0": 38, "trunk1": 5, "curve0": 0.020, "curve1": 0.003,
                   "neck0": 6, "neck1": 2, "load_y0": -0.24, "load_y1": -0.24,
                   "hand_mode": "thigh_hang", "pronation_deg": 40},
    # Golfer's lift: single-leg hip hinge, NO chair (teacher's order
    # 2026-12-26; the chair stays only in SitToStand). hip0/trunk0 are
    # the standing start/end, hip1/trunk1 the hinge bottom; pose_points
    # drives t with a sine phase (stand -> hinge -> stand). Right leg
    # supports, left leg extends back in line with the near-horizontal
    # trunk as counterbalance, the support-side (right) hand picks a
    # small kettlebell from the floor and the left arm extends out/back
    # as the opposite balance arm. Trunk ~86 deg + hip height 0.66 is
    # what makes the floor kettlebell actually reachable (arm 0.52 m);
    # pelvis_x1 shifts the pelvis over the support foot and lateral1
    # leans the trunk slightly toward it so the COM projection stays
    # inside the support foot.
    "GolfersLift": {"load": "kettlebell", "hip0": (-0.02, 0.89), "hip1": (-0.19, 0.68),
                    "trunk0": 4, "trunk1": 82, "curve0": 0.003, "curve1": 0.003,
                    "neck0": 2, "neck1": -24, "load_y0": 0.26, "load_y1": 0.26,
                    "kettlebell_pos": (0.17, 0.26, 0.100),
                    "kettlebell_scale": 0.72,
                    "pelvis_x1": 0.090, "lateral0": 0, "lateral1": 9,
                    "support_side": "R", "rear_knee_bend_deg": 15,
                    "hand_mode": "golfers", "pronation_deg": 65},
}
TRUNK_LEN = (SPINE_PTS[-1] - SPINE_PTS[0]).length  # pelvis base to C1 top

def pose_points(char, mode_name, raw_t):
    m = MODES[mode_name]; offset = char["offset"]
    # Golfer's lift returns to standing: sine phase over the lift window.
    t = math.sin(math.pi * v1.clamp(raw_t, 0, 1)) if mode_name == "GolfersLift" \
        else v1.smoothstep(raw_t)
    hip_y = v1.lerp(m["hip0"][0], m["hip1"][0], t)
    hip_z = v1.lerp(m["hip0"][1], m["hip1"][1], t)
    hip_x = v1.lerp(0.0, m.get("pelvis_x1", 0.0), t)
    trunk_deg = v1.lerp(m["trunk0"], m["trunk1"], t)
    trunk = Vector((0, math.sin(math.radians(trunk_deg)), math.cos(math.radians(trunk_deg))))
    pelvis_base = offset + Vector((hip_x, hip_y, hip_z)) + trunk * 0.10
    # Lateral (side-bend) offset: rotate upper-body points around the
    # pelvis base in the X-Z plane; positive degrees lean toward +X (right).
    lateral_deg = v1.lerp(m.get("lateral0", 0), m.get("lateral1", 0), t)
    lat = math.radians(lateral_deg)
    def side_bend(point, weight=1.0):
        if not lat:
            return point
        a = lat * weight
        rel = point - pelvis_base
        ca, sa = math.cos(a), math.sin(a)
        return pelvis_base + Vector((rel.x * ca + rel.z * sa, rel.y,
                                     -rel.x * sa + rel.z * ca))
    pelvis_factor = 0.35 if mode_name == "WrongLift" else 1.0 if mode_name == "GolfersLift" else 0.68
    pelvis_deg = trunk_deg * pelvis_factor
    pelvis_dir = Vector((0, math.sin(math.radians(pelvis_deg)),
                         math.cos(math.radians(pelvis_deg))))
    # Sacrum top follows the pelvis bone; L5 must stay seated on it even
    # when the trunk rotates far more than the pelvis (WrongLift).
    sacrum_top = offset + Vector((hip_x, hip_y, hip_z)) + pelvis_dir * 0.099
    shoulder_center = side_bend(pelvis_base + trunk * (TRUNK_LEN - 0.175))  # refined below
    curve = v1.lerp(m["curve0"], m["curve1"], t)
    dorsal = Vector((0, -math.cos(math.radians(trunk_deg)), math.sin(math.radians(trunk_deg))))
    # Rest spine shape (relative offsets along the trunk) so the natural
    # curves survive; wrong lifting adds a dorsal bow on top.
    rest_dir = (SPINE_PTS[-1] - SPINE_PTS[0]).normalized()
    rest_dorsal = Vector((0, -rest_dir.z, rest_dir.y))
    spine_points = []
    for i in range(25):
        u = i / 24.0
        rel = SPINE_PTS[i] - SPINE_PTS[0]
        along = rel.dot(rest_dir) / TRUNK_LEN
        side = rel.dot(rest_dorsal)
        point = pelvis_base + trunk * (along * TRUNK_LEN) + dorsal * side
        bow = curve * 4.0 * u * (1.0 - u)
        point += dorsal * bow
        # Blend the first third of the spine from the sacrum-anchored
        # position to the trunk curve so L5 never separates from sacrum.
        anchored = sacrum_top + (point - pelvis_base)
        point = anchored.lerp(point, v1.smoothstep(u * 3.0))
        spine_points.append(side_bend(point, u))
    # Flexion droop: rotate spine points around the pelvis base toward
    # forward/down, weighted by height, so a bowed spine carries the
    # shoulders/head down (arc behaviour) instead of lifting them.
    droop = curve * 0.9  # radians at the top; ~8.8 deg for WrongLift
    if droop > 0.001:
        rotated = []
        for i, point in enumerate(spine_points):
            u = i / 24.0
            a = droop * (u ** 1.5)
            rel = point - pelvis_base
            ca, sa = math.cos(a), math.sin(a)
            rotated.append(pelvis_base + Vector((rel.x, rel.y * ca + rel.z * sa,
                                                 -rel.y * sa + rel.z * ca)))
        spine_points = rotated
    # Shoulder anchor follows the bowed/laterally-bent T1 point (where
    # clavicle/scapula meshes sit), not the straight trunk line, so the
    # humeral head stays in the glenoid at large trunk angles.
    t1 = spine_points[SPINE_NAMES.index("T1")]
    shoulder_center = t1.lerp(spine_points[SPINE_NAMES.index("T1") + 1], 0.3) - trunk * 0.060 - dorsal * 0.01
    neck_deg = trunk_deg + math.degrees(droop) + v1.lerp(m["neck0"], m["neck1"], t)
    head_dir = Vector((0, math.sin(math.radians(neck_deg)), math.cos(math.radians(neck_deg))))
    head_top = side_bend(spine_points[-1] + head_dir * 0.19)
    load_t = t ** 0.8
    load_y_t = load_t
    load_y = v1.lerp(m["load_y0"], m["load_y1"], load_y_t)
    load_x = m.get("load_x", 0)
    chair_center = offset + Vector(m.get("chair_pos", (0, -0.24, 0)))
    if m["load"] == "box":
        load_center = offset + Vector((load_x, load_y,
                                       v1.lerp(m.get("load_z0", 0.175), m.get("load_z1", 0.800), load_t)))
        hand_y, hand_z = load_y - 0.03, load_center.z - offset.z + 0.120
    elif m["load"] == "kettlebell" and mode_name == "GolfersLift":
        # Small kettlebell rests on the floor until the hinge bottom
        # (raw_t=0.5), then follows the picking hand back up. Its origin
        # is 0.100 m up at 0.72 scale, so the base sits on the floor and
        # the handle centre is at load_center.z + 0.059.
        load_center = offset + Vector(m["kettlebell_pos"])
        # Wrist behind/above the handle so the palm centre lands on the
        # handle centre and the fingers wrap its front.
        hand_y = m["kettlebell_pos"][1] - 0.045
        hand_z = m["kettlebell_pos"][2] + 0.140
    elif m["load"] == "kettlebell":
        load_center = offset + Vector((load_x, load_y,
                                       v1.lerp(m.get("load_z0", 0.145), m.get("load_z1", 0.700), load_t)))
        # Wrist behind/above the handle centre so the palm (distal to
        # the wrist) sits over the handle, not hooking it with fingers.
        hand_y, hand_z = load_y - 0.060, load_center.z - offset.z + 0.145
    else:  # chair: no hand load; prop stays on the floor behind the sitter
        load_center = chair_center
        hand_y, hand_z = load_y, 0.55
    hand_mode = m.get("hand_mode", "load")
    twists = {}
    pronation = {}
    points = {"Pelvis": (offset + Vector((hip_x, hip_y, hip_z)),
                         offset + Vector((hip_x, hip_y, hip_z)) + pelvis_dir * 0.10),
              "Head": (spine_points[-1], head_top)}
    for i, name in enumerate(SPINE_NAMES):
        points[name] = (spine_points[i], spine_points[i + 1])
    for side_name, sx in (("L", -1), ("R", 1)):
        # Stance widths keep bones out of the load: squat knees out,
        # sumo deadlift wide with hands inside the legs.
        stance = {"SquatLift": (0.260, 0.200, 0.060, 0.200, 0.150),
                  "Deadlift": (0.300, 0.280, 0.070, 0.260, 0.240),
                  "WrongLift": (0.185, 0.150, 0.030, 0.185, 0.150)}.get(
                      mode_name, (0.095, 0.080, 0.010, 0.095, 0.080))
        knee_x = v1.lerp(stance[0], stance[3], t)
        foot_x = v1.lerp(stance[1], stance[4], t)
        toe_out = stance[2]
        ankle_y = -0.04 if mode_name == "WrongLift" else 0.025
        # 3D segment lengths: wide stances spend length on the X axis.
        l_thigh = math.sqrt(max(0.451 ** 2 - (knee_x - 0.088) ** 2, 0.05))
        l_shin = math.sqrt(max(0.368 ** 2 - (knee_x - foot_x) ** 2, 0.05))
        knee = v1.ik_2d((hip_y + 0.023 * math.cos(math.radians(pelvis_deg)),
                         hip_z - 0.023 * math.sin(math.radians(pelvis_deg)) + 0.001),
                        (ankle_y, 0.075), l_thigh, l_shin, 1)
        pelvis_ant = Vector((0, math.cos(math.radians(pelvis_deg)),
                             -math.sin(math.radians(pelvis_deg))))
        hip_joint = (offset + Vector((hip_x + sx * 0.088, hip_y, hip_z))
                     + pelvis_ant * 0.023 + pelvis_dir * 0.001)
        points[f"Thigh_{side_name}"] = (hip_joint,
                                        offset + Vector((sx * knee_x, knee[0], knee[1])))
        points[f"Shin_{side_name}"] = (offset + Vector((sx * knee_x, knee[0], knee[1])),
                                       offset + Vector((sx * foot_x, ankle_y, 0.075)))
        points[f"Foot_{side_name}"] = (offset + Vector((sx * foot_x, ankle_y, 0.075)),
                                       offset + Vector((sx * (foot_x + toe_out), ankle_y + 0.165, 0.035)))
        if mode_name == "GolfersLift":
            # Support (right) leg: foot planted, knee bent from the
            # lowered hip. Rear (left) leg extends back in line with
            # the trunk as counterbalance, knee slightly bent (not
            # locked straight), toe pointed back.
            hip_pt = hip_joint
            if side_name == "R":
                sup_ankle = offset + Vector((0.100, 0.025, 0.075))
                knee2 = v1.ik_2d((hip_joint.y - offset.y, hip_joint.z - offset.z), (0.025, 0.075), 0.451, 0.368, 1)
                points["Thigh_R"] = (hip_pt, offset + Vector((0.130, knee2[0], knee2[1])))
                points["Shin_R"] = (offset + Vector((0.130, knee2[0], knee2[1])), sup_ankle)
                points["Foot_R"] = (sup_ankle, offset + Vector((0.095, 0.190, 0.035)))
            else:
                # Angle blending (not vector lerp): thigh angle from
                # straight-down toward back grows with the hinge, so
                # the shin/knee-bend geometry stays honest at every
                # phase and the toe cannot spear through the floor
                # while the foot is leaving/returning.
                thigh_ang = math.radians(trunk_deg) * t
                thigh_dir = Vector((0, -math.sin(thigh_ang), -math.cos(thigh_ang)))
                # Extra knee bend while placing the foot tucks the toe
                # up clear of the ground; zero standing and at bottom.
                place_bend = 55.0 * math.sin(math.pi * v1.clamp(t / 0.45, 0, 1)) * (1.0 - t)
                bend = math.radians(m.get("rear_knee_bend_deg", 15) * t + place_bend)
                shin_ang = thigh_ang + bend
                shin_dir = Vector((0, -math.sin(shin_ang), -math.cos(shin_ang)))
                knee_pt = hip_pt + thigh_dir * 0.451
                ankle_pt = knee_pt + shin_dir * 0.368
                points["Thigh_L"] = (hip_pt, knee_pt)
                points["Shin_L"] = (knee_pt, ankle_pt)
                # Rear foot: natural plantarflexion (~40 deg from
                # neutral, toes pointing back-down along the leg line),
                # NOT hyper-pointed and NOT dorsiflexed. Plantarflex
                # only once the leg is well back; while placing the
                # foot it stays near flat.
                plantar_dir = Vector((0, math.sin(math.radians(-140)),
                                      math.cos(math.radians(-140))))
                foot_t = v1.smoothstep(v1.clamp((t - 0.65) / 0.35, 0, 1))
                foot_dir = Vector((0, 0.97, -0.24)).normalized().lerp(plantar_dir, foot_t).normalized()
                points["Foot_L"] = (ankle_pt, ankle_pt + foot_dir * 0.170)
        shoulder = shoulder_center + Vector((sx * 0.160 * math.cos(lat), 0.005,
                                            0.010 - sx * 0.160 * math.sin(lat)))
        if mode_name == "GolfersLift" and side_name == "R":
            # Scapular protraction: picking shoulder drops/rolls forward
            # at the hinge bottom so the palm reaches the kettlebell handle.
            shoulder += Vector((0, 0.010, -0.025)) * t
        # Wrist target depends on the hand mode; default grips the load.
        if hand_mode == "thigh_hang":
            # Hands on thighs while seated, hanging free once standing.
            wrist = offset + Vector((sx * v1.lerp(0.13, 0.240, t),
                                     v1.lerp(-0.04, 0.035, t),
                                     v1.lerp(0.55, 0.88, t)))
            elbow_x = 0.235
        elif hand_mode == "golfers" and side_name == "R":
            # Support-side (right) hand picks the kettlebell: hangs by
            # the thigh standing, reaches down so the palm centre is on
            # the handle centre at the hinge bottom.
            wrist = offset + Vector((v1.lerp(0.240, 0.170, t),
                                     v1.lerp(0.040, hand_y, t),
                                     v1.lerp(0.88, hand_z, t)))
            elbow_x = 0.230
        elif hand_mode == "golfers":  # left arm = opposite balance arm
            # Extended out to the left and back, roughly mirroring the
            # rear leg, palm down: frontal-plane balance over the
            # right support foot without any chair to lean on.
            wrist = offset + Vector((v1.lerp(-0.240, -0.340, t),
                                     v1.lerp(0.035, -0.140, t),
                                     v1.lerp(0.90, 0.840, t)))
            elbow_x = 0.300  # placeholder; true 3D IK below
        elif mode_name == "Deadlift":
            # Sumo: hands inside the legs on the kettlebell handle.
            wrist = offset + Vector((sx * 0.085, hand_y, hand_z))
            elbow_x = 0.170
        else:
            wrist = offset + Vector((sx * 0.205, hand_y, hand_z))
            elbow_x = 0.225
        # Reachable wrist: if the grip point is beyond arm length
        # (0.516 m), pull the wrist back along the shoulder line and
        # let the fingers cover the last centimetres to the handle.
        # This is what eliminates the wrist/forearm separation.
        grip = wrist
        reach = wrist - shoulder
        if reach.length > 0.512:
            wrist = shoulder + reach.normalized() * 0.512
        # True segment lengths (upper arm 0.298 from humeral head centre,
        # forearm 0.223) so the
        # forearm tail actually reaches the wrist: no wrist gap.
        elbow_x = min(elbow_x, abs(shoulder.x - offset.x) + 0.060)
        dx1 = abs(elbow_x - abs(shoulder.x - offset.x))
        dx2 = abs(elbow_x - abs(wrist.x - offset.x))
        l1 = math.sqrt(max(0.298 ** 2 - dx1 ** 2, 0.05))
        l2 = math.sqrt(max(0.223 ** 2 - dx2 ** 2, 0.05))
        elbow = v1.ik_2d((shoulder.y - offset.y, shoulder.z - offset.z),
                         (wrist.y - offset.y, wrist.z - offset.z), l1, l2, -1)
        elbow_pt = offset + Vector((sx * elbow_x, elbow[0], elbow[1]))
        if hand_mode == "golfers" and side_name == "L":
            sw = wrist - shoulder
            dist = min(sw.length, 0.298 + 0.223 - 0.001)
            axis = sw.normalized()
            a = (0.298 ** 2 - 0.223 ** 2 + dist ** 2) / (2 * dist)
            h = math.sqrt(max(0.298 ** 2 - a ** 2, 0.0))
            pole = Vector((-0.85, -0.35, -0.55)).normalized()
            perp = (pole - axis * pole.dot(axis)).normalized()
            elbow_pt = shoulder + axis * a + perp * h
        points[f"UpperArm_{side_name}"] = (shoulder, elbow_pt)
        points[f"Forearm_{side_name}"] = (elbow_pt, wrist)
        # Hand direction: along
        # the thigh when seated, hanging/gripping downward otherwise.
        if hand_mode == "thigh_hang":
            hand_dir = Vector((0, v1.lerp(0.145, 0.020, t), v1.lerp(-0.035, -0.150, t)))
        elif hand_mode == "golfers" and side_name == "R":
            # Fingers point down/forward around the kettlebell handle,
            # palm centre on the handle centre.
            hand_dir = Vector((0, v1.lerp(0.020, 0.075, t),
                               v1.lerp(-0.150, -0.130, t)))
        elif hand_mode == "golfers" and side_name == "L":
            # Balance hand continues the forearm line, fingers open;
            # blends from a hanging hand while standing.
            fore_dir = (wrist - elbow_pt).normalized() * 0.150
            hand_dir = Vector((0, 0.020, -0.150)).lerp(fore_dir, t)
        elif m["load"] == "kettlebell":
            # Grip aligned with the forearm so the wrist stays straight.
            hand_dir = (grip - elbow_pt).normalized() * 0.150
        else:
            # Box grip, palm facing in/back like the deadlift: fingers
            # point down and slightly back, hooking the side handle.
            hand_dir = Vector((0, -0.030, -0.147))
        points[f"Hand_{side_name}"] = (wrist - hand_dir.normalized() * 0.015, wrist + hand_dir)
        # True pronation: radius + hand rotate about the ulna axis,
        # ulna stable (applied to the radius/hand meshes in
        # v1.apply_pronation, never a whole-forearm bone twist).
        # Anatomical degrees, + = pronation, both sides same sign.
        pron = m.get("pronation_deg", 0)
        if hand_mode == "golfers" and side_name == "L":
            pron = 35 * t  # palm turns down on the balance arm
        if hand_mode == "thigh_hang":
            pron *= (1.0 - t)  # palms on thighs -> neutral hang
        pronation[side_name] = pron
        if mode_name == "GolfersLift" and side_name == "R":
            # Kettlebell follows the hand once picked (return half,
            # raw_t>0.5): blend from the floor to hanging from the palm,
            # handle centre kept at the palm for the whole return.
            palm = wrist + hand_dir.normalized() * 0.100
            pick = v1.smoothstep((raw_t - 0.5) / 0.12)
            load_center = load_center.lerp(palm + Vector((0, 0.010, -0.100)), pick)
    # Straight red neutral rod (2026-12-18 definition): one rigid
    # dowel anchored tangent to the thoracic kyphosis apex (T6-T8
    # posterior points), direction following the thoracic tangent
    # (T4-T10 chord), fixed length 0.72 m with the anchor 0.34 m
    # from the lower end. Neutral spine: both ends sit close to
    # occiput and sacrum; out of neutral one end moves away. A
    # constrained tilt/offset search keeps it clear of the occiput,
    # sacrum and spinous-process profile points. The viewer
    # recomputes the same rule per frame from the posed meshes.
    head_dorsal = Vector((0, -math.cos(math.radians(neck_deg)),
                          math.sin(math.radians(neck_deg))))
    occiput = side_bend(spine_points[-1] + head_dir * 0.07 + head_dorsal * 0.08)
    pelvis_dorsal = Vector((0, -math.cos(math.radians(pelvis_deg)),
                            math.sin(math.radians(pelvis_deg))))
    sacrum = (offset + Vector((0, hip_y, hip_z))
              + pelvis_dorsal * 0.095 - pelvis_dir * 0.01)
    posterior = [("occiput", occiput), ("sacrum", sacrum)]
    for i, name in enumerate(SPINE_NAMES):
        tangent_i = (spine_points[i + 1] - spine_points[i]).normalized()
        seg_dorsal = Vector((0, -tangent_i.z, tangent_i.y))
        off = 0.050 if name[0] == "L" else 0.045 if name[0] == "T" else 0.030
        posterior.append((name, (spine_points[i] + spine_points[i + 1]) / 2
                          + seg_dorsal * off))
    idx = {n: i for i, n in enumerate(SPINE_NAMES)}
    tangent = (spine_points[idx["T4"]] - spine_points[idx["T10"]]).normalized()
    posterior_dir = Vector((0, -tangent.z, tangent.y)).normalized()
    anchor_name, anchor = max(
        (kv for kv in posterior if kv[0] in ("T6", "T7", "T8")),
        key=lambda kv: kv[1].dot(posterior_dir))
    rod_radius, rod_gap, rod_len, anchor_from_lower = 0.0085, 0.002, 0.72, 0.34
    base_centre = anchor + posterior_dir * (rod_radius + rod_gap)
    def seg_dist(pt, a, b):
        ab = b - a
        u = max(0.0, min(1.0, (pt - a).dot(ab) / ab.length_squared))
        return (pt - (a + ab * u)).length
    best = None
    for tilt_deg in range(-10, 11, 2):
        # Rotate tangent in the sagittal plane about the lateral axis.
        a = math.radians(tilt_deg)
        rod_dir = Vector((0, tangent.y * math.cos(a) - tangent.z * math.sin(a),
                          tangent.y * math.sin(a) + tangent.z * math.cos(a))).normalized()
        for shift in (0.0, 0.004, 0.008, 0.013, 0.020):
            centre = base_centre + posterior_dir * shift
            rod_start = centre - rod_dir * anchor_from_lower
            rod_end = centre + rod_dir * (rod_len - anchor_from_lower)
            min_dist = min(seg_dist(pt, rod_start, rod_end) for _, pt in posterior)
            penetration = max(0.0, rod_radius + rod_gap - 0.0005 - min_dist)
            cost = shift * 2 + abs(tilt_deg) * 0.0015 + penetration * 10
            if best is None or cost < best[0]:
                best = (cost, rod_start, rod_end, tilt_deg, shift, min_dist)
    _, rod_start, rod_end, rod_tilt, rod_shift, rod_clear = best
    contact_name = anchor_name
    theta = math.atan2((rod_end - rod_start).y, (rod_end - rod_start).z)
    return {"t": t, "points": points, "pelvis_base": pelvis_base,
            "neutral_rod": (rod_start, rod_end, contact_name,
                            math.degrees(theta)), "twists": twists,
            "pronation": pronation,
            "shoulder_center": shoulder_center, "trunk_dir": trunk,
            "load_center": load_center, "load_scale": m.get("kettlebell_scale", 1.0),
            "chair_center": chair_center, "chair_rot_z": m.get("chair_rot_z", 0),
            "hip": offset + Vector((hip_x, hip_y, hip_z)), "mode": m}

# Reuse v1 action/environment/export machinery with v2 motion.
v1.MODES = MODES
v1.pose_points = pose_points

def main():
    v1.clear_scene(); v1.make_materials()
    # More realistic bone/muscle shading than the stylised v1 palette.
    tweaks = {
        "bone": (0.87, 0.80, 0.68, 1), "lumbar": (0.88, 0.79, 0.64, 1),
        "thoracic": (0.87, 0.78, 0.65, 1), "cervical": (0.86, 0.79, 0.68, 1),
        "rib": (0.86, 0.79, 0.66, 1), "pelvis": (0.88, 0.80, 0.66, 1),
        "skull": (0.89, 0.82, 0.70, 1), "disc": (0.55, 0.62, 0.68, 1),
        "muscle": (0.55, 0.16, 0.13, 1), "muscle_dark": (0.42, 0.11, 0.10, 1),
    }
    for key, color in tweaks.items():
        bsdf = MAT[key].node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = color
            bsdf.inputs["Roughness"].default_value = 0.55
    main_scene = bpy.context.scene; main_scene.name = "SpineLifting_Main"
    main_collection = bpy.data.collections.new("Main_Character")
    main_scene.collection.children.link(main_collection)
    compare_collection = bpy.data.collections.new("Compare_Characters")
    char = build_character(main_collection, "Skeleton", (0, 0, 0))
    print("MAIN_OBJECTS", len(main_collection.all_objects))
    main_cameras = v1.build_environment(main_collection, "Main", [
        ("Camera_Side", (3.35, 0.05, 0.95), (0, 0.02, 0.82), 52),
        ("Camera_Front", (0.0, 3.55, 1.00), (0, 0.0, 0.82), 52),
        ("Camera_Perspective", (2.45, 2.65, 1.65), (0, 0.02, 0.80), 50),
    ])
    v1.setup_scene(main_scene, main_collection, main_cameras["Camera_Perspective"])
    bpy.context.window.scene = main_scene
    v1.create_actions(char)
    compare_scene = bpy.data.scenes.new("SpineLifting_Compare")
    compare_scene.collection.children.link(compare_collection)
    bpy.context.window.scene = compare_scene
    correct = copy_character(compare_collection, "Correct", (0, -0.88, 0), char)
    wrong = copy_character(compare_collection, "Wrong", (0, 0.88, 0), char)
    compare_cameras = v1.build_environment(compare_collection, "Compare", [
        ("Camera_CompareSide", (4.15, 0.0, 0.98), (0, 0.0, 0.80), 46),
        ("Camera_ComparePerspective", (3.15, 2.75, 1.70), (0, 0.0, 0.78), 46),
    ])
    v1.setup_scene(compare_scene, compare_collection, compare_cameras["Camera_CompareSide"])
    bpy.context.window.scene = compare_scene
    v1.apply_pose(correct, "SquatLift", 0.45)
    v1.apply_pose(wrong, "WrongLift", 0.45)
    main_scene["project"] = "Blender true-3D remake of the 2021 lifting-posture skeleton series (realistic v2)"
    main_scene["actions"] = "SquatLift, Deadlift, WrongLift, SitToStand, GolfersLift; 121 frames at 24 fps"
    main_scene["model_note"] = ("Anatomical meshes from BodyParts3D (CC BY 4.0), "
                                "rigidly rigged per segment; teaching model, not clinical")
    blend_path = os.path.join(ROOT, "spine_lifting_3d.blend")
    bpy.context.window.scene = main_scene
    v1.select_action_set(char, "SquatLift"); main_scene.frame_set(49)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path); print("SAVED", blend_path)
    for mode_name, frame, camera_name, filename in ([] if os.environ.get("SKIP_RENDERS") else [
            ("SquatLift", 49, "Camera_Side", "squat_mid_side.png"),
            ("SquatLift", 49, "Camera_Perspective", "squat_mid_perspective.png"),
            ("SquatLift", 97, "Camera_Front", "squat_finish_front.png"),
            ("Deadlift", 49, "Camera_Side", "deadlift_mid_side.png"),
            ("WrongLift", 49, "Camera_Side", "wrong_mid_side.png"),
            ("SitToStand", 37, "Camera_Side", "sit_to_stand_mid_side.png"),
            ("GolfersLift", 49, "Camera_Side", "golfers_mid_side.png")]):
        v1.select_action_set(char, mode_name)
        v1.render_scene(main_scene, main_cameras[camera_name],
                        os.path.join(RENDER_DIR, filename), frame=frame)
    if not os.environ.get("SKIP_RENDERS"):
        v1.render_scene(compare_scene, compare_cameras["Camera_CompareSide"],
                        os.path.join(RENDER_DIR, "compare_side.png"), frame=1)
    # Nerve-layer preview: unhide nerves for one render.
    bpy.context.window.scene = main_scene
    v1.select_action_set(char, "Deadlift"); main_scene.frame_set(49)
    for obj in main_collection.all_objects:
        if "_Nerve_" in obj.name:
            obj.hide_render = False
    if not os.environ.get("SKIP_RENDERS"):
        v1.render_scene(main_scene, main_cameras["Camera_Perspective"],
                        os.path.join(RENDER_DIR, "nerve_layer_perspective.png"), frame=49)
    for obj in main_collection.all_objects:
        if "_Nerve_" in obj.name:
            obj.hide_render = True
    # GLB export (same recipe as v1).
    v1.select_action_set(char, "SquatLift"); main_scene.frame_set(49)
    hidden_states = {o.name: o.hide_viewport for o in main_collection.all_objects}
    for obj in main_collection.all_objects:
        if "_Nerve_" in obj.name or obj.name.endswith(("LoadBox", "Kettlebell", "Chair", "HipForceArrow")):
            obj.hide_viewport = False; obj.hide_render = False
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = char["armature"]
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.collection == main_collection:
            bpy.context.view_layer.active_layer_collection = lc
    bpy.ops.object.select_all(action='DESELECT')
    for obj in main_collection.all_objects:
        if not obj.name.startswith("Main_Grid") and not obj.name.startswith("Main_Backdrop") and obj.name != "Main_Ground":
            obj.select_set(True)
    glb_path = os.path.join(EXPORT_DIR, "spine_lifting_3d.glb")
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB',
        use_selection=True, export_apply=True, export_yup=True,
        export_animations=True, export_animation_mode='NLA_TRACKS',
        export_frame_range=False, export_force_sampling=True,
        export_skins=True, export_morph=False)
    print("EXPORTED", glb_path)
    v1.fix_glb_scene_roots(glb_path)
    with open(os.path.join(EXPORT_DIR, "motion_params.json"), "w", encoding="utf-8") as fh:
        json.dump({"fps": 24, "frames": 121, "lift_frames": [1, 97],
                   "model": "BodyParts3D CC BY 4.0 anatomical meshes, rigid per-segment rig; skeleton + nerve/cord layer only (muscle layer removed)",
                   "modes": MODES}, fh, ensure_ascii=False, indent=2)
    for obj in main_collection.all_objects:
        obj.hide_viewport = hidden_states[obj.name]
        if "_Nerve_" in obj.name:
            obj.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("DONE", blend_path, glb_path)

if __name__ == "__main__":
    main()
