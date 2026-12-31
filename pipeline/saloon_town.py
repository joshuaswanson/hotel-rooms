"""Main Street: the saloon's front and porch, nine shops, a livery barn, a church, and what people left standing about."""

from contextlib import contextmanager

import numpy as np
from mathutils.bvhtree import BVHTree
from kit import *
from kit import _link
from ryokan_yard import join_parts, moved, sweep
from saloon_house import prop, turned
from saloon_plan import *
from trimmings import sheet

rng = random.Random(23)
WIDE = 6.7
STEED = place((15.35, -3.75, STREET), (0, 0, 187))


def paints():
    siding = lambda name, tile=2.4: material(name, scan=name, tile=tile, mapping="world", bump=1.0)
    trim = lambda name, colour: material(name, colour, 0.75)
    return {
        **{name: siding(name) for name in ("creamsiding", "bluesiding", "ochresiding", "greysiding", "greensiding", "redsiding", "saloonsiding")},
        "townbrick": material("townbrick", scan="brown_brick_02", tile=1.9, mapping="world"),
        "greentrim": trim("greentrim", (0.05, 0.11, 0.075)), "creamtrim": trim("creamtrim", (0.55, 0.48, 0.34)), "redtrim": trim("redtrim", (0.22, 0.04, 0.03)), "browntrim": trim("browntrim", (0.10, 0.055, 0.03)),
        "deck": material("boardwalk", scan="weathered_brown_planks", tile=1.8, mapping="grain", bump=1.2),
        "post": material("townpost", scan="weathered_planks", tile=1.4, mapping="grain"),
        "roof": material("shakeroof", scan="roof_planks", tile=2.2, mapping="world"),
        "tin": material("tinroof", scan="corrugated_iron", tile=1.8, mapping="world"),
        "rust": material("rustediron", scan="rusty_metal_sheet", tile=1.4),
        "dirt": material("streetdirt", scan="dirt_floor", tile=3.2, mapping="world", bump=1.3),
        "desert": material("desertsand", scan="dirt_floor", tile=7.0, mapping="world"),
        "pane": material("shoppane", (0.018, 0.017, 0.016), 0.08, coat=0.8),
        "blind": material("shopblind", (0.42, 0.35, 0.22), 0.9),
        "lamp": material("shoplight", (0.9, 0.55, 0.25), 0.8, glow=(1.0, 0.5, 0.18), power=0.4),
        "iron": material("townironwork", (0.035, 0.032, 0.03), 0.6, 0.5),
        "rope": material("hemp", (0.40, 0.29, 0.15), 0.9),
        "hay": material("hay", (0.46, 0.33, 0.12), 0.95),
        "sack": material("grainsack", scan="hessian_230", tile=0.4),
        "water": material("troughwater", (0.03, 0.035, 0.03), 0.04, coat=1.0),
        "cactus": material("saguaro", (0.10, 0.16, 0.06), 0.7),
        "white": material("churchwhite", scan="creamsiding", tile=2.4, mapping="world"),
    }


@contextmanager
def standing(frame):
    """Whatever is built inside is moved by `frame`."""
    before = set(bpy.data.objects)
    yield
    moved([o for o in bpy.data.objects if o not in before], frame)


def hole_wall(x0, x1, y0, y1, z0, z1, holes, mat):
    """A wall along x, `holes` being (x0, x1, z0, z1) from left to right without overlap."""
    at = x0
    for a, b, low, high in sorted(holes):
        span(at, y0, z0, a, y1, z1, mat, bevel=0)
        if low > z0:
            span(a, y0, z0, b, y1, low, mat, bevel=0)
        if high < z1:
            span(a, y0, high, b, y1, z1, mat, bevel=0)
        at = b
    span(at, y0, z0, x1, y1, z1, mat, bevel=0)


def pane(x0, x1, z0, z1, m, trim, bars=(2, 2), blind=0.0, lit=False, deep=0.1):
    """A sash window set back in a wall whose face is y = 0, looking along +y."""
    span(x0, -deep - 0.02, z0, x1, -deep, z1, m["lamp" if lit else "pane"], bevel=0)
    if blind:
        span(x0, -deep, z1 - (z1 - z0) * blind, x1, -deep + 0.008, z1, m["blind"], bevel=0)
    wide = 0.045
    for a, b, s, t in ((x0, x1, z0, z0 + wide), (x0, x1, z1 - wide, z1), (x0, x0 + wide, z0, z1), (x1 - wide, x1, z0, z1)):
        span(a, -deep, s, b, -deep + 0.05, t, m[trim], bevel=0.004)
    for k in range(1, bars[0]):
        x = x0 + (x1 - x0) * k / bars[0]
        span(x - 0.013, -deep, z0, x + 0.013, -deep + 0.035, z1, m[trim], bevel=0.003)
    for k in range(1, bars[1]):
        z = z0 + (z1 - z0) * k / bars[1]
        span(x0, -deep, z - 0.018, x1, -deep + 0.04, z + 0.018, m[trim], bevel=0.003)
    for a in (x0 - 0.09, x1):
        span(a, 0, z0 - 0.02, a + 0.09, 0.025, z1 + 0.02, m[trim], bevel=0.005)
    span(x0 - 0.13, 0, z1, x1 + 0.13, 0.05, z1 + 0.13, m[trim], bevel=0.008)
    span(x0 - 0.12, -deep, z0 - 0.05, x1 + 0.12, 0.07, z0, m[trim], bevel=0.008)


def shop_door(x, wide, z0, tall, m, trim, deep=0.3):
    x0, x1 = x - wide / 2, x + wide / 2
    span(x0, -deep - 0.04, z0, x1, -deep, z0 + tall, m[trim], bevel=0)
    for leaf in ((x0, x), (x, x1)) if wide > 1.3 else ((x0, x1),):
        a, b = leaf
        span(a + 0.12, -deep, z0 + 1.0, b - 0.12, -deep + 0.006, z0 + tall - 0.14, m["pane"], bevel=0)
        for s, t in ((z0, z0 + 0.16), (z0 + 0.85, z0 + 1.0), (z0 + tall - 0.14, z0 + tall)):
            span(a + 0.01, -deep, s, b - 0.01, -deep + 0.03, t, m[trim], bevel=0.005)
        for s in (a + 0.01, b - 0.12):
            span(s, -deep, z0, s + 0.11, -deep + 0.03, z0 + tall, m[trim], bevel=0.005)
        sphere(0.028, (b - 0.065, -deep + 0.06, z0 + 0.95), bpy.data.materials["agedbrass"] if "agedbrass" in bpy.data.materials else m["iron"], segments=14)
    for s in (x0 - 0.09, x1):
        span(s, 0, z0, s + 0.09, 0.028, z0 + tall + 0.02, m[trim], bevel=0.005)
    span(x0 - 0.14, 0, z0 + tall, x1 + 0.14, 0.055, z0 + tall + 0.14, m[trim], bevel=0.008)


CORNICE = [(0, 0), (0.05, 0.02), (0.07, 0.09), (0.16, 0.13), (0.2, 0.2), (0.24, 0.22), (0.24, 0.27), (0, 0.27)]


def cornice(x0, x1, z, m, trim, brackets=True):
    moulding([(-a, b) for a, b in CORNICE], (x0 - 0.06, 0, z), (x1 + 0.06, 0, z), m[trim])
    if brackets:
        count = max(2, round((x1 - x0) / 0.62))
        for k in range(count + 1):
            x = x0 + 0.08 + (x1 - x0 - 0.16) * k / count
            span(x - 0.035, 0, z - 0.2, x + 0.035, 0.12, z + 0.1, m[trim], bevel=0.02)


def outline(half, base, top, crown):
    """The silhouette of a false front, counter-clockwise from its lower left."""
    if crown == "stepped":
        a, b = half * 0.52, top + 0.75
        return [(-half, base), (half, base), (half, top), (a, top), (a, b), (-a, b), (-a, top), (-half, top)]
    if crown == "arched":
        ring = [(half * 0.55 * math.cos(t), top + 0.85 * math.sin(t)) for t in [math.pi * k / 24 for k in range(25)]]
        return [(-half, base), (half, base), (half, top), *ring, (-half, top)]
    return [(-half, base), (half, base), (half, top), (-half, top)]


def false_front(half, base, top, crown, m, siding, trim, sign, sign_z, sign_wide, ratio=5.333, holes=()):
    """The part of the front above the porch, its cornice following the crown, with the shop's name on it."""
    ring = outline(half, base, top, crown)
    plate(ring, 0.16, Matrix(((1, 0, 0, 0), (0, 0, -1, -0.08), (0, 1, 0, 0), (0, 0, 0, 1))), m[siding], holes=holes, bevel=0, name="falsefront")
    if crown == "stepped":
        a = half * 0.52
        cornice(-half, -a, top - 0.2, m, trim), cornice(a, half, top - 0.2, m, trim), cornice(-a, a, top + 0.55, m, trim)
        for x in (-a, a):
            span(x - 0.05, -0.16, top - 0.2, x + 0.05, 0.05, top + 0.6, m[trim], bevel=0.01)
    elif crown == "arched":
        a = half * 0.55
        cornice(-half, -a, top - 0.2, m, trim), cornice(a, half, top - 0.2, m, trim)
        points = [Vector((a * 1.02 * math.cos(t), 0.05, top - 0.02 + 0.87 * math.sin(t))) for t in [math.pi * k / 32 for k in range(33)]]
        tube(points, 0.09, m[trim], smooth_path=False, resolution=4)
    else:
        cornice(-half, half, top - 0.24, m, trim)
    tall = sign_wide / ratio
    span(-sign_wide / 2 - 0.07, 0, sign_z - tall / 2 - 0.07, sign_wide / 2 + 0.07, 0.05, sign_z + tall / 2 + 0.07, m[trim], bevel=0.012)
    picture((0, 0.054, sign_z), sign_wide, tall, (0, 1, 0), material(sign, rough=0.8, image=sign), name="sign")


def awning(x0, x1, y1, z0, z1, floor, m, trim, posts, roof="roof", rail=()):
    """A porch roof on posts: `z0` at the wall, `z1` at the eave."""
    pitch = math.degrees(math.atan2(z0 - z1, y1))
    long = math.hypot(y1 + 0.18, (z0 - z1) * (y1 + 0.18) / y1)
    mid = (y1 + 0.18) / 2
    box((x1 - x0 + 0.3, long, 0.035), ((x0 + x1) / 2, mid, z0 - (z0 - z1) * mid / y1), m[roof], rot=(-pitch, 0, 0), bevel=0.004)
    count = round((x1 - x0) / 0.8)
    for k in range(count + 1):
        x = x0 + 0.05 + (x1 - x0 - 0.1) * k / count
        box((0.05, long - 0.06, 0.1), (x, mid - 0.02, z0 - (z0 - z1) * mid / y1 - 0.065), m["post"], rot=(-pitch, 0, 0), bevel=0.006)
    span(x0 - 0.05, y1 - 0.07, z1 - 0.28, x1 + 0.05, y1 + 0.05, z1 - 0.13, m[trim], bevel=0.01)
    for x in posts:
        span(x - 0.055, y1 - 0.065, floor, x + 0.055, y1 + 0.045, z1 - 0.27, m[trim], bevel=0.012)
        span(x - 0.075, y1 - 0.085, floor, x + 0.075, y1 + 0.065, floor + 0.16, m[trim], bevel=0.01)
        for side in (-1, 1):
            if x0 - 0.02 <= x + side * 0.42 <= x1 + 0.02:
                tube([(x + side * 0.05, y1 - 0.01, z1 - 0.72), (x + side * 0.13, y1 - 0.01, z1 - 0.45), (x + side * 0.4, y1 - 0.01, z1 - 0.28)], 0.026, m[trim], resolution=3)
    for a, b in rail:
        for z in (floor + 0.16, floor + 0.9):
            span(a, y1 - 0.045, z - 0.03, b, y1 + 0.025, z + 0.03, m[trim], bevel=0.008)
        many = round((b - a) / 0.15)
        for k in range(1, many):
            turned((a + (b - a) * k / many, y1 - 0.01, floor + 0.18), (a + (b - a) * k / many, y1 - 0.01, floor + 0.88), (0.02, 0.022, 0.012, 0.022, 0.014, 0.02), m[trim], 8)


def planks(x0, x1, y0, y1, top, mat, wide=0.19, across=True):
    """Decking; `across` boards run along y."""
    low, high = (x0, x1) if across else (y0, y1)
    count = round((high - low) / wide)
    for k in range(count):
        a, b = low + (high - low) * k / count + 0.004, low + (high - low) * (k + 1) / count - 0.004
        drop = rng.uniform(-0.004, 0.004)
        spots = (a, y0, top - 0.05, b, y1, top + drop) if across else (x0, a, top - 0.05, x1, b, top + drop)
        span(*spots, mat, bevel=0.005, segments=1)


def saloon_front(m):
    """Built facing +y with the doors at x = 0, then turned to look down the street."""
    (w0, w1), (s0, s1) = WINDOW["v"], WINDOW["z"]
    half, lintel, trim = ENTRY["half"], ENTRY["top"], "redtrim"
    (l0, l1), (t0, t1) = LOFT["v"], LOFT["z"]
    turn = Matrix(((0, 1, 0, FRONT + WALL), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    with standing(turn):
        hole_wall(-WIDE, WIDE, -0.12, 0, STREET - 0.1, 3.5, [(-w1, -w0, s0, s1), (-half, half, -0.02, lintel), (w0, w1, s0, s1)], m["saloonsiding"])
        for a, b in ((-w1, -w0), (w0, w1)):
            for x in (a - 0.1, b):
                span(x, 0, s0 - 0.02, x + 0.1, 0.03, s1 + 0.02, m[trim], bevel=0.006)
            span(a - 0.16, 0, s1, b + 0.16, 0.06, s1 + 0.15, m[trim], bevel=0.01)
            span(a - 0.14, 0, s0 - 0.06, b + 0.14, 0.09, s0, m[trim], bevel=0.01)
        for x in (-half - 0.12, half):
            span(x, -0.14, 0, x + 0.12, 0.035, lintel + 0.02, m[trim], bevel=0.006)
        span(-half - 0.2, 0, lintel, half + 0.2, 0.07, lintel + 0.18, m[trim], bevel=0.012)
        false_front(WIDE, 3.5, 7.1, "stepped", m, "saloonsiding", trim, "sign_saloon", 6.35, 6.7, holes=[[(a, t0), (b, t0), (b, t1), (a, t1)] for a, b in ((-l1, -l0), (l0, l1))])
        for a, b in ((-l1, -l0), (l0, l1)):
            for x in (a - 0.09, b):
                span(x, 0, t0 - 0.02, x + 0.09, 0.025, t1 + 0.02, m[trim], bevel=0.005)
            span(a - 0.13, 0, t1, b + 0.13, 0.05, t1 + 0.13, m[trim], bevel=0.008), span(a - 0.12, -0.05, t0 - 0.05, b + 0.12, 0.07, t0, m[trim], bevel=0.008)
        for x in (-4.6, 4.6):
            pane(x - 0.5, x + 0.5, t0, t1, m, trim, (2, 2), 0.35 if x < 0 else 0.6, deep=-0.012)
        awning(-WIDE, WIDE, PORCH - FRONT - WALL, 3.55, 3.05, 0, m, trim, (-WIDE + 0.1, -4.0, -1.35, 1.35, 4.0, WIDE - 0.1), rail=((-WIDE + 0.16, -4.05), (-3.95, -1.4), (1.4, 3.95), (4.05, WIDE - 0.16)))
        eave = PORCH - FRONT - WALL
        picture((0, eave + 0.058, 2.845), 3.4, 0.2656, (0, 1, 0), material("sign_liquors", rough=0.8, image="sign_liquors"), name="sign")
        planks(-WIDE, WIDE, 0, eave + 0.06, 0, m["deck"])
        for x in (-WIDE + 0.02, WIDE - 0.02):
            span(x - 0.05, 0, STREET - 0.1, x + 0.05, eave, -0.05, m["post"], bevel=0.005)
        for a, b in ((-WIDE, -1.3), (1.3, WIDE)):
            for k in range(3):
                span(a, eave - 0.02, STREET + 0.0 + 0.125 * k, b, eave + 0.02, STREET + 0.12 + 0.125 * k, m["post"], bevel=0.005)
        for k, z in enumerate((-0.14, -0.28)):
            planks(-1.3, 1.3, eave + 0.05 + 0.3 * k, eave + 0.38 + 0.3 * k, z, m["deck"], 0.16, across=False)
            span(-1.3, eave + 0.03 + 0.3 * k, STREET - 0.05, 1.3, eave + 0.06 + 0.3 * k, z - 0.02 + 0.12, m["post"], bevel=0.004)
        for x in (-1.32, 1.32):
            span(x - 0.04, eave, STREET - 0.05, x + 0.04, eave + 0.68, -0.29, m["post"], bevel=0.005)
        span(-2.35, 0.12, 0.4, -4.35, 0.52, 0.44, m["deck"], bevel=0.006)
        for x in (-2.5, -4.2):
            span(x - 0.03, 0.14, 0, x + 0.03, 0.5, 0.4, m["post"], bevel=0.005)
    for side in (-1, 1):
        hall, eave = HALF + 0.16, 2.95
        span(0, side * WIDE - 0.06, STREET - 0.1, FRONT + WALL - 0.1, side * WIDE + 0.06, eave, m["saloonsiding"], bevel=0)
        span(-0.1, *sorted((side * hall, side * WIDE))[:1], STREET - 0.1, 0, *sorted((side * hall, side * WIDE))[1:], eave, m["saloonsiding"], bevel=0)
        span(-0.1, side * hall - 0.05, eave, FRONT + WALL - 0.1, side * hall + 0.05, CEILING + 0.25, m["saloonsiding"], bevel=0)
        lean = [(-0.25, side * hall, 3.5), (FRONT + 0.05, side * hall, 3.5), (FRONT + 0.05, side * (WIDE + 0.25), eave - 0.05), (-0.25, side * (WIDE + 0.25), eave - 0.05)]
        quad(lean if side < 0 else lean[::-1], m["tin"], "leanto")
    span(-0.3, -HALF - 0.4, CEILING + 0.25, FRONT + 0.05, HALF + 0.4, CEILING + 0.33, m["tin"], bevel=0)
    porch = [(-WIDE, -1.3), (1.3, WIDE)]
    for a, b in porch:
        collider(PORCH - 0.06, a, PORCH + 0.05, b)
    for side in (-1, 1):
        collider(FRONT + WALL, side * WIDE - 0.1, PORCH, side * WIDE + 0.1)
        collider(PORCH, side * 1.36 - 0.05, PORCH + 0.66, side * 1.36 + 0.05)
    collider(FRONT + WALL, 2.3, FRONT + WALL + 0.52, 4.4)


def swinging_sign(m):
    parts = [span(-0.03, -0.45, -0.72, 0.03, 0.45, -0.12, m["browntrim"], bevel=0.01)]
    board = material("sign_swing", rough=0.8, image="sign_swing")
    parts += [picture((s * 0.032, 0, -0.42), 0.84, 0.56, (s, 0, 0), board) for s in (-1, 1)]
    for v in (-0.36, 0.36):
        for k in range(3):
            link = torus(0.017, 0.004, (0, v, -0.02 - 0.042 * k), m["iron"], rot=(90, 0, 90 * (k % 2)), segments=12, sides=5)
            parts.append(link)
    at = Vector((PORCH - 0.02, 4.9, 2.76))
    sign = join_parts(parts, "swingsign", at)
    sign["keep_uv"] = True
    return sign, at


def shop(name, side, u0, u1, tall, siding, trim, crown, _text, m):
    half, floor, eave = (u1 - u0) / 2, BOARDWALK, FACADE - KERB
    frame = Matrix.Translation(((u0 + u1) / 2, side * FACADE, 0)) @ Matrix.Rotation(math.pi if side > 0 else 0, 4, "Z")
    wide, two = 2 * half, tall > 6.4
    with standing(frame):
        door = 0.0 if wide > 7 else -half * 0.42 if name in ("barber", "sheriff") else 0.0
        entry = 1.5 if wide > 8 else 1.05
        gap = 0.45
        holes, spots = [(door - entry / 2, door + entry / 2, floor, floor + 2.2)], []
        for a, b in ((-half + gap, door - entry / 2 - gap), (door + entry / 2 + gap, half - gap)):
            if b - a > 0.8:
                many = 2 if b - a > 3.2 else 1
                for k in range(many):
                    p, q = a + (b - a) * k / many + 0.12 * (k > 0), a + (b - a) * (k + 1) / many - 0.12 * (k < many - 1)
                    low = floor + (1.0 if name in ("sheriff", "bank", "telegraph") else 0.62)
                    holes.append((p, q, low, floor + 2.35)), spots.append((p, q, low))
        hole_wall(-half, half, -0.16, 0, STREET - 0.1, floor + 3.0, holes, m[siding])
        shop_door(door, entry, floor, 2.2, m, trim)
        for k, (a, b, low) in enumerate(spots):
            pane(a, b, low, floor + 2.35, m, trim, (max(2, round((b - a) / 0.55)), 3 if low < 0.6 else 2), 0.3 if k % 2 else 0, lit=name in ("hotel", "general", "telegraph") and k == 0)
            if name == "sheriff":
                for j in range(1, 7):
                    x = a + (b - a) * j / 7
                    tube([(x, 0.0, low), (x, 0.0, floor + 2.35)], 0.011, m["iron"], smooth_path=False, resolution=2)
        ratio, room = 5.333, wide * (0.9 if crown == "flat" else 0.84)
        long = min(room, 5.6 if two else 4.6)
        z = tall - 0.75 if crown != "flat" else tall - 0.95
        false_front(half, floor + 3.0, tall, crown, m, siding, trim, f"sign_{name}", z, long)
        if two:
            count = max(2, round(wide / 2.2))
            for k in range(count):
                x = -half + wide * (k + 0.5) / count
                pane(x - 0.42, x + 0.42, 3.65 if tall < 9 else 3.9, min(z - long / ratio / 2 - 0.3, 5.4), m, trim, (2, 2), 0.25 + 0.2 * (k % 3), lit=name == "hotel" and k == 2, deep=-0.012)
            if tall > 9:
                for k in range(count):
                    x = -half + wide * (k + 0.5) / count
                    pane(x - 0.4, x + 0.4, 6.1, 7.45, m, trim, (2, 2), 0.5, deep=-0.012)
        posts = [-half + 0.1 + (wide - 0.2) * k / max(2, round(wide / 2.6)) for k in range(max(2, round(wide / 2.6)) + 1)]
        awning(-half, half, eave, floor + 3.05, floor + 2.7, floor, m, trim, posts, "tin" if name in ("sheriff", "assay", "drygoods") else "roof")
        planks(-half - 0.02, half + 0.02, 0, eave + 0.08, floor, m["deck"], 0.2)
        span(-half, eave - 0.02, STREET - 0.1, half, eave + 0.03, floor - 0.05, m["post"], bevel=0.005)
        body = tall - (1.5 if crown == "flat" else 1.0)
        for x in (-half + 0.05, half - 0.05):
            span(x - 0.05, -9, STREET - 0.1, x + 0.05, -0.1, body - 0.4, m[siding], bevel=0)
        span(-half, -9.05, STREET - 0.1, half, -8.95, body, m[siding], bevel=0)
        box((wide + 0.2, 9.2, 0.06), (0, -4.6, body - 0.2), m["tin"], rot=(2.6, 0, 0), bevel=0)
        for x in posts:
            x_, y_ = (frame @ Vector((x, eave, 0))).xy
            collider(x_ - 0.07, y_ - 0.07, x_ + 0.07, y_ + 0.07)
    return frame


def barrel(at, turn=0.0, mat=None):
    keg = scanned("wine_barrel_01", at, (0, 0, turn), 0.95, only=("wine_barrel_01",), skip=("bung",), ratio=0.3)
    collider(at[0] - 0.34, at[1] - 0.34, at[0] + 0.34, at[1] + 0.34)
    return keg


def hitch(u0, v0, u1, v1, m):
    for u, v in ((u0, v0), (u1, v1)):
        cylinder(0.065, 1.25, (u, v, STREET + 0.5), m["post"], segments=12, top=0.055)
    a, b = Vector((u0, v0, STREET + 0.98)), Vector((u1, v1, STREET + 0.98))
    way = (b - a).normalized()
    sweep([([a - way * 0.2, a.lerp(b, 0.3) - Vector((0, 0, 0.012)), a.lerp(b, 0.7) - Vector((0, 0, 0.012)), b + way * 0.2], [0.05, 0.047, 0.05, 0.045])], m["post"], lambda r: 12, "hitchrail", 0.6)
    collider(min(u0, u1) - 0.07, min(v0, v1) - 0.07, max(u0, u1) + 0.07, max(v0, v1) + 0.07)


def trough(u, v, turn, m):
    with standing(place((u, v, STREET), (0, 0, turn))):
        for y in (-0.27, 0.27):
            box((1.8, 0.05, 0.42), (0, y, 0.33), m["post"], bevel=0.008)
        for x in (-0.86, 0.86):
            box((0.05, 0.5, 0.4), (x, 0, 0.33), m["post"], bevel=0.008)
        for x in (-0.6, 0.6):
            box((0.1, 0.72, 0.13), (x, 0, 0.065), m["post"], bevel=0.008)
        box((1.7, 0.5, 0.02), (0, 0, 0.44), m["water"], bevel=0)
    wide = (0.95, 0.38) if turn % 180 == 0 else (0.38, 0.95)
    collider(u - wide[0], v - wide[1], u + wide[0], v + wide[1])


def sacks(at, count, m):
    for k in range(count):
        row = k // 3
        cushion((0.62, 0.4, 0.2), Vector(at) + Vector((0.02 * k, (k % 3) * 0.42 - 0.42 + 0.2 * row, 0.1 + 0.17 * row)), m["sack"], rot=(0, 0, rng.uniform(-9, 9)), puff=0.5, wrinkle=0.02, resolution=10, seed=k + 60)


def bale(at, turn, m):
    box((1.0, 0.48, 0.42), Vector(at) + Vector((0, 0, 0.21)), m["hay"], rot=(0, 0, turn), bevel=0.05, segments=2)
    with standing(place(at, (0, 0, turn))):
        for x in (-0.26, 0.26):
            tube([(x, -0.245, 0.0), (x, -0.245, 0.425), (x, 0.245, 0.425), (x, 0.245, 0.0)], 0.006, m["rope"], smooth_path=False, resolution=1)
        blades = []
        for _ in range(90):
            p = Vector((rng.uniform(-0.5, 0.5), rng.choice((-0.24, 0.24)), rng.uniform(0.02, 0.42))) if rng.random() < 0.6 else Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.24, 0.24), 0.42))
            way = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.8))).normalized() * rng.uniform(0.05, 0.12)
            blades.append(([p, p + way], [0.0025, 0.0015]))
        sweep(blades, m["hay"], lambda r: 3, "straw", 0.1)


def wheel(at, radius, rot, m):
    with standing(place(at, rot)):
        torus(radius, 0.035, (0, 0, 0), m["post"], segments=48, sides=8)
        cylinder(0.09, 0.2, (0, 0, 0), m["post"], segments=18)
        for k in range(12):
            a = math.tau * k / 12
            turned((0.07 * math.cos(a), 0.07 * math.sin(a), 0), ((radius - 0.02) * math.cos(a), (radius - 0.02) * math.sin(a), 0), (0.022, 0.018, 0.02), m["post"], 8)


def livery(m):
    """The big barn that closes the left of the street."""
    u0, u1, v = LIVERY[0], LIVERY[1], LIVERY[2]
    half, tall, peak = (u1 - u0) / 2, 5.2, 8.6
    with standing(Matrix.Translation(((u0 + u1) / 2, v, 0)) @ Matrix.Rotation(math.pi, 4, "Z")):
        ring = [(-half, STREET - 0.1), (-1.7, STREET - 0.1), (-1.7, 3.2), (1.7, 3.2), (1.7, STREET - 0.1), (half, STREET - 0.1), (half, tall), (half * 0.45, peak - 0.5), (0, peak), (-half * 0.45, peak - 0.5), (-half, tall)]
        plate(ring, 0.16, Matrix(((1, 0, 0, 0), (0, 0, -1, -0.08), (0, 1, 0, 0), (0, 0, 0, 1))), m["redsiding"], bevel=0, name="barnfront")
        for a, b in (((-half - 0.3, tall - 0.2), (-half * 0.45, peak - 0.45)), ((-half * 0.45, peak - 0.45), (0, peak + 0.08)), ((0, peak + 0.08), (half * 0.45, peak - 0.45)), ((half * 0.45, peak - 0.45), (half + 0.3, tall - 0.2))):
            a, b = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
            box(((b - a).length + 0.04, 10.6, 0.07), (a + b) / 2 + Vector((0, -5, 0.04)), m["roof"], rot=(0, -math.degrees(math.atan2(b.z - a.z, b.x - a.x)), 0), bevel=0)
        span(-1.7, -3.5, STREET, 1.7, -3.4, 3.2, m["browntrim"], bevel=0)
        for s in (-1, 1):
            with standing(place((s * 1.72, 0.05, 0), (0, 0, s * 24))):
                a, b = (0, 1.66) if s > 0 else (-1.66, 0)
                span(a, 0, STREET + 0.04, b, 0.05, 3.15, m["redsiding"], bevel=0.005)
                for z in (STREET + 0.1, 1.35, 2.95):
                    span(a, 0.05, z, b, 0.075, z + 0.16, m["creamtrim"], bevel=0.005)
        span(-0.7, 0, 4.6, 0.7, 0.03, 6.0, m["browntrim"], bevel=0.01)
        for a, b, s, t in ((-0.8, 0.8, 4.5, 4.62), (-0.8, 0.8, 5.98, 6.1), (-0.8, -0.68, 4.5, 6.1), (0.68, 0.8, 4.5, 6.1)):
            span(a, 0.02, s, b, 0.055, t, m["creamtrim"], bevel=0.005)
        span(-0.06, -0.3, 7.2, 0.06, 1.3, 7.34, m["post"], bevel=0.01)
        tube([(0, 1.15, 7.2), (0, 1.15, 6.3)], 0.014, m["rope"], smooth_path=False)
        picture((0, 0.02, 3.78), 5.0, 0.9375, (0, 1, 0), material("sign_livery", rough=0.8, image="sign_livery"), name="sign")
        for s in (-1, 1):
            span(s * half - 0.05, -10, STREET - 0.1, s * half + 0.05, 0, tall, m["redsiding"], bevel=0)
    middle = (u0 + u1) / 2
    bale((middle - 3.0, v - 0.7, STREET), 8, m), bale((middle - 4.1, v - 0.75, STREET), -6, m), bale((middle - 3.5, v - 0.7, STREET + 0.42), 3, m)
    wheel((middle + 3.2, v - 0.14, STREET + 0.6), 0.6, (76, 0, 0), m)


def church(m):
    u, v = CHURCH
    with standing(Matrix.Translation((u, v, 0)) @ Matrix.Rotation(math.radians(38), 4, "Z")):
        span(-3, -11, STREET - 0.1, 3, 0, 4.2, m["white"], bevel=0)
        plate([(-3.05, 4.15), (3.05, 4.15), (0, 7.2)], 0.12, Matrix(((1, 0, 0, 0), (0, 0, -1, -0.06), (0, 1, 0, 0), (0, 0, 0, 1))), m["white"], bevel=0)
        for s in (-1, 1):
            a, b = Vector((s * 3.35, 0, 3.8)), Vector((0, 0, 7.3))
            box(((b - a).length, 11.8, 0.08), (a + b) / 2 + Vector((0, -5.4, 0)), m["roof"], rot=(0, s * 46.3, 0), bevel=0)
        span(-1.1, -1.3, STREET, 1.1, 0.75, 8.4, m["white"], bevel=0)
        span(-1.25, -1.45, 8.35, 1.25, 0.9, 8.6, m["creamtrim"], bevel=0.03)
        for x in (-0.9, 0.9):
            for y in (-1.1, 0.55):
                span(x - 0.1, y - 0.1, 8.6, x + 0.1, y + 0.1, 10.3, m["white"], bevel=0.01)
        lathe([(0, 0), (0.42, 0.02), (0.38, 0.12), (0.27, 0.3), (0.22, 0.5), (0.1, 0.6), (0, 0.62)], (0, -0.28, 9.0), bpy.data.materials.get("saloonbrass") or m["iron"], name="bell")
        span(-1.2, -1.4, 10.25, 1.2, 0.85, 10.45, m["creamtrim"], bevel=0.03)
        lathe([(1.62, 0), (0.05, 3.8), (0, 3.8)], (0, -0.28, 10.45), m["roof"], rot=(0, 0, 45), segments=4, name="steeple", smooth=10)
        span(-0.035, -0.31, 14.2, 0.035, -0.25, 15.3, m["creamtrim"], bevel=0.005), span(-0.3, -0.31, 14.85, 0.3, -0.25, 14.92, m["creamtrim"], bevel=0.005)
        with standing(Matrix.Translation((0, 0.75, 0))):
            shop_door(0, 1.4, STREET + 0.25, 2.4, m, "browntrim", deep=-0.02)
            pane(-0.35, 0.35, 5.0, 6.4, m, "creamtrim", (2, 3), deep=-0.012)
        for k in range(2):
            span(-1.2, 0.7, STREET, 1.2, 1.5 - 0.35 * k, STREET + 0.12 + 0.13 * k, m["deck"], bevel=0.01)


def water_tower(m):
    u, v = WATER_TOWER
    for x in (-1.5, 1.5):
        for y in (-1.5, 1.5):
            sweep([([(u + x * 1.15, v + y * 1.15, STREET - 0.1), (u + x * 0.8, v + y * 0.8, 6.6)], [0.13, 0.11])], m["post"], lambda r: 8, "leg", 0.8)
    for z0, z1 in ((0.3, 3.2), (3.4, 6.3)):
        for s in (-1, 1):
            f = lambda z: 1.725 - 0.075 * z
            tube([(u - f(z0), v + s * f(z0), z0), (u + f(z1), v + s * f(z1), z1)], 0.045, m["post"], smooth_path=False, resolution=2), tube([(u + s * f(z0), v + f(z0), z0), (u + s * f(z1), v - f(z1), z1)], 0.045, m["post"], smooth_path=False, resolution=2)
    span(u - 1.9, v - 1.9, 6.6, u + 1.9, v + 1.9, 6.78, m["deck"], bevel=0.01)
    cylinder(1.72, 3.1, (u, v, 8.33), m["roof"], segments=36, bevel=0, top=1.62)
    for z in (7.1, 7.8, 8.6, 9.4):
        torus(1.725 - 0.03 * (z - 6.8), 0.022, (u, v, z), m["iron"], segments=48, sides=6)
    lathe([(1.95, 0), (0.08, 1.25), (0, 1.25)], (u, v, 9.85), m["tin"], segments=24, name="towerroof", smooth=10)


def windmill(m):
    """The tower stands still; its wheel is returned to be turned by the wind."""
    u, v = WINDMILL
    top = 9.5
    for x in (-1, 1):
        for y in (-1, 1):
            tube([(u + x * 1.3, v + y * 1.3, STREET - 0.1), (u + x * 0.16, v + y * 0.16, top)], 0.05, m["post"], smooth_path=False, resolution=2)
    for z in (1.6, 3.6, 5.6, 7.6):
        r = 1.3 - 1.14 * (z - STREET) / (top - STREET)
        ring = [(u + x * r, v + y * r, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        tube([*ring, ring[0]], 0.03, m["post"], smooth_path=False, resolution=2)
    parts = []
    for k in range(18):
        a = 360 * k / 18
        blade = box((0.03, 0.34, 1.0), (0, 0, 0), m["tin"], bevel=0)
        blade.matrix_world = Matrix.Rotation(math.radians(a), 4, "X") @ place((0, 0, 1.05), (0, 0, 28))
        parts.append(blade)
    for r in (0.6, 1.5):
        ring = torus(r, 0.018, (0, 0, 0), m["iron"], rot=(0, 90, 0), segments=48, sides=5)
        parts.append(ring)
    parts.append(cylinder(0.12, 0.3, (0, 0, 0), m["iron"], rot=(0, 90, 0), segments=16))
    hub = Vector((u - 0.4, v, top + 0.1))
    span(u - 0.3, v - 0.1, top - 0.05, u + 1.0, v + 0.1, top + 0.2, m["iron"], bevel=0.02)
    span(u + 1.0, v - 0.012, top - 0.25, u + 2.0, v + 0.012, top + 0.55, m["tin"], bevel=0)
    return join_parts(parts, "windwheel", hub), hub


def telegraph(m):
    poles = [(16.5, -13.4), (29.2, -7.0 - 5.6), (46.0, -12.4), (64.0, -9.0), (92.0, -8.0), (124.0, -7.0), (160.0, -6.0)]
    tips = []
    for u, v in poles:
        z = float(ground(u, v))
        sweep([([(u, v, z - 0.2), (u, v, z + 7.6)], [0.13, 0.09])], m["post"], lambda r: 9, "pole", 0.8)
        for h in (7.0, 6.4):
            span(u - 0.05, v - 0.85, z + h, u + 0.05, v + 0.85, z + h + 0.1, m["post"], bevel=0.01)
            for s in (-0.75, -0.35, 0.35, 0.75):
                cylinder(0.03, 0.1, (u, v + s, z + h + 0.15), m["water"], segments=8)
        tips.append((u, v, z))
    for (u0, v0, z0), (u1, v1, z1) in zip(tips, tips[1:]):
        for h, s in ((7.2, -0.75), (7.2, 0.75), (6.6, -0.35), (6.6, 0.35)):
            tube([(u0 + (u1 - u0) * t, v0 + s + (v1 - v0) * t, z0 + h + (z1 - z0) * t - 4 * 0.028 * (u1 - u0) * t * (1 - t)) for t in [k / 12 for k in range(13)]], 0.009, m["iron"], smooth_path=False, resolution=1)


def cactus(u, v, tall, m, seed):
    """A saguaro: ribbed columns with elbows."""
    rng_, z = random.Random(seed), float(ground(u, v))
    def column(points, radius):
        points = [Vector(p) for p in points]
        path = []
        for a, b in zip(points, points[1:]):
            path += [a.lerp(b, k / 6) for k in range(6)]
        path.append(points[-1])
        vertices, uvs, faces, ribs = [], [], [], 13
        around = ribs * 4
        side = Vector((1, 0.01, 0))
        for k, p in enumerate(path):
            ahead = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
            side = (side - ahead * side.dot(ahead)).normalized()
            up = ahead.cross(side)
            t = k / (len(path) - 1)
            r = radius * (0.82 + 0.18 * min(t * 6, 1)) * max(1 - max(t - 0.86, 0) / 0.14, 0.0) ** 0.5
            for j in range(around):
                a = math.tau * j / around
                deep = r * (0.86 + 0.14 * abs(math.cos(a * ribs / 2)) ** 0.8)
                vertices.append(p + (side * math.cos(a) + up * math.sin(a)) * deep)
                uvs.append((a, t))
        for k in range(len(path) - 1):
            faces += [(k * around + j, k * around + (j + 1) % around, (k + 1) * around + (j + 1) % around, (k + 1) * around + j) for j in range(around)]
        mesh_object("saguaro", vertices, faces, uvs, m["cactus"], 180)
    column([(u, v, z - 0.1), (u, v, z + tall * 0.5), (u + 0.04, v, z + tall)], 0.21)
    for k in range(rng_.randint(1, 3)):
        a, h, long = rng_.uniform(0, math.tau), tall * rng_.uniform(0.35, 0.58), tall * rng_.uniform(0.25, 0.4)
        way = Vector((math.cos(a), math.sin(a), 0))
        base = Vector((u, v, z + h))
        column([base + way * 0.12, base + way * 0.42 + Vector((0, 0, 0.05)), base + way * 0.55 + Vector((0, 0, 0.28)), base + way * 0.56 + Vector((0, 0, 0.28 + long))], 0.13)


def tumbleweed(m):
    rng_, lines = random.Random(3), []
    for _ in range(150):
        axis = Vector([rng_.gauss(0, 1) for _ in range(3)]).normalized()
        start = axis.orthogonal().normalized()
        start.rotate(Matrix.Rotation(rng_.uniform(0, math.tau), 3, axis))
        r, sweep_ = rng_.uniform(0.16, 0.33), rng_.uniform(0.8, 2.4)
        points = []
        for k in range(8):
            p = start.copy()
            p.rotate(Matrix.Rotation(sweep_ * k / 7, 3, axis))
            points.append(p * r * (0.55 + 0.45 * math.sin(math.pi * (0.2 + 0.65 * k / 7))) + axis * 0.05 * math.sin(k + r * 30))
        lines.append((points, [0.0042 - 0.0004 * k for k in range(8)]))
    twig = material("tumbletwig", (0.33, 0.21, 0.10), 0.95)
    weed = sweep(lines, twig, lambda r: 3, "tumbleweed", 0.3)
    weed.location = (30, 0, 30)
    weed["probe"] = True
    weed["keep_uv"] = True
    return weed


def land(m):
    near = np.arange(9.5, 62.01, 0.25)
    us = {"streetdirt": near, "desertsand": np.concatenate([-60 + 69.5 * np.linspace(0, 1, 18), 62 + 200 * np.linspace(0, 1, 60) ** 1.8])}
    vs_near, far = np.arange(-15, 15.01, 0.2), 15 + 235 * np.linspace(0, 1, 40) ** 1.8

    def sheet_(us, vs, mat, name):
        grid_u, grid_v = np.meshgrid(us, vs)
        height = ground(grid_u, grid_v)
        wide = len(us)
        points = np.stack([grid_u, grid_v, height], -1).reshape(-1, 3)
        faces = [(j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i) for j in range(len(vs) - 1) for i in range(wide - 1)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        _link(name, mesh, Matrix(), mat, 180)
    sheet_(near, vs_near, m["dirt"], "street")
    whole = np.concatenate([-far[::-1], np.linspace(-15, 15, 31)[1:-1], far])
    sheet_(us["desertsand"][:18], whole, m["desert"], "behind"), sheet_(us["desertsand"][18:], whole, m["desert"], "ahead")
    sheet_(near[::4], far, m["desert"], "leftland"), sheet_(near[::4], -far[::-1], m["desert"], "rightland")


def things(m):
    """What stands about in the street and on the boardwalks."""
    floor = BOARDWALK
    hitch(13.75, -5.3, 13.75, -2.3, m)
    trough(14.0, 5.2, 90, m)
    hitch(24.0, 6.6, 24.0 + 2.6, 6.6, m), hitch(38.0, -6.7, 41.0, -6.7, m)
    trough(31.5, -6.7, 0, m)
    barrel((15.0, 9.1, floor), 20), barrel((15.75, 9.2, floor), 80)
    scanned("wooden_crate_01", (21.6, 9.1, floor), (0, 0, 5), 1.0, ratio=0.4), scanned("wooden_crate_01", (21.55, 9.12, floor + 0.36), (0, 0, -8), 0.9, ratio=0.4)
    sacks((20.2, 9.0, floor), 5, m)
    barrel((28.2, -9.2, STREET), 45), barrel((40.6, -9.05, floor), 10), barrel((10.0, -5.9, 0), 30)
    scanned("wooden_crate_02", (43.0, -9.1, floor), (0, 0, 88), 0.9, ratio=0.5)
    span(17.0, -9.35, floor + 0.42, 19.6, -9.0, floor + 0.46, m["deck"], bevel=0.006)
    for u in (17.3, 19.3):
        span(u - 0.03, -9.33, floor, u + 0.03, -9.02, floor + 0.42, m["post"], bevel=0.005)
    collider(17.0, -9.4, 19.6, -8.95)
    prop("rocker", (10.55, 5.75, 0), (0, 0, -30)), collider(10.25, 5.45, 10.85, 6.05)
    with standing(place((31.2, -9.36, floor), (8, 0, 0))):
        ring = [(-0.2, 0), (0.2, 0), (0.33, 1.35), (0.21, 1.95), (-0.21, 1.95), (-0.33, 1.35)]
        plate(ring, 0.32, Matrix(((1, 0, 0, 0), (0, 0, -1, 0.0), (0, 1, 0, 0.0), (0, 0, 0, 1))), m["post"], bevel=0.008, name="coffin")
        plate([(x * 0.84, 0.05 + y * 0.95) for x, y in ring], 0.012, Matrix(((1, 0, 0, 0), (0, 0, -1, 0.163), (0, 1, 0, 0.0), (0, 0, 0, 1))), m["browntrim"], bevel=0.002)
    with standing(place((33.6, 7.62, floor))):
        cylinder(0.05, 1.5, (0, 0.25, 1.35), m["creamtrim"], segments=20)
        stripe = m["redtrim"]
        for s in range(2):
            sweep([([Vector((0.053 * math.cos(a + math.pi * s), 0.25 + 0.053 * math.sin(a + math.pi * s), 0.62 + 1.45 * a / 14)) for a in np.linspace(0, 14, 90)], [0.012] * 90)], stripe, lambda r: 5, "stripe", 0.2)
        for z in (0.58, 2.12):
            sphere(0.075, (0, 0.25, z), m["creamtrim"], segments=18)
        span(-0.03, 0.0, 0.55, 0.03, 0.25, 0.62, m["iron"], bevel=0.005)
    prop("stagecoach", (28.0, 4.5, STREET - 0.145), (0, 0, 184)), collider(26.0, 3.45, 30.0, 5.55)
    prop("mailwagon", (43.5, -4.6, STREET - 0.015), (0, 0, 171)), collider(41.3, -5.6, 45.7, -3.6)
    wheel((21.25, -9.05, floor + 0.55), 0.55, (78, 0, 90), m)
    steed = prop("horse", (15.35, -3.75, STREET), (0, 0, 187))
    stripped(steed[0])
    collider(14.3, -4.1, 16.4, -3.4)
    bit = STEED @ Vector((1.07, -0.085, 1.545))
    reins = [bit, bit.lerp(Vector((13.75, -3.75, 0.56)), 0.5) - Vector((0, 0, 0.16)), (13.77, -3.75, 0.61)]
    tube(reins, 0.007, m["rope"], resolution=2), torus(0.056, 0.008, (13.75, -3.75, 0.56), m["rope"], rot=(90, 0, 0), segments=20, sides=5)
    for u, v, tall, seed in ((50, 27, 4.6, 1), (70, 12.0, 5.2, 2), (74, -19, 4.2, 3), (88, 5, 3.8, 4), (27, -24, 5.0, 5), (98, -14, 4.9, 6), (120, 17, 5.2, 7), (66, 26, 3.6, 8)):
        cactus(u, v, tall, m, seed)
    for u, v, turn, size in ((69, -6.5, 20, 1.3), (71.5, 7.5, 100, 1.1), (83, 14, 60, 1.8), (12.9, 7.8, 40, 0.5)):
        scanned("namaqualand_boulder_02", (u, v, float(ground(u, v)) - 0.12), (0, 0, turn), size, ratio=0.05)
    return steed[0]


def stripped(horse):
    """The model wears plate armour over a whole horse; this takes it off, with the strap that held it."""
    bm = bmesh.new()
    bm.from_mesh(horse.data)
    inverse = STEED.inverted() @ horse.matrix_world
    plates = [f for f in bm.faces if horse.material_slots[f.material_index].material.name.startswith("horse_0")]
    straps = [f for f in bm.faces if horse.material_slots[f.material_index].material.name.startswith("horse_2") and all(0.28 < p.x < 0.53 and 1.23 < p.z < 1.57 for p in (inverse @ v.co for v in f.verts))]
    bmesh.ops.delete(bm, geom=plates + straps, context="FACES")
    bm.to_mesh(horse.data)
    bm.free()


def horse_hair(horse, m):
    """A tail, a mane that falls to the right of the neck, and a forelock."""
    hair = material("horse_hair", (0.018, 0.013, 0.011), 0.55)
    rng_, lines = random.Random(8), []
    for _ in range(170):
        a, r = rng_.uniform(0, math.tau), rng_.random() ** 0.5
        off = Vector((0.3 * math.cos(a), math.sin(a), 0)) * r
        path, long = [], rng_.uniform(0.75, 1.0)
        for k in range(9):
            t = k / 8 * long
            thick = 0.022 + 0.055 * math.sin(min(t * 1.5, 1) * math.pi * 0.62) * (1 - 0.35 * t)
            path.append(STEED @ (Vector((-1.03 - 0.12 * math.sin(min(t * 4, 1) * math.pi / 2) - 0.03 * t, 0, 1.36 + 0.03 * math.sin(min(t * 8, 1) * math.pi) - 0.88 * t**1.15)) + off * thick + Vector((0, 0.012 * math.sin(t * 5 + a), 0))))
        lines.append((path, [0.0055 * (1 - 0.8 * k / 8) + 0.0008 for k in range(9)]))
    tail = sweep(lines, hair, lambda r: 4, "tail", 0.2)

    bm = bmesh.new()
    bm.from_mesh(horse.data)
    bm.transform(STEED.inverted() @ horse.matrix_world)
    skin = BVHTree.FromBMesh(bm)
    bm.free()
    crest = lambda x: skin.ray_cast(Vector((x, 0.0, 3)), Vector((0, 0, -1)))[0]

    def fallen(x, side, long, back):
        root = crest(x)
        path = [root - Vector((0, 0, 0.012)), root + Vector((0, side * 0.012, 0.012))]
        for k in range(1, 8):
            down = long * k / 7
            spot = Vector((x - back * down + 0.012 * math.sin(k * 0.9 + x * 40), 0, root.z - down))
            hit = skin.ray_cast(Vector((spot.x, side * 0.6, spot.z)), Vector((0, -side, 0)))[0]
            path.append(Vector((spot.x, (hit.y if hit else side * 0.05) + side * rng_.uniform(0.004, 0.022), spot.z)))
        return path
    lines = []
    for _ in range(620):
        x = rng_.uniform(0.09, 0.76)
        side = 1 if rng_.random() < 0.9 else -1
        long = rng_.uniform(0.22, 0.34) * (0.7 + 0.3 * math.sin((x - 0.05) / 0.75 * math.pi)) * (1 if side > 0 else 0.35)
        lines.append(([STEED @ p for p in fallen(x, side, long, rng_.uniform(0.1, 0.3))], [0.0075 * (1 - 0.8 * k / 8) + 0.0008 for k in range(9)]))
    for _ in range(70):
        y, long = rng_.gauss(0, 0.02), rng_.uniform(0.14, 0.24)
        path = []
        for k in range(8):
            x = 0.8 + long * 0.62 * k / 7
            hit = skin.ray_cast(Vector((x + 0.6, y * (1 + k * 0.12), crest(0.8).z - long * k / 7 + 0.35)), Vector((-0.8, 0, -0.6)).normalized())[0]
            path.append((hit or crest(0.8)) + Vector((0.008, 0, 0.008)))
        lines.append(([STEED @ p for p in path], [0.005 * (1 - 0.8 * k / 7) + 0.0008 for k in range(8)]))
    return tail, sweep(lines, hair, lambda r: 4, "mane", 0.2)


def scrub():
    """Where the sagebrush grows, as (u, v, z, size, turn, kind, sunlight)."""
    rng_ = random.Random(41)
    beside = [(12.7, 8.7), (12.5, -8.2), (13.4, -9.0), (24.7, 11.4), (24.3, 13.6), (28.3, -11.3), (28.0, -13.2), (39.2, 10.7), (41.4, 12.5), (45.2, -10.9), (54.6, 8.3), (55.4, 9.1), (55.3, -8.7), (54.4, -10.2), (57.5, -8.9)]
    rows = []
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    held = bpy.context.evaluated_depsgraph_get()
    built = [(s[2] - 0.5, s[3] + 0.5, s[1]) for s in SHOPS]
    while len(rows) < 330:
        placed = len(rows) < len(beside)
        far = rng_.random() < 0.62
        u, v = (rng_.uniform(55, 150), rng_.uniform(-60, 60)) if far else (rng_.uniform(12.5, 70), rng_.choice((-1, 1)) * rng_.uniform(7.2, 34))
        if placed:
            u, v = beside[len(rows)]
        in_street = abs(v) < 6.8 and u < 74
        housed = any(a < u < b and (v > 0) == (side > 0) and 7.3 < abs(v) < 19 for a, b, side in built)
        barn = 55 < u < 69 and 8.5 < v < 21 or math.hypot(u - CHURCH[0], v - CHURCH[1]) < 9 or math.hypot(u - WATER_TOWER[0], v - WATER_TOWER[1]) < 3
        if not placed and (in_street or housed or barn or math.sin(u * 0.13 + 1) + math.sin(v * 0.17 + u * 0.05) + rng_.gauss(0, 0.8) < 0.1):
            continue
        z = float(ground(u, v))
        clear = 0
        for k in range(4):
            hit = scene.ray_cast(held, Vector((u + rng_.uniform(-0.15, 0.15), v + rng_.uniform(-0.15, 0.15), z + 0.25)), Vector(SUN))
            clear += not hit[0]
        rows.append([round(x, 3) for x in (u, v, z - 0.03, rng_.uniform(1.0, 2.3), rng_.uniform(0, math.tau), len(rows) % 2 if placed else (0, 1, 2, 2)[rng_.randrange(4)] if not far else 2, clear / 4)])
    return rows


def town():
    m = paints()
    saloon_front(m)
    sign, sign_at = swinging_sign(m)
    for entry in SHOPS:
        shop(*entry, m)
    livery(m), church(m), water_tower(m), telegraph(m), land(m)
    wheel_, hub = windmill(m)
    horse = things(m)
    tail, mane = horse_hair(horse, m)
    weed = tumbleweed(m)
    return {"swingsign": (sign, sign_at), "windwheel": (wheel_, hub), "horse": (horse, Vector((15.35, -3.75, STREET))), "tail": (tail, None), "mane": (mane, None), "tumbleweed": (weed, None)}
