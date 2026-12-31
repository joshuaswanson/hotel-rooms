"""Compress the kitchen panorama and the cat's portraits into public/kitchen."""

import json
import sys
from pathlib import Path

import numpy as np
import OpenEXR
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SOURCE, OUT = ROOT / "build", ROOT / "public" / "kitchen"
RELIEF = 256
FAR = 9.0


def read(path):
    channels = {}
    for part in OpenEXR.File(str(path), separate_channels=True).parts:
        channels.update({name.split(".", 1)[-1]: channel.pixels for name, channel in part.channels.items()})
    colour = np.stack([channels[f"Combined.{k}"] for k in "RGBA"], -1).astype(np.float32)
    depth = next(pixels for name, pixels in channels.items() if name.startswith("Depth"))
    return colour, depth


def fold(light):
    """Brightness without a ceiling squeezed into 0..1; the shader undoes it with x / (1 - x)."""
    light = np.maximum(light, 0)
    squeezed = light / (1 + light)
    return np.where(squeezed < 0.0031308, squeezed * 12.92, 1.055 * np.maximum(squeezed, 1e-9) ** (1 / 2.4) - 0.055)


def to_image(pixels):
    return Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8))


def portrait(colour):
    alpha = np.clip(colour[..., 3:], 0, 1)
    solid = np.where(alpha > 0.004, colour[..., :3] / np.maximum(alpha, 0.004), 0)
    return np.concatenate([fold(solid), alpha], -1)


def crop(pixels, border):
    size = len(pixels)
    x0, y0, x1, y1 = (int(edge * size) for edge in border)
    return pixels[size - y1 : size - y0, x0:x1]


def region(name, border, full):
    """Blender saves a cropped render at the size of its border."""
    colour, _ = read(SOURCE / "cat" / f"{name}.exr")
    wanted = crop(full, border).shape[:2]
    assert colour.shape[:2] == wanted, (name, colour.shape, wanted)
    return colour


def kitchen():
    colour, _ = read(SOURCE / "kitchen" / "view.exr")
    lifted = np.maximum(colour[..., :3], 0) ** 0.82 * 1.9
    to_image(fold(lifted)).save(OUT / "view.webp", quality=88, method=6)


def cat():
    poses = json.loads((SOURCE / "cat" / "poses.json").read_text())
    base, depth = read(SOURCE / "cat" / "base.exr")
    to_image(portrait(base)).save(OUT / "cat.webp", quality=92, method=6, exact=False)
    regions = poses["regions"]
    blinks = [region(name, regions[name], base) for name in ("blink1", "blink2", "blink3")]
    to_image(portrait(np.concatenate(blinks))).save(OUT / "cat_blink.webp", quality=92, method=6)
    eyes = [crop(read(SOURCE / "cat" / "base_eyes.exr")[0], regions["blink1"])]
    eyes += [region(f"{name}_eyes", regions[name], base) for name in ("blink1", "blink2", "blink3")]
    chart = np.concatenate(eyes)[..., :3]
    chart[..., :2] = np.where(chart[..., 2:] > 0.02, chart[..., :2] / np.maximum(chart[..., 2:], 0.02), 0.5)
    to_image(chart).save(OUT / "cat_eyes.webp", lossless=True, method=6)
    ears = [region(name, regions[name], base) for name in ("left1", "left2", "right1", "right2")]
    to_image(portrait(np.concatenate(ears))).save(OUT / "cat_ears.webp", quality=92, method=6)

    solid = (base[..., 3] > 0.9) & (depth < FAR)
    step = len(base) // RELIEF
    near, weight = np.where(solid, depth, 0), solid.astype(np.float32)
    small = lambda a: a.reshape(RELIEF, step, RELIEF, step).mean((1, 3))
    near, weight = small(near), small(weight)
    filled = weight > 0.02
    low, high = (float(v) for v in np.percentile((near / np.maximum(weight, 1e-6))[filled], (0.2, 99.8)))
    for _ in range(400):
        spread = lambda a: (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4
        empty = weight < 0.02
        near[empty], weight[empty] = spread(near)[empty], spread(weight)[empty]
    relief = near / np.maximum(weight, 1e-6)
    relief = np.where(weight > 1e-5, relief, high)
    grey = to_image((relief - low) / (high - low)).filter(ImageFilter.GaussianBlur(1.6))
    grey.save(OUT / "cat_relief.png")
    shadow = to_image(np.repeat(small(base[..., 3])[..., None], 3, -1))
    shadow.save(OUT / "cat_shadow.png")
    (OUT / "cat.json").write_text(json.dumps({**poses, "regions": {name: [int(edge * len(base)) / len(base) for edge in border] for name, border in regions.items()}, "near": low, "far": high}))
    print("@@ cat depth", round(low, 2), round(high, 2))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ["kitchen", "cat"]:
        {"kitchen": kitchen, "cat": cat}[name]()
