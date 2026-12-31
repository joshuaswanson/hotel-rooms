"""An unremarkable hotel corridor. It runs along Y with rooms on both sides."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from corridor_door import join_leaf
from doorsteps import AWAY, LEFT_OUT, housekeeping, set_down
from elevator import landing, metals
from guests import GUESTS
from kit import *
from stairwell import fire_exit

HALF, HEIGHT, END = 1.1, 2.55, 14.0
WALL_BACK = 1.35
FLOOR = int(os.environ.get("FLOOR", 2))
DOORS = [(side, y, FLOOR * 100 + 1 + 2 * i + (side > 0)) for i, y in enumerate((10, 6, 2, -2, -6, -10)) for side in (-1, 1)]
UNDER_THE_DOOR = {
    "disco": (1.0, 0.34, 0.72), "heaven": (1.0, 0.90, 0.80), "lair": (1.0, 0.36, 0.10), "diner": (1.0, 0.45, 0.68), "castle": (1.0, 0.44, 0.15), "gingerbread": (1.0, 0.66, 0.42), "cablecar": (0.88, 0.95, 1.0), "bunker": (0.72, 0.95, 0.68), "chalet": (1.0, 0.78, 0.48), "france": (1.0, 0.74, 0.46), "escher": (1.0, 0.86, 0.66),
    "lighthouse": (1.0, 0.66, 0.34), "hanok": (1.0, 0.72, 0.42), "saloon": (1.0, 0.66, 0.36), "ryokan": (1.0, 0.82, 0.55), "wizard": (1.0, 0.62, 0.42), "train": (1.0, 0.7, 0.4), "hideout": (0.62, 0.78, 0.7),
    "cabin": (1.0, 0.62, 0.32), "ocean": (0.1, 0.75, 0.9), "villa": (1.0, 0.82, 0.55), "space": (0.35, 0.5, 1.0), "treehouse": (1.0, 0.6, 0.3), "mouse": (1.0, 0.72, 0.42),
}
OPEN_ROOMS = {number: UNDER_THE_DOOR[GUESTS[number]] for _, _, number in DOORS if number in GUESTS}
OPENING, DOOR_HEIGHT = 0.49, 2.13

reset()
wallpaper = material("wallpaper", scan="wallpaper", tile=1.1, mapping="world")
carpet = material("carpet", scan="carpet", tile=1.5, mapping="world", bump=0.8)
trim = material("trim", (0.78, 0.74, 0.67), 0.38)
ceiling = material("ceiling", (0.84, 0.82, 0.78), 0.92)
wood = material("doorwood", scan="doorwood", tile=1.0, mapping="grain", coat=0.25)
nickel = material("nickel", (0.62, 0.6, 0.57), 0.27, 1)
brass = nickel
frame_paint = material("framepaint", (0.3, 0.255, 0.21), 0.42)
steel = material("steel", (0.55, 0.55, 0.55), 0.33, 1, scan=None)
black = material("blackplastic", (0.02, 0.02, 0.022), 0.35)
white = material("whiteplastic", (0.82, 0.81, 0.78), 0.4)
dark = material("shadowgap", (0.01, 0.01, 0.01), 0.9)
shade = material("lampshade", (0.9, 0.8, 0.62), 0.9, glow=(1.0, 0.74, 0.48), power=4.5)
bulb = material("downlight", (1, 1, 1), 0.5, glow=(1.0, 0.86, 0.7), power=26)

dynamic = []

span(-WALL_BACK, -END, -0.05, WALL_BACK, END, 0, carpet, bevel=0)
span(-WALL_BACK, -END, HEIGHT, WALL_BACK, END, HEIGHT + 0.05, ceiling, bevel=0)

SKIRTING = [(0, 0), (0.014, 0), (0.014, 0.088), (0.01, 0.098), (0, 0.1)]
CORNICE = [(0, -0.05), (0.012, -0.048), (0.046, -0.012), (0.048, 0), (0, 0)]


def run(profile, side, y0, y1, z, mat):
    ends = ((side * HALF, y1, z), (side * HALF, y0, z)) if side < 0 else ((side * HALF, y0, z), (side * HALF, y1, z))
    moulding(profile, *ends, mat)


def wall_piece(side, y0, y1):
    span(side * HALF, y0, 0, side * WALL_BACK, y1, HEIGHT, wallpaper, bevel=0)
    clear0, clear1 = (y if abs(y) == END else y + inset for y, inset in ((y0, 0.077), (y1, -0.077)))
    run(SKIRTING, side, clear0, clear1, 0, trim)
    collider(side * HALF, y0, side * WALL_BACK, y1)


def casing(side, y):
    """Jamb, stop and architrave."""
    face = side * HALF
    for direction in (-1, 1):
        inner, outer = y + direction * 0.46, y + direction * OPENING
        span(face, inner, 0, side * WALL_BACK, outer, DOOR_HEIGHT, frame_paint, bevel=0.001)
        span(side * 1.268, inner - direction * 0.013, 0, side * 1.284, inner, 2.1, frame_paint, bevel=0.002)
        span(face - side * 0.018, y + direction * 0.47, 0, face, y + direction * 0.56, DOOR_HEIGHT + 0.07, frame_paint, bevel=0.006)
    span(face, y - OPENING, 2.1, side * WALL_BACK, y + OPENING, DOOR_HEIGHT, frame_paint, bevel=0.001)
    span(side * 1.268, y - 0.46, 2.087, side * 1.284, y + 0.46, 2.1, frame_paint, bevel=0.002)
    span(face - side * 0.018, y - 0.47, DOOR_HEIGHT - 0.02, face, y + 0.47, DOOR_HEIGHT + 0.07, frame_paint, bevel=0.006)
    span(side * 1.27, y - 0.46, 0, side * WALL_BACK, y + 0.46, 0.006, nickel, bevel=0.002)


def door_leaf(side, y, number):
    before = set(bpy.data.objects)
    outer, back = side * 1.286, side * 1.31
    span(outer, y - 0.455, 0.008, back, y + 0.455, 2.095, wood, bevel=0.002)
    handing = side if number in OPEN_ROOMS else 1
    lock_y = y + handing * 0.385
    box((0.018, 0.075, 0.27), (outer - side * 0.009, lock_y, 1.03), nickel, bevel=0.012, segments=4)
    box((0.012, 0.055, 0.085), (outer - side * 0.021, lock_y, 1.105), black, bevel=0.005, segments=3)
    cylinder(0.013, 0.05, (outer - side * 0.035, lock_y, 0.985), nickel, rot=(0, 90, 0))
    tube([(outer - side * 0.058, lock_y + handing * 0.004, 0.985), (outer - side * 0.062, lock_y - handing * 0.03, 0.985), (outer - side * 0.06, lock_y - handing * 0.09, 0.984), (outer - side * 0.054, lock_y - handing * 0.128, 0.982)], 0.0095, nickel)
    cylinder(0.011, 0.008, (outer - side * 0.004, y, 1.52), brass, rot=(0, 90, 0))
    cylinder(0.006, 0.01, (outer - side * 0.005, y, 1.52), black, rot=(0, 90, 0))
    leaf = [o for o in bpy.data.objects if o not in before]
    open_room = number in OPEN_ROOMS
    led = material("led_open" if open_room else "led_locked", (0, 0, 0), 0.4, glow=(0.05, 1, 0.25) if open_room else (1, 0.03, 0.02), power=9)
    light_dot = box((0.004, 0.02, 0.006), (outer - side * 0.0275, lock_y, 1.13), led, bevel=0.001, name=f"led_{number}")
    if open_room:
        leaf.append(light_dot)
        hinge_y = y - side * 0.455
        dynamic.append(join_leaf(leaf, f"door_{number}", (side * WALL_BACK, hinge_y, 0)))
    else:
        dynamic.append(light_dot)
        span(side * 1.32, y - 0.5, 0, side * 1.34, y + 0.5, 2.13, dark, bevel=0)


def plaque(side, y, number):
    x = side * HALF
    box((0.012, 0.13, 0.13), (x - side * 0.006, y + (side if number in OPEN_ROOMS else 1) * 0.72, 1.52), brass, bevel=0.003)
    picture((x - side * 0.0125, y + (side if number in OPEN_ROOMS else 1) * 0.72, 1.52), 0.12, 0.12, (-side, 0, 0), material(f"plaque{number}", image=f"plaque{number}", rough=0.3))


def sconce(side, y):
    x = side * HALF
    box((0.014, 0.1, 0.24), (x - side * 0.007, y, 1.66), brass, bevel=0.005)
    pipe([(x - side * 0.01, y, 1.6), (x - side * 0.085, y, 1.6), (x - side * 0.085, y, 1.66)], 0.007, brass, 0.03)
    lathe([(0.062, 0), (0.05, 0.19), (0.048, 0.19), (0.06, 0)], (x - side * 0.085, y, 1.63), shade, segments=32)
    for z, r in ((1.632, 0.063), (1.819, 0.051)):
        torus(r, 0.002, (x - side * 0.085, y, z), brass, sides=6, segments=32)
    light("POINT", (x - side * 0.085, y, 1.74), 6.0, (1, 0.78, 0.54), 0.03)


def artwork(side, y, index):
    x = side * HALF
    w, h = 0.6, 0.84
    for a, b, c, d in ((-w / 2, -h / 2, w / 2, -h / 2 + 0.028), (-w / 2, h / 2 - 0.028, w / 2, h / 2), (-w / 2, -h / 2, -w / 2 + 0.028, h / 2), (w / 2 - 0.028, -h / 2, w / 2, h / 2)):
        span(x, y + a, 1.56 + b, x - side * 0.026, y + c, 1.56 + d, wood if index % 2 else brass, bevel=0.004)
    picture((x - side * 0.008, y, 1.56), w - 0.03, h - 0.03, (-side, 0, 0), material("matboard", (0.8, 0.77, 0.7), 0.9))
    picture((x - side * 0.01, y, 1.56), w - 0.16, h - 0.19, (-side, 0, 0), material(f"art{index}", image=f"art{index}", rough=0.55))


for side in (-1, 1):
    edges = [-END] + [y + d * OPENING for s, y, _ in sorted(DOORS, key=lambda d: d[1]) if s == side for d in (-1, 1)] + [END]
    for y0, y1 in zip(edges[::2], edges[1::2]):
        wall_piece(side, y0, y1)
    run(CORNICE, side, -END, END, HEIGHT, trim)
for side, y, number in DOORS:
    span(side * HALF, y - OPENING, DOOR_HEIGHT, side * WALL_BACK, y + OPENING, HEIGHT, wallpaper, bevel=0)
    casing(side, y), door_leaf(side, y, number), plaque(side, y, number)
    if number not in OPEN_ROOMS:
        collider(side * 1.28, y - OPENING, side * WALL_BACK, y + OPENING)
    else:
        colour = OPEN_ROOMS[number]
        light("AREA", (side * 1.275, y, 0.012), 1.1, colour, 0.86, rot=(0, side * 100, 0), size_y=0.86)

for index, y in enumerate((8, 4, 0, -4, -8)):
    for side in (-1, 1):
        artwork(side, y, (index + (side > 0) + FLOOR + 1) % 3)
        sconce(side, y - 0.78), sconce(side, y + 0.78)

for index in range(13):
    y = -12 + index * 2
    lathe([(0.075, 0), (0.075, -0.006), (0.058, -0.006), (0.05, 0.02), (0.046, 0.05)], (0, y, HEIGHT), trim, segments=40)
    cylinder(0.046, 0.004, (0, y, HEIGHT - 0.001), bulb, bevel=0)
    light("SPOT", (0, y, HEIGHT - 0.012), 235, (1, 0.88, 0.74), 0.05, spot=140, blend=1.0)
for y in (-11, -5, 1, 7):
    lathe([(0, -0.045), (0.035, -0.045), (0.05, -0.03), (0.055, -0.008), (0.065, 0), (0, 0)], (0.35, y, HEIGHT), white)
    cylinder(0.002, 0.003, (0.38, y, HEIGHT - 0.043), material("led_locked"), bevel=0)
for y in (-7, -1, 5, 11):
    cylinder(0.035, 0.006, (-0.3, y, HEIGHT - 0.003), nickel)
    cylinder(0.008, 0.04, (-0.3, y, HEIGHT - 0.024), nickel)
    cylinder(0.018, 0.002, (-0.3, y, HEIGHT - 0.045), nickel, bevel=0)
for y in (-9, 7):
    span(-0.32, y - 0.32, HEIGHT - 0.012, 0.32, y + 0.32, HEIGHT, white, bevel=0.004)
    span(-0.28, y - 0.28, HEIGHT - 0.0135, 0.28, y + 0.28, HEIGHT - 0.005, dark, bevel=0)
    for k in range(17):
        box((0.56, 0.02, 0.003), (0, y - 0.27 + k * 0.034, HEIGHT - 0.012), white, rot=(35, 0, 0), bevel=0.001)

exit_sign = material("exit_sign", image="exit", glow=(0.2, 1, 0.45), power=1.6)
for y, facing in ((-13.0, 1),):
    span(-0.2, y - 0.02, 2.23, 0.2, y + 0.02, 2.44, white, bevel=0.006)
    cylinder(0.008, 0.12, (0, y, 2.5), white)
    picture((0, y + 0.0215, 2.335), 0.38, 0.19, (0, facing, 0), exit_sign)

for side in (-1, 1):
    span(side * 0.46, -END - 0.1, 0, side * WALL_BACK, -END, HEIGHT, wallpaper, bevel=0)
    collider(side * 0.46, -END - 0.3, side * WALL_BACK, -END)
span(-0.46, -END - 0.1, 2.1, 0.46, -END, HEIGHT, wallpaper, bevel=0)
dynamic.append(fire_exit())
scanned("korean_fire_extinguisher_01", (0.86, -END + 0.22, 0), (0, 0, 180), 0.85)
scanned("fire_alarm", (HALF, -12.3, 1.35), (0, 0, -90))

dynamic += landing(wallpaper, -WALL_BACK, WALL_BACK, HEIGHT, metals())

for side, y in ((-1, 12.3),):
    x = side * HALF
    span(x, y - 0.6, 0.74, x - side * 0.32, y + 0.6, 0.78, wood, bevel=0.006)
    span(x, y - 0.56, 0.66, x - side * 0.29, y + 0.56, 0.74, wood, bevel=0.004)
    for dy in (-0.55, 0.55):
        for dx in (0.03, 0.28):
            box((0.035, 0.035, 0.68), (x - side * dx, y + dy, 0.33), wood, bevel=0.004)
    span(x - side * 0.02, y - 0.54, 0.16, x - side * 0.29, y + 0.54, 0.18, wood, bevel=0.004)
    collider(x, y - 0.62, x - side * 0.34, y + 0.62)
    scanned({1: "ceramic_vase_03", 2: "ceramic_vase_01"}[FLOOR], (x - side * 0.16, y + 0.32, 0.78), scale=0.8)
    scanned("potted_plant_04", (x - side * 0.17, y - 0.12, 0.78), probe=True)
scanned("potted_plant_02", (0.8, 12.9, 0), scale=1.05, probe=True)
collider(0.55, 12.6, 1.1, 13.2)

for side, y, number in DOORS:
    guest = GUESTS.get(number)
    if guest in LEFT_OUT:
        set_down(LEFT_OUT[guest], HALF, side, y + side * AWAY.get(guest, 1.02))
if FLOOR == 2:
    set_down(housekeeping, HALF, 1, -2.0 + 1.95)

finish(
    {1: "first", 2: "corridor"}[FLOOR],
    dynamic,
    resolution=4096 if sum(GUESTS.get(n) in LEFT_OUT for _, _, n in DOORS) > 2 else 3072,
    samples=320,
    detail=(("laundrybag|bootmat", 0.5), ("cartgrey|whiteplastic|wrappedsoap", 1.4), ("rosesilk|jadesilk|navysilk|goldsilk|wetnylon|oiledpaper", 2.0), ("garlicskin", 4.0)),
    views=[*[((-side * 0.55, y - side * 0.1, 1.5), (side * 0.85, y + side * AWAY.get(GUESTS[n], 1.02), 0.15)) for side, y, n in DOORS if GUESTS.get(n) in LEFT_OUT], ((-0.75, -1.4, 1.6), (0.8, 0.1, 0.6)), ((0.1, 9, 1.65), (0, 0, 1.3)), ((-0.6, -3.6, 1.6), (1.2, -1.9, 1.1)), ((0, 4, 1.6), (0.2, 14, 1.2))],
)
