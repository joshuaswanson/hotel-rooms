"""A Simmental cow with her bell, and the red and white train that runs past, an end car and a middle one. All face along +X."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import freeze_modifiers, normalise_layers, project_uvs, select, smooth_bevels
from chalet_house import stuff
import numpy as np
from kit import *
from ryokan_yard import join_parts

TALL = 1.46


def cow(c):
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "alps" / "cow.glb"))
    beast = next(o for o in bpy.data.objects if o.type == "MESH")
    world = beast.matrix_world.copy()
    beast.parent = None
    for obj in [o for o in bpy.data.objects if o != beast]:
        bpy.data.objects.remove(obj)
    points = np.array([(world @ v.co)[:] for v in beast.data.vertices])
    low, high = points.min(0), points.max(0)
    scale = TALL / (high[2] - low[2])
    beast.matrix_world = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])) @ world
    beast["keep_uv"] = beast["scan"] = True
    beast.data.materials[0].name = "cowcoat"
    middle, across, down = Vector((0.98, 0, 1.13)), 0.175, 0.265
    vertices, uvs, faces, run = [], [], [], 0.0
    ring = [middle + Vector((0.10 * -math.cos(a) * 0.6, across * math.sin(a), down * math.cos(a) - 0.03)) for a in np.linspace(0, math.tau, 49)]
    for k, p in enumerate(ring):
        run += (p - ring[k - 1]).length if k else 0
        for s in (-1, 1):
            vertices.append(p + Vector((s * 0.045, 0, 0))), uvs.append(((s + 1) / 2, run / 0.75))
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(48)]
    collar = mesh_object("collar", vertices, faces, uvs, c["strap"], 60)
    collar["keep_uv"] = True
    collar.modifiers.new("t", "SOLIDIFY").thickness = 0.008
    r = 0.085
    mouth = Vector((1.04, 0, 1.13 - down - 0.03 - r * 1.75))
    bell = [
        lathe([(0, r * 1.5), (r * 0.6, r * 1.25), (r * 0.72, r * 0.6), (r * 0.9, 0), (r, 0), (r * 1.02, r * 0.05), (r * 0.93, r * 0.25), (r * 0.83, r * 0.6), (r * 0.76, r * 1.05), (r * 0.62, r * 1.35), (r * 0.4, r * 1.58), (0, r * 1.64)], mouth, c["bronze"], segments=36, smooth=50),
        sphere(r * 0.17, mouth + Vector((0, 0, r * 0.05)), c["iron"], segments=12),
    ]
    return [beast, collar, *bell]


LIVERY = {"White": "body", "material": "red", "Black": "black", "Blue": "blue", "Yellow": "yellow", "gray": "black", "material_0": "black"}


def livery():
    return {
        "body": material("trainwhite", (0.54, 0.545, 0.545), 0.24, coat=0.6),
        "red": material("trainred", (0.62, 0.008, 0.006), 0.22, coat=0.6),
        "black": material("trainblack", (0.014, 0.014, 0.016), 0.3),
        "blue": material("trainblue", (0.05, 0.07, 0.24), 0.3),
        "yellow": material("trainyellow", (0.72, 0.58, 0.04), 0.3),
        "pane": material("trainpane", (0.020, 0.028, 0.034), 0.05),
        "roof": material("trainroof", (0.42, 0.43, 0.44), 0.5),
        "duct": material("trainduct", (0.24, 0.245, 0.25), 0.55),
        "under": material("trainunder", (0.045, 0.043, 0.041), 0.7),
        "steel": material("trainsteel", (0.20, 0.195, 0.19), 0.45),
        "insulator": material("traininsulator", (0.30, 0.055, 0.03), 0.25),
    }


def borrowed(name, wanted, matrix, paint):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "alps" / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    kept = []
    for obj in fresh:
        if obj.type == "MESH" and int(obj.name.split("_")[1].split(".")[0]) in wanted:
            mesh = obj.data
            mesh.transform(matrix @ obj.matrix_world)
            obj.parent, obj.matrix_world = None, Matrix()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015)
            bm.to_mesh(mesh)
            bm.free()
            chosen = paint(mesh.materials[0].name)
            mesh.materials.clear()
            mesh.materials.append(chosen)
            if "custom_normal" in mesh.attributes:
                mesh.attributes.remove(mesh.attributes["custom_normal"])
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=math.radians(44))
            kept.append(obj)
    for obj in fresh:
        if obj not in kept:
            bpy.data.objects.remove(obj)
    return kept


SCALE, SKIRT = 1.85, 0.30


def lettered(body, words, tall, x, z, side, mat, shape=None):
    """Lettering, or a flat shape, laid against the side of the car whatever the way that leans."""
    if shape:
        made = shape
    else:
        curve = bpy.data.curves.new("words", "FONT")
        curve.body, curve.size, curve.align_x = words, tall / 0.72, "CENTER"
        curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Arial Bold.ttf", check_existing=True)
        curve.resolution_u = 3
        flat = bpy.data.objects.new("words", curve)
        bpy.context.scene.collection.objects.link(flat)
        bpy.context.view_layer.update()
        made = [(v.co.copy(), None) for v in flat.to_mesh().vertices], [tuple(p.vertices) for p in flat.to_mesh().polygons]
        made = [p for p, _ in made[0]], made[1]
        bpy.data.objects.remove(flat)
    points, faces = made
    laid = []
    for p in points:
        start = Vector((x - side * p.x, side * 4, z + p.y))
        hit = body.ray_cast(start, Vector((0, -side, 0)))
        laid.append(Vector((start.x, (hit[0].y if hit[0] else side * 1.31) + side * 0.004, start.z)))
    return mesh_object("lettering", laid, faces, [(0, 0)] * len(laid), mat)


def arrows(tall):
    """The railway's cross, whose arms end in arrows."""
    a, w, h = tall * 0.17, tall * 0.075, tall * 0.5
    bar = [(-h * 0.98, -w), (h * 0.98, -w), (h * 0.98, w), (-h * 0.98, w)]
    post = [(-w, w), (w, w), (w, h * 0.62), (-w, h * 0.62)]
    points, faces = [], []
    for outline in (bar, post, [(x, -y) for x, y in post[::-1]]):
        faces.append(tuple(range(len(points), len(points) + 4))), points.extend(outline)
    for s in (-1, 1):
        tip, back = s * h * 1.62, s * h * 0.98
        for t in (-1, 1):
            strip = [(back - s * a * 0.2, t * w), (tip, t * 0.0), (tip - s * h * 0.62, t * h * 0.66), (tip - s * h * 0.95, t * h * 0.66)]
            order = strip if s * t > 0 else strip[::-1]
            faces.append(tuple(range(len(points), len(points) + 4))), points.extend(order)
    return [Vector((x, y, 0)) for x, y in points], faces


def bogie(x, c):
    parts = []
    for dx in (-1.15, 1.15):
        for y in (-0.62, 0.62):
            s = 1 if y > 0 else -1
            parts.append(lathe([(0, -0.07), (0.06, -0.07), (0.07, -0.03), (0.33, -0.02), (0.36, -0.065), (0.42, -0.065), (0.42, 0.05), (0.45, 0.06), (0.45, 0.075), (0, 0.075)], (x + dx, y, 0.43), c["steel"], rot=(90 * s, 0, 0), segments=40))
            parts.append(cylinder(0.12, 0.16, (x + dx, y + s * 0.16, 0.43), c["under"], rot=(90, 0, 0), segments=24))
            for k in range(6):
                parts.append(torus(0.075, 0.016, (x + dx, y + s * 0.18, 0.57 + 0.036 * k), c["under"], segments=18, sides=6))
        parts.append(cylinder(0.08, 1.2, (x + dx, 0, 0.43), c["steel"], rot=(90, 0, 0), segments=20))
    for y in (-0.80, 0.80):
        parts.append(tube([(x - 1.55, y, 0.46), (x - 0.95, y, 0.60), (x - 0.5, y, 0.42), (x + 0.5, y, 0.42), (x + 0.95, y, 0.60), (x + 1.55, y, 0.46)], 0.075, c["under"], resolution=3))
        parts.append(cylinder(0.20, 0.30, (x, y * 0.92, 0.62), c["under"], segments=28))
    parts.append(box((0.9, 1.7, 0.18), (x, 0, 0.58), c["under"], bevel=0.03))
    return parts


def on_roof(x, long, wide, tall, top, c, mat="roof", fans=0):
    parts = [box((long, wide, tall), (x, 0, top + tall / 2 - 0.05), c[mat], bevel=0.05)]
    for s in (-1, 1):
        for k in range(int(long / 0.09) - 3):
            parts.append(box((0.03, 0.012, tall * 0.5), (x - long / 2 + 0.18 + 0.09 * k, s * (wide / 2 + 0.002), top + tall * 0.42), c["duct"], bevel=0))
    for k in range(fans):
        parts.append(torus(0.27, 0.02, (x + (k - (fans - 1) / 2) * 0.72, 0, top + tall - 0.045), c["duct"], segments=32, sides=6)), parts.append(cylinder(0.25, 0.012, (x + (k - (fans - 1) / 2) * 0.72, 0, top + tall - 0.047), c["black"], segments=32, bevel=0))
        for j in range(5):
            parts.append(box((0.5, 0.022, 0.01), (x + (k - (fans - 1) / 2) * 0.72, 0, top + tall - 0.038), c["duct"], rot=(0, 0, 36 * j), bevel=0))
    return parts


def carriage(which):
    c = livery()
    wanted, middle, long = {"end": ((4, 5, 6, 7, 8, 9, 13, 33, 39), -2.77, 11.31), "middle": ((15, 16, 17, 18, 19, 20, 35), -13.2, 9.79)}[which]
    lay = Matrix.Scale(SCALE, 4) @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Translation((0.25, -middle, 1.14))
    lay = Matrix.Translation((0, 0, SKIRT)) @ lay
    parts = borrowed("flirt", wanted, lay, lambda name: c[LIVERY.get(name if name.startswith("Material") else name.split(".")[0], "pane")])
    side = BVHTree.FromPolygons([v.co.copy() for v in parts[0].data.vertices], [tuple(p.vertices) for p in parts[0].data.polygons])
    top, half = SKIRT + 2.00 * SCALE, long / 2 * SCALE
    if which == "end":
        parts += on_roof(-1.0, 3.4, 1.7, 0.36, top, c, fans=3) + on_roof(-6.0, 2.2, 1.5, 0.28, top, c)
    else:
        parts += on_roof(-5.6, 2.6, 1.7, 0.36, top, c, fans=2) + on_roof(5.4, 3.0, 1.6, 0.32, top, c, fans=2)
        arm = borrowed("re44", (7, 11), Matrix.Translation((0, 0, top - 2.86)) @ Matrix.Scale(1.0, 4), lambda name: c["insulator"] if name.startswith("Material.003") else c["black"])
        for obj in arm:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < top - 0.08 or v.co.x < 0.3], context="VERTS")
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.transform(Matrix.Translation((-3.2, -0.04, 0)))
        parts += arm
        print("@@ pantograph", max(v.co.z for o in arm for v in o.data.vertices))
        for y in (-0.45, 0.45):
            parts.append(tube([(-4.1, y, top + 0.05), (3.6, y, top + 0.05)], 0.03, c["duct"], smooth_path=False))
    for s in (-1, 1):
        parts += bogie(s * half * (0.64 if which == "end" else 0.70) - (0.4 if which == "end" else 0), c)
        if which == "end":
            x, z = 7.1, SKIRT + 1.62
            parts.append(lettered(side, "SBB CFF FFS", 0.17, x, z, s, c["black"]))
            box_ = [Vector((x_, y, 0)) for x_, y in ((-0.40, -0.2), (0.40, -0.2), (0.40, 0.2), (-0.40, 0.2))]
            parts.append(lettered(side, "", 0, x, z + 0.56, s, c["red"], (box_, [(0, 1, 2, 3)])))
            mark = lettered(side, "", 0, x, z + 0.56, s, c["body"], arrows(0.26))
            mark.data.transform(Matrix.Translation((0, s * 0.004, 0)))
            parts.append(mark)
    return parts


def ready(parts, name):
    """Texture coordinates first, since joining drops the shared frame they are measured in."""
    smooth_bevels()
    bpy.context.view_layer.update()
    freeze_modifiers()
    for index, part in enumerate(parts):
        if part.get("keep_uv"):
            normalise_layers(part)
        else:
            project_uvs(part, index)
    return join_parts(parts, name, (0, 0, 0))


reset()
c = stuff()
animals = ready(cow(c), "cow")
animals["scan"] = True
cars = [ready(carriage(which), f"car_{which}") for which in ("end", "middle")]
select([animals, *cars])
for obj in (animals, *cars):
    print("@@", obj.name, len(obj.data.polygons), [round(d, 2) for d in obj.dimensions])
if __import__("os").environ.get("PREVIEW"):
    from bake import preview

    cars[1].location.x = -10.43 * SCALE
    light("SUN", (0, 0, 20), 4, rot=(35, 25, 0))
    bpy.context.scene.world = bpy.data.worlds.new("sky")
    bpy.context.scene.world.use_nodes = True
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.7, 0.9, 1)
    animals.hide_render = True
    preview("herd", [((14, -5, 2.4), (6, 0, 2.0)), ((-14, -11, 5.0), (-17, 0, 3.0)), ((5, -10, 4.5), (-2, 0, 2.6)), ((8, 5, 1.8), (6, 0, 1.9))], 24)
    sys.exit()
bpy.ops.export_scene.gltf(filepath=str(BUILD / "herd.glb"), use_selection=True, export_format="GLB", export_animations=False, export_skins=False)
