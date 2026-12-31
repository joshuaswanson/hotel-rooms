# /// script
# dependencies = ["openexr", "numpy", "pillow", "scipy"]
# ///
"""Lay the painted trees out on one sheet: colour with cover, and the direction each needle faces."""

import math

import numpy as np
import OpenEXR
from PIL import Image
from scipy import ndimage

from pack_jungle import ROOT, encode

SOURCE, TARGET = ROOT / "build" / "spruces", ROOT / "public" / "train"
KINDS, SIDES, WIDE, HIGH = 5, 4, 600, 1000
COLUMNS = 5


def spread(pixels, cover):
    """Carry colour out past the needles so nothing dark bleeds in when the picture shrinks."""
    nearest = ndimage.distance_transform_edt(cover < 0.5, return_distances=False, return_indices=True)
    return pixels[tuple(nearest)]


rows = math.ceil(KINDS * SIDES / COLUMNS)
colour = np.zeros((rows * HIGH, COLUMNS * WIDE, 4), np.float32)
facing = np.zeros((rows * HIGH, COLUMNS * WIDE, 3), np.float32)
for kind in range(KINDS):
    for side in range(SIDES):
        channels = {}
        for part in OpenEXR.File(str(SOURCE / f"{kind}_{side}.exr"), separate_channels=True).parts:
            channels.update({name.split(".", 1)[-1]: channel.pixels for name, channel in part.channels.items()})
        seen = np.stack([channels[f"Combined.{c}"] for c in "RGBA"], -1).astype(np.float32)
        normal = np.stack([channels[f"Normal.{c}"] for c in "XYZ"], -1).astype(np.float32)
        cover = np.clip(seen[..., 3], 0, 1)
        straight = seen[..., :3] / np.maximum(cover, 1e-3)[..., None]
        turn = side / SIDES * math.tau
        normal = normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-4)
        right = normal[..., 0] * math.cos(turn) + normal[..., 1] * math.sin(turn)
        out = normal[..., 0] * math.sin(turn) - normal[..., 1] * math.cos(turn)
        seenwards = np.stack([right, normal[..., 2], np.abs(out)], -1)
        slot = kind * SIDES + side
        place = (slice(slot // COLUMNS * HIGH, (slot // COLUMNS + 1) * HIGH), slice(slot % COLUMNS * WIDE, (slot % COLUMNS + 1) * WIDE))
        colour[place] = np.dstack([encode(spread(straight, cover)), cover])
        facing[place] = spread(seenwards, cover) * 0.5 + 0.5
Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8)).save(TARGET / "spruces.webp", quality=88, exact=True, method=6)
Image.fromarray((np.clip(facing, 0, 1) * 255).astype(np.uint8)).resize((COLUMNS * WIDE // 2, rows * HIGH // 2)).save(TARGET / "spruces_nor.webp", quality=88, method=6)
