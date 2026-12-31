"""The Silver Spur: bar, piano, poker table and stove, under a gallery with a stair down from the rooms."""

import json

from corridor_door import join_leaf
from elevator import lettering
from kit import *
from ryokan_yard import join_parts, moved
from saloon_plan import *
from trimmings import sheet

FLAME = (1.0, 0.56, 0.22)
BAR = {"u": (2.3, 7.5), "v": (-2.98, -2.36), "top": 1.09}
TABLE = Vector((5.55, 1.55, 0))
PIANO = Vector((7.2, HALF - 0.385, 0))
STOVE = Vector((4.25, 3.55, 0))
rng = random.Random(11)
flames = []


def stuff():
    glass = lambda name, colour: material(name, colour, 0.06, coat=1.0)
    return {
        "floor": material("saloonfloor", scan="plank_flooring_02", tile=2.2, mapping="world", bump=1.2),
        "panel": material("saloonpanel", scan="lacquered_cherry_wood", tile=1.4, mapping="grain", bump=0.6, coat=0.25),
        "bar": material("barmahogany", scan="lacquered_cherry_wood", tile=1.1, mapping="grain", bump=0.5, coat=0.6),
        "rough": material("saloonbeam", scan="old_wood_floor", tile=1.6, mapping="grain"),
        "paper": material("damask", scan="damask", tile=0.52, mapping="world", bump=0.6),
        "tin": material("tinceiling", scan="tinceiling", tile=0.61, mapping="world", bump=1.0),
        "brass": material("saloonbrass", (0.78, 0.52, 0.20), 0.24, 1),
        "dull": material("agedbrass", (0.52, 0.34, 0.14), 0.42, 1),
        "iron": material("stoveiron", (0.028, 0.027, 0.028), 0.5, 0.6),
        "velvet": material("redvelvet", (0.30, 0.012, 0.018), 0.9),
        "baize": material("baize", scan="baize", tile=1.0),
        "linen": material("saloonlinen", scan="rough_linen", tile=0.5),
        "ticking": material("mattressticking", scan="rough_linen", tile=0.35),
        "leather": material("cardleather", scan="brown_leather", tile=0.5),
        "rope": material("lariat", (0.42, 0.29, 0.14), 0.9),
        "amber": glass("whiskeyamber", (0.30, 0.10, 0.015)), "green": glass("bottlegreen", (0.02, 0.075, 0.03)), "brown": glass("bottlebrown", (0.055, 0.018, 0.006)), "clear": glass("ginglass", (0.36, 0.42, 0.40)),
        "cork": material("bottlecork", (0.38, 0.23, 0.11), 0.9),
        "ivory": material("ivorykeys", (0.80, 0.73, 0.56), 0.3, coat=0.3), "ebony": material("ebonykeys", (0.012, 0.011, 0.011), 0.28, coat=0.4),
        "chimney": material("glass_chimney", (0.95, 0.97, 1), 0.02, alpha=0.1),
        "gold": material("goldcoin", (0.95, 0.62, 0.16), 0.25, 1),
        "horn": material("longhorn", (0.62, 0.50, 0.34), 0.45, coat=0.2), "hornend": material("horntip", (0.06, 0.04, 0.03), 0.35, coat=0.3),
        "tumbler": material("shotglass", (0.55, 0.50, 0.42), 0.05, coat=1.0),
        "ash": material("ceramicash", (0.45, 0.42, 0.36), 0.4),
        "glow": material("stoveglow", (1, 0.3, 0.06), 0.6, glow=(1.0, 0.26, 0.04), power=9.0),
        "copper": material("copperpot", (0.66, 0.27, 0.12), 0.34, 1),
    }


def prop(name, at, rot=(0, 0, 0), scale=1.0):
    """One of the borrowed models that west_props.py prepared, standing on `at` and facing +u."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(BUILD / "west" / f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    kept = [o for o in fresh if o.type == "MESH"]
    bpy.context.view_layer.update()
    for obj in kept:
        obj.matrix_world = place(at, rot, scale) @ obj.matrix_world
        obj["keep_uv"] = obj["scan"] = True
        for slot in obj.material_slots:
            slot.material["unlit"] = False
    for obj in fresh:
        if obj not in kept:
            bpy.data.objects.remove(obj)
    return kept


def turned(foot, head, radii, mat, segments=14):
    """A turned spindle between two points; radii are spread evenly from foot to head."""
    foot, head = Vector(foot), Vector(head)
    axis = head - foot
    steps = 5 * (len(radii) - 1)
    profile = [(0, 0)]
    for k in range(steps + 1):
        t = k / steps * (len(radii) - 1)
        i = min(int(t), len(radii) - 2)
        f = (1 - math.cos((t - i) * math.pi)) / 2
        profile.append((radii[i] * (1 - f) + radii[i + 1] * f, axis.length * k / steps))
    profile.append((0, axis.length))
    obj = lathe(profile, (0, 0, 0), mat, segments=segments, name="spindle")
    obj.matrix_world = Matrix.LocRotScale(foot, axis.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    return obj


def seat(at, turn, tall, c, back=True, mat="bar"):
    """A saloon chair, or with a higher seat and no back, a bar stool."""
    wood, r = c[mat], 0.21 if back else 0.17
    parts = [lathe([(0, tall - 0.034), (r * 0.9, tall - 0.034), (r, tall - 0.022), (r, tall - 0.008), (r * 0.94, tall), (r * 0.5, tall - 0.009), (0, tall - 0.011)], (0, 0, 0), wood, segments=40, name="seat")]
    feet = []
    for a in (45, 135, 225, 315):
        t = math.radians(a)
        top, foot = Vector((r * 0.68 * math.cos(t), r * 0.68 * math.sin(t), tall - 0.03)), Vector((r * 1.12 * math.cos(t), r * 1.12 * math.sin(t), 0))
        feet.append((foot, top))
        parts.append(turned(foot, top, (0.011, 0.015, 0.013, 0.021, 0.015, 0.023, 0.016, 0.014), wood))
    for height, pairs in ((0.28, ((0, 1), (2, 3))), (0.36, ((1, 2), (3, 0)))) if back else ((0.22, ((0, 1), (2, 3))), (0.29, ((1, 2), (3, 0))), (0.5, ((0, 1), (2, 3)))):
        for i, j in pairs:
            a, b = (feet[k][0].lerp(feet[k][1], height / tall) for k in (i, j))
            parts.append(turned(a, b, (0.008, 0.013, 0.008), wood, 10))
    if back:
        high = 0.88
        rail = lambda s: Vector((-0.165 - 0.075 * math.cos(s * 1.15), 0.205 * math.sin(s * 1.15) / math.sin(1.15), 0))
        for k in range(7):
            s = -1 + 2 * k / 6
            low = Vector((-0.155 * math.cos(s * 0.95), 0.165 * math.sin(s * 0.95) / math.sin(0.95), tall - 0.012))
            parts.append(turned(low, rail(s * 0.93) + Vector((0, 0, high - 0.05)), (0.014, 0.017, 0.012, 0.016, 0.012) if abs(s) == 1 else (0.006, 0.009, 0.006, 0.008, 0.006), wood, 10))
        lines, faces, count = [], [], 24
        for k in range(count + 1):
            s = -1.06 + 2.12 * k / count
            rise = 0.028 * math.cos(s * 1.4)
            for out, up in ((-0.011, 0), (0.011, 0), (0.013, 0.05), (0.008, 0.082 + rise), (-0.008, 0.082 + rise), (-0.013, 0.05)):
                p = rail(s)
                lines.append(p + p.normalized() * -out + Vector((0, 0, high - 0.06 + up)))
        for k in range(count):
            faces += [(k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i) for i in range(6)]
        faces += [tuple(range(6))[::-1], tuple(range(count * 6, count * 6 + 6))]
        crest = mesh_object("crest", lines, faces, [(p.y / 1.1, p.z / 1.1) for p in lines], wood, 35)
        bm = bmesh.new()
        bm.from_mesh(crest.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(crest.data)
        bm.free()
        parts.append(crest)
    collider(at[0] - 0.17, at[1] - 0.17, at[0] + 0.17, at[1] + 0.17)
    return moved(parts, place(at, (0, 0, turn)))


def oil_lamp(at, c, power=9.0, size=1.0, foot=True):
    """A brass font, a burner and a glass chimney with the flame's light in it."""
    at = Vector(at)
    put = lambda profile, mat, name="lamp": lathe([(r * size, z * size) for r, z in profile], at, mat, segments=28, name=name)
    if foot:
        put([(0, 0), (0.062, 0), (0.064, 0.008), (0.05, 0.016), (0.02, 0.03), (0.013, 0.06), (0.018, 0.075), (0.045, 0.09), (0.06, 0.115), (0.056, 0.142), (0.03, 0.156), (0.02, 0.16), (0, 0.16)], c["brass"])
    else:
        put([(0, 0.085), (0.02, 0.087), (0.045, 0.095), (0.058, 0.118), (0.054, 0.142), (0.03, 0.156), (0.02, 0.16), (0, 0.16)], c["brass"])
    put([(0.02, 0.158), (0.026, 0.162), (0.026, 0.178), (0.034, 0.182), (0.034, 0.19), (0, 0.19)], c["dull"])
    put([(0.024, 0.19), (0.034, 0.212), (0.037, 0.235), (0.03, 0.265), (0.021, 0.29), (0.019, 0.35), (0.021, 0.355)], c["chimney"], "chimney")
    flames.append(at + Vector((0, 0, 0.196 * size)))
    light("POINT", at + Vector((0, 0, 0.24 * size)), power * 2.6, FLAME, 0.035)


def bracket_lamp(at, facing, c, power=8.0):
    at, facing = Vector(at), Vector(facing)
    side = Vector((0, 0, 1)).cross(facing)
    disc = lathe([(0, 0), (0.05, 0), (0.05, 0.01), (0.035, 0.018), (0, 0.018)], (0, 0, 0), c["brass"], name="rose")
    disc.matrix_world = Matrix.LocRotScale(at, facing.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    tube([at + facing * 0.01, at + facing * 0.07 + Vector((0, 0, -0.05)), at + facing * 0.15 + Vector((0, 0, -0.03)), at + facing * 0.15 + Vector((0, 0, 0.03))], 0.007, c["brass"], resolution=3)
    shine = lathe([(0, 0), (0.055, 0.004), (0.085, 0.02)], (0, 0, 0), c["brass"], name="reflector")
    shine.matrix_world = Matrix.LocRotScale(at + facing * 0.045 + Vector((0, 0, 0.17)), facing.to_track_quat("Z", "Y"), Vector((1, 1, 1)))
    shine.modifiers.new("thick", "SOLIDIFY").thickness = 0.002
    oil_lamp(at + facing * 0.15 + Vector((0, 0, -0.06)), c, power, 1.0, foot=False)


BOTTLES = {
    "round": [(0, 0), (0.036, 0), (0.038, 0.006), (0.038, 0.155), (0.034, 0.18), (0.017, 0.205), (0.0135, 0.225), (0.0135, 0.27), (0.017, 0.272), (0.017, 0.286), (0, 0.286)],
    "squat": [(0, 0), (0.05, 0), (0.054, 0.01), (0.055, 0.09), (0.045, 0.125), (0.02, 0.145), (0.015, 0.16), (0.015, 0.195), (0.019, 0.197), (0.019, 0.21), (0, 0.21)],
    "tall": [(0, 0), (0.031, 0), (0.033, 0.006), (0.033, 0.19), (0.026, 0.225), (0.014, 0.25), (0.012, 0.3), (0.016, 0.302), (0.016, 0.318), (0, 0.318)],
}


def bottle(at, c, kind=None, tint=None, label=None, turn=0.0):
    """`turn` is where the label faces, in degrees from +u."""
    kind, tint = kind or rng.choice(list(BOTTLES)), tint or rng.choice(("amber", "amber", "green", "brown", "brown", "clear"))
    profile = BOTTLES[kind]
    lathe(profile, at, c[tint], segments=24, name="bottle")
    height = profile[-1][1]
    cylinder(0.0105, 0.026, Vector(at) + Vector((0, 0, height + 0.009)), c["cork"], segments=12, bevel=0.002)
    label = rng.randrange(8) if label is None else label
    r, low, high = profile[2][0] + 0.0006, 0.035, min(profile[3][1] - 0.012, 0.125)
    spread_ = (high - low) * 0.8 / r / 2
    vertices, uvs, faces = [], [], []
    for k in range(9):
        a = math.radians(turn) + spread_ * (k / 4 - 1)
        for z, v in ((low, 0), (high, 1)):
            vertices.append(Vector(at) + Vector((r * math.cos(a), r * math.sin(a), z)))
            uvs.append(((label + 0.02 + 0.96 * k / 8) / 8, v))
    faces = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(8)]
    mesh_object("label", vertices, faces, uvs, material("bottlelabels", rough=0.75, image="bottlelabels"), 180)


def shot(at, c, full=True):
    lathe([(0, 0), (0.017, 0), (0.0185, 0.004), (0.023, 0.055), (0.0215, 0.055), (0.018, 0.012), (0, 0.012)], at, c["tumbler"], segments=20, name="shot")
    if full:
        cylinder(0.0195, 0.022, Vector(at) + Vector((0, 0, 0.0245)), c["amber"], segments=18, bevel=0)


def framed(u0, u1, v, z0, z1, out, c, mat="panel", rail=0.075, raised=True):
    """A panel on a wall that runs along u; `out` is the way it faces."""
    y = lambda a: v + out * a
    span(u0, v, z0, u1, y(0.012), z1, c[mat], bevel=0)
    for a, b, s, t in ((u0, u1, z0, z0 + rail), (u0, u1, z1 - rail, z1)):
        span(a, v, s, b, y(0.032), t, c[mat], bevel=0.004)
    for a in (u0, u1 - rail):
        span(a, v, z0 + rail - 0.002, a + rail, y(0.032), z1 - rail + 0.002, c[mat], bevel=0.004)
    if raised:
        span(u0 + rail + 0.035, v, z0 + rail + 0.035, u1 - rail - 0.035, y(0.028), z1 - rail - 0.035, c[mat], bevel=0.012, segments=1)


def crossed(v0, v1, u, z0, z1, out, c, mat="panel", rail=0.075):
    """The same on a wall that runs along v."""
    parts = set(bpy.data.objects)
    framed(v0, v1, 0, z0, z1, 1, c, mat, rail)
    fresh = [o for o in bpy.data.objects if o not in parts]
    turn = Matrix(((0, out, 0, u), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    if turn.determinant() < 0:
        turn = Matrix(((0, out, 0, u), (-1, 0, 0, v0 + v1), (0, 0, 1, 0), (0, 0, 0, 1)))
    moved(fresh, turn)


def panelled(length, start, along, c, tall=0.98):
    """Wainscot along a wall: panels, a skirting and a cap. `along` is ("u", v, out) or ("v", u, out)."""
    axis, fixed, out = along
    count = max(1, round(length / 0.72))
    for k in range(count):
        a, b = start + length * k / count, start + length * (k + 1) / count
        (framed if axis == "u" else lambda p, q, w, *rest, **more: crossed(p, q, w, *rest, **more))(a, b, fixed, 0.14, tall - 0.03, out, c)
    if axis == "u":
        span(start, fixed, 0, start + length, fixed + out * 0.045, 0.145, c["panel"], bevel=0.008)
        span(start, fixed, tall - 0.035, start + length, fixed + out * 0.055, tall, c["panel"], bevel=0.01)
    else:
        span(fixed, start, 0, fixed + out * 0.045, start + length, 0.145, c["panel"], bevel=0.008)
        span(fixed, start, tall - 0.035, fixed + out * 0.055, start + length, tall, c["panel"], bevel=0.01)


def shell(c):
    (w0, w1), (s0, s1) = WINDOW["v"], WINDOW["z"]
    half, lintel = ENTRY["half"], ENTRY["top"]
    span(0, -HALF, -0.12, FRONT + WALL, HALF, 0, c["floor"], bevel=0)
    span(0, -HALF, CEILING, FRONT, HALF, CEILING + 0.05, c["tin"], bevel=0)
    paper = lambda *spots: span(*spots, c["paper"], bevel=0)
    paper(0, -HALF - 0.1, 0, FRONT, -HALF, CEILING)
    paper(0, HALF, 0, FRONT, HALF + 0.1, CEILING)
    paper(-0.1, -HALF, 0, 0, HALF, CEILING)
    back, right, under, door = ROOM["back"], ROOM["right"], ROOM["under"], ROOM["door"]
    paper(back, -HALF, under, back + 0.05, door - 0.5, CEILING), paper(back, door + 0.5, under, back + 0.05, HALF, CEILING), paper(back, door - 0.5, UPSTAIRS + 2.12, back + 0.05, door + 0.5, CEILING), paper(back, door - 0.5, under, back + 0.05, door + 0.5, UPSTAIRS)
    span(back, -HALF, under, FRONT, HALF, under + 0.05, c["tin"], bevel=0)
    span(back - 0.03, -HALF, under - 0.12, back + 0.1, HALF, under + 0.02, c["panel"], bevel=0.01)
    for u in (5.45, 6.7, 7.95):
        span(u - 0.07, -HALF, under - 0.12, u + 0.07, HALF, under + 0.02, c["rough"], bevel=0.01)
    pillar = Vector((back + 0.06, right + 0.06, 0))
    span(pillar.x - 0.085, pillar.y - 0.085, 0, pillar.x + 0.085, pillar.y + 0.085, 0.3, c["panel"], bevel=0.01)
    turned(pillar + Vector((0, 0, 0.3)), pillar + Vector((0, 0, under - 0.24)), (0.07, 0.055, 0.075, 0.062, 0.058, 0.055, 0.052, 0.07, 0.055, 0.075), c["panel"], 28)
    span(pillar.x - 0.09, pillar.y - 0.09, under - 0.25, pillar.x + 0.09, pillar.y + 0.09, under - 0.11, c["panel"], bevel=0.012)
    collider(pillar.x - 0.09, pillar.y - 0.09, pillar.x + 0.09, pillar.y + 0.09)
    front = FRONT + 0.08
    storey, (l0, l1), (t0, t1) = 3.4, LOFT["v"], LOFT["z"]
    paper(FRONT, -HALF, 0, front, -w1, storey), paper(FRONT, w1, 0, front, HALF, storey), paper(FRONT, -w0, 0, front, -half, storey), paper(FRONT, half, 0, front, w0, storey)
    paper(FRONT, -half, lintel, front, half, storey)
    paper(FRONT, -HALF, storey, front, HALF, t0), paper(FRONT, -HALF, t1, front, HALF, CEILING), paper(FRONT, -l0, t0, front, l0, t1)
    for side in (-1, 1):
        a, b = sorted((side * w0, side * w1))
        paper(FRONT, a, 0, front, b, s0), paper(FRONT, a, s1, front, b, storey)
        paper(FRONT, *sorted((side * l1, side * HALF))[:1], t0, front, *sorted((side * l1, side * HALF))[1:], t1)

    panelled(BAR["u"][0] - 1.12, 0.0, ("u", -HALF, 1), c)
    panelled(FRONT - 7.62, 7.62, ("u", -HALF, 1), c)
    panelled(FRONT, 0.0, ("u", HALF, -1), c), panelled(2 * HALF, -HALF, ("v", 0, 1), c)
    for side in (-1, 1):
        a, b = sorted((side * (half + 0.12), side * HALF))
        panelled(b - a, a, ("v", FRONT, -1), c, s0 - 0.03)

    for side in (-1, 1):
        a, b = side * w0, side * w1
        for v in (a, b):
            span(FRONT - 0.03, v - 0.07, s0, FRONT + 0.005, v + 0.07, s1 + 0.1, c["panel"], bevel=0.008)
        span(FRONT - 0.04, min(a, b) - 0.12, s1, FRONT + 0.005, max(a, b) + 0.12, s1 + 0.16, c["panel"], bevel=0.012)
        span(FRONT - 0.1, min(a, b) - 0.1, s0 - 0.035, FRONT + WALL, max(a, b) + 0.1, s0 + 0.005, c["panel"], bevel=0.01)
        span(FRONT - 0.035, side * (half + 0.07) - 0.07, 0, FRONT + 0.005, side * (half + 0.07) + 0.07, lintel + 0.1, c["panel"], bevel=0.008)
        if side < 0:
            for v in (-l0, -l1):
                span(FRONT, v - 0.012 * (v == -l1), t0, FRONT + WALL - 0.01, v + 0.012 * (v == -l0), t1, c["panel"], bevel=0)
            span(FRONT, -l1, t1, FRONT + WALL - 0.01, -l0, t1 + 0.012, c["panel"], bevel=0), span(FRONT, -l1, t0 - 0.03, FRONT + WALL, -l0, t0 + 0.003, c["panel"], bevel=0.004)
        span(0.0, side * HALF - side * 0.05, UPSTAIRS - 0.3, FRONT, side * HALF, UPSTAIRS - 0.08, c["panel"], bevel=0.012)
    span(FRONT - 0.045, -half - 0.2, lintel, FRONT + 0.005, half + 0.2, lintel + 0.17, c["panel"], bevel=0.012)

    crown = [(0, 0), (0, -0.16), (0.025, -0.155), (0.05, -0.1), (0.1, -0.045), (0.13, -0.03), (0.13, 0)]
    for start, end in (((0, -HALF, CEILING), (back, -HALF, CEILING)), ((back, -HALF, CEILING), (back, HALF, CEILING)), ((back, HALF, CEILING), (0, HALF, CEILING)), ((0, HALF, CEILING), (0, -HALF, CEILING))):
        moulding(crown, start, end, c["panel"])
    span(2.01, -HALF, CEILING - 0.2, 2.19, HALF, CEILING + 0.02, c["rough"], bevel=0.012)
    collider(-0.1, -HALF - 0.2, FRONT + 0.2, -HALF), collider(-0.1, HALF, FRONT + 0.2, HALF + 0.2)
    collider(-0.1, -HALF, 0.02, HALF)
    collider(FRONT - 0.03, -HALF, FRONT + WALL, -half), collider(FRONT - 0.03, half, FRONT + WALL, HALF)


def upper_sash(plane, v0, v1, z0, z1, wood):
    bar_ = lambda a, s, b, t, thick=0.02: span(plane - thick, a, s, plane + thick, b, t, wood, bevel=0.004)
    for v in (v0, v1 - 0.05):
        bar_(v, z0, v + 0.05, z1)
    for z in (z0, (z0 + z1) / 2 - 0.025, z1 - 0.05):
        bar_(v0, z, v1, z + 0.05)
    bar_((v0 + v1) / 2 - 0.012, z0 + 0.04, (v0 + v1) / 2 + 0.012, z1 - 0.04, 0.014)
    quad(((plane, v1, z0), (plane, v0, z0), (plane, v0, z1), (plane, v1, z1)), material("glass_window", (0.9, 0.95, 0.95), 0.05, alpha=0.1))


def windows(c):
    """Four big panes a side under a row of small ones, gilded for the street, with half curtains on a brass rail."""
    (w0, w1), (s0, s1) = WINDOW["v"], WINDOW["z"]
    sash, plane = c["panel"], FRONT + 0.1
    check = material("gingham", scan="gingham_check", tile=0.3)
    for side in (-1, 1):
        a, b = sorted((side * w0, side * w1))
        bar_ = lambda v0, z0, v1, z1, thick=0.02: span(plane - thick, v0, z0, plane + thick, v1, z1, sash, bevel=0.004)
        for v in (a, b - 0.055):
            bar_(v, s0, v + 0.055, s1)
        for z in (s0, s1 - 0.055, 2.42):
            bar_(a, z, b, z + 0.055)
        for k in range(1, 5):
            v = a + (b - a) * k / 5
            bar_(v - 0.012, 2.47, v + 0.012, s1 - 0.05, 0.014)
        middle = (a + b) / 2
        bar_(middle - 0.02, s0 + 0.05, middle + 0.02, 1.35, 0.016)
        quad(((plane, b, s0), (plane, a, s0), (plane, a, s1), (plane, b, s1)), material("glass_window", (0.9, 0.95, 0.95), 0.05, alpha=0.1))
        gilt = material("windowgilding", rough=0.3, image="windowgilding.png", cutout=True)
        wide, low, high = 0.86, 1.46, 2.385
        gold = quad(((plane + 0.006, middle - wide, low), (plane + 0.006, middle + wide, low), (plane + 0.006, middle + wide, high), (plane + 0.006, middle - wide, high)), gilt)
        for loop, uv in zip(gold.data.uv_layers[0].data, ((0.115, 0.335), (0.897, 0.335), (0.897, 0.796), (0.115, 0.796))):
            loop.uv = uv
        if side < 0:
            upper_sash(plane, -LOFT["v"][1], -LOFT["v"][0], *LOFT["z"], sash)
            drawn_curtains(c)
        rod = 1.36
        tube([(FRONT + 0.03, a + 0.02, rod), (FRONT + 0.03, b - 0.02, rod)], 0.007, c["brass"], smooth_path=False)
        for from_, to in ((a + 0.05, middle - 0.16), (middle + 0.16, b - 0.05)):
            def cloth(s, t, from_=from_, to=to):
                fold = 0.016 * (0.6 + 0.4 * t) * math.sin(s * math.tau * 9 + 0.6 * math.sin(t * 3 + from_))
                return Vector((FRONT + 0.03 + fold, from_ + (to - from_) * s, rod + 0.012 - (rod - s0 - 0.03) * t))
            sheet(cloth, 90, 12, (1.6, 0.5), check, 0.003, "halfcurtain")


def drawn_curtains(c):
    """Whoever has the other front room is still in bed."""
    (l0, l1), (low, high) = LOFT["v"], LOFT["z"]
    u, middle = FRONT + 0.035, -(l0 + l1) / 2 + 0.03
    span(FRONT - 0.03, -l1 - 0.05, low - 0.05, FRONT - 0.01, 0.05 - l0, high + 0.05, c["bar"], bevel=0)
    for edge, seed in ((-l1, 0.0), (-l0, 2.0)):
        def drape(s, t, edge=edge, seed=seed):
            sag = 0.014 * math.sin(t * math.pi) * (1 if edge < middle else -1)
            fold = 0.017 * (0.7 + 0.3 * t) * math.sin(s * math.tau * 6 + 0.8 * math.sin(t * 3 + seed))
            return Vector((u + fold, edge + (middle + sag - edge) * s, high - 0.004 - (high - low - 0.012) * t))
        sheet(drape, 80, 40, (0.8, 1.35), material("calico", scan="gingham_check", tile=0.24), 0.003, "curtain")


def batwings(c):
    """Two louvred leaves that swing both ways. Built closed; the hinge is each one's outer edge."""
    leaves, half = [], ENTRY["half"]
    plane = FRONT + 0.09
    for side, name in ((1, "batwing_left"), (-1, "batwing_right")):
        parts, w = [], half - 0.012
        y = lambda a: side * (w - a)
        wide = w - 0.006
        crest = lambda a: 1.50 + 0.13 * math.cos(a / wide * math.pi * 0.5) ** 1.5 + 0.04 * math.sin(a / wide * math.pi)
        for a0, a1 in ((0, 0.075), (wide - 0.075, wide)):
            top = min(crest(a0), crest(a1))
            parts.append(span(plane - 0.018, y(a0), 0.42, plane + 0.018, y(a1), top, c["bar"], bevel=0.005))
        outline = [(a, crest(a)) for a in [wide * k / 24 for k in range(25)]] + [(wide, 1.36), (0, 1.36)]
        matrix = Matrix(((0, 0, 1, plane), (-side, 0, 0, side * w), (0, 1, 0, 0), (0, 0, 0, 1)))
        parts.append(plate(outline if side < 0 else outline[::-1], 0.037, matrix, c["bar"], bevel=0.004))
        for z0, z1 in ((0.42, 0.52), (0.92, 0.99)):
            parts.append(span(plane - 0.017, y(0.06), z0, plane + 0.017, y(wide - 0.06), z1, c["bar"], bevel=0.004))
        for z0, z1 in ((0.52, 0.92), (0.99, 1.36)):
            count = round((z1 - z0) / 0.042)
            for k in range(count):
                parts.append(box((0.006, wide - 0.14, 0.046), (plane, side * (w - wide / 2), z0 + (k + 0.5) * (z1 - z0) / count), c["bar"], rot=(0, 38, 0), bevel=0.002, segments=1))
        parts.append(span(plane + 0.018, y(wide - 0.07), 1.0, plane + 0.022, y(wide - 0.005), 1.3, c["dull"], bevel=0.001))
        parts.append(span(plane - 0.022, y(wide - 0.07), 1.0, plane - 0.018, y(wide - 0.005), 1.3, c["dull"], bevel=0.001))
        for z in (0.55, 1.3):
            parts.append(cylinder(0.014, 0.09, (plane, side * (half - 0.006), z), c["dull"], segments=14))
        leaves.append((name, join_leaf(parts, name, (plane, side * half, 0))))
    for side in (-1, 1):
        for z in (0.55, 1.3):
            span(plane - 0.02, side * (half - 0.004), z - 0.06, plane + 0.02, side * (half + 0.012), z + 0.06, c["dull"], bevel=0.002)
    return leaves


def bar(c):
    (u0, u1), (back, front), top = BAR["u"], BAR["v"], BAR["top"]
    wood = c["bar"]
    span(u0 + 0.05, back, 0.12, u1 - 0.05, front - 0.05, top - 0.06, wood, bevel=0)
    span(u0 + 0.02, back - 0.02, 0, u1 - 0.02, front - 0.02, 0.14, wood, bevel=0.012)
    span(u0 - 0.1, back - 0.03, top - 0.055, u1 + 0.1, front + 0.12, top, wood, bevel=0.02, segments=4)
    span(u0 - 0.04, back, top - 0.11, u1 + 0.04, front + 0.05, top - 0.055, wood, bevel=0.014)
    count = 6
    for k in range(count):
        a, b = u0 + 0.12 + (u1 - u0 - 0.24) * k / count, u0 + 0.12 + (u1 - u0 - 0.24) * (k + 1) / count
        framed(a + 0.05, b - 0.05, front - 0.05, 0.17, top - 0.13, 1, c, "bar", 0.085)
    for k in range(count + 1):
        u = u0 + 0.12 + (u1 - u0 - 0.24) * k / count
        turned((u, front - 0.012, 0.15), (u, front - 0.012, top - 0.11), (0.036, 0.036, 0.022, 0.034, 0.026, 0.03, 0.02, 0.036, 0.036), wood, 18)
    for u, out in ((u0 + 0.05, -1), (u1 - 0.05, 1)):
        crossed(back + 0.02, front - 0.06, u, 0.17, top - 0.13, out, c, "bar", 0.085)
    rail = front + 0.13
    tube([(u0 - 0.02, rail, 0.17), (u1 + 0.02, rail, 0.17)], 0.024, c["brass"], smooth_path=False, resolution=8)
    for k in range(6):
        u = u0 + 0.12 + (u1 - u0 - 0.24) * k / 5
        tube([(u, front - 0.03, 0.06), (u, rail - 0.03, 0.06), (u, rail, 0.09), (u, rail, 0.17)], 0.011, c["brass"], resolution=4)
        sphere(0.03, (u, rail, 0.17), c["brass"], segments=18)
    for u in (u0 - 0.02, u1 + 0.02):
        sphere(0.034, (u, rail, 0.17), c["brass"], segments=20)
    collider(u0 - 0.1, back - 0.02, u1 + 0.1, rail)
    for k, u in enumerate((2.95, 4.05, 5.2, 6.7)):
        seat((u, front + 0.52 + 0.05 * math.sin(k * 2.3), 0), 20 * k, 0.76, c, back=False)

    z = top
    bottle((3.35, back + 0.24, z), c, "round", "amber", 0, 75), shot((3.44, back + 0.38, z), c), shot((3.27, back + 0.42, z), c, False)
    bottle((5.62, back + 0.2, z), c, "squat", "brown", 5, 100), shot((5.5, back + 0.36, z), c)
    oil_lamp((2.6, back + 0.3, z), c, 8), oil_lamp((7.15, back + 0.28, z), c, 8)
    for k in range(5):
        shot((6.2 + 0.055 * k, back + 0.17 + 0.012 * (k % 2), z), c, False)
    prop("peacemaker", (4.62, back + 0.36, z + 0.021), (90, 0, 200))
    prop("tan_hat", (4.1, back + 0.31, z - 0.004), (0, 0, 35), 0.86)
    cloth_at = Vector((6.72, front - 0.12, z))
    sheet(lambda s, t: cloth_at + Vector(((s - 0.5) * 0.34 + 0.012 * math.sin(t * 9), 0.02 + min(t, 0.45) * 0.55 + 0.006 * math.sin(s * 14), 0.006 + 0.004 * math.sin(s * 9 + t * 7) - 0)) if t <= 0.45 else cloth_at + Vector(((s - 0.5) * 0.34 + 0.012 * math.sin(t * 9), 0.2675 + 0.012 + 0.006 * math.sin(s * 14 + t * 4), -max(0, t - 0.5) * 0.52 + 0.004)), 26, 40, (0.34, 0.55), c["linen"], 0.004, "barcloth")
    for u, v in ((1.2, 3.95), (7.8, front + 0.2)):
        lathe([(0, 0), (0.075, 0), (0.08, 0.01), (0.1, 0.05), (0.098, 0.1), (0.055, 0.14), (0.05, 0.155), (0.1, 0.2), (0.115, 0.205), (0.095, 0.196), (0.045, 0.15), (0, 0.06)], (u, v, 0), c["brass"], name="spittoon")
        collider(u - 0.1, v - 0.1, u + 0.1, v + 0.1)


def back_bar(c):
    """Shelves of whiskey either side of a tall arched mirror."""
    u0, u1, wall, deep = 1.35, 7.45, -HALF, 0.42
    wood, front = c["bar"], wall + deep
    span(u0, wall, 0.1, u1, front, 0.92, wood, bevel=0)
    span(u0 - 0.02, wall, 0, u1 + 0.02, front + 0.015, 0.11, wood, bevel=0.01)
    span(u0 - 0.05, wall, 0.92, u1 + 0.05, front + 0.05, 0.97, wood, bevel=0.014)
    for k in range(8):
        a, b = u0 + (u1 - u0) * k / 8, u0 + (u1 - u0) * (k + 1) / 8
        framed(a + 0.02, b - 0.02, front, 0.14, 0.9, 1, c, "bar", 0.07)
        sphere(0.014, ((b - 0.075) if k % 2 == 0 else (a + 0.075), front + 0.045, 0.56), c["brass"], segments=14)
    posts = (u0 + 0.06, 3.08, 5.72, u1 - 0.06)
    for u in posts:
        span(u - 0.055, wall, 0.97, u + 0.055, wall + 0.1, 2.75, wood, bevel=0.006)
        span(u - 0.07, wall, 0.97, u + 0.07, wall + 0.3, 1.09, wood, bevel=0.01)
        turned((u, wall + 0.2, 1.08), (u, wall + 0.2, 2.62), (0.052, 0.05, 0.034, 0.045, 0.042, 0.04, 0.038, 0.036, 0.032, 0.045, 0.034, 0.055), wood, 24)
        span(u - 0.07, wall, 2.6, u + 0.07, wall + 0.3, 2.7, wood, bevel=0.01)
    span(u0 - 0.06, wall, 2.7, u1 + 0.06, wall + 0.34, 2.8, wood, bevel=0.012)
    moulding([(0, 0), (0.3, 0), (0.32, 0.02), (0.36, 0.07), (0.42, 0.1), (0.42, 0.125), (0, 0.125)], (u0 - 0.1, wall, 2.8), (u1 + 0.1, wall, 2.8), wood)
    mid = (posts[1] + posts[2]) / 2
    wide = posts[2] - posts[1] - 0.14
    arch = [(-wide / 2, 0), (wide / 2, 0)] + [(wide / 2 * math.cos(t), 1.12 + 0.42 * math.sin(t)) for t in [math.pi * k / 40 for k in range(41)]]
    inner = [(x * 0.93, 0.075 + (y - 0.075) * 0.945 if y > 0 else 0.075) for x, y in arch]
    stand = Matrix(((1, 0, 0, mid), (0, 0, -1, wall + 0.03), (0, 1, 0, 1.02), (0, 0, 0, 1)))
    plate(arch, 0.06, stand, wood, holes=(inner[::-1],), bevel=0.01, name="mirrorframe")
    bead = [stand @ Vector((x * 1.0, y, -0.034)) for x, y in inner[1:]]
    tube([*bead, stand @ Vector((*inner[0], -0.034))], 0.009, c["brass"], closed=True, smooth_path=False)
    glass = [(x * 1.01, y) for x, y in inner]
    ring = [Vector((mid + x, wall + 0.025, 1.02 + y)) for x, y in glass]
    mirror = mesh_object("mirror", ring, [tuple(range(len(ring)))[::-1]], [(p.x, p.z) for p in ring], material("mirrorglass", (0.6, 0.6, 0.6), 0.04, 1))
    if mirror.data.polygons[0].normal.y < 0:
        mirror.data.flip_normals()
    mirror["probe"] = True

    for a, b in ((posts[0], posts[1]), (posts[2], posts[3])):
        span(a, wall, 0.97, b, wall + 0.02, 2.62, wood, bevel=0)
        for z in (1.42, 1.8, 2.18):
            span(a + 0.04, wall, z - 0.022, b - 0.04, wall + 0.2, z, wood, bevel=0.005)
            tube([(a + 0.06, wall + 0.19, z + 0.045), (b - 0.06, wall + 0.19, z + 0.045)], 0.0035, c["brass"], smooth_path=False, resolution=2)
        for z, deep_ in ((0.97, 0.2), (1.42, 0.1), (1.8, 0.1), (2.18, 0.1)):
            u = a + 0.14
            while u < b - 0.12:
                bottle((u, wall + deep_ + rng.uniform(-0.02, 0.02), z), c, turn=90 + rng.uniform(-14, 14))
                u += rng.uniform(0.105, 0.135)
    for u in [mid - 1.02 + 0.115 * k for k in range(5)] + [mid + 0.6 + 0.112 * k for k in range(5)]:
        bottle((u, wall + 0.2, 0.97), c, turn=90 + rng.uniform(-10, 10))
    steed = scanned("horse_statue_01", (mid, wall + 0.24, 0.97), (0, 0, 180), 1.0)
    bronze = material("barbronze", (0.42, 0.22, 0.09), 0.34, 1)
    for part in steed:
        part.data.materials.clear()
        part.data.materials.append(bronze)
    for k in range(14):
        lathe([(0, 0), (0.026, 0), (0.028, 0.004), (0.031, 0.1), (0.029, 0.1), (0.026, 0.014), (0, 0.014)], (mid + (0.27 if k < 7 else -0.27) * 1 + 0.07 * (k % 7 - 3) * (1 if k < 7 else 1) * 0.0 + (0.068 * (k % 4) if k < 7 else -0.068 * (k % 4)), wall + 0.13 + 0.075 * (k % 7 // 4) * 1.0, 0.97), c["tumbler"], segments=18, name="tumbler")
    collider(u0 - 0.05, wall, u1 + 0.05, front + 0.03)
    paper_ = lambda name, centre, w, h: picture(centre, w, h, (0, 1, 0), material(name, rough=0.9, image=name))
    paper_("poster_rules", (0.72, wall + 0.006, 1.62), 0.56, 0.46)


def poker(c):
    at, top = TABLE, 0.76
    wood = c["bar"]
    lathe([(0, top - 0.05), (0.5, top - 0.05), (0.585, top - 0.045), (0.61, top - 0.02), (0.61, top + 0.004), (0.59, top + 0.014), (0.53, top + 0.008), (0.52, top - 0.002), (0, top - 0.002)], at, wood, segments=72, name="tabletop")
    cylinder(0.522, 0.004, at + Vector((0, 0, top)), c["baize"], segments=72, bevel=0)
    turned(at + Vector((0, 0, 0.1)), at + Vector((0, 0, top - 0.045)), (0.13, 0.1, 0.055, 0.09, 0.075, 0.05, 0.1, 0.15), wood, 28)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        way = Vector((math.cos(a), math.sin(a), 0))
        tube([at + way * 0.06 + Vector((0, 0, 0.17)), at + way * 0.2 + Vector((0, 0, 0.15)), at + way * 0.33 + Vector((0, 0, 0.06)), at + way * 0.42 + Vector((0, 0, 0.03))], 0.03, wood, resolution=5)
        sphere(0.034, at + way * 0.42 + Vector((0, 0, 0.034)), wood, segments=18)
    collider(at.x - 0.48, at.y - 0.48, at.x + 0.48, at.y + 0.48)
    z = top + 0.0022
    deck = material("playingcards", rough=0.55, image="playingcards")

    def card(x, y, turn, face, lift=0.0):
        """Cells run along the top row, then the bottom; the last is a back."""
        w, h, col, row = 0.0315, 0.0445, face % 3, face // 3
        t = math.radians(turn)
        spot = lambda a, b: at + Vector((x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t), z + 0.0008 + lift))
        ring = [spot(-w, -h), spot(w, -h), spot(w, h), spot(-w, h)]
        uvs = [(col / 3, (1 - row) / 2), ((col + 1) / 3, (1 - row) / 2), ((col + 1) / 3, (2 - row) / 2), (col / 3, (2 - row) / 2)]
        mesh_object("card", ring, [(0, 1, 2, 3)], uvs, deck, None).modifiers.new("thick", "SOLIDIFY").thickness = 0.0006

    places = [(0, 1), (72, 0), (144, 1), (216, 2), (288, 1)]
    for angle, kind in places:
        a = math.radians(angle + 8)
        way, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        if kind == 0:
            for k, face in enumerate((0, 1, 2, 3, 4)):
                p = way * 0.37 + side * (0.05 * (k - 2))
                card(p.x, p.y, angle + 98 - 9 * (k - 2), face, 0.0009 * k)
        else:
            for k in range(5):
                p = way * 0.38 + side * (0.008 * k)
                card(p.x, p.y, angle + 98 + 5 * k * (1 if kind == 2 else 0.3), 5, 0.0009 * k)
        for stack in range(2 + kind % 2):
            p = way * 0.27 + side * (0.1 + 0.047 * stack)
            tone = [("chipred", (0.42, 0.03, 0.025)), ("chipblue", (0.03, 0.06, 0.2)), ("chipbone", (0.7, 0.62, 0.45))][(stack + int(angle)) % 3]
            for k in range(3 + (stack * 3 + int(angle) // 40) % 7):
                cylinder(0.0195, 0.0033, at + Vector((p.x + rng.uniform(-1, 1) * 0.0012, p.y + rng.uniform(-1, 1) * 0.0012, z + 0.0018 + 0.0035 * k)), material(tone[0], tone[1], 0.45), segments=22, bevel=0.0007)
    for k in range(34):
        r, a = 0.09 * rng.random() ** 0.6, rng.uniform(0, math.tau)
        cylinder(0.0125, 0.002, at + Vector((r * math.cos(a), r * math.sin(a), z + 0.0012 + 0.0021 * (k // 9) * (r < 0.05))), c["gold"], rot=(rng.uniform(-4, 4), rng.uniform(-4, 4), 0), segments=16, bevel=0.0004)
    bottle(at + Vector((-0.13, 0.24, z - 0.002)), c, "round", "amber", 1, 200)
    shot(at + Vector((0.3, 0.27, z - 0.002)), c), shot(at + Vector((-0.4, -0.15, z - 0.002)), c), shot(at + Vector((0.16, -0.4, z - 0.002)), c, False)
    prop("navy_colt", at + Vector((0.27, -0.2, z + 0.016)), (90, 0, 152))
    lathe([(0, 0), (0.045, 0), (0.055, 0.02), (0.05, 0.02), (0.042, 0.007), (0, 0.007)], at + Vector((-0.22, -0.3, z - 0.002)), c["ash"], name="ashtray")
    cigar = material("cigarleaf", (0.10, 0.05, 0.025), 0.9)
    tube([at + Vector((-0.235, -0.31, z + 0.012)), at + Vector((-0.165, -0.27, z + 0.026))], 0.0075, cigar, smooth_path=False)
    seats = [(10, 0.86), (82, 0.84), (150, 0.92), (224, 0.85), (300, 1.02)]
    for angle, far in seats:
        a = math.radians(angle)
        seat(at + Vector((far * math.cos(a), far * math.sin(a), 0)), angle + 180 + (24 if far > 1 else 0), 0.455, c)


def piano(c):
    """The scan, with its keys cut out and real ones let in, so that they can play."""
    turn = -90
    whole = prop("piano", PIANO, (0, 0, turn))[0]
    bpy.context.view_layer.update()
    inverse = place(PIANO, (0, 0, turn)).inverted() @ whole.matrix_world
    bm = bmesh.new()
    bm.from_mesh(whole.data)
    spots = {f: inverse @ f.calc_center_median() for f in bm.faces}
    gone = [f for f, p in spots.items() if 0.178 < p.x < 0.331 and -0.592 < p.y < 0.646 and 0.678 < p.z < 0.73]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(whole.data)
    bm.free()
    v0, v1, back, front, level = -0.588, 0.642, 0.150, 0.327, 0.702
    frame = place(PIANO, (0, 0, turn))
    bed = span(back, v0 - 0.006, level - 0.05, front + 0.004, v1 + 0.006, level - 0.0235, c["ebony"], bevel=0)
    parts, wide = [], (v1 - v0) / 52
    for k in range(52):
        parts.append(span(back, v0 + wide * k + 0.0004, level - 0.022, front, v0 + wide * (k + 1) - 0.0004, level, c["ivory"], bevel=0.0012, segments=2))
    blacks = []
    for k in range(51):
        if k % 7 in (0, 2, 3, 5, 6):
            blacks.append(k)
            at = v0 + wide * (k + 1) + {0: -0.0, 2: -0.0015, 3: 0.0015, 5: -0.002, 6: 0.0}[k % 7]
            parts.append(span(back, at - 0.0055, level - 0.002, front - 0.05, at + 0.0055, level + 0.0105, c["ebony"], bevel=0.0018, segments=2))
    moved([bed, *parts], frame)
    keys = join_parts(parts, "pianokeys", (0, 0, 0))
    ends = [frame @ Vector((back, v, level)) for v in (v0, v1)]
    facts = {"keys": ends, "keyfront": frame @ Vector((front, 0, level))}
    collider(PIANO.x - 0.8, PIANO.y - 0.36, PIANO.x + 0.8, HALF)
    seat((PIANO.x + 0.02, PIANO.y - 0.82, 0), 10, 0.5, c, back=False)
    oil_lamp(PIANO + Vector((-0.6, 0.12, 1.373)), c, 8)
    prop("black_hat", PIANO + Vector((0.5, 0.1, 1.37)), (0, 0, 130))
    song = material("songsheet", rough=0.9, image="poster_show")
    picture(PIANO + Vector((1.12, 0.379, 1.72)), 0.42, 0.72, (0, -1, 0), song)
    return keys, facts


def stove(c):
    at, iron = STOVE, c["iron"]
    cylinder(0.52, 0.012, at + Vector((0, 0.05, 0.006)), material("hearthtin", scan="rusty_metal_sheet", tile=0.8), segments=8, bevel=0.003)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        way = Vector((math.cos(a), math.sin(a), 0))
        tube([at + way * 0.15 + Vector((0, 0, 0.24)), at + way * 0.22 + Vector((0, 0, 0.2)), at + way * 0.23 + Vector((0, 0, 0.08)), at + way * 0.28 + Vector((0, 0, 0.022))], 0.016, iron, resolution=4)
    lathe([(0, 0.2), (0.17, 0.2), (0.2, 0.22), (0.2, 0.3), (0.21, 0.32), (0.17, 0.35), (0.19, 0.42), (0.235, 0.52), (0.245, 0.62), (0.225, 0.72), (0.175, 0.82), (0.165, 0.86), (0.18, 0.88), (0.19, 0.96), (0.24, 0.975), (0.24, 0.995), (0.2, 1.0), (0.17, 1.02), (0.06, 1.045), (0, 1.05)], at, iron, segments=48, name="stove")
    for z, r in ((0.45, 0.212), (0.62, 0.25), (0.79, 0.195)):
        torus(r, 0.009, at + Vector((0, 0, z)), iron, segments=48, sides=8)
    door = lambda a, z, grow=0.0: at + Vector((math.cos(a) * (0.245 + grow), math.sin(a) * (0.245 + grow), z))
    face = math.radians(-78)
    for k in range(5):
        a = face + (k - 2) * 0.12
        tube([door(a, 0.56, -0.004), door(a, 0.62, 0.002), door(a, 0.68, -0.005)], 0.009, c["glow"], resolution=2)
    for a in (face - 0.36, face + 0.36):
        tube([door(a, 0.5, -0.004), door(a, 0.62, 0.006), door(a, 0.74, -0.022)], 0.012, iron, resolution=3)
    for z, grow in ((0.5, -0.002), (0.735, -0.018)):
        tube([door(face + k * 0.12, z, grow) for k in range(-3, 4)], 0.012, iron, resolution=3)
    tube([door(face + 0.36, 0.62, 0.02), door(face + 0.36, 0.62, 0.07), door(face + 0.36, 0.56, 0.08)], 0.007, c["dull"], resolution=3)
    light("POINT", at + Vector((0.06, -0.36, 0.55)), 7, (1.0, 0.32, 0.07), 0.08)
    pipe([at + Vector((0, 0.09, 0.98)), at + Vector((0, 0.09, 2.62)), Vector((at.x, HALF + 0.05, 2.62))], 0.075, iron, 0.14)
    for z in (1.35, 2.2):
        torus(0.077, 0.005, at + Vector((0, 0.09, z)), iron, segments=32, sides=6)
    lathe([(0.076, 0), (0.15, 0), (0.15, -0.008), (0.09, -0.025), (0.076, -0.025)], Vector((at.x, HALF, 2.62)), iron, rot=(-90, 0, 0), name="collar")
    lathe([(0, 0), (0.075, 0), (0.08, 0.008), (0.062, 0.12), (0.045, 0.165), (0.047, 0.172), (0.02, 0.185), (0.008, 0.195), (0.012, 0.205), (0, 0.212)], at + Vector((0.02, -0.08, 1.03)), material("graniteware", (0.03, 0.055, 0.12), 0.25, coat=0.6), name="coffeepot")
    tube([at + Vector((0.02 - 0.065, -0.08, 1.19)), at + Vector((0.02 - 0.13, -0.08, 1.18)), at + Vector((0.02 - 0.13, -0.08, 1.08)), at + Vector((0.02 - 0.073, -0.08, 1.07))], 0.006, bpy.data.materials["graniteware"], resolution=3)
    tube([at + Vector((0.02 + 0.066, -0.08, 1.09)), at + Vector((0.02 + 0.105, -0.08, 1.13)), at + Vector((0.02 + 0.13, -0.08, 1.185))], 0.011, bpy.data.materials["graniteware"], resolution=3)
    collider(at.x - 0.36, at.y - 0.36, at.x + 0.36, HALF)
    log = material("stovewood", scan="bark_brown_02", tile=0.4)
    ends = material("cutwood", scan="wood_table_001", tile=0.3)
    base = at + Vector((0.86, 0.2, 0))
    for row, count in enumerate((4, 3, 2)):
        for k in range(count):
            spot = base + Vector((0.105 * (k - (count - 1) / 2), rng.uniform(-0.02, 0.02), 0.052 + 0.09 * row))
            cylinder(0.05, 0.42, spot, log, rot=(90, 0, rng.uniform(-2, 2)), segments=14, bevel=0)
            for s in (-1, 1):
                cylinder(0.0475, 0.003, spot + Vector((0, s * 0.2105, 0)), ends, rot=(90, 0, 0), segments=14, bevel=0)
    collider(base.x - 0.24, base.y - 0.24, base.x + 0.24, HALF)


def chandelier(at, top, c, wheel=0.62):
    """A wagon wheel hung on chains from `top`, with lamps round its rim."""
    at, wood = Vector(at), material("wagonwood", scan="weathered_brown_planks", tile=0.8, mapping="grain")
    lathe([(wheel - 0.032, -0.03), (wheel + 0.03, -0.03), (wheel + 0.03, 0.03), (wheel - 0.032, 0.03), (wheel - 0.032, -0.03)], at, wood, segments=72, name="felloe", smooth=30)
    lathe([(wheel + 0.03, -0.032), (wheel + 0.036, -0.032), (wheel + 0.036, 0.032), (wheel + 0.03, 0.032)], at, c["iron"], segments=72, name="tyre", smooth=30)
    lathe([(0, -0.1), (0.05, -0.1), (0.06, -0.06), (0.085, -0.045), (0.085, 0.045), (0.06, 0.06), (0.05, 0.1), (0, 0.1)], at, wood, name="hub")
    for z in (-0.052, 0.052):
        torus(0.075, 0.008, at + Vector((0, 0, z)), c["iron"], segments=32, sides=8)
    for k in range(12):
        a = math.tau * k / 12
        way = Vector((math.cos(a), math.sin(a), 0))
        turned(at + way * 0.07, at + way * (wheel - 0.025), (0.019, 0.022, 0.016, 0.014, 0.014, 0.017), wood, 12)
    hook = Vector((at.x, at.y, top - 0.05))
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        start = at + Vector((wheel * math.cos(a), wheel * math.sin(a), 0.03))
        links = round((hook - start).length / 0.042)
        way = (hook - start).normalized()
        for j in range(links):
            link = torus(0.017, 0.0035, (0, 0, 0), c["iron"], segments=12, sides=5, name="link")
            link.matrix_world = Matrix.LocRotScale(start.lerp(hook, (j + 0.5) / links), way.to_track_quat("X", "Z") @ Euler((math.pi / 2 * (j % 2), 0, 0)).to_quaternion(), Vector((1.5, 1, 1)))
    tube([hook, Vector((at.x, at.y, top))], 0.009, c["iron"], smooth_path=False)
    lathe([(0, 0), (0.05, 0), (0.05, -0.008), (0.02, -0.02), (0, -0.02)], (at.x, at.y, top), c["iron"], segments=28)
    for k in range(6):
        a = math.tau * (k + 0.25) / 6
        oil_lamp(at + Vector((wheel * math.cos(a), wheel * math.sin(a), 0.03)), c, 9, 0.92)


def hanging_lamp(over, top, c, power):
    """An oil lamp in an iron cradle, on a rod from `top`."""
    oil_lamp(over, c, power, 1.15)
    torus(0.12, 0.007, over + Vector((0, 0, 0.02)), c["iron"], segments=32, sides=6)
    for k in range(3):
        a = math.tau * k / 3
        tube([over + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.02)), over + Vector((0.17 * math.cos(a), 0.17 * math.sin(a), 0.3)), over + Vector((0, 0, 0.62))], 0.004, c["iron"], resolution=2)
        tube([over + Vector((0.12 * math.cos(a), 0.12 * math.sin(a), 0.02)), over], 0.004, c["iron"], smooth_path=False, resolution=2)
    tube([over + Vector((0, 0, 0.62)), Vector((over.x, over.y, top))], 0.005, c["iron"], smooth_path=False, resolution=2)


def unglazed(parts):
    """A single pane keeps the whole of a scan out of the baked light."""
    for obj in parts:
        panes = [k for k, slot in enumerate(obj.material_slots) if "glass" in slot.material.name]
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in panes], context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
        for k in reversed(panes):
            obj.data.materials.pop(index=k)
    return parts


def on_the_walls(c):
    skull = prop("skull", (0, 0, 0), (0, 66, 180), 1.1)[0]
    skull.data.transform(skull.matrix_world)
    corners = [v.co for v in skull.data.vertices]
    skull.matrix_world = Matrix.Translation((FRONT - 0.004 - max(p.x for p in corners), 0, 3.1 - max(p.z for p in corners)))
    crown = [skull.matrix_world @ p for p in corners]
    high = max(p.z for p in crown)
    crown = [p for p in crown if p.z > high - 0.09]
    root = Vector((sum(p.x for p in crown) / len(crown), 0, high - 0.055))
    for side in (-1, 1):
        points, radii, count = [], [], 26
        for k in range(count):
            t = k / (count - 1)
            points.append(root + Vector((-0.1 * math.sin(t * 2.6), side * (0.03 + 0.56 * t**0.9), -0.04 * math.sin(min(t * 1.6, 1) * math.pi) + 0.18 * t**2.4)))
            radii.append(0.034 * (1 - t**2.2) + 0.004)
        cut = 19
        from ryokan_yard import sweep
        sweep([(points[: cut + 1], radii[: cut + 1])], c["horn"], lambda r: 16, "horn", 0.2)
        sweep([(points[cut:], radii[cut:])], c["hornend"], lambda r: 16, "horntip", 0.2)
    wall = lambda name, v, z, w, h, tilt=0.0: picture((0.008, v, z), w, h, (1, 0, 0), material(name, rough=0.9, image=name), up=(0, math.sin(math.radians(tilt)), math.cos(math.radians(tilt))))
    wall("poster_pete", 1.12, 1.68, 0.4, 0.55, 1.5), wall("poster_kate", 1.62, 1.71, 0.4, 0.55, -1.2), wall("poster_eli", 2.12, 1.67, 0.4, 0.55, 0.8)
    for v, z, w, h in ((1.12, 1.68, 0.4, 0.55), (1.62, 1.71, 0.4, 0.55), (2.12, 1.67, 0.4, 0.55)):
        studs([(0.009, v + sx * w * 0.44, z + h * 0.45) for sx in (-1, 1)], (1, 0, 0), 0.005, c["dull"])
    clock = unglazed(scanned("vintage_grandfather_clock_01", (0.24, -1.42, 0), (0, 0, 90)))
    bpy.context.view_layer.update()
    spots = [o.matrix_world @ Vector(k) for o in clock for k in o.bound_box]
    shift = Vector((0.06 - min(p.x for p in spots), 0, -min(p.z for p in spots)))
    for o in clock:
        o.matrix_world.translation += shift
    collider(0, min(p.y for p in spots), max(p.x for p in spots) + shift.x, max(p.y for p in spots))
    peg = Vector((0.0, -2.75, 1.72))
    span(0, -3.4, 1.66, 0.028, -2.1, 1.78, c["panel"], bevel=0.008)
    pegs = [-3.2, -2.9, -2.6, -2.3]
    for v in pegs:
        turned((0.02, v, 1.715), (0.125, v, 1.74), (0.009, 0.011, 0.009, 0.016), c["panel"], 12)
    prop("tan_hat", (0.085, pegs[3], 1.66), (0, 78, 0), 0.82)
    for loop in range(5):
        r = 0.135 + 0.006 * loop
        points = [Vector((0.052 + 0.011 * loop + 0.004 * math.sin(k * 0.9 + loop), pegs[1] + r * 0.9 * math.sin(k / 24 * math.tau) + 0.006 * math.sin(loop * 2), 1.735 - r * 1.25 + r * 1.25 * math.cos(k / 24 * math.tau) - 0.004)) for k in range(24)]
        tube(points, 0.0062, c["rope"], closed=True, resolution=3)
    bracket_lamp((0.0, -0.95, 1.78), (1, 0, 0), c, 7), bracket_lamp((0.0, 2.75, 1.78), (1, 0, 0), c, 7)
    bracket_lamp((8.55, -HALF, 1.85), (0, 1, 0), c, 8), bracket_lamp((5.35, HALF, 1.85), (0, -1, 0), c, 8), bracket_lamp((2.9, HALF, 1.85), (0, -1, 0), c, 8)
    for v in (1.35, -1.35):
        bracket_lamp((0.0, v, UPSTAIRS + 1.72), (1, 0, 0), c, 9)
    bracket_lamp((2.6, HALF, UPSTAIRS + 1.72), (0, -1, 0), c, 8), bracket_lamp((2.85, -HALF, UPSTAIRS + 1.72), (0, 1, 0), c, 10)
    for v in (1.9, -0.8):
        bracket_lamp((ROOM["back"], v, UPSTAIRS + 1.72), (-1, 0, 0), c, 9)
    notice = Vector((ROOM["back"], 0.55, UPSTAIRS + 1.62))
    span(notice.x - 0.02, notice.y - 0.5, notice.z - 0.177, notice.x, notice.y + 0.5, notice.z + 0.177, c["bar"], bevel=0.005)
    picture(notice - Vector((0.021, 0, 0)), 0.96, 0.32, (-1, 0, 0), material("sign_beds", rough=0.8, image="sign_beds"))
    hanging_lamp(TABLE + Vector((0, 0, 2.18)), ROOM["under"], c, 14)
    hanging_lamp(Vector((2.1, -0.4, 5.25)), CEILING - 0.2, c, 16)
    keg = scanned("wine_barrel_01", (8.55, -3.55, 0), (0, 0, 30))
    bpy.context.view_layer.update()
    top = max((o.matrix_world @ Vector(k)).z for o in keg for k in o.bound_box)
    collider(8.55 - 0.36, -3.9, 8.55 + 0.36, -3.2)
    bottle((8.48, -3.5, top - 0.035), c, "tall", "green", 4, 120), shot((8.64, -3.62, top - 0.035), c)


def checkers(c):
    """A game left on a barrel head."""
    at = Vector((1.0, 3.15, 0))
    keg = scanned("wine_barrel_01", at, (0, 0, 40), 0.86)
    bpy.context.view_layer.update()
    top = max((o.matrix_world @ Vector(k)).z for o in keg for k in o.bound_box)
    span(at.x - 0.23, at.y - 0.23, top, at.x + 0.23, at.y + 0.23, top + 0.018, c["bar"], bevel=0.004)
    dark, pale = c["ebony"], material("palewood", scan="wood_table_001", tile=0.6)
    red, black, cell = material("checkerred", (0.36, 0.03, 0.02), 0.4), material("checkerblack", (0.02, 0.018, 0.017), 0.4), 0.05
    spot = lambda i, j: at + Vector(((i - 3.5) * cell, (j - 3.5) * cell, top + 0.018))
    for i in range(8):
        for j in range(8):
            p = spot(i, j)
            span(p.x - cell / 2, p.y - cell / 2, p.z, p.x + cell / 2, p.y + cell / 2, p.z + 0.0015, dark if (i + j) % 2 else pale, bevel=0)
    for tone, squares in ((red, ((0, 1), (0, 3), (0, 5), (0, 7), (1, 0), (1, 4), (1, 6), (2, 3), (3, 6), (3, 2))), (black, ((7, 0), (7, 2), (7, 6), (6, 1), (6, 3), (6, 7), (5, 4), (4, 1), (5, 6)))):
        for i, j in squares:
            cylinder(0.02, 0.008, spot(i, j) + Vector((rng.uniform(-0.003, 0.003), rng.uniform(-0.003, 0.003), 0.0055)), tone, segments=24, bevel=0.0018)
    collider(at.x - 0.33, at.y - 0.33, at.x + 0.33, at.y + 0.33)
    seat(at + Vector((-0.74, 0.03, 0)), 4, 0.455, c), seat(at + Vector((0.76, -0.06, 0)), 172, 0.455, c)


def oil_painting(c):
    centre, w, h = PIANO + Vector((-0.1, 0.383, 2.16)), 1.16, 0.58
    picture(centre, w, h, (0, -1, 0), material("mesapainting", rough=0.45, image="mesapainting"))
    gilt = material("giltframe", (0.55, 0.36, 0.13), 0.38, 1)
    x0, x1, z0, z1, y = centre.x - w / 2, centre.x + w / 2, centre.z - h / 2, centre.z + h / 2, HALF
    for grow, thick, deep in ((0.0, 0.03, 0.022), (0.026, 0.045, 0.045), (0.066, 0.02, 0.03)):
        a, b, s, t = x0 - grow, x1 + grow, z0 - grow, z1 + grow
        for spots in ((a - thick, y - deep, s - thick, b + thick, y, s), (a - thick, y - deep, t, b + thick, y, t + thick), (a - thick, y - deep, s, a, y, t), (b, y - deep, s, b + thick, y, t)):
            span(*spots, gilt, bevel=0.006)


def balustrade(start, end, c, tall=0.94, posts=(True, True)):
    """A handrail on turned balusters between two points on the floor or a stair."""
    start, end = Vector(start), Vector(end)
    up, wood = Vector((0, 0, 1)), c["bar"]
    flat = Vector((end.x - start.x, end.y - start.y, 0))
    tube([start + up * tall, end + up * tall], 0.031, wood, smooth_path=False, resolution=5)
    tube([start + up * 0.09, end + up * 0.09], 0.02, wood, smooth_path=False, resolution=4)
    count = max(2, round(flat.length / 0.135))
    for k in range(1, count):
        foot = start.lerp(end, k / count)
        turned(foot + up * 0.09, foot + up * (tall - 0.015), (0.012, 0.02, 0.013, 0.019, 0.024, 0.015, 0.011, 0.015, 0.012), wood, 12)
    for spot, wanted in zip((start, end), posts):
        if wanted:
            newel(spot, c, tall)


def newel(at, c, tall=0.94):
    wood = c["bar"]
    span(at.x - 0.05, at.y - 0.05, at.z, at.x + 0.05, at.y + 0.05, at.z + 0.32, wood, bevel=0.006)
    turned(at + Vector((0, 0, 0.32)), at + Vector((0, 0, tall - 0.08)), (0.046, 0.034, 0.045, 0.036, 0.03, 0.046), wood, 20)
    span(at.x - 0.05, at.y - 0.05, at.z + tall - 0.1, at.x + 0.05, at.y + 0.05, at.z + tall + 0.07, wood, bevel=0.006)
    span(at.x - 0.064, at.y - 0.064, at.z + tall + 0.065, at.x + 0.064, at.y + 0.064, at.z + tall + 0.085, wood, bevel=0.006)
    sphere(0.052, at + Vector((0, 0, tall + 0.125)), wood, segments=20)


def our_door(c):
    """The gallery's side of the frame round the door to the best room."""
    u, v, z = ROOM["back"], ROOM["door"], UPSTAIRS
    for side in (-1, 1):
        span(u - 0.03, v + side * 0.45, z, u + 0.005, v + side * 0.58, z + 2.14, c["panel"], bevel=0.008)
    span(u - 0.045, v - 0.64, z + 2.08, u + 0.005, v + 0.64, z + 2.24, c["panel"], bevel=0.012)
    lathe([(0, 0), (0.042, 0), (0.042, 0.004), (0.036, 0.008), (0, 0.008)], (u - 0.045, v, z + 2.16), c["brass"], rot=(0, -90, 0), segments=36)
    lettering("4", (u - 0.054, v, z + 2.16), (-1, 0, 0), 0.06, c["iron"], "number")


def guest_door(at_v, number, c):
    """The frame of a room off the gallery and its shut door."""
    z = UPSTAIRS
    for side in (-1, 1):
        span(-0.005, at_v + side * 0.45, z, 0.03, at_v + side * 0.58, z + 2.14, c["panel"], bevel=0.008)
    span(-0.005, at_v - 0.64, z + 2.08, 0.045, at_v + 0.64, z + 2.24, c["panel"], bevel=0.012)
    crossed(at_v - 0.45, at_v + 0.45, 0.0, z + 0.01, z + 0.95, 1, c, "bar", 0.11), crossed(at_v - 0.45, at_v + 0.45, 0.0, z + 0.95, z + 2.08, 1, c, "bar", 0.11)
    cylinder(0.011, 0.05, (0.055, at_v + 0.385, z + 1.02), c["brass"], rot=(0, 90, 0), segments=14), sphere(0.03, (0.085, at_v + 0.385, z + 1.02), c["brass"], segments=22)
    lathe([(0, 0), (0.042, 0), (0.042, 0.004), (0.036, 0.008), (0, 0.008)], (0.045, at_v, z + 2.16), c["brass"], rot=(0, 90, 0), segments=36)
    curve = bpy.data.curves.new("number", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y, curve.extrude = number, 0.06, "CENTER", "CENTER", 0.001
    curve.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Georgia.ttf", check_existing=True)
    from kit import _curve_to_object
    _curve_to_object(curve, Matrix(((0, 0, 1, 0.054), (1, 0, 0, at_v), (0, 1, 0, z + 2.16), (0, 0, 0, 1))), c["iron"], "number", None)


def gallery(c):
    """The landing the rooms open on, and the stair down from it into the saloon."""
    edge, deep, out, z = GALLERY["u"], GALLERY["deep"], GALLERY["landing"], UPSTAIRS
    (u0, u1), top, run, steps = STAIR["u"], STAIR["top"], STAIR["run"], STAIR["steps"]
    wood, rise = c["panel"], z / steps
    walk, brow, back = GALLERY["walk"], GALLERY["brow"], ROOM["back"]
    for a, v0, b, v1 in ((0, -HALF, edge, HALF), (edge, -HALF, brow, top), (edge, walk, brow, HALF), (brow, -HALF, back + 0.05, HALF)):
        span(a, v0, z - 0.05, b, v1, z, c["floor"], bevel=0), span(a, v0, z - deep, b, v1, z - 0.05, wood, bevel=0)
    span(edge - 0.02, top - 0.02, z - deep - 0.03, edge + 0.035, walk, z + 0.02, wood, bevel=0.01), span(edge, walk - 0.035, z - deep - 0.03, brow, walk + 0.02, z + 0.02, wood, bevel=0.01)
    span(brow - 0.035, top, z - deep - 0.03, brow + 0.02, walk, z + 0.02, wood, bevel=0.01), span(edge, top - 0.02, z - deep - 0.03, out, top + 0.03, z - 0.005, wood, bevel=0.01), span(out, top - 0.02, z - deep - 0.03, brow, top + 0.035, z + 0.02, wood, bevel=0.01)
    for k in range(9):
        v = -HALF + 0.5 + (2 * HALF - 1.0) * k / 8
        span(0, v - 0.05, z - deep - 0.09, edge - 0.02, v + 0.05, z - deep + 0.01, wood, bevel=0.006), span(brow, v - 0.05, z - deep - 0.09, back, v + 0.05, z - deep + 0.01, wood, bevel=0.006)
    for u, v in ((edge - 0.07, walk + 0.07), (edge - 0.07, 1.95), (back - 0.12, walk + 0.07)):
        base = Vector((u, v, 0))
        span(base.x - 0.085, v - 0.085, 0, base.x + 0.085, v + 0.085, 0.3, wood, bevel=0.01)
        turned(base + Vector((0, 0, 0.3)), base + Vector((0, 0, z - deep - 0.14)), (0.07, 0.055, 0.075, 0.062, 0.058, 0.055, 0.052, 0.07, 0.055, 0.075), wood, 28)
        span(base.x - 0.1, v - 0.1, z - deep - 0.15, base.x + 0.08, v + 0.1, z - deep - 0.02, wood, bevel=0.012)
        collider(base.x - 0.09, v - 0.09, base.x + 0.09, v + 0.09, "downstairs")

    for k in range(1, steps):
        v, level = top + run * (k - 1), z - rise * k
        span(u0 - 0.02, v - 0.005, level - 0.035, u1 + 0.02, v + run + 0.025, level, c["floor"], bevel=0.006)
        span(u0, v + run - 0.018, max(level - rise, 0), u1, v + run, level - 0.03, wood, bevel=0)
    span(u0, top - 0.002, z - rise, u1, top + 0.016, z - 0.04, wood, bevel=0)
    slope = rise / run
    low = lambda v: (FOOT - v) * slope - 0.3
    side = lambda u: Matrix(((0, 0, 1, u), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    shut = FOOT - (2.1 + 0.3) / slope
    for u in (u0 - 0.012, u1 + 0.012):
        plate([(top, low(top)), (FOOT - 0.3 / slope, 0), (FOOT + 0.04, 0), (FOOT + 0.04, 0.1), (top, z + 0.1)], 0.036, side(u), wood, bevel=0.004, name="string")
        plate([(shut, 0), (FOOT - 0.3 / slope - 0.02, 0), (shut, low(shut) + 0.02)], 0.02, side(u), wood, bevel=0, name="spandrel")
        for a, b in ((shut + 0.06, shut + 0.66), (shut + 0.78, shut + 1.38)):
            tall = low(b) - 0.08
            facing, face = (1, u + 0.01) if u > u0 else (-1, u - 0.01)
            crossed(a, b, face, 0.14, tall, facing, c, "panel", 0.07)
    mesh_object("soffit", [(u0, top, low(top) + 0.02), (u1, top, low(top) + 0.02), (u1, shut, low(shut) + 0.02), (u0, shut, low(shut) + 0.02)], [(0, 3, 2, 1)], [(0, 0), (1, 0), (1, 2), (0, 2)], wood, None)
    span(u0, shut - 0.02, 0, u1, shut, low(shut) + 0.03, wood, bevel=0), framed(u0 + 0.1, u1 - 0.1, shut - 0.02, 0.05, low(shut) - 0.06, -1, c, "panel", 0.09)

    on = lambda u, v: Vector((u, v, tread(v) + 0.02))
    rail = u1 + 0.012
    balustrade((edge, top, z), (edge, walk, z), c, posts=(True, True)), balustrade((edge, walk, z), (brow, walk, z), c, posts=(False, True)), balustrade((brow, top, z), (brow, walk, z), c, posts=(True, False)), balustrade((out - 0.01, top, z), (brow, top, z), c, posts=(True, False))
    balustrade(on(rail, top + 0.1), on(rail, FOOT - 0.05), c, posts=(False, False))
    inner = FOOT - (z - deep - 0.96) / slope
    balustrade(on(u0 - 0.012, inner), on(u0 - 0.012, FOOT - 0.05), c, posts=(False, False))
    for u in (rail, u0 - 0.012):
        newel(Vector((u, FOOT + 0.02, 0)), c, 1.02)
        collider(u - 0.05, FOOT - 1.0 / slope, u + 0.05, FOOT + 0.07, "downstairs"), collider(u - 0.05, top, u + 0.05, FOOT + 0.07, "upstairs")
    collider(u0 - 0.03, shut - 0.02, u1 + 0.03, FOOT - 1.0 / slope, "downstairs")
    collider(edge - 0.05, top - 0.03, edge + 0.05, walk + 0.05, "upstairs"), collider(edge, walk - 0.05, brow + 0.05, walk + 0.05, "upstairs"), collider(brow - 0.05, top, brow + 0.05, walk, "upstairs"), collider(out - 0.06, top - 0.05, brow + 0.05, top + 0.05, "upstairs")
    collider(back, -HALF, back + 0.1, ROOM["right"] + 0.1, "upstairs")
    collider(-0.1, -HALF - 0.2, back + 0.05, -HALF, "upstairs"), collider(-0.1, HALF, back + 0.05, HALF + 0.2, "upstairs")
    collider(-0.1, -HALF, 0.02, HALF, "upstairs")

    guest_door(0.0, "2", c), guest_door(-2.75, "1", c), guest_door(2.75, "3", c), our_door(c)
    before = set(bpy.data.objects)
    guest_door(-ROOM["other"], "5", c)
    for a, b in ((0.58 - ROOM["door"], -0.65 - ROOM["other"]), (0.65 - ROOM["other"], HALF), (-HALF, -0.65 - ROOM["door"])):
        span(0, a, z, 0.03, b, z + 0.16, wood, bevel=0.008), span(0, a, z + 0.9, 0.035, b, z + 0.96, wood, bevel=0.008)
    moved([o for o in bpy.data.objects if o not in before], Matrix.Translation((back, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    for a, b in ((-HALF, -3.36), (-2.14, -0.64), (0.64, 2.14), (3.36, HALF)):
        span(0, a, z, 0.03, b, z + 0.16, wood, bevel=0.008), span(0, a, z + 0.9, 0.035, b, z + 0.96, wood, bevel=0.008)
    for a, b, repeat in ((0.25, 1.2, 5.8), (3.34, 3.98, 8.6)):
        runner = quad([(a, -HALF + 0.3, z + 0.005), (b, -HALF + 0.3, z + 0.005), (b, HALF - 0.3, z + 0.005), (a, HALF - 0.3, z + 0.005)], material("galleryrunner", scan="westrug", tile=1.0))
        for loop, uv in zip(runner.data.uv_layers[0].data, ((0, 0), (0.7, 0), (0.7, repeat), (0, repeat))):
            loop.uv = uv


def house():
    c = stuff()
    shell(c)
    windows(c)
    leaves = batwings(c)
    bar(c)
    back_bar(c)
    poker(c)
    keys, facts = piano(c)
    stove(c)
    gallery(c)
    chandelier((6.7, -0.42, 2.46), ROOM["under"] - 0.12, c)
    on_the_walls(c)
    checkers(c)
    oil_painting(c)
    facts["stove"], facts["mug"] = STOVE + Vector((0.15, -0.08, 1.22)), TABLE + Vector((-0.16, -0.265, 0.79))
    facts["flames"] = flames
    facts["hinges"] = [Vector((FRONT + 0.09, s * ENTRY["half"], 0)) for s in (1, -1)]
    for row in colliders:
        if len(row) == 4:
            row.append("downstairs")
    return [leaf for _, leaf in leaves], keys, facts
