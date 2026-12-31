"""What the two screens behind the reception desk are showing."""

import random

from make_textures import OUT
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
WIDE, TALL = 1600, 900
INK, FAINT, LINE, PAGE, BAR = (38, 46, 56), (128, 138, 148), (222, 226, 230), (247, 248, 249), (31, 58, 82)
STAYS = ((92, 142, 178), (120, 168, 142), (214, 162, 92), (168, 132, 172))
ROOMS = [100 * floor + k for floor in (1, 2) for k in range(1, 13)]


def text(d, at, words, size, fill=INK, anchor="lm", heavy=False):
    d.text(at, words, font=ImageFont.truetype(FONT, size, index=1 if heavy else 0), fill=fill, anchor=anchor)


def window(title):
    image = Image.new("RGB", (WIDE, TALL), PAGE)
    d = ImageDraw.Draw(image)
    d.rectangle((0, 0, WIDE, 64), fill=BAR)
    text(d, (32, 33), title, 30, (240, 244, 247), heavy=True)
    text(d, (WIDE - 32, 33), "21:14", 28, (200, 212, 222), "rm")
    return image, d


def bookings():
    image, d = window("Bookings")
    rng = random.Random(4)
    left, top, days = 130, 122, 14
    across, down = (WIDE - left - 24) / days, (TALL - top - 16) / len(ROOMS)
    d.rectangle((left + across * 3, top - 50, left + across * 4, TALL - 16), fill=(230, 238, 244))
    for k in range(days):
        text(d, (left + across * (k + 0.5), top - 25), f"{'MTWTFSS'[k % 7]} {9 + k}", 22, INK if k == 3 else FAINT, "mm", k == 3)
    for r, room in enumerate(ROOMS):
        y = top + r * down
        d.line((24, y, WIDE - 24, y), fill=LINE, width=2 if r % 12 == 0 else 1)
        text(d, (40, y + down / 2), str(room), 22, INK, heavy=True)
        day = rng.uniform(-2, 1.5)
        while day < days:
            stay = rng.choice((1, 2, 2, 3, 4, 5))
            a, b = max(day + 0.5, 0), min(day + stay + 0.42, days)
            if b > a and rng.random() < 0.8:
                d.rounded_rectangle((left + a * across, y + 5, left + b * across, y + down - 4), 6, fill=rng.choice(STAYS))
            day = int(day + stay + rng.choice((0, 0, 1, 2)))
    image.save(OUT / "screenrooms.jpg", quality=95)


def rooms():
    image, d = window("Rooms tonight")
    rng = random.Random(11)
    kinds = (("Occupied", (92, 142, 178)), ("Ready", (120, 168, 142)), ("Cleaning", (214, 162, 92)))
    for k, (name, tint) in enumerate(kinds):
        d.ellipse((40 + k * 200, 92, 62 + k * 200, 114), fill=tint)
        text(d, (74 + k * 200, 104), name, 24)
    for r, room in enumerate(ROOMS):
        floor, k = divmod(r, 12)
        x, y = 40 + (k % 6) * 256, 160 + floor * 366 + (k // 6) * 172
        if k == 0:
            d.line((40, y - 16, WIDE - 40, y - 16), fill=LINE, width=2)
        name, tint = rng.choices(kinds, (6, 3, 1))[0]
        d.rounded_rectangle((x, y, x + 240, y + 156), 10, fill=(255, 255, 255), outline=LINE, width=2)
        d.rounded_rectangle((x, y, x + 12, y + 156), 6, fill=tint)
        text(d, (x + 34, y + 48), str(room), 46, heavy=True)
        text(d, (x + 34, y + 104), name, 24, FAINT)
    image.save(OUT / "screenarrivals.jpg", quality=95)


if __name__ == "__main__":
    bookings(), rooms()
