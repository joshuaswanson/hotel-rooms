# /// script
# dependencies = ["numpy", "pillow", "scipy", "opencv-python-headless"]
# ///
"""Mount Fuji from the hills above Lake Kawaguchi, drawn from elevation data as one wide picture, and the wooded slope below the garden.

Writes public/ryokan/fuji.webp and hill.bin. Angles are measured from straight out of the room, left positive.
"""

import io
import math
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from ryokan_plan import SUN, Grove, smooth
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT, CACHE = ROOT / "public" / "ryokan", ROOT / "assets" / "land" / "fuji.npy"
ZOOM, SIDE = 13, 13
HERE, SUMMIT, LAKE = (35.5290, 138.7430), (35.3606, 138.7274), (35.5165, 138.7500)
FUJI_AT = -1.5
LEVEL, EYE, STEEPER = 852.0, 135.0, 1.34
LEFT, WIDE, TOP, BOTTOM = 95.0, 8192, 14.0, -20.0
HIGH = 1466
CORNER = (int((HERE[1] + 180) / 360 * 2**ZOOM) - SIDE // 2, int((1 - math.asinh(math.tan(math.radians(HERE[0]))) / math.pi) / 2 * 2**ZOOM) - 3)
PIXEL = 156543.03 * math.cos(math.radians(HERE[0])) / 2**ZOOM


def elevation():
    if CACHE.exists():
        return np.load(CACHE)
    land = np.zeros((SIDE * 256, SIDE * 256), np.float32)

    def tile(place):
        i, j = place
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{CORNER[0] + i}/{CORNER[1] + j}.png"
        pixels = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=30).read())).convert("RGB")).astype(np.float32)
        land[j * 256 : j * 256 + 256, i * 256 : i * 256 + 256] = pixels[..., 0] * 256 + pixels[..., 1] + pixels[..., 2] / 256 - 32768

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(tile, [(i, j) for i in range(SIDE) for j in range(SIDE)]))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.save(CACHE, land)
    return land


def on_map(place):
    n = 2**ZOOM * 256
    return (1 - math.asinh(math.tan(math.radians(place[0]))) / math.pi) / 2 * n - CORNER[1] * 256, (place[1] + 180) / 360 * n - CORNER[0] * 256


def spread(shape, scale, seed, octaves=5):
    """Cloudy noise with a different grain across and up."""
    rng, total = np.random.default_rng(seed), np.zeros(shape, np.float32)
    for k in range(octaves):
        cells = [max(2, int(s / g * 2**k)) for s, g in zip(shape, scale)]
        total += cv2.resize(rng.random(cells).astype(np.float32), shape[::-1], interpolation=cv2.INTER_CUBIC) * 0.5**k
    return total / sum(0.5**k for k in range(octaves))


def sky(azimuth, up):
    """The packed sky, in linear light."""
    picture = cv2.imread(str(OUT / "sky.webp"))[..., ::-1].astype(np.float32) / 255
    coded = picture**2.2
    h, w = picture.shape[:2]
    column = (0.5 - np.asarray(azimuth) / 360) * w - 0.5
    row = np.clip((1 - np.asarray(up) / 90) * h, 0, h - 1)
    value = cv2.remap(coded, np.broadcast_to(column, np.broadcast(column, row).shape).astype(np.float32) % w, np.broadcast_to(row, np.broadcast(column, row).shape).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return value / np.maximum(1 - value, 0.02)


def panorama():
    land = elevation()
    row0, col0 = on_map(HERE)
    summit = np.array(on_map(SUMMIT)) - (row0, col0)
    straight = math.atan2(summit[1], -summit[0]) + math.radians(FUJI_AT)
    labels, _ = ndimage.label(ndimage.gaussian_filter(land, 1.5) < LEVEL)
    middle = tuple(int(c) for c in on_map(LAKE))
    water = ndimage.binary_opening(ndimage.binary_fill_holes(labels == labels[middle]), iterations=3)
    print("lake", land[middle], "km2", round(water.sum() * PIXEL**2 / 1e6, 1), "summit", land.max())
    land = np.where(water, LEVEL, np.maximum(land, LEVEL + 1.5))
    rough = spread(land.shape, (5, 5), 2, 3)
    woods = np.clip((2500 - land) / 300, 0, 1) * ~water
    shape = land + (rough - 0.5) * 26 * woods
    up_z, up_x = np.gradient(ndimage.gaussian_filter(shape, 0.7), PIXEL)
    hollow = ndimage.gaussian_filter(land, 5) - ndimage.gaussian_filter(land, 1.2)
    patches = spread(land.shape, (60, 60), 3, 5)

    azimuth = np.radians(LEFT - (np.arange(WIDE) + 0.5) / WIDE * 2 * LEFT)
    distance = np.geomspace(260, 46000, 2600)
    rows = HIGH * 2
    aim = np.radians(TOP - (np.arange(rows) + 0.5) / rows * (TOP - BOTTOM))
    hit = np.empty((rows, WIDE), np.float32)
    bend = distance**2 / (2 * 6.371e6 * 1.16)
    for k in range(WIDE):
        heading = straight - azimuth[k]
        r, c = row0 - np.cos(heading) * distance / PIXEL, col0 + np.sin(heading) * distance / PIXEL
        height = ndimage.map_coordinates(shape, [r, c], order=1, mode="nearest")
        crest = np.maximum.accumulate(np.arctan(((height - LEVEL) * STEEPER - EYE - bend) / distance))
        index = np.searchsorted(crest, aim)
        whole = np.minimum(index, len(distance) - 1)
        before = np.maximum(whole - 1, 0)
        share = np.clip((aim - crest[before]) / np.maximum(crest[whole] - crest[before], 1e-9), 0, 1)
        hit[:, k] = np.where(index < len(distance), distance[before] + (distance[whole] - distance[before]) * share, np.inf)

    seen = np.isfinite(hit)
    far = np.where(seen, hit, 46000)
    heading = straight - azimuth[None]
    r, c = (row0 - np.cos(heading) * far / PIXEL).astype(np.float32), (col0 + np.sin(heading) * far / PIXEL).astype(np.float32)
    look = lambda field, how=cv2.INTER_LINEAR: cv2.remap(field.astype(np.float32), c, r, how, borderMode=cv2.BORDER_REPLICATE)
    height, gz, gx, hole, wet, patch, grain = look(land), look(up_z) * STEEPER, look(up_x) * STEEPER, look(hollow), look(water), look(patches), look(rough)
    ahead, across = -np.cos(straight), np.sin(straight)
    sun_row, sun_col = ahead * SUN[0] - across * SUN[1], across * SUN[0] + ahead * SUN[1]
    size = np.sqrt(gx**2 + gz**2 + 1)
    lit = np.clip((-gz * sun_row - gx * sun_col + SUN[2]) / size, 0, 1)
    slope = np.sqrt(gx**2 + gz**2) / STEEPER

    paint = lambda *rgb: np.array(rgb, np.float32)
    mixed = lambda a, b, t: a + (b - a) * t[..., None]
    ground = mixed(paint(0.030, 0.052, 0.022), paint(0.075, 0.095, 0.034), np.clip(patch * 2.4 - 0.7, 0, 1))
    ground = mixed(ground, paint(0.50, 0.29, 0.31), smooth(0.60, 0.70, patch) * smooth(1300, 900, height) * 0.6)
    ground = mixed(ground, paint(0.13, 0.15, 0.06), smooth(0.10, 0.03, slope) * smooth(1100, 900, height) * 0.7)
    ground = mixed(ground, paint(0.085, 0.06, 0.05), smooth(1900, 2500, height + 300 * (patch - 0.5)))
    snow = smooth(2350, 2950, height + 34 * hole + 420 * (patch - 0.5) + 160 * (grain - 0.5))
    ground = mixed(ground, paint(0.86, 0.88, 0.92), snow)
    crowns = ndimage.gaussian_filter(np.random.default_rng(4).random((1024, 1024)), 2.2, mode="wrap")
    crowns = ((crowns - crowns.mean()) / crowns.std()).astype(np.float32)
    leafy = sum(share * np.clip(1 - far / reach, 0, 1) * cv2.remap(crowns, c * PIXEL / cell * 5 % 1023, r * PIXEL / cell * 5 % 1023, cv2.INTER_LINEAR) for cell, reach, share in ((9, 4200, 0.32), (24, 14000, 0.22)))
    ground = ground * np.clip(1 + leafy * (1 - snow), 0.35, 2)[..., None]
    ground = ground * (0.75 + 0.5 * grain[..., None] * (1 - snow[..., None]) + 0.25 * snow[..., None])
    colour = ground * (lit[..., None] * paint(2.7, 2.25, 1.75) + paint(0.30, 0.38, 0.52) * (0.6 + 0.4 / size[..., None]))

    level = np.degrees(aim)[:, None]
    rise = (np.maximum(height - LEVEL, 0) + 1) * STEEPER
    depth = far / 15500 * (650 / (rise + EYE)) * (1 - np.exp(-(rise + EYE) / 650))
    haze = sky(np.degrees(azimuth)[None], np.full((1, 1), 2.0))
    haze = haze.mean((0, 1)) * 0.5 + ndimage.gaussian_filter1d(haze, 200, axis=1) * 0.5
    clear = np.exp(-depth[..., None] * paint(0.86, 1.0, 1.16))
    colour = colour * clear + haze * 0.94 * (1 - clear)
    alpha = seen.astype(np.float32)

    bank = spread((rows, WIDE), (46, 420), 9, 6)
    mist = np.clip((bank - 0.44) * 4.2, 0, 1) * np.exp(-(((level - 2.1) / 0.95) ** 2)) * smooth(7000, 11000, far)
    low = np.clip((bank - 0.34) * 3, 0, 1) * np.exp(-(((level + 0.35) / 0.55) ** 2)) * smooth(2500, 4500, far)
    cloud = np.clip(mist * 0.85 + low * 0.7, 0, 0.92)
    white = haze * 0.4 + paint(1.02, 0.97, 0.94) * (0.72 + 0.5 * np.clip(bank - 0.45, 0, 1)[..., None])
    colour = mixed(colour, white, cloud)
    alpha = np.maximum(alpha, cloud)

    halves = lambda field: field.reshape(HIGH, 2, WIDE, -1).mean(1)
    weight = halves(alpha)
    colour = halves(colour * alpha[..., None]) / np.maximum(weight, 1e-4)
    weight, wet = weight[..., 0], halves(wet)[..., 0]
    for j in range(HIGH - 2, -1, -1):
        empty = weight[j] < 0.02
        colour[j, empty] = colour[j + 1, empty]
    level = TOP - (np.arange(HIGH) + 0.5) / HIGH * (TOP - BOTTOM)
    mirror = np.clip((TOP + level) / (TOP - BOTTOM) * HIGH - 0.5, 0, HIGH - 1).astype(int)
    above = sky(np.degrees(azimuth)[None], np.maximum(-level, 0)[:, None])
    seen_in = colour[mirror] * weight[mirror][..., None] + above * (1 - weight[mirror][..., None])
    seen_in = ndimage.gaussian_filter(seen_in, (7, 1.5, 0))
    shine = 0.02 + 0.98 * (1 - np.sin(np.radians(np.maximum(-level, 0)))) ** 5
    ruffle = 0.94 + 0.12 * spread((HIGH, WIDE), (5, 160), 12, 3)[..., None]
    lake = seen_in * ruffle * shine[:, None, None] + paint(0.02, 0.05, 0.062) * (1 - shine[:, None, None])
    colour = colour * (1 - wet[..., None]) + lake * wet[..., None]

    coded = (np.maximum(colour, 0) / (1 + np.maximum(colour, 0))) ** (1 / 2.2)
    picture = np.dstack([coded, weight])
    Image.fromarray((np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / "fuji.webp", quality=90, exact=True, method=4)
    whole = colour * weight[..., None] + sky(np.degrees(azimuth)[None], np.maximum(level, 0)[:, None]) * (1 - weight[..., None])
    Image.fromarray(((whole / (1 + whole)) ** (1 / 2.2) * 255).astype(np.uint8)).crop((2600, 0, 5600, HIGH)).resize((1500, HIGH // 2)).save("/tmp/ph/fuji.jpg")


PAGODA = (56.0, 9.2, -7.6)


def slope(u, v, garden):
    """The hillside: it carries on from the garden's edge, falls to the lake ahead and climbs on both sides."""
    side = np.maximum(np.abs(v) - 12, 0)
    down = np.maximum(u - 23, 0)
    height = garden - 0.24 * down - 0.0012 * np.minimum(down, 160) ** 2 + 0.34 * side * smooth(60, 0, down)
    lattice = np.random.default_rng(8).random((64, 64))
    wander = lambda s: ndimage.map_coordinates(lattice, np.broadcast_arrays(np.atleast_1d(v) / s + 20, np.atleast_1d(u) / s + 20), order=3, mode="grid-wrap").reshape(np.shape(u))
    height = height + (wander(23) - 0.5) * 5 * smooth(4, 30, np.maximum(down, side)) + (wander(9) - 0.5) * 1.2 * smooth(2, 12, np.maximum(down, side))
    stand = smooth(15, 6.5, np.hypot(u - PAGODA[0], v - PAGODA[1]))
    return height * (1 - stand) + (PAGODA[2] - 0.05) * stand


def hillside():
    grove = Grove()
    spots = np.clip((np.arange(97) / 96) ** 1.7, 0, 1) * 300
    us = np.concatenate([np.linspace(-14, 22, 19), 24 + spots])
    vs = np.concatenate([-(12.5 + spots[::-1] * 0.8), np.linspace(-10.5, 10.5, 15), 12.5 + spots * 0.8])
    grid_u, grid_v = np.meshgrid(us, vs)
    garden = lambda u, v: np.vectorize(grove.ground)(np.clip(u, 5.7, 26.9), np.clip(v, -15.9, 15.9))
    height = slope(grid_u, grid_v, garden(grid_u, grid_v))
    hidden = (grid_u < 26) & (np.abs(grid_v) < 15.5)
    height = np.where(hidden, height - 0.5, height)

    rng, trees = np.random.default_rng(31), []
    for _ in range(60000):
        if len(trees) == 2600:
            break
        u, v = rng.uniform(-13, 250), rng.uniform(-190, 190)
        near = u < 23.5 and abs(v) < 13.5
        spread_ = 2.2 + 0.018 * max(u, 0)
        if near or rng.random() > 1.0 / (1 + max(u - 30, 0) / 90) or math.hypot(u - PAGODA[0], v - PAGODA[1]) < 8.5:
            continue
        if any(abs(u - t[0]) < spread_ and abs(v - t[1]) < spread_ and math.hypot(u - t[0], v - t[1]) < spread_ for t in trees):
            continue
        clump = math.sin(u * 0.055 + 1.3) + math.sin(v * 0.06 + u * 0.02) + rng.normal(0, 0.7)
        blooming = clump > -0.1
        kind = rng.integers(0, 3) if blooming else rng.integers(4, 8) if rng.random() < 0.85 else 3
        tall = rng.uniform(5, 8.5) if kind < 4 else rng.uniform(9, 15)
        view = abs(v) < 5 + 0.55 * max(u - 12, 0)
        ground = slope(u, v, grove.ground(min(max(u, 5.7), 26.9), min(max(v, -15.9), 15.9))).item()
        if view:
            tall = min(tall, max((-0.6 - 0.035 * u) - ground, 0))
        if tall < 3.2:
            continue
        trees.append((u, v, ground - 0.15, tall, kind, rng.uniform(0.78, 1.12)))
    trees = np.array(sorted(trees, key=lambda t: -t[0]), "<f4")
    header = np.array([len(us), len(vs), len(trees)], "<f4")
    (OUT / "hill.bin").write_bytes(header.tobytes() + us.astype("<f4").tobytes() + vs.astype("<f4").tobytes() + height.astype("<f4").tobytes() + trees.tobytes())
    print("trees", len(trees), "kinds", np.bincount(trees[:, 4].astype(int)), "heights", height.min().round(1), height.max().round(1))
    us, vs = np.arange(5.6, 27.01, 0.1), np.arange(-11, 11.01, 0.1)
    heights = np.array([[grove.ground(u, v) for u in us] for v in vs], "<f4")
    (OUT / "ground.bin").write_bytes(heights.tobytes())
    print("ground", heights.shape)


if __name__ == "__main__":
    for part in sys.argv[1:] or ("hillside", "panorama"):
        {"hillside": hillside, "panorama": panorama}[part]()
