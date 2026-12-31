"""Soft furnishings and extra cheer for the Christmas cabin."""

from evergreen import bulb, garland, tinsel
from festive import *
from kit import *


def moved(parts, frame):
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = frame @ part.matrix_world
    return parts


def sheet(point, columns, rows, scale, mat, thick, name):
    """Cloth described by `point(s, t)`, with coordinates in metres from `scale`."""
    grid = [(i / columns, j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i) for j in range(rows) for i in range(columns)]
    cloth = mesh_object(name, [point(s, t) for s, t in grid], faces, [(s * scale[0], t * scale[1]) for s, t in grid], mat)
    cloth.modifiers.new("thick", "SOLIDIFY").thickness = thick
    return cloth


def sofa(u0, u1, back, front, cloth, pillows):
    """A deep two-seater looking along +Y, with rolled arms."""
    wood = material("sofafoot", (0.09, 0.035, 0.015), 0.35, coat=0.4)
    inner = back + 0.15
    span(u0, back, 0.1, u1, front - 0.03, 0.3, cloth, bevel=0.03, segments=4)
    span(u0 + 0.02, back, 0.28, u1 - 0.02, inner, 0.72, cloth, bevel=0.03, segments=4)
    cylinder(0.085, u1 - u0 - 0.06, ((u0 + u1) / 2, back + 0.085, 0.73), cloth, rot=(0, 90, 0), bevel=0.02)
    for u in (u0, u1 - 0.2):
        span(u + 0.015, back + 0.02, 0.28, u + 0.185, front - 0.02, 0.6, cloth, bevel=0.03, segments=4)
        cylinder(0.115, front - back - 0.02, (u + 0.1, (front + back) / 2, 0.58), cloth, rot=(90, 0, 0), bevel=0.02)
        for v in (back + 0.08, front - 0.1):
            cylinder(0.028, 0.1, (u + 0.1, v, 0.05), wood, segments=16, top=0.036)
    wide = (u1 - u0 - 0.4) / 2
    for k in range(2):
        centre = u0 + 0.2 + wide * (k + 0.5)
        cushion((wide - 0.008, front - inner, 0.2), (centre, (front + inner) / 2, 0.39), cloth, puff=0.35, seed=k + 140, wrinkle=0.008)
        rest = cushion((wide - 0.015, 0.46, 0.2), (0, 0, 0), cloth, puff=0.5, seed=k + 150, wrinkle=0.01)
        rest.matrix_world = Matrix.Translation((centre, inner + 0.12, 0.69)) @ Matrix.Rotation(math.radians(102), 4, "X")
    for index, (u, mat, turn, size) in enumerate(pillows):
        pillow = cushion((size, size, 0.16), (0, 0, 0), mat, puff=0.75, seed=index + 160, wrinkle=0.012)
        pillow.matrix_world = Matrix.Translation((u, inner + 0.31, 0.5 + size * 0.45)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(114), 4, "X")


def arm_throw(u, v0, v1, mat, radius=0.13, low=0.16, z=0.58):
    """A blanket hung over a sofa arm centred on `u`."""
    def point(s, t):
        run = t * (0.1 + math.pi * radius + z - low)
        ripple = 0.006 * math.sin(s * 23) * min(1, t * 2)
        v = v0 + (v1 - v0) * s + 0.012 * math.sin(t * 7 + s * 3)
        if run < 0.1:
            return Vector((u - radius, v, z - 0.1 + run))
        angle = math.pi - (run - 0.1) / radius
        if angle > 0:
            return Vector((u + (radius + ripple) * math.cos(angle), v, z + (radius + ripple) * math.sin(angle)))
        return Vector((u + radius + ripple * 1.6 + 0.004, v, z - (run - 0.1 - math.pi * radius)))
    return sheet(point, 40, 44, (v1 - v0, 0.95), mat, 0.012, "throw")


def curtain(u, outer, inner, z0, z1, mat, tie):
    """A gathered drape held back towards `outer`."""
    def point(s, t):
        z = z1 - (z1 - z0) * t
        pinch = math.exp(-(((z - tie) / 0.42) ** 2)) if z > tie else 0.45 + 0.55 * math.exp(-(((z - tie) / 0.3) ** 2))
        reach = (inner - outer) * (1 - 0.68 * pinch)
        fold = 0.035 * (1 - 0.35 * pinch) * math.sin(s * math.tau * 6.5 + 0.5 * math.sin(t * 5)) + 0.01 * math.sin(s * 31 + t * 4)
        return Vector((u + fold, outer + reach * s, z))
    sheet(point, 110, 50, (1.3, z1 - z0), mat, 0.008, "curtain")
    held = outer + (inner - outer) * 0.17
    torus(1.0, 0.09, (u, held, tie), satin("gold"), segments=48, sides=8, name="tieback").scale = (0.062, abs(inner - outer) * 0.2, 0.2)


def tablecloth(at, radius, height, drop, mat):
    """A round cloth falling in soft folds."""
    at = Vector(at)
    total = radius + drop
    def point(s, t):
        angle, run = s * math.tau, t * total
        if run <= radius:
            return at + Vector((run * math.cos(angle), run * math.sin(angle), height))
        fall = run - radius
        r = radius + 0.012 + fall * 0.09 + (0.055 * fall / drop) * math.sin(angle * 13 + math.sin(angle * 3))
        return at + Vector((r * math.cos(angle), r * math.sin(angle), height - fall))
    cloth = sheet(point, 192, 44, (1, 1), mat, 0.004, "tablecloth")
    for loop in cloth.data.loops:
        i, j = loop.vertex_index % 193, loop.vertex_index // 193
        angle, run = i / 192 * math.tau, j / 44 * total
        cloth.data.uv_layers[0].data[loop.index].uv = (run * math.cos(angle), run * math.sin(angle))


def poinsettia(at, size=1.0, seed=0):
    """Red bracts over dark leaves in a foil-wrapped pot."""
    at, rng = Vector(at), random.Random(seed)
    foil = material("bauble_goldball", *BAUBLES["goldball"])
    lathe([(0, 0), (0.05, 0), (0.064, 0.09), (0.078, 0.112), (0.07, 0.112), (0.058, 0.095), (0, 0.092)], at, foil, segments=30, scale=size)
    red, green = material("bract", (0.5, 0.012, 0.018), 0.5), material("pointleaf", (0.02, 0.085, 0.025), 0.45)
    eyes = []
    def leaf(root, angle, rise, length, mat):
        out, across = Vector((math.cos(angle), math.sin(angle), 0)), Vector((-math.sin(angle), math.cos(angle), 0))
        outline = [(0.0, 0.08), (0.2, 0.2), (0.42, 0.3), (0.62, 0.23), (0.82, 0.12), (1.0, 0.0)]
        vertices, faces = [], []
        for t, half in outline:
            spine = root + (out * t + Vector((0, 0, rise * t - 0.5 * t * t))) * length
            vertices += [spine - across * half * length + Vector((0, 0, 0.1 * half * length)), spine, spine + across * half * length + Vector((0, 0, 0.1 * half * length))]
        for k in range(len(outline) - 1):
            a = 3 * k
            faces += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
        mesh_object("leaf", vertices, faces, [(0, 0)] * len(vertices), mat).modifiers.new("thick", "SOLIDIFY").thickness = 0.0012
    for k in range(5):
        spread = 0.0 if k == 0 else 0.085
        head = at + Vector((spread * math.cos(k * 1.571), spread * math.sin(k * 1.571), 0.21 + 0.04 * (k == 0) + rng.uniform(-0.01, 0.01))) * size
        tube([at + Vector((0, 0, 0.09 * size)), head], 0.003 * size, green, resolution=1)
        for ring, (count, rise, length, mat) in enumerate(((6, 0.05, 0.11, green), (6, 0.3, 0.095, red), (5, 0.62, 0.066, red))):
            for j in range(count):
                leaf(head + Vector((0, 0, 0.006 * ring * size)), j / count * math.tau + ring * 0.5 + rng.uniform(-0.15, 0.15), rise, length * size * rng.uniform(0.9, 1.1), mat)
        eyes += [head + Vector((0.006 * math.cos(j * 1.3), 0.006 * math.sin(j * 1.3), 0.016)) * 1.0 for j in range(5)]
    studs(eyes, (0, 0, 1), 0.0035 * size, material("matgoldeye", (0.75, 0.5, 0.06), 0.5))


def teddy(at, size, turn=0.0):
    """Sat with its arms out, wearing a red ribbon."""
    fur, pad, black = material("teddyfur", scan="teddyfur", tile=0.16, bump=1.8), material("teddypad", (0.55, 0.38, 0.2), 0.9), material("boottoe", (0.01, 0.009, 0.008), 0.25)
    ball = lambda r, x, y, z, mat=fur, scale=(1, 1, 1), rot=(0, 0, 0): sphere(r, (x, y, z), mat, rot=rot, scale=scale, segments=30)
    parts = [ball(0.2, 0, 0, 0.2, scale=(1, 0.88, 1.08)), ball(0.155, 0, -0.03, 0.52, scale=(1.05, 0.96, 0.95)), ball(0.07, 0, -0.165, 0.49, pad, (1.05, 0.85, 0.8)), ball(0.02, 0, -0.225, 0.515, black, (1.3, 0.8, 0.9))]
    for s in (-1, 1):
        parts += [ball(0.062, s * 0.115, -0.005, 0.645, scale=(1, 0.55, 1)), ball(0.04, s * 0.115, -0.03, 0.645, pad, (1, 0.45, 1)), ball(0.015, s * 0.055, -0.168, 0.56, black)]
        parts += [ball(0.075, s * 0.2, -0.1, 0.27, scale=(0.85, 0.85, 1.75), rot=(50, 0, s * 25)), ball(0.09, s * 0.13, -0.24, 0.085, scale=(0.95, 1.75, 0.95), rot=(0, 0, s * 14)), ball(0.062, s * 0.172, -0.392, 0.095, pad, (1, 0.35, 1.15), (0, 0, s * 14))]
    parts += bow((0, -0.15, 0.37), 0.11, satin("red"), (0, -1, 0), (0, 0, 1), 0.7, 2)
    return moved(parts, Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4))


def sack(at, cloth, fur):
    """Santa's sack, open at the top and overflowing."""
    at = Vector(at)
    def point(s, t):
        angle = s * math.tau
        r = (0.24 + 0.1 * math.sin(min(t * 1.15, 1) * math.pi) - 0.05 * t) * min(1, 0.25 + t * 9)
        r += 0.014 * math.sin(angle * 9 + t * 5) * (0.3 + t) + 0.012 * math.sin(angle * 4 + t * 9)
        return at + Vector((r * math.cos(angle), r * math.sin(angle), 0.004 + 0.62 * t))
    sheet(point, 90, 34, (2.0, 0.66), cloth, 0.008, "sack")
    torus(0.205, 0.045, at + Vector((0, 0, 0.625)), fur, segments=64, sides=14)
    cylinder(0.2, 0.02, at + Vector((0, 0, 0.5)), cloth, bevel=0)
    for x, y, z, size, wrap, tie, turn, tilt in ((-0.08, 0.05, 0.51, (0.2, 0.17, 0.26), "wrapflake", "red", 20, 8), (0.09, 0.06, 0.51, (0.15, 0.15, 0.22), "wrapgreen", "gold", -15, -9), (0.02, -0.1, 0.51, (0.18, 0.11, 0.2), "wrapstar", "cream", 5, 12)):
        present(at + Vector((x, y, z)), size, wrap, tie, turn, tilt, seed=int(size[2] * 100))
    for k in range(3):
        candy_cane(at + Vector((0.13 * math.cos(k * 2 + 2), 0.13 * math.sin(k * 2 + 2), 0.52)), 0.34, k * 110, 10)


def braided_rug(centre, radius, cloths):
    rings = round(radius / 0.055)
    for k in range(rings):
        r = 0.055 * k
        profile = [(max(r - 0.001, 0), 0.0), (r + 0.004, 0.012), (r + 0.018, 0.02), (r + 0.037, 0.02), (r + 0.051, 0.012), (r + 0.056, 0.0)]
        lathe(profile, (*centre, 0.001), cloths[(k // 2) % len(cloths)], segments=80, smooth=80, name="braid")


def sheepskin(centre, size, turn, mat, seed=0, z=0.002):
    """A fleece with a wandering edge."""
    frame = Matrix.Translation((*centre, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    def point(s, t):
        angle = s * math.tau
        edge = 1 + 0.13 * math.cos(angle * 4 + 0.6) + 0.07 * noise.noise(Vector((math.cos(angle) * 2, math.sin(angle) * 2, seed)))
        lift = 0.042 * (1 - t**4) + 0.012 * noise.noise(Vector((math.cos(angle) * t * 7, math.sin(angle) * t * 7, seed)))
        return frame @ Vector((size[0] / 2 * t * edge * math.cos(angle), size[1] / 2 * t * edge * math.sin(angle), max(lift, 0.002)))
    vertices = [point(i / 96, j / 26) for j in range(27) for i in range(97)]
    faces = [(j * 97 + i, (j + 1) * 97 + i, (j + 1) * 97 + i + 1, j * 97 + i + 1) for j in range(26) for i in range(96)]
    mesh_object("fleece", vertices, faces, [((v - Vector((*centre, 0))).x, (v - Vector((*centre, 0))).y) for v in vertices], mat)


def pouffe(at, radius, height, mat):
    """Chunky knit pulled into a drum."""
    at = Vector(at)
    lathe([(0, 0)] + [(radius * (0.8 + 0.2 * math.sin(math.pi * t) ** 0.6), height * t) for t in np.linspace(0, 1, 16)] + [(radius * 0.4, height * 1.03), (0, height * 1.0)], at, mat, segments=64, smooth=80)


def village(u0, u1, v0, v1, z, snow):
    """A street of lit houses on cotton-wool snow."""
    rng = random.Random(77)
    ground = lambda u, v: z + 0.012 + 0.022 * (0.5 + 0.5 * math.sin(u * 7.0)) * min(1, (v - v0) / 0.1) + 0.006 * noise.noise(Vector((u * 14, v * 14, 0)))
    def point(s, t):
        u, v = u0 + (u1 - u0) * s, v1 - (v1 - v0) * t
        rim = min(s * (u1 - u0), (1 - s) * (u1 - u0), t * (v1 - v0), (1 - t) * (v1 - v0))
        return Vector((u, v, z + 0.003 + (ground(u, v) - z) * min(1, rim / 0.03) ** 0.5))
    sheet(point, 120, 24, (u1 - u0, v1 - v0), snow, 0.003, "villagesnow")
    pane = material("villagepane", (1, 0.6, 0.25), 0.4, glow=(1.0, 0.5, 0.16), power=7)
    icing, trim = material("icing", (0.86, 0.83, 0.78), 0.5), material("villagetrim", (0.7, 0.64, 0.52), 0.5)
    paints = [material(f"cottagepaint{k}", colour, 0.55) for k, colour in enumerate(((0.42, 0.03, 0.03), (0.62, 0.5, 0.32), (0.04, 0.16, 0.1), (0.1, 0.16, 0.28)))]
    middle, count = (v0 + v1) / 2 - 0.035, 7
    for k in range(count):
        u = u0 + 0.14 + (u1 - u0 - 0.28) * k / (count - 1)
        w, d, h = rng.uniform(0.1, 0.13), 0.1, rng.uniform(0.085, 0.13)
        church = k == 3
        at = Vector((u, middle, ground(u, middle) - 0.008))
        parts = [plate([(-d / 2, 0), (d / 2, 0), (d / 2, h), (0, h + 0.06), (-d / 2, h)], w, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), paints[k % 4], bevel=0)]
        for s in (-1, 1):
            parts.append(box((w + 0.022, 0.09, 0.012), (0, s * 0.032, h + 0.031), icing, rot=(-s * 50, 0, 0), bevel=0.005, segments=3))
            for x in (-0.03, 0.03):
                parts += [box((0.024, 0.004, 0.032), (x, s * (d / 2 + 0.001), h * 0.55), trim, bevel=0), box((0.018, 0.006, 0.026), (x, s * (d / 2 + 0.001), h * 0.55), pane, bevel=0)]
        if church:
            parts += [box((0.05, 0.05, 0.24), (w / 2 + 0.026, 0, 0.12), paints[1], bevel=0.002), lathe([(0.042, 0), (0, 0.11)], (w / 2 + 0.026, 0, 0.24), icing, segments=4, rot=(0, 0, 45), smooth=None), box((0.02, 0.054, 0.04), (w / 2 + 0.026, 0, 0.18), pane, bevel=0)]
        else:
            parts += [box((0.022, 0.022, 0.05), (w * 0.28, 0.02, h + 0.055), paints[0], bevel=0.002), box((0.028, 0.028, 0.008), (w * 0.28, 0.02, h + 0.084), icing, bevel=0.003)]
        moved(parts, Matrix.Translation(at) @ Matrix.Rotation(math.radians(rng.uniform(-9, 9)), 4, "Z"))
        if k % 2:
            light("POINT", (u, v0 + 0.015, z + 0.13), 1.1, (1, 0.6, 0.28), 0.02)
    for k in range(13):
        u, v = u0 + 0.07 + (u1 - u0 - 0.14) * (k + 0.5) / 13, (v0 + 0.05 if k % 2 else v1 - 0.035)
        tall = rng.uniform(0.07, 0.13)
        lathe([(0, 0), (0.3 * tall, 0.1 * tall), (0.17 * tall, 0.38 * tall), (0.23 * tall, 0.4 * tall), (0.1 * tall, 0.7 * tall), (0.14 * tall, 0.72 * tall), (0, tall)], (u, v, ground(u, v) - 0.004), icing if k % 3 == 0 else material("piped_green", (0.05, 0.25, 0.08), 0.5), segments=14)
