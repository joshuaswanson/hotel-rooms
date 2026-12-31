"""Korean roofs and paper doors, shared by the house, its walls and the village below."""

import numpy as np
from kit import *
from kit import _link
from ryokan_yard import moved


def stuff():
    return {
        "pine": material("hanokpine", scan="hanokpine", tile=1.3, mapping="grain", bump=0.8),
        "bar": material("latticepine", scan="hanokpine", tile=1.3, mapping="grain", bump=0.8),
        "pale": material("palepine", scan="palepine", tile=1.1, mapping="grain", bump=0.6),
        "wall": material("hoebyeok", scan="hoebyeok", tile=1.9, mapping="world", bump=0.8),
        "floor": material("jangpan", scan="jangpan", tile=2.0, mapping="world", bump=0.7, coat=0.35),
        "paper": material("hanjipaper", (0.9, 0.85, 0.74), 0.92),
        "hanji": material("hanji", scan="hanji", tile=0.6, mapping="world", bump=0.6),
        "glow": material("hanjiglow", (0.95, 0.84, 0.64), 0.9, glow=(1, 0.66, 0.34), power=3.0),
        "tile": material("giwa", (0.062, 0.058, 0.055), 0.62),
        "lime": material("rooflime", (0.62, 0.60, 0.55), 0.9),
        "stone": material("palegranite", scan="palegranite", tile=2.2, mapping="world", bump=0.7),
        "iron": material("castiron", (0.03, 0.03, 0.032), 0.55, 0.7),
        "brass": material("yugi", (0.78, 0.55, 0.24), 0.28, 1),
        "lacquer": material("blacklacquer", (0.012, 0.011, 0.012), 0.3, coat=0.3),
        "pearl": material("najeon", scan="najeon", bump=0.5, coat=0.5),
        "navy": material("navysilk", scan="navysilk", tile=0.62, bump=0.7),
        "rose": material("rosesilk", scan="rosesilk", tile=0.62, bump=0.7),
        "jade": material("jadesilk", scan="jadesilk", tile=0.5, bump=0.7),
        "gold": material("goldsilk", scan="goldsilk", tile=0.5, bump=0.7),
        "cream": material("creamsilk", scan="creamsilk", tile=0.5, bump=0.7),
        "white": material("baekja", (0.80, 0.80, 0.77), 0.16, coat=0.6),
        "celadon": material("celadon", (0.32, 0.46, 0.36), 0.2, coat=0.5),
        "dark": material("shadowgap", (0.012, 0.01, 0.008), 0.95),
    }


def limb(a, b, r0, r1, mat, bow=0.0, sides=20, name="log"):
    """A trunk used as it grew: tapering, a little bowed, never quite round."""
    a, b = Vector(a), Vector(b)
    long, ahead = (b - a).length, (b - a).normalized()
    side = ahead.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.01 else Vector((1, 0, 0))
    up = side.cross(ahead)
    rows, seed = max(3, int(long / 0.18)), random.uniform(0, 90)
    vertices, uvs = [], []
    for k in range(rows + 1):
        t = k / rows
        middle = a + ahead * long * t + up * bow * math.sin(math.pi * t)
        for j in range(sides + 1):
            c = j / sides * math.tau
            r = (r0 + (r1 - r0) * t) * (1 + 0.05 * noise.noise(Vector((math.cos(c) * 1.2 + seed, math.sin(c) * 1.2, long * t * 1.3))))
            vertices.append(middle + (side * math.cos(c) + up * math.sin(c)) * r), uvs.append((j / sides * max(1, round(math.tau * r0 / 1.3 * 2)) / 2 + seed, long * t / 1.3))
    wide = sides + 1
    faces = [(k * wide + j, (k + 1) * wide + j, (k + 1) * wide + j + 1, k * wide + j + 1) for k in range(rows) for j in range(sides)]
    faces += [tuple(range(sides)), tuple(rows * wide + j for j in range(sides))[::-1]]
    log = mesh_object(name, vertices, faces, uvs, mat, 60)
    return log


def slope(place, count, courses, mat, beats=8, bead=0.055, ends=True, name="giwa"):
    """One side of a tiled roof. `place(s, t)` runs along the eaves and up to the ridge; `count` rows of round tiles run up it."""
    vertices, faces = [], []
    profile = []
    for k in range(beats):
        x = k / beats
        near = abs(x - 0.5)
        profile.append((x, bead * math.sqrt(max(1 - (near / 0.24) ** 2, 0)) if near < 0.24 else -0.018 * math.sin((near - 0.24) / 0.26 * math.pi / 2)))
    stations = [(i + x, lift) for i in range(count) for x, lift in profile] + [(count, profile[0][1])]
    steps = [(j + t, drop) for j in range(courses) for t, drop in ((0.0, 0.016), (0.96, 0.0))] if beats > 5 else [(j, 0) for j in range(courses)] + [(courses, 0)]
    for t, drop in steps:
        for s, lift in stations:
            vertices.append(Vector(place(s / count, min(t / courses, 1))) + Vector((0, 0, lift + drop)))
    wide = len(stations)
    faces = [(k * wide + i, k * wide + i + 1, (k + 1) * wide + i + 1, (k + 1) * wide + i) for k in range(len(steps) - 1) for i in range(wide - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    roof = _link(name, mesh, Matrix(), mat, 42)
    if sum(p.normal.z for p in mesh.polygons) < 0:
        mesh.flip_normals()
    parts = [roof]
    if ends:
        for i in range(count):
            a, b = Vector(place((i + 0.5) / count, 0)), Vector(place((i + 0.5) / count, 0.08))
            out = (a - b).normalized()
            disc = lathe([(0, 0.014), (0.026, 0.014), (0.032, 0.006), (0.045, 0.006), (0.052, 0.014), (0.062, 0.012), (0.062, -0.03), (0, -0.03)], (0, 0, 0), mat, segments=16, smooth=35)
            disc.matrix_world = Matrix.Translation(a + Vector((0, 0, 0.012))) @ out.to_track_quat("Z", "Y").to_matrix().to_4x4()
            parts.append(disc)
            c, d = Vector(place(i / count, 0)), Vector(place(min((i + 1) / count, 1), 0))
            shares = np.linspace(-0.25, 0.25, 7)
            rim = [c.lerp(d, x) + Vector((0, 0, -0.018 * math.cos(x * math.tau))) for x in shares]
            low = [p + Vector((0, 0, -0.012 - 0.052 * math.cos(x * math.tau) ** 0.6 if abs(x) < 0.249 else -0.012)) + out * 0.012 for p, x in zip(rim, shares)]
            if 0 < i:
                lip = bpy.data.meshes.new("lip")
                lip.from_pydata(rim + low, [], [(k, 7 + k, 8 + k, k + 1) for k in range(6)])
                piece = _link("lip", lip, Matrix(), mat, 60)
                piece.modifiers.new("thick", "SOLIDIFY").thickness = 0.014
                parts.append(piece)
    return parts


def ridge(path, c, size=1.0, layers=4, horn=0.0):
    """Courses of flat tile laid along the top, bedded in lime and closed with a round one. `horn` turns up the ends."""
    path = [Vector(p) for p in path]
    middle = (len(path) - 1) / 2
    path = [p + Vector((0, 0, horn * (abs(k - middle) / middle) ** 5)) for k, p in enumerate(path)]
    parts = []

    def ribbon(half, low, high, mat):
        vertices = []
        for k, p in enumerate(path):
            ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
            across = Vector((ahead.y, -ahead.x, 0)).normalized()
            vertices += [p + across * s * half * size + Vector((0, 0, z * size)) for s, z in ((-1, low), (1, low), (1, high), (-1, high))]
        n = len(path)
        faces = [(4 * k + i, 4 * k + 4 + i, 4 * k + 4 + (i + 1) % 4, 4 * k + (i + 1) % 4) for k in range(n - 1) for i in range(4)] + [(0, 1, 2, 3), tuple(4 * (n - 1) + i for i in range(4))[::-1]]
        mesh = bpy.data.meshes.new("ridge")
        mesh.from_pydata(vertices, [], faces)
        parts.append(_link("ridge", mesh, Matrix(), mat, 30))

    ribbon(0.10, -0.12, 0.05, c["lime"])
    for k in range(layers):
        ribbon(0.125, 0.05 + 0.042 * k, 0.05 + 0.042 * k + 0.028, c["tile"]), ribbon(0.10, 0.05 + 0.042 * k + 0.028, 0.05 + 0.042 * (k + 1), c["tile"])
    top = 0.05 + 0.042 * layers
    parts.append(tube([p + Vector((0, 0, (top + 0.012) * size)) for p in path], 0.066 * size, c["tile"], resolution=3, smooth_path=False))
    return parts


def paper_leaf(wide, tall, c, panel=0.36, spacing=0.066, wood="pine", glowing=False, double=True):
    """A door of fine upright bars crossed by three bands, papered. Lies in X (across) and Z (up), centred on X and Y."""
    frame, deep = 0.05, 0.036
    parts = [span(s * wide / 2, -deep / 2, 0, s * (wide / 2 - frame), deep / 2, tall, c[wood], bevel=0.004) for s in (-1, 1)]
    inner = wide / 2 - frame
    rails = [(0, 0.07), (tall - 0.055, 0.055)] + ([(panel, 0.045)] if panel else [])
    parts += [span(-inner, -deep / 2 + 0.001, z, inner, deep / 2 - 0.001, z + high, c[wood], bevel=0.003) for z, high in rails]
    if panel:
        parts.append(span(-inner, -0.007, 0.07, inner, 0.007, panel, c["pale" if wood == "pine" else wood], bevel=0))
    low, high = (panel + 0.045 if panel else 0.07), tall - 0.055
    bar = c["bar" if wood == "pine" else wood]
    bars = round(2 * inner / spacing)
    thick = 0.0075 if double else 0.012
    for k in range(1, bars):
        x = -inner + 2 * inner * k / bars
        parts.append(span(x - 0.005, -thick, low, x + 0.005, thick, high, bar, bevel=0))
    space = high - low
    bands = [(low + 0.045, 3), (low + space * 0.5 - spacing, 3), (high - 0.045 - 2 * spacing, 3)] if space > 0.9 else [(low + 0.06, 2), (high - 0.06 - spacing, 2)]
    for start, count in bands:
        for k in range(count):
            z = start + k * spacing
            parts.append(span(-inner, -thick - 0.0006, z - 0.005, inner, thick + 0.0006, z + 0.005, bar, bevel=0))
    sheet_ = quad([(-inner, 0, low), (inner, 0, low), (inner, 0, high), (-inner, 0, high)], c["glow" if glowing else "paper"], "paper")
    if not glowing:
        sheet_["probe"] = True
    parts.append(sheet_)
    return parts


def ring_pull(at, facing, c, size=0.032):
    """A round brass plate with a ring in it."""
    at, facing = Vector(at), Vector(facing)
    frame = Matrix.Translation(at) @ facing.to_track_quat("Z", "Y").to_matrix().to_4x4()
    return moved([lathe([(0, 0.004), (size * 0.8, 0.004), (size, 0.0), (0, 0)], (0, 0, 0), c["iron"], segments=24), torus(size * 0.72, 0.0032, (0, -size * 0.55, 0.0085), c["iron"], segments=24, sides=8), sphere(0.0065, (0, 0, 0.006), c["iron"], segments=12)], frame)
