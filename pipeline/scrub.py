"""Sagebrush for the plain around the saloon's town: three bushes, drawn many times over by the browser."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import select
from kit import *

reset()
bushes = []
for index, (part, share) in enumerate((("rooibos_bush_b", 0.7), ("rooibos_bush_c", 0.7), ("rooibos_bush_d", 0.4))):
    (bush,) = scanned("wild_rooibos_bush", (0, 0, 0), only=(part,), ratio=share)
    bpy.context.view_layer.update()
    bush.data = bush.data.copy()
    bush.data.transform(bush.matrix_world)
    bush.matrix_world = Matrix()
    corners = [v.co for v in bush.data.vertices]
    middle = [(min(p[i] for p in corners) + max(p[i] for p in corners)) / 2 for i in (0, 1)]
    bush.data.transform(Matrix.Translation((-middle[0], -middle[1], 0)))
    bush.name = f"scrub_{index}"
    bushes.append(bush)
    print("@@", bush.name, len(bush.data.polygons), [round(d, 2) for d in bush.dimensions])
BUILD.mkdir(exist_ok=True)
select(bushes)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "scrub.glb"), use_selection=True, export_format="GLB", export_animations=False, export_apply=True)
