# /// script
# dependencies = ["numpy", "pillow", "scipy", "opencv-python-headless"]
# ///
"""The late afternoon sky, and Monument Valley all round the town, drawn from elevation data as one wide picture.

Writes public/saloon/sky.webp, mesa.webp and build/saloon_sky.hdr. Angles are measured from straight down the street, left positive.
"""

import io
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from make_fuji import spread
from PIL import Image
from saloon_plan import SUN_AT, SUN_UP, smooth
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT, CACHE = ROOT / "public" / "saloon", ROOT / "assets" / "land" / "monument.npy"
RAYS = ROOT / "build" / "mesa_rays.npy"
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
ZOOM, ACROSS, DOWN = 14, 28, 18
HERE, STRAIGHT = (36.9853, -110.1207), 86.0
EYE, STEEPER = 34.0, 1.45
RAKING = (74.0, 21.0)
LEFT, WIDE, TOP, BOTTOM, HIGH = 180.0, 12288, 24.0, -6.0, 1080
CORNER = (int((HERE[1] + 180) / 360 * 2**ZOOM) - 12, int((1 - math.asinh(math.tan(math.radians(HERE[0]))) / math.pi) / 2 * 2**ZOOM) - DOWN // 2)
PIXEL = 156543.03 * math.cos(math.radians(HERE[0])) / 2**ZOOM

paint = lambda *rgb: np.array(rgb, np.float32)
mixed = lambda a, b, t: a + (b - a) * t[..., None]


def fetched(url, tries=5):
    for attempt in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=30).read()
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(2**attempt)


def elevation():
    if CACHE.exists():
        return np.load(CACHE)
    land = np.zeros((DOWN * 256, ACROSS * 256), np.float32)

    def tile(place):
        i, j = place
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{CORNER[0] + i}/{CORNER[1] + j}.png"
        pixels = np.asarray(Image.open(io.BytesIO(fetched(url))).convert("RGB")).astype(np.float32)
        land[j * 256 : j * 256 + 256, i * 256 : i * 256 + 256] = pixels[..., 0] * 256 + pixels[..., 1] + pixels[..., 2] / 256 - 32768

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(tile, [(i, j) for i in range(ACROSS) for j in range(DOWN)]))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.save(CACHE, land)
    return land


def sky():
    image = cv2.imread(str(ROOT / "assets" / "sky" / "west.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    half = len(image) // 2
    sun = np.unravel_index((image[:half] @ LUMA).argmax(), (half, image.shape[1]))
    print("@@ the sun stands", round(90 - sun[0] / half * 90, 1), "degrees up")
    image = np.roll(image, round(image.shape[1] * (0.5 - SUN_AT / 360)) - sun[1], 1)
    stood, ups = 90 - sun[0] / half * 90, 90 - (np.arange(half) + 0.5) / half * 90
    lifted = np.interp(ups, [0, SUN_UP * 0.8, 62, 90], [0, stood, 60, 90])
    rows, columns = np.meshgrid((1 - lifted / 90) * half - 0.5, np.arange(image.shape[1]), indexing="ij")
    image[:half] = cv2.remap(image, columns.astype(np.float32), rows.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    grey = (image @ LUMA)[..., None]
    image = np.maximum(grey + (image - grey) * 1.25, grey * 0.35) * paint(1.04, 1.0, 0.96)
    image = image / np.percentile(image[: half - 40] @ LUMA, 50) * 0.62
    image = image / (1 + (image @ LUMA)[..., None] / 6)
    OUT.mkdir(parents=True, exist_ok=True)
    coded = (image[:half] / (1 + image[:half])) ** (1 / 2.2)
    cv2.imwrite(str(OUT / "sky.webp"), (coded[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    image[half:] = paint(0.42, 0.27, 0.17)
    cv2.imwrite(str(ROOT / "build" / "saloon_sky.hdr"), cv2.resize(image, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1])
    return image[:half]


def panorama(heaven):
    land = elevation()
    n = 2**ZOOM * 256
    row0 = (1 - math.asinh(math.tan(math.radians(HERE[0]))) / math.pi) / 2 * n - CORNER[1] * 256
    col0 = (HERE[1] + 180) / 360 * n - CORNER[0] * 256
    level = float(land[int(row0), int(col0)])
    print("@@ the town stands at", level, "m; the land runs from", land.min(), "to", land.max())
    steep = np.hypot(*np.gradient(ndimage.gaussian_filter(land, 1.0), PIXEL))
    flutes = spread(land.shape, (3.2, 3.2), 5, 3) - 0.5
    shape = land + flutes * 34 * smooth(0.45, 1.1, steep)
    up_z, up_x = np.gradient(ndimage.gaussian_filter(shape, 0.6), PIXEL)
    patches, shrubs = spread(land.shape, (50, 50), 3, 5), spread(land.shape, (2.2, 2.2), 7, 2)

    azimuth = np.radians(LEFT - (np.arange(WIDE) + 0.5) / WIDE * 2 * LEFT)
    distance = np.geomspace(150, 32000, 3400)
    rows = HIGH * 2
    aim = np.radians(TOP - (np.arange(rows) + 0.5) / rows * (TOP - BOTTOM))
    straight = math.radians(STRAIGHT)
    bend = distance**2 / (2 * 6.371e6 * 1.16)
    if RAYS.exists():
        hit = np.load(RAYS)
    else:
        hit = np.empty((rows, WIDE), np.float32)
        for k in range(WIDE):
            heading = straight - azimuth[k]
            r, c = row0 - np.cos(heading) * distance / PIXEL, col0 + np.sin(heading) * distance / PIXEL
            height = ndimage.map_coordinates(shape, [r, c], order=1, mode="nearest")
            crest = np.maximum.accumulate(np.arctan(((height - level) * STEEPER - EYE - bend) / distance))
            index = np.searchsorted(crest, aim)
            whole = np.minimum(index, len(distance) - 1)
            before = np.maximum(whole - 1, 0)
            share = np.clip((aim - crest[before]) / np.maximum(crest[whole] - crest[before], 1e-9), 0, 1)
            hit[:, k] = np.where(index < len(distance), distance[before] + (distance[whole] - distance[before]) * share, np.inf)
        np.save(RAYS, hit)

    seen = np.isfinite(hit)
    far = np.where(seen, hit, 32000)
    heading = straight - azimuth[None]
    r, c = (row0 - np.cos(heading) * far / PIXEL).astype(np.float32), (col0 + np.sin(heading) * far / PIXEL).astype(np.float32)
    look = lambda field: cv2.remap(field.astype(np.float32), c, r, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    height = (np.tan(aim)[:, None] * far + EYE + far**2 / (2 * 6.371e6 * 1.16)) / STEEPER + level
    gz, gx, cliff, patch, shrub, flute = look(up_z) * STEEPER, look(up_x) * STEEPER, look(steep), look(patches), look(shrubs), look(flutes)
    at, up = (math.radians(a) for a in RAKING)
    ahead = straight - at
    sun_row, sun_col, sun_up = -math.cos(ahead) * math.cos(up), math.sin(ahead) * math.cos(up), math.sin(up)
    size = np.sqrt(gx**2 + gz**2 + 1)
    lit = np.clip((-gz * sun_row - gx * sun_col + sun_up) / size, 0, 1)

    ahead_, aside = np.cos(heading) * far, np.sin(heading) * far

    def scan(name, x, y, metres):
        """How much lighter or darker than its surroundings a scan is, laid over the land."""
        picture = cv2.imread(str(ROOT / "assets" / "textures" / f"{name}_diff.jpg"))[..., ::-1].astype(np.float32).mean(-1) / 255
        n = picture.shape[0]
        picture = picture / ndimage.gaussian_filter(picture, n / 10, mode="wrap")
        return cv2.remap(picture, ((x / metres * n) % n).astype(np.float32), ((y / metres * n) % n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

    def clumps(metres, seed, share):
        """Round bushes scattered on the plain."""
        rng, n = np.random.default_rng(seed), 1024
        dots = np.zeros((n, n), np.float32)
        for x, y, size in zip(rng.integers(0, n, share), rng.integers(0, n, share), rng.uniform(3, 9, share)):
            cv2.circle(dots, (int(x), int(y)), int(size), float(rng.uniform(0.6, 1)), -1)
        return cv2.remap(ndimage.gaussian_filter(dots, 1), ((aside / metres * n) % n).astype(np.float32), ((ahead_ / metres * n) % n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

    round_ = np.degrees(np.broadcast_to(azimuth[None], far.shape)) * math.pi / 180 * far
    grain = 0.55 * scan("cliff_side", round_, height * 1.7, 210) + 0.45 * scan("cliff_side", round_ + 31, height * 1.3, 620)
    grit = 0.5 * scan("dirt_floor", aside, ahead_, 37) + 0.5 * scan("red_sand", aside, ahead_, 260)
    bushes = np.maximum(clumps(120, 1, 900) * smooth(5000, 1500, far), clumps(460, 2, 1300) * smooth(700, 2500, far) * smooth(14000, 6000, far))
    sand = mixed(paint(0.30, 0.115, 0.048), paint(0.40, 0.185, 0.085), np.clip(patch * 2.2 - 0.6, 0, 1))
    sage = bushes * smooth(0.36, 0.56, patch)
    sand = mixed(sand, paint(0.115, 0.115, 0.065), sage * 0.85) * np.clip(grit, 0.5, 1.6)[..., None]
    strata = 0.5 + 0.5 * np.sin(height * 0.31 + 3 * np.sin(height * 0.053)) * (0.6 + 0.4 * np.sin(height * 0.117))
    rock = mixed(paint(0.27, 0.070, 0.026), paint(0.43, 0.140, 0.056), strata)
    varnish = np.clip(0.5 - flute * 2.6, 0, 1)
    rock = rock * (0.62 + 0.55 * varnish[..., None]) * np.clip(grain, 0.35, 1.9)[..., None] ** 1.5
    talus = mixed(paint(0.24, 0.075, 0.030), paint(0.33, 0.115, 0.048), 0.5 + 0.5 * np.sin(height * 0.5)) * np.clip(grain, 0.5, 1.6)[..., None]
    colour = mixed(sand, talus, smooth(0.14, 0.34, cliff))
    colour = mixed(colour, rock, smooth(0.62, 1.0, cliff + 0.25 * flute))
    colour = colour * (0.9 + 0.35 * shrub[..., None])
    colour = colour * (lit[..., None] * paint(4.0, 2.75, 1.65) + paint(0.42, 0.42, 0.52) * (0.65 + 0.35 / size[..., None]) + paint(0.30, 0.15, 0.08))

    h, w = heaven.shape[:2]
    column = np.clip(((0.5 - np.degrees(azimuth) / 360) * w).astype(int), 0, w - 1)
    haze = heaven[int(h * 0.965), column]
    haze = ndimage.gaussian_filter1d(haze, 260, axis=0)[None] * 0.7 + haze.mean(0) * 0.3
    haze = haze * paint(1.05, 0.95, 0.86)
    clear = np.exp(-(far[..., None] / 30000) * paint(0.85, 1.0, 1.2))
    colour = colour * clear + haze * 0.92 * (1 - clear)
    alpha = seen.astype(np.float32)

    halves = lambda field: field.reshape(HIGH, 2, WIDE, -1).mean(1)
    weight = halves(alpha)
    colour = halves(colour * alpha[..., None]) / np.maximum(weight, 1e-4)
    weight = weight[..., 0]
    for j in range(HIGH - 2, -1, -1):
        empty = weight[j] < 0.02
        colour[j, empty] = colour[j + 1, empty]
    coded = (np.maximum(colour, 0) / (1 + np.maximum(colour, 0))) ** (1 / 2.2)
    Image.fromarray((np.clip(np.dstack([coded, weight]), 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / "mesa.webp", quality=90, exact=True, method=4)
    back = heaven[np.clip(((1 - np.maximum(TOP - (np.arange(HIGH) + 0.5) / HIGH * (TOP - BOTTOM), 0) / 90) * h).astype(int), 0, h - 1)][:, column]
    whole = colour * weight[..., None] + back * (1 - weight[..., None])
    Image.fromarray(((whole / (1 + whole)) ** (1 / 2.2) * 255).astype(np.uint8)).resize((WIDE // 4, HIGH // 4)).save("/tmp/ph/mesa.jpg")


if __name__ == "__main__":
    if "again" in sys.argv:
        RAYS.unlink(missing_ok=True)
    panorama(sky())
