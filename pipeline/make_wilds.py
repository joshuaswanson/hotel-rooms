# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""The valley the night train runs through: real mountains around Stehekin, Washington, with a railway laid along the shore.

World frame: +X the way the train is heading, +Z over the lake, Y up from the water. Writes public/train/*.
"""

import io
import json
import math
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "train"
CACHE = ROOT / "assets" / "land" / "stehekin.npy"
ZOOM, LATITUDE, LONGITUDE, REACH = 12, 48.25, -120.65, 2
SPOT, HEADING, WATER = (625, 502), 77.0, 336.0
PIXEL = 156543.03 * math.cos(math.radians(LATITUDE)) / 2**ZOOM
STRETCH = 1.3

LOOP = 1800.0
RAIL = 72.0
FAR = {"x": (-8600.0, 10400.0), "z": (-4200.0, 12200.0)}
NEAR = {"x": (-420.0, 2220.0), "z": (-250.0, 300.0)}
MEADOW = (1330.0, 150.0)
MOON = np.array([-0.36, 0.52, -0.77]) / np.linalg.norm([-0.36, 0.52, -0.77])
TREE_LINE, SNOW_LINE = 1330.0, 1250.0


def elevation():
    if CACHE.exists():
        return np.load(CACHE)
    n = 2**ZOOM
    column = int((LONGITUDE + 180) / 360 * n) - REACH
    row = int((1 - math.asinh(math.tan(math.radians(LATITUDE))) / math.pi) / 2 * n) - REACH
    side = 2 * REACH + 1
    land = np.zeros((side * 256, side * 256), np.float32)

    def tile(place):
        i, j = place
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{column + i}/{row + j}.png"
        pixels = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=30).read())).convert("RGB")).astype(np.float32)
        land[j * 256 : j * 256 + 256, i * 256 : i * 256 + 256] = pixels[..., 0] * 256 + pixels[..., 1] + pixels[..., 2] / 256 - 32768

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(tile, [(i, j) for i in range(side) for j in range(side)]))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.save(CACHE, land)
    return land


LATTICE = np.random.default_rng(5).random((8, 256, 256)).astype(np.float32)


def noise(x, z, scale, seed=0):
    return ndimage.map_coordinates(LATTICE[seed % 8], [z / scale + 13.7 * seed, x / scale + 41.3 * seed], order=3, mode="grid-wrap", prefilter=False)


def fbm(x, z, scale, octaves=5, seed=0, ridged=False):
    total, weight = 0, 0.5
    for k in range(octaves):
        value = noise(x, z, scale / 2.03**k, seed + k)
        total = total + weight * ((1 - np.abs(2 * value - 1)) ** 1.6 if ridged else value)
        weight *= 0.5
    return total


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


LAND = ndimage.gaussian_filter(elevation(), 0.5)
AHEAD, ASIDE = (np.array([math.cos(math.radians(HEADING + turn)), math.sin(math.radians(HEADING + turn))]) for turn in (0, 90))


def surveyed(x, z):
    """Height above the lake at a place in the train's frame, before any railway was built."""
    x = x - LOOP / 2
    column = SPOT[0] + (x * AHEAD[0] + z * ASIDE[0]) / PIXEL
    row = SPOT[1] + (x * AHEAD[1] + z * ASIDE[1]) / PIXEL
    return (ndimage.map_coordinates(LAND, [row, column], order=3, mode="nearest") - WATER) * STRETCH


def shore(x):
    """How far the water's edge lies from the rails."""
    wander = 148 + 34 * (noise(x, 0 * x, 210, 1) - 0.5) + 16 * (noise(x, 0 * x, 63, 2) - 0.5)
    wander = wander + 44 * np.exp(-(((x - MEADOW[0]) / MEADOW[1]) ** 2))
    for headland in (0, LOOP):
        wander = wander + 26 * np.exp(-(((x - headland) / 120) ** 2))
    return np.maximum(wander, 110)


def surveyed_shore():
    xs = np.linspace(-9000, 11000, 1200)
    zs = np.arange(-700, 900, 10.0)
    heights = surveyed(*np.meshgrid(xs, zs, indexing="ij"))
    edge = np.array([zs[np.nonzero(row > 4)[0][-1]] if (row > 4).any() and row[-1] < 4 else np.nan for row in heights])
    known = ~np.isnan(edge) & (np.abs(xs - LOOP / 2) < 1500)
    edge = np.interp(xs, xs[known], edge[known])
    return xs, ndimage.gaussian_filter1d(edge, 5)


EDGE = surveyed_shore()


def terrain(x, z):
    offset = np.interp(x, *EDGE) - shore(x)
    hold = np.where(z > 0, 1 - smooth(150, 1100, z), 1 - smooth(900, 3200, -z)) * (1 - smooth(1500, 4200, np.abs(x - LOOP / 2)))
    height = surveyed(x, z + offset * hold)
    steep = smooth(60, 700, height)
    height = height + steep * (70 * (fbm(x, z, 520, 6, 3, ridged=True) - 0.55) + 0.05 * np.maximum(height - 900, 0) * (fbm(x, z, 260, 5, 1, ridged=True) - 0.5) * 4)

    bank = shore(x)
    beside = (np.abs(x - LOOP / 2) < LOOP / 2 + 900) * 1.0
    toward = np.clip((z - 4.2) / np.maximum(bank - 4.2, 1), 0, 4)
    onshore = smooth(5, 30, z) * (1 - smooth(0.72, 1, toward))
    falling = (RAIL - 0.75) * (1 - toward ** (1.02 + 0.5 * (noise(x, 0 * x, 170, 2) - 0.5)))
    falling = falling + 17 * (fbm(x, z * 0.4, 74, 5, 9, ridged=True) - 0.56) * onshore + 6 * (fbm(x, z, 23, 5, 3, ridged=True) - 0.56) * onshore
    falling = falling + 1.6 * (fbm(x, z, 17, 4, 4) - 0.47) * smooth(4, 9, z)
    falling = np.where(toward > 1, np.maximum(-(z - bank) * 0.28, -14) + 0.5 * (fbm(x, z, 9, 3, 5) - 0.47), falling)
    lakeside = smooth(0.3, 3.2, z) * (1 - smooth(320, 800, z)) * beside
    height = np.where(z > 0, height * (1 - lakeside) + falling * lakeside, height)

    uphill = -z
    cut = 5.5 + 5 * noise(x, 0 * x, 90, 6)
    rise = (RAIL - 0.75) + np.maximum(uphill - cut, 0) * (0.34 + 0.5 * noise(x, 0 * x, 150, 3)) + 5.5 * smooth(cut, cut + 3.2, uphill) * smooth(0.5, 0.75, noise(x, 0 * x, 120, 7))
    rise = rise + 3.4 * (fbm(x, z, 24, 5, 2) - 0.47) * smooth(cut, cut + 9, uphill)
    hillside = (1 - smooth(30, 230, uphill)) * beside
    height = np.where(z <= 0, height * (1 - hillside) + rise * hillside, height)
    height = np.where((np.abs(z) < 4.6) & (np.abs(x - LOOP / 2) < LOOP / 2 + 360), np.where(np.abs(z) < 3.4, RAIL - 0.75, height + (RAIL - 0.75 - height) * (1 - smooth(3.4, 4.6, np.abs(z)))), height)

    flat = np.exp(-(((x - MEADOW[0]) / MEADOW[1]) ** 4)) * smooth(6, 24, z) * (1 - smooth(58, 100, z))
    height = height * (1 - flat) + flat * (RAIL - 4.5 - 0.07 * z + 2.4 * (fbm(x, z, 26, 4, 6) - 0.36))

    for headland in (0, LOOP):
        across = np.abs(x - headland)
        crest = 11 + 40 * (1 - smooth(12, 101, across)) + 9 * (fbm(x, z, 31, 5, 7, ridged=True) - 0.5)
        reach = 1 - smooth(bank * 0.55, bank * 1.02, z)
        ragged = 101 + 34 * (fbm(x, z, 38, 5, 4, ridged=True) - 0.45) * smooth(9, 40, np.abs(z))
        spur = RAIL + crest - np.maximum(across - ragged, 0) * (2.4 - 1.3 * smooth(8, 45, np.abs(z)))
        height = np.where(z > -160, np.maximum(height, spur * reach + (1 - reach) * height), height)
    return height


def _strip(job):
    return terrain(*np.meshgrid(*job))


def surveyed_grid(x, z):
    """The same as `terrain` over a whole grid, shared between processors."""
    with ProcessPoolExecutor(8) as pool:
        return np.concatenate(list(pool.map(_strip, [(x, rows) for rows in np.array_split(z, 24)])))


def openings(x, z, height):
    """Where the railway goes through the headlands: 1 inside the bore."""
    inside = (np.minimum(np.abs(x), np.abs(x - LOOP)) < 110) & (np.abs(z) < 6.5)
    return inside & (height > RAIL + 1)


def axis(low, high, spacing):
    places = [low]
    while places[-1] < high:
        places.append(places[-1] + spacing(places[-1]))
    return np.array(places, np.float32)


def normals(height, x, z):
    dx = np.gradient(height, x, axis=1)
    dz = np.gradient(height, z, axis=0)
    size = 1 / np.sqrt(1 + dx**2 + dz**2)
    return -dx * size, size, -dz * size


def shadowed(height, x, z, toward, reach=5200, steps=90):
    """Soft moon shadow: how far the ground toward the moon stays below the ray."""
    column, row = np.meshgrid(np.arange(len(x)), np.arange(len(z)))
    clear = np.full(height.shape, 9.0)
    for s in np.geomspace(30, reach, steps):
        there = ndimage.map_coordinates(height, [row + toward[2] * s / (z[1] - z[0]), column + toward[0] * s / (x[1] - x[0])], order=1, mode="nearest")
        clear = np.minimum(clear, (height + toward[1] * s - there) / s * 14 + 0.35)
    return np.clip(clear, 0, 1)


def openness(height, x, z):
    step = x[1] - x[0]
    total = 0
    for size in (4, 14, 50):
        total = total + np.clip((height - ndimage.uniform_filter(height, size)) / (size * step) * 5 + 0.5, 0, 1)
    return total / 3


def save_picture(name, *channels, quality=90):
    pixels = np.stack([np.clip(c * 255, 0, 255).astype(np.uint8) for c in channels], -1)
    Image.fromarray(pixels).save(OUT / name, quality=quality, method=6)


def save_grid(name, x, z, height):
    low, high = float(height.min()), float(height.max())
    packed = np.round((height - low) / (high - low) * 65535).astype("<u2")
    (OUT / f"{name}.bin").write_bytes(x.astype("<f4").tobytes() + z.astype("<f4").tobytes() + packed.tobytes())
    return {"columns": len(x), "rows": len(z), "low": low, "high": high}


def far_land():
    size = 3072
    x, z = (np.linspace(*FAR[k], size) for k in "xz")
    height = surveyed_grid(x, z)
    nx, ny, nz = normals(height, x, z)
    wood = smooth(TREE_LINE + 160, TREE_LINE - 220, height + 420 * (fbm(*np.meshgrid(x, z), 420, 5, 2) - 0.47)) * smooth(0.52, 0.72, ny) * smooth(0, 3, height)
    snow = smooth(SNOW_LINE - 160, SNOW_LINE + 260, height + 700 * (fbm(*np.meshgrid(x, z), 340, 6, 4) - 0.47) - 260 * nz) * smooth(0.42, 0.7, ny + 0.12 * (fbm(*np.meshgrid(x, z), 90, 4, 1) - 0.5))
    moon = shadowed(height, x, z, MOON)
    save_picture("land.webp", nx * 0.5 + 0.5, nz * 0.5 + 0.5, openness(height, x, z), quality=93)
    save_picture("cover.webp", wood, snow, moon, quality=90)

    column = axis(*FAR["x"], lambda v: 24 + 26 * smooth(1800, 7000, abs(v - LOOP / 2)))
    row = axis(*FAR["z"], lambda v: 24 + 26 * max(smooth(5200, 9000, v), smooth(900, 3500, -v)))
    grid = surveyed_grid(column, row)
    return save_grid("far", column, row, grid), (x, z, height, wood)


def near_land():
    column = axis(*NEAR["x"], lambda v: 2.0)
    row = axis(*NEAR["z"], lambda v: 0.8 + 3.4 * smooth(14, 130, abs(v)))
    x, z = np.meshgrid(column, row)
    height = surveyed_grid(column, row)
    height = np.where(openings(x, z, height), RAIL - 0.75, height)
    return save_grid("near", column, row, height)


def scatter(far):
    """Trees: near ones by hand of nature, far ones wherever the forest cover says."""
    rng = np.random.default_rng(11)
    found = []

    def plant(x, z, size, kinds, chance=1.0):
        height = terrain(x, z)
        steps = 1.5
        slope = np.hypot(terrain(x + steps, z) - height, terrain(x, z + steps) - height) / steps
        keep = (height > 0.7) & (slope < 1.7) & (rng.random(len(x)) < chance)
        kind = rng.choice(len(kinds), len(x), p=kinds)
        found.append(np.stack([x, height - 0.25, z, size, kind, rng.random(len(x))], -1)[keep])

    count = 38000
    x, z = rng.uniform(-400, 2200, count), rng.uniform(-250, 298, count)
    grove = noise(x, z, 46, 3)
    clear = np.where(z > 0, 9.0, 8.0) + 3 * noise(x, z, 15, 1)
    view = 1 - 0.9 * smooth(0.2, 0.55, noise(x, 0 * x, 130, 5)) * (z > 0)
    view = np.maximum(view, smooth(24, 50, z) * 1.5)
    view = np.where((np.abs(x - MEADOW[0]) < MEADOW[1] * 0.9) & (z > 0) & (z < 75), 0.03, view)
    chance = np.where(z > 0, 0.55 * smooth(0.35, 0.6, grove) * view, 0.62 * smooth(0.12, 0.45, grove))
    keep = (np.abs(z) > clear) & (rng.random(count) < chance) & ~((np.minimum(np.abs(x), np.abs(x - LOOP)) < 100) & (np.abs(z) < 11))
    x, z = x[keep], z[keep]
    plant(x, z, rng.uniform(9, 21, len(x)) * np.where(np.abs(z) < 16, 0.72, 1), [0.3, 0.3, 0.24, 0.05, 0.11])
    count = 30000
    x, z = rng.uniform(-300, 2100, count), rng.uniform(5.5, 60, count) * rng.choice((-1, -1, 1), count)
    chance = smooth(0.3, 0.65, noise(x, z, 19, 2)) * np.where(z > 0, 0.16, 0.5) * np.exp(-np.abs(z) / 40)
    keep = (rng.random(count) < chance) & ~((np.minimum(np.abs(x), np.abs(x - LOOP)) < 104) & (np.abs(z) < 11))
    x, z = x[keep], z[keep]
    plant(x, z, rng.uniform(1.6, 5.5, len(x)) * np.where(np.abs(z) < 9, 0.6, 1), [0.05, 0.05, 0.05, 0, 0.85])
    print("beside the line", len(found[0]), len(found[-1]))

    fx, fz, _, wood = far
    for spread, limit, size in (((-1500, 3300), (300, 3600), 170000), ((-1500, 3300), (-1400, -250), 60000)):
        x, z = rng.uniform(*spread, size), rng.uniform(*limit, size)
        cover = ndimage.map_coordinates(wood, [np.interp(z, fz, np.arange(len(fz))), np.interp(x, fx, np.arange(len(fx)))], order=1)
        keep = cover * (0.35 + 0.65 * smooth(0.25, 0.5, noise(x, z, 160, 6))) > rng.random(size) * 1.1
        plant(x[keep], z[keep], rng.uniform(15, 31, keep.sum()), [0.36, 0.36, 0.25, 0.03, 0])
        print("across the lake", len(found[-1]))
    trees = np.concatenate(found)
    trees = trees[np.argsort(np.abs(trees[:, 2]))]
    (OUT / "trees.bin").write_bytes(trees.astype("<f4").tobytes())
    return len(trees)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    far_grid, far = far_land()
    facts = {"loop": LOOP, "rail": RAIL, "meadow": MEADOW, "moon": MOON.tolist(), "far": far_grid, "near": near_land(), "extent": [*FAR["x"], *FAR["z"]], "trees": scatter(far)}
    facts["bore"] = 100
    (OUT / "facts.json").write_text(json.dumps(facts))
    print(facts)
