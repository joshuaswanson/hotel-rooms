"""What fills heaven's suite: a bed between golden wings, a harp, a table laid for one more, and wings to borrow."""

import numpy as np
from disco_house import facing, surface
from heaven_house import RING, SIDE, build, scroll, stuff
from heaven_plan import *
from kit import *

HEAVEN = ROOT / "assets" / "heaven"
BED_LONG, BED_WIDE = 2.12, 2.05


def borrowed(name, matrix, only=None, ratio=1.0, paint=None, own_uv=True):
    """A piece brought in from elsewhere. `paint` is a material, or a function that picks one for each part."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(HEAVEN / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kept = []
    for obj in fresh:
        if obj.type == "MESH" and len(obj.data.polygons) and (not only or only(obj)):
            world = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = matrix @ world
            chosen = paint(obj) if callable(paint) else paint
            obj["keep_uv"], obj["scan"] = own_uv, True
            if ratio < 1:
                obj.modifiers.new("decimate", "DECIMATE").ratio = ratio
            for slot in obj.material_slots:
                if chosen:
                    slot.material = chosen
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


def footing(pieces, low, high):
    """The outline of what a piece rests on, whatever it holds out above that."""
    bpy.context.view_layer.update()
    soles = [spot for obj in pieces for v in obj.data.vertices if (spot := obj.matrix_world @ v.co).z < low.z + 0.04 * (high.z - low.z)]
    return [Vector([f(p[k] for p in soles) for k in range(3)]) for f in (min, max)]


def stood(name, at, tall, turn=0.0, on_base=False, **options):
    """A borrowed piece made `tall` and set down with its middle, or that of its base, on `at`."""
    lay = Matrix.Rotation(math.radians(turn), 4, "Z") @ options.pop("lay", Matrix())
    pieces = borrowed(name, lay, **options)
    low, high = bounds(pieces)
    grow = tall / (high.z - low.z)
    if on_base:
        low, high = footing(pieces, low, high)
    shift = Matrix.Translation(at) @ Matrix.Scale(grow, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for obj in pieces:
        obj.matrix_world = shift @ obj.matrix_world
    bpy.context.view_layer.update()
    return pieces


def statue(c):
    return material("statuary", (0.86, 0.845, 0.815), 0.42)


def wing(sign, base, span_, tall, mat, forward=0.0, lay=None):
    """A spread wing of laid feathers: long primaries at its end, shorter rows over them."""
    pieces = []
    bone = lambda t: Vector((0.10 * math.sin(t * 2.6) * span_, sign * span_ * (0.94 * t), tall * (0.62 * math.sin(min(t * 1.9, 1.75)) + 0.30 * t**2.4)))
    rng = random.Random(3)
    for tier, (count, long0, long1, wide, lift, start) in enumerate(((22, 0.46, 0.98, 0.120, 0.0, 0.02), (24, 0.30, 0.60, 0.105, 0.016, 0.02), (26, 0.18, 0.36, 0.090, 0.030, 0.0), (28, 0.10, 0.20, 0.075, 0.042, 0.0))):
        for k in range(count):
            t = start + (1 - start) * k / (count - 1)
            root = bone(t)
            sweep = math.radians(96 - 84 * t**1.25 + rng.uniform(-1.5, 1.5))
            way = Vector((0, sign * math.cos(sweep), -math.sin(sweep)))
            if t > 0.7:
                way = (way + Vector((0, 0, 1)) * (t - 0.7) * 1.7).normalized()
            pieces.append(feather(root + Vector((lift * 1.2 + 0.004 * (k % 2), 0, 0)), way, (long0 + (long1 - long0) * math.sin(min(1, t * 1.15) * math.pi / 2)) * tall * 0.72, wide * tall * 0.62, mat, sign, 0.10 + 0.05 * rng.random()))
    arm = [bone(t) + Vector((0.030, 0, 0.0)) for t in np.linspace(0, 1, 16)]
    pieces.append(tube(arm, 0.030 * tall, mat, resolution=4, name="arm"))
    for obj in pieces:
        obj.matrix_world = Matrix.Translation(base) @ (lay or Matrix()) @ obj.matrix_world
    return pieces


def feather(root, way, long, wide, mat, sign, cup):
    """One feather with its quill, lying in the plane across the hall and cupped toward the front."""
    side = Vector((1, 0, 0)).cross(way).normalized()
    front = Vector((1, 0, 0))
    rows, m, n = [], 9, 6
    for j in range(m + 1):
        t = j / m
        half = wide / 2 * (min(1, 0.35 + 2.6 * t) if t < 0.3 else 1) * math.sqrt(max(0.0, 1 - max(0, (t - 0.62) / 0.385) ** 2.2))
        middle = root + way * long * t + front * (cup * long * (t * t - 0.55 * t))
        rows.append([middle + side * half * s + front * (-0.16 * half * s * s) for s in np.linspace(-1, 1, n + 1)])
    obj = surface("feather", rows, mat, 80)
    obj.modifiers.new("thick", "SOLIDIFY").thickness = 0.0035
    return obj


def bed(c):
    u, v = BED
    z = FLOOR
    foot, head = u - BED_LONG / 2, u + BED_LONG / 2
    lathe([(0, 0), (1.62, 0), (1.62, 0.09), (1.60, 0.11), (0, 0.11)], (u + 0.05, v, z), c["marble"], segments=96, name="dais")
    torus(1.615, 0.010, (u + 0.05, v, z + 0.075), c["gold"], segments=96, sides=8)
    z += 0.11
    for a in (foot + 0.10, head - 0.10):
        for b in (-BED_WIDE / 2 + 0.10, BED_WIDE / 2 - 0.10):
            lathe([(0, 0), (0.035, 0), (0.05, 0.03), (0.035, 0.06), (0.055, 0.12), (0.06, 0.16), (0, 0.16)], (a, v + b, z), c["gold"], segments=24)
    span(foot, v - BED_WIDE / 2, z + 0.15, head, v + BED_WIDE / 2, z + 0.27, c["leaf"], bevel=0.03)
    for b in (-1, 1):
        for k in range(7):
            scroll((foot + 0.2 + 0.29 * k, v + b * (BED_WIDE / 2 + 0.006), z + 0.21), (1, 0, 0), (0, 0, 1), 0.045, 1.6, 0.0065, c["gold"], sense=1 if k % 2 else -1)
    for k in range(7):
        scroll((foot - 0.006, v + 0.28 * (k - 3), z + 0.21), (0, 1, 0), (0, 0, 1), 0.045, 1.6, 0.0065, c["gold"], sense=1 if k % 2 else -1)
    mattress = cushion((BED_LONG - 0.06, BED_WIDE - 0.06, 0.30), (u, v, z + 0.41), c["linen"], puff=0.10, wrinkle=0.004, resolution=26, seed=5, name="mattress")
    topper = cushion((BED_LONG - 0.02, BED_WIDE - 0.02, 0.20), (u, v, z + 0.62), c["silk"], puff=0.55, wrinkle=0.014, resolution=30, seed=8, name="topper")
    top = z + 0.70
    down(c, (u - 0.32, v, top), (1.62, 2.30))
    drape(0.62, 2.34, (u - 0.72, v, top + 0.36), [mattress, topper, *DOWN], c["goldsilk"], frames=44, resolution=0.032, thickness=0.012, wrinkle=0.05, name="throw")
    headboard(c, (head + 0.05, v, z))
    block = lambda *corners: span(*corners, c["linen"], bevel=0, name="standin")
    behind = [mattress, topper, *DOWN, block(head - 0.02, v - BED_WIDE / 2, z, head + 0.02, v + BED_WIDE / 2, z + 1.5)]
    for k, (x, y, size, mat, turn, lean) in enumerate((
        (0.86, 0.50, (0.86, 0.60, 0.26), "linen", 4, 62), (0.86, -0.50, (0.86, 0.60, 0.26), "linen", -4, 62),
        (0.66, 0.53, (0.80, 0.54, 0.24), "silk", 7, 50), (0.66, -0.53, (0.80, 0.54, 0.24), "silk", -6, 50),
        (0.42, 0.27, (0.46, 0.38, 0.17), "goldsilk", 12, 54), (0.43, -0.28, (0.46, 0.38, 0.17), "goldsilk", -10, 54),
    )):
        obj = pillow(size, (0, 0, 0), c[mat], seed=k + 11)
        obj.matrix_world = Matrix.Translation((u + x - 0.25, v + y, top + size[1] * 0.46)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
        lean_back(obj, behind)
        behind.append(obj)
    bpy.data.objects.remove(behind[2 + len(DOWN)])
    collider(foot - 0.05, v - BED_WIDE / 2 - 0.05, head + 0.25, v + BED_WIDE / 2 + 0.05)


DOWN = []


def down(c, at, size):
    """A comforter so full that it lies on the bed like weather."""
    wide, tall = size
    nx, ny = 90, 128
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            a, b = i / nx * 2 - 1, j / ny * 2 - 1
            x, y = a * wide / 2, b * tall / 2
            rim = (max(0, 1 - abs(a) ** 6) * max(0, 1 - abs(b) ** 9)) ** 0.42
            heap = 0
            for scale, high in ((2.1, 0.12), (4.4, 0.07), (9.5, 0.028)):
                heap += high * (1 - 1.6 * abs(noise.noise(Vector((x * scale + 3.1, y * scale, 5.5 * scale)))))
            over = max(0, abs(y) - (BED_WIDE / 2 - 0.02))
            z = rim * (0.10 + heap) - 1.9 * over
            row.append((at[0] + x + 0.02 * noise.noise(Vector((y * 3, x * 3, 2))), at[1] + y - math.copysign(over * 0.72, y) * 1.0, at[2] + z))
        rows.append(row)
    top = facing(surface("down", rows, c["linen"], 180), (at[0], at[1], at[2] + 9))
    DOWN.append(top)


def headboard(c, at):
    """Two gilded wings rising behind the pillows from a pearl."""
    u, v, z = at
    span(u, v - 0.96, z, u + 0.09, v + 0.96, z + 1.02, c["leaf"], bevel=0.03)
    lay = Matrix(((0, 0, -1, u - 0.004), (-1, 0, 0, v), (0, 1, 0, z + 0.62), (0, 0, 0, 1)))
    quilt(1.70, 0.72, lay, c["silk"], cell=0.17, depth=0.04, per_cell=7)
    for sign in (-1, 1):
        wing(sign, (u + 0.02, v + sign * 0.10, z + 1.00), 1.28, 1.05, c["gold"], lay=Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Diagonal((1, -1, 1, 1)))
    lay = Matrix(((0, 0, -1, u - 0.03), (-1, 0, 0, v), (0, 1, 0, z + 1.18), (0, 0, 0, 1)))
    plate([((0.34 if k % 2 == 0 else 0.15) * math.sin(k * math.pi / 16), (0.34 if k % 2 == 0 else 0.15) * math.cos(k * math.pi / 16)) for k in range(32)], 0.03, lay, c["gold"], bevel=0.004)
    sphere(0.12, (u - 0.05, v, z + 1.18), c["pearl"], segments=40)


def side_table(c, u, v, top, r=0.26, z=FLOOR):
    lathe([(0, 0), (r * 0.72, 0), (r * 0.74, 0.02), (r * 0.40, 0.05), (0.030, 0.11), (0.022, 0.20), (0.045, 0.30), (0.024, 0.38), (0.030, top - 0.12), (r * 0.5, top - 0.045), (0, top - 0.045)], (u, v, z), c["gold"], segments=48)
    lathe([(0, top - 0.035), (r - 0.012, top - 0.035), (r, top - 0.018), (r - 0.010, top), (0, top)], (u, v, z), c["marble"], segments=64)
    torus(r - 0.003, 0.008, (u, v, z + top - 0.036), c["gold"], segments=64, sides=8)
    collider(u - r * 0.8, v - r * 0.8, u + r * 0.8, v + r * 0.8)


FLAMES = []


def candles(c, at, tall=0.52, turn=0.0):
    pieces = stood("candelabra", at, tall, turn, only=lambda o: "fire" not in o.name, paint=lambda o: c["gold"] if "stand" in o.data.materials[0].name else material("heavenwax", (0.93, 0.88, 0.78), 0.45), ratio=0.5)
    wax = [o for o in pieces if o.data.materials[0].name == "heavenwax"]
    points = [o.matrix_world @ p.co for o in wax for p in o.data.vertices]
    tops = []
    for p in sorted(points, key=lambda p: -p.z):
        if all((p.xy - q.xy).length > 0.05 for q in tops):
            tops.append(p)
        if len(tops) == 3:
            break
    for p in tops:
        near = [q for q in points if (q.xy - p.xy).length < 0.04]
        FLAMES.append((sum(q.x for q in near) / len(near), sum(q.y for q in near) / len(near), max(q.z for q in near) + 0.012))


def coupe(c, at):
    lathe([(0, 0.002), (0.036, 0.003), (0.036, 0.005), (0.005, 0.010), (0.004, 0.090), (0.012, 0.100), (0.044, 0.118), (0.051, 0.143), (0.0495, 0.143), (0.043, 0.120), (0.010, 0.103), (0, 0.102)], at, c["clear"], segments=40)
    lathe([(0, 0.108), (0.036, 0.119), (0.0455, 0.131), (0, 0.131)], at, material("champagne", (0.95, 0.72, 0.30), 0.05, coat=1.0), segments=40)


def sitting(c):
    pick = lambda o: c["leaf"] if o.name.split(".")[0] in ("Object_3", "Object_6", "Object_7") else c["silk"]
    spot = (12.55, 3.55, FLOOR)
    parts = stood("sofa", spot, 1.12, turn=20, paint=pick, own_uv=False)
    low, high = bounds(parts)
    collider(low.x, low.y, high.x, high.y)
    for x, y, turn, mat in ((-0.55, 0.05, 28, "goldsilk"), (0.52, -0.1, -20, "linen")):
        obj = pillow((0.44, 0.44, 0.17), (0, 0, 0), c[mat], seed=int(turn) + 60)
        obj.matrix_world = Matrix.Translation((spot[0] + x, spot[1] + y, FLOOR + 0.72)) @ Matrix.Rotation(math.radians(20 + turn), 4, "Z") @ Matrix.Rotation(math.radians(68), 4, "X")
        lean_back(obj, parts)
    u, v, top = 12.25, 2.20, 0.46
    side_table(c, u, v, top, 0.46)
    z = FLOOR + top
    stood("fruit", (u - 0.10, v + 0.08, z - 0.002), 0.155, turn=40, ratio=0.35)
    for x, y in ((0.24, 0.10), (0.16, -0.20)):
        coupe(c, (u + x, v + y, z))
    lathe([(0, 0.004), (0.070, 0.004), (0.078, 0.01), (0.100, 0.185), (0.108, 0.192), (0.100, 0.195), (0.094, 0.186), (0.074, 0.02), (0, 0.02)], (u + 0.02, v + 0.34, z), c["gold"], segments=48)
    r, h, tilt = 0.042, 0.31, (12, 9, 0)
    at = (u + 0.015, v + 0.335, z + 0.05)
    lathe([(0, 0), (r * 0.94, 0), (r, 0.008), (r, h * 0.56), (r * 0.86, h * 0.64), (r * 0.40, h * 0.76), (r * 0.34, h * 0.80), (r * 0.34, h * 0.97), (0, h * 0.97)], at, c["pearl"], rot=tilt, segments=32)
    lathe([(r * 0.37, h * 0.78), (r * 0.41, h * 0.79), (r * 0.42, h), (0, h * 1.01)], at, c["gold"], rot=tilt, segments=24)
    rng = random.Random(5)
    ice = material("heavenice", (0.84, 0.90, 0.94), 0.12, coat=0.5)
    for _ in range(22):
        t, q = rng.uniform(0, math.tau), 0.072 * math.sqrt(rng.random())
        box((0.028, 0.028, 0.024), (u + 0.02 + q * math.cos(t), v + 0.34 + q * math.sin(t), z + 0.165 + rng.uniform(0, 0.02)), ice, rot=[rng.uniform(0, 90) for _ in range(3)], bevel=0.005)


STRINGS = []


def harp(c):
    """A concert harp in gold leaf. Its strings are drawn live, so that they can ring."""
    turn, at = 68, Vector((10.75, -2.85, FLOOR))
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((-0.22, -0.15, -0.55))
    pieces = borrowed("harp", lay, only=lambda o: o.name.split(".")[0] in ("Object_3", "Object_4", "Object_6", "Object_7"), paint=lambda o: c["gold"] if o.name.startswith(("Object_7", "Object_6")) else c["leaf"], own_uv=False, ratio=0.6)
    inverse = lay.inverted()
    for obj in pieces:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        world = inverse @ obj.matrix_world
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (world @ v.co).y < -1.0], context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
    count = 34
    for k in range(count):
        t = k / (count - 1)
        y = -0.075 + 0.60 * t
        low = max(0.80, 0.80 + (y - 0.06) * 2.12)
        high = 2.165 - 0.52 * math.sin(max(0, (y + 0.02)) * 2.6) + (0.75 * max(0, y - 0.36))
        STRINGS.append([tuple(lay @ Vector((0.235, y, low))), tuple(lay @ Vector((0.235, y, high)))])
    collider(at.x - 0.35, at.y - 0.40, at.x + 0.40, at.y + 0.45)
    stool = at + Vector((-0.55, 0.95, 0))
    lathe([(0, 0.44), (0.20, 0.44), (0.215, 0.46), (0.215, 0.49), (0.19, 0.545), (0.10, 0.565), (0, 0.567)], stool, c["silk"], segments=48)
    torus(0.215, 0.012, stool + Vector((0, 0, 0.445)), c["gold"], segments=48, sides=8)
    for k in range(4):
        a = (k + 0.5) / 4 * math.tau
        tube([stool + Vector((0.17 * math.cos(a), 0.17 * math.sin(a), 0.44)), stool + Vector((0.20 * math.cos(a), 0.20 * math.sin(a), 0.30)), stool + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.14)), stool + Vector((0.21 * math.cos(a), 0.21 * math.sin(a), 0.012))], 0.014, c["gold"], resolution=3)
    collider(stool.x - 0.2, stool.y - 0.2, stool.x + 0.2, stool.y + 0.2)


def vanity(c):
    """A looking glass standing between two columns, with a basin under it."""
    a = math.radians(60)
    mats = {"1D_MAINWHITE": c["pearl"], "1D_METAL": c["gold"], "1D_MIRROR": material("heavenmirror", (0.93, 0.94, 0.95), 0.02, 1.0)}
    at = (CENTRE[0] + 4.55 * math.cos(a), 4.55 * math.sin(a), FLOOR)
    parts = stood("console", at, 2.35, turn=math.degrees(a) - 90, only=lambda o: not o.data.materials[0].name.startswith(("1D_Wall", "1D_Floor")) and o.name != "1D_field_0", paint=lambda o: mats[o.data.materials[0].name.split(".")[0]], own_uv=False, ratio=0.45)
    low, high = bounds(parts)
    collider(low.x + 0.1, low.y + 0.1, high.x - 0.1, high.y - 0.1)
    return parts


def birds(c):
    rng = random.Random(7)
    z = FLOOR + TALL + 0.86

    def feathered(o):
        """Without the slab it was photographed on, which is all of it that is darker than its feathers and lies under its feet."""
        if o.name.split(".")[0] == "Object_2":
            return False
        bm = bmesh.new()
        bm.from_mesh(o.data)
        base = min((o.matrix_world @ v.co).z for v in bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (o.matrix_world @ v.co).z < base + 47.5], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
        return True

    for k, a in enumerate((2.36, 2.52, 3.32, 4.05, 0.62, 1.1)):
        stood("dove", (CENTRE[0] + (RING + 0.33) * math.cos(a), (RING + 0.33) * math.sin(a), z - 0.005), 0.27, turn=math.degrees(a) + 90 + rng.uniform(-60, 60), ratio=0.05, only=feathered)
    for at, turn in (((11.56, 8.60, 0.45), 200), ((4.75, -1.68, 3.84), 30)):
        stood("dove", at, 0.27, turn=turn, ratio=0.10, only=feathered)
    white_peacock()


def white_peacock():
    parts = stood("peacock", (9.70, 2.10, FLOOR), 1.05, turn=152)
    for obj in parts:
        for slot in obj.material_slots:
            mat = slot.material
            if mat.get("bleached"):
                continue
            mat["bleached"] = True
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            bsdf = nodes["Principled BSDF"]
            for name, value in (("Metallic", 0.0), ("Normal", None), ("Roughness", 0.6)):
                for link in list(bsdf.inputs[name].links):
                    links.remove(link)
                if value is not None:
                    bsdf.inputs[name].default_value = value
            for node in nodes:
                if node.type == "TEX_IMAGE" and any(l.to_socket.name in ("Base Color", "A", "Color", "Color1") for l in node.outputs["Color"].links):
                    whiten(node)
    collider(9.4, 1.8, 10.0, 2.4)


def whiten(node):
    image = node.image
    wide, tall = image.size
    pixels = np.empty(wide * tall * 4, np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(-1, 4)
    tone = pixels[:, :3].mean(1)
    tone = np.clip(0.70 + 0.42 * tone**0.6, 0, 0.93)
    fresh = bpy.data.images.new(f"white_{image.name}", wide, tall, alpha=True)
    fresh.colorspace_settings.name = image.colorspace_settings.name
    fresh.pixels.foreach_set(np.stack([tone, tone * 0.985, tone * 0.955, pixels[:, 3]], 1).astype(np.float32).ravel())
    fresh.pack()
    node.image = fresh


def book(c):
    """Open on a stand before the gates, clear of their swing."""
    u, v = 4.0, -1.14
    lathe([(0, 0), (0.24, 0), (0.25, 0.03), (0.16, 0.08), (0.075, 0.13), (0.065, 0.30), (0.085, 0.36), (0.060, 0.42), (0.065, 0.92), (0.12, 1.00), (0, 1.00)], (u, v, 0), c["marble"], segments=48)
    torus(0.074, 0.012, (u, v, 0.36), c["gold"], segments=40, sides=8)
    lay = Matrix.Translation((u, v, 1.06)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(28), 4, "X")
    box((0.74, 0.52, 0.03), (0, 0, 0), c["leaf"], bevel=0.008).matrix_world = lay
    box((0.74, 0.03, 0.05), (0, 0, 0), c["leaf"], bevel=0.008).matrix_world = lay @ Matrix.Translation((0, -0.25, 0.02))
    cover = material("heavenleather", (0.055, 0.105, 0.26), 0.42)
    box((0.68, 0.45, 0.008), (0, 0, 0), cover, bevel=0.003).matrix_world = lay @ Matrix.Translation((0, 0, 0.020))
    paper = material("heavenpaper", (0.90, 0.86, 0.77), 0.8)
    for side in (0, 1):
        s = 1 if side else -1
        arc = lambda t: (s * (0.004 + 0.315 * t), 0.024 + 0.030 * math.sin(math.pi * min(1, 0.12 + t * 0.88)) ** 0.7 * (1 - 0.35 * t))
        rows = [[lay @ Vector((arc(t)[0], y, arc(t)[1] + 0.002)) for t in np.linspace(0, 1, 13)] for y in (-0.21, 0.21)]
        points = [p for row in rows for p in row]
        faces = [(i, i + 1, i + 14, i + 13) if s > 0 else (i + 1, i, i + 13, i + 14) for i in range(12)]
        uvs = [((t if s > 0 else 1 - t), y) for y in (0, 1) for t in np.linspace(0, 1, 13)]
        mesh_object(f"page_{side}", points, faces, uvs, material(f"ledger{side}", image=f"ledger{side}", rough=0.75))
        for y in (-0.21, 0.21):
            edge = [(arc(t)[0], arc(t)[1]) for t in np.linspace(0, 1, 13)]
            rim = [lay @ Vector((x, y, z)) for x, z in edge] + [lay @ Vector((x, y, 0.024)) for x, _ in edge]
            faces = [(i, i + 1, i + 14, i + 13) for i in range(12)]
            mesh_object("pages", rim, faces, [(0, 0)] * 26, paper)
        x, z = arc(1)
        mesh_object("pages", [lay @ Vector(p) for p in ((x, -0.21, z), (x, 0.21, z), (x, 0.21, 0.024), (x, -0.21, 0.024))], [(0, 1, 2, 3)], [(0, 0)] * 4, paper)
    collider(u - 0.28, v - 0.32, u + 0.28, v + 0.32)


def towels(c):
    u, v = BATH[0] - 1.62, BATH[1] - 1.55
    for k in range(3):
        cushion((0.42, 0.29, 0.095), (u + 0.012 * k, v, 0.49 + 0.070 * k), c["linen"], rot=(0, 0, 45 + 3 * k), puff=0.6, wrinkle=0.010, resolution=26, seed=k + 80)
    candles(c, (BATH[0] + 1.62, BATH[1] - 1.55, 0.45), 0.46, 30)


def fountain(c):
    """Cherubs hold up a brimming shell in the middle of the bath."""
    u, v = BATH
    lathe([(0, -0.32), (0.55, -0.32), (0.56, 0.18), (0.50, 0.24), (0, 0.24)], (u, v, 0), c["marble"], segments=64)
    stood("vase", (u, v, 0.235), 1.30, turn=20, paint=statue(c), own_uv=False, ratio=0.5, only=lambda o: len(o.data.polygons) > 1000)


def wing_stand(c):
    """The wings hang from a gilded tree at the edge of the stage, with room to walk past."""
    u, v = LANDING[0] - 1.12, LANDING[1] + 0.35
    lathe([(0, 0), (0.24, 0), (0.25, 0.02), (0.12, 0.05), (0.030, 0.12), (0.022, 0.30), (0.036, 0.42), (0.020, 0.52), (0.020, 1.66), (0.034, 1.70), (0, 1.74)], (u, v, 0), c["gold"], segments=40)
    sphere(0.055, (u, v, 1.79), c["pearl"], segments=28)
    turn = 118
    lay = Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((-u, -v, 0))
    for s in (-1, 1):
        for obj in (tube([(u, v, 1.46), (u, v + s * 0.12, 1.52), (u, v + s * 0.22, 1.49)], 0.013, c["gold"], resolution=3), scroll((u, v + s * 0.235, 1.455), (0, s, 0), (0, 0, 1), 0.035, 1.5, 0.010, c["gold"], start=math.pi / 2, sense=-1)):
            obj.matrix_world = lay @ obj.matrix_world
    collider(u - 0.2, v - 0.2, u + 0.2, v + 0.2)
    white = material("plumage", (0.93, 0.915, 0.89), 0.62)
    made = []
    for sign in (-1, 1):
        pieces = wing(sign, (u + 0.03, v + sign * 0.075, 1.26), 1.12, 0.92, white)
        select_all(pieces)
        joined = bpy.context.view_layer.objects.active
        joined.name = joined.data.name = f"wing_{'left' if sign > 0 else 'right'}"
        joined.matrix_world = lay @ joined.matrix_world
        made.append(joined)
    return made


def select_all(pieces):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in pieces:
        if obj.modifiers:
            obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
            obj.modifiers.clear()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in pieces:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()


def angels(c):
    for (u, v), turn in zip(ANGELS, (90, 90)):
        span(u - 0.44, v - 0.44, -0.4, u + 0.44, v + 0.44, 0.10, c["marble"], bevel=0.02)
        span(u - 0.37, v - 0.37, 0.10, u + 0.37, v + 0.37, 0.78, c["marble"], bevel=0.012)
        span(u - 0.43, v - 0.43, 0.78, u + 0.43, v + 0.43, 0.86, c["marble"], bevel=0.02)
        for k in range(4):
            lay = Matrix.Translation((u, v, 0.44)) @ Matrix.Rotation(k * math.pi / 2, 4, "Z") @ Matrix.Translation((0.372, 0, 0)) @ SIDE
            plate(rounded(0.56, 0.50, 0.02), 0.014, lay, c["gold"], holes=(rounded(0.51, 0.45, 0.012),), bevel=0.003)
        mirrored = Matrix.Diagonal((-1, 1, 1, 1)) if v < 0 else Matrix()
        stood("angel", (u, v, 0.855), 2.55, turn=-90, lay=mirrored, on_base=True)
        collider(u - 0.44, v - 0.44, u + 0.44, v + 0.44)


def shrine(c):
    """Winged Victory, alone on a cloud of her own."""
    u, v, z = SHRINE
    for k, r in enumerate((3.4, 2.9, 2.4)):
        lathe([(0, -0.5), (r, -0.5), (r, 0.15 + 0.17 * k), (r - 0.02, 0.17 + 0.17 * k), (0, 0.17 + 0.17 * k)], (u, v, z - 0.35), c["marble"], segments=80)
    turn = 125
    square = Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((-u, -v, 0))
    for block in (span(u - 0.75, v - 0.75, z + 0.1, u + 0.75, v + 0.75, z + 1.25, c["marble"], bevel=0.03), span(u - 0.85, v - 0.85, z + 1.25, u + 0.85, v + 0.85, z + 1.38, c["marble"], bevel=0.03)):
        block.matrix_world = square @ block.matrix_world
    stood("nike3", (u, v, z + 1.38), 3.6, turn=turn, on_base=True, paint=statue(c), own_uv=False, ratio=0.42, only=lambda o: "Untextured" not in o.data.materials[0].name)
    for k in range(10):
        a = k / 10 * math.tau
        x, y = u + 3.05 * math.cos(a), v + 3.05 * math.sin(a)
        lathe([(0, -0.3), (0.045, -0.3), (0.05, 0.62), (0.075, 0.66), (0.05, 0.70), (0, 0.70)], (x, y, z), c["gold"], segments=24)
        sphere(0.10, (x, y, z + 0.80), c["pearl"], segments=24)


SWING = (22.6, 6.2, 0.62)


def swing(c):
    """A seat hung from nothing anyone can see."""
    u, v, z = SWING
    lay = Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(-28), 4, "Z") @ Matrix.Translation((-u, -v, 0))
    parts = [box((0.36, 0.86, 0.045), (u, v, z), c["pearl"], bevel=0.015, name="swingseat"), cushion((0.35, 0.80, 0.085), (u, v, z + 0.055), c["silk"], puff=0.45, resolution=16, seed=91)]
    for s in (-1, 1):
        parts.append(torus(0.03, 0.008, (u, v + s * 0.40, z + 0.045), c["gold"], rot=(90, 0, 0), segments=24, sides=8))
        parts.append(tube([(u, v + s * 0.40, z + 0.02), (u, v + s * 0.40, z + 2.6), (u, v + s * 0.40, z + 5.2)], 0.011, c["goldrope"], smooth_path=False, resolution=3))
        rng = random.Random(20 + s)
        for k in range(26):
            a, h = rng.uniform(0, math.tau), z + 0.35 + 2.9 * k / 26
            rose((u + 0.030 * math.cos(a), v + s * 0.40 + 0.030 * math.sin(a), h), rng.uniform(0.022, 0.036), a, c, parts)
    select_all(parts)
    joined = bpy.context.view_layer.objects.active
    joined.name = joined.data.name = "swing"
    joined.matrix_world = lay @ joined.matrix_world
    return joined


def rose(at, r, a, c, parts):
    way = Matrix.Translation(at) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.radians(70), 4, "Y")
    petal = material("whiterose", (0.93, 0.90, 0.86), 0.6)
    for ring, (count, reach, lift) in enumerate(((5, 1.0, 0.10), (4, 0.72, 0.42), (3, 0.42, 0.62))):
        for k in range(count):
            b = (k + 0.5 * ring) / count * math.tau
            rows = [[way @ (Matrix.Rotation(b, 3, "Z") @ Vector((r * reach * (0.15 + 0.85 * t) * math.cos(s * 0.75), r * reach * (0.15 + 0.85 * t) * math.sin(s * 0.75) * 1.05, r * (lift * t + 0.35 * t * t)))) for s in (-1, -0.5, 0, 0.5, 1)] for t in (0, 0.5, 0.85, 1)]
            parts.append(surface("petal", rows, petal, 180))


def lay_out():
    c = stuff()
    c["goldrope"] = material("goldrope", (0.80, 0.62, 0.34), 0.55)
    moving = build(c)
    bed(c), sitting(c), harp(c), vanity(c), book(c), angels(c), birds(c), fountain(c), towels(c), shrine(c)
    for s in (-1, 1):
        side_table(c, BED[0] + 0.86, s * 1.52, 0.62)
        candles(c, (BED[0] + 0.86, s * 1.52, FLOOR + 0.62), 0.50, 90)
    moving += [*wing_stand(c), swing(c)]
    return moving
