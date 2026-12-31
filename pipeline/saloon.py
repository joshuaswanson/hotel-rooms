"""The saloon, below and behind the bedroom that lodging.py bakes. The street is baked by town.py."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from saloon_house import house
from saloon_light import late_afternoon
from saloon_plan import ORIGIN

reset()
wings, keys, facts = house()
inside = set(bpy.data.objects)
late_afternoon()
if os.environ.get("ALONE") != "1":
    from saloon_town import town

    town()
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

to_world = lambda p: [round(c, 4) for c in (-1.35 + ORIGIN[0] - p[0], p[2] - ORIGIN[2], -6 + p[1] - ORIGIN[1])]
known = {name: [to_world(p) for p in value] if isinstance(value, list) else to_world(value) for name, value in facts.items()}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "saloon.facts.json").write_text(json.dumps(known))
finish(
    "saloon",
    [*wings, keys],
    root=Matrix.Translation((-1.35, 6, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-Vector(ORIGIN)),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(
        ("saloonfloor|galleryrunner|baize|windowgilding", 1.5), ("playingcards|bottlelabels|chip|goldcoin|navy_colt|peacemaker|ivorykeys|poster_", 1.8),
        ("whiskeyamber|bottle|ginglass|tumbler|shotglass|stoveiron|saloonbeam", 0.6), ("tinceiling", 0.7),
    ),
    views=[((0.5, -0.4, 5.2), (4.2, 0.2, 4.6)), ((8.6, -2.0, 1.7), (3.0, 1.2, 2.9)), ((0.6, -3.7, 5.24), (4.0, 0.8, 4.4)), ((3.65, 2.9, 5.24), (3.6, -4.0, 4.4)), ((7.6, 1.9, 1.7), (1.5, -0.6, 2.2)), ((3.4, 3.4, 1.62), (1.6, 0.0, 1.3)), ((6.4, 0.3, 1.7), (9.2, 0, 2.7)), ((2.95, 1.0, 1.64), (3.4, -1.5, 4.6)), ((4.6, 0.7, 1.6), (0.9, 1.9, 1.0)), ((14, -1.6, 4.8), (9.2, -1.6, 4.8))],
)
