"""The kitchen shelf outside the mousehole: a wooden ledge set for tea, twenty-two times life size."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kitchen
from bake import finish
from kitchen import EDGE, SCALE, WALL
from kit import *
from kit import _link

HOLE, SPRING = 1.15, 1.25
SKIRT = 3.1
REACH = 26
ROOT_MATRIX = Matrix.Translation((1.35, 6, 0))


def arch(inset=0.0, segments=28, foot=0.0):
    radius = HOLE - inset
    curve = [(radius * math.cos(k / segments * math.pi), SPRING + radius * math.sin(k / segments * math.pi)) for k in range(segments + 1)]
    return [(radius, foot), *curve, (-radius, foot)]


def gnawed(points, seed=0, bite=0.035):
    """Toothmarks round an opening."""
    dense = []
    for (y0, z0), (y1, z1) in zip(points, points[1:]):
        count = max(1, int(math.hypot(y1 - y0, z1 - z0) / 0.05))
        dense += [(y0 + (y1 - y0) * k / count, z0 + (z1 - z0) * k / count) for k in range(count)]
    dense.append(points[-1])
    made = []
    for y, z in dense:
        turn = math.atan2(z - 0.9, y)
        stroke = turn * 17 + 2.2 * noise.noise(Vector((turn * 2.3, seed, 0))) + seed
        nibble = 1 + bite * (0.4 + noise.noise(Vector((turn * 3, 7, seed)))) * (abs(math.sin(stroke)) - 0.4) + 1.1 * bite * noise.noise(Vector((y * 2.5, z * 2.5, seed)))
        made.append((y * nibble, z if z <= 0.001 else 0.9 + (z - 0.9) * nibble))
    return made


def facing(x):
    """Plate XY to the wall plane at depth `x`."""
    return Matrix.Translation((x, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def pierced(width, low, high, opening, x, thickness, mat, bevel):
    outline = [(-width, low), (-width, high), (width, high), (width, low), *[p for p in opening]]
    return plate(outline, thickness, facing(x), mat, bevel=bevel, name="pierced")


def wall_front():
    paint = material("skirting", (0.80, 0.775, 0.70), 0.32)
    raw = material("rawwood", scan="lollywood", tile=1.6, mapping="world")
    pierced(REACH, -0.02, SKIRT, gnawed(arch(), 1), WALL - 0.12, 0.24, paint, 0.03)
    pierced(1.5, -0.02, 2.75, gnawed(arch(0.04), 4), WALL - 0.34, 0.2, raw, 0.02)
    profile = [(0, 0), (0.24, 0), (0.24, 0.1), (0.2, 0.2), (0.12, 0.28), (0.1, 0.4), (0.0, 0.46)]
    moulding(profile, (WALL, REACH, SKIRT), (WALL, -REACH, SKIRT), paint)


def tiles():
    glaze = material("tile_cream", (0.82, 0.79, 0.70), 0.10, coat=0.4)
    blue = material("tile_blue", (0.16, 0.29, 0.40), 0.10, coat=0.4)
    grout = material("grout", (0.52, 0.48, 0.41), 0.95)
    low, pitch = SKIRT + 0.42, 2.2
    span(WALL - 0.1, -REACH, low - 0.3, WALL + 0.02, REACH, low + pitch * 3 + 0.05, grout, bevel=0)
    rng = random.Random(3)
    for row in range(3):
        for k in range(-12, 12):
            y = k * pitch
            tilt = (rng.uniform(-0.25, 0.25), rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3))
            box((0.16, pitch - 0.07, pitch - 0.07), (WALL + 0.02, y + pitch / 2, low + pitch * (row + 0.5) + 0.03), blue if row == 0 and k % 2 else glaze, rot=tilt, bevel=0.035, segments=3)
    upper = span(WALL - 0.1, -34, low + pitch * 3 + 0.05, WALL + 0.02, 57, 28.6, material("kitchen_wall_upper", (0.84, 0.77, 0.64), 0.9), bevel=0)
    upper["probe"] = True


def ledge():
    wood = material("shelfwood", scan="shelfwood", tile=5.5, mapping="grain")
    y = -REACH
    for k, width in enumerate((2.15, 2.1, 2.15)):
        x = WALL - 0.02 + sum((2.15, 2.1, 2.15)[:k])
        span(x + 0.006 - 0.5 * (k == 0), -REACH, -0.75, x + width - 0.006, REACH, 0, wood, bevel=0.05 if k < 2 else 0.22, segments=4)
    return y


def crumbs(centre, spread, count, seed=0):
    rng = random.Random(seed)
    crust = material("crumb", (0.50, 0.27, 0.09), 0.9)
    for _ in range(count):
        size = rng.uniform(0.012, 0.05) * (1 if rng.random() < 0.9 else 2.2)
        x, y = rng.gauss(centre[0], spread), rng.gauss(centre[1], spread)
        if not WALL + 0.3 < x < EDGE - 0.3:
            continue
        flake = sphere(size, (x, y, size * 0.4), crust, rot=(rng.uniform(0, 90), rng.uniform(0, 90), 0), scale=(1, rng.uniform(0.6, 1), rng.uniform(0.35, 0.7)), segments=18)
        for vertex in flake.data.vertices:
            vertex.co *= 1 + 0.5 * noise.noise(vertex.co * 1.6 / size + Vector((x * 9, y * 9, 0))) + 0.08 * noise.noise(vertex.co * 3 / size)


def bottle_cap(at, mat, liner, rot=(0, 0, 0)):
    """A crown cork: a disc with a pleated skirt."""
    bm = bmesh.new()
    rings = []
    for radius, z, pleat in ((0.0, 0.14, 0), (0.24, 0.14, 0), (0.29, 0.125, 0.004), (0.32, 0.07, 0.014), (0.345, 0.0, 0.022), (0.33, 0.0, 0.022), (0.3, 0.09, 0.01), (0.0, 0.11, 0)):
        rings.append([bm.verts.new(((radius + pleat * math.sin(k * math.tau / 126 * 21)) * math.cos(k * math.tau / 126), (radius + pleat * math.sin(k * math.tau / 126 * 21)) * math.sin(k * math.tau / 126), z)) for k in range(126)])
    for a, b in zip(rings, rings[1:]):
        for k in range(126):
            bm.faces.new((a[k], a[(k + 1) % 126], b[(k + 1) % 126], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("cap")
    bm.to_mesh(mesh)
    bm.free()
    return _link("cap", mesh, place(at, rot, 1.25), mat, 50)


def parasol(at):
    """A paper cocktail umbrella: cocktail stick, bamboo ribs and a printed canopy."""
    x, y, z = at
    stick = material("rawwood")
    ribs, radius, drop = 16, 1.5, 0.42
    tube([(x, y, z), (x + 0.02, y, z + 1.3), (x, y, z + 2.75)], 0.035, stick)
    colours = [material("paper_coral", (0.78, 0.16, 0.09), 0.8), material("paper_cream", (0.86, 0.74, 0.5), 0.8)]
    top = Vector((x, y, z + 2.62))
    for k in range(ribs):
        a, b = k / ribs * math.tau, (k + 1) / ribs * math.tau
        bm = bmesh.new()
        grid = []
        for i in range(7):
            r = 0.05 + (radius - 0.05) * i / 6
            line = []
            for j in range(5):
                t = a + (b - a) * j / 4
                fold = -0.05 * math.sin(j / 4 * math.pi) * i / 6
                line.append(bm.verts.new(top + Vector((r * math.cos(t), r * math.sin(t), -drop * (r / radius) ** 1.15 + fold))))
            grid.append(line)
        for i in range(6):
            for j in range(4):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        mesh = bpy.data.meshes.new("paper")
        bm.to_mesh(mesh)
        bm.free()
        sheet = _link("paper", mesh, Matrix(), colours[k % 2], 180)
        sheet.modifiers.new("thick", "SOLIDIFY").thickness = 0.012
        out = Vector((math.cos(a), math.sin(a), 0))
        tube([top + Vector((0, 0, -0.05)), top + out * radius * 0.55 + Vector((0, 0, -drop * 0.55 - 0.03)), top + out * radius * 0.98 + Vector((0, 0, -drop - 0.02))], 0.013, stick, resolution=2)
        tube([(x, y, z + 1.75), tuple(top + out * radius * 0.55 + Vector((0, 0, -drop * 0.55 - 0.04)))], 0.011, stick, resolution=2, smooth_path=False)
    cylinder(0.07, 0.12, (x, y, z + 1.72), stick)
    sphere(0.06, (x, y, z + 2.72), colours[0], segments=16)


def sugar(at, turn, seed):
    cube = box((0.36, 0.36, 0.33), at, material("sugar", (0.88, 0.87, 0.84), 0.75), rot=(0, 0, turn), bevel=0.035, segments=3)
    modifier = cube.modifiers.new("cut", "SUBSURF")
    modifier.subdivision_type = "SIMPLE"
    modifier.levels = modifier.render_levels = 4
    texture = bpy.data.textures.new(f"grain{seed}", "CLOUDS")
    texture.noise_scale = 0.05
    grain = cube.modifiers.new("grain", "DISPLACE")
    grain.texture, grain.strength = texture, 0.007


def terrace():
    tea_mat = material("tea", (0.20, 0.055, 0.012), 0.04)
    cap = material("capgold", (0.72, 0.52, 0.2), 0.3, 1)
    cork = material("cork", scan="cork", tile=0.5)
    paper = material("rawwood")

    # Teapot, cup, sugar
    scanned("tea_set_01", (18.4, -7.0, 0), (0, 0, 0), SCALE, only=["teapot"])
    saucer_at = Vector((12.55, 4.35, 0))
    for only, offset in ((["saucer_circular_04"], (0.1535, 0.1885, 0)), (["cup_small_01"], (0.1535, -0.0615, -0.006))):
        turn = Matrix.Rotation(math.radians(200), 3, "Z")
        scanned("tea_set_01", saucer_at - turn @ Vector(offset) * SCALE, (0, 0, 200), SCALE, only=only)
    cylinder(1.02, 0.02, saucer_at + Vector((0, 0, 1.28)), tea_mat, segments=64, bevel=0)
    collider(saucer_at.x - 1.65, saucer_at.y - 1.65, saucer_at.x + 1.65, saucer_at.y + 1.65)
    for k, (dx, dy, turn) in enumerate(((0, 0, 12), (0.4, 0.05, -8), (0.16, 0.4, 40), (0.2, 0.18, 22))):
        sugar((9.0 + dx, -3.55 + dy, 0.165 + 0.33 * (k == 3)), turn, k)
    collider(8.75, -3.85, 9.7, -2.9)

    # Croissant on its plate
    turn = Matrix.Rotation(math.radians(0), 3, "Z")
    plate_at = Vector((11.0, 9.4, 0))
    scanned("tea_set_01", plate_at - turn @ Vector((-0.0965, 0.1885, 0)) * SCALE, (0, 0, 0), SCALE, only=["plate_large_circular_03"])
    scanned("croissant", plate_at + Vector((0, 0.1, 0.22)), (0, 0, 62), SCALE * 0.92)
    collider(WALL, 7.0, EDGE, 13)
    scanned("lemon", (9.6, 13.2, 0.75), (90, 0, 25), SCALE)
    scanned("food_apple_01", (12.2, 14.0, 0), (0, 0, 60), SCALE)
    scanned("pot_enamel_01", (11.2, 19.5, 0), (0, 0, 20), SCALE)
    scanned("ceramic_vase_01", (9.9, -14.2, 0), (0, 0, 0), SCALE * 0.8)
    scanned("russian_food_cans_01", (11.4, -18.5, 0), (0, 0, -75), SCALE)
    crumbs((11.2, 5.9), 1.5, 90, 1)
    crumbs((10.6, 1.0), 1.7, 60, 2)
    crumbs((9.0, 0.2), 0.7, 26, 3)

    # The trap, politely avoided
    scanned("mousetrap", (12.9, -2.75, 0), (0, 0, -68), SCALE * 0.92)
    collider(11.6, -3.6, EDGE, -1.95)

    # A table for two under a cocktail umbrella
    spot = Vector((9.55, 3.0, 0))
    cylinder(0.27, 0.78, spot + Vector((0, 0, 0.39)), cork, bevel=0.03)
    bottle_cap(spot + Vector((0, 0, 0.76)), cap, cap)
    cylinder(0.62, 0.05, spot + Vector((0, 0, 0.955)), paper, segments=48, bevel=0.015)
    parasol(spot + Vector((0, 0, 0.9)))
    collider(spot.x - 0.5, spot.y - 0.5, spot.x + 0.5, spot.y + 0.5)
    for dx, dy in ((-0.75, 0.75), (0.65, -0.95)):
        cylinder(0.25, 0.46, spot + Vector((dx, dy, 0.23)), cork, bevel=0.03)
        collider(spot.x + dx - 0.22, spot.y + dy - 0.22, spot.x + dx + 0.22, spot.y + dy + 0.22)
    berry = material("blueberry", (0.035, 0.045, 0.13), 0.55)
    for k, (dx, dy) in enumerate(((0.2, 0.12), (-0.12, 0.26), (-0.2, -0.1))):
        lathe([(0, 0), (0.08, 0.012), (0.13, 0.07), (0.135, 0.13), (0.10, 0.2), (0.06, 0.225), (0.055, 0.245), (0.035, 0.215), (0, 0.205)], spot + Vector((dx, dy, 0.98)), berry, rot=(12 * k, 20 - 15 * k, 0), scale=0.95)


def limits():
    collider(WALL - 0.75, HOLE - 0.03, WALL + 0.12, 14)
    collider(WALL - 0.75, -4.4, WALL + 0.12, -HOLE + 0.03)
    collider(EDGE - 0.9, -4.4, EDGE + 1, 14)
    collider(WALL, -4.4, EDGE, -4.15)


def build(proxy=False):
    before = set(bpy.data.objects)
    wall_front(), tiles(), ledge(), terrace()
    if proxy:
        for index, obj in enumerate(o for o in bpy.data.objects if o not in before):
            if obj.type == "MESH":
                obj["proxy"] = True
                if not obj.get("keep_uv"):
                    kitchen.project_uvs(obj, index)
                    obj["keep_uv"] = True


if __name__ == "__main__":
    reset()
    build()
    limits()
    kitchen.build(proxy=True)
    dark = material("room_proxy", (0.25, 0.16, 0.09), 1)
    for low, high in (((0, -3.6, -0.3), (WALL - 0.5, 3.6, 0)), ((0, -3.6, 3.5), (WALL - 0.5, 3.6, 3.7)), ((-0.2, -3.6, 0), (0, 3.6, 3.5)), ((0, 3.6, 0), (WALL - 0.5, 3.8, 3.5)), ((0, -3.8, 0), (WALL - 0.5, -3.6, 3.5))):
        span(*low, *high, dark, bevel=0)["proxy"] = True
    finish("shelf", root=ROOT_MATRIX, groups=("window", "sun"), views=[((8.6, 0.2, 1.64), (14, 0.9, 1.3)), ((13.2, 0.6, 1.64), (8, 0, 1.3)), ((9.0, -1.5, 1.7), (11.5, 6.5, 0.8)), ((10.0, 1.2, 1.64), (12, -6, 1.2))])
