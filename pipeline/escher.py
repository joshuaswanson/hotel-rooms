"""A house with three ways down. The endless frame outside its windows is baked by lattice.py."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import PREVIEW_ONLY, export, finish
from hall_light import daylight
from hall_plan import *
from hall_shell import WHEEL, build, dress, materials
from hall_solids import beast
from hall_things import LITTLE, furnish, leaf, paints
from kit import *
from tessellate import LIZARD, Tiling

SWAN = 0.40


def reptile_homes(paper):
    """For a lizard of each colour, where its backbone lies in the drawing, from the tip of the tail to the nose."""
    tiling, shrink = Tiling("lizard", LIZARD), LITTLE / LIZARD
    bend = tiling.shear(2.6 * LIZARD)
    back = tiling.lines[0][1]
    nose = (tiling.dots[2][1] + tiling.dots[3][1]) / 2
    tip = back[0] + (back[0] - back[3]) * 0.6
    spine = [tip, *back[4:-4:6], back[-1], back[-1] + (nose - back[-1]) * 0.6, nose]
    at, across, ahead = paper
    middle = tiling.outline.mean()
    homes = {}
    for by, shift, colour in tiling.over(1.6):
        where = bend(middle * by + shift) * shrink
        if abs(where.real - 0.06) < 0.13 and abs(where.imag) < 0.12:
            cost = abs(where - (0.07 + 0.09j * (colour - 1)))
            if colour not in homes or cost < homes[colour][0]:
                homes[colour] = cost, by, shift
    lying = lambda z: at + (across - at) * z.real + (ahead - at) * z.imag
    return {
        "spine": [[round(z.real, 4), round(z.imag, 4)] for z in spine],
        "scale": shrink,
        "homes": [[to_world(lying(bend(z * by + shift) * shrink)) for z in spine] for _, by, shift in (homes[k] for k in range(3))],
    }


def formation():
    """The swans' own lattice, so that a flight of them fits together in the air."""
    tiling = Tiling("swan", SWAN)
    bend = tiling.shear(2.6 * SWAN)
    p, q = (bend(step) for step in tiling.steps)
    ahead = bend(tiling.dots[0][1] - tiling.outline.mean())
    return {"steps": [[p.real, p.imag], [q.real, q.imag]], "lean": tiling.lean, "heading": math.atan2(ahead.imag, ahead.real)}


reset()
c = materials()
mill = build(c)
_, facts, _ = furnish(c)
dress(c)
door = leaf(c, paints())
root = Matrix.Translation((1.35, 10, 0))
loose = [o for o in bpy.data.objects if o.name.startswith("figure_")]
scaly = material("reptile", scan="tilelizard", bump=0.7)
feathered = material("swanstone", scan="tileswan", bump=0.7)
loose += [beast("lizard", "tilelizard", LIZARD, k, 0.052, scaly, f"reptile_{k}") for k in range(3)]
loose += [beast("swan", "tileswan", SWAN, k, 0.03, feathered, f"swan_{k}") for k in range(3)]
if not PREVIEW_ONLY:
    export("marble", loose)
for obj in loose:
    bpy.data.objects.remove(obj)
box((0.106, 1.6, 2.6), (-0.174, 0, 1.2), material("hotelside", (0.35, 0.3, 0.25), 0.9), bevel=0)["proxy"] = True
daylight(1.6)

known = {
    **atlas(),
    "flames": [to_world(p) for p in facts["flames"]],
    "ball": [*to_world(facts["ball"]), facts["ballsize"]],
    "picture": [to_world(p) for p in facts["picture"]],
    "crawl": [to_world(p) for p in facts["crawl"]],
    "reptiles": reptile_homes(facts["paper"]),
    "swans": formation(),
    "wheel": {"at": to_world(WHEEL["at"]), "radius": WHEEL["radius"], "wide": WHEEL["wide"]},
    "duct": {"corners": [to_world(p) for p in DUCT["places"]], "inner": DUCT["inner"], "half": DUCT["half"]},
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "escher.facts.json").write_text(json.dumps(known))
finish(
    "escher",
    [door, mill],
    root=root,
    resolution=4096,
    samples=160,
    groups=("lamps", "window"),
    detail=(("tilegrow|tilelizard", 1.3), ("quiltcloth|halllinen|printpaper|drawnlizards|rustwool|holly", 2.4), ("hallwalnut|marquetry|ebony", 1.6), ("hallstone", 1.45), ("ashlar|hallpaving", 0.75), ("ivorymarble|greymarble", 1.1), ("tilegoose|tilefish|tilenewt|tilegecko", 0.75)),
    views=[((0.3, 0, 1.64), (12, -0.6, 1.4)), ((5.2, 1.5, 1.64), (12.5, -2.6, -2.2)), ((4, 1.0, 1.64), (12, 6.5, 1.5)), ((3.4, -2.6, 1.6), (1.6, -2.4, 0.8)), ((21, 2, 12), (5, -2, -2)), ((3.0, 9.6, 13.0), (14, -3, 4))],
)
