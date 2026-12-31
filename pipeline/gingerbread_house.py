"""The house itself: slabs of gingerbread stood on a chocolate floor and stuck together with royal icing, with boiled sugar in its windows."""

import os

from castle_house import oblong
from confectionery import *
from corridor_door import join_leaf
from gingerbread_plan import *
from guests import NUMBERS

SHOWN = os.environ.get("PREVIEW") == "1"
OUT_, IN_ = Vector((1, 0, 0)), Vector((-1, 0, 0))
LEFT_, RIGHT_, UP = Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))
EMBER, HONEY = (1.0, 0.42, 0.12), (1.0, 0.66, 0.34)


def lamp(kind, at, energy, colour, channel, **options):
    """The fire, the sugar lanterns and the open oven keep to a channel each of one light map."""
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group="lamps", **options)


def pane(name):
    return material(f"glass_sugar_{name}", SUGARS[name], 0.1, alpha=0.5)


def stained(name):
    """What the light map sees of a pane: colour, and nothing else."""
    mat = bpy.data.materials.get(f"stain_{name}")
    if not mat:
        mat = bpy.data.materials.new(f"stain_{name}")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        clear = nodes.new("ShaderNodeBsdfTransparent")
        clear.inputs["Color"].default_value = (*(0.10 + 0.90 * t for t in SUGARS[name]), 1)
        mat.node_tree.links.new(clear.outputs[0], nodes["Material Output"].inputs["Surface"])
    return mat


def sugar(cells, frame, thick=0.02):
    """Panes cut to `cells`, each an outline and a flavour. Returns what can be seen of them."""
    shown = []
    for outline, name in cells:
        made = plate(outline, thick, frame, pane(name), bevel=0, name="sugarpane")
        shown.append(made)
        shade = plate(outline, thick / 4, frame, stained(name), bevel=0, name="stain")
        shade["proxy"] = True
    return shown


def lattice(opening, flavours, rows=3, columns=2):
    """Splits a round-headed window into lights: squares below, slices of a round above. Returns the cells and the bars between."""
    v, half, low, spring, rise = (opening[k] for k in ("v", "half", "low", "spring", "rise"))
    cells, bars, k = [], [], 0
    for j in range(rows):
        for i in range(columns):
            a, b = v - half + 2 * half * i / columns, low + (spring - low) * j / rows
            cells.append((oblong(a, b, a + 2 * half / columns, b + (spring - low) / rows), flavours[k % len(flavours)]))
            k += 1
        bars.append([(v - half, low + (spring - low) * (j + 1) / rows), (v + half, low + (spring - low) * (j + 1) / rows)])
    for i in range(1, columns):
        bars.append([(v - half + 2 * half * i / columns, low), (v - half + 2 * half * i / columns, spring)])
    inner = 0.42
    ray = lambda share, t: (v + half * share * math.cos(t), spring + rise * share * math.sin(t))
    for i in range(4):
        turn = np.linspace(i * math.pi / 4, (i + 1) * math.pi / 4, 9)
        cells.append(([ray(1, t) for t in turn] + [ray(inner, t) for t in turn[::-1]], flavours[(k + i) % len(flavours)]))
        if i:
            bars.append([ray(inner, i * math.pi / 4), ray(1, i * math.pi / 4)])
    cells.append(([ray(inner, t) for t in np.linspace(0, math.pi, 17)], flavours[(k + 4) % len(flavours)]))
    bars.append([ray(inner, t) for t in np.linspace(0, math.pi, 17)])
    return cells, bars


def window(c, opening, frame, flavours, face, back, sill_out):
    """Sugar, its icing bars, a shell border on both sides of the wall and a biscuit for a sill. `face` and `back` are depths along the frame's z."""
    cells, bars = lattice(opening, flavours)
    middle = (face + back) / 2
    seat = frame @ Matrix.Translation((0, 0, middle))
    sugar(cells, seat)
    put = lambda a, b, z: frame @ Vector((a, b, z))
    normal = (frame.to_3x3() @ Vector((0, 0, 1))).normalized() * (1 if face > back else -1)
    for bar in bars:
        for z in (middle + 0.016, middle - 0.016):
            piped(c, [put(a, b, z) for a, b in bar], 0.0165)
    ring = arch(opening, grow=0.012)
    ring = ring[1:] + ring[:1]
    for z in (middle + 0.02, middle - 0.02):
        piped(c, [put(a, b, z) for a, b in arch(opening, grow=-0.006)], 0.020, closed=True)
    border(c, [put(a, b, face) for a, b in ring], 0.088, normal)
    v, half, low = opening["v"], opening["half"], opening["low"]
    plate(oblong(v - half - 0.13, -0.05, v + half + 0.13, sill_out), 0.05, frame @ Matrix(((1, 0, 0, 0), (0, 0, 1, low - 0.025), (0, 1 if face > back else -1, 0, face), (0, 0, 0, 1))), c["short"], bevel=0.016, name="sill")
    edge = [put(v + s * (half + 0.12), low - 0.004, face + (sill_out - 0.004) * (1 if face > back else -1)) for s in (-1, 1)]
    drips(c, edge, normal, 0.075, 0.020, seed=round(v * 10) + 3, pitch=0.085)
    strip = [put(v + s * (half + 0.12), low + 0.004, face + (sill_out / 2) * (1 if face > back else -1)) for s in (-1, 1)]
    box(((strip[1] - strip[0]).length, sill_out + 0.03, 0.012), (strip[0] + strip[1]) / 2, c["icing"], rot=(0, 0, math.degrees(math.atan2(strip[1].y - strip[0].y, strip[1].x - strip[0].x))), bevel=0.005)


def rose(c):
    """The round window in the gable: a flower of sixteen petals about a lemon drop."""
    r, z, u = ROSE["r"], ROSE["z"], FRONT + THICK / 2
    frame = Matrix.Translation((u, 0, z)) @ STAND
    ray = lambda s, t: (r * s * math.cos(t), r * s * math.sin(t))
    cells = [(circle(r * 0.24, 32), "lemon")]
    for k in range(8):
        a, b = k * math.tau / 8, (k + 1) * math.tau / 8
        turn = np.linspace(a, b, 9)
        cells.append(([ray(0.62, t) for t in turn] + [ray(0.24, t) for t in turn[::-1]], ("cherry", "amber")[k % 2]))
        turn = np.linspace(a + math.pi / 8, b + math.pi / 8, 9)
        cells.append(([ray(1, t) for t in turn] + [ray(0.62, t) for t in turn[::-1]], ("rose", "sky", "lime", "grape")[k % 4]))
    sugar(cells, frame)
    for side in (-0.018, 0.018):
        lift = lambda ring: [frame @ Vector((a, b, side)) for a, b in ring]
        for s in (0.24, 0.62, 0.985):
            piped(c, lift(circle(r * s, 56)), 0.017, closed=True)
        for k in range(8):
            t = k * math.tau / 8
            piped(c, lift([ray(0.24, t), ray(0.62, t)]), 0.015), piped(c, lift([ray(0.62, t + math.pi / 8), ray(1, t + math.pi / 8)]), 0.015)
    border(c, [(FRONT, a, z + b) for a, b in circle(r + 0.03, 80)], 0.088, IN_, closed=True)
    gumdrops(c, [(FRONT, a, z + b) for a, b in circle(r + 0.17, 22)], 0.092, IN_)


def gable(low=-0.3):
    top = lambda v: roof(v) + 0.2
    return [(-HALF - THICK, low), (HALF + THICK, low), (HALF + THICK, top(HALF + THICK)), (0, top(0)), (-HALF - THICK, top(HALF + THICK))]


def walls(c):
    slab = lambda outline, holes, x, thick, frame: plate(outline, thick, frame @ Matrix.Translation((0, 0, x)), c["ginger"], holes=holes, bevel=0.02, name="wall")
    slab(gable(), [arch(DOORWAY), *(arch(w) for w in WINDOWS), circle(ROSE["r"], 64, (0, ROSE["z"]))], FRONT + THICK / 2, THICK, STAND)
    slab(gable(), [oblong(-0.462, -0.29, 0.462, 2.105)], BACK - 0.05, 0.10, STAND)
    side = oblong(BACK - 0.05, -0.3, FRONT + 0.02, EAVES + 0.12)
    slab(side, [arch(SIDE)], HALF + THICK / 2, THICK, ALONG)
    slab(side, [oblong(OVEN["u"] - OVEN["half"], OVEN["sill"], OVEN["u"] + OVEN["half"], OVEN["spring"] + OVEN["rise"])], -HALF - THICK / 2, THICK, ALONG)
    long = math.hypot(HALF, RIDGE - EAVES) + 0.4
    for s in (-1, 1):
        lay = Matrix.Translation(((BACK + FRONT) / 2, s * HALF / 2, (EAVES + RIDGE) / 2)) @ Matrix.Rotation(-s * PITCH, 4, "X") @ Matrix.Translation((0, 0, 0.09))
        box((FRONT - BACK + 0.2, long, 0.18), (0, 0, 0), c["dark"], bevel=0.01, name="roof").matrix_world = lay
    span(-0.30, -0.7, -0.3, -0.05, 0.7, 2.4, c["liquorice"], bevel=0)["proxy"] = True
    collider(BACK - 0.3, -HALF, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, HALF)
    collider(BACK, -HALF - 0.3, FRONT, -HALF + 0.03), collider(BACK, HALF - 0.03, FRONT, HALF + 0.3)
    collider(FRONT - 0.03, -HALF, FRONT + THICK, -DOORWAY["half"]), collider(FRONT - 0.03, DOORWAY["half"], FRONT + THICK, HALF)


def floor(c):
    """Slabs of chocolate, dark and milk by turns, each with its raised rim."""
    size, ring = 0.52, lambda half, z: [(half, half, z), (-half, half, z), (-half, -half, z), (half, -half, z)]
    levels = [ring(0.499, -0.045), ring(0.499, -0.014), ring(0.480, 0.0), ring(0.405, 0.0), ring(0.375, -0.016), ring(0.0, -0.016)[:1]]
    points = [p for level in levels for p in level]
    faces = [(j * 4 + k, j * 4 + (k + 1) % 4, (j + 1) * 4 + (k + 1) % 4, (j + 1) * 4 + k) for j in range(4) for k in range(4)] + [(16, 17, 18, 19)]
    lots = {"milk": [], "darkchoc": []}
    across, along_ = round(2 * HALF / size) + 1, round((FRONT - BACK) / size) + 1
    for i in range(along_):
        for j in range(across):
            spot = Vector((BACK + (i + 0.5) * size, (j - across / 2 + 0.5) * size, rng.uniform(-0.0015, 0.0015)))
            lots["milk" if (i + j) % 2 else "darkchoc"].append(Matrix.Translation(spot) @ Matrix.Rotation(math.pi / 2 * rng.randrange(4), 4, "Z") @ Matrix.Diagonal((size, size, 1, 1)))
    for name, frames in lots.items():
        strewn("tiles", (points[:-1], faces), frames, c[name], 20, sewn=False)
    span(BACK - 0.13, -HALF - 0.1, -0.09, FRONT + THICK, HALF + 0.1, -0.046, c["darkchoc"], bevel=0, name="underfloor")
    span(FRONT - 0.01, -DOORWAY["half"], -0.05, FRONT + THICK + 0.05, DOORWAY["half"], 0.004, c["short"], bevel=0.008, name="threshold")
    span(-0.02, -0.462, -0.045, BACK + 0.01, 0.462, 0.003, c["short"], bevel=0.003, name="threshold")


def runner(c):
    """Sour belts from door to door, their ends curling a little."""
    (u0, u1), half = RUNNER["u"], RUNNER["half"]
    rows, uvs = [], []
    for j in range(161):
        t = j / 160
        lift = 0.020 * (max(0, 1 - t * 30) ** 2 + max(0, 1 - (1 - t) * 30) ** 2)
        for i in range(29):
            s = i / 28
            rows.append((u0 + (u1 - u0) * t + 0.012 * math.sin(math.floor(s * 6.999) * 2.4) * (1 if t in (0, 1) else 0), half - 2 * half * s, 0.013 + lift + 0.0025 * math.sin(s * 7 * math.tau - math.pi / 2) + 0.002 * noise.noise(Vector((s * 6, t * 22, 0)))))
            uvs.append((s, (u1 - u0) * t / 2.0))
    faces = [(j * 29 + i, (j + 1) * 29 + i, (j + 1) * 29 + i + 1, j * 29 + i + 1) for j in range(160) for i in range(28)]
    turned_to(mesh_object("runner", rows, faces, uvs, material("sourbelt", scan="sourbelt"), 80), UP)
    box((u1 - u0 - 0.02, 2 * half - 0.02, 0.008), ((u0 + u1) / 2, 0, 0.004), c["liquorice"], bevel=0.002)


def bays(wide=0.86):
    """Every stretch of wall with nothing big against it: a start, an end, and a way to put something at (along, up, out)."""
    o = OVEN
    runs = [
        (BACK, o["u"] - o["wide"] - 0.02, lambda s, z, d: (s, -HALF + d, z), LEFT_), (o["u"] + o["wide"] + 0.02, FRONT, lambda s, z, d: (s, -HALF + d, z), LEFT_),
        (BACK, FRONT, lambda s, z, d: (s, HALF - d, z), RIGHT_),
        (-HALF, -0.60, lambda s, z, d: (BACK + d, s, z), OUT_), (0.60, HALF, lambda s, z, d: (BACK + d, s, z), OUT_),
        (-HALF, -DOORWAY["half"] - 0.12, lambda s, z, d: (FRONT - d, s, z), IN_), (DOORWAY["half"] + 0.12, HALF, lambda s, z, d: (FRONT - d, s, z), IN_),
    ]
    return [(a, b, put, out, max(1, round((b - a) / wide))) for a, b, put, out in runs]


def wainscot(c):
    """Wafer to the height of a chair rail, between bars of chocolate."""
    top = 0.70

    def slab(put, s0, s1, z0, z1, deep, mat, bevel=0.006):
        p, q = Vector(put(s0, z0, -0.01)), Vector(put(s1, z1, deep))
        return span(min(p.x, q.x), min(p.y, q.y), z0, max(p.x, q.x), max(p.y, q.y), z1, mat, bevel=bevel)

    for a, b, put, out, count in bays():
        slab(put, a, b, 0.10, top - 0.03, 0.026, c["wafer"], 0.004)
        slab(put, a, b, 0.0, 0.13, 0.050, c["darkchoc"], 0.012), slab(put, a, b, top - 0.05, top + 0.02, 0.055, c["milk"], 0.014)
        wide = (b - a) / count
        for k in range(count + 1):
            s = min(max(a + k * wide, a + 0.035), b - 0.035)
            slab(put, s - 0.032, s + 0.032, 0.12, top - 0.04, 0.042, c["milk"], 0.010)
        border(c, [put(a + 0.03, top + 0.045, 0.012), put(b - 0.03, top + 0.045, 0.012)], 0.070, out)
        gumdrops(c, [put(a + (k + 0.5) * wide, 0.40, 0.024) for k in range(count)], 0.10, out)


def ornament(c, put, out, wide, high, k):
    """What a steady hand does with a bag of icing: a heart, two scrolls, and some dots."""
    line = lambda ring, r, closed=False: piped(c, [put(a, b, r * 0.4) for a, b in ring], r * 1.2, closed)
    size = min(wide * 0.40, high * 0.36)
    if k % 2 == 0:
        line(heart(size), 0.013, True), line(heart(size * 0.66), 0.008, True)
        gumdrops(c, [put(0, size * 0.03, 0)], 0.085, out, (SWEETS[(k * 3) % 7],))
        foot, crown = -size * 0.62, size * 0.66
    else:
        for i in range(6):
            t = i / 6 * math.tau + math.pi / 6
            petal = [(size * 0.42 * (0.18 + 0.82 * math.sin(math.pi * s)) * math.cos(t + 0.34 * math.sin(math.tau * s)) , size * 0.42 * (0.18 + 0.82 * math.sin(math.pi * s)) * math.sin(t + 0.34 * math.sin(math.tau * s))) for s in np.linspace(0.02, 0.98, 14)]
            line(petal, 0.010, True)
        gumdrops(c, [put(0, 0, 0)], 0.080, out, (SWEETS[(k * 3) % 7],))
        line(circle(size * 0.56, 40), 0.009, True)
        foot, crown = -size * 0.72, size * 0.72
    for s in (-1, 1):
        for way, z in ((1, crown), (-1, foot)):
            r = wide * 0.115
            turn = [(s * a, z + way * b) for a, b in curl((wide * 0.20, r * 0.55), r, math.pi, -1.35)]
            line([(s * 0.012, z - way * 0.02), *turn], 0.0095)
            tail = [(s * a, z + way * b) for a, b in curl((wide * 0.385, r * 0.15), r * 0.72, math.pi * 0.9, 1.2)]
            line(tail, 0.0085)
    dots = [(s * wide * x, z) for s in (-1, 1) for x, z in ((0.33, size * 0.16), (0.40, 0.0), (0.33, -size * 0.16))] + [(0, crown + wide * 0.13), (0, foot - wide * 0.13)]
    strewn("dots", PEARL, [upon(put(a, b, 0), out, 0.034) for a, b in dots], c["icing"], 70)


def decorations(c):
    """Icing on the walls, bay by bay, above the wafer."""
    low, high = 0.78, EAVES - 0.16
    n = 0
    for index, (a, b, put, out, count) in enumerate(bays()):
        wide = (b - a) / count
        for k in range(count):
            s = a + (k + 0.5) * wide
            n += 1
            if index == 1 and 4.1 < s < 6.6 or index == 2 and (abs(s - SIDE["v"]) < SIDE["half"] + 0.32 or abs(s - BED["u"]) < 1.25) or index == 4 and abs(s - WARDROBE["v"]) < WARDROBE["half"] + 0.25 or index in (5, 6) and abs(abs(s) - 2.4) < 1.15:
                continue
            ornament(c, lambda x, z, d, s=s: put(s + x, (low + high) / 2 + z, d), out, wide, high - low, n)
        border(c, [put(a + 0.05, EAVES - 0.05, 0.0), put(b - 0.05, EAVES - 0.05, 0.0)], 0.10, out - UP * 0.4) if index in (0, 1, 2) else None
    for s in (-1, 1):
        for u, out in ((FRONT, IN_), (BACK, OUT_)):
            slope = [(u, s * (HALF - 0.08), roof(HALF - 0.08) - 0.03), (u, s * 0.08, roof(0.08) - 0.03)]
            border(c, slope, 0.10, out)
            border(c, [(u, s * (HALF - 0.01), 0.76), (u, s * (HALF - 0.01), EAVES - 0.12)], 0.10, out - LEFT_ * s)
    for v in np.arange(-2.6, 2.61, 0.52):
        reach = roof(v) - 0.42
        for z in np.arange(2.62, reach, 0.44):
            if math.hypot(v, z - ROSE["z"]) > 0.1:
                strewn("dots", PEARL, [upon((BACK, v, z), OUT_, 0.05)], c["icing"], 70)
    for s in (-1, 1):
        for middle, r, start in (((1.55, 2.98), 0.33, 1.1), ((0.78, 3.50), 0.40, 1.2)):
            swirl = [(BACK + 0.006, s * a, z) for a, z in curl(middle, r, math.pi * start, -1.5, 40)]
            piped(c, swirl, 0.016)


def ceiling(c):
    """Peppermint rafters, a pretzel across every pair, and the slope between them criss-crossed with icing."""
    along_ = lambda s, v, d: Vector((0, s * v, roof(v))) - Vector((0, s * math.sin(PITCH), math.cos(PITCH))) * d
    stops = [BACK + 0.10, *TRUSSES, FRONT - 0.10]
    for u in TRUSSES:
        for s in (-1, 1):
            rod([Vector((u, 0, 0)) + along_(s, v, 0.055) for v in np.linspace(HALF - 0.06, 0.0, 12)], 0.085, c["mint"], pitch=0.62)
            rod([(u, s * (HALF - 0.075), z) for z in np.linspace(0.02, EAVES - 0.05, 12)], 0.085, c["mint"], pitch=0.62) if not (s < 0 and abs(u - OVEN["u"]) < OVEN["wide"]) else None
            collider(u - 0.09, s * (HALF - 0.17), u + 0.09, s * HALF)
            for k in range(7):
                a = k / 7 * math.tau
                strewn("dots", PEARL, [upon((u + 0.11 * math.cos(a), s * (HALF - 0.075) + 0.11 * math.sin(a), 0.0), UP, 0.075)], c["icing"], 70)
        salted(c, [(u, v, BEAM + 0.015 * math.sin(v * 2.1 + u)) for v in np.linspace(-HALF + 0.05, HALF - 0.05, 9)], 0.088, seed=round(u * 10), count=170)
        rod([(u, 0, z) for z in np.linspace(BEAM + 0.06, RIDGE - 0.16, 10)], 0.060, c["rosemint"], pitch=0.45)
        for v, r in ((0, 0.12), (HALF - 0.09, 0.13), (-HALF + 0.09, 0.13)):
            border(c, [(u + r * math.cos(a), v + r * math.sin(a), BEAM + (0.085 if v == 0 else 0.0)) for a in np.linspace(0, math.tau, 15)[:-1]], 0.075, lambda p, u=u, v=v: Vector((p.x - u, p.y - v, 0.02)), closed=True)
    rod([(u, 0, RIDGE - 0.10) for u in np.linspace(BACK + 0.02, FRONT - 0.02, 24)], 0.095, c["rosemint"], pitch=0.7)
    for s in (-1, 1):
        normal = -Vector((0, s * math.sin(PITCH), math.cos(PITCH)))
        for u0, u1 in zip(stops, stops[1:]):
            span_, lines = u1 - u0 - 0.34, []
            at = lambda a, b: Vector((u0 + 0.17 + a * span_, 0, 0)) + along_(s, 0.34 + (HALF - 0.62) * b, 0.004)
            across = max(2, round(span_ / 0.62))
            down = 5 if across > 2 else 6
            nodes = []
            for i in range(across + 1):
                for j in range(down + 1):
                    if (i + j) % 2 == 0:
                        nodes.append(at(i / across, j / down))
                        for di in (-1, 1):
                            if 0 <= i + di <= across and j < down:
                                lines.append([at(i / across, j / down), at((i + di) / across, (j + 1) / down)])
            for a, b in lines:
                piped(c, [a, (a + b) / 2, b], 0.0115)
            gumdrops(c, nodes, 0.072, normal, pearls=True)


def entrance(c):
    """Both doors from inside: an icing arch about the hotel's, and shells about the garden's."""
    ring = [(0.50, 0.0), (0.50, 2.14), (-0.50, 2.14), (-0.50, 0.0)]
    border(c, [(BACK, a, max(b, 0.03)) for a, b in ring], 0.095, OUT_)
    gumdrops(c, [(BACK, s * 0.66, z) for z in np.arange(0.95, 2.2, 0.24) for s in (-1, 1)], 0.10, OUT_)
    script(str(NUMBERS["gingerbread"]), Matrix.Translation((BACK + 0.012, 0, 2.42)) @ STAND, 0.26, c["icing"], 0.012, "Georgia Bold.ttf")
    ring = arch(DOORWAY, grow=0.03)
    ring = ring[1:] + ring[:1]
    border(c, [(FRONT, a, max(b, 0.03)) for a, b in ring], 0.095, IN_)
    gumdrops(c, [(FRONT, a, b) for a, b in arch(DOORWAY, 12, 0.17)[2:]], 0.095, IN_)


def inner_leaf(c):
    """The house's side of the hotel's door: one tall biscuit, docked with holes like any other."""
    parts = [plate(rounded(0.91, 2.09, 0.03, centre=(0, 1.049)), 0.034, Matrix.Translation((-0.024, 0, 0)) @ STAND, c["short"], bevel=0.008)]
    holes = [(-0.0066, a, b) for a in np.linspace(-0.26, 0.26, 4) for b in np.linspace(0.30, 1.80, 9)]
    parts.append(strewn("docks", turned([(0.011, 0.0), (0.0, 0.0006)], 10), [upon(p, OUT_) for p in holes], c["dark"], 30, sewn=False))
    ring = [(-0.40, 0.08), (0.40, 0.08), (0.40, 2.02), (-0.40, 2.02)]
    parts.append(border(c, [(-0.008, a, b) for a, b in ring], 0.050, OUT_, closed=True))
    parts.append(sphere(0.034, (0.026, 0.375, 1.03), c["boiled"]["cherry"], segments=28))
    parts.append(cylinder(0.014, 0.04, (0.0, 0.375, 1.03), c["icing"], rot=(0, 90, 0), segments=16))
    return join_leaf(parts, "door_112_inner", (0, -0.455, 0))


def garden_door(c):
    """A round-headed slab of gingerbread with a sugar heart in it, hung on its left side."""
    u, half = FRONT + 0.10, DOORWAY["half"] - 0.012
    inner = {"v": 0.0, "half": half, "low": 0.012, "spring": DOORWAY["spring"], "rise": DOORWAY["rise"] - 0.012}
    eye = [(a, b + 1.45) for a, b in heart(0.52)]
    frame = Matrix.Translation((u, 0, 0)) @ STAND
    parts = [plate(arch(inner), 0.07, frame, c["dark"], holes=[eye], bevel=0.016, name="leaf")]
    parts += sugar([(eye, "cherry")], frame)
    for side in (-1, 1):
        face, out = u + side * 0.035, Vector((side, 0, 0))
        parts.append(border(c, [(face, a, b) for a, b in [(a * 1.12, 1.45 + (b - 1.45) * 1.12) for a, b in eye[::2]]], 0.055, out, closed=True))
        parts.append(piped(c, [(face, a, b) for a, b in arch({**inner, "half": half - 0.075, "low": 0.09, "rise": inner["rise"] - 0.075})], 0.012, closed=True))
        for s in (-1, 1):
            parts.append(piped(c, [(face, a, b) for a, b in curl((s * 0.20, 0.62), 0.17, math.pi / 2, s * 1.5, 30)], 0.011))
            parts.append(piped(c, [(face, a, b) for a, b in curl((s * 0.20, 0.30), 0.12, -math.pi / 2, -s * 1.4, 26)], 0.010))
        parts.append(strewn("dots", PEARL, [upon((face, a, b), out, 0.040) for a, b in ((0, 0.92), (0, 0.80), (0, 0.46), (0, 0.18), (-0.40, 0.46), (0.40, 0.46))], c["icing"], 70))
        parts.append(sphere(0.042, (face + side * 0.055, -half + 0.13, 1.02), c["boiled"]["lemon"], segments=28))
        parts.append(cylinder(0.016, 0.05, (face + side * 0.022, -half + 0.13, 1.02), c["icing"], rot=(0, 90, 0), segments=16))
    return join_leaf(parts, "door_garden", (u, half, 0))


def bricks(c, rows, put, wide, tall, deep, seed, skip=lambda s, z: False):
    """Biscuits laid in courses. `rows` are (start, end, height); `put` turns (along, up) into a frame facing out."""
    dice, lots = random.Random(seed), {"dark": [], "ginger": []}
    w, h = wide / 2 - 0.007, tall / 2 - 0.007
    ring = lambda g, z: [(w - g, h - g, z), (-w + g, h - g, z), (-w + g, -h + g, z), (w - g, -h + g, z)]
    levels = [ring(0, 0), ring(0, deep * 0.62), ring(0.007, deep * 0.90), ring(0.017, deep)]
    points = [p for level in levels for p in level]
    faces = [(j * 4 + k, j * 4 + (k + 1) % 4, (j + 1) * 4 + (k + 1) % 4, (j + 1) * 4 + k) for j in range(3) for k in range(4)] + [(12, 13, 14, 15)]
    for j, (a, b, z) in enumerate(rows):
        s = a - (wide / 2 if j % 2 else 0)
        while s < b - 0.02:
            lo, hi = max(s, a), min(s + wide, b)
            if hi - lo > 0.05 and not skip((lo + hi) / 2, z):
                squeeze = Matrix.Diagonal(((hi - lo) / wide, 1, dice.uniform(0.82, 1.1), 1))
                lots["dark" if dice.random() < 0.55 else "ginger"].append(put((lo + hi) / 2, z) @ Matrix.Rotation(dice.uniform(-0.012, 0.012), 4, "Z") @ squeeze)
            s += wide
    for name, frames in lots.items():
        if frames:
            strewn("bricks", (points, faces), frames, c[name], 40, sewn=False)


def oven(c):
    """The oven everything came out of: biscuit bricks in icing mortar, a round-headed mouth, cinnamon to burn, and a chimney."""
    o, back = OVEN, -HALF
    u, wide, face = o["u"], o["wide"], o["face"]
    mouth = {"v": u, "half": o["half"], "low": o["sill"], "spring": o["spring"], "rise": o["rise"]}
    store = {"v": u, "half": 0.52, "low": 0.10, "spring": 0.34, "rise": 0.24}
    body = [(u - wide, 0), (u + wide, 0), (u + wide, 1.92), (u - wide, 1.92)]
    plate(body, 0.10, Matrix.Translation((0, face - 0.05, 0)) @ ALONG, c["icing"], holes=[arch(mouth), arch(store)], bevel=0, name="breast")
    for s in (-1, 1):
        a, b = sorted((u + s * wide, u + s * (wide - 0.10)))
        span(a, back - 0.02, 0, b, face - 0.05, 1.92, c["icing"], bevel=0)
    high = 0.118
    levels = [0.065 + high * k for k in range(16)]
    hollow = lambda s, z: any(abs(s - u) < (m["half"] + 0.14) * (1 if z < m["spring"] else math.sqrt(max(0, 1 - ((z - m["spring"]) / (m["rise"] + 0.14)) ** 2))) and m["low"] - 0.04 < z < m["spring"] + m["rise"] + 0.14 for m in (mouth, store))
    turn = Matrix.Rotation(math.pi / 2, 4, "X")
    bricks(c, [(u - wide, u + wide, z) for z in levels], lambda s, z: Matrix.Translation((s, face, z)) @ Matrix.Rotation(math.pi, 4, "Z") @ turn, 0.24, high, 0.030, 3, hollow)
    for s in (-1, 1):
        bricks(c, [(back, face, z) for z in levels], lambda q, z, s=s: Matrix.Translation((u + s * wide, q, z)) @ Matrix.Rotation(math.pi / 2 * s, 4, "Z") @ turn, 0.24, high, 0.030, 5 + s)
    for m, count in ((mouth, 11), (store, 11)):
        crown = [(m["v"] + (m["half"] + 0.072) * math.cos(t), face + 0.004, m["spring"] + (m["rise"] + 0.072) * math.sin(t)) for t in np.linspace(0, math.pi, 121)]
        steps = spaced(crown, 0.002)
        for k in range(count):
            at, way = steps[round((k + 0.5) / count * (len(steps) - 1))]
            box((0.135, 0.075, 0.002 * len(steps) / count - 0.012), at, c["dark" if k % 2 else "ginger"], rot=(0, -math.degrees(math.atan2(-way.x, way.z)), 0), bevel=0.014, segments=3)
        for s in (-1, 1):
            for z in np.arange(m["low"] + 0.05, m["spring"] - 0.02, 0.125):
                box((0.135, 0.075, 0.112), (m["v"] + s * (m["half"] + 0.072), face + 0.004, z), c["ginger"], bevel=0.014, segments=3)
    dice = random.Random(6)
    soot = material("ovensoot", (0.050, 0.022, 0.012), 0.95)
    for m, deep, name in ((mouth, 0.80, "throat"), (store, 0.55, "store")):
        ring = arch(m, 20)
        rows = [[(a, q, b) for a, b in ring + ring[:1]] for q in (face - 0.02, face - deep)]
        shell_ = surface(name, rows, soot, 30)
        bm = bmesh.new()
        bm.from_mesh(shell_.data)
        middle = Vector((m["v"], face - deep / 2, m["spring"]))
        for f in bm.faces:
            if f.normal.dot(middle - f.calc_center_median()) < 0:
                f.normal_flip()
        bm.to_mesh(shell_.data), bm.free()
        turned_to(plate(ring, 0.01, Matrix.Translation((0, face - deep, 0)) @ ALONG, soot, bevel=0, name=name), LEFT_)
    coal = turned([(0.5, 0.0), (0.56, 0.25), (0.42, 0.55), (0.0, 0.66)], 7)
    strewn("coals", coal, [upon((u + dice.uniform(-0.34, 0.34), face - dice.uniform(0.50, 0.77), 0.79), (dice.uniform(-0.4, 0.4), dice.uniform(-0.4, 0.4), 1), [dice.uniform(0.05, 0.10) for _ in range(3)]) for _ in range(70)], material("ovencoals", (0.6, 0.12, 0.02), 0.9, glow=(1.0, 0.20, 0.03), power=1.6), 20, sewn=False)
    span(u - wide - 0.05, back, 1.92, u + wide + 0.05, face + 0.10, 1.985, c["short"], bevel=0.02)
    drips(c, [(u - wide - 0.03, face + 0.094, 1.985), (u + wide + 0.03, face + 0.094, 1.985)], LEFT_, 0.15, 0.034, seed=9, pitch=0.12)
    for s in (-1, 1):
        drips(c, [(u + s * (wide + 0.044), back + 0.1, 1.985), (u + s * (wide + 0.044), face + 0.08, 1.985)], OUT_ * s, 0.12, 0.030, seed=12 + s, pitch=0.12)
    span(u - wide - 0.03, back, 1.978, u + wide + 0.03, face + 0.085, 1.997, c["icing"], bevel=0.008)
    flue = lambda grow: [(u - 0.62 - grow, 1.99), (u + 0.62 + grow, 1.99), (u + 0.46 + grow, 2.42), (u + 0.46 + grow, 3.3), (u - 0.46 - grow, 3.3), (u - 0.46 - grow, 2.42)]
    plate(flue(-0.03), 0.62, Matrix.Translation((0, back + 0.30, 0)) @ ALONG, c["icing"], bevel=0, name="flue")
    half_at = lambda z: 0.62 - 0.16 * min(max((z - 1.99) / 0.43, 0), 1)
    levels = [2.055 + high * k for k in range(11)]
    bricks(c, [(u - half_at(z), u + half_at(z), z) for z in levels], lambda s, z: Matrix.Translation((s, back + 0.61, z)) @ Matrix.Rotation(math.pi, 4, "Z") @ turn, 0.24, high, 0.030, 17)
    for s in (-1, 1):
        bricks(c, [(back, back + 0.61, z) for z in levels], lambda q, z, s=s: Matrix.Translation((u + s * (half_at(z) - 0.03), q, z)) @ Matrix.Rotation(math.pi / 2 * s, 4, "Z") @ turn, 0.24, high, 0.030, 19 + s)
    logs = [(x, z) for j, z in enumerate((0.155, 0.255, 0.350, 0.440)) for x in np.arange(-0.44 + 0.055 * (j % 2), 0.45, 0.112) if abs(x) < 0.46 * math.sqrt(max(0.02, 1 - (max(z - 0.34, 0) / 0.24) ** 2)) - 0.03]
    for x, z in logs:
        quill(c, (u + x, face - 0.27 + dice.uniform(-0.05, 0.02), z), (dice.uniform(-0.04, 0.04), 1, dice.uniform(-0.03, 0.03)), 0.44, 0.052)
    collider(u - wide - 0.03, back, u + wide + 0.03, face + 0.08)


def plaque(c):
    """What the witch says to whoever is eating her house."""
    u, z, v = OVEN["u"], 2.78, -HALF + 0.645
    lay = Matrix.Translation((u, v, z)) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    wide, tall = 1.10, 0.56
    edge = [(math.cos(t) * wide / 2 * (1 + 0.035 * math.cos(16 * t)), math.sin(t) * tall / 2 * (1 + 0.05 * math.cos(16 * t))) for t in np.linspace(0, math.tau, 129)[:-1]]
    plate(edge, 0.05, lay, c["short"], bevel=0.014, name="plaque")
    face = lay @ Matrix.Translation((0, 0, 0.027))
    for text, y, tall_ in (("Nibble, nibble,", 0.125, 0.115), ("little mouse, who is", 0.0, 0.105), ("nibbling at my house?", -0.12, 0.105)):
        script(text, face @ Matrix.Translation((0, y, 0)), tall_, c["icing"], 0.0042)
    piped(c, [face @ Vector((0.93 * a, 0.90 * b, 0.0)) for a, b in edge[::3]], 0.008, closed=True)


def oven_door(c):
    """Iron, or liquorice, with a pane to see how they are coming along. Hung on its left side as you face it."""
    o = OVEN
    u, v = o["u"], o["face"] + 0.075
    shape = {"v": u, "half": o["half"] + 0.03, "low": o["sill"] - 0.02, "spring": o["spring"], "rise": o["rise"] + 0.03}
    eye = {"v": u, "half": 0.19, "low": 0.965, "spring": 1.055, "rise": 0.15}
    parts = [plate(arch(shape), 0.034, Matrix.Translation((0, v, 0)) @ ALONG, c["liquorice"], holes=[arch(eye)], bevel=0.007, name="oven_leaf")]
    parts += sugar([(arch(eye), "amber")], Matrix.Translation((0, v, 0)) @ ALONG, 0.01)
    front = v + 0.018
    parts.append(tube([(a, front, b) for a, b in arch(eye, grow=0.014)], 0.010, c["liquorice"], closed=True, resolution=2, smooth_path=False))
    parts.append(studs([(a, front, b) for a, b in arch({**shape, "half": shape["half"] - 0.035, "low": shape["low"] + 0.035, "rise": shape["rise"] - 0.035}, 14)], (0, 1, 0), 0.011, c["liquorice"]))
    for z in (0.90, 1.13):
        parts.append(span(u - o["half"] - 0.02, front - 0.002, z - 0.016, u - 0.23, front + 0.008, z + 0.016, c["liquorice"], bevel=0.003))
    parts.append(rod([(u + 0.33, front + 0.045, z) for z in np.linspace(0.90, 1.12, 5)], 0.016, c["mint"], pitch=0.12))
    for z in (0.915, 1.105):
        parts.append(cylinder(0.008, 0.05, (u + 0.33, front + 0.02, z), c["liquorice"], rot=(90, 0, 0), segments=10))
    return join_leaf(parts, "door_oven", (u - o["half"] - 0.03, v, 0))


def glows():
    """The sun and an open sky outside, the fire in the oven, and lanterns."""
    o = OVEN
    lamp("POINT", (o["u"], o["face"] - 0.50, 1.02), 26, EMBER, 0, size=0.10)
    lamp("AREA", (o["u"], o["face"] + 0.10, 1.04), 60, EMBER, 2, size=0.7, size_y=0.5, rot=(90, 0, 0))
    for u, v, z in CHANDELIERS:
        lamp("POINT", (u, v, z - 0.45), 50, HONEY, 1, size=0.22)
    for s in (-1, 1):
        lamp("POINT", (BED["u"] + s * 1.30, 3.52, 1.02), 17, HONEY, 1, size=0.10)
    world = bpy.data.worlds.new("sky_window")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    spot, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(spot.outputs["Generated"], split.inputs[0]), links.new(split.outputs["Z"], ramp.inputs[0]), links.new(ramp.outputs[0], nodes["Background"].inputs["Color"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (1.0, 0.70, 0.50, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.75, (0.36, 0.50, 0.86, 1)
    nodes["Background"].inputs["Strength"].default_value = 1.0
    dark = bpy.data.worlds.new("dark")
    dark.use_nodes = True
    dark.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    bpy.context.scene.world = world
    sun = light("SUN", (0, 0, 0), 9.0, (1.0, 0.76, 0.50), group="window", size=0.012)
    sun.matrix_world = SUN.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.scene.cycles.transparent_max_bounces = 32


def shell(c):
    walls(c), floor(c), runner(c), wainscot(c), decorations(c), ceiling(c), entrance(c), oven(c), plaque(c), rose(c)
    spots = ("amber", "rose", "lemon", "amber", "lime", "sky", "cherry", "amber", "rose", "lemon", "amber")
    window(c, WINDOWS[0], STAND, spots, FRONT, FRONT + THICK, 0.16)
    window(c, WINDOWS[1], STAND, spots[::-1], FRONT, FRONT + THICK, 0.16)
    window(c, SIDE, ALONG, ("lemon", "sky", "rose", "amber"), HALF, HALF + THICK, 0.14)
    glows()
