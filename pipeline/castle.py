"""A night at Castle Dracula. Fire, candles and moonlight have a channel of a light map each, so they can flicker, gutter and go out by themselves."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from castle_house import FLAMES, shell, stuff
from castle_plan import *
from castle_things import lay_out
from kit import *

reset()
c = stuff()
shell(c)
moving, hinge = lay_out(c)
h, half = HEARTH, DOORWAY["half"]
for image in bpy.data.images:
    if any(cloth in image.name for cloth in ("rough_linen", "brown_leather", "velour_velvet", "crepe_satin", "floral_jacquard", "grey_roof_tiles")):
        image.scale(768, 768)
facts = {
    "flames": FLAMES,
    "hearth": to_world((h["u"], h["v"] + 0.02, 0.09)),
    "lid": to_world(hinge),
    "coffin": [*to_world((COFFIN["u"], COFFIN["v"], COFFIN["base"] + COFFIN["deep"])), COFFIN["long"]],
    "leaves": [to_world((FRONT + 0.31, s * (half - 0.004), 0)) for s in (-1, 1)],
    "door": [FRONT, FRONT + THICK, half],
    "balcony": [*BALCONY["u"], BALCONY["half"]],
    "count": to_world((h["u"], h["face"] - 0.075, h["high"] + 0.42 + 0.92)),
    "organ": to_world((ORGAN[0], ORGAN[1] + 0.9, 1.0)),
    "stands": [to_world((*s, 0)) for s in STANDS],
    "moon": list(MOON),
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "castle.facts.json").write_text(json.dumps(facts))
finish(
    "castle",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "moon"),
    detail=(("castleout|castleslate", 0.12), ("castleflag|castlerunner", 1.25)),
    views=[((0.30, 0.0, 1.62), (7.0, 0.0, 1.9)), ((3.2, -0.6, 1.62), (6.9, 5.2, 1.3)), ((3.6, 0.9, 1.62), (7.0, -5.4, 1.4)), ((4.7, 0.3, 1.62), (1.8, 5.0, 0.9)), ((4.6, -0.2, 1.62), (1.9, -5.2, 1.9)), ((8.6, 0.0, 1.62), (0.6, 0.0, 2.0)), ((4.6, 0.0, 1.3), (6.4, 1.8, 5.2)), ((11.6, 0.9, 1.62), (8.4, -0.4, 1.9)), ((6.4, -2.0, 1.55), (6.95, -3.6, 0.8)), ((2.9, 2.9, 1.7), (2.2, 4.5, 0.75)), ((40, 9, 9), (9, 0, 1)), ((3.0, -3.0, 1.62), (0.2, -3.9, 2.0))],
)
