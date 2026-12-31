"""The filling station across the road from the diner. Nobody gets nearer to it than the far side of the car park, but it is lit up all night.

Coordinates are out from the road, along it and up, from the middle of the pumps' island.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import disco_things
import numpy as np
from bake import finish
from diner_plan import LOT, PLACE
from diner_things import extent, prop
from kit import *
from kit import _link

disco_things.DISCO = ROOT / "assets" / "filling"
SPOT = (44.0, 15.0)
GROUND = (-20.0, 16.0, -18.0, 18.0)
DECK = {"x": (-3.9, 3.9), "y": (-6.8, 6.8), "z": (4.55, 5.45)}
SHOP = {"x": (6.0, 13.0), "y": (-7.5, 2.6), "z": 3.05}
BAY = {"y": (2.6, 8.6)}
ROOF, GLASS = 3.95, {"sill": 0.42, "head": 2.62, "front": (-7.2, 0.9), "side": (6.3, 9.7), "door": (-2.0, -0.9)}
PUMPS = (-2.7, 0.0, 2.7)
SIGN = (-8.6, -11.6)


def stuff():
    shown = lambda name, power, rough=0.35: material(name, image=name, rough=rough, glow=(1, 1, 1), power=power)
    return {
        "white": material("fillwhite", (0.74, 0.72, 0.67), 0.30),
        "red": material("fillred", (0.56, 0.018, 0.026), 0.28),
        "glowred": material("fillglowred", (0.60, 0.02, 0.03), 0.3, glow=(1.0, 0.035, 0.045), power=1.1),
        "gloworange": material("fillgloworange", (0.80, 0.20, 0.02), 0.3, glow=(1.0, 0.22, 0.02), power=1.1),
        "glowamber": material("fillglowamber", (0.85, 0.48, 0.05), 0.3, glow=(1.0, 0.50, 0.06), power=1.1),
        "steel": material("fillsteel", (0.52, 0.53, 0.54), 0.34, 1.0),
        "dark": material("filldark", (0.030, 0.030, 0.034), 0.5),
        "rubber": material("fillrubber", (0.014, 0.014, 0.015), 0.6),
        "concrete": material("fillkerb", scan="concrete_floor_worn_001", tile=2.4, mapping="world"),
        "brick": material("fillbrick", scan="brown_brick_02", tile=1.6, mapping="world"),
        "yellow": material("fillyellow", (0.80, 0.48, 0.03), 0.4),
        "blue": material("fillblue", (0.02, 0.06, 0.24), 0.3),
        "tile": material("filltile", (0.62, 0.60, 0.55), 0.3),
        "roof": material("fillroof", (0.10, 0.095, 0.09), 0.9),
        "lamp": material("filllamp", (1, 1, 1), 0.4, glow=(0.86, 1.0, 0.93), power=11),
        "tube": material("filltube", (1, 1, 1), 0.4, glow=(1.0, 0.95, 0.82), power=6),
        "warm": material("fillwarm", (1, 0.8, 0.5), 0.4, glow=(1.0, 0.66, 0.34), power=9),
        "pane": material("glass_filling", (0.6, 0.7, 0.75), 0.03, alpha=0.12),
        "brand": shown("fillbrand", 1.5), "price": shown("fillprice", 1.4), "name": shown("fillname", 1.3), "mart": shown("fillmart", 1.6), "bay": shown("fillbay", 1.0),
        "pump": shown("fillpump", 0.5), "topper": shown("filltopper", 1.3), "cooler": shown("fillcooler", 1.1), "rest": shown("fillrest", 0.0), "air": shown("fillair", 0.6),
        "bills": [material(f"fillbill{k}", image=f"fillbill{k}", rough=0.6) for k in range(4)],
    }


def canopy(c):
    (x0, x1), (y0, y1), (z0, z1) = DECK["x"], DECK["y"], DECK["z"]
    span(x0 + 0.10, y0 + 0.10, z0 + 0.10, x1 - 0.10, y1 - 0.10, z1 - 0.12, c["roof"], bevel=0)
    for k in range(26):
        y = y0 + 0.12 + (y1 - y0 - 0.24) * k / 26
        span(x0 + 0.08, y + 0.006, z0 + 0.075, x1 - 0.08, y + (y1 - y0 - 0.24) / 26 - 0.006, z0 + 0.115, c["white"], bevel=0.004)
    layers = ((0.00, 0.045, "steel", 0.02), (0.045, 0.125, "glowamber", 0), (0.135, 0.225, "gloworange", 0), (0.235, 0.345, "glowred", 0), (0.36, 0.86, "white", 0), (0.86, 0.90, "steel", 0.02))
    for low, high, key, out in layers:
        for a, b, axis in ((y0, y1, 1), (x0, x1, 0)):
            joints = np.linspace(a, b, 2 + round((b - a) / 1.7)) if key == "white" else (a, b)
            for p, q in zip(joints, joints[1:]):
                p, q = p + (0.006 if key == "white" and p != a else 0), q - (0.006 if key == "white" and q != b else 0)
                for s in (-1, 1):
                    if axis == 1:
                        edge = x0 if s < 0 else x1
                        span(min(edge, edge - s * 0.09) - (out if s < 0 else 0), p - out, z0 + low, max(edge, edge - s * 0.09) + (out if s > 0 else 0), q + out, z0 + high, c[key], bevel=0.012)
                    else:
                        edge = y0 if s < 0 else y1
                        span(p, min(edge, edge - s * 0.09) - (out if s < 0 else 0), z0 + low, q, max(edge, edge - s * 0.09) + (out if s > 0 else 0), z0 + high, c[key], bevel=0.012)
    for way, at in (((-1, 0, 0), (x0 - 0.012, -4.4, z0 + 0.61)), ((-1, 0, 0), (x0 - 0.012, 4.4, z0 + 0.61)), ((0, -1, 0), (0, y0 - 0.012, z0 + 0.61)), ((0, 1, 0), (0, y1 + 0.012, z0 + 0.61))):
        picture(at, 2.76, 0.46, way, c["name"], name="canopyname")
    for x in (-2.0, 2.0):
        for y in np.linspace(-5.2, 5.2, 5):
            w = 0.34
            for a, b, d, e in ((-w, -w, w, -w + 0.05), (-w, w - 0.05, w, w), (-w, -w, -w + 0.05, w), (w - 0.05, -w, w, w)):
                span(x + a, y + b, z0 + 0.035, x + d, y + e, z0 + 0.085, c["steel"], bevel=0.004)
            span(x - w + 0.04, y - w + 0.04, z0 + 0.055, x + w - 0.04, y + w - 0.04, z0 + 0.075, c["lamp"], bevel=0)
            light("AREA", (x, y, z0 + 0.03), 95, (0.86, 1.0, 0.93), size=0.55)
    for y in (-4.75, 4.75):
        span(-0.17, y - 0.17, 0.15, 0.17, y + 0.17, z0 + 0.10, c["white"], bevel=0.02)
        span(-0.20, y - 0.20, 0.15, 0.20, y + 0.20, 0.42, c["steel"], bevel=0.012), span(-0.25, y - 0.25, z0 - 0.06, 0.25, y + 0.25, z0 + 0.09, c["steel"], bevel=0.012)
        span(-0.175, y - 0.175, 2.10, 0.175, y + 0.175, 2.22, c["red"], bevel=0.004), span(-0.175, y - 0.175, 2.24, 0.175, y + 0.175, 2.32, c["gloworange"], bevel=0.004)
        tube([(0.20, y + 0.10, 0.16), (0.20, y + 0.10, z0)], 0.035, c["steel"], smooth_path=False, resolution=3)


def pump(c, y):
    """A pump of the kind with rolling figures: a face to either side, a hose at either end."""
    span(-0.34, y - 0.50, 0.15, 0.34, y + 0.50, 0.21, c["dark"], bevel=0.01)
    span(-0.27, y - 0.42, 0.21, 0.27, y + 0.42, 0.98, c["steel"], bevel=0.018)
    span(-0.25, y - 0.40, 0.98, 0.25, y + 0.40, 1.06, c["dark"], bevel=0.005)
    span(-0.29, y - 0.44, 1.06, 0.29, y + 0.44, 1.88, c["white"], bevel=0.03)
    span(-0.17, y - 0.40, 1.88, 0.17, y + 0.40, 1.95, c["steel"], bevel=0.006)
    span(-0.13, y - 0.42, 1.95, 0.13, y + 0.42, 2.21, c["red"], bevel=0.025)
    for s in (-1, 1):
        picture((s * 0.2925, y, 1.47), 0.62, 0.74, (s, 0, 0), c["pump"], name="pumpface")
        for a, b, d, e in ((-0.33, 1.08, 0.33, 1.10), (-0.33, 1.845, 0.33, 1.865), (-0.335, 1.08, -0.315, 1.865), (0.315, 1.08, 0.335, 1.865)):
            span(min(s * 0.285, s * 0.303), y + a, b, max(s * 0.285, s * 0.303), y + d, e, c["steel"], bevel=0.003)
        picture((s * 0.1325, y, 2.08), 0.72, 0.21, (s, 0, 0), c["topper"], name="topper")
        span(min(s * 0.268, s * 0.276), y - 0.34, 0.30, max(s * 0.268, s * 0.276), y + 0.34, 0.90, c["red"], bevel=0.003)
        for k in range(5):
            span(min(s * 0.274, s * 0.282), y - 0.20, 0.36 + 0.035 * k, max(s * 0.274, s * 0.282), y + 0.20, 0.375 + 0.035 * k, c["dark"], bevel=0)
        end = y + s * 0.44
        span(-0.10, min(end, end + s * 0.09), 1.12, 0.10, max(end, end + s * 0.09), 1.50, c["dark"], bevel=0.01)
        tube([(0.03, end + s * 0.12, 1.52), (0.02, end + s * 0.13, 1.38), (0.00, end + s * 0.12, 1.24), (-0.04, end + s * 0.10, 1.14)], 0.020, c["steel"], resolution=4)
        span(-0.022, end + s * 0.13 - 0.022, 1.26, 0.022, end + s * 0.13 + 0.022, 1.46, c["rubber"], bevel=0.01)
        tube([(0.0, end - s * 0.05, 2.02), (0.0, end + s * 0.10, 2.10), (0.02, end + s * 0.30, 1.90), (0.05, end + s * 0.38, 1.20), (0.05, end + s * 0.33, 0.56), (0.03, end + s * 0.20, 0.48), (0.02, end + s * 0.11, 0.80), (0.01, end + s * 0.13, 1.28)], 0.017, c["rubber"], resolution=4)


def island(c):
    outline = [(0.62 * math.cos(a), 5.55 + 0.62 * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(0.62 * math.cos(a), -5.55 + 0.62 * math.sin(a)) for a in np.linspace(math.pi, math.tau, 17)]
    plate(outline, 0.17, Matrix.Translation((0, 0, 0.0)), c["concrete"], bevel=0.02, name="island")
    band = [(x * 1.004, y * 1.0008) for x, y in outline]
    mesh_object("kerbpaint", [(x, y, z) for z in (0.02, 0.12) for x, y in band], [(k, (k + 1) % 34, 34 + (k + 1) % 34, 34 + k) for k in range(34)], [(0, 0)] * 68, c["yellow"])
    for y in PUMPS:
        pump(c, y)
    for y in (-5.75, 5.75):
        for x in (-0.26, 0.26):
            cylinder(0.065, 0.98, (x, y, 0.66), c["yellow"], segments=24, bevel=0.03), cylinder(0.067, 0.10, (x, y, 0.92), c["dark"], segments=24, bevel=0)
    for y in (-1.35, 1.35):
        prop("bin", (0, y, 0.17), tall=0.86)
    for y, s in ((-4.75, 1), (4.75, -1)):
        spot = y + s * 0.42
        span(-0.13, spot - 0.13, 0.17, 0.13, spot + 0.13, 0.80, c["blue"], bevel=0.02), span(-0.15, spot - 0.10, 1.05, 0.15, spot + 0.10, 1.32, c["blue"], bevel=0.015), span(-0.02, spot - 0.02, 0.80, 0.02, spot + 0.02, 1.05, c["steel"], bevel=0)
        tube([(0.06, spot, 0.70), (0.12, spot + s * 0.05, 1.02)], 0.010, c["steel"], smooth_path=False), span(0.04, spot - 0.02, 1.00, 0.20, spot + 0.08, 1.04, c["rubber"], bevel=0.005)


def walls(c):
    """Brick to the sill and painted panels over it, round a shop that is mostly window and a bay with a rolling door."""
    (x0, x1), (y0, y1) = SHOP["x"], SHOP["y"]
    end, sill, head = BAY["y"][1], GLASS["sill"], GLASS["head"]
    (gy0, gy1), (gx0, gx1), (d0, d1) = GLASS["front"], GLASS["side"], GLASS["door"]
    t = 0.20
    def front(a, b, low, high, mat="white"):
        span(x0, a, low, x0 + t, b, high, c[mat], bevel=0)
    def flank(a, b, low, high, mat="white"):
        span(a, y0, low, b, y0 + t, high, c[mat], bevel=0)
    for a, b in ((y0, d0), (d1, gy1)):
        front(a, b, 0, sill, "brick")
    front(y0, gy0, sill, head), front(gy1, 3.35, 0, 0.95, "brick"), front(gy1, 3.35, 0.95, ROOF), front(y0, gy1, head, ROOF), front(7.85, end, 0, 0.95, "brick"), front(7.85, end, 0.95, ROOF), front(3.35, 7.85, 2.90, ROOF)
    flank(x0 + t, x1, 0, sill, "brick"), flank(x0 + t, gx0, sill, head), flank(x0 + t, x1, head, ROOF), flank(gx1, x1, sill, 0.95, "brick"), flank(gx1, x1, 0.95, head)
    span(x0, end - t, 0, x1, end, ROOF, c["white"], bevel=0), span(x1 - t, y0, 0, x1, end, ROOF, c["white"], bevel=0), span(x0 + t, y1 - 0.1, 0, x1 - t, y1 + 0.1, 3.4, c["white"], bevel=0)
    span(x0 + t, y0 + t, 3.32, x1 - t, end - t, 3.46, c["roof"], bevel=0)
    span(x0 + t, y0 + t, 0.0, x1 - t, end - t, 0.02, c["tile"], bevel=0)
    for a, b in ((y0 - 0.02, d0 - 0.06), (d1 + 0.06, 3.33), (7.87, end + 0.02)):
        span(x0 - 0.04, a, (0.95 if a > d1 + 1 else sill) - 0.03, x0 + 0.02, b if b != 3.33 else gy1, (0.95 if a > d1 + 1 else sill) + 0.03, c["concrete"], bevel=0.008)
    span(x0 - 0.04, y0 - 0.04, sill - 0.03, gx1, y0 + 0.02, sill + 0.03, c["concrete"], bevel=0.008), span(gx1, y0 - 0.04, 0.92, x1, y0 + 0.02, 0.98, c["concrete"], bevel=0.008), span(x0 - 0.04, gy1, 0.92, x0 + 0.02, 3.33, 0.98, c["concrete"], bevel=0.008)
    for low, high, key in ((3.02, 3.10, "glowamber"), (3.11, 3.20, "gloworange"), (3.21, 3.32, "glowred")):
        span(x0 - 0.05, y0 - 0.05, low, x0 + 0.02, end + 0.05, high, c[key], bevel=0.008), span(x0 + 0.02, y0 - 0.05, low, x1 + 0.05, y0 + 0.02, high, c[key], bevel=0.008)
    for a, b, d, e in ((x0 - 0.09, y0 - 0.09, x0 + 0.22, end + 0.09), (x0, y0 - 0.09, x1 + 0.09, y0 + 0.22), (x0, end - 0.22, x1 + 0.09, end + 0.09), (x1 - 0.22, y0, x1 + 0.09, end)):
        span(a, b, ROOF, d, e, ROOF + 0.07, c["steel"], bevel=0.012)
    for x in np.arange(x0 + 1.2, x1, 1.2):
        span(x - 0.007, y0 - 0.006, 0.98 if x > gx1 else head, x + 0.007, y0, 3.02, c["dark"], bevel=0)
    picture((x0 - 0.02, -3.2, 3.63), 3.6, 0.52, (-1, 0, 0), c["mart"], name="foodmart"), picture((x0 - 0.02, 5.6, 3.63), 2.56, 0.50, (-1, 0, 0), c["bay"], name="servicebay"), picture((8.6, y0 - 0.02, 3.63), 3.1, 0.52, (0, -1, 0), c["name"], name="sidename")


def glazing(c):
    (x0, x1), (y0, _) = SHOP["x"], SHOP["y"]
    sill, head = GLASS["sill"], GLASS["head"]
    (gy0, gy1), (gx0, gx1), (d0, d1) = GLASS["front"], GLASS["side"], GLASS["door"]
    bar = 0.032
    stops = [gy0, -5.9, -4.6, -3.3, d0, d1, gy1]
    for y in stops:
        span(x0 + 0.05, y - bar, 0.02 if y in (d0, d1) else sill, x0 + 0.13, y + bar, head, c["steel"], bevel=0.005)
    for a, b in zip(stops, stops[1:]):
        low = 0.04 if a == d0 else sill
        for z in (low + bar, head - bar, 2.12):
            span(x0 + 0.055, a, z - bar, x0 + 0.125, b, z + bar, c["steel"], bevel=0.004)
        quad([(x0 + 0.09, b, low), (x0 + 0.09, a, low), (x0 + 0.09, a, head), (x0 + 0.09, b, head)], c["pane"], "pane")
    span(x0 + 0.02, d1 - 0.16, 0.95, x0 + 0.05, d1 - 0.13, 1.35, c["steel"], bevel=0.006), span(x0 + 0.02, d0 + 0.05, 1.04, x0 + 0.05, d1 - 0.05, 1.08, c["steel"], bevel=0.006)
    stops = [gx0, 7.43, 8.56, gx1]
    for x in stops:
        span(x - bar, y0 + 0.05, sill, x + bar, y0 + 0.13, head, c["steel"], bevel=0.005)
    for a, b in zip(stops, stops[1:]):
        for z in (sill + bar, head - bar, 2.12):
            span(a, y0 + 0.055, z - bar, b, y0 + 0.125, z + bar, c["steel"], bevel=0.004)
        quad([(a, y0 + 0.09, sill), (b, y0 + 0.09, sill), (b, y0 + 0.09, head), (a, y0 + 0.09, head)], c["pane"], "pane")
    for k, (y, z) in enumerate(((-6.55, 1.62), (-5.25, 1.62), (0.45, 1.58), (-3.95, 1.62))):
        picture((x0 + 0.075, y, z - 0.2), 0.50, 0.71, (-1, 0, 0), c["bills"][k], name="bill")
    for k, x in enumerate((6.86, 9.1)):
        picture((x, y0 + 0.075, 1.42), 0.50, 0.71, (0, -1, 0), c["bills"][(k + 1) % 4], name="bill")


def shop(c):
    """What can be seen in there from across a road: cold drinks, dry goods, somebody's till."""
    (x0, x1), (y0, y1) = SHOP["x"], SHOP["y"]
    for x in (7.6, 9.6, 11.4):
        for y in (-6.0, -3.2, -0.4):
            span(x - 0.16, y - 0.62, 3.27, x + 0.16, y + 0.62, 3.32, c["tube"], bevel=0)
            light("AREA", (x, y, 3.24), 60, (1.0, 0.95, 0.82), size=0.3, size_y=1.2)
    span(x0 + 0.2, y0 + 0.2, 3.30, x1 - 0.2, y1 - 0.1, 3.33, c["white"], bevel=0)
    back = x1 - 0.85
    for k in range(9):
        y = y0 + 0.45 + 0.80 * k
        picture((back - 0.012, y + 0.40, 1.22), 0.74, 1.76, (-1, 0, 0), c["cooler"], name="cooler")
        span(back - 0.05, y - 0.03, 0.25, back, y + 0.03, 2.2, c["steel"], bevel=0.005), span(back - 0.09, y + 0.07, 0.9, back - 0.05, y + 0.10, 1.5, c["dark"], bevel=0.004)
    span(back, y0 + 0.4, 0.0, x1 - 0.2, y0 + 7.7, 2.5, c["white"], bevel=0.01), span(back - 0.06, y0 + 0.4, 0.0, back, y0 + 7.7, 0.26, c["dark"], bevel=0.005), span(back - 0.10, y0 + 0.4, 2.16, back, y0 + 7.7, 2.5, c["red"], bevel=0.01)
    for x in (8.1, 9.9):
        for y in (-5.7, -3.65):
            for turn in (0, 180):
                prop("shelf", (x, y, 0.02), wide=1.95, turn=90 + turn, ratio=0.10)[0]
    span(6.9, -0.35, 0.02, 7.45, 2.2, 1.02, c["red"], bevel=0.01), span(6.85, -0.40, 1.02, 7.5, 2.25, 1.07, c["white"], bevel=0.01)
    span(7.0, 0.5, 1.07, 7.35, 0.95, 1.42, c["dark"], bevel=0.03), span(6.95, 1.3, 1.07, 7.3, 1.9, 1.40, c["yellow"], bevel=0.01)
    span(6.9, -0.2, 2.35, 7.5, 2.2, 2.75, c["blue"], bevel=0.01)
    for image in bpy.data.images:
        if image.size[0] == 1024 and any(m.name.startswith("shelf_") for m in bpy.data.materials if m.use_nodes and any(n.type == "TEX_IMAGE" and n.image == image for n in m.node_tree.nodes)):
            image.scale(128, 128)


def bay(c):
    """A rolling door with a row of lights in it, left up as far as a man's waist."""
    x0, x1 = SHOP["x"]
    a, b = 3.35, 7.85
    for y in (a - 0.03, b + 0.03):
        span(x0 - 0.05, y - 0.07, 0, x0 + 0.22, y + 0.07, 2.95, c["steel"], bevel=0.01)
    span(x0 - 0.05, a - 0.1, 2.86, x0 + 0.22, b + 0.1, 2.98, c["steel"], bevel=0.01)
    for k in range(4):
        low = 0.92 + 0.50 * k
        if k == 2:
            for n in range(6):
                y, w = a + (b - a) * n / 6, (b - a) / 6
                for p, q, r, s in ((y, low, y + 0.07, low + 0.48), (y + w - 0.07, low, y + w, low + 0.48), (y, low, y + w, low + 0.08), (y, low + 0.40, y + w, low + 0.48)):
                    span(x0 + 0.08, p, q, x0 + 0.13, r, s, c["white"], bevel=0.003)
                quad([(x0 + 0.10, y + w, low), (x0 + 0.10, y, low), (x0 + 0.10, y, low + 0.48), (x0 + 0.10, y + w, low + 0.48)], c["pane"], "pane")
            continue
        span(x0 + 0.08, a, low, x0 + 0.13, b, low + 0.488, c["white"], bevel=0.012)
        for n in range(6):
            y, w = a + (b - a) * n / 6, (b - a) / 6
            span(x0 + 0.068, y + 0.08, low + 0.09, x0 + 0.085, y + w - 0.08, low + 0.40, c["white"], bevel=0.006)
    span(x0 + 0.06, a, 0.86, x0 + 0.15, b, 0.92, c["rubber"], bevel=0.01)
    for x in (7.8, 10.6):
        span(x - 0.10, 4.6, 3.25, x + 0.10, 6.8, 3.31, c["tube"], bevel=0), light("AREA", (x, 5.7, 3.2), 130, (1.0, 0.93, 0.78), size=0.3, size_y=2.2)
    span(x1 - 0.9, 3.2, 0.02, x1 - 0.25, 8.0, 0.92, c["red"], bevel=0.02), span(x1 - 0.26, 3.4, 1.2, x1 - 0.2, 7.8, 2.3, c["blue"], bevel=0.01)
    for y in (4.6, 6.6):
        cylinder(0.13, 2.0, (9.0, y, 1.0), c["steel"], segments=20), span(7.4, y - 0.12, 1.5, 10.8, y + 0.12, 1.66, c["yellow"], bevel=0.02)


def tyre(c, at, rot=(0, 0, 0)):
    lathe([(0.20, -0.085), (0.24, -0.098), (0.30, -0.100), (0.325, -0.080), (0.330, 0.0), (0.325, 0.080), (0.30, 0.100), (0.24, 0.098), (0.20, 0.085), (0.205, 0.0), (0.20, -0.085)], at, c["rubber"], rot=rot, segments=36)


def yard(c):
    (x0, x1), (y0, _) = SHOP["x"], SHOP["y"]
    span(x0 - 1.35, y0 - 1.5, -0.02, x0, BAY["y"][0] + 0.6, 0.13, c["concrete"], bevel=0.02), span(x0, y0 - 1.5, -0.02, x1, y0, 0.13, c["concrete"], bevel=0.02)
    prop("ice", (10.35, y0 - 0.50, 0.13), tall=1.72, turn=0)
    prop("cola", (11.75, y0 - 0.48, 0.13), wide=1.75, turn=-90)
    span(12.30, y0 - 0.02, 0.0, 12.32, y0, 0.0 + 0.01, c["dark"], bevel=0)
    for s in (1.45, 2.15):
        for k in range(4 if s < 2 else 3):
            tyre(c, (x0 - 0.42 + 0.01 * k, s, 0.13 + 0.10 + 0.20 * k))
    for y in (-7.2, 3.0):
        cylinder(0.06, 0.95, (x0 - 1.1, y, 0.55), c["yellow"], segments=20, bevel=0.03)
    for x, y, way in ((x0 - 0.10, 8.2, (-1, 0, 0)), (x0 - 0.10, 3.0, (-1, 0, 0)), (12.6, y0 - 0.10, (0, -1, 0)), (9.95, y0 - 0.10, (0, -1, 0))):
        span(x - 0.09, y - 0.09, 2.62, x + 0.09, y + 0.09, 2.86, c["dark"], bevel=0.02), span(x - 0.07, y - 0.07, 2.60, x + 0.07, y + 0.07, 2.625, c["warm"], bevel=0)
        light("SPOT", (x + way[0] * 0.05, y + way[1] * 0.05, 2.57), 55, (1.0, 0.66, 0.34), size=0.05, spot=125, blend=0.9)
    prop("dumpster", (11.2, 10.6, 0), tall=1.45, turn=180), prop("pickup", (2.35, -3.3, 0), wide=4.95, turn=0)
    span(-6.9, 8.4, 0, -6.5, 8.8, 1.35, c["blue"], bevel=0.02), picture((-6.91, 8.6, 1.10), 0.36, 0.30, (-1, 0, 0), c["air"], name="air"), picture((-6.7, 8.39, 1.10), 0.36, 0.30, (0, -1, 0), c["air"], name="air")
    tube([(-6.7, 8.36, 0.8), (-6.7, 8.20, 0.5), (-6.55, 8.10, 0.25), (-6.4, 8.2, 0.5), (-6.5, 8.37, 0.85)], 0.014, c["red"], resolution=3)
    for x, y, w, d, h in ((8.0, -4.6, 1.5, 1.2, 0.95), (10.6, -2.2, 1.1, 1.1, 0.8)):
        span(x - w / 2, y - d / 2, 3.60, x + w / 2, y + d / 2, 3.60 + h, c["steel"], bevel=0.02)
        for k in range(7):
            span(x - w / 2 - 0.012, y - d / 2 + 0.08, 3.72 + 0.09 * k, x - w / 2, y + d / 2 - 0.08, 3.76 + 0.09 * k, c["dark"], bevel=0), span(x - w / 2 + 0.08, y - d / 2 - 0.012, 3.72 + 0.09 * k, x + w / 2 - 0.08, y - d / 2, 3.76 + 0.09 * k, c["dark"], bevel=0)
        cylinder(0.30, 0.10, (x, y, 3.60 + h + 0.05), c["dark"], segments=28)
    for k in range(3):
        y = 9.4 + 0.28 * k
        tube([(12.4, y, 0), (12.4, y, 4.3 + 0.12 * k)], 0.03, c["steel"], smooth_path=False, resolution=3), cylinder(0.05, 0.09, (12.4, y, 4.33 + 0.12 * k), c["dark"], segments=16)
    tube([(x0 + 0.6, BAY["y"][1] - 0.8, 3.4), (x0 + 0.6, BAY["y"][1] - 0.8, 6.6)], 0.018, c["steel"], smooth_path=False, resolution=2)
    for k in range(5):
        tube([(x0 + 0.6, BAY["y"][1] - 0.8 - (0.55 - 0.06 * k), 5.5 + 0.22 * k), (x0 + 0.6, BAY["y"][1] - 0.8 + (0.55 - 0.06 * k), 5.5 + 0.22 * k)], 0.008, c["steel"], smooth_path=False, resolution=1)


def sign(c):
    """The brand and what it asks, for both directions of the road and for whoever is across it."""
    x, y = SIGN
    way = Vector((-0.80, -0.60, 0)).normalized()
    side = Vector((-way.y, way.x, 0))
    turn = math.degrees(math.atan2(side.y, side.x))
    for s in (-0.95, 0.95):
        spot = Vector((x, y, 0)) + side * s
        box((0.20, 0.20, 7.9), (spot.x, spot.y, 3.95), c["steel"], rot=(0, 0, turn), bevel=0.015)
        box((0.5, 0.5, 0.2), (spot.x, spot.y, 0.06), c["concrete"], rot=(0, 0, turn), bevel=0.02)
    for z, w, h, key in ((6.75, 2.90, 2.175, "brand"), (4.35, 2.50, 2.197, "price")):
        box((w + 0.16, 0.34, h + 0.16), (x, y, z), c["steel"], rot=(0, 0, turn), bevel=0.03)
        for f in (-1, 1):
            picture(Vector((x, y, z)) + way * f * 0.1725, w, h, way * f, c[key], name="roadsign")
    light("AREA", Vector((x, y, 5.6)) + way * 0.4, 110, (1.0, 0.80, 0.62), size=2.4, size_y=4.0, rot=(0, -90, math.degrees(math.atan2(way.y, way.x)) + 180))


def dusk():
    """What is left of the day behind the hills, and the blue overhead."""
    light("AREA", (60, -22, 14), 26000, (0.95, 0.33, 0.24), size=50, size_y=22, rot=(0, 74, -20))
    light("AREA", (0, 0, 45), 15000, (0.26, 0.28, 0.80), size=70, size_y=70)
    light("AREA", (-55, 0, 16), 7000, (0.50, 0.20, 0.42), size=40, size_y=18, rot=(0, -74, 0))


def ground():
    x0, x1, y0, y1 = GROUND
    mesh = bpy.data.meshes.new("apron")
    mesh.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
    for name in ("UVMap", "Lightmap"):
        mesh.uv_layers.new(name=name).data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    obj = _link("apron", mesh, Matrix(), material("apron_proxy", (0.14, 0.135, 0.13), 0.8), None, keep_uv=True)
    obj["proxy"] = True
    return obj


reset()
c = stuff()
canopy(c), island(c), walls(c), glazing(c), shop(c), bay(c), yard(c), sign(c), dusk()
eye = (-27.0, -13.0, 1.8)
finish(
    "filling",
    root=PLACE @ Matrix.Translation((*SPOT, LOT)),
    resolution=2048,
    samples=96,
    ground=ground(),
    flat=("filling.lot", 1024),
    detail=(("shelf_", 0.35), ("fillroof|filltile", 0.4), ("pickup_|ice_|cola_", 1.2)),
    views=[(eye, (3.0, -1.0, 2.4)), ((-10.0, -14.0, 2.0), (5.0, -3.0, 2.0)), ((-6.5, -5.5, 1.7), (1.0, 0.2, 1.4)), ((-18, -22, 2.0), (-8, -11, 5.0))],
)
