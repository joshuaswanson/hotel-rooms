"""Give every texel of a baked map a value, so faces smaller than a texel borrow light from their neighbours."""

import numpy as np


def fill(colour: np.ndarray, covered: np.ndarray) -> np.ndarray:
    size = len(colour)
    if size < 4 or size % 2 or covered.all():
        return np.where(covered[..., None], colour, colour[covered].mean(0) if covered.any() else 0)
    weight = covered.astype(np.float32)
    blocks = lambda a: a.reshape(size // 2, 2, size // 2, 2, *a.shape[2:]).sum((1, 3))
    total, count = blocks(colour * weight[..., None]), blocks(weight)
    coarse = fill(total / np.maximum(count, 1)[..., None], count > 0)
    return np.where(covered[..., None], colour, coarse.repeat(2, 0).repeat(2, 1))
