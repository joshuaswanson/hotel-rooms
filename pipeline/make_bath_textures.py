"""Towelling in undyed cotton and fern green, and copper beaten with a round hammer, for the bathroom in the treetops."""

import numpy as np
from make_textures import OUT, rgb, save, save_normal
from PIL import Image
from scipy.spatial import cKDTree

SOURCES = OUT.parent / "textures"
RNG = np.random.default_rng(101)


def dyed(name, cloth, colour, contrast):
    tone = np.asarray(Image.open(SOURCES / f"{cloth}_diff.jpg").convert("L")).astype(float)
    tone = 1 + (tone / tone.mean() - 1) * contrast
    save(f"{name}_diff.jpg", np.clip(rgb(colour) * tone[..., None], 0, 1))
    for channel in ("nor", "rough"):
        (OUT / f"{name}_{channel}.jpg").write_bytes((SOURCES / f"{cloth}_{channel}.jpg").read_bytes())


def beaten(size=1024, across=17):
    """Every blow leaves a shallow bowl, and the lowest bowl at any point is the one that shows."""
    row, column = np.mgrid[0:across, 0:across]
    blows = (np.stack([row + 0.5 * (column % 2), column], -1).reshape(-1, 2) + RNG.uniform(-0.30, 0.30, (across * across, 2))) / across % 1
    place = np.stack(np.mgrid[0:size, 0:size], -1).reshape(-1, 2) / size
    far, which = cKDTree(blows, boxsize=1).query(place, k=3)
    bowls = (far * across) ** 2 + RNG.uniform(0, 0.10, len(blows))[which]
    height = -np.log(np.exp(-14 * bowls).sum(-1)).reshape(size, size) / 14
    save_normal("beatencopper_nor.jpg", height, 5)
    age = np.clip(height / height.max(), 0, 1)
    save("beatencopper_diff.jpg", np.clip(rgb("#f0b89c") * (1.04 - 0.30 * age[..., None]) + RNG.normal(0, 0.006, (size, size, 1)), 0, 1))
    save("beatencopper_rough.jpg", np.repeat((0.20 + 0.16 * age)[..., None], 3, -1))


if __name__ == "__main__":
    dyed("cottontowel", "terry_cloth", "#e6ddca", 0.7)
    dyed("ferntowel", "terry_cloth", "#7d9070", 0.8)
    dyed("cottonwaffle", "waffle_pique_cotton", "#e4dbc8", 0.8)
    beaten()
