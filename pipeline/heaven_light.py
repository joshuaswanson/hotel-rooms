"""Eternal morning: the clouds as the browser draws them, wrapped round the marble, and the sun that lights them both."""

import bpy
from heaven_plan import SUN
from kit import BUILD
from mathutils import Vector


def morning() -> None:
    world = bpy.data.worlds.new("sky_window")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    image = nodes.new("ShaderNodeTexEnvironment")
    image.image = bpy.data.images.load(str(BUILD / "heaven_sky.hdr"))
    links.new(image.outputs["Color"], nodes["Background"].inputs["Color"])
    dark = bpy.data.worlds.new("dark")
    dark.use_nodes = True
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 7.5, (1, 0.86, 0.66), 0.012
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = Vector(SUN).to_track_quat("Z", "Y").to_euler()
    lamp["group"] = "window"
    bpy.context.scene.collection.objects.link(lamp)
