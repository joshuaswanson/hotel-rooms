"""Beach villa. Doorway at the origin; the whole far side is open to the sea at +X."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import shore
from bake import PREVIEW_ONLY, finish
from corridor_door import join_leaf
from kit import *
from kit import _link
from palm import frond, palm_materials
from shore import sheet

DEPTH, HALF, EAVE, RIDGE = 7.5, 3.9, 2.75, 5.0
DECK, DECK_HALF, STAIR = 10.6, 4.7, 1.7
SLOPE = (RIDGE - EAVE) / HALF
ROOF_END, OVER = 8.7, 5.0

reset()
rng = random.Random(5)
plaster = material("plaster", scan="limewash", tile=2.6, mapping="world", bump=1.2)
floorwood = material("palefloor", scan="seafloor", tile=2.0, mapping="grain", bump=0.7)
palewood = material("palewood", scan="paleoak", tile=1.3, mapping="grain", bump=1.0)
teak = material("teak", scan="honeywood", tile=1.4, mapping="grain", bump=0.9)
drift = material("deckgrey", scan="silverdeck", tile=1.8, mapping="grain", bump=1.2)
reed = material("reed", scan="reed", tile=1.6, mapping="world", bump=1.4)
straw = material("straw", (0.44, 0.34, 0.18), 0.9)
cane = material("cane", (0.52, 0.36, 0.17), 0.42)
rope = material("rope", scan="hessian_230", tile=0.12)
jute = material("jute", scan="hessian_230", tile=0.3, bump=1.6)
linen = material("linen", scan="linen", tile=0.4)
cotton = material("cotton", scan="whitecotton", tile=0.35, bump=0.8)
boucle = material("boucle", scan="linen", tile=0.3, bump=1.6)
teal = material("tealcloth", (0.02, 0.17, 0.19), 0.85)
coral = material("coralcloth", (0.62, 0.17, 0.09), 0.85)
shutter = material("shutterblue", scan="seapaint", tile=0.55, mapping="grain", bump=1.5)
brass = material("brass", (0.6, 0.4, 0.16), 0.32, 1)
ceramic = material("ceramic", (0.75, 0.72, 0.66), 0.25, coat=0.4)
gap = material("shadowgap", (0.02, 0.018, 0.015), 0.95)
gauze = material("sheer_gauze", (0.9, 0.88, 0.84), 0.9, alpha=0.55)
pane = material("lantern_pane", (0.9, 0.7, 0.45), 0.5, glow=(1.0, 0.52, 0.2), power=5)
WARM = (1, 0.62, 0.32)


def roof(across):
    return RIDGE - SLOPE * abs(across)


def beam(a, b, radius, mat=None, sides=14):
    return tube([a, Vector(a).lerp(Vector(b), 0.5) + Vector((0, 0, rng.uniform(-0.01, 0.01))), b], radius, mat or palewood, resolution=max(2, sides // 4))


# Floor ---------------------------------------------------------------------------------------
across = -HALF - 0.12
while across < HALF + 0.1:
    width = 0.17
    split = rng.uniform(1.6, 6.0)
    for u0, u1 in ((-0.02, split - 0.0015), (split + 0.0015, DEPTH + 0.1)):
        lift = rng.uniform(-0.0015, 0.001)
        span(u0, across, -0.03, u1, across + width - 0.003, lift, floorwood, bevel=0.0025)
    across += width
span(0, -HALF - 0.1, -0.09, DEPTH, HALF + 0.1, -0.06, gap, bevel=0)

# Walls ---------------------------------------------------------------------------------------------
UPRIGHT = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
ALONG = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
gable = [(-HALF - 0.14, -0.1), (-0.56, -0.1), (-0.56, 2.2), (0.56, 2.2), (0.56, -0.1), (HALF + 0.14, -0.1), (HALF + 0.14, EAVE + 0.02), (0, RIDGE + 0.08), (-HALF - 0.14, EAVE + 0.02)]
plate(gable, 0.1, Matrix.Translation((0.05, 0, 0)) @ UPRIGHT, plaster, bevel=0)
for side in (-1, 1):
    span(-0.03, side * 0.461, 0, 0.13, side * 0.56, 2.2, palewood, bevel=0.008)
    span(0.1, side * 0.561, 0, 0.125, side * 0.66, 2.3, palewood, bevel=0.006)
span(-0.03, -0.4605, 2.099, 0.13, 0.4605, 2.2, palewood, bevel=0.008)
span(0.09, -0.5605, 2.2005, 0.124, 0.5605, 2.3005, palewood, bevel=0.004)
span(0.1, -0.66, 2.301, 0.13, 0.66, 2.39, palewood, bevel=0.006)
WINDOWS = {-1: (2.55, 5.45, 0.95, 2.3), 1: (3.5, 6.2, 0.95, 2.3)}
for side, (u0, u1, z0, z1) in WINDOWS.items():
    hole = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    plate([(0.1, -0.1), (DEPTH, -0.1), (DEPTH, EAVE), (0.1, EAVE)], 0.18, Matrix.Translation((0, side * (HALF + 0.09), 0)) @ ALONG, plaster, holes=[hole], bevel=0)
    for z in (z0 - 0.03, z1 - 0.02):
        span(u0 - 0.06, side * (HALF - 0.05), z, u1 + 0.06, side * (HALF + 0.24), z + 0.05, palewood, bevel=0.008)
    for u in (u0, (u0 + u1) / 2 - 0.02, u1 - 0.04):
        span(u, side * (HALF + 0.03), z0 + 0.02, u + 0.04, side * (HALF + 0.15), z1 - 0.02, palewood, bevel=0.006)
    leaf_width = (u1 - u0) / 4
    for hinge, direction in ((u0, -1), (u1, 1)):
        for fold in (0, 1):
            frame = Matrix.Translation((hinge + direction * leaf_width * (0.5 + fold * 0.97), side * (HALF + 0.25 + 0.05 * fold), (z0 + z1) / 2)) @ Matrix.Rotation(direction * side * math.radians(-6 - 7 * fold), 4, "Z")
            tall = z1 - z0
            for x in (-1, 1):
                box((0.05, 0.035, tall), (0, 0, 0), shutter, bevel=0.004).matrix_world = frame @ Matrix.Translation((x * (leaf_width / 2 - 0.03), 0, 0))
            for z in (-1, 0, 1):
                box((leaf_width - 0.12, 0.033, 0.055), (0, 0, 0), shutter, bevel=0.004).matrix_world = frame @ Matrix.Translation((0, 0, z * (tall / 2 - 0.03)))
            for k in range(26):
                z = -tall / 2 + 0.08 + k * (tall - 0.16) / 25
                if abs(z) > 0.05:
                    box((leaf_width - 0.115, 0.007, 0.046), (0, 0, 0), shutter, bevel=0).matrix_world = frame @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(38 * side), 4, "X")
    span(0.1, side * (HALF - 0.018), 0, DEPTH - 0.1, side * HALF, 0.12, palewood, bevel=0.005)
for side in (-1, 1):
    span(0.02, side * (HALF + 0.005), -1.2, DEPTH, side * (HALF + 0.215), -0.095, plaster, bevel=0.01)
collider(-0.1, 0.49, 0.14, HALF), collider(-0.1, -HALF, 0.14, -0.49)
collider(0, HALF, DEPTH, HALF + 0.35), collider(0, -HALF - 0.35, DEPTH, -HALF)

# Roof ------------------------------------------------------------------------------------------------
for side in (-1, 1):
    for k in range(14):
        u = 0.3 + k * 0.63
        beam((u, side * 0.02, RIDGE - 0.02), (u, side * OVER, roof(OVER) - 0.02), 0.045)
    for k in range(20):
        y = side * (0.16 + k * 0.25)
        beam((0.1, y, roof(y) + 0.045), (ROOF_END, y, roof(y) + 0.045), 0.013, cane, 8)
    beam((0.1, side * HALF, EAVE + 0.02), (ROOF_END - 0.1, side * HALF, EAVE + 0.02), 0.085)
    beam((DEPTH, side * (HALF + 0.02), -0.9), (DEPTH, side * (HALF + 0.02), EAVE + 0.02), 0.105)
    beam((DEPTH, side * HALF, 1.95), (DEPTH, side * (HALF - 0.85), EAVE + 0.1), 0.05)
    for z in (EAVE - 0.05, 2.05):
        for k in range(5):
            torus(0.112, 0.011, (DEPTH, side * (HALF + 0.02), z + k * 0.02), rope, segments=26, sides=6)
for u in (2.5, 5.0, DEPTH):
    beam((u, -HALF - 0.2, EAVE + 0.15), (u, HALF + 0.2, EAVE + 0.15), 0.09)
    beam((u, 0, EAVE + 0.2), (u, 0, RIDGE - 0.06), 0.062)
    for side in (-1, 1):
        beam((u, 0, EAVE + 0.55), (u, side * 1.35, roof(1.35) - 0.04), 0.042)
beam((0.1, 0, RIDGE - 0.03), (ROOF_END + 0.1, 0, RIDGE - 0.03), 0.085)
for side in (-1, 1):
    def slope(u, v):
        x, y = 0.02 + (ROOF_END + 0.05) * u, side * (OVER + 0.1) * v
        return Vector((x, y, roof(y) + 0.062 + 0.022 * noise.noise(Vector((x * 3.1, y * 2.2, side)))))

    shell = sheet(80, 50, slope, reed, "thatch")
    del shell["keep_uv"]
    shell.data.uv_layers.remove(shell.data.uv_layers[0])
    modifier = shell.modifiers.new("thick", "SOLIDIFY")
    modifier.thickness = 0.26
    modifier.offset = 1 if shell.data.polygons[0].normal.z > 0 else -1


cap = 0.62


def ridge_cap(u, v):
    y = (v * 2 - 1) * cap
    lift = 0.35 + 0.03 * math.sin(u * 60) * abs(v * 2 - 1)
    return Vector((0.02 + (ROOF_END + 0.09) * u, y, RIDGE + lift + 0.05 - SLOPE * math.sqrt(y * y + 0.02) * 1.02))


saddle = sheet(70, 18, ridge_cap, reed, "ridge")
del saddle["keep_uv"]
saddle.data.uv_layers.remove(saddle.data.uv_layers[0])
saddle.modifiers.new("thick", "SOLIDIFY").thickness = 0.07


def fringe(count, where):
    """Loose straw as thin three-sided spikes."""
    vertices, faces = [], []
    for _ in range(count):
        root, heading, length = where()
        across_ = heading.orthogonal().normalized()
        other = heading.cross(across_)
        radius, start = rng.uniform(0.002, 0.004), len(vertices)
        vertices += [root + (across_ * math.cos(t) + other * math.sin(t)) * radius for t in (0, 2.09, 4.19)]
        vertices.append(root + heading * length + Vector((0, 0, -length * rng.uniform(0, 0.25))))
        faces += [(start + k, start + (k + 1) % 3, start + 3) for k in range(3)]
    mesh = bpy.data.meshes.new("fringe")
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    _link("fringe", mesh, Matrix(), straw, None)


def eave_straw():
    side = rng.choice((-1, 1))
    y = side * (OVER + rng.uniform(-0.16, 0.1))
    return Vector((rng.uniform(0.15, ROOF_END), y, roof(y) + rng.uniform(0.04, 0.28))), Vector((rng.uniform(-0.16, 0.16), side, -SLOPE - rng.uniform(0, 0.5))).normalized(), rng.uniform(0.12, 0.32)


def gable_straw():
    y = rng.uniform(-OVER, OVER)
    return Vector((ROOF_END + rng.uniform(-0.02, 0.08), y, roof(y) + rng.uniform(0.05, 0.28))), Vector((rng.uniform(0.35, 1), rng.uniform(-0.2, 0.2) + math.copysign(0.45, y), -rng.uniform(0.2, 0.75))).normalized(), rng.uniform(0.08, 0.22)


fringe(2600, eave_straw), fringe(2400, gable_straw)

# Deck, skirt and stairs ----------------------------------------------------------------------------------------
u = DEPTH + 0.105
while u < DECK - 0.05:
    span(u, -DECK_HALF, -0.035, u + 0.137, DECK_HALF, rng.uniform(-0.004, 0.0), drift, bevel=0.005)
    for y in np.linspace(-DECK_HALF + 0.1, DECK_HALF - 0.1, 8):
        for d in (0.035, 0.1):
            cylinder(0.005, 0.004, (u + d, y, 0.0005), gap, segments=6, bevel=0)
    u += 0.143
span(DEPTH, -DECK_HALF, -0.16, DECK, DECK_HALF, -0.05, gap, bevel=0)
for y in (-DECK_HALF, DECK_HALF):
    span(DEPTH + 0.1, y - 0.02, -0.24, DECK + 0.02, y + 0.02, -0.04, drift, bevel=0.005)
span(DECK, -DECK_HALF, -0.24, DECK + 0.035, DECK_HALF, -0.04, drift, bevel=0.005)
for u in (8.0, DECK - 0.15):
    for y in (-DECK_HALF + 0.15, -1.8, 1.8, DECK_HALF - 0.15):
        beam((u, y, -1.3), (u, y, -0.08), 0.085)
for k in range(3):
    span(DECK + 0.04 + 0.34 * k, -STAIR, -0.23 - 0.19 * k, DECK + 0.38 + 0.34 * k, STAIR, -0.19 - 0.19 * k, drift, bevel=0.006)
    span(DECK + 0.05 + 0.34 * k, -STAIR + 0.05, -0.34 - 0.19 * k, DECK + 0.075 + 0.34 * k, STAIR - 0.05, -0.231 - 0.19 * k, drift, bevel=0)
for side in (-1, 1):
    tube([(DECK + 0.03, side * (STAIR - 0.12), -0.3), (DECK + 1.12, side * (STAIR - 0.12), -0.92)], 0.06, drift, resolution=2, smooth_path=False)
    posts = [Vector((DECK - 0.1, side * (STAIR + 0.1), 0)), Vector((DECK - 0.1, side * 3.2, 0)), Vector((DECK - 0.1, side * (DECK_HALF - 0.1), 0)), Vector((DEPTH + 1.45, side * (DECK_HALF - 0.1), 0))]
    for post in posts:
        beam(post + Vector((0, 0, -0.1)), post + Vector((0, 0, 0.88)), 0.05, drift)
        sphere(0.062, post + Vector((0, 0, 0.9)), drift, segments=16, scale=(1, 1, 0.6))
    for a, b in zip(posts, posts[1:]):
        for z, sag in ((0.78, 0.13), (0.42, 0.1)):
            tube([a.lerp(b, t) + Vector((0, 0, z - sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, 9)], 0.014, rope, resolution=2)
    collider(DECK - 0.18, side * (STAIR + 0.02), DECK + 1.1, side * (DECK_HALF + 0.1))
    collider(0, side * (DECK_HALF - 0.16), DECK, side * (DECK_HALF + 0.2))

# Canopy bed facing the sea ------------------------------------------------------------------------------------------
BU, BV, BW, BL = 0.3, 2.42, 2.05, 2.2
frame_top = 2.35
corners = [(BU, BV - BW / 2), (BU, BV + BW / 2), (BU + BL, BV + BW / 2), (BU + BL, BV - BW / 2)]
for u, v in corners:
    span(u - 0.045, v - 0.045, 0, u + 0.045, v + 0.045, frame_top, palewood, bevel=0.008)
for (u0, v0), (u1, v1) in zip(corners, corners[1:] + corners[:1]):
    for z, tall in ((frame_top, 0.07), (0.2, 0.17)):
        lengthwise = u0 != u1
        a, b = (min(u0, u1), min(v0, v1)), (max(u0, u1), max(v0, v1))
        span(a[0] + 0.0455 * lengthwise - 0.03 * (not lengthwise), a[1] + 0.0455 * (not lengthwise) - 0.03 * lengthwise, z - 0.001, b[0] - 0.0455 * lengthwise + 0.03 * (not lengthwise), b[1] - 0.0455 * (not lengthwise) + 0.03 * lengthwise, z + tall, palewood, bevel=0.006)
for k in range(11):
    v = BV - BW / 2 + 0.12 + k * (BW - 0.24) / 10
    beam((BU, v, 0.4), (BU, v, 1.14 + 0.1 * math.sin(k / 10 * math.pi)), 0.014, cane, 8)
beam((BU, BV - BW / 2, 1.13), (BU, BV + BW / 2, 1.13), 0.03)
mattress = box((BL - 0.14, BW - 0.1, 0.26), (BU + BL / 2 + 0.02, BV, 0.5), cotton, bevel=0.07, segments=5)
duvet = drape(1.62, BW + 0.62, (BU + 1.5, BV, 0.74), [mattress], linen, frames=46, resolution=0.036, thickness=0.035, wrinkle=0.09, name="duvet")
throw = drape(0.62, BW + 0.5, (BU + 1.86, BV, 0.83), [mattress, duvet], teal, frames=40, resolution=0.036, thickness=0.014, wrinkle=0.03, name="throw")
for index, (u, v, size, mat, lean, z) in enumerate(((0.17, -0.48, (0.18, 0.72, 0.5), cotton, 22, 0.86), (0.165, 0.48, (0.18, 0.72, 0.5), cotton, 20, 0.86), (0.355, -0.44, (0.17, 0.62, 0.44), coral, 28, 0.845), (0.36, 0.46, (0.17, 0.62, 0.44), coral, 29, 0.845), (0.55, 0.02, (0.15, 0.5, 0.34), linen, 34, 0.795))):
    pillow = cushion((size[2], size[1], size[0]), (0, 0, 0), mat, puff=0.72, seed=index, wrinkle=0.012)
    pillow.matrix_world = Matrix.Translation((BU + u, BV + v, z)) @ Matrix.Rotation(math.radians(-90 - lean), 4, "Y")
collider(BU - 0.2, BV - BW / 2 - 0.05, BU + BL + 0.05, HALF)


def tied_curtain(u, v, inward, toward, bedding=0.13):
    """Gauze gathered on its rail, pinched by a tie and flaring to the floor."""
    inward, toward = Vector((*inward, 0)), Vector((*toward, 0))

    def shape(a, b):
        z = frame_top - 0.02 - (frame_top - 0.05) * b
        waist = math.exp(-(((z - 1.05) / 0.5) ** 2)) if z > 1.05 else 1 - 0.36 * (1.05 - z)
        reach = 0.58 * (1 - 0.8 * waist)
        ripple = 0.032 * math.sin(a * 44) * (1 - 0.5 * waist)
        fall = min(1, max(0, (1.04 - z) / 0.36))
        clear_of_bedding = bedding * fall * (2 - fall)
        return Vector((u, v, z)) + inward * (0.055 + a * reach) + toward * (0.05 + clear_of_bedding + ripple)

    sheet(110, 44, shape, gauze, "curtain")
    torus(0.075, 0.014, Vector((u, v, 1.05)) + inward * 0.11 + toward * 0.05, rope, segments=24, sides=6)


tied_curtain(BU + BL, BV - BW / 2, (0, 1), (1, 0)), tied_curtain(BU + BL, BV + BW / 2, (0, -1), (1, 0))
tied_curtain(BU + BL, BV - BW / 2, (-1, 0), (0, -1)), tied_curtain(BU, BV - BW / 2, (1, 0), (0, -1), bedding=0.015)
sheet(60, 60, lambda a, b: Vector((BU - 0.03 + (BL + 0.06) * a, BV - BW / 2 - 0.03 + (BW + 0.06) * b, frame_top + 0.085 - 0.16 * math.sin(math.pi * min(1, (a * 3) % 1.0001)) * (0.8 + 0.2 * math.sin(b * 9)))), gauze, "canopy")

# Full-height curtains that frame the sea --------------------------------------------------------------------------------
beam((DEPTH - 0.28, -HALF + 0.05, 2.6), (DEPTH - 0.28, HALF - 0.05, 2.6), 0.018, brass)
for side in (-1, 1):
    sheet(150, 40, lambda a, b: Vector((DEPTH - 0.28 + 0.045 * math.sin(a * 62) * (0.75 + 0.35 * b), side * (HALF - 0.1 - a * (1.05 + 0.12 * b)), 2.59 - 2.56 * b)), gauze, "sea_curtain")

# Bedside tables and lamps ----------------------------------------------------------------------------------------------------


def table_lamp(at, scale=1.0):
    lathe([(0, 0), (0.07, 0), (0.095, 0.05), (0.1, 0.12), (0.06, 0.2), (0.022, 0.24), (0.018, 0.27), (0, 0.27)], at, ceramic, scale=scale)
    x, y, z = at
    lathe([(0.125, 0.27), (0.165, 0.265), (0.12, 0.47), (0.118, 0.47), (0.162, 0.268)], at, pane, scale=scale)
    light("POINT", (x, y, z + 0.38 * scale), 7, WARM, 0.08)


scanned("side_table_01", (0.38, 1.0, 0), (0, 0, 90))
table_lamp((0.36, 1.0, 0.552))
collider(0.1, 0.76, 0.62, 1.32)

# Brass lamp over the door
LAMP = Vector((0.5, 0, 2.5))
cylinder(0.05, 0.02, (0.11, 0, 2.62), brass, rot=(0, 90, 0), segments=32)
tube([(0.115, 0, 2.62), (0.26, 0, 2.73), (0.42, 0, 2.74), (0.5, 0, 2.68), (0.5, 0, 2.6)], 0.009, brass, resolution=3)
lathe([(0, 0.115), (0.022, 0.115), (0.05, 0.1), (0.1, 0.045), (0.125, 0), (0.12, 0), (0.095, 0.041), (0.046, 0.093), (0, 0.105)], LAMP, brass, segments=48)
sphere(0.027, LAMP + Vector((0, 0, 0.04)), pane, segments=20)
light("POINT", LAMP + Vector((0, 0, 0.005)), 20, WARM, 0.03)

# Sofa under the window ------------------------------------------------------------------------------------------------------------
S0, S1, SB = 2.35, 5.25, -HALF + 0.03
span(S0, SB, 0.12, S1, SB + 0.92, 0.24, teak, bevel=0.012)
for u in (S0 + 0.12, S1 - 0.12):
    for y in (SB + 0.1, SB + 0.8):
        cylinder(0.03, 0.12, (u, y, 0.06), teak, segments=16)
for u in (S0, S1 - 0.06):
    span(u, SB, 0.241, u + 0.06, SB + 0.92, 0.6, teak, bevel=0.012)
third = (S1 - S0 - 0.14) / 3
for k in range(3):
    centre = S0 + 0.07 + third * (k + 0.5)
    cushion((third - 0.01, 0.86, 0.2), (centre, SB + 0.47, 0.335), boucle, puff=0.35, seed=k + 9, wrinkle=0.006)
    back = cushion((third - 0.02, 0.46, 0.2), (0, 0, 0), boucle, puff=0.5, seed=k + 20, wrinkle=0.008)
    back.matrix_world = Matrix.Translation((centre, SB + 0.125, 0.63)) @ Matrix.Rotation(math.radians(102), 4, "X")
for u, mat, turn, seed in ((S0 + 0.36, coral, 14, 31), (S0 + 0.83, linen, -8, 32), (S1 - 0.42, teal, -16, 33)):
    pillow = cushion((0.46, 0.44, 0.17), (0, 0, 0), mat, puff=0.75, seed=seed, wrinkle=0.01)
    pillow.matrix_world = Matrix.Translation((u, SB + 0.315, 0.65)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(116), 4, "X")
collider(S0, -HALF, S1, SB + 0.92)

# Jute rug and driftwood table --------------------------------------------------------------------------------------------------------
RUG = (3.85, -1.75)
ridges = [(0, 0.006)]
for k in range(18):
    r = 0.02 + k * 0.072
    ridges += [(r + 0.002, 0.004), (r + 0.018, 0.02), (r + 0.052, 0.021), (r + 0.068, 0.005)]
chop(lathe(ridges + [(1.32, 0)], (*RUG, 0.002), jute, segments=96, smooth=60), (*RUG, 0), (0, 0, 1), 6)
slab = [((0.62 + 0.07 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 1)))) * math.cos(t), (0.4 + 0.06 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 7)))) * math.sin(t)) for t in (k / 64 * math.tau for k in range(64))]
plate(slab, 0.06, Matrix.Translation((*RUG, 0.36)), teak, bevel=0.014)
for x, y in ((-0.36, -0.16), (0.38, -0.12), (0.02, 0.22)):
    beam((RUG[0] + x * 1.12, RUG[1] + y * 1.15, 0.015), (RUG[0] + x, RUG[1] + y, 0.335), 0.034, drift)
collider(RUG[0] - 0.62, RUG[1] - 0.4, RUG[0] + 0.62, RUG[1] + 0.4)
top = 0.391
bowl = (RUG[0] - 0.22, RUG[1] + 0.04)
scanned("carved_wooden_plate", (*bowl, top))
scanned("bananas", (bowl[0] - 0.26, bowl[1] - 0.142, top + 0.052), (0, 0, 35), only=["bunch"])
scanned("food_lime_01", (RUG[0] - 0.06, RUG[1] - 0.2, top))
scanned("lambis_shell", (RUG[0] + 0.12, RUG[1] - 0.17, top), (0, 0, 50), 1.15)
scanned("fishermans_hat", (RUG[0] + 0.36, RUG[1] + 0.06, top + 0.03), (0, 0, 20))

# Drinks in coconuts --------------------------------------------------------------------------------------------------------------------------
husk = material("huskgreen", scan="huskgreen", tile=0.3)
flesh = material("coconutflesh", (0.86, 0.84, 0.76), 0.6)
paper = material("strawpaper", (0.75, 0.2, 0.14), 0.7)
for x, y in ((0.06, 0.2),):
    at = Vector((RUG[0] + x, RUG[1] + y, top))
    lathe([(0, 0), (0.035, 0), (0.066, 0.03), (0.078, 0.075), (0.066, 0.118), (0.046, 0.134)], at, husk)
    lathe([(0.046, 0.134), (0.042, 0.137), (0.034, 0.128), (0, 0.122)], at, flesh)
    tube([at + Vector((0.01, 0, 0.12)), at + Vector((0.035, 0.01, 0.21)), at + Vector((0.075, 0.02, 0.235))], 0.0035, paper, resolution=2)

# Console between door and corner ---------------------------------------------------------------------------------------------------------------
C0, C1 = -3.35, -1.65
span(0.12, C0, 0.76, 0.5, C1, 0.8, teak, bevel=0.008)
span(0.14, C0 + 0.06, 0.2, 0.48, C1 - 0.06, 0.225, teak, bevel=0.005)
for u in (0.15, 0.44):
    for v in (C0 + 0.03, C1 - 0.075):
        span(u, v, 0, u + 0.045, v + 0.045, 0.76, teak, bevel=0.005)
collider(0.1, C0, 0.52, C1)
table_lamp((0.31, C0 + 0.25, 0.8), 1.1)
scanned("ceramic_vase_02", (0.3, C1 - 0.3, 0.8), scale=1.15)
scanned("ceramic_vase_04", (0.33, C1 - 0.62, 0.8), (0, 0, 40), 0.9)
scanned("wicker_basket_01", (0.31, C0 + 0.42, 0.225), (0, 0, 90), 1.25)
scanned("wicker_basket_02", (0.3, C1 - 0.42, 0.225), (0, 0, 80), 1.1)
mats = palm_materials()
frond_rng = random.Random(4)
for k in range(5):
    frond(Vector((0.3, C1 - 0.3, 1.06)), 0.3 + k * 0.95, 1.12 - 0.09 * (k % 3), 0.85 + 0.08 * (k % 2), frond_rng, mats["leaf"], mats["stalk"], droop=0.55)

# Woven sunburst and photographs on the wall ------------------------------------------------------------------------------------------------------------
SUN = Vector((0.115, -2.5, 1.78))
for k in range(64):
    angle = k / 64 * math.tau
    ray = Vector((0, math.cos(angle), math.sin(angle)))
    beam(SUN + ray * 0.17, SUN + ray * (0.42 + 0.07 * (k % 2)) + Vector((0.012, 0, 0)), 0.0065, cane, 8)
for k in range(9):
    torus(0.165 - k * 0.019, 0.011, SUN + Vector((0.01, 0, 0)), jute, rot=(0, 90, 0), segments=48, sides=8)

# Hanging rattan egg chair ------------------------------------------------------------------------------------------------------------------------------------
EGG = Vector((6.35, 2.75, 1.12))
facing = Matrix.Rotation(math.radians(-28), 4, "Z")


def egg(theta, phi):
    """phi 0 is the crown; the shell is open towards the sea."""
    radius = 0.56 * math.sin(phi) ** 0.8
    return EGG + facing @ Vector((radius * math.cos(theta), radius * 1.05 * math.sin(theta), 0.78 * math.cos(phi) - 0.02))


rim = 0.95
for k in range(33):
    theta = rim + (math.tau - 2 * rim) * k / 32
    tube([egg(theta, phi) for phi in np.linspace(0.06, math.pi - 0.06, 22)], 0.0068, cane, resolution=1, step=1)
for k in range(1, 20):
    phi = k / 20 * math.pi
    tube([egg(theta, phi) for theta in np.linspace(rim, math.tau - rim, 34)], 0.0055, cane, resolution=1, step=1)
for theta in (rim, -rim):
    tube([egg(theta, phi) for phi in np.linspace(0.0, math.pi, 30)], 0.02, cane, resolution=3, step=1)
beam(EGG + Vector((0, 0, 0.76)), (EGG.x, EGG.y, roof(EGG.y) - 0.02), 0.011, rope, 8)
seat = cushion((0.82, 0.84, 0.2), EGG + facing @ Vector((-0.03, 0, -0.44)), linen, rot=(0, 0, -28), puff=0.7, seed=41, wrinkle=0.01)
pillow = cushion((0.44, 0.42, 0.16), (0, 0, 0), coral, puff=0.75, seed=42, wrinkle=0.01)
pillow.matrix_world = Matrix.Translation(EGG + facing @ Vector((-0.39, 0, -0.126))) @ facing @ Matrix.Rotation(math.radians(-108), 4, "Y")
collider(EGG.x - 0.55, EGG.y - 0.55, EGG.x + 0.5, HALF)

# Lanterns, plants, surfboard -----------------------------------------------------------------------------------------------------------------------------------------


def rattan_lantern(at, radius, hang):
    at = Vector(at)
    for k in range(26):
        angle = k / 26 * math.tau
        tube([at + Vector((radius * math.sin(p) ** 0.7 * math.cos(angle), radius * math.sin(p) ** 0.7 * math.sin(angle), radius * 0.95 * math.cos(p))) for p in np.linspace(0.25, math.pi - 0.25, 12)], 0.004, cane, resolution=1, step=1)
    for p in np.linspace(0.3, math.pi - 0.3, 9):
        torus(radius * math.sin(p) ** 0.7, 0.004, at + Vector((0, 0, radius * 0.95 * math.cos(p))), cane, segments=36, sides=6)
    sphere(radius * 0.36, at, pane, segments=20)
    beam(at + Vector((0, 0, radius * 0.9)), (at.x, at.y, hang), 0.006, rope, 8)
    light("POINT", at, 16, WARM, radius)


rattan_lantern((5.0, -1.75, 2.18), 0.24, EAVE + 0.08), rattan_lantern((2.5, 1.0, 2.3), 0.17, EAVE + 0.08)
scanned("potted_plant_01", (6.85, -3.3, 0), (0, 0, 30), 1.5)
collider(6.5, -3.7, 7.2, -2.95)
scanned("potted_plant_04", (0.31, C0 + 0.62, 0.8), (0, 0, 0), 1.0)
board = material("surfboard", (0.84, 0.83, 0.78), 0.18, coat=0.8)
stripe = material("surfstripe", (0.03, 0.30, 0.34), 0.2, coat=0.8)


def surfboard(at, turn, lean):
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(lean), 4, "X")
    vertices, faces = [], []
    rows, sides = 44, 24
    for j in range(rows + 1):
        t = j / rows
        width = 0.27 * (math.sin(math.pi * min(1, t * 0.96 + 0.035)) ** 0.62)
        rocker = 0.16 * max(0, t - 0.55) ** 2 * 3 + 0.05 * max(0, 0.2 - t) ** 2 * 10
        for i in range(sides):
            a = i / sides * math.tau
            vertices.append(frame @ Vector((width * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), rocker + 0.033 * math.sin(a) * min(1, width * 9), 2.05 * t)))
    for j in range(rows):
        for i in range(sides):
            a, b = j * sides + i, j * sides + (i + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    mesh = bpy.data.meshes.new("board")
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    obj = _link("board", mesh, Matrix(), board, 180)
    obj.data.materials.append(stripe)
    for face in obj.data.polygons:
        t = (face.index // sides) / rows
        face.material_index = 1 if 0.56 < t < 0.6 or 0.63 < t < 0.76 or 0.79 < t < 0.83 else 0
    return obj


POST_FACE = DEPTH + 0.105
board_mesh = surfboard((0, 0, 0), -90, 10)
stands = POST_FACE + 0.002 - min(v.co.x for v in board_mesh.data.vertices)
board_mesh.matrix_world = Matrix.Translation((stands, HALF + 0.02, 0.012))
collider(DEPTH, HALF - 0.25, stands + 0.04, HALF + 0.35)

# Fan ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
FAN = (3.75, 0.0, 3.62)
scanned("ceiling_fan", FAN, skip=["blades"], scale=1.0)
blades = scanned("ceiling_fan", FAN, only=["blades"], scale=1.0)
beam((*FAN[:2], FAN[2] - 0.02), (*FAN[:2], RIDGE - 0.05), 0.016, brass, 8)
fan = blades[0] if isinstance(blades, (list, tuple)) else blades
fan.name = fan.data.name = "fan_blades"

# Door ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
parts = [span(-0.041, -0.455, 0.004, -0.018, 0.455, 2.095, shutter, bevel=0.004)]
for side in (-1, 1):
    parts.append(span(-0.0185, side * 0.455, 0.004, 0.024, side * 0.355, 2.095, shutter, bevel=0.004))
for z0, z1 in ((0.004, 0.16), (1.0, 1.1), (1.985, 2.095)):
    parts.append(span(-0.0185, -0.3545, z0, 0.024, 0.3545, z1, shutter, bevel=0.004))
for k in range(34):
    z = 0.19 + k * 0.0535
    if not 0.975 < z < 1.125:
        parts.append(box((0.007, 0.708, 0.054), (0.001, 0, z), shutter, rot=(0, -40, 0), bevel=0.0015))
parts.append(cylinder(0.026, 0.012, (0.03, 0.405, 1.05), brass, rot=(0, 90, 0), segments=24))
parts.append(sphere(0.027, (0.062, 0.405, 1.05), brass, segments=20))
parts.append(cylinder(0.009, 0.04, (0.045, 0.405, 1.05), brass, rot=(0, 90, 0), segments=12))
door = join_leaf(parts, "door_210_inner", (0, -0.455, 0))

shore.bay()
if PREVIEW_ONLY:
    shore.show("evening" if "dusk" in sys.argv else "noon")
finish(
    "villa",
    [door, fan],
    root=Matrix.Translation((1.35, -6, 0)),
    groups=shore.LAYERS,
    detail=(
        ("reed", 0.5),
        ("shadowgap|palmleaf|palmstalk|ceramic_vase|potted_plant", 0.12),
        ("cotton|linen|boucle|tealcloth|coralcloth|jute|teak|side_table|ceramic$|fishermans_hat|wicker|bananas|carved_wooden|shutterblue|food_lime|lambis|Material", 2.6),
        ("palewood", 1.3),
        ("cane", 2.0),
    ),
    views=[((0.5, 0.0, 1.64), (9, -0.2, 1.3)), ((7.0, -1.2, 1.64), (0, 1.0, 1.1)), ((5.6, 1.6, 1.64), (2.6, -3.4, 0.7)), ((16.5, -2.0, 1.1), (6, 0.4, 1.5))],
)
