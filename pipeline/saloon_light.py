"""Late afternoon over the town: the packed sky, and a sun that agrees with it."""

import bpy
from kit import BUILD
from mathutils import Vector
from saloon_plan import SUN


def late_afternoon() -> None:
    world = bpy.data.worlds.new("sky_window")
    nodes, links = world.node_tree.nodes, world.node_tree.links
    image = nodes.new("ShaderNodeTexEnvironment")
    image.image = bpy.data.images.load(str(BUILD / "saloon_sky.hdr"))
    links.new(image.outputs["Color"], nodes["Background"].inputs["Color"])
    dark = bpy.data.worlds.new("dark")
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 8.5, (1, 0.72, 0.42), 0.012
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = Vector(SUN).to_track_quat("Z", "Y").to_euler()
    lamp["group"] = "window"
    bpy.context.scene.collection.objects.link(lamp)
