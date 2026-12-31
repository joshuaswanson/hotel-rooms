"""Rocks and corals that the sea floor scatters as instances."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import freeze_modifiers, project_uvs, select
from kit import *

reset()
rng = random.Random(3)
pieces = []


def keep(name, objects):
    bpy.context.view_layer.update()
    freeze_modifiers()
    for index, obj in enumerate(objects):
        if not obj.get("keep_uv"):
            project_uvs(obj, index)
    select(objects)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objects) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    pieces.append(obj)


def displace(obj, amount, frequency, seed=0, ridged=False):
    normals = [v.normal.copy() for v in obj.data.vertices]
    for vertex, normal in zip(obj.data.vertices, normals):
        value = noise.noise(vertex.co * frequency + Vector((seed, seed * 2.3, 0)))
        if ridged:
            value = 1 - 2.4 * abs(value)
        vertex.co += normal * value * amount
    return obj


def ball(radius, at, mat, scale=(1, 1, 1), detail=6):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
    mesh = bpy.data.meshes.new("ball")
    bm.to_mesh(mesh)
    bm.free()
    from kit import _link

    return _link("ball", mesh, place(at, scale=scale), mat, 180)


crust = material("coral_brain", (0.52, 0.42, 0.14), 0.85, scan="coral_fort_wall_01", tile=0.8)
staghorn = material("coral_staghorn", (0.75, 0.42, 0.3), 0.8, scan="coral_gravel", tile=0.5)
table = material("coral_table", (0.32, 0.28, 0.42), 0.85, scan="coral_ground_02", tile=0.7)
sponge = material("coral_sponge", (0.72, 0.4, 0.08), 0.9, scan="coral_gravel", tile=0.6)
fan = material("coral_fan", (0.5, 0.08, 0.2), 0.8, scan="coral_gravel", tile=0.6)

keep("brain", [displace(ball(0.42, (0, 0, 0.12), crust, (1.15, 1, 0.8), 6), 0.045, 9, 1, True)])


def branch(start, direction, length, radius, depth, mat, out, spread, flat=False):
    points, position = [Vector(start)], Vector(start)
    heading = Vector(direction).normalized()
    for _ in range(4):
        jitter = Vector((rng.uniform(-1, 1), 0 if flat else rng.uniform(-1, 1), rng.uniform(-0.3, 0.8)))
        heading = (heading + jitter * 0.22).normalized()
        position = position + heading * length / 4
        points.append(position.copy())
    out.append((points, radius))
    if depth:
        for index in range(rng.choice((2, 3, 3))):
            origin = points[rng.choice((2, 3, 4)) if index else 4]
            jitter = Vector((rng.uniform(-1, 1), 0 if flat else rng.uniform(-1, 1), rng.uniform(-0.1, 0.9)))
            branch(origin, heading + jitter * spread, length * rng.uniform(0.62, 0.86), radius * 0.74, depth - 1, mat, out, spread, flat)


def thicket(stems, mat, sides):
    bm = bmesh.new()
    for points, radius in stems:
        rings = []
        for index, point in enumerate(points):
            ahead = points[min(index + 1, len(points) - 1)] - points[max(index - 1, 0)]
            frame = ahead.to_track_quat("Z", "Y").to_matrix()
            size = radius * (1 - 0.3 * index / (len(points) - 1))
            rings.append([bm.verts.new(point + frame @ Vector((size * math.cos(k / sides * math.tau), size * math.sin(k / sides * math.tau), 0))) for k in range(sides)])
        for lower, upper in zip(rings, rings[1:]):
            for k in range(sides):
                bm.faces.new((lower[k], lower[(k + 1) % sides], upper[(k + 1) % sides], upper[k]))
        tip = bm.verts.new(points[-1] + (points[-1] - points[-2]).normalized() * radius * 0.5)
        for k in range(sides):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    mesh = bpy.data.meshes.new("thicket")
    bm.to_mesh(mesh)
    bm.free()
    from kit import _link

    return _link("thicket", mesh, Matrix(), mat, 180)


stems = []
for k in range(11):
    t = k / 11 * math.tau
    branch((0.05 * math.cos(t), 0.05 * math.sin(t), 0), (math.cos(t), math.sin(t), 1.1), 0.2, 0.026, 3, staghorn, stems, 0.75)
keep("staghorn", [thicket(stems, staghorn, 6)])

stems = []
for k in range(5):
    branch((0.03 * k - 0.06, 0, 0), (0.45 * (k - 2), 0, 1.4), 0.24, 0.016, 5, fan, stems, 0.6, True)
keep("fan", [thicket(stems, fan, 4)])

plates = []
for k in range(4):
    radius = 0.62 - k * 0.09
    disc = lathe([(0, 0.0), (radius * 0.5, 0.03), (radius, 0.1), (radius * 1.02, 0.12), (radius, 0.13), (radius * 0.5, 0.07), (0, 0.05)], (0.14 * math.cos(k * 2.2), 0.14 * math.sin(k * 2.2), 0.16 + k * 0.17), table, rot=(rng.uniform(-8, 8), rng.uniform(-8, 8), 0), segments=72)
    subdivide = disc.modifiers.new("detail", "SUBSURF")
    subdivide.levels = subdivide.render_levels = 1
    plates.append(disc)
freeze_modifiers()
for index, disc in enumerate(plates):
    displace(disc, 0.03, 7, index)
plates.append(lathe([(0.2, 0), (0.09, 0.2), (0.07, 0.5), (0.1, 0.7)], (0, 0, 0), table, segments=24))
keep("table", plates)

tubes = []
for k in range(9):
    t, reach = k * 2.4, 0.055 * math.sqrt(k) * 1.6
    height, radius = rng.uniform(0.35, 0.95), rng.uniform(0.05, 0.085)
    profile = [(radius * 0.75, 0), (radius * 0.9, height * 0.3), (radius * 1.08, height * 0.8), (radius * 1.12, height), (radius * 0.98, height + 0.012), (radius * 0.78, height), (radius * 0.7, height * 0.55), (0, height * 0.5)]
    tubes.append(lathe(profile, (reach * math.cos(t), reach * math.sin(t), 0), sponge, rot=(rng.uniform(-12, 12), rng.uniform(-12, 12), 0), segments=20))
keep("sponge", tubes)

for index, (asset, only, ratio) in enumerate((("rock_moss_set_01", ["rock01"], 0.5), ("rock_moss_set_01", ["rock05"], 0.4), ("namaqualand_boulder_04", None, 0.1), ("namaqualand_boulder_02", None, 0.06))):
    stones = scanned(asset, (0, 0, 0), only=only, ratio=ratio)
    bpy.context.view_layer.update()
    corners = [stones[0].matrix_world @ Vector(c) for c in stones[0].bound_box]
    middle = sum(corners, Vector()) / 8
    stones[0].matrix_world = Matrix.Translation((-middle.x, -middle.y, 0)) @ stones[0].matrix_world
    keep(f"rock{index}", stones)
keep("asteroid", scanned("moon_rock_01", (0, 0, 0), only=["LOD2"], scale=5))

for obj in pieces:
    print("@@", obj.name, len(obj.data.polygons), [round(d, 2) for d in obj.dimensions])
BUILD.mkdir(exist_ok=True)
select(pieces)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "reef.glb"), use_selection=True, export_format="GLB", export_animations=False)
