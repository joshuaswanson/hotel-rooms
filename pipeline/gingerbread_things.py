"""What the house is furnished with: all of it edible, apart from the broom, the hat and the cage."""

import disco_things
import diner_things
from diner_things import extent
from gingerbread_house import *
from kit import settle

disco_things.DISCO = ROOT / "assets" / "gingerbread"
OFF_WALL = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""Stands a flat outline against the left wall, facing the room."""


GLAZED = {"cupcake": 0.55, "chococup": 0.5, "strawcake": 0.5, "hat": 0.9, "teapot": 0.22}


def prop(name, *place_, **options):
    """A found piece. Some come as pictures that light does not touch, and get a surface of the roughness given here."""
    pieces = diner_things.prop(name, *place_, **options)
    for mat in {slot.material for piece in pieces for slot in piece.material_slots if name in GLAZED}:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        surface_ = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not surface_:
            picture_ = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
            surface_ = nodes.new("ShaderNodeBsdfPrincipled")
            if picture_:
                links.new(picture_.outputs["Color"], surface_.inputs["Base Color"])
            links.new(surface_.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
            for node in [n for n in nodes if n.type in ("EMISSION", "LIGHT_PATH", "BSDF_TRANSPARENT", "MIX_SHADER")]:
                nodes.remove(node)
        for socket, value in ((surface_.inputs["Roughness"], GLAZED[name]), (surface_.inputs["Metallic"], 0.0)):
            for link in list(socket.links):
                links.remove(link)
            socket.default_value = value
    return pieces


def propped(soft, behind, under):
    """A pillow stood on `under` and leant on `behind`, each of which gives way only to its own side of it."""
    settle(soft, under, sink=0.22, sag=0.25)
    settle(soft, behind, way=(0, 1, 0), sink=0.12, sag=0.25)
    return settle(soft, under, sink=0.12, sag=0.25)


def single(objects, name, at):
    """One thing that can be picked up on its own."""
    for obj in objects:
        obj["keep_uv"] = obj.get("keep_uv", False)
    return join_leaf(objects, name, at)


def spun(name, tint):
    """Spun sugar. src/clearing.js lights it, and draws the fibres."""
    return material(name, tint, 0.97)


def fluff(name, at, size, mat, seed=0, detail=5):
    """A cloud of spun sugar. The second texture coordinate tells how far a spot stands out of the folds."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    shift, stands = Vector((seed * 7.1, seed * 3.3, seed * 1.9)), []
    for vertex in bm.verts:
        p = vertex.co.copy()
        broad, fold = abs(noise.noise(p * 1.7 + shift)), abs(noise.noise(p * 3.9 + shift))
        stands.append(min(1.0, 1.1 * broad + 1.6 * fold))
        vertex.co = Vector((p.x * size[0], p.y * size[1], p.z * size[2])) * (0.80 + 0.30 * broad + 0.16 * fold + 0.07 * noise.noise(p * 9 + shift) + 0.03 * noise.noise(p * 21 + shift))
    points, faces = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    cloud = mesh_object(name, points, faces, [(0.5, k) for k in stands], mat, 180)
    cloud.matrix_world = Matrix.Translation(at)
    return cloud


def bed(c):
    """Layer cake to lie on, under a sheet of fondant."""
    u, half, head, foot, top = (BED[k] for k in ("u", "half", "head", "foot", "top"))
    lay = lambda z0, z1, mat, grow=0.0, bevel=0.012: span(u - half - grow, foot - grow, z0, u + half + grow, head - 0.10, z1, mat, bevel=bevel, name="layer")
    lay(0.10, 0.17, c["short"], 0.05, 0.02)
    lay(0.17, 0.30, c["sponge"]), lay(0.295, 0.335, c["icing"], 0.004), lay(0.33, 0.352, c["jam"], 0.010, 0.010), lay(0.35, 0.47, c["sponge"]), lay(0.465, 0.505, c["icing"], 0.006)
    mattress = lay(0.50, top, c["sponge"], 0.0, 0.05)
    ring = [(u - half - 0.012, head - 0.14), (u - half - 0.012, foot - 0.012), (u + half + 0.012, foot - 0.012), (u + half + 0.012, head - 0.14)]
    for a, b in zip(ring, ring[1:]):
        way = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        border(c, [(*a, 0.315), (*b, 0.315)], 0.060, Vector((way.y, -way.x, 0)) * -1 if way.y > 0 else Vector((way.y, -way.x, 0)))
    for s in (-1, 1):
        for v in (foot + 0.10, head - 0.25):
            gumdrops(c, [(u + s * (half - 0.10), v, -0.01)], 0.17, UP, ("rose",))
    fondant = material("fondant", (0.86, 0.42, 0.52), 0.42, coat=0.15)
    start, end = foot - 0.012, head - 0.72
    rows = []
    for j in range(111):
        t = j / 110
        row = []
        for i in range(161):
            s = (i / 160 - 0.5) * 2
            drape_ = half + 0.33
            x, z, hang = s * drape_, top + 0.028, 0.0
            if abs(x) > half - 0.05:
                past = abs(x) - half + 0.05
                hang = past
                turn = min(past / 0.09, 1) * math.pi / 2
                x = math.copysign(half - 0.05 + 0.075 * math.sin(turn), s)
                z = top + 0.028 - 0.075 * (1 - math.cos(turn)) - max(past - 0.09, 0)
            v = start + (end - start) * t
            folds = math.sin(v * 17 + 1.8 * noise.noise(Vector((v * 2, s, 1)))) * min(hang / 0.30, 1) ** 1.4 * 0.034
            x += math.copysign(folds + 0.010 * (hang > 0), s)
            z += 0.011 * noise.noise(Vector((x * 3.2, v * 3.2, 5))) + 0.004 * noise.noise(Vector((x * 9, v * 8, 2))) + 0.022 * max(0, (t - 0.90) / 0.10) ** 0.5
            row.append((u + x, v, z))
        rows.append(row)
    foot_ = []
    for k in range(1, 26):
        q = k / 25 * 0.30
        row = []
        for i in range(161):
            x, _, z = rows[0][i]
            drop = min(q, max(z - 0.17, 0)) if abs(x - u) < half - 0.02 else 0
            row.append((x, start - 0.030 * min(q / 0.05, 1) - 0.030 * math.sin((x - u) * 16) * (q / 0.30) ** 1.4 * (abs(x - u) < half - 0.02), z - drop))
        foot_.append(row)
    cover = surface("duvet", foot_[::-1] + rows, fondant, 180)
    turned_to(cover, UP)
    piped(c, [(x, v + 0.004, z + 0.004) for x, v, z in rows[-1][1:-1:4]], 0.022)
    nodes = [Vector(rows[j][i]) - UP * 0.004 for j in range(8, 100, 14) for i in range(38 + (j // 14 % 2) * 7, 124, 14)]
    strewn("dots", PEARL, [upon(p, UP, (0.036, 0.036, 0.020)) for p in nodes], c["icing"], 70)
    mallow = lambda tint, name: material(name, tint, 0.78)
    kinds = (mallow((0.90, 0.87, 0.83), "marshmallow"), mallow((0.88, 0.62, 0.66), "pinkmallow"), mallow((0.90, 0.80, 0.55), "vanillamallow"))
    board = heart(1.92)
    back = plate([(a, b) for a, b in board], 0.075, Matrix.Translation((u, head - 0.02, 1.30)) @ OFF_WALL, c["dark"], bevel=0.02, name="headboard")
    span(u - half - 0.02, head - 0.046, 0.12, u + half + 0.02, head + 0.03, 1.02, c["ginger"], bevel=0.015, name="headrest")
    piped(c, [(u + x, head - 0.03, 1.02) for x in np.linspace(-half - 0.01, half + 0.01, 24)], 0.026)
    prop_ = span(u - half - 0.2, head - 0.095, 0.3, u + half + 0.2, head, 1.6, c["ginger"], bevel=0, name="stop")
    face = Matrix.Translation((u, head - 0.0585, 1.30)) @ OFF_WALL
    put = lambda ring: [face @ Vector((a, b, 0)) for a, b in ring]
    border(c, put(heart(1.80, 90)), 0.082, RIGHT_, closed=True)
    piped(c, put(heart(1.52, 70)), 0.013, closed=True)
    script("Sweet", face @ Matrix.Translation((0, 0.27, 0)), 0.37, c["icing"], 0.013)
    script("Dreams", face @ Matrix.Translation((0.02, -0.03, 0)), 0.37, c["icing"], 0.013)
    gumdrops(c, put([(a, b) for a, b in heart(1.66, 26)]), 0.052, RIGHT_, pearls=True)
    for s in (-1, 1):
        heap = pillow((0.76, 0.50, 0.24), (u + s * 0.42, head - 0.27, top + 0.24), kinds[0], (66, 0, s * -3), seed=3 + s)
        propped(heap, [prop_], [mattress])
        front = pillow((0.62, 0.42, 0.20), (u + s * 0.36, head - 0.50, top + 0.22), kinds[1 if s < 0 else 2], (60, 0, s * 5), seed=6 + s)
        propped(front, [heap], [mattress, cover])
    bpy.data.objects.remove(prop_)
    for s in (-1, 1):
        for v in (foot - 0.07, head - 0.16):
            rod([(u + s * (half + 0.10), v, z) for z in np.linspace(0.03, 2.12, 20)], 0.043, c["rosemint"], pitch=0.34)
            sphere(0.075, (u + s * (half + 0.10), v, 2.17), c["boiled"]["rose"], segments=28)
            lathe([(0, 0), (0.085, 0), (0.088, 0.03), (0.060, 0.055), (0, 0.055)], (u + s * (half + 0.10), v, 0), c["icing"], segments=30)
    dice = random.Random(8)
    for k, (a, b) in enumerate((i, j) for i in range(5) for j in range(5)):
        fluff("floss", (u - 0.92 + a * 0.46 + dice.uniform(-0.06, 0.06), foot + 0.02 + b * 0.47 + dice.uniform(-0.06, 0.06), 2.16 + 0.07 * math.sin(a * 0.8) + dice.uniform(-0.03, 0.05)), (dice.uniform(0.33, 0.42), dice.uniform(0.33, 0.42), dice.uniform(0.17, 0.25)), spun("candyfloss", (0.95, 0.52, 0.66)), k, 4)
    collider(u - half - 0.14, foot - 0.11, u + half + 0.14, HALF)


def bedside(c):
    """A macaron each side of the bed, with a lit sugar drop on it."""
    glow = material("sugarlamp", (1.0, 0.62, 0.30), 0.3, glow=(1.0, 0.58, 0.24), power=3.4)
    for s, flavour in ((-1, "pistachio"), (1, "violet")):
        u, v = BED["u"] + s * 1.30, 3.52
        macaron(c, (u, v, 0.145), 0.27, flavour, squash=0.86), macaron(c, (u, v, 0.425), 0.25, "rose" if s < 0 else "lemon", squash=0.86)
        lathe([(0, 0), (0.085, 0), (0.088, 0.016), (0.03, 0.03), (0.018, 0.05), (0.018, 0.14), (0, 0.14)], (u, v, 0.555), c["gold"], segments=36)
        lathe([(0, 0), (0.118, 0.0), (0.122, 0.02), (0.112, 0.09), (0.086, 0.155), (0.045, 0.19), (0, 0.198)], (u, v, 0.69), glow, segments=44, smooth=80)
        border(c, [(u + 0.118 * math.cos(a), v + 0.118 * math.sin(a), 0.70) for a in np.linspace(0, math.tau, 25)[:-1]], 0.034, lambda p, u=u, v=v: Vector((p.x - u, p.y - v, 0)), closed=True)
        collider(u - 0.24, v - 0.24, u + 0.24, HALF)


def window_seat(c):
    """Pink wafers, layered with cream, under the window at the side."""
    u0, u1, v0, v1 = 1.78, 3.32, 3.60, 4.07
    pink = material("pinkwafer", scan="waferbiscuit", tile=0.30, tint=(1.0, 0.62, 0.66))
    for k in range(4):
        span(u0, v0, 0.05 + 0.098 * k, u1, v1, 0.115 + 0.098 * k, pink, bevel=0.006)
        span(u0 + 0.012, v0 + 0.012, 0.112 + 0.098 * k, u1 - 0.012, v1, 0.150 + 0.098 * k, c["icing"], bevel=0.010) if k < 3 else None
    seat = span(u0 + 0.02, v0 + 0.02, 0.40, u1 - 0.02, v1 - 0.03, 0.47, material("marshmallow", (0.90, 0.87, 0.83), 0.78), bevel=0.03)
    heap = pillow((0.44, 0.44, 0.17), (u0 + 0.30, v1 - 0.16, 0.68), material("vanillamallow", (0.90, 0.80, 0.55), 0.78), (62, 0, -14), seed=21)
    back = span(u0, HALF - 0.03, 0.45, u1, HALF + 0.03, 0.96, c["wafer"], bevel=0)
    propped(heap, [back], [seat])
    bpy.data.objects.remove(back)
    collider(u0, v0, u1, HALF)


def bitten(outline, bites):
    """Takes round mouthfuls out of an outline."""
    kept = []
    for a, b in outline:
        p = Vector((a, b))
        for x, y, r in bites:
            q = p - Vector((x, y))
            if q.length < r:
                p = Vector((x, y)) + Vector((x, y)).normalized() * -1 * math.sqrt(max(r * r - (q - q.project(Vector((x, y)))).length ** 2, 0)) + (q - q.project(Vector((x, y))))
        kept.append((p.x, p.y))
    return kept


def table(c):
    """A round biscuit on a stack of macarons, laid for tea. Returns what can be eaten off it."""
    u, v, r, top = (TABLE[k] for k in ("u", "v", "r", "top"))
    z = 0.0
    for flavour, size in (("cocoa", 0.34), ("rose", 0.29), ("pistachio", 0.27), ("lemon", 0.29)):
        h = size * 0.62 * 0.50
        macaron(c, (u, v, z + h), size, flavour, squash=0.50)
        z += 2 * h * 0.995
    edge = [(r * (1 + 0.028 * abs(math.cos(16 * t))) * math.cos(t), r * (1 + 0.028 * abs(math.cos(16 * t))) * math.sin(t)) for t in np.linspace(0, math.tau, 385)[:-1]]
    mouthfuls = [(r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), 0.062) for a in (2.20, 2.36, 2.52)]
    plate(bitten(edge, mouthfuls), top - z, Matrix.Translation((u, v, (top + z) / 2)), c["short"], bevel=0.012, name="tabletop")
    docks = [(u + a, v + b, top + 0.0006) for a in np.arange(-0.54, 0.55, 0.09) for b in np.arange(-0.54, 0.55, 0.09) if 0.50 < math.hypot(a, b) < 0.585]
    strewn("docks", turned([(0.008, 0.0), (0.0, 0.0005)], 10), [upon(p, UP) for p in docks], c["dark"], 30, sewn=False)
    doily = [(0.40 * (1 + 0.05 * abs(math.sin(12 * t))) * math.cos(t), 0.40 * (1 + 0.05 * abs(math.sin(12 * t))) * math.sin(t)) for t in np.linspace(0, math.tau, 241)[:-1]]
    plate(doily, 0.004, Matrix.Translation((u, v, top + 0.002)), c["icing"], bevel=0, name="doily")
    collider(u - r * 0.72, v - r * 0.72, u + r * 0.72, v + r * 0.72)
    collider(u - r, v - r * 0.36, u + r, v + r * 0.36), collider(u - r * 0.36, v - r, u + r * 0.36, v + r)
    on = top + 0.004
    stand = lambda x, y, wide, tall: lathe([(0, 0), (wide * 0.5, 0), (wide * 0.48, 0.008), (0.022, 0.022), (0.016, 0.05), (0.016, tall - 0.02), (0.05, tall - 0.008), (wide, tall - 0.006), (wide * 1.02, tall), (wide, tall + 0.004), (0, tall + 0.004)], (x, y, on), c["white"], segments=56)
    stand(u, v, 0.185, 0.16)
    prop("strawcake", (u, v, on + 0.164), wide=0.31, ratio=0.5)
    prop("creamcake", (u + 0.34, v - 0.22, on - 0.002), wide=0.30, turn=30, ratio=0.5)
    prop("teapot", (u - 0.05, v + 0.36, on - 0.002), tall=0.20, turn=200, ratio=0.35)
    prop("milk", (u - 0.36, v - 0.18, on - 0.002), wide=0.27, turn=70, ratio=0.25)
    prop("choux", (u + 0.05, v - 0.42, top), wide=0.16, ratio=0.4)
    treats = []
    for k, (x, y) in enumerate(((0.36, 0.16), (0.20, 0.42), (-0.32, 0.18))):
        at = (u + x, v + y, on if math.hypot(x, y) < 0.40 else top)
        treats.append(("cupcake", single(prop("cupcake", at, tall=0.115, turn=k * 80, ratio=0.12), f"loose_treat_{k}", at), at))
    for k, a in enumerate((35, 150, 262)):
        x, y = u + 1.02 * math.cos(math.radians(a)), v + 1.02 * math.sin(math.radians(a))
        for level, flavour in enumerate((("sky", "rose"), ("violet", "pistachio"), ("lemon", "cocoa"))[k]):
            macaron(c, (x, y, 0.112 + 0.222 * level), 0.245, flavour, squash=0.735)
        collider(x - 0.20, y - 0.20, x + 0.20, y + 0.20)
    return treats


def fountain(c):
    """Chocolate that climbs the middle and comes down over three tiers."""
    u, v = FOUNTAIN
    steel = c["gold"]
    flow = material("chocflow", (0.16, 0.052, 0.018), 0.10, coat=1.0)
    lathe([(0, 0), (0.40, 0), (0.42, 0.02), (0.42, 0.42), (0.40, 0.44), (0.36, 0.44), (0, 0.44)], (u, v, 0), c["wafer"], segments=64)
    for z in (0.03, 0.42):
        border(c, [(u + 0.42 * math.cos(a), v + 0.42 * math.sin(a), z) for a in np.linspace(0, math.tau, 49)[:-1]], 0.062, lambda p: Vector((p.x - u, p.y - v, 0)), closed=True)
    lathe([(0, 0.44), (0.13, 0.44), (0.17, 0.50), (0.42, 0.56), (0.44, 0.63), (0.425, 0.635), (0.40, 0.58), (0, 0.555)], (u, v, 0), steel, segments=72, smooth=60)
    lathe([(0.0, 0.598), (0.405, 0.598)], (u, v, 0), flow, segments=72, smooth=80, name="pool")
    tiers = ((0.285, 0.98), (0.195, 1.27), (0.115, 1.50))
    cylinder(0.030, 1.0, (u, v, 1.05), steel, segments=24)
    for r, z in tiers:
        lathe([(0.030, z - 0.055), (r * 0.6, z - 0.045), (r, z - 0.006), (r, z), (r * 0.94, z - 0.008), (0.03, z - 0.018)], (u, v, 0), steel, segments=64, smooth=60)
    lathe([(0.032, 1.50), (0.034, 1.57), (0.026, 1.595), (0, 1.605)], (u, v, 0), flow, segments=36, smooth=80)
    for (r, z), low in zip(tiers, (0.598, 0.978, 1.268)):
        fall = [(0.028, z + 0.012), (r * 0.6, z + 0.010), (r * 0.96, z + 0.006), (r + 0.007, z - 0.004)] + [(r + 0.010 - 0.030 * r * t, z - 0.004 - (z - low - 0.004) * t) for t in np.linspace(0.08, 1, 14)]
        lathe(fall, (u, v, 0), flow, segments=96, smooth=80, name="fall")
    collider(u - 0.34, v - 0.34, u + 0.34, v + 0.34), collider(u - 0.43, v - 0.16, u + 0.43, v + 0.16), collider(u - 0.16, v - 0.43, u + 0.16, v + 0.43)
    spot = (u + 0.02, v - 0.98)
    macaron(c, (*spot, 0.125), 0.25, "cocoa", squash=0.80), macaron(c, (*spot, 0.372), 0.23, "rose", squash=0.86)
    lathe([(0, 0), (0.12, 0), (0.17, 0.018), (0.172, 0.022), (0.12, 0.008), (0, 0.008)], (*spot, 0.496), c["white"], segments=48)
    dice, treats = random.Random(4), []
    for k in range(6):
        a = k / 6 * math.tau
        at = (spot[0] + 0.095 * math.cos(a), spot[1] + 0.095 * math.sin(a), 0.505)
        treats.append(("berry", single(prop("berry", at, tall=0.050, turn=dice.uniform(0, 360), tilt=(dice.uniform(-20, 20), 0), ratio=0.05), f"loose_treat_{3 + k}", at), at))
    collider(spot[0] - 0.2, spot[1] - 0.2, spot[0] + 0.2, spot[1] + 0.2)
    return treats


def wardrobe(c):
    """A bar of chocolate two metres high, still half in its wrapper."""
    v, half, deep, tall = (WARDROBE[k] for k in ("v", "half", "deep", "tall"))
    u0, u1 = BACK, BACK + deep
    span(u0, v - half, 0.02, u1 - 0.045, v + half, tall, c["milk"], bevel=0.02)
    across, up = 4, 6
    w, h = 2 * half / across, (tall - 0.02) / up
    ring = lambda g, z: [(w / 2 - g, h / 2 - g, z), (-w / 2 + g, h / 2 - g, z), (-w / 2 + g, -h / 2 + g, z), (w / 2 - g, -h / 2 + g, z)]
    levels = [ring(0.0, -0.02), ring(0.004, 0.0), ring(0.028, 0.038), ring(0.040, 0.043), ring(0.066, 0.043), ring(0.074, 0.036)]
    faces = [(j * 4 + k, j * 4 + (k + 1) % 4, (j + 1) * 4 + (k + 1) % 4, (j + 1) * 4 + k) for j in range(5) for k in range(4)] + [(20, 21, 22, 23)]
    spots = [(i, j) for i in range(across) for j in range(up)]
    strewn("squares", ([p for l in levels for p in l], faces), [Matrix.Translation((u1 - 0.045, v - half + (i + 0.5) * w, 0.02 + (j + 0.5) * h)) @ STAND for i, j in spots], c["milk"], 25, sewn=False)
    for i, j in spots:
        if j >= 3:
            script("N", Matrix.Translation((u1 - 0.0095, v - half + (i + 0.5) * w, 0.02 + (j + 0.5) * h)) @ STAND, 0.17, c["milk"], 0.004, "Didot.ttc")
    foil = material("chocfoil", (0.86, 0.66, 0.34), 0.24, 1.0)
    label = material("chocolatebar", image="chocolatebar.jpg", rough=0.42)
    tear = lambda s: 1.05 + 0.055 * noise.noise(Vector((s * 5, 0, 3))) + 0.022 * noise.noise(Vector((s * 23, 0, 1)))
    path = [(u0 + 0.01, v - half - 0.012), (u1 - 0.03, v - half - 0.012), (u1 + 0.010, v - half + 0.02), (u1 + 0.010, v + half - 0.02), (u1 - 0.03, v + half + 0.012), (u0 + 0.01, v + half + 0.012)]
    for low, high, out, mat in ((0.03, lambda s: tear(s) + 0.13, 0.0, foil), (0.02, lambda s: tear(s + 9) - 0.10, 0.007, label)):
        spots_ = spaced([(*p, 0) for p in path], 0.02)
        total = len(spots_) - 1
        columns = []
        for k, (p, way) in enumerate(spots_):
            out_ = Vector((way.y, -way.x, 0))
            s = k * 0.02
            column = []
            for j in range(31):
                t = j / 30
                z = low + (high(s) - low) * t
                crumple = 0.007 * noise.noise(Vector((s * 9, z * 9, out * 99))) + 0.004 * noise.noise(Vector((s * 27, z * 25, out * 99)))
                flare = 0.035 * max(0, (t - 0.86) / 0.14) ** 2 * (0.5 + noise.noise(Vector((s * 6, 4, out * 50))))
                column.append(p + out_ * (out + 0.006 + crumple * (0.35 if mat is label else 1) + max(flare, 0)) + UP * z)
            columns.append(column)
        if mat is foil:
            made = surface("foil", [list(r) for r in zip(*columns)], mat, 30)
        else:
            points = [p for column in columns for p in column]
            uvs = [(0.5 + (p.y - v) / (2 * half) * (1 if abs(p.x - u1) < 0.03 else 1.0), 0.02 + 0.96 * p.z / 1.0) for p in points]
            made = mesh_object("label", points, [(a * 31 + j, a * 31 + j + 1, (a + 1) * 31 + j + 1, (a + 1) * 31 + j) for a in range(total) for j in range(30)], uvs, mat, 60)
        turned_to(made, OUT_)
    for s in (-1, 1):
        sphere(0.026, (u1 + 0.026, v + s * 0.055, 1.32), c["gold"], segments=20)
    collider(u0, v - half - 0.02, u1 + 0.02, v + half + 0.02)


def jars(c):
    """Two shelves of what the walls were decorated with."""
    glass, dice = material("glass_jar", (0.94, 0.97, 0.97), 0.03, alpha=0.12), random.Random(14)
    u0, u1, v0 = 4.12, 6.12, -HALF
    lots, fills = {}, ["cherry", "lime", "lemon", "grape", "orange", "sky", "rose"]
    for level, z in enumerate((1.26, 1.74)):
        span(u0, v0, z - 0.04, u1, v0 + 0.27, z, c["wafer"], bevel=0.008)
        drips(c, [(u0, v0 + 0.268, z), (u1, v0 + 0.268, z)], LEFT_, 0.055, 0.016, seed=31 + level, pitch=0.075)
        span(u0 - 0.01, v0, z - 0.004, u1 + 0.01, v0 + 0.272, z + 0.004, c["icing"], bevel=0.003)
        for u in (u0 + 0.16, u1 - 0.16):
            cane_ = [(u, v0 + 0.03, z - 0.28), (u, v0 + 0.05, z - 0.15), (u, v0 + 0.12, z - 0.075), (u, v0 + 0.22, z - 0.055)]
            rod(cane_, 0.017, c["mint"], pitch=0.12, steps=6)
        count = 8 if level == 0 else 5
        for k in range(count):
            u, v, r, h = u0 + 0.16 + 0.24 * k, v0 + 0.135, 0.088, 0.225 + 0.03 * ((k * 5 + level) % 3)
            if level and k > 1:
                u += 0.52
            lathe([(0, 0.0), (r - 0.012, 0.0), (r, 0.012), (r, h - 0.05), (r * 0.80, h - 0.012), (r * 0.80, h), (r * 0.775, h), (r * 0.775, h - 0.014), (r - 0.006, h - 0.052), (r - 0.006, 0.014), (0, 0.010)], (u, v, z + 0.004), glass, segments=40)
            lathe([(0, 0), (r * 0.86, 0), (r * 0.88, 0.012), (r * 0.80, 0.030), (0.018, 0.040), (0.026, 0.058), (0.018, 0.076), (0, 0.080)], (u, v, z + 0.004 + h), c["short"] if k % 2 else c["gold"], segments=36)
            kind, fullness = (k + 3 * level) % 4, h - 0.085
            if kind == 3:
                for q in range(17):
                    a, s = q * 2.4, (r - 0.022) * math.sqrt((q + 0.5) / 17)
                    x, y = u + s * math.cos(a), v + s * math.sin(a)
                    rod([(x, y, z + 0.018), (x + dice.uniform(-0.008, 0.008), y + dice.uniform(-0.008, 0.008), z + fullness + 0.03)], 0.0085, c["mint" if k % 2 else "rosemint"], pitch=0.07, sides=8)
                continue
            size, spots = (0.034, 0.030, 0.026)[kind], []
            for j in range(int(fullness / (size * 0.78))):
                around = int((r - 0.008 - size / 2) * math.tau / size)
                for q in range(around):
                    a = q / around * math.tau + j * 0.5
                    s = r - 0.010 - size / 2
                    spots.append((u + s * math.cos(a), v + s * math.sin(a), z + 0.016 + size * 0.78 * j))
            spots += [(u + dice.uniform(-1, 1) * r * 0.55, v + dice.uniform(-1, 1) * r * 0.55, z + 0.008 + fullness) for _ in range(16)]
            for p in spots:
                name = fills[(k * 3 + level) % 7] if kind else fills[dice.randrange(7)]
                lots.setdefault((kind, name), []).append(upon(p, (dice.uniform(-1, 1), dice.uniform(-0.2, 1), dice.uniform(0.2, 1)), size))
    for (kind, name), frames in lots.items():
        strewn("jarred", MORSEL, frames, (c["drops"] if kind == 1 else c["boiled"])[name], 60)
    card = Matrix.Translation(((u0 + 0.16 + 0.24 * 1 + u0 + 0.16 + 0.24 * 2 + 0.52) / 2, v0 + 0.09, 1.744 + 0.235)) @ Matrix.Rotation(math.radians(9), 4, "X")
    corner = lambda a, b: card @ Vector((-a, 0.012, b))
    quad([corner(-0.165, -0.23), corner(0.165, -0.23), corner(0.165, 0.23), corner(-0.165, 0.23)], material("gingerrecipe", image="gingerrecipe.jpg", rough=0.7), "recipe")
    box((0.37, 0.018, 0.50), (0, 0, 0), c["short"], bevel=0.008, name="frame").matrix_world = card


def chandelier(c, place_, seed):
    """Rock sugar grown round a pretzel, with light in it."""
    u, v, z = place_
    tube([(u, v, RIDGE - 0.17), (u, v, z + 0.02)], 0.011, c["liquorice"], smooth_path=False)
    ring = z - 0.42
    for k in range(3):
        a = k / 3 * math.tau
        tube([(u, v, z + 0.02 - 0.55), (u + 0.36 * math.cos(a), v + 0.36 * math.sin(a), ring)], 0.007, c["liquorice"], smooth_path=False)
    torus(0.37, 0.030, (u, v, ring), c["pretzel"], segments=72, sides=16)
    prism = [(0.5 * math.cos(k * math.pi / 3), 0.5 * math.sin(k * math.pi / 3)) for k in range(6)]
    points = [(x * 0.8, y * 0.8, 0.0) for x, y in prism] + [(x, y, 0.55) for x, y in prism] + [(x * 0.92, y * 0.92, 2.1) for x, y in prism] + [(0.08, 0.03, 2.75)]
    faces = [(j * 6 + k, j * 6 + (k + 1) % 6, (j + 1) * 6 + (k + 1) % 6, (j + 1) * 6 + k) for j in range(2) for k in range(6)] + [(12 + k, 12 + (k + 1) % 6, 18) for k in range(6)]
    dice, tones = random.Random(seed), {"rockamber": (1.0, 0.50, 0.14), "rockrose": (1.0, 0.30, 0.42), "rockclear": (1.0, 0.80, 0.56)}
    lots = {name: [] for name in tones}
    for k in range(120):
        a = dice.uniform(0, math.tau)
        t = dice.uniform(-2.7, 0.0) if dice.random() < 0.8 else dice.uniform(0, math.pi)
        way = Vector((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t)))
        at = Vector((u + 0.37 * math.cos(a), v + 0.37 * math.sin(a), ring)) + way * 0.018
        size = dice.uniform(0.016, 0.036) * (1.25 if way.z < -0.5 else 0.8)
        lots[dice.choice(list(lots))].append(upon(at, way + Vector([dice.uniform(-0.3, 0.3) for _ in range(3)]), (size, size, size * dice.uniform(0.8, 1.9))))
    for k in range(60):
        t, a = dice.uniform(-1.57, 0.4), dice.uniform(0, math.tau)
        way = Vector((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t)))
        size = dice.uniform(0.022, 0.045)
        lots[dice.choice(list(lots))].append(upon(Vector((u, v, z - 0.56)) + way * 0.03, way, (size, size, size * dice.uniform(0.9, 1.9))))
    for name, frames in lots.items():
        strewn("rock", (points, faces), frames, material(name, tones[name], 0.08, glow=tones[name], power=1.3), 10, sewn=False)


def witchery(c):
    """The things that are not for eating, and what they are for."""
    u = OVEN["u"]
    prop("broom", (0.98, -3.72, 0.0), tall=1.50, turn=20, tilt=(9, 0), ratio=0.6)
    prop("hat", (u - 0.76, -3.52, 1.997), wide=0.40, turn=30, ratio=0.5)
    prop("cage", (6.92, -3.38, 0.0), tall=1.02, ratio=0.6)
    collider(6.62, -3.70, 7.24, -3.06)
    tube([(6.86, -3.44, 0.075), (7.00, -3.32, 0.075)], 0.014, c["short"], smooth_path=False)
    for x, y in ((6.855, -3.425), (6.845, -3.448), (7.005, -3.305), (7.015, -3.328)):
        sphere(0.020, (x, y, 0.075), c["short"], segments=16)
    dice = random.Random(40)
    cube = ([(x, y, z) for z in (0, 0.8) for x, y in ((-0.5, -0.45), (0.5, -0.38), (0.42, 0.5), (-0.4, 0.42))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    crumbs = []
    for k in range(120):
        s = k / 150 * 7.0 + dice.uniform(-0.1, 0.1)
        side = 0.72 + 0.10 * math.sin(s * 1.7) + dice.gauss(0, 0.05)
        if 0.3 < s < 7.3:
            crumbs.append(upon((s, side, -0.001), UP, [dice.uniform(0.006, 0.021) for _ in range(3)]))
    strewn("crumbs", cube, crumbs, c["sponge"], 20, sewn=False)
    collider(0.80, -4.1, 1.16, -3.5)


def tray(c):
    """What is in the oven, one of whom will not stay there."""
    u, v, z = OVEN["u"], OVEN["face"] - 0.36, OVEN["sill"] - 0.005
    span(u - 0.42, v - 0.36, z - 0.03, u + 0.42, OVEN["face"] - 0.02, z, c["liquorice"], bevel=0.004)
    man = prop("man", (u, v + 0.02, z + 0.012), tall=None, wide=0.26, ratio=1.0)
    low, high = extent(man)
    print("@@ man", [m.name for o in man for m in o.data.materials], low, high)
    return single(man, "loose_gingerman", (u, v + 0.02, z + 0.012))


def big_sweets(c):
    """Beside the garden door: a lollipop that turns, and a jar's worth of canes in a cup of chocolate."""
    at = Vector((7.10, -1.14, 0))
    lathe([(0, 0), (0.17, 0), (0.18, 0.03), (0.15, 0.16), (0.13, 0.19), (0, 0.19)], at, c["darkchoc"], segments=44)
    cylinder(0.020, 1.30, at + UP * 0.82, material("paperstick", (0.86, 0.83, 0.77), 0.7), segments=16)
    disc = lolly_disc(0.27, 2, 0.16)
    disc.matrix_world = Matrix.Translation(at + UP * 1.62) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    collider(at.x - 0.15, at.y - 0.15, at.x + 0.15, at.y + 0.15)
    spin = join_leaf([disc], "loose_lolly", at + UP * 1.62)
    pot = Vector((7.14, 1.14, 0))
    lathe([(0, 0), (0.15, 0), (0.17, 0.02), (0.20, 0.44), (0.21, 0.46), (0.185, 0.46), (0.17, 0.40), (0, 0.40)], pot, c["wafer"], segments=48)
    border(c, [pot + Vector((0.20 * math.cos(a), 0.20 * math.sin(a), 0.45)) for a in np.linspace(0, math.tau, 25)[:-1]], 0.055, lambda p: Vector((p.x - pot.x, p.y - pot.y, 0)), closed=True)
    for k, (x, y, tall, lean) in enumerate(((0.0, 0.05, 1.25, 20), (0.06, -0.05, 1.05, 200), (-0.07, -0.02, 0.94, 110), (0.03, 0.09, 0.82, 300))):
        cane(c, pot + Vector((x, y, 0.10)), tall, 0.021, lean, c["mint"] if k % 2 == 0 else c["rosemint"], hook=0.085)
    collider(pot.x - 0.17, pot.y - 0.17, pot.x + 0.17, pot.y + 0.17)
    return spin, at + UP * 1.62


def lay_out(c):
    bed(c), bedside(c), window_seat(c), wardrobe(c), jars(c), witchery(c)
    for k, place_ in enumerate(CHANDELIERS):
        chandelier(c, place_, 77 + k)
    treats = table(c) + fountain(c)
    spin, spun = big_sweets(c)
    man, o = tray(c), OVEN
    hinges = {"door_garden": (FRONT + 0.10, DOORWAY["half"] - 0.012, 0), "door_oven": (o["u"] - o["half"] - 0.03, o["face"] + 0.075, 0)}
    facts = {name: to_world(p) for name, p in hinges.items()}
    facts |= {"treats": [{"kind": kind, "name": piece.name, "at": to_world(p)} for kind, piece, p in treats], "lolly": to_world(spun), "fountain": to_world((*FOUNTAIN, 1.0))}
    return [inner_leaf(c), garden_door(c), oven_door(c), spin, man, *(piece for _, piece, _ in treats)], facts
