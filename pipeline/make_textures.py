"""Generate the textures that do not exist as scans: carpet, wallpaper, rug, chart, decals, artwork, plaques."""

# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///

import math
from pathlib import Path

import numpy as np
from guests import NUMBERS
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent / "assets"
SCANS = ROOT / "textures"
OUT = ROOT / "generated"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(7)
SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
SERIF_ITALIC = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
SANS = "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
SANS_ROUND = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def tiling_noise(size: int, falloff: float, seed: int = 0, low_cut: float = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    frequency = np.hypot(*np.meshgrid(np.fft.fftfreq(size) * size, np.fft.fftfreq(size) * size))
    frequency[0, 0] = 1
    amplitude = frequency**-falloff
    amplitude[frequency < low_cut] = 0
    field = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size, size))) * amplitude).real
    return field / field.std()


def save(name: str, array: np.ndarray, quality: int = 93) -> None:
    Image.fromarray((np.clip(array, 0, 1) * 255).astype(np.uint8)).save(OUT / name, quality=quality)


def save_normal(name: str, height: np.ndarray, strength: float) -> None:
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    normal = np.stack([-dx, dy, np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save(name, normal * 0.5 + 0.5, 95)


def rgb(code: str) -> np.ndarray:
    return np.array([int(code[i : i + 2], 16) for i in (1, 3, 5)]) / 255


def blend(base: np.ndarray, colour: np.ndarray, mask: np.ndarray) -> np.ndarray:
    return base * (1 - mask[..., None]) + colour * mask[..., None]


def supersampled(size: int, draw_fn, mode: str = "L", factor: int = 2):
    canvas = Image.new(mode, (size * factor, size * factor), 0)
    draw_fn(ImageDraw.Draw(canvas), size * factor)
    return np.asarray(canvas.resize((size, size), Image.LANCZOS)).astype(float) / 255


def carpet() -> None:
    size = 2048

    def trellis(width):
        def draw(d, s):
            cell = s / 4
            for i in range(-1, 6):
                for j in range(-1, 11):
                    cx, cy = i * cell + (j % 2) * cell / 2, j * cell / 2
                    points = []
                    for k in range(121):
                        t = k / 120 * math.tau
                        r = cell * 0.5 * (1 + 0.16 * math.cos(4 * t)) * 0.93
                        points.append((cx + r * math.cos(t) * 0.86, cy + r * math.sin(t) * 0.86))
                    d.line(points, fill=255, width=int(width * s), joint="curve")

        return draw

    def medallions(d, s):
        cell = s / 4
        for i in range(-1, 6):
            for j in range(-1, 11):
                cx, cy = i * cell + (j % 2) * cell / 2, j * cell / 2
                for k in range(8):
                    t = k / 8 * math.tau
                    reach = cell * (0.2 if k % 2 == 0 else 0.13)
                    side = cell * 0.045
                    tip = (cx + reach * math.cos(t), cy + reach * math.sin(t))
                    a = (cx + reach * 0.5 * math.cos(t) - side * math.sin(t), cy + reach * 0.5 * math.sin(t) + side * math.cos(t))
                    b = (cx + reach * 0.5 * math.cos(t) + side * math.sin(t), cy + reach * 0.5 * math.sin(t) - side * math.cos(t))
                    d.polygon([(cx, cy), a, tip, b], fill=255)
                r = cell * 0.035
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)

    wide = supersampled(size, trellis(0.013))
    thin = supersampled(size, trellis(0.0035))
    flower = supersampled(size, medallions)
    wobble = [tiling_noise(size, 0.6, s, 60) * 1.3 for s in (1, 2)]
    grid = np.mgrid[0:size, 0:size].astype(float)
    warp = lambda m: ndimage.map_coordinates(m, [grid[0] + wobble[0], grid[1] + wobble[1]], order=1, mode="wrap")
    wide, thin, flower = map(warp, (wide, thin, flower))

    fibre = tiling_noise(size, 0.25, 3, 90)
    tuft = ndimage.gaussian_filter(RNG.normal(size=(size, size)), 1.6, mode="wrap")
    tuft /= tuft.std()
    colour = np.ones((size, size, 3)) * rgb("#5a4a3f")
    colour = blend(colour, rgb("#a8947a"), np.clip(wide * 0.95, 0, 1))
    colour = blend(colour, rgb("#3d3230"), np.clip(thin, 0, 1))
    colour = blend(colour, rgb("#3f4f5e"), np.clip(flower * 0.9, 0, 1))
    shade = 1 + 0.10 * tuft + 0.05 * fibre + 0.035 * tiling_noise(size, 1.4, 4)
    save("carpet_diff.jpg", colour * shade[..., None])
    save_normal("carpet_nor.jpg", tuft * 0.8 + 0.4 * fibre + 1.5 * wide, 0.45)
    save("carpet_rough.jpg", np.clip(0.95 + 0.02 * tuft, 0, 1))


def wallpaper() -> None:
    size = 2048
    vertical = ndimage.gaussian_filter1d(RNG.normal(size=(size, size)), 22, axis=0, mode="wrap")
    horizontal = ndimage.gaussian_filter1d(RNG.normal(size=(size, size)), 9, axis=1, mode="wrap")
    weave = vertical / vertical.std() + 0.6 * horizontal / horizontal.std()
    colour = np.ones((size, size, 3)) * rgb("#cbbda3")
    colour = colour * (1 + 0.028 * weave + 0.015 * tiling_noise(size, 1.5, 9))[..., None]
    save("wallpaper_diff.jpg", colour)
    save_normal("wallpaper_nor.jpg", weave, 0.12)
    save("wallpaper_rough.jpg", 0.62 + 0.03 * weave)


def rug() -> None:
    w, h = 1536, 2304
    f = 2
    canvas = Image.new("RGB", (w * f, h * f), "#14283a")
    d = ImageDraw.Draw(canvas)
    s = lambda v: v * f

    def band(inset, colour):
        d.rectangle([s(inset), s(inset), s(w - inset), s(h - inset)], fill=colour)

    band(18, "#c3a878"), band(30, "#5b1a1f"), band(66, "#c3a878"), band(74, "#0f2233")
    band(236, "#c3a878"), band(246, "#5b1a1f"), band(280, "#c3a878"), band(288, "#6e1f24")

    def rosette(cx, cy, r, petals, colours):
        for ring, colour in enumerate(colours):
            radius = r * (1 - ring / len(colours))
            points = []
            for k in range(361):
                t = math.radians(k)
                points.append((s(cx + radius * (1 + 0.18 * math.cos(petals * t)) * math.cos(t)), s(cy + radius * (1 + 0.18 * math.cos(petals * t)) * math.sin(t))))
            d.polygon(points, fill=colour)

    def vine(points, colour, width):
        d.line([(s(x), s(y)) for x, y in points], fill=colour, width=s(width), joint="curve")

    border = 155
    for k in range(12):
        x = 155 + (w - 310) * k / 11
        for y in (border, h - border):
            rosette(x, y, 40 if k % 2 else 27, 8, ["#c3a878", "#7a262a", "#d8c49a", "#14283a"])
    for k in range(1, 18):
        y = 155 + (h - 310) * k / 18
        for x in (border, w - border):
            rosette(x, y, 40 if k % 2 else 27, 8, ["#c3a878", "#7a262a", "#d8c49a", "#14283a"])
    for side in (1, -1):
        vine([(border + side * 42 * math.sin(t / 32), 100 + t) for t in range(0, h - 200, 6)], "#8f7a52", 4)
        vine([(w - border + side * 42 * math.sin(t / 32), 100 + t) for t in range(0, h - 200, 6)], "#8f7a52", 4)
        vine([(100 + t, border + side * 42 * math.sin(t / 32)) for t in range(0, w - 200, 6)], "#8f7a52", 4)
        vine([(100 + t, h - border + side * 42 * math.sin(t / 32)) for t in range(0, w - 200, 6)], "#8f7a52", 4)

    cx, cy = w / 2, h / 2
    rng = np.random.default_rng(5)
    for row in range(17):
        for column in range(9):
            x = 350 + column * (w - 700) / 8 + (row % 2) * 50 - 25
            y = 350 + row * (h - 700) / 16
            sweep = [(x + 46 * math.sin(a / 9) * (1 + a / 60), y + a - 30) for a in range(0, 60, 4)]
            vine(sweep, "#a58a5a", 4)
            rosette(x, y, 17 + 6 * rng.random(), 6, ["#c3a878", "#1b3348", "#d8c49a"])
    rosette(cx, cy, 440, 12, ["#c3a878", "#14283a", "#14283a", "#8f7a52", "#5b1a1f", "#5b1a1f", "#c3a878", "#1b3348", "#d8c49a", "#5b1a1f"])
    for ring, (radius, count, size) in enumerate(((330, 24, 24), (205, 16, 22), (110, 10, 15))):
        for k in range(count):
            t = k / count * math.tau
            rosette(cx + radius * math.cos(t), cy + radius * math.sin(t), size, 6, ["#d8c49a", "#7a262a", "#c3a878"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (w / 2 - 288), cy + sy * (h / 2 - 288)
            for radius, colour in ((300, "#c3a878"), (285, "#14283a"), (190, "#c3a878"), (180, "#5b1a1f"), (90, "#d8c49a"), (70, "#1b3348")):
                points = [(x, y)]
                for k in range(0, 91):
                    t = math.radians(k)
                    r = radius * (1 + 0.05 * math.cos(16 * t))
                    points.append((x - sx * r * math.cos(t), y - sy * r * math.sin(t)))
                d.polygon([(s(a), s(b)) for a, b in points], fill=colour)

    image = np.asarray(canvas.resize((w, h), Image.LANCZOS)).astype(float) / 255
    knots = RNG.normal(size=(h, w))
    knots = ndimage.gaussian_filter(knots, (0.7, 1.3))
    knots /= knots.std()
    abrash = ndimage.gaussian_filter1d(RNG.normal(size=h), 26)
    abrash = (abrash / abrash.std())[:, None]
    image = image * (1 + 0.09 * knots + 0.05 * abrash)[..., None] * np.array([0.9, 0.84, 0.76])
    save("rug_diff.jpg", image)
    save_normal("rug_nor.jpg", knots + 0.5 * ndimage.gaussian_filter1d(RNG.normal(size=(h, w)), 5, axis=1), 0.3)
    save("rug_rough.jpg", np.full((64, 64), 0.96))


def sea_chart() -> None:
    w, h = 2048, 1400
    terrain = tiling_noise(2048, 1.75, 42)[:h, :w]
    terrain += 0.5 * np.linspace(-1.4, 1.2, w)[None, :]
    paper = np.ones((h, w, 3)) * rgb("#dcc79a")
    stain = tiling_noise(2048, 1.6, 8)[:h, :w]
    paper *= (1 + 0.05 * stain + 0.02 * RNG.normal(size=(h, w)))[..., None]
    land = 1 / (1 + np.exp(-(terrain - 1.0) * 60))
    paper = blend(paper, rgb("#b99a5f"), land * 0.75)
    for level, strength in ((1.0, 1.0), (0.8, 0.5), (0.55, 0.4), (0.25, 0.32), (-0.1, 0.25), (-0.5, 0.2)):
        gradient = np.hypot(*np.gradient(terrain)) + 1e-5
        line = np.clip(1.6 - np.abs(terrain - level) / gradient, 0, 1)
        paper = blend(paper, rgb("#3a2614"), line * strength)
    canvas = Image.fromarray((np.clip(paper, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(canvas, "RGBA")
    ink = (58, 38, 20, 150)
    for cx, cy, r in ((520, 940, 170), (1240, 420, 90)):
        for k in range(32):
            t = k / 32 * math.tau
            d.line([(cx, cy), (cx + 2600 * math.cos(t), cy + 2600 * math.sin(t))], fill=(110, 40, 30, 46), width=2)
        for ring in (1, 0.93, 0.6):
            d.ellipse([cx - r * ring, cy - r * ring, cx + r * ring, cy + r * ring], outline=ink, width=3)
        for order, reach, colour in ((8, 0.62, (120, 40, 30, 220)), (4, 1.12, (40, 30, 24, 240))):
            for k in range(order):
                t = k / order * math.tau + (math.pi / 8 if order == 8 else 0)
                tip = (cx + r * reach * math.cos(t), cy + r * reach * math.sin(t))
                for sign, alpha in ((1, colour), (-1, (220, 199, 154, 255))):
                    side = (cx + r * 0.16 * math.cos(t + sign * math.pi / order), cy + r * 0.16 * math.sin(t + sign * math.pi / order))
                    d.polygon([(cx, cy), side, tip], fill=alpha, outline=(40, 30, 24, 255))
    small = ImageFont.truetype(SERIF, 22)
    for _ in range(260):
        x, y = int(RNG.integers(60, w - 80)), int(RNG.integers(60, h - 80))
        if terrain[y, x] < 0.85:
            d.text((x, y), str(int(4 + max(0, 0.9 - terrain[y, x]) * 38 + RNG.integers(0, 5))), font=small, fill=(58, 38, 20, 170))
    title = ImageFont.truetype(SERIF_ITALIC, 82)
    d.text((1180, 1090), "Mare Incognitum", font=title, fill=(50, 32, 18, 235))
    d.text((1184, 1190), "Soundings in Fathoms  ·  MDCCCLXIX", font=ImageFont.truetype(SERIF, 32), fill=(50, 32, 18, 220))
    for inset, width in ((24, 3), (34, 12), (54, 3)):
        d.rectangle([inset, inset, w - inset, h - inset], outline=(50, 32, 18, 220), width=width)
    canvas.save(OUT / "chart.jpg", quality=92)


def globe() -> None:
    field = tiling_noise(2048, 1.8, 91)[:1024]
    latitude = np.linspace(-1, 1, 1024)[:, None]
    field = field - 0.9 * np.abs(latitude) ** 6
    land = 1 / (1 + np.exp(-(field - 0.35) * 40))
    paper = np.ones((1024, 2048, 3)) * rgb("#7f9a8e")
    paper = blend(paper, rgb("#c2a469"), land)
    paper = blend(paper, rgb("#8f5f35"), np.clip((field - 0.9) * 1.6, 0, 0.7))
    coast = np.clip(1.6 - np.abs(field - 0.35) / (np.hypot(*np.gradient(field)) + 1e-5), 0, 1)
    paper = blend(paper, rgb("#3a2614"), coast * 0.8)
    paper[:, ::171] *= 0.6
    paper[::128] *= 0.6
    save("globe.jpg", paper * (1 + 0.04 * tiling_noise(2048, 1.2, 92)[:1024])[..., None])


def corridor_art() -> None:
    palettes = [("#d9cdb8", "#8a7a63", "#3f5362", "#b0763f"), ("#e0d6c4", "#5d6b5e", "#a98f63", "#2f3a3d"), ("#d6cfc6", "#7c4b3a", "#c49a5a", "#3c4756")]
    for index, palette in enumerate(palettes):
        w, h = 900, 1260
        field = tiling_noise(2048, 1.9, 60 + index)[:h, :w]
        detail = tiling_noise(2048, 1.1, 70 + index)[:h, :w]
        image = np.ones((h, w, 3)) * rgb(palette[0])
        vertical = np.linspace(-1, 1, h)[:, None]
        for level, code in zip((0.75, 0.1, -0.55), palette[1:]):
            edge = 1 / (1 + np.exp(-(vertical * 1.6 + 0.55 * field + 0.05 * detail - level) * 34))
            image = blend(image, rgb(code), edge * (0.86 + 0.1 * np.clip(detail, -1, 1)))
        streak = ndimage.gaussian_filter1d(RNG.normal(size=(h, w)), 40, axis=1)
        image *= (1 + 0.05 * streak / streak.std() + 0.02 * detail)[..., None]
        gold = np.clip(1.5 - np.abs(vertical * 1.6 + 0.55 * field - 0.1) / 0.008, 0, 1)
        image = blend(image, rgb("#c79c4c"), gold)
        save(f"art{index}.jpg", image)


def concrete() -> None:
    size = 2048
    cloud, grain, speck = tiling_noise(size, 1.5, 81), tiling_noise(size, 0.5, 82, 60), tiling_noise(size, 0.9, 83, 30)
    pits = np.clip((speck - 2.3) / 0.7, 0, 1)
    tone = 0.36 + 0.028 * cloud + 0.014 * grain - 0.13 * pits
    save("concrete_diff.jpg", np.stack([tone * 1.01, tone, tone * 0.965], -1))
    save("concrete_rough.jpg", np.clip(0.72 + 0.04 * cloud + 0.04 * grain, 0, 1))
    save_normal("concrete_nor.jpg", 0.03 * grain - 0.35 * pits + 0.05 * cloud, 1.6)
    roller = tiling_noise(size, 0.8, 84, 90)
    coat = 0.74 + 0.007 * cloud + 0.006 * roller
    save("paintedwall_diff.jpg", np.stack([coat * 1.005, coat, coat * 0.965], -1))
    save("paintedwall_rough.jpg", np.clip(0.55 + 0.03 * roller, 0, 1))
    save_normal("paintedwall_nor.jpg", 0.045 * roller, 1.2)


def plaques() -> None:
    for number in [100 * floor + door for floor in (1, 2) for door in range(1, 13)]:
        canvas = Image.new("RGB", (512, 512), "#2b2621")
        d = ImageDraw.Draw(canvas)
        d.rectangle([14, 14, 498, 498], outline="#8d8a84", width=5)
        font = ImageFont.truetype(SERIF, 190)
        d.text((256, 235), str(number), font=font, fill="#efece6", anchor="mm")
        for k in range(5):
            for r in range(2):
                if (number * 7 + k * 3 + r) % 3:
                    x, y = 176 + k * 40, 380 + r * 26
                    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="#c9c6c0")
        canvas.save(OUT / f"plaque{number}.png")
    canvas = Image.new("RGB", (1024, 512), "#0c3b1c")
    d = ImageDraw.Draw(canvas)
    d.text((512, 280), "EXIT", font=ImageFont.truetype(SANS_ROUND, 330), fill="#e9fff0", anchor="mm")
    canvas.save(OUT / "exit.png")


def ship_panels() -> None:
    size = 2048
    height = np.ones((size, size)) * 0.5
    rough = np.ones((size, size)) * 0.42
    rng = np.random.default_rng(21)
    canvas = Image.new("L", (size, size), 128)
    d = ImageDraw.Draw(canvas)

    def split(x0, y0, x1, y1, depth):
        w, h = x1 - x0, y1 - y0
        if depth == 0 or min(w, h) < 190:
            tone = int(rng.integers(112, 150))
            d.rounded_rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], 16, fill=tone, outline=tone - 26, width=3)
            for cx, cy in ((x0 + 25, y0 + 25), (x1 - 25, y0 + 25), (x0 + 25, y1 - 25), (x1 - 25, y1 - 25)):
                d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=88, outline=60)
                d.line([cx - 5, cy - 5, cx + 5, cy + 5], fill=40, width=3)
            return
        cut = rng.uniform(0.35, 0.65)
        if w > h:
            m = x0 + int(w * cut)
            split(x0, y0, m, y1, depth - 1), split(m, y0, x1, y1, depth - 1)
        else:
            m = y0 + int(h * cut)
            split(x0, y0, x1, m, depth - 1), split(x0, m, x1, y1, depth - 1)

    d.rectangle([0, 0, size, size], fill=40)
    split(0, 0, size, size, 4)
    height = np.asarray(canvas.filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
    save_normal("shippanel_nor.jpg", height, 5)
    grime = tiling_noise(size, 1.5, 31)
    scratch = ndimage.gaussian_filter1d(RNG.normal(size=(size, size)), 30, axis=1, mode="wrap")
    scratch /= scratch.std()
    crease = np.clip((0.35 - height) * 4, 0, 1)
    tone = 0.80 + 0.018 * grime + 0.01 * scratch - 0.5 * crease + 0.25 * (height - 0.5)
    save("shippanel_diff.jpg", tone[..., None] * np.array([1.0, 0.985, 0.95]))
    save("shippanel_rough.jpg", 0.42 + 0.05 * grime + 0.035 * scratch + 0.3 * crease)


def hex_floor() -> None:
    size = 2048
    columns, rows = 12, 14
    yy, xx = np.mgrid[0:size, 0:size] / size
    best = np.full((size, size), 9.0)
    second = np.full((size, size), 9.0)
    for j in range(-1, rows + 1):
        for i in range(-1, columns + 1):
            cx, cy = (i + 0.5 * (j % 2)) / columns, j / rows
            dist = np.hypot((xx - cx) * columns, (yy - cy) * rows * 0.8660254)
            second = np.minimum(second, np.maximum(best, dist))
            best = np.minimum(best, dist)
    edge = second - best
    groove = np.clip(1 - edge / 0.09, 0, 1)
    dimple = np.clip((0.2 - best) * 14, 0, 1)
    noise = tiling_noise(size, 1.3, 77)
    save_normal("hexfloor_nor.jpg", ndimage.gaussian_filter(dimple * 0.4 - groove, 1.5, mode="wrap"), 4)
    tone = 0.2 + 0.008 * noise - 0.13 * groove
    save("hexfloor_diff.jpg", tone[..., None] * np.array([0.95, 1.0, 1.06]))
    save("hexfloor_rough.jpg", 0.36 + 0.045 * noise + 0.35 * groove)


def ship_decals() -> None:
    def label(name, size, draw):
        canvas = Image.new("RGBA", size, (30, 33, 38, 0))
        draw(ImageDraw.Draw(canvas))
        canvas.save(OUT / f"decal_{name}.png")

    dark, orange = (34, 37, 42, 235), (226, 92, 24, 240)
    big = ImageFont.truetype(SANS, 420)
    medium = ImageFont.truetype(SANS, 110)
    tiny = ImageFont.truetype(SANS, 44)

    def deck(d):
        d.text((20, 40), str(NUMBERS["space"]), font=big, fill=dark)
        d.rectangle([24, 420, 640, 436], fill=orange)
        d.text((24, 455), "ORBITAL SUITE", font=medium, fill=dark)
        d.text((26, 575), f"DECK 0{NUMBERS['space'] // 100}   PORT SIDE   PRESSURISED", font=tiny, fill=dark)

    def caution(d):
        for k in range(-2, 16):
            d.polygon([(k * 80, 128), (k * 80 + 40, 128), (k * 80 + 104, 0), (k * 80 + 64, 0)], fill=orange)

    def service(d):
        d.text((10, 0), "O2 / N2 SERVICE", font=medium, fill=dark)
        d.text((12, 118), "MAX 1.4 BAR   VENT BEFORE OPENING", font=tiny, fill=dark)
        d.polygon([(900, 20), (980, 80), (900, 140)], fill=orange)

    def eva(d):
        d.text((10, 0), "EVA-02", font=medium, fill=dark)
        d.rectangle([12, 118, 330, 126], fill=orange)
        d.text((12, 138), "HELMET ASSY", font=tiny, fill=dark)

    label("deck", (1024, 640), deck), label("caution", (1024, 128), caution)
    label("service", (1024, 200), service), label("eva", (512, 200), eva)


def banana_leaf() -> None:
    size = 1024
    v, u = np.mgrid[0:size, 0:size] / size
    across = np.abs(u - 0.5) * 2
    slant = v * 60 - across * 9 + 0.5 * tiling_noise(size, 1.4, 5)
    veins = np.exp(-(((slant % 1) - 0.5) / 0.13) ** 2)
    rib = np.exp(-((across / 0.035) ** 2))
    patches = tiling_noise(size, 1.7, 8)
    base = blend(np.ones((size, size, 3)) * rgb("#2f4a1c"), rgb("#4d6526"), np.clip(0.5 + patches * 0.4, 0, 1))
    base = blend(base, rgb("#6d8038"), veins * 0.28)
    base = blend(base, rgb("#8f9a55"), rib)
    edge = np.clip((across - 0.93) / 0.07 + patches * 0.25, 0, 1)
    base = blend(base, rgb("#6b5028"), edge * 0.8)
    save("bananaleaf_diff.jpg", base)
    save("bananaleaf_rough.jpg", np.repeat((0.36 + 0.1 * patches * 0.3 + 0.12 * veins)[..., None], 3, 2))
    save_normal("bananaleaf_nor.jpg", veins * 0.5 + rib * 2, 3)


def kilim() -> None:
    size = 2048
    v, u = np.mgrid[0:size, 0:size] / size
    colours = [rgb(c) for c in ("#7a2a1c", "#d9c39a", "#24404a", "#b8742c", "#3b2418")]
    bands = [(0, 0.07), (4, 0.012), (1, 0.03), (4, 0.012), (3, 0.05), (2, 0.1), (1, 0.018), (0, 0.13), (3, 0.03), (2, 0.05)]
    image = np.zeros((size, size, 3))
    edge, index = 0.0, 0
    position = v % 0.502
    while edge < 0.502:
        colour, width = bands[index % len(bands)]
        inside = (position >= edge) & (position < edge + width)
        image[inside] = colours[colour]
        if width >= 0.05:
            stepped = np.floor(np.abs(((u * 14) % 1) - 0.5) * 12) / 12
            local = np.floor(np.abs((position - edge) / width - 0.5) * 12) / 12
            diamond = inside & (stepped + local < 0.42)
            image[diamond] = colours[(colour + 1) % 5]
            image[diamond & (stepped + local < 0.18)] = colours[(colour + 3) % 5]
        edge += width
        index += 1
    weave = 0.5 + 0.5 * np.sin(u * size * math.pi / 4) * np.sin(v * size * math.pi / 3)
    worn = tiling_noise(size, 1.5, 21)
    image = image * (0.82 + 0.2 * weave[..., None]) * (1 + 0.08 * worn[..., None])
    save("kilim_diff.jpg", image)
    save("kilim_rough.jpg", np.full((64, 64, 3), 0.95))
    save_normal("kilim_nor.jpg", weave, 1.2)


def field_journal() -> None:
    """An open notebook: a pressed-fern drawing on the left page and handwriting on the right."""
    page = Image.new("RGB", (2048, 1400), (226, 212, 178))
    draw = ImageDraw.Draw(page)
    rng = np.random.default_rng(6)
    ink, green = (62, 44, 30), (72, 92, 52)

    def leaf(x, y, angle, length, depth):
        steps = 26 if depth else 9
        for k in range(steps):
            t = k / steps
            nx, ny = x + math.cos(angle) * length / steps, y + math.sin(angle) * length / steps
            draw.line((x, y, nx, ny), fill=ink, width=4 if depth else 2)
            x, y, angle = nx, ny, angle + (0.012 if depth else 0.03)
            if depth and 0.1 < t:
                for side in (-1, 1):
                    leaf(x, y, angle + side * 1.05, length * 0.36 * math.sin(math.pi * min(1, 0.2 + 0.85 * t)) + 12, 0)
            elif not depth:
                size = 13 * math.sin(math.pi * min(1, t + 0.15))
                draw.ellipse((x - size, y - size * 0.6, x + size, y + size * 0.6), fill=green, outline=ink)

    leaf(520, 1230, -1.62, 1050, 1)
    for row in range(19):
        x, y = 1130, 150 + row * 58
        end = 1900 if row not in (6, 13, 18) else 1130 + int(rng.uniform(200, 560))
        while x < end:
            word = int(rng.uniform(30, 120))
            previous = (x, y)
            for k in range(0, word, 5):
                point = (x + k, y + rng.uniform(-13, 7))
                draw.line((*previous, *point), fill=ink, width=3)
                previous = point
            x += word + 22
    for k in range(90):
        shade = int(70 * (1 - k / 90))
        draw.line((1024 - k, 0, 1024 - k, 1400), fill=(226 - shade, 212 - shade, 178 - shade)) if k > 55 else None
    draw.line((1024, 0, 1024, 1400), fill=(90, 70, 50), width=8)
    aged = np.asarray(page, dtype=np.float32) / 255
    stains = tiling_noise(2048, 1.6, 9)[:1400, :2048, None]
    save("journal.jpg", aged * (0.97 + 0.05 * stains))


def aged_paper(image: Image.Image, seed: int, wear: float = 0.06) -> np.ndarray:
    pixels = np.asarray(image.convert("RGB")).astype(float) / 255
    size = max(pixels.shape[:2])
    side = 2 ** math.ceil(math.log2(size))
    fibre = tiling_noise(side, 1.4, seed)[: pixels.shape[0], : pixels.shape[1], None]
    speck = tiling_noise(side, 0.3, seed + 1)[: pixels.shape[0], : pixels.shape[1], None]
    return pixels * (1 + wear * 0.6 * fibre) * (1 + 0.025 * speck) * np.array([1, 0.985, 0.95])


def matchbox() -> None:
    """A made-up brand of kitchen matches: a swallow over a rising sun."""
    page = Image.new("RGB", (1100, 2048), (178, 42, 30))
    draw = ImageDraw.Draw(page)
    cream, ink, gold = (240, 224, 186), (30, 34, 52), (226, 164, 58)
    draw.rounded_rectangle((50, 50, 1050, 1998), 60, outline=cream, width=14)
    draw.rounded_rectangle((84, 84, 1016, 1964), 40, outline=cream, width=5)
    draw.ellipse((170, 560, 930, 1320), fill=gold)
    for k in range(36):
        t = k / 36 * math.tau
        draw.polygon([(550 + 390 * math.cos(t - 0.04), 940 + 390 * math.sin(t - 0.04)), (550 + 390 * math.cos(t + 0.04), 940 + 390 * math.sin(t + 0.04)), (550 + 470 * math.cos(t), 940 + 470 * math.sin(t))], fill=gold)
    bird = [(300, 830), (420, 850), (520, 930), (600, 860), (760, 700), (900, 640), (790, 790), (680, 960), (780, 1010), (870, 1000), (790, 1050), (700, 1070), (560, 1080), (440, 1190), (290, 1270), (400, 1130), (460, 1030), (380, 930)]
    draw.polygon(bird, fill=ink)
    draw.polygon([(520, 1010), (690, 1010), (740, 1040), (600, 1064)], fill=cream)
    draw.ellipse((800, 1014, 814, 1028), fill=cream)
    heading, small = ImageFont.truetype(SANS, 250), ImageFont.truetype(SERIF, 66)
    draw.text((550, 300), "SWALLOW", font=heading, fill=cream, anchor="mm")
    draw.text((550, 455), "KITCHEN MATCHES", font=small, fill=cream, anchor="mm")
    draw.text((550, 1500), "STRIKE", font=heading, fill=cream, anchor="mm")
    draw.text((550, 1720), "SOFTLY", font=heading, fill=cream, anchor="mm")
    draw.text((550, 1870), "average contents 45", font=ImageFont.truetype(SERIF_ITALIC, 52), fill=cream, anchor="mm")
    save("matchbox.jpg", aged_paper(page, 61, 0.1))
    grit = tiling_noise(512, 0.2, 62)
    save("striker.jpg", np.clip(rgb("#4a2a22") * (1 + 0.22 * grit[..., None]), 0, 1))


def stamps() -> None:
    """Four engraved postage stamps from nowhere in particular."""
    inks = ((38, 74, 112), (132, 44, 40), (44, 96, 66), (96, 62, 118))
    for index, ink in enumerate(inks):
        page = Image.new("RGB", (840, 1000), (238, 230, 208))
        draw = ImageDraw.Draw(page)
        draw.rectangle((50, 50, 790, 950), outline=ink, width=8)
        draw.rectangle((78, 78, 762, 800), outline=ink, width=3)
        art = Image.new("L", (840, 1000), 0)
        shape = ImageDraw.Draw(art)
        shape.rectangle((82, 82, 758, 796), fill=70)
        if index == 0:
            shape.ellipse((250, 180, 590, 520), fill=235)
            shape.polygon([(82, 796), (82, 640), (300, 460), (470, 640), (600, 520), (758, 680), (758, 796)], fill=150)
        elif index == 1:
            shape.polygon([(150, 660), (690, 470), (690, 700), (150, 720)], fill=225)
            shape.polygon([(150, 660), (420, 380), (690, 470)], fill=165)
            for x, y, r in ((300, 685, 26), (430, 640, 38), (590, 620, 30), (520, 460, 26), (400, 480, 20)):
                shape.ellipse((x - r, y - r, x + r, y + r), fill=80)
        elif index == 2:
            shape.ellipse((280, 330, 560, 720), fill=215)
            shape.pieslice((235, 230, 605, 560), 180, 360, fill=130)
            shape.rectangle((405, 170, 435, 250), fill=130)
        else:
            shape.polygon([(200, 640), (640, 640), (560, 730), (280, 730)], fill=220)
            shape.polygon([(410, 180), (410, 610), (190, 610)], fill=235)
            shape.polygon([(435, 240), (435, 610), (610, 610)], fill=190)
        tone = np.asarray(art.filter(ImageFilter.GaussianBlur(5))).astype(float) / 255
        rows, columns = np.mgrid[0:1000, 0:840]
        lines = 0.5 + 0.5 * np.sin((rows + 9 * np.sin(columns / 60)) * math.tau / 8)
        mark = (lines > tone * 1.05) & (tone > 0)
        pixels = np.asarray(page).copy()
        pixels[mark] = ink
        page = Image.fromarray(pixels)
        draw = ImageDraw.Draw(page)
        draw.text((78, 880), "MOUSEPOST", font=ImageFont.truetype(SANS, 106), fill=ink, anchor="lm")
        draw.text((762, 880), ("3c", "8c", "1c", "5c")[index], font=ImageFont.truetype(SERIF, 100), fill=ink, anchor="rm")
        if index in (0, 2):
            for k in range(3):
                draw.arc((420 + k * 30, -120 + k * 30, 1000 - k * 30, 460 - k * 30), 60, 220, fill=(40, 40, 44), width=7)
        save(f"stamp{index}.jpg", aged_paper(page, 70 + index))


def playing_card() -> None:
    page = Image.new("RGB", (1260, 1760), (244, 240, 230))
    draw = ImageDraw.Draw(page)
    red = (184, 28, 34)

    def heart(cx, cy, size, flip=1):
        points = []
        for k in range(80):
            t = k / 80 * math.tau
            points.append((cx + size * math.sin(t) ** 3, cy - flip * size * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16))
        draw.polygon(points, fill=red)

    heart(630, 880, 235)
    number = Image.new("L", (220, 260), 0)
    ImageDraw.Draw(number).text((110, 120), "A", font=ImageFont.truetype(SERIF, 230), fill=255, anchor="mm")
    page.paste(red, (30, 40), number)
    heart(140, 370, 66)
    flipped = number.rotate(180)
    page.paste(red, (1010, 1460), flipped)
    heart(1120, 1390, 66, -1)
    save("playingcard.jpg", aged_paper(page, 81, 0.05))


def ruler() -> None:
    """Three hundred millimetres of varnished boxwood."""
    wood = np.asarray(Image.open(SCANS / "white_oak_veneer_diff.jpg").convert("RGB").resize((4096, 4096))).astype(float) / 255
    strip = wood[:410] / wood.mean() * rgb("#c79a54") * 1.05
    page = Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8))
    draw = ImageDraw.Draw(page)
    font = ImageFont.truetype(SANS_ROUND, 84)
    for millimetre in range(301):
        x = 30 + millimetre * (4036 / 300)
        length = 120 if millimetre % 10 == 0 else 84 if millimetre % 5 == 0 else 52
        draw.line((x, 0, x, length), fill=(34, 24, 18), width=4)
        if millimetre % 10 == 0 and 0 < millimetre < 300:
            draw.text((x, 178), str(millimetre // 10), font=font, fill=(34, 24, 18), anchor="mm")
    draw.text((2048, 330), "SCHOOL  RULE      MADE  OF  BOXWOOD", font=ImageFont.truetype(SERIF, 62), fill=(60, 42, 30), anchor="mm")
    save("ruler.jpg", np.asarray(page).astype(float) / 255)


def cork() -> None:
    size = 1024
    coarse, fine = tiling_noise(size, 1.1, 91, 8), tiling_noise(size, 0.5, 92)
    pits = np.clip((tiling_noise(size, 1.3, 93, 14) - 1.35) * 2.5, 0, 1)
    colour = rgb("#c49a68") * (1 + 0.10 * coarse[..., None] + 0.05 * fine[..., None])
    save("cork_diff.jpg", blend(colour, rgb("#5d3c22"), pits))
    save("cork_rough.jpg", np.full((64, 64, 3), 0.9))
    save_normal("cork_nor.jpg", coarse * 0.3 - pits * 1.6, 1.4)


def patchwork() -> None:
    """Squares cut from every fabric in the house, stitched together."""
    size, count = 2048, 6
    cell = size // count
    sources = [("gingham_check", "#b5483c"), ("floral_jacquard", "#d9b25a"), ("denim_fabric", "#3f5f86"), ("wool_boucle", "#e4d8bd"), ("floral_jacquard", "#6f8f74"), ("gingham_check", "#dfa7a0"), ("cotton_jersey", "#a44b52"), ("denim_fabric", "#8aa3b8")]
    rng = np.random.default_rng(17)
    colour, relief = np.zeros((size, size, 3)), np.zeros((size, size))
    ramp = np.linspace(0, 1, cell)
    pillow = (4 * ramp * (1 - ramp))[None] ** 0.35 * (4 * ramp * (1 - ramp))[:, None] ** 0.35
    for j in range(count):
        for i in range(count):
            name, tint = sources[(i * 3 + j * 5 + int(rng.integers(0, 2))) % len(sources)]
            scan = np.asarray(Image.open(SCANS / f"{name}_diff.jpg").convert("RGB").resize((1024, 1024))).astype(float) / 255
            x, y = rng.integers(0, 1024 - cell, 2)
            patch = scan[y : y + cell, x : x + cell]
            grey = patch.mean(-1, keepdims=True) / patch.mean()
            colour[j * cell : (j + 1) * cell, i * cell : (i + 1) * cell] = np.clip(rgb(tint) * (0.35 + 0.65 * grey), 0, 1) * (0.72 + 0.28 * pillow[..., None])
            relief[j * cell : (j + 1) * cell, i * cell : (i + 1) * cell] = pillow * 14
    stitch = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(stitch)
    for k in range(count + 1):
        for t in range(0, size, 34):
            for offset in (-12, 12):
                draw.line((k * cell + offset, t, k * cell + offset, t + 18), fill=255, width=5)
                draw.line((t, k * cell + offset, t + 18, k * cell + offset), fill=255, width=5)
    thread = np.asarray(stitch).astype(float) / 255
    save("patchwork_diff.jpg", blend(colour, rgb("#efe6d2"), thread))
    save("patchwork_rough.jpg", np.full((64, 64, 3), 0.92))
    save_normal("patchwork_nor.jpg", relief + thread * 2, 0.7)


def tinted(source: str, name: str, tint: str, desaturate: float, gain: float, contrast: float = 1.0, brightest: float = 100) -> None:
    image = np.asarray(Image.open(SCANS / f"{source}_diff.jpg").convert("RGB")).astype(float) / 255
    grey = image.mean(-1, keepdims=True)
    image = image * (1 - desaturate) + grey * desaturate
    limit = np.percentile(image.mean(-1), brightest)
    image *= np.minimum(1, limit / np.maximum(image.mean(-1, keepdims=True), 1e-3))
    image = (image / image.mean() - 1) * contrast + 1
    save(f"{name}_diff.jpg", image * rgb(tint) * gain)
    for channel in ("nor", "rough"):
        (OUT / f"{name}_{channel}.jpg").write_bytes((SCANS / f"{source}_{channel}.jpg").read_bytes())


def fibres(size: int, seed: int, long: float) -> np.ndarray:
    """Streaks that run up the image and tile both ways."""
    field = sum(ndimage.gaussian_filter(np.random.default_rng(seed + k).normal(size=(size, size)), (long * scale, 0.7 * scale), mode="wrap") * scale for k, scale in enumerate((1, 2.2, 5)))
    x = np.arange(size)
    wander = (ndimage.gaussian_filter(np.random.default_rng(seed + 9).normal(size=(size, size)), 40, mode="wrap") * 1800).clip(-14, 14)
    rows, columns = np.meshgrid(x, x, indexing="ij")
    field = ndimage.map_coordinates(field, (rows, columns + wander), order=1, mode="grid-wrap")
    return (field - field.mean()) / field.std()


def coconut_skins() -> None:
    size = 1024
    patches, specks = tiling_noise(size, 1.7, 61), tiling_noise(size, 0.7, 62, 30)

    streak = fibres(size, 70, 26)
    level = np.clip(0.5 + 0.22 * streak + 0.10 * patches, 0, 1)
    colour = blend(np.broadcast_to(rgb("#3a2414"), (size, size, 3)), rgb("#8d6a45"), level)
    colour = blend(colour, rgb("#b89a72"), np.clip(streak - 1.1, 0, 1) * 0.8)
    colour = blend(colour, rgb("#8b8172"), np.clip(patches - 0.6, 0, 1) * 0.45)
    save("huskdry_diff.jpg", colour), save_normal("huskdry_nor.jpg", streak, 0.75), save("huskdry_rough.jpg", 0.88 + 0.06 * streak)

    streak = fibres(size, 80, 14)
    level = np.clip(0.42 + 0.26 * streak + 0.08 * patches, 0, 1)
    colour = blend(np.broadcast_to(rgb("#3d2514"), (size, size, 3)), rgb("#8a5c36"), level)
    colour = blend(colour, rgb("#c09462"), np.clip(streak - 0.9, 0, 1) * 0.9)
    save("huskhair_diff.jpg", colour), save_normal("huskhair_nor.jpg", streak, 1.2), save("huskhair_rough.jpg", 0.92 + 0.05 * streak)

    streak = fibres(size, 90, 60)
    colour = blend(np.broadcast_to(rgb("#5f7a24"), (size, size, 3)), rgb("#93a03c"), np.clip(0.45 + 0.3 * patches + 0.08 * streak, 0, 1))
    colour = blend(colour, rgb("#8a6a35"), np.clip(patches * 0.7 + specks * 0.35 - 0.95, 0, 1) * 0.85)
    colour = blend(colour, rgb("#4a3a1c"), np.clip(specks - 2.3, 0, 1))
    save("huskgreen_diff.jpg", colour), save_normal("huskgreen_nor.jpg", streak * 0.5 + specks * 0.15, 0.35), save("huskgreen_rough.jpg", 0.42 + 0.12 * np.clip(patches, 0, 2) + 0.03 * specks)


def laid_rope() -> None:
    """One strand of a rope across, one turn of its twist up; the yarns run along the rope, so they cross the strand at a slant."""
    size = 1024
    u, v = np.meshgrid(np.arange(size) / size, np.arange(size) / size)
    along = (u - 3 * v) % 1
    wobble = 0.004 * tiling_noise(size, 2.0, 120)
    yarn = np.abs(np.sin(np.pi * 9 * (along + wobble))) ** 0.6
    hairs = ndimage.gaussian_filter1d(np.random.default_rng(121).normal(size=(size, size)), 34, axis=0, mode="wrap")
    rows, columns = np.indices((size, size))
    hairs = hairs[rows, (columns - 3 * rows) % size]
    hairs /= hairs.std()
    groove = np.clip(np.minimum(u, 1 - u) / 0.2, 0, 1) ** 0.7
    stray = np.clip(hairs - 1.7, 0, 1)
    tone = (0.6 + 0.4 * yarn) * (1 + 0.17 * hairs) * (0.22 + 0.78 * groove) * (1 + 0.07 * tiling_noise(size, 1.6, 122))
    colour = blend(rgb("#a5814f") * tone[..., None] * 1.12, rgb("#dcc290"), stray * 0.6 * groove)
    save("laidrope_diff.jpg", colour), save_normal("laidrope_nor.jpg", yarn * 2.2 + hairs * 0.45, 1.1), save("laidrope_rough.jpg", 0.93 + 0.03 * hairs)


def log_ends() -> None:
    """Four sawn log ends in a 2 x 2 atlas; each cell spans the log from edge to edge."""
    size = 1024
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    colours, heights, roughs = [], [], []
    for index in range(4):
        rng = np.random.default_rng(900 + index)
        blotch, grit, streaks = tiling_noise(size, 1.8, 910 + index), tiling_noise(size, 0.6, 920 + index, 40), tiling_noise(size, 0.9, 930 + index, 12)
        warp, jag = tiling_noise(size, 2.4, 940 + index), tiling_noise(size, 1.7, 950 + index, 14)
        pith = rng.uniform(-0.13, 0.13, 2)
        rim = np.hypot(x, y)
        dx, dy = x - pith[0] * (1 - rim), y - pith[1] * (1 - rim)
        radius, angle = np.hypot(dx, dy) * (1 + 0.035 * warp), np.arctan2(dy, dx)

        edges = np.r_[0, np.cumsum(rng.uniform(0.45, 1.5, 19) * np.linspace(1.25, 0.75, 19))]
        ring = np.interp(radius, edges / edges[-1] * 1.02, np.arange(20))
        within = ring - np.floor(ring)
        strength = rng.uniform(0.45, 1, 21)[np.floor(ring).astype(int)]
        latewood = within**2.6 * np.clip((1 - within) / 0.1, 0, 1) * strength

        turn = angle / math.tau + 0.5
        fibre = ndimage.map_coordinates(streaks, [(turn * size * 3) % size, radius * size * 0.06], order=1, mode="wrap")

        checks = np.zeros_like(radius)
        for k in range(9):
            long = k < 3
            start, stop = (0.0, rng.uniform(0.55, 0.9)) if long else (rng.uniform(0.45, 0.7), 0.95)
            heading = (k + rng.uniform(-0.35, 0.35)) / (3 if long else 6) * math.tau + index
            wander = 0.02 * np.sin(radius * rng.uniform(5, 9) + rng.uniform(0, 6)) + 0.012 * warp + 0.007 * jag
            away = np.abs((angle - heading - wander + math.pi) % math.tau - math.pi) * radius
            along = np.clip((radius - start) / (stop - start), 0, 1)
            open_ = (1 - along) ** 0.7 if long else along**0.8
            width = (0.011 if long else 0.008) * open_ * ((radius >= start) & (radius <= stop))
            checks = np.maximum(checks, np.clip((width - away) / 0.004 + 0.4, 0, 1) * (width > 0.0008))

        lean = rng.uniform(0, math.pi)
        across = x * math.cos(lean) + y * math.sin(lean) + 0.12 * (x * math.sin(lean) - y * math.cos(lean)) ** 2
        kerf = np.sin(across * 190 + 1.2 * warp) * np.clip(0.55 + 0.4 * blotch, 0, 1)

        bark = np.clip((rim - 0.935 - 0.008 * warp - 0.007 * jag) / 0.012, 0, 1)
        heart = np.clip((0.5 + 0.05 * warp - radius) / 0.12, 0, 1)
        colour = blend(np.broadcast_to(rgb("#a58a68"), (size, size, 3)), rgb("#8a6440"), heart * 0.75)
        colour = blend(colour, rgb("#56391f"), latewood * 0.72)
        colour = colour * (1 + 0.075 * np.clip(fibre, -2, 2) + 0.03 * np.clip(grit, -2, 2) + 0.035 * kerf)[..., None]
        colour = blend(colour, rgb("#7d766b"), np.clip(0.28 + 0.3 * blotch, 0, 0.6))
        colour = blend(colour, rgb("#3c2c1d"), np.clip((rim - 0.72) / 0.25, 0, 1) * np.clip(0.35 + 0.3 * blotch, 0, 0.7))
        colour = blend(colour, rgb("#2e2116"), bark * 0.9)
        colour = blend(colour, rgb("#130c07"), checks * 0.95)
        colours.append(np.clip(colour, 0, 1))
        heights.append(1.3 * latewood + 0.35 * kerf + 0.22 * fibre + 0.2 * grit - 5 * checks + bark * (0.6 * grit - 1.5))
        roughs.append(np.clip(0.84 - 0.06 * latewood + 0.04 * grit + 0.1 * checks, 0, 1))

    atlas = lambda cells: np.concatenate([np.concatenate(cells[:2], 1), np.concatenate(cells[2:], 1)], 0)
    save("logend_diff.jpg", atlas(colours)), save_normal("logend_nor.jpg", atlas(heights), 0.9), save("logend_rough.jpg", atlas(roughs))


if __name__ == "__main__":
    coconut_skins(), log_ends(), laid_rope()
    carpet(), wallpaper(), rug(), sea_chart(), globe(), corridor_art(), concrete(), plaques(), ship_panels(), hex_floor(), ship_decals(), banana_leaf(), kilim(), field_journal(), matchbox(), stamps(), playing_card(), ruler(), cork(), patchwork()
    tinted("white_rough_plaster", "clay", "#80503f", 0.85, 0.95, 1.25)
    tinted("white_rough_plaster", "mortar", "#9c9184", 0.8, 0.95, 1.8)
    tinted("coated_pine", "lollywood", "#c2ab8a", 0.88, 1.0, 0.7)
    tinted("knitted_fleece", "bluewool", "#4f7288", 1.0, 0.95, 1.1)
    tinted("floral_jacquard", "rosepaper", "#c9b08c", 0.35, 1.05, 1.0)
    tinted("white_oak_veneer", "shelfwood", "#9c7a58", 0.85, 0.95, 1.2)
    tinted("green_metal_rust", "tealiron", "#1c3f49", 0.75, 1.0, 0.8)
    tinted("sapele_veneer", "mahogany", "#3b2415", 0.8, 1.0, 1.1)
    tinted("american_walnut_veneer", "doorwood", "#7d5438", 0.5, 1.0, 1.1)
    tinted("velour_velvet", "seavelvet", "#0d3a47", 1.0, 1.0)
    tinted("poly_wool_herringbone", "blanket", "#c9541f", 1.0, 0.8)
    tinted("poly_wool_herringbone", "greywool", "#7d848c", 1.0, 0.9)
    tinted("leather_white", "whitepad", "#dcd8cf", 0.9, 0.95)
    tinted("weathered_planks", "deckwood", "#857668", 0.75, 1.15, 1.15, brightest=90)
    tinted("japanese_camphor_bark", "polewood", "#85735f", 0.8, 0.85, 1.35, brightest=93)
    tinted("forest_leaves_02", "junglefloor", "#4a4a2c", 0.7, 0.55)
    tinted("bark_brown_02", "mossbark", "#6f7560", 0.35, 0.95, 1.1)
    tinted("reed_roof_04", "reed", "#a98c5c", 0.7, 1.0, 1.05)
    tinted("rough_linen", "canvas", "#a8926a", 0.8, 0.9, 0.9)
    tinted("rough_linen", "linen", "#e6e1d6", 0.8, 0.95, 0.7)
    tinted("white_plaster_02", "limewash", "#ebe6dc", 0.75, 1.0, 0.55)
    tinted("white_planks_clean", "seafloor", "#d6c8b2", 0.7, 1.0, 1.1)
    tinted("white_oak_veneer", "seapaint", "#70acb4", 1.0, 1.2, 1.5)
    tinted("white_oak_veneer", "paleoak", "#cfb998", 0.6, 1.0, 1.0)
    tinted("oak_veneer_01", "honeywood", "#bd9060", 0.35, 1.0, 1.1)
    tinted("weathered_planks", "silverdeck", "#b9ab98", 0.6, 1.0, 0.9, brightest=92)
    tinted("cotton_jersey", "whitecotton", "#efebe3", 0.9, 1.0, 0.8)
    tinted("sand_01", "coralsand", "#e6d8bd", 0.55, 1.0, 0.62)
    tinted("coral_fort_wall_01", "coralwall", "#d8cfbd", 0.5, 1.0, 0.9)
