"""What grows and creeps in the night station: orchids, glowing fungi, frogs, and the things it takes to study them."""

from flora import *

STATION_ASSETS = ROOT / "assets" / "station"
originals = {}


def tidy(mat):
    """Downloaded surfaces arrive as metal, and see-through ones under any name."""
    if "unlit" in mat:
        return
    ignore_vertex_colours(mat)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if not bsdf.inputs["Metallic"].links:
        bsdf.inputs["Metallic"].default_value = 0
    alpha = bsdf.inputs["Alpha"]
    mat["unlit"] = bool(alpha.links) or alpha.default_value < 1


def original(name):
    """A downloaded model resting on the origin with its longest side one metre long."""
    if name not in originals:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(STATION_ASSETS / f"{name}.glb"))
        bpy.context.view_layer.update()
        fresh = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in fresh if o.type == "MESH" and len(o.data.polygons) and "Icosphere" not in o.name]
        corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        low, high = Vector(map(min, zip(*corners))), Vector(map(max, zip(*corners)))
        fit = Matrix.Scale(1 / max(high - low), 4) @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z))
        parts = []
        for obj in meshes:
            mesh = obj.data.copy()
            mesh.transform(fit @ obj.matrix_world)
            for mat in mesh.materials:
                tidy(mat)
            parts.append(mesh)
        for obj in fresh:
            bpy.data.objects.remove(obj)
        originals[name] = parts
    return originals[name]


def brought(name, matrix, size, ratio=1.0, probe=False, wanted=None):
    placed = []
    for mesh in original(name):
        if wanted and not wanted(mesh):
            continue
        obj = bpy.data.objects.new(name, mesh.copy())
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = matrix @ Matrix.Scale(size, 4)
        obj["keep_uv"] = obj["scan"] = True
        obj["probe"] = probe
        if ratio < 1:
            obj.modifiers.new("decimate", "DECIMATE").ratio = ratio
        placed.append(obj)
    return placed


def facing(at, toward, up=(0, 0, 1)):
    """A frame at `at` whose front, -Y, looks along `toward`."""
    back = -Vector(toward).normalized()
    side = back.cross(Vector(up)).normalized()
    return Matrix.Translation(at) @ Matrix((side, back, side.cross(back))).transposed().to_4x4()


def seedlings():
    """The three plants of the orchid model, told apart by where they stand."""
    centres = {}
    for index, mesh in enumerate(original("o_plants")):
        centres[index] = sum((v.co for v in mesh.vertices), Vector()) / len(mesh.vertices)
    seeds = [min(centres.values(), key=lambda c: c.x), max(centres.values(), key=lambda c: c.x), max(centres.values(), key=lambda c: c.y)]
    for _ in range(12):
        groups = [[], [], []]
        for index, c in centres.items():
            groups[min(range(3), key=lambda k: (c - seeds[k]).xy.length)].append(index)
        seeds = [sum((centres[i] for i in g), Vector()) / max(1, len(g)) for g in groups]
    return groups


def epiphyte(which, at, up, size, turn=0.0):
    """One small orchid plant, roots and all, growing along `up`."""
    groups = originals.setdefault("groups", seedlings())
    parts = [original("o_plants")[index] for index in groups[which % 3]]
    points = [v.co for mesh in parts for v in mesh.vertices]
    low = min(p.z for p in points)
    foot = [p for p in points if p.z < low + 0.06]
    middle = sum(foot, Vector()) / len(foot)
    frame = Matrix.Translation(at) @ Vector(up).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation(-middle)
    for mesh in parts:
        obj = bpy.data.objects.new("epiphyte", mesh.copy())
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = frame
        obj["keep_uv"] = obj["scan"] = True


def spray(rng, kind, at, toward, height, blooms, size, stem, leaf, leaves=4):
    """Strap leaves and one arching stem with flowers of a single kind along the end of it."""
    at, toward = Vector(at), Vector(toward).normalized()
    for k in range(leaves):
        blade = blade_leaf(rng, rng.uniform(0.2, 0.32), 0.05, leaf, droop=rng.uniform(0.5, 0.9), tears=0, name="strap")
        blade.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(k / leaves * math.tau + rng.uniform(-0.3, 0.3), 4, "Z") @ blade.matrix_world
    side = toward.cross(Vector((0, 0, 1))) * rng.uniform(-0.05, 0.05)
    path = [at, at + Vector((0, 0, height * 0.5)) + side, at + Vector((0, 0, height * 0.92)) + toward * 0.05 + side * 2, at + Vector((0, 0, height)) + toward * 0.17 + side * 3, at + Vector((0, 0, height * 0.93)) + toward * 0.28 + side * 4]
    tube(path, 0.0032, stem, resolution=2)
    for k in range(blooms):
        t = 2.0 + 1.9 * k / max(1, blooms - 1)
        a, b = path[int(t)], path[min(int(t) + 1, 4)]
        root = a.lerp(b, t % 1)
        look = (toward + Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(-0.25, 0.1)))).normalized()
        head = root + look * 0.035 - Vector((0, 0, 0.02))
        tube([root, root.lerp(head, 0.6) + Vector((0, 0, 0.012)), head], 0.0018, stem, resolution=1)
        frame = facing(head, look)
        brought(kind, frame @ Matrix.Translation((0, 0, -size * 0.5)), size * rng.uniform(0.85, 1.1), 0.5 if kind == "o_slip" else 1)


def toadstool(at, out, radius, cap, stalk, rng):
    """A thin-fleshed glowing cap on a stalk that bends up from whatever it grows on."""
    at, out = Vector(at), Vector(out).normalized()
    tall = radius * rng.uniform(1.5, 2.6)
    top = at + out * tall * 0.75 + Vector((0, 0, tall * 0.7))
    tube([at - out * 0.004, at + out * tall * 0.5 + Vector((0, 0, tall * 0.12)), top], radius * 0.11, stalk, resolution=1, step=4)
    lean = (Vector((0, 0, 1)) + out * 0.55 + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0))).to_track_quat("Z", "Y").to_euler()
    profile = [(0, 0.42), (0.35, 0.38), (0.7, 0.2), (0.94, 0.0), (1.0, -0.12), (0.93, -0.1), (0.5, 0.12), (0.1, 0.2)]
    lathe([(r * radius, z * radius) for r, z in profile], top, cap, rot=[math.degrees(a) for a in lean], segments=16, smooth=60)
