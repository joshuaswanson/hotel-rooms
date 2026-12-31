"""Paint the sprays the ryokan's garden is planted with: cherry blossom, maple, azalea, bamboo, pine and grass."""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from bake import use_gpu
from kit import *

OUT = ROOT / "build" / "sprays"
SIZE = 640

reset()
scene = bpy.context.scene
rng = random.Random(41)
parts = []


def dyed(name, stops, rough=0.6):
    """Colour that changes from the root of a petal or leaf (0) to its tip (1)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    uv, split, ramp = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(uv.outputs["UV"], split.inputs["Vector"]), links.new(split.outputs["Y"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    while len(ramp.color_ramp.elements) < len(stops):
        ramp.color_ramp.elements.new(0.5)
    for element, (at, colour) in zip(ramp.color_ramp.elements, stops):
        element.position, element.color = at, (*colour, 1)
    nodes["Principled BSDF"].inputs["Roughness"].default_value = rough
    nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.2
    return mat


petal = dyed("petal", [(0, (0.62, 0.10, 0.17)), (0.16, (0.84, 0.44, 0.50)), (0.5, (0.93, 0.70, 0.74)), (1, (0.95, 0.76, 0.79))])
deep = dyed("deeppetal", [(0, (0.5, 0.05, 0.12)), (0.2, (0.8, 0.32, 0.42)), (1, (0.92, 0.6, 0.67))])
azalea = dyed("azalea", [(0, (0.55, 0.02, 0.16)), (0.4, (0.80, 0.08, 0.30)), (1, (0.86, 0.17, 0.42))])
bronze = dyed("bronzeleaf", [(0, (0.22, 0.12, 0.04)), (1, (0.36, 0.19, 0.06))])
maple = dyed("mapleleaf", [(0, (0.42, 0.03, 0.02)), (1, (0.62, 0.05, 0.03))])
gloss = dyed("azalealeaf", [(0, (0.05, 0.12, 0.02)), (1, (0.10, 0.21, 0.035))], 0.45)
cane = dyed("bambooleaf", [(0, (0.10, 0.20, 0.03)), (0.8, (0.18, 0.31, 0.05)), (1, (0.30, 0.34, 0.09))], 0.5)
needle = dyed("pineneedle", [(0, (0.03, 0.07, 0.02)), (1, (0.075, 0.16, 0.04))], 0.5)
blade = dyed("grassblade", [(0, (0.05, 0.09, 0.015)), (1, (0.20, 0.30, 0.05))], 0.6)
calyx = dyed("calyx", [(0, (0.25, 0.05, 0.05)), (1, (0.33, 0.09, 0.08))])
anther = dyed("anther", [(0, (0.8, 0.5, 0.12)), (1, (0.8, 0.5, 0.12))])
bark = dyed("twigbark", [(0, (0.10, 0.065, 0.05)), (1, (0.10, 0.065, 0.05))])
stem = dyed("greenstem", [(0, (0.12, 0.2, 0.05)), (1, (0.12, 0.2, 0.05))])
soup = {}


def frame(at, normal, turn=0.0):
    normal = Vector(normal).normalized()
    return Matrix.Translation(at) @ normal.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, "Z")


def add(mat, matrix, points, faces, uvs):
    vertices, all_faces, all_uvs = soup.setdefault(mat, ([], [], []))
    base = len(vertices)
    vertices += [matrix @ Vector(p) for p in points]
    all_uvs += uvs
    all_faces += [tuple(base + i for i in face) for face in faces]


def ribbon(mat, matrix, outline, cup=0.0, droop=0.0):
    """A petal or leaf along +X from (reach, half width) pairs, folded along its middle and curling at the end."""
    points, uvs, long = [], [], outline[-1][0]
    for x, half in outline:
        t = x / long
        z = -droop * long * t * t
        points += [(x, -half, z + cup * half), (x, 0, z), (x, half, z + cup * half)]
        uvs += [(0, t), (0.5, t), (1, t)]
    faces = [face for k in range(len(outline) - 1) for face in ((3 * k, 3 * k + 3, 3 * k + 4, 3 * k + 1), (3 * k + 1, 3 * k + 4, 3 * k + 5, 3 * k + 2))]
    add(mat, matrix, points, faces, uvs)


def stick(mat, a, b, r):
    a, b = Vector(a), Vector(b)
    side = (b - a).orthogonal().normalized() * r
    other = (b - a).cross(side).normalized() * r
    ring = [side, other, -side, -other]
    add(mat, Matrix(), [a + s for s in ring] + [b + s * 0.8 for s in ring], [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], [(0, 0)] * 4 + [(0, 1)] * 4)


PETAL = [(0.0, 0.0008), (0.003, 0.0022), (0.007, 0.0062), (0.011, 0.0082), (0.0145, 0.0074), (0.0165, 0.0046)]


def flower(at, normal, mat=petal, size=1.0, open_=1.0):
    base = frame(at, normal, rng.uniform(0, 6))
    for k in range(5):
        lift = math.radians(rng.uniform(8, 26) + (1 - open_) * 60)
        blade_ = base @ Matrix.Rotation(k * math.tau / 5 + rng.uniform(-0.06, 0.06), 4, "Z") @ Matrix.Rotation(-lift, 4, "Y") @ Matrix.Scale(size, 4)
        for side in (-1, 1):
            half = [(x * (1 if i < 5 else 0.965), h) for i, (x, h) in enumerate(PETAL)]
            points, uvs = [], []
            for x, h in half:
                points += [(x if h > 0.005 or x < 0.012 else x - 0.0022, 0, -0.06 * h), (x, side * h, 0.35 * h)]
                uvs += [(0.5, x / 0.0165), (0, x / 0.0165)]
            add(mat, blade_, points, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(5)], uvs)
    if open_ > 0.6:
        for k in range(11):
            a = rng.uniform(0, math.tau)
            tip = base @ (Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1)) * 0.0085 * size)
            stick(petal, base.translation, tip, 0.00018 * size)
            add(anther, Matrix.Translation(tip), [(0.0007 * x * size, 0.0007 * y * size, 0.0007 * z * size) for x, y, z in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], [(0, 0)] * 6)
    out = Vector(normal).normalized()
    stick(calyx, at - out * 0.007 * size, at, 0.0016 * size)


def twig(points, r):
    for k in range(len(points) - 1):
        stick(bark, points[k], points[k + 1], r * (1 - 0.6 * k / len(points)))


def cherry(mat, umbels, buds, leaves):
    path = [Vector((-0.15, 0, -0.05))]
    for k in range(6):
        path.append(path[-1] + Vector((0.052, rng.uniform(-0.016, 0.016), rng.uniform(-0.002, 0.028))))
    twig(path, 0.0036)
    for _ in range(umbels):
        k = rng.randrange(1, 7)
        root = path[k] + Vector((rng.uniform(-0.03, 0.02), 0, 0))
        away = Vector((rng.gauss(0.1, 0.55), rng.gauss(0, 1), rng.gauss(0.1, 1))).normalized()
        for _ in range(rng.randint(3, 5)):
            out = (away + Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), rng.gauss(-0.12, 0.5)))).normalized()
            head = root + out * rng.uniform(0.028, 0.058)
            stick(calyx, root, head, 0.0006)
            opened = rng.random() > buds
            flower(head, out, mat, rng.uniform(0.92, 1.18), 1.0 if opened else 0.15)
    for _ in range(leaves):
        root = path[rng.randrange(2, 7)]
        out = Vector((rng.gauss(0.4, 0.5), rng.gauss(0, 1), rng.gauss(0.4, 0.7)))
        ribbon(bronze, frame(root, out) @ Matrix.Rotation(-math.pi / 2, 4, "Y"), [(0, 0.001), (0.012, 0.007), (0.024, 0.0085), (0.036, 0.005), (0.045, 0.0004)], 0.4, 0.2)


def maple_spray():
    path = [Vector((-0.17, 0, 0.0))]
    for k in range(6):
        path.append(path[-1] + Vector((0.055, rng.uniform(-0.02, 0.02), rng.uniform(-0.014, 0.012))))
    twig(path, 0.0026)
    for _ in range(58):
        k = rng.randrange(1, 7)
        side = Vector((rng.uniform(-0.3, 0.6), rng.gauss(0, 1), rng.gauss(0, 0.8))).normalized()
        heart = path[k] + side * rng.uniform(0.03, 0.13)
        stick(calyx, path[k], heart, 0.0005)
        base = frame(heart, (rng.gauss(0, 0.45), -0.75 + rng.gauss(0, 0.4), 0.7 + rng.gauss(0, 0.4)), rng.uniform(0, 6))
        big = rng.uniform(0.022, 0.034)
        for lobe, reach in ((-2.15, 0.45), (-1.35, 0.78), (-0.65, 0.95), (0, 1.0), (0.65, 0.95), (1.35, 0.78), (2.15, 0.45)):
            r = big * reach
            ribbon(maple, base @ Matrix.Rotation(lobe, 4, "Z"), [(0, 0.0006), (r * 0.3, r * 0.13), (r * 0.6, r * 0.12), (r * 0.85, r * 0.05), (r, 0.0002)], 0.3, 0.15)


def azalea_spray(flowers):
    for _ in range(95):
        root = Vector((rng.gauss(0, 0.075), rng.uniform(-0.08, 0.08), rng.gauss(0, 0.065)))
        up = Vector((rng.gauss(0, 0.6) + root.x * 5, rng.gauss(-0.35, 0.6), rng.gauss(0.5, 0.5) + root.z * 5)).normalized()
        for k in range(9):
            out = (up * 0.55 + Vector((rng.gauss(0, 0.7), rng.gauss(0, 0.7), rng.gauss(0, 0.7)))).normalized()
            long = rng.uniform(0.016, 0.027)
            ribbon(gloss, frame(root, out) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Rotation(rng.uniform(0, 6), 4, "X"), [(0, 0.0008), (long * 0.35, long * 0.2), (long * 0.7, long * 0.21), (long, 0.0006)], 0.35, 0.2)
        if rng.random() < flowers and rng.random() < 0.45:
            flower(root + up * 0.02, up, azalea, rng.uniform(1.15, 1.5))


def bamboo_spray():
    for _ in range(5):
        root = Vector((-0.2, rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.09)))
        path = [root]
        for k in range(6):
            path.append(path[-1] + Vector((0.064, rng.uniform(-0.02, 0.02), 0.02 - 0.014 * k + rng.uniform(-0.02, 0.02))))
        for a, b in zip(path, path[1:]):
            stick(stem, a, b, 0.0013)
        for k in range(1, 7):
            for _ in range(3):
                long = rng.uniform(0.07, 0.13)
                out = Vector((rng.uniform(0.4, 1.1), rng.gauss(0, 0.55), rng.uniform(-0.75, 0.3)))
                ribbon(cane, frame(path[k], out) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Rotation(rng.uniform(0, 6), 4, "X"), [(0, 0.0007), (long * 0.12, long * 0.06), (long * 0.4, long * 0.07), (long * 0.75, long * 0.04), (long, 0.0002)], 0.3, 0.25)


def pine_spray():
    for _ in range(15):
        root = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.08, 0.08), rng.uniform(-0.07, 0.0)))
        up = Vector((root.x * 4 + rng.gauss(0, 0.3), rng.gauss(-0.2, 0.4), 1)).normalized()
        stick(bark, root - up * 0.05, root + up * 0.02, 0.0022)
        for _ in range(85):
            out = (up * rng.uniform(0.25, 1.2) + Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), rng.gauss(0, 0.6)))).normalized()
            start = root + up * rng.uniform(-0.03, 0.02)
            stick(needle, start, start + out * rng.uniform(0.045, 0.075), 0.00055)


def grass_tuft():
    for _ in range(80):
        root = Vector((rng.gauss(0, 0.035), rng.gauss(0, 0.035), -0.17))
        long, lean = rng.uniform(0.14, 0.34), Vector((rng.gauss(0, 0.42), rng.gauss(0, 0.42), 1)).normalized()
        ribbon(blade, frame(root, lean) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Rotation(rng.uniform(0, 6), 4, "X"), [(0, 0.0022), (long * 0.3, 0.0028), (long * 0.7, 0.0018), (long, 0.0002)], 0.3, rng.uniform(0.1, 0.6))


WIDTHS = (0.46, 0.46, 0.46, 0.46, 0.44, 0.44, 0.44, 0.52, 0.42, 0.46)
KINDS = [
    lambda: cherry(petal, 30, 0.08, 0), lambda: cherry(petal, 25, 0.15, 2), lambda: cherry(petal, 34, 0.04, 0), lambda: cherry(deep, 22, 0.4, 4),
    maple_spray, lambda: azalea_spray(0.0), lambda: azalea_spray(0.75), bamboo_spray, pine_spray, grass_tuft,
]

world = bpy.data.worlds.new("white")
scene.world = world
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Color"].default_value = (1, 1, 1, 1)
use_gpu()
camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
camera.location, camera.rotation_euler = (0.02, -3, 0), (math.pi / 2, 0, 0)
render = scene.render
render.film_transparent = True
render.resolution_x = render.resolution_y = SIZE
render.image_settings.media_type = "MULTI_LAYER_IMAGE"
render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
render.image_settings.color_depth = "16"
bpy.context.view_layer.use_pass_normal = True
scene.cycles.samples = 48
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
OUT.mkdir(parents=True, exist_ok=True)

for index, build in enumerate(KINDS):
    soup.clear()
    build()
    camera.data.ortho_scale = WIDTHS[index]
    made = [mesh_object("spray", v, f, u, m, None) for m, (v, f, u) in soup.items()]
    render.filepath = str(OUT / f"{index}.exr")
    bpy.ops.render.render(write_still=True)
    print("@@ spray", index, sum(len(o.data.polygons) for o in made), flush=True)
    for obj in made:
        bpy.data.objects.remove(obj)
