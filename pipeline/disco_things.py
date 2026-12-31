"""What fills the suite: a round bed under a velvet shell, a booth, a bar, and something to wear."""

import numpy as np
from disco_house import build, coded, facing, inner_leaf, stuff, surface
from disco_plan import *
from kit import *

DISCO = ROOT / "assets" / "disco"
AMBERS = ((0.80, 0.30, 0.04), (0.50, 0.05, 0.02), (0.75, 0.55, 0.10), (0.05, 0.35, 0.18), (0.10, 0.16, 0.55), (0.70, 0.12, 0.30))


def borrowed(name, matrix, only=None, ratio=1.0, paint=None, own_uv=True):
    """A piece from the prop store, stood where `matrix` says and `paint`ed if need be."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(DISCO / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kept = []
    for obj in fresh:
        if obj.type == "MESH" and (not only or any(m.name.split(".")[0] in only for m in obj.data.materials)):
            world = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = matrix @ world
            obj["keep_uv"], obj["scan"] = own_uv, True
            if ratio < 1:
                obj.modifiers.new("decimate", "DECIMATE").ratio = ratio
            for slot in obj.material_slots:
                if paint:
                    slot.material = paint
                elif "unlit" not in slot.material:
                    ignore_vertex_colours(slot.material)
                    slot.material.name = f"{name}_{slot.material.name.split('.')[0]}"
                    slot.material["unlit"] = False
            kept.append(obj)
    for obj in fresh:
        if obj not in kept:
            bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()
    return kept


def bounds(objects):
    points = [o.matrix_world @ Vector(corner) for o in objects for corner in o.bound_box]
    return Vector(map(min, zip(*points))), Vector(map(max, zip(*points)))


def bed(c):
    u, v = BED
    lathe([(0, DAIS), (BED_RADIUS - 0.16, DAIS), (BED_RADIUS - 0.16, DAIS + 0.10), (0, DAIS + 0.10)], (u, v, 0), c["gold"], segments=80)
    base = lathe([(0, DAIS + 0.10), (BED_RADIUS - 0.03, DAIS + 0.10), (BED_RADIUS, DAIS + 0.13), (BED_RADIUS, DAIS + 0.27), (BED_RADIUS - 0.03, DAIS + 0.30), (0, DAIS + 0.30)], (u, v, 0), c["plum"], segments=96)
    mattress = lathe([(0, DAIS + 0.30), (BED_RADIUS - 0.05, DAIS + 0.30), (BED_RADIUS - 0.01, DAIS + 0.34), (BED_RADIUS - 0.01, DAIS + 0.50), (BED_RADIUS - 0.05, DAIS + 0.545), (0, DAIS + 0.56)], (u, v, 0), c["blush"], segments=96)
    top = DAIS + 0.56
    drape(2.10, 1.75, (u, v - 0.52, top + 0.10), [base, mattress], c["satin"], frames=60, resolution=0.024, thickness=0.022, wrinkle=0.075, name="coverlet")
    fold = [[(u + a * 1.0 * math.sqrt(max(1 - 0.10 * a * a, 0)), v + 0.36 + 0.24 * b, top + 0.045 + 0.028 * math.sin(math.pi * b) + 0.006 * noise.noise(Vector((a * 6, b * 3, 1)))) for a in np.linspace(-0.99, 0.99, 60)] for b in np.linspace(0, 1, 9)]
    surface("turndown", fold, c["blush"], 180)
    for k, (x, y, size, mat, turn) in enumerate(((-0.42, 0.80, (0.70, 0.46, 0.17), "gilt", 8), (0.42, 0.80, (0.70, 0.46, 0.17), "gilt", -8), (-0.34, 0.60, (0.56, 0.40, 0.15), "blush", 5), (0.36, 0.60, (0.56, 0.40, 0.15), "blush", -6))):
        pillow(size, (u + x, v + y, top + 0.19 + 0.02 * (k > 1)), c[mat], rot=(46, 0, turn), seed=k + 3, piped=k < 2)
    heart(c, (u + 0.02, v + 0.40, top + 0.175))
    drape(1.05, 0.72, (u - 0.50, v - 0.42, top + 0.16), [mattress, base], c["fleece"], frames=36, resolution=0.035, thickness=0.035, wrinkle=0.05, name="throw")
    reach = BED_RADIUS * 0.72
    collider(u - BED_RADIUS, v - reach * 0.62, u + BED_RADIUS, LEFT), collider(u - reach, v - BED_RADIUS * 0.92, u + reach, LEFT)


def heart(c, at):
    """A buttoned red heart, stood against the pillows."""
    outline = []
    for k in range(72):
        t = k / 72 * math.tau
        outline.append((0.0125 * 16 * math.sin(t) ** 3, 0.0125 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    lay = place(at, (58, 0, 4))
    for side in (1, -1):
        rows = []
        for r in np.linspace(0, 1, 15):
            full = max(1 - r**2.6, 0) ** 0.55
            rows.append([lay @ Vector((x * r, y * r + 0.02 * (1 - r), side * (0.004 + 0.075 * full))) for x, y in outline + outline[:1]])
        surface("heart", rows if side < 0 else rows[::-1], c["coral"], 180)


def shell_headboard(c):
    """Nine velvet petals spread from the middle of the wall."""
    count, reach, foot = 9, 1.62, 0.42
    for k in range(count):
        middle, half = math.pi * (k + 0.5) / count, math.pi / count / 2
        rows = []
        for r in np.linspace(0.03, 1, 26):
            row = []
            for a in np.linspace(-1, 1, 15):
                far = r * reach * (1 - 0.13 * abs(a) ** 2.4 * r)
                bulge = max(1 - abs(a) ** 2.4, 0) ** 0.5 * max(1 - r**9, 0) ** 0.5 * (0.045 + 0.085 * r)
                angle = middle + a * half * 0.985
                row.append((BED[0] - far * math.cos(angle), LEFT - 0.05 - 0.03 - bulge, foot + far * math.sin(angle)))
            rows.append(row)
        surface(f"petal{k}", rows, c["coral"], 180)
    arc = []
    for k in range(count):
        middle, half = math.pi * (k + 0.5) / count, math.pi / count / 2
        for a in np.linspace(-1, 1, 11):
            far, angle = reach * (1 - 0.13 * abs(a) ** 2.4) + 0.018, middle + a * half
            arc.append((BED[0] - far * math.cos(angle), LEFT - 0.075, foot + far * math.sin(angle)))
    tube(arc, 0.016, c["gold"], smooth_path=False, resolution=3)
    tube([(x + (x - BED[0]) * 0.045, LEFT - 0.045, foot + (z - foot) * 1.045) for x, y, z in arc], 0.008, c["strip"], smooth_path=False, resolution=2)
    lathe([(0, -0.02), (0.20, -0.02), (0.215, 0.0), (0.20, 0.03), (0, 0.06)], (BED[0], LEFT - 0.17, foot), c["gold"], rot=(90, 0, 0), segments=48)


def nightstands(c):
    for k, (u, v) in enumerate(STANDS):
        lathe([(0, 0), (0.23, 0), (0.235, 0.01), (0.235, 0.50), (0.23, 0.51), (0, 0.51)], (u, v, 0), c["chrome"], segments=56)
        cylinder(0.24, 0.016, (u, v, 0.518), c["black"], segments=56)
        mushroom(c, (u, v + 0.02, 0.526))
        collider(u - 0.24, v - 0.24, u + 0.24, v + 0.24)
    u, v = STANDS[0]
    lay = Matrix.Translation((u + 0.05, v - 0.15, 0.532)) @ Matrix.Rotation(0.5, 4, "Z")
    for obj in (cylinder(0.034, 0.012, (0, 0, 0), c["gold"], segments=24), cylinder(0.026, 0.05, (0.0, 0, 0.03), c["gold"], segments=24, top=0.03)):
        obj.matrix_world = lay @ obj.matrix_world


def mushroom(c, at, scale=1.0):
    u, v, z = at
    lathe([(0, 0), (0.105, 0), (0.11, 0.008), (0.085, 0.03), (0.04, 0.10), (0.032, 0.20), (0.045, 0.26), (0, 0.262)], at, c["gelcoat"], segments=48, scale=scale)
    lathe([(0.055, 0.235), (0.175, 0.215), (0.192, 0.225), (0.188, 0.262), (0.150, 0.335), (0.085, 0.375), (0, 0.385)], at, c["shade"], segments=56, scale=scale)


def sofa(c):
    """Fourteen soft slices in a lazy S along the glass."""
    count, from_, to = 14, -3.30, 1.30
    path = lambda t: Vector((6.96 + 0.10 * math.sin(t * math.tau), from_ + (to - from_) * t, 0))
    for k in range(count):
        t = (k + 0.5) / count
        spot, ahead = path(t), path(t + 0.01) - path(t - 0.01)
        turn = math.degrees(math.atan2(ahead.y, ahead.x))
        lay = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        wide = (to - from_) / count + 0.022
        for size, at, tilt in (((wide, 0.88, 0.30), (0, 0.04, 0.27), 0), ((wide, 0.27, 0.62), (0, -0.30, 0.56), 9), ((wide, 0.30, 0.17), (0, -0.33, 0.83), 4)):
            obj = cushion(size, (0, 0, 0), c["amber"], puff=0.34, wrinkle=0.02, resolution=11, seed=k * 3 + size[2])
            obj.matrix_world = lay @ place(at, (tilt, 0, 0))
    span(6.66, from_ + 0.06, 0.02, 7.22, to - 0.06, 0.12, c["black"], bevel=0.01)
    for k, (v, mat, turn) in enumerate(((-2.85, "plum", 14), (-2.50, "gilt", -12), (0.86, "gilt", 10))):
        pillow((0.42, 0.42, 0.15), (6.93, v, 0.62), c[mat], rot=(66, 0, -90 + turn), seed=20 + k, piped=True)
    collider(6.45, from_ - 0.02, FRONT, to + 0.02)


def tables(c):
    for u, v, r, z in TABLES:
        lathe([(0, 0), (r * 0.62, 0), (r * 0.62, 0.012), (0.05, 0.035), (0.028, 0.08), (0.028, z - 0.05), (0.09, z - 0.02), (0.09, z - 0.012), (0, z - 0.012)], (u, v, 0), c["chrome"], segments=48)
        lathe([(0, z - 0.012), (r, z - 0.012), (r, z), (0, z)], (u, v, 0), c["smoke"], segments=64)
        torus(r, 0.008, (u, v, z - 0.006), c["gold"], segments=72, sides=8)
        collider(u - r, v - r, u + r, v + r)
    for u, v, z in LAVA:
        lathe([(0, 0), (0.058, 0), (0.062, 0.006), (0.036, 0.075), (0.034, 0.085), (0.052, 0.150), (0.050, 0.155), (0, 0.150)], (u, v, z), c["gold"], segments=40)
        lathe([(0.0275, 0.385), (0.029, 0.386), (0.023, 0.440), (0.018, 0.448), (0, 0.450)], (u, v, z), c["gold"], segments=32)
        lamp_on_table(u, v, z)
    u, v, r, z = TABLES[1]
    bucket(c, (u + 0.16, v + 0.18, z))
    for x, y in ((-0.22, 0.0), (-0.14, 0.18)):
        coupe(c, (u + x, v + y, z))


def lamp_on_table(u, v, z):
    glow = coded("lavaglow", (1.0, 0.25, 0.10), 0, power=2.2)
    cylinder(0.030, 0.20, (u, v, z + 0.27), glow, segments=16)["proxy"] = True


def coupe(c, at):
    lathe([(0, 0.002), (0.034, 0.003), (0.034, 0.005), (0.005, 0.010), (0.004, 0.085), (0.012, 0.095), (0.042, 0.112), (0.048, 0.135), (0.0465, 0.135), (0.041, 0.114), (0.010, 0.098), (0, 0.097)], at, c["clear"], segments=40)


def bucket(c, at):
    u, v, z = at
    lathe([(0, 0.004), (0.070, 0.004), (0.078, 0.01), (0.100, 0.185), (0.106, 0.192), (0.100, 0.195), (0.094, 0.186), (0.074, 0.02), (0, 0.02)], at, c["gold"], segments=48)
    ice = material("bucketice", (0.75, 0.84, 0.88), 0.12, coat=0.5)
    rng = random.Random(5)
    for k in range(26):
        t, r = rng.uniform(0, math.tau), 0.075 * math.sqrt(rng.random())
        box((0.028, 0.028, 0.024), (u + r * math.cos(t), v + r * math.sin(t), z + 0.165 + rng.uniform(0, 0.022)), ice, rot=[rng.uniform(0, 90) for _ in range(3)], bevel=0.005)
    bottle(c, (u - 0.01, v, z + 0.05), (0.012, 0.035, 0.014), 0.042, 0.31, tilt=(14, 8, 0), foil=True)


def bottle(c, at, colour, radius, tall, tilt=(0, 0, 0), foil=False, lit=False):
    r, h, name = radius, tall, "_".join(f"{x:.2f}" for x in colour)
    glass = coded(f"liquor_{name}", colour, 0, power=0.5) if lit else material(f"bottle_{name}", colour, 0.07, coat=1.0)
    body = [(0, 0), (r * 0.94, 0), (r, 0.008), (r, h * 0.56), (r * 0.86, h * 0.64), (r * 0.40, h * 0.76), (r * 0.34, h * 0.80), (r * 0.34, h * 0.97), (0, h * 0.97)]
    lathe(body, at, glass, rot=tilt, segments=32)
    lathe([(r * 0.37, h * 0.80 if foil else h * 0.93), (r * 0.40, h * 0.81 if foil else h * 0.935), (r * 0.42, h), (0, h * 1.01)], at, c["gold"], rot=tilt, segments=24)
    lathe([(r * 1.006, h * 0.16), (r * 1.006, h * 0.44)], at, c["cream"], rot=tilt, segments=32)


def ball_chair(c):
    """Half inside a white sphere, turned towards the floor."""
    at, r = (*CHAIR, 0.78), 0.56
    turn = math.degrees(math.atan2(HEART[1] - CHAIR[1], HEART[0] - CHAIR[0]))
    lay = place(at, (0, 0, turn)) @ Matrix.Rotation(math.radians(78), 4, "Y")
    out = [(r * math.sin(t), r * math.cos(t)) for t in np.linspace(math.pi, math.radians(52), 40)]
    lip = [((r - 0.018) * math.sin(math.radians(50.5)), (r - 0.018) * math.cos(math.radians(50.5)))]
    inner = [((r - 0.036) * math.sin(t), (r - 0.036) * math.cos(t)) for t in np.linspace(math.radians(52), math.pi, 40)]
    for profile, mat in ((out + lip + inner[:1], "gelcoat"), (inner, "amber")):
        lathe(profile, (0, 0, 0), c[mat], segments=72, smooth=80).matrix_world = lay
    torus((r - 0.018) * math.sin(math.radians(51.5)), 0.013, (0, 0, (r - 0.018) * math.cos(math.radians(51.5))), c["gold"], segments=72, sides=8).matrix_world = lay @ Matrix.Translation((0, 0, (r - 0.018) * math.cos(math.radians(51.5))))
    lathe([(0, 0), (0.33, 0), (0.335, 0.012), (0.10, 0.045), (0.055, 0.11), (0.07, 0.20), (0.18, 0.26)], (*CHAIR, 0), c["gelcoat"], segments=64)
    flat = place(at, (0, 0, turn))
    seat = cushion((0.70, 0.66, 0.17), (0, 0, 0), c["amber"], puff=0.55, resolution=16, seed=61)
    seat.matrix_world = flat @ place((0.10, 0, -0.27), (0, 6, 0))
    back = cushion((0.44, 0.48, 0.15), (0, 0, 0), c["amber"], puff=0.55, resolution=16, seed=62)
    back.matrix_world = flat @ place((-0.255, 0, 0.02), (0, 68, 0))
    collider(CHAIR[0] - 0.50, CHAIR[1] - 0.50, CHAIR[0] + 0.50, CHAIR[1] + 0.50)


def sleeve(k, matrix):
    """A record in its sleeve, standing in local XZ and facing -Y."""
    h, t = 0.1575, 0.0022
    corners = [(x, y, z) for y in (-t, t) for x, z in ((-h, 0), (h, 0), (h, 2 * h), (-h, 2 * h))]
    u, v = k % 3 / 3, 1 - (k // 3 + 1) / 2
    uvs = [(u, v), (u + 1 / 3, v), (u + 1 / 3, v + 0.5), (u, v + 0.5)] * 2
    faces = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 5, 1, 0), (3, 2, 6, 7), (4, 0, 3, 7), (1, 5, 6, 2)]
    return mesh_object("sleeve", [matrix @ Vector(p) for p in corners], faces, uvs, material("discsleeves", image="discsleeves", rough=0.35), 20)


def booth(c):
    """Two decks and a mixer behind a sunburst."""
    (u0, u1), (v0, v1), top = BOOTH["u"], BOOTH["v"], BOOTH["top"]
    middle = (u0 + u1) / 2
    span(u0, v0 + 0.10, 0.03, u1, v1 - 0.03, top - 0.045, c["black"], bevel=0.02)
    span(u0 - 0.03, v0, top - 0.045, u1 + 0.03, v1 + 0.01, top, c["walnut"], bevel=0.008)
    foot, count, wide, tall = 0.06, 26, u1 - u0 - 0.10, top - 0.15
    for k in range(count):
        a, b = (math.pi * (k + s) / count for s in (0.04, 0.96))
        edge = lambda t: min(wide / 2 / max(abs(math.cos(t)), 1e-6), tall / max(math.sin(t), 1e-6))
        lay = Matrix(((-1, 0, 0, middle), (0, 0, 1, v1 - 0.022), (0, 1, 0, foot), (0, 0, 0, 1)))
        points = [(r * math.cos(t), r * math.sin(t)) for r, t in ((0.17, a), (edge(a), a), (edge(b), b), (0.17, b))]
        corner = math.atan2(tall, wide / 2)
        for bend in (corner, math.pi - corner):
            if a < bend < b:
                points.insert(2, (edge(bend) * math.cos(bend), edge(bend) * math.sin(bend)))
        plate(points, 0.010 if k % 2 else 0.018, lay, c["gold"] if k % 2 else c["bands"][k // 2 % 5], bevel=0.002)
    lathe([(0, 0), (0.15, 0), (0.15, 0.02), (0, 0.035)], (middle, v1 - 0.022, foot), c["gold"], rot=(-90, 0, 0), segments=48)
    border = line_points((u0 + 0.025, 0, foot), (u0 + 0.025, 0, top - 0.075), 0.085)[:-1] + line_points((u0 + 0.025, 0, top - 0.075), (u1 - 0.025, 0, top - 0.075), 0.085) + line_points((u1 - 0.025, 0, top - 0.075), (u1 - 0.025, 0, foot), 0.085)[1:]
    for k, p in enumerate(border):
        sphere(0.0165, (p.x, v1 - 0.006, p.z), c["bulbs"][k % 3], segments=14)
        torus(0.019, 0.004, (p.x, v1 - 0.022, p.z), c["gold"], rot=(90, 0, 0), segments=14, sides=6)
    moving = []
    for k, (u, v) in enumerate(DECKS):
        scale = 1.12
        parts = borrowed("turntable", place((u - 0.193 * scale, v + 0.075 * scale, top + 0.063 * scale), scale=scale), ratio=0.30)
        platter = [o for o in parts if o.data.materials[0].name.startswith("turntable_1004")] or parts[:1]
        low, high = bounds([o for o in platter])
        hub = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, high.z))
        spun = lathe([(0, 0), (0.1515, 0), (0.1525, 0.0012), (0.1515, 0.0024), (0, 0.0024)], (0, 0, 0), material("vinyl", scan="vinyl", tile=0.31), segments=96)
        spun.name, spun.matrix_world = f"record_{k}", Matrix.Translation(hub + Vector((0, 0, 0.001)))
        moving.append(spun)
        DECK_HUBS.append(tuple(hub))
    span(middle - 0.17, v0 + 0.17, top, middle + 0.17, v0 + 0.62, top + 0.085, c["black"], bevel=0.008)
    face = top + 0.0865
    quad([(middle + sx * 0.16, v0 + 0.395 + sy * 0.215, face) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], material("discmixer", image="discmixer", rough=0.35), "mixerface")
    at = lambda x, y: (middle + (x / 640 - 0.5) * 0.32, v0 + 0.395 + (0.5 - y / 900) * 0.43)
    for k in range(4):
        for j in range(3):
            cylinder(0.0115, 0.016, (*at(110 + 140 * k, 205 + 116 * j), face + 0.008), c["chrome"], segments=20, top=0.0095)
        box((0.020, 0.010, 0.012), (*at(110 + 140 * k, (640, 700, 660, 760)[k]), face + 0.007), c["gelcoat"], bevel=0.002)
        for j in range(2):
            box((0.022, 0.006, 0.003), (*at(130 + 126 * k, 100 + 20 * j), face + 0.0015), coded(f"meter_{j}", (0.2, 1, 0.3), 0, power=0.6), bevel=0)
    headphones(c, (middle + 0.42, v0 + 0.13, top))
    for x0, at_u in ((u0 + 0.12, 0), (u1 - 0.52, 3)):
        crate(c, (x0, v0 - 0.0, 0.0), at_u)
    collider(u0 - 0.03, v0, u1 + 0.03, v1)
    return moving


DECK_HUBS = []


def crate(c, at, first):
    """A milk crate's worth of twelve-inches, tucked behind the booth."""
    u, v, z = at
    for a, b, p, q in ((0, 0.40, 0, 0.012), (0, 0.40, 0.328, 0.34), (0, 0.012, 0, 0.34), (0.388, 0.40, 0, 0.34)):
        span(u + a, v - 0.36 + p, 0.012, u + b, v - 0.36 + q, 0.27, c["walnut"], bevel=0.003)
    for k in range(20):
        turn = Matrix.Translation((u + 0.028 + 0.0178 * k, v - 0.19, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.radians(-8 + 0.5 * (k % 4)), 4, "X")
        sleeve((first + k * 5) % 6, turn)


def headphones(c, at):
    u, v, z = at
    lay = place((u, v, z + 0.028), (0, 0, 25))
    for s in (-1, 1):
        for obj in (cylinder(0.042, 0.030, (s * 0.075, 0, 0.0), c["matte"], segments=32), cylinder(0.030, 0.012, (s * 0.075, 0, 0.020), c["gold"], segments=32)):
            obj.matrix_world = lay @ obj.matrix_world
    band = tube([(math.cos(t) * 0.082, 0.03 + math.sin(t) * 0.12, 0.004) for t in np.linspace(0, math.pi, 13)], 0.008, c["chrome"], resolution=4)
    band.matrix_world = lay


def speakers(c):
    moving = []
    for k, (u, v) in enumerate(SPEAKERS):
        w, d, h = 0.66, 0.50, 1.72
        front = v + d / 2
        span(u - w / 2, v - d / 2, 0.03, u + w / 2, front - 0.09, h, c["walnut"], bevel=0.012)
        for u0, u1, z0, z1 in ((-w / 2, -w / 2 + 0.03, 0.03, h), (w / 2 - 0.03, w / 2, 0.03, h), (-w / 2, w / 2, 0.03, 0.06), (-w / 2, w / 2, h - 0.03, h)):
            span(u + u0, front - 0.10, z0, u + u1, front, z1, c["walnut"], bevel=0.004)
        drivers = ((0.38, 0.235), (0.92, 0.235), (1.32, 0.105))
        lay = Matrix(((-1, 0, 0, u), (0, 0, 1, front + 0.001), (0, 1, 0, 0), (0, 0, 0, 1)))
        edge = w / 2 - 0.028
        plate([(-edge, 0.058), (edge, 0.058), (edge, h - 0.028), (-edge, h - 0.028)], 0.010, lay, c["matte"], holes=[circle(r - 0.036, 48, (0, z)) for z, r in drivers], bevel=0)
        for j, (z, r) in enumerate(drivers):
            torus(r, 0.016, (u, front + 0.010, z), c["chrome"], rot=(90, 0, 0), segments=56, sides=10)
            torus(r - 0.032, 0.018, (u, front + 0.006, z), c["rubber"], rot=(90, 0, 0), segments=56, sides=8)
            cone = facing(lathe([(r - 0.040, 0.004), (r * 0.36, -0.065), (r * 0.34, -0.055), (r * 0.24, -0.030), (0, -0.018)], (0, 0, 0), c["cone"], segments=48), (0, 0, 2))
            cone.name, cone.matrix_world = f"cone_{k * 3 + j}", Matrix.Translation((u, front + 0.006, z)) @ Matrix.Rotation(math.radians(-90), 4, "X")
            moving.append(cone)
        for x in (-0.16, 0.0, 0.16):
            facing(lathe([(0.060, 0.012), (0.056, 0.004), (0.020, -0.018), (0.016, 0.002), (0, 0.008)], (u + x, front + 0.004, 1.565), c["gold"], rot=(-90, 0, 0), segments=32), (u, 0, 1.5))
        collider(u - w / 2, v - d / 2, u + w / 2, front)
    return moving


def bar(c):
    (v0, v1), deep, top = BAR["v"], BAR["deep"], BAR["top"]
    x0, x1 = BACK, BACK + deep
    span(x0, v0, 0.06, x1 - 0.03, v1, top - 0.04, c["walnut"], bevel=0.004)
    span(x0, v0 + 0.02, 0, x1 - 0.06, v1 - 0.02, 0.07, c["black"], bevel=0)
    count = 28
    for k in range(count):
        v = v0 + (v1 - v0) * (k + 0.5) / count
        cylinder(0.034, top - 0.13, (x1 - 0.030, v, (top + 0.03) / 2), c["leaf"], segments=20, bevel=0)
    span(x0, v0 - 0.02, top - 0.04, x1 + 0.03, v1 + 0.02, top, c["black"], bevel=0.008)
    quad(((x0 + 0.006, v0 + 0.05, top + 0.02), (x0 + 0.006, v1 - 0.05, top + 0.02), (x0 + 0.006, v1 - 0.05, 2.02), (x0 + 0.006, v0 + 0.05, 2.02)), material("barmirror", (0.5, 0.36, 0.22), 0.08, 1.0))
    rng = random.Random(9)
    for z in (1.36, 1.72):
        span(x0 + 0.008, v0 + 0.05, z - 0.014, x0 + 0.20, v1 - 0.05, z, c["shelf"], bevel=0.002)
        span(x0 + 0.20, v0 + 0.05, z - 0.018, x0 + 0.208, v1 - 0.05, z + 0.006, c["gold"], bevel=0.002)
        v = v0 + 0.13
        while v < v1 - 0.12:
            r, h = rng.uniform(0.032, 0.046), rng.uniform(0.21, 0.295)
            bottle(c, (x0 + 0.10, v, z), rng.choice(AMBERS), r, h, lit=True)
            v += 2 * r + rng.uniform(0.018, 0.075)
    for v in (v0 + 0.03, v1 - 0.03):
        span(x0 + 0.004, v - 0.012, top, x0 + 0.21, v + 0.012, 2.06, c["gold"], bevel=0.003)
    span(x0 + 0.004, v0 + 0.018, 2.04, x0 + 0.21, v1 - 0.018, 2.065, c["gold"], bevel=0.003)
    for k, v in enumerate((v1 - 0.22, v1 - 0.36, v1 - 0.50)):
        coupe(c, (x0 + 0.33 - 0.03 * (k % 2), v, top))
    lathe([(0, 0), (0.044, 0), (0.046, 0.006), (0.050, 0.13), (0.045, 0.165), (0.026, 0.185), (0.026, 0.215), (0.018, 0.225), (0, 0.226)], (x0 + 0.30, v1 - 0.70, top), c["chrome"], segments=40)
    u, v, z = FIBRE
    lathe([(0, 0), (0.085, 0), (0.088, 0.006), (0.060, 0.03), (0.032, 0.11), (0.024, 0.16), (0, 0.16)], (u, v, z), c["chrome"], segments=40)
    cylinder(0.02, 0.10, (u, v, z + 0.26), coded("fibreglow", (0.2, 0.4, 1.0), 2, power=3), segments=12)["proxy"] = True
    collider(x0, v0 - 0.02, x1 + 0.03, v1 + 0.02)
    for k, v in enumerate((-3.62, -4.12, -4.62)):
        for z in (1.20, 1.70):
            gold_record(c, v, z, k)


def gold_record(c, v, z, k):
    lay = Matrix(((0, 0, 1, BACK + 0.012), (1, 0, 0, v), (0, 1, 0, z), (0, 0, 0, 1)))
    plate(rounded(0.42, 0.42, 0.006), 0.024, lay, c["black"], bevel=0.003)
    disc = lathe([(0, 0), (0.150, 0), (0.151, 0.002), (0.150, 0.004), (0, 0.004)], (0, 0, 0), c["gold"], segments=72)
    disc.matrix_world = lay @ Matrix.Translation((0, 0, 0.013))
    lathe([(0, 0), (0.050, 0), (0.050, 0.001), (0, 0.001)], (0, 0, 0), c["bands"][(k * 2 + int(z * 3)) % 5], segments=40).matrix_world = lay @ Matrix.Translation((0, 0, 0.0172))


def costumes(c):
    """Three outfits for tonight on a lit plinth, and skates to go with any of them."""
    (v0, v1), deep, top = PLINTH["v"], PLINTH["deep"], PLINTH["top"]
    span(BACK, v0, 0.0, BACK + deep, v1, top - 0.012, c["black"], bevel=0.01)
    span(BACK, v0 - 0.01, top - 0.012, BACK + deep + 0.01, v1 + 0.01, top, c["gold"], bevel=0.004)
    tube([(BACK + 0.02, v0 - 0.012, 0.03), (BACK + deep + 0.014, v0 - 0.012, 0.03), (BACK + deep + 0.014, v1 + 0.012, 0.03), (BACK + 0.02, v1 + 0.012, 0.03)], 0.009, c["strip"], smooth_path=False, resolution=3)
    facing = Matrix.Rotation(math.pi / 2, 4, "Z")
    u = BACK + 0.36
    suit = material("whitesuit", image="whitesuit", rough=0.62)
    looks = ((1.32, "suit", 1.10, 0.23, suit, True), (2.00, "dress", 0.0104, 0.10, c["sequin"], False), (2.66, "minidress", 0.115, 0.62, c["ruby"], False))
    for v, name, scale, lift, cloth, own in looks:
        pieces = borrowed(name, Matrix.Translation((u, v, 0)) @ facing @ Matrix.Diagonal((scale, scale, scale, 1)), paint=cloth, own_uv=own, ratio=0.45 if name != "suit" else 1)
        low, high = bounds(pieces)
        shift = Matrix.Translation((u - (low.x + high.x) / 2, v - (low.y + high.y) / 2, top + lift - low.z))
        for obj in pieces:
            obj.matrix_world = shift @ obj.matrix_world
        height = high.z - low.z + top + lift
        stand(c, u, v, top, height, name)
    skates = borrowed("quads", Matrix.Translation((0, 0, 0)) @ Matrix.Rotation(math.radians(64), 4, "Z") @ Matrix.Diagonal((0.034, 0.034, 0.034, 1)))
    low, high = bounds(skates)
    for obj in skates:
        obj.matrix_world = Matrix.Translation((BACK + deep + 0.30 - (low.x + high.x) / 2, 3.28 - (low.y + high.y) / 2, 0.02 - low.z)) @ obj.matrix_world
    collider(BACK, v0, BACK + deep, v1)


def stand(c, u, v, floor, height, name):
    lathe([(0, 0), (0.13, 0), (0.132, 0.006), (0.02, 0.018), (0.011, 0.03), (0.011, height - floor - 0.25), (0, height - floor - 0.25)], (u, v, floor), c["chrome"], segments=40)
    if name == "suit":
        profile, back = [(0, -0.10), (0.058, -0.10), (0.056, -0.02), (0.050, 0.035), (0.030, 0.045)], 0.0
    else:
        profile, back = [(0.02, -0.62), (0.115, -0.50), (0.100, -0.34), (0.128, -0.17), (0.120, -0.06), (0.062, 0.015), (0.050, 0.06), (0.047, 0.11), (0.03, 0.12)], 0.0
    body = lathe(profile, (u + back, v, height), c["black"], segments=48, scale=(0.72 if name != "suit" else 1, 1.0, 1))
    lathe([(0.032, 0), (0.034, 0.006), (0.02, 0.018), (0.014, 0.04), (0.022, 0.058), (0.010, 0.075), (0, 0.078)], (u + back, v, height + profile[-1][1]), c["gold"], segments=32)
    return body


def greenery(c):
    """Each plant comes up through the middle of its pot and leans out of its corner into the room."""
    for asset, only, at, way, tall in (("pachira_aquatica_01", ("bark_b", "leaves_b"), (0.77, 4.55, 0.0), (1, -1), 1.45), ("calathea_orbifolia_01", ("01_a",), (6.88, 4.50, 0.0), (-0.6, -1), 0.80)):
        leaves = scanned(asset, (0, 0, 0), only=only)
        bpy.context.view_layer.update()
        low, high = bounds(leaves)
        points = [obj.matrix_world @ v.co for obj in leaves for v in obj.data.vertices]
        roots = [p for p in points if p.z < low.z + 0.05 * (high.z - low.z)]
        root = sum(roots, Vector()) / len(roots)
        crown = sum(points, Vector()) / len(points) - root
        turn = math.atan2(way[1], way[0]) - math.atan2(crown.y, crown.x)
        grow = tall / (high.z - low.z)
        for obj in leaves:
            obj.matrix_world = Matrix.Translation((at[0], at[1], 0.31)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(grow, 4) @ Matrix.Translation((-root.x, -root.y, -low.z)) @ obj.matrix_world
        lathe([(0, 0), (0.17, 0), (0.18, 0.008), (0.215, 0.34), (0.22, 0.352), (0.21, 0.355), (0.20, 0.335), (0.196, 0.30), (0.0, 0.30)], at, c["gold"], segments=56)
        lathe([(0.201, 0.318), (0.10, 0.324), (0, 0.330)], at, material("discosoil", (0.022, 0.014, 0.009), 1.0), segments=40)
        collider(at[0] - 0.25, at[1] - 0.25, at[0] + 0.25, at[1] + 0.25)


def lay_out():
    c = stuff()
    build(c)
    bed(c), shell_headboard(c), nightstands(c), sofa(c), tables(c), ball_chair(c), bar(c), costumes(c), greenery(c)
    return [*booth(c), *speakers(c), inner_leaf(c)], DECK_HUBS
