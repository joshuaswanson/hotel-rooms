"""Turn a built room into a GLB plus path-traced lightmaps."""

import math
import os
import re
import time

import bpy
import numpy as np
from kit import BUILD, SEWN, WORLD, colliders, save_colliders
from mathutils import Matrix, Vector
from texels import fill

DRAFT = os.environ.get("DRAFT") == "1"
PREVIEW_ONLY = os.environ.get("PREVIEW") == "1"
UV_TILE, UV_LIGHT = "UVMap", "Lightmap"


def use_gpu() -> None:
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "METAL"
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.view_settings.view_transform = "AgX"


def meshes():
    """Everything to export. A `proxy` only blocks or bounces light."""
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.get("proxy")]


def select(objects) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def smooth_bevels() -> None:
    """Face-weighted normals keep bevelled panels flat. Scans already carry authored normals."""
    for obj in meshes():
        if not obj.get("scan"):
            obj.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = True


def freeze_modifiers() -> None:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in meshes():
        if obj.modifiers:
            obj.data = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
            obj.modifiers.clear()
        elif obj.data.users > 1:
            obj.data = obj.data.copy()


def project_uvs(obj, seed: int) -> None:
    mesh = obj.data
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name=UV_TILE)
    mat = mesh.materials[0]
    tile, mapping = mat.get("tile", [1, 1]), mat.get("mapping", "local")

    positions = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", positions)
    positions = positions.reshape(-1, 3)
    normals = np.empty(len(mesh.polygons) * 3)
    mesh.polygons.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)
    matrix = np.array(obj.matrix_world)
    if mapping == "world":
        positions = positions @ matrix[:3, :3].T + matrix[:3, 3]
        normals = normals @ np.linalg.inv(matrix[:3, :3])
    else:
        positions = positions * np.array(obj.matrix_world.to_scale())

    totals = np.empty(len(mesh.polygons), dtype=np.int64)
    mesh.polygons.foreach_get("loop_total", totals)
    vertex_of_loop = np.empty(len(mesh.loops), dtype=np.int64)
    mesh.loops.foreach_get("vertex_index", vertex_of_loop)
    axis = np.repeat(np.argmax(np.abs(normals), axis=1), totals)
    points = positions[vertex_of_loop]

    longest = int(np.argmax(np.ptp(positions, axis=0)))
    uv = np.empty((len(points), 2))
    for dominant, (u_axis, v_axis) in enumerate(((1, 2), (0, 2), (0, 1))):
        if mapping == "grain" and u_axis == longest:
            u_axis, v_axis = v_axis, u_axis
        chosen = axis == dominant
        uv[chosen, 0] = points[chosen, u_axis] / tile[0]
        uv[chosen, 1] = points[chosen, v_axis] / tile[1]
    if mapping == "grain":
        uv += np.random.default_rng(seed).random(2)
    layer.data.foreach_set("uv", uv.astype(np.float32).ravel())


def normalise_layers(obj) -> None:
    layers = obj.data.uv_layers
    if layers:
        layers[0].name = UV_TILE
    while len(layers) > 1:
        layers.remove(layers[-1])
    while obj.data.color_attributes:
        obj.data.color_attributes.remove(obj.data.color_attributes[0])


def join(objects, name):
    if not objects:
        return None
    select(objects)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objects) > 1:
        bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = result.data.name = name
    return result


def is_unlit(obj) -> bool:
    return obj.get("probe") or any(m and m.get("unlit") for m in obj.data.materials)


def part_glass(leaf):
    """Panes take no baked light, so they hang from the door that holds them as a piece of their own."""
    clear = [k for k, m in enumerate(leaf.data.materials) if m and m.get("unlit")]
    if leaf.get("probe") or not clear or len(clear) == len(leaf.data.materials):
        return []
    before = set(bpy.data.objects)
    select([leaf])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    for k in clear:
        leaf.active_material_index = k
        bpy.ops.object.material_slot_select()
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    panes = [o for o in bpy.data.objects if o not in before]
    for obj in (leaf, *panes):
        select([obj])
        bpy.ops.object.material_slot_remove_unused()
    for pane in panes:
        pane.name = f"{leaf.name}_glass"
        pane.parent, pane.matrix_parent_inverse = leaf, leaf.matrix_world.inverted()
    return panes


def faces_of(mesh, pattern: str) -> np.ndarray:
    """Which faces wear a material whose name matches."""
    wanted = np.array([bool(m and re.match(pattern, m.name)) for m in mesh.materials])
    slots = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", slots)
    return wanted[slots]


def share_texels(objects, detail) -> None:
    """Scale the islands of some materials, so light map pixels go where they are seen up close."""
    for obj in objects:
        mesh = obj.data
        totals = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_total", totals)
        scale = np.ones(len(mesh.polygons))
        for pattern, factor in detail:
            scale[faces_of(mesh, pattern)] = factor
        layer = mesh.uv_layers[UV_LIGHT].data
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        layer.foreach_get("uv", uv)
        layer.foreach_set("uv", (uv.reshape(-1, 2) * np.repeat(scale, totals)[:, None]).astype(np.float32).ravel())


def unfold_sewn(objects) -> None:
    """Unwrap cushions along their own seams; angle-based islands shred their rounded rims."""
    bpy.ops.object.mode_set(mode="OBJECT")
    found = False
    for obj in objects:
        mesh = obj.data
        chosen = np.zeros(len(mesh.polygons), np.int32)
        if SEWN in mesh.attributes:
            mesh.attributes[SEWN].data.foreach_get("value", chosen)
        totals = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_total", totals)
        of_face = np.repeat(chosen > 0, totals)
        for elements, key in ((mesh.vertices, "vertex_index"), (mesh.edges, "edge_index")):
            index = np.empty(len(mesh.loops), np.int32)
            mesh.loops.foreach_get(key, index)
            flags = np.zeros(len(elements), bool)
            flags[index[of_face]] = True
            elements.foreach_set("select", flags)
        mesh.polygons.foreach_set("select", chosen > 0)
        found |= bool(chosen.any())
    bpy.ops.object.mode_set(mode="EDIT")
    if found:
        bpy.ops.uv.unwrap(method="ANGLE_BASED", correct_aspect=False, margin=0)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")


def islands_of(mesh, uv: np.ndarray) -> np.ndarray:
    """The island each polygon belongs to, polygons being joined where they share a vertex and its place on the light map."""
    vertex, totals = np.empty(len(mesh.loops), np.int32), np.empty(len(mesh.polygons), np.int32)
    mesh.loops.foreach_get("vertex_index", vertex)
    mesh.polygons.foreach_get("loop_total", totals)
    corners = np.unique(np.column_stack([vertex, np.round(uv * 2**22)]).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    polygon, label = np.repeat(np.arange(len(totals)), totals), np.arange(len(totals))
    while True:
        lowest = np.full(corners.max() + 1, len(totals))
        np.minimum.at(lowest, corners, label[polygon])
        joined = label.copy()
        np.minimum.at(joined, polygon, lowest[corners])
        joined = joined[joined]
        if (joined == label).all():
            return label
        label = joined


def colliding(triangles: np.ndarray, island: np.ndarray, size: int) -> set:
    """Islands that lie on another, given in light map pixels. Blender's packer lets a few of the thinnest through."""
    owner, found = np.full((size, size), -1, np.int32), set()
    low, high = np.floor(triangles.min(1) - 0.5).astype(int).clip(0, size), np.ceil(triangles.max(1) + 0.5).astype(int).clip(0, size)
    for (a, b, c), (x0, y0), (x1, y1), own in zip(triangles, low, high, island):
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-6 or x0 >= x1 or y0 >= y1:
            continue
        x, y = np.arange(x0, x1) + 0.5, (np.arange(y0, y1) + 0.5)[:, None]
        inside = np.ones((y1 - y0, x1 - x0), bool)
        for p, q in ((a, b), (b, c), (c, a)):
            along = q - p
            inside &= ((along[0] * (y - p[1]) - along[1] * (x - p[0])) * np.sign(area)) > -0.4 * np.hypot(*along)
        window = owner[y0:y1, x0:x1]
        others = window[inside]
        if ((others >= 0) & (others != own)).any():
            found.add(own)
        window[inside] = own
    return found


def part_islands(objects, size: int) -> None:
    """Moves islands that landed on others into a margin made for them along the top of the light map."""
    corners, labels, triangles, owners, start = [], [], [], [], 0
    for obj in objects:
        mesh = obj.data
        uv, totals = np.empty(len(mesh.loops) * 2, np.float32), np.empty(len(mesh.polygons), np.int32)
        mesh.uv_layers[UV_LIGHT].data.foreach_get("uv", uv)
        mesh.polygons.foreach_get("loop_total", totals)
        uv = uv.reshape(-1, 2).astype(np.float64)
        label = islands_of(mesh, uv) + start
        mesh.calc_loop_triangles()
        loops, polygon = np.empty(len(mesh.loop_triangles) * 3, np.int32), np.empty(len(mesh.loop_triangles), np.int32)
        mesh.loop_triangles.foreach_get("loops", loops)
        mesh.loop_triangles.foreach_get("polygon_index", polygon)
        corners.append(uv * size), labels.append(np.repeat(label, totals)), triangles.append(uv[loops].reshape(-1, 3, 2) * size), owners.append(label[polygon])
        start += len(totals)
    movers = colliding(np.concatenate(triangles), np.concatenate(owners), size)
    if not movers:
        return
    place, label = np.concatenate(corners), np.concatenate(labels)
    moving = np.isin(label, list(movers))
    order = np.flatnonzero(moving)
    order = order[np.argsort(label[order], kind="stable")]
    pieces = np.split(order, np.flatnonzero(np.diff(label[order])) + 1)
    flat = []
    for piece in pieces:
        spot = place[piece] - place[piece].min(0)
        flat.append(spot[:, ::-1] if spot[:, 1].max() > spot[:, 0].max() else spot)
    ranked = sorted(range(len(pieces)), key=lambda k: -flat[k][:, 1].max())
    for scale in np.arange(0.98, 0.5, -0.02):
        x, y, shelf, spots = 2.0, size * scale + 3, 0.0, {}
        for k in ranked:
            wide, tall = flat[k].max(0) * scale
            if x + wide > size - 2:
                x, y, shelf = 2.0, y + shelf + 3, 0.0
            spots[k], x, shelf = (x, y), x + wide + 3, max(shelf, tall)
        if y + shelf < size - 2:
            break
    else:
        raise RuntimeError("the light map has no room for its colliding islands")
    place *= scale
    for k, spot in spots.items():
        place[pieces[k]] = flat[k] * scale + spot
    print(f"@@ parted {len(pieces)} colliding islands, light map at {scale:.2f}")
    start = 0
    for obj, own in zip(objects, corners):
        obj.data.uv_layers[UV_LIGHT].data.foreach_set("uv", (place[start : start + len(own)] / size).astype(np.float32).ravel())
        start += len(own)


def cut_to_length(objects) -> None:
    """One strip as long as a building would set the scale for everything packed beside it."""
    for obj in objects:
        lengths = obj.data.attributes.get("length")
        if not lengths:
            continue
        piece = np.zeros(len(obj.data.polygons), np.int32)
        lengths.data.foreach_get("value", piece)
        sizes = np.zeros(len(piece), np.int32)
        obj.data.polygons.foreach_get("loop_total", sizes)
        layer = obj.data.uv_layers[UV_LIGHT].data
        spots = np.zeros(2 * len(layer), np.float32)
        layer.foreach_get("uv", spots)
        spots[::2] += 4.0 * np.repeat(piece, sizes)
        layer.foreach_set("uv", spots)
        obj.data.attributes.remove(lengths)


def lightmap_uvs(objects, resolution: int, detail=()) -> None:
    for obj in objects:
        obj.data.uv_layers.new(name=UV_LIGHT)
        obj.data.uv_layers.active = obj.data.uv_layers[UV_LIGHT]
    select(objects)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    if detail:
        close_up = "|".join(pattern for pattern, factor in detail if factor > 1)
        bpy.ops.object.mode_set(mode="OBJECT")
        for obj in objects:
            obj.data.polygons.foreach_set("select", faces_of(obj.data, close_up))
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(80), island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
    unfold_sewn(objects)
    bpy.ops.uv.average_islands_scale()
    if detail:
        bpy.ops.object.mode_set(mode="OBJECT")
        share_texels(objects, detail)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.select_all(action="SELECT")
    if any("length" in obj.data.attributes for obj in objects):
        bpy.ops.object.mode_set(mode="OBJECT")
        cut_to_length(objects)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", margin_method="FRACTION", margin=1.6 / resolution, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    part_islands(objects, resolution)
    for obj in objects:
        obj.data.uv_layers[UV_TILE].active_render = True


def export(name: str, objects) -> None:
    WORLD.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    select(objects)
    bpy.ops.export_scene.gltf(
        filepath=str(BUILD / f"{name}.glb"),
        use_selection=True,
        export_format="GLB",
        export_image_format="AUTO",
        export_jpeg_quality=88,
        export_animations=False,
        export_yup=True,
        export_tangents=False,
    )


def prepare_receivers(objects, image) -> None:
    """Bake every surface as a diffuse receiver so metals get occlusion data too."""
    for mat in {m for o in objects for m in o.data.materials if m}:
        nodes = mat.node_tree.nodes
        for node in nodes:
            if node.type == "BSDF_PRINCIPLED":
                for link in list(node.inputs["Metallic"].links):
                    mat.node_tree.links.remove(link)
                node.inputs["Metallic"].default_value = 0
                node.inputs["Coat Weight"].default_value = 0
                for link in list(node.inputs["Normal"].links):
                    mat.node_tree.links.remove(link)
        target = nodes.new("ShaderNodeTexImage")
        target.image = image
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = UV_LIGHT
        mat.node_tree.links.new(uv.outputs["UV"], target.inputs["Vector"])
        nodes.active = target


def set_group(group: str) -> None:
    """Lights belong to the group they were made with; a world, if any, is the "window" light."""
    if skies := [w for w in bpy.data.worlds if w.name.startswith("sky_")]:
        bpy.context.scene.world = next((w for w in skies if w.name == f"sky_{group}"), bpy.data.worlds["dark"])
    elif bpy.context.scene.world:
        bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0 if group == "window" else 0.0
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.hide_render = obj.get("group") != group
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                socket = node.inputs["Emission Strength"]
                if "power" not in mat:
                    mat["power"] = socket.default_value
                socket.default_value = mat["power"] if group == mat.get("group", "lamps") else 0


def dilate(pixels: np.ndarray, steps: int) -> np.ndarray:
    colour, mask = pixels[..., :3].copy(), pixels[..., 3] > 0.5
    for _ in range(steps):
        total, weight = np.zeros_like(colour), np.zeros(mask.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            neighbour = np.roll(mask, (dy, dx), (0, 1))
            total += np.roll(colour, (dy, dx), (0, 1)) * neighbour[..., None]
            weight += neighbour
        edge = ~mask & (weight > 0)
        colour[edge] = total[edge] / weight[edge][:, None]
        mask = mask | edge
    return np.concatenate([fill(colour, mask), np.ones((*mask.shape, 1), colour.dtype)], -1)


def bake_guides(objects, resolution: int) -> dict:
    """Position and normal per texel, so the denoiser can tell neighbouring islands apart."""
    scene = bpy.context.scene
    scene.cycles.samples = 1
    guides = {}
    for kind, socket in (("POSITION", "Albedo"), ("NORMAL", "Normal")):
        image = bpy.data.images.new(f"guide_{kind}", resolution, resolution, alpha=True, float_buffer=True)
        image.colorspace_settings.name = "Non-Color"
        for mat in {m for o in objects for m in o.data.materials if m}:
            mat.node_tree.nodes.active.image = image
        select(objects)
        options = {"normal_space": "OBJECT"} if kind == "NORMAL" else {}
        bpy.ops.object.bake(type=kind, uv_layer=UV_LIGHT, margin=0, use_clear=True, **options)
        pixels = np.empty(resolution * resolution * 4, np.float32)
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape(resolution, resolution, 4)
        covered = pixels[..., 3] > 0.5
        if kind == "POSITION":
            low, high = pixels[covered, :3].min(0), pixels[covered, :3].max(0)
            pixels[..., :3] = (pixels[..., :3] - low) / (high - low)
        else:
            pixels[..., :3] = pixels[..., :3] * 2 - 1
        image.pixels.foreach_set(dilate(pixels, 6).astype(np.float32).ravel())
        image.update()
        guides[socket] = image
    return guides


def denoise_and_save(image, guides, path) -> None:
    scene = bpy.context.scene
    tree = bpy.data.node_groups.new("denoise", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    source, denoiser, output = (tree.nodes.new(f"{kind}") for kind in ("CompositorNodeImage", "CompositorNodeDenoise", "NodeGroupOutput"))
    source.image = image
    tree.links.new(source.outputs["Image"], denoiser.inputs["Image"])
    for socket, guide in guides.items():
        node = tree.nodes.new("CompositorNodeImage")
        node.image = guide
        tree.links.new(node.outputs["Image"], denoiser.inputs[socket])
    tree.links.new(denoiser.outputs["Image"], output.inputs[0])
    scene.compositing_node_group = tree
    if not scene.camera:
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
    render = scene.render
    render.resolution_x, render.resolution_y = image.size
    render.resolution_percentage = 100
    render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "OPEN_EXR"
    render.image_settings.color_mode = "RGB"
    render.image_settings.color_depth = "16"
    render.image_settings.exr_codec = "DWAA"
    render.filepath = str(path)
    samples, scene.cycles.samples = scene.cycles.samples, 1
    hidden = [o for o in bpy.data.objects if not o.hide_render and o.type != "CAMERA"]
    for obj in hidden:
        obj.hide_render = True
    bpy.ops.render.render(write_still=True)
    for obj in hidden:
        obj.hide_render = False
    scene.cycles.samples = samples
    scene.compositing_node_group = None


def bake(name: str, objects, resolution: int, samples: int, groups, absent=("", ())) -> None:
    scene = bpy.context.scene
    image = bpy.data.images.new("bake", resolution, resolution, alpha=True, float_buffer=True)
    prepare_receivers(objects, image)
    guides = bake_guides(objects, resolution)
    for mat in {m for o in objects for m in o.data.materials if m}:
        mat.node_tree.nodes.active.image = image
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 10
    scene.cycles.sample_clamp_indirect = 1.5
    scene.render.bake.margin = 0
    scene.render.bake.use_clear = True
    for entry in groups:
        started = time.time()
        group, sources = entry if isinstance(entry, tuple) else (entry, [(entry, {"DIRECT", "INDIRECT"})])
        pixels = np.zeros((resolution, resolution, 4), np.float32)
        gone = [o for o in absent[1] if not o.hide_render] if group == absent[0] else []
        for obj in gone:
            obj.hide_render = True
        for source, passes, *share in sources:
            set_group(source)
            image.generated_color = (0, 0, 0, 0)
            present = [o for o in objects if o not in gone]
            shy = [o for o in present if o.get("shy")]
            for obj in shy:
                obj.hide_render = True
            select([o for o in present if o not in shy])
            bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, uv_layer=UV_LIGHT, margin=0, use_clear=True)
            for obj in shy:
                obj.hide_render = False
            if shy:
                select(shy)
                bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, uv_layer=UV_LIGHT, margin=0, use_clear=False)
            layer = np.empty(resolution * resolution * 4, np.float32)
            image.pixels.foreach_get(layer)
            layer = layer.reshape(resolution, resolution, 4)
            pixels[..., :3] += layer[..., :3] * (share[0] if share else 1)
            pixels[..., 3] = layer[..., 3]
        for obj in gone:
            obj.hide_render = False
        print(f"@@ {name}/{group}: coverage {(pixels[..., 3] > 0.5).mean():.2f}, mean {pixels[..., :3].mean():.3f}, {time.time() - started:.0f}s")
        padded = dilate(pixels, 6)
        image.pixels.foreach_set(padded.astype(np.float32).ravel())
        image.update()
        denoise_and_save(image, guides, WORLD / f"{name}.{group}.exr")


def preview(name: str, views, samples: int = 48) -> None:
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    for obj in bpy.data.objects:
        if obj.get("group") == "storm":
            obj.hide_render = True
    scene.render.resolution_x, scene.render.resolution_y = 1120, 630
    scene.render.image_settings.file_format = "JPEG"
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    camera.data.lens = float(os.environ.get("LENS", 18))
    scene.camera = camera
    chosen = os.environ.get("VIEW")
    for index, (eye, target) in enumerate(views):
        if chosen and str(index) not in chosen.split(","):
            continue
        camera.location = eye
        camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"/tmp/ph/{name}_{index}.jpg"
        bpy.ops.render.render(write_still=True)


def finish(name: str, dynamic=(), root: Matrix | None = None, resolution: int = 3072, samples: int = 128, groups=("lamps",), views=(), ground=None, detail=(), flat=("sand", 1024), absent=("", "-")) -> None:
    """`dynamic` objects keep their own nodes and origins; everything else merges by material.

    `groups` are light layers: a name, or a name with the (source, passes) that add up to it, each with its share if that is not all of it.
    `detail` pairs a material pattern with how much finer or coarser its light map should be.
    `ground` is lit from the same scene into its own flat map, `flat` by name and size, and is not exported.
    A `shy` object is lit where it stands but casts nothing on the rest, as it may well be somewhere else.
    `absent` is a light layer and the start of the names of everything that is not there to be seen in it.
    """
    use_gpu()
    smooth_bevels()
    bpy.context.view_layer.update()
    freeze_modifiers()
    bpy.context.view_layer.update()
    if PREVIEW_ONLY:
        for index, obj in enumerate(meshes()):
            if not obj.get("keep_uv"):
                project_uvs(obj, index)
            obj.hide_render = obj.data.materials[0].name.startswith("glass")
        preview(name, views)
        return
    dynamic = [piece for leaf in list(dynamic) for piece in (leaf, *part_glass(leaf))]
    bpy.context.view_layer.update()
    for index, obj in enumerate(meshes()):
        if obj.get("keep_uv"):
            normalise_layers(obj)
        else:
            project_uvs(obj, index)
    if root:
        for obj in [o for o in bpy.data.objects if o.parent is None]:
            obj.matrix_world = root @ obj.matrix_world
        for index, (x0, y0, x1, y1, *level) in enumerate(colliders):
            a, b = root @ Vector((x0, y0, 0)), root @ Vector((x1, y1, 0))
            colliders[index] = [min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y), *level]
    save_colliders(name)

    static = [o for o in meshes() if o not in dynamic]
    probed = [o for o in static if is_unlit(o)]
    lit = join([o for o in static if o not in probed], f"{name}_lit")
    unlit = join(probed, f"{name}_probe")
    receivers = [lit, *[o for o in dynamic if not is_unlit(o)]]
    resolution, samples = (2048, 48) if DRAFT else (resolution, samples)
    started = time.time()
    lightmap_uvs(receivers, resolution, detail)
    print(f"@@ {name}: {sum(len(o.data.polygons) for o in meshes())} faces, unwrap {time.time() - started:.0f}s")
    export(name, [o for o in (lit, unlit, *dynamic) if o])
    if unlit:
        for slot in unlit.data.materials:
            if slot.name.startswith("glass"):
                select([unlit])
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_all(action="DESELECT")
                unlit.active_material_index = unlit.data.materials.find(slot.name)
                bpy.ops.object.material_slot_select()
                bpy.ops.mesh.delete(type="FACE")
                bpy.ops.object.mode_set(mode="OBJECT")
    bake(name, receivers, resolution, samples, groups, (absent[0], [o for o in meshes() if o.name.startswith(absent[1])]))
    if ground and not os.environ.get("KEEP_FLAT"):
        bake(flat[0], [ground], flat[1], samples, groups)
