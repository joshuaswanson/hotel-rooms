"""Where everything in the gingerbread house and its garden stands: out from the hotel's door, across to the left, and up."""

import math

from mathutils import Matrix, Vector

BACK, FRONT, HALF = 0.12, 7.60, 4.10
THICK = 0.20
EAVES, RIDGE = 2.35, 5.30
PITCH = math.atan2(RIDGE - EAVES, HALF)
TRUSSES = (1.35, 3.85, 6.35)
BEAM = 2.56
DOORWAY = {"v": 0.0, "half": 0.60, "low": 0.0, "spring": 1.56, "rise": 0.60}
WINDOWS = ({"v": 2.40, "half": 0.74, "low": 0.78, "spring": 1.78, "rise": 0.74}, {"v": -2.40, "half": 0.74, "low": 0.78, "spring": 1.78, "rise": 0.74})
SIDE = {"v": 2.55, "half": 0.56, "low": 0.95, "spring": 1.52, "rise": 0.56}
"""The window in the left wall; its `v` is how far out it is."""
ROSE = {"z": 3.62, "r": 0.74}
OVEN = {"u": 2.60, "wide": 0.96, "face": -3.12, "half": 0.43, "sill": 0.80, "spring": 0.98, "rise": 0.40}
BED = {"u": 5.10, "half": 0.86, "head": 4.02, "foot": 1.86, "top": 0.60}
TABLE = {"u": 5.35, "v": -2.05, "r": 0.66, "top": 0.74}
FOUNTAIN = (0.92, -2.28)
WARDROBE = {"v": 2.52, "half": 0.80, "deep": 0.56, "tall": 2.02}
CHANDELIERS = ((2.60, 0.0, 3.16), (5.10, 0.0, 3.16))
RUNNER = {"u": (0.45, 7.05), "half": 0.52}
SUN = Vector((math.cos(math.radians(27)) * math.cos(math.radians(15)), math.cos(math.radians(27)) * math.sin(math.radians(15)), math.sin(math.radians(27))))
"""Low over the garden, a little to the left of straight ahead."""
PLACE = Matrix.Translation((1.35, 2, 0))
STAND = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""Stands a flat outline up so that it faces out from the hotel, with its x running left."""
ALONG = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""The same for a wall that runs away from the hotel: x is how far out."""


def arch(opening, steps=22, grow=0.0):
    """The outline of a round-headed opening, from its lower right corner round."""
    half, rise, v, spring = opening["half"] + grow, opening["rise"] + grow, opening["v"], opening["spring"]
    turn = [k / steps * math.pi for k in range(steps + 1)]
    return [(v - half, opening["low"] - grow), (v + half, opening["low"] - grow), *((v + half * math.cos(t), spring + rise * math.sin(t)) for t in turn)]


def roof(v):
    """How high the ceiling is over a spot."""
    return RIDGE - (RIDGE - EAVES) * abs(v) / HALF


def to_world(p):
    return [round(float(x), 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
