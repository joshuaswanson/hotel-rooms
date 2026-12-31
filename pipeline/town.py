"""The street in front of the saloon, from the saloon's porch to the open desert."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from saloon_house import house
from saloon_light import late_afternoon
from saloon_plan import ORIGIN
from saloon_town import scrub, town

reset()
house()
for obj in bpy.data.objects:
    obj["proxy"] = True
inside = len(colliders)
late_afternoon()
moving = town()
del colliders[:inside]
rows = scrub()

to_world = lambda p: [round(c, 4) for c in (-1.35 + ORIGIN[0] - p[0], p[2] - ORIGIN[2], -6 + p[1] - ORIGIN[1])]
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "town.facts.json").write_text(json.dumps({name: to_world(at) for name, (_, at) in moving.items() if at} | {"scrub": rows}))
finish(
    "town",
    [obj for obj, _ in moving.values()],
    root=Matrix.Translation((-1.35, 6, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-Vector(ORIGIN)),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(
        ("horse_|sign_", 1.5), ("streetdirt", 0.8), ("desertsand", 0.05), ("shakeroof|tinroof", 0.35), ("saguaro|churchwhite", 0.5), ("hay|hemp|townironwork|horse_hair", 0.4), ("grainsack|stagecoach|mailwagon", 1.2),
    ),
    views=[((10.6, 0, 1.62), (40, 0, 2.2)), ((24, -1.5, 1.2), (9, 0.4, 3.2)), ((13.2, -1.6, 1.62), (14.9, -3.9, 1.1)), ((22, 1.0, 1.2), (30, 8, 2.2)), ((20, 2.0, 1.2), (30, -9, 1.8)), ((17.4, -6.2, 1.2), (14.9, -3.7, 1.0))],
)
