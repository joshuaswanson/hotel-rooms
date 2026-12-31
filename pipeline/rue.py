"""The street in front of the Paris apartment: two rows of stone houses under zinc roofs, shops lit up on a wet evening, a café on the corner. Baked by itself, as nobody gets down there."""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import disco_things
import numpy as np
from bake import finish
from diner_things import extent
from diner_things import prop
from france_plan import *
from kit import *

disco_things.DISCO = ROOT / "assets" / "france"
rng = np.random.default_rng(1870)
SHOPS = ("boulangerie", "cafe", "fromagerie", "fleuriste", "librairie", "pharmacie", "antiquites", "vins")
PAINTS = ((0.20, 0.022, 0.026), (0.24, 0.016, 0.024), (0.016, 0.045, 0.075), (0.020, 0.070, 0.040), (0.022, 0.030, 0.060), (0.012, 0.080, 0.055), (0.050, 0.030, 0.022), (0.080, 0.014, 0.036))


class Heap:
    """Faces gathered by material, and made into one mesh each at the end."""

    def __init__(self):
        self.faces = {}

    def face(self, mat, points, uv=None):
        self.faces.setdefault((mat, uv is not None), []).append((points, uv))

    def box(self, mat, frame, x0, z0, d0, x1, z1, d1, under=True):
        p = [frame(x, z, d) for d in (d0, d1) for z in (z0, z1) for x in (x0, x1)]
        self.face(mat, (p[4], p[5], p[7], p[6])), self.face(mat, (p[0], p[4], p[6], p[2])), self.face(mat, (p[5], p[1], p[3], p[7])), self.face(mat, (p[6], p[7], p[3], p[2]))
        if under:
            self.face(mat, (p[0], p[1], p[5], p[4]))

    def build(self, mats):
        for (mat, own), faces in self.faces.items():
            mesh = bpy.data.meshes.new(mat)
            count = [len(points) for points, _ in faces]
            starts = np.cumsum([0, *count])
            mesh.from_pydata([tuple(p) for points, _ in faces for p in points], [], [tuple(range(a, b)) for a, b in zip(starts, starts[1:])])
            layer = mesh.uv_layers.new(name="UVMap")
            if own:
                layer.data.foreach_set("uv", [x for _, uv in faces for pair in uv for x in pair])
            mesh.materials.append(mats[mat])
            obj = bpy.data.objects.new(f"heap_{mat}", mesh)
            bpy.context.scene.collection.objects.link(obj)
            if own:
                obj["keep_uv"] = True


def stuff():
    lit = lambda name, image, power: material(name, image=image, rough=0.25, glow=(1, 1, 1), power=power)
    mats = {
        "stone": material("ruestone", scan="parisstone", tile=2.6, mapping="world"),
        "stoneb": material("ruestoneb", scan="parisstone", tile=2.6, mapping="world", tint=(1.10, 1.08, 1.05)),
        "stonec": material("ruestonec", scan="parisstone", tile=2.6, mapping="world", tint=(0.88, 0.86, 0.84)),
        "plaster": material("rueplaster", scan="beige_wall_001", tile=3.0, mapping="world", tint=(0.92, 0.88, 0.80)),
        "brick": material("ruebrick", scan="brown_brick_02", tile=1.6, mapping="world"),
        "zinc": material("ruezinc", scan="zinc", tile=2.2),
        "slate": material("rueslate", scan="grey_roof_tiles_02", tile=1.6, tint=(0.62, 0.68, 0.80)),
        "pot": material("ruepot", (0.42, 0.17, 0.085), 0.8),
        "sash": material("ruesash", (0.52, 0.52, 0.49), 0.5),
        "iron": material("rueiron", (0.02, 0.021, 0.024), 0.5, 0.5),
        "rail": material("sheer_ruerail", image="ironwork", rough=0.5, cutout=True),
        "dark": material("ruedark", image="parispanes", rough=0.08),
        "lit": lit("ruelit", "parispanes", 1.5),
        "shopglass": lit("rueshopglass", "shopwindows", 2.2),
        "sign": lit("ruesign", "shopsigns", 0.35),
        "road": material("wetroad", scan="asphalt_02", tile=3.0, mapping="world", tint=(0.62, 0.62, 0.66)),
        "pave": material("wetpave", scan="large_floor_tiles_02", tile=2.4, mapping="world", tint=(0.66, 0.65, 0.64)),
        "kerb": material("ruekerb", (0.30, 0.29, 0.27), 0.5),
        "white": material("ruewhite", (0.60, 0.60, 0.57), 0.5),
        "red": material("rueawning", (0.42, 0.018, 0.022), 0.85),
        "cream": material("rueawningcream", (0.72, 0.62, 0.44), 0.85),
        "green": material("ruegreen", (0.010, 0.050, 0.030), 0.35),
        "leaf": material("ruebox", (0.035, 0.075, 0.020), 0.9),
    }
    for name, tone in zip(SHOPS, PAINTS):
        mats[name] = material(f"shopfront_{name}", tone, 0.32)
    return mats


def framed(origin, out):
    """Coordinates on a wall: along it from left to right as one looks at it, up, and out of it."""
    o, n = np.array((*origin, 0.0)), np.array((*out, 0.0)) / math.hypot(*out)
    a, up = np.array((-n[1], n[0], 0.0)), np.array((0, 0, 1.0))
    return lambda x, z, d: o + a * x + up * z + n * d


FLOORS = (3.3, 3.55, 3.2, 3.0)
GROUND = 4.25


def pane(h, frame, x0, x1, z0, z1, d, k=None):
    k = int(rng.choice((1, 3, 4, 6)) if rng.random() < 0.40 else rng.choice((0, 2, 5, 7))) if k is None else k
    a, b = (k + 0.04) / 8, (k + 0.96) / 8
    h.face("lit" if k in (1, 3, 4, 6) else "dark", [frame(x, z, d) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], [(a, 0.01), (b, 0.01), (b, 0.99), (a, 0.99)])
    mid = (x0 + x1) / 2
    for x, w in ((x0 + 0.03, 0.03), (x1 - 0.03, 0.03), (mid, 0.045)):
        h.box("sash", frame, x - w, z0, d, x + w, z1, d + 0.05, under=False)
    for z in np.linspace(z0, z1, 4 if z1 - z0 > 1.7 else 3):
        h.box("sash", frame, x0, max(z - 0.028, z0), d, x1, min(z + 0.028, z1), d + 0.04, under=False)


def fence(h, frame, x0, x1, z, d, tall=0.95, pitch=1.0):
    n = max(1, round((x1 - x0) / pitch))
    h.face("rail", [frame(x, y, d) for x, y in ((x0, z), (x1, z), (x1, z + tall), (x0, z + tall))], [(0, 0), (n, 0), (n, 1), (0, 1)])
    h.box("iron", frame, x0, z + tall - 0.02, d - 0.03, x1, z + tall + 0.03, d + 0.03)


def hole(h, wall, frame, x0, x1, z0, z1, a0, a1, b0, b1, deep):
    """A stretch of wall with one opening in it, and the sides of the opening."""
    for u0, w0, u1, w1 in ((x0, z0, a0, z1), (a1, z0, x1, z1), (a0, z0, a1, b0), (a0, b1, a1, z1)):
        if u1 - u0 > 0.01 and w1 - w0 > 0.01:
            h.face(wall, [frame(x, z, 0) for x, z in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))])
    f = frame
    h.face(wall, (f(a0, b0, 0), f(a0, b0, -deep), f(a0, b1, -deep), f(a0, b1, 0))), h.face(wall, (f(a1, b0, -deep), f(a1, b0, 0), f(a1, b1, 0), f(a1, b1, -deep)))
    h.face(wall, (f(a0, b0, 0), f(a1, b0, 0), f(a1, b0, -deep), f(a0, b0, -deep))), h.face(wall, (f(a0, b1, -deep), f(a1, b1, -deep), f(a1, b1, 0), f(a0, b1, 0)))


def shop(h, frame, x0, x1, kind, lights):
    """A painted wooden front with a gilt name over glass, and sometimes an awning."""
    k, wide = SHOPS.index(kind), x1 - x0
    z, top = STREET + 0.12, STREET + 3.62
    h.box(kind, frame, x0, z, 0, x1, z + 0.55, 0.16), h.box(kind, frame, x0, top - 0.75, 0, x1, top, 0.20), h.box(kind, frame, x0 - 0.05, top, 0, x1 + 0.05, top + 0.12, 0.34)
    long = min(wide * 0.86, 5.4)
    mid = (x0 + x1) / 2
    h.face("sign", [frame(x, y, 0.205) for x, y in ((mid - long / 2, top - 0.70), (mid + long / 2, top - 0.70), (mid + long / 2, top - 0.05), (mid - long / 2, top - 0.05))], [(0, 1 - (k + 0.98) / 8), (1, 1 - (k + 0.98) / 8), (1, 1 - (k + 0.02) / 8), (0, 1 - (k + 0.02) / 8)])
    count = max(2, round(wide / 1.5))
    for n in range(count):
        a, b = x0 + wide * n / count, x0 + wide * (n + 1) / count
        door = n == count // 2
        g = int(rng.integers(4))
        h.face("shopglass", [frame(x, y, 0.03) for x, y in ((a, z + 0.02 if door else z + 0.55), (b, z + 0.02 if door else z + 0.55), (b, top - 0.75), (a, top - 0.75))], [(g / 4 + 0.01, 0.02), (g / 4 + 0.24, 0.02), (g / 4 + 0.24, 0.98), (g / 4 + 0.01, 0.98)])
        h.box(kind, frame, a - 0.07, z, 0, a + 0.07, top - 0.75, 0.18, under=False)
        h.box(kind, frame, a, top - 1.25, 0.02, b, top - 1.19, 0.10)
    h.box(kind, frame, x1 - 0.07, z, 0, x1 + 0.07, top - 0.75, 0.18, under=False)
    if kind in ("cafe", "boulangerie", "fleuriste"):
        reach, low, high = (2.3, top - 1.02, top - 0.02) if kind == "cafe" else (1.25, top - 0.72, top - 0.02)
        stripes = max(1, round(wide / 0.42))
        for n in range(stripes):
            a, b = x0 + wide * n / stripes, x0 + wide * (n + 1) / stripes
            mat = "red" if kind == "cafe" or n % 2 == 0 else "cream"
            for lift, flip in ((0, 1), (-0.012, -1)):
                h.face(mat, [frame(x, y + lift, d) for x, y, d in ((a, low, reach), (b, low, reach), (b, high, 0.22), (a, high, 0.22))[::flip]])
            h.face(mat, [frame(x, y, reach) for x, y in ((a, low - 0.26), (b, low - 0.26), (b, low), (a, low))]), h.face(mat, [frame(x, y, reach - 0.01) for x, y in ((b, low - 0.26), (a, low - 0.26), (a, low), (b, low))])
    lights.append((frame(mid, z + 2.1, 0.7), frame(mid, z, 3.0) - frame(mid, z, 0.0), wide, 1.7 if kind in ("cafe", "boulangerie") else 1.0))


def chimney(h, frame, x, z0, z1, d0, d1):
    """A party wall that rises over the roof, with a row of clay pots along it."""
    h.box("brick" if rng.random() < 0.5 else "plaster", frame, x - 0.30, z0, d0, x + 0.30, z1, d1), h.box("stone", frame, x - 0.38, z1, d0 - 0.08, x + 0.38, z1 + 0.12, d1 + 0.08)
    count = int((d1 - d0) / 0.42)
    for k in range(count):
        d, tall, r = d0 + (k + 0.5) * (d1 - d0) / count, rng.uniform(0.45, 0.95), rng.uniform(0.10, 0.135)
        ring = [(math.cos(a), math.sin(a)) for a in np.arange(8) / 8 * math.tau]
        for (a, b), (c_, e) in zip(ring, ring[1:] + ring[:1]):
            low, high = z1 + 0.12, z1 + 0.12 + tall
            q = [frame(x - a * r, low, d + b * r), frame(x - c_ * r, low, d + e * r), frame(x - c_ * r * 0.82, high, d + e * r * 0.82), frame(x - a * r * 0.82, high, d + b * r * 0.82)]
            h.face("pot", q if np.dot(np.cross(q[1] - q[0], q[3] - q[0]), frame(x - a, 0, d + b) - frame(x, 0, d)) > 0 else q[::-1])
        h.face("pot", [frame(x - a * r * 0.82, z1 + 0.10 + tall, d + b * r * 0.82) for a, b in ring])


def house(h, frame, long, kinds, lights, wall="stone", rise=0.0, mitre=(0.0, 0.0), deep=11.0, stacks=(True, True)):
    """One building: shops, four floors of windows with their ironwork, a cornice, and a mansard with dormers."""
    count = max(1, round(long / 2.45))
    b = long / count
    f = frame
    z = STREET + GROUND + rise * 0.3
    if kinds:
        h.face(wall, [f(x, y, 0) for x, y in ((0, STREET + 3.6), (long, STREET + 3.6), (long, z), (0, z))])
        cut = np.linspace(0, long, len(kinds) + 1)
        for a, e, kind in zip(cut, cut[1:], kinds):
            shop(h, f, a + 0.16, e - 0.16, kind, lights)
            for x in (a, e):
                h.box(wall, f, x - 0.17 if x else 0, STREET, 0, x + 0.17 if x < long else long, STREET + 3.7, 0.10, under=False)
            h.face(wall, [f(x, y, 0) for x, y in ((a, STREET), (e, STREET), (e, STREET + 3.7), (a, STREET + 3.7))])
    else:
        gate = count // 2
        for k in range(count):
            x0, x1, mid = k * b, (k + 1) * b, (k + 0.5) * b
            low, half, high = (STREET + 0.12, 0.85, STREET + 3.4) if k == gate else (STREET + 1.15, 0.56, STREET + 3.35)
            hole(h, wall, f, x0, x1, STREET, z, mid - half, mid + half, low, high, 0.30)
            if k == gate:
                h.face("green", [f(x, y, -0.28) for x, y in ((mid - half, low), (mid + half, low), (mid + half, high), (mid - half, high))])
                for s in (-1, 1):
                    for y0, y1 in ((0.2, 1.0), (1.15, 2.4), (2.5, 3.1)):
                        h.box("green", f, mid + s * half / 2 - 0.28, low + y0, -0.28, mid + s * half / 2 + 0.28, low + y1, -0.23)
            else:
                pane(h, f, mid - half, mid + half, low, high, -0.24)
    for y, tall, out in ((z - 0.16, 0.20, 0.16), (z + 0.04, 0.10, 0.24)):
        h.box(wall, f, 0, y, 0, long, y + tall, out)
    z += 0.14
    for level, tall in enumerate(FLOORS):
        run = level in (1, 3)
        half, low, high = 0.60, z + (0.10 if run else 0.28), z + tall - 0.62
        for k in range(count):
            x0, x1, mid = k * b, (k + 1) * b, (k + 0.5) * b
            hole(h, wall, f, x0, x1, z, z + tall, mid - half, mid + half, low, high, 0.26)
            pane(h, f, mid - half, mid + half, low, high, -0.22)
            for s in (-1, 1):
                x = mid + s * (half + 0.09)
                h.box(wall, f, x - 0.09, low, 0, x + 0.09, high + 0.18, 0.05, under=False)
            h.box(wall, f, mid - half, high, 0, mid + half, high + 0.18, 0.05)
            if level < 3:
                h.box(wall, f, mid - half - 0.26, high + 0.24, 0, mid + half + 0.26, high + 0.33, 0.20), h.box(wall, f, mid - 0.12, high - 0.02, 0, mid + 0.12, high + 0.24, 0.13)
            if not run:
                fence(h, f, mid - half - 0.05, mid + half + 0.05, low - 0.03, 0.10, 0.92, 0.65)
        if run:
            h.box(wall, f, 0.05, z - 0.14, 0, long - 0.05, z + 0.02, 0.72)
            fence(h, f, 0.05, long - 0.05, z + 0.02, 0.68)
            for x in (0.05, long - 0.05):
                side = lambda y, zz, d, x=x: f(x, zz, y)
                h.face("rail", [side(y, zz, 0) for y, zz in ((0, z + 0.02), (0.68, z + 0.02), (0.68, z + 0.97), (0, z + 0.97))], [(0, 0), (0.7, 0), (0.7, 1), (0, 1)])
            for k in range(count + 1):
                x = min(max(k * b, 0.16), long - 0.16)
                h.box(wall, f, x - 0.11, z - 0.50, 0, x + 0.11, z - 0.14, 0.42)
        else:
            h.box(wall, f, 0, z - 0.10, 0, long, z + 0.06, 0.10)
        z += tall
    for y0, y1, out in ((-0.34, -0.12, 0.10), (-0.12, 0.02, 0.34), (0.02, 0.18, 0.48), (0.18, 0.26, 0.54)):
        h.box(wall, f, 0, z + y0, 0, long, z + y1, out)
    for k in range(int(long / 0.45)):
        h.box(wall, f, 0.12 + k * 0.45, z - 0.30, 0.05, 0.30 + k * 0.45, z - 0.12, 0.30)
    eave = z + 0.26
    skin = "slate" if rng.random() < 0.45 else "zinc"
    tall, back = 2.55, 0.95
    edge = lambda d, y: (f(0 - d * mitre[0], y, d), f(long + d * mitre[1], y, d))
    deepest = min(deep, 0.98 * long / max(sum(mitre), 1e-6))
    (p, q), (r, s) = edge(-0.10, eave), edge(-0.10 - back, eave + tall)
    slope = math.hypot(back, tall)
    h.face(skin, (p, q, s, r), [(0, 0), (long / 1.6, 0), (long / 1.6, slope / 1.6), (0, slope / 1.6)])
    h.face("zinc", (*edge(0.54, eave - 0.002), *edge(-0.12, eave + 0.03)[::-1]))
    ridge = eave + tall + 1.15
    (p, q), (r, s) = edge(-0.10 - back, eave + tall), edge(-min(deepest, deep / 2), ridge)
    h.face("zinc", (p, q, s, r), [(0, 0), (long / 2.2, 0), (long / 2.2, 2), (0, 2)])
    h.box("zinc", f, 0 + back * mitre[0], eave + tall - 0.05, -0.12 - back, long - back * mitre[1], eave + tall + 0.05, 0.02 - back, under=False)
    if not any(mitre):
        h.face("zinc", (f(long, ridge, -deep / 2), f(0, ridge, -deep / 2), f(0, eave + tall, -deep + 1), f(long, eave + tall, -deep + 1))[::-1], [(0, 0), (long / 2.2, 0), (long / 2.2, 2), (0, 2)][::-1])
        h.face("plaster", (f(long, STREET, -deep + 0.6), f(0, STREET, -deep + 0.6), f(0, eave + tall, -deep + 0.6), f(long, eave + tall, -deep + 0.6)))
        for x, flip in ((0, 1), (long, -1)):
            h.face("plaster", [f(x, y, d) for y, d in ((STREET, -deep), (STREET, 0), (eave, 0), (eave + tall, -back), (ridge, -deep / 2), (eave + tall, -deep + 1))][::flip])
    for k in range(count):
        mid = (k + 0.5) * b
        if mid < 0.9 + back * mitre[0] * 1.6 or mid > long - 0.9 - back * mitre[1] * 1.6:
            continue
        low, high, half = eave + 0.18, eave + 2.02, 0.60
        front = -0.16
        pane(h, f, mid - half + 0.10, mid + half - 0.10, low + 0.10, high - 0.12, front)
        for x in (mid - half, mid + half - 0.12):
            h.box("zinc", f, x, low, front - back, x + 0.12, high, front + 0.09)
        h.box("zinc", f, mid - half, high - 0.12, front - back, mid + half, high, front + 0.09), h.box("zinc", f, mid - half, low, front - 0.3, mid + half, low + 0.10, front + 0.12)
        h.box("zinc", f, mid - half - 0.10, high, front - back - 0.1, mid + half + 0.10, high + 0.10, front + 0.18), h.box("zinc", f, mid - half * 0.7, high + 0.10, front - back - 0.1, mid + half * 0.7, high + 0.20, front + 0.12)
    for on, x in zip(stacks, (0.32, long - 0.32)):
        if on:
            top = ridge + rng.uniform(0.5, 1.5)
            chimney(h, f, x, eave + 0.6, top, -rng.uniform(4.2, 5.4), -1.5)
            chimney(h, f, x, eave + tall - 0.4, top - rng.uniform(0, 0.6), -deep + 1.6, -deep / 2 - 0.9)
    if count > 4 and rng.random() < 0.8:
        chimney(h, f, long * rng.uniform(0.4, 0.6), eave + tall - 0.2, ridge + rng.uniform(0.6, 1.4), -4.6, -2.8)


def rows(h):
    """The four fronts that can be seen, their corners cut off as they are all over the city."""
    lights, corner, cut = [], NEAR + 3.0, math.tan(math.radians(22.5))
    walls = ("stone", "stoneb", "stonec")

    def row(origin, out, total, sides, first=None, last=None):
        frame, at, seen = framed(origin, out), 0.0, 0
        while total - at > 1:
            long = float(rng.uniform(13, 19))
            long = total - at if total - at - long < 11 else long
            kinds = tuple(rng.choice(SHOPS[2:], 2, replace=False)) if rng.random() < 0.62 else ()
            kinds = first if at == 0 and first is not None else last if at + long >= total - 0.01 and last is not None else kinds
            ends = (sides[0] if at == 0 else 0.0, sides[1] if at + long >= total - 0.01 else 0.0)
            shifted = lambda x, z, d, at=at: frame(x + at, z, d)
            house(h, shifted, long, kinds, lights, walls[seen % 3 if out[1] > 0 else (seen + 1) % 3], float(rng.uniform(-0.5, 0.9)), ends, stacks=(not ends[0], not ends[1]))
            at, seen = at + long, seen + 1

    row((corner, GAP), (0, -1), FAR - corner, (cut, 0), first=("cafe", "librairie"))
    row((FAR, -GAP), (0, 1), FAR - corner, (0, cut), last=("vins", "boulangerie"))
    row((NEAR, 62.0), (-1, 0), 62.0 - GAP - 3, (0, cut), last=("cafe",))
    row((NEAR, -GAP - 3), (-1, 0), 62.0 - GAP - 3, (cut, 0), first=("boulangerie", "fleuriste"))
    slant = 3 * math.sqrt(2)
    house(h, framed((NEAR, GAP + 3), (-1, -1)), slant, ("cafe",), lights, "stoneb", 0.0, (cut, cut), stacks=(False, False))
    house(h, framed((corner, -GAP), (-1, 1)), slant, ("boulangerie",), lights, "stone", 0.0, (cut, cut), stacks=(False, False))
    return lights


def ground(h):
    """Wet asphalt between pavements of pale stone, with a crossing painted where the streets meet."""
    flat = lambda x, y, z: np.array((x, y, z))
    side, walk = 60.0, STREET + 0.12
    (a, b), far = (FRONT + THICK + 4.0, NEAR - 3.6), FAR
    h.face("road", (flat(a, -side, STREET), flat(b, -side, STREET), flat(b, side, STREET), flat(a, side, STREET)))
    h.face("road", (flat(b, -KERB, STREET), flat(far, -KERB, STREET), flat(far, KERB, STREET), flat(b, KERB, STREET)))
    h.face("pave", (flat(FRONT, -side, walk), flat(a, -side, walk), flat(a, side, walk), flat(FRONT, side, walk)))
    h.face("kerb", (flat(a, -side, STREET), flat(a, side, STREET), flat(a, side, walk), flat(a, -side, walk)))
    r = 2.6
    for s in (-1, 1):
        ring = [flat(b, s * (KERB - 0.01), STREET), flat(b + r, s * (KERB - 0.01), STREET), flat(b + r, s * (KERB + r), STREET), flat(b, s * (KERB + r), STREET)]
        h.face("road", ring if s > 0 else ring[::-1])
    for s in (-1, 1):
        turn = [(b + r - r * math.sin(t), s * (KERB + r - r * math.cos(t))) for t in np.linspace(0, math.pi / 2, 9)]
        ring = [(far, s * KERB), *turn, (b, s * side), (NEAR + 1, s * side), (NEAR + 1, s * (GAP + 5)), (NEAR + 5, s * (GAP + 1)), (far, s * (GAP + 1))]
        for p, q in zip(ring[:10], ring[1:11]):
            face = (flat(*p, STREET), flat(*q, STREET), flat(*q, walk), flat(*p, walk))
            h.face("kerb", face if s > 0 else face[::-1])
        inner = [(NEAR + 5, s * (GAP + 1)), (NEAR + 1, s * (GAP + 5))]
        strip = lambda pts: h.face("pave", [flat(*p, walk) for p in pts][:: 1 if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else -1])
        strip([(far, s * KERB), turn[0], (NEAR + 5, s * (GAP + 1)), (far, s * (GAP + 1))])
        for p, q in zip(turn, turn[1:]):
            strip([p, q, inner[0]])
        strip([turn[-1], (b, s * side), (NEAR + 1, s * side), inner[1]]), strip([turn[-1], inner[1], inner[0]])
    for k in range(8):
        y = -KERB + 0.55 + k * 1.05
        h.box("white", lambda x, z, d: flat(x, y + d, z), b + 3.0, STREET, 0, b + 5.6, STREET + 0.004, 0.52, under=False)


def copies(name, places, repaint=None, **options):
    """One model stood in many places, sharing its mesh. `repaint` gives a material of these copies another colour."""
    first, base = prop(name, (0, 0, 0), **options), []
    for obj in first:
        base.append(obj.matrix_world.copy())
        for slot in obj.material_slots:
            slot.material = bpy.data.materials.get(slot.material.name.split(".")[0], slot.material)
            if repaint and slot.material.name == repaint[0]:
                slot.material = slot.material.copy()
                slot.material.name = f"{repaint[0]}_{name}{repaint[1]}"
                slot.material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*repaint[2], 1)
    for k, (at, turn) in enumerate(places):
        for obj, matrix in zip(first, base):
            made = obj if k == 0 else obj.copy()
            if k:
                bpy.context.scene.collection.objects.link(made)
            made.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ matrix


def lantern(c, u, v):
    """Cast iron, with a glazed lantern on top."""
    walk, green, glass = STREET + 0.12, c["green"], material("ruelantern", (1, 0.8, 0.5), 0.4, glow=(1.0, 0.62, 0.28), power=7)
    lathe([(0.21, 0), (0.21, 0.16), (0.15, 0.22), (0.13, 0.62), (0.16, 0.68), (0.10, 0.78), (0.065, 0.95), (0.050, 2.4), (0.045, 3.15), (0.085, 3.20), (0.085, 3.26), (0.04, 3.32), (0.03, 3.42)], (u, v, walk), green, segments=12, name="lamppost")
    for k in range(4):
        a, b = math.radians(45 + 90 * k), math.radians(135 + 90 * k)
        p = lambda t, r, z: (u + r * math.cos(t), v + r * math.sin(t), walk + z)
        quad([p(a, 0.13, 3.44), p(b, 0.13, 3.44), p(b, 0.235, 3.92), p(a, 0.235, 3.92)], glass)
        tube([p(a, 0.133, 3.42), p(a, 0.24, 3.94)], 0.012, green, resolution=1, smooth_path=False)
        for r, z in ((0.133, 3.43), (0.24, 3.93)):
            tube([p(a, r, z), p(b, r, z)], 0.014, green, resolution=1, smooth_path=False)
        quad([p(a, 0.27, 3.94), p(b, 0.27, 3.94), p(b, 0.09, 4.12), p(a, 0.09, 4.12)], green)
    lathe([(0.10, 4.12), (0.10, 4.18), (0.05, 4.24), (0.02, 4.34), (0, 4.38)], (u, v, walk), green, segments=10)


def furniture(c):
    """Lamps, a terrace, a drinking fountain, a pillar of posters, and whatever is parked."""
    walk = STREET + 0.12
    posts = [(FRONT + THICK + 3.6, v) for v in (-33, -16, 16, 33)] + [(NEAR - 3.1, v) for v in (-42, -25, 26, 43)] + [(NEAR + 6 + 19 * k, (KERB + 0.45) * (1 if k % 2 else -1)) for k in range(7)]
    for u, v in posts:
        lantern(c, u, v)
        light("POINT", (u, v, walk + 3.7), 420, (1.0, 0.66, 0.34), size=0.22)
    prop("wallace", (NEAR - 1.6, -13.2, walk), tall=2.7, ratio=0.4)
    u, v = NEAR - 1.7, 15.6
    lathe([(0.62, 0), (0.62, 0.5), (0.55, 0.58)], (u, v, walk), c["green"], segments=32)
    drum = lathe([(0.545, 0.58), (0.545, 2.75)], (u, v, walk), material("morrisposters", image="morris", rough=0.5, glow=(1, 1, 1), power=0.45), segments=48, name="posters")
    layer = drum.data.uv_layers.active or drum.data.uv_layers.new(name="UVMap")
    for poly in drum.data.polygons:
        turns = [math.atan2(drum.data.vertices[i].co.y, drum.data.vertices[i].co.x) / math.tau % 1 for i in poly.vertices]
        turns = [t + 1 if max(turns) - t > 0.5 else t for t in turns]
        for loop, t in zip(poly.loop_indices, turns):
            layer.data[loop].uv = (t, (drum.data.vertices[drum.data.loops[loop].vertex_index].co.z - 0.58) / 2.17)
    drum["keep_uv"] = True
    lathe([(0.55, 2.75), (0.80, 2.82), (0.80, 2.96), (0.66, 3.02), (0.64, 3.18), (0.52, 3.42), (0.28, 3.62), (0.10, 3.72), (0.05, 3.95), (0, 4.1)], (u, v, walk), c["green"], segments=32)
    tables, chairs = [], []
    for k in range(5):
        tables.append((NEAR - 1.35, GAP + 5.2 + 1.75 * k))
    tables += [(NEAR + 6.2 + 1.8 * k, GAP - 1.35) for k in range(3)]
    for k, (a, b) in enumerate(tables):
        lathe([(0, 0), (0.20, 0), (0.20, 0.02), (0.03, 0.05), (0.03, 0.70), (0.30, 0.71), (0.31, 0.735), (0, 0.735)], (a, b, walk), c["iron"], segments=20)
        lathe([(0, 0.74), (0.012, 0.74), (0.018, 0.80), (0, 0.82)], (a, b, walk), material("ruecandle", (1, 0.7, 0.4), 0.5, glow=(1.0, 0.55, 0.2), power=9), segments=8)
        light("POINT", (a, b, walk + 1.0), 6, (1.0, 0.58, 0.26), size=0.05)
        off = (0, 0.58) if k < 5 else (0.58, 0)
        for s, turn in ((-1, 180 if k < 5 else 90), (1, 0 if k < 5 else -90)):
            chairs.append(((a + s * off[0], b + s * off[1], walk), turn + rng.uniform(-14, 14)))
    copies("cafechair", chairs, tall=0.88, ratio=0.045)
    row = lambda us, v, turn: [((u, v, STREET), turn + rng.uniform(-1.5, 1.5)) for u in us]
    small = ("lightBackOrangeEmission", "lightBackRed", "lightFrontAlimnium", "lightFronttransp", "metalBlack", "secureB", "windows", "Bord", "windowsBorder", "metal", "metalAl", "plastic", "wheelBlack", "wheelVis", "wheelWhite", "Chaises", "GRAY", "edges")
    for k, (tone, spots) in enumerate((((0.42, 0.52, 0.58), row((47, 104), KERB - 1.0, 0)), ((0.62, 0.56, 0.42), row((58,), -KERB + 1.0, 180) + [((NEAR - 4.7, 24.0, STREET), 88)]), ((0.03, 0.08, 0.06), row((64,), KERB - 1.0, 0) + [((NEAR - 4.7, -33.0, STREET), 90)]))):
        copies("renault", spots, repaint=("renault_metal", k, tone), wide=3.7, only=small)
    copies("renault12", row((41,), -KERB + 1.05, 0) + row((82,), KERB - 1.05, 180) + [((NEAR - 4.7, 33.0, STREET), -90)], wide=4.35, ratio=0.12)
    copies("scooter", [((NEAR + 1.4, -GAP + 1.9, walk), 35), ((NEAR - 2.3, 21.0, walk), 80)], tall=1.05, ratio=0.12)


def glow(lights):
    """Shop windows on the pavement, and the last of the day overhead and at the end of the street."""
    for at, out, wide, power in lights:
        angle = math.degrees(math.atan2(out[1], out[0]))
        light("AREA", tuple(at), 85 * power * wide / 5, (1.0, 0.63, 0.32), size=2.2, size_y=max(wide * 0.8, 1), rot=(0, -78, angle))
    light("AREA", (60, 0, 75), 60000, (0.34, 0.47, 1.0), size=190, size_y=150, group="window")
    light("AREA", (FAR + 90, 0, 12), 42000, (1.0, 0.55, 0.30), size=90, size_y=140, rot=(0, 84, 0), group="window")
    light("AREA", (-40, 0, 40), 12000, (0.36, 0.46, 0.95), size=120, size_y=60, rot=(0, -60, 0), group="window")


reset()
c = stuff()
h = Heap()
found = rows(h)
ground(h)
h.build(c)
furniture(c)
glow(found)
print("@@", {k[0]: len(v) for k, v in h.faces.items()})
finish(
    "rue",
    root=PLACE,
    resolution=4096,
    samples=96,
    groups=("lamps", "window"),
    detail=(("ruezinc|rueslate|rueplaster|ruebrick|ruepot", 0.45), ("cafechair|renault|scooter|wallace|lamppost|ruesash|rueiron", 0.5), ("wetroad|wetpave", 0.8)),
    views=[((8.7, 0.0, 1.62), (40, 0, -5)), ((8.7, 1.5, 1.62), (25, 14, -14)), ((8.7, -1.5, 1.62), (25, -14, -14)), ((8.7, 0, 1.62), (90, 0, 1.0)), ((8.7, 0, 1.62), (30, 40, 0))],
)
