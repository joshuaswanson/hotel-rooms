"""Pale daylight from every side, and a sun behind the hotel that comes in through the tall windows."""

import bpy
from mathutils import Vector

SUN = Vector((-0.66, 0.40, 0.64)).normalized()

#: Middle, size and strength of the soft light in the open middle of the house.
GLOWS = (((8.5, 2.5, 4.0), 1.4, 1150), ((17.5, 1.0, -4.0), 1.1, 800), ((4.8, -6.5, -4.5), 0.9, 520), ((18.5, -6.5, 8.5), 1.0, 520), ((7.5, -6.0, 9.8), 1.0, 520), ((3.5, 7.8, -4.0), 0.9, 520), ((15.0, 8.4, 11.0), 0.9, 520), ((12.5, -2.5, -5.4), 0.8, 260))


def glow(at, size, energy):
    """Light that comes from nowhere in particular, as it does in a drawing."""
    data = bpy.data.lights.new("glow", "POINT")
    data.energy, data.shadow_soft_size, data.color = energy, size, (1.0, 0.97, 0.92)
    lamp = bpy.data.objects.new("glow", data)
    lamp.location, lamp["group"], lamp.visible_camera, lamp.visible_glossy = at, "window", False, False
    bpy.context.scene.collection.objects.link(lamp)


def daylight(strength=1.0, glows=True) -> None:
    world = bpy.data.worlds.new("sky_window")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.93, 0.95, 1.0, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = strength
    dark = bpy.data.worlds.new("dark")
    dark.use_nodes = True
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 13.0, (1.0, 0.86, 0.66), 0.012
    lamp = bpy.data.objects.new("sun", sun)
    lamp.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    lamp["group"] = "window"
    bpy.context.scene.collection.objects.link(lamp)
    bpy.context.scene.cycles.transparent_max_bounces = 32
    for spot in GLOWS if glows else ():
        glow(spot[0], spot[1], spot[2] * 0.6)
