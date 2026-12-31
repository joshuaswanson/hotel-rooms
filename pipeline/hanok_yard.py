"""The hanok's swept courtyard, its walls, and the tiled roofs that step down the hill towards the city."""

import numpy as np
from hanok_plan import *
from hanok_roof import *
from kit import _link
from ryokan_yard import flagstone, moved, sweep
from trimmings import sheet

rng = random.Random(1392)
TREES = BUILD / "hanok_trees.npz"
STANDING = Matrix.Rotation(math.pi / 2, 4, "X")
WARM = (1, 0.70, 0.40)
GATE = (10.9, -8.6)
CHIMNEY = (3.6, 7.0)
VILLAGE = [
    (24.6, 3.2, 8, 7.4, 4.2), (25.6, -6.4, -6, 6.6, 4.0), (31.5, 9.8, 14, 7.0, 4.2), (31.8, -1.2, 3, 8.2, 4.4), (33.5, -9.8, -12, 6.6, 4.0),
    (39.0, 4.8, -5, 8.0, 4.4), (40.5, -5.2, 9, 7.2, 4.2), (39.5, 13.6, 20, 7.0, 4.2), (47.0, 9.6, 6, 7.6, 4.4), (48.0, -0.4, -4, 8.4, 4.6), (47.0, -10.6, -14, 7.4, 4.2),
    (56.0, 5.0, 10, 8.0, 4.6), (57.0, -6.0, 4, 8.0, 4.4), (55.0, 15.6, 16, 7.4, 4.2), (55.5, -16.0, -18, 7.4, 4.2), (66.0, 11.0, 2, 9.0, 4.8), (67.0, 0.4, -8, 8.6, 4.6), (66.0, -11.2, 6, 8.6, 4.6),
    (16.5, 14.2, 86, 6.8, 4.0), (17.0, -14.6, -84, 6.8, 4.0), (3.5, 19.0, 80, 7.2, 4.2), (4.0, -18.6, -88, 7.2, 4.2), (78.0, 5.0, 4, 9.5, 5.0), (79.0, -8.0, -6, 9.5, 5.0), (77.0, 18.0, 12, 9.0, 4.8), (76.0, -20.0, -12, 9.0, 4.8),
]


def land(c):
    earth = material("peagravel", scan="peagravel", tile=1.5, mapping="world", bump=1.0)
    grass = material("hillgrass", scan="forest_leaves_02", tile=2.2, mapping="world")

    def patch(us, vs, mat, wanted, name):
        zs = ground(*np.meshgrid(us, vs))
        points = [(u, v, float(zs[j, i])) for j, v in enumerate(vs) for i, u in enumerate(us)]
        n = len(us)
        faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(vs) - 1) for i in range(n - 1) if wanted((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2)]
        used = sorted({i for f in faces for i in f})
        again = {old: new for new, old in enumerate(used)}
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([points[i] for i in used], [], [tuple(again[i] for i in f) for f in faces])
        _link(name, mesh, Matrix(), mat, 180)

    inside = lambda u, v: u < WALL["u"] and abs(v) < WALL["v"]
    patch(np.linspace(2.0, WALL["u"], 61), np.linspace(-WALL["v"], WALL["v"], 69), earth, lambda u, v: True, "yard")
    us = np.concatenate([np.linspace(-14, 2.0, 12), np.linspace(2.0, WALL["u"], 16)[1:], np.linspace(WALL["u"], 30, 22)[1:], np.linspace(30, 95, 40)[1:]])
    vs = np.concatenate([np.linspace(-48, -WALL["v"], 32), np.linspace(-WALL["v"], WALL["v"], 14)[1:], np.linspace(WALL["v"], 48, 32)[1:]])
    patch(us, vs, grass, lambda u, v: not inside(u, v), "hill")


def yard_wall(c, start, end, top, gap=None):
    """Field stones in clay below, plaster lined with roof tile above, and a little tiled roof to keep the rain off."""
    a, b = Vector((*start, 0)), Vector((*end, 0))
    long, way = (b - a).length, (b - a).normalized()
    turn = math.atan2(way.y, way.x)
    rubble = material("yardrubble", scan="stone_wall_04", tile=1.5, mapping="world", bump=1.3)
    runs = [(0, long)] if gap is None else [(0, gap[0]), (gap[1], long)]
    for from_, to in runs:
        frame = Matrix.Translation(a + way * from_) @ Matrix.Rotation(turn, 4, "Z")
        reach = to - from_
        tall = top - SOIL
        parts = [span(0, -0.17, SOIL - 0.25, reach, 0.17, SOIL + tall * 0.56, rubble, bevel=0.02), span(0, -0.145, SOIL + tall * 0.56, reach, 0.145, top - 0.1, c["wall"], bevel=0)]
        for k in range(3):
            z = SOIL + tall * 0.56 + (tall * 0.44 - 0.1) * (k + 0.6) / 3.4
            count = int(reach / 0.29)
            for side in (-1, 1):
                parts += [box((0.225, 0.02, 0.017), ((i + 0.5 + 0.5 * (k % 2)) * reach / count, side * 0.146, z), c["tile"], bevel=0) for i in range(count - (k % 2))]
        eave = 0.31
        for side in (-1, 1):
            place_ = lambda s, t, side=side: (reach * (s if side < 0 else 1 - s), side * (eave - (eave - 0.05) * t), top - 0.06 + 0.17 * t)
            parts += slope(place_, max(2, round(reach / 0.235)), 2, c["tile"], bead=0.046)
        parts += [span(0, -0.27, top - 0.115, reach, 0.27, top - 0.075, c["tile"], bevel=0)]
        parts += ridge([(x, 0, top + 0.12) for x in np.linspace(0, reach, max(3, int(reach)))], c, 0.72, 2)
        moved(parts, frame)
        p, q = frame @ Vector((0, 0, 0)), frame @ Vector((reach, 0, 0))
        collider(min(p.x, q.x) - 0.2, min(p.y, q.y) - 0.2, max(p.x, q.x) + 0.2, max(p.y, q.y) + 0.2)


def gate(c):
    """A small tiled gate in the west wall, its two plank leaves shut for the night."""
    u, v = GATE
    base = Matrix.Translation((u, v, SOIL))
    pine, parts = c["pine"], []
    for x in (-0.82, 0.82):
        parts += [limb((x, 0, 0.12), (x, 0, 2.28), 0.095, 0.088, pine), box((0.32, 0.32, 0.2), (x, 0, 0.06), c["stone"], bevel=0.03)]
    parts += [box((1.55, 0.13, 0.16), (0, 0, 0.13), pine, bevel=0.015), box((1.9, 0.14, 0.17), (0, 0, 2.02), pine, bevel=0.015), box((2.1, 0.12, 0.14), (0, 0, 2.3), pine, bevel=0.012)]
    for s in (-1, 1):
        for k in range(4):
            parts.append(box((0.172, 0.045, 1.72), (s * (0.09 + 0.176 * k), 0.0, 1.07), pine, bevel=0.004))
        for z in (0.45, 1.1, 1.72):
            parts += [box((0.68, 0.03, 0.08), (s * 0.355, 0.036, z), pine, bevel=0.005), studs([(s * x, 0.051, z) for x in np.linspace(0.08, 0.62, 5)], (0, 1, 0), 0.014, c["iron"])]
        parts += ring_pull((s * 0.1, 0.025, 1.28), (0, 1, 0), c, 0.045)
        parts += slope(lambda t_, t, s=s: ((2 * t_ - 1) * 1.45 * (1 if s < 0 else -1), s * (0.95 - 0.92 * t), 2.32 + 0.46 * (0.7 * t + 0.3 * t * t) + 0.08 * abs(2 * t_ - 1) ** 3), 10, 4, c["tile"])
    for x in np.linspace(-1.35, 1.35, 10):
        for s in (-1, 1):
            parts.append(limb((x, 0, 2.62), (x, s * 0.88, 2.27), 0.034, 0.03, pine, sides=9))
    parts += ridge([(x, 0, 2.86 + 0.08 * abs(x / 1.5) ** 3) for x in np.linspace(-1.5, 1.5, 11)], c, 0.95, 3, 0.05)
    moved(parts, base)
    collider(u - 1.1, v - 0.25, u + 1.1, v + 0.25)
    flagstone(u, v + 0.62, 0.42, SOIL + 0.05, c["stone"], 0.12, 1.3)


def onggi(at, tall, wide, c, seed=0):
    """A brown kimchi jar sunk to its shoulder, with a lid like a hat. `at` is where its foot would be; nothing is made far below the soil."""
    glaze = material(f"onggi{seed % 3}", ((0.085, 0.036, 0.016), (0.055, 0.026, 0.014), (0.115, 0.052, 0.024))[seed % 3], 0.24, coat=0.45)
    shape = [(0.985, 0.52), (1.0, 0.62), (0.985, 0.72), (0.90, 0.84), (0.74, 0.925), (0.70, 0.95), (0.735, 0.975), (0.735, 1.0), (0.66, 1.0), (0.64, 0.95), (0, 0.94)]
    lathe([(r * wide / 2, z * tall) for r, z in shape], at, glaze, segments=48, smooth=60)
    torus(float(np.interp(0.80, [0.72, 0.84], [0.985, 0.90])) * wide / 2, 0.005, (at[0], at[1], at[2] + 0.80 * tall), glaze, segments=44, sides=6)
    r = wide / 2 * 0.80
    lathe([(0, 0), (r, 0), (r + 0.012, 0.012), (r + 0.006, 0.03), (r * 0.62, 0.062), (r * 0.26, 0.075), (r * 0.24, 0.1), (r * 0.3, 0.115), (0, 0.12)], (at[0], at[1], at[2] + tall * 0.985), glaze, segments=44, smooth=50)


def kimchi_bed(c):
    """Kimchi jars buried for the winter in a bed of packed earth, held in by a low kerb."""
    u0, v0, u1, v1 = JARS
    kerb = 0.13
    rubble = material("yardrubble", scan="stone_wall_04", tile=1.5, mapping="world", bump=1.3)
    for a, b, d, e in ((u0, v0, u1, v0 + kerb), (u0, v1 - kerb, u1, v1), (u0, v0 + kerb, u0 + kerb, v1 - kerb), (u1 - kerb, v0 + kerb, u1, v1 - kerb)):
        span(a, b, SOIL - 0.1, d, e, SOIL + 0.10, rubble, bevel=0.03)
    jars, seed = [], 0
    for v, wide, count, shift in ((v1 - 0.62, 0.70, 4, 0.0), (v1 - 1.50, 0.62, 4, 0.18), (v1 - 2.33, 0.54, 5, 0.0)):
        for k in range(count):
            u = u0 + 0.12 + (u1 - u0 - 0.24) * (k + 0.5) / count + shift - 0.09 * (shift > 0) + rng.uniform(-0.03, 0.03)
            jars.append((u, v + rng.uniform(-0.04, 0.04), wide * rng.uniform(0.93, 1.03), rng.uniform(0.66, 0.74)))

    def soil(s, t):
        u, v = u0 + 0.06 + (u1 - u0 - 0.12) * s, v0 + 0.06 + (v1 - v0 - 0.12) * t
        heaped = max(math.exp(-(((math.hypot(u - a, v - b) - w / 2) / 0.085) ** 2)) for a, b, w, _ in jars)
        return Vector((u, v, SOIL + 0.055 + 0.035 * heaped + 0.016 * noise.noise(Vector((u * 3, v * 3, 2))) + 0.008 * noise.noise(Vector((u * 13, v * 13, 5)))))

    sheet(soil, 110, 100, (u1 - u0, v1 - v0), material("jarearth", scan="dirt_floor", tile=1.6, bump=1.2), 0.002, "soil")
    for u, v, wide, sunk in jars:
        tall = wide * 1.32
        onggi((u, v, SOIL + 0.06 - sunk * tall), tall, wide, c, seed)
        seed += rng.randrange(1, 3)
    collider(u0 - 0.05, v0 - 0.05, u1 + 0.05, v1 + 0.05)


def platform(c):
    """The wide low bench where the evening is spent, with rice wine and pancakes on a tray."""
    u, v = BENCH
    frame = Matrix.Translation((u, v, SOIL)) @ Matrix.Rotation(math.radians(8), 4, "Z")
    pine, pale, brass, parts = c["pine"], c["pale"], c["brass"], []
    wide, long, top = 1.7, 2.1, 0.42
    for x in (-1, 1):
        parts.append(box((0.1, long, 0.13), (x * (wide / 2 - 0.05), 0, top - 0.065), pine, bevel=0.01))
        for y in (-1, 1):
            parts += [box((0.11, 0.11, top - 0.13), (x * (wide / 2 - 0.1), y * (long / 2 - 0.12), (top - 0.13) / 2 + 0.02), pine, bevel=0.01), box((0.2, 0.2, 0.05), (x * (wide / 2 - 0.1), y * (long / 2 - 0.12), 0.01), c["stone"], bevel=0.015)]
    for y in (-1, 1):
        parts.append(box((wide - 0.2, 0.1, 0.13), (0, y * (long / 2 - 0.05), top - 0.065), pine, bevel=0.01))
    count = 14
    for k in range(count):
        x = -wide / 2 + 0.1 + (wide - 0.2) * (k + 0.5) / count
        parts.append(box(((wide - 0.2) / count - 0.004, long - 0.2, 0.03), (x, 0, top - 0.016 + rng.uniform(-0.001, 0.001)), pale, bevel=0.003))
    tray = Vector((0.12, 0.1, top))
    parts += [plate(rounded(0.52, 0.74, 0.08), 0.014, Matrix.Translation(tray + Vector((0, 0, 0.008))), c["lacquer"], bevel=0.004)]
    pot = tray + Vector((0.08, 0.2, 0.015))
    parts += [lathe([(0, 0), (0.085, 0), (0.105, 0.02), (0.115, 0.06), (0.105, 0.11), (0.075, 0.14), (0.055, 0.146), (0, 0.15)], pot, brass, segments=48, smooth=55), lathe([(0, 0.144), (0.052, 0.148), (0.045, 0.158), (0.012, 0.165), (0.01, 0.175), (0.017, 0.185), (0, 0.192)], pot, brass, segments=32, smooth=55)]
    parts += [tube([pot + Vector((-0.09, -0.02, 0.06)), pot + Vector((-0.15, -0.035, 0.09)), pot + Vector((-0.175, -0.04, 0.135))], 0.014, brass), tube([pot + Vector((0, -0.075, 0.13)), pot + Vector((0, -0.09, 0.25)), pot + Vector((0, 0.09, 0.25)), pot + Vector((0, 0.075, 0.13))], 0.006, brass)]
    milk = material("makgeolli", (0.78, 0.76, 0.68), 0.25)
    for x, y in ((-0.12, 0.06), (-0.08, 0.24)):
        at = tray + Vector((x, y, 0.015))
        parts += [lathe([(0, 0), (0.04, 0), (0.046, 0.01), (0.068, 0.035), (0.073, 0.046), (0.067, 0.045), (0.04, 0.014), (0, 0.012)], at, brass, segments=40, smooth=55), cylinder(0.060, 0.001, at + Vector((0, 0, 0.032)), milk, segments=36, bevel=0)]
    dish = tray + Vector((0.0, -0.18, 0.015))
    parts.append(lathe([(0, 0.003), (0.06, 0.003), (0.066, 0), (0.142, 0.02), (0.15, 0.028), (0.14, 0.027), (0.062, 0.012), (0, 0.012)], dish, c["white"], segments=48, smooth=55))
    scallion, chilli = material("scallion", (0.06, 0.16, 0.025), 0.5), material("chilli", (0.50, 0.025, 0.012), 0.35)
    outline = [((0.108 + 0.008 * math.sin(5 * a) + 0.004 * math.sin(13 * a)) * math.cos(a), (0.108 + 0.007 * math.sin(4 * a + 1)) * math.sin(a)) for a in np.linspace(0, math.tau, 60, endpoint=False)]
    crust = material("pancake", (0.62, 0.36, 0.11), 0.55)
    parts.append(plate(outline, 0.012, Matrix.Translation(dish + Vector((0, 0, 0.0195))), crust, bevel=0.005))
    for k in range(18):
        a, r = rng.uniform(0, math.pi), rng.uniform(0, 0.07)
        spot = rng.uniform(0, math.tau)
        parts.append(box((rng.uniform(0.05, 0.1), 0.0065, 0.004), dish + Vector((r * math.cos(spot), r * math.sin(spot), 0.0265)), scallion if k % 4 else chilli, rot=(0, 0, math.degrees(a)), bevel=0.0015))
    for y in (0.012, -0.012):
        parts.append(tube([tray + Vector((-0.2, -0.32 + y * 0.6, 0.02)), tray + Vector((-0.17, -0.08 + y, 0.02))], 0.003, brass, resolution=2, smooth_path=False))
    basket = Vector((-0.42, -0.62, top))
    parts.append(lathe([(0, 0.004), (0.2, 0.004), (0.25, 0.03), (0.275, 0.065), (0.27, 0.07), (0.24, 0.036), (0.19, 0.012), (0, 0.012)], basket, material("reedbasket", scan="hessian_230", tile=0.35, bump=2), segments=48, smooth=50))
    for k in range(90):
        a, r = rng.uniform(0, math.tau), 0.2 * math.sqrt(rng.random())
        at = basket + Vector((r * math.cos(a), r * math.sin(a), 0.022 + 0.03 * rng.random()))
        way = rng.uniform(0, math.tau)
        side = Vector((math.cos(way), math.sin(way), 0))
        parts.append(tube([at - side * 0.035, at + Vector((0, 0, 0.006)), at + side * 0.035 + Vector((0, 0, -0.004))], 0.0068, chilli, resolution=1))
    parts.append(cushion((0.52, 0.52, 0.08), (0.44, -0.6, top + 0.043), c["navy"], puff=0.42, wrinkle=0.007, seed=71, rot=(0, 0, 7)))
    lamp = Vector((-0.55, 0.72, top))
    for x in (-1, 1):
        for y in (-1, 1):
            parts.append(box((0.014, 0.014, 0.3), lamp + Vector((x * 0.08, y * 0.08, 0.15)), pine, bevel=0.002))
    parts += [box((0.146, 0.146, 0.22), lamp + Vector((0, 0, 0.15)), c["glow"], bevel=0), box((0.2, 0.2, 0.016), lamp + Vector((0, 0, 0.305)), pine, bevel=0.003), box((0.18, 0.18, 0.016), lamp + Vector((0, 0, 0.03)), pine, bevel=0.003)]
    moved(parts, frame)
    at = frame @ (lamp + Vector((0, 0, 0.17)))
    light("POINT", at, 16, WARM, 0.09)
    collider(u - 1.0, v - 1.2, u + 1.0, v + 1.2)


def stone_lantern(at, c):
    u, v = at
    z = float(ground(u, v))
    stone, parts = c["stone"], []
    block = lambda profile, low: parts.append(lathe(profile, (0, 0, low), stone, segments=8, smooth=25))
    block([(0, 0), (0.33, 0), (0.33, 0.1), (0.22, 0.2), (0.14, 0.24), (0, 0.24)], -0.04), block([(0, 0), (0.1, 0), (0.095, 0.6), (0, 0.6)], 0.2)
    block([(0, 0), (0.12, 0), (0.24, 0.1), (0.25, 0.15), (0, 0.15)], 0.78)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        parts.append(box((0.07, 0.07, 0.28), (0.145 * math.cos(a), 0.145 * math.sin(a), 1.07), stone, rot=(0, 0, 45 + 90 * k), bevel=0.01))
    parts.append(cylinder(0.075, 0.24, (0, 0, 1.06), c["glow"], segments=16))
    block([(0, 0), (0.37, 0.0), (0.38, 0.045), (0.2, 0.13), (0.09, 0.2), (0, 0.2)], 1.2), parts.append(sphere(0.055, (0, 0, 1.44), stone, segments=16))
    moved(parts, Matrix.Translation((u, v, z)))
    light("POINT", (u, v, z + 1.07), 13, WARM, 0.08)
    collider(u - 0.28, v - 0.28, u + 0.28, v + 0.28)


def basin(c):
    """A hollowed boulder of water with a gourd dipper."""
    u, v = 9.6, 3.0
    outline = [(r, z) for r, z in ((0, 0), (0.33, 0), (0.42, 0.12), (0.43, 0.3), (0.38, 0.38), (0.31, 0.37), (0.27, 0.2), (0, 0.17))]
    lathe(outline, (0, 0, 0), c["stone"], segments=40, smooth=50).matrix_world = Matrix.Translation((u, v, SOIL - 0.03)) @ Matrix.Rotation(0.4, 4, "Z") @ Matrix.Diagonal((1.25, 0.95, 1, 1))
    gourd = material("gourd", (0.50, 0.32, 0.13), 0.5)
    parts = [sphere(0.075, (0, 0, 0), gourd, start=90, segments=28), tube([(0.07, 0, -0.01), (0.14, 0, 0.012), (0.22, 0, 0.005)], 0.011, gourd)]
    parts[0].modifiers.new("thick", "SOLIDIFY").thickness = 0.005
    moved(parts, Matrix.Translation((u + 0.05, v - 0.05, SOIL + 0.335)) @ Matrix.Rotation(1.0, 4, "Z"))
    collider(u - 0.5, v - 0.42, u + 0.5, v + 0.42)
    return Vector((u, v, SOIL + 0.29))


def chimney(c):
    """The floor's smoke leaves through a tiled brick stack beyond the kitchen."""
    u, v = CHIMNEY
    z = float(ground(u, v))
    brick = material("chimneybrick", scan="red_brick_03", tile=1.2, mapping="world")
    span(u - 0.32, v - 0.32, z - 0.2, u + 0.32, v + 0.32, z + 2.5, brick, bevel=0.01)
    parts = []
    for turn in range(4):
        side = slope(lambda s, t: ((2 * s - 1) * 0.5 * (1 - t), -0.5 * (1 - t) - 0.02, 0.28 * t), 4, 2, c["tile"], ends=False)
        parts += moved(side, Matrix.Translation((u, v, z + 2.52)) @ Matrix.Rotation(turn * math.pi / 2, 4, "Z"))
    lathe([(0, 0), (0.1, 0), (0.13, 0.08), (0.12, 0.3), (0.09, 0.32), (0, 0.3)], (u, v, z + 2.74), material("onggi1", (0.055, 0.026, 0.014), 0.24, coat=0.45), segments=24)
    return Vector((u, v, z + 3.1))


def cottage(u, v, turn, wide, deep, c, near):
    """A neighbour's house: tiled, plastered, somebody home."""
    z = float(ground(u, v))
    frame = Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    pine, wall, parts = c["pine"], material("villagewall", (0.52, 0.48, 0.40), 0.9), []
    lamplit = material("villagelight", (0.9, 0.7, 0.42), 0.9, glow=(1, 0.60, 0.27), power=2.2)
    tall = 2.45
    parts += [box((deep + 1.2, wide + 1.2, 1.4), (0, 0, -0.55), c["stone"], bevel=0.03), box((deep, wide, tall), (0, 0, 0.15 + tall / 2), wall, bevel=0)]
    bays = max(3, round(wide / 2.1))
    for side in (-1, 1):
        for k in range(bays + 1):
            parts.append(box((0.15, 0.15, tall), (side * deep / 2, (k / bays - 0.5) * (wide - 0.1), 0.15 + tall / 2), pine, bevel=0))
        for level in (0.2, 2.1):
            parts.append(box((0.1, wide, 0.13), (side * (deep / 2 + 0.01), 0, 0.15 + level), pine, bevel=0))
        for k in range(bays):
            y, span_ = ((k + 0.5) / bays - 0.5) * wide, wide / bays * 0.62
            lit_ = rng.random() < 0.66
            parts.append(box((0.03, span_, 1.35), (side * (deep / 2 + 0.012), y, 1.35), lamplit if lit_ else c["dark"], bevel=0))
            for j in range(1, 8):
                parts.append(box((0.02, 0.025, 1.35), (side * (deep / 2 + 0.032), y + (j / 8 - 0.5) * span_, 1.35), pine, bevel=0))
            for j in range(4):
                parts.append(box((0.022, span_, 0.028), (side * (deep / 2 + 0.032), y, 0.85 + 0.33 * j), pine, bevel=0))
    for side in (-1, 1):
        parts.append(box((deep * 0.3, 0.03, 0.7), (0, side * (wide / 2 + 0.012), 1.6), lamplit, bevel=0))
    out, half, low, rise = deep / 2 + 1.0, wide / 2 + 0.95, tall + 0.08, deep * 0.36
    for side in (-1, 1):
        place_ = lambda s, t, side=side: (side * out * (1 - t), (2 * s - 1) * half * side, low + rise * (0.6 * t + 0.4 * t * t) + 0.24 * abs(2 * s - 1) ** 3.2 * (1 - 0.4 * t))
        parts += slope(place_, round(2 * half / 0.32), 9, c["tile"], beats=8 if near else 5, ends=near)
    under = bpy.data.meshes.new("under")
    under.from_pydata([(-out, -half, low + 0.12), (0, -half, low + rise), (out, -half, low + 0.12), (-out, half, low + 0.12), (0, half, low + rise), (out, half, low + 0.12), (-out, 0, low - 0.09), (out, 0, low - 0.09)], [], [(0, 1, 2), (5, 4, 3), (0, 2, 7, 5, 3, 6)])
    parts.append(_link("under", under, Matrix(), wall, None))
    parts += ridge([(0, y, low + rise + 0.05 + 0.16 * abs(y / half) ** 3) for y in np.linspace(-half, half, 15)], c, 1.2, 3 if near else 2, 0.1)
    for side in (-1, 1):
        parts += ridge([(side * out * (1 - t), half * 0.985, low + rise * (0.6 * t + 0.4 * t * t) + 0.24 * (1 - 0.4 * t) + 0.02) for t in np.linspace(0.02, 1, 9)], c, 0.8, 1)
        parts += ridge([(side * out * (1 - t), -half * 0.985, low + rise * (0.6 * t + 0.4 * t * t) + 0.24 * (1 - 0.4 * t) + 0.02) for t in np.linspace(0.02, 1, 9)], c, 0.8, 1)
    moved(parts, frame)
    if not near:
        return
    for side in (-1, 1):
        light("AREA", frame @ Vector((side * (deep / 2 + 0.5), 0, 1.4)), 14, WARM, wide * 0.7, rot=(0, 90 if side < 0 else -90, turn), size_y=1.2)


def trees(c):
    from hanok_house import persimmon

    data = np.load(TREES)
    cuts = np.cumsum(data["counts"])[:-1]
    limbs = list(zip(np.split(data["points"], cuts), np.split(data["radii"], cuts), data["kinds"]))
    sides = lambda r: 14 if r > 0.09 else 8 if r > 0.03 else 5 if r > 0.012 else 4
    for index, (name, scan) in enumerate((("persimmonbark", "bark_brown_02"), ("ginkgobark", "japanese_camphor_bark"), ("maplebark", "bark_willow"))):
        sweep([(points, radii) for points, radii, kind in limbs if kind == index], material(name, scan=scan, bump=1.3), sides, name, 0.7)
    for x, y, z, r in data["fruit"]:
        persimmon(Vector((x, y, z)), r, c)
    u, v = PERSIMMON
    collider(u - 0.24, v - 0.24, u + 0.24, v + 0.24)
    vertices, faces, uvs = [], [], []
    for row in data["rows"]:
        at, way, normal, size, kind = Vector(row[0:3]), Vector(row[3:6]), Vector(row[6:9]), row[9], int(row[10])
        up = normal.cross(way).normalized()
        base = len(vertices)
        for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            vertices.append(at + way * x * size + up * y * size), uvs.append(((kind % 2 + 0.5 + x) / 2, 1 - (kind // 2 + 0.5 - y) / 2))
        faces.append((base, base + 1, base + 2, base + 3))
    cards = mesh_object("leafcards", vertices, faces, uvs, material("leafcards", image="hanokleaves.png", rough=0.9, cutout=True), None)
    cards["proxy"] = True


def madang():
    """Builds everything beyond the porch and returns the places the browser needs."""
    c = stuff()
    land(c), kimchi_bed(c), platform(c), gate(c), trees(c)
    far, side, high = WALL["u"], WALL["v"], WALL["side"]
    yard_wall(c, (far, -side), (far, side), WALL["top"])
    yard_wall(c, (2.4, side), (far - 0.1, side), high)
    yard_wall(c, (far - 0.1, -side), (2.4, -side), high, (far - 0.1 - GATE[0] - 0.92, far - 0.1 - GATE[0] + 0.92))
    for v in (-1, 1):
        yard_wall(c, (2.4, v * (WING + 0.15)), (2.4, v * side), high)
    for k, (u, v) in enumerate(((9.05, 0.0), (9.78, 0.16), (10.5, 0.02), (11.2, -0.32), (11.75, -0.95), (11.25, 0.75), (11.95, 1.3), (12.6, 1.9), (13.2, 2.6), (13.7, 3.4), (13.3, -0.25), (14.1, -0.1), (14.95, 0.1), (15.8, 0.25))):
        flagstone(u, v, 0.27, SOIL + 0.042, c["stone"], 0.09)
    stone_lantern((15.2, 1.45), c), stone_lantern((9.5, -6.1), c)
    water = basin(c)
    smoke = chimney(c)
    for u, v, turn, wide, deep in VILLAGE:
        cottage(u, v, turn, wide, deep, c, u < 36)
    return {"basin": list(water), "chimney": list(smoke)}
