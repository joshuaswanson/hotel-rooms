"""Everything real within reach of the balcony: the host tree, its neighbours, a bridge, and where each plant grows."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish, freeze_modifiers, join, normalise_layers, project_uvs, select
from crossing import END, FACING, HUB, START, STATION, TREEHOUSE, deck, hub_path, hub_radii, in_station, on_bridge
from flora import *
from kit import _link
from mathutils.bvhtree import BVHTree
from storm import host_bark, host_face, storm_light

reset()
rng = random.Random(21)
bark = material("bark", scan="bark_brown_02", tile=2.4, mapping="world", bump=1.5)
pale = material("palebark", scan="mossbark", tile=1.9, mapping="world", bump=1.4)
planks = material("deckwood", scan="deckwood", tile=1.7, mapping="grain", bump=1.2)
thatch = material("reed", scan="reed", tile=1.6, mapping="world", bump=1.4)
pole = material("polewood", scan="polewood", tile=0.7, bump=1.4)
rope = material("rope", scan="hessian_230", tile=0.2)
lamp = material("lamp", (1, 1, 1), 0.5, glow=(1, 0.5, 0.16), power=26)
banana_green = leaf_material("bananaleaf", (0.035, 0.078, 0.02), 0.34, 0.25, "bananaleaf")

spots = []


def grow(piece, at, scale=1.0, turn=None, tilt=(0, 0), up=None):
    """Remember one plant; `up` leans it away from the surface it grows on."""
    turn = rng.uniform(0, 360) if turn is None else turn
    basis = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y")
    if up is not None:
        basis = Vector(up).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ basis
    if not in_station(at, 0.55 * scale) and not on_bridge(at, 0.3 * scale):
        spots.append((piece, Matrix.Translation(at) @ basis @ Matrix.Scale(scale, 4)))


# The host tree ----------------------------------------------------------------------------------------
host_bark(bark, (-12.6, 12.6), (-24, 24), 0.3, skip=lambda y, z: abs(y) < 3.3 and -0.2 < z < 3.0)
LIMBS = [
    ([(-2, 6.5, 6.5), (3, 7.4, 8.2), (8, 7.6, 9.2), (13, 9.6, 11.5), (17, 12, 13)], [1.15, 0.85, 0.62, 0.4, 0.12]),
    ([(-2, -6.8, 5.2), (2.5, -7.6, 6.6), (7, -7.4, 7.0), (11.5, -9.4, 8.6), (15.5, -11, 10.6)], [1.05, 0.8, 0.58, 0.36, 0.1]),
    ([(-1.5, 1.0, 8.0), (3, 0.4, 9.6), (7.5, -1.2, 10.2), (12, -2.0, 12.4), (15, -3.5, 14)], [0.9, 0.62, 0.42, 0.26, 0.08]),
    ([(-1.5, 7.2, -4), (3, 8.0, -3.4), (7, 7.6, -2.6), (11, 9.4, -1.7)], [0.8, 0.55, 0.36, 0.08]),
    ([(-1.5, -6.4, -5), (3.2, -6.4, -4.4), (8, -5.4, -3.4), (12.5, -6.6, -2.4)], [0.8, 0.55, 0.34, 0.08]),
    ([(-1, 1, -8), (5, 0.6, -6.2), (10, 1.2, -5.0), (15, 0.2, -4.2)], [0.9, 0.55, 0.34, 0.08]),
]
twigs = []
for index, (path, radii) in enumerate(LIMBS):
    gnarled(path, radii, bark, sides=22, bumps=0.2, step=0.3, seed=index * 5, tile=2)
    for k in range(9):
        t = rng.uniform(1.0, len(path) - 1.05)
        a, b = Vector(path[int(t)]), Vector(path[int(t) + 1])
        root = a.lerp(b, t % 1)
        heading = Vector((rng.uniform(-0.2, 1), rng.uniform(-1, 1), rng.uniform(-0.15, 0.9))).normalized()
        length = rng.uniform(1.8, 3.8)
        middle, tip = root + heading * length * 0.5 + Vector((0, 0, 0.2)), root + heading * length
        if 0 < tip.x < 10.5 and abs(tip.y) < 5.2 and -0.6 < tip.z < 5.4:
            continue
        gnarled([root, middle, tip], [0.13, 0.07, 0.02], bark, sides=8, bumps=0.2, step=0.35, seed=k, tile=1)
        twigs += [(tip, heading), (middle, heading), (middle.lerp(tip, 0.5), heading)]

# Struts under the floor -------------------------------------------------------------------------------------
for y in (-3.2, 0, 3.2):
    gnarled([(-0.5, y * 0.8, -4.2), (3.4, y * 0.9, -2.1), (7.2, y, -0.3)], [0.2, 0.17, 0.15], pole, sides=14, bumps=0.1, seed=y, tile=0.9)

# Neighbouring trunks ----------------------------------------------------------------------------------------------
STATION_TREE = 5
NEIGHBOURS = [(13.5, -9.5, 0.62, pale), (17.5, 13.5, 0.85, bark), (9.5, 14.5, 0.7, pale), (6.5, -14.5, 0.95, bark), (20.5, -5.6, 0.5, pale), (HUB.x, HUB.y, 0.8, bark)]
trunks = []
for index, (x, y, radius, mat) in enumerate(NEIGHBOURS):
    lean = Vector((rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4), 0))
    base, top = Vector((x, y, -25)), Vector((x, y, 24))
    hub = index == STATION_TREE
    path = hub_path() if hub else [base - lean, base.lerp(top, 0.18) - lean * 0.5, base.lerp(top, 0.5), base.lerp(top, 0.75) + lean * 0.4, top + lean]
    outside = (lambda p: not HUB.z - 0.35 < p.z < HUB.z + 5.0) if hub else None
    gnarled(path, hub_radii(radius), mat, sides=26, flutes=0.13, bumps=0.1, step=0.55, seed=index * 9, tile=2, keep=outside)
    trunks.append((x, y, radius))
    for k in range(7):
        z = rng.uniform(6, 20) if k % 2 else rng.uniform(-14, -4)
        t = rng.uniform(0, math.tau)
        reach = rng.uniform(2.5, 5)
        if hub and 6 <= z < 7.6:
            z += 1.6
        root = Vector((x, y, z))
        tip = root + Vector((math.cos(t) * reach, math.sin(t) * reach, rng.uniform(0.6, 2.4)))
        gnarled([root, root.lerp(tip, 0.55) + Vector((0, 0, -0.2)), tip], [radius * 0.32, radius * 0.2, 0.03], mat, sides=9, bumps=0.18, step=0.4, seed=k, tile=1.2)
        twigs += [(tip, tip - root), (root.lerp(tip, 0.6), tip - root), (root.lerp(tip, 0.8), tip - root)]

# The bridge -----------------------------------------------------------------------------------------------------------------
GATE_POSTS = {1: Vector((9.14, 1.75, 0)), -1: Vector((9.14, 2.75, 0))}
heading = math.atan2(END.y - START.y, END.x - START.x)



def turned(t):
    """The planks leave the balcony square to its edge and fan round to the bridge's own heading."""
    ease = min(1, t / 0.17)
    return heading * ease * ease * (3 - 2 * ease)


def beside(t, reach):
    return deck(t) + Vector((math.sin(turned(t)), -math.cos(turned(t)), 0)) * reach


def handrail(t, side):
    return beside(t, side * 0.5) + Vector((0, 0, 1.0 - 0.12 * math.sin(math.pi * t)))


steps = 44
for k in range(steps):
    t = (k + 0.5) / steps
    ahead = deck(min(1, t + 0.01)) - deck(max(0, t - 0.01))
    box((0.16, 0.92, 0.035), deck(t), planks, rot=(rng.uniform(-2, 2), -math.degrees(math.atan2(ahead.z, math.hypot(ahead.x, ahead.y))), math.degrees(turned(t)) + rng.uniform(-2.5, 2.5)), bevel=0.006)
for s in (-1, 1):
    post = GATE_POSTS[s]
    tube([post + Vector((0, s * 0.08, -0.05)), *(beside(k / 20, s * 0.42) - Vector((0, 0, 0.03)) for k in range(21))], 0.018, rope, resolution=2)
    tube([post + Vector((0, 0, 0.985)), *(handrail(k / 20, s) for k in range(21))], 0.02, rope, resolution=2)
    coil = [post + Vector((0.064 * math.cos(k / 10 * math.tau), 0.064 * math.sin(k / 10 * math.tau), 0.94 + 0.0026 * k)) for k in range(36)]
    tube(coil, 0.013, rope, resolution=1, smooth_path=False)
    for k in range(1, 30):
        t = k / 30
        tube([beside(t, s * 0.42), handrail(t, s)], 0.007, rope, resolution=1, smooth_path=False)
    for k in range(1, 8):
        at = beside(k / 8, s * 0.5) + Vector((0, 0, 0.92))
        sphere(0.045, at, lamp, segments=12)
        light("POINT", at + Vector((0, 0, -0.08)), 5, (1, 0.52, 0.2), 0.05)

# Lianas ----------------------------------------------------------------------------------------------------------------------
for _ in range(58):
    path, _ = rng.choice(LIMBS[:3])
    t = rng.uniform(0.6, len(path) - 1.05)
    root = Vector(path[int(t)]).lerp(Vector(path[int(t) + 1]), t % 1) + Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
    if root.x < 10.6 and abs(root.y) < 5.4:
        continue
    drop = rng.uniform(4, 17)
    sway = Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), 0))
    tube([root, root + sway * 0.7 - Vector((0, 0, drop * 0.35)), root - sway * 0.4 - Vector((0, 0, drop * 0.7)), root + sway * 0.3 - Vector((0, 0, drop))], rng.choice((0.012, 0.018, 0.03, 0.045)), rng.choice((bark, pale)), resolution=2, step=8)
for a, b, sag in (((1, 7, 9), (17.5, 13.5, 9), 4.5), ((3, -7.6, 7), (13.5, -9.5, 9), 4.2), ((13.5, -9.5, 7.5), (20.5, -5.6, 8.5), 4.2)):
    a, b = Vector(a), Vector(b)
    tube([a.lerp(b, k / 12) - Vector((0, 0, sag * 4 * (k / 12) * (1 - k / 12) + 0.2 * math.sin(k * 2))) for k in range(13)], 0.04, bark, resolution=2)

# Where plants grow --------------------------------------------------------------------------------------------------------------
EPIPHYTES = ["fern_a", "fern_b", "fern_c", "fern_a", "fern_b", "anthurium_a", "anthurium_b", "anthurium_c", "calathea_a", "calathea_b"]


def dress_limb(path, radii, count, size=(0.9, 1.7), start=0.15):
    for _ in range(count):
        t = rng.uniform(start, len(path) - 1.15)
        k = int(t)
        a, b = Vector(path[k]), Vector(path[k + 1])
        radius = radii[k] + (radii[k + 1] - radii[k]) * (t % 1)
        turn = rng.gauss(0, 0.75)
        side = (b - a).cross(Vector((0, 0, 1))).normalized()
        out = Vector((0, 0, 1)) * math.cos(turn) + side * math.sin(turn)
        grow(rng.choice(EPIPHYTES), a.lerp(b, t % 1) + out * radius * 0.86, rng.uniform(*size), up=out + Vector((0, 0, 0.7)))


for path, radii in LIMBS:
    dress_limb(path, radii, 32)
for x, y, radius in trunks:
    for _ in range(30):
        t, z = rng.uniform(0, math.tau), rng.uniform(-14, 13)
        out = Vector((math.cos(t), math.sin(t), 0))
        grow(rng.choice(EPIPHYTES), Vector((x, y, z)) + out * radius * 0.95, rng.uniform(0.8, 1.9), up=out + Vector((0, 0, 0.9)))
for _ in range(150):
    y, z = rng.uniform(-11, 11), rng.uniform(-10, 12)
    if abs(y) < 4.7 and -1 < z < 5.2:
        continue
    grow(rng.choice(EPIPHYTES), (host_face(y, z) + 0.02, y, z), rng.uniform(1.0, 2.1), up=(1, y * 0.05, 0.9))

for tip, heading in twigs:
    for _ in range(2):
        wobble = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.3, 0.3)))
        spot = tip + wobble
        if -0.5 < spot.x < 11 and abs(spot.y) < 5.4 and -0.8 < spot.z < 5.6:
            continue
        grow(rng.choice(("spray_a", "spray_b", "spray_c", "spray_d", "spray_a")), spot, rng.uniform(1.1, 2.0), up=heading.normalized() + Vector((0, 0, 0.6)) + wobble)

# Large leaves framing the balcony, and crowns pushing up from below
for at, scale, up in (
    ((9.5, -4.6, -0.6), 1.15, (0.3, 0.7, 1)), ((10.4, -4.0, -1.3), 1.0, (0.2, 0.2, 1)), ((8.2, -5.0, -0.9), 1.1, (0, 0.3, 1)),
    ((9.4, 4.9, -0.8), 1.15, (0.3, -0.6, 1)), ((7.6, 5.1, -1.2), 1.0, (0.1, -0.2, 1)), ((10.7, 4.4, -1.8), 0.95, (0.4, -0.1, 1)),
    ((3.6, 5.2, -1.6), 1.1, (0, -0.15, 1)), ((3.4, -5.3, -1.5), 1.1, (0, 0.15, 1)), ((5.6, -5.4, -1.9), 1.0, (0, 0.1, 1)),
):
    grow("banana_a" if rng.random() < 0.5 else "banana_b", at, scale, up=up)
for _ in range(40):
    x, y = rng.uniform(1, 15), rng.uniform(-11, 11)
    if 0 < x < 9.6 and abs(y) < 4.4:
        continue
    grow(rng.choice(("banana_a", "banana_b", "spray_c", "spray_d", "anthurium_a", "anthurium_b")), (x, y, rng.uniform(-6, -3.2)), rng.uniform(1.2, 2.2), tilt=(rng.uniform(-12, 12), rng.uniform(-12, 12)))

# Indoors: pots, and ferns rooted along the branch


def pot_up(piece, pot, scale, turn, stem):
    """Set the foot of a plant's stems, `stem` in its own frame, into the middle of a pot."""
    rng.uniform(0, 360)
    grow(piece, Vector(pot) - Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((*stem, 0)) * scale, scale, turn)


pot_up("anthurium_a", (6.22, 2.88, 0.29), 0.95, 315, (-0.046, 0.129))
pot_up("calathea_a", (0.72, -1.05, 0.24), 1.15, 40, (-0.007, -0.071))
pot_up("fern_b", (0.68, 1.1, 0.225), 0.6, 120, (0.011, 0.003))
for at, piece, scale in (((1.1, -1.62, 3.03), "fern_a", 0.62), ((2.75, -1.5, 3.02), "calathea_b", 0.7), ((3.6, -1.56, 2.98), "fern_c", 0.6), ((5.2, -1.78, 2.98), "fern_a", 0.7), ((6.1, -1.98, 3.0), "anthurium_c", 0.7), ((7.7, -2.55, 3.16), "fern_b", 0.8), ((8.8, -3.0, 3.35), "anthurium_a", 0.9), ((10.2, -3.6, 3.8), "fern_a", 1.1)):
    grow(piece, at, scale, up=(0.1, rng.uniform(-0.3, 0.3), 1))

# How much sky each plant sees ------------------------------------------------------------------------------------------------------
blockers = BVHTree.FromObject
bpy.context.view_layer.update()
vertices, faces = [], []
for obj in bpy.data.objects:
    if obj.type == "MESH":
        base = len(vertices)
        vertices += [obj.matrix_world @ v.co for v in obj.data.vertices]
        faces += [[base + v for v in p.vertices] for p in obj.data.polygons]
base = len(vertices)
vertices += [Vector(v) for v in ((-0.3, 0, 4.4), (8.4, 0, 4.4), (8.4, 4.5, 2.0), (-0.3, 4.5, 2.0), (8.4, -4.5, 2.0), (-0.3, -4.5, 2.0), (0, -3.6, -0.1), (9.2, -3.6, -0.1), (9.2, 3.6, -0.1), (0, 3.6, -0.1))]
faces += [[base, base + 1, base + 2, base + 3], [base, base + 1, base + 4, base + 5], [base + 6, base + 7, base + 8, base + 9]]
tree = BVHTree.FromPolygons(vertices, faces)
directions = []
for k in range(40):
    z = 1 - (k + 0.5) / 40
    t = k * 2.39996
    directions.append((Vector((math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z)), 0.35 + z))
root = TREEHOUSE
to_three = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
placements = {}
for piece, matrix in spots:
    probe = matrix @ Vector((0, 0, 0.45))
    clear = sum(w for d, w in directions if tree.ray_cast(probe, d, 30)[0] is None) / sum(w for _, w in directions)
    depth = max(0.25, min(1, 1 + (probe.z + 1) / 9))
    world = to_three @ root @ matrix @ to_three.inverted()
    values = [round(world[r][c], 4) for c in range(4) for r in range(4)]
    placements.setdefault(piece, []).append(values + [round(clear * depth, 3)])
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "plants.json").write_text(json.dumps(placements))
print("@@ plants", {k: len(v) for k, v in placements.items()})

storm_light()
for (size, at) in (((9.2, 7.2, 0.1), (4.6, 0, -0.06)), ((8.7, 5.0, 0.2), (4.0, 2.25, 3.4)), ((8.7, 5.0, 0.2), (4.0, -2.25, 3.4))):
    tilt = 0 if at[2] < 0 else math.copysign(28, -at[1])
    slab = box(size, at, thatch, rot=(tilt, 0, 0), bevel=0)
    slab["proxy"] = True
    project_uvs(slab, 0)
light("POINT", (5.5, 0, 1.9), 170, (1, 0.54, 0.22), 1.0)
roof = lathe([(1.0, 5.2), (4.62, 2.35), (4.6, 2.2)], (0, 0, 0), thatch, segments=24)
floor = cylinder(4.34, 0.1, (0, 0, -0.08), thatch, segments=24, bevel=0)
for piece in (roof, floor):
    piece.matrix_world = STATION @ piece.matrix_world
    piece["proxy"] = True
    project_uvs(piece, 0)
for k in range(8):
    t = k / 8 * math.tau
    light("POINT", STATION @ Vector((3.6 * math.cos(t), 3.6 * math.sin(t), 1.5)), 22, (1, 0.62, 0.32), 0.3)
finish(
    "canopy",
    root=root,
    groups=("lamps", "window", "storm"),
    views=[((8.6, 0.5, 1.64), (18, 5, 1)), ((8.9, 2.3, 1.64), (18, 6, 1.6)), ((17.4, 5.8, 2.3), (9, 2, 1)), ((8.8, -0.5, 1.64), (12, -9, 2)), ((8.8, 0, 1.64), (0, 9, 6)), ((9.0, 0, 1.64), (13, 0, -5))],
)
