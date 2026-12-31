"""Paint the snowbound forest beyond the cabin as three panoramas, near to far, seen from the window seat."""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import project_uvs, use_gpu
from kit import *
from yard import ground, snowfield

EYE = Vector((7.0, 0, 1.64))
AZIMUTH, LOW, HIGH = 70, -16, 38
WIDTH = int(os.environ.get("WIDTH", 5120))
SAMPLES = int(os.environ.get("SAMPLES", 160))
OUT = ROOT / "build" / "winter"
RANGES = ((15.5, 24), (24, 48), (48, 130))

reset()
scene = bpy.context.scene
rng = random.Random(8)
layers = []
for index in range(3):
    group = bpy.data.collections.new(f"layer{index}")
    scene.collection.children.link(group)
    layers.append(group)

snow = material("yard_snow", scan="freshsnow", tile=2.0, bump=0.5)


def into(layer, obj):
    for holder in list(obj.users_collection):
        holder.objects.unlink(obj)
    layers[layer].objects.link(obj)
    return obj


def frost(mat, amount):
    """Snow lies on whatever faces the sky, breaking up at its edges."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"] if "Principled BSDF" in nodes else next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    geometry, split, patch = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 3.2
    patch.inputs["Detail"].default_value = 6
    links.new(geometry.outputs["Position"], patch.inputs["Vector"])
    links.new(geometry.outputs["True Normal"], split.inputs[0])
    size, total, ramp = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMapRange")
    size.operation = "ABSOLUTE"
    links.new(split.outputs["Z"], size.inputs[0])
    total.operation = "ADD"
    links.new(size.outputs[0], total.inputs[0])
    links.new(patch.outputs[0], total.inputs[1])
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 1.24 - amount, 1.42 - amount
    links.new(total.outputs[0], ramp.inputs["Value"])
    white, mix, clear, cut = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader")
    white.inputs["Color"].default_value = (0.82, 0.86, 0.92, 1)
    links.new(ramp.outputs[0], mix.inputs[0])
    links.new(shader.outputs[0], mix.inputs[1])
    links.new(white.outputs[0], mix.inputs[2])
    alpha = shader.inputs["Alpha"]
    if alpha.links:
        links.new(alpha.links[0].from_socket, cut.inputs[0])
        links.new(clear.outputs[0], cut.inputs[1])
        links.new(mix.outputs[0], cut.inputs[2])
        links.new(cut.outputs[0], output.inputs["Surface"])
    else:
        links.new(mix.outputs[0], output.inputs["Surface"])


def specimens(asset):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / asset / f"{asset}.gltf"))
    found = []
    for obj in [o for o in bpy.data.objects if o not in before]:
        if obj.type != "MESH":
            continue
        box_ = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        middle = Vector(((min(p.x for p in box_) + max(p.x for p in box_)) / 2, 0, 0))
        if asset == "fir_tree_01":
            middle.x = {"a": 0.0, "b": 6.2, "c": 12.4}[obj.name.split("_LOD")[0][-1]]
        elif "sapling" in asset:
            middle.x = {"a": 0.0, "b": 5.1, "c": 10.1}[obj.name.split("_LOD")[0][-1]]
        found.append((obj.data, Matrix.Translation(-middle) @ obj.matrix_world))
    for obj in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(obj)
    return found


saplings, firs = specimens("fir_sapling_medium"), specimens("fir_tree_01")[:2]
for mat in {m for data, _ in saplings + firs for m in data.materials}:
    frost(mat, 0.5 if "twig" in mat.name else 0.35)


def plant(kind, u, v, scale, layer):
    data, matrix = kind
    obj = bpy.data.objects.new("fir", data)
    scene.collection.objects.link(obj)
    obj.matrix_world = Matrix.Translation((u, v, ground(u, v) - 0.15 * scale)) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Scale(scale, 4) @ matrix
    into(layer, obj)


for index, (near, far) in enumerate(RANGES):
    field = into(index, snowfield(near, far + 4, -far * 1.6, far * 1.6, (0.25, 0.5, 1.5)[index], snow))
    for vertex in field.data.vertices:
        vertex.co.z -= 0.12 + 0.3 * (vertex.co.x - far) if vertex.co.x > far + 0.01 else 0

CLEARING = 11
for turn, distance, scale, kind in ((-41, 11.5, 0.9, 0), (-29, 14.5, 0.75, 1), (31, 12.0, 1.0, 0), (42, 10.5, 0.7, 2), (21, 16.0, 0.85, 1), (-19, 16.5, 0.6, 2), (55, 12, 1.0, 0), (-56, 11, 1.05, 1)):
    t = math.radians(turn)
    plant(saplings[kind], EYE.x + max(distance * math.cos(t), 9.0), distance * math.sin(t) * 1.15, scale, 0)
for k in range(46):
    t = math.radians(-66 + 132 * (k + rng.uniform(0.1, 0.9)) / 46)
    distance = rng.uniform(20, 42)
    u, v = EYE.x + distance * math.cos(t), distance * math.sin(t)
    if u < 24.5 or -23 < math.degrees(t) < 18:
        continue
    plant(rng.choice(firs + saplings), u, v, rng.uniform(0.65, 1.1), 1)
for k in range(190):
    t = math.radians(-69 + 138 * (k + rng.random()) / 190)
    distance = rng.uniform(50, 125)
    u, v = EYE.x + distance * math.cos(t), distance * math.sin(t)
    if u < 48.5 or (abs(math.degrees(t) - 7) < CLEARING and distance < 78):
        continue
    plant(rng.choice(firs), u, v, rng.uniform(0.75, 1.25), 2)

walls = material("cottagewall", scan="weathered_brown_planks", tile=2.0, mapping="grain")
brick = material("chimneybrick", scan="red_brick_03", tile=1.5)
panes = material("cottagepane", (1, 0.6, 0.3), 0.4, glow=(1.0, 0.47, 0.14), power=9)
frames = material("cottageframe", (0.5, 0.45, 0.38), 0.6)


def cottage(u, v, turn, size, layer):
    """A little house with every window lit and a thick white roof."""
    base = ground(u, v) - 0.2
    parts = []
    W, D, H, R = 3.4 * size, 2.6 * size, 2.7 * size, 5.0 * size
    parts.append(plate([(-D, 0), (D, 0), (D, H), (0, R), (-D, H)], 2 * W, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), walls, bevel=0))
    pitch = math.atan2(R - H, D)
    slope = math.hypot(R - H, D) + 0.5 * size
    for side in (-1, 1):
        roof = box((2 * W + 0.9 * size, slope, 0.34 * size), (0, side * (D / 2 + 0.1 * size), (R + H) / 2 + 0.12 * size), snow, rot=(-side * math.degrees(pitch), 0, 0), bevel=0.14 * size, segments=4)
        parts.append(roof)
    parts.append(box((0.7 * size, 0.7 * size, 2.2 * size), (W * 0.5, D * 0.45, R), brick, bevel=0.02)), parts.append(box((0.8 * size, 0.8 * size, 0.2 * size), (W * 0.5, D * 0.45, R + 1.15 * size), snow, bevel=0.08 * size))
    for x in (-0.6, 0.0, 0.6):
        for side in (-1, 1):
            parts.append(box((0.95 * size, 0.06, 1.05 * size), (x * W, side * (D + 0.02), 1.5 * size), panes, bevel=0)), parts.append(box((1.15 * size, 0.1, 0.12 * size), (x * W, side * (D + 0.05), 0.92 * size), snow, bevel=0.03))
            for bar in ((1.05, 0.08, 1.12), (0.07, 0.1, 1.05)):
                parts.append(box((bar[0] * size, bar[1], bar[2] * size), (x * W, side * (D + (0.0 if bar[0] > 1 else 0.03)), 1.5 * size), frames, bevel=0))
            parts.append(box((0.95 * size, 0.1, 0.07 * size), (x * W, side * (D + 0.03), 1.5 * size), frames, bevel=0))
    for side in (-1, 1):
        for y, z in ((-0.5, 1.5), (0.5, 1.5), (0, 3.4)):
            parts.append(box((0.06, 0.9 * size, 1.0 * size), (side * (W + 0.02), y * D, z * size), panes, bevel=0))
            parts.append(box((0.09, 0.07 * size, 1.0 * size), (side * (W + 0.04), y * D, z * size), frames, bevel=0)), parts.append(box((0.09, 0.9 * size, 0.07 * size), (side * (W + 0.04), y * D, z * size), frames, bevel=0))
    frame = Matrix.Translation((u, v, base)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    bpy.context.view_layer.update()
    for index, part in enumerate(parts):
        if not part.get("keep_uv"):
            project_uvs(part, index)
        part.matrix_world = frame @ part.matrix_world
        into(layer, part)
    for x, y in ((0, -D - 1.6 * size), (-W - 1.6 * size, 0), (0, D + 1.6 * size)):
        into(layer, light("POINT", frame @ Vector((x, y, 1.5 * size)), 380 * size, (1, 0.5, 0.17), 0.5))


cottage(36, -6.5, 100, 0.9, 1), cottage(58, 12, 118, 1.0, 2), cottage(64, 2.5, 80, 1.05, 2), cottage(74, 14.5, 100, 1.0, 2), cottage(71, 7.5, 30, 0.9, 2)
CHURCH = Vector((79, 9.5, 0))
CHURCH.z = ground(CHURCH.x, CHURCH.y)
tower = [box((4, 4, 13), CHURCH + Vector((0, 0, 6.5)), walls, bevel=0), lathe([(3.3, 0), (0.05, 9.5), (0, 9.5)], CHURCH + Vector((0, 0, 13)), snow, segments=4, rot=(0, 0, 45), smooth=None)]
tower += [box((0.1, 1.0, 2.0), CHURCH + Vector((-2.03, 0, z)), panes, bevel=0) for z in (4.5, 9.8)]
for index, part in enumerate(tower):
    project_uvs(part, index)
    into(2, part)

world = bpy.data.worlds.new("night")
scene.world = world
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs["Color"].default_value = (0.36, 0.5, 0.86, 1)
moon = light("SUN", (0, 0, 0), 1.1, (0.62, 0.76, 1.0), 0.3)
moon.rotation_euler = Vector((0.5, 0.55, -0.62)).to_track_quat("-Z", "Y").to_euler()

use_gpu()
camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(camera)
camera.location = EYE
camera.rotation_euler = (math.radians(90), 0, math.radians(-90))
lens = camera.data
lens.type = "PANO"
settings = lens if hasattr(lens, "panorama_type") else lens.cycles
settings.panorama_type = "EQUIRECTANGULAR"
settings.longitude_min, settings.longitude_max = math.radians(-AZIMUTH), math.radians(AZIMUTH)
settings.latitude_min, settings.latitude_max = math.radians(LOW), math.radians(HIGH)
lens.clip_end = 5000
scene.camera = camera
render = scene.render
render.film_transparent = True
render.image_settings.media_type = "MULTI_LAYER_IMAGE"
render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
render.image_settings.color_depth = "16"
bpy.context.view_layer.use_pass_z = True
cycles = scene.cycles
cycles.use_denoising = True
cycles.use_adaptive_sampling = True
cycles.adaptive_threshold = 0.04
cycles.samples = SAMPLES
cycles.max_bounces = 5
cycles.transparent_max_bounces = 24
cycles.sample_clamp_indirect = 4
OUT.mkdir(parents=True, exist_ok=True)
lamps = [o for o in bpy.data.objects if o.type == "LIGHT" and o != moon]
for index in range(3):
    for other, group in enumerate(layers):
        holder = bpy.context.view_layer.layer_collection.children[group.name]
        holder.indirect_only = other != index
        holder.exclude = abs(other - index) > 1
    for kind in ("night", "lamp"):
        if kind == "lamp" and index == 0:
            continue
        started = time.time()
        render.resolution_x = WIDTH if kind == "night" else WIDTH // 2
        render.resolution_y = round(render.resolution_x * (HIGH - LOW) / (2 * AZIMUTH))
        background.inputs["Strength"].default_value = 0.55 if kind == "night" else 0.0
        moon.hide_render = kind != "night"
        for obj in lamps:
            obj.hide_render = kind != "lamp"
        panes.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 9 if kind == "lamp" else 0
        render.filepath = str(OUT / f"{index}_{kind}.exr")
        bpy.ops.render.render(write_still=True)
        print(f"@@ winter {index} {kind} {time.time() - started:.0f}s", flush=True)
