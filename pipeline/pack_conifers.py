# /// script
# dependencies = ["openexr", "numpy", "pillow", "scipy"]
# ///
"""One sheet of conifers: a column for each, a row for each height they are looked at from, and which way every needle faces."""

import math

import numpy as np
import OpenEXR
from pack_jungle import ROOT, encode
from PIL import Image
from scipy import ndimage

SOURCE, TARGET = ROOT / "build" / "conifers", ROOT / "public" / "ropeway"
KINDS, RISES, WIDE, HIGH = 8, (0, 22, 45, 67, 90), 256, 512


def spread(pixels, cover):
    """Carry colour out past the needles so nothing dark bleeds in when the picture shrinks."""
    nearest = ndimage.distance_transform_edt(cover < 0.5, return_distances=False, return_indices=True)
    return pixels[tuple(nearest)]


colour = np.zeros((len(RISES) * HIGH, KINDS * WIDE, 4), np.float32)
facing = np.zeros((len(RISES) * HIGH, KINDS * WIDE, 3), np.float32)
for kind in range(KINDS):
    for step, rise in enumerate(RISES):
        channels = {}
        for part in OpenEXR.File(str(SOURCE / f"{kind}_{step}.exr"), separate_channels=True).parts:
            channels.update({name.split(".", 1)[-1]: channel.pixels for name, channel in part.channels.items()})
        seen = np.stack([channels[f"Combined.{c}"] for c in "RGBA"], -1).astype(np.float32)
        normal = np.stack([channels[f"Normal.{c}"] for c in "XYZ"], -1).astype(np.float32)
        cover = np.clip(seen[..., 3], 0, 1)
        straight = seen[..., :3] / np.maximum(cover, 1e-3)[..., None]
        normal = normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-4)
        c, s = math.cos(math.radians(rise)), math.sin(math.radians(rise))
        up, toward = normal[..., 1] * s + normal[..., 2] * c, normal[..., 2] * s - normal[..., 1] * c
        place = (slice(step * HIGH, (step + 1) * HIGH), slice(kind * WIDE, (kind + 1) * WIDE))
        colour[place] = np.dstack([encode(spread(straight, cover)), cover])
        facing[place] = spread(np.stack([normal[..., 0], up, np.abs(toward)], -1), cover) * 0.5 + 0.5
Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8)).save(TARGET / "conifers.webp", quality=88, exact=True, method=6)
Image.fromarray((np.clip(facing, 0, 1) * 255).astype(np.uint8)).resize((KINDS * WIDE // 2, len(RISES) * HIGH // 2)).save(TARGET / "conifers_nor.webp", quality=88, method=6)
