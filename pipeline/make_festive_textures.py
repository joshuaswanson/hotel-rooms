"""Generate the cabin's textiles, wrapping papers, cards and baking."""

# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///

import math

import numpy as np
from make_textures import OUT, RNG, SCANS, SERIF, SERIF_ITALIC, aged_paper, blend, rgb, save, save_normal, tiling_noise, tinted
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

SCRIPT = "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc"
CREAM, RED, GREEN, GOLD = "#efe6d2", "#8f1a1c", "#1f4a2c", "#b98a3a"


def scan(name: str, size: int) -> np.ndarray:
    grey = np.asarray(Image.open(SCANS / f"{name}_diff.jpg").convert("L").resize((size, size))).astype(float)
    return grey / grey.mean()


def tartan() -> None:
    """Woven sett: warp and weft carry the same stripes and alternate thread by thread."""
    size = 1024
    stripes = [("#8c1518", 150), ("#14301f", 46), ("#8c1518", 22), ("#14301f", 46), ("#8c1518", 150), ("#10131c", 60), ("#d8b860", 8), ("#10131c", 60)]
    total = sum(width for _, width in stripes)
    line = np.concatenate([np.tile(rgb(colour), (round(width / total * size), 1)) for colour, width in stripes])
    line = np.resize(line, (size, 3))
    y, x = np.mgrid[0:size, 0:size]
    over = ((x + y) // 4 % 2)[..., None]
    colour = line[None] * over + line[:, None] * (1 - over)
    twill = np.sin((x + y) * math.pi / 4)
    fuzz = tiling_noise(size, 0.3, 51, 60)
    save("tartan_diff.jpg", colour * (1 + 0.1 * twill + 0.09 * fuzz)[..., None])
    save_normal("tartan_nor.jpg", twill + 0.5 * fuzz, 0.35)
    save("tartan_rough.jpg", np.full((64, 64, 3), 0.95))


SNOWFLAKE = ["....#....", ".#..#..#.", "..#.#.#..", "...###...", "#########", "...###...", "..#.#.#..", ".#..#..#.", "....#...."]
TREE = ["....#....", "...###...", "..#####..", "...###...", "..#####..", ".#######.", "..#####..", "#########", "....#...."]
DEER = ["#.#......", ".##......", "..#......", ".###.....", "..######.", "..#######", "..#...#..", "..#...#..", "..#...#.."]


def knitted(name: str, chart: np.ndarray, palette: list[str], repeat: int = 1) -> None:
    """Every cell of the chart becomes a V-shaped stocking stitch."""
    chart = np.tile(chart, (repeat, repeat))
    rows, columns = chart.shape
    cell = 2048 // columns
    y, x = np.mgrid[0 : rows * cell, 0 : columns * cell]
    u = (x % cell) / cell
    arm = np.abs(u - 0.5) * 2
    lifted = y + arm * cell * 0.62
    row = (lifted // cell).astype(int) % rows
    v = (lifted % cell) / cell
    yarn = np.clip(1 - np.abs(arm - 0.5) * 2.05, 0, 1) ** 0.5
    round_ = yarn * (0.7 + 0.3 * np.sin(v * math.pi))
    twist = np.sin((u * 5 * np.sign(u - 0.5) + v * 2.4) * math.tau)
    fuzz = np.random.default_rng(5).normal(size=y.shape)
    fuzz = ndimage.gaussian_filter(fuzz, 1.2, mode="wrap") * 3
    colours = np.array([rgb(colour) for colour in palette])[chart[row, x // cell]]
    save(f"{name}_diff.jpg", colours * (0.35 + 0.65 * round_ + 0.07 * twist * yarn + 0.05 * fuzz)[..., None])
    save_normal(f"{name}_nor.jpg", round_ * 6 + 0.5 * twist * yarn + 0.4 * fuzz, 0.7)
    save(f"{name}_rough.jpg", np.full((64, 64, 3), 0.96))


def stamp(chart: np.ndarray, motif: list[str], top: int, left: int, colour: int) -> None:
    for j, line in enumerate(motif):
        for i, mark in enumerate(line):
            if mark == "#":
                chart[(top + j) % chart.shape[0], (left + i) % chart.shape[1]] = colour


def nordic() -> None:
    chart = np.zeros((48, 48), int)
    chart[[0, 13, 14, 27, 33, 46]] = 1
    chart[1::2, ::2][[0, 6], :] = 1
    for k in range(4):
        stamp(chart, SNOWFLAKE, 3, 2 + 12 * k, 1)
        stamp(chart, DEER if k % 2 else TREE, 17, 2 + 12 * k, 1)
    for i in range(48):
        for j in range(4):
            if (i + j) % 8 < 2 or (i - j) % 8 < 2:
                chart[29 + j - (j > 3), i] = 1
    for k in range(6):
        stamp(chart, ["..#..", ".###.", "#####", ".###.", "..#.."], 38, 1 + 8 * k, 1)
    knitted("nordicred", chart, [RED, CREAM])
    knitted("nordicgreen", chart, [GREEN, CREAM])
    plain = np.zeros((40, 40), int)
    knitted("creamknit", plain, [CREAM])


def star(d, x, y, r, colour, points=5, inner=0.42, turn=0.0):
    d.polygon([(x + (r if k % 2 == 0 else r * inner) * math.sin(turn + k * math.pi / points), y - (r if k % 2 == 0 else r * inner) * math.cos(turn + k * math.pi / points)) for k in range(points * 2)], fill=colour)


def flake(d, x, y, r, colour, width, turn=0.0):
    for k in range(6):
        t = turn + k * math.pi / 3
        tip = (x + r * math.cos(t), y + r * math.sin(t))
        d.line([(x, y), tip], fill=colour, width=width)
        for along, reach in ((0.45, 0.32), (0.7, 0.24)):
            root = (x + r * along * math.cos(t), y + r * along * math.sin(t))
            for side in (-1, 1):
                d.line([root, (root[0] + r * reach * math.cos(t + side), root[1] + r * reach * math.sin(t + side))], fill=colour, width=width)


def fir(d, x, y, r, colour):
    for k in range(3):
        top, wide = y - r + k * r * 0.5, r * (0.42 + 0.2 * k)
        d.polygon([(x, top), (x - wide, top + r * 0.75), (x + wide, top + r * 0.75)], fill=colour)
    d.rectangle([x - r * 0.1, y + r * 0.7, x + r * 0.1, y + r], fill=colour)


def holly(d, x, y, r, turn):
    for side in (-1, 1):
        points = []
        for k in range(25):
            t = k / 24 * math.tau
            reach = r * (1 + 0.13 * math.cos(7 * t))
            a, b = reach * math.cos(t), reach * 0.42 * math.sin(t)
            angle = turn + side * 0.55 + (0 if side > 0 else math.pi)
            points.append((x + (a + r) * math.cos(angle) - b * math.sin(angle), y + (a + r) * math.sin(angle) + b * math.cos(angle)))
        d.polygon(points, fill="#24552f")
    for k in range(3):
        t = turn + k * 2.1
        d.ellipse([x + r * 0.3 * math.cos(t) - r * 0.26, y + r * 0.3 * math.sin(t) - r * 0.26, x + r * 0.3 * math.cos(t) + r * 0.26, y + r * 0.3 * math.sin(t) + r * 0.26], fill="#a81c1f")


def papers() -> None:
    size = 1024

    def paper(name, ground, draw, rough=0.42):
        canvas = Image.new("RGB", (size * 2, size * 2), ground)
        draw(ImageDraw.Draw(canvas), size * 2)
        colour = np.asarray(canvas.resize((size, size), Image.LANCZOS)).astype(float) / 255
        crease = tiling_noise(size, 1.8, len(name))
        save(f"{name}_diff.jpg", colour * (1 + 0.02 * tiling_noise(size, 0.4, 3, 50))[..., None])
        save_normal(f"{name}_nor.jpg", crease, 0.8)
        save(f"{name}_rough.jpg", np.full((64, 64, 3), rough))

    def scatter(draw, count):
        def drawing(d, s):
            cell = s / count
            for j in range(-1, count + 1):
                for i in range(-1, count + 1):
                    draw(d, (i + 0.5 + 0.5 * (j % 2)) * cell, (j + 0.5) * cell, cell, (i % count) + (j % count) * count)
        return drawing

    paper("wrapflake", RED, scatter(lambda d, x, y, c, k: flake(d, x, y, c * (0.4 if k % 2 else 0.24), CREAM, round(c * 0.035), k), 4))
    paper("wrapfir", CREAM, scatter(lambda d, x, y, c, k: fir(d, x, y, c * 0.36, GREEN if k % 3 else RED), 4))
    paper("wrapstar", "#132a45", scatter(lambda d, x, y, c, k: star(d, x, y, c * (0.3 if k % 3 == 0 else 0.13), "#d9b565", turn=k), 6), 0.35)
    paper("wrapholly", "#ddd0b2", scatter(lambda d, x, y, c, k: holly(d, x, y, c * 0.24, k * 1.3), 4))
    paper("wrapkraft", "#a07a50", scatter(lambda d, x, y, c, k: flake(d, x, y, c * 0.28, "#f3ead8", round(c * 0.05), k), 5), 0.85)

    def stripes(d, s):
        for k in range(-8, 16):
            d.polygon([(k * s / 8, 0), ((k + 0.5) * s / 8, 0), ((k + 0.5) * s / 8 + s, s), (k * s / 8 + s, s)], fill=RED)

    paper("candystripe", "#f2ece0", stripes, 0.22)
    paper("wrapgreen", GREEN, scatter(lambda d, x, y, c, k: d.ellipse([x - c * 0.12, y - c * 0.12, x + c * 0.12, y + c * 0.12], fill="#d9b565"), 8))


def quilt() -> None:
    """Eight-pointed stars pieced from printed cotton, quilted in the ditch."""
    size, blocks = 2048, 4
    cell = size // blocks
    y, x = np.mgrid[0:size, 0:size]
    bx, by = x // cell, y // cell
    u, v = (x % cell) / cell * 4, (y % cell) / cell * 4
    iu, iv = u.astype(int), v.astype(int)
    fu, fv = u - iu, v - iv
    centre = np.isin(iu, (1, 2)) & np.isin(iv, (1, 2))
    edge_across, edge_down = np.isin(iu, (1, 2)) & ~np.isin(iv, (1, 2)), ~np.isin(iu, (1, 2)) & np.isin(iv, (1, 2))
    towards_u = np.where(iu == 1, 1 - fu, fu)
    towards_v = np.where(iv == 1, 1 - fv, fv)
    out_v, out_u = np.where(iv == 0, fv, 1 - fv), np.where(iu == 0, fu, 1 - fu)
    points = (edge_across & (towards_u > 1 - out_v)) | (edge_down & (towards_v > 1 - out_u))
    red_block = (bx + by) % 2 == 0
    cotton, print_ = scan("cotton_jersey", size), scan("floral_jacquard", size)
    checked = scan("gingham_check", size)
    colour = rgb(CREAM) * (0.8 + 0.2 * print_)[..., None]
    main = np.where(red_block[..., None], rgb("#931f21"), rgb("#24502f"))
    colour = np.where((points | centre)[..., None], main * (0.55 + 0.45 * print_)[..., None], colour)
    inner = np.hypot(u - 2, v - 2) < 0.62
    colour = np.where(inner[..., None], rgb("#c39a4b") * (0.4 + 0.6 * checked)[..., None], colour)
    border = np.minimum.reduce([x % cell, y % cell, cell - x % cell, cell - y % cell]) < cell * 0.045
    colour = np.where(border[..., None], np.where(red_block[..., None], rgb("#24502f"), rgb("#931f21")) * cotton[..., None], colour)
    seams = np.zeros((size, size))
    for line in (np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv), np.abs(fu - fv) / 1.4, np.abs(fu + fv - 1) / 1.4):
        seams = np.maximum(seams, np.exp(-((line / 0.045) ** 2)))
    pucker = ndimage.gaussian_filter(np.random.default_rng(6).normal(size=(size, size)), 9, mode="wrap")
    pucker /= pucker.std()
    save("starquilt_diff.jpg", colour * (1 - 0.28 * seams)[..., None])
    save_normal("starquilt_nor.jpg", -9 * seams + 1.6 * pucker, 0.6)
    save("starquilt_rough.jpg", np.full((64, 64, 3), 0.94))


def rug() -> None:
    w, h = 1536, 1024
    canvas = Image.new("RGB", (w * 2, h * 2), "#6f1518")
    d = ImageDraw.Draw(canvas)
    s = lambda v: v * 2
    for inset, colour in ((14, CREAM), (24, "#1d3a28"), (92, CREAM), (102, "#6f1518")):
        d.rectangle([s(inset), s(inset), s(w - inset), s(h - inset)], fill=colour)
    for k in range(20):
        x = 58 + (w - 116) * k / 19
        for y in (58, h - 58):
            star(d, s(x), s(y), s(24), CREAM if k % 2 else "#b4423a", 4, 0.4)
    for k in range(1, 13):
        y = 58 + (h - 116) * k / 13
        for x in (58, w - 58):
            star(d, s(x), s(y), s(24), CREAM if k % 2 else "#b4423a", 4, 0.4)
    for j in range(3):
        for i in range(5):
            x, y = 250 + i * (w - 500) / 4, 240 + j * (h - 480) / 2
            star(d, s(x), s(y), s(112), "#1d3a28", 8, 0.55), star(d, s(x), s(y), s(92), CREAM, 8, 0.45), star(d, s(x), s(y), s(44), "#b4423a", 8, 0.5)
    for j in range(2):
        for i in range(4):
            x, y = 250 + (i + 0.5) * (w - 500) / 4, 240 + (j + 0.5) * (h - 480) / 2
            flake(d, s(x), s(y), s(62), "#d8c49a", s(7))
    image = np.asarray(canvas.resize((w, h), Image.LANCZOS)).astype(float) / 255
    knots = ndimage.gaussian_filter(RNG.normal(size=(h, w)), (0.7, 1.3))
    knots /= knots.std()
    save("festiverug_diff.jpg", image * (1 + 0.12 * knots)[..., None] * np.array([0.93, 0.88, 0.8]))
    save_normal("festiverug_nor.jpg", knots, 0.5)
    save("festiverug_rough.jpg", np.full((64, 64, 3), 0.97))


def gingerbread() -> None:
    size = 1024
    crumb, blotch = tiling_noise(size, 0.7, 61, 20), tiling_noise(size, 1.6, 62)
    pits = np.clip(tiling_noise(size, 0.5, 63, 40) - 1.8, 0, 1)
    save("gingerbread_diff.jpg", rgb("#8a4f25") * (1 + 0.07 * crumb + 0.09 * blotch - 0.4 * pits)[..., None])
    save_normal("gingerbread_nor.jpg", crumb - 4 * pits, 0.35)
    save("gingerbread_rough.jpg", np.clip(0.78 + 0.05 * crumb, 0, 1))


def letter() -> None:
    canvas = Image.new("RGB", (1000, 1400), "#f0e6cc")
    d = ImageDraw.Draw(canvas)
    hand = lambda size: ImageFont.truetype(SCRIPT, size)
    lines = ["Dear Santa,", "", "I have been very good", "this year (mostly).", "Please could I have a", "train set that goes round", "and round the tree?", "", "The cookies are for you.", "The carrot is for Rudolph.", "", "Mind the fire!", "", "        Love, me x"]
    for k, line in enumerate(lines):
        d.text((110 + 4 * math.sin(k * 2), 130 + k * 84), line, font=hand(80 if k else 104), fill="#27304a")
    star(d, 850, 170, 60, "#c0392b"), star(d, 790, 1270, 44, "#d9a93a"), fir(d, 870, 1230, 90, "#2d6a3a")
    Image.fromarray((np.clip(aged_paper(canvas, 71), 0, 1) * 255).astype(np.uint8)).save(OUT / "santaletter.jpg", quality=93)


def cards() -> None:
    """Six greetings on one sheet, three across and two down."""
    w, h = 512, 720
    sheet = Image.new("RGB", (w * 3, h * 2))
    greetings = [("#7e1719", "Merry\nChristmas"), ("#ece3cf", None), ("#16324d", "Silent\nNight"), ("#23502f", "Joy"), ("#e6d9bd", None), ("#a32623", "Peace\non Earth")]
    for index, (ground, words) in enumerate(greetings):
        card = Image.new("RGB", (w, h), ground)
        d = ImageDraw.Draw(card)
        d.rectangle([18, 18, w - 18, h - 18], outline="#c9a55a", width=4)
        rng = np.random.default_rng(index)
        if index == 1:
            fir(d, 256, 370, 230, GREEN), star(d, 256, 130, 42, "#c9a55a")
            for k in range(26):
                y = rng.uniform(260, 510)
                x = 256 + rng.uniform(-0.55, 0.55) * (y - 130) * 0.62
                d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=["#b3201f", "#d9b565", "#f3ead8"][k % 3])
        elif index == 4:
            holly(d, 256, 330, 92, -0.2), holly(d, 256, 330, 70, 1.6)
            d.text((256, 580), "Season's Greetings", font=ImageFont.truetype(SERIF_ITALIC, 44), fill="#5c1a1a", anchor="mm")
        else:
            for _ in range(22):
                x, y = rng.uniform(50, w - 50), rng.uniform(40, h - 40)
                flake(d, x, y, rng.uniform(12, 30), "#e9dcc0", 2, rng.uniform(0, 1))
            if index == 2:
                d.polygon([(0, 560), (170, 500), (340, 560), (512, 510), (512, 720), (0, 720)], fill="#dfe6ee")
                star(d, 256, 150, 60, "#f0d590", 4, 0.22), fir(d, 110, 520, 70, "#123524"), fir(d, 410, 530, 90, "#123524")
            d.multiline_text((256, 330), words, font=ImageFont.truetype(SCRIPT, 110), fill="#f0dfb4", anchor="mm", align="center", spacing=20)
        sheet.paste(card, (index % 3 * w, index // 3 * h))
    sheet.save(OUT / "christmascards.jpg", quality=93)


def upright(name: str) -> None:
    """Turn a scan a quarter so its grain climbs the image."""
    for channel in ("diff", "rough"):
        Image.open(OUT / f"{name}_{channel}.jpg").transpose(Image.ROTATE_90).save(OUT / f"{name}_{channel}.jpg", quality=95)
    normal = np.asarray(Image.open(OUT / f"{name}_nor.jpg").convert("RGB").transpose(Image.ROTATE_90)).astype(float) / 255
    save(f"{name}_nor.jpg", np.stack([1 - normal[..., 1], normal[..., 0], normal[..., 2]], -1), 95)


if __name__ == "__main__":
    tartan(), nordic(), papers(), quilt(), rug(), gingerbread(), letter(), cards()
    tinted("stained_pine", "cabinlog", "#947960", 0.75, 1.0, 1.0)
    tinted("coated_pine", "cabinplank", "#a08360", 0.72, 1.0, 1.1)
    tinted("old_wood_floor", "cabinfloor", "#6d5843", 0.6, 1.05, 1.0)
    upright("cabinlog"), upright("cabinplank"), upright("cabinfloor")
    tinted("rock_boulder_dry", "firesoot", "#1d1916", 0.8, 1.0, 1.0)
    tinted("rock_boulder_dry", "hearthgrey", "#857d72", 0.55, 1.0, 1.0)
    tinted("rock_2", "hearthbrown", "#8a7257", 0.5, 1.0, 0.9)
    tinted("rock_boulder_dry", "hearthdark", "#5b544d", 0.6, 1.0, 1.0)
    tinted("velour_velvet", "redvelvet", "#7d1013", 1.0, 1.0)
    tinted("velour_velvet", "greenvelvet", "#1c4a30", 1.0, 1.0)
    tinted("curly_teddy_natural", "teddyfur", "#8a5a30", 0.9, 1.0, 1.0)
    tinted("curly_teddy_natural", "whitefur", "#efe9dd", 0.8, 1.0, 0.9)
    tinted("snow_02", "freshsnow", "#dfe7f0", 0.7, 1.0, 0.8)
