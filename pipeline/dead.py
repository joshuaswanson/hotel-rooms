"""Clean up the walking dead: a head taller than life because they walk bent double, stepping on the spot, dressed in rags, with their eyes marked on the skull."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import select
from kit import *

SOURCE = ROOT / "assets" / "dead"
FACE = 500
"""`eyes` were read off a front and a side view of the head, both `FACE` pixels across and a fifth of the body tall."""
BODIES = {
    "brute": dict(tall=2.08, eyes=((207, 299), 243, 214), clips={"walk": (0, 96)}, keep=0.42),
    "woman": dict(tall=1.92, eyes=((210, 290), 258, 192), clips={"walk": (0, 96)}, keep=0.9),
    "gaunt": dict(tall=1.8, eyes=((205, 297), 245, 207), clips={"sway": (0, 100), "walk": (138, 168)}, pace=1.07, keep=1.0, rags=True),
    "stooped": dict(tall=1.98, eyes=((193, 310), 268, 182), clips={"sway": (1, 168)}, keep=1.0, rags=True),
}


def bone(arm, *names):
    return next(b for b in arm.pose.bones if any(b.name.lower().startswith(n) or f":{n}" in b.name.lower() for n in names) and "top" not in b.name.lower())


def rested(arm, meshes):
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in meshes:
        shape = obj.evaluated_get(graph)
        points += [shape.matrix_world @ v.co for v in shape.to_mesh().vertices]
    return points


def rags(body, low, high, half, cloth, swell, seed):
    """A second skin over part of the body, hanging loose and torn at its hems."""
    copy = body.copy()
    copy.data = body.data.copy()
    bpy.context.scene.collection.objects.link(copy)
    bm = bmesh.new()
    bm.from_mesh(copy.data)
    world = copy.matrix_world
    size = world.to_scale()[0]
    bm.normal_update()
    lost = []
    for face in bm.faces:
        c = world @ face.calc_center_median()
        tear = 0.07 * noise.noise(Vector((c.x * 9, c.y * 9, seed))) + 0.03 * noise.noise(Vector((c.x * 31, c.y * 31, seed)))
        torn = noise.noise(Vector((c.x * 7, c.z * 6, seed + 9))) > 0.44
        if not (low + tear < c.z < high) or abs(c.x) > half + tear or torn:
            lost.append(face)
    bmesh.ops.delete(bm, geom=lost, context="FACES")
    for v in bm.verts:
        p = world @ v.co
        hang = max(0, 1 - (p.z - low) / max(high - low, 0.1))
        fold = 0.35 * noise.noise(Vector((p.x * 14, p.y * 14, p.z * 4 + seed)))
        v.co += v.normal * swell * (0.8 + 0.8 * hang + fold) / size
    bm.to_mesh(copy.data)
    bm.free()
    copy.data.materials.clear()
    copy.data.materials.append(cloth)
    return copy


def stand(name, spec):
    reset()
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(SOURCE / f"{name}.glb"))
    for obj in [o for o in bpy.data.objects if o.name.startswith("Icosphere")]:
        bpy.data.objects.remove(obj)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    points = rested(arm, meshes)
    low, high = min(p.z for p in points), max(p.z for p in points)
    height = high - low
    crown = [p for p in points if p.z > high - 0.13 * height]
    middle = sum(crown, Vector()) / len(crown)
    pixel = 0.2 * height / FACE
    skull = bone(arm, "head")
    (left, right), down, ahead = spec["eyes"]
    rest = arm.matrix_world @ skull.bone.matrix_local
    for tag, across in (("eye_l", left), ("eye_r", right)):
        spot = Vector((middle.x + (across - FACE / 2) * pixel, middle.y + (ahead - FACE / 2) * pixel, high - 0.07 * height - (down - FACE / 2) * pixel))
        eye = bpy.data.objects.new(tag, None)
        scene.collection.objects.link(eye)
        eye.parent, eye.parent_type, eye.parent_bone = arm, "BONE", skull.name
        eye.matrix_parent_inverse = Matrix.Identity(4)
        tail = Matrix.Translation((0, skull.bone.length, 0))
        eye.matrix_basis = Matrix.Translation(((rest @ tail).inverted() @ spot))
    if spec.get("rags"):
        body = max(meshes, key=lambda o: len(o.data.polygons))
        shirt, trousers = material("rag_shirt", (0.09, 0.085, 0.075), 0.95), material("rag_trousers", (0.035, 0.04, 0.05), 0.95)
        up = lambda share: low + share * height
        meshes += [rags(body, up(0.47), up(0.84), 0.17 * height, shirt, 0.014 * height, 3), rags(body, up(0.1), up(0.55), 0.2 * height, trousers, 0.011 * height, 5)]
    if spec["keep"] < 1:
        for obj in meshes:
            if len(obj.data.polygons) > 3000:
                obj.modifiers.new("thin", "DECIMATE").ratio = spec["keep"]
                obj.modifiers.move(len(obj.modifiers) - 1, 0)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.modifier_apply(modifier="thin")
    arm.data.pose_position = "POSE"

    source = arm.animation_data.action
    hips = bone(arm, "hips", "spine1", "root")
    scale = spec["tall"] / height
    facts = {}
    baked = {}
    for clip, (start, end) in spec["clips"].items():
        poses = []
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            poses.append({b.name: b.matrix_basis.copy() for b in arm.pose.bones})
            poses[-1]["at"] = (arm.matrix_world @ hips.matrix).translation.copy()
        drift = poses[-1]["at"] - poses[0]["at"]
        drift.z = 0
        if clip != "walk":
            drift *= 0
        walked = drift.length * scale / ((end - start) / scene.render.fps)
        facts[clip] = {"speed": round(spec.get("pace", walked), 3) if clip == "walk" else 0}
        baked[clip] = (poses, drift, end - start)
    start_at = {clip: baked[clip][0][0]["at"] for clip in baked}
    arm.animation_data_clear()
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    arm.animation_data_create()
    inward = arm.matrix_world.to_3x3().inverted()
    for clip, (poses, drift, count) in baked.items():
        arm.animation_data.action = bpy.data.actions.new(clip)
        home = Vector((start_at[clip].x, start_at[clip].y, 0))
        for k in range(0, count + 1, 2):
            for b in arm.pose.bones:
                b.matrix_basis = poses[k][b.name]
            bpy.context.view_layer.update()
            hips.matrix = Matrix.Translation(inward @ -(drift * k / count + home)) @ hips.matrix
            for b in arm.pose.bones:
                b.rotation_mode = "QUATERNION"
                b.keyframe_insert("rotation_quaternion", frame=k)
                if b == hips or b.location.length > 1e-4:
                    b.keyframe_insert("location", frame=k)
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        track.strips.new(clip, 0, arm.animation_data.action)
        arm.animation_data.action = None
    root = bpy.data.objects.new(f"dead_{name}", None)
    scene.collection.objects.link(root)
    tops = [o for o in bpy.data.objects if o.parent is None and o != root]
    for obj in tops:
        obj.parent = root
    root.matrix_world = Matrix.Scale(scale, 4) @ Matrix.Translation((0, 0, -low))
    for image in bpy.data.images:
        if max(image.size) > 1024:
            image.scale(1024, 1024)
    bpy.context.view_layer.update()
    BUILD.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(BUILD / f"dead_{name}.glb"), export_format="GLB", export_yup=True, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_image_format="AUTO", export_tangents=False)
    print("@@", name, facts, sum(len(o.data.polygons) for o in meshes))
    return facts


if __name__ == "__main__":
    WORLD.mkdir(parents=True, exist_ok=True)
    (WORLD / "dead.json").write_text(json.dumps({name: stand(name, spec) for name, spec in BODIES.items()}))
