# /// script
# dependencies = ["numpy", "pillow", "Hershey-Fonts"]
# ///
"""Everything printed in the diner of 110: its floor, laminate and bedspread, the menu over the counter, posters, two arcade cabinets, and the strokes its neon is bent along."""

import json
import math
from pathlib import Path

import numpy as np
from guests import NUMBERS
from HersheyFonts import HersheyFonts
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
FONTS = "/System/Library/Fonts/Supplemental"
BLOCK, SLIM, SCRIPT, ROUND = f"{FONTS}/Impact.ttf", f"{FONTS}/Futura.ttc", f"{FONTS}/Brush Script.ttf", f"{FONTS}/Arial Rounded Bold.ttf"
PINK, TEAL, VIOLET, YELLOW, CREAM, NIGHT, RED, ORANGE = (255, 62, 150), (0, 190, 190), (128, 70, 214), (255, 214, 64), (250, 240, 220), (18, 10, 44), (222, 32, 44), (255, 130, 50)


def font(path, size):
    return ImageFont.truetype(path if Path(path).exists() else "/System/Library/Fonts/Helvetica.ttc", size)


def save(name, pixels, quality=93):
    image = pixels if isinstance(pixels, Image.Image) else Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8))
    image.convert("RGB").save(OUT / name, quality=quality)


def cloud(size, seed, scales=(4, 9, 22, 60)):
    rng, sum_ = np.random.default_rng(seed), np.zeros((size, size))
    for k, cells in enumerate(scales):
        coarse = rng.random((cells, cells))
        coarse = np.pad(coarse, 2, mode="wrap")
        grown = np.asarray(Image.fromarray((coarse * 255).astype(np.uint8)).resize((size * (cells + 4) // cells,) * 2, Image.BICUBIC), float) / 255
        edge = 2 * size // cells
        sum_ += grown[edge : edge + size, edge : edge + size] / 2**k
    return (sum_ - sum_.min()) / np.ptp(sum_)


def floor(size=1024):
    """Two by two vinyl tiles, black and white, streaked as they come out of the rollers."""
    y, x = np.mgrid[0:size, 0:size]
    odd = (x // (size // 2) + y // (size // 2)) % 2
    streak = np.where(odd, cloud(size, 1, (3, 40)), cloud(size, 2, (3, 40)).T)
    tone = np.where(odd, 0.030 + 0.035 * streak**3, 0.80 - 0.10 * streak**2)
    seam = np.minimum(x % (size // 2), y % (size // 2)) < 2
    tone = np.where(seam, 0.10, tone)
    save("dinerfloor_diff.jpg", tone[..., None] * np.array((1.0, 0.985, 0.95)))
    save("dinerfloor_rough.jpg", np.repeat((0.13 + 0.10 * cloud(size, 3) + 0.4 * seam)[..., None], 3, -1))
    height = -1.0 * seam + 0.05 * cloud(size, 4)
    gy, gx = np.gradient(height)
    normal = np.dstack((-gx * 0.6, gy * 0.6, np.ones_like(gx)))
    save("dinerfloor_nor.jpg", normal / np.linalg.norm(normal, axis=-1, keepdims=True) * 0.5 + 0.5, 96)


def squiggles(name, ground, inks, size=1024, count=46, scale=1.0, seed=3):
    """The pattern of the decade: zigzags, rings, triangles and confetti, thrown so that the edges meet."""
    rng = np.random.default_rng(seed)
    big = Image.new("RGB", (size, size), ground)
    pen, spots = ImageDraw.Draw(big), []
    for k in range(count * 40):
        if len(spots) >= count:
            break
        x, y = rng.uniform(0, size, 2)
        if any(min(abs(x - a), size - abs(x - a)) ** 2 + min(abs(y - b), size - abs(y - b)) ** 2 < (118 * scale) ** 2 for a, b in spots):
            continue
        spots.append((x, y))
        ink, turn, kind = inks[len(spots) % len(inks)], rng.uniform(0, math.tau), len(spots) % 5
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                at = lambda a, b: (x + ox + scale * (a * math.cos(turn) - b * math.sin(turn)), y + oy + scale * (a * math.sin(turn) + b * math.cos(turn)))
                if kind == 0:
                    pen.line([at(-48 + 16 * i, 13 * (-1) ** i) for i in range(7)], fill=ink, width=max(2, int(9 * scale)), joint="curve")
                elif kind == 1:
                    cx, cy = at(0, 0)
                    pen.ellipse((cx - 27 * scale, cy - 27 * scale, cx + 27 * scale, cy + 27 * scale), outline=ink, width=max(2, int(9 * scale)))
                elif kind == 2:
                    pen.polygon([at(0, -32), at(29, 22), at(-29, 22)], fill=ink)
                elif kind == 3:
                    pen.line([at(-44 + 4 * i, 15 * math.sin(i * 0.72)) for i in range(23)], fill=ink, width=max(2, int(10 * scale)), joint="curve")
                else:
                    for i in range(3):
                        pen.line([at(-26, -16 + 16 * i), at(26, -16 + 16 * i)], fill=ink, width=max(2, int(6 * scale)))
    save(name, big)


def menu(wide=2400, high=560):
    """Four lit panels, one of them a picture."""
    sheet = Image.new("RGB", (wide, high), (250, 244, 228))
    pen, part = ImageDraw.Draw(sheet), wide // 4
    lists = (
        ("BREAKFAST ALL NIGHT", (("Two Eggs, Any Style", "1.95"), ("Short Stack", "1.75"), ("Orbit Omelette", "3.25"), ("Steak & Eggs", "4.95"), ("Side of Bacon", ".95"), ("Coffee, Bottomless", ".60"))),
        ("BURGERS & BASKETS", (("The Comet Burger", "2.95"), ("Cheese Comet", "3.25"), ("Patty Melt", "3.15"), ("Chili Dog", "1.85"), ("Tuna Melt", "2.75"), ("Basket of Fries", "1.10"))),
        ("FOUNTAIN & PIE", (("Thick Shake", "1.65"), ("Cherry Cola", ".75"), ("Comet Tail Sundae", "2.45"), ("Cherry Pie", "1.35"), ("Lemon Meringue", "1.45"), ("a la Mode", ".50"))),
    )
    for k, (head, rows) in enumerate(lists):
        x0 = part * (k + (k > 0))
        pen.rectangle((x0 + 14, 16, x0 + part - 14, 92), fill=(TEAL, PINK, VIOLET)[k])
        pen.text((x0 + part / 2, 54), head, font=font(BLOCK, 50), fill=CREAM, anchor="mm")
        for i, (dish, price) in enumerate(rows):
            y = 136 + i * 68
            pen.text((x0 + 34, y), dish, font=font(SLIM, 40), fill=(34, 24, 50), anchor="lm")
            pen.text((x0 + part - 34, y), price, font=font(BLOCK, 42), fill=RED, anchor="rm")
    x0 = part
    y, x = np.mgrid[0:high, 0:part]
    blend = np.clip(y / high, 0, 1)[..., None]
    sky = (np.array(NIGHT) * (1 - blend) + np.array((214, 40, 140)) * blend).astype(np.uint8)
    picture = Image.fromarray(sky)
    draw = ImageDraw.Draw(picture)
    for i in range(60):
        t = i / 60
        draw.line([(120 + 330 * t, 210 - 100 * t + 22 * (1 - t) * s) for s in (-1, 1)], fill=tuple(int(a * (1 - t) + b * t) for a, b in zip(CREAM, NIGHT)), width=5)
    draw.ellipse((88, 178, 152, 242), fill=CREAM)
    draw.text((part / 2, 350), "Comet", font=font(SCRIPT, 170), fill=CREAM, anchor="mm")
    draw.text((part / 2, 470), "GOOD FOOD  *  OPEN 24 HRS", font=font(BLOCK, 38), fill=YELLOW, anchor="mm")
    sheet.paste(picture, (x0, 0))
    for k in range(1, 4):
        pen.rectangle((part * k - 5, 0, part * k + 5, high), fill=(90, 90, 96))
    save("dinermenu.jpg", sheet)


def dusk(wide, high, horizon=0.62, stripes=True):
    """A setting sun cut into bands over a grid that runs to the horizon."""
    y, x = np.mgrid[0:high, 0:wide]
    t = np.clip(y / (high * horizon), 0, 1)[..., None]
    sky = np.array(NIGHT) * (1 - t) ** 1.5 + np.array((196, 30, 140)) * t * (1 - t) * 2.2 + np.array((255, 120, 60)) * t**4
    image = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    pen, middle, level, r = ImageDraw.Draw(image), wide / 2, high * horizon, wide * 0.27
    for row in range(int(level - r * 1.35), int(level)):
        half = r * r - (row - (level - r * 0.35)) ** 2
        share = (row - (level - r * 1.35)) / (r * 1.35)
        if half > 0 and not (stripes and share > 0.42 and (row // 9) % 4 < 4 * (share - 0.42)):
            pen.line([(middle - math.sqrt(half), row), (middle + math.sqrt(half), row)], fill=tuple(int(a * (1 - share) + b * share) for a, b in zip(YELLOW, PINK)))
    pen.rectangle((0, level, wide, high), fill=(20, 6, 48))
    for k in range(-24, 25):
        pen.line([(middle + k * 12, level), (middle + k * wide * 0.16, high)], fill=TEAL, width=2)
    for k in range(12):
        at = level + (high - level) * (k / 12) ** 2.1
        pen.line([(0, at), (wide, at)], fill=TEAL, width=2)
    return image


def lettering(image, text, spot, size, fill, path=BLOCK, rim=None, slant=0.0):
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(spot, text, font=font(path, size), fill=(*fill, 255), anchor="mm", stroke_width=size // 16 if rim else 0, stroke_fill=(*rim, 255) if rim else None)
    if slant:
        layer = layer.transform(image.size, Image.AFFINE, (1, slant, -slant * spot[1], 0, 1, 0), Image.BICUBIC)
    image.paste(layer, (0, 0), layer)


def posters():
    one = dusk(600, 880, 0.60)
    lettering(one, "NIGHT", (300, 120), 170, CREAM, rim=PINK, slant=0.18), lettering(one, "CIRCUIT II", (300, 255), 104, YELLOW, rim=VIOLET, slant=0.18)
    lettering(one, "THIS TIME IT'S AFTER DARK", (300, 838), 34, CREAM)
    save("dinerposter0.jpg", one)
    two = Image.new("RGB", (600, 880), (250, 238, 214))
    pen = ImageDraw.Draw(two)
    for k, ink in enumerate((TEAL, PINK, YELLOW)):
        pen.polygon([(0, 560 - 60 * k), (600, 330 - 60 * k), (600, 372 - 60 * k), (0, 602 - 60 * k)], fill=ink)
    pen.ellipse((360, 210, 560, 410), fill=NIGHT)
    lettering(two, "ROLLER", (300, 110), 150, RED), lettering(two, "FRIDAYS", (300, 680), 140, NIGHT), lettering(two, "MOONLITE RINK  *  ROUTE 9  *  $3 WITH SKATES", (300, 806), 26, NIGHT)
    save("dinerposter1.jpg", two)
    rng, y, x = np.random.default_rng(5), *np.mgrid[0:880, 0:600]
    night = np.array(NIGHT)[None, None] / 255 * (0.7 + 0.9 * (y / 880)[..., None])
    for _ in range(420):
        a, b, r = rng.integers(0, 600), rng.integers(0, 880), rng.uniform(0.5, 1.7)
        night[max(0, b - 2) : b + 3, max(0, a - 2) : a + 3] += rng.uniform(0.2, 0.9) * r / 2
    away, across = (x - 170) * 0.72 - (y - 520) * 0.69, (x - 170) * 0.69 + (y - 520) * 0.72
    tail = np.where(away > 0, np.exp(-((across / (12 + 0.20 * np.maximum(away, 0))) ** 2)) * np.exp(-away / 330), 0) + np.exp(-(away**2 + across**2) / 420)
    three = Image.fromarray((np.clip(night + tail[..., None] * np.array((0.85, 0.95, 1.0)), 0, 1) * 255).astype(np.uint8))
    lettering(three, "HALLEY'S COMET", (300, 92), 84, CREAM), lettering(three, "BACK FOR ONE SPRING ONLY", (300, 166), 38, YELLOW)
    lettering(three, "1986", (300, 742), 190, CREAM), lettering(three, "NEXT SHOWING 2061", (300, 848), 34, YELLOW)
    save("dinerposter2.jpg", three)


def cabinets():
    """Side, header and control panel of two games."""
    for k, (name, warm, cool) in enumerate((("COMET RUN", PINK, TEAL), ("NEON LANES", YELLOW, VIOLET))):
        side = Image.new("RGB", (640, 1400), NIGHT)
        pen = ImageDraw.Draw(side)
        for i in range(9):
            share = i / 9
            pen.polygon([(-40, 1380 - 90 * i), (680, 700 - 90 * i), (680, 760 - 90 * i), (-40, 1440 - 90 * i)], fill=tuple(int(a * (1 - share) + b * share) for a, b in zip(warm, cool)))
        pen.ellipse((330, 170, 570, 410), fill=cool), pen.ellipse((362, 202, 538, 378), fill=CREAM)
        lettering(side, name.split()[0], (320, 1180), 210, CREAM, rim=NIGHT, slant=0.2), lettering(side, name.split()[1], (320, 1330), 130, YELLOW if k == 0 else CREAM, rim=NIGHT, slant=0.2)
        save(f"arcadeside{k}.jpg", side)
        head = dusk(1024, 300, 0.80)
        lettering(head, name, (512, 150), 190, CREAM, rim=warm, slant=0.2)
        save(f"arcadehead{k}.jpg", head)
    plate = Image.new("RGB", (1024, 420), (16, 12, 26))
    pen = ImageDraw.Draw(plate)
    for i, ink in enumerate((PINK, ORANGE, YELLOW, TEAL)):
        pen.line([(0, 330 + 20 * i), (420, 330 + 20 * i), (620, 130 + 20 * i), (1024, 130 + 20 * i)], fill=ink, width=12)
    save("arcadepanel.jpg", plate)


def small():
    slip = Image.new("RGB", (300, 520), (206, 232, 206))
    pen = ImageDraw.Draw(slip)
    pen.text((150, 40), "GUEST CHECK", font=font(BLOCK, 42), fill=(20, 90, 60), anchor="mm")
    for i in range(9):
        pen.line([(14, 96 + 42 * i), (286, 96 + 42 * i)], fill=(90, 150, 120), width=2)
    for i, words in enumerate(("2 comet brgr", "1 fries", "1 choc shake", "pie x2", f"rm {NUMBERS['diner']} !")):
        pen.text((24, 78 + 42 * i), words, font=font("/System/Library/Fonts/MarkerFelt.ttc", 34), fill=(24, 34, 110), anchor="lm")
    save("dinerslip.jpg", slip)
    card = Image.new("RGB", (420, 640), RED)
    pen = ImageDraw.Draw(card)
    pen.rectangle((18, 18, 402, 622), outline=CREAM, width=6)
    lettering(card, "Comet", (210, 250), 150, CREAM, SCRIPT), lettering(card, "DINER", (210, 370), 90, YELLOW), lettering(card, "MENU", (210, 560), 44, CREAM)
    save("dinercard.jpg", card)
    door = Image.new("RGB", (600, 240), (238, 234, 224))
    lettering(door, "RESTROOMS", (300, 120), 110, (30, 30, 40))
    save("dinerrest.jpg", door)
    plate = Image.new("RGB", (512, 256), (244, 240, 226))
    lettering(plate, "88 MILES", (256, 140), 150, (24, 40, 120)), lettering(plate, "* THE DESERT STATE *", (256, 40), 34, RED)
    save("dinerplate.jpg", plate)


def neon():
    """Strokes one tube wide, a unit high, from the left."""
    signs = {}
    for key, words, face in (("comet", "Comet", "scripts"), ("diner", "DINER", "futural"), ("open", "OPEN", "futural"), ("hours", "24 HRS", "futural"), ("eat", "EAT", "futural"), ("pie", "Pie", "scripts"), ("cometdiner", "COMET DINER", "futural"), ("motel", "MOTEL", "futural"), ("gas", "GAS", "futural")):
        pen = HersheyFonts()
        pen.load_default_font(face)
        lines = [[(float(x), float(-y)) for x, y in stroke] for stroke in pen.strokes_for_text(words)]
        points = np.array([p for line in lines for p in line])
        low, high = points.min(0), points.max(0)
        tall = high[1] - low[1]
        signs[key] = {"wide": float((high[0] - low[0]) / tall), "lines": [[[round(float((x - low[0]) / tall), 4), round(float((y - low[1]) / tall), 4)] for x, y in line] for line in lines if len(line) > 1]}
    (OUT / "dinerneon.json").write_text(json.dumps(signs))


floor(), menu(), posters(), cabinets(), small(), neon()
squiggles("memphis.jpg", (236, 230, 222), (PINK, TEAL, NIGHT, YELLOW, VIOLET))
squiggles("dinerlaminate.jpg", (228, 226, 222), ((196, 150, 170), (130, 184, 186), (150, 150, 160)), count=150, scale=0.52, seed=8)
