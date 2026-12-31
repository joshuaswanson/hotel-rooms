"""What two people would need for four hundred days: food, water, air, light and something to do."""

import numpy as np
from bunker_plan import *
from kit import *
from trimmings import sheet

CANS = {}


def tin(at, turn, which, c, scale=1.0, tipped=False):
    """A tin with one of the six labels round it."""
    at = Vector(at)
    radius, high = 0.038 * scale, 0.108 * scale
    if which not in CANS:
        lift, ring = 1 - (which + 1) / 6 + 0.002, 26
        body = [(radius * math.cos(math.tau * k / ring), radius * math.sin(math.tau * k / ring)) for k in range(ring + 1)]
        points = [(x, y, z) for z in (0.006, 0.102) for x, y in body]
        uvs = [(k / ring, lift + v * (1 / 6 - 0.004)) for v in (0, 1) for k in range(ring + 1)]
        label = mesh_object("tinlabel", points, [(k, k + 1, k + ring + 2, k + ring + 1) for k in range(ring)], uvs, c["label"], 60)
        steel = lathe([(0, 0.103), (0.033, 0.103), (0.0345, 0.108), (0.0385, 0.108), (0.0388, 0.103), (0.0378, 0.102)], (0, 0, 0), c["steel"], segments=26)
        foot = lathe([(0.0378, 0.006), (0.0388, 0.005), (0.0385, 0), (0.0345, 0), (0.033, 0.004)], (0, 0, 0), c["steel"], segments=26)
        CANS[which] = [o.data for o in (label, steel, foot)]
        for o in (label, steel, foot):
            bpy.data.objects.remove(o)
    pose = Matrix.Translation(at) @ (Matrix.Translation((0, 0, radius)) @ Matrix.Rotation(math.radians(90), 4, "X") if tipped else Matrix()) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(scale, 4)
    for mesh in CANS[which]:
        obj = bpy.data.objects.new("tin", mesh.copy())
        bpy.context.scene.collection.objects.link(obj)
        obj.matrix_world = pose
        obj["keep_uv"] = True


def rack(u0, u1, v_back, deep, heights, tall, c):
    """Slotted angle and steel shelves, standing with its back to the vault."""
    front = v_back + deep
    for u in (u0, u1):
        for v in (v_back, front):
            s, t = (1 if u == u0 else -1), (1 if v == v_back else -1)
            span(u, v, 0, u + s * 0.036, v + t * 0.003, tall, c["grey"], bevel=0), span(u, v, 0, u + s * 0.003, v + t * 0.036, tall, c["grey"], bevel=0)
    for z in heights:
        span(u0, v_back, z - 0.004, u1, front, z, c["grey"], bevel=0)
        for v in (v_back, front):
            span(u0, v - 0.0015, z - 0.034, u1, v + 0.0015, z, c["grey"], bevel=0)
    for u in (u0, u1):
        tube([(u, v_back, 0.12), (u, front, 0.8)], 0.006, c["grey"], smooth_path=False, resolution=2)


def stores(c):
    """Rows of tins with gaps in them, jars, rice, water, and the list that says how much is left."""
    rng = random.Random(61)
    heights = (0.14, 0.58, 0.98, 1.36, 1.74)
    for u0, u1, tins in ((0.56, 1.72, (1, 3, 2)), (1.92, 3.08, (2, 1, 3))):
        rack(u0, u1, -1.93, 0.36, heights, 1.82, c)
        for shelf in tins:
            z, u, which = heights[shelf], u0 + 0.075, rng.randrange(6)
            while u < u1 - 0.07:
                if rng.random() < 0.2:
                    which = rng.randrange(6)
                if rng.random() > (0.10 if shelf != 3 else 0.42):
                    for row in range(3):
                        if row == 0 and rng.random() < 0.25:
                            continue
                        stacked = 2 if rng.random() < 0.55 and shelf != 3 else 1
                        for level in range(stacked):
                            tin((u + rng.gauss(0, 0.002), -1.62 - 0.088 * row, z + 0.1085 * level), rng.choice((90, 270)) + rng.gauss(0, 22), which, c)
                u += 0.083
        collider(u0 - 0.02, -2.3, u1 + 0.02, -1.55)
    for k, u in enumerate((0.78, 1.0, 1.25)):
        scanned("plastic_bottle_gallon", (u, -1.78, heights[0]), (0, 0, 90 + 13 * k))
    for u, turn in ((1.55, 4), (2.1, 94), (2.48, 88)):
        scanned("metal_jerrycan" if u > 2 else "plastic_jerrycan", (u, -1.78, heights[0]), (0, 0, turn), 0.86)
    for u in (0.8, 0.93, 1.07):
        scanned("long_life_food", (u, -1.72, heights[4]), (0, 0, 180 + 20 * (u - 0.9)), only=["milk"])
    for k, (u, colour) in enumerate(((1.24, "rice"), (1.38, "lentil"), (1.52, "bean"), (1.66, "rice"))):
        lathe([(0, 0.002), (0.05, 0.002), (0.052, 0.012), (0.052, 0.12 - 0.03 * (k % 2)), (0, 0.124 - 0.03 * (k % 2))], (u, -1.74, heights[4] + 0.003), c[colour], segments=28)
        lathe([(0.0565, 0), (0.0565, 0.15), (0.045, 0.17), (0.045, 0.186)], (u, -1.74, heights[4]), c["glass"], segments=32), cylinder(0.049, 0.022, (u, -1.74, heights[4] + 0.194), c["brass"], segments=32)
    scanned("medical_box", (2.18, -1.78, heights[4]), (0, 0, 90), 0.62), scanned("cardboard_box_01", (2.72, -1.8, heights[4]), (0, 0, 8), 0.52)
    for u, turn in ((2.76, 5), (2.9, -8)):
        scanned("can_rusted", (u, -1.64, heights[3]), (0, 0, turn), 0.8)
    picture((3.096, -1.79, 1.24), 0.30, 0.40, (1, 0, 0), material("stocksheet", image="stocksheet", rough=0.85))
    box((0.006, 0.31, 0.41), (3.09, -1.79, 1.24), c["wood"], bevel=0.001), box((0.012, 0.09, 0.02), (3.102, -1.79, 1.43), c["steel"], bevel=0.002)


def mattress(u0, u1, v0, v1, z, c, seed, lifted=False):
    before = set(bpy.data.objects)
    middle = ((u0 + u1) / 2, (v0 + v1) / 2)
    cushion((u1 - u0 - 0.05, v1 - v0 - 0.06, 0.15), (*middle, z + 0.075), c["ticking"], puff=0.16, wrinkle=0.004, seed=seed)

    def cover(blanket, reach, low, puffed, side=0.0):
        def cloth(s, t):
            u = u0 + 0.62 + (reach - 0.62) * s if not lifted else u0 + reach * s
            across = (t - 0.5) * 2
            flat, half = 0.80, (v1 - v0) / 2 + 0.012
            over = max(abs(across) - flat, 0) / (1 - flat)
            v = middle[1] + math.copysign(min(abs(across) / flat, 1) * half + 0.018 * over + 0.006 * math.sin(u * 21) * over, across)
            crease = 0.008 * noise.noise(Vector((u * 3.4, v * 5, seed))) + 0.004 * noise.noise(Vector((u * 11, v * 9, seed)))
            return Vector((u, v, z + 0.155 + puffed * (1 - abs(across) ** 6) + crease * (1 - over) - low * over**1.15))
        sheet(cloth, 70, 60, (1.5, 1.0), blanket, 0.012, "blanket")
    cover(c["linen"], 1.0, 0.13, 0.010), cover(c["wool"], u1 - u0 - 0.03, 0.21, 0.024)
    bedding = [o for o in bpy.data.objects if o not in before]
    for k in range(2):
        bedding.append(settle(pillow((0.40, 0.62, 0.13), (u0 + 0.255 + 0.05 * k, middle[1] + 0.01 * k, z + 0.30 + 0.14 * k), c["linen"] if k == 0 else c["check"], rot=(0, 6 - 18 * k, 3 - 8 * k), seed=seed + k), bedding))


def bunks(c):
    """Two up, two down, in welded tube. The lower one is made up for you."""
    u0, u1, v0, v1 = 0.62, 2.66, 0.93, 1.73
    for u in (u0, u1):
        for v in (v0, v1):
            top = 1.98 if v == v0 else 1.86
            tube([(u, v, 0), (u, v, top)], 0.021, c["olive"], smooth_path=False, resolution=6), cylinder(0.028, 0.03, (u, v, 0.015), c["rubber"], segments=20)
            sphere(0.0225, (u, v, top), c["olive"], segments=20)
        for z in (0.30, 0.62, 1.36, 1.68):
            tube([(u, v0, z), (u, v1, z)], 0.013, c["olive"], smooth_path=False, resolution=4)
    for z in (0.30, 1.36):
        for v in (v0, v1):
            tube([(u0, v, z), (u1, v, z)], 0.019, c["olive"], smooth_path=False, resolution=5)
        for k in range(9):
            tube([(u0 + 0.2 + 0.205 * k, v0, z), (u0 + 0.2 + 0.205 * k, v1, z)], 0.006, c["steel"], smooth_path=False, resolution=2)
        mattress(u0 + 0.02, u1 - 0.02, v0 + 0.02, v1 - 0.02, z + 0.015, c, 3 if z < 1 else 8)
    tube([(u0 + 0.75, v0, 1.62), (u1 - 0.55, v0, 1.62)], 0.012, c["olive"], smooth_path=False), [tube([(u, v0, 1.36), (u, v0, 1.62)], 0.012, c["olive"], smooth_path=False) for u in (u0 + 0.75, u1 - 0.55)]
    for v in (v0 - 0.03,):
        for u in (u1 - 0.42, u1 - 0.1):
            tube([(u, v, 0.02), (u, v, 1.62)], 0.014, c["olive"], smooth_path=False)
        for k in range(5):
            tube([(u1 - 0.42, v, 0.28 + 0.27 * k), (u1 - 0.1, v, 0.28 + 0.27 * k)], 0.012, c["olive"], smooth_path=False)
    scanned("old_military_crate", (1.72, 1.32, 0.005), (0, 0, 90), 0.8, only=["_a"], skip=["_b"])
    scanned("vintage_suitcase", (0.98, 1.3, 0.005), (0, 0, 92), 0.7)
    collider(u0 - 0.03, v0 - 0.02, u1 + 0.03, 2.4)
    lamp = Vector((u0 + 0.05, 1.62, 1.16))
    lathe([(0.012, 0.06), (0.05, 0.045), (0.066, -0.03), (0.062, -0.03), (0.046, 0.04)], lamp + Vector((0.10, 0, 0)), c["enamel"], rot=(0, -28, 0), segments=36)
    sphere(0.026, lamp + Vector((0.107, 0, -0.004)), c["bulb"], segments=20), tube([(u0 + 0.0, 1.62, 1.12), (u0 + 0.02, 1.62, 1.26), (u0 + 0.10, 1.62, 1.24), (u0 + 0.08, 1.62, 1.21)], 0.006, c["brass"], resolution=4)
    light("POINT", lamp + Vector((0.13, -0.02, -0.075)), 7, (1, 0.62, 0.30), 0.03)


def corner(c):
    """An old armchair, a crate for a table, and what there is to read."""
    chair = [o for o in scanned("ArmChair_01", (3.36, 1.42, 0), (0, 0, 14), 0.92) if o.type == "MESH"]
    collider(2.95, 0.98, 3.8, 2.4)
    scanned("wooden_crate_02", (3.98, 1.62, 0), (0, 0, 7), 0.8), collider(3.76, 1.34, 4.24, 2.4)
    scanned("chess_set", (3.98, 1.58, 0.335), (0, 0, 21), 0.62)
    scanned("Ukulele_01", (2.86, 1.93, 0.42), (74, 0, 100), 1.0)
    propped = pillow((0.40, 0.40, 0.15), (3.38, 1.36, 0.66), c["wool"], rot=(68, 0, 14), seed=5)
    settle(settle(propped, chair, (0.24, 0.94, -0.25)), chair, sag=0, sink=0)
    rng = random.Random(4)
    z = 0.0
    for k in range(7):
        thick = rng.uniform(0.022, 0.05)
        box((rng.uniform(0.15, 0.19), rng.uniform(0.21, 0.25), thick), (4.36, 1.82, z + thick / 2), c[rng.choice(("cloth_a", "cloth_b", "cloth_c", "cloth_d"))], rot=(0, 0, rng.uniform(-14, 14)), bevel=0.004)
        box((0.15, 0.206, thick - 0.007), (4.354, 1.817, z + thick / 2), c["pages"], rot=(0, 0, rng.uniform(-4, 4)), bevel=0)
        z += thick


def desk(c):
    """The radio, the screen that looks outside, the lamp, the log, and the map over it all."""
    u0, u1, v0, v1, top = 4.62, 6.02, 1.10, 1.78, 0.76
    span(u0, v0, top - 0.03, u1, v1, top, c["lino"], bevel=0.004), span(u0 - 0.004, v0 - 0.004, top - 0.034, u1 + 0.004, v0 + 0.01, top - 0.002, c["steel"], bevel=0.002)
    for a, b in ((u0 + 0.02, u0 + 0.44), (u1 - 0.44, u1 - 0.02)):
        span(a, v0 + 0.02, 0.03, b, v1 - 0.03, top - 0.034, c["olive"], bevel=0.008)
        for k in range(3):
            z = 0.06 + 0.222 * k
            span(a + 0.012, v0 + 0.006, z, b - 0.012, v0 + 0.024, z + 0.208, c["olive"], bevel=0.004), span((a + b) / 2 - 0.05, v0 - 0.012, z + 0.15, (a + b) / 2 + 0.05, v0 + 0.008, z + 0.165, c["steel"], bevel=0.004)
    collider(u0 - 0.03, v0 - 0.03, u1 + 0.03, 2.5)
    scanned("vintage_radio_transceiver", (5.02, 1.52, top), (0, 0, 0), 1.32)
    screen = Vector((5.62, 1.52, top))
    span(5.40, 1.36, top, 5.84, 1.74, top + 0.40, c["beige"], bevel=0.02, segments=4), span(5.48, 1.70, top + 0.05, 5.76, 1.80, top + 0.32, c["beige"], bevel=0.03)
    outline, hole = rounded(0.435, 0.395, 0.03), rounded(0.335, 0.262, 0.04, centre=(-0.028, 0.028))
    front = Matrix.Translation((5.62, 1.352, top + 0.2)) @ Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    plate(outline, 0.022, front, c["beige"], holes=(hole,), bevel=0.006)
    glass = [Vector((5.62 + 0.028 + 0.17 * a, 1.350 - 0.012 * (1 - a * a) * (1 - b * b), top + 0.228 + 0.133 * b)) for b in np.linspace(-1, 1, 9) for a in np.linspace(1, -1, 9)]
    mesh_object("screen_surface", glass, [(9 * j + i, 9 * j + i + 1, 9 * j + i + 10, 9 * j + i + 9) for j in range(8) for i in range(8)], [((k % 9) / 8, (k // 9) / 8) for k in range(81)], c["screen"])
    for k in range(4):
        cylinder(0.012, 0.018, (5.50 + 0.062 * k, 1.336, top + 0.045), c["black"], rot=(90, 0, 0), segments=20)
    scanned("desk_lamp_arm_01", (4.76, 1.62, top), (0, 0, -60), 0.92), light("SPOT", (4.98, 1.36, top + 0.40), 16, (1, 0.72, 0.42), 0.04, rot=(8, 12, 0), spot=120, blend=0.8)
    quad(((4.70, 1.15, top + 0.002), (4.92, 1.17, top + 0.002), (4.895, 1.46, top + 0.002), (4.675, 1.44, top + 0.002)), material("radiolog", image="radiolog", rough=0.85))
    cylinder(0.0042, 0.17, (4.97, 1.22, top + 0.005), c["check_red"], rot=(90, 0, 24), segments=10)
    lathe([(0, 0.004), (0.036, 0.004), (0.041, 0.01), (0.042, 0.09), (0.0395, 0.09), (0.038, 0.012), (0, 0.01)], (5.93, 1.24, top), c["mug"], segments=36), torus(0.027, 0.005, (5.882, 1.24, top + 0.05), c["mug"], rot=(90, 0, 0), segments=28)
    scanned("metal_stool_02", (5.30, 0.72, 0), (0, 0, 24)), collider(5.1, 0.52, 5.5, 0.92)
    board = 1.76
    span(4.72, board, 1.20, 5.92, board + 0.012, 1.98, c["wood"], bevel=0.003)
    picture((5.32, board - 0.003, 1.59), 1.08, 0.68, (0, -1, 0), material("survivalmap", image="survivalmap", rough=0.85))
    for u, z in ((5.84, 1.91), (4.80, 1.91), (5.84, 1.27), (4.80, 1.27), (5.30, 1.53)):
        sphere(0.007, (u, board - 0.006, z), c["check_red"], segments=12)
    return {"screen": screen, "radio": Vector((5.02, 1.5, top + 0.12))}


def duct(points, radius, c):
    pipe(points, radius, c["duct"], bend=0.24)
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        for k in range(1, int((b - a).length / 0.55) + 1):
            at = a + (b - a).normalized() * 0.55 * k
            if (b - at).length > 0.15:
                torus(radius + 0.002, 0.008, at, c["steel"], rot=[math.degrees(x) for x in (b - a).to_track_quat("Z", "Y").to_euler()], segments=40, sides=8)


def air_plant(c):
    """Clean air: three filter drums, a blower that can be cranked by hand, and the duct along the crown."""
    for k in range(3):
        u = 6.50 + 0.50 * k
        lathe([(0, 0), (0.20, 0), (0.21, 0.012), (0.21, 0.05), (0.202, 0.06), (0.202, 0.33), (0.21, 0.34), (0.21, 0.37), (0.202, 0.38), (0.202, 0.66), (0.21, 0.67), (0.21, 0.70), (0.19, 0.72), (0.09, 0.74), (0, 0.74)], (u, 1.72, 0.06), c["filter"], segments=52)
        span(u - 0.17, 1.55, 0, u + 0.17, 1.9, 0.06, c["concrete"], bevel=0.008)
        lathe([(0.2035, 0.47), (0.2045, 0.475), (0.2045, 0.525), (0.2035, 0.53)], (u, 1.72, 0.06), c["suit"], segments=52)
        tube([(u, 1.72, 0.78), (u, 1.72, 0.94)], 0.05, c["duct"], smooth_path=False, resolution=8), torus(0.055, 0.012, (u, 1.72, 0.84), c["steel"], segments=36)
    duct([(6.32, 1.72, 0.99), (7.86, 1.72, 0.99)], 0.075, c)
    at = Vector((7.02, 1.60, 1.34))
    span(6.86, 1.62, 1.06, 7.18, 1.80, 1.12, c["olive"], bevel=0.006)
    cylinder(0.20, 0.14, at + Vector((0, 0.03, 0)), c["olive"], rot=(90, 0, 0), segments=56, bevel=0.02), cylinder(0.07, 0.05, at + Vector((0, -0.06, 0)), c["steel"], rot=(90, 0, 0), segments=36)
    arm = [at + Vector((0, -0.10, 0)), at + Vector((0.02, -0.12, 0.0)), at + Vector((0.19, -0.12, -0.13)), at + Vector((0.20, -0.14, -0.135)), at + Vector((0.20, -0.26, -0.135))]
    tube(arm, 0.011, c["steel"], smooth_path=False, resolution=5), cylinder(0.019, 0.11, at + Vector((0.20, -0.205, -0.135)), c["wood"], rot=(90, 0, 0), segments=24, bevel=0.008)
    duct([(7.02, 1.66, 1.52), (7.02, 1.42, 1.98), (7.02, 0.66, 2.36), (7.02, 0.40, 2.43)], 0.075, c)
    duct([(9.38, 0.40, 2.43), (0.6, 0.40, 2.43)], 0.11, c)
    for u in (1.7, 3.6, 5.5, 8.4):
        span(u - 0.10, 0.34, 2.305, u + 0.10, 0.46, 2.325, c["black"], bevel=0.004)
        for k in range(5):
            box((0.004, 0.11, 0.022), (u - 0.075 + 0.0375 * k, 0.40, 2.305), c["steel"], rot=(0, 35, 0), bevel=0)
    for u, z in ((6.60, 1.30), (6.60, 1.52)):
        cylinder(0.062, 0.05, (u, 1.72, z), c["brass"], rot=(90, 0, 0), segments=40, bevel=0.006)
        mesh_object("dial", [(u + 0.054 * math.cos(math.tau * k / 40), 1.693, z + 0.054 * math.sin(math.tau * k / 40)) for k in range(40)], [tuple(range(40))], [(0.5 - 0.49 * math.cos(math.tau * k / 40), 0.5 + 0.49 * math.sin(math.tau * k / 40)) for k in range(40)], c["dial"])
        tube([(u, 1.75, z), (u, 1.82, z), (u, 1.80, 0.99)], 0.008, c["brass"], smooth_path=False)
    collider(6.24, 1.44, 7.9, 2.5)


def water(c):
    """Eight hundred litres, less what has been drunk, clear of the way the door to the stair swings."""
    near, far = (8.22, 1.74), (8.90, 2.06)
    for k, (u, v) in enumerate((near, far)):
        scanned("barrel_03", (u, v, 0.001), (0, 0, 50 + 70 * k), 1.0), collider(u - 0.31, v - 0.31, u + 0.31, 2.5)
    tube([(*near, 0.93), (near[0], near[1], 1.12), ((near[0] + far[0]) / 2, (near[1] + far[1]) / 2, 1.16), (*far, 1.12), (*far, 0.93)], 0.014, c["steel"], resolution=5)
    lathe([(0, 0), (0.115, 0), (0.128, 0.01), (0.138, 0.23), (0.145, 0.235), (0.145, 0.245), (0.133, 0.245), (0.124, 0.014), (0, 0.012)], (7.88, 1.20, 0), c["zinc"], segments=48)
    collider(7.72, 1.04, 8.04, 1.4)


def galley(c):
    """Two rings, a sink, a kettle that has been round the world."""
    u0, u1, v0, v1, top = 3.42, 5.02, -1.86, -1.24, 0.88
    for a, b in ((u0, u0 + 0.53), (u0 + 0.535, u0 + 1.065), (u0 + 1.07, u1)):
        span(a, v0, 0.09, b, v1 - 0.03, top - 0.04, c["olive"], bevel=0.004), span(a + 0.01, v1 - 0.034, 0.10, b - 0.01, v1 - 0.014, top - 0.05, c["vault"], bevel=0.004)
        tube([(b - 0.07, v1 - 0.014, top - 0.14), (b - 0.07, v1 + 0.012, top - 0.15), (b - 0.07, v1 + 0.012, top - 0.25), (b - 0.07, v1 - 0.014, top - 0.26)], 0.005, c["steel"], smooth_path=False)
    span(u0, v0 + 0.02, 0, u1, v1 - 0.09, 0.09, c["black"], bevel=0)
    basin = rounded(0.42, 0.36, 0.05, centre=(4.62, -1.56))
    plate(rounded(u1 - u0 + 0.03, v1 - v0 + 0.03, 0.012, centre=((u0 + u1) / 2, (v0 + v1) / 2)), 0.036, Matrix.Translation((0, 0, top - 0.018)), c["steel"], holes=(basin,), bevel=0.003)
    span(4.42, -1.73, top - 0.2, 4.82, -1.39, top - 0.19, c["steel"], bevel=0.002)
    for a, b in (((4.41, -1.74), (4.42, -1.38)), ((4.82, -1.74), (4.83, -1.38)), ((4.41, -1.74), (4.83, -1.73)), ((4.41, -1.39), (4.83, -1.38))):
        span(*a, top - 0.2, *b, top - 0.012, c["steel"], bevel=0)
    tube([(4.62, -1.81, top), (4.62, -1.81, top + 0.25), (4.62, -1.77, top + 0.31), (4.62, -1.66, top + 0.31), (4.62, -1.62, top + 0.25)], 0.011, c["steel"], resolution=6)
    for u in (3.62, 3.93):
        torus(0.07, 0.007, (u, -1.53, top + 0.032), c["black"], segments=40), cylinder(0.036, 0.018, (u, -1.53, top + 0.012), c["black"], segments=28)
        for k in range(4):
            box((0.13, 0.008, 0.012), (u + 0.045 * math.cos(math.tau * k / 4), -1.53 + 0.045 * math.sin(math.tau * k / 4), top + 0.03), c["black"], rot=(0, 0, 90 * k), bevel=0.002)
    scanned("pot_enamel_01", (3.62, -1.53, top + 0.04), (0, 0, 40)), scanned("vintage_electric_kettle", (4.20, -1.62, top), (0, 0, 130), 0.9)
    scanned("brass_pan_01", (3.93, -1.53, top + 0.04), (0, 0, 200), 0.9)
    for k, turn in enumerate((20, 160)):
        at = Vector((4.94, -1.42 - 0.11 * k, top))
        lathe([(0, 0.004), (0.036, 0.004), (0.041, 0.01), (0.042, 0.09), (0.0395, 0.09), (0.038, 0.012), (0, 0.01)], at, c["mug"], segments=36), torus(0.027, 0.005, at + Vector((0.046 * math.cos(turn), 0.046 * math.sin(turn), 0.05)), c["mug"], rot=(90, 0, turn), segments=28)
    collider(u0 - 0.02, -2.4, u1 + 0.02, v1 + 0.02)
    shelf = 1.42
    span(u0 + 0.05, -1.99, shelf - 0.02, u1 - 0.05, -1.76, shelf, c["wood"], bevel=0.003)
    for u in (u0 + 0.2, u1 - 0.2):
        tube([(u, -1.78, shelf - 0.02), (u, -2.03, shelf - 0.24)], 0.008, c["black"], smooth_path=False)
    for k, u in enumerate((3.6, 3.71, 3.83, 4.0, 4.09, 4.3, 4.4, 4.62)):
        tin((u, -1.86, shelf), 90 + 37 * k, (k * 5) % 6, c)


def seedling(at, size, seed, c):
    """A lettuce, or something trying to be one."""
    rng = random.Random(seed)
    for k in range(11):
        turn, reach = k * 137.5 + rng.uniform(-14, 14), size * (1 - 0.055 * k) * rng.uniform(0.85, 1.1)
        lift = 0.22 + 0.085 * k
        frame = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")

        def leaf(s, t, reach=reach, lift=lift, k=k):
            along, across = t, (s - 0.5) * 2
            wide = 0.36 * reach * math.sin(math.pi * min(along * 0.86 + 0.14, 1)) ** 0.7
            frill = 0.10 * reach * abs(across) ** 2 * math.sin(along * 17 + across * 4 + k)
            return frame @ Vector((reach * along * math.cos(lift * 1.1), wide * across, 0.012 + reach * (along * math.sin(lift * 1.1) - 0.30 * along**2.6 * (1.2 - lift)) + frill + 0.12 * reach * across * across))
        sheet(leaf, 8, 10, (0.12, 0.12), c["lettuce"], 0, "lettuce")


def garden(c):
    """Green things under a violet lamp."""
    u0, u1 = 5.46, 6.86
    heights = (0.34, 1.06)
    rack(u0, u1, -1.94, 0.52, (*heights, 1.76), 1.80, c), collider(u0 - 0.02, -2.4, u1 + 0.02, -1.4)
    for shelf, z in enumerate(heights):
        for k in range(3):
            a = u0 + 0.05 + 0.445 * k
            for x0, y0, x1, y1 in ((a, -1.90, a + 0.42, -1.888), (a, -1.472, a + 0.42, -1.46), (a, -1.90, a + 0.012, -1.46), (a + 0.408, -1.90, a + 0.42, -1.46)):
                span(x0, y0, z, x1, y1, z + 0.09, c["black"], bevel=0.002)
            span(a + 0.01, -1.89, z + 0.004, a + 0.41, -1.47, z + 0.074, c["soil"], bevel=0.01)
            for i in range(3):
                for j in range(3):
                    if (i * 3 + j + k + shelf) % 7:
                        seedling((a + 0.08 + 0.13 * i, -1.82 + 0.14 * j, z + 0.07), 0.075 + 0.045 * ((i + 2 * j + k) % 3) + 0.02 * shelf, 100 * shelf + 10 * k + 3 * i + j, c)
        top = z + 0.62
        for v in (-1.80, -1.56):
            span(u0 + 0.08, v - 0.03, top, u1 - 0.08, v + 0.03, top + 0.03, c["zinc"], bevel=0.004), tube([(u0 + 0.10, v, top - 0.012), (u1 - 0.10, v, top - 0.012)], 0.012, c["violet"], smooth_path=False)
        light("AREA", ((u0 + u1) / 2, -1.68, top - 0.035), 11, (0.86, 0.22, 1.0), 1.2, size_y=0.34)
    lathe([(0, 0), (0.09, 0), (0.095, 0.01), (0.095, 0.19), (0.088, 0.2), (0.06, 0.205), (0.055, 0.2)], (6.62, -1.72, 1.76), c["zinc"], segments=40)


def suit(at, out, colour, size, seed, c):
    """A sealed suit hung up by its hood, with nobody in it."""
    at, out = Vector(at), Vector(out).normalized()
    side = Vector((0, 0, 1)).cross(out)

    def fold(x, z):
        return 0.030 * noise.noise(Vector((x * 9, z * 2.4, seed))) + 0.014 * noise.noise(Vector((x * 22, z * 7, seed + 5)))

    def cloth(profile, centre, scale, name, columns=64, rows=56):
        """`profile` gives (drop, half width, half depth) from top to bottom; `centre` where the middle has swung to."""
        def point(s, t):
            k = min(int(t * (len(profile) - 1)), len(profile) - 2)
            mix = t * (len(profile) - 1) - k
            mix = mix * mix * (3 - 2 * mix) * 0.5 + mix * 0.5
            drop, wide, deep = [p + (q - p) * mix for p, q in zip(profile[k], profile[k + 1])]
            a, (off, ahead) = math.tau * s, centre(t)
            x, y = off + wide * math.cos(a), ahead + deep * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.7)
            crease = fold(x + (3 if math.sin(a) > 0 else 0), drop) * min(t * 6, 1)
            return at + (side * (x + crease * 0.5 * math.cos(a)) + out * max(y + crease, 0.012) + Vector((0, 0, -drop))) * size
        sheet(point, columns, rows, scale, colour, 0.003, name)

    cloth([(0.0, 0.012, 0.012), (0.03, 0.075, 0.040), (0.12, 0.112, 0.066), (0.22, 0.108, 0.062), (0.29, 0.082, 0.050), (0.33, 0.128, 0.056), (0.40, 0.196, 0.064), (0.60, 0.206, 0.066), (0.80, 0.198, 0.062), (0.98, 0.200, 0.060), (1.06, 0.170, 0.044)], lambda t: (0, 0.075), (1.2, 1.2), "suit")
    visor = [(0.082 * math.cos(math.tau * k / 40), 0.048 * math.sin(math.tau * k / 40)) for k in range(40)]
    frame = Matrix.Translation(at + (out * 0.142 + Vector((0, 0, -0.145))) * size) @ Matrix((side, Vector((0, 0, 1)), out)).transposed().to_4x4() @ Matrix.Rotation(math.radians(12), 4, "X") @ Matrix.Scale(size, 4)
    plate(visor, 0.010, frame, c["rubber"], bevel=0.003), plate([(x * 0.86, y * 0.80) for x, y in visor], 0.014, frame, c["visor"], bevel=0.003)
    tube([at + (out * 0.147 + Vector((0, 0, -0.34))) * size, at + (out * 0.150 + Vector((0, 0, -0.70))) * size, at + (out * 0.142 + Vector((0, 0, -1.02))) * size], 0.006, c["rubber"], resolution=3)
    for s in (-1, 1):
        cloth([(0.365, 0.030, 0.030), (0.42, 0.062, 0.050), (0.60, 0.060, 0.046), (0.76, 0.055, 0.042), (0.95, 0.048, 0.040)], lambda t, s=s: (s * (0.165 + 0.085 * min(t * 2.2, 1) ** 0.7), 0.085 + 0.02 * t), (0.4, 0.6), "sleeve", 32, 36)
        cloth([(0.985, 0.090, 0.058), (1.10, 0.104, 0.056), (1.30, 0.094, 0.050), (1.52, 0.088, 0.048), (1.60, 0.080, 0.046)], lambda t, s=s: (s * (0.092 + 0.012 * t), 0.075), (0.55, 0.7), "leg", 36, 36)
        glove = at + (side * (s * 0.252) + out * 0.105 + Vector((0, 0, -1.00))) * size
        sphere(0.050 * size, glove, c["rubber"], scale=(0.75, 0.55, 1.25), segments=24)
        for k in range(4):
            tube([glove + side * ((k - 1.5) * 0.017) - Vector((0, 0, 0.035)), glove + side * ((k - 1.5) * 0.020) + out * 0.012 - Vector((0, 0, 0.115 - 0.008 * abs(k - 1.5)))], 0.0088, c["rubber"], smooth_path=False, resolution=3)
    tube([at + Vector((0, 0, 0.0)) - out * 0.02, at + out * 0.06, at + out * 0.085 + Vector((0, 0, 0.035))], 0.007, c["steel"])


def ready(c):
    """Everything for going up, on hooks by the way out."""
    rail = Vector((0, -1.93, 1.72))
    span(7.10, rail.y - 0.02, rail.z - 0.05, 9.05, rail.y + 0.005, rail.z + 0.05, c["wood"], bevel=0.004)
    suit((7.44, rail.y, rail.z + 0.02), (0, 1, 0), c["suit"], 1.0, 1, c), suit((8.06, rail.y, rail.z + 0.02), (0, 1, 0), c["suit"], 0.93, 4, c)
    for k, u in enumerate((8.52, 8.86)):
        cylinder(0.006, 0.09, (u, rail.y + 0.04, rail.z), c["steel"], rot=(80, 0, 0), segments=12)
    scanned("old_gas_mask", (8.55, rail.y + 0.12, rail.z - 0.36), (0, 0, 90), 1.0), scanned("bolt_action_rifle_7_62", (8.93, -1.62, 0.62), (0, -84, 90), 1.0, skip=["bullet"])
    scanned("rubber_boots", (7.45, -1.62, 0), (0, 0, 172))
    scanned("ammo_box", (8.58, -1.66, 0), (0, 0, 80)), scanned("pastic_torch_6v", (8.58, -1.66, 0.165), (0, 0, 30), 0.9), scanned("crowbar_01", (9.14, -1.55, 0.02), (0, -80, 70))
    collider(7.1, -2.4, 9.1, -1.36)
