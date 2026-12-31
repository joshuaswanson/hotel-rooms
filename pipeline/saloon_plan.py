"""Where everything stands in the saloon and on Main Street.

`u` runs from the saloon's back wall to its doors and down the street, `v` to the left, `z` up from the saloon's floor.
Two rooms lie side by side over the front of the bar. The one on the left is the guest's, and the hotel's door opens into it at `ORIGIN`.
"""

import math

import numpy as np

FRONT, HALF, CEILING, WALL = 9.2, 4.2, 6.4, 0.2
UPSTAIRS = 3.6
ORIGIN = (4.3, 1.55, UPSTAIRS)
ROOM = {"back": 4.2, "right": -0.45, "under": 3.36, "door": 3.45, "other": -2.35}
GALLERY = {"u": 1.5, "deep": 0.3, "landing": 2.62, "walk": 2.75, "brow": 3.1}
STAIR = {"u": (1.56, 2.56), "top": -3.2, "run": 0.26, "steps": 20}
LOFT = {"v": (0.95, 2.15), "z": (4.15, 5.5)}
WINDOW = {"v": (1.4, 3.7), "z": (0.85, 2.95)}
ENTRY = {"half": 0.8, "top": 2.6}
PORCH, STREET = 11.9, -0.42
BOARDWALK, KERB, FACADE = -0.2, 7.5, 9.6
SUN_AT, SUN_UP = 14.0, 17.0
SUN = np.array([math.cos(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_UP))])
FOOT = STAIR["top"] + STAIR["run"] * (STAIR["steps"] - 1)
LIMIT = {"u": 46.0, "v": 9.0}

# side, u0, u1, height of the false front, siding, trim, crown, lettering
SHOPS = [
    ("general", 1, 14.4, 23.0, 6.6, "creamsiding", "greentrim", "stepped", "GENERAL STORE"),
    ("bank", 1, 25.6, 32.8, 7.2, "townbrick", "creamtrim", "arched", "FIRST BANK"),
    ("barber", 1, 33.2, 38.6, 5.4, "bluesiding", "creamtrim", "flat", "BARBER & BATHS"),
    ("hotel", 1, 42.0, 53.0, 9.4, "ochresiding", "redtrim", "arched", "GRAND HOTEL"),
    ("sheriff", -1, 14.8, 21.0, 5.0, "townbrick", "browntrim", "flat", "SHERIFF"),
    ("assay", -1, 21.4, 27.2, 6.0, "greysiding", "redtrim", "stepped", "ASSAY OFFICE"),
    ("undertaker", -1, 30.4, 36.0, 5.8, "greensiding", "browntrim", "arched", "UNDERTAKER"),
    ("drygoods", -1, 36.4, 44.4, 7.4, "redsiding", "creamtrim", "stepped", "DRY GOODS"),
    ("telegraph", -1, 47.6, 53.0, 5.2, "creamsiding", "browntrim", "flat", "TELEGRAPH"),
]
LIVERY = (56.5, 67.0, 9.6)
CHURCH = (60.0, -13.5)
WATER_TOWER = (57.0, -21.0)
WINDMILL = (36.0, 24.0)


def smooth(low, high, x):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def wander(u, v, scale, seed=0):
    """Gentle rolling noise around zero."""
    a, b = np.asarray(u) / scale + seed * 3.1, np.asarray(v) / scale - seed * 1.7
    return (np.sin(a * 2.1 + 1.3 * np.sin(b * 1.7)) + np.sin(b * 2.6 + 1.1 * np.sin(a * 1.9 + 2)) + 0.5 * np.sin(a * 5.2 + b * 4.1)) / 2.5


def ground(u, v):
    """The street: flat enough to walk, rutted by wheels, rolling away beyond the houses."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    away = smooth(14, 60, np.maximum(np.abs(v), np.maximum(u - 55, 6 - u)))
    height = STREET + 0.035 * wander(u, v, 3.0) + 0.9 * away * wander(u, v, 34, 1) + 0.3 * away * wander(u, v, 11, 2)
    for track in (-2.9, -1.45, 1.3, 2.75):
        bend = track + 0.35 * np.sin(u * 0.11 + 0.4 * track)
        height = height - 0.045 * np.exp(-(((v - bend) / 0.11) ** 2)) * smooth(14, 17, u) * (0.6 + 0.4 * np.sin(u * 0.7 + track)) + 0.02 * np.exp(-(((np.abs(v - bend) - 0.22) / 0.09) ** 2)) * smooth(14, 17, u)
    return height


def tread(v):
    """How high the slope of the stair is at `v`."""
    return UPSTAIRS * min(max((FOOT - v) / (FOOT - STAIR["top"]), 0), 1)
