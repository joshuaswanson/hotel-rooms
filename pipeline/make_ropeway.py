# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless", "pillow"]
# ///
"""The valley under the cable car: the Carbon River below Mount Rainier, from survey heights and aerial photographs.

`land` gathers the map once. `ground` lights it for good and plants the forest. Writes public/ropeway/*.
"""

import io
import json
import math
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from ropeway_plan import BEARING, FAR, HALTS, NEAR, RIVER, STRETCH, SUN, SUN_AT, ZERO
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT, LAND = ROOT / "public" / "ropeway", ROOT / "assets" / "land" / "carbon"
AGENT = {"User-Agent": "Mozilla/5.0"}
HEIGHTS = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
PHOTOS = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}"
CIRCUMFERENCE = 40075016.686
SHEETS = {"near_h": (14, HEIGHTS), "far_h": (12, HEIGHTS), "near_c": (16, PHOTOS), "far_c": (13, PHOTOS)}
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mercator(u, v):
    """Fractions of the world map, from metres out and to the left of the middle of the cable."""
    a = math.radians(BEARING)
    east, north = u * math.sin(a) + v * math.sin(a - math.pi / 2), u * math.cos(a) + v * math.cos(a - math.pi / 2)
    lat = math.radians(ZERO[0])
    scale = CIRCUMFERENCE * math.cos(lat)
    return (ZERO[1] + 180) / 360 + east / scale, (1 - math.asinh(math.tan(lat)) / math.pi) / 2 - north / scale


def land():
    LAND.mkdir(parents=True, exist_ok=True)
    for name, (zoom, url) in SHEETS.items():
        if (LAND / f"{name}.npy").exists():
            continue
        area = NEAR if name.startswith("near") else FAR
        corners = [mercator(u, v) for u in area["u"] for v in area["v"]]
        n = 2**zoom
        (i0, i1), (j0, j1) = ((int(min(c[k] for c in corners) * n), int(max(c[k] for c in corners) * n)) for k in (0, 1))
        sheet = np.zeros(((j1 - j0 + 1) * 256, (i1 - i0 + 1) * 256, 3), np.uint8)

        def tile(place):
            i, j = place
            for attempt in range(5):
                try:
                    pixels = urllib.request.urlopen(urllib.request.Request(url.format(z=zoom, x=i, y=j), headers=AGENT), timeout=60).read()
                    break
                except OSError:
                    if attempt == 4:
                        raise
            sheet[(j - j0) * 256 : (j - j0 + 1) * 256, (i - i0) * 256 : (i - i0 + 1) * 256] = np.asarray(Image.open(io.BytesIO(pixels)).convert("RGB"))

        with ThreadPoolExecutor(16) as pool:
            list(pool.map(tile, [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]))
        if name.endswith("_h"):
            sheet = (sheet[..., 0].astype(np.float32) * 256 + sheet[..., 1] + sheet[..., 2].astype(np.float32) / 256 - 32768).astype(np.float32)
        np.save(LAND / f"{name}.npy", sheet)
        (LAND / f"{name}.json").write_text(json.dumps([zoom, i0, j0]))
        print("@@", name, sheet.shape, flush=True)


def look(name, u, v, how=cv2.INTER_CUBIC):
    """What a sheet of the map says about places in the valley."""
    zoom, i0, j0 = json.loads((LAND / f"{name}.json").read_text())
    x, y = mercator(u, v)
    n = 2**zoom * 256
    return cv2.remap(np.load(LAND / f"{name}.npy"), (x * n - i0 * 256 - 0.5).astype(np.float32), (y * n - j0 * 256 - 0.5).astype(np.float32), how, borderMode=cv2.BORDER_REPLICATE)


def sky():
    """The packed sky, turned until its sun stands where the valley's does."""
    image = cv2.imread(str(ROOT / "assets" / "sky" / "ropeway.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    half = len(image) // 2
    sun = np.unravel_index((image[:half] @ LUMA).argmax(), (half, image.shape[1]))
    print("@@ the sun stands", round(90 - sun[0] / half * 90, 1), "degrees up")
    image = np.roll(image, round(image.shape[1] * (0.5 - SUN_AT / 360)) - sun[1], 1)
    image = image / np.percentile(image[: half - 40] @ LUMA, 50) * 0.62
    image = image / (1 + (image @ LUMA)[..., None] / 7)
    coded = (image[:half] / (1 + image[:half])) ** (1 / 2.2)
    cv2.imwrite(str(OUT / "sky.webp"), (coded[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    image[half:] = np.array((0.055, 0.085, 0.07), np.float32)
    cv2.imwrite(str(ROOT / "build" / "ropeway_sky.hdr"), cv2.resize(image, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1])


SUNLIGHT, SKYLIGHT = np.array((3.3, 2.95, 2.4), np.float32), np.array((0.60, 0.78, 1.06), np.float32)
SIZE = 4096


def places(area, size=SIZE):
    """Rows run from the left of the valley to the right, columns outwards."""
    u, v = np.linspace(*area["u"], size, dtype=np.float32), np.linspace(area["v"][1], area["v"][0], size, dtype=np.float32)
    return u, v, np.meshgrid(u, v)


def raised(name, u, v):
    return (look(name, u, v) - RIVER) * STRETCH


def clearance(crests, start, cell, far):
    """How comfortably a ray towards the sun passes over everything, starting from the heights in `start`."""
    flat = math.hypot(SUN[0], SUN[1])
    clear, reach = np.full(start.shape, 9.0, np.float32), cell * 2
    while reach < far:
        shift = np.float32([[1, 0, SUN[0] / flat * reach / cell], [0, 1, -SUN[1] / flat * reach / cell]])
        there = cv2.warpAffine(crests, shift, crests.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        clear = np.minimum(clear, (start + reach * SUN[2] / flat - there) / (reach * 0.012 + cell * 0.8))
        reach = max(reach * 1.09, reach + cell)
    return np.clip(clear * 0.6 + 0.5, 0, 1)


def facing(height, cell, soften):
    dv, du = np.gradient(cv2.GaussianBlur(height, (0, 0), soften), cell)
    size = np.sqrt(1 + du**2 + dv**2)
    return np.clip((-du * SUN[0] + dv * SUN[1] + SUN[2]) / size, 0, 1), 1 / size


def openness(height, cell):
    total = 0
    for metres in (60, 220, 900):
        total = total + np.clip((height - cv2.blur(height, (int(metres / cell) | 1,) * 2)) / metres * 2.2 + 0.72, 0.25, 1)
    return total / 3


def photographed(name, u, v):
    picture = (np.clip(look(name, u, v).astype(np.float32), 0, 255) / 255) ** 2.2
    grey = (picture @ LUMA)[..., None]
    return np.maximum(grey + (picture - grey) * 1.2, 0.002)


def grain(size, blur, seed):
    field = cv2.GaussianBlur(np.random.default_rng(seed).random((size, size), np.float32), (0, 0), blur)
    return (field - field.mean()) / field.std()


def save_light(name, light):
    coded = (light / (1 + light)) ** (1 / 2.2)
    cv2.imwrite(str(OUT / f"{name}.webp"), (np.clip(coded[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])


def save_grid(name, area, sheet, across):
    u, v, (gu, gv) = places(area, across)
    height = raised(sheet, gu, gv)
    low, high = float(height.min()), float(height.max())
    (OUT / f"{name}.bin").write_bytes(np.round((height - low) / (high - low) * 65535).astype("<u2").tobytes())
    return {"across": across, "low": low, "high": high, "u": area["u"], "v": area["v"]}


def coloured(picture, height, light, flat):
    """The photograph's colours with the photographer's own sun taken out of them."""
    grey = picture @ LUMA
    red, green, blue = np.moveaxis(picture, -1, 0)
    high = height / STRETCH + RIVER
    ice = smooth(0.30, 0.52, grey) * smooth(1500, 1750, high)
    ice = np.maximum(ice, smooth(1.05, 1.35, blue / red) * smooth(0.05, 0.12, grey) * smooth(1750, 2050, high))
    leafy = smooth(0.075, 0.045, grey) * smooth(0.88, 1.02, green / np.maximum(red, 1e-3)) * smooth(1.25, 1.02, blue / np.maximum(green, 1e-3)) * (1 - ice)
    shadowed = smooth(0.040, 0.022, grey) * smooth(1720, 1520, high) * smooth(1.5, 1.2, red / np.maximum(green, 1e-3))
    leafy = np.maximum(leafy, shadowed) * smooth(1900, 1650, high)
    return leafy, ice, grey


def far():
    u, v, (gu, gv) = places(FAR)
    cell = u[1] - u[0]
    height = raised("far_h", gu, gv)
    picture = photographed("far_c", gu, gv)
    shine, flat = facing(height, cell, 0.7)
    leafy, ice, grey = coloured(cv2.GaussianBlur(picture, (0, 0), 0.8), height, shine, flat)
    sun = clearance(height, height + 2, cell, 9000) * shine
    speckle = np.clip(1 + 0.36 * grain(SIZE, 0.7, 1) + 0.22 * grain(SIZE, 2.2, 2), 0.25, 2.2)[..., None]
    woods = np.array((0.026, 0.047, 0.021), np.float32) * (0.75 + 0.5 * np.clip(grey / 0.03, 0, 2))[..., None] * speckle
    green = smooth(0.98, 1.30, picture[..., 1] / np.maximum(picture[..., 0], 2e-3))[..., None]
    stony = np.clip(grey * 1.05, 0.03, 0.42)[..., None] * (np.array((1.08, 0.99, 0.86), np.float32) * (1 - green) + np.array((0.62, 0.86, 0.34), np.float32) * green)
    colour = stony + (woods - stony) * leafy[..., None]
    snow = np.array((0.80, 0.85, 0.90), np.float32) * np.clip(1 + 0.05 * grain(SIZE, 1.5, 3) - 0.10 * smooth(0.5, 0.25, grey), 0.5, 1.1)[..., None]
    colour = colour + (snow - colour) * ice[..., None]
    light = sun[..., None] * SUNLIGHT + (openness(height, cell) * (0.45 + 0.55 * flat))[..., None] * SKYLIGHT
    save_light("far", colour * light)
    print("@@ far: wood", leafy.mean().round(3), "ice", ice.mean().round(3))
    return save_grid("far", FAR, "far_h", 801)


def near():
    u, v, (gu, gv) = places(NEAR)
    cell = float(u[1] - u[0])
    height = raised("near_h", gu, gv)
    picture = photographed("near_c", gu, gv)
    shine, flat = facing(height, cell, 3)
    leafy, ice, grey = coloured(cv2.GaussianBlur(picture, (0, 0), 2.4), height, shine, flat)
    steep = np.sqrt(np.maximum(1 / flat**2 - 1, 0))
    trees = plant(u, v, cell, height, picture, leafy * smooth(1.9, 1.3, steep))
    crests = height.copy()
    place = trees["row"], trees["column"]
    for j in range(-4, 5):
        for i in range(-4, 5):
            r, c = np.clip(place[0] + j, 0, SIZE - 1), np.clip(place[1] + i, 0, SIZE - 1)
            away = math.hypot(i, j) * cell / (0.115 * trees["tall"])
            np.maximum.at(crests, (r, c), np.where(away < 1.15, height[place] + trees["tall"] * np.clip(1.04 - 0.86 * away, 0, 1), -1e9).astype(np.float32))
    sun = clearance(crests, height + 0.6, cell, 5000) * shine
    tops = clearance(crests, height + 0.0, cell, 5000)
    shaded_by_land = clearance(height, height + 14, cell, 5000)
    covered = cv2.GaussianBlur((crests - height > 3).astype(np.float32), (0, 0), 2.5)
    floor_ = np.array((0.030, 0.036, 0.017), np.float32) * np.clip(1 + 0.35 * grain(SIZE, 1.0, 5), 0.3, 2)[..., None]
    soft = cv2.GaussianBlur(picture, (0, 0), 1.2)
    green = smooth(0.98, 1.30, soft[..., 1] / np.maximum(soft[..., 0], 2e-3))[..., None]
    tone = np.clip(grey * 1.25 / (0.45 + 0.75 * np.clip(grey / 0.12, 0.25, 1)), 0.02, 1)
    bare = (tone / (1 + tone * 1.3))[..., None] * (np.array((1.08, 0.99, 0.86), np.float32) * (1 - green) + np.array((0.62, 0.86, 0.26), np.float32) * green)
    colour = bare + (floor_ - bare) * np.clip(leafy * 0.75 + covered * 0.6, 0, 1)[..., None]
    bar, water = braids(grey, height, ice)
    pebbles = np.clip(grey * 0.55, 0.10, 0.24)[..., None] * np.array((1.06, 1.0, 0.92), np.float32)
    colour = colour + (pebbles - colour) * bar[..., None]
    cv2.imwrite(str(OUT / "water.webp"), (water * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 80])
    colour = colour + (np.array((0.80, 0.85, 0.90), np.float32) - colour) * ice[..., None]
    light = sun[..., None] * SUNLIGHT + (openness(height, cell) * (0.45 + 0.55 * flat) * (1 - 0.62 * covered))[..., None] * SKYLIGHT
    save_light("near", colour * light)
    lit = shaded_by_land[place] * (0.45 + 0.55 * tops[place]) * smooth(0.02, 0.25, shine[place])
    rows = np.zeros(len(trees["tall"]), dtype=[("u", "<u2"), ("v", "<u2"), ("z", "<u2"), ("tall", "u1"), ("kind", "u1"), ("sun", "u1"), ("tint", "u1", 3)])
    low, high = float(height.min()), float(height.max())
    rows["u"] = (trees["u"] - NEAR["u"][0]) / (NEAR["u"][1] - NEAR["u"][0]) * 65535
    rows["v"] = (trees["v"] - NEAR["v"][0]) / (NEAR["v"][1] - NEAR["v"][0]) * 65535
    rows["z"] = (height[place] - low) / (high - low) * 65535
    rows["tall"], rows["kind"], rows["sun"], rows["tint"] = np.clip(trees["tall"] * 4, 0, 255), trees["kind"], lit * 255, trees["tint"]
    order = np.lexsort((np.floor(trees["u"] / 500), np.floor(trees["v"] / 500)))
    rows[order].tofile(OUT / "trees.bin")
    print("@@ near: wood", leafy.mean().round(3), "trees", len(rows), "in the sun", lit.mean().round(3), "low", low, "high", high)
    return save_grid("near", NEAR, "near_h", 701) | {"trees": len(rows), "tree_low": low, "tree_high": high}


def braids(grey, height, ice):
    """The gravel of the river's bed, and streams parting and meeting along it."""
    bar = ((cv2.GaussianBlur(grey, (0, 0), 9) > 0.12) & (height < 230) & (ice < 0.5)).astype(np.uint8)
    pieces, names, sizes, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(bar, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)))
    bed = (names == 1 + sizes[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    _, sides = cv2.connectedComponents(1 - bed)
    left = cv2.distanceTransform((sides != sides[0, SIZE // 2]).astype(np.uint8), cv2.DIST_L2, 5)
    right = cv2.distanceTransform((sides != sides[-1, SIZE // 2]).astype(np.uint8), cv2.DIST_L2, 5)
    wide = left + right
    across = left / np.maximum(wide, 1)
    water = np.zeros_like(grey)
    for seed, blur, swing, width in ((31, 55, 0.17, 2.7), (32, 38, 0.24, 1.3), (33, 30, 0.28, 0.8)):
        bends = cv2.GaussianBlur(np.random.default_rng(seed).random((1, SIZE), np.float32), (0, 0), blur)
        course = np.clip(0.5 + swing * (bends - bends.mean()) / bends.std(), 0.12, 0.88)
        broad = width * np.clip(1 + 0.35 * grain(SIZE, 20, seed + 10), 0.45, 1.7)
        water = np.maximum(water, smooth(broad + 1.2, broad - 1.2, np.abs(across - course) * wide))
    bed = cv2.GaussianBlur(bed.astype(np.float32), (0, 0), 2)
    return bed, water * smooth(0.5, 0.9, bed)


def plant(u, v, cell, height, picture, leafy):
    """A tree for every patch the photograph shows as wooded: tall on the valley floor, stunted near the tree line."""
    rng = np.random.default_rng(106)
    gap = 9.6
    count = int((NEAR["u"][1] - NEAR["u"][0]) / gap)
    a, b = np.meshgrid(np.arange(count), np.arange(count))
    a, b = (a.ravel() + rng.random(count * count)) / count, (b.ravel() + rng.random(count * count)) / count
    column, row = (a * (SIZE - 1)).astype(int), (b * (SIZE - 1)).astype(int)
    wild = grain(SIZE, 14, 7)[row, column]
    keep = leafy[row, column] > rng.uniform(0.25, 0.8, len(a))
    keep &= (row > 5) & (row < SIZE - 6) & (column > 5) & (column < SIZE - 6)
    felled = np.zeros(len(a), bool)
    for side, (halt, _) in HALTS.items():
        inland = (v[row] - halt) * (1 if side == "left" else -1)
        felled |= (u[column] > -30) & (u[column] < 22) & (inland > -60) & (inland < 48)
    keep &= ~felled
    a, b, column, row, wild = (x[keep] for x in (a, b, column, row, wild))
    high = height[row, column] / STRETCH + RIVER
    tall = (44 - 27 * smooth(950, 1650, high)) * np.clip(rng.normal(1, 0.2, len(a)) + 0.09 * wild, 0.42, 1.5)
    soft = cv2.GaussianBlur(picture, (0, 0), 3.5)[row, column]
    tone = soft / np.maximum((soft @ LUMA)[:, None], 1e-3)
    tone = tone / np.median(tone, 0)
    bright = np.clip((soft @ LUMA) / 0.03, 0.55, 1.7) ** 0.45
    tone = np.clip(tone, (0.78, 0.86, 0.8), (1.22, 1.16, 1.25))
    tint = np.clip(tone**0.7 * (bright * rng.uniform(0.8, 1.2, len(a)))[:, None] * 110, 0, 255).astype(np.uint8)
    kind = rng.choice(8, len(a), p=[0.21, 0.19, 0.17, 0.22, 0.07, 0.07, 0.05, 0.02])
    return {"u": u[column], "v": v[row], "row": row, "column": column, "tall": tall, "tint": tint, "kind": kind}


def ground():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "facts.json").write_text(json.dumps({"near": near(), "far": far()}))


if __name__ == "__main__":
    for part in sys.argv[1:]:
        globals()[part]()
