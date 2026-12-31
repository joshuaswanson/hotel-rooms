"""The impossible house: six walls that are each somebody's floor, and the stairs, arcades and water that join them."""

import json

import bmesh

from hall_plan import *
from kit import *
from mathutils.bvhtree import BVHTree

SIZES = json.loads(find_texture("halltiles.json").read_text())
SLAB = 0.42


def materials():
    return {
        "ivory": material("ivorymarble", scan="ivorymarble", tile=1.7, bump=0.5),
        "jet": material("jetmarble", scan="jetmarble", tile=1.7, bump=0.5),
        "grey": material("greymarble", scan="greymarble", tile=1.7, bump=0.5),
        "stone": material("hallstone", scan="limestone", tile=2.4),
        "ashlar": material("ashlar", scan="ashlar", tile=2.7),
        "paving": material("hallpaving", scan="ashlar", tile=3.3),
        "wet": material("wetstone", scan="limestone", tile=1.7, bump=1.4),
        "bronze": material("darkbronze", (0.11, 0.078, 0.048), 0.36, 0.95),
        "brass": material("hallbrass", (0.62, 0.44, 0.2), 0.24, 1.0),
        "walnut": material("hallwalnut", scan="hallwalnut", tile=1.1, mapping="grain"),
        "pane": material("glass_pane", (1, 1, 1), 0.05, alpha=0.1),
        "walkglass": material("glass_walk", (1, 1, 1), 0.05, alpha=0.1),
    }


def plane(x, y, at):
    """A frame whose flat outlines run along `x` and `y`."""
    x, y = Vector(x), Vector(y)
    return Matrix.Translation(at) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def arch(middle, half, foot, spring, segments=24):
    return [(middle - half, foot), (middle + half, foot)] + [(middle + half * math.cos(a * math.pi / segments), spring + half * math.sin(a * math.pi / segments)) for a in range(segments + 1)]


def standing(level, at, turn=0.0):
    """The frame of something that stands on `level` at a point given in the house's own measurements."""
    return Matrix.Translation(Vector(at)) @ levels[level].frame @ Matrix.Rotation(math.radians(turn), 4, "Z")


def moved(frame, build):
    """Builds something as if on an ordinary floor at the origin, and sets it down where `frame` says with its lights and what blocks the way."""
    before, walls = set(bpy.data.objects), len(colliders)
    result = build()
    bpy.context.view_layer.update()
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = frame @ obj.matrix_world
    kept = colliders[walls:]
    del colliders[walls:]
    return result, kept


def furnish_at(level, at, turn, build):
    frame = standing(level, at, turn)
    result, boxes = moved(frame, build)
    for x0, y0, x1, y1, *_ in boxes:
        levels[level].block(frame @ Vector((x0, y0, 0)), frame @ Vector((x1, y1, 0)))
    return result, frame



def shell(c):
    t, e = 0.5, 0.008
    door = rect(-0.476, -0.02, 0.476, 2.137)
    hole = lambda name, x, y: circle(OCULI[name][1], 96, (OCULI[name][0].dot(Vector(x)), OCULI[name][0].dot(Vector(y))))
    windows = [arch(v, h, SILL, SPRING) for v, h in ARCHES]
    plate(rect(-WIDE - e, LOW - e, WIDE + e, HIGH + e), 0.12, plane(V, Z, (-0.06, 0, 0)), c["ashlar"], holes=[door, *[grow(w, 1.0) for w in windows]], bevel=0.002, name="doorwall")
    plate(rect(-WIDE - e, 2.6, WIDE + e, HIGH + e), 0.42, plane(V, Z, (-0.12 - 0.21, 0, 0)), c["ashlar"], holes=windows, bevel=0.002, name="doorwall")
    niche_ = arch(-9.0, 0.62, LOFT + 0.62, LOFT + 2.0)
    plate(rect(-WIDE - e, LOW - e, WIDE + e, HIGH + e), t, plane(V, Z, (DEEP + t / 2, 0, 0)), c["ashlar"], holes=[hole("far", V, Z), niche_], bevel=0.002, name="farwall")
    plate(rect(-e, LOW - e, DEEP + e, HIGH + e), t, plane(U, Z, (0, -WIDE - t / 2, 0)), c["ashlar"], holes=[hole("right", U, Z)], bevel=0.002, name="rightwall")
    plate(rect(-e, LOW - e, DEEP + e, HIGH + e), t, plane(U, Z, (0, WIDE + t / 2, 0)), c["ashlar"], holes=[hole("left", U, Z)], bevel=0.002, name="leftwall")
    plate(rect(-e, -WIDE - e, DEEP + e, WIDE + e), t, plane(U, V, (0, 0, HIGH + t / 2)), c["ashlar"], holes=[hole("top", U, V)], bevel=0.002, name="ceiling")
    plate(rect(-e, -WIDE - e, DEEP + e, WIDE + e), t, plane(U, V, (0, 0, LOW - t / 2)), c["paving"], holes=[hole("ground", U, V)], bevel=0.002, name="courtyard")
    for x in (-0.31, DEEP + 0.31):
        for y in (-WIDE - 0.31, WIDE + 0.31):
            span(x - 0.3, y - 0.3, LOW - 0.6, x + 0.3, y + 0.3, HIGH + 0.6, c["stone"], bevel=0)["proxy"] = True
    for z in (LOW - 0.31, HIGH + 0.31):
        for x in (-0.31, DEEP + 0.31):
            span(x - 0.3, -WIDE, z - 0.3, x + 0.3, WIDE, z + 0.3, c["stone"], bevel=0)["proxy"] = True
        for y in (-WIDE - 0.31, WIDE + 0.31):
            span(0, y - 0.3, z - 0.3, DEEP, y + 0.3, z + 0.3, c["stone"], bevel=0)["proxy"] = True
    for a, b in ((-4.2, -0.66), (0.66, 4.0)):
        span(-0.004, a, 0.0, 0.009, b, 0.11, c["stone"], bevel=0.003)
    niche(c)
    for v, h in ARCHES:
        window(v, h, c)
    for name, (at, radius) in OCULI.items():
        oculus(at, radius, levels[name], c)
    sides = [(-0.464, -0.01), (-0.464, 2.107), (0.464, 2.107), (0.464, -0.01)]
    outer = [(-0.66, -0.01), (-0.66, 2.32), (0.66, 2.32), (0.66, -0.01)]
    plate([*outer, *sides[::-1]], 0.07, plane(V, Z, (0.03, 0, 0)), c["stone"], bevel=0.012, name="architrave")
    span(-0.02, -0.76, 2.32, 0.12, 0.76, 2.39, c["stone"], bevel=0.012)


def grow(outline, by):
    middle = sum((Vector(p) for p in outline), Vector((0, 0))) / len(outline)
    return [tuple(middle + (Vector(p) - middle) * by) for p in outline]


def niche(c):
    outline = arch(-9.0, 0.62, LOFT + 0.62, LOFT + 2.0)
    plate(grow(outline, 1.06), 0.08, plane(V, Z, (DEEP + 0.54, 0, 0)), c["stone"], bevel=0, name="nicheback")
    span(DEEP - 0.1, -9.78, LOFT + 0.54, DEEP + 0.5, -8.22, LOFT + 0.62, c["stone"], bevel=0.012)
    ring_ = arch(-9.0, 0.74, LOFT + 0.62, LOFT + 2.0)
    plate([*ring_[1:], ring_[0]], 0.07, plane(V, Z, (DEEP - 0.03, 0, 0)), c["stone"], holes=[outline], bevel=0.008, name="nichering")


def window(v, half, c):
    """A tall round-headed window with bronze bars."""
    outline = arch(v, half, SILL, SPRING)
    around = arch(v, half + 0.16, SILL - 0.16, SPRING)
    plate(around, 0.1, plane(V, Z, (0.04, 0, 0)), c["stone"], holes=[outline], bevel=0.012, name="windowring")
    span(-0.3, v - half - 0.3, SILL - 0.2, 0.2, v + half + 0.3, SILL - 0.06, c["stone"], bevel=0.012)
    for k in range(1, 4):
        x = v - half + 2 * half * k / 4
        top = SPRING + math.sqrt(max(half**2 - (x - v) ** 2, 0))
        span(-0.33, x - 0.02, SILL, -0.27, x + 0.02, top, c["bronze"], bevel=0.004)
    for k in range(1, 7):
        z = SILL + 0.92 * k
        reach = half if z < SPRING else math.sqrt(max(half**2 - (z - SPRING) ** 2, 0))
        if reach > 0.2:
            span(-0.325, v - reach, z - 0.018, -0.275, v + reach, z + 0.018, c["bronze"], bevel=0.004)
    plate(grow(outline, 0.998), 0.012, plane(V, Z, (-0.3, 0, 0)), c["pane"], bevel=0, name="windowpane")


def oculus(at, radius, level, c):
    """A round window laid level with the floor it is in, its glass thick enough to stand on."""
    frame = standing(level.name, at)

    def build():
        inner = radius - 0.04
        plate(circle(radius + 0.24, 96), 0.05, Matrix.Translation((0, 0, 0.0)), c["jet"], holes=[circle(radius - 0.001, 96)], bevel=0.006, name="oculusring")
        lathe([(radius, 0.024), (radius - 0.07, 0.024), (radius - 0.07, -0.5), (radius, -0.5)], (0, 0, 0), c["bronze"], segments=96, name="oculusrim")
        count = 3 if radius < 2.1 else 4
        for k in range(-count, count + 1):
            x = k * inner / (count + 0.5)
            reach = math.sqrt(inner**2 - x * x)
            for turn in (False, True):
                size = (2 * reach, 0.045, 0.1) if turn else (0.045, 2 * reach, 0.1)
                box(size, (0, x, -0.037) if turn else (x, 0, -0.037), c["bronze"], bevel=0.004)
        plate(circle(radius - 0.05, 96), 0.02, Matrix.Translation((0, 0, 0.002)), c["walkglass"], bevel=0, name="oculuspane")

    moved(frame, build)



def field(level, outline, scan, c, holes=(), name="field", origin=(0.0, 0.0), size=None, lift=0.006, border=0.2):
    """Animals let into a floor, inside a dark band. Outlines are in the floor's own flat measurements: across, and ahead."""
    wide, tall = size or SIZES[scan]
    frame = Matrix.Translation(level.origin) @ level.frame @ Matrix.Translation((0, 0, lift - 0.006))
    obj = plate(outline, 0.012, frame, material(scan, scan=scan), holes=holes, bevel=0, name=name)
    layer = obj.data.uv_layers.active or obj.data.uv_layers.new(name="UVMap")
    for loop in obj.data.loops:
        x, y, _ = obj.data.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = ((x - origin[0]) / wide, (y - origin[1]) / tall)
    obj["keep_uv"] = True
    if border:
        x0, y0, x1, y1 = min(p[0] for p in outline), min(p[1] for p in outline), max(p[0] for p in outline), max(p[1] for p in outline)
        plate(rect(x0 - border, y0 - border, x1 + border, y1 + border), 0.016, frame, c["jet"], holes=[outline], bevel=0.003, name="border")
    return obj


def flat_of(level, p):
    x, z = level.local(p)
    return x, -z


def fields(c):
    for name, scan, a, b in (
        ("right", "tilefish", (4.4, -WIDE, 5.8), (18.4, -WIDE, 13.2)),
        ("far", "tilegoose", (DEEP, -2.0, -6.8), (DEEP, 9.6, 13.0)),
        ("top", "tilenewt", (2.8, -9.2, HIGH), (18.8, 5.4, HIGH)),
        ("left", "tilegecko", (4.4, WIDE, -6.4), (19.8, WIDE, 8.4)),
    ):
        level = levels[name]
        p, q = flat_of(level, a), flat_of(level, b)
        outline = rect(min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))
        at, radius = OCULI[name]
        field(level, outline, scan, c, holes=[circle(radius + 0.22, 96, flat_of(level, at))], name=f"{name}field")
    terrace = levels["terrace"]
    for k in range(2):
        v = -4.0 if k == 0 else 0.0
        field(terrace, rect(0.06, v, 5.6, v + 4.0), f"tilegrow{k}", c, origin=(0, -4.2 + 4.2 * k), size=(5.6, 4.2), border=0, name="growing")
    field(terrace, rect(5.6, -4.0, 6.62, 4.0), "tilelizard", c, border=0, name="lizards")
    line = lambda x0, y0, x1, y1: plate(rect(x0, y0, x1, y1), 0.012, Matrix(), c["jet"], bevel=0.002, name="border")
    line(0.06, -4.2, 6.82, -4.0), line(0.06, 4.0, 6.82, 4.2), line(6.62, -4.0, 6.82, 4.0)



def balustrade(a, b, up, c, posts=(True, True)):
    """Square uprights between a plinth and a coping, with a pier at either end."""
    a, b, up = Vector(a), Vector(b), Vector(up)
    long = (b - a).length
    if long < 0.12:
        return
    along = (b - a).normalized()
    frame = plane(along, up, a)
    slab = lambda x0, y0, x1, y1, thick, mat: box((x1 - x0, y1 - y0, thick), ((x0 + x1) / 2, (y0 + y1) / 2, 0), mat, bevel=0.007)

    def build():
        slab(0, 0, long, 0.13, 0.19, c["stone"]), slab(0, 0.80, long, 0.92, 0.23, c["stone"])
        count = max(1, round((long - 0.1) / 0.24))
        for k in range(count):
            x = (k + 0.5) * long / count
            slab(x - 0.045, 0.125, x + 0.045, 0.805, 0.09, c["stone"])

    moved(frame, build)
    for end, wanted in ((a, posts[0]), (b, posts[1])):
        if wanted:
            pier(end, up, along, c)


def slim(a, b, up, c, tall=0.94):
    """A walnut handrail on bronze uprights, which hides nothing."""
    a, b, up = Vector(a), Vector(b), Vector(up)
    long, way = (b - a).length, (b - a).normalized()
    tube([a + up * tall, b + up * tall], 0.03, c["walnut"], smooth_path=False, resolution=5, name="handrail")
    for h in (0.12, 0.38, 0.64):
        tube([a + up * h, b + up * h], 0.009, c["bronze"], smooth_path=False, resolution=3, name="midrail")
    count = max(1, round(long / 0.9))
    for k in range(count + 1):
        p = a + way * long * k / count
        tube([p, p + up * tall], 0.014, c["bronze"], smooth_path=False, resolution=3, name="railpost")
        sphere(0.045 if k in (0, count) else 0.0, p + up * tall, c["brass"], segments=20, name="railend") if k in (0, count) else None


def kerb(a, b, up, c, tall=0.46):
    """A low solid wall with a coping."""
    a, b, up = Vector(a), Vector(b), Vector(up)
    long, way = (b - a).length, (b - a).normalized()
    moved(plane(way, up, a), lambda: (box((long, tall, 0.2), (long / 2 - 0.1, tall / 2, 0), c["stone"], bevel=0.008), box((long, 0.07, 0.28), (long / 2 - 0.14, tall + 0.035, 0), c["stone"], bevel=0.012)))


def pier(at, up, along, c, tall=1.02):
    moved(plane(along, up, at), lambda: (box((0.26, tall, 0.26), (0, tall / 2, 0), c["stone"], bevel=0.01), box((0.32, 0.07, 0.32), (0, tall + 0.03, 0), c["stone"], bevel=0.012)))


def parapets(c):
    on = lambda up, *height: lambda chain: [Vector(p) if len(p) == 3 else Vector((*p, height[0])) for p in chain]
    floor, roof, low = on(GROUND, 0.0), ROOF["at"].z, DUCT["low"]
    for chain in ([(7, -0.1), (7, -7.0)], [(8.4, -0.1), (8.4, 1.3), (7, 1.3), (7, 4.2)]):
        chain = floor(chain)
        for a, b in zip(chain, chain[1:]):
            slim(a, b, GROUND, c)
    stone = [
        (GROUND, 0.0, [(7, 4.2), (0.14, 4.2)]), (GROUND, 0.0, [(7, -8.6), (2.2, -8.6), (2.2, -9.25)]), (GROUND, 0.0, [(0.7, -10.8), (0.7, -4.2), (0.14, -4.2)]),
        (GROUND, LOFT, [(10.3, -7.0), (15, -7.0), (15, -3.1), (16.95, -3.1)]), (GROUND, LOFT, [(10.3, -8.4), (15, -8.4), (15, -10.85)]),
        (GROUND, low, [(8.3, 4.3), (8.3, 2.4), (10.1, 2.4)]), (GROUND, low, [(10.1, 3.8), (10.1, 4.3)]),
        (GROUND, EXIT.z, [(8.3, 7.4), (6.7, 7.4), (6.7, 8.6)]),
        (TOP, 0, [(10.2, 1.75, 8.4), (10.2, -2.6, 8.4), (15.0, -2.6, 8.4), (15.0, 3.4, 8.4), (10.2, 3.4, 8.4), (10.2, 3.25, 8.4)]),
        (RIGHT, 0, [(9.2, -7, 6.0), (9.2, -7, 5.9), (13.0, -7, 5.9), (13.0, -7, 9.3), (9.2, -7, 9.3), (9.2, -7, 7.4)]),
    ]
    for up, height, chain in stone:
        chain = on(up, height)(chain)
        for k, (a, b) in enumerate(zip(chain, chain[1:])):
            balustrade(a, b, up, c, posts=(True, k == len(chain) - 2))
    for chain in ([(7, -3.4), (7, -6.5), (16.5, -6.5), (16.5, 1.5), (8.5, 1.5), (8.5, -3.4)], [(9.9, -5.1), (15.1, -5.1), (15.1, 0.1), (9.9, 0.1), (9.9, -5.1)]):
        chain = on(GROUND, roof)(chain)
        for a, b in zip(chain, chain[1:]):
            kerb(a, b, GROUND, c)



def steps(count, run, rise, start=0.0):
    points = []
    for k in range(count):
        points += [(run * k / count, rise * k / count), (run * k / count, rise * (k + 1) / count)]
    return [*points, (run, rise)]


def flight_frame(f):
    """Outlines run ahead and up, and the thickness goes across."""
    return plane(f.ahead, f.up, f.foot)


def two_toned(obj, way, riser):
    """Risers in another stone, so that whoever takes them for treads has a floor of their own."""
    obj.data.materials.append(riser)
    turned = obj.matrix_world.to_3x3()
    for face in obj.data.polygons:
        if abs((turned @ face.normal).normalized().dot(way)) > 0.9 and face.area < 0.5:
            face.material_index = 1


def rail(f, c, foot=0.12, normal=None):
    """A walnut handrail on bronze uprights, square to the slope so that it serves both floors."""
    slope = (f.ahead * f.run + f.up * f.rise).normalized()
    out = normal or slope.cross(f.side) * (1 if slope.cross(f.side).dot(f.up) > 0 else -1)
    long = math.hypot(f.run, f.rise)
    for side in (-1, 1):
        base = f.foot + f.side * side * (f.wide / 2 - 0.055)
        ends = [base + slope * s + out * 0.86 for s in (0.18, long - 0.18)]
        tube(ends, 0.03, c["walnut"], smooth_path=False, resolution=5, name="handrail")
        tube([p - out * 0.36 for p in ends], 0.009, c["bronze"], smooth_path=False, resolution=3, name="midrail")
        count = max(2, round(long / 0.85))
        for k in range(count + 1):
            s = 0.18 + (long - 0.36) * k / count
            tube([base + slope * s - out * 0.05, base + slope * s + out * 0.86], 0.013, c["bronze"], smooth_path=False, resolution=3, name="railpost")
        for p in ends:
            sphere(0.052, p, c["brass"], segments=20, name="railend")


def stairs(c):
    for f in flights:
        frame = flight_frame(f)
        if f.kind == "shared":
            holes = [circle(0.95, 48, (f.run - 1.62, 1.62))] if f.run > 4 else []
            body = plate([(0, 0), *steps(f.steps, f.run, f.rise)[1:], (f.run, 0)], f.wide, frame, c["ivory"], holes=holes, bevel=0.006, name="sharedstair")
            two_toned(body, f.ahead, c["grey"])
            rail(f, c)
        elif f.kind == "stair":
            top = steps(f.steps, f.run, f.rise)
            if f.name == "groundTerrace":
                holes = [arch(a, h, 0.012, s) for a, h, s in ((4.6, 0.8, 0.9), (7.1, 0.95, 2.2), (9.7, 1.05, 3.6))]
                body = plate([(0, 0), *top[1:], (f.run, 0)], f.wide, frame, c["ashlar"], holes=holes, bevel=0.006, name="longstair")
            elif f.name == "groundLanding":
                body = plate([(0, 0), *top[1:], (f.run, 0)], f.wide, frame, c["ashlar"], holes=[arch(3.7, 0.7, 0.012, 0.75)], bevel=0.006, name="longstair")
            else:
                drop = 0.42
                body = plate([(0, -0.02), *top[1:], (f.run, f.rise - drop), (0.25, -drop + 0.02), (0, -drop + 0.1)], f.wide, frame, c["stone"], bevel=0.006, name="stairflight")
            two_toned(body, f.ahead, c["grey"])
            rail(f, c, normal=f.up)
        elif f.kind == "penrose":
            tread, riser = f.run / f.steps, ROOF["riser"]
            top = []
            for k in range(f.steps):
                top += [(tread * k, 0.0), (tread * k, riser)]
            body = plate([(0, -SLAB), *top, (f.run, 0.0), (f.run, -SLAB)], f.wide, frame, c["ivory"], bevel=0.005, name="endless")
            two_toned(body, f.ahead, c["grey"])
        elif f.kind == "channel":
            channel(f, c)


def channel(f, c):
    """A gutter whose walls step down the way the water runs, though all of it climbs."""
    frame = flight_frame(f)
    slope = f.rise / f.run
    line = lambda a: a * slope
    plate([(0, 0), (f.run, f.rise), (f.run, f.rise - 0.296), (0, -0.296)], 2 * DUCT["inner"] + 0.04, frame, c["wet"], bevel=0.003, name="channelbed")
    count = max(1, round(f.run / 1.1))
    outline = [(0, -0.3)]
    for k in range(count):
        a, b = f.run * k / count, f.run * (k + 1) / count
        outline += [(a, line(a) + (0.72 if k else 0.60)), (b, line(a) + 0.60)]
    outline += [(f.run, f.rise - 0.3)]
    for side in (-1, 1):
        plate(outline, 0.16, plane(f.ahead, f.up, f.foot + f.side * side * (DUCT["inner"] + 0.08)), c["stone"], bevel=0.008, name="channelwall")



def arcade(a, b, foot, head, count, half, spring, c, thick=0.42, tiers=1, name="arcade"):
    """A wall pierced by `count` round arches, once or twice over."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    long = (b - a).length
    holes, tall = [], (head - foot) / tiers
    for tier in range(tiers):
        base = foot + tall * tier
        for k in range(count):
            middle = long * (k + 0.5) / count
            holes.append(arch(middle, half, base + (0.0 if tier == 0 else 0.35) + 0.0001, base + spring))
    outline = rect(0, foot - 0.02, long, head)
    plate(outline, thick, plane((b - a).normalized(), Z, a), c["ashlar"], holes=[grow(h, 0.9999) for h in holes], bevel=0.004, name=name)
    for tier in range(tiers):
        z = foot + tall * tier + spring
        for k in range(count + 1):
            x = [max(0, long * k / count - (long / count / 2 - half)), min(long, long * k / count + (long / count / 2 - half))]
            p, q = a + (b - a).normalized() * x[0], a + (b - a).normalized() * x[1]
            moved(plane((b - a).normalized(), Z, (p + q) / 2 + Z * z), lambda w=x[1] - x[0]: box((w + 0.05, 0.1, thick + 0.1), (0, -0.05, 0), c["stone"], bevel=0.012))


#: The walls under the bridge step back round the corner of the rooftop stair: from, to, arches and half an arch.
BRIDGE_WALLS = (((15.21, -10.98), (15.21, -6.66), 2, 0.8), ((15.42, -6.87), (16.66, -6.87), 1, 0.36), ((16.87, -7.08), (16.87, -3.1), 2, 0.74), ((17.08, -3.31), (21.98, -3.31), 2, 0.95))


def supports(c):
    slab = lambda x0, y0, x1, y1, z, mat=c["paving"], thick=SLAB: span(x0, y0, z - thick, x1, y1, z, mat, bevel=0.008)
    slab(0, -4.2, 7, 4.2, 0), slab(3.0, -8.6, 7, -4.2, 0), slab(0.7, -10.98, 2.2, -4.2, 0), slab(2.2, -8.6, 3.0, -4.2, 0), slab(6.98, -0.1, 8.4, 1.3, 0)
    under = -SLAB
    arcade((6.79, -8.6), (6.79, 4.2), LOW, under, 5, 0.95, 5.6, c)
    arcade((0.05, 3.99), (6.58, 3.99), LOW, under, 3, 0.8, 5.6, c)
    arcade((2.4, -8.39), (6.58, -8.39), LOW, under, 2, 0.8, 5.6, c)
    for y in (-0.1, 1.3):
        corbel((6.98, y + (0.2 if y < 0 else -0.2), under), U, 1.2, c)
    slab(10.3, -8.4, 15, -7.0, LOFT), slab(15, -10.98, 21.98, -3.1, LOFT)
    for a, b, count, wide in BRIDGE_WALLS:
        arcade(a, b, LOW, LOFT - SLAB, count, wide, 3.4, c, tiers=2)
    for y in (-5.09, -3.31):
        corbel((16.66, y, LOFT - SLAB), -U, 1.5, c)
    for x in (10.62,):
        span(x - 0.3, -8.3, LOW, x + 0.3, -7.1, LOFT - SLAB, c["ashlar"], bevel=0.01)
        levels["ground"].block((x - 0.3, -8.3, LOW), (x + 0.3, -7.1, LOW))
    at, half, lane = ROOF["at"], ROOF["half"], ROOF["lane"]
    z = at.z
    for x in (-1, 1):
        for y in (-1, 1):
            m = at + Vector((x, y, 0)) * (half - lane / 2)
            slab(m.x - lane / 2, m.y - lane / 2, m.x + lane / 2, m.y + lane / 2, z, c["ivory"])
    slab(7.0, -6.5, 8.5, -5.1, z, c["ivory"]), slab(7.0, -5.1, 8.5, -3.4, z, c["ivory"])
    corners = [(at.x - half, at.y - half), (at.x + half, at.y - half), (at.x + half, at.y + half), (at.x - half, at.y + half)]
    inner = [(at.x + (x - at.x) * (half - lane) / half, at.y + (y - at.y) * (half - lane) / half) for x, y in corners]
    for ring_, count, inset in ((corners, 4, -0.2), (inner, 3, 0.2)):
        for k in range(4):
            p, q = Vector(ring_[k]), Vector(ring_[(k + 1) % 4])
            way = (q - p).normalized()
            inward = Vector((-way.y, way.x)) * -inset
            arcade(p + inward + way * abs(inset), q + inward - way * abs(inset), LOW, z - SLAB, count, 0.68 if count == 4 else 0.58, 3.7, c, thick=0.4)
    for x in (7.2,):
        span(x - 0.2, -6.5, LOW, x + 0.2, -5.1, z - SLAB, c["ashlar"], bevel=0.01)
        levels["ground"].block((x - 0.2, -6.5, LOW), (x + 0.2, -5.1, LOW))
    ground = levels["ground"]
    piers = lambda a, b, count, half: [ground.block(*bounds) for bounds in feet(a, b, count, half)]
    piers((6.79, -8.6), (6.79, 4.2), 5, 0.95), piers((0.05, 3.99), (6.58, 3.99), 3, 0.8), piers((2.4, -8.39), (6.58, -8.39), 2, 0.8)
    for wall in BRIDGE_WALLS:
        piers(*wall)
    for ring_, count, half_, inset in ((corners, 4, 0.68, -0.2), (inner, 3, 0.58, 0.2)):
        for k in range(4):
            p, q = Vector(ring_[k]), Vector(ring_[(k + 1) % 4])
            way = (q - p).normalized()
            inward = Vector((-way.y, way.x)) * -inset
            piers(p + inward + way * abs(inset), q + inward - way * abs(inset), count, half_)


def hung(c):
    """Two more buildings: one stands on the ceiling and one on the right-hand wall."""
    for level, u0, u1, y0, y1, foot, stand_ in (("hanging", 10.2, 15.0, -2.6, 3.4, HIGH, lambda x, y, h: Vector((x, y, HIGH - h))), ("sideways", 9.2, 13.0, 5.9, 9.3, -WIDE, lambda x, y, h: Vector((x, -WIDE + h, y)))):
        up = levels[level].up
        tall = 5.6 if level == "hanging" else 4.0
        x_, y_ = U, (V if level == "hanging" else Z)
        middle = stand_((u0 + u1) / 2, (y0 + y1) / 2, tall - SLAB / 2)
        moved(plane(x_, y_, middle), lambda: box((u1 - u0, y1 - y0, SLAB), (0, 0, 0), c["paving"], bevel=0.008))
        base = levels["top" if level == "hanging" else "right"]
        for p, q, count in (((u0 + 0.2, y0), (u0 + 0.2, y1), round((y1 - y0) / 2)), ((u1 - 0.2, y0), (u1 - 0.2, y1), round((y1 - y0) / 2)), ((u0 + 0.42, y0 + 0.2), (u1 - 0.42, y0 + 0.2), 2), ((u0 + 0.42, y1 - 0.2), (u1 - 0.42, y1 - 0.2), 2)):
            a, b = stand_(*p, 0), stand_(*q, 0)
            long = (b - a).length
            half = min(0.78, long / count / 2 - 0.22)
            outline = rect(0, -0.02, long, tall - SLAB)
            plate(outline, 0.4, plane((b - a).normalized(), up, a), c["ashlar"], holes=[arch(long * (k + 0.5) / count, half, 0.0001, tall - SLAB - half - 0.45) for k in range(count)], bevel=0.004, name="arcade")
            way = (b - a).normalized()
            aside = way.cross(up) * 0.2
            for k in range(count + 1):
                x0, x1 = max(0, long * k / count - (long / count / 2 - half)), min(long, long * k / count + (long / count / 2 - half))
                base.block(a + way * x0 - aside, a + way * x1 + aside)


def feet(a, b, count, half, thick=0.42):
    a, b = Vector((*a, 0)), Vector((*b, 0))
    way, long = (b - a).normalized(), (b - a).length
    aside = Vector((-way.y, way.x, 0)) * thick / 2
    for k in range(count + 1):
        x0, x1 = max(0, long * k / count - (long / count / 2 - half)), min(long, long * k / count + (long / count / 2 - half))
        yield a + way * x0 - aside + Z * LOW, a + way * x1 + aside + Z * LOW


def corbel(at, way, reach, c):
    outline = [(0, 0), (reach, 0), (reach, -0.12)] + [(reach * (1 - math.sin(t * math.pi / 24)), -0.12 - (reach * 0.95) * (1 - math.cos(t * math.pi / 24))) for t in range(1, 13)]
    plate(outline, 0.3, plane(way, Z, at), c["stone"], bevel=0.01, name="corbel")


def aqueduct_work(c):
    half = DUCT["half"]
    ground = levels["ground"]
    for k, p in enumerate(DUCT["places"]):
        edge = half - 0.003
        span(p.x - edge, p.y - edge, p.z - 0.296, p.x + edge, p.y + edge, p.z, c["wet"], bevel=0.003)
        came = (p - DUCT["places"][k - 1]) if k else None
        goes = (DUCT["places"][k + 1] - p) if k < 8 else Vector((-1, 0, 0))
        open_ = lambda way: goes.dot(way) > 0.5 or came is not None and came.dot(way) < -0.5 or k == 0 and way in (-U, -V) or k == 7 and way == -U
        closed = [way for way in (U, -U, V, -V) if not open_(way)]
        for way in closed:
            aside = Vector((abs(way.y), abs(way.x), 0))
            trim = lambda end: 0.16 if way.y and end in closed else 0.0
            mid = p + way * (DUCT["inner"] + 0.08)
            thick = Vector((abs(way.x), abs(way.y), 0)) * 0.08
            a, b = mid - aside * (half - trim(-aside)) - thick, mid + aside * (half - trim(aside)) + thick
            span(a.x, a.y, p.z - 0.3, b.x, b.y, p.z + 0.62, c["stone"], bevel=0.008)
        if k == 0:
            wall = p.y - DUCT["inner"] - 0.08
            span(p.x - half, wall - 0.08, p.z - 0.3, p.x - 0.47, wall + 0.08, p.z + 0.62, c["stone"], bevel=0.008)
            span(p.x + 0.47, wall - 0.08, p.z - 0.3, p.x + half, wall + 0.08, p.z + 0.62, c["stone"], bevel=0.008)
    span(8.39 - 0.1, 7.41, EXIT.z - 0.02, 8.41, 8.59, EXIT.z + 0.13, c["stone"], bevel=0.006)
    span(6.6, 7.4, EXIT.z - 0.3, 8.39, 8.6, EXIT.z, c["paving"], bevel=0.008)
    span(8.3, 2.4, DUCT["low"] - 0.3, 10.1, 4.39, DUCT["low"], c["paving"], bevel=0.008)
    span(8.3, 2.4, LOW, 8.7, 3.8, DUCT["low"] - 0.3, c["ashlar"], bevel=0.01)
    ground.block((8.3, 2.4, LOW), (10.1, 3.8, LOW))
    pillar, out = 0.14, half + 0.15
    for number, (us, vs, tops, roof) in enumerate((((9.0,), (5.0, 8.0), 7.0, (9.0, 6.5)), ((19.0,), (5.0, 8.0), 5.4, (19.0, 6.5)))):
        for u in us:
            for v in vs:
                for s in (-1, 1):
                    for t in (-1, 1):
                        x, y = u + s * out, v + t * out
                        span(x - pillar, y - pillar, LOW, x + pillar, y + pillar, tops, c["stone"], bevel=0.012)
                        span(x - pillar - 0.05, y - pillar - 0.05, LOW, x + pillar + 0.05, y + pillar + 0.05, LOW + 0.3, c["stone"], bevel=0.012)
                        span(x - pillar - 0.05, y - pillar - 0.05, tops - 0.16, x + pillar + 0.05, y + pillar + 0.05, tops, c["stone"], bevel=0.012)
                        ground.block((x - pillar - 0.05, y - pillar - 0.05, LOW), (x + pillar + 0.05, y + pillar + 0.05, LOW))
                        if number == 0 and v == 5.0 and t < 0:
                            levels["landing"].block((x - pillar, y - pillar, 0), (x + pillar, y + pillar, 0))
        u, v = roof
        span(u - 1.12, v - 2.62, tops, u + 1.12, v + 2.62, tops + 0.26, c["stone"], bevel=0.015)
        span(u - 1.0, v - 2.5, tops + 0.26, u + 1.0, v + 2.5, tops + 0.42, c["stone"], bevel=0.015)
        for k in range(3):
            w = 0.95 - 0.2 * k
            span(u - w, v - w, tops + 0.42 + 0.16 * k, u + w, v + w, tops + 0.58 + 0.16 * k, c["ivory"], bevel=0.01)
    basin(c)


WHEEL = {"at": Vector((7.42, 5.0, -3.42)), "radius": 1.16, "wide": 0.62}


def basin(c):
    """The trough the wheel stands in, which spills into the beginning of the channel."""
    z, floor = DUCT["low"], -4.72
    u0, u1, v0, v1 = 6.0, 8.40, 4.39, 5.61
    span(u0, v0, floor - 0.3, u1, v1, floor, c["wet"], bevel=0.003)
    for a, b in (((u0, v0), (u1, v0 + 0.16)), ((u0, v1 - 0.16), (u1, v1)), ((u0, v0 + 0.16), (u0 + 0.16, v1 - 0.16))):
        span(*a, floor - 0.3, *b, z + 0.66, c["stone"], bevel=0.008)
    for x in (u0 + 0.35,):
        span(x - 0.35, v0, LOW, x + 0.35, v1, floor - 0.3, c["ashlar"], bevel=0.01)
        levels["ground"].block((x - 0.35, v0, LOW), (x + 0.35, v1, LOW))
    at = WHEEL["at"]
    for v in (v0 + 0.08, v1 - 0.08):
        span(at.x - 0.11, v - 0.075, z + 0.6, at.x + 0.11, v + 0.075, at.z + 0.14, c["bronze"], bevel=0.01)


def wheel(c):
    from corridor_door import join_leaf

    at, radius, wide = WHEEL["at"], WHEEL["radius"], WHEEL["wide"]
    wood = c["walnut"]
    frame = plane(U, Z, at)
    parts = []
    for side in (-1, 1):
        shift = Matrix.Translation(V * side * (wide / 2 - 0.03))
        parts.append(plate(circle(radius, 72), 0.05, shift @ frame, wood, holes=[circle(radius - 0.2, 72)], bevel=0.004, name="wheelrim"))
        for k in range(8):
            a = k * math.tau / 8
            way = U * math.cos(a) + Z * math.sin(a)
            parts.append(plate(rect(0.08, -0.04, radius - 0.15, 0.04), 0.045, shift @ plane(way, V.cross(way), at), wood, bevel=0.004, name="spoke"))
    for k in range(20):
        a = k * math.tau / 20
        way, round_ = U * math.cos(a) + Z * math.sin(a), U * -math.sin(a) + Z * math.cos(a)
        parts.append(box((0.26, wide - 0.08, 0.022), (0, 0, 0), wood, bevel=0.003))
        parts[-1].matrix_world = plane(way * 0.86 + round_ * 0.5, V, at + way * (radius - 0.12))
        parts.append(box((0.2, wide - 0.08, 0.02), (0, 0, 0), wood, bevel=0.003))
        parts[-1].matrix_world = plane(round_, V, at + way * (radius - 0.21))
    parts.append(cylinder(0.045, 1.16, at, c["bronze"], rot=(90, 0, 0), name="axle"))
    parts.append(cylinder(0.13, wide + 0.04, at, wood, rot=(90, 0, 0), name="hub"))
    return join_leaf(parts, "millwheel", tuple(at))


CUT = ("stairflight", "longstair", "sharedstair", "endless", "arcade", "ceiling", "courtyard", "farwall", "leftwall", "rightwall", "nichering", "wheelrim", "channel", "star", "cubes")


def face_outwards(obj):
    """Blender turns the walls of some cut-out shapes inwards, and a wall seen from behind bakes black."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    tree, left = BVHTree.FromBMesh(bm), set(bm.faces)
    while left:
        patch, edge = set(), [left.pop()]
        while edge:
            face = edge.pop()
            patch.add(face)
            for beside in {f for e in face.edges if e.is_contiguous for f in e.link_faces} & left:
                left.discard(beside), edge.append(beside)
        inwards = 0.0
        for face in sorted(patch, key=lambda f: -f.calc_area())[:15]:
            way, at, crossed = (face.normal + Vector((0.0123, 0.0211, 0.0177))).normalized(), face.calc_center_median(), 0
            at = at + face.normal * 2e-4
            while crossed < 80:
                hit = tree.ray_cast(at, way)[0]
                if hit is None:
                    break
                at, crossed = hit + way * 2e-4, crossed + 1
            inwards += face.calc_area() * (1 if crossed % 2 else -1)
        if inwards > 0:
            bmesh.ops.reverse_faces(bm, faces=list(patch))
    bm.to_mesh(obj.data)
    bm.free()


def build(c):
    shell(c), fields(c), supports(c), hung(c), stairs(c), parapets(c), aqueduct_work(c)
    return wheel(c)


TONES = {"ashlar": ("ashlar", 2.7), "hallstone": ("limestone", 2.4)}


def dress(c):
    """Sets everything the right way out and gives each pair of opposite directions its own tone of stone, as a draughtsman shades a solid."""
    bpy.context.view_layer.update()
    toned = {name: [material(f"{name}_{way}", scan=scan, tile=tile, tint=tint) for way, tint in (("mid", (0.70, 0.685, 0.655)), ("deep", (0.43, 0.425, 0.42)))] for name, (scan, tile) in TONES.items()}
    for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
        if obj.name.startswith(CUT):
            face_outwards(obj)
        slots = obj.data.materials
        if not slots or slots[0] is None or slots[0].name not in toned:
            continue
        first, turned = len(slots), obj.matrix_world.to_3x3()
        for mat in toned[slots[0].name]:
            slots.append(mat)
        for face in obj.data.polygons:
            way = turned @ face.normal
            if face.material_index == 0 and abs(way.z) < 0.7 * way.length:
                face.material_index = first + (abs(way.y) > abs(way.x))
