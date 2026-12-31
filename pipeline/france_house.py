"""The apartment itself: painted panelling picked out in gold, a parquet floor, a marble chimney piece, three tall windows and the balcony they open on."""

import os

import numpy as np
from castle_house import along, oblong, standing, turned_to, tube
from chalet_house import slab, upright
from corridor_door import join_leaf
from disco_house import surface
from france_plan import *
from kit import *
from kit import _link

SHOWN = os.environ.get("PREVIEW") == "1"
EMBER, CANDLE, SHADE, DUSK, GILDED = (1.0, 0.42, 0.13), (1.0, 0.72, 0.42), (1.0, 0.62, 0.32), (0.36, 0.52, 1.0), (1.0, 0.60, 0.22)
RIGHT = lambda x, y, z: Vector((x, -HALF + y, z))
LEFT = lambda x, y, z: Vector((x, HALF - y, z))
AHEAD = lambda x, y, z: Vector((FRONT - y, x, z))
BEHIND = lambda x, y, z: Vector((BACK + y, x, z))
OUTSIDE = lambda x, y, z: Vector((FRONT + THICK + y, x, z))


def lamp(kind, at, energy, colour, channel, **options):
    """The fire, the chandelier and the small lamps keep to a channel of one light map each, to be coloured and dimmed live."""
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group="lamps", **options)


def stuff():
    return {
        "panel": material("boiserie", (0.60, 0.625, 0.60), 0.46),
        "trim": material("boiserietrim", (0.68, 0.695, 0.66), 0.42),
        "gilt": material("castlegold", (0.83, 0.57, 0.24), 0.27, 1.0),
        "plaster": material("parisplaster", (0.80, 0.785, 0.74), 0.85),
        "parquet": material("chevrons", scan="herringbone_parquet", tile=1.9, mapping="world", tint=(0.80, 0.66, 0.52)),
        "marble": material("carrara", scan="heavenmarble", tile=1.6, tint=(0.98, 0.96, 0.93)),
        "floor": material("cabochon", scan="cabochon", tile=0.84, mapping="world"),
        "soot": material("parissoot", (0.016, 0.013, 0.012), 0.95),
        "brass": material("parisbrass", (0.80, 0.58, 0.25), 0.22, 1.0),
        "iron": material("parisiron", (0.022, 0.023, 0.026), 0.45, 0.6),
        "steel": material("parissteel", (0.75, 0.75, 0.76), 0.16, 1.0),
        "stone": material("parisstone", scan="parisstone", tile=2.6, mapping="world"),
        "plain": material("parisashlar", scan="parisstone", tile=2.6, tint=(1.05, 1.04, 1.02)),
        "zinc": material("zinc", scan="zinc", tile=2.0, mapping="world"),
        "glass": material("glass_paris", (0.9, 0.95, 0.97), 0.03, alpha=0.09),
        "silver": material("mirrorsilver", (0.93, 0.94, 0.94), 0.025, 1.0),
        "silk": material("dovesilk", scan="creamsilk", tile=0.8, tint=(0.11, 0.21, 0.40)),
        "toile": material("toile", scan="toile", tile=(1.05, 0.70)),
        "linen": material("parislinen", scan="bedlinen", tile=0.6),
        "wool": material("pariswool", scan="creamknit", tile=0.4),
        "velvet": material("parisvelvet", scan="velour_velvet", tile=0.5, tint=(0.09, 0.15, 0.27)),
        "ember": material("embers_paris", (0.30, 0.05, 0.01), 0.9, glow=(1.0, 0.10, 0.006), power=0.9),
        "porcelain": material("parisporcelain", (0.86, 0.85, 0.82), 0.10, coat=0.8),
        "wax": material("pariswax", (0.88, 0.80, 0.62), 0.4),
        "black": material("parisblack", (0.02, 0.018, 0.02), 0.35),
        "wood": material("pariswalnut", scan="dark_wood", tile=0.9, mapping="grain", tint=(0.72, 0.56, 0.44)),
        "kraft": material("pariskraft", (0.42, 0.30, 0.18), 0.85),
        "string": material("parisstring", (0.62, 0.50, 0.32), 0.9),
        "wine": material("glass_wine", (0.95, 0.96, 0.95), 0.03, alpha=0.18),
        "rouge": material("redwine", (0.10, 0.004, 0.012), 0.06),
        "bubbles": material("glass_fendant", (0.95, 0.78, 0.30), 0.03, alpha=0.5),
    }


def swept(loop, profile, spot, mat, closed=True, name="moulding", smooth=35):
    """A profile of (inward, out of the wall) points carried round a flat outline with mitred corners. `spot(x, z, out)` says where that is in the room."""
    path = np.array(loop, float)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(path, np.roll(path, -1, 0))) < 0:
        path = path[::-1]
    after, before = np.roll(path, -1, 0) - path, path - np.roll(path, 1, 0)
    if not closed:
        after[-1], before[0] = before[-1], after[0]
    unit = lambda d: d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    after, before = unit(after), unit(before)
    way = unit(after + before)
    inward = np.stack([-way[:, 1], way[:, 0]], 1) / np.clip((way * after).sum(1), 0.4, 1)[:, None]
    points = [spot(*(p + n * a), d) for p, n in zip(path, inward) for a, d in profile]
    wide, count = len(profile), len(path)
    faces = [(j * wide + i, (j + 1) % count * wide + i, (j + 1) % count * wide + i + 1, j * wide + i + 1) for j in range(count if closed else count - 1) for i in range(wide - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    mesh.attributes.new(SEWN, "INT", "FACE").data.foreach_set("value", np.ones(len(faces), np.int32))
    corners = set(np.flatnonzero((after * before).sum(1) < math.cos(math.radians(35)))) or {0}
    for edge in mesh.edges:
        a, b = edge.vertices
        edge.use_seam = a // wide == b // wide and a // wide in corners
    obj = _link(name, mesh, Matrix(), mat, smooth)
    middle = path.mean(0)
    outward = Vector(spot(*middle, 1.0)) - Vector(spot(*middle, 0.0))
    normals = np.array([f.normal[:] for f in mesh.polygons])
    areas = np.array([f.area for f in mesh.polygons])
    if ((normals @ np.array(outward[:])) * areas).sum() < 0:
        mesh.flip_normals()
    return obj


def bitten(x0, z0, x1, z1, r, steps=6):
    """An oblong whose corners are bitten out in quarter rounds."""
    ring = []
    for cx, cz, start in ((x0, z0, 90), (x1, z0, 180), (x1, z1, 270), (x0, z1, 0)):
        ring += [(cx + r * math.cos(math.radians(start - 90 * k / steps)), cz + r * math.sin(math.radians(start - 90 * k / steps))) for k in range(steps + 1)]
    return ring


BOLECTION = [(0.0, 0.0), (0.0, 0.010), (0.006, 0.020), (0.016, 0.022), (0.024, 0.014), (0.034, 0.012), (0.044, 0.004), (0.046, 0.0)]
BEAD = [(0.0, 0.0), (0.0015, 0.0045), (0.005, 0.0065), (0.0085, 0.0045), (0.010, 0.0)]


def field(frame, x0, z0, x1, z1, c, bite=0.0, gilt=True, sprig=False):
    """One panel: a moulding, a thin gold line inside it, and leaves at the top of the best ones."""
    spot = lambda x, z, d: frame(x, 0.012 + d, z)
    ring = lambda g: bitten(x0 + g, z0 + g, x1 - g, z1 - g, bite) if bite else oblong(x0 + g, z0 + g, x1 - g, z1 - g)
    swept(ring(0), BOLECTION, spot, c["trim"])
    if gilt:
        swept(ring(0.030), BEAD, lambda x, z, d: frame(x, 0.024 + d, z), c["gilt"], name="gilding")
    if sprig:
        palmette(spot, (x0 + x1) / 2, z1 - 0.10, 0.085, c), palmette(spot, (x0 + x1) / 2, z0 + 0.10, 0.060, c, up=-1)


def scroll(x, z, r, side, up, turns=1.35, start=-90, count=30):
    """A curl that starts flat below its middle and winds in."""
    return [(x + side * r * (1 - 0.86 * s) * math.cos(math.radians(start) + s * turns * math.tau), z + up * r * (1 - 0.86 * s) * math.sin(math.radians(start) + s * turns * math.tau)) for s in np.linspace(0, 1, count)]


def palmette(spot, x, z, size, c, up=1, mat="gilt"):
    """A shell of nine ribs between two curls."""
    for k in range(-4, 5):
        a = math.radians(k * 21)
        long = size * (1.0 - 0.05 * abs(k))
        rib = [spot(x + math.sin(a) * long * s, z + up * math.cos(a) * long * s, 0.004 + 0.016 * math.sin(math.pi * min(s * 0.9 + 0.1, 1))) for s in np.linspace(0.12, 1, 6)]
        tube(rib, size * 0.075, c[mat], resolution=2, step=2, name="gilding")
    for side in (-1, 1):
        curl = scroll(x + side * size * 0.95, z - up * size * 0.05, size * 0.42, side, up)
        tail = [(x + side * size * 0.10, z - up * size * 0.30), (x + side * size * 0.5, z - up * size * 0.47)]
        tube([spot(a, b, 0.008) for a, b in (*tail, *curl)], size * 0.070, c[mat], resolution=2, step=2, name="gilding")
        leaf = [(x + side * size * (1.3 + 0.9 * s), z - up * size * (0.40 - 0.42 * s * s)) for s in np.linspace(0, 1, 6)]
        tube([spot(a, b, 0.006) for a, b in leaf], size * 0.05, c[mat], resolution=2, step=2, name="gilding")
    sphere(size * 0.15, spot(x, z - up * size * 0.02, 0.012), c[mat], segments=12, name="gilding")


def wainscot(frame, x0, x1, c, count=None, tall=True):
    """Panelling between two places on a wall: a dado, a rail, and high fields with bitten corners."""
    slab(frame, x0, 0, 0, x1, 0.012, CORNICE + 0.02, c["panel"], bevel=0)
    for z0, z1, deep, mat in ((0, 0.13, 0.030, "trim"), (0.13, 0.15, 0.022, "trim"), (DADO - 0.05, DADO - 0.015, 0.030, "trim"), (DADO - 0.015, DADO + 0.012, 0.046, "trim")):
        slab(frame, x0, 0.010, z0, x1, deep, z1, c[mat], bevel=0.005)
    count = count or max(1, round((x1 - x0) / 1.15))
    wide, gap = (x1 - x0) / count, 0.095
    for k in range(count):
        a, b = x0 + k * wide + gap * (0.6 if k else 1), x0 + (k + 1) * wide - gap * (0.6 if k < count - 1 else 1)
        if b - a < 0.12:
            continue
        field(frame, a, 0.235, b, DADO - 0.125, c, gilt=False)
        if tall:
            field(frame, a, DADO + 0.12, b, CORNICE - 0.14, c, bite=min(0.10, (b - a) * 0.2), sprig=b - a > 0.42)


def walls(c):
    """Solid masonry behind the panels, open at the windows and the hotel's door."""
    high, w = CEIL + 0.25, WINDOW
    openings = [oblong(v - w["half"], w["low"] - 0.06, v + w["half"], w["head"]) for v in WINDOWS]
    standing(oblong(-HALF - 0.3, -0.3, HALF + 0.3, high), FRONT, FRONT + THICK, c["plain"], holes=openings, name="wall_front")
    standing(oblong(-HALF - 0.3, -0.3, HALF + 0.3, high), BACK - 0.10, BACK, c["panel"], holes=[oblong(-0.462, -0.29, 0.462, 2.105)], name="wall_back")
    h = HEARTH
    along(oblong(BACK - 0.1, -0.3, FRONT, high), -HALF - 0.3, -HALF, c["panel"], holes=[oblong(h["u"] - h["half"], -0.29, h["u"] + h["half"], h["high"] + 0.1)], name="wall_right")
    along(oblong(BACK - 0.1, -0.3, FRONT, high), HALF, HALF + 0.3, c["panel"], name="wall_left")
    span(BACK - 0.1, -HALF - 0.3, CEIL, FRONT + 0.1, HALF + 0.3, CEIL + 0.2, c["plaster"], bevel=0)
    a, b, d, e = TILES
    for x0, y0, x1, y1, mat in ((BACK - 0.13, -HALF, FRONT + THICK, d, "parquet"), (b, d, FRONT + THICK, e, "parquet"), (a, d, b, e, "floor")):
        span(x0, y0, -0.2, x1, y1, 0.0, c[mat], bevel=0)
    span(a, d - 0.03, -0.01, b + 0.03, d, 0.004, c["brass"], bevel=0.001), span(b, d, -0.01, b + 0.03, e, 0.004, c["brass"], bevel=0.001)
    wainscot(RIGHT, BACK, h["u"] - 1.02, c, 3), wainscot(RIGHT, h["u"] + 1.02, FRONT, c, 2)
    wainscot(LEFT, BACK, FRONT, c, 7)
    wainscot(BEHIND, -HALF, -0.62, c, 4), wainscot(BEHIND, 0.62, HALF, c, 4)
    edges = [-HALF, *[v + s * (w["half"] + 0.10) for v in WINDOWS for s in (-1, 1)], HALF]
    for x0, x1 in zip(edges[::2], edges[1::2]):
        wainscot(AHEAD, x0, x1, c, 1)
    collider(BACK - 0.3, -HALF, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, HALF)
    collider(BACK, -HALF - 0.3, FRONT, -HALF + 0.05), collider(BACK, HALF - 0.05, FRONT, HALF + 0.3)
    collider(FRONT - 0.04, -HALF, FRONT + THICK, -w["half"]), collider(FRONT - 0.04, w["half"], FRONT + THICK, HALF)


def cornice(c):
    """Plaster run round the ceiling, with a row of dentils, and a rose for the chandelier to hang from."""
    ring = oblong(BACK, -HALF, FRONT, HALF)
    down = lambda drop: lambda u, v, d: Vector((u, v, CEIL - drop + d))
    profile = [(0.0, -0.32), (0.030, -0.32), (0.034, -0.295), (0.020, -0.285), (0.022, -0.235), (0.040, -0.215), (0.075, -0.205), (0.078, -0.165), (0.095, -0.150), (0.130, -0.120), (0.165, -0.070), (0.180, -0.040), (0.215, -0.034), (0.235, -0.020), (0.240, 0.0)]
    swept(ring, profile, down(0), c["plaster"], name="cornice").data.flip_normals()
    swept([(a, b) for a, b in oblong(BACK + 0.036, -HALF + 0.036, FRONT - 0.036, HALF - 0.036)], [(0, -0.302), (0.008, -0.302), (0.008, -0.292), (0, -0.292)], down(0), c["gilt"], name="gilding").data.flip_normals()
    dentils = []
    for (a0, b0), (a1, b1) in zip(ring, ring[1:] + ring[:1]):
        run = math.dist((a0, b0), (a1, b1))
        way_ = Vector(((a1 - a0) / run, (b1 - b0) / run, 0))
        inside = Vector((-way_.y, way_.x, 0))
        for k in range(int(run / 0.075)):
            p = Vector((a0, b0, 0)) + way_ * (0.0375 + 0.075 * k) + inside * 0.052
            dentils.append((p, abs(way_.x) > 0.5))
    verts, faces = [], []
    for p, along_u in dentils:
        x, y = (0.020, 0.030) if along_u else (0.030, 0.020)
        base = len(verts)
        verts += [(p.x + sx * x, p.y + sy * y, CEIL + z) for z in (-0.262, -0.212) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces += [(base, base + 3, base + 2, base + 1), *[(base + i, base + (i + 1) % 4, base + 4 + (i + 1) % 4, base + 4 + i) for i in range(4)]]
    mesh = bpy.data.meshes.new("dentils")
    mesh.from_pydata(verts, [], faces)
    _link("dentils", mesh, Matrix(), c["plaster"], None)
    swept(oblong(BACK + 0.62, -HALF + 0.62, FRONT - 0.62, HALF - 0.62), [(0, 0), (0, -0.016), (0.012, -0.026), (0.030, -0.022), (0.040, -0.010), (0.055, -0.010), (0.060, 0)], down(0), c["plaster"], name="cornice").data.flip_normals()
    u, v, _ = CHANDELIER
    lathe([(0, -0.075), (0.09, -0.075), (0.14, -0.050), (0.16, -0.030), (0.40, -0.022), (0.43, -0.045), (0.47, -0.048), (0.50, -0.022), (0.56, -0.012), (0.62, -0.016), (0.64, 0.0)], (u, v, CEIL), c["plaster"], segments=72, name="rose")
    for k in range(16):
        a = k / 16 * math.tau
        spot = lambda s, side, d: Vector((u + s * math.cos(a) - side * math.sin(a), v + s * math.sin(a) + side * math.cos(a), CEIL - 0.024 - d))
        for side in (-1, 0, 1):
            tube([spot(0.17 + 0.20 * s * (1 - 0.18 * abs(side)), side * 0.036 * math.sin(math.pi * s ** 0.8), 0.016 * math.sin(math.pi * s)) for s in np.linspace(0.02, 1, 7)], 0.011, c["plaster"], resolution=2, step=2, name="acanthus")


def chimney(c):
    """White marble cut in a curve, a shell on its keystone, logs behind, and a tall glass over it."""
    h = HEARTH
    u, half, high, wide, face, shelf = h["u"], h["half"], h["high"], h["wide"], h["face"], h["shelf"]
    arch = [(-half, 0.0), (half, 0.0), (half, high - 0.24)]
    arch += [(half - 0.02 - 0.20 * math.sin(t) ** 1.4, high - 0.24 + 0.16 * (1 - math.cos(t)) / 1.0) for t in np.linspace(0.2, math.pi / 2, 8)]
    arch += [(0.27, high - 0.076), (0.18, high - 0.072), (0.10, high - 0.056), (0.04, high - 0.038), (0, high - 0.034)]
    outline = arch + [(-x, z) for x, z in reversed(arch[2:-1])]
    ring = [(u + x, z) for x, z in outline]
    top = shelf - 0.055
    along(oblong(u - wide, 0, u + wide, top), face - 0.06, face, c["marble"], holes=[[(x, max(z, 0.001)) for x, z in ring]], bevel=0.004, name="chimney")
    for s in (-1, 1):
        slab(RIGHT, u + s * half if s > 0 else u - wide, 0, 0, u + wide if s > 0 else u - half, HALF + face - 0.05, top, c["marble"], bevel=0)
    slab(RIGHT, u - wide, 0, top - 0.12, u + wide, HALF + face - 0.05, top, c["marble"], bevel=0)
    out = lambda x, z, d: Vector((x, face + d, z))
    edge = [(u + x, z) for x, z in outline[1:]] + [(u - half, 0)]
    tube([out(x, max(z, 0.0), 0.004) for x, z in edge], 0.020, c["marble"], resolution=3, smooth_path=False, name="chimney_roll")
    for s in (-1, 1):
        x = u + s * (half + wide) / 2
        swept(oblong(x - 0.105, 0.17, x + 0.105, high - 0.10), [(0, 0), (0.004, 0.010), (0.014, 0.012), (0.022, 0.002), (0.030, 0)], out, c["marble"], name="chimney_field")
        span(x - 0.16, face - 0.02, 0, x + 0.16, face + 0.026, 0.12, c["marble"], bevel=0.008)
        swept([(u + s * a, b) for a, b in ((0.20, high + 0.045), (wide - 0.07, high + 0.045), (wide - 0.07, top - 0.055), (0.20, top - 0.055))], [(0, 0), (0.004, 0.010), (0.014, 0.012), (0.022, 0.002), (0.030, 0)], out, c["marble"], name="chimney_field")
        curl = scroll(x, high - 0.02, 0.055, s, 1)
        tube([out(a, b, 0.016) for a, b in curl], 0.012, c["marble"], resolution=2, step=2, name="chimney_scroll")
    palmette(out, u, high + 0.04, 0.10, c, mat="marble")
    table = [(u - wide - 0.07, -HALF), (u + wide + 0.07, -HALF), (u + wide + 0.07, face + 0.04)]
    table += [(u + x, face + 0.04 + 0.055 * (0.5 + 0.5 * math.cos(math.pi * abs(x) / (wide * 0.55))) if abs(x) < wide * 0.55 else face + 0.04) for x in np.linspace(wide * 0.9, -wide * 0.9, 31)]
    table += [(u - wide - 0.07, face + 0.04)]
    plate(table, 0.055, Matrix.Translation((0, 0, shelf - 0.0275)), c["marble"], bevel=0.012, name="mantelpiece")
    plate([(x, y - (0.02 if y > -HALF else 0)) for x, y in table], 0.03, Matrix.Translation((0, 0, shelf - 0.068)), c["marble"], bevel=0.008, name="mantelpiece")
    back = -HALF - 0.30
    span(u - half - 0.03, back, 0, u - half + 0.012, face - 0.055, high + 0.14, c["soot"], bevel=0), span(u + half - 0.012, back, 0, u + half + 0.03, face - 0.055, high + 0.14, c["soot"], bevel=0)
    span(u - half, back - 0.03, 0, u + half, back + 0.012, high + 0.14, c["soot"], bevel=0), span(u - half, back, high + 0.09, u + half, face - 0.055, high + 0.14, c["soot"], bevel=0)
    span(u - half, back, 0, u + half, face - 0.02, 0.012, c["soot"], bevel=0)
    span(u - wide - 0.10, face - 0.01, 0, u + wide + 0.10, face + 0.42, 0.022, c["marble"], bevel=0.006)
    for s in (-1, 1):
        x = u + s * 0.30
        lathe([(0, 0), (0.050, 0), (0.050, 0.02), (0.020, 0.045), (0.016, 0.10), (0.034, 0.135), (0.018, 0.17), (0.014, 0.24), (0.040, 0.29), (0.040, 0.32), (0.015, 0.36), (0, 0.385)], (x, face - 0.075, 0.022), c["brass"], segments=20, name="firedog")
        tube([(x, face - 0.08, 0.10), (x, back + 0.10, 0.10)], 0.010, c["iron"], resolution=2, smooth_path=False)
    fender = [(u - half - 0.05, face + 0.02), (u - half - 0.05, face + 0.24), (u - half + 0.05, face + 0.30), (u + half - 0.05, face + 0.30), (u + half + 0.05, face + 0.24), (u + half + 0.05, face + 0.02)]
    for z, r in ((0.045, 0.011), (0.155, 0.013)):
        tube([(*p, z) for p in fender], r, c["brass"], resolution=3, smooth_path=False)
    for (x0, y0), (x1, y1) in zip(fender, fender[1:]):
        n = max(1, round(math.dist((x0, y0), (x1, y1)) / 0.055))
        for k in range(n + 1):
            tube([(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, 0.04), (x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, 0.155)], 0.005, c["brass"], resolution=1, smooth_path=False)
    collider(u - wide - 0.07, -HALF, u + wide + 0.07, face + 0.33)
    slab(RIGHT, u - 1.02, 0, shelf - 0.02, u + 1.02, 0.012, CORNICE + 0.02, c["panel"], bevel=0)
    for s in (-1, 1):
        slab(RIGHT, *sorted((u + s * 1.02, u + s * (wide - 0.02)))[:1], 0, 0, sorted((u + s * 1.02, u + s * (wide - 0.02)))[1], 0.012, shelf - 0.02, c["panel"], bevel=0)
    x, z0, z1 = 0.70, shelf + 0.055, 3.32
    crown = [(u - x, z0), (u + x, z0), (u + x, z1 - 0.26)] + [(u + a, z1 - 0.26 + 0.26 * math.sin(math.pi / 2 * (1 - abs(a) / x)) ** 0.75) for a in np.linspace(x * 0.94, -x * 0.94, 25)] + [(u - x, z1 - 0.26)]
    slab_ = [(a, b) for a, b in crown]
    plate(slab_, 0.004, Matrix.Translation((0, -HALF + 0.022, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["silver"], bevel=0, name="glassover")
    onwall = lambda a, b, d: Vector((a, -HALF + 0.014 + d, b))
    swept([(u + (a - u) * 1.09, z0 - 0.05 + (b - z0) * 1.05) for a, b in crown], [(0, 0), (0, 0.030), (0.012, 0.045), (0.030, 0.048), (0.042, 0.034), (0.058, 0.030), (0.072, 0.014), (0.076, 0.004)], onwall, c["gilt"], name="gilding")
    palmette(lambda a, b, d: onwall(a, b, d + 0.045), u, z1 + 0.055, 0.17, c)
    for s in (-1, 1):
        for a, b, r in ((x + 0.02, z1 - 0.22, 0.07), (x + 0.02, z0 + 0.03, 0.05)):
            tube([onwall(p, q, 0.055) for p, q in scroll(u + s * a, b, r, s, 1)], r * 0.17, c["gilt"], resolution=2, step=2, name="gilding")
    lamp("POINT", (u, -HALF - 0.02, 0.34), 60, EMBER, 0, size=0.13)
    lamp("AREA", (u, face + 0.05, 0.36), 34, EMBER, 0, size=0.9, size_y=0.55, rot=(90, 0, 0))


def leaf(c, v, sign, name=None):
    """Half of a window that opens inward: three panes over a low panel, and the rod that bolts it."""
    w = WINDOW
    u, low, head, wide = w["at"], w["low"], w["head"] - 0.045, w["half"] - 0.045
    s = lambda a: v + sign * a
    ends = lambda a, b: sorted((s(a), s(b)))
    lights = [(0.42, 1.34), (1.39, 2.31), (2.36, head - 0.075)]
    holes = [oblong(ends(0.052, wide - 0.055)[0], a, ends(0.052, wide - 0.055)[1], b) for a, b in lights]
    y0, y1 = ends(0.004, wide)
    parts = [standing(oblong(y0, low, y1, head), u - 0.024, u + 0.024, c["trim"], holes=holes, bevel=0.004, name="sash")]
    y0, y1 = ends(0.052, wide - 0.055)
    for a, b in lights:
        for f in (-1, 1):
            parts.append(swept(oblong(y0, a, y1, b), [(0, 0.0), (0.004, 0.0), (0.012, -0.012), (0.014, -0.020)], lambda y, z, d, f=f: Vector((u + f * (0.024 + d), y, z)), c["trim"], name="sash_bead"))
        parts.append(quad([(u, y1, a), (u, y0, a), (u, y0, b), (u, y1, b)], c["glass"]))
    for f in (-1, 1):
        parts.append(swept(oblong(y0 + 0.02, low + 0.10, y1 - 0.02, 0.37), BOLECTION, lambda y, z, d, f=f: Vector((u + f * (0.024 + d * 0.6), y, z)), c["trim"], name="sash_field"))
    if sign > 0:
        a, b = sorted((v - 0.022, v + 0.034))
        parts.append(span(u - 0.040, a, low + 0.01, u - 0.022, b, head - 0.01, c["trim"], bevel=0.006))
        rod = u - 0.054
        parts.append(tube([(rod, v + 0.006, low + 0.03), (rod, v + 0.006, head - 0.03)], 0.0075, c["brass"], resolution=3, smooth_path=False))
        for z in (0.35, 0.95, 1.28, 1.95, 2.65, 3.10):
            parts.append(lathe([(0.0, 0), (0.014, 0), (0.016, 0.008), (0.014, 0.036), (0.0, 0.036)], (rod, v + 0.006, z), c["brass"], segments=14))
        parts.append(tube([(rod - 0.004, v + 0.006, 1.12), (rod - 0.035, v + 0.012, 1.12), (rod - 0.042, v + 0.05, 1.105), (rod - 0.036, v + 0.115, 1.075)], 0.0085, c["brass"], resolution=3))
        parts.append(sphere(0.016, (rod - 0.036, v + 0.122, 1.072), c["brass"], segments=28))
    if name:
        return join_leaf(parts, name, (u, s(wide), 0))


def windows(c):
    """Frames in the thickness of the wall, a stone sill, and the middle pair on hinges."""
    w, found = WINDOW, []
    for v in WINDOWS:
        half, head, u = w["half"], w["head"], w["at"]
        for s in (-1, 1):
            a, b = sorted((v + s * half, v + s * (half - 0.045)))
            span(u - 0.045, a, 0, u + 0.045, b, head, c["trim"], bevel=0.004)
        span(u - 0.045, v - half, head - 0.045, u + 0.045, v + half, head, c["trim"], bevel=0.004)
        span(FRONT - 0.005, v - half, -0.01, u + 0.03, v + half, 0.016, c["parquet"], bevel=0.003)
        span(u - 0.035, v - half, 0.0, u + 0.05, v + half, w["low"] - 0.006, c["trim"], bevel=0.008)
        span(u + 0.05, v - half, -0.05, FRONT + THICK + 0.02, v + half, 0.022, c["plain"], bevel=0.006)
        for s in (-1, 1):
            a, b = sorted((v + s * (half - 0.006), v + s * (half + 0.03)))
            span(u + 0.04, a, 0.0, FRONT + THICK + 0.05, b, head, c["plain"], bevel=0)
        span(u + 0.04, v - half, head - 0.006, FRONT + THICK + 0.05, v + half, head + 0.03, c["plain"], bevel=0)
        inside = lambda a, b, d: Vector((FRONT - d, a, b))
        ring = [(v - half, 0.0), (v + half, 0.0), (v + half, head), (v - half, head)]
        grown = [(v - half - 0.10, 0.0), (v + half + 0.10, 0.0), (v + half + 0.10, head + 0.10), (v - half - 0.10, head + 0.10)]
        assert ring
        architrave = [(0, 0), (0, 0.040), (0.010, 0.046), (0.030, 0.046), (0.038, 0.034), (0.070, 0.030), (0.080, 0.020), (0.100, 0.018), (0.100, -0.005)]
        path = [grown[1], grown[2], grown[3], grown[0]]
        swept(path, architrave, inside, c["trim"], closed=False, name="architrave")
        slab(AHEAD, v - half - 0.10, 0, head + 0.05, v + half + 0.10, 0.012, CORNICE + 0.02, c["panel"], bevel=0)
        for s in (-1, 1):
            a, b = sorted((v + s * half, v + s * (half - 0.012)))
            for z0, z1 in ((0.10, 1.02), (1.08, 2.10), (2.16, 3.24)):
                side = lambda x, z, d, s=s: Vector((x, v + s * (half - 0.002 - d), z))
                swept(oblong(FRONT + 0.015, z0, u - 0.065, z1), [(0, 0), (0.002, 0.008), (0.012, 0.010), (0.020, 0.0)], side, c["trim"], name="shutterbox")
            assert a < b
        if v == 0:
            found = [leaf(c, v, -1, "window_right"), leaf(c, v, 1, "window_left")]
        else:
            leaf(c, v, -1), leaf(c, v, 1)
    return found


def entrance(c):
    """The hotel's door from inside, in a painted frame with a gilded crest over it."""
    inside = lambda a, b, d: Vector((BACK + d, a, b))
    path = [(0.60, 0.0), (0.60, 2.25), (-0.60, 2.25), (-0.60, 0.0)]
    swept(path, [(0, 0), (0, 0.045), (0.012, 0.055), (0.040, 0.055), (0.050, 0.040), (0.105, 0.034), (0.115, 0.022), (0.137, 0.020), (0.137, -0.005)], inside, c["trim"], closed=False, name="architrave")
    slab(BEHIND, -0.62, 0, 2.105, 0.62, 0.012, CORNICE + 0.02, c["panel"], bevel=0)
    span(BACK, -0.66, 2.25, BACK + 0.075, 0.66, 2.30, c["trim"], bevel=0.010)
    field(BEHIND, -0.52, 2.42, 0.52, CORNICE - 0.14, c, bite=0.10)
    palmette(lambda a, b, d: inside(a, b, d + 0.015), 0, 2.92, 0.20, c)
    span(-0.02, -0.462, -0.045, BACK + 0.01, 0.462, 0.002, c["parquet"], bevel=0.003)


def inner_leaf(c):
    """The apartment's side of the hotel's door."""
    parts = [span(-0.041, -0.455, 0.004, -0.012, 0.455, 2.095, c["panel"], bevel=0.002)]
    flat = lambda a, b, d: Vector((-0.012 + d, a, b))
    for z0, z1 in ((0.12, 0.76), (0.90, 1.98)):
        parts.append(swept(oblong(-0.35, z0, 0.35, z1), [(a, d * 0.5) for a, d in BOLECTION], flat, c["trim"]))
        parts.append(swept(oblong(-0.31, z0 + 0.04, 0.31, z1 - 0.04), [(a, d * 0.8) for a, d in BEAD], flat, c["gilt"], name="gilding"))
    parts.append(span(-0.013, 0.375, 0.93, -0.008, 0.425, 1.16, c["brass"], bevel=0.002))
    parts.append(lathe([(0, 0), (0.012, 0), (0.012, 0.018), (0.026, 0.026), (0.030, 0.040), (0.022, 0.054), (0, 0.058)], (-0.009, 0.40, 1.06), c["brass"], rot=(0, 90, 0), segments=24))
    return join_leaf(parts, "door_304_inner", (0, -0.455, 0))


def railing(c):
    """The balcony that runs along the whole front, and its ironwork."""
    (u0, u1), half, rail = BALCONY["u"], BALCONY["half"], BALCONY["rail"]
    span(u0, -half, -0.20, u1 + 0.05, half, -0.03, c["plain"], bevel=0.015)
    for grow, z0, z1 in ((0.02, -0.28, -0.20), (-0.05, -0.34, -0.28)):
        span(u0, -half, z0, u1 + grow, half, z1, c["plain"], bevel=0.012)
    line = u1 - 0.05
    for z, r in ((rail, 0.022), (rail - 0.075, 0.010), (0.10, 0.012), (0.03, 0.012)):
        for a, b in (((line, -half + 0.05, z), (line, half - 0.05, z)), ((u0, -half + 0.05, z), (line, -half + 0.05, z)), ((u0, half - 0.05, z), (line, half - 0.05, z))):
            tube([a, b], r, c["iron"], resolution=3, smooth_path=False, name="rail")
    pitch = 0.52
    count = round((2 * half - 0.10) / pitch)
    pitch = (2 * half - 0.10) / count

    def bay(spot):
        """Four curls round a lozenge, between two uprights."""
        rod = lambda pts, r=0.0075: tube([spot(a, b) for a, b in pts], r, c["iron"], resolution=2, step=2, name="ironwork")
        mid, low, high = pitch / 2, 0.10, rail - 0.075
        for up, z in ((-1, high - 0.125), (1, low + 0.125)):
            for s in (-1, 1):
                rod([*[(a, b) for a, b in scroll(mid + s * 0.122, z, 0.105, -s, up)]])
                rod([(mid + s * 0.122, z - up * 0.105), (mid + s * 0.045, z + up * 0.06), (mid + s * 0.018, (low + high) / 2 - up * 0.10)])
        z = (low + high) / 2
        tube([spot(mid + 0.062 * math.cos(a), z + 0.092 * math.sin(a)) for a in np.linspace(0, math.tau, 17)[:-1]], 0.0085, c["iron"], closed=True, resolution=2, step=2, name="ironwork")
        lathe([(0, -0.03), (0.016, -0.012), (0.016, 0.012), (0, 0.03)], spot(mid, z), c["iron"], segments=8)
        for s in (-1, 1):
            rod([(mid + s * 0.070, z), (mid + s * pitch / 2, z)], 0.006)

    for k in range(count):
        y = -half + 0.05 + k * pitch
        bay(lambda a, b, y=y: Vector((line, y + a, b)))
    for k in range(count + 1):
        y = -half + 0.05 + k * pitch
        tube([(line, y, 0), (line, y, rail)], 0.010, c["iron"], resolution=2, smooth_path=False)
        if k % 4 == 0:
            lathe([(0, 0), (0.014, 0), (0.020, 0.014), (0.028, 0.030), (0.020, 0.052), (0, 0.060)], (line, y, rail + 0.018), c["brass"], segments=16)
    for side in (-1, 1):
        for k in range(2):
            bay(lambda a, b, k=k: Vector((u0 + 0.02 + k * pitch + a, side * (half - 0.05), b)))
            tube([(u0 + 0.02 + (k + 1) * pitch, side * (half - 0.05), 0), (u0 + 0.02 + (k + 1) * pitch, side * (half - 0.05), rail)], 0.010, c["iron"], resolution=2, smooth_path=False)
    collider(line - 0.06, -half, u1 + 0.3, half), collider(u0, -half - 0.3, u1 + 0.3, -half + 0.12), collider(u0, half - 0.12, u1 + 0.3, half + 0.3)


def front(c):
    """The face of the house as it is seen from its own balcony: stone round the windows, a cornice overhead, the floors below."""
    u, w = FRONT + THICK, WINDOW
    reach, low, high = 13.0, STREET, 5.0
    holes = [oblong(v - w["half"], w["low"] - 0.05, v + w["half"], w["head"]) for v in WINDOWS]
    others = [oblong(v - 0.62, z, v + 0.62, z + 2.3) for z in (-3.55, -7.05, -10.65, -14.3) for v in (-3.3, 0.0, 3.3, -6.6, 6.6, -9.9, 9.9)] + [oblong(v - 0.62, 0.0, v + 0.62, w["head"]) for v in (-6.6, 6.6, -9.9, 9.9)]
    standing(oblong(-reach, low, reach, high), u, u + 0.04, c["stone"], holes=holes + others, name="face")
    dark = material("duskpane", image="parispanes", rough=0.12)
    lights = material("litpane", image="parispanes", rough=0.3, glow=(1, 1, 1), power=0.8)
    chance = np.random.default_rng(6)
    for ring in others:
        (y0, z0), (y1, _), (_, z1) = ring[0], ring[1], ring[2]
        k = int(chance.choice((1, 3, 4, 6))) if chance.random() < 0.4 else int(chance.choice((0, 2, 5, 7)))
        pane = quad([(u - 0.12, y1, z0), (u - 0.12, y0, z0), (u - 0.12, y0, z1), (u - 0.12, y1, z1)], lights if k in (1, 3, 4, 6) else dark)
        pane.data.uv_layers[0].data.foreach_set("uv", [a for x, z in ((k + 0.97, 0.01), (k + 0.03, 0.01), (k + 0.03, 0.99), (k + 0.97, 0.99)) for a in (x / 8, z)])
        pane["keep_uv"] = True
        for a, b in ((y0, y0 + 0.05), (y1 - 0.05, y1), ((y0 + y1) / 2 - 0.035, (y0 + y1) / 2 + 0.035)):
            span(u - 0.12, a, z0, u - 0.08, b, z1, c["trim"], bevel=0)
        for z in np.linspace(z0, z1, 4):
            span(u - 0.12, y0, max(z - 0.025, z0), u - 0.085, y1, min(z + 0.025, z1), c["trim"], bevel=0)
    outward = lambda a, b, d: Vector((u + 0.04 + d, a, b))
    for ring in (*holes, *others):
        (y0, z0), (y1, _), (_, z1) = ring[0], ring[1], ring[2]
        path = [(y1 + 0.17, z0), (y1 + 0.17, z1 + 0.17), (y0 - 0.17, z1 + 0.17), (y0 - 0.17, z0)]
        swept(path, [(0, 0), (0, 0.035), (0.05, 0.05), (0.10, 0.035), (0.17, 0.03), (0.17, -0.02)], outward, c["plain"], closed=False, name="surround")
        span(u + 0.03, y0 - 0.26, z1 + 0.20, u + 0.20, y1 + 0.26, z1 + 0.28, c["plain"], bevel=0.02)
        mid = (y0 + y1) / 2
        plate([(-0.09, 0), (0.09, 0), (0.13, 0.24), (-0.13, 0.24)], 0.14, Matrix.Translation((u + 0.10, mid, z1 - 0.01)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["plain"], bevel=0.015, name="keystone")
    deep = [(0, 0), (0.10, 0.02), (0.12, 0.10), (0.24, 0.16), (0.26, 0.24), (0.50, 0.30), (0.52, 0.44), (0.60, 0.50), (0.60, 0.56), (0, 0.60)]
    moulding(deep, (u + 0.03, reach, 4.06), (u + 0.03, -reach, 4.06), c["plain"], name="crowning")
    for z in (-4.35, -7.85, -11.45):
        moulding([(0, 0), (0.08, 0.02), (0.10, 0.10), (0.16, 0.14), (0.16, 0.20), (0, 0.24)], (u + 0.03, reach, z), (u + 0.03, -reach, z), c["plain"], name="band")
    for k in range(-24, 25):
        span(u + 0.02, k * 0.5 - 0.07, 4.16, u + 0.36, k * 0.5 + 0.07, 4.34, c["plain"], bevel=0.02)


def daylight(c):
    """What is left of the day: blue from the whole sky, gold from low down behind the tower."""
    for v in WINDOWS:
        light("AREA", (FRONT + THICK + 0.25, v, 1.75), 62, DUSK, size=3.2, size_y=1.45, rot=(0, 86, 0), group="window")
        light("AREA", (FRONT + THICK + 0.30, v, 1.1), 16, (1.0, 0.60, 0.34), size=1.6, size_y=1.45, rot=(0, 96, 0), group="window")
    light("AREA", (FRONT + 12, 0, 6), 5200, (0.40, 0.52, 0.95), size=26, size_y=30, rot=(0, 70, 0), group="window")
    light("AREA", (FRONT + 10, 0, -14), 900, (1.0, 0.62, 0.34), size=20, size_y=14, rot=(0, 110, 0), group="window")


def shell(c):
    walls(c), cornice(c), chimney(c), entrance(c), railing(c), front(c), daylight(c)
    return windows(c)
