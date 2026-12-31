"""Inside the lighthouse: the keeper's room, the stair up the wall and the lamp at the top."""

import bmesh
from corridor_door import join_leaf
from kit import *
from lighthouse_plan import *
from loose import adrift, cloth, hung, let_go, made_since, stay
from trimmings import sheet

FLAME = (1.0, 0.56, 0.22)
flames = []


def stuff():
    return {
        "lime": material("limewash", scan="whitewash", tile=2.4),
        "board": material("wainscot", (0.075, 0.15, 0.155), 0.42),
        "floor": material("keeperfloor", scan="old_wood_floor", tile=1.8, mapping="world"),
        "beam": material("lightbeam", scan="weathered_planks", tile=1.2, mapping="grain"),
        "oak": material("keeperoak", scan="oak_veneer_01", tile=0.9, mapping="grain", bump=0.8),
        "stone": material("stairstone", scan="seaworn_stone_tiles", tile=1.4, mapping="world"),
        "brass": material("shipbrass", (0.74, 0.57, 0.27), 0.27, 0.72),
        "dull": material("oldbrass", (0.5, 0.36, 0.17), 0.42, 1.0),
        "iron": material("stoveblack", (0.028, 0.028, 0.03), 0.5, 0.6),
        "rail": material("railiron", (0.05, 0.06, 0.065), 0.45, 0.5),
        "red": material("lanternred", scan="lampred", tile=0.8, mapping="grain"),
        "white": material("lanternwhite", scan="lampcream", tile=0.8),
        "wool": material("creamwool", scan="knitted_fleece", tile=0.42, bump=1.5),
        "navy": material("navyblanket", scan="navywool", tile=0.5),
        "linen": material("keeperlinen", scan="rough_linen", tile=0.6),
        "curtain": material("bedcurtain", scan="oxblood", tile=0.7),
        "leather": material("clubleather", scan="brown_leather", tile=0.8, bump=0.9),
        "chimney": material("glass_lantern", (0.95, 0.96, 0.95), 0.04, alpha=0.14),
        "glass": material("glass_storm", (0.8, 0.9, 0.95), 0.04, alpha=0.12),
        "paper": material("logpaper", (0.62, 0.54, 0.38), 0.9),
        "ember": material("embers", (0.9, 0.2, 0.03), 0.8, glow=(1.0, 0.27, 0.045), power=3),
        "rope": material("hemprope", scan="hessian_230", tile=0.25),
        "enamel": material("enamelware", (0.7, 0.72, 0.7), 0.22, coat=0.6),
        "cask": material("caskoak", scan="weathered_planks", tile=0.9),
        "navyboard": material("chestpaint", (0.035, 0.075, 0.10), 0.5),
        "ebony": material("ebony", (0.02, 0.016, 0.013), 0.35),
        "blue": material("enamelrim", (0.03, 0.07, 0.2), 0.3),
    }


def ring(r, a0, a1, z0, z1, mat, inward=True, step=3.0, tile=1.6, r1=None, name="ring"):
    """A curved strip of wall, seen from inside if `inward`. `r1` is its radius at the top."""
    count, r1 = max(1, math.ceil(abs(a1 - a0) / step)), r if r1 is None else r1
    points, uvs = [], []
    for k in range(count + 1):
        a = a0 + (a1 - a0) * k / count
        for radius, z in ((r, z0), (r1, z1)):
            points.append(polar(radius, a, z)), uvs.append((math.radians(a) * r / tile, z / tile))
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) if inward else (2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(count)]
    return mesh_object(name, points, faces, uvs, mat)


def slab(r0, r1, a0, a1, z0, z1, mat, step=4.0, tile=1.0, name="slab", ends=True, under=True):
    """A piece of a floor, a tread or a shelf that follows the wall."""
    count = max(1, math.ceil(abs(a1 - a0) / step))
    points, uvs, faces = [], [], []

    def quads(rows, uv):
        base = len(points)
        for row, marks in zip(rows, uv):
            points.extend(row), uvs.extend(marks)
        for k in range(len(rows) - 1):
            faces.append((base + 2 * k, base + 2 * k + 2, base + 2 * k + 3, base + 2 * k + 1))
    turn = [a0 + (a1 - a0) * k / count for k in range(count + 1)]
    flat = lambda r, a: (r * math.cos(math.radians(a)) / tile, r * math.sin(math.radians(a)) / tile)
    quads([(polar(r1, a, z1), polar(r0, a, z1)) for a in turn], [(flat(r1, a), flat(r0, a)) for a in turn])
    if under:
        quads([(polar(r0, a, z0), polar(r1, a, z0)) for a in turn], [(flat(r0, a), flat(r1, a)) for a in turn])
    for r, flip in ((r0, True), (r1, False)):
        if r < 0.02:
            continue
        along = lambda a, z, r=r: (math.radians(a) * r / tile, z / tile)
        quads([(polar(r, a, z1 if flip else z0), polar(r, a, z0 if flip else z1)) for a in turn], [(along(a, z1 if flip else z0), along(a, z0 if flip else z1)) for a in turn])
    if ends:
        for a, flip in ((a0, False), (a1, True)):
            row = [polar(r0, a, z0), polar(r1, a, z0), polar(r1, a, z1), polar(r0, a, z1)]
            base = len(points)
            points.extend(row), uvs.extend([(r0 / tile, z0 / tile), (r1 / tile, z0 / tile), (r1 / tile, z1 / tile), (r0 / tile, z1 / tile)])
            faces.append((base + 3, base + 2, base + 1, base) if flip else (base, base + 1, base + 2, base + 3))
    return mesh_object(name, points, faces, uvs, mat, 40)


def walls(c):
    gap = math.degrees(math.asin(DOORWAY["half"] / INNER))
    openings = [(0.0, gap, 0.0, DOORWAY["tall"]), (180.0, gap, 0.0, DOORWAY["tall"]), *WINDOWS]
    turns = sorted({-180.0 + gap, 180.0 - gap, *[a + s * h for a, h, _, _ in openings[:1] + openings[2:] for s in (-1, 1)]})
    turns = [-180.0, *turns, 180.0]
    levels = sorted({0.0, 1.05, STORE - 0.22, STORE, LANTERN - 0.24, LANTERN, *[z for o in openings for z in o[2:]]})
    for a0, a1 in zip(turns, turns[1:]):
        for z0, z1 in zip(levels, levels[1:]):
            middle, height = (a0 + a1) / 2, (z0 + z1) / 2
            if any((abs(middle - a) < h or abs(abs(middle) - 180) < h and a == 180) and low < height < high for a, h, low, high in openings):
                continue
            ring(INNER, a0, a1, z0, z1, c["lime"], tile=2.4, name="wall")
    for a, h, low, high in WINDOWS:
        window(a, h, low, high, c)
    half, tall = DOORWAY["half"], DOORWAY["tall"]
    chord = CENTRE - math.sqrt(INNER**2 - half**2)
    for u0, u1, side in ((-0.02, chord + 0.012, -1), (2 * CENTRE - chord - 0.012, DOORWAY["out"] + 0.3, 1)):
        for s in (-1, 1):
            span(u0, s * half, 0, u1, s * (half + 0.05), tall + 0.05, c["lime"], bevel=0)
        span(u0, -half, tall, u1, half, tall + 0.05, c["lime"], bevel=0)
        span(u0, -half, -0.06, u1, half, 0.0, c["stone"], bevel=0)
    for u, face in ((chord, 1), (2 * CENTRE - chord, -1)):
        for s in (-1, 1):
            span(u - 0.01, s * (half - 0.005), 0, u + face * 0.075, s * (half + 0.12), tall + 0.02, c["oak"], bevel=0.008)
        span(u - 0.01, -half - 0.16, tall, u + face * 0.09, half + 0.16, tall + 0.17, c["oak"], bevel=0.01)


def window(angle, h, low, high, c):
    """A small pane a yard deep in the stone, with an oak lining and a sill to lean on."""
    a, way, side = math.radians(angle), Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0)), Vector((-math.sin(math.radians(angle)), math.cos(math.radians(angle)), 0))
    wide, near, far = INNER * math.sin(math.radians(h)), INNER * math.cos(math.radians(h)) - 0.003, OUTER - 0.32
    centre, narrow = Vector((CENTRE, 0, 0)), wide * 0.8
    spot = lambda r, s, z: centre + way * r + side * s + Vector((0, 0, z))
    lift, drop = 0.10, 0.06
    panels = (((-wide, low), (-wide, high), (-narrow, high - drop), (-narrow, low + lift)), ((wide, high), (wide, low), (narrow, low + lift), (narrow, high - drop)), ((-wide, high), (wide, high), (narrow, high - drop), (-narrow, high - drop)), ((wide, low), (-wide, low), (-narrow, low + lift), (narrow, low + lift)))
    for k, (p, q, r, s) in enumerate(panels):
        corners = [spot(near, *p), spot(near, *q), spot(far, *r), spot(far, *s)]
        uv = [(x / 1.2, y / 1.2) for x, y in ((0, 0), ((corners[1] - corners[0]).length, 0), ((corners[2] - corners[3]).length, far - near), (0, far - near))]
        normal, middle = (corners[1] - corners[0]).cross(corners[3] - corners[0]), sum(corners, Vector()) / 4
        inward = spot((near + far) / 2, 0, (low + high) / 2) - middle
        mesh_object("reveal", corners, [(0, 1, 2, 3) if normal.dot(inward) > 0 else (3, 2, 1, 0)], uv, c["oak"] if k == 3 else c["lime"], 30)
    frame = Matrix(((side.x, 0, way.x, 0), (side.y, 0, way.y, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    at = lambda r, s, z: Matrix.Translation(spot(r, s, z)) @ frame

    def bar(s0, z0, s1, z1, r=far - 0.03, thick=0.05):
        plate([(s0, z0), (s1, z0), (s1, z1), (s0, z1)], thick, at(r, 0, 0), c["oak"], bevel=0.004)
    bottom, top = low + lift, high - drop
    for s in (-1, 1):
        bar(min(s * narrow, s * (narrow - 0.05)), bottom, max(s * narrow, s * (narrow - 0.05)), top)
    bar(-narrow, bottom, narrow, bottom + 0.05), bar(-narrow, top - 0.05, narrow, top)
    bar(-0.012, bottom, 0.012, top, thick=0.03)
    if high - low > 0.7:
        bar(-narrow, (bottom + top) / 2 - 0.012, narrow, (bottom + top) / 2 + 0.012, thick=0.03)
    pane = quad([spot(far - 0.02, -narrow, bottom), spot(far - 0.02, narrow, bottom), spot(far - 0.02, narrow, top), spot(far - 0.02, -narrow, top)], c["glass"], "pane")
    pane["keep_uv"] = True


def wainscot(c):
    """Painted boards round the foot of the wall, wherever nothing stands against it."""
    for a0, a1 in ((10.5, 57), (131, 168), (-158, -170), (-56, -10.5)):
        a0, a1 = min(a0, a1), max(a0, a1)
        count = round((a1 - a0) / 1.9)
        for k in range(count):
            p, q = a0 + (a1 - a0) * k / count + 0.05, a0 + (a1 - a0) * (k + 1) / count - 0.05
            slab(INNER - 0.032, INNER - 0.001, p, q, 0.09, 1.0, c["board"], step=2, under=False, name="board")
        slab(INNER - 0.05, INNER, a0, a1, 0, 0.11, c["board"], name="skirting"), slab(INNER - 0.075, INNER, a0, a1, 1.0, 1.035, c["oak"], name="dado")


def hole(low, high):
    """The part of a turn over which the stair needs open air below a floor `high` up."""
    return STAIR["foot"] - stair_turn(high), STAIR["foot"] - stair_turn(low)


def floors(c):
    slab(0, INNER + 0.02, 0, 360, -0.06, 0.0, c["floor"], tile=1.8, step=3, ends=False, under=False, name="ground")
    for z, room, mat in ((STORE, 2.02, "floor"), (LANTERN, 2.05, "floor")):
        a0, a1 = hole(z - room, z)
        inner = STAIR["inner"] - 0.02
        slab(0, inner, 0, 360, z - 0.05, z, c[mat], tile=1.8, step=3, ends=False, name="boards")
        slab(inner, INNER + 0.02, a1, a0 + 360, z - 0.05, z, c[mat], tile=1.8, step=3, name="boards")
        for k in range(-3, 4):
            v = k * 0.86
            reach = math.sqrt(max((INNER + 0.02) ** 2 - (abs(v) + 0.07) ** 2, 0)) + 0.12
            pieces = [(-reach, reach)]
            clear = []
            for lo, hi in pieces:
                steps = 160
                run = None
                for i in range(steps + 1):
                    x = lo + (hi - lo) * i / steps
                    r, a = math.hypot(x, v), math.degrees(math.atan2(v, x))
                    turned = (a - a0) % 360
                    open_ = r > inner - 0.09 and turned < (a1 - a0) + 3 or r > inner - 0.09 and turned > 357
                    if not open_ and run is None:
                        run = x
                    if (open_ or i == steps) and run is not None:
                        clear.append((run, x)), (run := None)
            for lo, hi in clear:
                if hi - lo > 0.25:
                    span(CENTRE + lo, v - 0.065, z - 0.21, CENTRE + hi, v + 0.065, z - 0.05, c["beam"], bevel=0.012)
        torus_ = [polar(inner, a, z - 0.115) for a in [a0 + (a1 - a0) * k / 24 for k in range(25)]]
        for p, q in zip(torus_, torus_[1:]):
            p, q = Vector(p), Vector(q)
            box(((q - p).length + 0.012, 0.05, 0.19), (p + q) / 2, c["beam"], rot=(0, 0, math.degrees(math.atan2(q.y - p.y, q.x - p.x))), bevel=0.004)


def stair(c):
    r0 = STAIR["inner"]
    for start, end, z in treads():
        a1, a0 = STAIR["foot"] - start, STAIR["foot"] - end
        slab(r0, INNER + 0.01, a0 - 1.0, a1, max(z - 0.24, 0), z, c["stone"], step=2.7, tile=1.4, name="tread")
        slab(r0 - 0.02, INNER, a1 - 1.2, a1 + 0.35, z - 0.032, z + 0.004, c["oak"], step=2, name="nosing")
    path = lambda turned, lift, r=r0 + 0.05: Vector(polar(r, STAIR["foot"] - turned, stair_slope(turned) + 0.11 + lift))
    for start, end in ((3, LANDING[0]), (LANDING[1], STAIR["sweep"] - 2)):
        turns = [start + (end - start) * k / round((end - start) / 6) for k in range(round((end - start) / 6) + 1)]
        tube([path(t, 0.93) for t in turns], 0.024, c["oak"], resolution=5, step=2, name="handrail")
        tube([path(t, 0.12) for t in turns], 0.009, c["rail"], resolution=3, step=2)
    for turned in LANDING:
        post = path(turned, 0)
        base = stair_height(turned - 1) if turned == LANDING[0] else stair_height(turned + 1)
        cylinder(0.035, post.z + 0.98 - base, Vector((post.x, post.y, (post.z + 0.98 + base) / 2)), c["oak"], segments=24), sphere(0.048, post + Vector((0, 0, 1.01)), c["brass"], segments=24)
    for start, end, z in treads():
        for part in (0.3, 0.8) if z != STORE else ():
            turned = start + (end - start) * part
            tube([path(turned, -0.05), path(turned, 0.92)], 0.0075, c["rail"], smooth_path=False, resolution=2)
    foot = Vector(polar(r0 + 0.03, STAIR["foot"] + 0.5, 0))
    cylinder(0.045, 1.08, foot + Vector((0, 0, 0.54)), c["oak"], segments=24), sphere(0.062, foot + Vector((0, 0, 1.12)), c["brass"], segments=28)
    for z in (STORE, LANTERN):
        a0, a1 = hole(z - 2.02, z)
        clear = LANDING[1] - LANDING[0] if z == STORE else 8
        ring_ = [Vector(polar(r0 - 0.1, a, z)) for a in [a0 + clear + (a1 - a0 - clear) * k / 14 for k in range(15)]]
        for lift, r in ((0.95, 0.02), (0.5, 0.008)):
            tube([p + Vector((0, 0, lift)) for p in ring_], r, c["oak"] if lift > 0.9 else c["rail"], resolution=4, step=2)
        for p in ring_[::2]:
            tube([p, p + Vector((0, 0, 0.95))], 0.011, c["rail"], smooth_path=False, resolution=3)
        end = [Vector(polar(r, a1 + 0.6, z)) for r in (r0 - 0.1, INNER)]
        for lift, r in ((0.95, 0.02), (0.5, 0.008)):
            tube([p + Vector((0, 0, lift)) for p in end], r, c["oak"] if lift > 0.9 else c["rail"], smooth_path=False, resolution=4)
        tube([end[0], end[0] + Vector((0, 0, 0.95))], 0.011, c["rail"], smooth_path=False, resolution=3)


def under_stair(c):
    """Cupboards and shelves built in where the stair is still too low to walk beneath."""
    a0, a1 = STAIR["foot"] - 98, STAIR["foot"] - 14
    r, count = STAIR["inner"] + 0.06, 6
    width = (a1 - a0) / count
    height = lambda a: max(stair_slope(STAIR["foot"] - a) - 0.07, 0.1)
    for k in range(count):
        p, q = a1 - width * k, a1 - width * (k + 1)
        low, high = height(p), height(q)
        shelf = k in (3, 4)
        strips = 6
        for i in range(strips):
            s, t = p + (q - p) * i / strips, p + (q - p) * (i + 1) / strips
            top = min(height(s), height(t))
            if not shelf:
                slab(r, r + 0.03, t + 0.06, s - 0.06, 0.08, top, c["board"], step=2, under=False, name="cupboard")
            elif i == 0:
                slab(r + 0.55, r + 0.57, q, p, 0.0, low, c["board"], step=2, under=False, name="shelfback")
        slab(r - 0.012, r + (0.6 if shelf else 0.05), p - 0.55, p + 0.55, 0, low + 0.02, c["oak"], name="stile")
        slab(r - 0.02, r + 0.05, q, p, 0, 0.09, c["oak"], name="plinth")
        if shelf:
            for z in (0.09, 0.62, 1.12):
                if z < low - 0.2:
                    slab(r - 0.01, r + 0.57, q + 0.5, p - 0.5, z - 0.025, z, c["oak"], tile=0.8, name="shelf")
                    contents((p + q) / 2, r + 0.17, z, min(low - z - 0.05, 0.45), k, c)
        elif low > 0.6:
            knob = polar(r - 0.018, q + 2.0, low * 0.55)
            sphere(0.02, knob, c["brass"], segments=18)
    slab(r - 0.012, r + 0.6, a0 - 0.55, a0 + 0.55, 0, height(a0) + 0.02, c["oak"], name="stile")


SPINES = [(0.2, 0.03, 0.03), (0.04, 0.09, 0.08), (0.03, 0.05, 0.12), (0.24, 0.14, 0.05), (0.3, 0.24, 0.14), (0.07, 0.05, 0.04)]


def books(angle, r, z, tall, count, seed, c, free=()):
    """Books upright on a curved shelf, spines to the room. Those numbered in `free` are not wedged in."""
    pick, a = random.Random(seed), angle
    for k in range(count):
        thick, high, deep = pick.uniform(0.022, 0.05), min(pick.uniform(0.19, 0.27), tall - 0.02), pick.uniform(0.13, 0.17)
        a += math.degrees(thick / r) / 2
        way, before = math.degrees(math.radians(a)), set(bpy.data.objects)
        spot = Vector(polar(r + deep / 2, a, z + high / 2))
        lean = pick.choice((0, 0, 0, 5)) if k == count - 1 else 0
        box((deep, thick - 0.001, high), spot, material(f"spine{pick.randrange(6)}", SPINES[pick.randrange(6)], 0.62), rot=(lean, 0, way), bevel=0.003)
        box((deep - 0.004, thick - 0.008, high - 0.008), spot + Vector((math.cos(math.radians(way)), math.sin(math.radians(way)), 0)) * 0.004, c["paper"], rot=(lean, 0, way), bevel=0)
        for band in (0.2, 0.8):
            box((0.002, thick - 0.002, 0.004), Vector(polar(r - 0.0005, a, z + high * band)), c["dull"], rot=(lean, 0, way), bevel=0)
        if k in free:
            let_go(f"book{seed}_{k}", [made_since(before)], mass=0.7, floats=0.9)
        elif free:
            stay(made_since(before))
        a += math.degrees(thick / r) / 2 + 0.02
    return a


def contents(middle, r, z, tall, bay, c):
    left = middle - 5.6
    if bay == 3 and z < 0.3 or bay == 4 and 0.5 < z < 1.0:
        books(left, r, z, tall, 11, bay * 7 + round(z * 10), c, free=(1, 2, 4, 5, 7, 9))
    elif z < 0.3:
        for k, turn in enumerate((-3.4, 1.2)):
            jug = Vector(polar(r + 0.13, middle + turn, z))
            vessel = lathe([(0, 0), (0.07, 0), (0.095, 0.03), (0.1, 0.12), (0.07, 0.2), (0.045, 0.24), (0.05, 0.27), (0.042, 0.27), (0.03, 0.23), (0, 0.22)], jug, material(f"stoneware{k}", ((0.33, 0.22, 0.13), (0.42, 0.38, 0.3))[k], 0.35, coat=0.4), segments=40)
            let_go(f"jug{k}", [[vessel]], mass=1.6, floats=0.95)
    elif bay == 3:
        before = set(bpy.data.objects)
        ship_in_bottle(Vector(polar(r + 0.12, middle, z)), middle, c)
        stay(made_since(before))
    else:
        for k in range(3):
            tin = Vector(polar(r + 0.1, middle - 4 + 3.8 * k, z))
            stay([cylinder(0.05, 0.13, tin + Vector((0, 0, 0.065)), material(f"teatin{k}", ((0.05, 0.13, 0.12), (0.3, 0.05, 0.04), (0.42, 0.3, 0.1))[k], 0.35, 0.3), segments=36)]), cylinder(0.0515, 0.022, tin + Vector((0, 0, 0.128)), c["dull"], segments=36)


def ship_in_bottle(at, angle, c):
    turn = math.radians(angle + 90)
    along = Vector((math.cos(turn), math.sin(turn), 0))
    body = lathe([(0, 0), (0.07, 0), (0.08, 0.01), (0.082, 0.23), (0.06, 0.27), (0.022, 0.29), (0.02, 0.35), (0.024, 0.352), (0.024, 0.362), (0.016, 0.362)], (0, 0, 0), c["chimney"], segments=48, name="bottle")
    body.matrix_world = Matrix.LocRotScale(at + Vector((0, 0, 0.1)) - along * 0.17, along.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    cylinder(0.018, 0.03, at + Vector((0, 0, 0.1)) + along * 0.195, material("cork", (0.4, 0.25, 0.13), 0.9), rot=(0, 90, math.degrees(turn)), segments=20)
    ship = scanned("ship_pinnace", (0, 0, 0), ratio=0.12)
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(k) for o in ship for k in o.bound_box]
    low = Vector([min(p[i] for p in corners) for i in range(3)])
    high = Vector([max(p[i] for p in corners) for i in range(3)])
    scale = 0.118 / (high.z - low.z)
    move = Matrix.Translation(at + Vector((0, 0, 0.042)) - along * 0.05) @ Matrix.Rotation(turn - math.pi / 2, 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)))
    for obj in ship:
        obj.matrix_world = move @ obj.matrix_world
        obj["probe"] = True
    waves = cushion((0.2, 0.1, 0.03), at + Vector((0, 0, 0.044)) - along * 0.06, material("bottlesea", (0.02, 0.09, 0.12), 0.25), rot=(0, 0, math.degrees(turn)), puff=0.5, wrinkle=0.02, seed=3)
    for s in (-0.11, 0.07):
        box((0.022, 0.13, 0.045), at + along * s + Vector((0, 0, 0.02)), c["oak"], rot=(0, 0, math.degrees(turn)), bevel=0.004)


def oil_lamp(at, c, power, size=1.0, hang=None, group="lamps"):
    """A storm lantern: brass font, cage and chimney, with a flame's light in it."""
    at = Vector(at)
    put = lambda profile, mat, name="lamp": lathe([(r * size, z * size) for r, z in profile], at, mat, segments=32, name=name)
    parts = [put([(0, 0), (0.075, 0), (0.08, 0.008), (0.08, 0.05), (0.06, 0.066), (0.03, 0.072), (0.03, 0.088), (0.042, 0.092), (0.042, 0.1), (0, 0.1)], c["brass"]), put([(0.04, 0.1), (0.057, 0.13), (0.06, 0.17), (0.05, 0.22), (0.038, 0.25)], c["chimney"], "chimney"), put([(0.036, 0.248), (0.055, 0.25), (0.056, 0.262), (0.04, 0.28), (0.04, 0.3), (0.062, 0.305), (0.03, 0.335), (0, 0.338)], c["brass"])]
    for side in (-1, 1):
        parts.append(tube([at + Vector(p) * size for p in ((side * 0.074, 0, 0.05), (side * 0.092, 0, 0.07), (side * 0.092, 0, 0.27), (side * 0.055, 0, 0.29))], 0.006 * size, c["brass"], resolution=3))
    parts.append(tube([at + Vector(p) * size for p in ((-0.092, 0, 0.26), (-0.08, 0, 0.38), (0, 0, 0.43), (0.08, 0, 0.38), (0.092, 0, 0.26))], 0.0035 * size, c["brass"], resolution=3))
    if hang is None:
        flames.append(at + Vector((0, 0, 0.115 * size)))
    light("POINT", at + Vector((0, 0, 0.16 * size)), power * 2.0, FLAME, 0.04, group=group)
    return parts


def box_bed(c):
    """A bed built into a cupboard against the curve of the wall, with curtains, a porthole and a shelf of books."""
    u0, u1, front, back, level = 2.93, 5.07, 1.80, 3.08, 0.62
    collider(u0 - 0.05, front - 0.06, u1 + 0.05, back, "keeper")
    for u in (u0, u1):
        inside = math.sqrt(INNER**2 - (u - CENTRE) ** 2) - 0.02
        span(u - 0.025, front, 0, u + 0.025, inside, 2.36, c["oak"], bevel=0.006)
        face = u - 0.03 if u == u0 else u + 0.03
        for low, high in ((0.12, 1.0), (1.1, 2.26)):
            span(min(face, u), front + 0.12, low, max(face, u), inside - 0.12, high, c["board"], bevel=0.004)
        span(u - 0.05, front - 0.035, 0, u + 0.05, front + 0.05, 2.4, c["oak"], bevel=0.01)
    span(u0 - 0.09, front - 0.055, 2.36, u1 + 0.09, front + 0.07, 2.52, c["oak"], bevel=0.012)
    span(u0 - 0.13, front - 0.09, 2.52, u1 + 0.13, front + 0.09, 2.56, c["oak"], bevel=0.012)
    outline = [(u0, front), (u1, front)] + [polar(INNER + 0.01, a)[:2] for a in range(72, 109, 3)]
    plate(outline, 0.03, Matrix.Translation((0, 0, 2.37)), c["board"], bevel=0)
    span(u0, front - 0.012, 0.0, u1, front + 0.03, level - 0.12, c["oak"], bevel=0.006)
    for k in range(3):
        a = u0 + 0.05 + (u1 - u0 - 0.1) * k / 3
        b = a + (u1 - u0 - 0.1) / 3
        span(a + 0.025, front - 0.03, 0.1, b - 0.025, front - 0.008, level - 0.18, c["board"], bevel=0.006)
        sphere(0.017, ((a + b) / 2, front - 0.042, 0.32), c["brass"], segments=18)
    in0, in1 = u0 + 0.03, u1 - 0.03
    bed_line = [(in0, front + 0.02), (in1, front + 0.02)] + [polar(INNER - 0.012, a)[:2] for a in range(73, 108, 2)]
    plate(bed_line, 0.03, Matrix.Translation((0, 0, level - 0.13)), c["oak"], bevel=0)
    middle, deep = (in0 + in1) / 2, back - front - 0.03
    cushion((in1 - in0, deep, 0.22), (middle, front + 0.03 + deep / 2, level), c["linen"], puff=0.16, wrinkle=0.006, resolution=34, seed=2)
    top = level + 0.108
    for k, (v, tilt) in enumerate(((front + 0.355, 3), (front + 0.915, -2))):
        let_go(f"pillow{k}", [[pillow((0.42, 0.52, 0.16), (in0 + 0.235, v, top + 0.045), c["linen"], rot=(0, 3, tilt), under=0.3, seed=40 + k)]], mass=1.2, floats=1.35)
    before = set(bpy.data.objects)
    pillow((0.36, 0.36, 0.13), (in0 + 0.53, front + 0.37, top + 0.104), c["navy"], rot=(0, 29, 7), seed=45, piped=True)
    let_go("bedcushion", [made_since(before)], mass=0.8, floats=1.4)

    def cover(s, t, lift=0.0, start=0.8, end=in1 - 0.015, over=0.27):
        u, w = in0 + start + (end - in0 - start) * s, t * (deep + over)
        hangs = max(over - w, 0) / over
        v = front + 0.035 + max(w - over, 0)
        soft = 0.014 * noise.noise(Vector((u * 2.7, w * 2.4, 1))) + 0.007 * noise.noise(Vector((u * 7, w * 6, 4)))
        round_ = min(max(w - over, 0) / 0.09, 1)
        z = top + 0.05 * round_**0.5 + soft * round_ - over * hangs
        return Vector((u, v - (0.045 + 0.012 * math.sin(u * 8.5) + 1.3 * lift) * min(hangs * 5, 1) ** 0.6, z + lift))
    blanket = sheet(cover, 90, 80, (1.45, 1.4), c["navy"], 0.02, "blanket")
    turndown = sheet(lambda s, t: cover(s * 0.13, 0.17 + 0.83 * t, 0.018), 14, 70, (0.4, 1.7), c["linen"], 0.008, "turndown")
    cloth("blanket", [blanket, turndown], cover, 15, 17, thick=0.014)
    folded_back = lambda s, t: cover(s, t, 0.022, start=1.36, over=0.36)
    cloth("bedthrow", [sheet(folded_back, 60, 80, (1.5, 2.6), c["wool"], 0.026, "throw")], folded_back, 9, 18, thick=0.018)
    rod = 2.27
    tube([(u0 + 0.03, front + 0.045, rod), (u1 - 0.03, front + 0.045, rod)], 0.009, c["brass"], smooth_path=False)
    for out, into in ((u0 + 0.06, u0 + 0.44), (u1 - 0.06, u1 - 0.36)):
        def fall(s, t, out=out, into=into):
            z = rod + 0.015 - (rod - 0.752) * t
            pinch = math.exp(-(((z - 1.2) / 0.34) ** 2)) * 0.52
            return Vector((out + (into - out) * (1 - pinch) * s, front + 0.045 + (0.026 * (0.6 + 0.5 * t)) * math.sin(s * math.tau * 6 + 0.8 * math.sin(t * 5 + out)), z))
        sheet(fall, 84, 46, (0.9, 2.3), c["curtain"], 0.004, "curtain")
        tie = Vector(((out * 0.76 + into * 0.24), front + 0.045, 1.2))
        torus(0.062, 0.008, tie, c["rope"], segments=30, sides=8).scale.x *= 1.5
    slab(2.86, INNER, 97.5, 107.0, 1.16, 1.185, c["oak"], name="bedshelf"), books(98.2, 3.02, 1.185, 0.3, 7, 91, c)
    oil_lamp(polar(3.03, 105.0, 1.185), c, 16, 0.7)
    slab(2.86, INNER, 74.0, 84.0, 1.16, 1.185, c["oak"], name="bedshelf")
    mug(polar(3.02, 79.0, 1.185), c, 30)


def mug(at, c, turn=0.0):
    at = Vector(at)
    lathe([(0, 0), (0.038, 0), (0.041, 0.004), (0.041, 0.082), (0.038, 0.082), (0.037, 0.008), (0, 0.008)], at, c["enamel"], segments=36, name="mug"), torus(0.0395, 0.0025, at + Vector((0, 0, 0.082)), c["blue"], segments=36, sides=8)
    handle = torus(0.024, 0.0045, (0, 0, 0), c["enamel"], segments=24, sides=8, name="handle")
    a = math.radians(turn)
    handle.matrix_world = Matrix.Translation(at + Vector((0.052 * math.cos(a), 0.052 * math.sin(a), 0.043))) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    cylinder(0.0365, 0.002, at + Vector((0, 0, 0.066)), material("cocoa", (0.09, 0.04, 0.02), 0.3), bevel=0)


def stove(c):
    """A squat iron stove on a slate hearth, its door glowing, a kettle on top and the pipe up through the floors."""
    where, stack = 27, 45
    at, facing = Vector(polar(2.52, where, 0)), Vector((-math.cos(math.radians(where)), -math.sin(math.radians(where)), 0))
    turn = math.degrees(math.atan2(facing.y, facing.x))
    collider(at.x - 0.3, at.y - 0.3, at.x + 0.3, at.y + 0.3, "keeper"), collider(at.x + 0.02, at.y - 0.03, at.x + 0.18, at.y + 0.13, "store")
    slate = material("hearthslate", scan="stone_wall_04", tile=1.3, mapping="world")
    slab(1.92, INNER - 0.03, where - 13, where + 13, 0.0, 0.045, slate, tile=1.0, name="hearth")
    iron, base = c["iron"], at + Vector((0, 0, 0.045))
    put = lambda profile, name="stove", mat=iron: lathe(profile, base, mat, segments=64, name=name)
    put([(0, 0.16), (0.2, 0.16), (0.24, 0.18), (0.245, 0.21), (0.225, 0.23), (0.25, 0.3), (0.262, 0.42), (0.25, 0.54), (0.222, 0.62), (0.245, 0.635), (0.25, 0.665), (0.23, 0.68), (0.06, 0.69), (0, 0.69)])
    for k in range(3):
        a = math.radians(turn + 60 + 120 * k)
        tube([base + Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 0.19)), base + Vector((0.26 * math.cos(a), 0.26 * math.sin(a), 0.1)), base + Vector((0.27 * math.cos(a), 0.27 * math.sin(a), 0.0))], 0.021, iron, resolution=4)
    frame = Matrix(((-facing.y, 0, facing.x, 0), (facing.x, 0, facing.y, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    door = Matrix.Translation(base + facing * 0.262 + Vector((0, 0, 0.42))) @ frame
    plate(rounded(0.27, 0.23, 0.03), 0.03, door, iron, holes=[rounded(0.036, 0.15, 0.014, centre=(x, 0)) for x in (-0.09, -0.045, 0, 0.045, 0.09)], bevel=0.004, name="stovedoor")
    glow = Matrix.Translation(base + facing * 0.252 + Vector((0, 0, 0.42))) @ frame
    plate(rounded(0.23, 0.17, 0.02), 0.004, glow, c["ember"], bevel=0, name="embers")
    knob = base + facing * 0.29 + Vector((-facing.y, facing.x, 0)) * 0.12 + Vector((0, 0, 0.42))
    sphere(0.018, knob, c["brass"], segments=20)
    plate(rounded(0.2, 0.05, 0.01), 0.02, Matrix.Translation(base + facing * 0.247 + Vector((0, 0, 0.255))) @ frame, iron, name="draught")
    pipe_at = base - facing * 0.1
    tube([pipe_at + Vector((0, 0, 0.66)), pipe_at + Vector((0, 0, STORE + 0.2)), pipe_at + Vector((0, 0, STORE + 1.75)), Vector((*polar(INNER + 0.1, where)[:2], STORE + 2.0))], 0.066, iron, smooth_path=False, resolution=7, name="stovepipe")
    for z in (0.9, 1.7, 2.5, STORE - 0.07, STORE + 0.02):
        torus(0.068, 0.007 if z < 2.9 else 0.02, pipe_at + Vector((0, 0, z)), iron, segments=40, sides=8)
    kettle_at = base + facing * 0.09 + Vector((0, 0, 0.69))
    copper, before = material("kettlecopper", (0.72, 0.33, 0.17), 0.26, 1.0), set(bpy.data.objects)
    lathe([(0, 0), (0.095, 0), (0.105, 0.012), (0.108, 0.05), (0.09, 0.1), (0.055, 0.128), (0.04, 0.132), (0.04, 0.138), (0.02, 0.146), (0, 0.147)], kettle_at, copper, segments=56, name="kettle"), sphere(0.011, kettle_at + Vector((0, 0, 0.155)), c["brass"], segments=16)
    side = Vector((-facing.y, facing.x, 0))
    spout = [kettle_at + side * r + Vector((0, 0, z)) for r, z in ((0.09, 0.045), (0.13, 0.065), (0.145, 0.105), (0.17, 0.125))]
    tube(spout, 0.012, copper, resolution=4), tube([kettle_at + side * s + Vector((0, 0, z)) for s, z in ((-0.07, 0.115), (-0.075, 0.2), (0, 0.235), (0.075, 0.2), (0.07, 0.115))], 0.007, c["dull"], resolution=4)
    let_go("kettle", [made_since(before)], mass=1.5, floats=1.1)
    c["ember"]["group"] = "hearth"
    light("AREA", base + facing * 0.31 + Vector((0, 0, 0.42)), 26, (1.0, 0.36, 0.09), 0.22, rot=(90, 0, turn - 90 + 180), size_y=0.16, group="hearth")
    light("POINT", base + facing * 0.48 + Vector((0, 0, 0.3)), 9, (1.0, 0.4, 0.12), 0.1, group="hearth")
    logs = Vector(polar(2.76, stack, 0.0))
    bark = material("logbark", scan="bark_brown_02", tile=0.5)
    ends = material("cutwood", (0.42, 0.27, 0.14), 0.85)
    way = math.radians(stack + 90)
    for row, (count, lift) in enumerate(((3, 0.055), (2, 0.145), (1, 0.232))):
        for k in range(count):
            shift = (k - (count - 1) / 2) * 0.105
            spot = logs + Vector((math.cos(way), math.sin(way), 0)) * shift + Vector((0, 0, lift + 0.045))
            log = [cylinder(0.051 - 0.003 * k, 0.34, spot, bark, rot=(0, 90, stack + 3 * k - 2 * row), segments=18, bevel=0.002), cylinder(0.046 - 0.003 * k, 0.343, spot, ends, rot=(0, 90, stack + 3 * k - 2 * row), segments=18, bevel=0)]
            let_go(f"log{row}_{k}", [log], mass=1.9, floats=1.6)
    slab(2.56, 2.96, stack - 4, stack + 4, 0.0, 0.045, c["oak"], name="logtray")
    return spout[-1]


def armchair(c):
    """A deep leather club chair by the stove, with a knitted throw and a cushion."""
    at, turn = Vector((4.2, -1.05, 0)), 48.0
    spin = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    before = set(bpy.data.objects)
    place_ = lambda parts: [setattr(o, "matrix_world", spin @ o.matrix_world) for o in parts] and parts
    hide = c["leather"]
    for x in (-0.33, 0.33):
        for y in (-0.33, 0.33):
            cylinder(0.02, 0.1, (x, y, 0.05), c["oak"], top=0.028, segments=20)
    cushion((0.82, 0.82, 0.24), (0, 0, 0.22), hide, puff=0.12, wrinkle=0.003, resolution=28, seed=1)
    cushion((0.6, 0.56, 0.17), (0.06, 0, 0.41), hide, puff=0.34, wrinkle=0.008, resolution=30, seed=2)
    groups = [place_(made_since(before))]
    for s in (-1, 1):
        before = set(bpy.data.objects)
        cushion((0.78, 0.16, 0.36), (0.02, s * 0.35, 0.44), hide, puff=0.24, wrinkle=0.005, resolution=26, seed=5 + s), cylinder(0.088, 0.74, (0.02, s * 0.355, 0.6), hide, rot=(0, 90, 0), segments=36, bevel=0.03)
        groups.append(place_(made_since(before)))
    before = set(bpy.data.objects)
    cushion((0.24, 0.72, 0.74), (-0.31, 0, 0.62), hide, rot=(0, -10, 0), puff=0.3, wrinkle=0.006, resolution=32, seed=8)
    groups.append(place_(made_since(before)))
    before = set(bpy.data.objects)
    studs([(0.412, s * 0.355 + 0.07 * math.cos(t), 0.6 + 0.07 * math.sin(t)) for s in (-1, 1) for t in [math.tau * k / 12 for k in range(12)]], (1, 0, 0), 0.006, c["dull"])
    let_go("armchair", groups, trim=place_(made_since(before)), mass=24, floats=1.45)
    before = set(bpy.data.objects)
    pillow((0.4, 0.4, 0.14), (-0.12, 0.02, 0.69), c["navy"], rot=(0, 72, 5), seed=12, piped=True)
    let_go("chaircushion", [place_(made_since(before))], mass=0.8, floats=1.4)

    def throw(s, t):
        y = 0.355 + (s - 0.5) * 0.02 + 0.0
        x = -0.26 + 0.42 * s
        angle = -0.45 * math.pi + 1.9 * math.pi / 2 * 0 + t * 0
        w = (t - 0.42) * 0.86
        if w < -0.1:
            return Vector((x + 0.02 * w, y - 0.1, 0.6 + 0.02 + (w + 0.1) * 0.62 + 0.0))
        if w > 0.1:
            return Vector((x + 0.03 * w, y + 0.105 + 0.012 * math.sin(s * 16), 0.6 - (w - 0.1)))
        bend = (w + 0.1) / 0.2 * math.pi
        return Vector((x, y - 0.105 * math.cos(bend), 0.6 + 0.02 + 0.1 * math.sin(bend) + 0.004 * math.sin(s * 14)))
    cloth("armthrow", place_([sheet(throw, 46, 60, (1.0, 1.9), c["wool"], 0.012, "armthrow")]), lambda s, t: spin @ throw(s, t), 6, 13, thick=0.012)


def table(c):
    """A little table under the seaward window, with the log open where the keeper left it."""
    facing = -26.0
    at = Vector((*polar(2.6, facing)[:2], 0))
    top = 0.735
    before = set(bpy.data.objects)
    board = [cylinder(0.4, 0.032, at + Vector((0, 0, top - 0.016)), c["oak"], segments=72, bevel=0.01), cylinder(0.33, 0.05, at + Vector((0, 0, top - 0.055)), c["oak"], segments=48, bevel=0.01)]
    pillar = lathe([(0, 0.16), (0.07, 0.16), (0.075, 0.2), (0.045, 0.26), (0.036, 0.36), (0.052, 0.45), (0.04, 0.52), (0.034, 0.6), (0.06, 0.66), (0.1, 0.69), (0, 0.69)], at, c["oak"], segments=36)
    for k in range(3):
        a = math.radians(facing + 60 + 120 * k)
        way = Vector((math.cos(a), math.sin(a), 0))
        tube([at + way * 0.03 + Vector((0, 0, 0.24)), at + way * 0.16 + Vector((0, 0, 0.2)), at + way * 0.29 + Vector((0, 0, 0.045)), at + way * 0.36 + Vector((0, 0, 0.022))], 0.022, c["oak"], resolution=4)
    let_go("table", [board, [pillar], [o for o in made_since(before) if o not in (*board, pillar)]], mass=13, floats=1.5)
    lay = lambda along, across, z=0.0: at + Vector((math.cos(math.radians(facing)) * along - math.sin(math.radians(facing)) * across, math.sin(math.radians(facing)) * along + math.cos(math.radians(facing)) * across, top + z))
    let_go("tablelamp", [oil_lamp(lay(0.2, 0.2), c, 22, 0.95, group="hearth")], mass=1.4, floats=0.85)
    before = set(bpy.data.objects)
    for s in (-1, 1):
        def leaf(p, q, s=s):
            x = p * 0.17
            return Vector((0.24 * (q - 0.5), s * x, 0.012 + 0.016 * math.sin(min(p * 3.0, 1) * math.pi / 2) * (1 - 0.6 * p)))
        page = sheet(leaf, 16, 4, (1, 1), material("logbook", image="logbook"), 0.0012, "page")
        page.matrix_world = Matrix.Translation(lay(-0.13, 0.0)) @ Matrix.Rotation(math.radians(facing + 4), 4, "Z")
    cover = box((0.27, 0.37, 0.012), lay(-0.13, 0.0, 0.007), material("logcover", (0.03, 0.06, 0.1), 0.6), rot=(0, 0, facing + 4), bevel=0.003)
    let_go("logbook", [made_since(before)], mass=1.1, floats=1.12)
    before = set(bpy.data.objects)
    pen = lay(-0.17, -0.25, 0.006)
    cylinder(0.0045, 0.15, pen, c["oak"], rot=(0, 90, facing + 55), segments=12), cylinder(0.0025, 0.022, pen + Vector((0.083 * math.cos(math.radians(facing + 55)), 0.083 * math.sin(math.radians(facing + 55)), 0)), c["brass"], rot=(0, 90, facing + 55), segments=10)
    let_go("pen", [made_since(before)], mass=0.03, floats=1.4)
    before = set(bpy.data.objects)
    mug(lay(0.06, -0.24), c, 200)
    let_go("mug", [made_since(before)], mass=0.35, floats=0.7)
    before = set(bpy.data.objects)
    dividers = lay(0.24, -0.07, 0.004)
    for s in (-1, 1):
        tube([dividers, dividers + Vector((0.05, s * 0.018, 0)), dividers + Vector((0.1, s * 0.026, 0))], 0.0028, c["brass"], resolution=3)
    let_go("dividers", [made_since(before)], mass=0.12, floats=0.3)
    before = set(bpy.data.objects)
    stool = Vector((*polar(2.0, -22)[:2], 0))
    cylinder(0.17, 0.035, stool + Vector((0, 0, 0.45)), c["oak"], segments=48, bevel=0.012), cushion((0.3, 0.3, 0.05), stool + Vector((0, 0, 0.485)), c["navy"], puff=0.4, wrinkle=0.004, seed=77)
    seat, before = made_since(before), set(bpy.data.objects)
    for k in range(3):
        a = math.radians(20 + 120 * k)
        tube([stool + Vector((0.1 * math.cos(a), 0.1 * math.sin(a), 0.44)), stool + Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 0.0))], 0.016, c["oak"], smooth_path=False)
    let_go("stool", [seat, made_since(before)], mass=3.2, floats=1.6)


def dial(angle, z, radius, face, c):
    """A brass-cased instrument screwed to the wall."""
    way = Vector((-math.cos(math.radians(angle)), -math.sin(math.radians(angle)), 0))
    at = Vector(polar(INNER - 0.002, angle, z))
    body = lathe([(0, 0), (radius * 1.22, 0), (radius * 1.24, 0.012), (radius * 1.1, 0.03), (radius * 1.08, 0.06), (radius * 0.97, 0.068), (radius * 0.95, 0.055), (0, 0.055)], (0, 0, 0), c["brass"], segments=64, name="case")
    body.matrix_world = Matrix.LocRotScale(at, way.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    side, r = Vector((0, 0, 1)).cross(way), radius * 0.96
    turns = [math.tau * k / 48 for k in range(48)]
    mesh_object("face", [at + way * 0.0562 + side * (r * math.cos(t)) + Vector((0, 0, r * math.sin(t))) for t in turns], [tuple(range(48))], [(0.5 + 0.485 * math.cos(t), 0.5 + 0.485 * math.sin(t)) for t in turns], material(face, rough=0.5, image=face))


def wall_things(c):
    """What hangs between the bed and the door to the hotel, and beside the seaward windows."""
    dial(-16.0, 1.72, 0.095, "shipclock", c), dial(15.5, 1.66, 0.085, "barometer", c)
    peg = 1.72
    slab(INNER - 0.03, INNER, 131, 167, peg - 0.06, peg + 0.05, c["oak"], name="pegrail")
    for a in (135, 142, 149, 156, 163):
        p = Vector(polar(INNER - 0.03, a, peg))
        q = Vector(polar(INNER - 0.12, a, peg + 0.03))
        tube([p, q], 0.01, c["brass"], smooth_path=False, resolution=4), sphere(0.015, q, c["brass"], segments=16)
    oilskin(142, peg, c), oilskin(149.5, peg, c, 0.93)
    ring_at = Vector(polar(INNER - 0.07, 160.5, 1.36))
    way = Vector((-math.cos(math.radians(160.5)), -math.sin(math.radians(160.5)), 0))
    before = set(bpy.data.objects)
    buoy = torus(0.235, 0.058, (0, 0, 0), c["white"], segments=72, sides=20, name="buoy")
    buoy.matrix_world = Matrix.LocRotScale(ring_at, way.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    for k in range(4):
        band = torus(0.235, 0.0605, (0, 0, 0), c["red"], segments=14, sides=20, sweep=28, name="buoyband")
        band.matrix_world = Matrix.LocRotScale(ring_at, way.to_track_quat("Z", "Y"), Vector((1, 1, 1))) @ Matrix.Rotation(math.radians(31 + 90 * k), 4, "Z")
    let_go("lifebuoy", [made_since(before)], mass=2.6, floats=2.6)
    boots = Vector((*polar(2.98, 141)[:2], 0))
    rubber = material("wellington", (0.035, 0.05, 0.035), 0.3, coat=0.3)
    for k, (a, spin) in enumerate(((136.5, 6), (140.5, -4), (147, 10), (150.6, -2))):
        before = set(bpy.data.objects)
        wellington(Vector((*polar(3.03, a)[:2], 0)), a + 180 + spin, rubber, 1.0 if k < 2 else 0.92)
        let_go(f"boot{k}", [made_since(before)], mass=1.0, floats=1.06)
    slab(2.82, INNER - 0.04, 133, 154, 0.0, 0.012, material("drymat", scan="hessian_230", tile=0.4), name="mat")


def oilskin(angle, peg, c, size=1.0):
    """A yellow oilskin hung by its collar, with its sou'wester over the same peg."""
    yellow = material("oilskin", (0.62, 0.33, 0.02), 0.34, coat=0.5)
    out = Vector((-math.cos(math.radians(angle)), -math.sin(math.radians(angle)), 0))
    side = Vector((0, 0, 1)).cross(out)
    hook = Vector(polar(INNER - 0.05, angle, peg + 0.0))

    before = set(bpy.data.objects)

    def coat(s, t):
        a = math.tau * s
        fall = t**0.8
        wide = (0.05 + 0.135 * min(t * 5.5, 1) ** 0.7 + 0.055 * t) * size
        deep = (0.03 + 0.045 * min(t * 5, 1) + 0.02 * t) * size
        crease = 0.016 * min(t * 3, 1) * math.sin(a * 7 + 2 * math.sin(t * 6 + angle)) + 0.008 * math.sin(a * 13 + t * 9)
        return hook + side * ((wide + crease) * math.cos(a)) + out * (0.045 + (deep + crease * 0.7) * math.sin(a) * (1 if math.sin(a) > 0 else 0.35)) + Vector((0, 0, 0.0 - 1.06 * size * fall))
    sheet(coat, 90, 60, (1.2, 1.4), yellow, 0.004, "oilskin")
    for s in (-1, 1):
        def sleeve(p, q, s=s):
            a, r = math.tau * p, (0.062 - 0.012 * q) * size
            drop = q * 0.6 * size
            return hook + side * (s * (0.15 + 0.075 * min(q * 3, 1)) * size + r * math.cos(a)) + out * (0.055 + r * 0.8 * math.sin(a) + 0.01 * math.sin(q * 17 + a)) + Vector((0, 0, -0.12 * size - drop))
        sheet(sleeve, 28, 30, (0.4, 0.7), yellow, 0.004, "sleeve")
    hung(f"oilskin{round(angle)}", made_since(before), hook, out)
    crown = hook + out * 0.085 + Vector((0, 0, 0.0))
    hat = lathe([(0.17, -0.055), (0.13, -0.02), (0.1, 0.0), (0.098, 0.055), (0.075, 0.095), (0.035, 0.112), (0, 0.114)], (0, 0, 0), yellow, segments=52, name="souwester")
    hat.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    hat.matrix_world = Matrix.LocRotScale(crown + Vector((0, 0, 0.02)), (out * 0.62 + Vector((0, 0, 0.8))).normalized().to_track_quat("Z", "Y"), Vector((1, 1.18, 1)) * size)
    let_go(f"hat{round(angle)}", [[hat]], mass=0.3, floats=1.2)


def wellington(at, turn, mat, size):
    rows = []
    for t in [k / 22 for k in range(23)]:
        z = 0.36 * size * (1 - t)
        low = max(1 - z / (0.12 * size), 0)
        long = (0.058 + 0.004 * math.sin(t * 20) + 0.095 * low**0.65) * size
        ahead = 0.092 * low**0.75 * size
        rows.append((z + 0.012, long, (0.052 - 0.006 * low) * size, ahead))
    spin = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")

    def skin(s, t):
        k = min(int(t * 22), 21)
        mix = t * 22 - k
        z, long, wide, ahead = [p + (q - p) * mix for p, q in zip(rows[k], rows[k + 1])]
        a = math.tau * s
        return spin @ Vector((ahead + long * math.cos(a), wide * math.sin(a), z))
    boot = sheet(skin, 32, 44, (0.4, 0.5), mat, 0.004, "wellington")
    sole = [(0.092 * size + 0.152 * size * math.cos(math.tau * k / 40), 0.049 * size * math.sin(math.tau * k / 40)) for k in range(40)]
    plate(sole, 0.018, spin @ Matrix.Translation((0, 0, 0.009)), material("bootsole", (0.02, 0.02, 0.02), 0.8), bevel=0.003)
    return boot


def rug(c):
    """Plaited rags sewn round and round."""
    tones = [((0.22, 0.05, 0.04), "a"), ((0.05, 0.08, 0.13), "b"), ((0.42, 0.34, 0.22), "c"), ((0.12, 0.15, 0.1), "d"), ((0.35, 0.18, 0.06), "e")]
    before = set(bpy.data.objects)
    order = [2, 0, 1, 2, 4, 1, 3, 2, 0, 1, 4, 2, 3, 0, 2, 1, 0, 2]
    for k, tone in enumerate(order):
        r = 0.035 + 0.063 * k
        rgb, name = tones[tone]
        points = []
        for i in range(max(28, int(r * 210))):
            a = math.tau * i / max(28, int(r * 210))
            points.append((3.62 + (r + 0.006 * math.sin(i * 1.7)) * math.cos(a), -0.02 + (r + 0.006 * math.sin(i * 1.7)) * math.sin(a), 0.012 + 0.0035 * math.sin(i * 1.7 + k)))
        braid = tube(points, 0.034, material(f"rag{name}", rgb, 0.95), closed=True, resolution=2, step=1, name="braid")
        braid.scale.z = 0.42
    reach = 1.16
    flat = lambda s, t: Vector((3.62 + reach * (2 * s - 1), -0.02 + reach * (2 * t - 1), 0.012))
    cloth("rug", made_since(before), flat, 22, 22, thick=0.016, stiff=0.6, within=lambda p: math.hypot(p.x - 3.62, p.y + 0.02) < reach)


def hanging_lamp(c):
    """The lantern over the middle of the room, which swings when a sea hits the tower."""
    before = set(bpy.data.objects)
    hook = Vector((3.72, 0.0, STORE - 0.21))
    base = hook - Vector((0, 0, 0.88))
    parts = oil_lamp(base, c, 46, 1.25, hang=True)
    parts.append(tube([base + Vector((0, 0, 0.535)), hook - Vector((0, 0, 0.03))], 0.0045, c["rail"], smooth_path=False, resolution=3))
    parts.append(torus(0.018, 0.004, hook - Vector((0, 0, 0.022)), c["rail"], rot=(90, 0, 0), segments=24, sides=8))
    lamp = join_leaf(parts, "hanginglamp", hook)
    tube([hook + Vector((0, 0, 0.0)), hook - Vector((0, 0, 0.01)), hook - Vector((0.012, 0, 0.028)), hook - Vector((-0.01, 0, 0.036))], 0.004, c["rail"], resolution=3)
    return lamp, hook, base + Vector((0, 0, 0.115 * 1.25))


def barrel(at, c, tall=0.78, wide=0.27):
    at = Vector(at)
    swell = lambda t: wide * (1 - 0.17 * (2 * t - 1) ** 2)
    for k in range(18):
        a0, a1 = math.tau * k / 18 + 0.004, math.tau * (k + 1) / 18 - 0.004
        rows = [(r, t) for t in [i / 10 for i in range(11)] for r in (swell(t),)]
        points = [at + Vector((r * math.cos(a), r * math.sin(a), t * tall)) for r, t in rows for a in (a0, (a0 + a1) / 2, a1)]
        mesh_object("stave", points, [(3 * i + n, 3 * i + n + 1, 3 * i + n + 4, 3 * i + n + 3) for i in range(10) for n in (0, 1)], [((k * 0.31 + n * 0.04) % 1, t * tall) for _, t in rows for n in range(3)], c["cask"])
    cylinder(swell(0.96) - 0.005, 0.02, at + Vector((0, 0, tall - 0.035)), c["cask"], segments=48), cylinder(swell(1) - 0.012, tall * 0.9, at + Vector((0, 0, tall * 0.48)), c["iron"], segments=32)
    for t in (0.06, 0.24, 0.76, 0.94):
        lathe([(swell(t - 0.02) + 0.001, (t - 0.022) * tall), (swell(t - 0.02) + 0.004, (t - 0.022) * tall), (swell(t + 0.02) + 0.004, (t + 0.022) * tall), (swell(t + 0.02) + 0.001, (t + 0.022) * tall)], at, c["rail"], segments=48, name="hoop")


def sea_chest(at, turn, c):
    """Bound in iron, with a rounded lid and rope handles."""
    before = set(bpy.data.objects)
    long, deep, tall = 0.86, 0.44, 0.34
    for k in range(3):
        box((long, deep, tall / 3 - 0.003), (0, 0, 0.03 + tall / 3 * (k + 0.5)), c["navyboard"], bevel=0.005)
    box((long + 0.03, deep + 0.03, 0.05), (0, 0, 0.025), c["oak"], bevel=0.006)
    lid = [(deep / 2 * math.cos(a), 0.13 * math.sin(a)) for a in [math.pi * k / 24 for k in range(25)]]
    plate(lid, long, Matrix.Translation((0, 0, 0.03 + tall + 0.003)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["navyboard"], bevel=0.005, name="lid")
    for x in (-0.3, 0.3):
        band = [Vector((x, (deep / 2 + 0.004) * math.cos(a), 0.034 + tall + 0.135 * math.sin(a))) for a in [math.pi * k / 24 for k in range(25)]]
        for s in (-1, 1):
            box((0.05, 0.006, tall), (x, s * (deep / 2 + 0.003), 0.03 + tall / 2), c["dull"], bevel=0.002)
        for p, q in zip(band, band[1:]):
            box((0.05, (q - p).length + 0.004, 0.006), (p + q) / 2, c["dull"], rot=(math.degrees(math.atan2(q.z - p.z, q.y - p.y)), 0, 0), bevel=0)
    box((0.1, 0.012, 0.13), (0, -deep / 2 - 0.006, tall - 0.01), c["dull"], bevel=0.003), sphere(0.012, (0, -deep / 2 - 0.014, tall - 0.03), c["iron"], segments=14)
    for s in (-1, 1):
        x = s * (long / 2 + 0.006)
        tube([(x, -0.09, 0.27), (x + s * 0.03, -0.08, 0.2), (x + s * 0.04, 0, 0.17), (x + s * 0.03, 0.08, 0.2), (x, 0.09, 0.27)], 0.011, c["rope"], resolution=4)
    spin = place(at, (0, 0, turn))
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = spin @ obj.matrix_world


def watch_chair(at, turn, c):
    """A plain bow-backed chair, drawn up to the chart table."""
    before = set(bpy.data.objects)
    plate(rounded(0.42, 0.4, 0.1, segments=10), 0.034, place((0, 0, 0.44)), c["oak"], bevel=0.008, name="seat")
    for x, y in ((-0.15, -0.14), (-0.15, 0.14), (0.15, -0.14), (0.15, 0.14)):
        tube([(x, y, 0.44), (x * 1.18, y * 1.2, 0.22), (x * 1.35, y * 1.4, 0)], 0.016, c["oak"], resolution=4, smooth_path=False)
    for y in (-0.165, 0.165):
        tube([(-0.176, y, 0.2), (0.176, y, 0.2)], 0.009, c["oak"], resolution=3, smooth_path=False)
    bow = lambda t: Vector((-0.17 - 0.12 * math.sin(math.pi * t) ** 0.6, -0.185 * math.cos(math.pi * t), 0.45 + 0.47 * math.sin(math.pi * t) ** 0.6))
    tube([bow(k / 24) for k in range(25)], 0.014, c["oak"], resolution=5)
    for k in range(7):
        t = 0.2 + 0.1 * k
        top = bow(t)
        tube([Vector((-0.165, -0.155 + 0.052 * k, 0.45)), top], 0.0065, c["oak"], resolution=3, smooth_path=False)
    spin = place(at, (0, 0, turn))
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = spin @ obj.matrix_world


def spyglass(at, turn, c):
    """Brass, on a turned stand, looking out to sea."""
    before = set(bpy.data.objects)
    lathe([(0, 0), (0.06, 0), (0.062, 0.01), (0.03, 0.022), (0.014, 0.04), (0.012, 0.13), (0.02, 0.145), (0, 0.15)], (0, 0, 0), c["oak"], segments=40)
    lathe([(0, -0.17), (0.017, -0.17), (0.019, -0.15), (0.014, -0.14), (0.014, -0.06), (0.019, -0.055), (0.019, 0.05), (0.024, 0.055), (0.024, 0.19), (0.029, 0.195), (0.029, 0.23), (0.024, 0.23), (0.022, 0.215), (0, 0.215)], (0, 0, 0.172), c["brass"], rot=(0, 84, 0), segments=40)
    lathe([(0.0245, 0.065), (0.0255, 0.07), (0.0255, 0.175), (0.0245, 0.18)], (0, 0, 0.172), c["leather"], rot=(0, 84, 0), segments=40)
    spin = place(at, (0, 0, turn))
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = spin @ obj.matrix_world


def store(c):
    """The watch room half way up: a chart table under a seaward window, with the light's oil and rope kept round the wall."""
    z, facing = STORE, 5.0
    spin = Matrix.Translation(Vector(polar(2.62, facing, z))) @ Matrix.Rotation(math.radians(facing), 4, "Z")
    before = set(bpy.data.objects)
    top = 0.77
    for k in range(4):
        box((0.158, 1.3, 0.03), (-0.24 + 0.16 * k, 0, top - 0.015), c["oak"], bevel=0.004)
    for s in (-1, 1):
        box((0.56, 0.02, 0.11), (0, s * 0.57, top - 0.087), c["oak"], bevel=0.003)
        for x in (-0.25, 0.25):
            box((0.055, 0.055, top - 0.03), (x, s * 0.57, (top - 0.03) / 2), c["oak"], bevel=0.007)
        box((0.02, 0.5, 0.1), (-0.27, s * 0.28, top - 0.085), c["oak"], bevel=0.004), sphere(0.014, (-0.292, s * 0.28, top - 0.085), c["brass"], segments=18)
    box((0.02, 1.12, 0.11), (0.27, 0, top - 0.087), c["oak"], bevel=0.003), box((0.03, 1.1, 0.04), (0.25, 0, 0.18), c["oak"], bevel=0.004)
    chart = sheet(lambda p, q: Vector((0.21 * (2 * q - 1), 0.31 * (1 - 2 * p), 0.003 + 0.03 * max(abs(2 * p - 1) - 0.9, 0) * 1.6)), 40, 6, (1, 1), material("seachart", image="seachart"), 0.0015, "seachart")
    chart.matrix_world = Matrix.Translation((-0.045, -0.06, top)) @ Matrix.Rotation(math.radians(3), 4, "Z")
    for x, y in ((-0.2, -0.32), (0.12, 0.22)):
        cylinder(0.024, 0.02, (x, y, top + 0.012), c["brass"], segments=30, bevel=0.003), sphere(0.008, (x, y, top + 0.026), c["brass"], segments=14)
    for y in (0, 0.045):
        box((0.3, 0.03, 0.004), (-0.05 + y * 0.4, -0.07 + y, top + 0.007), c["ebony"], rot=(0, 0, 38), bevel=0.001)
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = spin @ obj.matrix_world
    on_table = lambda x, y: spin @ Vector((x, y, top))
    oil_lamp(on_table(0.08, 0.46), c, 40, 1.0), spyglass(on_table(0.16, -0.46), facing + 6, c)
    watch_chair(Vector(polar(1.86, facing - 3, z)), facing + 14, c)
    collider(6.3, -0.42, 7.0, 0.9, "store"), collider(5.65, -0.1, 6.0, 0.25, "store")
    chest = Vector(polar(2.55, -34, z))
    sea_chest(chest, -34 + 90, c), collider(chest.x - 0.36, chest.y - 0.36, chest.x + 0.36, chest.y + 0.36, "store")
    cushion((0.62, 0.36, 0.07), chest + Vector((0, 0, 0.525)), c["wool"], rot=(0, 0, 56), puff=0.3, wrinkle=0.01, seed=61)
    for a, r, tall in ((-62, 2.86, 0.8), (-75, 2.8, 0.72)):
        spot = Vector(polar(r, a, z))
        barrel(spot, c, tall), collider(spot.x - 0.27, spot.y - 0.27, spot.x + 0.27, spot.y + 0.27, "store")
    for k, (a, r) in enumerate(((-88, 2.95), (-95, 2.9), (-91, 2.62))):
        scanned("metal_jug", polar(r, a, z), (0, 0, 40 * k), 1.9)
    cans = Vector(polar(2.85, -91, z))
    collider(cans.x - 0.3, cans.y - 0.24, cans.x + 0.3, cans.y + 0.3, "store")
    rope_coil(polar(1.95, -112, z), 0.24, 0.022, turns=4, layers=4)
    coil = Vector(polar(1.95, -112))
    collider(coil.x - 0.2, coil.y - 0.2, coil.x + 0.2, coil.y + 0.2, "store")
    bracket = Vector(polar(INNER - 0.02, 215, 6.9))
    way = Vector((-math.cos(math.radians(215)), -math.sin(math.radians(215)), 0))
    tube([bracket, bracket + way * 0.12 + Vector((0, 0, 0.06)), bracket + way * 0.2], 0.012, c["rail"], resolution=4)
    oil_lamp(bracket + way * 0.2 - Vector((0, 0, 0.535)), c, 60, 1.1)
    hook = Vector((CENTRE + 0.1, 0.0, z + 2.55))
    beam_end = math.sqrt((INNER + 0.02) ** 2 - 0.1**2)
    span(CENTRE - beam_end, -0.07, z + 2.55, CENTRE + beam_end, 0.07, z + 2.71, c["beam"], bevel=0.012)
    tube([hook, hook - Vector((0, 0, 0.3))], 0.0045, c["rail"], smooth_path=False, resolution=3), oil_lamp(hook - Vector((0, 0, 0.835)), c, 50, 1.25)


def stand(asset, at, turn=0.0, tall=None, tilt=(0, 0), **options):
    """A scanned thing set down on its own base at `at`, brought to a height."""
    kept = scanned(asset, (0, 0, 0), **options)
    lean = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X")
    bpy.context.view_layer.update()
    corners = [lean @ o.matrix_world @ Vector(k) for o in kept for k in o.bound_box]
    low, high = (Vector([pick(p[i] for p in corners) for i in range(3)]) for pick in (min, max))
    scale = tall / (high.z - low.z) if tall else 1
    move = Matrix.Translation(Vector(at)) @ Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))) @ lean
    for obj in kept:
        obj.matrix_world = move @ obj.matrix_world
    return kept


PAINTS = {"red": (0.36, 0.035, 0.025), "white": (0.7, 0.68, 0.62), "black": (0.02, 0.022, 0.024), "green": (0.05, 0.14, 0.12), "ochre": (0.45, 0.27, 0.05)}


def paint_pot(at, tone, c, size=1.0):
    """A tin with paint run down its side and a wire handle."""
    at, wet = Vector(at), material(f"potpaint_{tone}", PAINTS[tone], 0.3, coat=0.5)
    r, h = 0.062 * size, 0.125 * size
    lathe([(0, 0), (r, 0), (r + 0.003, 0.004), (r, 0.008), (r, h - 0.006), (r + 0.004, h), (r - 0.004, h + 0.002), (r - 0.006, h - 0.004), (0, h - 0.004)], at, material("tinplate", (0.46, 0.46, 0.44), 0.36, 0.85), segments=40, name="paintpot")
    cylinder(r - 0.006, 0.004, at + Vector((0, 0, h - 0.002)), wet, segments=40, bevel=0)
    slip = random.Random(sum(map(ord, tone)))
    for _ in range(4):
        a, long = slip.uniform(0, math.tau), slip.uniform(0.3, 0.85) * h
        tube([at + Vector((math.cos(a) * (r + 0.001), math.sin(a) * (r + 0.001), z)) for z in (h, h - long * 0.6, h - long)], 0.005 * size, wet, resolution=3)
    a = slip.uniform(0, math.pi)
    side = Vector((math.cos(a), math.sin(a), 0)) * (r + 0.004)
    droop = Vector((-side.y, side.x, 0)) * 0.9
    tube([at + side + Vector((0, 0, h * 0.85)), at + side * 0.8 + droop * 0.7 + Vector((0, 0, h * 0.62)), at + droop * 1.12 + Vector((0, 0, h * 0.5)), at - side * 0.8 + droop * 0.7 + Vector((0, 0, h * 0.62)), at - side + Vector((0, 0, h * 0.85))], 0.0016, c["rail"], resolution=3)


def rope_hank(peg, way, c, drop=0.5, thick=0.011, seed=0):
    """A coiled line hung over a peg, bound round the middle."""
    along, slack = Vector((-way.y, way.x, 0)), random.Random(seed)
    loops = []
    for k in range(6):
        wide, low, off = 0.075 + slack.uniform(-0.012, 0.018), drop * slack.uniform(0.92, 1.05), way * (0.012 + 0.017 * k)
        for i in range(24):
            t = math.tau * i / 24
            loops.append(peg + off + along * (wide * math.sin(t) * (0.55 + 0.45 * math.sin((1 - math.cos(t)) * math.pi / 4))) + Vector((0, 0, thick - (1 - math.cos(t)) / 2 * low)))
    laid_rope(loops, thick)
    for k in range(4):
        torus(0.062, thick * 0.9, peg + way * 0.055 + Vector((0, 0, -drop * 0.42 - k * thick * 1.7)), c["rope"], segments=28, sides=8)


def pulley(peg, way, c):
    """A wooden block on its hook, with the fall made up below it."""
    along, turn = Vector((-way.y, way.x, 0)), math.degrees(math.atan2(way.y, way.x))
    tube([peg + Vector((0, 0, 0.012)), peg + way * 0.035 + Vector((0, 0, 0.0)), peg + way * 0.03 - Vector((0, 0, 0.05))], 0.006, c["rail"], resolution=4)
    heart = peg + way * 0.045 - Vector((0, 0, 0.14))
    for off in (-0.026, 0.026):
        sphere(0.085, heart + way * off, c["oak"], rot=(0, 0, turn), scale=(0.16, 0.72, 1.0), segments=36)
    cylinder(0.055, 0.026, heart, c["dull"], rot=(0, 90, turn), segments=36), cylinder(0.011, 0.09, heart, c["rail"], rot=(0, 90, turn), segments=20)
    for ends in ([heart + along * (0.06 * math.cos(math.pi * k / 10)) + Vector((0, 0, 0.06 * math.sin(math.pi * k / 10))) for k in range(11)] + [heart - along * 0.06 - Vector((0, 0, 0.45))], [heart + along * 0.06, heart + along * 0.058 - Vector((0, 0, 0.36))]):
        tube(ends, 0.008, c["rope"], smooth_path=False, resolution=5)


def float_ball(hook, way, drop, r, tone, c):
    """A blown glass float in its net of cord."""
    heart = hook + way * (r + 0.015) - Vector((0, 0, drop + r))
    sphere(r, heart, material(f"floatglass_{tone}", {"green": (0.03, 0.19, 0.12), "blue": (0.03, 0.13, 0.2), "amber": (0.3, 0.13, 0.02)}[tone], 0.08, coat=1.0), segments=48)
    for k in range(4):
        torus(r + 0.003, 0.0035, heart, c["rope"], rot=(90, 0, 45 * k + 10), segments=48, sides=8)
    for z in (-0.55, 0, 0.55):
        torus(math.sqrt(1 - z * z) * r + 0.003, 0.0035, heart + Vector((0, 0, z * r)), c["rope"], segments=48, sides=8)
    tube([heart + Vector((0, 0, r)), hook + way * 0.02 + Vector((0, 0, 0.004)), hook - way * 0.004], 0.0045, c["rope"], resolution=4)


def folded(at, turn, size, cloths, seed=0):
    """Canvas and blankets folded square and stacked."""
    z = 0.0
    for k, cloth in enumerate(cloths):
        high = 0.055 + 0.012 * ((k * 7 + seed) % 3)
        cushion((size[0] - 0.012 * (k % 2), size[1] - 0.02 * ((k + seed) % 3), high), Vector(at) + Vector((0, 0, z + high / 2)), cloth, rot=(0, 0, turn + (k * 5 + seed) % 4 - 2), puff=0.22, wrinkle=0.006, seed=seed + k)
        z += high * 0.94


def wall_shelf(a0, a1, z, c, deep=0.27):
    slab(INNER - deep, INNER + 0.01, a0, a1, z - 0.028, z, c["oak"], tile=0.8, name="shelf")
    for a in (a0 + 4, (a0 + a1) / 2, a1 - 4):
        out = Vector(polar(1, a)) - Vector(polar(0, a))
        foot, tip = Vector(polar(INNER - 0.012, a, z - 0.2)), Vector(polar(INNER - deep + 0.05, a, z - 0.034))
        tube([foot, foot - out * 0.03 + Vector((0, 0, 0.08)), tip - Vector((0, 0, 0.02)), tip], 0.008, c["rail"], resolution=4)
        tube([foot, Vector(polar(INNER - 0.012, a, z - 0.034))], 0.008, c["rail"], smooth_path=False, resolution=4)


def stowage(c):
    """Everything a light needs to be kept: fitted shelves where the stair climbs over, more on the wall, tools, timber, rope, paint and canvas."""
    z = STORE
    room = lambda a: stair_slope(298 - a) - STORE - 0.21
    out = lambda a: Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    front, edges = 2.47, (62, 78, 94, 110, 126)
    for a in edges:
        slab(front - 0.012, INNER, a - 0.5, a + 0.5, z, z + room(a + 0.5), c["oak"], name="stile")
    levels = (0.09, 0.53, 0.96, 1.36)
    for p, q in zip(edges, edges[1:]):
        slab(front - 0.004, front + 0.03, p, q, z, z + 0.07, c["oak"], name="plinth")
        for k, high in enumerate(levels):
            if high < room(q) - 0.2 or k == 0:
                slab(front, INNER, p + 0.5, q - 0.5, z + high - 0.025, z + high, c["oak"], tile=0.8, name="shelf")
    on = lambda a, r, high: Vector(polar(r, a, z + high))
    stand("wooden_bucket_02", on(66.8, 2.68, 0.09), 20, 0.3), stand("jug_01", on(73.6, 2.66, 0.09), 60, 0.31)
    tones = [("flagred", (0.4, 0.03, 0.025)), ("flagyellow", (0.62, 0.4, 0.04)), ("flagblue", (0.02, 0.06, 0.24)), ("flagwhite", (0.66, 0.64, 0.58))]
    for row, count in ((0, 7), (1, 6), (2, 5)):
        for k in range(count):
            a, tone = 64.1 + 1.95 * (k + row / 2), tones[(k * 3 + row * 2) % 4]
            heart = on(a, 2.68, 0.53 + 0.043 + 0.072 * row)
            cylinder(0.04, 0.32, heart, material(tone[0], tone[1], 0.85), rot=(0, 90, a), segments=24, bevel=0.008)
            torus(0.041, 0.003, heart - out(a) * 0.1, c["rope"], rot=(0, 90, a), segments=24, sides=6)
    for k, tone in enumerate(("red", "white", "black", "ochre")):
        paint_pot(on(64.6 + 3.7 * k, 2.6 + 0.05 * (k % 2), 0.96), tone, c, 1.0 + 0.18 * (k % 2))
    for k, tone in enumerate(("green", "red")):
        paint_pot(on(66.4 + 5.2 * k, 2.78, 0.96), tone, c, 1.25)
    stand("wooden_crate_02", on(86, 2.76, 0.09), 86, 0.3)
    folded(on(82.6, 2.72, 0.53), 82.6, (0.34, 0.3), [c["linen"], c["navy"], c["linen"], c["wool"]], 3)
    folded(on(89.8, 2.72, 0.53), 89.8, (0.34, 0.3), [material("tancanvas", scan="hessian_230", tile=0.4), c["linen"], material("tancanvas")], 8)
    rope_coil(on(98.6, 2.74, 0.09), 0.16, 0.014, turns=3, layers=6), stand("metal_jug", on(106, 2.7, 0.09), 190, 0.33)
    stand("wicker_basket_01", on(118, 2.72, 0.09), 118, 0.26)
    for k in range(4):
        tone, tall = k % 3, (0.13, 0.17, 0.11, 0.15)[k]
        spot = on(97.4 + 3.1 * k, 2.66 + 0.05 * (k % 2), 0.53)
        cylinder(0.052, tall, spot + Vector((0, 0, tall / 2)), material(f"teatin{tone}", ((0.05, 0.13, 0.12), (0.3, 0.05, 0.04), (0.42, 0.3, 0.1))[tone], 0.35, 0.3), segments=36), cylinder(0.0535, 0.024, spot + Vector((0, 0, tall)), c["dull"], segments=36)
    for k, (a, wide) in enumerate(((66.5, 0.26), (73.4, 0.2))):
        box((0.22, wide, 0.12), on(a, 2.72, 1.421), (c["navyboard"], c["cask"])[k], rot=(0, 0, a + (3, -4)[k]), bevel=0.004)
    rope_coil(on(82.8, 2.7, 0.96), 0.1, 0.009, turns=2, layers=4)

    wall_shelf(-103, -54.5, z + 1.3, c), wall_shelf(-103, -54.5, z + 1.68, c)
    shelf = INNER - 0.14
    for k in range(5):
        spot = on(-100 + 2.9 * k, shelf, 1.3)
        lathe([(0.036, 0), (0.036, 0.03), (0.05, 0.075), (0.047, 0.12), (0.031, 0.19), (0.029, 0.27)], spot, c["chimney"], segments=36, name="sparechimney")
        cylinder(0.04, 0.006, spot + Vector((0, 0, 0.003)), c["rope"], segments=24, bevel=0.002)
    for k, (tone, tall) in enumerate((("teatin0", 0.15), ("teatin1", 0.12), ("teatin2", 0.17), ("teatin0", 0.1))):
        spot = on(-83.5 + 2.7 * k, shelf, 1.3)
        cylinder(0.052, tall, spot + Vector((0, 0, tall / 2)), material(tone, ((0.05, 0.13, 0.12), (0.3, 0.05, 0.04), (0.42, 0.3, 0.1))[int(tone[-1])], 0.35, 0.3), segments=36), cylinder(0.0535, 0.024, spot + Vector((0, 0, tall)), c["dull"], segments=36)
    books(-73.5, INNER - 0.2, z + 1.3, 0.3, 9, 77, c)
    stand("brass_pot_01", on(-63, shelf, 1.3), 30, 0.17)
    oil_lamp(on(-57.6, shelf, 1.3), c, 0.01, 0.72, hang=True)
    stand("wicker_basket_02", on(-96, shelf, 1.68), -96, 0.2)
    for k, a in enumerate((-87.5, -84.3, -81.0)):
        spot = on(a, shelf, 1.68)
        lathe([(0, 0), (0.05, 0), (0.054, 0.01), (0.054, 0.12), (0.04, 0.145), (0.034, 0.15), (0.034, 0.17), (0, 0.17)], spot, material(f"stoneware{k % 2}", ((0.33, 0.22, 0.13), (0.42, 0.38, 0.3))[k % 2], 0.35, coat=0.4), segments=40, name="jar")
        cylinder(0.031, 0.026, spot + Vector((0, 0, 0.18)), material("cork", (0.4, 0.25, 0.13), 0.9), segments=24)
    for k in range(3):
        box((0.2, 0.3 - 0.04 * k, 0.085), on(-72.6, shelf, 1.68 + 0.0435 + 0.087 * k), (c["cask"], c["navyboard"], c["oak"])[k], rot=(0, 0, -72.6 + (3, -4, 5)[k]), bevel=0.004)
    folded(on(-65, shelf, 1.68), -65, (0.22, 0.32), [c["navy"], c["wool"]], 5), rope_coil(on(-58, shelf, 1.68), 0.1, 0.01, turns=2, layers=4)

    slab(INNER - 0.022, INNER + 0.01, -43, -19, z + 1.68, z + 1.78, c["oak"], step=2, name="pegrail")
    for k, a in enumerate((-40.5, -35.5, -30.5, -26, -21.5)):
        peg = Vector(polar(INNER - 0.02, a, z + 1.73))
        tube([peg, peg - out(a) * 0.1 + Vector((0, 0, 0.012))], 0.009, c["oak"], smooth_path=False, resolution=4), sphere(0.014, peg - out(a) * 0.1 + Vector((0, 0, 0.012)), c["oak"], segments=16)
        hang = peg - out(a) * 0.02 + Vector((0, 0, 0.012))
        if k in (0, 3):
            rope_hank(hang, -out(a), c, 0.52 - 0.05 * k, seed=k)
        elif k == 1:
            pulley(hang, -out(a), c)
        else:
            float_ball(hang, -out(a), 0.12 + 0.03 * k, 0.085 if k == 2 else 0.065, "green" if k == 2 else "blue", c)

    slab(INNER - 0.024, INNER + 0.01, 37, 51, z + 1.12, z + 1.72, c["board"], step=2, name="toolboard")
    for a, high, asset, tall, tilt in ((40.5, 1.2, "handsaw_wood", 0.44, None), (44.8, 1.3, "cross_pein_hammer", 0.32, None), (48.3, 1.22, "wooden_axe_02", 0.42, None)):
        tool(asset, Vector(polar(INNER - 0.03, a, z + high)), a, tall)
        for off in (-0.35, 0.35):
            pin = Vector(polar(INNER - 0.024, a + off, z + high + tall * 0.86))
            tube([pin, pin - out(a) * 0.05], 0.004, c["rail"], smooth_path=False, resolution=3)
    crate = Vector(polar(2.78, 45, z))
    stand("wooden_crate_01", crate, 45, 0.42), stand("wooden_crate_02", crate + Vector((0.02, 0.0, 0.42)), 38, 0.32)
    collider(crate.x - 0.32, crate.y - 0.32, crate.x + 0.32, crate.y + 0.32, "store")

    basket = Vector(polar(2.95, -19.5, z))
    lathe([(0, 0), (0.115, 0), (0.125, 0.01), (0.138, 0.2), (0.132, 0.33), (0.14, 0.345), (0.137, 0.36), (0.12, 0.36), (0.118, 0.33), (0.122, 0.2), (0.108, 0.025), (0, 0.025)], basket, material("stoneware0"), segments=56, name="crock")
    for k in range(6):
        a, lean = k * 1.05 + 0.3, 0.05 + 0.012 * k
        foot, long = basket + Vector((0.045 * math.cos(a), 0.045 * math.sin(a), 0.03)), 0.62 + 0.05 * (k * 3 % 5)
        way = Vector((lean * math.cos(a), lean * math.sin(a), 1)).normalized()
        roll = cylinder(0.02 + 0.004 * (k % 3), long, (0, 0, 0), c["paper"], segments=24, bevel=0.001, name="rolledchart")
        roll.matrix_world = Matrix.Translation(foot + way * long / 2) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    collider(basket.x - 0.16, basket.y - 0.16, basket.x + 0.16, basket.y + 0.16, "store")

    for k, (a, wide, long) in enumerate(((-47.2, 0.15, 2.0), (-49.4, 0.18, 1.75), (-51.2, 0.12, 2.15))):
        foot, head = Vector(polar(3.02 - 0.03 * k, a, z)), Vector(polar(INNER - 0.03 - 0.035 * k, a, z + long))
        way = (head - foot).normalized()
        plank = box((0.024, wide, long), (0, 0, 0), material("sparetimber", scan="white_oak_veneer", tile=0.9, mapping="grain") if k % 2 else c["cask"], bevel=0.003, name="plank")
        side = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        plank.matrix_world = Matrix.Translation(foot + way * long / 2 + Vector((0, 0, 0.004))) @ Matrix((*(tuple(v) for v in (side.cross(way), side, way)),)).transposed().to_4x4()
    timber = Vector(polar(2.98, -49, z))
    collider(timber.x - 0.18, timber.y - 0.18, timber.x + 0.18, timber.y + 0.18, "store")


def tool(asset, at, angle, tall):
    """A tool hung flat against the board by its head, its longest side upright and its thinnest facing the room."""
    kept = scanned(asset, (0, 0, 0))
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(k) for o in kept for k in o.bound_box]
    low, high = (Vector([pick(p[i] for p in corners) for i in range(3)]) for pick in (min, max))
    size, middle = high - low, (low + high) / 2
    thin, broad, long = sorted(range(3), key=lambda i: size[i])
    axes = [Vector([1.0 if i == k else 0.0 for i in range(3)]) for k in (thin, broad, long)]
    if axes[0].cross(axes[1]).dot(axes[2]) < 0:
        axes[1] = -axes[1]
    upright = Matrix(axes).to_4x4()
    scale = tall / size[long]
    move = Matrix.Translation(at - (Vector(polar(1, angle)) - Vector(polar(0, angle))) * (size[thin] * scale / 2) + Vector((0, 0, tall / 2))) @ Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Scale(scale, 4) @ upright @ Matrix.Translation(-middle)
    for obj in kept:
        obj.matrix_world = move @ obj.matrix_world


def great_lens(middle, c):
    """A beehive of cut glass: a bull's-eye front and back, belts of prisms between, above and below, all held in brass."""
    glass, tall, half = material("lens", (0.75, 0.92, 0.85), 0.03, coat=1.0), 1.75, 0.4375
    barrel_ = lambda z: 0.56 * math.sqrt(1 - 0.42 * (z / (tall / 2)) ** 2)
    centre, eye_half = Vector((CENTRE, 0, middle)), math.radians(55)
    parts = []

    def belt(z0, z1, deep, peak, turn=0.0, sweep=360.0):
        top = z0 + (z1 - z0) * peak
        profile = [(barrel_(z0), z0), (barrel_(top) + deep, top), (barrel_(z1), z1)]
        parts.append(lathe(profile, centre, glass, rot=(0, 0, turn), segments=round(sweep / 2.5), sweep=sweep, name="prism"))
    for k in range(5):
        low, high = half + half * k / 5, half + half * (k + 1) / 5
        belt(low, high, 0.05, 0.3), belt(-high, -low, 0.05, 0.7)
    side = 180 - 110
    for turn in (55, 235):
        dome = [(barrel_(z) + 0.034 * (1 - (z / 0.085) ** 2), z) for z in [-0.085 + 0.17 * k / 12 for k in range(13)]]
        parts.append(lathe(dome, centre, glass, rot=(0, 0, turn), segments=28, sweep=side, name="belt"))
        for k in range(5):
            low, high = 0.085 + (half - 0.085) * k / 5, 0.085 + (half - 0.085) * (k + 1) / 5
            belt(low, high, 0.034, 0.06, turn, side), belt(-high, -low, 0.034, 0.94, turn, side)

    wide, around = 0.56 * eye_half, 180
    edge = lambda f: min(wide / max(abs(math.cos(f)), 1e-6), half / max(abs(math.sin(f)), 1e-6))
    grooves = [0.1 + 0.05 * k for k in range(13)]
    strips = [[(0.1 * i / 8, 0.036 * (1 - (i / 8) ** 2)) for i in range(9)]]
    for d in grooves:
        strips.append([(d, 0.0), (d + 0.002, 0.032)])
        strips.append([(d + 0.002 + 0.048 * i / 4, 0.032 * (1 - (i / 4) ** 1.4)) for i in range(5)])
    for front in (0, math.pi):
        for strip in strips:
            points, faces = [], []
            for n in range(around + 1):
                f = math.tau * n / around
                for d, lift in strip:
                    d = min(d, edge(f))
                    x, z = d * math.cos(f), d * math.sin(f)
                    a, r = front + x / 0.56, barrel_(z) + lift
                    points.append(centre + Vector((r * math.cos(a), r * math.sin(a), z)))
            row = len(strip)
            for n in range(around):
                for i in range(row - 1):
                    face = (n * row + i, (n + 1) * row + i, (n + 1) * row + i + 1, n * row + i + 1)
                    if strip[i][0] < edge(math.tau * (n + 0.5) / around) - 1e-4:
                        faces.append(face)
            if faces:
                used = sorted({v for face in faces for v in face})
                index = {v: k for k, v in enumerate(used)}
                parts.append(mesh_object("bullseye", [points[v] for v in used], [tuple(index[v] for v in face) for face in faces], [(0, 0)] * len(used), glass))
    brass = c["brass"]
    for a in (55, 90, 125, 235, 270, 305):
        way = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        reach = tall / 2
        parts.append(tube([centre + way * (barrel_(z) + 0.028) + Vector((0, 0, z)) for z in [-reach + 2 * reach * k / 20 for k in range(21)]], 0.014, brass, resolution=4))
    for z in (-half, half):
        parts.append(torus(barrel_(z) + 0.02, 0.013, centre + Vector((0, 0, z)), brass, segments=120, sides=10))
    end = barrel_(tall / 2)
    for z in (-tall / 2, tall / 2):
        parts.append(torus(end + 0.012, 0.026, centre + Vector((0, 0, z)), brass, segments=100, sides=12))
    parts.append(lathe([(end, tall / 2), (end - 0.08, tall / 2 + 0.07), (0.16, tall / 2 + 0.14), (0.13, tall / 2 + 0.16), (0.13, tall / 2 + 0.25), (0.17, tall / 2 + 0.27), (0, tall / 2 + 0.33)], centre, brass, segments=72))
    parts.append(lathe([(end + 0.02, -tall / 2), (end + 0.05, -tall / 2 - 0.03), (end + 0.05, -tall / 2 - 0.058), (0.1, -tall / 2 - 0.058)], centre, brass, segments=72))
    return parts


def bar_outline(wide, thick, edge):
    """Outline of a bar, its corners taken off."""
    corners = ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
    return [(x * (wide / 2 - edge) + edge * math.cos(math.radians(a + t)), y * (thick / 2 - edge) + edge * math.sin(math.radians(a + t))) for x, y, a in corners for t in (0, 30, 60, 90)]


def stretched(rows, outline, lengths, mat, name, tile=0.8):
    """Skins an outline carried through `rows`, capped at both ends, with the grain running along it."""
    count = len(outline)
    girth = [0.0]
    for p, q in zip(outline, outline[1:] + outline[:1]):
        girth.append(girth[-1] + math.dist(p, q))
    drift = (len(name) * 0.37 + sum(outline[0]) * 9 + lengths[0] * 1.7) % 1
    points, uvs, faces = [], [], []
    for row, reach in zip(rows, lengths):
        points += [*row, row[0]]
        uvs += [(g / tile + drift, reach / tile + drift) for g in girth]
    wide = count + 1
    for j in range(len(rows) - 1):
        faces += [(j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i) for i in range(count)]
    for row, turn in ((rows[0], -1), (rows[-1], 1)):
        base = len(points)
        points += row
        uvs += [(x / tile, y / tile) for x, y in outline]
        faces.append(tuple(range(base, base + count))[::turn])
    obj = mesh_object(name, points, faces, uvs, mat, smooth=40)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def upright(r, a, z0, z1, wide, thick, mat, edge=0.004, name="stile"):
    """A bar standing at angle `a` on the circle `r`."""
    outline = bar_outline(wide, thick, edge)
    turn = math.radians(a)
    out, side = Vector((math.cos(turn), math.sin(turn), 0)), Vector((-math.sin(turn), math.cos(turn), 0))
    rows = [[Vector((CENTRE, 0, z)) + out * (r + y) + side * x for x, y in outline] for z in (z0, z1)]
    return stretched(rows, outline, (z0, z1), mat, name)


def bowed(r, a0, a1, z, tall, thick, mat, edge=0.004, name="rail", slope=0.0):
    """A bar lying along the circle `r`, its outer edge dropped by `slope`."""
    outline = bar_outline(tall, thick, edge)
    marks = [a0 + (a1 - a0) * k / 14 for k in range(15)]
    rows = [[polar(r + y, a, z + x - slope * (y / thick + 0.5)) for x, y in outline] for a in marks]
    return stretched(rows, outline, [math.radians(a) * r for a in marks], mat, name)


def screw(r, a, z, side, mat):
    turn = math.radians(a)
    return sphere(0.0042, Vector(polar(r, a, z)), mat, rot=(0, 90 * side, math.degrees(turn)), scale=(1, 1, 0.45), segments=12, end=90)


def gallery_door(c):
    """A narrow door in the lantern's glass, boarded below and glazed above, bent to the same circle and hung on its outer edge."""
    r, start, stop = GLASS["radius"], GALLERY["from"] + 0.2, GALLERY["to"] - 0.2
    low, waist, tall = LANTERN + 0.02, GLASS["sill"], GLASS["mid"] - 0.03
    degrees = lambda metres: math.degrees(metres / r)
    wide, thick = 0.066, 0.046
    stile = degrees(wide)
    left, right = start + stile, stop - stile
    red, cream, brass = c["red"], c["white"], c["brass"]
    parts = [upright(r, a, low, tall, wide, thick, red) for a in (start + stile / 2, stop - stile / 2)]
    rails = ((low + 0.055, 0.11), (waist + 0.01, 0.085), (tall - 0.034, 0.068))
    parts += [bowed(r, left - 0.02, right + 0.02, z, height, thick - 0.002, red) for z, height in rails]
    foot, shelf, glass_foot, glass_head = rails[0][0] + 0.055, rails[1][0] - 0.0425, rails[1][0] + 0.0425, rails[2][0] - 0.034
    boards = 6
    for k in range(boards):
        a = left + (right - left) * (k + 0.5) / boards
        parts.append(upright(r, a, foot - 0.01, shelf + 0.01, math.radians((right - left) / boards) * r - 0.0006, 0.02, cream, edge=0.0045, name="doorboard"))
    for side in (-1, 1):
        for z0, z1, bead, stand in ((foot, shelf, 0.016, 0.015), (glass_foot, glass_head, 0.012, 0.011)):
            for z in (z0 + bead / 2, z1 - bead / 2):
                parts.append(bowed(r + side * stand, left, right, z, bead, bead, red, edge=0.0055, name="beading"))
            for a in (left + degrees(bead / 2), right - degrees(bead / 2)):
                parts.append(upright(r + side * stand, a, z0, z1, bead, bead, red, edge=0.0055, name="beading"))
    parts.append(bowed(r + 0.040, start + 0.25, stop - 0.25, low + 0.062, 0.034, 0.042, red, edge=0.007, name="weatherboard", slope=0.022))
    across = [left + (right - left) * k / 8 for k in range(9)]
    parts.append(mesh_object("pane", [polar(r, a, z) for a in across for z in (glass_foot, glass_head)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(8)], [(k / 8, z) for k in range(9) for z in (0, 1)], c["glass"]))
    latch, grip = stop - stile / 2, waist + 0.2
    for side in (-1, 1):
        face = r + side * thick / 2
        parts.append(upright(face + side * 0.002, latch, grip - 0.125, grip + 0.075, 0.036, 0.005, brass, edge=0.0024, name="latchplate"))
        parts += [screw(face + side * 0.0045, latch, grip + z, side, c["dull"]) for z in (0.062, -0.112)]
        out = lambda metres, a, drop: Vector(polar(face + side * metres, a, grip + drop))
        parts.append(tube([out(0.003, latch, 0), out(0.012, latch, 0)], 0.0135, brass, resolution=5))
        parts.append(tube([out(d, latch - degrees(a), z) for d, a, z in ((0.008, 0, 0), (0.034, 0, 0), (0.044, 0.006, 0), (0.047, 0.018, 0.001), (0.046, 0.05, 0.003), (0.043, 0.085, 0.0), (0.043, 0.112, -0.005))], 0.0078, brass, resolution=6))
        parts.append(sphere(0.0098, out(0.043, latch - degrees(0.113), -0.005), brass, segments=18))
        parts.append(sphere(0.0065, out(0.005, latch, -0.07), c["iron"], segments=14)), parts.append(upright(face + side * 0.0045, latch, grip - 0.088, grip - 0.07, 0.0045, 0.002, c["iron"], edge=0.0008, name="keyhole"))
    pivot = Vector(polar(GALLERY["hinge"], start, LANTERN))
    for z in (0.22, GLASS["sill"] - LANTERN + 0.03, tall - LANTERN - 0.2):
        for k in range(3):
            parts.append(cylinder(0.0085, 0.031, pivot + Vector((0, 0, z + 0.033 * (k - 1))), brass, segments=18, bevel=0.0012))
        parts += [sphere(0.0075, pivot + Vector((0, 0, z + drop)), brass, segments=14) for drop in (-0.052, 0.052)]
        parts.append(upright(r + thick / 2 + 0.0015, start + degrees(0.021), LANTERN + z - 0.048, LANTERN + z + 0.048, 0.034, 0.004, brass, edge=0.0015, name="hingeplate"))
        parts += [screw(r + thick / 2 + 0.0035, start + degrees(0.024), LANTERN + z + drop, 1, c["dull"]) for drop in (-0.034, 0, 0.034)]
    return join_leaf(parts, "door_gallery", pivot)


def lamp_room(c):
    """The great lens on its iron pedestal, inside a cage of glass."""
    sill, mid, head, r, panes = GLASS["sill"], GLASS["mid"], GLASS["head"], GLASS["radius"], GLASS["panes"]
    after, before = GALLERY["to"], GALLERY["from"] + 360
    ring(INNER, after, before, LANTERN, sill, c["white"], name="parapet", tile=1.0)
    slab(INNER - 0.14, INNER + 0.2, after, before, sill, sill + 0.045, c["oak"], name="sill")
    slab(r - 0.025, r + 0.03, after, before, sill + 0.025, sill + 0.07, c["red"], step=360 / panes / 4, name="glazingring")
    for z in (mid, head):
        slab(r - 0.025, r + 0.03, 0, 360, z - 0.02, z + 0.025, c["red"], ends=False, step=360 / panes / 4, name="glazingring")
    for a, s in ((GALLERY["from"], -1), (GALLERY["to"], 1)):
        slab(r - 0.05, INNER + 0.2, a - 0.35 + s * 0.35, a + 0.35 + s * 0.35, LANTERN, sill + 0.045, c["red"], step=1, name="jamb")
        slab(r - 0.025, r + 0.03, a - 0.35 + s * 0.35, a + 0.35 + s * 0.35, sill + 0.045, mid - 0.02, c["red"], step=1, name="doorpost")
    for a in (GALLERY["from"] + 0.08, GALLERY["to"] - 0.08):
        upright(r - 0.031, a, LANTERN + 0.012, mid - 0.02, 0.034, 0.014, c["red"], name="doorstop")
    bowed(r - 0.031, GALLERY["from"], GALLERY["to"], mid - 0.03, 0.034, 0.014, c["red"], name="doorstop")
    slab(r - 0.09, INNER + 0.22, GALLERY["from"], GALLERY["to"], LANTERN - 0.02, LANTERN + 0.012, c["dull"], step=3, name="threshold")
    for k in range(panes):
        a = 360 * (k + 0.5) / panes
        p, q = Vector(polar(r, a, sill)), Vector(polar(r, a, head))
        box((0.06, 0.035, head - sill), (p + q) / 2, c["red"], rot=(0, 0, a), bevel=0.006)
        for low, high in ((sill + 0.06, mid - 0.02), (mid + 0.02, head - 0.02)):
            b = a + 360 / panes
            gateway = low < mid and a < GALLERY["from"] < b
            for left, right in ((a, GALLERY["from"] - 0.7), (GALLERY["to"] + 0.7, b)) if gateway else ((a, b),):
                pane = [polar(r, left + (right - left) * i / 4, z) for i in range(5) for z in (low, high)]
                mesh_object("pane", pane, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], [(i / 4, z) for i in range(5) for z in (0, 1)], c["glass"])
    dome = [(INNER + 0.05, head), (INNER - 0.25, head + 0.42), (2.3, head + 0.92), (1.3, head + 1.32), (0.35, head + 1.52), (0, head + 1.54)]
    for (r0, z0), (r1, z1) in zip(dome, dome[1:]):
        ring(r0, 0, 360, z0, z1, c["white"], r1=max(r1, 0.001), step=5, name="dome")
    for k in range(panes // 2):
        a = 360 * (k + 0.25) / (panes // 2)
        tube([Vector(polar(max(rr - 0.03, 0.04), a, zz - 0.02)) for rr, zz in dome], 0.022, c["red"], resolution=3)
    post, raised = LANTERN, 0.41
    lathe([(0, 0), (0.52, 0), (0.54, 0.03), (0.5, 0.06), (0.34, 0.1), (0.24, 0.2), (0.2, 0.5), (0.2, 0.62 + raised * 0.6), (0.24, 0.62 + raised), (0.4, 0.7 + raised), (0.62, 0.74 + raised), (0.64, 0.78 + raised), (0.6, 0.8 + raised), (0, 0.8 + raised)], (CENTRE, 0, post), c["rail"], segments=72, name="pedestal")
    for z in (0.2, 0.62 + raised):
        torus(0.235, 0.014, (CENTRE, 0, post + z), c["brass"], segments=60, sides=10)
    middle = post + 0.86 + raised + 0.875
    turning = join_leaf(great_lens(middle, c), "greatlens", (CENTRE, 0, middle))
    turning["probe"] = True
    turning.visible_shadow = turning.visible_diffuse = False
    lathe([(0, -0.87), (0.16, -0.87), (0.16, -0.84), (0.05, -0.8), (0.04, -0.45), (0.075, -0.42), (0.08, -0.2), (0.05, -0.17), (0.034, -0.1), (0.034, -0.075), (0, -0.075)], (CENTRE, 0, middle), c["brass"], segments=40, name="burner")
    light("POINT", (CENTRE, 0, middle), 90, (1.0, 0.84, 0.6), 0.3)
    return turning, Vector((CENTRE, 0, middle))


def sea_door(c):
    """Three planks thick, with iron straps, opening outward."""
    u, half, tall = DOORWAY["out"], DOORWAY["half"] - 0.004, DOORWAY["tall"] - 0.02
    parts = []
    oak = material("seadoor", scan="medieval_wood", tile=1.5, mapping="grain")
    for k in range(5):
        a = -half + 2 * half * k / 5
        parts.append(span(u, a + 0.002, 0.012, u + 0.06, a + 2 * half / 5 - 0.002, tall, oak, bevel=0.006))
    for z in (0.32, 1.06, 1.82):
        parts.append(span(u - 0.026, -half + 0.03, z - 0.07, u, half - 0.03, z + 0.07, c["oak"], bevel=0.008))
        parts.append(span(u + 0.06, -half + 0.02, z - 0.03, u + 0.067, half - 0.12, z + 0.03, c["iron"], bevel=0.002))
        parts.append(studs([(u - 0.026, -half + 0.1 + 0.16 * k, z) for k in range(6)], (-1, 0, 0), 0.011, c["iron"]))
    for face, side in ((u - 0.026, -1), (u + 0.06, 1)):
        parts.append(span(face, half - 0.13, 0.92, face + side * 0.008, half - 0.05, 1.2, c["iron"], bevel=0.003))
        ring_ = torus(0.042, 0.007, (face + side * 0.02, half - 0.09, 1.04), c["iron"], rot=(0, 90, 0), segments=32, sides=10)
        parts.append(ring_)
    return join_leaf(parts, "door_sea", (u, -half, 0))


def inner_leaf(c):
    """The tower's side of the hotel's door."""
    parts = []
    for k in range(6):
        v = -0.45 + 0.15 * k
        parts.append(span(0.0, v + 0.0015, 0.012, 0.022, v + 0.1485, 2.09, c["board"], bevel=0.003))
    for z in (0.22, 1.05, 1.88):
        parts.append(span(0.02, -0.43, z - 0.06, 0.042, 0.43, z + 0.06, c["oak"], bevel=0.006))
    parts.append(span(0.022, 0.31, 0.93, 0.048, 0.4, 1.2, c["dull"], bevel=0.004))
    parts.append(sphere(0.03, (0.085, 0.355, 1.06), c["brass"], segments=22)), parts.append(cylinder(0.011, 0.05, (0.055, 0.355, 1.06), c["brass"], rot=(0, 90, 0), segments=14))
    return join_leaf(parts, "door_101_inner", (0, -0.455, 0))


def house():
    c = stuff()
    walls(c), wainscot(c), floors(c), stair(c), under_stair(c), box_bed(c), armchair(c), table(c), wall_things(c), rug(c), store(c), stowage(c)
    spout = stove(c)
    lamp, hook, flame = hanging_lamp(c)
    lens, beacon = lamp_room(c)
    door = sea_door(c)
    return c, [door, gallery_door(c), lamp, lens, inner_leaf(c), *adrift()], {"spout": spout, "hook": hook, "hanging": flame, "beacon": beacon, "flames": flames}
