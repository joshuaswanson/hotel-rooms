# /// script
# dependencies = ["numpy", "scipy"]
# ///
"""Grow the hanok's autumn trees: a persimmon in the yard, ginkgos and maples over the walls and down the hill.

Writes build/hanok_trees.npz for Blender, and for the browser public/hanok/leaves.bin, one row per spray: place 3, direction 3, normal 3, size, kind, moonlight, skylight.
"""

import math
from pathlib import Path

import numpy as np
from hanok_plan import BENCH, GINKGOS, MAPLES, MOON, PERSIMMON, ground
from make_grove import Tree
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
GINKGO, MAPLE, PERSIMMON_LEAF = (0, 1), (2,), (3,)
HILLSIDE = [("maple", 27.5, 15.5, 6.5), ("ginkgo", 33.0, -17.5, 10.0), ("maple", 30.0, -13.0, 6.0), ("ginkgo", 38.0, 19.0, 11.0), ("maple", 4.0, 13.0, 6.5), ("maple", 3.0, -12.8, 6.8), ("ginkgo", 9.0, 17.5, 10.0), ("maple", 23.0, 13.0, 5.5), ("maple", 45.0, 12.0, 6.5), ("maple", 44.0, -15.0, 6.0)]


def ginkgo(seed, base, tall):
    """A tall straight leader with short level limbs, gold all over."""
    tree, rng = Tree(seed), np.random.default_rng(seed + 9)
    base = np.array([*base, float(ground(*base)) - 0.1])
    trunk, ways, radii = tree.limb(base, (0.02, 0.02, 1), tall, tall * 0.026, 0.03, 0.05, 0.85, 0.3)
    for k in range(44):
        t = 0.2 + 0.79 * k / 43
        i = min(int(t * (len(trunk) - 1)), len(trunk) - 1)
        turn = k * 2.4 + rng.uniform(-0.3, 0.3)
        reach = tall * (0.30 * (1 - t) ** 0.7 + 0.05) * rng.uniform(0.8, 1.15)
        sub, sw, sr = tree.limb(trunk[i], (math.cos(turn), math.sin(turn), 0.55), reach, max(radii[i] * 0.4, 0.012), 0.08, 0.01, 0.75, 0.22)
        for j in range(1, len(sub)):
            for _ in range(4):
                at = sub[j] + rng.normal(0, 0.14, 3)
                tree.spray(at, sw[j] + rng.normal(0, 0.8, 3), rng.normal(0, 1, 3), rng.uniform(0.5, 0.74), rng.choice(GINKGO))
    return tree


def maple(seed, base, tall):
    tree, rng = Tree(seed), np.random.default_rng(seed + 50)
    base = np.array([*base, float(ground(*base)) - 0.08])
    trunk, ways, radii = tree.limb(base, (0.1, 0.05, 1), tall * 0.34, tall * 0.026, 0.08, 0.03, 0.3)
    for k in range(6):
        a = k * math.tau / 6 + rng.uniform(-0.3, 0.3)
        main, mw, mr = tree.limb(trunk[-1 - k % 3], (math.cos(a), math.sin(a), rng.uniform(0.5, 1.2)), tall * rng.uniform(0.42, 0.6), radii[-1] * 0.62, 0.1, 0.02, 0.68)
        for j in range(8):
            i = min(int((0.2 + 0.8 * j / 7) * (len(main) - 1)), len(main) - 1)
            sub, sw, _ = tree.limb(main[i], tree.fork(mw[i], 35, 70, 0.7), tall * rng.uniform(0.14, 0.26), mr[i] * 0.5, 0.12, -0.01, 0.7, 0.14)
            for q in range(1, len(sub)):
                for _ in range(4):
                    at = sub[q] + rng.normal(0, 0.13, 3)
                    tree.spray(at, sw[q] + rng.normal(0, 0.6, 3), np.array([0, 0, 1]) + rng.normal(0, 0.55, 3), rng.uniform(0.42, 0.62), MAPLE[0])
    return tree


def persimmon(seed, base, tall):
    """Nearly bare by the harvest moon, and hung with fruit. Returns the tree and where each one hangs."""
    tree, rng = Tree(seed), np.random.default_rng(seed + 2)
    base = np.array([*base, float(ground(*base)) - 0.08])
    trunk, ways, radii = tree.limb(base, (-0.12, 0.16, 1), tall * 0.36, tall * 0.030, 0.10, 0.03, 0.3, 0.12)
    fruit = []
    for k in range(6):
        a = k * math.tau / 6 + 0.4 + rng.uniform(-0.25, 0.25)
        main, mw, mr = tree.limb(trunk[-1 - k % 3], (math.cos(a), math.sin(a), rng.uniform(0.55, 1.25)), tall * rng.uniform(0.42, 0.56), radii[-1] * 0.66, 0.16, 0.02, 0.7, 0.12)
        for j in range(7):
            i = min(int((0.25 + 0.75 * j / 6) * (len(main) - 1)), len(main) - 1)
            sub, sw, sr = tree.limb(main[i], tree.fork(mw[i], 35, 75, 0.8), tall * rng.uniform(0.14, 0.24), mr[i] * 0.55, 0.2, 0.0, 0.7, 0.09)
            for q in range(1, len(sub)):
                if rng.random() < 0.34:
                    tree.spray(sub[q] + rng.normal(0, 0.05, 3), sw[q] + rng.normal(0, 0.5, 3), rng.normal(0, 1, 3) + (0, 0, 0.6), rng.uniform(0.42, 0.62), PERSIMMON_LEAF[0])
            for _ in range(4):
                q = int(rng.integers(2, len(sub)))
                if sub[q][2] > base[2] + 1.55:
                    fruit.append([*(sub[q] - (0, 0, sr[q] + 0.074)), rng.uniform(0.046, 0.058)])
    kept = []
    for row in fruit:
        if all(math.dist(row[:3], other[:3]) > 0.13 for other in kept):
            kept.append(row)
    return tree, kept


def lit(rows):
    """How much of the moon and of the sky reaches each spray through all the others."""
    at = rows[:, :3]
    tree = cKDTree(at)
    weight = lambda points, r: tree.query_ball_point(points, r, return_length=True, workers=-1)
    moon = np.exp(-0.045 * sum(weight(at + MOON * s, 0.32) for s in (0.4, 0.8, 1.3, 2.0, 3.0)))
    above = sum(weight(at + np.array(way) * s, 0.38) / 5 for way in ((0, 0, 1), (0.6, 0, 0.8), (-0.6, 0, 0.8), (0, 0.6, 0.8), (0, -0.6, 0.8)) for s in (0.45, 1.0, 1.8))
    return np.column_stack([rows, moon, np.exp(-0.05 * above)])


if __name__ == "__main__":
    kaki, fruit = persimmon(12, PERSIMMON, 4.3)
    kinds, trees = [0], [kaki]
    for k, at in enumerate(GINKGOS):
        trees.append(ginkgo(20 + k, at, 9.5 - k)), kinds.append(1)
    for k, at in enumerate(MAPLES):
        trees.append(maple(40 + k, at, 6.2 - 0.6 * k)), kinds.append(2)
    for k, (kind, u, v, tall) in enumerate(HILLSIDE):
        trees.append((ginkgo if kind == "ginkgo" else maple)(60 + k, (u, v), tall)), kinds.append(1 if kind == "ginkgo" else 2)
    rows = lit(np.array([s for t in trees for s in t.sprays], float))
    limbs = [(points, radii, kind) for tree, kind in zip(trees, kinds) for points, radii in tree.limbs]
    np.savez_compressed(ROOT / "build" / "hanok_trees.npz", points=np.concatenate([p for p, _, _ in limbs]), radii=np.concatenate([r for _, r, _ in limbs]), counts=[len(p) for p, _, _ in limbs], kinds=[k for _, _, k in limbs], fruit=np.array(fruit), rows=rows)
    (ROOT / "public" / "hanok" / "leaves.bin").write_bytes(rows.astype("<f4").tobytes())
    print("@@", len(rows), "sprays", len(limbs), "limbs", len(fruit), "persimmons; bench", BENCH)
