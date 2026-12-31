"""Pale and dark marble, and the dressed limestone of the turning hall."""

import numpy as np
from make_textures import OUT, SCANS, save, save_normal, tiling_noise
from PIL import Image
from scipy import ndimage

SIZE = 2048


def veins(seed: int, bend: float, sharp: float) -> np.ndarray:
    """Thin winding cracks: where slow noise passes through zero, thicker in some places than others."""
    field = tiling_noise(SIZE, 2.7, seed) + bend * tiling_noise(SIZE, 2.0, seed + 1)
    slope = np.hypot(*np.gradient(field)) + 1e-4
    away = np.abs(field) / slope
    strength = np.clip(0.5 + 0.55 * tiling_noise(SIZE, 1.8, seed + 2), 0, 1)
    return np.exp(-away / (sharp * (0.4 + 1.6 * strength))) * strength


def marble(name: str, ground, vein, seed: int, cloud: float, amount: float) -> None:
    ground, vein = np.array(ground), np.array(vein)
    mist = tiling_noise(SIZE, 1.7, seed + 10)
    lines = np.clip(veins(seed, 0.45, 2.6) + 0.7 * veins(seed + 20, 0.6, 1.4) + 0.35 * veins(seed + 40, 0.3, 14), 0, 1)
    base = ground * (1 + cloud * mist[..., None])
    save(f"{name}_diff.jpg", np.clip(base + (vein - base) * (amount * lines)[..., None], 0, 1))
    save(f"{name}_rough.jpg", np.clip(0.2 + 0.05 * lines + 0.02 * tiling_noise(SIZE, 0.9, seed + 11, 30), 0, 1))
    save_normal(f"{name}_nor.jpg", 0.25 * tiling_noise(SIZE, 1.6, seed + 12), 0.4)


def limestone(name: str, across: int, courses: int) -> None:
    """Blocks sawn square and set tight, with a few pits and shells left in the stone."""
    rng = np.random.default_rng(77)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    tall, wide = SIZE / courses, SIZE / across
    row = np.floor(y / tall).astype(int)
    x = x + (row % 2) * wide / 2
    block = np.floor(x / wide).astype(int) % across
    joint = np.minimum(np.minimum(x % wide, wide - x % wide), np.minimum(y % tall, tall - y % tall))
    edge = np.clip(joint / 5, 0, 1) if across > 1 else np.ones((SIZE, SIZE))
    tint = rng.normal(0, 1, (courses, across))[row, block]
    soft, grain, bed = tiling_noise(SIZE, 1.5, 81), tiling_noise(SIZE, 0.6, 82, 80), ndimage.gaussian_filter(rng.standard_normal((SIZE, SIZE)), (3, 40), mode="wrap") * 16
    pits = np.clip(ndimage.gaussian_filter(rng.random((SIZE, SIZE)) > 0.9994, 2.2, mode="wrap") * 26, 0, 1)
    tone = 0.80 + 0.022 * tint + 0.022 * soft + 0.012 * grain + 0.008 * bed - 0.10 * pits - 0.20 * (1 - edge) ** 1.5
    save(f"{name}_diff.jpg", np.clip(np.stack([tone * 1.0, tone * 0.955, tone * 0.875], -1), 0, 1))
    save(f"{name}_rough.jpg", np.clip(0.72 + 0.04 * soft, 0, 1))
    save_normal(f"{name}_nor.jpg", 5 * edge - 2.5 * pits + 0.5 * soft + 0.16 * grain, 0.7)


def walnut() -> None:
    """Oiled walnut, from the figure of a paler veneer."""
    figure = np.asarray(Image.open(SCANS / "oak_veneer_01_diff.jpg").convert("L").resize((SIZE, SIZE)), float) / 255
    tone = np.clip((figure - figure.mean()) / figure.std() * 0.16 + 0.5, 0, 1)[..., None]
    save("hallwalnut_diff.jpg", (np.array([0.235, 0.135, 0.085]) * (1 - tone) + np.array([0.52, 0.335, 0.215]) * tone))
    for kind in ("nor", "rough"):
        found = next(SCANS.glob(f"oak_veneer_01_{kind}*"))
        Image.open(found).convert("RGB").resize((SIZE, SIZE)).save(OUT / f"hallwalnut_{kind}.jpg", quality=92)


if __name__ == "__main__":
    walnut()
    marble("ivorymarble", (0.86, 0.835, 0.78), (0.47, 0.44, 0.40), 101, 0.035, 0.5)
    marble("jetmarble", (0.058, 0.056, 0.060), (0.62, 0.58, 0.50), 140, 0.25, 0.42)
    marble("greymarble", (0.40, 0.42, 0.44), (0.70, 0.71, 0.71), 170, 0.10, 0.45)
    limestone("ashlar", 3, 6)
    limestone("limestone", 1, 1)
