"""The cow from her side, for the papercut, the painting and the stove tiles. Writes build/chalet/cow.png."""

import math
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from kit import *

reset()
bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "alps" / "cow.glb"))
scene = bpy.context.scene
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
low, high = (Vector(map(pick, zip(*points))) for pick in (min, max))
middle, long = (low + high) / 2, max(high - low)
world = scene.world = bpy.data.worlds.new("even")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.6
light("SUN", (0, 0, 0), 2.5, rot=(50, 0, 60))
eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(eye)
scene.camera, eye.data.type, eye.data.ortho_scale = eye, "ORTHO", long * 1.04
eye.data.clip_end = long * 10
eye.location = middle + Vector((long * 3, 0, 0))
eye.rotation_euler = (math.radians(90), 0, math.radians(90))
scene.render.engine, scene.cycles.samples, scene.render.film_transparent = "CYCLES", 48, True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 900, 560
scene.render.filepath = str(BUILD / "chalet" / "cow.png")
bpy.ops.render.render(write_still=True)
