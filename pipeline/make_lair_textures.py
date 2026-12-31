"""The lair's pictures: a map of the world in small lamps with seven places picked out in red, a painting last seen in 1990, and a white coat for the cat."""

import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
WIDE, HIGH, CELL = 3360, 1440, 16
NORTH, SOUTH = 78, -56
TARGETS = {"london": (-0.1, 51.5), "new_york": (-74, 40.7), "moscow": (37.6, 55.7), "tokyo": (139.7, 35.7), "sydney": (151.2, -33.9), "rio": (-43.2, -22.9), "cairo": (31.2, 30.0)}
LAIR = (-152.0, -14.0)


def spot(longitude, latitude):
    return (longitude + 180) / 360 * WIDE, (NORTH - latitude) / (NORTH - SOUTH) * HIGH


def rings(shape):
    return [shape["coordinates"]] if shape["type"] == "Polygon" else shape["coordinates"]


def land():
    mask = Image.new("L", (WIDE, HIGH))
    draw = ImageDraw.Draw(mask)
    for feature in json.loads((ROOT / "assets/land/world.geojson").read_text())["features"]:
        for outer, *holes in rings(feature["geometry"]):
            draw.polygon([spot(*p[:2]) for p in outer], fill=255)
            for hole in holes:
                draw.polygon([spot(*p[:2]) for p in hole], fill=0)
    return np.asarray(mask.resize((WIDE // CELL, HIGH // CELL), Image.BOX)) / 255


def arc(start, end, steps=80):
    (x0, y0), (x1, y1) = start, end
    lift = 0.22 * np.hypot(x1 - x0, y1 - y0)
    return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - lift * 4 * t * (1 - t)) for t in np.linspace(0, 1, steps)]


def embedded(path, index):
    """A picture out of a binary glTF."""
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    head, body = json.loads(data[20 : 20 + length]), data[28 + length :]
    view = head["bufferViews"][head["images"][index]["bufferView"]]
    start = view.get("byteOffset", 0)
    return Image.open(io.BytesIO(body[start : start + view["byteLength"]])).convert("RGB")


def white_coat():
    """Keeps the pink of the nose and ears, and turns everything else to white fur."""
    fur = np.asarray(embedded(ROOT / "assets/cat/cat.glb", 0), float) / 255
    grey = fur.mean(-1, keepdims=True)
    fine = grey - np.asarray(Image.fromarray((grey[..., 0] * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(12)), float)[..., None] / 255
    rng = np.random.default_rng(2)
    hairs = Image.fromarray((rng.random(grey.shape[:2]) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.1))
    hairs = (np.asarray(hairs, float)[..., None] / 255 - 0.5) * 0.5
    coat = np.clip(0.86 + 0.55 * fine + hairs, 0, 1) * np.array([1.0, 0.975, 0.94])
    Image.fromarray((np.clip(coat, 0, 1) * 255).astype("uint8")).save(ROOT / "assets/generated/whitecat.jpg", quality=94)


def main():
    white_coat()
    Image.open(ROOT / "assets/lair/storm.jpg").convert("RGB").save(ROOT / "assets/generated/stormpainting.jpg", quality=94)
    lit, red = Image.new("L", (WIDE, HIGH)), Image.new("L", (WIDE, HIGH))
    dots, marks = ImageDraw.Draw(lit), ImageDraw.Draw(red)
    for j, row in enumerate(land()):
        for i, share in enumerate(row):
            if share > 0.4:
                x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                dots.ellipse((x - 4.6, y - 4.6, x + 4.6, y + 4.6), fill=int(150 + 90 * share))
    for longitude in range(-150, 180, 30):
        dots.line([spot(longitude, NORTH), spot(longitude, SOUTH)], fill=26, width=2)
    for latitude in range(-30, 78, 30):
        dots.line([spot(-180, latitude), spot(180, latitude)], fill=26, width=2)
    home = spot(*LAIR)
    for place in TARGETS.values():
        x, y = spot(*place)
        marks.line(arc(home, (x, y)), fill=150, width=4, joint="curve")
        marks.ellipse((x - 11, y - 11, x + 11, y + 11), fill=255)
        for r in (24, 40):
            marks.ellipse((x - r, y - r, x + r, y + r), outline=235, width=4)
    marks.polygon([(home[0], home[1] - 24), (home[0] + 22, home[1] + 16), (home[0] - 22, home[1] + 16)], fill=255)
    glow = lambda layer: np.asarray(layer, float) / 255 + 0.55 * np.asarray(layer.filter(ImageFilter.GaussianBlur(9)), float) / 255
    amber, scarlet = glow(lit)[..., None], glow(red)[..., None]
    picture = np.array([0.012, 0.014, 0.016]) + amber * np.array([0.80, 0.46, 0.17]) * (1 - np.clip(scarlet, 0, 1)) + scarlet * np.array([1.0, 0.06, 0.035])
    out = ROOT / "assets/generated"
    Image.fromarray((np.clip(picture, 0, 1) * 255).astype("uint8")).save(out / "lairmap.jpg", quality=93)


main()
