"""The shape of the rock the lighthouse stands on, as heights over a flat map."""

import math

import numpy as np
from lighthouse_plan import *

SEAWARD = 21.0


def _hash(x, y, seed):
    return np.abs(np.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453) % 1


def noise(x, y, seed):
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a, b, c, d = (_hash(ix + i, iy + j, seed) for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, seed, octaves=5):
    total, size = 0.0, 0.5
    for k in range(octaves):
        total, size = total + size * noise(x * 2**k + 17.3 * k, y * 2**k - 9.1 * k, seed + k), size / 2
    return total


def cracks(x, y, seed):
    """Distance to the nearest joint between blocks, and a number for each block."""
    ix, iy = np.floor(x), np.floor(y)
    near, second, block = np.full(np.shape(x), 9.0), np.full(np.shape(x), 9.0), np.zeros(np.shape(x))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            px, py = ix + i + 0.12 + 0.76 * _hash(ix + i, iy + j, seed), iy + j + 0.12 + 0.76 * _hash(ix + i, iy + j, seed + 5)
            d = np.hypot(x - px, y - py)
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            block = np.where(closer, _hash(ix + i, iy + j, seed + 9), block)
            near = np.minimum(near, d)
    return second - near, block


smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
PATH = [(8.3, 0.0), (10.4, 0.15), (12.2, -0.55), (14.2, -0.35), (16.0, 0.9), (17.6, 1.6)]


#: Where the boat lies: out, left, and the way it points.
BOAT = (9.0, 4.3, math.radians(118))


def path_at(u, v):
    """Distance to the middle of the path, and the height it is cut at."""
    near, height, run = np.full(np.shape(u), 99.0), np.zeros(np.shape(u)), 0.0
    for (a, b), (c, d) in zip(PATH, PATH[1:]):
        long = math.hypot(c - a, d - b)
        t = np.clip(((u - a) * (c - a) + (v - b) * (d - b)) / long**2, 0, 1)
        far = np.hypot(u - a - t * (c - a), v - b - t * (d - b))
        here = -0.12 - 0.115 * np.maximum(run + t * long - 1.4, 0)
        height, near = np.where(far < near, here, height), np.minimum(near, far)
        run += long
    return near, height


def height(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    wx, wy = u + 2.4 * (fbm(u * 0.22, v * 0.22, 3) - 0.5), v + 2.4 * (fbm(u * 0.22, v * 0.22, 8) - 0.5)
    long = np.where(wx > 6, (wx - 6) / 13.2, (wx - 6) / 12.0)
    reach = np.sqrt(long**2 + (wy / (9.6 + 0.10 * np.clip(wx, 0, 16))) ** 2)
    slope = smooth(0.62, 1.55, reach)
    top = 0.35 + 1.9 * (fbm(u * 0.17 + 4, v * 0.17, 21) - 0.47) + 1.25 * smooth(4.2, 7.5, np.abs(v)) * smooth(1.2, 0.7, reach) - 0.085 * np.maximum(u - 8, 0)
    raw = top - 11.5 * slope**1.15
    lean = raw + 0.20 * u + 0.12 * v
    ledge, drop = np.floor(lean / 0.62), lean / 0.62 - np.floor(lean / 0.62)
    steps = (ledge + smooth(0.60, 0.98, drop)) * 0.62 - 0.20 * u - 0.12 * v
    joint, block = cracks(wx * 0.62 + 0.3 * wy, wy * 0.42, 4)
    fine, chip = cracks(u * 1.7 + 0.8 * noise(v, u, 6), v * 1.35, 14)
    rock = raw * 0.30 + steps * 0.70 + 0.46 * (block - 0.5) - 0.42 * (1 - smooth(0.0, 0.13, joint)) + 0.11 * (chip - 0.5) - 0.10 * (1 - smooth(0.0, 0.10, fine)) + 0.22 * (fbm(u * 1.3, v * 1.3, 33) - 0.5) + 0.05 * (fbm(u * 6, v * 6, 40, 3) - 0.5)
    rock = np.where(np.hypot(u - CENTRE, v) < 7.4, np.minimum(rock, 0.55 + 0.9 * smooth(4.4, 7.4, np.hypot(u - CENTRE, v)) + 0.25 * (block - 0.5)), rock)
    near, cut = path_at(u, v)
    worn = cut + 0.025 * (fbm(u * 2.2, v * 2.2, 50) - 0.5) + 0.05 * smooth(0.45, 0.85, near)
    rock = rock + (np.minimum(rock, cut + 1.5) - rock) * smooth(2.6, 1.2, near)
    rock = worn + (rock - worn) * smooth(0.72, 1.35, near + 0.28 * (fbm(u * 1.4, v * 1.4, 61) - 0.5))
    along, across = (u - BOAT[0]) * math.cos(BOAT[2]) + (v - BOAT[1]) * math.sin(BOAT[2]), (v - BOAT[1]) * math.cos(BOAT[2]) - (u - BOAT[0]) * math.sin(BOAT[2])
    clear = smooth(1.5, 1.0, np.maximum(np.abs(along) / 1.75, np.abs(across) / 0.85))
    rock = rock + (0.30 + 0.07 * (block - 0.5) + 0.05 * (fbm(u * 2.4, v * 2.4, 77) - 0.5) - rock) * clear
    foot = np.hypot(u - CENTRE, v)
    return np.where(foot < 4.95, np.minimum(rock, -0.12 + 0.18 * smooth(4.55, 4.95, foot)), rock)
