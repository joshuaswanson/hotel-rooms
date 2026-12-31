"""The last safe room on the street. Doorway at the origin, the boarded window and the blocked exit at +X."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from bake import PREVIEW_ONLY, finish
from corridor_door import join_leaf
from kit import *
from kit import _link
from ruin_plan import CAVE_IN, DEPTH, EXIT_HALF, EXIT_TALL, EXIT_V, HALF, HOLES, PANE, PANEL, PAPERED, TALL, WINDOW, floorboards, hole

ROOT_PLACE = Matrix.Translation((-1.35, -2, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
LAMP = Vector((15.6, 2.9, 5.25))

reset()
rng = random.Random(207)
gap = material("shadowgap", (0.012, 0.011, 0.01), 0.95)
lath = material("lath", scan="weathered_brown_planks", tile=0.9, mapping="grain", bump=1.2)
joist = material("joist", scan="weathered_planks", tile=1.3, mapping="grain", bump=1.2)
paint = material("deadpaint", scan="distressed_painted_planks", tile=1.1, mapping="grain", bump=1.3)
rough = [material(f"scrap{k}", scan=name, tile=size, mapping="grain", bump=1.4) for k, (name, size) in enumerate((("weathered_planks", 1.2), ("wood_planks_grey", 1.6), ("weathered_brown_planks", 1.5), ("wood_peeling_paint_weathered", 0.9)))]
steel = material("dullsteel", (0.3, 0.29, 0.27), 0.5, 0.9)
rust = material("rustiron", (0.12, 0.055, 0.03), 0.8, 0.5)
crumbs = material("crumbs", scan="white_rough_plaster", tile=0.6, bump=1.3)
wool = material("greywool", scan="wool_boucle", tile=0.4, bump=1.4)
FLAMES = []


def flat(outline, matrix, mat, thickness, a0, a1, holes=()):
    """A panel whose picture is stretched over (a0..a1) by the room's height."""
    obj = plate(outline, thickness, matrix, mat, holes=holes, bevel=0)
    mesh = obj.data
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        co = mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = ((co.x - a0) / (a1 - a0), co.y / TALL)
    obj["keep_uv"] = True
    return obj


THICK = 0.024
LEFT = Matrix(((1, 0, 0, 0), (0, 0, -1, HALF + THICK / 2), (0, 1, 0, 0), (0, 0, 0, 1)))
RIGHT = Matrix(((1, 0, 0, 0), (0, 0, -1, -HALF - THICK / 2), (0, 1, 0, 0), (0, 0, 0, 1)))
FAR = Matrix(((0, 0, 1, DEPTH + THICK / 2), (1, 0, 0, -HALF), (0, 1, 0, 0), (0, 0, 0, 1)))
NEAR = Matrix(((0, 0, 1, -THICK / 2), (1, 0, 0, -HALF), (0, 1, 0, 0), (0, 0, 0, 1)))
sheeted = lambda a0, a1: [(a0, 0), (a1, 0), (a1, TALL), (a0, TALL)]
for side, matrix, sign in (("left", LEFT, 1), ("right", RIGHT, -1)):
    for half in (0, 1):
        a0, a1 = PANEL * half, PANEL * (half + 1)
        broken = [spec for spec in HOLES[side] if a0 < spec[0][0] < a1]
        cut = [hole(centre, radius, tag, squash=squash) for centre, radius, tag, squash in broken]
        if side == "left" and half:
            cut.append([(PAPERED[0], PAPERED[2]), (PAPERED[1], PAPERED[2]), (PAPERED[1], PAPERED[3]), (PAPERED[0], PAPERED[3])])
        name = f"ruin{side}{half}"
        flat(sheeted(a0, a1), matrix, material(name, scan=name, bump=1.3), THICK, a0, a1, cut)
        for (cu, cz), radius, _, squash in broken:
            tall = radius * squash * 1.7
            for k in range(round(2 * tall / 0.047)):
                z = cz - tall + 0.047 * k
                if not 0.02 < z < TALL - 0.03 or rng.random() < 0.16:
                    continue
                v = sign * (HALF + THICK + 0.007)
                slip = rng.uniform(-0.8, 0.8)
                box((2.9 * radius, 0.007, 0.034), (cu, v, z), lath, rot=(0, slip, 0), bevel=0.0015)
            for u in (cu - 0.16, cu + 0.24):
                span(u - 0.022, sign * (HALF + THICK + 0.016), 0, u + 0.022, sign * (HALF + THICK + 0.1), TALL, joist, bevel=0.003)
    if side == "right":
        span(-0.1, -HALF - 0.16, -0.3, DEPTH + 0.2, -HALF - 0.13, 3.1, gap, bevel=0)
    else:
        for u0, u1, z0, z1 in ((-0.1, PAPERED[0], -0.3, 3.1), (PAPERED[1], DEPTH + 0.2, -0.3, 3.1), (PAPERED[0], PAPERED[1], -0.3, PAPERED[2]), (PAPERED[0], PAPERED[1], PAPERED[3], 3.1)):
            span(u0, HALF + 0.13, z0, u1, HALF + 0.16, z1, gap, bevel=0)

W0, W1, Z0, Z1 = WINDOW
D0, D1 = EXIT_V - EXIT_HALF, EXIT_V + EXIT_HALF
a = lambda v: v + HALF
flat([(0, 0), (a(D0), 0), (a(D0), EXIT_TALL), (a(D1), EXIT_TALL), (a(D1), 0), (HALF, 0), (HALF, Z0), (a(W0), Z0), (a(W0), Z1), (HALF, Z1), (HALF, TALL), (0, TALL)], FAR, material("ruinfar0", scan="ruinfar0", bump=1.3), THICK, 0, HALF)
flat([(HALF, 0), (2 * HALF, 0), (2 * HALF, TALL), (HALF, TALL), (HALF, Z1), (a(W1), Z1), (a(W1), Z0), (HALF, Z0)], FAR, material("ruinfar1", scan="ruinfar1", bump=1.3), THICK, HALF, 2 * HALF)
flat([(0, 0), (HALF - 0.49, 0), (HALF - 0.49, 2.12), (HALF, 2.12), (HALF, TALL), (0, TALL)], NEAR, material("ruinnear0", scan="ruinnear0", bump=1.3), THICK, 0, HALF)
flat([(HALF + 0.49, 0), (2 * HALF, 0), (2 * HALF, TALL), (HALF, TALL), (HALF, 2.12), (HALF + 0.49, 2.12)], NEAR, material("ruinnear1", scan="ruinnear1", bump=1.3), THICK, HALF, 2 * HALF)
outer = material("clapboard", scan="weathered_plank_siding", tile=1.6)
for v0, v1, z0, z1 in ((-HALF - 0.2, D0, -0.3, 3.1), (D1, W0, -0.3, 3.1), (W1, HALF + 0.2, -0.3, 3.1), (W0, W1, -0.3, Z0), (W0, W1, Z1, 3.1), (D0, D1, EXIT_TALL, 3.1), (D0, D1, -0.3, -0.03)):
    span(DEPTH + THICK + 0.002, v0, z0, DEPTH + 0.17, v1, z1, outer, bevel=0)
collider(-0.1, HALF, DEPTH, HALF + 0.3), collider(-0.1, -HALF - 0.3, DEPTH, -HALF), collider(DEPTH, -HALF, DEPTH + 0.3, HALF)
collider(-0.1, 0.49, 0.05, HALF), collider(-0.1, -HALF, 0.05, -0.49)

FLAT = Matrix.Translation((0, 0, TALL + THICK / 2))
torn = [(u, max(v, -HALF + 0.07)) for u, v in hole(CAVE_IN[:2], CAVE_IN[2], 77, 70, 0.34)]
for i in (0, 1):
    for j in (0, 1):
        u0, v0 = PANEL * i, -HALF + HALF * j
        name = f"ruinceiling{i}{j}"
        panel = plate([(u0, v0), (u0 + PANEL, v0), (u0 + PANEL, v0 + HALF), (u0, v0 + HALF)], THICK, FLAT, material(name, scan=name, bump=1.3), holes=[torn] if (i, j) == (0, 0) else [], bevel=0)
        layer = panel.data.uv_layers[0] if panel.data.uv_layers else panel.data.uv_layers.new(name="UVMap")
        for loop in panel.data.loops:
            co = panel.data.vertices[loop.vertex_index].co
            layer.data[loop.index].uv = ((co.x - u0) / PANEL, (co.y - v0) / HALF)
        panel["keep_uv"] = True
span(-0.1, -HALF - 0.16, 3.07, DEPTH + 0.2, HALF + 0.16, 3.1, gap, bevel=0)
for u in np.arange(0.28, 3.4, 0.42):
    broken = abs(u - 1.54) < 0.1
    if broken:
        box((0.05, 0.7, 0.19), (u, -2.86, 2.88), joist, bevel=0.004), box((0.05, 1.2, 0.19), (u, -0.75, 2.88), joist, bevel=0.004)
    else:
        span(u - 0.025, -HALF - 0.1, 2.785, u + 0.025, 0.2, 2.975, joist, bevel=0.004)
for k in range(9):
    span(-0.05, -HALF - 0.1 + 0.36 * k, 2.978, 3.4, -HALF + 0.24 + 0.36 * k, 2.998, lath, bevel=0.002)
cave = [Vector((*point, 0)) for point in torn]
middle = Vector((CAVE_IN[0], CAVE_IN[1], 0))
for k in range(34):
    edge = rng.choice(cave)
    length = rng.uniform(0.12, 0.5)
    inward = (middle - edge).normalized()
    droop = rng.uniform(4, 62)
    centre = edge + inward * length * 0.5 * math.cos(math.radians(droop)) + Vector((0, 0, TALL + 0.034 - 0.5 * length * math.sin(math.radians(droop))))
    turn = math.degrees(math.atan2(inward.y, inward.x)) + rng.uniform(-22, 22)
    box((length, 0.034, 0.007), centre, lath, rot=(rng.uniform(-14, 14), droop, turn), bevel=0.0015)
fluff = material("insulation", scan="curly_teddy_natural", tile=0.3, bump=1.6)
for u, v, size, low in ((1.2, -2.6, 0.34, 0.42), (1.95, -2.2, 0.27, 0.3), (1.35, -1.75, 0.22, 0.24)):
    wad = cushion((size, size * 0.8, low), (u, v, TALL + 0.05 - low * 0.3), fluff, rot=(rng.uniform(-20, 20), rng.uniform(-20, 20), rng.uniform(0, 90)), puff=0.75, wrinkle=0.11, seed=int(u * 10), resolution=16)


def hanging_wire(points, radius=0.0035, mat=None):
    tube(points, radius, mat or material("cableblack", (0.012, 0.012, 0.012), 0.6), resolution=2)


hanging_wire([(1.0, -2.0, 2.95), (1.1, -2.05, 2.5), (1.16, -1.95, 2.1), (1.12, -2.08, 1.75)]), hanging_wire([(1.8, -2.7, 2.95), (1.75, -2.6, 2.45), (1.9, -2.52, 2.2), (1.86, -2.4, 2.32)], mat=material("cablered", (0.2, 0.02, 0.015), 0.6))
hanging_wire([(2.1, -1.9, 2.8), (2.05, -1.86, 2.4), (2.12, -1.8, 2.25)], 0.0025, material("copper", (0.5, 0.2, 0.08), 0.4, 1))

bm = bmesh.new()
for v0, v1, boards in floorboards():
    for u0, u1, _, fate in boards:
        far_from_path = abs((v0 + v1) / 2) > 1.05
        if far_from_path and fate < 0.045:
            continue
        lift = rng.uniform(-0.0016, 0.0008)
        warp = rng.uniform(0.012, 0.03) if far_from_path and fate > 0.93 else 0
        steps = 6 if warp else 1
        corners = []
        for k in range(steps + 1):
            t = k / steps
            u, z = u0 + 0.001 + (u1 - u0 - 0.002) * t, lift + warp * max(0, t - 0.5) ** 2 * 4
            corners.append([bm.verts.new((u, v0 + 0.0016 + e, z - e2)) for e, e2 in ((0, 0.024), (0, 0.0015), (0.0015, 0), (v1 - v0 - 0.0047, 0), (v1 - v0 - 0.0032, 0.0015), (v1 - v0 - 0.0032, 0.024))])
        for first, second in zip(corners, corners[1:]):
            for i in range(5):
                bm.faces.new((first[i], second[i], second[i + 1], first[i + 1]))
        bm.faces.new(corners[0]), bm.faces.new(corners[-1][::-1])
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(PANEL, 0, 0), plane_no=(1, 0, 0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
uv = bm.loops.layers.uv.new("UVMap")
for face in bm.faces:
    c = face.calc_center_median()
    i, j = int(c.x > PANEL), int(c.y > 0)
    face.material_index = 2 * i + j
    for loop in face.loops:
        co = loop.vert.co
        loop[uv].uv = ((co.x - PANEL * i) / PANEL, (co.y + HALF - HALF * j) / HALF)
mesh = bpy.data.meshes.new("floor")
bm.to_mesh(mesh)
bm.free()
floor = _link("floor", mesh, Matrix(), None, 30, keep_uv=True)
for i in (0, 1):
    for j in (0, 1):
        mesh.materials.append(material(f"ruinfloor{i}{j}", scan=f"ruinfloor{i}{j}", bump=1.0))
span(-0.1, -HALF - 0.16, -0.3, DEPTH + 0.1, HALF + 0.16, -0.27, gap, bevel=0)
span(-0.13, -HALF - 0.16, -0.3, -0.03, HALF + 0.16, -0.026, gap, bevel=0), span(-0.13, -HALF - 0.16, TALL + 0.02, -0.03, HALF + 0.16, 3.1, gap, bevel=0)
for u in np.arange(0.2, DEPTH, 0.45):
    span(u - 0.03, -HALF - 0.1, -0.2, u + 0.03, HALF + 0.1, -0.027, joist, bevel=0)

def skirting(start, end, tall=0.15):
    start, end = Vector((*start, 0)), Vector((*end, 0))
    if (end - start).length > 0.05:
        moulding([(0, 0), (0.018, 0), (0.018, tall - 0.035), (0.011, tall - 0.018), (0.013, tall - 0.008), (0.004, tall), (0, tall)], start, end, paint)


skirting((DEPTH, HALF), (4.1, HALF)), skirting((2.7, HALF), (0, HALF)), skirting((0, HALF), (0, 0.6)), skirting((0, -0.6), (0, -HALF)), skirting((2.5, -HALF), (DEPTH, -HALF)), skirting((DEPTH, -HALF), (DEPTH, D0 - 0.09)), skirting((DEPTH, D1 + 0.09), (DEPTH, HALF))
box((1.3, 0.017, 0.15), (3.42, HALF - 0.13, 0.012), paint, rot=(-84, 0, 7), bevel=0.003)
for side in (-1, 1):
    span(-0.03, side * 0.461, 0, 0.04, side * 0.5, 2.12, paint, bevel=0.004), span(-0.002, side * 0.4995, 0, 0.022, side * 0.59, 2.21, paint, bevel=0.006)
    span(DEPTH - 0.02, EXIT_V + side * EXIT_HALF, 0, DEPTH + 0.002, EXIT_V + side * (EXIT_HALF + 0.085), EXIT_TALL + 0.085, paint, bevel=0.006)
    span(DEPTH - 0.02, (W0 + W1) / 2 + side * (W1 - W0) / 2, Z0 - 0.02, DEPTH + 0.002, (W0 + W1) / 2 + side * ((W1 - W0) / 2 + 0.09), Z1 + 0.09, paint, bevel=0.006)
span(-0.03, -0.4605, 2.099, 0.04, 0.4605, 2.13, paint, bevel=0.004), span(-0.002, -0.59, 2.1205, 0.024, 0.59, 2.212, paint, bevel=0.006)
span(DEPTH - 0.021, D0, EXIT_TALL, DEPTH + 0.002, D1, EXIT_TALL + 0.085, paint, bevel=0.006)
span(DEPTH - 0.021, W0, Z1, DEPTH + 0.002, W1, Z1 + 0.09, paint, bevel=0.006), span(DEPTH - 0.1, W0 - 0.12, Z0 - 0.045, DEPTH + 0.15, W1 + 0.12, Z0, paint, bevel=0.008)
for v0, v1, z0, z1 in ((W0, W0 + 0.05, Z0, Z1), (W1 - 0.05, W1, Z0, Z1), (W0, W1, Z1 - 0.05, Z1), (W0, W1, Z0, Z0 + 0.06)):
    span(DEPTH + 0.05, v0, z0, DEPTH + 0.11, v1, z1, paint, bevel=0.004)
third = (W1 - W0) / 3
for k in (1, 2):
    span(DEPTH + 0.055, W0 + third * k - 0.028, Z0 + 0.06, DEPTH + 0.105, W0 + third * k + 0.028, Z1 - 0.05, paint, bevel=0.004)
box((0.034, third - 0.07, 0.03), (DEPTH + 0.08, W0 + third * 0.5, 1.56), paint, bevel=0.003)
box((0.034, 0.36, 0.03), (DEPTH + 0.08, W1 - 0.25, 1.55), paint, rot=(-9, 0, 0), bevel=0.003)
shard = material("glass_shard", (0.7, 0.85, 0.8), 0.05, alpha=0.2)


def splinters(corner, along, up, count, reach):
    """Teeth of glass left standing in a frame."""
    corner, along, up = Vector(corner), Vector(along), Vector(up)
    x = 0.0
    vertices, faces = [], []
    while x < reach:
        wide, tall = rng.uniform(0.05, 0.17), rng.uniform(0.03, 0.24) * (1.2 - 0.6 * x / reach)
        base = len(vertices)
        vertices += [corner + along * x, corner + along * (x + wide), corner + along * (x + wide * rng.uniform(0.1, 0.9)) + up * tall]
        faces.append((base, base + 1, base + 2))
        x += wide * rng.uniform(0.7, 1.05)
    mesh_object("shards", vertices, faces, [(v.y, v.z) for v in vertices], shard, None)


for k in range(3):
    left = W0 + third * k + 0.03
    splinters((DEPTH + 0.08, left, Z0 + 0.055), (0, 1, 0), (0, 0, 1), 6, third - 0.1), splinters((DEPTH + 0.08, left, Z1 - 0.045), (0, 1, 0), (0, 0, -1), 6, third - 0.1), splinters((DEPTH + 0.08, left, Z0 + 0.08), (0, 0, 1), (0, 1, 0), 5, 1.0)


def nail(at, facing=(-1, 0, 0), bent=False):
    at, facing = Vector(at), Vector(facing).normalized()
    turn = facing.to_track_quat("Z", "Y").to_euler()
    degrees = [math.degrees(a) for a in turn]
    if bent:
        side = facing.orthogonal().normalized()
        tube([at, at + facing * 0.018, at + facing * 0.026 + side * 0.012, at + facing * 0.022 + side * 0.03], 0.0019, rust, resolution=2)
    else:
        cylinder(0.0048, 0.003, at + facing * 0.0012, rust, rot=degrees, segments=10, bevel=0.0006)


GRAIN = {"scrap0": ("v", 9, 0.06), "scrap1": ("v", 5, 0.0), "scrap2": ("u", 13, 0.0375), "scrap3": ("u", 5, 0.0)}
"""Which way the wood runs in each scan, how many planks it shows side by side and where the first begins."""


def board(centre, length, wide, tilt, mat, thick=0.022, seed=0, snapped=0, face=(-1, 0, 0), nails=True):
    """A plank torn from somewhere else and nailed across the wall that `face` looks away from."""
    face = Vector(face).normalized()
    across = Vector((0, 0, 1)).cross(face).normalized()
    along = Matrix.Rotation(math.radians(tilt), 3, face) @ across
    up = face.cross(along)
    centre = Vector(centre)
    count = max(6, round(length / 0.09))
    noise_ = lambda t, k: noise.noise(Vector((t * 3.1, k * 7.3, seed * 1.7)))
    bm = bmesh.new()
    rings = []
    for i in range(count + 1):
        t = (i / count - 0.5) * length
        low, high = -wide / 2 + 0.006 * noise_(t, 1), wide / 2 + 0.006 * noise_(t, 2)
        bow = 0.007 * noise_(t * 0.4, 3)
        outline = [(low, -thick / 2 + 0.003), (low + 0.003, -thick / 2), (0, -thick / 2 + 0.001), (high - 0.003, -thick / 2), (high, -thick / 2 + 0.003), (high, thick / 2 - 0.003), (high - 0.003, thick / 2), (0, thick / 2), (low + 0.003, thick / 2), (low, thick / 2 - 0.003)]
        rings.append([bm.verts.new((t, y, z + bow)) for y, z in outline])
    if snapped:
        for ring, share in ((rings[-1 if snapped > 0 else 0], 1), (rings[-2 if snapped > 0 else 1], 0.4)):
            for k, vertex in enumerate(ring):
                vertex.co.x += snapped * share * 0.11 * noise.noise(Vector((vertex.co.y * 60, vertex.co.z * 40, seed)))
    layer = bm.loops.layers.uv.new("UVMap")
    tile = mat["tile"][0]
    lengthwise, across_, first_seam = GRAIN[mat.name]
    seam, slide = first_seam + rng.randrange(across_) / across_, rng.random()
    n, painted = len(outline), []
    for k, (first, second) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            f = bm.faces.new((first[i], first[(i + 1) % n], second[(i + 1) % n], second[i]))
            painted += [(loop, row * length / count, outline[g % n][0]) for loop, (row, g) in zip(f.loops, ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i)))]
    bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])
    if snapped:
        torn, strips = random.Random(seed * 31), 8
        for k in range(strips):
            low, high = (-0.48 + 0.96 * k / strips) * wide, (-0.48 + 0.96 * (k + 1.15) / strips) * wide
            root, tip = snapped * (length / 2 - 0.05), snapped * (length / 2 + 0.1 * torn.random() ** 1.7)
            level = torn.uniform(-0.3, 0.3) * thick
            corners = [bm.verts.new((root, y, z)) for y, z in ((low, -thick * 0.42), (high, -thick * 0.42), (high, thick * 0.42), (low, thick * 0.42))]
            point = bm.verts.new((tip, torn.uniform(low, high), level))
            for side_ in (corners, *((corners[j], corners[(j + 1) % 4], point) for j in range(4))):
                painted += [(loop, loop.vert.co.x + length / 2, max(-wide / 2, min(wide / 2, loop.vert.co.y))) for loop in bm.faces.new(side_).loops]
    for loop, along_, y in painted:
        side, along_ = seam + (0.08 + 0.84 * (y / wide + 0.5)) / across_, slide + along_ / tile
        loop[layer].uv = (side, along_) if lengthwise == "v" else (along_, side)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("board")
    bm.to_mesh(mesh)
    bm.free()
    frame = Matrix((along, up, face)).transposed().to_4x4()
    plank = _link("board", mesh, Matrix.Translation(centre) @ frame, mat, 40, keep_uv=True)
    parts = [plank]
    if nails:
        before = set(bpy.data.objects)
        for end in (-1, 1):
            if snapped == end:
                continue
            for k in range(rng.choice((2, 3))):
                spot = centre + along * end * (length / 2 - rng.uniform(0.04, 0.1)) + up * rng.uniform(-0.36, 0.36) * wide + face * thick / 2
                nail(spot, face, rng.random() < 0.3)
        parts += [o for o in bpy.data.objects if o not in before]
    return parts


WALL_U = DEPTH - 0.034
MID = (W0 + W1) / 2
LAYER = 0.027
"""Each plank lies flat on the wall or on the planks nailed up before it."""
nailed = lambda layer: WALL_U - LAYER * layer
BOARDS = (
    (0.0, 0.895, 3.12, 0.17, -0.5, 0, 0, 0, 1), (0.05, 1.075, 3.2, 0.15, 1.3, 2, 0, 1, 2), (-0.1, 1.25, 3.0, 0.165, -0.9, 1, 0, 0, 3), (-0.93, 1.415, 1.3, 0.125, 0.5, 0, -1, 1, 4), (0.55, 1.41, 0.64, 0.125, 0.5, 0, 1, 1, 12), (1.44, 1.41, 0.26, 0.125, 0.5, 0, 1, 1, 13),
    (0.0, 1.66, 3.1, 0.165, -1.2, 2, 0, 0, 5), (-0.04, 1.865, 3.02, 0.135, 1.5, 0, 0, 1, 7), (0.04, 2.03, 3.16, 0.16, -0.7, 1, 0, 0, 6), (-0.05, 2.19, 3.06, 0.13, 0.6, 2, 0, 1, 10),
    (-0.97, 1.528, 1.24, 0.07, 1.4, 2, 0, 0, 14), (-0.46, 1.6, 1.62, 0.13, 88, 0, 0, 3.2, 15), (0.55, 1.55, 1.5, 0.14, 93, 2, 0, 3.2, 16),
    (-0.83, 1.97, 1.36, 0.14, 24, 1, 0, 4.3, 17), (0.17, 1.11, 1.5, 0.15, -6, 1, 0, 4.3, 18), (0.87, 1.95, 1.1, 0.16, 8, 0, 0, 4.3, 19),
)
planks = [board((nailed(layer), MID + v, z), length, wide, tilt, rough[kind], seed=seed, snapped=snapped) for v, z, length, wide, tilt, kind, snapped, layer, seed in BOARDS]
loose = [
    board((nailed(2.1), MID + 0.62, 1.5), 1.95, 0.115, 31, rough[3], seed=8),
    board((nailed(2.1), MID - 0.98, 1.5), 1.62, 0.2, 84, rough[1], seed=9),
]
rattles = [join_leaf(loose[0], "loose_0", (WALL_U, MID + 1.45, 1.98)), join_leaf(loose[1], "loose_1", (WALL_U, MID - 1.05, 0.75))]
planks.append(board((nailed(2.1), MID - 0.2, 1.86), 1.0, 0.14, -13, rough[2], seed=11, snapped=-1))
for v, z, length, wide, tilt, kind, layer, seed in (
    (0.0, 1.125, 1.32, 0.145, 2, 0, 0, 21), (0.02, 1.285, 1.38, 0.15, 5, 3, 1, 22), (-0.36, 1.45, 1.5, 0.12, 86, 2, 2.1, 25),
    (0.03, 1.685, 1.34, 0.16, -5, 0, 0, 26), (-0.03, 1.875, 1.3, 0.15, 2, 1, 1, 23), (0.0, 2.02, 1.36, 0.14, -2, 2, 0, 27),
    (0.41, 1.5, 1.4, 0.12, 92, 0, 2.1, 28), (0.0, 1.86, 1.36, 0.13, 17, 2, 3.2, 29), (0.04, 1.19, 1.3, 0.12, -8, 1, 3.2, 30),
):
    planks.append(board((nailed(layer), EXIT_V + v, z), length, wide, tilt, rough[kind], seed=seed))
STUBS = ((-0.36, 1.425, 0.42, 0.11, 7, 2, -1, 0, 31), (0.38, 1.53, 0.35, 0.1, -9, 1, 1, 0, 32), (0.4, 1.385, 0.32, 0.07, 12, 2, 1, 0, 33), (-0.34, 1.575, 0.36, 0.1, -8, 0, -1, 1, 34), (0.33, 1.605, 0.4, 0.075, 5, 2, 1, 1, 35))
for v, z, length, wide, tilt, kind, snapped, layer, seed in STUBS:
    planks.append(board((nailed(layer), EXIT_V + v, z), length, wide, tilt, rough[kind], seed=seed, snapped=snapped))
rattles += [join_leaf(parts, f"plank_{k}", parts[0].matrix_world.translation.copy()) for k, parts in enumerate(planks)]

E = DEPTH + 0.05
P0, P1, Q0, Q1 = PANE
leaf = [plate([(-EXIT_HALF + 0.006, 0.008), (EXIT_HALF - 0.006, 0.008), (EXIT_HALF - 0.006, EXIT_TALL - 0.006), (-EXIT_HALF + 0.006, EXIT_TALL - 0.006)], 0.042, Matrix.Translation((E, EXIT_V, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), paint, holes=[[(P0, Q0), (P1, Q0), (P1, Q1), (P0, Q1)]], bevel=0.003)]
for v0, v1, z0, z1 in ((P0 - 0.02, P1 + 0.02, Q0 - 0.03, Q0), (P0 - 0.02, P1 + 0.02, Q1, Q1 + 0.03), (P0 - 0.03, P0, Q0 - 0.03, Q1 + 0.03), (P1, P1 + 0.03, Q0 - 0.03, Q1 + 0.03)):
    leaf.append(span(E - 0.034, EXIT_V + v0, z0, E + 0.03, EXIT_V + v1, z1, paint, bevel=0.005))
leaf += [sphere(0.029, (E - 0.075, EXIT_V + 0.385, 1.0), steel, segments=20), cylinder(0.012, 0.05, (E - 0.045, EXIT_V + 0.385, 1.0), steel, rot=(0, 90, 0)), cylinder(0.03, 0.006, (E - 0.024, EXIT_V + 0.385, 1.0), steel, rot=(0, 90, 0))]
rattles.append(join_leaf(leaf, "exit_leaf", (E, EXIT_V - EXIT_HALF, 0)))
splinters((E, EXIT_V + P0, Q0), (0, 1, 0), (0, 0, 1), 6, P1 - P0 - 0.1), splinters((E, EXIT_V + P0, Q1), (0, 1, 0), (0, 0, -1), 6, P1 - P0 - 0.1)

A0, A1, B0, B1 = PAPERED
for v0, v1, z0, z1 in ((A0 - 0.08, A0, B0 - 0.02, B1 + 0.08), (A1, A1 + 0.08, B0 - 0.02, B1 + 0.08), (A0, A1, B1, B1 + 0.08)):
    span(v0, HALF - 0.02, z0, v1, HALF + 0.002, z1, paint, bevel=0.006)
span(A0 - 0.12, HALF - 0.06, B0 - 0.045, A1 + 0.12, HALF + 0.1, B0, paint, bevel=0.008)
for v0, v1, z0, z1 in ((A0, A0 + 0.04, B0, B1), (A1 - 0.04, A1, B0, B1), (A0, A1, B1 - 0.04, B1), (A0, A1, B0, B0 + 0.04), ((A0 + A1) / 2 - 0.022, (A0 + A1) / 2 + 0.022, B0, B1), (A0, A1, 1.52, 1.555)):
    span(v0, HALF + 0.02, z0, v1, HALF + 0.044, z1, paint, bevel=0.003)


def over_frame(u, z, layer):
    """A point on whatever has been stuck over the papered window: flat across the frame, falling back to the wall beyond it."""
    beyond = max(A0 - 0.08 - u, u - A1 - 0.08, z - B1 - 0.08, 0)
    ease = min(1, beyond / 0.045)
    out = 0.0245 - 0.0195 * ease * ease * (3 - 2 * ease) + 0.0021 * noise.noise(Vector((u * 5, z * 5, 3)))
    return Vector((u, HALF - out - 0.0017 * layer, z))


def stuck(centre, width, height, tilt, mat, layer, part=(0, 0, 1, 1)):
    c, s_ = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    across, down = max(3, round(width / 0.02)), max(3, round(height / 0.02))
    vertices, uvs = [], []
    for j in range(down + 1):
        for i in range(across + 1):
            s, t = i / across, j / down
            x, z = (s - 0.5) * width, (t - 0.5) * height
            vertices.append(over_frame(centre[0] + x * c - z * s_, centre[1] + x * s_ + z * c, layer))
            uvs.append((part[0] + s * (part[2] - part[0]), part[1] + t * (part[3] - part[1])))
    row = across + 1
    mesh_object("paper", vertices, [(j * row + i, j * row + i + 1, (j + 1) * row + i + 1, (j + 1) * row + i) for j in range(down) for i in range(across)], uvs, mat)


outer_, inner_, last_ = (material(name, image=f"{name}.jpg", rough=0.95) for name in ("newsouter", "newsinner", "newslast"))
stuck((4.36, 1.258), 0.78, 0.605, 0.5, inner_, 0), stuck((5.10, 1.259), 0.78, 0.605, -0.6, outer_, 1)
stuck((4.41, 1.845), 0.78, 0.605, -1, outer_, 2), stuck((5.13, 1.842), 0.78, 0.605, 0.8, inner_, 3)
stuck((4.79, 1.6), 0.39, 0.605, 4, last_, 4), stuck((5.42, 2.07), 0.27, 0.3, -13, last_, 5, (0.05, 0.42, 0.74, 0.92))
parcel = material("parceltape", (0.34, 0.23, 0.11), 0.42)
for u, z, turn, length in (
    (3.97, 1.5, 88, 0.13), (3.97, 1.05, 4, 0.11), (4.03, 2.14, 42, 0.13), (4.4, 2.148, 91, 0.11), (4.78, 2.15, 86, 0.13), (5.51, 2.13, -40, 0.12), (5.53, 1.66, 3, 0.12), (5.49, 1.4, -5, 0.12), (5.48, 1.02, 7, 0.11),
    (4.74, 1.2, 89, 0.2), (4.6, 1.89, 50, 0.11), (4.99, 1.9, -38, 0.11), (4.58, 1.3, -52, 0.11), (4.98, 1.31, 44, 0.11), (4.02, 1.68, -3, 0.12), (5.3, 2.2, 78, 0.1),
):
    stuck((u, z), length, 0.046, turn, parcel, 6)


def candle(at, radius, height, seed=0, power=1.0):
    """A stub with a crater, run down one side."""
    wax = material("tallow", (0.62, 0.52, 0.36), 0.5)
    at = Vector(at)
    shape = lathe([(0, 0), (radius * 1.25, 0), (radius * 1.12, 0.004), (radius, 0.012), (radius, height * 0.6), (radius * 0.98, height), (radius * 0.84, height + 0.002), (radius * 0.6, height - 0.008), (0, height - 0.01)], at, wax, segments=26)
    for v in shape.data.vertices:
        lump = noise.noise(Vector((v.co.x * 90, v.co.y * 90, v.co.z * 26 + seed * 5)))
        v.co.x, v.co.y = v.co.x * (1 + 0.16 * lump), v.co.y * (1 + 0.16 * lump)
    for k in range(3):
        t = rng.uniform(0, 6.28)
        run = rng.uniform(0.4, 0.95) * height
        out = Vector((math.cos(t), math.sin(t), 0)) * radius * 0.98
        tube([at + out + Vector((0, 0, height)), at + out * 1.06 + Vector((0, 0, height - run * 0.5)), at + out * 1.05 + Vector((0, 0, height - run))], radius * 0.14, wax, resolution=2)
    tube([at + Vector((0, 0, height - 0.012)), at + Vector((0.001, 0, height + 0.007))], 0.0011, material("wick", (0.02, 0.015, 0.01), 0.9), resolution=1)
    FLAMES.append(at + Vector((0, 0, height + 0.004)))
    light("POINT", at + Vector((0, 0, height + 0.03)), 2.6 * power, (1, 0.6, 0.29), 0.012)


def surface(objects, u, v, start=3.0):
    """Height of the first thing under (u, v)."""
    bpy.context.view_layer.update()
    best = None
    for obj in objects:
        inverse = obj.matrix_world.inverted()
        origin, direction = inverse @ Vector((u, v, start)), inverse.to_3x3() @ Vector((0, 0, -1))
        hit, at, _, _ = obj.ray_cast(origin, direction)
        if hit:
            z = (obj.matrix_world @ at).z
            best = z if best is None else max(best, z)
    return best


def dropped(asset, at, turn, **options):
    return scanned(asset, at, (0, 0, turn), **options)


def tacked(centre, width, height, normal, image, tilt=0.0, name=None):
    """A sheet of paper held by a pin, its corners lifting."""
    mat = material(name or image.split(".")[0], image=image, rough=0.95)
    normal = Vector(normal).normalized()
    right = Vector((0, 0, 1)).cross(normal).normalized()
    turn = Matrix.Rotation(math.radians(tilt), 3, normal)
    right, up, centre = turn @ right, turn @ Vector((0, 0, 1)), Vector(centre)
    vertices, uvs, faces = [], [], []
    seed = centre.x * 7
    for j in range(9):
        for i in range(9):
            s, t = i / 8, j / 8
            corner = (abs(2 * s - 1) * abs(2 * t - 1)) ** 3
            lift = 0.003 + 0.028 * corner * (0.5 + noise.noise(Vector((s * 1.3 + seed, t * 1.3, 0)))) * (1.3 - t) + 0.002 * noise.noise(Vector((s * 5, t * 5, seed)))
            vertices.append(centre + right * (s - 0.5) * width + up * (t - 0.5) * height + normal * max(lift, 0.002))
            uvs.append((s, t))
    for j in range(8):
        for i in range(8):
            k = j * 9 + i
            faces.append((k, k + 1, k + 10, k + 9))
    sheet = mesh_object("sheet", vertices, faces, uvs, mat)
    sphere(0.0055, centre + up * height * 0.45 + normal * 0.007, material("pinred", (0.35, 0.02, 0.015), 0.35), segments=12)
    return sheet


def litter(at, width, height, turn, image):
    """Paper lying on the floor or on a table."""
    at = Vector(at)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    vertices, uvs, faces = [], [], []
    for j in range(7):
        for i in range(7):
            x, y = (i / 6 - 0.5) * width, (j / 6 - 0.5) * height
            lift = 0.0025 + 0.02 * max(0, noise.noise(Vector((x * 7 + at.x * 9, y * 7, at.y * 5)))) * (abs(i / 3 - 1) * abs(j / 3 - 1)) ** 0.5
            vertices.append(at + Vector((x * c - y * s, x * s + y * c, lift))), uvs.append((i / 6, j / 6))
    for j in range(6):
        for i in range(6):
            k = j * 7 + i
            faces.append((k, k + 1, k + 8, k + 7))
    return mesh_object("litter", vertices, faces, uvs, material(image.split(".")[0], image=image, rough=0.95))


T_U, T_V, SCALE = 2.2, HALF - 0.5, 0.8
table = scanned("painted_wooden_table", (T_U, T_V, 0), (0, 0, 0), SCALE)
TOP = surface(table, T_U, T_V)
collider(T_U - 0.97, T_V - 0.47, T_U + 0.97, HALF)
scanned("vintage_radio_transceiver", (1.72, 2.86, TOP), (0, 0, 4))
light("POINT", (1.62, 2.64, TOP + 0.26), 0.05, (1, 0.4, 0.1), 0.01)
for u, v, r, h in ((2.36, 2.95, 0.036, 0.15), (2.45, 2.87, 0.03, 0.09), (2.29, 2.85, 0.026, 0.06)):
    candle((u, v, TOP), r, h, round(u * 100))
litter((2.1, 2.5, TOP), 0.2, 0.27, 12, "note2.jpg"), litter((2.62, 2.52, TOP), 0.21, 0.28, -16, "note0.jpg")
scanned("ammo_box", (2.95, 2.9, TOP), (0, 0, 24)), scanned("binoculars", (2.92, 2.55, TOP + 0.012), (0, 0, 130))
scanned("plastic_thermos", (2.68, 2.92, TOP), (0, 0, 60))
scanned("russian_food_cans_01", (1.42, 2.5, TOP), (0, 0, -20)), scanned("medical_tape", (2.36, 2.52, TOP + 0.0105), (0, 0, 0))
tacked((2.16, HALF - 0.001, 1.63), 1.02, 0.75, (0, -1, 0), "townmap.jpg", 1.6)
tacked((2.92, HALF - 0.001, 1.72), 0.21, 0.28, (0, -1, 0), "note1.jpg", -4)
tacked((1.44, HALF - 0.001, 1.5), 0.2, 0.27, (0, -1, 0), "note2.jpg", 5)
chair = scanned("painted_wooden_chair_02", (2.18, 1.98, 0), (0, 0, 197))
collider(1.9, 1.7, 2.46, 2.3)

shelf = scanned("wooden_bookshelf_worn", (0.33, 2.02, 0), (0, 0, 90))
collider(0, 1.3, 0.66, 2.74)
bpy.context.view_layer.update()
heights = []
z = 2.5
while z > 0.05:
    found = surface(shelf, 0.36, 2.0, z)
    if found is None:
        break
    heights.append(found)
    z = found - 0.05
print("@@ shelves", [round(h, 3) for h in heights], "table", round(TOP, 3))
levels = [h for h in heights if h > 0.03]
stock = ("can_rusted", "long_life_food", "russian_food_cans_01", "plastic_bottle_gallon", "can_rusted", "medical_box", "long_life_food")
goods = {
    1: [("long_life_food", 1.75, 90, 1), ("can_rusted", 2.32, 10, 0.9)], 2: [("plastic_bottle_gallon", 1.6, 70, 1), ("plastic_bottle_gallon", 1.8, 100, 1), ("medical_box", 2.3, 90, 1)],
    3: [("cardboard_box_01", 1.72, 8, 0.8), ("can_rusted", 2.2, 60, 0.9), ("can_rusted", 2.36, 200, 0.9)], 4: [("plastic_jerrycan", 1.7, 80, 1), ("plastic_jerrycan", 2.05, 95, 1)],
}
for index, things in goods.items():
    if index < len(levels):
        for asset, v, turn, scale in things:
            if scale and (index == 0 or levels[index - 1] - levels[index] > 0.24):
                scanned(asset, (0.36, v, levels[index]), (0, 0, turn), scale)
if levels:
    scanned("boombox", (0.34, 2.2, levels[0]), (0, 0, 82))

BED_U, BED_V = 3.25, -2.68
bed = scanned("old_bed_frame", (BED_U, BED_V, 0), (0, 0, 90))
SPRINGS = min(surface(bed, BED_U + x, BED_V + 0.07, 0.75) or 0.4 for x in (-0.4, 0, 0.4))
print("@@ springs", round(SPRINGS, 3))
ticking = material("ticking", scan="ticking", tile=0.9)
pad = cushion((1.88, 0.86, 0.15), (BED_U, BED_V, SPRINGS + 0.075), ticking, puff=0.25, wrinkle=0.016, seed=3, resolution=30)
TOPSIDE = SPRINGS + 0.15
pillow = cushion((0.38, 0.56, 0.13), (BED_U - 0.68, BED_V, TOPSIDE + 0.045), ticking, puff=0.75, wrinkle=0.02, seed=5, rot=(0, -5, 6))
blanket = drape(1.25, 1.18, (BED_U + 0.36, BED_V + 0.12, TOPSIDE + 0.13), [pad], wool, frames=45, resolution=0.026, thickness=0.012, wrinkle=0.09)
collider(BED_U - 1.03, -HALF, BED_U + 1.03, BED_V + 0.5)
right = lambda u, z: (u, -HALF + 0.001, z)
tacked(right(3.3, 1.5), 0.36, 0.558, (0, 1, 0), "newslast.jpg", 4)
scanned("rubber_boots", (4.5, -2.32, 0), (0, 0, 196), only=["dirty_l", "dirt_r"])

CRATE = Vector((4.15, 1.3, 0))
scanned("wooden_crate_01", CRATE, (0, 0, 78), 1.05)
C_TOP = surface([o for o in bpy.data.objects if o.name.startswith("wooden_crate_01")], CRATE.x, CRATE.y)
scanned("can_rusted", (CRATE.x, CRATE.y + 0.06, C_TOP), (0, 0, 140), 0.85)
can_top = surface([o for o in bpy.data.objects if o.name.startswith("can_rusted")], CRATE.x, CRATE.y + 0.06, C_TOP + 0.4)
candle((CRATE.x, CRATE.y + 0.06, can_top - 0.004), 0.011, 0.075, 4, 1.25)
scanned("long_life_food", (CRATE.x + 0.05, CRATE.y - 0.24, C_TOP), (0, 0, 95), only=["beans"])
scanned("fish_knife", (CRATE.x - 0.12, CRATE.y - 0.08, C_TOP + 0.002), (0, 0, 60))
collider(CRATE.x - 0.26, CRATE.y - 0.46, CRATE.x + 0.26, CRATE.y + 0.46)
scanned("painted_wooden_stool", (3.6, 1.42, 0), (0, 0, 20), 0.72)
cushion((0.44, 0.42, 0.13), (4.72, 1.16, 0.07), material("oldvelvet", scan="brown_leather", tile=0.5), puff=0.7, wrinkle=0.02, seed=9, rot=(0, 0, 24))
collider(3.44, 1.26, 3.76, 1.58)

scanned("Sofa_01", (4.95, HALF - 0.45, 0), (0, 0, 2), 1.1)
rag = drape(0.8, 1.1, (5.35, HALF - 0.62, 1.0), [o for o in bpy.data.objects if o.name.startswith("Sofa_01")], material("rustblanket", scan="knitted_fleece", tile=0.5, bump=1.5), frames=48, resolution=0.028, thickness=0.012, wrinkle=0.1)
collider(4.05, HALF - 0.85, 5.85, HALF)

for asset, at, turn, scale in (
    ("metal_jerrycan", (3.35, 2.95), 100, 1), ("plastic_bottle_gallon", (3.52, 2.62), 30, 1), ("plastic_bottle_gallon", (3.7, 2.8), 200, 1),
    ("small_lpg_tank", (6.05, 2.9), 20, 0.8),
):
    scanned(asset, (*at, 0), (0, 0, turn), scale)
collider(3.2, 2.5, 3.95, HALF), collider(5.85, 2.65, 6.3, HALF)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "dead" / "backpack.glb"))
bag = [o for o in bpy.data.objects if o not in before]
bpy.context.view_layer.update()
cloth = [o for o in bag if o.type == "MESH" and not o.name.startswith("Icosphere")]
points = [o.matrix_world @ Vector(c) for o in cloth for c in o.bound_box]
low, high = Vector([min(p[i] for p in points) for i in range(3)]), Vector([max(p[i] for p in points) for i in range(3)])
size = 0.68 / (high.z - low.z)
print("@@ backpack", low, high)
hold = Matrix.Translation((4.72, -2.86, 0)) @ Matrix.Rotation(math.radians(168), 4, "Z") @ Matrix.Rotation(math.radians(-11), 4, "X") @ Matrix.Scale(size, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
for obj in cloth:
    world = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = hold @ world
    obj["keep_uv"] = obj["scan"] = True
    for slot in obj.material_slots:
        ignore_vertex_colours(slot.material)
        slot.material.name = f"backpack_{slot.material.name}"
        slot.material["unlit"] = False
for obj in bag:
    if obj not in cloth:
        bpy.data.objects.remove(obj)
collider(4.4, -HALF, 5.05, -2.5)

CAB_U = DEPTH - 0.4
cabinet = scanned("painted_wooden_cabinet", (CAB_U, EXIT_V - 0.03, 0), (0, 0, -88))
collider(CAB_U - 0.36, EXIT_V - 0.68, DEPTH, EXIT_V + 0.62)
CAB = surface(cabinet, CAB_U, EXIT_V)
scanned("painted_wooden_chair_01", (6.2, -2.02, 0.02), (17, 0, 93))
collider(5.88, -2.3, 6.5, -1.72)
scanned("cardboard_box_01", (5.55, -2.9, 0), (0, 0, 12), 0.9)
candle((CAB_U - 0.14, EXIT_V + 0.4, CAB), 0.034, 0.055, 12, 0.8)

scanned("baseball_bat", (7.02, -1.08, 0.27), (0, 8.5, 0)), scanned("wooden_axe_03", (7.03, -0.86, 0.23), (0, 9, 35))
bat = Vector((7.08, -1.08, 0.72))
for k in range(11):
    t, z = k * 2.4, 0.02 * k
    out = Vector((math.cos(t), math.sin(t), 0.12))
    foot = Vector((7.02, -1.08, 0.27)) + Matrix.Rotation(math.radians(8.5), 3, "Y") @ Vector((0, 0, 0.36 + z))
    tube([foot, foot + out * 0.062], 0.0017, rust, resolution=1)
scanned("bolt_action_rifle_7_62", (7.03, 2.62, 0.62), (0, 98, 0), skip=["bullet"])
scanned("sledgehammer_01", (6.98, 2.92, 0.76), (0, 7, 20))
scanned("wooden_crate_01", (6.62, 1.5, 0), (0, 0, 88), 1.0)
collider(6.38, 1.05, 6.86, 1.95), collider(6.85, 2.45, DEPTH, HALF), collider(6.88, -1.25, DEPTH, -0.7)
M_TOP = surface([o for o in bpy.data.objects if o.name.startswith("wooden_crate_01")], 6.62, 1.5)
scanned("cross_pein_hammer", (6.6, 1.36, M_TOP + 0.012), (0, 88, 40)), scanned("ammo_box", (6.64, 1.74, M_TOP), (0, 0, 80))
for k in range(16):
    u, v = 6.6 + rng.uniform(-0.12, 0.12), 1.5 + rng.uniform(-0.15, 0.1)
    turn = rng.uniform(0, 6.3)
    tube([(u, v, M_TOP + 0.003), (u + 0.045 * math.cos(turn), v + 0.045 * math.sin(turn), M_TOP + 0.003)], 0.0017, rust, resolution=1)
scanned("crowbar_01", (6.35, 0.55, 0.022), (90, 0, 70))
for u, v, turn, length, kind in ((6.25, 0.1, 74, 1.5, 0), (6.4, 0.02, 81, 1.25, 2), (6.3, 0.07, 66, 0.95, 1)):
    z = {0: 0.012, 2: 0.0345, 1: 0.057}[kind]
    plank = board((0, 0, 0), length, 0.13, 0, rough[kind], seed=int(u * 10) + kind, snapped=1, nails=False)[0]
    plank.matrix_world = Matrix.Translation((u, v - 0.35, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
collider(6.05, -0.75, 6.75, 0.35)

nail((0.012, -1.02, 1.93), (1, 0, 0)), tube([(0.0, -1.02, 1.93), (0.05, -1.02, 1.945)], 0.003, rust, resolution=2)
scanned("old_gas_mask", (0.13, -1.02, 1.79), (0, 0, 90))

TORCH = Vector((5.05, -0.98, 0.032))
GOAL = Vector((5.72, -HALF, 1.83))
aim = GOAL - TORCH
yaw = math.degrees(math.atan2(aim.y, aim.x)) + 90
prop = scanned("small_plastic_torch", TORCH + Vector((0, 0, 0.012)), (0, 0, yaw))
beam = light("SPOT", TORCH + aim.normalized() * 0.14 + Vector((0, 0, 0.02)), 62, (1, 0.88, 0.66), 0.012, spot=38, blend=0.45)
beam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()

def lump(at, size, mat, flatness=1.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    seed = Vector((rng.uniform(0, 90), rng.uniform(0, 90), 0))
    for vertex in bm.verts:
        p = vertex.co.copy()
        vertex.co = p * (1 + 0.5 * noise.noise(p * 1.3 + seed) + 0.2 * noise.noise(p * 3.1 + seed))
        vertex.co.z *= flatness
    mesh = bpy.data.meshes.new("lump")
    bm.to_mesh(mesh)
    bm.free()
    return _link("lump", mesh, place(at, (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 360)), size), mat, 28)


def slab(at, size, tilt):
    """A flake of ceiling, broken along its edges."""
    ring = hole((0, 0), size, rng.randrange(9999), rng.choice((9, 11, 13)), 0.34)
    return plate(ring, 0.018, place(at, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360))), crumbs, bevel=0.002)


heap = lambda u, v: 0.36 * math.exp(-(((u - 1.42) / 0.55) ** 2) - ((v + 2.42) / 0.55) ** 2)
mound = [(i / 34, j / 34) for j in range(35) for i in range(35)]
points = []
for s, t in mound:
    u, v = 0.12 + 2.5 * s, -HALF + 0.004 + 1.95 * t
    n = noise.noise(Vector((u * 6, v * 6, 1))) + 0.6 * noise.noise(Vector((u * 15, v * 15, 2)))
    points.append(Vector((u, v, max(heap(u, v) * (1 + 0.55 * n) - 0.035, -0.02))))
mesh_object("mound", points, [(j * 35 + i, j * 35 + i + 1, (j + 1) * 35 + i + 1, (j + 1) * 35 + i) for j in range(34) for i in range(34)], [(p.x / 0.9, p.y / 0.9) for p in points], material("rubbleheap", scan="rubble", tile=1.0, bump=1.5))
for k in range(150):
    t, r = rng.uniform(0, 6.28), rng.uniform(0, 1) ** 0.7 * 1.15
    u, v = 1.42 + r * math.cos(t), -2.42 + r * 0.95 * math.sin(t)
    if not (0.12 < u < 2.55 and -HALF + 0.08 < v < -1.2):
        continue
    ground = max(heap(u, v) - 0.03, 0)
    if k % 3 == 0:
        slab((u, v, ground + 0.03), rng.uniform(0.05, 0.17), 38)
    else:
        size = rng.uniform(0.012, 0.055)
        lump((u, v, ground + size * 0.4), size, crumbs if k % 4 else rough[2], 0.7)
for k in range(22):
    t = rng.uniform(0, 6.28)
    u, v = 1.42 + 0.6 * rng.uniform(-1, 1), -2.35 + 0.55 * rng.uniform(-1, 1)
    box((rng.uniform(0.25, 0.75), 0.034, 0.007), (u, v, heap(u, v) + rng.uniform(0.02, 0.09)), lath, rot=(rng.uniform(-20, 20), rng.uniform(-24, 24), rng.uniform(0, 360)), bevel=0.0015)
fallen, tip = Vector((1.56, -2.5, 2.86)), Vector((2.3, -1.62, 0.05))
beam_ = box(((fallen - tip).length, 0.05, 0.15), (fallen + tip) / 2, joist, bevel=0.004)
beam_.matrix_world = Matrix.Translation((fallen + tip) / 2) @ (tip - fallen).to_track_quat("X", "Z").to_matrix().to_4x4()
collider(0, -HALF, 2.2, -1.62), collider(2.1, -1.9, 2.42, -1.45)
scanned("television_02", (1.0, -1.42, 0.0), (0, 0, 118))
collider(0.76, -1.68, 1.24, -1.16)
wheel = scanned("trashbag", (0.42, 1.0, 0), (0, 0, 40), 0.85)
collider(0.12, 0.76, 0.7, 1.26)
scanned("trashbag", (6.55, -2.85, 0), (0, 0, 200), 0.9)

clear = lambda u, v: not (1.15 < u < 3.25 and v > 2.2) and not (BED_U - 1 < u < BED_U + 1 and v < -2.2)
for k in range(420):
    u, v = rng.uniform(0.15, DEPTH - 0.08), rng.uniform(-HALF + 0.06, HALF - 0.06)
    near_wall = min(HALF - abs(v), DEPTH - u) < 0.5
    if not clear(u, v) or (abs(v) < 0.7 and rng.random() < 0.72) or (not near_wall and rng.random() < 0.45):
        continue
    size = rng.uniform(0.004, 0.02) * (1.3 if near_wall else 1)
    lump((u, v, size * 0.3), size, crumbs if k % 5 else rough[2], 0.6)
for k in range(46):
    u, v = DEPTH - rng.uniform(0.06, 0.95) ** 1.5, rng.uniform(W0 - 0.1, W1 + 0.1)
    base, turn, size = Vector((u, v, 0.003)), rng.uniform(0, 6.3), rng.uniform(0.012, 0.055)
    corners = [base + Vector((size * math.cos(turn + d) * f, size * math.sin(turn + d) * f, 0.004 * rng.random())) for d, f in ((0, 1), (2.0, 0.8), (3.9, 1.2))]
    mesh_object("shard", corners, [(0, 1, 2)], [(0, 0), (1, 0), (0, 1)], shard, None)
for u, v, w, h, turn, image in ((1.7, 0.95, 0.37, 0.574, 33, "newslast.jpg"), (3.2, -1.35, 0.74, 0.574, 72, "newsinner.jpg"), (5.4, 0.85, 0.74, 0.574, -20, "newsouter.jpg"), (0.75, 0.28, 0.2, 0.27, 110, "note1.jpg"), (4.75, -1.95, 0.2, 0.27, 160, "note2.jpg"), (5.9, 1.95, 0.37, 0.574, 48, "newslast.jpg"), (2.75, 1.2, 0.74, 0.574, 170, "newsinner.jpg")):
    litter((u, v, 0.0015), w, h, turn, image)
for asset, at, turn in (("can_rusted", (3.05, 1.85), 0), ("can_rusted", (5.75, -1.2), 60), ("long_life_food", (4.35, 2.0), 30)):
    scanned(asset, (*at, 0.0) if asset != "can_rusted" else (*at, 0.055), (90, 0, turn) if asset == "can_rusted" else (0, 0, turn), 0.9, **({"only": ["sardines", "tomatoes"]} if asset == "long_life_food" else {}))
brass = material("casing", (0.62, 0.4, 0.14), 0.3, 1)
for k in range(17):
    cylinder(0.0052, 0.05, (rng.uniform(6.0, 7.0), rng.uniform(0.4, 2.4), 0.006), brass, rot=(90, 0, rng.uniform(0, 360)), segments=10, bevel=0.0008)

backing = material("paperback", scan="decrepit_wallpaper", tile=0.7, bump=0.5)


def curl(foot, along, normal, width, reach, lean, seed):
    """A strip that let go at the top, flopped over and hangs down its own front, torn at the end."""
    foot, along, normal = Vector(foot), Vector(along), Vector(normal)
    vertices, uvs, faces = [], [], []
    rows, columns = 44, 18
    for i in range(columns + 1):
        s = i / columns
        ragged = 0.8 + 0.3 * noise.noise(Vector((s * 3.1, seed, 0))) + 0.12 * noise.noise(Vector((s * 17, seed, 1)))
        length = reach * ragged * (0.72 + 0.28 * math.sin(math.pi * min(1, 0.15 + s)))
        crease = 0.27 + 0.07 * noise.noise(Vector((s * 1.7, seed, 2)))
        out, up = 0.0015, 0.0
        for j in range(rows + 1):
            t = j / rows
            drift = 0.07 * t * noise.noise(Vector((seed, 3, 0))) + (s - 0.5) * (1 - 0.34 * t**2)
            vertices.append(foot + along * drift * width + normal * (out + 0.007 * t * math.sin(s * 7 + seed + 3 * t)) + Vector((0, 0, up)))
            uvs.append((s * width / 0.7, t * length / 0.7))
            bend = min(1, max(0, (t - crease) / 0.2))
            angle = math.radians((lean - 32) * bend * bend * (3 - 2 * bend) + 75 * max(0, t - 0.62) ** 1.4)
            out += math.sin(angle) * length / rows
            up += math.cos(angle) * length / rows
    for i in range(columns):
        for j in range(rows):
            k = i * (rows + 1) + j
            faces.append((k, k + 1, k + rows + 2, k + rows + 1))
    mesh_object("curl", vertices, faces, uvs, backing).modifiers.new("paper", "SOLIDIFY").thickness = 0.0009


for foot, along, normal, width, reach, roll, seed in (
    ((0.95, HALF, 1.55), (1, 0, 0), (0, -1, 0), 0.4, 0.85, 196, 1), ((3.72, HALF, 1.25), (1, 0, 0), (0, -1, 0), 0.3, 0.62, 200, 2), ((6.65, HALF, 1.35), (1, 0, 0), (0, -1, 0), 0.42, 0.8, 190, 3),
    ((5.0, -HALF, 1.62), (1, 0, 0), (0, 1, 0), 0.26, 0.55, 203, 4), ((6.9, -HALF, 1.5), (1, 0, 0), (0, 1, 0), 0.36, 0.7, 195, 5), ((2.32, -HALF, 1.75), (1, 0, 0), (0, 1, 0), 0.3, 0.5, 199, 6),
    ((0, -1.75, 1.3), (0, 1, 0), (1, 0, 0), 0.4, 0.85, 198, 7), ((0, 2.95, 1.5), (0, 1, 0), (1, 0, 0), 0.34, 0.6, 202, 8), ((DEPTH, 2.72, 1.6), (0, 1, 0), (-1, 0, 0), 0.38, 0.72, 200, 9), ((DEPTH, -2.86, 1.4), (0, 1, 0), (-1, 0, 0), 0.32, 0.6, 204, 10),
):
    curl(foot, along, normal, width, reach, roll, seed)

veil = material("deadcurtain", scan="hessian_230", tile=0.7, bump=1.2)
tube([(DEPTH - 0.11, -0.95, 2.5), (DEPTH - 0.11, 1.0, 2.42), (DEPTH - 0.13, 2.65, 2.2)], 0.011, rust, resolution=4)
for v0, wide, drop, seed in ((2.28, 0.34, 1.75, 3), (-1.0, 0.24, 1.35, 7)):
    vertices, uvs, faces = [], [], []
    for j in range(43):
        for i in range(37):
            s, t = i / 36, j / 42
            hem = drop * (1 + 0.16 * noise.noise(Vector((s * 5, seed, 1))) + 0.07 * noise.noise(Vector((s * 21, seed, 2))))
            top = 2.5 - (v0 + 0.95 + s * wide) * 0.04 if v0 < 0 else 2.27 - s * 0.05
            deep = 0.03 * math.sin(s * 31 + seed) * (0.5 + 0.5 * t) + 0.02 * math.sin(s * 13 + t * 3)
            vertices.append(Vector((DEPTH - 0.12 + deep, v0 + s * wide * (1 + 0.15 * t), top - hem * t))), uvs.append((s * wide * 1.9 / 0.7, t * drop / 0.7))
    for j in range(42):
        for i in range(36):
            k = j * 37 + i
            if noise.noise(Vector((i * 0.2, j * 0.16, seed * 5))) < 0.36:
                faces.append((k, k + 1, k + 38, k + 37))
    mesh_object("veil", vertices, faces, uvs, veil).modifiers.new("cloth", "SOLIDIFY").thickness = 0.0025

HANG = Vector((4.0, 0.1, TALL))
flex = [lathe([(0, 0), (0.045, 0), (0.05, -0.008), (0.03, -0.03), (0, -0.034)], HANG, material("bakelite", (0.02, 0.015, 0.012), 0.35), segments=28), tube([HANG, HANG + Vector((0.004, 0.003, -0.3)), HANG + Vector((0, 0, -0.55))], 0.0032, material("cableblack", (0.012, 0.012, 0.012), 0.6), resolution=2), cylinder(0.019, 0.05, HANG + Vector((0, 0, -0.57)), material("bakelite", (0.02, 0.015, 0.012), 0.35), segments=22)]
flex += scanned("lightbulb_01", HANG + Vector((0, 0, -0.59)), (180, 0, 0))
for part in flex:
    if part.get("scan"):
        for slot in part.material_slots:
            slot.material["unlit"] = False
swinging = join_leaf(flex, "swinging_bulb", HANG)

door_parts = [span(-0.042, -0.455, 0.006, 0.0, 0.455, 2.095, paint, bevel=0.003)]
for z0, z1 in ((0.2, 0.92), (1.12, 1.92)):
    for v0, v1 in ((-0.36, -0.045), (0.045, 0.36)):
        for a0_, a1_, b0_, b1_ in ((v0, v1, z0, z0 + 0.018), (v0, v1, z1 - 0.018, z1), (v0, v0 + 0.018, z0, z1), (v1 - 0.018, v1, z0, z1)):
            door_parts.append(span(-0.001, a0_, b0_, 0.008, a1_, b1_, paint, bevel=0.003))
for z in (0.55, 1.22, 1.5, 1.86):
    door_parts.append(span(0.0, 0.25, z - 0.022, 0.004, 0.43, z + 0.022, rust, bevel=0.0015))
    door_parts.append(cylinder(0.0065, 0.21, (0.013, 0.335, z), steel, rot=(90, 0, 0), segments=16))
    for v in (0.275, 0.35, 0.415):
        door_parts.append(box((0.018, 0.014, 0.034), (0.011, v, z), rust, bevel=0.003))
    door_parts.append(cylinder(0.0045, 0.028, (0.026, 0.31, z), steel, rot=(0, 90, 0), segments=12))
door_parts += [span(0.0, 0.34, 0.94, 0.006, 0.42, 1.1, steel, bevel=0.002), sphere(0.027, (0.055, 0.38, 1.0), steel, segments=20), cylinder(0.011, 0.05, (0.028, 0.38, 1.0), steel, rot=(0, 90, 0))]
for k in range(15):
    t = k / 14
    door_parts.append(torus(0.0145, 0.0024, (0.02, 0.37 - 0.24 * t, 1.36 - 0.1 * math.sin(math.pi * t)), steel, rot=(0, 90 * (k % 2), 0), segments=16, sides=8))
door_parts += board((0.012, -0.05, 0.36), 0.74, 0.13, 4, rough[0], seed=41, face=(1, 0, 0)) + board((0.012, -0.02, 1.02), 0.6, 0.1, -3, rough[2], seed=42, face=(1, 0, 0))
door = join_leaf(door_parts, "door_207_inner", (0, -0.455, 0))

fog = light("AREA", (DEPTH + 0.95, 0, 1.5), 34, (0.5, 0.82, 0.78), 6.2, group="fog", rot=(0, 90, 0), size_y=2.6)
fog.data.shape, fog.data.size, fog.data.size_y = "RECTANGLE", 2.8, 6.4
glow = light("AREA", ((A0 + A1) / 2, HALF - 0.06, (B0 + B1) / 2), 3.6, (0.95, 0.72, 0.42), 1.1, group="fog", rot=(-90, 0, 0), size_y=1.1)
street = light("SPOT", LAMP, 2600, (0.78, 0.95, 0.9), 0.12, group="beam", spot=58, blend=0.2)
street.rotation_euler = (Vector((DEPTH - 1, 0.4, 1.2)) - LAMP).to_track_quat("-Z", "Y").to_euler()
light("POINT", (1.5, -2.1, 2.9), 0.07, (0.55, 0.78, 0.85), 0.05, group="fog")
light("POINT", (3.8, 0, 2.3), 2.2, (0.6, 0.75, 0.8), 0.9, group="fog")

turn = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "hideout.facts.json").write_text(json.dumps({"flames": [[round(c, 4) for c in turn @ ROOT_PLACE @ at] for at in FLAMES]}))
finish(
    "hideout",
    [door, swinging, *rattles],
    root=ROOT_PLACE,
    groups=("lamps", ("window", [("fog", {"DIRECT", "INDIRECT"}), ("beam", {"INDIRECT"})])),
    detail=(
        ("shadowgap|joist|clapboard", 0.35),
        ("ruinceiling", 0.7),
        ("crumbs|rubbleheap|insulation", 0.6),
        ("scrap|tallow|can_|long_life|russian|news|parceltape|bract|satin|ammo|note|townmap|small_plastic|binoc|vintage_radio|painted_wooden_chair|painted_wooden_stool", 1.7),
        ("ticking|greylinen|greywool|rustblanket|Sofa|backpack", 1.5),
    ),
    views=[((0.5, 0.0, 1.64), (7, 0.1, 1.35)), ((4.6, -0.9, 1.64), (2.0, 3.2, 1.2)), ((3.4, 0.7, 1.64), (3.3, -3.2, 1.1)), ((6.2, 0.9, 1.64), (0.4, -1.2, 1.1)), ((4.3, 0.2, 1.64), (7.2, -1.7, 1.35))],
)
