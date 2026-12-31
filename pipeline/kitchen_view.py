"""Paints the kitchen as a panorama seen from the shelf outside the mousehole."""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import use_gpu
from kitchen import *

DRAFT = os.environ.get("DRAFT") == "1"
EYE = Vector((11.2, 1.0, 1.64))
AZIMUTH, LOW, HIGH = 105, -75, 75
WIDTH, SAMPLES = (2048, 48) if DRAFT else (6144, 110)

if __name__ == "__main__":
    reset()
    scene = bpy.context.scene
    build()
    wall = material("kitchen_wall")
    slab((-0.02, RIGHT, 0), (0, LEFT, CEILING), wall, 0)
    ledge = slab((0.004, -1.2, SHELF_HEIGHT - 0.04), (0.29, 1.2, SHELF_HEIGHT), material("kitchen_oak"), 0)
    ledge.visible_camera = False
    use_gpu()
    camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    scene.collection.objects.link(camera)
    camera.location = EYE
    camera.rotation_euler = (math.radians(90), 0, math.radians(-90))
    lens = camera.data
    lens.type = "PANO"
    settings = lens if hasattr(lens, "panorama_type") else lens.cycles
    settings.panorama_type = "EQUIRECTANGULAR"
    settings.longitude_min, settings.longitude_max = math.radians(-AZIMUTH), math.radians(AZIMUTH)
    settings.latitude_min, settings.latitude_max = math.radians(LOW), math.radians(HIGH)
    lens.clip_end = 5000
    scene.camera = camera
    render = scene.render
    render.resolution_x = WIDTH
    render.resolution_y = round(WIDTH * (HIGH - LOW) / (2 * AZIMUTH))
    render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    render.image_settings.color_depth = "16"
    bpy.context.view_layer.use_pass_z = True
    cycles = scene.cycles
    cycles.samples = SAMPLES
    cycles.use_denoising = True
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.03
    cycles.max_bounces = 10
    cycles.diffuse_bounces = 8
    cycles.sample_clamp_indirect = 6
    (BUILD / "kitchen").mkdir(parents=True, exist_ok=True)
    render.filepath = str(BUILD / "kitchen" / "view.exr")
    started = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"@@ kitchen {time.time() - started:.0f}s", flush=True)
