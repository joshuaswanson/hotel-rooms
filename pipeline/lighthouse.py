"""A keeper's room at the foot of a lighthouse, warm and dry in a violent storm. Its rock and outer walls are baked by skerry.py."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from lighthouse_house import house
from lighthouse_light import dusk
from lighthouse_plan import CENTRE, GLASS, LANTERN, OUTER, STORE
from loose import NAME, known as adrift, wedged

reset()
c, moving, facts = house()
inside = set(bpy.data.objects)
box((0.05, 1.6, 2.6), (-0.16, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)
span(8.45, -0.6, 0, 8.5, 0.6, 2.3, material("outside", (0.1, 0.1, 0.1), 0.9), bevel=0)
stone = material("outerstone", (0.4, 0.4, 0.4), 0.9)
for low, high in ((-0.1, 1.05), (2.15, 5.6), (6.7, 6.95), (8.1, GLASS["sill"])):
    lathe([(OUTER - 0.1, low), (OUTER - 0.1, high)], (CENTRE, 0, 0), stone, segments=72)
dusk()
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

to_world = lambda p: [round(x, 4) for x in (-1.35 - p[0], p[2], -10 + p[1])]
known = {name: [to_world(p) for p in value] if isinstance(value, list) else to_world(value) for name, value in facts.items()}
about = lambda way: [round(x, 4) for x in (-way[0], way[2], way[1])]
known["loose"] = [
    {
        **{key: value for key, value in thing.items() if key not in ("at", "hulls", "knots", "out")},
        "at": to_world(thing["at"]),
        **({"hulls": [[about(p - thing["at"]) for p in hull] for hull in thing["hulls"]]} if "hulls" in thing else {}),
        **({"knots": [None if p is None else to_world(p) for p in thing["knots"]]} if "knots" in thing else {}),
        **({"out": about(thing["out"])} if "out" in thing else {}),
    }
    for thing in adrift
]
known["wedged"] = [[to_world(p) for p in hull] for hull in wedged]
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "lighthouse.facts.json").write_text(json.dumps(known))
finish(
    "lighthouse",
    moving,
    root=Matrix.Translation((-1.35, 10, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    resolution=4096,
    groups=(("lamps", [("lamps", {"DIRECT", "INDIRECT"}), ("hearth", {"DIRECT", "INDIRECT"})]), ("after", [("lamps", {"DIRECT", "INDIRECT"})]), "window"),
    absent=("after", NAME),
    detail=(("logbook|shipclock|barometer|spine|creamwool|navyblanket|keeperlinen", 1.5), ("railiron|oilskin", 0.5), ("rag|stairstone", 0.7)),
    views=[((1.0, -0.05, 1.64), (6.0, 0.35, 1.25)), ((6.9, 0.1, 1.64), (2.8, 0.4, 1.0)), ((3.2, 0.3, 1.6), (6.3, 1.3, 0.8)), ((4.6, 0.6, 1.6), (6.3, -1.4, 0.7)), ((2.2, -0.9, STORE + 1.64), (6.4, 0.2, STORE + 0.7)), ((5.6, 0.9, STORE + 1.64), (5.2, -3.0, STORE + 0.2)), ((3.4, -0.9, STORE + 1.6), (5.4, 2.6, STORE + 0.7)), ((3.6, 1.2, STORE + 1.6), (5.8, -2.6, STORE + 1.1)), ((3.2, 0.2, STORE + 1.6), (3.7, 2.8, STORE + 0.4)), ((5.4, 1.5, LANTERN + 1.64), (3.6, -0.2, LANTERN + 1.9)), ((2.4, -0.6, LANTERN + 1.64), (5.4, 2.8, LANTERN + 1.2))],
)
