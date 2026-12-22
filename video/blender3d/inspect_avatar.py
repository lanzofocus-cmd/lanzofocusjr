"""Print what a Rocketbox FBX contains (objects, bones, materials, face shapes).  python -I inspect_avatar.py file.fbx"""
import sys, bpy, addon_utils, mathutils
addon_utils.enable("io_scene_fbx")
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("io_scene_fbx")
bpy.ops.import_scene.fbx(filepath=sys.argv[-1], use_anim=False)
for o in bpy.context.scene.objects:
    print(o.type, o.name, "scale", tuple(round(s, 4) for s in o.scale), "rot", tuple(round(r, 2) for r in o.rotation_euler))
    if o.type == "MESH":
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
        print("  verts", len(o.data.vertices), "bbox", [round(x, 3) for x in mn], [round(x, 3) for x in mx])
        print("  materials", [m.name for m in o.data.materials])
        if o.data.shape_keys:
            keys = [k.name for k in o.data.shape_keys.key_blocks]
            print("  shape keys", len(keys), keys[:80])
    if o.type == "ARMATURE":
        for b in o.data.bones:
            if b.name.count(" ") <= 4 and not any(s in b.name for s in ("Finger", "Toe")):
                h = o.matrix_world @ b.head_local; print("  bone", b.name, "parent", b.parent.name if b.parent else None, [round(x, 3) for x in h])
for m in bpy.data.materials:
    print("MAT", m.name, [n.image.name + " " + str(n.image.size[:]) for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image] if m.use_nodes else "")
