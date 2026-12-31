# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Everything painted, pressed, printed or stitched in the saloon and along its street."""

import math
import random

import numpy as np
from make_textures import OUT, ROOT, SCANS, SERIF, SERIF_ITALIC, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from saloon_plan import SHOPS
from scipy import ndimage

WESTERN, CIRCUS = (str(ROOT / "press" / f"{name}.ttf") for name in ("western", "circus"))
unit = lambda field: (field - field.min()) / np.ptp(field)


def surface(name, colour, height, rough, strength):
    save(f"{name}_diff.jpg", colour)
    save_normal(f"{name}_nor.jpg", height, strength)
    save(f"{name}_rough.jpg", np.repeat(np.clip(rough, 0, 1)[..., None], 3, -1))


def fitted(pen, box, text, path, fill, spacing=0, low=8, high=600):
    """Lettering as large as `box` allows, centred in it."""
    x0, y0, x1, y1 = box
    size = high
    while size > low:
        font = ImageFont.truetype(path, size)
        a, b, c, d = pen.textbbox((0, 0), text, font=font)
        if c - a <= x1 - x0 and d - b <= y1 - y0:
            break
        size = int(size * 0.96) - 1
    pen.text(((x0 + x1) / 2 - (a + c) / 2, (y0 + y1) / 2 - (b + d) / 2), text, font=font, fill=fill)
    return size


def damask():
    """Flocked crimson paper with a gold ogee."""
    size = 1024
    canvas = Image.new("L", (size * 2, size * 2), 0)
    pen = ImageDraw.Draw(canvas)
    s = size * 2

    def motif(cx, cy, w, h):
        def leaf(x, y, long, wide, turn):
            ring = []
            for side in (1, -1):
                for t in np.linspace(0, 1, 24)[:: side]:
                    a, b = long * t, side * wide * math.sin(math.pi * t) ** 0.8 * (1 - 0.35 * t)
                    ring.append((x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)))
            pen.polygon(ring, fill=255)

        for side in (-1, 1):
            for k in range(6):
                t = k / 5
                leaf(cx, cy + h * (0.34 - 0.55 * t), w * (0.42 - 0.22 * abs(t - 0.45)), w * 0.075, -math.pi / 2 + side * (1.25 - 0.75 * t))
            points = [(cx + side * w * 0.5 * math.sin(math.pi * t) ** 1.3, cy + h * (t - 0.5)) for t in np.linspace(0, 1, 60)]
            pen.line(points, fill=255, width=int(s * 0.008), joint="curve")
            for t in np.linspace(0.12, 0.88, 11):
                x, y, r = cx + side * w * 0.44 * math.sin(math.pi * t) ** 1.3, cy + h * (t - 0.5), s * 0.004
                pen.ellipse([x - r, y - r, x + r, y + r], fill=255)
        leaf(cx, cy + h * 0.1, h * 0.42, w * 0.11, -math.pi / 2)
        leaf(cx, cy + h * 0.12, h * 0.2, w * 0.09, math.pi / 2)

    for i in range(-1, 3):
        for j in range(-1, 4):
            motif(s * (i + 0.5 * (j % 2)) / 1.0 * 0.5 + s * 0.25, s * j * 0.5, s * 0.46, s * 0.86 * 0.5 * 1.1)
    figure = np.asarray(canvas.resize((size, size), Image.LANCZOS)).astype(float) / 255
    worn = unit(tiling_noise(size, 1.5, 3))
    fine = tiling_noise(size, 0.2, 4) * 0.02
    base = rgb("#5e171b") * (0.82 + 0.3 * worn[..., None]) + fine[..., None]
    gold = rgb("#85552c") * (0.8 + 0.35 * worn[..., None])
    mask = figure * (0.75 + 0.25 * (worn > 0.3))
    surface("damask", base * (1 - mask[..., None]) + gold * mask[..., None], ndimage.gaussian_filter(figure, 1.5, mode="wrap") + 0.1 * fine, 0.85 - 0.4 * mask, 2.0)


def rose_paper():
    """Sprigs of small roses between ribbon stripes, for the bedroom upstairs."""
    size = 1024
    s = size * 2
    pens = {}
    for layer in ("rose", "leaf", "stripe"):
        canvas = Image.new("L", (s, s), 0)
        pens[layer] = (canvas, ImageDraw.Draw(canvas))
    dice = np.random.default_rng(5)

    def petal(pen, x, y, r, turn, wide=0.62):
        ring = [(x + r * math.cos(t) * math.cos(turn) - wide * r * math.sin(t) * math.sin(turn), y + r * math.cos(t) * math.sin(turn) + wide * r * math.sin(t) * math.cos(turn)) for t in np.linspace(0, math.tau, 26)]
        pen.polygon(ring, fill=255)

    def sprig(x, y, big):
        stem = [(x + big * 0.35 * math.sin(t * 2.4), y + big * (1.5 * t - 0.1)) for t in np.linspace(0, 1, 20)]
        pens["leaf"][1].line(stem, fill=255, width=int(big * 0.07), joint="curve")
        for t, side in ((0.35, 1), (0.5, -1), (0.72, 1), (0.88, -1)):
            px, py = stem[int(t * 19)]
            petal(pens["leaf"][1], px + side * big * 0.33, py - big * 0.06, big * 0.32, side * -0.5, 0.4)
        for ring_, count in ((0.42, 6), (0.24, 5)):
            for k in range(count):
                a = math.tau * k / count + ring_ * 5
                petal(pens["rose"][1], x + big * ring_ * math.cos(a), y + big * ring_ * math.sin(a), big * 0.24, a + math.pi / 2)
        for side in (-1, 1):
            petal(pens["rose"][1], x + side * big * 0.75, y + big * 0.55, big * 0.13, 1.2 * side)

    for i in range(3):
        for j in range(-1, 5):
            x, y = s * (i + 0.5) / 3, s * (j + 0.5 * (i % 2)) / 4
            sprig(x, y, s * 0.052)
        for off, wide in ((0.0, 0.012), (-0.017, 0.003), (0.017, 0.003)):
            x = s * (i / 3 + off)
            for shift in (0, s):
                pens["stripe"][1].rectangle([x + shift - wide * s / 2, 0, x + shift + wide * s / 2, s], fill=255)
    rose, leaf, stripe = (np.asarray(pens[name][0].resize((size, size), Image.LANCZOS)).astype(float)[..., None] / 255 for name in ("rose", "leaf", "stripe"))
    worn, fine = unit(tiling_noise(size, 1.5, 21))[..., None], tiling_noise(size, 0.1, 22)[..., None]
    base = rgb("#c9c3a4") * (0.93 + 0.1 * worn + 0.012 * fine)
    shade = 0.8 + 0.35 * unit(tiling_noise(size, 0.5, 23))[..., None]
    for mask, tone in ((stripe * 0.55, "#7f9a86"), (leaf * 0.9, "#5f7a58"), (rose * 0.92, "#a8564f")):
        base = base * (1 - mask) + rgb(tone) * shade * mask
    surface("rosepaper", base, 0.15 * fine[..., 0], np.full((size, size), 0.88), 0.8)


def pressed_tin():
    size = 1024
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    edge = np.maximum(abs(x), abs(y))
    bump = lambda d, w: np.exp(-((d / w) ** 2))
    height = 1.0 * bump(edge - 0.93, 0.03) + 0.7 * bump(edge - 0.83, 0.018)
    height += bump(r - 0.55 - 0.05 * np.cos(8 * a), 0.028) + 0.6 * np.clip(1 - r / 0.14, 0, 1) ** 0.5
    height += 0.75 * np.clip(np.cos(8 * a), 0, 1) ** 0.6 * np.exp(-(((r - 0.32) / 0.12) ** 2))
    corner = np.hypot(abs(x) - 0.72, abs(y) - 0.72)
    height += 0.8 * np.clip(1 - corner / 0.12, 0, 1) ** 0.5 + 0.4 * bump(corner - 0.17, 0.02)
    beads = np.cos((np.where(abs(x) > abs(y), y, x)) * math.pi * 24)
    height += 0.5 * np.clip(beads, 0, 1) * bump(edge - 0.88, 0.022)
    grime, rust = unit(tiling_noise(size, 1.6, 8)), unit(tiling_noise(size, 1.0, 9))
    hollow = np.clip(ndimage.gaussian_filter(height, 14, mode="wrap") - height * 0.6, 0, 1)
    colour = rgb("#b9a27a") * (0.78 + 0.3 * grime[..., None]) * (1 - 0.55 * np.clip(hollow, 0, 1)[..., None])
    colour = colour + (rgb("#6b4021") - colour) * (np.clip((rust - 0.72) * 6, 0, 1) * 0.6)[..., None]
    surface("tinceiling", colour, ndimage.gaussian_filter(height, 1.6, mode="wrap"), 0.42 + 0.3 * rust, 9)


def patchwork():
    """Ohio stars in calico, set on point between plain blocks, quilted all over."""
    size, count = 2048, 6
    cell = size // count
    rng = random.Random(5)
    reds, blues = ["#8e2b27", "#a4452e", "#6d1f24"], ["#2f4560", "#3f5d6e", "#27364d"]
    golds, creams = ["#b98a3e", "#a87434", "#8a6a3c"], ["#d8c8a2", "#cdb98f", "#e0d3b4"]
    image = Image.new("RGB", (cell * count, cell * count), creams[0])
    pen = ImageDraw.Draw(image)

    def calico(polygon, code):
        colour = tuple((rgb(code) * 255).astype(int))
        pen.polygon(polygon, fill=colour)
        xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
        shape = Image.new("L", image.size, 0)
        ImageDraw.Draw(shape).polygon(polygon, fill=255)
        inside = shape.load()
        light = tuple(min(255, int(c * 1.5 + 34)) for c in colour) if sum(colour) < 480 else tuple(int(c * 0.72) for c in colour)
        kind, step = rng.randint(0, 2), rng.choice((13, 16, 19))
        for j, y in enumerate(range(int(min(ys)), int(max(ys)), step)):
            for x in range(int(min(xs)) + (j % 2) * step // 2, int(max(xs)), step):
                if not (0 <= x < image.width and 0 <= y < image.height and inside[x, y]):
                    continue
                if kind == 0:
                    pen.ellipse([x - 2, y - 2, x + 2, y + 2], fill=light)
                elif kind == 1:
                    for a in range(4):
                        px, py = x + 3.4 * math.cos(a * math.pi / 2), y + 3.4 * math.sin(a * math.pi / 2)
                        pen.ellipse([px - 1.6, py - 1.6, px + 1.6, py + 1.6], fill=light)
                else:
                    pen.line([(x - 3, y + 3), (x + 3, y - 3)], fill=light, width=2)

    for i in range(count):
        for j in range(count):
            x, y, t = i * cell, j * cell, cell / 3
            square = lambda a, b: [(x + a * t, y + b * t), (x + (a + 1) * t, y + b * t), (x + (a + 1) * t, y + (b + 1) * t), (x + a * t, y + (b + 1) * t)]
            if (i + j) % 2:
                calico([(x, y), (x + cell, y), (x + cell, y + cell), (x, y + cell)], rng.choice([reds[0], blues[0], blues[2], reds[2], golds[1]]))
                continue
            star, back, heart = rng.choice(reds + blues), rng.choice(creams), rng.choice(golds + blues + reds)
            for a in range(3):
                for b in range(3):
                    if a == b == 1:
                        calico(square(a, b), heart)
                    elif a != 1 and b != 1:
                        calico(square(a, b), back)
                    else:
                        c, m = square(a, b), (x + (a + 0.5) * t, y + (b + 0.5) * t)
                        for k in range(4):
                            calico([c[k], c[(k + 1) % 4], m], star if (k % 2 == 0) == (a != 1) else back)
    pixels = np.asarray(image.resize((size, size), Image.LANCZOS)).astype(float) / 255
    y, x = np.mgrid[0:size, 0:size] / (size / (count * 3))
    line = lambda d: np.exp(-(((d % 1 - 0.5) / 0.035) ** 2))
    seam = np.maximum(line(x + 0.5), line(y + 0.5))
    stitched = np.maximum(line((x + y) + 0.5), line((x - y) + 0.5))
    puff = -np.maximum(seam, 0.7 * stitched) + 0.12 * tiling_noise(size, 0.9, 6)
    faded = unit(tiling_noise(size, 1.4, 7))
    pixels = pixels * (1 - 0.3 * np.maximum(seam, stitched * 0.6))[..., None]
    pixels = pixels * 0.9 + 0.1 * pixels.mean(-1, keepdims=True) + (faded[..., None] - 0.5) * 0.06
    surface("patchquilt", pixels, ndimage.gaussian_filter(puff, 2.2, mode="wrap"), np.full((size, size), 0.9), 5)


def woven_rug():
    """Wool in stepped diamonds and stripes, 2:3."""
    wide, tall = 1024, 1536
    red, black, cream, grey, ochre = (rgb(c) for c in ("#8c2a22", "#231c1a", "#cfbf9e", "#6f655a", "#b07a35"))
    step = 16
    v, u = np.mgrid[0:tall, 0:wide]
    a, b = abs(u // step - (wide // step - 1) / 2), v // step
    middle = abs(b - (tall // step - 1) / 2)
    image = np.zeros((tall, wide, 3)) + red
    paint = lambda mask, colour: np.copyto(image, colour, where=mask[..., None])
    for k, centre in enumerate((0, 26)):
        d = a + abs(middle - centre) if k == 0 else a + abs(middle - centre)
        for reach, colour in ((17, black), (15, cream), (12, grey), (9, black), (7, ochre), (4, cream), (2, red)):
            paint(d < reach, colour)
    side = (wide // step) / 2 - a
    teeth = ((b // 2) % 6 - 3)
    paint(side < 7 + abs(teeth), black)
    paint(side < 5 + abs(teeth), cream)
    paint(side < 3 + abs(teeth), grey)
    paint(side < 2.1, black)
    ends = tall // step / 2 - middle
    for low, high, colour in ((0, 2, black), (2, 3, cream), (3, 5, red), (5, 6, cream), (6, 8, black)):
        paint((ends >= low) & (ends < high), colour)
    square = lambda seed, falloff: np.concatenate([tiling_noise(1024, falloff, seed)] * 2)[:tall, :wide]
    weft = 0.5 + 0.5 * np.sin(v * math.tau / 5 + math.pi * (u // 4 % 2))
    worn = square(12, 1.3)
    image = image * (0.78 + 0.28 * weft[..., None] + 0.05 * worn[..., None] + 0.05 * square(13, 0.1)[..., None])
    surface("westrug", image, weft + 0.3 * square(13, 0.1), np.full((tall, wide), 0.94), 0.9)


def painted_siding(name, code, bare=0.55, source="weathered_plank_siding", seed=0):
    """Old paint flaking off a scan of clapboards."""
    scan = np.asarray(Image.open(SCANS / f"{source}_diff.jpg").convert("RGB")).astype(float) / 255
    size = len(scan)
    grey = scan.mean(-1)
    dark = grey / ndimage.gaussian_filter(grey, 40, mode="wrap")
    streaks = ndimage.gaussian_filter(np.random.default_rng(seed).normal(size=(size, size)), (2.2, 26), mode="wrap")
    streaks = streaks / streaks.std()
    flake = tiling_noise(size, 1.15, 20 + seed) * 0.7 + streaks * 0.55 - 2.2 * (dark - 1)
    left = 1 / (1 + np.exp((flake - bare - 0.55) * 9))
    coat = rgb(code) * 0.88 * np.clip(dark, 0.45, 1.2)[..., None] * (0.93 + 0.05 * tiling_noise(size, 1.6, 30 + seed)[..., None])
    wood = scan * np.array([1.0, 0.94, 0.86]) * 0.95
    save(f"{name}_diff.jpg", wood * (1 - left[..., None]) + coat * left[..., None])
    for kind in ("nor", "rough"):
        Image.open(SCANS / f"{source}_{kind}.jpg").save(OUT / f"{name}_{kind}.jpg", quality=92)


def board(width, height, code, seed, planks=3):
    """A sign board: planks under old paint."""
    rng = np.random.default_rng(seed)
    fibres = ndimage.gaussian_filter(rng.normal(size=(height, width)), (1.1, 60), mode="wrap")
    fibres /= fibres.std()
    cloud = ndimage.gaussian_filter(rng.normal(size=(height, width)), (30, 80), mode="wrap")
    cloud /= cloud.std()
    wood = rgb("#7d6549") * (0.85 + 0.12 * fibres[..., None])
    left = 1 / (1 + np.exp((fibres * 0.8 + cloud * 0.6 - 1.5) * 5))
    seam = np.ones((height, 1))
    for k in range(1, planks):
        seam *= 1 - 0.7 * np.exp(-(((np.arange(height) - k * height / planks) / 2.0) ** 2))[:, None]
    return wood, left, seam[..., None], rgb(code)


def sign(name, width, height, ground, ink, shade, draw, seed, planks=3):
    wood, left, seam, coat = board(width, height, ground, seed, planks)
    layer = lambda: Image.new("L", (width * 2, height * 2), 0)
    letters, shadow = layer(), layer()
    draw(ImageDraw.Draw(letters))
    drop = max(4, height // 45)
    shadow.paste(letters, (drop, drop))
    letters, shadow = (np.asarray(k.resize((width, height), Image.LANCZOS)).astype(float)[..., None] / 255 for k in (letters, shadow))
    paint = coat * (1 - shadow) + rgb(shade) * shadow
    paint = paint * (1 - letters) + rgb(ink) * letters
    rng = np.random.default_rng(seed + 50)
    dust = ndimage.gaussian_filter(rng.normal(size=(height, width)), 40)
    paint = paint * (0.92 + 0.08 * (dust / dust.std())[..., None])
    save(f"{name}.jpg", (wood * (1 - left[..., None]) + paint * left[..., None]) * seam)


def framed_text(width, height, text, path=WESTERN, line=True):
    def draw(pen):
        w, h, m = width * 2, height * 2, int(height * 0.16)
        if line:
            pen.rounded_rectangle([m * 0.55, m * 0.55, w - m * 0.55, h - m * 0.55], m * 0.5, outline=255, width=max(3, m // 7))
        fitted(pen, (m * 1.8, m * 1.35, w - m * 1.8, h - m * 1.35), text, path, 255)
    return draw


def signs():
    looks = {"general": ("#1f3d2f", "#e6d3a0", "#0c1812"), "bank": ("#d9c9a0", "#2a211c", "#a08a5a"), "barber": ("#e3dac2", "#8c2720", "#7d8a94"), "hotel": ("#5a1a1c", "#e8c875", "#1c0708"),
             "sheriff": ("#cdb88b", "#241a14", "#8f7a52"), "assay": ("#33302c", "#e0c98c", "#0f0d0c"), "undertaker": ("#17181a", "#d8d2c0", "#000000"), "drygoods": ("#e0d0a8", "#1f3a55", "#a98f63"), "telegraph": ("#2c4a63", "#ecdfb8", "#101d2a")}
    for index, (name, *_, text) in enumerate(SHOPS):
        paint, ink, shade = looks[name]
        sign(f"sign_{name}", 1536, 288, paint, ink, shade, framed_text(1536, 288, text, WESTERN if index % 2 == 0 else CIRCUS), index)

    def grand(pen):
        fitted(pen, (150, 60, 3946, 700), "SALOON", WESTERN, 255, high=1200)
        for x in (90, 4006):
            star(pen, x, 380, 66)
    sign("sign_saloon", 2048, 384, "#6b1a18", "#eccb79", "#1a0606", grand, 40)
    sign("sign_liquors", 2048, 160, "#6b1a18", "#eccb79", "#1a0606", framed_text(2048, 160, "WHISKEY  *  BILLIARDS  *  ROOMS UPSTAIRS".replace("*", "·"), CIRCUS, False), 41, 1)
    sign("sign_livery", 1536, 288, "#7a2a20", "#e6dcc0", "#250b08", framed_text(1536, 288, "LIVERY STABLE", CIRCUS), 42)
    sign("sign_swing", 768, 512, "#2b211a", "#e2bd6a", "#0a0706", lambda pen: (fitted(pen, (120, 90, 1416, 420), "THE SILVER", CIRCUS, 255), fitted(pen, (120, 440, 1416, 900), "SPUR", WESTERN, 255)), 43, 2)
    sign("sign_beds", 768, 256, "#d8c79c", "#3a1512", "#a68f5f", lambda pen: (fitted(pen, (90, 50, 1446, 280), "CLEAN BEDS", WESTERN, 255), fitted(pen, (90, 320, 1446, 460), "BOOTS OFF, PLEASE", CIRCUS, 255)), 44, 1)


def star(pen, x, y, r, fill=255, turn=-math.pi / 2):
    pen.polygon([(x + (r if k % 2 == 0 else r * 0.42) * math.cos(turn + k * math.pi / 5), y + (r if k % 2 == 0 else r * 0.42) * math.sin(turn + k * math.pi / 5)) for k in range(10)], fill=fill)


def window_gilding():
    """Gold leaf lettering for the saloon's front windows."""
    wide, tall = 1536, 1408
    canvas = Image.new("L", (wide, tall), 0)
    font = ImageFont.truetype(WESTERN, 250)
    text, radius, centre = "SALOON", 1250, (wide / 2, 1640)
    widths = [font.getlength(c) + 24 for c in text]
    angle = -sum(widths) / 2 / radius
    for letter, width in zip(text, widths):
        angle += width / 2 / radius
        tile = Image.new("L", (420, 420), 0)
        ImageDraw.Draw(tile).text((210, 210), letter, font=font, fill=255, anchor="mm")
        tile = tile.rotate(-math.degrees(angle), Image.BICUBIC)
        spot = (int(centre[0] + radius * math.sin(angle) - 210), int(centre[1] - radius * math.cos(angle) - 210))
        canvas.paste(255, (*spot, spot[0] + 420, spot[1] + 420), tile)
        angle += width / 2 / radius
    pen = ImageDraw.Draw(canvas)
    fitted(pen, (330, 690, wide - 330, 790), "FINE WHISKEYS & CIGARS", CIRCUS, 255)
    for x in (wide / 2 - 90, wide / 2, wide / 2 + 90):
        star(pen, x, 900, 40 if x == wide / 2 else 26)
    for side in (-1, 1):
        points = [(wide / 2 + side * (170 + 330 * t), 900 + 26 * math.sin(t * 9) * (1 - t)) for t in np.linspace(0, 1, 60)]
        pen.line(points, fill=255, width=9, joint="curve")
    mask = np.asarray(canvas).astype(float) / 255
    edge = np.clip(ndimage.gaussian_filter(mask, 5) * 2 - 1, 0, 1)
    rng = np.random.default_rng(3)
    leaf = ndimage.gaussian_filter(rng.normal(size=mask.shape), 12)
    gold = rgb("#c8973f") * (0.9 + 0.12 * (leaf / leaf.std())[..., None]) * edge[..., None] + rgb("#2a1a10") * (1 - edge[..., None])
    Image.fromarray((np.clip(np.dstack([gold, mask]), 0, 1) * 255).astype(np.uint8)).save(OUT / "windowgilding.png")


def old_paper(wide, tall, seed, tone="#cdb481"):
    rng = np.random.default_rng(seed)
    blot, fibre = (ndimage.gaussian_filter(rng.normal(size=(tall, wide)), s) for s in (45, 1.2))
    y, x = np.mgrid[0:tall, 0:wide]
    rim = np.minimum.reduce([x, y, wide - 1 - x, tall - 1 - y]) + 18 * blot / blot.std()
    paper = rgb(tone) * (0.94 + 0.05 * (blot / blot.std())[..., None] + 0.025 * (fibre / fibre.std())[..., None])
    paper = paper * (0.55 + 0.45 * np.clip(rim / 60, 0, 1))[..., None]
    for fold in (tall // 2,):
        paper *= 1 - 0.22 * np.exp(-(((y - fold) / 2.4) ** 2))[..., None]
    return paper


def portrait(size, seed, hat, moustache, beard, bandana):
    """An engraved bust: tone laid down first, then cut into lines."""
    rng = random.Random(seed)
    tone = Image.new("L", (size, size), 226)
    pen = ImageDraw.Draw(tone)
    p = lambda x, y: (size * x, size * y)
    oval = lambda x, y, rx, ry, fill: pen.ellipse([*p(x - rx, y - ry), *p(x + rx, y + ry)], fill=fill)
    pen.polygon([p(0.1, 1), p(0.14, 0.86), p(0.36, 0.76), p(0.64, 0.76), p(0.86, 0.86), p(0.9, 1)], fill=52)
    pen.polygon([p(0.42, 0.62), p(0.58, 0.62), p(0.6, 0.8), p(0.5, 0.88), p(0.4, 0.8)], fill=150)
    pen.polygon([p(0.36, 0.77), p(0.5, 0.92), p(0.42, 1), p(0.26, 1)], fill=78)
    pen.polygon([p(0.64, 0.77), p(0.5, 0.92), p(0.58, 1), p(0.74, 1)], fill=78)
    oval(0.5, 0.5, 0.155, 0.2, 196)
    pen.polygon([p(0.36, 0.52), p(0.4, 0.66), p(0.5, 0.715), p(0.6, 0.66), p(0.64, 0.52)], fill=186)
    oval(0.342, 0.5, 0.022, 0.045, 150), oval(0.658, 0.5, 0.022, 0.045, 130)
    pen.polygon([p(0.57, 0.36), p(0.655, 0.42), p(0.63, 0.6), p(0.56, 0.69), p(0.585, 0.52)], fill=134)
    for x in (0.435, 0.565):
        oval(x, 0.468, 0.04, 0.022, 120), oval(x, 0.47, 0.026, 0.011, 214), oval(x + 0.004, 0.47, 0.011, 0.011, 20)
        pen.line([p(x - 0.045, 0.437), p(x + 0.0, 0.424), p(x + 0.045, 0.437 + 0.008)], fill=44, width=size // 60)
    pen.line([p(0.505, 0.46), p(0.522, 0.555), p(0.488, 0.566)], fill=110, width=size // 90)
    pen.line([p(0.455, 0.625), p(0.5, 0.63), p(0.545, 0.624)], fill=70, width=size // 85)
    if beard:
        pen.polygon([p(0.35, 0.54), p(0.39, 0.6), p(0.44, 0.6), p(0.5, 0.645), p(0.56, 0.6), p(0.61, 0.6), p(0.65, 0.54), p(0.63, 0.72), p(0.5, 0.82), p(0.37, 0.72)], fill=66)
    if moustache:
        for side in (-1, 1):
            pen.polygon([p(0.5, 0.588), p(0.5 + side * 0.06, 0.594), p(0.5 + side * 0.125, 0.64), p(0.5 + side * 0.15, 0.605), p(0.5 + side * 0.125, 0.665), p(0.5 + side * 0.05, 0.634), p(0.5, 0.615)], fill=36)
    if bandana:
        pen.polygon([p(0.335, 0.535), p(0.5, 0.5), p(0.665, 0.535), p(0.63, 0.68), p(0.5, 0.86), p(0.37, 0.68)], fill=96)
        for _ in range(26):
            x, y = 0.5 + rng.uniform(-0.12, 0.12), rng.uniform(0.57, 0.76)
            oval(x, y, 0.008, 0.008, 210)
    pen.polygon([p(0.375, 0.37), p(0.39, 0.16), p(0.45, 0.12), p(0.5, 0.15), p(0.56, 0.12), p(0.615, 0.17), p(0.63, 0.37)] if hat == "tall" else [p(0.37, 0.37), p(0.385, 0.2), p(0.5, 0.165), p(0.615, 0.2), p(0.635, 0.37)], fill=40)
    pen.polygon([p(0.373, 0.33), p(0.633, 0.33), p(0.636, 0.375), p(0.37, 0.375)], fill=150)
    pen.polygon([p(0.17, 0.33), p(0.3, 0.375), p(0.5, 0.392), p(0.7, 0.375), p(0.83, 0.33), p(0.72, 0.42), p(0.5, 0.445), p(0.28, 0.42)], fill=30)
    tone = np.asarray(tone.filter(ImageFilter.GaussianBlur(size / 130))).astype(float) / 255
    y, x = np.mgrid[0:size, 0:size]
    swirl = 6 * np.sin(x / size * 5) + 10 * np.sin(y / size * 4)
    cut = lambda a: 0.5 + 0.5 * np.sin((x * math.cos(a) + y * math.sin(a) + swirl) * math.tau / 5.2)
    ink = (cut(1.2) * 0.86 > tone).astype(float)
    ink = np.maximum(ink, (cut(-0.6) * 0.55 > tone).astype(float))
    return ndimage.gaussian_filter(ink, 0.6)


def poster(name, wide, tall, seed, lines, face=None, tone="#cdb481"):
    paper = old_paper(wide, tall, seed, tone)
    canvas = Image.new("L", (wide * 2, tall * 2), 0)
    pen = ImageDraw.Draw(canvas)
    for y0, y1, text, path in lines:
        inset = 0.09
        fitted(pen, (wide * 2 * inset, tall * 2 * y0, wide * 2 * (1 - inset), tall * 2 * y1), text, path, 255)
    ink = np.asarray(canvas.resize((wide, tall), Image.LANCZOS)).astype(float) / 255
    if face:
        size = int(tall * 0.42)
        x, y = (wide - size) // 2, int(tall * 0.24)
        ink[y : y + size, x : x + size] = np.maximum(ink[y : y + size, x : x + size], portrait(size, seed, **face))
        for edge in (0, size - 1):
            ink[y + edge - 1 : y + edge + 2, x : x + size] = ink[y : y + size, x + edge - 1 : x + edge + 2] = 0.9
    worn = np.random.default_rng(seed + 9).normal(size=(tall, wide))
    ink = ink * np.clip(1.0 - 0.22 * ndimage.gaussian_filter(worn, 1.5) / ndimage.gaussian_filter(worn, 1.5).std() * 0.5, 0.5, 1)
    save(f"{name}.jpg", paper * (1 - ink[..., None] * 0.9) + rgb("#1d1510") * ink[..., None] * 0.9)


def posters():
    wanted = lambda who, crime, sum_: [(0.045, 0.165, "WANTED", WESTERN), (0.175, 0.225, "DEAD OR ALIVE", CIRCUS), (0.68, 0.755, who, WESTERN), (0.765, 0.805, crime, SERIF), (0.82, 0.925, sum_, WESTERN), (0.935, 0.965, "REWARD PAID IN GOLD · SHERIFF'S OFFICE", SERIF)]
    poster("poster_pete", 700, 960, 1, wanted("DUSTY PETE", "FOR CHEATING AT CARDS, TWICE", "$500"), {"hat": "tall", "moustache": True, "beard": False, "bandana": False})
    poster("poster_kate", 700, 960, 2, wanted("THE MASKED DEALER", "FOR THE NOON TRAIN AFFAIR", "$2,000"), {"hat": "flat", "moustache": False, "beard": False, "bandana": True}, "#d3bd8f")
    poster("poster_eli", 700, 960, 3, wanted("OLD WHISKERS", "FOR AN UNPAID HOTEL BILL", "$35"), {"hat": "flat", "moustache": True, "beard": True, "bandana": False}, "#c4aa78")
    poster("poster_show", 640, 1100, 4, [(0.04, 0.09, "ONE NIGHT ONLY", CIRCUS), (0.11, 0.24, "GRAND", WESTERN), (0.25, 0.38, "HOEDOWN", WESTERN), (0.4, 0.44, "AT THE SILVER SPUR SALOON", SERIF), (0.47, 0.56, "FIDDLES", CIRCUS), (0.57, 0.66, "PIANO", CIRCUS), (0.67, 0.76, "DANCING", CIRCUS), (0.79, 0.83, "A HOT SUPPER AT MIDNIGHT", SERIF_ITALIC), (0.86, 0.94, "SATURDAY", WESTERN)], None, "#d9c79b")
    poster("poster_rules", 760, 620, 5, [(0.07, 0.2, "HOUSE RULES", WESTERN), (0.26, 0.36, "CHECK YOUR IRON AT THE BAR", CIRCUS), (0.4, 0.5, "NO SPITTING ON THE FLOOR", CIRCUS), (0.54, 0.64, "NO HORSES PAST THE DOOR", CIRCUS), (0.68, 0.78, "BE KIND TO THE PIANO", CIRCUS), (0.84, 0.92, "NO CREDIT. DON'T ASK.", SERIF)], None, "#cfb987")


def cards():
    """Four aces, a king and a back, three across and two down."""
    w, h = 340, 476
    sheet = Image.new("RGB", (w * 3, h * 2), "#d9c9a4")
    pen = ImageDraw.Draw(sheet)
    red, black = "#8c1f1c", "#1a1614"

    def pip(kind, x, y, r):
        if kind == "spade":
            pen.polygon([(x, y - r), (x + r * 0.9, y + r * 0.25), (x - r * 0.9, y + r * 0.25)], fill=black)
            for s in (-1, 1):
                pen.ellipse([x + s * r * 0.45 - r * 0.46, y - r * 0.1, x + s * r * 0.45 + r * 0.46, y + r * 0.62], fill=black)
            pen.polygon([(x, y + r * 0.1), (x + r * 0.3, y + r), (x - r * 0.3, y + r)], fill=black)
        elif kind == "club":
            for a, b in ((0, -0.45), (-0.45, 0.22), (0.45, 0.22)):
                pen.ellipse([x + a * r - r * 0.42, y + b * r - r * 0.42, x + a * r + r * 0.42, y + b * r + r * 0.42], fill=black)
            pen.polygon([(x, y - r * 0.1), (x + r * 0.3, y + r), (x - r * 0.3, y + r)], fill=black)
        elif kind == "heart":
            for s in (-1, 1):
                pen.ellipse([x + s * r * 0.42 - r * 0.47, y - r * 0.8, x + s * r * 0.42 + r * 0.47, y + r * 0.14], fill=red)
            pen.polygon([(x - r * 0.86, y - r * 0.14), (x + r * 0.86, y - r * 0.14), (x, y + r)], fill=red)
        else:
            pen.polygon([(x, y - r), (x + r * 0.72, y), (x, y + r), (x - r * 0.72, y)], fill=red)

    font = ImageFont.truetype(SERIF, 62)
    for k, (kind, mark) in enumerate((("spade", "A"), ("heart", "A"), ("club", "A"), ("diamond", "A"), ("spade", "8"))):
        x, y = k % 3 * w, k // 3 * h
        ink = red if kind in ("heart", "diamond") else black
        pen.text((x + 40, y + 52), mark, font=font, fill=ink, anchor="mm")
        pip(kind, x + 40, y + 112, 21)
        if mark == "A":
            pip(kind, x + w / 2, y + h / 2, 82)
        else:
            for a, b in ((-1, -1.5), (1, -1.5), (-1, -0.5), (1, -0.5), (-1, 0.5), (1, 0.5), (-1, 1.5), (1, 1.5)):
                pip(kind, x + w / 2 + a * 52, y + h / 2 + b * 88, 34)
    back = Image.new("RGB", (w - 40, h - 40), "#6d1c1c")
    pen = ImageDraw.Draw(back)
    for i in range(-20, 40):
        for slant in (1, -1):
            pen.line([(i * 22, 0), (i * 22 + slant * h, h)], fill="#cbb58a", width=2)
    sheet.paste(back, (2 * w + 20, h + 20))
    save("playingcards.jpg", np.asarray(sheet).astype(float) / 255 * (0.96 + 0.03 * tiling_noise(1024, 1.2, 3)[: h * 2, : w * 3, None]))


def labels():
    """Eight bottle labels in a row."""
    texts = [("OLD MESA", "KENTUCKY STRAIGHT", "WHISKEY"), ("SILVER SPUR", "HOUSE RESERVE", "RYE"), ("COYOTE", "TWICE DISTILLED", "GIN"), ("DR. FINCH'S", "MIRACLE TONIC", "CURES ALL"), ("EL SOL", "JALISCO", "MEZCAL"), ("CROW'S", "BONDED 1874", "BOURBON"), ("ST. ELMO", "FINE OLD", "BRANDY"), ("RED ROCK", "APPLEJACK", "XXX")]
    tones = ["#d9c594", "#23211f", "#c9d0c0", "#e2d6b4", "#c58a3c", "#d8c8a0", "#5d1a1a", "#d2b57c"]
    wide, tall = 256, 320
    sheet = Image.new("RGB", (wide * 8, tall))
    pen = ImageDraw.Draw(sheet)
    for k, (lines, tone) in enumerate(zip(texts, tones)):
        x = k * wide
        ink = "#e6cf95" if k in (1, 6) else "#2a1a12"
        pen.rectangle([x, 0, x + wide, tall], fill=tone)
        pen.rectangle([x + 9, 9, x + wide - 9, tall - 9], outline=ink, width=4)
        pen.rectangle([x + 17, 17, x + wide - 17, tall - 17], outline=ink, width=1)
        fitted(pen, (x + 26, 34, x + wide - 26, 104), lines[0], WESTERN, ink)
        star(pen, x + wide / 2, 158, 36, ink)
        fitted(pen, (x + 30, 208, x + wide - 30, 234), lines[1], SERIF, ink)
        fitted(pen, (x + 30, 246, x + wide - 30, 296), lines[2], CIRCUS, ink)
    grain = tiling_noise(2048, 1.2, 4)[:tall, : wide * 8, None]
    save("bottlelabels.jpg", np.asarray(sheet).astype(float) / 255 * (0.92 + 0.05 * grain))


def painting():
    """An oil of the valley at the end of the street, from the panorama that make_mesa.py leaves."""
    from PIL import ImageFilter
    land = Image.open(ROOT.parent / "public" / "saloon" / "mesa.webp").convert("RGBA").crop((5396, 392, 6741, 1073))
    sky = np.linspace(0, 1, land.height)[:, None, None]
    back = rgb("#7d93a0") * (1 - sky) + rgb("#e2b679") * sky
    back = Image.fromarray((np.repeat(back, land.width, 1) * 255).astype(np.uint8)).convert("RGBA")
    back.alpha_composite(land)
    art = np.asarray(back.convert("RGB").filter(ImageFilter.ModeFilter(9)).resize((1200, 600), Image.LANCZOS)).astype(float) / 255
    dabs = tiling_noise(1200, 0.35, 12)[:600]
    save("mesapainting.jpg", np.clip(art * (0.86 + 0.05 * dabs[..., None]) * rgb("#fff0d2"), 0, 1))


def baize():
    size = 1024
    nap, worn = tiling_noise(size, 0.15, 1), unit(tiling_noise(size, 1.7, 2))
    colour = rgb("#2f5d3c") * (0.88 + 0.22 * worn[..., None] + 0.05 * nap[..., None])
    surface("baize", colour, nap * 0.2, np.full((size, size), 0.95), 0.7)


if __name__ == "__main__":
    for make in (damask, rose_paper, pressed_tin, patchwork, woven_rug, signs, window_gilding, posters, cards, labels, baize, painting):
        make()
    for seed, (name, code, bare) in enumerate((("creamsiding", "#d6c7a3", 0.5), ("bluesiding", "#7a8a8c", 0.35), ("ochresiding", "#b3935c", 0.55), ("greysiding", "#8b877c", 0.2), ("greensiding", "#5b6e58", 0.4), ("redsiding", "#7d4032", 0.45), ("saloonsiding", "#a88d5e", 0.6))):
        painted_siding(name, code, bare, seed=seed)
