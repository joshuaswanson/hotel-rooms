"""The shell of the lair: black stone and board-marked concrete, a lounge sunk in the floor, and a window that leans out over the crater."""

import os

import numpy as np
from corridor_door import join_leaf
from disco_house import surface
from kit import *
from lair_plan import *

SHOWN = os.environ.get("PREVIEW") == "1"


def coded(name, colour, channel, group="fire", power=6.0):
    """A lamp that keeps to one channel of its light map, to be given its colour live."""
    mat = material(name, colour, 0.4, glow=colour if SHOWN else tuple(float(k == channel) for k in range(3)), power=power)
    mat["group"] = group
    return mat


def lamp(kind, at, energy, colour, channel, **options):
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group="fire", **options)


def fires():
    """The lake, the river under the floor and the alarm, one channel each."""
    ember = (1.0, 0.24, 0.05)
    lamp("AREA", (FRONT + 9, 0, -9), 17000, ember, 0, size=26, size_y=26, rot=(0, 145, 0))
    lamp("AREA", (sum(RIVER) / 2, 0, -RIVER_DEEP + 0.05), 300, ember, 1, size=0.8, size_y=LEFT - RIGHT, rot=(180, 0, 0))
    if not SHOWN:
        for u, v, z in ((0.45, -1.2, 2.9), (4.0, -5.6, 3.0), (4.0, 5.6, 3.1), (1.7, 9.2, 2.3)):
            lamp("POINT", (u, v, z), 60, (1, 0, 0), 2, size=0.06)


def bounds():
    """What nobody walks through."""
    collider(BACK - 0.3, RIGHT, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, LEFT)
    collider(BACK, RIGHT - 0.3, FRONT + 1, RIGHT + 0.02), collider(FRONT - 0.13, RIGHT, FRONT + 0.3, LEFT)
    collider(BACK, LEFT - 0.02, PASSAGE["u"][0], DEN["v"][0]), collider(PASSAGE["u"][1], LEFT - 0.02, FRONT + 1, DEN["v"][0])
    (u0, u1), (v0, v1) = DEN["u"], DEN["v"]
    collider(u0 - 0.3, v0, u0, v1), collider(u1, v0, u1 + 0.3, v1), collider(u0, v1, u1, v1 + 0.3)


def stuff():
    return {
        "stone": material("lairstone", (0.016, 0.015, 0.017), 0.10, coat=0.9),
        "honed": material("lairhoned", (0.030, 0.028, 0.030), 0.45),
        "concrete": material("lairconcrete", (0.17, 0.16, 0.155), 0.75),
        "brass": material("lairbrass", (0.80, 0.55, 0.24), 0.24, 1.0),
        "gunmetal": material("lairgunmetal", (0.12, 0.12, 0.13), 0.32, 1.0),
        "walnut": material("lairwalnut", scan="american_walnut_veneer", tile=0.9, mapping="grain", tint=(0.62, 0.44, 0.34)),
        "leather": material("lairleather", (0.78, 0.74, 0.68), 0.42),
        "carpet": material("lairwool", (0.11, 0.10, 0.105), 1.0),
        "pane": material("glass_lair", (0.80, 0.86, 0.90), 0.02, alpha=0.05),
        "black_hide": material("blackhide", (0.022, 0.020, 0.021), 0.38, coat=0.15),
        "globe": material("lairglobe", (1.0, 0.72, 0.44), 0.4, glow=(1.0, 0.62, 0.30), power=5),
        "cove": material("laircove", (1.0, 0.62, 0.30), 0.4, glow=(1.0, 0.58, 0.26), power=5.0),
    }


def slab(outline, holes, low, high, mat, name):
    return plate(outline, high - low, Matrix.Translation((0, 0, (low + high) / 2)), mat, holes=holes, bevel=0, name=name)


def oblong(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def ground(c):
    span(-0.02, -0.462, -0.045, BACK + 0.01, 0.462, 0.0, c["brass"], bevel=0.003)
    pit = circle(PIT_RADIUS, 96, PIT)
    slab(oblong(BACK, RIGHT, RIVER[0], LEFT), (), -0.16, 0, c["stone"], "floor_door")
    slab(oblong(RIVER[1], RIGHT, FRONT, LEFT), (pit,), -0.16, 0, c["stone"], "floor_room")
    for u in RIVER:
        side = 1 if u == RIVER[0] else -1
        span(min(u, u + side * 0.045), RIGHT, -0.05, max(u, u + side * 0.045), LEFT, 0.002, c["brass"], bevel=0.001)
        span(u - 0.05, RIGHT, -RIVER_DEEP, u + 0.05, LEFT, -0.16, c["honed"], bevel=0)
    for v in (RIGHT, LEFT):
        span(RIVER[0], v - 0.03, -RIVER_DEEP, RIVER[1], v + 0.03, -0.1, c["honed"], bevel=0)
    for k in range(1, 8):
        v = RIGHT + (LEFT - RIGHT) * k / 8
        span(RIVER[0], v - 0.018, -0.12, RIVER[1], v + 0.018, -0.022, c["gunmetal"], bevel=0.002)
    span(RIVER[0] + 0.045, RIGHT, -0.022, RIVER[1] - 0.045, LEFT, 0, c["pane"], bevel=0)
    for u in np.arange(RIVER[1] + 1.2, FRONT, 1.2):
        for v0, v1 in ((RIGHT, LEFT),):
            gap = math.sqrt(max(0, PIT_RADIUS**2 - (u - PIT[0]) ** 2))
            for a, b in ((v0, PIT[1] - gap - 0.06), (PIT[1] + gap + 0.06, v1)) if gap else ((v0, v1),):
                span(u - 0.003, a, -0.002, u + 0.003, b, 0.0012, c["brass"], bevel=0)


def wedge(obj, turn, radius):
    """Bends a cushion that lies out along the first axis round the middle of the lounge."""
    bpy.context.view_layer.update()
    matrix = obj.matrix_world.copy()
    for vertex in obj.data.vertices:
        p = matrix @ vertex.co
        vertex.co = around(PIT, p.x - PIT[0], turn + (p.y - PIT[1]) / radius, p.z)
    obj.matrix_world = Matrix()


def lounge(c):
    """Two steps down on the side of the door, and a sofa round the rest."""
    lathe([(0, -PIT_DEEP - 0.12), (PIT_RADIUS + 0.12, -PIT_DEEP - 0.12), (PIT_RADIUS + 0.12, -0.10), (PIT_RADIUS + 0.03, -0.10), (PIT_RADIUS + 0.03, -PIT_DEEP - 0.02), (0, -PIT_DEEP - 0.02)], (*PIT, 0), c["honed"], segments=96)
    lathe([(0, 0), (PIT_RADIUS + 0.02, 0)], (*PIT, -PIT_DEEP), c["carpet"], segments=96)
    lathe([(PIT_RADIUS, -PIT_DEEP), (PIT_RADIUS, 0.0)][::-1], (*PIT, 0), c["walnut"], segments=96)
    lathe([(PIT_RADIUS - 0.01, -0.03), (PIT_RADIUS - 0.01, 0.004), (PIT_RADIUS + 0.045, 0.004), (PIT_RADIUS + 0.045, -0.03)], (*PIT, 0), c["brass"], segments=96)
    lathe([(PIT_RADIUS - 0.02, -0.055), (PIT_RADIUS - 0.045, -0.055), (PIT_RADIUS - 0.045, -0.035), (PIT_RADIUS - 0.02, -0.035)], (*PIT, 0), c["cove"], segments=96)
    tread = [around(PIT, r, t)[:2] for r, ts in ((PIT_RADIUS - 0.005, np.linspace(math.pi - 0.42, math.pi + 0.42, 14)), (PIT_RADIUS - 0.36, np.linspace(math.pi + 0.42, math.pi - 0.42, 14))) for t in ts]
    slab(tread, (), -PIT_DEEP, -PIT_DEEP / 2, c["stone"], "pit_step")
    seats, spread = 9, math.tau - 1.30
    for k in range(seats):
        a = math.pi + 0.65 + spread * (k + 0.5) / seats
        cushion((0.70, spread / seats * (PIT_RADIUS - 0.42) - 0.012, 0.20), around(PIT, PIT_RADIUS - 0.44, 0, -PIT_DEEP + 0.27), c["leather"], puff=0.28, seed=k, name="pit_seat")
        wedge(bpy.context.scene.collection.objects[-1], a, PIT_RADIUS - 0.44)
        cushion((0.17, spread / seats * (PIT_RADIUS - 0.14) - 0.012, 0.42), around(PIT, PIT_RADIUS - 0.14, 0, -PIT_DEEP + 0.55), c["leather"], rot=(0, -8, 0), puff=0.30, seed=k + 30, name="pit_back")
        wedge(bpy.context.scene.collection.objects[-1], a, PIT_RADIUS - 0.14)
    base = [around(PIT, r, t)[:2] for r, ts in ((PIT_RADIUS - 0.03, np.linspace(-math.pi + 0.65, math.pi - 0.65, 60)), (PIT_RADIUS - 0.74, np.linspace(math.pi - 0.65, -math.pi + 0.65, 60))) for t in ts]
    slab(base, (), -PIT_DEEP, -PIT_DEEP + 0.17, c["walnut"], "pit_base")


def ceiling(c):
    """Concrete ribs that run from the walls to a ring of light over the lounge."""
    u, v, r = OCULUS
    slab(oblong(BACK, RIGHT, FRONT + LEAN + 0.2, LEFT), (circle(r, 96, (u, v)),), HIGH + 0.02, HIGH + 0.20, c["concrete"], "roof")
    lathe([(r + 0.16, HIGH + 0.02), (r + 0.16, HIGH - 0.26), (r, HIGH - 0.26), (r, HIGH + 0.75)], (u, v, 0), c["concrete"], segments=96)
    lathe([(r - 0.002, HIGH - 0.20), (r - 0.05, HIGH - 0.20), (r - 0.05, HIGH - 0.17), (r - 0.002, HIGH - 0.17)], (u, v, 0), c["cove"], segments=96)
    lathe([(0, HIGH + 0.75), (r, HIGH + 0.75)][::-1], (u, v, 0), c["honed"], segments=96)
    for k in range(RIBS):
        a = (k + 0.5) / RIBS * math.tau
        reach = min([(FRONT + LEAN - 0.1 - u) / math.cos(a)] if math.cos(a) > 1e-6 else [(BACK - u) / math.cos(a)])
        reach = min(reach, (LEFT - v) / abs(math.sin(a))) if abs(math.sin(a)) > 1e-6 else reach
        way, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        rows = []
        for along, drop in ((r + 0.14, 0.24), (reach, 0.40)):
            mid = Vector((u, v, 0)) + way * along
            rows.append([mid + side * s + Vector((0, 0, z)) for s, z in ((-0.085, HIGH + 0.02), (-0.055, HIGH - drop), (0.055, HIGH - drop), (0.085, HIGH + 0.02))])
        surface("rib", rows, c["concrete"], smooth=None)
    for k in range(-3, 4):
        w = k * r / 4
        half = math.sqrt(r * r - w * w)
        span(u - half, v + w - 0.02, HIGH + 0.02, u + half, v + w + 0.02, HIGH + 0.14, c["gunmetal"], bevel=0.003)
        span(u + w - 0.02, v - half, HIGH + 0.03, u + w + 0.02, v + half, HIGH + 0.13, c["gunmetal"], bevel=0.003)


def window(c):
    """Seven leaning panes between brass-edged fins."""
    count = 7
    for k in range(count + 1):
        v = RIGHT + (LEFT - RIGHT) * k / count
        for a, b, wide, mat in ((-0.10, 0.10, 0.035, c["gunmetal"]), (-0.112, -0.10, 0.039, c["brass"])):
            corners = [(glass_at(0) + a, 0), (glass_at(0) + b, 0), (glass_at(HIGH) + b, HIGH + 0.02), (glass_at(HIGH) + a, HIGH + 0.02)]
            points = [(x, v + s * wide, z) for s in (-1, 1) for x, z in corners]
            mesh_object("fin", points, [(0, 1, 2, 3), (7, 6, 5, 4), *((k, k + 4, (k + 1) % 4 + 4, (k + 1) % 4) for k in range(4))], [(0, 0)] * 8, mat, smooth=None)
    quad([(glass_at(0), RIGHT, 0), (glass_at(HIGH), RIGHT, HIGH), (glass_at(HIGH), LEFT, HIGH), (glass_at(0), LEFT, 0)], c["pane"], "lairpane")
    span(FRONT - 0.13, RIGHT, 0, FRONT + 0.12, LEFT, 0.07, c["gunmetal"], bevel=0.006)


def walls(c):
    """Stone panels with shadow gaps; the tank, the map and the passage are let into them."""
    def panels(axis, low, high, at, openings, face):
        count = max(1, round((high - low) / 1.1))
        edges = sorted({low, high, *(x for o in openings for x in o[:2]), *(low + (high - low) * k / count for k in range(count + 1) if not any(o[0] - 0.25 < low + (high - low) * k / count < o[1] + 0.25 for o in openings))})
        for a, b in zip(edges, edges[1:]):
            hole = next((o for o in openings if o[0] <= (a + b) / 2 <= o[1]), None)
            for z0, z1 in ((0, HIGH + 0.02),) if not hole else ((0, hole[2]), (hole[3], HIGH + 0.02)):
                if z1 - z0 < 0.02:
                    continue
                deep = sorted((at, at + face * 0.09))
                spot = (a + 0.004, deep[0], z0, b - 0.004, deep[1], z1) if axis == "u" else (deep[0], a + 0.004, z0, deep[1], b - 0.004, z1)
                span(*spot, c["honed"], bevel=0.004, name="panel")
    panels("u", BACK, FRONT + LEAN, LEFT, [(*PASSAGE["u"], 0, PASSAGE["z"]), (*TANK["u"], *TANK["z"])], 1)
    panels("u", BACK, FRONT + LEAN, RIGHT, [], -1)
    panels("v", RIGHT, LEFT, BACK, [(-0.50, 0.50, 0, 2.13)], -1)
    for a, b, z0, z1 in ((-0.52, -0.462, 0, 2.15), (0.462, 0.52, 0, 2.15), (-0.52, 0.52, 2.102, 2.15)):
        span(-0.02, a, z0, BACK + 0.012, b, z1, c["brass"], bevel=0.002)


def spotlights(c):
    """Brass cans let into the ribs."""
    for u, v, power, wide in CANS:
        lathe([(0.050, 0), (0.058, 0), (0.058, 0.16), (0.050, 0.16)], (u, v, HIGH - 0.17), c["brass"], segments=32)
        lathe([(0, 0.04), (0.048, 0.04)][::-1], (u, v, HIGH - 0.17), c["globe"], segments=24)
        light("SPOT", (u, v, HIGH - 0.18), power, (1.0, 0.76, 0.52), size=0.04, spot=wide, blend=0.8)


def den(c):
    """What the bookcase hides."""
    (u0, u1), (v0, v1), high = DEN["u"], DEN["v"], DEN["z"]
    (p0, p1), (z0, z1) = PORT["v"], PORT["z"]
    span(u0, v0 - 0.12, -0.12, u1, v1, 0, c["honed"], bevel=0)
    span(u0, v0, high, u1, v1, high + 0.1, c["concrete"], bevel=0)
    span(u0 - 0.1, v0, 0, u0, v1, high, c["concrete"], bevel=0)
    span(u0, v1, 0, u1, v1 + 0.1, high, c["concrete"], bevel=0)
    for a, b, low, top in ((v0, p0, 0, high), (p1, v1, 0, high), (p0, p1, 0, z0), (p0, p1, z1, high)):
        span(u1, a, low, u1 + 0.1, b, top, c["concrete"], bevel=0)
    for a, b, low, top in ((p0 - 0.04, p1 + 0.04, z0 - 0.04, z0), (p0 - 0.04, p1 + 0.04, z1, z1 + 0.04), (p0 - 0.04, p0, z0, z1), (p1, p1 + 0.04, z0, z1)):
        span(u1 - 0.02, a, low, u1 + 0.1, b, top, c["brass"], bevel=0.003)
    for k in range(4):
        v = v0 + (v1 - v0) * (k + 0.5) / 4
        span(u0, v - 0.05, high - 0.16, u1, v + 0.05, high, c["gunmetal"], bevel=0.003)
    span(u0 + 0.02, v0 + 0.05, high - 0.05, u0 + 0.05, v1 - 0.05, high - 0.03, c["cove"], bevel=0)


def inner_leaf(c):
    """The lair's side of the hotel's door: black stone in a brass edge."""
    parts = [span(-0.041, -0.455, 0.004, -0.004, 0.455, 2.095, c["gunmetal"], bevel=0.003)]
    parts += [span(-0.004, -0.445 + 0.223 * k, 0.012, 0.006, -0.445 + 0.223 * k + 0.219, 2.087, c["stone"], bevel=0.002) for k in range(4)]
    parts.append(span(0.004, 0.375, 0.94, 0.017, 0.435, 1.16, c["brass"], bevel=0.003))
    parts.append(tube([(0.014, 0.405, 1.06), (0.066, 0.405, 1.06), (0.072, 0.29, 1.055)], 0.0095, c["brass"], resolution=4))
    return join_leaf(parts, "door_109_inner", (0, -0.455, 0))


def backing(c):
    """Rock behind the panels, so that nothing shows through the gaps between them."""
    (p0, p1), top = PASSAGE["u"], PASSAGE["z"]
    (u0, u1), (z0, z1) = TANK["u"], TANK["z"]
    far, inner, outer = FRONT + LEAN + 0.3, LEFT + 0.095, LEFT + 0.115
    for a, b, low, high in ((-0.1, p0, -0.1, HIGH + 0.1), (p0, p1, top, HIGH + 0.1), (p1, u0, -0.1, HIGH + 0.1), (u0, u1, -0.1, z0), (u0, u1, z1, HIGH + 0.1), (u1, far, -0.1, HIGH + 0.1)):
        span(a, inner, low, b, outer, high, c["black_hide"], bevel=0)
    span(-0.1, -outer, -0.1, far, -inner, HIGH + 0.1, c["black_hide"], bevel=0)
    for a, b, low in ((-outer, -0.52, -0.1), (0.52, outer, -0.1), (-0.52, 0.52, 2.15)):
        span(BACK - 0.115, a, low, BACK - 0.095, b, HIGH + 0.1, c["black_hide"], bevel=0)


def crater(c):
    """Only for previews: the browser draws the real one."""
    rock, lava = material("previewrock", (0.05, 0.045, 0.045), 0.9), material("previewlava", (1, 0.2, 0.02), 0.6, glow=(1.0, 0.16, 0.015), power=7)
    lathe([(0, 0), (CRATER, 0)], (FRONT + CRATER * 0.9, 0, LAVA), lava, segments=64)
    lathe([(CRATER * (1 + 0.18 * math.sin(k * 2.3) * (k > 0)), k * 6.0) for k in range(9)][::-1], (FRONT + CRATER * 0.9, 0, LAVA), rock, segments=80, sweep=200, rot=(0, 0, -100))
    span(RIVER[0], RIGHT, -RIVER_DEEP - 0.05, RIVER[1], LEFT, -RIVER_DEEP, lava, bevel=0)


def shell(c):
    bounds(), fires()
    ground(c), lounge(c), ceiling(c), window(c), walls(c), backing(c), den(c), spotlights(c)
    if SHOWN:
        crater(c)
