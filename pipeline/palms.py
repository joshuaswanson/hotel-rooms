"""Models the browser repeats: palms near and far, a gull, a sailing canoe and a green islet."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from bake import freeze_modifiers, normalise_layers, project_uvs, select
from kit import *
from palm import palm_materials
from shore import SHAPES, palm_model, sheet

reset()
mats = palm_materials()
pieces = []


def keep(name, objects):
    bpy.context.view_layer.update()
    freeze_modifiers()
    for index, obj in enumerate(objects):
        if obj.get("keep_uv"):
            normalise_layers(obj)
        else:
            project_uvs(obj, index)
    select(objects)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objects) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = name
    pieces.append(obj)


for shape in SHAPES:
    keep(f"palm_{shape}", palm_model(shape, mats))
    keep(f"farpalm_{shape}", palm_model(shape, mats, fine=False))

# Gull: beak towards +X, wings along Y ----------------------------------------------------------------
white = material("gull_white", (0.82, 0.82, 0.80), 0.7)
grey = material("gull_grey", (0.34, 0.37, 0.41), 0.7)
black = material("gull_black", (0.015, 0.015, 0.018), 0.6)
orange = material("gull_beak", (0.75, 0.33, 0.03), 0.4)


def body(u, v):
    x = -0.27 + 0.56 * u
    profile = [(0, 0.012), (0.12, 0.035), (0.32, 0.066), (0.55, 0.077), (0.72, 0.06), (0.8, 0.045), (0.9, 0.044), (0.97, 0.028), (1, 0.008)]
    radius = float(np.interp(u, *zip(*profile)))
    lift = float(np.interp(u, [0, 0.5, 0.75, 0.9, 1], [0.012, 0, 0.012, 0.03, 0.026]))
    a = v * math.tau
    return Vector((x, radius * math.sin(a), lift + radius * 0.92 * math.cos(a)))


def wing(side, inner, outer):
    """A cambered blade whose trailing edge breaks into separate feathers."""

    def shape(u, v):
        s = inner + (outer - inner) * u
        chord = 0.155 * (1 - 0.15 * s) * (1 - s**5) + 0.012
        sweep = 0.05 * math.sin(math.pi * min(1, s * 1.35)) - 0.17 * max(0, s - 0.42) ** 1.4
        arch = 0.075 * math.sin(math.pi * min(1, s * 0.92)) - 0.02 * s
        notch = 0.016 * abs(math.sin(s * 46)) * (0.5 + 1.6 * s) if v > 0.8 else 0
        x = 0.085 + sweep - (chord - notch) * v
        return Vector((x, side * (0.04 + 0.66 * s), 0.035 + arch + 0.018 * math.sin(math.pi * v) - 0.012 * v))

    return shape


gull = [sheet(26, 18, body, white, "body")]
for side in (-1, 1):
    gull += [sheet(34, 10, wing(side, 0, 0.8), grey, "wing", thickness=0.006), sheet(16, 10, wing(side, 0.8005, 1.0), black, "tip", thickness=0.004)]
    gull.append(sphere(0.006, (0.253, side * 0.028, 0.04), black, segments=10))
gull.append(sheet(12, 6, lambda u, v: Vector((-0.2 - 0.14 * v - 0.012 * math.cos((u - 0.5) * 3) * v, (u - 0.5) * (0.05 + 0.13 * v), 0.012 - 0.006 * v)), white, "tail", thickness=0.004))
gull.append(lathe([(0, 0), (0.015, 0), (0.012, 0.028), (0.005, 0.05), (0, 0.056)], (0.279, 0, 0.024), orange, rot=(0, 97, 0), segments=14))
keep("gull", gull)

# Sailing canoe on the horizon: bow towards +X -------------------------------------------------------------
paint, sail, spar = material("boat_hull", (0.30, 0.07, 0.04), 0.5), material("boat_sail", (0.88, 0.80, 0.66), 0.9), material("boat_spar", (0.36, 0.23, 0.11), 0.6)
hull = sheet(40, 16, lambda u, v: Vector(((u * 2 - 1) * 4.2, 0.5 * (1 - abs(u * 2 - 1) ** 3) * math.sin((v * 2 - 1) * math.pi / 2), 0.62 + 0.6 * abs(u * 2 - 1) ** 4 - 0.85 * math.cos((v * 2 - 1) * math.pi / 2) ** 0.7)), paint, "hull", thickness=0.05)
mast = tube([(0.7, 0, 0), (0.7, 0, 3), (0.65, 0, 6.6)], 0.06, spar, resolution=2)
yard = tube([(2.5, 0.05, 0.7), (0.9, 0.05, 4.2), (-0.9, 0.05, 8.2)], 0.05, spar, resolution=2)
boom = tube([(2.5, 0.05, 0.7), (0, 0.25, 1.1), (-3.0, 0.5, 1.9)], 0.045, spar, resolution=2)


def canvas(u, v):
    a, b = Vector((2.5, 0.05, 0.7)).lerp(Vector((-0.9, 0.05, 8.2)), u), Vector((2.5, 0.05, 0.7)).lerp(Vector((-3.0, 0.5, 1.9)), u)
    return a.lerp(b, v) + Vector((0, 0.75 * math.sin(math.pi * v) * math.sin(math.pi * min(1, u * 0.9)), 0))


floats = tube([(-2.4, -2.1, 0.12), (0, -2.1, 0.02), (2.4, -2.1, 0.16)], 0.13, paint, resolution=3)
arms = [tube([(x, 0, 0.6), (x, -1.2, 0.75), (x, -2.1, 0.12)], 0.045, spar, resolution=2) for x in (-1.2, 1.2)]
keep("canoe", [hull, mast, yard, boom, floats, *arms, sheet(24, 14, canvas, sail, "sail", thickness=0.01)])

# Islet across the lagoon ---------------------------------------------------------------------------------------
scrub, strand = material("islet_green", (0.045, 0.085, 0.025), 0.9), material("islet_sand", (0.62, 0.53, 0.38), 0.9)


def mound(u, v):
    a, r = u * math.tau, v
    reach = 34 * (1 + 0.22 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 4))))
    x, y = reach * r * math.cos(a), reach * 0.6 * r * math.sin(a)
    height = 6.5 * (1 - r**1.6) ** 1.3 * (0.75 + 0.5 * noise.noise(Vector((x * 0.09, y * 0.09, 2)))) + 0.8 * noise.noise(Vector((x * 0.5, y * 0.5, 7))) * (1 - r)
    return Vector((x, y, 0.55 + height))


keep("islet", [sheet(90, 34, mound, scrub, "mound"), sheet(90, 6, lambda u, v: mound(u, 1) * Vector((1, 1, 0)).length * 0 + Vector((mound(u, 1).x * (0.97 + 0.12 * v), mound(u, 1).y * (0.97 + 0.12 * v), 0.6 - 0.9 * v)), strand, "strand")])

for obj in pieces:
    print("@@", obj.name, len(obj.data.polygons), [round(d, 2) for d in obj.dimensions], [m.name for m in obj.data.materials])
BUILD.mkdir(exist_ok=True)
select(pieces)
bpy.ops.export_scene.gltf(filepath=str(BUILD / "palms.glb"), use_selection=True, export_format="GLB", export_animations=False)
