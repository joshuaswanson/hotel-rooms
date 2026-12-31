"""The garden in front of the gingerbread house: coconut for grass, lollipops for trees, and a river of chocolate with a wafer bridge."""

import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from bake import finish
from clearing_plan import *
from gingerbread_house import *
from gingerbread_things import disco_things, fluff, prop, spun
from kit import _link

WALL = FRONT + THICK
OUTSIDE = 0.03
seeds = random.Random(51)


def z_at(u, v):
    return float(ground(u, v))


def lawn(c):
    axis = lambda *parts: np.append(np.concatenate([np.arange(a, b, s) for a, b, s in parts]), parts[-1][1])
    us, vs = axis((0.15, WALL - 0.02, 0.4), (WALL - 0.02, 26, 0.16), (26, 62, 1.0)), axis((-46, -26, 0.25), (-26, -14, 0.2), (-14, 14, 0.18), (14, 26, 0.2), (26, 46, 0.25))
    u, v = np.meshgrid(us, vs)
    sunk = 0.14 * smooth(RIVER["half"] + 0.36, RIVER["half"] + 0.10, np.abs(u - river(v)))
    points = np.stack([u, v, ground(u, v) - sunk], -1).reshape(-1, 3)
    wide, inside = len(us), HALF + THICK
    faces = [(j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i) for j in range(len(vs) - 1) for i in range(wide - 1) if not (us[i + 1] < WALL and abs(vs[j]) < inside and abs(vs[j + 1]) < inside)]
    turned_to(mesh_object("grass", points, faces, [(p[0] / 0.8, p[1] / 0.8) for p in points], material("coconutgrass", scan="coconutgrass", tile=0.8), 180), UP)
    for s in (-1, 1):
        rows = []
        for v in np.linspace(-46, 46, 613):
            lip = RIVER["half"] + 0.40 + 0.10 * math.sin(v * 2.3 + s) * math.sin(v * 0.9) + 0.05 * math.sin(v * 5.1)
            row = []
            for t in np.linspace(0, 1, 13):
                off = 0.95 + (lip - 0.95) * t
                x = float(river(v)) + s * off
                row.append((x, v, z_at(x, v) + 0.045 * math.sqrt(max(1 - t**6, 0)) - 0.012 * t**6))
            rows.append(row)
        turned_to(surface("bank", rows, c["milk"], 180), UP)


def chocolate_river():
    """Only its place: the browser makes it flow."""
    flow = material("chocriver", (0.16, 0.052, 0.018), 0.10, coat=1.0)
    rows = [[(float(river(v)) + s, v, RIVER["level"]) for s in np.linspace(-RIVER["half"] - 0.5, RIVER["half"] + 0.5, 9)] for v in np.linspace(-46, 46, 185)]
    turned_to(surface("river", rows, flow, 180), UP)


def path(c):
    """Round biscuits let into the coconut, from the door to the bridge and on to the bench."""
    spots, dice = [], random.Random(2)
    for k in range(13):
        u = 8.30 + k * 0.56
        if u < RIVER["u"] - BRIDGE["reach"] - 0.15:
            spots.append((u, 0.24 * math.sin(k * 1.9), 0.33))
    for k in range(7):
        spots.append((RIVER["u"] + BRIDGE["reach"] + 0.40 + k * 0.56, 0.22 * k * 0.5 + 0.12 * math.sin(k * 2.2), 0.32))
    for k, (u, v, r) in enumerate(spots):
        turn, z = dice.uniform(0, 6), z_at(u, v)
        edge = [(r * (1 + 0.03 * abs(math.cos(12 * t + turn))) * math.cos(t), r * (1 + 0.03 * abs(math.cos(12 * t + turn))) * math.sin(t)) for t in np.linspace(0, math.tau, 145)[:-1]]
        plate(edge, 0.09, Matrix.Translation((u, v, z - 0.008)), c["short" if k % 3 else "ginger"], bevel=0.016, name="step")
        holes = [(u + a * r, v + b * r, z + 0.0375) for a, b in ((0, 0), *((0.5 * math.cos(q + turn), 0.5 * math.sin(q + turn)) for q in np.arange(0, 6, math.pi / 3)))]
        strewn("docks", turned([(0.016, 0.0), (0.0, 0.0005)], 12), [upon(p, UP) for p in holes], c["dark"], 30, sewn=False)


def bridge(c):
    u0, reach, half = RIVER["u"], BRIDGE["reach"], BRIDGE["half"]
    boards = np.linspace(-reach, reach, 21)
    for a, b in zip(boards, boards[1:]):
        x, z = u0 + (a + b) / 2, float(deck(u0 + (a + b) / 2))
        tilt = math.degrees(math.atan2(float(deck(u0 + b)) - float(deck(u0 + a)), b - a))
        box((b - a - 0.012, 2 * half + seeds.uniform(-0.03, 0.03), 0.06), (x, 0, z - 0.03), c["wafer"], rot=(0, -tilt, seeds.uniform(-0.8, 0.8)), bevel=0.008, name="board")
    for s in (-1, 1):
        rod([(u0 + a, s * (half - 0.10), float(deck(u0 + a)) - 0.13) for a in np.linspace(-reach, reach, 24)], 0.07, c["milk"], cap=False)
        rail = [(u0 + a, s * (half + 0.02), float(deck(u0 + a)) + 0.80) for a in np.linspace(-reach - 0.05, reach + 0.05, 24)]
        rod(rail, 0.036, c["mint"], pitch=0.30)
        for a in np.linspace(-reach, reach, 9):
            z = float(deck(u0 + a))
            salted(c, [(u0 + a, s * (half + 0.02), z - 0.18), (u0 + a, s * (half + 0.02), z + 0.79)], 0.026, seed=round(a * 9), count=22)
        for a in (-reach - 0.05, reach + 0.05):
            x, z = u0 + a, z_at(u0 + a, s * half)
            cylinder(0.075, 1.12, (x, s * (half + 0.02), z + 0.50), c["white"], segments=28)
            gumdrops(c, [(x, s * (half + 0.02), z + 1.055)], 0.17, UP, ("cherry" if a < 0 else "grape",))


def fence(c):
    """Canes with liquorice between them, down both sides and round the end."""
    side, out = LIMIT["side"] + 0.42, LIMIT["out"] + 0.42
    line = [(WALL + 0.30, side), *((u, side) for u in np.arange(9.4, 14.9, 1.35)), None, *((u, side) for u in np.arange(18.9, out - 0.6, 1.25)), (out, side - 0.5), *((out, v) for v in np.arange(side - 1.8, -side + 1.0, -1.35)), (out, -side + 0.5), *((u, -side) for u in np.arange(out - 0.6, 18.3, -1.25)), None, *((u, -side) for u in np.arange(14.6, 9.0, -1.35)), (WALL + 0.30, -side)]
    for a, b in zip(line, line[1:]):
        if a:
            cane(c, (*a, z_at(*a) - 0.05), 1.12 + seeds.uniform(-0.06, 0.06), 0.034, seeds.uniform(0, 360), c["mint"] if seeds.random() < 0.7 else c["rosemint"], hook=0.12)
        if a and b:
            for h, sag in ((0.40, 0.07), (0.76, 0.09)):
                tube([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (z_at(*a) * (1 - t) + z_at(*b) * t) + h - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 7)], 0.016, c["liquorice"], resolution=2, step=2)
    if line[-1]:
        cane(c, (*line[-1], z_at(*line[-1]) - 0.05), 1.12, 0.034, 40, c["mint"], hook=0.12)


def lolly_tree(c, u, v, tall, r, k, turn):
    z = z_at(u, v)
    trunk = [(u + 0.05 * math.sin(t * 3) * tall / 3, v, z - 0.1 + t * tall) for t in np.linspace(0, 1, 12)]
    rod(trunk, 0.045 + 0.018 * tall, c["mint" if k % 2 else "rosemint"], pitch=0.42)
    disc = lolly_disc(r, k, 0.15)
    disc.matrix_world = Matrix.Translation((trunk[-1][0], v, z + tall + r * 0.75)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(seeds.uniform(0, 6), 4, "Z")
    if abs(v) < LIMIT["side"] + 0.4 and u < LIMIT["out"] + 0.4:
        collider(u - 0.13, v - 0.13, u + 0.13, v + 0.13)


def floss_tree(c, u, v, tall, r, tint, seed):
    """Spun sugar on a pretzel."""
    z = z_at(u, v)
    salted(c, [(u + 0.07 * math.sin(3 * t + seed), v + 0.06 * math.sin(4 * t + 2 * seed), z - 0.1 + tall * t) for t in np.linspace(0, 1, 6)], 0.075 + 0.018 * tall, seed=seed, count=70)
    dice, floss = random.Random(seed), spun(f"floss{tint}", {"pink": (0.96, 0.50, 0.66), "blue": (0.50, 0.74, 0.95), "cream": (0.97, 0.80, 0.52), "lilac": (0.72, 0.56, 0.93)}[tint])
    fine = 4 if u > 24 or abs(v) > 9 else 5
    fluff("floss", (u, v, z + tall + r * 0.45), (r, r, r * 0.82), floss, seed, fine)
    for k in range(5):
        a = k / 5 * math.tau + dice.random()
        fluff("floss", (u + r * 0.68 * math.cos(a), v + r * 0.68 * math.sin(a), z + tall + r * dice.uniform(0.15, 0.62)), (r * 0.60, r * 0.60, r * 0.50), floss, seed * 7 + k, fine - 1)
    if abs(v) < LIMIT["side"] + 0.4 and u < LIMIT["out"] + 0.4:
        collider(u - 0.16, v - 0.16, u + 0.16, v + 0.16)


def bush(c, u, v, size, flavour):
    strewn("bush", turned([(0.50, 0.0), (0.53, 0.06), (0.515, 0.18), (0.485, 0.31), (0.45, 0.42), (0.41, 0.53), (0.37, 0.62), (0.32, 0.69), (0.26, 0.74), (0.20, 0.775), (0.13, 0.80), (0.0, 0.815)], 48), [upon((u, v, z_at(u, v) - 0.04), UP, size)], material(f"bush{flavour}", scan=f"gumdrop{flavour}", tile=0.30), 80, sewn=False)
    if abs(v) < LIMIT["side"] + 0.4:
        r = size * 0.40
        collider(u - r, v - r, u + r, v + r)


def cone_hill(c, u, v, size, tones):
    """An ice cream somebody dropped, a long time ago and from a great height."""
    z = z_at(u, v) - 0.3 * size
    for k, name in enumerate(tones):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
        for vertex in bm.verts:
            p = vertex.co.copy()
            ruffle = 0.10 * max(0, 1 - abs(p.z + 0.62) / 0.24) * (1 + noise.noise(p * 7 + Vector((k, 0, 0))))
            vertex.co = p * (1 + 0.018 * noise.noise(p * 5 + Vector((k * 3, 1, 2))) + 0.014 * noise.noise(p * 16)) * size
            vertex.co.x *= 1 + ruffle
            vertex.co.y *= 1 + ruffle
        mesh = bpy.data.meshes.new("scoop")
        bm.to_mesh(mesh), bm.free()
        spot = (u + (0.55 * size * math.cos(k * 2.3) if k else 0), v + (0.95 * size * math.sin(k * 2.3) if k else 0), z + size * (0.45 if k == 0 else 0.25))
        _link("scoop", mesh, Matrix.Translation(spot), material(f"scoop{name}", {"vanilla": (0.93, 0.83, 0.58), "berry": (0.86, 0.38, 0.46), "mint": (0.55, 0.80, 0.64), "cocoa": (0.24, 0.115, 0.060)}[name], 0.62), 180)
    a = seeds.uniform(0.3, 0.8)
    cone = lathe([(0.0, 0.0), (0.62 * size, 1.9 * size), (0.60 * size, 1.92 * size), (0, 1.75 * size)], (0, 0, 0), c["wafer"], segments=48)
    cone.matrix_world = Matrix.Translation((u - 0.35 * size, v, z + 2.45 * size)) @ Matrix.Rotation(math.pi - a, 4, "Y") @ Matrix.Translation((0, 0, -0.6 * size))


def facade(c):
    """The front of the house, dressed for visitors."""
    face = WALL + OUTSIDE
    plate(gable(-0.4), OUTSIDE, Matrix.Translation((WALL + OUTSIDE / 2, 0, 0)) @ STAND, c["ginger"], holes=[arch(DOORWAY), *(arch(w) for w in WINDOWS), circle(ROSE["r"], 64, (0, ROSE["z"]))], bevel=0, name="front")
    ring = arch(DOORWAY, grow=0.03)
    border(c, [(face, a, max(b, 0.03)) for a, b in ring[1:] + ring[:1]], 0.125, OUT_)
    gumdrops(c, [(face, a, b) for a, b in arch(DOORWAY, 14, 0.21)[2:]], 0.13, OUT_)
    for w in WINDOWS:
        ring = arch(w, grow=0.02)
        ring = ring[1:] + ring[:1]
        border(c, [(face, a, b) for a, b in ring], 0.115, OUT_)
        v, half, low = w["v"], w["half"], w["low"]
        span(WALL, v - half - 0.16, low - 0.06, face + 0.30, v + half + 0.16, low - 0.005, c["short"], bevel=0.02)
        drips(c, [(face + 0.295, v - half - 0.14, low), (face + 0.295, v + half + 0.14, low)], OUT_, 0.12, 0.028, seed=round(v * 7) + 80)
        for k in range(9):
            a = v - half + 0.04 + (2 * half - 0.08) * k / 8
            cream = Vector((face + 0.17, a, low + 0.02))
            strewn("rosette", turned([(0.5, 0), (0.52, 0.2), (0.40, 0.34), (0.42, 0.5), (0.28, 0.66), (0.28, 0.78), (0.0, 1.05)], 18), [upon(cream, UP, 0.15)], c["icing" if k % 2 else "white"], 60)
            strewn("cherry", turned([(0.2, 0), (0.44, 0.14), (0.5, 0.42), (0.42, 0.74), (0.22, 0.92), (0, 0.96)], 20), [upon(cream + UP * 0.12, UP, 0.062)], c["boiled"]["cherry"], 80)
    border(c, [(face, a, ROSE["z"] + b) for a, b in circle(ROSE["r"] + 0.04, 80)], 0.115, OUT_, closed=True)
    gumdrops(c, [(face, a, ROSE["z"] + b) for a, b in circle(ROSE["r"] + 0.22, 24)], 0.125, OUT_)
    for s in (-1, 1):
        for k, (v, z) in enumerate(((1.22, 1.85), (3.62, 1.95), (1.75, 3.15), (1.22, 0.62), (3.62, 0.62))):
            ornament(c, lambda x, y, d, v=v, z=z, s=s: (face + d, s * v + x, z + y), OUT_, 0.78, 1.10, k + (s > 0))
        border(c, [(face, s * (HALF + THICK - 0.05), z) for z in (0.05, EAVES)], 0.15, OUT_)
    long, thick = (HALF + THICK + 0.42) / math.cos(PITCH), 0.16
    for s in (-1, 1):
        down = Vector((0, s * math.cos(PITCH), -math.sin(PITCH)))
        out = Vector((0, s * math.sin(PITCH), math.cos(PITCH)))
        top = Vector((0, 0, RIDGE + 0.24 / math.cos(PITCH)))
        lay = Matrix((OUT_, down, OUT_.cross(down))).transposed().to_4x4()
        eave = Matrix.Translation(top + down * long / 2 + OUT_ * (WALL + 0.10)) @ lay
        box((1.10, long, thick), (0, 0, 0), c["dark"], bevel=0.03, name="eave").matrix_world = eave
        glazed = Matrix.Translation(top + out * (thick / 2 + 0.02) + down * long / 2 + OUT_ * (WALL + 0.10)) @ lay
        box((1.14, long + 0.04, 0.05), (0, 0, 0), c["icing"], bevel=0.022, name="glaze").matrix_world = glazed
        verge = [top + out * (thick / 2 + 0.03) + down * d + OUT_ * (WALL + 0.655) for d in (0.03, long)]
        drips(c, verge, OUT_, 0.24, 0.055, seed=60 + s, pitch=0.20, down=(0, 0, -1))
        side = [top + out * (thick / 2 + 0.03) + down * (long + 0.01) + OUT_ * x for x in (WALL - 0.44, WALL + 0.64)]
        drips(c, side, LEFT_ * s, 0.26, 0.055, seed=66 + s, pitch=0.20)
        gumdrops(c, [top + out * (thick / 2 + 0.045) + down * d + OUT_ * (WALL + 0.50) for d in np.arange(0.25, long, 0.42)], 0.21, out)
        rod([top - out * (thick / 2 + 0.05) + down * d + OUT_ * (WALL + 0.56) for d in np.linspace(0.06, long - 0.05, 16)], 0.05, c["mint"], pitch=0.40)
        lathe([(0, 0), (0.25, 0), (0.27, 0.05), (0.22, 0.30), (0.20, 0.34), (0, 0.34)], (WALL + 0.52, s * 1.12, SILL), c["darkchoc"], segments=40)
        cane(c, (WALL + 0.52, s * 1.12, SILL + 0.2), 2.05, 0.062, 90 if s < 0 else -90, hook=0.24)
        collider(WALL + 0.26, s * 1.12 - 0.26, WALL + 0.78, s * 1.12 + 0.26)
    strewn("bush", GUMDROP, [upon((WALL + 0.50, 0, RIDGE + 0.36), UP, 0.42)], material("bushcherry", scan="gumdropcherry", tile=0.30), 80, sewn=False)
    span(WALL, -0.86, SILL - 0.1, WALL + 0.62, 0.86, 0.0, c["wafer"], bevel=0.02, name="doorstep")


def lair_side(c):
    """What closes the view behind the house, seen past its corners."""
    for s in (-1, 1):
        for u, v, r, tint in ((6.4, 6.6, 1.25, "blue"), (3.4, 6.4, 1.5, "pink"), (7.2, 9.6, 1.6, "lilac"), (2.4, 9.6, 1.9, "cream"), (4.9, 13.0, 2.3, "pink"), (2.8, 17.5, 2.5, "blue"), (6.5, 19.5, 2.6, "lilac")):
            floss_tree(c, u, s * v, 1.6 + 0.4 * r, r, tint, round(u * 3 + v + s))


def planting(c):
    k = 0
    for u, v, tall, r, kind, turn in ((10.6, 3.9, 2.1, 0.55, 0, 25), (12.9, -5.2, 2.7, 0.75, 2, -20), (13.6, 5.9, 3.1, 0.80, 1, 15), (19.6, 3.6, 2.6, 0.70, 3, 12), (21.2, -3.9, 2.9, 0.78, 0, -12), (10.2, -6.4, 1.7, 0.45, 3, -30), (26.0, 5.4, 4.2, 1.15, 2, 10), (28.5, -7.6, 4.8, 1.30, 1, -10), (31.0, 1.5, 5.4, 1.5, 0, 4), (14.4, 12.4, 4.4, 1.2, 3, 30), (13.2, -12.8, 4.6, 1.25, 0, -30), (22.6, 12.8, 5.0, 1.35, 1, 22)):
        lolly_tree(c, u, v, tall, r, kind, turn)
    for u, v, tall, r, tint in ((9.7, 6.6, 1.55, 0.85, "pink"), (13.9, -2.9, 1.5, 0.72, "blue"), (19.0, -6.4, 1.8, 0.95, "pink"), (22.3, 6.3, 1.9, 1.0, "lilac"), (18.6, 6.5, 1.5, 0.72, "cream"), (25.6, -1.9, 2.3, 1.35, "blue"), (11.6, -9.9, 2.2, 1.4, "lilac"), (17.6, 11.0, 2.3, 1.5, "blue"), (19.8, -11.6, 2.4, 1.6, "cream"), (27.0, 11.0, 2.8, 1.9, "pink"), (25.0, -12.6, 2.8, 2.0, "pink"), (33.0, -5.0, 3.2, 2.4, "lilac"), (34.0, 8.0, 3.2, 2.5, "cream"), (11.2, 10.4, 2.0, 1.3, "blue"), (30.0, 17.0, 3.4, 2.8, "blue"), (31.0, -15.0, 3.4, 2.8, "cream")):
        k += 1
        floss_tree(c, u, v, tall, r, tint, k)
    for u, v, size, flavour in ((8.55, 2.0, 0.55, "lime"), (8.60, 2.9, 0.78, "rose"), (8.50, 3.75, 0.50, "orange"), (8.55, -2.0, 0.60, "grape"), (8.65, -2.95, 0.72, "lemon"), (8.50, -3.8, 0.55, "cherry"), (11.7, 2.2, 0.42, "sky"), (12.1, 2.6, 0.62, "orange"), (11.3, -1.9, 0.50, "cherry"), (14.2, 3.4, 0.85, "grape"), (13.7, 4.2, 0.55, "lime"), (12.2, -6.9, 1.0, "rose"), (19.8, -1.7, 0.50, "lemon"), (20.3, -2.1, 0.70, "rose"), (19.1, 1.9, 0.45, "cherry"), (22.0, 2.9, 0.80, "sky"), (9.8, -5.0, 0.60, "sky"), (24.8, 3.0, 1.3, "orange"), (25.6, -5.6, 1.6, "grape"), (24.6, 8.6, 1.5, "lime")):
        bush(c, u, v, size, flavour)
    for u, v, size, tones in ((44, 9, 6.0, ("berry", "vanilla", "mint")), (42, -15, 6.8, ("mint", "berry")), (30, 27, 6.0, ("vanilla", "cocoa", "berry")), (27, -26, 6.2, ("cocoa", "vanilla"))):
        cone_hill(c, u, v, size, tones)
    for u, v, turn, glaze in ((21.4, 5.2, 70, "rose"), (11.0, 5.3, 20, "choc")):
        lay = Matrix.Translation((u, v, z_at(u, v) + 0.24)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(80), 4, "X")
        donut(c, lay, 0.42, 0.21, c["milk"] if glaze == "choc" else material("roseglaze", (0.88, 0.36, 0.50), 0.16, coat=0.9), 420)
        collider(u - 0.42, v - 0.42, u + 0.42, v + 0.42)
    prop("cupcake", (12.5, 4.3, z_at(12.5, 4.3) - 0.04), tall=0.95, turn=30, ratio=0.4)
    collider(12.1, 3.9, 12.9, 4.7)
    prop("chococup", (20.9, -5.6, z_at(20.9, -5.6) - 0.04), tall=0.90, turn=110, ratio=0.4)
    collider(20.5, -6.0, 21.3, -5.2)
    dice, dots = random.Random(5), {name: [] for name in SWEETS}
    for _ in range(520):
        u, v = dice.uniform(8.3, 24.5), dice.uniform(-8.8, 8.8)
        if abs(u - river(v)) > RIVER["half"] + 0.9 and not (abs(v) < 0.75):
            size = dice.uniform(0.022, 0.050)
            dots[SWEETS[dice.randrange(7)]].append(upon((u, v, z_at(u, v) - 0.003), UP, size))
    for name, frames in dots.items():
        strewn("spilt", PEARL, frames, c["boiled"][name], 60, sewn=False)


def bench(c):
    """Two biscuits and a view back to the house."""
    u, v = 21.9, 0.75
    z = z_at(u, v)
    for s in (-1, 1):
        macaron(c, (u, v + s * 0.52, z + 0.17), 0.24, "cocoa" if s < 0 else "sky", squash=1.1)
    plate(rounded(0.52, 1.55, 0.10), 0.07, Matrix.Translation((u, v, z + 0.375)), c["short"], bevel=0.02)
    back = Matrix.Translation((u + 0.25, v, z + 0.68)) @ Matrix.Rotation(math.radians(9), 4, "Y") @ STAND
    plate(rounded(1.55, 0.50, 0.16), 0.06, back, c["short"], bevel=0.02)
    piped(c, [back @ Vector((a, b, -0.032)) for a, b in rounded(1.38, 0.34, 0.12)], 0.013, closed=True)
    collider(u - 0.28, v - 0.80, u + 0.34, v + 0.80)


def proxies(c):
    """The house, there only for the shade it throws and the light it gives back."""
    span(BACK, -HALF - THICK, -0.3, FRONT, HALF + THICK, EAVES, c["ginger"], bevel=0)["proxy"] = True


reset()
c = stuff()
disco_things.DISCO = ROOT / "assets" / "gingerbread"
lawn(c), chocolate_river(), path(c), bridge(c), fence(c), facade(c), lair_side(c), planting(c), bench(c), proxies(c)
glows()
for lamp_ in [o for o in bpy.data.objects if o.type == "LIGHT" and o["group"] == "lamps"]:
    bpy.data.objects.remove(lamp_)
light("POINT", (WALL + 0.35, 0, 2.2), 14, HONEY, group="lamps", size=0.1)
finish(
    "clearing",
    (),
    root=PLACE,
    resolution=4096,
    groups=("lamps", "window"),
    detail=(("coconutgrass", 0.55), ("scoop", 0.12), ("floss", 0.04), ("milkchoc", 0.6), ("bakedginger|royalicing", 1.3)),
    views=[((8.4, 0.0, 1.62), (17, 0, 0.9)), ((13.8, 1.6, 1.62), (7.6, 0.0, 2.3)), ((21.0, -1.5, 1.6), (8, 0.5, 2.0)), ((14.2, 0.5, 1.9), (18.5, 3.5, 0.3)), ((10.5, -1.0, 1.6), (12.5, 7, 0.8)), ((23, -8, 9), (12, 0, 0))],
)
