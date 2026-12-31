"""Where everything in the lair is: out from the hotel's door, across to the left, and up."""

import math

from mathutils import Matrix

BACK, FRONT, LEFT, RIGHT = 0.12, 9.00, 6.00, -6.00
HIGH, LEAN = 3.40, 1.15
RIVER = (1.75, 2.65)
RIVER_DEEP = 0.42
PIT, PIT_RADIUS, PIT_DEEP = (6.15, 0.0), 1.95, 0.45
OCULUS = (6.15, 0.0, 1.55)
RIBS = 24
TANK = {"u": (3.60, 8.00), "z": (0.55, 2.85), "deep": 2.60}
BED, BED_RADIUS, DAIS_RADIUS, DAIS = (5.80, 4.15), 1.12, 1.62, 0.15
TABLE = {"u": (3.90, 7.90), "v": -4.05, "wide": 1.15, "top": 0.75}
MAP = {"u": (3.80, 8.00), "z": (0.95, 2.75)}
BAR = {"v": (-4.90, -1.70), "deep": 0.50, "top": 1.02}
PASSAGE = {"u": (0.45, 1.55), "z": 2.35}
DEN = {"u": (0.20, 3.20), "v": (6.12, 9.60), "z": 2.55}
PORT = {"v": (6.75, 8.35), "z": (0.95, 2.05)}
CANS = (
    *((0.95, v, 900, 74) for v in (-5.3, -2.5, 0.0, 2.3, 5.0)),
    *((u, -4.05, 1500, 74) for u in (4.4, 5.9, 7.4)),
    (3.3, -1.9, 900, 70), (3.3, 1.9, 900, 70), (4.5, 3.9, 700, 64), (7.1, 3.9, 700, 64), *((u, -5.45, 520, 80) for u in (4.4, 5.9, 7.4)),
)
PAINTING = (1.75, 1.56, 1.13, 1.405)
LAVA = -17.0
CRATER = 46.0
PLACE = Matrix.Translation((1.35, 2, 0))


def glass_at(z):
    """How far out the leaning window stands at a height."""
    return FRONT + LEAN * z / HIGH


def around(centre, radius, turn, z=0.0):
    return (centre[0] + radius * math.cos(turn), centre[1] + radius * math.sin(turn), z)


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
