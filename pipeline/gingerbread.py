"""The gingerbread house, one golden afternoon. The oven's fire, the lanterns and the open oven have a channel of a light map each; the sun comes through the sugar in its own colours."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from gingerbread_house import *
from gingerbread_things import lay_out

reset()
c = stuff()
shell(c)
moving, facts = lay_out(c)
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "gingerbread.facts.json").write_text(json.dumps(facts))
finish(
    "gingerbread",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("royalicing|macaron", 1.6), ("darkginger", 0.7), ("ovensoot", 0.4), ("candyfloss", 0.05)),
    views=[((0.35, 0.0, 1.62), (7.0, 0.0, 1.9)), ((3.0, -1.0, 1.62), (5.6, 3.6, 1.0)), ((3.9, 1.0, 1.62), (2.5, -4.0, 1.3)), ((6.9, 0.3, 1.62), (0.4, 0.6, 1.8)), ((3.6, -0.4, 1.62), (6.2, -3.2, 0.9)), ((3.4, 0.4, 1.62), (0.6, 2.8, 1.1)), ((3.9, 0.0, 1.3), (5.4, 1.4, 5.0)), ((2.6, -1.55, 1.55), (2.6, -3.4, 1.0)), ((4.4, -1.1, 1.5), (5.4, -2.2, 0.75)), ((2.3, -0.9, 1.6), (0.7, -2.6, 0.8)), ((5.6, 0.4, 1.5), (7.6, -2.4, 1.6)), ((3.4, -2.2, 1.0), (4.1, -3.4, 0.1)), ((4.0, 1.0, 1.7), (5.1, 2.9, 0.7)), ((6.0, -2.4, 1.2), (6.9, -3.4, 0.5)), ((20, 9, 5), (7, 0, 2)), ((3.7, 2.4, 1.25), (5.2, 3.8, 0.8)), ((5.2, 1.9, 1.0), (5.1, 4, 0.85)), ((2.9, 2.5, 1.1), (2.1, 3.9, 0.6))],
)
