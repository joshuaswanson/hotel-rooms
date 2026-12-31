"""What the boards are holding back: a dead street in fog, seen only as shapes. Same axes as the hideout."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bake import export, freeze_modifiers, join, meshes, normalise_layers, project_uvs
from kit import *
from ruin_plan import DEPTH

ROOT_PLACE = Matrix.Translation((-1.35, -2, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
LAMP = Vector((15.6, 2.9, 5.0))

reset()
rng = random.Random(3)
road = material("road", scan="asphalt_02", tile=3.0, mapping="world")
mud = material("mud", scan="forest_ground_06", tile=2.0, mapping="world")
paving = material("paving", scan="worn_asphalt", tile=2.0, mapping="world")
walls = material("housewall", scan="weathered_plank_siding", tile=2.4)
tiles = material("houseroof", scan="old_planks_02", tile=2.0)
iron = material("lampiron", (0.03, 0.035, 0.035), 0.7)
black = material("blackpane", (0.004, 0.004, 0.005), 0.4)
timber = material("fencewood", scan="weathered_planks", tile=1.2, mapping="grain")
bulb = material("lampglass", (1, 1, 1), 0.5)

rough_ground = lambda u, v: 0.05 * noise.noise(Vector((u * 0.9, v * 0.9, 2))) + 0.02 * noise.noise(Vector((u * 3, v * 3, 5)))


def field(u0, u1, v0, v1, step_, z, mat, rough=1.0):
    nu, nv = round((u1 - u0) / step_), round((v1 - v0) / step_)
    points = [Vector((u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv, 0)) for j in range(nv + 1) for i in range(nu + 1)]
    for p in points:
        p.z = z + rough * rough_ground(p.x, p.y)
    faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    return mesh_object("field", points, faces, [(p.x / mat["tile"][0], p.y / mat["tile"][0]) for p in points], mat)


field(DEPTH + 0.17, 12.2, -30, 30, 0.4, -0.12, mud), field(12.2, 14.2, -40, 40, 0.8, -0.1, paving, 0.3), field(14.4, 21.4, -45, 45, 0.8, -0.22, road, 0.5), field(21.6, 24, -45, 45, 1, -0.1, paving, 0.3), field(24, 60, -60, 60, 2, -0.12, mud)
span(14.2, -45, -0.4, 14.4, 45, -0.06, paving, bevel=0.03), span(21.4, -45, -0.4, 21.6, 45, -0.06, paving, bevel=0.03)

for k in range(95):
    v = -14 + 0.3 * k
    if -2.9 < v < 3.1 or rng.random() < 0.18:
        continue
    lean = rng.gauss(0, 5) + (24 if rng.random() < 0.07 else 0)
    tall = rng.uniform(0.95, 1.12)
    plate([(-0.045, 0), (0.045, 0), (0.045, tall), (0, tall + 0.07), (-0.045, tall)], 0.02, Matrix.Translation((11.6 + rng.uniform(-0.02, 0.02), v, -0.15)) @ Matrix.Rotation(math.radians(lean), 4, "X") @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), timber, bevel=0)
for v0, v1 in ((-14, -6.4), (-5.9, -2.9), (3.1, 7.6), (8.0, 14)):
    for z in (0.25, 0.72):
        box((0.03, v1 - v0, 0.07), (11.63, (v0 + v1) / 2, z), timber, rot=(rng.uniform(-1.4, 1.4), 0, 0), bevel=0)

cylinder(0.075, 0.6, LAMP + Vector((0.9, 0.0, -4.85)), iron, bevel=0.01)
tube([LAMP + Vector((0.9, 0, -5)), LAMP + Vector((0.93, 0, -2.4)), LAMP + Vector((0.96, 0.02, -0.2)), LAMP + Vector((0.72, 0.01, 0.24)), LAMP + Vector((0.12, 0, 0.14))], 0.048, iron, resolution=4)
lathe([(0.03, 0.17), (0.09, 0.13), (0.2, 0.05), (0.22, 0.02)], LAMP, iron, segments=28)
sphere(0.13, LAMP + Vector((0, 0, 0.0)), bulb, segments=24, scale=(1, 1, 0.62))


def house(u, v, turn, w, d, h, ridge, seed):
    pick = random.Random(seed)
    before = set(bpy.data.objects)
    plate([(-d, -0.3), (d, -0.3), (d, h), (0, ridge), (-d, h)], 2 * w, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), walls, bevel=0)
    pitch, slope = math.atan2(ridge - h, d), math.hypot(ridge - h, d) + 0.45
    for side in (-1, 1):
        box((2 * w + 0.7, slope, 0.14), (0, side * (d / 2 + 0.12), (ridge + h) / 2 + 0.04), tiles, rot=(-side * math.degrees(pitch), 0, 0), bevel=0.01)
    box((0.7, 0.7, 2.0), (w * 0.45, 0.5, ridge + 0.2), walls, bevel=0.01)
    for x in np_range(-w + 1.1, w - 0.9, 1.9):
        for z in (1.45, 4.1):
            if z + 0.9 > h:
                continue
            for side in (-1, 1):
                span(x - 0.45, side * (d - 0.02), z - 0.7, x + 0.45, side * (d + 0.02), z + 0.7, black, bevel=0)
                span(x - 0.55, side * (d + 0.0), z - 0.8, x + 0.55, side * (d + 0.07), z - 0.7, timber, bevel=0)
                if pick.random() < 0.5:
                    for k in range(3):
                        box((1.25, 0.03, 0.16), (x, side * (d + 0.05), z - 0.45 + 0.42 * k), timber, rot=(0, pick.uniform(-9, 9), 0), bevel=0)
    frame = Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    bpy.context.view_layer.update()
    for obj in [o for o in bpy.data.objects if o not in before]:
        obj.matrix_world = frame @ obj.matrix_world


def np_range(a, b, step_):
    while a <= b:
        yield a
        a += step_


house(29.5, 1.8, 90, 4.6, 3.6, 5.6, 8.6, 1), house(30.5, -11.5, 86, 4.4, 3.8, 3.2, 6.4, 2), house(31, 14.5, 93, 4.8, 3.6, 5.6, 9.0, 3), house(29, -25, 90, 4.6, 3.6, 5.6, 8.4, 4), house(33, 28, 90, 4.6, 3.6, 3.2, 6.6, 5)


def branch(at, ahead, length, radius, depth):
    """A bare tree, drawn as tapering limbs."""
    points = [at]
    for k in range(4):
        ahead = (ahead + Vector((rng.gauss(0, 0.16), rng.gauss(0, 0.16), rng.gauss(0.03, 0.1)))).normalized()
        points.append(points[-1] + ahead * length / 4)
    for k, (p, q) in enumerate(zip(points, points[1:])):
        r0, r1 = radius * (1 - 0.11 * k), radius * (1 - 0.11 * (k + 1))
        turn = (q - p).to_track_quat("Z", "Y").to_euler()
        lathe([(r0, 0), (r1, (q - p).length)], p, bark, rot=[math.degrees(a_) for a_ in turn], segments=max(5, 4 + depth), smooth=80)
    if depth:
        for _ in range(rng.choice((2, 3, 3))):
            side = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.uniform(0, 0.7))).normalized()
            branch(points[-1] if rng.random() < 0.6 else points[-2], (ahead + side * 0.85).normalized(), length * rng.uniform(0.62, 0.82), radius * 0.56, depth - 1)


bark = material("deadbark", scan="pine_bark", tile=0.8)
branch(Vector((10.4, 6.3, -0.2)), Vector((0.05, -0.08, 1)), 2.1, 0.15, 5), branch(Vector((23.2, -4.4, -0.2)), Vector((0, 0.06, 1)), 2.4, 0.18, 5), branch(Vector((12.9, -8.6, -0.2)), Vector((0, 0.1, 1)), 1.9, 0.14, 4)

for u, v in ((22.5, 9.5), (22.7, -14)):
    cylinder(0.12, 8.4, (u, v, 4), timber, bevel=0, segments=12), box((0.1, 2.0, 0.12), (u, v, 7.6), timber, rot=(4, 0, 0), bevel=0)
for d in (-0.85, 0.85):
    tube([(22.5, 9.5 + d, 7.7), (22.6, -2, 6.6), (22.7, -14 + d, 7.7)], 0.014, iron, resolution=1)
tube([(22.5, 9.5, 7.6), (22.2, 9.2, 4), (21.2, 8.6, 1.6), (20.4, 8.1, -0.16)], 0.014, iron, resolution=1)

scanned("covered_car", (17.6, -3.9, -0.2), (0, 0, 24), 1.02)
scanned("concrete_road_barrier", (16.4, 6.6, -0.2), (0, 0, 78)), scanned("concrete_road_barrier", (18.4, 7.4, -0.2), (0, 0, 104))
scanned("metal_trash_can", (13.2, -2.4, -0.1), (0, 0, 60), skip=["rust"]), scanned("wheelchair_01", (13.4, 1.0, -0.08), (0, 0, 150)), scanned("old_tyre", (15.2, -0.6, -0.13), (90, 0, 0))
span(DEPTH + 0.17, -2.6, -0.3, DEPTH + 1.1, -1.3, -0.06, paving, bevel=0.01)

for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            for socket in ("Normal", "Roughness", "Metallic"):
                for link in list(node.inputs[socket].links):
                    mat.node_tree.links.remove(link)
bpy.context.view_layer.update()
freeze_modifiers()
for index, obj in enumerate(meshes()):
    if obj.get("keep_uv"):
        normalise_layers(obj)
    else:
        project_uvs(obj, index)
for obj in [o for o in bpy.data.objects if o.parent is None]:
    obj.matrix_world = ROOT_PLACE @ obj.matrix_world
thing = join(meshes(), "street")
print("@@ street", len(thing.data.polygons), [m.name for m in thing.data.materials])
export("street", [thing])
