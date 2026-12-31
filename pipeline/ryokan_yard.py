"""The ryokan's garden, for Blender."""

import bmesh
import numpy as np
from kit import *
from kit import _link
from ryokan_plan import *

rng = random.Random(204)
CLIMB = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def paints():
    return {
        "moss": material("moss", scan="moss", tile=1.5, mapping="world", bump=1.2),
        "bed": material("pondbed", scan="ganges_river_pebbles", tile=1.1, mapping="world"),
        "granite": material("gardengranite", scan="granite_tile_03", tile=3.1, mapping="world", bump=0.6),
        "rough": material("lanternstone", scan="mossy_rock", tile=1.2, bump=1.0),
        "red": material("vermilion", (0.62, 0.062, 0.022), 0.42, coat=0.15),
        "black": material("blacklacquer", (0.012, 0.011, 0.012), 0.3, coat=0.3),
        "gold": material("shrinegold", (0.85, 0.55, 0.18), 0.32, 1),
        "wood": material("agedcedar", scan="agedcedar", tile=1.3, mapping="grain", bump=0.8),
        "cane": material("gardencane", (0.40, 0.33, 0.13), 0.45),
        "green": material("greencane", (0.15, 0.20, 0.045), 0.38),
        "tie": material("blackhemp", (0.02, 0.017, 0.015), 0.9),
        "felt": material("redfelt", (0.52, 0.018, 0.02), 0.95),
        "plaster": material("whiteplaster", scan="shikkui", tile=2.0, mapping="world"),
        "rope": material("shrinerope", (0.62, 0.50, 0.27), 0.85),
        "paper": material("shrinepaper", (0.85, 0.84, 0.8), 0.8),
    }


def sweep(lines, mat, sides, name, tile):
    """Tapering round limbs as one mesh; the scan runs along each."""
    vertices, faces, uvs = [], [], []
    for points, radii in lines:
        points, count = [Vector(p) for p in points], sides(max(radii))
        run, girth, spin = 0.0, max(1, round(math.tau * max(radii) / tile)), rng.random()
        side = None
        base = len(vertices)
        for k, (point, r) in enumerate(zip(points, radii)):
            ahead = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
            side = (side - ahead * side.dot(ahead)).normalized() if side else ahead.orthogonal().normalized()
            up = ahead.cross(side)
            run += (point - points[k - 1]).length if k else 0
            for j in range(count + 1):
                a = j / count * math.tau
                vertices.append(point + (side * math.cos(a) + up * math.sin(a)) * float(r))
                uvs.append((j / count * girth + spin, run / tile + spin))
        wide = count + 1
        for ring, point in ((0, points[0]), (len(points) - 1, points[-1])):
            tip = len(vertices)
            vertices.append(point)
            uvs.append((spin, spin))
            order = range(count) if ring else range(count - 1, -1, -1)
            faces += [(base + ring * wide + j + (0 if ring else 1), base + ring * wide + j + (1 if ring else 0), tip) for j in order]
        faces += [(base + k * wide + j, base + k * wide + j + 1, base + (k + 1) * wide + j + 1, base + (k + 1) * wide + j) for k in range(len(points) - 1) for j in range(count)]
    return mesh_object(name, vertices, faces, uvs, mat, 180)


class Stones:
    """Scanned mossy rocks, thinned out once and then set down wherever one is wanted."""

    def __init__(self):
        self.kinds = []
        for obj in scanned("rock_moss_set_02", (0, 0, 0), ratio=0.4):
            bpy.context.view_layer.update()
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            mesh.transform(obj.matrix_world)
            corners = np.array([v.co for v in mesh.vertices])
            low, high = corners.min(0), corners.max(0)
            mesh.transform(Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])))
            self.kinds.append((mesh, high - low))
            bpy.data.objects.remove(obj)

    def set(self, at, size, turn=0.0, kind=None, sink=0.25, squash=1.0, top=None):
        """`size` is the width of the rock across its longer side; `top` stretches it to end at that height."""
        mesh, extent = self.kinds[rng.randrange(len(self.kinds)) if kind is None else kind]
        scale = size / max(extent[:2])
        if top is not None:
            squash = (top - at[2]) / (extent[2] * scale * (1 - sink))
        obj = bpy.data.objects.new("rock", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = place((at[0], at[1], at[2] - sink * extent[2] * scale * squash), (0, 0, turn), (scale, scale, scale * squash))
        obj["keep_uv"] = obj["scan"] = True


def flagstone(u, v, r, top, mat, thick=0.1, stretch=1.25):
    turn, wobble = rng.uniform(0, math.tau), [rng.uniform(-0.1, 0.1) for _ in range(5)]
    outline = []
    for k in range(40):
        a = k / 40 * math.tau
        reach = r * (1 + sum(w * math.cos((i + 2) * a + i) for i, w in enumerate(wobble)))
        outline.append((reach * stretch * math.cos(a), reach / stretch * math.sin(a)))
    return plate(outline, thick, Matrix.Translation((u, v, top - thick / 2)) @ Matrix.Rotation(turn, 4, "Z"), mat, bevel=0.018)


def land(grove, m):
    us, vs = np.linspace(6.1, 27, 176), np.linspace(-16, 16, 268)
    points = [Vector((u, v, grove.ground(u, v))) for v in vs for u in us]
    wide = len(us)
    kinds = {"moss": [], "bed": []}
    for j in range(len(vs) - 1):
        for i in range(wide - 1):
            u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            wet = float(pond_edge(u, v)) < 0.02 or float(bath_edge(u, v)) < 0.1
            a = j * wide + i
            kinds["bed" if wet else "moss"].append((a, a + 1, a + wide + 1, a + wide))
    for name, faces in kinds.items():
        used = sorted({i for f in faces for i in f})
        again = {old: new for new, old in enumerate(used)}
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([points[i] for i in used], [], [tuple(again[i] for i in f) for f in faces])
        _link(name, mesh, Matrix(), m[name], 180)


def raked(stones, m):
    (u0, v0), (wide, long) = GRAVEL, RAKED["size"]
    top = SOIL + 0.012
    corners = [(u0, v0), (u0 + wide, v0), (u0 + wide, v0 + long), (u0, v0 + long)]
    mesh_object("raked", [(u, v, top) for u, v in corners], [(0, 1, 2, 3)], [((u - u0) / wide, 1 - (v - v0) / long) for u, v in corners], material("rakedgravel", scan="rakedgravel", bump=1.4), None)
    for (x, y, r), kind, tall in zip(RAKED["stones"], (4, 6, 0), (1.35, 0.9, 0.8)):
        flagstone(u0 + x, v0 + y, r * 0.92, top + 0.03, m["moss"], 0.08, 1.08)
        stones.set((u0 + x, v0 + y, top), r * 1.35, 40 * y, kind, 0.12, tall)
    for a, b in zip(corners, corners[1:] + corners[:1]):
        count = round(math.dist(a, b) / 0.45)
        for k in range(count):
            t = (k + 0.5) / count
            at = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, SOIL - 0.02)
            box((0.445 if a[1] == b[1] else 0.11, 0.11 if a[1] == b[1] else 0.445, 0.13), at, m["granite"], bevel=0.012)


def rim(edge, centre, count, size, stones, grove, skip=lambda u, v: False, lift=0.0, off=0.02):
    """Rocks shoulder to shoulder round a pool."""
    for k in range(count):
        a = k / count * math.tau + rng.uniform(-0.04, 0.04)
        r = 0.4
        while float(edge(centre[0] + r * math.cos(a), centre[1] + r * math.sin(a))) < off:
            r += 0.02
        u, v = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)
        if not skip(u, v):
            stones.set((u, v, max(grove.ground(u, v), SOIL - 0.35) + lift), size * rng.uniform(0.75, 1.3), rng.uniform(0, 360), None, 0.3, rng.uniform(0.7, 1.05))


def bridge(m):
    (u0, v0), (u1, v1), _, wide = BRIDGE
    long, turn = math.hypot(u1 - u0, v1 - v0), math.degrees(math.atan2(v1 - v0, u1 - u0))
    frame = Matrix.Translation((u0, v0, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    height = lambda t: bridge_height(t)
    tilt = lambda t: math.degrees(math.atan2(height(t + 0.01) - height(t - 0.01), 0.02 * long))
    deck = 38
    for k in range(deck):
        t = (k + 0.5) / deck
        plank = box((long / deck * 1.03 - 0.006, wide + 0.16, 0.035), (0, 0, 0), m["red"], bevel=0.006)
        plank.matrix_world = frame @ place((t * long, 0, height(t) - 0.0175), (0, -tilt(t), 0))
    curve = lambda side, lift, a=0.0, b=1.0: [frame @ Vector((t * long, side, height(t) + lift)) for t in np.linspace(a, b, 29)]
    for side in (-1, 1):
        y = side * (wide / 2 + 0.03)
        for lift, tall, thick in ((-0.13, 0.17, 0.1), (0.46, 0.05, 0.045), (0.72, 0.075, 0.075), (0.16, 0.04, 0.04)):
            path = curve(y, lift)
            across = (frame.to_3x3() @ Vector((0, 1, 0))) * thick / 2
            vertices = [p + s * across + Vector((0, 0, z * tall / 2)) for p in path for s, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            faces = [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(28) for i in range(4)] + [(0, 3, 2, 1), (112, 113, 114, 115)]
            mesh = bpy.data.meshes.new("rail")
            mesh.from_pydata(vertices, [], faces)
            rail = _link("rail", mesh, Matrix(), m["red"], 30)
            rail.modifiers.new("soft", "BEVEL").width = 0.008
        for k in range(7):
            t = 0.012 + 0.976 * k / 6
            big = k in (0, 6)
            foot = frame @ Vector((t * long, y, height(t)))
            low, high = (-0.42, 0.9) if big else (-0.14, 0.79)
            cylinder(0.062 if big else 0.042, high - low, foot + Vector((0, 0, (high + low) / 2)), m["red"], segments=20)
            cap = [(0, 0), (0.07, 0), (0.07, 0.03), (0.05, 0.045), (0.05, 0.075), (0.066, 0.1), (0.064, 0.14), (0.04, 0.18), (0.012, 0.215), (0, 0.23)]
            lathe([(r * (1 if big else 0.66), z * (1 if big else 0.6)) for r, z in cap], foot + Vector((0, 0, high)), m["gold"] if big else m["black"], segments=24, smooth=60)
    for t in (0.3, 0.7):
        for side in (-1, 1):
            foot = frame @ Vector((t * long, side * wide * 0.38, 0))
            cylinder(0.06, height(t) + 1.25, (foot.x, foot.y, (height(t) - 0.1 - 1.2) / 2), m["red"], segments=16)
        box((0.1, wide + 0.3, 0.1), (0, 0, 0), m["red"], bevel=0.01).matrix_world = frame @ place((t * long, 0, height(t) - 0.24))


def torii(at, turn, tall, gap, m, grove):
    base = Matrix.Translation((at[0], at[1], grove.ground(*at[:2]))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = []
    for side in (-1, 1):
        lean = -side * 2.0
        parts.append(cylinder(0.135, tall, (0, side * (gap / 2 - 0.05), tall / 2), m["red"], rot=(-lean, 0, 0), segments=32, top=0.12))
        parts.append(cylinder(0.16, 0.34, (0, side * (gap / 2), 0.17), m["black"], rot=(-lean, 0, 0), segments=32, top=0.155))
        parts.append(lathe([(0, 0), (0.3, 0), (0.29, 0.07), (0.2, 0.1), (0, 0.1)], (0, side * (gap / 2), 0), m["granite"], segments=32))
        parts.append(cylinder(0.155, 0.08, (0, side * (gap / 2 - 0.11), tall - 0.02), m["black"], segments=32))
        parts.append(box((0.12, 0.17, 0.07), (0, side * (gap / 2 + 0.11), tall * 0.8 + 0.115), m["black"], bevel=0.008))
        parts.append(box((0.12, 0.17, 0.07), (0, side * (gap / 2 - 0.27), tall * 0.8 + 0.115), m["black"], bevel=0.008))
    parts.append(box((0.1, gap + 0.95, 0.19), (0, 0, tall * 0.8), m["red"], bevel=0.01))
    parts.append(box((0.07, 0.34, 0.42), (0.035, 0, tall * 0.905), m["black"], bevel=0.01))
    parts.append(box((0.02, 0.24, 0.32), (0.075, 0, tall * 0.905), m["gold"], bevel=0.004))
    parts.append(box((0.02, 0.24, 0.32), (-0.005, 0, tall * 0.905), m["gold"], bevel=0.004))
    for lift, thick, deep, mat, reach in ((0.12, 0.17, 0.24, m["red"], 0.72), (0.27, 0.13, 0.3, m["red"], 0.86), (0.355, 0.05, 0.38, m["black"], 0.93)):
        half, steps = gap / 2 + reach, 28
        vertices, faces = [], []
        for k in range(steps + 1):
            y = (2 * k / steps - 1) * half
            rise = 0.17 * (abs(y) / half) ** 2.6
            for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vertices.append((x * deep / 2, y + z * 0.05 * (y / half), tall + lift + rise + z * thick / 2))
        faces = [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(steps) for i in range(4)] + [(3, 2, 1, 0), tuple(4 * steps + i for i in range(4))]
        mesh = bpy.data.meshes.new("kasagi")
        mesh.from_pydata(vertices, [], [face[::-1] for face in faces])
        beam = _link("kasagi", mesh, Matrix(), mat, 30)
        beam.modifiers.new("soft", "BEVEL").width = 0.01
        parts.append(beam)
    return moved(parts, base)


def moved(parts, frame):
    bpy.context.view_layer.update()
    for part in parts:
        part.matrix_world = frame @ part.matrix_world
    return parts


def join_parts(parts, name, at):
    """One object that turns or swings about `at`; its parts were built round the origin."""
    bpy.context.view_layer.update()
    held = bpy.context.evaluated_depsgraph_get()
    bm, materials = bmesh.new(), []
    for part in parts:
        mesh = bpy.data.meshes.new_from_object(part.evaluated_get(held))
        mesh.transform(part.matrix_world)
        mat = part.data.materials[0]
        if mat not in materials:
            materials.append(mat)
        start = len(bm.faces)
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        for face in bm.faces[start:]:
            face.material_index = materials.index(mat)
        bpy.data.objects.remove(part)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = at
    return obj


def curved_roof(half_u, half_v, rise, mat, at, thick=0.06, lift=0.14, power=1.35, steps=20, top=0.12, name="roof"):
    """A pyramid roof whose corners sweep up."""
    at = Vector(at)
    vertices, faces = [], []
    for k in range(steps + 1):
        for j in range(steps + 1):
            x, y = 2 * k / steps - 1, 2 * j / steps - 1
            out = max(abs(x), abs(y))
            corner = min(abs(x), abs(y))
            fall = max(out - top, 0) / (1 - top)
            z = rise * (1 - fall) ** power + lift * (corner * out) ** 3
            vertices.append(at + Vector((x * half_u, y * half_v, z)))
    wide = steps + 1
    faces = [(k * wide + j, (k + 1) * wide + j, (k + 1) * wide + j + 1, k * wide + j + 1) for k in range(steps) for j in range(steps)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    roof = _link(name, mesh, Matrix(), mat, 50)
    shell = roof.modifiers.new("thick", "SOLIDIFY")
    shell.thickness, shell.offset = thick, 1
    return roof


def shrine(at, turn, m, grove):
    base = Matrix.Translation((at[0], at[1], grove.ground(*at) - 0.04)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = [box((1.15, 1.3, 0.3), (0, 0, 0.15), m["granite"], bevel=0.02), box((0.95, 1.1, 0.2), (0, 0, 0.4), m["granite"], bevel=0.02)]
    for u in (-0.26, 0.26):
        for v in (-0.34, 0.34):
            parts.append(box((0.07, 0.07, 1.0), (u, v, 1.0), m["wood"], bevel=0.006))
    parts += [box((0.5, 0.66, 0.72), (0, 0, 1.06), m["wood"], bevel=0.004), box((0.78, 0.92, 0.06), (0.06, 0, 0.66), m["wood"], bevel=0.006), box((0.3, 0.6, 0.05), (0.52, 0, 0.55), m["wood"], bevel=0.006)]
    for v in (-0.13, 0.13):
        parts.append(box((0.02, 0.25, 0.56), (0.262, v, 1.04), m["red"], bevel=0.004))
        for z in (0.86, 1.22):
            parts.append(box((0.008, 0.25, 0.025), (0.275, v, z), m["gold"], bevel=0.002))
        for k in range(4):
            parts.append(box((0.008, 0.014, 0.3), (0.275, v - 0.085 + k * 0.057, 1.04), m["gold"], bevel=0.002))
    vertices, half, reach, steps = [], 0.72, 0.78, 16
    for k in range(steps + 1):
        x = 2 * k / steps - 1
        z = 1.98 - 0.5 * abs(x) ** 0.8 - 0.02 * abs(x)
        for v in np.linspace(-half, half, 9):
            vertices.append((x * reach, v, z + 0.05 * (abs(v) / half) ** 3))
    faces = [(k * 9 + j, k * 9 + j + 1, (k + 1) * 9 + j + 1, (k + 1) * 9 + j) for k in range(steps) for j in range(8)]
    mesh = bpy.data.meshes.new("shrineroof")
    mesh.from_pydata(vertices, [], faces)
    roof = _link("shrineroof", mesh, Matrix(), material("copperroof", (0.11, 0.20, 0.155), 0.6), 40)
    roof.modifiers.new("thick", "SOLIDIFY").thickness = 0.07
    parts.append(roof)
    parts.append(cylinder(0.055, 1.52, (0, 0, 2.03), m["black"], rot=(90, 0, 0), segments=16))
    for v in (-0.45, 0, 0.45):
        parts.append(cylinder(0.035, 0.3, (0, v, 2.1), m["gold"], rot=(0, 90, 0), segments=14))
    sag = [Vector((0.36, v, 1.44 - 0.09 * (1 - (v / 0.42) ** 2))) for v in np.linspace(-0.42, 0.42, 15)]
    parts.append(laid_rope(sag, 0.028))
    for v in (-0.26, 0, 0.26):
        z = 1.36
        for k in range(3):
            parts.append(box((0.003, 0.055, 0.075), (0.375, v + 0.022 * (k % 2), z - k * 0.07), m["paper"], rot=(8 * (-1) ** k, 0, 0), bevel=0))
    return moved(parts, base)


def standing_lantern(at, m, grove, scale=1.0, snow=False):
    """Stone lantern: a tall one, or the low broad kind that waits for snow at the water's edge."""
    base = Matrix.Translation((at[0], at[1], grove.ground(*at) - 0.03)) @ Matrix.Rotation(rng.uniform(0, 1), 4, "Z") @ Matrix.Scale(scale, 4)
    stone, parts = m["rough"], []
    hexagon = lambda profile, z: lathe(profile, (0, 0, z), stone, segments=6, smooth=25)
    if snow:
        for k in range(4):
            a = math.radians(45 + 90 * k)
            parts.append(tube([(0.12 * math.cos(a), 0.12 * math.sin(a), 0.36), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.3), (0.31 * math.cos(a), 0.31 * math.sin(a), 0.0)], 0.045, stone))
        low, wide = 0.34, 1.35
    else:
        parts += [hexagon([(0, 0), (0.3, 0), (0.3, 0.1), (0.24, 0.17), (0.14, 0.2), (0, 0.2)], 0), lathe([(0.115, 0.18), (0.105, 0.45), (0.125, 0.47), (0.125, 0.52), (0.105, 0.54), (0.115, 0.82)], (0, 0, 0), stone, segments=28)]
        low, wide = 0.8, 1.0
    parts.append(hexagon([(0, 0), (0.13 * wide, 0), (0.25 * wide, 0.08), (0.25 * wide, 0.13), (0, 0.13)], low))
    for k in range(6):
        a = math.radians(60 * k)
        parts.append(box((0.05, 0.05, 0.24), (0.15 * wide * math.cos(a), 0.15 * wide * math.sin(a), low + 0.25), stone, rot=(0, 0, 60 * k), bevel=0.008))
    parts.append(hexagon([(0, 0), (0.165 * wide, 0), (0.165 * wide, 0.04), (0, 0.04)], low + 0.35))
    parts.append(cylinder(0.075, 0.2, (0, 0, low + 0.24), material("lanternglow", (0.9, 0.7, 0.42), 0.8, glow=(1, 0.6, 0.25), power=2.2), segments=16))
    parts.append(hexagon([(0, 0), (0.36 * wide, 0.02), (0.37 * wide, 0.07), (0.22 * wide, 0.135), (0.09, 0.22), (0, 0.23)], low + 0.38))
    parts.append(lathe([(0, 0), (0.07, 0), (0.075, 0.03), (0.05, 0.05), (0.08, 0.1), (0.07, 0.15), (0.02, 0.2), (0, 0.215)], (0, 0, low + 0.58), stone, segments=24, smooth=60))
    return moved(parts, base)


def resting_place(m, grove):
    """A bench under red felt, with an oiled-paper umbrella over it."""
    u, v, turn = BENCH
    base = Matrix.Translation((u, v, grove.ground(u, v))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = [box((0.8, 1.75, 0.05), (0, 0, 0.4), m["wood"], bevel=0.008)]
    for y in (-0.72, 0.72):
        for x in (-0.3, 0.3):
            parts.append(box((0.07, 0.07, 0.4), (x, y, 0.2), m["wood"], bevel=0.008))
        parts.append(box((0.62, 0.05, 0.05), (0, y, 0.15), m["wood"], bevel=0.006))
    vertices, half = [], 0.62
    profile = [(-0.41, 0.14), (-0.415, 0.3), (-0.41, 0.42), (-0.39, 0.434)] + [(x, 0.434 + 0.002 * math.sin(x * 20)) for x in np.linspace(-0.34, 0.34, 9)] + [(0.39, 0.434), (0.41, 0.42), (0.415, 0.3), (0.41, 0.12)]
    columns = 24
    for k in range(columns + 1):
        y = (2 * k / columns - 1) * half
        for x, z in profile:
            sway = 0.014 * math.sin(y * 16) * (z < 0.4)
            vertices.append((x + sway, y, z))
    n = len(profile)
    felt = mesh_object("felt", vertices, [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(columns) for i in range(n - 1)], [(0, 0)] * len(vertices), m["felt"], 60)
    felt.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    parts.append(felt)
    parts += [box((0.3, 0.42, 0.018), (0.05, 0.12, 0.446), m["black"], bevel=0.006), box((0.28, 0.4, 0.004), (0.05, 0.12, 0.457), m["red"], bevel=0)]
    cup = [(0, 0), (0.026, 0), (0.036, 0.02), (0.038, 0.062), (0.035, 0.062), (0.033, 0.022), (0, 0.012)]
    for x, y in ((0.0, 0.02), (0.1, 0.21)):
        parts.append(lathe(cup, (x, y, 0.459), material("celadon", (0.32, 0.46, 0.36), 0.2, coat=0.5), segments=28, smooth=60))
    pole, top, reach, ribs = (-0.62, -0.5), 2.45, 1.32, 40
    parts.append(cylinder(0.024, top + 0.05, (*pole, top / 2), m["black"], segments=16))
    parts.append(lathe([(0, 0), (0.2, 0), (0.2, 0.05), (0.06, 0.09), (0.05, 0.3), (0, 0.3)], (*pole, 0), m["black"], segments=28))
    vertices, uvs = [], []
    rings = 10
    for k in range(rings + 1):
        t = 0.02 + 0.98 * k / rings
        for j in range(ribs * 2 + 1):
            a = j / (ribs * 2) * math.tau
            sagged = 0.018 * t * (j % 2)
            vertices.append((pole[0] + reach * t * math.cos(a), pole[1] + reach * t * math.sin(a), top - 0.46 * t**1.15 - sagged))
            uvs.append((0.5 + 0.5 * t * math.cos(a), 0.5 + 0.5 * t * math.sin(a)))
    wide = ribs * 2 + 1
    shade = mesh_object("umbrella", vertices, [(k * wide + j, (k + 1) * wide + j, (k + 1) * wide + j + 1, k * wide + j + 1) for k in range(rings) for j in range(wide - 1)], uvs, material("umbrellapaper", image="umbrellapaper.jpg", rough=0.85), 25)
    shade.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    parts.append(shade)
    for k in range(ribs):
        a = k / ribs * math.tau
        rib = [Vector((pole[0] + reach * t * math.cos(a), pole[1] + reach * t * math.sin(a), top - 0.46 * t**1.15 - 0.016)) for t in (0.03, 0.35, 0.7, 1.0)]
        parts.append(tube(rib, 0.0045, m["wood"], resolution=1, smooth_path=False))
        if k % 2 == 0:
            parts.append(tube([Vector((*pole, top - 0.62)), rib[1].lerp(rib[2], 0.3)], 0.0035, m["wood"], resolution=1, smooth_path=False))
    parts.append(lathe([(0, 0), (0.05, 0), (0.05, 0.06), (0.02, 0.09), (0, 0.1)], (*pole, top - 0.02), m["black"], segments=20))
    moved(parts, base)


def fences(m, grove):
    """Split-bamboo screens down both sides, and an open lattice where the hill drops away."""
    for side in (-1, 1):
        v, u0, u1 = side * 9.75, 6.2, EDGE + 0.4
        count = round((u1 - u0) / 0.062)
        lines = []
        for k in range(count):
            u = u0 + (k + 0.5) / count * (u1 - u0)
            z = min(grove.ground(max(u, 7.5), v), 0.1)
            top = SOIL + 1.98 + rng.uniform(-0.015, 0.015)
            lines.append(([(u, v + rng.uniform(-0.004, 0.004), z - 0.1), (u + rng.uniform(-0.006, 0.006), v, top)], [0.031, 0.029]))
        sweep(lines, m["cane"], lambda r: 7, "screen", 1)
        rails = [([(u0, v - side * 0.045, SOIL + z), (u1, v - side * 0.045, SOIL + z)], [0.028, 0.026]) for z in (0.28, 0.82, 1.36, 1.86)]
        rails.append(([(u0, v, SOIL + 2.03), (u1, v, SOIL + 2.03)], [0.05, 0.05]))
        sweep(rails, m["cane"], lambda r: 10, "rails", 1)
        for z in (0.28, 0.82, 1.36, 1.86):
            for u in np.arange(u0 + 0.4, u1, 0.62):
                box((0.022, 0.08, 0.068), (u, v - side * 0.045, SOIL + z), m["tie"], bevel=0.006)
        for u in np.linspace(u0, u1, 9):
            cylinder(0.055, 2.3, (u, v + side * 0.07, SOIL + 0.95), m["wood"], segments=14)
        collider(u0, v - 0.12, u1, v + 0.12)
    lines = []
    for k in range(25):
        v = -9.6 + k * 0.8
        z = grove.ground(EDGE + 0.4, v)
        cylinder(0.04 if k % 3 == 0 else 0.022, 1.05, (EDGE + 0.4, v, z + 0.4), m["wood"] if k % 3 == 0 else m["cane"], segments=12)
    for z in (0.2, 0.5, 0.78):
        lines.append(([(EDGE + 0.37, v, grove.ground(EDGE + 0.4, v) + z) for v in np.linspace(-9.7, 9.7, 40)], [0.02] * 40))
    sweep(lines, m["cane"], lambda r: 8, "lattice", 1)
    collider(EDGE + 0.3, -10, EDGE + 0.5, 10)


def scarer(m, stones, grove):
    """The deer scarer: a bamboo arm that fills, tips and knocks on its stone. Returns the arm, which moves."""
    u, v = 10.3, 1.02
    z = SOIL
    stones.set((u + 0.42, v + 0.02, z - 0.02), 0.46, 30, 1, 0.2, top=z + 0.29)
    lathe([(0, 0), (0.27, 0), (0.31, 0.1), (0.3, 0.27), (0.27, 0.29), (0.23, 0.27), (0.21, 0.16), (0, 0.14)], (u - 0.52, v, z - 0.05), m["rough"], segments=40, smooth=40)
    for side in (-1, 1):
        cylinder(0.022, 0.62, (u, v + side * 0.085, z + 0.27), m["green"], segments=14)
    cylinder(0.009, 0.24, (u, v, z + 0.47), m["cane"], rot=(90, 0, 0), segments=10)
    pour = [Vector((u - 0.375, v + 0.62, z - 0.1)), Vector((u - 0.375, v + 0.62, z + 0.83))]
    sweep([(pour, [0.032, 0.03]), ([(u - 0.375, v + 0.68, z + 0.8), (u - 0.375, v + 0.03, z + 0.74)], [0.024, 0.022])], m["green"], lambda r: 14, "spout", 1)
    arm = sweep([([(-0.40, 0, 0), (-0.14, 0, 0), (0.12, 0, 0), (0.42, 0, 0)], [0.036, 0.037, 0.038, 0.038])], m["green"], lambda r: 20, "scarer_arm", 1)
    rings = [torus(0.0375, 0.0035, (x, 0, 0), m["green"], rot=(0, 90, 0), segments=20, sides=6) for x in (-0.13, 0.15)]
    end = cylinder(0.037, 0.004, (0.419, 0, 0), m["cane"], rot=(0, 90, 0), segments=20, bevel=0)
    collider(u - 0.85, v - 0.3, u + 0.5, v + 0.3)
    return [arm, *rings, end], Vector((u, v, z + 0.47))


def bath(m, stones, grove):
    rim(bath_edge, BATH, 17, 0.82, stones, grove, lambda u, v: u < 8.75 and v > -6.45, lift=0.02, off=0.12)
    rim(bath_edge, BATH, 9, 0.5, stones, grove, lift=-0.28, off=-0.25)
    hinoki = material("hinoki", scan="hinoki", tile=1.2, mapping="grain", bump=0.6)
    u, v = 11.35, -6.95
    z = SOIL + 0.52
    stones.set((u + 0.1, v - 0.1, SOIL), 1.0, 200, 4, 0.15, 1.0)
    toward = Vector((BATH[0] - u, BATH[1] - v, 0)).normalized()
    start, end = Vector((u, v, z + 0.16)) - toward * 0.5, Vector((u, v, z + 0.02)) + toward * 0.62
    sweep([([start, end], [0.045, 0.043])], m["green"], lambda r: 18, "hotspout", 1)
    deck = 8
    for k in range(deck):
        span(7.45, -4.88 - 0.145 * k, SOIL + 0.02, 8.36, -4.88 - 0.145 * k - 0.138, SOIL + 0.09, hinoki, bevel=0.006)
    for x in (7.55, 8.2):
        span(x, -4.86, SOIL - 0.06, x + 0.07, -6.05, SOIL + 0.02, hinoki, bevel=0)
    stool = [box((0.26, 0.2, 0.025), (0, 0, 0.21), hinoki, bevel=0.005), box((0.2, 0.02, 0.2), (0, 0.07, 0.1), hinoki, bevel=0.004), box((0.2, 0.02, 0.2), (0, -0.07, 0.1), hinoki, bevel=0.004)]
    moved(stool, Matrix.Translation((7.85, -5.72, SOIL + 0.09)) @ Matrix.Rotation(0.5, 4, "Z"))
    for at, r in (((7.68, -5.2, SOIL + 0.09), 0.13), ((8.02, -5.1, SOIL + 0.09), 0.1)):
        staves = [(0, 0.012), (r * 0.94, 0.012), (r, r * 0.95), (r * 0.9, r * 0.95), (r * 0.86, 0.03), (0, 0.03)]
        lathe(staves, at, hinoki, segments=32, smooth=30)
        for z_ in (0.25, 0.72):
            torus(r * (0.955 + 0.05 * z_), 0.004, (at[0], at[1], at[2] + r * z_), material("copperband", (0.7, 0.33, 0.18), 0.35, 1), segments=40, sides=6)
    for k in range(3):
        box((0.3, 0.2, 0.028), (8.12, -5.45, SOIL + 0.105 + 0.027 * k), material("towel", scan="waffle_pique_cotton", tile=0.3), rot=(0, 0, 9 + 2 * k), bevel=0.012, segments=3)
    for a in np.linspace(0, math.tau, 12, endpoint=False):
        cu, cv = BATH[0] + 1.75 * math.cos(a), BATH[1] + 1.45 * math.sin(a)
        collider(cu - 0.42, cv - 0.42, cu + 0.42, cv + 0.42)
    collider(8.9, -6.6, 11.2, -4.8), collider(7.45, -6.1, 8.4, -4.85)
    return end


def pagoda(m, at, scale):
    """Five roofs one over another round a single mast."""
    at = Vector(at)
    tiles, red, white = material("pagodatile", (0.075, 0.085, 0.09), 0.55), material("pagodared", (0.55, 0.06, 0.028), 0.5), material("pagodawall", (0.72, 0.68, 0.6), 0.8)
    dark, gold = material("pagodawood", (0.09, 0.045, 0.028), 0.6), material("pagodagold", (0.8, 0.52, 0.2), 0.35, 1)
    parts, z = [box((9.6, 9.6, 1.1), (0, 0, 0.1), material("pagodastone", (0.36, 0.35, 0.33), 0.9), bevel=0.05)], 0.65
    for level in range(5):
        half = 3.1 - 0.33 * level
        tall = 2.6 if level == 0 else 1.75
        parts.append(box((half * 2 - 0.2, half * 2 - 0.2, tall), (0, 0, z + tall / 2), white, bevel=0))
        for a in range(4):
            turn = Matrix.Rotation(a * math.pi / 2, 4, "Z")
            side = [box((0.24, 0.24, tall), (half - 0.06, y * half, z + tall / 2), red, bevel=0.02) for y in (-0.98, -0.34, 0.34, 0.98)]
            side += [box((0.16, 2 * half, 0.2), (half, 0, z + h * tall), red, bevel=0.01) for h in (0.08, 0.72, 0.95)]
            side += [box((0.08, half * 0.56, tall * 0.6), (half - 0.02, 0, z + tall * 0.4), dark, bevel=0)]
            side += [box((0.05, 0.05, tall * 0.44), (half - 0.02, s * half * 0.66 + d, z + tall * 0.42), dark, bevel=0) for s in (-1, 1) for d in np.linspace(-half * 0.2, half * 0.2, 6)]
            side += [box((1.0, 0.2, 0.18), (half + 0.35, y * half, z + tall + 0.08), red, bevel=0.01) for y in (-0.98, -0.6, -0.2, 0.2, 0.6, 0.98)]
            side += [box((1.5, 0.09, 0.09), (half + 0.75, y, z + tall + 0.24), red, bevel=0) for y in np.linspace(-half - 1.0, half + 1.0, 17)]
            if level:
                side += [box((0.09, 2 * half + 1.3, 0.09), (half + 0.62, 0, z + h), red, bevel=0) for h in (0.12, 0.42, 0.66)]
                side += [box((0.08, 0.08, 0.62), (half + 0.62, y, z + 0.33), red, bevel=0) for y in np.linspace(-half - 0.6, half + 0.6, 7)]
            parts += moved(side, turn)
        reach = half + 1.75
        parts.append(curved_roof(reach, reach, 1.15 if level < 4 else 1.9, tiles, (0, 0, z + tall + 0.24), 0.14, 0.42, 1.25, 24, (half - 0.45) / reach if level < 4 else 0.03, "pagodaroof"))
        for a in range(4):
            c = math.radians(45 + 90 * a)
            parts.append(sphere(0.13, (reach * 1.38 * math.cos(c), reach * 1.38 * math.sin(c), z + tall + 0.4), gold, segments=12))
        z += tall + (1.15 if level < 4 else 2.1)
    parts.append(cylinder(0.09, 5.2, (0, 0, z + 2.3), gold, segments=12))
    parts.append(box((0.8, 0.8, 0.4), (0, 0, z), gold, bevel=0.03))
    for k in range(9):
        parts.append(torus(0.46 - 0.026 * k, 0.055, (0, 0, z + 0.95 + 0.33 * k), gold, segments=24, sides=8))
    parts.append(sphere(0.2, (0, 0, z + 4.9), gold, segments=16))
    moved(parts, Matrix.Translation(at) @ Matrix.Rotation(math.radians(28), 4, "Z") @ Matrix.Scale(scale, 4))


def shade(grove):
    """The sprays as plain cards, there only to shade and tint what is under them."""
    vertices, faces, uvs = [], [], []
    for row in grove.rows:
        at, way, normal, size, kind = Vector(row[0:3]), Vector(row[3:6]), Vector(row[6:9]), row[9], int(row[10])
        up = normal.cross(way).normalized() if kind != 9 else Vector((0, 0, 1))
        base = len(vertices)
        for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            vertices.append(at + way * x * size + up * y * size)
            uvs.append(((kind % 4 + 0.5 + x) / 4, 1 - (kind // 4 + 0.5 - y) / 3))
        faces.append((base, base + 1, base + 2, base + 3))
    cards = mesh_object("sprays", vertices, faces, uvs, material("spraycards", image="sprays.png", rough=0.9, cutout=True), None)
    cards["proxy"] = True
    return cards


def yard(grove):
    """Builds it all and returns the parts that move, with the places the browser needs."""
    m, stones = paints(), Stones()
    land(grove, m), raked(stones, m)
    over_bridge = lambda u, v: abs(along_bridge(u, v)[1]) < 0.72
    rim(pond_edge, POND, 34, 0.62, stones, grove, over_bridge, 0.0, 0.1)
    rim(pond_edge, POND, 15, 0.34, stones, grove, over_bridge, 0.02, 0.32)
    for at, size, kind, squash in (((13.9, 1.55), 1.15, 4, 1.1), ((14.35, 0.85), 0.6, 0, 0.9), ((11.7, -2.9), 0.7, 6, 0.8)):
        stones.set((*at, -0.95), size, 70, kind, 0.05, squash)
    for u, v in STEPS:
        flagstone(u, v, 0.25, SOIL + 0.045, m["granite"])
    for t, v in ((0.0, 0), (1.0, 0)):
        (u0, v0), (u1, v1), _, _ = BRIDGE
        flagstone(u0 + (u1 - u0) * t + (0.24 if t else -0.24), v0 + (v1 - v0) * t, 0.42, SOIL + 0.05, m["granite"])
    slab = box((0.62, 1.5, 0.3), (7.86, 0.02, SOIL + 0.07), m["granite"], bevel=0.035, segments=4)
    slab.name = "doorstone"
    bridge(m), torii(TORII[:2], TORII[2], 3.05, 2.2, m, grove), shrine((19.75, -6.35), 130, m, grove)
    for at, size, snow in (((16.35, -0.55), 1.05, False), ((17.2, -5.2), 0.95, False), ((10.95, 2.95 - 0.35), 1.0, True), ((8.35, -3.95), 0.9, False)):
        standing_lantern(at, m, grove, size, snow)
        collider(at[0] - 0.25, at[1] - 0.25, at[0] + 0.25, at[1] + 0.25)
    resting_place(m, grove), fences(m, grove)
    arm, pivot = scarer(m, stones, grove)
    spout = bath(m, stones, grove)
    pagoda(m, (56, 9.2, -7.6), 0.74)
    barks = [("sakurabark", "sakura_bark"), ("maplebark", "japanese_camphor_bark"), ("pinebark", "japanese_cedar_bark")]
    of = [0, 0, 0, 0, 1, 1, 2]
    sides = lambda r: 16 if r > 0.09 else 9 if r > 0.03 else 6 if r > 0.012 else 4
    for index, (name, scan) in enumerate(barks):
        lines = [limb for limb, tree in zip(grove.limbs, grove.bark) if of[tree] == index]
        sweep(lines, material(name, scan=scan, bump=1.3), sides, name, 0.7)
    sweep(grove.canes, m["green"], lambda r: 8, "canes", 1)
    rings = []
    for points, radii in grove.canes:
        for k in range(1, 16):
            p, r = Vector(points[k]), float(radii[k])
            rings.append(([p - Vector((0, 0, 0.008)), p, p + Vector((0, 0, 0.008))], [r, r * 1.13, r]))
    sweep(rings, m["cane"], lambda r: 8, "nodes", 1)
    for u, v, r in ((12.5, 5.7, 0.4), (15.9, -7.9, 0.35), (9.5, -8.9, 0.35), (20.0, 8.0, 0.35), (13.1, -6.3, 0.3), (8.7, 8.7, 0.3), (16.9, 5.1, 0.4), (18.2, 3.1, 0.75), (19.75, -6.35, 0.75), (17.6, 2.6, 0.2)):
        collider(u - r, v - r, u + r, v + r)
    collider(GRAVEL[0] + 0.02, GRAVEL[1], GRAVEL[0] + 2.75, GRAVEL[1] + 5.05)
    a = math.radians(TORII[2])
    for side in (-1, 1):
        u, v = TORII[0] - side * 1.1 * math.sin(a), TORII[1] + side * 1.1 * math.cos(a)
        collider(u - 0.2, v - 0.2, u + 0.2, v + 0.2)
    shade(grove)
    return arm, {"scarer": list(pivot), "hotspout": list(spout), "spout": [9.925, 1.05, SOIL + 0.725], "basin": [9.78, 1.02, SOIL + 0.2]}
