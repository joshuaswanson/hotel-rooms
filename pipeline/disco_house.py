"""The suite itself: a lit floor under a gilded recess, rust shag to the walls, and one wall of glass."""

import json
import os

import numpy as np
from corridor_door import join_leaf
from disco_plan import *
from kit import *
from kit import _link

SHOWN = os.environ.get("PREVIEW") == "1"


def coded(name, colour, channel, group="lamps", power=6.0):
    """A lamp that keeps to one channel of its light map, to be given its colour live."""
    glow = colour if SHOWN else tuple(float(k == channel) for k in range(3))
    mat = material(name, colour, 0.4, glow=glow, power=power)
    mat["group"] = group
    return mat


def lamp(kind, at, energy, channel, group, colour, **options):
    return light(kind, at, energy, colour if SHOWN else tuple(float(k == channel) for k in range(3)), group=group, **options)


def stuff():
    velvet = lambda name, tint: material(name, scan="discovelvet", tile=0.5, tint=tint)
    return {
        "gelcoat": material("gelcoat", (0.80, 0.76, 0.68), 0.22, coat=0.6),
        "plaster": material("discoceiling", (0.62, 0.57, 0.52), 0.55),
        "cream": material("creamwall", (0.72, 0.64, 0.50), 0.42, coat=0.2),
        "bands": [material(f"band_{k}", colour, 0.38, coat=0.3) for k, colour in enumerate(((0.10, 0.022, 0.06), (0.30, 0.045, 0.018), (0.72, 0.13, 0.02), (0.86, 0.40, 0.045), (0.62, 0.04, 0.16)))],
        "gold": material("discogold", (0.88, 0.60, 0.22), 0.20, 1.0),
        "leaf": material("goldleaf", (0.80, 0.52, 0.20), 0.36, 1.0),
        "chrome": material("discochrome", (0.78, 0.78, 0.80), 0.09, 1.0),
        "black": material("blacklacquer", (0.014, 0.012, 0.016), 0.10, coat=1.0),
        "matte": material("blackmatte", (0.020, 0.019, 0.021), 0.6),
        "walnut": material("discowalnut", scan="american_walnut_veneer", tile=0.9, mapping="grain", tint=(0.95, 0.72, 0.55)),
        "carpet": material("shagbase", (0.20, 0.050, 0.018), 1.0),
        "burgundy": velvet("wallvelvet", (0.42, 0.030, 0.075)),
        "coral": velvet("fanvelvet", (1.0, 0.15, 0.24)),
        "amber": velvet("sofavelvet", (1.0, 0.44, 0.055)),
        "plum": velvet("plumvelvet", (0.34, 0.035, 0.22)),
        "satin": material("bedsatin", (0.36, 0.030, 0.20), 0.26, coat=0.25),
        "gilt": material("pillowsatin", (0.72, 0.42, 0.12), 0.30, coat=0.2),
        "blush": material("sheetsatin", (0.80, 0.46, 0.42), 0.32, coat=0.2),
        "fleece": material("discofleece", scan="curly_teddy_natural", tile=0.42, bump=1.6),
        "mirror": material("wallmirror", (0.30, 0.28, 0.27), 0.03, 1.0),
        "glass": material("glass_disco", (0.90, 0.92, 0.96), 0.03, alpha=0.06),
        "smoke": material("glass_table", (0.30, 0.22, 0.16), 0.04, alpha=0.35),
        "clear": material("glass_wine", (0.95, 0.97, 0.97), 0.03, alpha=0.12),
        "sequin": material("goldsequin", scan="sequin", metal=1.0, tile=0.26, tint=(1.0, 0.66, 0.24)),
        "ruby": material("rubysequin", scan="sequin", metal=1.0, tile=0.26, tint=(0.95, 0.10, 0.24)),
        "rubber": material("discorubber", (0.012, 0.012, 0.013), 0.8),
        "cone": material("papercone", (0.030, 0.027, 0.026), 0.85),
        "neon": coded("neonpink", (1.0, 0.10, 0.42), 1, power=9),
        "strip": coded("bedglow", (1.0, 0.12, 0.40), 1, power=5),
        "ring": coded("neonring", (0.15, 0.55, 1.0), 2, power=5),
        "shelf": coded("shelfglow", (1.0, 0.62, 0.25), 0, power=2.6),
        "shade": coded("mushroom", (1.0, 0.36, 0.08), 0, power=3.2),
        "bulbs": [coded(f"chasebulb_{k}", (1.0, 0.72, 0.36), 0, power=7) for k in range(3)],
        "can": coded("parglow", (1.0, 0.74, 0.40), 1, "par", power=3),
    }


def surface(name, rows, mat, smooth=60):
    """A sheet through a grid of points."""
    wide = len(rows[0])
    points = [p for row in rows for p in row]
    faces = [(j * wide + i, j * wide + i + 1, (j + 1) * wide + i + 1, (j + 1) * wide + i) for j in range(len(rows) - 1) for i in range(wide - 1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    return _link(name, mesh, Matrix(), mat, smooth)


def facing(obj, point):
    """An open sheet is only lit on its front, so turn that toward `point`."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    spot = obj.matrix_world.inverted() @ Vector(point)
    if sum(f.normal.dot(spot - f.calc_center_median()) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
    bm.free()
    return obj


def dance_floor(c):
    u0, v0 = HEART[0] - FLOOR, HEART[1] - FLOOR
    span(u0 - 0.03, v0 - 0.03, 0.0, u0 + 2 * FLOOR + 0.03, v0 + 2 * FLOOR + 0.03, 0.014, c["matte"], bevel=0)
    colours = ((1, 0.1, 0.35), (1, 0.6, 0.1), (0.1, 0.5, 1))
    for i in range(TILES):
        for j in range(TILES):
            near, side = i < 4, 0 if j < 2 else 1 if j < 5 else 2
            mat = coded(f"dancetile_{side + (0 if near else 3)}", colours[(i + 2 * j) % 3] if SHOWN else (0.5, 0.5, 0.5), side, "tilesa" if near else "tilesb", power=2.2)
            a, b = u0 + i * TILE, v0 + j * TILE
            span(a + 0.007, b + 0.007, 0.012, a + TILE - 0.007, b + TILE - 0.007, STEP, mat, bevel=0.003)
    for k in range(TILES + 1):
        a = k * TILE
        for at in (((u0 + a - 0.006, v0, u0 + a + 0.006, v0 + 2 * FLOOR)), ((u0, v0 + a - 0.006, u0 + 2 * FLOOR, v0 + a + 0.006))):
            span(at[0], at[1], 0.012, at[2], at[3], STEP - 0.002, c["chrome"], bevel=0.001)
    lip = 0.055
    for x0, y0, x1, y1 in ((-lip, -lip, 0, 2 * FLOOR + lip), (2 * FLOOR, -lip, 2 * FLOOR + lip, 2 * FLOOR + lip), (0, -lip, 2 * FLOOR, 0), (0, 2 * FLOOR, 2 * FLOOR, 2 * FLOOR + lip)):
        span(u0 + x0, v0 + y0, 0, u0 + x1, v0 + y1, STEP + 0.003, c["chrome"], bevel=0.008)


def carpet(c):
    u0, u1, v0, v1 = HEART[0] - FLOOR, HEART[0] + FLOOR, HEART[1] - FLOOR, HEART[1] + FLOOR
    for a, b, p, q in ((BACK, u0, RIGHT, LEFT), (u1, FRONT, RIGHT, LEFT), (u0, u1, RIGHT, v0), (u0, u1, v1, LEFT)):
        span(a, p, -0.08, b, q, 0.0, c["carpet"], bevel=0)
    arc = [(BED[0] + DAIS_RADIUS * math.cos(t), min(BED[1] + DAIS_RADIUS * math.sin(t), LEFT - 0.005)) for t in np.linspace(0, math.tau, 121)[:-1]]
    plate(arc, 0.05, Matrix.Translation((0, 0, DAIS - 0.025)), c["carpet"], bevel=0.01)
    front = np.linspace(math.pi * 0.72, math.tau + math.pi * 0.28, 60)
    ring = lambda r, z: [(BED[0] + r * math.cos(t), BED[1] + r * math.sin(t), z) for t in front]
    surface("riser", [ring(DAIS_RADIUS - 0.07, 0.0), ring(DAIS_RADIUS - 0.07, DAIS - 0.04)], c["black"])
    tube(ring(DAIS_RADIUS - 0.045, DAIS - 0.068), 0.012, c["strip"], smooth_path=False, resolution=3)


def shag_ground():
    """What the pile stands on, for a light map of its own: seen from above, its corners at the corners of the room."""
    nu, nv = 150, 212
    raised = lambda u, v: DAIS if math.hypot(u - BED[0], v - BED[1]) < DAIS_RADIUS else 0.0
    points = [(BACK + (FRONT - BACK) * i / nu, RIGHT + (LEFT - RIGHT) * j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    mesh = bpy.data.meshes.new("shag")
    mesh.from_pydata([(u, v, raised(u, v) + 0.035) for u, v in points], [], [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)])
    for name in ("UVMap", "Lightmap"):
        layer = mesh.uv_layers.new(name=name)
        layer.data.foreach_set("uv", [x for loop in mesh.loops for x in (loop.vertex_index % (nu + 1) / nu, loop.vertex_index // (nu + 1) / nv)])
    obj = _link("shag", mesh, Matrix(), material("shag_proxy", (0.42, 0.11, 0.035), 1.0), 180, keep_uv=True)
    obj["proxy"] = True
    obj.visible_camera = obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
    return obj


def ceiling(c):
    room = [(BACK - 0.1, RIGHT - 0.1), (FRONT + 0.1, RIGHT - 0.1), (FRONT + 0.1, LEFT + 0.1), (BACK - 0.1, LEFT + 0.1)]
    plate(room, 0.05, Matrix.Translation((0, 0, HIGH + 0.025)), c["plaster"], holes=(circle(RECESS, 120, HEART),), bevel=0)
    facing(lathe([(RECESS + 0.02, HIGH + 0.02), (RECESS + 0.02, DOME)], (*HEART, 0), c["gelcoat"], segments=120), BALL)
    facing(lathe([(RECESS + 0.05, DOME), (0.02, DOME + 0.05)], (*HEART, 0), c["leaf"], segments=120), BALL)
    lathe([(RECESS - 0.035, HIGH + 0.012), (RECESS - 0.035, HIGH - 0.018), (RECESS + 0.05, HIGH - 0.018), (RECESS + 0.05, HIGH + 0.0)], (*HEART, 0), c["gold"], segments=120)
    for k, r in enumerate((RECESS - 0.06, RECESS - 0.36, RECESS - 0.66)):
        chop(torus(r, 0.013, (*HEART, DOME - 0.05 + 0.007 * k), c["ring"], segments=140, sides=8), (*HEART, DOME), (0, 0, 1), 8)
    cylinder(0.075, 0.09, (*HEART, DOME + 0.01), c["gold"], segments=32)
    cylinder(0.008, DOME - BALL[2] - BALL_RADIUS, (*HEART, (DOME + BALL[2] + BALL_RADIUS) / 2), c["chrome"], segments=12)
    cylinder(0.045, 0.05, (*HEART, BALL[2] + BALL_RADIUS + 0.012), c["chrome"], segments=24)
    for u, v, z in PINS:
        aim = (Vector(BALL) - Vector((u, v, z))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        for obj in (cylinder(0.052, 0.17, (0, 0, -0.03), c["matte"], segments=28), torus(0.052, 0.006, (0, 0, 0.055), c["gold"], segments=28)):
            obj.matrix_world = Matrix.Translation((u, v, z)) @ aim @ obj.matrix_world
        cylinder(0.006, DOME - z, (u, v, (DOME + z) / 2), c["chrome"], segments=8)
    for u, v in CANS:
        torus(0.075, 0.012, (u, v, HIGH - 0.002), c["gold"], segments=36, sides=8)
        cylinder(0.062, 0.006, (u, v, HIGH - 0.003), c["can"], segments=28, bevel=0)


CANS = ((1.05, -3.95), (1.05, 0.0), (1.05, 3.9), (6.75, 0.0), (6.75, 4.35), (6.75, -3.3), (3.6, -4.95), (2.3, 4.2), (5.55, 4.2))


def hotel_wall(c):
    for v0, v1, z0 in ((RIGHT, -0.50, 0), (0.50, LEFT, 0), (-0.50, 0.50, 2.12)):
        span(BACK - 0.10, v0, z0, BACK, v1, HIGH + 0.05, c["cream"], bevel=0)
    wide, middle, turn = 0.112, 1.42, 3.30
    for k, mat in enumerate(c["bands"]):
        low, high = 2.16 + k * wide, 2.16 + (k + 1) * wide
        rows = [[(RIGHT, low), (RIGHT, high)], [(0.52, low), (0.52, high)], [(turn, low), (turn, high)]]
        rows += [[(turn + (z - middle) * math.sin(t), middle + (z - middle) * math.cos(t)) for z in (low, high)] for t in np.linspace(0, math.pi / 2, 28)[1:]]
        rows += [[(turn + z - middle, 0.0) for z in (low, high)]]
        facing(surface(f"band{k}", [[(BACK + 0.003, v, z) for v, z in row] for row in rows], mat), (HEART[0], 0, 2))
    for v0, v1, z0, z1 in ((-0.50, -0.452, 0, 2.12), (0.452, 0.50, 0, 2.12), (-0.50, 0.50, 2.09, 2.12)):
        span(-0.02, v0, z0, BACK + 0.02, v1, z1, c["gold"], bevel=0.004)
    for s in (-1, 1):
        span(BACK - 0.01, min(s * 0.455, s * 0.53), 0, BACK + 0.030, max(s * 0.455, s * 0.53), 2.12, c["gold"], bevel=0.008)
    span(BACK - 0.01, -0.53, 2.095, BACK + 0.030, 0.53, 2.15, c["gold"], bevel=0.008)
    span(-0.02, -0.455, -0.045, BACK + 0.01, 0.455, 0.0, c["gold"], bevel=0.003)
    for v0, v1 in ((RIGHT, -0.54), (0.54, LEFT)):
        span(BACK - 0.005, v0, 0, BACK + 0.014, v1, 0.09, c["gold"], bevel=0.003)


def velvet_wall(c):
    """Upholstered channels from floor to ceiling behind the bed."""
    pitch, steps = 0.17, 10
    count = round((FRONT - BACK) / pitch)
    across = []
    for k in range(count * steps + 1):
        a = k / steps % 1
        across.append((BACK + (FRONT - BACK) * k / (count * steps), 0.045 * max(4 * a * (1 - a), 0) ** 0.42))
    surface("channels", [[(u, LEFT - d, z) for u, d in across] for z in (0.09, 0.8, 1.6, HIGH)], c["burgundy"], 80)
    span(BACK, LEFT - 0.03, 0, FRONT, LEFT + 0.05, 0.10, c["gold"], bevel=0.004)
    span(BACK, LEFT, 0, FRONT, LEFT + 0.1, HIGH, c["matte"], bevel=0)


def window_wall(c):
    wide, tall, sill = PANE
    lay = Matrix(((0, 0, 1, FRONT + 0.05), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    holes = [rounded(wide, tall, 0.34, 14, (bay(k), sill + tall / 2)) for k in range(BAYS)]
    plate([(RIGHT - 0.1, -0.05), (LEFT + 0.1, -0.05), (LEFT + 0.1, HIGH + 0.05), (RIGHT - 0.1, HIGH + 0.05)], 0.22, lay, c["gelcoat"], holes=holes, bevel=0.012)
    for hole in holes:
        tube([lay @ Vector((x, y, -0.112)) for x, y in hole], 0.013, c["gold"], closed=True, smooth_path=False, resolution=3)
    for k in range(BAYS):
        span(FRONT + 0.05, bay(k) - wide / 2 - 0.03, sill - 0.03, FRONT + 0.058, bay(k) + wide / 2 + 0.03, sill + tall + 0.03, c["glass"], bevel=0)


def mirror_wall(c):
    quad(((FRONT, RIGHT, 0), (BACK, RIGHT, 0), (BACK, RIGHT, HIGH), (FRONT, RIGHT, HIGH)), c["mirror"], "mirrorpane")
    for k in range(6):
        u = BACK + (FRONT - BACK) * k / 5
        span(u - 0.011, RIGHT - 0.01, 0, u + 0.011, RIGHT + 0.012, HIGH, c["gold"], bevel=0.003)
    for z in (0.02, HIGH - 0.02):
        span(BACK, RIGHT - 0.01, z - 0.02, FRONT, RIGHT + 0.012, z + 0.02, c["gold"], bevel=0.003)


def sign(c):
    """Handwriting in glass tube on the mirror over the booth."""
    strokes = json.loads(find_texture("disconeon.json").read_text())
    xs, ys = [p[0] for s in strokes for p in s], [p[1] for s in strokes for p in s]
    size = 2.35 / (max(xs) - min(xs))
    middle, base, v = (BOOTH["u"][0] + BOOTH["u"][1]) / 2, 1.86, RIGHT + 0.035
    spot = lambda x, y: (middle - (x - (max(xs) + min(xs)) / 2) * size, v, base + (y - min(ys)) * size)
    for stroke in strokes:
        points = [spot(*p) for p in stroke]
        tube(points, 0.0105, c["neon"], smooth_path=len(points) > 2, resolution=4, step=3)
        for end in (points[0], points[-1]):
            tube([end, (end[0], RIGHT + 0.004, end[2])], 0.006, c["matte"], smooth_path=False, resolution=2)


def inner_leaf(c):
    """The suite's side of the hotel's door: buttoned plum velvet inside a gold frame."""
    parts = [span(-0.041, -0.455, 0.004, -0.004, 0.455, 2.095, c["black"], bevel=0.003)]
    lay = Matrix(((0, 0, 1, -0.002), (1, 0, 0, 0), (0, 1, 0, 1.05), (0, 0, 0, 1)))
    parts.append(quilt(0.78, 1.96, lay, c["plum"], cell=0.13, depth=0.022, per_cell=6))
    rim = Matrix(((0, 0, 1, 0.004), (1, 0, 0, 0), (0, 1, 0, 1.05), (0, 0, 0, 1)))
    parts.append(plate(rounded(0.905, 2.086, 0.01), 0.016, rim, c["gold"], holes=(rounded(0.76, 1.94, 0.02),), bevel=0.004))
    parts.append(span(0.004, 0.375, 0.94, 0.017, 0.435, 1.16, c["gold"], bevel=0.003))
    parts.append(tube([(0.014, 0.405, 1.06), (0.066, 0.405, 1.06), (0.072, 0.29, 1.055)], 0.0095, c["gold"], resolution=4))
    return join_leaf(parts, "door_107_inner", (0, -0.455, 0))


def lights():
    lamp("POINT", BALL, 110, 0, "ball", (1, 0.95, 0.9), size=0.03)
    for u, v in CANS:
        lamp("SPOT", (u, v, HIGH - 0.02), 55, 1, "par", (1, 0.72, 0.42), size=0.05, spot=78, blend=0.7)
    lamp("AREA", (FRONT - 0.02, (LEFT + RIGHT) / 2, 1.35), 60, 2, "par", (0.55, 0.45, 1), size=2.3, size_y=10.0, rot=(0, 90, 0))


def build(c):
    dance_floor(c), carpet(c), ceiling(c), hotel_wall(c), velvet_wall(c), window_wall(c), mirror_wall(c), sign(c), lights()
    collider(BACK - 0.3, RIGHT, BACK, -0.46), collider(BACK - 0.3, 0.46, BACK, LEFT)
    collider(BACK, LEFT - 0.05, FRONT, LEFT + 0.3), collider(BACK, RIGHT - 0.3, FRONT, RIGHT + 0.02), collider(FRONT, RIGHT, FRONT + 0.3, LEFT)
