"""Paint each kind of tree beside the railway from four sides: colour, cover and which way its surface faces."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import use_gpu
from kit import *

OUT = ROOT / "build" / "spruces"
SIDES, WIDE, HIGH = 4, 600, 1000

reset()
scene = bpy.context.scene


def specimens(asset, spacing):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / asset / f"{asset}.gltf"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kinds = {}
    for obj in fresh:
        if obj.type == "MESH":
            letter = obj.name.split("_LOD")[0][-1]
            kinds.setdefault(letter, []).append((obj.data, Matrix.Translation((-spacing[letter], 0, 0)) @ obj.matrix_world.copy()))
    for obj in fresh:
        bpy.data.objects.remove(obj)
    return [kinds[letter] for letter in sorted(kinds)]


firs = specimens("fir_tree_01", {"a": 0.0, "b": 6.2, "c": 12.4})
saplings = specimens("fir_sapling_medium", {"a": 0.0, "b": 5.1, "c": 10.1})
bare = [[part for part in firs[2] if "twig" not in part[0].materials[0].name]]
KINDS = [(firs[0], 1.0), (firs[1], 1.0), (firs[2], 1.0), (bare[0], 1.0), (saplings[0], 1.0)]

world = bpy.data.worlds.new("white")
scene.world = world
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (1, 1, 1, 1)
use_gpu()
camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
render = scene.render
render.film_transparent = True
render.resolution_x, render.resolution_y = WIDE, HIGH
render.image_settings.media_type = "MULTI_LAYER_IMAGE"
render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
render.image_settings.color_depth = "16"
bpy.context.view_layer.use_pass_normal = True
scene.cycles.samples = 32
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 4
scene.cycles.transparent_max_bounces = 24
OUT.mkdir(parents=True, exist_ok=True)

for index, (parts, _) in enumerate(KINDS):
    placed = []
    for data, matrix in parts:
        obj = bpy.data.objects.new("tree", data)
        scene.collection.objects.link(obj)
        obj.matrix_world = matrix
        placed.append(obj)
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in placed for c in o.bound_box]
    tall = max(c.z for c in corners)
    girth = max(math.hypot(c.x, c.y) for c in corners)
    print(f"@@ tree {index}: {tall:.1f} m tall, {girth:.1f} m out", flush=True)
    span_ = max(tall * 1.02, 2 * girth * HIGH / WIDE)
    camera.data.ortho_scale = span_
    for side in range(SIDES):
        turn = side / SIDES * math.tau
        camera.location = (60 * math.sin(turn), -60 * math.cos(turn), span_ / 2)
        camera.rotation_euler = (math.pi / 2, 0, turn)
        render.filepath = str(OUT / f"{index}_{side}.exr")
        bpy.ops.render.render(write_still=True)
    for obj in placed:
        bpy.data.objects.remove(obj)
