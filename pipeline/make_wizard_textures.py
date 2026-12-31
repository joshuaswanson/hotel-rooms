# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Everything written, painted or tooled in the wizard's tower: spines, pages, tapestry, rug, rune circle, stone and bedding."""

import math
import random
import shutil
from pathlib import Path

import numpy as np
from make_textures import OUT, SCANS, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

FONTS = Path("/System/Library/Fonts/Supplemental")
CHANCERY, LUMINARI = (str(FONTS / name) for name in ("Apple Chancery.ttf", "Luminari.ttf"))
RUNIC = "/System/Library/Fonts/Apple Symbols.ttf"
PUBLIC = Path(__file__).resolve().parent.parent / "public" / "wizard"
RUNES = [chr(c) for c in range(0x16A0, 0x16EA)]
COLUMNS, ROWS = 12, 4
LEATHERS = ("#5b1f1a", "#6b3a1e", "#22352a", "#1f2b45", "#3a2440", "#7a5a34", "#2b2320", "#46201c", "#4d4a2c", "#1d3a3f", "#8a7350", "#5a2f2f")
TITLES = "Draconis|Umbrae|Astra|Herbarium|Lunae|Ignis|Somnia|Arcanum|Venena|Aqua Vitae|Ventus|Codex|Bestiary|Runes|Elixirs|Tides|Hexes|Omens|Alchymia|Umbra II|Familiars|Glamour|Wards|Portals".split("|")


def star(pen, x, y, r, fill, points=8, inner=0.32):
    pen.polygon([(x + r * (1 if k % 2 == 0 else inner) * math.sin(k * math.pi / points), y - r * (1 if k % 2 == 0 else inner) * math.cos(k * math.pi / points)) for k in range(2 * points)], fill=fill)


def spines():
    """A sheet of old leather spines with raised bands and gold tooling."""
    rng, size = random.Random(5), 2048
    wide, tall = size // COLUMNS, size // ROWS
    colour = np.zeros((size, size, 3))
    gold, relief = Image.new("L", (size, size), 0), np.zeros((size, size))
    pen = ImageDraw.Draw(gold)
    grain, wear = tiling_noise(size, 0.9, 3), tiling_noise(size, 1.6, 4)
    for row in range(ROWS):
        for column in range(COLUMNS):
            k = row * COLUMNS + column
            x0, y0 = column * wide, row * tall
            colour[y0 : y0 + tall, x0 : x0 + wide] = rgb(LEATHERS[(k * 7 + row) % len(LEATHERS)]) * rng.uniform(0.75, 1.2)
            bands = rng.choice(((0.12, 0.34, 0.66, 0.88), (0.1, 0.28, 0.5, 0.72, 0.9), (0.2, 0.8), (0.14, 0.86, 0.6)))
            ys = np.arange(tall) / tall
            relief[y0 : y0 + tall, x0 : x0 + wide] += sum(np.exp(-(((ys - b) / 0.012) ** 2)) for b in bands)[:, None] * 2.2
            for b in bands:
                for d in (-0.024, 0.024):
                    pen.rectangle([x0, y0 + (b + d) * tall - 2, x0 + wide, y0 + (b + d) * tall + 1], fill=230)
            ordered = sorted((0.03, *bands, 0.97))
            gaps = sorted(zip(ordered, ordered[1:]), key=lambda g: g[0] - g[1])
            a, b = gaps[0]
            face = ImageFont.truetype(rng.choice((LUMINARI, CHANCERY)), rng.choice((58, 66, 74)))
            title = rng.choice(TITLES)
            label = Image.new("L", (int((b - a) * tall), wide), 0)
            text = ImageDraw.Draw(label)
            while text.textlength(title, font=face) > label.width - 40:
                face = face.font_variant(size=face.size - 4)
            text.text((label.width / 2, wide / 2), title, font=face, fill=240, anchor="mm")
            gold.paste(label.rotate(90, expand=True), (x0, int(y0 + a * tall)))
            for a, b in gaps[1:]:
                if b - a > 0.1:
                    middle = (x0 + wide / 2, y0 + (a + b) / 2 * tall)
                    kind = rng.randrange(4)
                    if kind == 0:
                        star(pen, *middle, 34, 235)
                    elif kind == 1:
                        pen.ellipse([middle[0] - 26, middle[1] - 26, middle[0] + 26, middle[1] + 26], outline=235, width=5), star(pen, *middle, 18, 235, 4)
                    elif kind == 2:
                        pen.text(middle, rng.choice(RUNES), font=ImageFont.truetype(RUNIC, 70), fill=235, anchor="mm")
    gilt = np.asarray(gold, float) / 255 * np.clip(0.95 - 0.35 * np.clip(wear, 0, 2), 0.15, 1)
    colour *= (1 + 0.10 * grain + 0.10 * wear)[..., None]
    scuffed = np.clip(wear - 1.2, 0, 1)[..., None]
    colour = colour * (1 - 0.3 * scuffed) + rgb("#8a6a48") * 0.3 * scuffed
    colour = colour * (1 - gilt[..., None]) + rgb("#d9a441") * gilt[..., None]
    save("wizardspines_diff.jpg", colour)
    save("wizardspines_rough.jpg", np.repeat((0.62 + 0.08 * grain - 0.32 * gilt)[..., None], 3, 2))
    save_normal("wizardspines_nor.jpg", ndimage.gaussian_filter(relief, 1) * 6 + 0.35 * grain - gilt * 1.2, 0.5)


def parchment(wide, high, seed):
    size = max(wide, high)
    blotch, fibre = tiling_noise(size, 1.7, seed)[:high, :wide], tiling_noise(size, 0.7, seed + 1)[:high, :wide]
    y, x = np.mgrid[0:high, 0:wide]
    edge = np.minimum.reduce([x, y, wide - 1 - x, high - 1 - y]) / size
    burnt = np.exp(-edge * 26) * (0.8 + 0.25 * blotch)
    sheet = rgb("#d8c090") * (1 + 0.05 * blotch + 0.02 * fibre)[..., None]
    return np.clip(sheet * (1 - 0.55 * np.clip(burnt, 0, 1))[..., None], 0, 1)


def script(pen, box, font, leading, rng, fill="#2c1b10"):
    """Lines of small runes, like a hand that never learnt another alphabet."""
    x0, y0, x1, y1 = box
    y = y0
    while y < y1:
        x, stop = x0, x1 - (rng.random() < 0.18) * rng.uniform(0.2, 0.6) * (x1 - x0)
        while x < stop:
            word = "".join(rng.choice(RUNES) for _ in range(rng.randint(2, 6)))
            pen.text((x, y + rng.uniform(-1.5, 1.5)), word, font=font, fill=fill)
            x += pen.textlength(word, font=font) + 12
        y += leading


def circle_diagram(pen, x, y, r, ink, width=3):
    for s in (1, 0.93, 0.62, 0.3):
        pen.ellipse([x - r * s, y - r * s, x + r * s, y + r * s], outline=ink, width=width)
    for start in (0, math.pi / 7):
        corners = [(x + 0.62 * r * math.sin(start + k * 3 * math.tau / 7), y - 0.62 * r * math.cos(start + k * 3 * math.tau / 7)) for k in range(8)]
        pen.line(corners, fill=ink, width=width)
    star(pen, x, y, r * 0.24, ink, 8)


def pages():
    """The grimoire: a dragon anatomy on one side, a summoning circle on the other; and a loose scroll."""
    rng, small = random.Random(9), ImageFont.truetype(RUNIC, 25)
    ink, red = "#2c1b10", "#7c1f12"
    for name, seed in (("grimoireleft", 21), ("grimoireright", 27), ("spellscroll", 33)):
        sheet = Image.fromarray((parchment(900, 1200, seed) * 255).astype(np.uint8))
        pen = ImageDraw.Draw(sheet)
        pen.text((90, 84), rng.choice(RUNES), font=ImageFont.truetype(RUNIC, 120), fill=red)
        script(pen, (190, 96, 810, 200), small, 40, rng)
        if name == "grimoireleft":
            for r in (170, 160, 118, 60):
                pen.ellipse([450 - r, 410 - r, 450 + r, 410 + r], outline=ink, width=3)
            star(pen, 450, 410, 116, ink, 16, 0.55), star(pen, 450, 410, 52, "#d8c090", 8, 0.5)
            for k in range(24):
                a = k / 24 * math.tau
                pen.line([(450 + 160 * math.sin(a), 410 + 160 * math.cos(a)), (450 + (200 if k % 6 == 0 else 176) * math.sin(a), 410 + (200 if k % 6 == 0 else 176) * math.cos(a))], fill=red, width=4)
            script(pen, (90, 640, 810, 1100), small, 42, rng)
        elif name == "grimoireright":
            circle_diagram(pen, 450, 480, 250, red, 4)
            script(pen, (90, 790, 810, 1100), small, 42, rng)
        else:
            script(pen, (90, 240, 810, 700), small, 42, rng)
            circle_diagram(pen, 450, 900, 150, ink)
        sheet.filter(ImageFilter.GaussianBlur(0.6)).save(OUT / f"{name}.jpg", quality=92)


def tapestry():
    """The world tree in gold thread on moss-green wool."""
    rng, wide, high = random.Random(5), 1024, 1792
    gold = Image.new("L", (wide, high), 0)
    pen = ImageDraw.Draw(gold)
    for inset, width in ((26, 9), (48, 3), (118, 4)):
        pen.rectangle([inset, inset, wide - inset, high - inset], outline=255, width=width)
    face = ImageFont.truetype(RUNIC, 50)
    for k in range(17):
        for y in (83, high - 83):
            pen.text((130 + k * 48, y), rng.choice(RUNES), font=face, fill=220, anchor="mm")
    for k in range(29):
        for x in (83, wide - 83):
            pen.text((x, 145 + k * 54), rng.choice(RUNES), font=face, fill=220, anchor="mm")

    def limb(x, y, heading, long, thick, depth, leafy):
        """A limb that curls as it goes and forks into thinner ones."""
        curl = rng.uniform(-0.5, 0.5)
        for _ in range(8):
            heading += curl / 8
            nx, ny = x + long / 8 * math.sin(heading), y - long / 8 * math.cos(heading)
            pen.line([(x, y), (nx, ny)], fill=255, width=max(2, round(thick)))
            pen.ellipse([nx - thick / 2, ny - thick / 2, nx + thick / 2, ny + thick / 2], fill=255)
            x, y, thick = nx, ny, thick * 0.965
        if depth == 0:
            if leafy:
                for _ in range(4):
                    lx, ly, a = x + rng.uniform(-16, 16), y + rng.uniform(-16, 16), rng.uniform(0, math.tau)
                    tip, side = (math.sin(a) * 15, -math.cos(a) * 15), (math.cos(a) * 5, math.sin(a) * 5)
                    pen.polygon([(lx - tip[0], ly - tip[1]), (lx + side[0], ly + side[1]), (lx + tip[0], ly + tip[1]), (lx - side[0], ly - side[1])], fill=235)
            return
        for turn in (-0.52, 0.48) if depth % 2 else (-0.62, 0.02, 0.6):
            limb(x, y, heading + turn + rng.uniform(-0.14, 0.14), long * 0.76, thick * 0.66, depth - 1, leafy)

    middle, ground = wide / 2, 1120
    limb(middle, ground, 0, 250, 66, 5, True)
    for turn in (2.2, 2.7, 3.14, 3.6, 4.1):
        limb(middle, ground - 14, turn, 130, 34, 3, False)
    pen.line([(170, ground), (854, ground)], fill=200, width=5)
    for x in range(180, 850, 14):
        pen.line([(x, ground), (x + rng.uniform(-7, 7), ground - rng.uniform(10, 30))], fill=190, width=3)
    thread = np.asarray(gold.filter(ImageFilter.GaussianBlur(0.8)), float) / 255
    row, column = np.mgrid[0:high, 0:wide]
    weave = 0.5 + 0.25 * np.sin(column * math.pi / 2) + 0.25 * np.sin(row * math.pi / 2.5)
    fade = tiling_noise(1792, 1.6, 8)[:, :wide]
    cloth = (rgb("#1d3322") * (1 + 0.12 * fade)[..., None]) * (0.72 + 0.4 * weave)[..., None]
    save("treetapestry.jpg", cloth * (1 - thread[..., None]) + rgb("#c79a45") * (0.7 + 0.35 * weave)[..., None] * thread[..., None])


def rug():
    """A round rug, plum and gold, as one square picture."""
    size = 1536
    y, x = np.mgrid[0:size, 0:size] / size * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    base = np.where((r > 0.80)[..., None], rgb("#1c2146"), rgb("#4a1534"))
    base = np.where((r < 0.36)[..., None], rgb("#1c2146"), base)
    line = np.zeros_like(r)
    for ring, width in ((0.965, 0.010), (0.80, 0.008), (0.775, 0.003), (0.36, 0.008), (0.385, 0.003)):
        line = np.maximum(line, np.clip(1.5 - np.abs(r - ring) / width, 0, 1))
    petals = np.abs(r - (0.58 + 0.13 * np.cos(a * 12))) / 0.007
    petals2 = np.abs(r - (0.58 - 0.13 * np.cos(a * 12))) / 0.007
    rays = np.abs(r - (0.20 + 0.10 * np.abs(((a / math.tau * 16) % 1) * 2 - 1))) / 0.008
    dots = np.hypot((r - 0.885) * 14, (((a / math.tau * 48) % 1) - 0.5) * 2.6)
    line = np.maximum.reduce([line, np.clip(1.5 - petals, 0, 1), np.clip(1.5 - petals2, 0, 1), np.clip(1.5 - rays, 0, 1), np.clip(4 - dots * 6, 0, 1)])
    pile, fade = tiling_noise(size, 0.4, 2), tiling_noise(size, 1.7, 6)
    colour = base * (1 - line[..., None]) + rgb("#b98c3e") * line[..., None]
    save("wizardrug_diff.jpg", colour * (1 + 0.13 * pile + 0.10 * fade)[..., None])
    save("wizardrug_rough.jpg", np.full((64, 64, 3), 0.95))
    save_normal("wizardrug_nor.jpg", pile + line * 1.5, 0.35)


def tinted(scan, name, tint, saturation, gain):
    folder = SCANS if (SCANS / f"{scan}_diff.jpg").exists() else OUT
    picture = np.asarray(Image.open(folder / f"{scan}_diff.jpg").convert("RGB"), float) / 255
    grey = picture.mean(-1, keepdims=True)
    save(f"{name}_diff.jpg", (grey + (picture - grey) * saturation) * rgb(tint) * gain)
    for kind in ("nor", "rough"):
        shutil.copy(folder / f"{scan}_{kind}.jpg", OUT / f"{name}_{kind}.jpg")


def rune_circle():
    """The circle cut in the floor: red holds the lines, green the runes, blue the middle star."""
    size = 1536
    layers = [Image.new("L", (size, size), 0) for _ in range(3)]
    lines, runes, middle = (ImageDraw.Draw(layer) for layer in layers)
    c, rng = size / 2, random.Random(17)
    for r, width in ((0.97, 9), (0.93, 4), (0.76, 9), (0.72, 4), (0.36, 7), (0.33, 3)):
        lines.ellipse([c - r * c, c - r * c, c + r * c, c + r * c], outline=255, width=width)
    for start in (0, math.tau / 14):
        middle.line([(c + 0.72 * c * math.sin(start + k * 3 * math.tau / 7), c - 0.72 * c * math.cos(start + k * 3 * math.tau / 7)) for k in range(8)], fill=255 if start == 0 else 120, width=6)
    star(middle, c, c, c * 0.29, 255, 8, 0.42), star(middle, c, c, c * 0.22, 0, 8, 0.42)
    face = ImageFont.truetype(RUNIC, 118)
    for k in range(28):
        glyph = Image.new("L", (190, 190), 0)
        ImageDraw.Draw(glyph).text((95, 95), rng.choice(RUNES), font=face, fill=255, anchor="mm")
        a = k / 28 * math.tau
        turned = glyph.rotate(-math.degrees(a), resample=Image.BICUBIC)
        layers[1].paste(255, (int(c + 0.845 * c * math.sin(a) - 95), int(c - 0.845 * c * math.cos(a) - 95)), turned)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    Image.merge("RGB", layers).resize((1024, 1024), Image.LANCZOS).save(PUBLIC / "circle.webp", quality=90)


if __name__ == "__main__":
    spines(), pages(), tapestry(), rug(), rune_circle()
    tinted("rustic_stone_wall", "towerstone", "#c9c2bc", 0.45, 0.98)
    tinted("seaworn_stone_tiles", "towerflags", "#a89f98", 0.5, 0.75)
    tinted("dark_wood", "towerwood", "#d2b896", 0.40, 0.85)
    tinted("wood_table_001", "toweroak", "#f6d6ae", 0.40, 1.35)
    tinted("old_planks_02", "roofboards", "#e0c4a4", 0.7, 0.8)
    tinted("velour_velvet", "forestvelvet", "#6fc487", 0.15, 1.15)
    tinted("poly_wool_herringbone", "bedwool", "#e0604c", 0.3, 1.25)
    tinted("rough_linen", "bedlinen", "#ffeccb", 0.1, 1.25)
    tinted("whitefur", "shaggyfur", "#8c7660", 0.5, 0.95)
    tinted("velour_velvet", "plumvelvet", "#7a5aa8", 0.34, 0.8)
