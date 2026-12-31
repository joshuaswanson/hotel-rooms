"""The best room at the Silver Spur: a brass bed under roses, a washstand, and a rocker by the window.

`u` runs from the hotel's door to the window on Main Street, `v` to the left, `z` up from this floor.
"""

from corridor_door import join_leaf
from kit import *
from saloon_house import bracket_lamp, crossed, framed, oil_lamp, panelled, prop, turned, upper_sash
from saloon_plan import *
from trimmings import sheet

DEEP, RIGHT, LEFT, TOP = 4.88, -1.9, 2.63, 2.75
PANE = {"v": tuple(v - ORIGIN[1] for v in LOFT["v"]), "z": tuple(z - UPSTAIRS for z in LOFT["z"])}
WAY_OUT = ROOM["door"] - ORIGIN[1]


def shell(c):
    (a, b), (low, high) = PANE["v"], PANE["z"]
    paper_ = material("rosepaper", scan="rosepaper", tile=0.9, mapping="world", bump=0.6)
    paper = lambda *spots: span(*spots, paper_, bevel=0)
    boards = material("lodgingceiling", scan="tinceiling", tile=0.61, mapping="world", bump=0.8)
    wood = c["panel"]
    span(-0.05, RIGHT, -0.05, DEEP, LEFT, 0, c["floor"], bevel=0), span(0, RIGHT, TOP, DEEP, LEFT, TOP + 0.05, boards, bevel=0)
    paper(0, RIGHT - 0.05, 0, DEEP, RIGHT, TOP), paper(0, LEFT, 0, DEEP, LEFT + 0.05, TOP)
    paper(DEEP, RIGHT, 0, DEEP + 0.05, a, TOP), paper(DEEP, b, 0, DEEP + 0.05, LEFT, TOP), paper(DEEP, a, 0, DEEP + 0.05, b, low), paper(DEEP, a, high, DEEP + 0.05, b, TOP)
    paper(-0.05, RIGHT, 0, 0, -0.5, TOP), paper(-0.05, 0.5, 0, 0, WAY_OUT - 0.5, TOP), paper(-0.05, WAY_OUT + 0.5, 0, 0, LEFT, TOP), paper(-0.05, -0.5, 2.16, 0, 0.5, TOP), paper(-0.05, WAY_OUT - 0.5, 2.12, 0, WAY_OUT + 0.5, TOP)
    panelled(DEEP, 0, ("u", RIGHT, 1), c), panelled(DEEP, 0, ("u", LEFT, -1), c)
    panelled(a - 0.1 - RIGHT, RIGHT, ("v", DEEP, -1), c), panelled(LEFT - b - 0.1, b + 0.1, ("v", DEEP, -1), c), panelled(b - a + 0.2, a - 0.1, ("v", DEEP, -1), c, low - 0.04)
    panelled(-0.62 - RIGHT, RIGHT, ("v", 0, 1), c), panelled(WAY_OUT - 0.6 - 0.62, 0.62, ("v", 0, 1), c)
    for middle, top in ((0, 2.095), (WAY_OUT, 2.085)):
        for side in (-1, 1):
            span(-0.005, middle + side * 0.462, 0, 0.03, middle + side * 0.6, 2.2, wood, bevel=0.008)
        span(-0.005, middle - 0.68, top, 0.04, middle + 0.68, 2.28, wood, bevel=0.012)
    for side in (-1, 1):
        span(-0.1, WAY_OUT + side * 0.456, 0, 0, WAY_OUT + side * 0.5, 2.12, wood, bevel=0.004), span(-0.099, WAY_OUT + side * 0.43, 0, -0.075, WAY_OUT + side * 0.47, 2.09, wood, bevel=0.003)
    span(-0.1, WAY_OUT - 0.47, 2.078, 0, WAY_OUT + 0.47, 2.12, wood, bevel=0.004)
    crown = [(0, 0), (0, -0.11), (0.02, -0.105), (0.04, -0.07), (0.08, -0.03), (0.1, -0.02), (0.1, 0)]
    for start, end in (((0, RIGHT, TOP), (DEEP, RIGHT, TOP)), ((DEEP, RIGHT, TOP), (DEEP, LEFT, TOP)), ((DEEP, LEFT, TOP), (0, LEFT, TOP)), ((0, LEFT, TOP), (0, RIGHT, TOP))):
        moulding(crown, start, end, wood)
    collider(-0.1, RIGHT - 0.1, DEEP + 0.1, RIGHT), collider(-0.1, LEFT, DEEP + 0.1, LEFT + 0.1), collider(DEEP, RIGHT, DEEP + 0.2, LEFT)
    for v0, v1 in ((RIGHT, -0.46), (0.46, WAY_OUT - 0.46), (WAY_OUT + 0.46, LEFT)):
        collider(-0.1, v0, 0.02, v1)


def window(c):
    """The sash over the porch, looking down Main Street, with calico at its sides."""
    (a, b), (low, high), sash = PANE["v"], PANE["z"], c["panel"]
    upper_sash(FRONT + 0.1 - ORIGIN[0], a, b, low, high, sash)
    for v in (a, b):
        span(DEEP - 0.028, v - 0.09 * (v == a), low, DEEP + 0.005, v + 0.09 * (v == b), high + 0.09, sash, bevel=0.007), span(DEEP, v - 0.012 * (v == a), low, DEEP + 0.21, v + 0.012 * (v == b), high, sash, bevel=0)
    span(DEEP, a, high, DEEP + 0.21, b, high + 0.012, sash, bevel=0)
    span(DEEP - 0.035, a - 0.14, high, DEEP + 0.005, b + 0.14, high + 0.14, sash, bevel=0.01), span(DEEP - 0.1, a - 0.13, low - 0.035, DEEP + 0.21, b + 0.13, low + 0.003, sash, bevel=0.01)
    rod, u = high + 0.2, DEEP - 0.085
    tube([(u, a - 0.3, rod), (u, b + 0.3, rod)], 0.009, c["brass"], smooth_path=False)
    for v in (a - 0.31, b + 0.31):
        sphere(0.02, (u, v, rod), c["brass"], segments=16)
    for v in (a - 0.22, b + 0.22):
        tube([(DEEP, v, rod), (u, v, rod)], 0.006, c["brass"], smooth_path=False)
    calico = material("calico", scan="gingham_check", tile=0.24)
    for outer, inner in ((a - 0.27, a + 0.14), (b + 0.27, b - 0.14)):
        def drape(s, t, outer=outer, inner=inner):
            z = rod + 0.012 - (rod - 0.16) * t
            pinch = math.exp(-(((z - 0.95) / 0.4) ** 2)) * 0.45
            return Vector((u + (0.022 * (0.6 + 0.4 * t)) * math.sin(s * math.tau * 5 + 0.7 * math.sin(t * 4 + outer)), outer + (inner - outer) * (1 - pinch) * s, z))
        sheet(drape, 70, 40, (0.9, 1.9), calico, 0.003, "curtain")


def bed(c):
    """A brass bedstead, turned down, under a patchwork quilt."""
    a0, a1, deep = 2.28, 4.9, LEFT
    u0, u1, foot, head = a0 + 0.62, a0 + 2.12, LEFT - 1.99, LEFT - 0.07
    middle, brass = (u0 + u1) / 2, c["brass"]
    level = 0.56

    def end(v, tall, rise):
        for u in (u0, u1):
            tube([(u, v, 0.05), (u, v, tall)], 0.022, brass, smooth_path=False, resolution=6)
            sphere(0.037, (u, v, tall + 0.03), brass, segments=24)
            cylinder(0.03, 0.02, (u, v, tall), brass, segments=20)
            cylinder(0.026, 0.05, (u, v, 0.026), c["iron"], segments=16)
        tube([(u0, v, tall - 0.12), (u0 + 0.15, v, tall - 0.1), (middle - 0.3, v, tall + rise * 0.7), (middle, v, tall + rise), (middle + 0.3, v, tall + rise * 0.7), (u1 - 0.15, v, tall - 0.1), (u1, v, tall - 0.12)], 0.016, brass, resolution=5)
        tube([(u0, v, 0.36), (u1, v, 0.36)], 0.012, brass, smooth_path=False)
        tube([(u0, v, tall - 0.32), (u1, v, tall - 0.32)], 0.013, brass, smooth_path=False)
        for k in range(1, 8):
            u = u0 + (u1 - u0) * k / 8
            s = abs(k - 4) / 4
            tube([(u, v, 0.36), (u, v, tall + rise * (1 - s**1.6) - 0.1 * s)], 0.0075, brass, smooth_path=False, resolution=3)
            sphere(0.016, (u, v, tall - 0.32), brass, segments=14)
        torus(0.085, 0.008, (middle, v, tall - 0.12), brass, rot=(90, 0, 0), segments=32, sides=8)

    end(head, 1.28, 0.2)
    end(foot, 0.86, 0.13)
    for u in (u0 + 0.01, u1 - 0.01):
        span(u - 0.012, foot, 0.3, u + 0.012, head, 0.35, c["iron"], bevel=0.004)
    in0, in1, near, far = u0 + 0.04, u1 - 0.04, foot + 0.06, head - 0.05
    span(in0, near, 0.32, in1, far, 0.36, c["iron"], bevel=0.004)
    cushion((in1 - in0, far - near, 0.2), (middle, (near + far) / 2, level - 0.1), c["ticking"], puff=0.2, wrinkle=0.006, resolution=30, seed=4)
    for k, u in enumerate((middle - 0.35, middle + 0.35)):
        cushion((0.62, 0.42, 0.17), (u, far - 0.23, level + 0.075), c["linen"], rot=(14, 0, 4 - 8 * k), puff=0.6, wrinkle=0.014, seed=30 + k)
    patch = material("patchquilt", scan="patchquilt", tile=1.0, bump=1.3)
    q0, q1, start, stop = in0 - 0.2, in1 + 0.2, near - 0.015, far - 0.56

    def over(s, t, lift=0.0):
        u, v = q0 + (q1 - q0) * s, start + (stop - start) * t
        side = max(in0 - u, u - in1, 0) / 0.2
        across = max(min(u, in1 + 0.022), in0 - 0.022) if side else u
        drop = 0.31 * side**1.1
        loft = 0.028 * min((u - q0) / 0.06, (q1 - u) / 0.06, (v - start) / 0.05, 1) ** 0.5 if side == 0 else 0.012
        ripple = 0.011 * noise.noise(Vector((u * 2.6, v * 2.2, 2))) + 0.005 * noise.noise(Vector((u * 8, v * 7, 5)))
        bulge = 0.012 * side * math.sin(v * 9 + u) if side else 0
        return Vector((across + (bulge + 0.012 * side) * (1 if u > middle else -1), v, level + 0.018 + max(loft, 0) + ripple * (1 - side) - drop + lift))
    sheet(over, 84, 70, (0.98, 0.93), patch, 0.014, "quilt")

    def turndown(s, t):
        """The top sheet folded back over the quilt."""
        base = over(s, 1 - 0.0 - 0.17 * max(t - 0.25, 0) / 0.75, 0.0)
        curl = math.pi * min(t / 0.25, 1)
        return base + Vector((0, 0.022 * math.sin(curl), -0.012 + 0.017 * (1 - math.cos(curl))))
    sheet(turndown, 70, 20, (1.8, 0.34), c["linen"], 0.005, "turndown")
    cushion((in1 - in0 - 0.02, 0.62, 0.03), (middle, far - 0.32, level + 0.008), c["linen"], puff=0.3, wrinkle=0.004, seed=8)
    collider(u0 - 0.06, foot - 0.04, u1 + 0.06, deep)

    rug = quad([(1.15, -0.72, 0.006), (1.15, 0.64, 0.006), (3.15, 0.64, 0.006), (3.15, -0.72, 0.006)][::-1], material("westrug", scan="westrug", tile=1.0))
    turn_uv = rug.data.uv_layers[0].data
    for loop, uv in zip(turn_uv, ((1, 1), (0, 1), (0, 0), (1, 0))):
        loop.uv = uv
    stand = Vector((a0 + 0.31, deep - 0.3, 0))
    span(stand.x - 0.21, stand.y - 0.2, 0.66, stand.x + 0.21, stand.y + 0.2, 0.69, c["bar"], bevel=0.008)
    span(stand.x - 0.185, stand.y - 0.175, 0.5, stand.x + 0.185, stand.y + 0.175, 0.66, c["bar"], bevel=0.004)
    span(stand.x - 0.165, stand.y - 0.185, 0.52, stand.x + 0.165, stand.y - 0.17, 0.64, c["bar"], bevel=0.006)
    sphere(0.013, stand + Vector((0, -0.195, 0.58)), brass, segments=14)
    span(stand.x - 0.17, stand.y - 0.16, 0.18, stand.x + 0.17, stand.y + 0.16, 0.2, c["bar"], bevel=0.004)
    for x in (-1, 1):
        for y in (-1, 1):
            turned(stand + Vector((x * 0.165, y * 0.155, 0)), stand + Vector((x * 0.165, y * 0.155, 0.52)), (0.012, 0.018, 0.012, 0.02, 0.014, 0.018, 0.02), c["bar"], 14)
    oil_lamp(stand + Vector((-0.06, 0.04, 0.69)), c, 13)
    for k, (tone, thick) in enumerate((((0.16, 0.02, 0.02), 0.034), ((0.03, 0.07, 0.06), 0.028))):
        z = 0.69 + sum((0.034, 0.028)[:k])
        cover = material(f"dimenovel{k}", tone, 0.7)
        box((0.12, 0.17, thick), stand + Vector((0.1, -0.05, z + thick / 2)), cover, rot=(0, 0, 8 - 21 * k), bevel=0.003)
        box((0.114, 0.164, thick - 0.007), stand + Vector((0.103, -0.05, z + thick / 2)), material("novelpages", (0.6, 0.5, 0.33), 0.9), rot=(0, 0, 8 - 21 * k), bevel=0)
    collider(stand.x - 0.22, stand.y - 0.22, stand.x + 0.22, stand.y + 0.22)
    for boot in prop("boots", (0.36, -1.05, 0), (0, 0, 8)):
        boot["probe"] = True
    collider(0.14, -1.25, 0.54, -0.87)
    chest = Vector((a1 - 0.3, deep - 0.38, 0))
    trunk = scanned("wooden_crate_02", chest, (0, 0, 90), 0.62)
    bpy.context.view_layer.update()
    low = min((o.matrix_world @ Vector(k)).z for o in trunk for k in o.bound_box)
    for o in trunk:
        o.matrix_world.translation.z -= low
    collider(chest.x - 0.24, chest.y - 0.34, chest.x + 0.24, deep)


def inner_leaf(c):
    """The hotel door from inside: planks on ledges, with a horseshoe for luck."""
    wood = material("doorplank", scan="brown_planks_09", tile=1.6, mapping="grain")
    parts = [span(0.004, -0.446, 0.014, 0.012, 0.446, 2.088, c["iron"], bevel=0)]
    for k in range(6):
        v = -0.45 + 0.15 * k
        parts.append(span(0.0, v + 0.0015, 0.012, 0.022, v + 0.1485, 2.09, wood, bevel=0.003))
    for z in (0.22, 1.05, 1.88):
        parts.append(span(0.02, -0.43, z - 0.07, 0.044, 0.43, z + 0.07, c["bar"], bevel=0.006))
    parts.append(studs([(0.044, -0.45 + 0.15 * k + 0.075 + s * 0.03, z) for z in (0.22, 1.05, 1.88) for k in range(6) for s in (-1, 1)], (1, 0, 0), 0.007, c["iron"]))
    shoe = [Vector((0.03, 0.062 * math.sin(a), 1.53 - 0.075 * math.cos(a))) for a in [math.radians(38 + 284 * k / 20) for k in range(21)]]
    parts.append(tube([p + Vector((0, 0, 0)) for p in shoe], 0.009, c["iron"], resolution=3))
    parts.append(span(0.022, 0.31, 0.93, 0.05, 0.4, 1.2, c["dull"], bevel=0.004))
    parts.append(sphere(0.03, (0.085, 0.355, 1.06), c["brass"], segments=22))
    parts.append(cylinder(0.011, 0.05, (0.055, 0.355, 1.06), c["brass"], rot=(0, 90, 0), segments=14))
    return join_leaf(parts, "door_203_inner", (0, -0.455, 0))

def washstand(c):
    """A marble-topped stand with a basin and ewer, and a glass to shave by."""
    at, tall = Vector((1.25, RIGHT + 0.27, 0)), 0.8
    wood, china = c["bar"], material("ironstone", (0.78, 0.75, 0.68), 0.16, coat=0.8)
    u0, u1, v0, v1 = at.x - 0.45, at.x + 0.45, RIGHT + 0.05, RIGHT + 0.5
    span(u0, v0, 0.09, u1, v1, tall - 0.03, wood, bevel=0.006), span(u0 - 0.015, v0, 0, u1 + 0.015, v1 + 0.015, 0.1, wood, bevel=0.01)
    span(u0 - 0.03, v0 - 0.005, tall - 0.03, u1 + 0.03, v1 + 0.03, tall, material("washmarble", scan="white_plaster_02", tile=0.6, rough=0.2, coat=0.5), bevel=0.008)
    for k in range(2):
        a, b = u0 + 0.45 * k + 0.02, u0 + 0.45 * k + 0.43
        framed(a, b, v1, 0.12, 0.56, 1, c, "bar", 0.06), framed(a, b, v1, 0.58, 0.75, 1, c, "bar", 0.035, raised=False)
        sphere(0.013, (b - 0.05 if k == 0 else a + 0.05, v1 + 0.042, 0.42), c["brass"], segments=14), sphere(0.013, ((a + b) / 2, v1 + 0.025, 0.665), c["brass"], segments=14)
    lathe([(0, 0), (0.07, 0), (0.075, 0.012), (0.13, 0.05), (0.175, 0.105), (0.19, 0.118), (0.187, 0.123), (0.168, 0.108), (0.12, 0.055), (0.06, 0.024), (0, 0.022)], at + Vector((-0.12, 0.03, tall)), china, segments=56, name="basin")
    jug = at + Vector((0.23, 0.0, tall))
    lathe([(0, 0), (0.062, 0), (0.066, 0.01), (0.06, 0.02), (0.088, 0.06), (0.1, 0.11), (0.09, 0.165), (0.06, 0.21), (0.052, 0.24), (0.062, 0.275), (0.075, 0.29), (0.069, 0.291), (0.046, 0.245), (0, 0.235)], jug, china, segments=48, name="ewer")
    tube([jug + Vector((0.055, 0, 0.255)), jug + Vector((0.12, 0, 0.26)), jug + Vector((0.14, 0, 0.19)), jug + Vector((0.098, 0, 0.115))], 0.009, china, resolution=5)
    cotton = c["linen"]
    rail = Vector((u0 - 0.09, at.y + 0.02, 0.72))
    tube([rail + Vector((0, -0.17, 0)), rail + Vector((0, 0.17, 0))], 0.008, c["brass"], smooth_path=False)
    for v in (-0.17, 0.17):
        tube([rail + Vector((0, v, 0)), rail + Vector((0.1, v, 0))], 0.006, c["brass"], smooth_path=False)
    def towel(s, t):
        over = (t - 0.45) * 0.8
        lean = 0.012 * (1 if over > 0 else -1) * min(abs(over) / 0.012, 1)
        return rail + Vector((lean + 0.004 * math.sin(s * 11 + t * 3) * (abs(over) > 0.03), (s - 0.5) * 0.27, 0.0115 * (1 - min(abs(over) / 0.012, 1)) - max(abs(over) - 0.012, 0)))
    sheet(towel, 24, 60, (0.27, 0.8), cotton, 0.004, "towel")
    face = Vector((at.x, RIGHT + 0.02, 1.52))
    ring = [(0.2 * math.cos(t), 0.27 * math.sin(t)) for t in [math.tau * k / 64 for k in range(64)]]
    stand = Matrix(((1, 0, 0, face.x), (0, 0, -1, face.y), (0, 1, 0, face.z), (0, 0, 0, 1)))
    plate([(x * 1.17, y * 1.13) for x, y in ring], 0.036, stand, wood, holes=[ring], bevel=0.008, name="glassframe")
    glass = mesh_object("washglass", [Vector((face.x + x * 1.01, RIGHT + 0.022, face.z + y * 1.01)) for x, y in ring], [tuple(range(64))[::-1]], ring, material("washglass", (0.75, 0.74, 0.7), 0.05, 1))
    if glass.data.polygons[0].normal.y < 0:
        glass.data.flip_normals()
    glass["probe"] = True
    collider(u0 - 0.12, RIGHT, u1 + 0.03, v1 + 0.03)
    bracket_lamp((at.x + 0.42, RIGHT, 1.5), (0, 1, 0), c, 9)


def wardrobe(c):
    u0, u1, v0, v1, tall = 2.55, 3.75, RIGHT + 0.05, RIGHT + 0.56, 2.05
    wood = c["bar"]
    span(u0, v0, 0.12, u1, v1, tall, wood, bevel=0.006), span(u0 - 0.03, v0, 0, u1 + 0.03, v1 + 0.03, 0.13, wood, bevel=0.012)
    middle = (u0 + u1) / 2
    for k, (a, b) in enumerate(((u0 + 0.03, middle - 0.005), (middle + 0.005, u1 - 0.03))):
        framed(a, b, v1, 0.46, tall - 0.05, 1, c, "bar", 0.085)
        sphere(0.015, (b - 0.04 if k == 0 else a + 0.04, v1 + 0.045, 1.15), c["brass"], segments=16)
    framed(u0 + 0.03, u1 - 0.03, v1, 0.16, 0.44, 1, c, "bar", 0.05)
    for u in (middle - 0.3, middle + 0.3):
        sphere(0.015, (u, v1 + 0.04, 0.3), c["brass"], segments=16)
    crown = [(0, 0), (0.02, 0.01), (0.03, 0.05), (0.07, 0.08), (0.075, 0.11), (0, 0.11)]
    moulding(crown, (u0, v1, tall), (u1, v1, tall), wood), moulding(crown, (u0, v0, tall), (u0, v1, tall), wood), moulding(crown, (u1, v1, tall), (u1, v0, tall), wood)
    span(u0 - 0.001, v0, tall, u1 + 0.001, v1 + 0.001, tall + 0.109, wood, bevel=0)
    case = scanned("vintage_suitcase", (middle + 0.12, (v0 + v1) / 2 + 0.02, tall + 0.11), (0, 0, 0), 0.8)
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(k) for o in case for k in o.bound_box]
    for o in case:
        o.matrix_world.translation.z += tall + 0.11 - min(p.z for p in corners)
    collider(u0 - 0.03, RIGHT, u1 + 0.03, v1 + 0.03)


def by_the_window(c):
    prop("rocker", (4.05, -1.12, 0), (0, 0, 152))
    collider(3.8, -1.4, 4.35, -0.84)
    peg = 1.72
    span(0, -1.78, peg - 0.06, 0.028, -0.74, peg + 0.06, c["panel"], bevel=0.008)
    for v in (-1.63, -1.38, -1.13, -0.88):
        turned((0.02, v, peg - 0.005), (0.125, v, peg + 0.02), (0.009, 0.011, 0.009, 0.016), c["panel"], 12)
    prop("black_hat", (0.085, -1.38, peg - 0.06), (0, 78, 0), 0.82)
    bracket_lamp((0.0, 0.96, 1.72), (1, 0, 0), c, 9)
    gilt = material("giltframe", (0.55, 0.36, 0.13), 0.38, 1)
    centre, w, h, y = Vector((3.65, LEFT, 1.98)), 0.9, 0.45, LEFT
    picture(centre - Vector((0, 0.012, 0)), w, h, (0, -1, 0), material("mesapainting", rough=0.45, image="mesapainting"))
    x0, x1, z0, z1 = centre.x - w / 2, centre.x + w / 2, centre.z - h / 2, centre.z + h / 2
    for grow, thick, deep in ((0.0, 0.025, 0.022), (0.022, 0.035, 0.04)):
        p, q, s, t = x0 - grow, x1 + grow, z0 - grow, z1 + grow
        for spots in ((p - thick, y - deep, s - thick, q + thick, y, s), (p - thick, y - deep, t, q + thick, y, t + thick), (p - thick, y - deep, s, p, y, t), (q, y - deep, s, q + thick, y, t)):
            span(*spots, gilt, bevel=0.005)


def chest(c):
    """A blanket chest between the door and the bed, a folded quilt on its lid."""
    u0, u1, v0, tall, wood = 1.12, 2.17, LEFT - 0.5, 0.46, c["bar"]
    span(u0, v0, 0.08, u1, LEFT - 0.05, tall - 0.03, wood, bevel=0.006), span(u0 - 0.015, v0 - 0.015, 0, u1 + 0.015, LEFT - 0.045, 0.09, wood, bevel=0.01), span(u0 - 0.02, v0 - 0.025, tall - 0.03, u1 + 0.02, LEFT - 0.045, tall, wood, bevel=0.01)
    for k in range(3):
        a = u0 + 0.02 + (u1 - u0 - 0.04) * k / 3
        framed(a + 0.01, a + (u1 - u0 - 0.04) / 3 - 0.01, v0, 0.11, tall - 0.05, -1, c, "bar", 0.045)
    middle = (u0 + u1) / 2
    span(middle - 0.035, v0 - 0.034, 0.33, middle + 0.035, v0 - 0.02, 0.44, c["dull"], bevel=0.003)
    for k, (mat, high) in enumerate(((material("patchquilt", scan="patchquilt", tile=1.0, bump=1.3), 0.075), (c["linen"], 0.05), (material("foldedwool", scan="westrug", tile=1.0), 0.06))):
        low = tall + (0.0, 0.072, 0.12)[k]
        cushion((0.5 - 0.03 * k, 0.36 - 0.02 * k, high), (middle - 0.15, LEFT - 0.28, low + high / 2), mat, rot=(0, 0, 3 - 3 * k), puff=0.18, wrinkle=0.004, seed=50 + k)
    collider(u0 - 0.02, v0 - 0.03, u1 + 0.02, LEFT)
    picture((middle, LEFT - 0.008, 1.62), 0.42, 0.72, (0, -1, 0), material("songsheet", rough=0.9, image="poster_show"))


def gallery_door(c):
    """Four panels either side, hinged to swing into the room."""
    parts, face0, face1, wood, middle = [], -0.072, -0.03, c["bar"], WAY_OUT
    parts.append(span(face0, middle - 0.452, 0.01, face1, middle + 0.452, 2.075, wood, bevel=0.003))
    before = set(bpy.data.objects)
    for z0, z1 in ((0.03, 0.86), (0.96, 2.05)):
        for a, b in ((middle - 0.43, middle - 0.015), (middle + 0.015, middle + 0.43)):
            for u, out in ((face0, -1), (face1, 1)):
                plate([(a + 0.07, z0 + 0.07), (b - 0.07, z0 + 0.07), (b - 0.07, z1 - 0.07), (a + 0.07, z1 - 0.07)], 0.014, Matrix(((0, 0, 1, u + out * 0.003), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), wood, bevel=0.005)
    knob = middle - 0.383
    for u, out in ((face0, -1), (face1, 1)):
        span(u, knob - 0.028, 0.95, u + out * 0.004, knob + 0.027, 1.12, c["dull"], bevel=0.001)
        cylinder(0.011, 0.05, (u + out * 0.022, knob, 1.04), c["brass"], rot=(0, 90, 0), segments=14), sphere(0.028, (u + out * 0.052, knob, 1.04), c["brass"], segments=22)
    parts += [o for o in bpy.data.objects if o not in before]
    return join_leaf(parts, "door_lodging", (face1, middle + 0.452, 0))


def lodging(c):
    shell(c), window(c), bed(c), washstand(c), wardrobe(c), chest(c), by_the_window(c)
    return inner_leaf(c), gallery_door(c)
