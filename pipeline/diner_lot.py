"""The outside of the diner, as far as anyone can walk: a fluted front under a neon eave, a kerb, two cars, and a sign on a pole."""

import numpy as np
from diner_house import SIGNS, coded, lamp, script
from diner_plan import *
from diner_things import extent, prop, ribbed
from disco_house import surface
from kit import *
from kit import _link


def face(c):
    g = FRONT + SKIN
    lo, hi = FACE
    for v0, v1 in ((lo, -DOOR - 0.40), (DOOR + 0.40, hi)):
        span(FRONT + 0.05, v0, LOT, g, v1, SILL, c["steel"], bevel=0)
        ribbed(c, [(g + 0.002, v1), (g + 0.002, v0)][::-1], 0.10, SILL - 0.10, c["fluting"], pitch=0.06, deep=0.016)
        span(g, v0, SILL - 0.10, g + 0.02, v1, SILL - 0.02, c["red"], bevel=0.004)
    for v0, v1 in ((lo, RIGHT - 0.1), (LEFT + 0.1, hi)):
        span(FRONT, v0, SILL, g, v1, HEAD, c["enamel"], bevel=0)
    span(FRONT + 0.051, lo, HEAD, g, hi, 3.55, c["enamel"], bevel=0)
    span(g, lo, 2.50, g + 1.05, hi, 2.62, c["enamel"], bevel=0.01)
    ribbed(c, [(g + 1.052, lo), (g + 1.052, hi)][::1], 2.47, 2.65, c["fluting"], pitch=0.05, deep=0.012)
    for z, mat in ((2.44, "pink"), (2.68, "teal")):
        tube([(g + 1.07, lo, z), (g + 1.07, hi, z)], 0.013, c[mat], smooth_path=False, resolution=4)
    for k in range(6):
        v = lo + (hi - lo) * (k + 0.5) / 6
        lathe([(0, 0.004), (0.07, 0.004)][::-1], (g + 0.55, v, 2.494), c["bulb"], segments=24)
        light("SPOT", (g + 0.55, v, 2.48), 90, (1.0, 0.80, 0.60), size=0.06, spot=120, blend=0.9)
    span(g - 0.01, lo, 2.95, g + 0.06, hi, 3.02, c["red"], bevel=0.004)
    script("cometdiner", (g + 0.10, -2.55, 2.95 + 0.14), (0, 1, 0), 0.56, c["pink"], 0.016, (0.05, 0, 0), c["off"])


def sides(c):
    """The ends of the building, which nobody gets close to but anybody can see."""
    lo, hi = FACE
    for v, s in ((lo, -1), (hi, 1)):
        a, b = sorted((v, v + s * 0.10))
        span(-1.2, a, LOT, FRONT + SKIN, b, 3.55, c["enamel"], bevel=0)
        ribbed(c, [(FRONT + SKIN, b), (-1.2, b)] if s > 0 else [(-1.2, a), (FRONT + SKIN, a)], 0.10, SILL - 0.10, c["fluting"], pitch=0.06, deep=0.016)
        a, b = sorted((v, v + s * 0.12))
        span(-1.2, a, SILL - 0.10, FRONT + SKIN + 0.02, b, SILL - 0.02, c["red"], bevel=0.004)


def edges(c):
    """A steel rail along the road, and a painted fence at either end of the car park."""
    u, v = YARD["u"] + 0.45, YARD["v"] + 0.40
    wave = [(0.0, 0.00), (0.030, 0.05), (0.030, 0.09), (0.0, 0.14), (0.0, 0.17), (0.030, 0.22), (0.030, 0.26), (0.0, 0.31)]
    for s in (-1, 1):
        surface("rail", [[(u - x, s * a, LOT + 0.42 + z) for a in np.linspace(3.4, v, 9)] for x, z in wave], c["steel"], 40)
        for k in range(4):
            span(u + 0.005, s * (3.55 + 1.75 * k) - 0.05, LOT - 0.1, u + 0.09, s * (3.55 + 1.75 * k) + 0.05, LOT + 0.72, c["wood"], bevel=0.006)
        for k in range(6):
            x = KERB + 0.3 + 2.2 * k
            span(x - 0.045, s * v - 0.045, LOT - 0.1, x + 0.045, s * v + 0.045, LOT + 0.95, c["brick"], bevel=0.008)
        for z in (0.45, 0.78):
            span(KERB + 0.2, s * v - 0.02, LOT + z, KERB + 11.5, s * v + 0.02, LOT + z + 0.10, c["brick"], bevel=0.004)
    for s in (-1, 1):
        cylinder(0.035, 0.9, (u, s * 3.4, LOT + 0.45), c["yellow"], segments=20)


def pavement(c):
    lo, hi = -YARD["v"] - 0.5, YARD["v"] + 0.5
    span(FRONT + SKIN, lo, LOT - 0.1, KERB, hi, 0.0, c["concrete"], bevel=0.012)
    span(KERB - 0.012, lo, LOT - 0.1, KERB + 0.004, hi, -0.012, c["yellow"], bevel=0)
    for k in range(7):
        v = -9.2 + 2.9 * k
        span(KERB + 0.75, v - 0.85, LOT, KERB + 0.93, v + 0.85, LOT + 0.12, c["brick"], bevel=0.02)


def cars(c):
    spin = 180 - 12
    body = prop("delorean", (*CAR, LOT), tall=1.14, turn=spin)
    low, high = extent(body)
    print("@@ delorean", [round(x, 2) for x in (*low, *high)])
    collider(CAR[0] - 2.1, CAR[1] - 1.15, CAR[0] + 2.1, CAR[1] + 1.15)
    other = prop("saloon", (11.5, -3.42, LOT), wide=4.33, turn=-90 + 4)
    low, high = extent(other)
    print("@@ saloon", [round(x, 2) for x in (*low, *high)])
    collider(11.5 - 2.2, -3.42 - 0.9, 11.5 + 2.2, -3.42 + 0.9)


def pole(c):
    """COMET DINER, for people doing seventy."""
    u, v = POLE
    for s in (-1, 1):
        cylinder(0.09, 7.2, (u, v + s * 0.75, LOT + 3.6), c["steel"], segments=28)
    span(u - 0.16, v - 2.0, 4.2, u + 0.16, v + 2.0, 6.4, c["deep"], bevel=0.04)
    span(u - 0.14, v - 1.55, 3.35, u + 0.14, v + 1.55, 4.1, c["enamel"], bevel=0.03)
    for s in (-1, 1):
        x = u + s * 0.20
        way = (0, -1, 0) if s < 0 else (0, 1, 0)
        first = -way[1]
        for key, z, tall, mat, radius, back in (("comet", 5.05, 0.95, "pink", 0.026, 0), ("diner", 4.42, 0.42, "teal", 0.020, 0), ("hours", 3.52, 0.40, "amber", 0.016, 0.02)):
            tall = min(tall, 3.5 / SIGNS[key]["wide"])
            script(key, (x - s * back, v + first * SIGNS[key]["wide"] * tall / 2, z), way, tall, c[mat], radius, (s * 0.04, 0, 0), c["off"])
        lamp("POINT", (x + s * 0.9, v, 5.2), 90, (1.0, 0.10, 0.42), 0, size=0.8)


def spill():
    """What the tubes and the sky throw about out here."""
    g = FRONT + SKIN
    lamp("AREA", (g + 1.25, 0, 2.42), 130, (1.0, 0.10, 0.42), 0, size=0.1, size_y=12.0, rot=(0, -20, 0))
    lamp("AREA", (g + 1.25, 0, 2.70), 60, (0.04, 0.85, 0.80), 1, size=0.1, size_y=12.0, rot=(0, -60, 0))
    lamp("AREA", (g + 0.5, 0, 3.4), 80, (1.0, 0.10, 0.42), 0, size=0.6, size_y=5.5, rot=(0, -90, 0))
    light("AREA", (GROUND["u"][1] + 6, 0, 7), 5200, (0.95, 0.36, 0.38), size=16, size_y=60, rot=(0, 78, 0))
    light("AREA", (16, 0, 22), 4200, (0.24, 0.30, 0.85), size=40, size_y=50)


def asphalt():
    """What the car park is lit by, for a map of its own."""
    (u0, u1), (v0, v1) = GROUND["u"], GROUND["v"]
    mesh = bpy.data.meshes.new("lot")
    mesh.from_pydata([(u0, v0, LOT), (u1, v0, LOT), (u1, v1, LOT), (u0, v1, LOT)], [], [(0, 1, 2, 3)])
    for name in ("UVMap", "Lightmap"):
        layer = mesh.uv_layers.new(name=name)
        layer.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    obj = _link("lot", mesh, Matrix(), material("lot_proxy", (0.06, 0.058, 0.06), 0.8), None, keep_uv=True)
    obj["proxy"] = True
    return obj


def outside(c):
    """Its materials are copies whose names begin with `lot_`, for it is told apart by them and given reflections of its own."""
    before = set(bpy.data.objects)
    face(c), sides(c), pavement(c), edges(c), cars(c), pole(c), spill()
    copies = {}
    for obj in set(bpy.data.objects) - before:
        for slot in obj.material_slots:
            source = slot.material
            if source not in copies:
                copies[source] = source.copy()
                copies[source].name = f"lot_{source.name}"
            slot.material = copies[source]
