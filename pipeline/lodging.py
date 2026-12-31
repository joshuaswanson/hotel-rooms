"""The saloon room's bedroom, over the front of the saloon that saloon.py bakes."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from saloon_house import flames, stuff
from saloon_light import late_afternoon
from saloon_lodging import lodging
from saloon_plan import ORIGIN

reset()
doors = lodging(stuff())
walls = len(colliders)
inside = set(bpy.data.objects)
box((0.05, 1.6, 2.6), (-0.16, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)
late_afternoon()
if os.environ.get("ALONE") != "1":
    from saloon_town import town

    street = set(bpy.data.objects)
    town()
    bpy.context.view_layer.update()
    for obj in set(bpy.data.objects) - street:
        if obj.parent is None:
            obj.matrix_world = Matrix.Translation(-Vector(ORIGIN)) @ obj.matrix_world
del colliders[walls:]
for row in colliders:
    row.append("upstairs")
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "lodging.facts.json").write_text(json.dumps({"flames": [[round(c, 4) for c in (-1.35 - p[0], p[2], -6 + p[1])] for p in flames]}))
finish(
    "lodging",
    doors,
    root=Matrix.Translation((-1.35, 6, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    groups=("lamps", "window"),
    detail=(("saloonfloor|patchquilt|westrug", 1.5),),
    views=[((0.4, 0.0, 1.62), (4.9, 0.05, 1.2)), ((4.5, -0.9, 1.62), (0.6, 1.6, 1.1)), ((3.4, 0.4, 1.62), (1.0, -1.9, 1.1)), ((3.7, 0.0, 1.62), (9.0, 0.0, 0.9)), ((0.5, -1.2, 1.6), (3.8, 2.4, 0.8)), ((2.2, 1.6, 1.6), (4.9, -1.4, 1.0))],
)
