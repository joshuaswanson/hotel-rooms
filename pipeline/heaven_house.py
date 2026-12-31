"""The marble that stands on the cloud: a causeway, the pearly gates, and a round temple with nothing over it but gilded ribs."""

import json

import numpy as np
from corridor_door import join_leaf
from disco_house import facing, surface
from heaven_plan import *
from kit import *

SIDE = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
"""Stands a flat outline up so that it faces out from the hotel, with its x running left."""


def stuff():
    marble = lambda name, scan, tile, tint=None, bump=0.4: material(name, scan=scan, tile=tile, bump=bump, tint=tint)
    return {
        "marble": marble("heavenmarble", "heavenmarble", 2.2),
        "slab": material("heavenslab", scan="heavenmarble", tile=2.6, mapping="world", bump=0.25),
        "rose": material("rosemarble", scan="rosemarble", tile=1.6, mapping="world", bump=0.25),
        "sky": material("skymarble", scan="skymarble", tile=1.2, mapping="world", bump=0.25),
        "gold": material("heavengold", (0.93, 0.68, 0.32), 0.17, 1.0),
        "leaf": material("heavenleaf", (0.90, 0.64, 0.29), 0.34, 1.0),
        "pearl": material("heavenpearl", (0.90, 0.865, 0.835), 0.13, coat=1.0),
        "silk": material("heavensilk", scan="heavensilk", tile=0.7),
        "linen": material("heavenlinen", scan="linen", tile=0.6, tint=(1.08, 1.07, 1.06)),
        "goldsilk": material("heavengoldsilk", scan="goldsilk", tile=0.6),
        "clear": material("glass_heaven", (0.95, 0.97, 1.0), 0.04, alpha=0.2),
    }


def wedge(inner, outer, a, b, top, mat, thick=0.06, bevel=0.004, centre=CENTRE):
    """One stone of a ring of paving."""
    count = max(2, round((b - a) * outer / 0.16))
    ring = [(outer * math.cos(t), outer * math.sin(t)) for t in np.linspace(a, b, count + 1)]
    ring += [(inner * math.cos(t), inner * math.sin(t)) for t in np.linspace(b, a, count + 1)] if inner > 0 else [(0, 0)]
    return plate(ring, thick, Matrix.Translation((*centre, top - thick / 2)), mat, bevel=bevel, name="paving")


def paving(c, bands, top, centre=CENTRE):
    for inner, outer, stones, mats, turn in bands:
        gap = 0.0022 / outer
        for k in range(stones):
            a, b = math.tau * (k + turn) / stones, math.tau * (k + 1 + turn) / stones
            wedge(inner, outer, a + gap, b - gap, top, c[mats[k % len(mats)]], centre=centre)


def fillet(c, radius, wide, top, centre=CENTRE):
    lathe([(radius - wide / 2, top - 0.02), (radius - wide / 2, top + 0.0005), (radius + wide / 2, top + 0.0005), (radius + wide / 2, top - 0.02)], (*centre, 0), c["gold"], segments=160, name="fillet")


def star(c, points, long, short, top, centre, mat="gold", thick=0.03):
    ring = [((long if k % 2 == 0 else short) * math.cos(k * math.pi / points), (long if k % 2 == 0 else short) * math.sin(k * math.pi / points)) for k in range(2 * points)]
    plate(ring, thick, Matrix.Translation((*centre, top - thick / 2 + 0.0012)), c[mat], bevel=0.001, name="star")


def temple_floor(c):
    u, v = CENTRE
    lathe([(0, FLOOR - 0.07), (RADIUS, FLOOR - 0.07), (RADIUS, 0.0), (0, 0.0)], (u, v, 0), c["marble"], segments=96, name="footing")
    paving(c, [(0, 0.92, 8, ("sky",), 0), (0.97, 2.55, 16, ("slab", "rose"), 0), (2.66, 4.20, 24, ("slab",), 0), (4.31, 4.86, 48, ("rose", "slab"), 0.5), (4.92, RADIUS - 0.031, 36, ("slab",), 0)], FLOOR)
    for radius, wide in ((0.945, 0.05), (2.605, 0.11), (4.255, 0.11), (4.89, 0.06)):
        fillet(c, radius, wide, FLOOR)
    star(c, 16, 0.86, 0.34, FLOOR, CENTRE)
    star(c, 8, 0.44, 0.20, FLOOR + 0.001, CENTRE, "slab")
    for k in range(STEPS):
        r, top = RADIUS + TREAD * (k + 1), FLOOR - (k + 1) * FLOOR / STEPS - (0.004 if k == STEPS - 1 else 0)
        inner = r - TREAD - 0.02
        lathe([(inner, top - 0.2), (r - 0.014, top - 0.2), (r - 0.014, top - 0.045), (r, top - 0.038), (r + 0.006, top - 0.02), (r, top - 0.003), (r - 0.012, top), (inner, top)], (u, v, 0), c["marble"], segments=120, name="step")
    edge = RADIUS
    lathe([(edge - 0.02, FLOOR - 0.16), (edge - 0.014, FLOOR - 0.045), (edge, FLOOR - 0.038), (edge + 0.006, FLOOR - 0.02), (edge, FLOOR - 0.003), (edge - 0.012, FLOOR), (edge - 0.03, FLOOR)], (u, v, 0), c["marble"], segments=120, name="nosing")


def causeway(c):
    u0, half = CAUSEWAY[0] - 0.40, CAUSEWAY[1]
    end = CENTRE[0] - RADIUS - TREAD * STEPS + 0.35
    span(u0, -half, -0.34, end, half, -0.055, c["marble"], bevel=0.01)
    long = (end - u0) / 7
    for k in range(7):
        a = u0 + long * k
        for v0, v1, mat in ((-half, -half + 0.42, "slab"), (-half + 0.50, half - 0.50, "rose" if k % 2 else "slab"), (half - 0.42, half, "slab")):
            span(a + 0.0015, v0, -0.055, a + long - 0.0015, v1, 0, c[mat], bevel=0.003)
    for v in (-half + 0.46, half - 0.46):
        span(u0, v - 0.038, -0.05, end, v + 0.038, 0.0006, c["gold"], bevel=0.001)
    for (u, v0), (_, v1), wide in PATHS:
        low, high = min(v0, v1), max(v0, v1)
        low, high = (low + 0.0, high - 0.98) if v0 < 0 else (low + 0.98, high + 0.0)
        span(u - wide, low, -0.3, u + wide, high, -0.05, c["marble"], bevel=0.01)
        for k in range(2):
            a, b = low + (high - low) * k / 2, low + (high - low) * (k + 1) / 2
            span(u - wide, a + 0.0015, -0.05, u + wide, b - 0.0015, -0.008, c["slab"], bevel=0.003)


def acanthus(c, at, turn, tall, wide, curl):
    """A leaf that climbs the bell of a capital and rolls over at its tip."""
    rows, m, n = [], 16, 12
    for j in range(m + 1):
        t = j / m
        lobes = 0.80 + 0.20 * abs(math.sin(t * math.pi * 3.6))
        half = wide / 2 * (0.55 + 0.75 * math.sin(math.pi * min(t * 0.92 + 0.08, 1)) ** 0.7) * lobes * (1 if t < 0.8 else (1 - (t - 0.8) / 0.2 * 0.72))
        bend = max(0, (t - 0.62) / 0.38)
        rise = tall * (0.97 * t if bend <= 0 else 0.60 + 0.40 * math.sin(bend * 2.3) / 1.0 * 0.98)
        lean = 0.10 * tall * t * t + curl * (1 - math.cos(bend * 2.3)) * 0.62
        rows.append([(half * s, lean + 0.018 * tall / 0.3 * math.cos(s * 9.4) * (1 - 0.6 * bend) - 0.10 * wide * s * s, rise) for s in np.linspace(-1, 1, n + 1)])
    lay = Matrix.Translation(at) @ Matrix.Rotation(turn - math.pi / 2, 4, "Z")
    leaf = surface("acanthus", [[tuple(lay @ Vector(p)) for p in row] for row in rows], c["leaf"], 80)
    leaf.modifiers.new("thick", "SOLIDIFY").thickness = 0.007
    return leaf


def scroll(centre, across, up, radius, turns, thick, mat, start=0.0, sense=1, taper=0.16):
    """A flat spiral, for volutes and wrought gold."""
    centre, across, up = Vector(centre), Vector(across), Vector(up)
    points = []
    for k in range(int(turns * 16) + 1):
        t = k / (turns * 16)
        r = radius * (1 - (1 - taper) * t)
        a = start + sense * t * turns * math.tau
        points.append(centre + across * (r * math.cos(a)) + up * (r * math.sin(a)))
    return tube(points, thick, mat, resolution=2, name="scroll", step=2)


def capital(c, u, v, z, tall=0.62, r=0.225):
    lathe([(0, 0), (r + 0.030, 0), (r + 0.045, 0.018), (r + 0.030, 0.036), (r, 0.04), (r - 0.005, 0.2), (r + 0.02, 0.40), (r + 0.085, tall - 0.09), (0, tall - 0.09)], (u, v, z), c["marble"], segments=48, name="bell")
    for tier, (count, h, w, turn) in enumerate(((8, 0.27, 0.185, 0), (8, 0.42, 0.185, 0.5))):
        for k in range(count):
            a = (k + turn) / count * math.tau
            acanthus(c, (u + (r + 0.004) * math.cos(a), v + (r + 0.004) * math.sin(a), z + 0.036), a, h, w, 0.085)
    for k in range(4):
        a = (k + 0.5) / 4 * math.tau
        out = Vector((math.cos(a), math.sin(a), 0))
        aside = Vector((-math.sin(a), math.cos(a), 0))
        for s in (-1, 1):
            across = (out + aside * s * 0.45).normalized()
            hub = Vector((u, v, z + tall - 0.175)) + out * (r + 0.115) + aside * s * 0.030
            scroll(hub, across, (0, 0, 1), 0.068, 1.7, 0.0105, c["leaf"], start=2.4, sense=-1)
            tube([hub + across * -0.062 + Vector((0, 0, 0.028)), hub - across * 0.12 + Vector((0, 0, -0.02)), hub - across * 0.19 + Vector((0, 0, -0.13))], 0.0105, c["leaf"], resolution=2, step=4)
        side = k / 4 * math.tau
        sphere(0.034, (u + (r + 0.115) * math.cos(side), v + (r + 0.115) * math.sin(side), z + tall - 0.05), c["gold"], segments=16)
    half = r + 0.165
    ring = []
    for k in range(4):
        a = (k + 0.5) / 4 * math.tau
        for s in (-1, 1):
            ring.append((half * 1.30 * math.cos(a + s * 0.055), half * 1.30 * math.sin(a + s * 0.055)))
        for t in (0.25, 0.5, 0.75):
            b = a + 0.055 + (math.tau / 4 - 0.11) * t
            ring.append((half * (0.90 + 0.13 * (2 * t - 1) ** 2) * math.cos(b), half * (0.90 + 0.13 * (2 * t - 1) ** 2) * math.sin(b)))
    turn = Matrix.Translation((u, v, 0))
    plate(ring, 0.05, turn @ Matrix.Translation((0, 0, z + tall - 0.065)), c["marble"], bevel=0.012)
    plate([(1.05 * x, 1.05 * y) for x, y in ring], 0.032, turn @ Matrix.Translation((0, 0, z + tall - 0.016)), c["marble"], bevel=0.008)


def shaft(c, u, v, z, tall, r0, r1, flutes=20):
    rows = []
    for j in range(17):
        t = j / 16
        r = r0 + (r1 - r0) * (0.25 * t + 0.75 * t**2.2)
        open_ = min(1, 9 * t, 9 * (1 - t)) ** 0.5
        ring = []
        for k in range(flutes * 6):
            phase = k / 6 % 1
            cut = 0.080 * r * math.sin(math.pi * min(phase / 0.84, 1)) ** 0.7 if phase < 0.84 else 0
            a = k / (flutes * 6) * math.tau
            ring.append((u + (r - cut * open_) * math.cos(a), v + (r - cut * open_) * math.sin(a), z + tall * t))
        rows.append(ring + ring[:1])
    return facing_out(surface("shaft", rows, c["marble"], 34), (u, v))


def facing_out(obj, axis):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    away = 0
    for f in bm.faces:
        spot = f.calc_center_median()
        away += (f.normal.x * (spot.x - axis[0]) + f.normal.y * (spot.y - axis[1])) * f.calc_area()
    if away < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
    bm.free()
    return obj


def pillar(c, u, v, z=FLOOR, tall=TALL, r=0.255):
    span(u - r * 1.36, v - r * 1.36, z, u + r * 1.36, v + r * 1.36, z + 0.10, c["marble"], bevel=0.008)
    lathe([(0, 0.10), (r * 1.32, 0.10), (r * 1.37, 0.135), (r * 1.32, 0.17), (r * 1.20, 0.175), (r * 1.10, 0.20), (r * 1.13, 0.225), (r * 1.22, 0.235), (r * 1.24, 0.26), (r * 1.20, 0.285), (r * 1.03, 0.295), (r, 0.33), (0, 0.33)], (u, v, z), c["marble"], segments=56, name="base")
    torus(r * 1.115, 0.012, (u, v, z + 0.178), c["gold"], segments=56, sides=8)
    shaft(c, u, v, z + 0.325, tall - 0.62 - 0.325, r, r * 0.86)
    capital(c, u, v, z + tall - 0.62, r=r * 0.87)
    collider(u - r * 1.1, v - r * 1.1, u + r * 1.1, v + r * 1.1)


def entablature(c):
    u, v = CENTRE
    z, r = FLOOR + TALL, RING
    outer = [(0.30, 0), (0.30, 0.10), (0.325, 0.105), (0.325, 0.22), (0.35, 0.225), (0.37, 0.25), (0.33, 0.265), (0.33, 0.52), (0.36, 0.53), (0.385, 0.56), (0.385, 0.64), (0.50, 0.66), (0.53, 0.70), (0.56, 0.735), (0.60, 0.80), (0.60, 0.835), (0.45, 0.86)]
    inner = [(-0.45, 0.86), (-0.52, 0.835), (-0.52, 0.80), (-0.46, 0.72), (-0.42, 0.66), (-0.36, 0.64), (-0.36, 0.55), (-0.33, 0.53), (-0.33, 0.265), (-0.35, 0.25), (-0.32, 0.22), (-0.32, 0.105), (-0.30, 0.10), (-0.30, 0)]
    ring = [(r + a, b) for a, b in outer] + [(r + a, b) for a, b in inner] + [(r + 0.30, 0)]
    lathe(ring, (u, v, z), c["marble"], segments=144, name="entablature")
    for a, b, wide in ((0.372, 0.243, 0.014), (-0.352, 0.243, 0.014), (0.605, 0.818, 0.012), (-0.525, 0.818, 0.012)):
        torus(r + a, wide, (u, v, z + b), c["gold"], segments=144, sides=8)
    for reach, count, facing_ in ((0.43, 132, 1), (-0.40, 112, -1)):
        for k in range(count):
            a = k / count * math.tau
            box((0.085, 0.13, 0.078), (u + (r + reach) * math.cos(a), v + (r + reach) * math.sin(a), z + 0.60), c["marble"], rot=(0, 0, math.degrees(a)), bevel=0.004, segments=1)
    for reach, way, count in ((0.334, 1, 36), (-0.334, -1, 36)):
        for k in range(count):
            a = (k + 0.5) / count * math.tau
            lay = Matrix.Translation((u + (r + reach) * math.cos(a), v + (r + reach) * math.sin(a), z + 0.395)) @ Matrix.Rotation(a, 4, "Z") @ SIDE
            spikes = 8 if k % 3 == 1 else 5
            plate([((0.082 if j % 2 == 0 else 0.034) * math.sin(j * math.pi / spikes), (0.082 if j % 2 == 0 else 0.034) * math.cos(j * math.pi / spikes)) for j in range(2 * spikes)], 0.014, lay, c["gold"], bevel=0.002)


CROWN = 3.15


def ribs(c):
    """An open dome: twelve gilded ribs, three hoops, and a sunburst round the eye."""
    u, v = CENTRE
    z, r = FLOOR + TALL + 0.84, RING - 0.02
    eye = 0.95
    arc = lambda t: (eye + (r - eye) * math.cos(t) ** 0.92, CROWN * math.sin(t))
    for k in range(COLUMNS):
        a = (k + 0.5) / COLUMNS * math.tau
        path = [arc(t) for t in np.linspace(0, math.pi / 2, 22)]
        for lift, thick in ((0.0, 0.040), (0.085, 0.020)):
            tube([(u + (x + lift * 0.6) * math.cos(a), v + (x + lift * 0.6) * math.sin(a), z + y + lift * 0.8) for x, y in path], thick, c["gold"], resolution=3, step=2)
        sphere(0.095, (u + (r + 0.01) * math.cos(a), v + (r + 0.01) * math.sin(a), z + 0.03), c["gold"], segments=24)
    for t in (0.42, 0.80, 1.14):
        x, y = arc(t)
        torus(x, 0.024, (u, v, z + y), c["gold"], segments=120, sides=8)
        for k in range(COLUMNS):
            a = (k + 0.5) / COLUMNS * math.tau
            sphere(0.058 - 0.012 * t, (u + x * math.cos(a), v + x * math.sin(a), z + y), c["pearl"], segments=20)
    torus(eye, 0.055, (u, v, z + CROWN), c["gold"], segments=96, sides=12)
    torus(eye - 0.16, 0.022, (u, v, z + CROWN), c["gold"], segments=96, sides=8)
    for k in range(48):
        a = k / 48 * math.tau
        long = 0.62 if k % 2 == 0 else 0.36
        lathe([(0.017, 0), (0.0, long)], (u + (eye + 0.03) * math.cos(a), v + (eye + 0.03) * math.sin(a), z + CROWN + 0.01), c["gold"], rot=(0, 66, math.degrees(a)), segments=6, name="ray")
        if k % 2 == 0:
            cylinder(0.008, 0.12, (u + (eye - 0.08) * math.cos(a), v + (eye - 0.08) * math.sin(a), z + CROWN), c["gold"], rot=(0, 90, math.degrees(a)), segments=8, bevel=0)


def gate_leaf(c, sign):
    """One of the pearly gates, hung from the pier on its own side and rising toward the middle."""
    hinge, wide, parts = sign * (LEAF + 0.03), LEAF, []
    keep = lambda obj: parts.append(obj) or obj
    top = lambda s: 2.55 + 0.62 * s**1.7
    where = lambda s, z: (GATES, hinge - sign * wide * s, z)
    rail = 0.024
    keep(tube([where(0.015, 0.06), where(0.015, top(0.015))], 0.030, c["gold"], smooth_path=False))
    keep(tube([where(0.985, 0.06), where(0.985, top(0.985) + 0.10)], 0.026, c["gold"], smooth_path=False))
    keep(sphere(0.050, where(0.985, top(0.985) + 0.15), c["pearl"], segments=24))
    keep(sphere(0.050, where(0.015, top(0) + 0.05), c["pearl"], segments=24))
    keep(tube([where(s, top(s)) for s in np.linspace(0, 1, 18)], rail, c["gold"], resolution=3))
    keep(tube([where(s, top(s) - 0.17) for s in np.linspace(0, 1, 18)], 0.014, c["gold"], resolution=2))
    for z, r in ((0.09, rail), (0.80, 0.017), (0.98, 0.017), (1.98, 0.014)):
        keep(tube([where(0, z), where(1, z)], r, c["gold"], smooth_path=False, resolution=3))
    bars = 9
    for k in range(1, bars):
        s = k / bars
        for z0, z1 in ((0.98, 1.98), (0.09, 0.80)):
            if z0 < 0.5 and k % 2:
                continue
            keep(tube([where(s, z0), where(s, z1)], 0.0105, c["gold"], smooth_path=False, resolution=2))
        for z in (0.89, top(s) - 0.085):
            keep(sphere(0.034, where(s, z), c["pearl"], segments=18))
        if k % 2:
            keep(sphere(0.026, where(s, 1.48), c["pearl"], segments=16))
    along, up = Vector((0, -sign, 0)), Vector((0, 0, 1))
    for k in range(4):
        s = (k + 0.5) / 4
        for sense, z in ((1, 0.30), (-1, 0.60)):
            keep(scroll(where(s, z), along, up, 0.125, 1.8, 0.0095, c["gold"], start=math.pi / 2 * sense, sense=sense))
    for s, z, r, sense in ((0.20, 2.22, 0.16, 1), (0.50, 2.30, 0.20, -1), (0.80, 2.47, 0.23, 1), (0.36, 2.12, 0.09, -1), (0.66, 2.14, 0.11, 1), (0.92, 2.15, 0.08, -1)):
        keep(scroll(where(s, z), along, up, r, 2.0, 0.0115, c["gold"], start=-0.6, sense=sense))
        keep(sphere(0.028, where(s, z), c["pearl"], segments=16))
    half = [(0, 0), (0.14, 0), (0.14, 0.10), (0.10, 0.20), (0, 0.24)]
    keep(tube([where(0.93, 1.30), (GATES - 0.055, hinge - sign * wide * 0.93, 1.30), (GATES - 0.055, hinge - sign * wide * 0.93, 1.14), where(0.93, 1.14)], 0.013, c["gold"], smooth_path=False))
    return join_leaf(parts, f"gate_{'left' if sign > 0 else 'right'}", (GATES, hinge, 0))


def gates(c):
    for s in (-1, 1):
        v = s * (LEAF + 0.36)
        u, half = GATES, 0.29
        span(u - half - 0.07, v - half - 0.07, -0.06, u + half + 0.07, v + half + 0.07, 0.22, c["marble"], bevel=0.02)
        span(u - half - 0.03, v - half - 0.03, 0.22, u + half + 0.03, v + half + 0.03, 0.30, c["marble"], bevel=0.02)
        span(u - half, v - half, 0.30, u + half, v + half, 2.92, c["marble"], bevel=0.012)
        for du, dv, face in ((-1, 0, 180), (1, 0, 0), (0, -s, -90 * s)):
            lay = Matrix.Translation((u + du * (half + 0.002), v + dv * (half + 0.002), 1.6)) @ Matrix.Rotation(math.radians(face), 4, "Z") @ SIDE
            plate(rounded(0.40, 2.30, 0.03), 0.022, lay, c["gold"], holes=(rounded(0.34, 2.24, 0.02),), bevel=0.004)
            plate([(x * 0.15, y * 0.15) for x, y in [((1 if k % 2 == 0 else 0.36) * math.sin(k * math.pi / 8), (1 if k % 2 == 0 else 0.36) * math.cos(k * math.pi / 8)) for k in range(16)]], 0.018, lay @ Matrix.Translation((0, 0.62, 0)), c["gold"], bevel=0.003)
        for z, grow in ((2.92, 0.05), (2.99, 0.10), (3.06, 0.14)):
            span(u - half - grow, v - half - grow, z, u + half + grow, v + half + grow, z + 0.08, c["marble"], bevel=0.02)
        lathe([(0, 0), (0.17, 0), (0.18, 0.02), (0.09, 0.07), (0.08, 0.11), (0.15, 0.17), (0.17, 0.21), (0, 0.21)], (u, v, 3.14), c["gold"], segments=40)
        sphere(0.27, (u, v, 3.57), c["pearl"], segments=56)
        collider(u - half - 0.06, v - half - 0.06, u + half + 0.06, v + half + 0.06)
    arch = lambda t: (GATES, (LEAF + 0.30) * math.cos(t), 3.10 + 1.18 * math.sin(t))
    for lift, thick in ((0, 0.034), (0.16, 0.022)):
        tube([(GATES, (LEAF + 0.30 + lift) * math.cos(t), 3.10 + (1.18 + lift) * math.sin(t)) for t in np.linspace(0.12, math.pi - 0.12, 30)], thick, c["gold"], resolution=3)
    for k in range(1, 18):
        t = 0.12 + (math.pi - 0.24) * k / 18
        sphere(0.045, (GATES, (LEAF + 0.38) * math.cos(t), 3.10 + 1.26 * math.sin(t)), c["pearl"], segments=18)
    crest = Vector((GATES, 0, 4.72))
    lay = Matrix.Translation(crest) @ SIDE
    plate([((0.40 if k % 2 == 0 else 0.20) * math.sin(k * math.pi / 16), (0.40 if k % 2 == 0 else 0.20) * math.cos(k * math.pi / 16)) for k in range(32)], 0.03, lay, c["gold"], bevel=0.004)
    sphere(0.155, crest, c["pearl"], segments=40)
    for s in (-1, 1):
        for y, z, r, sense in ((0.62, 4.30, 0.17, s), (0.98, 4.05, 0.13, -s), (0.36, 4.40, 0.11, -s)):
            scroll((GATES, s * y, z), (0, s, 0), (0, 0, 1), r, 1.9, 0.013, c["gold"], start=1.2, sense=sense)
    return [gate_leaf(c, 1), gate_leaf(c, -1)]


def portal(c):
    """The hotel's door, in a marble frame with nothing behind it."""
    for s in (-1, 1):
        span(0.0, s * 0.462, -0.05, 0.10, s * 0.80, 2.112, c["marble"], bevel=0.006)
        span(0.0, s * 0.82, -0.05, 0.30, s * 1.16, 0.26, c["marble"], bevel=0.012)
        u, v = 0.16, s * 0.99
        lathe([(0, 0.26), (0.150, 0.26), (0.155, 0.29), (0.130, 0.32), (0.118, 0.35), (0, 0.35)], (u, v, 0), c["marble"], segments=40)
        shaft(c, u, v, 0.345, 1.60, 0.115, 0.100, flutes=16)
        capital(c, u, v, 1.94, tall=0.36, r=0.092)
        collider(-0.02, s * 0.46, 0.33, s * 1.18)
    span(0.0, -0.80, 2.112, 0.10, 0.80, 2.36, c["marble"], bevel=0.006)
    span(0.0, -1.20, 2.30, 0.33, 1.20, 2.44, c["marble"], bevel=0.008)
    span(0.0, -1.18, 2.44, 0.29, 1.18, 2.62, c["marble"], bevel=0.006)
    span(0.0, -1.28, 2.62, 0.38, 1.28, 2.69, c["marble"], bevel=0.012)
    lay = Matrix.Translation((0.17, 0, 0)) @ SIDE
    plate([(-1.28, 2.69), (1.28, 2.69), (0, 3.22)], 0.34, lay, c["marble"], bevel=0.012)
    plate([(-1.02, 2.735), (1.02, 2.735), (0, 3.15)], 0.03, Matrix.Translation((0.345, 0, 0)) @ SIDE, c["gold"], holes=([(-0.90, 2.76), (0.90, 2.76), (0, 3.125)],), bevel=0.004)
    plate([((0.16 if k % 2 == 0 else 0.075) * math.sin(k * math.pi / 12), 2.90 + (0.16 if k % 2 == 0 else 0.075) * math.cos(k * math.pi / 12)) for k in range(24)], 0.03, Matrix.Translation((0.35, 0, 0)) @ SIDE, c["gold"], bevel=0.003)
    back = [span(-0.05, -0.80, -0.05, -0.02, 0.80, 2.4, c["marble"], bevel=0.004)]
    back += [span(-0.066, -0.40, 0.10, -0.05, 0.40, 2.0, c["rose"], bevel=0.004), span(-0.10, -1.24, 2.4, -0.002, 1.24, 2.69, c["marble"], bevel=0.01)]
    return join_leaf(back, "portal_back", (0, 0, 0))


def inner_leaf(c):
    """White panels in gold, on heaven's side of the hotel's door."""
    parts = [span(-0.041, -0.455, 0.004, -0.004, 0.455, 2.095, c["pearl"], bevel=0.003)]
    for low, high in ((0.12, 0.86), (1.02, 1.96)):
        lay = Matrix(((0, 0, 1, 0.000), (1, 0, 0, 0), (0, 1, 0, (low + high) / 2), (0, 0, 0, 1)))
        parts.append(plate(rounded(0.70, high - low, 0.012), 0.014, lay, c["gold"], holes=(rounded(0.645, high - low - 0.055, 0.008),), bevel=0.003))
        parts.append(plate(rounded(0.56, high - low - 0.14, 0.008), 0.010, lay, c["marble"], bevel=0.003))
    parts.append(span(-0.004, 0.375, 0.94, 0.008, 0.435, 1.16, c["gold"], bevel=0.003))
    parts.append(tube([(0.005, 0.405, 1.06), (0.057, 0.405, 1.06), (0.063, 0.29, 1.055)], 0.0095, c["gold"], resolution=4))
    return join_leaf(parts, "door_108_inner", (0, -0.455, 0))


def bath(c):
    (u, v), r = BATH, BATH_RADIUS
    lathe([(0, -0.32), (r - 0.10, -0.32), (r, -0.24), (r, 0.36), (r + 0.03, 0.42), (r + 0.10, 0.45), (r + 0.42, 0.45), (r + 0.48, 0.42), (r + 0.50, 0.38), (r + 0.46, 0.33), (r + 0.40, 0.30), (r + 0.40, 0.06), (r + 0.50, 0.0), (r + 0.52, -0.3)], (u, v, 0), c["marble"], segments=120, name="basin")
    lathe([(r - 0.002, 0.245), (r - 0.002, 0.33)], (u, v, 0), c["sky"], segments=120, name="tideline")
    torus(r + 0.46, 0.012, (u, v, 0.395), c["gold"], segments=120, sides=8)
    span(u - 0.75, v - r - 0.95, 0, u + 0.75, v - r - 0.42, 0.17, c["marble"], bevel=0.012)
    span(u - 0.75, v - r - 0.72, 0.14, u + 0.75, v - r - 0.42, 0.31, c["marble"], bevel=0.012)
    span(u - 0.55, v - r - 0.03, -0.06, u + 0.55, v - r + 0.34, 0.10, c["marble"], bevel=0.02)


def landing(c):
    (u, v), r = LANDING, LANDING_RADIUS
    lathe([(0, -0.3), (r - 0.02, -0.3), (r - 0.02, -0.05), (r, -0.04), (r, -0.008), (r - 0.012, 0), (r - 0.25, 0), (r - 0.25, -0.03), (0, -0.03)], (u, v, 0), c["marble"], segments=96, name="stage")
    top = 0.0012
    lathe([(0, top - 0.025), (r - 0.24, top - 0.025), (r - 0.24, top), (0, top)], (u, v, 0), c["slab"], segments=96)
    fillet(c, r - 0.20, 0.05, top, LANDING)
    star(c, 8, 1.15, 0.42, top + 0.001, LANDING)
    star(c, 8, 0.62, 0.25, top + 0.003, LANDING, "sky")


def build(c):
    temple_floor(c), causeway(c), entablature(c), ribs(c), bath(c), landing(c)
    for k in range(COLUMNS):
        pillar(c, *column(k))
    return [*gates(c), portal(c), inner_leaf(c)]
