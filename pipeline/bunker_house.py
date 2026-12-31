"""The bunker: a ribbed steel vault under four metres of earth, a stair, and the round door at the top of it."""

from bunker_things import *
from corridor_door import join_leaf

STAND = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
standing = lambda u: Matrix.Translation((u, 0, 0)) @ STAND
FOOT = math.degrees(math.asin(SPRING / RADIUS))
C = Vector((19.6, 0, HOLE["up"]))
BOLTS = 10


def stuff():
    steel = lambda name, tint, tile=1.6: material(name, scan="vaultsteel", tile=tile, tint=tint)
    return {
        "vault": material("vaultskin", scan="vaultgreen", tile=2.3),
        "rib": steel("vaultrib", (0.80, 0.86, 0.80)),
        "door": material("blaststeel", scan="vaultsteel", tile=1.5, tint=(0.74, 0.76, 0.78)),
        "concrete": material("bunkerwall", scan="bunkerconcrete", tile=2.6, mapping="world", bump=0.45),
        "floor": material("bunkerfloor", scan="bunkerfloor", tile=2.4, mapping="world"),
        "wood": material("bunkerpine", scan="wood_planks_dirt", tile=1.0, mapping="grain"),
        "steel": material("bunkersteel", (0.52, 0.53, 0.54), 0.34, 0.9),
        "grey": material("shelfgrey", (0.20, 0.22, 0.225), 0.46, 0.3),
        "olive": material("armygreen", (0.085, 0.105, 0.060), 0.48),
        "black": material("bunkerblack", (0.02, 0.02, 0.021), 0.5),
        "rubber": material("bunkerrubber", (0.018, 0.018, 0.019), 0.72),
        "brass": material("bunkerbrass", (0.58, 0.42, 0.18), 0.34, 1.0),
        "zinc": material("bunkerzinc", (0.50, 0.52, 0.53), 0.42, 0.85),
        "duct": material("airduct", (0.46, 0.48, 0.49), 0.38, 0.8),
        "filter": material("filterdrum", (0.36, 0.33, 0.20), 0.45),
        "beige": material("screencase", (0.42, 0.39, 0.31), 0.5),
        "lino": material("desklino", (0.10, 0.145, 0.115), 0.5),
        "enamel": material("bunkerenamel", (0.10, 0.17, 0.12), 0.25, coat=0.5),
        "mug": material("mugenamel", (0.62, 0.60, 0.54), 0.25, coat=0.6),
        "check_red": material("sealred", (0.42, 0.03, 0.02), 0.4),
        "ticking": material("ticking", scan="whitecotton", tile=0.35, tint=(0.62, 0.58, 0.48)),
        "linen": material("bunklinen", scan="whitecotton", tile=0.35, tint=(0.86, 0.83, 0.76), bump=0.8),
        "wool": material("armywool", scan="poly_wool_herringbone", tile=0.5, tint=(0.50, 0.50, 0.38)),
        "check": material("bunkcheck", scan="poly_wool_herringbone", tile=0.4, tint=(0.44, 0.20, 0.16)),
        "rug": material("bunkerrug", scan="ragrug", tile=1.0),
        "suit": material("hazardsuit", (0.60, 0.43, 0.03), 0.42, coat=0.25),
        "visor": material("suitvisor", (0.03, 0.035, 0.035), 0.08, coat=1.0),
        "label": material("tinlabels", image="tinlabels", rough=0.5),
        "dial": material("gaugedial", image="gaugedial", rough=0.3),
        "hazard": material("hazardband", image="hazardband", rough=0.6),
        "glass": material("glass_jar", (0.9, 0.95, 0.94), 0.04, alpha=0.12),
        "rice": material("jar_rice", (0.70, 0.66, 0.54), 0.8), "lentil": material("jar_lentil", (0.42, 0.17, 0.06), 0.8), "bean": material("jar_bean", (0.16, 0.05, 0.035), 0.6),
        "cloth_a": material("bookred", (0.24, 0.04, 0.035), 0.7), "cloth_b": material("bookblue", (0.04, 0.07, 0.13), 0.7), "cloth_c": material("bookgreen", (0.05, 0.10, 0.06), 0.7), "cloth_d": material("booktan", (0.34, 0.24, 0.13), 0.7),
        "pages": material("bookpages", (0.62, 0.57, 0.44), 0.85),
        "soil": material("traysoil", (0.030, 0.021, 0.014), 0.95),
        "lettuce": material("lettuce", (0.22, 0.52, 0.07), 0.5),
        "screen": material("screen_outside", (0.02, 0.025, 0.02), 0.15),
        "bulb": material("bunkbulb", (1, 0.8, 0.5), 0.4, glow=(1.0, 0.66, 0.34), power=14),
        "tube": material("striplight", (1, 1, 1), 0.4, glow=(0.90, 1.0, 0.86), power=7),
        "ailing": material("ailinglight", (1, 1, 1), 0.4, glow=(0.90, 1.0, 0.86), power=7),
        "violet": material("growlight", (1, 0.6, 1), 0.4, glow=(0.86, 0.20, 1.0), power=6),
        "beacon": material("beaconlens", (0.40, 0.012, 0.008), 0.12, coat=0.8),
    }


def arch(profile, a0, a1, mat, segments=60, name="arch", tile=1.0):
    """Sweeps (out, reach) points round the vault's own curve."""
    points, uvs, faces, wide = [], [], [], len(profile)
    run = [0.0]
    for (u0, r0), (u1, r1) in zip(profile, profile[1:]):
        run.append(run[-1] + math.hypot(u1 - u0, r1 - r0))
    for k in range(segments + 1):
        a = math.radians(a0 + (a1 - a0) * k / segments)
        for (u, r), along in zip(profile, run):
            points.append((u, r * math.cos(a), SPRING + r * math.sin(a))), uvs.append((along / tile, RADIUS * a / tile))
    for k in range(segments):
        for i in range(wide - 1):
            faces.append((k * wide + i, k * wide + i + 1, (k + 1) * wide + i + 1, (k + 1) * wide + i))
    return mesh_object(name, points, faces, uvs, mat, 42)


def shell(c):
    """Corrugated plate on steel ribs, and a slab to stand on."""
    pitch, fine = 0.17, 8
    count = round((LONG - ROOM) / pitch * fine)
    arch([(ROOM + (LONG - ROOM) * k / count, RADIUS + 0.026 * math.cos(math.tau * k / fine)) for k in range(count + 1)], -FOOT - 1, 180 + FOOT + 1, c["vault"], 56, "vault", 2.3)
    for u in (0.32, 1.82, 3.25, 4.55, 6.98, LONG - 0.16):
        arch([(u - 0.055, RADIUS - 0.02), (u - 0.055, RADIUS - 0.036), (u - 0.006, RADIUS - 0.040), (u - 0.006, RADIUS - 0.098), (u - 0.05, RADIUS - 0.10), (u - 0.05, RADIUS - 0.112), (u + 0.05, RADIUS - 0.112), (u + 0.05, RADIUS - 0.10), (u + 0.006, RADIUS - 0.098), (u + 0.006, RADIUS - 0.040), (u + 0.055, RADIUS - 0.036), (u + 0.055, RADIUS - 0.02)], -FOOT, 180 + FOOT, c["rib"], 72, "rib")
    span(-0.02, -2.62, -0.2, LONG + 0.01, 2.62, 0, c["floor"], bevel=0)
    for s in (-1, 1):
        moulding([(0, 0), (0.07, 0), (0.055, 0.045), (0, 0.06)], (ROOM, s * 2.49, 0) if s < 0 else (LONG, 2.49, 0), (LONG, -2.49, 0) if s < 0 else (ROOM, 2.49, 0), c["concrete"])
        collider(-0.1, s * 2.36, LONG + 0.2, s * 2.9)


def bulkhead(u, thick, half, tall, c):
    outline = [(-2.75, -0.1), (2.75, -0.1), (2.75, 2.9), (-2.75, 2.9)]
    plate(outline, thick, standing(u), c["concrete"], holes=([(-half, -0.05), (half, -0.05), (half, tall), (-half, tall)],), bevel=0.0)


def ends(c):
    bulkhead(ROOM / 2 - 0.01, ROOM + 0.02, 0.50, 2.12, c), collider(-0.05, -2.9, ROOM, -0.47), collider(-0.05, 0.47, ROOM, 2.9)
    for v0, v1, z0, z1 in ((-0.50, -0.452, 0, 2.12), (0.452, 0.50, 0, 2.12), (-0.50, 0.50, 2.09, 2.12)):
        span(-0.02, v0, z0, ROOM + 0.05, v1, z1, c["door"], bevel=0.004)
    span(-0.02, -0.455, -0.045, ROOM + 0.01, 0.455, 0.0, c["door"], bevel=0.003)
    half, tall = DOORWAY["half"], DOORWAY["tall"]
    bulkhead(LONG + WALL / 2, WALL, half, tall, c)
    collider(LONG, -2.9, LONG + WALL, -half), collider(LONG, half, LONG + WALL, 2.9)
    rim = rounded(2 * half + 0.24, tall + 0.24, 0.16, centre=(0, tall / 2 + 0.0))
    inner = rounded(2 * half, tall + 0.02, 0.10, centre=(0, tall / 2 - 0.01))
    plate(rim, 0.07, standing(LONG - 0.03), c["door"], holes=(inner,), bevel=0.008)
    studs([(LONG - 0.066, s * (half + 0.06), 0.16 + 0.24 * k) for k in range(8) for s in (-1, 1)] + [(LONG - 0.066, -0.42 + 0.21 * k, tall + 0.06) for k in range(5)], (-1, 0, 0), 0.013, c["steel"])
    for z in (0.35, 1.75):
        cylinder(0.03, 0.16, (STAIR_HINGE.x, STAIR_HINGE.y, z), c["steel"], segments=28)
    picture((LONG - 0.006, -0.36, tall + 0.33), 1.05, 0.30, (-1, 0, 0), material("decal_exit", image="exit", cutout=True, rough=0.7))
    picture((LONG - 0.005, -1.35, 1.50), 1.30, 0.65, (-1, 0, 0), material("decal_tally", image="tally", cutout=True, rough=0.9))


def wheel(at, reach, thick, c, spokes):
    parts = [torus(reach, thick, at, c["door"], rot=(0, 90, 0), segments=72, sides=14), cylinder(thick * 3, thick * 5, at, c["steel"], rot=(0, 90, 0), segments=36)]
    for k in range(spokes):
        a = math.tau * k / spokes
        parts.append(tube([at + Vector((0, 0, 0)), at + Vector((0, reach * math.cos(a), reach * math.sin(a)))], thick * 0.8, c["door"], smooth_path=False, resolution=5))
    return parts


def stair(c):
    """Up through the earth in one straight flight."""
    s, end = STAIR, LANDING["from"]
    half, start = s["half"], LONG + WALL
    span(start - 0.01, -half, -0.2, s["from"], half, 0, c["floor"], bevel=0)
    for k in range(s["steps"]):
        u, z = s["from"] + k * s["tread"], (k + 1) * s["rise"]
        span(u, -half, z - s["rise"] - 0.12, u + s["tread"] + 0.02, half, z, c["floor"], bevel=0.007)
        span(u - 0.004, -half + 0.08, z - 0.035, u + 0.045, half - 0.08, z + 0.004, c["steel"], bevel=0.003)
    over = 2.72
    for side in (-1, 1):
        v = side * (half + 0.10)
        points = [(start - 0.02, -0.3), (end - 0.17, TOP - 0.4), (end - 0.17, TOP + LANDING["tall"] + 0.05), (end - 0.4, TOP + LANDING["tall"] + 0.05), (s["from"] + 0.1, over + 0.08), (start - 0.02, over + 0.08)]
        plate([(u, z) for u, z in points], 0.2, Matrix.Translation((0, v, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["concrete"], bevel=0)
        collider(start, side * half, end + 0.02, side * (half + 0.5))
        rail = [(s["from"] - 0.25, side * (half - 0.07), 0.92), (s["from"] + 0.05, side * (half - 0.07), 0.98), (end - 0.05, side * (half - 0.07), TOP + 0.95), (end + 0.25, side * (half - 0.07), TOP + 0.95)]
        pipe(rail, 0.021, c["rib"], bend=0.12)
        for t in (0.03, 0.28, 0.53, 0.78, 0.98):
            u = s["from"] + 0.05 + (end - 0.1 - s["from"]) * t
            z = 0.98 + (TOP - 0.03) * t
            tube([(u, side * (half - 0.07), z), (u, side * (half - 0.03), z - 0.07), (u, side * (half + 0.01), z - 0.07)], 0.010, c["rib"], smooth_path=False)
    top = [(start - 0.02, over), (s["from"] + 0.1, over), (end - 0.4, TOP + LANDING["tall"]), (end + 0.01, TOP + LANDING["tall"]), (end + 0.01, TOP + LANDING["tall"] + 0.2), (end - 0.5, TOP + LANDING["tall"] + 0.2), (s["from"], over + 0.2), (start - 0.02, over + 0.2)]
    plate(top, 2 * half + 0.2, Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), c["concrete"], bevel=0)
    pipe([(LONG - 0.3, 0.72, 2.44), (LONG + WALL + 0.1, 0.72, 2.60), (s["from"] + 0.1, 0.72, 2.60), (end - 0.45, 0.72, TOP + 2.62), (end + 0.9, 0.72, TOP + 2.62)], 0.035, c["duct"], bend=0.1)
    pipe([(LONG + WALL, -0.74, 2.62), (s["from"] + 0.1, -0.74, 2.62), (end - 0.45, -0.74, TOP + 2.66), (LANDING["to"] - 0.1, -0.74, TOP + 2.66)], 0.014, c["black"], bend=0.06)
    places = []
    for k, t in enumerate((0.16, 0.62)):
        u, z = s["from"] + (end - s["from"]) * t, TOP * t + 1.95
        side = -1
        at = Vector((u, side * (half - 0.005), z))
        bulkhead_lamp(at, (0, -side, 0), c, "ailing" if k else "tube")
        light("POINT", at + Vector((0, -side * 0.17, 0)), 46, (0.92, 1.0, 0.86), 0.06, group="flicker" if k else "lamps")
        places.append(at)
    return places


def bulkhead_lamp(at, out, c, glow):
    """A glass well behind bars."""
    out = Vector(out)
    turn = [math.degrees(x) for x in out.to_track_quat("Z", "Y").to_euler()]
    cylinder(0.115, 0.035, at + out * 0.018, c["rib"], rot=turn, segments=44, bevel=0.008)
    sphere(0.082, at + out * 0.035, c[glow], rot=turn, scale=(1, 1, 0.8), segments=36, end=90)
    side = Vector((1, 0, 0))
    up = out.cross(side)
    for way in (side, up):
        tube([at + way * 0.102 + out * 0.03, at + way * 0.094 + out * 0.085, at + out * 0.112, at - way * 0.094 + out * 0.085, at - way * 0.102 + out * 0.03], 0.005, c["steel"], resolution=4)
    torus(0.097, 0.005, at + out * 0.066, c["steel"], rot=turn, segments=44, sides=8)


def landing(c):
    """The lock at the top: a bench, a list, a red light, and the door."""
    a, b, half, tall = LANDING["from"], LANDING["to"], LANDING["half"], TOP + LANDING["tall"]
    span(a, -half, TOP - 0.2, FACE, half, TOP, c["floor"], bevel=0), span(a - 0.02, -half - 0.2, tall, b + 0.1, half + 0.2, tall + 0.2, c["concrete"], bevel=0)
    for s in (-1, 1):
        span(a, s * half if s > 0 else -half - 0.2, TOP - 0.2, b + 0.05, half + 0.2 if s > 0 else -half, tall + 0.1, c["concrete"], bevel=0)
        span(a - 0.18, s * STAIR["half"] if s > 0 else -half - 0.1, TOP - 0.2, a, half + 0.1 if s > 0 else -STAIR["half"], tall + 0.05, c["concrete"], bevel=0.006)
        collider(a - 0.18, s * STAIR["half"], a, s * 2.4), collider(a, s * half, FACE, s * 2.4)
        collider(b, s * 0.46, FACE, s * 2.4)
    plate([(-half - 0.1, TOP - 0.2), (half + 0.1, TOP - 0.2), (half + 0.1, tall + 0.1), (-half - 0.1, tall + 0.1)], FACE - b, standing((b + FACE) / 2), c["concrete"], holes=(circle(HOLE["radius"] + 0.02, 96, (0, HOLE["up"])),), bevel=0)
    lathe([(HOLE["radius"] + 0.02, -0.02), (HOLE["radius"], -0.02), (HOLE["radius"], 0.30), (HOLE["radius"] + 0.07, 0.32), (HOLE["radius"] + 0.07, FACE - b + 0.015)], (b, 0, HOLE["up"]), c["door"], rot=(0, 90, 0), segments=112)
    plate(circle(HOLE["radius"] + 0.26, 112), 0.05, Matrix.Translation((b - 0.02, 0, HOLE["up"])) @ STAND, c["door"], holes=(circle(HOLE["radius"], 112),), bevel=0.008)
    studs([(b - 0.046, (HOLE["radius"] + 0.16) * math.cos(math.radians(t)), HOLE["up"] + (HOLE["radius"] + 0.16) * math.sin(math.radians(t))) for t in range(-36, 217, 12)], (-1, 0, 0), 0.022, c["steel"], sides=6)
    span(b - 0.30, -0.50, TOP - 0.05, FACE + 0.02, 0.50, TOP + 0.012, c["door"], bevel=0.006)
    for v in np.arange(-0.42, 0.45, 0.06):
        span(b - 0.29, v - 0.006, TOP + 0.010, FACE, v + 0.006, TOP + 0.018, c["steel"], bevel=0.002)
    quad(((b - 0.50, -1.0, TOP + 0.003), (b - 0.50, 1.0, TOP + 0.003), (b - 0.62, 1.0, TOP + 0.003), (b - 0.62, -1.0, TOP + 0.003)), c["hazard"])
    span(a + 0.35, -half, TOP, a + 1.55, -half + 0.36, TOP + 0.44, c["wood"], bevel=0.006), collider(a + 0.33, -2.2, a + 1.57, -half + 0.38)
    scanned("metal_toolbox", (a + 1.26, -half + 0.19, TOP + 0.44), (0, 0, 8)), scanned("signal_flashlight", (a + 0.62, -half + 0.18, TOP + 0.44), (0, 0, 70))
    picture((a + 1.05, half - 0.005, TOP + 1.52), 0.36, 0.27, (0, -1, 0), material("airrules", image="airrules", rough=0.85))
    picture((a + 1.72, -half + 0.004, TOP + 1.45), 0.96, 0.48, (0, 1, 0), material("decal_sealed", image="sealed", cutout=True, rough=0.7))
    geiger = Vector((a + 1.62, half - 0.09, TOP + 1.38))
    span(geiger.x - 0.10, geiger.y - 0.045, geiger.z - 0.13, geiger.x + 0.10, half, geiger.z + 0.13, c["filter"], bevel=0.012)
    mesh_object("dial", [(geiger.x + 0.062 * math.cos(math.tau * k / 40), geiger.y - 0.047, geiger.z + 0.045 + 0.062 * math.sin(math.tau * k / 40)) for k in range(40)], [tuple(range(40))], [(0.5 - 0.49 * math.cos(math.tau * k / 40), 0.5 + 0.49 * math.sin(math.tau * k / 40)) for k in range(40)], c["dial"])
    beacon = Vector((b - 0.16, 0.98, TOP + 2.42))
    cylinder(0.075, 0.04, beacon - Vector((0, 0, 0.09)), c["black"], segments=36), span(beacon.x, beacon.y - 0.05, beacon.z - 0.12, b, beacon.y + 0.05, beacon.z - 0.095, c["black"], bevel=0.004)
    lathe([(0.062, -0.07), (0.062, 0.05), (0.048, 0.085), (0, 0.10)], beacon, c["beacon"], segments=44)
    light("POINT", beacon - Vector((0.14, 0, 0.02)), 42, (1.0, 0.035, 0.015), 0.05, group="beacon")
    bulkhead_lamp(Vector((a + 0.95, -half + 0.005, TOP + 2.12)), (0, 1, 0), c, "tube"), light("POINT", (a + 0.95, -half + 0.2, TOP + 2.12), 46, (0.92, 1.0, 0.86), 0.06)
    return {"beacon": beacon, "geiger": geiger}


def vault_door(c):
    """Half a metre of steel in three steps, its wheel, and the bolts that hold it."""
    before = set(bpy.data.objects)
    r, front = HOLE["radius"] - 0.012, 19.72
    lathe([(0, 0.02), (r - 0.36, 0.02), (r - 0.34, 0), (r - 0.10, 0), (r - 0.09, 0.05), (r, 0.06), (r, 0.19), (r + 0.06, 0.21), (r + 0.06, FACE - front + 0.02), (r + 0.24, FACE - front + 0.03), (r + 0.24, FACE - front + 0.24), (r + 0.20, FACE - front + 0.28), (r - 0.18, FACE - front + 0.28), (r - 0.24, FACE - front + 0.24), (0, FACE - front + 0.24)], (front, 0, C.z), c["door"], rot=(0, 90, 0), segments=128)
    studs([(front - 0.001, (r - 0.22) * math.cos(math.tau * k / 30), C.z + (r - 0.22) * math.sin(math.tau * k / 30)) for k in range(30)], (-1, 0, 0), 0.019, c["steel"], sides=6)
    lathe([(0.30, 0.02), (0.30, -0.05), (0.27, -0.07), (0.12, -0.07), (0.10, -0.09), (0.055, -0.09), (0.055, -0.20), (0, -0.20)], (front, 0, C.z), c["door"], rot=(0, 90, 0), segments=72)
    for k in range(BOLTS):
        a = math.tau * (k + 0.5) / BOLTS
        at = Vector((front - 0.045, 0.60 * math.cos(a), C.z + 0.60 * math.sin(a)))
        box((0.10, 0.10, 0.15), at, c["door"], rot=(math.degrees(a) - 90, 0, 0), bevel=0.012)
    for z in (-0.62, 0.62):
        span(FACE + 0.05, 1.0, C.z + z - 0.11, FACE + 0.27, 1.56, C.z + z + 0.11, c["door"], bevel=0.02)
    studs([(FACE + 0.285, (r - 0.05) * math.cos(math.tau * k / 24), C.z + (r - 0.05) * math.sin(math.tau * k / 24)) for k in range(24)], (1, 0, 0), 0.024, c["steel"], sides=6)
    wheel(Vector((FACE + 0.40, 0, C.z)), 0.24, 0.018, c, 4)
    cylinder(0.05, 0.22, (FACE + 0.33, 0, C.z), c["steel"], rot=(0, 90, 0), segments=32)
    leaf = join_leaf([o for o in bpy.data.objects if o not in before], "vault_door", HINGE)
    moving = [leaf]
    hub = Vector((front - 0.17, 0, C.z))
    moving.append(join_leaf(wheel(hub, 0.36, 0.022, c, 5), "vault_wheel", hub))
    for k in range(BOLTS):
        a = math.tau * (k + 0.5) / BOLTS
        way = Vector((0, math.cos(a), math.sin(a)))
        rod = [tube([Vector((front - 0.045, 0, C.z)) + way * 0.26, Vector((front - 0.045, 0, C.z)) + way * 0.98], 0.024, c["steel"], smooth_path=False, resolution=8)]
        rod.append(tube([Vector((front + 0.12, 0, C.z)) + way * 0.98, Vector((front + 0.12, 0, C.z)) + way * (HOLE["radius"] + 0.05)], 0.045, c["steel"], smooth_path=False, resolution=8))
        moving.append(join_leaf(rod, f"vault_bolt_{k}", (front, 0, C.z)))
    for z in (-0.62, 0.62):
        cylinder(0.062, 0.34, (HINGE.x, HINGE.y, C.z + z), c["steel"], segments=36), span(FACE - 0.02, HINGE.y - 0.03, C.z + z - 0.20, HINGE.x, HINGE.y + 0.20, C.z + z - 0.13, c["door"], bevel=0.01), span(FACE - 0.02, HINGE.y - 0.03, C.z + z + 0.13, HINGE.x, HINGE.y + 0.20, C.z + z + 0.20, c["door"], bevel=0.01)
    return moving


def lamps(c):
    """Two strip lights that work and one that nearly does."""
    spots = []
    for k, u in enumerate((1.75, 4.55, 7.55)):
        z, v = 2.50, -0.30
        ailing = k == 2
        span(u - 0.62, v - 0.075, z + 0.02, u + 0.62, v + 0.075, z + 0.06, c["grey"], bevel=0.008)
        for s in (-0.035, 0.035):
            tube([(u - 0.57, v + s, z), (u + 0.57, v + s, z)], 0.013, c["ailing" if ailing else "tube"], smooth_path=False, resolution=5)
        for s in (-0.6, 0.6):
            span(u + s - 0.012, v - 0.06, z - 0.02, u + s + 0.012, v + 0.06, z + 0.03, c["black"], bevel=0.003), tube([(u + s * 0.8, v, z + 0.05), (u + s * 0.8, v, 2.74)], 0.004, c["steel"], smooth_path=False)
        light("AREA", (u, v, z - 0.03), (50, 44, 40)[k], (0.90, 1.0, 0.85), 1.1, group="flicker" if ailing else "lamps", size_y=0.10)
        spots.append(Vector((u, v, z)))
    pipe([(0.2, -0.30, 2.62), (LONG - 0.1, -0.30, 2.62)], 0.011, c["black"])
    return spots


def inner_leaf(c):
    """The bunker's side of the hotel's door: plate steel with a wheel that no longer turns."""
    parts = [span(-0.041, -0.455, 0.004, 0.002, 0.455, 2.095, c["door"], bevel=0.003)]
    for z in (0.08, 1.02, 2.02):
        parts.append(span(0.002, -0.44, z - 0.045, 0.026, 0.44, z + 0.045, c["door"], bevel=0.006))
    for v in (-0.40, 0.40):
        parts.append(span(0.002, v - 0.04, 0.05, 0.022, v + 0.04, 2.06, c["door"], bevel=0.006))
    parts.append(studs([(0.026, v, z) for v in (-0.4, -0.2, 0, 0.2, 0.4) for z in (0.08, 1.02, 2.02)], (1, 0, 0), 0.012, c["steel"]))
    parts += wheel(Vector((0.085, 0.10, 1.32)), 0.14, 0.012, c, 5)
    parts.append(tube([(0.02, 0.36, 1.06), (0.066, 0.36, 1.06), (0.072, 0.25, 1.055)], 0.010, c["steel"], resolution=4))
    return join_leaf(parts, "door_105_inner", (0, -0.455, 0))


def rag_rug(at, long, wide, turn, mat):
    """An oval with a soft edge, lying not quite flat."""
    lay = Matrix.Translation((*at, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    rings, around, half = 26, 120, (long - wide) / 2
    points, uvs = [], []
    for j in range(rings + 1):
        r = wide / 2 * (j / rings) ** 0.8
        for k in range(around):
            a = math.tau * (k + 0.5) / around
            x, y = r * math.cos(a) + math.copysign(half, math.cos(a)), r * math.sin(a)
            edge = min(1, (wide / 2 - r) / 0.022)
            lift = 0.0015 + 0.0125 * math.sqrt(max(edge, 0)) + 0.004 * max(0, noise.noise(Vector((x * 2.1, y * 2.1, 4)))) * edge
            points.append(lay @ Vector((x, y, lift)))
            uvs.append((0.5 + x / long, 0.5 + y / wide))
    faces = [(j * around + k, j * around + (k + 1) % around, (j + 1) * around + (k + 1) % around, (j + 1) * around + k)[::-1] for j in range(rings) for k in range(around)]
    faces.append(tuple(range(around)))
    mesh_object("ragrug", points, faces, uvs, mat, 180)


def stair_door(c):
    """The steel door at the foot of the stair, as it stands when it is shut: a wheel on both sides of it."""
    u, v = STAIR_HINGE.x, STAIR_HINGE.y
    before = set(bpy.data.objects)
    wide, tall = STAIR_LEAF, DOORWAY["tall"] + 0.06
    middle = v - wide / 2
    plate(rounded(wide, tall, 0.13, centre=(middle, 0.014 + tall / 2)), 0.055, standing(u - 0.03), c["door"], bevel=0.012)
    plate(rounded(wide - 0.03, tall - 0.03, 0.12, centre=(middle, 0.014 + tall / 2)), 0.024, standing(u + 0.0095), c["rubber"], holes=(rounded(wide - 0.12, tall - 0.12, 0.08, centre=(middle, 0.014 + tall / 2)),), bevel=0.004)
    for z in (0.42, 1.04, 1.66):
        for side in (-1, 1):
            if side > 0 or z != 1.04:
                span(u - 0.03 + side * 0.026 - 0.011, middle - 0.46, z - 0.045, u - 0.03 + side * 0.026 + 0.011, middle + 0.46, z + 0.045, c["door"], bevel=0.007)
    for side in (-1, 1):
        cylinder(0.075, 0.04, (u - 0.03 + side * 0.045, middle, 1.04), c["door"], rot=(0, 90, 0), segments=40)
        cylinder(0.020, 0.10, (u - 0.03 + side * 0.075, middle, 1.04), c["steel"], rot=(0, 90, 0), segments=28)
    for z in (0.35, 1.75):
        span(u - 0.075, v - 0.30, z - 0.035, u - 0.055, v + 0.005, z + 0.035, c["door"], bevel=0.006)
        studs([(u - 0.075, v - 0.10 - 0.08 * k, z) for k in range(3)], (-1, 0, 0), 0.010, c["steel"])
    moving = [join_leaf([o for o in bpy.data.objects if o not in before], "stair_door", STAIR_HINGE)]
    hub = Vector((u - 0.03, middle, 1.04))
    before = set(bpy.data.objects)
    for side in (-1, 1):
        wheel(hub + Vector((side * 0.125, 0, 0)), 0.17, 0.013, c, 4)
    moving.append(join_leaf([o for o in bpy.data.objects if o not in before], "stair_wheel", hub))
    for obj in moving:
        obj["shy"] = True
    return moving


def house():
    c = stuff()
    shell(c), ends(c), stores(c), bunks(c), corner(c), galley(c), garden(c), air_plant(c), water(c), ready(c)
    places = desk(c)
    strips, wells = lamps(c), stair(c)
    places |= landing(c) | {"stairdoor": STAIR_HINGE, "strips": strips, "wells": wells, "vault": HINGE, "hub": C}
    rag_rug((2.02, -0.28), 2.12, 1.52, 4, c["rug"])
    return [inner_leaf(c), *stair_door(c), *vault_door(c)], places
