"""What guests and staff leave out in the hallways: something by a door that says who is staying there, and the housekeeper's cart.

Each is modelled against a wall at x = 0, reaching into the hallway along +x, with y along the wall.
"""

import numpy as np

from kit import *
from trimmings import sheet

nickel = lambda: material("nickel", (0.62, 0.6, 0.57), 0.27, 1)
silver = lambda: material("silverware", (0.80, 0.79, 0.77), 0.16, 1)
porcelain = lambda: material("porcelain", (0.86, 0.85, 0.82), 0.12)
clear = lambda: material("glass_wine", (0.93, 0.97, 0.96), 0.03, alpha=0.3)
towelling = lambda: material("towelling", scan="whitecotton", tile=0.3, bump=1.2)
plastic = lambda: material("blackplastic", (0.02, 0.02, 0.022), 0.35)
silk = lambda kind: material(kind, scan=kind, tile=0.4)


def shiny(thing):
    """Takes its light from the hallway's reflections instead of a light map."""
    thing["probe"] = True
    return thing


def set_down(build, wall, side, y):
    """Stands what `build` makes against the wall on that side; `build` returns how far it reaches out and to each side."""
    before = set(bpy.data.objects)
    out, half = build()
    bpy.context.view_layer.update()
    frame = Matrix.Translation((side * wall, y, 0)) @ Matrix.Rotation(math.pi if side > 0 else 0, 4, "Z")
    for thing in set(bpy.data.objects) - before:
        thing.matrix_world = frame @ thing.matrix_world
    collider(side * wall, y - half, side * (wall - out), y + half)


def shift(things, frame):
    bpy.context.view_layer.update()
    for thing in things:
        thing.matrix_world = frame @ thing.matrix_world
    return things


def tray(at, long, wide, scale=1.0):
    x, y = at
    shiny(span(x - wide / 2, y - long / 2, 0, x + wide / 2, y + long / 2, 0.012 * scale, silver(), bevel=0.005 * scale))


def dish(at, scale=1.0):
    return lathe([(r * scale, z * scale) for r, z in ((0, 0.004), (0.08, 0.004), (0.13, 0.016), (0.132, 0.019), (0.08, 0.009), (0, 0.009))], at, porcelain())


def dome(at, scale=1.0, rot=(0, 0, 0)):
    curve = [(0.115 * math.cos(math.radians(a)), 0.02 + 0.09 * math.sin(math.radians(a))) for a in range(0, 91, 6)]
    return shiny(lathe([(r * scale, z * scale) for r, z in curve + [(0.012, 0.115), (0.016, 0.13), (0, 0.138)]], at, silver(), rot=rot))


def garlic(at, size, turn, lean=0.0):
    """A whole head, its cloves showing through the skin."""
    rows, around = 22, 60
    vertices = []
    for k in range(rows + 1):
        t = k / rows
        r = 0.5 * math.sin(math.pi * min(t / 0.62, 1) * 0.5) ** 0.7 if t < 0.36 else 0.5 * max((1 - (t - 0.36) / 0.64), 0) ** 1.35 + 0.045
        for j in range(around):
            a = math.tau * j / around
            lobe = 1 + 0.13 * (abs(math.cos(a * 3.5)) - 0.5) * math.sin(math.pi * min(t * 1.25, 1))
            vertices.append((r * lobe * math.cos(a) * size, r * lobe * math.sin(a) * size, (t * 1.12 + 0.05 * (t > 0.95)) * size))
    faces = [(k * around + j, k * around + (j + 1) % around, (k + 1) * around + (j + 1) % around, (k + 1) * around + j) for k in range(rows) for j in range(around)]
    faces.append(tuple(range(around - 1, -1, -1))), faces.append(tuple(rows * around + j for j in range(around)))
    head = mesh_object("garlic", vertices, faces, [(0, 0)] * len(vertices), material("garlicskin", (0.80, 0.74, 0.66), 0.5), 70)
    head.matrix_world = place(at, (lean, 0, turn))


def furled(at, top, cover, handle, crook):
    """A closed umbrella leaning back against the wall from its tip at `at`."""
    before = set(bpy.data.objects)
    long, around, rows = 0.86, 48, 30
    vertices = []
    for k in range(rows + 1):
        t = k / rows
        r = 0.006 + 0.034 * math.sin(math.pi * min(t * 0.62, 1)) ** 0.8 * (1 - 0.35 * max(t - 0.75, 0) / 0.25)
        for j in range(around):
            a = math.tau * j / around
            fold = 1 + 0.16 * math.sin(a * 8 + t * 5) * min(t * 3, 1)
            vertices.append((r * fold * math.cos(a), r * fold * math.sin(a), 0.06 + 0.56 * t))
    faces = [(k * around + j, k * around + (j + 1) % around, (k + 1) * around + (j + 1) % around, (k + 1) * around + j) for k in range(rows) for j in range(around)]
    faces += [tuple(range(around - 1, -1, -1)), tuple(rows * around + j for j in range(around))]
    mesh_object("furled", vertices, faces, [(0, 0)] * len(vertices), cover, 50)
    tube([(0, 0, 0), (0, 0, long - 0.1)], 0.0045, nickel(), smooth_path=False)
    torus(0.034, 0.004, (0, 0, 0.42), cover, sides=8, segments=32)
    if crook:
        tube([(0, 0, 0.68), (0, 0, long - 0.04), *[(0, 0.045 - 0.045 * math.cos(a), long - 0.04 + 0.045 * math.sin(a)) for a in np.linspace(0.3, math.pi, 8)], (0, 0.09, long - 0.075)], 0.0095, handle)
    else:
        cylinder(0.011, 0.2, (0, 0, long - 0.08), handle, bevel=0.003)
    foot, head = Vector(at), Vector(top)
    shift(set(bpy.data.objects) - before, Matrix.Translation(foot) @ (head - foot).to_track_quat("Z", "Y").to_matrix().to_4x4())


def oilskins():
    """Sea boots dripping on a rubber mat, a wet umbrella, and the sign that somebody has already put out."""
    rubber, water = material("bootmat", (0.018, 0.018, 0.019), 0.75), material("puddle", (0.012, 0.014, 0.016), 0.04, coat=1.0)
    span(0.05, -0.36, 0, 0.47, 0.36, 0.006, rubber, bevel=0.002)
    for a, b, c, d in ((0.05, -0.36, 0.062, 0.36), (0.458, -0.36, 0.47, 0.36), (0.05, -0.36, 0.47, -0.348), (0.05, 0.348, 0.47, 0.36)):
        span(a, b, 0.004, c, d, 0.016, rubber, bevel=0.003)
    rng = random.Random(4)
    for x, y, r in ((0.27, -0.12, 0.13), (0.34, 0.2, 0.07), (0.17, 0.26, 0.05), (0.4, -0.28, 0.035), (0.13, -0.3, 0.03)):
        edge = [(x + 0.8 * r * s * math.cos(a), y + 1.15 * r * s * math.sin(a)) for a in np.linspace(0, math.tau, 40, endpoint=False) for s in [1 + 0.16 * noise.noise(Vector((3 * math.cos(a), 3 * math.sin(a), r * 90)))]]
        plate(edge, 0.0016, Matrix.Translation((0, 0, 0.0068)), water, bevel=0.0007, name="puddle")
    for k in range(16):
        sphere(rng.uniform(0.0025, 0.006), (rng.uniform(0.08, 0.44), rng.uniform(-0.33, 0.33), 0.0065), water, scale=(1, 1, 0.4), segments=12)
    boots = scanned("rubber_boots", (0, 0, 0), only=("boots_l",))
    shift(boots, place((0.26, -0.09, 0.006), (0, 0, 98)) @ Matrix.Translation((0.2, 0, 0)))
    boots = scanned("rubber_boots", (0, 0, 0), only=("boots_r",))
    shift(boots, place((0.27, -0.23, 0.006), (0, 0, 81)) @ Matrix.Translation((0.4, 0, 0)))
    furled((0.26, 0.22, 0.008), (0.03, 0.26, 0.86), material("wetnylon", (0.012, 0.022, 0.05), 0.22, coat=0.5), material("crookwood", (0.11, 0.045, 0.018), 0.35, coat=0.4), True)
    scanned("WetFloorSign_01", (0.38, 0.62, 0), (0, 0, 78))
    return 0.55, 0.5


def supper():
    """Everything eaten but the garlic."""
    tray((0.27, 0), 0.6, 0.42)
    dish((0.27, -0.09, 0.012), 1.1)
    for x, y, size, turn, lean in ((0.305, -0.115, 0.052, 20, 0), (0.24, -0.075, 0.046, 130, 0), (0.43, 0.04, 0.048, 60, 74)):
        garlic((x, y, 0.0215 if x < 0.4 else 0.034), size, turn, lean)
    blood = material("claret", (0.085, 0.003, 0.004), 0.12, coat=0.6)
    glass = [(0.034, 0), (0.035, 0.003), (0.006, 0.008), (0.0045, 0.075), (0.02, 0.092), (0.039, 0.125), (0.041, 0.155), (0.034, 0.2), (0.0325, 0.2), (0.0395, 0.155), (0.0375, 0.126), (0.019, 0.0945), (0, 0.092)]
    lathe(glass, (0.17, 0.2, 0.012), clear(), segments=48)
    lathe([(0, 0.0935), (0.018, 0.0955), (0.0205, 0.0985), (0, 0.0985)], (0.17, 0.2, 0.012), blood, segments=40)
    dome((0.34, 0.19, 0.014), 1.12)
    cushion((0.15, 0.17, 0.035), (0.14, 0.055, 0.03), material("linen", scan="linen", tile=0.4), rot=(0, 0, 24), puff=0.2, wrinkle=0.014, seed=8)
    smudge = [(0.012 * (1 + 0.45 * noise.noise(Vector((2.2 * math.cos(a), 2.2 * math.sin(a), 5)))) * math.cos(a) * 1.7, 0.012 * (1 + 0.45 * noise.noise(Vector((2.2 * math.cos(a), 2.2 * math.sin(a), 5)))) * math.sin(a)) for a in np.linspace(0, math.tau, 36, endpoint=False)]
    plate(smudge, 0.0012, place((0.168, 0.098, 0.0475), (0, 0, 52)), blood, bevel=0.0005, name="smudge")
    knife = [(-0.006, -0.1), (0.006, -0.1), (0.005, 0.0), (0.009, 0.03), (0.0095, 0.085), (0.003, 0.108), (-0.004, 0.1), (-0.004, 0.0)]
    fork = [(-0.006, -0.1), (0.006, -0.1), (0.003, 0.0), (0.0035, 0.03), (0.012, 0.045), (0.0125, 0.1), (0.0095, 0.1), (0.0085, 0.06), (0.0055, 0.06), (0.0045, 0.1), (0.0015, 0.1), (0.0012, 0.06), (-0.0012, 0.06), (-0.0015, 0.1), (-0.0045, 0.1), (-0.0055, 0.06), (-0.0085, 0.06), (-0.0095, 0.1), (-0.0125, 0.1), (-0.012, 0.045), (-0.0035, 0.03), (-0.003, 0.0)]
    for outline, x, turn in ((fork, 0.432, -5), (knife, 0.455, 3)):
        shiny(plate(outline, 0.0022, place((x, -0.15, 0.0134), (0, 0, turn)), silver(), bevel=0.0006, name="cutlery"))
    return 0.49, 0.31


def morsel():
    """Room service for somebody very small."""
    s = 0.3
    tray((0.11, 0), 0.2, 0.13, 0.4)
    dish((0.11, -0.035, 0.005), s)
    wedge = plate([(0, 0), (0.042, -0.011), (0.042, 0.011)], 0.019, place((0.088, -0.035, 0.0182), (0, 0, 14)), material("emmental", scan="emmental", tile=0.11), bevel=0.0012, name="cheese")
    wedge["keep_uv"] = False
    dome((0.125, 0.045, 0.005), s)
    lathe([(0, 0), (0.0052, 0), (0.0066, 0.013), (0.0074, 0.0135), (0.0066, 0.0145), (0.0055, 0.013), (0.0045, 0.003), (0, 0.003)], (0.073, 0.06, 0.005), nickel(), segments=28)
    cushion((0.026, 0.03, 0.006), (0.07, 0.022, 0.0085), material("linen", scan="linen", tile=0.4), rot=(0, 0, 20), wrinkle=0.004, resolution=10, seed=2)
    return 0.19, 0.12


def suitcases():
    """Packed and waiting for the porter."""
    first = scanned("vintage_suitcase", (0, 0, 0), only=("suitcase_01",))
    shift(first, place((0.17, 0.04, 0), (-3, 0, 90)) @ Matrix.Translation((-0.455, 0, 0)))
    second = scanned("vintage_suitcase", (0, 0, 0), only=("suitcase_02",))
    shift(second, place((0.40, -0.1, 0), (0, 0, 83), 0.74) @ Matrix.Translation((0.455, 0, 0)))
    card, string = material("luggagetag", (0.62, 0.47, 0.27), 0.8), material("tagstring", (0.55, 0.48, 0.36), 0.9)
    tube([(0.4, -0.08, 0.425), (0.445, -0.06, 0.40), (0.497, -0.04, 0.34)], 0.0011, string, resolution=2)
    plate([(-0.021, -0.042), (0.021, -0.042), (0.021, 0.032), (0.011, 0.042), (-0.011, 0.042), (-0.021, 0.032)], 0.0012, Matrix.Translation((0.499, -0.038, 0.303)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "Z"), card, bevel=0)
    return 0.54, 0.42


def sandals():
    """Wooden sandals set straight on a straw mat, toes to the hallway, under a paper umbrella."""
    from ryokan_house import cloths, geta

    c = cloths()
    span(0.07, -0.21, 0, 0.45, 0.21, 0.007, c["mat"], bevel=0.002)
    for side in (-1, 1):
        span(0.068, side * 0.21, 0, 0.452, side * 0.187, 0.0085, c["edge"], bevel=0.002)
    for y in (-0.062, 0.052):
        geta((0.26, y, 0.007), 0, c)
    furled((0.16, 0.31, 0.0), (0.025, 0.34, 0.86), material("oiledpaper", (0.36, 0.028, 0.02), 0.5, coat=0.25), material("bamboohandle", (0.42, 0.27, 0.11), 0.4, coat=0.2), False)
    return 0.47, 0.36


def bundle(at, wide, tall, cloth, lining, turn):
    """A gift box tied up in a square of silk, the four corners knotted on top."""
    before = set(bpy.data.objects)
    half = wide / 2
    box((wide, wide, tall), (0, 0, tall / 2), cloth, bevel=0.016, segments=5)
    for k in range(4):
        a = math.tau * k / 4
        across, ahead = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
        for f in range(5):
            side = (f - 2) / 2
            tuck = [ahead * (half - 0.004) + across * side * half * 0.86 + Vector((0, 0, tall * 0.96 - 0.02 * abs(side))), ahead * half * 0.6 + across * side * half * 0.42 + Vector((0, 0, tall + 0.006)), ahead * half * 0.18 + across * side * half * 0.1 + Vector((0, 0, tall + 0.022))]
            tube(tuck, 0.0042 + 0.002 * (f % 2), cloth, resolution=4)

        def ear(s, t, ahead=ahead, across=across, k=k):
            swell = math.sin(math.pi * min(s * 0.93 + 0.07, 1)) ** 0.75
            out, up = 0.012 + 0.115 * s, 0.032 + 0.085 * math.sin(s * 2.3) - 0.045 * s * s
            spread = (t - 0.5) * 2
            return ahead * out + across * spread * 0.042 * swell + Vector((0, 0, tall + up - 0.016 * spread * spread * swell + 0.004 * math.sin(s * 17 + 3 * spread + k)))

        sheet(ear, 22, 12, (0.13, 0.09), lining if k % 2 else cloth, 0.0022, "ear")
    torus(0.017, 0.0115, (0, 0, tall + 0.028), cloth, rot=(12, 8, 0), sides=14, segments=32)
    sphere(0.017, (0.003, 0, tall + 0.036), lining, scale=(1.25, 0.85, 0.8), segments=24)
    shift(set(bpy.data.objects) - before, place(at, (0, 0, turn)))


def gifts():
    """Harvest-festival presents, brought to the door while nobody was in."""
    bundle((0.21, 0.02, 0), 0.31, 0.15, silk("rosesilk"), silk("jadesilk"), 4)
    bundle((0.23, -0.29, 0), 0.21, 0.11, silk("navysilk"), silk("goldsilk"), -9)
    return 0.4, 0.42


def dairy():
    """The morning's milk, with a loaf and a cheese under a checked cloth."""
    from chalet_house import milk_can

    count, before = len(colliders), set(bpy.data.objects)
    milk_can((0.2, 0.22), 0.86, {"tin": material("polishedtin", (0.72, 0.73, 0.74), 0.24, 1.0)})
    for part in set(bpy.data.objects) - before:
        shiny(part)
    del colliders[count:]
    scanned("wicker_basket_01", (0.24, -0.16, 0), (0, 0, 84), 1.08)
    cheese, bread = material("emmental", scan="emmental", tile=0.45), material("ruchbrot", scan="ruchbrot", tile=0.36)
    lathe([(0, 0), (0.085, 0), (0.092, 0.012), (0.092, 0.052), (0.085, 0.064), (0, 0.066)], (0.245, -0.25, 0.09), cheese, rot=(0, -13, 0), segments=48)
    sphere(0.1, (0.235, -0.085, 0.12), bread, scale=(0.95, 1.12, 0.62), segments=40)
    check = material("redcheck", scan="redcheck", tile=0.2)

    def fall(s, t):
        x, y = 0.055 + 0.37 * s, -0.29 + 0.2 * t
        drop = max(abs(x - 0.24) - 0.158, 0)
        ripple = 0.006 * math.sin(y * 62 + 3 * s) + 0.004 * math.sin(x * 48 + 1)
        hump = 0.2 * (1 - 0.35 * min(((x - 0.24) / 0.17) ** 2, 1)) * (1 - 0.16 * t)
        reach = math.copysign(0.158 + 0.012 * math.sin(y * 40) * min(drop * 25, 1) + min(drop, 0.02), x - 0.24) if drop else x - 0.24
        return Vector((0.24 + reach, y, hump + ripple - drop * 1.5))

    sheet(fall, 60, 32, (0.37, 0.2), check, 0.002, "cloth")
    return 0.42, 0.38


def errands():
    """Two baguettes in a paper bag, and a hat that has come from a shop."""
    import disco_things
    from diner_things import prop

    before, elsewhere, disco_things.DISCO = set(bpy.data.objects), disco_things.DISCO, ROOT / "assets" / "france"
    kraft = material("breadbag", (0.46, 0.33, 0.20), 0.85)

    def bag(s, t):
        a = math.tau * s
        square = lambda v: math.copysign(abs(v) ** 0.35, v)
        crush = 0.010 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, t * 5))) + 0.005 * math.sin(a * 9 + 6 * t) * t
        return Vector((square(math.cos(a)) * (0.062 + 0.008 * t + crush), square(math.sin(a)) * (0.098 + 0.006 * t + crush), 0.002 + (0.34 + 0.012 * math.sin(a * 5)) * t))

    sheet(bag, 90, 40, (0.6, 0.34), kraft, 0.0012, "breadbag")
    span(-0.058, -0.094, 0, 0.058, 0.094, 0.004, kraft, bevel=0)
    for y, lean, turn, high in ((-0.036, -5, 20, 0.02), (0.040, 7, 110, 0.012)):
        loaf = [shiny(piece) for piece in prop("baguette", (0, 0, 0), wide=0.60, only=("Bread",))]
        shift(loaf, place((0, y, high + 0.30), (lean, -90, 0)) @ Matrix.Rotation(math.radians(turn), 4, "X") @ Matrix.Translation((0, 0, -0.035)))
    shift(set(bpy.data.objects) - before, place((0.135, 0.17, 0), (0, -5, 4)))
    disco_things.DISCO = elsewhere
    band, ribbon = material("hatboxstripe", (0.36, 0.50, 0.58), 0.6), material("hatribbon", scan="navysilk", tile=0.3)
    lathe([(0, 0), (0.158, 0), (0.160, 0.002), (0.160, 0.150), (0, 0.150)], (0.21, -0.17, 0), band, segments=72)
    lathe([(0.1625, 0.112), (0.1645, 0.112), (0.1645, 0.164), (0.162, 0.1665), (0, 0.1665)], (0.21, -0.17, 0), material("hatboxlid", (0.80, 0.76, 0.68), 0.6), segments=72)
    for turn in (0, 90):
        for s in (-1, 1):
            shift([span(0.1652, -0.011, 0, 0.1664, 0.011, 0.1674, ribbon, bevel=0)], place((0.21, -0.17, 0), (0, 0, turn + 20 + (180 if s < 0 else 0))))
        shift([span(-0.1662, -0.011, 0.1666, 0.1662, 0.011, 0.1678, ribbon, bevel=0)], place((0.21, -0.17, 0), (0, 0, turn + 20)))
    for turn, long in ((-30, 0.052), (150, 0.050), (70, 0.040), (250, 0.042)):
        loop = lambda s, t, long=long: Vector((long * math.sin(math.pi * s) * (1 if s < 0.5 else 1.0), (t - 0.5) * 0.020, 0.024 * math.sin(math.tau * s) * 0.5 + 0.014 * math.sin(math.pi * s)))
        shift([sheet(loop, 24, 4, (0.12, 0.02), ribbon, 0.001, "bow")], place((0.21, -0.17, 0.172), (0, 0, turn)))
    sphere(0.009, (0.21, -0.17, 0.176), ribbon, segments=16)
    return 0.38, 0.36


def folded(at, size, mat, turn, seed):
    """A towel folded in three: a rounded fold in front and soft layers behind it."""
    before, (deep, wide, tall) = set(bpy.data.objects), size
    layers = 3
    for k in range(layers):
        thick = tall / layers
        cushion((deep - 0.004 * k, wide - 0.003 * (k % 2), thick * 1.12), (0, 0, thick * (k + 0.5)), mat, puff=0.22, wrinkle=0.0028, resolution=16, seed=seed + k)
    shift(set(bpy.data.objects) - before, place(at, (0, 0, turn)))


def paper_roll(at, rot=(0, 0, 0)):
    lathe([(0.021, 0), (0.054, 0), (0.0555, 0.004), (0.0555, 0.096), (0.054, 0.1), (0.021, 0.1), (0.0195, 0.096), (0.0195, 0.004), (0.021, 0)], at, material("tissue", (0.84, 0.83, 0.81), 0.95), rot=rot, segments=40)


def bottle(at, tone, name, size=1.0):
    lathe([(r * size, z * size) for r, z in ((0, 0), (0.0135, 0), (0.015, 0.002), (0.015, 0.05), (0.0125, 0.056), (0.007, 0.059), (0.007, 0.062))], at, material(name, tone, 0.18, coat=0.5), segments=20)
    x, y, z = at
    cylinder(0.0088 * size, 0.014 * size, (x, y, z + 0.068 * size), material("whiteplastic", (0.82, 0.81, 0.78), 0.4), segments=20, bevel=0.0015)


def spray(at, tone, name, turn):
    before, white = set(bpy.data.objects), material("whiteplastic", (0.82, 0.81, 0.78), 0.4)
    lathe([(0, 0), (0.036, 0), (0.04, 0.005), (0.04, 0.12), (0.034, 0.145), (0.017, 0.165), (0.014, 0.185), (0, 0.185)], (0, 0, 0), material(name, tone, 0.2, coat=0.4), segments=32)
    cylinder(0.018, 0.024, (0, 0, 0.196), white, segments=24)
    box((0.074, 0.026, 0.032), (0.014, 0, 0.224), white, bevel=0.007, segments=3), cylinder(0.007, 0.012, (0.056, 0, 0.226), plastic(), rot=(0, 90, 0), bevel=0.001)
    tube([(0.032, 0, 0.212), (0.044, 0, 0.196), (0.041, 0, 0.176)], 0.0048, plastic())
    label = [(0.0404 * math.cos(a), 0.0404 * math.sin(a)) for a in np.linspace(-0.9, 0.9, 14)]
    mesh_object("label", [(*p, z) for z in (0.03, 0.105) for p in label], [(k, k + 1, k + 15, k + 14) for k in range(13)], [(0, 0)] * 28, material("spraylabel", (0.78, 0.78, 0.74), 0.5), 60)
    shift(set(bpy.data.objects) - before, place(at, (0, 0, turn)))


def housekeeping():
    """The housekeeper's cart: linen below, towels and paper in the middle, small bottles on top and a laundry bag at the end."""
    grey, steel, canvas, white = material("cartgrey", (0.17, 0.18, 0.19), 0.5), nickel(), material("laundrybag", scan="navysilk", tile=0.5, rough=0.9, tint=(0.55, 0.6, 0.7)), towelling()
    x0, x1, y0, y1 = 0.07, 0.53, -0.46, 0.46
    middle = (x0 + x1) / 2
    for x in (x0 + 0.07, x1 - 0.07):
        for y in (y0 + 0.08, y1 - 0.08):
            cylinder(0.05, 0.026, (x, y, 0.05), plastic(), rot=(90, 0, 0) if y < 0 else (90, 0, 24), bevel=0.007)
            cylinder(0.012, 0.03, (x, y, 0.05), steel, rot=(90, 0, 0), bevel=0.002)
            box((0.035, 0.04, 0.008), (x, y, 0.111), steel, bevel=0.002)
            for s in (-1, 1):
                box((0.022, 0.0025, 0.066), (x, y + s * 0.0165, 0.08), steel, bevel=0.0008)
    for z in (0.115, 0.44, 0.74):
        span(x0, y0, z, x1, y1, z + 0.018, grey, bevel=0.006)
        for a, b, c, d in ((x0, y0, x0 + 0.012, y1), (x1 - 0.012, y0, x1, y1), (x0, y0, x1, y0 + 0.012), (x0, y1 - 0.012, x1, y1)):
            span(a, b, z, c, d, z + 0.05, grey, bevel=0.005)
    for x in (x0 + 0.018, x1 - 0.018):
        for y in (y0 + 0.018, y1 - 0.018):
            tube([(x, y, 0.12), (x, y, 1.0)], 0.013, steel, smooth_path=False, resolution=5)
    span(x0, y0, 0.985, x1, y1, 1.0, grey, bevel=0.006)
    for a, b, c, d in ((x0, y0, x0 + 0.01, y1), (x1 - 0.01, y0, x1, y1), (x0, y0, x1, y0 + 0.01), (x0, y1 - 0.01, x1, y1), (x0, -0.14, x1, -0.13), (x0, 0.17, x1, 0.18), (middle - 0.005, y0, middle + 0.005, -0.13)):
        span(a, b, 0.99, c, d, 1.065, grey, bevel=0.003)
    span(x0, y0 + 0.02, 0.17, x0 + 0.006, y1 - 0.02, 0.985, grey, bevel=0)
    top = 1.0005
    tones = (("shampoo", (0.62, 0.40, 0.12)), ("conditioner", (0.12, 0.32, 0.26)))
    for half, (name, tone) in enumerate(tones):
        for i in range(5):
            for j in range(8):
                if (i, j, half) not in ((4, 7, 0), (4, 6, 0), (3, 7, 0), (4, 0, 1)):
                    bottle((x0 + 0.04 + half * 0.23 + i * 0.037, y0 + 0.035 + j * 0.038, top), tone, name)
    soap = material("wrappedsoap", (0.80, 0.76, 0.66), 0.55)
    for i in range(6):
        for j in range(4):
            for k in range(2):
                if k == 0 or (i + j) % 4:
                    box((0.052, 0.034, 0.015), (x0 + 0.05 + i * 0.066, y0 + 0.365 + j * 0.064, top + 0.008 + k * 0.0152), soap, rot=(0, 0, 4 * math.sin(i * 5 + j * 3 + k)), bevel=0.004)
    spray((x0 + 0.09, 0.25, top), (0.05, 0.22, 0.52), "bluecleaner", 200), spray((x0 + 0.10, 0.37, top), (0.52, 0.30, 0.03), "ambercleaner", 165)
    folded((x1 - 0.14, 0.315, top), (0.2, 0.2, 0.05), material("yellowduster", (0.72, 0.46, 0.05), 0.95), 6, 70)
    for column, (y, count, size) in enumerate(((-0.33, 4, 0.062), (-0.09, 3, 0.062))):
        for k in range(count - 1):
            folded((middle, y + 0.004 * math.sin(k * 4), 0.46 + size * k), (0.36, 0.215, size), white, 1.5 * math.sin(k * 7 + column), 10 * column + k)
    for i in range(3):
        for j in range(2):
            for k in range(2):
                if (i, j, k) != (2, 1, 1):
                    paper_roll((x0 + 0.09 + i * 0.125, 0.12 + j * 0.128, 0.459 + 0.101 * k))
    sheets = material("bedsheet", scan="whitecotton", tile=0.5)
    for column, y in enumerate((-0.23, 0.22)):
        for k in range(4 - column):
            folded((middle, y, 0.135 + 0.066 * k), (0.37, 0.39, 0.066), sheets if column == 0 else white, 1.2 * math.sin(k * 5 + column), 40 + 10 * column + k)
    for k in range(3):
        folded((middle, -0.24, 0.76 + 0.045 * k), (0.34, 0.3, 0.045), white, 2 * math.sin(k * 3), 90 + k)
    for k in range(2):
        cushion((0.3, 0.38, 0.1), (middle, 0.2, 0.818 + 0.085 * k), sheets, rot=(0, 0, 3 - 7 * k), puff=0.6, wrinkle=0.012, seed=60 + k)
    y2 = y1 + 0.33
    for x in (x0 + 0.03, x1 - 0.03):
        tube([(x, y1 - 0.01, 0.96), (x, y2, 0.96)], 0.011, steel, smooth_path=False)
        tube([(x, y1 - 0.01, 0.2), (x, y2 - 0.03, 0.2), (x, y2, 0.96)], 0.009, steel, smooth_path=False)
        cylinder(0.05, 0.026, (x, y2 - 0.05, 0.05), plastic(), rot=(90, 0, 10), bevel=0.007), tube([(x, y2 - 0.05, 0.05), (x, y2 - 0.05, 0.2)], 0.008, steel, smooth_path=False)
    tube([(x0 + 0.03, y2, 0.96), (x1 - 0.03, y2, 0.96)], 0.011, steel, smooth_path=False)

    def bag(s, t):
        a = math.tau * s
        square = lambda v: math.copysign(abs(v) ** 0.45, v)
        sag = 1 - 0.1 * math.sin(math.pi * t) + 0.05 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, t * 4)))
        crease = 0.008 * math.sin(a * 11 + 2 * t) * (0.3 + t * 0.7)
        return Vector((middle + square(math.cos(a)) * (0.188 * sag + crease), y1 + 0.17 + square(math.sin(a)) * (0.145 * sag + crease), 0.975 - 0.72 * t))

    sheet(bag, 96, 34, (1.4, 0.72), canvas, 0.004, "bag")
    span(x0 + 0.06, y1 + 0.05, 0.25, x1 - 0.06, y2 - 0.05, 0.265, canvas, bevel=0.004)
    for k, (x, y, z, turn) in enumerate(((middle - 0.055, y1 + 0.165, 0.88, 12), (middle + 0.06, y1 + 0.175, 0.905, -14), (middle, y1 + 0.17, 0.84, 88))):
        cushion((0.17, 0.17, 0.12), (x, y, z), sheets if k % 2 else white, rot=(8 - 9 * k, 7 * (k - 1), turn), puff=0.65, wrinkle=0.03, resolution=30, seed=30 + k)
    return 0.55, 0.8


LEFT_OUT = {"lighthouse": oilskins, "castle": supper, "mouse": morsel, "train": suitcases, "ryokan": sandals, "hanok": gifts, "chalet": dairy, "france": errands}
#: How far along the wall from the middle of the door each stands.
AWAY = {"mouse": 0.72}
