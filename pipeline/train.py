"""A sleeper on the night train. Doorway at the origin, the train heads toward +X, the lake at -Y, the wagon's hallway at +Y."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from corridor_door import join_leaf
from kit import *
from trimmings import moved, sheet

LENGTH, CABIN = 13.4, 4.3
LAKE, WALL, HILL = -1.28, 0.84, 1.72
THICK = 0.05
MIDDLE, HALF = (LAKE + HILL) / 2, (HILL - LAKE) / 2
SPRING, CROWN = 2.12, 2.66
SILL, HEAD = 0.80, 2.07
PANES = ((1.02, 3.26), (3.38, 3.98))
VIEWS = tuple((u - 0.56, u + 0.56) for u in (1.35, 3.25, 5.15, 7.05, 8.95, 10.85, 12.55))
SKY = (LAKE + 0.002, -0.2)
SLIDE = (1.18, 1.90)
ROOT_PLACE = Matrix.Translation((1.35, 2, 0))

reset()
rng = random.Random(6)
walnut = material("walnut", scan="trainwalnut", tile=0.9, mapping="grain", rough=0.3, coat=0.35, bump=0.5)
burr = material("rosewood", scan="trainburr", tile=0.8, mapping="grain", rough=0.28, coat=0.4, bump=0.4)
inlay = material("inlay", (0.62, 0.42, 0.2), 0.35, coat=0.3)
brass = material("brass", (0.72, 0.48, 0.2), 0.24, 1)
oldbrass = material("oldbrass", (0.42, 0.28, 0.12), 0.38, 1)
cream = material("creamlacquer", (0.74, 0.66, 0.5), 0.38, coat=0.15)
carpet = material("traincarpet", scan="traincarpet", tile=0.62, mapping="world")
velvet = material("greenvelvet", scan="greenvelvet", tile=0.6)
drapery = material("drapery", scan="greenvelvet", tile=0.6)
wool = material("trailblanket", scan="trailblanket", tile=1.0)
linen = material("berthlinen", scan="whitecotton", tile=0.35, bump=0.7)
marble = material("marble", scan="white_plaster_02", tile=0.7, rough=0.16, coat=0.4)
glass = material("glass_pane", (0.9, 0.95, 1.0), 0.02, alpha=0.1)
aisle_glass = material("glass_aisle", (0.9, 0.95, 1.0), 0.02, alpha=0.1)
etched = material("etchedglass", (0.62, 0.58, 0.46), 0.6, glow=(1.0, 0.62, 0.3), power=0.35)
shade = material("lampshade", (0.9, 0.66, 0.4), 0.8, glow=(1.0, 0.55, 0.22), power=3.2)
opal = material("lampopal", (0.95, 0.9, 0.8), 0.5, glow=(1.0, 0.68, 0.36), power=2.6)
rubber = material("rubber", (0.015, 0.016, 0.018), 0.7)
leather = material("tanleather", scan="brown_leather", tile=0.5)
WARM = (1, 0.7, 0.42)


def roof(v):
    t = min(abs((v - MIDDLE) / HALF), 1)
    return SPRING + (CROWN - SPRING) * (1 - t**2.5) ** (1 / 2.5)


def upright(v):
    """Local X along the wagon, Y up, thickness across it."""
    return Matrix.Translation((0, v, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def crosswise(u):
    """Local X toward +Y, Y up, thickness along the wagon."""
    return Matrix.Translation((u, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def opening(u0, u1, z0, z1, radius=0.07):
    return rounded(u1 - u0, z1 - z0, radius, 6, centre=((u0 + u1) / 2, (z0 + z1) / 2))


def rectangle(u0, u1, z0, z1):
    return [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]


# Shell
span(0, LAKE, -0.05, CABIN, WALL, 0, carpet, bevel=0), span(0, WALL, -0.05, LENGTH, HILL, 0, carpet, bevel=0)
collider(0, LAKE - 0.3, CABIN, LAKE), collider(0, HILL, LENGTH, HILL + 0.3), collider(CABIN, LAKE, CABIN + 0.2, WALL), collider(LENGTH - 0.02, WALL, LENGTH + 0.3, HILL)
collider(-0.1, LAKE, 0.05, -0.49), collider(-0.1, 0.49, 0.05, HILL)
collider(0, WALL, SLIDE[0], WALL + THICK), collider(SLIDE[1], WALL, LENGTH, WALL + THICK)

plate(rectangle(0, CABIN, 0, SPRING + 0.02), 0.06, upright(LAKE - 0.03), walnut, holes=[opening(a, b, SILL, HEAD) for a, b in PANES], bevel=0)
plate(rectangle(0, LENGTH, 0, SPRING + 0.02), 0.06, upright(HILL + 0.03), walnut, holes=[opening(a, b, SILL + 0.08, HEAD) for a, b in VIEWS], bevel=0)


def curve_between(v0, v1):
    """Places across the roof, close together where it bends down to the walls."""
    return [v0, *[v for v in (MIDDLE - HALF * math.cos(math.pi * k / 56) for k in range(57)) if v0 < v < v1], v1]


def skin(u0, u1, v0, v1, holes=()):
    """The curved ceiling, cut along the grid wherever there is a window in it."""
    us = sorted({u0, u1, *[e for a, b, _, _ in holes for e in (a, b)], *[u0 + (u1 - u0) * k / 12 for k in range(13)]})
    vs = sorted({v0, v1, *[e for _, _, a, b in holes for e in (a, b)], *curve_between(v0, v1)})
    vertices = [(u, v, roof(v)) for u in us for v in vs]
    faces, uvs = [], [(u, v) for u in us for v in vs]
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if not any(a < u < b and c < v < d for a, b, c, d in holes):
                k = i * len(vs) + j
                faces.append((k, k + 1, k + len(vs) + 1, k + len(vs)))
    return mesh_object("ceiling", vertices, faces, uvs, cream, 60)


SKYLIGHTS = [(a, b, *SKY) for a, b in PANES]
skin(0, CABIN, LAKE, WALL + 0.02, SKYLIGHTS), skin(0, LENGTH, WALL + 0.03, HILL)


def section(v0, v1):
    return [(v0, 0), (v1, 0), *[(v, roof(v) + 0.012) for v in reversed(curve_between(v0, v1))]]


plate(section(LAKE, WALL), 0.05, crosswise(0.0), walnut, holes=[rectangle(-0.49, 0.49, 0.002, 2.13)], bevel=0)
plate(section(LAKE, WALL), 0.05, crosswise(CABIN + 0.025), walnut, bevel=0)
plate(section(WALL, HILL), 0.05, crosswise(0.0), walnut, bevel=0)
plate(section(WALL, HILL), 0.05, crosswise(LENGTH + 0.025), walnut, bevel=0)
plate([(0, 0), (SLIDE[0], 0), (SLIDE[0], 2.02), (SLIDE[1], 2.02), (SLIDE[1], 0), (LENGTH, 0), (LENGTH, roof(WALL)), (0, roof(WALL))], THICK, upright(WALL + THICK / 2), walnut, bevel=0)


# Lining of the hotel's doorway
for side in (-1, 1):
    span(-0.03, side * 0.461, 0, 0.04, side * 0.5, 2.14, walnut, bevel=0.004), span(-0.002, side * 0.4995, 0, 0.03, side * 0.55, 2.16, walnut, bevel=0.006)
span(-0.03, -0.5, 2.101, 0.04, 0.5, 2.14, walnut, bevel=0.004), span(-0.002, -0.55, 2.1395, 0.03, 0.55, 2.19, walnut, bevel=0.006)

# Panelling
SKIRT = [(0, 0), (0.024, 0), (0.024, 0.1), (0.016, 0.125), (0.008, 0.135), (0, 0.14)]
RAIL = [(0, -0.03), (0.018, -0.026), (0.026, 0), (0.018, 0.02), (0, 0.026)]
CORNICE = [(0, -0.055), (0.012, -0.05), (0.02, -0.03), (0.036, -0.012), (0.045, 0.006), (0, 0.014)]


def panels(places, v, out, z0, z1):
    """Burr panels in slim frames, each with a line of pale inlay."""
    for a, b in places:
        middle, wide, tall = (a + b) / 2, b - a, z1 - z0
        z = (z0 + z1) / 2
        plate(rounded(wide, tall, 0.02, 3, (middle, z)), 0.014, upright(v + out * 0.004), burr, bevel=0.003)
        plate(rounded(wide - 0.05, tall - 0.05, 0.015, 3, (middle, z)), 0.003, upright(v + out * 0.0115), inlay, holes=[rounded(wide - 0.06, tall - 0.06, 0.012, 3, (middle, z))], bevel=0)


def cross_panels(places, u, out, z0, z1):
    for a, b in places:
        middle, wide, tall, z = (a + b) / 2, b - a, z1 - z0, (z0 + z1) / 2
        plate(rounded(wide, tall, 0.02, 3, (middle, z)), 0.014, crosswise(u + out * 0.004), burr, bevel=0.003)
        plate(rounded(wide - 0.05, tall - 0.05, 0.015, 3, (middle, z)), 0.003, crosswise(u + out * 0.0115), inlay, holes=[rounded(wide - 0.06, tall - 0.06, 0.012, 3, (middle, z))], bevel=0)


def shared_out(a, b, count, gap=0.05):
    step = (b - a) / count
    return [(a + step * k + gap / 2, a + step * (k + 1) - gap / 2) for k in range(count)]


moulding(SKIRT, (0, LAKE, 0), (CABIN, LAKE, 0), walnut), moulding(SKIRT, (LENGTH, HILL, 0), (0, HILL, 0), walnut)
moulding(SKIRT, (CABIN, LAKE, 0), (CABIN, WALL, 0), walnut)
moulding(SKIRT, (SLIDE[0] - 0.05, WALL, 0), (0, WALL, 0), walnut), moulding(SKIRT, (CABIN, WALL, 0), (SLIDE[1] + 0.05, WALL, 0), walnut)
moulding(SKIRT, (0, WALL + THICK, 0), (SLIDE[0] - 0.05, WALL + THICK, 0), walnut), moulding(SKIRT, (SLIDE[1] + 0.05, WALL + THICK, 0), (LENGTH, WALL + THICK, 0), walnut)
moulding(CORNICE, (0, LAKE, SPRING - 0.005), (CABIN, LAKE, SPRING - 0.005), burr), moulding(CORNICE, (LENGTH, HILL, SPRING - 0.005), (0, HILL, SPRING - 0.005), burr)
moulding(CORNICE, (CABIN, WALL, 2.4), (0, WALL, 2.4), burr), moulding(CORNICE, (0, WALL + THICK, 2.4), (LENGTH, WALL + THICK, 2.4), burr)

panels(shared_out(1.0, 4.0, 5), LAKE, 1, 0.18, 0.7)
panels([(0.08, 0.92)], LAKE, 1, 1.0, 1.9)
panels([(0.06, SLIDE[0] - 0.09)], WALL, -1, 0.18, 0.78), panels([(0.06, SLIDE[0] - 0.09)], WALL, -1, 0.86, 1.98)
panels(shared_out(SLIDE[1] + 0.09, 4.26, 3), WALL, -1, 0.18, 0.78), panels(shared_out(SLIDE[1] + 0.09, 4.26, 3), WALL, -1, 0.86, 1.98)
panels([(0.06, 1.1), *shared_out(1.98, 4.6, 3)], WALL + THICK, 1, 0.18, 0.78), panels([(0.06, 1.1), *shared_out(1.98, 4.6, 3)], WALL + THICK, 1, 0.86, 1.98)
panels([(a + 0.02, b - 0.02) for a, b in VIEWS], HILL, -1, 0.18, 0.76)
cross_panels(shared_out(LAKE + 0.03, WALL - 0.03, 3), CABIN, -1, 0.86, 1.92)
cross_panels([(LAKE + 0.06, -0.56)], 0.025, 1, 1.0, 1.96), cross_panels([(0.55, WALL - 0.04)], 0.025, 1, 0.18, 0.78), cross_panels([(0.55, WALL - 0.04)], 0.025, 1, 0.86, 1.98)


# Windows
def window(a, b, z0, z1, v, out, pane=glass):
    """Brass frame, rubber seal and a pane, on a wall at `v` whose room lies toward `out`."""
    centre, wide, tall = ((a + b) / 2, (z0 + z1) / 2), b - a, z1 - z0
    plate(rounded(wide + 0.07, tall + 0.07, 0.1, 8, centre), 0.022, upright(v + out * 0.009), brass, holes=[rounded(wide - 0.012, tall - 0.012, 0.066, 8, centre)], bevel=0.006)
    plate(rounded(wide + 0.004, tall + 0.004, 0.07, 8, centre), 0.02, upright(v - out * 0.03), rubber, holes=[rounded(wide - 0.036, tall - 0.036, 0.056, 8, centre)], bevel=0)
    quad([(a, v - out * 0.03, z0), (b, v - out * 0.03, z0), (b, v - out * 0.03, z1), (a, v - out * 0.03, z1)], pane)
    ring = rounded(wide + 0.035, tall + 0.035, 0.085, 2, centre)
    studs([(x, v + out * 0.021, z) for x, z in ring[1::3]], (0, out, 0), 0.006, oldbrass)


for a, b in PANES:
    window(a, b, SILL, HEAD, LAKE, 1)
for a, b in VIEWS:
    window(a, b, SILL + 0.08, HEAD, HILL, -1, aisle_glass)
for a, b, v0, v1 in SKYLIGHTS:
    arc = curve_between(v0, v1)
    for u in (a, b):
        tube([(u, v, roof(v) - 0.004) for v in arc], 0.019, brass, smooth_path=False)
    for v in (v0, v1):
        tube([(a, v, roof(v) - 0.004), (b, v, roof(v) - 0.004)], 0.019, brass, smooth_path=False)
    vertices = [(u, v, roof(v) + 0.03) for v in arc for u in (a, b)]
    mesh_object("skylight", vertices, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(arc) - 1)], [(x, y) for x, y, _ in vertices], glass)
for u in (2.14,):
    tube([(u, v, roof(v) - 0.002) for v in curve_between(*SKY)], 0.013, brass, smooth_path=False)
span(0.98, LAKE - 0.01, SILL - 0.075, 4.02, LAKE + 0.085, SILL - 0.045, walnut, bevel=0.01, segments=3)

# Curtains on a brass rail, gathered to either side
RAIL_Z = HEAD + 0.028
tube([(0.86, LAKE + 0.1, RAIL_Z), (4.14, LAKE + 0.1, RAIL_Z)], 0.011, brass, smooth_path=False)
for u in (0.86, 4.14):
    sphere(0.019, (u, LAKE + 0.1, RAIL_Z), brass, segments=20)
for u in (0.98, 3.32, 4.06):
    cylinder(0.008, 0.1, (u, LAKE + 0.05, RAIL_Z), brass, rot=(90, 0, 0), segments=16)


def gathered(u0, u1, tie, seed, tall=1.45):
    """A drape hanging in folds, drawn in at the middle by a cord."""
    centre, wide = (u0 + u1) / 2, u1 - u0

    def point(s, t):
        z = RAIL_Z - 0.012 - tall * t
        pinch = math.exp(-(((z - tie) / 0.2) ** 2))
        reach = wide * (1 - 0.52 * pinch)
        fold = 0.028 * (1 - 0.35 * pinch) * math.sin(s * math.tau * 5 + 0.6 * math.sin(t * 4 + seed)) + 0.006 * math.sin(s * 37 + t * 5)
        return Vector((centre + (s - 0.5) * reach, LAKE + 0.1 + fold, z))

    sheet(point, 90, 44, (wide * 2.4, tall), drapery, 0.006, "drape")
    torus(1.0, 0.1, (centre, LAKE + 0.1, tie), brass, segments=44, sides=8, name="tieback").scale = (wide * 0.25, 0.05, 0.12)


gathered(0.9, 1.13, 1.12, 1), gathered(3.93, 4.12, 1.2, 3)

# Berth across the far end
BED = (3.42, CABIN)
span(BED[0], LAKE + 0.01, 0, BED[0] + 0.035, WALL - 0.01, 0.46, walnut, bevel=0.008)
for a, b in shared_out(LAKE + 0.03, WALL - 0.03, 3):
    plate(rounded(b - a - 0.02, 0.28, 0.02, 3, ((a + b) / 2, 0.25)), 0.012, crosswise(BED[0] - 0.003), burr, bevel=0.003)
    cylinder(0.012, 0.03, (BED[0] - 0.02, (a + b) / 2, 0.36), brass, rot=(0, 90, 0), segments=20)
collider(BED[0], LAKE, CABIN, WALL)
cushion((0.86, 2.06, 0.22), (3.865, -0.22, 0.52), linen, puff=0.16, wrinkle=0.004, seed=2)


def covers(mat, start, end, lift, over, seed, thick):
    """Bedclothes lying over the mattress and tucked down its open side."""
    def point(s, t):
        v = start + (end - start) * t
        run = s * (0.82 + over)
        dip = 0.008 * noise.noise(Vector((s * 5, t * 6, seed))) + 0.004 * noise.noise(Vector((s * 13, t * 17, seed)))
        body = 0.05 * math.exp(-(((s - 0.42) / 0.26) ** 2)) * math.sin(math.pi * min(max(t * 1.02, 0), 1)) ** 0.6
        if run < 0.79:
            return Vector((CABIN - 0.03 - run, v, 0.625 + lift + dip + body))
        angle = min((run - 0.79) / 0.05, math.pi / 2)
        drop = max(run - 0.79 - 0.05 * math.pi / 2, 0)
        return Vector((CABIN - 0.82 - lift * 0.8 - 0.05 * math.sin(angle) - 0.006 * math.sin(v * 21 + seed) * min(drop * 8, 1), v, 0.625 + lift + dip * (1 - angle / 1.6) - 0.05 * (1 - math.cos(angle)) - drop))
    return sheet(point, 70, 80, (0.82 + over, abs(end - start)), mat, thick, "covers")


covers(linen, 0.0, 0.34, 0.004, 0.13, 5, 0.006)
covers(wool, -1.21, 0.12, 0.02, 0.21, 5, 0.012)
covers(linen, 0.04, 0.27, 0.04, 0.17, 5, 0.006)
cushion((0.76, 0.5, 0.23), (3.86, 0.52, 0.725), linen, puff=0.92, wrinkle=0.02, seed=11, rot=(9, 0, -4))

# Luggage rack over the berth
for u in [3.52 + 0.09 * k for k in range(7)]:
    tube([(u, LAKE + 0.36, 1.995), (u, WALL - 0.02, 1.995)], 0.007, brass, smooth_path=False)
for v in (-0.55, 0.18, 0.76):
    pipe([(4.28, v, 1.9), (4.0, v, 1.955), (3.44, v, 1.985), (3.44, v, 2.06)], 0.009, brass, bend=0.05)
tube([(3.44, LAKE + 0.36, 2.06), (3.44, WALL - 0.02, 2.06)], 0.01, brass, smooth_path=False)
FLAT = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
for case, middle, v, turn in (("_01_", 0.458, 0.46, 3), ("_02_", -0.457, -0.16, -5)):
    at = Matrix.Translation((3.79, v, 2.002)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(0.76, 4)
    moved(scanned("vintage_suitcase", (0, 0, 0), only=[case]), at @ FLAT @ Matrix.Translation((-middle, 0.11, -0.28)))

# Lamps


def tulip(at, facing, size=1.0):
    """A brass arm holding a small glowing shade."""
    at, facing = Vector(at), Vector(facing).normalized()
    base = facing.to_track_quat("Z", "Y").to_euler()
    lathe([(0, 0), (0.036, 0), (0.036, 0.006), (0.024, 0.014), (0.01, 0.018)], at, brass, rot=[math.degrees(a) for a in base], segments=32)
    end = at + facing * 0.1 * size + Vector((0, 0, 0.03))
    tube([at + facing * 0.012, at + facing * 0.06 * size + Vector((0, 0, -0.03)), at + facing * 0.098 * size + Vector((0, 0, -0.012)), end], 0.0055, brass, resolution=4)
    lathe([(0, 0), (0.017, 0.002), (0.02, 0.014), (0.012, 0.02)], end, brass, segments=28)
    lathe([(0.018, 0.016), (0.031, 0.034), (0.036, 0.062), (0.041, 0.094), (0.048, 0.112), (0.0465, 0.112), (0.0385, 0.092), (0.034, 0.062), (0.029, 0.036), (0.016, 0.018)], end, opal, segments=40)
    return end + Vector((0, 0, 0.07))


def lit(spot, energy, size=0.045):
    light("POINT", spot, energy, WARM, size)


lit(tulip((4.285, 0.42, 1.32), (-1, 0, 0)) + Vector((-0.06, 0, 0.05)), 5.5)
lit(tulip((2.0, WALL - 0.004, 1.62), (0, -1, 0)) + Vector((0, -0.07, 0.05)), 5.5)
for u in (0.62, 4.62, 7.0, 9.4, 11.8):
    lit(tulip((u, WALL + THICK + 0.004, 1.64), (0, 1, 0)) + Vector((0, 0.07, 0.06)), 4.6)
lathe([(0, 0), (0.12, 0), (0.125, -0.012), (0.115, -0.024)], (2.2, 0.2, roof(0.2) - 0.002), brass, segments=56)
lathe([(0.113, -0.02), (0.108, -0.045), (0.08, -0.072), (0.035, -0.088), (0, -0.092)], (2.2, 0.2, roof(0.2)), opal, segments=56)
lathe([(0, -0.104), (0.007, -0.102), (0.009, -0.094), (0, -0.088)], (2.2, 0.2, roof(0.2)), brass, segments=20)
lit((2.2, 0.2, roof(0.2) - 0.16), 5, 0.08)

# Two chairs and a table under the window


def armchair(u, v, turn):
    """A small tub chair, buttoned inside and piped in brass nails."""
    before = set(bpy.data.objects)
    span(-0.29, -0.27, 0.13, 0.29, 0.3, 0.3, velvet, bevel=0.03, segments=4)
    cushion((0.47, 0.5, 0.15), (0, 0.05, 0.37), velvet, puff=0.4, wrinkle=0.006, seed=round(u * 10))
    path = [(-0.29, 0.29), (-0.3, 0.05), (-0.28, -0.14), (-0.19, -0.27), (0, -0.31), (0.19, -0.27), (0.28, -0.14), (0.3, 0.05), (0.29, 0.29)]

    def shell(inner):
        def point(s, t):
            x = s * (len(path) - 1)
            k = min(int(x), len(path) - 2)
            f = x - k
            p0, p1, p2, p3 = (Vector(path[min(max(k + d, 0), len(path) - 1)]) for d in (-1, 0, 1, 2))
            q = 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f**3)
            tall = 0.6 + 0.26 * math.sin(math.pi * s) ** 1.6
            n = Vector((-q.x, 0.05 - q.y)).normalized()
            tuft = 0.012 * (abs(math.sin(s * math.pi * 9)) ** 0.5) * math.sin(math.pi * min(max((t - 0.1) / 0.9, 0), 1)) ** 0.5 if inner else 0
            roll = 0.075 * (inner - 0.5) if t < 0.92 else 0.075 * (inner - 0.5) * math.sqrt(max(1 - ((t - 0.92) / 0.08) ** 2, 0))
            return Vector((q.x + n.x * (roll + tuft), q.y + n.y * (roll + tuft), 0.14 + (tall - 0.14) * t))
        return point

    for inner in (0, 1):
        sheet(shell(inner), 96, 22, (1.5, 0.6), velvet, 0.004, "tub")
    for x in (-0.292, 0.292):
        span(x - 0.036, 0.28, 0.14, x + 0.036, 0.3, 0.585, velvet, bevel=0.01, segments=3)
        studs([(x, 0.302, z) for z in [0.17 + 0.03 * k for k in range(14)]], (0, 1, 0), 0.006, oldbrass)
    for x, y in ((-0.23, -0.2), (0.23, -0.2), (-0.24, 0.24), (0.24, 0.24)):
        lathe([(0, 0), (0.014, 0), (0.017, 0.03), (0.026, 0.13), (0, 0.13)], (x, y, 0), walnut, segments=20)
        cylinder(0.0165, 0.02, (x, y, 0.012), brass, segments=20)
    moved([o for o in bpy.data.objects if o not in before], Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    collider(u - 0.28, v - 0.28, u + 0.28, v + 0.26)


armchair(1.42, -0.86, -74), armchair(2.92, -0.86, 74)
TOP = 0.70
plate(rounded(0.52, 0.56, 0.09, 8, (2.16, -0.98)), 0.024, Matrix.Translation((0, 0, TOP - 0.012)), burr, bevel=0.006)
plate(rounded(0.525, 0.565, 0.092, 8, (2.16, -0.98)), 0.01, Matrix.Translation((0, 0, TOP - 0.012)), brass, bevel=0.004)
lathe([(0, 0), (0.15, 0), (0.155, 0.012), (0.13, 0.026), (0.04, 0.04), (0.024, 0.07), (0.022, 0.3), (0.03, 0.34), (0.022, 0.38), (0.024, 0.62), (0.07, 0.672), (0, 0.672)], (2.16, -0.98, 0), oldbrass, segments=48)
collider(1.98, LAKE, 2.34, -0.74)

LAMP = Vector((2.16, -1.12, TOP))
lathe([(0, 0), (0.052, 0), (0.054, 0.008), (0.03, 0.02), (0.012, 0.034), (0.009, 0.09), (0.016, 0.105), (0.008, 0.12), (0.007, 0.2), (0, 0.2)], LAMP, brass, segments=44)
folds = []
for k in range(121):
    a = k / 120 * math.tau
    ripple = 1 + 0.022 * (k % 2)
    folds.append((a, ripple))
vertices, faces = [], []
for a, ripple in folds:
    vertices += [(math.cos(a) * 0.082 * ripple, math.sin(a) * 0.082 * ripple, 0.155), (math.cos(a) * 0.046 * ripple, math.sin(a) * 0.046 * ripple, 0.255)]
faces = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(120)]
mesh_object("shade", [tuple(LAMP + Vector(p)) for p in vertices], faces, [(k, 0) for k in range(len(vertices))], shade, 20)
for r, z in ((0.0835, 0.155), (0.0475, 0.255)):
    torus(r, 0.002, LAMP + Vector((0, 0, z)), brass, segments=60, sides=8)
lit(LAMP + Vector((0, 0, 0.2)), 4.2, 0.03)

# Tea in a filigree holder, on its saucer
CUP = Vector((2.27, -0.86, TOP))
china = material("trainchina", (0.86, 0.83, 0.76), 0.18, coat=0.4)
lathe([(0, 0.004), (0.03, 0.002), (0.036, 0), (0.06, 0.01), (0.071, 0.016), (0.07, 0.018), (0.056, 0.013), (0.03, 0.007), (0, 0.007)], CUP, china, segments=56)
lathe([(0, 0.008), (0.024, 0.008), (0.027, 0.014), (0.037, 0.03), (0.0425, 0.06), (0.0435, 0.066), (0.0418, 0.066), (0.0405, 0.058), (0.035, 0.03), (0.022, 0.016), (0, 0.014)], CUP, china, segments=56)
cylinder(0.0398, 0.001, CUP + Vector((0, 0, 0.055)), material("tea", (0.10, 0.028, 0.006), 0.08), segments=44, bevel=0)
tube([CUP + Vector(p) for p in ((0.041, 0, 0.057), (0.06, 0, 0.056), (0.062, 0, 0.038), (0.047, 0, 0.026), (0.034, 0, 0.028))], 0.0034, china, resolution=4)
torus(0.0428, 0.0009, CUP + Vector((0, 0, 0.0655)), brass, segments=56, sides=6)
scanned("vintage_binocular", (2.03, -0.80, TOP), rot=(0, 0, 28), scale=0.9)

# Washstand in the corner by the door
WASH = (0.05, 0.66)
span(WASH[0], LAKE + 0.01, 0.0, WASH[1], LAKE + 0.46, 0.8, walnut, bevel=0.006)
for a, b in shared_out(WASH[0] + 0.02, WASH[1] - 0.02, 2, 0.03):
    plate(rounded(b - a, 0.6, 0.02, 3, ((a + b) / 2, 0.42)), 0.014, upright(LAKE + 0.463), burr, bevel=0.003)
    plate(rounded(b - a - 0.05, 0.55, 0.015, 3, ((a + b) / 2, 0.42)), 0.003, upright(LAKE + 0.471), inlay, holes=[rounded(b - a - 0.06, 0.54, 0.012, 3, ((a + b) / 2, 0.42))], bevel=0)
for u in (0.33, 0.38):
    sphere(0.011, (u, LAKE + 0.485, 0.45), brass, segments=20)
basin = (0.355, LAKE + 0.25)
plate(rounded(0.64, 0.49, 0.02, 4, (0.355, LAKE + 0.25)), 0.03, Matrix.Translation((0, 0, 0.815)), marble, holes=[circle(0.15, 48, basin)], bevel=0.005)
lathe([(0.156, 0.002), (0.15, 0.004), (0.146, -0.02), (0.12, -0.075), (0.06, -0.105), (0.018, -0.11), (0, -0.11)], (*basin, 0.83), china, segments=56)
cylinder(0.017, 0.004, (*basin, 0.722), brass, segments=24)
pipe([(0.355, LAKE + 0.055, 0.83), (0.355, LAKE + 0.055, 0.98), (0.355, LAKE + 0.17, 0.98), (0.355, LAKE + 0.17, 0.94)], 0.0095, brass, bend=0.045)
for u in (0.265, 0.445):
    lathe([(0, 0), (0.019, 0), (0.019, 0.006), (0.009, 0.014), (0.009, 0.04), (0, 0.04)], (u, LAKE + 0.055, 0.83), brass, segments=24)
    for turn in (20, 110):
        box((0.052, 0.008, 0.008), (u, LAKE + 0.055, 0.876), brass, rot=(0, 0, turn), bevel=0.003)
mirror = material("silvering", (0.92, 0.93, 0.93), 0.03, 1)
plate(rounded(0.46, 0.68, 0.22, 14, (0.42, 1.46)), 0.008, upright(LAKE + 0.017), mirror, bevel=0.002)
plate(rounded(0.5, 0.72, 0.24, 14, (0.42, 1.46)), 0.022, upright(LAKE + 0.018), brass, holes=[rounded(0.452, 0.672, 0.216, 14, (0.42, 1.46))], bevel=0.007)
cylinder(0.006, 0.34, (0.06, LAKE + 0.24, 0.98), brass, rot=(90, 0, 0), segments=16)
towel = sheet(lambda s, t: Vector((0.066 + 0.011 * math.cos(min(t * 7, math.pi)) * -1 + 0.004 * math.sin(s * 14), LAKE + 0.13 + 0.22 * s, 0.988 - abs(t - 0.45) * 0.68)), 30, 40, (0.22, 0.62), linen, 0.006, "towel")
collider(WASH[0], LAKE, WASH[1], LAKE + 0.47)

# On the partition
paint_poster, paper_route = material("trainposter", image="trainposter", rough=0.75), material("trainroute", image="trainroute", rough=0.75)
wide, tall = 0.46, 0.46 * 1490 / 1090
picture((2.62, WALL - 0.026, 1.45), wide, tall, (0, -1, 0), paint_poster)
plate(rounded(wide + 0.05, tall + 0.05, 0.008, 2, (2.62, 1.45)), 0.026, upright(WALL - 0.013), oldbrass, holes=[rounded(wide - 0.004, tall - 0.004, 0.003, 2, (2.62, 1.45))], bevel=0.005)
picture((3.4, WALL + THICK + 0.022, 1.5), 0.94, 0.94 * 460 / 1500, (0, 1, 0), paper_route)
plate(rounded(0.98, 0.33, 0.008, 2, (3.4, 1.5)), 0.022, upright(WALL + THICK + 0.012), oldbrass, holes=[rounded(0.936, 0.284, 0.003, 2, (3.4, 1.5))], bevel=0.005)
for u in (0.2, 0.42, 0.64):
    lathe([(0, 0), (0.02, 0), (0.02, 0.005), (0.007, 0.01), (0.006, 0.05), (0.013, 0.06), (0, 0.064)], (u, WALL, 1.72), brass, rot=(90, 0, 0), segments=24)
scanned("fishermans_hat", (0.42, WALL - 0.09, 1.72), rot=(78, 0, 0), scale=0.9)

# The way out to the hallway
box((0.05, THICK + 0.05, 0.05), (SLIDE[0] - 0.022, WALL + THICK / 2, 1.01), walnut, bevel=0.006).scale = (1, 1, 40.4)
box((0.05, THICK + 0.05, 0.05), (SLIDE[1] + 0.022, WALL + THICK / 2, 1.01), walnut, bevel=0.006).scale = (1, 1, 40.4)
span(SLIDE[0] - 0.05, WALL - 0.025, 2.0, SLIDE[1] + 0.05, WALL + THICK + 0.025, 2.06, walnut, bevel=0.006)
span(SLIDE[0], WALL, -0.001, SLIDE[1], WALL + THICK, 0.006, brass, bevel=0.002)

# Hallway: a handrail under the windows, and the other sleepers' doors
tube([(0.12, HILL - 0.065, 0.845), (LENGTH - 0.12, HILL - 0.065, 0.845)], 0.015, brass, smooth_path=False)
for k in range(9):
    u = 0.25 + k * (LENGTH - 0.5) / 8
    tube([(u, HILL - 0.004, 0.825), (u, HILL - 0.04, 0.825), (u, HILL - 0.065, 0.845)], 0.008, brass, resolution=3)
    cylinder(0.02, 0.006, (u, HILL - 0.004, 0.825), brass, rot=(90, 0, 0), segments=24)


def sleeper_door(u, number):
    """A shut sliding door with a lit pane of etched glass."""
    v, face = WALL + THICK, upright(WALL + THICK + 0.009)
    a, b = u - 0.36, u + 0.36
    for x in (a - 0.025, b + 0.025):
        span(x - 0.025, v - 0.004, 0, x + 0.025, v + 0.034, 2.06, walnut, bevel=0.006)
    span(a - 0.05, v - 0.004, 2.0, b + 0.05, v + 0.034, 2.06, walnut, bevel=0.006)
    plate(rectangle(a, b, 0.01, 2.0), 0.018, face, burr, holes=[rounded(0.44, 0.78, 0.06, 6, (u, 1.42))], bevel=0.003)
    plate(rounded(0.46, 0.8, 0.07, 6, (u, 1.42)), 0.02, upright(v + 0.014), brass, holes=[rounded(0.425, 0.765, 0.055, 6, (u, 1.42))], bevel=0.004)
    quad([(a, v + 0.006, 1.0), (b, v + 0.006, 1.0), (b, v + 0.006, 1.84), (a, v + 0.006, 1.84)], etched)
    for size in (0.0, 0.05):
        plate(rounded(0.36 - size, 0.7 - size, 0.05, 5, (u, 1.42)), 0.002, upright(v + 0.0075), inlay, holes=[rounded(0.352 - size, 0.692 - size, 0.046, 5, (u, 1.42))], bevel=0)
    plate(rounded(0.52, 0.62, 0.02, 3, (u, 0.5)), 0.008, upright(v + 0.02), walnut, bevel=0.003)
    plate(rounded(0.026, 0.16, 0.013, 5, (b - 0.055, 1.02)), 0.012, upright(v + 0.022), brass, bevel=0.003)
    lathe([(0, 0), (0.034, 0), (0.034, 0.004), (0.03, 0.007), (0, 0.007)], (u, v + 0.034, 2.17), brass, rot=(-90, 0, 0), segments=36)
    curve = bpy.data.curves.new("number", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y, curve.extrude = number, 0.05, "CENTER", "CENTER", 0.001
    curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Georgia.ttf", check_existing=True)
    from kit import _curve_to_object
    _curve_to_object(curve, Matrix.Translation((u, v + 0.0425, 2.17)) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), rubber, "number", None)


for index, u in enumerate((5.6, 8.2, 10.6, 12.7)):
    sleeper_door(u, str(index + 2))
between = [(4.68, 5.14), (6.06, 6.9), (6.96, 7.74), (8.66, 9.36), (9.42, 10.14), (11.06, 11.6), (11.66, 12.24)]
panels(between, WALL + THICK, 1, 0.18, 0.78), panels(between, WALL + THICK, 1, 0.86, 1.98)
lathe([(0, 0), (0.034, 0), (0.034, 0.004), (0.03, 0.007), (0, 0.007)], (1.54, WALL + THICK + 0.026, 2.17), brass, rot=(-90, 0, 0), segments=36)

middle = (WALL + THICK + HILL) / 2
plate(rounded(0.7, 1.98, 0.03, 4, (middle, 1.0)), 0.03, crosswise(LENGTH - 0.014), burr, holes=[rounded(0.36, 0.78, 0.18, 14, (middle, 1.4))], bevel=0.005)
plate(rounded(0.4, 0.82, 0.2, 14, (middle, 1.4)), 0.02, crosswise(LENGTH - 0.034), brass, holes=[rounded(0.35, 0.77, 0.175, 14, (middle, 1.4))], bevel=0.005)
quad([(LENGTH - 0.02, middle + 0.2, 0.98), (LENGTH - 0.02, middle - 0.2, 0.98), (LENGTH - 0.02, middle - 0.2, 1.82), (LENGTH - 0.02, middle + 0.2, 1.82)], etched)
pipe([(LENGTH - 0.03, WALL + 0.17, 0.95), (LENGTH - 0.075, WALL + 0.17, 0.95), (LENGTH - 0.075, WALL + 0.17, 1.13), (LENGTH - 0.03, WALL + 0.17, 1.13)], 0.009, brass, bend=0.03)
for u in (2.4, 5.6, 8.8, 12.0):
    lathe([(0, 0), (0.085, 0), (0.09, -0.01), (0.08, -0.018)], (u, middle, roof(middle) - 0.001), brass, segments=44)
    lathe([(0.078, -0.014), (0.07, -0.04), (0.04, -0.058), (0, -0.064)], (u, middle, roof(middle)), opal, segments=44)
    lit((u, middle, roof(middle) - 0.13), 3.2, 0.06)

# The hotel's door, dressed to match
parts = [span(-0.041, -0.455, 0.004, 0.0, 0.455, 2.095, walnut, bevel=0.004)]
for z, tall in ((0.5, 0.72), (1.47, 1.02)):
    parts.append(plate(rounded(0.72, tall, 0.03, 4, (0, z)), 0.014, crosswise(0.004), burr, bevel=0.004))
    parts.append(plate(rounded(0.67, tall - 0.05, 0.022, 4, (0, z)), 0.003, crosswise(0.0115), inlay, holes=[rounded(0.655, tall - 0.065, 0.018, 4, (0, z))], bevel=0))
parts.append(plate(rounded(0.05, 0.22, 0.02, 5, (0.385, 1.02)), 0.006, crosswise(0.003), brass, bevel=0.002))
parts.append(cylinder(0.01, 0.05, (0.028, 0.385, 1.05), brass, rot=(0, 90, 0), segments=20))
parts.append(tube([(0.05, 0.385, 1.05), (0.055, 0.34, 1.052), (0.052, 0.27, 1.046)], 0.0085, brass, resolution=4))
door = join_leaf(parts, "door_206_inner", (0, -0.455, 0))



def cabin_door():
    """The sleeper's own door, drawn across. It slides into the wall, so nothing on it may stand proud of the wall's faces."""
    a, b, v = SLIDE[0] - 0.008, SLIDE[1] + 0.012, WALL + THICK / 2
    u = (a + b) / 2
    pieces = [plate(rectangle(a, b, 0.012, 2.006), 0.03, upright(v), burr, holes=[rounded(0.40, 0.78, 0.06, 6, (u, 1.42))], bevel=0.003)]
    pieces.append(plate(rounded(0.41, 0.79, 0.062, 6, (u, 1.42)), 0.008, upright(v), etched, bevel=0))
    pieces.append(plate(rounded(0.43, 0.81, 0.07, 6, (u, 1.42)), 0.038, upright(v), brass, holes=[rounded(0.392, 0.772, 0.055, 6, (u, 1.42))], bevel=0.003))
    for side in (-1, 1):
        for size in (0.0, 0.05):
            pieces.append(plate(rounded(0.33 - size, 0.7 - size, 0.05, 5, (u, 1.42)), 0.002, upright(v + side * 0.0045), inlay, holes=[rounded(0.322 - size, 0.692 - size, 0.046, 5, (u, 1.42))], bevel=0))
        pieces.append(plate(rounded(0.50, 0.62, 0.02, 3, (u, 0.5)), 0.007, upright(v + side * 0.0165), walnut, bevel=0.0025))
        pieces.append(plate(rounded(0.026, 0.16, 0.013, 5, (a + 0.042, 1.02)), 0.007, upright(v + side * 0.0165), brass, bevel=0.0025))
    leaf = join_leaf(pieces, "door_sleeper", (u, v, 0))
    leaf.visible_diffuse = leaf.visible_shadow = leaf.visible_glossy = False
    return leaf


sliding = cabin_door()

# Aurora and moonlight coming in
light("AREA", (2.3, LAKE - 1.5, 2.1), 95, (0.22, 1.0, 0.62), 4.4, group="window", rot=(72, 0, 0), size_y=2.6)
light("AREA", (2.3, LAKE - 0.1, 4.0), 60, (0.25, 0.95, 0.75), 4.2, group="window", rot=(12, 0, 0), size_y=1.6)
light("AREA", (6.7, HILL + 1.5, 2.6), 130, (0.4, 0.75, 1.0), 13.5, group="window", rot=(-66, 0, 0), size_y=2.6)

finish(
    "train",
    [door, sliding],
    root=ROOT_PLACE,
    groups=("lamps", "window"),
    detail=(
        ("trainchina|tea|tanleather|vintage|fisher|trainposter|trainroute|lamp|silvering", 1.7),
        ("greenvelvet|trailblanket|berthlinen|drapery|rosewood|marble", 1.4),
        ("rubber|inlay", 0.6),
    ),
    views=[((0.35, 0.1, 1.62), (4.2, -0.5, 1.1)), ((3.2, 0.5, 1.62), (0.6, -1.0, 1.0)), ((1.5, 0.6, 1.62), (4.0, -0.3, 0.9)), ((0.5, 1.3, 1.62), (9, 1.25, 1.4)), ((1.7, -0.9, 1.5), (1.55, 0.84, 1.1)), ((2.3, 1.4, 1.5), (1.4, 0.84, 1.2))],
)
