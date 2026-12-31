# /// script
# dependencies = ["openexr", "numpy", "pillow"]
# ///
"""Turn the painted jungle layers into premultiplied WebP: dusk colour, and lightning / depth / lamplight."""

import json
from pathlib import Path

import numpy as np
import OpenEXR
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE, TARGET = ROOT / "build" / "jungle", ROOT / "public" / "jungle"
Image.MAX_IMAGE_PIXELS = None
REACH = [(7, 40), (30, 100), (85, 250), (215, 1050)]


def load(path):
    channels = {}
    for part in OpenEXR.File(str(path), separate_channels=True).parts:
        channels.update({name.split(".", 1)[-1]: channel.pixels for name, channel in part.channels.items()})
    colour = np.stack([channels[f"Combined.{c}"] for c in "RGBA"], -1).astype(np.float32)
    depth = next(v for k, v in channels.items() if k.startswith(("Depth", "Z"))).astype(np.float32)
    return colour, depth


def encode(linear):
    linear = np.clip(linear, 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def save(array, path, quality, **options):
    Image.fromarray((np.clip(array, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=quality, method=4, **options)
    print("@@", path.name, array.shape[1], "x", array.shape[0], path.stat().st_size // 1024, "KB")


def radiance(path):
    """Decode a run-length encoded Radiance .hdr file."""
    data = path.read_bytes()
    start = data.index(b"\n\n") + 2
    end = data.index(b"\n", start)
    size = data[start:end].split()
    height, width = int(size[1]), int(size[3])
    raw = np.frombuffer(data, np.uint8)
    cursor, rows = end + 1, np.empty((height, 4, width), np.uint8)
    for row in rows:
        cursor += 4
        for channel in row:
            filled = 0
            while filled < width:
                count = int(raw[cursor])
                if count > 128:
                    channel[filled : filled + count - 128] = raw[cursor + 1]
                    filled, cursor = filled + count - 128, cursor + 2
                else:
                    channel[filled : filled + count] = raw[cursor + 1 : cursor + 1 + count]
                    filled, cursor = filled + count, cursor + 1 + count
    exponent = np.ldexp(1.0, rows[:, 3].astype(int) - 136)
    return (rows[:, :3] * exponent[:, None]).transpose(0, 2, 1).astype(np.float32)


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    sky = radiance(ROOT / "assets" / "sky" / "storm.hdr")
    save(encode(sky * 0.9 / np.percentile(sky[: len(sky) // 2].max(-1), 99.5)), TARGET / "sky.webp", 90)
    details = {}
    for index in range(4):
        if not (SOURCE / f"{index}_dusk.exr").exists():
            continue
        dusk, depth = load(SOURCE / f"{index}_dusk.exr")
        alpha = np.clip(dusk[..., 3], 0, 1)
        solid = alpha > 0.5
        gain = 0.8 / np.percentile(dusk[solid][:, :3].max(-1), 99.3)
        save(np.dstack([encode(dusk[..., :3] * gain), alpha]), TARGET / f"{index}.webp", 88, exact=True)
        storm, _ = load(SOURCE / f"{index}_storm.exr")
        flash = storm[..., :3].mean(-1)
        flash_gain = 0.9 / np.percentile(flash[storm[..., 3] > 0.5], 99.5)
        near, far = REACH[index]
        half = depth[::2, ::2][: flash.shape[0], : flash.shape[1]]
        span = np.clip((half - near) / (far - near), 0, 1) * alpha[::2, ::2][: flash.shape[0], : flash.shape[1]]
        lamp_path = SOURCE / f"{index}_lamp.exr"
        lamp = load(lamp_path)[0][..., :3].mean(-1) if lamp_path.exists() else np.zeros_like(flash)
        lamp_gain = 0.9 / max(np.percentile(lamp, 99.9), 1e-4)
        save(np.dstack([encode(flash * flash_gain), span, encode(lamp * lamp_gain)]), TARGET / f"{index}_fx.webp", 88)
        details[index] = {"gain": float(gain), "flash": float(flash_gain), "lamp": float(lamp_gain), "near": float(near), "far": float(far)}
    (TARGET / "layers.json").write_text(json.dumps(details))
    print("@@", details)


if __name__ == "__main__":
    main()
