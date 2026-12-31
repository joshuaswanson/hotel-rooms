"""Paint the distant rainforest: a scanned-tree valley, path traced from the balcony into depth layers.

Coordinates match the treehouse: +X looks out from the balcony, the floor is at z=0.
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import project_uvs, use_gpu
from flora import *

DRAFT = os.environ.get("DRAFT") == "1"
WIDTH = 1536 if DRAFT else 6144
SAMPLES = 24 if DRAFT else 40
EYE = Vector((7.6, 0, 1.64))
AZIMUTH, LOW, HIGH = 115, -72, 58
LAYERS = [(19, 38), (38, 92), (92, 235), (235, 1050)]
OUT = BUILD / "jungle"

reset()
rng = random.Random(11)
scene = bpy.context.scene


def ground(x, y):
    away = max(0, x - 8)
    valley = -27 - 46 * (1 - math.exp(-((away / 95) ** 2)))
    far = max(0, math.hypot(away, y * 0.7) - 260)
    ridge = 175 * (1 - math.exp(-((far / 330) ** 2))) * (0.72 + 0.75 * noise.noise(Vector((x * 0.0024, y * 0.0031, 2.2))))
    shoulder = 30 * (1 - math.exp(-((y / 120) ** 2))) * math.exp(-away / 190)
    rough = 9 * noise.noise(Vector((x * 0.013, y * 0.013, 0))) + 2 * noise.noise(Vector((x * 0.06, y * 0.06, 5)))
    return valley + ridge + shoulder + rough * min(1, away / 40 + 0.25)


soil = material("soil", scan="junglefloor", tile=4, mapping="world")
bark = material("bark", scan="bark_brown_02", tile=2.2, mapping="world")
planks = material("planks", scan="weathered_planks", tile=2, mapping="world")
thatch = material("thatch", scan="thatch_roof_angled", tile=2.2, mapping="world")
pole = material("pole", (0.2, 0.13, 0.08), 0.8)
lamp = material("lamp", (1, 1, 1), 0.5, glow=(1, 0.5, 0.16), power=60)
window = material("window", (1, 1, 1), 0.5, glow=(1, 0.46, 0.14), power=9)
palm_green = leaf_material("palm", (0.03, 0.062, 0.018), 0.38, 0.25)
banana_green = leaf_material("bananaleaf", (0.035, 0.078, 0.02), 0.34, 0.25, "bananaleaf")

layers = []
for index in range(len(LAYERS)):
    group = bpy.data.collections.new(f"layer{index}")
    scene.collection.children.link(group)
    layers.append(group)
library = bpy.data.collections.new("library")


def texture(objects):
    for index, obj in enumerate(objects):
        if not obj.data.uv_layers:
            project_uvs(obj, index)


def merged(objects, name):
    bpy.context.view_layer.update()
    texture(objects)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objects) > 1:
        bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = name
    for holder in list(result.users_collection):
        holder.objects.unlink(result)
    library.objects.link(result)
    return result


def species(asset, height):
    tree = merged(scanned(asset, (0, 0, 0)), asset)
    corners = [Vector(c) for c in tree.bound_box]
    size = max(c.z for c in corners) - min(c.z for c in corners)
    tree.data.transform(Matrix.Scale(height / size, 4) @ Matrix.Translation((0, 0, -min(c.z for c in corners))))
    return tree.data, height


def palm(height, seed):
    local = random.Random(seed)
    lean = Vector((local.uniform(-1.6, 1.6), local.uniform(-1.6, 1.6), 0))
    top = Vector((0, 0, height)) + lean
    stem = gnarled([(0, 0, -2), Vector((0, 0, height * 0.5)) + lean * 0.25, top], [0.3, 0.19, 0.16], bark, sides=10, bumps=0.05, step=1.0)
    crown = palm_crown(local, 20, 4.6, palm_green)
    for leaf in crown:
        leaf.matrix_world = Matrix.Translation(top) @ leaf.matrix_world
    return merged([stem, *crown], f"palm{seed}").data, height + 2


def banana(seed):
    local = random.Random(seed)
    leaves = []
    for k in range(9):
        leaf = blade_leaf(local, local.uniform(2.6, 3.8), local.uniform(0.6, 0.85), banana_green, droop=local.uniform(0.1, 0.5))
        leaf.matrix_world = Matrix.Translation((0, 0, 1.6)) @ Matrix.Rotation(k * 2.399, 4, "Z") @ Matrix.Rotation(-0.45, 4, "Y")
        leaves.append(leaf)
    return merged([gnarled([(0, 0, -0.5), (0, 0, 1.9)], [0.2, 0.12], palm_green, sides=10, bumps=0.03), *leaves], f"banana{seed}").data, 4


giants = [species("jacaranda_tree", 25), species("tree_small_02", 27), species("island_tree_01", 22), species("island_tree_02", 19)]
giants_weights = [5, 3, 3, 1.5]


def kapok(seed):
    """An emergent giant: a pale fluted column with its crown far above the canopy."""
    local = random.Random(seed)
    lean = Vector((local.uniform(-2, 2), local.uniform(-2, 2), 0))
    column = gnarled([(0, 0, -2), (0, 0, 4), lean * 0.4 + Vector((0, 0, 18)), lean + Vector((0, 0, 33))], [2.6, 1.35, 0.9, 0.6], bark, sides=28, flutes=0.16, step=0.7, seed=seed)
    crowns = []
    for k in range(3):
        t = k * 2.1 + seed
        crown = place(lean + Vector((2.2 * math.cos(t), 2.2 * math.sin(t), 24 + 2.5 * k)), (local.uniform(-14, 14), local.uniform(-14, 14), k * 130), 0.62 + 0.08 * k)
        crowns.append((giants[0][0], crown))
    cords = [
        tube([lean + Vector((r * math.cos(t), r * math.sin(t), 31)), lean + Vector((r * 1.1 * math.cos(t), r * 1.1 * math.sin(t), 20)), lean * 0.7 + Vector((r * math.cos(t + 0.2), r * math.sin(t + 0.2), local.uniform(4, 15)))], local.uniform(0.02, 0.05), bark, resolution=1)
        for r, t in ((local.uniform(1.5, 5), local.uniform(0, 6.28)) for _ in range(12))
    ]
    return [(merged([column, *cords], f"kapok{seed}").data, Matrix()), *crowns], 42


kapoks = [kapok(1), kapok(2)]
palms = [palm(h, k) for k, h in enumerate((17, 21, 25))]
bananas = [banana(k) for k in range(3)]
under = [species("fern_02", 1.6), species("calathea_orbifolia_01", 1.5), species("pachira_aquatica_01", 5)]


def plant(species_mesh, x, y, z, scale, layer, turn=None, tilt=4):
    """`species_mesh` is one mesh, or several with their own offsets so heavy crowns stay shared."""
    frame = place((x, y, z), (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 360) if turn is None else turn), scale)
    for mesh, offset in species_mesh if isinstance(species_mesh, list) else [(species_mesh, Matrix())]:
        obj = bpy.data.objects.new("plant", mesh)
        obj.matrix_world = frame @ offset
        layers[layer].objects.link(obj)


def scatter(layer, spacing, choose, wobble=0.45, near=None):
    near, far = near or LAYERS[layer][0], LAYERS[layer][1]
    count = 0
    reach = int(far / spacing) + 2
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            x = EYE.x + (i + (j % 2) * 0.5 + rng.uniform(-wobble, wobble)) * spacing
            y = (j * 0.87 + rng.uniform(-wobble, wobble)) * spacing
            distance = math.hypot(x - EYE.x, y)
            bearing = math.degrees(math.atan2(y, x - EYE.x))
            if not near <= distance < far or abs(bearing) > AZIMUTH + 6:
                continue
            if choose(x, y, distance, bearing):
                count += 1
    return count


def wood(layer, clearing=0.0):
    """`clearing` keeps crowns ahead of the balcony below eye level so the valley shows."""

    def choose(x, y, distance, bearing):
        base = ground(x, y)
        opening = math.exp(-(((bearing + 4) / 30) ** 4)) * clearing
        if opening < 0.15 and rng.random() < (0.3, 0.2, 0.09, 0.03)[layer]:
            mesh, height = rng.choice(kapoks)
            scale = rng.uniform(0.8, 1.15)
        elif rng.random() < 0.13:
            mesh, height = rng.choice(palms)
            scale = rng.uniform(0.85, 1.25)
        else:
            mesh, height = rng.choices(giants, giants_weights)[0]
            scale = rng.uniform(0.75, 1.35)
        limit = -base - 2.5 - distance * 0.12
        if opening > 0.3 and height * scale > limit:
            if limit < 8:
                return False
            scale = limit / height * rng.uniform(0.82, 1)
        plant(mesh, x, y, base - 0.6, scale, layer)
        return True

    return choose


def undergrowth(layer):
    def choose(x, y, distance, bearing):
        mesh, _ = rng.choice(bananas + under + bananas)
        plant(mesh, x, y, ground(x, y) - 0.1, rng.uniform(0.9, 1.9), layer, tilt=10)
        return True

    return choose


def terrain(layer):
    near, far = LAYERS[layer]
    bm = bmesh.new()
    rows, columns = 40, 150
    grid = [
        [
            bm.verts.new((x, y, ground(x, y)))
            for x, y in (
                (EYE.x + r * math.cos(t), r * math.sin(t))
                for t in (math.radians((c / columns * 2 - 1) * (AZIMUTH + 8)) for c in range(columns + 1))
            )
        ]
        for r in ((near * (far / near) ** (k / rows)) * (1 if k else 0.25 if layer == 0 else 0.9) for k in range(rows + 1))
    ]
    for a, b in zip(grid, grid[1:]):
        for c in range(columns):
            bm.faces.new((a[c], b[c], b[c + 1], a[c + 1]))
    mesh = bpy.data.meshes.new("terrain")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("terrain", mesh)
    mesh.materials.append(soil)
    layers[layer].objects.link(obj)
    project_uvs(obj, 0)


print("@@ planted", scatter(0, 8.5, wood(0, 1)), scatter(1, 9.5, wood(1, 1)), scatter(2, 10.5, wood(2)), scatter(3, 13, wood(3)))
print("@@ undergrowth", scatter(0, 2.6, undergrowth(0), near=7), scatter(1, 4.2, undergrowth(1)))
for index in range(4):
    terrain(index)


def into(layer, objects):
    texture([obj for obj in objects if obj.type == "MESH"])
    for obj in objects:
        for holder in list(obj.users_collection):
            holder.objects.unlink(obj)
        layers[layer].objects.link(obj)


def village(layer, bearing, distance, z, yaw, big=1.0):
    t = math.radians(bearing)
    x, y = EYE.x + distance * math.cos(t), distance * math.sin(t)
    base = ground(x, y)
    out = Vector((math.cos(t), math.sin(t), 0)) * 2.2 * big
    trunk = gnarled([(x + out.x, y + out.y, base - 1), (x + out.x * 1.1, y + out.y * 1.1, z), (x + out.x * 0.9, y + out.y * 1.2, z + 14)], [1.5 * big, 0.95 * big, 0.7 * big], bark, sides=20, flutes=0.15, step=0.8)
    into(layer, [trunk, *hut(rng, (x, y, z), yaw, planks, thatch, pole, lamp, window, 2.0 * big)])
    glow = light("POINT", (x, y, z + 1.5), 900 * big, (1, 0.5, 0.18), 0.4)
    into(layer, [glow])
    mesh, height = giants[0]
    plant(mesh, x + out.x, y + out.y, z + 5, rng.uniform(0.55, 0.7), layer)
    return Vector((x, y, z))


def bridge(layer, a, b, sag):
    points = [a.lerp(b, k / 24) - Vector((0, 0, sag * 4 * (k / 24) * (1 - k / 24))) for k in range(25)]
    across = (b - a).cross(Vector((0, 0, 1))).normalized() * 0.5
    made = [box((0.24, 1.0, 0.04), p, planks, rot=(0, 0, math.degrees(math.atan2((b - a).y, (b - a).x))), bevel=0) for p in points]
    made += [tube([p + across * s + Vector((0, 0, h)) for p in points], 0.025, pole, smooth_path=False, resolution=1) for s in (-1, 1) for h in (0, 1)]
    for k in range(2, 24, 4):
        made.append(sphere(0.08, points[k] + across + Vector((0, 0, 1.1)), lamp, segments=10))
    into(layer, made)


a = village(0, 48, 30, 2.0, 200)
b = village(0, -52, 27, -3.5, 40)
c = village(1, 20, 58, -2.5, 180)
d = village(1, 41, 66, 5.0, 220, 1.2)
e = village(1, -27, 72, -6.0, 120)
f = village(2, 5, 120, -14, 170, 1.3)
bridge(1, c + Vector((1.5, 3, 0)), d + Vector((-2, -3, 0)), 3.0)

# Sky, lightning and the panoramic camera ---------------------------------------------
world = bpy.data.worlds.new("storm")
scene.world = world
nodes, links = world.node_tree.nodes, world.node_tree.links
background = nodes["Background"] if "Background" in nodes else nodes.new("ShaderNodeBackground")
picture_node = nodes.new("ShaderNodeTexEnvironment")
picture_node.image = bpy.data.images.load(str(ROOT / "assets" / "sky" / "storm.hdr"))
tint = nodes.new("ShaderNodeVectorMath")
tint.operation = "MULTIPLY"
tint.inputs[1].default_value = (0.66, 0.86, 1.16)
links.new(picture_node.outputs["Color"], tint.inputs[0])
links.new(tint.outputs["Vector"], background.inputs["Color"])
strike = light("SUN", (0, 0, 0), 6, (1, 1, 1), 0.12)
strike.rotation_euler = Vector((-math.cos(math.radians(38)) * 0.75, -math.sin(math.radians(38)) * 0.75, -0.66)).to_track_quat("-Z", "Y").to_euler()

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
cycles.max_bounces = 6
cycles.transparent_max_bounces = 24
cycles.sample_clamp_indirect = 4
bpy.context.view_layer.update()
OUT.mkdir(parents=True, exist_ok=True)

wanted = [int(k) for k in os.environ.get("LAYERS", "0123")]
lamps = [o for o in bpy.data.objects if o.type == "LIGHT" and o != strike]
for index in wanted:
    for other, group in enumerate(layers):
        holder = bpy.context.view_layer.layer_collection.children[group.name]
        holder.indirect_only = other != index
        holder.exclude = other > index + 1 or (other < index and other < 2 and index > 1)
    for kind in os.environ.get("PASSES", "dusk storm lamp").split():
        if kind == "lamp" and index == 3:
            continue
        started = time.time()
        full = kind == "dusk"
        render.resolution_x = WIDTH if full else WIDTH // 2
        render.resolution_y = round(render.resolution_x * (HIGH - LOW) / (2 * AZIMUTH))
        cycles.samples = SAMPLES
        background.inputs["Strength"].default_value = 1.0 if kind == "dusk" else 0.0
        strike.hide_render = kind != "storm"
        for obj in lamps:
            obj.hide_render = kind != "lamp"
        for mat, power in ((lamp, 60), (window, 9)):
            mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = power if kind == "lamp" else 0
        render.filepath = str(OUT / f"{index}_{kind}.exr")
        bpy.ops.render.render(write_still=True)
        print(f"@@ layer {index} {kind} {time.time() - started:.0f}s", flush=True)
