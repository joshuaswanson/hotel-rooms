"""A wizard's tower room. Doorway at the origin, the great window at +X, a stair climbing the wall on -Y to a gallery of books, a curtained bed on +Y."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from bake import finish
from corridor_door import join_leaf
from kit import *
from kit import _link
from trimmings import curtain, moved, sheet

CENTRE, R = Vector((4.55, 0, 0)), 4.25
EAVE, APEX = 6.2, 10.4
DECK, INNER = 3.0, 3.12
GALLERY, STAIR, STEPS = (40, 260), (327, 260), 16
WINDOW = {"at": 0, "half": 1.2, "sill": 0.55, "spring": 3.0}
LANCETS = [{"at": a, "half": 0.36, "sill": 3.95, "spring": 4.95} for a in (62, 298)]
DOORWAY = {"at": 180, "half": 0.5, "sill": 0.0, "spring": 2.14}
ROOT_PLACE = Matrix.Translation((-1.35, 2, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
WARM = (1, 0.66, 0.36)
BED_AT = 107

reset()
rng = random.Random(205)
stone = material("towerstone", scan="towerstone", tile=1.9, bump=1.5)
block = material("towerblock", scan="towerstone", tile=2.6, bump=0.8)
flags = material("towerflags", scan="towerflags", tile=2.4, mapping="world", bump=1.3)
wood = material("towerwood", scan="towerwood", tile=1.1, mapping="grain", bump=0.8)
oak = material("toweroak", scan="toweroak", tile=1.2, mapping="grain", rough=0.45, coat=0.15)
boards = material("roofboards", scan="roofboards", tile=1.0)
iron = material("ironwork", (0.028, 0.027, 0.028), 0.5, 0.85)
brass = material("brass", (0.72, 0.48, 0.2), 0.26, 1)
copper = material("copper", (0.72, 0.32, 0.18), 0.3, 1)
wax = material("candlewax", (0.80, 0.70, 0.52), 0.42, coat=0.1)
drip = material("waxdrip", (0.80, 0.70, 0.52), 0.42, glow=(0.8, 0.56, 0.34), power=0.55)
leather = material("wizardspines", scan="wizardspines", tile=1.0)
paper = material("pagestock", (0.62, 0.52, 0.36), 0.9)
glass = material("glass_pane", (0.9, 0.95, 1.0), 0.02, alpha=0.1)
flask = material("glass_bottle", (0.8, 0.95, 0.9), 0.04, alpha=0.2)
plum = material("plumvelvet", scan="plumvelvet", tile=0.6)
twine = material("twine", (0.5, 0.38, 0.2), 0.9)
gold = material("goldleaf", (0.9, 0.6, 0.2), 0.28, 1)
FLAMES, SLOTS = [], []


def polar(r, degrees, z=0.0):
    a = math.radians(degrees)
    return CENTRE + Vector((r * math.cos(a), r * math.sin(a), z))


def facing(degrees, r, z=0.0):
    """A frame standing at the wall: X runs along it, Y points out of the tower, Z up."""
    return Matrix.Translation(polar(r, degrees, z)) @ Matrix.Rotation(math.radians(degrees - 90), 4, "Z")


def arch(opening, x):
    """Height of a pointed arch above a place across it."""
    half = opening["half"]
    if opening is DOORWAY:
        return opening["spring"]
    reach = 1.5 * half
    return opening["spring"] + math.sqrt(max(reach**2 - (abs(x) + reach - half) ** 2, 0))


def outline(opening, steps=16):
    """Counter-clockwise from the bottom left, as (across, up)."""
    half, sill, spring = opening["half"], opening["sill"], opening["spring"]
    curve = [half * math.cos(math.pi * k / (2 * steps)) for k in range(2 * steps + 1)]
    return [(-half, sill), (half, sill), *[(x, arch(opening, x)) for x in curve]]


def shell():
    openings = [WINDOW, *LANCETS, DOORWAY]
    edges = [(o["at"] + side * math.degrees(o["half"] / R)) % 360 for o in openings for side in (-1, 1)]
    curves = [(o["at"] + math.degrees(o["half"] * math.cos(math.pi * k / 32) / R)) % 360 for o in openings for k in range(1, 32)]
    stops = [0.0, 360.0]
    for places, apart in ((edges, 0), (curves, 0.1), (range(3, 360, 3), 1.2)):
        for a in places:
            if all(abs(a - b) > apart for b in stops):
                stops.append(float(a))
    stops.sort()
    vertices, faces, uvs = [], [], []

    def panel(a, b, low, high):
        rows = max(1, round((max(high) - min(low)) / 0.8))
        base = len(vertices)
        for k in range(rows + 1):
            for angle, l, h in ((a, low[0], high[0]), (b, low[1], high[1])):
                z = l + (h - l) * k / rows
                vertices.append(polar(R, angle, z)), uvs.append((math.radians(angle) * R / 1.907, z / 1.9))
        for k in range(rows):
            i = base + 2 * k
            faces.append((i + 1, i, i + 2, i + 3))

    for a, b in zip(stops, stops[1:]):
        if b - a < 1e-5:
            continue
        middle, hit = (a + b) / 2, None
        for o in openings:
            x = math.radians((middle - o["at"] + 180) % 360 - 180) * R
            if abs(x) < o["half"]:
                hit = o, [math.radians((e - o["at"] + 180) % 360 - 180) * R for e in (a, b)]
        if not hit:
            panel(a, b, (0, 0), (EAVE, EAVE))
            continue
        o, xs = hit
        if o["sill"] > 0:
            panel(a, b, (0, 0), (o["sill"],) * 2)
        panel(a, b, [arch(o, x) for x in xs], (EAVE, EAVE))
    mesh = mesh_object("shell", vertices, faces, uvs, stone, 60).data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(mesh)
    bm.free()


def reveal(opening, deep):
    ring = outline(opening)
    frame = facing(opening["at"], 0)
    inner = [polar(R, opening["at"] + math.degrees(x / R), z) for x, z in ring]
    way = polar(1, opening["at"]) - CENTRE
    outer = [p + way * (deep + R - (p - CENTRE).to_2d().length * math.cos(math.radians(math.degrees(x / R)))) for p, (x, _) in zip(inner, ring)]
    run, uvs, vertices, faces = 0, [], [], []
    for k in range(len(ring) + 1):
        i = k % len(ring)
        run += math.dist(ring[i], ring[k - 1]) if k else 0
        vertices += [inner[i], outer[i]]
        uvs += [(run / 1.9, 0), (run / 1.9, deep / 1.9)]
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(ring))]
    mesh_object("reveal", vertices, faces, uvs, stone, 40)
    return frame


def surround(opening, wide=0.24, pitch=0.3, sill=True):
    """Dressed blocks round an opening, each cut to follow it."""
    half, spring = opening["half"], opening["spring"]
    path = [(half + wide / 2, z) for z in np.arange(opening["sill"] + pitch / 2, spring, pitch)]
    arc = [(half * math.cos(t), arch(opening, half * math.cos(t))) for t in np.linspace(0, math.pi / 2, 60)]
    lengths = np.cumsum([0, *[math.dist(a, b) for a, b in zip(arc, arc[1:])]])
    count = max(2, round(lengths[-1] / pitch))
    spots = [(x, z, 0.0) for x, z in path]
    for k in range(count):
        s = (k + 0.5) / count * lengths[-1]
        x, z = np.interp(s, lengths, [p[0] for p in arc]), np.interp(s, lengths, [p[1] for p in arc])
        x2, z2 = np.interp(s + 0.01, lengths, [p[0] for p in arc]), np.interp(s + 0.01, lengths, [p[1] for p in arc])
        tilt = math.atan2(-(x2 - x), z2 - z)
        spots.append((x + math.cos(tilt) * wide / 2, z + math.sin(tilt) * wide / 2, tilt))
    for x, z, tilt in spots:
        for side in (-1, 1):
            frame = facing(opening["at"] + math.degrees(side * x / R), R - 0.02, z)
            piece = box((wide + rng.uniform(0, 0.04), 0.16, pitch - 0.012), (0, 0, 0), block, bevel=0.018, segments=3)
            piece.matrix_world = frame @ Matrix.Rotation(side * tilt, 4, "Y")
    if sill:
        frame = facing(opening["at"], R - 0.02, opening["sill"] - 0.034)
        slab = box((2 * half + 0.5, 0.36 if half > 1 else 0.24, 0.1), (0, 0, 0), block, bevel=0.018, segments=3)
        slab.matrix_world = frame
        return
    key = box((wide * 1.2, 0.2, pitch * 1.3), (0, 0, 0), block, bevel=0.02, segments=3)
    key.matrix_world = facing(opening["at"], R - 0.02, arch(opening, 0) + 0.14)


def sector(r0, r1, a0, a1, z0, z1, mat, bevel=0.006, name="sector"):
    """A curved slab between two radii and two bearings."""
    steps = max(1, round(abs(a1 - a0) / 3))
    bm = bmesh.new()
    rings = [[bm.verts.new(polar(r, a0 + (a1 - a0) * k / steps, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))] for k in range(steps + 1)]
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(rings[0]), bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, abs(z1 - z0) * 0.4, abs(r1 - r0) * 0.4), segments=2, profile=0.5, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link(name, mesh, Matrix(), mat, 35)


shell()
for o in (WINDOW, *LANCETS):
    reveal(o, 0.55), surround(o)
plate([(x + CENTRE.x, y) for x, y in circle(R + 0.1, 96)], 0.05, Matrix.Translation((0, 0, -0.025)), flags, bevel=0)
span(-0.02, -0.5, -0.05, 0.45, 0.5, 0.0, flags, bevel=0)
for side in (-1, 1):
    span(-0.02, side * 0.5, 0, 0.4, side * 0.78, 2.14, block, bevel=0)
    span(-0.03, side * 0.461, 0, 0.04, side * 0.5, 2.14, wood, bevel=0)
    for k in range(7):
        box((0.2, 0.24, 0.295), (0.37, side * (0.62 + rng.uniform(0, 0.02)), 0.152 + 0.305 * k), block, rot=(0, 0, side * -6), bevel=0.02, segments=3)
span(-0.02, -0.78, 2.14, 0.4, 0.78, 2.5, block, bevel=0), span(-0.03, -0.461, 2.1, 0.04, 0.461, 2.14, wood, bevel=0)
for k in range(7):
    box((0.2, 0.225, 0.34 + 0.05 * (k == 3)), (0.33 + 0.012 * abs(k - 3), (k - 3) * 0.232, 2.31), block, rot=(4 * (k - 3), 0, 0), bevel=0.02, segments=3)


def cone():
    vertices, faces, uvs, sides, rows = [], [], [], 12, 6
    for s in range(sides):
        a, b = s * 360 / sides, (s + 1) * 360 / sides
        base = len(vertices)
        for k in range(rows + 1):
            t = k / rows
            r, z = (R + 0.06) * (1 - t) + 0.05 * t, EAVE + (APEX - EAVE) * t
            for m in range(5):
                angle = a + (b - a) * m / 4
                vertices.append(polar(r, angle, z))
                uvs.append((s * 0.37 + (m / 4 - 0.5) * r * math.radians(30) / 1.9, s * 0.21 + t * 6.0 / 1.9))
        for k in range(rows):
            for m in range(4):
                i = base + 5 * k + m
                faces.append((i, i + 5, i + 6, i + 1))
    mesh_object("roof", vertices, faces, uvs, boards, 30)
    for s in range(sides):
        a = s * 360 / sides
        foot, head = polar(R - 0.02, a, EAVE + 0.02), polar(0.12, a, APEX - 0.18)
        rib = box((0.15, 0.2, (head - foot).length), (0, 0, 0), wood, bevel=0.015)
        ahead = (head - foot).normalized()
        side = ahead.cross(Vector((0, 0, 1))).normalized()
        rib.matrix_world = Matrix.Translation((foot + head) / 2) @ Matrix((side, side.cross(ahead) * -1, ahead)).transposed().to_4x4()
        box((0.2, 0.24, 0.42), polar(R - 0.1, a, EAVE - 0.22), block, rot=(0, 0, a + 90), bevel=0.03, segments=3)
    sphere(0.24, polar(0, 0, APEX - 0.2), wood)


cone()
for k in range(12):
    sector(R - 0.2, R, k * 30 + 0.2, k * 30 + 29.8, EAVE - 0.06, EAVE + 0.12, wood, 0.012)

turn = (STAIR[1] - STAIR[0]) / STEPS
rise = DECK / STEPS
for k in range(STEPS):
    a, top = STAIR[0] + turn * k, rise * (k + 1)
    sector(INNER - 0.03, R + 0.02, a + 0.35, a + turn - 0.5, top - 0.06, top, block, 0.014)
    sector(INNER + 0.02, R + 0.02, a, a + turn, max(top - 0.44, 0), top - 0.0605, block, 0)


def balustrade(a0, a1, level, spacing, posts=(), slope=None):
    slope = slope or level
    count = max(1, round(abs(a1 - a0) / spacing))
    for k in range(count + 1):
        a = a0 + (a1 - a0) * k / count
        at = polar(INNER + 0.06, a, level(a))
        lathe([(0, 0), (0.026, 0), (0.026, 0.05), (0.013, 0.09), (0.013, 0.2), (0.027, 0.33), (0.014, 0.5), (0.014, 0.74), (0.026, 0.82), (0.026, 0.88), (0, 0.88)], at, wood, segments=12)
    rail = [polar(INNER + 0.06, a0 + (a1 - a0) * k / (4 * count), slope(a0 + (a1 - a0) * k / (4 * count)) + 0.91) for k in range(4 * count + 1)]
    tube(rail, 0.036, oak, smooth_path=False)
    for a in posts:
        at = polar(INNER + 0.06, a, level(a))
        box((0.11, 0.11, 1.08), at + Vector((0, 0, 0.54)), wood, rot=(0, 0, a), bevel=0.012)
        sphere(0.062, at + Vector((0, 0, 1.13)), brass, segments=24)


for k in range(int((GALLERY[1] - GALLERY[0]) / 2.5)):
    a = GALLERY[0] + 2.5 * k
    sector(INNER, R + 0.02, a + 0.05, a + 2.45, DECK - 0.05 + rng.uniform(-0.002, 0), DECK, oak, 0.004)
for k in range(11):
    a = GALLERY[0] + 20 * k
    sector(INNER - 0.03, INNER + 0.08, a, a + 20, DECK - 0.22, DECK - 0.052, wood, 0.012)
for k in range(12):
    a = GALLERY[0] + 20 * k - (3 if k == 11 else 0) + (3 if k == 0 else 0)
    if abs(a - 180) < 5:
        continue
    joist = box((0.13, R - INNER, 0.16), (0, 0, 0), wood, bevel=0.012)
    joist.matrix_world = facing(a, (R + INNER) / 2, DECK - 0.13)
    if abs(a - BED_AT) < 15:
        continue
    brace = box((0.1, 0.09, 0.98), (0, 0, 0), wood, bevel=0.01)
    brace.matrix_world = facing(a, R - 0.36, DECK - 0.55) @ Matrix.Rotation(math.radians(42), 4, "X")
balustrade(GALLERY[0] + 1, GALLERY[1] - 0.5, lambda a: DECK, 4.2, (GALLERY[0] + 1, 95, 150, 210, GALLERY[1] - 0.5))
balustrade(STAIR[0] + turn / 2, STAIR[1] - turn / 2, lambda a: rise * (math.floor((STAIR[0] - a) / -turn + 1e-6) + 1), -turn, (STAIR[0] + turn / 2,), lambda a: rise * ((a - STAIR[0]) / turn + 0.5))
tube([polar(r, GALLERY[0] + 1, DECK + 0.91) for r in (INNER + 0.06, R)], 0.036, oak, smooth_path=False)
for r in np.arange(INNER + 0.3, R, 0.24):
    lathe([(0, 0), (0.026, 0), (0.026, 0.05), (0.013, 0.09), (0.013, 0.2), (0.027, 0.33), (0.014, 0.5), (0.014, 0.74), (0.026, 0.82), (0.026, 0.88), (0, 0.88)], polar(r, GALLERY[0] + 1, DECK), wood, segments=12)

DEEP = 0.3
covers, pages = ([], [], []), ([], [], [])


def book(frame, thick, tall, deep, sides=(False, False)):
    """Local X is thickness, Y into the shelf, Z up; hidden faces are left out."""
    cell = rng.randrange(48)
    u0, v0, w, h = (cell % 12) / 12, 1 - (cell // 12 + 1) / 4, 1 / 12, 1 / 4
    vertices, faces, uvs = covers
    base, steps = len(vertices), 4
    for z in (0, tall):
        for k in range(steps + 1):
            t = k / steps
            vertices.append(frame @ Vector(((t - 0.5) * thick, -0.22 * thick * math.sin(math.pi * t), z)))
            uvs.append((u0 + w * (0.04 + 0.92 * t), v0 + h * (0.01 + 0.98 * z / tall)))
    faces += [(base + k, base + k + 1, base + k + steps + 2, base + k + steps + 1) for k in range(steps)]
    for on, x in zip(sides, (-0.5, 0.5)):
        if on:
            i = len(vertices)
            for y, z in ((0, 0), (deep, 0), (deep, tall), (0, tall)):
                vertices.append(frame @ Vector((x * thick, y, z))), uvs.append((u0 + w * (0.1 + 0.02 * y / deep), v0 + h * (0.42 + 0.03 * z / tall)))
            faces.append((i, i + 1, i + 2, i + 3) if x > 0 else (i + 3, i + 2, i + 1, i))
    vertices, faces, uvs = pages
    edges = [((-0.5, 0, 1), (0.5, 0, 1), (0.5, 1, 1), (-0.5, 1, 1))]
    if all(sides):
        edges += [((0.5, 1, 0), (-0.5, 1, 0), (-0.5, 1, 1), (0.5, 1, 1)), ((0.5, 0, 0), (-0.5, 0, 0), (-0.5, 1, 0), (0.5, 1, 0))]
    for corners in edges:
        i = len(vertices)
        for x, y, z in corners:
            vertices.append(frame @ Vector((x * thick * 0.96, y * (deep - 0.004), 0.004 + z * (tall - 0.008)))), uvs.append((x, y))
        faces.append((i, i + 1, i + 2, i + 3))


def stack(at, turn, count):
    """Books piled up by somebody who means to come back to them."""
    level = 0.0
    for _ in range(count):
        thick, tall = rng.uniform(0.032, 0.06), rng.uniform(0.21, 0.29)
        book(Matrix.Translation(Vector(at) + Vector((0, 0, level + thick / 2))) @ Matrix.Rotation(math.radians(turn + rng.uniform(-16, 16)), 4, "Z") @ Matrix.Translation((0, -0.1, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -tall / 2)), thick, tall, 0.19, (True, True))
        level += thick


def fill(a0, a1, z, room):
    """Books along one shelf, with leaning ones, stacks and the odd curiosity between."""
    r = R - DEEP + 0.045
    step = lambda width: math.degrees(width / r)
    a = a1 - step(0.02)
    end = a0 + step(0.02)
    tall_here = min(room - 0.03, rng.uniform(0.24, 0.32))
    fresh = True
    while a - step(0.07) > end:
        chance = rng.random()
        if chance < 0.018 and a - step(0.3) > end:
            level = z
            for _ in range(rng.randint(2, 5)):
                thick, tall = rng.uniform(0.03, 0.055), rng.uniform(0.2, 0.27)
                if level + thick > z + room - 0.02:
                    break
                lying = facing(a - step(0.14), r + rng.uniform(0, 0.01), level + thick / 2) @ Matrix.Rotation(math.radians(90 + rng.uniform(-4, 4)), 4, "Y") @ Matrix.Translation((0, 0, -tall / 2))
                book(lying, thick, tall, 0.18, (True, True))
                level += thick
            a -= step(0.31)
            fresh = True
            continue
        if chance < 0.034 and a - step(0.16) > end:
            curiosity(polar(R - DEEP * 0.55, a - step(0.08), z), room)
            a -= step(0.17)
            fresh = True
            continue
        if chance < 0.045 and len(SLOTS) < 40 and room > 0.28:
            SLOTS.append((a - step(0.03), z))
            a -= step(0.06)
            fresh = True
            continue
        thick = rng.choice((0.024, 0.03, 0.036, 0.044, 0.055, 0.07)) * rng.uniform(0.9, 1.1)
        tall = min(tall_here * rng.uniform(0.78, 1.04), room - 0.015)
        lean = rng.uniform(5, 14) if chance > 0.975 else rng.uniform(-0.4, 0.4)
        shift = tall * math.sin(math.radians(max(lean, 0)))
        frame = facing(a - step(thick / 2), r + rng.uniform(-0.008, 0.02), z) @ Matrix.Rotation(math.radians(-lean), 4, "Y")
        book(frame, thick, tall, 0.2, (True, fresh or lean > 2))
        fresh = lean > 2
        a -= step(thick + 0.0015 + shift)


def crystal(at, size, mat, count=5):
    for k in range(count):
        tilt, spin = (0 if k == 0 else rng.uniform(14, 40)), k * 137.5
        tall = size * (1 if k == 0 else rng.uniform(0.4, 0.75))
        lathe([(0, 0), (0.16 * tall, 0.02 * tall), (0.17 * tall, 0.7 * tall), (0, tall)], at, mat, rot=(tilt, 0, spin), segments=6, smooth=10)


AMETHYST = material("amethyst", (0.32, 0.12, 0.62), 0.12, glow=(0.45, 0.12, 1.0), power=0.5, coat=0.5)
AZURE = material("azurecrystal", (0.1, 0.45, 0.7), 0.1, glow=(0.1, 0.65, 1.0), power=2.4, coat=0.5)
BREWS = [material(f"brew{k}", tuple(c * 0.5 for c in colour), 0.25, glow=colour, power=power * 0.4) for k, (colour, power) in enumerate((((0.08, 1.0, 0.3), 1.2), ((1.0, 0.12, 0.35), 0.9), ((0.15, 0.4, 1.0), 1.3), ((1.0, 0.5, 0.06), 1.1), ((0.65, 0.15, 1.0), 1.2), ((0.1, 0.9, 0.85), 1.0)))]
cork = material("cork", (0.38, 0.23, 0.11), 0.9)
SHAPES = {
    "round": [(0, 0), (0.030, 0.002), (0.046, 0.022), (0.05, 0.045), (0.042, 0.07), (0.018, 0.092), (0.013, 0.125), (0.018, 0.13)],
    "cone": [(0, 0), (0.05, 0.002), (0.052, 0.01), (0.03, 0.07), (0.014, 0.105), (0.013, 0.14), (0.019, 0.145)],
    "tall": [(0, 0), (0.026, 0.002), (0.028, 0.01), (0.028, 0.12), (0.012, 0.145), (0.012, 0.175), (0.017, 0.18)],
    "squat": [(0, 0), (0.045, 0.002), (0.05, 0.012), (0.05, 0.06), (0.03, 0.078), (0.026, 0.09), (0.032, 0.095)],
}


def bottle(at, kind=None, size=1.0, brew=None):
    kind = kind or rng.choice(list(SHAPES))
    profile, level = SHAPES[kind], rng.uniform(0.35, 0.62)
    top = profile[-1][1]
    lathe(profile, at, flask, segments=28, scale=size)
    inside = [(max(r - 0.0025, 0), z + 0.002) for r, z in profile if z < top * level]
    edge = np.interp(top * level, [z for _, z in profile], [r for r, _ in profile]) - 0.0025
    lathe([*inside, (edge, top * level), (0, top * level)], at, brew or rng.choice(BREWS), segments=24, scale=size)
    neck = profile[-2][0]
    cylinder(neck * 0.95 * size, 0.026 * size, Vector(at) + Vector((0, 0, (top + 0.004) * size)), cork, segments=16, top=neck * 1.1 * size)


def candle(at, radius, tall, drips=6):
    """Wax that has been burning for hours."""
    at = Vector(at)
    seed = rng.uniform(0, 50)
    lathe([(0, 0), (radius * 1.12, 0), (radius * 1.04, 0.01), (radius, 0.03), (radius * 0.98, tall * 0.9), (radius * 0.93, tall), (radius * 0.72, tall - radius * 0.1), (0, tall - radius * 0.32)], at, wax, segments=22)
    for k in range(drips):
        a = seed + k * 2.4
        low = tall * rng.uniform(0.15, 0.75)
        edge = lambda z, d: at + Vector((math.cos(a) * (radius + d), math.sin(a) * (radius + d), z))
        tube([edge(tall - 0.004, -radius * 0.1), edge(tall - 0.012, 0), edge((tall + low) / 2, 0.0005), edge(low, 0.001)], radius * 0.13, drip, resolution=2, step=3)
        sphere(radius * 0.18, edge(low, 0.0005), drip, segments=10, scale=(1, 1, 1.5))
    cylinder(0.0012, 0.014, at + Vector((0, 0, tall - radius * 0.32 + 0.006)), iron, segments=6, bevel=0)
    FLAMES.append(tuple(at + Vector((0, 0, tall - radius * 0.32 + 0.012))))


def curiosity(at, room):
    kind = rng.randrange(4)
    if kind == 0:
        crystal(at, min(0.15, room * 0.6), rng.choice((AMETHYST, AZURE)))
    elif kind == 1:
        bottle(at, size=1.15)
    elif kind == 2:
        lathe([(0, 0), (0.04, 0), (0.042, 0.008), (0.012, 0.02), (0.012, 0.05)], at, brass, segments=28), sphere(0.045, at + Vector((0, 0, 0.09)), gold, segments=28), torus(0.062, 0.0035, at + Vector((0, 0, 0.09)), brass, rot=(20, 15, 0), segments=40, sides=6)
    else:
        lathe([(0, 0), (0.035, 0), (0.05, 0.03), (0.055, 0.08), (0.035, 0.12), (0.022, 0.14), (0.03, 0.155), (0.024, 0.155), (0.018, 0.14), (0, 0.13)], at, copper, segments=32)


def bookcase(a0, a1, z0, z1, shelves):
    front = R - DEEP
    for a, b in ((a0, a0 + 0.6), (a1 - 0.6, a1)):
        sector(front, R + 0.01, a, b, z0, z1, wood, 0.006)
    sector(R - 0.03, R + 0.01, a0 + 0.61, a1 - 0.61, z0, z1, wood, 0)
    sector(front - 0.03, R, a0 - 0.25, a1 + 0.25, z0, z0 + 0.1, wood, 0.012)
    sector(front - 0.035, R, a0 - 0.3, a1 + 0.3, z1 - 0.02, z1 + 0.05, wood, 0.016)
    sector(front - 0.015, front + 0.02, a0 + 0.61, a1 - 0.61, z1 - 0.1, z1 - 0.021, wood, 0.008)
    heights = np.linspace(z0 + 0.1, z1 - 0.1, shelves + 1)
    for k, z in enumerate(heights[:-1]):
        if k:
            sector(front + 0.006, R - 0.031, a0 + 0.61, a1 - 0.61, z - 0.026, z, wood, 0.004)
        fill(a0 + 0.61, a1 - 0.61, z + 0.001, heights[k + 1] - z - 0.028)


for a0, a1 in ((45, 69), (70, 92.5), (121.5, 144), (145, 167), (193, 211)):
    bookcase(a0, a1, 0, 2.74, 7)
for a0, a1 in ((71, 94), (95, 118), (119, 142), (143, 166), (167, 190), (191, 214), (215, 237), (238, 258)):
    bookcase(a0, a1, DECK, 5.4, 6)

lead = material("leadcame", (0.09, 0.09, 0.1), 0.5, 0.7)
PLANE = facing(0, R + 0.3)


def upright(matrix):
    """Drawings in (across, up) stood up in a wall frame."""
    return matrix @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def lattice(x0, x1, z0, top, matrix, pitch=0.3):
    """Diamond panes in lead, clipped to the light they fill."""
    slope = 1.5
    for sign in (-1, 1):
        for c in np.arange(-8, 14, pitch * 2):
            points = [(x, sign * slope * x + c) for x in np.linspace(x0, x1, 40)]
            inside = [(x, z) for x, z in points if z0 < z < top(x)]
            if len(inside) > 2:
                tube([matrix @ Vector((x, 0, z)) for x, z in (inside[0], inside[-1])], 0.0045, lead, smooth_path=False, resolution=1)


half, spring = WINDOW["half"], WINDOW["spring"]
LIGHT = 0.4
head = lambda x: spring + 0.02 + math.sqrt(max((0.75 * 0.8) ** 2 - (abs(x) + 0.75 * 0.8 - 0.37) ** 2, 0))
for x in (-LIGHT, LIGHT):
    piece = box((0.09, 0.16, spring + 0.1 - WINDOW["sill"]), (0, 0, 0), block, bevel=0.025, segments=3)
    piece.matrix_world = PLANE @ Matrix.Translation((x, 0, (spring + 0.1 + WINDOW["sill"]) / 2))
for x in (-2 * LIGHT, 0, 2 * LIGHT):
    ring = [(x + 0.37 * math.cos(t), head(0.37 * math.cos(t))) for t in np.linspace(0, math.pi, 25)]
    tube([PLANE @ Vector((a, 0, b)) for a, b in ring], 0.045, block, smooth_path=False)
rose = (0, spring + 1.02)
tube([PLANE @ Vector((0.36 * math.cos(t), 0, rose[1] + 0.36 * math.sin(t))) for t in np.linspace(0, math.tau, 49)[:-1]], 0.04, block, closed=True, smooth_path=False)
STAINED = [material(f"stained{k}", tuple(c * 0.4 for c in colour), 0.2, glow=colour, power=0.55) for k, colour in enumerate(((0.9, 0.12, 0.1), (0.15, 0.25, 0.95), (1.0, 0.6, 0.1), (0.1, 0.65, 0.35), (0.55, 0.15, 0.85)))]
for k in range(8):
    a, b = (math.tau * (k + d) / 8 for d in (0.03, 0.97))
    petal = [(0.13 * math.cos(a), 0.13 * math.sin(a)), *[(0.325 * math.cos(t), 0.325 * math.sin(t)) for t in np.linspace(a, b, 7)], (0.13 * math.cos(b), 0.13 * math.sin(b))]
    plate([(x, rose[1] + z) for x, z in petal], 0.008, upright(PLANE), STAINED[k % 2 * 3 % 5 if k % 2 else 1], bevel=0)
    t = math.tau * k / 8
    tube([PLANE @ Vector((r * math.cos(t), 0, rose[1] + r * math.sin(t))) for r in (0.12, 0.34)], 0.008, lead, smooth_path=False)
plate([(0.11 * math.cos(t), rose[1] + 0.11 * math.sin(t)) for t in np.linspace(0, math.tau, 25)[:-1]], 0.008, upright(PLANE), STAINED[2], bevel=0)
torus(0.118, 0.009, (0, 0, 0), lead, segments=40, sides=6).matrix_world = PLANE @ Matrix.Translation((0, 0, rose[1])) @ Matrix.Rotation(math.pi / 2, 4, "X")
for side in (-1, 1):
    x0, x1 = sorted((side * (LIGHT + 0.045), side * (half - 0.01)))
    lattice(x0, x1, WINDOW["sill"], lambda x, s=side: min(head(x - s * 2 * LIGHT), arch(WINDOW, x)), PLANE)
    quad([PLANE @ Vector(p) for p in ((x0, 0.004, WINDOW["sill"]), (x1, 0.004, WINDOW["sill"]), (x1, 0.004, spring), (x0, 0.004, spring))], glass)
    hinge = PLANE @ Matrix.Translation((side * (LIGHT - 0.05), -0.09, 0)) @ Matrix.Rotation(math.radians(side * 104), 4, "Z")
    leaf = lambda x: spring - 0.1
    a, b = sorted((0, -side * 0.34))
    for p, q in (((a, WINDOW["sill"] + 0.04), (b, WINDOW["sill"] + 0.04)), ((b, WINDOW["sill"] + 0.04), (b, spring - 0.1)), ((b, spring - 0.1), (a, spring - 0.1)), ((a, spring - 0.1), (a, WINDOW["sill"] + 0.04))):
        tube([hinge @ Vector((x, 0, z)) for x, z in (p, q)], 0.014, iron, smooth_path=False)
    lattice(a, b, WINDOW["sill"] + 0.04, leaf, hinge)
    quad([hinge @ Vector(p) for p in ((a, 0, WINDOW["sill"] + 0.04), (b, 0, WINDOW["sill"] + 0.04), (b, 0, spring - 0.1), (a, 0, spring - 0.1))], glass)
for o in LANCETS:
    frame = facing(o["at"], R + 0.3)
    lattice(-o["half"], o["half"], o["sill"], lambda x, o=o: arch(o, x), frame, 0.2)
    plate(outline(o), 0.004, upright(frame), glass, bevel=0)

DESK, LOW = facing(42, 2.35), 0.78


def on_desk(x, y, z=LOW):
    return DESK @ Vector((x, y, z))


before = set(bpy.data.objects)
box((1.75, 0.86, 0.06), (0, 0, LOW - 0.03), oak, bevel=0.014, segments=3)
box((1.6, 0.72, 0.13), (0, 0, LOW - 0.126), wood, bevel=0.01)
for x in (-0.72, 0.72):
    for y in (-0.29, 0.29):
        lathe([(0, 0), (0.04, 0), (0.055, 0.04), (0.05, 0.08), (0.03, 0.12), (0.045, 0.2), (0.06, 0.3), (0.035, 0.42), (0.045, 0.5), (0.05, 0.6), (0, 0.6)], (x, y, 0), oak, segments=24)
    box((0.07, 0.6, 0.06), (x, 0, 0.13), wood, bevel=0.01)
box((1.44, 0.06, 0.05), (0, 0, 0.13), wood, bevel=0.01)
for x in (-0.5, 0, 0.5):
    box((0.44, 0.02, 0.095), (x, 0.362, LOW - 0.126), oak, bevel=0.006), sphere(0.014, (x, 0.382, LOW - 0.126), brass, segments=16)
moved([o for o in bpy.data.objects if o not in before], DESK)
collider(*(DESK @ Vector((-0.62, -0.62, 0))).xy, *(DESK @ Vector((0.62, 0.62, 0))).xy)

TOME = Matrix.Translation(on_desk(0.05, 0.1)) @ DESK.to_3x3().to_4x4() @ Matrix.Rotation(math.pi, 4, "Z")
cover = material("grimoirecover", scan="brown_leather", tile=0.5)
hide = box((0.62, 0.42, 0.012), (0, 0, 0), cover, bevel=0.005)
hide.matrix_world = TOME @ Matrix.Translation((0, 0, 0.006))
for side, name in ((-1, "grimoireleft"), (1, "grimoireright")):
    def leaf_point(s, t, side=side):
        x = side * (0.004 + 0.285 * s)
        lift = 0.012 + 0.036 * (1 - math.exp(-s * 9)) * (1 - 0.62 * s) + 0.004
        return TOME @ Vector((x, (t - 0.5) * 0.385, lift))
    sheet_mat = material(name, image=name, rough=0.85)
    grid = [(i / 24, j / 4) for j in range(5) for i in range(25)]
    order = [(j * 25 + i, j * 25 + i + 1, (j + 1) * 25 + i + 1, (j + 1) * 25 + i) for j in range(4) for i in range(24)]
    mesh_object("leaf", [leaf_point(s, t) for s, t in grid], [f if side > 0 else f[::-1] for f in order], [((s if side > 0 else 1 - s), t) for s, t in grid], sheet_mat, 60)
    rim = [(s, 0) for s in np.linspace(0, 1, 13)] + [(1, 1)] + [(s, 1) for s in np.linspace(1, 0, 13)]
    points = [leaf_point(s, t) for s, t in rim]
    low = [TOME @ Vector(((TOME.inverted() @ p).x, (TOME.inverted() @ p).y, 0.012)) for p in points]
    n = len(rim)
    mesh_object("block", points + low, [(k, k + 1, k + 1 + n, k + n) for k in range(n - 1)], [(0, 0)] * (2 * n), paper, 60)
lathe([(0, 0), (0.036, 0), (0.04, 0.01), (0.036, 0.04), (0.018, 0.052), (0.02, 0.06), (0.014, 0.06), (0.013, 0.05), (0, 0.05)], on_desk(-0.36, 0.05), material("inkglass", (0.02, 0.025, 0.05), 0.08, coat=0.6), segments=32)


def scroll(at, turn, long, radius=0.02, mat=paper):
    body = cylinder(radius, long, (0, 0, 0), mat, segments=24, bevel=0.002)
    body.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    band = torus(radius + 0.001, 0.003, (0, 0, 0), material("ribbonred", (0.35, 0.02, 0.03), 0.6), segments=24, sides=6)
    band.matrix_world = body.matrix_world.copy()


for x, y, z, turn_ in ((0.62, 0.2, 0.02, 40), (0.66, 0.16, 0.02, 52), (0.64, 0.19, 0.055, 46)):
    scroll(on_desk(x, y, LOW + z), turn_, 0.3)
loose = material("spellscroll", image="spellscroll", rough=0.9)
flat = quad([on_desk(-0.52 + x * c - y * s, -0.14 + x * s + y * c, LOW + 0.002) for (x, y) in ((0.12, 0.16), (-0.12, 0.16), (-0.12, -0.16), (0.12, -0.16)) for c, s in [(math.cos(0.3), math.sin(0.3))]], loose)
scanned("magnifying_glass_01", on_desk(-0.5, -0.12, LOW + 0.004), rot=(0, 0, 60))
scanned("brass_goblets", on_desk(-0.7, 0.24), rot=(0, 0, 20), scale=0.9)
stack(on_desk(0.44, -0.2), 42 + 160, 4), stack(polar(3.3, 55), 230, 7), stack(polar(3.52, 64), 250, 4)
for x, y, r, h in ((-0.76, -0.3, 0.032, 0.17), (-0.69, -0.33, 0.026, 0.1), (0.78, -0.3, 0.034, 0.2), (0.74, -0.21, 0.028, 0.12), (0.36, 0.33, 0.026, 0.08)):
    candle(on_desk(x, y), r, h)
GLASS_AT = on_desk(0.72, 0.02)
for z in (0.0, 0.2):
    lathe([(0, 0), (0.05, 0), (0.052, 0.006), (0.046, 0.014), (0, 0.014)], GLASS_AT + Vector((0, 0, z)), oak, segments=36)
for k in range(3):
    a = k * math.tau / 3
    cylinder(0.005, 0.19, GLASS_AT + Vector((0.041 * math.cos(a), 0.041 * math.sin(a), 0.107)), brass, segments=12)
lathe([(0.03, 0.014), (0.034, 0.05), (0.022, 0.085), (0.004, 0.107), (0.022, 0.129), (0.034, 0.164), (0.03, 0.2)], GLASS_AT, flask, segments=36)
sand = material("goldsand", (0.85, 0.58, 0.2), 0.8, glow=(1.0, 0.6, 0.15), power=0.25)
lathe([(0, 0.015), (0.029, 0.016), (0.031, 0.036), (0.012, 0.055), (0, 0.062)], GLASS_AT, sand, segments=32), lathe([(0, 0.112), (0.004, 0.112), (0.02, 0.131), (0.029, 0.15), (0, 0.146)], GLASS_AT, sand, segments=32)
SEAT = facing(42, 3.12)


def throne():
    """The wizard's chair: a tall carved back with velvet let into it."""
    box((0.6, 0.55, 0.06), (0, 0, 0.45), oak, bevel=0.015), cushion((0.52, 0.48, 0.1), (0, -0.01, 0.51), plum, puff=0.4, seed=3)
    for x in (-0.27, 0.27):
        box((0.06, 0.06, 0.72), (x, -0.24, 0.36), oak, bevel=0.012), box((0.07, 0.07, 1.42), (x, 0.25, 0.71), oak, bevel=0.012)
        sphere(0.05, (x, 0.25, 1.46), gold, segments=24), box((0.075, 0.56, 0.05), (x, -0.01, 0.73), oak, bevel=0.014)
        sphere(0.045, (x, -0.29, 0.735), oak, segments=20)
    back = [(-0.26, 0.5), (0.26, 0.5), (0.26, 1.3), *[(0.26 * math.cos(t), 1.3 + 0.32 * math.sin(t) ** 0.8) for t in np.linspace(0.05, math.pi - 0.05, 17)], (-0.26, 1.3)]
    stand = Matrix.Translation((0, 0.26, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    plate(back, 0.045, stand, oak, bevel=0.01)
    pad = cushion((0.42, 0.72, 0.09), (0, 0, 0), plum, puff=0.35, seed=8)
    pad.matrix_world = Matrix.Translation((0, 0.225, 0.95)) @ Matrix.Rotation(math.pi / 2, 4, "X")


before = set(bpy.data.objects)
throne()
moved([o for o in bpy.data.objects if o not in before], SEAT @ Matrix.Rotation(math.radians(8), 4, "Z"))
at = SEAT.translation
collider(at.x - 0.28, at.y - 0.28, at.x + 0.28, at.y + 0.28)

POT = polar(2.25, 232)
lathe([(0, 0.17), (0.16, 0.18), (0.3, 0.25), (0.385, 0.38), (0.395, 0.5), (0.35, 0.62), (0.325, 0.665), (0.355, 0.70), (0.375, 0.715), (0.37, 0.73), (0.335, 0.725), (0.305, 0.67), (0.33, 0.6), (0.37, 0.5), (0.36, 0.4), (0.28, 0.28), (0, 0.21)], POT, iron, segments=72)
for k in range(3):
    a = math.tau * k / 3 + 0.4
    tube([POT + Vector((0.27 * math.cos(a), 0.27 * math.sin(a), 0.26)), POT + Vector((0.34 * math.cos(a), 0.34 * math.sin(a), 0.14)), POT + Vector((0.37 * math.cos(a), 0.37 * math.sin(a), 0.0))], 0.028, iron)
for a in (0.9, 0.9 + math.pi):
    ring = torus(0.06, 0.011, (0, 0, 0), iron, segments=32, sides=8)
    ring.matrix_world = Matrix.Translation(POT + Vector((0.40 * math.cos(a), 0.40 * math.sin(a), 0.52))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
torus(0.398, 0.012, POT + Vector((0, 0, 0.47)), iron, segments=72, sides=8)
studs([POT + Vector((0.4 * math.cos(t), 0.4 * math.sin(t), 0.43)) for t in np.linspace(0, math.tau, 25)[:-1]], lambda p: (p - POT).to_2d().to_3d(), 0.011, iron)
ember = material("witchember", (0.02, 0.05, 0.03), 0.9, glow=(0.1, 1.0, 0.35), power=2.0)
bark = material("firebark", scan="pine_bark", tile=0.5, mapping="grain", bump=1.4)
for k in range(9):
    a = k * math.tau / 9
    rock = sphere(0.085, POT + Vector((0.56 * math.cos(a), 0.56 * math.sin(a), 0.035)), block, rot=(rng.uniform(0, 90), 0, rng.uniform(0, 360)), scale=(1.25, 0.95, 0.75), segments=16)
    for vertex in rock.data.vertices:
        vertex.co *= 1 + 0.22 * noise.noise(vertex.co * 16 + Vector((k * 5, 0, 0)))
for k in range(6):
    a = k * math.pi / 3 + 0.3
    stick = cylinder(0.032, 0.42, (0, 0, 0), bark if k % 3 else ember, segments=14, bevel=0.006)
    stick.matrix_world = Matrix.Translation(POT + Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 0.06))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.radians(78), 4, "Y")
tube([POT + Vector(p) for p in ((0.05, 0.12, 0.5), (0.12, 0.22, 0.78), (0.21, 0.36, 1.12))], 0.013, oak)
collider(POT.x - 0.42, POT.y - 0.42, POT.x + 0.42, POT.y + 0.42)

BENCH = facing(234, 3.86)


def on_bench(x, y, z=0.9):
    return BENCH @ Vector((x, y, z))


before = set(bpy.data.objects)
box((2.3, 0.56, 0.06), (0, 0, 0.87), oak, bevel=0.012, segments=3)
for x in (-1.08, 0, 1.08):
    for y in (-0.22, 0.22):
        box((0.08, 0.08, 0.84), (x, y, 0.42), wood, bevel=0.01)
box((2.2, 0.5, 0.04), (0, 0, 0.28), wood, bevel=0.008)
for z, wide in ((1.38, 2.2), (1.74, 2.1), (2.1, 2.0)):
    box((wide, 0.2, 0.03), (0, 0.13, z), wood, bevel=0.006)
for x in (-0.98, 0, 0.98):
    box((0.05, 0.05, 1.3), (x, 0.21, 1.53), wood, bevel=0.008)
moved([o for o in bpy.data.objects if o not in before], BENCH)
for z, wide in ((1.395, 1.02), (1.755, 0.98), (2.115, 0.93)):
    x = -wide
    while x < wide:
        size = rng.uniform(0.95, 1.6)
        bottle(on_bench(x + 0.05, rng.uniform(0.1, 0.16), z), size=size)
        x += rng.uniform(0.11, 0.2)
for x in (-0.95, -0.8, -0.62, 0.42, 0.98):
    bottle(on_bench(x, rng.uniform(-0.12, 0.08)), size=rng.uniform(1.3, 2.0))
STILL = on_bench(-0.28, -0.02)
lathe([(0, 0.1), (0.07, 0.105), (0.11, 0.15), (0.115, 0.2), (0.08, 0.27), (0.035, 0.31), (0.03, 0.36), (0.045, 0.38), (0.04, 0.42), (0, 0.44)], STILL, copper, segments=48)
tube([STILL + Vector(p) for p in ((0, 0, 0.42), (0.03, 0.03, 0.5), (0.14, 0.08, 0.47), (0.27, 0.12, 0.3), (0.32, 0.13, 0.17))], 0.011, copper)
for k in range(3):
    a = k * math.tau / 3
    tube([STILL + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.15)), STILL + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0))], 0.006, iron, smooth_path=False)
candle(STILL, 0.024, 0.06, 3), bottle(STILL + Vector((0.32, 0.13, 0)), "round", 1.25, BREWS[0])
MORTAR = on_bench(0.68, -0.04)
lathe([(0, 0), (0.05, 0), (0.052, 0.01), (0.04, 0.02), (0.065, 0.06), (0.078, 0.11), (0.07, 0.112), (0.055, 0.065), (0, 0.03)], MORTAR, block, segments=40)
tube([MORTAR + Vector(p) for p in ((0.0, 0.01, 0.05), (0.05, -0.03, 0.13), (0.085, -0.05, 0.19))], 0.013, block)
scanned("brass_pot_01", on_bench(-0.7, 0, 0.3), scale=0.9), scanned("wooden_bucket_01", on_bench(0.55, 0.0, 0.3), scale=0.75), scanned("jug_01", on_bench(-0.1, 0.02, 0.3), scale=0.9)
for x, r, h in ((0.2, 0.03, 0.14), (0.27, 0.024, 0.09), (-1.06, 0.03, 0.18)):
    candle(on_bench(x, -0.12), r, h)
for x in np.linspace(-1.0, 1.0, 6):
    p = on_bench(x, 0, 0)
    collider(p.x - 0.24, p.y - 0.24, p.x + 0.24, p.y + 0.24)
for k, x in enumerate(np.linspace(-0.95, 0.95, 8)):
    top = on_bench(x, -0.16, 2.72)
    herb = material(("driedsage", "driedlavender", "driedrose")[k % 3], ((0.16, 0.2, 0.09), (0.2, 0.13, 0.28), (0.3, 0.06, 0.05))[k % 3], 0.95)
    tube([top + Vector((0, 0, 0.1)), top - Vector((0, 0, 0.1))], 0.003, twine, smooth_path=False)
    vertices, faces = [], []
    for j in range(46):
        a, lean, long = rng.uniform(0, math.tau), rng.uniform(0, 0.3), rng.uniform(0.2, 0.34)
        tip = top + Vector((math.cos(a) * lean * long, math.sin(a) * lean * long, -0.08 - long))
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.004
        i = len(vertices)
        root_ = top - Vector((0, 0, 0.08))
        vertices += [root_ - side * 0.3, root_ + side * 0.3, tip.lerp(root_, 0.3) + side * 2.6, tip, tip.lerp(root_, 0.3) - side * 2.6]
        faces.append((i, i + 1, i + 2, i + 3, i + 4))
    mesh_object("herbs", vertices, faces, [(0, 0)] * len(vertices), herb, None)

NOOK = polar(2.55, 122)
rug = plate(circle(1.15, 96), 0.012, Matrix.Translation(NOOK + Vector((0.12, -0.15, 0.007))), material("wizardrug", scan="wizardrug", tile=1.0), bevel=0.004)
layer = rug.data.uv_layers.new(name="UVMap") if not rug.data.uv_layers else rug.data.uv_layers[0]
for loop in rug.data.loops:
    p = rug.data.vertices[loop.vertex_index].co
    layer.data[loop.index].uv = (p.x / 2.32 + 0.5, p.y / 2.32 + 0.5)
rug["keep_uv"] = True
CHAIR = polar(3.0, 146)
before = set(bpy.data.objects)
throne()
moved([o for o in bpy.data.objects if o not in before], Matrix.Translation(CHAIR) @ Matrix.Rotation(math.radians(146 - 90 + 6), 4, "Z"))
stack(polar(3.6, 138), 300, 6)
collider(CHAIR.x - 0.38, CHAIR.y - 0.38, CHAIR.x + 0.38, CHAIR.y + 0.38)
TABLE = polar(3.2, 131)
lathe([(0, 0), (0.17, 0), (0.18, 0.02), (0.06, 0.05), (0.035, 0.1), (0.05, 0.25), (0.03, 0.4), (0.05, 0.5), (0.27, 0.535), (0.28, 0.55), (0.275, 0.565), (0, 0.565)], TABLE, oak, segments=56)
collider(TABLE.x - 0.23, TABLE.y - 0.23, TABLE.x + 0.23, TABLE.y + 0.23)
ON_TABLE = TABLE + Vector((0, 0, 0.565))
stack(ON_TABLE + Vector((-0.06, 0.08, 0)), 120, 2), candle(ON_TABLE + Vector((0.03, -0.17, 0)), 0.026, 0.13)
lathe([(0, 0), (0.034, 0), (0.036, 0.004), (0.01, 0.014), (0.007, 0.04), (0.012, 0.05), (0.007, 0.058), (0.022, 0.068), (0.036, 0.09), (0.038, 0.125), (0.0355, 0.125), (0.033, 0.092), (0, 0.074)], ON_TABLE + Vector((0.16, 0.0, 0)), material("pewter", (0.27, 0.26, 0.25), 0.42, 0.35), segments=36)

BED, HALF, FOOT, HEAD, TOP = facing(BED_AT, 0), 0.82, 2.04, 4.04, 0.66
velvet = material("forestvelvet", scan="forestvelvet", tile=0.6)
wool, linen, fur = material("bedwool", scan="bedwool", tile=0.5), material("bedlinen", scan="bedlinen", tile=0.5), material("shaggyfur", scan="shaggyfur", tile=0.16, bump=1.6)


def bedclothes(mat, start, end, lift, thick, seed, tucked):
    """Covers lying over the mattress, rolled down inside the rails."""
    def roll(past):
        angle = min(max(past, 0) / 0.05, math.pi / 2)
        return 0.05 * math.sin(angle), 0.05 * (1 - math.cos(angle)) + max(past - 0.05 * math.pi / 2, 0)

    def point(s, t):
        across, along = (s - 0.5) * 1.76, start + (end - start) * t
        x, down = roll(abs(across) - 0.665)
        y, under = roll(FOOT + 0.11 - along if tucked else 0)
        ripple = 0.013 * noise.noise(Vector((s * 5, t * 5, seed))) + 0.005 * noise.noise(Vector((s * 14, t * 15, seed)))
        side = math.copysign(min(abs(across), 0.665) + x * (1 + 12 * lift), across)
        return Vector((side, max(along, FOOT + 0.11) - y if tucked else along, TOP + lift + ripple * (1 - min((down + under) * 12, 1)) - down - under))

    return sheet(point, 90, 80, (1.76, abs(end - start)), mat, thick, "covers")


def four_poster():
    for x in (-HALF, HALF):
        for y in (FOOT, HEAD):
            lathe([(0, 0), (0.045, 0), (0.045, 0.05), (0.036, 0.09), (0.044, 0.16), (0.044, 0.56), (0.028, 0.6), (0.044, 0.66), (0.03, 0.73), (0.036, 0.95), (0.026, 1.5), (0.032, 1.56), (0.026, 1.62), (0.034, 2.0), (0.034, 2.24), (0, 2.24)], (x, y, 0), oak, segments=28)
            lathe([(0, 0), (0.03, 0), (0.014, 0.02), (0.036, 0.06), (0.03, 0.095), (0, 0.13)], (x, y, 2.24), gold, segments=24)
        box((0.05, HEAD - FOOT - 0.06, 0.2), (x - math.copysign(0.02, x), (FOOT + HEAD) / 2, 0.42), oak, bevel=0.01)
        box((0.045, HEAD - FOOT - 0.05, 0.07), (x, (FOOT + HEAD) / 2, 2.19), oak, bevel=0.01)
    for y in (FOOT, HEAD):
        box((2 * HALF - 0.05, 0.045, 0.07), (0, y, 2.19), oak, bevel=0.01)
    for y, low, spring, rise_, bays in ((FOOT, 0.2, 0.7, 0.12, 5), (HEAD, 0.3, 1.32, 0.3, 4)):
        wide = HALF - 0.03
        crest = [(wide * math.cos(t), spring + rise_ * math.sin(t) ** 0.8) for t in np.linspace(0.02, math.pi - 0.02, 33)]
        stand = Matrix.Translation((0, y, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        plate([(-wide, low), (wide, low), *crest], 0.04, stand, oak, bevel=0.008)
        tube([(x, y, z + 0.008) for x, z in crest], 0.026, oak, smooth_path=False)
        for face in ((-0.022, 0.022) if y == FOOT else (-0.022,)):
            for k in range(bays):
                middle, span_ = (k + 0.5) / bays * 1.44 - 0.72, 0.72 / bays - 0.03
                floor_ = 0.3 if y == FOOT else 0.78
                shoulder = spring - 0.18 if y == FOOT else spring - 0.12
                ring = [(middle - span_, floor_), (middle + span_, floor_), *[(middle + span_ * math.cos(t), shoulder + span_ * 1.15 * math.sin(t) ** 0.85) for t in np.linspace(0, math.pi, 15)]]
                tube([(x, y + face, z) for x, z in ring], 0.009, oak, closed=True, smooth_path=False)
    box((1.4, 1.84, 0.24), (0, 3.09, 0.54), linen, bevel=0.05, segments=5)
    bedclothes(linen, FOOT + 0.14, 3.5, 0.006, 0.006, 3, False), bedclothes(wool, FOOT - 0.06, 3.2, 0.022, 0.016, 7, True), bedclothes(linen, 3.1, 3.42, 0.048, 0.008, 11, False), bedclothes(fur, FOOT + 0.17, 2.82, 0.052, 0.024, 19, False)
    for x, seed in ((-0.36, 5), (0.36, 9)):
        cushion((0.62, 0.44, 0.2), (x, 3.74, TOP + 0.13), linen, rot=(16, 0, 0), puff=0.9, wrinkle=0.018, seed=seed)
    cushion((0.44, 0.34, 0.16), (0.04, 3.45, TOP + 0.17), velvet, rot=(34, 0, 4), puff=0.88, wrinkle=0.012, seed=14)
    for side in (-1, 1):
        x = side * 0.892
        curtain(x, HEAD - 0.08, 3.3, 0.05, 2.17, velvet, 1.05), curtain(x, FOOT + 0.05, 2.62, 0.05, 2.17, velvet, 1.05)
    sag = lambda s, t: Vector(((s - 0.5) * 1.72, FOOT - 0.04 + (HEAD - FOOT + 0.06) * t, 2.232 - 0.035 * math.sin(math.pi * s * 3) ** 2 * math.sin(math.pi * t)))
    sheet(sag, 48, 40, (1.72, 2.05), velvet, 0.008, "tester")
    hem = lambda run, t: 2.235 - 0.2 * t - 0.05 * t * abs(math.sin(math.pi * run / 0.2))
    fold = lambda run, t: 0.007 * math.sin(run * 42) * t
    for side in (-1, 1):
        sheet(lambda s, t, side=side: Vector((side * (0.945 + fold(s * 2.1, t)), FOOT - 0.055 + 2.0 * s, hem(2.0 * s, t))), 150, 8, (2.0, 0.25), velvet, 0.006, "valance")
        tube([(side * 0.95, FOOT - 0.055, 2.236), (side * 0.95, FOOT + 1.945, 2.236)], 0.009, gold, smooth_path=False)
        sheet(lambda s, t, side=side: Vector((side * (0.85 + 0.1 * s), FOOT - 0.055 + 2.0 * t, 2.236)), 4, 20, (0.1, 2.0), velvet, 0.006, "ledge")
    sheet(lambda s, t: Vector(((s - 0.5) * 1.9, FOOT - 0.058 - fold(s * 1.9, t), hem(1.9 * s, t))), 140, 8, (1.9, 0.25), velvet, 0.006, "valance")
    tube([(-0.95, FOOT - 0.06, 2.236), (0.95, FOOT - 0.06, 2.236)], 0.009, gold, smooth_path=False)
    tube([(0, 3.2, 2.2), (0, 3.2, 1.98)], 0.004, iron, smooth_path=False)
    for z, r in ((1.72, 0.07), (1.94, 0.06)):
        lathe([(0, 0), (r, 0), (r, 0.012), (0, 0.012)], (0, 3.2, z), iron, segments=6, smooth=10)
    lathe([(0.06, 0), (0.012, 0.045), (0, 0.045)], (0, 3.2, 1.95), iron, segments=6, smooth=10)
    for k in range(6):
        a = k * math.pi / 3
        tube([(0.064 * math.cos(a), 3.2 + 0.064 * math.sin(a), 1.73), (0.055 * math.cos(a), 3.2 + 0.055 * math.sin(a), 1.945)], 0.004, iron, smooth_path=False)


before = set(bpy.data.objects)
four_poster()
for part in (o for o in bpy.data.objects if o not in before and o.name.startswith("curtain")):
    part.modifiers["thick"].thickness = 0.003
moved([o for o in bpy.data.objects if o not in before], BED)
candle(BED @ Vector((0, 3.2, 1.733)), 0.022, 0.09, 3)
light("POINT", BED @ Vector((0, 3.2, 1.6)), 9, WARM, 0.08)
for x in (-0.64, -0.21, 0.21, 0.64):
    for y in np.linspace(FOOT + 0.18, HEAD - 0.18, 6):
        p = BED @ Vector((x, y, 0))
        collider(p.x - 0.23, p.y - 0.23, p.x + 0.23, p.y + 0.23)


def candelabrum(at, tall=1.55):
    at = Vector(at)
    lathe([(0, 0), (0.17, 0), (0.175, 0.012), (0.05, 0.04), (0.016, 0.09), (0.016, tall * 0.5), (0.034, tall * 0.52), (0.016, tall * 0.55), (0.014, tall), (0, tall)], at, iron, segments=32)
    for k in range(5):
        a = k * math.tau / 5
        out = Vector((math.cos(a), math.sin(a), 0))
        reach = 0.21
        tube([at + Vector((0, 0, tall * 0.8)), at + out * reach * 0.7 + Vector((0, 0, tall * 0.74)), at + out * reach + Vector((0, 0, tall * 0.88))], 0.008, iron)
        lathe([(0, 0), (0.036, 0.004), (0.04, 0.014), (0.036, 0.012), (0, 0.008)], at + out * reach + Vector((0, 0, tall * 0.88)), iron, segments=24)
        candle(at + out * reach + Vector((0, 0, tall * 0.88 + 0.01)), 0.019, rng.uniform(0.09, 0.17), 4)
    lathe([(0, 0), (0.036, 0.004), (0.04, 0.014), (0.036, 0.012), (0, 0.008)], at + Vector((0, 0, tall)), iron, segments=24), candle(at + Vector((0, 0, tall + 0.01)), 0.021, 0.16, 4)
    collider(at.x - 0.14, at.y - 0.14, at.x + 0.14, at.y + 0.14)
    light("POINT", at + Vector((0, 0, tall + 0.32)), 13, WARM, 0.12)


candelabrum(polar(3.45, 161)), candelabrum(polar(3.35, 26), 1.7), candelabrum(polar(3.4, 199))

SCOPE = polar(3.0, -15, 1.26)
for k in range(3):
    t = math.radians(30 + k * 120)
    foot = SCOPE + Vector((0.4 * math.cos(t), 0.4 * math.sin(t), -SCOPE.z + 0.012))
    tube([SCOPE + Vector((0.03 * math.cos(t), 0.03 * math.sin(t), -0.09)), foot], 0.018, oak, smooth_path=False), sphere(0.021, foot, brass, segments=12)
cylinder(0.052, 0.05, SCOPE - Vector((0, 0, 0.09)), brass), cylinder(0.018, 0.09, SCOPE - Vector((0, 0, 0.05)), brass)
AIM = (0, 74, 6)
lathe([(0, -0.5), (0.028, -0.5), (0.03, -0.45), (0.021, -0.44), (0.022, -0.3), (0.032, -0.295), (0.034, -0.1), (0.042, -0.095), (0.043, 0.36), (0.055, 0.365), (0.058, 0.48), (0.052, 0.485), (0.05, 0.46), (0, 0.455)], SCOPE + Vector((0, 0, 0.02)), brass, rot=AIM, segments=44)
lathe([(0.0435, -0.08), (0.047, -0.075), (0.047, 0.26), (0.0435, 0.265)], SCOPE + Vector((0, 0, 0.02)), cover, rot=AIM, segments=44)
collider(SCOPE.x - 0.22, SCOPE.y - 0.22, SCOPE.x + 0.22, SCOPE.y + 0.22)
ORB = polar(3.25, 17)
lathe([(0, 0), (0.2, 0), (0.205, 0.03), (0.1, 0.07), (0.055, 0.14), (0.08, 0.4), (0.05, 0.62), (0.07, 0.74), (0.17, 0.8), (0.175, 0.83), (0, 0.83)], ORB, block, segments=48)
torus(0.075, 0.016, ORB + Vector((0, 0, 0.85)), gold, segments=48, sides=10)
for k in range(4):
    a = k * math.pi / 2 + 0.4
    tube([ORB + Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.835)), ORB + Vector((0.105 * math.cos(a), 0.105 * math.sin(a), 0.875)), ORB + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.92))], 0.009, gold)
collider(ORB.x - 0.17, ORB.y - 0.17, ORB.x + 0.17, ORB.y + 0.17)
STAFF = [polar(3.86, 35.5, 0), polar(3.93, 35.8, 0.5), polar(3.95, 36.2, 1.0), polar(4.04, 36.2, 1.5), polar(4.08, 36.6, 1.86)]
tube(STAFF, 0.021, bark)
tip = STAFF[-1]
for k in range(4):
    a = k * math.pi / 2
    tube([tip - Vector((0, 0, 0.06)), tip + Vector((0.06 * math.cos(a), 0.06 * math.sin(a), 0.06)), tip + Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0.2))], 0.01, bark)
lathe([(0, 0), (0.03, 0.045), (0.026, 0.1), (0, 0.15)], tip, AZURE, segments=6, smooth=10)


chest = polar(3.55, 272)
scanned("treasure_chest", chest, rot=(0, 0, 272 - 270 + 180), scale=0.85)
collider(chest.x - 0.42, chest.y - 0.3, chest.x + 0.42, chest.y + 0.3)
GEODE = polar(3.35, 257)
crystal(GEODE, 0.52, AMETHYST, 9), crystal(GEODE + Vector((0.17, -0.1, 0)), 0.26, AMETHYST, 6), crystal(GEODE + Vector((-0.2, 0.06, 0)), 0.2, AZURE, 5)
light("POINT", GEODE + Vector((-0.05, 0.25, 0.4)), 3, (0.55, 0.25, 1.0), 0.15)

steel = material("swordsteel", (0.55, 0.57, 0.6), 0.24, 1)


def sword(side):
    """Point down and out, its flat to the room."""
    lay = Matrix.Translation((side * -0.42, 0.46, 0)) @ Matrix.Rotation(math.radians(side * 42), 4, "Z")
    plate([(-0.026, 0), (0.026, 0), (0.02, -1.06), (0, -1.18), (-0.02, -1.06)], 0.007, lay, steel, bevel=0.0025)
    parts = [plate([(-0.12, 0), (0.12, 0), (0.115, 0.024), (-0.115, 0.024)], 0.022, lay, brass, bevel=0.006), cylinder(0.014, 0.17, (0, 0, 0), cover, segments=16)]
    parts[1].matrix_world = lay @ Matrix.Translation((0, 0.11, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    sphere(0.027, lay @ Vector((0, 0.215, 0)), brass, segments=20)


before = set(bpy.data.objects)
sword(1), sword(-1)
lathe([(0, 0.075), (0.12, 0.07), (0.25, 0.05), (0.33, 0.025), (0.33, 0.01), (0, 0.01)], (0, 0, 0.012), wood, segments=72)
torus(0.33, 0.014, (0, 0, 0.03), iron, segments=72, sides=10), lathe([(0, 0.075), (0.045, 0.062), (0.075, 0.035), (0.1, 0.028), (0.1, 0.0), (0, 0)], (0, 0, 0.06), iron, segments=40)
studs([Vector((0.25 * math.cos(t), 0.25 * math.sin(t), 0.062)) for t in np.linspace(0, math.tau, 13)[:-1]], (0, 0, 1), 0.011, iron)
moved([o for o in bpy.data.objects if o not in before], facing(280, R - 0.07, 4.85) @ Matrix.Rotation(math.pi / 2, 4, "X"))

woven = material("treetapestry", image="treetapestry", rough=0.95)
for degrees, z, wide in ((30, 3.35, 0.98), (318, 4.1, 1.05)):
    high = wide * 1792 / 1024
    frame = facing(degrees, R - 0.06, z)
    grid = [(i / 24, j / 30) for j in range(31) for i in range(25)]
    hang = lambda s, t: frame @ Vector(((s - 0.5) * wide, 0.012 * math.sin(s * 15) * (1 - t * 0.6) + ((s - 0.5) * wide) ** 2 / (2 * R) * -1 + 0.0, (t - 0.5) * high))
    mesh_object("tapestry", [hang(s, t) for s, t in grid], [(j * 25 + i, j * 25 + i + 1, (j + 1) * 25 + i + 1, (j + 1) * 25 + i) for j in range(30) for i in range(24)], [(s, t) for s, t in grid], woven, 80)
    tube([frame @ Vector((x, -0.02, high / 2 + 0.012)) for x in (-wide / 2 - 0.09, wide / 2 + 0.09)], 0.014, brass, smooth_path=False)
    for x in (-wide / 2 - 0.09, wide / 2 + 0.09):
        sphere(0.026, frame @ Vector((x, -0.02, high / 2 + 0.012)), brass, segments=20)

HUB = polar(0, 0, 4.75)
cylinder(0.012, APEX - 0.4 - HUB.z, (HUB + polar(0, 0, APEX - 0.4)) / 2, iron, segments=12)
sun = material("orrerysun", (0.9, 0.55, 0.15), 0.3, glow=(1.0, 0.55, 0.14), power=3.5)
worlds = [material(f"planet{k}", colour, 0.35, metal, coat=0.3) for k, (colour, metal) in enumerate((((0.6, 0.2, 0.08), 0), ((0.12, 0.3, 0.45), 0), ((0.75, 0.62, 0.4), 0), ((0.3, 0.5, 0.42), 0), ((0.45, 0.3, 0.6), 0)))]
sphere(0.13, HUB, sun, segments=48)
moving = []
for k, (reach, size) in enumerate(((0.34, 0.036), (0.52, 0.05), (0.72, 0.085), (0.95, 0.07), (1.16, 0.058))):
    lift = 0.05 * (k - 2)
    arm = [torus(0.03 + 0.002 * k, 0.008, HUB + Vector((0, 0, 0.2 + 0.024 * k)), brass, segments=28, sides=8)]
    arm.append(tube([HUB + Vector((0.03, 0, 0.2 + 0.024 * k)), HUB + Vector((reach * 0.6, 0, 0.2 + 0.024 * k)), HUB + Vector((reach, 0, 0.12)), HUB + Vector((reach, 0, lift))], 0.006, brass))
    arm.append(sphere(size, HUB + Vector((reach, 0, lift)), worlds[k], segments=36))
    if k == 2:
        arm.append(lathe([(size * 1.35, 0), (size * 1.36, 0.002), (size * 2.1, 0.002), (size * 2.1, 0), (size * 1.35, 0)], HUB + Vector((reach, 0, lift)), gold, rot=(18, 12, 0), segments=56))
    if k == 3:
        arm += [sphere(0.018, HUB + Vector((reach + 0.13, 0, lift)), gold, segments=18), torus(0.13, 0.0025, HUB + Vector((reach, 0, lift)), brass, segments=56, sides=5)]
    moving.append(join_leaf(arm, f"orrery_{k}", HUB))
for k, (radius, tilt) in enumerate(((1.38, 0), (1.45, 1))):
    band = lathe([(radius - 0.004, -0.028), (radius + 0.004, -0.028), (radius + 0.004, 0.028), (radius - 0.004, 0.028), (radius - 0.004, -0.028)], HUB, brass, segments=144)
    marks = studs([HUB + Vector((radius * math.cos(t), radius * math.sin(t), 0.0)) for t in np.linspace(0, math.tau, 37)[:-1]], lambda p: (HUB - p), 0.009, gold)
    moving.append(join_leaf([band, marks], f"orrery_ring{k}", HUB))

def wheel(at, radius=0.42, arms=8):
    at = Vector(at)
    torus(radius, 0.016, at, iron, segments=72, sides=10), sphere(0.05, at, iron, segments=24)
    peak = at + Vector((0, 0, 0.62))
    for k in range(arms):
        out = Vector((math.cos(k * math.tau / arms), math.sin(k * math.tau / arms), 0))
        rim = at + out * radius
        if k % 2 == 0:
            tube([at, rim], 0.011, iron, smooth_path=False), tube([rim, peak], 0.005, iron, smooth_path=False)
        lathe([(0, 0), (0.034, 0.004), (0.04, 0.016), (0.035, 0.014), (0, 0.008)], rim + Vector((0, 0, 0.014)), iron, segments=24)
        candle(rim + Vector((0, 0, 0.024)), 0.021, rng.uniform(0.08, 0.16), 4)
    roof = EAVE + (APEX - EAVE) * (1 - (at - CENTRE).to_2d().length / (R + 0.06))
    links = math.floor((roof - peak.z) / 0.052)
    for k in range(links):
        link = torus(0.02, 0.0045, (0, 0, 0), iron, segments=16, sides=6)
        link.matrix_world = Matrix.Translation(peak + Vector((0, 0, 0.02 + 0.052 * k))) @ Matrix.Rotation(k * math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((1, 1.75, 1, 1))
    light("POINT", at + Vector((0, 0, 0.3)), 46, WARM, 0.2), light("POINT", at - Vector((0, 0, 0.25)), 24, WARM, 0.2)


for degrees, z in ((62, 4.25), (152, 3.95), (236, 4.4), (322, 4.05)):
    wheel(polar(2.33, degrees, z))
groups_ = []
for flame in FLAMES:
    if all((Vector(flame) - g).length > 0.34 for g in groups_):
        groups_.append(Vector(flame))
        light("POINT", Vector(flame) + Vector((0, 0, 0.05)), 3.2, WARM, 0.04)

mesh_object("covers", *covers, leather, 40), mesh_object("pages", *pages, paper, 40)

for r, a, thick, tall in ((3.55, 288, 0.04, 0.2), (3.42, 290.5, 0.032, 0.12), (3.62, 292, 0.03, 0.08), (3.2, 281, 0.035, 0.1), (3.9, 252, 0.034, 0.14)):
    candle(polar(r, a), thick, tall)
light("POINT", POT + Vector((0, 0, 1.05)), 7, (0.25, 1.0, 0.45), 0.25), light("POINT", POT + Vector((0, 0, 0.12)), 5, (0.2, 1.0, 0.4), 0.05)
light("POINT", polar(3.45, 289, 0.75), 6, WARM, 0.1)

parts = []
for k in range(5):
    v0 = -0.455 + k * 0.91 / 5
    parts.append(span(-0.041, v0 + 0.0012, 0.004, 0.0, v0 + 0.91 / 5 - 0.0012, 2.095, wood, bevel=0.005))
for z in (0.32, 1.06, 1.8):
    parts.append(span(0.0005, -0.45, z - 0.03, 0.007, 0.32, z + 0.03, iron, bevel=0.002)), parts.append(lathe([(0, 0.006), (0.045, 0.005), (0.05, 0)], (0.001, 0.34, z), iron, rot=(0, 90, 0), segments=20))
    parts.append(studs([(0.007, v, z) for v in np.linspace(-0.4, 0.25, 6)], (1, 0, 0), 0.012, iron))
parts.append(torus(0.055, 0.008, (0.024, 0.385, 1.2), iron, rot=(0, 90, 0), segments=32, sides=8)), parts.append(sphere(0.02, (0.012, 0.385, 1.26), iron, segments=16))
door = join_leaf(parts, "door_205_inner", (0, -0.455, 0))

light("AREA", tuple(polar(R + 2.2, 0, 3.0)), 330, (0.62, 0.42, 1.0), 3.0, group="window", rot=(0, 90, 0), size_y=3.0)
light("AREA", tuple(polar(R + 2.6, 0, 1.4)), 210, (1.0, 0.42, 0.26), 1.4, group="window", rot=(0, 97, 0), size_y=3.4)
for o in LANCETS:
    spot = polar(R + 1.0, o["at"], 5.0)
    light("AREA", tuple(spot), 34, (0.5, 0.45, 1.0), 0.8, group="window", rot=(0, 78, o["at"]), size_y=1.2)

to_world = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))) @ ROOT_PLACE
world = lambda p: [round(c, 4) for c in to_world @ Vector(p)]
chosen = list(SLOTS)
rng.shuffle(chosen)
facts = {
    "flames": [world(f) for f in FLAMES],
    "slots": [[*world(polar(R - DEEP + 0.05, a, z)), *world(polar(0, 0, z))] for a, z in chosen[:16]],
    "hub": world(HUB), "pot": world(POT + Vector((0, 0, 0.62))), "orb": world(ORB + Vector((0, 0, 0.985))), "staff": world(tip + Vector((0, 0, 0.08))), "centre": world(CENTRE),
    "ink": world(on_desk(-0.36, 0.05, LOW + 0.03)),
}
WORLD.mkdir(parents=True, exist_ok=True)
(WORLD / "wizard.facts.json").write_text(json.dumps(facts))
print("@@ books", len(pages[1]), "slots", len(SLOTS), "flames", len(FLAMES))

finish(
    "wizard",
    [door, *moving],
    root=ROOT_PLACE,
    groups=("lamps", "window"),
    detail=(
        ("wizardspines", 1.5), ("pagestock", 0.6), ("herb|dried|twine", 0.3),
        ("towerstone|roofboards", 0.7), ("towerflags|toweroak", 1.0),
        ("brass|gold|copper|candlewax|brew|grimoire|spellscroll|magnifying|goblet", 1.6),
        ("plumvelvet|wizardrug|treasure|forestvelvet|bedwool|bedlinen|shaggyfur", 1.4), ("leadcame|ironwork", 0.6),
    ),
    views=[((5.6, 0.3, 1.9), (3.5, 3.5, 0.75)), ((0.5, 0.0, 1.62), (8, -0.2, 2.2)), ((4.9, -1.2, 1.62), (3.4, 3.4, 1.0)), ((3.2, -3.4, 4.6), (6.2, 1.4, 2.4))],
)
