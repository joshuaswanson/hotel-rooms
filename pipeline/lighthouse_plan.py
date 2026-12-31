"""Measurements of the lighthouse, in metres out from the hotel's door, to the left, and up from the keeper's floor. Angles are in degrees round the tower from straight out, turning left."""

import math

CENTRE, INNER, OUTER = 4.0, 3.3, 4.45
STORE, LANTERN = 3.2, 9.2
DOORWAY = {"half": 0.5, "tall": 2.12, "out": 8.2}
#: The stair starts at `foot` and winds to the right up the wall.
STAIR = {"foot": -62.0, "inner": 2.36, "sweep": 405.0}
#: Windows as [angle, half the width in degrees, sill, head]
WINDOWS = [(47.0, 6.0, 1.12, 1.98), (-31.0, 6.0, 1.3, 2.0), (92.0, 4.6, 1.28, 1.76), (30.0, 5.5, 7.0, 7.95), (100.0, 5.0, 5.75, 6.55), (5.0, 7.0, 4.32, 5.2)]
GLASS = {"sill": LANTERN + 0.85, "head": LANTERN + 3.0, "mid": LANTERN + 2.1, "radius": 3.24, "panes": 16}
#: The bay of the glazing that opens onto the gallery, between two posts.
GALLERY = {"from": 60.5, "to": 74.5, "hinge": 3.268}
#: The stair levels out beside the storeroom, where its rail is open, in degrees turned from the foot.
LANDING = (126.4, 152.0)
#: Risers below the landing and above it.
RISERS = (17, 33)


def polar(radius, angle, z=0.0):
    a = math.radians(angle)
    return (CENTRE + radius * math.cos(a), radius * math.sin(a), z)


def treads():
    """Every tread as the degrees turned where it starts and ends, and its height."""
    (low, high), (below, above) = LANDING, RISERS
    step = low / (below - 1)
    yield from ((step * k, step * (k + 1), STORE * (k + 1) / below) for k in range(below - 1))
    yield low, high, STORE
    step = (STAIR["sweep"] - high) / above
    yield from ((high + step * k, high + step * (k + 1), STORE + (LANTERN - STORE) * (k + 1) / above) for k in range(above))


def stair_height(turned):
    """Height of the tread `turned` degrees on from the foot."""
    return next((z for _, end, z in treads() if turned < end), LANTERN)


def stair_slope(turned):
    """Height of the line that touches the back of every tread."""
    (low, high), (below, _) = LANDING, RISERS
    if turned <= low:
        return max(turned, 0) / low * STORE * (below - 1) / below
    return STORE + max(turned - high, 0) / (STAIR["sweep"] - high) * (LANTERN - STORE)


def stair_turn(z):
    """Degrees turned by the time the stair has climbed to `z`, counting the whole landing as climbed."""
    (low, high), (below, _) = LANDING, RISERS
    if z < STORE:
        return min(z / (STORE * (below - 1) / below), 1) * low
    return high + (z - STORE) / (LANTERN - STORE) * (STAIR["sweep"] - high)


#: The rock's heights are kept on a square grid that starts six metres behind the tower's middle.
ROCK_SPAN, ROCK_GRID = 64.0, 512
ROCK_CORNER = (CENTRE + 6 + ROCK_SPAN / 2 - ROCK_SPAN, -ROCK_SPAN / 2)


def outside_radius(z):
    return OUTER + 0.05 - 0.033 * max(z, 0) + (0.35 * min(-z / 1.5, 1) ** 1.5 if z < 0 else 0)
