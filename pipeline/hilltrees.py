"""Pictures of whole flowering trees, for the hillsides around the ryokan. pack_ryokan.py lays them out."""

import sys
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).parent))

from bake import use_gpu
from kit import *
from ryokan_plan import Grove
from ryokan_yard import paints, shade, sweep

OUT = BUILD / "hilltrees"
OF_TREE = [1434, 1387, 5120, 1911, 525]

reset()
use_gpu()
paints()
grove = Grove()
scene = bpy.context.scene
world = bpy.data.worlds.new("sky")
scene.world = world
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.86, 1, 1)
sun = light("SUN", (0, 0, 0), 4.5, (1, 0.9, 0.75), 0.02)
sun.rotation_euler = Vector((-0.6, -0.55, 0.62)).to_track_quat("Z", "Y").to_euler()
bark = material("sakurabark", scan="sakura_bark")
camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
render = scene.render
render.film_transparent = True
render.resolution_x = render.resolution_y = 640
render.image_settings.media_type = "IMAGE"
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.cycles.samples = 48
scene.cycles.transparent_max_bounces = 64
OUT.mkdir(parents=True, exist_ok=True)
starts = np.concatenate([[0], np.cumsum(OF_TREE)])
rows = grove.rows
for index, tree in enumerate((0, 1, 3, 4)):
    grove.rows = rows[starts[tree] : starts[tree + 1]].copy()
    grove.rows[:, 9] *= 1.35
    leaves = shade(grove)
    mat = leaves.data.materials[0]
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    if "through" not in nodes:
        through = nodes.new("ShaderNodeBsdfTranslucent")
        through.name = "through"
        clear, blend, cut = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeMixShader")
        picture = next(n for n in nodes if n.type == "TEX_IMAGE")
        surface = nodes["Principled BSDF"]
        for link in list(surface.inputs["Alpha"].links):
            mat.node_tree.links.remove(link)
        links.new(picture.outputs["Color"], through.inputs["Color"])
        links.new(surface.outputs[0], blend.inputs[1]), links.new(through.outputs[0], blend.inputs[2])
        links.new(picture.outputs["Alpha"], cut.inputs["Fac"]), links.new(clear.outputs[0], cut.inputs[1]), links.new(blend.outputs[0], cut.inputs[2])
        links.new(cut.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    wood = sweep([limb for limb, of in zip(grove.limbs, grove.bark) if of == tree], bark, lambda r: 6, "wood", 0.7)
    low, high = grove.rows[:, :3].min(0), grove.rows[:, :3].max(0)
    foot = min(float(p[2].min()) for p in (np.asarray(points).T for (points, _), of in zip(grove.limbs, grove.bark) if of == tree))
    wide = max(high[0] - low[0], high[2] - foot) * 1.06
    camera.data.ortho_scale = wide
    camera.location = ((low[0] + high[0]) / 2, low[1] - 30, foot + wide / 2 + 0.05)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    render.filepath = str(OUT / f"{index}.png")
    bpy.ops.render.render(write_still=True)
    print("@@ tree", index, round(wide, 1))
    bpy.data.objects.remove(leaves), bpy.data.objects.remove(wood)
