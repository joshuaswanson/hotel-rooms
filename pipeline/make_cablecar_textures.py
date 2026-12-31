"""Cedar, camp blankets, a woven rug, and what hangs on the walls of the cable car. The map is of the valley that is really underneath."""

import math

import cv2
import numpy as np
from make_ropeway import look
from make_textures import OUT, SANS, SERIF, SERIF_ITALIC, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFont
from ropeway_plan import HALTS

RNG = np.random.default_rng(106)
font = lambda path, size: ImageFont.truetype(path, size)


def shrunk(image, wide, high):
    return np.asarray(image.resize((wide, high), Image.LANCZOS)).astype(float) / 255


def cedars():
    source = np.asarray(Image.open(OUT / "cabinplank_diff.jpg").convert("RGB")).astype(float) / 255
    tone = source.mean(-1) / source.mean()
    for name, colour, contrast in (("redcedar", "#a4744f", 0.8), ("darkcedar", "#67432e", 0.8), ("palecedar", "#c89a68", 0.7)):
        save(f"{name}_diff.jpg", rgb(colour) * np.clip(1 + (tone - 1) * contrast, 0.2, 1.6)[..., None] ** np.array([0.85, 1.0, 1.2]))
        for channel in ("nor", "rough"):
            (OUT / f"{name}_{channel}.jpg").write_bytes((OUT / f"cabinplank_{channel}.jpg").read_bytes())


def woven(name, pattern, depth=6, rough=0.92):
    high, wide = pattern.shape[:2]
    j, i = np.mgrid[:high, :wide]
    threads = 0.5 + 0.5 * np.sin((i + 2 * (j // 3)) * math.tau / 6) * np.cos(j * math.tau / 6)
    felt = np.resize(tiling_noise(1024, 0.6, 9), (high, wide))
    save(f"{name}_diff.jpg", pattern * (0.80 + 0.24 * threads + 0.05 * felt)[..., None])
    save_normal(f"{name}_nor.jpg", threads * depth + felt * 2, 0.8)
    save(f"{name}_rough.jpg", np.full((high, wide), rough))


def cloths():
    size = 1024
    camp = np.ones((size, size, 3)) * rgb("#e6dcc3")
    for low, high, colour in ((0.10, 0.17, "#1f2a44"), (0.235, 0.305, "#c98a1c"), (0.37, 0.44, "#9c2a1f"), (0.505, 0.575, "#1f4a35")):
        camp[int(low * size) : int(high * size)] = rgb(colour)
    woven("campblanket", camp)
    check = np.zeros((size, size, 3))
    band = (np.arange(size) // 128) % 2
    both = band[:, None] + band[None]
    for level, colour in ((0, "#12170f"), (1, "#1c3a22"), (2, "#2f6b3a")):
        check[both == level] = rgb(colour)
    woven("forestplaid", check)
    woven("flaxsheet", np.ones((512, 512, 3)) * rgb("#e4ddcf"), 3, 0.85)
    woven("rustwool", np.ones((512, 512, 3)) * rgb("#a4481f"))
    woven("mosswool", np.ones((512, 512, 3)) * rgb("#5d6b32"))


def rug():
    """Firs, peaks and a border of steps, knotted in five wools."""
    high, wide = 96, 60
    cloth = np.full((high, wide), 0)
    j, i = np.mgrid[:high, :wide]
    edge = np.minimum(np.minimum(i, wide - 1 - i), np.minimum(j, high - 1 - j))
    cloth[edge < 9] = 1
    cloth[(edge >= 2) & (edge < 4)] = 2
    cloth[(edge >= 5) & (edge < 8) & (((i + j) // 3) % 2 == 0)] = 3
    for centre in (19, 48, 77):
        for column in (18, 41):
            for step in range(15):
                reach = (step % 5) + step // 4 + 1
                row = centre - 8 + step
                cloth[row, column - reach + 1 : column + reach] = 2 if step % 5 < 4 else 4
            cloth[centre + 7 : centre + 9, column] = 3
    peak = lambda c: (np.abs(i - 29.5) * 0.9 + np.abs(j - c) < 8) & (edge >= 9)
    for centre in (33, 63):
        cloth[peak(centre)] = 4
        cloth[(np.abs(i - 29.5) * 0.9 + np.abs(j - centre) < 5)] = 3
        cloth[(np.abs(i - 29.5) * 0.9 + np.abs(j - centre) < 2)] = 1
    colours = np.array([rgb(c) for c in ("#dcceb0", "#5e2418", "#23402c", "#c4892c", "#8f4a2a")])
    big = np.kron(cloth, np.ones((16, 16), int))
    pattern = colours[big] * (1 + 0.10 * np.kron(RNG.standard_normal((high, wide)), np.ones((16, 16))))[..., None]
    j, i = np.mgrid[: high * 16, : wide * 16]
    knots = np.abs(np.sin(i * math.pi / 8)) ** 0.5 * np.abs(np.sin(j * math.pi / 8)) ** 0.5
    save("firrug_diff.jpg", np.clip(pattern, 0, 1) * (0.62 + 0.42 * knots)[..., None])
    save_normal("firrug_nor.jpg", knots * 7, 0.8)
    save("firrug_rough.jpg", np.full(knots.shape, 0.95))


def survey():
    """The valley from above, with the line you are hanging from drawn across it."""
    wide, high = 1800, 1350
    across, along = np.meshgrid(np.linspace(1800, -1800, wide), np.linspace(1350, -1350, high))
    height = cv2.GaussianBlur(look("near_h", along.astype(np.float32), across.astype(np.float32)), (0, 0), 4) / 0.3048
    down, right = np.gradient(cv2.GaussianBlur(height, (0, 0), 3))
    shade = np.clip(1 + 0.05 * (down + right), 0.82, 1.08)
    grey = (np.clip(look("near_c", along.astype(np.float32), across.astype(np.float32)), 0, 255) / 255).mean(-1)
    gravel = (cv2.GaussianBlur(grey, (0, 0), 5) > 0.42) & (height < 2700)
    paper = np.ones((high, wide, 3)) * rgb("#eef0dc")
    wood = smoothed(2700, 5200, height)
    paper = paper * (rgb("#cfe0b4") / rgb("#eef0dc")) ** (1 - 0.6 * wood[..., None]) * shade[..., None]
    slope = np.hypot(down, right) + 1e-3
    for gap, thick, colour in ((80, 0.55, "#b98a5a"), (400, 1.15, "#95602f")):
        away = np.abs((height / gap + 0.5) % 1 - 0.5) * gap / slope
        line = np.clip(thick + 0.5 - away, 0, 1)[..., None]
        paper = paper * (1 - line * 0.85) + rgb(colour) * line * 0.85
    paper[gravel] = paper[gravel] * 0.35 + rgb("#a9cfe4") * 0.65
    image = Image.fromarray((np.clip(paper, 0, 1) * 255).astype(np.uint8))
    sheet = Image.new("RGB", (2000, 1600), (243, 240, 224))
    sheet.paste(image, (100, 100))
    d = ImageDraw.Draw(sheet)
    d.rectangle((100, 100, 1900, 1450), outline=(40, 40, 36), width=4)
    for k in range(1, 6):
        d.line([(100 + 300 * k, 100), (100 + 300 * k, 1450)], fill=(120, 130, 120), width=1)
    for k in range(1, 5):
        d.line([(100, 100 + 270 * k), (1900, 100 + 270 * k)], fill=(120, 130, 120), width=1)
    spot = lambda v: (100 + (1800 - v) / 3600 * 1800, 100 + 675)
    a, b = spot(HALTS["left"][0]), spot(HALTS["right"][0])
    d.line([a, b], fill=(176, 28, 22), width=6)
    for k in range(1, 24):
        x = a[0] + (b[0] - a[0]) * k / 24
        d.line([(x, a[1] - 9), (x, a[1] + 9)], fill=(176, 28, 22), width=3)
    for x, y in (a, b):
        d.rectangle((x - 13, y - 13, x + 13, y + 13), fill=(176, 28, 22))
    d.text((100, 1476), "CARBON RIVER VALLEY", font=font(SERIF, 58), fill=(40, 40, 36))
    d.text((1900, 1484), "Contour interval 80 feet", font=font(SERIF_ITALIC, 38), fill=(70, 66, 56), anchor="ra")
    save("valleymap.jpg", shrunk(sheet, 1500, 1200))


def smoothed(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def fir(d, x, y, high, colour):
    for k in range(9):
        t = k / 9
        top, reach = y - high * (1 - t * 0.9), high * (0.035 + 0.17 * t)
        d.polygon([(x, top), (x + reach, top + high * 0.17), (x + reach * 0.3, top + high * 0.145), (x - reach * 0.3, top + high * 0.145), (x - reach, top + high * 0.17)], fill=colour)
    d.rectangle((x - high * 0.012, y - high * 0.06, x + high * 0.012, y), fill=colour)


def poster():
    """A park poster in eight flat inks."""
    wide, high = 1400, 2000
    image = Image.new("RGB", (wide, high), (243, 226, 186))
    d = ImageDraw.Draw(image)
    d.rectangle((60, 60, wide - 60, 1700), fill=(238, 178, 98))
    for k, colour in enumerate(((242, 194, 118), (246, 210, 142), (249, 224, 168))):
        r = 620 - 170 * k
        d.ellipse((980 - r, 470 - r, 980 + r, 470 + r), fill=colour)
    d.polygon([(60, 960), (330, 690), (520, 520), (610, 430), (690, 415), (770, 470), (930, 640), (1180, 820), (1340, 930), (1340, 1200), (60, 1200)], fill=(122, 146, 160))
    d.polygon([(610, 430), (690, 415), (770, 470), (880, 590), (820, 600), (780, 700), (735, 610), (690, 760), (640, 620), (560, 720), (530, 620), (430, 700), (520, 520)], fill=(246, 240, 224))
    for base, tall, colour, seed in ((1120, 70, (78, 112, 118), 1), (1290, 120, (48, 86, 84), 2), (1500, 210, (30, 62, 56), 3)):
        rng = np.random.default_rng(seed)
        slope = lambda x: base - 0.28 * abs(x - 700) + 40 * math.sin(x / 210 + seed)
        d.polygon([(x, slope(x)) for x in range(60, 1360, 20)] + [(1340, 1700), (60, 1700)], fill=colour)
        for x in np.arange(60, 1340, tall * 0.33):
            fir(d, x + rng.uniform(-8, 8), slope(x) + 14, tall * rng.uniform(0.7, 1.25), colour)
    d.polygon([(640, 1700), (690, 1500), (672, 1420), (700, 1360), (716, 1360), (706, 1420), (760, 1510), (800, 1700)], fill=(196, 216, 208))
    d.line([(60, 640), (560, 800), (1340, 700)], fill=(38, 34, 30), width=7)
    d.line([(560, 800), (560, 868)], fill=(38, 34, 30), width=12)
    d.rounded_rectangle((420, 868, 700, 1010), 26, fill=(166, 42, 28)), d.rectangle((420, 962, 700, 984), fill=(243, 226, 186))
    for k in range(4):
        d.rounded_rectangle((440 + 62 * k, 892, 490 + 62 * k, 948), 8, fill=(250, 226, 160))
    for x in (90, 235, 1180, 1330):
        fir(d, x, 1712, 620 + 80 * math.sin(x), (18, 40, 36))
    d.rectangle((0, 1700, wide, high), fill=(243, 226, 186)), d.rectangle((0, 0, 60, high), fill=(243, 226, 186)), d.rectangle((0, 0, wide, 60), fill=(243, 226, 186)), d.rectangle((wide - 60, 0, wide, high), fill=(243, 226, 186))
    d.text((wide / 2, 1808), "SLEEP IN THE SKY", font=font(SANS, 160), fill=(30, 62, 56), anchor="mm")
    d.text((wide / 2, 1928), "CASCADE AERIAL TRAMWAY", font=font(SANS, 84), fill=(166, 42, 28), anchor="mm")
    grain = 1 + 0.03 * tiling_noise(2048, 0.3, 2)[:2000, :1400, None]
    save("skyposter.jpg", np.asarray(image).astype(float) / 255 * grain)


def plates():
    """Sword fern, and four mushrooms, as in a naturalist's notebook."""
    wide, high = 900, 1200
    paper = Image.fromarray((np.clip(np.ones((high * 2, wide * 2, 3)) * rgb("#ece2c6") * (1 + 0.025 * np.resize(tiling_noise(1024, 1.0, 4), (high * 2, wide * 2)))[..., None], 0, 1) * 255).astype(np.uint8))
    image = paper.copy()
    d = ImageDraw.Draw(image)
    for lean, tall, tone in ((-0.55, 1500, (92, 118, 62)), (0.5, 1560, (74, 104, 52)), (0.0, 1820, (58, 88, 44))):
        spine = [(900 + lean * 700 * (t ** 1.6), 2130 - tall * t * (1 - 0.12 * abs(lean) * t)) for t in np.linspace(0, 1, 60)]
        d.line(spine, fill=(96, 78, 40), width=9)
        for k in range(5, 59):
            (x, y), (x1, y1) = spine[k], spine[k + 1]
            along = math.atan2(y1 - y, x1 - x)
            t = k / 59
            long = 250 * (min(t * 5, 1) * (1 - t) ** 0.62) + 12
            for side in (-1, 1):
                a = along + side * 1.18
                tip, back = (x + long * math.cos(a), y + long * math.sin(a)), (math.cos(along) * 13, math.sin(along) * 13)
                d.polygon([(x - back[0], y - back[1]), (x + 0.6 * (tip[0] - x) - back[0], y + 0.6 * (tip[1] - y) - back[1]), tip, (x + 0.6 * (tip[0] - x) + back[0] * 0.8, y + 0.6 * (tip[1] - y) + back[1] * 0.8), (x + back[0], y + back[1])], fill=tuple(int(c * RNG.uniform(0.88, 1.1)) for c in tone))
                d.line([(x, y), tip], fill=(120, 140, 84), width=2)
    d.text((900, 2255), "Polystichum munitum", font=font(SERIF_ITALIC, 74), fill=(66, 54, 38), anchor="mm")
    save("fernprint.jpg", shrunk(image, wide, high))
    image = paper.copy()
    d = ImageDraw.Draw(image)
    kinds = (("Cantharellus formosus", (226, 158, 52), "cup"), ("Amanita muscaria", (190, 38, 24), "spotted"), ("Boletus edulis", (138, 86, 46), "round"), ("Morchella", (150, 118, 72), "comb"))
    for k, (name, colour, shape) in enumerate(kinds):
        x, y = 500 + 800 * (k % 2), 930 + 1060 * (k // 2)
        stem = (238, 226, 198)
        d.polygon([(x - 60, y - 380), (x + 60, y - 380), (x + (50 if shape == "cup" else 105), y - 40), (x, y), (x - (50 if shape == "cup" else 105), y - 40)], fill=colour if shape == "cup" else stem, outline=(120, 100, 70))
        for s in range(-4, 5):
            d.line([(x + s * 13, y - 370), (x + s * 18, y - 50)], fill=(206, 190, 156) if shape != "cup" else (196, 128, 36), width=3)
        if shape == "cup":
            d.polygon([(x - 270, y - 560), (x - 150, y - 610), (x, y - 570), (x + 160, y - 620), (x + 270, y - 550), (x + 60, y - 330), (x - 60, y - 330)], fill=colour, outline=(150, 96, 26))
            for s in range(-9, 10):
                d.line([(x + s * 27, y - 562), (x + s * 6, y - 330)], fill=(196, 128, 36), width=4)
        elif shape == "comb":
            for ring in range(9):
                reach = 175 * math.sin(math.pi * (ring + 1.4) / 11)
                for s in np.arange(-reach, reach, 46):
                    d.ellipse((x + s, y - 850 + ring * 56, x + s + 50, y - 780 + ring * 56), fill=(96, 72, 42), outline=(186, 152, 98), width=9)
        else:
            d.pieslice((x - 300, y - 720, x + 300, y - 60), 180, 360, fill=colour, outline=(90, 50, 30)), d.ellipse((x - 298, y - 440, x + 298, y - 340), fill=(240, 228, 196), outline=(140, 110, 70))
            if shape == "spotted":
                for _ in range(26):
                    a, r = RNG.uniform(math.pi * 1.06, math.pi * 1.94), RNG.uniform(0.3, 0.9)
                    s, px, py = RNG.uniform(11, 27), x + 290 * r * math.cos(a), y - 420 + 290 * r * math.sin(a)
                    d.ellipse((px - s, py - s * 0.8, px + s, py + s * 0.8), fill=(246, 240, 222))
        d.text((x, y + 85), name, font=font(SERIF_ITALIC, 52), fill=(66, 54, 38), anchor="mm")
    save("mushroomprint.jpg", shrunk(image, wide, high))


def signs():
    def enamel(name, wide, high, lines, ground=(20, 58, 42), ink=(240, 232, 208)):
        image = Image.new("RGB", (wide * 2, high * 2), ground)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((22, 22, wide * 2 - 22, high * 2 - 22), 34, outline=ink, width=8)
        for text, size, y in lines:
            d.text((wide, y * 2), text, font=font(SANS, size * 2), fill=ink, anchor="mm")
        save(name, shrunk(image, wide, high))

    enamel("loadplate.jpg", 800, 460, (("CASCADE AERIAL TRAMWAY", 74, 92), ("CAR 2", 150, 210), ("2 GUESTS WITH LUGGAGE", 62, 330), ("OR 4 BLACK BEARS", 62, 396)))
    enamel("leverplate.jpg", 700, 220, (("STOP", 84, 112),))
    sheet = Image.open(OUT / "leverplate.jpg")
    for x, way in ((120, -1), (580, 1)):
        ImageDraw.Draw(sheet).polygon([(x + 42 * way, 110), (x - 34 * way, 66), (x - 34 * way, 154)], fill=(240, 232, 208))
    sheet.save(OUT / "leverplate.jpg", quality=94)
    image = Image.new("RGB", (400, 560), (20, 58, 42))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((16, 16, 384, 544), 30, outline=(228, 216, 182), width=9)
    d.text((200, 282), "2", font=font(SANS, 500), fill=(228, 216, 182), anchor="mm")
    save("carnumber.jpg", np.asarray(image).astype(float) / 255)
    image = Image.new("RGB", (900, 1300), (52, 78, 50))
    d = ImageDraw.Draw(image)
    d.rectangle((40, 40, 860, 1260), outline=(214, 190, 120), width=6)
    d.text((450, 220), "TREES", font=font(SERIF, 150), fill=(224, 204, 140), anchor="mm"), d.text((450, 370), "of the Pacific Slope", font=font(SERIF_ITALIC, 70), fill=(224, 204, 140), anchor="mm")
    for x, s in ((280, 430), (450, 620), (620, 480)):
        fir(d, x, 1140, s, (224, 204, 140))
    save("treebook.jpg", np.asarray(image).astype(float) / 255)


if __name__ == "__main__":
    cedars(), cloths(), rug(), survey(), poster(), plates(), signs()
