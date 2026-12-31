# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""The mountain the stronghold stands on: the Grand Teton, with a shelf cut into its shoulder. Writes public/wizard/crag*.

Frame: the stronghold's own spot is the origin, axes run as in the world, one unit is about eleven metres of real mountain.
"""

import io
import json
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "wizard"
CACHE = ROOT / "assets" / "land" / "teton.npy"
SCAN = ROOT / "assets" / "textures" / "marble_cliff_03_diff.jpg"
ZOOM, LATITUDE, LONGITUDE, REACH = 14, 43.7411, -110.8024, 2
PIXEL = 156543.03 * math.cos(math.radians(LATITUDE)) / 2**ZOOM
METRES, STEEPER = 11.0, 1.25
PEAK, HEADING = (-62.0, -22.0), 203.0
X, Z = (-150.0, 90.0), (-130.0, 110.0)
SHELF, TURNED, POSTS, TEXELS = 23.5, 0.5, 401, 2048


def elevation():
    if CACHE.exists():
        return np.load(CACHE)
    n, side = 2**ZOOM, 2 * REACH + 1
    column = int((LONGITUDE + 180) / 360 * n) - REACH
    row = int((1 - math.asinh(math.tan(math.radians(LATITUDE))) / math.pi) / 2 * n) - REACH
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


LAND = elevation()
SUMMIT = np.unravel_index(LAND.argmax(), LAND.shape)
LATTICE = np.random.default_rng(3).random((8, 256, 256)).astype(np.float32)


def noise(x, z, scale, seed=0):
    return ndimage.map_coordinates(LATTICE[seed % 8], [z / scale + 13.7 * seed, x / scale + 41.3 * seed], order=3, mode="grid-wrap", prefilter=False)


def ridges(x, z, scale, octaves, seed=0):
    return sum(0.5 ** (k + 1) * (1 - np.abs(2 * noise(x, z, scale / 2.03**k, seed + k) - 1)) ** 1.6 for k in range(octaves))


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def surveyed(x, z):
    c, s = math.cos(math.radians(HEADING)), math.sin(math.radians(HEADING))
    dx, dz = (x - PEAK[0]) * METRES / PIXEL, (z - PEAK[1]) * METRES / PIXEL
    metres = ndimage.map_coordinates(LAND, [SUMMIT[0] + s * dx + c * dz, SUMMIT[1] + c * dx - s * dz], order=3, mode="nearest")
    return metres / METRES * STEEPER


def terrain(x, z):
    ring = np.linspace(0, math.tau, 48)
    base = surveyed(SHELF * np.cos(ring), SHELF * np.sin(ring)).mean()
    c, s = math.cos(TURNED), math.sin(TURNED)
    walls = (np.abs(c * x - s * z) ** 4 + np.abs(s * x + c * z) ** 4) ** 0.25
    out = np.maximum(walls - SHELF - 3.5 * (ridges(x, z, 15, 4, 2) - 0.5), 0)
    spurs = 15 * (ridges(x, z, 27, 5, 2) - 0.62) * smooth(1, 22, out) + 3.5 * (ridges(x, z, 8, 4, 5) - 0.55) * smooth(0, 6, out)
    natural = surveyed(x, z) - base
    height = np.minimum(np.maximum(natural, spurs - 1.25 * out), spurs + 1.9 * out)
    height = height + (3.2 * (ridges(x, z, 11, 5, 1) - 0.55) + 1.1 * (ridges(x, z, 3.1, 4, 4) - 0.5)) * smooth(0, 9, out)
    return height + 0.5 * (ridges(x, z, 5, 4, 6) - 0.5)


def write():
    x, z = np.meshgrid(np.linspace(*X, TEXELS), np.linspace(*Z, TEXELS))
    height = terrain(x, z)
    step = (X[1] - X[0]) / (TEXELS - 1)
    dz, dx = np.gradient(height, step)
    size = np.sqrt(dx**2 + dz**2 + 1)
    hollow = sum(ndimage.gaussian_filter(height, s) - height for s in (6, 20, 60)) / 3
    open_ = np.clip(0.62 - 0.16 * hollow, 0, 1)
    rgb = np.stack([-dx / size * 0.5 + 0.5, -dz / size * 0.5 + 0.5, open_], -1)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb * 255).round().astype(np.uint8)).save(OUT / "crag.webp", quality=93)
    scan = np.asarray(Image.open(SCAN).convert("RGB").resize((1024, 1024)), float) / 255
    grey = scan.mean(-1, keepdims=True)
    Image.fromarray((np.clip(grey + (scan - grey) * 0.3, 0, 1) * 255).astype(np.uint8)).save(OUT / "cliff.webp", quality=86)
    x, z = np.meshgrid(np.linspace(*X, POSTS), np.linspace(*Z, POSTS))
    terrain(x, z).astype("<f2").tofile(OUT / "crag.bin")
    (OUT / "crag.json").write_text(json.dumps({"x": X, "z": Z, "posts": POSTS}))


if __name__ == "__main__":
    write()
