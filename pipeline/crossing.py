"""Where the rope bridge runs and where the night station stands, in the treehouse's own coordinates."""

import math

from mathutils import Matrix, Vector

START, END, SAG = Vector((9.22, 2.25, 0)), Vector((17.7, 5.9, 0.7)), 0.95
HUB, HUB_RADIUS = Vector((22, 6.6, 0.7)), 0.8
FACING = math.degrees(math.atan2(END.y - HUB.y, END.x - HUB.x))
WALL, PLATFORM, EAVE, EAVE_Z, CROWN_Z = 3.3, 4.34, 4.62, 2.3, 5.15
TREEHOUSE = Matrix.Translation((-1.35, -6, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
STATION = Matrix.Translation(HUB) @ Matrix.Rotation(math.radians(FACING), 4, "Z")


def deck(t):
    return START.lerp(END, t) - Vector((0, 0, SAG * 4 * t * (1 - t)))


def hub_path():
    lean = Vector((0.5, -0.7, 0))
    base, top = Vector((HUB.x, HUB.y, -25)), Vector((HUB.x, HUB.y, 24))
    return [base - lean, base.lerp(top, 0.18) - lean * 0.5, base.lerp(top, 0.5), base.lerp(top, 0.75) + lean * 0.4, top + lean]


def hub_radii(radius=HUB_RADIUS):
    return [radius * 2.1, radius * 1.25, radius, radius * 0.85, radius * 0.6]


def in_station(point, margin=0.0):
    away = Vector((point[0] - HUB.x, point[1] - HUB.y)).length
    low, high = HUB.z - 0.25, HUB.z + CROWN_Z + 0.45
    roof = HUB.z + CROWN_Z - (CROWN_Z - EAVE_Z) * max(0, away - 1.0) / (EAVE - 1.0) + 0.35
    return away < EAVE + margin and low - margin < point[2] < min(high, roof) + margin


def on_bridge(point, margin=0.0):
    """Whether something growing at `point` would hang where people walk."""
    way = END - START
    t = ((point[0] - START.x) * way.x + (point[1] - START.y) * way.y) / (way.x ** 2 + way.y ** 2)
    beside = abs((point[0] - START.x) * way.y - (point[1] - START.y) * way.x) / math.hypot(way.x, way.y)
    return 0 < t < 1 and beside < 0.45 + margin and -margin < point[2] - deck(t).z < 2.1 + margin
