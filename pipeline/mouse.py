"""A mouse's house inside a kitchen wall, furnished with things nobody will miss."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import kitchen
import shelf
from bake import finish
from corridor_door import join_leaf
from kitchen import SCALE, WALL
from kit import *
from kit import _link

DEPTH, HALF, HEIGHT = 7.05, 3.5, 3.45
rng = random.Random(14)
WARM = (1, 0.76, 0.50)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


reset()
lolly = material("lollywood", scan="lollywood", tile=2.6, mapping="grain")
raw = material("rawwood", scan="lollywood", tile=1.6, mapping="world")
board = material("oldpine", scan="medieval_wood", tile=3.2, mapping="grain")
beam = material("beamwood", scan="dark_wood", tile=2.4, mapping="grain")
clay = material("clay", scan="clay", tile=2.6, mapping="world", bump=1.6)
mortar = material("mortar", scan="mortar", tile=2.0, mapping="world", bump=1.6)
paper = material("rosepaper", scan="rosepaper", tile=(1.25, 1.8), mapping="world", bump=0.4)
plaster = material("plaster", scan="white_rough_plaster", tile=2.4, mapping="world", bump=1.3)
gap = material("shadowgap", (0.012, 0.009, 0.007), 0.95)
card = material("cardstock", (0.62, 0.53, 0.40), 0.9)
red = material("boxred", (0.42, 0.045, 0.03), 0.6)
label = material("matchlabel", image="matchbox", rough=0.62)
striker = material("striker", image="striker", rough=0.95, tile=0.5)
match_red = material("matchhead", (0.5, 0.035, 0.02), 0.85)
burnt = material("matchburnt", (0.015, 0.013, 0.012), 0.95)
cork = material("cork", scan="cork", tile=0.5)
steel = material("steel", (0.66, 0.67, 0.69), 0.24, 1)
brass = material("brass", (0.72, 0.5, 0.2), 0.27, 1)
copper = material("copper", (0.70, 0.34, 0.2), 0.32, 1)
silver = material("silver", (0.72, 0.71, 0.68), 0.27, 1)
foil = material("foil", (0.76, 0.76, 0.77), 0.3, 1)
wax = material("wax", (0.86, 0.80, 0.66), 0.35, coat=0.2)
linen = material("linen", scan="linen", tile=0.5)
quilt_mat = material("patchwork", scan="patchwork", tile=2.2, mapping="world")
wool = material("bluewool", scan="bluewool", tile=0.8)
teddy = material("teddy", scan="curly_teddy_natural", tile=0.9)
flame = material("oil_flame", (1, 1, 1), 0.4, glow=(1.0, 0.5, 0.16), power=24)
cable = material("fairycable", (0.02, 0.09, 0.035), 0.45)
bulbs = {
    "warm": material("fairy_warm", (1, 1, 1), 0.4, glow=(1.0, 0.56, 0.2), power=16),
    "red": material("fairy_red", (1, 1, 1), 0.4, glow=(1.0, 0.09, 0.05), power=12),
    "green": material("fairy_green", (1, 1, 1), 0.4, glow=(0.12, 0.8, 0.2), power=9),
    "blue": material("fairy_blue", (1, 1, 1), 0.4, glow=(0.12, 0.3, 1.0), power=13),
}


def match(foot, tip, spent=False, width=0.052):
    a, b = Vector(foot), Vector(tip)
    along = (b - a).normalized()
    middle, length = (a + b) / 2, (b - a).length
    turn = along.to_track_quat("X", "Z").to_euler()
    stick = box((length, width, width), middle, raw, bevel=0.004)
    stick.matrix_world = Matrix.LocRotScale(middle, turn, None)
    head = sphere(width * 0.95, (0, 0, 0), burnt if spent else match_red, segments=18)
    head.matrix_world = Matrix.LocRotScale(b - along * 0.03, turn, Vector((1.75, 1, 1)))
    return [stick, head]


def pencil(kind, foot, direction, size=1.0):
    """Stand one of the scanned pencils on `foot`, pointing along `direction`."""
    piece = scanned("stationery_supplies", (0, 0, 0), (0, 0, 0), SCALE * size, only=[kind])[0]
    bpy.context.view_layer.update()
    corners = [piece.matrix_world @ Vector(c) for c in piece.bound_box]
    low = Vector(map(min, zip(*corners)))
    high = Vector(map(max, zip(*corners)))
    base = Vector((high.x, (low.y + high.y) / 2, (low.z + high.z) / 2))
    turn = Vector((-1, 0, 0)).rotation_difference(Vector(direction)).to_matrix().to_4x4()
    piece.matrix_world = Matrix.Translation(foot) @ turn @ Matrix.Translation(-base) @ piece.matrix_world
    return piece


def frame_on(wall_y, x, z, width, height, image, name, turn=0.0):
    """A postage stamp pinned up; `wall_y` picks the side wall."""
    side = 1 if wall_y > 0 else -1
    teeth, points = 13, []
    paper_mat = material("stampedge", (0.80, 0.76, 0.66), 0.85)
    border = 0.05
    for (ax, ay), (bx, by) in zip(((-1, -1), (1, -1), (1, 1), (-1, 1)), ((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for k in range(teeth * 4):
            t = k / (teeth * 4)
            px, py = (ax + (bx - ax) * t) * (width / 2 + border), (ay + (by - ay) * t) * (height / 2 + border)
            dent = 0.018 * max(0, math.sin(t * teeth * math.tau))
            points.append((px - dent * (px / (width / 2 + border) if abs(ax - bx) < 1 else 0), py - dent * (py / (height / 2 + border) if abs(ay - by) < 1 else 0)))
    basis = Matrix.Translation((x, wall_y - side * 0.03, z)) @ Matrix(((side, 0, 0, 0), (0, 0, -side, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    plate(points, 0.012, basis, paper_mat, bevel=0.002)
    right, up, out = (basis.to_3x3() @ Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    centre = basis.translation + out * 0.009
    w, h = right * width / 2, up * height / 2
    quad((centre - w - h, centre + w - h, centre + w + h, centre - w + h), material(name, image=image, rough=0.8))


# Shell -----------------------------------------------------------------------------------------
shelf.pierced(HALF + 0.3, -0.1, HEIGHT + 0.2, shelf.gnawed(shelf.arch(0.02), 9, 0.05), DEPTH + 0.14, 0.28, plaster, 0.03)
tunnel = shelf.gnawed(shelf.arch(0.0), 5, 0.045)
bm = bmesh.new()
rows = [[bm.verts.new((DEPTH + 0.1 + (WALL - 0.2 - DEPTH) * k / 6, y, z + 0.03 * noise.noise(Vector((k * 0.9, y * 5, z * 5))))) for y, z in tunnel] for k in range(7)]
for a, b in zip(rows, rows[1:]):
    for i in range(len(tunnel) - 1):
        bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
mesh = bpy.data.meshes.new("tunnel")
bm.to_mesh(mesh)
bm.free()
throat = _link("tunnel", mesh, Matrix(), plaster, 60)
throat.modifiers.new("thick", "SOLIDIFY").thickness = 0.06
span(DEPTH - 0.1, -1.3, -0.2, WALL + 0.1, 1.3, -0.008, raw, bevel=0)

# Floor of lolly sticks
span(-0.05, -HALF, -0.2, DEPTH + 0.1, HALF, -0.05, gap, bevel=0)
width, length = 0.215, 2.5
row, y = 0, -HALF + width / 2
while y < HALF + 0.1:
    x = -1.3 + (row * 0.93) % 2.5 - 1.2
    while x < DEPTH + 0.3:
        a, b = max(x, -0.04), min(x + length - 0.01, DEPTH + 0.2)
        if b - a > 0.3:
            outline = []
            for px, py in rounded(length - 0.01, width - 0.008, 0.1, segments=5):
                outline.append((min(max(px + x + length / 2, a), b) - (a + b) / 2, py))
            clean = [p for k, p in enumerate(outline) if p != outline[k - 1]]
            tilt = Matrix.Rotation(math.radians(rng.uniform(-0.35, 0.35)), 4, "X")
            plate(clean, 0.045, Matrix.Translation(((a + b) / 2, y, -0.024 + rng.uniform(-0.004, 0.003))) @ tilt, lolly, bevel=0.007)
        x += length
    y += width
    row += 1

# Brick on the left, boards on the right, wallpaper behind
span(-0.1, HALF + 0.03, -0.1, DEPTH + 0.2, HALF + 0.2, HEIGHT + 0.1, mortar, bevel=0)
z, course = -0.55, 0
while z < HEIGHT:
    x = -2.9 + (course % 2) * 2.4
    while x < DEPTH + 0.2:
        a, b = max(x + 0.07, -0.05), min(x + 4.66, DEPTH + 0.15)
        low, high = max(z + 0.07, -0.05), min(z + 1.36, HEIGHT + 0.08)
        if b > a + 0.1 and high > low + 0.1:
            brick = span(a, HALF - 0.05, low, b, HALF + 0.12, high, clay, bevel=0.045, segments=3)
            cut = brick.modifiers.new("cut", "SUBSURF")
            cut.subdivision_type, cut.levels, cut.render_levels = "SIMPLE", 3, 3
            rough = bpy.data.textures.get("brick") or bpy.data.textures.new("brick", "CLOUDS")
            rough.noise_scale = 0.22
            lump = brick.modifiers.new("lump", "DISPLACE")
            lump.texture, lump.strength = rough, 0.05
        x += 4.73
    z += 1.43
    course += 1
z = 0.0
while z < HEIGHT:
    tall = rng.uniform(0.5, 0.68)
    span(-0.05, -HALF - 0.1, z, DEPTH + 0.15, -HALF + rng.uniform(-0.01, 0.01), min(z + tall - 0.018, HEIGHT + 0.1), board, bevel=0.018)
    z += tall
span(-0.1, -HALF - 0.2, -0.1, DEPTH + 0.2, -HALF - 0.06, HEIGHT + 0.1, gap, bevel=0)
shelf_opening = [(0.49, -0.02), (0.49, 2.12), (-0.49, 2.12), (-0.49, -0.02)]
shelf.pierced(HALF + 0.1, -0.02, HEIGHT + 0.1, shelf_opening, 0.0, 0.05, paper, 0.004)
for side in (-1, 1):
    y = 0.62
    while y < HALF:
        if side > 0 or y < HALF:
            plate(rounded(1.02, 0.2, 0.09), 0.04, shelf.facing(0.045) @ Matrix.Translation((side * (y + 0.1), 0.5, 0)) @ Matrix.Rotation(math.radians(90 + rng.uniform(-0.8, 0.8)), 4, "Z"), lolly, bevel=0.007)
        y += 0.212
collider(-0.2, 0.47, 0.12, HALF + 0.3), collider(-0.2, -HALF - 0.3, 0.12, -0.47)
collider(-0.2, HALF - 0.08, DEPTH + 1, HALF + 0.5), collider(-0.2, -HALF - 0.5, DEPTH + 1, -HALF + 0.05)
collider(DEPTH, shelf.HOLE - 0.05, WALL, HALF + 0.3), collider(DEPTH, -HALF - 0.3, WALL, -shelf.HOLE + 0.05)

# Ceiling, beams and pencil posts
span(-0.1, -HALF - 0.1, HEIGHT, DEPTH + 0.2, HALF + 0.1, HEIGHT + 0.1, gap, bevel=0)
y = -HALF
while y < HALF:
    tall = rng.uniform(0.55, 0.75)
    span(-0.05, y, HEIGHT - 0.05, DEPTH + 0.15, min(y + tall - 0.02, HALF + 0.05), HEIGHT, board, bevel=0.012)
    y += tall
for x in (1.75, 4.0, 6.25):
    span(x - 0.13, -HALF - 0.05, HEIGHT - 0.36, x + 0.13, HALF + 0.05, HEIGHT - 0.045, beam, bevel=0.03)
for x, side, kind in ((1.75, -1, "pencil_new_b"), (4.0, -1, "pencil_new_a"), (4.0, 1, "pencil_new_b"), (6.25, 1, "pencil_new_a"), (6.25, -1, "pencil_new_b")):
    pencil(kind, (x, side * (HALF - 0.16), HEIGHT - 0.36 - (4.27 if kind.endswith("a") else 3.74) + 0.02), (0, 0, 1))
for side in (-1, 1):
    pencil("pencil_used", (0.13, side * 0.6, 0.0), (0, 0, 1), 0.86)
for side in (-1, 1):
    span(-0.03, side * 0.461, 0, 0.03, side * 0.56, 2.2, raw, bevel=0.006)
span(-0.03, -0.461, 2.102, 0.03, 0.461, 2.2, raw, bevel=0.006)
pencil("pencil_old", (0.13, 1.03, 2.32), (0, -1, 0))

# Matchbox bed ---------------------------------------------------------------------------------
BED = (2.32, 2.55)
long, wide, tall = 2.75, 1.5, 0.44
x0, x1, y0, y1 = BED[0] - long / 2, BED[0] + long / 2, BED[1] - wide / 2, BED[1] + wide / 2
span(x0, y0, 0.0, x1, y1, 0.04, card, bevel=0.004)
for low, high in (((x0, y0), (x1, y0 + 0.035)), ((x0, y1 - 0.035), (x1, y1)), ((x0, y0), (x0 + 0.035, y1)), ((x1 - 0.035, y0), (x1, y1))):
    span(low[0], low[1], 0.0, high[0], high[1], tall, card, bevel=0.006)
span(x0 - 0.004, y0 - 0.006, 0.06, x1 + 0.004, y0 + 0.002, tall - 0.04, red, bevel=0.002)
span(x1 - 0.002, y0, 0.06, x1 + 0.006, y1, tall - 0.04, red, bevel=0.002)
mattress = cushion((long - 0.1, wide - 0.1, 0.34), (BED[0], BED[1], 0.42), linen, puff=0.35, seed=4)
sheet = drape(1.95, 1.36, (BED[0] + 0.33, BED[1], 0.72), [mattress], quilt_mat, frames=36, thickness=0.05, wrinkle=0.05, resolution=0.036)
cushion((0.52, 1.0, 0.24), (x0 + 0.17, BED[1], 0.80), linen, rot=(0, 50, 3), puff=0.62, seed=8)
cushion((0.4, 0.7, 0.2), (x0 + 0.54, BED[1] - 0.1, 0.735), teddy, rot=(0, 42, -5), puff=0.62, seed=9)
collider(x0 - 0.1, y0 - 0.05, x1 + 0.05, HALF)

# Its sleeve stands behind as a headboard
sx, sy = x0 - 0.13, BED[1]
span(sx - 0.18, sy - 0.8, 0.0, sx + 0.06, sy + 0.8, 2.85, red, bevel=0.012)
picture((sx + 0.063, sy, 1.44), 1.5, 2.79, (1, 0, 0), label)
span(sx - 0.17, sy - 0.806, 0.05, sx + 0.05, sy - 0.8, 2.8, striker, bevel=0)

# A chest of drawers made from little matchboxes
CHEST = (0.52, -2.55)
OPEN = 0.36


def carton(low, high, wall, mat, missing, bevel):
    """A thin-walled box without the sides named in `missing`."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    sides = {
        "bottom": (x0, y0, z0, x1, y1, z0 + wall),
        "top": (x0, y0, z1 - wall, x1, y1, z1),
        "left": (x0, y0, z0, x1, y0 + wall, z1),
        "right": (x0, y1 - wall, z0, x1, y1, z1),
        "back": (x0, y0, z0, x0 + wall, y1, z1),
        "front": (x1 - wall, y0, z0, x1, y1, z1),
    }
    for name, corners in sides.items():
        if name not in missing:
            across = name in ("back", "front")
            level = name in ("bottom", "top")
            inset = [0.0005 * (across or level), 0.0005 * across, 0 if level else 0.0005 if across else 0.001]
            a, b = Vector(corners[:3]) + Vector(inset), Vector(corners[3:]) - Vector(inset)
            span(*a, *b, mat, bevel=bevel)


for k in range(4):
    z = 0.02 + k * 0.335
    y = CHEST[1] + rng.uniform(-0.02, 0.02)
    front = CHEST[0] + 0.34 + (OPEN if k == 2 else 0)
    carton((CHEST[0] - 0.36, y - 0.6, z), (CHEST[0] + 0.3, y + 0.6, z + 0.325), 0.02, red, ("front",), 0.004)
    carton((front - 0.64, y - 0.572, z + 0.023), (front, y + 0.572, z + 0.292), 0.018, card, ("top",), 0.004)
    sphere(0.045, (front + 0.04, y, z + 0.165), [material("bead_blue", (0.05, 0.16, 0.36), 0.12, coat=0.5), brass][k % 2], segments=20)
collider(CHEST[0] - 0.4, CHEST[1] - 0.65, CHEST[0] + 0.42 + OPEN, CHEST[1] + 0.65)
top = 1.36


def thimble(at, rot=(0, 0, 0), size=1.0, mat=silver):
    profile = [(0.275, 0), (0.295, 0.012), (0.295, 0.035), (0.272, 0.05), (0.262, 0.09), (0.258, 0.1), (0.225, 0.40), (0.19, 0.465), (0.11, 0.50), (0, 0.505)]
    inner = [(0.0, 0.485), (0.1, 0.48), (0.17, 0.45), (0.205, 0.39), (0.245, 0.08), (0.262, 0.0), (0.275, 0)]
    frame = place(at, rot, size)
    made = [lathe(inner + profile, (0, 0, 0), mat, segments=64, smooth=40)]
    dents = []
    for ring in range(9):
        z = 0.13 + ring * 0.034
        radius = 0.255 - (z - 0.1) * 0.108
        for k in range(34):
            t = (k + 0.5 * (ring % 2)) / 34 * math.tau
            dents.append((radius * math.cos(t), radius * math.sin(t), z))
    made.append(studs(dents, lambda p: (p.x, p.y, 0.02), 0.0115, material("thimbledent", (0.25, 0.24, 0.22), 0.45, 1), height=0.18, sides=8))
    for obj in made:
        obj.matrix_world = frame @ obj.matrix_world
    return made


thimble((CHEST[0] - 0.05, CHEST[1] + 0.3, top + 0.4), (180, 0, 0), 0.8, brass)
for k in range(7):
    t = k * 2.4
    base = Vector((CHEST[0] - 0.05 + 0.08 * math.cos(t), CHEST[1] + 0.3 + 0.08 * math.sin(t), top + 0.1))
    tip = base + Vector((0.22 * math.cos(t), 0.22 * math.sin(t), rng.uniform(0.6, 0.85)))
    stem = tube([base, base.lerp(tip, 0.5) + Vector((0, 0, 0.05)), tip], 0.007, material("stem", (0.12, 0.2, 0.05), 0.7), resolution=2)
    petal = material("petal", (0.80, 0.76, 0.88) if k % 2 else (0.88, 0.8, 0.5), 0.7)
    for j in range(7):
        a = j / 7 * math.tau
        sphere(0.032, tip + Vector((0.042 * math.cos(a), 0.042 * math.sin(a), 0.004)), petal, scale=(1, 1, 0.35), segments=10)
    sphere(0.026, tip + Vector((0, 0, 0.01)), material("pollen", (0.75, 0.42, 0.05), 0.8), segments=10)
watch = scanned("pocket_watch", (0.085, -1.55, 2.02), (0, 0, 90), SCALE * 0.98, only=["frame", "button", "ring"])
case = next(o for o in watch if "frame" in o.name)
select_only(case)
known = set(bpy.data.objects)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.separate(type="MATERIAL")
bpy.ops.object.mode_set(mode="OBJECT")
for piece in [case, *(set(bpy.data.objects) - known)]:
    used = piece.data.materials[piece.data.polygons[0].material_index]
    piece.data.materials.clear()
    if "glass" in used.name:
        used.name = "glass_watch"
    piece.data.materials.append(used)
    for face in piece.data.polygons:
        face.material_index = 0
cylinder(0.02, 0.12, (0.05, -1.55, 2.98), steel, rot=(0, 90, 0))


def watch_hand(kind, tip, name):
    """Turn a hand of the scanned watch to twelve o'clock about its own arbor."""
    piece = scanned("pocket_watch", (0, 0, 0), (0, 0, 90), SCALE * 0.98, only=[kind])[0]
    bpy.context.view_layer.update()
    upright = Matrix.Rotation(math.atan2(tip[0], tip[1]), 4, "X")
    piece.matrix_world = Matrix.Translation((0.085, -1.55, 2.02)) @ upright @ piece.matrix_world
    piece.name = name
    select_only(piece)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.scene.cursor.location = (0.085, -1.55, 2.02)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    return piece


# Tea-light hearth, matchstick logs, mantel ruler ---------------------------------------------------------
HEARTH = (3.0, -2.72)
span(HEARTH[0] - 0.75, HEARTH[1] - 0.68, 0.0, HEARTH[0] + 0.75, HEARTH[1] + 0.62, 0.05, silver, bevel=0.02)
rim = []
for k in range(100):
    rim.append(0.42 + 0.006 * math.sin(k / 100 * math.tau * 25))
lathe([(0, 0.055), (0.41, 0.055), (0.425, 0.07), (0.43, 0.36), (0.448, 0.375), (0.44, 0.38), (0.42, 0.366), (0.415, 0.1), (0, 0.1)], (*HEARTH, 0), foil, segments=100)
lathe([(0, 0.262), (0.06, 0.262), (0.2, 0.275), (0.36, 0.286), (0.412, 0.31), (0.412, 0.2)], (*HEARTH, 0), wax, segments=72, smooth=80)
tube([(HEARTH[0], HEARTH[1], 0.25), (HEARTH[0] + 0.006, HEARTH[1], 0.34), (HEARTH[0] + 0.02, HEARTH[1] + 0.01, 0.4)], 0.012, burnt)
fire = lathe([(0, 0.36), (0.035, 0.38), (0.062, 0.44), (0.06, 0.52), (0.036, 0.64), (0.012, 0.75), (0, 0.79)], (HEARTH[0] + 0.012, HEARTH[1], 0), flame, segments=24, smooth=80)
light("POINT", (HEARTH[0], HEARTH[1], 0.62), 130, (1, 0.52, 0.2), 0.07)
for k in range(9):
    layer, slot = divmod(k, 4) if k < 8 else (2, 1)
    x = 4.25 + slot * 0.075 + layer * 0.035
    match((x, -3.3 + rng.uniform(-0.03, 0.03), 0.03 + layer * 0.053), (x + rng.uniform(-0.02, 0.02), -2.34 + rng.uniform(-0.03, 0.03), 0.03 + layer * 0.053), k == 8)
collider(4.2, -HALF, 4.56, -2.28)
collider(HEARTH[0] - 0.72, -HALF, HEARTH[0] + 0.72, HEARTH[1] + 0.58)
for x in (1.62, 4.38):
    cylinder(0.03, 0.34, (x, -HALF + 0.17, 1.86), steel, rot=(90, 0, 0))
rule = material("ruler", image="ruler", rough=0.3)
span(-0.02 + 1.2, -HALF + 0.02, 1.9, 5.6, -HALF + 0.5, 1.955, raw, bevel=0.006)
quad([(1.2, -HALF + 0.02, 1.9565), (5.6, -HALF + 0.02, 1.9565), (5.6, -HALF + 0.5, 1.9565), (1.2, -HALF + 0.5, 1.9565)], rule)
front = quad([(5.6, -HALF + 0.503, 1.9), (1.2, -HALF + 0.503, 1.9), (1.2, -HALF + 0.503, 1.955), (5.6, -HALF + 0.503, 1.955)], raw)
for piece, x, y0_, turn in (("piece_knight_white_01", 1.7, -0.33, 60), ("piece_rook_black_01", 5.2, -0.33, 0)):
    parts = scanned("chess_set", (0, 0, 0), (0, 0, 0), SCALE * 0.62, only=[piece])
    bpy.context.view_layer.update()
    for part in parts:
        corners = [part.matrix_world @ Vector(c) for c in part.bound_box]
        low, high = Vector(map(min, zip(*corners))), Vector(map(max, zip(*corners)))
        part.matrix_world = Matrix.Translation((x, -HALF + 0.27, 1.957)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)) @ part.matrix_world


def coins(at, count, seed=0):
    dice = random.Random(seed)
    for k in range(count):
        mat = [copper, silver, brass, copper][dice.randrange(4)]
        r = 0.24 if mat != copper else 0.22
        lathe([(0, 0.012), (r * 0.86, 0.012), (r * 0.9, 0.003), (r, 0.003), (r + 0.003, 0.006), (r + 0.003, 0.034), (r, 0.037), (r * 0.9, 0.037), (r * 0.86, 0.028), (0, 0.028)], (at[0] + dice.uniform(-0.02, 0.02), at[1] + dice.uniform(-0.02, 0.02), at[2] + k * 0.0375), mat, segments=72)


def marble(at, radius, tint, name):
    sphere(radius, at, material(name, tint, 0.03, coat=1), segments=40)


coins((2.45, -HALF + 0.27, 1.957), 6, 2)
marble((2.95, -HALF + 0.25, 2.1), 0.14, (0.03, 0.18, 0.12), "marble_green")
marble((3.25, -HALF + 0.3, 2.06), 0.1, (0.35, 0.09, 0.02), "marble_amber")
thimble((4.6, -HALF + 0.27, 1.957), size=0.9)
scanned("lambis_shell", (3.85, -HALF + 0.28, 1.96), (0, 0, 80), 1.7)

# Playing card and postcard, stamps
frame = Matrix.Translation((5.32, -HALF + 0.27, 0.905)) @ Matrix.Rotation(math.radians(104), 4, "X")
scan_card = plate(rounded(1.3, 1.82, 0.08, segments=8), 0.012, frame, material("cardedge", (0.80, 0.78, 0.72), 0.5), bevel=0.003)
scan_card.matrix_world = frame
out = frame.to_3x3() @ Vector((0, 0, 1))
flip = 1 if out.y > 0 else -1
print_edge = rounded(1.296, 1.816, 0.078, segments=8)[::flip]
printed = [tuple(frame @ Vector((x, y, flip * 0.0066))) for x, y in print_edge]
mesh_object("ace", printed, [tuple(range(len(printed)))], [(0.5 + flip * x / 1.3, 0.5 + y / 1.82) for x, y in print_edge], material("playingcard", image="playingcard", rough=0.35))
for k, (x, z, turn) in enumerate(((2.35, 2.72, 2), (3.2, 2.66, -3), (4.75, 2.70, 1.5))):
    frame_on(-HALF, x, z, 0.5, 0.6, f"stamp{k}", f"stamp{k}", turn)
cards = scanned("postcard_set_01", (0, 0, 0), (0, 0, 0), SCALE * 0.78, only=["postcard_02"])
bpy.context.view_layer.update()
for obj in cards:
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    middle = (Vector(map(min, zip(*corners))) + Vector(map(max, zip(*corners)))) / 2
    obj.matrix_world = Matrix.Translation((5.35, HALF - 0.085, 1.95)) @ Matrix.Rotation(math.radians(-2.5), 4, "Y") @ Matrix.Translation(-middle) @ obj.matrix_world
for x in (4.1, 6.6):
    cylinder(0.05, 0.03, (x, HALF - 0.11, 2.72 + 0.1 * (x < 5)), brass, rot=(90, 0, 0))
frame_on(HALF - 0.05, 2.55, 1.9, 0.62, 0.74, "stamp3", "stamp3", -4)

# Cotton-reel table and its odd stools ---------------------------------------------------------------------
TABLE = (4.75, -0.35)
thread = material("thread", (0.62, 0.07, 0.05), 0.6)
lathe([(0, 0), (0.52, 0), (0.55, 0.03), (0.55, 0.09), (0.5, 0.13), (0.36, 0.17), (0.36, 0.62), (0.5, 0.66), (0.56, 0.7), (0.56, 0.755), (0.53, 0.78), (0.13, 0.78), (0.12, 0.76), (0.12, 0.6), (0, 0.6)], (*TABLE, 0), raw, segments=72)
turns = [(0.36, 0.165)]
for k in range(34):
    z, bulge = 0.17 + k * 0.0133, 0.445 + 0.012 * math.sin(k * 0.9)
    turns += [(bulge - 0.004, z), (bulge + 0.002, z + 0.004), (bulge + 0.002, z + 0.0085), (bulge - 0.004, z + 0.0125)]
lathe(turns + [(0.36, 0.625)], (*TABLE, 0), thread, segments=72, smooth=70)
tube([(TABLE[0] + 0.44, TABLE[1] - 0.05, 0.3), (TABLE[0] + 0.56, TABLE[1] - 0.2, 0.1), (TABLE[0] + 0.6, TABLE[1] - 0.45, 0.012), (TABLE[0] + 0.9, TABLE[1] - 0.6, 0.012), (TABLE[0] + 0.85, TABLE[1] - 0.95, 0.012), (TABLE[0] + 1.25, TABLE[1] - 1.05, 0.012)], 0.0085, thread, resolution=2)
collider(TABLE[0] - 0.46, TABLE[1] - 0.46, TABLE[0] + 0.46, TABLE[1] + 0.46)


def button(at, radius, mat, rot=(0, 0, 0), thick=0.05):
    r, t = radius, thick
    disc = lathe([(0, 0), (r * 0.93, 0), (r, t * 0.4), (r * 0.99, t * 0.8), (r * 0.9, t), (r * 0.8, t * 0.92), (r * 0.72, t * 0.62), (0, t * 0.62)], at, mat, rot, segments=64)
    frame = place(at, rot)
    for sx_, sy_ in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        hole = cylinder(r * 0.09, 0.004, (0, 0, 0), gap, segments=18, bevel=0)
        hole.matrix_world = frame @ Matrix.Translation((sx_ * r * 0.2, sy_ * r * 0.2, t * 0.625))
    return disc


pearl = material("pearl", (0.80, 0.77, 0.71), 0.16, coat=0.6)
button((TABLE[0] - 0.12, TABLE[1] + 0.08, 0.78), 0.3, pearl)
cheese = material("cheese", (0.86, 0.52, 0.10), 0.42)
wedge = plate([(0, 0), (0.44, -0.1), (0.46, 0.0), (0.44, 0.1)], 0.2, Matrix.Translation((TABLE[0] - 0.33, TABLE[1] + 0.06, 0.915)) @ Matrix.Rotation(math.radians(24), 4, "Z"), cheese, bevel=0.012)
for at, r in (((0.28, 0.075, 0.03), 0.04), ((0.36, -0.09, -0.02), 0.045), ((0.2, -0.05, 0.03), 0.032), ((0.46, 0.0, 0.05), 0.045), ((0.3, 0.0, 0.1), 0.05), ((0.44, 0.06, -0.05), 0.03), ((0.14, 0.03, 0.1), 0.028)):
    ball = sphere(r, (0, 0, 0), cheese, segments=20)
    ball.matrix_world = wedge.matrix_world @ Matrix.Translation(at)
    cutter = wedge.modifiers.new("hole", "BOOLEAN")
    cutter.object, cutter.operation, cutter.solver = ball, "DIFFERENCE", "EXACT"
    ball["proxy"] = True
bpy.context.view_layer.update()
carved = bpy.data.meshes.new_from_object(wedge.evaluated_get(bpy.context.evaluated_depsgraph_get()))
wedge.modifiers.clear()
wedge.data = carved
for ball in [o for o in bpy.data.objects if o.get("proxy")]:
    bpy.data.objects.remove(ball)
thimble((TABLE[0] + 0.32, TABLE[1] - 0.22, 0.98), (180, 0, 30), 0.4)
lathe([(0, 0), (0.05, 0.01), (0.085, 0.05), (0.075, 0.10), (0.03, 0.15), (0, 0.17)], (TABLE[0] + 0.26, TABLE[1] + 0.26, 0.80), material("hazelnut", (0.36, 0.17, 0.06), 0.4), rot=(75, 0, 40), segments=32, smooth=80)

cylinder(0.27, 0.5, (TABLE[0] - 0.2, TABLE[1] + 1.02, 0.25), cork, bevel=0.03)
ivory = material("ivory", (0.80, 0.76, 0.66), 0.22, coat=0.3)
die = Vector((TABLE[0] - 0.95, TABLE[1] - 0.35, 0.215))
box((0.42, 0.42, 0.42), die, ivory, rot=(0, 0, 18), bevel=0.055, segments=4)
spin = Matrix.Rotation(math.radians(18), 3, "Z")
faces = {(0, 0, 1): [(-1, -1), (1, 1), (0, 0)], (1, 0, 0): [(-1, -1), (-1, 1), (1, -1), (1, 1)], (-1, 0, 0): [(-1, 1), (1, -1), (0, 0)], (0, 1, 0): [(0, 0)], (0, -1, 0): [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
for normal, spots in faces.items():
    n = Vector(normal)
    u = Vector((0, 0, 1)) if not normal[2] else Vector((1, 0, 0))
    v = n.cross(u)
    studs([die + spin @ (n * 0.2095 + u * a * 0.105 + v * b * 0.105) for a, b in spots], tuple(spin @ n), 0.036, gap, height=0.06, sides=18)
collider(die.x - 0.2, die.y - 0.2, die.x + 0.2, die.y + 0.2)
collider(TABLE[0] - 0.42, TABLE[1] + 0.8, TABLE[0] + 0.02, TABLE[1] + 1.24)

# A crocheted coaster for a rug
rings = [(0, 0.012)]
for k in range(26):
    r = 0.03 + k * 0.05
    rings += [(r + 0.006, 0.012), (r + 0.016, 0.026), (r + 0.034, 0.026), (r + 0.044, 0.012)]
chop(lathe(rings + [(1.36, 0.004)], (TABLE[0] - 0.15, TABLE[1] + 0.05, 0.004), wool, segments=110, smooth=60), (TABLE[0] - 0.15, TABLE[1] + 0.05, 0), (0, 0, 1), 6)
fringe = [(TABLE[0] - 0.15 + 1.36 * math.cos(k / 60 * math.tau), TABLE[1] + 0.05 + 1.36 * math.sin(k / 60 * math.tau), 0.012) for k in range(60)]
for k, point in enumerate(fringe):
    a = k / 60 * math.tau
    tube([point, (point[0] + 0.09 * math.cos(a + 0.2), point[1] + 0.09 * math.sin(a + 0.2), 0.012)], 0.011, linen, resolution=1, smooth_path=False)

# A walnut-shell armchair
def walnut(at, rot):
    bm = bmesh.new()
    grid = []
    for i in range(29):
        v = i / 28 * math.pi / 2
        line = []
        for j in range(72):
            u = j / 72 * math.tau
            out = Vector((math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), -math.cos(v)))
            crease = noise.noise(out * 3.1) + 0.6 * abs(noise.noise(out * 6.3)) - 0.35 * abs(noise.noise(out * 12))
            r = 1 + 0.055 * crease + (0.05 if v > 1.45 else 0)
            line.append(bm.verts.new(Vector((out.x * 0.62, out.y * 0.52, out.z * 0.5)) * r))
        grid.append(line)
    for a, b in zip(grid, grid[1:]):
        for j in range(72):
            bm.faces.new((a[j], b[j], b[(j + 1) % 72], a[(j + 1) % 72]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    mesh = bpy.data.meshes.new("walnut")
    bm.to_mesh(mesh)
    bm.free()
    shell_ = _link("walnut", mesh, place(at, rot), material("walnutshell", scan="lollywood", tile=1.0, bump=1.5), 180)
    thick = shell_.modifiers.new("thick", "SOLIDIFY")
    thick.thickness, thick.offset = 0.05, 1
    return shell_


NUT = (5.95, 1.95)
walnut((*NUT, 0.55), (0, -34, 60))
cushion((0.8, 0.72, 0.24), (NUT[0] - 0.04, NUT[1] - 0.07, 0.36), wool, rot=(0, 0, 60), puff=0.6, seed=12)
cushion((0.6, 0.5, 0.2), (NUT[0] + 0.14, NUT[1] + 0.25, 0.68), quilt_mat, rot=(0, -62, 60), puff=0.6, seed=13)
collider(NUT[0] - 0.5, NUT[1] - 0.5, NUT[0] + 0.6, NUT[1] + 0.6)

# Safety-pin coat hook with a scarf, needle and thread, a ladder of matches
def safety_pin(centre, size):
    x, z = centre
    y = HALF - 0.1
    points = [(x - size, y, z + 0.02), (x - size * 0.2, y, z + 0.02), (x + size * 0.86, y, z + 0.04), (x + size, y, z + 0.0), (x + size * 0.93, y, z - 0.1), (x + size * 0.82, y, z - 0.03), (x + size * 0.4, y, z - 0.12), (x - size * 0.95, y, z - 0.13)]
    tube(points, 0.018, steel)
    cushion((0.2, 0.06, 0.24), (x - size, y, z - 0.055), steel, puff=0.3, wrinkle=0, resolution=8)


safety_pin((3.55, 2.55), 0.34)
for k in range(2):
    ladder_x = 6.55 + k * 0.42
    match((ladder_x, 3.02, 0.02), (ladder_x - 0.03, 3.36, 2.35), width=0.06)
for k in range(8):
    t = 0.1 + k * 0.105
    match((6.45, 3.02 + 0.34 * t, 0.05 + 2.3 * t), (7.08, 3.02 + 0.34 * t, 0.05 + 2.3 * t), width=0.04)
collider(6.4, 2.95, DEPTH, HALF)

# Fairy lights swagged from beam to beam -------------------------------------------------------------------
cycle = ["warm", "warm", "red", "warm", "warm", "green", "warm", "warm", "blue", "warm"]


def swag(a, b, sag, count, offset=0):
    a, b = Vector(a), Vector(b)
    path = [a.lerp(b, k / 24) - Vector((0, 0, sag * 4 * (k / 24) * (1 - k / 24))) for k in range(25)]
    side = (b - a).cross(Vector((0, 0, 1))).normalized()
    for phase in (0, math.pi):
        wire = []
        for k in range(121):
            t = k / 120
            point = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
            wire.append(point + side * 0.014 * math.cos(t * 95 + phase) + Vector((0, 0, 0.014 * math.sin(t * 95 + phase))))
        tube(wire, 0.0115, cable, resolution=2, smooth_path=False)
    for k in range(count):
        t = (k + 0.5) / count
        hang = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        colour = cycle[(k + offset) % len(cycle)]
        tilt = (rng.uniform(-16, 16), rng.uniform(-16, 16), 0)
        lathe([(0, 0.01), (0.034, 0.01), (0.036, -0.06), (0.03, -0.075), (0, -0.075)], hang, cable, rot=tilt, segments=16)
        lathe([(0.028, -0.07), (0.05, -0.105), (0.054, -0.14), (0.04, -0.2), (0.016, -0.255), (0, -0.265)], hang, bulbs[colour], rot=tilt, segments=18, smooth=80)
        if colour == "warm":
            light("POINT", hang + Vector((0, 0, -0.34)), 2.3, WARM, 0.05)


hook = HEIGHT - 0.36
for index, (a, b) in enumerate((((1.75, -3.3, hook), (1.75, 0.2, hook)), ((1.75, 0.2, hook), (4.0, 3.2, hook)), ((4.0, -3.2, hook), (4.0, 0.1, hook)), ((4.0, 0.1, hook), (6.25, 3.2, hook)), ((6.25, -3.2, hook), (6.25, 0.4, hook)), ((1.75, 0.2, hook), (4.0, -3.2, hook)))):
    swag(a, b, 0.42 + 0.06 * (index % 2), 7 + index % 3, index * 3)
for x, y in ((1.75, 0.2), (4.0, 0.1), (1.75, -3.3), (4.0, 3.2), (4.0, -3.2), (6.25, 3.2), (6.25, -3.2), (6.25, 0.4)):
    tube([(x, y, hook + 0.06), (x, y, hook - 0.01), (x + 0.04, y, hook - 0.04), (x + 0.06, y, hook)], 0.012, steel, resolution=2)

# Lolly-stick door ------------------------------------------------------------------------------------------
before = set(bpy.data.objects)
for k in range(4):
    y = -0.342 + k * 0.228
    plate(rounded(2.09, 0.224, 0.09), 0.034, shelf.facing(-0.022) @ Matrix.Translation((y, 1.052, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), lolly, bevel=0.006)
span(-0.041, -0.455, 0.008, -0.036, 0.455, 2.097, gap, bevel=0)
for z in (0.42, 1.66):
    plate(rounded(0.86, 0.17, 0.08), 0.03, shelf.facing(0.01) @ Matrix.Translation((0, z, 0)), lolly, bevel=0.006)
sphere(0.052, (0.07, 0.33, 1.03), material("bead_blue"), segments=24)
cylinder(0.014, 0.06, (0.035, 0.33, 1.03), steel, rot=(0, 90, 0))
fire.name = "tealight"
door = join_leaf([o for o in bpy.data.objects if o not in before], "door_204_inner", (0, -0.455, 0))
hands = [watch_hand("hours", (0.2, -0.309), "watch_hour"), watch_hand("minutes", (-0.435, 0.31), "watch_minute"), watch_hand("secondes", (0.271, 0.466), "watch_second")]

shelf.build(proxy=True)
kitchen.build(proxy=True)
finish(
    "mouse",
    [door, *hands, fire],
    root=shelf.ROOT_MATRIX,
    groups=("lamps", "window", "sun"),
    views=[((0.45, 0.1, 1.64), (8, 0.2, 1.4)), ((6.7, 0.2, 1.64), (0, 0.1, 1.3)), ((1.25, -1.5, 2.0), (0, -1.55, 2.0)), ((3.4, -1.2, 1.7), (1.6, 3.0, 1.0))],
)
