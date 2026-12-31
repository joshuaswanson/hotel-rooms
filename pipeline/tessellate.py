"""Animals that fit themselves without gaps, found by interlock.py, and the plane filled with them.

A tile's outline runs round its edges in order. In `p3` the edges go in pairs that are each other turned a third about the corner between
them; in `p1` each edge is the opposite one moved across. Points are complex numbers.
"""

import cmath
import json
import math
from pathlib import Path

import numpy as np

THIRD = cmath.exp(2j * math.pi / 3)
#: Unit of length in metres of the lizards on the terrace, which the drawing and the live ones are cut to.
LIZARD = 0.30
BEASTS = json.loads((Path(__file__).parent / "beasts.json").read_text())


def turn(z, about, by):
    return (z - about) * by + about


class Tiling:
    """`copies` place the animal, each as (turn, shift, colour), over the two `steps` that repeat for ever."""

    def __init__(self, name, size=1.0, spin=0.0):
        beast = BEASTS[name]
        points = np.array([complex(*p) for p in beast["outline"]])
        middle, scale = points.mean(), size * cmath.exp(1j * spin)
        self.fit = lambda z: (z - middle) * scale
        self.sym, self.split, self.outline = beast["sym"], beast["split"], self.fit(points)
        self.lines = [(w * size, self.fit(np.array([complex(*p) for p in line]))) for w, line in beast["lines"]]
        self.dots = [(r * size, self.fit(complex(*p))) for r, p in beast["dots"]]
        t, (a, b, c), n = self.outline, self.split, len(points)
        if self.sym == "p3":
            centres = self.centres = [t[a], t[2 * a + b], t[2 * a + 2 * b + c]]
            back = lambda q: turn(turn(0, centres[0], THIRD), q, THIRD.conjugate())
            self.steps = back(centres[1]), back(centres[2])
            self.copies = [(THIRD**k, centres[0] - centres[0] * THIRD**k, k) for k in range(3)]
            self.colour = lambda i, j, k: k
        else:
            self.steps = t[(a + b + c + a) % n] - t[0], t[(a + b + a + b + c + c) % n] - t[a + b]
            self.copies = [(1, 0, 0)]
            beyond = t[(a + b + c + a + b) % n] - t[a]
            self.lean = 1 if abs(beyond - self.steps[0] - self.steps[1]) < 1e-3 * abs(beyond) else -1
            self.colour = lambda i, j, k: (i + self.lean * j) % 3

    def shear(self, box):
        """Bends the whole pattern the little that makes it repeat over an upright oblong, and gives that oblong's sides."""
        p, q = self.steps
        best = None
        for i, j, k, l in np.ndindex(9, 9, 9, 9):
            i, j, k, l = i - 4, j - 4, k - 4, l - 4
            if (self.sym == "p1" and (self.colour(i, j, 0) or self.colour(k, l, 0))) or i * l - j * k <= 0:
                continue
            x, y = i * p + j * q, k * p + l * q
            wide, tall = abs(x), abs(y)
            lean = abs((y / x).real * abs(x) / abs(y)) if x and y else 9
            cost = lean * 6 + abs(math.log(wide / box)) + abs(math.log(tall / box)) + 0.3 * abs(math.log(wide / tall))
            if best is None or cost < best[0]:
                best = cost, x, y
        _, x, y = best
        m = np.linalg.inv(np.array([[x.real, y.real], [x.imag, y.imag]]))
        self.oblong = abs(x), abs(y)
        spun = np.diag(self.oblong) @ m
        return lambda z: (spun[0, 0] * np.real(z) + spun[0, 1] * np.imag(z)) + 1j * (spun[1, 0] * np.real(z) + spun[1, 1] * np.imag(z))

    def over(self, reach):
        """Every copy whose middle is within `reach` of the origin."""
        p, q = self.steps
        area = abs((p.conjugate() * q).imag)
        far = int(reach * max(abs(p), abs(q)) / area) + 2
        for i in range(-far, far + 1):
            for j in range(-far, far + 1):
                for by, shift, k in self.copies:
                    if abs(shift + i * p + j * q) < reach + 2 * abs(p):
                        yield by, shift + i * p + j * q, self.colour(i, j, k)
