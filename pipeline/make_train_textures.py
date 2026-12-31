# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Veneer, cloth and print for the night train: panelling, carpet, berth blanket, travel poster and route map."""

import math
import random
import shutil
from pathlib import Path

import numpy as np
from make_textures import OUT, blend, rgb, save, save_normal, supersampled, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

SCANS = Path(__file__).parent.parent / "assets/textures"
SERIF = "/System/Library/Fonts/Supplemental/Futura.ttc"
BOOK = "/System/Library/Fonts/Supplemental/Baskerville.ttc"


def mask(size, draw_fn):
    return supersampled(size, draw_fn)


def carpet():
    """A dark green ground with a lattice of fir sprigs, one repeat."""
    size = 1024

    def lattice(pen, s):
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                for sign in (-1, 1):
                    pen.line([((0.5 + ox) * s, oy * s), ((0.5 + ox + sign * 0.5) * s, (oy + 0.5) * s), ((0.5 + ox) * s, (oy + 1) * s)], fill=255, width=round(s * 0.012))

    def sprigs(pen, s):
        for cx, cy in ((0.5, 0.5), (0, 0), (1, 0), (0, 1), (1, 1)):
            for turn in range(4):
                a = turn * math.pi / 2
                at = lambda x, y: ((cx + x * math.cos(a) - y * math.sin(a)) * s, (cy + x * math.sin(a) + y * math.cos(a)) * s)
                pen.line([at(0, 0.03), at(0, 0.17)], fill=255, width=round(s * 0.009))
                for k in range(5):
                    y, w = 0.055 + k * 0.024, 0.052 - k * 0.0085
                    pen.line([at(-w, y - w * 0.55), at(0, y), at(w, y - w * 0.55)], fill=255, width=round(s * 0.009))
            pen.ellipse([(cx - 0.018) * s, (cy - 0.018) * s, (cx + 0.018) * s, (cy + 0.018) * s], fill=255)

    ground = np.broadcast_to(rgb("#1f3a2c"), (size, size, 3)) * (0.9 + 0.12 * tiling_noise(size, 1.2, 1))[..., None]
    colour = blend(ground, rgb("#b08a4a"), 0.85 * mask(size, lattice))
    colour = blend(colour, rgb("#c9ab72"), 0.9 * mask(size, sprigs))
    pile = tiling_noise(size, 0.1, 5)
    save("traincarpet_diff.jpg", colour * (0.86 + 0.16 * pile)[..., None])
    save_normal("traincarpet_nor.jpg", pile * 0.5 + 0.8 * ndimage.gaussian_filter(colour.mean(-1), 1.5, mode="wrap"), 1.0)
    save("traincarpet_rough.jpg", np.full((64, 64, 3), 0.96))


def blanket():
    """Wool in broad bands with stepped diamonds, in the manner of an old trading blanket."""
    size = 2048
    y, x = np.mgrid[0:size, 0:size] / size
    colour = np.broadcast_to(rgb("#d9cbaa"), (size, size, 3)).copy()
    for low, high, tone in ((0.06, 0.15, "#7a1f1a"), (0.17, 0.19, "#c08a2e"), (0.21, 0.30, "#1f4034"), (0.70, 0.79, "#1f4034"), (0.81, 0.83, "#c08a2e"), (0.85, 0.94, "#7a1f1a")):
        colour[(y >= low) & (y < high)] = rgb(tone)
    step = 1 / 96
    qx, qy = np.floor(x / step) * step, np.floor(y / step) * step
    diamond = np.abs((qx * 4 % 1) - 0.5) / 4 * 1.5 + np.abs(qy - 0.5)
    for limit, tone in ((0.165, "#7a1f1a"), (0.135, "#d9cbaa"), (0.115, "#1f4034"), (0.07, "#c08a2e"), (0.035, "#7a1f1a")):
        colour[diamond < limit] = rgb(tone)
    twill = 0.5 + 0.5 * np.sin((x + y) * size * math.pi / 5)
    fuzz = tiling_noise(size, 0.4, 9)
    save("trailblanket_diff.jpg", ndimage.gaussian_filter(colour, (1.2, 1.2, 0)) * (0.84 + 0.1 * twill + 0.08 * fuzz)[..., None])
    save_normal("trailblanket_nor.jpg", 0.5 * twill + 0.35 * fuzz, 1.2)
    save("trailblanket_rough.jpg", np.full((64, 64, 3), 0.97))


def ridge(width, base, tall, seed, jag=1.0):
    rng = np.random.default_rng(seed)
    x = np.arange(width) / width
    line = sum(np.interp(x * 2**k, np.arange(2**k + 2), rng.random(2**k + 2)) / 1.75**k for k in range(1, 8))
    line = (line - line.min()) / (line.max() - line.min())
    return base - tall * line**jag


def poster():
    wide, high = 1000, 1400
    y, x = np.mgrid[0:high, 0:wide]
    sky = blend(np.broadcast_to(rgb("#0d2238"), (high, wide, 3)).copy(), rgb("#1f5560"), np.clip(y / 900, 0, 1))
    for centre, tone, lean, seed, wide_ in ((150, "#2f7d72", 0.10, 3, 60), (330, "#4fae7c", 0.05, 4, 46), (560, "#8fdca6", -0.10, 5, 40), (720, "#3f9c84", 0.04, 7, 52), (900, "#2b6f74", -0.06, 8, 70)):
        bend = centre + 46 * np.sin(y / 150 + seed) + lean * y
        curtain = np.exp(-np.abs((x - bend) / wide_) ** 1.5) * np.clip((820 - y) / 520, 0, 1)
        sky = blend(sky, rgb(tone), 0.85 * np.round(curtain * 5) / 5)
    picture = sky
    for base, tall, tone, seed in ((800, 380, "#dfe3d6", 21), (840, 320, "#35566a", 22), (930, 260, "#20424c", 24), (1010, 130, "#12302f", 27)):
        line = ridge(wide, base, tall, seed)
        picture = blend(picture, rgb(tone), (y > line[None, :]) * 1.0)
    pen_image = Image.fromarray((np.clip(picture, 0, 1) * 255).astype(np.uint8))
    pen = ImageDraw.Draw(pen_image)
    rng = random.Random(4)
    for k in range(70):
        px, tall = rng.uniform(-20, wide + 20), rng.uniform(90, 230)
        foot = 1120 + rng.uniform(-20, 30)
        for level in range(6):
            w, top = tall * (0.07 + 0.045 * level), foot - tall + tall * level / 6.6
            pen.polygon([(px, top - 6), (px + w, top + tall / 4.6), (px - w, top + tall / 4.6)], fill="#0a1f1e")
    pen.rectangle([0, 1090, wide, high], fill="#0a1f1e")
    for k in range(5):
        left = 60 + k * 190
        pen.rounded_rectangle([left, 1010, left + 178, 1066], 8, fill="#5b1c17")
        pen.rectangle([left, 1054, left + 178, 1060], fill="#c08a2e")
        for w in range(6):
            pen.rounded_rectangle([left + 12 + w * 27, 1022, left + 30 + w * 27, 1042], 3, fill="#ffd98a")
        for w in (30, 58, 120, 148):
            pen.ellipse([left + w - 10, 1060, left + w + 10, 1080], fill="#120e0c")
    title, small = ImageFont.truetype(SERIF, 96, index=2), ImageFont.truetype(SERIF, 40, index=0)
    pen.text((wide / 2, 1192), "NORTH CASCADES", font=title, fill="#efe3c4", anchor="mm")
    pen.text((wide / 2, 1292), "BY  NIGHT  TRAIN", font=small, fill="#e0b45c", anchor="mm")
    framed = Image.new("RGB", (wide + 90, high + 90), "#e9dfc6")
    framed.paste(pen_image, (45, 45))
    paper = np.asarray(framed.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
    grain = np.random.default_rng(2).normal(0, 0.014, paper.shape[:2])[..., None]
    Image.fromarray((np.clip(paper + grain, 0, 1) * 255).astype(np.uint8)).save(OUT / "trainposter.jpg", quality=93)


def route():
    wide, high = 1500, 460
    sheet = Image.new("RGB", (wide, high), "#e6dbbd")
    pen = ImageDraw.Draw(sheet)
    rng = np.random.default_rng(12)
    for level in range(26):
        x = np.linspace(0, wide, 160)
        y = 20 + level * 17 + 26 * np.sin(x / 130 + level * 0.32) + 14 * np.sin(x / 49 + level * 0.7)
        pen.line(list(zip(x, y)), fill="#cfc09a", width=2)
    lake = [(560 + 300 * t, 250 + 60 * math.sin(t * 5) + s * (18 + 14 * math.sin(t * 9 + s))) for s, ts in ((-1, np.linspace(0, 1, 40)), (1, np.linspace(1, 0, 40))) for t in ts]
    pen.polygon(lake, fill="#9dbbb8")
    stops = [("Everett", 90, 300), ("Index", 300, 240), ("Skykomish", 480, 262), ("Lake Chelan", 720, 190), ("Stehekin", 930, 236), ("Rainy Pass", 1130, 170), ("Winthrop", 1390, 214)]
    path = np.array([(x, y) for _, x, y in stops], float)
    t = np.linspace(0, len(path) - 1, 300)
    smooth = [np.interp(t, np.arange(len(path)), path[:, k]) for k in (0, 1)]
    line = list(zip(*(ndimage.gaussian_filter1d(c, 9, mode="nearest") for c in smooth)))
    pen.line(line, fill="#7a1f1a", width=8)
    for k in range(0, len(line) - 1, 5):
        (x0, y0), (x1, y1) = line[k], line[k + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        pen.line([(x0 - (y1 - y0) / d * 10, y0 + (x1 - x0) / d * 10), (x0 + (y1 - y0) / d * 10, y0 - (x1 - x0) / d * 10)], fill="#7a1f1a", width=3)
    face = ImageFont.truetype(BOOK, 38, index=0)
    for k, (name, x, y) in enumerate(stops):
        spot = min(line, key=lambda p: abs(p[0] - x))
        pen.ellipse([spot[0] - 11, spot[1] - 11, spot[0] + 11, spot[1] + 11], fill="#e6dbbd", outline="#2a2018", width=5)
        pen.text((spot[0], spot[1] + (48 if k % 2 else -48)), name, font=face, fill="#2a2018", anchor="mm")
    pen.rectangle([10, 10, wide - 11, high - 11], outline="#2a2018", width=4)
    stained = np.asarray(sheet, np.float32) / 255 * (0.94 + 0.06 * rng.random((high, wide)))[..., None]
    Image.fromarray((np.clip(stained, 0, 1) * 255).astype(np.uint8)).save(OUT / "trainroute.jpg", quality=93)


def veneer(scan, name, dark, light):
    """A scanned veneer stained between two colours, grain and all."""
    grain = np.asarray(Image.open(SCANS / f"{scan}_diff.jpg").convert("L"), np.float32)
    low, high = np.percentile(grain, (2, 98))
    depth = np.clip((grain - low) / (high - low), 0, 1)[..., None]
    stained = np.array(dark, np.float32) * (1 - depth) + np.array(light, np.float32) * depth
    Image.fromarray(stained.astype(np.uint8)).save(OUT / f"{name}_diff.jpg", quality=93)
    for kind in ("nor", "rough"):
        shutil.copy(SCANS / f"{scan}_{kind}.jpg", OUT / f"{name}_{kind}.jpg")


if __name__ == "__main__":
    veneer("american_walnut_veneer", "trainwalnut", (74, 48, 31), (128, 90, 60))
    veneer("rosewood_veneer1", "trainburr", (72, 41, 23), (158, 100, 58))
    carpet(), blanket(), poster(), route()
