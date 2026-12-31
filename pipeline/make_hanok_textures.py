# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Everything painted, stitched, inlaid or lettered in the hanok, and the autumn leaves outside it."""

import math
import random

import numpy as np
from make_ryokan_textures import blossom, grain, painted, pine, stroke
from make_textures import OUT, ROOT, SCANS, rgb, save, save_normal, tiling_noise, tinted
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

BRUSH = str(ROOT / "press" / "hangul.ttf")
TARGET = ROOT.parent / "public" / "hanok"
FIVE = {"blue": "#1f4a86", "red": "#b3261f", "yellow": "#e0a92c", "white": "#efe7d6", "black": "#1c1a1c", "green": "#2f7257", "pink": "#d86f86"}
ink = lambda code: tuple(int(c * 255) for c in rgb(code))


def floor():
    """Jangpan: sheets of thick paper lapped over one another and varnished with bean oil until they turn to honey."""
    size = 2048
    y, x = np.mgrid[0:size, 0:size] / size * 2
    seam = np.zeros((size, size))
    shade = np.ones((size, size))
    for i in range(2):
        for j in range(2):
            inside = (np.floor(x) == i) & (np.floor(y) == j)
            shade[inside] *= (0.97, 1.03, 1.0, 0.95)[2 * i + j]
    fx, fy = x % 1, y % 1
    lap = np.maximum(np.clip((0.035 - fx) / 0.002, 0, 1), np.clip((0.035 - fy) / 0.002, 0, 1))
    lip = np.maximum(np.exp(-((fx - 0.035) / 0.0022) ** 2), np.exp(-((fy - 0.035) / 0.0022) ** 2))
    fibres = ndimage.gaussian_filter(np.random.default_rng(5).normal(size=(size, size)), (0.7, 5), mode="wrap") + ndimage.gaussian_filter(np.random.default_rng(6).normal(size=(size, size)), (5, 0.7), mode="wrap")
    fibres /= fibres.std()
    cloud, age = tiling_noise(size, 1.5, 7), tiling_noise(size, 1.0, 8, 6)
    tone = shade * (1 + 0.045 * cloud + 0.03 * age + 0.022 * fibres) * (1 - 0.13 * lap) * (1 - 0.32 * lip)
    colour = rgb("#c99a4e")[None, None] * tone[..., None] ** np.array([0.8, 1.0, 1.35])
    save("jangpan_diff.jpg", colour)
    save_normal("jangpan_nor.jpg", lap * 1.6 + 0.10 * fibres + 0.5 * age, 0.5)
    save("jangpan_rough.jpg", np.clip(0.30 + 0.05 * age + 0.03 * fibres + 0.12 * lip, 0, 1))


def five_peaks():
    """Sun, moon and five peaks, for the folding screen: the painting that stood behind the throne."""
    w, h = 3200, 1500
    y, x = np.mgrid[0:h, 0:w].astype(float)
    sky = rgb("#1e4a62") * (1 - (y / h)[..., None]) + rgb("#5a8f97") * (y / h)[..., None]
    image = Image.fromarray((np.clip(sky * (0.92 + 0.12 * grain((h, w), 4, 3))[..., None], 0, 1) * 255).astype(np.uint8))
    pen = ImageDraw.Draw(image)
    for cx, fill in ((w * 0.27, "#e9e2cf"), (w * 0.73, "#b8291c")):
        pen.ellipse([cx - 104, 170 - 104, cx + 104, 170 + 104], fill=ink("#d5a845")), pen.ellipse([cx - 95, 170 - 95, cx + 95, 170 + 95], fill=ink(fill))

    def peak(cx, base, wide, tall, seed):
        rng = np.random.default_rng(seed)
        left, right = [], []
        for k in range(41):
            t = k / 40
            reach = wide * (t**0.62) * (1 + 0.10 * math.sin(t * 17 + seed)) + 14 * abs(math.sin(t * 24 + seed))
            left.append((cx - reach, base - tall * (1 - t))), right.append((cx + reach, base - tall * (1 - t)))
        outline = left + right[::-1]
        pen.polygon(outline, fill=ink("#2f6b5a"))
        for step, tone in enumerate(("#3f8069", "#57967a", "#7fae8c", "#b9c79a")):
            shrink = 0.86 - 0.2 * step
            pen.polygon([(cx + (px - cx) * shrink, base - tall + (py - base + tall) * (0.94 - 0.15 * step) + 10) for px, py in outline], fill=ink(tone))
        for _ in range(11):
            t = rng.uniform(0.15, 0.9)
            side = rng.uniform(-0.75, 0.75)
            sx, sy = cx + side * wide * t**0.62, base - tall * (1 - t)
            stroke(pen, [(sx, sy), (sx + rng.uniform(-14, 14), sy + 60), (sx + rng.uniform(-34, 34), sy + 170)], [2, 5, 2], ink("#1f4238"))
        pen.line(outline, fill=ink("#d1b25a"), width=7, joint="curve")
        pen.line([(px + 5, py + 6) for px, py in outline], fill=ink("#173029"), width=4, joint="curve")

    for cx, wide, tall, seed in ((0.09, 330, 640, 1), (0.91, 330, 640, 2), (0.29, 370, 820, 3), (0.71, 370, 820, 4), (0.5, 470, 1010, 5)):
        peak(w * cx, h * 0.80, wide, tall, seed)
    for side in (-1, 1):
        fx = w / 2 + side * w * 0.205
        for k in range(15):
            pen.line([(fx + (k - 7) * 6, h * 0.47), (fx + (k - 7) * 8 + 5 * math.sin(k), h * 0.79)], fill=ink("#e8eee6" if k % 2 else "#9cc3c4"), width=5)
    for row in range(8):
        cy = h * 0.79 + row * 42
        for k in range(-1, 28):
            cx = (k + 0.5 * (row % 2)) * 122
            for r, tone in ((68, "#e9ecdf"), (60, "#2c6577"), (47, "#dfe6da"), (40, "#3c7d8c"), (27, "#e9ecdf"), (20, "#24586c")):
                pen.pieslice([cx - r, cy - r + 40, cx + r, cy + r + 40], 180, 360, fill=ink(tone))
    rng = np.random.default_rng(2)
    for tx, facing in ((0.045, 1), (0.955, -1), (0.125, -1), (0.875, 1)):
        big = 1.0 if abs(tx - 0.5) > 0.4 else 0.72
        sx, sy = w * tx, h * 0.86
        trunk = [(sx, sy), (sx + facing * 26 * big, sy - 230 * big), (sx - facing * 24 * big, sy - 470 * big), (sx + facing * 30 * big, sy - 760 * big)]
        stroke(pen, trunk, [30 * big, 25 * big, 19 * big, 9 * big], ink("#8e3a22"))
        stroke(pen, [(px - 6, py) for px, py in trunk], [5, 5, 4, 2], ink("#c2673d"))
        for bx, by, r in ((60, 330, 120), (-90, 470, 140), (95, 560, 130), (-60, 690, 120), (30, 800, 135)):
            px, py = sx + facing * bx * big, sy - by * big
            for _ in range(9):
                ox, oy, rr = px + rng.uniform(-0.8, 0.8) * r * big, py + rng.uniform(-0.28, 0.28) * r * big, r * big * rng.uniform(0.34, 0.5)
                pen.ellipse([ox - rr, oy - rr * 0.56, ox + rr, oy + rr * 0.56], fill=ink("#1f4f36"), outline=ink("#7ea35c"), width=4)
                for a in np.linspace(0.1, math.pi - 0.1, 9):
                    pen.line([(ox, oy + rr * 0.2), (ox + rr * 0.9 * math.cos(a), oy - rr * 0.48 * math.sin(a))], fill=ink("#5d8a4c"), width=2)
    painted(image.filter(ImageFilter.GaussianBlur(0.8)), "fivepeaks.jpg", 0.86 + 0.2 * grain((h, w), 1.0, 4))


def mother_of_pearl():
    """Black lacquer inlaid with abalone. Colour, metalness and roughness share one drawing."""
    w, h = 2048, 2048
    image = Image.new("L", (w, h), 0)
    pen = ImageDraw.Draw(image)
    rng = np.random.default_rng(11)
    for inset, wide in ((26, 9), (48, 4), (128, 4)):
        pen.rectangle([inset, inset, w - inset, h - inset], outline=255, width=wide)
    for k in range(28):
        t = 88 + (w - 176) * (k + 0.5) / 28
        for cx, cy in ((t, 88), (t, h - 88), (88, t), (w - 88, t)):
            pen.polygon([(cx - 24, cy), (cx, cy - 24), (cx + 24, cy), (cx, cy + 24)], outline=255, width=5), pen.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=255)

    def crane(x, y, s, f, lift):
        at = lambda a, b: (x + f * s * (a * math.cos(lift) - b * math.sin(lift)), y + s * (a * math.sin(lift) + b * math.cos(lift)))
        for up in (-1, 1):
            for k in range(8):
                a = 0.15 + 0.11 * k
                pen.polygon([at(0.02 - 0.05 * k, up * 0.05), at(-0.12 - a * 0.75, up * (0.95 - 0.10 * k)), at(-0.19 - a * 0.72, up * (0.86 - 0.10 * k)), at(-0.07 - 0.05 * k, up * 0.05)], fill=190 + 8 * (k % 2) * 6)
        stroke(pen, [at(-0.42, 0), at(-0.1, 0), at(0.2, 0.0), at(0.5, -0.08), at(0.74, -0.05)], [s * 0.03, s * 0.10, s * 0.085, s * 0.035, s * 0.03], 255)
        pen.line([at(0.74, -0.05), at(0.95, -0.02)], fill=255, width=max(2, int(s * 0.025)))
        for d in (-0.03, 0.03):
            pen.line([at(-0.42, d), at(-0.85, d * 2)], fill=230, width=max(2, int(s * 0.018)))

    def cloud(x, y, s):
        for dx, dy, r in ((0, 0, 1), (-0.9, 0.2, 0.7), (0.9, 0.2, 0.7), (-1.6, 0.42, 0.42), (1.6, 0.42, 0.42)):
            for q in (1.0, 0.62, 0.28):
                pen.arc([x + (dx - r * q) * s, y + (dy - r * q) * s, x + (dx + r * q) * s, y + (dy + r * q) * s], 170, 375, fill=235, width=max(3, int(s * 0.09)))

    stroke(pen, [(420, 1890), (520, 1600), (380, 1290), (560, 980), (470, 700)], [46, 38, 30, 20, 9], 215)
    for bx, by in ((360, 1330), (640, 1180), (330, 1010), (690, 900), (430, 720), (590, 620)):
        for _ in range(5):
            ox, oy = bx + rng.uniform(-95, 95), by + rng.uniform(-34, 34)
            for a in np.linspace(0.05, math.pi - 0.05, 15):
                pen.line([(ox, oy), (ox + 88 * math.cos(a), oy - 58 * math.sin(a))], fill=int(rng.uniform(170, 255)), width=4)
    for x, y, r, petals in ((1450, 1560, 150, 5), (1180, 1750, 96, 5), (1690, 1780, 105, 5), (1680, 1330, 88, 5)):
        for ring, count in ((1.0, 11), (0.68, 8), (0.38, 6)):
            for k in range(count):
                a = k / count * math.tau + ring
                px, py = x + r * ring * 0.62 * math.cos(a), y + r * ring * 0.62 * math.sin(a)
                q = r * 0.34 * (0.6 + 0.4 * ring)
                pen.ellipse([px - q, py - q, px + q, py + q], fill=int(rng.uniform(175, 250)), outline=0, width=5)
        pen.ellipse([x - r * 0.14, y - r * 0.14, x + r * 0.14, y + r * 0.14], fill=255)
    for ax, ay, bx, by in ((1450, 1700, 1400, 1900), (1180, 1820, 1330, 1900), (1690, 1860, 1480, 1900), (1680, 1400, 1560, 1700)):
        stroke(pen, [(ax, ay), ((ax + bx) / 2 + 20, (ay + by) / 2), (bx, by)], [7, 9, 11], 210)
        for t in (0.35, 0.65):
            lx, ly = ax + (bx - ax) * t, ay + (by - ay) * t
            for s in (-1, 1):
                pen.polygon([(lx, ly), (lx + s * 40, ly - 34), (lx + s * 86, ly - 22), (lx + s * 46, ly + 10)], fill=205)
    for spec in ((1380, 520, 230, -1, 0.25), (1010, 860, 170, 1, -0.35), (1640, 960, 180, -1, 0.1), (860, 380, 150, 1, -0.2)):
        crane(*spec)
    for spec in ((1120, 260, 60), (1720, 300, 48), (1300, 1180, 52), (930, 1390, 46), (560, 330, 54)):
        cloud(*spec)
    inlay = np.asarray(image).astype(float) / 255
    y, x = np.mgrid[0:h, 0:w]
    flake = tiling_noise(2048, 0.9, 5, 10)
    hue = 0.5 + 0.5 * np.sin(np.stack([flake * 1.7 + x * 0.013 + p + inlay * 9 for p in (0.0, 2.0, 4.1)], -1))
    pearl = np.array([0.52, 0.62, 0.66]) + 0.42 * (hue - 0.5) + 0.05 * flake[..., None]
    cover = np.clip(inlay * 1.3, 0, 1)[..., None]
    save("najeon_diff.jpg", np.array([0.028, 0.012, 0.010]) * (1 - cover) + np.clip(pearl, 0, 1) * inlay[..., None] ** 0.4 * cover, 95)
    save_normal("najeon_nor.jpg", ndimage.gaussian_filter(inlay, 1) * 0.6, 0.6)
    save("najeon_rough.jpg", np.full((h, w), 0.16) + 0.12 * inlay)


def silk(name, colour, motif=None, seed=0, glint=0.10):
    """Figured silk: the same colour woven two ways."""
    size = 1024
    drawing = Image.new("L", (size, size), 0)
    if motif:
        motif(ImageDraw.Draw(drawing), size)
    figure = np.asarray(drawing.filter(ImageFilter.GaussianBlur(1))).astype(float) / 255
    thread = np.sin(np.arange(size) * math.tau / 4)[None] * 0.5 + 0.25 * ndimage.gaussian_filter1d(np.random.default_rng(seed).normal(size=(size, size)), 24, axis=1, mode="wrap") * 7
    tone = 1 + glint * 2.4 * (figure - 0.25) + 0.035 * thread + 0.03 * tiling_noise(size, 1.4, seed)
    save(f"{name}_diff.jpg", rgb(colour)[None, None] * tone[..., None])
    save_normal(f"{name}_nor.jpg", figure * 0.9 + 0.12 * thread, 0.4)
    save(f"{name}_rough.jpg", np.clip(0.50 - 0.14 * figure + 0.02 * thread, 0, 1))


def clouds(pen, size):
    for cx, cy in ((0.25, 0.25), (0.75, 0.75), (0.75, 0.25), (0.25, 0.75), (1.25, 0.25), (-0.25, 0.75)):
        x, y, s = cx * size, cy * size, size * 0.055
        if (cx + cy) % 1 < 0.01:
            for dx, dy, r in ((0, 0, 1.3), (-1.4, 0.4, 0.9), (1.4, 0.4, 0.9), (0, 1.0, 0.8)):
                for q in (1, 0.55):
                    pen.arc([x + dx * s - r * q * s, y + dy * s - r * q * s, x + dx * s + r * q * s, y + dy * s + r * q * s], 0, 330, fill=255, width=8)
        else:
            blossom(pen, x, y, size * 0.085, 0.3, 235, 0)


def lattice_paper():
    size = 1024
    fibres = np.zeros((size, size))
    image = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(image)
    rng = np.random.default_rng(4)
    for _ in range(900):
        x, y, a, long = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0, math.tau), rng.uniform(20, 90)
        bend = rng.uniform(-0.6, 0.6)
        pen.line([(x + long * t * math.cos(a + bend * t), y + long * t * math.sin(a + bend * t)) for t in np.linspace(0, 1, 7)], fill=int(rng.uniform(60, 220)), width=1)
    fibres = np.asarray(image.filter(ImageFilter.GaussianBlur(0.7))).astype(float) / 255
    save("hanji_diff.jpg", rgb("#e9dfc6")[None, None] * (0.95 + 0.05 * tiling_noise(size, 1.3, 2) * 0.5 - 0.10 * fibres)[..., None])
    save_normal("hanji_nor.jpg", fibres, 0.5), save("hanji_rough.jpg", np.full((size, size), 0.93))


def name_board():
    """The house's name in brush letters: Wolhadang, the hall beneath the moon."""
    w, h = 1400, 560
    image = Image.new("RGB", (w, h), ink("#151514"))
    pen = ImageDraw.Draw(image)
    face = ImageFont.truetype(BRUSH, 470)
    for k, letter in enumerate("월하당"):
        box = pen.textbbox((0, 0), letter, font=face)
        pen.text((w * (0.21 + 0.29 * k) - (box[0] + box[2]) / 2, h * 0.5 - (box[1] + box[3]) / 2), letter, font=face, fill=ink("#eadfc4"), stroke_width=7, stroke_fill=ink("#eadfc4"))
    pen.rectangle([14, 14, w - 14, h - 14], outline=ink("#8c2f22"), width=14)
    painted(image, "nameboard.jpg", 0.82 + 0.3 * grain((h, w), (1, 9), 3))


def scroll():
    """Ink orchids and a good deal of empty paper: a hanging scroll for the end wall."""
    w, h = 900, 2000
    image = Image.new("RGB", (w, h), ink("#e6d9bc"))
    pen = ImageDraw.Draw(image)
    rng = np.random.default_rng(14)
    hills = Image.new("L", (w, h), 0)
    wash = ImageDraw.Draw(hills)
    for level, (base, dark) in enumerate(((760, 60), (940, 95), (1130, 135))):
        ridge = [(x, base - 210 * abs(math.sin(x / 150 + level * 1.7)) ** 1.6 - 60 * math.sin(x / 61 + level) + 12 * rng.normal()) for x in range(0, w + 12, 12)]
        for k in range(26):
            wash.line([(x, y + k * 9) for x, y in ridge], fill=max(0, dark - 5 * k), width=11)
    tone = np.asarray(hills.filter(ImageFilter.GaussianBlur(4))).astype(float)[..., None] / 255
    image = Image.fromarray((np.asarray(image) * (1 - tone) + np.array(ink("#2b2f33")) * tone).astype(np.uint8))
    pen = ImageDraw.Draw(image)
    pen.ellipse([600, 210, 760, 370], outline=ink("#7d745f"), width=5)
    pine(pen, 250, 1690, 560, random.Random(3))
    face = ImageFont.truetype(BRUSH, 92)
    for k, letter in enumerate("달밝은밤에"):
        pen.text((730, 480 + 98 * k), letter, font=face, fill=ink("#24211f"))
    pen.rectangle([738, 1000, 806, 1068], fill=ink("#a8261d"))
    painted(image, "inkscroll.jpg", 0.92 + 0.12 * grain((h, w), 2, 5))


def lantern():
    """Cheongsachorong, red silk over blue. The lettering is 'bright' as it turns."""
    w, h = 1024, 512
    y = np.mgrid[0:h, 0:w][0] / h
    colour = np.where((y < 0.60)[..., None], rgb("#c4201a"), rgb("#1b4f9c"))
    colour = np.where((np.abs(y - 0.60) < 0.014)[..., None], rgb("#e6c15a"), colour)
    rib = 0.86 + 0.14 * np.abs(np.sin(np.mgrid[0:h, 0:w][1] / w * math.pi * 8)) ** 0.3
    save("lanternsilk.jpg", colour * (rib * (0.9 + 0.2 * grain((h, w), 1.2, 3)))[..., None])


def pouch():
    """Embroidered roundels for the ends of the pillows, and rank after rank of coloured stripes."""
    size = 512
    image = Image.new("RGB", (size, size), ink("#b3261f"))
    pen = ImageDraw.Draw(image)
    for r, tone in ((250, "#e0a92c"), (238, "#1f4a86"), (214, "#efe7d6"), (204, "#b3261f")):
        pen.ellipse([256 - r, 256 - r, 256 + r, 256 + r], fill=ink(tone))
    for k in range(8):
        a = k / 8 * math.tau
        blossom(pen, 256 + 132 * math.cos(a), 256 + 132 * math.sin(a), 44, a, ink("#efe7d6" if k % 2 else "#d86f86"), ink("#e0a92c"))
    blossom(pen, 256, 256, 86, 0.3, ink("#e0a92c"), ink("#7a1a14"))
    thread = 0.86 + 0.2 * np.abs(np.sin((np.mgrid[0:size, 0:size].sum(0)) * 0.8))
    painted(image, "pillowend.jpg", thread)
    stripes = ["red", "yellow", "green", "white", "blue", "pink", "yellow", "red", "white", "blue"]
    wide = 2000
    bands = np.concatenate([np.tile(rgb(FIVE[c])[None, None], (256, wide // len(stripes), 1)) for c in stripes], 1)
    warp = 1 + 0.06 * np.sin(np.arange(wide) * math.tau / 5)[None] + 0.05 * grain((256, wide), (8, 1), 3)
    save("saekdong.jpg", bands * warp[..., None])


def leaves():
    """Four sprays on one sheet: ginkgo twice, maple, and the last leaves of the persimmon."""
    cell = 1024
    sheet = Image.new("RGBA", (2 * cell, 2 * cell), (0, 0, 0, 0))
    rng = np.random.default_rng(31)

    def fan(pen, x, y, r, a, tone):
        ring = [(x, y)]
        for t in np.linspace(-1.0, 1.0, 25):
            notch = 1 - 0.42 * math.exp(-((t / 0.07) ** 2)) - 0.05 * abs(math.sin(t * 13))
            ring.append((x + r * notch * math.cos(a + t * 1.02), y + r * notch * math.sin(a + t * 1.02)))
        pen.polygon(ring, fill=tone)
        for t in np.linspace(-0.85, 0.85, 9):
            pen.line([(x, y), (x + 0.86 * r * math.cos(a + t), y + 0.86 * r * math.sin(a + t))], fill=tuple(int(c * 0.86) for c in tone[:3]) + (255,), width=2)
        pen.line([(x, y), (x - 0.62 * r * math.cos(a + 0.2), y - 0.62 * r * math.sin(a + 0.2))], fill=tone, width=5)

    def star(pen, x, y, r, a, tone):
        ring = []
        for turn_, reach in ((-2.2, 0.5), (-1.45, 0.78), (-0.72, 0.95), (0, 1.0), (0.72, 0.95), (1.45, 0.78), (2.2, 0.5)):
            ring += [(x + 0.26 * r * math.cos(a + turn_ - 0.36), y + 0.26 * r * math.sin(a + turn_ - 0.36)), (x + 0.62 * r * reach * math.cos(a + turn_ - 0.15), y + 0.62 * r * reach * math.sin(a + turn_ - 0.15)), (x + r * reach * math.cos(a + turn_), y + r * reach * math.sin(a + turn_)), (x + 0.62 * r * reach * math.cos(a + turn_ + 0.15), y + 0.62 * r * reach * math.sin(a + turn_ + 0.15))]
        pen.polygon(ring, fill=tone)
        for turn_ in (-1.45, -0.72, 0, 0.72, 1.45):
            pen.line([(x, y), (x + 0.8 * r * math.cos(a + turn_), y + 0.8 * r * math.sin(a + turn_))], fill=tuple(int(c * 0.72) for c in tone[:3]) + (255,), width=2)
        pen.line([(x, y), (x - 0.7 * r * math.cos(a), y - 0.7 * r * math.sin(a))], fill=(120, 30, 20, 255), width=4)

    def oval(pen, x, y, r, a, tone):
        side = np.array([-math.sin(a), math.cos(a)])
        way = np.array([math.cos(a), math.sin(a)])
        edge = [np.array([x, y]) + way * r * t + side * r * 0.36 * s * math.sin(math.pi * t**0.8) for s, ts in ((1, np.linspace(0, 1, 16)), (-1, np.linspace(1, 0, 16))) for t in ts]
        pen.polygon([tuple(p) for p in edge], fill=tone)
        spot = np.array([x, y])
        pen.polygon([tuple(p) for p in edge[:16]], fill=tuple(int(c * 0.86) for c in tone[:3]) + (255,))
        rib = tuple(min(int(c * 1.25) + 14, 255) for c in tone[:3]) + (255,)
        pen.line([tuple(spot - way * r * 0.14), tuple(spot + way * r * 0.95)], fill=rib, width=3)
        for t in np.linspace(0.12, 0.72, 6):
            for s in (-1, 1):
                reach = 0.30 * math.sin(math.pi * (t + 0.1) ** 0.8)
                pen.line([tuple(spot + way * r * t), tuple(spot + way * r * (t + 0.10) + side * s * r * reach * 0.6), tuple(spot + way * r * (t + 0.17) + side * s * r * reach)], fill=rib, width=1)

    mottle = 1 + 0.10 * tiling_noise(cell, 1.3, 77) + 0.05 * tiling_noise(cell, 0.6, 78)

    def laid(tile, shape, x, y, r, a, tone):
        """One leaf over the rest: blotched, lighter toward the light, browned at its rim, with its shade on those below."""
        reach = int(r * 1.15) + 12
        x0, y0 = int(x) - reach, int(y) - reach
        one = Image.new("RGBA", (2 * reach, 2 * reach), (0, 0, 0, 0))
        shape(ImageDraw.Draw(one), x - x0, y - y0, r, a, tone)
        pixels = np.asarray(one).astype(float)
        body = pixels[..., 3] / 255
        ys, xs = np.mgrid[0 : 2 * reach, 0 : 2 * reach]
        curl = 1 + 0.20 * np.sin((xs * math.cos(a + 1.1) + ys * math.sin(a + 1.1) - reach) / r * 2.4 + a * 3)
        rim = np.clip(ndimage.gaussian_filter(body, r * 0.05) * 2 - 0.95, 0, 1)
        shade = mottle[np.clip(ys + y0, 0, cell - 1), np.clip(xs + x0, 0, cell - 1)] * curl * (0.70 + 0.30 * rim)
        pixels[..., :3] = np.clip(pixels[..., :3] * shade[..., None], 0, 255)
        under = np.asarray(tile.crop((x0, y0, x0 + 2 * reach, y0 + 2 * reach))).astype(float)
        under[..., :3] *= (1 - 0.42 * np.roll(ndimage.gaussian_filter(body, 7), 9, 0))[..., None]
        below = Image.fromarray(under.astype(np.uint8))
        below.alpha_composite(Image.fromarray(pixels.astype(np.uint8)))
        tile.paste(below, (x0, y0))

    kinds = [(fan, 118, 58, [(238, 186, 38), (246, 204, 62), (222, 160, 28), (232, 196, 84)], 0.0), (fan, 100, 74, [(236, 178, 30), (250, 214, 80), (206, 176, 52), (226, 150, 24)], 0.4), (star, 104, 62, [(196, 38, 20), (222, 72, 22), (168, 24, 22), (234, 112, 30)], 0.2), (oval, 128, 34, [(206, 84, 24), (188, 48, 22), (222, 128, 36), (140, 92, 34)], 0.1)]
    for index, (shape, size, count, tones, bend) in enumerate(kinds):
        tile = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        pen = ImageDraw.Draw(tile)
        spine = [(30 + 900 * t, cell / 2 + 90 * math.sin(t * 2.6 + bend * 5) - 40 * t) for t in np.linspace(0, 1, 30)]
        pen.line(spine, fill=(74, 54, 38, 255), width=11, joint="curve")
        twigs = []
        for k in range(9):
            sx, sy = spine[4 + 3 * k if 4 + 3 * k < 30 else 29]
            a = (-1) ** k * rng.uniform(0.6, 1.1)
            tip = (sx + 270 * math.cos(a), sy + 270 * math.sin(a))
            bow = 34 * rng.uniform(-1, 1)
            pen.line([(sx + (tip[0] - sx) * t - math.sin(a) * bow * math.sin(math.pi * t), sy + (tip[1] - sy) * t + math.cos(a) * bow * math.sin(math.pi * t)) for t in np.linspace(0, 0.86, 9)], fill=(82, 60, 42, 255), width=4, joint="curve")
            twigs.append(((sx, sy), tip))
        for k in range(count):
            (ax, ay), (bx, by) = twigs[int(rng.integers(len(twigs)))]
            t = rng.uniform(0.2, 1.05)
            x, y = np.clip(ax + (bx - ax) * t + rng.normal(0, 26), 150, cell - 150), np.clip(ay + (by - ay) * t + rng.normal(0, 26), 150, cell - 150)
            tone = np.array(tones[int(rng.integers(4))]) * rng.uniform(0.78, 1.06)
            laid(tile, shape, x, y, size * rng.uniform(0.7, 1.1), rng.uniform(0, math.tau), tuple(int(min(c, 255)) for c in tone) + (255,))
        sheet.paste(tile, ((index % 2) * cell, (index // 2) * cell))
    pixels = np.asarray(sheet).astype(float) / 255
    cover = pixels[..., 3:]
    spread = ndimage.gaussian_filter(pixels[..., :3] * cover, (14, 14, 0)) / np.maximum(ndimage.gaussian_filter(cover, (14, 14, 0)), 1e-4)
    filled = pixels[..., :3] * cover + np.clip(spread, 0, 1) * (1 - cover)
    TARGET.mkdir(parents=True, exist_ok=True)
    painted_leaves = Image.fromarray((np.dstack([np.clip(filled, 0, 1), cover]) * 255).astype(np.uint8))
    painted_leaves.save(TARGET / "leaves.webp", quality=90, exact=True), painted_leaves.save(OUT / "hanokleaves.png")


def flower_mat():
    """Hwamunseok: a sedge mat woven on stone-weighted threads, with peonies and a border knotted in."""
    w, h = 1500, 2000
    drawing = Image.new("RGB", (w, h), ink("#d9bf85"))
    pen = ImageDraw.Draw(drawing)
    for inset, colour, wide in ((50, "#8f2f2a", 26), (92, "#2f5a45", 14), (190, "#8f2f2a", 8)):
        pen.rectangle([inset, inset, w - inset, h - inset], outline=ink(colour), width=wide)
    for k in range(60):
        for x, y in ((118 + k * 44, 148), (118 + k * 44, h - 148), (148, 118 + k * 44), (w - 148, 118 + k * 44)):
            if 115 < x < w - 115 and 115 < y < h - 115:
                pen.polygon([(x, y - 15), (x + 15, y), (x, y + 15), (x - 15, y)], fill=ink(("#8f2f2a", "#2c3d66", "#2f5a45")[k % 3]))

    def peony(cx, cy, r, colour):
        for k in range(8):
            a = k * math.tau / 8 + 0.4
            x, y = cx + 1.42 * r * math.cos(a), cy + 1.42 * r * math.sin(a)
            tip = (cx + 2.0 * r * math.cos(a), cy + 2.0 * r * math.sin(a))
            pen.polygon([(cx, cy), (x - 0.3 * r * math.sin(a), y + 0.3 * r * math.cos(a)), tip, (x + 0.3 * r * math.sin(a), y - 0.3 * r * math.cos(a))], fill=ink("#3c6a4c"))
        for ring, count, tone in ((0.78, 9, 0.85), (0.5, 7, 1.0), (0.24, 5, 1.18)):
            for k in range(count):
                a = k * math.tau / count + ring * 3
                x, y, s = cx + ring * r * math.cos(a), cy + ring * r * math.sin(a), r * (0.40 if ring > 0.3 else 0.26)
                pen.ellipse([x - s, y - s, x + s, y + s], fill=tuple(min(int(c * tone), 255) for c in ink(colour)), outline=ink("#5c1d1f"), width=4)
        pen.ellipse([cx - 0.16 * r, cy - 0.16 * r, cx + 0.16 * r, cy + 0.16 * r], fill=ink("#d9a63a"))

    peony(w / 2, h / 2, 210, "#a83a3c")
    for sx in (-1, 1):
        for sy in (-1, 1):
            peony(w / 2 + sx * 370, h / 2 + sy * 620, 104, "#b0494c")
            for k in range(3):
                x, y = w / 2 + sx * (150 + 95 * k), h / 2 + sy * (430 + 26 * k * (k - 1))
                pen.ellipse([x - 24, y - 24, x + 24, y + 24], fill=ink("#2c3d66"))
    reeds, threads = w // 3, h // 20
    woven = np.asarray(drawing.resize((reeds, threads * 2), Image.BOX).resize((w, h), Image.NEAREST)).astype(float) / 255
    y, x = np.mgrid[0:h, 0:w]
    rng = np.random.default_rng(81)
    straw = np.repeat(1 + 0.10 * rng.normal(size=(1, w // 6 + 1)), 6, 1)[:, :w]
    reed = 0.80 + 0.20 * np.abs(np.sin(x * math.pi / 6)) ** 0.6
    knot = np.exp(-(((y % 40) - 20) / 3.2) ** 2) * (0.5 + 0.5 * np.cos(x * math.tau / 12))
    save("hwamunseok_diff.jpg", np.clip(woven * (straw * reed * (1 - 0.30 * knot) * (1 + 0.06 * grain((h, w), 6, 3)))[..., None], 0, 1))
    save_normal("hwamunseok_nor.jpg", reed * 2 + knot, 0.5)
    save("hwamunseok_rough.jpg", np.full((h, w), 0.62) + 0.1 * knot)


def pea_gravel():
    """Smooth river pebbles, heaped a few deep so that no ground shows between them."""
    size, metres = 2048, 1.5
    rng = np.random.default_rng(64)
    count = 30000
    tones = np.array([rgb(code) for code in ("#b9b3a6", "#a9a49a", "#cbc3b1", "#928f89", "#bba98d", "#d8d2c4", "#7d7b78", "#a98f78")])
    height = np.full((size, size), -1.0)
    colour = np.full((size, size, 3), 0.5)
    long = rng.uniform(0.0085, 0.0155, count) * size / metres
    for k in range(count):
        a, b = long[k], long[k] * rng.uniform(0.68, 0.95)
        cx, cy, turn, sunk = *rng.uniform(0, size, 2), rng.uniform(0, math.pi), rng.uniform(0, 6) + 12 * k / count
        reach = int(a) + 2
        ys, xs = np.mgrid[int(cy) - reach : int(cy) + reach + 1, int(cx) - reach : int(cx) + reach + 1]
        dx, dy = xs - cx, ys - cy
        p, q = (dx * math.cos(turn) + dy * math.sin(turn)) / a, (dy * math.cos(turn) - dx * math.sin(turn)) / b
        inside = 1 - (np.abs(p) ** 2.3 + np.abs(q) ** 2.3)
        top = sunk + b * 0.62 * np.sqrt(np.clip(inside, 0, 1))
        rows, cols = ys % size, xs % size
        over = (inside > 0) & (top > height[rows, cols])
        tone = tones[rng.choice(8, p=(0.2, 0.19, 0.17, 0.13, 0.11, 0.09, 0.06, 0.05))] * rng.uniform(0.86, 1.1)
        vein = 1 + 0.018 * np.sin(q * rng.uniform(3, 9) + p * rng.uniform(-2, 2) + rng.uniform(0, 6))
        height[rows[over], cols[over]] = top[over]
        colour[rows[over], cols[over]] = tone * vein[over][:, None]
    hollow = ndimage.gaussian_filter(height, 9, mode="wrap") - height
    shade = np.clip(1.02 - 0.075 * np.clip(hollow, 0, 9), 0.42, 1.05)
    speck = 1 + 0.03 * rng.normal(size=(size, size))
    save("peagravel_diff.jpg", np.clip(colour * (shade * speck)[..., None], 0, 1))
    save_normal("peagravel_nor.jpg", ndimage.gaussian_filter(height, 0.8, mode="wrap") * 0.55, 1.0)
    save("peagravel_rough.jpg", np.clip(0.50 + 0.03 * np.clip(hollow, 0, 9), 0, 1))


if __name__ == "__main__":
    floor(), five_peaks(), mother_of_pearl(), lattice_paper(), name_board(), scroll(), lantern(), pouch(), leaves(), flower_mat(), pea_gravel()
    silk("navysilk", "#22335f", clouds, 1), silk("rosesilk", "#a8324a", clouds, 2), silk("jadesilk", "#3f7a68", clouds, 3), silk("goldsilk", "#c08a2c", clouds, 4), silk("creamsilk", "#e6dcc6", None, 5, 0.04)
    tinted("american_walnut_veneer", "hanokpine", "#8f6238", 0.7, 1.0)
    tinted("oak_veneer_01", "palepine", "#a9793f", 0.8, 1.0)
    tinted("clay_plaster", "hoebyeok", "#e2dac8", 0.97, 1.0)
    tinted("granite_tile_03", "palegranite", "#a39d92", 0.9, 1.0)
