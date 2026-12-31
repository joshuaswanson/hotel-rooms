"""Smooth noise over whole arrays."""

import numpy as np

table = np.random.default_rng(411).random((256, 256)) * 2 - 1


def value(x, y):
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = x - i, y - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    pick = lambda a, b: table[a & 255, b & 255]
    return (pick(i, j) * (1 - s) + pick(i + 1, j) * s) * (1 - t) + (pick(i, j + 1) * (1 - s) + pick(i + 1, j + 1) * s) * t


def fbm(x, y, octaves):
    total, size = 0.0, 1.0
    for k in range(octaves):
        total = total + size * value(x * 2.03**k + 17 * k, y * 2.03**k + 31 * k)
        size *= 0.5
    return total
