"""The garden behind the ryokan: pond, bridge, hot spring, shrine and the pagoda beyond."""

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
house()
for obj in bpy.data.objects:
    obj["proxy"] = True
morning()
arm, facts = yard(Grove())
colliders.clear()

finish(
    "garden",
    [join_parts(arm, "scarer", facts["scarer"])],
    root=Matrix.Translation((1.35, 6, 0)),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(
        ("moss$|rakedgravel|gardengranite", 1.5), ("vermilion|redfelt|umbrellapaper|hinoki", 1.3), ("pondbed", 0.6),
        ("pagoda", 0.16), ("greencane|gardencane|blackhemp", 0.3), ("sakurabark|maplebark|pinebark", 0.7),
    ),
    views=[((9.4, -0.3, 1.35), (18, -1.2, 0.8)), ((12.4, -3.4, 1.5), (8.4, -6.0, -0.1)), ((10.2, 0.1, 1.5), (13.5, 6, 1.6))],
)
