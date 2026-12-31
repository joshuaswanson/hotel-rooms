"""A bed made of peeled logs, a stove, a kettle, and the forest brought indoors."""

from cablecar_house import *
from chalet_house import sawn
from trimmings import moved, sheepskin, sheet

WARM = (1.0, 0.66, 0.36)
BED = {"u": (0.16, 2.24), "v": (2.04, 3.88), "top": 0.60}


def log(start, end, radius, c, seed=0, taper=0.9):
    """Peeled and waxed, a little crooked, thinner towards one end."""
    a, b = Vector(start), Vector(end)
    way = (b - a).normalized()
    side = way.orthogonal().normalized()
    other = way.cross(side)
    rows, ring, points, faces, uvs = 26, 20, [], [], []
    for j in range(rows + 1):
        t = j / rows
        end_round = min(1, math.sqrt(max(1 - ((abs(t - 0.5) - 0.5 + 0.02) / 0.02) ** 2, 0.02)) if abs(t - 0.5) > 0.48 else 1)
        bow = 0.012 * math.sin(t * 5 + seed)
        for k in range(ring + 1):
            turn = math.tau * k / ring
            lump = 1 + 0.045 * noise.noise(Vector((math.cos(turn) * 1.4, math.sin(turn) * 1.4, t * 5 + seed * 7)))
            r = radius * (1 + (taper - 1) * t) * lump * end_round
            points.append(a.lerp(b, t) + side * (math.cos(turn) * r + bow) + other * math.sin(turn) * r)
    for j in range(rows):
        for k in range(ring):
            i = j * (ring + 1) + k
            faces.append((i, i + 1, i + ring + 2, i + ring + 1))
            uvs += [(k / ring * 0.4, j / rows), ((k + 1) / ring * 0.4, j / rows), ((k + 1) / ring * 0.4, (j + 1) / rows), (k / ring * 0.4, (j + 1) / rows)]
    faces += [tuple(range(ring - 1, -1, -1)), tuple(rows * (ring + 1) + k for k in range(ring))]
    uvs += [(0, 0)] * (2 * ring)
    long = (b - a).length
    return mesh_object("log", points, faces, [(x, y * long) for x, y in uvs], c["pale"], 180)


def bed(c):
    (u0, u1), (v0, v1), top = BED["u"], BED["v"], BED["top"]
    middle = (v0 + v1) / 2
    for v in (v0 - 0.03, v1 + 0.03):
        log((u0 + 0.08, v, 0), (u0 + 0.08, v, 1.30), 0.066, c, v), log((u1 - 0.02, v, 0), (u1 - 0.02, v, 0.80), 0.062, c, v + 3)
        log((u0 + 0.08, v, 0.33), (u1 - 0.02, v, 0.33), 0.055, c, v + 5)
        collider(u0, v - 0.05, u1 + 0.03, v + 0.05)
    log((u1 - 0.02, v0, 0.33), (u1 - 0.02, v1, 0.33), 0.052, c, 2), log((u1 - 0.02, v0, 0.68), (u1 - 0.02, v1, 0.68), 0.046, c, 4)
    for k in range(5):
        v = v0 + 0.18 + k * (v1 - v0 - 0.36) / 4
        log((u1 - 0.02, v, 0.36), (u1 - 0.02, v, 0.67), 0.024, c, k)
    crown = [(x, 0.30 + 0.09 * math.cos(x * 1.5) + 0.018 * math.sin(x * 9) + 0.012 * math.sin(x * 23)) for x in np.linspace(0.90, -0.90, 44)]
    slabwood = plate([(-0.90, -0.42), (0.90, -0.42), *crown], 0.055, Matrix(((0, 0, 1, u0 + 0.075), (1, 0, 0, middle), (0, 1, 0, 0.92), (0, 0, 0, 1))), material("headboardslab", scan="redcedar", tile=1.5), bevel=0.012)
    slabwood["mapping"] = "grain"
    span(u0 + 0.08, v0, 0.24, u1 - 0.06, v1, 0.36, c["dark"], bevel=0)
    long, wide = u1 - u0 - 0.20, v1 - v0 - 0.05
    mattress = cushion((long, wide, 0.26), ((u0 + u1) / 2 + 0.03, middle, top - 0.12), c["linen"], puff=0.12, wrinkle=0.005, resolution=30, seed=5)
    pile = [mattress, slabwood]

    def propped(size, x, y, mat, lean, turn, seed):
        soft = pillow(size, (u0 + x, middle + y, top + 0.27), c[mat], rot=(0, lean, turn), seed=seed)
        lean_back(soft, pile)
        pile.append(soft)

    for size, x, y, mat, lean, turn, seed in (
        ((0.52, 0.76, 0.22), 0.36, -0.44, "linen", 40, -3, 59), ((0.52, 0.76, 0.22), 0.36, 0.44, "linen", 40, 3, 61),
        ((0.50, 0.74, 0.20), 0.58, -0.43, "linen", 46, 4, 62), ((0.50, 0.74, 0.20), 0.58, 0.43, "linen", 46, -4, 64),
    ):
        propped(size, x, y, mat, lean, turn, seed)

    def feather(s, t):
        """A plump duvet: `s` across the bed, `t` from the foot of it to the pillows and back."""
        y, x = (0.5 - s) * (wide + 0.34), t * 1.42
        inner = min(max((abs(y) - wide / 2 + 0.02) / 0.17, 0), 1)
        plump = (math.sin(math.pi * min(max(s, 0), 1)) ** 0.35) * (math.sin(math.pi * min(max(t, 0), 1)) ** 0.32)
        soft = 0.032 * noise.noise(Vector((x * 2.3, y * 2.3, 1))) + 0.014 * noise.noise(Vector((x * 6, y * 6, 4)))
        return Vector((u1 - 0.12 - 1.42 + x + 0.02 * math.sin(y * 2.6), middle + y + 0.02 * math.sin(x * 3), top + 0.03 + 0.14 * plump + soft * plump - 0.22 * inner**1.5))
    duvet = sheet(feather, 90, 80, (2.1, 1.45), c["linen"], 0.02, "duvet")
    turned = lambda s, t: feather(s, 0.02 + 0.17 * t) + Vector((0, 0, 0.012 + 0.024 * math.sin(math.pi * t) ** 0.5))
    pile += [duvet, sheet(turned, 90, 14, (2.0, 0.28), c["linen"], 0.008, "turndown")]
    propped((0.44, 0.46, 0.16), 0.80, -0.25, "plaid", 50, 8, 66), propped((0.40, 0.42, 0.15), 0.82, 0.24, "rust", 50, -11, 67)
    camp = lambda s, t: feather(s, 0.44 + 0.53 * t) + Vector((0, 0, 0.018 + 0.004 * math.sin(s * 40 + t * 5)))
    sheet(camp, 100, 60, (2.1, 0.95), c["camp"], 0.012, "campblanket")
    collider(u0, v0, u1, v1)
    for v, seed in ((v0 - 0.40, 1), (v1 + 0.40, 2)):
        nightstand((0.46, v), c, seed)


def stump(at, radius, height, c, seed=0):
    """A sawn round with its bark on."""
    points, faces, uvs, ring, rows = [], [], [], 64, 8
    rim = lambda a: radius * (1 + 0.05 * math.sin(3 * a + seed) + 0.03 * math.sin(7 * a + 2 * seed) + 0.012 * math.sin(23 * a))
    for j in range(rows + 1):
        for k in range(ring + 1):
            a = math.tau * k / ring
            r = rim(a) * (1 + 0.05 * (1 - j / rows) ** 3)
            points.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a), height * j / rows))
    for j in range(rows):
        for k in range(ring):
            i = j * (ring + 1) + k
            faces.append((i, i + 1, i + ring + 2, i + ring + 1))
            uvs += [(x / ring * 2.0, y * height / rows / 0.55) for x, y in ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))]
    mesh_object("bark", points, faces, uvs, c["bark"], 180)
    plate([(rim(a) * 0.985 * math.cos(a), rim(a) * 0.985 * math.sin(a)) for a in np.linspace(0, math.tau, 64, endpoint=False)], 0.02, Matrix.Translation((*at, height - 0.002)), c["pale"], bevel=0.005)
    sawn((*at, height + 0.0085), radius * 0.955, material("sawnlog", image="sawnlog", rough=0.6))
    collider(at[0] - radius, at[1] - radius, at[0] + radius, at[1] + radius)


def nightstand(at, c, seed):
    stump(at, 0.235, 0.56, c, seed)
    u, v = at[0] - 0.03, at[1]
    lathe([(0, 0), (0.075, 0), (0.078, 0.012), (0.03, 0.03), (0.022, 0.06), (0.034, 0.11), (0.020, 0.17), (0.012, 0.20), (0.012, 0.26), (0, 0.26)], (u, v, 0.57), c["dark"], segments=36)
    lathe([(0.125, 0), (0.082, 0.17), (0.080, 0.17), (0.123, 0)], (u, v, 0.79), c["shade"], segments=48)
    for r, z in ((0.125, 0.79), (0.082, 0.96)):
        torus(r, 0.004, (u, v, z), c["dark"], segments=48, sides=8)
    light("POINT", (u, v, 0.87), 7, WARM, 0.05)
    if seed == 1:
        book((at[0] + 0.12, v + 0.03, 0.57), 22, c)
    else:
        mug((at[0] + 0.13, v - 0.04, 0.57), c["enamel"], c, 40)


def book(at, turn, c):
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    moved([box((0.125, 0.18, 0.022), (0, 0, 0.014), c["paper"], bevel=0.001), box((0.135, 0.19, 0.003), (0, 0, 0.0265), c["moss"], bevel=0.001), box((0.135, 0.19, 0.003), (0, 0, 0.0015), c["moss"], bevel=0.001), picture((0, 0, 0.0285), 0.132, 0.19, (0, 0, 1), material("treebook", image="treebook", rough=0.6), up=(0, 1, 0))], lay)


def mug(at, mat, c, turn=0):
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    moved([lathe([(0, 0), (0.040, 0), (0.042, 0.004), (0.042, 0.078), (0.0435, 0.080), (0.0395, 0.079), (0.039, 0.006), (0, 0.006)], (0, 0, 0), mat, segments=40), torus(0.042, 0.0016, (0, 0, 0.0795), c["iron"], segments=40, sides=8), tube([(0.041, 0, 0.066), (0.072, 0, 0.064), (0.074, 0, 0.024), (0.041, 0, 0.018)], 0.0045, mat, resolution=3)], lay)


def framed(frame, x, z, wide, tall, name, c, mat="dark"):
    lay = standing(frame, x, 0.030, z)
    plate(rounded(wide + 0.07, tall + 0.07, 0.006), 0.028, lay, c[mat], holes=(rounded(wide - 0.006, tall - 0.006, 0.002),), bevel=0.005)
    a, out = frame(x, 0.022, z), frame(0, 1, 0) - frame(0, 0, 0)
    picture(a, wide, tall, out, material(name, image=name, rough=0.55))


def pictures(c):
    framed(BEHIND, 2.96, 1.80, 1.05, 0.84, "valleymap", c)
    framed(BEHIND, 2.09, 1.80, 0.42, 0.56, "fernprint", c)
    framed(BEHIND, 3.83, 1.80, 0.42, 0.56, "mushroomprint", c)
    framed(RIGHT, 1.08, 1.58, 0.70, 1.00, "skyposter", c, "steel")


def wardrobe(c):
    a, b, deep, tall = 0.74, 1.44, 0.66, 1.96
    span(BACK + 0.016, a, 0.06, deep, b, tall, c["dark"], bevel=0.004)
    span(BACK + 0.016, a - 0.02, tall, deep + 0.03, b + 0.02, tall + 0.03, c["dark"], bevel=0.006)
    for k in (0, 1):
        v0, v1 = a + 0.012 + k * (b - a) / 2, a - 0.012 + (k + 1) * (b - a) / 2
        for j in range(4):
            w = (v1 - v0 - 0.10) / 4
            span(deep, v0 + 0.05 + j * w + 0.0008, 0.14, deep + 0.010, v0 + 0.05 + (j + 1) * w - 0.0008, tall - 0.09, c["cedar"], bevel=0.004)
        for z0, z1 in ((0.08, 0.15), (tall - 0.10, tall - 0.03), (1.02, 1.09)):
            span(deep, v0 + 0.052, z0, deep + 0.020, v1 - 0.052, z1, c["dark"], bevel=0.005)
        for p, q in ((v0, v0 + 0.052), (v1 - 0.052, v1)):
            span(deep, p, 0.08, deep + 0.022, q, tall - 0.03, c["dark"], bevel=0.005)
        v = v1 - 0.026 if k == 0 else v0 + 0.026
        tube([(deep + 0.02, v, 0.93), (deep + 0.05, v, 0.95), (deep + 0.05, v, 1.13), (deep + 0.02, v, 1.15)], 0.006, c["brass"], resolution=4)
    collider(BACK, a - 0.02, deep + 0.03, b + 0.02)
    scanned("vintage_suitcase", (0.42, 1.09 - 0.344, tall + 0.03), (0, 0, 90), 0.75, only=["case_01"])


def bench(c):
    """Along the window at the foot of the bed."""
    v0, v1, u = 1.06, 4.52, 3.86
    span(u, v0, 0.0, FRONT - 0.016, v1, 0.36, c["dark"], bevel=0.004)
    count, seats = 5, []
    for k in range(count):
        a, b = v0 + (v1 - v0) * k / count, v0 + (v1 - v0) * (k + 1) / count
        span(u - 0.016, a + 0.015, 0.05, u, b - 0.015, 0.33, c["cedar"], bevel=0.006)
        sphere(0.014, (u - 0.030, (a + b) / 2, 0.255), c["brass"], segments=20)
        seats.append(cushion((0.54, (b - a) - 0.008, 0.12), (4.115, (a + b) / 2, 0.42), c["leather"], puff=0.3, wrinkle=0.004, resolution=18, seed=k))
        sphere(0.011, (4.115, (a + b) / 2, 0.479), c["brass"], scale=(1, 1, 0.4), segments=16)
    span(u - 0.02, v0 - 0.02, 0.34, FRONT - 0.016, v1, 0.365, c["dark"], bevel=0.005)
    stack = [*seats, box((0.6, 0.02, 1.6), (4.1, HALF - 0.026, 0.8), c["dark"], bevel=0, name="standin")]
    for size, at, mat, lean, turn, seed in (((0.44, 0.46, 0.16), (4.17, 4.26, 0.72), "plaid", 66, 8, 71), ((0.40, 0.42, 0.15), (4.15, 3.96, 0.70), "moss", 58, -8, 72), ((0.42, 0.42, 0.15), (4.13, 3.66, 0.68), "rust", 48, 5, 73)):
        soft = pillow(size, at, c[mat], rot=(lean, 0, turn), seed=seed)
        lean_back(soft, stack)
        stack.append(soft)
    bpy.data.objects.remove(stack[count])
    fold = lambda s, t: Vector((3.835 + 0.50 * s, 2.02 + 0.44 * t + 0.01 * math.sin(s * 9), 0.488 + 0.012 * math.sin(math.pi * t) + 0.004 * noise.noise(Vector((s * 5, t * 5, 2)))))
    for k in range(3):
        sheet(lambda s, t, k=k: fold(s, t) + Vector((0.006 * k, 0.010 * k, 0.020 * k)), 40, 30, (0.5, 0.44), c["plaid"], 0.017, "foldedplaid")
    scanned("vintage_binocular", (4.10, 2.86, 0.482), (0, 0, 118), 1.0)
    book((4.02, 3.16, 0.482), 78, c)
    collider(u - 0.02, v0, FRONT, v1)


def lounge(at, turn, c, seed):
    """A low chair of bent ply and leather, with a fleece thrown over it."""
    lay = Matrix.Translation((*at, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = []
    side = [(-0.36, 0.0), (-0.42, 0.30), (-0.40, 0.52), (-0.10, 0.56), (0.26, 0.555), (0.34, 0.50), (0.35, 0.40), (0.30, 0.0)]
    for y in (-0.33, 0.33):
        parts.append(tube([(x, y, z) for x, z in side], 0.019, c["pale"], resolution=4))
        parts.append(tube([(-0.38, y, 0.10), (0.30, y, 0.10)], 0.015, c["pale"], smooth_path=False))
        parts.append(span(-0.28, y - 0.032, 0.565, 0.24, y + 0.032, 0.583, c["dark"], bevel=0.007))
    for x, z in ((0.27, 0.32), (-0.24, 0.25), (-0.37, 0.10), (0.30, 0.10), (-0.41, 0.46)):
        parts.append(tube([(x, -0.33, z), (x, 0.33, z)], 0.014, c["pale"], smooth_path=False))
    shape = [(0.33, 0.365), (0.24, 0.40), (0.0, 0.345), (-0.17, 0.315), (-0.25, 0.37), (-0.34, 0.62), (-0.43, 0.92), (-0.46, 0.99)]
    line = np.array(shape)
    way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    way /= way[-1]
    fine = np.linspace(0, 1, 40)
    soft = [np.convolve(np.pad(np.interp(fine, way, line[:, i]), 3, "edge"), np.ones(7) / 7, "valid") for i in (0, 1)]
    seat = lambda s, t: Vector((np.interp(1 - t, fine, soft[0]), (0.5 - s) * 0.58, np.interp(1 - t, fine, soft[1]) - 0.018 * math.sin(math.pi * s)))
    parts.append(sheet(lambda s, t: seat(s, t), 24, 60, (0.6, 1.1), c["leather"], -0.030, "sling"))
    fur = lambda s, t: seat(0.5 + (s - 0.5) * (0.80 + 0.13 * math.sin(t * 11 + seed) + 0.05 * math.sin(t * 27)), 0.02 + 0.90 * t) + Vector((0.030 * min(1, 2 * t), 0, 0.044 - 0.018 * t + 0.010 * noise.noise(Vector((s * 9, t * 12, seed)))))
    parts.append(sheet(fur, 30, 60, (0.5, 1.0), c["fleece"], -0.016, "chairfleece"))
    moved(parts, lay)
    r = 0.36
    collider(at[0] - r, at[1] - r, at[0] + r, at[1] + r)


def by_the_window(c):
    lounge((3.28, -1.42), 14, c, 1), lounge((3.24, -3.08), -16, c, 2)
    stump((3.62, -2.25), 0.26, 0.44, c, 4)
    mug((3.56, -2.12, 0.45), c["white"], c, 200), mug((3.70, -2.33, 0.45), c["enamel"], c, 60)
    quad(((1.35, -3.0, 0.006), (2.72, -3.0, 0.006), (2.72, -0.86, 0.006), (1.35, -0.86, 0.006)), material("firrug", scan="firrug", tile=1.0))
    for k in range(40):
        u = 1.36 + 1.35 * k / 39
        for v, s in ((-3.0, -1), (-0.86, 1)):
            tube([(u, v, 0.005), (u + 0.006 * math.sin(k * 7), v + s * 0.05, 0.004)], 0.0032, c["linen"], resolution=1, smooth_path=False)


def galley(c):
    a, b, deep, top = -2.72, -0.80, 0.70, 0.90
    span(BACK + 0.016, a, 0.09, deep - 0.03, b, top - 0.04, c["dark"], bevel=0.004)
    span(BACK + 0.016, a + 0.02, 0, deep - 0.09, b - 0.02, 0.09, c["iron"], bevel=0)
    basin, r = (0.40, -1.26), 0.165
    top_plate = [(BACK + 0.016 - 0.41, a - 0.01), (deep - 0.41, a - 0.01), (deep - 0.41, b + 0.01), (BACK + 0.016 - 0.41, b + 0.01)]
    plate(top_plate, 0.04, Matrix.Translation((0.41, 0, top - 0.02)), material("countercedar", scan="palecedar", tile=1.3), holes=(circle(r, 48, (basin[0] - 0.41, basin[1])),), bevel=0.005)
    lathe([(r + 0.022, 0.004), (r + 0.020, 0.010), (r - 0.004, 0.006), (r - 0.012, -0.03), (r - 0.05, -0.105), (0.03, -0.125), (0, -0.125)], (*basin, top), c["copper"], segments=64, smooth=60)
    lathe([(0, 0.003), (0.022, 0.003), (0.024, 0.0)], (*basin, top - 0.125), c["brass"], segments=24)
    tube([(0.185, basin[1], top), (0.185, basin[1], top + 0.20), (0.20, basin[1], top + 0.285), (0.29, basin[1], top + 0.29), (0.325, basin[1], top + 0.22)], 0.012, c["brass"])
    for s in (-1, 1):
        cylinder(0.010, 0.05, (0.19, basin[1] + s * 0.11, top + 0.025), c["brass"]), box((0.014, 0.075, 0.012), (0.19, basin[1] + s * 0.11, top + 0.055), c["brass"], bevel=0.004)
    count = 4
    for k in range(count):
        v0, v1 = a + (b - a) * k / count + 0.008, a + (b - a) * (k + 1) / count - 0.008
        u = deep - 0.03
        for j in range(4):
            w = (v1 - v0 - 0.09) / 4
            span(u, v0 + 0.045 + j * w + 0.0008, 0.16, u + 0.009, v0 + 0.045 + (j + 1) * w - 0.0008, top - 0.12, c["cedar"], bevel=0.004)
        for p, q, z0, z1 in ((v0 + 0.048, v1 - 0.048, 0.11, 0.17), (v0 + 0.048, v1 - 0.048, top - 0.13, top - 0.055), (v0, v0 + 0.048, 0.11, top - 0.055), (v1 - 0.048, v1, 0.11, top - 0.055)):
            span(u, p, z0, u + 0.020, q, z1, c["steel"], bevel=0.005)
        v = v1 - 0.024 if k % 2 == 0 else v0 + 0.024
        sphere(0.013, (u + 0.034, v, 0.66), c["brass"], segments=20)
    shelf = 2.06
    span(BACK + 0.016, a + 0.02, shelf, 0.36, b - 0.02, shelf + 0.028, c["dark"], bevel=0.005)
    for v in (a + 0.12, (a + b) / 2, b - 0.12):
        tube([(0.15, v, shelf - 0.12), (0.17, v, shelf - 0.03), (0.33, v, shelf - 0.004)], 0.008, c["brass"])
    tube([(0.34, a + 0.05, shelf + 0.075), (0.34, b - 0.05, shelf + 0.075)], 0.005, c["brass"], smooth_path=False)
    for v in np.linspace(a + 0.05, b - 0.05, 5):
        cylinder(0.004, 0.05, (0.34, v, shelf + 0.05), c["brass"], segments=12)
    for k, v in enumerate((-2.56, -2.42, -2.28, -2.14)):
        lathe([(0, 0), (0.048, 0), (0.050, 0.01), (0.050, 0.125), (0.042, 0.14), (0, 0.14)], (0.24, v, shelf + 0.028), c[("enamel", "white", "white", "enamel")[k]], segments=36)
        lathe([(0, 0.012), (0.044, 0.012), (0.046, 0), (0, 0)], (0.24, v, shelf + 0.168), c["dark"], segments=36), sphere(0.011, (0.24, v, shelf + 0.188), c["brass"], segments=16)
    for k, v in enumerate((-1.92, -1.80, -1.68)):
        mug((0.24, v, shelf + 0.028), c[("white", "enamel", "white")[k]], c, 200 + 30 * k)
    for k, v in enumerate((-1.46, -1.30)):
        for j in range(4 - k):
            lathe([(0, 0), (0.05, 0), (0.085, 0.016), (0.083, 0.018), (0.05, 0.004), (0, 0.004)], (0.24, v, shelf + 0.028 + 0.009 * j), c["white"], segments=40)
    kettle((0.36, -2.42, top), c)
    scanned("wooden_cutting_board", (0.42, -1.90, top), (0, 0, 84), 0.9)
    scanned("croissant", (0.40, -1.96, top + 0.022), (0, 0, 30), 1.0), scanned("croissant", (0.45, -1.82, top + 0.022), (0, 0, 150), 0.95)
    mug((0.52, -2.24, top), c["white"], c, 20), mug((0.30, -2.15, top), c["enamel"], c, 300)
    fold = lambda s, t: Vector((deep + 0.004 + 0.010 * math.sin(s * math.tau * 2) * (1 - t) + 0.006, -1.62 + 0.20 * s, 0.80 - 0.36 * (1 - t)))
    sheet(fold, 30, 24, (0.2, 0.36), c["linen"], -0.006, "teatowel")
    tube([(deep + 0.004, -1.70, 0.80), (deep + 0.022, -1.70, 0.80), (deep + 0.022, -1.34, 0.80), (deep + 0.004, -1.34, 0.80)], 0.005, c["brass"], smooth_path=False)
    collider(BACK, a - 0.01, deep, b + 0.01)
    light("AREA", (0.32, (a + b) / 2, shelf - 0.02), 9, WARM, 0.05, size_y=1.5)
    span(0.27, a + 0.2, shelf - 0.012, 0.31, b - 0.2, shelf - 0.001, c["bulb"], bevel=0.003)


def kettle(at, c):
    lathe([(0, 0), (0.095, 0), (0.104, 0.012), (0.106, 0.06), (0.092, 0.115), (0.055, 0.145), (0.040, 0.150), (0.040, 0.158), (0.030, 0.166), (0, 0.170)], at, c["enamel"], segments=56, smooth=60)
    x, y, z = at
    sphere(0.012, (x, y, z + 0.180), c["brass"], segments=20)
    tube([(x, y - 0.095, z + 0.06), (x, y - 0.14, z + 0.09), (x, y - 0.165, z + 0.145)], 0.013, c["enamel"])
    tube([(x, y + 0.085, z + 0.12), (x, y + 0.075, z + 0.235), (x, y - 0.075, z + 0.235), (x, y - 0.085, z + 0.12)], 0.006, c["brass"])


def stove(c):
    """Cast iron, no bigger than it needs to be."""
    u, v, wide, deep, low, high = 0.60, -3.62, 0.52, 0.42, 0.20, 0.72
    span(BACK + 0.03, -4.30, 0.0, 1.16, -2.94, 0.025, c["iron"], bevel=0.006)
    span(BACK + 0.030, -4.24, 0.12, BACK + 0.036, -3.00, 1.62, c["copper"], bevel=0.002)
    studs([(BACK + 0.036, y, z) for y in (-4.18, -3.62, -3.06) for z in (0.2, 0.9, 1.54)], (1, 0, 0), 0.010, c["brass"])
    for s in (-1, 1):
        for t in (-1, 1):
            tube([(u + s * 0.16, v + t * 0.20, 0.24), (u + s * 0.20, v + t * 0.24, 0.13), (u + s * 0.19, v + t * 0.23, 0.026)], 0.017, c["iron"])
    box((deep, wide, high - low), (u, v, (low + high) / 2), c["iron"], bevel=0.035, segments=5)
    box((deep + 0.07, wide + 0.07, 0.028), (u, v, high), c["iron"], bevel=0.010), box((deep + 0.05, wide + 0.05, 0.026), (u, v, low + 0.01), c["iron"], bevel=0.010)
    front = Matrix(((0, 0, 1, u + deep / 2 + 0.010), (1, 0, 0, v), (0, 1, 0, 0.475), (0, 0, 0, 1)))
    plate(rounded(0.40, 0.36, 0.05), 0.026, front, c["iron"], holes=(rounded(0.28, 0.20, 0.05, centre=(0, 0.025)),), bevel=0.006)
    quad([(u + deep / 2 + 0.004, v + y, z) for y, z in ((-0.15, 0.38), (0.15, 0.38), (0.15, 0.62), (-0.15, 0.62))], material("firebox", (0.02, 0.008, 0.004), 0.9))
    fire = [front @ Vector((x, y, -0.004)) for x, y in ((-0.135, -0.075), (0.135, -0.075), (0.135, 0.125), (-0.135, 0.125))]
    quad(fire, material("stovefire", (0, 0, 0), 1.0, glow=(1.0, 0.25, 0.03), power=1.0))
    tube([(u + deep / 2 + 0.02, v + 0.17, 0.44), (u + deep / 2 + 0.05, v + 0.17, 0.44), (u + deep / 2 + 0.055, v + 0.17, 0.36)], 0.007, c["brass"])
    for s in (-1, 1):
        cylinder(0.012, 0.05, (u + deep / 2 + 0.012, v - 0.195, 0.475 + s * 0.11), c["brass"], segments=16)
    cylinder(0.062, HIGH - high, (u - 0.06, v, (HIGH + high) / 2), c["iron"], segments=36)
    for z in (high + 0.02, 1.52, HIGH - 0.03):
        cylinder(0.070, 0.03, (u - 0.06, v, z), c["iron"], segments=36)
    cylinder(0.12, 0.012, (u - 0.06, v, HIGH - 0.022), c["brass"], segments=40)
    kettle((u + 0.08, v + 0.10, high + 0.014), {**c, "enamel": c["white"]})
    collider(BACK, -4.30, 1.0, -3.0)
    light("AREA", (u + deep / 2 + 0.09, v, 0.50), 14, (1.0, 0.42, 0.13), 0.22, rot=(0, 90, 0))
    basket = (0.92, -4.28)
    lathe([(0.0, 0.0), (0.17, 0.0), (0.20, 0.26), (0.205, 0.265), (0.195, 0.265), (0.165, 0.012), (0, 0.012)], (*basket, 0.0), c["zinc"], segments=48, smooth=60)
    torus(0.20, 0.008, (*basket, 0.262), c["zinc"], segments=48)
    rng = np.random.default_rng(3)
    for k in range(9):
        a = math.tau * k / 8
        r = 0.0 if k == 8 else 0.108
        lean = 0.03
        x, y = basket[0] + r * math.cos(a), basket[1] + r * math.sin(a)
        cylinder(0.036 + 0.008 * rng.random(), 0.40, (x, y, 0.22 + 0.05 * rng.random()), c["bark"], rot=(lean * 90 * math.sin(a), -lean * 90 * math.cos(a), 0), segments=14)
        cylinder(0.034, 0.012, (x, y, 0.43 + 0.02 * rng.random()), c["pale"], segments=14)
    collider(basket[0] - 0.2, basket[1] - 0.2, basket[0] + 0.2, basket[1] + 0.2)


def controls(c):
    """The conductor's stand, in the corner with the view, and the lever that moves the car."""
    u, v, top = LEVER
    lathe([(0, 0), (0.15, 0), (0.155, 0.02), (0.07, 0.05), (0.052, 0.10), (0.050, top - 0.22), (0.075, top - 0.17), (0, top - 0.17)], (u, v, 0), c["steel"], segments=40)
    box((0.21, 0.42, 0.17), (u, v, top - 0.09), c["steel"], bevel=0.022, segments=4)
    box((0.225, 0.435, 0.018), (u, v, top - 0.004), c["brass"], bevel=0.006)
    span(u - 0.012, v - 0.13, top + 0.003, u + 0.012, v + 0.13, top + 0.0065, c["iron"], bevel=0.001)
    quad([(u - 0.1065, v + y, z) for y, z in ((0.17, top - 0.145), (-0.17, top - 0.145), (-0.17, top - 0.038), (0.17, top - 0.038))], material("leverplate", image="leverplate", rough=0.3))
    collider(u - 0.16, v - 0.22, u + 0.16, v + 0.22)
    parts = [cylinder(0.011, 0.22, (u, v, top + 0.11), c["brass"], segments=20), sphere(0.030, (u, v, top + 0.235), material("leverknob", (0.35, 0.02, 0.015), 0.2, coat=0.8), segments=32), cylinder(0.018, 0.02, (u, v, top + 0.012), c["brass"], segments=20)]
    lever = join_leaf(parts, "lever", (u, v, top - 0.05))
    return [lever]


def thicken(obj, thick):
    """Give a sheet its thickness for good, so that it can be joined to other things."""
    obj.modifiers.new("thick", "SOLIDIFY").thickness = thick
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="thick")


def grab_straps(c):
    """Leather loops along a brass rail, as in any car that people stand in."""
    u, z, parts = 3.98, 2.46, []
    for v0, v1 in ((-4.45, -1.0), (1.0, 4.45)):
        tube([(u, v0, z), (u, v1, z)], 0.014, c["brass"], smooth_path=False)
        for v in np.linspace(v0 + 0.1, v1 - 0.1, 4):
            tube([(u, v, z), (u, v, HIGH - 0.01)], 0.009, c["brass"], smooth_path=False), sphere(0.021, (u, v, z), c["brass"], segments=20)
    for k, v in enumerate((-4.05, -3.55, -2.75, -2.25, -1.5, 1.5, 2.25, 2.75, 3.55, 4.05)):
        loop = [(v + 0.018 * math.sin(a), z + 0.018 * math.cos(a)) for a in np.linspace(-math.pi * 0.62, math.pi * 0.62, 14)]
        path = [(v - 0.012, z - 0.23), *loop, (v + 0.012, z - 0.23)]
        strap = [mesh_object("strap", [(u + s * 0.015, y, h) for y, h in path for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)], [(x, y) for i in range(len(path) - 1) for x, y in ((0, i * 0.04), (0.04, i * 0.04), (0.04, i * 0.04 + 0.04), (0, i * 0.04 + 0.04))], c["leather"], 180)]
        thicken(strap[0], 0.004)
        strap.append(torus(0.062, 0.0085, (u, v, z - 0.285), c["pale"], rot=(90, 0, 0), segments=40, sides=10))
        strap.append(box((0.034, 0.030, 0.022), (u, v, z - 0.222), c["brass"], bevel=0.004))
        parts.append(join_leaf(strap, f"sway_strap{k}", (u, v, z)))
    return parts


def lanterns(c):
    """Two railwaymen's lanterns on hooks, free to swing."""
    parts = []
    for k, (u, v) in enumerate(((2.95, -2.25), (3.05, 2.95))):
        hook, drop = HIGH - 0.02, 0.36
        cylinder(0.045, 0.012, (u, v, hook), c["brass"], segments=32), torus(0.014, 0.004, (u, v, hook - 0.022), c["brass"], rot=(90, 0, 0), segments=24, sides=8)
        z = hook - 0.03
        body = [tube([(u, v, z), (u, v, z - 0.11)], 0.004, c["brass"], smooth_path=False), tube([(u, v - 0.075, z - drop + 0.10), (u, v - 0.07, z - 0.16), (u, v, z - 0.10), (u, v + 0.07, z - 0.16), (u, v + 0.075, z - drop + 0.10)], 0.004, c["brass"])]
        foot = z - drop - 0.12
        body.append(lathe([(0, 0), (0.085, 0), (0.090, 0.012), (0.090, 0.035), (0.060, 0.050), (0, 0.050)], (u, v, foot), c["steel"], segments=40))
        body.append(lathe([(0.055, 0.05), (0.078, 0.09), (0.078, 0.14), (0.052, 0.19), (0.050, 0.19), (0.075, 0.14), (0.075, 0.09), (0.053, 0.05)], (u, v, foot), c["shade"], segments=40))
        body.append(lathe([(0.10, 0.188), (0.060, 0.212), (0.040, 0.225), (0.040, 0.245), (0.052, 0.250), (0.020, 0.268), (0, 0.270), (0, 0.186)], (u, v, foot), c["steel"], segments=40))
        for j in range(4):
            a = math.tau * (j + 0.5) / 4
            body.append(tube([(u + 0.088 * math.cos(a), v + 0.088 * math.sin(a), foot + 0.03), (u + 0.094 * math.cos(a), v + 0.094 * math.sin(a), foot + 0.11), (u + 0.088 * math.cos(a), v + 0.088 * math.sin(a), foot + 0.192)], 0.0032, c["brass"], resolution=2))
        body.append(torus(0.094, 0.003, (u, v, foot + 0.115), c["brass"], segments=40, sides=8))
        parts.append(join_leaf(body, f"sway_lantern{k}", (u, v, hook - 0.024)))
        light("POINT", (u, v, foot - 0.03), 16, WARM, 0.07)
    return parts


def pot(at, r, h, mat, c):
    lathe([(0, 0), (r * 0.72, 0), (r * 0.94, h * 0.80), (r * 1.06, h * 0.80), (r * 1.06, h), (r * 0.94, h), (r * 0.90, h * 0.86), (0, h * 0.86)], at, mat, segments=48)
    lathe([(r * 0.91, 0.0), (r * 0.5, 0.012), (0, 0.016)], (at[0], at[1], at[2] + h * 0.88), c["soil"], segments=32)


def greenery(c):
    """Sword ferns in clay."""
    pot((4.02, -3.50, 0), 0.19, 0.34, c["clay"], c), scanned("fern_02", (4.02, -3.50, 0.30), (0, 0, 40), 0.9, only=["fern_02_b"])
    collider(3.82, -3.70, 4.22, -3.30)
    pot((0.30, -1.02, 2.088), 0.075, 0.13, c["clay"], c), scanned("fern_02", (0.30, -1.02, 2.20), (0, 0, 130), 0.32, only=["fern_02_b"])
    pot((4.20, 1.62, 0.482), 0.085, 0.15, c["clay"], c), scanned("fern_02", (4.20, 1.62, 0.61), (0, 0, 250), 0.42, only=["fern_02_b"])


def lay_out():
    c = stuff()
    shell(c), floor(c), ceiling(c), porch(c), weatherside(c), hanger(c)
    bed(c), pictures(c), wardrobe(c), bench(c), by_the_window(c), galley(c), stove(c)
    greenery(c)
    moving = [*controls(c), *grab_straps(c), *lanterns(c), sliding_door(c), inner_leaf(c)]
    for part in hidden(c):
        part["proxy"] = True
    walls()
    return moving


def walls():
    deep = 0.3
    collider(BACK - 0.02, -HALF - deep, BACK + 0.03, -0.46), collider(BACK - 0.02, 0.46, BACK + 0.03, HALF + deep)
    collider(FRONT - 0.04, -HALF - deep, FRONT + deep, HALF + deep), collider(BACK, HALF - 0.04, FRONT, HALF + deep)
    a, b = EXIT["u"]
    collider(BACK, -HALF - WALL, a, -HALF + 0.03), collider(b, -HALF - WALL, FRONT, -HALF + 0.03)
    (p, q), far = PORCH["u"], PORCH["to"]
    collider(p - 0.2, -far, p + 0.03, -HALF - WALL), collider(q - 0.03, -far, q + 0.2, -HALF - WALL), collider(p - 0.2, -far - 0.2, q + 0.2, -far + 0.03)
