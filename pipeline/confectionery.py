"""Sweets, biscuits and piped icing, at any size."""

import random

import numpy as np
from castle_house import tube, turned_to
from disco_house import surface
from kit import *
from kit import _curve_to_object, _link

SWEETS = ("cherry", "orange", "lemon", "lime", "grape", "rose", "sky")
SUGARS = {"cherry": (0.85, 0.035, 0.05), "amber": (1.0, 0.42, 0.05), "lemon": (1.0, 0.72, 0.10), "lime": (0.30, 0.72, 0.08), "rose": (1.0, 0.22, 0.42), "sky": (0.14, 0.50, 0.92), "grape": (0.42, 0.12, 0.72)}
rng = random.Random(1812)


def stuff():
    baked = dict(mapping="world")
    return {
        "ginger": material("bakedginger", scan="bakedginger", tile=1.7, **baked),
        "dark": material("darkginger", scan="darkginger", tile=1.5, **baked),
        "short": material("shortcrust", scan="shortcrust", tile=0.62),
        "icing": material("royalicing", scan="royalicing", tile=0.5, coat=0.25),
        "wafer": material("waferbiscuit", scan="waferbiscuit", tile=0.44),
        "mint": material("peppermint", scan="peppermint", coat=0.9),
        "rosemint": material("rosemint", scan="rosemint", coat=0.9),
        "milk": material("milkchoc", scan="milkchoc", tile=0.9, coat=0.35),
        "darkchoc": material("darkchoc", scan="darkchoc", tile=0.9, coat=0.35),
        "white": material("whitechoc", scan="whitechoc", tile=0.9, coat=0.3),
        "sponge": material("spongecake", scan="spongecake", tile=0.42),
        "pretzel": material("pretzelcrust", scan="pretzelcrust", tile=0.7, coat=0.3),
        "salt": material("coarsesalt", (0.92, 0.90, 0.86), 0.25),
        "jam": material("cherryjam", (0.36, 0.006, 0.012), 0.10, coat=1.0),
        "toffee": material("toffee", (0.50, 0.20, 0.035), 0.12, coat=1.0),
        "liquorice": material("liquorice", (0.014, 0.011, 0.012), 0.30, coat=0.6),
        "gold": material("goldfoil", (0.86, 0.60, 0.22), 0.26, 1.0),
        "cinnamon": material("cinnamonbark", scan="darkginger", tile=0.5, tint=(1.25, 0.95, 0.70)),
        "drops": {name: material(f"gumdrop{name}", scan=f"gumdrop{name}", tile=0.11) for name in SWEETS},
        "boiled": {name: material(f"boiled{name}", tuple(0.75 * t for t in SUGARS[name if name in SUGARS else "amber"]), 0.07, coat=1.0) for name in SWEETS},
        "shells": {name: material(f"macaron{name}", tint, 0.62) for name, tint in (("rose", (0.86, 0.42, 0.50)), ("pistachio", (0.55, 0.68, 0.36)), ("violet", (0.56, 0.44, 0.74)), ("lemon", (0.92, 0.74, 0.32)), ("cocoa", (0.26, 0.12, 0.06)), ("sky", (0.42, 0.66, 0.80)))},
    }


def strewn(name, template, matrices, mat, smooth=50, sewn=True):
    """One mesh of many copies of a template `(points, faces)`, each unwrapped in one piece."""
    points, faces = np.array(template[0], float), template[1]
    frames = np.array([np.array(m) for m in matrices])
    placed = np.einsum("nij,kj->nki", frames[:, :3, :3], points) + frames[:, None, :3, 3]
    mesh = bpy.data.meshes.new(name)
    count = len(points)
    mesh.from_pydata(placed.reshape(-1, 3), [], [[k * count + i for i in face] for k in range(len(frames)) for face in faces])
    if sewn:
        mesh.attributes.new(SEWN, "INT", "FACE").data.foreach_set("value", np.ones(len(mesh.polygons), np.int32))
    return _link(name, mesh, Matrix(), mat, smooth)


def turned(profile, segments=14):
    """A template spun from (radius, height) pairs that end on the axis at the top; its underside is left open."""
    points, faces = [], []
    for r, z in profile[:-1]:
        points += [(r * math.cos(k / segments * math.tau), r * math.sin(k / segments * math.tau), z) for k in range(segments)]
    points.append((0, 0, profile[-1][1]))
    for j in range(len(profile) - 2):
        faces += [(j * segments + k, j * segments + (k + 1) % segments, (j + 1) * segments + (k + 1) % segments, (j + 1) * segments + k) for k in range(segments)]
    base = (len(profile) - 2) * segments
    faces += [(base + k, base + (k + 1) % segments, len(points) - 1) for k in range(segments)]
    return points, faces


def upon(spot, normal, size=1.0, turn=None, along=None):
    """Stands a template on a surface."""
    up = Vector(normal).normalized()
    ahead = Vector(along) if along is not None else up.orthogonal()
    ahead = (ahead - up * ahead.dot(up)).normalized()
    frame = Matrix((ahead, up.cross(ahead), up)).transposed().to_4x4()
    scale = Matrix.Diagonal((*((size,) * 3 if isinstance(size, (int, float)) else size), 1))
    return Matrix.Translation(spot) @ frame @ Matrix.Rotation((rng.uniform(0, math.tau) if along is None else 0) if turn is None else turn, 4, "Z") @ scale


GUMDROP = turned([(0.50, 0.0), (0.53, 0.06), (0.515, 0.18), (0.45, 0.42), (0.37, 0.62), (0.26, 0.74), (0.13, 0.80), (0.0, 0.815)], 16)
PEARL = turned([(0.42, 0.0), (0.50, 0.16), (0.47, 0.34), (0.35, 0.52), (0.18, 0.62), (0.0, 0.65)], 12)


def shell_template():
    """A blob of icing as the star nozzle leaves it: fat behind, drawn out to a tail ahead, ribbed along its length."""
    points, faces, rows, sides = [], [], 7, 10
    for j in range(rows + 1):
        s = j / rows
        fat = math.sin(math.pi * min(s / 0.62, 1.0) ** 0.8 / 2) if s < 0.62 else math.cos(math.pi / 2 * (s - 0.62) / 0.38) ** 0.8
        fat = max(fat, 0.05) if s < 1 else 0.05
        x = 0.62 - 1.25 * s
        for k in range(sides):
            a = k / (sides - 1) * math.pi
            r = fat * (1 + 0.10 * math.cos(a * 9))
            points.append((x, -0.50 * r * math.cos(a), 0.56 * r * math.sin(a)))
    for j in range(rows):
        for k in range(sides - 1):
            a = j * sides + k
            faces.append((a, a + sides, a + sides + 1, a + 1))
    return points, [f[::-1] for f in faces]


MORSEL = turned([(0.46, 0.0), (0.50, 0.20), (0.40, 0.52), (0.22, 0.72), (0.0, 0.78)], 8)
SHELL = shell_template()


def spaced(path, gap, closed=False):
    """Even steps along a line, each with the way it is going."""
    points = [Vector(p) for p in path] + ([Vector(path[0])] if closed else [])
    runs = np.cumsum([0] + [(b - a).length for a, b in zip(points, points[1:])])
    count = max(1, round(runs[-1] / gap))
    found = []
    for k in range(count if closed else count + 1):
        s = min(k / count * runs[-1], runs[-1] - 1e-6)
        i = int(np.searchsorted(runs, s, side="right")) - 1
        way = (points[i + 1] - points[i]).normalized()
        found.append((points[i] + way * (s - runs[i]), way))
    return found


def border(c, path, size, normal, closed=False, mat=None, gap=0.62):
    """A shell border, one blob over the tail of the last."""
    facing_ = normal if callable(normal) else lambda p: normal
    frames = [upon(p, facing_(p), (size, size * rng.uniform(0.92, 1.08), size * rng.uniform(0.92, 1.08)), 0, along=way) for p, way in spaced(path, size * gap, closed)]
    return strewn("shells", SHELL, frames, mat or c["icing"], 60)


def piped(c, path, radius, closed=False, mat=None, name="piping"):
    """A plain line of icing. Long straight runs get a point near each end, so that corners stay corners."""
    points = [Vector(p) for p in path]
    held = []
    for a, b in zip(points, points[1:] + points[:1] if closed else points[1:]):
        long = (b - a).length
        held += [a, a.lerp(b, 0.02 / long), a.lerp(b, 1 - 0.02 / long)] if long > 0.12 else [a]
    path = held if closed else [*held, points[-1]]
    return tube(path, radius, mat or c["icing"], closed=closed, resolution=1, step=3, name=name)


def drips(c, path, normal, drop=0.10, thick=0.035, mat=None, seed=0, pitch=0.11, step=0.018, down=(0, 0, -1), lip=0.03):
    """Icing that ran over an edge and set: a rounded lip, and tongues of every length with a bead at the end."""
    dice = random.Random(seed)
    spots = spaced(path, step)
    total = step * (len(spots) - 1)
    lobes, s = [], -pitch / 2
    while s < total + pitch:
        lobes.append((s, pitch * dice.uniform(0.42, 0.78), drop * (0.25 + 1.1 * dice.random() ** 1.8)))
        s += pitch * dice.uniform(0.6, 1.25)
    down, rows = Vector(down), 12
    columns = []
    for k, (p, _) in enumerate(spots):
        out = Vector(normal(p) if callable(normal) else normal).normalized()
        s, reach, fat = k * step, 0.016, 0.0
        for middle, half, long in lobes:
            q = 1 - ((s - middle) / half) ** 2
            if q > 0 and long * math.sqrt(q) > reach:
                reach, fat = 0.016 + long * q ** 0.42, long / drop
        column = [p - out * lip + down * -0.004]
        for j in range(rows + 1):
            t = j / rows
            swell = math.sin(math.pi * min(0.16 + 0.84 * t, 1)) ** 0.55 * (0.72 + 0.28 * t) if t < 1 else 0
            column.append(p + out * (thick * swell * (0.75 + 0.35 * fat * t ** 3)) + down * (reach * t))
        columns.append(column)
    sheet_ = surface("drips", [list(row) for row in zip(*columns)], mat or c["icing"], 80)
    return turned_to(sheet_, Vector(normal(spots[0][0]) if callable(normal) else normal) - down * 0.3)


def rod(path, radius, mat, pitch=None, closed=False, sides=20, cap=True, steps=1):
    """A pulled sugar stick: the stripes in the picture climb round it once every `pitch`."""
    pitch = pitch or radius * 7
    points = [Vector(p) for p in path]
    if steps > 1:
        knots = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]]
        points = [0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t**2 + (3 * b - a - 3 * d + e) * t**3) for a, b, d, e in zip(knots, knots[1:], knots[2:], knots[3:]) for t in np.arange(steps) / steps] + [points[-1]]
    rings = [(p, 1.0) for p in points]
    if cap and not closed:
        head, tail = (points[0] - points[1]).normalized(), (points[-1] - points[-2]).normalized()
        turn = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)[1:]]
        rings = [(points[0] + head * radius * 0.6 * s, max(co, 0.02)) for co, s in reversed(turn)] + rings + [(points[-1] + tail * radius * 0.6 * s, max(co, 0.02)) for co, s in turn]
    verts, uvs, run = [], [], 0.0
    across = None
    for k, (p, fat) in enumerate(rings):
        before, after = rings[max(k - 1, 0)][0], rings[min(k + 1, len(rings) - 1)][0]
        way = (after - before).normalized()
        across = way.orthogonal() if across is None else across - way * across.dot(way)
        across.normalize()
        other = way.cross(across)
        run += (p - before).length
        for j in range(sides + 1):
            a = j / sides * math.tau
            verts.append(p + (across * math.cos(a) + other * math.sin(a)) * radius * fat)
            uvs.append((j / sides, run / pitch))
    wide = sides + 1
    faces = [(k * wide + j, k * wide + j + 1, (k + 1) * wide + j + 1, (k + 1) * wide + j) for k in range(len(rings) - 1) for j in range(sides)]
    stick = mesh_object("stick", verts, faces, uvs, mat, 80)
    stick.data.attributes.new(SEWN, "INT", "FACE").data.foreach_set("value", np.ones(len(faces), np.int32))
    return stick


def cane(c, at, tall, radius=None, turn=0.0, mat=None, hook=None):
    """A candy cane stood on its foot, with its crook turned to `turn`."""
    radius, at = radius or tall * 0.035, Vector(at)
    hook = hook or tall * 0.14
    way = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
    path = [at + Vector((0, 0, z)) for z in np.linspace(0, tall - hook, 14)]
    path += [at + way * (hook - hook * math.cos(t)) + Vector((0, 0, tall - hook + hook * math.sin(t))) for t in np.linspace(0.2, math.pi * 1.06, 18)]
    return rod(path, radius, mat or c["mint"])


def gumdrops(c, spots, size, normal, names=SWEETS, pearls=False):
    """Rows of drops, each colour in one mesh."""
    facing_ = normal if callable(normal) else lambda p: normal
    groups = {}
    for k, spot in enumerate(spots):
        groups.setdefault(names[k % len(names)], []).append(upon(spot, facing_(Vector(spot)), size * rng.uniform(0.95, 1.05)))
    for name, frames in groups.items():
        strewn("gumdrops", PEARL if pearls else GUMDROP, frames, (c["boiled"] if pearls else c["drops"])[name], 60)


def macaron(c, at, radius, flavour, filling=None, frame=None, squash=1.0):
    """Two domed shells with ruffled feet, and something between them."""
    frame, h = frame or Matrix.Translation(at), radius * 0.62 * squash
    shell = c["shells"][flavour]
    parts = []
    for sign in (1, -1):
        profile = [(0.0, 0.10), (0.90, 0.10), (0.985, 0.13), (0.97, 0.20), (0.985, 0.255), (0.955, 0.30), (0.95, 0.36), (0.985, 0.42), (0.99, 0.52), (0.95, 0.66), (0.84, 0.80), (0.64, 0.91), (0.36, 0.975), (0.0, 1.0)]
        dome = lathe([(r * radius, z * h * sign) for r, z in profile], (0, 0, 0), shell, segments=56, smooth=50, name="macaron")
        for vertex in dome.data.vertices:
            x, y, z = vertex.co
            level = abs(z) / h
            if 0.11 < level < 0.32:
                a = math.atan2(y, x)
                push = 1 + 0.022 * noise.noise(Vector((a * 9 + radius * 50, level * 14, sign))) + 0.012 * math.sin(a * 41 + level * 30)
                vertex.co.x, vertex.co.y = x * push, y * push
        parts.append(dome)
    parts.append(lathe([(0, -0.12 * h), (0.90 * radius, -0.12 * h), (0.955 * radius, -0.05 * h), (0.955 * radius, 0.05 * h), (0.90 * radius, 0.12 * h), (0, 0.12 * h)], (0, 0, 0), filling or c["icing"], segments=48))
    for part in parts:
        part.matrix_world = frame
    return parts


def sprinkles(c, spots, size, names=("cherry", "lemon", "sky", "lime", "rose", "orange")):
    """`spots` pairs a place with the way out of the icing there."""
    grain = turned([(0.5, 0.0), (0.5, 0.25), (0.32, 0.46), (0.0, 0.5)], 6)
    stick = ([(z * 2.6, x, y) for x, y, z in grain[0]] + [(-z * 2.6, x, y) for x, y, z in grain[0]], [*grain[1], *(tuple(i + len(grain[0]) for i in f[::-1]) for f in grain[1])])
    for k, name in enumerate(names):
        frames = [upon(spot, out, size, rng.uniform(0, math.tau)) for spot, out in spots[k :: len(names)]]
        if frames:
            strewn("sprinkles", stick, frames, c["boiled"][name], 60, sewn=False)


def donut(c, frame, ring, thick, glaze, count=160, dough=None):
    """A fried ring with a wavy coat of glaze and sprinkles. The hole looks along the frame's z."""
    body = torus(ring, thick, (0, 0, 0), dough or c["short"], segments=72, sides=20, name="donut")
    body.matrix_world = frame
    rows, spots = [], []
    for j in range(15):
        row = []
        for k in range(97):
            a = k / 96 * math.tau
            low = -0.42 - 0.20 * math.sin(a * 5 + 1) * math.sin(a * 3) - 0.12 * math.sin(a * 11)
            t = low + (math.pi - 2 * low) * j / 14
            grown = thick * (1.075 if 0 < j < 14 else 0.98)
            row.append(frame @ Vector(((ring + grown * math.cos(t)) * math.cos(a), (ring + grown * math.cos(t)) * math.sin(a), grown * math.sin(t))))
        rows.append(row)
    coat = surface("glaze", rows, glaze, 80)
    turned_to(coat, frame.to_3x3() @ Vector((0, 0, 1)))
    for _ in range(count):
        a, t = rng.uniform(0, math.tau), rng.uniform(0.25, math.pi - 0.25)
        out = Vector((math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)))
        spots.append((frame @ (Vector((ring * math.cos(a), ring * math.sin(a), 0)) + out * thick * 1.09), frame.to_3x3() @ out))
    sprinkles(c, spots, thick * 0.075)
    return body


def lollipop(c, at, radius, tall, k, turn=0.0, stick=None, thick=0.17):
    """A wound disc on a white stick, facing `turn`."""
    at = Vector(at)
    disc = lolly_disc(radius, k, thick)
    disc.matrix_world = Matrix.Translation(at + Vector((0, 0, tall))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    cylinder(stick or radius * 0.07, tall, at + Vector((0, 0, tall / 2)), material("paperstick", (0.86, 0.83, 0.77), 0.7), segments=14)
    return disc


def lolly_disc(radius, k, thick=0.17):
    """The disc alone, flat, with the winding of its rope raised a little."""
    verts, uvs, faces, rows, sides = [], [], [], 26, 96
    for sign in (1, -1):
        for j in range(rows + 1):
            r = math.sin(j / rows * math.pi / 2) if j < rows else 1.0
            for i in range(sides + 1):
                a = i / sides * math.tau
                lane = (r * 3.4 - sign * a / math.tau) % 1 * 3 % 1
                high = math.sqrt(max(1 - r**8, 0)) * (0.80 + 0.20 * math.sqrt(math.sin(math.pi * lane)))
                verts.append((radius * r * math.cos(a), radius * r * math.sin(a), sign * radius * thick * 0.5 * high))
                uvs.append((0.5 + 0.5 * r * math.cos(a), 0.5 + 0.5 * r * math.sin(a) * sign))
        base = len(verts) - (rows + 1) * (sides + 1)
        for j in range(rows):
            for i in range(sides):
                q = [base + j * (sides + 1) + i, base + (j + 1) * (sides + 1) + i, base + (j + 1) * (sides + 1) + i + 1, base + j * (sides + 1) + i + 1]
                faces.append(tuple(q if sign > 0 else q[::-1]))
    disc = mesh_object("lolly", verts, faces, uvs, material(f"lolly{k}", image=f"lolly{k}.jpg", rough=0.09, coat=1.0), 60)
    disc.data.attributes.new(SEWN, "INT", "FACE").data.foreach_set("value", np.ones(len(disc.data.polygons), np.int32))
    return disc


def salted(c, path, radius, seed=0, count=60):
    """A pretzel rod, baked shiny, with coarse salt."""
    dice = random.Random(seed)
    bar = tube(path, radius, c["pretzel"], resolution=6, name="pretzel", step=8)
    for vertex in bar.data.vertices:
        vertex.co += Vector((noise.noise(vertex.co * 5), noise.noise(vertex.co * 5 + Vector((9, 0, 0))), noise.noise(vertex.co * 5 + Vector((0, 9, 0))))) * radius * 0.13
    cube = ([(x, y, z) for z in (-0.3, 0.7) for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    spots = spaced(path, 0.001)
    frames = []
    for _ in range(count):
        p, way = spots[dice.randrange(len(spots))]
        out = way.orthogonal().normalized()
        out = Matrix.Rotation(dice.uniform(0, math.tau), 3, way) @ out
        frames.append(upon(p + out * radius * 0.99, out, [radius * dice.uniform(0.10, 0.22) for _ in range(3)], dice.uniform(0, 3)))
    strewn("salt", cube, frames, c["salt"], 30, sewn=False)
    return bar


def quill(c, at, way, long, radius):
    """A stick of cinnamon: bark that rolled up from both edges as it dried."""
    outline = []
    for side in (1, -1):
        arm = [(side * radius * 0.5 + (radius * 0.5 - 0.10 * radius * a / 2) * math.cos(a if side > 0 else math.pi - a), (radius * 0.55 - 0.13 * radius * a / 2) * math.sin(a)) for a in np.linspace(-math.pi / 2, 2.5 * math.pi, 26)]
        outline.append(arm)
    for arm in outline:
        rows = [[Matrix.Translation(at) @ Vector(way).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Vector((x, y, z)) for x, y in arm] for z in (-long / 2, long / 2)]
        bark = surface("cinnamon", rows, c["cinnamon"], 80)
        bark.modifiers.new("thick", "SOLIDIFY").thickness = radius * 0.11


def script(text, matrix, tall, mat, bevel=0.006, font="SnellRoundhand.ttc", spacing=1.0):
    """Handwriting in icing, on the flat of `matrix`."""
    curve = bpy.data.curves.new("script", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = text, tall, bevel * 0.4, bevel, 1, 5
    curve.font = bpy.data.fonts.load(f"/System/Library/Fonts/Supplemental/{font}", check_existing=True)
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", spacing
    return _curve_to_object(curve, matrix, mat, "script", 60)


def heart(size, steps=60):
    """Point down, as wide as `size`."""
    return [(size * 0.5 * math.sin(t) ** 3 * 1.0, size * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 32) for t in (k / steps * math.tau for k in range(steps))]


def curl(centre, radius, start, turns, steps=26, grow=0.12):
    """A spiral that winds in."""
    return [(centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)) for a, r in ((start + turns * math.tau * k / steps, radius * (1 - (1 - grow) * k / steps)) for k in range(steps + 1))]
