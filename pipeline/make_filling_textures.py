# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""What is printed about the filling station across the road from the diner: its signs, the faces of its pumps, and the cold drinks along its back wall."""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "generated"
FONTS = "/System/Library/Fonts/Supplemental"
BLOCK, SLIM, BOLD = f"{FONTS}/Impact.ttf", f"{FONTS}/Futura.ttc", f"{FONTS}/Arial Black.ttf"
RED, ORANGE, AMBER, CREAM, INK, BLUE = (206, 24, 34), (240, 104, 24), (252, 186, 44), (250, 244, 230), (24, 22, 28), (22, 44, 110)


def write(pen, words, at, size, ink, face=BLOCK, wide=None, anchor="mm"):
    font = ImageFont.truetype(face, size)
    while wide and pen.textlength(words, font=font) > wide:
        size -= 2
        font = ImageFont.truetype(face, size)
    pen.text(at, words, font=font, fill=ink, anchor=anchor)


def sheet(wide, tall, ground):
    image = Image.new("RGB", (wide, tall), ground)
    return image, ImageDraw.Draw(image)


def save(name, image):
    image.save(OUT / f"{name}.jpg", quality=93)


def sun(pen, x, y, r, ground):
    """Half a sun going down, cut across by the horizon's haze."""
    for k, tint in enumerate((RED, ORANGE, AMBER)):
        s = r * (1 - 0.24 * k)
        pen.pieslice((x - s, y - s, x + s, y + s), 180, 360, fill=tint)
    for k, thick in enumerate((0.10, 0.075, 0.05)):
        z = y - r * (0.10 + 0.21 * k)
        pen.rectangle((x - r, z - r * thick / 2, x + r, z + r * thick / 2), fill=ground)


def signs():
    image, pen = sheet(1024, 768, CREAM)
    pen.rectangle((0, 0, 1023, 767), outline=RED, width=22)
    sun(pen, 512, 430, 330, CREAM)
    write(pen, "SUNDOWN", (512, 560), 210, RED, BOLD, 900)
    write(pen, "GASOLINE", (512, 685), 84, INK, BOLD, 640)
    save("fillbrand", image)

    image, pen = sheet(1024, 900, (246, 243, 232))
    for k, (grade, price, tint) in enumerate((("REGULAR", "89", RED), ("UNLEADED", "94", BLUE), ("SUPER", "99", INK))):
        y = 300 * k
        pen.rectangle((0, y, 1023, y + 300), outline=(150, 146, 136), width=8)
        write(pen, grade, (40, y + 60), 74, tint, BOLD, 520, "lm")
        write(pen, "SELF SERVE", (42, y + 134), 42, INK, SLIM, anchor="lm")
        write(pen, f".{price}", (700, y + 158), 270, INK, BLOCK)
        write(pen, "9", (930, y + 96), 120, INK, BLOCK)
        pen.line((890, y + 168, 970, y + 168), fill=INK, width=8)
    save("fillprice", image)

    image, pen = sheet(1536, 256, CREAM)
    sun(pen, 190, 196, 150, CREAM)
    write(pen, "SUNDOWN", (920, 132), 210, RED, BOLD, 1080)
    save("fillname", image)
    image, pen = sheet(1536, 220, RED)
    write(pen, "FOOD MART", (768, 112), 190, CREAM, BOLD, 1400)
    save("fillmart", image)
    image, pen = sheet(1024, 200, BLUE)
    write(pen, "SERVICE BAY", (512, 76), 110, CREAM, BOLD, 940), write(pen, "TIRES   BRAKES   TUNE-UPS", (512, 160), 48, AMBER, BOLD, 900)
    save("fillbay", image)


def pump():
    """Rolling figures behind glass: the sale, the gallons, the price."""
    image, pen = sheet(640, 800, (206, 204, 196))
    pen.rectangle((26, 26, 614, 470), fill=(16, 16, 18))
    for words, digits, y in (("THIS SALE  $", "12 40", 110), ("GALLONS", "13 193", 250), ("PRICE PER GALLON", "94 9", 385)):
        write(pen, words, (52, y - 52), 27, (230, 226, 214), BOLD, anchor="lm")
        x = 600 - 66 * len(digits.replace(" ", ""))
        for digit in digits.replace(" ", ""):
            pen.rectangle((x, y - 32, x + 58, y + 46), fill=(238, 234, 220))
            write(pen, digit, (x + 29, y + 7), 72, INK, BOLD), pen.line((x, y + 7, x + 58, y + 7), fill=(190, 186, 176), width=2)
            x += 64
    pen.rectangle((26, 494, 614, 640), fill=RED)
    write(pen, "UNLEADED", (320, 566), 104, CREAM, BOLD, 540)
    write(pen, "MINIMUM OCTANE  87", (320, 676), 34, INK, BOLD), write(pen, "NO SMOKING   STOP ENGINE", (320, 740), 34, RED, BOLD, 560)
    save("fillpump", image)
    image, pen = sheet(640, 200, CREAM)
    sun(pen, 105, 150, 80, CREAM), write(pen, "SELF SERVE", (410, 100), 90, RED, BOLD, 420)
    save("filltopper", image)


def cooler():
    """One glass door's worth of cans and bottles."""
    rng = np.random.default_rng(4)
    image, pen = sheet(512, 1024, (214, 226, 232))
    tints = [(200, 20, 30), (20, 60, 170), (16, 120, 60), (240, 130, 20), (250, 210, 50), (110, 50, 24), (236, 236, 240), (110, 30, 120)]
    for shelf in range(6):
        floor = 160 * (shelf + 1) + 40
        kind, x, tint, left = shelf % 2, 10, None, 0
        while x < 490:
            if not left:
                tint, left = tints[rng.integers(len(tints))], int(rng.integers(3, 6))
            left -= 1
            wide, tall = (40, 128) if kind else (44, 84)
            shade = lambda f: tuple(int(min(255, t * f)) for t in tint)
            for i in range(wide):
                f = 0.45 + 0.75 * math.sin(math.pi * (i + 4) / (wide + 8)) + (0.35 if 9 < i < 14 else 0)
                neck = 0 if not kind else (34 if abs(i - wide / 2) > 8 else 0)
                pen.line((x + i, floor - tall + neck, x + i, floor), fill=shade(f))
            pen.rectangle((x + 3, floor - 52, x + wide - 4, floor - 26), fill=(240, 236, 226))
            pen.line((x + 9, floor - 39, x + wide - 10, floor - 39), fill=shade(0.8), width=7)
            x += wide + 4
        pen.rectangle((0, floor, 511, floor + 9), fill=(120, 128, 134))
        for i in range(8):
            pen.rectangle((14 + 62 * i, floor + 1, 44 + 62 * i, floor + 14), fill=(250, 246, 120))
    save("fillcooler", image)


def bills():
    for k, (ground, ink, lines) in enumerate(((RED, CREAM, (("COLD", 190), ("POP", 210), (".35", 220))), ((250, 210, 50), INK, (("ICE", 230), ("10 LB BAG", 80), (".79", 230))), (BLUE, CREAM, (("HOT", 200), ("COFFEE", 118), (".25", 230))), (CREAM, RED, (("MILK", 170), ("GALLON", 96), ("1.89", 210))))):
        image, pen = sheet(448, 640, ground)
        pen.rectangle((14, 14, 433, 625), outline=ink, width=8)
        for (words, size), y in zip(lines, (140, 315, 495)):
            write(pen, words, (224, y), size, ink, BLOCK, 390)
        save(f"fillbill{k}", image)
    image, pen = sheet(400, 160, (240, 238, 230))
    write(pen, "RESTROOM", (200, 80), 70, INK, BOLD, 350)
    save("fillrest", image)
    image, pen = sheet(480, 400, BLUE)
    write(pen, "AIR", (240, 110), 170, CREAM, BLOCK), write(pen, "WATER", (240, 270), 130, CREAM, BLOCK), write(pen, "FREE", (240, 360), 54, AMBER, BLOCK)
    save("fillair", image)


signs(), pump(), cooler(), bills()
