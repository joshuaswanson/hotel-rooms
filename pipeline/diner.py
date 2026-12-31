"""A room at an all-night diner in the spring of 1986. Its neon has a light map to itself, one colour to a channel, so it can hum, flicker and keep time."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from diner_house import shell, stuff
from diner_lot import asphalt, outside
from diner_plan import *
from diner_things import lay_out
from kit import *

reset()
c = stuff()
shell(c)
moving, screens = lay_out(c)
outside(c)
facts = {
    "room": [BACK, FRONT, RIGHT, LEFT, HIGH],
    "door": [FRONT + SKIN / 2, DOOR - 0.022, DOOR],
    "hinge": to_world((FRONT + SKIN / 2, DOOR - 0.022, 0)),
    "pies": to_world((*PIES, COUNTER["top"])),
    "jukebox": to_world((*JUKEBOX, 0.85)),
    "screens": [[*to_world(s[:3]), s[3]] for s in screens],
    "screen": [SCREEN["wide"], SCREEN["tall"]],
    "cabinets": [list(at) for at in CABINETS],
    "tv": to_world((TV[0] - 0.110, TV[1] + 0.206, TV[2] + 0.0435)),
    "kerb": KERB, "yard": [YARD["u"], YARD["v"]], "face": list(FACE), "lot": LOT, "ground": [*GROUND["u"], *GROUND["v"]], "pole": list(POLE), "car": list(CAR),
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "diner.facts.json").write_text(json.dumps(facts))
finish(
    "diner",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "neon"),
    ground=asphalt(),
    flat=("diner.lot", 1024),
    detail=(("dinerwalk|dinerpaint|kitchentile", 0.5), ("memphiscloth|arcadeside|dinerposter", 1.3)),
    views=[((0.30, 0.0, 1.62), (6.0, 0.0, 1.2)), ((3.6, 0.6, 1.62), (1.2, -5.2, 1.2)), ((3.4, 0.2, 1.62), (4.7, 4.4, 1.0)), ((3.6, -0.4, 1.62), (5.8, -4.6, 0.9)), ((3.0, 2.2, 1.6), (0.3, 2.3, 1.0)), ((4.0, -1.0, 1.62), (0.2, -3.2, 1.3)), ((12.2, -0.6, 1.62), (6.4, 0.2, 1.7)), ((6.9, -0.3, 1.62), (12.6, -1.2, 1.4)), ((1.2, -3.6, 1.6), (1.6, -8.0, 1.3)), ((4.55, -1.5, 1.5), (5.5, -2.3, 0.7)), ((2.75, -4.0, 1.32), (1.98, -4.62, 1.32)), ((5.0, -2.15, 1.35), (5.45, -2.15, 0.76))],
)
