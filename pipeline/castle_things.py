"""What the Count keeps in his hall: a bed for the guest, a box for himself, an organ, supper for one, and a great many candles."""

import random

import disco_things
import numpy as np
from castle_house import FLAMES, WICK, along, crest, inner_leaf, lamp, leaves, standing, tube, turned_to
from castle_plan import *
from corridor_door import join_leaf
from diner_things import extent
from diner_things import prop as stood
from disco_house import facing, surface
from kit import *
from kit import _link
from trimmings import sheet

disco_things.DISCO = ROOT / "assets" / "castle"
rng = random.Random(1897)


def prop(name, at, **options):
    """A found piece. Copies of one share the materials of the first."""
    parts = stood(name, at, **options)
    for obj in parts:
        for slot in obj.material_slots:
            slot.material = bpy.data.materials.get(slot.material.name.split(".")[0], slot.material)
    return parts


def flame(at, group):
    FLAMES.append((*to_world(at), group))


def glow(at, energy, group):
    """What a cluster of candles gives: the left of the hall, the right of it, and the two rings overhead are lit apart."""
    lamp("POINT", at, energy, WICK, *(("lamps", 1), ("lamps", 2), ("moon", 1))[group], size=0.07)


def side_of(v):
    return 0 if v > 0 else 1


def candle(c, at, radius, tall, drips=4, group=0):
    """Wax that has been burning for hours."""
    at, seed = Vector(at), rng.uniform(0, 50)
    lathe([(0, 0), (radius * 1.25, 0), (radius * 1.12, 0.006), (radius, 0.02), (radius * 0.98, tall * 0.9), (radius * 0.93, tall), (radius * 0.72, tall - radius * 0.1), (0, tall - radius * 0.32)], at, c["wax"], segments=18, name="candle")
    for k in range(drips):
        a, low = seed + k * 2.4, tall * rng.uniform(0.15, 0.75)
        edge = lambda z, d: at + Vector((math.cos(a) * (radius + d), math.sin(a) * (radius + d), z))
        tube([edge(tall - 0.004, -radius * 0.1), edge(tall - 0.012, 0), edge((tall + low) / 2, 0.0005), edge(low, 0.001)], radius * 0.14, c["wax"], resolution=2, step=3, name="drip")
        sphere(radius * 0.19, edge(low, 0.0005), c["wax"], segments=8, scale=(1, 1, 1.5))
    flame(at + Vector((0, 0, tall - radius * 0.32 + 0.014)), group)


def cluster(c, at, count, spread=0.13, tall=(0.07, 0.26), energy=1.6, line=None):
    """Candles stood wherever there was room, in one pool of wax."""
    at, group, spots = Vector(at), side_of(at[1]), []
    while len(spots) < count:
        radius = rng.uniform(0.017, 0.032)
        a, r = rng.uniform(0, math.tau), spread * math.sqrt(rng.random())
        off = Vector((math.cos(a) * r, math.sin(a) * r, 0)) if not line else Vector(line) * rng.uniform(-1, 1) + Vector((-line[1], line[0], 0)).normalized() * rng.uniform(-0.03, 0.03)
        if all((off - o).length > radius + q + 0.006 for o, q in spots):
            spots.append((off, radius))
    for off, radius in spots:
        candle(c, at + off, radius, rng.uniform(*tall), rng.randint(2, 4), group)
        lathe([(0, 0), (radius * 2.3, 0), (radius * 2.0, 0.005), (radius, 0.010), (0, 0.010)], at + off, c["wax"], segments=14, scale=(rng.uniform(0.85, 1.2), 1, 1), name="pool")
    glow(at + Vector((0, 0, tall[1] + 0.12)), energy * count, group)


def tips(objects, near):
    """Where flames were modelled, one spot for each, taken off the pieces themselves."""
    points = [obj.matrix_world @ v.co for obj in objects for v in obj.data.vertices]
    groups = []
    for p in points:
        for g in groups:
            if (Vector((p.x, p.y)) - Vector((g[0].x, g[0].y))).length < near:
                g.append(p)
                break
        else:
            groups.append([p])
    return [Vector((sum(p.x for p in g) / len(g), sum(p.y for p in g) / len(g), min(p.z for p in g))) for g in groups]


def lit_piece(name, wax, at, group, energy, near, **options):
    """A found candle stand with its painted flames taken away and real ones put in their place."""
    parts = prop(name, at, **options)
    painted = [o for o in parts if o.data.materials[0].name.endswith(wax)]
    spots = tips(painted, near)
    for obj in painted:
        bpy.data.objects.remove(obj)
    for spot in spots:
        flame(spot + Vector((0, 0, 0.008)), group)
    middle = sum(spots, Vector()) / len(spots)
    glow(middle + Vector((0, 0, 0.12)), energy, group)
    return [o for o in parts if o not in painted], spots


def candelabrum(c, at, turn=0, tall=0.46):
    parts = prop("candelabrum", at, tall=tall, turn=turn)
    points = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    way = Matrix.Rotation(math.radians(turn), 3, "Z") @ Vector((1, 0, 0))
    reach = lambda p: (p - Vector(at)).dot(way)
    group = side_of(at[1])
    ends = max(reach(p) for p in points)
    for low, high in ((-9, -0.5 * ends), (-0.3 * ends, 0.3 * ends), (0.5 * ends, 9)):
        top = max((p for p in points if low < reach(p) < high), key=lambda p: p.z)
        flame(top + Vector((0, 0, 0.002)), group)
    glow(Vector(at) + Vector((0, 0, tall + 0.10)), 7, group)
    return parts


def hung(outer, inner, z0, z1, mat, tie, folds=6.5, deep=0.045, thick=0.008, pinch=0.68, waist=0.45):
    """A heavy drape from `outer` to `inner`, held back at the height of `tie`."""
    outer, inner = Vector((*outer, 0)), Vector((*inner, 0))
    way = inner - outer
    off = Vector((-way.y, way.x, 0)).normalized()

    def point(s, t):
        z = z1 - (z1 - z0) * t
        if tie is None:
            held = 0.0
        else:
            held = math.exp(-(((z - tie) / waist) ** 2)) if z > tie else 0.45 + 0.55 * math.exp(-(((z - tie) / 0.55) ** 2))
        sway = 0.5 * math.sin(t * 5)
        turn = s * math.tau * folds + sway
        turn += 0.3 * math.sin(2 * turn)
        s = (turn - sway) / (math.tau * folds)
        fold = deep * (1 - 0.35 * held) * math.sin(turn) + 0.012 * math.sin(s * 31 + t * 4)
        return outer + way * s * (1 - pinch * held) + off * fold + Vector((0, 0, z))

    drape = sheet(point, int(folds * 20), 72, (way.length * 1.6, z1 - z0), mat, thick, "drape")
    drape.data.shade_smooth()
    if tie is not None:
        middle = outer + way * (1 - pinch) * 0.5
        rope = [middle + way.normalized() * (way.length * (1 - pinch) * 0.56) * math.cos(a) + off * (deep + 0.035) * math.sin(a) + Vector((0, 0, tie - 0.05 * math.cos(a))) for a in np.linspace(0, math.tau, 25)[:-1]]
        tube(rope, 0.014, bpy.data.materials["castlegold"], closed=True, resolution=2)
        drop = middle + off * (deep + 0.05) + Vector((0, 0, tie - 0.03))
        lathe([(0, 0), (0.030, 0.0), (0.024, 0.10), (0.012, 0.125), (0.022, 0.15), (0.0, 0.175)], drop - Vector((0, 0, 0.20)), bpy.data.materials["castlegold"], segments=12, name="tassel")


def bedding(c):
    """Sheets, a damask cover turned down, and pillows that lie on one another."""
    u, half, y0, y1, top = BED["u"], BED["half"] - 0.10, BED["foot"] + 0.10, BED["head"] - 0.10, BED["top"]
    mattress = box((2 * half - 0.02, y1 - y0, 0.26), (u, (y0 + y1) / 2, top - 0.13), c["linen"], bevel=0.06, segments=5)

    def cover(name, start, end, mat, lift, thick, drop, seed):
        """Lies on the mattress and falls over its sides, inside the rails."""
        wide = 2 * (half + drop)
        def roll(past, r=0.055):
            angle = min(max(past, 0) / r, math.pi / 2)
            return r * math.sin(angle), r * (1 - math.cos(angle)) + max(past - r * math.pi / 2, 0)
        def point(s, t):
            across, y = (s - 0.5) * wide, start + (end - start) * t
            x, down = roll(abs(across) - half + 0.055)
            foot, under = roll(y0 + 0.055 - y)
            ripple = (0.016 * noise.noise(Vector((s * 5, t * 5, seed))) + 0.007 * noise.noise(Vector((s * 13, t * 14, seed)))) * (1 - min((down + under) * 9, 1))
            return Vector((u + math.copysign(min(abs(across), half - 0.055) + x * (1 + 9 * lift), across), max(y, y0 + 0.055) - foot * (1 + 9 * lift), top + lift + ripple - down - under))
        return sheet(point, 90, 80, (wide, abs(end - start)), mat, thick, name)

    cover("undersheet", y0 - 0.10, y1 - 0.05, c["linen"], 0.006, 0.005, 0.16, 3)
    cover("counterpane", y0 - 0.22, y1 - 0.62, c["damask"], 0.050, 0.020, 0.26, 7)
    cover("turndown", y1 - 0.86, y1 - 0.58, c["linen"], 0.080, 0.010, 0.22, 11)
    cover("throw", y0 - 0.20, y0 + 0.52, c["shroud"], 0.084, 0.022, 0.25, 19)
    bpy.context.view_layer.update()
    down = [mattress, *(o for o in bpy.data.objects if o.name.startswith(("undersheet", "turndown")))]
    laid = []
    for size, at, mat, tilt, seed in (
        ((0.80, 0.50, 0.22), (u - 0.43, y1 - 0.26, top + 0.24), c["linen"], 24, 5), ((0.80, 0.50, 0.22), (u + 0.43, y1 - 0.26, top + 0.24), c["linen"], 24, 9),
        ((0.62, 0.46, 0.20), (u - 0.36, y1 - 0.42, top + 0.38), c["damask"], 34, 13), ((0.62, 0.46, 0.20), (u + 0.36, y1 - 0.42, top + 0.38), c["damask"], 34, 17),
        ((0.44, 0.32, 0.16), (u, y1 - 0.58, top + 0.40), c["shroud"], 40, 23),
    ):
        soft = pillow(size, at, mat, rot=(tilt, 0, (seed % 5) - 2), seed=seed, piped=False)
        settle(soft, [*down, *laid], sink=0.35)
        laid.append(soft)
    for x in (-1, 1):
        box((0.052, y1 - y0 + 0.16, 0.26), (u + x * (BED["half"] - 0.03), (y0 + y1) / 2, 0.46), c["oak"], bevel=0.012)


def four_poster(c):
    """Black oak, tall as a chapel: clustered posts with pinnacles, a pierced headboard, and a crimson roof."""
    u, half, foot, head_, tall = BED["u"], BED["half"], BED["foot"], BED["head"], BED["tall"]
    for x in (-half, half):
        for y in (foot, head_):
            p = (u + x, y, 0)
            lathe([(0, 0), (0.085, 0), (0.085, 0.10), (0.070, 0.12), (0.070, 0.62), (0.085, 0.64), (0.085, 0.70), (0.052, 0.74)], p, c["oak"], segments=8, smooth=10)
            for k in range(8):
                a = k / 8 * math.tau
                cylinder(0.0145, tall - 0.90, (p[0] + 0.036 * math.cos(a), p[1] + 0.036 * math.sin(a), 0.70 + (tall - 0.90) / 2), c["oak"], segments=8, bevel=0)
            for z in (1.02, 1.62, 2.22):
                lathe([(0.03, 0), (0.060, 0.012), (0.066, 0.030), (0.060, 0.048), (0.03, 0.06)], (*p[:2], z), c["oak"], segments=16)
            lathe([(0.04, 0), (0.080, 0.03), (0.085, 0.09), (0.085, 0.22)], (*p[:2], tall - 0.24), c["oak"], segments=8, smooth=10)
            lathe([(0.062, 0), (0.062, 0.10), (0.082, 0.11), (0.050, 0.16), (0.012, 0.42), (0.026, 0.44), (0, 0.50)], (*p[:2], tall), c["oak"], segments=8, smooth=10)
            for k in range(4):
                a = k / 4 * math.tau + math.pi / 4
                for z in (0.20, 0.28, 0.35):
                    r = 0.050 * (1 - (z - 0.16) / 0.27)
                    sphere(0.013, (p[0] + (r + 0.008) * math.cos(a), p[1] + (r + 0.008) * math.sin(a), tall + z), c["oak"], segments=8)
            collider(p[0] - 0.09, y - 0.09, p[0] + 0.09, y + 0.09)
    bays, wide = 5, 2 * half - 0.08
    cell = wide / bays
    lights = []
    for k in range(bays):
        mid = -wide / 2 + (k + 0.5) * cell
        rise_ = 0.42 * (1 - abs(k - 2) / 3.2)
        lights.append((mid, 1.16, 1.42 + rise_))
    crest = [(wide / 2, 1.66), (0.26, 2.02), (0.20, 2.10), (0, 2.36), (-0.20, 2.10), (-0.26, 2.02), (-wide / 2, 1.66)]
    board = [(-wide / 2, 0.34), (wide / 2, 0.34), *crest]
    holes = [head({"v": m, "half": cell / 2 - 0.035, "low": low, "spring": high - 0.05, "rise": 0.20}, 8) for m, low, high in lights]
    holes.append([(x, z + 2.12 - 0.03) for x, z in circle(0.075, 20)])
    shift = lambda ring: [(u + a, b) for a, b in ring]
    along(shift(board), head_ - 0.035, head_ + 0.015, c["oak"], holes=[shift(h) for h in holes], bevel=0.008, name="headboard")
    for h in holes:
        tube([(u + a, head_ - 0.037, b) for a, b in h], 0.011, c["oak"], closed=True, resolution=2, smooth_path=False)
    tube([(u + a, head_ - 0.030, b + 0.012) for a, b in crest], 0.022, c["oak"], resolution=3, smooth_path=False)
    for a, b in zip(crest, crest[1:]):
        for k in range(1, 4):
            x, z = a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4
            sphere(0.026, (u + x, head_ - 0.02, z + 0.045), c["oak"], segments=10, scale=(1, 0.8, 1.2))
    stand = Matrix.Translation((u, head_ + 0.012, 1.42)) @ Matrix.Rotation(math.radians(90), 4, "X")
    quilt(wide - 0.06, 1.0, stand, c["velvet"], cell=0.17, depth=0.035)
    footboard = [(-wide / 2, 0.30), (wide / 2, 0.30), (wide / 2, 0.92), *[(x, 0.92 + 0.10 * math.cos(x / wide * math.pi * 3) ** 2) for x in np.linspace(wide / 2, -wide / 2, 31)[1:-1]], (-wide / 2, 0.92)]
    cusps = [head({"v": -wide / 2 + (k + 0.5) * cell, "half": cell / 2 - 0.045, "low": 0.42, "spring": 0.62, "rise": 0.20}, 8) for k in range(bays)]
    along(shift(footboard), foot - 0.02, foot + 0.02, c["oak"], bevel=0.006, name="footboard")
    for h in cusps:
        for s in (-1, 1):
            tube([(u + a, foot + s * 0.021, b) for a, b in h], 0.012, c["oak"], closed=True, resolution=2, smooth_path=False)
    bedding(c)
    rail = tall - 0.12
    for y in (foot, head_):
        box((2 * half, 0.075, 0.15), (u, y, rail), c["oak"], bevel=0.012)
    for x in (-half, half):
        box((0.075, head_ - foot, 0.15), (u + x, (foot + head_) / 2, rail), c["oak"], bevel=0.012)
    pierced = lambda run, count: ([(-run / 2, 0), (run / 2, 0), *[p for k in range(count, 0, -1) for p in ((-run / 2 + k * run / count, 0.075), (-run / 2 + (k - 0.5) * run / count, 0.21))], (-run / 2, 0.075)], [[(-run / 2 + (k + 0.5) * run / count + x, 0.095 + z) for x, z in circle(0.026, 12)] for k in range(count)])
    ring, eyes = pierced(2 * half - 0.12, 11)
    lift = lambda pts: [(u + a, tall - 0.045 + b) for a, b in pts]
    along(lift(ring), foot - 0.012, foot + 0.012, c["oak"], holes=[lift(e) for e in eyes], bevel=0.003, name="cresting")
    ring, eyes = pierced(head_ - foot - 0.12, 12)
    lift = lambda pts: [((foot + head_) / 2 + a, tall - 0.045 + b) for a, b in pts]
    for x in (-half, half):
        standing(lift(ring), u + x - 0.012, u + x + 0.012, c["oak"], holes=[lift(e) for e in eyes], bevel=0.003, name="cresting")
    sag = lambda s, t: Vector((u + (s - 0.5) * (2 * half - 0.05), foot + (head_ - foot) * t, tall - 0.09 - 0.05 * abs(math.sin(math.pi * s * 4)) ** 0.7))
    sheet(sag, 64, 24, (2.0, 2.2), c["velvet"], 0.008, "tester")
    def valance(start, end, off):
        start, end, off = Vector(start), Vector(end), Vector(off)
        run = (end - start).length
        count = round(run / 0.24)
        spot = lambda s, t: start + (end - start) * s + off * (0.042 + 0.008 * math.sin(s * run * 44) * t) - Vector((0, 0, t * (0.13 + 0.15 * (1 - abs(2 * ((s * count) % 1) - 1)))))
        sheet(spot, count * 14, 8, (run, 0.3), c["damask"], 0.006, "valance")
        tube([spot(k / (count * 8), 1.0) + off * 0.004 for k in range(count * 8 + 1)], 0.0065, c["gold"], resolution=2, smooth_path=False)
    z = tall - 0.10
    valance((u - half, foot, z), (u + half, foot, z), (0, -1, 0))
    for x in (-1, 1):
        valance((u + x * half, foot, z), (u + x * half, head_, z), (x, 0, 0))
        hung((u + x * (half - 0.10), foot + 0.10), (u + x * (half - 0.10), foot + 0.78), 0.06, tall - 0.18, c["velvet"], 1.12, folds=5, deep=0.036)
        hung((u + x * (half - 0.10), head_ - 0.14), (u + x * (half - 0.10), head_ - 0.82), 0.06, tall - 0.18, c["velvet"], 1.12, folds=5, deep=0.036)
    collider(u - half - 0.04, foot - 0.05, u + half + 0.04, LEFT)


LONG = COFFIN["long"]
CHEST = [(-LONG / 2, 0.215), (-LONG / 2 + 0.56, 0.365), (LONG / 2, 0.205)]
"""The outline of a coffin from its head to its foot: along, and out to either side."""


def hexagon(grow=0.0, z=0.0, at=(0, 0)):
    ring = [(a + (grow if a > 0.5 else -grow if a < -0.9 else 0), w + grow) for a, w in CHEST]
    full = [(a, -w) for a, w in ring] + [(a, w) for a, w in reversed(ring)]
    return [Vector((at[0] + a, at[1] + w, z)) for a, w in full]


def rings(name, levels, mat, at, cap=False, smooth=20):
    """A skin through rings of a coffin's outline, each grown or shrunk and lifted."""
    loops = [hexagon(g, z, at) for g, z in levels]
    verts = [p for loop in loops for p in loop]
    n = len(loops[0])
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(loops) - 1) for i in range(n)]
    if cap:
        faces.append(tuple((len(loops) - 1) * n + i for i in range(n)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return _link(name, mesh, Matrix(), mat, smooth)


def coffin(c):
    """The Count's own bed: black lacquer and silver outside, buttoned blood red satin within."""
    k = COFFIN
    at, base, top = (k["u"], k["v"]), k["base"], k["base"] + k["deep"]
    (du, dv) = k["dais"]
    for grow, z0, z1 in ((0.0, 0.0, base / 2), (-0.20, base / 2, base)):
        a, b = du + grow, dv + grow
        cut = 0.22
        plate([(-a + cut, -b), (a - cut, -b), (a, -b + cut), (a, b - cut), (a - cut, b), (-a + cut, b), (-a, b - cut), (-a, -b + cut)], z1 - z0, Matrix.Translation((*at, (z0 + z1) / 2)), c["ashlar"], bevel=0.02, name="dais")
    collider(at[0] - du - 0.02, at[1] - dv - 0.02, at[0] + du + 0.02, at[1] + dv + 0.02)
    for x in (-0.62, 0.62):
        span(at[0] + x - 0.06, at[1] - 0.24, base, at[0] + x + 0.06, at[1] + 0.24, base + 0.07, c["oak"], bevel=0.01)
    foot = base + 0.07
    rings("coffin", [(-0.06, foot), (-0.045, foot), (-0.045, foot + 0.035), (-0.055, foot + 0.045), (-0.02, top - 0.07), (0.0, top - 0.06), (0.012, top - 0.03), (0.006, top), (-0.026, top)], c["polished"], at)
    rings("coffin_under", [(-0.06, foot + 0.001), (-0.30, foot + 0.001)], c["polished"], at)
    for z in (top - 0.075, foot + 0.05):
        tube([p for p in hexagon(-0.014 if z > foot + 0.2 else -0.048, z, at)], 0.006, c["silver"], closed=True, resolution=2, smooth_path=False)
    rows = []
    for j in range(13):
        z = foot + 0.10 + (top - 0.012 - foot - 0.10) * j / 12
        ring = hexagon(-0.082 + 0.044 * j / 12, 0, at)
        corners = [(a, b) for a, b in zip(ring, ring[1:] + ring[:1])]
        row = []
        for a, b in corners:
            run = (b - a).length
            out = Vector((a.y - b.y, b.x - a.x, 0)).normalized()
            out = out if (a + b) / 2 @ out < Vector((*at, 0)) @ out else -out
            count = max(2, round(run / 0.15))
            for i in range(count * 8):
                s = i / (count * 8)
                puff = abs(math.sin(math.pi * (s * count + 0.5 * j / 6))) * abs(math.sin(math.pi * (s * count - 0.5 * j / 6)))
                row.append(a.lerp(b, s) + out * (0.004 + 0.030 * puff ** 0.5) + Vector((0, 0, z)))
        row.append(row[0])
        rows.append(row)
    lining = surface("lining", rows, c["satin"], 80)
    facing(lining, Vector((*at, top)))
    fill = cushion((LONG - 0.22, 0.62, 0.12), (*at, foot + 0.11), c["satin"], puff=0.35, wrinkle=0.02, resolution=34, seed=4, name="coffin_bed")
    bpy.context.view_layer.update()
    for vertex in fill.data.vertices:
        a = vertex.co.x
        wide = np.interp(a, [p[0] for p in CHEST], [p[1] for p in CHEST]) - 0.085
        vertex.co.y *= wide / 0.31
    head_ = pillow((0.34, 0.40, 0.15), (at[0] - LONG / 2 + 0.24, at[1], foot + 0.24), c["satin"], rot=(0, 14, 0), seed=31)
    settle(head_, [fill], sink=0.3)
    rim = [p for p in hexagon(-0.036, top - 0.004, at)]
    gathered = []
    for a, b in zip(rim, rim[1:] + rim[:1]):
        n = max(4, int((b - a).length / 0.012))
        gathered += [a.lerp(b, i / n) + Vector((0, 0, 0.006 * math.sin(i * 1.9))) for i in range(n)]
    tube(gathered, 0.013, c["satin"], closed=True, resolution=2, smooth_path=False)
    for side in (-1, 1):
        for a in (-0.30, 0.16, 0.62):
            wide = np.interp(a, [p[0] for p in CHEST], [p[1] for p in CHEST])
            slant = math.degrees(math.atan2(-(0.365 - 0.205), LONG - 0.56)) if a > -0.48 else 0
            p = Vector((at[0] + a, at[1] + side * (wide - 0.022), foot + 0.20))
            box((0.15, 0.012, 0.055), p, c["silver"], rot=(0, 0, side * slant), bevel=0.005)
            tube([p + Vector((x, side * y, z)) for x, y, z in ((-0.058, 0.01, 0.006), (-0.058, 0.034, -0.012), (-0.045, 0.040, -0.050), (0.045, 0.040, -0.050), (0.058, 0.034, -0.012), (0.058, 0.01, 0.006))], 0.0075, c["silver"], resolution=3)
    lid = [
        rings("lid", [(-0.02, top + 0.002), (0.020, top + 0.002), (0.026, top + 0.016), (0.018, top + 0.032), (-0.030, top + 0.050), (-0.052, top + 0.056), (-0.060, top + 0.098), (-0.080, top + 0.110), (-0.115, top + 0.112)], c["polished"], at, cap=True),
        turned_to(rings("lid_lining", [(-0.024, top + 0.004), (-0.06, top + 0.03), (-0.12, top + 0.052)], c["satin"], at, cap=True), (0, 0, -1)),
        tube(hexagon(-0.052, top + 0.058, at), 0.0055, c["silver"], closed=True, resolution=2, smooth_path=False),
        tube(hexagon(-0.135, top + 0.113, at), 0.004, c["silver"], closed=True, resolution=2, smooth_path=False),
        plate(crest(0.44), 0.012, Matrix.Translation((at[0] - 0.42, at[1], top + 0.116)) @ Matrix.Rotation(math.radians(90), 4, "Z"), c["silver"], bevel=0.003, name="crest"),
        plate(rounded(0.40, 0.105, 0.02), 0.008, Matrix.Translation((at[0] + 0.30, at[1], top + 0.114)), c["silver"], bevel=0.002, name="nameplate"),
    ]
    card = Matrix.Translation((at[0] + 0.52, at[1] - 0.262, top - 0.10)) @ Matrix.Rotation(math.radians(6.2), 4, "Z")
    face = [card @ Vector(p) for p in ((-0.07, -0.028, 0.0), (0.07, -0.028, 0.0), (0.07, -0.040, -0.30), (-0.07, -0.040, -0.30))]
    lid_card = mesh_object("notice", [face[0], face[1], face[2], face[3]], [(3, 2, 1, 0)], [(0, 1), (1, 1), (1, 0), (0, 0)], material("castlenotice", image="castlenotice", rough=0.8))
    tube([card @ Vector(p) for p in ((-0.05, -0.029, -0.004), (0, -0.030, 0.085), (0.05, -0.029, -0.004))], 0.0025, c["gold"], resolution=2)
    assert lid_card
    hinge = (at[0], at[1] + 0.365, top)
    leaf = join_leaf(lid, "coffin_lid", hinge)
    leaf["shy"] = True
    return leaf, hinge


def supper(c):
    """A table for twelve, laid at one side for one."""
    u, v, top = TABLE["u"], TABLE["v"], TABLE["top"]
    parts = prop("table", (u, v, 0), tall=top, turn=90)
    low, high = extent(parts)
    collider(low.x, low.y, high.x, high.y)
    prop("throne", (u, high.y + 0.36, 0), tall=1.92, turn=-90)
    collider(u - 0.42, high.y + 0.02, u + 0.42, high.y + 0.72)
    z, near = top + 0.001, high.y - 0.20
    lathe([(0, 0.004), (0.085, 0.0), (0.10, 0.004), (0.150, 0.016), (0.152, 0.020), (0.10, 0.010), (0, 0.008)], (u, near, z), c["silver"], segments=64)
    lathe([(0, 0.004), (0.075, 0.0), (0.105, 0.014), (0.107, 0.018), (0.075, 0.007), (0, 0.007)], (u, near, z + 0.012), material("castleplate", (0.035, 0.030, 0.034), 0.12, coat=1.0), segments=64)
    for x, long, kind in ((-0.205, 0.20, "fork"), (0.195, 0.23, "knife"), (0.235, 0.19, "spoon")):
        tube([(u + x, near - long / 2, z + 0.006), (u + x, near + long * 0.15, z + 0.008), (u + x, near + long / 2, z + 0.005)], 0.0042, c["silver"], resolution=2)
        if kind == "fork":
            for k in range(4):
                tube([(u + x, near - long * 0.32, z + 0.007), (u + x + (k - 1.5) * 0.007, near - long * 0.42, z + 0.005), (u + x + (k - 1.5) * 0.007, near - long * 0.62, z + 0.009)], 0.0016, c["silver"], resolution=1)
        elif kind == "knife":
            box((0.017, long * 0.55, 0.002), (u + x, near - long * 0.38, z + 0.006), c["silver"], bevel=0.0008)
        else:
            sphere(0.021, (u + x, near - long * 0.55, z + 0.007), c["silver"], scale=(0.8, 1.25, 0.22), segments=16)
    goblet = prop("goblet", (u + 0.30, near - 0.25, z), tall=0.185)
    lathe([(0, 0), (0.036, 0)], (u + 0.30, near - 0.25, z + 0.160), material("castlewine", (0.10, 0.002, 0.004), 0.04, coat=1.0), segments=32)
    assert goblet
    wine = material("castlewine", (0.10, 0.002, 0.004), 0.04, coat=1.0)
    lathe([(0, 0), (0.078, 0.004), (0.094, 0.030), (0.088, 0.070), (0.050, 0.115), (0, 0.117)], (u + 0.52, near - 0.28, z + 0.004), wine, segments=40)
    lathe([(0, 0), (0.082, 0.001), (0.098, 0.030), (0.092, 0.072), (0.052, 0.120), (0.022, 0.165), (0.019, 0.225), (0.030, 0.250)], (u + 0.52, near - 0.28, z), material("glass_castle", (0.9, 0.92, 0.95), 0.02, alpha=0.1), segments=40)
    lathe([(0, 0), (0.017, 0), (0.017, 0.012), (0.010, 0.018), (0.024, 0.040), (0.020, 0.060), (0, 0.068)], (u + 0.52, near - 0.28, z + 0.236), c["silver"], segments=8, smooth=10)
    page = Matrix.Translation((u - 0.42, near - 0.02, z + 0.0035)) @ Matrix.Rotation(math.radians(-170), 4, "Z")
    corners = [page @ Vector(p) for p in ((-0.09, -0.12, 0), (0.09, -0.12, 0), (0.09, 0.12, 0), (-0.09, 0.12, 0))]
    mesh_object("letter", corners, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], material("castleletter", image="castleletter", rough=0.85))
    lathe([(0, 0), (0.019, 0), (0.021, 0.004), (0.014, 0.006), (0, 0.005)], (u - 0.35, near - 0.16, z + 0.004), wine, segments=20)
    for x, turn in ((-0.90, 0), (0.92, 0)):
        candelabrum(c, (u + x, v, top), turn=turn)
    cluster(c, (u - 0.12, v - 0.16, top), 5, 0.10, (0.05, 0.16), 1.2)
    prop("skull", (u + 0.17, v - 0.17, top), ratio=0.3, tall=0.17, turn=200)


def books(c, at, count, turn=0):
    z = at[2]
    for k in range(count):
        thick, w, d = rng.uniform(0.028, 0.05), rng.uniform(0.16, 0.20), rng.uniform(0.22, 0.27)
        rot = turn + rng.uniform(-14, 14)
        hide = material(f"castlebook{k % 3}", scan="brown_leather", tile=0.5, tint=((0.34, 0.06, 0.05), (0.12, 0.10, 0.10), (0.24, 0.15, 0.08))[k % 3])
        box((w, d, thick), (at[0], at[1], z + thick / 2), hide, rot=(0, 0, rot), bevel=0.005)
        box((w - 0.004, d - 0.014, thick - 0.012), (at[0] + 0.006 * math.cos(math.radians(rot)), at[1] + 0.006 * math.sin(math.radians(rot)), z + thick / 2), c["linen"], rot=(0, 0, rot), bevel=0.002)
        z += thick
    return z


def picture_frame(c, u, v, z, wide, tall):
    """The Count, as he was in 1462, in more gold than he needs."""
    face = v + 0.045
    mesh_object("count", [(u + wide / 2, face, z - tall / 2), (u - wide / 2, face, z - tall / 2), (u - wide / 2, face, z + tall / 2), (u + wide / 2, face, z + tall / 2)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], material("castlecount", image="castlecount", rough=0.38))
    box((wide + 0.1, 0.03, tall + 0.1), (u, v + 0.016, z), c["oak"], bevel=0.004)
    for grow, r, off in ((0.0, 0.020, 0.052), (0.045, 0.034, 0.060), (0.095, 0.022, 0.040)):
        a, b = wide / 2 + grow, tall / 2 + grow
        tube([(u - a, v + off, z - b), (u + a, v + off, z - b), (u + a, v + off, z + b), (u - a, v + off, z + b)], r, c["gold"], closed=True, resolution=3, smooth_path=False)
    a, b = wide / 2 + 0.045, tall / 2 + 0.045
    for n, (p, q) in ((22, ((-a, -b), (a, -b))), (22, ((-a, b), (a, b))), (27, ((-a, -b), (-a, b))), (27, ((a, -b), (a, b)))):
        for k in range(n + 1):
            sphere(0.0125, (u + p[0] + (q[0] - p[0]) * k / n, v + 0.095, z + p[1] + (q[1] - p[1]) * k / n), c["gold"], segments=8)
    for s in (-1, 1):
        for t in (-1, 1):
            for r, off in ((0.062, 0.075), (0.036, 0.105)):
                sphere(r, (u + s * a, v + off - 0.02, z + t * b), c["gold"], segments=16, scale=(1, 0.5, 1))
    plate(crest(0.34), 0.02, Matrix.Translation((u, v + 0.085, z + b + 0.10)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["gold"], bevel=0.005, name="frame_crest")


def hearthside(c):
    h = HEARTH
    shelf = h["high"] + 0.42
    prop("logs", (h["u"], h["v"] + 0.02, 0.02), wide=1.05, only=("FirePlaceLogs", "FirePlaceRack", "FirePlaceAshes"))
    picture_frame(c, h["u"], h["face"] - 0.12, shelf + 0.92, 1.02, 1.235)
    for x in (-1.22, 1.22):
        cluster(c, (h["u"] + x, h["face"] + 0.01, shelf), 5, tall=(0.07, 0.30), line=(0.16, 0, 0))
    prop("skull", (h["u"] - 0.74, h["face"] + 0.03, shelf), ratio=0.3, tall=0.185, turn=8)
    books(c, (h["u"] + 0.76, h["face"] + 0.02, shelf), 3, 80)
    prop("armchair", (8.33, -4.72, 0), tall=1.14, turn=145)
    collider(7.95, -5.1, 8.75, -4.3)
    for x in (-1.0, 1.0):
        cluster(c, (h["u"] + x * 1.62, h["face"] + 0.33, 0), 4, 0.12, (0.10, 0.34))


def carpet(c):
    u0, u1, half = 0.42, 8.62, 0.77
    point = lambda s, t: Vector((u0 + (u1 - u0) * t, half - 2 * half * s, 0.009 + 0.004 * noise.noise(Vector((s * 3, t * 14, 0.5))) + 0.002 * noise.noise(Vector((s * 9, t * 50, 2)))))
    grid = [(i / 16, j / 160) for j in range(161) for i in range(17)]
    faces = [(j * 17 + i, j * 17 + i + 1, (j + 1) * 17 + i + 1, (j + 1) * 17 + i) for j in range(160) for i in range(16)]
    mesh_object("runner", [point(*p) for p in grid], faces, grid, c["runner"])
    for u, way in ((u0, -1), (u1, 1)):
        for k in range(110):
            v = -half + 0.01 + k * (2 * half - 0.02) / 109
            tube([(u, v, 0.008), (u + way * 0.03, v + rng.uniform(-0.004, 0.004), 0.007), (u + way * 0.062, v + rng.uniform(-0.008, 0.008), 0.004)], 0.0024, c["gold"] if k % 3 else c["shroud"], resolution=1)


def banners(c):
    """His arms, hung high enough to be out of reach of the candles."""
    for (cu, cv), way in (((COFFIN["u"], LEFT - 0.10), Vector((1, 0, 0))), ((BACK + 0.12, 4.0), Vector((0, 1, 0)))):
        wide, z1, tall = 1.25, 4.75, 3.05
        off = Vector((0, -1, 0)) if abs(way.x) else Vector((1, 0, 0))
        middle = Vector((cu, cv, 0))
        point = lambda s, t: middle + way * (0.5 - s) * -wide + off * (0.03 + 0.030 * math.sin(s * 15 + 1.5 * t) * (0.25 + t)) + Vector((0, 0, z1 - tall * t))
        grid = [(i / 48, j / 60) for j in range(61) for i in range(49)]
        faces = [(j * 49 + i, (j + 1) * 49 + i, (j + 1) * 49 + i + 1, j * 49 + i + 1) for j in range(60) for i in range(48)]
        cloth = mesh_object("banner", [point(*p) for p in grid], faces, [(s, 1 - t) for s, t in grid], c["banner"])
        cloth.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
        ends = [middle + way * s * (wide / 2 + 0.10) + off * 0.03 + Vector((0, 0, z1 + 0.012)) for s in (-1, 1)]
        tube(ends, 0.017, c["iron"], resolution=3, smooth_path=False)
        for e in ends:
            sphere(0.034, e, c["gold"], segments=16)
        for k in range(42):
            foot = point((k + 0.5) / 42, 1.0)
            tube([foot, foot - Vector((0, 0, 0.085))], 0.0055, c["gold"], resolution=1, smooth_path=False)


def drapes(c):
    """Crimson velvet at the two side windows, on iron poles."""
    u = FRONT - 0.20
    for w in WINDOWS:
        v, z = w["v"], 4.82
        tube([(u, v - 1.66, z), (u, v + 1.66, z)], 0.021, c["iron"], resolution=3, smooth_path=False)
        for s in (-1, 1):
            sphere(0.045, (u, v + s * 1.68, z), c["gold"], segments=16)
            tube([(u, v + s * 1.45, z), (FRONT, v + s * 1.45, z)], 0.014, c["iron"], resolution=2, smooth_path=False)
            hung((u, v + s * 1.60), (u, v + s * 0.10), 0.03, z - 0.01, c["velvet"], 1.45, folds=8, deep=0.055, thick=0.010, pinch=0.74, waist=1.15)
            for k in range(9):
                torus(0.032, 0.005, (u, v + s * (0.14 + 1.44 * k / 8), z - 0.008), c["gold"], rot=(90, 0, 0), segments=16, sides=6)


def looking_glass(c):
    """A mirror with a black cloth thrown over it, as is done in a house where there has been a death."""
    v, z, u = -3.95, 2.42, BACK
    parts = prop("mirror", (u + 0.05, v, z - 0.80), tall=1.60, turn=90)
    silver = material("castlemirror", (0.80, 0.82, 0.84), 0.03, 1.0)
    silver["unlit"] = True
    for obj in parts:
        for slot in obj.material_slots:
            if "Glass" in slot.material.name:
                slot.material = silver
    def point(s, t):
        a, edge = (s - 0.5), 0.60 + 0.10 * math.sin(s * 2.0)
        over = 0.07 * math.exp(-((t - 0.07) / 0.05) ** 2) * (1 - (2 * a) ** 2)
        drop = t * (0.62 + 0.95 * s ** 1.6)
        crown = 0.78 - 0.46 * (2 * a) ** 2 * (0.5 + 0.5 * abs(2 * a))
        fold = 0.020 * math.sin(s * 34 + t * 2) * min(t * 4, 1)
        return Vector((u + 0.115 + over + fold, v - a * (1.12 + 0.12 * t) * edge / 0.6, z + crown + 0.03 - drop))
    sheet(point, 110, 50, (1.3, 1.5), c["shroud"], 0.006, "mourning")
    bracket = [(u + 0.02, v, z + 0.80), (u + 0.09, v, z + 0.81)]
    tube(bracket, 0.012, c["iron"], resolution=2, smooth_path=False)


def perched(name, at, tall, turn, frame):
    """A piece with bones, stopped at one frame of what it does."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(disco_things.DISCO / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.scene.frame_set(frame)
    graph, kept = bpy.context.evaluated_depsgraph_get(), []
    for obj in [o for o in fresh if o.type == "MESH" and o.data.materials]:
        still = bpy.data.objects.new(name, bpy.data.meshes.new_from_object(obj.evaluated_get(graph)))
        bpy.context.scene.collection.objects.link(still)
        still.matrix_world = obj.matrix_world.copy()
        still["keep_uv"] = still["scan"] = True
        for slot in still.material_slots:
            ignore_vertex_colours(slot.material)
            slot.material.name, slot.material["unlit"] = name, False
        kept.append(still)
    for obj in fresh:
        bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()
    low, high = extent(kept)
    middle = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    for obj in kept:
        obj.matrix_world = place(at, (0, 0, turn), tall / (high.z - low.z)) @ Matrix.Translation(-middle) @ obj.matrix_world
    bpy.context.scene.frame_set(1)
    return kept


def side_table(c, u, v):
    lathe([(0.17, 0), (0.17, 0.03), (0.06, 0.06), (0.035, 0.12), (0.055, 0.24), (0.03, 0.36), (0.045, 0.50), (0.12, 0.62), (0.24, 0.64), (0.25, 0.665), (0.24, 0.68), (0, 0.68)], (u, v, 0), c["oak"], segments=8, smooth=12)
    collider(u - 0.2, v - 0.2, u + 0.2, v + 0.2)
    return 0.68


def night_things(c):
    z = side_table(c, 5.50, 5.50)
    candelabrum(c, (5.50, 5.54, z), turn=20, tall=0.44)
    z = side_table(c, 8.22, 5.42)
    high = books(c, (8.18, 5.46, z), 3, 10)
    cluster(c, (8.30, 5.30, z), 2, 0.05, (0.08, 0.15), 2.2)
    prop("skull", (8.17, 5.47, high), ratio=0.3, tall=0.15, turn=-30)
    prop("chest", (BED["u"], 3.24, 0), wide=1.02, turn=0)
    collider(BED["u"] - 0.54, 2.92, BED["u"] + 0.54, 3.56)
    prop("clock", (BACK + 0.30, 1.42, 0), tall=2.45, turn=0)
    collider(BACK, 1.05, BACK + 0.62, 1.78)


def lights(c):
    for u, v, z in CHANDELIERS:
        parts, _ = lit_piece("chandelier", "fire", (u, v, z - 0.45), 2, 60, 0.05, tall=1.66)
        top = max(extent([o])[1].z for o in parts)
        links = int((TOP - 0.20 - top) / 0.055) + 1
        for k in range(links):
            torus(0.026, 0.0062, (u, v, top + 0.02 + k * 0.055), c["iron"], rot=(90, 0, 90 * (k % 2)), segments=16, sides=6, name="link").scale = (0.72, 1.35, 1)
    for u, v in STANDS:
        lit_piece("stand", "lambert3", (u, v, 0), side_of(v), 46, 0.03, tall=1.86)
        collider(u - 0.26, v - 0.26, u + 0.26, v + 0.26)
    for w in WINDOWS:
        cluster(c, (FRONT - 0.03, w["v"], w["low"]), 7, tall=(0.05, 0.24), line=(0, 0.72, 0))
    u, v = COFFIN["u"], COFFIN["v"]
    for s in (-1, 1):
        cluster(c, (u + s * 1.32, v - 0.78, COFFIN["base"] / 2), 4, 0.10, (0.05, 0.22))
        cluster(c, (u + s * 1.18, v + 0.66, COFFIN["base"]), 4, 0.10, (0.08, 0.30))
    for u, v in COLUMNS:
        for s in (-1, 1):
            cluster(c, (u + s * 0.33, v + math.copysign(0.22, v), 0), 3, 0.075, (0.06, 0.24))


def organ(c):
    u, v, tall = ORGAN
    parts = prop("organ", (u, v, 0), tall=tall, turn=180)
    low, high = extent(parts)
    collider(low.x, RIGHT, high.x, high.y)
    cluster(c, (0.62, -5.35, 0), 6, 0.16, (0.10, 0.36), 3.0)
    cluster(c, (0.55, -2.85, 0), 4, 0.13, (0.08, 0.30), 3.0)
    cluster(c, (high.x + 0.24, -5.45, 0), 5, 0.14, (0.10, 0.34), 3.0)


def beyond(c):
    """The company on the balcony."""
    u0, u1 = BALCONY["u"]
    for s in (-1, 1):
        prop("gargoyle", (u0 + 0.46, s * 2.03, 0), tall=1.72, turn=90 + s * -16)
        collider(u0, min(s * 1.62, s * 2.5), u0 + 0.85, max(s * 1.62, s * 2.5))
    perched("raven", (u1 - 0.02, -0.86, BALCONY["rail"] - 0.004), 0.36, 215, 1)


def lay_out(c):
    moving = [inner_leaf(c), *leaves(c)]
    lid, hinge = coffin(c)
    four_poster(c), night_things(c), supper(c), hearthside(c), carpet(c), banners(c), drapes(c), looking_glass(c), lights(c), beyond(c)
    organ(c)
    return [*moving, lid], hinge
