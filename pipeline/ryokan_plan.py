"""Where everything stands in the ryokan and its garden.

`u` runs from the hotel door towards the garden, `v` to the left, `z` up. src/ryokan.js repeats `pond_edge` and `bridge_height`.
"""

import math

from pathlib import Path

import numpy as np

GROVE = Path(__file__).resolve().parent.parent / "build" / "grove.npz"

HALL, ROOM, HALF, FRONT, VERANDA = 1.35, 1.47, 2.73, 6.02, 7.45
MAT, SOIL = 0.15, -0.30
CEILING, HEAD = 3.0, 2.72
WATER, BATH_WATER = -0.52, -0.2
POND = (12.9, -0.4, 2.35, 3.7)
BATH = (10.0, -5.7, 1.75, 1.45)
GRAVEL = (7.95, 1.75)
RAKED = {"size": (2.7, 5.0), "stones": ((0.95, 1.35, 0.46), (1.75, 3.55, 0.36), (1.05, 3.95, 0.26))}
BRIDGE = ((10.25, -0.75), (15.75, -1.75), 0.62, 0.98)
TORII = (18.6, -4.7, -48.0)
BENCH = (18.2, 3.1, 24.0)
SUN_AT, SUN_UP = 48.0, 27.0
SUN = np.array([math.cos(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_UP))])
EDGE, SIDE = 21.0, 9.3

def smooth(low, high, x):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def pond_edge(u, v):
    """Metres outside the water's edge; negative over the pond."""
    x, y = (np.asarray(u) - POND[0]) / POND[2], (np.asarray(v) - POND[1]) / POND[3]
    angle = np.arctan2(y, x)
    rim = 1 + 0.10 * np.sin(3 * angle + 1.0) + 0.06 * np.sin(5 * angle + 0.4)
    return (np.hypot(x, y) / rim - 1) * (POND[2] + 0.5 * (POND[3] - POND[2]) * np.sin(angle) ** 2)


def bath_edge(u, v):
    x, y = (np.asarray(u) - BATH[0]) / BATH[2], (np.asarray(v) - BATH[1]) / BATH[3]
    angle = np.arctan2(y, x)
    return (np.hypot(x, y) / (1 + 0.07 * np.sin(3 * angle + 2)) - 1) * BATH[3]


def along_bridge(u, v):
    (u0, v0), (u1, v1), _, _ = BRIDGE
    long = math.hypot(u1 - u0, v1 - v0)
    du, dv = (u1 - u0) / long, (v1 - v0) / long
    return ((u - u0) * du + (v - v0) * dv) / long, -(u - u0) * dv + (v - v0) * du


def bridge_height(t):
    return SOIL + 0.05 + BRIDGE[2] * (1 - (2 * t - 1) ** 2)


STEPS = [(8.55, 0.28), (9.1, -0.1), (9.62, -0.5), (16.35, -1.98), (16.95, -2.5), (17.45, -3.15), (17.85, -3.85), (16.75, -1.15), (17.1, -0.4), (17.3, 0.4), (17.35, 1.2), (17.3, 1.98), (8.75, -0.75), (8.7, -1.45), (8.6, -2.15), (8.65, -2.85), (8.75, -3.5)]


class Grove:
    """What make_grove.py grew: limbs and canes as (points, radii), one row per spray, and the lie of the land."""

    def __init__(self):
        saved = np.load(GROVE)
        cut = lambda name: list(zip(*(np.split(saved[f"{name}_{part}"], np.cumsum(saved[f"{name}_counts"])[:-1]) for part in ("points", "radii"))))
        self.limbs, self.canes, self.rows = cut("limbs"), cut("canes"), saved["rows"]
        self.bark = saved["bark"]
        self.us, self.vs, self.heights = saved["us"], saved["vs"], saved["heights"]

    def ground(self, u, v):
        i, j = np.clip(np.interp(u, self.us, np.arange(len(self.us))), 0, len(self.us) - 1.001), np.clip(np.interp(v, self.vs, np.arange(len(self.vs))), 0, len(self.vs) - 1.001)
        a, b, s, t = int(i), int(j), i % 1, j % 1
        h = self.heights
        return float((h[b, a] * (1 - s) + h[b, a + 1] * s) * (1 - t) + (h[b + 1, a] * (1 - s) + h[b + 1, a + 1] * s) * t)
