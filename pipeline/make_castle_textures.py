"""The Count's cloth, glass and paper: a carpet and banners with his bat, leaded windows, a letter of welcome, and the notice that hangs on his coffin."""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "generated"
FONTS = "/System/Library/Fonts/Supplemental/"
GOLD, BLOOD, NIGHT = (176, 128, 58), (104, 10, 16), (16, 11, 13)
rng = np.random.default_rng(1897)


def bat(size):
    """Wings out, head up, as a coat of arms would have it."""
    half = [(0, -0.20), (0.035, -0.30), (0.055, -0.20), (0.085, -0.13), (0.17, -0.16), (0.30, -0.30), (0.40, -0.35), (0.50, -0.36), (0.49, -0.20), (0.46, 0.00), (0.42, 0.16), (0.37, 0.03), (0.30, 0.00), (0.26, 0.12), (0.25, 0.24), (0.19, 0.12), (0.13, 0.10), (0.09, 0.20), (0.05, 0.30), (0, 0.38)]
    mask = Image.new("L", (size * 2, size * 2))
    draw = ImageDraw.Draw(mask)
    for side in (-1, 1):
        draw.polygon([(size + side * x * 2 * size * 0.96, size + y * 2 * size * 0.96) for x, y in half], fill=255)
    for side in (-1, 1):
        for x, y in ((0.46, 0.00), (0.42, 0.14), (0.25, 0.22), (0.13, 0.09)):
            draw.line([(size + side * 0.14 * 2 * size, size - 0.15 * 2 * size), (size + side * x * 1.92 * size, size + y * 1.92 * size)], fill=90, width=max(1, size // 60))
    return mask.resize((size, size), Image.LANCZOS)


def woven(picture, grain=9, soft=0.6):
    """Threads, wear, and what candle smoke does in five hundred years."""
    picture = np.asarray(picture.convert("RGB").filter(ImageFilter.GaussianBlur(soft)), np.float32)
    high, wide = picture.shape[:2]
    y, x = np.mgrid[:high, :wide]
    thread = 1 + 0.10 * np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2)
    cloud = np.asarray(Image.fromarray((rng.random((max(high // 90, 3), max(wide // 90, 3))) * 255).astype(np.uint8)).resize((wide, high), Image.BICUBIC), np.float32) / 255
    noisy = picture * (thread * (0.74 + 0.40 * cloud))[..., None] + rng.normal(0, grain, (high, wide, 1))
    return Image.fromarray(noisy.clip(0, 255).astype(np.uint8))


def scroll(draw, x0, y0, x1, y1, pitch, colour, width):
    """A running vine along the longer side."""
    along, count = (y1 - y0, round((y1 - y0) / pitch)) if y1 - y0 > x1 - x0 else (x1 - x0, round((x1 - x0) / pitch))
    upright, middle, reach = y1 - y0 > x1 - x0, None, min(x1 - x0, y1 - y0) * 0.33
    middle = (x0 + x1) / 2 if upright else (y0 + y1) / 2
    spot = lambda s, off: (middle + off, y0 + s) if upright else (x0 + s, middle + off)
    draw.line([spot(s, reach * math.sin(s / along * count * math.pi)) for s in np.arange(0, along, 4)], fill=colour, width=width)
    for k in range(count):
        s, side = (k + 0.5) / count * along, 1 if k % 2 == 0 else -1
        for turn in np.linspace(-1.0, 1.0, 5):
            a, b = spot(s, reach * side), spot(s + reach * 0.95 * math.sin(turn), reach * side - side * reach * 1.1 * math.cos(turn))
            draw.line([a, b], fill=colour, width=width)
            draw.ellipse([b[0] - width * 1.4, b[1] - width * 1.4, b[0] + width * 1.4, b[1] + width * 1.4], fill=colour)


def runner():
    """The long carpet from the door to the balcony."""
    wide, high = 768, 4096
    cloth = Image.new("RGB", (wide, high), BLOOD)
    draw = ImageDraw.Draw(cloth)
    for inset, width, colour in ((0, 34, NIGHT), (34, 8, GOLD), (150, 6, GOLD), (170, 16, NIGHT), (190, 4, GOLD)):
        draw.rectangle([inset, inset, wide - 1 - inset, high - 1 - inset], outline=colour, width=width)
    for box in ((44, 150, 150, high - 150), (wide - 150, 150, wide - 44, high - 150), (150, 44, wide - 150, 150), (150, high - 150, wide - 150, high - 44)):
        scroll(draw, *box, 96, GOLD, 6)
    crest = bat(250)
    for k in range(9):
        y = int(430 + (high - 860) * k / 8)
        diamond = [(wide / 2, y - 205), (wide / 2 + 168, y), (wide / 2, y + 205), (wide / 2 - 168, y)]
        draw.polygon(diamond, fill=NIGHT)
        draw.line([*diamond, diamond[0]], fill=GOLD, width=7)
        cloth.paste(Image.new("RGB", crest.size, GOLD if k % 2 else BLOOD), (wide // 2 - 125, y - 125), crest)
    woven(cloth).save(OUT / "castlerunner.png")


def banner():
    wide, high = 768, 2048
    cloth = Image.new("RGB", (wide, high), (92, 8, 14))
    draw = ImageDraw.Draw(cloth)
    draw.rectangle([26, 26, wide - 27, high - 27], outline=GOLD, width=10)
    draw.rectangle([48, 48, wide - 49, high - 49], outline=NIGHT, width=6)
    for y in (330, high - 640):
        scroll(draw, 90, y, wide - 90, y + 90, 98, GOLD, 6)
    ring = (wide / 2, high * 0.46)
    for r, colour, width in ((292, GOLD, 12), (266, NIGHT, 400), (232, GOLD, 5)):
        draw.ellipse([ring[0] - r, ring[1] - r, ring[0] + r, ring[1] + r], outline=colour, width=min(width, r))
    crest = bat(430)
    cloth.paste(Image.new("RGB", crest.size, (188, 140, 66)), (int(ring[0]) - 215, int(ring[1]) - 200), crest)
    font = ImageFont.truetype(FONTS + "Luminari.ttf", 104)
    draw.text((wide / 2, 205), "DRĂCULEA", font=font, fill=GOLD, anchor="mm")
    woven(cloth).save(OUT / "castlebanner.png")


def leading():
    """Lozenge panes: old greenish glass that is hardly there, and lead that is."""
    size, across = 1024, 6
    glass = np.zeros((size, size, 4), np.float32)
    y, x = np.mgrid[:size, :size] / size * across
    a, b = x + y / 1.5, x - y / 1.5
    cell = (np.floor(a) * 7 + np.floor(b) * 13).astype(int) % 11
    tone = np.array([0.5, 0.9, 0.6, 1.0, 0.7, 0.4, 0.8, 1.1, 0.55, 0.75, 0.95])[cell]
    glass[..., 0], glass[..., 1], glass[..., 2], glass[..., 3] = 34 * tone, 44 * tone, 50 * tone, 34 + 20 * tone
    near = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    lead = np.clip((0.050 - near) / 0.010, 0, 1)[..., None]
    glass = glass * (1 - lead) + np.array([20, 20, 23, 255]) * lead
    Image.fromarray(glass.clip(0, 255).astype(np.uint8)).save(OUT / "castleleading.png")


def rose():
    """A round of stained glass: the bat on red, with a wreath of blue and amber round it."""
    size = 768
    glass = Image.new("RGBA", (size, size), (120, 6, 12, 232))
    draw, middle = ImageDraw.Draw(glass), size / 2
    for k in range(16):
        turn = k / 16 * 360
        colour = [(18, 30, 120, 236), (168, 84, 10, 226), (16, 70, 84, 236), (130, 8, 20, 232)][k % 4]
        draw.pieslice([0, 0, size, size], turn, turn + 22.5, fill=colour, outline=(12, 12, 14, 255), width=9)
    draw.ellipse([130, 130, size - 130, size - 130], fill=(150, 8, 14, 226), outline=(12, 12, 14, 255), width=12)
    crest = bat(420)
    glass.paste(Image.new("RGBA", crest.size, (9, 8, 11, 255)), (174, 186), crest)
    for turn in np.linspace(0, math.tau, 9)[:-1] + 0.2:
        draw.line([(middle + 252 * math.cos(turn), middle + 252 * math.sin(turn)), (middle + 214 * math.cos(turn), middle + 214 * math.sin(turn))], fill=(12, 12, 14, 255), width=9)
    glass.save(OUT / "castlerose.png")


def paper(wide, high, tone=(222, 204, 166)):
    cloud = np.asarray(Image.fromarray((rng.random((9, 7)) * 255).astype(np.uint8)).resize((wide, high), Image.BICUBIC), np.float32) / 255
    y, x = np.mgrid[:high, :wide]
    edge = np.minimum(np.minimum(x, wide - x), np.minimum(y, high - y)) / 60
    shade = (0.86 + 0.18 * cloud) * (0.72 + 0.28 * np.clip(edge, 0, 1) ** 0.5)
    return Image.fromarray((np.array(tone) * shade[..., None] + rng.normal(0, 3, (high, wide, 1))).clip(0, 255).astype(np.uint8))


def letter():
    page = paper(900, 1200)
    draw = ImageDraw.Draw(page)
    ink, blood = (34, 20, 22), (120, 10, 16)
    draw.text((450, 130), "Castle Dracula", font=ImageFont.truetype(FONTS + "Luminari.ttf", 92), fill=blood, anchor="mm")
    draw.line([(240, 200), (660, 200)], fill=blood, width=4)
    hand = ImageFont.truetype(FONTS + "Apple Chancery.ttf", 50)
    for k, line in enumerate(("My friend,", "", "Welcome to my house.", "Enter freely, and of your", "own free will.", "", "Supper is laid. I do not join", "you: I never drink ... wine.", "", "Breakfast is from seven.", "I shall be asleep.")):
        draw.text((120, 270 + k * 62), line, font=hand, fill=ink)
    draw.text((560, 1010), "D.", font=ImageFont.truetype(FONTS + "Apple Chancery.ttf", 130), fill=blood)
    for x, y, r in ((700, 940, 13), (722, 975, 7), (690, 968, 5)):
        draw.ellipse([x - r, y - r, x + r, y + r], fill=blood)
    page.save(OUT / "castleletter.png")


def notice():
    page = paper(420, 900, (206, 184, 142))
    draw = ImageDraw.Draw(page)
    blood, ink = (118, 10, 16), (30, 18, 20)
    draw.rectangle([22, 22, 397, 877], outline=blood, width=6)
    big, small = ImageFont.truetype(FONTS + "Luminari.ttf", 84), ImageFont.truetype(FONTS + "Luminari.ttf", 54)
    for y, text, font, colour in ((330, "Please", small, ink), (420, "do not", big, blood), (510, "disturb", big, blood), (610, "until", small, ink), (680, "sunset", big, blood)):
        draw.text((210, y), text, font=font, fill=colour, anchor="mm")
    crest = bat(220)
    page.paste(Image.new("RGB", crest.size, ink), (100, 90), crest)
    page.save(OUT / "castlenotice.png")


OUT.mkdir(parents=True, exist_ok=True)
for make in (runner, banner, leading, rose, letter, notice):
    make()
Image.open(OUT.parent / "castle" / "vlad.jpg").convert("RGB").resize((1024, 1240), Image.LANCZOS).save(OUT / "castlecount.png")
