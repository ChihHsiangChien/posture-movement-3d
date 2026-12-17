import bpy
import os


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
    gltf['scenes'] = [main_scene]
    gltf['scene'] = 0
    encoded = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    encoded += b' ' * ((4 - len(encoded) % 4) % 4)
    rest = data[20+json_len:]
    out = data[:12] + struct.pack('<I', len(encoded)) + b'JSON' + encoded + rest
    out = out[:8] + struct.pack('<I', len(out)) + out[12:]
    open(path, 'wb').write(out)
    print('GLB_SCENE_ROOTS', roots)

ROOT = os.path.expanduser("~/workspace/blender/spine-lifting-3d")
scene = bpy.data.scenes["SpineLifting_Main"]
bpy.context.window.scene = scene
scene.frame_set(49)
# The glTF exporter drops objects whose hide_viewport channel is true on
# frame 1 (kettlebell, hip arrow). Visibility is handled by hide_render in
# Blender and by node toggles in Three.js, so remove those channels.
for action in bpy.data.actions:
    for fc in list(action.fcurves):
        if fc.data_path == "hide_viewport":
            action.fcurves.remove(fc)
collection = bpy.data.collections["Main_Character"]
objects = [obj for obj in collection.all_objects if obj]
hidden = {obj.name: (obj.hide_viewport, obj.hide_render) for obj in objects}
for obj in objects:
    if "_Nerve_" in obj.name or obj.name.endswith(("LoadBox", "Kettlebell", "Chair", "HipForceArrow")):
        obj.hide_viewport = False
        obj.hide_render = False
bpy.context.view_layer.update()
bpy.context.view_layer.objects.active = bpy.data.objects["Skeleton_Armature"]
for layer_collection in bpy.context.view_layer.layer_collection.children:
    if layer_collection.collection == collection:
        bpy.context.view_layer.active_layer_collection = layer_collection
bpy.ops.object.select_all(action='DESELECT')
for obj in objects:
    if not obj.name.startswith("Main_Grid") and not obj.name.startswith("Main_Backdrop") and obj.name != "Main_Ground":
        obj.select_set(True)
glb_path = os.path.join(ROOT, "exports", "spine_lifting_3d.glb")
bpy.ops.export_scene.gltf(
    filepath=glb_path, export_format='GLB', use_selection=True,
    export_apply=True, export_yup=True, export_animations=True,
    export_animation_mode='NLA_TRACKS', export_frame_range=False,
    export_force_sampling=True, export_skins=True, export_morph=False,
    # Do NOT optimize away constant channels: per-mode constants differ
    # (chair position in SitToStand vs GolfersLift, constant pronation
    # of radius/hand meshes). Optimizing baked one mode's constant into
    # the node rest transform and lost the others.
    export_optimize_animation_size=False,
    export_optimize_animation_keep_anim_object=True,
)
for obj in objects:
    obj.hide_viewport, obj.hide_render = hidden[obj.name]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "spine_lifting_3d.blend"))
fix_glb_scene_roots(glb_path)
print("EXPORTED", glb_path)
