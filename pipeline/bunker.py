"""A shelter for two, four metres down, and the door at the top of its stair. What is outside is baked by wasteland.py."""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from bunker_house import house
from bunker_plan import *
from kit import *

reset()
moving, places = house()
inside = set(bpy.data.objects)
box((0.05, 1.6, 2.6), (-0.16, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)
span(FACE + 0.05, -9, TOP - 0.05, 40, 9, TOP - 0.01, material("outerash", (0.10, 0.10, 0.095), 0.95), bevel=0)
light("AREA", (FACE + 1.1, 0, HOLE["up"] + 0.9), 420, (0.80, 0.88, 1.0), 3.4, group="window", rot=(0, 62, 0))
for obj in set(bpy.data.objects) - inside:
    obj["proxy"] = True

WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "bunker.facts.json").write_text(json.dumps({name: [to_world(p) for p in value] if isinstance(value, list) else to_world(value) for name, value in places.items()}))
finish(
    "bunker",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "flicker", "beacon", "window"),
    absent=("window", "vault_"),
    detail=(("vaultskin|bunkerwall", 0.6), ("tinlabels|lettuce|traysoil|striplight", 0.5), ("bunklinen|armywool|hazardsuit|radiolog|stocksheet|airrules|survivalmap", 1.5), ("blaststeel", 1.2)),
    views=[((0.35, 0.0, 1.62), (7, 0.1, 1.3)), ((9.1, -0.1, 1.62), (2.5, 0.2, 1.1)), ((3.0, -0.6, 1.6), (1.4, 1.5, 0.9)), ((2.9, 0.3, 1.55), (1.8, -1.9, 1.0)), ((4.6, -0.5, 1.55), (5.3, 1.8, 1.0)), ((5.2, 0.4, 1.55), (4.9, -1.8, 0.9)), ((7.0, -0.5, 1.6), (7.4, 1.8, 1.0)), ((7.0, 0.3, 1.6), (8.0, -1.9, 1.0)), ((9.0, 0.1, 1.64), (19.6, 0, 5.2)), ((17.6, -0.5, TOP + 1.64), (19.7, 0.1, TOP + 1.1)), ((7.6, 0, 1.6), (9.4, -0.3, 1.5)), ((3.2, 0.2, 1.5), (1.0, 1.35, 0.85)), ((10.4, 0, 1.6), (9.3, 0, 1.0))],
)
