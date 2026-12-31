"""Where everything in the diner is: out from the hotel's door, across to the left, and up."""

import math

from mathutils import Matrix

BACK, FRONT, LEFT, RIGHT = 0.12, 6.30, 5.40, -5.90
SKIN = 0.14
HIGH, SOFFIT, LEDGE = 2.98, 2.56, 0.85
SILL, HEAD = 0.96, 2.28
PANES = ((-5.62, -0.98), (0.98, 5.12))
DOOR = 0.52
DOOR_HIGH = 2.12
COUNTER = {"u": (1.66, 2.30), "v": (-5.05, -1.25), "top": 0.96}
BACKBAR = {"u": (BACK, 0.72), "v": (-5.30, -0.95), "top": 0.92}
STOOLS = tuple((2.78, -1.75 - 0.66 * k) for k in range(5))
BOOTHS = (-2.15, -4.45)
TABLE = {"u": (5.02, 6.24), "wide": 0.70, "top": 0.755}
BED, BED_RADIUS, SHELL = (4.60, 3.72), 1.12, 1.44
BED_TOP = 0.56
OPENING = (math.radians(222), math.radians(62))
JUKEBOX = (0.46, 1.38)
GUM = ((0.34, 2.055), (0.34, 2.345))
CABINETS = ((0.52, 2.84), (0.52, 3.70))
CABINET_WIDE = 0.68
SCREEN = {"u": 0.545, "z": 1.30, "wide": 0.50, "tall": 0.40, "tilt": 20}
HATCH = {"u": (0.90, 2.30), "z": (1.10, 1.82)}
KITCHEN = {"u": (0.16, 3.30), "v": (-8.30, -6.02), "z": 2.60}
PIES = (1.98, -4.62)
TV = (5.72, -5.42, 2.10)
KERB = 8.20
FACE = (-8.55, 6.80)
YARD = {"u": 19.2, "v": 8.7}
LOT = -0.13
GROUND = {"u": (KERB, 34.0), "v": (-17.0, 17.0)}
CAR = (11.3, 2.55)
POLE = (16.4, -6.6)
PLACE = Matrix.Translation((1.35, 2, 0))


def around(centre, radius, turn, z=0.0):
    return (centre[0] + radius * math.cos(turn), centre[1] + radius * math.sin(turn), z)


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
