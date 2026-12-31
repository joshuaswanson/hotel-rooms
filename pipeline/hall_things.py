"""What stands on the floors of the impossible house: a bed, a draughtsman's table, a game of chess on the ceiling and trees that grow sideways."""

import math
import random

from hall_plan import *
from hall_shell import furnish_at
from hall_solids import band, cubes, figure, impossible, knot, linked_rings, patterned, regular, star
from kit import *

rng = random.Random(12)
facts = {"flames": [], "stars": []}
DOOR_EYE = (0.25, 0.0, 1.64)
#: Where the wall stands behind whatever is modelled against one.
WALL = 12.0


def note(kind, spot):
    facts[kind].append(Vector(spot))


def paints():
    return {
        "walnut": material("hallwalnut", scan="hallwalnut", tile=1.1, mapping="grain"),
        "ebony": material("ebony", (0.028, 0.024, 0.022), 0.32, coat=0.4),
        "holly": material("holly", (0.68, 0.58, 0.41), 0.42, coat=0.3),
        "papercloth": material("papercloth", (0.74, 0.70, 0.62), 0.92),
        "inkcloth": material("inkcloth", (0.035, 0.035, 0.042), 0.92),
        "linen": material("halllinen", (0.80, 0.77, 0.71), 0.94),
        "rust": material("rustwool", (0.36, 0.105, 0.045), 0.95),
        "ochre": material("ochrecloth", (0.50, 0.29, 0.075), 0.95),
        "paper": material("printpaper", (0.80, 0.755, 0.65), 0.85),
        "ink": material("printink", (0.025, 0.024, 0.026), 0.6),
        "quilt": material("quiltcloth", image="tileswan_diff", rough=0.93),
        "marquetry": material("marquetry", scan="marquetry", bump=0.25),
        "drawing": material("drawnlizards", image="drawnlizard_diff", rough=0.9),
        "parchment": material("lampskin", (0.9, 0.72, 0.45), 0.7, glow=(1.0, 0.60, 0.26), power=5.0),
        "clay": material("hallclay", scan="limestone", tile=1.0),
        "soil": material("pottingsoil", (0.05, 0.032, 0.02), 1.0),
        "bark": material("treebark", scan="bark_willow", tile=0.5),
        "wax": material("candlewax", (0.86, 0.80, 0.66), 0.5),
    }


def star_lamp(at, c, p, radius=0.2, stem=0.24):
    x, y, z = at
    lathe([(0, 0.02), (0.085, 0.02), (0.09, 0.012), (0.09, 0.0)], at, c["brass"], name="lampfoot")
    cylinder(0.008, stem, (x, y, z + 0.02 + stem / 2), c["brass"], name="lampstem")
    centre = (x, y, z + 0.02 + stem + radius * 0.97)
    star(centre, radius, p["parchment"], c["brass"])
    light("POINT", (x, y, z + stem + radius * 2 + 0.12), 16, (1.0, 0.62, 0.30), size=0.12)
    light("POINT", (x - 0.28, y, z + stem + radius), 14, (1.0, 0.62, 0.30), size=0.12)
    note("stars", centre)


def bed(c, p):
    head, foot, half, top = 11.90, 9.80, 0.94, 0.55
    span(foot + 0.02, -half - 0.05, 0.12, head, half + 0.05, 0.33, p["walnut"], bevel=0.014)
    for u in (foot + 0.16, head - 0.16):
        for v in (-half + 0.08, half - 0.08):
            span(u - 0.05, v - 0.05, 0, u + 0.05, v + 0.05, 0.13, p["ebony"], bevel=0.008)
    cushion((head - foot - 0.12, 2 * half, 0.25), ((head + foot) / 2, 0, 0.325 + 0.115), p["linen"], puff=0.12, wrinkle=0.003, name="mattress")
    outline = arch_board(half + 0.12, 0.98)
    plate(outline, 0.05, Matrix(((0, 0, 1, head + 0.045), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), p["walnut"], bevel=0.012, name="headboard")


    marquetry(head + 0.018, p)

    drop, low, high = 0.36, foot - 0.02, 10.92
    around = 0.07

    def over(a, b, lift):
        wave = 0.006 * noise.noise(Vector((a * 4, b * 4, 1.0))) + 0.004 * noise.noise(Vector((a * 11, b * 9, 5.0)))
        side = math.copysign(1, a)
        flat, quarter = half + 0.012 - around, around * math.pi / 2
        past = abs(a) - flat
        height, h = top + 0.018, lift + wave
        if past <= 0:
            return Vector((b, a, height + h))
        if past < quarter:
            angle = past / around
            return Vector((b, side * (flat + (around + h) * math.sin(angle)), height - around + (around + h) * math.cos(angle)))
        hang = past - quarter
        return Vector((b, side * (flat + around + h + 0.012 * hang / drop * (1 + math.sin(b * 9 + side)) ), height - around - hang))

    reach = half + 0.012 - around + around * math.pi / 2 + drop - around
    patterned((-reach, low), (reach, high), lambda a, b: over(a, b, 0.0), p["quilt"], "tileswan", 0.62, "birdquilt", grid=0.03, over=True)
    hem = lambda b, thick: tube([over(-reach + 2 * reach * k / 90, b, 0.0) for k in range(91)], thick, p["inkcloth"], name="hem", smooth_path=False)
    hem(low, 0.011)
    for side in (-1, 1):
        tube([over(side * reach, low + (high - low) * k / 40, 0) for k in range(41)], 0.009, p["inkcloth"], name="hem", smooth_path=False)
    fold(high, over, reach, p)
    for v in (-0.46, 0.46):
        pillow((0.50, 0.76, 0.17), (11.60, v, top + 0.085), p["linen"], rot=(0, -12, 0), seed=int(v * 10) + 8, under=0.42)
        pillow((0.46, 0.70, 0.17), (11.70, v * 0.99, top + 0.235), p["linen"], rot=(0, -42, 0), seed=int(v * 10) + 15, under=0.42)
    pillow((0.40, 0.40, 0.15), (11.37, 0.02, top + 0.215), p["rust"], rot=(0, -48, 0), seed=3, piped=True)
    collider(foot - 0.03, -half - 0.08, WALL, half + 0.08)


def arch_board(half, spring):
    rise = 0.42
    return [(-half, 0.06), (half, 0.06)] + [(half * math.cos(a * math.pi / 40), spring + rise * math.sin(a * math.pi / 40)) for a in range(41)]


def marquetry(u, p):
    """Birds of ebony and holly let into the headboard, inside a brass line."""
    low, high, half = 0.66, 1.22, 0.78
    patterned((-half, low), (half, high), lambda a, b: (u, -a, b), p["marquetry"], "marquetry", 0.42, "headbirds")
    tube([(u, v, z) for v, z in ((-half, low), (half, low), (half, high), (-half, high))], 0.006, bpy.data.materials["hallbrass"], closed=True, name="headline", smooth_path=False)


def leaf(c, p):
    """The hall's side of the hotel's door: a walnut frame around one flight of birds."""
    from corridor_door import join_leaf

    parts = [span(0.0, -0.455, 0.004, 0.018, 0.455, 2.095, p["walnut"], bevel=0.002)]
    for v0, v1, z0, z1 in ((-0.455, -0.345, 0.004, 2.095), (0.345, 0.455, 0.004, 2.095), (-0.345, 0.345, 0.004, 0.17), (-0.345, 0.345, 1.985, 2.095)):
        parts.append(span(0.016, v0 + 0.0005, z0, 0.036, v1 - 0.0005, z1, p["walnut"], bevel=0.004))
    parts.append(patterned((-0.34, 0.176), (0.34, 1.98), lambda a, b: (0.0215, a, b), p["marquetry"], "marquetry", 0.55, "leafbirds"))
    parts.append(tube([(0.0225, v, z) for v, z in ((-0.34, 0.176), (0.34, 0.176), (0.34, 1.98), (-0.34, 1.98))], 0.005, c["brass"], closed=True, name="leafline", smooth_path=False))
    parts += [cylinder(0.026, 0.008, (0.040, 0.40, 1.04), c["brass"], rot=(0, 90, 0), segments=28), cylinder(0.01, 0.05, (0.062, 0.40, 1.04), c["brass"], rot=(0, 90, 0), segments=18)]
    parts.append(tube([(0.084, 0.408, 1.04), (0.088, 0.36, 1.043), (0.086, 0.31, 1.036), (0.08, 0.285, 1.03)], 0.0105, c["brass"], name="lever"))
    return join_leaf(parts, "door_102_inner", (0, -0.455, 0))


def fold(at, over, reach, p):
    """The sheet turned back over the edge of the quilt."""
    rows, columns = 14, 90
    vertices, faces, uvs = [], [], []
    for j in range(rows + 1):
        for i in range(columns + 1):
            a, t = -reach + 2 * reach * i / columns, j / rows
            b = at - 0.17 + 0.25 * t
            lift = 0.022 + 0.004 * noise.noise(Vector((a * 7, b * 9, 2.0)))
            if t < 0.12:
                lift *= (t / 0.12) ** 0.5
            vertices.append(over(a, b, lift * (1 if t < 0.75 else 1 - 0.8 * (t - 0.75) / 0.25))), uvs.append((a, b))
    for j in range(rows):
        for i in range(columns):
            k = j * (columns + 1) + i
            faces.append((k, k + 1, k + columns + 2, k + columns + 1))
    sheet_ = mesh_object("turnedsheet", vertices, faces, uvs, p["linen"])
    sheet_.modifiers.new("thick", "SOLIDIFY").thickness = 0.004


def nightstand(v, c, p):
    u = 11.6
    lathe([(0, 0.0), (0.17, 0.0), (0.175, 0.012), (0.17, 0.024), (0.05, 0.04), (0.032, 0.09), (0.045, 0.2), (0.032, 0.32), (0.06, 0.47), (0.2, 0.5), (0.255, 0.51), (0.262, 0.525), (0.255, 0.54), (0, 0.54)], (u, v, 0), p["walnut"], segments=64, name="nightstand")
    collider(u - 0.25, v - 0.25, u + 0.25, v + 0.25)
    return (u, v, 0.54)


def bedroom(c, p):
    bed(c, p)
    left, right = nightstand(1.42, c, p), nightstand(-1.42, c, p)
    star_lamp(left, c, p, radius=0.17, stem=0.14)
    u, v, z = right
    lathe([(0, 0.03), (0.05, 0.034), (0.062, 0.028), (0.088, 0.012), (0.088, 0.0)], (u, v, z), p["ebony"], name="ballstand")
    facts["ball"] = Vector((u, v, z + 0.03 + 0.148))
    facts["ballsize"] = 0.15



def flat_figure(outline, at, turn, thick, mat, name):
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    return plate(outline, thick, frame @ Matrix.Translation((0, 0, thick / 2)), mat, bevel=0, name=name)


def flat_plate(outline, at, turn, thick, mat, name):
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    return plate(outline, thick, frame @ Matrix.Translation((0, 0, thick / 2)), mat, bevel=0.0008, name=name)


PAPER = (10.02, -0.56)
LITTLE = 0.074


def still_life(top, c, p):
    """The drawing the lizards crawl out of, and what they climb over on the way back into it."""
    u, v = PAPER
    wide, tall = 0.60, 0.42
    flat_plate([(-wide / 2, -tall / 2), (wide / 2, -tall / 2), (wide / 2, tall / 2), (-wide / 2, tall / 2)], (u, v, top), 90, 0.003, p["paper"], "sketchbook")
    patterned((-wide / 2 + 0.03, -tall / 2 + 0.03), (wide / 2 - 0.03, tall / 2 - 0.03), lambda a, b: (u - b, v + a, top + 0.0034), p["drawing"], "drawnlizard", LITTLE / 0.30, "drawing")
    shut = lambda at, size, turn, cloth: closed_book(at, size, turn, cloth, p)
    shut((10.22, -0.06, top), (0.25, 0.18, 0.042), 82, p["rust"])
    shut((10.235, -0.05, top + 0.042), (0.22, 0.155, 0.03), 74, p["inkcloth"])
    regular("dodecahedron", 0.075, (10.17, 0.36, top), p["holly"], turn=0.4)
    square = [(0, 0), (0.30, 0), (0, 0.17)]
    hole = [(0.035, 0.03), (0.17, 0.03), (0.035, 0.107)]
    run = Vector((10.185, 0.31, top + 0.118)) - Vector((10.215, 0.045, top + 0.073))
    lean = Matrix.Translation((10.17, 0.03, top + 0.076)) @ run.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Translation((0, -0.05, 0))
    plate(square, 0.003, lean, material("setsquare", (0.62, 0.42, 0.16), 0.3, coat=0.4), holes=[hole], bevel=0.0008, name="setsquare")
    lathe([(0, 0.0), (0.045, 0.0), (0.05, 0.008), (0.036, 0.018), (0.034, 0.028), (0.052, 0.045), (0.058, 0.09), (0.062, 0.094), (0.058, 0.097), (0.052, 0.092), (0.046, 0.05), (0, 0.04)], (9.90, 0.40, top), c["brass"], segments=48, name="mortar")
    for k in range(9):
        a = k * 2.4
        tube([(9.90 + 0.012 * math.cos(a), 0.40 + 0.012 * math.sin(a), top + 0.05), (9.90 + 0.043 * math.cos(a), 0.40 + 0.043 * math.sin(a), top + 0.135)], 0.0022, p["holly"], smooth_path=False, name="match"), sphere(0.0034, (9.90 + 0.043 * math.cos(a), 0.40 + 0.043 * math.sin(a), top + 0.136), p["rust"], segments=10)
    lathe([(0, 0), (0.026, 0), (0.026, 0.11), (0.0245, 0.11), (0.0245, 0.006), (0, 0.006)], (9.72, 0.72, top), c["brass"], name="pencup")
    for k, mat in enumerate((p["ochre"], p["rust"], p["ebony"])):
        a = 1.1 + k * 2.1
        tube([(9.72 - 0.012 * math.cos(a), 0.72 - 0.012 * math.sin(a), top + 0.01), (9.72 + 0.032 * math.cos(a), 0.72 + 0.032 * math.sin(a), top + 0.18)], 0.0036, mat, smooth_path=False, name="pencil")
    tube([(9.80, -0.18, top + 0.004), (9.70, -0.05, top + 0.004)], 0.0038, p["ochre"], smooth_path=False, name="pencil")
    facts["crawl"] = [Vector(q) for q in (
        (10.20, -0.36, top + 0.003), (10.235, -0.24, top + 0.004), (10.235, -0.165, top + 0.02), (10.235, -0.125, top + 0.055), (10.232, -0.08, top + 0.074), (10.22, 0.02, top + 0.075),
        (10.205, 0.10, top + 0.086), (10.19, 0.22, top + 0.105), (10.18, 0.31, top + 0.121), (10.17, 0.36, top + 0.122), (10.15, 0.415, top + 0.112), (10.125, 0.45, top + 0.06), (10.095, 0.49, top + 0.012), (10.04, 0.53, top + 0.002),
        (9.94, 0.53, top + 0.002), (9.80, 0.46, top + 0.002), (9.745, 0.32, top + 0.002), (9.76, 0.12, top + 0.002), (9.80, -0.08, top + 0.002), (9.83, -0.24, top + 0.002), (9.86, -0.33, top + 0.003))]
    facts["paper"] = [Vector((u, v, top + 0.0036)), Vector((u, v + 1, top + 0.0036)), Vector((u - 1, v, top + 0.0036))]


def closed_book(at, size, turn, cloth, p):
    wide, deep, thick = size
    frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for z, mat, inset in ((0.0015, cloth, 0), (thick - 0.0015, cloth, 0)):
        box((wide, deep, 0.003), (0, 0, 0), mat, bevel=0.0008).matrix_world = frame @ Matrix.Translation((0, 0, z))
    box((wide - 0.012, deep - 0.010, thick - 0.0062), (0, 0, 0), p["paper"], bevel=0).matrix_world = frame @ Matrix.Translation((0, 0.003, thick / 2))
    box((wide, 0.003, thick), (0, 0, 0), cloth, bevel=0.0012).matrix_world = frame @ Matrix.Translation((0, -deep / 2 + 0.0015, thick / 2))


def studio(c, p):
    u0, u1, half, top = 9.55, 10.5, 0.98, 0.78
    span(u0, -half, top - 0.045, u1, half, top, p["walnut"], bevel=0.008)
    for v in (-half + 0.2, half - 0.2):
        for u in (u0 + 0.12, u1 - 0.12):
            span(u - 0.035, v - 0.035, 0, u + 0.035, v + 0.035, top - 0.044, p["walnut"], bevel=0.006)
        span(u0 + 0.06, v - 0.022, 0.1, u1 - 0.06, v + 0.022, 0.17, p["walnut"], bevel=0.006)
        span(u0 + 0.06, v - 0.03, top - 0.14, u1 - 0.06, v + 0.03, top - 0.044, p["walnut"], bevel=0.006)
    span((u0 + u1) / 2 - 0.022, -half + 0.2, 0.1, (u0 + u1) / 2 + 0.022, half - 0.2, 0.17, p["walnut"], bevel=0.006)
    collider(u0, -half, u1, half)
    still_life(top, c, p)
    star_lamp((10.32, 0.80, top), c, p, radius=0.13, stem=0.16)
    scanned("gallinera_chair", (9.33, 0.05, 0), (0, 0, 90 - 180))
    collider(9.02, -0.26, 9.55, 0.36)

    span(11.48, -1.0, 0.06, 11.94, 1.0, 0.80, p["walnut"], bevel=0.006)
    span(11.46, -1.03, 0.80, 11.95, 1.03, 0.83, p["ebony"], bevel=0.006)
    span(11.52, -0.96, 0.0, 11.92, 0.96, 0.07, p["ebony"], bevel=0.0)
    for k in range(6):
        z = 0.10 + 0.115 * k
        for v0, v1 in ((-0.98, -0.01), (0.01, 0.98)):
            span(11.468, v0, z, 11.484, v1, z + 0.107, p["walnut"], bevel=0.003)
            tube([(11.468, (v0 + v1) / 2 + dv, z + 0.055 + dz) for dv, dz in ((-0.045, 0.012), (-0.04, -0.006), (0.04, -0.006), (0.045, 0.012))], 0.0045, c["brass"], name="pull")
    collider(11.44, -1.04, WALL, 1.04)
    kinds = (("tetrahedron", 0.13, c["jet"]), ("cube", 0.115, c["ivory"]), ("octahedron", 0.125, c["brass"]), ("dodecahedron", 0.118, c["jet"]), ("icosahedron", 0.118, c["ivory"]))
    for k, (kind, radius, mat) in enumerate(kinds):
        regular(kind, radius, (11.70, -0.72 + 0.36 * k, 0.83), mat, turn=0.3 + k)

    low, high, wide = 1.32, 2.62, 0.975
    centre = (11.97, 0.0, (low + high) / 2)
    frame(centre, 2 * wide, high - low, c, p)
    facts["picture"] = [Vector((11.955, sv * wide, z)) for sv, z in ((1, low), (-1, low), (-1, high), (1, high))]


def frame(centre, wide, tall, c, p):
    u, v, z = centre
    for grow, thick, deep, mat in ((0.075, 0.085, 0.05, p["ebony"]), (0.018, 0.022, 0.034, c["brass"])):
        a, b = wide / 2 + grow, tall / 2 + grow
        outer = [(v - a - thick / 2, z - b - thick / 2), (v + a + thick / 2, z - b - thick / 2), (v + a + thick / 2, z + b + thick / 2), (v - a - thick / 2, z + b + thick / 2)]
        inner = [(v - a + thick / 2, z - b + thick / 2), (v + a - thick / 2, z - b + thick / 2), (v + a - thick / 2, z + b - thick / 2), (v - a + thick / 2, z + b - thick / 2)]
        plate(outer, deep, Matrix(((0, 0, 1, WALL - deep / 2 - 0.002), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), mat, holes=[inner], bevel=0.006, name="frame")


def plinth(u, v, high, wide, c):
    span(u - wide / 2, v - wide / 2, 0.06, u + wide / 2, v + wide / 2, high - 0.05, c["ivory"], bevel=0.004)
    span(u - wide / 2 - 0.03, v - wide / 2 - 0.03, 0, u + wide / 2 + 0.03, v + wide / 2 + 0.03, 0.07, c["jet"], bevel=0.006)
    span(u - wide / 2 - 0.025, v - wide / 2 - 0.025, high - 0.06, u + wide / 2 + 0.025, v + wide / 2 + 0.025, high, c["jet"], bevel=0.006)
    collider(u - wide / 2 - 0.03, v - wide / 2 - 0.03, u + wide / 2 + 0.03, v + wide / 2 + 0.03)


def triangle(c):
    """It closes only for whoever has just walked in, so it is made where they see it."""
    u, v, high = 5.75, -3.35, 0.72
    plinth(u, v, high, 0.46, c)
    body = impossible(DOOR_EYE, (u, v, high + 0.62), 0.92, c["brass"])
    lowest = min(w.co.z for w in body.data.vertices)
    shift = [w.co for w in body.data.vertices if w.co.z < lowest + 0.04]
    spot = sum(shift, Vector()) / len(shift)
    cylinder(0.012, max(spot.z - high, 0.02) + 0.03, (spot.x, spot.y, (spot.z + high) / 2 + 0.01), c["bronze"], name="rod")
    lathe([(0, 0.02), (0.05, 0.02), (0.055, 0.012), (0.055, 0)], (spot.x, spot.y, high), c["bronze"], name="rodfoot")


def tree(tall, c, p, seed, u=0.0, v=0.0):
    """A clipped tree in a stone pot."""
    lathe([(0, 0.0), (0.21, 0.0), (0.215, 0.03), (0.2, 0.05), (0.26, 0.30), (0.30, 0.46), (0.325, 0.47), (0.33, 0.52), (0.30, 0.53), (0.285, 0.47), (0, 0.46)], (u, v, 0), p["clay"], segments=64, name="pot")
    lathe([(0, 0.475), (0.2, 0.47), (0.287, 0.462)], (u, v, 0), p["soil"], name="soil")
    chance = random.Random(seed)
    tube([(u + 0.012 * math.sin(k * 1.3 + seed), v + 0.012 * math.cos(k * 1.7 + seed), 0.45 + (tall - 0.45) * k / 8) for k in range(9)], 0.026, p["bark"], name="trunk")
    leaves = [material(f"clippedleaf{k}", tone, 0.55) for k, tone in enumerate(((0.035, 0.085, 0.022), (0.05, 0.115, 0.03), (0.075, 0.15, 0.04)))]
    vertices, faces, slots = [], [], []
    radius = 0.44
    for k in range(5200):
        z = 1 - 2 * (k + 0.5) / 5200
        a = k * 2.399963
        out = Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
        out = (out + Vector([chance.gauss(0, 0.02) for _ in range(3)])).normalized()
        deep = radius * (1 - 0.16 * chance.random() ** 2.2 + 0.03 * noise.noise(out * 3 + Vector((seed, 0, 0))))
        spot = Vector((u, v, tall)) + out * deep
        way = (out + Vector([chance.gauss(0, 0.75) for _ in range(3)])).normalized()
        across = way.cross(out).normalized()
        up = across.cross(way).normalized()
        long, wide = chance.uniform(0.032, 0.052), chance.uniform(0.010, 0.015)
        start = len(vertices)
        vertices += [spot, spot + way * long * 0.45 + across * wide + up * 0.004, spot + way * long, spot + way * long * 0.45 - across * wide + up * 0.004]
        faces += [(start, start + 1, start + 2), (start, start + 2, start + 3)]
        shade = min(2, max(0, int((deep / radius - 0.84) / 0.16 * 2.2 + chance.uniform(-0.4, 0.8))))
        slots += [shade, shade]
    mesh = bpy.data.meshes.new("clipped")
    mesh.from_pydata([tuple(w) for w in vertices], [], faces)
    for leaf in leaves:
        mesh.materials.append(leaf)
    mesh.polygons.foreach_set("material_index", slots)
    mesh.uv_layers.new(name="UVMap")
    mesh.shade_smooth()
    obj = bpy.data.objects.new("clipped", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["keep_uv"], obj["probe"] = True, True
    sphere(radius * 0.80, (u, v, tall), material("treeshade", (0.012, 0.024, 0.008), 1.0), segments=24, name="treeheart")
    collider(u - 0.27, v - 0.27, u + 0.27, v + 0.27)


def tome(u, v, z, thick, tall, deep, cloth, c, p):
    """A bound book standing with its spine to the room, which lies towards the door."""
    span(u, v, z, u + deep, v + 0.003, z + tall, cloth, bevel=0.001, segments=1), span(u, v + thick - 0.003, z, u + deep, v + thick, z + tall, cloth, bevel=0.001, segments=1)
    span(u + 0.004, v + 0.003, z + 0.004, u + deep - 0.005, v + thick - 0.003, z + tall - 0.005, p["paper"], bevel=0, segments=1)
    spine = [(u - 0.18 * thick * math.sin(math.pi * k / 6), v + thick * k / 6) for k in range(7)]
    vertices = [(x, y, z + h) for h in (0, tall) for x, y in spine]
    mesh_object("spine", vertices, [(k + 1, k, k + 7, k + 8) for k in range(6)], [(k / 6, h) for h in (0, 1) for k in range(7)], cloth)
    if thick > 0.026:
        for h in (0.13, 0.17, 0.83, 0.87):
            band_ = [(x - 0.0007, y, z + tall * h + dz) for dz in (0, 0.0028) for x, y in spine]
            mesh_object("gilt", band_, [(k + 1, k, k + 7, k + 8) for k in range(6)], [(k / 6, h_) for h_ in (0, 1) for k in range(7)], c["brass"])


def bookcase(v0, v1, c, p):
    u0, u1, tall = 11.60, 11.95, 2.06
    side = 0.028
    for v in (v0, v1 - side):
        span(u0, v, 0.0, u1, v + side, tall, p["walnut"], bevel=0.004)
    span(u1 - 0.012, v0 + side, 0.06, u1, v1 - side, tall - 0.01, p["ebony"], bevel=0)
    levels = [0.07, 0.46, 0.83, 1.18, 1.51, 1.80]
    for z in (*levels, tall - 0.03):
        span(u0 + 0.006, v0 + side, z, u1 - 0.012, v1 - side, z + 0.025, p["walnut"], bevel=0.003)
    span(u0 - 0.02, v0 - 0.025, tall, u1 + 0.005, v1 + 0.025, tall + 0.045, p["walnut"], bevel=0.012)
    span(u0 + 0.012, v0 + side, 0, u0 + 0.03, v1 - side, 0.07, p["walnut"], bevel=0)
    cloths = [p["ebony"], p["papercloth"], p["rust"], p["ochre"], p["inkcloth"], material("greycloth", (0.21, 0.20, 0.19), 0.9)]
    for level, above in zip(levels, (*levels[1:], tall - 0.03)):
        v, z, room = v0 + side + 0.006, level + 0.0255, above - level - 0.025
        end = v1 - side - 0.01
        gap = rng.uniform(0.25, 0.6) if level in (levels[1], levels[3]) else 0
        while True:
            thick = rng.uniform(0.018, 0.048)
            if v + thick > end - gap:
                break
            tome(u0 + 0.035 + rng.uniform(0, 0.012), v, z, thick, min(room - 0.03, rng.uniform(0.21, 0.31)), rng.uniform(0.16, 0.21), rng.choice(cloths), c, p)
            v += thick + 0.0008
        if gap > 0.2:
            kind, mat = rng.choice((("octahedron", c["brass"]), ("icosahedron", c["ivory"]), ("dodecahedron", c["jet"])))
            regular(kind, 0.075, (u0 + 0.15, end - gap / 2, z), mat, turn=1.0)
    collider(u0 - 0.02, v0 - 0.03, WALL, v1 + 0.03)


CHESSMEN = {
    "pawn": (0.046, [(0, 0), (0.015, 0), (0.016, 0.004), (0.012, 0.009), (0.007, 0.016), (0.0055, 0.028), (0.009, 0.031), (0.006, 0.033), (0.0085, 0.039), (0.0075, 0.045), (0, 0.048)]),
    "rook": (0.052, [(0, 0), (0.017, 0), (0.018, 0.005), (0.013, 0.011), (0.0095, 0.02), (0.0088, 0.036), (0.0125, 0.040), (0.0135, 0.052), (0.0095, 0.052), (0.009, 0.046), (0, 0.046)]),
    "bishop": (0.066, [(0, 0), (0.017, 0), (0.018, 0.005), (0.013, 0.011), (0.0075, 0.022), (0.006, 0.040), (0.011, 0.043), (0.0065, 0.046), (0.0098, 0.055), (0.006, 0.064), (0.0028, 0.067), (0.003, 0.070), (0, 0.072)]),
    "queen": (0.08, [(0, 0), (0.019, 0), (0.02, 0.006), (0.014, 0.013), (0.008, 0.026), (0.0068, 0.052), (0.0125, 0.056), (0.0072, 0.06), (0.0128, 0.074), (0.0095, 0.077), (0.004, 0.078), (0.0042, 0.082), (0, 0.084)]),
    "king": (0.09, [(0, 0), (0.0195, 0), (0.0205, 0.006), (0.0145, 0.013), (0.0085, 0.027), (0.0072, 0.056), (0.013, 0.060), (0.0078, 0.064), (0.0118, 0.079), (0.006, 0.083), (0, 0.084)]),
}


def chessman(kind, spot, mat, facing):
    if kind == "knight":
        lathe([(0, 0), (0.017, 0), (0.018, 0.005), (0.013, 0.011), (0.012, 0.014), (0, 0.014)], spot, mat, segments=24, name="man", smooth=60)
        outline = [(-0.011, 0.012), (0.010, 0.012), (0.0105, 0.022), (0.006, 0.031), (0.013, 0.033), (0.0165, 0.037), (0.0155, 0.042), (0.006, 0.051), (0.003, 0.058), (0.0005, 0.053), (-0.007, 0.047), (-0.012, 0.034)]
        plate([(x, z) for x, z in outline], 0.0135, Matrix.Translation(spot) @ Matrix.Rotation(facing, 4, "Z") @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), mat, bevel=0.003, name="man")
        return
    lathe(CHESSMEN[kind][1], spot, mat, segments=24, name="man", smooth=60)
    if kind == "king":
        x, y, z = spot
        box((0.0032, 0.0032, 0.013), (x, y, z + 0.0895), mat, bevel=0.0005), box((0.0032, 0.009, 0.0032), (x, y, z + 0.0905), mat, bevel=0.0005)


GAME = {
    1: ["Ra1", "Nb1", "Bc1", "Qd1", "Re1", "Kg1", "Bc4", "Nf3", "pa2", "pb2", "pc3", "pd3", "pe4", "pf2", "pg2", "ph3"],
    0: ["Ra8", "Bc8", "Qd8", "Rf8", "Kg8", "Nc6", "Nf6", "Bc5", "pa6", "pb7", "pc7", "pd6", "pe5", "pf7", "pg7", "ph6"],
}
NAMES = {"R": "rook", "N": "knight", "B": "bishop", "Q": "queen", "K": "king", "p": "pawn"}


def games(c, p):
    u, v = 9.75, -0.1
    scanned("round_wooden_table_01", (u, v, 0), (0, 0, 20), 0.76)
    top = 1.01 * 0.76
    cell = 0.054
    span(u - 4.45 * cell, v - 4.45 * cell, top, u + 4.45 * cell, v + 4.45 * cell, top + 0.016, p["walnut"], bevel=0.003)
    for i in range(8):
        for j in range(8):
            span(u + (i - 4) * cell, v + (j - 4) * cell, top + 0.015, u + (i - 3) * cell, v + (j - 3) * cell, top + 0.0175, p["holly"] if (i + j) % 2 else p["ebony"], bevel=0, segments=1)
    for pale, men in GAME.items():
        for man in men:
            kind, column, row = NAMES[man[0]], "abcdefgh".index(man[1]), int(man[2]) - 1
            chessman(kind, (u + (column - 3.5) * cell, v + (row - 3.5) * cell, top + 0.0175), p["holly"] if pale else p["ebony"], math.pi / 2 if pale else -math.pi / 2)
    for spot, holds in (((u - 0.36, v + 0.12, top), p["holly"]), ((u + 0.36, v - 0.1, top), p["ebony"])):
        x, y, z = spot
        lathe([(0, 0.006), (0.036, 0.006), (0.04, 0.0)], spot, c["brass"], name="stick"), lathe([(0.009, 0.006), (0.006, 0.02), (0.006, 0.09), (0.012, 0.10), (0.022, 0.104), (0.022, 0.108), (0.013, 0.109), (0.013, 0.13), (0.011, 0.131)], spot, c["brass"], name="stick")
        cylinder(0.0108, 0.13, (x, y, z + 0.185), p["wax"], name="candle")
        cylinder(0.0012, 0.012, (x, y, z + 0.256), p["ink"], bevel=0, name="wick")
        light("POINT", (x, y, z + 0.30), 5, (1.0, 0.55, 0.22), size=0.03)
        note("flames", (x, y, z + 0.262))
    collider(u - 0.42, v - 0.42, u + 0.42, v + 0.42)
    for way in (-1, 1):
        scanned("gallinera_chair", (u, v + way * 0.88, 0), (0, 0, 0 if way > 0 else 180))
        collider(u - 0.28, v + way * 0.88 - 0.28, u + 0.28, v + way * 0.88 + 0.28)
    bookcase(-2.62, -1.02, c, p), bookcase(1.02, 2.62, c, p)
    plinth(11.6, 0.0, 0.62, 0.42, c)
    star_lamp((11.6, 0.0, 0.62), c, p, radius=0.24, stem=0.12)


def set_down(level, at, turn, build):
    """Builds on `level` and brings along whatever was noted while building."""
    before = {kind: len(found) if isinstance(found, list) else found for kind, found in facts.items()}
    _, frame_ = furnish_at(level, at, turn, build)
    for kind, found in facts.items():
        if isinstance(found, list):
            for k in range(before.get(kind) or 0, len(found)):
                found[k] = frame_ @ found[k]
        elif isinstance(found, Vector) and before.get(kind) is not found:
            facts[kind] = frame_ @ found


TREES = (
    ("far", (DEEP, 0.7, 8.6), 1), ("far", (DEEP, 7.3, 1.0), 4), ("far", (DEEP, -8.6, 12.6), 7), ("far", (DEEP, 0.6, -1.2), 10),
    ("ground", (17.8, 0.6, LOW), 2), ("ground", (17.8, 3.6, LOW), 5), ("ground", (5.4, 2.2, LOW), 8), ("ground", (5.4, -6.6, LOW), 11),
    ("hanging", (14.3, -1.9, 8.4), 3), ("hanging", (14.3, 2.7, 8.4), 6), ("sideways", (12.4, -7.0, 6.5), 9), ("left", (18.4, WIDE, 9.6), 12), ("top", (17.6, -8.0, HIGH), 13),
)


def furnish(c):
    p = paints()
    set_down("terrace", (11.99, 2.42, 0), 180, lambda: bedroom(c, p))
    set_down("terrace", (11.99, -2.55, 0), 180, lambda: studio(c, p))
    triangle(c)
    for x0, y0, x1, y1, *_ in colliders:
        levels["terrace"].block((x0, y0, 0), (x1, y1, 0))
    colliders.clear()
    set_down("top", (12.0, 5.7, HIGH), 0, lambda: games(c, p))
    for level, at, seed in TREES:
        set_down(level, at, 0, lambda: tree(1.62, c, p, seed))
    set_down("hanging", (12.6, 0.2, 8.4), 0, lambda: (plinth(0, 0, 0.7, 0.44, c), band((0, 0, 1.17), 0.36, 0.2, 0.014, c["bronze"])))
    set_down("sideways", (11.0, -7.0, 7.5), 0, lambda: (plinth(0, 0, 0.7, 0.44, c), cylinder(0.012, 0.12, (0, 0, 0.76), c["brass"]), knot((0, 0, 1.17), 0.36, 0.044, c["bronze"])))
    set_down("bridge", (DEEP + 0.2, -9.0, LOFT + 0.62), 0, lambda: (cylinder(0.012, 0.2, (0, 0, 0.1), c["brass"]), linked_rings((0, 0, 0.5), 0.27, 0.026, (c["brass"], c["jet"], c["ivory"]))))
    cubes((9.0, 6.5, 7.0 + 0.90 + 0.86), 0.86, c["ivory"])
    star((19.0, 6.5, 5.4 + 0.90 + 0.80), 0.82, c["ivory"], c["brass"], 0.007)
    parts = figure(material("figurewood", scan="white_oak_veneer", tile=0.5), p["walnut"])
    return p, facts, parts
