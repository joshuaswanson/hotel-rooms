"""A room in a mountain inn, its paper screens open on the garden. The garden itself is baked by garden.py."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from ryokan_house import house
from ryokan_light import morning
from ryokan_plan import Grove
from ryokan_yard import join_parts, yard

reset()
doors, bell, flowers, facts = house()
inside = set(bpy.data.objects)
morning()
arm, more = yard(Grove())
join_parts(arm, "scarer", more["scarer"])
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

to_world = lambda p: [round(c, 4) for c in (1.35 + p[0], p[2], -6 - p[1])]
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "ryokan.facts.json").write_text(json.dumps({name: to_world(p) for name, p in (facts | more).items()} | {"flowers": [[round(c, 4) for c in f] for f in flowers]}))

hang = join_parts(bell, "chime", facts["chime"])
finish(
    "ryokan",
    [*doors, hang],
    root=Matrix.Translation((1.35, 6, 0)),
    groups=("lamps", "window"),
    detail=(
        ("tatami|matborder|verandaboard", 1.7), ("goldendoors|scrollpainting|kimono|seigaiha|asanoha|whitecotton", 1.4), ("redlacquer|rakuware|celadon|daruma|doll", 1.5),
        ("kawara|charredcedar|whiteplaster|shadowgap|gardengranite", 0.35), ("ceilingcedar", 0.7), ("shojipine", 2.6),
    ),
    views=[((0.35, 0.05, 1.62), (6, 0.0, 1.35)), ((5.4, -1.9, 1.7), (3.3, 2.2, 0.9)), ((5.3, 2.1, 1.75), (2.4, -2.3, 0.6)), ((3.4, 0.4, 1.65), (12, 0.8, 0.9)), ((11.4, -3.6, 1.5), (6.2, 0.6, 1.4)), ((4.4, 0.9, 1.35), (4.9, 3.4, 1.3))],
)
