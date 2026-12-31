"""The fire stairs behind the far end of the corridor: their measurements, and the fire door every floor has to them.

Everything is measured in the corridor's frame. The door stands at y = -14 and the stairs lie beyond it.
"""

from corridor_door import join_leaf
from elevator import metals
from kit import *

DOOR_AT, HALF = -14.0, 0.46
STOREY, STEPS = 3.3, 9
RISE, RUN = STOREY / 2 / STEPS, 0.27
SIDE, SPINE = 1.25, 0.06
NEAR, EDGE = -14.2, -16.0
TURN, FAR = EDGE - RUN * (STEPS - 1), -19.4
HINGE = (-HALF + 0.005, DOOR_AT - 0.1)


def paint():
    return material("firedoor", (0.42, 0.37, 0.31), 0.45)


def fire_exit(name="door_fire"):
    """The frame and the hotel's face of the door, with a bar to push."""
    c, trim, y = metals(), material("trim", (0.78, 0.74, 0.67), 0.38), DOOR_AT
    for side in (-1, 1):
        span(side * HALF, y - 0.1, 0, side * (HALF + 0.07), y + 0.03, 2.1, trim, bevel=0.005)
        span(side * (HALF - 0.012), y - 0.05, 0, side * HALF, y - 0.028, 2.1, trim, bevel=0.002)
    span(-HALF - 0.07, y - 0.1, 2.1, HALF + 0.07, y + 0.03, 2.17, trim, bevel=0.005), span(-HALF, y - 0.05, 2.088, HALF, y - 0.028, 2.1, trim, bevel=0.002)
    span(-HALF, y - 0.1, -0.03, HALF, y + 0.004, 0.005, c["steel"], bevel=0.002)
    face = y - 0.052
    parts = [span(-HALF + 0.005, face - 0.022, 0.01, HALF - 0.005, face, 2.095, paint(), bevel=0.003)]
    parts.append(span(-0.38, face, 0.03, 0.38, face + 0.003, 0.27, c["steel"], bevel=0.001))
    for x in (-0.36, 0.36):
        parts.append(span(x - 0.035, face, 0.97, x + 0.035, face + 0.05, 1.07, c["black"], bevel=0.006))
    parts.append(span(-0.33, face + 0.022, 0.99, 0.33, face + 0.062, 1.05, c["steel"], bevel=0.012))
    parts.append(span(-0.12, face, 1.3, 0.12, face + 0.004, 1.85, material("wiredglass", (0.03, 0.035, 0.04), 0.1), bevel=0.001))
    for x in (-0.13, 0.13):
        parts.append(span(x - 0.012, face, 1.28, x + 0.012, face + 0.012, 1.87, paint(), bevel=0.003))
    for z in (1.28, 1.87):
        parts.append(span(-0.142, face, z - 0.012, 0.142, face + 0.012, z + 0.012, paint(), bevel=0.003))
    return join_leaf(parts, name, (*HINGE, 0))


def beside(centre):
    """Turns what `fire_exit` builds to stand in the elevator's wall instead."""
    return Matrix.Translation((centre, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
