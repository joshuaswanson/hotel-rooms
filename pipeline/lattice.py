"""One corner of the frame that goes on for ever outside the turning hall: a block and the three beams that lead to the next ones."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from hall_light import daylight
from kit import *

APART, BLOCK, BEAM = 24.0, 2.1, 0.95
AXES = [Matrix.Identity(4), Matrix.Rotation(math.pi / 2, 4, "Z"), Matrix.Rotation(-math.pi / 2, 4, "Y")]


def face(outline, holes, frame, deep):
    """A flat wall with round-headed recesses, `deep` behind it."""
    vertices, faces = [], []

    def add(points, flip=False):
        start = len(vertices)
        vertices.extend(frame @ Vector(p) for p in points)
        order = list(range(start, start + len(points)))
        faces.append(order[::-1] if flip else order)

    left, right, low, high = outline
    edge = left
    for middle, half, base, spring in holes:
        add([(edge, low, 0), (middle - half, low, 0), (middle - half, high, 0), (edge, high, 0)])
        head = [(middle + half * math.cos(a * math.pi / 8), spring + half * math.sin(a * math.pi / 8)) for a in range(9)]
        add([(middle - half, low, 0), (middle + half, low, 0), (middle + half, base, 0), (middle - half, base, 0)])
        for (x0, y0), (x1, y1) in zip(head, head[1:]):
            add([(x1, y1, 0), (x0, y0, 0), (x0, high, 0), (x1, high, 0)])
        shape = [(middle - half, base), (middle + half, base), *head]
        add([(x, y, -deep) for x, y in shape])
        for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
            add([(x0, y0, 0), (x1, y1, 0), (x1, y1, -deep), (x0, y0, -deep)], flip=True)
        edge = middle + half
    add([(edge, low, 0), (right, low, 0), (right, high, 0), (edge, high, 0)])
    return vertices, faces


def corner():
    vertices, faces = [], []

    def take(part):
        start = len(vertices)
        vertices.extend(part[0]), faces.extend([[k + start for k in f] for f in part[1]])

    for axis in AXES:
        for side in range(4):
            about = axis @ Matrix.Rotation(side * math.pi / 2, 4, "X")
            wall = about @ Matrix(((1, 0, 0, 0), (0, 0, -1, -BEAM), (0, 1, 0, 0), (0, 0, 0, 1)))
            count, long = 8, APART - 2 * BLOCK
            holes = [(BLOCK + long * (k + 0.5) / count, 0.56, -0.6, 0.12) for k in range(count)]
            take(face((BLOCK, APART - BLOCK, -BEAM, BEAM), holes, wall, 0.7))
            take(block(about, (BLOCK, -BEAM - 0.13, BEAM - 0.02), (APART - BLOCK, -BEAM + 0.02, BEAM + 0.13)))
        for end in (0, 1):
            for side in range(4):
                about = axis @ (Matrix.Translation((APART, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z") if end else Matrix.Identity(4)) @ Matrix.Rotation(side * math.pi / 2, 4, "X")
                take(block(about, (BLOCK - 0.02, -1.45, 1.05), (BLOCK + 0.22, 1.05, 1.45)))
    take(block(Matrix.Identity(4), (-BLOCK,) * 3, (BLOCK,) * 3))
    return vertices, faces


def block(frame, low, high):
    points = [frame @ Vector((low[0] if k & 1 == 0 else high[0], low[1] if k & 2 == 0 else high[1], low[2] if k & 4 == 0 else high[2])) for k in range(8)]
    return points, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]


reset()
stone = material("latticestone", (0.72, 0.68, 0.60), 0.9)
vertices, faces = corner()
mesh = bpy.data.meshes.new("lattice")
mesh.from_pydata([tuple(v) for v in vertices], [], faces)
mesh.materials.append(stone)
bm = bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh)
bm.free()
body = bpy.data.objects.new("lattice", mesh)
bpy.context.scene.collection.objects.link(body)
for i in range(-2, 3):
    for j in range(-2, 3):
        for k in range(-2, 3):
            if (i, j, k) != (0, 0, 0):
                copy = bpy.data.objects.new("beyond", mesh)
                copy.location = (i * APART, j * APART, k * APART)
                copy["proxy"] = True
                bpy.context.scene.collection.objects.link(copy)
daylight(glows=False)
finish("lattice", [], resolution=1024, samples=96, groups=("window",), views=[((-12, -12, -12), (60, -16, -20)), ((-12, -12, -10), (-10, -11, -60))])
