"""Paint eight conifers from the side, from above and from in between, for a forest that is looked down upon."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import use_gpu
from kit import *

OUT = ROOT / "build" / "conifers"
RISES, WIDE, HIGH = (0, 22, 45, 67, 90), 256, 512

reset()
scene = bpy.context.scene


def specimens(asset):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / asset / f"{asset}.gltf"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kinds = {}
    for obj in fresh:
        if obj.type == "MESH":
            kinds.setdefault(obj.name.split("_LOD")[0][-1], []).append((obj.data, obj.matrix_world.copy()))
    for obj in fresh:
        bpy.data.objects.remove(obj)
    found = []
    for letter in sorted(kinds):
        corners = [m @ v.co for d, m in kinds[letter] for v in d.vertices if v.co.z < 1.0]
        foot = sum(corners, Vector()) / len(corners)
        found.append([(d, Matrix.Translation((-foot.x, -foot.y, 0)) @ m) for d, m in kinds[letter]])
    return found


def slimmed(parts, slim, again=None):
    """Drawn in towards the trunk, and with a second set of boughs turned by `again` degrees."""
    turns = [Matrix()] if again is None else [Matrix(), Matrix.Diagonal((0.92, 0.92, 0.97, 1)) @ Matrix.Rotation(math.radians(again), 4, "Z")]
    return [(d, Matrix.Diagonal((slim, slim, 1, 1)) @ turn @ m) for turn in turns for d, m in parts]


firs, young = specimens("fir_tree_01"), specimens("fir_sapling_medium")
KINDS = [slimmed(young[0], 0.42, 105), slimmed(young[1], 0.44, 75), slimmed(young[2], 0.40, 130), slimmed(young[0], 0.32, 200), slimmed(young[1], 0.56, 160), slimmed(young[2], 0.50, 60), slimmed(firs[1], 0.5, 90), slimmed(firs[2], 0.6)]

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
scene.cycles.samples = 48
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 4
scene.cycles.transparent_max_bounces = 24
OUT.mkdir(parents=True, exist_ok=True)

for index, parts in enumerate(KINDS):
    placed = []
    for data, matrix in parts:
        obj = bpy.data.objects.new("tree", data)
        scene.collection.objects.link(obj)
        obj.matrix_world = matrix
        placed.append(obj)
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in placed for c in o.bound_box]
    tall = max(c.z for c in corners)
    print(f"@@ conifer {index}: {tall:.1f} m tall, {max(math.hypot(c.x, c.y) for c in corners):.1f} m out", flush=True)
    camera.data.ortho_scale = tall * 1.04
    middle = Vector((0, 0, tall / 2))
    for step, rise in enumerate(RISES):
        a = math.radians(rise)
        camera.location = middle + Vector((0, -math.cos(a), math.sin(a))) * 60
        camera.rotation_euler = (math.pi / 2 - a, 0, 0)
        render.filepath = str(OUT / f"{index}_{step}.exr")
        bpy.ops.render.render(write_still=True)
    for obj in placed:
        bpy.data.objects.remove(obj)
