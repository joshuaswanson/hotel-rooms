"""The chalet: a stone-pine room under a low gable, and the balcony along its front."""

from corridor_door import join_leaf
from kit import *
from kit import _link
from chalet_plan import *
from ryokan_yard import join_parts, moved
from trimmings import sheepskin, sheet

WARM = (1.0, 0.62, 0.30)
RIGHT = lambda x, y, z: Vector((x, -HALF + y, z))
LEFT = lambda x, y, z: Vector((x, HALF - y, z))
AHEAD = lambda x, y, z: Vector((FRONT - y, x, z))
BEHIND = lambda x, y, z: Vector((ROOM + y, x, z))
PITCH = (RIDGE - EAVES) / HALF
under_roof = lambda v: RIDGE - PITCH * abs(v)


def stuff():
    pine = lambda name, scan, tile=1.5: material(name, scan=scan, tile=tile, mapping="grain")
    return {
        "arve": pine("arvenholz", "arve"),
        "deep": pine("arvenrahmen", "arvedeep", 1.2),
        "floor": pine("larchfloor", "larch", 1.9),
        "beam": material("agedbeam", scan="arvedeep", tile=1.3, mapping="grain", tint=(0.60, 0.54, 0.50)),
        "burnt": pine("sunburnt", "sunburnt", 1.6),
        "grey": material("silvered", scan="wood_planks_grey", tile=1.6, mapping="grain", tint=(1.0, 0.94, 0.86)),
        "shingle": material("shingles", scan="old_planks_02", tile=1.1, mapping="grain", tint=(0.85, 0.80, 0.76)),
        "lime": material("chaletlime", scan="whitewash", tile=2.6),
        "stone": material("chaletstone", scan="rustic_stone_wall", tile=2.2, mapping="world", tint=(0.85, 0.85, 0.88)),
        "check": material("redcheck", scan="redcheck", tile=0.36),
        "herdsman": material("edelweisscloth", scan="edelweisscloth", tile=0.62),
        "linen": material("chaletlinen", scan="rough_linen", tile=0.6),
        "wool": material("chaletwool", scan="knitted_fleece", tile=0.42, bump=1.4),
        "fleece": material("chaletfleece", scan="whitefur", tile=0.5, bump=1.4),
        "hide": material("cowhide", scan="cowhide", tile=1.5),
        "strap": material("bellstrap", scan="bellstrap"),
        "bronze": material("bellbronze", (0.66, 0.46, 0.20), 0.30, 1.0),
        "brass": material("chaletbrass", (0.80, 0.60, 0.26), 0.25, 1.0),
        "iron": material("chaletiron", (0.03, 0.03, 0.032), 0.5, 0.7),
        "steel": material("chaletsteel", (0.7, 0.7, 0.72), 0.24, 1.0),
        "tin": material("milkcantin", (0.62, 0.63, 0.64), 0.36, 1.0),
        "green": material("stoveglaze", (0.040, 0.200, 0.115), 0.13, coat=0.8),
        "cream": material("creamglaze", (0.78, 0.75, 0.66), 0.16, coat=0.7),
        "red": material("caquelon", (0.42, 0.018, 0.016), 0.16, coat=0.8),
        "shutter": material("shutterred", (0.40, 0.030, 0.024), 0.5),
        "white": material("shutterwhite", (0.80, 0.77, 0.70), 0.5),
        "glass": material("glass_chalet", (0.9, 0.95, 0.97), 0.03, alpha=0.08),
        "wine": material("glass_wine", (0.95, 0.96, 0.95), 0.03, alpha=0.18),
        "cheese": material("emmental", scan="emmental", tile=0.45),
        "rind": material("cheeserind", scan="cheeserind", tile=0.5),
        "bread": material("ruchbrot", scan="ruchbrot", tile=0.36),
        "crumb": material("breadcrumb", image="breadcrumb", tile=0.2, rough=0.9),
        "ember": material("embers", (0.9, 0.2, 0.03), 0.8, glow=(1.0, 0.17, 0.015), power=1.3),
        "horn": material("alphornwood", scan="honeywood", tile=0.8, mapping="grain", coat=0.5),
        "cane": material("splitcane", (0.50, 0.34, 0.15), 0.55),
        "soil": material("boxsoil", (0.035, 0.024, 0.016), 0.95),
        "wax": material("honeywax", (0.74, 0.55, 0.26), 0.45),
        "black": material("clockblack", (0.03, 0.02, 0.016), 0.45),
        "leaf": material("carvedleaf", scan="coated_pine", tile=0.5, mapping="grain", tint=(0.55, 0.42, 0.34)),
    }


def slab(frame, x0, y0, z0, x1, y1, z1, mat, **options):
    a, b = frame(x0, y0, z0), frame(x1, y1, z1)
    return span(min(a.x, b.x), min(a.y, b.y), z0, max(a.x, b.x), max(a.y, b.y), z1, mat, **options)


def heart(size, centre=(0, 0), count=28):
    return [(centre[0] + size * math.sin(t) ** 3, centre[1] + size * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16) for t in np.linspace(0, math.tau, count, endpoint=False)]


def upright(frame):
    """Local XY of a flat shape onto a wall: x along it, y up, out of the wall towards the room."""
    o, a, n = frame(0, 0, 0), frame(1, 0, 0) - frame(0, 0, 0), frame(0, 1, 0) - frame(0, 0, 0)
    return lambda x, y, z: Matrix.Translation(o + a * x + n * y + Vector((0, 0, z))) @ Matrix(((a.x, 0, n.x, 0), (a.y, 0, n.y, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def rosette(frame, x, z, r, c, y=0.03):
    """Six petals inside a ring, cut with a compass."""
    lay, petals = upright(frame), []
    for k in range(6):
        a = math.tau * k / 6
        arc = [((t * r * 0.92) * math.cos(a) - s * w * math.sin(a), (t * r * 0.92) * math.sin(a) + s * w * math.cos(a)) for s, ts in ((1, np.linspace(0, 1, 7)), (-1, np.linspace(1, 0, 7)[1:-1])) for t in ts for w in (0.21 * r * math.sin(math.pi * t),)]
        plate(arc, 0.012, lay(x, y, z), c["deep"], bevel=0.003)
    ring = torus(r, 0.007, (0, 0, 0), c["deep"], segments=40, sides=8)
    ring.matrix_world = lay(x, y, z)


def panelled(frame, x0, x1, z0, z1, c, pitch=0.62, carved=False):
    """Raised panels in a frame, over a solid wall that keeps the light out."""
    slab(frame, x0, -WALL, z0, x1, -0.001, z1, c["beam"], bevel=0)
    slab(frame, x0, 0, z0, x1, 0.012, z1, c["arve"], bevel=0)
    count = max(1, round((x1 - x0) / pitch))
    wide = (x1 - x0) / count
    for k in range(count + 1):
        half = 0.036
        a, b = max(x0, x0 + k * wide - half), min(x1, x0 + k * wide + half)
        slab(frame, a, 0.012, z0, b, 0.034, z1, c["deep"], bevel=0.004)
    for a, b in ((z0, z0 + 0.075), (z1 - 0.075, z1)):
        slab(frame, x0, 0.012, a, x1, 0.032, b, c["deep"], bevel=0.004)
    for k in range(count):
        a, b = x0 + k * wide + 0.036, x0 + (k + 1) * wide - 0.036
        if b - a > 0.12 and z1 - z0 > 0.32:
            slab(frame, a + 0.035, 0.012, z0 + 0.115, b - 0.035, 0.026, z1 - 0.115, c["arve"], bevel=0.011)
            if carved:
                rosette(frame, (a + b) / 2, (z0 + z1) / 2, min(b - a, z1 - z0) * 0.27, c)


def cladding(frame, x0, x1, z0, z1, c, out=WALL):
    """Squared logs on the weather side."""
    count = max(1, round((z1 - z0) / 0.19))
    for k in range(count):
        a, b = z0 + (z1 - z0) * k / count, z0 + (z1 - z0) * (k + 1) / count
        slab(frame, x0, -out - 0.05, a, x1, -out, b, c["burnt"], bevel=0.012)


def side_wall(frame, openings, c):
    edges = [ROOM, *[x for pair in openings for x in pair], FRONT]
    for x0, x1 in zip(edges[::2], edges[1::2]):
        panelled(frame, x0, x1, 0, 1.0, c), panelled(frame, x0, x1, 1.0, 2.1, c), panelled(frame, x0, x1, 2.1, EAVES + 0.08, c, carved=True)
        cladding(frame, x0, x1, -0.1, EAVES + 0.1, c)
    for x0, x1 in openings:
        panelled(frame, x0, x1, 0, SILL, c), panelled(frame, x0, x1, HEAD, EAVES + 0.08, c, carved=True)
        cladding(frame, x0, x1, -0.1, SILL, c), cladding(frame, x0, x1, HEAD, EAVES + 0.1, c)
        window(frame, x0, x1, c)


def gable(frame, openings, c, solid=True):
    """`openings` are (from, to, bottom, top) across the end of the house."""
    edges = sorted({-HALF, HALF, *[x for o in openings for x in o[:2]]})
    for x0, x1 in zip(edges, edges[1:]):
        hole = next((o for o in openings if o[0] <= (x0 + x1) / 2 <= o[1]), None)
        bands = [(0, 1.0), (1.0, 2.1), (2.1, 2.55)] if not hole else [(0, hole[2]), (hole[3], 2.55)]
        for z0, z1 in bands:
            if z1 - z0 > 0.02:
                panelled(frame, x0, x1, z0, z1, c, carved=z0 > 1.9 and z1 - z0 < 0.6)
                if solid:
                    cladding(frame, x0 - (0.21 if x0 == -HALF else 0), x1 + (0.21 if x1 == HALF else 0), z0 if z0 else -0.1, z1, c)
    boards = 44
    for k in range(boards):
        a, b = -HALF + 2 * HALF * k / boards, -HALF + 2 * HALF * (k + 1) / boards
        top = under_roof((a + b) / 2) + 0.09
        slab(frame, a + 0.002, -0.01, 2.55, b - 0.002, 0.012, top, c["arve"], bevel=0.003)
        slab(frame, a, -WALL, 2.55, b, -0.011, top, c["beam"], bevel=0)
        if solid:
            slab(frame, a + 0.002, -WALL - 0.05, 2.55, b - 0.002, -WALL, top, c["burnt"], bevel=0.005)
    slab(frame, -HALF, 0.0, 2.52, HALF, 0.055, 2.60, c["deep"], bevel=0.008)


def window(frame, x0, x1, c):
    """Two casements with small panes, a deep sill, checked curtains and shutters with hearts."""
    lay = upright(frame)
    for a, b, lo, hi in ((x0 - 0.02, x0 + 0.04, SILL, HEAD), (x1 - 0.04, x1 + 0.02, SILL, HEAD), (x0 - 0.02, x1 + 0.02, HEAD - 0.04, HEAD + 0.02)):
        slab(frame, a, -WALL - 0.06, lo, b, 0.03, hi, c["deep"], bevel=0.004)
    slab(frame, x0 - 0.07, -0.02, SILL - 0.03, x1 + 0.07, 0.15, SILL + 0.005, c["deep"], bevel=0.008)
    slab(frame, x0 - 0.02, -WALL - 0.10, SILL - 0.04, x1 + 0.02, -0.02, SILL + 0.005, c["burnt"], bevel=0.006)
    for a, b in ((x0 - 0.09, x0 - 0.01), (x1 + 0.01, x1 + 0.09)):
        slab(frame, a, 0.012, SILL + 0.005, b, 0.05, HEAD + 0.09, c["deep"], bevel=0.007)
    slab(frame, x0 - 0.13, 0.012, HEAD + 0.01, x1 + 0.13, 0.07, HEAD + 0.10, c["deep"], bevel=0.01)
    middle, half, y = (x0 + x1) / 2, (x1 - x0) / 2 - 0.04, -0.09
    for s in (-1, 1):
        a, b = sorted((middle + s * 0.004, middle + s * half))
        for p, q, lo, hi in ((a, a + 0.045, SILL, HEAD - 0.04), (b - 0.045, b, SILL, HEAD - 0.04), (a, b, SILL + 0.005, SILL + 0.06), (a, b, HEAD - 0.095, HEAD - 0.04)):
            thick = 0.020 if q - p < 0.05 else 0.018
            slab(frame, p, y - thick, lo, q, y + thick, hi, c["white"], bevel=0.004)
        for k in (1, 2):
            z = SILL + (HEAD - SILL) * k / 3
            slab(frame, a + 0.04, y - 0.010, z - 0.010, b - 0.04, y + 0.010, z + 0.010, c["white"], bevel=0.002)
        if b - a > 0.7:
            slab(frame, (a + b) / 2 - 0.01, y - 0.0095, SILL + 0.05, (a + b) / 2 + 0.01, y + 0.0095, HEAD - 0.09, c["white"], bevel=0.002)
        slab(frame, a + 0.04, y - 0.002, SILL + 0.05, b - 0.04, y + 0.002, HEAD - 0.09, c["glass"], bevel=0)
        curtain(frame, x0 - 0.02 if s < 0 else x1 + 0.02, x0 + (x1 - x0) * (0.24 if s < 0 else 0.76), c)
        shut = 0.44
        edge = x0 - 0.05 if s < 0 else x1 + 0.05
        centre = edge + s * shut / 2
        tall = HEAD - SILL
        out = lay(centre, -WALL - 0.075, (SILL + HEAD) / 2)
        plate([(-shut / 2, -tall / 2), (shut / 2, -tall / 2), (shut / 2, tall / 2), (-shut / 2, tall / 2)], 0.028, out, c["shutter"], holes=[heart(0.055, (0, 0.27))], bevel=0.004)
        for z in (-0.40, 0.08, 0.45):
            slab(frame, centre - shut / 2 + 0.03, -WALL - 0.105, (SILL + HEAD) / 2 + z - 0.035, centre + shut / 2 - 0.03, -WALL - 0.089, (SILL + HEAD) / 2 + z + 0.035, c["white"], bevel=0.005) if z != 0.45 else None
    rod = [frame(x0 - 0.06, 0.10, HEAD + 0.03), frame(x1 + 0.06, 0.10, HEAD + 0.03)]
    tube(rod, 0.008, c["brass"], smooth_path=False)
    sheet(lambda s, t: frame(x0 - 0.04 + (x1 - x0 + 0.08) * s, 0.108 + 0.016 * math.sin(s * (x1 - x0) * 46) * (0.4 + 0.6 * t), HEAD + 0.045 - (0.24 + 0.012 * math.sin(s * (x1 - x0) * 46)) * t), 150, 8, ((x1 - x0) * 1.5, 0.25), c["check"], 0.003, "pelmet")


def curtain(frame, outer, inner, c):
    def fall(s, t):
        z = HEAD + 0.03 - (HEAD - SILL - 0.05) * t
        pinch = 0.42 * math.exp(-(((t - 0.66) / 0.20) ** 2))
        return frame(outer + (inner - outer) * (1 - pinch) * s, 0.095 + 0.020 * math.sin(s * math.tau * 5.5 + 0.6 * math.sin(4 * t)) * (0.5 + 0.6 * t), z)
    sheet(fall, 72, 36, (0.75, 1.05), c["check"], 0.003, "curtain")
    tie = frame(outer + (inner - outer) * 0.2, 0.095, HEAD - 0.62 * (HEAD - SILL - 0.05) + 0.03)
    band = torus(0.055, 0.009, tie, c["shutter"], segments=28, sides=8)
    band.scale.z = 1.8


def ceiling(c):
    """Boards along the slope, rafters under them, a ridge beam and three ties across the room."""
    slope = math.degrees(math.atan(PITCH))
    lean = math.hypot(1, PITCH)
    parts = ((-0.35, FRONT - 0.05, 3.74 * lean), (FRONT - 0.05, 9.05, 4.75 * lean))
    for s in (-1, 1):
        frame = lambda along, u, lift: Matrix.Translation((u, s * along * math.cos(math.radians(slope)), RIDGE - along * math.sin(math.radians(slope)) + lift)) @ Matrix.Rotation(math.radians(-s * slope), 4, "X")
        for u0, u1, long in parts:
            boards, middle = round(long / 0.19), (u0 + u1) / 2
            for k in range(boards):
                board = box((u1 - u0, long / boards - 0.003, 0.024), (0, 0, 0), c["arve"] if u0 < 0 else c["burnt"], bevel=0.003)
                board.matrix_world = frame(long * (k + 0.5) / boards, middle, 0.085)
            core = box((u1 - u0, long, 0.06), (0, 0, 0), c["beam"], bevel=0)
            core.matrix_world = frame(long / 2, middle, 0.13)
            courses = round(long / 0.21)
            for row in range(courses):
                course = box((u1 - u0 + 0.05, long / courses + 0.09, 0.022), (0, 0, 0), c["shingle"], bevel=0.004)
                course.matrix_world = frame(long * (row + 0.5) / courses, middle, 0.185) @ Matrix.Rotation(math.radians(s * 4), 4, "X")
        for u in (0.6, 1.75, 2.9, 4.05, 5.2, 6.35, 7.5, 8.55):
            long = parts[u > FRONT][2]
            rafter = box((0.09, long, 0.11), (0, 0, 0), c["beam"], bevel=0.008)
            rafter.matrix_world = frame(long / 2, u, 0.02)
        long = parts[1][2]
        for v, drop in (((0.0, 0.10),) if s > 0 else ()) + ((HALF - 0.09, 0.02), (4.35, 0.05)):
            span(-0.2 if v != 4.35 else 6.9, s * v - 0.085, under_roof(v) - drop - 0.20, 9.0, s * v + 0.085, under_roof(v) - drop, c["beam"], bevel=0.012)
        barge = box((0.045, long + 0.05, 0.26), (0, 0, 0), c["burnt"], bevel=0.008)
        barge.matrix_world = frame(long / 2, 9.07, 0.07)
        for k in range(18):
            a = long * (k + 0.5) / 18
            scallop = cylinder(0.075, 0.03, (0, 0, 0), c["white"], segments=20, bevel=0.004)
            scallop.matrix_world = frame(a, 9.075, -0.055) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    for u in (2.35, 4.72):
        span(u - 0.075, -HALF, 2.42, u + 0.075, HALF, 2.60, c["beam"], bevel=0.014)
        for s in (-1, 1):
            box((0.08, 0.62, 0.085), (u, s * (HALF - 0.23), 2.24), c["beam"], rot=(-s * 45, 0, 0), bevel=0.01)
        span(u - 0.05, -0.05, 2.6, u + 0.05, 0.05, RIDGE - 0.28, c["beam"], bevel=0.01)


def floor(c):
    rng = random.Random(3)
    count, wide = 30, 2 * HALF / 30
    for k in range(count):
        v, u = -HALF + wide * k, ROOM - rng.uniform(0, 2.0)
        while u < FRONT:
            end = u + rng.uniform(2.2, 3.6)
            a, b = max(u, ROOM), min(end, FRONT + 0.02)
            if b - a > 0.05:
                span(a + 0.001, v + 0.0012, -0.04, b - 0.001, v + wide - 0.0012, 0.0, c["floor"], bevel=0.0025)
            u = end
    span(ROOM - 0.1, -HALF - 0.1, -0.16, FRONT + 0.1, HALF + 0.1, -0.045, c["beam"], bevel=0)


def tile(at, frame, wide, tall, mat, c, art=None):
    x, z = at
    slab(frame, x - wide / 2 + 0.002, 0, z - tall / 2 + 0.002, x + wide / 2 - 0.002, 0.018, z + tall / 2 - 0.002, mat, bevel=0.007, segments=3)
    if art:
        a, n = frame(1, 0, 0) - frame(0, 0, 0), frame(0, 1, 0) - frame(0, 0, 0)
        picture(frame(x, 0.0186, z), wide - 0.022, tall - 0.022, n, material(art, image=art, rough=0.14, coat=0.7))


def stove(c):
    """A tiled stove as tall as a person, with a bench round it that stays warm all night."""
    u0, u1, v0, v1, top = 0.42, 1.52, 2.02, 3.24, 1.98
    collider(ROOM, v0 - 0.42, u1 + 0.42, HALF)
    faces = {"front": (lambda x, y, z: Vector((x, v0 - y, z)), u0, u1), "side": (lambda x, y, z: Vector((u1 + y, x, z)), v0, v1), "back": (lambda x, y, z: Vector((u0 - y, x, z)), v0, v1)}
    span(u0 + 0.002, v0 + 0.002, 0.1, u1 - 0.002, v1, top, c["cream"], bevel=0)
    span(ROOM, v0 + 0.1, 0, u0, HALF, 1.0, c["lime"], bevel=0)
    index = 0
    for name, (frame, a, b) in faces.items():
        across = 5 if name == "front" else 6
        wide, tall = (b - a) / across, 0.213
        for j in range(8):
            for k in range(across):
                x, z = a + wide * (k + 0.5), 0.17 + tall * (j + 0.5)
                pictured = j in (3, 6)
                if name == "front" and 1 <= k <= 3 and j in (1, 2):
                    continue
                tile((x, z), frame, wide, tall, c["cream"] if pictured else c["green"], c, f"stovetile{index % 4}" if pictured else None)
                index += pictured
        for lo, hi, reach in ((0.06, 0.17, 0.05), (1.874, 1.92, 0.035), (1.92, 1.985, 0.075), (1.985, 2.01, 0.09)):
            slab(frame, a - reach, 0, lo, b + (reach if name != "side" else 0), reach, hi, c["green"], bevel=0.012, segments=3)
    tiles = span(u0 + 0.01, v0 + 0.01, 0.1, u1 + 0.018, v1, top, c["cream"], bevel=0)
    span(u0 - 0.04, v0 - 0.04, 1.985, u1 + 0.04, v1, 2.01, c["green"], bevel=0.008)
    for k in range(5):
        lathe([(0, 0), (0.035, 0), (0.04, 0.02), (0.022, 0.035), (0.045, 0.07), (0.03, 0.12), (0, 0.13)], (u0 + 0.06 + (u1 - u0 - 0.12) * k / 4, v0 + 0.03, 2.01), c["green"], segments=20, smooth=60)
    x0, x1, front = u0 + 0.22, u1 - 0.22, v0
    span(x0, front + 0.02, 0.383, x1, front + 0.35, 0.80, c["iron"], bevel=0)
    for a, b, lo, hi in ((x0, x1, 0.383, 0.42), (x0, x1, 0.77, 0.809), (x0, x0 + 0.04, 0.383, 0.809), (x1 - 0.04, x1, 0.383, 0.809)):
        span(a, front - 0.03, lo, b, front + 0.03, hi, c["brass"], bevel=0.006)
    span(x0 + 0.05, front - 0.0018, 0.43, x1 - 0.05, front + 0.001, 0.76, c["ember"], bevel=0)
    for k in range(11):
        u = x0 + 0.06 + (x1 - x0 - 0.12) * k / 10
        span(u - 0.008, front - 0.018, 0.42, u + 0.008, front - 0.002, 0.77, c["iron"], bevel=0.003)
    for z in (0.53, 0.66):
        span(x0 + 0.04, front - 0.024, z - 0.010, x1 - 0.04, front - 0.004, z + 0.010, c["iron"], bevel=0.003)
    sphere(0.018, ((x0 + x1) / 2 + 0.24, front - 0.045, 0.6), c["brass"], segments=18)
    light("POINT", ((x0 + x1) / 2, front - 0.12, 0.6), 5, (1, 0.40, 0.12), 0.12)
    seat, deep = 0.44, 0.40
    bench = span(u1 + 0.03, v0 - deep, seat - 0.045, u1 + deep, HALF - 0.04, seat, c["arve"], bevel=0.012)
    for v in (v0 - deep + 0.08, (v0 + HALF) / 2 - 0.1, HALF - 0.12):
        plate([(-0.15, 0), (0.15, 0), (0.12, 0.18), (0.15, 0.39), (-0.15, 0.39), (-0.12, 0.18)], 0.045, Matrix.Translation((u1 + 0.21, v, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X"), c["deep"], bevel=0.006, holes=[heart(0.045, (0, 0.25))])
    propped((0.42, 0.42, 0.15), (u1 + 0.24, 2.84, seat + 0.30), c["herdsman"], (68, 0, 90), 11, [bench, tiles])
    bpy.data.objects.remove(tiles)
    sheepskin((u1 + 0.23, 2.12), (0.46, 0.72), 90, c["fleece"], 4, seat + 0.002)
    tall = top + 0.03
    lathe([(0, 0), (0.15, 0), (0.18, 0.05), (0.19, 0.14), (0.175, 0.14), (0.165, 0.05), (0, 0.02)], (0.80, 2.75, tall), c["cane"], segments=36)
    for k in range(6):
        a = k * 1.05
        sphere(0.045, (0.80 + 0.085 * math.cos(a), 2.75 + 0.085 * math.sin(a), tall + 0.11), material("alpapple", (0.45, 0.06, 0.03), 0.3, coat=0.4), segments=20)
    lathe([(0, 0), (0.09, 0), (0.12, 0.06), (0.11, 0.18), (0.055, 0.25), (0.06, 0.29), (0.05, 0.29), (0.045, 0.25), (0, 0.24)], (1.22, 2.7, tall), c["cream"], segments=40)


def posts(u, v, low, high, c, r=0.045):
    lathe([(0, 0), (r, 0), (r, 0.10), (r * 0.6, 0.14), (r * 1.15, 0.22), (r * 0.7, 0.30), (r * 0.9, 0.5), (r, high - low - 0.1), (r, high - low), (r * 1.2, high - low + 0.02), (r * 1.25, high - low + 0.07), (r * 0.5, high - low + 0.12), (0, high - low + 0.13)], (u, v, low), c["deep"], segments=28, smooth=50)


def propped(size, at, mat, rot, seed, supports, **options):
    soft = pillow(size, at, mat, rot=rot, seed=seed, **options)
    lean_back(soft, supports)
    return soft


def bed(c):
    """Carved stone pine, a painted garland, feather beds in red check."""
    u0, u1, head, foot, top = 3.72, 5.56, HALF - 0.03, 1.14, 0.46
    middle = (u0 + u1) / 2
    collider(u0 - 0.05, foot - 0.05, u1 + 0.05, HALF)
    for v, tall in ((head - 0.06, 1.30), (foot + 0.03, 0.72)):
        for u in (u0, u1):
            posts(u, v, 0.0, tall, c)
        half = (u1 - u0) / 2
        curve = [(half * x, tall - 0.12 + (0.30 if tall > 1 else 0.14) * math.cos(x * math.pi / 2) ** 1.3) for x in np.linspace(1, -1, 33)]
        stand = Matrix.Translation((middle, v, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
        board = plate([(-half, 0.18), (half, 0.18), *curve], 0.035, stand, c["arve"], bevel=0.006, holes=[heart(0.060, (0, tall + (0.055 if tall > 1 else -0.095)))])
        band = 0.94 if tall > 1 else 0.44
        picture((middle, v - 0.0185, band), 1.44, 0.24 if tall > 1 else 0.20, (0, -1, 0), material("paintedgarland", image="paintedgarland", rough=0.5))
        if tall > 1:
            headboard = board
            for s in (-1, 1):
                rosette(lambda x, y, z: Vector((x, v - y, z)), middle + s * 0.80, band, 0.055, c, 0.02)
        else:
            picture((middle, v + 0.0185, band + 0.10), 1.44, 0.12, (0, 1, 0), material("paintedgarland", image="paintedgarland", rough=0.5))
    for u in (u0, u1):
        span(u - 0.02, foot + 0.05, 0.2, u + 0.02, head - 0.08, 0.40, c["arve"], bevel=0.008)
    span(u0, foot + 0.05, 0.2, u1, head - 0.06, 0.28, c["deep"], bevel=0)
    wide, long = u1 - u0 - 0.05, head - foot - 0.14
    mattress = cushion((wide, long, 0.21), (middle, (head + foot) / 2, top - 0.08), c["linen"], puff=0.12, wrinkle=0.005, resolution=30, seed=2)
    def feather(s, t):
        """One big soft duvet, plumped and laid a little askew."""
        x, y = (s - 0.5) * (wide + 0.32), t * 1.52
        inner = min(max((abs(x) - wide / 2 + 0.02) / 0.16, 0), 1)
        plump = (math.sin(math.pi * min(max(s, 0), 1)) ** 0.35) * (math.sin(math.pi * min(max(t, 0), 1)) ** 0.32)
        soft = 0.030 * noise.noise(Vector((x * 2.3, y * 2.3, 5))) + 0.013 * noise.noise(Vector((x * 6, y * 6, 9)))
        z = top + 0.035 + 0.155 * plump + soft * plump - 0.20 * inner**1.5
        return Vector((middle + x + 0.02 * math.sin(y * 3), foot + 0.10 + y + 0.03 * math.sin(x * 2.4), z))
    duvet = sheet(feather, 90, 80, (2.0, 1.55), c["check"], 0.02, "duvet")
    fold = lambda s, t: feather(s, 1.0 - 0.17 * t) + Vector((0, -0.01, 0.014 + 0.026 * math.sin(math.pi * t) ** 0.5))
    turndown = sheet(fold, 90, 14, (2.0, 0.28), c["linen"], 0.008, "turndown")
    for s in (-1, 1):
        big = propped((0.76, 0.58, 0.22), (middle + s * 0.43, head - 0.34, top + 0.36), c["check"], (50, 0, s * -3), 20 + s, [mattress, headboard], under=0.4)
        propped((0.44, 0.44, 0.17), (middle + s * 0.40, head - 0.62, top + 0.42), c["herdsman"], (52, 0, s * -7), 30 + s, [mattress, duvet, turndown, headboard, big])
    throw = lambda s, t: feather(0.0 + s, 0.05 + 0.30 * t) + Vector((0, 0, 0.022))
    sheet(throw, 80, 24, (2.0, 0.5), c["wool"], 0.018, "throw")
    for s, name in ((-1, "left"), (1, "right")):
        u = (u0 - 0.31) if s < 0 else (u1 + 0.31)
        table(u, HALF - 0.29, c, s)
    picture((middle, HALF - 0.052, 1.985), 1.62, 0.50, (0, -1, 0), material("poya", image="poya", rough=0.6))
    for a, b, lo, hi in ((-0.86, 0.86, 1.685, 1.735), (-0.86, 0.86, 2.235, 2.285), (-0.86, -0.81, 1.685, 2.285), (0.81, 0.86, 1.685, 2.285)):
        slab(LEFT, middle + a, 0.03, lo, middle + b, 0.065, hi, c["deep"], bevel=0.008)


def sawn(at, radius, mat):
    around = [Vector((math.cos(a), math.sin(a), 0)) for a in np.linspace(0, math.tau, 48, endpoint=False)]
    mesh = bpy.data.meshes.new("sawn")
    mesh.from_pydata([(0, 0, 0), *around], [], [(0, k + 1, (k + 1) % 48 + 1) for k in range(48)])
    layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(mesh.loops, layer.data):
        x, y, _ = mesh.vertices[loop.vertex_index].co
        uv.uv = (0.5 + 0.485 * x, 0.5 + 0.485 * y)
    return _link("sawn", mesh, Matrix.Translation(at) @ Matrix.Scale(radius, 4), mat, None, keep_uv=True)


def table(u, v, c, side):
    """A sawn log beside the bed with a lamp on it."""
    lathe([(0, 0), (0.19, 0), (0.195, 0.03), (0.182, 0.24), (0.19, 0.46), (0.185, 0.48), (0, 0.48)], (u, v, 0), material("logbark", scan="cabinlog", tile=0.8, tint=(0.5, 0.42, 0.36)), segments=48)
    sawn((u, v, 0.4803), 0.183, material("sawnlog", image="sawnlog", rough=0.7))
    collider(u - 0.19, v - 0.19, u + 0.19, v + 0.19)
    lathe([(0, 0), (0.07, 0), (0.075, 0.015), (0.03, 0.035), (0.022, 0.07), (0.045, 0.12), (0.05, 0.16), (0.02, 0.21), (0.012, 0.25), (0, 0.25)], (u, v, 0.48), c["cream"], segments=36, smooth=60)
    lathe([(0.075, 0.42), (0.135, 0.26)], (u, v, 0.48), material("lampcheck", image="redcheck_diff", tile=0.3, rough=0.9, glow=(1, 1, 1), power=0.8), segments=48).modifiers.new("t", "SOLIDIFY").thickness = 0.002
    light("POINT", (u, v, 0.80), 4.5, WARM, 0.05)
    if side > 0:
        box((0.13, 0.18, 0.022), (u - 0.09, v - 0.10, 0.492), material("hikingbook", (0.30, 0.05, 0.04), 0.6), rot=(0, 0, 20), bevel=0.003)


def stabelle(at, turn, c, seed=0):
    """A herdsman's chair: a thick seat, splayed legs, a cut back with a heart."""
    frame = Matrix.Translation((*at, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    parts = [plate([(-0.19, -0.20), (0.19, -0.17), (0.19, 0.17), (-0.19, 0.20)], 0.036, Matrix.Translation((0, 0, 0.44)), c["arve"], bevel=0.01)]
    for x, y in ((0.13, 0.12), (0.13, -0.12), (-0.13, 0.13), (-0.13, -0.13)):
        parts.append(tube([(x, y, 0.43), (x * 1.55, y * 1.5, 0.0)], 0.018, c["deep"], smooth_path=False))
    half = [(0.075, 0), (0.09, 0.05), (0.075, 0.12), (0.13, 0.20), (0.175, 0.29), (0.15, 0.37), (0.10, 0.39), (0.075, 0.45), (0.0, 0.485)]
    outline = [(x, y) for x, y in half] + [(-x, y) for x, y in half[-2::-1]]
    lean = Matrix.Translation((-0.165, 0, 0.45)) @ Matrix.Rotation(math.radians(-12), 4, "Y") @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    parts.append(plate(outline, 0.026, lean, c["arve"], bevel=0.007, holes=[heart(0.050, (0, 0.27))]))
    pad = cushion((0.33, 0.33, 0.045), (0.01, 0, 0.482), c["check"], puff=0.5, wrinkle=0.004, seed=50 + seed)
    moved([*parts, pad], frame)
    collider(at[0] - 0.2, at[1] - 0.2, at[0] + 0.2, at[1] + 0.2)


def corner(c):
    """A bench round the sunny corner, with supper on the table."""
    seat = 0.45
    seats = []
    for a, b in (((4.62, -HALF + 0.02), (FRONT - 0.02, -HALF + 0.48)), ((FRONT - 0.48, -HALF + 0.481), (FRONT - 0.02, -1.0))):
        seats.append(span(*a, seat - 0.04, *b, seat, c["arve"], bevel=0.012))
        span(a[0] + 0.05, a[1], 0.06, b[0] - 0.07, b[1] - 0.07, seat - 0.05, c["deep"], bevel=0.006)
        collider(*a, *b)
    slab(RIGHT, 4.62, 0.034, 0.52, FRONT, 0.06, 0.86, c["arve"], bevel=0.01)
    backrest = slab(AHEAD, -HALF, 0.034, 0.52, -1.0, 0.06, 0.86, c["arve"], bevel=0.01)
    for u in (4.95, 5.55, 6.15):
        cushion((0.52, 0.40, 0.055), (u, -HALF + 0.26, seat + 0.028), c["check"], puff=0.45, wrinkle=0.004, seed=int(u * 10))
    for v in (-1.35, -1.95):
        cushion((0.40, 0.52, 0.055), (FRONT - 0.26, v, seat + 0.028), c["check"], puff=0.45, wrinkle=0.004, seed=int(-v * 10))
    propped((0.42, 0.42, 0.15), (FRONT - 0.24, -2.60, seat + 0.30), c["herdsman"], (68, 0, -90), 61, [*seats, backrest])
    u0, u1, v0, v1, top = 5.02, 6.36, -2.66, -1.74, 0.755
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    collider(u0, v0, u1, v1)
    span(u0, v0, top - 0.042, u1, v1, top, c["arve"], bevel=0.012, segments=3)
    span(u0 + 0.12, v0 + 0.10, top - 0.13, u1 - 0.12, v1 - 0.10, top - 0.042, c["deep"], bevel=0.006)
    for s in (-1, 1):
        plate([(-0.34, 0), (0.34, 0), (0.30, 0.07), (0.13, 0.12), (0.10, 0.34), (0.20, 0.55), (0.30, 0.63), (-0.30, 0.63), (-0.20, 0.55), (-0.10, 0.34), (-0.13, 0.12), (-0.30, 0.07)], 0.05, Matrix.Translation((mu + s * 0.44, mv, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["deep"], bevel=0.008, holes=[heart(0.05, (0, 0.42))])
    span(mu - 0.44, mv - 0.03, 0.20, mu + 0.44, mv + 0.03, 0.28, c["deep"], bevel=0.008)
    sheet(lambda s, t: Vector((mu + (s - 0.5) * 0.62, v0 - 0.16 + (v1 - v0 + 0.32) * t, top + 0.004 - 0.75 * max(abs(t - 0.5) * (v1 - v0 + 0.32) - (v1 - v0) / 2 - 0.004, 0))) + Vector((0, (0.0 if abs(t - 0.5) * (v1 - v0 + 0.32) < (v1 - v0) / 2 else -math.copysign(max(abs(t - 0.5) * (v1 - v0 + 0.32) - (v1 - v0) / 2 - 0.02, 0), t - 0.5)), 0)), 16, 60, (0.62, 1.24), c["check"], 0.002, "runner")
    fondue((mu, mv, top + 0.007), c)
    supper(mu, mv, top, c)
    stabelle((5.60, -1.36), -90, c, 1), stabelle((4.62, -2.16), 0, c, 2)
    lamp = Vector((mu, mv, 1.80))
    tube([lamp + Vector((0, 0, 0.16)), (mu, mv, under_roof(mv) + 0.03)], 0.004, c["iron"], smooth_path=False)
    lathe([(0.02, 0.17), (0.05, 0.16), (0.10, 0.12), (0.19, 0.03), (0.235, 0.0)], lamp, c["shutter"], segments=56, smooth=60).modifiers.new("t", "SOLIDIFY").thickness = 0.004
    lathe([(0.235, 0.0), (0.241, 0.0), (0.241, 0.018), (0.232, 0.022)], lamp, c["white"], segments=56)
    sphere(0.045, lamp + Vector((0, 0, 0.055)), material("lampbulb", (1, 0.9, 0.7), 0.4, glow=(1, 0.72, 0.40), power=6), segments=24)
    light("POINT", lamp + Vector((0, 0, 0.0)), 13, WARM, 0.06)


def fondue(at, c):
    at = Vector(at)
    lathe([(0, 0), (0.115, 0), (0.12, 0.008), (0.04, 0.012), (0, 0.012)], at, c["iron"], segments=40)
    lathe([(0, 0.012), (0.04, 0.012), (0.042, 0.045), (0.03, 0.05), (0, 0.05)], at, c["brass"], segments=30)
    sphere(0.016, at + Vector((0, 0, 0.066)), c["ember"], segments=14, scale=1).scale.z = 1.5
    for k in range(3):
        a = math.tau * k / 3 + 0.4
        way = Vector((math.cos(a), math.sin(a), 0))
        tube([at + way * 0.11 + Vector((0, 0, 0.006)), at + way * 0.118 + Vector((0, 0, 0.09)), at + way * 0.085 + Vector((0, 0, 0.102))], 0.0045, c["iron"])
    torus(0.095, 0.004, at + Vector((0, 0, 0.102)), c["iron"], segments=40, sides=8)
    pot = at + Vector((0, 0, 0.106))
    lathe([(0, 0), (0.088, 0), (0.112, 0.025), (0.122, 0.07), (0.120, 0.090), (0.112, 0.090), (0.108, 0.05), (0, 0.05)], pot, c["red"], segments=64, smooth=60)
    tube([pot + Vector((-0.115, 0, 0.066)), pot + Vector((-0.17, 0, 0.074)), pot + Vector((-0.235, 0, 0.088))], 0.013, c["red"])
    melted = [(0, 0.0705)] + [(r, 0.070 + 0.0016 * math.sin(r * 190)) for r in np.linspace(0.02, 0.111, 12)]
    lathe(melted, pot, material("fonduecheese", (0.80, 0.56, 0.17), 0.24, coat=0.5), segments=48, smooth=80)
    for k, a in enumerate((70, 190, 300)):
        way = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        grip, tip = pot + way * 0.225 + Vector((0, 0, 0.175)), pot + way * 0.035 + Vector((0, 0, 0.066))
        tube([tip, grip], 0.0018, c["steel"], smooth_path=False)
        tube([grip, grip + (grip - tip).normalized() * 0.085], 0.0062, c["deep"], smooth_path=False)


def supper(u, v, top, c):
    board = Vector((u - 0.43, v + 0.10, top))
    cylinder(0.155, 0.02, board + Vector((0, 0, 0.010)), c["deep"], segments=56, bevel=0.006)
    lathe([(0, 0), (0.17, 0), (0.175, 0.03), (0.17, 0.085), (0, 0.092)], board + Vector((-0.06, -0.06, 0.02)), c["cheese"], segments=20, sweep=62, rot=(0, 0, 15))
    lathe([(0.1708, 0), (0.176, 0.03), (0.1712, 0.086)], board + Vector((-0.06, -0.06, 0.02)), c["rind"], segments=20, sweep=62, rot=(0, 0, 15))
    for side in (15, 77):
        a = math.radians(side)
        o, w = board + Vector((-0.06, -0.06, 0.02)), Vector((math.cos(a), math.sin(a), 0)) * 0.17
        quad([o, o + w, o + w + Vector((0, 0, 0.086)), o + Vector((0, 0, 0.092))][:: 1 if side == 15 else -1], c["cheese"])
    basket = Vector((u + 0.40, v + 0.13, top))
    lathe([(0, 0.004), (0.10, 0.004), (0.135, 0.05), (0.15, 0.075), (0.142, 0.078), (0.125, 0.05), (0.09, 0.012), (0, 0.012)], basket, c["cane"], segments=44)
    sheet(lambda s, t: basket + Vector(((0.147 * (1 - (2 * abs(t - 0.5)) ** 6 * 0.15)) * (2 * s - 1), 0.147 * (2 * t - 1), 0.028 + 0.085 * max(abs(2 * s - 1), abs(2 * t - 1)) ** 2.4 + 0.006 * math.sin(s * 19) * math.sin(t * 15))), 30, 30, (0.33, 0.33), c["linen"], 0.002, "napkin")
    rng = random.Random(9)
    for k in range(17):
        a, r = k * 2.4, 0.024 * math.sqrt(k)
        piece = box((0.034, 0.034, 0.030), basket + Vector((r * math.cos(a), r * math.sin(a), 0.060 + 0.034 * (1 - r / 0.1) + 0.004 * (k % 3))), c["crumb"] if k % 3 else c["bread"], rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, 90)), bevel=0.005)
    loaf = sphere(0.115, (u + 0.44, v - 0.20, top + 0.055), c["bread"], segments=40)
    loaf.scale = (1.25, 0.9, 0.62)
    bottle = Vector((u - 0.18, v + 0.33, top))
    lathe([(0, 0), (0.038, 0), (0.039, 0.01), (0.039, 0.16), (0.030, 0.205), (0.0145, 0.25), (0.0145, 0.30), (0.0165, 0.302), (0.0165, 0.315), (0, 0.315)], bottle, material("fendantbottle", (0.035, 0.085, 0.030), 0.08, coat=0.7), segments=40, smooth=50)
    lathe([(0.0393, 0.055), (0.0393, 0.135)], bottle, material("fendantlabel", (0.80, 0.76, 0.62), 0.7), segments=30, sweep=200)
    for x, y in ((-0.05, 0.36), (0.20, 0.34), (-0.30, -0.25), (0.13, -0.34)):
        glass = Vector((u + x, v + y, top))
        lathe([(0, 0), (0.030, 0), (0.031, 0.003), (0.005, 0.008), (0.0045, 0.055), (0.018, 0.066), (0.031, 0.09), (0.033, 0.115), (0.029, 0.145)], glass, c["wine"], segments=36, smooth=60)
        lathe([(0, 0.0665), (0.018, 0.0675), (0.0295, 0.09), (0.0305, 0.100), (0, 0.100)], glass, material("glass_fendant", (0.80, 0.66, 0.25), 0.04, alpha=0.45), segments=30, smooth=60)
    bar = Vector((u - 0.10, v - 0.27, top + 0.006))
    box((0.165, 0.080, 0.009), bar, material("chocolatewrap", image="chocolatewrap", rough=0.35), rot=(0, 0, 14), bevel=0)
    picture(bar + Vector((0, 0, 0.0052)), 0.163, 0.079, (0, 0, 1), bpy.data.materials["chocolatewrap"], up=(-math.sin(math.radians(14)), math.cos(math.radians(14)), 0))
    dark = material("milkchocolate", (0.115, 0.045, 0.018), 0.32, coat=0.2)
    for i in range(3):
        for j in range(3):
            if (i, j) != (2, 2):
                x, y = 0.105 + 0.025 * i, (j - 1) * 0.0245
                a = math.radians(14)
                box((0.0242, 0.0238, 0.010), bar + Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 0.0)), dark, rot=(0, 0, 14), bevel=0.003)
    knife = Vector((u - 0.44, v - 0.20, top + 0.0085))
    turn = Matrix.Translation(knife) @ Matrix.Rotation(math.radians(-32), 4, "Z")
    plate(rounded(0.092, 0.025, 0.0125, 8), 0.016, turn, material("pocketknife", (0.55, 0.012, 0.016), 0.14, coat=0.6), bevel=0.003)
    for w, h in ((0.011, 0.0035), (0.0035, 0.011)):
        plate(rounded(w, h, 0.0003, 1, (0.022, 0)), 0.0174, turn, c["steel"], bevel=0)
    plate([(-0.046, 0.002), (-0.046, 0.0105), (-0.115, 0.0085), (-0.126, 0.002)], 0.0022, turn, c["steel"], bevel=0.0004)
    small = lambda x, y: Vector((u + x, v + y, top))
    for x, y in ((0.16, 0.22), (0.30, -0.36)):
        lathe([(0, 0), (0.055, 0), (0.092, 0.012), (0.095, 0.015), (0.088, 0.0155), (0.055, 0.005), (0, 0.005)], small(x, y), c["cream"], segments=48, smooth=60) if y < 0 else None


def bell(at, r, c, turn=0.0, strap=0.5, name="bell"):
    """A cast bell on its embroidered collar, hanging flat against the wall from a peg."""
    at = Vector(at)
    side, out = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0)), Vector((-math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
    wide, reach = r * 0.62, r * 1.05
    ring = [at + side * (reach * math.sin(a) * (1 - 0.25 * math.cos(a))) + Vector((0, 0, -strap / 2 + strap / 2 * math.cos(a))) for a in np.linspace(0, math.tau, 61)]
    vertices, uvs, faces = [], [], []
    run = 0.0
    for k, p in enumerate(ring):
        run += (p - ring[k - 1]).length if k else 0
        for s in (-1, 1):
            vertices.append(p + out * (s * wide / 2)), uvs.append(((s + 1) / 2, run / (wide * 8)))
    for k in range(60):
        faces.append((2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1))
    collar = mesh_object("collar", vertices, faces, uvs, c["strap"], 60)
    collar["keep_uv"] = True
    shell = collar.modifiers.new("t", "SOLIDIFY")
    shell.thickness, shell.offset = 0.006, 0
    low = at + Vector((0, 0, -strap))
    mouth = low + Vector((0, 0, -r * 1.75))
    box((r * 0.75, r * 0.22, r * 0.2), low + Vector((0, 0, -0.01)), c["bronze"], rot=(0, 0, turn), bevel=0.004)
    profile = [(r, 0), (r * 1.02, r * 0.05), (r * 0.93, r * 0.25), (r * 0.83, r * 0.6), (r * 0.76, r * 1.05), (r * 0.66, r * 1.35), (r * 0.42, r * 1.58), (0, r * 1.64)]
    inner = [(0, r * 1.52), (r * 0.6, r * 1.28), (r * 0.72, r * 0.6), (r * 0.9, 0)]
    lathe([*inner, *profile], mouth, c["bronze"], segments=64, smooth=50)
    for h in (0.42, 0.98):
        torus(r * (0.905 - 0.13 * h) * 1.0, r * 0.022, mouth + Vector((0, 0, r * h)), c["bronze"], segments=64, sides=8)
    tube([mouth + Vector((0, 0, r * 1.4)), mouth + Vector((0, 0, r * 0.1))], r * 0.045, c["iron"], smooth_path=False)
    sphere(r * 0.16, mouth + Vector((0, 0, r * 0.06)), c["iron"], segments=18)


def keepsakes(c):
    """Bells over the chest, the papercut by the door, skis and a sledge in the corner."""
    rail = 2.17
    slab(LEFT, 2.08, 0.032, rail - 0.05, 3.28, 0.062, rail + 0.05, c["deep"], bevel=0.01)
    for u, r, strap in ((2.28, 0.075, 0.36), (2.66, 0.125, 0.52), (3.06, 0.092, 0.42)):
        tube([LEFT(u, 0.06, rail), LEFT(u, 0.17, rail + 0.03)], 0.011, c["deep"], smooth_path=False)
        bell(LEFT(u, 0.115 + r * 0.32, rail + 0.018), r, c, 0, strap)
    chest(c)
    centre = Vector((ROOM + 0.05, -1.36, 1.56))
    picture(centre, 0.80, 0.60, (1, 0, 0), material("papercut", image="papercut", rough=0.7))
    for a, b, lo, hi in ((-0.44, 0.44, -0.34, -0.295), (-0.44, 0.44, 0.295, 0.34), (-0.44, -0.395, -0.34, 0.34), (0.395, 0.44, -0.34, 0.34)):
        slab(BEHIND, centre.y + a, 0.028, centre.z + lo, centre.y + b, 0.062, centre.z + hi, c["black"], bevel=0.005)
    slab(BEHIND, -1.95, 0.034, 0.88, -0.78, 0.055, 0.96, c["deep"], bevel=0.008)
    for v in (-1.80, -1.50, -1.20, -0.92):
        tube([BEHIND(v, 0.05, 0.92), BEHIND(v, 0.12, 0.945)], 0.010, c["deep"], smooth_path=False)
    rucksack((ROOM + 0.20, -1.78), c), walking_stick(c)
    skis(c), sledge(c), milk_can((6.62, 1.42), 1.0, c)


def rucksack(at, c):
    canvas_, tan = material("rucksackcanvas", scan="hessian_230", tile=0.3, tint=(0.55, 0.52, 0.36)), material("rucksackleather", scan="brown_leather", tile=0.4)
    u, v = at
    cushion((0.17, 0.34, 0.40), (u, v, 0.62), canvas_, puff=0.55, wrinkle=0.012, seed=71)
    cushion((0.08, 0.24, 0.17), (u + 0.105, v, 0.54), canvas_, puff=0.6, wrinkle=0.006, seed=72)
    sheet(lambda s, t: Vector((u - 0.08 + 0.20 * math.sin(t * math.pi * 0.62), v + (s - 0.5) * 0.31, 0.815 - 0.23 * max(t - 0.42, 0) / 0.58 + 0.025 * math.sin(math.pi * min(t / 0.5, 1)))), 14, 20, (0.31, 0.4), canvas_, 0.005, "flap")
    for s in (-1, 1):
        tube([(u + 0.105, v + s * 0.09, 0.74), (u + 0.158, v + s * 0.09, 0.62), (u + 0.155, v + s * 0.09, 0.50)], 0.007, tan)
    tube([(u - 0.06, v, 0.82), (u - 0.06, v, 0.93)], 0.006, tan)
    cylinder(0.055, 0.38, (u, v, 0.875), c["herdsman"], rot=(90, 0, 0), segments=28, bevel=0.012)


def walking_stick(c):
    v, u = -0.80, ROOM + 0.16
    tube([(u + 0.03, v, 0.0), (u, v, 0.80), (u, v, 0.90), (u + 0.03, v, 0.955), (u + 0.09, v, 0.955), (u + 0.115, v, 0.90)], 0.011, c["deep"])
    for k in range(3):
        box((0.004, 0.018, 0.026), (u + 0.018, v, 0.55 + 0.05 * k), [c["brass"], c["steel"], c["shutter"]][k], bevel=0.002)


def chest(c):
    u0, u1, v0, v1 = 2.12, 3.24, 2.78, HALF - 0.04
    collider(u0, v0, u1, HALF)
    span(u0, v0, 0.07, u1, v1, 0.50, c["arve"], bevel=0.008), span(u0 - 0.03, v0 - 0.03, 0.50, u1 + 0.03, v1, 0.545, c["deep"], bevel=0.012), span(u0 - 0.02, v0 - 0.02, 0, u1 + 0.02, v1, 0.075, c["deep"], bevel=0.01)
    picture(((u0 + u1) / 2, v0 - 0.0015, 0.285), 0.98, 0.245, (0, -1, 0), material("paintedgarland", image="paintedgarland", rough=0.5))
    book = Vector((2.46, 3.0, 0.547))
    box((0.30, 0.21, 0.018), book + Vector((0, 0, 0.009)), material("bookleather", scan="brown_leather", tile=0.4), rot=(0, 0, 6), bevel=0.003)
    picture(book + Vector((0, 0, 0.0186)), 0.145, 0.195, (0, 0, 1), material("gaestebuch", image="gaestebuch", rough=0.85), up=(-math.sin(math.radians(6)), math.cos(math.radians(6)), 0))
    toy_cow((2.98, 3.02, 0.546), 0.20, 205)


def toy_cow(at, long, turn, asset="toycow.glb"):
    """A cow whittled from one piece of wood, as every child here once had."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets" / "alps" / asset))
    fresh = [o for o in bpy.data.objects if o not in before]
    solid = [o for o in fresh if o.type == "MESH"]
    bpy.context.view_layer.update()
    points = np.array([(o.matrix_world @ v.co)[:] for o in solid for v in o.data.vertices])
    low, high = np.percentile(points, 0.2, 0), np.percentile(points, 99.8, 0)
    scale = long / max((high - low)[:2])
    into = place(at, (0, 0, turn), scale) @ Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]))
    for obj in solid:
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = into @ world
        obj["keep_uv"] = obj["scan"] = True
        obj.modifiers.new("fewer", "DECIMATE").ratio = min(1, 14000 / max(len(obj.data.polygons), 1))
        for slot in obj.material_slots:
            ignore_vertex_colours(slot.material)
            slot.material.name, slot.material["unlit"] = "whittledcow", False
    for obj in fresh:
        if obj not in solid:
            bpy.data.objects.remove(obj)


def skis(c):
    ash = material("skiash", scan="oak_veneer_01", tile=1.0, mapping="grain", tint=(1.0, 0.82, 0.6))
    for k, v in enumerate((2.62, 2.76)):
        path = [(0, 0), (0, 0.6), (0, 1.62), (-0.03, 1.80), (-0.10, 1.93)]
        vertices, wide = [], 0.042
        for x, z in path:
            for s in (-1, 1):
                for t in (0, 0.014):
                    vertices.append((FRONT - 0.055 - 0.13 * (1 - z / 2.0) + x * 0.9 - t, v + s * wide * (0.35 if z > 1.9 else 1), 0.01 + z))
        faces = []
        for j in range(len(path) - 1):
            a, b = 4 * j, 4 * j + 4
            faces += [(a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3), (a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2)]
        faces += [(0, 1, 3, 2), (4 * len(path) - 4, 4 * len(path) - 2, 4 * len(path) - 1, 4 * len(path) - 3)]
        ski = mesh_object("ski", vertices, faces, [(0, 0)] * len(vertices), ash, 40)
        for z in (0.78, 0.92):
            box((0.028, 0.10, 0.03), (FRONT - 0.055 - 0.13 * (1 - z / 2) - 0.022, v, z), material("bindingleather", scan="brown_leather", tile=0.4), bevel=0.006)
    for v in (2.90, 2.97):
        tube([(FRONT - 0.20, v, 0.01), (FRONT - 0.05, v, 1.32)], 0.009, c["cane"], smooth_path=False)
        torus(0.055, 0.006, (FRONT - 0.185, v, 0.10), c["cane"], rot=(0, 8, 0), segments=30, sides=8)
    collider(FRONT - 0.32, 2.5, FRONT, HALF)


def sledge(c):
    """A Davos sledge stood on end against the wall."""
    wood, runner = material("sledgeash", scan="oak_veneer_01", tile=0.9, mapping="grain", tint=(1.0, 0.80, 0.55)), c["iron"]
    base = Matrix.Translation((5.98 + 0.28, HALF - 0.10, 0.02)) @ Matrix.Rotation(math.radians(8), 4, "X")
    parts = []
    for s in (-1, 1):
        x = s * 0.165
        parts.append(tube([(x, 0, 0.0), (x, 0, 0.85), (x * 0.98, -0.03, 0.97), (x * 0.94, -0.12, 1.045), (x * 0.9, -0.20, 1.02)], 0.013, wood))
        parts.append(tube([(x, 0.012, 0.0), (x, 0.012, 0.85), (x * 0.98, -0.018, 0.985)], 0.004, runner))
        for z in (0.16, 0.60):
            parts.append(tube([(x, -0.005, z), (x * 0.82, -0.19, z)], 0.012, wood, smooth_path=False))
    for z in (0.16, 0.60):
        parts.append(tube([(-0.165, -0.185, z), (0.165, -0.185, z)], 0.013, wood, smooth_path=False))
    for k in range(7):
        parts.append(box((0.028, 0.012, 0.86), (-0.135 + 0.045 * k, -0.205, 0.41), wood, bevel=0.004))
    parts.append(laid_rope([Vector((-0.15, -0.20, 1.02)), Vector((-0.07, -0.25, 0.86)), Vector((0.02, -0.26, 0.80)), Vector((0.10, -0.25, 0.88)), Vector((0.15, -0.20, 1.02))], 0.010))
    moved(parts, base)
    collider(6.0, HALF - 0.36, 6.5, HALF)


def milk_can(at, scale, c):
    u, v = at
    lathe([(r * scale, z * scale) for r, z in ((0, 0), (0.135, 0), (0.14, 0.012), (0.14, 0.36), (0.13, 0.40), (0.085, 0.47), (0.078, 0.52), (0.095, 0.55), (0.095, 0.565), (0.083, 0.565), (0.07, 0.52), (0, 0.50))], (u, v, 0), c["tin"], segments=56, smooth=40)
    for z in (0.07, 0.31):
        torus(0.1405 * scale, 0.004 * scale, (u, v, z * scale), c["tin"], segments=56, sides=8)
    for s in (-1, 1):
        tube([(u, v + s * 0.135 * scale, 0.36 * scale), (u, v + s * 0.185 * scale, 0.40 * scale), (u, v + s * 0.17 * scale, 0.47 * scale), (u, v + s * 0.10 * scale, 0.47 * scale)], 0.0065 * scale, c["tin"])
    collider(u - 0.16, v - 0.16, u + 0.16, v + 0.16)


def dresser(c):
    """A painted farmhouse dresser with the summer's cheeses on it."""
    u0, u1, back, front = 0.60, 1.98, -HALF + 0.04, -HALF + 0.52
    collider(u0 - 0.03, -HALF, u1 + 0.03, front + 0.03)
    out = lambda x, y, z: Vector((x, -HALF + y, z))
    span(u0, back, 0.08, u1, front, 0.88, c["arve"], bevel=0.008), span(u0 - 0.03, back, 0.0, u1 + 0.03, front + 0.02, 0.09, c["deep"], bevel=0.01), span(u0 - 0.04, back, 0.88, u1 + 0.04, front + 0.035, 0.925, c["deep"], bevel=0.012)
    for k in range(3):
        a, b = u0 + 0.05 + 0.4367 * k, u0 + 0.05 + 0.4367 * k + 0.405
        slab(out, a, 0.52, 0.13, b, 0.535, 0.84, c["deep"], bevel=0.006)
        picture(((a + b) / 2, front + 0.0165, 0.485), 0.33, 0.62, (0, 1, 0), material("paintedpanel2" if k == 1 else "paintedpanel", image="paintedpanel2" if k == 1 else "paintedpanel", rough=0.5))
        sphere(0.014, (b - 0.022, front + 0.028, 0.50), c["brass"], segments=16)
    for u in (u0, u1 - 0.035):
        span(u, back, 0.925, u + 0.035, back + 0.27, 2.12, c["arve"], bevel=0.006)
    span(u0, back, 0.925, u1, back + 0.012, 2.12, c["arve"], bevel=0)
    for z in (1.30, 1.70):
        span(u0 + 0.035, back + 0.012, z - 0.028, u1 - 0.035, back + 0.26, z, c["deep"], bevel=0.005)
    span(u0 - 0.05, back, 2.12, u1 + 0.05, back + 0.33, 2.19, c["deep"], bevel=0.014)
    crown = [(0.69 * x, 0.12 * math.cos(x * math.pi / 2) ** 1.4) for x in np.linspace(1, -1, 25)]
    plate([(-0.69, -0.02), (0.69, -0.02), *crown], 0.03, Matrix.Translation(((u0 + u1) / 2, back + 0.27, 2.20)) @ Matrix.Rotation(math.pi / 2, 4, "X"), c["arve"], bevel=0.006, holes=[heart(0.035, (0, 0.045))])
    wheel = lambda u, v, z, r, tall: lathe([(0, 0), (r * 0.93, 0), (r * 0.985, tall * 0.15), (r, tall * 0.5), (r * 0.985, tall * 0.85), (r * 0.93, tall), (0, tall)], (u, v, z), c["rind"], segments=64, smooth=50)
    wheel(0.92, -HALF + 0.30, 0.925, 0.185, 0.105), wheel(0.925, -HALF + 0.295, 1.031, 0.17, 0.095)
    lathe([(0, 0), (0.16, 0), (0.166, 0.03), (0.16, 0.10), (0, 0.105)], (1.60, -HALF + 0.27, 0.925), c["cheese"], segments=48, sweep=275, rot=(0, 0, 135))
    lathe([(0.1605, 0.0), (0.1665, 0.03), (0.1605, 0.10)], (1.60, -HALF + 0.27, 0.925), c["rind"], segments=48, sweep=275, rot=(0, 0, 135))
    for a in (135, 50):
        o, w = Vector((1.60, -HALF + 0.27, 0.925)), Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.16
        quad([o, o + w, o + w + Vector((0, 0, 0.10)), o + Vector((0, 0, 0.105))][:: 1 if a == 50 else -1], c["cheese"])
    lathe([(0, 0), (0.05, 0), (0.075, 0.05), (0.078, 0.11), (0.05, 0.17), (0.045, 0.20), (0.056, 0.225), (0.05, 0.225), (0.04, 0.20), (0, 0.19)], (1.27, -HALF + 0.22, 0.925), c["cream"], segments=44, smooth=60)
    tube([(1.27 + 0.05, -HALF + 0.22, 1.12), (1.27 + 0.105, -HALF + 0.22, 1.11), (1.27 + 0.11, -HALF + 0.22, 1.04), (1.27 + 0.076, -HALF + 0.22, 0.99)], 0.008, c["cream"])
    for k in range(4):
        u = 0.80 + 0.33 * k
        dish = lathe([(0, 0), (0.07, 0), (0.115, 0.012), (0.12, 0.018), (0.11, 0.018), (0.065, 0.006), (0, 0.006)], (0, 0, 0), c["cream"], segments=56, smooth=60)
        dish.matrix_world = Matrix.Translation((u, -HALF + 0.095, 1.425)) @ Matrix.Rotation(math.radians(-78), 4, "X")
        torus(0.108, 0.003, (0, 0, 0), c["shutter"], segments=56, sides=6).matrix_world = Matrix.Translation((u, -HALF + 0.112, 1.428)) @ Matrix.Rotation(math.radians(-78), 4, "X")
    for k in range(5):
        u = 0.76 + 0.265 * k
        if k % 2:
            lathe([(0, 0), (0.04, 0), (0.044, 0.01), (0.044, 0.085), (0.039, 0.085), (0.038, 0.012), (0, 0.012)], (u, -HALF + 0.18, 1.70), c["red"] if k == 1 else c["green"], segments=36)
            tube([(u + 0.042, -HALF + 0.18, 1.77), (u + 0.075, -HALF + 0.18, 1.765), (u + 0.072, -HALF + 0.18, 1.725), (u + 0.042, -HALF + 0.18, 1.72)], 0.0055, c["red"] if k == 1 else c["green"])
        else:
            lathe([(0, 0), (0.052, 0), (0.055, 0.01), (0.055, 0.12), (0.045, 0.135), (0, 0.135)], (u, -HALF + 0.17, 1.70), material(f"preserve{k}", [(0.30, 0.02, 0.02), (0, 0, 0), (0.55, 0.22, 0.02), (0, 0, 0), (0.10, 0.02, 0.09)][k], 0.12, coat=0.7), segments=36)
            lathe([(0, 0.17), (0.05, 0.168), (0.06, 0.15), (0.066, 0.115)], (u, -HALF + 0.17, 1.70), c["check"], segments=36, smooth=60)


def cuckoo_clock(c):
    """A little carved house with leaves, a bird behind the shutter, pine-cone weights and a leaf for a pendulum."""
    u, z, y0 = 4.10, 1.80, 0.036
    at = lambda x, y, h: RIGHT(u + x, y0 + y, z + h)
    body = lambda x0, y_0, h0, x1, y_1, h1, mat, **k: slab(RIGHT, u + x0, y0 + y_0, z + h0, u + x1, y0 + y_1, z + h1, mat, **k)
    body(-0.125, 0, -0.15, 0.125, 0.125, 0.115, c["leaf"], bevel=0.005)
    face = Matrix.Translation(at(0, 0.11, 0.115)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    plate([(-0.125, 0), (0.125, 0), (0, 0.105)], 0.03, face, c["leaf"], bevel=0.003, holes=[[(-0.024, 0.006), (0.024, 0.006), (0.024, 0.052), (0.0, 0.066), (-0.024, 0.052)]])
    for s in (-1, 1):
        roof = box((0.205, 0.175, 0.014), (0, 0, 0), c["leaf"], bevel=0.004)
        roof.matrix_world = Matrix.Translation(at(s * 0.083, 0.075, 0.178)) @ Matrix.Rotation(math.radians(s * 40), 4, "Y")
        for k in range(5):
            t = (k + 0.5) / 5
            leafy = sphere(0.021, at(s * (0.02 + 0.145 * t), 0.165, 0.222 - 0.122 * t), c["deep"], segments=14)
            leafy.scale = (1.3, 0.4, 0.9)
        for h, r in ((0.05, 0.030), (-0.03, 0.034), (-0.11, 0.030)):
            for turn in (-40, 0, 40):
                leafy = sphere(r, at(s * (0.128 + 0.012 * math.cos(math.radians(turn))), 0.132, h + 0.018 * math.sin(math.radians(turn))), c["deep"], segments=14)
                leafy.scale, leafy.rotation_euler = (1.15, 0.34, 0.55), (0, math.radians(-s * turn), 0)
    perch = at(0, 0.155, 0.255)
    carved = sphere(0.026, perch, c["deep"], segments=20)
    carved.scale = (1.5, 0.8, 0.85)
    sphere(0.016, perch + Vector((0.040, 0, 0.022)), c["deep"], segments=16)
    dial = lathe([(0, 0.0), (0.066, 0.0), (0.070, 0.004), (0.066, 0.008), (0, 0.008)], (0, 0, 0), c["leaf"], segments=48)
    dial.matrix_world = Matrix.Translation(at(0, 0.125, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    picture(at(0, 0.1338, 0.0), 0.133, 0.133, (0, 1, 0), material("cuckoodial", image="cuckoodial", rough=0.5))
    ivory = material("clockivory", (0.80, 0.74, 0.60), 0.5)
    hands = {}
    for name, long, wide, y in (("hand_hour", 0.030, 0.0058, 0.1365), ("hand_minute", 0.048, 0.0045, 0.1390)):
        pointer = plate([(-wide * 0.5, -0.008), (wide * 0.5, -0.008), (wide * 0.5, long * 0.55), (wide * 1.3, long * 0.68), (0, long), (-wide * 1.3, long * 0.68), (-wide * 0.5, long * 0.55)], 0.0016, Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), ivory, bevel=0)
        hands[name] = (join_parts([pointer], name, at(0, y, 0)), at(0, y, 0))
    sphere(0.004, at(0, 0.1405, 0), c["brass"], segments=12)
    shutter = plate([(0, 0.006), (0.048, 0.006), (0.048, 0.052), (0.024, 0.066), (0, 0.052)], 0.004, Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["deep"], bevel=0)
    lid = join_parts([shutter], "cuckoo_shutter", at(-0.024, 0.128, 0.115))
    body(-0.026, 0.02, 0.119, 0.026, 0.094, 0.186, c["black"], bevel=0)
    grey, belly = material("cuckoogrey", (0.17, 0.20, 0.25), 0.6), material("cuckoobelly", (0.70, 0.62, 0.48), 0.6)
    bird = []
    for r, spot, squash, mat in ((0.0115, (0, 0, 0.012), (0.85, 1.7, 0.9), grey), (0.0098, (0, 0.004, 0.0095), (0.8, 1.5, 0.85), belly), (0.0085, (0, 0.019, 0.022), (1, 1, 1), grey)):
        lump = sphere(r, spot, mat, segments=18)
        lump.scale = squash
        bird.append(lump)
    beak = cylinder(0.0032, 0.012, (0, 0.031, 0.021), material("cuckoobeak", (0.7, 0.35, 0.04), 0.5), rot=(-90, 0, 0), segments=12, bevel=0, top=0.0004)
    bird += [beak, *[sphere(0.0013, (s * 0.0065, 0.0235, 0.0245), c["black"], segments=8) for s in (-1, 1)], box((0.012, 0.024, 0.003), (0, -0.026, 0.012), grey, rot=(14, 0, 0), bevel=0.001), box((0.004, 0.06, 0.004), (0, -0.03, 0.0), c["deep"], bevel=0)]
    cuckoo = join_parts(bird, "cuckoo", at(0, 0.062, 0.128))
    rod = [cylinder(0.0022, 0.24, (0, 0, -0.12), c["brass"], segments=10, bevel=0)]
    for turn in (-36, 0, 36):
        a = math.radians(turn)
        leafy = sphere(0.030, (0.026 * math.sin(a), 0, -0.245 - 0.020 * math.cos(a)), c["deep"], segments=20)
        leafy.scale, leafy.rotation_euler = (0.52, 0.22, 1.15), (0, -a, 0)
        rod.append(leafy)
    pendulum = join_parts(rod, "clock_pendulum", at(0, 0.040, -0.13))
    for s, drop in ((-1, 0.62), (1, 0.47)):
        tube([at(s * 0.045, 0.075, -0.15), at(s * 0.045, 0.075, -drop)], 0.0016, c["brass"], smooth_path=False)
        cone = at(s * 0.045, 0.075, -drop - 0.13)
        lathe([(0, 0), (0.012, 0.004), (0.022, 0.03), (0.024, 0.06), (0.018, 0.10), (0.008, 0.128), (0, 0.13)], cone, c["iron"], segments=24)
        for row in range(7):
            for k in range(9):
                a, t = math.tau * (k + 0.5 * (row % 2)) / 9, (row + 0.6) / 7.4
                r = 0.0235 * math.sin(math.pi * (0.16 + 0.76 * t)) ** 0.8
                scale = sphere(0.0066, cone + Vector((r * math.cos(a), r * math.sin(a), 0.13 * t)), c["leaf"], segments=8)
                scale.scale.z = 0.7
    places = {"cuckoo": at(0, 0.062, 0.128), "cuckoo_shutter": at(-0.024, 0.128, 0.115), "clock_pendulum": at(0, 0.040, -0.13), **{name: spot for name, (_, spot) in hands.items()}}
    return [cuckoo, lid, pendulum, *[leaf for leaf, _ in hands.values()]], places


def balcony(c):
    """Boards, a fretted rail, boxes for geraniums and steps down into the grass."""
    deep, half, rail = FRONT + GALLERY["deep"], GALLERY["half"], GALLERY["rail"]
    count = 11
    for k in range(count):
        a = FRONT + WALL + 0.02 + (GALLERY["deep"] - WALL - 0.02) * k / count
        span(a + 0.003, -half, -0.045, a + (GALLERY["deep"] - WALL - 0.02) / count - 0.003, half, 0.0, c["grey"], bevel=0.005)
    span(FRONT - 0.02, -0.62, -0.045, FRONT + WALL + 0.02, 0.62, 0.0, c["deep"], bevel=0.004)
    for v in np.linspace(-half + 0.1, half - 0.1, 6):
        span(FRONT, v - 0.07, -0.25, deep + 0.10, v + 0.07, -0.05, c["burnt"], bevel=0.012)
        box((0.10, 0.10, 1.25), (FRONT + 0.60, v, -0.66), c["burnt"], rot=(0, 48, 0), bevel=0.01)
    span(deep - 0.05, -half - 0.02, -0.20, deep + 0.05, half + 0.02, -0.045, c["burnt"], bevel=0.012)
    boards = lambda a, b, frame: [plank(frame, a + (b - a) * (k + 0.5) / round((b - a) / 0.150), (b - a) / round((b - a) / 0.150), c) for k in range(round((b - a) / 0.150))]
    out, left, right = lambda x, y, z: Vector((deep - y, x, z)), lambda x, y, z: Vector((x, half - y, z)), lambda x, y, z: Vector((x, -half + y, z))
    boards(-half, half, out), boards(FRONT + 0.22, deep, right)
    for frame, a, b in ((out, -half - 0.05, half + 0.05), (right, FRONT + 0.2, deep)):
        slab(frame, a, -0.055, rail - 0.055, b, 0.075, rail, c["burnt"], bevel=0.014), slab(frame, a, -0.035, 0.10, b, 0.045, 0.17, c["burnt"], bevel=0.008)
    for u, v in ((deep, -half), (deep, half), (FRONT + 0.26, half), (FRONT + 0.26, -half), (deep, -1.55), (deep, 1.55)):
        roofed = u > 8
        top = under_roof(v) - 0.02 if roofed else rail + 0.06
        span(u - 0.065, v - 0.065, -0.05, u + 0.065, v + 0.065, top, c["burnt"], bevel=0.018)
        if roofed and abs(v) < 4:
            for s in (-1, 1):
                box((0.075, 0.62, 0.085), (u, v + s * 0.20, top - 0.24), c["burnt"], rot=(s * 45, 0, 0), bevel=0.01)
    collider(deep - 0.07, -half - 0.05, deep + 0.10, half + 0.05), collider(FRONT + 0.1, -half - 0.08, deep, -half + 0.07)
    collider(FRONT, half - 0.05, STAIR["u"][0], half + 0.12), collider(STAIR["u"][1], half - 0.05, deep + 0.1, half + 0.12)
    boxes = []
    for v0, v1 in ((-4.15, -2.90), (-2.72, -1.68), (-1.40, -0.12), (0.12, 1.40), (1.68, 2.72), (2.90, 4.15)):
        span(deep + 0.065, v0, rail - 0.31, deep + 0.30, v1, rail - 0.10, c["burnt"], bevel=0.008)
        span(deep + 0.08, v0 + 0.015, rail - 0.12, deep + 0.285, v1 - 0.015, rail - 0.108, c["soil"], bevel=0)
        boxes.append([deep + 0.18, v0, v1, rail - 0.11])
    for x0, x1 in FRONT_WINDOWS:
        span(FRONT + 0.30, x0 + 0.02, SILL - 0.21, FRONT + 0.47, x1 - 0.02, SILL - 0.03, c["burnt"], bevel=0.008), span(FRONT + 0.31, x0 + 0.03, SILL - 0.05, FRONT + 0.46, x1 - 0.03, SILL - 0.04, c["soil"], bevel=0)
        for x in (x0 + 0.2, x1 - 0.2):
            span(FRONT + 0.2, x - 0.02, SILL - 0.27, FRONT + 0.46, x + 0.02, SILL - 0.21, c["iron"], bevel=0.003)
        boxes.append([FRONT + 0.385, x0 + 0.03, x1 - 0.03, SILL - 0.04])
    steps(c)
    return boxes


def plank(frame, x, wide, c):
    """One board of the rail with half a tulip cut from each edge and a heart in the middle."""
    w = wide / 2 - 0.002
    edge = [(w, 0), (w, 0.15), (w - 0.022, 0.19), (w - 0.036, 0.25), (w - 0.018, 0.31), (w, 0.33), (w, 0.50), (w - 0.026, 0.54), (w - 0.026, 0.60), (w, 0.64), (w, 0.80)]
    outline = edge + [(-a, b) for a, b in reversed(edge)]
    plate(outline, 0.024, upright(frame)(x, 0.01, 0.13), c["burnt"], bevel=0.003, holes=[heart(0.032, (0, 0.43), 20)])


def steps(c):
    u0, u1 = STAIR["u"]
    rise = -SOIL / STAIR["steps"]
    for k in range(1, STAIR["steps"]):
        z, v = -rise * k, STAIR["v"] + STAIR["tread"] * (k - 1)
        span(u0, v + 0.02, z - 0.05, u1, v + STAIR["tread"] + 0.05, z, c["grey"], bevel=0.008)
    long = STAIR["tread"] * STAIR["steps"]
    for u in (u0 + 0.02, u1 - 0.02):
        slope = math.atan2(-SOIL, long)
        box((0.055, math.hypot(long, SOIL) + 0.1, 0.24), (u, STAIR["v"] + long / 2 + 0.02, SOIL / 2 - 0.10), c["burnt"], rot=(-math.degrees(slope), 0, 0), bevel=0.008)
    for u in (u0, u1):
        a, b = Vector((u, STAIR["v"] + 0.05, 0.92)), Vector((u, STAIR["v"] + long - 0.12, SOIL + 1.0))
        tube([a, b], 0.028, c["burnt"], smooth_path=False)
        tube([a - Vector((0, 0, 0.42)), b - Vector((0, 0, 0.42))], 0.020, c["burnt"], smooth_path=False)
        span(u - 0.04, b.y - 0.04, SOIL - 0.3, u + 0.04, b.y + 0.04, SOIL + 1.08, c["burnt"], bevel=0.01), span(u - 0.05, STAIR["v"] - 0.05, -0.05, u + 0.05, STAIR["v"] + 0.05, 1.02, c["burnt"], bevel=0.012)
        collider(u - 0.06, STAIR["v"] - 0.05, u + 0.06, b.y + 0.06)


def underneath(c):
    """Whitewashed masonry under the timber, with a cellar door and split logs stacked beside it."""
    for frame in (RIGHT, LEFT):
        slab(frame, -0.2, -WALL - 0.12, SOIL - 2.6, FRONT + WALL, 0.1, -0.1, c["lime"], bevel=0.02)
    span(FRONT - 0.1, -HALF - WALL - 0.12, SOIL - 0.6, FRONT + WALL + 0.12, HALF + WALL + 0.12, -0.1, c["lime"], bevel=0.02)
    face = FRONT + WALL + 0.12
    for row in range(5):
        for k in range(16):
            r = 0.075 + 0.012 * math.sin(k * 7 + row * 3)
            cylinder(r, 0.42, (face + 0.24, -3.55 + 0.165 * k + 0.08 * (row % 2), SOIL + 0.06 + 0.075 + row * 0.142), material("stackedlog", scan="cabinlog", tile=0.8, tint=(0.6, 0.5, 0.42)) , rot=(0, 90, 0), segments=12, bevel=0.003)


def alphorn(c):
    """Three and a half metres of spruce, waiting on the balcony with its bell on the boards."""
    u = FRONT + GALLERY["deep"] - 0.40
    start, end = Vector((u, -0.95, 0.98)), Vector((u, -3.72, 0.15))
    path, radii = [], []
    for t in np.linspace(0, 1, 40):
        path.append(start.lerp(end, t)), radii.append(0.0125 + 0.030 * t**1.35)
    for k in range(1, 15):
        t = k / 14
        path.append(end + Vector((0, -0.30 * math.sin(t * 1.35) , -0.055 * math.sin(math.pi * t) + 0.27 * t**2.0))), radii.append(0.0425 + 0.100 * t**2.4)
    around, vertices, uvs, faces = 40, [], [], []
    run = 0
    for k, (p, r) in enumerate(zip(path, radii)):
        ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = Vector((1, 0, 0))
        up = side.cross(ahead).normalized()
        run += (p - path[k - 1]).length if k else 0
        for j in range(around + 1):
            a = math.tau * j / around
            vertices.append(p + side * r * math.cos(a) + up * r * math.sin(a)), uvs.append((j / around * 0.4, run / 0.8))
    for k in range(len(path) - 1):
        faces += [(k * (around + 1) + j, k * (around + 1) + j + 1, (k + 1) * (around + 1) + j + 1, (k + 1) * (around + 1) + j) for j in range(around)]
    horn = mesh_object("alphorn", vertices, faces, uvs, c["horn"], 180)
    shell = horn.modifiers.new("t", "SOLIDIFY")
    shell.thickness, shell.offset = 0.006, 1
    for t in (0.02, 0.12, 0.34, 0.36, 0.66, 0.68, 0.96):
        k = round(t * 39)
        band = torus(radii[k] + 0.002, 0.0045, path[k], c["cane"], segments=30, sides=8)
        band.rotation_mode, band.rotation_quaternion = "QUATERNION", (end - start).to_track_quat("Z", "X")
    lathe([(0, 0), (0.016, 0), (0.019, 0.02), (0.012, 0.045), (0, 0.045)], start - (end - start).normalized() * 0.03, c["deep"], segments=20).rotation_euler = (end - start).to_track_quat("Z", "X").to_euler()
    for s in (-1, 1):
        tube([(u + s * 0.12, -1.52, 0.0), (u, -1.50, 0.80)], 0.013, c["deep"], smooth_path=False)
    box((0.30, 0.13, 0.03), (u, -3.92, 0.015), c["deep"], bevel=0.006)
    collider(u - 0.16, -4.2, u + 0.2, -0.95)
    return [start, end]


def front_door(c):
    """The way out: planks, a heart to see through, and glass above."""
    parts, half, tall = [], DOOR["half"] - 0.026, DOOR["tall"] - 0.028
    for a, b in ((-half, -half + 0.12), (half - 0.12, half)):
        parts.append(span(0, a, 0.012, 0.045, b, tall, c["deep"], bevel=0.005))
    for z0, z1 in ((0.012, 0.16), (0.88, 1.0), (tall - 0.12, tall)):
        parts.append(span(0, -half + 0.12, z0, 0.045, half - 0.12, z1, c["deep"], bevel=0.005))
    planks = 6
    for k in range(planks):
        a = -half + 0.12 + (2 * half - 0.24) * k / planks
        parts.append(span(0.010, a + 0.0015, 0.15, 0.036, a + (2 * half - 0.24) / planks - 0.0015, 0.89, c["arve"], bevel=0.004))
    parts.append(span(0.012, -0.011, 0.99, 0.034, 0.011, tall - 0.11, c["deep"], bevel=0.003)), parts.append(span(0.013, -half + 0.11, 1.46, 0.033, half - 0.11, 1.482, c["deep"], bevel=0.003))
    parts.append(span(0.021, -half + 0.11, 0.99, 0.025, half - 0.11, tall - 0.11, c["glass"], bevel=0))
    for x in (-0.004, 0.046):
        parts.append(plate(heart(0.11, (0, 0.52)), 0.012, Matrix.Translation((x, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["shutter"], bevel=0.003))
        s = -1 if x < 0 else 1
        parts.append(span(min(x, x + s * 0.008), -half + 0.035, 0.98, max(x, x + s * 0.008), -half + 0.075, 1.16, c["iron"], bevel=0.003))
        parts.append(tube([(x + s * 0.01, -half + 0.055, 1.07), (x + s * 0.045, -half + 0.055, 1.07), (x + s * 0.05, -half + 0.15, 1.065)], 0.0075, c["iron"], resolution=4))
    return parts


def inner_leaf(c):
    """The chalet's side of the hotel's door."""
    parts = [span(-0.041, -0.455, 0.004, -0.004, 0.455, 2.095, c["deep"], bevel=0.003)]
    for k in range(6):
        v = -0.45 + 0.15 * k
        parts.append(span(-0.004, v + 0.0015, 0.006, 0.014, v + 0.1485, 2.092, c["arve"], bevel=0.004))
    for z in (0.24, 1.86):
        parts.append(span(0.014, -0.43, z - 0.06, 0.034, 0.43, z + 0.06, c["deep"], bevel=0.007))
        parts.append(studs([(0.034, -0.36 + 0.12 * k, z) for k in range(7)], (1, 0, 0), 0.010, c["iron"]))
    parts.append(plate(heart(0.12, (0, 1.42)), 0.014, Matrix.Translation((0.019, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["shutter"], bevel=0.004))
    parts.append(span(0.014, 0.33, 0.94, 0.022, 0.41, 1.2, c["iron"], bevel=0.003)), parts.append(tube([(0.02, 0.37, 1.06), (0.068, 0.37, 1.06), (0.075, 0.26, 1.055)], 0.0085, c["iron"], resolution=4))
    return join_leaf(parts, "door_103_inner", (0, -0.455, 0))


def house():
    """Builds it all and returns the parts that move, with the places the browser needs."""
    c = stuff()
    side_wall(RIGHT, SIDE_WINDOWS, c), side_wall(LEFT, (), c)
    gable(BEHIND, [(-0.50, 0.50, 0, 2.12)], c, solid=False)
    gable(AHEAD, [(-DOOR["half"], DOOR["half"], 0, DOOR["tall"]), *[(a, b, SILL, HEAD) for a, b in FRONT_WINDOWS]], c)
    for a, b in FRONT_WINDOWS:
        window(AHEAD, a, b, c)
    edge, top = DOOR["half"], DOOR["tall"]
    for s in (-1, 1):
        slab(AHEAD, min(s * (edge - 0.022), s * (edge + 0.09)), -WALL - 0.07, 0, max(s * (edge - 0.022), s * (edge + 0.09)), 0.004, top + 0.01, c["deep"], bevel=0.006)
        slab(AHEAD, min(s * (edge + 0.005), s * (edge + 0.10)), 0.0, 0, max(s * (edge + 0.005), s * (edge + 0.10)), 0.05, top + 0.01, c["deep"], bevel=0.006)
    slab(AHEAD, -edge - 0.13, -WALL - 0.08, top - 0.022, edge + 0.13, 0.004, top + 0.13, c["deep"], bevel=0.01)
    slab(AHEAD, -edge - 0.13, 0.0, top + 0.005, edge + 0.13, 0.055, top + 0.13, c["deep"], bevel=0.01)
    for v0, v1, z0, z1 in ((-0.50, -0.452, 0, 2.12), (0.452, 0.50, 0, 2.12), (-0.50, 0.50, 2.09, 2.12)):
        span(-0.02, v0, z0, ROOM + 0.04, v1, z1, c["deep"], bevel=0.004)
    for s in (-1, 1):
        slab(BEHIND, min(s * 0.46, s * 0.57), 0.01, 0, max(s * 0.46, s * 0.57), 0.06, 2.12, c["deep"], bevel=0.008)
    slab(BEHIND, -0.62, 0.01, 2.10, 0.62, 0.075, 2.24, c["deep"], bevel=0.01)
    span(-0.02, -0.455, -0.045, ROOM + 0.01, 0.455, 0.0, c["deep"], bevel=0.003)
    floor(c), ceiling(c), stove(c), bed(c), corner(c), dresser(c), keepsakes(c)
    moving_parts, places = cuckoo_clock(c)
    outline = []
    for k in range(80):
        a = math.tau * k / 80
        outline.append(((0.78 + 0.18 * math.cos(4 * a + 0.4) + 0.06 * math.sin(7 * a)) * 1.05 * math.cos(a), (0.62 + 0.13 * math.cos(4 * a + 0.4) + 0.05 * math.sin(5 * a)) * math.sin(a)))
    plate(outline, 0.008, Matrix.Translation((3.05, -0.62, 0.0045)) @ Matrix.Rotation(math.radians(18), 4, "Z"), c["hide"], bevel=0.002)
    boxes = balcony(c)
    underneath(c)
    horn = alphorn(c)
    leaf = join_parts(front_door(c), "door_alp", (FRONT + 0.002, 0, 0))
    places |= {"door_alp": Vector((FRONT, DOOR["half"] - 0.022, 0)), "caquelon": Vector((5.69, -2.2, 0.95)), "horn": horn}
    return [inner_leaf(c), leaf, *moving_parts], places, boxes
