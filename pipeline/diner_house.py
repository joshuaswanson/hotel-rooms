"""The diner itself: chequered vinyl, enamel and steel, a stepped ceiling with neon tucked into it, and windows on the car park."""

import json
import os

import numpy as np
from corridor_door import join_leaf
from diner_plan import *
from disco_house import surface
from kit import *

SHOWN = os.environ.get("PREVIEW") == "1"
PINK, TEAL, GLOW = (1.0, 0.10, 0.42), (0.04, 0.85, 0.80), (1.0, 0.52, 0.20)
SIGNS = json.loads((ROOT / "assets" / "generated" / "dinerneon.json").read_text())


def coded(name, colour, channel, power=6.0):
    """A lamp that keeps to one channel of its light map, to be given its colour live."""
    mat = material(name, colour, 0.4, glow=colour if SHOWN else tuple(float(k == channel) for k in range(3)), power=power)
    mat["group"] = "neon"
    return mat


def lamp(kind, at, energy, colour, channel, **options):
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group="neon", **options)


def stuff():
    vinyl = lambda name, colour: material(name, colour, 0.30, coat=0.45)
    lit = lambda name, picture, power: material(name, image=picture, rough=0.35, glow=(1, 1, 1), power=power)
    return {
        "floor": material("dinerfloor", scan="dinerfloor", tile=0.62, mapping="world", bump=0.6),
        "chrome": material("dinerchrome", (0.80, 0.80, 0.82), 0.10, 1.0),
        "fluting": material("dinerfluting", (0.58, 0.57, 0.59), 0.30, 0.55, coat=0.3),
        "steel": material("dinersteel", (0.60, 0.61, 0.62), 0.30, 1.0),
        "enamel": material("dinerenamel", (0.80, 0.77, 0.72), 0.22, coat=0.5),
        "rose": material("dinerrose", (0.78, 0.46, 0.47), 0.30, coat=0.4),
        "deep": material("dinerteal", (0.012, 0.22, 0.23), 0.16, coat=0.7),
        "stripes": [material(f"dinerstripe{k}", colour, 0.25, coat=0.5) for k, colour in enumerate(((0.80, 0.05, 0.26), (0.24, 0.07, 0.50), (0.0, 0.42, 0.44)))],
        "ceiling": material("dinerceiling", (0.76, 0.73, 0.69), 0.75),
        "tile": material("kitchentile", (0.76, 0.77, 0.75), 0.15, coat=0.6),
        "black": material("dinerblack", (0.018, 0.017, 0.020), 0.28, coat=0.4),
        "rubber": material("dinerrubber", (0.020, 0.020, 0.022), 0.75),
        "pinkvinyl": vinyl("pinkvinyl", (0.72, 0.045, 0.19)),
        "tealvinyl": vinyl("tealvinyl", (0.010, 0.30, 0.31)),
        "whitevinyl": vinyl("whitevinyl", (0.78, 0.75, 0.70)),
        "laminate": material("dinerlaminate", image="dinerlaminate", tile=1.1, rough=0.16, coat=0.6),
        "memphis": material("memphiscloth", image="memphis", tile=1.15, rough=0.85),
        "sheet": material("dinersheet", (0.76, 0.75, 0.73), 0.85),
        "case": [material(f"dinercase{k}", colour, 0.8) for k, colour in enumerate(((0.74, 0.08, 0.27), (0.02, 0.36, 0.37), (0.82, 0.62, 0.12)))],
        "pane": material("glass_diner", (0.86, 0.92, 0.94), 0.02, alpha=0.05),
        "clear": material("glass_dinerware", (0.95, 0.97, 0.97), 0.03, alpha=0.13),
        "block": material("dinerblock", (0.20, 0.42, 0.44), 0.06, coat=1.0),
        "plate": material("dinerplateware", (0.82, 0.80, 0.76), 0.14, coat=0.7),
        "jade": material("jadeware", (0.24, 0.52, 0.38), 0.22, coat=0.6),
        "coffee": material("dinercoffee", (0.022, 0.008, 0.004), 0.06, coat=1.0),
        "bulb": material("dinerbulb", (1.0, 0.80, 0.56), 0.4, glow=(1.0, 0.70, 0.42), power=7),
        "tubelight": material("kitchentube", (0.95, 1.0, 0.96), 0.4, glow=(0.86, 1.0, 0.92), power=9),
        "hot": material("heatlamp", (1.0, 0.35, 0.10), 0.4, glow=(1.0, 0.22, 0.05), power=10),
        "menu": lit("dinermenu", "dinermenu", 1.15),
        "pink": coded("neonrose", PINK, 0, 15), "teal": coded("neonteal", TEAL, 1, 15), "amber": coded("neonamber", GLOW, 2, 9),
        "off": material("neonfitting", (0.05, 0.05, 0.055), 0.4),
        "concrete": material("dinerwalk", scan="concrete_floor_worn_001", tile=2.2, mapping="world"),
        "brick": material("dinerpaint", (0.70, 0.67, 0.61), 0.55),
        "red": material("dinerred", (0.60, 0.022, 0.035), 0.24, coat=0.6),
        "yellow": material("dineryellow", (0.80, 0.50, 0.04), 0.30, coat=0.4),
        "paper": material("dinerpaper", (0.80, 0.79, 0.75), 0.9),
        "tinfoil": material("pietin", (0.70, 0.70, 0.71), 0.35, 1.0),
        "wood": material("dinerwood", scan="american_walnut_veneer", tile=0.9, mapping="grain", tint=(0.8, 0.6, 0.45)),
        "slip": material("dinerslip", image="dinerslip", rough=0.9),
        "card": material("dinercard", image="dinercard", rough=0.25, coat=0.5),
    }


def slab(outline, low, high, mat, name, holes=(), bevel=0):
    return plate(outline, high - low, Matrix.Translation((0, 0, (low + high) / 2)), mat, holes=holes, bevel=bevel, name=name)


def oblong(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def script(key, origin, way, tall, mat, radius=0.0075, off=None, backing=None, up=(0, 0, 1)):
    """A word in glass tube. `way` is the reader's right, `off` how far it stands out, by a vector."""
    sign, way, up = SIGNS[key], Vector(way), Vector(up)
    spot = lambda x, y: Vector(origin) + way * (x * tall) + up * (y * tall)
    for line in sign["lines"]:
        tube([spot(*p) for p in line], radius, mat, resolution=3, step=4, smooth_path=key in ("comet", "pie"))
        if off:
            for p in (line[0], line[-1]):
                tube([spot(*p), spot(*p) - Vector(off)], radius * 0.9, backing, smooth_path=False, resolution=2)
    return sign["wide"] * tall


def bounds():
    """What nobody walks through."""
    collider(BACK - 0.3, RIGHT, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, LEFT)
    collider(BACK, RIGHT - 0.3, FRONT + SKIN, RIGHT), collider(BACK, LEFT, FRONT + SKIN, LEFT + 0.3)
    collider(FRONT, RIGHT, FRONT + SKIN, -DOOR), collider(FRONT, DOOR, FRONT + SKIN, LEFT)


def ground(c):
    span(-0.02, -0.462, -0.045, BACK + 0.01, 0.462, 0.0, c["chrome"], bevel=0.003)
    slab(oblong(BACK, RIGHT, FRONT + 0.02, LEFT), -0.10, 0, c["floor"], "dinerfloor")
    for v in (RIGHT, LEFT):
        s = 1 if v == RIGHT else -1
        span(BACK, min(v, v + s * 0.015), 0, FRONT, max(v, v + s * 0.015), 0.10, c["black"], bevel=0.002)
    for v0, v1 in ((RIGHT, -0.54), (0.54, LEFT)):
        span(BACK, v0, 0, BACK + 0.015, v1, 0.10, c["black"], bevel=0.002)
        span(FRONT - 0.015, v0, 0, FRONT, v1, 0.10, c["black"], bevel=0.002)
    span(FRONT - 0.30, -0.72, 0, FRONT - 0.02, 0.72, 0.012, c["rubber"], bevel=0.003)


def ceiling(c):
    """A soffit round the walls, and a higher middle whose edge hides two tubes."""
    a, b, l, r, w = BACK, FRONT, LEFT, RIGHT, LEDGE
    slab(oblong(a - 0.1, r - 0.1, b + SKIN, l + 0.1), HIGH, HIGH + 0.10, c["ceiling"], "dinerlid")
    slab(oblong(a, r, b, l), SOFFIT, SOFFIT + 0.06, c["ceiling"], "soffit", holes=(rounded(b - a - 2 * w, l - r - 2 * w, 0.55, segments=16, centre=((a + b) / 2, (l + r) / 2)),))
    ring = lambda grow, z: [(x, y, z) for x, y in rounded(b - a - 2 * w + 2 * grow, l - r - 2 * w + 2 * grow, 0.55 + grow, segments=16, centre=((a + b) / 2, (l + r) / 2))]
    for grow, z, thick, mat in ((0.004, SOFFIT + 0.030, 0.034, c["chrome"]), (0.09, SOFFIT + 0.105, 0.011, c["pink"]), (0.09, SOFFIT + 0.175, 0.011, c["teal"])):
        tube(ring(grow, z), thick, mat, closed=True, smooth_path=False, resolution=3)
    for u, v in ((0.50, -0.55), (0.50, 0.75), (0.50, 4.6), (3.1, 4.95), (5.9, -0.55), (5.9, 0.55), (3.4, -5.5), (4.6, -5.5)):
        lathe([(0.060, 0), (0.078, 0), (0.078, 0.004), (0.060, 0.012)], (u, v, SOFFIT - 0.005), c["chrome"], segments=32)
        lathe([(0, 0.006), (0.060, 0.006)][::-1], (u, v, SOFFIT - 0.005), c["bulb"], segments=24)
        light("SPOT", (u, v, SOFFIT - 0.03), 95, (1.0, 0.80, 0.60), size=0.05, spot=105, blend=0.9)


def sheet(across, up, out, holes, lay, mat, name):
    """One face of wall with openings left in it, whole, so that the light on it has no seams."""
    places = [lay @ Vector((x, out, z)) for z in up for x in across]
    wide, faces = len(across), []
    for j in range(len(up) - 1):
        for i in range(wide - 1):
            x, z = (across[i] + across[i + 1]) / 2, (up[j] + up[j + 1]) / 2
            if not any(h[0] < x < h[1] and h[2] < z < h[3] for h in holes):
                k = j * wide + i
                faces.append((k + 1, k, k + wide, k + wide + 1))
    mesh_object(name, places, faces, [(x, z) for z in up for x in across], mat, smooth=None)


def banded(c, spot, turn, long, openings=()):
    """A wall seen from inside, out from `spot` along `turn`: teal below, enamel above, three stripes and steel lines between."""
    lay = Matrix.Translation((*spot, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    across = sorted({0.0, long, *(x for o in openings for x in o[:2])})
    for low, high, mat, out in ((0, 0.90, c["deep"], 0), (0.90, 0.957, c["stripes"][0], 0.003), (0.963, 1.022, c["stripes"][1], 0.003), (1.028, 1.087, c["stripes"][2], 0.003), (1.095, SOFFIT + 0.02, c["enamel"], 0)):
        up = sorted({low, high, *(z for o in openings for z in o[2:] if low < z < high)})
        sheet(across, up, out, openings, lay, mat, "banded")
    for low, high in ((0.955, 0.965), (1.02, 1.03), (1.085, 1.10)):
        for x0, x1 in zip(across, across[1:]):
            if not any(o[0] < (x0 + x1) / 2 < o[1] and o[2] < high for o in openings):
                piece = span(x0, -0.01, low, x1, 0.007, high, c["chrome"], bevel=0)
                piece.matrix_world = lay @ piece.matrix_world
    for k in range(1, round(long / 1.13)):
        x = long * k / round(long / 1.13)
        piece = span(x - 0.006, 0, 0.10, x + 0.006, 0.004, 0.90, c["chrome"], bevel=0.001)
        piece.matrix_world = lay @ piece.matrix_world


def walls(c):
    banded(c, (BACK, -0.50), -90, -0.50 - RIGHT)
    banded(c, (BACK, LEFT), -90, LEFT - 0.50)
    span(BACK - 0.10, -0.50, 2.12, BACK, 0.50, SOFFIT + 0.02, c["enamel"], bevel=0)
    for a, b, z0, z1 in ((-0.52, -0.462, 0, 2.15), (0.462, 0.52, 0, 2.15), (-0.52, 0.52, 2.102, 2.15)):
        span(-0.02, a, z0, BACK + 0.012, b, z1, c["chrome"], bevel=0.002)
    banded(c, (BACK, RIGHT), 0, FRONT - BACK, [(HATCH["u"][0] - BACK, HATCH["u"][1] - BACK, *HATCH["z"])])
    banded(c, (FRONT, LEFT), 180, FRONT - BACK)


def front(c):
    """The long windows, and the way out between two columns of glass blocks."""
    f, g = FRONT, FRONT + SKIN
    for v0, v1 in ((RIGHT - 0.1, -DOOR - 0.40), (DOOR + 0.40, LEFT + 0.1)):
        span(f, v0, 0, f + 0.05, v1, SILL, c["deep"], bevel=0)
        span(f, v0, HEAD, f + 0.05, v1, SOFFIT + 0.02, c["enamel"], bevel=0)
        span(f - 0.05, v0, SILL - 0.02, g + 0.03, v1, SILL + 0.015, c["chrome"], bevel=0.005)
        span(f - 0.008, v0, HEAD - 0.015, g + 0.02, v1, HEAD + 0.015, c["chrome"], bevel=0.004)
    for v0, v1 in PANES:
        count = 4
        for k in range(count + 1):
            v = v0 + (v1 - v0) * k / count
            span(f - 0.006, v - 0.024, SILL, g, v + 0.024, HEAD, c["chrome"], bevel=0.006)
        quad([(f + 0.07, v0, SILL), (f + 0.07, v0, HEAD), (f + 0.07, v1, HEAD), (f + 0.07, v1, SILL)][::-1], c["pane"], "dinerpane")
    for a, b in ((RIGHT - 0.1, PANES[0][0]), (PANES[1][1], LEFT + 0.1)):
        span(f, a, SILL, g, b, HEAD, c["enamel"], bevel=0)
    for s in (-1, 1):
        for i in range(2):
            for j in range(12):
                v, z = s * (DOOR + 0.10 + 0.19 * i), 0.10 + 0.19 * j
                box((0.100, 0.188, 0.188), (f + 0.07, v, z), c["plate"], bevel=0.002, name="mortar")
                box((0.116, 0.172, 0.172), (f + 0.07, v, z), c["block"], bevel=0.016, name="glassblock")
                for k in range(5):
                    box((0.124, 0.014, 0.132), (f + 0.07, v - 0.056 + 0.028 * k, z), c["block"], bevel=0.005, name="glassblock")
        for v in (s * DOOR - s * 0.004, s * (DOOR + 0.39)):
            span(f - 0.01, v - 0.012, 0, g + 0.01, v + 0.012, HEAD, c["chrome"], bevel=0.004)
    span(f, -DOOR - 0.40, HEAD, f + 0.05, DOOR + 0.40, SOFFIT + 0.02, c["enamel"], bevel=0)
    span(f - 0.01, -DOOR, DOOR_HIGH, g + 0.01, DOOR, HEAD, c["chrome"], bevel=0.005)
    span(f - 0.01, -DOOR, -0.03, g + 0.03, DOOR, 0.008, c["steel"], bevel=0.003)


def entrance(c):
    """The glass door to the car park, hung on its left side."""
    u, w = FRONT + 0.07, DOOR - 0.022
    parts = []
    for v0, v1, z0, z1 in ((-w, -w + 0.075, 0.012, DOOR_HIGH - 0.006), (w - 0.075, w, 0.012, DOOR_HIGH - 0.006), (-w, w, 0.012, 0.22), (-w, w, DOOR_HIGH - 0.10, DOOR_HIGH - 0.006)):
        parts.append(span(u - 0.022, v0, z0, u + 0.022, v1, z1, c["steel"], bevel=0.004))
    for s in (-1, 1):
        parts.append(tube([(u + s * 0.024, -w + 0.05, 0.98), (u + s * 0.075, -w + 0.05, 0.98), (u + s * 0.075, w - 0.05, 1.10), (u + s * 0.024, w - 0.05, 1.10)], 0.012, c["chrome"], smooth_path=False, resolution=4))
    parts.append(quad([(u, -w + 0.07, 0.21), (u, w - 0.07, 0.21), (u, w - 0.07, DOOR_HIGH - 0.09), (u, -w + 0.07, DOOR_HIGH - 0.09)], c["pane"], "frontdoorpane"))
    return join_leaf(parts, "frontdoor", (u, w, 0))


def inner_leaf(c):
    """The diner's side of the hotel's door: padded vinyl with a porthole's worth of steel."""
    parts = [span(-0.041, -0.455, 0.004, -0.006, 0.455, 2.095, c["pinkvinyl"], bevel=0.004)]
    for z0, z1 in ((0.012, 0.36), (2.06, 2.090)):
        parts.append(span(-0.006, -0.445, z0, 0.003, 0.445, z1, c["steel"], bevel=0.002))
    parts += [studs([(-0.004, -0.42 + 0.84 * k / 18, z) for k in range(19) for z in (0.42, 2.02)] + [(-0.004, s * 0.42, 0.42 + 1.6 * k / 32) for k in range(33) for s in (-1, 1)], (1, 0, 0), 0.008, c["chrome"])]
    parts.append(span(-0.004, 0.375, 0.92, 0.012, 0.435, 1.16, c["chrome"], bevel=0.003))
    parts.append(tube([(0.010, 0.405, 1.06), (0.062, 0.405, 1.06), (0.068, 0.29, 1.055)], 0.0095, c["chrome"], resolution=4))
    return join_leaf(parts, "door_110_inner", (0, -0.455, 0))


def kitchen(c):
    """What can be seen through the hatch."""
    (u0, u1), (v0, v1), high = KITCHEN["u"], KITCHEN["v"], KITCHEN["z"]
    (h0, h1), (z0, z1) = HATCH["u"], HATCH["z"]
    span(u0, v0, -0.1, u1, v1, 0, c["red"], bevel=0), span(u0, v0, high, u1, v1, high + 0.1, c["ceiling"], bevel=0)
    for box_ in ((u0 - 0.1, v0, 0, u0, v1, high), (u1, v0, 0, u1 + 0.1, v1, high), (u0, v0 - 0.1, 0, u1, v0, high)):
        span(*box_, c["tile"], bevel=0)
    for k in range(1, 17):
        span(u0, v0, k * 0.155, u1, v0 + 0.0015, k * 0.155 + 0.004, c["steel"], bevel=0)
    for k in range(1, 20):
        span(u0 + k * 0.16, v0, 0, u0 + k * 0.16 + 0.004, v0 + 0.0015, high, c["steel"], bevel=0)
    for a, b, low, top in ((h0 - 0.05, h1 + 0.05, z0 - 0.05, z0), (h0 - 0.05, h1 + 0.05, z1, z1 + 0.05), (h0 - 0.05, h0, z0, z1), (h1, h1 + 0.05, z0, z1)):
        span(a, v1 - 0.10, low, b, RIGHT + 0.03, top, c["steel"], bevel=0.004)
    span(h0 - 0.05, v1 - 0.28, z0 - 0.045, h1 + 0.05, RIGHT + 0.26, z0 - 0.008, c["steel"], bevel=0.006)
    for u in (h0 + 0.35, h1 - 0.35):
        lathe([(0.02, 0.10), (0.03, 0.09), (0.095, 0), (0.090, 0), (0.024, 0.085)], (u, RIGHT + 0.02, z1 - 0.13), c["chrome"], segments=32)
        lathe([(0, 0), (0.05, 0)][::-1], (u, RIGHT + 0.02, z1 - 0.10), c["hot"], segments=24)
        light("SPOT", (u, RIGHT + 0.02, z1 - 0.13), 22, (1.0, 0.36, 0.12), size=0.05, spot=80)
    span(0.5, v0, 0, 2.9, v0 + 0.75, 0.90, c["steel"], bevel=0.008)
    span(0.55, v0 + 0.08, 0.90, 1.75, v0 + 0.72, 0.925, c["black"], bevel=0.004)
    for k in range(3):
        cylinder(0.065, 0.02, (0.8 + 0.27 * k, v0 + 0.42, 0.935), material("patty", (0.10, 0.035, 0.018), 0.7), segments=24, bevel=0.006)
    for k in range(5):
        lathe([(0, 0), (0.022, 0), (0.026, 0.02), (0.024, 0.035), (0, 0.035)], (0.65 + 0.26 * k, v0 + 0.755, 0.80), c["black"], rot=(-90, 0, 0), segments=20)
    hood = [[(0.4 + 0.25 * t, v0 + 0.02, 1.75 + 0.55 * t), (3.0 - 0.25 * t, v0 + 0.02, 1.75 + 0.55 * t)] for t in (0, 1)]
    surface("hood", [[(0.4, v0 + 0.95, 1.72), (3.0, v0 + 0.95, 1.72)], [(0.4, v0 + 0.95, 1.86), (3.0, v0 + 0.95, 1.86)], [(0.75, v0 + 0.35, 2.40), (2.65, v0 + 0.35, 2.40)], [(0.75, v0 + 0.35, high), (2.65, v0 + 0.35, high)]], c["steel"], smooth=None)
    for u, s in ((0.4, 1), (3.0, -1)):
        surface("hoodside", [[(u, v0, 1.72), (u, v0 + 0.95, 1.72)], [(u, v0, 1.86), (u, v0 + 0.95, 1.86)], [(u + s * 0.35, v0, 2.40), (u + s * 0.35, v0 + 0.35, 2.40)]], c["steel"], smooth=None)
    span(0.5, v0 + 0.1, 1.74, 2.9, v0 + 0.85, 1.76, c["black"], bevel=0)
    span(u0, v1 - 0.55, 0.0, u1, v1 - 0.12, 0.88, c["steel"], bevel=0.006)
    for k in range(7):
        ladle = 0.85 + 0.27 * k
        tube([(ladle, v0 + 0.03, 1.62), (ladle, v0 + 0.05, 1.28)], 0.006, c["chrome"], smooth_path=False, resolution=3)
        lathe([(0, 0), (0.035, 0.012), (0.045, 0.04)], (ladle, v0 + 0.07, 1.22), c["chrome"], segments=20)
    tube([(0.7, v0 + 0.03, 1.62), (2.65, v0 + 0.03, 1.62)], 0.008, c["chrome"], smooth_path=False, resolution=3)
    for k in (0, 1):
        span(0.8 + k * 1.1, -7.0, high - 0.05, 1.7 + k * 1.1, -6.86, high - 0.02, c["tubelight"], bevel=0.004)
    light("AREA", (1.7, -6.95, high - 0.06), 120, (0.90, 1.0, 0.94), size=2.0, size_y=0.3)


def shell(c):
    bounds()
    ground(c), ceiling(c), walls(c), front(c), kitchen(c)
