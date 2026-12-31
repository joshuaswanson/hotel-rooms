"""What is left above the bunker: a concrete mouth in a bank of ash, burnt trees, and a road with nobody on it."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
from bake import finish
from bunker_plan import *
from kit import *
from ruggedness import fbm
from wasteland_ground import CORNER, GRID, OUT, ROAD, STEP, YARD, height, on_road

rng = random.Random(411)
high = lambda u, v: float(height(u, v))
SIDEWAYS = Vector((-ROAD["along"][1], ROAD["along"][0], 0))
ALONG = Vector((*ROAD["along"], 0))
roadside = lambda along, across: Vector((*ROAD["at"], 0)) + ALONG * along + SIDEWAYS * across


def stuff():
    return {
        "ash": material("ashground", scan="ashground", tile=2.6, mapping="world", bump=1.3),
        "road": material("ashroad", scan="ashroad", tile=3.2, mapping="world", bump=1.3),
        "concrete": material("mouthconcrete", scan="bunkerconcrete", tile=2.6, mapping="world", bump=0.7),
        "slab": material("yardslab", scan="bunkerfloor", tile=2.4, mapping="world"),
        "char": material("charredwood", scan="charred", tile=1.1, bump=1.4),
        "rust": material("wasterust", scan="rusty_metal_04", tile=1.0, tint=(0.50, 0.45, 0.42)),
        "iron": material("wasteiron", (0.035, 0.036, 0.037), 0.6, 0.3),
        "brick": material("ruinbrick", scan="red_brick_03", tile=1.6, tint=(0.34, 0.31, 0.30)),
        "straw": material("deadgrass", (0.17, 0.155, 0.125), 0.9),
        "tarp": material("carttarp", scan="hessian_230", tile=0.7, tint=(0.20, 0.27, 0.32)),
        "blanket": material("cartblanket", scan="poly_wool_herringbone", tile=0.5, tint=(0.34, 0.30, 0.26)),
        "paint": material("roadpaint", (0.27, 0.26, 0.23), 0.9),
        "sign": material("sheltersign", image="sheltersign", rough=0.5),
        "bare": material("blanksign", scan="rusty_metal_04", tile=0.8, tint=(0.62, 0.60, 0.56)),
        "lens": material("cameralens", (0.01, 0.01, 0.012), 0.08, coat=1),
    }


def laid(name, points, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(points).tolist(), [], np.asarray(faces).tolist())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat), mesh.shade_smooth()


def tarmac(c):
    """A strip with crumbled edges that go under the ash."""
    run, wide = np.arange(-42, 52, 0.09), np.array([-1, -0.985, -0.95, *np.linspace(-0.86, 0.86, 15), 0.95, 0.985, 1])
    points = []
    for side, reach in ((-1, 3), (1, 11)):
        points.append(ROAD["half"] + 0.55 * fbm(run / 1.9 + reach, run * 0 + reach, 2) + 0.22 * fbm(run / 0.32, run * 0 + reach, 3))
    left, right = points
    across = np.where(wide[None] < 0, wide[None] * left[:, None], wide[None] * right[:, None])
    u = ROAD["at"][0] + run[:, None] * ROAD["along"][0] - across * ROAD["along"][1]
    v = ROAD["at"][1] + run[:, None] * ROAD["along"][1] + across * ROAD["along"][0]
    z = height(u, v) + np.interp(np.abs(wide), [0, 0.95, 0.985, 1], [0.035, 0.032, 0.022, -0.05])[None]
    corner = np.arange(u.size).reshape(u.shape)
    laid("road", np.stack([u, v, z], -1).reshape(-1, 3), np.stack([corner[:-1, :-1], corner[1:, :-1], corner[1:, 1:], corner[:-1, 1:]], -1).reshape(-1, 4), c["road"])


def ground(c):
    """Fine near the door and coarse where the fog has it."""
    def lines(low, top, dense_low, dense_high):
        out, x = [], low
        while x < top:
            out.append(x)
            x += min(0.11 + max(dense_low - x, x - dense_high, 0) * 0.030, 0.9)
        return np.array(out + [top])
    us, vs = lines(-16, 76, 20, 36), lines(-38, 38, -9, 9)
    u, v = np.meshgrid(us, vs, indexing="ij")
    z = height(u, v)
    wide = len(vs)
    corner = np.arange(u.size).reshape(u.shape)
    points = np.stack([u, v, z], -1).reshape(-1, 3)
    mid_u, mid_v = (u[:-1, :-1] + u[1:, 1:]) / 2, (v[:-1, :-1] + v[1:, 1:]) / 2
    yard = (mid_u > FACE) & (mid_u < YARD["to"] - 0.3) & (np.abs(mid_v) < YARD["half"] + 0.14)
    kept = ~((mid_u > FACE - 0.55) & (mid_u < FACE + 0.02) & (np.abs(mid_v) < 3.5)) & ~yard
    faces = np.stack([corner[:-1, :-1][kept], corner[1:, :-1][kept], corner[1:, 1:][kept], corner[:-1, 1:][kept]], -1)
    used, index = np.unique(faces, return_inverse=True)
    laid("ground", points[used], index.reshape(-1, 4), c["ash"])
    tarmac(c)
    for k in range(-9, 12):
        at = roadside(k * 4.2, 0)
        if rng.random() < 0.72:
            worn = [(1.3 * a, 0.06 + 0.018 * rng.uniform(-1, 1)) for a in np.linspace(-0.5, 0.5, 9)]
            outline = ([(x, -y) for x, y in worn] + worn[::-1])
            z = high(at.x, at.y) + 0.042
            frame = Matrix.Translation((at.x, at.y, z)) @ Matrix.Rotation(math.atan2(ALONG.y, ALONG.x), 4, "Z")
            mesh_object("paint", [frame @ Vector((x, y, 0)) for x, y in outline], [tuple(range(len(outline)))], [(x, y) for x, y in outline], c["paint"])


def mouth(c):
    """The headwall, its wings, a yard of slab, and the vents that give the place away."""
    wall = [(-3.7, OUT - 0.5), (3.7, OUT - 0.5), (3.7, 7.7), (3.2, 8.15), (-3.2, 8.15), (-3.7, 7.7)]
    plate(wall, 0.36, Matrix.Translation((FACE + 0.02 - 0.18, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["concrete"], holes=(circle(HOLE["radius"] + 0.045, 96, (0, HOLE["up"])),), bevel=0.02)
    span(FACE - 0.5, -3.8, 8.05, FACE + 0.22, 3.8, 8.28, c["concrete"], bevel=0.02)
    for s in (-1, 1):
        side = [(FACE - 0.1, OUT - 0.6), (YARD["to"] + 0.4, OUT - 0.6), (YARD["to"] + 0.4, OUT + 0.55), (FACE + 0.5, 7.7), (FACE - 0.1, 7.7)]
        plate(side, 0.3, Matrix.Translation((0, s * (YARD["half"] + 0.15), 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["concrete"], bevel=0.015)
        collider(FACE, s * YARD["half"], YARD["to"] + 0.45, s * (YARD["half"] + 0.32))
    span(FACE, -YARD["half"], OUT - 0.3, YARD["to"], YARD["half"], OUT, c["slab"], bevel=0.02)
    picture((FACE + 0.03, -2.35, 5.85), 0.72, 0.90, (1, 0, 0), c["sign"]), box((0.012, 0.74, 0.92), (FACE + 0.022, -2.35, 5.85), c["iron"], bevel=0.002)
    hood = Vector((FACE + 0.02, 2.35, 7.25))
    span(hood.x, hood.y - 0.04, hood.z - 0.05, hood.x + 0.34, hood.y + 0.04, hood.z, c["iron"], bevel=0.006), box((0.34, 0.13, 0.12), (hood.x + 0.42, hood.y - 0.06, hood.z - 0.12), c["bare"], rot=(0, 16, -18), bevel=0.012), cylinder(0.042, 0.05, (hood.x + 0.585, hood.y - 0.115, hood.z - 0.17), c["lens"], rot=(0, 106, -18), segments=28)
    for u, v, tall in ((17.6, -2.4, 1.25), (16.6, 1.7, 0.95), (18.6, 3.1, 1.1)):
        z = high(u, v)
        pipe([(u, v, z - 0.4), (u, v, z + tall), (u + 0.36, v, z + tall), (u + 0.36, v, z + tall - 0.32)], 0.085, c["rust"], bend=0.16), torus(0.12, 0.02, (u, v, z + 0.05), c["rust"], segments=32)
    mast = Vector((18.2, -4.4, high(18.2, -4.4)))
    tube([mast - Vector((0, 0, 0.4)), mast + Vector((0.15, 0.1, 5.2))], 0.022, c["iron"], smooth_path=False)
    for k in range(5):
        tube([mast + Vector((0.12, -0.55 + 0.07 * k, 3.4 + 0.42 * k)), mast + Vector((0.16, 0.70 - 0.07 * k, 3.4 + 0.42 * k))], 0.008, c["iron"], smooth_path=False, resolution=2)


def limb(path, radii, sides, c):
    points, faces, uvs = [], [], []
    for k, (p, r) in enumerate(zip(path, radii)):
        ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        a = ahead.orthogonal().normalized()
        b = ahead.cross(a)
        for j in range(sides + 1):
            t = math.tau * j / sides
            bump = 1 + (0.16 * noise.noise(p * 1.7 + Vector((j % sides, 0, 0)) * 0.9) if r > 0.04 else 0)
            points.append(p + (a * math.cos(t) + b * math.sin(t)) * r * bump), uvs.append((t * max(r, 0.02), k * 0.4))
    for k in range(len(path) - 1):
        for j in range(sides):
            n = sides + 1
            faces.append((k * n + j, k * n + j + 1, (k + 1) * n + j + 1, (k + 1) * n + j))
    mesh_object("deadtree", points, faces, uvs, c["char"], 70)


def tree(at, tall, thick, lean, depth, c):
    """Burnt to the limbs, most of them broken off short."""
    def grow(start, ahead, length, radius, depth):
        path, radii, steps = [start], [radius], 7 if depth > 2 else 4
        bend = Vector((rng.gauss(0, 0.10), rng.gauss(0, 0.10), rng.gauss(0.02, 0.05)))
        for k in range(steps):
            ahead = (ahead + bend + Vector((rng.gauss(0, 0.11), rng.gauss(0, 0.11), rng.gauss(0.01, 0.07)))).normalized()
            path.append(path[-1] + ahead * length / steps), radii.append(radius * (1 - 0.60 * (k + 1) / steps))
        snapped = depth <= 2 and rng.random() < 0.25
        if snapped:
            path, radii = path[:3], radii[:3]
        limb(path, radii, {5: 14, 4: 9, 3: 6, 2: 4}.get(depth, 3), c)
        if depth and not snapped:
            for _ in range(rng.choice((3, 4, 5)) if depth > 1 else 3):
                k = rng.randrange(max(len(path) // 3, 1), len(path))
                side = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.uniform(-0.15, 0.8))).normalized()
                grow(path[k], (ahead * 0.55 + side).normalized(), length * rng.uniform(0.42, 0.66), radii[k] * rng.uniform(0.5, 0.72), depth - 1)
    grow(Vector((*at, high(*at) - 0.25)), Vector((lean[0], lean[1], 1)).normalized(), tall, thick, depth)
    for k in range(5):
        a = math.tau * k / 5 + rng.uniform(-0.4, 0.4)
        out = Vector((math.cos(a), math.sin(a), 0))
        foot = Vector((*at, high(*at)))
        limb([foot + Vector((0, 0, thick * 1.6)) + out * thick * 0.4, foot + out * thick * 1.5 + Vector((0, 0, 0.03)), foot + out * thick * 3.0 - Vector((0, 0, 0.12))], [thick * 0.5, thick * 0.34, thick * 0.12], 7, c)


NEAR = [((26.2, 5.8), 4.6, 0.19, (-0.12, 0.05), 4), ((31.0, -11.6), 5.4, 0.24, (0.10, 0.10), 4), ((21.8, -6.6), 3.4, 0.13, (0.2, -0.1), 4), ((34.8, 9.4), 6.0, 0.27, (0.05, -0.12), 4), ((40.6, -3.4), 5.6, 0.23, (-0.06, 0.12), 4)]


def wood(c):
    for at, tall, thick, lean, depth in NEAR:
        tree(at, tall, thick, lean, depth, c), collider(at[0] - thick, at[1] - thick, at[0] + thick, at[1] + thick)
    placed = [Vector(at) for at, *_ in NEAR]
    while len(placed) < 34:
        at = Vector((rng.uniform(15, 62), rng.uniform(-32, 32)))
        if abs(on_road(*at)[1]) < 5.2 or (at - Vector((22, 0))).length < 9 or min((at - p).length for p in placed) < 3.6 or (at.x < 26 and abs(at.y) < 9):
            continue
        placed.append(at), collider(at.x - 0.22, at.y - 0.22, at.x + 0.22, at.y + 0.22)
        tree(tuple(at), rng.uniform(3.6, 7.0), rng.uniform(0.13, 0.27), (rng.gauss(0, 0.1), rng.gauss(0, 0.1)), 3, c)


def behind(c):
    """What stands on the far side of the bank."""
    for u, v in ((9, -13), (3, -19), (12.5, 14), (5, 11.5), (-3, 17), (0.5, -10), (7, 21), (13, -21)):
        tree((u, v), rng.uniform(4.2, 6.8), rng.uniform(0.15, 0.25), (rng.gauss(0, 0.1), rng.gauss(0, 0.1)), 3, c)


def poles(c):
    """A line that has not carried anything for years."""
    tops = []
    for k, (lean, turn) in enumerate(((3, 4), (-9, 12), (5, -6), (-4, 9), (12, 3), (-3, 0))):
        at = roadside(-20 + 13.5 * k, -5.2)
        foot = Vector((at.x, at.y, high(at.x, at.y)))
        frame = Matrix.Translation(foot) @ Matrix.Rotation(math.radians(lean), 4, SIDEWAYS) @ Matrix.Rotation(math.radians(lean * 0.6), 4, ALONG)
        limb([frame @ Vector((0, 0, -0.4)), frame @ Vector((0, 0, 3.4)), frame @ Vector((0, 0, 7.4))], [0.15, 0.13, 0.105], 14, c)
        arms = []
        for z in (6.9, 6.2):
            a, b = frame @ (SIDEWAYS * 0.95 + Vector((0, 0, z))), frame @ (SIDEWAYS * -0.95 + Vector((0, 0, z + 0.02 * turn)))
            tube([a, b], 0.05, c["char"], smooth_path=False, resolution=3), arms.extend((a, b))
        tops.append(arms), collider(foot.x - 0.2, foot.y - 0.2, foot.x + 0.2, foot.y + 0.2)
    for k, (p, q) in enumerate(zip(tops, tops[1:])):
        for i in range(4):
            if (k * 4 + i) in (2, 5, 7, 12, 13, 17):
                end = p[i] + ALONG * rng.uniform(1.0, 3.4)
                end.z = high(end.x, end.y) + 0.02
                tube([p[i], p[i].lerp(end, 0.4) - Vector((0, 0, 1.6)), end, end + ALONG * 1.6 + SIDEWAYS * 0.5 + Vector((0, 0, high(end.x + 1.6, end.y + 1) - end.z))], 0.011, c["iron"], resolution=2)
                continue
            tube([p[i].lerp(q[i], t) - Vector((0, 0, 4 * (0.9 + 0.2 * i) * t * (1 - t))) for t in np.linspace(0, 1, 9)], 0.009, c["iron"], resolution=2)


def hearth(c):
    """A chimney, and enough of the walls to see that it was a house."""
    u, v = 41.5, -13.5
    z = high(u, v) - 0.3
    frame = Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(24), 4, "Z")
    def block(x0, y0, z0, x1, y1, z1, mat):
        obj = box((x1 - x0, y1 - y0, z1 - z0), (0, 0, 0), mat, bevel=0.01)
        obj.matrix_world = frame @ Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    block(-0.6, -0.9, 0, 0.6, 0.9, 2.6, c["brick"]), block(-0.42, -0.55, 2.6, 0.42, 0.55, 6.9, c["brick"]), block(-0.5, -0.63, 6.6, 0.5, 0.63, 6.8, c["brick"])
    for k in range(18):
        block(-5.4 + 0.42 * k, 3.6, 0, -5.4 + 0.42 * (k + 1), 3.85, max(0.4, 2.9 - 0.19 * abs(k - 2) + rng.uniform(-0.35, 0.35)), c["brick"])
    for k in range(7):
        a, b = Vector((-5.4 + 1.2 * k, 3.7, 0.3)), Vector((-5.4 + 1.2 * k + rng.uniform(-0.6, 0.6), 3.7 - rng.uniform(1.5, 4), 3.4 - 0.3 * k + rng.uniform(0, 1.2)))
        limb([frame @ a, frame @ a.lerp(b, 0.5), frame @ b], [0.07, 0.065, 0.05], 5, c)


def abandoned(c):
    car = roadside(9.0, 1.1)
    scanned("covered_car", (car.x, car.y, high(car.x, car.y) - 0.03), (0, 0, -31), 1.02), collider(car.x - 1.9, car.y - 1.7, car.x + 1.9, car.y + 1.7)
    at = Vector((30.2, -4.2, 0))
    at.z = high(at.x, at.y) + 0.01
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "bunker" / "cart.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kept = [o for o in fresh if o.type == "MESH"]
    corners = [o.matrix_world @ Vector(p) for o in kept for p in o.bound_box]
    low, top = [Vector(f(p[k] for p in corners) for k in range(3)) for f in (min, max)]
    size = 1.02 / (top.z - low.z)
    seat = Matrix.Translation(at) @ Matrix.Rotation(math.radians(38), 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation(-Vector(((low.x + top.x) / 2, (low.y + top.y) / 2, low.z)))
    print("@@ cart", [round(x * size, 2) for x in top - low], [m.name for o in kept for m in o.data.materials])
    for o in kept:
        world = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = seat @ world
        o.data.materials.clear(), o.data.materials.append(c["rust"])
        o["scan"] = True
    for o in fresh:
        if o not in kept:
            bpy.data.objects.remove(o)
    collider(at.x - 0.5, at.y - 0.5, at.x + 0.5, at.y + 0.5)
    spin = Matrix.Translation(at) @ Matrix.Rotation(math.radians(38), 4, "Z")
    for k, (x, y, z, size, mat) in enumerate(((0, -0.08, 0.66, (0.44, 0.52, 0.34), "blanket"), (0.02, 0.10, 0.84, (0.42, 0.40, 0.26), "tarp"), (-0.03, -0.18, 0.86, (0.36, 0.30, 0.22), "tarp"))):
        cushion(size, spin @ Vector((x, y, z)), c[mat], rot=(6 * k, -5 * k, 38 + 9 * k), puff=0.7, wrinkle=0.03, seed=k)
    for u, v, turn, asset, tilt in ((28.4, 2.5, 20, "old_tyre", 90), (32.6, -1.9, 60, "vintage_suitcase", 0), (36.0, 4.4, 200, "old_tyre", 90)):
        scanned(asset, (u, v, high(u, v) + (0.10 if tilt else 0)), (tilt, 0, turn), 0.95)
    for u, v, turn, size in ((24.9, 4.9, 40, 1.0), (27.4, -5.2, 160, 1.15), (31.5, 7.2, 250, 1.2)):
        scanned("dry_branches_medium_01", (u, v, high(u, v) - 0.03), (0, 0, turn), size, ratio=0.35)
    for u, v, turn, size in ((29.6, 4.9, 25, 0.9), (37.4, -8.0, 110, 1.0)):
        scanned("dead_tree_trunk", (u, v, high(u, v) - 0.05), (0, 0, turn), size, ratio=0.5), collider(u - 0.6, v - 0.6, u + 0.6, v + 0.6)
    post = roadside(2.5, 4.9)
    z = high(post.x, post.y)
    tube([(post.x, post.y, z - 0.3), (post.x + 0.22, post.y - 0.12, z + 2.5)], 0.035, c["iron"], smooth_path=False)
    box((0.025, 1.1, 0.72), (post.x + 0.18, post.y - 0.10, z + 2.15), c["bare"], rot=(8, 5, -40), bevel=0.004)


def litter(c):
    """Stalks and stones, thick by the door and thinner with distance."""
    points, faces = [], []
    while len(points) < 42000:
        a, r = rng.uniform(-math.pi / 2, math.pi / 2), 26 * rng.random() ** 0.8
        u, v = 21.5 + r * math.cos(a), r * math.sin(a)
        if abs(on_road(u, v)[1]) < 3.0 or (u < YARD["to"] + 0.3 and abs(v) < YARD["half"] + 0.5) or 0.5 * noise.noise(Vector((u * 0.35, v * 0.35, 4))) + 0.08 < rng.random() * 0.35:
            continue
        z = high(u, v)
        for _ in range(rng.randrange(3, 9)):
            way, tall, wide = rng.uniform(0, math.tau), rng.uniform(0.08, 0.34), rng.uniform(0.0015, 0.0035)
            root = Vector((u + rng.gauss(0, 0.05), v + rng.gauss(0, 0.05), z - 0.02))
            lean = Vector((math.cos(way), math.sin(way), 0)) * tall * rng.uniform(0.2, 1.1)
            across = Vector((-math.sin(way), math.cos(way), 0)) * wide
            n = len(points)
            middle, tip = root + lean * 0.4 + Vector((0, 0, tall * 0.7)), root + lean + Vector((0, 0, tall * rng.uniform(0.6, 1.0)))
            points += [root - across, root + across, middle + across * 0.8, middle - across * 0.8, tip]
            faces += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4)]
    grass = mesh_object("deadgrass", points, faces, [(0, 0)] * len(points), c["straw"], 180)
    grass["probe"] = True
    for _ in range(330):
        r = 1.0 + 17 * rng.random()
        a = rng.uniform(-1.5, 1.5)
        u, v = 23 + r * math.cos(a), r * math.sin(a) * 1.2
        size = 0.02 + 0.13 * rng.random() ** 4
        stone = sphere(size, (u, v, high(u, v) + size * 0.15), c["road" if rng.random() < 0.5 else "concrete"], rot=(rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 360)), scale=(1, rng.uniform(0.5, 0.9), rng.uniform(0.4, 0.7)), segments=7)
        stone.data.shade_flat()


def overcast():
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], split.inputs["Vector"]), links.new(split.outputs["Z"], ramp.inputs["Fac"]), links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.27, 0.265, 0.25, 1), (0.60, 0.60, 0.58, 1)
    bpy.context.scene.world = world


reset()
c = stuff()
ground(c), mouth(c), wood(c), poles(c), hearth(c), abandoned(c), litter(c), behind(c)
plug = cylinder(1.3, 0.3, (FACE + 0.12, 0, HOLE["up"]), material("plug", (0.1, 0.1, 0.1), 0.8), rot=(0, 90, 0))
plug["proxy"] = True
overcast()
us, vs = CORNER[0] + STEP * np.arange(GRID[0]), CORNER[1] + STEP * np.arange(GRID[1])
field = height(*np.meshgrid(us, vs, indexing="ij"))
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "wasteland.facts.json").write_text(json.dumps({"grid": GRID, "step": STEP, "corner": CORNER, "heights": np.round(field, 3).ravel().tolist(), "road": ROAD, "out": OUT, "yard": YARD, "camera": to_world(Vector((FACE + 0.62, 2.22, 7.05)))}))
finish(
    "wasteland",
    [],
    root=PLACE,
    resolution=4096,
    groups=("window",),
    detail=(("ashground|ashroad", 0.6), ("charredwood|wasteiron", 0.25), ("mouthconcrete|yardslab", 0.8), ("ruinbrick", 0.2)),
    views=[((FACE + 0.3, 0, OUT + 2.0), (34, 1, OUT + 1.2)), ((33, -3, OUT + 1.8), (20, 0.3, 5.6)), ((26, 1, OUT + 1.7), (40, 8, OUT + 0.6)), ((28, -1, OUT + 1.7), (30.2, -4.2, OUT + 0.6)), ((44, 14, 16), (28, 0, 4))],
)
