"""Draws the city from the hanok's wall, all the way round, as one wide picture. Run in Blender after make_seoul.py; make_city.py finishes it."""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.append(str(Path(__file__).parent))

from bake import use_gpu
from hanok_plan import MOON_AT, MOON_UP

ROOT = Path(__file__).resolve().parent.parent
EYE, STEEPER, TALLER = 52.0, 1.7, 1.2
WIDE, LOW, HIGH = 12288, -14.0, 20.0
TOWER, LOTTE = (37.5512, 126.9882), (37.5126, 127.1025)
HERE = (37.5826, 126.9846)
NEAR = 260.0
QUICK = "quick" in sys.argv

bpy.ops.wm.read_factory_settings(use_empty=True)
data = np.load(ROOT / "build" / "seoul.npz")
land, (col0, row0), pixel = data["land"], data["origin"], float(data["pixel"])
rng = np.random.default_rng(8)


def height(east, north):
    r, c = np.clip(row0 - np.asarray(north, float) / pixel, 0, land.shape[0] - 1.01), np.clip(col0 + np.asarray(east, float) / pixel, 0, land.shape[1] - 1.01)
    i, j = r.astype(int), c.astype(int)
    a, b = r - i, c - j
    return (land[i, j] * (1 - b) + land[i, j + 1] * b) * (1 - a) + (land[i + 1, j] * (1 - b) + land[i + 1, j + 1] * b) * a


home = float(height(0.0, 0.0))
lifted = lambda e, n: (height(e, n) - home) * STEEPER - (np.asarray(e, float) ** 2 + np.asarray(n, float) ** 2) / 1.48e7
metres = lambda lat, lon: ((lon - HERE[1]) * 111320 * math.cos(math.radians(HERE[0])), (lat - HERE[0]) * 110990)


def build(name, vertices, faces, mat, uvs=None, tint=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    if uvs is not None:
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    if tint is not None:
        mesh.attributes.new("tint", "FLOAT_COLOR", "FACE").data.foreach_set("color", np.asarray(tint, np.float32).ravel())
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def shader(name, colour=(0.1, 0.1, 0.1), glow=None, power=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*colour, 1), 0.9
    if glow:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*glow, 1), power
    return mat


def walls_material():
    """Rows of windows, some lit, each building with its own habits."""
    mat = shader("walls")
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]

    def math_(kind, a, b=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = kind
        for socket, value in zip(node.inputs, (a, b)):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    uv, tint = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeVertexColor")
    tint.layer_name = "tint"
    parts, own = nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeSeparateColor")
    links.new(uv.outputs[0], parts.inputs[0]), links.new(tint.outputs[0], own.inputs[0])
    across, up = math_("DIVIDE", parts.outputs[0], 2.2), math_("DIVIDE", parts.outputs[1], 3.5)
    cell = nodes.new("ShaderNodeCombineXYZ")
    links.new(math_("FLOOR", across), cell.inputs[0]), links.new(math_("FLOOR", up), cell.inputs[1]), links.new(math_("MULTIPLY", own.outputs[0], 977.0), cell.inputs[2])
    noise = nodes.new("ShaderNodeTexWhiteNoise")
    noise.noise_dimensions = "3D"
    links.new(cell.outputs[0], noise.inputs[0])
    shade = nodes.new("ShaderNodeSeparateColor")
    links.new(noise.outputs["Color"], shade.inputs[0])
    lit = math_("LESS_THAN", noise.outputs["Value"], math_("ADD", 0.10, math_("MULTIPLY", own.outputs[1], 0.5)))
    fu, fv = math_("FRACT", across), math_("FRACT", up)
    pane = math_("MULTIPLY", math_("MULTIPLY", math_("GREATER_THAN", fu, 0.14), math_("LESS_THAN", fu, 0.86)), math_("MULTIPLY", math_("GREATER_THAN", fv, 0.26), math_("LESS_THAN", fv, 0.82)))
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1, 0.50, 0.19, 1), (0.72, 0.86, 1, 1)
    middle = ramp.color_ramp.elements.new(0.62)
    middle.color = (1, 0.74, 0.42, 1)
    links.new(math_("ADD", math_("MULTIPLY", shade.outputs[0], 0.4), math_("MULTIPLY", own.outputs[2], 0.6)), ramp.inputs[0])
    links.new(ramp.outputs[0], bsdf.inputs["Emission Color"])
    links.new(math_("MULTIPLY", math_("MULTIPLY", lit, pane), math_("ADD", 0.5, math_("MULTIPLY", shade.outputs[1], 2.4))), bsdf.inputs["Emission Strength"])
    skin = nodes.new("ShaderNodeValToRGB")
    skin.color_ramp.elements[0].color, skin.color_ramp.elements[1].color = (0.13, 0.12, 0.12, 1), (0.34, 0.31, 0.28, 1)
    links.new(own.outputs[0], skin.inputs[0]), links.new(skin.outputs[0], bsdf.inputs["Base Color"])
    return mat


def hills():
    """Forested granite where nobody has built, and a warm murk of street light where they have."""
    cuts = np.cumsum(data["counts"])[:-1]
    middles = np.array([ring.mean(0) for ring in np.split(data["rings"], cuts)])
    crowd, _, _ = np.histogram2d(middles[:, 0], middles[:, 1], bins=160, range=[[-8000, 8000], [-8000, 8000]])
    from numpy.fft import fft2, ifft2

    k = np.fft.fftfreq(160)
    soft = np.exp(-((k[:, None] ** 2 + k[None] ** 2) * 2 * (math.pi * 1.6) ** 2))
    crowd = np.real(ifft2(fft2(crowd) * soft))
    near = np.concatenate([[0], np.geomspace(60, 32000, 420)])
    around = 1440
    angle = np.arange(around) / around * math.tau
    e, n = near[:, None] * np.sin(angle)[None], near[:, None] * np.cos(angle)[None]
    z = lifted(e, n)
    vertices = np.stack([e, n, z], -1).reshape(-1, 3)
    faces = [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(len(near) - 1) for j in range(around)]
    i, j = np.clip(((e + 8000) / 100).astype(int), 0, 159), np.clip(((n + 8000) / 100).astype(int), 0, 159)
    built = np.clip(crowd[i, j] / 5.0, 0, 1) * (np.maximum(abs(e), abs(n)) < 7900)
    beyond = np.clip((np.hypot(e, n) - 3200) / 1500, 0, 1) * np.clip((62 - height(e, n)) / 22, 0, 1) * np.clip((21000 - np.hypot(e, n)) / 9000, 0, 1)
    glow = np.maximum(built, 0.55 * beyond)
    tint = np.stack([glow, beyond, np.zeros_like(glow), np.ones_like(glow)], -1)[:-1].reshape(-1, 4)
    mat = shader("land", (0.045, 0.040, 0.022))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    where, colour = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVertexColor")
    colour.layer_name = "tint"
    parts = nodes.new("ShaderNodeSeparateColor")
    links.new(colour.outputs[0], parts.inputs[0])
    leaves = nodes.new("ShaderNodeTexNoise")
    leaves.inputs["Scale"].default_value, leaves.inputs["Detail"].default_value = 0.035, 8
    links.new(where.outputs["Position"], leaves.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    for element, (at, tone) in zip((ramp.color_ramp.elements[0], ramp.color_ramp.elements[1], ramp.color_ramp.elements.new(0.52)), ((0.36, (0.012, 0.017, 0.009, 1)), (0.68, (0.12, 0.060, 0.018, 1)), (0.52, (0.045, 0.038, 0.014, 1)))):
        element.position, element.color = at, tone
    links.new(leaves.outputs[0], ramp.inputs[0]), links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    speck = nodes.new("ShaderNodeTexVoronoi")
    speck.inputs["Scale"].default_value = 0.016
    links.new(where.outputs["Position"], speck.inputs["Vector"])
    lamp = nodes.new("ShaderNodeMath")
    lamp.operation, lamp.inputs[1].default_value = "LESS_THAN", 0.16
    links.new(speck.outputs["Distance"], lamp.inputs[0])
    far_lamps = nodes.new("ShaderNodeMath")
    far_lamps.operation = "MULTIPLY"
    links.new(lamp.outputs[0], far_lamps.inputs[0]), links.new(parts.outputs[1], far_lamps.inputs[1])
    total = nodes.new("ShaderNodeMath")
    total.operation, total.inputs[1].default_value, total.inputs[2].default_value = "MULTIPLY_ADD", 5.0, 0.0
    links.new(far_lamps.outputs[0], total.inputs[0])
    murk = nodes.new("ShaderNodeMath")
    murk.operation, murk.inputs[1].default_value = "MULTIPLY_ADD", 0.022
    links.new(parts.outputs[0], murk.inputs[0]), links.new(total.outputs[0], murk.inputs[2]), links.new(murk.outputs[0], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Color"].default_value = (1, 0.5, 0.22, 1)
    build("land", vertices.tolist(), faces, mat, tint=tint).data.shade_smooth()


def buildings():
    rings = np.split(data["rings"], np.cumsum(data["counts"])[:-1])
    walls, wall_faces, uvs, tints = [], [], [], []
    roofs, roof_faces, tiled, tiled_faces = [], [], [], []
    for ring, tall, base in zip(rings, data["tall"], data["base"]):
        after_ = np.roll(ring, -1, 0)
        if (ring[:, 0] * after_[:, 1] - after_[:, 0] * ring[:, 1]).sum() < 0:
            ring = ring[::-1]
        middle = ring.mean(0)
        if math.hypot(*middle) < NEAR:
            continue
        floor = (base - home) * STEEPER - (middle**2).sum() / 1.48e7
        top, start = tall * TALLER, len(walls)
        big = min(tall / 60, 1)
        own = (rng.random(), min(rng.random() ** 2 * (0.35 + 0.75 * big), 1), rng.random(), 1)
        slide, count = rng.uniform(0, 50), len(ring)
        walls += [(x, y, floor - 12) for x, y in ring] + [(x, y, floor + top) for x, y in ring]
        run = 0.0
        for k in range(count):
            after = (k + 1) % count
            long = math.dist(ring[k], ring[after])
            wall_faces.append((start + k, start + after, start + count + after, start + count + k))
            uvs += [(slide + run, -12), (slide + run + long, -12), (slide + run + long, tall), (slide + run, tall)]
            tints.append(own)
            run += long
        if tall < 12 and math.hypot(*middle) < 2600:
            here = len(tiled)
            tiled += [tuple(middle + (p - middle) * 1.12) + (floor + top - 0.4,) for p in ring] + [tuple(middle + (p - middle) * 0.16) + (floor + top + 2.6,) for p in ring]
            tiled_faces += [(here + k, here + (k + 1) % count, here + count + (k + 1) % count, here + count + k) for k in range(count)] + [tuple(range(here + count, here + 2 * count))]
            continue
        here = len(roofs)
        roofs += [(x, y, floor + top) for x, y in ring]
        roof_faces.append(tuple(range(here, here + count)))
    build("walls", walls, wall_faces, walls_material(), uvs, tints)
    build("roofs", roofs, roof_faces, shader("roofs", (0.10, 0.10, 0.105)))
    build("tiled", tiled, tiled_faces, shader("tiled", (0.045, 0.047, 0.055)))
    lamps = [(ring.mean(0), tall, base) for ring, tall, base in zip(rings, data["tall"], data["base"]) if tall > 70]
    print("@@ high buildings", len(lamps))


def roads():
    vertices, faces = [], []
    for line, wide in zip(np.split(data["roads"], np.cumsum(data["lengths"])[:-1]), data["widths"]):
        dense = [line[0]]
        for a, b in zip(line, line[1:]):
            count = max(1, int(math.dist(a, b) / 40))
            dense += [a + (b - a) * (k + 1) / count for k in range(count)]
        dense = np.array([p for p in dense if math.hypot(*p) > 480])
        if len(dense) < 3:
            continue
        ahead = np.gradient(dense, axis=0)
        ahead /= np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-6)
        side = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * wide * 0.5
        start = len(vertices)
        for left, right in zip(dense + side, dense - side):
            z = float(lifted(*((left + right) / 2))) + 2.5
            vertices += [(*left, z), (*right, z)]
        faces += [(start + 2 * k, start + 2 * k + 1, start + 2 * k + 3, start + 2 * k + 2) for k in range(len(dense) - 1)]
    build("roads", vertices, faces, shader("roads", (0.05, 0.05, 0.05), (1, 0.56, 0.24), 0.42))


def turned(profile, at, mat, segments=24):
    vertices = [(at[0] + r * math.cos(k / segments * math.tau), at[1] + r * math.sin(k / segments * math.tau), at[2] + z) for r, z in profile for k in range(segments)]
    faces = [(i * segments + k, i * segments + (k + 1) % segments, (i + 1) * segments + (k + 1) % segments, (i + 1) * segments + k) for i in range(len(profile) - 1) for k in range(segments)]
    return build("turned", vertices, faces, mat)


def tower():
    """N Seoul Tower on Namsan, floodlit, and the needle of Lotte World Tower far off to the south-east."""
    east, north = metres(*TOWER)
    at = (east, north, float(lifted(east, north)) - 4)
    s = 2.0
    scale = lambda profile, wide=2.5: [(r * wide, z * s) for r, z in profile]
    shaft = shader("shaft", (0.6, 0.6, 0.62), (0.16, 0.42, 1.0), 1.5)
    turned(scale([(16, 0), (15, 8), (5.2, 9), (4.3, 60), (3.9, 112)]), at, shaft)
    pod = shader("pod", (0.5, 0.5, 0.52), (0.45, 0.66, 1.0), 1.3)
    turned(scale([(3.9, 108), (8, 113), (10.5, 116), (10.5, 119), (9, 119.5)]), at, pod)
    turned(scale([(9, 119.5), (10.8, 120), (10.8, 124), (9, 124.2)]), at, shader("deck", (0.4, 0.4, 0.4), (1, 0.75, 0.45), 3.2))
    turned(scale([(9, 124.2), (11, 125), (11, 128.5), (9.4, 129.5), (9.4, 132.5), (7, 135), (3.5, 137), (3.2, 145)]), at, pod)
    red, white = shader("mastred", (0.6, 0.06, 0.03), (1, 0.09, 0.03), 0.8), shader("mastwhite", (0.8, 0.8, 0.8), (0.9, 0.92, 1), 0.7)
    for k in range(7):
        low, high = 145 + 13 * k, 145 + 13 * (k + 1)
        r = 2.4 - 0.29 * k
        turned(scale([(r, low), (r - 0.25, high)], 1.7), at, red if k % 2 == 0 else white, 8)
    east, north = metres(*LOTTE)
    at = (east, north, float(lifted(east, north)))
    turned([(44, 0), (42, 160), (34, 340), (22, 480), (9, 555), (0.5, 570)], at, shader("lotte", (0.3, 0.33, 0.38), (0.75, 0.85, 1), 0.5), 12)


def trees():
    """Round crowns wherever there is no house, thickest close by."""
    taken = set()
    for ring in np.split(data["rings"], np.cumsum(data["counts"])[:-1]):
        low, high = ring.min(0) // 9, ring.max(0) // 9
        if (high - low).max() < 40:
            taken |= {(int(i), int(j)) for i in range(int(low[0]), int(high[0]) + 1) for j in range(int(low[1]), int(high[1]) + 1)}
    ball = bpy.data.meshes.new("crown")
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    from mathutils import noise
    for vertex in bm.verts:
        vertex.co *= 0.82 + 0.34 * noise.noise(vertex.co * 2.3) + 0.16 * noise.noise(vertex.co * 6) + 0.10 * noise.noise(vertex.co * 13)
    bm.to_mesh(ball)
    ball.shade_smooth()
    bm.free()
    kinds = []
    for name, tone in (("green", (0.020, 0.032, 0.014)), ("gold", (0.17, 0.095, 0.014)), ("rust", (0.13, 0.034, 0.012)), ("olive", (0.055, 0.052, 0.016))):
        mesh = ball.copy()
        mesh.materials.append(shader(name, tone))
        kinds.append(mesh)
    count = 0
    while count < 30000:
        far, angle = 70 + 2100 * rng.random() ** 1.5, rng.uniform(0, math.tau)
        e, n = far * math.sin(angle), far * math.cos(angle)
        if (int(e // 9), int(n // 9)) in taken and far > NEAR:
            continue
        r = rng.uniform(2.6, 6.0)
        obj = bpy.data.objects.new("tree", kinds[rng.choice(4, p=(0.4, 0.22, 0.13, 0.25))])
        obj.location, obj.scale, obj.rotation_euler = (e, n, float(lifted(e, n)) + r * 0.7), (r, r, r * rng.uniform(0.85, 1.35)), (0, 0, rng.uniform(0, 6))
        bpy.context.scene.collection.objects.link(obj)
        count += 1


hills(), buildings(), roads(), tower(), trees()

scene = bpy.context.scene
world = bpy.data.worlds.new("dusk")
world.use_nodes = True
picture = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
picture.image = bpy.data.images.load(str(ROOT / "build" / "hanok_sky.hdr"))
turn = world.node_tree.nodes.new("ShaderNodeMapping")
spot = world.node_tree.nodes.new("ShaderNodeTexCoord")
turn.inputs["Rotation"].default_value = (0, 0, math.radians(90))
world.node_tree.links.new(spot.outputs["Generated"], turn.inputs[0]), world.node_tree.links.new(turn.outputs[0], picture.inputs[0])
world.node_tree.links.new(picture.outputs[0], world.node_tree.nodes["Background"].inputs[0])
scene.world = world
moon = bpy.data.lights.new("moon", "SUN")
moon.energy, moon.color, moon.angle = 0.10, (0.75, 0.85, 1), 0.02
lamp = bpy.data.objects.new("moon", moon)
bearing = math.radians(180 - MOON_AT)
lamp.rotation_euler = Vector((math.sin(bearing) * math.cos(math.radians(MOON_UP)), math.cos(bearing) * math.cos(math.radians(MOON_UP)), math.sin(math.radians(MOON_UP)))).to_track_quat("Z", "Y").to_euler()
scene.collection.objects.link(lamp)

camera = bpy.data.cameras.new("eye")
camera.type, camera.clip_end = "PANO", 60000
holder = camera if hasattr(camera, "panorama_type") else camera.cycles
holder.panorama_type = "EQUIRECTANGULAR"
holder.latitude_min, holder.latitude_max = math.radians(LOW), math.radians(HIGH)
holder.longitude_min, holder.longitude_max = -math.pi, math.pi
eye = bpy.data.objects.new("eye", camera)
eye.matrix_world = Matrix.Translation((0, 0, EYE)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
scene.collection.objects.link(eye)
scene.camera = eye
use_gpu()
wide = 4096 if QUICK else WIDE
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, round(wide * (HIGH - LOW) / 360), 100
scene.render.film_transparent = True
scene.cycles.samples = 24 if QUICK else 96
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
layer = scene.view_layers[0]
layer.use_pass_z = True
scene.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
scene.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
scene.render.image_settings.color_depth = "32"
scene.render.filepath = str(ROOT / "build" / "seoul_view.exr")
bpy.ops.render.render(write_still=True)
print("@@ drawn")
