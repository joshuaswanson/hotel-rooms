"""Everything to wash with in the round treehouse over the rope bridge. Each piece stands in a frame of its own:
X to the right of someone facing the wall, Y towards the wall, Z up from the floor."""

from station_props import *

TUB = {"long": 0.84, "wide": 0.40, "level": 0.485}
HEAD = 2.13


def finishes():
    return {
        "copper": material("copperpipe", (0.88, 0.49, 0.33), 0.26, 1),
        "beaten": material("copperbath", scan="beatencopper", metal=1, tile=0.62),
        "brass": material("tapbrass", (0.88, 0.67, 0.34), 0.24, 1),
        "china": material("sanitaryware", (0.86, 0.85, 0.80), 0.10, coat=0.8),
        "teak": material("teak", scan="black_walnut_veneer_01", tile=0.8, mapping="grain", tint=(1.5, 1.25, 1.0)),
        "stone": material("riverstone", scan="granite_tile_03", tile=0.7, bump=0.8, tint=(0.72, 0.72, 0.68)),
        "pebbles": material("pebbles", scan="ganges_river_pebbles", tile=0.9, mapping="world", bump=1.8),
        "terry": material("terry", scan="cottontowel", tile=0.22),
        "waffle": material("waffle", scan="cottonwaffle", tile=0.3),
        "sage": material("sagetowel", scan="ferntowel", tile=0.22),
        "mirror": material("lookingglass", (0.93, 0.94, 0.92), 0.02, 1),
        "amber": material("amberbottle", (0.17, 0.055, 0.012), 0.10, coat=1.0),
        "label": material("bathlabel", (0.76, 0.71, 0.58), 0.8),
        "soap": material("soap", (0.62, 0.70, 0.46), 0.42),
        "wax": material("candlewax", (0.88, 0.80, 0.62), 0.5),
        "paper": material("tissue", (0.90, 0.89, 0.86), 0.95),
        "flame": material("oil_flame", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.16), power=18),
        "rope": material("rope", scan="hessian_230", tile=0.12),
        "iron": material("blackiron", (0.02, 0.02, 0.022), 0.5, 0.7),
        "cane": material("cane", (0.48, 0.34, 0.16), 0.42),
        "bamboo": material("bamboowall", scan="bamboo_wall", tile=1.5, bump=1.2),
        "bristle": material("bristle", (0.80, 0.77, 0.68), 0.9),
    }


def smooth(value, low, high):
    t = min(1, max(0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def loft(rings, mat, name, smooth=60, around=3.72):
    """A skin over closed rings that all have as many points. Its cloth is `around` metres the whole way round."""
    count, vertices, uvs, faces, run = len(rings[0]), [], [], [], 0.0
    widest = max(rings, key=lambda ring: sum((p - q).length for p, q in zip(ring, ring[1:])))
    shares = [0.0]
    for k in range(count):
        shares.append(shares[-1] + (widest[(k + 1) % count] - widest[k]).length)
    for j, ring in enumerate(rings):
        run += sum((p - q).length for p, q in zip(ring, rings[j - 1])) / count if j else 0
        for k in range(count + 1):
            vertices.append(ring[k % count]), uvs.append((around * shares[k] / shares[-1], run))
    for j in range(len(rings) - 1):
        for k in range(count):
            a = j * (count + 1) + k
            faces.append((a, a + 1, a + count + 2, a + count + 1))
    obj = mesh_object(name, vertices, faces, uvs, mat, smooth)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def oval(long, wide, z, count=112, power=2.35, lift=lambda a: 0.0):
    ring = []
    for k in range(count):
        a = k / count * math.tau
        c, s = math.cos(a), math.sin(a)
        ring.append(Vector((long * math.copysign(abs(c) ** (2 / power), c), wide * math.copysign(abs(s) ** (2 / power), s), z + lift(a))))
    return ring


def cloth(shape, columns, rows, size, mat, thick, name):
    vertices = [shape(i / columns, j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    uvs = [(size[0] * i / columns, size[1] * j / rows) for j in range(rows + 1) for i in range(columns + 1)]
    faces = [(j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i) for j in range(rows) for i in range(columns)]
    obj = mesh_object(name, vertices, faces, uvs, mat)
    solid = obj.modifiers.new("solidify", "SOLIDIFY")
    solid.thickness, solid.offset = thick, 0
    return obj


def hung(at, wide, front, back, mat, seed=0):
    """A towel over a rail that runs along X at `at`."""
    x, y, z = at
    total, bar = front + back, 0.019

    def shape(s, t):
        run = t * total
        waves = 0.010 * math.sin(s * 11 + seed) + 0.006 * math.sin(s * 23 + 2 * seed)
        if run < front:
            down = front - run
            return Vector((x + (s - 0.5) * wide * (1 - 0.05 * min(down, 0.4)), y - bar - waves * min(1, down * 4) - 0.012 * min(1, down * 3), z - down))
        down = run - front
        return Vector((x + (s - 0.5) * wide, y + bar + 0.5 * waves * min(1, down * 4), z - down))

    return cloth(shape, 26, 60, (wide, total), mat, 0.009, "hungtowel")


def folded(at, size, mat, count, rng):
    for k in range(count):
        box((size[0] * rng.uniform(0.97, 1.0), size[1], 0.040), Vector(at) + Vector((0, 0, 0.021 + 0.0405 * k)), mat, rot=(0, 0, rng.uniform(-2, 2)), bevel=0.017, segments=4)


def rolled(at, long, radius, mat, rot):
    """A rolled towel, its end showing the turns."""
    points = []
    for k in range(74):
        a = k / 73 * 3.6 * math.tau
        points.append((radius * (0.16 + 0.80 * k / 73) * math.cos(a), radius * (0.16 + 0.80 * k / 73) * math.sin(a)))
    vertices, uvs = [], []
    for j, y in enumerate((-long / 2, long / 2)):
        run = 0.0
        for k, (px, pz) in enumerate(points):
            run += math.dist(points[k - 1], points[k]) if k else 0
            vertices.append((px, y, pz)), uvs.append((run, y))
    n = len(points)
    roll = mesh_object("rolledtowel", vertices, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], uvs, mat)
    thick = roll.modifiers.new("solidify", "SOLIDIFY")
    thick.thickness, thick.offset = radius * 0.19, 0
    roll.matrix_world = place(at, rot)


def valve(at, out, mat, cap):
    """A cross-handled tap that sticks `out` of whatever it is on."""
    frame = Matrix.Translation(at) @ Vector(out).to_track_quat("Z", "Y").to_matrix().to_4x4()
    pieces = [cylinder(0.011, 0.045, (0, 0, 0.022), mat, segments=20), cylinder(0.017, 0.012, (0, 0, 0.050), mat, segments=24), sphere(0.0095, (0, 0, 0.058), cap, segments=16)]
    for turn in (45, 135):
        pieces.append(cylinder(0.0052, 0.074, (0, 0, 0.050), mat, rot=(90, 0, turn), segments=12, bevel=0.002))
    for turn in (45, 135, 225, 315):
        a = math.radians(turn)
        pieces.append(sphere(0.0085, (0.037 * math.cos(a), 0.037 * math.sin(a), 0.050), mat, segments=14))
    for piece in pieces:
        piece.matrix_world = frame @ piece.matrix_world


def candle(at, radius, tall, c):
    x, y, z = at
    lathe([(0, 0), (radius, 0), (radius, tall), (radius * 0.86, tall + 0.002), (radius * 0.4, tall - 0.006), (0, tall - 0.008)], at, c["wax"], segments=28, smooth=50)
    cylinder(0.0012, 0.016, (x, y, z + tall), c["iron"], segments=8, bevel=0)
    lathe([(0, 0), (0.0045, 0.006), (0.0052, 0.012), (0.003, 0.024), (0, 0.036)], (x, y, z + tall + 0.005), c["flame"], segments=14, smooth=80)
    light("POINT", (x, y, z + tall + 0.03), 2.6, (1, 0.58, 0.28), 0.02)


def bottle(at, radius, tall, c, pump=False):
    x, y, z = at
    lathe([(0, 0), (radius * 0.94, 0), (radius, 0.004), (radius, tall * 0.72), (radius * 0.8, tall * 0.82), (radius * 0.36, tall * 0.88), (radius * 0.36, tall)], at, c["amber"], segments=36, smooth=50)
    lathe([(radius * 1.004, tall * 0.18), (radius * 1.012, tall * 0.19), (radius * 1.012, tall * 0.58), (radius * 1.004, tall * 0.59)], at, c["label"], segments=36)
    cylinder(radius * 0.42, 0.020, (x, y, z + tall + 0.006), c["brass"] if pump else c["cane"], segments=24)
    if pump:
        cylinder(0.0035, 0.035, (x, y, z + tall + 0.030), c["brass"], segments=12, bevel=0)
        tube([(x, y, z + tall + 0.046), (x, y - 0.020, z + tall + 0.048), (x, y - 0.042, z + tall + 0.040)], 0.0042, c["brass"], resolution=3)


def tub(c, rng):
    """A copper slipper bath with a rolled rim, beaten by hand."""
    long, wide = TUB["long"], TUB["wide"]
    lift = lambda a: 0.15 * abs(math.cos(a)) ** 3.2
    grow = lambda t: 0.70 + 0.30 * t ** 0.62
    rings = [oval(long * 0.71, wide * 0.71, 0.0), oval(long * 0.71, wide * 0.71, 0.012), oval(long * 0.675, wide * 0.675, 0.03), oval(long * 0.665, wide * 0.665, 0.055)]
    for k in range(19):
        t = k / 18
        rings.append(oval(long * grow(t), wide * grow(t), 0.065 + 0.535 * t, lift=lambda a, t=t: lift(a) * t ** 1.5))
    for k in range(1, 9):
        a = k / 8 * 1.25 * math.pi
        rings.append(oval(long + 0.017 * math.sin(a), wide + 0.017 * math.sin(a), 0.60 + 0.017 - 0.017 * math.cos(a), lift=lift))
    for k in range(19):
        t = 1 - k / 18
        rings.append(oval(long * grow(t) - 0.016, wide * grow(t) - 0.016, 0.085 + 0.515 * t, lift=lambda a, t=t: lift(a) * t ** 1.5))
    for s in (0.62, 0.45, 0.2, 0.02):
        rings.append(oval(long * s, wide * s, 0.08))
    for j, ring in enumerate(rings):
        if 4 <= j <= 22:
            for p in ring:
                p += Vector((p.x, p.y, 0)).normalized() * 0.0035 * noise.noise(p * 19)
    loft(rings, c["beaten"], "copperbath")
    t = (TUB["level"] - 0.085) / 0.515
    TUB["surface"] = [long * grow(t) - 0.018, wide * grow(t) - 0.018]

    back = 0.53
    for x in (-0.075, 0.075):
        pipe([(x, back, 0.0), (x, back, 0.86)], 0.011, c["brass"])
        lathe([(0.032, 0), (0.030, 0.006), (0.013, 0.012)], (x, back, 0.0), c["brass"], segments=28)
        valve((x, back, 0.86), (0, 0, 1), c["brass"], c["china"])
    cylinder(0.017, 0.21, (0, back, 0.80), c["brass"], rot=(0, 90, 0), segments=24)
    pipe([(0, back, 0.80), (0, back, 1.02), (0, back - 0.24, 1.02), (0, back - 0.24, 0.93)], 0.013, c["brass"], bend=0.09)
    cylinder(0.017, 0.022, (0, back - 0.24, 0.925), c["brass"], segments=24)

    top = 0.636
    span(-0.38, -0.47, top, -0.20, 0.47, top + 0.022, c["teak"], bevel=0.006)
    for y in (-0.33, 0.33):
        span(-0.385, y - 0.012, top - 0.014, -0.195, y + 0.012, top, c["teak"], bevel=0.003)
    candle((-0.30, -0.24, top + 0.022), 0.030, 0.085, c), candle((-0.255, -0.165, top + 0.022), 0.022, 0.05, c)
    folded((-0.29, 0.25, top + 0.022), (0.14, 0.17), c["sage"], 1, rng)
    lathe([(0, 0), (0.05, 0), (0.056, 0.012), (0.052, 0.013), (0.046, 0.005), (0, 0.004)], (-0.29, 0.02, top + 0.022), c["china"], segments=36)
    box((0.075, 0.048, 0.026), (-0.29, 0.02, top + 0.041), c["soap"], rot=(0, 0, 24), bevel=0.011, segments=4)

    box((0.86, 0.50, 0.016), (0.02, -0.74, 0.009), c["waffle"], bevel=0.006, segments=3)


def shower(c, rng):
    """A rain head on a bent copper pipe, over river stones and a round duckboard."""
    r = 0.56
    lathe([(0, 0.004), (r - 0.03, 0.004)], (0, 0, 0), c["pebbles"], segments=64)
    lathe([(r - 0.03, 0.0), (r - 0.03, 0.03), (r - 0.022, 0.037), (r, 0.037), (r + 0.008, 0.03), (r + 0.008, 0.0)], (0, 0, 0), c["copper"], segments=96, smooth=50)
    for k in range(230):
        a, d = rng.uniform(0, math.tau), rng.uniform(0.0, 1.0) ** 0.5 * (r - 0.075)
        s = rng.uniform(0.013, 0.032)
        sphere(s, (d * math.cos(a), d * math.sin(a), 0.004 + s * 0.22), c["stone"], rot=(rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(0, 180)), scale=(1.0, rng.uniform(0.62, 0.9), 0.48), segments=12, name="cobble")
    for k in range(9):
        x = -0.36 + 0.09 * k
        half = math.sqrt(0.42**2 - x * x) if abs(x) < 0.42 else 0
        span(x - 0.035, -half, 0.045, x + 0.035, half, 0.065, c["teak"], bevel=0.005)
    for y in (-0.2, 0.2):
        half = math.sqrt(0.42**2 - y * y) - 0.03
        span(-half, y - 0.022, 0.02, half, y + 0.022, 0.045, c["teak"], bevel=0.004)

    back = 0.56
    pipe([(0, back, 0.03), (0, back, 2.33), (0, 0, 2.33), (0, 0, HEAD + 0.03)], 0.014, c["copper"], bend=0.14)
    for z in (0.45, 1.75):
        cylinder(0.008, 0.10, (0, back + 0.05, z), c["brass"], rot=(90, 0, 0), segments=14)
        torus(0.017, 0.005, (0, back, z), c["brass"], segments=24, sides=8)
    lathe([(0, 0.052), (0.020, 0.05), (0.026, 0.03), (0.07, 0.022), (0.148, 0.012), (0.155, 0.004), (0.150, 0.0), (0, 0.0)], (0, 0, HEAD), c["copper"], segments=72, smooth=45)
    for ring, count in ((0.03, 6), (0.06, 12), (0.09, 18), (0.12, 26)):
        for k in range(count):
            a = k / count * math.tau
            cylinder(0.0028, 0.004, (ring * math.cos(a), ring * math.sin(a), HEAD - 0.001), c["iron"], segments=8, bevel=0)
    cylinder(0.024, 0.27, (0, back - 0.004, 1.12), c["brass"], rot=(0, 90, 0), segments=28)
    for x in (-0.105, 0.105):
        valve((x, back - 0.022, 1.12), (0, -1, 0), c["brass"], c["china"])
    span(0.24, back - 0.10, 1.20, 0.62, back + 0.04, 1.225, c["teak"], bevel=0.005)
    bottle((0.32, back - 0.04, 1.225), 0.030, 0.15, c, True), bottle((0.41, back - 0.035, 1.225), 0.030, 0.15, c, True)
    lathe([(0, 0), (0.045, 0), (0.05, 0.010), (0.046, 0.011), (0, 0.004)], (0.53, back - 0.04, 1.225), c["china"], segments=32)
    box((0.066, 0.044, 0.022), (0.53, back - 0.04, 1.247), c["soap"], rot=(0, 0, -14), bevel=0.010, segments=4)


GLASS = {"at": (0, 0.31, 1.64), "radius": 0.335}


def vanity(c, rng):
    """A slab of teak with its living edge, a basin cut from a river boulder and a round mirror."""
    top, half = 0.80, 0.82
    edge = [(half - 1.64 * k / 40, -0.25 - 0.035 * noise.noise(Vector((k * 0.21, 3, 1))) - 0.018 * noise.noise(Vector((k * 0.7, 9, 1)))) for k in range(41)]
    plate([(-half, 0.27), (half, 0.27)] + edge, 0.062, Matrix.Translation((0, 0, top - 0.031)), c["teak"], bevel=0.008)
    profile = [(0, 0), (0.12, 0.0), (0.165, 0.022), (0.202, 0.075), (0.212, 0.128), (0.204, 0.140), (0.188, 0.134), (0.172, 0.085), (0.13, 0.045), (0.03, 0.034), (0, 0.034)]
    basin = lathe(profile, (0, -0.02, top), c["stone"], segments=72, smooth=70)
    for v in basin.data.vertices:
        v.co += Vector((v.co.x, v.co.y, 0)) * 0.10 * noise.noise(Vector((v.co.x * 5, v.co.y * 5, 4)))
    cylinder(0.020, 0.005, (0, -0.02, top + 0.037), c["brass"], segments=28)
    spout = top + 0.31
    pipe([(0, 0.36, spout), (0, 0.055, spout), (0, 0.055, spout - 0.075)], 0.0125, c["brass"], bend=0.05)
    for x in (-0.105, 0.105):
        cylinder(0.015, 0.10, (x, 0.32, spout), c["brass"], rot=(90, 0, 0), segments=20)
        valve((x, 0.275, spout), (0, -1, 0), c["brass"], c["china"])
    cylinder(0.016, 0.25, (0, 0.335, spout), c["brass"], rot=(0, 90, 0), segments=20)

    glass_at, r = Vector(GLASS["at"]), GLASS["radius"]
    face = lathe([(0, 0), (r, 0)], glass_at, c["mirror"], rot=(90, 0, 0), segments=72)
    face["probe"] = True
    cylinder(r + 0.02, 0.02, glass_at + Vector((0, 0.014, 0)), c["teak"], rot=(90, 0, 0), segments=72)
    torus(r + 0.014, 0.024, glass_at, c["teak"], rot=(90, 0, 0), segments=80, sides=14)
    chop(torus(r + 0.040, 0.012, glass_at + Vector((0, 0.005, 0)), c["rope"], rot=(90, 0, 0), segments=80, sides=8), glass_at, (0, 1, 0), 5)
    tube([(-0.16, 0.31, 1.98), (0, 0.33, 2.18), (0.16, 0.31, 1.98)], 0.007, c["rope"], resolution=2, smooth_path=False)
    sphere(0.016, (0, 0.33, 2.185), c["brass"], segments=16)

    lathe([(0, 0), (0.034, 0), (0.037, 0.09), (0.034, 0.09), (0.031, 0.006), (0, 0.006)], (0.36, 0.09, top), c["china"], segments=36)
    for k, (lean, colour) in enumerate(((0.020, "bamboo"), (-0.018, "teak"))):
        foot, tip = Vector((0.36 - lean * 0.9, 0.09, top + 0.01)), Vector((0.36 + lean * 1.9, 0.09 + 0.012 * k, top + 0.185))
        tube([foot, foot.lerp(tip, 0.5), tip], 0.0040, c["cane"], resolution=3)
        way = (tip - foot).normalized()
        for j in range(6):
            cylinder(0.0052, 0.011, tip - way * (0.004 + 0.0045 * j) + Vector((0, -0.008, 0)), c["bristle"], rot=(90, 0, 0), segments=8, bevel=0)
    bottle((0.50, 0.10, top), 0.032, 0.16, c, True), bottle((0.60, 0.07, top), 0.026, 0.12, c), bottle((0.56, -0.02, top), 0.020, 0.08, c)
    lathe([(0, 0), (0.052, 0), (0.058, 0.012), (0.054, 0.013), (0, 0.005)], (0.32, -0.10, top), c["china"], segments=36)
    box((0.078, 0.05, 0.026), (0.32, -0.10, top + 0.020), c["soap"], rot=(0, 0, 12), bevel=0.011, segments=4)
    folded((-0.62, -0.02, top), (0.22, 0.30), c["terry"], 2, rng)
    candle((-0.36, 0.13, top), 0.028, 0.10, c)
    rail = 0.56
    tube([(-0.62, -0.20, rail), (0.62, -0.20, rail)], 0.013, c["cane"], resolution=4, smooth_path=False)
    hung((-0.12, -0.20, rail), 0.40, 0.33, 0.28, c["sage"], 2)


def egg(half, back, front, z, count=72):
    """A seat's outline, blunt towards the wall."""
    ring = []
    for k in range(count):
        a = k / count * math.tau
        ring.append(Vector((half * math.cos(a) * (1 - 0.10 * max(0, -math.sin(a))), (back if math.sin(a) > 0 else front) * math.sin(a), z)))
    return ring


def toilet(c, wall):
    """An old high-level closet: a china bowl, a teak seat, and a cistern under the thatch with a chain to pull. Returns what the chain is made of."""
    rings = [egg(0.125, 0.19, 0.17, 0.0), egg(0.125, 0.19, 0.17, 0.02), egg(0.108, 0.175, 0.145, 0.05), egg(0.098, 0.165, 0.13, 0.13), egg(0.112, 0.17, 0.155, 0.21), egg(0.155, 0.19, 0.225, 0.30), egg(0.182, 0.20, 0.265, 0.36), egg(0.186, 0.205, 0.27, 0.385), egg(0.180, 0.20, 0.264, 0.395), egg(0.05, 0.05, 0.05, 0.395)]
    loft(rings, c["china"], "closet", 70)
    pipe([(0, 0.15, 0.32), (0, wall - 0.05, 0.32), (0, wall - 0.05, 2.32)], 0.021, c["copper"], bend=0.07)
    cylinder(0.034, 0.05, (0, 0.215, 0.32), c["china"], rot=(90, 0, 0), segments=32)
    for grow, z, thick in ((0.012, 0.407, 0.020), (0.016, 0.428, 0.018)):
        plate([(p.x, p.y) for p in egg(0.186 + grow, 0.195 + grow, 0.27 + grow, 0)], thick, Matrix.Translation((0, 0, z)), c["teak"], bevel=0.007)
    for x in (-0.07, 0.07):
        cylinder(0.010, 0.05, (x, 0.198, 0.425), c["brass"], rot=(0, 90, 0), segments=18)
    low, high, deep = 2.26, 2.56, 0.20
    span(-0.25, wall - deep - 0.02, low, 0.25, wall - 0.02, high, c["teak"], bevel=0.008)
    span(-0.27, wall - deep - 0.04, high, 0.27, wall - 0.01, high + 0.024, c["teak"], bevel=0.007)
    for x in (-0.19, 0.19):
        pipe([(x, wall, low - 0.16), (x, wall - 0.02, low - 0.012), (x, wall - deep, low - 0.012)], 0.009, c["iron"], bend=0.05)
    for z in (low + 0.02, high - 0.02):
        for x in (-0.235, 0.235):
            sphere(0.007, (x, wall - deep - 0.021, z), c["brass"], segments=10)
    arm = 0.33
    tube([(0.05, wall - 0.12, high + 0.05), (arm, wall - 0.15, high + 0.035)], 0.007, c["iron"], resolution=3, smooth_path=False)
    cylinder(0.008, 0.04, (0.05, wall - 0.12, high + 0.035), c["iron"], segments=12)
    links, y, z = [], wall - 0.15, high + 0.03
    while z > 1.44:
        links.append(torus(0.0075, 0.0017, (arm, y, z), c["brass"], rot=(90, 0, 90 * (len(links) % 2)), segments=12, sides=5))
        z -= 0.0115
    grip = lathe([(0, 0), (0.012, 0.004), (0.018, 0.025), (0.013, 0.07), (0.016, 0.092), (0.007, 0.108), (0, 0.11)], (arm, y, z - 0.10), c["china"], segments=28, smooth=70)
    return [*links, grip], Vector((arm, y, z - 0.05))


def paper(at, c, rot=(0, 90, 0)):
    lathe([(0.021, -0.05), (0.054, -0.05), (0.056, -0.047), (0.056, 0.047), (0.054, 0.05), (0.021, 0.05), (0.021, -0.05)], at, c["paper"], rot=rot, segments=40, smooth=40)


def screen(long, tall, c, log):
    """A bamboo screen standing along X."""
    for x in (-long / 2, long / 2):
        log((x, 0, 0), (x, 0, tall + 0.08), 0.036, seed=int(x * 9) + 4, bend=0.004)
    for z in (0.12, tall):
        log((-long / 2, 0, z), (long / 2, 0, z), 0.026, seed=6, bend=0.004)
    span(-long / 2 + 0.03, -0.010, 0.14, long / 2 - 0.03, 0.010, tall - 0.02, c["bamboo"], bevel=0)
    for y in (-0.024, 0.024):
        for z in (0.55, 1.10):
            tube([(-long / 2, y, z), (0, y, z + 0.004), (long / 2, y, z)], 0.013, c["cane"], resolution=3)


def pegs(c, rng):
    """Two bathrobes on a rail of pegs."""
    span(-0.52, -0.012, 1.74, 0.52, 0.012, 1.83, c["teak"], bevel=0.006)
    for x in (-0.28, 0.28):
        cylinder(0.011, 0.10, (x, -0.055, 1.79), c["cane"], rot=(80, 0, 0), segments=16)
    for x, seed in ((-0.28, 1.0), (0.28, 4.0)):
        def robe(s, t):
            a = (s - 0.5) * 2
            wide = 0.085 + 0.125 * smooth(t, 0.02, 0.16) + 0.02 * t
            drop = 1.18 * t + 0.10 * abs(a) * min(1, t * 6) * (1 - t * 0.7)
            deep = 0.050 * math.cos(a * 1.35) * min(1, t * 6 + 0.35) + 0.018 * math.sin(a * 9 + seed + t * 1.5) * min(1, t * 2.5) + 0.012 * math.sin(a * 17 + seed) * (1 - smooth(t, 0.0, 0.2))
            return Vector((x + a * wide, -0.062 - deep, 1.80 - drop))

        cloth(robe, 64, 60, (0.8, 1.2), c["waffle"], 0.008, "robe")
        for side in (-1, 1):
            lapel = [Vector((x + side * across, -0.066 - out, z)) for across, out, z in ((0.045, 0.035, 1.79), (0.085, 0.055, 1.70), (0.088, 0.070, 1.58), (0.062, 0.074, 1.42), (0.022, 0.076, 1.25), (0.004, 0.078, 1.12))]
            flat = tube(lapel, 0.026, c["terry"], resolution=6, name="lapel")
            flat.matrix_world = Matrix.Translation((0, -0.118, 0)) @ Matrix.Scale(0.35, 4, (0, 1, 0)) @ Matrix.Translation((0, 0.118, 0)) @ flat.matrix_world
            shoulder = Vector((x + side * 0.185, -0.085, 1.66))
            tube([shoulder, shoulder + Vector((side * 0.045, -0.018, -0.18)), shoulder + Vector((side * 0.050, -0.030, -0.42)), shoulder + Vector((side * 0.045, -0.032, -0.56))], 0.050, c["waffle"], resolution=8, name="sleeve")
        waist = [Vector((x + 0.222 * math.sin(a), -0.066 - 0.068 * math.cos(a), 1.12 + 0.006 * math.sin(a * 5))) for a in (-1.5, -1.0, -0.5, 0, 0.5, 1.0, 1.5)]
        tube(waist, 0.012, c["sage"], resolution=4)
        for side in (-1, 1):
            tube([waist[3], waist[3] + Vector((side * 0.02, -0.018, -0.03)), waist[3] + Vector((side * 0.035, -0.012, -0.22)), waist[3] + Vector((side * 0.03, -0.014, -0.36))], 0.010, c["sage"], resolution=4)
