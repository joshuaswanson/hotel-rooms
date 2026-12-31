"""Where everything in the disco suite is: out from the hotel's door, across to the left, and up."""

from mathutils import Matrix

BACK, FRONT, LEFT, RIGHT = 0.12, 7.60, 5.20, -5.40
HIGH, DOME = 2.80, 3.06
HEART = (3.925, 0.0)
TILE, TILES = 0.55, 7
FLOOR = TILE * TILES / 2
STEP = 0.045
BALL = (*HEART, 2.32)
BALL_RADIUS = 0.36
RECESS = 2.20
PINS = tuple((HEART[0] + 1.95 * c, HEART[1] + 1.95 * s, 2.72) for c, s in ((0.79, 0.61), (-0.61, 0.79), (-0.79, -0.61), (0.61, -0.79)))
BED, BED_RADIUS, DAIS_RADIUS, DAIS = (3.925, 3.78), 1.10, 1.70, 0.16
BAYS = 6
PANE = (1.50, 2.34, 0.16)
BOOTH = {"u": (2.45, 4.75), "v": (-4.55, -3.85), "top": 0.98}
DECKS = ((2.95, -4.20), (4.25, -4.20))
SPEAKERS = ((1.35, -5.02), (5.85, -5.02))
BAR = {"v": (-3.05, -1.05), "deep": 0.46, "top": 0.98}
PLINTH = {"v": (0.95, 3.02), "deep": 0.72, "top": 0.16}
STANDS = ((2.12, 4.78), (5.73, 4.78))
TABLES = ((6.92, 2.02, 0.30, 0.50), (6.72, -4.35, 0.42, 0.42))
LAVA = ((6.98, 1.98, 0.50), (6.86, -4.46, 0.42), (6.56, -4.24, 0.42))
FIBRE = (0.36, -2.72, 0.98)
CHAIR = (6.55, 3.42)
PLACE = Matrix.Translation((1.35, 2, 0))


def bay(k):
    wide = (LEFT - RIGHT) / BAYS
    return RIGHT + wide * (k + 0.5)


def to_world(p):
    return [round(x, 4) for x in (1.35 + p[0], p[2], -2 - p[1])]
