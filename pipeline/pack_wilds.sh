#!/bin/bash
# Shrink the scanned rock and forest floor the train's valley is dressed in. Run after make_wilds.py.
cd "$(dirname "$0")/.."
uv run --no-project --with pillow python - <<'PY'
from PIL import Image
for scan, name in (("rock_boulder_dry", "rock"), ("forest_ground_06", "floor"), ("forest_leaves_02", "litter")):
    Image.open(f"assets/textures/{scan}_diff.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS).save(f"public/train/{name}.webp", quality=86)
PY
