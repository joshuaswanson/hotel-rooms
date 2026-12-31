# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless", "tifffile", "imagecodecs"]
# ///
"""Eiger, Mönch and Jungfrau from the lip of the valley at Mürren, drawn from swisstopo's heights and aerial photographs.

`sky` packs the clouds and turns their sun to where the chalet's stands: build/chalet_sky.hdr and public/chalet/sky.webp.
`land` gathers the map once. `panorama` writes public/chalet/view.webp; angles run from straight out of the room, left positive.
"""

import json
import math
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from chalet_plan import BEARING, SUN, SUN_AT, smooth
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT, LAND = ROOT / "public" / "chalet", ROOT / "assets" / "land" / "jungfrau"
AGENT = {"User-Agent": "Mozilla/5.0"}
CATALOGUE = "https://data.geo.admin.ch/api/stac/v0.9/collections/{}/items?bbox=7.86,46.44,8.06,46.70&limit=100"
EAST, NORTH, CELL = (2633, 2647), (1146, 1171), 2.0
HERE, EYE = (2635130.0, 1157080.0), 2060.0
LEFT, TOP, BOTTOM, WIDE, HIGH = 102.0, 30.0, -44.0, 8192, 2972
NEAREST, FARTHEST = 330.0, 15500.0
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def sky():
    image = cv2.imread(str(ROOT / "assets" / "sky" / "lagoon_noon.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    half = len(image) // 2
    sun = np.unravel_index((image[:half] @ LUMA).argmax(), (half, image.shape[1]))
    print("@@ the sun stands", round(90 - sun[0] / half * 90, 1), "degrees up")
    image = np.roll(image, round(image.shape[1] * (0.5 - SUN_AT / 360)) - sun[1], 1)
    grey = (image @ LUMA)[..., None]
    image = np.maximum(grey + (image - grey) * 1.12, 0)
    image = image / np.percentile(image[: half - 40] @ LUMA, 50) * 0.55
    image = image / (1 + (image @ LUMA)[..., None] / 7)
    OUT.mkdir(parents=True, exist_ok=True)
    coded = (image[:half] / (1 + image[:half])) ** (1 / 2.2)
    cv2.imwrite(str(OUT / "sky.webp"), (coded[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    image[half:] = np.array((0.13, 0.17, 0.09), np.float32)
    cv2.imwrite(str(ROOT / "build" / "chalet_sky.hdr"), cv2.resize(image, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1])


def newest():
    found = {}
    for kind, collection in (("h", "ch.swisstopo.swissalti3d"), ("c", "ch.swisstopo.swissimage-dop10")):
        url = CATALOGUE.format(collection)
        while url:
            page = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60))
            for item in page["features"]:
                year, e, n = re.search(r"_(\d{4})_(\d{4})-(\d{4})", item["id"]).groups()
                if EAST[0] <= int(e) < EAST[1] and NORTH[0] <= int(n) < NORTH[1] and found.get((kind, e, n), ("0",))[0] < year:
                    found[kind, e, n] = (year, next(a["href"] for a in item["assets"].values() if a["href"].endswith(".tif") and a.get("eo:gsd") == 2.0))
            url = next((link["href"] for link in page["links"] if link["rel"] == "next"), None)
    return found


def land():
    import tifffile

    LAND.mkdir(parents=True, exist_ok=True)

    def fetch(entry):
        (kind, e, n), (_, url) = entry
        path = LAND / "tiles" / f"{kind}_{e}_{n}.tif"
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=90).read())

    if len(list((LAND / "tiles").glob("*.tif"))) < 700:
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(fetch, newest().items()))
    rows, columns = (NORTH[1] - NORTH[0]) * 500, (EAST[1] - EAST[0]) * 500
    heights, colours = np.zeros((rows, columns), np.float32), np.zeros((rows, columns, 3), np.uint8)
    for path in sorted((LAND / "tiles").glob("*.tif")):
        kind, e, n = path.stem.split("_")
        j, i = (NORTH[1] - 1 - int(n)) * 500, (int(e) - EAST[0]) * 500
        tile = tifffile.imread(path)
        (heights if kind == "h" else colours)[j : j + 500, i : i + 500] = tile[:500, :500] if kind == "h" else tile[:500, :500, :3]
    heights[heights < 0] = 0
    np.save(LAND / "heights.npy", heights), np.save(LAND / "colours.npy", colours)
    print("@@ heights", heights[heights > 0].min(), heights.max(), "empty", (heights == 0).mean())


def spread(shape, scale, seed, octaves=5):
    rng, total = np.random.default_rng(seed), np.zeros(shape, np.float32)
    for k in range(octaves):
        cells = [max(2, int(s / g * 2**k)) for s, g in zip(shape, scale)]
        total += cv2.resize(rng.random(cells).astype(np.float32), shape[::-1], interpolation=cv2.INTER_CUBIC) * 0.5**k
    return total / sum(0.5**k for k in range(octaves))


def heavens(azimuth, up):
    """The packed sky, in linear light."""
    picture = (cv2.imread(str(OUT / "sky.webp"))[..., ::-1].astype(np.float32) / 255) ** 2.2
    h, w = picture.shape[:2]
    column, row = np.broadcast_arrays((0.5 - np.asarray(azimuth) / 360) * w - 0.5, np.clip((1 - np.asarray(up) / 90) * h, 0, h - 1))
    value = cv2.remap(picture, column.astype(np.float32) % w, row.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return value / np.maximum(1 - value, 0.02)


def sunward():
    """East, north and up towards the sun."""
    heading = math.radians(BEARING)
    ahead, left = (math.sin(heading), math.cos(heading)), (-math.cos(heading), math.sin(heading))
    return SUN[0] * ahead[0] + SUN[1] * left[0], SUN[0] * ahead[1] + SUN[1] * left[1], SUN[2]


def shaded(heights):
    """How much of the sun gets past the mountains, worked out on every other post."""
    small = heights[::2, ::2]
    east, north, up = sunward()
    flat, step = math.hypot(east, north), CELL * 2
    rise, clear = up / flat, np.full(small.shape, 9.0, np.float32)
    reach = 12.0
    while reach < 5200:
        moved = ndimage.shift(small, (reach * north / flat / step, -reach * east / flat / step), order=1, mode="nearest", prefilter=False)
        clear = np.minimum(clear, (small + reach * rise - moved) / (reach * 0.02 + 3))
        reach *= 1.045
    return cv2.resize(np.clip(clear * 0.5 + 0.5, 0, 1), heights.shape[::-1], interpolation=cv2.INTER_LINEAR)


def panorama(rough=False):
    wide, high = (WIDE // 4, HIGH // 4) if rough else (WIDE, HIGH)
    heights, photo = np.load(LAND / "heights.npy"), np.load(LAND / "colours.npy")
    row0, col0 = (NORTH[1] * 1000 - HERE[1]) / CELL, (HERE[0] - EAST[0] * 1000) / CELL
    print("@@ standing", heights[int(row0), int(col0)], "eye", EYE)
    stored = LAND / "shade.npy"
    key = np.append(SUN, BEARING)
    if stored.exists() and np.allclose(np.load(LAND / "shade_for.npy"), key):
        sunlit = np.load(stored).astype(np.float32) / 255
    else:
        sunlit = shaded(heights)
        np.save(stored, (sunlit * 255).astype(np.uint8)), np.save(LAND / "shade_for.npy", key)
    up_z, up_x = np.gradient(ndimage.gaussian_filter(heights, 0.6), CELL)

    azimuth = np.radians(LEFT - (np.arange(wide) + 0.5) / wide * 2 * LEFT)
    distance = np.geomspace(NEAREST, FARTHEST, 1400 if rough else 4600)
    rows = high if rough else high * 2
    aim = np.radians(TOP - (np.arange(rows) + 0.5) / rows * (TOP - BOTTOM))
    bend = distance**2 / (2 * 6.371e6 * 1.16)
    hit = np.empty((rows, wide), np.float32)

    def column(k):
        heading = math.radians(BEARING) - azimuth[k]
        r, c = row0 - np.cos(heading) * distance / CELL, col0 + np.sin(heading) * distance / CELL
        height = ndimage.map_coordinates(heights, [r, c], order=1, mode="constant", cval=0)
        crest = np.maximum.accumulate(np.arctan((height - EYE - bend) / distance))
        index = np.searchsorted(crest, aim)
        whole = np.minimum(index, len(distance) - 1)
        before = np.maximum(whole - 1, 0)
        share = np.clip((aim - crest[before]) / np.maximum(crest[whole] - crest[before], 1e-9), 0, 1)
        hit[:, k] = np.where(index < len(distance), distance[before] + (distance[whole] - distance[before]) * share, np.inf)

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(column, range(wide)))
    seen = np.isfinite(hit)
    far = np.where(seen, hit, FARTHEST).astype(np.float32)
    heading = math.radians(BEARING) - azimuth[None]
    r, c = (row0 - np.cos(heading) * far / CELL).astype(np.float32), (col0 + np.sin(heading) * far / CELL).astype(np.float32)
    look = lambda field, how=cv2.INTER_LINEAR: cv2.remap(field, c, r, how, borderMode=cv2.BORDER_REPLICATE)
    height, gz, gx, sun = look(heights), look(up_z.astype(np.float32)), look(up_x.astype(np.float32)), look(sunlit.astype(np.float32))
    painted = (look(photo, cv2.INTER_CUBIC).astype(np.float32) / 255) ** 2.2
    east, north, up = sunward()
    size = np.sqrt(gx**2 + gz**2 + 1)
    facing = np.clip((gz * north - gx * east + up) / size, 0, 1)
    steep = np.sqrt(gx**2 + gz**2)

    paint = lambda *rgb: np.array(rgb, np.float32)
    mixed = lambda a, b, t: a + (b - a) * t[..., None]
    grey = (painted @ LUMA)[..., None]
    painted = np.maximum(grey + (painted - grey) * 1.45, 0) * paint(1.06, 1.0, 0.86)
    grain = np.random.default_rng(3).random((512, 512)).astype(np.float32)
    grain = sum(ndimage.gaussian_filter(grain, s, mode="wrap") * s * 3 for s in (0.8, 2, 5))
    grain = (grain - grain.mean()) / grain.std()
    tangled = lambda a, b, cell: cv2.remap(grain, (a / cell * 4 % 511).astype(np.float32), (b / cell * 4 % 511).astype(np.float32), cv2.INTER_LINEAR)
    along = np.degrees(azimuth)[None] * far / 57.3
    strata = 0.55 * tangled(along * 0.22, height, 14) + 0.45 * tangled(along, height * 0.35, 9) + 0.3 * tangled(along * 0.1, height, 46)
    scan = lambda kind: cv2.imread(str(ROOT / "assets" / "textures" / f"cliff_side_{kind}.jpg"))[..., ::-1].astype(np.float32) / 255
    rock, relief = scan("diff") ** 2.2 @ LUMA, scan("nor")[..., :2] * 2 - 1
    rock = ndimage.gaussian_filter(rock, 1.2, mode="wrap") / rock.mean()

    def faced(field, metres, shift):
        coarse = field
        if metres < 500:
            coarse = cv2.GaussianBlur(field, (0, 0), 1.5)
        edge = len(field)
        bend = 0.05 * tangled(along, height, 400)
        across, down = ((along / metres + shift + bend) % 1 * edge).astype(np.float32), ((-height / metres * 1.1 + shift * 0.7 + bend) % 1 * edge).astype(np.float32)
        return cv2.remap(coarse, across, down, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    slabs = faced(rock, 760, 0.0) ** 0.8 * faced(rock, 210, 0.37) ** 0.7
    stained = np.clip(1 + 0.22 * tangled(along, height * 0.12, 70) + 0.12 * strata, 0.4, 1.7)
    cliff = (paint(0.215, 0.205, 0.195) * (1 - 0.25 * smooth(0.4, 1.6, tangled(along, height, 260))[..., None])) * (np.clip(slabs, 0.15, 2.4) * stained)[..., None]
    bumps = faced(relief, 760, 0.0) + 0.8 * faced(relief, 210, 0.37)
    bare = smooth(1.25, 2.1, steep + 0.30 * strata + 0.18 * (slabs - 1))
    facing = np.clip(facing * (1 + bare * (-0.75 * bumps[..., 0] + 0.95 * bumps[..., 1])), 0, 1.2)
    painted = mixed(painted, cliff, bare * 0.92)
    white = smooth(2650, 3250, height + 260 * tangled(c * CELL, r * CELL, 420) + 90 * tangled(c * CELL, r * CELL, 60)) * smooth(2.4, 1.25, steep + 0.22 * strata)
    painted = mixed(painted, paint(0.80, 0.84, 0.90), white)
    wooded = smooth(0.10, 0.03, grey[..., 0]) * smooth(2100, 1800, height) * (1 - bare)
    painted = mixed(painted, painted * paint(0.95, 1.28, 0.72) + paint(0.004, 0.010, 0.002), wooded)
    leafy = tangled(c * CELL, r * CELL, 11) * np.clip(1 - far / 5200, 0, 1) * (1 - bare)
    painted = painted * np.clip(1 + 0.20 * leafy, 0.4, 1.8)[..., None]
    lit = (0.25 + 0.75 * sun) * sun * facing
    shade = paint(0.34, 0.46, 0.70) * (0.55 + 0.45 / size)[..., None]
    colour = painted * (lit[..., None] * paint(3.5, 3.15, 2.65) + shade * 1.45)

    rise = np.maximum(height - 750, 0) + 60
    veil = 1500.0
    above = EYE - 750
    thick = veil * np.abs(np.exp(-rise / veil) - math.exp(-above / veil)) / np.maximum(np.abs(rise - above), 1.0)
    clear = np.exp(-(far / 21000 * thick)[..., None] * paint(0.62, 0.92, 1.45))
    haze = heavens(np.degrees(azimuth)[None], np.full((1, 1), 5.0))
    haze = ndimage.gaussian_filter1d(haze, 200 * wide / WIDE, axis=1) * 0.5 + haze.mean((0, 1)) * 0.5
    colour = colour * clear + haze * paint(0.74, 0.90, 1.08) * (1 - clear)
    alpha = seen.astype(np.float32)

    if not rough:
        halves = lambda field: field.reshape(high, 2, wide, -1).mean(1)
        weight = halves(alpha)
        colour, alpha = halves(colour * alpha[..., None]) / np.maximum(weight, 1e-4), weight[..., 0]
    for j in range(high - 2, -1, -1):
        empty = alpha[j] < 0.02
        colour[j, empty] = colour[j + 1, empty]
    level = np.degrees(np.radians(TOP - (np.arange(high) + 0.5) / high * (TOP - BOTTOM)))
    coded = (np.maximum(colour, 0) / (1 + np.maximum(colour, 0))) ** (1 / 2.2)
    if not rough:
        picture = (np.clip(np.dstack([coded[..., ::-1], alpha]), 0, 1) * 255 + 0.5).astype(np.uint8)
        cv2.imwrite(str(OUT / "view.webp"), picture, [cv2.IMWRITE_WEBP_QUALITY, 90])
    whole = colour * alpha[..., None] + heavens(np.degrees(azimuth)[None], np.maximum(level, 0)[:, None]) * (1 - alpha[..., None])
    shown = ((whole / (1 + whole)) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]
    cv2.imwrite("/tmp/ph/view.jpg", cv2.resize(shown, (2000, round(2000 * high / wide)), interpolation=cv2.INTER_AREA))
    if not rough:
        cv2.imwrite("/tmp/ph/view_close.jpg", shown[500:1900, 3100:5100])


if __name__ == "__main__":
    for part in sys.argv[1:] or ("sky", "land", "panorama"):
        {"sky": sky, "land": land, "panorama": panorama, "rough": lambda: panorama(True)}[part]()
