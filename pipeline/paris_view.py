"""Paints what lies beyond the street: the tower, lit from inside, and the roofs of the city out to the horizon, each on nothing. Run in Blender; make_paris.py finishes them."""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))

from bake import use_gpu
from france_plan import FAR, FRONT, GAP, NEAR, STREET, TALL, TOWER

ROOT = Path(__file__).resolve().parent.parent
QUICK = "quick" in sys.argv
WHAT = "tower" if "tower" in sys.argv else "city"
EYE = (FRONT + 1.2, 0.0, 1.62)
AROUND, LOW, HIGH = 100.0, -13.0, 7.0
rng = np.random.default_rng(1889)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def shader(name, colour, rough=0.8, glow=None, power=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*colour, 1), rough
    if glow:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*glow, 1), power
    return mat


def lamp(kind, at, energy, colour, size, rot=(0, 0, 0)):
    data = bpy.data.lights.new(kind, kind)
    data.energy, data.color = energy, colour
    if kind == "AREA":
        data.size = size
    elif kind == "SUN":
        data.angle = size
    else:
        data.shadow_soft_size = size
    obj = bpy.data.objects.new(kind, data)
    obj.location, obj.rotation_euler = at, [math.radians(a) for a in rot]
    scene.collection.objects.link(obj)
    return obj


def render(name, wide, high, samples):
    use_gpu()
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, high, 100
    scene.render.film_transparent = True
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 3
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "16"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(ROOT / "build" / f"{name}.exr")
    bpy.ops.render.render(write_still=True)
    print("@@ drawn", name)


def tower():
    """Three hundred and thirty metres of iron with three hundred lamps inside it, all pointing up."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "france" / "tower4.glb"))
    parts = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(b) for o in parts for b in o.bound_box]
    low, high = (Vector(map(pick, zip(*points))) for pick in (min, max))
    scale = TALL / (high.z - low.z)
    middle = (low + high) / 2
    fit = Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector((middle.x, middle.y, low.z)))
    iron = shader("iron", (0.34, 0.24, 0.15), 0.55)
    for obj in parts:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = fit @ matrix
        obj.data.materials.clear()
        obj.data.materials.append(iron)
    gold = (1.0, 0.56, 0.18)
    half = lambda z: np.interp(z, [0, 57, 115, 200, 276, 300], [50, 27, 14, 6.5, 4, 2])
    for z, count, power in ((3, 4, 2.6e5), (20, 4, 2.0e5), (40, 4, 1.5e5), (62, 5, 1.7e5), (80, 4, 1.1e5), (98, 4, 0.9e5), (120, 5, 1.1e5), (136, 1, 2.6e5), (152, 1, 2.4e5), (168, 1, 2.2e5), (184, 1, 2.0e5), (200, 1, 1.8e5), (216, 1, 1.6e5), (232, 1, 1.5e5), (248, 1, 1.4e5), (264, 1, 1.3e5), (278, 1, 0.9e5), (292, 1, 0.6e5)):
        reach = half(z) * 0.78
        for k in range(count):
            a = math.pi / 4 + k * math.pi / 2
            at = (reach * math.cos(a) * 1.35, reach * math.sin(a) * 1.35, z) if count >= 4 and k < 4 else (0, 0, z)
            lamp("POINT", at, power, gold, 1.5)
        lamp("POINT", (-reach * 1.4 - 26, 0, z - 12), power * (1.5 if z < 125 else 1.9), gold, 6)
    for x, y in ((-90, -60), (-90, 60), (-60, 0)):
        lamp("POINT", (x, y, -8), 9e5, gold, 12)
    lamp("SUN", (0, 0, 0), 0.02, (0.4, 0.55, 1.0), 3.0, (30, 0, 0))
    camera = bpy.data.cameras.new("eye")
    camera.type, camera.ortho_scale, camera.clip_end = "ORTHO", 340.0, 5000
    eye = bpy.data.objects.new("eye", camera)
    eye.location = (-1500, 0, 165)
    eye.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    scene.collection.objects.link(eye)
    scene.camera = eye
    high_ = 1360 if QUICK else 2720
    render("paris_tower", high_ * 5 // 12, high_, 48 if QUICK else 256)


def mesh(name, faces, mat, uvs=None, tint=None):
    points = [p for f in faces for p in f]
    starts = np.cumsum([0, *[len(f) for f in faces]])
    made = bpy.data.meshes.new(name)
    made.from_pydata(points, [], [tuple(range(a, b)) for a, b in zip(starts, starts[1:])])
    if uvs is not None:
        made.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray([p for f in uvs for p in f], np.float32).ravel())
    if tint is not None:
        made.attributes.new("tint", "FLOAT_COLOR", "FACE").data.foreach_set("color", np.asarray(tint, np.float32).ravel())
    made.materials.append(mat)
    obj = bpy.data.objects.new(name, made)
    scene.collection.objects.link(obj)
    return obj


def windowed():
    """Pale stone with rows of tall windows, a few of them lit."""
    mat = shader("walls", (0.42, 0.37, 0.30))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links

    def do(kind, a, b=0.0):
        node = nodes.new("ShaderNodeMath")
        node.operation = kind
        for socket, value in zip(node.inputs, (a, b)):
            socket.default_value = value if isinstance(value, (int, float)) else 0
            if not isinstance(value, (int, float)):
                links.new(value, socket)
        return node.outputs[0]

    uv, tint, parts = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeSeparateXYZ")
    tint.layer_name = "tint"
    links.new(uv.outputs[0], parts.inputs[0])
    own = nodes.new("ShaderNodeSeparateColor")
    links.new(tint.outputs[0], own.inputs[0])
    across, up = do("DIVIDE", parts.outputs[0], 2.4), do("DIVIDE", parts.outputs[1], 3.2)
    cell = nodes.new("ShaderNodeCombineXYZ")
    links.new(do("FLOOR", across), cell.inputs[0]), links.new(do("FLOOR", up), cell.inputs[1]), links.new(do("MULTIPLY", own.outputs[0], 977.0), cell.inputs[2])
    noise = nodes.new("ShaderNodeTexWhiteNoise")
    links.new(cell.outputs[0], noise.inputs[0])
    fu, fv = do("FRACT", across), do("FRACT", up)
    glass = do("MULTIPLY", do("MULTIPLY", do("GREATER_THAN", fu, 0.27), do("LESS_THAN", fu, 0.73)), do("MULTIPLY", do("GREATER_THAN", fv, 0.12), do("LESS_THAN", fv, 0.80)))
    lit = do("MULTIPLY", glass, do("LESS_THAN", noise.outputs[0], 0.17))
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (1, 0.56, 0.24, 1)
    links.new(do("MULTIPLY", lit, 0.95), bsdf.inputs["Emission Strength"])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.42, 0.37, 0.30, 1), (0.03, 0.04, 0.06, 1)
    links.new(glass, mix.inputs[0]), links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def city():
    """Blocks of houses that all stop at the same height, as the law had it, cut by streets with lamps in them."""
    walls, wall_uv, wall_tint, roofs, stacks, pots, lamps = [], [], [], [], [], [], []

    def block(x0, y0, x1, y1, turn, middle):
        c, s = math.cos(turn), math.sin(turn)
        spot = lambda x, y, z: (middle[0] + x * c - y * s, middle[1] + x * s + y * c, z)
        own, slide = (rng.random(), rng.random(), rng.random(), 1), rng.uniform(0, 40)
        eave, tall = STREET + rng.normal(17.6, 1.3), rng.uniform(2.6, 3.6)
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for (a, b), (p, q) in zip(ring, ring[1:] + ring[:1]):
            long = math.dist((a, b), (p, q))
            walls.append([spot(a, b, STREET), spot(p, q, STREET), spot(p, q, eave), spot(a, b, eave)])
            wall_uv.append([(slide, 0), (slide + long, 0), (slide + long, eave - STREET), (slide, eave - STREET)]), wall_tint.append(own)
        rings = [[(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)] for i in (0.0, 1.2, min(x1 - x0, y1 - y0) * 0.46)]
        for low, high, z0, z1 in ((rings[0], rings[1], eave, eave + tall), (rings[1], rings[2], eave + tall, eave + tall + 1.3)):
            for k in range(4):
                n = (k + 1) % 4
                roofs.append([spot(*low[k], z0), spot(*low[n], z0), spot(*high[n], z1), spot(*high[k], z1)])
        roofs.append([spot(*p, eave + tall + 1.3) for p in rings[2]])
        long = x1 - x0 > y1 - y0
        run, half = (x1 - x0, (y1 - y0) / 2) if long else (y1 - y0, (x1 - x0) / 2)
        for k in range(1, max(2, int(run / 13))):
            at, d0, d1, top = run * k / max(2, int(run / 13)), 0.35, half * rng.uniform(1.0, 1.75), eave + tall + rng.uniform(1.6, 3.0)
            box = (lambda x, y, z: spot(x0 + x, y0 + y, z)) if long else (lambda x, y, z: spot(x0 + y, y0 + x, z))
            corners = [(at - 0.35, d0 + 1), (at + 0.35, d0 + 1), (at + 0.35, d1), (at - 0.35, d1)]
            for a, b in zip(corners, corners[1:] + corners[:1]):
                stacks.append([box(*a, eave + 1), box(*b, eave + 1), box(*b, top), box(*a, top)])
            stacks.append([box(*p, top) for p in corners])
            for j in range(int((d1 - d0 - 1) / 0.6)):
                y, tip = d0 + 1.3 + 0.6 * j, top + rng.uniform(0.4, 0.9)
                pot = [(at - 0.13, y - 0.13), (at + 0.13, y - 0.13), (at + 0.13, y + 0.13), (at - 0.13, y + 0.13)]
                pots.extend([box(*a, top), box(*b, top), box(*b, tip), box(*a, tip)] for a, b in zip(pot, pot[1:] + pot[:1]))

    for side in (-1, 1):
        at = FAR
        while at < TOWER - 330:
            long = float(rng.uniform(40, 75))
            for deep in range(0, 1):
                block(0, 0, long, 13, 0, (at, side * GAP if side > 0 else -GAP - 13))
            at += long + (12 if rng.random() < 0.7 else 0.4)
    turns = {}
    for i in range(-16, 60):
        for j in range(-44, 45):
            quarter = (i // 7, j // 8)
            turn = turns.setdefault(quarter, float(rng.uniform(-0.35, 0.35)))
            x, y = i * 34.0 + 30, j * 34.0
            long, wide = rng.uniform(20, 27), rng.uniform(17, 25)
            away = math.hypot(x - EYE[0], y - EYE[1])
            if (abs(y) < 58 and x < TOWER - 270) or away < 62 or x < 8 or (x > TOWER - 300 and abs(y) < 215) or (NEAR - 20 < x < NEAR + 26 and abs(y) < 74):
                continue
            block(-long / 2, -wide / 2, long / 2, wide / 2, turn, (x, y))
            if rng.random() < 0.6:
                lamps.append((x + 17 * math.cos(turn), y + 17 * math.sin(turn), STREET + 5))
    for side in (-1, 1):
        for x0, x1, y0 in ((NEAR + 26, FAR, GAP + 24), (FAR, TOWER - 330, GAP + 25)):
            at = x0
            while at < x1:
                long = float(rng.uniform(26, 46))
                block(0, 0, long, 14, 0, (at, side * y0 if side > 0 else -y0 - 14)), block(0, 0, long * 0.9, 13, 0, (at + 3, side * (y0 + 17) if side > 0 else -y0 - 30))
                at += long + 1.5
        at = 74.0
        while at < 700:
            long = float(rng.uniform(24, 44))
            block(0, 0, 13, long, 0, (NEAR, at if side > 0 else -at - long)), block(0, 0, 13, long, 0, (FRONT - 13, at if side > 0 else -at - long))
            at += long + (11 if rng.random() < 0.3 else 0.4)
    print("@@ blocks", len(walls) // 4)
    mesh("walls", walls, windowed(), wall_uv, wall_tint)
    roof = shader("roofs", (0.20, 0.235, 0.28), 0.38)
    mesh("roofs", roofs, roof), mesh("stacks", stacks, shader("stacks", (0.36, 0.28, 0.21))), mesh("pots", pots, shader("pots", (0.34, 0.14, 0.08)))
    ground = 60000.0
    mesh("ground", [[(-200, -ground, STREET), (ground, -ground, STREET), (ground, ground, STREET), (-200, ground, STREET)]], shader("ground", (0.05, 0.05, 0.055), 0.75))
    glow = shader("lamps", (1, 0.6, 0.3), glow=(1, 0.56, 0.24), power=26)
    for x, y in ((x, s * 5.2) for x in range(int(FAR), int(TOWER - 330), 24) for s in (-1, 1)):
        lamps.append((x, y, STREET + 5))
    small = [[(x - 0.22, y - 0.22, z), (x + 0.22, y - 0.22, z), (x + 0.22, y + 0.22, z + 0.5), (x - 0.22, y + 0.22, z + 0.5)] for x, y, z in lamps]
    mesh("lamps", small, glow)
    trees = shader("trees", (0.020, 0.035, 0.014))
    import bmesh
    from mathutils import noise

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for vertex in bm.verts:
        vertex.co *= 0.8 + 0.3 * noise.noise(vertex.co * 2.3) + 0.16 * noise.noise(vertex.co * 6) + 0.12 * noise.noise(vertex.co * 13)
    crown = bpy.data.meshes.new("crown")
    bm.to_mesh(crown)
    crown.materials.append(trees)
    for _ in range(1500):
        x, y = rng.uniform(TOWER - 320, TOWER + 60), rng.uniform(-210, 210)
        if abs(y) < 6 or (abs(x - TOWER) < 66 and abs(y) < 66):
            continue
        obj = bpy.data.objects.new("tree", crown)
        r = rng.uniform(4.0, 6.5)
        obj.location, obj.scale, obj.rotation_euler = (x, y, STREET + 8 + rng.uniform(-1, 2)), (r, r, r * 1.35), (0, 0, rng.uniform(0, 6))
        scene.collection.objects.link(obj)
    landmarks()
    lamp("AREA", (300, 0, 900), 9e7, (0.34, 0.47, 1.0), 2600)
    lamp("SUN", (0, 0, 0), 0.10, (1.0, 0.52, 0.28), 0.5, (0, 86, 0))
    for k in range(70):
        lamp("POINT", (FAR + 6 + 13 * k * 0.5, (5.2 if k % 2 else -5.2), STREET + 5.2), 500, (1, 0.6, 0.3), 0.3)
    camera = bpy.data.cameras.new("eye")
    camera.type, camera.clip_end = "PANO", 90000
    holder = camera if hasattr(camera, "panorama_type") else camera.cycles
    holder.panorama_type = "EQUIRECTANGULAR"
    holder.latitude_min, holder.latitude_max, holder.longitude_min, holder.longitude_max = math.radians(LOW), math.radians(HIGH), math.radians(-AROUND), math.radians(AROUND)
    eye = bpy.data.objects.new("eye", camera)
    eye.location, eye.rotation_euler = EYE, (math.pi / 2, 0, -math.pi / 2)
    scene.collection.objects.link(eye)
    scene.camera = eye
    layer = scene.view_layers[0]
    layer.use_pass_mist = True
    scene.world = bpy.data.worlds.new("mist")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.075, 0.16, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 1.6
    scene.world.mist_settings.start, scene.world.mist_settings.depth, scene.world.mist_settings.falloff = 0, 6000, "LINEAR"
    wide = 4096 if QUICK else 10240
    use_gpu()
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, round(wide * (HIGH - LOW) / (2 * AROUND)), 100
    scene.render.film_transparent = True
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 32 if QUICK else 160, True, 3
    scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR_MULTILAYER", "32"
    scene.render.filepath = str(ROOT / "build" / "paris_city.exr")
    bpy.ops.render.render(write_still=True)
    print("@@ drawn city")


def turned(profile, at, mat, sides=32):
    ring = lambda r, z: [(at[0] + r * math.cos(k / sides * math.tau), at[1] + r * math.sin(k / sides * math.tau), at[2] + z) for k in range(sides)]
    faces = []
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        a, b = ring(r0, z0), ring(r1, z1)
        faces += [[a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]] for k in range(sides)]
    return mesh("turned", faces, mat)


def landmarks():
    """The gilded dome of the Invalides, the dark slab at Montparnasse, and the white church on its hill."""
    gold, pale = shader("gold", (0.7, 0.45, 0.12), 0.35, (1.0, 0.62, 0.22), 0.55), shader("pale", (0.75, 0.70, 0.62), 0.8, (1.0, 0.76, 0.48), 0.42)
    spot = lambda azimuth, far: (EYE[0] + far * math.cos(math.radians(azimuth)), EYE[1] + far * math.sin(math.radians(azimuth)), STREET)
    turned([(20, 0), (20, 40), (15, 42), (15, 60)], spot(33, 1150), pale)
    turned([(15.5, 60), (15, 68), (12.5, 77), (8, 84), (4, 88), (3.4, 97), (1.4, 100), (0.2, 112)], spot(33, 1150), gold)
    x, y, z = spot(56, 2600)
    ring = [(-16, -30), (16, -30), (21, 0), (16, 30), (-16, 30), (-21, 0)]
    turn = math.radians(56)
    lay = lambda a, b, h: (x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn), z + h)
    mesh("slab", [[lay(*p, 0), lay(*q, 0), lay(*q, 210), lay(*p, 210)] for p, q in zip(ring, ring[1:] + ring[:1])], windowed(), [[(0, 0), (60, 0), (60, 210), (0, 210)]] * 6, [(0.3, 0.2, 0.1, 1)] * 6)
    hill = spot(-62, 3600)
    turned([(900, 0), (640, 35), (380, 66), (150, 82), (0, 85)], hill, shader("hill", (0.10, 0.10, 0.10)), 48)
    top = Vector((*hill[:2], STREET + 80))
    for dx, dy, r, tall in ((0, 0, 11, 1.0), (-14, -17, 5, 0.62), (-14, 17, 5, 0.62), (14, -17, 5, 0.62), (14, 17, 5, 0.62)):
        turned([(r, 0), (r, 40 * tall), (r * 1.02, 48 * tall), (r * 0.9, 60 * tall), (r * 0.6, 72 * tall), (r * 0.25, 79 * tall), (r * 0.22, 86 * tall), (0.1, 92 * tall)], top + Vector((dx, dy, 0)), pale, 24)


tower() if WHAT == "tower" else city()
