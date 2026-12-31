"""The bay outside the beach villa: its shape, its two skies, and where every palm stands.

`out` runs from the hotel door towards the sea and `across` to the left. src/lagoon.js repeats `ground_height`.
"""

import math
import random

import bpy
import numpy as np
from kit import ROOT, _link, light, lathe, material, span
from mathutils import Matrix, Vector
from palm import palm, palm_materials, trunk_path

SEA = -1.15
SAND_FROM, SAND_ACROSS, SAND_SIZE = -6.0, -24.0, 48.0
WALL_OUT = 0.35
AFTERNOON, SUNSET = (40.0, 48.0), (11.0, 5.0)

LAYERS = (
    "lamps",
    ("day", [("noon", {"DIRECT", "INDIRECT"}), ("sun", {"INDIRECT"})]),
    ("dusk", [("evening", {"DIRECT", "INDIRECT"}), ("sunset", {"INDIRECT"})]),
)

SHAPES = {"tall": (8.2, 0.42, 3), "lean": (6.2, 0.98, 8), "mid": (6.6, 0.5, 12), "young": (4.2, 0.35, 21)}
NEAR = [
    ("tall", 13.0, -6.5, 15, 1.0), ("mid", 14.8, -8.6, -50, 0.95), ("lean", 18.4, -10.4, -12, 1.05), ("young", 12.0, -10.4, -100, 1.0),
    ("tall", 13.3, 6.6, 40, 1.02), ("mid", 17.0, 7.6, 75, 0.95), ("lean", 19.6, 12.0, 14, 1.0), ("young", 11.6, 9.6, 120, 1.05),
    ("tall", 6.4, -8.4, -95, 0.96), ("mid", 2.4, -7.2, -130, 1.0), ("tall", 5.2, 8.0, 100, 1.05), ("mid", 1.8, 10.4, 60, 1.0),
    ("tall", 9.4, -13.2, -30, 1.08), ("tall", 10.6, 14.2, 20, 0.98),
]


def shoreline(across):
    return 23 + 45 * (1 - math.exp(-((across / 55) ** 2)))


def ground_height(out, across):
    beyond = out - shoreline(across)
    if beyond > 0:
        return SEA - 3.2 * (1 - math.exp(-0.028 * beyond))
    inland = -beyond
    rise = 0.75 * (1 - math.exp(-0.11 * inland))
    ripple = 0.045 * math.sin(out * 0.7 + across * 0.3) * math.sin(across * 0.55 - out * 0.2)
    dune = 1.1 * max(0.0, min(1.0, (abs(across) - 9) / 14)) * max(0.0, min(1.0, (inland - 11) / 12))
    return SEA + rise + ripple * min(1, inland / 8) + dune


def on_sand(out, across, lift=0.0):
    return Vector((out, across, ground_height(out, across) + lift))


HALLWAY = (-7.5, 4.0)


def far_palms():
    rng = random.Random(77)
    spots = []
    while len(spots) < 78:
        across = rng.choice((-1, 1)) * rng.uniform(16, 135)
        out = shoreline(across) - rng.uniform(6.5, 30)
        if abs(across) < 45 and HALLWAY[0] < out < HALLWAY[1]:
            continue
        spots.append((rng.choice(("tall", "tall", "mid", "lean", "young")), out, across, rng.uniform(-70, 70), rng.uniform(0.85, 1.2)))
    for across in np.arange(-34, 34, 3.1):
        spots.append((rng.choice(("tall", "mid", "young")), rng.uniform(-13, HALLWAY[0]), float(across) + rng.uniform(-1, 1), rng.uniform(0, 360), rng.uniform(0.75, 1.02)))
    return spots


def palm_model(shape, mats, fine=True):
    height, curl, seed = SHAPES[shape]
    return palm((0, 0, 0), height, 0.0, curl, seed, mats, fronds=27 if fine else 20, fine=fine)


def palm_frame(shape, out, across, turn, scale):
    return Matrix.Translation(on_sand(out, across)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)


def trunk_point(place, fraction):
    shape, *rest = place
    height, curl, _ = SHAPES[shape]
    return palm_frame(shape, *rest) @ trunk_path((0, 0, 0), height, 0.0, curl)[round(fraction * 89)]


def sheet(columns, rows, shape, mat, name="sheet", thickness=0.0):
    """A cloth given by shape(u, v), with matching texture coordinates."""
    vertices = [shape(i / columns, j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i) for j in range(rows) for i in range(columns)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.array([(i / columns, j / rows) for face in faces for index in face for j, i in [divmod(index, columns + 1)]], np.float32).ravel())
    obj = _link(name, mesh, Matrix(), mat, 180)
    obj["keep_uv"] = True
    if thickness:
        obj.modifiers.new("thick", "SOLIDIFY").thickness = thickness
    return obj


def facing(obj, outward):
    """Turn a sheet so its lit side looks along outward(point)."""
    middle = obj.data.polygons[len(obj.data.polygons) // 2]
    if middle.normal.dot(outward(middle.center)) < 0:
        obj.data.flip_normals()
    return obj


def world(name, picture):
    sky = bpy.data.worlds.new(name)
    sky.use_nodes = True
    nodes, links = sky.node_tree.nodes, sky.node_tree.links
    image = nodes.new("ShaderNodeTexEnvironment")
    image.image = bpy.data.images.load(str(ROOT / "build" / picture))
    links.new(image.outputs["Color"], nodes["Background"].inputs["Color"])
    return sky


def sunlight(group, azimuth, elevation, power, colour):
    a, e = math.radians(azimuth), math.radians(elevation)
    towards = Vector((math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), math.sin(e)))
    lamp = light("SUN", (0, 0, 0), power, colour, 0.012, group=group)
    lamp.matrix_world = towards.to_track_quat("Z", "Y").to_matrix().to_4x4()


def hide(*objects):
    for obj in objects:
        obj["proxy"] = True


def bay(palms=True):
    """Everything that lights both the villa and the beach. Returns the sand to bake on."""
    dark = bpy.data.worlds.new("dark")
    dark.use_nodes = True
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    world("sky_noon", "lagoon_noon.hdr")
    bpy.context.scene.world = world("sky_evening", "lagoon_dusk.hdr")
    sunlight("sun", *AFTERNOON, 5.0, (1, 0.94, 0.84))
    sunlight("sunset", *SUNSET, 3.4, (1, 0.46, 0.17))

    sand = material("sand_proxy", (0.60, 0.50, 0.36), 1)
    count = 120

    def patch(name, low, size, steps):
        return sheet(steps, steps, lambda u, v: on_sand(low[0] + size[0] * u, low[1] + size[1] * v), sand, name)

    ground = patch("ground", (SAND_FROM, SAND_ACROSS), (SAND_SIZE, SAND_SIZE), count)
    ground.data.uv_layers.new(name="Lightmap")
    beyond = [patch("dunes", (-30, side * 24 if side > 0 else -110), (120, 86), 40) for side in (-1, 1)]
    water = span(20, -140, SEA - 0.03, 260, 140, SEA, material("water_proxy", (0.10, 0.34, 0.36), 1), bevel=0)
    hide(ground, water, *beyond)
    if palms:
        mats = palm_materials()
        for shape in SHAPES:
            pieces = palm_model(shape, mats, fine=False)
            bpy.context.view_layer.update()
            for place in [p for p in NEAR if p[0] == shape]:
                for piece in pieces:
                    copy = bpy.data.objects.new(piece.name, piece.data)
                    bpy.context.scene.collection.objects.link(copy)
                    copy.matrix_world = palm_frame(*place) @ piece.matrix_world
                    hide(copy)
            for piece in pieces:
                bpy.data.objects.remove(piece)
    return ground


def show(group):
    """Light a preview the way one layer will look."""
    suns = {"noon": "sun", "evening": "sunset"}
    bpy.context.scene.world = bpy.data.worlds[f"sky_{group}"]
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.hide_render = obj["group"] not in ((suns[group],) if group == "noon" else (suns[group], "lamps"))
