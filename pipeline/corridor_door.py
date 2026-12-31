"""Shared handling of door leaves that must rotate about their hinge."""

import bpy
from bake import project_uvs


def join_leaf(objects, name, hinge):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for index, obj in enumerate(objects):
        if not obj.get("keep_uv"):
            project_uvs(obj, index)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    leaf = bpy.context.view_layer.objects.active
    leaf.name = leaf.data.name = name
    leaf["keep_uv"] = True
    bpy.context.scene.cursor.location = hinge
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    return leaf
