import bpy
import os
import sys

ROOT = os.path.expanduser("~/workspace/blender/spine-lifting-3d")
blend_path = os.path.join(ROOT, "spine_lifting_3d.blend")
glb_path = os.path.join(ROOT, "exports", "spine_lifting_3d.glb")

print("VALIDATE_BLEND", blend_path)
print("SCENES", [scene.name for scene in bpy.data.scenes])
print("OBJECTS", len(bpy.data.objects))
print("MESHES", len([o for o in bpy.data.objects if o.type == 'MESH']))
print("ARMATURES", [(o.name, len(o.data.bones)) for o in bpy.data.objects if o.type == 'ARMATURE'])
print("ACTIONS", sorted(action.name for action in bpy.data.actions))
for required in ("Skeleton_Armature", "Skeleton_L5_Vertebra", "Skeleton_T1_Vertebra", "Skeleton_C1_Vertebra",
                 "Skeleton_HipBone_L", "Skeleton_Sacrum", "Skeleton_Skull", "Skeleton_LoadBox", "Skeleton_Kettlebell",
                 "Skeleton_Chair", "Skeleton_Ball", "Skeleton_NeutralLine", "Skeleton_HipForceArrow"):
    obj = bpy.data.objects.get(required)
    print("REQUIRED", required, bool(obj), obj.type if obj else None)
arm = bpy.data.objects.get("Skeleton_Armature")
if arm:
    print("BONES", [bone.name for bone in arm.data.bones])
    print("VERTEBRA_BONES", len([b for b in arm.data.bones if b.name[0] in 'LTC' and b.name[1:].isdigit()]))

# Import the GLB into a clean scene to prove it loads and carries animation.
scene = bpy.data.scenes.new("GLB_Validation")
bpy.context.window.scene = scene
before_actions = set(a.name for a in bpy.data.actions)
bpy.ops.import_scene.gltf(filepath=glb_path)
print("GLB_OBJECTS", len(scene.objects))
print("GLB_MESHES", len([o for o in scene.objects if o.type == 'MESH']))
print("GLB_ARMATURES", [(o.name, len(o.data.bones)) for o in scene.objects if o.type == 'ARMATURE'])
print("GLB_NEW_ACTIONS", sorted(set(a.name for a in bpy.data.actions) - before_actions))
print("GLB_SIZE", os.path.getsize(glb_path))
print("VALIDATION_DONE")
