"""Modelling helpers on top of bpy. Units are metres, Z is up."""

import json
import math
import os
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "assets" / "models"
TEXTURE_FOLDERS = (ROOT / "assets" / "generated", ROOT / "assets" / "textures")
BUILD = ROOT / "build"
WORLD = BUILD / ("preview" if os.environ.get("PREVIEW") else "fresh")
SEWN = "sewn"

colliders: list[list[float]] = []


def reset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    colliders.clear()
    random.seed(4)


def collider(x0: float, y0: float, x1: float, y1: float, level: str | None = None) -> None:
    """`level` names the storey it stands on, in rooms that have more than one."""
    colliders.append([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), *([level] if level else [])])


def save_colliders(name: str) -> None:
    WORLD.mkdir(parents=True, exist_ok=True)
    (WORLD / f"{name}.colliders.json").write_text(json.dumps(colliders))


def find_texture(name: str) -> Path:
    for folder in TEXTURE_FOLDERS:
        for candidate in (folder / name, folder / f"{name}.jpg", folder / f"{name}.png"):
            if candidate.is_file():
                return candidate
    raise FileNotFoundError(name)


def _image_node(nodes, path: Path, data: bool):
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path), check_existing=True)
    if data:
        node.image.colorspace_settings.name = "Non-Color"
    return node


def material(
    name: str,
    color=(0.8, 0.8, 0.8),
    rough: float = 0.5,
    metal: float = 0.0,
    scan: str | None = None,
    image: str | None = None,
    tile: float | tuple[float, float] = 1.0,
    mapping: str = "local",
    bump: float = 1.0,
    glow=None,
    power: float = 0.0,
    coat: float = 0.0,
    alpha: float = 1.0,
    cutout: bool = False,
    tint=None,
):
    """`scan` is a diff/nor/rough set, `image` a lone colour map, either multiplied by `tint`.

    `mapping` is local, world (continuous across objects) or grain (V follows the longest side).
    """
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if scan or image:
        diffuse = _image_node(nodes, find_texture(f"{scan}_diff" if scan else image), False)
        shown = diffuse.outputs["Color"]
        if tint:
            mix = nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs[0].default_value, mix.inputs[7].default_value = 1.0, (*tint, 1)
            links.new(shown, mix.inputs[6])
            shown = mix.outputs[2]
        links.new(shown, bsdf.inputs["Base Color"])
        if cutout:
            links.new(diffuse.outputs["Alpha"], bsdf.inputs["Alpha"])
        if glow:
            links.new(diffuse.outputs["Color"], bsdf.inputs["Emission Color"])
    if scan:
        roughness = _image_node(nodes, find_texture(f"{scan}_rough"), True)
        links.new(roughness.outputs["Color"], bsdf.inputs["Roughness"])
        normal = _image_node(nodes, find_texture(f"{scan}_nor"), True)
        normal_map = nodes.new("ShaderNodeNormalMap")
        normal_map.inputs["Strength"].default_value = bump
        links.new(normal.outputs["Color"], normal_map.inputs["Color"])
        links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
    if glow and not (scan or image):
        bsdf.inputs["Emission Color"].default_value = (*glow, 1)
    if glow:
        bsdf.inputs["Emission Strength"].default_value = power
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
    mat["tile"] = list(tile) if isinstance(tile, tuple) else [tile, tile]
    mat["mapping"] = mapping
    mat["unlit"] = alpha < 1 or cutout
    return mat


def _link(name: str, mesh, matrix: Matrix, mat, smooth: float | None = 40, keep_uv: bool = False):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = matrix
    if mat:
        mesh.materials.clear()
        mesh.materials.append(mat)
    if smooth is not None:
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(smooth))
    obj["keep_uv"] = keep_uv
    return obj


def mesh_object(name, vertices, faces, uvs, mat, smooth=180):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [value for face in faces for index in face for value in uvs[index]])
    return _link(name, mesh, Matrix(), mat, smooth, keep_uv=True)


def place(at=(0, 0, 0), rot=(0, 0, 0), scale=1.0) -> Matrix:
    scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return Matrix.LocRotScale(Vector(at), Euler([math.radians(a) for a in rot]), Vector(scale))


def box(size, at, mat, rot=(0, 0, 0), bevel=0.006, segments=2, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bevel = min(bevel, min(size) * 0.45)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, profile=0.5, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, place(at, rot), mat)


def span(x0, y0, z0, x1, y1, z1, mat, **options):
    size = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    return box(size, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, **options)


def lathe(profile, at, mat, rot=(0, 0, 0), segments=48, name="lathe", smooth=35, scale=1.0, sweep=360.0):
    """Revolve (radius, height) points around local Z."""
    bm = bmesh.new()
    closed = sweep >= 360
    count = segments if closed else segments + 1
    rings = []
    for k in range(count):
        t = math.radians(sweep) * k / segments
        rings.append([bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for r, z in profile])
    for k in range(segments):
        a, b = rings[k], rings[(k + 1) % count]
        for i in range(len(profile) - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, place(at, rot, scale), mat, smooth)


def cylinder(radius, height, at, mat, rot=(0, 0, 0), segments=32, bevel=0.004, top=None, name="cylinder"):
    top = radius if top is None else top
    bevel = min(bevel, height * 0.4, min(radius, top) * 0.5) if bevel else 0
    half = height / 2
    if bevel:
        profile = [(0, -half), (radius - bevel, -half), (radius - bevel * 0.3, -half + bevel * 0.3), (radius, -half + bevel)]
        profile += [(top, half - bevel), (top - bevel * 0.3, half - bevel * 0.3), (top - bevel, half), (0, half)]
    else:
        profile = [(0, -half), (radius, -half), (top, half), (0, half)]
    return lathe(profile, at, mat, rot, segments, name)


def torus(ring, tube_radius, at, mat, rot=(0, 0, 0), segments=64, sides=12, name="torus", sweep=360.0):
    profile = [
        (ring + tube_radius * math.cos(k / sides * math.tau), tube_radius * math.sin(k / sides * math.tau))
        for k in range(sides + 1)
    ]
    return lathe(profile, at, mat, rot, segments, name, smooth=60, sweep=sweep)


def sphere(radius, at, mat, rot=(0, 0, 0), scale=1.0, segments=32, start=0.0, end=180.0, name="sphere"):
    steps = max(6, int(segments / 2 * (end - start) / 180))
    profile = []
    for k in range(steps + 1):
        t = math.radians(start + (end - start) * k / steps)
        profile.append((abs(radius * math.sin(t)), radius * math.cos(t)))
    return lathe(profile, at, mat, rot, segments, name, smooth=80, scale=scale)


def rope_coil(at, radius, thick, turns=3, layers=3):
    """Three-strand rope laid down in touching loops, winding in and out as it climbs, with its end left loose on the floor."""
    at, points = Vector(at), []
    steps = 28 * turns
    for layer in range(layers):
        for k in range(steps):
            t = k / steps
            inward = (t if layer % 2 == 0 else 1 - t) * turns
            rise = layer + max(0, (t - 0.94) / 0.06) * (layer < layers - 1)
            angle = (layer * turns + t * turns) * math.tau
            r = radius - 2.05 * thick * inward + 0.12 * thick * math.sin(angle * 0.37 + layer)
            points.append(at + Vector((r * math.cos(angle), r * math.sin(angle), thick * (1 + 1.8 * rise))))
    tail = [at + Vector((radius * x, radius * y, thick)) for x, y in ((1.5, -1.25), (1.42, -0.9), (1.2, -0.55), (1.04, -0.25))]
    return laid_rope(tail + points, thick)


def laid_rope(points, thick):
    """Three strands twisted round one another; the texture covers one strand for one turn of the twist."""
    knots = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]]
    path = []
    for p0, p1, p2, p3 in zip(knots, knots[1:], knots[2:], knots[3:]):
        for k in range(6):
            t = k / 6
            path.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    path.append(points[-1])
    pitch, around = 7 * thick, 24
    vertices, uvs, run = [], [], 0.0
    for k, point in enumerate(path):
        run += (point - path[k - 1]).length if k else 0
        ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = Vector((0, 0, 1)).cross(ahead).normalized()
        up = ahead.cross(side)
        for j in range(around + 1):
            strand = j / around * 3
            angle = j / around * math.tau + run / pitch * math.tau
            reach = thick * (0.7 + 0.32 * abs(math.sin(math.pi * strand)) ** 0.7)
            vertices.append(point + (side * math.cos(angle) + up * math.sin(angle)) * reach)
            uvs.append((strand, run / pitch))
    wide = around + 1
    faces = [(k * wide + j, k * wide + j + 1, (k + 1) * wide + j + 1, (k + 1) * wide + j) for k in range(len(path) - 1) for j in range(around)]
    faces += [tuple(range(around))[::-1], tuple((len(path) - 1) * wide + j for j in range(around))]
    return mesh_object("rope", vertices, faces, uvs, material("laidrope", scan="laidrope"), 80)


def tube(points, radius, mat, closed=False, resolution=5, name="tube", smooth_path=True, step=6):
    """A round pipe through `points`."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = resolution
    curve.resolution_u = step
    curve.use_fill_caps = not closed
    kind = "NURBS" if smooth_path else "POLY"
    spline = curve.splines.new(kind)
    spline.points.add(len(points) - 1)
    for target, point in zip(spline.points, points):
        target.co = (*point, 1)
    spline.use_cyclic_u = closed
    if smooth_path:
        spline.order_u = min(4, len(points))
        spline.use_endpoint_u = not closed
    return _curve_to_object(curve, Matrix(), mat, name, 50)


def pipe(points, radius, mat, bend=0.08, name="pipe"):
    """A pipe with straight runs and rounded elbows."""
    vectors = [Vector(p) for p in points]
    path = [vectors[0]]
    for previous, corner, following in zip(vectors, vectors[1:], vectors[2:]):
        into, out = (previous - corner).normalized(), (following - corner).normalized()
        reach = min(bend, (previous - corner).length / 2, (following - corner).length / 2)
        for k in range(7):
            t = k / 6
            path.append((corner + into * reach) * (1 - t) ** 2 + corner * 2 * t * (1 - t) + (corner + out * reach) * t**2)
    path.append(vectors[-1])
    return tube(path, radius, mat, smooth_path=False, name=name)


def _curve_to_object(curve, matrix, mat, name, smooth):
    source = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(source)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(source)
    return _link(name, mesh, matrix, mat, smooth)


def plate(outline, thickness, matrix, mat, holes=(), bevel=0.004, name="plate"):
    """Flat 2D outline (with holes) in local XY, centred on z=0 and extruded."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.bevel_depth = bevel
    curve.bevel_resolution = 1
    curve.offset = -bevel
    curve.extrude = max(thickness / 2 - bevel, 0)
    for ring in (outline, *holes):
        spline = curve.splines.new("POLY")
        spline.points.add(len(ring) - 1)
        for target, (x, y) in zip(spline.points, ring):
            target.co = (x, y, 0, 1)
        spline.use_cyclic_u = True
    return _curve_to_object(curve, matrix, mat, name, 35)


def circle(radius, segments=64, centre=(0, 0)):
    return [
        (centre[0] + radius * math.cos(k / segments * math.tau), centre[1] + radius * math.sin(k / segments * math.tau))
        for k in range(segments)
    ]


def rounded(width, height, radius, segments=6, centre=(0, 0)):
    points = []
    for quarter, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(segments + 1):
            t = math.radians(90 * (quarter + k / segments))
            points.append((
                centre[0] + sx * (width / 2 - radius) + radius * math.cos(t),
                centre[1] + sy * (height / 2 - radius) + radius * math.sin(t),
            ))
    return points


def moulding(profile, start, end, mat, up=(0, 0, 1), name="moulding"):
    """Extrude (out, up) profile points from `start` to `end`; `out` points to the left of travel."""
    start, end, up = Vector(start), Vector(end), Vector(up)
    along = (end - start).normalized()
    out = up.cross(along)
    bm = bmesh.new()
    rings = [[bm.verts.new(origin + out * u + up * v) for u, v in profile] for origin in (start, end)]
    for i in range(len(profile) - 1):
        bm.faces.new((rings[0][i], rings[1][i], rings[1][i + 1], rings[0][i + 1]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 35)


def quad(corners, mat, name="quad"):
    """A single textured rectangle; corners run bottom-left, bottom-right, top-right, top-left."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(layer.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    return _link(name, mesh, Matrix(), mat, None, keep_uv=True)


def picture(centre, width, height, normal, mat, up=(0, 0, 1), name="picture"):
    centre, normal, up = Vector(centre), Vector(normal).normalized(), Vector(up).normalized()
    right = up.cross(normal).normalized()
    up = normal.cross(right)
    w, h = right * width / 2, up * height / 2
    return quad((centre - w - h, centre + w - h, centre + w + h, centre - w + h), mat, name)


def sew(bm) -> None:
    """Seams that unfold a cube into its top with four flaps, plus its bottom."""
    pattern = bm.faces.layers.int.new(SEWN)
    for face in bm.faces:
        face[pattern] = 1
    for edge in bm.edges:
        a, b = (vertex.co for vertex in edge.verts)
        x, y, z = (abs(p + q) > 1.999 for p, q in zip(a, b))
        edge.seam = (x and y) or (z and (x or y) and a.z < 0)


def cushion(size, at, mat, rot=(0, 0, 0), puff=0.5, wrinkle=0.006, resolution=22, seed=0, name="cushion"):
    """Soft box whose faces bulge and crease like stuffed fabric."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=resolution, use_grid_fill=True)
    sew(bm)
    sx, sy, sz = (s / 2 for s in size)
    for vertex in bm.verts:
        x, y, z = vertex.co
        edge = (1 - abs(x) ** 3.5) * (1 - abs(y) ** 3.5)
        thickness = (1 - puff) + puff * max(edge, 0) ** 0.45
        corner = 1 - 0.06 * (x * x) * (y * y)
        point = Vector((x * sx * corner, y * sy * corner, z * sz * thickness))
        pucker = noise.noise(Vector((point.x * 5 + seed * 9.1, point.y * 5, point.z * 3)))
        fine = noise.noise(Vector((point.x * 14 + seed * 3.7, point.y * 11, seed)))
        vertex.co = point + Vector((0, 0, z * (pucker + 0.5 * fine) * wrinkle))
    bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, place(at, rot), mat, 180)


def pillow(size, at, mat, rot=(0, 0, 0), under=0.5, seed=0, piped=False, name="pillow", cuts=44):
    """A stuffed case: two sheets sewn round a thin edge, pinched to points at the corners and creased towards them. `under` is how far the lower side bulges."""
    sx, sy, sz = (side / 2 for side in size)

    def plan(a, b):
        return Vector((a * sx * (1 - 0.075 * (1 - b * b) * a * a), b * sy * (1 - 0.075 * (1 - a * a) * b * b), 0))

    def point(a, b, side):
        spot = plan(a, b)
        full = max((1 - a * a) * (1 - b * b), 0) ** 0.42
        rim = full * (1 - full) * 4
        round_ = math.atan2(abs(b) * sy, abs(a) * sx) * 9 + noise.noise(Vector((a * 1.5, b * 1.5, seed * 7.3))) * 2.5
        crease = rim * abs(a * b) ** 0.6 * 0.05 * math.sin(round_ * 2 + seed)
        soft = 0.10 * noise.noise(Vector((spot.x * 7 + seed * 3.1, spot.y * 7, side * 2))) + 0.045 * noise.noise(Vector((spot.x * 19 + seed, spot.y * 16, side * 5)))
        spot.z = side * (0.002 + sz * (2 * under if side < 0 else 2 * (1 - under)) * full * (1 + soft) + sz * crease)
        return spot

    steps = [math.sin((k / cuts - 0.5) * math.pi) for k in range(cuts + 1)]
    bm = bmesh.new()
    rows = {side: [[bm.verts.new(point(a, b, side)) for a in steps] for b in steps] for side in (1, -1)}
    for side, grid in rows.items():
        for j in range(cuts):
            for i in range(cuts):
                corners = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
                bm.faces.new(corners if side > 0 else corners[::-1])
    round_edge = [(0, i) for i in range(cuts)] + [(j, cuts) for j in range(cuts)] + [(cuts, i) for i in range(cuts, 0, -1)] + [(j, 0) for j in range(cuts, 0, -1)]
    for (j, i), (l, k) in zip(round_edge, round_edge[1:] + round_edge[:1]):
        bm.faces.new([rows[-1][j][i], rows[-1][l][k], rows[1][l][k], rows[1][j][i]])
        bm.edges.get((rows[-1][j][i], rows[-1][l][k])).seam = True
    sewn = bm.faces.layers.int.new(SEWN)
    for face in bm.faces:
        face[sewn] = 1
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    matrix = place(at, rot)
    if piped:
        tube([matrix @ plan(steps[i], steps[j]) for j, i in round_edge[::2]], 0.0035, mat, closed=True, name="piping", smooth_path=False)
    return _link(name, mesh, matrix, mat, 180)


def settle(pillow_, supports, way=(0, 0, -1), sink=0.3, give=0.008, sag=0.75):
    """Press a pillow along `way` into whatever it rests on, so that it keeps the shape of that and nothing pokes through.

    `sink` is how much of its thickness it goes down by where it touches first, `give` how thin it can be squeezed, `sag` how far what overhangs comes down.
    """
    bpy.context.view_layer.update()
    way = Vector(way).normalized()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    grounds = [BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices], [f.vertices for f in mesh.polygons]) for obj in supports for mesh in [obj.evaluated_get(depsgraph).to_mesh()]]
    world, mesh = pillow_.matrix_world, pillow_.data
    points = [world @ v.co for v in mesh.vertices]
    own = BVHTree.FromPolygons(points, [f.vertices for f in mesh.polygons])
    deep = [p.dot(way) for p in points]
    thick = max(deep) - min(deep)

    def struck(tree, p, start, far):
        hit = tree.ray_cast(p + way * (start - p.dot(way)), way, far)
        return hit[0].dot(way) if hit[0] else None

    top = min(deep) - 0.08
    ground = [min((g for tree in grounds if (g := struck(tree, p, top, 2.0)) is not None), default=None) for p in points]
    under = []
    for p in points:
        hit = own.ray_cast(p + way * (max(deep) + 0.05 - p.dot(way)), -way, 1.0)
        under.append(hit[0].dot(way) if hit[0] else p.dot(way))
    first = min((g - u for g, u in zip(ground, under) if g is not None), default=0)
    drop = first + sink * min(thick, 0.16)
    known = [g for g in ground if g is not None]
    floor = max(known) if known else 0
    ground = [floor if g is None else g for g in ground]
    shift = [drop + sag * max(0, g - u - drop) for g, u in zip(ground, under)]
    near = [[] for _ in points]
    for edge in mesh.edges:
        a, b = edge.vertices
        near[a].append(b), near[b].append(a)
    for _ in range(14):
        shift = [0.4 * s + 0.6 * sum(shift[k] for k in ring) / len(ring) for s, ring in zip(shift, near)]
    back = world.inverted()
    for vertex, p, g, s in zip(mesh.vertices, points, ground, shift):
        clear = g - p.dot(way) - s
        kept = 0.5 * (clear + math.sqrt(clear * clear + 4 * give * give))
        vertex.co = back @ (p + way * (g - kept - p.dot(way)))
    mesh.update()
    return pillow_


def lean_back(pillow_, supports):
    """Push a pillow flat against what stands behind it, then let it down on what is under it."""
    settle(pillow_, supports, way=-(pillow_.matrix_world.to_3x3() @ Vector((0, 0, 1))), sag=0.2)
    settle(pillow_, supports, sink=0.10, sag=0.1)


def quilt(width, height, matrix, mat, cell=0.18, depth=0.035, name="quilt", per_cell=8):
    """Tufted padding in local XY, bulging towards +Z."""
    columns, rows = max(1, round(width / cell)), max(1, round(height / cell))
    nx, ny = columns * per_cell, rows * per_cell
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        line = []
        for i in range(nx + 1):
            u, v = i / per_cell % 1, j / per_cell % 1
            bulge = (4 * u * (1 - u) * 4 * v * (1 - v)) ** 0.32
            line.append(bm.verts.new(((i / nx - 0.5) * width, (j / ny - 0.5) * height, depth * bulge)))
        grid.append(line)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, matrix, mat, 80)


def studs(points, normal, radius, mat, height=0.6, sides=8, name="studs"):
    """Many small domed rivets merged in one mesh; `normal` is one vector or a function of the point."""
    bm = bmesh.new()
    for point in points:
        point = Vector(point)
        facing = Vector(normal(point) if callable(normal) else normal).normalized()
        frame = facing.to_track_quat("Z", "Y").to_matrix()
        rings = []
        for lift, spread in ((0, 1), (0.55, 0.82), (0.9, 0.45)):
            rings.append([
                bm.verts.new(point + frame @ Vector((radius * spread * math.cos(k / sides * math.tau), radius * spread * math.sin(k / sides * math.tau), radius * height * lift)))
                for k in range(sides)
            ])
        tip = bm.verts.new(point + facing * radius * height)
        for lower, upper in zip(rings, rings[1:]):
            for k in range(sides):
                bm.faces.new((lower[k], lower[(k + 1) % sides], upper[(k + 1) % sides], upper[k]))
        for k in range(sides):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 80)


def light(kind, at, energy, color=(1, 1, 1), size=0.1, group="lamps", rot=(0, 0, 0), spot=60, blend=0.5, size_y=None):
    data = bpy.data.lights.new(kind, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
        if size_y:
            data.shape = "RECTANGLE"
            data.size_y = size_y
    elif kind == "SUN":
        data.angle = size
    else:
        data.shadow_soft_size = size
    if kind == "SPOT":
        data.spot_size = math.radians(spot)
        data.spot_blend = blend
    obj = bpy.data.objects.new(kind, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = place(at, rot)
    obj["group"] = group
    return obj


def chop(obj, centre, axis, count=6):
    """Slice a ring into wedges around `axis` so its lightmap islands pack tightly."""
    inverse = obj.matrix_world.inverted()
    centre, axis = inverse @ Vector(centre), (inverse.to_3x3() @ Vector(axis)).normalized()
    side = axis.orthogonal().normalized()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for k in range(count):
        normal = Matrix.Rotation(math.pi * (k + 0.5) / count, 3, axis) @ side
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=centre, plane_no=normal, dist=1e-5)
        bmesh.ops.split_edges(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def line_points(start, end, spacing):
    start, end = Vector(start), Vector(end)
    count = max(1, round((end - start).length / spacing))
    return [start.lerp(end, k / count) for k in range(count + 1)]


def ignore_vertex_colours(mat) -> None:
    """The merge step drops vertex colours, and a missing attribute reads as black."""
    for node in [n for n in mat.node_tree.nodes if n.type == "VERTEX_COLOR"]:
        for output in node.outputs:
            for link in list(output.links):
                socket = link.to_socket
                mat.node_tree.links.remove(link)
                socket.default_value = (1, 1, 1, 1) if socket.type == "RGBA" else 1
        mat.node_tree.nodes.remove(node)


def scanned(asset, at, rot=(0, 0, 0), scale=1.0, only=None, skip=None, ratio=1.0, probe=False):
    """Import a Poly Haven model. `probe` objects skip the lightmap and use the room's light probe."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / asset / f"{asset}.gltf"))
    fresh = [o for o in bpy.data.objects if o not in before]
    matrix = place(at, rot, scale)
    kept = []
    for obj in fresh:
        wanted = obj.type == "MESH" and (not only or any(k in obj.name for k in only)) and not (skip and any(k in obj.name for k in skip))
        if not wanted:
            continue
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix @ world
        obj["keep_uv"] = True
        obj["scan"] = True
        obj["probe"] = probe
        if ratio < 1:
            modifier = obj.modifiers.new("decimate", "DECIMATE")
            modifier.ratio = ratio
        kept.append(obj)
    for obj in fresh:
        if obj not in kept:
            bpy.data.objects.remove(obj)
    for obj in kept:
        for slot in obj.material_slots:
            if slot.material and "unlit" not in slot.material:
                ignore_vertex_colours(slot.material)
                slot.material["unlit"] = "glass" in slot.material.name.lower() and "bottle" not in slot.material.name.lower()
    return kept


def drape(width, depth, centre, supports, mat, frames=55, resolution=0.028, thickness=0.02, wrinkle=0.04, name="drape"):
    """Drop a cloth sheet over `supports` and keep the settled shape."""
    nx, ny = int(width / resolution), int(depth / resolution)
    mesh = bpy.data.meshes.new(name)
    vertices = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = (i / nx - 0.5) * width, (j / ny - 0.5) * depth
            lift = wrinkle * noise.noise(Vector((x * 2.6, y * 2.6, 3.3))) + 0.4 * wrinkle * noise.noise(Vector((x * 7, y * 7, 1)))
            vertices.append((x, y, lift))
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    mesh.from_pydata(vertices, [], faces)
    obj = _link(name, mesh, place(centre), mat, 180)
    for support in supports:
        modifier = support.modifiers.new("collision", "COLLISION")
        support.collision.thickness_outer = 0.012
        support.collision.cloth_friction = 25
        assert modifier
    cloth = obj.modifiers.new("cloth", "CLOTH")
    cloth.settings.quality = 6
    cloth.settings.mass = 0.5
    cloth.settings.tension_stiffness = 25
    cloth.settings.bending_stiffness = 3.5
    cloth.settings.air_damping = 2
    cloth.collision_settings.distance_min = 0.012
    cloth.point_cache.frame_end = frames
    scene = bpy.context.scene
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
    settled = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    obj.data = settled
    for support in supports:
        support.modifiers.clear()
    if thickness:
        shell = obj.modifiers.new("shell", "SOLIDIFY")
        shell.thickness = thickness
        shell.offset = 1
        soft = obj.modifiers.new("soft", "SMOOTH")
        soft.iterations = 3
    settled.shade_smooth()
    scene.frame_set(1)
    return obj
