"""An afternoon in June over the valley: the packed sky, and a sun that agrees with it."""

import bpy
from chalet_plan import SUN
from kit import BUILD
from mathutils import Vector


def afternoon() -> None:
    world = bpy.data.worlds.new("sky_window")
    nodes, links = world.node_tree.nodes, world.node_tree.links
    image = nodes.new("ShaderNodeTexEnvironment")
    image.image = bpy.data.images.load(str(BUILD / "chalet_sky.hdr"))
    links.new(image.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 1.0
    dark = bpy.data.worlds.new("dark")
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 8.5, (1, 0.90, 0.74), 0.010
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = Vector(SUN).to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.cycles.transparent_max_bounces = 64
    lamp["group"] = "window"
    bpy.context.scene.collection.objects.link(lamp)
