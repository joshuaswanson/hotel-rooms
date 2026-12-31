"""What fills the Paris apartment: a bed under a crown, a bath behind a screen, a fireside, a supper on a bistro table, an unfinished painting, and one that ought to be in the Louvre."""

import random

import disco_things
import numpy as np
from castle_things import hung
from castle_house import along, oblong, standing, tube, turned_to
from corridor_door import join_leaf
from diner_things import extent
from diner_things import prop as stood
from disco_house import surface
from france_house import CANDLE, SHADE, bitten, inner_leaf, lamp, palmette, swept
from france_plan import *
from kit import *
from trimmings import moved, sheet

disco_things.DISCO = ROOT / "assets" / "france"
rng = random.Random(75007)
FLAMES, SPOTS = [], {}


def light_up(mat):
    """Give a picture that was made to glow by itself a surface that lamps can fall on."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    picture = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
    if picture and not any(n.type == "BSDF_PRINCIPLED" for n in nodes):
        surface_, out = nodes.new("ShaderNodeBsdfPrincipled"), next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        surface_.inputs["Roughness"].default_value = 0.6
        links.new(picture.outputs["Color"], surface_.inputs["Base Color"]), links.new(surface_.outputs[0], out.inputs["Surface"])
        for node in [n for n in nodes if n.type in ("EMISSION", "LIGHT_PATH", "BSDF_TRANSPARENT", "MIX_SHADER")]:
            nodes.remove(node)


def prop(name, at, **options):
    """A found piece. Copies of one share the materials of the first."""
    parts = stood(name, at, **options)
    for obj in parts:
        for mat in obj.data.materials:
            light_up(mat)
        for slot in obj.material_slots:
            slot.material = bpy.data.materials.get(slot.material.name.split(".")[0], slot.material)
    return parts


def canvas(name, at, wide, tall, out, c, frame=0.085, mat=None):
    """A painting in a gilt frame, flat against whatever is behind it. `out` is the way it looks."""
    at, out = Vector(at), Vector(out).normalized()
    side, up = Vector((0, 0, 1)).cross(out), Vector((0, 0, 1))
    spot = lambda a, b, d: at + side * a + up * b + out * d
    parts = [picture(at + out * 0.016, wide, tall, out, mat or material(f"canvas_{name}", image=str(disco_things.DISCO / f"{name}.jpg"), rough=0.55))]
    w, h = wide / 2, tall / 2
    ring = oblong(-w - frame, -h - frame, w + frame, h + frame)
    parts.append(swept(ring, [(0, 0), (0, 0.030), (0.010, 0.044), (0.024, 0.047), (0.034, 0.036), (0.046, 0.032), (0.062, 0.022), (0.070, 0.028), (0.078, 0.026), (frame + 0.004, 0.014)], spot, c["gilt"], name="gilding"))
    for a in (-1, 1):
        for b in (-1, 1):
            for k in range(5):
                t = math.radians(k * 22.5)
                p = spot(a * (w + 0.045) - a * 0.075 * math.cos(t) * 0.9, b * (h + 0.045) - b * 0.075 * math.sin(t) * 0.9, 0.046)
                parts.append(tube([spot(a * (w + 0.055), b * (h + 0.055), 0.046), p], 0.0065, c["gilt"], resolution=2, smooth_path=False, name="gilding"))
    return parts


def lampshade(at, c, tall=0.50, wide=0.17, energy=15, power=2.4):
    """A brass column under a pleated silk shade."""
    at = Vector(at)
    foot = tall * 0.52
    lathe([(0, 0), (0.070, 0), (0.072, 0.010), (0.050, 0.022), (0.022, 0.034), (0.016, 0.060), (0.030, 0.100), (0.034, 0.130), (0.018, 0.165), (0.012, 0.19), (0.012, foot), (0.006, foot + 0.02), (0, foot + 0.02)], at, c["brass"], segments=28, name="lampfoot")
    glow = material("parisshade", (0.86, 0.66, 0.42), 0.8, glow=(1.0, 0.56, 0.25), power=power)
    rows = []
    for t in np.linspace(0, 1, 7):
        r = wide * (0.62 + 0.38 * (1 - t) ** 1.15)
        rows.append([at + Vector(((r + 0.0022 * math.cos(k * math.pi)) * math.cos(k / 120 * math.tau), (r + 0.0022 * math.cos(k * math.pi)) * math.sin(k / 120 * math.tau), foot - 0.02 + (tall - foot + 0.02) * t)) for k in range(121)])
    turned_to(surface("shade", rows, glow, 20), (0, 0, 1))
    for z, r in ((foot - 0.02, wide), (tall, wide * 0.62)):
        torus(r + 0.001, 0.0035, at + Vector((0, 0, z)), c["gilt"], segments=48, sides=6)
    lamp("POINT", at + Vector((0, 0, foot + 0.06)), energy, SHADE, 2, size=0.05)
    lamp("AREA", at + Vector((0, 0, tall + 0.02)), energy * 0.6, SHADE, 2, size=wide, rot=(180, 0, 0))


def bed(c):
    """A carved head and foot upholstered in toile, and a crown on the wall that lets down its curtains."""
    b = BED
    u, half, y0, y1, top = b["u"], b["half"], b["foot"], b["head"], b["top"]

    def curve(high, low, shoulder):
        xs = np.linspace(1, -1, 41)
        return [(x * half, low + (high - low) * (1 - abs(x) ** 2.6) ** 0.55 * 0.72 + (high - low) * 0.28 * math.exp(-((x / 0.34) ** 2))) for x in xs] + [(-half, shoulder), (half, shoulder)]

    for y, high, low, out in ((y1, 1.52, 1.06, -1), (y0, 0.86, 0.62, -1)):
        ring = [(u + a, z) for a, z in curve(high, low, 0.26)]
        along(ring, y - 0.030, y + 0.030, c["trim"], bevel=0.010, name="bedend")
        for f in (-1, 1):
            tube([(a, y + f * 0.026, z) for a, z in ring], 0.026, c["trim"], closed=True, resolution=3, step=2, smooth_path=False, name="bedcarving")
            tube([(u + (a - u) * 0.945, y + f * 0.034, z - 0.038 if z > 0.4 else z + 0.045) for a, z in ring], 0.0055, c["gilt"], closed=True, resolution=2, smooth_path=False, name="gilding")
            palmette(lambda a, z, d, f=f, y=y: Vector((a, y + f * (0.040 + d), z)), u, high - 0.02, 0.11, c)
        inner = [(u + (a - u) * 0.90, z - 0.075 if z > 0.4 else z + 0.09) for a, z in ring]
        for f in (-1, 1):
            along([(a, z) for a, z in inner], y + f * 0.030 - 0.012, y + f * 0.030 + 0.012, c["toile"], bevel=0.011, name="padding")
            studs([Vector((a, y + f * 0.044, z)) for a, z in inner[:41:1]], (0, f, 0), 0.0055, c["brass"])
    for x in (-1, 1):
        box((0.05, y1 - y0, 0.20), (u + x * (half - 0.025), (y0 + y1) / 2, 0.36), c["trim"], bevel=0.012)
        tube([(u + x * (half + 0.004), y0 + 0.05, 0.36), (u + x * (half + 0.004), y1 - 0.05, 0.36)], 0.006, c["gilt"], resolution=2, smooth_path=False)
        for y in (y0, y1):
            tube([(u + x * (half - 0.02), y, 0.34), (u + x * (half + 0.018), y, 0.24), (u + x * (half + 0.004), y, 0.11), (u + x * (half + 0.022), y, 0.02)], 0.026, c["trim"], resolution=3)
            sphere(0.034, (u + x * (half + 0.024), y, 0.030), c["trim"], segments=16, scale=(1, 1, 0.85))
    inside = half - 0.07
    a, d = y0 + 0.05, y1 - 0.05
    mattress = box((2 * inside, d - a, 0.30), (u, (a + d) / 2, top - 0.15), c["linen"], bevel=0.07, segments=5)

    def cover(name, start, end, mat, lift, thick, drop, seed):
        """Lies on the mattress and falls over its sides."""
        wide = 2 * (half + drop)

        def roll(past, r=0.055):
            angle = min(max(past, 0) / r, math.pi / 2)
            return r * math.sin(angle), r * (1 - math.cos(angle)) + max(past - r * math.pi / 2, 0)

        def point(s, t):
            across, y = (s - 0.5) * wide, start + (end - start) * t
            x, down = roll(abs(across) - half + 0.02)
            ripple = (0.016 * noise.noise(Vector((s * 5, t * 5, seed))) + 0.007 * noise.noise(Vector((s * 13, t * 14, seed)))) * (1 - min(down * 9, 1))
            hang = 0.016 * math.sin(y * 21 + seed) * min(down * 5, 1)
            return Vector((u + math.copysign(min(abs(across), half - 0.02) + x * (1 + 9 * lift) + hang, across), y, top + lift + ripple - down))

        return sheet(point, 96, 80, (wide, abs(end - start)), mat, thick, name)

    cover("undersheet", a + 0.02, d - 0.03, c["linen"], 0.006, 0.005, 0.10, 3)
    cover("counterpane", a + 0.02, d - 0.60, c["toile"], 0.050, 0.022, 0.30, 7)
    cover("turndown", d - 0.86, d - 0.56, c["linen"], 0.082, 0.010, 0.26, 11)
    cover("throw", a + 0.04, a + 0.56, c["wool"], 0.086, 0.020, 0.34, 19)
    bpy.context.view_layer.update()
    down = [mattress, *(o for o in bpy.data.objects if o.name.startswith(("undersheet", "turndown", "counterpane")))]
    behind = [o for o in bpy.data.objects if o.name.startswith("padding") and o.matrix_world.translation.y > y1 - 0.2 or o.name.startswith("bedend")]
    laid = []
    for size, x, off, mat, tilt, seed in (
        ((0.74, 0.50, 0.20), -0.41, 0.14, "linen", 62, 5), ((0.74, 0.50, 0.20), 0.41, 0.14, "linen", 62, 9),
        ((0.60, 0.46, 0.18), -0.36, 0.33, "toile", 56, 13), ((0.60, 0.46, 0.18), 0.36, 0.33, "toile", 56, 17),
        ((0.46, 0.30, 0.15), 0.0, 0.50, "silk", 50, 23),
    ):
        soft = pillow(size, (u + x, y1 - off, top + 0.34), c[mat], rot=(tilt, 0, (seed % 5) - 2), seed=seed)
        lean_back(soft, [*down, *behind, *laid])
        laid.append(soft)
    collider(u - half - 0.10, y0 - 0.06, u + half + 0.10, HALF)
    crown(c, u)


def crown(c, u):
    """Half a gilt crown with a silk lining, and two curtains drawn aside to the head of the bed."""
    z, r = 3.18, 0.44
    ring = lambda s, k=1.0: Vector((u + r * k * math.cos(math.pi * s), HALF - 0.02 - 0.36 * k * math.sin(math.pi * s), 0))
    for low, high, deep in ((0.0, 0.035, 0.016), (0.10, 0.125, 0.012)):
        tube([ring(s) + Vector((0, 0, z + (low + high) / 2)) for s in np.linspace(0, 1, 33)], deep, c["gilt"], resolution=3, smooth_path=False, name="crown")
    turned_to(surface("crown", [[ring(s) + Vector((0, 0, z + h)) for s in np.linspace(0, 1, 41)] for h in (0.0, 0.12)], c["gilt"], 60), (0, -1, 0))
    for k in range(9):
        s = (k + 0.5) / 9
        tall = 0.15 if k % 2 == 0 else 0.10
        foot, way_ = ring(s) + Vector((0, 0, z + 0.12)), (ring(s) - Vector((u, HALF, 0))).normalized()
        for a in (-0.5, 0, 0.5):
            side = Vector((-way_.y, way_.x, 0))
            tube([foot, foot + way_ * 0.02 + side * a * 0.05 + Vector((0, 0, tall * 0.6)), foot + way_ * 0.045 + side * a * 0.11 + Vector((0, 0, tall * (1 - 0.25 * abs(a))))], 0.0085, c["gilt"], resolution=2, name="crown")
        sphere(0.013, foot + way_ * 0.045 + Vector((0, 0, tall + 0.012)), c["gilt"], segments=16)

    def back(s, t):
        fold = 0.020 * math.sin(s * math.tau * 9)
        wide = 0.36 + 0.42 * t ** 0.7
        return Vector((u + (0.5 - s) * 2 * wide, HALF - 0.055 + fold * 0.6, z + 0.03 - t * (z - 1.02)))

    turned_to(sheet(back, 150, 24, (2.2, 2.2), c["silk"], 0.004, "crownback"), (0, -1, 0))
    for side in (-1, 1):
        def fall(s, t, side=side):
            """From the rim of the crown out to a hook by the bed's head, then straight to the floor."""
            start = ring(0.5 - side * 0.5 * (0.10 + 0.90 * s))
            hook = Vector((u + side * (BED["half"] + 0.16), HALF - 0.10 - 0.17 * s, 1.22))
            k = min(t / 0.62, 1)
            bow = math.sin(math.pi * k) * 0.10
            across = start.lerp(hook, k ** 1.25)
            z_ = (z + 0.02) + (1.22 - z - 0.02) * k ** 0.92 - bow * (0.4 + 0.6 * s)
            if t > 0.62:
                low = (t - 0.62) / 0.38
                across = hook + Vector((side * 0.05 * low, -0.30 * s * low ** 0.7, 0))
                z_ = 1.22 - 1.19 * low
            pinch = math.exp(-(((t - 0.62) / 0.10) ** 2))
            fold = math.sin(s * math.tau * 5.5 + 0.6 * math.sin(t * 4)) * (0.036 - 0.018 * pinch)
            return Vector((across.x + side * fold * 0.8, across.y + fold * 0.7, z_))

        cloth = sheet(fall, 110, 90, (1.5, 3.3), c["toile"], 0.006, "crowncurtain")
        cloth.data.shade_smooth()
        hook = Vector((u + side * (BED["half"] + 0.16), HALF - 0.185, 1.22))
        tube([hook + Vector((0.085 * math.cos(a), 0.115 * math.sin(a), 0.03 * math.sin(a))) for a in np.linspace(0, math.tau, 21)[:-1]], 0.012, c["gilt"], closed=True, resolution=2)
        lathe([(0, 0), (0.028, 0), (0.022, 0.09), (0.011, 0.11), (0.020, 0.13), (0, 0.155)], hook + Vector((0, -0.12, -0.19)), c["gilt"], segments=12, name="tassel")


def curtains(c):
    """Blue silk beside every window, and two swags across the top of it from a gilded pole."""
    u, z = FRONT - 0.17, 3.60
    for v in WINDOWS:
        tube([(u, v - 1.42, z), (u, v + 1.42, z)], 0.021, c["gilt"], resolution=4, smooth_path=False, name="pole")
        for s in (-1, 1):
            lathe([(0, 0), (0.030, 0.004), (0.022, 0.020), (0.040, 0.050), (0.040, 0.070), (0.018, 0.105), (0, 0.125)], (u, v + s * 1.42, z), c["gilt"], rot=(-90 * s, 0, 0), segments=18)
            span(u - 0.01, v + s * 1.33 - 0.012, z - 0.012, FRONT, v + s * 1.33 + 0.012, z + 0.012, c["gilt"], bevel=0.004)
            hung((u, v + s * 1.36), (u, v + s * 0.76), 0.015, z - 0.01, c["silk"], 1.18, folds=5.5, deep=0.046, pinch=0.52)
        for k in (-1, 1):
            middle, wide = v + k * 0.64, 0.68

            def swag(s, t):
                a = 2 * s - 1
                sag = (1 - a * a) ** 0.85
                fold = 0.030 * math.sin(t * math.tau * 4.2 - 1.2 * a * a) * (0.35 + 0.65 * sag)
                return Vector((u - 0.030 - 0.10 * sag * math.sin(math.pi * min(t + 0.12, 1) * 0.72) - fold, middle + a * wide * (1 - 0.05 * t), z + 0.022 - (0.045 + 0.40 * sag) * t - 0.03 * sag * t * t))

            turned_to(sheet(swag, 46, 44, (1.6, 0.75), c["silk"], 0.005, "swag"), (-1, 0, 0))
            rim = [swag(s, 1.0) for s in np.linspace(0, 1, 40)]
            tube([p + Vector((-0.004, 0, -0.004)) for p in rim], 0.008, c["gilt"], resolution=2, smooth_path=False, name="fringe")


def fireside(c):
    h = HEARTH
    u, shelf, face = h["u"], h["shelf"], h["face"]
    bark, cut = material("parisbark", scan="pine_bark", tile=0.35, mapping="grain", tint=(0.42, 0.36, 0.32)), material("pariscut", scan="oak_veneer_01", tile=0.2, tint=(0.62, 0.50, 0.38))
    for x, y, z, r, long, turn, tip in ((0.0, -0.08, 0.165, 0.055, 0.66, 3, 0), (0.02, 0.07, 0.160, 0.048, 0.62, -5, 0), (-0.02, -0.01, 0.245, 0.046, 0.56, 9, 4), (0.05, 0.0, 0.055, 0.036, 0.48, -12, 0)):
        cylinder(r, long, (u + x, -HALF + y, z), bark, rot=(0, 90 + tip, turn), segments=14, bevel=0.004, top=r * 0.9)
        cylinder(r * 0.88, long + 0.004, (u + x, -HALF + y, z), cut, rot=(0, 90 + tip, turn), segments=14, bevel=0, top=r * 0.80)
    for x, y, r in ((-0.20, 0.04, 0.05), (0.05, 0.08, 0.06), (0.18, 0.0, 0.05), (-0.04, -0.06, 0.055)):
        sphere(r, (u + x, -HALF + y, 0.030), c["ember"], segments=20, scale=(1.2, 1, 0.5))
    clock = prop("clock", (u, face - 0.10, shelf), tall=0.46, turn=90, ratio=0.12)
    assert clock
    for s in (-1, 1):
        candelabrum(c, (u + s * 0.60, face - 0.12, shelf), tall=0.40)
    prop("bergere", (*CHAIRS[0][:2], 0.004), tall=1.06, turn=CHAIRS[0][2]), prop("bergere", (*CHAIRS[1][:2], 0.004), tall=1.06, turn=CHAIRS[1][2])
    for x, y, _ in CHAIRS:
        collider(x - 0.34, y - 0.34, x + 0.34, y + 0.34)
    carpet = prop("rug", (*RUG, 0.001), wide=3.60)
    assert carpet
    parts = prop("gilttable", (*TABLE, 0.006), tall=0.62, ratio=0.25)
    top = extent(parts)[1].z
    collider(TABLE[0] - 0.33, TABLE[1] - 0.33, TABLE[0] + 0.33, TABLE[1] + 0.33)
    x, y = TABLE
    flavours(prop("macarons", (x - 0.17, y + 0.12, top), tall=0.36, ratio=0.035))
    champagne(c, (x + 0.15, y - 0.07, top))
    for a, b in ((-0.02, -0.22), (0.13, 0.20)):
        coupe(c, (x + a, y + b, top))
    SPOTS["table"] = (x, y, top)
    prop("chaise", (*CHAISE, 0), tall=0.98, turn=-90)
    collider(CHAISE[0] - 1.0, CHAISE[1] - 0.34, CHAISE[0] + 1.0, CHAISE[1] + 0.34)


def flavours(parts):
    """Rose, pistachio, lemon, violet and vanilla, a tier of each."""
    tones = [material(f"macaron{k}", tone, 0.62) for k, tone in enumerate(((0.78, 0.30, 0.36), (0.42, 0.56, 0.22), (0.86, 0.66, 0.24), (0.46, 0.30, 0.56), (0.84, 0.74, 0.56)))]
    plinth = material("macaronstand", (0.86, 0.84, 0.80), 0.3)
    low, high = extent(parts)
    middle = (low + high) / 2
    for obj in parts:
        mesh, world = obj.data, obj.matrix_world
        mesh.materials.clear()
        for mat in (*tones, plinth):
            mesh.materials.append(mat)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        seen = set()
        for face in bm.faces:
            if face.index in seen:
                continue
            island, edge = [], [face]
            seen.add(face.index)
            while edge:
                f = edge.pop()
                island.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            edge.append(g)
            points = [world @ v.co for f in island for v in f.verts]
            a, b = (Vector(map(pick, zip(*points))) for pick in (min, max))
            around = math.hypot((a.x + b.x) / 2 - middle.x, (a.y + b.y) / 2 - middle.y) < 0.012 and (a.z + b.z) / 2 < low.z + 0.31
            tier = int(((a.z + b.z) / 2 - low.z) / (high.z - low.z) * 8.5) % 5
            for f in island:
                f.material_index = 5 if around else tier
        bm.to_mesh(mesh)
        bm.free()


def candelabrum(c, at, turn=0, tall=0.40):
    parts = prop("candelabrum", at, tall=tall, turn=turn)
    points = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    reach = lambda p: p.x - at[0]
    ends = max(reach(p) for p in points)
    for low, high in ((-9, -0.5 * ends), (-0.3 * ends, 0.3 * ends), (0.5 * ends, 9)):
        top = max((p for p in points if low < reach(p) < high), key=lambda p: p.z)
        FLAMES.append(to_world(top + Vector((0, 0, 0.002))))
    lamp("POINT", Vector(at) + Vector((0, 0.05, tall + 0.09)), 7, SHADE, 2, size=0.06)


def champagne(c, at):
    """A silver bucket of ice, and a bottle in it with its cork still wired down."""
    at = Vector(at)
    lathe([(0, 0.004), (0.060, 0.004), (0.066, 0.0), (0.070, 0.010), (0.062, 0.024), (0.074, 0.050), (0.092, 0.150), (0.098, 0.196), (0.106, 0.200), (0.106, 0.208), (0.094, 0.206), (0.088, 0.150), (0.070, 0.056), (0, 0.05)], at, c["steel"], segments=48, name="bucket")
    for s in (-1, 1):
        torus(0.022, 0.0045, at + Vector((s * 0.112, 0, 0.150)), c["steel"], rot=(90, 0, 0), segments=20, sides=8)
    ice = material("glass_ice", (0.86, 0.94, 1.0), 0.08, alpha=0.35)
    for k in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(0.045, 0.078)
        box((0.026, 0.024, 0.022), at + Vector((r * math.cos(a), r * math.sin(a), rng.uniform(0.165, 0.200))), ice, rot=tuple(rng.uniform(0, 90) for _ in range(3)), bevel=0.004)
    parts = prop("champagne", at + Vector((0, 0, 0.055)), tall=0.315, tilt=(0, 9))
    points = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    top = max(points, key=lambda p: p.z)
    axis = Vector((math.sin(math.radians(9)), 0, math.cos(math.radians(9))))
    mouth = Vector((at.x, at.y, at.z + 0.055)) + axis * 0.315
    mouth = mouth if (mouth - top).length < 0.05 else top
    cork = [lathe([(0, 0), (0.0095, 0), (0.0105, 0.012), (0.0145, 0.018), (0.0155, 0.030), (0.011, 0.038), (0, 0.040)], mouth - axis * 0.004, material("champagnecork", scan="cork", tile=0.05), rot=(0, 9, 0), segments=18)]
    cork.append(lathe([(0, 0.0405), (0.010, 0.0400), (0.0125, 0.036)], mouth - axis * 0.004, c["gilt"], rot=(0, 9, 0), segments=18))
    SPOTS["cork"], SPOTS["axis"] = tuple(mouth), tuple(axis)
    SPOTS["cork_leaf"] = join_leaf(cork, "cork", mouth)


def coupe(c, at, full=False):
    at = Vector(at)
    lathe([(0, 0), (0.033, 0), (0.034, 0.002), (0.005, 0.006), (0.0035, 0.02), (0.0035, 0.080), (0.010, 0.092), (0.036, 0.106), (0.045, 0.130), (0.0455, 0.142), (0.0440, 0.142), (0.0435, 0.130), (0.034, 0.108), (0, 0.095)], at, c["wine"], segments=36, name="coupe")
    if full:
        lathe([(0, 0.096), (0.034, 0.109), (0.0425, 0.128), (0, 0.128)], at, c["bubbles"], segments=36, name="champagne")


def supper(c):
    """Bread, cheese, a good year, and two chairs that look at the view."""
    x, y = BISTRO
    parts = prop("cafetable", (x, y, 0), tall=0.735)
    top = extent(parts)[1].z
    collider(x - 0.38, y - 0.38, x + 0.38, y + 0.38)
    for v, turn in ((y - 0.72, 170), (y + 0.70, -14)):
        prop("cafechair", (x - 0.06, v, 0), tall=0.86, turn=turn)
        collider(x - 0.28, v - 0.2, x + 0.18, v + 0.2)
    prop("cheese", (x - 0.12, y - 0.14, top), wide=0.36, turn=80, ratio=0.35)
    prop("camembert", (x + 0.20, y - 0.24, top), tall=0.036, turn=30)
    prop("baguette", (x - 0.02, y + 0.255, top), wide=0.56, turn=78, only=("Bread",))
    lathe([(0, 0), (0.060, 0), (0.068, 0.004), (0.098, 0.015), (0.100, 0.018), (0.095, 0.018), (0.066, 0.008), (0, 0.007)], (x - 0.22, y + 0.10, top), c["porcelain"], segments=48, name="plate")
    prop("croissant", (x - 0.225, y + 0.13, top + 0.008), wide=0.118, turn=20, ratio=0.2), prop("croissant", (x - 0.205, y + 0.065, top + 0.010), wide=0.112, turn=195, ratio=0.2)
    at = Vector((x + 0.21, y + 0.03, top))
    lathe([(0, 0.004), (0.030, 0.0), (0.037, 0.004), (0.0375, 0.150), (0.034, 0.180), (0.0165, 0.215), (0.0145, 0.225), (0.0145, 0.285), (0.0160, 0.287), (0.0160, 0.296), (0.0135, 0.298), (0.012, 0.29), (0, 0.29)], at, material("bordeauxglass", (0.010, 0.022, 0.012), 0.06, coat=1.0), segments=40, name="bottle")
    mat = material("winelabel", image="winelabel", rough=0.75)
    rows = [[at + Vector((0.0379 * math.cos(a), 0.0379 * math.sin(a), z)) for a in np.linspace(math.radians(118), math.radians(242), 25)] for z in (0.030, 0.128)]
    label = surface("label", rows, mat, 60)
    label.data.uv_layers.active or label.data.uv_layers.new(name="UVMap")
    uv = [(v % 25 / 24, v // 25) for v in range(50)]
    label.data.uv_layers.active.data.foreach_set("uv", [a for loop in label.data.loops for a in uv[loop.vertex_index]])
    label["keep_uv"] = True
    turned_to(label, (-1, 0, 0))
    for a, b in ((0.06, 0.13), (0.10, -0.06)):
        p = (x + a, y + b, top)
        lathe([(0, 0), (0.036, 0), (0.037, 0.002), (0.006, 0.008), (0.004, 0.02), (0.004, 0.085), (0.012, 0.096), (0.036, 0.125), (0.041, 0.155), (0.034, 0.205), (0.0325, 0.205), (0.0395, 0.155), (0.034, 0.125), (0, 0.102)], p, c["wine"], segments=40, name="glass")
        lathe([(0, 0.103), (0.033, 0.126), (0.0385, 0.150), (0, 0.150)], p, c["rouge"], segments=36, name="wine")
    prop("snail", (x + 0.30, y + 0.24, top), tall=0.030, turn=40)


def studio(c):
    """The view from the balcony, half finished, on an easel that turns its back to it."""
    x, y = EASEL
    parts = prop("easel", (x, y, 0), tall=2.12, turn=-90)
    collider(x - 0.30, y - 0.30, x + 0.30, y + 0.30)
    points = np.array([o.matrix_world @ v.co for o in parts for v in o.data.vertices])
    SPOTS["easel"] = (points.min(0).tolist(), points.max(0).tolist())
    front = points[(points[:, 2] > 1.1) & (points[:, 2] < 1.5)][:, 0].min()
    ledge = points[(points[:, 2] > 0.6) & (points[:, 2] < 1.1) & (points[:, 0] < front + 0.02)]
    low = float(ledge[:, 2].max()) if len(ledge) else 0.86
    wide, tall = 0.64, 0.80
    print("@@ easel front", round(front, 3), "ledge", round(low, 3))
    span(front - 0.026, y - wide / 2, low, front - 0.002, y + wide / 2, low + tall, material("stretcher", scan="rough_linen", tile=0.5, tint=(0.9, 0.86, 0.78)), bevel=0.003)
    study = picture((front - 0.0275, y, low + tall / 2), wide - 0.004, tall - 0.004, (-1, 0, 0), material("canvas_study", image="study", rough=0.62))
    assert study
    stool = (x - 0.18, y + 0.62)
    lathe([(0, 0.545), (0.165, 0.545), (0.17, 0.555), (0.17, 0.575), (0.16, 0.585), (0, 0.588)], (*stool, 0), c["wood"], segments=36, name="stool")
    for k in range(3):
        a = k / 3 * math.tau + 0.4
        tube([(stool[0] + 0.10 * math.cos(a), stool[1] + 0.10 * math.sin(a), 0.55), (stool[0] + 0.19 * math.cos(a), stool[1] + 0.19 * math.sin(a), 0.0)], 0.013, c["wood"], resolution=3, smooth_path=False)
    collider(stool[0] - 0.17, stool[1] - 0.17, stool[0] + 0.17, stool[1] + 0.17)
    prop("palette", (*stool, 0.588), wide=0.27, turn=40, ratio=0.12)
    for k, tone in enumerate(((0.05, 0.12, 0.45), (0.70, 0.36, 0.05), (0.72, 0.10, 0.05), (0.85, 0.82, 0.74))):
        at = Vector((stool[0] - 0.10 + 0.012 * k, stool[1] - 0.10 + 0.05 * k, 0.598))
        lathe([(0, 0), (0.0085, 0), (0.0095, 0.004), (0.0095, 0.045), (0.004, 0.052), (0.004, 0.060), (0, 0.060)], at, material(f"painttube{k}", tone, 0.35), rot=(90, 0, rng.uniform(40, 130)), segments=12)
    prop("dressform", (6.72, 4.66, 0), tall=1.62, turn=-60)
    prop("beret", (6.72, 4.66, 1.605), wide=0.245, turn=30, tilt=(12, -9), paint=material("beretfelt", scan="poly_wool_herringbone", tile=0.3, tint=(0.16, 0.022, 0.024)))
    collider(6.52, 4.46, 6.92, 4.86)


def bathing(c):
    """A bath on gilded paws, a tall tap, and a screen for whoever is shy."""
    u, v = TUB
    prop("tub", (u, v, 0), tall=0.70, turn=90, ratio=0.5)
    collider(u - 0.37, v - 0.80, u + 0.37, v + 0.80)
    x, y = u + 0.0, v + 0.92
    for s in (-1, 1):
        tube([(x + s * 0.075, y, 0.0), (x + s * 0.075, y, 0.86)], 0.0125, c["brass"], resolution=3, smooth_path=False)
        lathe([(0, 0), (0.032, 0), (0.032, 0.006), (0.014, 0.012), (0, 0.012)], (x + s * 0.075, y, 0), c["brass"], segments=20)
        for a in range(4):
            t = a / 4 * math.tau + 0.4
            tube([(x + s * 0.135, y, 0.90), (x + s * 0.135, y + 0.032 * math.cos(t), 0.90 + 0.032 * math.sin(t))], 0.0055, c["brass"], resolution=2, smooth_path=False)
        tube([(x + s * 0.05, y, 0.90), (x + s * 0.14, y, 0.90)], 0.013, c["brass"], resolution=3, smooth_path=False)
        sphere(0.010, (x + s * 0.147, y, 0.90), c["porcelain"], segments=12)
    tube([(x - 0.09, y, 0.88), (x + 0.09, y, 0.88)], 0.020, c["brass"], resolution=4, smooth_path=False)
    tube([(x, y, 0.88), (x, y - 0.05, 1.00), (x, y - 0.13, 1.03), (x, y - 0.19, 0.98), (x, y - 0.20, 0.92)], 0.0135, c["brass"], resolution=4)
    screen(c, 0.42, 1.96)
    stool = (1.70, 3.05)
    lathe([(0, 0), (0.12, 0), (0.12, 0.02), (0.05, 0.05), (0.035, 0.12), (0.05, 0.30), (0.10, 0.42), (0.17, 0.44), (0.17, 0.465), (0, 0.465)], (*stool, 0), c["marble"], segments=40, name="stand")
    collider(stool[0] - 0.17, stool[1] - 0.17, stool[0] + 0.17, stool[1] + 0.17)
    towel = material("paristowel", scan="creamknit", tile=0.12)
    for k in range(3):
        cushion((0.27 - 0.012 * k, 0.19 - 0.008 * k, 0.052), (stool[0] + 0.004 * k, stool[1], 0.488 + 0.046 * k), towel, rot=(0, 0, 8 - 9 * k), puff=0.18, wrinkle=0.002, resolution=16, seed=k)
    cushion((0.075, 0.050, 0.026), (stool[0], stool[1], 0.638), material("savon", (0.52, 0.56, 0.30), 0.5), puff=0.4, wrinkle=0.0, resolution=10, rot=(0, 0, 25))
    dressing(c)


def screen(c, u, v):
    """Three leaves of toile in gilded frames, folded a little."""
    corners = [(u - 0.22, v + 0.10), (u + 0.30, v - 0.06), (u + 0.86, v + 0.10), (u + 1.40, v - 0.05)]
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        run, way_ = math.dist((x0, y0), (x1, y1)), Vector((x1 - x0, y1 - y0, 0)).normalized()
        side = Vector((-way_.y, way_.x, 0))
        base = Matrix(((way_.x, 0, side.x, x0), (way_.y, 0, side.y, y0), (0, 1, 0, 0), (0, 0, 0, 1)))
        g = 0.012
        high = lambda a: 1.62 + 0.16 * math.sin(math.pi * (a - g) / (run - 2 * g)) ** 0.7
        ring = [(g, 0.10), (run - g, 0.10)] + [(a, high(a)) for a in np.linspace(run - g, g, 19)]
        plate(ring, 0.016, base, c["toile"], bevel=0, name="screen")
        lay = lambda a, b, d, base=base: base @ Vector((a, b, d))
        for f in (-1, 1):
            swept(ring, [(0, 0), (0, 0.012), (0.008, 0.017), (0.022, 0.014), (0.030, 0.0)], lambda a, b, d, f=f: lay(a, b, f * (0.008 + d)), c["gilt"], name="gilding")
        for a in (g + 0.02, run - g - 0.02):
            tube([lay(a, 0.11, 0), lay(a, 0.0, 0)], 0.012, c["gilt"], resolution=2, smooth_path=False)
    collider(u - 0.22, v - 0.10, u + 1.40, v + 0.12)


def dressing(c):
    """A marble shelf on gilt legs under an oval glass."""
    u, wide, deep, top = 2.60, 0.84, 0.36, 0.84
    v = HALF - 0.05
    plate([(u - wide / 2, v), (u + wide / 2, v), (u + wide / 2 - 0.03, v - deep + 0.06), (u + 0.22, v - deep), (u - 0.22, v - deep), (u - wide / 2 + 0.03, v - deep + 0.06)], 0.030, Matrix.Translation((0, 0, top - 0.015)), c["marble"], bevel=0.008, name="console")
    apron = [(u + a, top - 0.03 - (0.06 + 0.05 * math.cos(a / (wide / 2) * math.pi * 1.5) ** 2)) for a in np.linspace(-wide / 2 + 0.05, wide / 2 - 0.05, 31)]
    along([(u + wide / 2 - 0.05, top - 0.03), (u - wide / 2 + 0.05, top - 0.03), *apron], v - deep + 0.05, v - deep + 0.075, c["gilt"], bevel=0.004, name="gilding")
    palmette(lambda a, b, d: Vector((a, v - deep + 0.05 - d, b)), u, top - 0.10, 0.09, c)
    for s in (-1, 1):
        for y, bow in ((v - deep + 0.07, -0.05), (v - 0.05, 0.0)):
            x = u + s * (wide / 2 - 0.08)
            tube([(x, y, top - 0.04), (x + s * 0.045, y + bow, top - 0.16), (x - s * 0.01, y + bow * 0.2, 0.36), (x - s * 0.02, y, 0.12), (x + s * 0.02, y + bow * 0.6, 0.012)], 0.019, c["gilt"], resolution=3, name="gilding")
    collider(u - wide / 2, v - deep, u + wide / 2, HALF)
    prop("mirror", (u, HALF - 0.045, 1.18), tall=1.24, turn=0)
    ring = [(u + 0.305 * math.cos(a), 1.80 + 0.385 * math.sin(a)) for a in np.linspace(0, math.tau, 49)[:-1]]
    along(ring, HALF - 0.052, HALF - 0.048, c["silver"], bevel=0, name="glassoval")
    prop("perfume", (u - 0.30, v - 0.15, top), tall=0.17, turn=90, ratio=0.3)
    prop("peony", (u + 0.27, v - 0.17, top), tall=0.44, ratio=0.09)
    at = Vector((u - 0.04, v - 0.20, top))
    lathe([(0, 0), (0.05, 0), (0.075, 0.008), (0.078, 0.012), (0.05, 0.006), (0, 0.006)], at, c["steel"], segments=36, name="tray")
    lathe([(0, 0), (0.008, 0), (0.009, 0.05), (0.006, 0.052), (0.006, 0.075), (0, 0.078)], at + Vector((0.02, 0, 0.006)), material("lipstick", (0.55, 0.012, 0.03), 0.3), segments=14)


def writing(c):
    """A desk with too many drawers under the wet street that Caillebotte painted."""
    u, v = DESK
    parts = prop("secretary", (u, v, 0), tall=1.10, turn=90, ratio=0.2)
    low, high = extent(parts)
    SPOTS["desk"] = (tuple(low), tuple(high))
    print("@@ desk", [round(x, 2) for x in (*low, *high)])
    collider(BACK, low.y, high.x, high.y)
    prop("cafechair", (high.x + 0.24, v + 0.10, 0), tall=0.86, turn=-78)
    collider(high.x + 0.02, v - 0.12, high.x + 0.46, v + 0.32)
    lampshade((low.x + 0.20, v + 0.34, high.z), c, tall=0.42, wide=0.13, energy=11)
    prop("books", (low.x + 0.20, v - 0.30, high.z), wide=0.27, turn=70)
    canvas("rainy", (BACK + 0.034, v, 2.16), 1.20, 0.92, (1, 0, 0), c)
    canvas("montorgueil", (BACK + 0.034, -4.45, 2.32), 0.56, 0.90, (1, 0, 0), c)
    canvas("terrace", (6.36, -HALF + 0.034, 1.98), 0.66, 0.82, (0, 1, 0), c)
    canvas("impression", (FRONT - 0.034, -1.65, 2.02), 0.84, 0.65, (-1, 0, 0), c)
    canvas("chatnoir", (BACK + 0.034, 1.62, 1.88), 0.60, 0.86, (1, 0, 0), c, frame=0.05)
    canvas("galette", (1.02, HALF - 0.034, 2.06), 0.98, 0.73, (0, -1, 0), c)


def music(c):
    """The gramophone, on a chest of its own."""
    u, v = MUSIC
    span(BACK + 0.04, v - 0.42, 0.10, u + 0.22, v + 0.42, 0.78, c["wood"], bevel=0.012)
    span(BACK + 0.02, v - 0.45, 0.78, u + 0.25, v + 0.45, 0.805, c["marble"], bevel=0.008)
    out = lambda a, b, d: Vector((u + 0.22 + d, a, b))
    for s in (-1, 1):
        swept(oblong(v + s * 0.205 - 0.185, 0.16, v + s * 0.205 + 0.185, 0.72), [(0, 0), (0, 0.008), (0.010, 0.013), (0.022, 0.010), (0.030, 0.0)], out, c["gilt"], name="gilding")
        sphere(0.012, out(v + s * 0.035, 0.46, 0.012), c["brass"], segments=12)
        for x in (BACK + 0.08, u + 0.17):
            tube([(x, v + s * 0.37, 0.14), (x + 0.012, v + s * 0.385, 0.08), (x, v + s * 0.37, 0.0)], 0.018, c["wood"], resolution=3)
    collider(BACK, v - 0.45, u + 0.25, v + 0.45)
    parts = prop("gramophone1", (u - 0.02, v, 0.805), tall=0.62, turn=0)
    low, high = extent(parts)
    SPOTS["gramophone"] = tuple((low + high) / 2)
    pedestal = (6.92, -4.72)
    lathe([(0, 0), (0.20, 0), (0.20, 0.08), (0.17, 0.11), (0.145, 0.14), (0.14, 0.18), (0.135, 0.95), (0.15, 0.98), (0.18, 1.01), (0.19, 1.04), (0.19, 1.08), (0, 1.08)], (*pedestal, 0), c["marble"], segments=48, name="pedestal")
    prop("napoleon", (*pedestal, 1.08), tall=0.52, turn=-125, ratio=0.08)
    collider(pedestal[0] - 0.2, pedestal[1] - 0.2, pedestal[0] + 0.2, pedestal[1] + 0.2)


def loot(c):
    """A steamer trunk, a silk hat, a visiting card, and a picture that somebody has begun to unwrap."""
    u, v = LOOT
    parts = prop("trunk", (u, v, 0), wide=1.02, turn=0)
    low, high = extent(parts)
    collider(low.x, -HALF, high.x, high.y)
    top = high.z - 0.012
    wide, tall, frame = 0.53, 0.77, 0.085
    lean = Matrix.Translation((u - 0.06, v + 0.02, top)) @ Matrix.Rotation(math.radians(14), 4, "X")
    before = set(bpy.data.objects)
    canvas("monalisa", (0, 0, tall / 2 + frame), wide, tall, (0, 1, 0), c, frame=frame)
    w, h = wide / 2 + frame, tall + 2 * frame
    torn = lambda s: 0.40 + 0.10 * s + 0.06 * noise.noise(Vector((s * 5, 1, 2))) + 0.022 * noise.noise(Vector((s * 23, 4, 2)))

    def paper(s, t):
        """Round the front from one side to the other, its torn edge falling away from the picture."""
        x, edge = (0.5 - s) * 2 * (w + 0.09), torn(s)
        past = max(abs(x) - w - 0.006, 0)
        z = -0.004 + (edge + 0.004) * t
        crumple = 0.008 * noise.noise(Vector((s * 9, t * 6, 3))) + 0.004 * noise.noise(Vector((s * 24, t * 17, 8)))
        curl = 0.10 * max(t - 0.62, 0) ** 1.6 * 4 * (0.6 + 0.6 * s)
        return Vector((math.copysign(min(abs(x), w + 0.006), x), 0.062 + crumple + curl - past * 1.0, z - 0.30 * curl))

    turned_to(sheet(paper, 90, 40, (0.9, 0.5), c["kraft"], 0.0012, "wrapping"), (0, 1, 0))
    for z in (0.13, 0.27):
        tube([(-w - 0.010, -0.02, z), (-w - 0.010, 0.066, z), (-0.2, 0.078, z + 0.004), (0.05, 0.077, z - 0.004), (w + 0.010, 0.068, z), (w + 0.010, -0.02, z)], 0.0024, c["string"], resolution=2, step=3)
    tube([(0.06, 0.076, 0.0), (0.062, 0.078, 0.13), (0.058, 0.078, 0.27)], 0.0024, c["string"], resolution=2)
    span(-w, -0.010, 0, w, 0.0, h, c["wood"], bevel=0)
    moved([o for o in bpy.data.objects if o not in before], lean)
    hat = prop("tophat", (u + 0.44, v + 0.12, top), wide=0.30, turn=25, ratio=0.06)
    print("@@ hat", [round(x, 2) for x in (*extent(hat)[0], *extent(hat)[1])], "trunk", [round(x, 2) for x in (*low, *high)])
    picture((u + 0.23, v + 0.235, top + 0.0012), 0.095, 0.055, (0, 0, 1), material("lupincard", image="lupincard", rough=0.7), up=(-0.25, -1, 0))
    for k in range(3):
        a = 0.5 + k * 1.9
        cushion((0.12 + 0.03 * k, 0.09, 0.035), (u - 0.42 + 0.02 * k, v + 0.62 + 0.16 * k, 0.018), c["kraft"], rot=(0, 0, 40 * k), puff=0.9, wrinkle=0.03, resolution=12, seed=k + 40)
        assert a


def overhead(c):
    """The chandelier, cut off where its chain goes into the ceiling."""
    u, v, low = CHANDELIER
    parts = prop("chandelier", (u, v, low), wide=0.98)
    for obj in parts:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > CEIL - 0.03], context="FACES")
        bm.transform(obj.matrix_world.inverted())
        bm.to_mesh(obj.data)
        bm.free()
    points = [o.matrix_world @ v_.co for o in parts for v_ in o.data.vertices if (o.matrix_world @ v_.co).z < CEIL]
    print("@@ chandelier", {o.data.materials[0].name: len(o.data.polygons) for o in parts}, round(max(p.z for p in points), 2))
    rim = {}
    for p in points:
        r = math.hypot(p.x - u, p.y - v)
        if r > 0.30:
            k = round(math.degrees(math.atan2(p.y - v, p.x - u)) / 6)
            if k not in rim or p.z > rim[k].z:
                rim[k] = p
    SPOTS["rim"] = {k: tuple(round(x, 3) for x in p) for k, p in sorted(rim.items())}
    lamp("POINT", (u, v, low + 0.62), 175, CANDLE, 1, size=0.34)
    lamp("POINT", (u, v, low + 0.20), 45, CANDLE, 1, size=0.30)
    SPOTS["chandelier"] = (u, v, low + 0.45)


def bedside(c):
    for u in (BED["u"] - 1.34, BED["u"] + 1.34):
        parts = scanned("ClassicNightstand_01", (u, HALF - 0.26, 0), rot=(0, 0, 0))
        low, high = extent(parts)
        collider(low.x, low.y, high.x, HALF)
        lampshade((u, HALF - 0.24, high.z), c, tall=0.52, wide=0.17, energy=15)
    prop("books", (BED["u"] - 1.34 + 0.02, HALF - 0.42, high.z), wide=0.20, turn=12)
    prop("espresso", (BED["u"] + 1.32, HALF - 0.42, high.z), wide=0.115, ratio=0.12)


def pots(c):
    """Geraniums on the ironwork."""
    line = BALCONY["u"][1] - 0.05
    clay = material("geraniumpot", scan="terracotta_floor_tiles", tile=0.8, tint=(1.0, 0.78, 0.66))
    for v in (-4.2, -2.3, 2.3, 4.2):
        span(line - 0.21, v - 0.42, 0.10, line - 0.03, v + 0.42, 0.27, clay, bevel=0.012)
        span(line - 0.195, v - 0.405, 0.265, line - 0.045, v + 0.405, 0.274, material("geraniumsoil", (0.03, 0.021, 0.014), 0.95), bevel=0)
        for k in range(4):
            prop("geranium", (line - 0.12, v - 0.31 + 0.205 * k, 0.262), tall=rng.uniform(0.25, 0.33), turn=rng.uniform(0, 360))
        collider(line - 0.22, v - 0.43, line, v + 0.43)


def lay_out(c):
    bed(c), bedside(c), curtains(c), fireside(c), supper(c), studio(c), bathing(c), writing(c), music(c), loot(c), overhead(c), pots(c)
    return [SPOTS["cork_leaf"], inner_leaf(c)]
