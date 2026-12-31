"""Rainforest treehouse. Doorway at the origin in a colossal trunk, open front and balcony towards +X."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from corridor_door import join_leaf
from flora import *
from kit import _link
from storm import host_bark, storm_light

DEPTH, HALF, EAVE, RIDGE = 6.6, 3.5, 2.42, 4.3
DECK, ROOF_END = 9.2, 7.7
SLOPE = (RIDGE - EAVE) / HALF
POSTS = (2.3, 4.5, DEPTH)

reset()
rng = random.Random(9)
deckwood = material("deckwood", scan="deckwood", tile=1.7, mapping="grain", bump=1.3)
wet = material("wetdeck", scan="deckwood", tile=1.7, mapping="grain", bump=1.2)
polewood = material("polewood", scan="polewood", tile=0.7, bump=1.5)
bark = material("bark", scan="bark_brown_02", tile=1.8, mapping="world", bump=1.4)
reed = material("reed", scan="reed", tile=1.6, mapping="world", bump=1.4)
straw = material("straw", (0.36, 0.27, 0.13), 0.9)
bamboo = material("bamboowall", scan="bamboo_wall", tile=1.5, bump=1.2)
cane = material("cane", (0.48, 0.34, 0.16), 0.42)
rope = material("rope", scan="hessian_230", tile=0.12)
linen = material("linen", scan="linen", tile=0.4)
canvas = material("canvas", scan="canvas", tile=0.4)
kilim = material("kilim", scan="kilim", tile=1.15)
leather = material("leather", scan="brown_leather", tile=0.6)
iron = material("blackiron", (0.02, 0.02, 0.022), 0.5, 0.7)
brass = material("brass", (0.6, 0.4, 0.16), 0.32, 1)
gap = material("shadowgap", (0.008, 0.007, 0.006), 0.95)
flame = material("oil_flame", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.16), power=18)
pane = material("lantern_pane", (0.9, 0.6, 0.3), 0.5, glow=(1.0, 0.47, 0.14), power=4.2)
fairy = material("fairy_bulb", (1, 1, 1), 0.4, glow=(1.0, 0.55, 0.2), power=22)
WARM = (1, 0.66, 0.38)
SAWN = material("logend", scan="logend")


def roof(y):
    return RIDGE - SLOPE * abs(y)


def log(a, b, radius, mat=None, seed=0, sides=14, taper=0.88, bend=0.02):
    a, b = Vector(a), Vector(b)
    sway = (b - a).orthogonal().normalized() * (b - a).length * bend * (1 if seed % 2 else -1)
    return gnarled([a, a.lerp(b, 0.5) + sway, b], [radius, radius * (1 + taper) / 2, radius * taper], mat or polewood, sides=sides, bumps=0.07, step=0.22, seed=seed * 3.7, tile=0.5, name="log", sawn=SAWN)


def lashing(at, axis, radius, turns=5):
    """Rope wound round a joint."""
    frame = Matrix.Translation(at) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4()
    points = [frame @ Vector((radius * math.cos(k / 10 * math.tau), radius * math.sin(k / 10 * math.tau), (k / (10 * turns) - 0.5) * turns * 0.02)) for k in range(10 * turns + 1)]
    return tube(points, 0.0095, rope, resolution=1, smooth_path=False)


# Trunk wall and doorway -------------------------------------------------------------------
host_bark(bark, (-4.3, 4.3), (-0.3, 5.2), 0.085, offset=0.16, opening=(0.6, 2.24))
for side in (-1, 1):
    log((0.2, side * 0.62, -0.1), (0.17, side * 0.6, 2.35), 0.12, seed=side + 4)
    span(-0.03, side * 0.461, 0, 0.3, side * 0.56, 2.098, deckwood, bevel=0.01)
log((0.2, -0.95, 2.28), (0.2, 0.95, 2.3), 0.13, seed=8)
span(-0.03, -0.68, 2.099, 0.3, 0.68, 2.22, deckwood, bevel=0.01)
for side in (-1, 1):
    lashing((0.19, side * 0.61, 2.24), (0, 0, 1), 0.145, 4)
    span(-0.035, side * 0.55, 0, -0.01, side * 0.95, 2.6, gap, bevel=0)
span(-0.035, -0.6, 2.21, -0.01, 0.6, 2.6, gap, bevel=0)
collider(-0.1, 0.49, 0.34, 4), collider(-0.1, -4, 0.34, -0.49)

# Floor -----------------------------------------------------------------------------------------
x = -0.02
while x < DECK - 0.02:
    width = rng.uniform(0.15, 0.21)
    outside = x > DEPTH + 0.05
    split = rng.uniform(-1.6, 1.6)
    for y0, y1 in ((-HALF - 0.1, split - 0.002), (split + 0.002, HALF + 0.1)):
        lift = rng.uniform(-0.003, 0.002)
        span(x, y0, -0.045 + lift, min(x + width, DECK), y1, lift, wet if outside else deckwood, rot=(0, rng.uniform(-0.35, 0.35), 0), bevel=0.006)
        studs([(x + width / 2 + d, y, lift) for d in (-0.045, 0.045) for y in (y0 + 0.05, y1 - 0.05)], (0, 0, 1), 0.006, iron, sides=6)
    x += width + 0.007
span(0, -HALF, -0.1, DEPTH, HALF, -0.075, gap, bevel=0)
for y in (-3.3, -1.1, 1.1, 3.3):
    log((0, y, -0.17), (DECK + 0.1, y, -0.17), 0.1, seed=int(y * 3), bend=0)
log((DECK - 0.04, -HALF - 0.3, -0.1), (DECK - 0.04, HALF + 0.3, -0.1), 0.085, seed=3, bend=0)

# Frame --------------------------------------------------------------------------------------------
for side in (-1, 1):
    for index, u in enumerate(POSTS):
        log((u, side * HALF, -0.15), (u, side * HALF, EAVE + 0.02), 0.095, seed=index * 2 + side)
        lashing((u, side * HALF, EAVE - 0.06), (0, 0, 1), 0.108)
    log((0.05, side * HALF, EAVE + 0.05), (ROOF_END, side * HALF, EAVE + 0.05), 0.082, seed=5 + side)
    log((DEPTH, side * HALF, 1.75), (DEPTH - 0.02, side * (HALF - 0.75), EAVE + 0.02), 0.045, seed=2)
for index, u in enumerate(POSTS):
    log((u, -HALF - 0.12, EAVE + 0.17), (u, HALF + 0.12, EAVE + 0.17), 0.088, seed=index, bend=0)
    log((u, 0, EAVE + 0.2), (u, 0, RIDGE - 0.08), 0.065, seed=index + 3)
    lashing((u, 0, EAVE + 0.17), (0, 1, 0), 0.094)
log((0.0, 0, RIDGE - 0.04), (ROOF_END + 0.1, 0, RIDGE - 0.04), 0.085, seed=6, bend=0.004)

# Roof: rafters, cane battens, thatch and its shaggy edges ----------------------------------------------
OVER = 4.45
for side in (-1, 1):
    for k in range(15):
        u = 0.25 + k * 0.52
        log((u, side * 0.02, RIDGE - 0.02), (u, side * OVER, roof(OVER) - 0.02), 0.042, seed=k + side, sides=10, bend=0.006)
    for k in range(19):
        y = side * (0.16 + k * 0.23)
        tube([(0.0, y, roof(y) + 0.035), (2.7, y, roof(y) + 0.045), (5.4, y, roof(y) + 0.032), (ROOF_END + 0.05, y, roof(y) + 0.04)], 0.0135, cane, resolution=2)


def thatch(side):
    bm = bmesh.new()
    columns, rows = 90, 52
    grid = []
    for i in range(columns + 1):
        line = []
        for j in range(rows + 1):
            u, y = -0.35 + (ROOF_END + 0.5) * i / columns, side * (OVER + 0.12) * j / rows
            sag = 0.022 * noise.noise(Vector((u * 3.1, y * 2.2, side))) + 0.012 * noise.noise(Vector((u * 11, y * 5, side)))
            line.append(bm.verts.new((u, y, roof(y) + 0.062 + sag)))
        grid.append(line)
    for a, b in zip(grid, grid[1:]):
        for j in range(rows):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    mesh = bpy.data.meshes.new("thatch")
    bm.to_mesh(mesh)
    bm.free()
    shell = _link("thatch", mesh, Matrix(), reed, 180)
    modifier = shell.modifiers.new("thick", "SOLIDIFY")
    modifier.thickness = 0.24
    modifier.offset = 1 if shell.data.polygons[0].normal.z > 0 else -1


thatch(1), thatch(-1)


def fringe(count, where):
    """Loose straw as thin three-sided spikes."""
    bm = bmesh.new()
    for _ in range(count):
        root, heading, length = where()
        across = heading.orthogonal().normalized()
        other = heading.cross(across)
        radius = rng.uniform(0.0018, 0.0036)
        base = [bm.verts.new(root + (across * math.cos(t) + other * math.sin(t)) * radius) for t in (0, 2.09, 4.19)]
        tip = bm.verts.new(root + heading * length + Vector((0, 0, -length * rng.uniform(0, 0.25))))
        for k in range(3):
            bm.faces.new((base[k], base[(k + 1) % 3], tip))
    mesh = bpy.data.meshes.new("fringe")
    bm.to_mesh(mesh)
    bm.free()
    _link("fringe", mesh, Matrix(), straw, None)["probe"] = True


def eave_straw():
    side = rng.choice((-1, 1))
    y = side * (OVER + rng.uniform(-0.16, 0.12))
    root = Vector((rng.uniform(-0.2, ROOF_END + 0.12), y, roof(y) + rng.uniform(0.04, 0.26)))
    return root, Vector((rng.uniform(-0.16, 0.16), side, -SLOPE - rng.uniform(0, 0.5))).normalized(), rng.uniform(0.12, 0.34)


def gable_straw():
    y = rng.uniform(-OVER, OVER)
    root = Vector((ROOF_END + rng.uniform(-0.02, 0.13), y, roof(y) + rng.uniform(0.05, 0.26)))
    return root, Vector((rng.uniform(0.35, 1), rng.uniform(-0.2, 0.2) + math.copysign(0.45, y), -rng.uniform(0.2, 0.75))).normalized(), rng.uniform(0.08, 0.24)


def ceiling_straw():
    y = rng.uniform(-HALF, HALF)
    root = Vector((rng.uniform(0.3, ROOF_END), y, roof(y) + 0.062))
    return root, Vector((rng.uniform(-0.5, 0.5), math.copysign(1, y), -0.75)).normalized(), rng.uniform(0.04, 0.13)


fringe(5200, eave_straw), fringe(3600, gable_straw), fringe(2600, ceiling_straw)

# Side walls -----------------------------------------------------------------------------------------------
for side in (-1, 1):
    y = side * HALF
    span(-0.2, y - 0.018, -0.1, 2.24, y + 0.018, EAVE, bamboo, bevel=0)
    span(2.36, y - 0.018, 0.0, DEPTH - 0.06, y + 0.018, 0.82, bamboo, bevel=0)
    for z in (0.08, 0.86, 1.65, 2.3):
        end = 2.24 if z > 1 else DEPTH
        for offset in (-0.034, 0.034):
            tube([(0.02, y + offset, z), (end / 2, y + offset, z + 0.006), (end, y + offset, z)], 0.016, cane, resolution=3)
        for u in [0.35 + 0.62 * k for k in range(int(end / 0.62))]:
            lashing((u, y, z), (1, 0, 0), 0.056, 2)
    log((2.3, y, 0.92), (DEPTH, y, 0.92), 0.05, seed=side + 9, bend=0.004)
    for index, (a, b) in enumerate(((2.45, 4.36), (4.64, 6.44))):
        drop = 0.62 if (side, index) == (1, 0) else 0.08
        y_blind = side * (HALF - 0.09)
        span(a, y_blind - 0.005, EAVE - 0.05 - drop, b, y_blind + 0.005, EAVE - 0.02, bamboo, bevel=0)
        cylinder(0.075 - 0.02 * (drop > 0.3), b - a, ((a + b) / 2, y_blind, EAVE - 0.08 - drop), bamboo, rot=(0, 90, 0), segments=28)
        for u in (a + 0.3, b - 0.3):
            torus(0.079 - 0.02 * (drop > 0.3), 0.006, (u, y_blind, EAVE - 0.08 - drop), rope, rot=(0, 90, 0), segments=24, sides=6)
            tube([(u, y_blind - side * 0.08, EAVE - 0.08 - drop), (u, y_blind - side * 0.02, EAVE)], 0.005, rope, resolution=1, smooth_path=False)
    collider(0, y - 0.1, DEPTH, y + 0.5) if side > 0 else collider(0, y - 0.5, DEPTH, y + 0.1)

# Balcony rail -------------------------------------------------------------------------------------------------
GATE = (1.75, 2.75)
rail_posts = [(DEPTH + 1.3, -HALF), (DECK, -HALF), (DECK, -2.15), (DECK, -0.85), (DECK, 0.45), (DECK, GATE[0]), (DECK, GATE[1]), (DECK, HALF), (DEPTH + 1.3, HALF)]
for index, (u, y) in enumerate(rail_posts):
    log((u - 0.06 * (u == DECK), y, -0.2), (u - 0.06 * (u == DECK), y, 1.12), 0.05, bark if index % 2 else polewood, seed=index)
runs = [((DEPTH, -HALF), (DECK - 0.06, -HALF)), ((DECK - 0.06, -HALF), (DECK - 0.06, GATE[0])), ((DECK - 0.06, GATE[1]), (DECK - 0.06, HALF)), ((DEPTH, HALF), (DECK - 0.06, HALF))]
for index, ((x0, y0), (x1, y1)) in enumerate(runs):
    log((x0, y0, 1.05), (x1, y1, 1.05), 0.048, wet if index % 2 else polewood, seed=index + 2, bend=0.006)
    log((x0, y0, 0.16), (x1, y1, 0.16), 0.034, seed=index + 3, bend=0.005)
    start, end = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    length = (end - start).length
    count = max(2, round(length / 0.26))
    for k in range(count + 2):
        for lean in (-1, 1):
            low, high = k / count, (k + lean * 2) / count
            if 0 <= low <= 1 and 0 <= high <= 1:
                a, b = start.lerp(end, low) + Vector((0, 0, 0.17)), start.lerp(end, high) + Vector((0, 0, 1.03))
                tube([a, a.lerp(b, 0.5) + Vector((0, 0, -0.012)), b], 0.0075, rope, resolution=1, step=3)
before = set(bpy.data.objects)
for k in range(5):
    span(DECK - 0.085, GATE[0] + 0.09 + k * 0.17, 0.08, DECK - 0.06, GATE[0] + 0.21 + k * 0.17, 0.98 + 0.03 * math.sin(k * 2), deckwood, bevel=0.006)
for z in (0.25, 0.82):
    span(DECK - 0.115, GATE[0] + 0.06, z, DECK - 0.085, GATE[1] - 0.06, z + 0.08, deckwood, bevel=0.006)
length = math.hypot(0.49, 0.76)
box((0.026, length, 0.07), (DECK - 0.1, sum(GATE) / 2, 0.575), deckwood, rot=(math.degrees(math.atan2(0.49, 0.76)), 0, 0), bevel=0.006)
torus(0.085, 0.008, (DECK - 0.07, GATE[1] - 0.1, 0.95), rope, rot=(20, 0, 0), segments=30, sides=6)
gate = join_leaf([o for o in bpy.data.objects if o not in before], "door_bridge", (DECK - 0.07, GATE[0] + 0.05, 0))
for z in (0.29, 0.86):
    lashing((DECK - 0.075, GATE[0] + 0.03, z), (0, 0, 1), 0.062, 4)
collider(DECK - 0.14, -HALF, DECK + 0.4, GATE[0] + 0.02), collider(DECK - 0.14, GATE[1] - 0.02, DECK + 0.4, HALF)
collider(DEPTH, HALF - 0.08, DECK, HALF + 0.4), collider(DEPTH, -HALF - 0.4, DECK, -HALF + 0.08)

# The living branch that grows through the room -------------------------------------------------------------------
LIMB = [(-0.3, -1.95, 2.72), (1.9, -1.45, 2.86), (4.4, -1.62, 2.8), (6.9, -2.2, 2.92), (9.6, -3.3, 3.5), (12.4, -4.9, 4.7)]
gnarled(LIMB, [0.27, 0.2, 0.185, 0.17, 0.13, 0.06], bark, sides=26, bumps=0.2, step=0.12, seed=5, tile=1.1)
gnarled([(4.3, -1.62, 2.82), (5.0, -1.0, 3.05), (5.9, -0.75, 3.3), (6.6, -0.65, 3.32)], [0.085, 0.06, 0.04, 0.018], bark, sides=12, bumps=0.2, step=0.1, seed=2, tile=0.6)
gnarled([(7.4, -2.3, 3.0), (8.0, -1.5, 2.95), (9.1, -1.1, 3.3)], [0.08, 0.05, 0.015], bark, sides=12, bumps=0.2, step=0.1, seed=7, tile=0.6)


def along_limb(t):
    t *= len(LIMB) - 1
    k = min(int(t), len(LIMB) - 2)
    return Vector(LIMB[k]).lerp(Vector(LIMB[k + 1]), t - k)


cable, bulbs = [], []
for k in range(121):
    t = 0.05 + 0.68 * k / 120
    centre, turn = along_limb(t), k * 0.42
    out = Vector((0, math.cos(turn), math.sin(turn)))
    cable.append(centre + out * 0.225)
    if k % 5 == 2:
        bulbs.append(centre + out * 0.245)
tube(cable, 0.0035, iron, resolution=1, smooth_path=False)
for bulb in bulbs:
    sphere(0.0095, bulb, fairy, segments=8)
for t in (0.12, 0.28, 0.45, 0.6):
    light("POINT", along_limb(t) + Vector((0, 0.1, -0.33)), 5, WARM, 0.12)

# Lanterns -----------------------------------------------------------------------------------------------------------
def lantern(at, turn, hang=None, scale=1.0, energy=34):
    x, y, z = at
    scanned("wooden_lantern_01", at, (0, 0, turn), scale)
    centre = Vector((x, y, z + 0.19 * scale))
    for k in range(4):
        t = math.radians(turn + 90 * k)
        out = Vector((math.cos(t), math.sin(t), 0))
        picture(centre + out * 0.0965 * scale, 0.1 * scale, 0.27 * scale, out, pane)
    if hang:
        tube([(x, y, z + 0.51 * scale), (x, y, hang)], 0.006, rope, resolution=1, smooth_path=False)
    light("POINT", centre, energy, WARM, 0.09)
    for k in range(4):
        t = math.radians(turn + 90 * k)
        light("POINT", centre + Vector((math.cos(t), math.sin(t), 0)) * 0.2 * scale, energy * 0.4, WARM, 0.05)


lantern((2.3, 1.05, 1.86), 20, EAVE + 0.12)
lantern((4.5, -0.35, 1.74), 50, EAVE + 0.12, 1.1)
lantern((DEPTH, 1.55, 1.82), 10, EAVE + 0.12)
lantern((7.9, -2.55, 2.0), 35, 2.98, 0.95, 26)
lantern((DECK - 0.36, HALF - 0.36, 0.0), 30, None, 1.05, 22)

# Bed --------------------------------------------------------------------------------------------------------------------
BED = (2.72, 1.36, 4.32, 3.36)
bx0, by0, bx1, by1 = BED
for u, y in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
    log((u, y, 0), (u, y, 2.22), 0.043, seed=int(u * 7 + y))
for a, b in (((bx0, by0), (bx1, by0)), ((bx0, by1), (bx1, by1)), ((bx0, by0), (bx0, by1)), ((bx1, by0), (bx1, by1))):
    log((*a, 0.36), (*b, 0.36), 0.055, seed=2, bend=0.004)
    log((*a, 2.18), (*b, 2.18), 0.026, seed=3, bend=0.004)
for u, y in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
    lashing((u, y, 0.37), (0, 0, 1), 0.056, 5), lashing((u, y, 2.17), (0, 0, 1), 0.05, 3)
for k in range(9):
    log((bx0 + 0.14 + k * 0.165, by1, 0.4), (bx0 + 0.14 + k * 0.165, by1 + 0.01, 1.08), 0.02, seed=k)
log((bx0, by1, 1.1), (bx1, by1, 1.1), 0.036, seed=4, bend=-0.01)
mattress = span(bx0 + 0.07, by0 + 0.06, 0.4, bx1 - 0.07, by1 - 0.06, 0.64, linen, bevel=0.07, segments=4)
spread = drape(1.98, 1.5, (3.52, 2.02, 0.8), [mattress], kilim, frames=34, thickness=0.02, wrinkle=0.04)
for index, u in enumerate((3.16, 3.88)):
    cushion((0.62, 0.42, 0.19), (u, 3.14, 0.81), linen, rot=(32, 0, 5 - 10 * index), puff=0.8, wrinkle=0.016, seed=index)
cushion((0.42, 0.4, 0.16), (3.5, 2.93, 0.84), canvas, rot=(40, 0, 45), puff=0.8, seed=12)
collider(bx0 - 0.05, by0 - 0.1, bx1 + 0.05, HALF)

# Mosquito net: gathered at the posts, sagging overhead -----------------------------------------------------------------------
net = material("sheer_net", (0.86, 0.84, 0.78), 0.9, alpha=0.3)


def surface(rows, columns, point, mat, name="surface"):
    bm = bmesh.new()
    coordinates = bm.loops.layers.uv.new("UVMap")
    grid = [[bm.verts.new(point(j / rows, i / columns)) for i in range(columns + 1)] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(columns):
            face = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for loop, uv in zip(face.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[coordinates].uv = (uv[0] / columns, uv[1] / rows)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 180, keep_uv=True)


def curtain(post, toward, reach):
    post, toward = Vector((*post, 0)), Vector((*toward, 0))
    out = Vector((toward.y, -toward.x, 0))

    def point(v, u):
        z = 2.18 - 2.1 * v
        waist = math.exp(-(((z - 1.08) / 0.42) ** 2)) if z > 1.08 else 1 - 0.32 * (1.08 - z)
        spread_here = reach * (1 - 0.86 * waist) * (1 if z > 1.08 else 1.1)
        fold = 0.03 * math.sin(u * 44 + 2 * math.sin(v * 5)) * (0.35 + 0.65 * v) * (1 - 0.45 * waist)
        return post + toward * (0.05 + u * spread_here) + out * (fold + 0.045) + Vector((0, 0, z - 0.1 * math.sin(math.pi * u) * (1 - v)))

    return surface(44, 72, point, net)


for post, across, reach in (((bx0, by0), (1, 0), 0.78), ((bx1, by0), (-1, 0), 0.78), ((bx0, by0), (0, 1), 0.7), ((bx1, by0), (0, 1), 0.7), ((bx0, by1), (0, -1), 0.7), ((bx1, by1), (0, -1), 0.7)):
    curtain(post, across, reach)
    centre = Vector((*post, 1.08)) + Vector((*across, 0)) * 0.09
    torus(0.062, 0.008, centre, rope, segments=20, sides=6)
surface(24, 24, lambda v, u: Vector((bx0 + (bx1 - bx0) * u, by0 + (by1 - by0) * v, 2.2 - 0.16 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.008 * math.sin(u * 40))), net)

# Bedside stump ------------------------------------------------------------------------------------------------------------------
gnarled([(2.2, 3.02, 0), (2.2, 3.02, 0.25), (2.21, 3.02, 0.5)], [0.25, 0.21, 0.23], bark, sides=30, bumps=0.16, step=0.06, seed=4, tile=0.8)
cylinder(0.232, 0.03, (2.21, 3.02, 0.505), deckwood, segments=40, bevel=0.008)
collider(1.95, 2.75, 2.5, HALF)
scanned("Lantern_01", (2.17, 3.08, 0.52), (0, 0, 25), 1.1, skip=["glass"])
cylinder(0.008, 0.035, (2.17, 3.08, 0.635), flame, segments=10, top=0.002)
light("POINT", (2.17, 3.08, 0.65), 15, (1, 0.6, 0.3), 0.03)
for k in range(2):
    scanned("book_encyclopedia_set_01", (2.32 , 2.93, 0.52 + 0.03 * k), (0, 0, 20), 0.001, only=["book01"])

# Naturalist's desk on the -Y side ----------------------------------------------------------------------------------------------------
DESK_Z = 0.76


def live_edge(u, y, length, depth, z, thickness, mat):
    outline = []
    for k in range(33):
        t = k / 32
        outline.append(((t - 0.5) * length, depth / 2 + 0.02 * noise.noise(Vector((t * 7, y, 0))) + 0.028 * math.sin(t * 5)))
    outline += [(length / 2, -depth / 2), (-length / 2, -depth / 2)]
    return plate(outline[::-1], thickness, Matrix.Translation((u, y, z - thickness / 2)), mat, bevel=0.01)


live_edge(1.42, -3.08, 1.5, 0.66, DESK_Z, 0.055, deckwood)
for u in (0.82, 2.02):
    log((u, -3.3, 0), (u + 0.02, -3.28, DESK_Z - 0.04), 0.035, seed=1), log((u, -2.85, 0), (u - 0.02, -2.88, DESK_Z - 0.04), 0.035, seed=2)
log((0.82, -3.08, 0.2), (2.02, -3.08, 0.2), 0.025, seed=3)
collider(0.6, -HALF, 2.24, -2.72)
scanned("vintage_suitcase", (0.62, 3.05, 0.0), (0, 0, 80), 0.95)
picture((1.36, -2.98, DESK_Z + 0.012), 0.44, 0.3, (0, 0, 1), material("journal", image="journal", rough=0.85), up=(0.12, -1, 0))
journal_board = box((0.46, 0.32, 0.01), (1.36, -2.98, DESK_Z + 0.006), leather, rot=(0, 0, 7), bevel=0.003)
scanned("vintage_binocular", (1.0, -2.95, DESK_Z + 0.035), (0, 0, 55))
scanned("brass_candleholders", (1.88, -3.12, DESK_Z), only=["holder_02"], scale=0.7)
light("POINT", (1.88, -3.12, DESK_Z + 0.36), 10, (1, 0.6, 0.3), 0.03)
for k in range(10):
    scanned("book_encyclopedia_set_01", (1.2, -3.3, DESK_Z), (0, 0, 180), 0.9, only=[f"book{k + 1:02d}"], ratio=0.25)
scanned("seadogs_compass", (1.68, -2.9, DESK_Z), (0, 0, 40), 1.0)
gnarled([(1.42, -2.42, 0), (1.42, -2.42, 0.24), (1.42, -2.42, 0.45)], [0.2, 0.165, 0.19], bark, sides=26, bumps=0.16, step=0.06, seed=9, tile=0.8)
cushion((0.4, 0.4, 0.09), (1.42, -2.42, 0.48), canvas, puff=0.6, seed=7)
collider(1.22, -2.62, 1.62, -2.22)
for k in range(3):
    paper = picture((0.36, -1.5 - 0.42 * k, 1.62 + 0.05 * (k % 2)), 0.3, 0.21, (1, 0, 0.02), material("journal"), up=(0, 0.06 * (k - 1), 1))
    box((0.006, 0.32, 0.23), (0.352, -1.5 - 0.42 * k, 1.62 + 0.05 * (k % 2)), canvas, rot=(-3.4 * (k - 1), 0, 0), bevel=0.001)

# Hammock on the -Y side -----------------------------------------------------------------------------------------------------------------
HEAD, TAIL = Vector((2.42, -3.28, 1.92)), Vector((6.5, -3.2, 1.95))


def hammock(v, u):
    s = 0.17 + 0.66 * v
    spine = HEAD.lerp(TAIL, s)
    sag = 1.42 * (1 - (2 * s - 1) ** 2) ** 0.9
    half = 0.62 * math.sin(math.pi * (0.08 + 0.84 * v)) ** 0.45
    side = (u - 0.5) * 2
    curl = 0.34 * side * side * (1 - 0.3 * math.sin(math.pi * v))
    pleat = 0.014 * math.sin(u * 60) * abs(2 * v - 1) ** 3
    return Vector((spine.x, spine.y + 0.42 + side * half * 0.62, spine.z - sag + curl + pleat))


sling = surface(60, 56, hammock, kilim, "hammock")
for loop in sling.data.uv_layers[0].data:
    loop.uv = (loop.uv[0] * 1.1, loop.uv[1] * 2.6)
thick = sling.modifiers.new("thick", "SOLIDIFY")
thick.thickness = 0.008
for v, anchor in ((0, HEAD), (1, TAIL)):
    for k in range(15):
        edge = hammock(v, k / 14)
        tube([edge, edge.lerp(anchor, 0.5) + Vector((0, 0, -0.02)), anchor], 0.0035, rope, resolution=1, step=3)
    torus(0.03, 0.007, anchor, iron, rot=(90, 0, 0), segments=20, sides=8)
tube([HEAD, (2.3, -3.5, 2.02)], 0.011, rope, resolution=2, smooth_path=False), tube([TAIL, (DEPTH, -3.5, 2.05)], 0.011, rope, resolution=2, smooth_path=False)
lashing((2.3, -3.5, 2.02), (0, 0, 1), 0.112, 5), lashing((DEPTH, -3.5, 2.05), (0, 0, 1), 0.112, 5)


def lay_in_hammock(pillow, v, clearance=0.014):
    """Bend a flat pillow to the cloth, so it sinks into the curve and never through it."""
    step = 1e-3
    along = (hammock(v + step, 0.5) - hammock(v - step, 0.5)).length / (2 * step)
    across = (hammock(v, 0.5 + step) - hammock(v, 0.5 - step)).length / (2 * step)
    floor = min(vertex.co.z for vertex in pillow.data.vertices)
    for vertex in pillow.data.vertices:
        a, b = v + vertex.co.x / along, 0.5 + vertex.co.y / across
        normal = (hammock(a + step, b) - hammock(a - step, b)).cross(hammock(a, b + step) - hammock(a, b - step)).normalized()
        vertex.co = hammock(a, b) + normal * (vertex.co.z - floor + clearance)


pillow = cushion((0.36, 0.46, 0.15), (0, 0, 0), linen, puff=0.7, seed=5, wrinkle=0.005)
lay_in_hammock(pillow, 0.2)
collider(3.1, -HALF, 5.9, -2.42)

# Round braided mat, slab table and floor cushions -----------------------------------------------------------------------------------------------
MAT = (4.75, -0.75)
ridges = [(0, 0.006)]
for k in range(31):
    r = 0.02 + k * 0.038
    ridges += [(r + 0.004, 0.006), (r + 0.012, 0.016), (r + 0.026, 0.017), (r + 0.034, 0.007)]
chop(lathe(ridges + [(1.2, 0)], (*MAT, 0.008), rope, segments=96, smooth=60), (*MAT, 0), (0, 0, 1), 6)
gnarled([(*MAT, 0.01), (*MAT, 0.17), (*MAT, 0.33)], [0.24, 0.19, 0.27], bark, sides=30, bumps=0.2, step=0.05, seed=11, tile=0.8)
slab = [((0.44 + 0.045 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 1)))) * math.cos(t), (0.38 + 0.05 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 7)))) * math.sin(t)) for t in (k / 64 * math.tau for k in range(64))]
plate(slab, 0.055, Matrix.Translation((*MAT, 0.355)), deckwood, bevel=0.012)
collider(MAT[0] - 0.4, MAT[1] - 0.35, MAT[0] + 0.4, MAT[1] + 0.35)
top = 0.383
scanned("brass_goblets", (MAT[0] + 0.12, MAT[1] - 0.1, top), scale=0.8)
scanned("lambis_shell", (MAT[0] - 0.22, MAT[1] + 0.12, top), (0, 0, 130), 1.0)
scanned("brass_candleholders", (MAT[0] - 0.05, MAT[1] + 0.02, top), only=["holder_02"], scale=0.6)
light("POINT", (MAT[0] - 0.05, MAT[1] + 0.02, top + 0.3), 9, (1, 0.6, 0.3), 0.03)
cushion((0.56, 0.56, 0.17), (MAT[0] - 0.15, MAT[1] + 0.86, 0.1), leather, rot=(0, 0, 12), puff=0.6, seed=2)
cushion((0.56, 0.56, 0.17), (MAT[0] + 0.88, MAT[1] + 0.2, 0.1), kilim, rot=(0, 0, 70), puff=0.6, seed=3)

# Baskets and pots -------------------------------------------------------------------------------------------------------------------------------------
scanned("wicker_basket_01", (5.1, 3.05, 0), (0, 0, 15), 1.7)
scanned("wicker_basket_02", (5.72, 3.02, 0), (0, 0, -30), 1.6)
collider(4.75, 2.7, 6.0, HALF)
soil = material("pottingsoil", scan="forest_ground_06", tile=0.45, bump=1.6, tint=(0.42, 0.34, 0.28))


def earth(at, radius, rim):
    """A crumbly mound that meets the inside of a pot."""
    rings, vertices, faces = 9, [], []
    for j in range(rings + 1):
        for k in range(36):
            r, t = radius * j / rings, k / 36 * math.tau
            spot = Vector((r * math.cos(t), r * math.sin(t), 0))
            vertices.append(Vector(at) + spot + Vector((0, 0, rim + 0.022 * (1 - (j / rings) ** 2) + 0.007 * noise.noise(spot * 45 + Vector(at)))))
    faces = [(j * 36 + k, (j + 1) * 36 + k, (j + 1) * 36 + (k + 1) % 36, j * 36 + (k + 1) % 36) for j in range(rings) for k in range(36)]
    mesh_object("earth", vertices, faces, [(v.x, v.y) for v in vertices], soil)


for at, size in (((6.22, 2.88, 0), 1.6), ((0.72, -1.05, 0), 1.35), ((0.68, 1.1, 0), 1.2)):
    scanned("planter_pot_clay", at, (0, 0, 40), size)
    earth(at, 0.124 * size, 0.177 * size)
    collider(at[0] - 0.2, at[1] - 0.2, at[0] + 0.2, at[1] + 0.2)
rope_coil((DECK - 0.55, -HALF + 0.5, 0), 0.2, 0.016)

# Door ------------------------------------------------------------------------------------------------------------------------------------------------------
before = set(bpy.data.objects)
for k in range(5):
    y0 = -0.455 + k * 0.182
    span(-0.041, y0 + 0.0015, 0.008, -0.006, y0 + 0.1805, 2.095, deckwood, bevel=0.005)
for z in (0.3, 1.05, 1.8):
    box((0.03, 0.86, 0.12), (0.009, 0, z), deckwood, bevel=0.008)
    studs([(0.024, y, z + d) for y in (-0.37, -0.19, 0, 0.19, 0.37) for d in (-0.03, 0.03)], (1, 0, 0), 0.008, iron, sides=8)
for a, b in ((0.36, 0.99), (1.11, 1.74)):
    length = math.hypot(b - a, 0.74)
    box((0.028, length, 0.1), (0.008, 0, (a + b) / 2), deckwood, rot=(math.degrees(math.atan2(b - a, 0.74)), 0, 0), bevel=0.008)
tube([(0.02, 0.37, 1.18), (0.075, 0.372, 1.12), (0.08, 0.37, 1.0), (0.02, 0.37, 0.92)], 0.012, rope)
leaf = [o for o in bpy.data.objects if o not in before]
door = join_leaf(leaf, "door_209_inner", (0, -0.455, 0))

for obj in [o for o in bpy.data.objects if o.type == "MESH" and max(o.dimensions) < 0.0015]:
    bpy.data.objects.remove(obj)

storm_light()
finish(
    "treehouse",
    [door, gate],
    root=Matrix.Translation((-1.35, -6, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    groups=("lamps", "window", "storm"),
    detail=(("rope|logend", 2.2),),
    views=[((0.5, 0.1, 1.64), (9, -0.3, 1.5)), ((8.6, 0.6, 1.64), (0, 0, 1.7)), ((5.6, -1.9, 1.64), (2.6, 2.9, 1.0)), ((4.6, -1.7, 0.5), (3.4, -2.85, 0.8)), ((4.5, -1.75, 1.64), (3.3, -2.9, 0.8)), ((5.3, 1.6, 1.3), (6.2, 2.9, 0.3)), ((7.4, 1.2, 1.64), (9.2, 2.3, 0.6))],
)
