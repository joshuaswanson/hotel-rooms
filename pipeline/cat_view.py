"""Photographs the cat looking over the shelf: one full portrait, then blinks and ear flicks as cut-outs."""

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kitchen
import shelf
from bake import use_gpu
from cat import Cat
from kit import *

DRAFT = os.environ.get("DRAFT") == "1"
SIZE, SAMPLES = (640, 40) if DRAFT else (2048, 150)
GROWTH = 2.05
FRAME = 2.45
CENTRE = Vector((-0.75, 0.0, 1.13))
STAND = Vector((16.0, 1.0, 1.15))
CAMERA = Vector((9.2, 0.7, 1.75))
EYES = (0.28, 0.40, 0.72, 0.60)
EARS = ((0.20, 0.62, 0.52, 0.98), (0.48, 0.62, 0.80, 0.98))
POSES = {
    "base": (0.0, (0.0, 0.0), (0, 0, 1, 1)),
    "blink1": (0.38, (0.0, 0.0), EYES),
    "blink2": (0.72, (0.0, 0.0), EYES),
    "blink3": (1.0, (0.0, 0.0), EYES),
    "left1": (0.0, (0.0, 0.32), EARS[0]),
    "left2": (0.0, (0.0, 0.7), EARS[0]),
    "right1": (0.0, (0.32, 0.0), EARS[1]),
    "right2": (0.0, (0.7, 0.0), EARS[1]),
}


def eye_chart():
    """Material that writes the direction of the eyeball's surface instead of its colour."""
    mat = bpy.data.materials.new("eye_chart")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output, glow = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    place_, scale, shift = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeVectorMath")
    split, join = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
    scale.operation, scale.inputs[1].default_value = "MULTIPLY", (0.5, 0.5, 0.5)
    shift.operation, shift.inputs[1].default_value = "ADD", (0.5, 0.5, 0.5)
    links.new(place_.outputs["Normal"], scale.inputs[0])
    links.new(scale.outputs[0], shift.inputs[0])
    links.new(shift.outputs[0], split.inputs[0])
    links.new(split.outputs["Y"], join.inputs["X"])
    links.new(split.outputs["Z"], join.inputs["Y"])
    join.inputs["Z"].default_value = 1
    links.new(join.outputs[0], glow.inputs["Color"])
    links.new(glow.outputs[0], output.inputs["Surface"])
    return mat


def blackout():
    mat = bpy.data.materials.new("blackout")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output, glow = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0, 0, 0, 1)
    mat.node_tree.links.new(glow.outputs[0], output.inputs["Surface"])
    return mat


reset()
scene = bpy.context.scene
kitchen.build(proxy=True)
shelf.build(proxy=True)
for obj in bpy.data.objects:
    obj.visible_camera = False
use_gpu()
matrix = Matrix.Translation(STAND) @ Matrix.Rotation(math.atan2(STAND.y - CAMERA.y, STAND.x - CAMERA.x), 4, "Z") @ Matrix.Scale(GROWTH, 4) @ Matrix.Translation(-CENTRE)
camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(camera)
camera.location = CAMERA
camera.rotation_euler = (STAND - CAMERA).to_track_quat("-Z", "Y").to_euler()
camera.data.angle = 2 * math.atan(FRAME * GROWTH / 2 / (STAND - CAMERA).length)
scene.camera = camera
render, cycles = scene.render, scene.cycles
render.resolution_x = render.resolution_y = SIZE
render.film_transparent = True
render.use_crop_to_border = True
render.image_settings.media_type = "MULTI_LAYER_IMAGE"
render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
render.image_settings.color_depth = "16"
bpy.context.view_layer.use_pass_z = True
cycles.use_denoising = True
cycles.max_bounces = 14
cycles.transmission_bounces = 12
cycles.sample_clamp_indirect = 8
out = BUILD / "cat"
out.mkdir(parents=True, exist_ok=True)
cat = Cat()
regions = {}
for name in os.environ.get("POSES", " ".join(POSES)).split():
    started = time.time()
    blink, ears, border = POSES[name]
    parts = cat.build(matrix, blink, ears)
    render.use_border = name != "base"
    render.border_min_x, render.border_min_y, render.border_max_x, render.border_max_y = border
    cycles.samples = SAMPLES
    render.filepath = str(out / f"{name}.exr")
    bpy.ops.render.render(write_still=True)
    if name == "base" or name.startswith("blink"):
        chart, dark = eye_chart(), blackout()
        for part in parts:
            part.data.materials.clear()
            part.data.materials.append(chart if part.name.startswith("cat_eye") else dark)
        cycles.samples, cycles.use_denoising = 32, False
        render.filepath = str(out / f"{name}_eyes.exr")
        bpy.ops.render.render(write_still=True)
        cycles.use_denoising = True
    for part in parts:
        bpy.data.objects.remove(part)
    print(f"@@ cat {name} {time.time() - started:.0f}s", flush=True)
(out / "poses.json").write_text(json.dumps({"frame": FRAME * GROWTH, "regions": {k: v[2] for k, v in POSES.items()}, "eyes": [[(c[1] - CENTRE[1]) / FRAME, (c[2] - CENTRE[2]) / FRAME, r / FRAME] for c, r in cat.eyes]}))
