"""What stands on the sand in front of the villa: garden wall, loungers, hammock, canoe, torches, rocks and shells."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import shore
from bake import PREVIEW_ONLY, finish
from coconut import dry_husk, hairy_shell
from kit import *
from kit import _link
from shore import facing, on_sand, sheet

reset()
rng = random.Random(17)
coralwall = material("coralwall", scan="coralwall", tile=2.4, mapping="world", bump=1.6)
drift = material("deckgrey", scan="silverdeck", tile=1.8, mapping="grain", bump=1.2)
teak = material("teak", scan="honeywood", tile=1.4, mapping="grain", bump=0.9)
cotton = material("cotton", scan="whitecotton", tile=0.35, bump=0.8)
teal = material("tealcloth", (0.02, 0.17, 0.19), 0.85)
coral = material("coralcloth", (0.62, 0.17, 0.09), 0.85)
rope = material("rope", scan="hessian_230", tile=0.12)
net = material("hammockcloth", scan="linen", tile=0.35, bump=1.4)
straw = material("straw", (0.44, 0.34, 0.18), 0.9)
reed = material("reed", scan="reed", tile=1.6, bump=1.4)
bamboo = material("bamboopole", scan="bamboo_veneer", tile=0.5, mapping="grain")
paint = material("canoepaint", (0.03, 0.24, 0.28), 0.45)
cream = material("canoetrim", (0.72, 0.66, 0.52), 0.5)
iron = material("blackiron", (0.02, 0.02, 0.022), 0.5, 0.7)
pane = material("lantern_pane", (0.9, 0.7, 0.45), 0.5, glow=(1.0, 0.52, 0.2), power=5)
FIRE = (1, 0.5, 0.18)

# Garden wall --------------------------------------------------------------------------------------
for side in (-1, 1):
    def face(u, v, front=True):
        across = side * (4.1 + 24 * u)
        top = 2.75 + 0.05 * noise.noise(Vector((across * 1.3, 0, 2)))
        z = -1.0 + (top + 1.0) * min(1, v / 0.92)
        out = 0.62 - 0.4 * max(0, (v - 0.92) / 0.08) + 0.035 * noise.noise(Vector((across * 1.6, z * 1.6, 5))) + 0.012 * noise.noise(Vector((across * 6, z * 6, 5)))
        return Vector((out, across, z))

    wall = facing(sheet(220, 40, face, coralwall, "garden_wall"), lambda _: Vector((1, 0, 0)))
    del wall["keep_uv"]
    wall.data.uv_layers.remove(wall.data.uv_layers[0])
    span(0.12, side * 4.1, -1, 0.45, side * 28.1, 2.6, coralwall, bevel=0)["proxy"] = True
collider(-0.2, 4.0, 0.7, 30), collider(-0.2, -30, 0.7, -4.0)
collider(-2, 14.6, 60, 40), collider(-2, -40, 60, -14.6), collider(26.6, -40, 60, 40)


def pole(a, b, radius, mat):
    return tube([a, Vector(a).lerp(Vector(b), 0.5), b], radius, mat, resolution=4)


# Loungers and straw parasol ---------------------------------------------------------------------------


def lounger(out, across, turn, seed, towel):
    frame = Matrix.Translation(on_sand(out, across, 0.02)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(2.5), 4, "Y")

    def put(obj, local=Matrix()):
        obj.matrix_world = frame @ local @ obj.matrix_world
        return obj

    for y in (-0.33, 0.33):
        put(span(-0.95, y - 0.03, 0.22, 0.95, y + 0.03, 0.3, teak, bevel=0.01))
        for x in (-0.8, 0.8):
            put(span(x - 0.03, y - 0.028, -0.1, x + 0.03, y + 0.028, 0.2195, teak, bevel=0.008))
    for k in range(13):
        put(span(-0.2 + k * 0.088, -0.299, 0.262, -0.13 + k * 0.088, 0.299, 0.284, teak, bevel=0.004))
    back = Matrix.Translation((-0.22, 0, 0.27)) @ Matrix.Rotation(math.radians(38), 4, "Y")
    for k in range(9):
        put(span(-0.09 - k * 0.088, -0.299, -0.01, -0.02 - k * 0.088, 0.299, 0.012, teak, bevel=0.004), back)
    put(cushion((1.16, 0.6, 0.11), (0.38, 0, 0.345), cotton, puff=0.45, seed=seed, wrinkle=0.006))
    put(cushion((0.82, 0.6, 0.11), (-0.4, 0, 0.075), cotton, puff=0.45, seed=seed + 1, wrinkle=0.006), back)
    put(cushion((0.2, 0.42, 0.13), (-0.66, 0, 0.17), towel, puff=0.7, seed=seed + 2, wrinkle=0.01), back)
    roll = put(cylinder(0.065, 0.5, (0.62, 0, 0.45), towel, rot=(90, 0, 0), segments=28, bevel=0.02))
    assert roll
    collider(out - 0.95, across - 0.38, out + 0.95, across + 0.38)


lounger(17.6, -4.5, 6, 3, teal), lounger(17.3, -6.7, -5, 9, coral)
P = on_sand(17.0, -5.62)
pole(P - Vector((0, 0, 0.3)), P + Vector((0, 0, 2.42)), 0.038, bamboo)
collider(P.x - 0.06, P.y - 0.06, P.x + 0.06, P.y + 0.06)
for layer, (radius, z, drop) in enumerate(((1.62, 2.18, 0.62), (1.2, 2.32, 0.5), (0.72, 2.46, 0.36))):
    crown = lathe([(radius, 0), (radius * 0.55, drop * 0.55), (0.03, drop), (0.03, drop - 0.03), (radius * 0.55, drop * 0.55 - 0.05), (radius - 0.01, -0.03)], P + Vector((0, 0, z)), reed, segments=60)
    assert crown
for k in range(14):
    a = k / 14 * math.tau
    pole(P + Vector((0.03, 0, 2.66)), P + Vector((1.55 * math.cos(a), 1.55 * math.sin(a), 2.17)), 0.011, bamboo)
vertices, faces = [], []
for k in range(5200):
    layer = rng.choice(((1.62, 2.18, 0.62), (1.62, 2.18, 0.62), (1.2, 2.32, 0.5), (0.72, 2.46, 0.36)))
    a, back = rng.uniform(0, math.tau), rng.uniform(0, 0.32)
    ray = Vector((math.cos(a), math.sin(a), 0))
    root = P + ray * (layer[0] - back) + Vector((0, 0, layer[1] + back * 0.42 + 0.012))
    heading = (ray + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), -rng.uniform(0.35, 0.95)))).normalized()
    side, wide, start = ray.cross(heading).normalized(), rng.uniform(0.002, 0.0045), len(vertices)
    tip = root + heading * rng.uniform(0.16, 0.36)
    vertices += [root - side * wide, root + side * wide, tip, root + heading.cross(side) * wide]
    faces += [(start, start + 1, start + 2), (start + 1, start + 3, start + 2), (start + 3, start, start + 2)]
mesh = bpy.data.meshes.new("parasol_straw")
mesh.from_pydata([tuple(v) for v in vertices], [], faces)
_link("parasol_straw", mesh, Matrix(), straw, None)
at = on_sand(17.45, -5.6, 0.0)
cylinder(0.16, 0.4, at + Vector((0, 0, 0.16)), teak, segments=30, bevel=0.012)
collider(at.x - 0.16, at.y - 0.16, at.x + 0.16, at.y + 0.16)
green = material("huskgreen", scan="huskgreen", tile=0.3)
flesh = material("coconutflesh", (0.86, 0.84, 0.76), 0.6)
paper = material("strawpaper", (0.75, 0.2, 0.14), 0.7)
drink = at + Vector((0.03, 0.03, 0.36))
lathe([(0, 0), (0.035, 0), (0.066, 0.03), (0.078, 0.075), (0.066, 0.118), (0.046, 0.134)], drink, green)
lathe([(0.046, 0.134), (0.042, 0.137), (0.034, 0.128), (0, 0.122)], drink, flesh)
tube([drink + Vector((0.01, 0, 0.12)), drink + Vector((0.035, 0.01, 0.21)), drink + Vector((0.075, 0.02, 0.235))], 0.0035, paper, resolution=2)

# Hammock slung between two palms -------------------------------------------------------------------------
HEAD, TAIL = shore.trunk_point(shore.NEAR[4], 0.2), shore.trunk_point(shore.NEAR[5], 0.255)
RUN = TAIL - HEAD
SIDEWAYS = Vector((-RUN.y, RUN.x, 0)).normalized()


def hammock(u, v):
    s = 0.16 + 0.68 * v
    spot = HEAD.lerp(TAIL, s)
    sag = 1.02 * (1 - (2 * s - 1) ** 2) ** 0.9
    half = 0.6 * math.sin(math.pi * (0.08 + 0.84 * v)) ** 0.45
    side = (u - 0.5) * 2
    return spot + SIDEWAYS * side * half * 0.66 + Vector((0, 0, -sag + 0.34 * side * side + 0.012 * math.sin(u * 60) * abs(2 * v - 1) ** 3))


sheet(56, 60, hammock, net, "hammock", thickness=0.007)
for v, anchor in ((0, HEAD), (1, TAIL)):
    for k in range(15):
        edge = hammock(k / 14, v)
        tube([edge, edge.lerp(anchor, 0.5) + Vector((0, 0, -0.015)), anchor + (edge - anchor).normalized() * 0.2], 0.0035, rope, resolution=1, step=3)
    for k in range(4):
        torus(0.17, 0.012, anchor + Vector((0, 0, k * 0.022 - 0.03)), rope, segments=26, sides=6)
for side in (-1, 1):
    for k in range(60):
        edge = hammock(0 if side < 0 else 1, (k + 0.5) / 60)
        tube([edge, edge + SIDEWAYS * side * 0.02 + Vector((0, 0, -0.05)), edge + SIDEWAYS * side * 0.015 + Vector((0, 0, -0.13))], 0.0045, net, resolution=1, step=2)
middle = HEAD.lerp(TAIL, 0.5)
collider(min(HEAD.x, TAIL.x) + 0.4, middle.y - 0.45, max(HEAD.x, TAIL.x) - 0.3, middle.y + 0.45)
for shape, out, across, _, scale in shore.NEAR:
    collider(out - 0.17 * scale, across - 0.17 * scale, out + 0.17 * scale, across + 0.17 * scale)

# Outrigger canoe drawn up on the sand -----------------------------------------------------------------------
KEEL = Matrix.Translation(on_sand(20.4, 5.4, 0.03)) @ Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Rotation(math.radians(5), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X")


def hull(inner):
    def shape(u, v):
        t = u * 2 - 1
        beam_ = (0.33 - inner) * (1 - abs(t) ** 3.2) ** 0.8 + 0.006
        rise = 0.34 * abs(t) ** 4
        a = (v * 2 - 1) * math.pi / 2
        depth = (0.46 - inner) * (1 - 0.25 * t * t)
        return KEEL @ Vector((t * (2.45 - inner * 2), beam_ * math.copysign(abs(math.sin(a)) ** 0.8, a), 0.46 + rise - depth * abs(math.cos(a)) ** 0.7))

    return shape


UPWARD = KEEL.to_3x3() @ Vector((0, 0, 1))
facing(sheet(70, 26, hull(0.0), paint, "hull"), lambda _: -UPWARD), facing(sheet(70, 26, hull(0.028), cream, "hull_inside"), lambda _: UPWARD)
for v in (0.0, 1.0):
    tube([hull(0.01)(u, v) + Vector((0, 0, 0.004)) for u in np.linspace(0.01, 0.99, 40)], 0.02, cream, resolution=3, step=1)
for x in (-1.2, 0.0, 1.15):
    seat = span(x - 0.12, -0.27, 0.36, x + 0.12, 0.27, 0.385, teak, bevel=0.006)
    seat.matrix_world = KEEL @ seat.matrix_world
for x in (-0.85, 0.85):
    tube([KEEL @ Vector((x, y, 0.5 + 0.1 * math.sin(max(0, y + 0.3) * 1.7) - 0.18 * max(0, y - 0.9))) for y in np.linspace(-0.36, 1.35, 12)], 0.024, bamboo, resolution=3, step=1)
tube([KEEL @ Vector((x, 1.35, 0.32 + 0.1 * (abs(x) / 1.5) ** 4)) for x in np.linspace(-1.6, 1.6, 14)], 0.06, cream, resolution=4, step=1)
paddle = [KEEL @ Vector((-0.7, -0.05, 0.43)), KEEL @ Vector((0.65, 0.1, 0.45))]
pole(paddle[0], paddle[1], 0.014, teak)
blade = sphere(0.12, (0, 0, 0), teak, segments=20)
blade.matrix_world = Matrix.Translation(paddle[1]) @ KEEL.to_3x3().to_4x4() @ Matrix.Diagonal((2.0, 0.8, 0.12, 1))
for t in np.linspace(-2.2, 2.2, 9):
    spot = KEEL @ Vector((t, 0, 0))
    collider(spot.x - 0.3, spot.y - 0.3, spot.x + 0.3, spot.y + 0.3)
for x in (-1.4, 0, 1.4):
    spot = KEEL @ Vector((x, 1.35, 0))
    collider(spot.x - 0.15, spot.y - 0.1, spot.x + 0.15, spot.y + 0.1)

# Torches along the path to the sea, and lanterns between the palms ----------------------------------------------
TORCHES = [(12.6, 2.35), (12.6, -2.35), (16.0, 2.9), (15.7, -2.6), (19.0, 3.4), (19.3, -3.6)]
flames = []
for out, across in TORCHES:
    foot = on_sand(out, across)
    top = foot + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 1.5))
    pole(foot - Vector((0, 0, 0.3)), top, 0.021, bamboo)
    lathe([(0.018, -0.14), (0.05, -0.02), (0.056, 0.07), (0.05, 0.07), (0.02, 0.02)], top, bamboo, segments=24)
    for k in range(5):
        torus(0.024 + k * 0.0055, 0.005, top + Vector((0, 0, -0.13 + k * 0.022)), rope, segments=20, sides=6)
    cylinder(0.04, 0.05, top + Vector((0, 0, 0.055)), iron, segments=20)
    flames.append([round(c, 3) for c in top + Vector((0, 0, 0.09))])
    light("POINT", top + Vector((0, 0, 0.24)), 38, FIRE, 0.06)
    collider(out - 0.03, across - 0.03, out + 0.03, across + 0.03)


def lantern_string(start, end, count, sag):
    points = [start.lerp(end, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, 34)]
    tube(points, 0.004, iron, resolution=1, step=1)
    for k in range(count):
        t = (k + 0.7) / (count + 0.4)
        spot = start.lerp(end, t) - Vector((0, 0, sag * 4 * t * (1 - t) + 0.17))
        sphere(0.085 + 0.02 * (k % 2), spot, pane, segments=20, scale=(1, 1, 1.12))
        cylinder(0.022, 0.03, spot + Vector((0, 0, 0.11)), iron, segments=12)
        light("POINT", spot, 5, (1, 0.6, 0.3), 0.09)


lantern_string(Vector((8.6, 4.3, 2.72)), shore.trunk_point(shore.NEAR[4], 0.46), 5, 0.32)
lantern_string(Vector((8.6, -4.3, 2.72)), shore.trunk_point(shore.NEAR[0], 0.46), 5, 0.32)
lantern_string(shore.trunk_point(shore.NEAR[4], 0.47), shore.trunk_point(shore.NEAR[5], 0.5), 4, 0.22)

# Rocks, shells, coconuts, driftwood ---------------------------------------------------------------------------------
for asset, out, across, turn, scale, sink, ratio in (
    ("coast_land_rocks_02", 23.8, -13.6, 70, 0.62, 0.3, 0.012), ("coast_land_rocks_03", 27.0, 13.8, 20, 0.7, 0.35, 0.012),
    ("coast_rocks_05", 27.4, -9.6, 130, 0.62, 0.28, 0.014), ("sand_rocks_small_01", 21.2, -10.6, 0, 0.45, 0.13, 0.014),
):
    scanned(asset, on_sand(out, across, -sink * scale), (0, 0, turn), scale, ratio=ratio)
collider(21.6, -16, 26, -11.9), collider(24.2, 11.9, 30, 16), collider(26.5, -11, 29, -8.6)
scanned("dead_tree_trunk", on_sand(21.4, -8.4, -0.05), (0, 0, 100), 0.5, ratio=0.5)
collider(20.9, -9.6, 21.9, -7.3)
for out, across, turn, scale in ((20.3, 1.2, 40, 1.6), (21.6, -2.0, 160, 1.2), (20.9, -5.3, 250, 1.35)):
    scanned("lambis_shell", on_sand(out, across, -0.006), (0, 0, turn), scale)
for index, (out, across) in enumerate(((14.1, -5.6), (13.4, -7.5), (14.5, 7.4), (18.9, -9.4), (15.2, -9.2), (18.0, 8.3), (12.2, 7.6))):
    turn = rng.uniform(0, 360)
    if index % 3 == 1:
        hairy_shell(on_sand(out, across, 0.048), 0.068, (52, 0, turn), index)
    else:
        dry_husk(on_sand(out, across, 0.075), 0.115, (78, 0, turn), index)

WALLED = Matrix.Translation((1.35, -6, 0))
for shape, thick in (((0.1, -4.05, -1.2, 7.5, -3.9, 2.75), 0), ((0.1, 3.9, -1.2, 7.5, 4.05, 2.75), 0), ((0, -4, -1.2, 0.1, 4, 4.5), 0), ((0, -4.7, -0.24, 10.6, 4.7, -0.02), 0)):
    span(*shape, material("villa_proxy", (0.7, 0.66, 0.6), 1), bevel=0)["proxy"] = True
for side in (-1, 1):
    slope = sheet(4, 4, lambda u, v: Vector((8.75 * u, side * 5.1 * v, 5.15 - 0.577 * 5.1 * v)), material("thatch_proxy", (0.35, 0.26, 0.13), 1), "thatch_proxy")
    slope["proxy"] = True
light("AREA", (4, 0, 2.6), 60, (1, 0.62, 0.32), 5)

# Where things grow --------------------------------------------------------------------------------------------------------
plants = {}


def grow(piece, out, across, scale):
    spot = on_sand(out, across, -0.02)
    matrix = WALLED @ Matrix.Translation(spot) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Scale(scale, 4)
    plants.setdefault(piece, []).append([round(c, 4) for row in zip(*(TO_THREE @ matrix @ TO_THREE.inverted())) for c in row])


TO_THREE = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
LOW = ("fern_a", "fern_b", "anthurium_a", "anthurium_b", "anthurium_c", "calathea_a", "calathea_b")
TALL = ("spray_a", "spray_b", "banana_a", "banana_b", "spray_c", "spray_d")
for side in (-1, 1):
    for k in range(74):
        across = side * (4.6 + 22 * (k / 74) + rng.uniform(-0.2, 0.2))
        grow(rng.choice(LOW), rng.uniform(0.95, 2.3), across, rng.uniform(1.0, 1.9))
        if k % 2:
            grow(rng.choice(TALL), rng.uniform(0.9, 1.7), across, rng.uniform(0.8, 1.35))
    for k in range(26):
        grow(rng.choice(LOW), rng.uniform(1.4, 6.9), side * rng.uniform(4.55, 5.5), rng.uniform(0.8, 1.4))
    for k in range(9):
        grow(rng.choice(TALL), rng.uniform(1.4, 6.2), side * rng.uniform(5.4, 7.0), rng.uniform(0.8, 1.2))
    for k in range(60):
        across = side * rng.uniform(15.2, 44)
        grow(rng.choice(LOW + TALL), shore.shoreline(across) - rng.uniform(13, 24), across, rng.uniform(1.1, 2.0))
for shape, out, across, _, _ in shore.NEAR[:8]:
    for k in range(3):
        a = rng.uniform(0, math.tau)
        grow(rng.choice(LOW[:5]), out + 0.45 * math.cos(a), across + 0.45 * math.sin(a), rng.uniform(0.5, 0.9))


def tree(place):
    shape, out, across, turn, scale = place
    x, y, z = WALLED @ on_sand(out, across)
    return [shape, round(x, 3), round(z, 3), round(-y, 3), round(math.radians(turn), 4), round(scale, 3)]


if not PREVIEW_ONLY:
    (WORLD / "beach.json").write_text(json.dumps({
        "near": [tree(p) for p in shore.NEAR], "far": [tree(p) for p in shore.far_palms()], "plants": plants,
        "flames": [[round(1.35 + x, 3), z, round(6 - y, 3)] for x, y, z in flames],
    }))

ground = shore.bay()
if PREVIEW_ONLY:
    shore.show("evening" if "dusk" in sys.argv else "noon")
finish(
    "beach",
    [],
    root=WALLED,
    groups=shore.LAYERS,
    samples=96,
    ground=ground,
    views=[((10.8, 0.0, 1.3), (22, -1.5, -0.2)), ((21.5, 1.5, 0.6), (15.5, -5.6, 0.4)), ((17.5, 2.0, 0.9), (15.5, 7.4, 0.6)), ((18.0, 1.0, 0.7), (21.6, 6.0, -0.5))],
)
