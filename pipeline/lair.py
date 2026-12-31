"""A suite cut into the inside of a volcano, for someone with plans. The lava has a channel of a light map to itself, so it can breathe, and so has the alarm."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from kit import *
from lair_house import shell, stuff
from lair_plan import *
from lair_things import lay_out

reset()
c = stuff()
shell(c)
moving = lay_out(c)
light("POINT", (1.7, 7.6, 2.2), 22, (1.0, 0.62, 0.34), size=0.1)
light("AREA", (OCULUS[0], OCULUS[1], HIGH + 0.7), 150, (1.0, 0.80, 0.60), size=2.4)
(u0, u1), v = TABLE["u"], TABLE["v"]
facts = {
    "button": to_world((u1 - 0.42, v, TABLE["top"] + 0.05)),
    "cover": to_world((u1 - 0.325, v, TABLE["top"] + 0.032)),
    "bookdoor": to_world((PASSAGE["u"][1], LEFT + 0.29, 0)),
    "passage": [*PASSAGE["u"], LEFT],
    "den": [*DEN["u"], *DEN["v"], DEN["z"]],
    "port": [*PORT["v"], *PORT["z"]],
    "river": [*RIVER, RIGHT, LEFT, -RIVER_DEEP],
    "pit": [*PIT, PIT_RADIUS, PIT_DEEP],
    "dais": [*BED, DAIS_RADIUS, DAIS],
    "tank": [*TANK["u"], LEFT, LEFT + TANK["deep"], *TANK["z"]],
    "room": [BACK, FRONT, RIGHT, LEFT, HIGH, LEAN],
    "screens": [to_world((DEN["u"][0] + (DEN["u"][1] - DEN["u"][0]) * (k + 0.5) / 3, DEN["v"][1] - 0.105, 1.57)) for k in range(3)],
    "lava": LAVA,
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "lair.facts.json").write_text(json.dumps(facts))
finish(
    "lair",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "fire"),
    views=[((0.30, 0.0, 1.62), (7.0, 0.0, 1.3)), ((3.2, -5.2, 1.62), (7.5, 3.5, 1.0)), ((7.9, 0.4, 1.62), (1.0, -0.8, 1.2)), ((6.2, -2.6, 1.70), (6.2, 2.0, 0.0)), ((5.8, 1.9, 1.6), (5.8, 5.6, 1.2)), ((3.1, -2.2, 1.6), (7.0, -4.6, 0.8)), ((2.9, 0.6, 1.6), (0.2, 4.2, 1.1)), ((3.0, -2.0, 1.6), (0.2, -3.5, 1.2)), ((2.9, 6.4, 1.6), (0.9, 9.6, 1.1)), ((0.6, 8.9, 1.6), (2.0, 6.2, 1.0)), ((7.0, -3.4, 1.35), (8.4, -4.05, 0.75)), ((3.4, 0.0, 1.62), (0.1, 0.4, 1.4))],
)
