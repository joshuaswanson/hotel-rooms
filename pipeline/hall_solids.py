"""Bodies a geometer would keep about the house, and a jointed wooden figure to walk among them."""

import math

from hall_plan import *
from hall_shell import SIZES
from kit import *
from tessellate import Tiling

GOLD = (1 + math.sqrt(5)) / 2


def solid(vertices, faces, frame, mat, name="solid", bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=0.5)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = frame
    mesh.materials.append(mat)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(25))
    obj["keep_uv"] = False
    return obj


def hull(points):
    """The faces of the convex body with these corners."""
    bm = bmesh.new()
    corners = [bm.verts.new(p) for p in points]
    bmesh.ops.convex_hull(bm, input=corners)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.01, verts=bm.verts, edges=bm.edges)
    bm.verts.index_update()
    result = [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return result


CORNERS = {
    "tetrahedron": [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)],
    "cube": [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)],
    "octahedron": [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)],
    "icosahedron": [p for a in (1, -1) for b in (GOLD, -GOLD) for p in ((0, a, b), (a, b, 0), (b, 0, a))],
    "dodecahedron": [(x, y, z) for x in (1, -1) for y in (1, -1) for z in (1, -1)] + [p for a in (1 / GOLD, -1 / GOLD) for b in (GOLD, -GOLD) for p in ((0, a, b), (a, b, 0), (b, 0, a))],
}


def standing(kind, radius):
    """A regular solid resting on one of its faces, and the height of its middle."""
    size = math.sqrt(sum(c * c for c in CORNERS[kind][0]))
    vertices, faces = hull([Vector(p) * radius / size for p in CORNERS[kind]])
    middle = sum((vertices[k] for k in faces[0]), Vector()) / len(faces[0])
    spin = middle.rotation_difference(Vector((0, 0, -1)))
    return [spin @ v for v in vertices], faces, middle.length


def regular(kind, radius, spot, mat, turn=0.0):
    vertices, faces, lift = standing(kind, radius)
    return solid(vertices, faces, Matrix.Translation(Vector(spot) + Vector((0, 0, lift))) @ Matrix.Rotation(turn, 4, "Z"), mat, kind, bevel=radius * 0.02)


def star(centre, radius, skin, edge, thick=0.0035, frame=None):
    """Twelve five-sided points on a hidden dodecahedron. Its lowest point is straight down."""
    vertices, faces = hull([Vector(p) for p in CORNERS["dodecahedron"]])
    tips = []
    for face in faces:
        middle = sum((vertices[k] for k in face), Vector()) / len(face)
        tips.append(middle * math.sqrt(5))
    spin = tips[0].rotation_difference(Vector((0, 0, -1)))
    scale = radius / tips[0].length
    place_ = lambda p: Vector(centre) + spin @ p * scale
    points, sides = [], []
    for face, tip in zip(faces, tips):
        for a, b in zip(face, face[1:] + face[:1]):
            start = len(points)
            points += [place_(vertices[a]), place_(vertices[b]), place_(tip)]
            sides.append((start, start + 1, start + 2))
    body = solid(points, sides, Matrix(), skin, "star")
    for face, tip in zip(faces, tips):
        for a in face:
            tube([place_(vertices[a]), place_(tip)], thick, edge, name="staredge", smooth_path=False)
    return body


def knot(centre, size, thick, mat, name="knot"):
    points = []
    for k in range(180):
        t = k * math.tau / 180
        points.append(Vector(centre) + size / 3 * Vector((0.62 * -math.sin(3 * t), math.sin(t) + 2 * math.sin(2 * t), math.cos(t) - 2 * math.cos(2 * t))))
    return tube(points, thick, mat, closed=True, name=name, smooth_path=False)


def linked_rings(centre, size, thick, mats):
    """Three oval rings, no two of them linked, that still cannot be pulled apart."""
    for k, mat in enumerate(mats):
        points = []
        for n in range(96):
            t = n * math.tau / 96
            flat = (size * math.cos(t), size * 0.58 * math.sin(t), 0)
            points.append(Vector(centre) + Vector([flat[(axis + k) % 3] for axis in range(3)]))
        tube(points, thick, mat, closed=True, name="linkedring", smooth_path=False)


def band(centre, radius, wide, thick, mat):
    """A strip with a half twist, so that it has one side and one edge."""
    around, across = 160, 8
    vertices, faces = [], []
    for k in range(around * 2):
        t = k * math.tau / around
        out, up = Vector((0, math.cos(t), math.sin(t))), Vector((1, 0, 0))
        flat, normal = up * math.cos(t / 2) + out * math.sin(t / 2), out * math.cos(t / 2) - up * math.sin(t / 2)
        for j in range(across + 1):
            vertices.append(Vector(centre) + out * radius + flat * wide * (j / across - 0.5) + normal * thick / 2)
    row, total = across + 1, around * 2
    for k in range(total):
        for j in range(across):
            a, b = k * row + j, ((k + 1) % total) * row + j
            faces.append((a, a + 1, b + 1, b))
    for k in range(around):
        for j in (0, across):
            a, b = k * row + j, (k + 1) * row + j
            other = lambda q: ((q + around) % total) * row + across - j
            faces.append((a, b, other(k + 1), other(k)))
    obj = solid(vertices, faces, Matrix(), mat, "band")
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(50))
    return obj


def impossible(eye, target, size, mat, twist=0.0):
    """Three square beams that close into a triangle for whoever stands at `eye`, and are nothing of the kind from anywhere else."""
    eye, target = Vector(eye), Vector(target)
    count = 7
    cells = [(k, 0, 0) for k in range(count + 1)], [(count, k, 0) for k in range(count + 1)], [(count, count, k) for k in range(count + 1)]
    beams = []
    for line in cells:
        low, high = line[0], line[-1]
        beams.append([Vector([(a if corner >> axis & 1 == 0 else b + 1) for axis, (a, b) in enumerate(zip(low, high))]) for corner in range(8)])
    before = set(bpy.data.objects)
    parts = []
    for corners in beams:
        vertices, faces = hull(corners)
        parts.append(solid(vertices, faces, Matrix(), mat, "beam"))
    vertices, faces = hull([Vector((1 + (x & 1), x >> 1 & 1, x >> 2 & 1)) + Vector((s, s, s)) for x in range(8) for s in (1.2, 3 * count)])
    cutter = solid(vertices, faces, Matrix(), mat, "cutter")
    joined = parts[0]
    for tool, kind in ((parts[1], "UNION"), (parts[2], "UNION")):
        step = joined.modifiers.new("b", "BOOLEAN")
        step.operation, step.object, step.solver = kind, tool, "EXACT"
    step = joined.modifiers.new("b", "BOOLEAN")
    step.operation, step.object, step.solver = "DIFFERENCE", cutter, "EXACT"
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(joined.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for obj in set(bpy.data.objects) - before:
        bpy.data.objects.remove(obj)
    toward = Vector((1, 1, 1)).normalized()
    right = Vector((0, 0, 1)).cross(toward).normalized()
    up = toward.cross(right)
    middle = Vector((count + 1, count + 1, count + 1)) / 2 + Vector((count, 0, -count)) / 6
    look = target - eye
    distance = look.length
    ahead = look.normalized()
    side = ahead.cross(Vector((0, 0, 1))).normalized()
    high = side.cross(ahead)
    scale = size / (count * 1.7)
    for vertex in mesh.vertices:
        p = vertex.co - middle
        a, b, near = p.dot(right) * scale, p.dot(up) * scale, p.dot(toward) * scale
        a, b = a * math.cos(twist) - b * math.sin(twist), a * math.sin(twist) + b * math.cos(twist)
        shrink = 1 / (1 + near / distance)
        vertex.co = eye + (ahead * distance + side * a + high * b) * shrink
    mesh.name = "impossible"
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("impossible", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(25))
    obj["keep_uv"] = False
    return obj


def patterned(low, high, spot, mat, scan, shrink, name, grid=0.0, thick=0.0, over=False):
    """Interlocking animals on whatever surface `spot(a, b)` describes over the oblong from `low` to `high`, `shrink` times their size on the floor. `over` shows the other side."""
    wide, tall = (side * shrink for side in SIZES[scan])
    count = [max(1, round((high[k] - low[k]) / grid)) if grid else 1 for k in (0, 1)]
    flat = [(low[0] + (high[0] - low[0]) * i / count[0], low[1] + (high[1] - low[1]) * j / count[1]) for j in range(count[1] + 1) for i in range(count[0] + 1)]
    row = count[0] + 1
    faces = [(j * row + i, j * row + i + 1, (j + 1) * row + i + 1, (j + 1) * row + i) for j in range(count[1]) for i in range(count[0])]
    if over:
        faces = [face[::-1] for face in faces]
    obj = mesh_object(name, [spot(a, b) for a, b in flat], faces, [(a / wide, b / tall) for a, b in flat], mat)
    if thick:
        obj.modifiers.new("thick", "SOLIDIFY").thickness = thick
    return obj


def cubes(centre, radius, mat):
    """Three cubes through one another, each turned an eighth about its own axis."""
    side = radius / math.sqrt(2)
    for axis in "XYZ":
        frame = Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 4, 4, axis)
        solid([Vector(p) * side for p in CORNERS["cube"]], CUBE_FACES, frame, mat, "cubes", bevel=0.012)


CUBE_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def beast(name, scan, size, colour, tall, mats, label, rounded_=True):
    """One animal lifted out of its floor: its outline filled, raised in the middle, and wearing its own part of the floor's picture."""
    tiling = Tiling(name, size)
    bend = tiling.shear(2.6 * size)
    by, shift = next((by, shift) for by, shift, k in tiling.over(4 * size) if k == colour)
    rim = [complex(z) for z in tiling.outline]
    bm = bmesh.new()
    ring_ = [bm.verts.new((z.real, z.imag, 0)) for z in rim]
    edges = [bm.edges.new((a, b)) for a, b in zip(ring_, ring_[1:] + ring_[:1])]
    bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True)
    step = 0.11 * size
    for axis in ((1, 0, 0), (0, 1, 0)):
        reach = max(abs(z) for z in rim)
        for k in range(-int(reach / step), int(reach / step) + 1):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=[a * k * step for a in axis], plane_no=axis, dist=1e-6)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    line = [(Vector((a.real, a.imag)), Vector((b.real, b.imag))) for a, b in zip(rim, rim[1:] + rim[:1])]

    def away(p):
        return min(((p - (a + (b - a) * min(max((p - a).dot(b - a) / max((b - a).length_squared, 1e-12), 0), 1))).length for a, b in line))
    for vert in bm.verts:
        d = away(vert.co.xy) / (0.2 * size)
        vert.co.z = tall * (math.sqrt(1 - (1 - min(d, 1)) ** 2) * 0.85 + 0.15) if rounded_ else tall
    wall = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary])
    for vert in [v for v in wall["geom"] if isinstance(v, bmesh.types.BMVert)]:
        vert.co.z = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(label)
    bm.to_mesh(mesh)
    bm.free()
    wide, high = SIZES[scan]
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        p = mesh.vertices[loop.vertex_index].co
        q = bend(complex(p.x, p.y) * by + shift)
        layer.data[loop.index].uv = (q.real / wide, q.imag / high)
    mesh.materials.append(mats)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(50))
    obj = bpy.data.objects.new(label, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["keep_uv"], obj["probe"], obj["proxy"] = True, True, True
    return obj


def figure(wood, dark):
    """The parts of a life-size artist's figure, each hanging from the joint it turns about."""
    parts = {}

    def part(name, profile, at=(0, 0, 0), squash=(1, 1, 1), balls=()):
        before = set(bpy.data.objects)
        lathe(profile, at, wood, segments=28, scale=squash, smooth=60)
        for radius, spot in balls:
            sphere(radius, spot, dark, segments=24)
        made = list(set(bpy.data.objects) - before)
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        for obj in made:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = made[0]
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(made) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = joined.data.name = f"figure_{name}"
        joined["proxy"] = True
        parts[name] = joined

    limb = lambda long, top, middle, low: [(0, 0.0), (top * 0.6, -0.008), (top, -0.05), (middle, -long * 0.45), (low, -long + 0.05), (low * 0.6, -long + 0.012), (0, -long + 0.008)]
    part("pelvis", [(0, -0.11), (0.075, -0.1), (0.125, -0.04), (0.128, 0.03), (0.09, 0.085), (0, 0.095)], squash=(0.78, 1.12, 1), balls=[(0.052, (0, 0, 0.125))])
    part("chest", [(0, 0.0), (0.07, 0.008), (0.115, 0.07), (0.142, 0.2), (0.135, 0.3), (0.085, 0.365), (0, 0.38)], at=(0, 0, 0.03), squash=(0.74, 1.12, 1), balls=[(0.036, (0, 0, 0.43))])
    part("head", [(0, 0.0), (0.045, 0.006), (0.066, 0.05), (0.084, 0.13), (0.08, 0.19), (0.05, 0.235), (0, 0.25)], at=(0.008, 0, 0.03), squash=(1.12, 0.92, 1))
    part("upperarm", limb(0.29, 0.043, 0.04, 0.034), balls=[(0.046, (0, 0, 0)), (0.034, (0, 0, -0.29))])
    part("forearm", limb(0.25, 0.033, 0.034, 0.023), balls=[(0.022, (0, 0, -0.25))])
    part("hand", [(0, 0), (0.018, -0.005), (0.033, -0.06), (0.03, -0.12), (0.012, -0.17), (0, -0.175)], squash=(1, 0.45, 1))
    part("thigh", limb(0.42, 0.066, 0.06, 0.044), balls=[(0.06, (0, 0, 0)), (0.045, (0, 0, -0.42))])
    part("shin", limb(0.4, 0.043, 0.046, 0.028), balls=[(0.03, (0, 0, -0.4))])
    part("foot", [(0, -0.07), (0.05, -0.066), (0.058, -0.03), (0.04, 0.012), (0, 0.02)], at=(0.055, 0, 0), squash=(2.1, 0.8, 1))
    return parts
