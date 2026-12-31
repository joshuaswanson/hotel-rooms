"""What stands on the alp in front of the chalet: fence, fountain, bench, barn, railway, neighbours, and the lie of the land."""

import numpy as np
from chalet_house import heart
from chalet_plan import *
from kit import *
from kit import _link
from ryokan_yard import moved


def paints():
    pine = lambda name, scan, tile=1.5: material(name, scan=scan, tile=tile, mapping="grain")
    return {
        "burnt": pine("alpburnt", "sunburnt", 1.6),
        "grey": material("alpsilver", scan="wood_planks_grey", tile=1.4, mapping="grain", tint=(1.0, 0.94, 0.86)),
        "log": material("troughlog", scan="brown_planks_09", tile=1.1, mapping="grain", tint=(0.78, 0.66, 0.54)),
        "wet": material("troughwet", scan="brown_planks_09", tile=0.8, mapping="grain", tint=(0.24, 0.20, 0.16)),
        "lime": material("alplime", scan="whitewash", tile=2.6),
        "shingle": material("alpshingle", scan="old_planks_02", tile=1.1, mapping="grain", tint=(0.85, 0.80, 0.76)),
        "stone": material("alpstone", scan="rock_boulder_dry", tile=1.6, mapping="world"),
        "ballast": material("ballast", scan="gravel_floor_02", tile=1.3, mapping="world", tint=(0.72, 0.68, 0.64)),
        "sleeper": material("sleeper", scan="weathered_planks", tile=1.0, mapping="grain"),
        "mast": material("alpmast", (0.40, 0.42, 0.42), 0.5, 0.6),
        "wire": material("alpwire", (0.10, 0.085, 0.07), 0.5, 0.5),
        "porcelain": material("alpporcelain", (0.22, 0.05, 0.025), 0.2),
        "pier": material("alppier", (0.42, 0.41, 0.39), 0.9),
        "rail": material("alprail", (0.42, 0.40, 0.38), 0.28, 1.0),
        "rack": material("alprack", (0.16, 0.12, 0.10), 0.5, 1.0),
        "steel": material("alpsteel", (0.5, 0.5, 0.52), 0.35, 1.0),
        "pane": material("alppane", (0.05, 0.07, 0.09), 0.08, coat=0.6),
        "white": material("alpwhite", (0.80, 0.77, 0.70), 0.5),
        "red": material("alpred", (0.45, 0.03, 0.024), 0.5),
        "bloom": material("alpbloom", (0.62, 0.03, 0.03), 0.8),
        "mud": material("alpmud", scan="forest_ground_06", tile=1.4, mapping="world"),
    }


def grid_axis(*parts):
    """Posts at the spacings asked for: (from, to, step), ..."""
    values = [np.arange(a, b, step) for a, b, step in parts]
    return np.append(np.concatenate(values), parts[-1][1])


US = grid_axis((-46, -8, 2.0), (-8, 5, 1.0), (5, 34, 0.25), (34, 48, 0.7), (48, 90, 3.0))
VS = grid_axis((-90, -36, 2.5), (-36, -15, 0.7), (-15, 15, 0.25), (15, 36, 0.7), (36, 90, 2.5))


def land():
    """The turf, there only to cast light and shade; the browser draws its own."""
    u, v = np.meshgrid(US, VS)
    z = ground(u, v)
    z = np.where((u < 6.7) & (np.abs(v) < 3.6), z - 1.5, z)
    wide = len(US)
    faces = [(j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i) for j in range(len(VS) - 1) for i in range(wide - 1)]
    mesh = bpy.data.meshes.new("turf")
    mesh.from_pydata(np.stack([u, v, z], -1).reshape(-1, 3).tolist(), [], faces)
    turf = _link("turf", mesh, Matrix(), material("turf", (0.075, 0.125, 0.030), 0.95), 180)
    turf["proxy"] = True
    return turf


def fence(m):
    rng = random.Random(5)
    line = [(u, 12.7) for u in np.arange(8.6, FENCE, 1.9)] + [(FENCE + 0.1, v) for v in np.linspace(12.7, -12.7, 14)] + [(u, -12.7) for u in np.arange(FENCE - 1.9, 8.0, -1.9)]
    tops = []
    for u, v in line:
        z = float(ground(u, v))
        lean = (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(0, 90))
        cylinder(0.058, 1.35, (u, v, z + 0.42), m["grey"], rot=lean, segments=14, bevel=0.012, top=0.045)
        tops.append(Vector((u, v, z)))
    for a, b in zip(tops, tops[1:]):
        for lift in (0.45, 0.88):
            sag = Vector((0, 0, rng.uniform(-0.03, 0.03)))
            way = (b - a).normalized() * 0.16
            side = Vector((way.y, -way.x, 0)).normalized() * 0.075
            up = Vector((0, 0, lift))
            tube([a - way + up + side, (a + b) / 2 + up + side + sag, b + way + up + side], 0.036, m["grey"], resolution=2)


def fountain(m):
    """A hollowed trunk with water running into it from a wooden spout."""
    u, v = TROUGH
    z = float(ground(u, v)) + 0.02
    frame = Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(62), 4, "Z")
    parts, long, r = [], 2.3, 0.30
    outline = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(math.pi * 0.96, math.tau + 0.04 * math.pi, 26)]
    inner = [(0.215 * math.cos(a), 0.05 + 0.215 * math.sin(a)) for a in np.linspace(math.tau, math.pi, 22)]
    across = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    lift = Matrix.Translation((0, 0, 0.52))
    parts.append(plate([*outline, *inner], long - 0.28, lift @ across, m["log"], bevel=0.008))
    solid = [*outline, (0.29, 0.05), (-0.29, 0.05)]
    for s in (-1, 1):
        parts.append(plate(solid, 0.15, lift @ Matrix.Translation((s * (long / 2 - 0.075), 0, 0)) @ across, m["log"], bevel=0.012))
        parts.append(box((0.24, 0.62, 0.26), (s * 0.72, 0, 0.13), m["stone"], bevel=0.03))
    parts.append(box((long - 0.3, 0.30, 0.02), (0, 0, 0.375), m["wet"], bevel=0))
    parts.append(cylinder(0.085, 1.65, (-long / 2 - 0.16, 0, 0.62), m["log"], segments=24, bevel=0.02, top=0.075))
    parts.append(lathe([(0.10, 0), (0.105, 0.02), (0.03, 0.12), (0, 0.13)], (-long / 2 - 0.16, 0, 1.44), m["burnt"], segments=20))
    parts.append(tube([(-long / 2 - 0.16, 0, 1.12), (-long / 2 + 0.05, 0, 1.13), (-long / 2 + 0.36, 0, 1.09)], 0.024, m["steel"]))
    parts.append(plate(heart(0.05), 0.012, Matrix.Translation((-long / 2 - 0.072, 0, 1.30)) @ across, m["red"], bevel=0.003))
    moved(parts, frame)
    collider(u - 0.85, v - 1.15, u + 0.85, v + 1.15)
    at = lambda x, y, h: frame @ Vector((x, y, h))
    return {"spout": at(-long / 2 + 0.375, 0, 1.075), "pool": at(0, 0, 0.545), "turn": 62.0, "size": [long - 0.32, 0.42]}


def bench(m):
    """Two halves of a trunk where you sit down to look."""
    u, v = BENCH
    frame = Matrix.Translation((u, v, float(ground(u, v)))) @ Matrix.Rotation(math.radians(-8), 4, "Z")
    parts = [box((0.42, 1.75, 0.075), (0, 0, 0.455), m["grey"], bevel=0.018)]
    for y in (-0.6, 0.6):
        parts.append(cylinder(0.15, 0.44, (0, y, 0.19), m["log"], segments=28, bevel=0.01))
        parts.append(box((0.07, 0.09, 0.62), (-0.23, y, 0.68), m["grey"], rot=(0, -12, 0), bevel=0.01))
    parts.append(box((0.045, 1.75, 0.24), (-0.265, 0, 0.84), m["grey"], rot=(0, -12, 0), bevel=0.012))
    moved(parts, frame)
    collider(u - 0.35, v - 0.95, u + 0.28, v + 0.95)


def cottage(at, turn, size, m, barn=False):
    """A neighbour, near enough to have windows with flowers and far enough not to need more."""
    u, v = at
    z = min(float(ground(u + du, v + dv)) for du in (-3, 3) for dv in (-3, 3))
    frame = Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)
    deep, half, base, eaves, ridge = 3.6, 3.4, 2.6 if not barn else 1.0, 4.9 if not barn else 3.0, 6.9 if not barn else 4.7
    parts = [span(-deep, -half, -1.5, deep, half, base, m["stone" if barn else "lime"], bevel=0.03)]
    wall = m["grey"] if barn else m["burnt"]
    slope = math.atan2(ridge - eaves, half)
    parts.append(span(-deep + 0.05, -half + 0.05, base, deep - 0.05, half - 0.05, eaves, wall, bevel=0.02))
    for x in (-deep + 0.05, deep - 0.05):
        count = 22
        for k in range(count):
            a, b = -half + 2 * half * k / count, -half + 2 * half * (k + 1) / count
            top = ridge - (ridge - eaves) * abs((a + b) / 2) / half
            parts.append(span(x - 0.05, a + 0.008, base if barn else eaves - 0.02, x + 0.05, b - 0.008, top + 0.05, wall, bevel=0.01))
    for s in (-1, 1):
        reach = (half + 1.0) / math.cos(slope)
        for row in range(9):
            a = reach * (row + 0.5) / 9
            tile_ = box((2 * deep + 2.0, reach / 9 + 0.14, 0.05), (0.25, s * a * math.cos(slope), ridge + 0.16 - a * math.sin(slope)), m["shingle"], bevel=0.008)
            tile_.rotation_euler = (-s * slope + s * 0.06, 0, 0)
            parts.append(tile_)
    if barn:
        parts.append(span(deep - 0.02, -1.1, base - 0.9, deep + 0.06, 1.1, base + 1.5, m["burnt"], bevel=0.02))
        parts.append(span(deep + 0.05, -0.05, base - 0.9, deep + 0.10, 0.05, base + 1.5, m["grey"], bevel=0.01))
        parts.append(span(deep - 0.3, -0.75, base + 1.75, deep + 0.05, 0.75, base + 2.5, m["burnt"], bevel=0.01))
    else:
        for y in (-2.25, -0.75, 0.75, 2.25):
            for low in (0.95, 3.15):
                parts.append(span(deep - 0.03, y - 0.42, low, deep + 0.03, y + 0.42, low + 1.0, m["white"], bevel=0.01))
                parts.append(span(deep + 0.02, y - 0.35, low + 0.07, deep + 0.036, y - 0.025, low + 0.93, m["pane"], bevel=0)), parts.append(span(deep + 0.02, y + 0.025, low + 0.07, deep + 0.036, y + 0.35, low + 0.93, m["pane"], bevel=0))
                if low > 2:
                    for s in (-1, 1):
                        parts.append(span(deep, y + s * 0.44, low - 0.02, deep + 0.05, y + s * 0.70, low + 1.02, m["red"], bevel=0.01))
                parts.append(span(deep + 0.03, y - 0.45, low - 0.24, deep + 0.22, y + 0.45, low - 0.06, m["burnt"], bevel=0.01))
                for k in range(7):
                    parts.append(sphere(0.10, (deep + 0.13, y - 0.4 + 0.133 * k, low + 0.0 + 0.03 * (k % 2)), m["bloom"], segments=8))
        parts.append(span(deep, -half - 0.2, base - 0.05, deep + 1.0, half + 0.2, base + 0.05, m["burnt"], bevel=0.02))
        for z0, z1 in ((base + 0.10, base + 0.62), (base + 0.68, base + 0.78)):
            parts.append(span(deep + 0.94, -half - 0.2, z0, deep + 1.0, half + 0.2, z1, m["burnt"], bevel=0.02))
        parts.append(box((0.6, 0.6, 1.5), (-1.2, 1.2, ridge + 0.1), m["lime"], bevel=0.02))
    moved(parts, frame)


def railway(m):
    """A metre between the rails and a toothed rack between those."""
    vs = np.arange(-104, 104.1, 1.0)
    at = lambda v, side, lift: _beside(v, side, lift)
    for low, high, half, mat in ((-0.30, -0.02, 1.55, "ballast"),):
        vertices, faces, uvs = [], [], []
        for v in vs:
            for side, lift in ((-half - 0.45, low), (-half, high), (half, high), (half + 0.45, low)):
                vertices.append(at(v, side, lift)), uvs.append((side, v))
        faces = [(4 * k + j, 4 * k + 4 + j, 4 * k + 5 + j, 4 * k + 1 + j) for k in range(len(vs) - 1) for j in range(3)]
        mesh_object("ballast", vertices, [f[::-1] for f in faces], uvs, m[mat], 40)
    for side, wide, tall, mat in ((-0.5, 0.06, 0.13, "rail"), (0.5, 0.06, 0.13, "rail"), (0.0, 0.07, 0.15, "rack")):
        vertices, faces = [], []
        for v in vs:
            vertices += [at(v, side + s * wide / 2, h) for s, h in ((-1, 0.0), (-1, tall), (1, tall), (1, 0.0))]
        for k in range(len(vs) - 1):
            faces += [(4 * k + j + 1, 4 * k + j, 4 * k + 4 + j, 4 * k + 5 + j) for j in range(3)]
        mesh_object("rail", vertices, [f[::-1] for f in faces], [(0, 0)] * len(vertices), m[mat], 40)
    for v in np.arange(-44, 44, 0.72):
        a, b = _beside(v, -0.9, 0.0), _beside(v, 0.9, 0.0)
        turn = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        box((1.8, 0.24, 0.14), (a + b) / 2 - Vector((0, 0, 0.045)), m["sleeper"], rot=(0, 0, turn), bevel=0.012)


def overhead(m):
    """Masts on the valley side, and the wire the train draws from hung under the one that carries it."""
    reach, wire, carrier = 2.55, 5.10, 6.15
    vs = [-60 + 15 * k for k in range(9)]
    for v in vs:
        foot, top = _beside(v, reach, -0.6), _beside(v, reach, 6.7)
        tube([foot, top], 0.075, m["mast"], smooth_path=False, resolution=4)
        cylinder(0.17, 0.5, _beside(v, reach, -0.25), m["pier"], segments=20)
        for a, b, thick in (((reach, 6.45), (0.0, carrier + 0.04), 0.024), ((reach, 5.45), (0.0, carrier + 0.04), 0.020), ((reach * 0.52, 5.80), (-0.25, wire + 0.20), 0.014), ((-0.25, wire + 0.20), (0.05, wire + 0.01), 0.010)):
            tube([_beside(v, *a), _beside(v, *b)], thick, m["mast"], smooth_path=False, resolution=3)
        for z in (6.45, 5.45):
            for k in range(4):
                torus(0.036, 0.020, _beside(v, reach - 0.16 - 0.055 * k, z - 0.02 * k), m["porcelain"], rot=(0, 90, 0), segments=14, sides=6)
    for a, b in zip(vs, vs[1:]):
        hang = lambda t: carrier - 0.62 * (1 - (2 * t - 1) ** 2)
        tube([_beside(a + (b - a) * t, 0, hang(t)) for t in np.linspace(0, 1, 13)], 0.009, m["wire"], smooth_path=False, resolution=2)
        tube([_beside(a + (b - a) * t, 0, wire) for t in np.linspace(0, 1, 7)], 0.009, m["wire"], smooth_path=False, resolution=2)
        for t in np.linspace(0.1, 0.9, 6):
            tube([_beside(a + (b - a) * t, 0, wire), _beside(a + (b - a) * t, 0, hang(t))], 0.004, m["wire"], smooth_path=False, resolution=1)


def _beside(v, side, lift):
    """A point beside the middle of the line, which is where track_at puts it."""
    slope = float(track_at(v + 0.05) - track_at(v - 0.05)) / 0.1
    across = Vector((1, -slope, 0)).normalized()
    return Vector((float(track_at(v)), v, float(track_level(v)))) + across * side + Vector((0, 0, lift))


def stones(m):
    """Boulders the glacier left, and flat ones in the path."""
    for u, v, r, turn in ((10.6, -9.6, 0.62, 10), (11.3, -10.2, 0.34, 80), (22.4, 3.2, 0.42, 40), (18.6, 10.6, 0.70, 120), (19.3, 11.3, 0.38, 60), (27.8, -6.0, 0.8, 200), (13.5, 10.9, 0.4, 260)):
        rock = sphere(r, (u, v, float(ground(u, v)) + r * 0.10), m["stone"], rot=(0, 0, turn), segments=40)
        rock.scale = (1.25, 0.9, 0.62)
        for vertex in rock.data.vertices:
            p = vertex.co
            vertex.co = p * (1 + 0.24 * noise.noise(p.normalized() * 1.7 + Vector((u, v, 0))) + 0.07 * noise.noise(p.normalized() * 5 + Vector((v, u, 0))))
        if u < FENCE:
            collider(u - r, v - r * 0.8, u + r, v + r * 0.8)


def yard():
    m = paints()
    turf = land()
    fence(m), bench(m), railway(m), overhead(m), stones(m)
    facts = fountain(m)
    cottage(BARN[:2], BARN[2] - 145, 0.95, m, barn=True)
    for u, v, turn, size in CHALETS:
        cottage((u, v), turn, size, m)
    for u, v, turn in COWS:
        if u < FENCE and abs(v) < 12:
            a = math.radians(turn)
            wide, tall = 1.15 * abs(math.cos(a)) + 0.4 * abs(math.sin(a)), 1.15 * abs(math.sin(a)) + 0.4 * abs(math.cos(a))
            collider(u - wide, v - tall, u + wide, v + tall)
    return turf, facts
