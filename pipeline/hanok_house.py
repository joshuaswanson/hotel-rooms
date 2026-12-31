"""The hanok's room, porch and front, for Blender."""

import numpy as np
from hanok_plan import *
from hanok_roof import *
from kit import _link
from ryokan_yard import CLIMB, join_parts, moved
from trimmings import sheet

rng = random.Random(201)
WARM = (1, 0.74, 0.46)
LOG = 0.055
ACROSS = Matrix.Rotation(math.pi / 2, 4, "Z")
UPRIGHT = Matrix.Rotation(math.pi / 2, 4, "X")


def rafter(u):
    """Height of the rafters' centre line."""
    if u > FRONT:
        return PLATE - 0.16 * (u - FRONT)
    return float(np.interp(u, [0, 1.5, 3, 4.5, FRONT], [PLATE, MIDDLE, RIDGE, MIDDLE, PLATE]))


def frame(c):
    """Posts, bowed beams, purlins and rafters, all logs."""
    pine = c["pine"]
    under = LOG + 0.1
    for v in (-HALF, -BAY, BAY, HALF):
        for u in (0.09, FRONT):
            limb((u, v, -0.05), (u, v, PLATE - under), 0.108, 0.1, pine, name="post")
        cylinder(0.17, 0.05, (FRONT, v, 0.0), c["stone"], segments=28)
    for v in (-BAY, BAY):
        limb((0.05, v, 2.79), (FRONT + 0.05, v, 2.79), 0.142, 0.128, pine, 0.085, 28, "beam")
        limb((1.35, v, 3.47), (4.65, v, 3.47), 0.105, 0.1, pine, 0.03, 24, "beam")
        for u in (1.5, 4.5):
            span(u - 0.1, v - 0.06, 2.86, u + 0.1, v + 0.06, 3.42, pine, bevel=0.012)
        plate([(-0.24, 0), (0.24, 0), (0.17, 0.2), (0.1, 0.32), (0.085, 0.68), (-0.085, 0.68), (-0.1, 0.32), (-0.17, 0.2)], 0.09, Matrix.Translation((3, v, 3.56)) @ UPRIGHT, pine, bevel=0.01)
    for u, z in ((0.05, PLATE), (1.5, MIDDLE), (3, RIDGE), (4.5, MIDDLE), (FRONT, PLATE)):
        limb((u, -HALF - 0.02, z - under), (u, HALF + 0.02, z - under), 0.102, 0.098, pine, name="purlin")
        if 0.1 < u < FRONT:
            span(u - 0.035, -HALF, z - under - 0.24, u + 0.035, HALF, z - under - 0.09, pine, bevel=0.006)
    count = round((2 * HALF) / 0.3)
    for k in range(count + 1):
        v = -HALF + 0.06 + (2 * HALF - 0.12) * k / count
        for a, b in ((0.0, 1.5), (1.5, 3), (3, 4.5), (4.5, FRONT + 0.02)):
            limb((a, v, rafter(a)), (b, v, rafter(b)), LOG, LOG * 0.94, pine, sides=14, name="rafter")
    for a, b in ((-0.05, 1.5), (1.5, 3), (3, 4.5), (4.5, FRONT + 0.03)):
        za, zb = rafter(max(a, 0)), rafter(b)
        quad([(a, -HALF - 0.1, za + 0.012), (a, HALF + 0.1, za + 0.012), (b, HALF + 0.1, zb + 0.012), (b, -HALF - 0.1, zb + 0.012)], c["wall"], "ceiling")
        lid = quad([(a, HALF + 0.3, za + 0.1), (a, -HALF - 0.3, za + 0.1), (b, -HALF - 0.3, zb + 0.1), (b, HALF + 0.3, zb + 0.1)], c["dark"], "lid")
        lid["proxy"] = True


def walls(c):
    pine, wall = c["pine"], c["wall"]
    for side in (-1, 1):
        gable = [(-0.02, 0), (FRONT + 0.06, 0), (FRONT + 0.06, PLATE), (4.5, MIDDLE), (3, RIDGE), (1.5, MIDDLE), (-0.02, PLATE)]
        holes = [[(4.14, 0.74), (5.30, 0.74), (5.30, 1.90), (4.14, 1.90)]] if side > 0 else []
        plate(gable, 0.1, Matrix.Translation((0, side * (HALF + 0.06), 0)) @ UPRIGHT, wall, holes=holes, bevel=0)
        v0, v1 = side * (HALF - 0.05), side * (HALF + 0.02)
        for z, high in ((0.0, 0.1), (HEAD, 0.13)):
            span(0.15, v0, z, FRONT - 0.09, v1, z + high, pine, bevel=0.006)
        for u in (1.5, 3.0, 4.5) if side < 0 else (1.5, 3.0):
            span(u - 0.05, v0, 0.1, u + 0.05, v1, HEAD, pine, bevel=0.006)
        for u in (1.5, 3.0, 4.5):
            span(u - 0.05, v0, HEAD + 0.13, u + 0.05, v1, rafter(u) - 0.4, pine, bevel=0.006)
        span(0.05, side * 0.5605, 0, -0.02, side * (HALF + 0.05), PLATE, wall, bevel=0)
        span(0.0, side * 0.461, 0, 0.09, side * 0.56, HEAD, pine, bevel=0.006)
        for z, high in ((0.0, 0.1), (1.12, 0.07)):
            span(0.05, side * 0.5602, z, 0.085, side * (HALF - 0.1), z + high, pine, bevel=0.005)
        collider(-0.1, side * 0.49, 0.1, side * HALF), collider(-0.1, side * (HALF - 0.04), FRONT + 0.1, side * (HALF + 0.3))
    span(-0.02, -0.4605, 2.1, 0.09, 0.4605, HEAD, pine, bevel=0.006), span(0.0, -HALF, HEAD + 0.0005, 0.095, HALF, HEAD + 0.13, pine, bevel=0.006), span(-0.02, -0.56, HEAD + 0.13, 0.05, 0.56, PLATE, wall, bevel=0)
    span(-0.02, -HALF, -0.06, FRONT + 0.05, HALF, 0.0, c["floor"], bevel=0)
    span(FRONT - 0.05, -HALF, HEAD, FRONT + 0.05, HALF, HEAD + 0.13, pine, bevel=0.006), span(FRONT - 0.035, -HALF, HEAD + 0.13, FRONT + 0.035, HALF, PLATE - 0.02, wall, bevel=0)


def side_window(c):
    """A pair of papered sashes in the east wall."""
    u0, u1, z0, z1, pine = 4.14, 5.30, 0.74, 1.90, c["pine"]
    inside, outside = HALF - 0.035, HALF + 0.125
    for u in (u0, u1 - 0.04):
        span(u, inside, z0 + 0.0401, u + 0.04, outside, z1 - 0.0401, pine, bevel=0.005)
    span(u0 - 0.05, inside - 0.02, z0 - 0.02, u1 + 0.05, outside + 0.02, z0 + 0.04, pine, bevel=0.007)
    span(u0 - 0.03, inside - 0.008, z1 - 0.04, u1 + 0.03, outside + 0.008, z1 + 0.02, pine, bevel=0.007)
    middle, wide = (u0 + u1) / 2, (u1 - u0 - 0.08) / 2
    for side in (-1, 1):
        moved(paper_leaf(wide - 0.001, z1 - z0 - 0.082, c, panel=0), Matrix.Translation((middle + side * wide / 2, HALF + 0.045, z0 + 0.041)))
        ring_pull((middle + side * 0.026, HALF + 0.026, (z0 + z1) / 2), (0, -1, 0), c, 0.022)
    span(middle - 0.015, HALF + 0.064, z0 + 0.0401, middle + 0.015, HALF + 0.08, z1 - 0.0401, pine, bevel=0.003)


def front_doors(c):
    """Closed papered doors either side of the middle bay."""
    for side in (-1, 1):
        a, b = BAY + 0.1, HALF - 0.1
        wide = (b - a) / 2
        for k in range(2):
            moved(paper_leaf(wide - 0.006, HEAD - 0.09, c), Matrix.Translation((FRONT, side * (a + wide * (k + 0.5)), 0.085)) @ ACROSS)
        for s in (-1, 1):
            ring_pull((FRONT - 0.018, side * (a + wide) + s * 0.028, 1.02), (-1, 0, 0), c)
        span(FRONT - 0.05, side * a, 0, FRONT + 0.05, side * b, 0.084, c["pine"], bevel=0.006)
        collider(FRONT - 0.08, side * (BAY - 0.1), FRONT + 0.08, side * HALF)
    span(FRONT - 0.05, -BAY + 0.1, -0.03, FRONT + 0.05, BAY - 0.1, 0.012, c["pine"], bevel=0.005)


def porch_doors(c):
    """The two leaves of the middle bay, standing open on the porch and hinged on its posts."""
    from corridor_door import join_leaf

    leaves = []
    for side, name in ((-1, "door_porch_right"), (1, "door_porch_left")):
        hinge = Vector((FRONT + 0.03, side * 0.986, 0))
        parts = paper_leaf(0.98, HEAD - 0.018, c)
        parts[-1]["probe"] = False
        parts += ring_pull((-side * 0.466, 0.018, 1.02), (0, 1, 0), c) + ring_pull((-side * 0.466, -0.018, 1.02), (0, -1, 0), c)
        shut = Matrix.Translation((FRONT + 0.03, side * 0.4935, 0.014)) @ ACROSS
        swing = Matrix.Translation(hinge) @ Matrix.Rotation(side * PORCH_SWING, 4, "Z") @ Matrix.Translation(-hinge)
        moved(parts, swing @ shut)
        if side < 0:
            cover = span(FRONT + 0.049, -0.013, 0.03, FRONT + 0.058, 0.013, HEAD - 0.012, c["pine"], bevel=0.003)
            moved([cover], swing)
            parts.append(cover)
        span(FRONT - 0.03, side * 0.955, 0.012, FRONT + 0.0135, side * 1.07, HEAD, c["pine"], bevel=0.004)
        leaves.append((join_leaf(parts, name, hinge), hinge))
    span(FRONT - 0.03, -0.955, HEAD - 0.04, FRONT + 0.0135, 0.955, HEAD + 0.01, c["pine"], bevel=0.004)
    return [leaf for leaf, _ in leaves], {"porch_hinges": [list(hinge) for _, hinge in leaves]}


def screen(c):
    """Eight folding panels: sun, moon and five peaks."""
    painting = material("fivepeaks", image="fivepeaks.jpg", rough=0.55)
    count, wide, tall, low = 8, 0.415, 1.52, 0.07
    lean = math.radians(17)
    u, v = 0.3, 3.05
    for k in range(count):
        way = Vector((math.cos(lean), -math.sin(lean) if k % 2 == 0 else math.sin(lean), 0))
        start = Vector((u, v, 0))
        end = start + way * wide
        out = Vector((way.y, -way.x, 0))
        a, b = start + way * 0.02 + out * 0.0125, end - way * 0.02 + out * 0.0125
        face = quad([(a.x, a.y, low), (b.x, b.y, low), (b.x, b.y, low + tall), (a.x, a.y, low + tall)], painting, "fold")
        for loop, (s, t) in zip(face.data.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop.uv = ((k + s) / count, t)
        middle, turn = (start + end) / 2, math.degrees(math.atan2(way.y, way.x))
        for x in (-wide / 2 + 0.011, wide / 2 - 0.011):
            box((0.02, 0.026, tall + 0.1), middle + way * x + Vector((0, 0, low - 0.03 + (tall + 0.1) / 2)), c["lacquer"], rot=(0, 0, turn), bevel=0.003)
        for z in (low - 0.012, low + tall + 0.012):
            box((wide - 0.042, 0.026, 0.026), middle + Vector((0, 0, z)), c["lacquer"], rot=(0, 0, turn), bevel=0.003)
        box((wide - 0.042, 0.018, tall), middle, c["lacquer"], rot=(0, 0, turn), bevel=0).matrix_world.translation.z = low + tall / 2
        for x in (-1, 1):
            for z in (low, low + tall):
                box((0.034, 0.03, 0.05), middle + way * x * (wide / 2 - 0.02) + Vector((0, 0, z)), c["brass"], rot=(0, 0, turn), bevel=0.002)
        u, v = end.x, end.y


def bed(c):
    """A low pine platform made up with silk quilts, its head to the painted screen."""
    u0, u1, v0, v1, top = 0.62, 2.3, 0.86, 2.86, 0.27
    pine = c["pine"]
    for u in (u0, u1 - 0.09):
        span(u, v0, 0.13, u + 0.09, v1, top, pine, bevel=0.012)
    for v in (v0, v1 - 0.09):
        span(u0 + 0.0901, v, 0.13, u1 - 0.0901, v + 0.09, top, pine, bevel=0.012)
    span(u0 + 0.09, v0 + 0.09, 0.16, u1 - 0.09, v1 - 0.09, top - 0.012, c["pale"], bevel=0)
    for u in (u0 + 0.07, u1 - 0.07):
        for v in (v0 + 0.08, v1 - 0.08):
            lathe([(0, 0), (0.034, 0), (0.05, 0.02), (0.04, 0.07), (0.058, 0.13), (0, 0.13)], (u, v, 0), pine, segments=24, smooth=60)
    a0, a1, b0, b1 = u0 + 0.07, u1 - 0.07, v0 + 0.07, v1 - 0.07
    mattress = top + 0.13
    cushion((a1 - a0, b1 - b0, 0.13), ((a0 + a1) / 2, (b0 + b1) / 2, top + 0.066), c["cream"], puff=0.2, wrinkle=0.005, resolution=34, seed=3)
    for k, u in enumerate((a0 + 0.42, a1 - 0.42)):
        pillow(Vector((u, b1 - 0.17, mattress + 0.076)), 0.56, 0.098, c["jade" if k == 0 else "gold"], 3 - 5 * k, c)
    foot, head, over = b0 - 0.03, b1 - 0.42, 0.10

    def cover(s, t, lift=0.0):
        u, v = a0 - over + (a1 - a0 + 2 * over) * s, foot + (head - foot) * t
        beyond = max(a0 - 0.005 - u, u - a1 - 0.005, 0) / over
        rim = max(min((v - foot) / 0.07, (head - v) / 0.05, (u - a0 + over) / 0.05, (a1 + over - u) / 0.05, 1), 0)
        loft = 0.06 * rim**0.5 + 0.013 * noise.noise(Vector((u * 2.4, v * 2.1, 5))) + 0.005 * noise.noise(Vector((u * 7, v * 6, 2)))
        return Vector((u, v, mattress + 0.004 + loft - 0.105 * float(smooth(0, 1, beyond)) + lift))

    sheet(cover, 80, 80, (a1 - a0 + 2 * over, head - foot), c["rose"], 0.012, "quilt")
    border = lambda s, t: cover(s, 0.86 + 0.145 * t, 0.013)
    sheet(border, 80, 14, (1.7, 0.24), c["cream"], 0.004, "quiltborder")
    stripes = material("saekdong", image="saekdong.jpg", rough=0.5)
    band = sheet(lambda s, t: cover(s, 0.74 + 0.115 * t, 0.0135), 80, 12, (1, 1), stripes, 0.004, "saekdong")
    for loop in band.data.loops:
        loop_uv = band.data.uv_layers[0].data[loop.index]
        loop_uv.uv = (loop_uv.uv.x * 3, loop_uv.uv.y)
    collider(u0 - 0.05, v0 - 0.03, u1 + 0.05, v1 + 0.5), collider(0.2, 2.75, 3.7, HALF)


def pillow(at, long, r, silk, turn, c):
    """A buckwheat bolster with embroidered ends."""
    ends = material("pillowend", image="pillowend.jpg", rough=0.55)
    profile = [(0.0, -long / 2)] + [(r * (1 - 0.06 * (2 * t - 1) ** 8), (t - 0.5) * long) for t in np.linspace(0, 1, 16)] + [(0.0, long / 2)]
    parts = [lathe([(p, z) for p, z in profile[1:-1]], (0, 0, 0), silk, rot=(0, 90, 0), segments=44, smooth=80)]
    for s in (-1, 1):
        ring = [(r * 0.94 * math.cos(a), r * 0.94 * math.sin(a)) for a in np.linspace(0, math.tau, 40, endpoint=False)]
        face = mesh_object("pillowend", [(s * long / 2, x, z) for x, z in ring], [tuple(range(40)) if s > 0 else tuple(range(39, -1, -1))], [(0.5 + 0.5 * x / r, 0.5 + 0.5 * z / r) for x, z in ring], ends, None)
        parts += [face, torus(r * 0.945, 0.005, (s * long / 2, 0, 0), c["cream"], rot=(0, 90, 0), segments=44, sides=8)]
    return moved(parts, Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Diagonal((1, 1.12, 0.84, 1)))


def wardrobe(c):
    """Black lacquer inlaid with abalone, on a stand, with brass fittings."""
    u0, u1, back, front, low, high = 0.42, 1.86, -HALF + 0.045, -HALF + 0.6, 0.16, 1.72
    black, pearl, brass = c["lacquer"], c["pearl"], c["brass"]
    span(u0, back, low, u1, front - 0.012, high, black, bevel=0.006)
    span(u0 - 0.05, back, high, u1 + 0.05, front + 0.045, high + 0.045, black, bevel=0.012)
    span(u0 + 0.01, back, high + 0.045, u1 - 0.01, front - 0.02, high + 0.075, black, bevel=0.006)
    for u in (u0 + 0.045, u1 - 0.045):
        for v in (back + 0.05, front - 0.06):
            span(u - 0.035, v - 0.035, 0, u + 0.035, v + 0.035, low, black, bevel=0.008)
    plate([(-0.67, 0.0), (0.67, 0.0), (0.67, -0.03), (0.45, -0.05), (0.3, -0.09), (0.15, -0.05), (-0.15, -0.05), (-0.3, -0.09), (-0.45, -0.05), (-0.67, -0.03)], 0.02, Matrix.Translation(((u0 + u1) / 2, front - 0.035, low)) @ UPRIGHT, black, bevel=0.003)

    def inlaid(a, z0, b, z1, u_from, v_from, u_to, v_to):
        panel = quad([(b, front - 0.0105, z0), (a, front - 0.0105, z0), (a, front - 0.0105, z1), (b, front - 0.0105, z1)], pearl, "inlay")
        for loop, (s, t) in zip(panel.data.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop.uv = (u_from + (u_to - u_from) * s, v_from + (v_to - v_from) * t)

    middle = (u0 + u1) / 2
    inlaid(u0 + 0.06, low + 0.09, middle - 0.004, high - 0.3, 0.5, 0, 1, 1), inlaid(middle + 0.004, low + 0.09, u1 - 0.06, high - 0.3, 0, 0, 0.5, 1)
    for k in range(4):
        a = u0 + 0.06 + (u1 - u0 - 0.12) * k / 4
        inlaid(a + 0.006, high - 0.27, a + (u1 - u0 - 0.12) / 4 - 0.006, high - 0.04, 0.42, 0.08, 0.96, 0.30)
        ring_pull((a + (u1 - u0 - 0.12) / 8, front - 0.009, high - 0.155), (0, 1, 0), c | {"iron": brass}, 0.022)
    cylinder(0.075, 0.004, (middle, front - 0.0085, 0.86), brass, rot=(90, 0, 0), segments=48, bevel=0.001)
    for s in (-1, 1):
        torus(0.024, 0.004, (middle + s * 0.035, front - 0.001, 0.835), brass, rot=(90, 0, 0), segments=28, sides=8)
        for z in (low + 0.22, high - 0.44):
            for k in range(3):
                box((0.06, 0.004, 0.022), (middle + s * (u1 - u0 - 0.05) / 2, front - 0.0085, z + k * 0.028), brass, bevel=0.001)
        for z in (low + 0.045, high - 0.035):
            box((0.075, 0.006, 0.075), (middle + s * ((u1 - u0) / 2 - 0.04), front - 0.0095, z), brass, bevel=0.001)
    collider(u0 - 0.08, -HALF, u1 + 0.08, front + 0.07)


def chest(c):
    """A bandaji: a plain pine blanket chest with a drop front, thick with ironwork, and a moon jar on it."""
    u0, u1, back, front, high = 2.3, 3.42, -HALF + 0.045, -HALF + 0.5, 0.86
    pine, iron = c["pine"], c["iron"]
    span(u0, back, 0.07, u1, front, high, pine, bevel=0.01), span(u0 - 0.015, back, 0, u1 + 0.015, front + 0.012, 0.07, pine, bevel=0.01)
    span(u0 + 0.004, front, 0.492, u1 - 0.004, front + 0.0015, 0.497, c["dark"], bevel=0)
    middle = (u0 + u1) / 2
    for u in (u0 + 0.16, middle, u1 - 0.16):
        fitting = [(-0.055, -0.12), (-0.03, -0.09), (-0.05, -0.05), (-0.028, 0), (-0.05, 0.05), (-0.03, 0.09), (-0.055, 0.12), (0, 0.15), (0.055, 0.12), (0.03, 0.09), (0.05, 0.05), (0.028, 0), (0.05, -0.05), (0.03, -0.09), (0.055, -0.12), (0, -0.15)]
        plate(fitting, 0.004, Matrix.Translation((u, front + 0.002, 0.495)) @ UPRIGHT, iron, bevel=0.001)
    cylinder(0.075, 0.005, (middle, front + 0.003, 0.755), iron, rot=(90, 0, 0), segments=40, bevel=0.001), box((0.085, 0.016, 0.022), (middle, front + 0.011, 0.735), c["brass"], bevel=0.004)
    for u in (u0 + 0.05, u1 - 0.05):
        for z in (0.12, 0.81):
            box((0.1, 0.004, 0.09), (u, front + 0.0015, z), iron, bevel=0.001)
    studs([(u, front + 0.0035, z) for u in np.linspace(u0 + 0.12, u1 - 0.12, 15) for z in (0.13, 0.82)], (0, 1, 0), 0.006, iron)
    jar = Vector((u0 + 0.36, (back + front) / 2, high))
    profile = [(0, 0.006), (0.07, 0.006), (0.075, 0), (0.082, 0.004), (0.088, 0.02), (0.14, 0.065), (0.178, 0.125), (0.192, 0.186), (0.186, 0.225), (0.16, 0.285), (0.115, 0.335), (0.094, 0.352), (0.094, 0.376), (0.085, 0.378), (0.082, 0.35), (0, 0.32)]
    lathe(profile, jar, c["white"], segments=64, smooth=70)
    stack = Vector((u1 - 0.3, (back + front) / 2, high))
    for k, silk in enumerate(("navy", "gold", "cream")):
        cushion((0.42 - 0.02 * k, 0.32 - 0.01 * k, 0.062), stack + Vector((0, 0, 0.033 + 0.058 * k)), c[silk], puff=0.28, wrinkle=0.004, resolution=14, seed=60 + k, rot=(0, 0, 2 * k - 2))
    collider(u0 - 0.03, -HALF, u1 + 0.03, front + 0.04)


def scroll(c):
    u, v, top, tall = 3.76, -HALF + 0.052, 2.06, 1.24
    mount = lambda s, t: Vector((u + 0.31 * (2 * s - 1), v + 0.008 * math.sin(t * math.pi), top - tall * t))
    sheet(lambda s, t: mount(1 - s, t), 6, 26, (1.2, 2.4), c["jade"], 0.002, "scroll")
    picture((u, v + 0.0125, top - tall / 2), 0.49, 1.04, (0, 1, 0), material("inkscroll", image="inkscroll.jpg", rough=0.9))
    for z, r, wide in ((top, 0.008, 0.64), (top - tall, 0.016, 0.7)):
        cylinder(r, wide, (u, v + 0.006, z), c["pine"], rot=(0, 90, 0), segments=18)
    tube([(u - 0.2, v, top), (u, v - 0.003, top + 0.13), (u + 0.2, v, top)], 0.002, c["lacquer"], resolution=1, smooth_path=False)


def paper_lamp(at, c, wide=0.24, tall=0.62, power=12.0):
    at = Vector(at)
    for x in (-1, 1):
        for y in (-1, 1):
            box((0.018, 0.018, tall), at + Vector((x * wide / 2, y * wide / 2, tall / 2)), c["pine"], bevel=0.003)
    for z in (0.1, tall * 0.55, tall - 0.012):
        for x, y, sx, sy in ((1, 0, 0.013, wide), (-1, 0, 0.013, wide), (0, 1, wide, 0.013), (0, -1, wide, 0.013)):
            box((sx, sy, 0.014), at + Vector((x * wide / 2, y * wide / 2, z)), c["pine"], bevel=0.002)
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in (-1, 1):
            box((0.008 if x else 0.007, 0.007 if x else 0.008, tall - 0.12), at + Vector((x * wide / 2 + (0 if x else k * wide / 6), y * wide / 2 + (0 if y else k * wide / 6), tall / 2 + 0.045)), c["pine"], bevel=0.001)
    box((wide - 0.022, wide - 0.022, tall - 0.12), at + Vector((0, 0, tall / 2 + 0.045)), c["glow"], bevel=0)
    light("POINT", at + Vector((0, 0, tall / 2 + 0.05)), power, WARM, 0.1)
    collider(at.x - 0.16, at.y - 0.16, at.x + 0.16, at.y + 0.16)


def hanging_lamp(c):
    """An eight-sided paper lantern on a cord from the ridge."""
    u, v, z, r, tall = 3.0, 0.0, 2.72, 0.23, 0.36
    lathe([(0.0, -tall / 2), (r * 0.94, -tall / 2), (r * 0.94, tall / 2), (0.0, tall / 2)], (u, v, z), c["glow"], segments=8, smooth=None)
    for k in range(8):
        a = k / 8 * math.tau
        box((0.016, 0.016, tall + 0.05), (u + r * math.cos(a), v + r * math.sin(a), z), c["pine"], rot=(0, 0, math.degrees(a)), bevel=0.003)
        b = (k + 0.5) / 8 * math.tau
        side = 2 * r * math.sin(math.pi / 8)
        for z_ in (-tall / 2, tall / 2):
            box((0.018, side, 0.02), (u + r * math.cos(math.pi / 8) * math.cos(b), v + r * math.cos(math.pi / 8) * math.sin(b), z + z_), c["pine"], rot=(0, 0, math.degrees(b)), bevel=0.003)
        for x in (-0.25, 0.25):
            out = r * math.cos(math.pi / 8)
            box((0.007, 0.006, tall), (u + out * math.cos(b) - x * side * math.sin(b), v + out * math.sin(b) + x * side * math.cos(b), z), c["pine"], rot=(0, 0, math.degrees(b)), bevel=0.001)
    lathe([(0.0, 0.13), (0.03, 0.12), (r + 0.05, 0.0), (r + 0.05, -0.012), (0, -0.012)], (u, v, z + tall / 2 + 0.022), c["pine"], segments=8, smooth=None)
    tube([(u, v, z + tall / 2 + 0.13), (u, v, RIDGE - 0.36)], 0.005, c["lacquer"], resolution=2, smooth_path=False)
    lathe([(0, 0), (0.02, 0), (0.026, 0.03), (0.012, 0.06), (0, 0.06)], (u, v, z - tall / 2 - 0.075), c["rose"], segments=18)
    tube([(u, v, z - tall / 2), (u, v, z - tall / 2 - 0.02)], 0.004, c["rose"], resolution=1, smooth_path=False)
    for k in range(14):
        a = k / 14 * math.tau
        tube([(u + 0.014 * math.cos(a), v + 0.014 * math.sin(a), z - tall / 2 - 0.07), (u + 0.02 * math.cos(a), v + 0.02 * math.sin(a), z - tall / 2 - 0.2)], 0.0022, c["rose"], resolution=0, smooth_path=False)
    light("POINT", (u, v, z), 62, WARM, 0.2)


def flower_mat(c):
    """Woven sedge laid over the bare middle of the floor."""
    sedge = material("hwamunseok", scan="hwamunseok", bump=0.7)
    lay = lambda s, t: Vector((3.05 + 1.44 * (s - 0.5), -0.62 + 1.92 * (t - 0.5), 0.005 + 0.004 * noise.noise(Vector((s * 3, t * 4, 1))) ** 2 + 0.007 * max(0, abs(t - 0.5) - 0.475) / 0.025))
    sheet(lay, 40, 60, (1, 1), sedge, 0.003, "mat")


def tea(c):
    """A small dog-legged table laid for Chuseok: tea, half-moon rice cakes, persimmons."""
    u, v, top = 4.5, 1.95, 0.31
    pine = c["pine"]
    plate(circle(0.36, 12), 0.022, Matrix.Translation((u, v, top - 0.011)), pine, bevel=0.005)
    for k in range(12):
        a = (k + 0.5) / 12 * math.tau
        r = 0.36 * math.cos(math.pi / 12)
        box((0.014, 2 * 0.36 * math.sin(math.pi / 12), 0.032), (u + r * math.cos(a), v + r * math.sin(a), top + 0.002), pine, rot=(0, 0, math.degrees(a)), bevel=0.004)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        path = [(u + r * math.cos(a), v + r * math.sin(a), z) for r, z in ((0.2, top - 0.022), (0.265, 0.21), (0.225, 0.09), (0.245, 0.012))]
        tube(path, 0.017, pine, resolution=4)
        b = math.radians(90 * k)
        plate([(-0.16, 0), (0.16, 0), (0.13, -0.03), (0.07, -0.05), (0, -0.032), (-0.07, -0.05), (-0.13, -0.03)], 0.012, Matrix.Translation((u + 0.155 * math.cos(b), v + 0.155 * math.sin(b), top - 0.022)) @ Matrix.Rotation(b + math.pi / 2, 4, "Z") @ UPRIGHT, pine, bevel=0.002)
        box((0.014, 0.345, 0.014), (u + 0.172 * math.cos(b), v + 0.172 * math.sin(b), 0.022), pine, rot=(0, 0, math.degrees(b)), bevel=0.003)
    collider(u - 0.36, v - 0.36, u + 0.36, v + 0.36)
    celadon = c["celadon"]
    pot = Vector((u + 0.1, v + 0.13, top))
    lathe([(0, 0), (0.042, 0), (0.066, 0.024), (0.073, 0.052), (0.06, 0.08), (0.034, 0.092), (0, 0.094)], pot, celadon, segments=48, smooth=60)
    lathe([(0, 0.09), (0.035, 0.092), (0.03, 0.102), (0.009, 0.108), (0.008, 0.115), (0.013, 0.123), (0, 0.13)], pot, celadon, segments=32, smooth=60)
    tube([pot + Vector((-0.055, -0.02, 0.045)), pot + Vector((-0.095, -0.035, 0.06)), pot + Vector((-0.112, -0.04, 0.09))], 0.011, celadon)
    tube([pot + Vector((0.05, 0.03, 0.078)), pot + Vector((0.115, 0.045, 0.09)), pot + Vector((0.115, 0.045, 0.02)), pot + Vector((0.055, 0.03, 0.024))], 0.0075, celadon)
    cup = [(0, 0.004), (0.017, 0.004), (0.02, 0), (0.024, 0.006), (0.036, 0.026), (0.041, 0.046), (0.038, 0.046), (0.032, 0.026), (0, 0.012)]
    drink = material("omija", (0.30, 0.02, 0.025), 0.06, coat=0.6)
    for x, y in ((-0.22, 0.03), (0.23, -0.06)):
        lathe(cup, (u + x, v + y, top), celadon, segments=36, smooth=60), cylinder(0.0355, 0.001, (u + x, v + y, top + 0.036), drink, segments=30, bevel=0)
    dish = Vector((u - 0.04, v - 0.12, top))
    lathe([(0, 0.004), (0.045, 0.004), (0.05, 0), (0.056, 0.008), (0.112, 0.024), (0.118, 0.03), (0.11, 0.03), (0.052, 0.013), (0, 0.012)], dish, c["white"], segments=48, smooth=60)
    doughs = [material(f"songpyeon{k}", tone, 0.35, coat=0.35) for k, tone in enumerate(((0.78, 0.74, 0.62), (0.62, 0.26, 0.30), (0.20, 0.28, 0.11), (0.72, 0.52, 0.16)))]
    spots = [(0.052 * math.cos(k * math.tau / 6), 0.052 * math.sin(k * math.tau / 6), 0.029, k * 60) for k in range(6)] + [(0.0, 0.0, 0.031, 20)] + [(0.03 * math.cos(k * math.tau / 3 + 0.5), 0.03 * math.sin(k * math.tau / 3 + 0.5), 0.054, k * 120 + 70) for k in range(3)]
    for k, (x, y, z, turn) in enumerate(spots):
        songpyeon(dish + Vector((x, y, z)), turn, doughs[k % 4])
    bowl = Vector((u - 0.13, v + 0.17, top))
    lathe([(0, 0.004), (0.035, 0.004), (0.04, 0), (0.046, 0.012), (0.082, 0.045), (0.09, 0.062), (0.084, 0.062), (0.042, 0.018), (0, 0.016)], bowl, c["brass"], segments=48, smooth=60)
    for x, y, z in ((0.032, 0.0, 0.055), (-0.02, 0.03, 0.055), (-0.02, -0.03, 0.055)):
        persimmon(bowl + Vector((x, y, z)), 0.03, c)
    for k, (x, y, turn, silk) in enumerate(((-0.72, 0.0, 4, "navy"), (0.0, -0.76, -3, "rose"), (0.76, 0.04, -5, "navy"))):
        at = Vector((u + x, v + y, 0.045))
        cushion((0.56, 0.56, 0.085), at, c[silk], rot=(0, 0, turn), puff=0.42, wrinkle=0.007, seed=40 + k)
        studs([at + Vector((0, 0, 0.037))], (0, 0, 1), 0.011, c["gold"])
    return pot + Vector((-0.112, -0.04, 0.1))


def songpyeon(at, turn, mat):
    """A half-moon rice cake, pinched along its curve."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1)
    for vertex in bm.verts:
        x, y, z = vertex.co
        crest = max(y, 0)
        vertex.co = Vector((x * 0.025, (y if y > 0 else y * 0.55) * 0.015 + 0.004 * (1 - x * x), z * 0.0125 * (1 - 0.62 * crest) + 0.0012 * crest * math.sin(x * 9)))
    mesh = bpy.data.meshes.new("songpyeon")
    bm.to_mesh(mesh)
    bm.free()
    return _link("songpyeon", mesh, place(at, (rng.uniform(-8, 8), rng.uniform(-8, 8), turn)), mat, 180)


def persimmon(at, r, c):
    skin, cap = material("persimmonskin", (0.78, 0.20, 0.018), 0.28, coat=0.35), material("persimmoncap", (0.14, 0.13, 0.05), 0.8)
    parts = [lathe([(0, -0.72), (0.45, -0.74), (0.86, -0.42), (1.0, 0.0), (0.93, 0.36), (0.62, 0.66), (0.22, 0.70), (0, 0.63)], (0, 0, 0), skin, segments=24, smooth=80, scale=r)]
    leaf = [(0.52 * abs(math.cos(2 * a)) ** 0.7 * math.cos(a) + 0.12 * math.cos(a), 0.52 * abs(math.cos(2 * a)) ** 0.7 * math.sin(a) + 0.12 * math.sin(a)) for a in np.linspace(0, math.tau, 32, endpoint=False)]
    parts += [plate([(x * r, y * r) for x, y in leaf], 0.05 * r, Matrix.Translation((0, 0, 0.72 * r)), cap, bevel=0), cylinder(0.07 * r, 0.22 * r, (0, 0, 0.8 * r), cap, segments=8, bevel=0)]
    return moved(parts, Matrix.Translation(at) @ Matrix.Rotation(rng.uniform(0, 6), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, "X"))


def gayageum(c):
    """A twelve-stringed zither on the floor, played by nobody. Returns its strings, which tremble."""
    u0, u1, v, low, half = 4.05, 5.62, -2.12, 0.1, 0.145
    wood, dark = material("paulownia", scan="palepine", tile=1.1, mapping="grain", bump=0.5), c["pine"]
    crown = lambda y: 0.03 * (1 - (y / half) ** 2)
    rows = 26
    outline = [(half * (2 * k / rows - 1)) for k in range(rows + 1)]
    vertices = []
    for u in (u0, u1):
        vertices += [(u, v + y, low + 0.05 + crown(y)) for y in outline] + [(u, v + y, low) for y in outline[::-1]]
    n = 2 * (rows + 1)
    faces = [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
    uvs = [((y - v) / 1.1, u / 1.1) for u, y, _ in vertices]
    mesh_object("gayageum", vertices, faces, uvs, wood, 35).data.validate()
    for a, b in ((u0 - 0.03, u0 + 0.025), (u1 - 0.02, u1 + 0.045)):
        plate([(y, crown(y) + 0.058) for y in outline] + [(half, -0.004), (-half, -0.004)], b - a, Matrix.Translation(((a + b) / 2, v, low)) @ CLIMB, dark, bevel=0.003)
    for u in (u0 + 0.12, u1 - 0.12):
        span(u - 0.03, v - 0.13, 0, u + 0.03, v + 0.13, low, dark, bevel=0.008)
    plate([(0, -0.05), (0.09, -0.12), (0.16, -0.08), (0.1, 0), (0.16, 0.08), (0.09, 0.12), (0, 0.05)], 0.02, Matrix.Translation((u1 + 0.045, v, low + 0.03)), dark, bevel=0.004)
    strings, places = [], []
    silk = material("silkstring", (0.72, 0.62, 0.42), 0.4)
    for k in range(12):
        y = -0.118 + 0.236 * k / 11
        bridge = u0 + 0.36 + 0.075 * k
        base, tall = low + 0.05 + crown(y), 0.052
        plate([(-0.016, 0), (-0.007, 0), (-0.004, 0.03), (0.004, 0.03), (0.007, 0), (0.016, 0), (0.005, tall), (-0.005, tall)], 0.008, Matrix.Translation((bridge, v + y, base)) @ CLIMB, dark, bevel=0.001)
        path = [(u0 - 0.002, v + y, base + 0.012), (bridge, v + y, base + tall + 0.001), (u1 + 0.002, v + y, base + 0.014)]
        fine = [Vector(path[0]).lerp(Vector(path[1]), t) for t in np.linspace(0, 1, 8)] + [Vector(path[1]).lerp(Vector(path[2]), t) for t in np.linspace(0, 1, 14)[1:]]
        strings.append(tube(fine, 0.0011 + 0.00004 * (11 - k), silk, resolution=1, smooth_path=False))
        places.append([bridge, v + y])
    collider(u0 - 0.05, v - 0.17, u1 + 0.2, v + 0.17)
    cushion((0.54, 0.54, 0.08), (5.02, v + 0.52, 0.043), c["jade"], rot=(0, 0, 5), puff=0.42, wrinkle=0.007, seed=47)
    return strings, {"strings": [[u0, v - 0.118, low], [u1, v + 0.118, low]]}


def gat(c):
    """A horsehair hat and its bead string on a peg beside the door."""
    at = Vector((0.12, -1.98, 1.74))
    hair = material("horsehair", (0.012, 0.011, 0.011), 0.6)
    tilt = Matrix.Translation(at) @ Matrix.Rotation(math.radians(82), 4, "Y")
    parts = [lathe([(0.085, 0.004), (0.24, 0.0), (0.243, 0.003), (0.24, 0.006), (0.085, 0.01), (0.075, 0.14), (0.07, 0.146), (0, 0.147)], (0, 0, 0), hair, segments=64, smooth=35)]
    moved(parts, tilt)
    cylinder(0.011, 0.14, (0.1, -1.98, 1.795), c["pine"], rot=(0, 90, 0), segments=14)
    beads = [Vector((0.135 + 0.01 * math.sin(k), -1.98 + 0.15 * math.cos(math.pi * k / 40), 1.70 - 0.42 * math.sin(math.pi * k / 40))) for k in range(41)]
    for k, p in enumerate(beads):
        sphere(0.0075 if k % 6 else 0.011, p, material("amber", (0.42, 0.13, 0.02), 0.2, coat=0.6), segments=12)


def shelf(c):
    """Two rails across the corner above the door side, holding boxes of coloured paper."""
    z = 1.62
    for v0, v1 in ((1.32, 3.12),):
        span(0.09, v0, z, 0.36, v1, z + 0.026, c["pine"], bevel=0.004)
        for v in (v0 + 0.15, v1 - 0.15):
            plate([(0, 0), (0.22, 0), (0.2, -0.03), (0.06, -0.09), (0, -0.2)], 0.026, Matrix.Translation((0.088, v, z)) @ UPRIGHT, c["pine"], bevel=0.003)
        top = z + 0.026
        for v, r, tall, silk in ((1.56, 0.105, 0.12, "rose"), (1.56, 0.08, 0.09, "gold"), (2.84, 0.1, 0.14, "navy")):
            base = top + (0.12 if silk == "gold" else 0)
            lathe([(0, 0), (r, 0), (r, tall * 0.62), (r + 0.004, tall * 0.62), (r + 0.004, tall), (0, tall)], (0.22, v, base), c[silk], segments=8, smooth=None)
        for k, v in enumerate((1.93, 2.08, 2.5)):
            books = 3 + k % 2
            for j in range(books):
                box((0.19, 0.13 if k < 2 else 0.24, 0.02), (0.215, v, top + 0.0105 + 0.0205 * j), material(f"bookcover{(j + k) % 3}", ((0.42, 0.31, 0.13), (0.10, 0.14, 0.24), (0.34, 0.24, 0.12))[(j + k) % 3], 0.8), rot=(0, 0, rng.uniform(-3, 3)), bevel=0.002)
        lathe([(0, 0), (0.035, 0), (0.05, 0.03), (0.055, 0.07), (0.03, 0.115), (0.016, 0.14), (0.022, 0.165), (0.016, 0.164), (0, 0.14)], (0.2, 2.28, top), c["celadon"], segments=40, smooth=60)


def porch(c):
    """The boarded toenmaru, its posts and its deep eaves."""
    pine, pale = c["pine"], c["pale"]
    end = HALF + 0.12
    for v in np.linspace(-end + 0.05, end - 0.05, 7):
        span(FRONT + 0.0505, v - 0.05, -0.05, PORCH - 0.1, v + 0.05, 0.0, pine, bevel=0.004)
    lines = np.linspace(-end + 0.05, end - 0.05, 7)
    for a, b in zip(lines, lines[1:]):
        u, count = FRONT + 0.0505, 10
        wide = (PORCH - 0.1 - u) / count
        for k in range(count):
            span(u + wide * k + 0.0012, a + 0.0505, -0.045, u + wide * (k + 1) - 0.0012, b - 0.0505, -0.002 + rng.uniform(-0.0012, 0.0006), pale, bevel=0.002)
    span(PORCH - 0.1, -end, -0.12, PORCH, end, 0.0, pine, bevel=0.008)
    for side in (-1, 1):
        span(FRONT + 0.05, side * end, -0.12, PORCH - 0.1, side * (end - 0.012), 0.0, pine, bevel=0.004)
    under = LOG + 0.09
    for v in (-HALF, -BAY, BAY, HALF):
        box((0.3, 0.3, 0.24), (PORCH - 0.16, v, STONE + 0.1), c["stone"], bevel=0.03, segments=3)
        limb((PORCH - 0.16, v, STONE + 0.2), (PORCH - 0.16, v, rafter(PORCH - 0.16) - under), 0.092, 0.084, pine, name="post")
        limb((FRONT, v, 2.60), (PORCH - 0.02, v, 2.56), 0.072, 0.07, pine, name="tie") if abs(v) > 2 else None
        collider(PORCH - 0.27, v - 0.1, PORCH - 0.05, v + 0.1)
    limb((PORCH - 0.16, -WING - 0.3, rafter(PORCH - 0.16) - under), (PORCH - 0.16, WING + 0.3, rafter(PORCH - 0.16) - under), 0.092, 0.088, pine, name="purlin")
    span(PORCH - 0.2, -HALF, 2.5, PORCH - 0.12, HALF, 2.61, pine, bevel=0.008)
    count = round(2 * (WING + 0.9) / 0.3)
    edge = lambda v: 0.10 * (abs(v) / (WING + 0.9)) ** 4
    for k in range(count + 1):
        v = -WING - 0.9 + 2 * (WING + 0.9) * k / count
        limb((FRONT - 0.05, v, rafter(FRONT)), (EAVE - 0.3, v, rafter(EAVE - 0.3) + edge(v)), LOG, LOG * 0.86, pine, sides=12, name="rafter")
        box((0.75, 0.062, 0.066), (EAVE - 0.33, v, rafter(EAVE - 0.33) + 0.088 + edge(v)), pine, rot=(0, 5, 0), bevel=0.006)
    steps = np.linspace(-WING - 0.95, WING + 0.95, 25)
    for a, b in zip(steps, steps[1:]):
        quad([(FRONT, b, PLATE + 0.03), (FRONT, a, PLATE + 0.03), (EAVE - 0.3, a, rafter(EAVE - 0.3) + 0.05 + edge(a)), (EAVE - 0.3, b, rafter(EAVE - 0.3) + 0.05 + edge(b))][::-1], c["wall"], "soffit")
    for side in (-1, 1):
        collider(FRONT + 0.08, side * (end - 0.02), PORCH, side * (end + 0.05))
    board(c)


def board(c):
    """The house's name over the middle bay."""
    lean = Matrix.Translation((PORCH + 0.05, 0, 2.63)) @ Matrix.Rotation(math.radians(14), 4, "Y")
    face = picture((0.0165, 0, 0), 0.72, 0.288, (1, 0, 0), material("nameboard", image="nameboard.jpg", rough=0.55))
    moved([box((0.03, 0.76, 0.33), (0, 0, 0), c["lacquer"], bevel=0.008), face], lean)


def roof(c):
    """Grey tiles in rows from a long horned ridge down to eaves that rise towards the ends."""
    half, low = WING + 1.15, rafter(EAVE - 0.3) + 0.12
    top = RIDGE + 0.62

    def front_side(s, t):
        v = (2 * s - 1) * half
        u = EAVE + (3.0 - EAVE) * t
        return (u, v, low + (top - low) * (0.62 * t + 0.38 * t * t) + 0.20 * (abs(v) / half) ** 3.2 * (1 - 0.35 * t))

    slope(front_side, 44, 21, c["tile"])
    fold = lambda s, t: (6 - front_side(s, t)[0], front_side(s, t)[1], front_side(s, t)[2])
    slope(lambda s, t: fold(1 - s, t), 44, 12, c["tile"], beats=4, ends=False)
    ridge([(3.0, v, top + 0.08 + 0.17 * (abs(v) / half) ** 3) for v in np.linspace(-half - 0.05, half + 0.05, 41)], c, 1.35, 5, 0.12)
    for side in (-1, 1):
        ridge([Vector(front_side(0.5 + side * 0.492, t)) + Vector((0, 0, 0.03)) for t in np.linspace(0.02, 1, 18)], c, 0.8, 2)
        board_ = [Vector(front_side(0.5 + side * 0.5, t)) + Vector((0, 0, -0.03)) for t in np.linspace(0, 1, 18)]
        vertices = board_ + [p - Vector((0, 0, 0.24)) for p in board_]
        mesh = bpy.data.meshes.new("barge")
        mesh.from_pydata(vertices, [], [(k, k + 1, 18 + k + 1, 18 + k) for k in range(17)])
        _link("barge", mesh, Matrix(), c["pine"], 40).modifiers.new("thick", "SOLIDIFY").thickness = 0.04
    soffit = [front_side(s, 0) for s in np.linspace(0, 1, 41)]
    mesh = bpy.data.meshes.new("eaveboard")
    mesh.from_pydata([(EAVE + 0.0, y, z - 0.03) for _, y, z in soffit] + [(EAVE + 0.0, y, z - 0.115) for _, y, z in soffit] + [(FRONT, y, PLATE + 0.14) for _, y, z in soffit], [], [(k, k + 1, 42 + k, 41 + k) for k in range(40)] + [(41 + k, 42 + k, 83 + k, 82 + k) for k in range(40)])
    _link("eaveboard", mesh, Matrix(), c["pine"], 40)


def wings(c):
    """The rooms either side, lit from within, and the kitchen hearth under two cauldrons."""
    pine, wall, stone = c["pine"], c["wall"], c["stone"]
    for side in (-1, 1):
        a, b = side * (HALF + 0.02), side * WING
        span(FRONT - 0.04, a, STONE, FRONT + 0.04, b, 3.0, wall, bevel=0), span(0.5, b, STONE, FRONT + 0.04, b + side * 0.08, 3.3, wall, bevel=0)
        limb((FRONT, b, STONE), (FRONT, b, 3.0), 0.1, 0.095, pine, name="post")
        for z in (STONE + 0.05, HEAD - 0.02, 0.42):
            span(FRONT + 0.0, a, z, FRONT + 0.075, b, z + 0.11, pine, bevel=0.006)
        middle = side * (HALF + WING) / 2
        moved(paper_leaf(1.1, 1.05, c, panel=0, glowing=True), Matrix.Translation((FRONT + 0.075, middle, 0.86 if side > 0 else 0.8)) @ ACROSS)
        for z in (0.80, 1.92) if side > 0 else (0.74, 1.86):
            span(FRONT + 0.04, middle - 0.62, z, FRONT + 0.11, middle + 0.62, z + 0.06, pine, bevel=0.005)
        light("AREA", (FRONT + 0.16, middle, 1.4), 9, WARM, 0.9, rot=(0, -90, 0), size_y=0.9)
        collider(FRONT - 0.1, a, FRONT + 0.12, b), collider(0, b, FRONT + 0.1, b + side * 0.2)
    span(FRONT, -WING - 0.35, SOIL - 0.3, TERRACE - 0.1, WING + 0.35, STONE - 0.09, stone, bevel=0.02)
    row = np.linspace(-WING - 0.4, WING + 0.4, 12)
    for a, b in zip(row, row[1:]):
        for u0, u1 in ((FRONT, 7.3), (7.3, TERRACE)):
            span(u0 + 0.004, a + 0.004, STONE - 0.09, u1 - 0.004, b - 0.004, STONE + rng.uniform(-0.004, 0.002), stone, bevel=0.012)
    box((0.5, 1.35, STEP - STONE + 0.02), (PORCH + 0.29, 0, (STEP + STONE) / 2 - 0.01), stone, bevel=0.03, segments=4)
    return hearth(c)


def hearth(c):
    clay = material("hearthclay", scan="hoebyeok", tile=1.4, mapping="world", bump=1.4)
    u, v0, v1, top = 6.62, 3.5, 5.4, 0.12
    earth = material("hearthearth", (0.30, 0.21, 0.13), 0.95)
    span(FRONT + 0.075, v0, STONE, u + 0.42, v1, top, earth, bevel=0.06, segments=5)
    span(u + 0.425, v0 + 0.42, STONE + 0.0, u + 0.45, v0 + 0.0, STONE + 0.05, clay, bevel=0.01)
    iron = c["iron"]
    fire = material("emberbed", (0.2, 0.03, 0.01), 0.9, glow=(1, 0.24, 0.04), power=7)
    lids = []
    for v in (v0 + 0.5, v1 - 0.46):
        r = 0.31
        lathe([(r + 0.07, 0.0), (r + 0.07, 0.025), (r, 0.035), (r, 0.085), (r - 0.02, 0.085), (r - 0.05, -0.02), (0, -0.06)], (u - 0.06, v, top), iron, segments=48, smooth=40)
        lathe([(r + 0.012, 0.08), (r + 0.01, 0.1), (r * 0.7, 0.15), (0.06, 0.175), (0.05, 0.2), (0.075, 0.225), (0, 0.232)], (u - 0.06, v, top), iron, segments=48, smooth=50)
        outline = [(-0.15, 0), (0.15, 0), (0.15, 0.17), (0.1, 0.25), (0, 0.28), (-0.1, 0.25), (-0.15, 0.17)]
        plate(outline, 0.012, Matrix.Translation((u + 0.419, v, STONE + 0.03)) @ CLIMB, c["dark"], bevel=0)
        plate([(x * 1.32, z * 1.2) for x, z in outline], 0.05, Matrix.Translation((u + 0.42, v, STONE + 0.0)) @ CLIMB, c["stone"], holes=[outline], bevel=0.008)
        for k in range(7):
            sphere(rng.uniform(0.018, 0.034), (u + 0.435 + rng.uniform(0, 0.03), v + rng.uniform(-0.1, 0.1), STONE + 0.05), fire, segments=10)
        for k in range(3):
            limb((u + 0.40, v - 0.05 + 0.05 * k, STONE + 0.07), (u + 0.78 + 0.05 * k, v - 0.07 + 0.09 * k, STONE + 0.035), 0.021, 0.019, c["pine"], sides=9)
        light("POINT", (u + 0.55, v, STONE + 0.2), 7, (1, 0.42, 0.13), 0.08)
        lids.append(Vector((u - 0.06, v, top + 0.24)))
    collider(FRONT, v0 - 0.03, u + 0.8, v1 + 0.03)
    return lids


def shoes(c):
    """Flowered silk slippers and white rubber ones, left on the stone."""
    def shoe(at, turn, upper, trim, size=1.0):
        rows, around = 18, 20
        vertices = []
        for k in range(rows + 1):
            t = k / rows
            x = (t - 0.5) * 0.245
            half = 0.043 * (math.sin(math.pi * min(t * 0.93 + 0.055, 1)) ** 0.55) * (1 - 0.1 * math.sin(math.pi * t))
            tall = 0.05 - 0.016 * math.sin(math.pi * min(t * 1.25, 1)) + 0.03 * max(t - 0.86, 0) / 0.14
            open_ = float(smooth(0.02, 0.1, t)) * (1 - float(smooth(0.52, 0.7, t)))
            for j in range(around + 1):
                a = math.pi * j / around
                y, z = math.cos(a), math.sin(a) ** 0.6
                height = tall * z
                if open_ > 0 and abs(y) < 0.72:
                    height = height * (1 - open_) + 0.012 * open_
                vertices.append((x, y * half, height + 0.004 + 0.012 * max(t - 0.8, 0) / 0.2))
        wide = around + 1
        faces = [(k * wide + j, (k + 1) * wide + j, (k + 1) * wide + j + 1, k * wide + j + 1) for k in range(rows) for j in range(around)]
        mesh = bpy.data.meshes.new("shoe")
        mesh.from_pydata(vertices, [], faces)
        body = _link("shoe", mesh, Matrix(), upper, 60)
        body.modifiers.new("thick", "SOLIDIFY").thickness = 0.003
        moved([body, plate([(0.128 * math.cos(a), 0.041 * math.sin(a)) for a in np.linspace(0, math.tau, 36, endpoint=False)], 0.006, Matrix.Translation((0, 0, 0.003)), trim, bevel=0.001)], Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4))
    pale = material("gomusin", (0.78, 0.78, 0.75), 0.4)
    for v, upper, trim, size in ((-0.36, c["rose"], pale, 0.92), (0.24, pale, pale, 1.06)):
        for s in (-1, 1):
            shoe((PORCH + 0.34, v + s * 0.052, STEP + 0.001), 180 + s * 4, upper, trim, size)


def silk_lantern(c):
    """Red silk over blue in a square-shouldered frame, with a tassel. Hangs from the origin."""
    silk = material("lanternsilk", image="lanternsilk.jpg", rough=0.7, glow=(1, 1, 1), power=1.5)
    rows, around, r, tall = 14, 40, 0.135, 0.36
    vertices, uvs = [], []
    for j in range(rows + 1):
        t = j / rows
        for k in range(around + 1):
            a = k / around * math.tau
            bulge = r * (0.9 + 0.1 * math.sin(math.pi * t)) * (1 - 0.018 * abs(math.sin(a * 4)))
            vertices.append((bulge * math.cos(a), bulge * math.sin(a), -0.24 - tall + tall * t)), uvs.append((k / around, t))
    parts = [mesh_object("lantern", vertices, [(j * (around + 1) + k, j * (around + 1) + k + 1, (j + 1) * (around + 1) + k + 1, (j + 1) * (around + 1) + k) for j in range(rows) for k in range(around)], uvs, silk, 60)]
    for z in (-0.24, -0.24 - tall):
        parts.append(cylinder(r * 0.93, 0.022, (0, 0, z), c["lacquer"], segments=36))
    parts += [tube([(0, 0, 0), (0, 0, -0.23)], 0.004, c["lacquer"], resolution=1, smooth_path=False), lathe([(0, 0), (0.016, 0.004), (0.022, 0.03), (0.008, 0.05), (0, 0.05)], (0, 0, -0.24 - tall - 0.075), c["gold"], segments=16)]
    for k in range(12):
        a = k / 12 * math.tau
        parts.append(tube([(0.01 * math.cos(a), 0.01 * math.sin(a), -0.24 - tall - 0.07), (0.016 * math.cos(a), 0.016 * math.sin(a), -0.24 - tall - 0.2)], 0.0022, c["gold"], resolution=0, smooth_path=False))
    return parts


def inner_leaf(c):
    """Broad planks, studded, with an iron ring."""
    from corridor_door import join_leaf

    parts = [span(-0.041, -0.4585, 0.004, -0.016, 0.4585, 2.0985, c["dark"], bevel=0)]
    edges = np.linspace(-0.455, 0.455, 5)
    for a, b in zip(edges, edges[1:]):
        parts.append(span(-0.0158, a + 0.0008, 0.004, 0.006, b - 0.0008, 2.095, c["pine"], bevel=0.003))
    for z in (0.28, 1.08, 1.82):
        parts.append(span(0.0062, -0.44, z, 0.028, 0.44, z + 0.095, c["pine"], bevel=0.006))
        parts.append(studs([(0.028, v, z + 0.0475) for v in np.linspace(-0.4, 0.4, 9)], (1, 0, 0), 0.013, c["iron"]))
    parts += ring_pull((0.007, 0.37, 0.97), (1, 0, 0), c, 0.042)
    bpy.context.view_layer.update()
    return join_leaf(parts, "door_201_inner", (0, -0.455, 0))


def house():
    """Builds it all and returns the parts that move, with the places the browser needs."""
    c = stuff()
    frame(c), walls(c), side_window(c), front_doors(c)
    screen(c), bed(c), wardrobe(c), chest(c), scroll(c), gat(c), shelf(c), hanging_lamp(c)
    paper_lamp((2.72, 2.52, 0), c), paper_lamp((5.62, -2.95, 0), c), paper_lamp((0.38, -1.16, 0), c, 0.2, 0.5, 7)
    flower_mat(c)
    spout = tea(c)
    strings, facts = gayageum(c)
    leaves, hinges = porch_doors(c)
    porch(c), roof(c)
    lids = wings(c)
    shoes(c)
    lanterns = []
    for side, name in ((1, "lantern_left"), (-1, "lantern_right")):
        at = Vector((PORCH + 0.22, side * 2.2, rafter(PORCH + 0.22) - LOG))
        lanterns.append(join_parts(silk_lantern(c), name, at))
        light("POINT", at + Vector((0, 0, -0.42)), 9, (1, 0.45, 0.25), 0.13)
        facts[name] = list(at)
    for side in (-1, 1):
        light("AREA", (FRONT - 0.07, side * (BAY + HALF) / 2, 1.35), 14, (1, 0.72, 0.5), 1.8, group="window", rot=(0, 90, 0), size_y=1.6)
    light("AREA", (4.72, HALF - 0.05, 1.32), 5, (0.75, 0.84, 1), 1.0, group="window", rot=(-90, 0, 0), size_y=1.0)
    return [inner_leaf(c), *leaves], lanterns, join_parts(strings, "strings", (0, 0, 0)), facts | hinges | {"spout": list(spout), "lids": [list(p) for p in lids], "fires": [[7.08, 4.0, STONE + 0.04], [7.08, 4.94, STONE + 0.04]]}
