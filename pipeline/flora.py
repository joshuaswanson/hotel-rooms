"""Plants and huts shared by the treehouse, its canopy and the painted jungle."""

from kit import *
from kit import _link


def leaf_material(name, colour, rough=0.35, translucency=0.35, scan=None):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = material(name, colour, rough, scan=scan)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    glow = nodes.new("ShaderNodeBsdfTranslucent")
    glow.inputs["Color"].default_value = (min(1, colour[0] * 2.2), min(1, colour[1] * 1.9), colour[2], 1)
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = translucency
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    links.new(nodes["Principled BSDF"].outputs["BSDF"], mix.inputs[1])
    links.new(glow.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], output.inputs["Surface"])
    return mat


def frond(rng, length, leaflets, width, droop, lift, mat, name="frond", rachis=0.03):
    """A pinnate leaf growing along +X from the origin, curving down under its own weight."""
    bm = bmesh.new()

    def spine(t):
        return Vector((length * (t - 0.12 * t * t), 0, length * (lift * t - droop * t * t)))

    def ribbon(points, half_widths, across):
        previous = None
        for point, half in zip(points, half_widths):
            pair = (bm.verts.new(point - across * half), bm.verts.new(point + across * half))
            if previous:
                bm.faces.new((previous[0], previous[1], pair[1], pair[0]))
            previous = pair

    steps = 14
    path = [spine(k / steps) for k in range(steps + 1)]
    ribbon(path, [rachis * (1 - 0.85 * k / steps) for k in range(steps + 1)], Vector((0, 1, 0)))
    ribbon(path, [rachis * (1 - 0.85 * k / steps) for k in range(steps + 1)], Vector((0, 0, 1)))
    for k in range(leaflets):
        t = 0.14 + 0.86 * (k + 0.5) / leaflets
        root = spine(t)
        heading = (spine(min(1, t + 0.02)) - spine(t - 0.02)).normalized()
        size = width * (0.35 + 0.65 * math.sin(math.pi * min(1, 0.12 + 0.9 * t)) ** 0.7) * rng.uniform(0.88, 1.1)
        for side in (-1, 1):
            sweep = rng.uniform(0.35, 0.6)
            out = (Vector((0, side, 0)) + heading * sweep + Vector((0, 0, rng.uniform(-0.05, 0.25)))).normalized()
            hang = rng.uniform(0.35, 0.75)
            points = [root + out * size * s + Vector((0, 0, -hang * size * s * s)) for s in (0, 0.3, 0.65, 1.0)]
            blade = size * 0.045 + 0.004
            ribbon(points, [blade * 0.35, blade, blade * 0.8, 0.001], heading)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 180, keep_uv=name == "banana")


def palm_crown(rng, count, length, mat, leaflets=46, width=0.8):
    leaves = []
    for k in range(count):
        young = k / count
        leaf = frond(rng, length * rng.uniform(0.85, 1.05), leaflets, width, droop=0.35 + 0.55 * (1 - young), lift=0.15 + 1.0 * young, mat=mat)
        leaf.matrix_world = Matrix.Rotation(k * 2.399, 4, "Z") @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 4, "X")
        leaves.append(leaf)
    return leaves


def blade_leaf(rng, length, width, mat, droop=0.5, tears=6, name="banana"):
    """A huge paddle leaf, folded along its midrib and torn by the wind."""
    bm = bmesh.new()
    coordinates = bm.loops.layers.uv.new("UVMap")
    place_on_leaf = {}
    rows = 34
    stalk = 0.22
    left, right, middle = [], [], []
    torn = {rng.randrange(5, rows - 2): rng.uniform(0.35, 0.85) for _ in range(tears)}
    for k in range(rows + 1):
        t = k / rows
        s = max(0, (t - stalk) / (1 - stalk))
        half = 0.012 + width * 0.5 * (math.sin(math.pi * s**0.75) ** 0.62 if 0 < s < 1 else 0)
        centre = Vector((length * (t - 0.22 * t * t), 0, length * (0.75 * t - (0.45 + droop) * t * t)))
        wave = 0.03 * width * math.sin(k * 1.9)
        middle.append(bm.verts.new(centre))
        place_on_leaf[middle[-1]] = (0.5, s)
        for side, row in ((-1, left), (1, right)):
            pull = 0.55 if k in torn and side == (1 if k % 2 else -1) else 1.0
            row.append([bm.verts.new(centre + Vector((0.12 * half * f, side * half * f * pull, half * (0.32 * f - 0.42 * f * f) + wave * f))) for f in (0.5, 1.0)])
            for vertex, f in zip(row[-1], (0.5, 1.0)):
                place_on_leaf[vertex] = (0.5 + side * 0.5 * f, s)
    for k in range(rows):
        for row, flip in ((left, True), (right, False)):
            for a, b, c, d in ((middle[k], middle[k + 1], row[k + 1][0], row[k][0]), (row[k][0], row[k + 1][0], row[k + 1][1], row[k][1])):
                face = bm.faces.new((a, b, c, d) if flip else (d, c, b, a))
                for loop in face.loops:
                    loop[coordinates].uv = place_on_leaf[loop.vert]
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 180, keep_uv=name == "banana")


def lay(bm, corners, coordinates, on_end) -> None:
    face = bm.faces.new([vertex for vertex, _, _ in corners])
    face.material_index = 1
    for loop, (_, k, reach) in zip(face.loops, corners):
        loop[coordinates].uv = on_end(k, reach)


def gnarled(points, radii, mat, sides=24, bumps=0.12, frequency=1.3, flutes=0.0, seed=0, step=0.25, name="trunk", keep=None, tile=1.4, sawn=None):
    """An organic limb swept through `points`, with noise and optional buttress flutes; `keep` filters faces by centre.
    `sawn` is the material of its cut ends, a 2 x 2 atlas of log ends."""
    path = [Vector(p) for p in points]
    stations = []
    for index in range(len(path) - 1):
        before, a = path[max(index - 1, 0)], path[index]
        b, after = path[index + 1], path[min(index + 2, len(path) - 1)]
        count = max(2, int((b - a).length / step))
        for k in range(count + (index == len(path) - 2)):
            t = k / count
            point = 0.5 * (2 * a + (b - before) * t + (2 * before - 5 * a + 4 * b - after) * t * t + (3 * a - before - 3 * b + after) * t**3)
            stations.append((point, radii[index] * (1 - t) + radii[index + 1] * t))
    bm = bmesh.new()
    coordinates = bm.loops.layers.uv.new("UVMap")
    wraps = max(1, round(math.tau * max(radii) / tile))
    travelled = [0.0]
    for (a, _), (b, _) in zip(stations, stations[1:]):
        travelled.append(travelled[-1] + (b - a).length)
    rings = []
    side = (stations[1][0] - stations[0][0]).orthogonal().normalized()
    for index, (point, radius) in enumerate(stations):
        ahead = (stations[min(index + 1, len(stations) - 1)][0] - stations[max(index - 1, 0)][0]).normalized()
        side = (side - ahead * side.dot(ahead)).normalized()
        other = ahead.cross(side)
        ring = []
        for k in range(sides):
            t = k / sides * math.tau
            out = side * math.cos(t) + other * math.sin(t)
            spot = point + out * radius
            swell = noise.noise(spot * frequency / max(radius, 0.05) * 0.5 + Vector((seed, 0, 0))) * bumps + noise.noise(spot * 2.1 + Vector((0, seed, 0))) * bumps * 0.35
            if flutes:
                swell += flutes * abs(math.sin(t * 3.5 + 0.8 * noise.noise(point * 0.2 + Vector((seed, 0, 0)))))
            ring.append(bm.verts.new(point + out * radius * (1 + swell)))
        rings.append(ring)
    for lower, upper, low, high in zip(rings, rings[1:], travelled, travelled[1:]):
        for k in range(sides):
            corners = (lower[k], lower[(k + 1) % sides], upper[(k + 1) % sides], upper[k])
            if keep is None or keep(sum((c.co for c in corners), Vector()) / 4):
                face = bm.faces.new(corners)
                for loop, uv in zip(face.loops, ((k, low), (k + 1, low), (k + 1, high), (k, high))):
                    loop[coordinates].uv = (uv[0] / sides * wraps, uv[1] / tile)
    if sawn:
        chance = random.Random(f"{seed}{points[0]}")
        for ring, (point, radius), inner, first in ((rings[0], stations[0], stations[1][0], 1), (rings[-1], stations[-1], stations[-2][0], 0)):
            outward = (point - inner).normalized()
            turn, column, row = chance.random() * math.tau, chance.randrange(2), chance.randrange(2)

            def on_end(k, reach):
                t = k / sides * math.tau + turn
                return (column + 0.5 + 0.495 * reach * math.cos(t)) / 2, (row + 0.5 + 0.495 * reach * math.sin(t)) / 2

            circles = [(reach, [bm.verts.new(point + (v.co - point) * reach + outward * radius * rise) for v in ring]) for reach, rise in ((1, 0), (0.95, 0.04), (0.5, 0.042))]
            for (wide, outer), (narrow, within) in zip(circles, circles[1:]):
                for k in range(sides):
                    corners = [(outer[k], k, wide), (outer[(k + 1) % sides], k + 1, wide), (within[(k + 1) % sides], k + 1, narrow), (within[k], k, narrow)]
                    lay(bm, corners[::-1] if first else corners, coordinates, on_end)
            reach, middle = circles[-1]
            corners = [(vertex, k, reach) for k, vertex in enumerate(middle)]
            lay(bm, corners[::-1] if first else corners, coordinates, on_end)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for surface in (mat, sawn) if sawn else (mat,):
        mesh.materials.append(surface)
    return _link(name, mesh, Matrix(), None, 180, keep_uv=True)


def hut(rng, at, yaw, planks, thatch, pole, lamp, window, radius=2.1, name="hut"):
    """A round lamplit hut on a platform; `at` is the platform centre."""
    parts = [cylinder(radius * 1.55, 0.12, (0, 0, -0.06), planks, segments=20, bevel=0.01)]
    for k in range(10):
        t = k / 10 * math.tau
        parts.append(tube([(1.45 * radius * math.cos(t), 1.45 * radius * math.sin(t), 0), (1.45 * radius * math.cos(t), 1.45 * radius * math.sin(t), 1.0)], 0.035, pole, smooth_path=False, resolution=2))
    for z in (0.5, 0.98):
        parts.append(torus(1.45 * radius, 0.025, (0, 0, z), pole, segments=40, sides=6, sweep=330))
    count = 12
    for k in range(count):
        t0, t1 = k / count * math.tau, (k + 1) / count * math.tau
        a = Vector((radius * math.cos(t0), radius * math.sin(t0), 0))
        b = Vector((radius * math.cos(t1), radius * math.sin(t1), 0))
        parts.append(tube([a, a + Vector((0, 0, 2.2))], 0.07, pole, smooth_path=False, resolution=2))
        middle, turn = (a + b) / 2, math.degrees((t0 + t1) / 2)
        size = (b - a).length
        opening = k % 3 != 1
        parts.append(box((0.06, size, 0.8 if opening else 2.1), (middle.x, middle.y, 0.4 if opening else 1.05), planks, rot=(0, 0, turn), bevel=0))
        if opening:
            parts.append(box((0.02, size, 1.1), (middle.x * 0.96, middle.y * 0.96, 1.35), window, rot=(0, 0, turn), bevel=0))
            parts.append(box((0.05, 0.05, 1.1), (middle.x, middle.y, 1.35), pole, rot=(0, 0, turn), bevel=0))
            parts.append(box((0.05, size, 0.05), (middle.x, middle.y, 1.4), pole, rot=(0, 0, turn), bevel=0))
    for layer in range(4):
        low, high = radius * (1.62 - 0.4 * layer), radius * (1.12 - 0.37 * layer)
        z = 1.95 + layer * 0.72
        parts.append(lathe([(low, z), (low * 0.985, z + 0.13), (max(high, 0.02), z + 0.98), (max(high - 0.1, 0.0), z + 0.9), (low * 0.93, z)], (0, 0, 0), thatch, segments=36, smooth=60))
    for k in range(5):
        t = 0.5 + k / 5 * math.tau
        parts.append(sphere(0.09, (1.5 * radius * math.cos(t), 1.5 * radius * math.sin(t), 1.55), lamp, segments=12))
    frame = place(at, (0, 0, yaw))
    for part in parts:
        part.matrix_world = frame @ part.matrix_world
    return parts
