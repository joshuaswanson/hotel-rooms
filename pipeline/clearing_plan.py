"""The lie of the garden outside the gingerbread house. src/clearing.js walks on the same ground."""

import math

import numpy as np

RIVER = {"u": 16.6, "sway": 0.8, "wave": 0.32, "half": 1.30, "level": -0.50}
BRIDGE = {"half": 0.66, "reach": 2.05, "rise": 0.46}
LIMIT = {"out": 23.2, "side": 7.6, "near": 7.95}
SILL = -0.05


def smooth(low, high, x):
    t = np.clip((np.asarray(x, float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def river(v):
    """How far out the middle of the chocolate runs."""
    return RIVER["u"] + RIVER["sway"] * np.sin(RIVER["wave"] * np.asarray(v, float))


def ground(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    roll = 0.15 * np.sin(0.55 * u + 1.0) * np.sin(0.5 * v + 0.4) * smooth(9.0, 12.0, u)
    hills = 1.5 * smooth(8.2, 17.0, np.abs(v)) + 1.7 * smooth(23.5, 34.0, u)
    lumps = 0.45 * np.sin(0.31 * u + 0.8 * np.sin(0.2 * v)) * np.cos(0.27 * v) * np.maximum(smooth(8.0, 16.0, np.abs(v)), smooth(24.0, 34.0, u))
    off = np.abs(u - river(v))
    valley = smooth(1.6, 8.0, off)
    bank = smooth(RIVER["half"] + 0.75, RIVER["half"] - 0.25, off)
    return (SILL + roll + (hills + lumps) * valley) * (1 - bank) + (RIVER["level"] - 0.30) * bank


def deck(u):
    """The top of the bridge."""
    s = (np.asarray(u, float) - RIVER["u"]) / BRIDGE["reach"]
    return SILL + 0.02 + BRIDGE["rise"] * np.cos(np.clip(s, -1, 1) * math.pi / 2) ** 1.0
