"""The alp in front of the chalet: what stands on it, how the light falls over the grass, and where trees and flowers grow.

Writes public/chalet/turf.bin (height, sun, sky and trodden earth by the tenth of a metre), land.bin (the wider slope and its trees) and blooms.bin.
"""

import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import numpy as np
from bake import finish
from chalet_house import house
from chalet_light import afternoon
from chalet_plan import *
from chalet_yard import US, VS, yard
from kit import *
from mathutils.bvhtree import BVHTree

reset()
_, _, boxes = house()
for obj in bpy.data.objects:
    obj["proxy"] = True
afternoon()
colliders.clear()
turf, facts = yard()
rng = np.random.default_rng(1291)


def forest():
    """(u, v, z, height, picture, tone) for every spruce."""
    rows, tries = [], 0
    while len(rows) < 620 and tries < 90000:
        tries += 1
        u, v = rng.uniform(-44, 62), rng.uniform(-88, 88)
        behind = u < 4 and abs(v) > 11 - 0.4 * u or u < -7
        flank = abs(v) > 21 and u < 26
        below = u > float(track_at(v)) + 7 and (abs(v) > 16 or u > 47)
        if not (behind or flank or below) or abs(u - float(track_at(v))) < 6:
            continue
        clump = math.sin(u * 0.13 + 1.3) * math.cos(v * 0.11) + 0.5 * math.sin(v * 0.27 + u * 0.09)
        if clump < rng.uniform(-0.9, 0.7) - (0.5 if behind else 0):
            continue
        if any(math.hypot(u - a, v - b) < 8 for a, b, *_ in CHALETS + (BARN,)) or any(math.hypot(u - a, v - b) < 4 for a, b, _ in COWS):
            continue
        if any((u - r[0]) ** 2 + (v - r[1]) ** 2 < 5.5 for r in rows):
            continue
        rows.append((u, v, float(ground(u, v)) - 0.25, rng.uniform(9, 19), rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 16, 17, 18, 19, 16, 17, 18, 19]), rng.uniform(0.78, 1.18)))
    return np.array(rows, np.float32)


trees = forest()
stand_ins = []
for u, v, z, tall, _, _ in trees:
    if math.hypot(u - 14, v) < 48:
        stand_ins.append(cylinder(tall * 0.16, tall * 0.8, (u, v, z + tall * 0.55), material("treeshade", (0.03, 0.05, 0.02), 0.9), segments=10, bevel=0, top=0.05))
for u, v, turn in COWS:
    a, z = math.radians(turn), float(ground(u, v))
    stand_ins.append(box((1.7, 0.55, 0.62), (u - 0.1 * math.cos(a), v - 0.1 * math.sin(a), z + 0.98), bpy.data.materials["treeshade"], rot=(0, 0, turn), bevel=0))
    for x, y in ((0.42, 0.16), (0.42, -0.16), (-0.85, 0.16), (-0.85, -0.16)):
        stand_ins.append(box((0.12, 0.12, 0.8), (u + x * math.cos(a) - y * math.sin(a), v + x * math.sin(a) + y * math.cos(a), z + 0.4), bpy.data.materials["treeshade"], bevel=0))
for obj in stand_ins:
    obj["proxy"] = True


def softened(field, sigma):
    reach = np.arange(-3, 4)
    weight = np.exp(-(reach**2) / (2 * sigma**2))
    weight /= weight.sum()
    for axis in (0, 1):
        padded = np.pad(field, [(3, 3) if k == axis else (0, 0) for k in (0, 1)], mode="edge")
        field = np.apply_along_axis(np.convolve, axis, padded, weight, "valid")
    return field


def everything(but=()):
    """Whatever stands in the light, as a single tree to cast rays at."""
    bpy.context.view_layer.update()
    held, points, faces = bpy.context.evaluated_depsgraph_get(), [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj in but or not obj.visible_get():
            continue
        mesh, start = obj.evaluated_get(held).to_mesh(), len(points)
        points += [obj.matrix_world @ v.co for v in mesh.vertices]
        faces += [[start + k for k in f.vertices] for f in mesh.polygons]
    return BVHTree.FromPolygons(points, faces)


def survey():
    """How much sun and how much sky reaches each tenth of a metre of grass."""
    tree = everything(but=(turf,))
    step = NEAR["step"]
    us, vs = np.arange(NEAR["u"][0], NEAR["u"][1], step), np.arange(NEAR["v"][0], NEAR["v"][1], step)
    gu, gv = np.meshgrid(us, vs)
    height = ground(gu, gv)
    sun, open_ = np.ones(gu.shape), np.ones(gu.shape)
    ways = [(Vector(SUN) + Vector((a, b, 0)) * 0.012).normalized() for a, b in ((-1, -0.4), (0.3, 1), (0.8, -0.7), (0, 0))]
    dome = []
    for k in range(20):
        t, a = (k + 0.5) / 20, k * 2.39996
        dome.append(Vector((math.sqrt(t) * math.cos(a), math.sqrt(t) * math.sin(a), math.sqrt(1 - t))))
    for j, i in np.ndindex(gu.shape):
        at = Vector((gu[j, i], gv[j, i], height[j, i] + 0.04))
        sun[j, i] = sum(tree.ray_cast(at, way)[0] is None for way in ways) / len(ways)
        if j % 3 == 0 and i % 3 == 0:
            open_[j, i] = sum(tree.ray_cast(at, way)[0] is None for way in dome) / len(dome)
    coarse = softened(open_[::3, ::3], 0.7)
    wide = np.stack([np.interp(us, us[::3], row) for row in coarse])
    open_ = np.stack([np.interp(vs, vs[::3], column) for column in wide.T], -1)
    trodden = 1 - smooth(0.22, 0.62, path_edge(gu, gv) + 0.10 * np.sin(gu * 5.1 + gv * 2.3) * np.cos(gv * 4.3))
    for (u, v), reach in ((TROUGH, 1.35), (BENCH, 0.95)):
        trodden = np.maximum(trodden, 0.85 * (1 - smooth(reach * 0.65, reach, np.hypot(gu - u, (gv - v) * 0.8))))
    return us, vs, np.stack([height, softened(sun, 0.6), open_, trodden], -1)


def blooms(us, vs, field):
    """(u, v, z, size, picture, sun, sky, turn): drifts of one flower after another."""
    rows = []
    drift = lambda u, v, k: math.sin(u * (0.45 + 0.09 * k) + k * 1.7) * math.cos(v * (0.40 + 0.07 * k) + k * 2.9) + 0.35 * math.sin((u + v) * 1.3 + k)
    sizes = (0.42, 0.42, 0.34, 0.42, 0.52, 0.42, 0.52, 0.26)
    for _ in range(26000):
        u, v = rng.uniform(8.2, 26.8), rng.uniform(-13.9, 13.9)
        i, j = int((u - us[0]) / 0.1), int((v - vs[0]) / 0.1)
        if not (0 <= i < len(us) and 0 <= j < len(vs)):
            continue
        z, sun, sky_, trodden = field[j, i]
        if trodden > 0.25 or sky_ < 0.35 or (u < 8.75 and abs(v) < 4.4):
            continue
        kind = max(range(8), key=lambda k: drift(u, v, k) + rng.gumbel() * 0.55 - (0.25 if k in (5, 7) else 0) + (0.30 if k in (0, 4) else 0))
        if rng.random() > 0.52 + 0.4 * drift(u, v, kind):
            continue
        if rng.random() < (0.58 if kind == 4 else 0.3):
            continue
        rows.append((u, v, z - 0.012, sizes[kind] * rng.uniform(0.75, 1.1), kind, sun, sky_, rng.uniform(0, math.pi)))
    for u, v, r in ((10.9, -10.4, 1.1), (19.4, 10.4, 1.3), (12.6, 11.4, 0.9)):
        for _ in range(26):
            a, q = rng.uniform(0, math.tau), r * math.sqrt(rng.random())
            x, y = u + q * math.cos(a), v + q * math.sin(a)
            i, j = int((x - us[0]) / 0.1), int((y - vs[0]) / 0.1)
            rows.append((x, y, field[j, i][0] - 0.02, 0.46, 11, field[j, i][1], field[j, i][2], rng.uniform(0, math.pi)))
    tree = everything()
    for u, v0, v1, z in boxes:
        out = u > 8
        count = round((v1 - v0) / 0.085)
        for k in range(count):
            v = v0 + (v1 - v0) * (k + 0.5) / count
            for kind, size, lift, du in ((9, 0.30, -0.03, 0.0), (8, 0.36, -0.04, 0.02), (10, 0.36, -0.25, 0.13)):
                x = u + du + rng.uniform(-0.03, 0.03)
                lit = float(tree.ray_cast(Vector((x + 0.05, v, z + 0.16)), Vector(SUN))[0] is None)
                rows.append((x, v, z + lift + rng.uniform(-0.02, 0.02), size * rng.uniform(0.85, 1.12), kind, lit, 0.72 if out else 0.38, math.pi / 2 + rng.uniform(-0.45, 0.45)))
    return np.array(rows, np.float32)


if os.environ.get("PREVIEW") != "1":
    OUT = ROOT / "public" / "chalet"
    us, vs, field = survey()
    np.concatenate([[len(us), len(vs)], field.ravel()]).astype(np.float32).tofile(OUT / "turf.bin")
    gu, gv = np.meshgrid(US, VS)
    lie = ground(gu, gv)
    lie = np.where((gu > -0.4) & (gu < 6.7) & (np.abs(gv) < 3.6), lie - 1.5, lie)
    np.concatenate([[len(US), len(VS), len(trees)], US, VS, lie.ravel(), trees.ravel()]).astype(np.float32).tofile(OUT / "land.bin")
    flowers = blooms(us, vs, field)
    flowers.tofile(OUT / "blooms.bin")
    print("@@", len(trees), "trees", len(flowers), "plants")
    to_world = lambda p: [round(c, 4) for c in (1.35 + p[0], p[2], -6 - p[1])]
    WORLD.mkdir(parents=True, exist_ok=True)
    (WORLD / "alp.facts.json").write_text(json.dumps({name: to_world(p) if isinstance(p, Vector) else p for name, p in facts.items()} | {"cows": [[u, v, float(ground(u, v)), turn] for u, v, turn in COWS]}))

finish(
    "alp",
    (),
    root=Matrix.Translation((1.35, 6, 0)),
    resolution=2048,
    groups=("lamps", "window"),
    detail=(("troughlog|alpsilver", 1.6), ("ballast|sleeper", 0.5), ("alpshingle|alplime|alpburnt|alppane", 0.35), ("alprail|alprack", 0.15)),
    views=[((8.3, 1.2, 1.62), (30, 2, -4)), ((11.0, 9.0, 0.4), (17, 1, -1.8)), ((9.8, 7.6, 0.35), (13.0, 5.0, -1.0)), ((24.0, 2.0, -4.6), (5, 0, 1.2))],
)
