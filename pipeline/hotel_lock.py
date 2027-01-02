"""The lock on a guest room door: a brushed steel plate, a card reader behind dark glass and a lever that turns."""

from corridor_door import join_leaf
from kit import *

#: How high the lever turns, and how far its axis is from the middle of the door.
AXIS, ASIDE = 0.985, 0.385
PLATE = {"width": 0.072, "height": 0.292, "middle": 1.045, "deep": 0.017}


def lock_materials():
    return {
        "satin": material("satin", scan="satin", tile=0.11, mapping="grain", metal=1),
        "polished": material("polished", (0.72, 0.71, 0.69), 0.14, 1),
        "glass": material("readerglass", (0.006, 0.006, 0.007), 0.09),
        "face": material("readerface", scan="reader"),
        "gasket": material("gasket", (0.012, 0.012, 0.013), 0.7),
    }


def turned(mesh_object_, matrix):
    """Puts something made about the origin where it belongs, the right way out even if that mirrors it."""
    mesh_object_.data.transform(matrix @ mesh_object_.matrix_world)
    mesh_object_.matrix_world = Matrix()
    if matrix.determinant() < 0:
        mesh_object_.data.flip_normals()
    return mesh_object_


def domed(width, height, corner, deep, lip, mat, steps=7, centre=(0, 0)):
    """A slab standing on z = 0 whose top edge rolls over in a quarter round."""
    rings = [(0, 0)] + [(lip * (1 - math.cos(t)), deep - lip + lip * math.sin(t)) for t in (k / steps * math.pi / 2 for k in range(steps + 1))]
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, y in rounded(width - 2 * inset, height - 2 * inset, max(corner - inset, 0.0008), 9, centre)] for inset, z in rings]
    for low, high in zip(loops, loops[1:]):
        for k in range(len(low)):
            bm.faces.new((low[k], low[(k + 1) % len(low)], high[(k + 1) % len(low)], high[k]))
    bm.faces.new(loops[-1])
    mesh = bpy.data.meshes.new("domed")
    bm.to_mesh(mesh)
    bm.free()
    return _smooth(mesh, mat)


def _smooth(mesh, mat):
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(50))
    obj["keep_uv"] = False
    return obj


def sweep(path, mat, around=28, tile=0.11):
    """A bar through `path`: [x, z, half its height, half its thickness, squareness] in the plane y = 0, closed at the far end."""
    points = [Vector((x, 0, z)) for x, z, *_ in path]
    vertices, uvs, faces, long = [], [], [], 0
    for k, (_, _, tall, thick, square) in enumerate(path):
        along = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        out = along.cross(Vector((0, 1, 0)))
        long += (points[k] - points[k - 1]).length if k else 0
        for i in range(around + 1):
            t = i / around * math.tau
            c, s = math.cos(t), math.sin(t)
            vertices.append(points[k] + out * thick * math.copysign(abs(c) ** (2 / square), c) + Vector((0, tall * math.copysign(abs(s) ** (2 / square), s), 0)))
            uvs.append((i / around * 0.055 / tile, long / tile))
    for k in range(len(path) - 1):
        for i in range(around):
            a, b = k * (around + 1) + i, (k + 1) * (around + 1) + i
            faces.append((a, b, b + 1, a + 1))
    faces.append(tuple((len(path) - 1) * (around + 1) + i for i in range(around))[::-1])
    obj = mesh_object("lever", vertices, faces, uvs, mat, 60)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def lever_path():
    neck, reach, away, bend, tuck = 0.0105, 0.128, 0.056, 0.017, 0.019
    blade = (0.0105, 0.0062, 3.2)
    path = [(0, z, neck, neck, 2.0) for z in (0.012, 0.022, 0.030, away - bend)]
    for k in range(1, 11):
        t = k / 10 * math.pi / 2
        mix = k / 10 * k / 10 * (3 - 2 * k / 10)
        path.append((bend * (1 - math.cos(t)), away - bend + bend * math.sin(t), *(a + (b - a) * mix for a, b in zip((neck, neck, 2.0), blade))))
    path += [(bend + (reach - tuck - bend) * k / 8, away + 0.0016 * math.sin(k / 8 * math.pi), blade[0] - 0.0012 * k / 8, blade[1], blade[2]) for k in range(1, 9)]
    for k in range(1, 9):
        t = k / 8 * math.radians(74)
        path.append((reach - tuck + tuck * math.sin(t), away - tuck * (1 - math.cos(t)), blade[0] - 0.0012, blade[1], blade[2]))
    x, z = path[-1][:2]
    for reach_on, share in ((0.0035, 1), (0.0062, 0.93), (0.0078, 0.76), (0.0086, 0.45)):
        path.append((x + reach_on * math.cos(math.radians(74)), z - reach_on * math.sin(math.radians(74)), (blade[0] - 0.0012) * share, blade[1] * share, blade[2]))
    return path


def lock(outer, side, lock_y, handing, number, led):
    """Everything that is fixed to the door, and apart from it the lever, which hangs from a name of its own."""
    use = lock_materials()
    frame = Matrix(((0, 0, -side, outer), (-handing, 0, 0, lock_y), (0, 1, 0, 0), (0, 0, 0, 1)))
    at = lambda x, y, z=0: frame @ Matrix.Translation((x, y, z))
    deep, middle = PLATE["deep"], PLATE["middle"]
    parts = [
        turned(domed(PLATE["width"] + 0.003, PLATE["height"] + 0.003, 0.017, 0.0022, 0.0006, use["gasket"], 2), at(0, middle)),
        turned(domed(PLATE["width"], PLATE["height"], 0.0155, deep, 0.0055, use["satin"]), at(0, middle, 0.0016)),
    ]
    top, glass = deep + 0.0016, (0.0535, 0.112)
    reader = middle + PLATE["height"] / 2 - 0.0095 - glass[1] / 2
    parts += [
        turned(domed(glass[0] + 0.0018, glass[1] + 0.0018, 0.0098, 0.0006, 0.0003, use["gasket"], 2), at(0, reader, top)),
        turned(domed(*glass, 0.009, 0.0022, 0.0016, use["glass"], 5), at(0, reader, top)),
    ]
    face = [at(x, reader + y - 0.006, top + 0.00235) @ Vector() for x, y in ((-0.0225, -0.045), (0.0225, -0.045), (0.0225, 0.045), (-0.0225, 0.045))]
    parts.append(quad(face if frame.determinant() > 0 else face[::-1], use["face"]))
    light = turned(box((0.030, 0.0052, 0.0016), (0, 0, 0), led, bevel=0.0007, name=f"led_{number}"), at(0, reader + 0.0465, top + 0.0022))
    for height in (middle - PLATE["height"] / 2 + 0.0135,):
        parts.append(turned(lathe([(0, -0.0014), (0.0017, -0.0014), (0.0019, 0.0002), (0.0036, 0.0006), (0.0042, 0), (0.0042, -0.001)], (0, 0, 0), use["polished"], segments=24), at(0, height, top + 0.0002)))
        parts.append(turned(cylinder(0.0017, 0.0006, (0, 0, 0), use["gasket"], segments=6, bevel=0), at(0, height, top - 0.0004)))
    parts.append(turned(lathe([(0.0262, 0), (0.0262, 0.0035), (0.0252, 0.0052), (0.0236, 0.006), (0.0168, 0.006), (0.0160, 0.0052), (0.0160, 0.002)], (0, 0, 0), use["satin"], segments=56), at(0, AXIS, top)))
    parts.append(turned(cylinder(0.0160, 0.001, (0, 0, 0), use["gasket"], bevel=0), at(0, AXIS, top + 0.0025)))

    edge = Matrix(((side, 0, 0, side * 1.298), (0, 0, handing, lock_y + handing * (0.455 - ASIDE)), (0, 1, 0, 0), (0, 0, 0, 1)))
    on_edge = lambda x, y, z=0: edge @ Matrix.Translation((x, y, z))
    parts.append(turned(domed(0.020, 0.165, 0.004, 0.0012, 0.0004, use["satin"], 3), on_edge(0, AXIS)))
    bolt = [(-0.0075, 0), (0.0075, 0), (0.0075, 0.0035), (0.0035, 0.0125), (-0.0075, 0.0135)]
    parts.append(turned(plate(bolt, 0.021, Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), use["polished"], bevel=0.0009), on_edge(0, AXIS)))
    for height in (-0.068, 0.068):
        parts.append(turned(cylinder(0.0036, 0.001, (0, 0, 0), use["polished"], segments=20, bevel=0.0004), on_edge(0, AXIS + height, 0.0013)))

    collar = lathe([(0.0154, 0.0015), (0.0154, 0.0088), (0.0146, 0.0102), (0.0118, 0.0112), (0.0104, 0.013)], (0, 0, 0), use["satin"], segments=48)
    hand = [turned(collar, at(0, AXIS, top)), turned(sweep(lever_path(), use["satin"]), at(0, AXIS, top))]
    return parts, light, hand, frame @ Vector((0, AXIS, 0))


def viewer(outer, side, y, height=1.52):
    """The peephole: a turned ring round a bead of glass."""
    use = lock_materials()
    frame = Matrix(((0, 0, -side, outer), (-side, 0, 0, y), (0, 1, 0, height), (0, 0, 0, 1)))
    ring = lathe([(0.0125, 0), (0.0125, 0.0016), (0.0112, 0.0034), (0.0092, 0.0040), (0.0074, 0.0034), (0.0066, 0.0018), (0.0064, 0.0004)], (0, 0, 0), use["satin"], segments=48)
    bead = sphere(0.0064, (0, 0, 0.0), use["glass"], scale=(1, 1, 0.42), segments=28, start=0, end=90)
    return [turned(part, frame) for part in (ring, bead)]


def strike(side, y, handing):
    """The plate in the jamb that the latch springs into."""
    use = lock_materials()
    frame = Matrix(((side, 0, 0, side * 1.298), (0, 0, -handing, y + handing * 0.46), (0, 1, 0, AXIS), (0, 0, 0, 1)))
    turned(domed(0.030, 0.105, 0.005, 0.0011, 0.0004, use["satin"], 3), frame)
    turned(plate(rounded(0.017, 0.034, 0.002), 0.0004, Matrix(), use["gasket"], bevel=0), frame @ Matrix.Translation((0, 0, 0.0012)))
    for height in (-0.040, 0.040):
        turned(cylinder(0.0036, 0.001, (0, 0, 0), use["polished"], segments=20, bevel=0.0004), frame @ Matrix.Translation((0, height, 0.0012)))


def hang_lever(parts, leaf, number, pivot):
    lever = join_leaf(parts, f"lever_{number}", pivot)
    bpy.context.view_layer.update()
    lever.parent, lever.matrix_parent_inverse = leaf, leaf.matrix_world.inverted()
    return lever
