# /// script
# dependencies = ["numpy", "pillow", "Hershey-Fonts"]
# ///
"""Sequins, record sleeves, labels and dials for the disco suite, and the suit turned from black to white."""

import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from HersheyFonts import HersheyFonts
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
FONTS = "/System/Library/Fonts/Supplemental"
FAT, SLIM, SCRIPT = f"{FONTS}/Cooper Black.ttf", f"{FONTS}/Futura.ttc", f"{FONTS}/Brush Script.ttf"
RUST, ORANGE, GOLD, CREAM, PLUM, PINK, TEAL, NIGHT = (150, 52, 24), (226, 104, 32), (240, 176, 52), (246, 230, 198), (74, 20, 62), (236, 66, 132), (24, 132, 132), (18, 12, 30)


def font(path, size):
    for candidate in (path, f"{FONTS}/Arial Rounded Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    raise FileNotFoundError(path)


def save(name, pixels, quality=93):
    image = pixels if isinstance(pixels, Image.Image) else Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8))
    image.convert("RGB").save(OUT / name, quality=quality)


def sequins(size=1024, rows=48):
    """Overlapping discs, each hung at its own small angle."""
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:size, 0:size] / size * rows
    height = np.full((size, size), -1.0)
    normal, tone = np.zeros((size, size, 3)), np.ones((size, size))
    for row in range(rows + 1, -2, -1):
        shift = 0.5 * (row % 2)
        column = np.floor(x - shift + 0.5)
        dx, dy = x - shift - column, y - row
        inside = dx**2 + dy**2 < 0.74**2
        seed = np.random.default_rng(int(row % rows) + 1).normal(0, 1, (rows, 3))[(column % rows).astype(int)]
        tilt = np.stack([0.20 * seed[..., 0] + 0.10 * dx, 0.16 * seed[..., 1] - 0.10 + 0.10 * dy, np.ones_like(dx)], -1)
        hole = dx**2 + (dy + 0.35) ** 2 < 0.10**2
        rim = np.clip((0.74 - np.sqrt(dx**2 + dy**2)) * 9, 0, 1)
        normal[inside] = tilt[inside]
        tone[inside] = ((0.86 + 0.08 * seed[..., 2]) * (0.55 + 0.45 * rim) * np.where(hole, 0.2, 1))[inside]
        height[inside] = row
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    normal[..., 1] *= -1
    save("sequin_diff.jpg", np.repeat(tone[..., None], 3, -1))
    save("sequin_nor.jpg", normal * 0.5 + 0.5, 96)
    save("sequin_rough.jpg", np.full((64, 64, 3), 0.20))


def rays(d, centre, reach, count, colours, turn=0.0):
    for k in range(count):
        a, b = (math.tau * (k + s) / count + turn for s in (0, 1))
        d.polygon([centre, (centre[0] + reach * math.cos(a), centre[1] + reach * math.sin(a)), (centre[0] + reach * math.cos(b), centre[1] + reach * math.sin(b))], fill=colours[k % len(colours)])


def rainbow(d, centre, radius, thick, colours, box=(180, 360)):
    for k, colour in enumerate(colours):
        r = radius - k * thick
        d.pieslice((centre[0] - r, centre[1] - r, centre[0] + r, centre[1] + r), *box, fill=colour)


def mirror_ball(d, x, y, r, rng, tint=(1, 0.96, 0.9)):
    d.ellipse((x - r, y - r, x + r, y + r), fill=(30, 26, 40))
    rows = 13
    for i in range(rows):
        lat = (i + 0.5) / rows * math.pi - math.pi / 2
        around = max(4, round(2 * rows * math.cos(lat)))
        for j in range(around):
            lon = (j + 0.5) / around * math.tau
            if math.cos(lon) * math.cos(lat) < 0.04:
                continue
            corners = []
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a, b = lat + p * 0.42 * math.pi / rows, lon + q * 0.42 * math.tau / around
                corners.append((x + r * math.cos(a) * math.sin(b), y - r * math.sin(a)))
            glow = 60 + 195 * rng.random() ** 1.7
            d.polygon(corners, fill=tuple(int(glow * t) for t in tint))


def covers():
    rng = np.random.default_rng(3)
    size = 512
    designs = []
    image = Image.new("RGB", (size, size), RUST)
    d = ImageDraw.Draw(image)
    rays(d, (256, 330), 700, 32, (RUST, ORANGE)), rainbow(d, (256, 512), 330, 36, (PLUM, PINK, ORANGE, GOLD, CREAM, NIGHT))
    mirror_ball(d, 256, 330, 96, rng), d.text((256, 70), "GOLD ROOM", font=font(FAT, 76), fill=CREAM, anchor="mm")
    designs.append(image)
    image = Image.new("RGB", (size, size), NIGHT)
    d = ImageDraw.Draw(image)
    for k, colour in enumerate((PINK, ORANGE, GOLD, TEAL)):
        d.line([(-20, 380 - 46 * k), (190, 380 - 46 * k), (320, 200 - 46 * k), (540, 200 - 46 * k)], fill=colour, width=38, joint="curve")
    d.text((26, 452), "elevator", font=font(FAT, 82), fill=CREAM, anchor="lm")
    designs.append(image)
    image = Image.new("RGB", (size, size), CREAM)
    d = ImageDraw.Draw(image)
    for r, colour in zip(range(230, 20, -34), (PLUM, PINK, ORANGE, GOLD, TEAL, NIGHT, CREAM)):
        d.ellipse((256 - r, 236 - r, 256 + r, 236 + r), fill=colour)
    d.text((256, 482), "ROOM SERVICE", font=font(SLIM, 42), fill=PLUM, anchor="mm")
    designs.append(image)
    image = Image.new("RGB", (size, size), PLUM)
    d = ImageDraw.Draw(image)
    rays(d, (0, 512), 900, 44, (PLUM, (108, 30, 84))), mirror_ball(d, 300, 214, 150, rng, (1, 0.75, 0.9))
    d.text((256, 452), "Late Checkout", font=font(SCRIPT, 92), fill=GOLD, anchor="mm")
    designs.append(image)
    image = Image.new("RGB", (size, size), TEAL)
    d = ImageDraw.Draw(image)
    for k, colour in enumerate((NIGHT, PLUM, RUST, ORANGE, GOLD, CREAM)):
        d.rounded_rectangle((60 + 30 * k, 40 + 30 * k, 452 - 30 * k, 600), 196 - 30 * k, fill=colour)
    d.text((256, 474), "DO NOT DISTURB", font=font(SLIM, 44), fill=NIGHT, anchor="mm")
    designs.append(image)
    image = Image.new("RGB", (size, size), GOLD)
    d = ImageDraw.Draw(image)
    for k in range(6):
        d.text((262, 66 + 76 * k), "FEVERISH", font=font(FAT, 92), fill=(PLUM, RUST, ORANGE, PINK, PLUM, RUST)[k], anchor="mm")
    designs.append(image)
    sheet = Image.new("RGB", (size * 3, size * 2))
    for k, image in enumerate(designs):
        worn = image.filter(ImageFilter.GaussianBlur(0.6))
        d = ImageDraw.Draw(worn)
        d.ellipse((34, 34, 478, 478), outline=tuple(min(255, c + 14) for c in worn.getpixel((256, 40))), width=2)
        sheet.paste(worn, (k % 3 * size, k // 3 * size))
    save("discsleeves.jpg", sheet)


def labels():
    """Three records on one strip: gold for a quick one, orange for a dirty one, blue for a slow one."""
    size, sheet = 512, Image.new("RGB", (1536, 512))
    for k, (ground, ring, title, speed) in enumerate(((GOLD, RUST, "Gold Room", "118"), (ORANGE, PLUM, "Elevator", "106"), ((38, 74, 150), CREAM, "Late Checkout", "72"))):
        image = Image.new("RGB", (size, size), ground)
        d = ImageDraw.Draw(image)
        d.ellipse((16, 16, 496, 496), outline=ring, width=10)
        rays(d, (256, 256), 250, 24, (ground, tuple(int(c * 0.86) for c in ground)))
        d.rectangle((0, 232, 512, 280), fill=ground)
        d.text((256, 120), "SUITE", font=font(FAT, 86), fill=ring, anchor="mm")
        d.text((256, 374), title, font=font(SCRIPT, 66), fill=ring, anchor="mm"), d.text((256, 430), f"{speed} BPM", font=font(SLIM, 30), fill=ring, anchor="mm")
        d.ellipse((244, 244, 268, 268), fill=(20, 20, 20))
        sheet.paste(image, (k * size, 0))
    shown = Path(__file__).parent.parent / "public/disco"
    shown.mkdir(parents=True, exist_ok=True)
    sheet.save(shown / "labels.webp", quality=90)


def grooves(size=1024):
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    slope = np.sin(r * 620) * 0.30 * ((r > 0.36) & (r < 0.96)) * (1 - 0.8 * (np.abs((r * 9) % 1 - 0.5) < 0.03))
    normal = np.stack([slope * np.cos(a), -slope * np.sin(a), np.ones_like(r)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save("vinyl_nor.jpg", normal * 0.5 + 0.5, 96), save("vinyl_diff.jpg", np.full((64, 64, 3), 0.045)), save("vinyl_rough.jpg", np.full((64, 64, 3), 0.24))


def mixer():
    image = Image.new("RGB", (640, 900), (24, 23, 26))
    d = ImageDraw.Draw(image)
    d.rectangle((10, 10, 629, 889), outline=(150, 140, 120), width=3)
    d.text((320, 52), "ROTOR 4", font=font(FAT, 46), fill=GOLD, anchor="mm")
    for k in range(4):
        x = 110 + 140 * k
        for j, word in enumerate(("GAIN", "HI", "LO")):
            d.text((x, 250 + 116 * j), word, font=font(SLIM, 18), fill=CREAM, anchor="mm")
        d.line((x, 610, x, 800), fill=(5, 5, 5), width=10)
        for j in range(11):
            d.line((x - 26, 612 + 18.6 * j, x - 12, 612 + 18.6 * j), fill=CREAM, width=2)
    d.line((200, 852, 440, 852), fill=(5, 5, 5), width=10)
    save("discmixer.jpg", image)


def white_suit():
    """The same suit in negative: white cloth, black shirt."""
    data = (ROOT / "assets" / "disco" / "suit.glb").read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    scene, binary = json.loads(data[20 : 20 + length]), data[28 + length :]
    mat = scene["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    view = scene["bufferViews"][scene["images"][scene["textures"][mat]["source"]]["bufferView"]]
    start = view.get("byteOffset", 0)
    picture = Image.open(io.BytesIO(binary[start : start + view["byteLength"]])).convert("L")
    tone = np.asarray(picture).astype(float) / 255
    print("suit", tone.shape, np.percentile(tone, (5, 25, 50, 75, 95)))
    dark = np.median(tone[tone < 0.45])
    cloth = np.clip(0.80 + (tone - dark) * 0.55, 0.45, 0.93)
    shirt = np.clip((tone - 0.42) / 0.16, 0, 1)
    grey = cloth * (1 - shirt) + 0.035 * shirt
    save("whitesuit.jpg", grey[..., None] * np.array((1.0, 0.975, 0.92)))


def velvet():
    """The scanned velvet without a colour of its own."""
    source = ROOT / "assets" / "textures"
    tone = np.asarray(Image.open(source / "velour_velvet_diff.jpg").convert("L")).astype(float) / 255
    save("discovelvet_diff.jpg", np.repeat((np.clip(tone / tone.mean(), 0.4, 1.4) * 0.72)[..., None], 3, -1))
    for kind in ("nor", "rough"):
        save(f"discovelvet_{kind}.jpg", Image.open(source / f"velour_velvet_{kind}.jpg"))


def neon():
    """One line of handwriting as strokes, a unit high."""
    pen = HersheyFonts()
    pen.load_default_font("scripts")
    pen.normalize_rendering(1.0)
    strokes = [[[round(x, 4), round(y, 4)] for x, y in stroke] for stroke in pen.strokes_for_text("don't sleep")]
    (OUT / "disconeon.json").write_text(json.dumps([s for s in strokes if len(s) > 1]))


if __name__ == "__main__":
    sequins(), covers(), labels(), grooves(), mixer(), white_suit(), velvet(), neon()
