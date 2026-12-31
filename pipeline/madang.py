"""The courtyard of the hanok and the village below it, lit by the evening, the moon and the house."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from hanok_light import evening
from hanok_yard import madang
from kit import *

reset()
facts = madang()
outside = set(bpy.data.objects)
yard_colliders = list(colliders)
from hanok_house import house

house()
colliders[:] = yard_colliders
for obj in set(bpy.data.objects) - outside:
    obj["proxy"] = True
evening()

WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "madang.facts.json").write_text(json.dumps({name: [round(c, 4) for c in (-1.35 - p[0], p[2], -10 + p[1])] for name, p in facts.items()}))
finish(
    "madang",
    [],
    root=Matrix.Translation((-1.35, 10, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("peagravel", 1.4), ("villagewall|villagelight|shadowgap", 0.3), ("hillgrass", 0.35), ("giwa|rooflime", 0.4), ("onggi|pancake|yugi|persimmon", 1.3), ("bark", 0.4)),
    views=[((7.2, 0.0, 1.62), (17, 0.4, 0.4)), ((7.6, 2.0, 1.62), (14.5, 6.2, 0.2)), ((8.0, -1.5, 1.4), (14.0, -5.4, 0.6)), ((12.3, -2.2, 0.75), (12.2, -3.9, 0.0)), ((16.3, 4.0, 1.2), (6.0, -1.0, 1.7)), ((15.8, -0.5, 1.2), (40, 2, -4.0)), ((8.8, -4.2, 1.2), (11.2, -9.5, 0.9))],
)
