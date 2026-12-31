# /// script
# dependencies = ["openexr", "numpy", "pillow"]
# ///
"""Turn the painted winter layers into premultiplied WebP: moonlit colour, and depth with lamplight."""

import json

import numpy as np
from pack_jungle import ROOT, encode, load, save

SOURCE, TARGET = ROOT / "build" / "winter", ROOT / "public" / "winter"
REACH = [(8, 24), (17, 60), (41, 170)]
TARGET.mkdir(parents=True, exist_ok=True)
details = []
for index, (near, far) in enumerate(REACH):
    night, depth = load(SOURCE / f"{index}_night.exr")
    alpha = np.clip(night[..., 3], 0, 1)
    gain = 0.85 / np.percentile(night[alpha > 0.5][:, :3].max(-1), 99.5)
    save(np.dstack([encode(night[..., :3] * gain), alpha]), TARGET / f"{index}.webp", 86, exact=True)
    half, cover = depth[::2, ::2], alpha[::2, ::2]
    lamp_path = SOURCE / f"{index}_lamp.exr"
    lamp = load(lamp_path)[0][..., :3].mean(-1) if lamp_path.exists() else np.zeros_like(half)
    rows, columns = min(half.shape[0], lamp.shape[0]), min(half.shape[1], lamp.shape[1])
    half, cover, lamp = half[:rows, :columns], cover[:rows, :columns], lamp[:rows, :columns]
    lamp_gain = 0.9 / max(np.percentile(lamp, 99.95), 1e-4) if lamp.any() else 0
    save(np.dstack([np.zeros_like(half), encode(np.clip((half - near) / (far - near), 0, 1) * cover), encode(lamp * lamp_gain)]), TARGET / f"{index}_fx.webp", 86)
    details.append({"near": near, "far": far})
(TARGET / "layers.json").write_text(json.dumps(details))
