"""Cloth, tiles, paintings, papercuts, cheese and straps for the chalet. The cow comes from herd_view.py."""

import math

import numpy as np
from make_textures import OUT, ROOT, SCANS, SERIF, aged_paper, blend, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy import ndimage

RNG = np.random.default_rng(103)
FRAKTUR = "/System/Library/Fonts/Supplemental/Luminari.ttf"


def canvas(wide, high, colour, factor=2):
    image = Image.new("RGB", (wide * factor, high * factor), colour)
    return image, ImageDraw.Draw(image)


def shrunk(image, wide, high):
    return np.asarray(image.resize((wide, high), Image.LANCZOS)).astype(float) / 255


def cow(high, flip=False):
    image = Image.open(ROOT.parent / "build" / "chalet" / "cow.png").convert("RGBA")
    image = image.crop(image.getbbox())
    image = image.resize((round(image.width * high / image.height), high), Image.LANCZOS)
    return ImageOps.mirror(image) if flip else image


def pines():
    """Stone pine fresh and aged, and larch for the floor, from one scan."""
    source = np.asarray(Image.open(OUT / "cabinplank_diff.jpg").convert("RGB")).astype(float) / 255
    tone = source.mean(-1) / source.mean()
    for name, colour, contrast in (("arve", "#dfbd92", 0.75), ("arvedeep", "#bd9164", 0.8), ("larch", "#ab8762", 0.9), ("sunburnt", "#6b4029", 1.0)):
        deep = np.clip(1 + (tone - 1) * contrast, 0.2, 1.6)[..., None]
        save(f"{name}_diff.jpg", rgb(colour) * deep ** np.array([0.85, 1.0, 1.2]))
        for channel in ("nor", "rough"):
            (OUT / f"{name}_{channel}.jpg").write_bytes((OUT / f"cabinplank_{channel}.jpg").read_bytes())


def gingham():
    source = np.asarray(Image.open(SCANS / "gingham_check_diff.jpg").convert("RGB")).astype(float) / 255
    white = np.clip((source[..., 0] - 0.12) / 0.8, 0, 1)[..., None]
    weave = source.mean(-1, keepdims=True) / np.maximum(ndimage.gaussian_filter(source.mean(-1, keepdims=True), (3, 3, 0)), 0.02)
    save("redcheck_diff.jpg", (rgb("#a01319") * (1 - white) + rgb("#f1e9dc") * white) * np.clip(weave, 0.7, 1.3))
    for channel in ("nor", "rough"):
        (OUT / f"redcheck_{channel}.jpg").write_bytes((SCANS / f"gingham_check_{channel}.jpg").read_bytes())


def star_flower(d, x, y, r, turn=0.0, petal=(244, 242, 232), heart=(214, 170, 52), leaf=(94, 122, 88)):
    """An edelweiss seen from above."""
    for ring, count, reach, wide, tone in ((0, 5, 1.0, 0.2, 0.9), (1, 6, 0.8, 0.18, 1.0)):
        for k in range(count):
            a = turn + math.tau * (k + 0.5 * ring) / count
            tip = (x + r * reach * math.cos(a), y + r * reach * math.sin(a))
            side = (-math.sin(a) * r * wide, math.cos(a) * r * wide)
            middle = (x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a))
            shape = [(x, y), (middle[0] + side[0], middle[1] + side[1]), tip, (middle[0] - side[0], middle[1] - side[1])]
            d.polygon(shape, fill=tuple(round(c * tone) for c in petal), outline=leaf)
    for k in range(7):
        a, reach = math.tau * k / 6, 0 if k == 6 else r * 0.19
        cx, cy, s = x + reach * math.cos(a), y + reach * math.sin(a), r * 0.105
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=heart, outline=(150, 112, 30))


def edelweiss_cloth():
    """The blue cloth herdsmen's shirts are cut from."""
    size = 1024
    image, d = canvas(size, size, (96, 132, 178))
    s = image.width
    for k in range(16):
        x = s * k / 16
        d.rectangle((x, 0, x + s / 90, s), fill=(222, 228, 232)), d.rectangle((x + s / 45, 0, x + s / 38, s), fill=(150, 44, 52))
    for i in range(4):
        for j in range(5):
            x, y = s * (i + 0.56 + 0.0 * j) / 4, s * (j + (0.25 if i % 2 else 0.75)) / 5
            for side in (-1, 1):
                d.line([(x, y), (x + side * s * 0.03, y + s * 0.06)], fill=(66, 98, 66), width=round(s * 0.005))
                d.ellipse((x + side * s * 0.03 - s * 0.012, y + s * 0.045, x + side * s * 0.03 + s * 0.012, y + s * 0.075), fill=(74, 108, 72))
            for shift in (-s, 0, s):
                star_flower(d, x, y + shift, s * 0.05, i + 0.4 * j)
    pattern = shrunk(image, size, size)
    warp = 0.5 + 0.5 * np.sin(np.arange(size) * math.tau / 4)
    threads = 0.9 + 0.1 * np.where((np.add.outer(np.arange(size), np.arange(size)) // 2) % 2, warp[None], warp[:, None])
    save("edelweisscloth_diff.jpg", pattern * threads[..., None] * (1 + 0.03 * tiling_noise(size, 0.4, 4))[..., None])
    save_normal("edelweisscloth_nor.jpg", threads * 6 + ndimage.gaussian_filter(pattern.mean(-1), 1.2) * 2, 0.7)
    save("edelweisscloth_rough.jpg", np.full((size, size), 0.86))


def peaks(d, wide, base, high, colour, seed, snow=None):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, wide, 60)
    ridge = sum(np.interp(xs, np.linspace(0, wide, 5 * 2**k), rng.random(5 * 2**k)) * 0.55**k for k in range(4)) / 2
    points = [(x, base - high * y) for x, y in zip(xs, ridge)]
    d.polygon([*points, (wide, base), (0, base)], fill=colour)
    if snow:
        level = base - high * 0.52
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if min(y0, y1) < level:
                d.polygon([(x0, y0), (x1, y1), (x1, max(y1, min(level, y1 + high * 0.22 * rng.random() + high * 0.05))), (x0, max(y0, min(level, y0 + high * 0.2)))], fill=snow)
    return points


def fir(d, x, y, high, colour):
    for k in range(5):
        top, wide = y - high * (1 - k * 0.17), high * (0.09 + 0.05 * k)
        d.polygon([(x, top), (x + wide, top + high * 0.3), (x - wide, top + high * 0.3)], fill=colour)
    d.rectangle((x - high * 0.02, y - high * 0.05, x + high * 0.02, y), fill=(60, 40, 26))


def little_house(d, x, y, s, wall=(96, 56, 32), roof=(62, 42, 34)):
    d.rectangle((x - s * 0.5, y - s * 0.28, x + s * 0.5, y), fill=(226, 218, 200)), d.rectangle((x - s * 0.5, y - s * 0.62, x + s * 0.5, y - s * 0.28), fill=wall)
    d.polygon([(x - s * 0.72, y - s * 0.56), (x, y - s * 0.98), (x + s * 0.72, y - s * 0.56)], fill=roof), d.polygon([(x - s * 0.5, y - s * 0.6), (x, y - s * 0.88), (x + s * 0.5, y - s * 0.6)], fill=wall)
    for k in (-1, 0, 1):
        d.rectangle((x + s * (k * 0.3 - 0.07), y - s * 0.52, x + s * (k * 0.3 + 0.07), y - s * 0.36), fill=(236, 226, 190), outline=(250, 246, 236), width=max(1, round(s * 0.015)))
        d.line([(x + s * (k * 0.3 - 0.09), y - s * 0.34), (x + s * (k * 0.3 + 0.09), y - s * 0.34)], fill=(196, 34, 30), width=max(1, round(s * 0.04)))


def herdsman(d, x, y, h):
    d.rectangle((x - h * 0.09, y - h * 0.42, x - h * 0.01, y), fill=(66, 46, 34)), d.rectangle((x + h * 0.02, y - h * 0.42, x + h * 0.1, y), fill=(66, 46, 34))
    d.polygon([(x - h * 0.13, y - h * 0.4), (x + h * 0.13, y - h * 0.4), (x + h * 0.11, y - h * 0.78), (x - h * 0.11, y - h * 0.78)], fill=(28, 26, 34))
    d.polygon([(x - h * 0.04, y - h * 0.4), (x + h * 0.04, y - h * 0.4), (x + h * 0.05, y - h * 0.78), (x - h * 0.05, y - h * 0.78)], fill=(236, 232, 222))
    d.ellipse((x - h * 0.065, y - h * 0.94, x + h * 0.065, y - h * 0.79), fill=(214, 164, 130)), d.pieslice((x - h * 0.075, y - h * 0.98, x + h * 0.075, y - h * 0.82), 180, 360, fill=(30, 26, 26))
    d.line([(x + h * 0.1, y - h * 0.68), (x + h * 0.27, y - h * 0.5), (x + h * 0.27, y)], fill=(110, 78, 48), width=max(2, round(h * 0.022)))


def poya():
    """The herd going up to the high pasture, painted on a long board as in Gruyère."""
    wide, high = 2560, 800
    image, d = canvas(wide, high, (150, 190, 216), 1)
    for y in range(round(high * 0.55)):
        t = y / (high * 0.55)
        d.line([(0, y), (wide, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip((104, 156, 202), (226, 230, 222))))
    peaks(d, wide, high * 0.62, high * 0.60, (134, 146, 166), 5, (244, 246, 248)), peaks(d, wide, high * 0.66, high * 0.40, (108, 134, 122), 12)
    path = lambda x: high * (0.93 - 0.26 * (x / wide) ** 1.15 + 0.022 * math.sin(x / 170))
    for band, colour in ((-0.13, (124, 158, 78)), (-0.03, (100, 142, 58)), (0.05, (86, 128, 48))):
        d.polygon([(x, path(x) + band * high) for x in range(0, wide + 20, 20)] + [(wide, high), (0, high)], fill=colour)
    rng = np.random.default_rng(8)
    for _ in range(34):
        x = rng.uniform(0, wide)
        fir(d, x, path(x) - high * rng.uniform(0.09, 0.19), high * rng.uniform(0.09, 0.17), tuple(int(c) for c in rng.integers((26, 62, 36), (46, 90, 52))))
    little_house(d, wide * 0.90, path(wide * 0.9) - high * 0.085, high * 0.27), little_house(d, wide * 0.115, path(wide * 0.11) - high * 0.14, high * 0.2)
    d.line([(x, path(x) + high * 0.012) for x in range(0, wide + 20, 20)], fill=(206, 180, 134), width=round(high * 0.045))
    for k in range(9):
        x, tall = wide * (0.075 + 0.088 * k), round(high * 0.150)
        beast = cow(tall, flip=True)
        tilt = beast.rotate(4 + k * 0.6, Image.BICUBIC, expand=True)
        spot = (round(x), round(path(x + beast.width / 2) - beast.height * 1.0))
        image.paste(tilt, spot, tilt)
        bell = (spot[0] + tilt.width * 0.85, spot[1] + tilt.height * 0.55)
        d.ellipse((bell[0] - 11, bell[1] - 8, bell[0] + 11, bell[1] + 16), fill=(206, 160, 66), outline=(120, 86, 30))
        if k in (0, 4):
            for j in range(9):
                a = math.tau * j / 9
                px, py = spot[0] + tilt.width * 0.9 + 14 * math.cos(a), spot[1] + 4 + 11 * math.sin(a)
                d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=((206, 40, 50), (240, 226, 120), (236, 236, 240))[j % 3])
    for x in (0.868, 0.05, 0.455):
        herdsman(d, wide * x, path(wide * x) + high * 0.02, high * 0.235)
    for _ in range(900):
        x = rng.uniform(0, wide)
        y = rng.uniform(path(x) + high * 0.05, high)
        r = rng.uniform(1.5, 4)
        d.ellipse((x - r, y - r, x + r, y + r), fill=[(246, 240, 226), (240, 206, 60), (206, 60, 80), (92, 96, 190)][rng.integers(4)])
    brushed = np.asarray(image.filter(ImageFilter.ModeFilter(5))).astype(float) / 255
    grain = ndimage.gaussian_filter(rng.normal(size=(high, wide)), (0.9, 9))
    save("poya.jpg", brushed * (1 + 0.45 * grain)[..., None] * np.array([0.98, 0.94, 0.84]))


def papercut():
    """Black paper folded once and cut: a procession up to a chalet under a tree of hearts."""
    wide, high = 1200, 900
    half = Image.new("L", (wide, high * 2), 255)
    d = ImageDraw.Draw(half)
    s = 2.0
    ink = 0

    def swirl(x, y, r, a0, a1, w):
        points = [(x + r * (1 - 0.72 * k / 40) * math.cos(math.radians(a0 + (a1 - a0) * k / 40)), y + r * (1 - 0.72 * k / 40) * math.sin(math.radians(a0 + (a1 - a0) * k / 40))) for k in range(41)]
        d.line(points, fill=ink, width=w, joint="curve")

    def leaf(x, y, long, wide_, a):
        c, n = math.cos(a), math.sin(a)
        shape = [(math.sin(math.pi * t) * wide_ * side, t * long) for side, ts in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for t in ts]
        d.polygon([(x + q * c - p * n, y + q * n + p * c) for p, q in shape], fill=ink)

    def heart(x, y, r, tone=ink):
        points = [(x + r * 0.062 * 16 * math.sin(t) ** 3, y - r * 0.062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, math.tau, 60)]
        d.polygon(points, fill=tone)

    H, W = high * 2, wide
    ground = H * 0.8
    d.polygon([(0, ground), (W * 0.3, ground - 30), (W * 0.6, ground + 20), (W, ground - 10), (W, ground + 46), (0, ground + 46)], fill=ink)
    d.rectangle((0, H * 0.12, 26, ground), fill=ink)
    rng = np.random.default_rng(6)
    for k in range(15):
        y, reach = H * (0.13 + 0.035 * k), 90 + 400 * math.sin(math.pi * min(1, (k + 1.6) / 15)) ** 0.8
        points = [(0, y + 90), (reach * 0.4, y + 40), (reach * 0.8, y + 12), (reach, y - 14)]
        d.line(points, fill=ink, width=11, joint="curve")
        for j in range(1, 11):
            t = j / 10
            x, yy = reach * t, y + 90 * (1 - t) ** 1.4 - 10 * t
            leaf(x, yy, 58, 13, -1.1 + 0.5 * rng.random()), leaf(x, yy, 54, 12, 1.0 + 0.5 * rng.random())
        if k % 3 == 1:
            heart(reach + 34, y - 20, 36), heart(reach + 34, y - 18, 17, 255)
    beast = cow(280).split()[3].point(lambda a: 0 if a > 128 else 255)
    for k in range(2):
        at = (round(W * (0.31 + 0.34 * k)), round(ground - 288 + 16 * k))
        half.paste(0, at, ImageOps.invert(beast))
        d.ellipse((at[0] + 40, at[1] + 118, at[0] + 82, at[1] + 176), fill=ink), heart(at[0] + 235, at[1] + 104, 38, 255)
        for j in range(5):
            leaf(at[0] + 130 + 44 * j, at[1] + 150, 34, 7, math.radians(72 * j)) if j % 2 == 0 else None
    base = H * 0.45
    x0, x1 = W * 0.60, W * 0.92
    d.rectangle((x0, base - 150, x1, base), fill=ink), d.polygon([(x0 - 60, base - 140), ((x0 + x1) / 2, base - 300), (x1 + 60, base - 140)], fill=ink)
    d.polygon([(x0 - 130, base + 40), (x1 + 130, base), (x1 + 130, base + 26), (x0 - 130, base + 70)], fill=ink)
    d.line([(x1 + 120, base + 10), (x1 + 60, ground - 60), (x1 + 40, ground)], fill=ink, width=20)
    for row in range(2):
        for k in range(4):
            x = x0 + 44 + (x1 - x0 - 76) * k / 3.4
            d.rectangle((x, base - 128 + 66 * row, x + 38, base - 86 + 66 * row), fill=255), d.line([(x + 19, base - 128 + 66 * row), (x + 19, base - 86 + 66 * row)], fill=ink, width=6)
    heart((x0 + x1) / 2, base - 206, 34, 255)
    d.rectangle((0, H * 0.94, W, H * 0.965), fill=ink)
    for k in range(9):
        x = W * (k + 0.5) / 9
        swirl(x, H * 0.905, 58, 90, 480, 13), heart(x + 62, H * 0.90, 24)
        d.line([(x, ground + 30), (x + 20, H * 0.945)], fill=ink, width=12)
    for k in range(26):
        x = W * k / 25
        d.polygon([(x - 22, H * 0.962), (x + 22, H * 0.962), (x, H * 0.99)], fill=ink)
    sheet = Image.new("L", (W * 2, H), 255)
    sheet.paste(half, (W, 0)), sheet.paste(ImageOps.mirror(half), (0, 0))
    cut = shrunk(sheet, 1600, 1200)
    paper = np.ones((1200, 1600, 3)) * np.array([0.90, 0.87, 0.79]) * (1 + 0.02 * ndimage.gaussian_filter(RNG.normal(size=(1200, 1600)), 1.2) * 3)[..., None]
    shade = ndimage.shift(ndimage.gaussian_filter(1 - cut, 4), (5, 4))
    save("papercut.jpg", blend(paper * (1 - 0.3 * shade[..., None]), np.array([0.02, 0.02, 0.022]), 1 - cut))


def stove_tiles():
    """Blue and manganese pictures on white glaze, one scene to a tile."""
    blue, deep = (46, 82, 146), (24, 44, 96)
    for index in range(4):
        size = 512
        image, d = canvas(size, size, (238, 236, 226))
        s = image.width
        d.rectangle((s * 0.03, s * 0.03, s * 0.97, s * 0.97), outline=blue, width=14), d.ellipse((s * 0.12, s * 0.12, s * 0.88, s * 0.88), outline=deep, width=10)
        for k in range(4):
            x, y = s * (0.115 + 0.77 * (k % 2)), s * (0.115 + 0.77 * (k // 2))
            for j in range(6):
                a = math.tau * j / 6
                d.ellipse((x + 40 * math.cos(a) - 21, y + 40 * math.sin(a) - 21, x + 40 * math.cos(a) + 21, y + 40 * math.sin(a) + 21), fill=blue)
            d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=(206, 156, 60))
        inner, pen = canvas(size, size, (238, 236, 226))
        wash = lambda t: tuple(round(238 + (c - 238) * t) for c in blue)
        for k, (level, high, tone) in enumerate(((0.62, 0.42, 0.25), (0.68, 0.26, 0.45))):
            peaks(pen, s, s * level, s * high, wash(tone), 20 + index * 3 + k)
        pen.rectangle((0, s * 0.66, s, s), fill=wash(0.32)), pen.line([(0, s * 0.68), (s, s * 0.66)], fill=blue, width=8)
        if index in (0, 2):
            beast = cow(round(s * 0.34), flip=index == 2)
            tone = np.asarray(beast.convert("L")).astype(float)[..., None] / 255
            colour = np.array(deep) * (1 - tone) + np.array((238, 236, 226)) * np.clip(tone * 1.25, 0, 1)
            pasted = Image.fromarray(np.dstack([np.clip(colour, 0, 255), np.asarray(beast)[..., 3]]).astype(np.uint8), "RGBA")
            inner.paste(pasted, (round(s * 0.24), round(s * 0.42)), pasted)
        elif index == 1:
            little_house(pen, s * 0.54, s * 0.78, s * 0.42, blue, deep), fir(pen, s * 0.26, s * 0.8, s * 0.34, deep)
        else:
            star_flower(pen, s * 0.5, s * 0.46, s * 0.22, 0.3, (250, 249, 242), (206, 156, 60), deep)
            pen.line([(s * 0.5, s * 0.64), (s * 0.49, s * 0.84)], fill=deep, width=14)
        hole = Image.new("L", image.size, 0)
        ImageDraw.Draw(hole).ellipse((s * 0.13, s * 0.13, s * 0.87, s * 0.87), fill=255)
        image.paste(inner, (0, 0), hole)
        soft = ndimage.gaussian_filter(shrunk(image, size, size), (0.9, 0.9, 0))
        crazing = np.clip(ndimage.gaussian_filter(np.abs(tiling_noise(size, 1.6, 50 + index)) < 0.02, 0.5) * 1.0, 0, 1)
        save(f"stovetile{index}.jpg", soft * (1 - 0.09 * crazing + 0.012 * tiling_noise(size, 1.4, 60 + index))[..., None])


def bell_strap():
    """Black leather stitched with flowers between red and white borders; runs up the image."""
    wide, long = 256, 2048
    image, d = canvas(wide, long, (20, 17, 16))
    w, h = image.size
    for x0, x1, colour in ((0.0, 0.07, (196, 30, 30)), (0.07, 0.12, (238, 230, 210)), (0.88, 0.93, (238, 230, 210)), (0.93, 1.0, (196, 30, 30))):
        d.rectangle((w * x0, 0, w * x1, h), fill=colour)
    count = 14
    for k in range(count):
        y = h * (k + 0.5) / count
        for side in (-1, 1):
            d.line([(w / 2, y), (w / 2 + side * w * 0.22, y + h / count * 0.36), (w / 2 + side * w * 0.12, y + h / count * 0.5)], fill=(76, 140, 66), width=12, joint="curve")
            d.ellipse((w / 2 + side * w * 0.24 - 28, y + h / count * 0.26, w / 2 + side * w * 0.24 + 28, y + h / count * 0.40), fill=(88, 156, 74))
        if k % 2:
            star_flower(d, w / 2, y, w * 0.2, 0.3)
        else:
            for j in range(8):
                a = math.tau * j / 8
                x, yy = w / 2 + w * 0.12 * math.cos(a), y + w * 0.12 * math.sin(a)
                d.ellipse((x - 27, yy - 27, x + 27, yy + 27), fill=(210, 36, 44) if k % 4 else (70, 110, 200), outline=(250, 200, 190), width=4)
            d.ellipse((w / 2 - 24, y - 24, w / 2 + 24, y + 24), fill=(244, 200, 60))
    pattern = shrunk(image, wide, long)
    stitches = 1 + 0.12 * np.sin(np.add.outer(np.arange(long) * 1.1, np.arange(wide) * 1.3))
    save("bellstrap_diff.jpg", pattern * stitches[..., None])
    save_normal("bellstrap_nor.jpg", pattern.mean(-1) * 5 + stitches * 1.5, 0.6), save("bellstrap_rough.jpg", 0.75 - 0.25 * (pattern.mean(-1) < 0.15))


def cowhide():
    size = 1024
    patches = tiling_noise(size, 2.1, 17) + 0.25 * tiling_noise(size, 1.3, 18)
    hair = ndimage.gaussian_filter(RNG.normal(size=(size, size)), (11, 0.7), mode="wrap")
    hair /= hair.std()
    ragged = patches + 0.12 * hair
    brown = np.clip((ragged - 0.12) * 5, 0, 1)
    tone = blend(np.ones((size, size, 3)) * rgb("#e9dfcd"), rgb("#7a341a"), brown) * (1 + 0.10 * hair[..., None])
    save("cowhide_diff.jpg", tone), save_normal("cowhide_nor.jpg", hair, 0.35), save("cowhide_rough.jpg", 0.72 + 0.03 * hair)


def cheese():
    size = 1024
    soft, fine = tiling_noise(size, 1.9, 31), tiling_noise(size, 0.8, 32, 12)
    paste = np.ones((size, size, 3)) * rgb("#e8c873") * (1 + 0.025 * soft + 0.012 * fine)[..., None]
    y, x = np.mgrid[0:size, 0:size]
    depth = np.zeros((size, size))
    rng = np.random.default_rng(5)
    for _ in range(46):
        cx, cy, r = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(12, 62) ** 1.0
        dx, dy = (x - cx + size / 2) % size - size / 2, (y - cy + size / 2) % size - size / 2
        depth = np.maximum(depth, np.sqrt(np.clip(1 - (dx**2 + (dy * rng.uniform(1, 1.4)) ** 2) / r**2, 0, 1)) * r / 62)
    save("emmental_diff.jpg", paste * (1 - 0.30 * depth[..., None] ** 0.7) * np.where(depth[..., None] > 0, np.array([1.0, 0.95, 0.86]), 1)), save_normal("emmental_nor.jpg", -depth * 26, 1.1), save("emmental_rough.jpg", 0.42 + 0.12 * (depth > 0))
    rind = np.ones((size, size, 3)) * rgb("#b0742e") * (1 + 0.10 * tiling_noise(size, 1.5, 33) + 0.07 * tiling_noise(size, 0.6, 34, 30))[..., None]
    weave = 0.5 * np.sin(x * math.tau / 16) * np.sin(y * math.tau / 16)
    save("cheeserind_diff.jpg", rind * (1 + 0.05 * weave)[..., None]), save_normal("cheeserind_nor.jpg", weave * 1.4 + 0.5 * tiling_noise(size, 1.0, 35, 20), 0.5), save("cheeserind_rough.jpg", np.full((size, size), 0.62))


def bread():
    size = 1024
    crackle, flour = tiling_noise(size, 1.7, 41), tiling_noise(size, 1.2, 42)
    crack = np.exp(-((crackle / 0.10) ** 2))
    crust = blend(np.ones((size, size, 3)) * rgb("#8a4a1c") * (1 + 0.16 * tiling_noise(size, 1.4, 43))[..., None], rgb("#d8a462"), np.clip(crack, 0, 1) * 0.85)
    dust = np.clip(flour * 0.5 + 0.1, 0, 0.75) * (0.7 + 0.3 * RNG.random((size, size)))
    save("ruchbrot_diff.jpg", blend(crust, rgb("#ecdcc0"), dust)), save_normal("ruchbrot_nor.jpg", -crack * 3 + 0.5 * tiling_noise(size, 1.1, 44), 0.9), save("ruchbrot_rough.jpg", np.full((size, size), 0.85))
    pores = np.clip(tiling_noise(size, 0.9, 45, 14) - 0.7, 0, 1)
    crumb = np.ones((size, size, 3)) * rgb("#d9c096") * (1 - 0.35 * pores)[..., None]
    save("breadcrumb.jpg", crumb)


def rose(d, x, y, r, colour, light):
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        d.ellipse((x + r * 0.55 * math.cos(a) - r * 0.55, y + r * 0.55 * math.sin(a) - r * 0.55, x + r * 0.55 * math.cos(a) + r * 0.55, y + r * 0.55 * math.sin(a) + r * 0.55), fill=colour)
        d.arc((x + r * 0.55 * math.cos(a) - r * 0.45, y + r * 0.55 * math.sin(a) - r * 0.45, x + r * 0.55 * math.cos(a) + r * 0.45, y + r * 0.55 * math.sin(a) + r * 0.45), 200, 330, fill=light, width=max(2, round(r * 0.09)))
    for t, tone in ((0.42, light), (0.3, colour), (0.17, (244, 206, 90))):
        d.ellipse((x - r * t, y - r * t, x + r * t, y + r * t), fill=tone)


def painted_panels():
    """Farmhouse painting for the dresser and the bed: a jug of flowers, and a long garland."""
    def leaves(d, points, r):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            a = math.atan2(y1 - y0, x1 - x0)
            for side in (-1, 1):
                b = a + side * 0.9
                tip, wide = (x0 + r * 1.8 * math.cos(b), y0 + r * 1.8 * math.sin(b)), r * 0.42
                middle = ((x0 + tip[0]) / 2, (y0 + tip[1]) / 2)
                d.polygon([(x0, y0), (middle[0] - wide * math.sin(b), middle[1] + wide * math.cos(b)), tip, (middle[0] + wide * math.sin(b), middle[1] - wide * math.cos(b))], fill=(70, 116, 66))
                d.line([(x0, y0), tip], fill=(150, 184, 120), width=max(2, round(r * 0.07)))
    red, pink, blue, cream = (176, 34, 38), (238, 150, 140), (54, 84, 150), (240, 228, 200)

    def finished(name, image, wide, high):
        art = shrunk(image, wide, high)
        grain = ndimage.gaussian_filter(RNG.normal(size=(high, wide)), (14, 0.8))
        worn = np.clip(tiling_noise(1024, 1.3, len(name))[:high, :wide] - 2.0, 0, 1)
        save(name, blend(art * (1 + 0.9 * grain)[..., None], rgb("#8a6238"), worn))
    for name, field in (("paintedpanel", (30, 62, 74)), ("paintedpanel2", (92, 26, 24))):
        image, d = canvas(512, 800, field)
        w, h = image.size
        d.rectangle((w * 0.05, h * 0.03, w * 0.95, h * 0.97), outline=(206, 170, 96), width=10)
        for side in (-1, 1):
            leaves(d, [(w / 2 + side * w * 0.27 * math.sin(t * 2.6), h * (0.70 - 0.52 * t)) for t in np.linspace(0, 1, 8)], 46)
        leaves(d, [(w / 2, h * (0.7 - 0.55 * t)) for t in np.linspace(0, 1, 7)], 42)
        for x, y, r, c, l in ((0.5, 0.2, 96, red, pink), (0.27, 0.36, 78, blue, (176, 196, 232)), (0.73, 0.36, 78, blue, (176, 196, 232)), (0.5, 0.45, 110, red, pink), (0.24, 0.55, 62, cream, (206, 170, 96)), (0.76, 0.55, 62, cream, (206, 170, 96))):
            rose(d, w * x, h * y, r, c, l)
        d.polygon([(w * 0.36, h * 0.68), (w * 0.64, h * 0.68), (w * 0.7, h * 0.8), (w * 0.6, h * 0.9), (w * 0.4, h * 0.9), (w * 0.3, h * 0.8)], fill=cream), d.line([(w * 0.33, h * 0.79), (w * 0.67, h * 0.79)], fill=blue, width=16)
        finished(f"{name}.jpg", image, 512, 800)
    image, d = canvas(1024, 256, (30, 62, 74))
    w, h = image.size
    leaves(d, [(w * t, h * (0.5 + 0.2 * math.sin(t * math.tau * 2))) for t in np.linspace(0.02, 0.98, 19)], 48)
    for k in range(7):
        t = (k + 0.5) / 7
        rose(d, w * t, h * (0.5 + 0.16 * math.sin(t * math.tau * 2)), 92 if k % 2 else 112, blue if k % 2 else red, (176, 196, 232) if k % 2 else pink)
    finished("paintedgarland.jpg", image, 1024, 256)


def clock_face():
    image, d = canvas(512, 512, (62, 34, 18))
    s = image.width
    for r, colour in ((0.49, (44, 24, 14)), (0.47, (86, 48, 26)), (0.25, (54, 30, 17))):
        d.ellipse((s * (0.5 - r), s * (0.5 - r), s * (0.5 + r), s * (0.5 + r)), fill=colour)
    for k, numeral in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        a = math.tau * k / 12
        word = Image.new("L", (240, 170), 0)
        ImageDraw.Draw(word).text((120, 85), numeral, font=ImageFont.truetype(SERIF, 104), fill=255, anchor="mm", stroke_width=4)
        turned_word = word.rotate(-math.degrees(a), Image.BICUBIC, expand=True)
        image.paste((238, 228, 204), (round(s * (0.5 + 0.36 * math.sin(a)) - turned_word.width / 2), round(s * (0.5 - 0.36 * math.cos(a)) - turned_word.height / 2)), turned_word)
    save("cuckoodial.jpg", shrunk(image, 512, 512))


def chocolate():
    image, d = canvas(768, 384, (170, 22, 30))
    w, h = image.size
    d.rectangle((0, h * 0.72, w, h), fill=(116, 12, 20))
    peaks(d, w, h * 0.74, h * 0.62, (214, 222, 236), 9, (255, 255, 255))
    d.rectangle((0, h * 0.72, w, h), fill=(116, 12, 20)), d.line([(0, h * 0.725), (w, h * 0.725)], fill=(222, 180, 96), width=12)
    d.text((w / 2, h * 0.855), "Alpenmilch Schokolade", font=ImageFont.truetype(FRAKTUR, 112), fill=(240, 214, 150), anchor="mm")
    beast = cow(round(h * 0.4))
    image.paste(beast, (round(w * 0.58), round(h * 0.33)), beast)
    save("chocolatewrap.jpg", shrunk(image, 768, 384))


def guest_book():
    wide, high = 900, 1200
    image = Image.new("RGB", (wide, high), (236, 228, 206))
    d = ImageDraw.Draw(image)
    hand = "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc"
    d.text((wide / 2, 90), "Gästebuch", font=ImageFont.truetype(FRAKTUR, 84), fill=(110, 26, 26), anchor="mm")
    for k, line in enumerate(("Eiger, Mönch und Jungfrau", "zum Frühstück! Nur der Kuckuck", "schläft nie.", "", "Merci vilmal für das Fondue.", "Wer das Brot verliert, singt.", "", "3 Tage Sonne, 41 Kühe gezählt.")):
        d.text((90, 230 + 100 * k), line, font=ImageFont.truetype(hand, 56), fill=((28, 34, 84), (50, 34, 24))[k > 3], anchor="ls")
    save("gaestebuch.jpg", aged_paper(image, 3, 0.04))


def sawn_log():
    size = 768
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size * 2 - 1
    grain = np.asarray(Image.fromarray((RNG.random((size, size)) * 255).astype(np.uint8))).astype(float) / 255
    wander = sum(ndimage.gaussian_filter(RNG.standard_normal((size, size)), s, mode="wrap") * s * a for s, a in ((90, 0.10), (30, 0.018)))
    x, y = x + 0.09, y - 0.05
    radius, angle = np.hypot(x, y * 1.06) + wander, np.arctan2(y, x)
    ring = (radius * 27 + 0.8 * np.sin(radius * 19)) % 1
    paint = rgb("#dcb685") * (1 - 0.34 * np.clip(ring, 0, 1)[..., None] ** 4) * (0.94 + 0.08 * grain[..., None])
    paint = blend(paint, rgb("#b98352"), np.clip((0.42 - radius) / 0.10, 0, 1) * 0.55)
    for turn, reach in ((0.7, 0.95), (2.5, 0.55), (-1.6, 0.75), (-2.6, 0.4)):
        off = np.abs(np.angle(np.exp(1j * (angle - turn - 0.05 * np.sin(radius * 14))))) * radius
        paint = blend(paint, rgb("#5e3a20"), np.clip(1 - off / (0.004 + 0.012 * radius), 0, 1) * np.clip((reach - radius) * 12, 0, 1))
    save("sawnlog.jpg", blend(paint, rgb("#4a3120"), np.clip((radius - 0.93) / 0.03, 0, 1)))


if __name__ == "__main__":
    for make in (pines, gingham, edelweiss_cloth, poya, papercut, stove_tiles, bell_strap, cowhide, cheese, bread, painted_panels, clock_face, chocolate, guest_book, sawn_log):
        make()
