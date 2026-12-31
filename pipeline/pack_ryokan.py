# /// script
# dependencies = ["opencv-python-headless", "numpy", "pillow", "scipy"]
# ///
"""Turn the morning sky so its sun stands where the garden's does. Writes build/ryokan_sky.hdr and public/ryokan/sky.webp.

Then lay out the hillside's trees, as hilltrees.py and spruces.py drew them, on public/ryokan/trees.webp: four that flower or redden, four evergreens.
"""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from ryokan_plan import SUN_AT
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

image = cv2.imread(str(ROOT / "assets" / "sky" / "ryokan_morning.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
half = len(image) // 2
sun = np.unravel_index((image[:half] @ LUMA).argmax(), (half, image.shape[1]))
print("@@ the sun stands", round(90 - sun[0] / half * 90, 1), "degrees up")
image = np.roll(image, round(image.shape[1] * (0.5 - SUN_AT / 360)) - sun[1], 1)
grey = (image @ LUMA)[..., None]
image = np.maximum(grey + (image - grey) * 1.15, 0)
image = image / np.percentile(image[: half - 40] @ LUMA, 50) * 0.8
image = image / (1 + (image @ LUMA)[..., None] / 6)
coded = (image[:half] / (1 + image[:half])) ** (1 / 2.2)
target = ROOT / "public" / "ryokan"
target.mkdir(parents=True, exist_ok=True)
cv2.imwrite(str(target / "sky.webp"), (coded[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
image[half:] = np.array((0.20, 0.22, 0.17), np.float32)
cv2.imwrite(str(ROOT / "build" / "ryokan_sky.hdr"), cv2.resize(image, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1])

CELL = 512
spruces = Image.open(ROOT / "public" / "train" / "spruces.webp").convert("RGBA")
sheet = np.zeros((2 * CELL, 4 * CELL, 4), np.uint8)
for k in range(4):
    sheet[:CELL, k * CELL : (k + 1) * CELL] = np.asarray(Image.open(ROOT / "build" / "hilltrees" / f"{k}.png").convert("RGBA").resize((CELL, CELL), Image.LANCZOS))
for k, cell in enumerate((5, 7, 0, 16)):
    column, row = cell % 5, cell // 5
    tree = spruces.crop((600 * column, 1000 * row, 600 * column + 600, 1000 * row + 1000)).resize((round(CELL * 0.6), CELL), Image.LANCZOS)
    left = k * CELL + round(CELL * 0.2)
    sheet[CELL:, left : left + tree.width] = np.asarray(tree)
nearest = ndimage.distance_transform_edt(sheet[..., 3] < 128, return_distances=False, return_indices=True)
sheet[..., :3] = sheet[..., :3][tuple(nearest)]
Image.fromarray(sheet).save(target / "trees.webp", quality=86, exact=True, method=6)
