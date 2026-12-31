"""The hall itself: blocks of stone, two clustered columns, and six bays of ribbed vault with the moon coming in under them."""

import os

import numpy as np
from castle_plan import *
from corridor_door import join_leaf
from disco_house import surface
from kit import *
from kit import _link

SHOWN = os.environ.get("PREVIEW") == "1"
SIDE = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""Stands a flat outline up so that it faces out from the hotel, with its x running left."""
FLAMES = []
EMBER, WICK, MOONLIGHT, ROSE = (1.0, 0.40, 0.11), (1.0, 0.56, 0.22), (0.50, 0.66, 1.0), (1.0, 0.05, 0.03)


def tube(points, radius, mat, closed=False, resolution=5, name="tube", smooth_path=True, step=6):
    """The kit's tube swept straight into a mesh, as a curve costs more the fuller the scene is."""
    path = np.array([tuple(p) for p in points], float)
    if smooth_path and len(path) > 2:
        ends = (path[-1:], path[:2]) if closed else (2 * path[:1] - path[1:2], 2 * path[-1:] - path[-2:-1])
        p = np.concatenate([ends[0], path, ends[1]])
        t = (np.arange(step) / step)[:, None, None]
        a, b, d, e = (p[k : k + len(p) - 3] for k in range(4))
        rounded_ = 0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t**2 + (3 * b - a - 3 * d + e) * t**3)
        path = rounded_.transpose(1, 0, 2).reshape(-1, 3)
        if not closed:
            path = np.concatenate([path, p[-2:-1]])
    n, sides = len(path), 4 + 2 * resolution
    after, before = np.roll(path, -1, 0), np.roll(path, 1, 0)
    if not closed:
        after[-1], before[0] = path[-1], path[0]
    unit = lambda w: w / np.maximum(np.linalg.norm(w, axis=-1, keepdims=True), 1e-12)
    into, out = unit(path - before), unit(after - path)
    if not closed:
        into[0], out[-1] = out[0], into[-1]
    way = unit(into + out)
    miter = 1 / np.clip((way * out).sum(1), 0.5, 1)
    frame = np.empty((n, 2, 3))
    normal = np.cross(way[0], (0, 0, 1) if abs(way[0][2]) < 0.9 else (1, 0, 0))
    for k in range(n):
        normal = normal - way[k] * normal.dot(way[k])
        normal /= np.linalg.norm(normal)
        frame[k] = normal, np.cross(way[k], normal)
    turn = np.arange(sides) / sides * math.tau
    across = np.cos(turn)[None, :, None] * frame[:, None, 0] + np.sin(turn)[None, :, None] * frame[:, None, 1]
    bend = out - into
    size = np.linalg.norm(bend, axis=1, keepdims=True)
    bend = np.where(size > 1e-6, bend / np.maximum(size, 1e-6), 0)
    across += ((across * bend[:, None]).sum(2) * (miter - 1)[:, None])[..., None] * bend[:, None]
    verts = (path[:, None] + radius * across).reshape(-1, 3)
    loops = n if closed else n - 1
    j, i = np.mgrid[:loops, :sides]
    nj, ni = (j + 1) % n, (i + 1) % sides
    faces = np.stack([j * sides + i, j * sides + ni, nj * sides + ni, nj * sides + i], -1).reshape(-1, 4).tolist()
    if closed:
        first, last = frame[0], frame[-1]
        slip = round(math.atan2(last[0].dot(first[1]), last[0].dot(first[0])) / math.tau * sides)
        for f in faces[-sides:]:
            f[2], f[3] = ((f[2] + slip) % sides), ((f[3] + slip) % sides)
    else:
        faces += [list(range(sides))[::-1], list(range((n - 1) * sides, n * sides))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return _link(name, mesh, Matrix(), mat, 40)


def lamp(kind, at, energy, colour, group, channel, **options):
    """Every flame keeps to one channel of a light map, to be given its colour and its flicker live."""
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group=group, **options)


def stuff():
    stone = dict(mapping="world")
    return {
        "block": material("castleblock", scan="medieval_blocks_03", tile=2.0, tint=(0.62, 0.58, 0.56), **stone),
        "web": material("castleweb", scan="medieval_blocks_03", tile=1.5, tint=(0.52, 0.49, 0.48), **stone),
        "ashlar": material("castleashlar", scan="concrete_wall_006", tile=1.3, tint=(0.50, 0.47, 0.44), bump=0.8),
        "flag": material("castleflag", scan="large_floor_tiles_02", tile=2.4, tint=(0.52, 0.49, 0.48), **stone),
        "rough": material("castleout", scan="castle_brick_01", tile=2.6, tint=(0.50, 0.50, 0.52), **stone),
        "slate": material("castleslate", scan="grey_roof_tiles_02", tile=2.0, tint=(0.42, 0.42, 0.48)),
        "oak": material("castleoak", scan="dark_wood", tile=1.1, mapping="grain", tint=(0.36, 0.31, 0.27)),
        "polished": material("castlepolished", (0.018, 0.012, 0.012), 0.16, coat=1.0),
        "iron": material("castleiron", (0.055, 0.052, 0.055), 0.46, 0.9),
        "gold": material("castlegold", (0.74, 0.49, 0.20), 0.30, 1.0),
        "silver": material("castlesilver", (0.70, 0.69, 0.67), 0.22, 1.0),
        "velvet": material("castlevelvet", scan="velour_velvet", tile=0.5, tint=(0.60, 0.035, 0.05)),
        "damask": material("castledamask", scan="floral_jacquard", tile=0.55, tint=(0.62, 0.045, 0.06)),
        "shroud": material("castleshroud", scan="velour_velvet", tile=0.6, tint=(0.045, 0.040, 0.046)),
        "satin": material("castlesatin", scan="crepe_satin", tile=0.7, tint=(0.72, 0.03, 0.045)),
        "linen": material("castlelinen", scan="rough_linen", tile=0.5, tint=(0.86, 0.82, 0.76)),
        "wax": material("castlewax", (0.80, 0.71, 0.53), 0.42),
        "runner": material("castlerunner", image="castlerunner", rough=0.95),
        "banner": material("castlebanner", image="castlebanner", rough=0.92),
        "leading": material("sheer_castleleading", image="castleleading", rough=0.2, tile=0.62, cutout=True),
        "rose": material("sheer_castlerose", image="castlerose", rough=0.25, cutout=True),
        "soot": material("castlesoot", (0.012, 0.010, 0.010), 0.95),
    }


def turned_to(obj, way):
    """Makes a sheet show its face to whoever looks at it against `way`."""
    normals = np.empty(len(obj.data.polygons) * 3)
    areas = np.empty(len(obj.data.polygons))
    obj.data.polygons.foreach_get("normal", normals)
    obj.data.polygons.foreach_get("area", areas)
    if (normals.reshape(-1, 3) * areas[:, None]).sum(0) @ np.array(way, float) < 0:
        obj.data.flip_normals()
    return obj


def standing(outline, u0, u1, mat, holes=(), bevel=0.0, name="wall"):
    return plate(outline, u1 - u0, Matrix.Translation(((u0 + u1) / 2, 0, 0)) @ SIDE, mat, holes=holes, bevel=bevel, name=name)


def along(outline, v0, v1, mat, holes=(), bevel=0.0, name="wall"):
    """The same for a wall that runs away from the hotel's door: x of the outline is how far out."""
    stand = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return plate(outline, v1 - v0, Matrix.Translation((0, (v0 + v1) / 2, 0)) @ stand, mat, holes=holes, bevel=bevel, name=name)


def oblong(a0, b0, a1, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def walls(c):
    high = TOP + 0.25
    standing(oblong(RIGHT - THICK, -0.3, LEFT + THICK, high), FRONT, FRONT + THICK, c["block"], holes=[head(DOORWAY), *(head(w) for w in WINDOWS)], name="wall_front")
    standing(oblong(RIGHT - THICK, -0.3, LEFT + THICK, high), BACK - 0.08, BACK, c["block"], holes=[oblong(-0.462, -0.29, 0.462, 2.105)], name="wall_back")
    h = HEARTH
    along(oblong(BACK - 0.08, -0.3, FRONT, high), RIGHT - THICK, RIGHT, c["block"], holes=[oblong(h["u"] - h["half"], -0.29, h["u"] + h["half"], h["high"] + 0.4)], name="wall_right")
    along(oblong(BACK - 0.08, -0.3, FRONT, high), LEFT, LEFT + THICK, c["block"], name="wall_left")
    plate(oblong(BACK - 0.13, RIGHT, FRONT + THICK, LEFT), 0.2, Matrix.Translation((0, 0, -0.1)), c["flag"], bevel=0, name="floor")
    collider(BACK - 0.3, RIGHT, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, LEFT)
    collider(BACK, RIGHT - 0.3, FRONT, RIGHT + 0.07), collider(BACK, LEFT - 0.07, FRONT, LEFT + 0.3)
    half = DOORWAY["half"]
    collider(FRONT - 0.04, RIGHT, FRONT + THICK, -half), collider(FRONT - 0.04, half, FRONT + THICK, LEFT)


def shaft(c, u, v, r, z0, z1, segments=14):
    lathe([(r, z0), (r, z1)], (u, v, 0), c["ashlar"], segments=segments, name="shaft")


BASE = [(0.0, 0.0), (1.55, 0.0), (1.55, 0.10), (1.42, 0.14), (1.42, 0.22), (1.30, 0.25), (1.18, 0.26), (1.22, 0.30), (1.10, 0.345), (1.0, 0.36)]
CAPITAL = [(1.0, 0.0), (1.12, 0.012), (1.12, 0.045), (1.0, 0.06), (1.04, 0.14), (1.20, 0.24), (1.46, 0.31), (1.52, 0.32), (1.52, 0.38), (1.40, 0.40), (0.0, 0.40)]


def bundle(c, u, v, core, thin, turns, leaves=True):
    """Shafts round a core, a moulded foot, and a capital with curled leaves."""
    wide = core + thin * 1.25
    sides = 40
    lathe([(r * wide, z) for r, z in BASE], (u, v, 0), c["ashlar"], segments=sides, name="base")
    low = SPRING - 0.40
    shaft(c, u, v, core, 0.3, low + 0.02, 28)
    for t in turns:
        shaft(c, u + core * math.cos(t), v + core * math.sin(t), thin, 0.3, low + 0.02)
        torus(thin * 1.25, 0.012, (u + core * math.cos(t), v + core * math.sin(t), 1.32), c["ashlar"], segments=16, sides=6)
    lathe([(r * wide, low + z) for r, z in CAPITAL], (u, v, 0), c["ashlar"], segments=sides, name="capital")
    for k in range(12 if leaves else 0):
        t = k / 12 * math.tau
        way = Vector((math.cos(t), math.sin(t), 0))
        foot = Vector((u, v, low + 0.07)) + way * wide * 1.02
        path = [foot, foot + way * 0.03 + Vector((0, 0, 0.09)), foot + way * 0.09 + Vector((0, 0, 0.17)), foot + way * 0.135 + Vector((0, 0, 0.17)), foot + way * 0.14 + Vector((0, 0, 0.135))]
        tube(path, 0.021, c["ashlar"], resolution=2, step=3, name="leaf")
        sphere(0.030, path[-1], c["ashlar"], segments=8)


def supports(c):
    for u, v in COLUMNS:
        bundle(c, u, v, 0.150, 0.0595, np.linspace(0, math.tau, 9)[:-1])
        collider(u - 0.30, v - 0.30, u + 0.30, v + 0.30)
    for v in LINES[1:3]:
        for u in (BACK, FRONT):
            bundle(c, u, v, 0.115, 0.0455, np.linspace(0, math.tau, 9)[:-1])
            collider(u - 0.24, v - 0.24, u + 0.24, v + 0.24)
    for v in (RIGHT, LEFT):
        for u in ROWS:
            bundle(c, u, v, 0.115, 0.0455, np.linspace(0, math.tau, 9)[:-1])


def vault_at(mid, half, s):
    return mid + half * s


def ribs(c, path, thick):
    """A moulded rib: a broad back, a roll below it."""
    tube(path, thick, c["ashlar"], resolution=3, step=2, smooth_path=False, name="rib")
    tube([p - Vector((0, 0, thick * 1.05)) for p in path], thick * 0.52, c["ashlar"], resolution=3, step=2, smooth_path=False, name="rib_roll")


def vault(c):
    """Each bay is two pointed tunnels that cross. All four webs share one curve, so that they meet along the diagonals."""
    fine = np.concatenate([np.linspace(0, 0.8, 13), np.linspace(0.84, 1, 9)])
    curve = [k / 30 for k in range(-30, 31)]
    curve = [math.copysign(1 - (1 - abs(s)) ** 1.5, s) for s in curve]
    z = lambda s: SPRING + RISE * pointed(s)
    for u0, u1 in zip(ROWS, ROWS[1:]):
        for v0, v1 in zip(LINES, LINES[1:]):
            (mu, hu), (mv, hv) = ((u0 + u1) / 2, (u1 - u0) / 2), ((v0 + v1) / 2, (v1 - v0) / 2)
            for turned in (False, True):
                for sign in (-1, 1):
                    rows = []
                    for far in fine:
                        row = []
                        for q in np.linspace(-1, 1, 25):
                            s, t = (sign * far, far * q) if not turned else (far * q, sign * far)
                            row.append((mu + hu * s, mv + hv * t, z(far * q)))
                        rows.append(row)
                    web = surface("web", rows, c["web"], 70)
                    turned_to(web, (0, 0, -1))
            for sign in (-1, 1):
                ribs(c, [Vector((mu + hu * s, mv + sign * hv * s, z(s) - 0.02)) for s in curve], 0.070)
            spot = (mu, mv, TOP - 0.20)
            lathe([(0, 0), (0.09, 0.0), (0.15, 0.03), (0.17, 0.08), (0.15, 0.14), (0.19, 0.17), (0.19, 0.22), (0, 0.22)], spot, c["ashlar"], segments=32, name="boss")
            for k in range(8):
                a = k / 8 * math.tau
                sphere(0.048, (mu + 0.105 * math.cos(a), mv + 0.105 * math.sin(a), TOP - 0.185), c["gold"], segments=12, scale=(1, 1, 0.5))
            sphere(0.055, (mu, mv, TOP - 0.20), c["gold"], segments=16, scale=(1, 1, 0.6))
            for v in (v0, v1):
                ribs(c, [Vector((mu + hu * s, v, z(s) - 0.02)) for s in curve], 0.095 if abs(v) < 5 else 0.075)
            for u in (u0, u1):
                ribs(c, [Vector((u, mv + hv * s, z(s) - 0.02)) for s in curve], 0.095 if u == ROWS[1] else 0.075)


def foils(v, z, r, lobes, turn=0.0, steps=14):
    """A cusped round, as pierced through stone."""
    middle, lobe, ring = r * 0.50, r * 0.50, []
    for k in range(lobes * steps):
        a = k / (lobes * steps) * math.tau
        off = (a + math.pi / lobes) % (math.tau / lobes) - math.pi / lobes
        far = middle * math.cos(off) + math.sqrt(max(lobe**2 - (middle * math.sin(off)) ** 2, 0))
        ring.append((v + far * math.cos(a + turn), z + far * math.sin(a + turn)))
    return ring


def tracery(c, opening, u, rose):
    """Two lancets and a cusped round over them, cut out of one slab of stone, with leaded glass behind."""
    v, half, low, spring, rise = opening["v"], opening["half"], opening["low"], opening["spring"], opening["rise"]
    bar, lancet = 0.075, (half - 0.075 * 1.5) / 2
    offset = bar / 2 + lancet
    lights = [{"v": v + s * offset, "half": lancet, "low": low + bar, "spring": spring - 0.12, "rise": lancet * 1.72} for s in (-1, 1)]
    r = half * 0.44
    eye = spring + rise * 0.50
    holes = [*(head(l, 10) for l in lights), circle(r, 40, (v, eye))]
    outline = head({**opening, "low": low}, grow=0.02)
    standing(outline, u - 0.07, u + 0.07, c["ashlar"], holes=holes, bevel=0.022, name="tracery")
    standing(circle(r + 0.03, 40, (v, eye)), u - 0.035, u + 0.035, c["ashlar"], holes=[foils(v, eye, r * 0.98, 6, math.pi / 6)], bevel=0.012, name="cusps")
    for l in lights:
        tube([(u - 0.07, a, b) for a, b in head(l, 10)], 0.016, c["ashlar"], closed=True, resolution=2, smooth_path=False)
        standing(head(l, 10, 0.01), u - 0.003, u + 0.003, c["leading"], name="glazing")
    tube([(u - 0.07, a, b) for a, b in circle(r, 40, (v, eye))], 0.018, c["ashlar"], closed=True, resolution=2, smooth_path=False)
    if rose:
        picture((u + 0.012, v, eye), 2 * r, 2 * r, (-1, 0, 0), c["rose"])
    for l in lights:
        for z in np.arange(low + 0.6, spring, 0.55):
            tube([(u - 0.012, l["v"] - lancet, z), (u - 0.012, l["v"] + lancet, z)], 0.007, c["iron"], resolution=2, smooth_path=False)


def surround(c, opening, u, side, wide=0.13, jamb=True):
    """Rolls of moulding round an opening on one face of the wall."""
    ring = head(opening)[1:] + head(opening)[:1]
    for grow, r, off in ((0.02, 0.040, 0.0), (0.095, 0.052, 0.012), (0.175, 0.034, 0.0)):
        path = head(opening, grow=grow)
        path = path[1:] + path[:1]
        if not jamb:
            path = [(a, max(b, 0.0)) for a, b in path]
        tube([(u + side * off, a, b) for a, b in path], r, c["ashlar"], resolution=3, smooth_path=False, name="archivolt")
    assert ring


def windows(c):
    for w in WINDOWS:
        tracery(c, w, FRONT + 0.30, True)
        surround(c, w, FRONT, -1), surround(c, w, FRONT + THICK, 1)
        v, half, low = w["v"], w["half"], w["low"]
        span(FRONT - 0.16, v - half - 0.10, low - 0.09, FRONT + 0.24, v + half + 0.10, low, c["ashlar"], bevel=0.018)
    surround(c, DOORWAY, FRONT, -1, jamb=False), surround(c, DOORWAY, FRONT + THICK, 1, jamb=False)
    over = {**DOORWAY, "low": DOORWAY["spring"]}
    half, spring, rise = DOORWAY["half"], DOORWAY["spring"], DOORWAY["rise"]
    r = 0.44
    holes = [circle(r, 40, (0, spring + 0.62)), *([(s * 0.60 + x, spring + y) for x, y in ((-0.20, 0.12), (0.24, 0.12), (0.10, 0.36))] for s in (-1, 1))]
    holes[1] = [(-x, y) for x, y in reversed(holes[2])]
    outline = head(over, grow=0.02)
    standing(outline, FRONT + 0.24, FRONT + 0.38, c["ashlar"], holes=holes, bevel=0.016, name="tympanum")
    standing(circle(r + 0.03, 40, (0, spring + 0.62)), FRONT + 0.275, FRONT + 0.345, c["ashlar"], holes=[foils(0, spring + 0.62, r * 0.98, 6, math.pi / 6)], bevel=0.012, name="cusps")
    tube([(FRONT + 0.24, a, b) for a, b in circle(r, 40, (0, spring + 0.62))], 0.018, c["ashlar"], closed=True, resolution=2, smooth_path=False)
    picture((FRONT + 0.32, 0, spring + 0.62), 2 * r, 2 * r, (-1, 0, 0), c["rose"])
    for hole in holes[1:]:
        standing(hole, FRONT + 0.308, FRONT + 0.312, c["leading"], name="glazing")


def leaves(c):
    """The two halves of the balcony door: oak below, leaded glass above in two pointed lights each."""
    half, top, u, found = DOORWAY["half"], DOORWAY["spring"] - 0.012, FRONT + 0.31, []
    for sign, name in ((-1, "balcony_right"), (1, "balcony_left")):
        inner, outer = 0.004, half - 0.004
        spots = lambda a, b: sorted((sign * a, sign * b))
        v0, v1 = spots(inner, outer)
        lights, wide = [], (outer - inner - 0.30) / 2
        for k in range(2):
            mid = sign * (inner + 0.10 + wide / 2 + k * (wide + 0.10))
            lights.append(head({"v": mid, "half": wide / 2, "low": 0.96, "spring": top - 0.42, "rise": 0.28}, 8))
        parts = [standing(oblong(v0, 0.012, v1, top), u - 0.028, u + 0.028, c["oak"], holes=lights, bevel=0.005, name="leaf")]
        for l in lights:
            parts.append(standing(l, u - 0.002, u + 0.002, c["leading"], name="glazing"))
            for face in (-1, 1):
                parts.append(tube([(u + face * 0.028, a, b) for a, b in l], 0.010, c["oak"], closed=True, resolution=2, smooth_path=False))
        for face in (-1, 1):
            for k in range(2):
                mid = sign * (inner + 0.10 + wide / 2 + k * (wide + 0.10))
                parts += linenfold(c, lambda x, z, d, mid=mid, face=face: (u + face * (0.028 + d), mid + x, z), wide, 0.14, 0.84)
            for z in (0.90, top - 0.06):
                a, b = spots(0.20, outer - 0.01)
                parts.append(span(u + face * 0.030 - 0.004, a, z - 0.022, u + face * 0.030 + 0.004, b, z + 0.022, c["iron"], bevel=0.002))
            parts.append(torus(0.045, 0.008, (u + face * 0.050, sign * 0.075, 1.02), c["iron"], rot=(0, 90, 0), segments=24, sides=8))
            parts.append(cylinder(0.024, 0.02, (u + face * 0.036, sign * 0.075, 1.065), c["iron"], rot=(0, 90, 0), segments=16))
        leaf = join_leaf(parts, name, (u, sign * outer, 0))
        found.append(leaf)
    return found


def linenfold(c, spot, wide, z0, z1, folds=2):
    """A panel carved like hanging linen. `spot(x, z, depth)` says where it goes."""
    xs = np.linspace(-0.5, 0.5, 8 * folds * 2 + 1)
    rows = []
    for z, lift in ((z0, 0.0), (z0 + 0.012, 1.0), ((z0 + z1) / 2, 1.0), (z1 - 0.012, 1.0), (z1, 0.0)):
        rows.append([Vector(spot(x * wide * 0.92, z + (0.035 * abs(math.sin(math.pi * folds * (x + 0.5))) if lift and z < (z0 + z1) / 2 else -0.035 * abs(math.sin(math.pi * folds * (x + 0.5))) if lift and z > (z0 + z1) / 2 else 0), 0.004 + lift * 0.020 * abs(math.sin(2 * math.pi * folds * (x + 0.5))) ** 0.7)) for x in xs])
    return [turned_to(surface("linenfold", rows, c["oak"], 50), Vector(spot(0, z0, 1.0)) - Vector(spot(0, z0, 0.0)))]


def wainscot(c):
    """Oak as high as the chest along the walls, wherever nothing bigger stands."""
    top = 1.42
    runs = []
    h, g = HEARTH, 0.26
    for a, b in ((BACK + g, ORGAN[0] - 1.32), (ORGAN[0] + 1.32, ROWS[1] - g), (ROWS[1] + g, h["u"] - h["breast"] - 0.02), (h["u"] + h["breast"] + 0.02, FRONT - g)):
        runs.append((a, b, lambda s, z, d: (s, RIGHT + d, z)))
    for a, b in ((BACK + g, ROWS[1] - g), (ROWS[1] + g, BED["u"] - BED["half"] - 0.12), (BED["u"] + BED["half"] + 0.12, FRONT - g)):
        runs.append((a, b, lambda s, z, d: (s, LEFT - d, z)))
    for a, b in ((RIGHT + g, -2 - g), (-2 + g, -0.62), (0.62, 2 - g), (2 + g, LEFT - g)):
        runs.append((a, b, lambda s, z, d: (BACK + d, s, z)))
    for a, b, put in runs:
        if b - a < 0.25:
            continue
        count = max(1, round((b - a) / 0.46))
        wide = (b - a) / count
        def slab(s0, s1, z0, z1, deep, bevel=0.004):
            p, q = Vector(put(s0, z0, 0.0)), Vector(put(s1, z1, deep))
            span(min(p.x, q.x), min(p.y, q.y), z0, max(p.x, q.x), max(p.y, q.y), z1, c["oak"], bevel=bevel)
        slab(a, b, 0.0, top, 0.020, 0)
        slab(a, b, 0.0, 0.14, 0.055), slab(a, b, top - 0.10, top - 0.03, 0.050), slab(a, b, top - 0.03, top, 0.085, 0.008), slab(a, b, 0.86, 0.92, 0.046)
        for k in range(count + 1):
            s = a + k * wide
            slab(max(s - 0.035, a), min(s + 0.035, b), 0.14, top - 0.10, 0.044)
        for k in range(count):
            mid = a + (k + 0.5) * wide
            linenfold(c, lambda x, z, d, mid=mid: put(mid + x, z, 0.020 + d), wide - 0.07, 0.15, 0.85)
            small = {"v": 0, "half": (wide - 0.12) / 2, "low": 0.95, "spring": 1.05, "rise": 0.20}
            tube([put(mid + x, z, 0.026) for x, z in head(small, 8)], 0.011, c["oak"], closed=True, resolution=2, smooth_path=False)


def crest(size):
    """The Count's bat, as an outline."""
    half = [(0, -0.20), (0.035, -0.30), (0.055, -0.20), (0.085, -0.13), (0.17, -0.16), (0.30, -0.30), (0.40, -0.35), (0.50, -0.36), (0.49, -0.20), (0.46, 0.00), (0.42, 0.16), (0.37, 0.03), (0.30, 0.00), (0.26, 0.12), (0.25, 0.24), (0.19, 0.12), (0.13, 0.10), (0.09, 0.20), (0.05, 0.30), (0, 0.38)]
    return [(x * size, -y * size) for x, y in half] + [(-x * size, -y * size) for x, y in reversed(half[1:-1])]


def entrance(c):
    """The hotel's door from inside, in a pointed arch of its own."""
    arch = {"v": 0.0, "half": 0.60, "low": 0.0, "spring": 2.02, "rise": 0.95}
    outline = head(arch)
    standing(outline, BACK, BACK + 0.05, c["ashlar"], holes=[oblong(-0.462, 0.001, 0.462, 2.105)], bevel=0, name="door_field")
    for grow, r, off in ((0.02, 0.040, 0.05), (0.09, 0.050, 0.035), (0.165, 0.032, 0.02)):
        path = head(arch, grow=grow)
        path = path[1:] + path[:1]
        tube([(BACK + off, a, max(b, 0)) for a, b in path], r, c["ashlar"], resolution=3, smooth_path=False, name="archivolt")
    span(-0.02, -0.462, -0.045, BACK + 0.01, 0.462, 0.002, c["ashlar"], bevel=0.003)
    plate(crest(0.62), 0.03, Matrix.Translation((BACK + 0.06, 0, 2.42)) @ SIDE, c["gold"], bevel=0.007, name="arms")


def inner_leaf(c):
    """The Count's side of the hotel's door: planks, straps and a ring."""
    parts = []
    for k in range(6):
        v0 = -0.455 + k * 0.91 / 6
        parts.append(span(-0.041, v0 + 0.0008, 0.004, -0.006, v0 + 0.91 / 6 - 0.0008, 2.095, c["oak"], bevel=0.004))
    for z in (0.32, 1.72):
        parts.append(span(-0.006, -0.445, z - 0.026, -0.001, 0.30, z + 0.026, c["iron"], bevel=0.002))
        for s in (-1, 1):
            parts.append(tube([(-0.003, 0.28, z), (-0.003, 0.35, z + s * 0.03), (-0.003, 0.37, z + s * 0.09), (-0.003, 0.33, z + s * 0.10)], 0.008, c["iron"], resolution=2))
        parts.append(studs([(-0.002, v, z) for v in np.linspace(-0.42, 0.26, 7)], (1, 0, 0), 0.012, c["iron"]))
    parts.append(studs([(-0.006, -0.38 + k * 0.152, z) for k in range(6) for z in (0.12, 0.62, 0.92, 1.22, 1.98)], (1, 0, 0), 0.010, c["iron"]))
    parts.append(cylinder(0.045, 0.012, (-0.002, 0.385, 1.06), c["iron"], rot=(0, 90, 0), segments=24))
    parts.append(torus(0.052, 0.008, (0.012, 0.385, 1.015), c["iron"], rot=(0, 78, 0), segments=32, sides=8))
    return join_leaf(parts, "door_111_inner", (0, -0.455, 0))


def hearth(c):
    """A fireplace somebody could stand in, under a stone breast that goes all the way up."""
    h = HEARTH
    u, half, high, face, wide = h["u"], h["half"], h["high"], h["face"], h["breast"]
    for s in (-1, 1):
        a, b = sorted((u + s * half, u + s * (wide - 0.08)))
        span(a, RIGHT, 0, b, face, high + 0.02, c["ashlar"], bevel=0.012)
        span(a - 0.03, face - 0.02, 0, b + 0.03, face + 0.05, 0.16, c["ashlar"], bevel=0.012)
        for off in (0.10, 0.22, 0.34):
            x = u + s * (half + off)
            lathe([(0.045, 0.16), (0.045, high - 0.10), (0.062, high - 0.06), (0.062, high)], (x, face + 0.005, 0), c["ashlar"], segments=16)
        span(u + s * half - 0.02, RIGHT - 0.42, 0, u + s * half + 0.02, RIGHT + 0.02, high + 0.4, c["soot"], bevel=0)
    arch = {"v": u, "half": half, "low": 0.0, "spring": high - 0.34, "rise": 0.30}
    lintel = [(u - wide + 0.08, high - 0.40), (u - half, high - 0.40), *[(x, z) for x, z in reversed(head(arch)[2:])][0:], (u + half, high - 0.40), (u + wide - 0.08, high - 0.40), (u + wide - 0.08, high + 0.34), (u - wide + 0.08, high + 0.34)]
    along(lintel, RIGHT + 0.30, face + 0.02, c["ashlar"], bevel=0.008, name="lintel")
    for k in range(7):
        x = u + (k - 3) * 0.36
        ring = foils(x, high + 0.165, 0.115, 4, math.pi / 4)
        tube([(a, face + 0.022, b) for a, b in ring], 0.013, c["ashlar"], closed=True, resolution=2, smooth_path=False)
        torus(0.140, 0.012, (x, face + 0.022, high + 0.165), c["ashlar"], rot=(90, 0, 0), segments=32, sides=6)
    span(u - wide - 0.06, RIGHT, high + 0.34, u + wide + 0.06, face + 0.16, high + 0.42, c["ashlar"], bevel=0.02)
    span(u - wide - 0.01, RIGHT, high + 0.29, u + wide + 0.01, face + 0.09, high + 0.34, c["ashlar"], bevel=0.015)
    breast = [(u - wide + 0.16, high + 0.42), (u + wide - 0.16, high + 0.42), (u + wide - 0.42, 3.62), (u + wide - 0.42, TOP + 0.1), (u - wide + 0.42, TOP + 0.1), (u - wide + 0.42, 3.62)]
    along(breast, RIGHT, face - 0.12, c["block"], bevel=0.0, name="breast")
    span(u - wide + 0.30, RIGHT, 3.58, u + wide - 0.30, face - 0.04, 3.70, c["ashlar"], bevel=0.02)
    span(u - half - 0.02, RIGHT - 0.46, 0, u + half + 0.02, RIGHT - 0.42, high + 0.4, c["soot"], bevel=0)
    span(u - half, RIGHT - 0.42, 0.0, u + half, face - 0.02, 0.02, c["soot"], bevel=0)
    span(u - wide - 0.02, face, 0.0, u + wide + 0.02, face + 0.55, 0.045, c["ashlar"], bevel=0.012)
    proxy = span(u - half, RIGHT - 0.42, high + 0.38, u + half, RIGHT + 0.32, high + 0.42, c["soot"], bevel=0)
    assert proxy
    collider(u - wide, RIGHT, u + wide, face + 0.10)


def balcony(c):
    """Stone underfoot, a pierced parapet, and a very long way down."""
    (u0, u1), half, rail = BALCONY["u"], BALCONY["half"], BALCONY["rail"]
    slope = 0.75
    outline = [(u0, -half), (u1 - slope, -half), (u1, -half + slope), (u1, half - slope), (u1 - slope, half), (u0, half)]
    plate(outline, 0.24, Matrix.Translation((0, 0, -0.13)), c["flag"], bevel=0.02, name="balcony_floor")
    for grow, z in ((0.05, -0.30), (-0.05, -0.38), (-0.15, -0.46)):
        ring = [(u0, -half - grow), (u1 - slope, -half - grow), (u1 + grow, -half + slope), (u1 + grow, half - slope), (u1 - slope, half + grow), (u0, half + grow)]
        plate(ring, 0.10, Matrix.Translation((0, 0, z)), c["ashlar"], bevel=0.02, name="balcony_corbel")
    corners = outline
    for a, b in zip(corners, corners[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        run, way = (b - a).length, (b - a).normalized()
        turn = Matrix(((way.x, 0, way.y, 0), (way.y, 0, -way.x, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        count = max(1, round((run - 0.2) / 0.46))
        cell = (run - 0.24) / count
        holes = [foils(0.12 + (k + 0.5) * cell, 0.50, min(cell * 0.44, 0.21), 4, math.pi / 4) for k in range(count)]
        plate([(0, 0), (run, 0), (run, rail - 0.10), (0, rail - 0.10)], 0.13, Matrix.Translation(a) @ turn, c["ashlar"], holes=holes, bevel=0.012, name="parapet")
        mid, angle = (a + b) / 2, math.degrees(math.atan2(way.y, way.x))
        box((run + 0.06, 0.24, 0.10), (mid.x, mid.y, rail - 0.05), c["ashlar"], rot=(0, 0, angle), bevel=0.02)
        box((run + 0.04, 0.19, 0.12), (mid.x, mid.y, 0.05), c["ashlar"], rot=(0, 0, angle), bevel=0.02)
    for u, v in outline[1:5]:
        lathe([(0.17, 0), (0.17, rail + 0.03), (0.20, rail + 0.05), (0.20, rail + 0.10), (0, rail + 0.10)], (u, v, 0), c["ashlar"], segments=8, smooth=10)
    collider(u0, -half - 0.3, u1 + 0.3, -half + 0.12), collider(u0, half - 0.12, u1 + 0.3, half + 0.3), collider(u1 - 0.14, -half, u1 + 0.3, half)
    for s in (-1, 1):
        for k in range(4):
            a, b = u1 - slope * (1 - k / 4), s * (half - slope * k / 4)
            collider(a, min(b, b - s * 0.3), a + 0.3, max(b, b - s * 0.3))


def outside(c):
    """The face of the castle that the balcony hangs on, with a tower either side."""
    low, high, reach = -34.0, 13.0, 12.5
    holes = [head(DOORWAY), *(head(w) for w in WINDOWS)]
    face = standing(oblong(-reach, low, reach, high), FRONT + THICK, FRONT + THICK + 0.05, c["rough"], holes=holes, name="face")
    assert face
    u = FRONT + THICK
    for k in range(18):
        v = -reach + (k + 0.5) * 2 * reach / 18
        span(u - 0.4, v - 0.36, high, u + 0.25, v + 0.36, high + 0.95, c["rough"], bevel=0)
    span(u - 0.5, -reach, high - 0.35, u + 0.30, reach, high, c["ashlar"], bevel=0)
    for v, r, top in ((-8.6, 2.1, 17.0), (8.9, 2.5, 21.0)):
        lathe([(r * 1.5, low), (r * 1.06, -9), (r, 0), (r, top), (r * 1.16, top + 0.5), (r * 1.16, top + 1.4), (r * 1.05, top + 1.4)], (u + 0.4, v, 0), c["rough"], segments=28, smooth=30, name="tower")
        lathe([(r * 1.32, top + 1.35), (r * 0.62, top + 4.2), (r * 0.26, top + 7.6), (0.03, top + 11.5)], (u + 0.4, v, 0), c["slate"], segments=28, smooth=40, name="spire")
        tube([(u + 0.4, v, top + 11.3), (u + 0.4, v, top + 13.2)], 0.05, c["iron"], resolution=2, smooth_path=False)
    for v in (-6.6, 6.6):
        span(u, v - 0.45, low, u + 1.05, v + 0.45, 5.2, c["rough"], bevel=0)
        span(u, v - 0.45, 5.2, u + 0.6, v + 0.45, 8.4, c["rough"], bevel=0)


def glows(c):
    """The fire, the moon, and what shines out of the coffin."""
    h = HEARTH
    lamp("POINT", (h["u"], h["v"] - 0.05, 0.62), 330, EMBER, "lamps", 0, size=0.17)
    lamp("AREA", (h["u"], h["face"] + 0.06, 0.62), 110, EMBER, "lamps", 0, size=1.3, size_y=0.8, rot=(90, 0, 0))
    left, up = MOON
    way = Vector((math.cos(left) * math.cos(up), math.sin(left) * math.cos(up), math.sin(up)))
    moon = lamp("SUN", (0, 0, 0), 5.0, MOONLIGHT, "moon", 0, size=math.radians(0.8))
    moon.matrix_world = (-way).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    for w in (DOORWAY, *WINDOWS):
        lamp("AREA", (FRONT + THICK + 0.6, w["v"], w["spring"] - 0.4), 26, MOONLIGHT, "moon", 0, size=3.2, size_y=2 * w["half"], rot=(0, 78, 0))
    lamp("POINT", (COFFIN["u"], COFFIN["v"], COFFIN["base"] + 0.34), 60, ROSE, "moon", 2, size=0.12)


def shell(c):
    walls(c), supports(c), vault(c), windows(c), wainscot(c), entrance(c), hearth(c), balcony(c), outside(c), glows(c)
