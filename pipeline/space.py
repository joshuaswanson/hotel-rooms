"""Orbital suite. Built with the doorway at the origin and the panorama window at +X."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import WORLD, finish
from kit import *
from loose import NAME, adrift, cloth, known, let_go, made_since
from space_chair import pilot_seat
from space_console import Deck

DEPTH, HALF, HEIGHT = 8.0, 3.5, 2.95
SLOPE_U = 6.5
SECTION = [(3.18, 0.0), (3.5, 0.32), (3.5, 1.95), (2.55, HEIGHT)]
RIBS = (0.06, 2.72, 5.62)

reset()
shell = material("hull_white", (0.74, 0.74, 0.72), 0.42, scan="shippanel", tile=2.6, mapping="world", bump=0.8)
smooth = material("hull_smooth", (0.76, 0.76, 0.745), 0.3, coat=0.3)
graphite = material("graphite", (0.045, 0.05, 0.058), 0.42)
rubber = material("rubber", (0.018, 0.019, 0.021), 0.75)
alloy = material("alloy", (0.6, 0.62, 0.65), 0.3, 1)
darkmetal = material("darkmetal", (0.16, 0.17, 0.19), 0.38, 1)
gold = material("goldfoil", (0.95, 0.66, 0.25), 0.22, 1)
orange = material("safety_orange", (0.8, 0.2, 0.035), 0.42)
yellow = material("handrail", (0.75, 0.53, 0.06), 0.4)
hexfloor = material("hexfloor", scan="hexfloor", tile=1.1, mapping="world", bump=0.7)
pad = material("whitepad", scan="whitepad", tile=0.8, bump=0.7)
wool = material("blanket", scan="blanket", tile=0.35)
greywool = material("greywool", scan="greywool", tile=0.35)
WEAVE = 0.35
linen = material("linen", scan="linen", tile=0.4)
strip = material("led_cool", (1, 1, 1), 0.4, glow=(0.62, 0.8, 1.0), power=9)
warm = material("led_warm", (1, 1, 1), 0.4, glow=(1.0, 0.56, 0.24), power=9)
panel_light = material("panel_light", (1, 1, 1), 0.4, glow=(0.93, 0.96, 1.0), power=2.0)
grow = material("led_grow", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.85), power=10)
red = material("lamp_red", (0.1, 0, 0), 0.4, glow=(1, 0.06, 0.03), power=6)
green = material("lamp_green", (0, 0.1, 0), 0.4, glow=(0.1, 1, 0.35), power=5)
amber = material("lamp_amber", (0.1, 0.05, 0), 0.4, glow=(1, 0.45, 0.06), power=6)
glass = material("glass_hull", (0.8, 0.92, 1.0), 0.02, alpha=0.06)
clear = material("glass_clear", (0.9, 0.97, 1.0), 0.02, alpha=0.1)


def hoop(outer, inner):
    """The strip between two insets of the hull section, open at the floor."""
    def side(inset):
        return [(v - inset * 0.8 if z == 0 else v - inset, z - (inset if z == HEIGHT else 0)) for v, z in SECTION]

    def full(inset):
        return side(inset) + [(-v, z) for v, z in side(inset)[::-1]]

    return full(outer) + full(inner)[::-1]


def across(u):
    """Matrix taking (x, y) of a plate to (v, z) at depth u."""
    return Matrix.Translation((u, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def along_wall(side, u, z, tilt=0.0):
    """Local X runs along the hull, Y runs up, Z points into the cabin."""
    v = side * HALF
    basis = Matrix(((side, 0, 0, 0), (0, 0, -side, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return Matrix.Translation((u, v, z)) @ basis @ Matrix.Rotation(math.radians(tilt), 4, "X")


def on_slope(side, u):
    """Like `along_wall`, halfway up the slanted part of the hull."""
    (v0, z0), (v1, z1) = SECTION[2:]
    lean = math.degrees(math.atan2(v0 - v1, z1 - z0))
    return Matrix.Translation((0, -side * (HALF - (v0 + v1) / 2), 0)) @ along_wall(side, u, (z0 + z1) / 2, lean)


# Shell ---------------------------------------------------------------------
span(0, -3.6, -0.06, DEPTH + 0.1, 3.6, 0, hexfloor, bevel=0)
for side in (-1, 1):
    for (v0, z0), (v1, z1), end in ((SECTION[0], SECTION[1], DEPTH), (SECTION[1], SECTION[2], DEPTH), (SECTION[2], SECTION[3], SLOPE_U)):
        length = math.hypot(v1 - v0, z1 - z0)
        normal = Vector((0, z1 - z0, v0 - v1)).normalized() * side
        normal = Vector((0, side * (z1 - z0) / length, (v0 - v1) / length))
        middle = Vector((end / 2, side * (v0 + v1) / 2, (z0 + z1) / 2)) + normal * 0.03
        box((end, 0.06, length + 0.02), middle, shell, rot=(math.degrees(math.atan2(-(side) * (v1 - v0), z1 - z0)), 0, 0), bevel=0)
span(0, -2.58, HEIGHT, SLOPE_U, 2.58, HEIGHT + 0.06, shell, bevel=0)

hatch = [(-0.62, 0), (0.62, 0), (0.62, 1.95), (0.36, 2.26), (-0.36, 2.26), (-0.62, 1.95)]
opening = [(-0.49, 0), (0.49, 0), (0.49, 2.13), (-0.49, 2.13)]
outline = [(-3.6, 0), (-0.49, 0), (-0.49, 2.13), (0.49, 2.13), (0.49, 0), (3.6, 0), (3.6, 3.05), (-3.6, 3.05)]
plate(outline, 0.05, across(0.025), shell, bevel=0.001)
frame = [(-0.72, 0), (-0.49, 0), (-0.49, 2.13), (0.49, 2.13), (0.49, 0), (0.72, 0), (0.72, 2.02), (0.44, 2.34), (-0.44, 2.34), (-0.72, 2.02)]
plate(frame, 0.12, across(0.11), smooth, bevel=0.012)
trimline = [(-0.6, 0), (-0.565, 0), (-0.565, 2.0), (-0.38, 2.215), (0.38, 2.215), (0.565, 2.0), (0.565, 0), (0.6, 0), (0.6, 2.01), (0.4, 2.245), (-0.4, 2.245), (-0.6, 2.01)]
plate(trimline, 0.02, across(0.17), strip, bevel=0.002)
collider(-0.05, -3.6, 0.17, -0.49), collider(-0.05, 0.49, 0.17, 3.6)
collider(0, 3.1, DEPTH, 3.6), collider(0, -3.6, DEPTH, -3.1), collider(DEPTH - 0.62, -3.6, DEPTH + 0.3, 3.6)

# Ribs with recessed light --------------------------------------------------
for index, u in enumerate(RIBS[1:]):
    chop(plate(hoop(-0.02, 0.13), 0.2, across(u), smooth, bevel=0.014), (u, 0, 1.4), (1, 0, 0), 5)
    chop(plate(hoop(0.05, 0.1), 0.24, across(u), graphite, bevel=0.004), (u, 0, 1.4), (1, 0, 0), 5)
    for offset in (-0.122, 0.122):
        chop(plate(hoop(0.068, 0.082), 0.006, across(u + offset), strip, bevel=0.001), (u, 0, 1.4), (1, 0, 0), 5)
    for side in (-1, 1):
        for z in (0.5, 1.0, 1.5):
            cylinder(0.012, 0.01, (u, side * (HALF - 0.112), z), alloy, rot=(90, 0, 0), segments=12)

# Panorama window -------------------------------------------------------------
sill = 0.52
WINDOW_TOP = 1.95
bay = 1.16
span(DEPTH - 0.02, -3.55, 0, DEPTH + 0.1, 3.55, sill, shell, bevel=0)
span(DEPTH - 0.14, -3.5, sill - 0.05, DEPTH + 0.1, 3.5, sill + 0.03, smooth, bevel=0.015, segments=3)
slope = math.hypot(DEPTH - SLOPE_U, HEIGHT - WINDOW_TOP)
slope_angle = math.degrees(math.atan2(HEIGHT - WINDOW_TOP, DEPTH - SLOPE_U))
slope_mid = ((DEPTH + SLOPE_U) / 2, 0, (HEIGHT + WINDOW_TOP) / 2)
for v in (-3.44, -bay, bay, 3.44):
    box((0.16, 0.13, WINDOW_TOP - sill + 0.06), (DEPTH, v, (sill + WINDOW_TOP) / 2), smooth, bevel=0.025, segments=3)
    box((0.03, 0.06, WINDOW_TOP - sill), (DEPTH - 0.09, v, (sill + WINDOW_TOP) / 2), graphite, bevel=0.006)
for v in (-2.5, -bay, bay, 2.5):
    box((slope + 0.1, 0.13, 0.16), (slope_mid[0], v, slope_mid[2]), smooth, rot=(0, slope_angle, 0), bevel=0.025, segments=3)
    box((slope, 0.06, 0.03), (slope_mid[0] - 0.045, v, slope_mid[2] - 0.075), graphite, rot=(0, slope_angle, 0), bevel=0.006)
box((0.2, 7.0, 0.13), (DEPTH, 0, WINDOW_TOP), smooth, rot=(0, -slope_angle / 2, 0), bevel=0.03, segments=3)
box((0.2, 5.3, 0.16), (SLOPE_U, 0, HEIGHT - 0.03), smooth, bevel=0.03, segments=3)
for v0, v1 in ((-3.44, -bay), (-bay, bay), (bay, 3.44)):
    outer = [(v0, sill), (v1, sill), (v1, WINDOW_TOP), (v0, WINDOW_TOP)]
    hole = [(v0 + 0.1, sill + 0.06), (v1 - 0.1, sill + 0.06), (v1 - 0.1, WINDOW_TOP - 0.09), (v0 + 0.1, WINDOW_TOP - 0.09)]
    plate(outer, 0.05, across(DEPTH + 0.02), rubber, holes=[hole], bevel=0.008)
    bolts = [(DEPTH - 0.012, v, z) for v in (v0 + 0.085, v1 - 0.085) for z in (0.7, 0.95, 1.2, 1.45, 1.7)]
    studs(bolts, (-1, 0, 0), 0.011, alloy)
    quad(((DEPTH + 0.03, v1, sill), (DEPTH + 0.03, v0, sill), (DEPTH + 0.03, v0, WINDOW_TOP), (DEPTH + 0.03, v1, WINDOW_TOP)), glass)
    quad(((DEPTH + 0.03, v1, WINDOW_TOP), (DEPTH + 0.03, v0, WINDOW_TOP), (SLOPE_U + 0.03, v0, HEIGHT + 0.03), (SLOPE_U + 0.03, v1, HEIGHT + 0.03)), glass)
for side in (-1, 1):
    corner = [(DEPTH + 0.05, side * 3.52, 1.93), (SLOPE_U, side * 3.52, 1.93), (SLOPE_U, side * 2.5, HEIGHT + 0.05)]
    mesh_corners = [(DEPTH + 0.08, side * 3.55, 1.9), (SLOPE_U - 0.02, side * 3.55, 1.9), (SLOPE_U - 0.02, side * 2.48, HEIGHT + 0.04), (DEPTH + 0.08, side * 2.48, 1.9)]
    a, b, c, d = (Vector(p) for p in mesh_corners)
    quad((a, b, c, c.lerp(d, 0.999)), shell)

# Window bench ----------------------------------------------------------------
span(DEPTH - 0.6, -3.1, 0, DEPTH - 0.02, 3.1, 0.34, smooth, bevel=0.02, segments=3)
span(DEPTH - 0.605, -3.0, 0.05, DEPTH - 0.59, 3.0, 0.065, warm, bevel=0.002)
for v in (-2.05, 0, 2.05):
    cushion((0.55, 2.0, 0.13), (DEPTH - 0.32, v, 0.405), pad, puff=0.35, wrinkle=0.004, resolution=26, seed=v)
let_go("bolster0", [[cushion((0.4, 0.5, 0.16), (DEPTH - 0.17, 2.56, 0.66), wool, rot=(0, -70, 6), puff=0.75, seed=2)]], 0.5, 1)
let_go("bolster1", [[cushion((0.36, 0.44, 0.15), (DEPTH - 0.18, 2.03, 0.64), greywool, rot=(0, -67, -7), puff=0.75, seed=5)]], 0.45, 1)

# Floor lines and mat ----------------------------------------------------------
for side in (-1, 1):
    span(0.25, side * 1.02 - 0.02, 0, DEPTH - 0.62, side * 1.02 + 0.02, 0.004, alloy, bevel=0.001)
    span(0.25, side * 1.02 - 0.008, 0.003, DEPTH - 0.62, side * 1.02 + 0.008, 0.0055, strip, bevel=0.0005)
for u in RIBS[1:]:
    span(u - 0.1, -3.2, 0, u + 0.1, 3.2, 0.005, darkmetal, bevel=0.001)
    studs([(u, v, 0.005) for v in (-3, -2.2, -1.4, -0.6, 0.6, 1.4, 2.2, 3)], (0, 0, 1), 0.014, alloy, height=0.25)

# Ceiling spine ----------------------------------------------------------------
span(0.2, -0.62, HEIGHT - 0.1, SLOPE_U - 0.1, 0.62, HEIGHT, smooth, bevel=0.03, segments=3)
for a, b in zip((0.06, 1.39, 2.72, 4.17), (1.39, 2.72, 4.17, 5.62)):
    middle, length = (a + b) / 2, b - a - 0.42
    plate(rounded(length, 0.78, 0.07), 0.03, Matrix.Translation((middle, 0, HEIGHT - 0.105)), graphite, holes=[rounded(length - 0.06, 0.72, 0.05)], bevel=0.004)
    plate(rounded(length - 0.05, 0.71, 0.05), 0.01, Matrix.Translation((middle, 0, HEIGHT - 0.104)), panel_light, bevel=0.002)
    for k in range(1, 6):
        span(middle - length / 2 + k * length / 6 - 0.004, -0.36, HEIGHT - 0.122, middle - length / 2 + k * length / 6 + 0.004, 0.36, HEIGHT - 0.108, graphite, bevel=0.001)
for side in (-1, 1):
    for index, (offset, radius, mat) in enumerate(((0.8, 0.045, alloy), (0.93, 0.03, orange), (1.02, 0.022, smooth), (1.09, 0.022, smooth), (1.2, 0.05, darkmetal))):
        pipe([(0.1, side * offset, HEIGHT - 0.07), (SLOPE_U - 0.1, side * offset, HEIGHT - 0.07)], radius, mat)
    for u in (0.5, 1.2, 2.2, 2.9, 3.9, 4.6, 5.5, 6.1):
        span(u - 0.025, side * 0.72, HEIGHT - 0.135, u + 0.025, side * 1.28, HEIGHT - 0.005, graphite, bevel=0.006)


def handrail(points, stand):
    pipe(points, 0.014, yellow, 0.05)
    for point in (points[1], points[-2]):
        cylinder(0.026, 0.012, Vector(point) + Vector(stand), alloy)


for u in (2.55, 4.2):
    for side in (-1, 1):
        handrail([(u - 0.3, side * 1.5, HEIGHT - 0.02), (u - 0.3, side * 1.5, HEIGHT - 0.1), (u + 0.3, side * 1.5, HEIGHT - 0.1), (u + 0.3, side * 1.5, HEIGHT - 0.02)], (0, 0, 0.09))

# Hull details ------------------------------------------------------------------
def vent(base, width=0.6, height=0.3):
    plate(rounded(width - 0.04, height - 0.04, 0.02), 0.004, base @ Matrix.Translation((0, 0, 0.002)), rubber, bevel=0)
    plate(rounded(width, height, 0.03), 0.03, base @ Matrix.Translation((0, 0, 0.012)), smooth, holes=[rounded(width - 0.06, height - 0.06, 0.02)], bevel=0.005)
    for k in range(int(height / 0.032) - 2):
        blade = box((width - 0.07, 0.003, 0.03), (0, 0, 0), graphite, bevel=0.001)
        blade.matrix_world = base @ Matrix.Translation((0, -height / 2 + 0.05 + k * 0.032, 0.012)) @ Matrix.Rotation(math.radians(40), 4, "X")


def access_panel(side, u, z, width, height, mat=smooth, depth=0.02):
    base = along_wall(side, u, z)
    plate(rounded(width, height, 0.04), depth, base @ Matrix.Translation((0, 0, depth / 2)), mat, bevel=0.005)
    inset = 0.045
    points = [base @ Vector((sx * (width / 2 - inset), sy * (height / 2 - inset), depth)) for sx in (-1, 1) for sy in (-1, 1)]
    studs(points, (0, -side, 0), 0.01, alloy, height=0.35)


def screen(name, side, u, z, width, height, tilt=0, proud=0.05):
    base = along_wall(side, u, z, tilt)
    plate(rounded(width + 0.05, height + 0.05, 0.025), 0.035, base @ Matrix.Translation((0, 0, proud - 0.019)), graphite, bevel=0.006)
    w, h = width / 2, height / 2
    corners = [base @ Vector(p) for p in ((-w, -h, proud), (w, -h, proud), (w, h, proud), (-w, h, proud))]
    quad(corners, material(name, (0, 0, 0), 0.12, glow=(0.2, 0.5, 0.75), power=0.9))


# Bed pod on the +V side ----------------------------------------------------------
BED_U = 4.2
bed_half = 1.05
span(BED_U - bed_half - 0.12, 1.25, 0.09, BED_U + bed_half + 0.12, 3.42, 0.3, smooth, bevel=0.05, segments=4)
span(BED_U - bed_half - 0.02, 1.34, 0, BED_U + bed_half + 0.02, 3.4, 0.1, graphite, bevel=0.01)
span(BED_U - bed_half - 0.06, 1.3, 0.075, BED_U + bed_half + 0.06, 1.32, 0.088, warm, bevel=0.002)
for direction in (-1, 1):
    span(BED_U + direction * (bed_half + 0.05), 1.32, 0.075, BED_U + direction * (bed_half + 0.07), 3.3, 0.088, warm, bevel=0.002)
mattress = cushion((2.0, 2.02, 0.24), (BED_U, 2.35, 0.41), linen, puff=0.12, wrinkle=0.003, resolution=30)
collider(BED_U - bed_half - 0.14, 1.23, BED_U + bed_half + 0.14, 3.5)


def woven(name, sheet, width, depth, columns, rows, thick):
    """Lets go of a sheet that has been draped, by a net of knots taken from where it settled."""
    nx, ny = int(width / 0.028), int(depth / 0.028)
    spots = [sheet.matrix_world @ v.co for v in sheet.data.vertices]
    layer = sheet.data.uv_layers.new(name="UVMap")
    for loop in sheet.data.loops:
        layer.data[loop.index].uv = (loop.vertex_index % (nx + 1) * 0.028 / WEAVE, loop.vertex_index // (nx + 1) * 0.028 / WEAVE)
    sheet["keep_uv"] = True
    cloth(name, [sheet], lambda s, t: spots[round(t * ny) * (nx + 1) + round(s * nx)], columns, rows, thick=thick)
    known[-1]["flat"] = [width / columns, depth / rows]


duvet = drape(2.35, 1.5, (BED_U, 1.86, 0.6), [mattress], greywool, frames=38, thickness=0.05, wrinkle=0.06)
throw = drape(2.3, 0.62, (BED_U, 1.62, 0.72), [duvet], wool, frames=30, thickness=0.012, wrinkle=0.03)
woven("duvet", duvet, 2.35, 1.5, 20, 13, 0.05)
woven("throw", throw, 2.3, 0.62, 32, 9, 0.014)
for index, u in enumerate((-0.5, 0.5)):
    let_go(f"pillow{index}", [[cushion((0.76, 0.46, 0.2), (BED_U + u, 3.02, 0.63), linen, rot=(24, 0, 3 - index * 7), puff=0.8, wrinkle=0.014, seed=index + 1)]], 0.8, 1)
    let_go(f"cushion{index}", [[cushion((0.6, 0.36, 0.17), (BED_U + u * 0.98, 2.76, 0.66), greywool if index else wool, rot=(38, 0, -4 + index * 9), puff=0.8, wrinkle=0.012, seed=index + 7)]], 0.5, 1)
head = along_wall(1, BED_U, 1.02)
quilt(2.2, 0.98, head @ Matrix.Translation((0, 0.06, 0.05)), pad, cell=0.245, depth=0.05)
plate(rounded(2.5, 1.28, 0.2), 0.12, head @ Matrix.Translation((0, 0.06, 0.05)), smooth, holes=[rounded(2.2, 0.98, 0.1)], bevel=0.02)
plate(rounded(2.3, 1.08, 0.14), 0.008, head @ Matrix.Translation((0, 0.06, 0.112)), warm, holes=[rounded(2.27, 1.05, 0.125)], bevel=0.001)
for direction in (-1, 1):
    u = BED_U + direction * 1.42
    if direction > 0:
        span(u - 0.18, 2.75, 0.0, u + 0.24, 3.4, 0.5, smooth, bevel=0.03, segments=3)
        span(u - 0.15, 2.742, 0.2, u + 0.21, 2.752, 0.215, graphite, bevel=0.002)
        collider(u - 0.18, 2.75, u + 0.24, 3.4)
        scanned("vintage_spacecraft_instrument", (u + 0.03, 3.08, 0.63), (0, 0, 0), 0.92)
    lathe([(0, 0), (0.035, 0), (0.035, 0.02), (0.012, 0.03), (0.012, 0.09), (0.05, 0.13), (0.055, 0.2), (0.048, 0.2), (0.04, 0.14), (0, 0.13)], (u, 3.32, 1.35), smooth, rot=(25, 0, 0), segments=32)
    sphere(0.036, (u, 3.24, 1.52), warm, segments=20)

# Flight desk on the -V side ---------------------------------------------------------
DESK_U = 4.2
deck = Deck(DESK_U, smooth, graphite, alloy, darkmetal, orange, rubber, clear)
deck.body()
handle, handle_pivot, handle_grip = deck.gravity()
span(DESK_U - 1.2, -2.675, 0.04, DESK_U + 1.2, -2.66, 0.6, graphite, bevel=0.004)
span(DESK_U - 1.22, -2.62, 0.655, DESK_U + 1.22, -2.6, 0.668, strip, bevel=0.002)
collider(DESK_U - 1.27, -3.5, DESK_U + 1.27, -2.44)
screen("screen_orbit", -1, DESK_U, 1.42, 1.0, 0.56, tilt=-7, proud=0.14)
screen("screen_systems", -1, DESK_U - 0.93, 1.4, 0.62, 0.5, tilt=-7, proud=0.14)
screen("screen_comms", -1, DESK_U + 0.93, 1.4, 0.62, 0.5, tilt=-7, proud=0.14)
for u in (-0.93, 0, 0.93):
    cylinder(0.03, 0.085, (DESK_U + u, -3.4575, 1.41), darkmetal, rot=(90, 0, 0))
keyboard = (DESK_U, -2.565, 0.79)
span(keyboard[0] - 0.22, keyboard[1] - 0.075, 0.79, keyboard[0] + 0.22, keyboard[1] + 0.075, 0.802, graphite, bevel=0.005)
for row in range(5):
    for column in range(15):
        box((0.023, 0.021, 0.008), (keyboard[0] - 0.196 + column * 0.028, keyboard[1] - 0.052 + row * 0.026, 0.804), smooth if 1 < column < 13 else rubber, bevel=0.003, segments=1)
before = set(bpy.data.objects)
lathe([(0, 0), (0.036, 0), (0.04, 0.004), (0.04, 0.085), (0.037, 0.088), (0.036, 0.01), (0, 0.008)], (DESK_U + 0.52, -2.56, 0.79), orange)
torus(0.024, 0.005, (DESK_U + 0.565, -2.56, 0.835), orange, rot=(90, 0, 0), segments=28, sides=8)
let_go("mug", [made_since(before)], 0.35, 1)
before = set(bpy.data.objects)
span(DESK_U - 0.66, -2.665, 0.79, DESK_U - 0.37, -2.465, 0.8, linen, bevel=0.002)
span(DESK_U - 0.665, -2.67, 0.8, DESK_U - 0.365, -2.46, 0.812, orange, bevel=0.003)
let_go("logbook", [made_since(before)], 0.5, 1)
for k, (u, tint) in enumerate(((-0.33, alloy), (0.68, graphite))):
    before = set(bpy.data.objects)
    lathe([(0, -0.072), (0.0014, -0.066), (0.0042, -0.056), (0.0042, 0.06), (0.0036, 0.066), (0, 0.067)], (DESK_U + u, -2.56, 0.7945), tint, rot=(90, 0, 14 - 30 * k), segments=20)
    let_go(f"pen{k}", [made_since(before)], 0.03, 1)
seat = {"smooth": smooth, "graphite": graphite, "alloy": alloy, "darkmetal": darkmetal, "rubber": rubber, "led_cool": strip, "safety_orange": orange}
pilot_seat((DESK_U + 0.06, -1.70, 0), 180 + 24, seat)
collider(DESK_U - 0.34, -2.1, DESK_U + 0.46, -1.3)

# Hydroponic garden, -V side by the entrance -------------------------------------------
GARDEN_U = 1.86
span(GARDEN_U - 0.68, -3.45, 0.0, GARDEN_U + 0.68, -2.86, 0.5, smooth, bevel=0.03, segments=3)
span(GARDEN_U - 0.68, -3.45, 1.98, GARDEN_U + 0.68, -2.92, 2.12, smooth, bevel=0.03, segments=3)
for direction in (-1, 1):
    span(GARDEN_U + direction * 0.68, -3.45, 0.45, GARDEN_U + direction * 0.62, -2.94, 2.0, smooth, bevel=0.015)
span(GARDEN_U - 0.62, -3.44, 0.5, GARDEN_U + 0.62, -3.4, 2.0, graphite, bevel=0.002)
collider(GARDEN_U - 0.7, -3.5, GARDEN_U + 0.7, -2.84)
for level, z in enumerate((0.52, 1.02, 1.52)):
    span(GARDEN_U - 0.62, -3.42, z, GARDEN_U + 0.62, -3.0, z + 0.06, alloy, bevel=0.008)
    span(GARDEN_U - 0.6, -3.38, z + 0.06, GARDEN_U + 0.6, -3.04, z + 0.063, material("soil", (0.035, 0.024, 0.016), 0.95), bevel=0)
    span(GARDEN_U - 0.56, -3.24, z + 0.462, GARDEN_U + 0.56, -3.2, z + 0.472, grow, bevel=0.002)
    for column in range(3):
        letter = "defbca"[(level * 2 + column) % 3]
        origin = {"d": (1.01, -0.97), "e": (0.04, -0.92), "f": (-1.02, -0.96)}[letter]
        size = {"d": 0.85, "e": 1.5, "f": 1.35}[letter]
        spot = Vector((GARDEN_U - 0.4 + column * 0.4, -3.2, z + 0.06))
        offset = place((0, 0, 0), (0, 0, 70 * column + 40 * level), size) @ Vector((*origin, 0))
        scanned("anthurium_botany_01", spot + offset, (0, 0, 70 * column + 40 * level), size, only=[f"_{letter}"], probe=True)
quad(((GARDEN_U - 0.62, -2.95, 0.5), (GARDEN_U + 0.62, -2.95, 0.5), (GARDEN_U + 0.62, -2.95, 2.0), (GARDEN_U - 0.62, -2.95, 2.0)), clear)

# Helmet alcove, +V side by the entrance --------------------------------------------------
SUIT_U = 1.9
for a, b in ((SUIT_U - 0.62, SUIT_U - 0.5), (SUIT_U + 0.5, SUIT_U + 0.62)):
    span(a, 2.85, 0, b, 3.48, 2.12, smooth, bevel=0.02, segments=3)
span(SUIT_U - 0.616, 2.854, 0.002, SUIT_U + 0.616, 3.476, 0.96, smooth, bevel=0.02, segments=3)
span(SUIT_U - 0.616, 2.854, 2.0, SUIT_U + 0.616, 3.476, 2.116, smooth, bevel=0.02, segments=3)
span(SUIT_U - 0.5, 3.42, 0.96, SUIT_U + 0.5, 3.46, 2.0, graphite, bevel=0.002)
span(SUIT_U - 0.42, 2.95, 1.985, SUIT_U + 0.42, 2.99, 1.999, strip, bevel=0.002)
span(SUIT_U - 0.55, 2.842, 0.44, SUIT_U + 0.55, 2.852, 0.45, graphite, bevel=0.002)
collider(SUIT_U - 0.63, 2.83, SUIT_U + 0.63, 3.5)
helmet = (SUIT_U, 3.12, 1.33)
cylinder(0.2, 0.05, (SUIT_U, 3.12, 0.985), graphite, bevel=0.01)
before = set(bpy.data.objects)
lathe([(0.14, -0.27), (0.165, -0.27), (0.17, -0.24), (0.15, -0.235), (0.155, -0.21), (0.17, -0.2), (0.165, -0.18), (0.14, -0.17)], helmet, alloy, segments=64)
lathe([(0.168 , -0.245), (0.18, -0.24), (0.18, -0.215), (0.168, -0.21)], helmet, orange, segments=64)
sphere(0.205, helmet, smooth, scale=(1.0, 1.06, 1.04), segments=64, start=0, end=146)
visor = material("goldvisor", (1.0, 0.62, 0.2), 0.06, 1)
sphere(0.2, (SUIT_U, 3.09, 1.335), visor, rot=(98, 0, 0), scale=(0.93, 1.0, 1.0), segments=64, start=0, end=63)
torus(0.176, 0.014, (SUIT_U, 3.008, 1.324), graphite, rot=(98, 0, 0), segments=72)
for direction in (-1, 1):
    cylinder(0.045, 0.035, (SUIT_U + direction * 0.205, 3.13, 1.34), graphite, rot=(0, 90, 0), bevel=0.008)
    cylinder(0.028, 0.045, (SUIT_U + direction * 0.21, 3.13, 1.34), orange, rot=(0, 90, 0), bevel=0.006)
    span(SUIT_U + direction * 0.2, 2.98, 1.47, SUIT_U + direction * 0.25, 3.12, 1.52, graphite, bevel=0.012)
    cylinder(0.018, 0.012, (SUIT_U + direction * 0.225, 2.976, 1.495), strip, rot=(90, 0, 0))

let_go("helmet", [made_since(before)], 3.5, 1)

# Moon rock on its pedestal ------------------------------------------------------------------
rock = (6.45, -2.95)
lathe([(0.22, 0), (0.22, 0.03), (0.13, 0.08), (0.11, 0.82), (0.19, 0.9), (0.2, 0.94), (0, 0.94)], (*rock, 0), smooth, segments=64)
torus(0.175, 0.005, (*rock, 0.945), strip, sides=6)
lathe([(0.165, 0), (0.165, 0.2), (0.15, 0.27), (0.1, 0.315), (0.0, 0.33)], (*rock, 0.94), clear, segments=64)
for k in range(3):
    t = k / 3 * math.tau
    cylinder(0.003, 0.05, (rock[0] + 0.03 * math.cos(t), rock[1] + 0.03 * math.sin(t), 0.965), alloy, segments=8, bevel=0)
before = set(bpy.data.objects)
scanned("moon_rock_01", (*rock, 0.985), (0, 0, 30), 1.15, only=["LOD0"])
let_go("moonrock", [made_since(before)], 0.8, 1)
collider(rock[0] - 0.24, rock[1] - 0.24, rock[0] + 0.24, rock[1] + 0.24)

# Loose equipment --------------------------------------------------------------------------------
for side in (-1, 1):
    for fore, aft in zip(RIBS, RIBS[1:]):
        vent(on_slope(side, (fore + aft) / 2), 1.3, 0.26)
    vent(along_wall(side, 6.2, 0.62))
vent(along_wall(1, 0.62, 1.46))
access_panel(1, 6.2, 1.35, 0.8, 0.7), access_panel(1, 7.35, 1.2, 0.8, 1.0), access_panel(-1, 7.35, 1.2, 0.8, 1.0)
access_panel(-1, 0.68, 1.4, 0.9, 0.9)
screen("screen_status", -1, 0.68, 1.46, 0.6, 0.4, proud=0.045)
handrail([(7.05, 3.44, 0.85), (7.05, 3.36, 0.85), (7.05, 3.36, 1.55), (7.05, 3.44, 1.55)], (0, 0.06, 0))
handrail([(7.05, -3.44, 0.85), (7.05, -3.36, 0.85), (7.05, -3.36, 1.55), (7.05, -3.44, 1.55)], (0, -0.06, 0))
for side in (-1, 1):
    pipe([(0.1, side * 3.32, 0.24), (1.5, side * 3.32, 0.24)], 0.035, alloy)
    for z, mat in ((1.85, orange), (1.79, smooth), (1.74, smooth)):
        pipe([(0.2, side * 3.46, z), (SLOPE_U, side * 3.46, z)], 0.018, mat)
tank = (0.62, 2.95)
for k, u in enumerate((0.42, 0.74)):
    lathe([(0, 0.02), (0.1, 0.03), (0.135, 0.08), (0.135, 0.72), (0.1, 0.8), (0.04, 0.83), (0.035, 0.88), (0, 0.88)], (u, 3.05, 0), orange if k else smooth, segments=40)
    torus(0.137, 0.008, (u, 3.05, 0.25), graphite, sides=8), torus(0.137, 0.008, (u, 3.05, 0.6), graphite, sides=8)
    cylinder(0.05, 0.015, (u, 3.05, 0.93), red if k else alloy, segments=8)
    cylinder(0.012, 0.07, (u, 3.05, 0.9), alloy)
    pipe([(u, 3.05, 0.9), (u, 3.25, 0.9), (u, 3.25, 1.2), (u, 3.45, 1.2)], 0.01, gold, 0.06)
collider(0.17, 2.85, 0.95, 3.5)


ENTRY = Matrix(((0, 0, 1, 0.05), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
for centre in (-2.62, -1.86, -1.1):
    shift = Matrix.Translation((centre, 0, 0))
    plate(rounded(0.73, 1.9, 0.05, centre=(0, 1.07)), 0.05, ENTRY @ shift @ Matrix.Translation((0, 0, 0.02)), smooth, bevel=0.012)
    plate(rounded(0.6, 0.5, 0.05, centre=(0, 0.5)), 0.02, ENTRY @ shift @ Matrix.Translation((0, 0, 0.05)), graphite, bevel=0.006)
    for k in range(9):
        span(0.105, centre - 0.25, 0.32 + k * 0.045, 0.118, centre + 0.25, 0.335 + k * 0.045, darkmetal, bevel=0.002)
    pipe([(0.09, centre + 0.27, 1.0), (0.135, centre + 0.27, 1.0), (0.135, centre + 0.27, 1.25), (0.09, centre + 0.27, 1.25)], 0.01, yellow, 0.03)
    span(0.093, centre - 0.3, 1.88, 0.098, centre - 0.18, 1.895, green, bevel=0.001)
quilt(2.2, 0.62, ENTRY @ Matrix.Translation((-1.86, 2.4, 0.0)), pad, cell=0.31, depth=0.05)
for centre in (1.22, 2.12):
    plate(rounded(0.84, 0.98, 0.06, centre=(0, 1.55)), 0.05, ENTRY @ Matrix.Translation((centre, 0, 0.02)), smooth, bevel=0.012)
    quilt(0.7, 0.84, ENTRY @ Matrix.Translation((centre, 1.55, 0.04)), pad, cell=0.21, depth=0.03)
span(0.05, 0.8, 0.86, 0.34, 2.54, 0.9, alloy, bevel=0.012)
span(0.05, 0.82, 0.1, 0.32, 2.52, 0.82, smooth, bevel=0.02, segments=3)
for centre in (1.25, 2.1):
    span(0.315, centre - 0.38, 0.16, 0.326, centre + 0.38, 0.76, graphite, bevel=0.004)
    span(0.322, centre - 0.12, 0.66, 0.335, centre + 0.12, 0.685, alloy, bevel=0.004)
span(0.31, 0.86, 0.835, 0.32, 2.5, 0.845, warm, bevel=0.002)
collider(0, 0.78, 0.35, 2.56)
scanned("potted_plant_04", (0.2, 2.3, 0.9), probe=True)
for k in range(3):
    let_go(f"cup{k}", [[lathe([(0, 0), (0.034, 0), (0.038, 0.004), (0.042, 0.1), (0.039, 0.1), (0.035, 0.008), (0, 0.008)], (0.18 + 0.03 * (k % 2), 1.0 + 0.12 * k, 0.9), (orange, smooth, graphite)[k])]], 0.12, 1)
foil = material("ration_foil", (0.72, 0.73, 0.75), 0.24, 1)
for k in range(3):
    before = set(bpy.data.objects)
    place_ = (0.17 + 0.025 * (k % 2), 1.44 + 0.15 * k, 0.917)
    cushion((0.115, 0.15, 0.036), place_, foil, rot=(0, 0, 12 - 17 * k), puff=0.85, wrinkle=0.007, seed=20 + k)
    cushion((0.082, 0.07, 0.0385), place_, (orange, smooth, graphite)[k], rot=(0, 0, 12 - 17 * k), puff=0.35, wrinkle=0.002, resolution=14, seed=20 + k)
    let_go(f"ration{k}", [made_since(before)], 0.1, 1)


def decal(name, side, u, z, width, height, proud=0.024):
    base = along_wall(side, u, z)
    w, h = width / 2, height / 2
    quad([base @ Vector(p) for p in ((-w, -h, proud), (w, -h, proud), (w, h, proud), (-w, h, proud))], material(f"decal_{name}", image=f"decal_{name}", rough=0.5, cutout=True))


decal("deck", 1, 6.2, 1.36, 0.56, 0.35)
decal("service", -1, 7.35, 1.55, 0.6, 0.117)
decal("caution", 1, 7.35, 0.78, 0.6, 0.075)
picture((SUIT_U - 0.32, 2.845, 0.72), 0.34, 0.133, (0, -1, 0), material("decal_eva", image="decal_eva", rough=0.5, cutout=True))
picture((0.0965, -1.92, 1.55), 0.5, 0.31, (1, 0, 0), material("decal_deck"))
picture((0.0965, -1.1, 1.62), 0.5, 0.0625, (1, 0, 0), material("decal_caution"))

# Inner face of the door --------------------------------------------------------------------------
before = set(bpy.data.objects)
span(-0.041, -0.455, 0.008, -0.004, 0.455, 2.095, smooth, bevel=0.004)
door_plane = Matrix.Translation((-0.004, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
plate([(-0.38, 0.12), (0.38, 0.12), (0.38, 1.75), (0.2, 1.98), (-0.2, 1.98), (-0.38, 1.75)], 0.024, door_plane, shell, holes=[rounded(0.3, 0.42, 0.06, centre=(0, 1.5))], bevel=0.008)
plate(rounded(0.36, 0.48, 0.08, centre=(0, 1.5)), 0.034, door_plane, graphite, holes=[rounded(0.28, 0.4, 0.05, centre=(0, 1.5))], bevel=0.006)
span(-0.006, -0.36, 1.0, 0.018, 0.36, 1.06, orange, bevel=0.008)
span(-0.004, 0.28, 0.95, 0.05, 0.36, 1.11, graphite, bevel=0.012)
span(0.048, 0.3, 1.04, 0.052, 0.34, 1.05, green, bevel=0.001)
pipe([(0.0, 0.32, 0.7), (0.055, 0.32, 0.7), (0.055, 0.32, 0.92), (0.0, 0.32, 0.92)], 0.012, yellow, 0.03)
leaf = [o for o in bpy.data.objects if o not in before]
from corridor_door import join_leaf

door = join_leaf(leaf, "door_208_inner", (0, -0.455, 0))

# Lights --------------------------------------------------------------------------------------------
light("AREA", (2.2, 0, HEIGHT - 0.14), 5, (0.92, 0.95, 1.0), 3.5, size_y=0.6)
light("AREA", (5.0, 0, HEIGHT - 0.14), 3, (0.92, 0.95, 1.0), 2.4, size_y=0.6)
light("SPOT", (SUIT_U, 2.98, 1.97), 12, (0.8, 0.9, 1.0), 0.03, spot=80, rot=(14, 0, 0))
light("SPOT", (rock[0], rock[1], 2.3), 14, (0.85, 0.92, 1.0), 0.03, spot=26)
sun_direction = Vector((-0.80, 0.42, -0.43)).normalized()
sun = light("SUN", (0, 0, 0), 11, (1.0, 0.93, 0.84), 0.012, group="window")
sun.matrix_world = sun_direction.to_track_quat("-Z", "Y").to_matrix().to_4x4()
light("AREA", (DEPTH + 2.6, 0.4, 1.4), 300, (0.62, 0.72, 1.0), 6, group="window", rot=(0, 90, 0), size_y=8)
light("AREA", (DEPTH + 0.6, 0, 4.6), 60, (0.5, 0.62, 1.0), 4, group="window", rot=(0, 30, 0), size_y=6)

lever = join_leaf(handle, "gravity_lever", handle_pivot)
flat = lambda p: [round(c, 4) for c in p]
facts = {
    "lever": {"pivot": flat(handle_pivot), "grip": flat(handle_grip)},
    "jar": {"at": [*rock, 0.94], "radius": 0.15, "tall": 0.27},
    "loose": [{key: [None if p is None else flat(p) for p in value] if key == "knots" else [[flat(p - thing["at"]) for p in hull] for hull in value] if key == "hulls" else flat(value) if key == "at" else value for key, value in thing.items()} for thing in known],
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "space.facts.json").write_text(json.dumps(facts))

LIGHT = {"DIRECT", "INDIRECT"}
finish(
    "space",
    [door, lever, *adrift()],
    root=Matrix.Translation((1.35, -2, 0)),
    resolution=4096,
    groups=("lamps", "window", ("bare", [("lamps", LIGHT, 0.55 / 1.05), ("window", LIGHT)])),
    absent=("bare", NAME),
    detail=(("console_|readerglass", 1.5), ("seat_", 2.2), ("safety_orange", 1.3)),
    views=[((0.35, 0, 1.62), (8, 0, 1.4)), ((6.9, 0.6, 1.6), (0.2, -0.4, 1.1)), ((3.0, 0.5, 1.6), (5.2, -3.4, 1.0)), ((3.6, -0.8, 1.7), (3.8, 3.4, 0.8)), ((4.2, -2.15, 1.5), (4.2, -3.0, 0.92)), ((4.75, -2.25, 1.35), (4.95, -2.96, 0.92)), ((3.55, -2.25, 1.35), (3.35, -2.96, 0.92)), ((5.3, -0.55, 1.45), (4.2, -1.8, 0.65)), ((2.9, -0.8, 1.5), (4.3, -2.2, 0.75)), ((3.75, -2.95, 1.55), (4.28, -1.72, 0.78)), ((3.2, -0.7, 1.62), (4.2, -1.5, 0.9))],
)
