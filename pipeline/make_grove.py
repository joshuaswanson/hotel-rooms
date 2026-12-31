# /// script
# dependencies = ["numpy", "scipy"]
# ///
"""Grow the ryokan's garden: cherries, maples, a cloud-pruned pine, azaleas, bamboo and grass, with the light that reaches every spray."""

import math

import numpy as np
from ryokan_plan import BATH, BRIDGE, EDGE, GRAVEL, GROVE, SOIL, STEPS, SUN, along_bridge, bath_edge, pond_edge, smooth
from scipy import ndimage
from scipy.spatial import cKDTree

TARGET = GROVE.parent.parent / "public" / "ryokan"
LATTICE = np.random.default_rng(12).random((6, 128, 128))


def noise(u, v, scale, seed=0):
    u, v = np.atleast_1d(u), np.atleast_1d(v)
    return ndimage.map_coordinates(LATTICE[seed], [v / scale + 7.3 * seed + 40, u / scale + 3.1 * seed + 40], order=3, mode="grid-wrap", prefilter=False)


def ground(u, v):
    u, v = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(v, float)))
    height = SOIL + 0.10 * (noise(u, v, 2.6, 1) - 0.5) + 0.05 * (noise(u, v, 0.9, 2) - 0.5)
    for cu, cv, r, lift in ((12.6, 5.9, 2.2, 0.38), (15.9, -7.8, 2.4, 0.3), (19.8, 7.9, 2.6, 0.4), (16.9, 5.0, 1.4, 0.2), (13.0, -6.2, 1.4, 0.18), (9.6, -8.9, 1.5, 0.2)):
        height = height + lift * np.exp(-(((u - cu) ** 2 + (v - cv) ** 2) / r**2))
    height = height + 0.5 * smooth(9.6, 12.5, np.abs(v))
    worn = np.min([np.hypot(u - a, v - b) for a, b in STEPS], axis=0)
    height = SOIL + (height - SOIL) * smooth(0.25, 1.0, worn)
    height = SOIL + (height - SOIL) * smooth(7.6, 8.8, u)
    level = smooth(-0.35, 0.15, u - GRAVEL[0]) * smooth(-0.35, 0.15, GRAVEL[0] + 2.7 - u) * smooth(-0.35, 0.15, v - GRAVEL[1]) * smooth(-0.35, 0.15, GRAVEL[1] + 5.0 - v)
    height = height * (1 - level) + (SOIL - 0.05) * level
    height = height + (-1.15 - height) * smooth(0.28, -0.75, pond_edge(u, v))
    height = height + (-0.95 - height) * smooth(0.1, -0.35, bath_edge(u, v))
    return height - 0.075 * np.maximum(u - EDGE - 0.6, 0) ** 1.75


def spot(field, u, v):
    return np.atleast_1d(field(u, v))[0].item()


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Tree:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.limbs, self.sprays = [], []

    def limb(self, start, way, length, radius, wander, pull, taper=0.55, step=0.16):
        """Grow one branch; `pull` bends it up or down as it goes."""
        count = max(3, int(length / step))
        points, radii, at, way = [start], [radius], np.array(start, float), unit(np.array(way, float))
        ways = [way]
        for k in range(count):
            way = unit(way + self.rng.normal(0, wander, 3) + np.array([0, 0, pull]))
            at = at + way * (length / count)
            points.append(at), ways.append(way), radii.append(radius * (1 - taper * (k + 1) / count))
        self.limbs.append((np.array(points), np.array(radii)))
        return np.array(points), np.array(ways), np.array(radii)

    def fork(self, way, low, high, flat):
        side = unit(np.cross(way, unit(self.rng.normal(size=3))))
        angle = math.radians(self.rng.uniform(low, high))
        out = way * math.cos(angle) + side * math.sin(angle)
        return unit(out * np.array([1, 1, flat]) + np.array([0, 0, 0.08]))

    def spray(self, at, way, normal, size, kind):
        self.sprays.append([*at, *unit(np.asarray(way, float)), *unit(np.asarray(normal, float)), size, kind])


def cherry(seed, base, tall, lean=(0, 0), weeping=False, kinds=(0, 1, 2), size=0.52, clear=0.0):
    tree, rng = Tree(seed), np.random.default_rng(seed + 100)
    base = np.array([*base, spot(ground, *base[:2]) - 0.12])
    trunk, ways, radii = tree.limb(base, (0.18 + 0.4 * lean[0], 0.4 * lean[1], 1), tall * 0.3, tall * 0.032, 0.07, 0.03, 0.28)
    tips = []
    count = 6
    for k in range(count):
        a = k * math.tau / count + rng.uniform(-0.3, 0.3)
        up = rng.uniform(0.42, 0.8)
        way = np.array([math.cos(a) + 1.1 * lean[0], math.sin(a) + 1.1 * lean[1], up])
        at = trunk[-1 - (k % 3)]
        main, mw, mr = tree.limb(at, way, tall * rng.uniform(0.44, 0.58), radii[-1] * 0.66, 0.10, 0.045 if weeping else 0.012, 0.66)
        for j in range(8):
            t = 0.22 + 0.78 * (j + rng.uniform(0, 0.8)) / 8
            i = min(int(t * (len(main) - 1)), len(main) - 1)
            sub, sw, sr = tree.limb(main[i], tree.fork(mw[i], 32, 62, 0.75), tall * 0.25 * (1.2 - 0.55 * t), mr[i] * 0.55, 0.14, 0.0 if weeping else 0.014, 0.66, 0.13)
            tips.append((sub, sw, sr))
        tips.append((main[len(main) // 2 :], mw[len(main) // 2 :], mr[len(main) // 2 :]))
    heart = np.concatenate([p for p, _, _ in tips]).mean(0)
    for points, ways, radii in tips:
        for j in range(7):
            i = min(int((0.15 + 0.85 * (j + rng.uniform(0, 0.9)) / 7) * (len(points) - 1)), len(points) - 1)
            if weeping:
                twig, tw, _ = tree.limb(points[i], tree.fork(ways[i], 40, 75, 0.6), min(rng.uniform(1.0, 2.6), points[i][2] - base[2] - 0.45), 0.007, 0.05, -0.2, 0.7, 0.12)
            else:
                twig, tw, _ = tree.limb(points[i], tree.fork(ways[i], 30, 65, 0.8), rng.uniform(0.42, 0.95), max(radii[i] * 0.5, 0.006), 0.13, 0.0, 0.7, 0.12)
            for k in range(1, len(twig)):
                at = twig[k] + rng.normal(0, 0.05, 3)
                if at[2] < base[2] + clear:
                    continue
                out = unit(at - heart) + rng.normal(0, 0.45, 3)
                tree.spray(at, tw[k] + rng.normal(0, 0.28, 3), out, size * rng.uniform(0.82, 1.2), kinds[rng.integers(len(kinds))])
    return tree


def maple(seed, base, tall):
    tree, rng = Tree(seed), np.random.default_rng(seed + 50)
    base = np.array([*base, spot(ground, *base[:2]) - 0.08])
    for stem in range(3):
        a = stem * 2.1 + 0.4
        trunk, ways, radii = tree.limb(base, (0.45 * math.cos(a), 0.45 * math.sin(a), 1), tall * 0.62, tall * 0.02, 0.09, 0.0, 0.5)
        for j in range(7):
            i = min(int((0.3 + 0.7 * j / 6) * (len(trunk) - 1)), len(trunk) - 1)
            turn = rng.uniform(0, math.tau)
            sub, sw, _ = tree.limb(trunk[i], (math.cos(turn), math.sin(turn), 0.42), tall * rng.uniform(0.24, 0.42), radii[i] * 0.55, 0.1, -0.03, 0.7, 0.12)
            for k in range(2, len(sub)):
                for side in (-1, 1, 0):
                    way = unit(np.cross(sw[k], (0, 0, 1))) * side + sw[k] * 0.5
                    at = sub[k] + way * 0.16 + rng.normal(0, 0.04, 3)
                    tree.spray(at, way, np.array([0, 0, 1]) + rng.normal(0, 0.3, 3), rng.uniform(0.38, 0.55), 4)
    return tree


def cloud_pine(seed, base, tall):
    """A garden pine trained for a hundred years: a crooked trunk holding flat pads of needles."""
    tree, rng = Tree(seed), np.random.default_rng(seed)
    base = np.array([*base, spot(ground, *base[:2]) - 0.08])
    bends = np.array([[0, 0, 0], [0.1, 0.12, 0.2], [0.02, 0.34, 0.42], [-0.16, 0.2, 0.62], [-0.05, 0.0, 0.8], [0.06, 0.05, 0.98]]) * tall
    t = np.linspace(0, 5, 26)
    trunk = base + np.stack([ndimage.map_coordinates(ndimage.spline_filter1d(bends[:, k]), [t], order=3, mode="nearest", prefilter=False) for k in range(3)], -1)
    tree.limbs.append((trunk, np.linspace(0.055, 0.02, 26) * tall))
    pads = [(trunk[-1] + (0, 0, 0.05), 0.36)]
    for i, (a, reach) in zip((8, 11, 14, 17, 20, 22), ((0.6, 0.55), (3.5, 0.62), (1.9, 0.5), (5.2, 0.52), (2.8, 0.36), (0.4, 0.34))):
        end, _, _ = tree.limb(trunk[i], (math.cos(a), math.sin(a), 0.12), reach * tall * 0.72, 0.02 * tall, 0.08, 0.02, 0.5, 0.1)
        pads.append((end[-1], 0.27 * tall * rng.uniform(0.8, 1.1) / 2 + 0.16))
    for centre, r in pads:
        for _ in range(int(330 * r)):
            a, d = rng.uniform(0, math.tau), math.sqrt(rng.random())
            dome = np.array([math.cos(a) * d, math.sin(a) * d, 0.42 * math.sqrt(max(1 - d * d, 0))])
            at = centre + dome * r
            turn = rng.uniform(0, math.tau)
            tree.spray(at, (math.cos(turn), math.sin(turn), rng.normal(0, 0.15)), dome * (1, 1, 2) + rng.normal(0, 0.25, 3) + (0, 0, 0.4), rng.uniform(0.22, 0.32), 8)
    return tree


BUSHES = [
    (11.0, 3.75, 0.52, 6), (10.95, 4.7, 0.42, 5), (15.7, 1.9, 0.6, 6), (15.55, 3.0, 0.45, 5), (14.5, 4.4, 0.55, 6), (11.55, -4.45, 0.46, 5), (12.6, -4.9, 0.55, 6), (14.4, -4.3, 0.6, 5),
    (16.9, -5.9, 0.55, 6), (19.9, -2.2, 0.55, 5), (20.0, -0.9, 0.42, 6), (20.2, 0.6, 0.5, 5), (19.6, 5.2, 0.6, 6), (8.5, 7.6, 0.6, 5), (9.6, 7.9, 0.5, 6), (12.0, -8.0, 0.6, 5), (18.6, -7.2, 0.7, 6), (8.3, -7.4, 0.5, 5), (14.6, 7.6, 0.7, 5), (17.4, 7.0, 0.55, 6),
]
CANES = 78


def bushes(rng):
    rows = []
    for u, v, r, kind in BUSHES:
        z = spot(ground, u, v)
        for _ in range(int(620 * r * r + 60)):
            way = unit(rng.normal(size=3) * (1, 1, 0.9))
            way[2] = abs(way[2]) * 0.95 - 0.08
            at = np.array([u, v, z]) + way * (r, r, 0.74 * r) * rng.uniform(0.86, 1.0)
            tangent = unit(np.cross(way, rng.normal(size=3)))
            rows.append([*at, *tangent, *unit(way + rng.normal(0, 0.3, 3)), rng.uniform(0.24, 0.34), 5 if rng.random() < 0.35 else kind])
    return rows


def canes(rng):
    """Bamboo stems as (foot, top, radius) along both sides of the garden, and the leaves on them."""
    stems, rows = [], []
    for k in range(CANES):
        side = 1 if k % 2 else -1
        u, v = rng.uniform(7.2, 21.5), side * rng.uniform(10.5, 14.0)
        tall, lean = rng.uniform(7.5, 11.0), np.array([rng.normal(0, 0.06), -side * rng.uniform(0.0, 0.14)])
        foot = np.array([u, v, spot(ground, u, v) - 0.1])
        t = np.linspace(0, 1, 22)
        path = foot + np.stack([lean[0] * tall * t**2.2, lean[1] * tall * t**2.2, tall * t], -1)
        stems.append((path, rng.uniform(0.032, 0.055)))
        for j in range(7, 22):
            for _ in range(4):
                a = rng.uniform(0, math.tau)
                way = np.array([math.cos(a), math.sin(a), rng.uniform(-0.35, 0.35)])
                rows.append([*(path[j] + way * 0.32 + rng.normal(0, 0.08, 3)), *unit(way), *unit(np.array([0, 0, 0.8]) + rng.normal(0, 0.6, 3)), rng.uniform(0.62, 0.95), 7])
    return stems, rows


def tufts(rng):
    rows = []
    while len(rows) < 150:
        u, v = rng.uniform(8.2, 20.8), rng.uniform(-9.2, 9.2)
        edge = spot(pond_edge, u, v)
        if not (0.05 < edge < 0.5 or rng.random() < 0.10) or edge < 0.05 or spot(bath_edge, u, v) < 0.9 or abs(along_bridge(u, v)[1]) < 0.9 or min(math.hypot(u - a, v - b) for a, b in STEPS) < 0.5 or (u < 11 and 1.5 < v < 7):
            continue
        tall = rng.uniform(0.28, 0.5)
        for turn in (0, 1.1, 2.2):
            rows.append([u, v, spot(ground, u, v) + tall * 0.36, math.cos(turn), math.sin(turn), 0, 0, 0, 1, tall, 9])
    return rows


def lit(rows):
    """How much of the sun and of the sky reaches each spray through all the others."""
    at = rows[:, :3]
    tree = cKDTree(at)
    weight = lambda points, r: tree.query_ball_point(points, r, return_length=True, workers=-1)
    through = np.zeros(len(at))
    for s in (0.35, 0.7, 1.1, 1.6, 2.2, 3.0, 4.0):
        through += weight(at + SUN * s, 0.3)
    sun = np.exp(-0.045 * through)
    above = np.zeros(len(at))
    for way in ((0, 0, 1), (0.6, 0, 0.8), (-0.6, 0, 0.8), (0, 0.6, 0.8), (0, -0.6, 0.8)):
        for s in (0.4, 0.9, 1.6, 2.6):
            above += weight(at + np.array(way) * s, 0.35) / 5
    return np.column_stack([rows, sun, np.exp(-0.05 * above)])


def plant():
    """All that grows: branches to model, bamboo stems, and one row per spray.

    Row: place 3, direction 3, normal 3, size, kind, sun, sky.
    """
    rng = np.random.default_rng(7)
    trees = [
        cherry(3, (12.5, 5.7), 6.6, (-0.25, -0.5), clear=2.35),
        cherry(8, (15.9, -7.9), 5.8, (-0.15, 0.3), clear=2.2),
        cherry(21, (9.5, -8.9), 5.6, (0.1, 0.32), weeping=True, kinds=(3, 3, 1), size=0.42, clear=0.75),
        cherry(33, (20.0, 8.0), 6.4, (-0.1, -0.2), clear=2.0),
        maple(5, (13.1, -6.3), 3.4), maple(6, (8.7, 8.7), 3.6),
        cloud_pine(4, (16.9, 5.1), 2.7),
    ]
    stems, leaves = canes(rng)
    rows = np.array([*(s for t in trees for s in t.sprays), *bushes(rng), *leaves, *tufts(rng)], float)
    return trees, stems, lit(rows)


def saved(name, lines):
    return {f"{name}_points": np.concatenate([p for p, _ in lines]), f"{name}_radii": np.concatenate([r for _, r in lines]), f"{name}_counts": [len(p) for p, _ in lines]}


if __name__ == "__main__":
    trees, stems, rows = plant()
    us, vs = np.linspace(5.6, 27, 429), np.linspace(-16, 16, 641)
    GROVE.parent.mkdir(exist_ok=True)
    np.savez_compressed(GROVE, us=us, vs=vs, heights=ground(*np.meshgrid(us, vs)), rows=rows, bark=[k for k, t in enumerate(trees) for _ in t.limbs], **saved("limbs", [l for t in trees for l in t.limbs]), **saved("canes", [(p, np.linspace(r, r * 0.35, len(p))) for p, r in stems]))
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "sprays.bin").write_bytes(rows.astype("<f4").tobytes())
    print("sprays per tree", [len(t.sprays) for t in trees], "limbs", [len(t.limbs) for t in trees], "rows", rows.shape)
    print("sun", np.percentile(rows[:, 11], [5, 25, 50, 75, 95]).round(2), "sky", np.percentile(rows[:, 12], [5, 50, 95]).round(2))
    for t in trees:
        s = np.array(t.sprays)[:, :3]
        print(s.min(0).round(1), s.max(0).round(1))
