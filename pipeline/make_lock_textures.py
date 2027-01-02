"""Brushed steel and the dark glass of the card readers on the room doors."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

from make_textures import OUT, save, save_normal, tiling_noise


def satin(size: int = 1024) -> None:
    rng = np.random.default_rng(4)
    grain = ndimage.gaussian_filter(rng.standard_normal((size, size)), (90, 0.55), mode="wrap")
    fine = ndimage.gaussian_filter(rng.standard_normal((size, size)), (26, 0.5), mode="wrap")
    lines = grain / grain.std() + 0.6 * fine / fine.std()
    handled = tiling_noise(size, 1.7, 8)
    handled = handled / np.abs(handled).max()
    save("satin_diff.jpg", np.clip(0.62 + 0.012 * lines + 0.012 * handled, 0, 1)[..., None] * np.array([1.0, 0.985, 0.955]))
    save("satin_rough.jpg", np.clip(0.27 + 0.035 * lines + 0.06 * handled, 0.12, 0.6))
    save_normal("satin_nor.jpg", lines * 0.05, 0.9)


def reader(width: int = 512, height: int = 1024) -> None:
    factor = 3
    art = Image.new("L", (width * factor, height * factor), 0)
    pen = ImageDraw.Draw(art)
    middle, low = width * factor // 2, int(height * factor * 0.66)
    for k, radius in enumerate((62, 112, 162)):
        reach = radius * factor
        pen.arc((middle - reach, low - reach, middle + reach, low + reach), 228, 312, fill=255, width=17 * factor)
    pen.ellipse((middle - 17 * factor, low - 30 * factor, middle + 17 * factor, low + 4 * factor), fill=255)
    pen.rounded_rectangle((middle - 92 * factor, low + 60 * factor, middle + 92 * factor, low + 172 * factor), 15 * factor, outline=255, width=9 * factor)
    pen.rectangle((middle - 90 * factor, low + 88 * factor, middle + 90 * factor, low + 108 * factor), fill=255)
    mark = np.asarray(art.resize((width, height), Image.LANCZOS), float) / 255
    square = lambda array: ndimage.zoom(array, (1, 2), order=1)
    rng = np.random.default_rng(9)
    smudges = np.zeros((1024, 1024))
    for _ in range(26):
        x, y, angle = rng.uniform(250, 780), rng.uniform(420, 940), rng.uniform(-0.6, 0.6)
        v, u = np.mgrid[0:1024, 0:1024]
        a, b = (u - x) / 2 * np.cos(angle) + (v - y) * np.sin(angle), -(u - x) / 2 * np.sin(angle) + (v - y) * np.cos(angle)
        inside = np.clip(1.2 - (a / 44) ** 2 - (b / 62) ** 2, 0, 1)
        smudges = np.maximum(smudges, inside * (0.55 + 0.45 * np.sin(np.hypot(a, b * 0.8 - 20) * 1.3)) * rng.uniform(0.2, 1))
    wiped = np.clip(tiling_noise(1024, 1.5, 3) * 0.25 + 0.2, 0, 1)
    save("reader_diff.jpg", (0.055 + 0.42 * square(mark))[..., None] * np.array([1.0, 1.0, 1.02]))
    save("reader_rough.jpg", np.clip(0.07 + 0.05 * wiped + 0.16 * smudges + 0.2 * square(mark), 0, 1))
    save_normal("reader_nor.jpg", ndimage.gaussian_filter(square(mark), 1.5) * 0.2, 1)


if __name__ == "__main__":
    satin()
    reader()
