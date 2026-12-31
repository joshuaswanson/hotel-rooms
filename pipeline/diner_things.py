"""What fills the diner: a counter with its stools, booths, a bed made up in the biggest of them, a jukebox, two games, and pie."""

import random

import disco_things
import numpy as np
from diner_house import GLOW, PINK, RIGHT, coded, entrance, inner_leaf, lamp, oblong, script, slab
from diner_plan import *
from disco_house import surface
from kit import *
from kit import _link

disco_things.DISCO = ROOT / "assets" / "diner"


def extent(objects):
    """The least and the most of every coordinate, corner by corner of the mesh itself."""
    ends = []
    for obj in objects:
        flat = np.empty(len(obj.data.vertices) * 3)
        obj.data.vertices.foreach_get("co", flat)
        turned = flat.reshape(-1, 3) @ np.array(obj.matrix_world.to_3x3()).T + np.array(obj.matrix_world.translation)
        ends += [turned.min(0), turned.max(0)]
    return Vector(np.min(ends, axis=0)), Vector(np.max(ends, axis=0))


def prop(name, at, tall=None, wide=None, turn=0.0, tilt=(0, 0), only=None, ratio=1.0, paint=None, sunk=0.0):
    """A found piece, brought to size and stood with the middle of its foot at `at`."""
    objects = disco_things.borrowed(name, Matrix(), only=only, ratio=ratio, paint=paint)
    for stray in [o for o in objects if not o.data.materials]:
        objects.remove(stray)
        bpy.data.objects.remove(stray)
    low, high = extent(objects)
    size = high - low
    scale = tall / size.z if tall else wide / max(size.x, size.y)
    lay = Matrix.Translation(Vector(at) - Vector((0, 0, sunk))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y") @ Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)))
    for obj in objects:
        obj.matrix_world = lay @ obj.matrix_world
    bpy.context.view_layer.update()
    return objects


def ribbed(c, points, z0, z1, mat, pitch=0.032, deep=0.009):
    """Fluted sheet that follows a line on the floor, its outside to the right of the way it goes."""
    points = [Vector((*p, 0)) for p in points]
    ends = np.cumsum([0] + [(b - a).length for a, b in zip(points, points[1:])])
    count = int(ends[-1] / pitch) * 6
    rows = [[], []]
    for k in range(count + 1):
        s = ends[-1] * k / count
        i = min(np.searchsorted(ends, s, side="right") - 1, len(points) - 2)
        way = (points[i + 1] - points[i]).normalized()
        spot = points[i] + way * (s - ends[i]) + Vector((way.y, -way.x, 0)) * deep * abs(math.sin(math.pi * k / 6))
        rows[0].append(spot + Vector((0, 0, z0))), rows[1].append(spot + Vector((0, 0, z1)))
    return surface("fluted", rows, mat, 180)


def counter(c):
    (u0, u1), (v0, v1), top = COUNTER["u"], COUNTER["v"], COUNTER["top"]
    r = (u1 - u0) / 2
    end = [(((u0 + u1) / 2) + r * math.cos(a), v1 - r + r * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
    line = [(u1, v0), *end, (u0, v0)]
    inner = [((u0 + u1) / 2 + (x - (u0 + u1) / 2) * 0.80, y - 0.045 if y > v1 - r else y) for x, y in line]
    slab(inner, 0.10, top - 0.05, c["deep"], "counterbody")
    slab([((u0 + u1) / 2 + (x - (u0 + u1) / 2) * 0.68, y - 0.09 if y > v1 - r else y) for x, y in line], 0, 0.10, c["black"], "counterfoot")
    ribbed(c, inner[:-1], 0.16, 0.60, c["fluting"])
    ribbed(c, inner[:-1], 0.70, top - 0.055, c["fluting"])
    tube([(x, y, 0.65) for x, y in inner[:-1]], 0.012, c["pink"], smooth_path=False, resolution=3)
    slab(line, top - 0.05, top - 0.004, c["laminate"], "countertop")
    slab([((u0 + u1) / 2 + (x - (u0 + u1) / 2) * 0.93, y - 0.022 if y > v1 - r else y) for x, y in line], top - 0.004, top, c["laminate"], "countertopface")
    for z in (top - 0.044, top - 0.027, top - 0.010):
        tube([(x, y, z) for x, y in line], 0.0085, c["chrome"], smooth_path=False, resolution=3)
    pipe([(u1 + 0.10, v0 + 0.02, 0.19), (u1 + 0.10, v1 - r - 0.02, 0.19), (u1 - 0.09, v1 - r - 0.02, 0.19)], 0.021, c["chrome"], bend=0.07)
    for k in range(5):
        v = v0 + 0.2 + (v1 - r - v0 - 0.3) * k / 4
        tube([(u1 + 0.10, v, 0.19), (u1 - 0.09, v, 0.13)], 0.010, c["chrome"], smooth_path=False, resolution=3)
    collider(u0, v0 - 0.02, u1 + 0.02, v1)
    for u, v in STOOLS:
        stool(c, u, v)


def stool(c, u, v):
    lathe([(0, 0), (0.205, 0), (0.205, 0.012), (0.16, 0.035), (0.055, 0.06), (0.040, 0.10), (0.040, 0.60), (0.075, 0.635), (0, 0.635)], (u, v, 0), c["chrome"], segments=48)
    torus(0.155, 0.011, (u, v, 0.27), c["chrome"], segments=48)
    for a in (0, 90):
        box((0.31, 0.016, 0.010), (u, v, 0.27), c["chrome"], rot=(0, 0, a))
    lathe([(0, 0.635), (0.185, 0.635), (0.192, 0.645), (0.192, 0.690), (0.185, 0.700), (0, 0.700)], (u, v, 0), c["chrome"], segments=56)
    for z in (0.655, 0.668, 0.681):
        torus(0.192, 0.004, (u, v, z), c["chrome"], segments=56, sides=8)
    lathe([(0, 0.700), (0.186, 0.700), (0.196, 0.716), (0.194, 0.738), (0.170, 0.760), (0.09, 0.768), (0.006, 0.762), (0, 0.762)], (u, v, 0), c["pinkvinyl"], segments=56, smooth=80)
    sphere(0.012, (u, v, 0.763), c["pinkvinyl"], scale=(1, 1, 0.5), segments=16)
    collider(u - 0.17, v - 0.17, u + 0.17, v + 0.17)


def padded(c, centre, size, count, mat, trim, face=1, name="pad", seed=0):
    """An upright back of stuffed channels, `size` thick, wide and high."""
    thick, wide, high = size
    for k in range(count):
        v = -wide / 2 + wide * (k + 0.5) / count
        cushion((wide / count - 0.002, thick, high), (centre[0] + v, centre[1], centre[2] + high / 2), mat, rot=(-7 * face, 0, 0), puff=0.32, wrinkle=0.004, resolution=12, seed=seed + k, name=name)


def booth(c, middle, seed):
    (u0, u1), wide, top = TABLE["u"], TABLE["wide"], TABLE["top"]
    long = u1 - u0
    for s in (-1, 1):
        near, far = middle + s * 0.52, middle + s * 1.10
        a, b = sorted((near, far))
        span(u0 + 0.02, a, 0.09, u1, b, 0.34, c["tealvinyl"], bevel=0.008), span(u0 + 0.06, a + 0.04, 0, u1, b - 0.02, 0.09, c["black"], bevel=0)
        span(u0 + 0.012, a - 0.004, 0.09, u1, b, 0.115, c["chrome"], bevel=0.003)
        for k in range(2):
            cushion((long / 2 - 0.004, 0.52, 0.16), (u0 + long * (0.25 + 0.5 * k), middle + s * 0.77, 0.42), c["tealvinyl"], puff=0.30, wrinkle=0.008, resolution=20, seed=seed + k + 5 * s, name="boothseat")
        padded(c, ((u0 + u1) / 2, middle + s * 1.035, 0.44), (0.13, long, 0.70), 9, c["tealvinyl"], None, face=-s, name="boothback", seed=seed + 20 + 40 * (s > 0))
        a, b = sorted((middle + s * 1.09, middle + s * 1.15))
        span(u0 + 0.01, a, 0.0, u1, b, 1.14, c["enamel"], bevel=0.006)
        a, b = sorted((middle + s * 0.98, middle + s * 1.155))
        span(u0, a, 1.135, u1, b, 1.160, c["chrome"], bevel=0.009)
        tube([(u0 + 0.005, middle + s * 1.12, 0.01), (u0 + 0.005, middle + s * 1.12, 1.15)], 0.014, c["chrome"], smooth_path=False)
        collider(u0, *sorted((near + s * 0.02, middle + s * 1.15))[:1], u1, sorted((near + s * 0.02, middle + s * 1.15))[1])
    plate(rounded(long, wide, 0.07, centre=((u0 + u1) / 2, middle)), 0.036, Matrix.Translation((0, 0, top - 0.020)), c["laminate"], bevel=0.004, name="boothtop")
    for z in (top - 0.030, top - 0.019, top - 0.008):
        tube([(x, y, z) for x, y in rounded(long + 0.004, wide + 0.004, 0.072, centre=((u0 + u1) / 2, middle))], 0.0062, c["chrome"], closed=True, smooth_path=False, resolution=3)
    lathe([(0, 0), (0.25, 0), (0.25, 0.012), (0.06, 0.05), (0.038, 0.09), (0.038, top - 0.07), (0.14, top - 0.04), (0, top - 0.04)], (u0 + 0.55, middle, 0), c["chrome"], segments=48)
    collider(u0, middle - wide / 2 + 0.04, u1, middle + wide / 2 - 0.04)
    pendant(c, (u0 + 0.55, middle, 1.72), 210)
    dispenser(c, (u1 - 0.12, middle, top))


def pendant(c, at, power, colour="red"):
    u, v, z = at
    lathe([(0.030, 0.17), (0.050, 0.155), (0.075, 0.10), (0.165, 0.045), (0.205, 0.0), (0.199, 0.0), (0.160, 0.039), (0.070, 0.092), (0.030, 0.13)], at, c[colour], segments=56)
    lathe([(0.0, 0.225), (0.022, 0.225), (0.032, 0.16), (0.0, 0.16)], at, c["chrome"], segments=24)
    tube([(u, v, z + 0.22), (u, v, HIGH if BACK + LEDGE < u < FRONT - LEDGE else SOFFIT)], 0.005, c["black"], smooth_path=False, resolution=3)
    sphere(0.042, (u, v, z + 0.045), c["bulb"], segments=20)
    light("SPOT", (u, v, z + 0.02), power, (1.0, 0.72, 0.46), size=0.05, spot=130, blend=0.8)


def dispenser(c, at, sauces=True):
    """Napkins, sugar, salt, pepper, ketchup and mustard, and a menu stood up behind them."""
    u, v, z = at
    span(u - 0.05, v - 0.055, z, u + 0.05, v + 0.055, z + 0.135, c["chrome"], bevel=0.010)
    for s in (-1, 1):
        span(u - 0.035, v + s * 0.0555 - 0.001, z + 0.025, u + 0.035, v + s * 0.0555 + 0.001, z + 0.115, c["paper"], bevel=0)
    lathe([(0, 0), (0.030, 0), (0.033, 0.01), (0.029, 0.09), (0, 0.09)], (u - 0.02, v + 0.115, z), c["plate"], segments=10, smooth=None)
    lathe([(0, 0.09), (0.030, 0.09), (0.030, 0.105), (0.008, 0.118), (0.006, 0.135), (0, 0.135)], (u - 0.02, v + 0.115, z), c["chrome"], segments=24)
    if sauces:
        prop("sauces", (u - 0.02, v - 0.150, z), tall=0.20, turn=100)
    lean = Matrix.Translation((u + 0.062, v + 0.01, z + 0.118)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(82), 4, "X")
    plate(rounded(0.15, 0.23, 0.004), 0.004, lean, c["red"], bevel=0.001)
    for s in (-1, 1):
        picture(lean @ Vector((0, 0, 0.0026 * s)), 0.142, 0.222, lean.to_3x3() @ Vector((0, 0, s)), c["card"], up=lean.to_3x3() @ Vector((0, 1, 0)), name="menucard")


def supper(c):
    """Somebody's order, just set down."""
    top, u = TABLE["top"], TABLE["u"][0]
    m = BOOTHS[0]
    for s, spot in ((1, 0.30), (-1, 0.34)):
        lathe([(0, 0), (0.07, 0), (0.125, 0.014), (0.132, 0.018), (0.122, 0.019), (0.07, 0.006), (0, 0.006)], (u + spot, m + s * 0.17, top), c["plate"], segments=48)
    prop("burger", (u + 0.30, m + 0.17, top + 0.006), wide=0.118, ratio=0.35)
    prop("fries", (u + 0.62, m + 0.02, top), wide=0.185, turn=-20)
    prop("shake", (u + 0.16, m - 0.02, top), tall=0.225, turn=30)
    prop("cherrypie", (u + 0.34, m - 0.17, top + 0.006), wide=0.16, turn=20)
    for middle, v, way in ((u + 0.30, m + 0.17, -90), (u + 0.34, m - 0.17, 90)):
        for k, s in enumerate((1, -1)):
            fork(c, (middle + s * 0.160 * (1 if way > 0 else -1), v, top + 0.002), way + 3 * s, k)
    n = BOOTHS[1]
    lathe([(0, 0), (0.025, 0), (0.038, 0.03), (0.041, 0.085), (0.037, 0.085), (0.033, 0.03), (0, 0.012)], (u + 0.33, n - 0.16, top + 0.012), c["plate"], segments=36)
    lathe([(0, 0.0), (0.05, 0.0), (0.076, 0.012), (0.070, 0.013), (0, 0.006)], (u + 0.33, n - 0.16, top), c["plate"], segments=36)
    lathe([(0, 0.070), (0.0365, 0.070)][::-1], (u + 0.33, n - 0.16, top + 0.012), c["coffee"], segments=30)
    torus(0.022, 0.005, (u + 0.33, n - 0.205, top + 0.057), c["plate"], rot=(0, 90, 0), segments=24)
    plate(rounded(0.21, 0.32, 0.003, centre=(u + 0.36, n + 0.14)), 0.004, Matrix.Translation((0, 0, top + 0.002)), c["paper"], bevel=0)
    slip = picture((u + 0.62, n - 0.10, top + 0.0012), 0.095, 0.165, (0, 0, 1), c["slip"], up=(1, 0.2, 0), name="slip")


def fork(c, at, turn, kind):
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    outline = [(-0.085, -0.006), (0.0, -0.0032), (0.035, -0.0035), (0.05, -0.010), (0.085, -0.010), (0.085, 0.010), (0.05, 0.010), (0.035, 0.0035), (0.0, 0.0032), (-0.085, 0.006)] if kind else [(-0.09, -0.007), (0.01, -0.005), (0.015, -0.009), (0.10, -0.008), (0.112, 0.0), (0.10, 0.008), (-0.09, 0.007)]
    plate(outline, 0.0022, lay, c["chrome"], bevel=0.0006, name="cutlery")


def backbar(c):
    (u0, u1), (v0, v1), top = BACKBAR["u"], BACKBAR["v"], BACKBAR["top"]
    span(u0, v0, 0.10, u1 - 0.02, v1, top - 0.04, c["steel"], bevel=0.005), span(u0, v0, 0, u1 - 0.08, v1, 0.10, c["black"], bevel=0)
    span(u0, v0, top - 0.04, u1, v1 + 0.01, top, c["steel"], bevel=0.008)
    doors = 7
    for k in range(doors):
        a, b = v0 + (v1 - v0) * k / doors, v0 + (v1 - v0) * (k + 1) / doors
        span(u1 - 0.022, a + 0.006, 0.13, u1 - 0.006, b - 0.006, top - 0.06, c["steel"], bevel=0.004)
        span(u1 - 0.006, a + 0.05, top - 0.16, u1 + 0.012, a + 0.19, top - 0.14, c["chrome"], bevel=0.003)
    span(u0, v0, top, u0 + 0.012, v1, 1.10, c["steel"], bevel=0)
    wide = 3.60
    centre = (v0 + v1) / 2
    span(u0, centre - wide / 2 - 0.03, 1.83, u0 + 0.09, centre + wide / 2 + 0.03, 2.50, c["chrome"], bevel=0.010)
    picture((u0 + 0.0915, centre, 2.165), wide, 0.61, (1, 0, 0), c["menu"], name="menu")
    light("AREA", (u0 + 0.12, centre, 2.165), 26, (1.0, 0.94, 0.86), size=0.6, size_y=wide, rot=(0, -90, 0))
    for z in (1.34, 1.62):
        span(u0, v0 + 0.95, z - 0.012, u0 + 0.20, v1 - 0.05, z, c["clear"], bevel=0)
        tube([(u0 + 0.20, v0 + 0.95, z - 0.006), (u0 + 0.20, v1 - 0.05, z - 0.006)], 0.007, c["chrome"], smooth_path=False, resolution=3)
        for v in (v0 + 1.05, centre, v1 - 0.15):
            span(u0, v - 0.006, z - 0.05, u0 + 0.19, v + 0.006, z - 0.012, c["chrome"], bevel=0.002)
    rng = random.Random(12)
    v = v0 + 1.02
    while v < v1 - 0.14:
        kind = rng.random()
        if kind < 0.45:
            lathe([(0, 0), (0.030, 0), (0.030, 0.006), (0.007, 0.014), (0.008, 0.035), (0.024, 0.055), (0.040, 0.15), (0.037, 0.15), (0.021, 0.058), (0, 0.045)], (u0 + 0.10, v, 1.62), c["clear"], segments=28)
        else:
            for k in range(rng.randint(2, 5)):
                lathe([(0, 0), (0.027, 0), (0.040, 0.026), (0.043, 0.055), (0.039, 0.055), (0.036, 0.028), (0, 0.006)], (u0 + 0.10, v, 1.62 + 0.022 * k), c["plate" if kind < 0.75 else "jade"], segments=28)
        if rng.random() < 0.8:
            for k in range(rng.randint(3, 9)):
                lathe([(0, 0), (0.045, 0), (0.078, 0.010), (0.076, 0.012), (0, 0.004)], (u0 + 0.105, v, 1.34 + 0.009 * k), c["plate" if rng.random() < 0.9 else "jade"], segments=32)
        v += rng.uniform(0.115, 0.17)
    prop("fountain", (u0 + 0.30, v0 + 0.42, top), tall=0.66, turn=90)
    brewer(c, (u0 + 0.28, -4.15, top)), brewer(c, (u0 + 0.28, -3.78, top))
    for k, v in enumerate((-3.22, -3.03)):
        mixer(c, (u0 + 0.26, v, top))
    for k, (tall, mat) in enumerate(((0.26, "clear"), (0.21, "clear"), (0.26, "clear"))):
        v = -2.62 + 0.21 * k
        lathe([(0, 0), (0.072, 0), (0.076, 0.012), (0.076, tall - 0.03), (0.06, tall), (0.056, tall), (0.07, tall - 0.035), (0.07, 0.012), (0, 0.010)], (u0 + 0.24, v, top), c[mat], segments=36)
        lathe([(0, tall), (0.062, tall), (0.064, tall + 0.018), (0.02, tall + 0.03), (0.016, tall + 0.05), (0, tall + 0.052)], (u0 + 0.24, v, top), c["chrome"], segments=36)
        candy(c, (u0 + 0.24, v, top + 0.012), 0.064, tall - 0.09, k)
    for k in range(6):
        lathe([(0, 0), (0.027, 0), (0.040, 0.03), (0.042, 0.088), (0.038, 0.088), (0.034, 0.03), (0, 0.012)], (u0 + 0.16 + 0.10 * (k % 2), -1.88 + 0.105 * (k // 2), top), c["plate"], segments=28)
    collider(u0, v0, u1, v1)


def candy(c, at, radius, high, seed):
    rng = random.Random(seed)
    mats = [c["stripes"][0], c["yellow"], c["stripes"][2], c["red"], c["paper"]]
    for k in range(70):
        a, r = rng.uniform(0, math.tau), radius * math.sqrt(rng.random()) * 0.88
        sphere(0.0135, (at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + 0.013 + rng.random() * high), mats[rng.randrange(5)] if seed != 1 else mats[0], segments=8)


def brewer(c, at):
    """Coffee by the pot, and another keeping warm on top."""
    u, v, z = at
    span(u - 0.20, v - 0.10, z, u + 0.20, v + 0.10, z + 0.05, c["steel"], bevel=0.008), span(u - 0.20, v - 0.10, z + 0.05, u - 0.05, v + 0.10, z + 0.36, c["steel"], bevel=0.008)
    span(u - 0.20, v - 0.10, z + 0.32, u + 0.19, v + 0.10, z + 0.43, c["steel"], bevel=0.010)
    lathe([(0.055, 0.0), (0.075, 0.055), (0.0, 0.055)], (u + 0.07, v, z + 0.265), c["black"], segments=32)
    span(u + 0.190, v - 0.03, z + 0.36, u + 0.194, v - 0.01, z + 0.39, c["red"], bevel=0.001), span(u + 0.190, v + 0.02, z + 0.36, u + 0.194, v + 0.04, z + 0.39, c["hot"], bevel=0)
    for x, h, rim in ((u + 0.07, z + 0.052, "black"), (u + 0.02, z + 0.432, "orange")):
        lathe([(0, 0), (0.062, 0), (0.077, 0.03), (0.074, 0.075), (0.046, 0.125), (0.050, 0.150), (0.046, 0.150), (0.042, 0.125), (0.070, 0.073), (0.072, 0.03), (0.058, 0.004), (0, 0.004)], (x, v, h), c["clear"], segments=40)
        lathe([(0, 0.004), (0.058, 0.004), (0.071, 0.03), (0.068, 0.072), (0, 0.072)], (x, v, h), c["coffee"], segments=40)
        band = c["black"] if rim == "black" else material("decafband", (0.85, 0.20, 0.02), 0.4)
        lathe([(0.048, 0.118), (0.052, 0.118), (0.055, 0.152), (0.046, 0.152)], (x, v, h), band, segments=40)
        tube([(x + 0.052, v, h + 0.135), (x + 0.115, v, h + 0.130), (x + 0.120, v, h + 0.05), (x + 0.085, v, h + 0.035)], 0.009, band, resolution=4)


def mixer(c, at):
    u, v, z = at
    lathe([(0, 0), (0.075, 0), (0.080, 0.01), (0.060, 0.035), (0, 0.035)], (u, v, z), c["jade"], segments=36)
    span(u - 0.075, v - 0.030, z + 0.02, u - 0.035, v + 0.030, z + 0.40, c["jade"], bevel=0.012)
    lathe([(0, 0), (0.050, 0), (0.056, 0.02), (0.056, 0.10), (0.040, 0.135), (0, 0.14)], (u - 0.005, v, z + 0.37), c["jade"], segments=36)
    cylinder(0.006, 0.20, (u + 0.01, v, z + 0.28), c["chrome"], segments=12)
    lathe([(0, 0.0), (0.038, 0.0), (0.050, 0.165), (0.053, 0.168), (0.047, 0.165), (0.036, 0.006), (0, 0.006)], (u + 0.012, v, z + 0.065), c["chrome"], segments=36)


def pastry(c):
    """A glass drum of pies, whose shelves go round."""
    u, v = PIES
    z = COUNTER["top"]
    lathe([(0, 0), (0.215, 0), (0.215, 0.05), (0.205, 0.055), (0, 0.055)], (u, v, z), c["chrome"], segments=64)
    lathe([(0, 0.78), (0.205, 0.78), (0.215, 0.785), (0.215, 0.83), (0.20, 0.845), (0, 0.85)], (u, v, z), c["chrome"], segments=64)
    lathe([(0.205, 0.055), (0.205, 0.78)][::-1], (u, v, z), c["clear"], segments=72)
    lathe([(0.10, 0.772), (0.14, 0.772), (0.14, 0.779), (0.10, 0.779)], (u, v, z), c["tubelight"], segments=48)
    light("POINT", (u, v, z + 0.755), 5, (1.0, 0.90, 0.74), size=0.06)
    parts = [cylinder(0.008, 0.72, (u, v, z + 0.415), c["chrome"], segments=16)]
    for k, name in enumerate(("latticepie", "meringue", "cherrypie")):
        h = z + 0.075 + 0.235 * k
        parts.append(lathe([(0, 0), (0.190, 0), (0.190, 0.006), (0, 0.006)], (u, v, h), c["chrome"], segments=56))
        if name != "latticepie":
            parts.append(lathe([(0, 0), (0.105, 0), (0.135, 0.020), (0.130, 0.020), (0.10, 0.003), (0, 0.003)], (u, v, h + 0.006), c["tinfoil"], segments=48))
        parts += prop(name, (u, v, h + 0.010), wide=0.29 if name == "latticepie" else 0.255, turn=40 * k, ratio=0.25 if name != "cherrypie" else 1)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()
    return join_plain(parts, "pies")


def join_plain(objects, name):
    """One moving thing out of made and found pieces, with a map for each."""
    from bake import normalise_layers, project_uvs

    for index, obj in enumerate(objects):
        for modifier in list(obj.modifiers):
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        if obj.type == "CURVE":
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.convert(target="MESH")
        if obj.get("keep_uv"):
            normalise_layers(obj)
        else:
            project_uvs(obj, index)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.name, whole["keep_uv"], whole["scan"] = name, True, True
    return whole


def on_counter(c):
    top = COUNTER["top"]
    prop("till", (1.98, -1.72, top), tall=0.40, turn=-90)
    dispenser(c, (2.02, -2.62, top)), dispenser(c, (2.02, -3.78, top))
    u, v = 2.10, -3.12
    lathe([(0, 0), (0.07, 0), (0.125, 0.014), (0.132, 0.018), (0.122, 0.019), (0.07, 0.006), (0, 0.006)], (u, v, top), c["plate"], segments=48)
    prop("pancakes", (u, v, top + 0.006), wide=0.165)
    fork(c, (u + 0.01, v - 0.17, top + 0.003), 0, 1), fork(c, (u + 0.01, v + 0.17, top + 0.003), 0, 0)
    lathe([(0, 0), (0.025, 0), (0.038, 0.03), (0.041, 0.085), (0.037, 0.085), (0.033, 0.03), (0, 0.012)], (u - 0.10, v - 0.21, top), c["plate"], segments=36)
    lathe([(0, 0.074), (0.0365, 0.074)][::-1], (u - 0.10, v - 0.21, top), c["coffee"], segments=30)
    u, v = 1.95, -2.16
    lathe([(0, 0), (0.07, 0), (0.07, 0.008), (0.02, 0.02), (0.016, 0.09), (0.05, 0.105), (0.16, 0.108), (0.163, 0.118), (0, 0.112)], (u, v, top), c["chrome"], segments=56)
    lathe([(0.150, 0.118), (0.150, 0.20), (0.11, 0.262), (0.03, 0.288), (0, 0.289)][::-1], (u, v, top), c["clear"], segments=56)
    sphere(0.014, (u, v, top + 0.300), c["chrome"], segments=20)
    for k in range(5):
        a = math.tau * k / 5
        prop("donut", (u + 0.088 * math.cos(a), v + 0.088 * math.sin(a), top + 0.114), wide=0.092, turn=70 * k, ratio=0.12)
    prop("donut", (u, v, top + 0.146), wide=0.092, turn=33, ratio=0.12)
    for v in (-2.0, -2.95, -3.9, -4.7):
        pendant(c, (1.98, v, 1.86), 170, "deep")


def horseshoe(c):
    """The corner booth, with its table taken out and a bed made up in it."""
    middle, gap = OPENING
    spread = math.tau - 2 * gap
    start = middle + gap
    arc = lambda r0, r1, n=72: [around(BED, r, a)[:2] for r, turns in ((r1, np.linspace(start, start + spread, n)), (r0, np.linspace(start + spread, start, n))) for a in turns]
    slab(arc(BED_RADIUS + 0.02, SHELL), 0.09, 0.42, c["pinkvinyl"], "shellbase", bevel=0.006), slab(arc(BED_RADIUS + 0.05, SHELL - 0.04), 0, 0.09, c["black"], "shellfoot")
    slab(arc(SHELL - 0.075, SHELL), 0.42, 1.17, c["enamel"], "shellback"), slab(arc(SHELL - 0.21, SHELL + 0.008), 1.165, 1.195, c["chrome"], "shelltrim", bevel=0.007)
    for z in (0.10, 0.42):
        tube([around(BED, SHELL + 0.003, a, z) for a in np.linspace(start, start + spread, 80)], 0.010, c["chrome"], smooth_path=False, resolution=3)
    count = 30
    for k in range(count):
        a = start + spread * (k + 0.5) / count
        cushion((0.155, spread / count * (SHELL - 0.12) - 0.001, 0.76), around(BED, SHELL - 0.140, a, 0.80), c["pinkvinyl"], rot=(0, 7, math.degrees(a)), puff=0.30, wrinkle=0.004, resolution=14, seed=k, name="shellpad")
    for a in (start, start + spread):
        x, y, _ = around(BED, SHELL - 0.105, a)
        way = Matrix.Translation((x, y, 0.64)) @ Matrix.Rotation(a, 4, "Z")
        for obj in (box((0.225, 0.034, 1.09), (0, 0, 0), c["enamel"], bevel=0.008), box((0.235, 0.040, 0.03), (0, 0, 0.54), c["chrome"], bevel=0.006)):
            obj.matrix_world = way @ obj.matrix_world
    base = lathe([(0, 0.10), (BED_RADIUS - 0.03, 0.10), (BED_RADIUS, 0.12), (BED_RADIUS, 0.30), (0, 0.31)], (*BED, 0), c["pinkvinyl"], segments=96)
    lathe([(0, 0), (BED_RADIUS - 0.08, 0), (BED_RADIUS - 0.08, 0.10), (0, 0.10)], (*BED, 0), c["black"], segments=72)
    torus(BED_RADIUS + 0.002, 0.009, (*BED, 0.125), c["chrome"], segments=96)
    mattress = lathe([(0, 0.31), (BED_RADIUS - 0.06, 0.31), (BED_RADIUS - 0.02, 0.35), (BED_RADIUS - 0.02, 0.51), (BED_RADIUS - 0.07, 0.555), (0, BED_TOP)], (*BED, 0), c["sheet"], segments=96)
    lay = lambda out, across: (BED[0] + out * math.cos(middle) - across * math.sin(middle), BED[1] + out * math.sin(middle) + across * math.cos(middle))
    cover = drape(2.10, 1.62, (*lay(0.36, 0), BED_TOP + 0.10), [base, mattress], c["memphis"], frames=62, resolution=0.024, thickness=0.030, wrinkle=0.06, name="bedspread")
    turn = math.degrees(middle) + 90
    tilt = lambda across, back, size, mat, seed, lean=52: pillow(size, (*lay(-back, across), BED_TOP + 0.20), mat, rot=(lean, 0, turn), seed=seed, piped=mat != c["sheet"])
    for s in (-1, 1):
        tilt(s * 0.38, 0.78, (0.72, 0.48, 0.17), c["sheet"], 71 + s)
    tilt(-0.40, 0.55, (0.46, 0.46, 0.15), c["case"][1], 75), tilt(0.38, 0.56, (0.46, 0.46, 0.15), c["case"][0], 77), tilt(0.0, 0.42, (0.44, 0.30, 0.13), c["case"][2], 78, 58)
    prop("walkman", (*lay(0.12, 0.52), BED_TOP + 0.075), wide=0.17, turn=30, tilt=(-90, 0))
    reach = SHELL / math.sqrt(2)
    collider(BED[0] - 0.55, BED[1] - 0.30, FRONT, LEFT), collider(BED[0] - 0.95, BED[1] + 0.25, BED[0], LEFT), collider(BED[0] + 0.1, BED[1] - 0.98, FRONT, BED[1]), collider(BED[0] - 0.72, BED[1] - 0.72, BED[0] + 0.6, BED[1] + 0.6)
    u, v = 2.80, 5.05
    lathe([(0, 0), (0.17, 0), (0.17, 0.012), (0.04, 0.04), (0.025, 0.08), (0.025, 0.56), (0.12, 0.575), (0, 0.575)], (u, v, 0), c["chrome"], segments=40)
    lathe([(0, 0.575), (0.235, 0.575), (0.240, 0.580), (0.240, 0.602), (0.235, 0.607), (0, 0.607)], (u, v, 0), c["laminate"], segments=56)
    torus(0.240, 0.009, (u, v, 0.591), c["chrome"], segments=56)
    lathe([(0, 0), (0.07, 0), (0.075, 0.01), (0.03, 0.03), (0.018, 0.05), (0.018, 0.20), (0, 0.20)], (u + 0.06, v + 0.08, 0.607), c["chrome"], segments=36)
    lathe([(0.165, 0.185), (0.155, 0.21), (0.10, 0.31), (0.04, 0.345), (0, 0.35)][::-1], (u + 0.06, v + 0.08, 0.607), c["shade"], segments=48)
    light("POINT", (u + 0.06, v + 0.08, 0.607 + 0.17), 9, (1.0, 0.62, 0.36), size=0.06)
    collider(u - 0.22, v - 0.22, u + 0.22, LEFT)
    clock(c, (u - 0.08, v - 0.10, 0.607))


def clock(c, at):
    """A clock radio with its hour in red."""
    u, v, z = at
    span(u - 0.10, v - 0.05, z, u + 0.10, v + 0.05, z + 0.065, c["wood"], bevel=0.006)
    span(u - 0.094, v - 0.054, z + 0.006, u + 0.094, v - 0.049, z + 0.060, c["black"], bevel=0.002)
    script_digits(c, "2:15", (u - 0.055, v - 0.0555, z + 0.018), 0.030)


def script_digits(c, text, origin, tall):
    """Seven strokes to a figure."""
    lit = {"2": "abged", "1": "bc", "5": "afgcd", "0": "abcdef"}
    x = 0.0
    for sign in text:
        if sign == ":":
            for h in (0.3, 0.7):
                span(origin[0] + x, origin[1] - 0.0006, origin[2] + tall * h - 0.0015, origin[0] + x + 0.003, origin[1], origin[2] + tall * h + 0.0015, c["hot"], bevel=0)
            x += tall * 0.35
            continue
        w, t = tall * 0.5, tall * 0.09
        bars = {"a": (0, tall - t, w, tall), "b": (w - t, tall / 2, w, tall), "c": (w - t, 0, w, tall / 2), "d": (0, 0, w, t), "e": (0, 0, t, tall / 2), "f": (0, tall / 2, t, tall), "g": (0, tall / 2 - t / 2, w, tall / 2 + t / 2)}
        for key in lit[sign]:
            a, b, p, q = bars[key]
            span(origin[0] + x + a, origin[1] - 0.0006, origin[2] + b, origin[0] + x + p, origin[1], origin[2] + q, c["hot"], bevel=0)
        x += tall * 0.72


def cabinet(c, at, k):
    """An upright game: painted sides, a lit header, a screen that leans back, and a shelf of buttons."""
    u, v = at
    w = CABINET_WIDE
    lay = lambda x, z: (u + x, z)
    profile = [(-0.39, 0.0), (0.27, 0.0), (0.27, 0.10), (0.22, 0.12), (0.22, 0.78), (0.38, 0.86), (0.38, 0.93), (0.16, 1.06), (0.00, 1.54), (0.16, 1.62), (0.19, 1.84), (-0.39, 1.84)]
    for s in (-1, 1):
        side = plate([(-x, z) if s < 0 else (x, z) for x, z in profile], 0.020, Matrix.Translation((u, v + s * (w / 2 - 0.010), 0)) @ Matrix(((-1 if s < 0 else 1, 0, 0, 0), (0, 0, s, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["black"], bevel=0.002, name="cabinetside")
        points = [(u + x * 0.985, v + s * (w / 2 + 0.0008), z) for x, z in profile]
        uvs = [((x + 0.39) / 0.78 if s < 0 else 1 - (x + 0.39) / 0.78, z / 1.84) for x, z in profile]
        art = mesh_object("cabinetart", points, [tuple(range(len(points)))[:: -s]], uvs, material(f"arcadeside{k}", image=f"arcadeside{k}", rough=0.35, coat=0.3), smooth=None)
        art["keep_uv"] = True
        tube([(u + x, v + s * (w / 2 - 0.010), z) for x, z in profile[1:]], 0.0075, c["pinkedge" if k == 0 else "yellow"], smooth_path=False, resolution=3)
    inner = w / 2 - 0.021
    def sheet(a, b, mat, name="cabinetface"):
        quad([(u + a[0], v - inner, a[1]), (u + a[0], v + inner, a[1]), (u + b[0], v + inner, b[1]), (u + b[0], v - inner, b[1])], mat, name)
    sheet((0.25, 0.0), (0.25, 0.11), c["black"]), sheet((0.20, 0.11), (0.20, 0.80), c["black"]), sheet((0.20, 0.79), (0.37, 0.865), c["black"])
    sheet((0.37, 0.865), (0.37, 0.92), c["black"]), sheet((0.37, 0.92), (0.15, 1.045), material("arcadepanel", image="arcadepanel", rough=0.4)), sheet((0.15, 1.045), (-0.015, 1.54), c["black"])
    sheet((0.02, 1.545), (0.155, 1.625), c["black"]), sheet((0.150, 1.625), (0.178, 1.825), material(f"arcadehead{k}", image=f"arcadehead{k}", rough=0.3, glow=(1, 1, 1), power=2.2), "header"), sheet((0.18, 1.83), (-0.39, 1.83), c["black"])
    way = Vector((0.37 - 0.15, 0, 0.92 - 1.045)).normalized()
    out = Vector((-way.z, 0, way.x))
    def knob(along, across, build):
        spot = Vector((u + 0.15, v + across, 1.045)) + way * along
        for obj in build():
            obj.matrix_world = Matrix.Translation(spot) @ Vector((0, 0, 1)).rotation_difference(out).to_matrix().to_4x4() @ obj.matrix_world
    knob(0.14, -0.17, lambda: [cylinder(0.030, 0.006, (0, 0, 0.003), c["chrome"], segments=28), cylinder(0.006, 0.07, (0, 0, 0.04), c["chrome"], segments=12), sphere(0.019, (0, 0, 0.082), c["red"], segments=24)])
    for i in range(3):
        knob(0.13 - 0.02 * (i == 1), 0.06 + 0.075 * i, lambda: [lathe([(0, 0), (0.019, 0), (0.019, 0.006), (0.014, 0.008), (0.014, 0.014), (0, 0.015)], (0, 0, 0), [c["red"], c["yellow"], c["stripes"][2]][i], segments=28)])
    for i in range(2):
        span(u + 0.198, v - 0.13 + 0.16 * i, 0.42, u + 0.206, v - 0.03 + 0.16 * i, 0.60, c["steel"], bevel=0.003)
        span(u + 0.205, v - 0.095 + 0.16 * i, 0.53, u + 0.209, v - 0.065 + 0.16 * i, 0.56, c["hot"], bevel=0.001)
    lean = math.radians(18.4)
    centre = Vector((u + 0.068, v, 1.30))
    facing = Vector((math.cos(lean), 0, math.sin(lean)))
    rise = Vector((-math.sin(lean), 0, math.cos(lean)))
    screen = picture(centre + facing * 0.004, SCREEN["wide"], SCREEN["tall"], facing, material(f"dinerscreen_{k}", (0.01, 0.01, 0.015), 0.15, glow=(0.25, 0.30, 0.55), power=0.9), up=rise, name=f"screen_{k}")
    collider(BACK, v - w / 2, u + 0.34, v + w / 2)
    lamp("POINT", (u + 0.62, v, 1.30), 3.0, GLOW, 2, size=0.2)
    return [*(centre + facing * 0.007), 90 - math.degrees(lean)]


def settled(count, spread, seed, rounds=90):
    """Points on a unit ball or in a unit disc that have pushed each other apart, as things poured into a jar do."""
    rng = np.random.default_rng(seed)
    spots = rng.normal(size=(count, 3))
    if spread == "disc":
        spots = np.column_stack([np.sqrt(rng.random(count)) * np.exp(2j * math.pi * rng.random(count))]).view(float)
    else:
        spots /= np.linalg.norm(spots, axis=1, keepdims=True)
    near = (3.6 if spread == "ball" else 1.9) / math.sqrt(count)
    for _ in range(rounds):
        apart = spots[:, None] - spots[None]
        far = np.linalg.norm(apart, axis=2) + np.eye(count)
        spots = spots + (apart / far[..., None] * np.clip(near - far, 0, None)[..., None]).sum(1) * 0.3
        size = np.linalg.norm(spots, axis=1, keepdims=True)
        spots /= size if spread == "ball" else np.maximum(size, 1)
    return spots


def gumballs(c, at, k):
    """A glass globe of gumballs on a cast-iron stand, a coin a turn."""
    u, v = at
    paint = c["red"] if k == 0 else c["yellow"]
    lathe([(0, 0), (0.122, 0), (0.126, 0.012), (0.118, 0.028), (0.074, 0.044), (0.040, 0.080), (0.027, 0.130), (0.025, 0.36), (0.034, 0.375), (0.034, 0.395), (0.025, 0.41), (0.026, 0.60), (0.042, 0.645), (0.070, 0.660), (0, 0.660)], (u, v, 0), c["black"], segments=40)
    lathe([(0, 0.658), (0.086, 0.658), (0.103, 0.668), (0.106, 0.690), (0.094, 0.716), (0.083, 0.760), (0.080, 0.820), (0.086, 0.880), (0.099, 0.918), (0.104, 0.934), (0.098, 0.946), (0.074, 0.952), (0, 0.952)], (u, v, 0), paint, segments=48)
    lathe([(0.105, 0.926), (0.1085, 0.934), (0.105, 0.942)], (u, v, 0), c["chrome"], segments=48)
    heart, big = Vector((u, v, 1.052)), 0.124
    sphere(big, heart, c["clear"], segments=48, start=12, end=146)
    lathe([(0.030, 1.166), (0.052, 1.166), (0.056, 1.172), (0.053, 1.182), (0.034, 1.196), (0.014, 1.203), (0, 1.204)], (u, v, 0), paint, segments=40)
    cylinder(0.009, 0.016, (u, v, 1.210), c["chrome"], segments=20, bevel=0.002)
    plate([(math.copysign(0.034, x) + 0.008 * math.cos(a), math.copysign(0.046, y) + 0.008 * math.sin(a)) for x, y, a in ((1, 1, 0), (1, 1, 0.8), (1, 1, 1.57), (-1, 1, 1.57), (-1, 1, 2.4), (-1, 1, 3.14), (-1, -1, 3.14), (-1, -1, 3.9), (-1, -1, 4.71), (1, -1, 4.71), (1, -1, 5.5), (1, -1, 6.28))], 0.016, Matrix.Translation((u + 0.084, v, 0.835)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["chrome"], bevel=0.003)
    cylinder(0.026, 0.012, (u + 0.100, v, 0.828), c["steel"], rot=(0, 90, 0), segments=32, bevel=0.002)
    span(u + 0.104, v - 0.024, 0.8225, u + 0.122, v + 0.024, 0.8335, c["chrome"], bevel=0.004)
    span(u + 0.0915, v - 0.0015, 0.862, u + 0.0935, v + 0.0015, 0.880, c["black"], bevel=0)
    span(u + 0.060, v - 0.027, 0.682, u + 0.112, v + 0.027, 0.752, c["chrome"], bevel=0.006)
    span(u + 0.1105, v - 0.020, 0.690, u + 0.1145, v + 0.020, 0.738, c["steel"], bevel=0.0015)
    cylinder(0.0025, 0.046, (u + 0.1145, v, 0.739), c["chrome"], rot=(90, 0, 0), segments=10, bevel=0)
    small, level = 0.0128, 0.046
    shell = settled(230, "ball", 5 + k) * (big - 0.004 - small)
    wide = math.sqrt((big - 0.004 - small) ** 2 - level**2) - small
    spots = [p for p in shell if -0.094 < p[2] < level] + [(*(p * wide), level + 0.004 * math.sin(40 * p[0])) for p in settled(46, "disc", 9 + k)]
    colours = [material(f"gumball{n}", tint, 0.22, coat=0.6) for n, tint in enumerate(((0.75, 0.02, 0.03), (0.86, 0.50, 0.02), (0.05, 0.36, 0.08), (0.04, 0.16, 0.62), (0.82, 0.80, 0.76), (0.85, 0.16, 0.36), (0.84, 0.23, 0.02)))]
    picks = np.random.default_rng(20 + k).permutation(len(spots)) % len(colours)
    for n, mat in enumerate(colours):
        mixed = bmesh.new()
        for spot in [p for p, pick in zip(spots, picks) if pick == n]:
            bmesh.ops.create_icosphere(mixed, subdivisions=2, radius=small, matrix=Matrix.Translation(spot))
            way = Vector(spot).normalized()
            hidden = [f for f in mixed.faces if not f.tag and f.normal.dot(way) < -0.25]
            bmesh.ops.delete(mixed, geom=hidden, context="FACES")
            for face in mixed.faces:
                face.tag = True
        mesh = bpy.data.meshes.new("gumball")
        mixed.to_mesh(mesh), mixed.free()
        _link("gumball", mesh, Matrix.Translation(heart), mat, 180)
    sphere(big - 0.004 - 1.7 * small, heart, material("gumheart", (0.10, 0.02, 0.02), 0.9), segments=24, start=70, end=146)
    collider(u - 0.13, v - 0.13, u + 0.13, v + 0.13)


def amusements(c):
    u, v = JUKEBOX
    prop("jukebox", (u, v, 0), tall=1.58, turn=90, only=["Jukebox_Mat"])
    plate([(-0.30, 0.78), (0.30, 0.78), *((0.30 * math.cos(a), 1.10 + 0.30 * math.sin(a)) for a in np.linspace(0, math.pi, 24))], 0.01, Matrix.Translation((u - 0.10, v, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["black"], bevel=0)
    for k in range(16):
        cylinder(0.088, 0.0022, (u - 0.02, v - 0.15 + 0.020 * k, 1.03), c["black"], rot=(90, 0, 0), segments=32, bevel=0)
    tube([(u - 0.02, v - 0.20, 1.03), (u - 0.02, v + 0.20, 1.03)], 0.010, c["chrome"], smooth_path=False, resolution=3)
    span(u - 0.06, v - 0.24, 0.88, u + 0.08, v + 0.24, 0.93, c["chrome"], bevel=0.006)
    collider(BACK, v - 0.52, u + 0.30, v + 0.52)
    lamp("POINT", (u + 0.55, v, 1.0), 16, GLOW, 2, size=0.35)
    for k, at in enumerate(GUM):
        gumballs(c, at, k)
    return [cabinet(c, at, k) for k, at in enumerate(CABINETS)]


def on_walls(c):
    for k, (u, wide) in enumerate(((3.60, 0.50), (4.28, 0.50), (4.96, 0.50))):
        z = 1.72
        span(u - wide / 2 - 0.02, RIGHT, z - 0.387, u + wide / 2 + 0.02, RIGHT + 0.018, z + 0.387, c["chrome"], bevel=0.004)
        picture((u, RIGHT + 0.0186, z), wide, 0.733, (0, 1, 0), material(f"dinerposter{k}", image=f"dinerposter{k}", rough=0.18, coat=0.5), name="poster")
    tv(c)
    wide = script("comet", (3.62, LEFT - 0.075, 1.86), (1, 0, 0), 0.40, c["pink"], 0.0085, (0, -0.06, 0), c["off"])
    script("diner", (4.02, LEFT - 0.065, 1.50), (1, 0, 0), 0.20, c["teal"], 0.0075, (0, -0.05, 0), c["off"])
    head = Vector((3.36, LEFT - 0.07, 2.10))
    for k, (reach, rise) in enumerate(((1.95, 0.40), (2.10, 0.33), (2.20, 0.26))):
        tube([head + Vector((0.10 + reach * t, 0, 0.10 + 0.03 * (2 - k) + (rise + 0.05) * t**1.2)) for t in np.linspace(0, 1, 9)], 0.0065, c["teal"] if k == 1 else c["pink"], resolution=3)
    tube([head + Vector((0.075 * math.cos(a), 0, 0.075 * math.sin(a))) for a in np.linspace(0, math.tau, 25)[:-1]], 0.0085, c["amber"], closed=True, resolution=3)
    span(0.60, LEFT - 0.045, 0.0, 1.46, LEFT - 0.002, 2.08, c["deep"], bevel=0.006), span(0.55, LEFT - 0.030, 0.0, 1.51, LEFT - 0.001, 2.13, c["chrome"], bevel=0.004)
    span(0.66, LEFT - 0.050, 0.12, 1.40, LEFT - 0.044, 0.30, c["steel"], bevel=0.002), sphere(0.032, (0.70, LEFT - 0.085, 1.02), c["chrome"], segments=24), cylinder(0.012, 0.05, (0.70, LEFT - 0.06, 1.02), c["chrome"], rot=(90, 0, 0), segments=16)
    picture((1.03, LEFT - 0.047, 1.62), 0.42, 0.168, (0, -1, 0), material("dinerrest", image="dinerrest", rough=0.4), name="restrooms")
    prop("payphone", (1.95, LEFT - 0.085, 1.10), tall=0.62, turn=0)
    span(1.70, LEFT - 0.018, 1.02, 2.20, LEFT, 1.80, c["steel"], bevel=0.006)
    for v0, v1 in PANES:
        for k in range(4):
            a = v0 + (v1 - v0) * k / 4
    script("open", (FRONT + 0.03, 2.21, 1.92), (0, 1, 0), 0.17, c["pink"], 0.0065, (0.02, 0, 0), c["off"])
    script("hours", (FRONT + 0.03, 2.27, 1.70), (0, 1, 0), 0.11, c["teal"], 0.0055, (0.02, 0, 0), c["off"])
    script("pie", (FRONT + 0.03, -4.12, 1.66), (0, 1, 0), 0.34, c["pink"], 0.0070, (0.02, 0, 0), c["off"])


def tv(c):
    """Up in the corner, on a bracket."""
    u, v, z = TV
    objects = prop("tv", (u, v, z - 0.21), wide=0.60, turn=-135)
    span(u - 0.24, v - 0.24, z - 0.235, u + 0.24, v + 0.24, z - 0.212, c["black"], bevel=0.004)
    tube([(u + 0.1, v - 0.1, z - 0.23), (FRONT - 0.05, RIGHT + 0.03, z - 0.45)], 0.02, c["black"], smooth_path=False)
    return objects


def order_wheel(c):
    """Tickets, hung where the cook can reach them."""
    u, v, z = 1.60, RIGHT + 0.05, HATCH["z"][1] - 0.05
    for k, x in enumerate((1.10, 1.24, 1.42, 1.95)):
        picture((x, RIGHT + 0.036, 1.745), 0.095, 0.165, (0, 1, 0), c["slip"], name="ticket")
    span(0.95, RIGHT + 0.030, 1.822, 2.25, RIGHT + 0.044, 1.845, c["chrome"], bevel=0.003)
    for x in (1.30, 1.92):
        lathe([(0, 0), (0.07, 0), (0.125, 0.014), (0.132, 0.018), (0.122, 0.019), (0.07, 0.006), (0, 0.006)], (x, RIGHT + 0.10, HATCH["z"][0] - 0.008), c["plate"], segments=48)
        prop("burger", (x, RIGHT + 0.10, HATCH["z"][0] - 0.002), wide=0.115, turn=60 * x, ratio=0.12)


def lay_out(c):
    c |= {
        "shade": material("dinershade", (1.0, 0.45, 0.42), 0.35, glow=(1.0, 0.34, 0.24), power=1.6),
        "pinkedge": material("pinkedge", (0.85, 0.05, 0.32), 0.35),
    }
    counter(c), backbar(c), on_counter(c), horseshoe(c), on_walls(c), order_wheel(c)
    for k, middle in enumerate(BOOTHS):
        booth(c, middle, 100 * k)
    supper(c)
    screens = amusements(c)
    return [inner_leaf(c), entrance(c), pastry(c)], screens
