"""Where everything stands in the Paris apartment, and in the street it looks down.

`u` runs from the hotel's door to the balcony, `v` to the left, `z` up. The street leaves straight ahead, and the tower stands at the end of it.
"""

import math

from mathutils import Matrix

BACK, FRONT, HALF, CEIL = 0.12, 7.40, 5.20, 4.00
THICK = 0.46
DADO, CORNICE = 0.92, 3.68
WINDOWS = (-3.30, 0.0, 3.30)
WINDOW = {"half": 0.74, "head": 3.34, "low": 0.05, "at": FRONT + 0.24}
BALCONY = {"u": (FRONT + THICK, FRONT + THICK + 1.15), "half": 5.0, "rail": 1.02}
HEARTH = {"u": 4.30, "v": -HALF, "face": -4.86, "half": 0.56, "high": 0.86, "wide": 0.88, "shelf": 1.10}
BED = {"u": 4.75, "half": 0.93, "head": 5.06, "foot": 2.98, "top": 0.66}
CHAISE = (4.75, 2.42)
RUG = (4.35, -2.75)
TABLE = (4.30, -3.02)
CHAIRS = ((3.02, -3.42, 62.0), (5.58, -3.42, -62.0))
BISTRO = (6.78, -1.66)
EASEL = (6.20, 1.62)
DESK = (0.44, -2.55)
MUSIC = (0.52, -4.35)
TUB = (1.02, 3.75)
TILES = (BACK, 2.05, 2.16, HALF)
LOOT = (2.05, -4.72)
CHANDELIER = (3.75, 0.0, 2.62)
PLACE = Matrix.Translation((1.35, 2, 0))

STREET = -21.0
"""How far down the pavement is."""
NEAR, FAR = 25.0, 152.0
"""Where the street starts, across the one the house stands in, and how far it is modelled."""
GAP, KERB = 7.6, 4.3
"""From the middle of the street to the houses and to the edge of the pavement."""
TOWER, TALL = 860.0, 330.0


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]


def way(azimuth, up):
    """A direction from degrees to the left of straight ahead and degrees above the horizon."""
    a, b = math.radians(azimuth), math.radians(up)
    return (math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
