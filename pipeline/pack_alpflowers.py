"""Lay the twelve plants out on one sheet, their colours carried out past their edges."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
SIZE = 512
sheet = np.zeros((3 * SIZE, 4 * SIZE, 4), np.uint8)
for index in range(12):
    cell = np.asarray(Image.open(ROOT / "build" / "chalet" / f"plant{index:02d}.png").convert("RGBA")).copy()
    nearest = ndimage.distance_transform_edt(cell[..., 3] < 128, return_distances=False, return_indices=True)
    cell[..., :3] = cell[..., :3][tuple(nearest)]
    cell[:3, :, 3] = cell[:, :3, 3] = cell[:, -3:, 3] = 0
    sheet[index // 4 * SIZE : (index // 4 + 1) * SIZE, index % 4 * SIZE : (index % 4 + 1) * SIZE] = cell
Image.fromarray(sheet).save(ROOT / "public" / "chalet" / "flowers.webp", quality=90, exact=True, method=6)
flat = Image.new("RGB", (4 * SIZE, 3 * SIZE), (110, 150, 90))
flat.paste(Image.fromarray(sheet), (0, 0), Image.fromarray(sheet[..., 3]))
flat.resize((1400, 1050)).save("/tmp/ph/flowers.jpg")
