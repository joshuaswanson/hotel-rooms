"""The giant kitchen outside the mousehole. Real metres are blown up so that a mouse is as tall as a person."""

import math
import random

from bake import project_uvs
from kit import *
from kit import _link

SCALE = 22
SHELF_HEIGHT = 1.25
WALL = 8.0
EDGE = 14.4
BACK, FAR, LEFT, RIGHT, CEILING = -1.2, 4.2, 2.6, -2.4, 2.55
WINDOW = (-0.15, 1.35, 1.02, 2.2)
GARDEN_DOOR = (0.25, 1.15, 2.05)
SUN = Vector((-0.975, -0.125, -0.155)).normalized()


def real(x, y, z):
    """Kitchen metres (out from the wall, along it, above the floor) to mouse metres."""
    return Vector((WALL + SCALE * x, SCALE * y, SCALE * (z - SHELF_HEIGHT)))


def slab(low, high, mat, bevel=0.004):
    return span(*real(*low), *real(*high), mat, bevel=bevel * SCALE)


def prop(asset, at, turn=0, size=1.0, **options):
    return scanned(asset, real(*at), (0, 0, turn), SCALE * size, **options)


def curtain(y0, y1, z0, z1, x, mat, folds=9, gather=0.035):
    bm = bmesh.new()
    columns, rows = folds * 12, 16
    grid = []
    for j in range(rows + 1):
        down = j / rows
        line = []
        for i in range(columns + 1):
            t = i / columns
            swing = math.sin(t * folds * math.tau + 0.6 * math.sin(down * 2 + t * 5))
            line.append(bm.verts.new(real(x + gather * (0.5 + 0.6 * down) * swing, y0 + (y1 - y0) * t + 0.008 * math.sin(down * 3 + i), z1 + (z0 - z1) * down)))
        grid.append(line)
    for a, b in zip(grid, grid[1:]):
        for i in range(columns):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    mesh = bpy.data.meshes.new("curtain")
    bm.to_mesh(mesh)
    bm.free()
    return _link("curtain", mesh, Matrix(), mat, 180)


def translucent(mat, amount=0.45):
    """Cloth that glows when the sun is behind it."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    glow, mix = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = amount
    source = shader.inputs["Base Color"]
    if source.links:
        links.new(source.links[0].from_socket, glow.inputs["Color"])
    links.new(shader.outputs[0], mix.inputs[1])
    links.new(glow.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    return mat


def cupboard(y0, y1, z0, z1, depth, paint, knob):
    """Shaker doors along the far wall."""
    x1 = FAR - depth
    slab((x1 + 0.02, y0, z0), (FAR, y1, z1), paint)
    count = max(1, round((y1 - y0) / 0.48))
    width = (y1 - y0) / count
    for k in range(count):
        a, b = y0 + k * width + 0.006, y0 + (k + 1) * width - 0.006
        slab((x1 + 0.008, a, z0 + 0.02), (x1 + 0.02, b, z1 - 0.02), paint, 0.002)
        for low, high in (((a, z0 + 0.02), (a + 0.06, z1 - 0.02)), ((b - 0.06, z0 + 0.02), (b, z1 - 0.02)), ((a + 0.06, z0 + 0.02), (b - 0.06, z0 + 0.08)), ((a + 0.06, z1 - 0.08), (b - 0.06, z1 - 0.02))):
            slab((x1, low[0], low[1]), (x1 + 0.012, high[0], high[1]), paint, 0.002)
        sphere(0.014 * SCALE, real(x1 - 0.016, b - 0.03 if k % 2 == 0 else a + 0.03, (z0 + z1) / 2 + 0.1), knob, segments=20)


def build(proxy=False):
    """Everything beyond the shelf. As a `proxy` it only shapes the light."""
    before = set(bpy.data.objects)
    rng = random.Random(8)
    plaster = material("kitchen_wall", (0.84, 0.77, 0.64), 0.9)
    white = material("kitchen_white", (0.83, 0.81, 0.76), 0.45)
    sage = material("kitchen_sage", (0.30, 0.385, 0.32), 0.42)
    tiles = material("kitchen_floor", scan="terracotta_floor_tiles", tile=2.0 * SCALE, mapping="world")
    oak = material("kitchen_oak", scan="wood_table_001", tile=1.0 * SCALE, mapping="world")
    beam = material("kitchen_beam", scan="dark_wood", tile=0.9 * SCALE, mapping="world")
    brass = material("kitchen_brass", (0.72, 0.5, 0.2), 0.28, 1)
    copper = material("kitchen_copper", (0.8, 0.38, 0.2), 0.25, 1)
    china = material("kitchen_china", (0.82, 0.8, 0.76), 0.12)
    tile = material("kitchen_tile", (0.8, 0.79, 0.73), 0.12)
    grout = material("kitchen_grout", (0.55, 0.52, 0.46), 0.9)
    check = translucent(material("kitchen_check", scan="gingham_check", tile=0.24 * SCALE, mapping="world"))

    slab((BACK, RIGHT, -0.05), (FAR + 0.3, LEFT, 0), tiles, 0)
    slab((BACK, RIGHT, CEILING), (FAR + 0.3, LEFT, CEILING + 0.05), plaster, 0)
    a, b, head = GARDEN_DOOR
    for low, high in (((BACK, 0), (a, CEILING)), ((b, 0), (FAR + 0.3, CEILING)), ((a, head), (b, CEILING))):
        slab((low[0], LEFT, low[1]), (high[0], LEFT + 0.2, high[1]), plaster, 0)
    slab((a, LEFT + 0.02, 0), (b, LEFT + 0.07, 0.95), sage, 0.004)
    for x in (a + 0.02, (a + b) / 2, b - 0.02):
        slab((x - 0.03, LEFT, 0), (x + 0.03, LEFT + 0.03, 0.95), sage, 0.003)
    for low, high in (((a - 0.07, 0), (a, head + 0.07)), ((b, 0), (b + 0.07, head + 0.07)), ((a, head), (b, head + 0.07))):
        slab((low[0], LEFT - 0.02, low[1]), (high[0], LEFT, high[1]), white, 0.004)
    slab((BACK, RIGHT - 0.1, 0), (FAR + 0.3, RIGHT, CEILING), plaster, 0)
    slab((BACK - 0.1, RIGHT - 0.1, -0.05), (BACK, LEFT + 0.2, CEILING + 0.05), plaster, 0)
    y0, y1, z0, z1 = WINDOW
    for low, high in (((RIGHT, 0), (y0, CEILING)), ((y1, 0), (LEFT, CEILING)), ((y0, 0), (y1, z0)), ((y0, z1), (y1, CEILING))):
        slab((FAR, *low), (FAR + 0.24, *high), plaster, 0)
    for k in range(5):
        x = 0.55 + k * 0.85
        slab((x, RIGHT, CEILING - 0.14), (x + 0.12, LEFT, CEILING), beam, 0.01)

    # Sash window, sill and curtains
    for a, b in (((y0, z0), (y0 + 0.05, z1)), ((y1 - 0.05, z0), (y1, z1)), ((y0 + 0.05, z0), (y1 - 0.05, z0 + 0.05)), ((y0 + 0.05, z1 - 0.05), (y1 - 0.05, z1)), ((y0 + 0.05, (z0 + z1) / 2 - 0.025), (y1 - 0.05, (z0 + z1) / 2 + 0.025))):
        slab((FAR + 0.08, *a), (FAR + 0.13, *b), white)
    for k in (1, 2):
        y = y0 + (y1 - y0) * k / 3
        slab((FAR + 0.095, y - 0.011, z0), (FAR + 0.115, y + 0.011, z1), white, 0.002)
    slab((FAR - 0.09, y0 - 0.06, z0 - 0.035), (FAR + 0.1, y1 + 0.06, z0), white, 0.006)
    cylinder(0.011 * SCALE, 2.1 * SCALE, real(FAR - 0.07, (y0 + y1) / 2, z1 + 0.1), brass, rot=(90, 0, 0))
    curtain(y0 - 0.26, y0 + 0.06, z0 - 0.12, z1 + 0.1, FAR - 0.07, check)
    curtain(y1 - 0.06, y1 + 0.26, z0 - 0.12, z1 + 0.1, FAR - 0.07, check)
    prop("potted_plant_02", (FAR - 0.0, y0 + 0.2, z0), 40, 0.34)
    prop("potted_plant_02", (FAR - 0.0, y1 - 0.22, z0), 200, 0.28)
    prop("rubber_duck_toy", (FAR - 0.02, y1 - 0.5, z0), -110, 0.32)

    # Far wall: cupboards, counter, sink, splashback
    cupboard(-0.62, LEFT, 0.08, 0.86, 0.6, sage, brass)
    slab((FAR - 0.56, -0.62, 0), (FAR, LEFT, 0.08), beam, 0)
    slab((FAR - 0.64, -0.62, 0.86), (FAR, LEFT, 0.9), oak, 0.006)
    slab((FAR - 0.012, RIGHT, 0.9), (FAR, LEFT, z0 - 0.04), grout, 0)
    for row in range(1):
        for k in range(int((LEFT - RIGHT) / 0.1)):
            slab((FAR - 0.02, RIGHT + k * 0.1 + 0.002, 0.9), (FAR - 0.01, RIGHT + (k + 1) * 0.1 - 0.002, z0 - 0.04), tile, 0.003)
    slab((FAR - 0.625, 0.3, 0.72), (FAR - 0.1, 0.95, 0.94), china, 0.02)
    pipe([real(FAR - 0.06, 0.62, 0.9), real(FAR - 0.06, 0.62, 1.18), real(FAR - 0.24, 0.62, 1.18), real(FAR - 0.24, 0.62, 1.1)], 0.012 * SCALE, brass, 0.05 * SCALE)
    for y in (0.5, 0.74):
        cylinder(0.016 * SCALE, 0.05 * SCALE, real(FAR - 0.06, y, 0.96), brass)
    prop("jug_01", (FAR - 0.3, 1.2, 0.9), 30, 0.9)
    prop("wooden_cutting_board", (FAR - 0.34, 1.75, 0.9), 80)
    prop("yellow_onion", (FAR - 0.36, 1.68, 0.94), 20)
    prop("food_pomegranate_01", (FAR - 0.3, 2.3, 0.9), 20)
    prop("plastic_thermos", (FAR - 0.2, 0.0, 0.9), 20)
    prop("electric_stove", (FAR - 0.31, -0.93, 0.0), -90, 1.05)
    prop("vintage_electric_kettle", (FAR - 0.36, -0.9, 0.9), 100, 0.8)
    prop("pot_enamel_01", (FAR - 0.2, -1.05, 0.91), 60, 0.85)
    prop("painted_wooden_cabinet_02", (FAR - 0.34, -1.82, 0.0), -90, 0.96)
    for k, z in enumerate((1.36, 1.66, 1.95)):
        for j in range(4):
            y = -2.12 + j * 0.2
            lathe([(0.02, 0), (0.045, 0.004), (0.085, 0.016), (0.09, 0.02), (0.045, 0.012), (0, 0.01)], real(FAR - 0.12, y, z + 0.09), china if (j + k) % 3 else sage, rot=(0, -78, 0), scale=SCALE, segments=36)

    # Copper pans on a rail, left of the window
    rail = 1.95
    cylinder(0.008 * SCALE, 0.8 * SCALE, real(FAR - 0.05, 2.12, rail), brass, rot=(90, 0, 0))
    for k, radius in enumerate((0.12, 0.1, 0.085, 0.07)):
        y = 1.86 + k * 0.19
        lathe([(0, 0), (radius * 0.9, 0), (radius, 0.012), (radius * 1.04, 0.07), (radius * 1.02, 0.07), (radius * 0.96, 0.014), (0, 0.006)], real(FAR - 0.02, y, rail - 0.3), copper, rot=(0, -90, 0), scale=SCALE, segments=48)
        slab((FAR - 0.04, y - 0.01, rail - 0.3 + radius), (FAR - 0.032, y + 0.01, rail + 0.01), brass, 0.002)

    # Table laid for breakfast, chairs, lamp
    prop("dining_table", (1.95, 0.35, 0.0), 90, 0.86)
    for x, y, turn in ((1.2, 0.75, 95), (2.75, 0.1, -80), (2.7, 0.95, -100), (1.95, -0.98, 185)):
        prop("painted_wooden_chair_01", (x, y, 0), turn + 90)
    top = 0.755
    prop("strawberry_chocolate_cake", (1.95, 0.72, top + 0.02), 30)
    lathe([(0, 0), (0.15, 0.0), (0.155, 0.012), (0.15, 0.018), (0, 0.018)], real(1.95, 0.72, top), china, scale=SCALE)
    prop("wooden_bowl_01", (1.9, 0.18, top), 0)
    for k, (x, y) in enumerate(((1.86, 0.13), (1.95, 0.15), (1.9, 0.25))):
        prop("food_apple_01", (x, y, top + 0.03), 70 * k)
    prop("bananas", (1.62, 0.3, top + 0.035), 60, only=["bananas_bunch"])
    prop("ceramic_vase_01", (2.15, -0.35, top), 0, 0.7)
    prop("food_lime_01", (1.72, -0.2, top), 30)
    prop("lemon", (1.66, -0.12, top + 0.035), 80, only=None)
    prop("hanging_industrial_lamp", (1.95, -0.95, CEILING), 0, 0.8)

    # Side walls
    prop("painted_wooden_cabinet", (2.5, LEFT - 0.29, 0), 0)
    prop("vintage_radio_transceiver", (2.4, LEFT - 0.3, 1.18), 0, 0.9)
    prop("painted_wooden_shelves", (1.6, LEFT - 0.01, 1.05), 0, 0.9)
    prop("wall_clock", (1.05, RIGHT + 0.005, 1.8), 180)
    prop("vintage_cabinet_01", (2.6, RIGHT + 0.3, 0), 180)
    prop("wicker_basket_01", (1.6, RIGHT + 0.35, 0), 30)
    prop("painted_wooden_stool", (0.9, 1.75, 0), 20)

    fresh = [o for o in bpy.data.objects if o not in before]
    for index, obj in enumerate(fresh):
        if obj.type == "MESH":
            obj["proxy"] = proxy
            if not obj.get("keep_uv"):
                project_uvs(obj, index)
                obj["keep_uv"] = True
    daylight()
    return fresh


def daylight():
    """Early sun through the far window, with a garden behind it."""
    world = bpy.data.worlds.new("garden")
    bpy.context.scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes.get("Background") or nodes.new("ShaderNodeBackground")
    output = nodes.get("World Output") or nodes.new("ShaderNodeOutputWorld")
    picture_node = nodes.new("ShaderNodeTexEnvironment")
    picture_node.image = bpy.data.images.load(str(ROOT / "assets" / "sky" / "garden.hdr"))
    coordinates, turn = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(200))
    links.new(coordinates.outputs["Generated"], turn.inputs["Vector"])
    links.new(turn.outputs["Vector"], picture_node.inputs["Vector"])
    calm = nodes.new("ShaderNodeVectorMath")
    calm.operation = "MINIMUM"
    calm.inputs[1].default_value = (5, 5, 5)
    gain = nodes.new("ShaderNodeVectorMath")
    gain.operation = "SCALE"
    gain.inputs["Scale"].default_value = 7.0
    links.new(picture_node.outputs["Color"], calm.inputs[0])
    links.new(calm.outputs["Vector"], gain.inputs[0])
    links.new(gain.outputs["Vector"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])
    sun = light("SUN", (0, 0, 0), 13, (1.0, 0.82, 0.60), 0.012, group="sun")
    sun.matrix_world = SUN.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    y0, y1, z0, z1 = WINDOW
    portal = light("AREA", real(FAR + 0.26, (y0 + y1) / 2, (z0 + z1) / 2), 1, (1, 1, 1), (z1 - z0) * SCALE, group="window", rot=(0, 90, 0), size_y=(y1 - y0) * SCALE)
    a, b, head = GARDEN_DOOR
    side = light("AREA", real((a + b) / 2, LEFT + 0.22, 0.95 + (head - 0.95) / 2), 1, (1, 1, 1), (b - a) * SCALE, group="window", rot=(90, 0, 180), size_y=(head - 0.95) * SCALE)
    for opening in (portal, side):
        opening.data.cycles.is_portal = True
