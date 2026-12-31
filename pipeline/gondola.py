"""The car that hangs from the other pair of ropes: the build of the one with the hotel room in it, with benches for passengers and nothing too small to see from there."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
from bake import finish
from cablecar_house import ceiling, floor, hanger, porch, shell, sliding_door, stuff, weatherside
from cablecar_light import morning
from cablecar_plan import *
from cablecar_things import lanterns
from kit import *


TOO_FINE = ("studs", "standin")


def hall_side(c):
    """Boarded over where the other car has its hotel door."""
    span(BACK - WALL, -0.52, 0, BACK - 0.001, 0.52, 2.13, c["steel"], bevel=0)
    for k in range(20):
        span(BACK, -0.45, 0.005 + 0.104 * k, BACK + 0.014, 0.45, 0.005 + 0.104 * k + 0.1025, c["cedar"], bevel=0.0045)


def benches(c):
    """Slatted cedar, back to back down the middle and along the end."""
    for v0, v1 in ((1.15, 4.35), (-3.9, -1.2)):
        for s in (-1, 1):
            at = lambda x: 2.25 + s * x
            for k in range(4):
                a, b = sorted((at(0.10 + 0.105 * k), at(0.195 + 0.105 * k)))
                span(a, v0, 0.43, b, v1, 0.455, c["pale"], bevel=0.006)
            for k in range(4):
                a, b = sorted((at(0.030 + 0.006 * k), at(0.052 + 0.006 * k)))
                span(a, v0, 0.86 - 0.11 * k, b, v1, 0.955 - 0.11 * k, c["pale"], bevel=0.006)
        for v in np.linspace(v0 + 0.25, v1 - 0.25, 3):
            for s in (-1, 1):
                tube([(2.25 + s * 0.44, v, 0.0), (2.25 + s * 0.42, v, 0.42), (2.25 + s * 0.05, v, 0.42), (2.25 + s * 0.02, v, 0.94)], 0.017, c["iron"], resolution=3)


reset()
morning()
c = stuff()
shell(c), floor(c), ceiling(c), porch(c), weatherside(c, numbered=False), hanger(c)
hall_side(c), benches(c), sliding_door(c), lanterns(c)
colliders.clear()
for part in [thing for thing in bpy.data.objects if thing.name.startswith(TOO_FINE)]:
    bpy.data.objects.remove(part)
finish(
    "gondola",
    (),
    root=Matrix.Translation((-HANGER["u"], 0, 0)),
    resolution=2048,
    groups=("lamps", "window"),
    views=[((13.5, 3.5, 1.6), (2.2, 0, 1.6)), ((12.5, -7.0, 2.5), (2.2, -1, 2.4)), ((6.5, 0.6, 1.7), (2.2, 0.6, 1.2))],
)
