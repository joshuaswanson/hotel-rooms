"""Where everything in the bunker is: out from the hotel's door, across to the left, and up."""

import math

from mathutils import Matrix, Vector

ROOM, LONG, RADIUS, SPRING = 0.12, 9.4, 2.5, 0.25
CROWN = RADIUS + SPRING
WALL = 0.36
DOORWAY = {"half": 0.55, "tall": 2.08}
STAIR_HINGE, STAIR_LEAF = Vector((LONG - 0.09, DOORWAY["half"] + 0.08, 0)), 1.20
STAIR = {"from": 10.55, "steps": 24, "rise": 0.175, "tread": 0.28, "half": 0.92}
TOP = STAIR["steps"] * STAIR["rise"]
LANDING = {"from": STAIR["from"] + STAIR["steps"] * STAIR["tread"], "to": 19.6, "half": 1.7, "tall": 2.75}
FACE = 20.2
HOLE = {"radius": 1.08, "up": TOP + 0.98}
HINGE = Vector((FACE + 0.16, 1.52, HOLE["up"]))
PLACE = Matrix.Translation((-1.35, 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z")


def half_width(z):
    """From the middle of the vault to its steel at this height."""
    return math.sqrt(max(RADIUS**2 - (z - SPRING) ** 2, 0))


def tread(u):
    """How high the floor is this far out."""
    return min(max((u - STAIR["from"]) / STAIR["tread"], 0), STAIR["steps"]) * STAIR["rise"]


def to_world(p):
    return [round(x, 4) for x in (-1.35 - p[0], p[2], -2 + p[1])]
