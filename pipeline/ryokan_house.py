"""The ryokan's room, veranda and garden front, for Blender. Heights are from the hotel's floor; the mats lie a step above it."""

import numpy as np
from kit import *
from kit import _link
from ryokan_plan import *
from ryokan_yard import CLIMB, curved_roof, moved, paints, sweep
from trimmings import sheet

rng = random.Random(97)
RAIL = 2.72
WARM = (1, 0.80, 0.58)


def cloths():
    return {
        "bar": material("shojipine", scan="hinoki", tile=1.2, mapping="grain", bump=0.6),
        "post": material("hinoki", scan="hinoki", tile=1.2, mapping="grain", bump=0.6),
        "clay": material("juraku", scan="juraku", tile=1.8, mapping="world", bump=1.3),
        "mat": material("tatami", scan="tatami", tile=0.9, mapping="grain", bump=1.2),
        "edge": material("matborder", image="matborder.jpg", tile=0.24, mapping="grain", rough=0.85),
        "ceiling": material("ceilingcedar", scan="ceilingcedar", tile=1.9, mapping="world", bump=0.7),
        "dark": material("agedcedar", scan="agedcedar", tile=1.3, mapping="grain", bump=0.8),
        "deck": material("verandaboard", scan="agedcedar", tile=1.7, mapping="grain", rough=0.35, bump=0.7),
        "lacquer": material("blacklacquer", (0.012, 0.011, 0.012), 0.3, coat=0.3),
        "crimson": material("redlacquer", (0.30, 0.018, 0.012), 0.22, coat=0.6),
        "paper": material("shojipaper", (0.9, 0.87, 0.8), 0.9),
        "gold": material("shrinegold", (0.85, 0.55, 0.18), 0.32, 1),
        "wash": material("washiglow", (0.95, 0.85, 0.66), 0.9, glow=(1, 0.70, 0.40), power=2.6),
        "linen": material("whitecotton", scan="whitecotton", tile=0.35, bump=0.8),
        "sea": material("seigaiha", scan="seigaiha", tile=0.9, bump=0.8),
        "star": material("asanoha", scan="asanoha", tile=0.95, bump=0.8),
        "slab": material("entrystone", scan="granite_tile_03", tile=1.86, mapping="world", bump=0.6),
        "gap": material("shadowgap", (0.012, 0.01, 0.008), 0.95),
        "iron": material("castiron", (0.03, 0.03, 0.032), 0.55, 0.7),
        "tea": material("greentea", (0.16, 0.22, 0.03), 0.08, coat=0.6),
        "clayware": material("rakuware", (0.055, 0.04, 0.032), 0.35, coat=0.35),
        "celadon": material("celadon", (0.32, 0.46, 0.36), 0.2, coat=0.5),
    }


def lucky_mats():
    """Fifteen mats on a 5 by 6 grid of half mats, with no four corners meeting."""
    rows, columns = 5, 6
    owner = {}

    def crossed(i, j):
        around = [owner.get((i - a, j - b)) for a in (0, 1) for b in (0, 1)]
        return None not in around and len(set(around)) == 4

    def solve(count):
        empty = next(((i, j) for i in range(rows) for j in range(columns) if (i, j) not in owner), None)
        if empty is None:
            return True
        i, j = empty
        for di, dj in ((0, 1), (1, 0)) if (i * 7 + j * 3) % 5 < 3 else ((1, 0), (0, 1)):
            other = (i + di, j + dj)
            if other[0] >= rows or other[1] >= columns or other in owner:
                continue
            owner[empty] = owner[other] = count
            if not any(crossed(a, b) for a in range(1, rows) for b in range(1, columns)) and solve(count + 1):
                return True
            del owner[empty], owner[other]
        return False

    assert solve(0)
    mats = {}
    for cell, k in owner.items():
        mats.setdefault(k, []).append(cell)
    return mats.values()


def floor(c):
    half = (FRONT - ROOM) / 5
    for cells in lucky_mats():
        (i0, j0), (i1, j1) = min(cells), max(cells)
        u0, u1, v0, v1 = ROOM + i0 * half, ROOM + (i1 + 1) * half, -HALF + j0 * half, -HALF + (j1 + 1) * half
        top = MAT + rng.uniform(-0.0008, 0.0008)
        span(u0 + 0.001, v0 + 0.001, MAT - 0.05, u1 - 0.001, v1 - 0.001, top, c["mat"], bevel=0.004)
        if j1 > j0:
            strips = [(u0 + 0.001, v0 + 0.001, u0 + 0.029, v1 - 0.001), (u1 - 0.029, v0 + 0.001, u1 - 0.001, v1 - 0.001)]
        else:
            strips = [(u0 + 0.001, v0 + 0.001, u1 - 0.001, v0 + 0.029), (u0 + 0.001, v1 - 0.029, u1 - 0.001, v1 - 0.001)]
        for a, b, d, e in strips:
            span(a, b, top - 0.004, d, e, top + 0.0012, c["edge"], bevel=0.0008)
    span(HALL + 0.1, -HALF - 1, -0.2, VERANDA, HALF + 1, MAT - 0.052, c["gap"], bevel=0)


def entry(c):
    """The stone-floored hall where shoes come off, a step below the room."""
    wide = 0.95
    span(-0.02, -wide - 0.05, -0.05, HALL, wide + 0.05, 0.0, c["slab"], bevel=0)
    for side in (-1, 1):
        span(0.06, side * wide, 0, HALL + 0.1, side * (wide + 0.1), CEILING, c["clay"], bevel=0)
        span(-0.02, side * 0.461, 0, 0.07, side * 0.56, 2.2, c["post"], bevel=0.006)
        span(0.0, side * 0.5605, 0, 0.06, side * (wide + 0.02), CEILING, c["clay"], bevel=0)
        span(HALL + 0.005, side * 0.855, 0, HALL + 0.125, side * 0.965, CEILING, c["post"], bevel=0.008)
        span(0.061, side * (wide - 0.012), 0, HALL, side * wide, 0.09, c["dark"], bevel=0.003)
    span(-0.02, -0.4605, 2.1, 0.07, 0.4605, 2.2, c["post"], bevel=0.006), span(0.0, -0.5605, 2.2005, 0.06, 0.5605, CEILING, c["clay"], bevel=0)
    span(0, -wide, 2.66, HALL, wide, 2.7, c["ceiling"], bevel=0)
    for u in (0.35, 0.8, 1.2):
        span(u, -wide, 2.63, u + 0.03, wide, 2.66, c["post"], bevel=0.004)
    span(HALL - 0.02, -0.853, 0, HALL + 0.121, 0.853, MAT + 0.004, c["dark"], bevel=0.012, segments=4)
    span(HALL + 0.01, -0.855, 2.5, HALL + 0.12, 0.855, 2.62, c["post"], bevel=0.006), span(HALL + 0.03, -0.855, 2.62, HALL + 0.1, 0.855, CEILING, c["clay"], bevel=0)
    tube([(HALL + 0.0, -0.84, 2.47), (HALL + 0.0, 0.84, 2.47)], 0.011, material("greencane", (0.15, 0.20, 0.045), 0.38), smooth_path=False)
    for k in range(3):
        v0, v1 = 0.8 - k * 0.535, 0.8 - k * 0.535 - 0.53
        point = lambda s, t, a=v0, b=v1, k=k: Vector((HALL - 0.013 + 0.012 * math.sin(s * 9 + k) * t + 0.01 * t * t, a + (b - a) * s, 2.485 - 0.37 * t))
        cloth = sheet(point, 26, 14, (1, 1), material("norencloth", image="norencloth.jpg", rough=0.9), 0.0015, "noren")
        for loop in cloth.data.loops:
            i, j = loop.vertex_index % 27, loop.vertex_index // 27
            cloth.data.uv_layers[0].data[loop.index].uv = ((k + i / 26) / 3, 1 - j / 14)
    span(0.28, -0.949, 0.1, 1.24, -0.66, 0.82, c["dark"], bevel=0.006), span(0.26, -0.949, 0.82, 1.26, -0.64, 0.855, c["post"], bevel=0.006)
    span(0.3, -0.94, 0, 1.22, -0.68, 0.1, c["gap"], bevel=0)
    for k in range(2):
        for j in range(11):
            u = 0.32 + 0.47 * k + 0.0385 * j
            span(u, -0.66, 0.14, u + 0.02, -0.648, 0.78, c["post"], bevel=0.003)
    collider(0.25, -1.1, HALL, -0.63), collider(-0.1, 0.92, HALL + 0.13, 1.1), collider(-0.1, -1.1, HALL + 0.13, -0.92)
    collider(-0.05, 0.49, 0.08, 1.0), collider(-0.05, -1.0, 0.08, -0.49)
    picture((0.55, 0.937, 1.55), 0.62, 0.21, (0, -1, 0), material("roomname", image="roomname.jpg", rough=0.6)), box((0.66, 0.02, 0.25), (0.55, 0.948, 1.55), c["lacquer"], bevel=0.004)
    for v in (-0.3, -0.17):
        geta((0.78, v - 0.05, 0.0), 4 if v < -0.2 else -3, c)


def geta(at, turn, c):
    parts = [plate(rounded(0.235, 0.095, 0.04, centre=(0, 0)), 0.018, Matrix.Translation((0, 0, 0.05)), c["post"], bevel=0.004)]
    parts += [box((0.02, 0.088, 0.042), (x, 0, 0.021), c["post"], bevel=0.003) for x in (-0.055, 0.05)]
    strap = material("getastrap", (0.32, 0.02, 0.03), 0.7)
    for s in (-1, 1):
        parts.append(tube([(0.062, 0, 0.058), (0.055, s * 0.006, 0.085), (0.0, s * 0.036, 0.1), (-0.055, s * 0.043, 0.058)], 0.0065, strap))
    return moved(parts, Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z"))


def shell(c):
    """Walls, posts, rails and the boarded ceiling."""
    for side in (-1, 1):
        span(ROOM - 0.06, side * 0.965, MAT, ROOM, side * (HALF + 0.05), CEILING, c["clay"], bevel=0)
        span(ROOM, side * 1.0, MAT, ROOM + 0.014, side * HALF, MAT + 0.05, c["post"], bevel=0.003)
        span(ROOM - 0.02, side * 0.966, RAIL, ROOM + 0.035, side * HALF, RAIL + 0.1, c["post"], bevel=0.005)
        for u in (ROOM - 0.02, FRONT - 0.06):
            span(u, side * (HALF - 0.052), MAT - 0.05, u + 0.105, side * (HALF + 0.053), CEILING, c["post"], bevel=0.006)
    span(ROOM - 0.02, -0.854, RAIL, ROOM + 0.035, 0.854, RAIL + 0.1, c["post"], bevel=0.005)
    for v0, v1 in ((-HALF - 0.05, -HALF - 0.01), (HALF + 0.01, HALF + 0.05)):
        span(ROOM, v0, RAIL + 0.1, FRONT, v1, CEILING, c["clay"], bevel=0)
    for side in (-1, 1):
        span(ROOM + 0.085, side * (HALF - 0.035), RAIL, FRONT - 0.06, side * (HALF + 0.05), RAIL + 0.1, c["post"], bevel=0.005)
    span(ROOM - 0.06, -HALF - 0.05, CEILING, FRONT + 0.1, HALF + 0.05, CEILING + 0.03, c["ceiling"], bevel=0)
    for k in range(10):
        u = ROOM + 0.22 + k * 0.455
        span(u, -HALF, CEILING - 0.03, u + 0.03, HALF, CEILING, c["post"], bevel=0.004)
    for u0, v0, u1, v1 in ((ROOM, -HALF, ROOM + 0.04, HALF), (FRONT - 0.04, -HALF, FRONT, HALF), (ROOM, -HALF, FRONT, -HALF + 0.04), (ROOM, HALF - 0.04, FRONT, HALF)):
        span(u0, v0, CEILING - 0.055, u1, v1, CEILING - 0.0005, c["post"], bevel=0.004)
    collider(HALL, 0.86, ROOM + 0.02, HALF), collider(HALL, -HALF, ROOM + 0.02, -0.86)
    collider(ROOM, -HALF - 0.3, FRONT + 0.1, -HALF + 0.02), collider(ROOM, HALF - 0.02, FRONT + 0.1, HALF + 0.3)


def golden_doors(c):
    """The right-hand wall: four sliding doors under one painting."""
    painting = material("goldendoors", image="goldendoors.jpg", rough=0.42)
    u0, u1, z0, z1 = ROOM + 0.09, FRONT - 0.065, MAT + 0.02, RAIL - 0.005
    width = (u1 - u0) / 4
    for k in range(4):
        a, back = u0 + k * width, 0.022 * (k in (1, 2))
        v = -HALF - 0.004 - back + 0.022
        panel = picture((a + width / 2, v, (z0 + z1) / 2), width - 0.044, z1 - z0 - 0.06, (0, 1, 0), painting, name="door")
        for loop, (s, t) in zip(panel.data.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop.uv = ((3 - k + 0.02 + s * 0.96) / 4, 0.02 + t * 0.96)
        for x0, x1 in ((a, a + 0.023), (a + width - 0.023, a + width)):
            span(x0, v - 0.014, z0, x1, v + 0.007, z1, c["lacquer"], bevel=0.003)
        for z in (z0, z1 - 0.03):
            span(a + 0.0232, v - 0.014, z, a + width - 0.0232, v + 0.007, z + 0.03, c["lacquer"], bevel=0.003)
        x = a + (0.09 if k % 2 else width - 0.09)
        lathe([(0, 0.001), (0.02, 0.001), (0.026, 0.006), (0.03, 0.006), (0.031, 0.0)], (x, v, 1.0), c["gold"], rot=(-90, 0, 0), segments=28, smooth=60)
    span(ROOM + 0.05, -HALF - 0.06, MAT - 0.01, FRONT, -HALF + 0.035, MAT + 0.008, c["post"], bevel=0.003)
    span(ROOM, -HALF - 0.1, MAT, FRONT, -HALF - 0.055, RAIL, c["gap"], bevel=0)


def lattice(at_u, v0, v1, z0, z1, c, columns=4, rows=9, board=0.34, facing=1):
    """One paper screen, as the pieces it is made of."""
    frame, deep = 0.034, 0.03
    parts = [span(at_u - deep / 2, v0, z0, at_u + deep / 2, v0 + frame, z1, c["post"], bevel=0.003), span(at_u - deep / 2, v1 - frame, z0, at_u + deep / 2, v1, z1, c["post"], bevel=0.003)]
    for z, tall in ((z0, 0.055), (z1 - 0.05, 0.05), (z0 + board, 0.03)):
        parts.append(span(at_u - deep / 2, v0 + frame, z, at_u + deep / 2, v1 - frame, z + tall, c["post"], bevel=0.003))
    parts.append(span(at_u - 0.005, v0 + frame, z0 + 0.055, at_u + 0.005, v1 - frame, z0 + board, c["ceiling"], bevel=0))
    low, high = z0 + board + 0.03, z1 - 0.05
    for k in range(1, columns):
        v = v0 + frame + (v1 - v0 - 2 * frame) * k / columns
        parts.append(span(at_u - 0.009, v - 0.0045, low, at_u + 0.006, v + 0.0045, high, c["bar"], bevel=0.001))
    for k in range(1, rows):
        z = low + (high - low) * k / rows
        parts.append(span(at_u - 0.0085, v0 + frame, z - 0.0045, at_u + 0.0055, v1 - frame, z + 0.0045, c["bar"], bevel=0.001))
    sheet_ = quad([(at_u + 0.0075, v1 - frame, low), (at_u + 0.0075, v0 + frame, low), (at_u + 0.0075, v0 + frame, high), (at_u + 0.0075, v1 - frame, high)], c["paper"], "paper")
    return [*parts, sheet_]


def screens(c):
    """The garden side: four paper screens, the inner two slid back over the outer. Returns those two."""
    from corridor_door import join_leaf

    z0, z1, wide = MAT + 0.012, RAIL - 0.004, 1.38
    sliding = []
    for side, name in ((-1, "door_garden_right"), (1, "door_garden_left")):
        for u, inset in ((FRONT + 0.05, 0.055), (FRONT + 0.008, 0.13)):
            outer = side * (HALF - inset)
            inner = outer - side * wide
            parts = lattice(u, min(outer, inner), max(outer, inner), z0, z1, c)
            if inset == 0.13:
                leaf = join_leaf(parts, name, (u, inner, 0))
                leaf.visible_diffuse = leaf.visible_shadow = leaf.visible_glossy = leaf.visible_transmission = False
                sliding.append(leaf)
            else:
                parts[-1]["probe"] = True
        collider(FRONT - 0.03, side * HALF, FRONT + 0.09, side * (HALF - wide - 0.1))
    span(FRONT - 0.03, -HALF, RAIL, FRONT + 0.09, HALF, RAIL + 0.11, c["post"], bevel=0.006)
    span(FRONT, -HALF, RAIL + 0.11, FRONT + 0.05, HALF, 3.47, c["clay"], bevel=0)
    span(FRONT - 0.03, -HALF, MAT - 0.06, FRONT + 0.1, HALF, MAT + 0.006, c["post"], bevel=0.004)
    for u in (FRONT + 0.008, FRONT + 0.05):
        span(u - 0.018, -HALF, MAT + 0.0062, u + 0.018, HALF, MAT + 0.0075, c["dark"], bevel=0)
    return sliding


def alcove(c):
    """The tokonoma, its scroll, flowers and sword, beside staggered shelves."""
    split, end, back, shelf_back = 3.62, FRONT - 0.045, HALF + 0.72, HALF + 0.44
    dim = material("alcoveclay", (0.21, 0.20, 0.135), 0.95)
    log = [Vector((split, HALF + 0.02, z)) + Vector((0.008 * math.sin(z * 3), 0.008 * math.cos(z * 2.3), 0)) for z in np.linspace(MAT - 0.02, CEILING, 16)]
    sweep([(log, [0.064 + 0.003 * math.sin(k * 1.7) for k in range(16)])], material("alcovepost", scan="sakura_bark", rough=0.35), lambda r: 26, "alcovepost", 0.7)
    span(split, HALF + 0.03, MAT, end, back, MAT + 0.1, c["post"], bevel=0.004), span(split, HALF - 0.02, MAT - 0.02, end, HALF + 0.03, MAT + 0.104, c["lacquer"], bevel=0.008)
    span(split, back, MAT, end, back + 0.05, CEILING, dim, bevel=0), span(end - 0.001, HALF, MAT, end + 0.05, back, CEILING, c["clay"], bevel=0)
    span(split - 0.03, HALF + 0.05, MAT, split + 0.03, back, CEILING, c["clay"], bevel=0)
    span(split, HALF, CEILING - 0.03, end, back, CEILING + 0.02, c["ceiling"], bevel=0), span(split + 0.06, HALF - 0.03, 2.5, end, HALF + 0.04, 2.6, c["post"], bevel=0.005), span(split + 0.06, HALF - 0.005, 2.6, end, HALF + 0.02, CEILING, c["clay"], bevel=0)
    u, v = 4.86, back - 0.012
    top, low = 2.62, 0.82
    mount = lambda s, t: Vector((u + 0.36 * (1 - 2 * s), v - 0.004 - 0.012 * math.sin(t * math.pi) * 0.5, top - (top - low) * t))
    sheet(mount, 6, 30, (0.72 / 0.3, 6.0), material("brocade", image="brocade.jpg", rough=0.8), 0.002, "scroll")
    picture((u, v - 0.0145, 1.79), 0.585, 1.3, (0, -1, 0), material("scrollpainting", image="scrollpainting.jpg", rough=0.9))
    for z, r in ((top, 0.009), (low, 0.017)):
        cylinder(r, 0.8 if z == low else 0.74, (u, v - 0.012, z), c["lacquer"] if z == low else c["dark"], rot=(0, 90, 0), segments=18)
    for s in (-1, 1):
        cylinder(0.021, 0.03, (u + s * 0.41, v - 0.012, low), c["gold"], rot=(0, 90, 0), segments=18), box((0.026, 0.002, 0.16), (u + s * 0.14, v - 0.0135, top - 0.09), c["gold"], bevel=0)
        tube([(u + s * 0.2, v - 0.01, top), (u, v - 0.004, top + 0.16)], 0.0025, c["dark"], resolution=1, smooth_path=False)
    stand = Matrix.Translation((4.22, HALF + 0.36, MAT + 0.1))
    parts = [box((0.62, 0.15, 0.022), (0, 0, 0.011), c["lacquer"], bevel=0.006)]
    for s in (-1, 1):
        parts.append(plate([(-0.055, 0), (0.055, 0), (0.035, 0.1), (0.04, 0.2), (0.012, 0.185), (-0.008, 0.2), (-0.03, 0.1)], 0.022, Matrix.Translation((s * 0.23, 0, 0.022)) @ CLIMB, c["lacquer"], bevel=0.004))
    moved(parts, stand)
    blade = scanned("antique_katana_01", (0, 0, 0))
    bpy.context.view_layer.update()
    for part in blade:
        part.matrix_world = stand @ Matrix.Translation((-0.2, 0, 0.245)) @ Matrix.Rotation(math.radians(90), 4, "Y") @ part.matrix_world
    vase = Vector((5.52, HALF + 0.33, MAT + 0.1))
    lathe([(0, 0), (0.055, 0), (0.085, 0.04), (0.1, 0.12), (0.085, 0.2), (0.045, 0.26), (0.036, 0.31), (0.052, 0.34), (0.044, 0.342), (0.03, 0.31), (0, 0.3)], vase, c["clayware"], segments=48, smooth=60)
    left = ROOM + 0.09
    span(left - 0.09, shelf_back, MAT, split, shelf_back + 0.05, CEILING, c["clay"], bevel=0), span(left - 0.14, HALF, MAT, left - 0.02, shelf_back, CEILING, c["clay"], bevel=0)
    span(left, HALF, CEILING - 0.03, split, shelf_back, CEILING + 0.02, c["ceiling"], bevel=0)
    for z0, z1 in ((MAT, 0.62), (2.16, RAIL - 0.01)):
        span(left, HALF + 0.03, z0, split - 0.06, shelf_back, z1, c["dark"], bevel=0.004)
        span(left - 0.02, HALF + 0.0, z1, split - 0.05, shelf_back, z1 + 0.03, c["post"], bevel=0.005) if z0 < 1 else span(left - 0.02, HALF, z0 - 0.03, split - 0.05, shelf_back, z0, c["post"], bevel=0.005)
        wide = (split - 0.06 - left) / 4
        for k in range(4):
            a = left + wide * k
            box((wide - 0.012, 0.016, z1 - z0 - 0.05), (a + wide / 2, HALF + 0.022, (z0 + z1) / 2), c["lacquer"], bevel=0.003)
            box((wide - 0.05, 0.005, z1 - z0 - 0.09), (a + wide / 2, HALF + 0.0125, (z0 + z1) / 2), material("goldleaf", (0.72, 0.50, 0.19), 0.42, 0.75), bevel=0.001)
            cylinder(0.014, 0.006, (a + (wide - 0.05 if k % 2 == 0 else 0.05), HALF + 0.009, (z0 + z1) / 2), c["iron"], rot=(90, 0, 0), segments=18)
    middle = (left + split) / 2
    span(left - 0.02, HALF + 0.06, 1.17, middle + 0.28, shelf_back, 1.2, c["post"], bevel=0.005), span(middle - 0.12, HALF + 0.06, 1.55, split - 0.03, shelf_back, 1.58, c["post"], bevel=0.005)
    span(middle + 0.24, HALF + 0.09, 1.2, middle + 0.265, shelf_back - 0.02, 1.55, c["post"], bevel=0.003)
    trinkets(left, middle, split, c)
    return arrangement(vase + Vector((0, 0, 0.32)))


def arrangement(mouth):
    """Bare cherry twigs in the vase. Returns where blossom sits on them: place, direction, size, kind."""
    boughs = [([(0.0, 0.0, -0.22), (-0.03, -0.01, 0.12), (-0.12, -0.05, 0.34), (-0.20, -0.09, 0.62), (-0.36, -0.13, 0.80)], 0.0065), ([(0.005, 0.0, -0.2), (0.02, -0.03, 0.1), (0.07, -0.1, 0.24), (0.10, -0.2, 0.32)], 0.005), ([(-0.09, -0.035, 0.27), (-0.2, -0.09, 0.36), (-0.34, -0.12, 0.40)], 0.004), ([(-0.17, -0.08, 0.53), (-0.13, -0.05, 0.72), (-0.15, -0.04, 0.9)], 0.0035)]
    lines, flowers = [], []
    for points, thick in boughs:
        points = [mouth + Vector(p) for p in points]
        lines.append((points, [thick * (1 - 0.6 * k / (len(points) - 1)) for k in range(len(points))]))
        for k in range(len(points) - 1):
            for t in (0.15, 0.5, 0.85):
                at = points[k].lerp(points[k + 1], t)
                if at.z > mouth.z + 0.16:
                    flowers.append([*at, *(points[k + 1] - points[k]).normalized(), rng.uniform(0.16, 0.24), rng.randrange(3)])
    sweep(lines, material("sakurabark", scan="sakura_bark"), lambda r: 7, "twigs", 0.3)
    return flowers


def trinkets(left, middle, split, c):
    face = material("darumaface", image="darumaface.jpg", rough=0.45)
    for at, r, turn in (((left + 0.3, HALF + 0.24, 1.2), 0.125, 8), ((left + 0.62, HALF + 0.27, 1.2), 0.07, -14)):
        rows, around = 22, 44
        vertices, uvs = [], []
        for j in range(rows + 1):
            t = j / rows
            z = -math.cos(math.pi * t)
            wide = math.sin(math.pi * t) ** 0.85
            for k in range(around + 1):
                a = k / around * math.tau
                flat = 1 - 0.09 * max(math.cos(a), 0) ** 3 * wide
                vertices.append((-math.sin(a) * wide * r * flat, -(-math.cos(a)) * -1 * wide * r * flat, (z + 1) * r * 1.02 - 0.06 * r))
                uvs.append(((0.5 + k / around) % 1.0 if k < around else 0.5, t))
        faces = [(j * (around + 1) + k, j * (around + 1) + k + 1, (j + 1) * (around + 1) + k + 1, (j + 1) * (around + 1) + k)[::-1] for j in range(rows) for k in range(around)]
        doll = mesh_object("daruma", vertices, faces, uvs, face, 80)
        layer = doll.data.uv_layers[0].data
        for polygon in doll.data.polygons:
            us = [layer[i].uv.x for i in polygon.loop_indices]
            if max(us) - min(us) > 0.5:
                for i in polygon.loop_indices:
                    if layer[i].uv.x < 0.5:
                        layer[i].uv.x += 1
        doll.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    pale, robe, hair = material("dollskin", (0.80, 0.64, 0.44), 0.45), [material(f"dollrobe{k}", colour, 0.45) for k, colour in enumerate(((0.45, 0.03, 0.04), (0.05, 0.10, 0.25)))], material("blacklacquer")
    for k, (u, tall) in enumerate(((split - 0.42, 0.24), (split - 0.29, 0.2))):
        at = (u, HALF + 0.25, 1.58)
        lathe([(0, 0), (0.034, 0), (0.037, 0.01), (0.03, tall * 0.62), (0.018, tall * 0.66), (0, tall * 0.66)], at, robe[k], segments=28, smooth=50)
        sphere(0.043, (u, HALF + 0.25, 1.58 + tall * 0.66 + 0.032), pale, segments=28)
        sphere(0.0445, (u, HALF + 0.256, 1.58 + tall * 0.66 + 0.036), hair, segments=28, end=78)
        for s in (-1, 1):
            sphere(0.0035, (u + s * 0.014, HALF + 0.25 - 0.0405, 1.58 + tall * 0.66 + 0.03), hair, segments=10)
        torus(0.0345 - 0.006 * 0.5, 0.004, (u, HALF + 0.25, 1.58 + tall * 0.33), c["gold"], segments=24, sides=6)
    lathe([(0, 0), (0.05, 0), (0.054, 0.006), (0.054, 0.115), (0.05, 0.12), (0, 0.12)], (middle + 0.12, HALF + 0.25, 1.58), c["crimson"], segments=36)
    lathe([(0.0545, 0.075), (0.0555, 0.078), (0.0555, 0.081), (0.0545, 0.084)], (middle + 0.12, HALF + 0.25, 1.58), c["gold"], segments=36)
    for k, (tint, at, size, turn) in enumerate((((0.75, 0.12, 0.14), (left + 0.95, HALF + 0.22, 1.2), 0.1, 30), ((0.85, 0.8, 0.72), (left + 0.22, HALF + 0.22, 0.65), 0.14, 160), ((0.15, 0.3, 0.42), (left + 0.42, HALF + 0.2, 0.65), 0.1, 205))):
        origami(at, size, turn, material(f"foldedpaper{k}", tint, 0.75))


def origami(at, size, turn, mat):
    points = [(0, 0, 0), (0.55, 0, 0.75), (0.8, 0, 0.6), (-0.7, 0, 0.75), (0.12, 0, 0.32), (-0.12, 0, 0.32), (0.05, 0.95, 0.55), (0.05, -0.95, 0.55), (0, 0.16, 0.08), (0, -0.16, 0.08), (-0.1, 0, 0.45)]
    faces = [(0, 8, 1), (0, 1, 9), (8, 4, 1), (9, 1, 4), (1, 2, 4), (0, 3, 8), (0, 9, 3), (8, 3, 5), (9, 5, 3), (8, 6, 10), (4, 6, 8), (9, 10, 7), (4, 9, 7), (4, 10, 6), (4, 7, 10)]
    mesh = bpy.data.meshes.new("crane")
    mesh.from_pydata(points, [], faces)
    bird = _link("crane", mesh, place(at, (0, 0, turn), size), mat, None)
    bird.modifiers.new("thick", "SOLIDIFY").thickness = 0.012


def bed(c):
    """A futon made up on the mats, turned back ready to get into."""
    u0, u1, v0, v1 = 2.05, 4.12, -2.38, -0.98
    top = MAT + 0.115
    cushion((u1 - u0, v1 - v0, 0.1), ((u0 + u1) / 2, (v0 + v1) / 2, MAT + 0.052), c["linen"], puff=0.22, wrinkle=0.006, resolution=30, seed=3)
    for k, v in enumerate((-2.02, -1.34)):
        cushion((0.36, 0.56, 0.12), (u0 + 0.27, v, top + 0.045), c["linen"], rot=(0, -4, 2 - 5 * k), puff=0.6, wrinkle=0.012, seed=20 + k)
    a0, a1, b0, b1 = u0 + 0.62, u1 + 0.14, v0 - 0.14, v1 + 0.14

    def cover(s, t):
        u, v = a0 + (a1 - a0) * s, b0 + (b1 - b0) * t
        over = max(u - u1, v0 - v, v - v1, 0) / 0.14
        rim = min((u - a0) / 0.08, (a1 - u) / 0.06, (v - b0) / 0.06, (b1 - v) / 0.06, 1)
        loft = 0.075 * max(rim, 0) ** 0.5 + 0.014 * noise.noise(Vector((u * 2.3, v * 2.6, 1))) + 0.006 * noise.noise(Vector((u * 7, v * 6, 4)))
        ground_ = top - 0.012 - (top - MAT - 0.012) * smooth(0.0, 0.85, over).item()
        return Vector((u, v, ground_ + 0.012 + loft))

    sheet(cover, 74, 66, (a1 - a0, b1 - b0), c["sea"], 0.012, "futon")

    def turned(s, t):
        v = b0 + 0.02 + (b1 - b0 - 0.04) * t
        angle = math.pi * min(s / 0.3, 1)
        flat = max(s - 0.3, 0) * 0.5
        under = cover((flat + 0.02) / (a1 - a0), t).z
        lift = 0.012 + 0.028 * (1 - math.cos(angle)) * 0.5
        return Vector((a0 - 0.03 * math.sin(angle) + flat + 0.01, v, max(under + 0.034, top - 0.02 + lift) if s > 0.3 else (cover(0.02, t).z - 0.05) + 0.072 * (1 - math.cos(angle)) / 2))

    sheet(turned, 26, 60, (0.5, b1 - b0), c["linen"], 0.006, "turndown")
    collider(u0 - 0.02, v0 - 0.1, a1, v1 + 0.1)
    lamp = Vector((1.8, -2.42, MAT))
    andon(lamp, c)
    light("POINT", lamp + Vector((0, 0, 0.36)), 9, WARM, 0.09)
    collider(1.6, -2.6, 2.0, -2.2)


def andon(at, c, wide=0.23, tall=0.56):
    at = Vector(at)
    for x in (-1, 1):
        for y in (-1, 1):
            box((0.014, 0.014, tall), at + Vector((x * wide / 2, y * wide / 2, tall / 2)), c["lacquer"], bevel=0.002)
    for z in (0.09, 0.3, tall - 0.012):
        for x, y, sx, sy in ((1, 0, 0.012, wide), (-1, 0, 0.012, wide), (0, 1, wide, 0.012), (0, -1, wide, 0.012)):
            box((sx, sy, 0.012), at + Vector((x * wide / 2, y * wide / 2, z)), c["lacquer"], bevel=0.002)
    box((wide - 0.02, wide - 0.02, tall - 0.12), at + Vector((0, 0, tall / 2 + 0.04)), c["wash"], bevel=0)
    tube([at + Vector((0, -wide / 2, tall)), at + Vector((0, -wide * 0.4, tall + 0.09)), at + Vector((0, wide * 0.4, tall + 0.09)), at + Vector((0, wide / 2, tall))], 0.006, c["lacquer"], resolution=2)


def table(c):
    """A low lacquer table set for tea."""
    u, v, top = 4.38, 1.28, MAT + 0.345
    plate(rounded(0.82, 1.26, 0.05), 0.036, Matrix.Translation((u, v, top - 0.018)), c["crimson"], bevel=0.008)
    plate(rounded(0.70, 1.14, 0.03), 0.03, Matrix.Translation((u, v, top - 0.051)), c["lacquer"], bevel=0.004)
    for x in (-0.32, 0.32):
        for y in (-0.54, 0.54):
            tube([(u + x, v + y, top - 0.04), (u + x * 1.04, v + y * 1.03, top - 0.18), (u + x * 1.0, v + y * 1.0, MAT + 0.004)], 0.026, c["lacquer"], resolution=4)
    collider(u - 0.42, v - 0.64, u + 0.42, v + 0.64)
    for x, turn, seed in ((-0.74, 3, 40), (0.76, -4, 41)):
        cushion((0.56, 0.6, 0.085), (u + x, v, MAT + 0.045), c["star"], rot=(0, 0, turn), puff=0.45, wrinkle=0.008, seed=seed)
        studs([(u + x, v, MAT + 0.083)], (0, 0, 1), 0.011, c["gold"])
    tray = Vector((u + 0.02, v + 0.12, top))
    plate(rounded(0.34, 0.46, 0.05), 0.012, Matrix.Translation(tray + Vector((0, 0, 0.007))), c["lacquer"], bevel=0.004)
    pot = tray + Vector((0.0, 0.1, 0.013))
    lathe([(0, 0), (0.045, 0), (0.068, 0.022), (0.075, 0.05), (0.06, 0.08), (0.032, 0.09), (0, 0.092)], pot, c["clayware"], segments=48, smooth=60)
    lathe([(0, 0.088), (0.036, 0.09), (0.034, 0.099), (0.012, 0.106), (0.008, 0.112), (0.014, 0.122), (0.01, 0.13), (0, 0.131)], pot, c["clayware"], segments=36, smooth=60)
    tube([pot + Vector((-0.06, 0.02, 0.045)), pot + Vector((-0.1, 0.032, 0.062)), pot + Vector((-0.118, 0.038, 0.09))], 0.012, c["clayware"])
    tube([pot + Vector((0.012, -0.07, 0.055)), pot + Vector((0.02, -0.11, 0.068)), pot + Vector((0.026, -0.148, 0.084))], 0.0115, c["clayware"])
    cup = [(0, 0), (0.021, 0), (0.024, 0.004), (0.034, 0.016), (0.0385, 0.055), (0.036, 0.055), (0.032, 0.02), (0, 0.012)]
    for spot in ((tray + Vector((0.05, -0.1, 0.013))), Vector((u - 0.25, v - 0.14, top)), Vector((u + 0.27, v - 0.2, top))):
        lathe(cup, spot, c["celadon"], segments=36, smooth=60)
        cylinder(0.0353, 0.001, spot + Vector((0, 0, 0.042)), c["tea"], segments=30, bevel=0)
    dish = Vector((u - 0.05, v - 0.34, top))
    lathe([(0, 0), (0.045, 0), (0.095, 0.016), (0.1, 0.022), (0.093, 0.021), (0.043, 0.008), (0, 0.007)], dish, c["clayware"], segments=48, smooth=60)
    rice, leaf = material("sakuramochi", (0.82, 0.42, 0.46), 0.65), material("pickledleaf", (0.10, 0.13, 0.03), 0.45)
    for k, (x, y) in enumerate(((-0.03, 0.022), (0.035, 0.012), (0.0, -0.036))):
        sphere(0.025, dish + Vector((x, y, 0.026)), rice, scale=(1.15, 0.95, 0.82), rot=(0, 0, 50 * k), segments=30)
        sheet(lambda s, t, x=x, y=y, k=k: dish + Vector((x, y, 0.0265)) + Matrix.Rotation(k * 1.1, 3, "Z") @ Vector((0.0305 * math.cos(-0.3 + (s * 1.0) * (math.pi + 0.6)), (t - 0.5) * 0.034 * math.sin(math.pi * (0.12 + 0.8 * s)), 0.0235 * math.sin(-0.3 + s * (math.pi + 0.6)))), 18, 6, (1, 1), leaf, 0.0008, "leaf")


def kimono(c):
    """An uchikake spread on its rack against the back wall."""
    u, v, low, high = ROOM + 0.17, -1.76, MAT, MAT + 1.72
    for s in (-1, 1):
        span(u - 0.013, v + s * 0.78 - 0.013, low, u + 0.013, v + s * 0.78 + 0.013, high + 0.05, c["lacquer"], bevel=0.003), span(u - 0.13, v + s * 0.78 - 0.02, low, u + 0.13, v + s * 0.78 + 0.02, low + 0.035, c["lacquer"], bevel=0.006)
        cylinder(0.016, 0.03, (u, v + s * 0.95, high - 0.01), c["gold"], rot=(90, 0, 0), segments=16)
    cylinder(0.013, 1.88, (u, v, high - 0.01), c["lacquer"], rot=(90, 0, 0), segments=18), cylinder(0.01, 1.54, (u, v, low + 0.12), c["lacquer"], rot=(90, 0, 0), segments=16)
    wide, tall, columns, rows = 1.46, 1.58, 120, 90
    silk = material("kimonosilk", image="kimonosilk.jpg", rough=0.42)
    vertices, uvs, faces, index = [], [], [], {}
    for j in range(rows + 1):
        for i in range(columns + 1):
            y, z = (i / columns - 0.5) * wide, j / rows * tall
            fold = 0.013 * math.sin(y * 21 + 0.8 * math.sin(z * 3)) * min(z * 1.6, 1) + 0.008 * math.sin(y * 47 + z * 2) * min(z, 1)
            flare = 0.055 * (z / tall) ** 2
            roll = 0.016 * math.cos(min(z / 0.03, 1) * math.pi / 2)
            vertices.append((u + 0.02 + fold + flare - roll, v - y, high + 0.006 - z)), uvs.append((i / columns, 1 - j / rows))
    for j in range(rows):
        for i in range(columns):
            y, z = abs((i + 0.5) / columns - 0.5) * wide, (j + 0.5) / rows * tall
            if y > 0.44 and z > 0.98 or (y < 0.085 and z < 0.10):
                continue
            if 0.425 < y < 0.45 and 0.42 < z:
                continue
            a = j * (columns + 1) + i
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    robe = mesh_object("kimono", vertices, faces, uvs, silk, 180)
    robe.modifiers.new("thick", "SOLIDIFY").thickness = 0.006
    collider(ROOM, v - 1.0, ROOM + 0.33, v + 0.9)


def ceiling_lamp(c):
    u, v, z = 3.75, 0.0, CEILING - 0.2
    wide, tall = 0.62, 0.17
    box((wide - 0.03, wide - 0.03, tall), (u, v, z), c["wash"], bevel=0)
    for z_ in (z - tall / 2, z + tall / 2):
        for x, y, sx, sy in ((1, 0, 0.022, wide + 0.09), (-1, 0, 0.022, wide + 0.09), (0, 1, wide + 0.09, 0.022), (0, -1, wide + 0.09, 0.022)):
            box((sx, sy, 0.022), (u + x * wide / 2, v + y * wide / 2, z_), c["post"], bevel=0.003)
    for k in (-1, 0, 1):
        box((0.01, wide, 0.012), (u + k * wide / 4, v, z - tall / 2 - 0.004), c["post"], bevel=0.002), box((wide, 0.01, 0.0115), (u, v + k * wide / 4, z - tall / 2 - 0.004), c["post"], bevel=0.002)
    box((0.12, 0.12, 0.1), (u, v, CEILING - 0.07), c["post"], bevel=0.004)
    light("AREA", (u, v, z - tall / 2 - 0.04), 30, WARM, wide)


def veranda(c, m):
    """The boarded edge between room and garden, under deep eaves."""
    half = 3.35
    v = -half
    while v < half - 0.01:
        wide = 0.1395
        span(FRONT + 0.1005, v, MAT - 0.035, VERANDA, v + wide - 0.002, MAT + rng.uniform(-0.001, 0.0005), c["deck"], bevel=0.003)
        v += wide + 0.0001
    span(VERANDA - 0.03, -half, MAT - 0.17, VERANDA + 0.02, half, MAT - 0.0355, c["post"], bevel=0.006)
    span(FRONT, -half, SOIL - 0.1, VERANDA - 0.25, half, MAT - 0.18, c["gap"], bevel=0)
    for v in (-half + 0.08, -HALF / 2 - 0.05, HALF / 2 + 0.05, half - 0.08):
        box((0.1, 0.1, 0.32), (VERANDA - 0.08, v, SOIL + 0.16), c["post"], bevel=0.005), box((0.26, 0.26, 0.12), (VERANDA - 0.08, v, SOIL + 0.02), m["granite"], bevel=0.02)
    under = lambda u: 3.42 - 0.19 * (u - FRONT)
    for side in (-1, 1):
        cylinder(0.062, 3.0 - MAT, (VERANDA - 0.09, side * (half - 0.09), (3.0 + MAT) / 2), c["post"], segments=24)
        end = [(FRONT, MAT), (VERANDA - 0.05, MAT), (VERANDA - 0.05, under(VERANDA - 0.05)), (FRONT, under(FRONT))]
        plate(end, 0.05, Matrix.Translation((0, side * (half + 0.025), 0)) @ Matrix.Rotation(math.pi / 2, 4, "X"), m["plaster"], bevel=0)
        span(FRONT, side * (HALF - 0.01), MAT - 0.1, FRONT + 0.05, side * (half + 0.03), 3.47, m["plaster"], bevel=0)
        span(FRONT + 0.05, side * (HALF - 0.01), MAT - 0.06, FRONT + 0.1, side * half, MAT + 0.12, c["dark"], bevel=0.003)
        span(FRONT + 0.0501, side * (HALF - 0.01), RAIL, FRONT + 0.09, side * half, RAIL + 0.11, c["post"], bevel=0.006)
        span(FRONT + 0.1, side * (half - 0.014), MAT, VERANDA - 0.05, side * (half + 0.064), MAT + 0.5, c["dark"], bevel=0.003)
        collider(FRONT + 0.1, side * half - 0.03, VERANDA + 0.05, side * half + 0.08)
        collider(VERANDA - 0.2, side * (half - 0.2), VERANDA, side * half)
        collider(VERANDA - 0.04, side * 0.96, VERANDA, side * half)
    span(VERANDA - 0.15, -9.7, under(VERANDA) - 0.16, VERANDA - 0.02, 9.7, under(VERANDA) - 0.03, c["post"], bevel=0.012)
    for k in range(65):
        v = -9.6 + k * 0.3
        box((2.5, 0.05, 0.06), (FRONT + 1.17, v, under(FRONT + 1.17) - 0.0), c["post"], rot=(0, math.degrees(math.atan(0.19)), 0), bevel=0.004)
    quad([(FRONT, 9.7, under(FRONT) + 0.034), (8.42, 9.7, under(8.42) + 0.034), (8.42, -9.7, under(8.42) + 0.034), (FRONT, -9.7, under(FRONT) + 0.034)], c["ceiling"], "soffit")
    span(8.4, -9.7, under(8.4) - 0.02, 8.43, 9.7, under(8.4) + 0.12, c["dark"], bevel=0.004)
    pantiles(m)
    for v, seed in ((1.75, 50), (2.4, 51)):
        cushion((0.5, 0.52, 0.075), (6.78, v, MAT + 0.04), c["star"], rot=(0, 0, 4 * (seed - 50) - 2), puff=0.45, wrinkle=0.008, seed=seed)
        studs([(6.78, v, MAT + 0.072)], (0, 0, 1), 0.01, c["gold"])
    collider(6.5, 1.5, 7.05, 2.68)
    skin = material("lanternpaper", image="lanternpaper.jpg", rough=0.8, glow=(1, 1, 1), power=0.9)
    for v in (-2.95, 2.95):
        at, rows, around = Vector((VERANDA - 0.45, v, 2.62)), 34, 40
        vertices, uvs = [], []
        for j in range(rows + 1):
            t = j / rows
            r = 0.15 * (0.62 + 0.38 * math.sin(math.pi * t) ** 0.6) + 0.004 * abs(math.sin(math.pi * 17 * t))
            for k in range(around + 1):
                a = k / around * math.tau
                vertices.append(at + Vector((r * math.cos(a), r * math.sin(a), 0.42 * (t - 0.5)))), uvs.append((k / around + 0.25, t))
        mesh_object("lantern", vertices, [(j * (around + 1) + k, j * (around + 1) + k + 1, (j + 1) * (around + 1) + k + 1, (j + 1) * (around + 1) + k) for j in range(rows) for k in range(around)], uvs, skin, 60)
        for z in (-0.215, 0.215):
            cylinder(0.097, 0.03, at + Vector((0, 0, z)), c["lacquer"], segments=36)
        tube([at + Vector((0, 0, 0.23)), Vector((at.x, at.y, under(at.x) - 0.02))], 0.004, c["lacquer"], resolution=1, smooth_path=False)


def pantiles(m):
    """Grey clay tiles laid in waves, with a round-ended row along the eaves."""
    clay = material("kawara", (0.085, 0.092, 0.10), 0.42)
    slope, u_low, u_high = 0.42, 8.5, 2.0
    z_low = 3.42 - 0.19 * (8.42 - FRONT) + 0.13
    pitch, course = 0.275, 0.25
    across, up = round(19.6 / pitch), round((u_low - u_high) / course)
    vertices, faces = [], []
    beats = np.linspace(0, 1, 9)
    for j in range(up):
        for t in (0.0, 0.94):
            for i in range(across):
                for s in beats[:-1] if i < across - 1 else beats:
                    wave = 0.036 * math.sin(math.tau * s) * (1.25 if s < 0.5 else 0.8)
                    u = u_low - (j + t) * course
                    vertices.append((u, -9.8 + (i + s) * pitch, z_low + (u_low - u) * slope + wave + 0.03 * (1 - t)))
    wide = across * 8 + 1
    for row in range(2 * up - 1):
        faces += [(row * wide + i, row * wide + i + 1, (row + 1) * wide + i + 1, (row + 1) * wide + i) for i in range(wide - 1)]
    mesh = bpy.data.meshes.new("pantiles")
    mesh.from_pydata(vertices, [], faces)
    roof = _link("pantiles", mesh, Matrix(), clay, 40)
    if roof.data.polygons[0].normal.z < 0:
        roof.data.flip_normals()
    for i in range(across):
        lathe([(0, 0.012), (0.03, 0.012), (0.036, 0.004), (0.052, 0.004), (0.058, 0.012), (0.066, 0.012), (0.066, -0.05), (0, -0.05)], (u_low + 0.02, -9.8 + (i + 0.25) * pitch, z_low + 0.03), clay, rot=(0, 90, 0), segments=18, smooth=30)
    top = z_low + (u_low - u_high) * slope
    for k, (r, lift) in enumerate(((0.2, 0.02), (0.16, 0.12), (0.12, 0.2))):
        span(u_high - r, -9.85, top + lift - 0.05, u_high + r, 9.85, top + lift + 0.06, clay, bevel=0.03)


def front(c, m):
    """The rest of the inn: charred cedar below, white plaster above, a round window each side."""
    char = material("charredcedar", scan="japanese_wooden_wall", tile=1.6, bump=1.2)
    for side in (-1, 1):
        v0, v1 = side * 3.4, side * 9.7
        span(FRONT, v0, SOIL - 0.2, FRONT + 0.24, v1, SOIL + 0.13, m["granite"], bevel=0.02)
        span(FRONT + 0.05, v0, SOIL + 0.13, FRONT + 0.18, v1, 1.15, char, bevel=0)
        plate([(3.4, 1.15), (9.7, 1.15), (9.7, 3.5), (3.4, 3.5)], 0.12, Matrix.Translation((FRONT + 0.1, 0, 0)) @ (CLIMB if side > 0 else CLIMB @ Matrix.Scale(-1, 4, (1, 0, 0))), m["plaster"], holes=[circle(0.62, 48, (6.1, 2.1))], bevel=0)
        span(FRONT + 0.04, v0, 1.12, FRONT + 0.2, v1, 1.2, c["dark"], bevel=0.005)
        for v in (3.45, 4.9, 7.3, 9.6):
            span(FRONT + 0.04, side * (v - 0.06), SOIL, FRONT + 0.2, side * (v + 0.06), 3.45, c["dark"], bevel=0.006)
        at = Vector((FRONT + 0.1, side * 6.1, 2.1))
        torus(0.62, 0.035, at + Vector((0.055, 0, 0)), c["dark"], rot=(0, 90, 0), segments=56, sides=10)
        cylinder(0.61, 0.004, at - Vector((0.03, 0, 0)), material("roundpaper", (0.8, 0.74, 0.62), 0.9), rot=(0, 90, 0), segments=48, bevel=0)
        for k in range(-4, 5):
            reach = math.sqrt(0.61**2 - (k * 0.13) ** 2)
            box((0.016, 0.014, 2 * reach), at + Vector((0, k * 0.13, 0)), c["dark"], bevel=0.002)
        for k in (-1, 1):
            box((0.014, 2 * math.sqrt(0.61**2 - 0.2**2), 0.014), at + Vector((0.004, 0, k * 0.2)), c["dark"], bevel=0.002)
        collider(FRONT, v0, FRONT + 0.25, v1)


def chime(c):
    """An iron wind bell with a slip of paper to catch the breeze. Hangs from the origin."""
    parts = [lathe([(0.004, 0.0), (0.012, -0.004), (0.028, -0.014), (0.036, -0.04), (0.038, -0.066), (0.042, -0.074), (0.038, -0.074), (0.033, -0.062), (0.026, -0.02), (0.004, -0.008)], (0, 0, -0.14), c["iron"], segments=36, smooth=50), torus(0.007, 0.002, (0, 0, -0.134), c["iron"], rot=(90, 0, 0), segments=16, sides=6)]
    cord = lambda a, b: tube([(0, 0, a), (0, 0, b)], 0.0009, c["lacquer"], resolution=1, smooth_path=False)
    parts += [cord(0, -0.13), cord(-0.15, -0.27), cylinder(0.009, 0.004, (0, 0, -0.205), c["iron"], segments=14, bevel=0.001)]
    parts.append(box((0.0012, 0.052, 0.19), (0, 0, -0.365), material("chimepaper", (0.86, 0.5, 0.55), 0.85), bevel=0))
    return parts


def inner_leaf(c):
    from corridor_door import join_leaf

    parts = [span(-0.041, -0.455, 0.004, -0.016, 0.455, 2.095, c["dark"], bevel=0.003)]
    for v0, v1 in ((-0.455, -0.375), (0.375, 0.455)):
        parts.append(span(-0.0158, v0, 0.004, 0.012, v1, 2.095, c["post"], bevel=0.004))
    for z0, z1 in ((0.004, 0.12), (0.68, 0.74), (2.0, 2.095)):
        parts.append(span(-0.0158, -0.3745, z0, 0.012, 0.3745, z1, c["post"], bevel=0.004))
    parts.append(span(-0.0159, -0.3745, 0.741, -0.0125, 0.3745, 1.9995, material("doorpaper", (0.62, 0.55, 0.42), 0.9), bevel=0))
    for k in range(1, 6):
        v = -0.3745 + 0.749 * k / 6
        parts.append(span(-0.0122, v - 0.006, 0.7405, 0.006, v + 0.006, 1.9995, c["post"], bevel=0.0015))
    for k in range(1, 9):
        z = 0.74 + 1.26 * k / 9
        parts.append(span(-0.012, -0.3745, z - 0.006, 0.0055, 0.3745, z + 0.006, c["post"], bevel=0.0015))
    parts.append(box((0.012, 0.05, 0.16), (0.016, 0.41, 1.05), c["iron"], bevel=0.004)), parts.append(box((0.016, 0.022, 0.11), (0.034, 0.41, 1.05), c["iron"], bevel=0.005))
    for z in (1.0, 1.1):
        parts.append(box((0.02, 0.014, 0.014), (0.024, 0.41, z), c["iron"], bevel=0.002))
    return join_leaf(parts, "door_204_inner", (0, -0.455, 0))


def house():
    """Builds it all and returns the parts that move, with the places the browser needs."""
    c, m = cloths(), paints()
    floor(c), entry(c), shell(c), golden_doors(c)
    sliding = screens(c)
    mouth = alcove(c)
    bed(c), table(c), kimono(c), ceiling_lamp(c), veranda(c, m), front(c, m)
    light("POINT", (0.6, 0.2, 2.45), 5, WARM, 0.12), light("AREA", (4.8, HALF + 0.12, 2.9), 5, WARM, 0.5, size_y=0.12)
    for side in (-1, 1):
        light("AREA", (FRONT - 0.06, side * 1.98, 1.7), 42, (1, 0.9, 0.76), 1.25, group="window", rot=(0, 90, 0), size_y=1.9)
    return [inner_leaf(c), *sliding], chime(c), mouth, {"chime": [VERANDA - 0.55, 1.05, 2.98], "pot": [4.4, 1.5, MAT + 0.47]}
