"""Twelve little plants photographed against nothing, for the meadow and the window boxes. Writes public/chalet/flowers.webp."""

import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
from kit import *
from kit import _link

SIZE, OUT = 512, BUILD / "chalet"
rng = random.Random(1291)
Z = Vector((0, 0, 1))
GREEN, DEEP, PALE = (0.10, 0.20, 0.035), (0.045, 0.115, 0.022), (0.22, 0.30, 0.09)


class Plant:
    def __init__(self):
        self.parts = {}

    def add(self, colour, points, faces):
        vertices, known = self.parts.setdefault(colour, ([], []))
        base = len(vertices)
        vertices += points
        known += [tuple(base + i for i in f) for f in faces]

    def blade(self, colour, root, tip, wide, sag=0.0, fold=0.15, steps=6):
        """A leaf or petal from root to tip."""
        along = tip - root
        side = along.cross(Vector((rng.uniform(-0.2, 0.2), 1, 0.1)))
        side = (side if side.length > 1e-5 else Vector((1, 0, 0))).normalized()
        self.leaf(colour, root, along, side, wide, sag, fold, steps)

    def leaf(self, colour, root, along, side, wide, sag=0.0, fold=0.15, steps=6, blunt=0.75):
        up = side.cross(along).normalized()
        points = []
        for k in range(steps + 1):
            t = k / steps
            half = wide / 2 * math.sin(math.pi * min(t * 0.93 + 0.07, 1)) ** blunt
            middle = root + along * t + Vector((0, 0, -sag * t * t))
            points += [middle - side * half + up * fold * half, middle, middle + side * half + up * fold * half]
        faces = [(3 * k + j, 3 * k + j + 1, 3 * k + j + 4, 3 * k + j + 3) for k in range(steps) for j in (0, 1)]
        self.add(colour, points, faces)

    def stem(self, colour, points, r):
        points = [Vector(p) for p in points]
        if len(points) == 4:
            a, b, c, d = points
            points = [a * (1 - t) ** 3 + b * 3 * t * (1 - t) ** 2 + c * 3 * t * t * (1 - t) + d * t**3 for t in np.linspace(0, 1, 10)]
        ring, faces = [], []
        for k, p in enumerate(points):
            ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
            a = ahead.orthogonal().normalized()
            b = ahead.cross(a)
            ring += [p + (a * math.cos(q) + b * math.sin(q)) * r for q in (0, 1.257, 2.513, 3.77, 5.027)]
        for k in range(len(points) - 1):
            faces += [(5 * k + j, 5 * k + (j + 1) % 5, 5 * k + 5 + (j + 1) % 5, 5 * k + 5 + j) for j in range(5)]
        self.add(colour, ring, faces)

    def ball(self, colour, at, r, squash=1.0, facing=Z):
        turn = facing.to_track_quat("Z", "Y").to_matrix()
        points = [at + turn @ Vector((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * squash * math.cos(a))) for a in np.linspace(0, math.pi, 7) for b in np.linspace(0, math.tau, 11)[:-1]]
        self.add(colour, points, [(10 * i + j, 10 * i + 10 + j, 10 * i + 10 + (j + 1) % 10, 10 * i + (j + 1) % 10) for i in range(6) for j in range(10)])

    def flower(self, at, facing, r, petals, colour, wide, cup=0.2, heart=None, size=0.25, blunt=0.6):
        turn = facing.to_track_quat("Z", "Y").to_matrix()
        for k in range(petals):
            a = math.tau * (k + rng.uniform(-0.15, 0.15)) / petals
            way = turn @ Vector((math.cos(a), math.sin(a), cup + rng.uniform(-0.08, 0.08)))
            self.leaf(colour, at + way * r * 0.12, way * r * rng.uniform(0.88, 1), turn @ Vector((-math.sin(a), math.cos(a), 0)), wide, 0, 0.2, 5, blunt)
        if heart:
            self.ball(heart, at + facing * r * 0.05, r * size, 0.55, facing)

    def grass(self, count, tall, spread, colours=(GREEN, DEEP, PALE), wide=0.006):
        for _ in range(count):
            a, r = rng.uniform(0, math.tau), spread * rng.random() ** 0.5
            root = Vector((r * math.cos(a), r * math.sin(a), 0))
            lean = Vector((rng.gauss(0, 0.16), rng.gauss(0, 0.16), 1))
            self.blade(rng.choice(colours), root, root + lean * tall * rng.uniform(0.45, 1), wide * rng.uniform(0.7, 1.4), sag=tall * rng.uniform(0, 0.3), steps=7)

    def stalk(self, tall, spread, lean=0.12, r=0.0016, colour=GREEN):
        a, reach = rng.uniform(0, math.tau), spread * rng.random() ** 0.5
        root = Vector((reach * math.cos(a), reach * math.sin(a), 0))
        tip = root + Vector((rng.gauss(0, lean), rng.gauss(0, lean), 1)) * tall
        bend = Vector((rng.gauss(0, 0.02), rng.gauss(0, 0.02), 0))
        self.stem(colour, [root, root.lerp(tip, 0.35) + bend, root.lerp(tip, 0.7) + bend, tip], r)
        return root, tip

    def show(self):
        for index, (colour, (points, faces)) in enumerate(self.parts.items()):
            mesh = bpy.data.meshes.new("plant")
            mesh.from_pydata(points, [], faces)
            shade = material("c" + "_".join(f"{c:.3f}" for c in colour), colour, 0.6)
            _link("plant", mesh, Matrix(), shade, 180)


towards = lambda: Vector((rng.gauss(0, 0.45), -0.55 + rng.gauss(0, 0.35), 0.8)).normalized()


def daisies(p):
    p.grass(46, 0.24, 0.07)
    for _ in range(7):
        _, tip = p.stalk(rng.uniform(0.24, 0.38), 0.06)
        p.flower(tip, towards(), 0.027, 17, (0.82, 0.81, 0.76), 0.0085, 0.05, (0.72, 0.42, 0.03), 0.36)


def buttercups(p):
    p.grass(44, 0.22, 0.07)
    for _ in range(12):
        _, tip = p.stalk(rng.uniform(0.20, 0.36), 0.06)
        p.flower(tip, towards(), 0.0145, 5, (0.85, 0.58, 0.012), 0.0165, 0.55, (0.62, 0.50, 0.03), 0.3, 0.4)


def clover(p):
    p.grass(38, 0.20, 0.07)
    for _ in range(9):
        root, tip = p.stalk(rng.uniform(0.14, 0.28), 0.06)
        for k in range(46):
            a, u = k * 2.4, 1 - 1.6 * (k + 0.5) / 46
            way = Vector((math.sqrt(1 - u * u) * math.cos(a), math.sqrt(1 - u * u) * math.sin(a), u))
            p.blade((0.60, 0.13, 0.30) if k > 14 else (0.72, 0.36, 0.48), tip + way * 0.004, tip + way * 0.0165 + Z * 0.004, 0.0052, steps=3)
        for k in range(3):
            a = math.tau * k / 3 + rng.random()
            p.leaf(DEEP, tip - Z * 0.02, Vector((math.cos(a), math.sin(a), 0.2)) * 0.03, Vector((-math.sin(a), math.cos(a), 0)), 0.016)


def bellflowers(p):
    p.grass(40, 0.22, 0.07)
    for _ in range(6):
        root, tip = p.stalk(rng.uniform(0.24, 0.38), 0.05)
        for k in range(rng.randint(3, 6)):
            a = rng.uniform(0, math.tau)
            at = root.lerp(tip, 0.62 + 0.38 * rng.random()) + Vector((math.cos(a), math.sin(a), -0.2)) * 0.012
            way = Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, -0.5)).normalized()
            p.flower(at, way, 0.026, 5, (0.13, 0.13, 0.60), 0.0145, 1.6, (0.30, 0.24, 0.62), 0.12)


def seeding(p):
    p.grass(74, 0.34, 0.08)
    for _ in range(14):
        root, tip = p.stalk(rng.uniform(0.34, 0.48), 0.07, 0.16, 0.0010, (0.30, 0.27, 0.11))
        for k in range(24):
            t, a = 0.70 + 0.30 * k / 24, k * 2.4
            way = Vector((0.55 * math.cos(a), 0.55 * math.sin(a), 0.9))
            at = root.lerp(tip, t)
            p.blade((0.36, 0.28, 0.16) if k % 3 else (0.34, 0.22, 0.20), at, at + way * 0.017, 0.0036, steps=2)


def arnica(p):
    p.grass(36, 0.20, 0.07)
    for _ in range(5):
        root, tip = p.stalk(rng.uniform(0.22, 0.36), 0.05, 0.1, 0.002)
        p.flower(tip, towards(), 0.033, 13, (0.86, 0.44, 0.012), 0.010, 0.10, (0.66, 0.26, 0.012), 0.34)
        for s in (-1, 1):
            p.leaf(GREEN, root, Vector((s * 0.06, rng.uniform(-0.03, 0.03), 0.04)), Vector((0.2, 1, 0)).normalized(), 0.024, 0.02)


def parsley(p):
    p.grass(34, 0.26, 0.07)
    for _ in range(4):
        root, tip = p.stalk(rng.uniform(0.36, 0.48), 0.04, 0.08, 0.002)
        for k in range(15):
            a, r = k * 2.4, 0.011 * math.sqrt(k + 0.3)
            head = tip + Vector((r * math.cos(a), r * math.sin(a), 0.035 - r * 0.35))
            p.stem(GREEN, [tip, head], 0.0006)
            for j in range(12):
                b, q = j * 2.4, 0.0022 * math.sqrt(j)
                p.ball((0.80, 0.80, 0.73), head + Vector((q * math.cos(b), q * math.sin(b), 0.002)), 0.0021, 0.6)
        for k in range(12):
            at, a = root.lerp(tip, 0.1 + 0.05 * k), rng.uniform(0, math.tau)
            p.leaf(DEEP, at, Vector((math.cos(a), math.sin(a), 0.4)) * 0.045, Vector((-math.sin(a), math.cos(a), 0)), 0.012, 0.01)


def edelweiss(p):
    p.grass(26, 0.12, 0.07)
    for _ in range(6):
        root, tip = p.stalk(rng.uniform(0.11, 0.19), 0.055, 0.12, 0.0022, (0.42, 0.46, 0.36))
        way = towards()
        p.flower(tip, way, 0.030, 7, (0.74, 0.75, 0.66), 0.0095, 0.08), p.flower(tip + way * 0.002, way, 0.021, 6, (0.80, 0.80, 0.72), 0.0085, 0.16)
        turn = way.to_track_quat("Z", "Y").to_matrix()
        for k in range(6):
            a = math.tau * k / 5
            p.ball((0.60, 0.46, 0.14), tip + way * 0.005 + turn @ Vector((math.cos(a), math.sin(a), 0)) * (0.0065 if k < 5 else 0), 0.0036)


def geranium_leaf(p, at, facing, r):
    turn = facing.to_track_quat("Z", "Y").to_matrix()
    points = [at]
    for k in range(41):
        a = math.tau * 0.93 * k / 40 + 0.22
        reach = r * (0.86 + 0.14 * abs(math.cos(a * 3.6)))
        points.append(at + turn @ Vector((reach * math.cos(a), reach * math.sin(a), 0.22 * reach + 0.05 * r * math.cos(a * 7))))
    tone = rng.choice([(0.075, 0.170, 0.030), (0.095, 0.200, 0.036), (0.055, 0.135, 0.026)])
    p.add(tone, points, [(0, k, k + 1) for k in range(1, 41)])


def geranium_head(p, at, facing, r, colour):
    for k in range(20):
        a, u = k * 2.4, 1 - 1.25 * (k + 0.5) / 20
        way = facing.to_track_quat("Z", "Y").to_matrix() @ Vector((math.sqrt(max(1 - u * u, 0)) * math.cos(a), math.sqrt(max(1 - u * u, 0)) * math.sin(a), u))
        p.flower(at + way * r * 0.72, way, r * 0.52, 5, tuple(c * rng.uniform(0.82, 1.1) for c in colour), r * 0.42, 0.18, (0.55, 0.10, 0.06), 0.10, 0.45)


def geranium(p, heads, leaves, hang=False):
    for _ in range(leaves):
        x, z = rng.uniform(-0.15, 0.15), rng.uniform(0.02, 0.20)
        at = Vector((x, rng.uniform(-0.05, 0.05), 0.30 - z * 1.3 if hang else z))
        geranium_leaf(p, at, (towards() + Vector((x * 3, 0, 0))).normalized(), rng.uniform(0.026, 0.042))
        p.stem((0.16, 0.24, 0.06), [at - Z * 0.001, Vector((x * 0.5, 0, 0.30 if hang else 0))], 0.0016)
    for k in range(heads):
        x = -0.12 + 0.24 * (k + 0.5) / heads + rng.uniform(-0.02, 0.02)
        at = Vector((x, rng.uniform(-0.08, -0.03), rng.uniform(0.02, 0.27) if hang else rng.uniform(0.19, 0.30)))
        p.stem((0.18, 0.26, 0.07), [Vector((x * 0.6, 0, 0.3 if hang else 0.05)), at], 0.002)
        geranium_head(p, at, (towards() + Vector((0, -0.4, 0))).normalized(), rng.uniform(0.026, 0.036), (0.66, 0.018, 0.022))


def alpenrose(p):
    for _ in range(26):
        root, tip = p.stalk(rng.uniform(0.12, 0.30), 0.07, 0.42, 0.002, (0.16, 0.10, 0.05))
        for k in range(16):
            a, t = k * 2.4, 0.4 + 0.6 * k / 16
            p.leaf(DEEP if k % 2 else GREEN, root.lerp(tip, t), Vector((math.cos(a), math.sin(a), 0.5)) * 0.030, Vector((-math.sin(a), math.cos(a), 0)), 0.011)
        if rng.random() < 0.72:
            for k in range(7):
                a = math.tau * k / 7
                way = Vector((math.cos(a), math.sin(a) - 0.3, 0.8)).normalized()
                p.flower(tip + way * 0.008, way, 0.018, 5, (0.70, 0.085, 0.24), 0.0125, 0.8)


PLANTS = (daisies, buttercups, clover, bellflowers, seeding, arnica, parsley, edelweiss, lambda p: geranium(p, 6, 30), lambda p: geranium(p, 0, 44), lambda p: geranium(p, 8, 44, True), alpenrose)
FRAMES = (0.42, 0.42, 0.34, 0.42, 0.52, 0.42, 0.52, 0.26, 0.36, 0.30, 0.36, 0.36)

OUT.mkdir(parents=True, exist_ok=True)
for index, (make, frame) in enumerate(zip(PLANTS, FRAMES)):
    reset()
    rng.seed(1291 + index)
    plant = Plant()
    make(plant)
    plant.show()
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("even")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    light("SUN", (0, 0, 0), 1.4, rot=(38, 12, 0), size=0.5)
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    scene.collection.objects.link(eye)
    scene.camera, eye.data.type, eye.data.ortho_scale = eye, "ORTHO", frame
    eye.location, eye.rotation_euler = (0, -2, frame / 2 - 0.004), (math.radians(90), 0, 0)
    scene.render.engine, scene.cycles.samples, scene.render.film_transparent = "CYCLES", 40, True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.filepath = str(OUT / f"plant{index:02d}.png")
    bpy.ops.render.render(write_still=True)

subprocess.run(["uv", "run", "--no-project", "--with", "numpy,pillow,scipy", str(Path(__file__).parent / "pack_alpflowers.py")], check=True)
