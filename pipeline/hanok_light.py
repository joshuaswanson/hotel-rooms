"""The last of the evening, and a full moon that agrees with the one in the sky."""

import bpy
from hanok_plan import MOON
from kit import BUILD
from mathutils import Vector


def evening(strength=1.0) -> None:
    world = bpy.data.worlds.new("sky_window")
    nodes, links = world.node_tree.nodes, world.node_tree.links
    image = nodes.new("ShaderNodeTexEnvironment")
    image.image = bpy.data.images.load(str(BUILD / "hanok_sky.hdr"))
    links.new(image.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = strength
    dark = bpy.data.worlds.new("dark")
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    moon = bpy.data.lights.new("moon", "SUN")
    moon.energy, moon.color, moon.angle = 0.42, (0.72, 0.83, 1), 0.012
    lamp = bpy.data.objects.new("moon", moon)
    lamp.rotation_euler = Vector(MOON).to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.cycles.transparent_max_bounces = 64
    lamp["group"] = "window"
    bpy.context.scene.collection.objects.link(lamp)
