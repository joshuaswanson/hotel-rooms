"""Where everything stands in the hanok, its courtyard and the village below.

`u` runs from the hotel door south through the house and yard, `v` to the left (east), `z` up from the house's floor.
"""

import math

import numpy as np

HALF, FRONT, PORCH, EAVE = 3.3, 6.0, 7.7, 8.75
BAY = 1.1
HEAD, PLATE, MIDDLE, RIDGE = 2.28, 3.1, 3.72, 4.4
WING = 5.5
STONE, STEP, SOIL = -0.32, -0.16, -0.5
TERRACE = 8.5
WALL = {"u": 17.0, "v": 8.6, "top": 0.62, "side": 1.25}
JARS = (12.7, 4.7, 16.2, 7.9)
BENCH = (12.3, -3.7)
PERSIMMON = (14.3, -5.6)
GINKGOS = [(20.6, 8.6), (13.6, -11.6)]
MAPLES = [(9.4, 11.0), (21.6, -7.4)]
MOON_AT, MOON_UP = 24.0, 15.5
MOON = np.array([math.cos(math.radians(MOON_AT)) * math.cos(math.radians(MOON_UP)), math.sin(math.radians(MOON_AT)) * math.cos(math.radians(MOON_UP)), math.sin(math.radians(MOON_UP))])
DUSK_AT = -82.0


PORCH_SWING = 1.62


def smooth(low, high, x):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def wander(u, v, scale, seed=0):
    a, b = np.asarray(u) / scale + seed * 3.1, np.asarray(v) / scale - seed * 1.7
    return (np.sin(a * 2.1 + 1.3 * np.sin(b * 1.7)) + np.sin(b * 2.6 + 1.1 * np.sin(a * 1.9 + 2)) + 0.5 * np.sin(a * 5.2 + b * 4.1)) / 2.5


def ground(u, v):
    """Swept earth inside the walls; beyond them the hill drops away towards the city."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    yard = SOIL + 0.018 * wander(u, v, 2.6)
    south = np.maximum(u - 18.0, 0)
    fall = 5.0 * smooth(0, 6.5, south) + 0.13 * np.maximum(south - 6.0, 0)
    aside = np.maximum(np.abs(v) - 9.6, 0)
    fall = fall + (2.4 * smooth(0, 9, aside) + 0.05 * aside) * smooth(-14, 10, u) * (1 - 0.6 * smooth(0, 6.5, south))
    away = smooth(17.6, 24, np.maximum(u, np.abs(v) + 8.4))
    return yard - fall + 0.35 * away * wander(u, v, 14, 1)
