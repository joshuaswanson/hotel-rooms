"""What little light the storm lets through, the same all round and a shade brighter low down to the south-west."""

import bpy
from mathutils import Vector


def dusk(strength=1.0) -> None:
    world = bpy.data.worlds.new("sky_window")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], split.inputs["Vector"]), links.new(split.outputs["Z"], ramp.inputs["Fac"]), links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.0, (0.10, 0.125, 0.135, 1)
    stops[1].position, stops[1].color = 0.6, (0.034, 0.045, 0.056, 1)
    nodes["Background"].inputs["Strength"].default_value = strength
    dark = bpy.data.worlds.new("dark")
    dark.use_nodes = True
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    bpy.context.scene.cycles.transparent_max_bounces = 64
