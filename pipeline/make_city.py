# /// script
# dependencies = ["numpy", "scipy", "opencv-python-headless", "pillow", "openexr"]
# ///
"""Puts the evening's haze over what seoul_view.py drew. Writes public/hanok/seoul.webp, whose light is coded as x/(1+x)."""

from pathlib import Path

import cv2
import numpy as np
import OpenEXR
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent

drawn = OpenEXR.File(str(ROOT / "build" / "seoul_view.exr"), separate_channels=True)
channels = {name: channel for part in drawn.parts for name, channel in part.channels.items()}
pick = lambda *ends: next(np.asarray(c.pixels, np.float32) for name, c in channels.items() if name.endswith(ends))
colour, alpha, far = np.stack([pick(f"Combined.{k}") for k in "RGB"], -1), pick("Combined.A"), pick("Depth.Z", "Depth.V")
high, wide = alpha.shape
far = np.where(alpha > 0.5, np.minimum(far, 40000), 40000)
coded = cv2.imread(str(ROOT / "public" / "hanok" / "sky.webp"))[..., ::-1].astype(np.float32) / 255
heaven = np.clip(coded, 0, 0.995) ** 2.2
heaven = heaven / (1 - heaven) / 4
edge = cv2.resize(heaven[-14:-4].mean(0)[None], (wide, 1), interpolation=cv2.INTER_LINEAR)[0]
edge = ndimage.gaussian_filter1d(edge, wide / 60, axis=0, mode="wrap")
street = ndimage.gaussian_filter(np.minimum(colour, 3) * alpha[..., None], (high / 26, wide / 90, 0), mode=("nearest", "wrap", "nearest"))
clear = np.exp(-far[..., None] / np.array([15000, 13000, 11000], np.float32))
veil = edge[None] * 0.85 + street * 0.55
colour = colour / np.maximum(alpha[..., None], 1e-3)
colour = colour * clear + veil * (1 - clear)
bright = np.maximum(colour - 0.8, 0)
glare = sum(share * cv2.GaussianBlur(np.minimum(bright, 6), (0, 0), wide / 12288 * size) for share, size in ((0.10, 5), (0.05, 16)))
colour = np.maximum(colour + glare * (0.35 + 0.65 * alpha[..., None]), 0)
for j in range(high - 2, -1, -1):
    empty = alpha[j] < 0.02
    colour[j, empty] = colour[j + 1, empty]
lifted = colour * 4
image = np.dstack([(lifted / (1 + lifted)) ** (1 / 2.2), alpha])
Image.fromarray((np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)).save(ROOT / "public" / "hanok" / "seoul.webp", quality=90, exact=True, method=4)
print("@@", wide, high, (ROOT / "public" / "hanok" / "seoul.webp").stat().st_size)
