"""Fir greenery made of sprigs. The browser draws every sprig from one list of needles, so only placements are exported."""

import json

import numpy as np
from kit import *
from kit import _link

GREENS, BULBS, TINSEL = [], [], []
FOILS = {"gold": (0.95, 0.58, 0.16), "silver": (0.85, 0.88, 0.92), "red": (0.8, 0.03, 0.04), "green": (0.05, 0.45, 0.13)}


def grow_sprig(seed=3):
    """One shoot 1 unit long with two pairs of side shoots, as (root, tip) needles and (start, end) stems."""
    rng = random.Random(seed)
    needles, stems = [], []

    def shoot(start, heading, length, count):
        heading = heading.normalized()
        side = heading.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(heading)
        end = start + heading * length - Vector((0, 0, 0.05 * length))
        stems.append((start, end))
        for k in range(count):
            t = (k + rng.random()) / count
            angle = rng.uniform(-0.35, math.pi + 0.35)
            out = side * math.cos(angle) + up * math.sin(angle) * 0.75
            reach = 0.135 * (0.75 + 0.35 * math.sin(math.pi * min(1, t + 0.15))) * rng.uniform(0.85, 1.12)
            root = start.lerp(end, t)
            needles.append((root, root + (out + heading * rng.uniform(0.55, 0.95)).normalized() * reach))
        for k in range(7):
            angle = k / 7 * math.tau
            needles.append((end, end + (heading + (side * math.cos(angle) + up * math.sin(angle)) * 0.4).normalized() * 0.1))

    shoot(Vector((0, 0, 0)), Vector((1, 0, 0)), 1, 105)
    for at, side, length in ((0.28, 1, 0.52), (0.34, -1, 0.5), (0.58, 1, 0.34), (0.62, -1, 0.33)):
        shoot(Vector((at, 0, -0.05 * at)), Vector((0.72, side * 0.7, 0.04)), length, round(74 * length + 14))
    return needles, stems


NEEDLES, STEMS = grow_sprig()


def sprig_mesh(mat):
    """A stand-in with real needles, for shadows and previews."""
    vertices, faces = [], []
    for root, tip in NEEDLES:
        side = (tip - root).cross(Vector((0, 0, 1))).normalized() * 0.0085
        start = len(vertices)
        vertices += [root - side, root + side, tip]
        faces.append((start, start + 1, start + 2))
    for a, b in STEMS:
        side = (b - a).cross(Vector((0, 0, 1))).normalized() * 0.012
        start = len(vertices)
        vertices += [a - side, a + side, b + side * 0.5, b - side * 0.5]
        faces.append((start, start + 1, start + 2, start + 3))
    mesh = bpy.data.meshes.new("sprig")
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    mesh.materials.append(mat)
    return mesh


def sprig(at, heading, size, roll=0.0):
    heading = Vector(heading).normalized()
    side = heading.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-3 else Vector((0, 1, 0))
    up = side.cross(heading)
    turned = Matrix.Rotation(roll, 3, heading)
    side, up = turned @ side, turned @ up
    GREENS.append(Matrix.Translation(at) @ Matrix((heading, -side, up)).transposed().to_4x4() @ Matrix.Scale(size, 4))


def bulb(at, hue="warm", lit=True):
    BULBS.append((Vector(at), hue, lit))


class Tree:
    """A Nordmann fir: whorls of boughs that sag at the bottom and reach up near the top."""

    def __init__(self, at, height, radius, seed=8):
        self.at, self.height, self.radius = Vector(at), height, radius
        rng = random.Random(seed)
        self.boughs = []
        levels = 25
        for level in range(levels):
            t = level / (levels - 1)
            z = height * (0.13 + 0.8 * t**0.93)
            count = round(11 - 6 * t)
            for k in range(count):
                angle = (k + rng.uniform(-0.18, 0.18)) / count * math.tau + level * 2.4
                reach = self.reach(z) * rng.uniform(0.88, 1.06)
                self.bough(rng, z + rng.uniform(-0.04, 0.04), angle, reach, 0.62 * t - 0.16)
        for k in range(5):
            angle = k / 5 * math.tau
            sprig(self.at + Vector((0, 0, height * 0.93)), (math.cos(angle) * 0.5, math.sin(angle) * 0.5, 1), 0.17)
        sprig(self.at + Vector((0, 0, height * 0.93)), (0.02, 0, 1), 0.24)

    def reach(self, z):
        t = min(1, max(0, (z / self.height - 0.1) / 0.88))
        return self.radius * (1 - t) ** 0.88 * (0.93 + 0.07 * math.cos(t * 40)) + 0.05

    def bough(self, rng, z, angle, reach, rise):
        out = Vector((math.cos(angle), math.sin(angle), 0))
        across = Vector((-math.sin(angle), math.cos(angle), 0))
        path = lambda s: self.at + out * (s * reach) + Vector((0, 0, z + reach * (rise * s - 0.24 * s * s + 0.13 * s**4)))
        self.boughs.append([path(s) for s in (0.25, 0.6, 0.85, 1.0)])
        size = 0.2 + 0.05 * min(1, reach)
        step = 0.074
        spots = max(2, int(reach * 0.86 / step))
        for k in range(spots):
            s = 0.2 + 0.78 * (k + 0.5) / spots
            ahead = (path(min(1, s + 0.05)) - path(s - 0.05)).normalized()
            for side in (-1, 1):
                fan = 0.95 - 0.4 * s
                heading = ahead * math.cos(fan) + across * side * math.sin(fan) + Vector((0, 0, rng.uniform(-0.12, 0.16)))
                sprig(path(s), heading, size * rng.uniform(0.8, 1.15) * (1.15 - 0.35 * s), rng.uniform(-0.35, 0.35))
        sprig(path(0.93), path(1.0) - path(0.9), size, rng.uniform(-0.3, 0.3))

    def surface(self, z, angle, depth=0.0):
        """A point near the outside of the tree."""
        r = self.reach(z) - depth
        return self.at + Vector((math.cos(angle) * r, math.sin(angle) * r, z))

    def lights(self, count, seed=2):
        rng = random.Random(seed)
        cable = []
        for k in range(count):
            t = ((k + 0.5) / count) ** 1.5
            z = self.height * (0.9 - 0.74 * t)
            angle = k * 0.0 + 26 * t * 2.2 + rng.uniform(-0.05, 0.05)
            at = self.surface(z, angle, 0.05 + 0.1 * rng.random()) + Vector((0, 0, rng.uniform(-0.03, 0.03)))
            bulb(at, lit=k % 5 == 0)
            cable.append(at)
        return cable


def garland(points, thick=0.13, seed=0, every=0.26, density=70, hue="warm", lit=2):
    """A rope of fir along a path, with fairy lights wound through it."""
    rng = random.Random(seed)
    points = [Vector(p) for p in points]
    lengths = np.cumsum([0] + [(b - a).length for a, b in zip(points, points[1:])])
    total = lengths[-1]

    def along(d):
        k = min(int(np.searchsorted(lengths, d, side="right")) - 1, len(points) - 2)
        a, b = points[max(k, 0)], points[max(k, 0) + 1]
        return a.lerp(b, (d - lengths[max(k, 0)]) / max((b - a).length, 1e-6)), (b - a).normalized()

    for k in range(int(total * density)):
        at, ahead = along(total * (k + rng.random()) / max(1, int(total * density)))
        side = ahead.orthogonal().normalized()
        out = Matrix.Rotation(rng.uniform(0, math.tau), 3, ahead) @ side
        sprig(at, ahead * rng.choice((-1, 1)) * rng.uniform(0.5, 1.0) + out * 0.75, thick * rng.uniform(0.95, 1.4), rng.uniform(-3, 3))
    count = max(1, round(total / every))
    for k in range(count):
        at, ahead = along(total * (k + 0.5) / count)
        out = Matrix.Rotation(k * 2.2, 3, ahead) @ ahead.orthogonal().normalized()
        colour = hue if isinstance(hue, str) else hue[k % len(hue)]
        bulb(at + out * thick * 0.72, colour, lit and k % lit == 0)
    return along, total


def tinsel(points, foil="gold", thick=0.05, seed=0, density=34):
    """A rope of foil fringe; each tuft is one instance of the strands in `grow_tuft`."""
    rng = random.Random(seed)
    points = [Vector(p) for p in points]
    for a, b in zip(points, points[1:]):
        ahead = (b - a).normalized()
        side = ahead.orthogonal().normalized()
        count = (b - a).length * density
        for k in range(int(count) + (rng.random() < count % 1)):
            spin = Matrix.Rotation(rng.uniform(0, math.tau), 3, ahead)
            across = spin @ side
            frame = Matrix((ahead, across, ahead.cross(across))).transposed().to_4x4()
            TINSEL.append((Matrix.Translation(a.lerp(b, rng.random())) @ frame @ Matrix.Scale(thick * rng.uniform(0.85, 1.15), 4), foil))


def grow_tuft(seed=5, count=44):
    rng = random.Random(seed)
    strands = []
    for k in range(count):
        angle = k * 2.39996
        root = Vector((rng.uniform(-0.45, 0.45), 0, 0))
        strands.append((root, root + Vector((rng.uniform(-0.35, 0.35), math.cos(angle), math.sin(angle))) * rng.uniform(0.75, 1.1)))
    return strands


STRANDS = grow_tuft()


def spiral(tree, turns, low, high, depth=0.02, steps=26):
    """A path winding down the outside of a tree."""
    total = int(turns * steps)
    return [tree.surface(tree.height * (high + (low - high) * (k / total) ** 0.75), k / steps * math.tau, depth) - Vector((0, 0, 0.03 * math.cos(k * 1.4))) for k in range(total + 1)]


def hanging(a, b, sag, steps=14):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, k / steps) - Vector((0, 0, sag * 4 * (k / steps) * (1 - k / steps))) for k in range(steps + 1)]


def wreath(centre, radius, facing, seed=0, lights=14):
    centre, facing = Vector(centre), Vector(facing).normalized()
    up = Vector((0, 0, 1))
    side = up.cross(facing)
    rng = random.Random(seed)
    for k in range(int(radius * 520)):
        angle = k * 2.39996
        out = side * math.cos(angle) + up * math.sin(angle)
        along = up * math.cos(angle) - side * math.sin(angle)
        ring = centre + out * radius * rng.uniform(0.9, 1.1) + facing * rng.uniform(0.01, 0.05)
        sprig(ring, along + out * rng.uniform(-0.75, 0.85) + facing * rng.uniform(0.05, 0.7), radius * rng.uniform(0.42, 0.62), rng.uniform(-3, 3))
    for k in range(lights):
        angle = k / lights * math.tau
        bulb(centre + (side * math.cos(angle) + up * math.sin(angle)) * radius * (1 + 0.12 * (-1) ** k) + facing * 0.085, lit=k % 4 == 0)


HUES = {"warm": (1.0, 0.56, 0.22), "red": (1.0, 0.06, 0.03), "green": (0.08, 0.85, 0.16), "blue": (0.07, 0.22, 1.0), "gold": (1.0, 0.42, 0.05), "pink": (1.0, 0.12, 0.36)}


def light_up(power=1.5):
    """Bulb meshes for every place asked for, plus lamps for the ones that light the room."""
    base = material("bulbcap", (0.02, 0.09, 0.035), 0.5)
    for hue, colour in HUES.items():
        spots = [at for at, other, _ in BULBS if other == hue]
        if not spots:
            continue
        glass = material(f"fairy_{hue}", colour, 0.3, glow=colour, power=16 if hue == "warm" else 9)
        studs(spots, (0, 0, 1), 0.0075 if hue == "warm" else 0.012, glass, height=2.1, sides=7, name="bulbs")
        studs([p - Vector((0, 0, 0.006)) for p in spots], (0, 0, 1), 0.0062, base, height=1.4, sides=6, name="caps")
    for at, hue, lit in BULBS:
        if lit:
            light("POINT", at, power, HUES[hue], 0.03)


def show_greens():
    mat = material("greens_proxy", (0.03, 0.085, 0.03), 0.6)
    mesh = sprig_mesh(mat)
    for matrix in GREENS:
        obj = bpy.data.objects.new("sprig", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = matrix
        obj["proxy"] = True


def show_tinsel():
    for foil, colour in FOILS.items():
        vertices, faces = [], []
        for a, b in STRANDS:
            side = (b - a).cross(Vector((1, 0.2, 0))).normalized() * 0.03
            faces.append(tuple(range(len(vertices), len(vertices) + 4)))
            vertices += [a - side, a + side, b + side, b - side]
        mesh = bpy.data.meshes.new("tuft")
        mesh.from_pydata([tuple(v) for v in vertices], [], faces)
        mesh.materials.append(material(f"foil_{foil}", colour, 0.25, 1))
        for matrix, other in TINSEL:
            if other == foil:
                obj = bpy.data.objects.new("tinsel", mesh)
                bpy.context.scene.collection.objects.link(obj)
                obj.matrix_world = matrix
                obj["proxy"] = True


def save_greens(name, root):
    """Everything in browser axes: Y up, metres."""
    turn = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    rounded_ = lambda values, digits=4: [round(v, digits) for v in values]
    data = {
        "needles": [rounded_((*root_, *tip)) for root_, tip in NEEDLES],
        "stems": [rounded_((*a, *b)) for a, b in STEMS],
        "sprigs": [rounded_([value for row in (turn @ root @ matrix)[:3] for value in row]) for matrix in GREENS],
        "strands": [rounded_((*a, *b)) for a, b in STRANDS],
        "tinsel": [[*rounded_([value for row in (turn @ root @ matrix)[:3] for value in row]), foil] for matrix, foil in TINSEL],
        "bulbs": [[*rounded_(turn @ root @ at), hue] for at, hue, _ in BULBS],
    }
    WORLD.mkdir(parents=True, exist_ok=True)
    (WORLD / f"{name}.greens.json").write_text(json.dumps(data, separators=(",", ":")))
    print(f"@@ greens: {len(GREENS)} sprigs of {len(NEEDLES)} needles, {len(BULBS)} bulbs, {len(TINSEL)} tufts of tinsel")
