"""Measurements of the hideout, shared by its textures and its geometry. Metres; u runs in from the door, v to the left, z up."""

import random

DEPTH, HALF, TALL = 7.2, 3.2, 2.75
PANEL = DEPTH / 2
WINDOW = (-0.62, 2.18, 0.82, 2.22)
EXIT_V, EXIT_HALF, EXIT_TALL = -1.95, 0.46, 2.08
PANE = (-0.3, 0.3, 1.02, 1.9)
PAPERED = (4.15, 5.35, 0.95, 2.1)
CAVE_IN = (1.5, -2.2, 0.82)
"""Centre and rough radius of the hole in the ceiling."""


def floorboards():
    """Rows of (v0, v1, [(u0, u1, shade, fate)]); the same list lays the wood and paints it."""
    rng = random.Random(20)
    rows, v = [], -HALF - 0.02
    while v < HALF:
        wide = rng.choice((0.105, 0.12, 0.135))
        if v < 0 < v + wide + 0.06:
            wide = -v
        cuts = [-0.05, *sorted(rng.uniform(0.7, DEPTH - 0.6) for _ in range(rng.choice((1, 2, 2)))), DEPTH + 0.02]
        rows.append((v, v + wide, [(a, b, rng.uniform(0.74, 1.12), rng.random()) for a, b in zip(cuts, cuts[1:]) if b - a > 0.05]))
        v += wide
    return rows


def hole(centre, radius, seed, points=46, rough=0.3, squash=1.0):
    """A ragged outline for broken plaster."""
    import math

    rng = random.Random(seed)
    waves = [(k, rng.uniform(0, 6.28), rng.uniform(0.3, 1) * rough / k**0.8) for k in range(2, 13)]
    ring = []
    for i in range(points):
        t = i / points * math.tau
        r = radius * (1 + sum(size * math.sin(k * t + phase) for k, phase, size in waves))
        ring.append((centre[0] + r * math.cos(t), centre[1] + r * squash * math.sin(t)))
    return ring


HOLES = {
    "left": [((3.3, 0.62), 0.26, 3, 0.9), ((6.35, 2.2), 0.34, 9, 0.9)],
    "right": [((4.62, 0.95), 0.27, 14, 1.3), ((0.75, 2.05), 0.42, 5, 1.0), ((6.75, 0.42), 0.2, 6, 0.8)],
}
