# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Everything painted, woven or raked in the ryokan: gold-leaf doors, scroll, kimono, bedding, signs, gravel and moss."""

import math
import random

import numpy as np
from make_textures import OUT, ROOT, rgb, save, save_normal, tiling_noise, tinted
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from ryokan_plan import RAKED
from scipy import ndimage

BRUSH = str(ROOT / "press" / "brush.ttf")
INK = (26, 23, 22)


def grain(shape, scale, seed):
    """Smooth noise from 0 to 1 for a picture of any shape."""
    rng = np.random.default_rng(seed)
    field = ndimage.gaussian_filter(rng.normal(size=shape), scale, mode="wrap")
    return (field - field.min()) / np.ptp(field)


def painted(image, name, shade=None, quality=93):
    pixels = np.asarray(image.convert("RGB")).astype(float) / 255
    save(name, pixels if shade is None else pixels * shade[..., None], quality)


def blossom(pen, x, y, r, turn, petal, heart, outline=None):
    for k in range(5):
        a = turn + k * math.tau / 5
        ring = []
        for t in np.linspace(0, 1, 22):
            side = -1 + 2 * t
            reach = r * (0.32 + 0.68 * math.cos(side * 1.25) ** 0.55 - 0.16 * math.exp(-((side / 0.16) ** 2)))
            ring.append((x + reach * math.cos(a + side * 0.56), y + reach * math.sin(a + side * 0.56)))
        pen.polygon([(x, y), *ring], fill=petal, outline=outline)
    for k in range(10):
        a = turn + k * math.tau / 10
        tip = (x + r * 0.42 * math.cos(a), y + r * 0.42 * math.sin(a))
        pen.line([(x, y), tip], fill=heart, width=max(1, int(r * 0.03)))
        pen.ellipse([tip[0] - r * 0.045, tip[1] - r * 0.045, tip[0] + r * 0.045, tip[1] + r * 0.045], fill=heart)


def stroke(pen, points, widths, fill):
    """A brush mark: circles of changing size along a smooth line."""
    points = np.array(points, float)
    steps = np.linspace(0, len(points) - 1, 60 * len(points))
    xs, ys = (ndimage.map_coordinates(ndimage.spline_filter1d(points[:, k], 3), [steps], order=3, mode="nearest", prefilter=False) for k in (0, 1))
    for x, y, w in zip(xs, ys, np.interp(steps, np.linspace(0, len(points) - 1, len(widths)), widths)):
        pen.ellipse([x - w, y - w, x + w, y + w], fill=fill)


def crane(pen, x, y, size, facing=1, lift=0.0):
    """A red-crowned crane in flight, neck stretched and legs trailing."""
    white, black, red = (246, 241, 230), (30, 28, 32), (190, 36, 28)
    at = lambda u, v: (x + facing * size * (u * math.cos(lift) - v * math.sin(lift)), y + size * (u * math.sin(lift) + v * math.cos(lift)))
    for side, reach in ((1, 0.92), (-1, 1.0)):
        root, tip = (0.02 if side < 0 else -0.06), 0.34 * side
        for k in range(15):
            t = k / 14
            base = (0.16 - 0.42 * t, -0.05 * reach)
            spread = 0.62 + 0.42 * math.sin(t * 2.4)
            end = (base[0] - 0.36 * t - 0.05 + root, -reach * spread * (1 - 0.35 * t) if side < 0 else -reach * spread * 0.7 * (1 - 0.5 * t))
            tone = black if t > 0.72 else white
            pen.polygon([at(base[0] + 0.028, base[1]), at(end[0] + 0.035, end[1] + 0.03), at(end[0], end[1]), at(end[0] - 0.03, end[1] + 0.05), at(base[0] - 0.03, base[1])], fill=tone, outline=(198, 186, 160) if tone == white else (12, 12, 16))
    for v in (-0.012, 0.012):
        pen.line([at(-0.3, 0.02 + v), at(-0.86, 0.09 + v)], fill=black, width=max(2, int(size * 0.012)))
    pen.polygon([at(0.28, -0.03), at(0.12, -0.1), at(-0.16, -0.08), at(-0.36, 0.0), at(-0.18, 0.09), at(0.1, 0.09)], fill=white, outline=(198, 186, 160))
    stroke(pen, [at(0.22, 0.0), at(0.4, 0.0), at(0.56, -0.05), at(0.72, -0.08)], [size * 0.05, size * 0.032, size * 0.026, size * 0.03], black)
    pen.ellipse([*at(0.72 - 0.045 * facing, -0.12), *at(0.72 + 0.045 * facing, -0.045)] if facing > 0 else [*at(0.72 + 0.045, -0.12), *at(0.72 - 0.045, -0.045)], fill=white)
    pen.polygon([at(0.7, -0.115), at(0.745, -0.118), at(0.755, -0.095), at(0.7, -0.09)], fill=red)
    pen.polygon([at(0.755, -0.095), at(0.93, -0.075), at(0.755, -0.066)], fill=(120, 112, 84))


def pine(pen, x, y, size, rng):
    """Needle clouds on a bent trunk, as the Kano painters drew them."""
    path = [(x, y)]
    for k in range(7):
        path.append((path[-1][0] + size * rng.uniform(-0.16, 0.2), path[-1][1] - size * rng.uniform(0.09, 0.16)))
    stroke(pen, path, [size * 0.055, size * 0.045, size * 0.03, size * 0.014], (66, 42, 30))
    stroke(pen, [(px - size * 0.014, py) for px, py in path], [size * 0.022, size * 0.016, size * 0.01, size * 0.004], (104, 70, 46))
    pads = []
    for k in range(2, 8):
        px, py = path[k]
        for side in (-1, 1):
            if rng.random() < 0.85:
                ex, ey = px + side * size * rng.uniform(0.16, 0.42), py - size * rng.uniform(-0.03, 0.07)
                stroke(pen, [(px, py), ((px + ex) / 2, (py + ey) / 2 + size * 0.02), (ex, ey)], [size * 0.016, size * 0.008], (66, 42, 30))
                pads.append((ex, ey, size * rng.uniform(0.13, 0.22)))
    pads.append((*path[-1], size * 0.2))
    for px, py, r in sorted(pads, key=lambda p: p[1]):
        lumps = [(px + r * u, py - r * 0.34 * (1 - abs(u))) for u in np.linspace(-0.8, 0.8, 6)]
        for lx, ly in lumps:
            pen.ellipse([lx - r * 0.36, ly - r * 0.3, lx + r * 0.36, ly + r * 0.22], fill=(28, 62, 44))
        for lx, ly in lumps:
            for a in np.linspace(math.pi, math.tau, 26):
                pen.line([(lx, ly + r * 0.1), (lx + r * 0.36 * math.cos(a), ly + r * 0.1 + r * 0.36 * math.sin(a))], fill=rng.choice(((52, 98, 62), (70, 118, 70), (36, 78, 52))), width=max(1, int(size * 0.0028)))


def golden_doors():
    """Four sliding doors, 4.55 by 2.4 metres, papered in gold leaf."""
    w, h, rng = 4096, 2160, random.Random(8)
    leaf = 184
    tone = np.zeros((h, w))
    shades = np.random.default_rng(3).normal(size=(h // leaf + 2, w // leaf + 2))
    for j in range(h // leaf + 1):
        for i in range(w // leaf + 1):
            tone[j * leaf : (j + 1) * leaf, i * leaf : (i + 1) * leaf] = shades[j, i]
    seams = np.minimum(np.abs((np.arange(w) % leaf) - leaf / 2), leaf / 2)[None] , np.minimum(np.abs((np.arange(h) % leaf) - leaf / 2), leaf / 2)[:, None]
    lap = np.exp(-((leaf / 2 - seams[0]) / 5) ** 2) + np.exp(-((leaf / 2 - seams[1]) / 5) ** 2)
    base = rgb("#c99c43")[None, None] * (1 + 0.045 * tone + 0.07 * lap + 0.13 * (grain((h, w), 60, 1) - 0.5) + 0.12 * (grain((h, w), 3, 2) - 0.5))[..., None]
    image = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    pen = ImageDraw.Draw(image)
    pen.ellipse([2760, 210, 3300, 750], fill=(186, 52, 34))
    ridge = lambda seed, low, tall: [(x, low - tall * float(np.interp(x, np.linspace(0, w, 40), np.random.default_rng(seed).random(40) ** 1.6))) for x in range(0, w + 40, 40)]
    for seed, low, tall, fill in ((4, 1290, 330, (176, 146, 92)), (5, 1470, 300, (112, 122, 98)), (6, 1610, 220, (62, 92, 84))):
        pen.polygon([(0, h), *ridge(seed, low, tall), (w, h)], fill=fill)
    pen.rectangle([0, 1640, w, h], fill=(34, 66, 92))
    for row in range(12):
        y = 1660 + row * 46
        for i in range(-1, w // 150 + 2):
            x = i * 150 + (row % 2) * 75
            for k, tint in enumerate(((210, 214, 200), (46, 86, 116), (196, 204, 192), (38, 74, 104))):
                r = 74 - k * 17
                pen.pieslice([x - r, y - r + 40, x + r, y + r + 40], 180, 360, fill=tint)
    for cx, cy, wide in ((520, 1180, 760), (2050, 640, 620), (3560, 1290, 700), (1400, 330, 560), (3750, 480, 520), (2650, 1560, 620)):
        for k in range(9):
            x, y, r = cx + wide * (k / 8 - 0.5), cy + 34 * math.sin(k * 2.2), 56 + 26 * math.sin(k * 1.7 + cx)
            pen.rounded_rectangle([x - r * 1.9, y - r * 0.62, x + r * 1.9, y + r * 0.62], int(r * 0.6), fill=(214, 172, 88))
        pen.line([(cx - wide * 0.6, cy + 38), (cx + wide * 0.6, cy + 38)], fill=(176, 134, 58), width=5)
    pine(pen, 420, 1830, 1500, rng), pine(pen, 3700, 1880, 1300, rng)
    for x, y, size, facing, lift in ((1500, 900, 420, 1, -0.12), (2130, 1130, 360, 1, -0.05), (1880, 480, 300, 1, -0.2), (2700, 900, 330, -1, -0.1)):
        crane(pen, x, y, size, facing, lift)
    for _ in range(70):
        x, y = rng.uniform(0, w), rng.uniform(100, 1600)
        blossom(pen, x, y, rng.uniform(9, 22), rng.uniform(0, 6), (244, 214, 208), (190, 90, 90))
    wear = 1 - 0.1 * np.clip(grain((h, w), 24, 7) - 0.62, 0, 1) * 5
    painted(image, "goldendoors.jpg", wear)


def scroll():
    """Fuji in ink with a red sun, under a branch in flower, on silk."""
    w, h, rng = 900, 2000, random.Random(3)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    paper = rgb("#e9dfc8")[None, None] * (0.95 + 0.07 * grain((h, w), 40, 5) + 0.05 * grain((h, w), 1.2, 6))[..., None]
    apart = np.abs(x[0] - 470)
    edge = 790 + 400 * (1 - np.exp(-np.maximum(apart - 42, 0) / 215)) + 9 * np.sin(x[0] / 13) * (apart < 46) + 10 * (grain((1, w), 5, 8)[0] - 0.5)
    depth = (y - edge[None]) / 420
    fan = (x - 470) / (60 + np.maximum(y - 780, 0) * 1.1)
    ribs = np.interp(fan, np.linspace(-2, 2, 160), ndimage.gaussian_filter1d(np.random.default_rng(5).random(160), 1.1))
    ribs = (ribs - ribs.min()) / np.ptp(ribs)
    bare = np.clip((depth - 0.16 - 0.55 * ribs) * 9, 0, 1)
    ink = np.where(depth > 0, np.clip(1.1 - depth * 1.15, 0, 1) * (0.07 + 0.5 * bare * (0.75 + 0.25 * ribs)), 0)
    outline = np.exp(-(((y - edge[None]) / 2.6) ** 2)) * 0.7
    for level, thick, dark in ((1270, 34, 0.32), (1360, 46, 0.42)):
        bank = level + 40 * (grain((1, w), 40, level)[0] - 0.5)
        ink = np.maximum(ink, np.where(y > bank, np.exp(-(y - bank) / thick), 0) * dark)
    picture = paper * (1 - np.maximum(ink, outline)[..., None] * (1 - np.array([0.13, 0.13, 0.17])))
    image = Image.fromarray((np.clip(picture, 0, 1) * 255).astype(np.uint8))
    sun = Image.new("L", image.size, 0)
    ImageDraw.Draw(sun).ellipse([560, 420, 740, 600], fill=225)
    image.paste((184, 46, 34), mask=sun.filter(ImageFilter.GaussianBlur(1.4)))
    pen = ImageDraw.Draw(image)
    bough = [(-20, 250), (130, 290), (270, 260), (400, 330), (520, 320), (640, 380)]
    stroke(pen, bough, [17, 13, 9, 6, 3], INK)
    for start, end in (((130, 290), (240, 470)), ((270, 260), (380, 150)), ((400, 330), (470, 500)), ((200, 275), (290, 390))):
        stroke(pen, [start, ((start[0] + end[0]) / 2 + 16, (start[1] + end[1]) / 2), end], [6, 4, 2], INK)
        for t in np.linspace(0.3, 1, 6):
            blossom(pen, start[0] + (end[0] - start[0]) * t + rng.uniform(-26, 26), start[1] + (end[1] - start[1]) * t + rng.uniform(-22, 22), rng.uniform(17, 27), rng.uniform(0, 6), (238, 190, 188), (150, 60, 62), (206, 140, 140))
    for t in np.linspace(0.1, 0.98, 14):
        k = t * (len(bough) - 1)
        i = min(int(k), len(bough) - 2)
        px, py = (bough[i][c] + (bough[i + 1][c] - bough[i][c]) * (k - i) for c in (0, 1))
        blossom(pen, px + rng.uniform(-30, 30), py + rng.uniform(-28, 28), rng.uniform(17, 28), rng.uniform(0, 6), (240, 198, 194), (150, 60, 62), (206, 140, 140))
    big, small = ImageFont.truetype(BRUSH, 150), ImageFont.truetype(BRUSH, 48)
    for k, sign in enumerate("春風"):
        pen.text((112, 1500 + k * 150), sign, font=big, fill=INK, anchor="mm")
    pen.rectangle([82, 1742, 142, 1802], fill=(176, 38, 30))
    pen.text((112, 1771), "桜", font=small, fill=(236, 224, 200), anchor="mm")
    painted(image, "scrollpainting.jpg")


def brocade():
    """Woven gold on moss green for the scroll's mount and the borders of the mats."""
    size = 512
    image = Image.new("RGB", (size, size), (52, 62, 44))
    pen = ImageDraw.Draw(image)
    for i in range(5):
        for j in range(5):
            x, y = i * 128 + (j % 2) * 64, j * 128
            pen.polygon([(x, y - 52), (x + 52, y), (x, y + 52), (x - 52, y)], outline=(150, 128, 70), width=5)
            blossom(pen, x, y, 30, 0.3, (164, 140, 80), (96, 84, 48))
    weave = 1 + 0.12 * np.sign(np.sin(np.arange(size) * math.pi / 2))[None] * np.sign(np.sin(np.arange(size) * math.pi / 2))[:, None]
    painted(image, "brocade.jpg", weave * (0.94 + 0.12 * grain((size, size), 1, 1)))
    border = Image.new("RGB", (512, 128), (31, 40, 36))
    pen = ImageDraw.Draw(border)
    for i in range(9):
        blossom(pen, i * 64, 64 + 26 * (-1) ** i, 19, 0.3 * i, (76, 88, 66), (44, 54, 46))
    painted(border, "matborder.jpg", 0.88 + 0.24 * grain((128, 512), 0.8, 2))


def cloth(name, colour, line, seed, thread=0.05):
    """Dye with the pattern `line` in it, over a visible weave."""
    size = 2048
    warp = np.tile(np.sin(np.arange(size) * math.tau / 5), (size, 1))
    weave = warp * 0.5 + warp.T * 0.5
    dye = 1 + 0.07 * tiling_noise(size, 1.3, seed) + thread * weave
    save(f"{name}_diff.jpg", colour * dye[..., None])
    save_normal(f"{name}_nor.jpg", weave * 0.5 + 0.5 * line, 0.35)
    save(f"{name}_rough.jpg", np.full((size, size), 0.86) + 0.03 * weave)


def waves():
    """Seigaiha, the blue sea waves, for the futon."""
    size, unit = 2048, 256
    image = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(image)
    for row in range(-2, size // (unit // 4) + 4):
        for i in range(-1, size // unit + 2):
            x, y = i * unit + (row % 2) * unit / 2, row * unit / 4
            for k, r in enumerate((0.5, 0.39, 0.28, 0.17)):
                r *= unit
                pen.ellipse([x - r, y - r + unit / 2, x + r, y + r + unit / 2], fill=0, outline=235, width=11)
    line = np.asarray(image.filter(ImageFilter.GaussianBlur(1.6))).astype(float) / 255
    line = line * (0.82 + 0.3 * grain((size, size), 5, 4))
    colour = rgb("#1d2f55")[None, None] * (1 - line[..., None]) + rgb("#dfe0d8")[None, None] * line[..., None]
    cloth("seigaiha", colour, line, 5)


def hemp_leaf():
    """Asanoha, the hemp leaf star, for the floor cushions."""
    size, cells = 2048, 8
    image = Image.new("L", (size, size), 0)
    pen = ImageDraw.Draw(image)
    side = size / cells
    tall = size / round(size / (side * math.sqrt(3) / 2) / 2) / 2
    for row in range(-1, int(size / tall) + 2):
        for i in range(-1, cells + 2):
            x, y = i * side + (row % 2) * side / 2, row * tall
            for a, b in (((side, 0), (side / 2, tall)), ((-side / 2, tall), (side / 2, tall))):
                heart = (x + (a[0] + b[0]) / 3, y + (a[1] + b[1]) / 3)
                for corner in ((x, y), (x + a[0], y + a[1]), (x + b[0], y + b[1])):
                    pen.line([corner, heart], fill=230, width=9)
                for p, q in (((0, 0), a), (a, b), (b, (0, 0))):
                    pen.line([(x + p[0], y + p[1]), (x + q[0], y + q[1])], fill=230, width=9)
    line = np.asarray(image.filter(ImageFilter.GaussianBlur(1.3))).astype(float) / 255
    colour = rgb("#7c2330")[None, None] * (1 - line[..., None]) + rgb("#e3cfae")[None, None] * line[..., None]
    cloth("asanoha", colour, line, 9)


def kimono():
    """An uchikake: night above, dawn at the hem, cranes and flowers crossing it. Laid out flat, 1.5 m square."""
    size, rng = 2560, random.Random(12)
    y, x = np.mgrid[0:size, 0:size] / size
    wave = y + 0.05 * np.sin(x * 9) + 0.03 * np.sin(x * 21 + 1)
    stops = np.array([[0, *rgb("#8f1a20")], [0.42, *rgb("#a3191f")], [0.62, *rgb("#c23a2a")], [0.78, *rgb("#d98a4a")], [0.9, *rgb("#e8cfa0")], [1, *rgb("#efe3cc")]])
    colour = np.stack([np.interp(wave, stops[:, 0], stops[:, k]) for k in (1, 2, 3)], -1)
    image = Image.fromarray((colour * 255).astype(np.uint8))
    pen = ImageDraw.Draw(image)
    for band, tint in ((0.80, (206, 160, 74)), (0.86, (30, 66, 96)), (0.92, (214, 176, 96))):
        for i in range(-1, 14):
            r = 130
            px, py = i * 200 + (100 if band == 0.86 else 0), band * size + 60
            for k in range(4):
                rr = r - k * 30
                pen.pieslice([px - rr, py - rr, px + rr, py + rr], 180, 360, fill=tint if k % 2 == 0 else (238, 226, 200))
    for cx, cy, wide in ((600, 1500, 620), (1950, 1250, 560), (1300, 420, 640), (420, 640, 420), (2200, 520, 420)):
        for k in range(8):
            r = 46 + 18 * math.sin(k * 1.9 + cx)
            px, py = cx + wide * (k / 7 - 0.5), cy + 22 * math.sin(k * 2)
            pen.rounded_rectangle([px - 2 * r, py - r * 0.7, px + 2 * r, py + r * 0.7], int(r * 0.6), fill=(212, 164, 74))
    for px, py, big, facing in ((820, 1130, 430, 1), (1800, 830, 380, -1), (1500, 1640, 360, 1), (430, 330, 270, 1), (2150, 300, 260, -1)):
        crane(pen, px, py, big, facing, -0.2)
    for _ in range(260):
        px, py = rng.uniform(0, size), size * (1 - rng.random() ** 0.8 * 0.95)
        pale = rng.random() < 0.55
        blossom(pen, px, py, rng.uniform(18, 56), rng.uniform(0, 6), (246, 222, 216) if pale else (226, 128, 128), (196, 150, 60), (212, 170, 90))
    sheen = 0.93 + 0.1 * grain((size, size), 2, 3) + 0.04 * np.sin(np.arange(size) * math.tau / 6)[None]
    painted(image, "kimonosilk.jpg", sheen)


def signs():
    """The short curtain in the entry, the lantern by the bath, and the name of the room."""
    w, h = 1536, 512
    image = Image.new("RGB", (w, h), (27, 41, 74))
    pen = ImageDraw.Draw(image)
    for k in range(3):
        cx = w * (k + 0.5) / 3
        if k == 1:
            pen.ellipse([cx - 150, h / 2 - 150, cx + 150, h / 2 + 150], outline=(230, 226, 214), width=13)
            blossom(pen, cx, h / 2, 120, -math.pi / 2, (230, 226, 214), (27, 41, 74))
        else:
            pen.text((cx, h / 2), "桜花"[k // 2], font=ImageFont.truetype(BRUSH, 270), fill=(230, 226, 214), anchor="mm")
    weave = 0.9 + 0.2 * grain((h, w), 0.7, 3) + 0.08 * (grain((h, w), 40, 4) - 0.5)
    painted(image, "norencloth.jpg", weave)

    w, h = 1536, 768
    image = Image.new("RGB", (w, h), (240, 222, 186))
    pen = ImageDraw.Draw(image)
    for k in range(2):
        pen.text((w * (k + 0.5) / 2, h / 2), "湯", font=ImageFont.truetype(BRUSH, 430), fill=(24, 20, 20), anchor="mm")
    ribs = 0.86 + 0.14 * np.abs(np.sin(np.arange(h) / h * math.pi * 17)) ** 0.5
    painted(image, "lanternpaper.jpg", ribs[:, None] * (0.95 + 0.08 * grain((h, w), 4, 5)))

    board = np.asarray(Image.open(ROOT / "textures" / "old_wood_floor_diff.jpg").convert("RGB").resize((1536, 1536))).astype(float)[400:912] / 255
    image = Image.fromarray((np.clip(board * 0.55, 0, 1) * 255).astype(np.uint8))
    ImageDraw.Draw(image).text((768, 256), "桜の間", font=ImageFont.truetype(BRUSH, 330), fill=(232, 214, 170), anchor="mm")
    painted(image, "roomname.jpg")


def daruma():
    """The face wrapped round a daruma doll: the middle of the picture looks forward."""
    w, h = 1536, 768
    image = Image.new("RGB", (w, h), (168, 26, 22))
    pen = ImageDraw.Draw(image)
    cx = w / 2
    pen.ellipse([cx - 205, 130, cx + 205, 470], fill=(236, 214, 184))
    for side in (-1, 1):
        pen.ellipse([cx + side * 98 - 66, 232, cx + side * 98 + 66, 364], fill=(250, 248, 240), outline=INK, width=9)
        stroke(pen, [(cx + side * 26, 214), (cx + side * 100, 158), (cx + side * 188, 190), (cx + side * 176, 236)], [10, 22, 17, 5], INK)
        stroke(pen, [(cx + side * 40, 396), (cx + side * 120, 392), (cx + side * 176, 430), (cx + side * 150, 474)], [7, 15, 13, 4], INK)
        for k in range(3):
            stroke(pen, [(cx + side * (250 + k * 44), 250), (cx + side * (292 + k * 48), 400), (cx + side * (236 + k * 40), 540)], [4, 9, 4], (214, 164, 62))
    pen.ellipse([cx - 98 - 26, 276, cx - 98 + 26, 328], fill=INK)
    stroke(pen, [(cx - 36, 436), (cx, 424), (cx + 36, 436)], [5, 9, 5], (150, 26, 22))
    stroke(pen, [(cx - 14, 352), (cx, 368), (cx + 14, 352)], [4, 6, 4], (150, 96, 70))
    pen.text((cx, 620), "福", font=ImageFont.truetype(BRUSH, 190), fill=(222, 176, 74), anchor="mm")
    painted(image, "darumaface.jpg", 0.95 + 0.08 * grain((h, w), 3, 6))


def umbrella():
    """Oiled red paper seen from above, 40 ribs and two rings."""
    size = 1536
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    fold = 0.5 + 0.5 * np.cos(a * 40)
    colour = rgb("#a81d1a")[None, None] * (0.78 + 0.26 * fold + 0.08 * grain((size, size), 6, 2))[..., None]
    for ring, wide in ((0.66, 0.05), (0.2, 0.02)):
        colour = np.where((np.abs(r - ring) < wide)[..., None], rgb("#e9ddc4") * (0.85 + 0.18 * fold)[..., None], colour)
    colour = np.where((r > 0.965)[..., None], rgb("#1d1512"), colour)
    save("umbrellapaper.jpg", colour)


def raked_gravel():
    """White gravel combed in lines that ripple out round three stones. Metres: x away from the house, y along it."""
    wide, long = RAKED["size"]
    w = 1400
    h = round(w * long / wide)
    y, x = np.mgrid[0:h, 0:w] / w * wide
    phase, ring = x.copy(), np.full((h, w), np.inf)
    for sx, sy, r in RAKED["stones"]:
        d = np.hypot(x - sx, (y - sy)) - r
        ring = np.minimum(ring, d)
    near = np.clip((0.34 - ring) / 0.03, 0, 1)
    comb = lambda s: 0.5 + 0.5 * np.cos(s * math.tau / 0.075)
    rows = comb(x + 0.012 * np.sin(y * 3)) * (1 - near) + comb(ring) * near
    rows = rows ** 0.75
    rng = np.random.default_rng(4)
    pebbles = ndimage.gaussian_filter(rng.normal(size=(h, w)), 1.5)
    pebbles /= pebbles.std()
    fine = ndimage.gaussian_filter(rng.normal(size=(h, w)), 0.8)
    fine /= fine.std()
    shade = 0.62 + 0.15 * rows + 0.06 * pebbles + 0.05 * fine
    tint = rgb("#efe9dc")[None, None] + 0.03 * (grain((h, w), 2, 5) - 0.5)[..., None] * np.array([1, 0.2, -1])
    save("rakedgravel_diff.jpg", tint * shade[..., None])
    save_normal("rakedgravel_nor.jpg", rows * 9 + 0.55 * pebbles + 0.3 * fine, 0.55)
    save("rakedgravel_rough.jpg", np.full((h, w), 0.93))


def moss():
    size = 2048
    tufts = ndimage.gaussian_filter(np.random.default_rng(6).random((size, size)), 2.2, mode="wrap")
    tufts = (tufts - tufts.mean()) / tufts.std()
    fine = tiling_noise(size, 0.15, 7, 180)
    mounds, patch = tiling_noise(size, 1.1, 8, 12), tiling_noise(size, 1.7, 9)
    mix = np.clip(0.5 + 0.28 * mounds + 0.2 * patch, 0, 1)[..., None]
    colour = rgb("#2c3c12") * (1 - mix) + rgb("#64761f") * mix
    dry = np.clip(patch - 1.3, 0, 1)[..., None] * 0.55
    colour = colour * (1 - dry) + rgb("#6b5a2c") * dry
    save("moss_diff.jpg", colour * (1 + 0.2 * tufts + 0.12 * fine + 0.1 * mounds)[..., None])
    save_normal("moss_nor.jpg", tufts * 0.9 + 0.35 * fine + 2.4 * mounds, 0.6)
    save("moss_rough.jpg", np.full((size, size), 0.97))


if __name__ == "__main__":
    golden_doors(), scroll(), brocade(), waves(), hemp_leaf(), kimono(), signs(), daruma(), umbrella(), raked_gravel(), moss()
    tinted("tatami_mat_borderless", "tatami", "#b5ad78", 0.75, 1.0)
    tinted("clay_plaster", "juraku", "#b8a27c", 0.92, 1.0)
    tinted("clay_plaster", "shikkui", "#ddd6c6", 0.97, 1.0)
    tinted("oak_veneer_01", "hinoki", "#cfb083", 0.88, 1.0)
    tinted("american_walnut_veneer", "agedcedar", "#6b4a30", 0.6, 0.95)
    tinted("japanese_cedar_planks", "ceilingcedar", "#a5835c", 0.92, 1.0)
