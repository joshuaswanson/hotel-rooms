"""Stand the saloon's borrowed models on the floor in metres, facing +X, light enough to live in a room. Writes build/west/*.glb."""

import math
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import bmesh
import bpy
from kit import BUILD, ROOT, ignore_vertex_colours, reset
from mathutils import Matrix, Vector

PROPS = {
    "piano": {"turn": 0, "tall": 1.378, "faces": 90000},
    "horse": {"turn": 90, "tall": 2.12},
    "stagecoach": {"turn": 180, "tall": 2.7},
    "mailwagon": {"turn": 180, "tall": 2.3},
    "black_hat": {"turn": 0, "tall": 0.135},
    "tan_hat": {"turn": 0, "tall": 0.125},
    "boots": {"turn": 0, "tall": 0.453, "faces": 40000},
    "navy_colt": {"turn": 180, "tall": 0.128},
    "peacemaker": {"turn": 0, "tall": 0.135},
    "rocker": {"turn": 90, "tall": 1.06},
    "skull": {"turn": 0, "tall": 0.30, "faces": 26000},
}


def corners(objects):
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    return [Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max)]


def prepare(name, turn, tall, faces=None):
    reset()
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "west" / f"{name}.glb"))
    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    for part in parts:
        world = part.matrix_world.copy()
        part.parent = None
        part.matrix_world = world
    bpy.context.view_layer.update()
    low, high = corners(parts)
    scale = tall / (high.z - low.z)
    frame = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
    for part in parts:
        part.matrix_world = frame @ part.matrix_world
    for other in [o for o in bpy.data.objects if o not in parts]:
        bpy.data.objects.remove(other)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    whole = bpy.context.view_layer.objects.active
    whole.name = whole.data.name = name
    if faces:
        bm = bmesh.new()
        bm.from_mesh(whole.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(whole.data)
        bm.free()
        whole.modifiers.new("slim", "DECIMATE").ratio = faces / len(whole.data.polygons)
        bpy.ops.object.modifier_apply(modifier="slim")
        whole.data.shade_smooth()
    for index, mat in enumerate(whole.data.materials):
        ignore_vertex_colours(mat)
        mat.name = f"{name}_{index}"
    bpy.context.view_layer.update()
    print("@@", name, len(whole.data.polygons), "faces", [round(d, 3) for d in whole.dimensions], len(whole.data.materials), "materials")
    (BUILD / "west").mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(BUILD / "west" / f"{name}.glb"), export_format="GLB", export_image_format="AUTO", export_yup=True)


wanted = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else list(PROPS)
for name in wanted:
    prepare(name, **PROPS[name])
