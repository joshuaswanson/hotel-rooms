"""Everything that comes out of the Christmas box."""

import numpy as np
from kit import *
from kit import _curve_to_object, _link
from bake import project_uvs

gold = lambda: material("goldleaf", (0.83, 0.55, 0.2), 0.24, 1)
RIBBONS = {"red": (0.42, 0.012, 0.016), "gold": (0.66, 0.42, 0.13), "cream": (0.8, 0.72, 0.58), "green": (0.03, 0.17, 0.06)}


def satin(name):
    return material(f"satin_{name}", RIBBONS[name], 0.34)


def strip(path, normals, width, mat, name="ribbon"):
    """A flat band through `path`, lying at right angles to `normals`."""
    path, normals = [Vector(p) for p in path], [Vector(n).normalized() for n in normals]
    vertices, uvs, faces, run = [], [], [], 0.0
    for k, (point, normal) in enumerate(zip(path, normals)):
        ahead = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        across = normal.cross(ahead).normalized() * width / 2
        run += (point - path[max(k - 1, 0)]).length
        vertices += [point - across, point + across]
        uvs += [(0, run / width), (1, run / width)]
    for k in range(len(path) - 1):
        faces.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    band = mesh_object(name, vertices, faces, uvs, mat)
    thick = band.modifiers.new("thick", "SOLIDIFY")
    thick.thickness, thick.offset = 0.0012, 0
    return band


def bow(at, size, mat, facing=(0, 0, 1), up=(0, 1, 0), tails=1.0, seed=0):
    """Two full loops, a knot and two trailing ends."""
    facing, up = Vector(facing).normalized(), Vector(up).normalized()
    side = up.cross(facing).normalized()
    up = facing.cross(side)
    at, rng = Vector(at), random.Random(seed)
    made = []
    for sign in (-1, 1):
        for lift, scale in ((0.1, 1.0), (0.55, 0.72)):
            path, normals = [], []
            for k in range(19):
                t = k / 18
                x = math.sin(math.pi * t) ** 0.8
                y = math.sin(math.tau * t) * 0.3
                point = side * sign * x * size * scale * (1 - 0.2 * lift) + facing * (size * (0.06 + 0.42 * lift * x) + y * size * 0.62) + up * size * scale * (0.28 * x * (0.5 - lift) + 0.04)
                path.append(at + point)
                tilt = math.cos(math.tau * t)
                normals.append(facing * tilt - side * sign * math.sin(math.tau * t) + facing * 0.001)
            made.append(strip(path, normals, size * 0.42, mat, "bow"))
        if tails:
            path = [at + side * sign * size * (0.15 + 0.5 * t) * 1.1 - up * size * tails * 1.15 * t + facing * size * (0.09 + 0.09 * math.sin(t * 5 + sign)) for t in np.linspace(0, 1, 9)]
            made.append(strip(path, [facing + side * 0.2 * math.sin(k) for k in range(9)], size * 0.34, mat, "tail"))
    made.append(sphere(size * 0.17, at + facing * size * 0.17, mat, scale=(1, 1, 0.85), segments=16))
    return made


def present(at, size, wrap, ribbon, turn=0.0, tilt=0.0, seed=0):
    """A wrapped box with creased paper, a crossed ribbon and a bow."""
    width, depth, height = size
    paper = material(wrap, scan=wrap, tile=0.42, bump=0.8)
    band = satin(ribbon)
    rng = random.Random(seed)
    parts = [box(size, (0, 0, height / 2), paper, bevel=0.004, segments=2, name="present")]
    r = 0.0016
    w = min(0.038, min(width, depth) * 0.22)
    off = (rng.uniform(-0.1, 0.1) * width, rng.uniform(-0.1, 0.1) * depth)
    parts.append(box((width + 2 * r, w, height + 2 * r), (0, off[1], height / 2), band, bevel=0.003, name="ribbon"))
    parts.append(box((w, depth + 2 * r, height + 2 * r), (off[0], 0, height / 2), band, bevel=0.003, name="ribbon"))
    parts += bow((off[0], off[1], height + 0.002), min(0.1, 0.34 * min(width, depth) + 0.02), band, up=(math.cos(seed), math.sin(seed), 0), seed=seed)
    if seed % 2:
        tag = material("gifttag", (0.78, 0.7, 0.54), 0.8)
        parts.append(plate(rounded(0.05, 0.075, 0.006), 0.0012, Matrix.Translation((off[0] + 0.07, off[1] - 0.06, height + 0.004)) @ Matrix.Rotation(seed, 4, "Z"), tag, holes=[circle(0.003, 12, (0, 0.03))], bevel=0))
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X")
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = frame @ part.matrix_world
    return parts


BAUBLES = {
    "ruby": ((0.48, 0.008, 0.014), 0.07, 1), "goldball": ((0.86, 0.56, 0.18), 0.1, 1), "silverball": ((0.82, 0.83, 0.85), 0.06, 1),
    "emerald": ((0.03, 0.4, 0.13), 0.12, 1), "matred": ((0.4, 0.012, 0.016), 0.55, 0), "matgold": ((0.7, 0.45, 0.15), 0.5, 1), "midnight": ((0.04, 0.13, 0.5), 0.12, 1),
}


def bauble(at, radius, kind, seed=0):
    colour, rough, metal = BAUBLES[kind]
    mat = material(f"bauble_{kind}", colour, rough, metal, coat=0.6 if not metal else 0)
    at = Vector(at)
    shapes = seed % 9
    if shapes == 7:
        profile = [(0, -1.75)] + [(math.sin(t) ** 1.3, -math.cos(t) * 1.25 - 0.32 * math.exp(-t * 2)) for t in np.linspace(0.12, math.pi, 22)]
    elif shapes == 5:
        profile = [(math.sin(t) * (1 + 0.05 * math.cos(t * 22)), -math.cos(t) * 0.86) for t in np.linspace(0, math.pi, 44)]
    else:
        profile = [(math.sin(t), -math.cos(t)) for t in np.linspace(0, math.pi, 22)]
    lathe([(abs(r) * radius, z * radius) for r, z in profile], at, mat, segments=30, smooth=70)
    top = at + Vector((0, 0, radius * (1.25 if shapes == 7 else 0.86 if shapes == 5 else 1)))
    cylinder(radius * 0.2, radius * 0.24, top + Vector((0, 0, radius * 0.06)), gold(), segments=12, bevel=0.001)
    torus(radius * 0.11, 0.0009, top + Vector((0, 0, radius * 0.27)), gold(), rot=(90, 0, 40 * seed), segments=14, sides=5)
    tube([top + Vector((0, 0, radius * 0.36)), top + Vector((0, 0, radius * 0.36 + 0.035))], 0.0006, gold(), resolution=1)


def candy_cane(at, height, turn=0.0, tilt=0.0):
    """Peppermint stripes wind round the stick, so the coordinates follow it."""
    sugar = material("candystripe", scan="candystripe", tile=0.05, bump=0.2)
    radius, hook = height * 0.045, height * 0.17
    path = [Vector((0, 0, z)) for z in np.linspace(0, height - hook, 16)]
    path += [Vector((hook - hook * math.cos(t), 0, height - hook + hook * math.sin(t))) for t in np.linspace(0.2, math.pi * 1.02, 14)]
    vertices, uvs, faces, run = [], [], [], 0
    for k, point in enumerate(path):
        ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = Vector((0, 1, 0))
        out = side.cross(ahead)
        run += (point - path[max(k - 1, 0)]).length
        cap = 0.55 if k in (0, len(path) - 1) else 1
        for j in range(13):
            angle = j / 12 * math.tau
            vertices.append(point + (side * math.cos(angle) + out * math.sin(angle)) * radius * cap)
            uvs.append((j / 12 * 0.25, run / (radius * 25)))
    for k in range(len(path) - 1):
        for j in range(12):
            a = k * 13 + j
            faces.append((a, a + 13, a + 14, a + 1))
    cane = mesh_object("cane", vertices, faces, uvs, sugar)
    cane.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y")
    return cane


def gingerbread_shape(size):
    """Outline of a gingerbread man as a union of discs, traced from the centre."""
    discs = [(0, 0.78, 0.2)] + [(0, y, 0.19 - 0.02 * abs(y - 0.35)) for y in np.linspace(0.25, 0.55, 7)]
    for side in (-1, 1):
        discs += [(side * x, 0.5 - 0.1 * x, 0.095) for x in np.linspace(0.1, 0.42, 8)]
        discs += [(side * (0.06 + 0.13 * t), 0.25 - 0.32 * t, 0.115) for t in np.linspace(0, 1, 8)]
    outline = []
    for k in range(110):
        angle = k / 110 * math.tau
        heading = (math.cos(angle), math.sin(angle))
        reach = 0
        for x, y, r in discs:
            y -= 0.42
            along = x * heading[0] + y * heading[1]
            gap = x * x + y * y - along * along
            if gap < r * r:
                reach = max(reach, along + math.sqrt(r * r - gap))
        outline.append((heading[0] * reach * size, heading[1] * reach * size))
    return outline


def gingerbread_man(matrix, size):
    dough, icing = material("gingerbread", scan="gingerbread", tile=0.2), material("icing", (0.86, 0.83, 0.78), 0.5)
    plate(gingerbread_shape(size), size * 0.075, matrix, dough, bevel=size * 0.02)
    front = matrix @ Matrix.Translation((0, 0, size * 0.04))
    dots = [(-0.06, 0.4), (0.06, 0.4), (0, 0.1), (0, 0), (0, -0.1)]
    studs([front @ Vector((x * size, y * size, 0)) for x, y in dots], matrix.to_3x3() @ Vector((0, 0, 1)), size * 0.022, icing)
    for points in ([(-0.07 + 0.14 * t, 0.31 - 0.035 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)], *[[(s * (0.33 + 0.02 * (k % 2)), 0.0 + 0.026 * k - 0.02) for k in range(6)] for s in (-1, 1)]):
        tube([front @ Vector((x * size, y * size, 0)) for x, y in points], size * 0.011, icing, resolution=2)


def stocking(at, mat, facing=(0, -1, 0), size=0.46, turn=0.0, seed=0):
    """A knitted sock, stuffed at the toe, with a fur cuff."""
    fur = material("whitefur", scan="whitefur", tile=0.16, bump=1.6)
    path = [((0, 0), 0.088), ((0.0, -0.1), 0.085), ((0.004, -0.2), 0.08), ((0.01, -0.28), 0.081), ((0.03, -0.345), 0.087), ((0.075, -0.385), 0.083), ((0.13, -0.395), 0.074), ((0.18, -0.39), 0.064), ((0.21, -0.385), 0.045), ((0.225, -0.383), 0.012)]
    scale, rng = size / 0.46, random.Random(seed)
    normal = Vector(facing).normalized()
    side = Vector((0, 0, 1)).cross(normal)
    frame = Matrix.Translation(at) @ Matrix((side, Vector((0, 0, 1)), normal)).transposed().to_4x4() @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    centres = [Vector((x, y, 0)) for (x, y), _ in path]
    vertices, uvs, faces, run = [], [], [], 0
    steps = 60
    for k in range(steps + 1):
        s = k / steps * (len(path) - 1)
        i = min(int(s), len(path) - 2)
        f = s - i
        point = centres[i].lerp(centres[i + 1], f)
        radius = path[i][1] * (1 - f) + path[i + 1][1] * f
        ahead = (centres[min(i + 1, len(path) - 1)] - centres[max(i - 1, 0)]).lerp(centres[min(i + 2, len(path) - 1)] - centres[i], f).normalized()
        out = Vector((ahead.y, -ahead.x, 0))
        run += (point - vertices_centre).length if k else 0
        vertices_centre = point
        for j in range(25):
            angle = j / 24 * math.tau
            wobble = 1 + 0.05 * noise.noise(Vector((math.cos(angle) + seed, k * 0.12, math.sin(angle))))
            flat = 0.62 + 0.2 * min(1, k / steps * 1.6)
            vertices.append(frame @ (point + (out * math.cos(angle) + Vector((0, 0, 1)) * math.sin(angle) * flat) * radius * wobble))
            uvs.append((j / 24, -run / 0.5))
    for k in range(steps):
        for j in range(24):
            a = k * 25 + j
            faces.append((a, a + 25, a + 26, a + 1))
    mesh_object("stocking", vertices, faces, uvs, mat)
    cuff = lathe([(0.082, -0.045), (0.098, -0.05), (0.107, -0.02), (0.107, 0.03), (0.098, 0.055), (0.084, 0.05), (0.08, 0)], (0, 0, 0), fur, segments=40, smooth=80)
    cuff.matrix_world = frame @ Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Diagonal((1.0, 0.72, 1.0, 1.0))
    tube([frame @ Vector((-0.085, 0.04, 0)), frame @ Vector((-0.1, 0.1, 0.0)), frame @ Vector((-0.075, 0.1, 0.0)), frame @ Vector((-0.08, 0.04, 0))], 0.004, satin("red"), resolution=2)


def candle(at, radius, height, wax_colour=(0.78, 0.68, 0.5), glow=1.0):
    """Wax lit from within near the flame, a wick and a flame."""
    name = f"wax_{wax_colour[0]:.2f}"
    wax = material(name, wax_colour, 0.45)
    at = Vector(at)
    lathe([(0, 0), (radius, 0), (radius, height), (radius * 0.86, height + 0.002), (radius * 0.7, height - 0.006), (0, height - 0.007)], at, wax, segments=28)
    tube([at + Vector((0, 0, height - 0.008)), at + Vector((0.001, 0, height + 0.01))], 0.001, material("wick", (0.02, 0.015, 0.01), 0.9), resolution=1)
    FLAMES.append(at + Vector((0, 0, height + 0.006)))
    light("POINT", at + Vector((0, 0, height + 0.028)), 0.9 * glow, (1, 0.55, 0.2), 0.01, group="fire")


FLAMES = []


def tree_star(at, radius):
    """Faceted gold star for the top of the tree."""
    glow = material("treestar", (0.9, 0.6, 0.2), 0.2, 1, glow=(1.0, 0.6, 0.2), power=1.6)
    at = Vector(at)
    vertices, faces = [at + Vector((0, 0.035, 0)), at - Vector((0, 0.035, 0))], []
    for k in range(10):
        r = radius if k % 2 == 0 else radius * 0.42
        vertices.append(at + Vector((r * math.sin(k * math.pi / 5), 0, r * math.cos(k * math.pi / 5))))
    for k in range(10):
        a, b = 2 + k, 2 + (k + 1) % 10
        faces += [(0, a, b), (1, b, a)]
    star = mesh_object("treestar", vertices, faces, [(0, 0)] * 12, glow, None)
    turn = Matrix.Translation(at) @ Matrix.Rotation(math.radians(55), 4, "Z") @ Matrix.Translation(-at)
    star.matrix_world = turn
    cylinder(0.012, 0.12, at - Vector((0, 0, radius * 0.6)), gold(), segments=12)
    light("POINT", at + turn.to_3x3() @ Vector((0, 0.12, 0)), 3, (1, 0.62, 0.28), 0.05)


def nutcracker(at, height, turn=0.0, coat="red"):
    """A turned and painted wooden soldier."""
    s = height / 1.0
    lacquer = lambda name, colour: material(f"lacquer_{name}", colour, 0.28, coat=0.5)
    red, black, white = lacquer("red", (0.36, 0.012, 0.015)), lacquer("black", (0.012, 0.012, 0.014)), lacquer("white", (0.76, 0.72, 0.64))
    skin, blue, green = lacquer("skin", (0.75, 0.42, 0.26)), lacquer("blue", (0.015, 0.045, 0.2)), lacquer("green", (0.012, 0.13, 0.045))
    body, trousers = (red, blue) if coat == "red" else (green, white)
    fur = material("beardfur", scan="whitefur", tile=0.09, bump=1.8)
    parts = []
    add = parts.append
    add(box((0.3, 0.24, 0.05), (0, 0, 0.025), green if coat == "red" else red, bevel=0.012)), add(box((0.26, 0.2, 0.02), (0, 0, 0.058), gold(), bevel=0.006))
    for side in (-1, 1):
        x = side * 0.058
        add(sphere(0.05, (x, -0.025, 0.09), black, scale=(0.85, 1.45, 0.75), segments=24))
        add(lathe([(0.04, 0.07), (0.043, 0.14), (0.05, 0.225), (0.054, 0.23), (0.054, 0.245), (0, 0.245)], (x, 0, 0), black, segments=24))
        add(cylinder(0.044, 0.17, (x, 0, 0.33), trousers, segments=24)), add(box((0.006, 0.006, 0.165), (x + side * 0.044, 0, 0.33), gold(), bevel=0.001))
        add(sphere(0.052, (side * 0.138, 0, 0.625), body, segments=22))
        add(torus(0.043, 0.008, (side * 0.146, 0, 0.6), gold(), segments=24, sides=6))
        add(cylinder(0.034, 0.2, (side * 0.15, 0, 0.52), body, segments=20)), add(cylinder(0.038, 0.035, (side * 0.15, 0, 0.425), gold(), segments=20)), add(sphere(0.034, (side * 0.15, -0.004, 0.392), white, segments=18))
        for k in range(9):
            add(box((0.007, 0.007, 0.03), (side * 0.138 + 0.047 * math.cos(k * 0.7), 0.047 * math.sin(k * 0.7), 0.595), gold(), bevel=0.001))
    add(lathe([(0, 0.41), (0.108, 0.41), (0.112, 0.43), (0.098, 0.47), (0.1, 0.56), (0.112, 0.63), (0.095, 0.665), (0, 0.67)], (0, 0, 0), body, segments=40))
    add(torus(0.102, 0.012, (0, 0, 0.462), black, segments=40, sides=8)), add(box((0.045, 0.012, 0.035), (0, -0.112, 0.462), gold(), bevel=0.003))
    for z in (0.505, 0.55, 0.595):
        for side in (-1, 1):
            add(sphere(0.009, (side * 0.035, -0.103 - 0.06 * (z - 0.5), z), gold(), segments=12))
        add(tube([(-0.035, -0.103 - 0.06 * (z - 0.5), z), (0, -0.112 - 0.06 * (z - 0.5), z - 0.004), (0.035, -0.103 - 0.06 * (z - 0.5), z)], 0.0035, gold(), resolution=2))
    add(cylinder(0.088, 0.17, (0, 0, 0.755), skin, segments=40, bevel=0.02))
    add(box((0.062, 0.03, 0.05), (0, -0.082, 0.715), white, bevel=0.004))
    for k in range(6):
        add(box((0.0016, 0.004, 0.034), (-0.025 + 0.01 * k, -0.0975, 0.72), black, bevel=0))
    add(box((0.056, 0.004, 0.0025), (0, -0.0975, 0.717), black, bevel=0))
    add(sphere(0.016, (0, -0.094, 0.752), skin, scale=(0.85, 1.25, 1), segments=16))
    for side in (-1, 1):
        add(sphere(0.0145, (side * 0.032, -0.08, 0.782), white, scale=(1, 0.6, 1), segments=16)), add(sphere(0.0072, (side * 0.032, -0.0875, 0.782), black, scale=(1, 0.5, 1), segments=12))
        add(tube([(side * 0.018, -0.088, 0.803), (side * 0.034, -0.086, 0.811), (side * 0.05, -0.075, 0.803)], 0.004, black, resolution=2))
        add(tube([(side * 0.004, -0.097, 0.739), (side * 0.03, -0.1, 0.742), (side * 0.055, -0.083, 0.752), (side * 0.062, -0.075, 0.765)], 0.0075, black, resolution=3))
    add(cushion((0.1, 0.05, 0.12), (0, -0.075, 0.648), fur, puff=0.6, resolution=10, wrinkle=0.012))
    add(lathe([(0.086, 0.72), (0.1, 0.73), (0.102, 0.8), (0.09, 0.828)], (0, 0.004, 0), fur, rot=(0, 0, 0), segments=30, sweep=180))
    add(lathe([(0, 0.99), (0.092, 0.985), (0.1, 0.975), (0.09, 0.9), (0.09, 0.845), (0.096, 0.838), (0.096, 0.828), (0, 0.828)], (0, 0, 0), black, segments=40)), add(torus(0.093, 0.007, (0, 0, 0.85), gold(), segments=40, sides=8)), add(torus(0.097, 0.006, (0, 0, 0.972), gold(), segments=40, sides=8))
    add(box((0.14, 0.05, 0.008), (0, -0.095, 0.836), black, bevel=0.003, rot=(14, 0, 0))), add(lathe([(0, 0.02), (0.026, 0), (0, -0.026)], (0, -0.094, 0.91), gold(), rot=(90, 0, 0), segments=8))
    add(sphere(0.022, (0, -0.075, 1.0), red, segments=16))
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s, 4)
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = frame @ part.matrix_world


def gingerbread_house(at, turn=0.0, scale=1.0):
    dough, icing = material("gingerbread", scan="gingerbread", tile=0.2), material("icing", (0.86, 0.83, 0.78), 0.5)
    pane = material("sugarpane", (0.9, 0.55, 0.15), 0.2, glow=(1.0, 0.5, 0.12), power=2.5)
    sweets = [material(f"sweet_{k}", c, 0.12, coat=0.6) for k, c in enumerate(((0.6, 0.02, 0.03), (0.04, 0.35, 0.08), (0.85, 0.5, 0.05), (0.75, 0.72, 0.66)))]
    parts = []
    add = parts.append
    W, D, H, R = 0.11, 0.14, 0.12, 0.215
    add(cylinder(0.21, 0.012, (0, 0, 0.006), material("cakeboard", (0.7, 0.68, 0.62), 0.4), segments=60))
    snow = cylinder(0.195, 0.008, (0, 0, 0.0155), icing, segments=60, bevel=0.004)
    add(snow)
    upright = lambda y: Matrix.Translation((0, y, 0.018)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    gable = [(-W, 0), (W, 0), (W, H), (0, R), (-W, H)]
    door = [(-0.022, 0.004), (0.022, 0.004), (0.022, 0.06), (0.012, 0.074), (-0.012, 0.074), (-0.022, 0.06)]
    window = lambda x, z: [(x - 0.017, z - 0.02), (x + 0.017, z - 0.02), (x + 0.017, z + 0.02), (x - 0.017, z + 0.02)]
    for sign in (-1, 1):
        add(plate(gable, 0.01, upright(sign * D), dough, holes=[door, window(-0.062, 0.07), window(0.062, 0.07)] if sign < 0 else [], bevel=0.0015))
        add(span(sign * W - 0.005, -D, 0.018, sign * W + 0.005, D, 0.018 + H, dough, bevel=0.002))
    add(box((0.15, 0.002, 0.1), (0, -D + 0.012, 0.08), pane, bevel=0))
    pitch = math.atan2(R - H, W)
    slope = math.hypot(R - H, W) + 0.035
    for sign in (-1, 1):
        roof = Matrix.Translation((sign * (W / 2 + 0.01), 0, 0.018 + (H + R) / 2 + 0.002)) @ Matrix.Rotation(sign * pitch, 4, "Y")
        slab = box((slope, 2 * D + 0.05, 0.011), (0, 0, 0), dough, bevel=0.002)
        slab.matrix_world = roof
        add(slab)
        for row in range(4):
            x = sign * (-slope / 2 + 0.02 + row * slope / 4.1)
            edge = [roof @ Vector((x + sign * 0.012 * abs(math.sin(k * math.pi / 6)), -D - 0.02 + k * (2 * D + 0.04) / 48, 0.007)) for k in range(49)]
            add(tube(edge, 0.0034, icing, resolution=2, smooth_path=False))
            points = [roof @ Vector((x + sign * 0.026, -D + 0.012 + k * (2 * D - 0.02) / 9, 0.006)) for k in range(10)]
            for colour in range(4):
                add(studs(points[(colour + row) % 4 :: 4], roof.to_3x3() @ Vector((0, 0, 1)), 0.0085, sweets[colour], height=0.8, sides=12))
        for end in (-1, 1):
            add(tube([(sign * (W + 0.006), end * (D + 0.004), 0.018), (sign * (W + 0.006), end * (D + 0.004), 0.018 + H)], 0.006, icing, resolution=2))
        drip = []
        for k in range(61):
            drip.append(roof @ Vector((sign * slope / 2, -D - 0.025 + k * (2 * D + 0.05) / 60, -0.002 - 0.016 * abs(math.sin(k * 0.8)) * (0.5 + 0.5 * math.sin(k * 0.37)))))
        add(tube(drip, 0.0052, icing, resolution=2, smooth_path=False))
    add(tube([(0, -D - 0.026, 0.018 + R + 0.012), (0, D + 0.026, 0.018 + R + 0.012)], 0.008, icing, resolution=3))
    for sign in (-1, 1):
        add(tube([(sign * (W + 0.02), -D - 0.026, 0.018 + H - 0.018), (0, -D - 0.026, 0.018 + R + 0.01)], 0.0062, icing, resolution=2, smooth_path=False))
        for cx in (sign * 0.062,):
            add(tube([(cx + a, -D - 0.006, 0.088 + b) for a, b in ((-0.019, -0.022), (0.019, -0.022), (0.019, 0.022), (-0.019, 0.022), (-0.019, -0.022))], 0.0028, icing, resolution=2, smooth_path=False))
            add(tube([(cx, -D - 0.006, 0.067), (cx, -D - 0.006, 0.109)], 0.0018, icing, resolution=1)), add(tube([(cx - 0.018, -D - 0.006, 0.088), (cx + 0.018, -D - 0.006, 0.088)], 0.0018, icing, resolution=1))
    add(tube([(x, -D - 0.006, 0.018 + z) for x, z in (door[0], door[5], door[4], door[3], door[2], door[1])], 0.0036, icing, resolution=2, smooth_path=False))
    add(box((0.04, 0.045, 0.09), (0.062, 0.06, 0.24), dough, bevel=0.003)), add(cushion((0.052, 0.057, 0.022), (0.062, 0.06, 0.288), icing, puff=0.6, resolution=6))
    for k in range(10):
        angle = -1.95 + k * 0.045 * 9
        point = Vector((0.172 * math.cos(angle), 0.172 * math.sin(angle), 0.03))
        if abs(point.x) > 0.045 or point.y > 0:
            add(sphere(0.0135, point, sweets[k % 4], segments=16))
    for x, y in ((-0.15, -0.09), (0.155, -0.04), (-0.14, 0.09)):
        for k in range(4):
            add(lathe([(0.032 - 0.007 * k, 0), (0.012 - 0.0025 * k, 0.028), (0, 0.032)], (x, y, 0.018 + 0.019 * k), material("piped_green", (0.05, 0.25, 0.08), 0.5), segments=14, smooth=80))
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = frame @ part.matrix_world


def train(centre, radius):
    """An engine, tender and three wagons on a ring of track. Returns the parts that travel."""
    centre = Vector(centre)
    steel, sleeper = material("trackrail", (0.5, 0.48, 0.45), 0.3, 1), material("sleeper", (0.09, 0.05, 0.028), 0.7)
    lacquer = lambda name, colour: material(f"lacquer_{name}", colour, 0.28, coat=0.5)
    red, black, green, cream, blue = lacquer("red", (0.36, 0.012, 0.015)), lacquer("black", (0.012, 0.012, 0.014)), lacquer("green", (0.012, 0.13, 0.045)), lacquer("white", (0.76, 0.72, 0.64)), lacquer("blue", (0.015, 0.045, 0.2))
    brass = gold()
    gauge = 0.034
    for side in (-1, 1):
        chop(torus(radius + side * gauge, 0.0035, centre + Vector((0, 0, 0.0155)), steel, segments=160, sides=6), centre, (0, 0, 1), 6)
    for k in range(108):
        angle = k / 108 * math.tau
        box((0.1, 0.017, 0.01), centre + Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.006)), sleeper, rot=(0, 0, math.degrees(angle)), bevel=0.002)
    moving = []

    def carriage(behind, build):
        parts = []
        build(parts.append)
        angle = -behind / radius
        frame = Matrix.Translation(centre) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation((radius, 0, 0.019)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
        bpy.context.view_layer.update()
        for part in parts:
            part.matrix_world = frame @ part.matrix_world
        moving.extend(parts)

    def wheels(add, places, r, mat=black):
        for x in places:
            for side in (-1, 1):
                add(cylinder(r, 0.007, (x, side * gauge, r), mat, rot=(90, 0, 0), segments=28)), add(torus(r * 0.82, 0.0018, (x, side * (gauge + 0.004), r), red, rot=(90, 0, 0), segments=28, sides=5)), add(cylinder(r * 0.2, 0.011, (x, side * gauge, r), brass, rot=(90, 0, 0), segments=12))
                for k in range(3):
                    add(box((r * 1.6, 0.002, 0.003), (x, side * (gauge + 0.0035), r), red, rot=(0, 60 * k, 0), bevel=0))
            add(cylinder(0.003, gauge * 2, (x, 0, r), steel, rot=(90, 0, 0), segments=8, bevel=0))

    def engine(add):
        add(box((0.25, 0.062, 0.012), (0, 0, 0.045), red, bevel=0.003)), add(cylinder(0.034, 0.155, (0.035, 0, 0.088), green, rot=(0, 90, 0), segments=36, bevel=0.003))
        for x in (-0.035, 0.012, 0.06):
            add(torus(0.0345, 0.002, (x, 0, 0.088), brass, rot=(0, 90, 0), segments=36, sides=6))
        add(cylinder(0.036, 0.02, (0.12, 0, 0.088), black, rot=(0, 90, 0), segments=36)), add(sphere(0.012, (0.131, 0, 0.088), brass, segments=14))
        add(lathe([(0.011, 0), (0.0105, 0.035), (0.016, 0.043), (0.0175, 0.052), (0.012, 0.052), (0.008, 0.03)], (0.098, 0, 0.118), black, segments=24)), add(torus(0.0165, 0.002, (0.098, 0, 0.168), brass, segments=24, sides=6))
        add(sphere(0.016, (0.05, 0, 0.122), brass, scale=(1, 1, 1.1), segments=20)), add(cylinder(0.005, 0.02, (0.012, 0, 0.13), brass, segments=12))
        for side in (-1, 1):
            add(span(-0.115, side * 0.036 - 0.002, 0.05, -0.045, side * 0.036 + 0.002, 0.095, green, bevel=0.001)), add(span(-0.049, side * 0.036 - 0.002, 0.095, -0.045, side * 0.036 + 0.002, 0.14, green, bevel=0.0005)), add(span(-0.115, side * 0.036 - 0.002, 0.095, -0.111, side * 0.036 + 0.002, 0.14, green, bevel=0.0005))
            add(tube([(-0.05, side * (gauge + 0.0095), 0.028), (0.06, side * (gauge + 0.0095), 0.026)], 0.0025, steel, resolution=2)), add(box((0.035, 0.015, 0.02), (0.1, side * 0.036, 0.045), black, bevel=0.003))
        add(span(-0.049, -0.036, 0.05, -0.045, 0.036, 0.14, green, bevel=0.001)), add(plate([(0.045 * math.cos(t), 0.018 * math.sin(t)) for t in np.linspace(0, math.pi, 17)], 0.085, Matrix.Translation((-0.08, 0, 0.138)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), red, bevel=0.0015))
        add(box((0.006, 0.075, 0.016), (0.128, 0, 0.04), red, bevel=0.002)), add(cylinder(0.009, 0.014, (0.132, 0, 0.128), brass, rot=(0, 90, 0), segments=18)), add(sphere(0.0072, (0.139, 0, 0.128), material("headlamp", (1, 0.8, 0.5), 0.3, glow=(1.0, 0.66, 0.3), power=14), segments=12))
        wheels(add, (-0.075, -0.01, 0.05), 0.027), wheels(add, (0.1,), 0.016)

    def tender(add):
        add(box((0.13, 0.066, 0.01), (0, 0, 0.034), black, bevel=0.002)), add(box((0.12, 0.066, 0.042), (0, 0, 0.061), green, bevel=0.004)), add(box((0.122, 0.068, 0.003), (0, 0, 0.076), brass, bevel=0.001))
        rng = random.Random(3)
        for _ in range(46):
            add(box((0.014, 0.013, 0.011), (rng.uniform(-0.05, 0.05), rng.uniform(-0.024, 0.024), 0.084 + rng.uniform(0, 0.008)), black, rot=(rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 90)), bevel=0.002))
        wheels(add, (-0.038, 0.038), 0.018)

    def wagon(colour, load):
        def build(add):
            add(box((0.15, 0.066, 0.01), (0, 0, 0.034), black, bevel=0.002))
            for side in (-1, 1):
                add(box((0.146, 0.004, 0.038), (0, side * 0.034, 0.058), colour, bevel=0.001)), add(box((0.004, 0.066, 0.038), (side * 0.072, 0, 0.058), colour, bevel=0.001)), add(box((0.148, 0.0055, 0.004), (0, side * 0.034, 0.077), brass, bevel=0.0005))
            load(add), wheels(add, (-0.045, 0.045), 0.018)
        return build

    def gifts(add):
        for index, (x, size, wrap, tie) in enumerate(((-0.042, 0.048, "wrapflake", "gold"), (0.008, 0.044, "wrapfir", "red"), (0.05, 0.036, "wrapgreen", "cream"))):
            for part in present((x, 0.002 * index, 0.04), (size, size, size * 0.95), wrap, tie, turn=12 * index, seed=2 * index):
                add(part)

    def logs(add):
        for x, z in ((-0.022, 0.05), (0, 0.05), (0.022, 0.05), (-0.011, 0.069), (0.011, 0.069), (0, 0.088)):
            add(cylinder(0.0105, 0.135, (0, x, z), material("trainlog", (0.23, 0.13, 0.07), 0.85), rot=(0, 90, 0), segments=12, bevel=0.002))

    def coach(add):
        add(box((0.17, 0.066, 0.01), (0, 0, 0.034), black, bevel=0.002)), add(box((0.166, 0.068, 0.028), (0, 0, 0.053), red, bevel=0.002)), add(box((0.166, 0.068, 0.014), (0, 0, 0.107), red, bevel=0.002))
        window = material("coachlight", (1, 0.7, 0.35), 0.4, glow=(1.0, 0.55, 0.2), power=4)
        add(box((0.158, 0.06, 0.036), (0, 0, 0.083), window, bevel=0))
        for k in range(6):
            add(box((0.008, 0.069, 0.036), (-0.079 + k * 0.0316, 0, 0.083), red, bevel=0.0005))
        add(plate([(0.04 * math.cos(t), 0.016 * math.sin(t)) for t in np.linspace(0, math.pi, 17)], 0.18, Matrix.Translation((0, 0, 0.113)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), cream, bevel=0.0015)), wheels(add, (-0.055, 0.055), 0.018)

    carriage(0, engine), carriage(0.215, tender), carriage(0.38, coach), carriage(0.565, wagon(blue, gifts)), carriage(0.735, wagon(green, logs))
    for part in moving:
        if part.modifiers:
            part.data = bpy.data.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            part.modifiers.clear()
    return moving


def cocoa(at, turn=0.0, scale=1.0, colour=(0.45, 0.02, 0.025)):
    """A mug with marshmallows and a cinnamon stick."""
    glaze = material(f"mug_{colour[0]:.2f}", colour, 0.16, coat=0.5)
    at = Vector(at)
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    put = lambda obj: setattr(obj, "matrix_world", frame @ obj.matrix_world)
    parts = [lathe([(0, 0), (0.034, 0), (0.039, 0.005), (0.042, 0.03), (0.043, 0.088), (0.0415, 0.0905), (0.039, 0.088), (0.038, 0.03), (0, 0.012)], (0, 0, 0), glaze, segments=48)]
    parts.append(tube([(0.041, 0, 0.074), (0.063, 0, 0.076), (0.071, 0, 0.05), (0.06, 0, 0.026), (0.041, 0, 0.022)], 0.0055, glaze, resolution=4))
    parts.append(cylinder(0.0385, 0.002, (0, 0, 0.078), material("cocoa", (0.12, 0.045, 0.02), 0.3), segments=36, bevel=0))
    soft = material("marshmallow", (0.86, 0.81, 0.74), 0.8)
    for k, (x, y) in enumerate(((-0.012, 0.008), (0.012, 0.014), (0.004, -0.014), (-0.02, -0.012), (0.022, -0.006), (0, 0.027))):
        parts.append(cylinder(0.0085, 0.014, (x, y, 0.083), soft, rot=(30 * k, 25 * (k % 3), 40 * k), segments=16, bevel=0.003))
    parts.append(tube([(-0.02, 0.018, 0.05), (-0.034, 0.03, 0.135)], 0.0045, material("cinnamon", (0.28, 0.11, 0.04), 0.8), resolution=3))
    bpy.context.view_layer.update()
    for part in parts:
        put(part)


def word(text, at, height, mat, facing=(0, -1, 0), depth=0.03):
    """Standing letters."""
    curve = bpy.data.curves.new("word", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth = text, height * 1.38, depth / 2, 0.0025
    curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", check_existing=True)
    curve.align_x, curve.space_character = "CENTER", 1.16
    normal = Vector(facing).normalized()
    side = Vector((0, 0, 1)).cross(normal)
    return _curve_to_object(curve, Matrix.Translation(at) @ Matrix((side, Vector((0, 0, 1)), normal)).transposed().to_4x4(), mat, "word", 40)


def snowman(at, turn, snow):
    """Rolled by hand, with a scarf, coal and a carrot."""
    at = Vector(at)
    face = Matrix.Rotation(math.radians(turn), 3, "Z")
    for radius, z, seed in ((0.42, 0.33, 1), (0.3, 0.9, 2), (0.2, 1.31, 3)):
        ball = sphere(radius, at + Vector((0, 0, z)), snow, segments=44, scale=(1, 1, 0.92))
        for vertex in ball.data.vertices:
            vertex.co *= 1 + 0.045 * noise.noise(vertex.co / radius * 2.2 + Vector((seed * 7, 0, 0))) + 0.012 * noise.noise(vertex.co / radius * 7)
    coal, carrot = material("yard_coal", (0.015, 0.015, 0.017), 0.7), material("yard_carrot", (0.7, 0.17, 0.02), 0.6)
    spot = lambda x, z, r: at + face @ Vector((x, -math.sqrt(max(r * r - x * x, 0)), 0)) + Vector((0, 0, z))
    studs([spot(-0.065, 1.37, 0.185), spot(0.065, 1.37, 0.185)], face @ Vector((0, -1, 0)), 0.021, coal, sides=8)
    studs([spot(0.013 * k, 1.245 + 0.0016 * k * k, 0.185) for k in range(-4, 5, 2)] + [spot(0, z, 0.283 - 0.35 * abs(z - 0.9)) for z in (0.78, 0.9, 1.02)], face @ Vector((0, -1, 0)), 0.015, coal, sides=8)
    lathe([(0.021, 0), (0.017, 0.07), (0.009, 0.15), (0, 0.18)], spot(0, 1.32, 0.17), carrot, rot=(90, 0, turn), segments=14)
    wool = material("yard_scarf", scan="tartan", tile=0.3)
    torus(0.19, 0.045, at + Vector((0, 0, 1.13)), wool, segments=48, sides=12)
    hang = face @ Vector((0.12, -0.24, 0))
    strip([at + hang + Vector((0, 0, 1.12 - 0.05 * k)) + face @ Vector((0.01 * k, -0.012 * math.sin(k), 0)) for k in range(9)], [face @ Vector((0, -1, 0))] * 9, 0.11, wool, "scarf")
    hat, band = material("yard_hat", (0.018, 0.017, 0.018), 0.8), material("yard_hatband", (0.3, 0.012, 0.015), 0.6)
    lathe([(0, 0.235), (0.118, 0.235), (0.125, 0.225), (0.115, 0.02), (0.2, 0.012), (0.205, 0), (0, 0)], at + Vector((0.01, 0.01, 1.47)), hat, rot=(6, -5, 0), segments=40), torus(0.12, 0.016, at + Vector((0.012, 0.01, 1.505)), band, rot=(6, -5, 0), segments=40, sides=8)
    cylinder(0.112, 0.035, at + Vector((-0.01, -0.012, 1.713)), snow, rot=(6, -5, 0), segments=30, bevel=0.015)
    twig = material("yard_twig", (0.05, 0.032, 0.02), 0.9)
    for side in (-1, 1):
        elbow = at + face @ Vector((side * 0.52, -0.05, 0)) + Vector((0, 0, 1.12))
        hand = at + face @ Vector((side * 0.8, -0.1, 0)) + Vector((0, 0, 1.33 if side > 0 else 1.18))
        tube([at + face @ Vector((side * 0.27, 0, 0)) + Vector((0, 0, 0.98)), elbow, hand], 0.012, twig, resolution=2)
        for k in (-1, 1):
            tube([elbow.lerp(hand, 0.65), hand + face @ Vector((side * 0.03, 0, 0)) + Vector((0, 0, 0.1 * k))], 0.007, twig, resolution=1)
