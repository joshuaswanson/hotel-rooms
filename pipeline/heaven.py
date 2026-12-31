"""Heaven, as a hotel room: a marble suite on top of a cloud, in a morning that does not end. The clouds are grown by make_clouds.py."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import heaven_things as things
from bake import finish
from heaven_light import morning
from heaven_plan import *
from kit import *

reset()
moving = things.lay_out()
morning()
bpy.context.scene.cycles.transparent_max_bounces = 48
WORLD.mkdir(parents=True, exist_ok=True)
facts = {
    "flames": [to_world(p) for p in things.FLAMES],
    "strings": [[to_world(p) for p in pair] for pair in things.STRINGS],
    "columns": [list(column(k)) for k in range(COLUMNS)],
    "swing": to_world(things.SWING),
}
(WORLD / "heaven.facts.json").write_text(json.dumps(facts))
VIEWS = [((0.4, 0, 1.62), (13, 0, 2.2)), ((9.2, 0.6, 2.1), (17, 0, 1.6)), ((14.6, -2.6, 2.1), (12.0, 3.6, 1.0)), ((13.2, 1.2, 2.1), (10.6, -3.2, 1.5)), ((12.6, -1.5, 2.1), (16.2, 4.2, 1.6)), ((13.6, 5.2, 2.1), (13.6, 10, 0.8)), ((13.8, -7.2, 1.7), (12.4, -10.2, 1.3)), ((9.5, 5.5, 1.6), (3.0, -1.5, 2.6)), ((7.6, 0.2, 1.62), (6.1, -1.0, 1.0)), ((112, -91, 36.5), (118, -96, 37.5)), ((19.5, 8.5, 1.6), (22.6, 6.2, 1.2)), ((13.6, 0, 1.0), (13.7, 0.05, 6)), ((15.0, 1.1, 2.0), (17.9, -0.1, 1.4)), ((11.8, 1.6, 1.7), (12.6, 3.6, 0.9)), ((11.2, 0.6, 1.5), (9.5, 2.3, 0.9)), ((8.4, -0.9, 1.9), (0.5, 0.4, 1.2)), ((12.4, 7.2, 1.5), (11.7, 8.4, 0.5)), ((3.15, 0.3, 3.4), (3.15, 2.3, 0.9)), ((3.15, -0.3, 3.4), (3.15, -2.3, 0.9)), ((0.9, 2.3, 1.5), (3.15, 2.3, 1.5)), ((116.6, -93.6, 38.6), (118, -96, 35.8)), ((121.5, -97.5, 36.5), (118, -96, 35.6))]
finish(
    "heaven",
    moving,
    root=Matrix.Translation((1.35, 2, 0)),
    resolution=4096,
    groups=("window",),
    detail=(("ledger|goldsilk|heavensilk|heavenlinen", 1.3), ("statuary", 0.7), ("heavengold|heavenleaf|heavenpearl", 0.35), ("plumage|whiterose", 0.5)),
    views=VIEWS,
)
