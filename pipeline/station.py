"""The bathroom at the far end of the rope bridge: a round bamboo house built about a living tree, with a copper bath under the
windows, a rain shower, orchids, and fungi that glow once the lamps are out. Angles run anticlockwise from its doorway, which faces the bridge."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from crossing import CROWN_Z, EAVE, EAVE_Z, END, FACING, HUB, PLATFORM, SAG, START, STATION, TREEHOUSE, WALL, hub_path, hub_radii
from mathutils.bvhtree import BVHTree
from bath import GLASS, HEAD, TUB, finishes, folded, paper, pegs, rolled, screen, shower, toilet, tub, vanity
from station_props import *
from storm import storm_light

SIDES = 16
STEP = 360 / SIDES
FLAT = WALL * math.cos(math.pi / SIDES)
CHORD = 2 * WALL * math.sin(math.pi / SIDES)
SILL, LINTEL = 0.98, 2.08
WINDOWS = (2, 3, 6, 7, 12)
ORCHIDS, VANITY, BATH, SHOWER, PEGS, CLOSET, SHELVES = (STEP * k for k in (2.5, 4.5, 6.5, 8.85, 10, 12, 14.5))
SCREENS = (247, 293)

reset()
rng = random.Random(101)
deckwood = material("deckwood", scan="deckwood", tile=1.7, mapping="grain", bump=1.3)
wet = material("wetdeck", scan="deckwood", tile=1.7, mapping="grain", bump=1.2)
polewood = material("polewood", scan="polewood", tile=0.7, bump=1.5)
bark = material("foxfire", scan="bark_brown_02", tile=2.4, mapping="world", bump=1.5)
log_bark = material("mossbark", scan="mossbark", tile=0.9, mapping="world", bump=1.4)
reed = material("reed", scan="reed", tile=1.6, mapping="world", bump=1.4)
straw = material("straw", (0.36, 0.27, 0.13), 0.9)
bamboo = material("bamboowall", scan="bamboo_wall", tile=1.5, bump=1.2)
cane = material("cane", (0.48, 0.34, 0.16), 0.42)
rope = material("rope", scan="hessian_230", tile=0.12)
flame = material("oil_flame", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.16), power=18)
iron = material("blackiron", (0.02, 0.02, 0.022), 0.5, 0.7)
brass = material("brass", (0.6, 0.4, 0.16), 0.32, 1)
china = material("porcelain", (0.82, 0.8, 0.74), 0.2)
gap = material("shadowgap", (0.008, 0.007, 0.006), 0.95)
soil = material("pottingsoil", scan="forest_ground_06", tile=0.45, bump=1.6, tint=(0.42, 0.34, 0.28))
moss = material("mosscarpet", scan="mossy_rock", tile=0.5, bump=1.6, tint=(0.75, 1.0, 0.55))
terracotta = material("terracotta", (0.42, 0.17, 0.08), 0.85)
stem = material("orchidstem", (0.10, 0.17, 0.045), 0.5)
strap = material("orchidleaf", (0.045, 0.105, 0.025), 0.36)
rubber = material("flex", (0.03, 0.02, 0.015), 0.6)
glass = material("glass_tank", (0.8, 0.95, 0.9), 0.04, alpha=0.12)
pane = material("lantern_pane", (0.9, 0.6, 0.3), 0.5, glow=(1.0, 0.47, 0.14), power=4.2)
cap = material("glow_cap", (0.55, 0.62, 0.42), 0.35, glow=(0.16, 1.0, 0.36), power=1.6)
stalk = material("glow_stalk", (0.5, 0.55, 0.4), 0.45, glow=(0.12, 0.9, 0.4), power=0.35)
cap["group"] = stalk["group"] = "glow"
WARM, SPORE = (1, 0.66, 0.38), (0.2, 1.0, 0.46)


def pol(r, angle, z=0.0):
    t = math.radians(angle)
    return Vector((r * math.cos(t), r * math.sin(t), z))


def wall_frame(angle, r, z=0.0):
    """X runs along the wall to the right of someone facing it, -Y points into the room."""
    return Matrix.Translation(pol(r, angle, z)) @ Matrix.Rotation(math.radians(angle - 90), 4, "Z")


def roof(r):
    return CROWN_Z - (CROWN_Z - EAVE_Z) * (r - 1.0) / (EAVE - 1.0)


def within(frame, make):
    """Whatever `make` builds about the origin, moved into `frame`."""
    before = set(bpy.data.objects)
    made = make()
    bpy.context.view_layer.update()
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = frame @ obj.matrix_world
    return made


def log(a, b, radius, mat=None, seed=0, sides=12, bend=0.015):
    a, b = Vector(a), Vector(b)
    sway = (b - a).orthogonal().normalized() * (b - a).length * bend * (1 if seed % 2 else -1)
    return gnarled([a, a.lerp(b, 0.5) + sway, b], [radius, radius * 0.95, radius * 0.9], mat or polewood, sides=sides, bumps=0.07, step=0.24, seed=seed * 3.7, tile=0.5, name="log")


def lashing(at, axis, radius, turns=5):
    frame = Matrix.Translation(at) @ Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return tube([frame @ Vector((radius * math.cos(k / 10 * math.tau), radius * math.sin(k / 10 * math.tau), (k / (10 * turns) - 0.5) * turns * 0.02)) for k in range(10 * turns + 1)], 0.0095, rope, resolution=1, smooth_path=False)


def solid(frame, x0, x1, y0, y1):
    """Colliders are square to the hotel and the furniture is not, so each piece stands on a grid of small ones."""
    columns, rows = max(1, math.ceil((x1 - x0) / 0.2)), max(1, math.ceil((y1 - y0) / 0.2))
    for i in range(columns):
        for j in range(rows):
            p = frame @ Vector((x0 + (x1 - x0) * (i + 0.5) / columns, y0 + (y1 - y0) * (j + 0.5) / rows, 0))
            collider(p.x - 0.1, p.y - 0.1, p.x + 0.1, p.y + 0.1)


# The tree --------------------------------------------------------------------------------------------------------------
trunk = gnarled(hub_path(), hub_radii(), bark, sides=26, flutes=0.13, bumps=0.1, step=0.55, seed=45, tile=2, keep=lambda p: HUB.z - 0.35 < p.z < HUB.z + 5.0)
trunk.matrix_world = STATION.inverted() @ trunk.matrix_world
bpy.context.view_layer.update()
skin = BVHTree.FromPolygons([trunk.matrix_world @ v.co for v in trunk.data.vertices], [p.vertices[:] for p in trunk.data.polygons])


def on_bark(angle, z):
    """Where the bark is, seen from `angle`, and which way it faces."""
    spot, normal, *_ = skin.ray_cast(pol(2.2, angle, z), -pol(1, angle))
    return spot, normal if normal.dot(pol(1, angle)) > 0 else -normal


for k in range(7):
    start, wind, thick = rng.uniform(0, 360), rng.uniform(-70, 70), rng.uniform(0.012, 0.035)
    path = []
    for j in range(15):
        spot, normal = on_bark(start + wind * j / 14 + 9 * math.sin(j * 1.3 + k), 0.02 + 4.5 * j / 14)
        path.append(spot + normal * thick * 0.6)
    tube(path, thick, log_bark, resolution=2)

# Floor -------------------------------------------------------------------------------------------------------------------
HOLE = 1.1


def board(x, width, y0, y1, mat):
    if y1 - y0 > 0.04:
        lift = rng.uniform(-0.003, 0.002)
        span(x, y0, -0.045 + lift, x + width, y1, lift, mat, rot=(0, rng.uniform(-0.3, 0.3), 0), bevel=0.005)


x = -PLATFORM + 0.03
while x < PLATFORM - 0.1:
    width = rng.uniform(0.15, 0.21)
    middle = x + width / 2
    edge = math.sqrt(max(0, PLATFORM**2 - max(abs(x), abs(x + width)) ** 2))
    dry = math.sqrt(max(0, (WALL + 0.12) ** 2 - middle**2))
    hole = math.sqrt(max(0, HOLE**2 - middle**2))
    for side in (-1, 1):
        for a, b, mat in ((hole + 0.002, dry - 0.002, deckwood), (max(dry, hole) + 0.002, edge, wet)):
            board(x, width, *sorted((side * a, side * b)), mat) if b > a else None
    x += width + 0.007
lathe([(HOLE - 0.02, -0.09), (WALL + 0.05, -0.09)], (0, 0, 0), gap, segments=48)
chop(torus(HOLE + 0.02, 0.035, (0, 0, 0.012), rope, segments=72, sides=10), (0, 0, 0), (0, 0, 1), 6)
for k in range(12):
    t = k * 30 + 7
    log(pol(1.0, t, -0.2), pol(PLATFORM, t, -0.17), 0.075, seed=k, bend=0)
    log(pol(0.75, t, -2.5), pol(PLATFORM - 0.5, t, -0.24), 0.07, seed=k + 5)
torus(PLATFORM - 0.03, 0.06, (0, 0, -0.1), polewood, segments=72, sides=10)

lathe([(0.7, 0.05), (0.95, 0.03), (HOLE - 0.03, -0.02), (HOLE + 0.03, -0.08)], (0, 0, 0), moss, segments=64, smooth=80)

# Rail round the outside ----------------------------------------------------------------------------------------------------
RAIL = PLATFORM - 0.1
posts = [7.6 + (360 - 15.2) * k / 18 for k in range(19)]
for k, t in enumerate(posts):
    log(pol(RAIL, t, -0.15), pol(RAIL, t, 1.08), 0.045, log_bark if k % 3 == 1 else polewood, seed=k)
for a, b in zip(posts, posts[1:]):
    log(pol(RAIL, a, 1.03), pol(RAIL, b, 1.03), 0.04, wet, seed=int(a), bend=0.006)
    log(pol(RAIL, a, 0.14), pol(RAIL, b, 0.14), 0.028, seed=int(b), bend=0.006)
    low, high = [[pol(RAIL, a, z).lerp(pol(RAIL, b, z), k / 5) for k in range(6)] for z in (0.15, 1.01)]
    for k in range(5):
        for p, q in ((low[k], high[k + 1]), (high[k], low[k + 1])):
            tube([p, p.lerp(q, 0.5) - Vector((0, 0, 0.01)), q], 0.0075, rope, resolution=1, step=3)

# Walls -----------------------------------------------------------------------------------------------------------------------
TOP = roof(WALL) - 0.05
for k in range(SIDES):
    t = (k + 0.5) * STEP
    log(pol(WALL, t, -0.12), pol(WALL, t, TOP + 0.02), 0.075, seed=k)
    lashing(pol(WALL, t, TOP - 0.12), (0, 0, 1), 0.086)
    log(pol(WALL, t, TOP), pol(WALL, t + STEP, TOP), 0.06, seed=k, bend=0.004)
    log(pol(1.03, t, roof(1.03) - 0.09), pol(EAVE - 0.06, t, roof(EAVE - 0.06) - 0.09), 0.05, seed=k + 3, bend=0.004)
for k in range(SIDES):
    frame, half = wall_frame(k * STEP, FLAT), CHORD / 2 - 0.02
    pieces = [(LINTEL + 0.1, TOP)] if k == 0 else [(0, SILL), (LINTEL, TOP)] if k in WINDOWS else [(0, TOP)]

    def dress():
        for low, high in pieces:
            span(-half, -0.016, low, half, 0.016, high, bamboo, bevel=0)
            for z in [low + 0.06, high - 0.06] + ([low + (high - low) / 2] if high - low > 1.5 else []):
                for y in (-0.034, 0.034):
                    tube([(-half, y, z), (0, y, z + 0.005), (half, y, z)], 0.015, cane, resolution=3)
                for x in (-0.38, 0, 0.38):
                    lashing((x, 0, z), (1, 0, 0), 0.056, 2)
        if k in WINDOWS:
            for z in (SILL, LINTEL):
                box((CHORD - 0.1, 0.13, 0.045), (0, 0, z), deckwood, bevel=0.008)
            box((0.05, 0.05, LINTEL - SILL), (0, 0.02, (SILL + LINTEL) / 2), polewood, bevel=0.008)
        if k == 0:
            box((CHORD - 0.1, 0.15, 0.08), (0, 0, LINTEL + 0.08), deckwood, bevel=0.01)

    within(frame, dress)

# Roof ---------------------------------------------------------------------------------------------------------------------------
for k in range(15):
    r = 1.15 + k * 0.235
    torus(r, 0.013, (0, 0, roof(r) - 0.035), cane, segments=64, sides=6)


def cone(profile):
    """Thatch laid so that its straw runs down the slope all the way round."""
    segments, tile, vertices, uvs, faces, run = 72, 1.6, [], [], [], 0.0
    around = math.tau * sum(r for r, _ in profile) / len(profile)
    for j, (r, z) in enumerate(profile):
        run += math.hypot(r - profile[j - 1][0], z - profile[j - 1][1]) if j else 0
        for k in range(segments + 1):
            vertices.append(pol(r, 360 * k / segments, z)), uvs.append((k / segments * round(around / tile), run / tile))
    for j in range(len(profile) - 1):
        for k in range(segments):
            a = j * (segments + 1) + k
            faces.append((a, a + 1, a + segments + 2, a + segments + 1))
    mesh_object("thatch", vertices, faces, uvs, reed, 60)


cone([(r, roof(r)) for r in (0.93, 1.9, 2.8, 3.7, EAVE)])
cone([(0.42, roof(0.93) + 0.20), (0.70, roof(0.93) + 0.10), (0.96, roof(0.96) + 0.004)])
for tier in range(5):
    low, high = EAVE + 0.06 - tier * 0.74, EAVE - 0.86 - tier * 0.74
    high = max(high, 0.9)
    cone([(low, roof(low) + 0.02), (low + 0.02, roof(low) + 0.17), ((low + high) / 2, (roof(low) + roof(high)) / 2 + 0.24), (high, roof(high) + 0.26)])


def fringe(count, where):
    bm = bmesh.new()
    for _ in range(count):
        root, heading, length = where()
        across = heading.orthogonal().normalized()
        other, radius = heading.cross(across), rng.uniform(0.0018, 0.0036)
        base = [bm.verts.new(root + (across * math.cos(t) + other * math.sin(t)) * radius) for t in (0, 2.09, 4.19)]
        tip = bm.verts.new(root + heading * length - Vector((0, 0, length * rng.uniform(0, 0.25))))
        for k in range(3):
            bm.faces.new((base[k], base[(k + 1) % 3], tip))
    mesh = bpy.data.meshes.new("fringe")
    bm.to_mesh(mesh)
    bm.free()
    from kit import _link

    _link("fringe", mesh, Matrix(), straw, None)["probe"] = True


def eave_straw():
    t, tier = rng.uniform(0, 360), rng.choice((0, 0, 0, 1, 2, 3, 4))
    r = EAVE + 0.05 - tier * 0.74
    return pol(r, t, roof(r) + rng.uniform(0.03, 0.16)), (pol(1, t + rng.uniform(-12, 12)) - Vector((0, 0, 0.85 + rng.uniform(0, 0.4)))).normalized(), rng.uniform(0.1, 0.3)


def ceiling_straw():
    r, t = rng.uniform(1.1, WALL), rng.uniform(0, 360)
    return pol(r, t, roof(r) - 0.004), (pol(1, t + rng.uniform(-40, 40)) - Vector((0, 0, 0.9))).normalized(), rng.uniform(0.04, 0.12)


fringe(5200, eave_straw), fringe(1700, ceiling_straw)

# Lanterns ---------------------------------------------------------------------------------------------------------------------------
for t, r, z, turn in ((58, 2.05, 2.02, 20), (122, 2.25, 2.0, 40), (172, 2.3, 2.02, 10), (262, 2.05, 1.95, 60), (318, 2.2, 2.05, 5)):
    at = pol(r, t, z)
    scanned("wooden_lantern_01", at, (0, 0, turn), 0.9)
    tube([at + Vector((0, 0, 0.46)), pol(r, t, roof(r) - 0.12)], 0.006, rope, resolution=1, smooth_path=False)
    centre = at + Vector((0, 0, 0.17))
    for k in range(4):
        out = pol(1, turn + 90 * k)
        picture(centre + out * 0.087, 0.09, 0.243, out, pane)
        light("POINT", centre + out * 0.19, 9, WARM, 0.05)
    light("POINT", centre, 15, WARM, 0.09)

# By the door: the switch -----------------------------------------------------------------------------------------
DOORSIDE = wall_frame(STEP, FLAT - 0.055)


def switch():
    span(-0.13, -0.022, 1.2, 0.13, 0.0, 1.55, deckwood, bevel=0.006)
    cylinder(0.075, 0.012, (0, -0.028, 1.375), china, rot=(90, 0, 0), segments=36)
    for z in (1.325, 1.425):
        for x in (-0.018, 0.018):
            box((0.004, 0.026, 0.024), (x, -0.044, z), brass, bevel=0.001)
    for x in (-0.1, 0.1):
        for z in (1.23, 1.52):
            sphere(0.006, (x, -0.023, z), brass, segments=10)


within(DOORSIDE, switch)
pivot = DOORSIDE @ Vector((0, -0.05, 1.32))
lever = within(DOORSIDE, lambda: [box((0.022, 0.006, 0.13), (0, -0.05, 1.385), brass, bevel=0.002), cylinder(0.011, 0.06, (0, -0.05, 1.475), material("ebonite", (0.02, 0.012, 0.01), 0.3), segments=18, top=0.014)])
for piece in lever:
    piece["probe"] = True
tube([DOORSIDE @ Vector((0, -0.02, 1.55)), DOORSIDE @ Vector((0.01, -0.02, 3.1))], 0.005, rubber, resolution=1, smooth_path=False)


def bench(length, depth, height, thickness=0.05):
    span(-length / 2, -depth / 2, height - thickness, length / 2, depth / 2, height, deckwood, bevel=0.01)
    for x in (-length / 2 + 0.1, length / 2 - 0.1):
        for y in (-depth / 2 + 0.06, depth / 2 - 0.06):
            log((x, y, 0), (x, y, height - thickness), 0.03, seed=int(x * 9 + y * 7))
        log((x, -depth / 2 + 0.06, 0.2), (x, depth / 2 - 0.06, 0.2), 0.022, seed=3)
    log((-length / 2 + 0.1, depth / 2 - 0.06, 0.2), (length / 2 - 0.1, depth / 2 - 0.06, 0.2), 0.022, seed=4)


def pot(at, size):
    at = Vector(at)
    lathe([(0, 0), (0.6 * size, 0), (0.92 * size, 1.4 * size), (1.0 * size, 1.42 * size), (1.02 * size, 1.75 * size), (0.92 * size, 1.75 * size), (0.88 * size, 1.5 * size)], at, terracotta, segments=32, smooth=40)
    sphere(0.9 * size, at + Vector((0, 0, 1.46 * size)), moss, scale=(1, 1, 0.22), segments=24)
    return at + Vector((0, 0, 1.6 * size))


# Orchids in the window -----------------------------------------------------------------------------------------------------------------------
frame = wall_frame(ORCHIDS, 2.78)
INTO = frame.to_3x3() @ Vector((0, -1, 0))
within(frame, lambda: bench(1.9, 0.42, 0.78))
solid(frame, -0.95, 0.95, -0.21, 0.5)
for x, y, size, kind, height, blooms, bloom in ((-0.78, 0.02, 0.062, "o_slip", 0.34, 2, 0.13), (-0.46, 0.06, 0.07, "o_bee", 0.44, 4, 0.085), (-0.12, -0.02, 0.06, "o_drac", 0.33, 3, 0.10), (0.2, 0.06, 0.072, "o_gold", 0.46, 5, 0.08), (0.52, 0.0, 0.062, "o_vamp", 0.32, 3, 0.09), (0.8, 0.05, 0.066, "o_red", 0.42, 4, 0.08)):
    top = pot(frame @ Vector((x, y, 0.78)), size)
    spray(rng, kind, top, INTO + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0)), height, blooms, bloom, stem, strap)
for x, kind, size, drop in ((-0.55, "o_pink", 0.40, 0.42), (0.5, "o_mauve", 0.36, 0.36)):
    hook = frame @ Vector((x, 0.08, 2.3))
    slab = hook - Vector((0, 0, drop + 0.22))
    tube([hook + Vector((0, 0, roof(2.75) - 2.42)), slab + Vector((0, 0, 0.17))], 0.0025, iron, resolution=1, smooth_path=False)
    within(facing(slab, INTO), lambda: gnarled([(0, 0.03, -0.2), (0.01, 0.03, 0), (0, 0.03, 0.18)], [0.055, 0.07, 0.05], log_bark, sides=14, bumps=0.3, step=0.05, seed=size, tile=0.5))
    brought(kind, facing(slab + INTO * 0.12 - Vector((0, 0, size * 0.62)), INTO), size, 0.45)
    for k in range(5):
        blade = blade_leaf(rng, rng.uniform(0.2, 0.3), 0.055, strap, droop=0.8, tears=0, name="strap")
        blade.matrix_world = Matrix.Translation(slab + INTO * 0.04) @ Matrix.Rotation(math.atan2(INTO.y, INTO.x) + rng.uniform(-1.2, 1.2), 4, "Z") @ blade.matrix_world
scanned("watering_can_metal_01", frame @ Vector((0.45, -0.02, 0)), (0, 0, 130), 1.0)

# To wash in ------------------------------------------------------------------------------------------------------------------
c = finishes()
vanity_frame = frame = wall_frame(VANITY, 2.84)
within(frame, lambda: vanity(c, rng))
within(frame, lambda: [log((x, y, 0), (x * 0.97, y, 0.76), 0.036, seed=int(x * 9 + y * 7)) for x in (-0.68, 0.68) for y in (-0.16, 0.2)])
solid(frame, -0.82, 0.82, -0.27, 0.4)
scanned("wicker_basket_01", frame @ Vector((0.40, 0.05, 0)), (0, 0, 20), 0.9)
for k in range(5):
    within(frame @ Matrix.Translation((0.40 + 0.075 * math.cos(k * 1.26), 0.05 + 0.075 * math.sin(k * 1.26), 0.24)), lambda: rolled((0, 0, 0), 0.30, 0.050, c["terry" if k % 2 else "sage"], (74, 0, k * 72)))
top = pot(frame @ Vector((-0.40, -0.10, 0.80)), 0.045)
spray(rng, "o_red", top, frame.to_3x3() @ Vector((0.3, -1, 0)), 0.30, 3, 0.07, stem, strap)

bath_frame = wall_frame(BATH, 2.45)
within(bath_frame, lambda: tub(c, rng))
solid(bath_frame, -0.82, 0.82, -0.38, 0.6)
stool = bath_frame @ Vector((1.02, -0.20, 0))
scanned("wooden_stool_01", stool, (0, 0, BATH), 0.95)
within(Matrix.Translation(stool + Vector((0, 0, 0.44))) @ Matrix.Rotation(math.radians(BATH - 60), 4, "Z"), lambda: folded((0, 0, 0), (0.25, 0.25), c["terry"], 3, rng))
collider(stool.x - 0.16, stool.y - 0.16, stool.x + 0.16, stool.y + 0.16)

shower_frame = wall_frame(SHOWER, 2.60)
within(shower_frame, lambda: shower(c, rng))
within(wall_frame(PEGS, FLAT - 0.06), lambda: pegs(c, rng))
solid(wall_frame(PEGS, FLAT), -0.45, 0.5, -0.12, 0.2)

frame = wall_frame(CLOSET, 2.70)
chain, pull = within(frame, lambda: toilet(c, FLAT - 2.70 - 0.05))
pull = frame @ pull
solid(frame, -0.22, 0.22, -0.30, 0.5)
for angle in SCREENS:
    beside = Matrix.Translation(pol(2.62, angle)) @ Matrix.Rotation(math.radians(angle), 4, "Z")
    within(beside, lambda: screen(1.06, 1.72, c, log))
    solid(beside, -0.56, 0.56, -0.05, 0.05)
beside = Matrix.Translation(pol(2.62, SCREENS[1])) @ Matrix.Rotation(math.radians(SCREENS[1]), 4, "Z")


def holder():
    for x in (-0.075, 0.075):
        box((0.018, 0.10, 0.03), (x, -0.085, 0.74), c["teak"], bevel=0.004)
    cylinder(0.010, 0.17, (0, -0.115, 0.74), c["cane"], rot=(0, 90, 0), segments=16)
    paper((0, -0.115, 0.74 - 0.010), c)
    quad([(-0.05, -0.171, 0.73), (0.05, -0.171, 0.73), (0.05, -0.168, 0.61), (-0.05, -0.168, 0.61)], c["paper"], "loosesheet")


within(beside, holder)
side = frame @ Vector((-0.60, 0.15, 0))
scanned("wooden_stool_02", side, (0, 0, 40), 0.8)
bpy.context.view_layer.update()
rest = max((o.matrix_world @ Vector(v)).z for o in bpy.data.objects if o.type == "MESH" and "wooden_stool_02" in o.name for v in o.bound_box)
for k, (dx, dy) in enumerate(((0.07, 0.0), (-0.06, 0.04), (0.0, -0.075))):
    paper(side + Vector((dx, dy, rest + 0.05)), c, (0, 0, 0))
collider(side.x - 0.17, side.y - 0.17, side.x + 0.17, side.y + 0.17)
for angle, reach, size in ((240, 2.72, 1.1), (283, 2.98, 0.9)):
    spot = pol(reach, angle, 0)
    lathe([(0, 0), (0.10, 0), (0.135, 0.2), (0.142, 0.22), (0.125, 0.22), (0.118, 0.18), (0, 0.17)], spot, terracotta, segments=40, smooth=40)
    sphere(0.118, spot + Vector((0, 0, 0.175)), soil, scale=(1, 1, 0.2), segments=24)
    for k in range(3):
        for piece in scanned("fern_02", spot + Vector((0, 0, 0.18)), (0, 0, k * 120 + angle), 1.0, only=["fern_02_b"]):
            piece.matrix_world = Matrix.Translation(spot + Vector((0, 0, 0.18))) @ Matrix.Scale(size, 4) @ Matrix.Translation(-spot - Vector((0, 0, 0.18))) @ piece.matrix_world
    collider(spot.x - 0.13, spot.y - 0.13, spot.x + 0.13, spot.y + 0.13)

# Shelves over a rotting log ------------------------------------------------------------------------------------------------------------------------------------
frame = wall_frame(SHELVES, 2.93)
shelf = lambda x, y, z: frame @ Vector((x, y, z))


def shelving():
    for z in (0.72, 1.16, 1.6):
        span(-0.84, -0.15, z - 0.03, 0.84, 0.15, z, deckwood, bevel=0.006)
    for x in (-0.78, 0.78):
        for y in (-0.12, 0.12):
            log((x, y, 0), (x, y, 1.75), 0.024, seed=int(x * 7 + y * 30))


within(frame, shelving)
solid(frame, -0.84, 0.84, -0.17, 0.3)
for x, z, count, mat in ((-0.56, 0.72, 5, "terry"), (-0.20, 0.72, 4, "sage"), (-0.52, 1.16, 4, "waffle")):
    within(frame @ Matrix.Translation((x, 0, z)), lambda: folded((0, 0, 0), (0.30, 0.24), c[mat], count, rng))
for z, count in ((0.785, 4), (0.885, 3)):
    for k in range(count):
        within(frame, lambda: rolled((0.24 + 0.122 * k + (0.061 if count == 3 else 0), 0.0, z), 0.24, 0.058, c["terry"], (0, k * 40, 0)))
snowy = c["waffle"]
liquids = [material(f"bathsalt_{k}", colour, 0.8) for k, colour in enumerate(((0.78, 0.74, 0.66), (0.62, 0.36, 0.34), (0.36, 0.44, 0.27)))]
jar_glass = material("glass_jar", (0.85, 0.95, 0.9), 0.04, alpha=0.12)
for k in range(5):
    x, level = (-0.10 + 0.16 * k, 1.16) if k < 3 else (-0.66 + 0.17 * (k - 3), 1.6)
    r, tall, at = rng.uniform(0.04, 0.055), rng.uniform(0.13, 0.2), shelf(x, rng.uniform(-0.03, 0.03), level)
    lathe([(r, 0.0), (r, tall), (r * 0.8, tall + 0.015)], at, jar_glass, segments=28, smooth=60)
    cylinder(r * 0.93, tall * 0.72, at + Vector((0, 0, tall * 0.37 + 0.004)), liquids[k % 3], segments=28, bevel=0.002)
    cylinder(r * 0.84, 0.03, at + Vector((0, 0, tall + 0.022)), cane, segments=24)
    picture(at + frame.to_3x3() @ Vector((0, -r - 0.001, 0)) + Vector((0, 0, tall * 0.42)), r * 1.1, 0.035, frame.to_3x3() @ Vector((0, -1, 0)), c["label"])
scanned("wicker_basket_02", shelf(0.56, 0.0, 1.16), (0, 0, SHELVES - 90), 0.8)
scanned("brass_vase_03", shelf(0.1, 0.0, 1.6), (0, 0, 0), 0.7)
scanned("fern_02", shelf(0.5, 0.0, 1.6), (0, 0, 60), 0.7, only=["fern_02_b"])
fallen = within(frame, lambda: gnarled([(-0.7, -0.02, 0.13), (0, 0.02, 0.12), (0.72, -0.03, 0.14)], [0.13, 0.12, 0.1], log_bark, sides=22, bumps=0.25, step=0.05, seed=8, tile=0.7))

# What grows on the bark ------------------------------------------------------------------------------------------------------------------------------------------------
bpy.context.view_layer.update()
rotten = BVHTree.FromPolygons([fallen.matrix_world @ v.co for v in fallen.data.vertices], [p.vertices[:] for p in fallen.data.polygons])


def colony(find, count, spread, size):
    """Caps crowded about the middle of a patch, the biggest at its heart."""
    middle = None
    for k in range(count):
        a, b = rng.gauss(0, spread), rng.gauss(0, spread)
        found = find(a, b)
        if not found or found[0] is None:
            continue
        spot, normal = found
        middle = middle or (spot, normal)
        toadstool(spot, normal, size * rng.uniform(0.45, 1.1) * math.exp(-((a * a + b * b) / (spread * spread)) * 0.2), cap, stalk, rng)
    if middle:
        light("POINT", middle[0] + middle[1] * 0.16 + Vector((0, 0, 0.03)), 0.5, SPORE, 0.08, group="glow")


for t, z, count, spread, size in ((12, 1.25, 12, 0.10, 0.034), (28, 0.45, 9, 0.08, 0.028), (62, 2.0, 11, 0.10, 0.03), (95, 0.8, 13, 0.11, 0.036), (128, 1.6, 10, 0.09, 0.03), (150, 0.35, 9, 0.08, 0.03), (178, 1.15, 14, 0.12, 0.036), (205, 2.2, 10, 0.09, 0.028), (228, 0.7, 12, 0.10, 0.034), (262, 1.5, 12, 0.10, 0.033), (292, 0.4, 9, 0.08, 0.028), (318, 1.9, 11, 0.10, 0.032), (345, 0.75, 11, 0.09, 0.03)):
    colony(lambda a, b: on_bark(t + math.degrees(a / 0.85), z + b), count, spread, size)
for x in (-0.5, -0.1, 0.38):
    def on_log(a, b):
        spot, normal, *_ = rotten.ray_cast(frame @ Vector((x + a, -0.5, 0.17 + b * 0.5)), frame.to_3x3() @ Vector((0, 1, 0)))
        return (spot, normal if normal.dot(INTO) > -2 and normal.dot(frame.to_3x3() @ Vector((0, -1, 0))) > 0 else -normal) if spot else None

    colony(on_log, 9, 0.07, 0.03)
for index, (t, z, size) in enumerate(((45, 1.45, 0.5), (110, 2.15, 0.55), (190, 1.75, 0.5), (245, 1.95, 0.55), (335, 1.35, 0.5), (15, 2.3, 0.55))):
    spot, normal = on_bark(t, z)
    epiphyte(index, spot - normal * 0.01, normal + Vector((0, 0, 0.9)), size * 1.35, index * 1.7)
for k in range(9):
    light("POINT", pol(2.3, k * 40, roof(2.3) - 0.35), 0.55, (0.3, 0.85, 1.0), 0.5, group="glow")

# The parts that move -----------------------------------------------------------------------------------------------------------------------------------------------------
from corridor_door import join_leaf

moving = [join_leaf(chain, "cistern_chain", pull)]
lever = join_leaf(lever, "switch_lever", pivot)
lever["probe"] = True
moving.append(lever)

for obj in [o for o in bpy.data.objects if o.type == "MESH" and max(o.dimensions) < 0.0015]:
    bpy.data.objects.remove(obj)

plan = lambda p: [round(c, 4) for c in STATION @ Vector(p)]
facts = {
    "start": list(START), "end": list(END), "sag": SAG, "hub": list(HUB), "facing": FACING, "wall": FLAT, "roof": [CROWN_Z, (CROWN_Z - EAVE_Z) / (EAVE - 1.0), EAVE],
    "windows": [{"at": plan(wall_frame(k * STEP, FLAT - 0.075) @ Vector((0, 0, LINTEL + 0.02))), "turn": FACING + k * STEP, "wide": round(CHORD - 0.12, 3), "tall": round(LINTEL - SILL + 0.02, 3)} for k in WINDOWS],
    "switch": plan(pivot), "switchTurn": FACING + STEP,
    "bath": {"at": plan(bath_frame @ Vector((0, 0, TUB["level"]))), "turn": FACING + BATH, "size": TUB["surface"]},
    "shower": {"at": plan(shower_frame @ Vector((0, 0, HEAD))), "valve": plan(shower_frame @ Vector((0, 0.5, 1.12))), "floor": 0.065},
    "chain": plan(pull),
    "mirror": {"at": plan(vanity_frame @ Vector(GLASS["at"])), "turn": FACING + VANITY, "radius": GLASS["radius"]},
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "station.facts.json").write_text(json.dumps(facts))

storm_light()
for obj in [o for o in bpy.data.objects if o.type == "LIGHT" and o.get("group") == "storm" or o.get("proxy")]:
    obj.matrix_world = STATION.inverted() @ obj.matrix_world
eye = lambda r, t, z=1.64: pol(r, t, z)
finish(
    "station",
    moving,
    root=TREEHOUSE @ STATION,
    groups=("lamps", "window", "storm", "glow"),
    detail=(("rope", 1.6), ("copperbath|sanitaryware|terry|waffle", 1.4), ("cobble|riverstone", 0.7), ("reed|wetdeck|shadowgap", 0.6)),
    views=[(eye(3.9, 0), (0, 0.3, 1.2)), (eye(1.45, 62), pol(3, 104, 1.1)), (eye(1.5, 110), pol(2.6, 150, 0.7)), (eye(1.5, 165), pol(3, 203, 1.1)), (eye(1.45, 200), pol(3, 226, 1.2)), (eye(1.4, 268), pol(3, 270, 1.1)), (eye(1.6, 345), pol(3, 324, 0.9)), (eye(1.5, 25), pol(3, 58, 1.0)), (pol(2.0, 95, 1.5), pol(2.6, 146, 0.6)), (eye(10, 8, 3), (0, 0, 1.5))],
)
