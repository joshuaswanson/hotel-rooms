"""The elevator's car: walnut below, steel and mirror above, and a panel with a button for every floor."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from elevator import CAR, HALF, HEAD, button, lettering, metals, sliding_pair
from kit import *

SIDE, BACK, TOP = 0.86, 15.78, 2.36
NEAR = CAR + 0.05
PANEL = {"y": 14.58, "x": -SIDE + 0.012}

reset()
c = metals()
walnut = material("liftwalnut", scan="doorwood", tile=1.0, mapping="grain", coat=0.3)
stone = material("liftfloor", scan="granite_tile_03", tile=1.2, mapping="world", rough=0.3, coat=0.3)
white = material("whiteplastic", (0.82, 0.81, 0.78), 0.4)
lamp = material("downlight", (1, 1, 1), 0.5, glow=(1.0, 0.86, 0.7), power=20)
strip = material("covelight", (1, 1, 1), 0.5, glow=(1.0, 0.82, 0.62), power=5)
ink = material("engraving", (0.03, 0.03, 0.03), 0.6)

span(-SIDE, CAR - 0.01, -0.04, SIDE, BACK, 0, stone, bevel=0)
span(-SIDE, NEAR, TOP, SIDE, BACK, TOP + 0.04, white, bevel=0)
for x in (-1, 1):
    span(x * SIDE, NEAR, 0, x * (SIDE + 0.05), BACK, TOP, c["steel"], bevel=0)
    span(x * HALF, CAR + 0.032, 0, x * (SIDE + 0.05), NEAR, TOP, c["steel"], bevel=0.002)
    collider(x * SIDE, CAR - 0.1, x * (SIDE + 0.2), BACK + 0.2), collider(x * HALF, CAR, x * SIDE, NEAR)
span(-HALF, CAR + 0.032, HEAD, HALF, NEAR, TOP, c["steel"], bevel=0.002)
span(-SIDE, BACK, 0, SIDE, BACK + 0.05, TOP, c["steel"], bevel=0)
collider(-SIDE - 0.2, BACK, SIDE + 0.2, BACK + 0.3)


def side_panel(x, y0, y1, z0, z1, mat, gap=0.006):
    span(x * SIDE, y0 + gap, z0, x * (SIDE - 0.012), y1 - gap, z1, mat, bevel=0.003)


thirds = [NEAR + 0.01 + (BACK - NEAR - 0.02) * k / 3 for k in range(4)]
for x in (-1, 1):
    for k in range(3):
        side_panel(x, thirds[k], thirds[k + 1], 0.12, 0.9, walnut)
        side_panel(x, thirds[k], thirds[k + 1], 0.96, TOP - 0.1, c["brushed"] if x < 0 and k == 0 else walnut)
    span(x * SIDE, NEAR, 0, x * (SIDE - 0.02), BACK, 0.1, c["steel"], bevel=0.003), span(x * SIDE, NEAR, 0.91, x * (SIDE - 0.016), BACK, 0.95, c["steel"], bevel=0.003)
for k in range(3):
    a = -SIDE + 0.02 + (2 * SIDE - 0.04) * k / 3
    span(a + 0.006, BACK - 0.012, 0.12, a + (2 * SIDE - 0.04) / 3 - 0.006, BACK, 0.9, walnut, bevel=0.003)
span(-SIDE, BACK - 0.02, 0, SIDE, BACK, 0.1, c["steel"], bevel=0.003), span(-SIDE, BACK - 0.016, 0.91, SIDE, BACK, 0.95, c["steel"], bevel=0.003), span(-SIDE, BACK - 0.016, TOP - 0.1, SIDE, BACK, TOP, c["steel"], bevel=0.003)
mirror = quad([(-SIDE + 0.02, BACK - 0.008, 0.96), (SIDE - 0.02, BACK - 0.008, 0.96), (SIDE - 0.02, BACK - 0.008, TOP - 0.11), (-SIDE + 0.02, BACK - 0.008, TOP - 0.11)], material("liftmirror", (0.7, 0.7, 0.7), 0.04, 1), "mirror")
mirror["probe"] = True

rail = 0.87
tube([(-SIDE + 0.06, 14.95, rail), (-SIDE + 0.06, BACK - 0.06, rail), (SIDE - 0.06, BACK - 0.06, rail), (SIDE - 0.06, 14.5, rail)], 0.017, c["nickel"], smooth_path=False, resolution=6)
for x, y in ((-SIDE, 15.0), (-SIDE, 15.55), (SIDE, 14.6), (SIDE, 15.1), (SIDE, 15.55)):
    s = 1 if x > 0 else -1
    tube([(x - s * 0.01, y, rail - 0.03), (x - s * 0.06, y, rail - 0.02), (x - s * 0.06, y, rail)], 0.008, c["nickel"], resolution=3)
for x in (-0.5, 0.5):
    tube([(x, BACK - 0.01, rail - 0.03), (x, BACK - 0.06, rail - 0.02), (x, BACK - 0.06, rail)], 0.008, c["nickel"], resolution=3)

span(-SIDE + 0.14, NEAR + 0.12, TOP - 0.05, SIDE - 0.14, BACK - 0.14, TOP - 0.03, white, bevel=0.004)
for a, b, s, t in ((-SIDE + 0.13, SIDE - 0.13, NEAR + 0.11, NEAR + 0.125), (-SIDE + 0.13, SIDE - 0.13, BACK - 0.145, BACK - 0.13), (-SIDE + 0.13, -SIDE + 0.145, NEAR + 0.11, BACK - 0.13), (SIDE - 0.145, SIDE - 0.13, NEAR + 0.11, BACK - 0.13)):
    span(a, s, TOP - 0.028, b, t, TOP - 0.018, strip, bevel=0)
for x in (-0.38, 0.38):
    for y in (NEAR + 0.45, BACK - 0.45):
        lathe([(0.052, 0), (0.052, -0.005), (0.04, -0.005), (0.036, 0.012)], (x, y, TOP - 0.05), c["nickel"], segments=36)
        cylinder(0.037, 0.003, (x, y, TOP - 0.0505), lamp, bevel=0)
        light("SPOT", (x, y, TOP - 0.06), 46, (1, 0.88, 0.74), 0.04, spot=150, blend=1.0)
light("AREA", (0, (NEAR + BACK) / 2, TOP - 0.012), 5, (1, 0.84, 0.66), 1.4)

x, y = PANEL["x"], PANEL["y"]
span(x - 0.004, y - 0.13, 0.98, x + 0.004, y + 0.13, 1.82, c["steel"], bevel=0.003)
face = x + 0.004
box((0.006, 0.17, 0.1), (face + 0.002, y, 1.72), c["black"], bevel=0.002)
for z, ring, label, more in ((1.54, "ring_2", "2", ""), (1.44, "ring_1", "1", ""), (1.34, "ring_0", "G", "LOBBY")):
    button((face, y, z), (1, 0, 0), ring, c, 0.021)
    lettering(label, (face, y + 0.058, z), (1, 0, 0), 0.04, ink)
    if more:
        lettering(more, (face, y - 0.076, z), (1, 0, 0), 0.026, ink)
for off, ring, label in ((0.055, "ring_open", "< >"), (-0.055, "ring_close", "> <")):
    button((face, y + off, 1.18), (1, 0, 0), ring, c, 0.017)
    lettering(label, (face, y + off, 1.135), (1, 0, 0), 0.034, ink)
lettering("8 PERSONS   630 KG", (face, y, 1.03), (1, 0, 0), 0.013, ink)
studs([(face, y + a, z) for a in (-0.115, 0.115) for z in (1.0, 1.8)], (1, 0, 0), 0.005, c["nickel"])

box((3, 0.02, 3), (0, CAR - 0.07, 1.5), c["shaft"], bevel=0)["proxy"] = True
finish(
    "lift",
    sliding_pair(CAR, ("car_left", "car_right"), c),
    resolution=2048,
    samples=256,
    detail=(("engraving|buttonring", 0.5),),
    views=[((0.45, 15.5, 1.62), (-0.6, 14.3, 1.3)), ((0, 14.35, 1.62), (0, 15.8, 1.4)), ((-0.2, 14.75, 1.55), (-0.86, 14.58, 1.42))],
)
