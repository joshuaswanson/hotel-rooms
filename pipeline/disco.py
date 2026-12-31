"""A suite for people who never went to bed in 1977. Every lamp has a channel of a light map to itself, so its colour can change with the music."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from disco_house import shag_ground
from disco_plan import *
from disco_things import lay_out
from kit import *

reset()
moving, hubs = lay_out()
WORLD.mkdir(parents=True, exist_ok=True)
facts = {
    "ball": to_world(BALL),
    "radius": BALL_RADIUS,
    "pins": [to_world(p) for p in PINS],
    "floor": {"from": [HEART[0] - FLOOR, HEART[1] - FLOOR], "tile": TILE, "count": TILES, "step": STEP},
    "dais": {"at": list(BED), "radius": DAIS_RADIUS, "high": DAIS},
    "room": [BACK, FRONT, RIGHT, LEFT, HIGH],
    "decks": [to_world(p) for p in hubs],
    "lava": [to_world(p) for p in LAVA],
    "fibre": to_world(FIBRE),
    "feet": [[*CHAIR, 0.34], *([u, v, r * 0.62] for u, v, r, _ in TABLES)],
}
(WORLD / "disco.facts.json").write_text(json.dumps(facts))
finish(
    "disco",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "tilesa", "tilesb", ("ball", [("ball", {"DIRECT"}), ("par", {"DIRECT", "INDIRECT"})])),
    ground=shag_ground(),
    flat=("disco.shag", 1024),
    detail=(("bedsatin|discsleeves|discmixer|whitesuit", 1.4), ("shagbase|blackmatte|dancetile", 0.4)),
    views=[((0.30, 0.0, 1.62), (6.0, 0.0, 1.2)), ((6.0, -1.2, 1.62), (3.0, 5.0, 0.9)), ((3.9, 1.6, 1.62), (3.6, -5.0, 1.1)), ((4.6, 0.4, 1.62), (0.1, -2.6, 1.1)), ((3.2, 0.6, 1.55), (0.3, 2.2, 1.0)), ((3.0, 2.0, 1.62), (7.4, -1.5, 0.7)), ((3.6, -4.95, 1.62), (3.6, -3.9, 0.9)), ((3.0, 2.0, 1.62), (7.0, 3.3, 0.7)), ((3.2, 1.2, 1.5), (3.9, 3.9, 0.6)), ((1.9, 3.4, 1.5), (0.6, 4.6, 0.6)), ((5.6, 3.5, 1.6), (7.05, 4.6, 0.5))],
)
