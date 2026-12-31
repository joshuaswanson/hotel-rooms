"""Where everything in the castle stands: out from the hotel's door, across to the left, and up."""

import math

from mathutils import Matrix

BACK, FRONT, LEFT, RIGHT = 0.12, 9.10, 6.00, -6.00
THICK = 0.50
ROWS = (BACK, 4.61, FRONT)
LINES = (RIGHT, -2.0, 2.0, LEFT)
SPRING, RISE = 2.60, 3.00
TOP = SPRING + RISE
COLUMNS = ((4.61, -2.0), (4.61, 2.0))
DOORWAY = {"v": 0.0, "half": 0.95, "low": 0.0, "spring": 2.35, "rise": 1.55}
WINDOWS = ({"v": 4.0, "half": 1.10, "low": 0.80, "spring": 2.75, "rise": 1.75}, {"v": -4.0, "half": 1.10, "low": 0.80, "spring": 2.75, "rise": 1.75})
HEARTH = {"u": 6.85, "half": 0.92, "high": 1.28, "v": -5.62, "face": -5.16, "breast": 1.42}
BED = {"u": 6.85, "half": 0.98, "head": 5.80, "foot": 3.62, "top": 0.72, "tall": 2.75}
COFFIN = {"u": 2.35, "v": 4.30, "long": 2.08, "base": 0.34, "deep": 0.46, "dais": (1.55, 1.02)}
ORGAN = (2.35, -4.80, 4.05)
TABLE = {"u": 6.85, "v": -3.52, "top": 0.77}
CHANDELIERS = ((2.37, 0.0, 3.25), (6.85, 0.0, 3.25))
STANDS = ((0.66, 2.55), (4.05, 5.35), (3.90, -2.75), (5.30, 2.95))
BALCONY = {"u": (FRONT + THICK, FRONT + THICK + 2.30), "half": 2.55, "rail": 1.02}
MOON = (math.radians(5.0), math.radians(15.5))
"""How far to the left of straight ahead, and how high."""
PLACE = Matrix.Translation((1.35, 2, 0))


def pointed(share):
    """Height of a pointed arch, both ways in shares of its half width, for the proportions of the vault."""
    reach = (1 + (RISE / 2.0) ** 2) / 2
    return math.sqrt(max(reach**2 - (reach - 1 + abs(share)) ** 2, 0)) / (RISE / 2.0)


def head(opening, steps=18, grow=0.0):
    """The outline of a pointed opening, from its lower right corner round."""
    half, rise, v, spring = opening["half"] + grow, opening["rise"] + grow * 1.5, opening["v"], opening["spring"]
    reach = (half**2 + rise**2) / (2 * half)
    curve = lambda x: math.sqrt(max(reach**2 - (reach - half + abs(x)) ** 2, 0))
    top = math.acos((reach - half) / reach)
    side = [(half - reach + reach * math.cos(top * k / steps)) for k in range(steps + 1)]
    arch = [(v + x, spring + curve(x)) for x in side] + [(v - x, spring + curve(x)) for x in side[-2::-1]]
    return [(v - half, opening["low"] - grow), (v + half, opening["low"] - grow), *arch]


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
