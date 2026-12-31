"""A tiled-roof house on a hillside above Seoul, on the night of the harvest moon. Its courtyard is baked by madang.py."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from hanok_house import house
from hanok_light import evening
from kit import *

reset()
doors, lanterns, strings, facts = house()
inside = set(bpy.data.objects)
box((0.05, 1.6, 2.6), (-0.16, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)
evening()
if os.environ.get("ALONE") != "1":
    from hanok_yard import madang

    madang()
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

to_world = lambda p: [round(c, 4) for c in (-1.35 - p[0], p[2], -10 + p[1])]
known = {name: [to_world(p) for p in value] if isinstance(value[0], list) else to_world(value) for name, value in facts.items()}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "hanok.facts.json").write_text(json.dumps(known))
finish(
    "hanok",
    [*doors, *lanterns, strings],
    root=Matrix.Translation((-1.35, 10, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(
        ("jangpan|rosesilk|navysilk|saekdong|fivepeaks|najeon|inkscroll|hwamunseok", 1.5), ("latticepine", 2.6), ("songpyeon|celadon|baekja|persimmon|pillowend|yugi", 1.6),
        ("giwa|rooflime|shadowgap|palegranite|castiron", 0.4), ("hanokpine|palepine", 0.75),
    ),
    views=[((0.35, 0.0, 1.62), (6, 0.1, 1.4)), ((4.3, -0.9, 1.6), (1.4, 2.6, 0.7)), ((4.2, 0.9, 1.6), (1.6, -3.0, 0.9)), ((2.6, -0.2, 1.5), (4.9, 2.6, 0.7)), ((3.0, 0.4, 1.3), (5.3, -2.6, 0.5)), ((12.5, 1.6, 1.2), (6.0, 0.4, 1.5)), ((3.0, 0.0, 1.0), (3.6, 0.6, 4.2))],
)
