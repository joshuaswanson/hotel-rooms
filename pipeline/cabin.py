"""Christmas Eve in a log cabin. Doorway at the origin, three windows at +X, the hearth at +Y."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import evergreen
from bake import PREVIEW_ONLY, finish
from corridor_door import join_leaf
from evergreen import Tree, bulb, garland, hanging, light_up, save_greens, show_greens, show_tinsel, spiral, tinsel, wreath
from festive import *
from festive import FLAMES
from kit import *
from trimmings import *
from yard import drifted, yard

DEPTH, HALF, EAVE, RIDGE = 8.2, 3.8, 2.7, 4.6
SLOPE = (RIDGE - EAVE) / HALF
ROOT_PLACE = Matrix.Translation((1.35, -2, 0))

reset()
rng = random.Random(12)
timber = material("cabinlog", scan="cabinlog", tile=1.5, mapping="grain", bump=1.3)
plank = material("cabinplank", scan="cabinplank", tile=1.4, mapping="grain", bump=1.0)
boards = material("cabinfloor", scan="cabinfloor", tile=1.5, mapping="grain", bump=0.9)
chink = material("chinking", scan="mortar", tile=1.2, mapping="world")
gap = material("shadowgap", (0.02, 0.016, 0.012), 0.95)
iron = material("ironwork", (0.025, 0.024, 0.024), 0.55, 0.8)
brass = material("brass", (0.6, 0.4, 0.16), 0.3, 1)
velvet = material("redvelvet", scan="redvelvet", tile=0.6)
fur = material("whitefur", scan="whitefur", tile=0.16, bump=1.6)
tartan = material("tartan", scan="tartan", tile=0.42)
nordic = material("nordicred", scan="nordicred", tile=0.62, bump=1.3)
pine_knit = material("nordicgreen", scan="nordicgreen", tile=0.62, bump=1.3)
knit = material("creamknit", scan="creamknit", tile=0.4, bump=1.6)
cotton = material("cotton", scan="whitecotton", tile=0.35, bump=0.8)
snow = material("yard_snow", scan="freshsnow", tile=2.0, mapping="world", bump=0.5)
bark = material("firebark", scan="pine_bark", tile=0.5, mapping="grain", bump=1.4)
logend = material("logend", scan="logend")
WARM = (1, 0.7, 0.42)


def roof(across):
    return RIDGE - SLOPE * abs(across)


def log(a, b, radius, mat=None, sides=20, taper=0.0):
    """A peeled trunk: not quite straight, not quite round."""
    a, b = Vector(a), Vector(b)
    ahead = (b - a).normalized()
    side = ahead.cross(Vector((0.13, 0.2, 1))).normalized()
    up = ahead.cross(side)
    count = max(2, round((b - a).length / 0.32))
    seed = Vector((rng.uniform(0, 90), 0, 0))
    turn = rng.uniform(0, 6)
    bm = bmesh.new()
    rings = []
    for k in range(count + 1):
        s = k / count
        centre = a.lerp(b, s) + (side * noise.noise(seed + Vector((s * 2, 0, 0))) + up * noise.noise(seed + Vector((s * 2, 5, 0)))) * radius * 0.09
        ring = []
        for j in range(sides):
            angle = j / sides * math.tau + turn
            out = side * math.cos(angle) + up * math.sin(angle)
            swell = 1 + 0.045 * noise.noise(seed + Vector((s * (b - a).length * 0.9, math.cos(angle), math.sin(angle)))) - taper * s
            ring.append(bm.verts.new(centre + out * radius * swell))
        rings.append(ring)
    grain = bm.loops.layers.uv.new("UVMap")
    tile = (mat or timber)["tile"][0]
    start, girth, step = rng.random(), max(1, round(math.tau * radius / tile * 4)) / 4, (b - a).length / count / tile
    for k, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            face = bm.faces.new((lower[j], lower[(j + 1) % sides], upper[(j + 1) % sides], upper[j]))
            for loop, (i, row) in zip(face.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))):
                loop[grain].uv = (start + i / sides * girth, start * 7 + row * step)
    bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new("log")
    bm.to_mesh(mesh)
    bm.free()
    from kit import _link
    return _link("log", mesh, Matrix(), mat or timber, 50, keep_uv=True)


across = -HALF - 0.12
while across < HALF + 0.12:
    width = rng.choice((0.17, 0.2, 0.23))
    split = rng.uniform(1.6, 6.4)
    for u0, u1 in ((-0.02, split - 0.0015), (split + 0.0015, DEPTH + 0.1)):
        span(u0, across, -0.035, u1, across + width - 0.004, rng.uniform(-0.002, 0.001), boards, bevel=0.0035)
    across += width
span(0, -HALF - 0.1, -0.09, DEPTH + 0.2, HALF + 0.1, -0.06, gap, bevel=0)

PITCH, THICK = 0.222, 0.128
WINDOWS, PANES_V, WIN_Z0, WIN_Z1 = (-1.3, 0.0, 1.3), 0.4, 0.52, 2.5
WIN_V = WINDOWS[-1] + PANES_V
for side in (-1, 1):
    for k in range(13):
        z = 0.1 + k * PITCH
        log((-0.02, side * (HALF + 0.1), z), (DEPTH + 0.3, side * (HALF + 0.1), z), THICK)
    span(0, side * (HALF + 0.045), 0, DEPTH + 0.2, side * (HALF + 0.2), EAVE + 0.1, chink, bevel=0)
    collider(-0.1, side * HALF, DEPTH, side * (HALF + 0.4))
for k in range(20):
    z = 0.1 + k * PITCH
    reach = HALF + 0.12 if z < EAVE else (RIDGE + 0.1 - z) / SLOPE
    if reach < 0.15:
        continue
    for side in (-1, 1):
        if z < 2.26:
            log((-0.02, side * 0.57, z), (-0.02, side * reach, z), THICK)
        if WIN_Z0 - 0.05 < z < WIN_Z1 + 0.12:
            log((DEPTH + 0.1, side * (WIN_V + 0.05), z), (DEPTH + 0.1, side * reach, z), THICK)
    if z >= 2.26:
        log((-0.02, -reach, z), (-0.02, reach, z), THICK)
    if WIN_Z0 - 0.05 < z < WIN_Z1 + 0.12:
        for left, right in zip(WINDOWS, WINDOWS[1:]):
            log((DEPTH + 0.1, left + PANES_V + 0.05, z), (DEPTH + 0.1, right - PANES_V - 0.05, z), THICK)
    else:
        log((DEPTH + 0.1, -reach, z), (DEPTH + 0.1, reach, z), THICK)
UPRIGHT = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
gable = [(-HALF - 0.1, -0.1), (-0.56, -0.1), (-0.56, 2.2), (0.56, 2.2), (0.56, -0.1), (HALF + 0.1, -0.1), (HALF + 0.1, EAVE), (0, RIDGE + 0.04), (-HALF - 0.1, EAVE)]
plate(gable, 0.06, Matrix.Translation((0.03, 0, 0)) @ UPRIGHT, chink, bevel=0)
holes = [[(v + side * (PANES_V + 0.05), z) for side, z in ((-1, WIN_Z0 - 0.05), (1, WIN_Z0 - 0.05), (1, WIN_Z1 + 0.05), (-1, WIN_Z1 + 0.05))] for v in WINDOWS]
plate([(-HALF - 0.1, -0.1), (HALF + 0.1, -0.1), (HALF + 0.1, EAVE), (0, RIDGE + 0.04), (-HALF - 0.1, EAVE)], 0.1, Matrix.Translation((DEPTH + 0.1, 0, 0)) @ UPRIGHT, chink, holes=holes, bevel=0)
collider(-0.1, 0.49, 0.14, HALF), collider(-0.1, -HALF, 0.14, -0.49), collider(DEPTH - 0.02, -HALF, DEPTH + 0.4, HALF)

for side in (-1, 1):
    span(-0.03, side * 0.461, 0, 0.16, side * 0.575, 2.2, timber, bevel=0.01)
    span(0.115, side * 0.5755, 0, 0.165, side * 0.71, 2.3, timber, bevel=0.01)
span(-0.03, -0.4605, 2.099, 0.16, 0.4605, 2.2, timber, bevel=0.01)
span(0.1, -0.575, 2.2005, 0.158, 0.575, 2.3, timber, bevel=0.004)
span(0.115, -0.8, 2.301, 0.19, 0.8, 2.45, timber, bevel=0.014)

pitch = math.degrees(math.atan(SLOPE))
length = math.hypot(HALF + 0.2, SLOPE * (HALF + 0.2))
for side in (-1, 1):
    count = 27
    for k in range(count):
        d = (k + 0.5) / count * length
        y, z = side * d * math.cos(math.radians(pitch)), RIDGE - d * math.sin(math.radians(pitch))
        box((DEPTH + 0.3, length / count - 0.004, 0.03), (DEPTH / 2, y, z + 0.018), plank, rot=(-side * pitch, 0, 0), bevel=0.004)
    span(0, side * 0.0, 0, 0.001, side * 0.001, 0.001, gap, bevel=0)
    for u in (0.24, 2.1, 4.15, 6.2, DEPTH - 0.1):
        log((u, side * 0.02, RIDGE - 0.07), (u, side * (HALF + 0.1), roof(HALF + 0.1) - 0.07), 0.078, sides=16)
log((0.0, 0, RIDGE - 0.1), (DEPTH + 0.2, 0, RIDGE - 0.1), 0.115)
BEAMS = (2.1, 4.15, 6.2)
for u in BEAMS:
    log((u, -HALF - 0.05, EAVE + 0.02), (u, HALF + 0.05, EAVE + 0.02), 0.112)
    log((u, 0, EAVE + 0.1), (u, 0, RIDGE - 0.15), 0.075, sides=14)
    for side in (-1, 1):
        log((u, side * 0.05, EAVE + 0.55), (u, side * 1.45, roof(1.45) - 0.1), 0.052, sides=12)
black_roof = span(-0.2, -HALF - 0.6, RIDGE + 0.4, DEPTH + 0.6, HALF + 0.6, RIDGE + 0.45, gap, bevel=0)
black_roof["proxy"] = True

U = DEPTH + 0.1
COLUMNS, ROWS = 2, 3
glass = material("glass_pane", (0.9, 0.95, 1.0), 0.02, alpha=0.1)
span(U - 0.24, -WIN_V - 0.16, WIN_Z0 - 0.055, U + 0.17, WIN_V + 0.16, WIN_Z0, timber, bevel=0.012)
for w, middle in enumerate(WINDOWS):
    for side in (-1, 1):
        span(U - 0.17, middle + side * PANES_V, WIN_Z0 + 0.0005, U + 0.13, middle + side * (PANES_V + 0.11), WIN_Z1 + 0.13, timber, bevel=0.012)
    span(U - 0.17, middle - PANES_V + 0.0005, WIN_Z1, U + 0.13, middle + PANES_V - 0.0005, WIN_Z1 + 0.13, timber, bevel=0.012)
    span(U - 0.03, middle - 0.021, WIN_Z0, U + 0.03, middle + 0.021, WIN_Z1, timber, bevel=0.007)
    for c in range(COLUMNS):
        v0, v1 = (middle - PANES_V + 2 * PANES_V * (c + d) / COLUMNS for d in (0, 1))
        for r in range(ROWS):
            z = WIN_Z0 + (WIN_Z1 - WIN_Z0) * r / ROWS
            if r:
                span(U - 0.029, v0 + 0.0205, z - 0.019, U + 0.029, v1 - 0.0205, z + 0.019, timber, bevel=0.007)
                z += 0.018
            lean = rng.uniform(-1, 1)
            points = [(U + 0.028, v0 + 0.022 + (v1 - v0 - 0.044) * t, z) for t in np.linspace(0, 1, 13)]
            heap = drifted(points, 0.055, 0.04 if r else 0.075, snow, w * 14 + c * 7 + r)
            for vertex in heap.data.vertices:
                t = (vertex.co.y - v0) / (v1 - v0) * 2 - 1
                vertex.co.z = z + (vertex.co.z - z) * (0.5 + 1.1 * t * t + 0.35 * lean * t)
    picture((U + 0.004, middle, (WIN_Z0 + WIN_Z1) / 2), 2 * PANES_V, WIN_Z1 - WIN_Z0, (-1, 0, 0), glass)

S0, SV = DEPTH - 0.62, 1.72
span(S0 + 0.05, -SV, 0, DEPTH, SV, 0.36, plank, bevel=0.004)
for k in range(4):
    v0 = -SV + 0.05 + k * (2 * SV - 0.05) / 4
    span(S0 + 0.032, v0, 0.06, S0 + 0.0505, v0 + (2 * SV - 0.05) / 4 - 0.05, 0.31, timber, bevel=0.007)
    sphere(0.014, (S0 + 0.022, v0 + (2 * SV - 0.05) / 8 - 0.025, 0.2), brass, segments=16)
span(S0, -SV - 0.02, 0.36, DEPTH, SV + 0.02, 0.395, timber, bevel=0.008)
for k in range(2):
    cushion((0.58, SV - 0.02, 0.12), (S0 + 0.3, (k - 0.5) * SV, 0.448), velvet, puff=0.28, seed=60 + k, wrinkle=0.006, resolution=26)
for v, mat, turn, seed, size in ((1.46, nordic, -20, 71, 0.44), (0.97, knit, -6, 72, 0.4), (-1.46, nordic, 18, 73, 0.44), (-0.99, knit, 6, 74, 0.38)):
    pillow = cushion((size, size, 0.16), (0, 0, 0), mat, puff=0.75, seed=seed, wrinkle=0.01)
    pillow.matrix_world = Matrix.Translation((DEPTH - 0.165, v, 0.522 + size * 0.49)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-72), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
collider(S0, -SV, DEPTH, SV)

H0, H1, FACE = 3.1, 5.5, 3.22
F0, F1, FTOP = 3.72, 4.88, 0.98
stones = [material(name, scan=name, tile=0.9, mapping="local", bump=1.5) for name in ("hearthgrey", "hearthbrown", "hearthdark")]
soot = material("soot", scan="firesoot", tile=0.7, mapping="world", bump=1.2)


def stone(centre, size, mat):
    """A river stone squared off by hand."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    seed = Vector((rng.uniform(0, 80), rng.uniform(0, 80), 0))
    for vertex in bm.verts:
        p = vertex.co.copy()
        ball = p.normalized() * 1.18
        soft = p.lerp(ball, 0.34)
        lumps = 1 + 0.10 * noise.noise(p * 0.9 + seed) + 0.05 * noise.noise(p * 2.6 + seed)
        vertex.co = Vector((soft.x * size[0] / 2, soft.y * size[1] / 2, soft.z * size[2] / 2)) * lumps
    mesh = bpy.data.meshes.new("stone")
    bm.to_mesh(mesh)
    bm.free()
    from kit import _link
    return _link("stone", mesh, place(centre, (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-3, 3))), mat, 80)


def rubble(start, along, width, height, thick, skip=None):
    """Courses of uneven stones set in mortar."""
    along = Vector((*along, 0))
    z = 0.0
    while z < height:
        tall = rng.uniform(0.11, 0.2)
        x = -rng.uniform(0, 0.1)
        while x < width:
            wide = rng.uniform(0.13, 0.36) * (0.8 + tall)
            a, b = max(x, 0), min(x + wide, width)
            if b - a > 0.05 and not (skip and skip(a, b, z, z + tall)):
                centre = Vector(start) + along * (a + b) / 2 + Vector((0, 0, z + tall / 2))
                sizes = (b - a + 0.012, thick, tall + 0.01) if along.x else (thick, b - a + 0.012, tall + 0.01)
                stone(centre, sizes, rng.choices(stones, (5, 3, 2))[0])
            x += wide
        z += tall


opening = lambda a, b, z0, z1: b > F0 - H0 - 0.01 and a < F1 - H0 + 0.01 and z0 < FTOP + 0.2
rubble((H0, FACE + 0.03, 0), (1, 0), H1 - H0, 3.2, 0.13, opening)
for u in (H0 + 0.03, H1 - 0.03):
    rubble((u, FACE, 0), (0, 1), HALF - FACE + 0.05, 2.95, 0.13)
for a, b in ((H0, F0), (F1, H1)):
    span(a + 0.045, FACE + 0.045, 0, b - (0.045 if b == H1 else 0), HALF + 0.05, 3.1, chink, bevel=0)
    for k in range(5):
        edge = F0 - 0.055 if b == F0 else F1 + 0.055
        stone((edge, FACE + 0.02, 0.1 + 0.195 * k), (0.2 + 0.05 * (k % 2), 0.17, 0.2), stones[k % 3])
span(F0 - 0.01, FACE + 0.045, FTOP + 0.02, F1 + 0.01, HALF + 0.05, 3.1, chink, bevel=0)
lintel = stone(((F0 + F1) / 2, FACE + 0.01, FTOP + 0.1), (F1 - F0 + 0.44, 0.22, 0.25), stones[0])
span(F0, HALF - 0.04, 0, F1, HALF + 0.02, FTOP + 0.1, soot, bevel=0)
for u0, u1 in ((F0 - 0.01, F0 + 0.03), (F1 - 0.03, F1 + 0.01)):
    span(u0, FACE + 0.06, 0, u1, HALF, FTOP + 0.1, soot, bevel=0)
span(F0, FACE + 0.1, FTOP + 0.06, F1, HALF, FTOP + 0.1, soot, bevel=0)
x = H0 - 0.05
while x < H1 + 0.02:
    wide = min(rng.uniform(0.3, 0.55), H1 + 0.05 - x)
    if wide > 0.1:
        span(x + 0.004, 2.62, -0.01, x + wide - 0.004, HALF - 0.05, 0.085 + rng.uniform(-0.004, 0.004), stones[rng.randrange(2)], bevel=0.018, segments=3)
    x += wide
collider(H0 - 0.06, 2.62, H1 + 0.06, HALF)

MANTEL = 1.54
span(H0 - 0.14, FACE - 0.27, MANTEL - 0.15, H1 + 0.14, FACE + 0.06, MANTEL, timber, bevel=0.022, segments=3)
for u in (H0 + 0.16, H1 - 0.16):
    span(u - 0.07, FACE - 0.17, MANTEL - 0.34, u + 0.07, FACE + 0.06, MANTEL - 0.1505, timber, bevel=0.03, segments=3)

FIRE = Vector(((F0 + F1) / 2, 3.5, 0.2))
for k in range(9):
    u = F0 + 0.18 + k * (F1 - F0 - 0.36) / 8
    tube([(u, FACE + 0.12, 0.3), (u, FACE + 0.13, 0.17), (u, HALF - 0.12, 0.17), (u, HALF - 0.1, 0.26)], 0.009, iron, resolution=2)
for v in (FACE + 0.14, HALF - 0.14):
    tube([(F0 + 0.13, v, 0.165), (F1 - 0.13, v, 0.165)], 0.011, iron, resolution=2)
    for u in (F0 + 0.17, F1 - 0.17):
        tube([(u, v, 0.165), (u, v, 0.08)], 0.011, iron, resolution=2)
charred = material("charredlog", (0.02, 0.014, 0.011), 0.95)
charred["unlit"] = True
ember = material("ember", (0.05, 0.012, 0.004), 0.9, glow=(1.0, 0.2, 0.02), power=5)
ember["unlit"] = True
for a, b, r in (((-0.36, -0.07, 0.04), (0.35, -0.05, 0.05), 0.062), ((-0.33, 0.1, 0.045), (0.37, 0.09, 0.04), 0.068), ((-0.27, -0.03, 0.15), (0.3, 0.07, 0.135), 0.056), ((-0.12, 0.08, 0.235), (0.3, -0.05, 0.21), 0.046)):
    log(FIRE + Vector(a), FIRE + Vector(b), r, charred, 14)
for k in range(150):
    angle, r = rng.uniform(0, 6.3), rng.uniform(0, 1) ** 0.5
    size = rng.uniform(0.014, 0.034)
    box((size, size * 0.9, size * 0.7), (FIRE.x + 0.4 * r * math.cos(angle), FIRE.y + 0.15 * r * math.sin(angle), 0.1 + rng.uniform(0, 0.03)), ember if k % 3 else charred, rot=(rng.uniform(0, 90), rng.uniform(0, 90), rng.uniform(0, 90)), bevel=size * 0.2)
light("POINT", FIRE + Vector((0, -0.2, 0.3)), 300, (1, 0.53, 0.22), 0.13, group="fire")
light("POINT", FIRE + Vector((0.2, -0.17, 0.1)), 40, (1, 0.42, 0.13), 0.06, group="fire")
TOOLS = Vector((5.28, 2.9, 0.085))
cylinder(0.1, 0.014, TOOLS + Vector((0, 0, 0.007)), iron), cylinder(0.008, 0.68, TOOLS + Vector((0, 0, 0.35)), iron, segments=12), sphere(0.018, TOOLS + Vector((0, 0, 0.7)), brass, segments=16), torus(0.062, 0.005, TOOLS + Vector((0, 0, 0.6)), iron, segments=32, sides=6)
for k, turn in enumerate((0.4, 2.5, 4.6)):
    foot = TOOLS + Vector((0.072 * math.cos(turn), 0.072 * math.sin(turn), 0.05))
    tube([foot, foot + Vector((0, 0, 0.54))], 0.0055, iron, resolution=2), sphere(0.012, foot + Vector((0, 0, 0.55)), brass, segments=12)
    if k == 0:
        box((0.075, 0.012, 0.1), foot + Vector((0, 0, 0.04)), iron, bevel=0.004)
    elif k == 1:
        cylinder(0.035, 0.09, foot + Vector((0, 0, 0.045)), material("bristle", (0.07, 0.045, 0.025), 0.95), segments=20, top=0.022)

CENTRE = (H0 + H1) / 2
rope = [(H0 - 0.18, FACE - 0.24, MANTEL - 0.42), (H0 - 0.17, FACE - 0.25, MANTEL - 0.2), (H0 - 0.12, FACE - 0.25, MANTEL - 0.04)]
for k in range(4):
    a, b = H0 - 0.08 + k * (H1 - H0 + 0.16) / 4, H0 - 0.08 + (k + 1) * (H1 - H0 + 0.16) / 4
    rope += hanging((a, FACE - 0.3, MANTEL - 0.055), (b, FACE - 0.3, MANTEL - 0.055), 0.07, 10)
rope += [(H1 + 0.12, FACE - 0.25, MANTEL - 0.04), (H1 + 0.17, FACE - 0.25, MANTEL - 0.2), (H1 + 0.18, FACE - 0.24, MANTEL - 0.42)]
where, total = garland(rope, 0.1, seed=1, every=0.12, density=88, lit=4)
for k in range(17):
    at, _ = where(total * (k + 0.5) / 17)
    kind = ("ruby", "goldball", "matred", "silverball", "matgold", "emerald")[k % 6]
    bauble(at + Vector((0, -0.075, -0.05)), 0.026 + 0.006 * (k % 3), kind, 1)
for k in range(5):
    u = H0 + 0.12 + k * (H1 - H0 - 0.24) / 4
    if k in (0, 4):
        bow((u, FACE - 0.345, MANTEL + 0.02), 0.095, satin("red"), (0, -1, 0), (0, 0, 1), 1.3, k)
for k, mat in enumerate((nordic, knit, pine_knit, tartan, nordic)):
    stocking((H0 + 0.36 + k * 0.42, FACE - 0.37, MANTEL - 0.21), mat, size=0.41, turn=(-4, 3, -2, 5, -3)[k], seed=k)
scanned("mantel_clock_01", (CENTRE, FACE - 0.05, MANTEL), scale=1.35)
word("NOEL", (CENTRE - 0.6, FACE - 0.13, MANTEL + 0.002), 0.19, material("letterpaint", (0.82, 0.74, 0.6), 0.45))
nutcracker((CENTRE + 0.42, FACE - 0.07, MANTEL), 0.31, 8, "green"), nutcracker((CENTRE + 0.6, FACE - 0.06, MANTEL), 0.26, -6, "red")
for u, r, h in ((H0 + 0.0, 0.034, 0.19), (H0 + 0.1, 0.034, 0.13), (H1 - 0.23, 0.034, 0.12), (H1 - 0.12, 0.036, 0.2), (H1 - 0.01, 0.034, 0.15)):
    cylinder(r * 1.5, 0.008, (u, FACE - 0.07, MANTEL + 0.004), brass, segments=32), candle((u, FACE - 0.07, MANTEL + 0.008), r, h)
wreath((CENTRE, FACE - 0.09, 2.4), 0.36, (0, -1, 0), seed=4, lights=22)
bow((CENTRE, FACE - 0.2, 2.08), 0.16, satin("red"), (0, -1, 0), (0, 0, 1), 0.95, 3)
for k in range(12):
    angle = k / 12 * math.tau + 0.2
    bauble((CENTRE + 0.36 * math.cos(angle), FACE - 0.185, 2.39 + 0.36 * math.sin(angle)), 0.024 + 0.006 * (k % 2), ("ruby", "goldball", "matred")[k % 3], 1)
nutcracker((2.78, 3.22, 0), 1.12, 14, "red"), nutcracker((5.85, 3.22, 0), 1.12, -14, "green")
collider(2.6, 3.0, 2.96, HALF), collider(5.66, 3.0, 6.04, HALF)

W0, W1 = 6.2, 7.15
for u in (W0, W1):
    for v in (3.38, 3.68):
        span(u - 0.025, v - 0.025, 0, u + 0.025, v + 0.025, 1.12, timber, bevel=0.006)
    span(u - 0.02, 3.4055, 1.06, u + 0.02, 3.6545, 1.1, timber, bevel=0.005)
for v in (3.38, 3.68):
    span(W0 + 0.026, v - 0.02, 0.07, W1 - 0.026, v + 0.02, 0.11, timber, bevel=0.005)


def firewood(at, radius, reach, quarter):
    log(at, Vector(at) + Vector((0, reach, 0)), radius, bark, 14)
    for end, sign in ((0, -1), (reach, 1)):
        vertices = [Vector(at) + Vector((0, end + sign * 0.003, 0))] + [Vector(at) + Vector((radius * 0.985 * math.cos(t), end + sign * 0.002, radius * 0.985 * math.sin(t))) for t in np.linspace(0, math.tau, 21)]
        cx, cy = 0.25 + 0.5 * (quarter % 2), 0.25 + 0.5 * (quarter // 2)
        uvs = [(cx, cy)] + [(cx + 0.235 * math.cos(t), cy + 0.235 * math.sin(t)) for t in np.linspace(0, math.tau, 21)]
        order = [(0, k + 1, k) if sign < 0 else (0, k, k + 1) for k in range(1, 21)]
        mesh_object("sawn", vertices, [tuple(reversed(f)) if sign < 0 else f for f in order], uvs, logend, None)


row, z = 0, 0.17
while z < 1.0:
    u = W0 + 0.09 + (0.05 if row % 2 else 0)
    while u < W1 - 0.08:
        firewood((u, 3.31 + rng.uniform(-0.015, 0.015), z + rng.uniform(-0.004, 0.004)), 0.05 + rng.uniform(-0.006, 0.004), 0.42, rng.randrange(4))
        u += 0.104
    row, z = row + 1, z + 0.092
collider(W0 - 0.03, 3.3, W1 + 0.03, HALF)

TREE = Vector((6.55, -2.42, 0))
tree = Tree(TREE + Vector((0, 0, 0.12)), 2.82, 1.02)
log(TREE + Vector((0, 0, 0.05)), TREE + Vector((0, 0, 2.6)), 0.048, bark, 12, taper=0.75)
skirt_folds = lambda t: 0.012 * math.sin(t * 17) + 0.01 * math.sin(t * 9 + 1)
vertices, uvs, faces = [], [], []
for j in range(15):
    for i in range(97):
        angle, s = i / 96 * math.tau, j / 14
        r = 0.05 + 0.78 * s
        vertices.append(TREE + Vector((r * math.cos(angle), r * math.sin(angle), 0.014 + 0.13 * (1 - s) ** 3 + max(0, skirt_folds(angle)) * s)))
        uvs.append((r * math.cos(angle), r * math.sin(angle)))
for j in range(14):
    for i in range(96):
        a = j * 97 + i
        faces.append((a, a + 97, a + 98, a + 1))
mesh_object("skirt", vertices, faces, uvs, velvet)
chop(torus(0.83, 0.034, TREE + Vector((0, 0, 0.026)), fur, segments=120, sides=12), TREE, (0, 0, 1), 6)
tree.lights(330)
hung = random.Random(31)
kinds = ["ruby", "goldball", "matred", "matgold", "ruby", "goldball", "matred", "matgold", "goldball"]
taken = []
for k in range(1500):
    if len(taken) >= 118:
        break
    z = 2.82 * (0.12 + 0.76 * hung.random() ** 1.35)
    at = tree.surface(z, hung.uniform(0, math.tau), hung.uniform(0.0, 0.11)) - Vector((0, 0, 0.07))
    radius = hung.uniform(0.027, 0.044) * (1.12 - 0.12 * z)
    if at.x < DEPTH - 0.1 and at.y > -HALF + 0.03 and all((at - other).length > radius + size + 0.05 for other, size in taken):
        taken.append((at, radius))
        bauble(at, radius, kinds[len(taken) % len(kinds)], len(taken))
for k in range(18):
    z = 2.82 * (0.16 + 0.66 * ((k * 0.618) % 1))
    angle = k * 2.4 + 0.5
    at = tree.surface(z, angle, -0.005)
    if k % 3:
        candy_cane(at - Vector((0, 0, 0.1)), 0.17, math.degrees(angle) + 90, 6)
    else:
        gingerbread_man(Matrix.Translation(at) @ Matrix.Rotation(angle + math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"), 0.15)
for k in range(9):
    z = 2.82 * (0.24 + 0.6 * ((k * 0.382) % 1))
    angle = k * 2.05 + 1.3
    out = Vector((math.cos(angle), math.sin(angle), 0))
    bow(tree.surface(z, angle, -0.02), 0.075, satin("red" if k % 3 else "gold"), out + Vector((0, 0, 0.2)), (0, 0, 1), 1.6, k)
tree_star(TREE + Vector((0, 0, 3.1)), 0.135)
collider(TREE.x - 0.95, TREE.y - 1.3, TREE.x + 0.95, TREE.y + 0.98)

GIFTS = (
    ((-0.62, 0.5), (0.36, 0.28, 0.22), "wrapkraft", "red", 25), ((-0.14, 0.68), (0.32, 0.32, 0.3), "wrapgreen", "gold", -12), ((0.6, 0.48), (0.3, 0.3, 0.22), "wrapkraft", "green", 40),
    ((-0.72, 0.0), (0.24, 0.3, 0.26), "wrapflake", "cream", 8), ((0.74, 0.0), (0.22, 0.32, 0.2), "wrapkraft", "gold", -8), ((-0.3, -0.66), (0.36, 0.26, 0.18), "wrapgreen", "red", 0),
)
for index, ((x, y), size, wrap, tie, turn) in enumerate(GIFTS):
    present(TREE + Vector((x, y, 0.024)), size, wrap, tie, turn, seed=index)
present(TREE + Vector((-0.62, 0.5, 0.245)), (0.22, 0.18, 0.12), "wrapflake", "gold", -10, seed=21)
collider(4.8, -3.2, 5.5, -2.3)
moving = train(TREE + Vector((0, 0, 0.002)), 1.1)

B0, B1, BV, BW = 0.34, 2.46, -2.94, 1.52
for u, tall in ((B0, 1.32), (B1, 0.82)):
    for side in (-1, 1):
        log((u, BV + side * BW / 2, 0), (u, BV + side * BW / 2, tall), 0.062, sides=16)
        sphere(0.066, (u, BV + side * BW / 2, tall), timber, segments=18, scale=(1, 1, 0.45))
    for z in np.arange(0.36, tall - 0.1, 0.42 if u == B0 else 0.32):
        log((u, BV - BW / 2, z), (u, BV + BW / 2, z), 0.046, sides=14)
    for k in range(6):
        v = BV - BW / 2 + BW * (k + 1) / 7
        log((u, v, 0.36), (u, v, tall - (0.12 if u == B0 else 0.14)), 0.026, sides=10)
    log((u, BV - BW / 2, tall - 0.11), (u, BV + BW / 2, tall - 0.11), 0.05, sides=14)
for side in (-1, 1):
    log((B0, BV + side * BW / 2, 0.36), (B1, BV + side * BW / 2, 0.36), 0.052, sides=14)
mattress = box((B1 - B0 - 0.14, BW - 0.12, 0.27), ((B0 + B1) / 2, BV, 0.53), cotton, bevel=0.07, segments=5)
quilt_top = drape(1.48, BW + 0.55, (B0 + 1.29, BV, 0.75), [mattress], knit, frames=46, resolution=0.036, thickness=0.032, wrinkle=0.07, name="quilt")
drape(0.52, BW + 0.42, (B1 - 0.42, BV, 0.86), [mattress, quilt_top], tartan, frames=40, resolution=0.034, thickness=0.014, wrinkle=0.03, name="throw")
for index, (u, v, size, mat, lean, z) in enumerate(((0.19, -0.36, (0.17, 0.62, 0.46), cotton, 20, 0.88), (0.19, 0.36, (0.17, 0.62, 0.46), cotton, 22, 0.88), (0.415, -0.32, (0.16, 0.5, 0.42), velvet, 28, 0.875), (0.42, 0.3, (0.16, 0.5, 0.42), velvet, 27, 0.875), (0.635, 0.0, (0.14, 0.42, 0.3), nordic, 35, 0.835))):
    pillow = cushion((size[2], size[1], size[0]), (0, 0, 0), mat, puff=0.72, seed=index + 80, wrinkle=0.012)
    pillow.matrix_world = Matrix.Translation((B0 + u, BV + v, z)) @ Matrix.Rotation(math.radians(-90 - lean), 4, "Y")
collider(0, -HALF, B1 + 0.08, BV + BW / 2 + 0.08)
garland([(B0 + 0.03, BV - BW / 2, 1.2), (B0 + 0.06, BV - BW / 4, 1.17), (B0 + 0.06, BV, 1.21), (B0 + 0.06, BV + BW / 4, 1.17), (B0 + 0.03, BV + BW / 2, 1.2)], 0.085, seed=9, every=0.13, density=80, lit=4)

scanned("side_table_01", (0.4, -1.72, 0), (0, 0, 90))
scanned("vintage_oil_lamp", (0.36, -1.8, 0.552), scale=0.72, skip=["flame", "glass"])
lathe([(0.026, 0), (0.034, 0.03), (0.036, 0.055), (0.024, 0.105), (0.02, 0.2), (0.0185, 0.2), (0.0225, 0.105), (0.0345, 0.055)], (0.36, -1.8, 0.552 + 0.435 * 0.72), material("glass_chimney", (0.95, 0.97, 1), 0.02, alpha=0.1), segments=36)
FLAMES.append(Vector((0.36, -1.8, 0.552 + 0.47 * 0.72)))
light("POINT", (0.36, -1.8, 0.93), 20, WARM, 0.05)
cocoa((0.45, -1.56, 0.552), 40, 0.95)
collider(0.1, -2.02, 0.66, -1.42)

scanned("vintage_cabinet_01", (3.72, -3.44, 0), (0, 0, 180))
collider(2.7, -HALF, 4.76, -3.02)
garland(hanging((2.86, -3.3, 2.03), (3.72, -3.28, 2.33), -0.03, 10) + hanging((3.72, -3.28, 2.33), (4.58, -3.3, 2.03), -0.03, 10), 0.105, seed=14, every=0.13, density=78, lit=4)
bow((3.72, -3.17, 2.31), 0.13, satin("red"), (0, 1, 0), (0, 0, 1), 1.3, 1)
scanned("vintage_grandfather_clock_01", (5.06, -3.54, 0), (0, 0, 180))
collider(4.76, -HALF, 5.4, -3.3)

T0, T1, TV0, TV1, TZ = 0.72, 2.42, 3.24, 3.76, 0.8
span(T0, TV0, TZ - 0.045, T1, TV1, TZ, timber, bevel=0.01)
span(T0 + 0.06, TV0 + 0.05, TZ - 0.15, T1 - 0.06, TV1 - 0.04, TZ - 0.0455, plank, bevel=0.004)
span(T0 + 0.05, TV0 + 0.04, 0.2, T1 - 0.05, TV1 - 0.04, 0.23, plank, bevel=0.004)
for u in (T0 + 0.05, T1 - 0.12):
    for v in (TV0 + 0.03, TV1 - 0.1):
        span(u, v, 0, u + 0.07, v + 0.07, TZ - 0.0455, timber, bevel=0.008)
collider(T0, TV0, T1, HALF)
runner = [(u, v) for u, v in ((T0 + 0.1, TV0 - 0.004), (T1 - 0.1, TV0 - 0.004))]
box((T1 - T0 - 0.2, 0.36, 0.004), ((T0 + T1) / 2, TV0 + 0.178, TZ + 0.002), tartan, bevel=0.001), box((T1 - T0 - 0.2, 0.004, 0.1), ((T0 + T1) / 2, TV0 - 0.003, TZ - 0.045), tartan, bevel=0.001)
gingerbread_house((1.3, 3.5, TZ + 0.004), 8, 1.12)
light("POINT", (1.3, 3.18, TZ + 0.2), 5, WARM, 0.05)
cocoa((1.86, 3.42, TZ + 0.004), -50)
scanned("wooden_bowl_01", (2.22, 3.55, TZ + 0.004), scale=0.9)
for k in range(9):
    candy_cane((2.2 + 0.03 * math.cos(k * 0.7), 3.55 + 0.03 * math.sin(k * 0.7), TZ + 0.02), 0.2, k * 40, 12)
scanned("wicker_basket_01", (1.1, 3.5, 0.23), (0, 0, 90), 1.3), scanned("wicker_basket_02", (1.75, 3.5, 0.23), (0, 0, 80), 1.2)
apples = random.Random(5)
for k in range(9):
    scanned("food_apple_01", (1.1 + 0.05 * (k % 3 - 1) * 1.7, 3.5 + 0.06 * (k // 3 - 1) * 1.7, 0.3 + 0.012 * (k % 2)), (apples.uniform(-20, 20), 0, apples.uniform(0, 360)), 0.85)
for k in range(6):
    at = Vector((1.75 + 0.1 * (k % 3 - 1), 3.45 + 0.1 * (k // 3), 0.33))
    sphere(0.048, at, (velvet, knit, pine_knit)[k % 3], segments=24)
CARD_LINE = hanging((0.45, 3.72, 1.92), (2.62, 3.72, 1.92), 0.1, 24)
tube(CARD_LINE, 0.003, material("twine", (0.4, 0.29, 0.16), 0.9), resolution=1)
card_print = material("christmascards", image="christmascards", rough=0.55)
peg = material("peg", (0.55, 0.38, 0.2), 0.7)
for k in range(9):
    t = (k + 0.7) / 9.4
    spot = CARD_LINE[0].lerp(CARD_LINE[-1], t) - Vector((0, 0, 0.1 * 4 * t * (1 - t)))
    cell = (k * 4 + 1) % 6
    u0, v0 = cell % 3 / 3, 0.5 - cell // 3 * 0.5
    tilt = Matrix.Translation(spot + Vector((0, -0.007, 0))) @ Matrix.Rotation(math.radians(rng.uniform(-4, 4)), 4, "Y")
    card = mesh_object("card", [tilt @ Vector(p) for p in ((-0.058, 0, -0.163), (0.058, 0, -0.163), (0.058, 0, 0), (-0.058, 0, 0))], [(0, 1, 2, 3)], [(u0 + 0.002, v0 + 0.003), (u0 + 0.331, v0 + 0.003), (u0 + 0.331, v0 + 0.497), (u0 + 0.002, v0 + 0.497)], card_print, None)
    card.modifiers.new("thick", "SOLIDIFY").thickness = 0.0015
    box((0.009, 0.014, 0.045), spot + Vector((0, -0.008, -0.004)), peg, bevel=0.002)

RUG = (4.3, 1.42)
span(RUG[0] - 1.5, RUG[1] - 0.98, 0.001, RUG[0] + 1.5, RUG[1] + 0.98, 0.0145, knit, bevel=0.004, segments=2)
fringe_mat = material("rugfringe", (0.62, 0.54, 0.42), 0.95)
for side in (-1, 1):
    for k in range(98):
        v = RUG[1] - 0.965 + k * 1.93 / 97
        tube([(RUG[0] + side * 1.498, v, 0.008), (RUG[0] + side * 1.535, v + rng.uniform(-0.006, 0.006), 0.006), (RUG[0] + side * (1.56 + rng.uniform(0, 0.012)), v + rng.uniform(-0.01, 0.01), 0.004)], 0.0026, fringe_mat, resolution=0, step=2)
RUG_TOP = 0.0145
CHAIR = Vector((3.2, 1.3, RUG_TOP))
scanned("ArmChair_01", CHAIR, (0, 0, 146), 0.98)
facing = Matrix.Rotation(math.radians(146), 4, "Z")
pillow = cushion((0.4, 0.4, 0.15), (0, 0, 0), velvet, puff=0.75, seed=91, wrinkle=0.01)
pillow.matrix_world = Matrix.Translation(CHAIR) @ facing @ Matrix.Translation((0.02, 0.17, 0.665)) @ Matrix.Rotation(math.radians(66), 4, "X")
collider(CHAIR.x - 0.42, CHAIR.y - 0.42, CHAIR.x + 0.42, CHAIR.y + 0.42)
ROCKER = Vector((5.42, 1.28, RUG_TOP - 0.098))
scanned("Rockingchair_01", ROCKER, (0, 0, 212), 1.0)
facing = Matrix.Rotation(math.radians(212), 4, "Z")
pad = cushion((0.44, 0.42, 0.07), ROCKER + facing @ Vector((0, -0.04, 0.585)), tartan, rot=(-4, 0, 212), puff=0.5, seed=92)
collider(ROCKER.x - 0.4, ROCKER.y - 0.42, ROCKER.x + 0.4, ROCKER.y + 0.42)

STOOL = Vector((4.3, 1.0, RUG_TOP))
scanned("painted_wooden_stool", STOOL, (0, 0, 20), 1.0, ratio=1.0)
collider(STOOL.x - 0.21, STOOL.y - 0.21, STOOL.x + 0.21, STOOL.y + 0.21)
seat = STOOL.z + 0.581
china = material("china", (0.8, 0.77, 0.71), 0.14, coat=0.5)
PLATE = STOOL + Vector((-0.045, 0.04, 0))
lathe([(0, 0.003), (0.055, 0.003), (0.095, 0.014), (0.098, 0.017), (0.094, 0.018), (0.056, 0.008), (0, 0.007)], (PLATE.x, PLATE.y, seat), china, segments=56)
dough = material("cookiedough", scan="gingerbread", tile=0.16, bump=1.6)
chocolate = material("chocolate", (0.035, 0.014, 0.008), 0.4)
for index, (x, y, z, tilt) in enumerate(((-0.036, 0.014, 0.014, 3), (0.034, 0.022, 0.014, -2), (0.003, -0.037, 0.014, 2), (0.006, 0.008, 0.029, 9))):
    centre = Vector((PLATE.x + x, PLATE.y + y, seat + z))
    lathe([(0, -0.006), (0.031, -0.006), (0.036, -0.001), (0.032, 0.005), (0.02, 0.0075), (0, 0.008)], centre, dough, rot=(tilt, tilt, 40 * index), segments=26, smooth=80)
    for k in range(8):
        r, t = 0.026 * ((k + 0.5) / 8) ** 0.5, k * 2.4 + index
        box((0.006, 0.006, 0.006), centre + Vector((r * math.cos(t), r * math.sin(t), 0.0065)), chocolate, rot=(30 * k, 20 * k, 0), bevel=0.0015)
milk_at = (STOOL.x + 0.1, STOOL.y + 0.1, seat)
cylinder(0.0285, 0.088, (milk_at[0], milk_at[1], seat + 0.049), material("milk", (0.86, 0.84, 0.79), 0.3), segments=36, bevel=0.002)
lathe([(0, 0), (0.031, 0), (0.0325, 0.004), (0.035, 0.125), (0.0335, 0.125), (0.0305, 0.005), (0, 0.005)], milk_at, material("glass_tumbler", (0.95, 0.97, 1), 0.02, alpha=0.12), segments=40)
note = material("santaletter", image="santaletter", rough=0.85)
paper = Matrix.Translation((STOOL.x + 0.06, STOOL.y - 0.105, seat + 0.0025)) @ Matrix.Rotation(math.radians(8), 4, "Z")
quad([paper @ Vector(p) for p in ((-0.065, -0.09, 0), (0.065, -0.09, 0), (0.065, 0.09, 0), (-0.065, 0.09, 0))], note, "letter")
lathe([(0.012, 0), (0.0125, 0.02), (0.008, 0.08), (0.002, 0.125), (0, 0.127)], (STOOL.x - 0.13, STOOL.y - 0.11, seat + 0.0125), material("carrot", (0.66, 0.19, 0.03), 0.55), rot=(90, 0, -35), segments=16)

for index, u in enumerate(BEAMS):
    path = []
    for k in range(4):
        a, b = -3.5 + 1.75 * k, -3.5 + 1.75 * (k + 1)
        path += hanging((u - 0.13, a, EAVE - 0.02), (u - 0.13, b, EAVE - 0.02), 0.2, 12)
    garland(path, 0.12, seed=20 + index, every=0.17, density=62, lit=5)
    for k in range(5):
        v = -3.5 + 1.75 * k
        if abs(v) < 3.4:
            bow((u - 0.22, v, EAVE - 0.01), 0.1, satin("red"), (-1, 0, 0), (0, 0, 1), 1.3, k)
cable = material("fairycable", (0.012, 0.035, 0.016), 0.6)
for side in (-1, 1):
    run = []
    for k in range(9):
        a, b = 0.35 + k * 0.86, 0.35 + (k + 1) * 0.86
        run += hanging((a, side * (HALF - 0.05), EAVE - 0.16), (b, side * (HALF - 0.05), EAVE - 0.16), 0.07, 8)
    tube(run, 0.0035, cable, resolution=1, smooth_path=False)
    for k in range(0, len(run), 3):
        bulb(run[k] - Vector((0, side * 0.012, 0.016)), "warm", k % 9 == 0)
SWAGS = (-WIN_V - 0.12, -0.65, 0.65, WIN_V + 0.12)
window_path = [point for v0, v1 in zip(SWAGS, SWAGS[1:]) for point in hanging((U - 0.27, v0, WIN_Z1 + 0.12), (U - 0.27, v1, WIN_Z1 + 0.12), 0.11, 10)]
garland(window_path, 0.115, seed=33, every=0.13, density=76, lit=5)
for v in SWAGS:
    bow((U - 0.38, v, WIN_Z1 + 0.11), 0.13, satin("red"), (-1, 0, 0), (0, 0, 1), 1.8, 5)
for k in range(9):
    v = -WIN_V + 0.2 + k * (2 * WIN_V - 0.4) / 8
    if min(abs(v - tie) for tie in SWAGS) > 0.12:
        bauble((U - 0.36, v, WIN_Z1 + 0.0 - 0.02 * (k % 2)), 0.034, ("ruby", "goldball", "matgold")[k % 3], 1)
for u, v in ((3.1, 0.0), (5.2, 0.0)):
    hook = RIDGE - 0.2
    scanned("Lantern_01", (u, v, 2.42), (0, 0, 30), 1.7)
    tube([(u, v, hook), (u, v, 2.42 + 0.285 * 1.7)], 0.004, iron, resolution=1)
    FLAMES.append(Vector((u, v, 2.42 + 0.075 * 1.7)))
    light("POINT", (u, v, 2.42 + 0.1 * 1.7), 34, WARM, 0.04)

KISS = Vector((0.42, 0, 2.38))
tube([KISS + Vector((-0.24, 0, 0.05)), KISS + Vector((-0.1, 0, 0.12)), KISS + Vector((0, 0, 0.1)), KISS + Vector((0, 0, 0.02))], 0.006, iron, resolution=2)
leaf_mat, berry = material("mistletoe", (0.17, 0.25, 0.075), 0.5), material("mistleberry", (0.82, 0.8, 0.68), 0.25)
for k in range(26):
    angle, spread = k * 2.4, 0.05 + 0.09 * (k / 26) ** 0.5
    tip = KISS + Vector((spread * math.cos(angle), spread * math.sin(angle), -0.05 - 0.15 * ((k * 0.618) % 1)))
    tube([KISS, KISS.lerp(tip, 0.55) + Vector((0, 0, 0.02)), tip], 0.0016, leaf_mat, resolution=1)
    for side in (-1, 1):
        lance = sphere(0.026, tip + Vector((side * 0.018 * math.sin(angle), -side * 0.018 * math.cos(angle), -0.014)), leaf_mat, scale=(0.36, 0.1, 1), rot=(side * 32, 0, math.degrees(angle)), segments=12)
    if k % 2:
        sphere(0.0058, tip + Vector((0, 0, 0.002)), berry, segments=10)
bow(KISS + Vector((0.0, 0, 0.035)), 0.07, satin("red"), (1, 0, 0), (0, 0, 1), 1.1, 2)

ski = material("skiwood", scan="cabinplank", tile=0.6, mapping="grain", bump=0.6)
for index, v in enumerate((1.18, 1.31)):
    vertices, uvs, faces = [], [], []
    for k in range(41):
        t = k / 40
        z = 1.95 * t
        curl = 0.13 * max(0, (t - 0.88) / 0.12) ** 2
        wide = 0.04 * (1 - 0.18 * math.sin(math.pi * t)) * (1 if t < 0.94 else max(0.12, 1 - ((t - 0.94) / 0.06) ** 2))
        lean = 0.42 - 0.25 * t + curl
        for d, side in ((0, -1), (0, 1), (0.014, 1), (0.014, -1)):
            vertices.append((lean + d, v + side * wide, z + 0.004))
            uvs.append((side * 0.06 + d, z / 0.6))
    for k in range(40):
        for j in range(4):
            a, b = k * 4 + j, k * 4 + (j + 1) % 4
            faces.append((a, a + 4, b + 4, b))
    mesh_object("ski", vertices, faces, uvs, ski, 40)
    box((0.03, 0.075, 0.26), (0.42 - 0.25 * 0.46 + 0.026, v, 0.9), iron, rot=(0, -7, 0), bevel=0.006)
for v in (1.05, 1.44):
    tube([(0.4, v, 0.01), (0.19, v + 0.01, 1.28)], 0.0075, ski, resolution=2), torus(0.045, 0.004, (0.385, v, 0.09), iron, rot=(0, -9, 0), segments=24, sides=6), cylinder(0.013, 0.11, (0.193, v + 0.01, 1.24), material("strap", (0.12, 0.05, 0.02), 0.7), rot=(0, -9, 0), segments=14)
collider(0.1, 0.98, 0.46, 1.5)
span(0.115, 1.75, 1.6, 0.15, 3.05, 1.72, timber, bevel=0.008)
for k, mat in enumerate((nordic, None, pine_knit, None)):
    v = 1.92 + k * 0.32
    tube([(0.15, v, 1.67), (0.215, v, 1.655), (0.235, v, 1.69)], 0.007, iron, resolution=2)
    if mat:
        folds = lambda a, b: Vector((0.2 + 0.03 * math.sin(a * 9 + k) * (0.4 + b) + 0.012, v + (a - 0.5) * (0.16 + 0.05 * b), 1.69 - 0.95 * b))
        vertices = [folds(i / 24, j / 30) for j in range(31) for i in range(25)]
        scarf = mesh_object("scarf", vertices, [(j * 25 + i, j * 25 + i + 1, (j + 1) * 25 + i + 1, (j + 1) * 25 + i) for j in range(30) for i in range(24)], [(i / 24 * 0.4, -j / 30 * 1.5) for j in range(31) for i in range(25)], mat)
        scarf.modifiers.new("thick", "SOLIDIFY").thickness = 0.016
    else:
        santa = [(0.105, 0), (0.11, 0.05), (0.1, 0.1), (0.075, 0.17), (0.045, 0.25), (0.016, 0.3)]
        lathe([(r, -z) for r, z in santa] + [(0, -0.305)], (0.27, v, 1.5), velvet, rot=(180, -4, 0), segments=36, smooth=80)
        torus(0.108, 0.03, (0.27, v, 1.515), fur, segments=40, sides=12), sphere(0.033, (0.25, v, 1.815), fur, segments=20)
SLED = Matrix.Translation((7.52, 3.62, 0.0)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(-12), 4, "Y")
runner_paint = material("lacquer_red", (0.36, 0.012, 0.015), 0.28, coat=0.5)
sled = []
for side in (-1, 1):
    curve_ = [(0.0, side * 0.17, 0.02), (0.0, side * 0.17, 0.5), (0.0, side * 0.17, 0.92), (0.05, side * 0.17, 1.08), (0.14, side * 0.17, 1.13)]
    sled.append(tube(curve_, 0.011, iron, resolution=2))
    for z in (0.2, 0.55, 0.88):
        sled.append(tube([(0.0, side * 0.17, z), (0.1, side * 0.15, z)], 0.012, runner_paint, resolution=2))
for k in range(5):
    sled.append(box((0.016, 0.062, 1.0), (0.112, -0.146 + k * 0.073, 0.54), runner_paint if k % 2 == 0 else ski, bevel=0.005))
bpy.context.view_layer.update()
for part in sled:
    part.matrix_world = SLED @ part.matrix_world
collider(7.3, 3.4, 7.9, HALF)

GLOBE = Vector((DEPTH - 0.2, 0.36, 0.575))
lathe([(0, 0), (0.075, 0), (0.078, 0.008), (0.066, 0.022), (0.062, 0.045), (0.054, 0.052), (0, 0.052)], GLOBE - Vector((0, 0, 0.075)), material("globebase", (0.11, 0.035, 0.015), 0.25, coat=0.6), segments=48)
torus(0.057, 0.005, GLOBE - Vector((0, 0, 0.024)), brass, segments=48, sides=8)
box((0.2, 0.2, 0.02), GLOBE - Vector((0, 0, 0.0845)), timber, bevel=0.005)
sphere(0.075, GLOBE + Vector((0, 0, 0.034)), material("glass_globe", (0.95, 0.98, 1), 0.02, alpha=0.1), segments=44)
sphere(0.07, GLOBE + Vector((0, 0, 0.034)), material("icing", (0.86, 0.83, 0.78), 0.5), start=122, end=180, segments=40), cylinder(0.0592, 0.001, GLOBE + Vector((0, 0, -0.003)), material("icing", (0.86, 0.83, 0.78), 0.5), segments=40, bevel=0)
for x, y, s in ((-0.02, 0.022, 1.0), (0.026, 0.014, 0.8), (0.006, -0.028, 0.6)):
    for k in range(4):
        lathe([(0.017 - 0.0035 * k, 0), (0.006 - 0.0012 * k, 0.014), (0, 0.016)], GLOBE + Vector((x, y, -0.002)) + Vector((0, 0, 0.0095 * k * s)), material("piped_green", (0.05, 0.25, 0.08), 0.5), segments=12, scale=s)
box((0.022, 0.018, 0.014), GLOBE + Vector((-0.016, -0.012, 0.005)), runner_paint, bevel=0.001), plate([(-0.014, 0), (0.014, 0), (0, 0.012)], 0.022, Matrix.Translation(GLOBE + Vector((-0.016, -0.012, 0.012))) @ Matrix.Rotation(math.pi / 2, 4, "X"), material("icing", (0.86, 0.83, 0.78), 0.5), bevel=0.0005)

hang_at = lambda u, v, drop: Vector((u, v, roof(v) - 0.02 - drop))
green_velvet = material("greenvelvet", scan="greenvelvet", tile=0.6)

SOFA = (3.3, 5.3, -0.74, 0.14)
sofa(*SOFA, green_velvet, ((3.72, velvet, 16, 0.42), (4.06, knit, -8, 0.36), (4.9, velvet, -15, 0.42)))
arm_throw(5.2, -0.4, 0.06, knit)
collider(*SOFA[::2], *SOFA[1::2])
C0, C1, CV0, CV1, CZ = 3.36, 5.24, -1.08, -0.765, 0.76
span(C0, CV0, CZ - 0.04, C1, CV1, CZ, timber, bevel=0.008)
span(C0 + 0.04, CV0 + 0.03, 0.2, C1 - 0.04, CV1 - 0.03, 0.23, plank, bevel=0.004)
for u in (C0 + 0.02, C1 - 0.08):
    for v in (CV0 + 0.02, CV1 - 0.08):
        span(u, v, 0, u + 0.06, v + 0.06, CZ - 0.0405, timber, bevel=0.008)
collider(C0, CV0, C1, CV1)
village(C0 + 0.03, C1 - 0.03, CV0 + 0.025, CV1 - 0.02, CZ, cotton)
garland(sum((hanging((C0 + k * 0.47, CV0 - 0.03, CZ - 0.02), (C0 + (k + 1) * 0.47, CV0 - 0.03, CZ - 0.02), 0.075, 8) for k in range(4)), []), 0.07, seed=51, every=0.12, density=80, lit=6)
for u, roll, blankets in ((3.72, 0.085, (knit, velvet, green_velvet)), (4.86, 0.085, (velvet, knit, knit))):
    for (dx, z), cloth in zip(((-0.09, 0.0), (0.09, 0.0), (0.0, 0.147)), blankets):
        cylinder(roll, 0.25, (u + dx, -0.922, 0.232 + roll + z), cloth, rot=(90, 0, 0), bevel=0.03)

TABLE = Vector((1.72, 1.72, 0))
tablecloth(TABLE, 0.54, 0.75, 0.36, green_velvet)
cylinder(0.535, 0.03, TABLE + Vector((0, 0, 0.731)), timber), cylinder(0.05, 0.7, TABLE + Vector((0, 0, 0.36)), timber), cylinder(0.26, 0.04, TABLE + Vector((0, 0, 0.021)), timber)
collider(TABLE.x - 0.52, TABLE.y - 0.52, TABLE.x + 0.52, TABLE.y + 0.52)
top = TABLE + Vector((0, 0, 0.753))
ring = [top + Vector((0.16 * math.cos(t), 0.16 * math.sin(t), 0.025)) for t in np.linspace(0, math.tau, 25)]
garland(ring, 0.075, seed=52, every=0.12, density=90, lit=4)
for k in range(4):
    angle = k * math.pi / 2 + 0.4
    candle(top + Vector((0.075 * math.cos(angle), 0.075 * math.sin(angle), 0)), 0.026, 0.13 + 0.04 * (k % 3), (0.42, 0.02, 0.02) if k % 2 else (0.78, 0.68, 0.5))
    bauble(top + Vector((0.2 * math.cos(angle + 0.7), 0.2 * math.sin(angle + 0.7), 0.028)), 0.027, ("ruby", "goldball")[k % 2], 1)
scanned("strawberry_chocolate_cake", top + Vector((-0.33, 0.1, 0)), (0, 0, 20), 0.8)
cocoa(top + Vector((0.28, -0.22, 0)), 30)
for u, v, turn in ((TABLE.x - 0.78, TABLE.y - 0.12, 90), (TABLE.x + 0.1, TABLE.y - 0.86, 172)):
    scanned("painted_wooden_chair_01", (u, v, 0), (0, 0, turn))
    collider(u - 0.22, v - 0.22, u + 0.22, v + 0.22)

NOOK = Vector((7.0, 2.72, 0))
for index, ((x, y, z), size, wrap, tie, turn) in enumerate((((0.06, 0.1, 0), (0.62, 0.52, 0.42), "wrapgreen", "gold", 8), ((0.08, 0.12, 0.425), (0.44, 0.38, 0.28), "wrapkraft", "red", -14), ((-0.5, 0.0, 0), (0.34, 0.34, 0.3), "wrapflake", "cream", -12))):
    present(NOOK + Vector((x, y, z + 0.001)), size, wrap, tie, turn, seed=70 + index)
collider(6.25, 2.4, 7.4, 3.25)

tinsel(spiral(tree, 5, 0.16, 0.87, 0.05), "gold", 0.036, 62, 26)
sack((5.12, -2.72, 0), velvet, fur)

teddyseat = Vector((6.62, 0.95, 0))
pouffe(teddyseat + Vector((0, 0, 0.02)), 0.27, 0.34, velvet)
teddy(teddyseat + Vector((0, 0, 0.36)), 0.72, 235)
collider(teddyseat.x - 0.26, teddyseat.y - 0.26, teddyseat.x + 0.26, teddyseat.y + 0.26)
braided_rug((3.75, -2.08), 0.82, (velvet,))
sheepskin((2.05, -1.62), (1.25, 0.78), 5, fur, 1), sheepskin((4.32, 1.98), (1.35, 0.8), -4, fur, 2, 0.0155)
span(0.5, -0.5, 0.001, 2.55, 0.5, 0.012, velvet, bevel=0.004, segments=2)

for side in (-1, 1):
    curtain(DEPTH - 0.13, side * 2.42, side * 1.6, 0.42, 2.62, velvet, 1.18)
tube([(DEPTH - 0.13, -2.55, 2.64), (DEPTH - 0.13, 2.55, 2.64)], 0.016, brass, resolution=2)
for side in (-1, 1):
    sphere(0.035, (DEPTH - 0.13, side * 2.57, 2.64), brass, segments=20)

for k, u in enumerate((1.1, 3.1, 5.2, 7.2)):
    for side in (-1, 1):
        run = hanging((u, side * 0.1, RIDGE - 0.2), (u, side * (HALF - 0.1), roof(HALF - 0.1) - 0.05), 0.13, 26)
        tube(run, 0.0028, cable, resolution=1, smooth_path=False)
        for j in range(1, 26):
            bulb(run[j] - Vector((0, 0, 0.014)), "warm", (j + k) % 9 == 0)
garland([(0.24, -0.79, 0.5), (0.24, -0.79, 1.5), (0.24, -0.78, 2.36), (0.25, -0.4, 2.52), (0.25, 0, 2.5), (0.25, 0.4, 2.52), (0.24, 0.78, 2.36), (0.24, 0.79, 1.5), (0.24, 0.79, 0.5)], 0.085, seed=53, every=0.13, density=80, lit=6)
for v, z in ((-0.79, 2.42), (0.79, 2.42)):
    bow((0.33, v, z), 0.12, satin("red"), (1, 0, 0), (0, 0, 1), 1.6, 2)
for k in range(12):
    bauble((0.31, (-1) ** k * 0.79, 0.62 + 0.28 * (k // 2)), 0.03, kinds[k % 9], 1)
wreath((0.2, 0, 3.3), 0.42, (1, 0, 0), seed=54, lights=22), bow((0.32, 0, 2.94), 0.17, satin("red"), (1, 0, 0), (0, 0, 1), 1.0, 3)
wreath((DEPTH - 0.1, 0, 3.4), 0.46, (-1, 0, 0), seed=55, lights=24), bow((DEPTH - 0.24, 0, 3.0), 0.18, satin("red"), (-1, 0, 0), (0, 0, 1), 1.0, 3)
wreath((1.4, -HALF + 0.1, 1.95), 0.32, (0, 1, 0), seed=56, lights=18), bow((1.4, -HALF + 0.21, 1.67), 0.13, satin("gold"), (0, 1, 0), (0, 0, 1), 1.0, 3)
tinsel(sum((hanging((H0 + 0.6 * k, FACE - 0.31, MANTEL - 0.07), (H0 + 0.6 * (k + 1), FACE - 0.31, MANTEL - 0.07), 0.15, 10) for k in range(4)), []), "gold", 0.045, 80)
tinsel([(B1 + 0.05, BV - BW / 2 + BW * t, 0.8 - 0.12 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 14)], "red", 0.05, 82)
tinsel([(2.74 + 0.05 * k, -3.095, 0.885 - 0.05 * abs(math.sin(k * 0.471))) for k in range(40)], "gold", 0.032, 83)

COUNTER = 0.912
nutcracker((2.98, -3.42, COUNTER), 0.36, 180, "green"), nutcracker((4.46, -3.42, COUNTER), 0.36, 180, "red")
scanned("carrot_cake", (3.72, -3.36, COUNTER), (0, 0, 200))
for u, height in ((3.5, 0.2), (3.58, 0.13), (3.9, 0.15), (3.98, 0.22)):
    candle((u, -3.52, COUNTER), 0.026, height, (0.42, 0.02, 0.02) if height < 0.16 else (0.78, 0.68, 0.5))
for level, z in enumerate((1.367, 1.597, 1.817)):
    left, right = (2.86, 4.58) if level < 2 else (3.36, 4.08)
    for k in range(round((right - left) / 0.09)):
        bulb((left + 0.09 * (k + 0.5), -3.4, z + 0.012), "warm", k % 5 == 2)
    for k in range(round((right - left) / 0.15)):
        u = left + 0.15 * (k + 0.5)
        pick = (k + 2 * level) % 5
        if pick == 0:
            nutcracker((u, -3.52, z), 0.17, 180, "red" if k % 2 else "green")
        elif pick == 1:
            cocoa((u, -3.52, z), 90, colour=((0.45, 0.02, 0.025), (0.02, 0.12, 0.05), (0.75, 0.7, 0.6))[k % 3])
        elif pick == 3:
            present((u, -3.52, z), (0.1, 0.09, 0.1), ("wrapflake", "wrapgreen", "wrapstar")[k % 3], "red" if k % 3 else "gold", 12 * k, seed=90 + k)
        else:
            for x, y, h in ((-0.034, 0, 0), (0.034, 0, 0), (0, 0.02, 0.056)):
                bauble((u + x, -3.52 + y, z + 0.034 + h), 0.032, kinds[(k + level + round(x * 40)) % 9], 1)

poinsettia((H0 + 0.16, 2.78, 0.09), 1.5, 2), poinsettia((DEPTH - 0.4, 1.86, 0.001), 1.7, 4), poinsettia((0.36, -1.02, 0.001), 1.7, 5)
for u, scale in ((H0 + 0.42, 1.0), (H0 + 0.6, 0.8)):
    height = 0.2 * scale
    cylinder(0.05, 0.008, (u, 2.78, 0.094), brass), candle((u, 2.78, 0.098), 0.036, height)
for v, height in ((-0.13, 0.07), (0.02, 0.1), (0.15, 0.06)):
    candle((DEPTH - 0.08, v, 0.5205), 0.021, height)

paint = material("doorpaint", (0.09, 0.012, 0.012), 0.45, coat=0.15)
greenpaint = material("doorplank", scan="cabinplank", tile=1.1, mapping="grain", bump=1.3)
parts = []
for k in range(6):
    v0 = -0.455 + k * 0.91 / 6
    parts.append(span(-0.041, v0 + 0.0012, 0.004, 0.0, v0 + 0.91 / 6 - 0.0012, 2.095, greenpaint, bevel=0.005))
for z in (0.3, 1.78):
    parts.append(span(0.0005, -0.43, z - 0.07, 0.026, 0.43, z + 0.07, greenpaint, bevel=0.006))
brace = box((0.024, 0.115, 1.48), (0.0125, 0, 1.04), greenpaint, rot=(-26.5, 0, 0), bevel=0.006)
parts.append(brace)
for z in (0.3, 1.78):
    parts.append(span(0.0265, -0.45, z - 0.024, 0.032, 0.2, z + 0.024, iron, bevel=0.002))
    parts.append(lathe([(0, 0.006), (0.03, 0.004), (0.036, 0)], (0.0265, 0.2, z), iron, rot=(0, 90, 0), segments=20))
    parts.append(studs([(0.032, v, z) for v in (-0.38, -0.2, 0.0, 0.17)], (1, 0, 0), 0.009, iron))
parts.append(span(0.0005, 0.35, 0.92, 0.008, 0.42, 1.14, iron, bevel=0.004)), parts.append(tube([(0.008, 0.385, 1.1), (0.055, 0.385, 1.08), (0.055, 0.385, 0.98), (0.008, 0.385, 0.96)], 0.008, iron, resolution=3))
strap = material("bellstrap", (0.2, 0.012, 0.014), 0.6)
parts.append(span(0.0265, 0.262, 0.72, 0.031, 0.302, 1.5, strap, bevel=0.002))
for k in range(6):
    z = 0.78 + k * 0.125
    parts += [sphere(0.024, (0.054, 0.282, z), brass, segments=24), torus(0.0242, 0.0016, (0.054, 0.282, z), brass, segments=28, sides=5)]
parts += bow((0.033, 0.282, 1.53), 0.09, satin("red"), (1, 0, 0), (0, 0, 1), 0.9, 4)
door = join_leaf(parts, "door_208_inner", (0, -0.455, 0))
engine = join_leaf(moving, "train", TREE)

yard(snow)
light("AREA", (13, 0, 9), 260, (0.3, 0.45, 1.0), 14, rot=(0, 12, 0))
light_up()
if not PREVIEW_ONLY or "greens" in sys.argv:
    save_greens("cabin", ROOT_PLACE)
show_greens(), show_tinsel()
turn = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "cabin.facts.json").write_text(json.dumps({"flames": [[round(c, 4) for c in turn @ ROOT_PLACE @ at] for at in FLAMES]}))
finish(
    "cabin",
    [door, engine],
    root=ROOT_PLACE,
    groups=("lamps", "fire"),
    detail=(
        ("yard_snow", 0.22),
        ("yard|street_lamp|shadowgap|soot|firebark", 0.4),
        ("cabinlog|cabinplank|chinking", 0.62),
        ("bauble|lacquer|gingerbread|icing|sweet|goldleaf|candystripe|satin|mug|marshmallow|china|cookiedough|santaletter|Rockingchair|mantel_clock|piped", 2.2),
        ("village|cottagepaint|teddy|bract|pointleaf|strawberry", 1.8),
        ("wrap|greenvelvet|nordic|creamknit|tartan|whitefur|redvelvet|cotton|christmascards|hearth|Armchair|painted_wooden_stool", 1.6),
    ),
    views=[((0.5, 0.0, 1.64), (8, -0.1, 1.35)), ((4.2, -1.4, 1.64), (4.3, 3.4, 1.15)), ((4.4, 0.4, 1.64), (6.6, -2.5, 1.3)), ((6.6, 0.9, 1.64), (0.6, -0.9, 1.1))],
)
