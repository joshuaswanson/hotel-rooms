"""An apartment under the roofs of Paris at the end of a wet day, with the tower at the end of the street. What stands in the street is baked by rue.py."""

import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from france_house import shell, stuff
from france_plan import *
from france_things import FLAMES, SPOTS, lay_out
from kit import *

reset()
c = stuff()
leaves = shell(c)
for leaf in leaves:
    leaf["shy"] = leaf.name.startswith("window_")
moving = leaves + lay_out(c)
for image in bpy.data.images:
    if any(cloth in image.name for cloth in ("rough_linen", "crepe_satin", "velour_velvet", "terry_cloth", "wool_boucle")):
        image.scale(768, 768)
# Their faces are smaller than a pixel of the light map.
FINE = re.compile("castlegold|baguette|croissant|macaron|cheese|camembert|palette|peony|perfume|espresso|clock")
for obj in bpy.data.objects:
    if obj.type == "MESH" and obj not in moving and all(m and FINE.match(m.name) for m in obj.data.materials):
        obj["probe"] = True
h, w = HEARTH, WINDOW
facts = {
    "flames": FLAMES,
    "hearth": to_world((h["u"], -HALF - 0.02, 0.06)),
    "chandelier": to_world(SPOTS["chandelier"]),
    "gramophone": to_world(SPOTS["gramophone"]),
    "cork": to_world(SPOTS["cork"]),
    "axis": [SPOTS["axis"][0], SPOTS["axis"][2], -SPOTS["axis"][1]],
    "table": to_world(SPOTS["table"]),
    "leaves": [to_world((w["at"], s * (w["half"] - 0.045), 0)) for s in (-1, 1)],
    "door": [FRONT, w["at"], FRONT + THICK, w["half"]],
    "balcony": [*BALCONY["u"], BALCONY["half"]],
    "street": STREET,
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "france.facts.json").write_text(json.dumps(facts))
print("@@ rim", SPOTS["rim"])
views = [((0.35, 0.0, 1.62), (7.0, 0.0, 1.75)), ((2.0, 0.7, 1.62), (4.6, -5.2, 1.3)), ((2.6, -0.6, 1.62), (4.75, 5.2, 1.35)), ((4.4, 0.2, 1.62), (0.6, -4.2, 1.1)), ((3.0, 1.0, 1.62), (0.9, 4.2, 0.9)), ((5.2, -0.4, 1.62), (7.0, -2.2, 0.95)), ((4.6, 0.0, 1.62), (6.6, 2.2, 1.2)), ((3.0, -3.0, 1.55), (1.9, -5.0, 0.8)), ((4.3, -1.7, 1.55), (4.35, -4.4, 0.75)), ((8.5, 1.3, 1.62), (7.8, 0.74, 1.5)), ((3.4, 3.2, 1.6), (3.6, 5.2, 1.5)), ((4.3, -3.9, 0.9), (4.3, -5.3, 0.3)), ((3.7, -2.4, 1.2), (4.3, -3.0, 0.8)), ((2.3, 0, 2.2), (3.75, 0, 3.1))]
finish(
    "france",
    moving,
    root=PLACE,
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("zinc", 0.30), ("parisstone|parisashlar", 0.75), ("toile|dovesilk|parislinen|pariswool", 1.3), ("boiserietrim", 1.6), ("parisbrass|carrara", 1.3), ("books|tophat|geranium", 1.6)),
    views=views,
)
