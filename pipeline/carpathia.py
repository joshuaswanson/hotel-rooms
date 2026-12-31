"""What there is to see from the Count's balcony that needs a model: a castle on the crag across the gorge, and a bat with its wings spread."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import disco_things
from bake import export, join
from diner_things import extent
from kit import *

reset()
disco_things.DISCO = ROOT / "assets" / "castle"


def fetched(name, ratio):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(disco_things.DISCO / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    for rig in [o for o in fresh if o.type == "ARMATURE"]:
        rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    graph, kept = bpy.context.evaluated_depsgraph_get(), []
    for obj in [o for o in fresh if o.type == "MESH" and o.data.materials]:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        copy = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(copy)
        copy.matrix_world = obj.matrix_world
        ignore_vertex_colours(mesh.materials[0])
        while mesh.color_attributes:
            mesh.color_attributes.remove(mesh.color_attributes[0])
        copy.modifiers.new("thin", "DECIMATE").ratio = ratio
        kept.append(copy)
    for obj in fresh:
        bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in kept:
        obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        obj.modifiers.clear()
    return join(kept, name)


def brought_to(obj, size, axis, footed):
    """Its middle, or the middle of its foot, at the origin, and `size` metres along one axis."""
    low, high = extent([obj])
    middle = (low + high) / 2
    if footed:
        middle.z = low.z
    obj.data.transform(Matrix.Scale(size / (high - low)[axis], 4) @ Matrix.Translation(-middle))


bran, bat = fetched("bran", 0.34), fetched("bat", 0.45)
brought_to(bran, 60, 2, True), brought_to(bat, 1, 0, False)
print("@@", {o.name: (len(o.data.polygons), [round(x, 2) for x in extent([o])[1] - extent([o])[0]]) for o in (bran, bat)})
export("carpathia", [bran, bat])
