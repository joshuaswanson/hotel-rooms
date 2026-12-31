"""Where everything in the cable car is: out from the hotel's door, across to the left, and up."""

from mathutils import Matrix

BACK, FRONT, HALF, HIGH = 0.12, 4.40, 4.60, 2.62
WALL = 0.10
SILL, HEAD = 0.55, 2.42
BAYS = ((-4.42, -2.92), (-2.72, -1.02), (1.02, 2.72), (2.92, 4.42))
LOOKOUT = (-0.82, 0.82)
GLASS = {"u": (1.12, 3.59), "v": (-0.61, 1.75)}
SKYLIGHT = {"u": (1.50, 2.90), "v": (-0.72, 0.72)}
EXIT = {"u": (1.75, 2.65), "tall": 2.06}
PORCH = {"u": (1.0, 3.4), "to": 6.10}
HANGER = {"u": 2.25, "rope": 6.30, "gauge": 0.42}
LEVER = (3.86, -4.16, 1.02)
PLACE = Matrix.Translation((1.35, 2, 0))


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
