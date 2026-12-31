"""Finishes what paris_view.py drew: haze over the far roofs, a sky from a real evening made bluer, and pictures small enough to send. Also cuts out the view that the painting in the room is after."""

import math
import os
from pathlib import Path

import numpy as np
import OpenEXR
from PIL import Image
from scipy import ndimage

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "paris"
OUT.mkdir(parents=True, exist_ok=True)
RANGE = 2.5
"""The brightest thing a picture can hold; src/paris.js multiplies by it again."""
TOWER_AT, SKY_AROUND, SKY_LOW = 0.690, 110.0, -6.0
AROUND, LOW, HIGH = 100.0, -13.0, 7.0
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
luma = lambda c: c @ np.array((0.3, 0.6, 0.1), np.float32)


def drawn(name):
    parts = OpenEXR.File(str(ROOT / "build" / f"paris_{name}.exr")).parts
    return {key.split(".")[-1] if key != "ViewLayer.Mist.Z" else "Mist": np.asarray(channel.pixels, np.float32) for part in parts for key, channel in part.channels.items()}


def save(name, colour, alpha=None, quality=90):
    shown = (np.clip(colour / RANGE, 0, 1) ** (1 / 2.2) * 255 + np.random.default_rng(1).uniform(-0.5, 0.5, colour.shape)).clip(0, 255)
    if alpha is not None:
        shown = np.concatenate([shown, np.clip(alpha, 0, 1)[..., None] * 255], -1)
    Image.fromarray(shown.astype(np.uint8)).save(OUT / f"{name}.webp", quality=quality, method=6)
    print(name, colour.shape, (OUT / f"{name}.webp").stat().st_size >> 10, "KB")


def unpremultiplied(picture):
    """Colour under the edges too, so that they do not go dark."""
    colour, alpha = picture[..., :3].copy(), np.clip(picture[..., 3], 0, 1)
    known = alpha > 0.02
    colour[known] /= alpha[known][:, None]
    nearest = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
    return colour[tuple(nearest)], alpha


def sky():
    found = cv2.imread(str(ROOT / "assets" / "sky" / "paris.hdr"), -1)[..., ::-1].astype(np.float32)
    high, wide = found.shape[:2]
    centre = int(TOWER_AT * wide)
    half, base = int(SKY_AROUND / 360 * wide), int((90 - SKY_LOW) / 180 * high)
    found = np.take(found[:base], np.arange(centre - half, centre + half) % wide, 1)
    found /= np.median(luma(found))
    up = np.linspace(90, SKY_LOW, found.shape[0])[:, None]
    away = np.abs(np.linspace(SKY_AROUND, -SKY_AROUND, found.shape[1]))[None]
    grey = luma(found)[..., None]
    hot = smooth(1.0, 1.9, found[..., 0] / np.maximum(found[..., 2], 1e-3))[..., None]
    vivid = np.maximum(grey + (found - grey) * (1.75 - 0.95 * hot), 0.002)
    warm = smooth(0.95, 1.7, vivid[..., 0] / np.maximum(vivid[..., 2], 1e-3))[..., None] * smooth(26, 3, up)[..., None]
    colour = vivid * (np.array((0.105, 0.175, 0.36)) * (1 - warm) + np.array((0.30, 0.235, 0.17)) * warm)
    colour = colour / (1 + 1.15 * luma(colour))[..., None]
    colour *= (0.62 + 0.38 * smooth(75, 12, up))[..., None] * (0.80 + 0.20 * smooth(95, 25, away))[..., None]
    colour = np.where((up < 0.4)[..., None], colour[np.argmin(np.abs(up[:, 0] - 0.4))][None], colour)
    return colour.astype(np.float32)


heaven = sky()


def heaven_at(azimuth, up):
    y = (90 - up) / (90 - SKY_LOW) * (heaven.shape[0] - 1)
    x = (SKY_AROUND - azimuth) / (2 * SKY_AROUND) * (heaven.shape[1] - 1)
    return np.stack([ndimage.map_coordinates(heaven[..., k], [y, x], order=1, mode="nearest") for k in range(3)], -1)


layers = drawn("city")
city, cover = unpremultiplied(layers["Combined"])
high, wide = cover.shape
azimuth = np.linspace(AROUND, -AROUND, wide)[None].repeat(high, 0)
horizon = ndimage.uniform_filter1d(heaven_at(azimuth[:1], np.full((1, wide), 5.0)), wide // 12, axis=1)
horizon = 0.42 * (0.55 * horizon + 0.45 * luma(horizon)[..., None] * np.array((0.80, 0.95, 1.35)))
far = np.clip(layers["Mist"].reshape(high, wide), 0, 1) * 6000
lost = (1 - np.exp(-far / 2600))[..., None]
city = city * np.array((0.42, 0.40, 0.40)) * 0.62
city = city * (1 - lost) + horizon * lost
print("horizon", horizon[0, :: wide // 6].round(2).tolist(), "sky at the tower", heaven_at(np.zeros((1, 5)), np.array([[1.0, 5, 10, 20, 40]])).round(2).tolist())
save("city", city, cover, 88)
save("sky", heaven if heaven.shape[1] <= 4600 else cv2.resize(heaven, (4608, round(heaven.shape[0] * 4608 / heaven.shape[1])), interpolation=cv2.INTER_AREA), quality=92)
gilt, there = unpremultiplied(drawn("tower")["RGBA"])
gilt = gilt / (1 + gilt.max(-1) / 2.0)[..., None] * 1.1
save("tower", gilt, there, 92)

up, side = np.meshgrid(np.linspace(22, -8, 1125), np.linspace(12, -12, 900), indexing="ij")
view = heaven_at(side, up)
FAR_AWAY, TOP, FOOT = 851.4, 330.0 - 22.6, -22.6
z, y = np.tan(np.radians(up)) * FAR_AWAY, np.tan(np.radians(side)) * FAR_AWAY
row, column = (1 - (z + 22.6 + 5) / 340) * there.shape[0], (0.5 - y / (340 * 5 / 12)) * there.shape[1]
pick = lambda image, r, c: np.stack([ndimage.map_coordinates(image[..., k], [r, c], order=1, mode="constant") for k in range(3)], -1) if image.ndim == 3 else ndimage.map_coordinates(image, [r, c], order=1, mode="constant")
view = view + (pick(gilt, row, column) - view) * pick(there, row, column)[..., None]
row, column = (HIGH - up) / (HIGH - LOW) * high, (AROUND - side) / (2 * AROUND) * wide
view = view + (pick(city, row, column) - view) * pick(cover, row, column)[..., None]
Image.fromarray((np.clip(view * 1.25 / (1 + 0.55 * luma(view))[..., None], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(ROOT / "build" / "paris_study.png")
