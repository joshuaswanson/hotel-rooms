"""The rock the lighthouse stands on and the outside of the tower, under a black sky with one lamp burning over the door."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
from bake import finish
from kit import *
from lighthouse_light import dusk
from lighthouse_plan import *
from skerry_rock import BOAT, PATH, height, path_at

FLAME = (1.0, 0.58, 0.25)
SEA = -4.6
rng = random.Random(101)


def stuff():
    return {
        "rock": material("skerryrock", scan="skerryrock", tile=3.4, mapping="world", bump=1.3),
        "kelp": material("skerryweed", scan="skerryweed", tile=1.7, mapping="world", bump=1.2),
        "wall": material("towerwall", scan="towerwall", tile=3.0),
        "band": material("towerband", scan="towerband", tile=3.0),
        "granite": material("towergranite", scan="granite_tile_03", tile=1.7, mapping="world", bump=1.0),
        "concrete": material("slipconcrete", scan="concrete", tile=2.2, mapping="world", bump=1.4),
        "iron": material("galleryiron", (0.045, 0.05, 0.052), 0.42, 0.35),
        "red": material("domered", (0.27, 0.028, 0.02), 0.34),
        "rust": material("chainrust", (0.12, 0.055, 0.03), 0.6, 0.4),
        "white": material("paraptwhite", (0.62, 0.62, 0.58), 0.4),
        "hull": material("dinghyhull", (0.52, 0.53, 0.5), 0.36),
        "keel": material("dinghykeel", (0.035, 0.09, 0.13), 0.4),
        "rope": material("lashing", scan="hessian_230", tile=0.25),
        "brass": material("doorbrass", (0.55, 0.38, 0.16), 0.35, 1.0),
        "lamp": material("bulkheadglass", (1.0, 0.8, 0.5), 0.2, glow=(1.0, 0.62, 0.28), power=6),
    }


def rock(c):
    """Fine where you walk, coarser towards the water, and nothing beneath the tower or the sea."""
    def lines(low, high, dense_low, dense_high, fine, coarse):
        out, x = [], low
        while x < high:
            out.append(x)
            away = max(dense_low - x, x - dense_high, 0)
            x += min(fine + away * 0.035, coarse)
        return np.array(out + [high])
    us, vs = lines(-13, 33, 7.6, 18.6, 0.085, 0.34), lines(-20, 20, -4.6, 4.6, 0.085, 0.34)
    grid_u, grid_v = np.meshgrid(us, vs, indexing="ij")
    z = height(grid_u, grid_v)
    keep = (z > -8.6) & (np.hypot(grid_u - CENTRE, grid_v) > 4.1)
    wide = len(vs)
    corner = np.arange(len(us) * wide).reshape(len(us), wide)
    a, b, d, e = corner[:-1, :-1], corner[1:, :-1], corner[1:, 1:], corner[:-1, 1:]
    whole = keep[:-1, :-1] & keep[1:, :-1] & keep[1:, 1:] & keep[:-1, 1:]
    middle = (z[:-1, :-1] + z[1:, 1:]) / 2
    ragged = middle + 0.8 * np.sin(grid_u[:-1, :-1] * 0.9) * np.sin(grid_v[:-1, :-1] * 0.7)
    points = np.stack([grid_u, grid_v, z], -1).reshape(-1, 3)
    for name, part in (("rock", whole & (ragged > -3.1)), ("weed", whole & (ragged <= -3.1))):
        faces = np.stack([a[part], b[part], d[part], e[part]], -1)
        used, index = np.unique(faces, return_inverse=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points[used].tolist(), [], index.reshape(-1, 4).tolist())
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(c["rock" if name == "rock" else "kelp"])
        mesh.shade_smooth()


def heights():
    """The same rock for the browser: what the sea breaks on and what your feet stand on."""
    step = (np.arange(ROCK_GRID) + 0.5) / ROCK_GRID * ROCK_SPAN
    u, v = CENTRE + 6 + ROCK_SPAN / 2 - step, -ROCK_SPAN / 2 + step
    grid_v, grid_u = np.meshgrid(v, u, indexing="ij")
    z = np.maximum(height(grid_u, grid_v), -14)
    (WORLD / "skerry.heights.bin").write_bytes(z.astype("<f4").tobytes())


def ring(r0, r1, a0, a1, z0, z1, mat, tile, step=3.0):
    count = max(1, math.ceil(abs(a1 - a0) / step))
    points, uvs = [], []
    for k in range(count + 1):
        a = a0 + (a1 - a0) * k / count
        for r, z in ((r0, z0), (r1, z1)):
            points.append(polar(r, a, z)), uvs.append((math.radians(a) * 4.0 / tile, z / tile))
    return mesh_object("tower", points, [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(count)], uvs, mat)


def tower(c):
    door = math.degrees(math.asin((DOORWAY["half"] + 0.0) / OUTER))
    openings = [(0.0, door, -0.02, DOORWAY["tall"])]
    for a, h, low, high in WINDOWS:
        openings.append((a, math.degrees(math.asin(INNER * math.sin(math.radians(h)) * 0.8 / OUTER)), low + 0.10, high - 0.06))
    turns = sorted({-180.0, 180.0, *[a + s * h for a, h, _, _ in openings for s in (-1, 1)]})
    levels = sorted({-1.6, -0.6, 0.0, 3.7, 6.3, 9.0, *[z for o in openings for z in o[2:]]})
    for z0, z1 in zip(levels, levels[1:]):
        for a0, a1 in zip(turns, turns[1:]):
            if any(abs((a0 + a1) / 2 - a) < h and low < (z0 + z1) / 2 < high for a, h, low, high in openings):
                continue
            ring(outside_radius(z0), outside_radius(z1), a0, a1, z0, z1, c["band" if 3.7 <= (z0 + z1) / 2 <= 6.3 else "wall"], 3.0)
    for a, h, low, high in openings[1:]:
        out, side = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)), Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        wide, r = OUTER * math.sin(math.radians(h)), outside_radius((low + high) / 2)
        spot = lambda depth, s, z: Vector((CENTRE, 0, z)) + out * depth + side * s
        for (s0, z0), (s1, z1) in (((-wide, low), (-wide, high)), ((-wide, high), (wide, high)), ((wide, high), (wide, low)), ((wide, low), (-wide, low))):
            corners = [spot(OUTER - 0.34, s0, z0), spot(OUTER - 0.34, s1, z1), spot(r + 0.01, s1, z1), spot(r + 0.01, s0, z0)]
            facing = (corners[1] - corners[0]).cross(corners[3] - corners[0]).dot(spot(r, 0, (low + high) / 2) - sum(corners, Vector()) / 4)
            quad(corners if facing > 0 else corners[::-1], c["granite"], "reveal")
        spin = math.degrees(math.atan2(out.y, out.x))
        for z, tall in ((low - 0.09, 0.18), (high + 0.1, 0.2)):
            box((0.16, 2 * wide + 0.34, tall), spot(r + 0.02, 0, z), c["granite"], rot=(0, 0, spin), bevel=0.012)
    half, tall = DOORWAY["half"], DOORWAY["tall"]
    for s in (-1, 1):
        for k in range(5):
            deep = 0.30 if k % 2 else 0.22
            span(8.24, s * half, tall * k / 5, 8.62, s * (half + deep), tall * (k + 1) / 5 - 0.006, c["granite"], bevel=0.012)
    span(8.22, -half - 0.34, tall, 8.66, half + 0.34, tall + 0.34, c["granite"], bevel=0.016)
    span(8.2, -half - 0.12, -0.5, 9.0, half + 0.12, -0.012, c["granite"], bevel=0.014)
    span(8.9, -half - 0.32, -0.7, 9.5, half + 0.32, -0.13, c["granite"], bevel=0.014)
    base = Vector((8.66, 0, tall + 0.62))
    lathe([(0, 0), (0.10, 0), (0.105, 0.012), (0.085, 0.03), (0, 0.03)], base - Vector((0.18, 0, 0)), c["iron"], rot=(0, 90, 0), segments=36)
    tube([base - Vector((0.16, 0, 0)), base + Vector((0.12, 0, 0.1)), base + Vector((0.2, 0, 0.02))], 0.014, c["iron"])
    globe = base + Vector((0.2, 0, -0.1))
    lathe([(0, -0.09), (0.045, -0.08), (0.068, -0.04), (0.07, 0.02), (0.06, 0.06), (0, 0.06)], globe, c["lamp"], segments=36, name="doorlamp")
    lathe([(0.03, 0.14), (0.075, 0.1), (0.15, 0.055), (0.155, 0.045), (0.06, 0.06)], globe, c["iron"], segments=40)
    for k in range(6):
        a = math.tau * k / 6
        tube([globe + Vector((r * math.cos(a), r * math.sin(a), z)) for r, z in ((0.07, 0.06), (0.082, 0.0), (0.06, -0.075), (0.0, -0.105))], 0.0035, c["iron"], resolution=2)
    light("POINT", globe - Vector((0, 0, 0.0)), 210, FLAME, 0.08)


def crown(c):
    """The gallery round the lantern, its railing, and the dome with its vane."""
    z = 9.0
    lathe([(4.16, z - 0.42), (4.22, z - 0.40), (4.3, z - 0.25), (4.55, z - 0.08), (4.95, z), (5.0, z + 0.03), (5.0, z + 0.16), (4.9, z + 0.19), (3.3, z + 0.19)], (CENTRE, 0, 0), c["granite"], segments=120)
    for k in range(20):
        a = math.radians(18 * k)
        way = Vector((math.cos(a), math.sin(a), 0))
        box((0.55, 0.13, 0.3), Vector((CENTRE, 0, z - 0.17)) + way * 4.5, c["granite"], rot=(0, 24, 18 * k), bevel=0.012)
        post = Vector((CENTRE, 0, z + 0.19)) + way * 4.86
        tube([post, post + Vector((0, 0, 1.06))], 0.018, c["iron"], smooth_path=False, resolution=3), sphere(0.03, post + Vector((0, 0, 1.08)), c["iron"], segments=12)
    for lift, r in ((0.35, 0.011), (0.7, 0.011), (1.06, 0.02)):
        torus(4.86, r, (CENTRE, 0, z + 0.19 + lift), c["iron"], segments=140, sides=8)
    sill, head = GLASS["sill"], GLASS["head"]
    lathe([(INNER + 0.09, LANTERN), (INNER + 0.09, sill - 0.02), (INNER + 0.21, sill), (INNER + 0.21, sill + 0.04), (INNER + 0.02, sill + 0.05)], (CENTRE, 0, 0), c["white"], rot=(0, 0, GALLERY["to"] + 0.7), segments=120, sweep=360 - (GALLERY["to"] - GALLERY["from"]) - 1.4)
    lathe([(INNER - 0.02, head - 0.03), (INNER + 0.3, head - 0.06), (INNER + 0.33, head - 0.02), (INNER + 0.12, head + 0.1), (3.12, head + 0.48), (2.4, head + 1.0), (1.4, head + 1.4), (0.5, head + 1.62), (0.34, head + 1.66), (0.34, head + 1.95), (0.42, head + 1.98), (0.36, head + 2.15), (0.2, head + 2.3), (0, head + 2.34)], (CENTRE, 0, 0), c["red"], segments=120, smooth=28)
    for k in range(16):
        a = math.radians(22.5 * k)
        tube([Vector((CENTRE + r * math.cos(a), r * math.sin(a), head + h + 0.012)) for r, h in ((INNER + 0.12, 0.1), (3.12, 0.48), (2.4, 1.0), (1.4, 1.4), (0.5, 1.62))], 0.016, c["red"], resolution=3)
    top = Vector((CENTRE, 0, head + 2.3))
    tube([top, top + Vector((0, 0, 1.5))], 0.016, c["iron"], smooth_path=False)


def rail(c):
    """Iron posts drilled into the rock either side of the path, with a chain slung between them. The sea has bent the last few."""
    line, run = [], []
    for (a, b), (d, e) in zip(PATH, PATH[1:]):
        count = max(1, round(math.hypot(d - a, e - b) / 1.35))
        for k in range(count):
            line.append((a + (d - a) * k / count, b + (e - b) * k / count, math.atan2(e - b, d - a)))
    line = [p for p in line if p[0] > 9.7]
    for side in (-1, 1):
        tops = []
        for k, (u, v, way) in enumerate(line):
            u, v = u - side * math.sin(way) * 0.88, v + side * math.cos(way) * 0.88
            base = Vector((u, v, float(height(u, v)) - 0.1))
            bent = max(k - len(line) + 4, 0) * (0.10 if side > 0 else 0.16)
            if side < 0 and k == len(line) - 2:
                tube([base, base + Vector((-0.05, 0.02, 0.3)), base + Vector((-0.32, 0.05, 0.36))], 0.022, c["rust"], resolution=4)
                tops.append(None)
                continue
            top = base + Vector((-bent, rng.uniform(-0.05, 0.05), 1.05 - bent * 0.4))
            tube([base, base + Vector((-bent * 0.15, 0, 0.5)), top], 0.022, c["rust"], resolution=4), cylinder(0.055, 0.05, base + Vector((0, 0, 0.12)), c["rust"], segments=16)
            torus(0.032, 0.008, top + Vector((0, 0, 0.02)), c["rust"], rot=(90, 0, math.degrees(way)), segments=20, sides=8)
            tops.append(top + Vector((0, 0, 0.02)))
        for p, q in zip(tops, tops[1:]):
            if p is None and q is None or q is None:
                if p is not None:
                    hang = [p, p + Vector((0.05, 0, -0.45)), p + Vector((0.14, side * 0.05, -0.93)), p + Vector((0.6, side * 0.1, -1.03))]
                    chain(hang, c)
                continue
            if p is None:
                continue
            chain([p + (q - p) * t + Vector((0, 0, -0.30 * (1 - (2 * t - 1) ** 2))) for t in [i / 8 for i in range(9)]], c)


def chain(points, c):
    """Links threaded along a line."""
    link, laid, turn, kept = 0.066, 0.0, 0, None
    lengths = [(q - p).length for p, q in zip(points, points[1:])]
    total = sum(lengths)
    for k in range(int(total / link)):
        want, i = (k + 0.5) * link, 0
        while want > lengths[i]:
            want, i = want - lengths[i], i + 1
        way = (points[i + 1] - points[i]).normalized()
        piece = torus(0.022, 0.0065, (0, 0, 0), c["rust"], segments=10, sides=5, name="link")
        side = way.cross(Vector((0, 0, 1))).normalized() if k % 2 else way.cross(way.cross(Vector((0, 0, 1)))).normalized()
        frame = Matrix((way, side.cross(way), side)).transposed().to_4x4()
        piece.matrix_world = Matrix.Translation(points[i] + way * want) @ frame @ Matrix.Diagonal((1.95, 1.0, 1.0, 1.0))


def dinghy(c):
    """The station's boat, bottom up on its chocks in the lee of the rock and lashed to four ringbolts."""
    at, turn = Vector((*BOAT[:2], 0)), math.degrees(BOAT[2])
    ground = float(height(at.x, at.y)) + 0.05
    base = Matrix.Translation((at.x, at.y, ground + 0.03)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    long, beam, deep = 3.3, 1.36, 0.56

    def skin(s, t):
        """`s` along from bow to stern, `t` round from one gunwale to the other. Planks lap."""
        x = (s - 0.5) * long
        full = min(1.0, (1.18 * s) ** 0.62) * (1 - 0.18 * max(s - 0.7, 0) / 0.3)
        a = math.pi * t
        lap = 0.011 * ((abs(t - 0.5) * 12) % 1)
        y = math.cos(a) * beam / 2 * full
        bottom = deep * (0.88 + 0.12 * full) * (1 + 0.1 * (1 - s) ** 3)
        z = bottom * math.sin(a) ** (0.62 + 0.55 * (1 - full)) + 0.13 * (1 - math.sin(a)) * -abs(s - 0.55) * 0.0
        return base @ Vector((x, y + lap * math.copysign(1, y), z + lap * 0.6))
    rows, cols = 34, 49
    points = [skin(max(i / (rows - 1), 0.002), j / (cols - 1)) for i in range(rows) for j in range(cols)]
    faces = [(i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols - 1)]
    hull = mesh_object("dinghy", points, faces, [(j / cols, i / rows) for i in range(rows) for j in range(cols)], c["hull"], 30)
    hull.modifiers.new("thick", "SOLIDIFY").thickness = 0.02
    stern = [skin(1, j / (cols - 1)) for j in range(cols)]
    mesh_object("transom", stern, [tuple(range(cols))], [(j, 0) for j in range(cols)], c["hull"], 30).modifiers.new("thick", "SOLIDIFY").thickness = 0.03
    ridge = [skin(s, 0.5) + Vector((0, 0, 0.022)) for s in [0.02 + 0.97 * i / 14 for i in range(15)]]
    for p, q in zip(ridge, ridge[1:]):
        box(((q - p).length + 0.01, 0.035, 0.07), (p + q) / 2, c["keel"], rot=(0, -math.degrees(math.asin((q - p).normalized().z)), turn), bevel=0.004)
    for side in (0.0, 1.0):
        tube([skin(max(s, 0.002), side) + Vector((0, 0, 0.012)) for s in [i / 16 for i in range(17)]], 0.024, c["keel"], resolution=3)
    for s in (0.27, 0.72):
        over = [skin(s, t) + Vector((0, 0, 0.012)) + (skin(s, t) - skin(s, 0.5) + Vector((0, 0, 0.2))).normalized() * 0.014 for t in [i / 22 for i in range(23)]]
        over[11] += Vector((0, 0, 0.05))
        ends = []
        for near, sign in ((over[0], 1), (over[-1], -1)):
            out = (near - skin(s, 0.5)).normalized()
            spot = near + Vector((out.x, out.y, 0)).normalized() * 0.34
            spot.z = float(height(spot.x, spot.y)) + 0.03
            torus(0.04, 0.009, spot, c["rust"], rot=(90, 0, turn), segments=20, sides=8), ends.append(spot + Vector((0, 0, 0.03)))
        tube([ends[0], *over, ends[1]], 0.011, c["rope"], smooth_path=False, resolution=3)
        block = base @ Vector(((s - 0.5) * long, 0, -0.03))
        box((0.12, beam * 0.62, 0.14), block + Vector((0, 0, -0.035)), c["concrete"], rot=(0, 0, turn), bevel=0.01)
    collider(at.x - 1.0, at.y - 1.5, at.x + 1.0, at.y + 1.5, None)


def boulders(c):
    for k in range(30):
        a, r = rng.uniform(-1.5, 1.5), rng.uniform(7.0, 15.5)
        u, v = CENTRE + r * math.cos(a), r * math.sin(a) * 0.85
        if float(path_at(np.array([u]), np.array([v]))[0][0]) < 1.7 or math.hypot(u - BOAT[0], v - BOAT[1]) < 2.6 or u < 6:
            continue
        size = rng.uniform(0.22, 0.75)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
        shift = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
        planes = [Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() for _ in range(9)]
        for vert in bm.verts:
            p = vert.co.normalized()
            cut = min(1.0, *[rng_d / max(p.dot(n), 0.05) for n, rng_d in zip(planes, (0.62, 0.7, 0.74, 0.66, 0.78, 0.7, 0.8, 0.72, 0.68))])
            vert.co = p * cut * (1 + 0.10 * noise.noise(p * 2 + shift) + 0.03 * noise.noise(p * 7 + shift))
        mesh = bpy.data.meshes.new("boulder")
        bm.to_mesh(mesh), bm.free()
        obj = bpy.data.objects.new("boulder", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = place((u, v, float(height(u, v)) + size * 0.22), (rng.uniform(0, 360), rng.uniform(0, 360), rng.uniform(0, 360)), (size, size * rng.uniform(0.7, 1.0), size * rng.uniform(0.55, 0.9)))
        mesh.materials.append(c["rock"]), mesh.shade_smooth()
        if size > 0.42:
            collider(u - size * 0.7, v - size * 0.7, u + size * 0.7, v + size * 0.7)


reset()
c = stuff()
WORLD.mkdir(parents=True, exist_ok=True)
rock(c), heights(), tower(c), crown(c), rail(c), dinghy(c), boulders(c)
hidden = lathe([(OUTER - 0.36, -1), (OUTER - 0.36, 9.0)], (CENTRE, 0, 0), material("innards", (0.02, 0.02, 0.02), 1), segments=48)
shut = span(8.18, -0.5, 0, 8.22, 0.5, 2.12, material("shutdoor", (0.1, 0.06, 0.03), 0.8), bevel=0)
sea = quad([(-60, -60, SEA), (90, -60, SEA), (90, 60, SEA), (-60, 60, SEA)], material("darksea", (0.03, 0.05, 0.05), 0.5))
for obj in (hidden, shut, sea):
    obj["proxy"] = True
dusk()
finish(
    "skerry",
    [],
    root=Matrix.Translation((-1.35, 10, 0)) @ Matrix.Rotation(math.pi, 4, "Z"),
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("skerryrock", 0.7), ("skerryweed", 0.35), ("towerwall|towerband|domered|paraptwhite", 0.45), ("chainrust|galleryiron", 0.15)),
    views=[((9.6, -0.1, 1.55), (17, 0.6, 0.2)), ((16.5, 1.2, 0.9), (6, 0.2, 3.2)), ((11.6, 0.6, 1.5), (8.8, 4.4, 0.4)), ((30, -14, 3), (6, 0, 3)), ((12.2, -0.4, 1.3), (12.4, -8, -0.6)), ((8.9, 0, 1.6), (8.9, -6, -0.3))],
)
