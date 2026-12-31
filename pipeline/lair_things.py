"""What fills the lair: a round bed under a shark, a table with one unlucky seat, a bar, and a button."""

import random

import numpy as np
from disco_house import surface
from kit import *
from lair_house import coded, inner_leaf
from lair_plan import *


def bed(c):
    u, v = BED
    lathe([(0, 0), (DAIS_RADIUS - 0.05, 0), (DAIS_RADIUS - 0.05, DAIS - 0.03), (DAIS_RADIUS, DAIS - 0.03), (DAIS_RADIUS, DAIS), (0, DAIS)], (u, v, 0), c["stone"], segments=96)
    lathe([(DAIS_RADIUS - 0.045, 0.045), (DAIS_RADIUS - 0.02, 0.045), (DAIS_RADIUS - 0.02, 0.065), (DAIS_RADIUS - 0.045, 0.065)], (u, v, 0), c["cove"], segments=96)
    base = lathe([(0, DAIS + 0.05), (BED_RADIUS - 0.06, DAIS + 0.05), (BED_RADIUS, DAIS + 0.08), (BED_RADIUS, DAIS + 0.28), (BED_RADIUS - 0.03, DAIS + 0.31), (0, DAIS + 0.31)], (u, v, 0), c["walnut"], segments=96)
    mattress = lathe([(0, DAIS + 0.31), (BED_RADIUS - 0.06, DAIS + 0.31), (BED_RADIUS - 0.02, DAIS + 0.35), (BED_RADIUS - 0.02, DAIS + 0.52), (BED_RADIUS - 0.06, DAIS + 0.56), (0, DAIS + 0.57)], (u, v, 0), c["linen"], segments=96)
    top = DAIS + 0.57
    drape(2.16, 1.80, (u, v - 0.50, top + 0.10), [base, mattress], c["silk"], frames=60, resolution=0.024, thickness=0.024, wrinkle=0.06, name="coverlet")
    drape(1.05, 0.70, (u + 0.42, v - 0.62, top + 0.17), [mattress, base], c["fur"], frames=46, resolution=0.026, thickness=0.05, wrinkle=0.11, name="throw")
    for x, y, size, mat, turn in ((-0.44, 0.74, (0.72, 0.48, 0.17), "linen", 10), (0.44, 0.74, (0.72, 0.48, 0.17), "linen", -10), (-0.36, 0.54, (0.58, 0.42, 0.15), "silk", 6), (0.36, 0.54, (0.58, 0.42, 0.15), "silk", -6), (0.0, 0.40, (0.46, 0.30, 0.13), "oxblood", 0)):
        pillow(size, (u + x, v + y, top + 0.19), c[mat], rot=(48, 0, turn), seed=int(40 + 9 * x + 5 * y), piped=mat == "silk")
    padded = 11
    for k in range(padded):
        a = math.radians(28 + 124 * (k + 0.5) / padded)
        cushion((0.11, math.radians(124 / padded) * (BED_RADIUS + 0.09) - 0.006, 0.80), around(BED, BED_RADIUS + 0.09, a, DAIS + 0.62), c["leather"], rot=(0, 0, math.degrees(a)), puff=0.35, seed=k + 60, name="headboard")
    for s in (-1, 1):
        x, y = u + s * 1.47, v + 0.98
        lathe([(0, 0), (0.20, 0), (0.205, 0.008), (0.205, 0.46), (0.20, 0.47), (0, 0.47)], (x, y, 0), c["stone"], segments=56)
        lathe([(0.2, 0.466), (0.215, 0.466), (0.215, 0.482), (0, 0.482)], (x, y, 0), c["brass"], segments=56)
        lathe([(0, 0.482), (0.07, 0.482), (0.07, 0.495), (0.012, 0.50), (0.012, 0.72), (0, 0.72)], (x, y, 0), c["brass"], segments=32)
        sphere(0.085, (x, y, 0.79), c["globe"], segments=36)
        collider(x - 0.21, y - 0.21, x + 0.21, y + 0.21)
    collider(u - 0.80, v - 0.80, u + 0.80, LEFT), collider(u - BED_RADIUS, v - 0.45, u + BED_RADIUS, LEFT)


def swivel(c, at, turn, tall=1.22, hide="cognac"):
    """A high-backed chair on a star of five brass feet."""
    lay = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = [cushion((0.54, 0.54, 0.13), (0.02, 0, 0.47), c[hide], puff=0.35, seed=3)]
    for k in range(4):
        z = 0.60 + (tall - 0.62) * (k + 0.5) / 4
        parts.append(cushion((0.10, 0.45 - 0.015 * k, (tall - 0.62) / 4 - 0.006), (-0.205 - 0.10 * (z - 0.6), 0, z), c[hide], rot=(0, -7, 0), puff=0.40, seed=k + 5))
    shell = [[Vector((-0.31 - 0.10 * (z - 0.6) - 0.05 * math.cos(b * 1.4) + 0.05, 0.285 * b, z)) for b in np.linspace(-1, 1, 11)] for z in np.linspace(0.42, tall + 0.015, 8)]
    parts.append(surface("chair_back", shell, c["walnut"], 180))
    parts.append(surface("chair_front", [row[::-1] for row in [[p + Vector((0.012, 0, 0)) for p in row] for row in shell]], c["walnut"], 180))
    parts.append(cylinder(0.24, 0.02, (0, 0, 0.395), c["walnut"], segments=40))
    parts.append(cylinder(0.026, 0.32, (0, 0, 0.23), c["brass"], segments=24))
    for s in (-1, 1):
        parts.append(tube([(-0.26, s * 0.29, 0.44), (-0.24, s * 0.31, 0.66), (0.16, s * 0.31, 0.66), (0.20, s * 0.30, 0.44)], 0.013, c["brass"], resolution=4))
        parts.append(cushion((0.36, 0.06, 0.035), (-0.04, s * 0.31, 0.685), c[hide], puff=0.3, seed=8))
    for k in range(5):
        a = k / 5 * math.tau
        parts.append(tube([(0.02 * math.cos(a), 0.02 * math.sin(a), 0.09), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.035)], 0.014, c["brass"], smooth_path=False, resolution=3))
        parts.append(sphere(0.022, (0.29 * math.cos(a), 0.29 * math.sin(a), 0.022), c["gunmetal"], segments=16))
    for obj in parts:
        obj.matrix_world = lay @ obj.matrix_world
    return parts


def table(c):
    (u0, u1), v, wide, top = TABLE["u"], TABLE["v"], TABLE["wide"], TABLE["top"]
    outline = rounded(u1 - u0, wide, wide * 0.42, segments=14, centre=((u0 + u1) / 2, v))
    plate(outline, 0.045, Matrix.Translation((0, 0, top - 0.0225)), c["stone"], bevel=0.006, name="tabletop")
    plate(rounded(u1 - u0 + 0.012, wide + 0.012, wide * 0.42, segments=14, centre=((u0 + u1) / 2, v)), 0.014, Matrix.Translation((0, 0, top - 0.030)), c["brass"], bevel=0.003)
    for u in (u0 + 0.95, u1 - 0.95):
        lathe([(0, 0), (0.36, 0), (0.36, 0.02), (0.13, 0.06), (0.10, 0.30), (0.13, 0.62), (0.34, top - 0.045), (0, top - 0.045)], (u, v, 0), c["walnut"], segments=56)
    seats = [(u0 + 0.75 + k * 0.84, s) for k in range(4) for s in (-1, 1)]
    for k, (u, s) in enumerate(seats):
        if k == 2:
            continue
        swivel(c, (u, v + s * 0.92, 0), -90 * s + (-14, 9, 0, 6, -5, 12, 7, -10)[k])
        collider(u - 0.28, v + s * 0.92 - 0.28, u + 0.28, v + s * 0.92 + 0.28)
    swivel(c, (u1 + 0.44, v, 0), 180, tall=1.52, hide="oxblood")
    collider(u1 + 0.12, v - 0.32, u1 + 0.75, v + 0.32)
    collider(u0, v - wide / 2, u1, v + wide / 2)
    for k, (u, s) in enumerate(seats):
        plate(rounded(0.30, 0.215, 0.004, centre=(u, v + s * 0.36)), 0.006, Matrix.Translation((0, 0, top + 0.003)), c["black_hide"], bevel=0.001, name="dossier")
        plate(rounded(0.10, 0.030, 0.002, centre=(u, v + s * 0.36)), 0.001, Matrix.Translation((0, 0, top + 0.0066)), c["brass"], bevel=0, name="dossier_title")
        lathe([(0, 0), (0.028, 0), (0.030, 0.004), (0.033, 0.095), (0.031, 0.095), (0.028, 0.012), (0, 0.012)], (u + 0.21, v + s * 0.30, top), c["clear"], segments=28)
    trap(c, (seats[2][0], v - 0.92))
    return button(c, (u1 - 0.42, v, top))


def trap(c, at):
    """Where the third chair used to be."""
    for r, mat, z in ((0.46, "brass", 0.003), (0.445, "honed", 0.0045)):
        lathe([(0, z), (r, z), (r, 0)], (*at, 0), c[mat], segments=72)
    span(at[0] - 0.445, at[1] - 0.003, 0.004, at[0] + 0.445, at[1] + 0.003, 0.0055, c["brass"], bevel=0)


def button(c, at):
    """A red button the size of a palm, under a cover hinged on its far side."""
    u, v, z = at
    plate(rounded(0.24, 0.24, 0.02, centre=(u, v)), 0.03, Matrix.Translation((0, 0, z + 0.015)), c["gunmetal"], bevel=0.004, name="button_base")
    lathe([(0.062, 0.03), (0.075, 0.03), (0.075, 0.046), (0.062, 0.046)], (u, v, z), c["brass"], segments=48)
    press = lathe([(0, 0.03), (0.058, 0.03), (0.058, 0.058), (0.050, 0.068), (0, 0.072)], (u, v, z), coded("lairbutton", (1.0, 0.03, 0.02), 2, "fire", power=1.5), segments=48)
    press.name = "button"
    rim = [tube([(u + a, v + b, z + 0.105) for a, b in ((-0.095, -0.095), (0.095, -0.095), (0.095, 0.095), (-0.095, 0.095), (-0.095, -0.095))], 0.005, c["brass"], smooth_path=False, resolution=3)]
    rim += [tube([(u + a, v + b, z + 0.032), (u + a, v + b, z + 0.105)], 0.005, c["brass"], smooth_path=False, resolution=3) for a in (-0.095, 0.095) for b in (-0.095, 0.095)]
    select_and_join(rim, "button_cover")
    return ["button", "button_cover"]


def select_and_join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    objects[0].name = name
    return objects[0]


def bar(c):
    (v0, v1), deep, top = BAR["v"], BAR["deep"], BAR["top"]
    x0, x1 = BACK, BACK + deep
    span(x0, v0, 0.07, x1 - 0.03, v1, top - 0.04, c["walnut"], bevel=0.004)
    span(x0, v0 + 0.03, 0, x1 - 0.07, v1 - 0.03, 0.07, c["gunmetal"], bevel=0)
    for k in range(5):
        v = v0 + (v1 - v0) * k / 4
        span(x1 - 0.032, v - 0.005, 0.07, x1 - 0.024, v + 0.005, top - 0.04, c["brass"], bevel=0.001)
    span(x0, v0 - 0.02, top - 0.04, x1 + 0.02, v1 + 0.02, top, c["stone"], bevel=0.006)
    span(x0, v0, top + 0.02, x0 + 0.012, v1, 2.42, c["smoked"], bevel=0)
    rng = random.Random(4)
    for z in (1.42, 1.82, 2.22):
        span(x0 + 0.012, v0 + 0.02, z - 0.016, x0 + 0.22, v1 - 0.02, z, c["walnut"], bevel=0.002)
        span(x0 + 0.02, v0 + 0.03, z - 0.022, x0 + 0.04, v1 - 0.03, z - 0.016, c["cove"], bevel=0)
        v = v0 + 0.16
        while v < v1 - 0.15:
            if rng.random() < 0.55:
                r, h = rng.uniform(0.036, 0.050), rng.uniform(0.20, 0.30)
                lathe([(0, 0), (r, 0), (r, h * 0.62), (r * 0.36, h * 0.76), (r * 0.36, h * 0.96), (0, h * 0.96)], (x0 + 0.12, v, z), c[rng.choice(("amber", "smokeglass", "greenglass"))], segments=28)
                lathe([(0, h * 0.94), (r * 0.44, h * 0.94), (r * 0.44, h * 1.06), (0, h * 1.06)], (x0 + 0.12, v, z), c["brass"], segments=20)
            v += rng.uniform(0.13, 0.24)
    v = v1 - 0.55
    plate(rounded(0.26, 0.44, 0.03, centre=(x0 + 0.36, v)), 0.012, Matrix.Translation((0, 0, top + 0.006)), c["brass"], bevel=0.003)
    lathe([(0, 0), (0.055, 0), (0.060, 0.01), (0.060, 0.085), (0.022, 0.125), (0.022, 0.165), (0.030, 0.17), (0, 0.17)], (x0 + 0.36, v + 0.10, top + 0.012), c["amber"], segments=8, smooth=None)
    sphere(0.026, (x0 + 0.36, v + 0.10, top + 0.205), c["clear"], segments=16)
    for k in (0, 1):
        lathe([(0, 0), (0.036, 0), (0.040, 0.09), (0.037, 0.09), (0.034, 0.012), (0, 0.012)], (x0 + 0.33 + 0.07 * k, v - 0.06 - 0.09 * k, top + 0.012), c["clear"], segments=32)
    collider(x0, v0 - 0.02, x1 + 0.02, v1 + 0.02)


def bookcase(c, name, wide, lay, seed):
    """Built out from the origin along the second axis, facing along the first, and then laid in place."""
    rng, high = random.Random(seed), PASSAGE["z"] - 0.01
    parts = [span(0, 0, 0, 0.02, wide, high, c["walnut"], bevel=0)]
    parts += [span(0, y - 0.016, 0, 0.30, y + 0.016, high, c["walnut"], bevel=0.003) for y in (0.018, wide - 0.018)]
    levels = [0.06, 0.42, 0.78, 1.14, 1.50, 1.86, high - 0.03]
    parts += [span(0, 0.03, z, 0.30, wide - 0.03, z + 0.024, c["walnut"], bevel=0.002) for z in levels]
    for z in levels[:-1]:
        y = 0.045
        while y < wide - 0.10:
            if rng.random() < 0.10:
                y += rng.uniform(0.10, 0.20)
                continue
            thick, tall, deep = rng.uniform(0.022, 0.052), rng.uniform(0.21, 0.30), rng.uniform(0.16, 0.22)
            parts.append(span(0.27 - deep, y, z + 0.024, 0.27, y + thick, z + 0.024 + tall, c[rng.choice(("oxblood", "black_hide", "ivory", "black_hide", "forest"))], bevel=0.004, name="book"))
            if rng.random() < 0.6:
                parts.append(span(0.268, y + 0.002, z + 0.024 + tall * 0.78, 0.2715, y + thick - 0.002, z + 0.024 + tall * 0.82, c["brass"], bevel=0))
            y += thick + 0.002
    case = select_and_join(parts, name)
    case.matrix_world = lay @ case.matrix_world
    return case


def shelves(c):
    """The bookcase that is also a door, and its twin that is not."""
    u0, u1 = PASSAGE["u"]
    door = bookcase(c, "bookdoor", u1 - u0 - 0.012, Matrix.Translation((u0 + 0.006, LEFT + 0.29, 0.004)) @ Matrix.Rotation(math.radians(-90), 4, "Z"), 11)
    bookcase(c, "bookcase", 1.10, Matrix.Translation((BACK, 4.55, 0)), 12)
    collider(BACK, 4.55, BACK + 0.31, LEFT)
    return [door]


def console(c):
    """Where the plans are kept, and carried out."""
    (u0, u1), v1 = DEN["u"], DEN["v"][1]
    rng = random.Random(5)
    span(u0 + 0.10, v1 - 0.62, 0, u1 - 0.10, v1 - 0.02, 0.72, c["gunmetal"], bevel=0.006)
    lay = Matrix.Translation(((u0 + u1) / 2, v1 - 0.36, 0.80)) @ Matrix.Rotation(math.radians(16), 4, "X")
    box((u1 - u0 - 0.20, 0.56, 0.04), (0, 0, 0), c["honed"], bevel=0.004).matrix_world = lay
    for i in range(26):
        for j in range(4):
            x, y = (i - 12.5) * 0.098, (j - 1.5) * 0.095
            kind = rng.random()
            mat = c["lamps"][rng.randrange(3)] if kind < 0.45 else c["brass"] if kind < 0.7 else c["black_hide"]
            piece = box((0.030, 0.024, 0.014), (0, 0, 0), mat, bevel=0.002) if kind < 0.7 else cylinder(0.014, 0.022, (0, 0, 0), mat, segments=20)
            piece.matrix_world = lay @ Matrix.Translation((x, y, 0.026))
    for k in range(3):
        u = u0 + (u1 - u0) * (k + 0.5) / 3
        span(u - 0.42, v1 - 0.10, 1.22, u + 0.42, v1 - 0.01, 1.92, c["gunmetal"], bevel=0.012)
        screen = picture((u, v1 - 0.103, 1.57), 0.76, 0.60, (0, -1, 0), material(f"lairscreen_{k}", (0.01, 0.02, 0.02), 0.2, glow=(0.95, 0.40, 0.08), power=0.8), name=f"screen_{k}")
        screen.name = f"screen_{k}"
    swivel(c, ((u0 + u1) / 2, v1 - 1.15, 0), 84, tall=1.34)
    collider(u0, v1 - 0.64, u1, v1), collider((u0 + u1) / 2 - 0.28, v1 - 1.43, (u0 + u1) / 2 + 0.28, v1 - 0.87)
    light("AREA", (u1 - 0.03, sum(PORT["v"]) / 2, 1.5), 12, (0.16, 0.72, 0.95), size=1.0, size_y=1.5, rot=(0, 90, 0))


def cat(c):
    """White, and sat where it can reach the button."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "cat" / "cat.glb"))
    bpy.context.view_layer.update()
    fresh = [o for o in bpy.data.objects if o not in before]
    coat, eyes = material("whitecat", image="whitecat", rough=0.9), material("cateyes", (0.10, 0.42, 0.55), 0.08, coat=1.0)
    lay = Matrix.Translation((TABLE["u"][1] - 0.86, TABLE["v"] + 0.10, TABLE["top"])) @ Matrix.Rotation(math.radians(-24), 4, "Z") @ Matrix.Scale(0.092, 4)
    for obj in fresh:
        if obj.type == "MESH":
            world = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = lay @ world
            obj["keep_uv"], obj["scan"] = True, True
            for slot in obj.material_slots:
                slot.material = eyes if obj.name.startswith("Eyes") else coat
    for obj in fresh:
        if obj.type != "MESH":
            bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()


def painting(c):
    """Last seen in a museum."""
    v, z, wide, tall = PAINTING
    span(BACK, v - wide / 2 - 0.09, z - tall / 2 - 0.09, BACK + 0.03, v + wide / 2 + 0.09, z + tall / 2 + 0.09, c["black_hide"], bevel=0.003)
    rim = Matrix.Translation((BACK + 0.035, v, z)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    plate(rounded(wide + 0.15, tall + 0.15, 0.004), 0.05, rim, c["brass"], holes=(rounded(wide, tall, 0.002),), bevel=0.008)
    picture((BACK + 0.034, v, z), wide, tall, (1, 0, 0), material("stormpainting", image="stormpainting", rough=0.45), name="painting")
    tube([(BACK + 0.02, v, z + tall / 2 + 0.10), (BACK + 0.20, v, z + tall / 2 + 0.24)], 0.007, c["brass"], smooth_path=False, resolution=3)
    cylinder(0.018, 0.62, (BACK + 0.20, v, z + tall / 2 + 0.24), c["brass"], rot=(90, 0, 0), segments=20)
    light("AREA", (BACK + 0.20, v, z + tall / 2 + 0.21), 9, (1.0, 0.80, 0.58), size=0.05, size_y=0.6, rot=(0, 38, 0))


def tank(c):
    (u0, u1), (z0, z1), deep = TANK["u"], TANK["z"], TANK["deep"]
    water = material("previewwater", (0.01, 0.10, 0.14), 0.9, glow=(0.02, 0.30, 0.42), power=0.5)
    back = quad([(u0 - 0.4, LEFT + deep, z0 - 0.3), (u1 + 0.4, LEFT + deep, z0 - 0.3), (u1 + 0.4, LEFT + deep, z1 + 0.3), (u0 - 0.4, LEFT + deep, z1 + 0.3)], water, "tankback")
    back["proxy"] = True
    for a, b, p, q in ((u0 - 0.05, u1 + 0.05, z0 - 0.05, z0), (u0 - 0.05, u1 + 0.05, z1, z1 + 0.05), (u0 - 0.05, u0, z0, z1), (u1, u1 + 0.05, z0, z1)):
        span(a, LEFT - 0.025, p, b, LEFT + 0.09, q, c["brass"], bevel=0.004)
    light("AREA", ((u0 + u1) / 2, LEFT - 0.03, (z0 + z1) / 2), 70, (0.16, 0.72, 0.95), size=u1 - u0, size_y=z1 - z0, rot=(-90, 0, 0))


def war_map(c):
    (u0, u1), (z0, z1) = MAP["u"], MAP["z"]
    span(u0 - 0.05, RIGHT, z0 - 0.05, u1 + 0.05, RIGHT + 0.03, z1 + 0.05, c["brass"], bevel=0.004)
    picture(((u0 + u1) / 2, RIGHT + 0.032, (z0 + z1) / 2), u1 - u0, z1 - z0, (0, 1, 0), material("lairmap", image="lairmap", rough=0.35, glow=(1, 1, 1), power=1.6), name="war_map")


def extra(c):
    c |= {
        "lamps": [material(f"consolelamp_{k}", glow, 0.4, glow=glow, power=2.5) for k, glow in enumerate(((1.0, 0.45, 0.08), (1.0, 0.05, 0.03), (0.25, 0.85, 0.60)))],
        "linen": material("lairlinen", (0.62, 0.59, 0.55), 0.8),
        "silk": material("lairsilk", (0.030, 0.027, 0.031), 0.30, coat=0.2),
        "oxblood": material("oxblood", (0.085, 0.010, 0.012), 0.36, coat=0.2),
        "cognac": material("cognachide", (0.26, 0.095, 0.034), 0.36, coat=0.2),
        "forest": material("forestcloth", (0.02, 0.05, 0.035), 0.7),
        "ivory": material("ivorycloth", (0.52, 0.47, 0.38), 0.7),
        "fur": material("lairfur", (0.72, 0.69, 0.64), 1.0),
        "smoked": material("lairsmoked", (0.10, 0.085, 0.07), 0.08, 1.0),
        "amber": material("ambercrystal", (0.42, 0.13, 0.015), 0.06, coat=1.0),
        "smokeglass": material("smokecrystal", (0.05, 0.045, 0.04), 0.06, coat=1.0),
        "greenglass": material("greencrystal", (0.012, 0.06, 0.03), 0.06, coat=1.0),
        "clear": material("glass_lairclear", (0.95, 0.97, 0.97), 0.03, alpha=0.12),
    }
    return c


def lay_out(c):
    extra(c)
    names = table(c)
    bed(c), bar(c), tank(c), war_map(c), console(c), cat(c), painting(c)
    doors = shelves(c)
    return [inner_leaf(c), *doors, *(bpy.data.objects[n] for n in names)]
