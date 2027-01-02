"""The pilot's seat of the space suite: channelled pads in a white shell, with a harness, on a column bolted to the deck."""

from hotel_lock import domed, sweep, turned
from kit import *

#: Down the middle of the seat from under the knees to above the head: forward, up, half as wide, how far the sides come round.
SPINE = [(0.305, 0.415, 0.225, 0.010), (0.265, 0.462, 0.235, 0.018), (0.16, 0.462, 0.245, 0.032), (0.04, 0.440, 0.250, 0.042), (-0.09, 0.425, 0.252, 0.048), (-0.185, 0.450, 0.250, 0.056), (-0.238, 0.535, 0.250, 0.068), (-0.262, 0.660, 0.258, 0.078), (-0.290, 0.800, 0.268, 0.082), (-0.325, 0.940, 0.268, 0.076), (-0.362, 1.060, 0.236, 0.060), (-0.388, 1.140, 0.176, 0.040), (-0.402, 1.200, 0.160, 0.036), (-0.412, 1.290, 0.158, 0.034), (-0.418, 1.365, 0.138, 0.026), (-0.424, 1.400, 0.108, 0.016)]


def along(s):
    """A smooth way through the spine, at a share of its length."""
    place_ = s * (len(SPINE) - 1)
    k = min(int(place_), len(SPINE) - 2)
    t = place_ - k
    a, b, c, d = (SPINE[max(0, min(len(SPINE) - 1, k + o))] for o in (-1, 0, 1, 2))
    return [0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t**3) for p, q, r, w in zip(a, b, c, d)]


def surface(s, t, lift=0.0, spread=1.0):
    forward, up, half, wing = along(s)
    ahead, behind = along(min(s + 0.004, 1)), along(max(s - 0.004, 0))
    way = Vector((0, ahead[0] - behind[0], ahead[1] - behind[1])).normalized()
    out = Vector((1, 0, 0)).cross(way) * -1
    if out.z + out.y < 0:
        out = -out
    return Vector((t * half * spread, forward, up)) + out * (wing * abs(t) ** 2.4 + lift), out


def pad(name, s0, s1, t0, t1, mat, channels=(), thick=0.045, rows=64, columns=26, crown=0.006, seam=0.017):
    vertices, faces, uvs = [], [], []
    across = (surface((s0 + s1) / 2, t1)[0] - surface((s0 + s1) / 2, t0)[0]).length
    long = sum((surface(s0 + (s1 - s0) * (k + 1) / 12, 0)[0] - surface(s0 + (s1 - s0) * k / 12, 0)[0]).length for k in range(12))
    for j in range(rows + 1):
        b = 0.5 - 0.5 * math.cos(j / rows * math.pi)
        for i in range(columns + 1):
            a = 0.5 - 0.5 * math.cos(i / columns * math.pi)
            near = min(a * across, (1 - a) * across, b * long, (1 - b) * long)
            drop = thick * 0.62 * (1 - min(near / seam, 1)) ** 2.3
            tuck = sum(0.0095 * math.exp(-(((b - c) * long) / 0.0058) ** 2) for c in channels)
            creased = 0.0016 * noise.noise(Vector((a * across * 21 + t0 * 9, b * long * 15, s0 * 7))) + 0.0008 * noise.noise(Vector((a * across * 60, b * long * 48, s0)))
            spot, _ = surface(s0 + (s1 - s0) * b, t0 + (t1 - t0) * a, crown * (1 - (2 * a - 1) ** 2) - drop - tuck + creased)
            vertices.append(spot), uvs.append((a * across / 0.42, b * long / 0.42))
    for j in range(rows):
        for i in range(columns):
            k = j * (columns + 1) + i
            faces.append((k, k + columns + 1, k + columns + 2, k + 1))
    return mesh_object(name, vertices, faces, uvs, mat)


def shell(mat, thick=0.014, lift=-0.040, spread=1.10, rows=72, columns=36):
    """The back of the seat, one sheet with a rounded rim."""
    vertices, faces = [], []
    layers = [(lift, 1.0), (lift - thick * 0.35, 1.012), (lift - thick, 1.0)]
    for high, grow in layers:
        for j in range(rows + 1):
            for i in range(columns + 1):
                t = -1 + 2 * i / columns
                vertices.append(surface(0.02 + 0.98 * j / rows, t * grow, high + 0.012 * abs(t) ** 6, spread)[0])
    step = (rows + 1) * (columns + 1)
    at = lambda layer, j, i: layer * step + j * (columns + 1) + i
    for j in range(rows):
        for i in range(columns):
            faces.append((at(0, j, i), at(0, j, i + 1), at(0, j + 1, i + 1), at(0, j + 1, i)))
            faces.append((at(2, j, i), at(2, j + 1, i), at(2, j + 1, i + 1), at(2, j, i + 1)))
    rim = [(0, i) for i in range(columns)] + [(j, columns) for j in range(rows)] + [(rows, i) for i in range(columns, 0, -1)] + [(j, 0) for j in range(rows, 0, -1)]
    for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]):
        for layer in (0, 1):
            faces.append((at(layer, a, b), at(layer + 1, a, b), at(layer + 1, c, d), at(layer, c, d)))
    bm = bmesh.new()
    spots = [bm.verts.new(v) for v in vertices]
    for f in faces:
        bm.faces.new([spots[k] for k in f])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("shell")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("shell", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    mesh.shade_smooth(), mesh.set_sharp_from_angle(angle=math.radians(50))
    obj["keep_uv"] = False
    return [obj, tube([surface(0.02 + 0.98 * a / rows, (-1 + 2 * b / columns) * 1.02, lift - thick * 0.2 + 0.012 * abs(-1 + 2 * b / columns) ** 6, spread)[0] for a, b in rim[::2]], 0.0065, bpy.data.materials["safety_orange"], closed=True, smooth_path=False)]


def strap(points, mat, width=0.042, thick=0.0022, steps=10):
    """Webbing laid over the pads through (s, t) points."""
    spots = []
    for (s0, t0), (s1, t1) in zip(points, points[1:]):
        spots += [(s0 + (s1 - s0) * k / steps, t0 + (t1 - t0) * k / steps) for k in range(steps)]
    spots.append(points[-1])
    centre = [surface(s, t, 0.0085) for s, t in spots]
    vertices, faces, uvs, long = [], [], [], 0
    for k, (spot, out) in enumerate(centre):
        way = (centre[min(k + 1, len(centre) - 1)][0] - centre[max(k - 1, 0)][0]).normalized()
        aside = way.cross(out).normalized() * width / 2
        long += (spot - centre[k - 1][0]).length if k else 0
        vertices += [spot - aside, spot - aside * 0.9 + out * thick, spot + aside * 0.9 + out * thick, spot + aside]
        uvs += [(x, long / width) for x in (0, 0.05, 0.95, 1)]
    for k in range(len(centre) - 1):
        for i in range(3):
            faces.append((4 * k + i, 4 * k + i + 1, 4 * k + i + 5, 4 * k + i + 4))
    return mesh_object("strap", vertices, faces, uvs, mat, 50)


def pilot_seat(at, turn, use):
    """`use` holds the cabin's own materials by name."""
    before = set(bpy.data.objects)
    dark = material("seat_dark", scan="leather_white", tile=0.42, tint=(0.085, 0.092, 0.105))
    pale = material("seat_pale", scan="whitepad", tile=0.42, bump=0.7)
    vivid = material("seat_orange", scan="leather_white", tile=0.42, tint=(0.95, 0.27, 0.045))
    web = material("seat_webbing", (0.72, 0.20, 0.035), 0.82)
    smooth, graphite, alloy, steel, rubber = (use[name] for name in ("smooth", "graphite", "alloy", "darkmetal", "rubber"))
    inner = 0.60
    for name, s0, s1, mat, channels in (("cushion", 0.0, 0.335, dark, (0.2, 0.36, 0.52, 0.68, 0.84)), ("back", 0.345, 0.725, dark, (0.13, 0.25, 0.37, 0.49, 0.61, 0.73, 0.86)), ("head", 0.755, 0.995, vivid, ())):
        pad(name, s0, s1, -inner, inner, mat, channels, crown=0.006 if name != "head" else 0.016)
        for side in (-1, 1):
            pad(f"{name}_side", s0, s1, *sorted((side * inner * 1.01, side)), pale, crown=0.015, columns=18)
    shell(material("seat_shell", (0.76, 0.76, 0.745), 0.3, coat=0.3))
    for side in (-1, 1):
        strap([(0.742, side * 0.40), (0.60, side * 0.40), (0.46, side * 0.36), (0.36, side * 0.22), (0.315, side * 0.06)], web)
        strap([(0.345, side * 1.02), (0.33, side * 0.6), (0.312, side * 0.08)], web)
        spot, out = surface(0.50, side * 0.375, 0.011)
        facing = out.to_track_quat("Z", "X").to_matrix().to_4x4()
        turned(domed(0.030, 0.052, 0.004, 0.005, 0.0015, alloy, 3), Matrix.Translation(spot) @ facing)
    strap([(0.16, 0), (0.24, 0), (0.305, 0)], web)
    spot, out = surface(0.165, 0, 0.009)
    turned(domed(0.062, 0.020, 0.004, 0.004, 0.0015, alloy, 3), Matrix.Translation(spot) @ out.to_track_quat("Z", "Y").to_matrix().to_4x4())
    spot, out = surface(0.312, 0, 0.011)
    base = Matrix.Translation(spot) @ out.to_track_quat("Z", "Y").to_matrix().to_4x4()
    turned(lathe([(0.034, 0), (0.034, 0.010), (0.031, 0.0135), (0.022, 0.0145), (0.021, 0.0125), (0, 0.0125)], (0, 0, 0), alloy, segments=48), base)
    turned(box((0.040, 0.010, 0.006), (0, 0, 0.0155), use["safety_orange"], bevel=0.0025, segments=3), base @ Matrix.Rotation(math.radians(35), 4, "Z"))

    for side in (-1, 1):
        x = side * 0.345
        outline = [(-0.235, 0.47), (-0.10, 0.44), (-0.055, 0.50), (-0.045, 0.615), (0.10, 0.632), (0.10, 0.655), (-0.235, 0.655)]
        turned(plate(outline, 0.026, Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), smooth, bevel=0.007), Matrix())
        for spot_ in ((-0.19, 0.50), (-0.125, 0.475)):
            turned(cylinder(0.0085, 0.0045, (x + side * 0.0148, *spot_), alloy, rot=(0, 90, 0), segments=6, bevel=0.001), Matrix())
        turned(domed(0.076, 0.300, 0.030, 0.030, 0.015, dark, 7), Matrix.Translation((x, -0.085, 0.653)))
        turned(domed(0.082, 0.120, 0.016, 0.034, 0.006, graphite, 5), Matrix.Translation((x, 0.130, 0.640)))
    left, right = (Matrix.Translation((side * 0.345, 0.130, 0.674)) for side in (-1, 1))
    grip = [(0, 0.0, 0.010, 0.010, 2), (0, 0.016, 0.0105, 0.0105, 2), (0, 0.020, 0.0165, 0.0145, 2.2), (0.0004, 0.045, 0.0160, 0.0140, 2.2), (0.001, 0.068, 0.0168, 0.0150, 2.2), (0, 0.086, 0.0185, 0.0165, 2.4), (-0.001, 0.094, 0.0165, 0.0145, 2.4), (-0.001, 0.097, 0.009, 0.008, 2.2)]
    turned(lathe([(0.029, 0), (0.0285, 0.004), (0.023, 0.007), (0.022, 0.011), (0.0165, 0.0135), (0.0155, 0.018), (0.011, 0.02)], (0, 0, 0), rubber, segments=36), right)
    turned(sweep(grip, material("console_cap")), right @ Matrix.Translation((0, 0, 0.012)) @ Matrix.Rotation(math.radians(-9), 4, "X"))
    for k in range(6):
        cap = (rubber, smooth, use["led_cool"], rubber, use["safety_orange"], rubber)[k]
        turned(domed(0.017, 0.013, 0.003, 0.004, 0.0015, cap, 3), left @ Matrix.Translation((-0.021 + 0.021 * (k % 3), 0.008 + 0.022 * (k // 3), 0)))
    turned(lathe([(0.0135, 0), (0.0135, 0.0035), (0.0105, 0.005), (0.0105, 0.012), (0.009, 0.0135), (0, 0.0135)], (0, -0.030, 0), alloy, segments=36), left)

    turned(domed(0.34, 0.36, 0.05, 0.050, 0.014, graphite, 5), Matrix.Translation((0, -0.01, 0.335)))
    for side in (-1, 1):
        turned(domed(0.034, 0.40, 0.006, 0.030, 0.004, alloy, 3), Matrix.Translation((side * 0.145, 0.0, 0.318)))
    column = [(0.150, 0.030), (0.150, 0.044), (0.128, 0.060), (0.078, 0.078), (0.068, 0.100), (0.066, 0.200), (0.060, 0.204), (0.060, 0.222), (0.066, 0.226), (0.072, 0.262), (0.100, 0.296), (0.128, 0.318), (0.128, 0.334)]
    turned(lathe(column, (0, -0.01, 0), smooth, segments=72), Matrix())
    turned(lathe([(0.0612, 0.2055), (0.0612, 0.2205)], (0, -0.01, 0), use["led_cool"], segments=72), Matrix())
    turned(domed(0.44, 0.44, 0.11, 0.030, 0.010, graphite, 5), Matrix.Translation((0, -0.01, 0.002)))
    for k in range(8):
        t = math.radians(22.5 + 45 * k)
        turned(cylinder(0.0115, 0.009, (0.186 * math.cos(t), -0.01 + 0.186 * math.sin(t), 0.0355), alloy, segments=6, bevel=0.0015), Matrix())
    for s in (0.50, 0.66):
        spot, out = surface(s, 0, -0.055)
        turned(domed(0.20, 0.060, 0.012, 0.010, 0.004, graphite, 4), Matrix.Translation(spot) @ (-out).to_track_quat("Z", "Y").to_matrix().to_4x4())
    spine = [surface(0.40 + 0.33 * k / 12, 0, -0.058)[0] for k in range(13)]
    for side in (-1, 1):
        tube([p + Vector((side * 0.055, 0, 0)) for p in spine], 0.011, alloy)
    made = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    for obj in made:
        obj.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ obj.matrix_world
    return made
