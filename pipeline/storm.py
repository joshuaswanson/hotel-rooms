"""The great trunk and the stormy dusk that light both the treehouse and its canopy."""

from flora import *
from kit import _link

STRIKE = Vector((-0.59, -0.59, -0.66))


def host_face(y, z):
    """Front surface of the host trunk: a broad ellipse with buttress folds and bark swell."""
    ratio = min(1.0, abs(y) / 13)
    curve = -9 + 9 * math.sqrt(1 - ratio * ratio)
    folds = 0.34 * noise.noise(Vector((y * 0.42, z * 0.05, 3))) * min(1, max(0, abs(y) - 0.9) / 2.5)
    swell = 0.09 * noise.noise(Vector((y * 1.7, z * 0.45, 9))) + 0.035 * noise.noise(Vector((y * 5, z * 1.5, 1)))
    flare = 3.2 * math.exp(-(z + 27) / 7)
    clear_of_hotel = 0.55 * min(1, max(0, abs(y) - 3.2) / 2.0)
    return max(curve, -0.02 - 0.4 * max(0, abs(y) - 10)) + clear_of_hotel + folds + swell + flare


def host_bark(mat, ys, zs, step, offset=0.0, opening=None, skip=None):
    """`opening` is a (half width, height) doorway; `skip(y, z)` drops faces hidden by the room."""
    bm = bmesh.new()
    columns, rows = round((ys[1] - ys[0]) / step), round((zs[1] - zs[0]) / step)
    grid = {}

    def corner(i, j):
        if (i, j) not in grid:
            y, z = ys[0] + (ys[1] - ys[0]) * i / columns, zs[0] + (zs[1] - zs[0]) * j / rows
            grid[i, j] = bm.verts.new((host_face(y, z) + offset, y, z))
        return grid[i, j]

    for i in range(columns):
        for j in range(rows):
            y, z = ys[0] + (ys[1] - ys[0]) * (i + 0.5) / columns, zs[0] + (zs[1] - zs[0]) * (j + 0.5) / rows
            if (opening and abs(y) < opening[0] and z < opening[1]) or (skip and skip(y, z)):
                continue
            bm.faces.new((corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)))
    mesh = bpy.data.meshes.new("host")
    bm.to_mesh(mesh)
    bm.free()
    return _link("host", mesh, Matrix(), mat, 180)


def storm_light(strength=1.0):
    """Dusk sky as the world, one distant lightning strike, and dark forest below the horizon."""
    world = bpy.data.worlds.new("storm")
    bpy.context.scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes.get("Background") or nodes.new("ShaderNodeBackground")
    output = nodes.get("World Output") or nodes.new("ShaderNodeOutputWorld")
    sky = nodes.new("ShaderNodeTexEnvironment")
    sky.image = bpy.data.images.load(str(ROOT / "assets" / "sky" / "storm.hdr"))
    tint = nodes.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = (0.66 * strength, 0.86 * strength, 1.16 * strength)
    links.new(sky.outputs["Color"], tint.inputs[0])
    links.new(tint.outputs["Vector"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])
    flash = light("SUN", (0, 0, 0), 4, (1, 1, 1), 0.1, group="storm")
    flash.rotation_euler = STRIKE.to_track_quat("-Z", "Y").to_euler()
    light("AREA", (14, 6, 9), 900, (1, 1, 1), 12, group="storm", rot=(-30, 50, 0))
    behind = span(-1.2, -6, -2, -0.07, 6, 6, material("trunk_proxy", (0.05, 0.035, 0.02), 1), bevel=0)
    behind["proxy"] = True
    forest = material("forest_proxy", (0.035, 0.06, 0.03), 1)
    for radius, z, height in ((34, -14, 26),):
        ring = lathe([(0, z), (radius, z), (radius, z + height)], (8, 0, 0), forest, segments=48)
        ring["proxy"] = True
