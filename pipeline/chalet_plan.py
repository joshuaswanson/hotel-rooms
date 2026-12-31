"""Where everything stands in the chalet and on the alp in front of it.

`u` runs from the hotel door towards the mountains, `v` to the left, `z` up. src/alp.js reads the ground from what `Alp` saves.
"""

import math

import numpy as np

ROOM, HALF, FRONT = 0.12, 3.3, 7.0
EAVES, RIDGE = 2.55, 3.95
WALL = 0.16
GALLERY = {"deep": 1.62, "half": 4.35, "rail": 1.0}
DOOR = {"half": 0.62, "tall": 2.08}
FRONT_WINDOWS = ((-2.95, -1.26), (1.26, 2.95))
SIDE_WINDOWS = ((2.35, 3.45), (4.75, 6.45))
SILL, HEAD = 0.92, 1.98
SOIL = -1.3
STAIR = {"u": (7.24, 8.44), "v": 4.35, "steps": 7, "tread": 0.29}
BEARING = 105.0
SUN_AT, SUN_UP = -130.0, 47.9
SUN = np.array([math.cos(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_AT)) * math.cos(math.radians(SUN_UP)), math.sin(math.radians(SUN_UP))])
TRACK = 30.5
FENCE = 25.0
TROUGH = (12.6, 5.4)
BENCH = (14.4, -4.6)
BARN = (19.5, 15.5, 24.0)


def smooth(low, high, x):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def rolling(u, v):
    """Hummocks: a sum of a few slow waves that never line up."""
    return 0.5 * np.sin(u * 0.31 + 1.1 * np.sin(v * 0.13)) * np.cos(v * 0.27 + 0.6) + 0.3 * np.sin(u * 0.53 - v * 0.41 + 2.0) + 0.2 * np.sin(v * 0.83 + u * 0.21)


def track_at(v):
    """How far out the railway runs past a point to the side."""
    v = np.asarray(v, float)
    return TRACK - 0.0016 * v**2 - 0.0006 * v * np.abs(v)


def track_level(v):
    return -7.6 + 0.022 * np.asarray(v, float)


def ground(u, v):
    """The alp: cut into the hill behind the house and level about it, then falling away to the railway and the lip of the valley."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    down = np.maximum(u - 12.5, 0)
    height = SOIL - 0.05 * np.maximum(u - 8.6, 0) - 0.36 * down * smooth(0, 9, down)
    height = height + 0.34 * np.maximum(5.5 - u, 0) * np.maximum(smooth(4.6, 9, np.abs(v)), smooth(-0.3, -11, u)) + 0.10 * np.maximum(np.abs(v) - 9, 0) * smooth(16, 4, u)
    rough = smooth(1.5, 7, np.maximum(u - 9.5, np.abs(v) - 5.5))
    height = height + rolling(u, v) * 0.42 * rough
    ledge = np.abs(u - track_at(v))
    height = height + (track_level(v) - 0.12 - height) * smooth(5.4, 2.0, ledge)
    past = np.maximum(u - track_at(v) - 3.2, 0)
    height = height - 0.55 * past - 0.035 * past**2
    barn = np.hypot(u - BARN[0], v - BARN[1])
    level = SOIL - 0.05 * (BARN[0] - 8.6) - 0.36 * (BARN[0] - 12.5) * smooth(0, 9, BARN[0] - 12.5) + 0.65
    return height + (level - height) * smooth(6.5, 3.4, barn)


def path_edge(u, v):
    """Metres from the middle of the trodden path: from the foot of the steps past the trough to the bench."""
    places = [(7.8, 6.9), (9.4, 7.3), (11.4, 6.6), (12.6, 3.6), (13.4, 0.2), (13.6, -4.2)]
    best = np.full(np.broadcast(u, v).shape, 1e9)
    for (a, b), (c, d) in zip(places, places[1:]):
        t = np.clip(((u - a) * (c - a) + (v - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(u - a - (c - a) * t, v - b - (d - b) * t))
    return best


COWS = ((17.2, 3.4, 200.0), (21.2, -1.6, 118.0), (21.8, 7.4, 262.0), (16.6, -8.4, 32.0), (23.0, -8.6, 170.0), (15.5, 20.0, 300.0), (20.5, -18.5, 70.0), (23.5, -21.5, 205.0))
CHALETS = ((9.0, 31.0, -32.0, 1.0), (24.0, 41.0, -52.0, 0.9), (13.0, -34.0, 38.0, 1.05), (27.5, -46.0, 58.0, 0.9), (-6.0, 47.0, -10.0, 1.1))
NEAR = {"u": (6.6, 27.0), "v": (-14.0, 14.0), "step": 0.1}
