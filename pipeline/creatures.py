"""Normalise marine animals: nose along -Y, centred, true length in metres, one mesh each."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from bake import select
from kit import *

LIBRARY = Path("/Users/joshua/Developer/3d-models/downloaded")
ANIMALS = {
    "great_white": ("great-white-shark/great-white-shark.glb", 4.6, 2048),
    "dolphin": ("dolphin/dolphin.glb", 2.6, 512),
    "manta": ("manta-ray/manta-ray.glb", 4.2, 2048),
    "blue_tang": ("blue-tang/blue-tang.glb", 0.27, 512),
    "clownfish": ("clownfish/clownfish.glb", 0.12, 512),
    "sheephead": ("california-sheephead/california-sheephead.glb", 0.6, 512),
    "pufferfish": ("pufferfish/pufferfish.glb", 0.32, 512),
    "starfish": ("starfish/starfish.glb", 0.28, 512),
    "wreck": ("rusted-vessel/rusted-vessel.glb", 30.0, 2048),
}
BACKWARDS = {"dolphin"}
UPRIGHT = {"starfish", "wreck"}

reset()
finished = []
for name, (path, length, texture) in ANIMALS.items():
    before = set(bpy.data.objects)
    source = str(LIBRARY / path)
    bpy.ops.import_scene.gltf(filepath=source)
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    parts = [o for o in fresh if o.type == "MESH" and not o.name.startswith(("Icosphere", "Cornea", "Barbs"))]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    solid = []
    for obj in parts:
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
        copy = bpy.data.objects.new(name, mesh)
        copy.matrix_world = obj.matrix_world
        bpy.context.scene.collection.objects.link(copy)
        mesh.uv_layers[0].name = "UVMap"
        while len(mesh.uv_layers) > 1:
            mesh.uv_layers.remove(mesh.uv_layers[-1])
        solid.append(copy)
    for obj in fresh:
        bpy.data.objects.remove(obj)
    select(solid)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(solid) > 1:
        bpy.ops.object.join()
    animal = bpy.context.view_layer.objects.active
    animal.name = animal.data.name = name

    points = np.array([v.co for v in animal.data.vertices])
    points -= (points.min(0) + points.max(0)) / 2
    if name not in UPRIGHT:
        centred = points[:, :2] - points[:, :2].mean(0)
        _, axes = np.linalg.eigh(centred.T @ centred)
        forward = axes[:, 1]
        if name == "manta":
            forward = np.array([0.0, 1.0])
        turn = math.atan2(forward[1], forward[0])
        spin = -math.pi / 2 - turn
        cosine, sine = math.cos(spin), math.sin(spin)
        points[:, :2] = points[:, :2] @ np.array([[cosine, sine], [-sine, cosine]])
        y = points[:, 1]
        low, high = y.min(), y.max()

        def bulk(a, b):
            slab = points[(y >= low + a * (high - low)) & (y <= low + b * (high - low))]
            return np.prod(np.ptp(slab[:, [0, 2]], axis=0))

        nose_at_low = bulk(0.06, 0.2) > bulk(0.8, 0.94)
        if nose_at_low == (name in BACKWARDS):
            points[:, :2] *= -1
    points -= (points.min(0) + points.max(0)) / 2
    extent = max(np.ptp(points[:, 0]), np.ptp(points[:, 1])) if name in UPRIGHT else np.ptp(points[:, 1])
    points *= length / extent
    animal.data.vertices.foreach_set("co", points.astype(np.float32).ravel())
    animal.data.shade_smooth()
    for mat in animal.data.materials:
        for node in mat.node_tree.nodes if mat else ():
            if node.type == "TEX_IMAGE" and node.image and max(node.image.size) > texture:
                factor = texture / max(node.image.size)
                node.image.scale(int(node.image.size[0] * factor), int(node.image.size[1] * factor))
    finished.append(animal)
    print("@@", name, len(animal.data.polygons), [round(d, 2) for d in np.ptp(points, axis=0)])

BUILD.mkdir(exist_ok=True)
select(finished)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "creatures.glb"), use_selection=True, export_format="GLB", export_animations=False, export_skins=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE"
for index, animal in enumerate(finished):
    animal.scale = [2.0 / max(animal.dimensions)] * 3
    animal.location = (index % 6 * 2.4, -(index // 6) * 2.4, 0)
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.data.type = "ORTHO"
scene.world = bpy.data.worlds.new("world")
scene.world.color = (0.5, 0.5, 0.5)
camera.data.ortho_scale = 14.5
camera.location = (6, -2.4, 10)
scene.camera = camera
scene.render.resolution_x, scene.render.resolution_y = 1400, 760
scene.render.filepath = "/tmp/ph/creatures.png"
bpy.ops.render.render(write_still=True)
