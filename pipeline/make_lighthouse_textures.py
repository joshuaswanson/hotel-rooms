"""The log book and the brass instruments in the lighthouse."""

import math

import numpy as np
from make_textures import OUT, SERIF, aged_paper, save, save_normal, tiling_noise, tinted
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HAND = "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc"
INK, FAINT = (24, 22, 34), (150, 132, 108)


def face(name: str, tint: tuple, draw_fn) -> None:
    size = 1024
    image = Image.new("RGB", (size, size), tint)
    draw_fn(ImageDraw.Draw(image), size)
    save(f"{name}.jpg", aged_paper(image, seed=len(name), wear=0.025))


def around(d, s, radius, angle, text, font, turn=False):
    x, y = s / 2 + radius * math.sin(angle), s / 2 - radius * math.cos(angle)
    d.text((x, y), text, font=font, fill=INK, anchor="mm")


def hand(d, s, angle, long, wide, colour=(18, 18, 22), back=0.0):
    way, side = (math.sin(angle), -math.cos(angle)), (math.cos(angle), math.sin(angle))
    spot = lambda a, b: (s / 2 + way[0] * a + side[0] * b, s / 2 + way[1] * a + side[1] * b)
    d.polygon([spot(-back, wide * 0.6), spot(long * 0.72, wide), spot(long, 0), spot(long * 0.72, -wide), spot(-back, -wide * 0.6)], fill=colour)


def ship_clock() -> None:
    def paint(d, s):
        d.ellipse((30, 30, s - 30, s - 30), outline=INK, width=4)
        for k in range(60):
            a, inner = math.tau * k / 60, 0.415 if k % 5 else 0.395
            d.line([(s / 2 + s * r * math.sin(a), s / 2 - s * r * math.cos(a)) for r in (inner, 0.445)], fill=INK, width=4 if k % 5 else 10)
        for k, numeral in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
            around(d, s, s * 0.325, math.tau * k / 12, numeral, ImageFont.truetype(SERIF, 86))
        hand(d, s, math.tau * (7 + 38 / 60) / 12, s * 0.24, 17, back=40), hand(d, s, math.tau * 38 / 60, s * 0.36, 11, back=50)
        d.ellipse((s / 2 - 24, s / 2 - 24, s / 2 + 24, s / 2 + 24), fill=(96, 72, 30))
    face("shipclock", (232, 224, 204), paint)


def barometer() -> None:
    def paint(d, s):
        d.ellipse((30, 30, s - 30, s - 30), outline=INK, width=4)
        turn = lambda inches: math.radians(-135 + 270 * (inches - 27) / 4)
        for k in range(41):
            a, whole = turn(27 + k / 10), k % 10 == 0
            d.line([(s / 2 + s * r * math.sin(a), s / 2 - s * r * math.cos(a)) for r in (0.36 if whole else 0.385, 0.42)], fill=INK, width=9 if whole else 4)
            if whole:
                around(d, s, s * 0.30, a, str(27 + k // 10), ImageFont.truetype(SERIF, 74))
        for inches, word in ((27.45, "STORMY"), (28.5, "RAIN"), (29.0, "CHANGE"), (29.55, "FAIR"), (30.5, "DRY")):
            around(d, s, s * 0.195, turn(inches), word, ImageFont.truetype(SERIF, 40))
        hand(d, s, turn(29.4), s * 0.37, 7, (150, 116, 40), back=90), hand(d, s, turn(27.18), s * 0.38, 12, back=90)
        d.ellipse((s / 2 - 26, s / 2 - 26, s / 2 + 26, s / 2 + 26), fill=(110, 84, 36))
    face("barometer", (236, 230, 214), paint)


def log_book() -> None:
    wide, high = 1024, 1424
    image = Image.new("RGB", (wide, high), (226, 214, 184))
    d = ImageDraw.Draw(image)
    d.text((wide / 2, 74), "KEEPER'S LOG", font=ImageFont.truetype(SERIF, 52), fill=INK, anchor="mm")
    for k in range(20):
        d.line([(60, 170 + 60 * k), (wide - 60, 170 + 60 * k)], fill=FAINT, width=2)
    d.line([(214, 120), (214, high - 90)], fill=(170, 80, 70), width=3)
    lines = [("4 pm", "Wind SW 9 and rising. Glass falling"), ("", "fast. Boat hauled up and lashed."), ("5 pm", "SW 10. Seas breaking on the landing."), ("", "Lamp lit early, burning well."), ("6 pm", "SW 11. Handrail gone below the steps."), ("", "Spray over the gallery."), ("7 pm", "Force 12. Green water at the door."), ("", "Tower shakes but stands."), ("", "Have barred the door. Kettle on."), ("", ""), ("", "Do not go outside.")]
    for k, (hour, text) in enumerate(lines):
        y = 160 + 60 * k + 60
        d.text((72, y), hour, font=ImageFont.truetype(HAND, 46), fill=INK, anchor="ls"), d.text((240, y), text, font=ImageFont.truetype(HAND, 48), fill=INK, anchor="ls")
    save("logbook.jpg", aged_paper(image, seed=5, wear=0.05))


def whitewash() -> None:
    """Rubble stone under a hundred coats of lime."""
    size, across, courses = 2048, 7, 11
    rng = np.random.default_rng(31)
    wobble = [tiling_noise(size, 1.6, seed) * 16 for seed in (61, 62)]
    y, x = np.mgrid[0:size, 0:size].astype(float)
    x, y = (x + wobble[0]) % size, (y + wobble[1]) % size
    tall = size / courses
    row = np.floor(y / tall).astype(int) % courses
    inside_y = np.minimum(y % tall, tall - y % tall)
    shift, lift = rng.random(courses), rng.normal(size=(courses, across + 3))
    cuts = [np.sort((np.arange(across) + shift[r] + rng.uniform(-0.28, 0.28, across)) / across % 1) for r in range(courses)]
    inside_x, stone = np.full((size, size), 1e9), np.zeros((size, size), int)
    for r in range(courses):
        here = row == r
        marks = cuts[r] * size
        gap = np.stack([np.abs((x[here] - m + size / 2) % size - size / 2) for m in marks])
        inside_x[here] = gap.min(0)
        stone[here] = np.searchsorted(marks, x[here]) % across
    edge = np.clip(np.minimum(inside_x, inside_y) / 34, 0, 1)
    bulge = edge**0.55 * (0.8 + 0.25 * lift[row, stone])
    soft, grain = tiling_noise(size, 1.3, 63), tiling_noise(size, 0.7, 64, 60)
    height = bulge + 0.09 * soft + 0.012 * grain
    save_normal("whitewash_nor.jpg", height * 7, 0.9)
    tone = 0.70 + 0.035 * edge + 0.014 * soft + 0.006 * grain - 0.07 * (1 - edge) ** 3
    save("whitewash_diff.jpg", np.stack([tone * 1.01, tone * 0.985, tone * 0.93], -1))
    save("whitewash_rough.jpg", np.clip(0.8 + 0.04 * soft, 0, 1))


def tower_paint() -> None:
    """White and red paint over the stones, weathered in streaks."""
    source = np.asarray(Image.open(OUT / "whitewash_diff.jpg").convert("RGB")).astype(float) / 255
    size = source.shape[0]
    streaks = ndimage.gaussian_filter(np.random.default_rng(9).random((size, size)), (90, 2), mode="wrap")
    streaks = (streaks - streaks.min()) / np.ptp(streaks)
    worn = np.clip((tiling_noise(size, 1.2, 71) + 0.9 * (streaks - 0.5) * 2 - 0.9) * 1.6, 0, 1)[..., None]
    grime = (0.62 + 0.38 * np.clip(1.5 - 1.25 * streaks, 0, 1))[..., None]
    stone = np.array([0.30, 0.29, 0.27])
    for name, tint in (("towerwall", np.array([1.0, 1.0, 0.98])), ("towerband", np.array([0.56, 0.10, 0.075]))):
        save(f"{name}_diff.jpg", (source * tint * (1 - worn) + stone * worn) * grime)
        for channel in ("nor", "rough"):
            (OUT / f"{name}_{channel}.jpg").write_bytes((OUT / f"whitewash_{channel}.jpg").read_bytes())


def painted_timber(name: str, coat: tuple, undercoat: tuple, seed: int) -> None:
    """Gloss paint brushed along the grain, year over year, chipped here and there to the coat below and to the wood."""
    size = 1024
    along = lambda long, wide, k: (lambda f: (f - f.mean()) / f.std())(ndimage.gaussian_filter(np.random.default_rng(seed + k).random((size, size)), (long, wide), mode="wrap"))
    bristles, strokes, grain = along(60, 0.9, 1), along(130, 5, 2), along(200, 1.6, 3)
    blotch, crumble = tiling_noise(size, 1.5, seed + 4), tiling_noise(size, 1.5, seed + 5, 10)
    wear = 0.62 * blotch + 0.55 * crumble + 0.35 * grain
    chip, wood = (np.clip((wear - at) * 5, 0, 1) for at in (2.05, 2.5))
    crack = np.clip((along(26, 0.7, 6) - 2.7) * 2.2, 0, 1) * np.clip(blotch + 0.3, 0, 1)
    height = 0.10 * bristles + 0.16 * strokes + 0.07 * grain - 1.5 * ndimage.gaussian_filter(chip, 0.8, mode="wrap") - 0.7 * wood - 0.9 * crack
    save_normal(f"{name}_nor.jpg", height, 0.55)
    tone = (1 + 0.022 * strokes + 0.016 * bristles + 0.018 * blotch)[..., None]
    timber = np.array([0.42, 0.32, 0.22]) * (1 + 0.12 * grain[..., None])
    colour = np.array(coat) * tone
    colour = colour * (1 - chip[..., None]) + np.array(undercoat) * chip[..., None]
    colour = colour * (1 - wood[..., None]) + timber * wood[..., None]
    grime = 1 - 0.35 * crack
    save(f"{name}_diff.jpg", colour * grime[..., None])
    save(f"{name}_rough.jpg", np.clip(0.36 + 0.035 * strokes + 0.05 * blotch + 0.38 * chip + 0.2 * crack, 0.18, 1))


def sea_chart() -> None:
    """Soundings round a lonely rock, with a compass rose and the light's own sector ruled across it."""
    wide, high = 2048, 1400
    rng = np.random.default_rng(101)
    y, x = np.mgrid[0:high, 0:wide]
    relief = ndimage.gaussian_filter(rng.standard_normal((high, wide)), 90)
    relief = relief / relief.std() * 0.55 + ndimage.gaussian_filter(rng.standard_normal((high, wide)), 22) * 3.2
    coast = relief + 3.4 * np.clip((x - y * 0.35 - 1250) / 700, -1.2, 1) + 3.0 * np.exp(-((x - 700) ** 2 + (y - 820) ** 2) / 52.0**2)
    tone = np.full((high, wide, 3), (226, 214, 184), np.float32)
    tone[coast < 1.1] = (206, 212, 198)
    tone[coast < 0.2] = (220, 216, 194)
    land = coast > 1.75
    tone[land] = (214, 188, 134)
    for level in (0.2, 1.1, 1.75):
        inside = coast > level
        tone[inside ^ ndimage.binary_erosion(inside, iterations=3 if level > 1.5 else 1)] = (70, 62, 54) if level > 1.5 else (120, 124, 118)
    image = Image.fromarray(tone.astype(np.uint8))
    d = ImageDraw.Draw(image)
    small = ImageFont.truetype(SERIF, 21)
    for _ in range(620):
        a, b = int(rng.integers(90, wide - 90)), int(rng.integers(90, high - 90))
        if coast[b, a] < 1.4:
            d.text((a, b), str(max(2, int(24 - 11 * coast[b, a] + rng.integers(-2, 3)))), font=small, fill=(84, 78, 70), anchor="mm")
    rose = (1330, 330)
    for k in range(32):
        a = math.tau * k / 32
        d.line([rose, (rose[0] + 2400 * math.sin(a), rose[1] - 2400 * math.cos(a))], fill=(178, 160, 128), width=1)
    for k in range(16):
        a, long, half = math.tau * k / 16, 150 if k % 4 == 0 else 108 if k % 2 == 0 else 74, math.tau / 32
        tip = (rose[0] + long * math.sin(a), rose[1] - long * math.cos(a))
        for s, fill in ((-1, (40, 36, 40)), (1, (232, 222, 196))):
            d.polygon([rose, (rose[0] + long * 0.24 * math.sin(a + s * half), rose[1] - long * 0.24 * math.cos(a + s * half)), tip], fill=fill, outline=(40, 36, 40))
    for r in (168, 176, 200):
        d.ellipse((rose[0] - r, rose[1] - r, rose[0] + r, rose[1] + r), outline=(60, 54, 50), width=2)
    d.text((rose[0], rose[1] - 226), "N", font=ImageFont.truetype(SERIF, 44), fill=INK, anchor="mm")
    light = (700, 820)
    d.pieslice((light[0] - 300, light[1] - 300, light[0] + 300, light[1] + 300), 150, 330, outline=(150, 40, 34), width=3)
    d.ellipse((light[0] - 9, light[1] - 9, light[0] + 9, light[1] + 9), fill=(150, 40, 34))
    d.line([(180, 1230), (430, 1010), (560, 930), light], fill=(60, 60, 84), width=3)
    d.text((420, 250), "The Outer Skerries", font=ImageFont.truetype(HAND, 104), fill=INK, anchor="mm")
    d.text((420, 330), "SOUNDINGS IN FATHOMS", font=ImageFont.truetype(SERIF, 30), fill=INK, anchor="mm")
    for inset, width in ((36, 3), (48, 1), (66, 5)):
        d.rectangle((inset, inset, wide - inset, high - inset), outline=(52, 46, 44), width=width)
    for k in range(40):
        a = 66 + (wide - 132) * k / 40
        if k % 2:
            for top in (48, high - 66):
                d.rectangle((a, top, a + (wide - 132) / 40, top + 18), fill=(52, 46, 44))
    save("seachart.jpg", aged_paper(image, seed=9, wear=0.05))


if __name__ == "__main__":
    whitewash()
    tower_paint()
    painted_timber("lampred", (0.56, 0.125, 0.10), (0.66, 0.60, 0.52), 101), painted_timber("lampcream", (0.87, 0.85, 0.80), (0.52, 0.56, 0.55), 141)
    tinted("rock_boulder_dry", "skerryrock", "#4d4a47", 0.75, 1.0, 1.25), tinted("mossy_rock", "skerryweed", "#262a17", 0.35, 1.0, 1.1)
    tinted("poly_wool_herringbone", "navywool", "#22334a", 0.9, 1.0), tinted("velour_velvet", "oxblood", "#4a1c1a", 0.9, 1.0)
    ship_clock(), barometer(), log_book()
    sea_chart()
