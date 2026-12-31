"""The lie of the land over the bunker: a bank with a door in it, a broken road, and flat ash as far as can be seen."""

import math

import numpy as np

from bunker_plan import FACE, TOP
from ruggedness import fbm

OUT = TOP - 0.40
YARD = {"to": 24.4, "half": 3.3}
ROAD = {"at": (36.5, -1.0), "along": (0.8, 0.6), "half": 3.1}
GRID, STEP, CORNER = (132, 160), 0.5, (12.0, -40.0)


def on_road(u, v):
    """How far along the road, and how far to its left."""
    (a, b), (s, t) = ROAD["at"], ROAD["along"]
    return (u - a) * s + (v - b) * t, (v - b) * s - (u - a) * t


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def height(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    rolling = 0.55 * fbm(u / 11, v / 11, 3) + 0.16 * fbm(u / 2.6 + 7, v / 2.6, 3) + 0.035 * fbm(u / 0.5, v / 0.5 + 3, 2)
    along, across = on_road(u, v)
    road = 1 - smooth(np.abs(across), ROAD["half"] + 0.1, ROAD["half"] + 3.2)
    ditch = -0.42 * np.exp(-((np.abs(across) - ROAD["half"] - 1.5) ** 2) / 0.55)
    ground = OUT + 0.05 + rolling * (1 - road) + ditch * (1 - smooth(-u, -26, -23)) + 0.03 * road * fbm(u / 1.3, v / 1.3 + 9, 2)
    bank = 4.15 * smooth(FACE + 0.6 - u, 0, 0.5) * np.exp(-((v / 7.4) ** 2) ** 1.5)
    spill = 2.6 * smooth(np.abs(v), YARD["half"] + 0.2, YARD["half"] + 1.0) * np.exp(-((np.abs(v) - 4.2) / 3.4) ** 2 * (np.abs(v) > 4.2)) * smooth(26.0 - u, 0, 6.0)
    ground = np.maximum(ground + bank, ground + spill * (u > FACE - 0.4))
    yard = (1 - smooth(u, YARD["to"] - 0.2, YARD["to"] + 1.4)) * (1 - smooth(np.abs(v), YARD["half"] - 0.1, YARD["half"] + 0.35)) * (u > FACE - 0.05)
    return ground * (1 - yard) + (OUT - 0.02) * yard
