"""A chalet on an alp above Lauterbrunnen. What stands out on the alp is baked by alp.py."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from chalet_house import house
from chalet_light import afternoon
from kit import *

reset()
moving, places, boxes = house()
inside, walls = set(bpy.data.objects), list(colliders)
box((0.05, 1.6, 2.6), (-0.16, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)
afternoon()
if os.environ.get("ALONE") != "1":
    from chalet_yard import yard

    yard()
colliders[:] = walls
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

to_world = lambda p: [round(c, 4) for c in (1.35 + p[0], p[2], -6 - p[1])]
facts = {name: [to_world(p) for p in value] if isinstance(value, list) else to_world(value) for name, value in places.items()}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "chalet.facts.json").write_text(json.dumps(facts | {"boxes": boxes}))
finish(
    "chalet",
    moving,
    root=Matrix.Translation((1.35, 6, 0)),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(
        ("redcheck|edelweisscloth|chaletwool|chaletlinen|cowhide|poya|papercut|painted", 1.4), ("larchfloor", 1.5), ("caquelon|fondue|ruchbrot|emmental|cheeserind|breadcrumb|chocolate|pocketknife|splitcane", 1.5),
        ("chaletlime|chaletstone|shingles|agedbeam|stackedlog", 0.35), ("silvered|sunburnt", 0.6), ("carvedleaf|cuckoo|clock", 1.6),
    ),
    views=[view for k, view in enumerate([((0.35, 0.0, 1.62), (6, 0.1, 1.35)), ((4.6, 0.6, 1.6), (0.9, 2.4, 0.9)), ((2.3, -0.5, 1.6), (4.7, 3.0, 0.9)), ((4.2, -0.7, 1.55), (5.9, -2.5, 0.85)), ((3.4, 0.9, 1.6), (1.2, -3.1, 1.1)), ((3.9, -1.5, 1.75), (4.1, -3.3, 1.72)), ((14.5, 2.5, 0.6), (7.0, 0.0, 1.0)), ((8.0, 1.6, 1.62), (8.3, -4, 0.6))]) if str(k) in os.environ.get("VIEWS", "01234567")],
)
