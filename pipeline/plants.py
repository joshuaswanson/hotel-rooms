"""The individual plants that the canopy scatters as instances."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import freeze_modifiers, select
from flora import *

reset()
rng = random.Random(3)
pieces = []
banana_green = material("bananaleaf", scan="bananaleaf")


def keep(name, objects, height=None):
    bpy.context.view_layer.update()
    freeze_modifiers()
    select(objects)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objects) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    corners = [Vector(c) for c in obj.bound_box]
    low, high = (Vector([pick(c[k] for c in corners) for k in range(3)]) for pick in (min, max))
    size = high.z - low.z
    obj.data.transform(Matrix.Scale(height / size if height else 1, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)))
    pieces.append(obj)


for name, asset, part, height, ratio in (
    ("fern_a", "fern_02", ["fern_02_b"], 0.62, 1), ("fern_b", "fern_02", ["fern_02_c"], 0.5, 1), ("fern_c", "fern_02", ["fern_02_a"], 0.5, 1),
    ("anthurium_a", "anthurium_botany_01", ["botany_01_a"], 0.8, 0.3), ("anthurium_b", "anthurium_botany_01", ["botany_01_c"], 0.75, 0.35), ("anthurium_c", "anthurium_botany_01", ["botany_05_e"], 0.6, 0.35),
    ("calathea_a", "calathea_orbifolia_01", ["01_a"], 0.55, 0.6), ("calathea_b", "calathea_orbifolia_01", ["01_b"], 0.45, 0.7),
    ("spray_a", "shrub_02", ["02_a"], 1.3, 0.45), ("spray_b", "shrub_02", ["02_c"], 1.4, 0.4),
    ("spray_c", "pachira_aquatica_01", ["bark_c", "leaves_c"], 1.4, 0.3), ("spray_d", "pachira_aquatica_01", ["bark_d", "leaves_d"], 1.6, 0.26),
):
    keep(name, scanned(asset, (0, 0, 0), only=part, ratio=ratio), height)
for index, name in enumerate(("banana_a", "banana_b")):
    leaves = []
    for k in range(7):
        leaf = blade_leaf(rng, rng.uniform(1.5, 2.2), rng.uniform(0.42, 0.56), banana_green, droop=rng.uniform(0.0, 0.45))
        leaf.matrix_world = Matrix.Rotation(k * 2.399 + index, 4, "Z") @ Matrix.Rotation(-0.35, 4, "Y")
        leaves.append(leaf)
    keep(name, leaves)
for obj in pieces:
    print("@@", obj.name, len(obj.data.polygons), [round(d, 2) for d in obj.dimensions], [m.name for m in obj.data.materials])
BUILD.mkdir(exist_ok=True)
select(pieces)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "plants.glb"), use_selection=True, export_format="GLB", export_animations=False)
