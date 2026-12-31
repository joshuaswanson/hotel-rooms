# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless", "pillow"]
# ///
"""The dusk sky, and what seoul_view.py needs to draw the city: the lie of the land from elevation data, and its real buildings and main roads from OpenStreetMap.

Writes public/hanok/sky.webp, build/hanok_sky.hdr and build/seoul.npz.
"""

import io
import json
import math
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from hanok_plan import DUSK_AT
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
LAND, MAP = ROOT / "assets" / "land" / "seoul.npy", ROOT / "assets" / "land" / "seoul.json"
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
HERE = (37.5826, 126.9846)
ZOOM, TILES = 12, 9
SQUARES = [(37.540, 126.955, 37.567, 126.985), (37.540, 126.985, 37.567, 127.020), (37.567, 126.955, 37.596, 126.985), (37.567, 126.985, 37.596, 127.020)]
METRE = (111320 * math.cos(math.radians(HERE[0])), 110990)
ROADS = {"motorway": 24, "trunk": 24, "primary": 22, "secondary": 16, "tertiary": 9}


def fetched(request, tries=6):
    for attempt in range(tries):
        try:
            return urllib.request.urlopen(request, timeout=180).read()
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(4 * 2**attempt)


def tile_of(lat, lon):
    n = 2**ZOOM
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def elevation():
    if LAND.exists():
        return np.load(LAND)
    x0, y0 = (int(c) - TILES // 2 for c in tile_of(*HERE))
    land = np.zeros((TILES * 256, TILES * 256), np.float32)

    def tile(place):
        i, j = place
        pixels = np.asarray(Image.open(io.BytesIO(fetched(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{x0 + i}/{y0 + j}.png"))).convert("RGB")).astype(np.float32)
        land[j * 256 : j * 256 + 256, i * 256 : i * 256 + 256] = pixels[..., 0] * 256 + pixels[..., 1] + pixels[..., 2] / 256 - 32768

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(tile, [(i, j) for i in range(TILES) for j in range(TILES)]))
    np.save(LAND, land)
    return land


def town():
    """Every building and main road as [kind, height, [[east, north], ...]], metres from the house."""
    if MAP.exists():
        return json.loads(MAP.read_text())
    seen, rows = set(), []
    for south, west, north, east in SQUARES:
        area = f"({south},{west},{north},{east})"
        query = f'[out:json][timeout:160];(way[building]{area};way[highway~"^(motorway|trunk|primary|secondary|tertiary)$"]{area};);out tags geom qt;'
        request = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": query}).encode(), {"User-Agent": "scene-builder/1.0"})
        rows += [row for row in map(simplified, json.loads(fetched(request))["elements"]) if row and row[0] not in seen and not seen.add(row[0])]
        time.sleep(3)
    MAP.write_text(json.dumps([row[1:] for row in rows]))
    return [row[1:] for row in rows]


def number(text):
    try:
        return float(str(text).split(";")[0].replace("m", "").strip())
    except ValueError:
        return None


def simplified(element):
    tags, line = element.get("tags", {}), element.get("geometry")
    if not line:
        return None
    points = [[round((p["lon"] - HERE[1]) * METRE[0], 1), round((p["lat"] - HERE[0]) * METRE[1], 1)] for p in line]
    if "highway" in tags:
        return None if tags.get("tunnel") == "yes" else [element["id"], tags["highway"], 0, points]
    levels = number(tags.get("building:levels", ""))
    height = number(tags.get("height", "")) or (levels * 3.5 + 1.5 if levels else 0)
    return [element["id"], "building", round(height, 1), points[:-1]]


def sky():
    image = cv2.imread(str(ROOT / "assets" / "sky" / "seoul_dusk.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    half, wide = len(image) // 2, image.shape[1]
    glow = int((ndimage.gaussian_filter(image[:half] @ LUMA, (20, 60), mode="wrap")).argmax() % wide)
    image = np.roll(image, round(wide * (0.5 - DUSK_AT / 360)) - glow, 1)[:half]
    image = image / np.median(image @ LUMA)
    up = (90 - (np.arange(half) + 0.5) / half * 90)[:, None]
    azimuth = (0.5 - (np.arange(wide) + 0.5) / wide)[None] * 360
    toward = 0.5 + 0.5 * np.cos(np.radians(azimuth - DUSK_AT))
    grey = (image @ LUMA)[..., None]
    image = np.maximum(grey + (image - grey) * 2.1, grey * 0.12)
    blue = np.array([0.42, 0.66, 1.32], np.float32)
    warm = (toward**2.2 * np.exp(-up / 15))[..., None]
    image = image * (blue * (1 - warm) + np.array([1.55, 0.92, 0.62], np.float32) * warm)
    image = image * (0.052 + 0.10 * toward**2 * np.exp(-up / 20) + 0.03 * np.exp(-up / 9))[..., None]
    image += np.array([0.034, 0.022, 0.016], np.float32) * np.exp(-up / 5)[..., None]
    (ROOT / "public" / "hanok").mkdir(parents=True, exist_ok=True)
    coded = (np.clip(image * 4, 0, None) / (1 + np.clip(image * 4, 0, None))) ** (1 / 2.2)
    cv2.imwrite(str(ROOT / "public" / "hanok" / "sky.webp"), (cv2.resize(coded, (2048, 512), interpolation=cv2.INTER_AREA)[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95])
    whole = np.concatenate([image, np.ones_like(image) * np.array([0.03, 0.025, 0.024], np.float32)])
    cv2.imwrite(str(ROOT / "build" / "hanok_sky.hdr"), cv2.resize(whole, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32))


def prepare():
    land = ndimage.gaussian_filter(elevation(), 1.1)
    column, row = tile_of(*HERE)
    corner = [int(c) - TILES // 2 for c in tile_of(*HERE)]
    pixel = 156543.034 * math.cos(math.radians(HERE[0])) / 2**ZOOM
    origin = ((column - corner[0]) * 256, (row - corner[1]) * 256)

    def height(east, north):
        return ndimage.map_coordinates(land, [origin[1] - np.asarray(north, float) / pixel, origin[0] + np.asarray(east, float) / pixel], order=1, mode="nearest")

    rng = np.random.default_rng(3)
    rows = town()
    houses, streets = [], []
    for kind, tall, points in rows:
        ring = np.array(points)
        if kind != "building":
            streets.append((ROADS[kind], ring))
            continue
        middle = ring.mean(0)
        if len(ring) < 3 or math.hypot(*middle) < 150:
            continue
        area = 0.5 * abs(np.dot(ring[:, 0], np.roll(ring[:, 1], 1)) - np.dot(ring[:, 1], np.roll(ring[:, 0], 1)))
        if area < 25:
            continue
        if not tall:
            storeys = rng.uniform(1.4, 3.2) if area < 160 else rng.uniform(2.5, 6) if area < 600 else rng.uniform(3, 9)
            tall = storeys * 3.4
        houses.append((ring, float(tall)))
    middles = np.array([ring.mean(0) for ring, _ in houses])
    print("@@", len(houses), "buildings,", len(streets), "roads; the house stands at", height([0], [0])[0], "m")
    np.savez(
        ROOT / "build" / "seoul.npz",
        land=land, origin=origin, pixel=pixel,
        rings=np.concatenate([ring for ring, _ in houses]), counts=[len(ring) for ring, _ in houses], tall=[t for _, t in houses], base=height(*middles.T),
        roads=np.concatenate([ring for _, ring in streets]), lengths=[len(ring) for _, ring in streets], widths=[w for w, _ in streets],
    )


if __name__ == "__main__":
    sky(), prepare()
