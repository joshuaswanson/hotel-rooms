"""Two light cars for the road past the diner, coloured point by point, each a metre-true body that faces along +x."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
import disco_things
from bake import BUILD
from diner_things import extent
from kit import *

PAINT = {"coupe": (0.42, 0.012, 0.018), "saloon": (0.05, 0.10, 0.26)}
DARK, GLASS, CHROME = (0.012, 0.012, 0.014), (0.02, 0.025, 0.035), (0.35, 0.35, 0.36)


def colour(name, material):
    label = material.name.lower()
    for words, tint in ((("glass", "window"), GLASS), (("rubber", "tire", "tyre", "plastic", "under", "interior", "black", "steel"), DARK), (("chrom", "alumin", "wheel", "rim", "disc"), CHROME), (("tail", "stop"), (0.5, 0.01, 0.01)), (("head", "fog", "reflector"), (0.7, 0.7, 0.66))):
        if any(word in label for word in words):
            return tint
    return PAINT[name]


def car(name, source, turn, faces):
    objects = [o for o in disco_things.borrowed(source, Matrix.Rotation(math.radians(turn), 4, "Z")) if o.data.materials]
    low, high = extent(objects)
    scale = 4.4 / (high.x - low.x)
    lay = Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)))
    total = sum(len(o.data.polygons) for o in objects)
    paint = bpy.data.materials.new(f"traffic_{name}")
    for obj in objects:
        obj.matrix_world = lay @ obj.matrix_world
        bpy.context.view_layer.objects.active = obj
        if total > faces:
            obj.modifiers.new("less", "DECIMATE").ratio = faces / total
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.ops.object.modifier_apply(modifier="less")
        mesh = obj.data
        tints = [colour(name, m) for m in mesh.materials]
        layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for polygon in mesh.polygons:
            for k in polygon.loop_indices:
                layer.data[k].color = (*tints[polygon.material_index], 1)
        for uv in list(mesh.uv_layers):
            mesh.uv_layers.remove(uv)
        for other in [a.name for a in mesh.color_attributes if a.name != "Color"]:
            mesh.color_attributes.remove(mesh.color_attributes[other])
        mesh.color_attributes.active_color = mesh.color_attributes["Color"]
        mesh.color_attributes.render_color_index = 0
        mesh.materials.clear()
        mesh.materials.append(paint)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    whole.name = whole.data.name = name
    print("@@", name, len(whole.data.polygons), [round(x, 2) for x in (*extent([whole])[0], *extent([whole])[1])])


reset()
disco_things.DISCO = ROOT / "assets" / "diner"
car("coupe", "testarossa", 90, 9000), car("saloon", "saloon", 90, 9000)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "traffic.glb"), use_selection=False, export_format="GLB", export_vertex_color="ACTIVE", export_all_vertex_colors=False)
