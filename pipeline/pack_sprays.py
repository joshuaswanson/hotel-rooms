# /// script
# dependencies = ["openexr", "numpy", "pillow", "scipy"]
# ///
"""Lay the painted sprays out on one sheet: colour with cover, and the direction each petal or leaf faces."""

import numpy as np
import OpenEXR
from PIL import Image
from scipy import ndimage

from pack_jungle import ROOT, encode

SOURCE, TARGET = ROOT / "build" / "sprays", ROOT / "public" / "ryokan"
KINDS, SIZE, COLUMNS, ROWS = 10, 640, 4, 3
CELL = 512


def spread(pixels, cover):
    nearest = ndimage.distance_transform_edt(cover < 0.5, return_distances=False, return_indices=True)
    return pixels[tuple(nearest)]


def shrink(pixels):
    return np.stack([np.asarray(Image.fromarray(pixels[..., k].astype(np.float32)).resize((CELL, CELL), Image.LANCZOS)) for k in range(pixels.shape[-1])], -1)


colour = np.zeros((ROWS * CELL, COLUMNS * CELL, 4), np.float32)
facing = np.zeros((ROWS * CELL, COLUMNS * CELL, 3), np.float32)
for kind in range(KINDS):
    channels = {}
    for part in OpenEXR.File(str(SOURCE / f"{kind}.exr"), separate_channels=True).parts:
        channels.update({name.split(".", 1)[-1]: channel.pixels for name, channel in part.channels.items()})
    seen = np.stack([channels[f"Combined.{c}"] for c in "RGBA"], -1).astype(np.float32)
    normal = np.stack([channels[f"Normal.{c}"] for c in "XYZ"], -1).astype(np.float32)
    cover = np.clip(seen[..., 3], 0, 1)
    straight = seen[..., :3] / np.maximum(cover, 1e-3)[..., None]
    normal = normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-4)
    towards = np.stack([normal[..., 0], normal[..., 2], np.abs(normal[..., 1])], -1)
    place = (slice(kind // COLUMNS * CELL, (kind // COLUMNS + 1) * CELL), slice(kind % COLUMNS * CELL, (kind % COLUMNS + 1) * CELL))
    colour[place] = shrink(np.dstack([encode(spread(straight, cover)), cover]))
    facing[place] = shrink(spread(towards, cover) * 0.5 + 0.5)
TARGET.mkdir(parents=True, exist_ok=True)
sheet = Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8))
sheet.save(TARGET / "sprays.webp", quality=88, exact=True, method=6)
sheet.save(ROOT / "assets" / "generated" / "sprays.png")
Image.fromarray((np.clip(facing, 0, 1) * 255).astype(np.uint8)).resize((COLUMNS * CELL // 2, ROWS * CELL // 2)).save(TARGET / "sprays_nor.webp", quality=88, method=6)
ground = Image.new("RGB", sheet.size, (70, 90, 110))
ground.paste(sheet, mask=sheet.getchannel("A"))
ground.save("/tmp/ph/crop.jpg")
