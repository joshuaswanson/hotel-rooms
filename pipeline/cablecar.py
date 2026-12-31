"""A hotel room hung from two ropes, five hundred metres above a river."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from cablecar_light import morning
from cablecar_plan import *
from cablecar_things import lay_out
from kit import *

reset()
morning()
moving = lay_out()
WORLD.mkdir(parents=True, exist_ok=True)
facts = {"lever": LEVER, "exit": ((EXIT["u"][0] + EXIT["u"][1]) / 2, -HALF - WALL / 2, 0), "rope": (HANGER["u"], 0, HANGER["rope"]), "stove": (0.823, -3.62, 0.50)}
(WORLD / "cablecar.facts.json").write_text(json.dumps({name: to_world(p) for name, p in facts.items()}))
finish(
    "cablecar",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("cabinlinen|campblanket|firrug|valleymap|skyposter", 1.4), ("galvanised|sealrubber", 0.5)),
    views=[((0.30, 0.0, 1.62), (4.4, 0.0, 1.1)), ((3.4, -1.0, 1.62), (0.8, 3.2, 0.9)), ((0.9, 0.9, 1.62), (3.6, -3.2, 0.9)), ((3.3, 0.9, 1.62), (0.2, -2.6, 0.95)), ((2.2, -3.9, 1.62), (2.6, 4.6, 1.0)), ((2.3, -5.0, 1.62), (4.6, -9, 1.0)), ((2.0, 0.6, 1.2), (2.3, -0.1, 6.0)), ((1.9, 1.6, 1.62), (4.1, 3.2, 0.5)), ((2.9, 3.0, 1.4), (4.15, 4.1, 0.6)), ((1.9, 2.9, 1.5), (0.6, 3.1, 0.8)), ((0.5, -0.3, 1.62), (2.6, 0.9, 0))],
)
