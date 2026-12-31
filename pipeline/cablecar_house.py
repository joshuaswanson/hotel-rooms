"""The cabin: green steel outside, cedar inside, glass wherever there is something to look at."""

import numpy as np
from cablecar_plan import *
from corridor_door import join_leaf
from kit import *
from kit import _link

AHEAD = lambda x, y, z: Vector((FRONT - y, x, z))
BEHIND = lambda x, y, z: Vector((BACK + y, x, z))
LEFT = lambda x, y, z: Vector((x, HALF - y, z))
RIGHT = lambda x, y, z: Vector((x, -HALF + y, z))


def stuff():
    cedar = lambda name, scan, tile=1.4: material(name, scan=scan, tile=tile, mapping="grain")
    return {
        "cedar": cedar("cedarboard", "redcedar"),
        "dark": cedar("cedarframe", "darkcedar", 1.2),
        "pale": cedar("peeledlog", "palecedar", 1.1),
        "floor": material("cabindeck", scan="palecedar", tile=1.6, mapping="grain", tint=(0.60, 0.52, 0.45)),
        "steel": material("cabingreen", (0.022, 0.085, 0.052), 0.32, 0.0, coat=0.5),
        "cream": material("cabincream", (0.78, 0.72, 0.58), 0.35, coat=0.3),
        "zinc": material("galvanised", (0.52, 0.54, 0.55), 0.42, 1.0),
        "wire": material("porchwire", (0.34, 0.35, 0.36), 0.5),
        "brass": material("trambrass", (0.80, 0.58, 0.24), 0.24, 1.0),
        "copper": material("tramcopper", (0.80, 0.40, 0.24), 0.24, 1.0),
        "iron": material("stoveiron", (0.028, 0.028, 0.030), 0.52, 0.6),
        "rubber": material("sealrubber", (0.012, 0.012, 0.012), 0.75),
        "leather": material("benchleather", scan="brown_leather", tile=0.7, tint=(0.72, 0.62, 0.55)),
        "linen": material("cabinlinen", scan="flaxsheet", tile=0.22),
        "camp": material("campblanket", scan="campblanket", tile=1.0),
        "plaid": material("forestplaid", scan="forestplaid", tile=0.42),
        "rust": material("rustwool", scan="rustwool", tile=0.3),
        "moss": material("mosswool", scan="mosswool", tile=0.3),
        "fleece": material("cabinfleece", scan="curly_teddy_natural", tile=0.5, bump=1.4),
        "bark": material("stumpbark", scan="pine_bark", tile=0.55),
        "rings": material("stumprings", scan="palecedar", tile=0.7),
        "enamel": material("campenamel", (0.045, 0.13, 0.19), 0.12, coat=0.8),
        "white": material("whiteenamel", (0.82, 0.80, 0.74), 0.14, coat=0.7),
        "shade": material("lampshade", (0.9, 0.74, 0.5), 0.9, glow=(1.0, 0.60, 0.26), power=1.6),
        "bulb": material("warmbulb", (1, 0.8, 0.5), 0.5, glow=(1.0, 0.62, 0.28), power=14),
        "ember": material("embers", (0.9, 0.2, 0.03), 0.8, glow=(1.0, 0.22, 0.02), power=3.0),
        "soil": material("potsoil", (0.030, 0.020, 0.013), 0.95),
        "clay": material("clayred", (0.40, 0.17, 0.09), 0.8),
        "mossy": material("greenmoss", scan="moss_wood", tile=0.5, tint=(0.7, 0.95, 0.5)),
        "paper": material("bookpaper", (0.76, 0.70, 0.56), 0.9),
        "glass": material("glass_cabin", (0.92, 0.97, 0.96), 0.03, alpha=0.07),
        "underfoot": material("glass_floor", (0.80, 0.94, 0.90), 0.04, alpha=0.10),
    }


def slab(frame, x0, y0, z0, x1, y1, z1, mat, **options):
    a, b = frame(x0, y0, z0), frame(x1, y1, z1)
    return span(min(a.x, b.x), min(a.y, b.y), min(z0, z1), max(a.x, b.x), max(a.y, b.y), max(z0, z1), mat, **options)


def standing(frame, x, y, z):
    """Local XY of a flat, left-right symmetric shape onto a wall, facing the room."""
    o, along, out = frame(x, y, z), frame(1, 0, 0) - frame(0, 0, 0), frame(0, 1, 0) - frame(0, 0, 0)
    up = Vector((0, 0, 1))
    if along.cross(up).dot(out) < 0:
        along = -along
    return Matrix(((along.x, up.x, out.x, o.x), (along.y, up.y, out.y, o.y), (along.z, up.z, out.z, o.z), (0, 0, 0, 1)))


def boards(frame, x0, x1, z0, z1, c, pitch=0.105):
    """Tongue-and-groove, laid level."""
    k = math.floor(z0 / pitch)
    while k * pitch < z1 - 0.002:
        a, b = max(z0, k * pitch), min(z1, (k + 1) * pitch)
        if b - a > 0.01:
            slab(frame, x0, 0, a + 0.0008, x1, 0.016, b - 0.0008, c["cedar"], bevel=0.0045)
        k += 1


def wall(frame, x0, x1, openings, c):
    """Steel outside and cedar inside, round the `openings` (x0, x1, z0, z1)."""
    edges = sorted({x0, x1, *[x for o in openings for x in o[:2]]})
    for a, b in zip(edges, edges[1:]):
        cut = next((o for o in openings if o[0] <= a and o[1] >= b), None)
        for z0, z1 in ((0, HIGH),) if cut is None else ((0, cut[2]), (cut[3], HIGH)):
            if z1 - z0 > 0.01:
                slab(frame, a, -WALL, z0, b, -0.001, z1, c["steel"], bevel=0)
                boards(frame, a, b, z0, z1, c)


def pane(frame, x0, x1, z0, z1, c, radius=0.13, solid=False):
    """A rounded window in a riveted green frame with a rubber seal, glazed unless `solid` says otherwise."""
    wide, tall, x, z = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    rim, hole = rounded(wide + 0.10, tall + 0.10, 0.06), rounded(wide - 0.03, tall - 0.03, radius, 10)
    plate(rim, 0.016, standing(frame, x, 0.024, z), c["steel"], holes=(hole,), bevel=0.004)
    plate(rim, 0.016, standing(frame, x, -WALL - 0.008, z), c["steel"], holes=(hole,), bevel=0.004)
    plate(rounded(wide, tall, 0.02), WALL + 0.02, standing(frame, x, -WALL / 2 + 0.01, z), c["steel"], holes=(hole,), bevel=0)
    seal = [standing(frame, x, 0.033, z) @ Vector((a, b, 0)) for a, b in rounded(wide - 0.026, tall - 0.026, radius, 10)]
    tube(seal, 0.011, c["rubber"], closed=True, smooth_path=False, resolution=3)
    lay = standing(frame, x, 0.032, z)
    points = [lay @ Vector((s * (wide / 2 + 0.030), t, 0)) for s in (-1, 1) for t in np.linspace(-tall / 2 + 0.05, tall / 2 - 0.05, max(3, round(tall / 0.18)))]
    points += [lay @ Vector((t, s * (tall / 2 + 0.030), 0)) for s in (-1, 1) for t in np.linspace(-wide / 2 + 0.05, wide / 2 - 0.05, max(3, round(wide / 0.18)))]
    studs(points, lay.to_3x3() @ Vector((0, 0, 1)), 0.0065, c["brass"])
    if not solid:
        slab(frame, x0 + 0.004, -0.045, z0 + 0.004, x1 - 0.004, -0.037, z1 - 0.004, c["glass"], bevel=0)


def around(area, hole):
    """The four pieces of a rectangle left when another is cut out of it, as (u0, u1, v0, v1)."""
    (u0, u1), (v0, v1), (a, b), (p, q) = *area, *hole
    return ((u0, a, v0, v1), (b, u1, v0, v1), (a, b, v0, p), (a, b, q, v1))


def floor(c):
    whole, hole = ((BACK, FRONT), (-HALF, HALF)), (GLASS["u"], GLASS["v"])
    for u0, u1, v0, v1 in around(whole, hole):
        span(u0, v0, -0.16, u1, v1, -0.031, c["steel"], bevel=0)
    pitch, rng = 0.1427, np.random.default_rng(4)
    for k in range(30):
        a, b = BACK + k * pitch, min(BACK + (k + 1) * pitch, FRONT)
        runs = [(-HALF, HALF)]
        if b > GLASS["u"][0] - 0.05 and a < GLASS["u"][1] + 0.05:
            runs = [(-HALF, GLASS["v"][0] - 0.05), (GLASS["v"][1] + 0.05, HALF)]
            for lip0, lip1 in ((a, GLASS["u"][0] - 0.055), (GLASS["u"][1] + 0.055, b)):
                if 0.004 < lip1 - lip0 < pitch:
                    span(lip0 + 0.0008, GLASS["v"][0] - 0.05, -0.030, lip1, GLASS["v"][1] + 0.05, 0.0, c["floor"], bevel=0.0025)
        for v0, v1 in runs:
            joint = v0 + rng.uniform(0.3, 0.7) * (v1 - v0)
            for p, q in ((v0, joint), (joint, v1)):
                span(a + 0.0008, p + 0.0008, -0.030, b - 0.0008, q - 0.0008, 0.0, c["floor"], bevel=0.0025)
    (a, b), (p, q) = GLASS["u"], GLASS["v"]
    for u0, u1, v0, v1 in around(((a - 0.055, b + 0.055), (p - 0.055, q + 0.055)), ((a, b), (p, q))):
        span(u0, v0, -0.03, u1, v1, 0.003, c["brass"], bevel=0.002)
    span(a, p, -0.034, b, q, 0.001, c["underfoot"], bevel=0)
    for v in (p + (q - p) / 3, p + 2 * (q - p) / 3):
        span(a, v - 0.022, -0.15, b, v + 0.022, -0.036, c["steel"], bevel=0.004)
    for u in np.linspace(a, b, 5)[1:-1]:
        span(u - 0.018, p, -0.13, u + 0.018, q, -0.036, c["steel"], bevel=0.004)
    rivets = [(u, v, 0.003) for u in np.linspace(a - 0.028, b + 0.028, 19) for v in (p - 0.028, q + 0.028)] + [(u, v, 0.003) for v in np.linspace(p, q, 18)[1:-1] for u in (a - 0.028, b + 0.028)]
    studs(rivets, (0, 0, 1), 0.006, c["brass"], height=0.35)


def ceiling(c):
    whole, hole = ((BACK - WALL, FRONT + WALL), (-HALF - WALL, HALF + WALL)), (SKYLIGHT["u"], SKYLIGHT["v"])
    for u0, u1, v0, v1 in around(whole, hole):
        span(u0, v0, HIGH, u1, v1, HIGH + 0.12, c["steel"], bevel=0)
    pitch = 0.1019
    for k in range(42):
        a, b = BACK + k * pitch, min(BACK + (k + 1) * pitch, FRONT)
        crossed = b > SKYLIGHT["u"][0] - 0.04 and a < SKYLIGHT["u"][1] + 0.04
        for v0, v1 in ((-HALF, SKYLIGHT["v"][0]), (SKYLIGHT["v"][1], HALF)) if crossed else ((-HALF, HALF),):
            span(a + 0.0008, v0, HIGH - 0.016, b - 0.0008, v1, HIGH, c["cedar"], bevel=0.0045)
    (a, b), (p, q) = SKYLIGHT["u"], SKYLIGHT["v"]
    lay = Matrix.Translation(((a + b) / 2, 0, HIGH - 0.022)) @ Matrix.Rotation(math.pi, 4, "X")
    plate(rounded(b - a + 0.13, q - p + 0.13, 0.05), 0.02, lay, c["steel"], holes=(rounded(b - a - 0.04, q - p - 0.04, 0.12, 10),), bevel=0.004)
    span(a, p, HIGH + 0.10, b, q, HIGH + 0.11, c["glass"], bevel=0)
    for v in (-4.52, -2.82, -0.92, 0.92, 2.82, 4.52):
        span(BACK, v - 0.035, HIGH - 0.075, FRONT, v + 0.035, HIGH - 0.012, c["steel"], bevel=0.010)
        studs([(u, v + s * 0.0355, HIGH - 0.045) for u in np.linspace(BACK + 0.12, FRONT - 0.12, 20) for s in (1,)], (0, 1, 0), 0.0055, c["brass"])
        studs([(u, v - 0.0355, HIGH - 0.045) for u in np.linspace(BACK + 0.12, FRONT - 0.12, 20)], (0, -1, 0), 0.0055, c["brass"])
    for frame, x0, x1 in ((AHEAD, -HALF, HALF), (BEHIND, -HALF, HALF), (LEFT, BACK, FRONT), (RIGHT, BACK, FRONT)):
        slab(frame, x0, 0.0, HIGH - 0.085, x1, 0.032, HIGH, c["dark"], bevel=0.010)


def shell(c):
    panes = [(*bay, SILL, HEAD) for bay in BAYS] + [(*LOOKOUT, 0.10, HEAD)]
    wall(AHEAD, -HALF - WALL, HALF + WALL, panes, c)
    for x0, x1, z0, z1 in panes:
        pane(AHEAD, x0, x1, z0, z1, c)
    kitchen = (-2.62, -0.98, 1.16, 1.98)
    wall(BEHIND, -HALF - WALL, HALF + WALL, [(-0.50, 0.50, 0, 2.12), kitchen], c)
    pane(BEHIND, *kitchen, c, 0.10)
    side = (1.02, 3.72, 0.80, HEAD)
    wall(LEFT, BACK, FRONT, [side], c)
    pane(LEFT, *side, c)
    corner, (a, b) = (3.02, 4.18, 1.18, HEAD), EXIT["u"]
    wall(RIGHT, BACK, FRONT, [corner, (a, b, 0, EXIT["tall"] + 0.02)], c)
    pane(RIGHT, *corner, c)
    for x in (a, b):
        slab(RIGHT, x - 0.035, -WALL - 0.012, 0, x + 0.035, 0.030, EXIT["tall"] + 0.05, c["steel"], bevel=0.008)
    slab(RIGHT, a - 0.035, -WALL - 0.012, EXIT["tall"], b + 0.035, 0.030, EXIT["tall"] + 0.07, c["steel"], bevel=0.008)
    slab(RIGHT, a, -WALL - 0.012, -0.03, b, 0.012, 0.004, c["zinc"], bevel=0.002)
    for frame, runs in ((AHEAD, [(-HALF, HALF)]), (BEHIND, [(-HALF, -0.58), (0.58, HALF)]), (LEFT, [(BACK, FRONT)]), (RIGHT, [(BACK, a - 0.04), (b + 0.04, FRONT)])):
        for x0, x1 in runs:
            slab(frame, x0, 0.014, 0, x1, 0.030, 0.085, c["dark"], bevel=0.005)
    slab(AHEAD, -HALF, 0.014, SILL - 0.115, LOOKOUT[0] - 0.08, 0.050, SILL - 0.065, c["dark"], bevel=0.008)
    slab(AHEAD, LOOKOUT[1] + 0.08, 0.014, SILL - 0.115, HALF, 0.050, SILL - 0.065, c["dark"], bevel=0.008)
    for s in (-1, 1):
        for u in (BACK + 0.012, FRONT - 0.012):
            cylinder(0.035, HIGH, (u, s * (HALF - 0.012), HIGH / 2), c["steel"], segments=20)
    for v0, v1, z0, z1 in ((-0.50, -0.452, 0, 2.12), (0.452, 0.50, 0, 2.12), (-0.50, 0.50, 2.09, 2.12)):
        span(-0.02, v0, z0, BACK + 0.02, v1, z1, c["dark"], bevel=0.004)
    for s in (-1, 1):
        slab(BEHIND, min(s * 0.46, s * 0.55), 0.01, 0, max(s * 0.46, s * 0.55), 0.040, 2.12, c["steel"], bevel=0.006)
    slab(BEHIND, -0.55, 0.01, 2.095, 0.55, 0.040, 2.185, c["steel"], bevel=0.006)
    span(-0.02, -0.455, -0.045, BACK + 0.01, 0.455, 0.0, c["dark"], bevel=0.003)


def inner_leaf(c):
    """The cabin's side of the hotel's door."""
    parts = [span(-0.041, -0.455, 0.004, -0.004, 0.455, 2.095, c["dark"], bevel=0.003)]
    for k in range(20):
        parts.append(span(-0.004, -0.45, 0.006 + 0.1043 * k + 0.0008, 0.011, 0.45, 0.006 + 0.1043 * (k + 1) - 0.0008, c["cedar"], bevel=0.0045))
    rim = Matrix(((0, 0, 1, 0.016), (1, 0, 0, 0), (0, 1, 0, 1.05), (0, 0, 0, 1)))
    parts.append(plate(rounded(0.90, 2.08, 0.06), 0.012, rim, c["steel"], holes=(rounded(0.74, 1.92, 0.12, 10),), bevel=0.004))
    parts.append(studs([(0.022, s * 0.41, z) for s in (-1, 1) for z in np.linspace(0.1, 2.0, 12)], (1, 0, 0), 0.0065, c["brass"]))
    parts.append(picture((0.0135, 0, 1.62), 0.46, 0.265, (1, 0, 0), material("loadplate", image="loadplate", rough=0.25)))
    parts.append(span(0.010, 0.33, 0.96, 0.018, 0.40, 1.16, c["brass"], bevel=0.003))
    parts.append(tube([(0.014, 0.365, 1.06), (0.066, 0.365, 1.06), (0.072, 0.25, 1.055)], 0.0095, c["brass"], resolution=4))
    return join_leaf(parts, "door_106_inner", (0, -0.455, 0))


def sliding_door(c):
    """Steel below, glass above, on a rail outside the end wall."""
    a, b = EXIT["u"]
    middle, wide, tall, v = (a + b) / 2, b - a + 0.05, EXIT["tall"], -HALF - WALL / 2
    lay = Matrix(((1, 0, 0, middle), (0, 0, -1, v), (0, 1, 0, tall / 2), (0, 0, 0, 1)))
    hole = rounded(wide - 0.22, 1.12, 0.12, 10, (0, 0.38))
    parts = [plate(rounded(wide, tall - 0.012, 0.02), 0.036, lay, c["steel"], holes=(hole,), bevel=0.004)]
    seal = [lay @ Vector((x, y, s * 0.019)) for s in (1,) for x, y in hole]
    parts.append(tube(seal, 0.011, c["rubber"], closed=True, smooth_path=False, resolution=3))
    parts.append(tube([lay @ Vector((x, y, -0.019)) for x, y in hole], 0.011, c["rubber"], closed=True, smooth_path=False, resolution=3))
    parts.append(span(a + 0.05, v - 0.004, 0.80, b - 0.05, v + 0.004, 2.0, c["glass"], bevel=0))
    for k in range(6):
        parts.append(span(a + 0.10, v + 0.018, 0.16 + 0.095 * k, b - 0.10, v + 0.028, 0.16 + 0.095 * k + 0.094, c["cedar"], bevel=0.004))
    for s in (-1, 1):
        parts.append(tube([(a + 0.055, v + s * 0.018, 0.92), (a + 0.055, v + s * 0.052, 0.94), (a + 0.055, v + s * 0.052, 1.20), (a + 0.055, v + s * 0.018, 1.22)], 0.009, c["brass"], resolution=4))
    return join_leaf(parts, "door_porch", (middle, v, 0))


def porch(c):
    """An open platform on the end of the car: bars underfoot, a rail to hold, and air."""
    (a, b), near, far = PORCH["u"], HALF + WALL, PORCH["to"]
    for u in (a, b, (a + b) / 2):
        span(u - 0.03, -far, -0.16, u + 0.03, -near, -0.045, c["steel"], bevel=0.006)
    for v in (-far + 0.03, -near - 0.03):
        span(a - 0.03, v - 0.03, -0.16, b + 0.03, v + 0.03, 0.002, c["steel"], bevel=0.006)
    for u in np.arange(a + 0.02, b, 0.036):
        span(u - 0.0025, -far + 0.05, -0.040, u + 0.0025, -near - 0.05, 0.0, c["wire"], bevel=0)
    for v in np.arange(-far + 0.12, -near - 0.05, 0.10):
        span(a, v - 0.003, -0.012, b, v + 0.003, -0.002, c["wire"], bevel=0)
    rail = [(a, -near, 1.08), (a, -far, 1.08), (b, -far, 1.08), (b, -near, 1.08)]
    pipe(rail, 0.024, c["steel"], bend=0.12)
    for z in (0.10, 0.58):
        pipe([(x, y, z) for x, y, _ in rail], 0.014, c["steel"], bend=0.12)
    posts = [(a, -far + 0.10), (b, -far + 0.10), (a, -near - 0.72), (b, -near - 0.72), ((a + b) / 2 - 0.4, -far), ((a + b) / 2 + 0.4, -far)]
    for u, v in posts:
        cylinder(0.018, 1.08, (u, v, 0.54), c["steel"], segments=16)
    wires = lambda p, q, count: [tube([(*[p[i] + (q[i] - p[i]) * k / count for i in (0, 1)], 0.10), (*[p[i] + (q[i] - p[i]) * k / count for i in (0, 1)], 1.06)], 0.0035, c["wire"], smooth_path=False, resolution=1) for k in range(1, count)]
    wires((a, -near), (a, -far), 14), wires((b, -near), (b, -far), 14), wires((a, -far), (b, -far), 24)
    span(a - 0.1, -far - 0.05, HIGH + 0.02, b + 0.1, -near, HIGH + 0.06, c["steel"], bevel=0.01)
    for k in range(9):
        w = (b - a + 0.16) / 9
        span(a - 0.08 + k * w + 0.001, -far - 0.03, HIGH + 0.004, a - 0.08 + (k + 1) * w - 0.001, -near, HIGH + 0.02, c["cedar"], bevel=0.004)
    for u in (a, b):
        cylinder(0.026, HIGH, (u, -far + 0.02, HIGH / 2), c["steel"], segments=20)
        tube([(u, -far + 0.02, 1.9), (u, -far + 0.10, 2.25), (u, -far + 0.45, HIGH)], 0.014, c["steel"])
    sphere(0.055, (2.2, -near - 0.75, HIGH - 0.03), c["bulb"], scale=(1, 1, 0.8)), torus(0.062, 0.010, (2.2, -near - 0.75, HIGH - 0.012), c["brass"], segments=32)
    light("POINT", (2.2, -near - 0.75, HIGH - 0.13), 9, (1, 0.72, 0.42), 0.06)


def weatherside(c, numbered=True):
    """Ribs, a band of cream and the car's number on the end wall, and a lip round the roof."""
    out = -HALF - WALL
    for u in (BACK + 0.05, 0.86, 1.62, 2.78, FRONT - 0.02, FRONT + WALL - 0.03):
        span(u - 0.03, out - 0.030, -0.14, u + 0.03, out + 0.002, HIGH + 0.02, c["steel"], bevel=0.008)
        studs([(u, out - 0.030, z) for z in np.linspace(0.05, HIGH - 0.1, 16)], (0, -1, 0), 0.007, c["steel"], height=0.5)
    for a, b in ((BACK - WALL, 1.62), (2.78, FRONT + WALL)):
        span(a, out - 0.010, 0.62, b, out + 0.002, 0.78, c["cream"], bevel=0.003)
    if numbered:
        picture((1.24, out - 0.004, 1.42), 0.44, 0.616, (0, -1, 0), material("carnumber", image="carnumber", rough=0.4))
    corners = [(BACK - WALL + 0.04, s * (HALF + WALL), HIGH + 0.05) for s in (-1, 1)]
    ends = [(FRONT + WALL, s * (HALF + WALL), HIGH + 0.05) for s in (1, -1)]
    pipe([corners[0], ends[1], ends[0], corners[1]], 0.032, c["steel"], bend=0.05)


def hanger(c):
    """What it all hangs from: an arm out of the roof to a carriage of wheels on two ropes."""
    u, rope, gauge = HANGER["u"], HANGER["rope"], HANGER["gauge"]
    foot, neck = HIGH + 0.12, rope - 0.62
    for s in (-1, 1):
        for t in (-1, 1):
            tube([(u + s * 0.85, t * 1.05, foot), (u + s * 0.13, t * 0.10, neck - 0.55), (u + s * 0.13, t * 0.10, neck)], 0.055, c["steel"], smooth_path=False)
            box((0.30, 0.30, 0.03), (u + s * 0.85, t * 1.05, foot + 0.015), c["steel"], bevel=0.005)
            studs([(u + s * 0.85 + i * 0.11, t * 1.05 + j * 0.11, foot + 0.03) for i in (-1, 1) for j in (-1, 1)], (0, 0, 1), 0.016, c["zinc"])
    for z, w in ((foot + 0.95, 0.60), (foot + 1.95, 0.36)):
        reach = w * 0.98
        ring = [(u - reach, -w * 1.2, z), (u + reach, -w * 1.2, z), (u + reach, w * 1.2, z), (u - reach, w * 1.2, z)]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            tube([p, q], 0.028, c["steel"], smooth_path=False)
    cylinder(0.11, 1.05, (u, 0, neck), c["zinc"], rot=(0, 90, 0), segments=32)
    for s in (-1, 1):
        x = u + s * gauge
        box((0.045, 2.5, 0.20), (x + s * 0.10, 0, neck + 0.24), c["steel"], bevel=0.02)
        box((0.045, 2.5, 0.20), (x - s * 0.10, 0, neck + 0.24), c["steel"], bevel=0.02)
        box((0.26, 0.24, 0.40), (x, 0, neck + 0.08), c["steel"], bevel=0.03)
        for k in range(6):
            v = -1.05 + 0.42 * k
            lathe([(0.03, -0.045), (0.19, -0.045), (0.19, -0.03), (0.155, 0), (0.19, 0.03), (0.19, 0.045), (0.03, 0.045)], (x, v, rope + 0.155), c["zinc"], rot=(0, 90, 0), segments=32)
            cylinder(0.035, 0.27, (x, v, rope + 0.155), c["brass"], rot=(0, 90, 0), segments=16)
            for t in (-1, 1):
                box((0.02, 0.07, 0.34), (x + t * 0.10, v, neck + 0.45), c["steel"], bevel=0.004)
    box((0.10, 0.5, 0.12), (u, 0, neck + 0.30), c["steel"], bevel=0.02)


def hidden(c):
    """Only here to keep the light honest."""
    dark = material("hotelside", (0.3, 0.27, 0.22), 0.9)
    return [box((0.04, 1.2, 2.4), (-0.10, 0, 1.2), dark, bevel=0)]
