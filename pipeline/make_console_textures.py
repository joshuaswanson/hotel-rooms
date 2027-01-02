"""Everything printed, engraved or lit on the flight deck of the space suite."""

import math

import numpy as np
from console_plan import AMBER, CONTROLS, DIAL_GRID, DIALS, DISPLAY, GREEN, KEY_GRID, LEGENDS, OFF, PANELS, READOUT_GRID, READOUTS, RED, TALL, WARNINGS, WHITE
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

from make_textures import OUT, SANS, SANS_ROUND, tiling_noise

SHARP = 3.6
INK = (226, 229, 226)
GLOW = {GREEN: (92, 255, 150), AMBER: (255, 176, 62), WHITE: (226, 238, 255), RED: (255, 70, 50), OFF: (74, 80, 86)}
NARROW = "/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf"


def font(size, path=NARROW):
    return ImageFont.truetype(path, max(int(size), 4))


def lettered(name):
    """One panel, painted grey and engraved, at twice its final size."""
    _, wide, title = PANELS[name]
    scale = SHARP * 2
    size = (int(wide * scale), int(TALL * scale))
    marks = Image.new("L", size, 0)
    pen = ImageDraw.Draw(marks)
    at = lambda x, y: ((x + wide / 2) * scale, (TALL / 2 - y) * scale)

    def text(x, y, words, tall, path=NARROW, anchor="mm"):
        pen.text(at(x, y), words, font=font(tall * 1.7 * scale, path), fill=255, anchor=anchor)

    def line(points, thick=0.55):
        pen.line([at(*p) for p in points], fill=255, width=int(thick * scale))

    def arc(x, y, radius, start, end, thick=0.55):
        (a, b), (c, d) = at(x - radius, y + radius), at(x + radius, y - radius)
        pen.arc((a, b, c, d), start, end, fill=255, width=int(thick * scale))

    def bracket(x0, x1, y, words, drop=7):
        half = pen.textlength(words, font=font(4.6 * 1.7 * scale)) / scale / 2 + 5
        middle = (x0 + x1) / 2
        line([(x0, y - drop), (x0, y), (middle - half, y)]), line([(middle + half, y), (x1, y), (x1, y - drop)])
        text(middle, y, words, 4.6)

    if title:
        text(0, 252, title, 7.2)
        half = pen.textlength(title, font=font(7.2 * 1.7 * scale)) / scale / 2 + 9
        line([(-wide / 2 + 26, 252), (-half, 252)], 0.8), line([(half, 252), (wide / 2 - 26, 252)], 0.8)
    for item in CONTROLS[name]:
        x, y, label = item["x"], item["y"], item["label"]
        kind = item["kind"]
        if kind in ("gauge", "ball"):
            text(x, y - item["size"] - 10, label, 4.6)
        elif kind == "display":
            text(x, y + item["tall"] / 2 + 12, label, 4.6)
        elif kind == "toggle":
            text(x, y + 23, label, 4.1), text(x, y - 21, "OFF", 3.4)
        elif kind == "knob":
            reach = item["size"] + 6
            for k in range(11):
                turn = math.radians(-135 + 27 * k)
                line([(x + reach * math.sin(turn), y + reach * math.cos(turn)), (x + (reach + (5 if k % 5 == 0 else 3)) * math.sin(turn), y + (reach + (5 if k % 5 == 0 else 3)) * math.cos(turn))])
            text(x, y - reach - 8, label, 4.6)
            text(x - reach - 3, y - reach + 1, "MIN", 3.2), text(x + reach + 3, y - reach + 1, "MAX", 3.2)
        elif kind == "selector":
            for k, mark in enumerate(("OFF", "1", "2", "3", "AUTO")):
                turn = math.radians(-100 + 50 * k)
                line([(x + 21 * math.sin(turn), y + 21 * math.cos(turn)), (x + 25 * math.sin(turn), y + 25 * math.cos(turn))])
                text(x + 31 * math.sin(turn), y + 30 * math.cos(turn), mark, 3.3)
            text(x, y - 27, label, 4.3)
        elif kind == "guard":
            text(x, y + 33, label, 4.3)
        elif kind == "led":
            text(x + 9, y, label, 3.8, anchor="lm")
        elif kind == "breaker":
            text(x, y + 20, label, 3.7), text(x, y - 15, f"{item['amps']:g}", 3.6)
        elif kind == "slider":
            long = item["long"]
            for k in range(11):
                high = y - long / 2 + 10 + (long - 20) * k / 10
                line([(x + 8, high), (x + (14 if k % 5 == 0 else 11), high)], 0.45)
            text(x, y + long / 2 + 9, label, 4.1)
    if name == "air":
        bracket(-196, 196, 32, "CIRCULATION")
    if name == "voice":
        bracket(-196, 196, 110, "LINK"), bracket(8, 204, -20, "LEVELS", 4)
    if name == "power":
        bracket(-196, 196, 240 - 6, "CIRCUIT BREAKERS", 4), bracket(-196, 196, 48, "DISTRIBUTION")
    if name == "attitude":
        bracket(-196, 196, -2, "CONTROL", 5), bracket(-196, 196, -112, "RCS", 5)
    return marks.resize((size[0] // 2, size[1] // 2), Image.LANCZOS)


def panel(name, seed):
    _, wide, _ = PANELS[name]
    ink = np.asarray(lettered(name), float) / 255
    h, w = ink.shape
    rng = np.random.default_rng(seed)
    big = lambda falloff, k: ndimage.zoom(tiling_noise(512, falloff, seed * 7 + k), (h / 512, w / 512), order=1)[:h, :w]
    paint = 0.215 + 0.006 * big(1.6, 1) + 0.006 * rng.standard_normal((h, w))
    scratches = Image.new("L", (w, h), 0)
    pen = ImageDraw.Draw(scratches)
    for _ in range(46):
        x, y, turn, long = rng.uniform(0, w), rng.uniform(0, h), rng.normal(0.2, 0.7), rng.exponential(60) + 12
        pen.line((x, y, x + long * math.cos(turn), y + long * math.sin(turn)), fill=int(rng.uniform(25, 110)), width=1)
    worn = np.asarray(scratches.filter(ImageFilter.GaussianBlur(0.6)), float) / 255
    rubbed = np.zeros((h, w))
    for item in CONTROLS[name]:
        if item["kind"] in ("toggle", "knob", "selector", "guard", "slider"):
            x, y = (item["x"] + wide / 2) * SHARP, (TALL / 2 - item["y"]) * SHARP
            v, u = np.mgrid[0:h, 0:w]
            rubbed += np.exp(-(((u - x) / 62) ** 2 + ((v - y) / 74) ** 2)) * rng.uniform(0.3, 1)
    paint = paint * (1 + 0.16 * np.clip(rubbed, 0, 1)) + 0.10 * worn
    chipped = np.clip(1 - 0.5 * np.clip(big(0.9, 2) - 1.5, 0, 1), 0, 1)
    colour = paint[..., None] * np.array([0.96, 1.0, 1.04]) * (1 - ink[..., None]) + (ink * chipped)[..., None] * np.array(INK) / 255 * 0.86
    edge = np.minimum.reduce([np.arange(w)[None].repeat(h, 0), np.arange(w)[::-1][None].repeat(h, 0), np.arange(h)[:, None].repeat(w, 1), np.arange(h)[::-1][:, None].repeat(w, 1)]) / SHARP
    if name == "gravity":
        x0, x1 = [(DISPLAY["x"] + s * (DISPLAY["wide"] / 2 + 15) + wide / 2) * SHARP for s in (-1, 1)]
        y0, y1 = [(TALL / 2 - DISPLAY["y"] + s * (DISPLAY["tall"] / 2 + 15)) * SHARP for s in (-1, 1)]
        v, u = np.mgrid[0:h, 0:w]
        inside = (u > x0) & (u < x1) & (v > y0) & (v < y1)
        stripe = ((u + v) / SHARP % 34) < 17
        wear = np.clip(0.82 + 0.05 * big(1.2, 5), 0, 1)
        colour[inside & stripe] = (np.array([0.86, 0.50, 0.03]) * wear[..., None])[inside & stripe]
        colour[inside & ~stripe] = 0.035
    colour *= np.clip(0.75 + edge[..., None] / 5, 0, 1)
    Image.fromarray((np.clip(colour, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save(OUT / f"console_{name}.png")


def lit_text(pen, box, words, colour, tall, path=NARROW):
    x0, y0, x1, y1 = box
    pen.multiline_text(((x0 + x1) / 2, (y0 + y1) / 2), words, font=font(tall, path), fill=colour, anchor="mm", align="center", spacing=tall * 0.12)


def keys():
    across, down = KEY_GRID
    w, h = 256, 176
    sheet = Image.new("RGB", (across * w, down * h), (20, 22, 24))
    pen = ImageDraw.Draw(sheet)
    for index, (name, k) in enumerate(LEGENDS):
        item = CONTROLS[name][k]
        x, y = index % across * w, index // across * h
        lit, colour = item["lit"], GLOW[item["lit"]]
        ground = tuple(int(c * (0.30 if lit in (GREEN, AMBER) else 0.07)) for c in colour) if lit != OFF else (17, 19, 21)
        pen.rectangle((x, y, x + w, y + h), fill=ground)
        single = len(item["legend"]) == 1
        if single:
            stamp = Image.new("RGB", (176, 176), ground)
            lit_text(ImageDraw.Draw(stamp), (0, 0, 176, 176), item["legend"], colour, 120)
            sheet.paste(stamp.resize((w, h)), (x, y))
        else:
            lit_text(pen, (x, y, x + w, y + h), item["legend"], colour, 52)
    sheet.save(OUT / "console_keys.png")


def readouts():
    across, down = READOUT_GRID
    w, h = 768, 220
    sheet = Image.new("RGB", (across * w, down * h), (3, 6, 7))
    pen = ImageDraw.Draw(sheet)
    for index, (name, k) in enumerate(READOUTS):
        item = CONTROLS[name][k]
        x, y = index % across * w, index // across * h
        tall = item["tall"] / item["wide"]
        tile = Image.new("RGB", (w, int(w * tall)), (3, 7, 8))
        on = ImageDraw.Draw(tile)
        digits = font(w * tall * 0.82, "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf")
        on.text((w / 2, w * tall / 2), item["text"], font=digits, fill=(255, 138, 30) if name == "voice" else (122, 236, 255), anchor="mm")
        glow = tile.filter(ImageFilter.GaussianBlur(9))
        both = np.clip(np.asarray(tile, float) + 0.7 * np.asarray(glow, float), 0, 255)
        both[::4] *= 0.8
        sheet.paste(Image.fromarray(both.astype(np.uint8)).resize((w, h)), (x, y))
    sheet.save(OUT / "console_readouts.png")


def dials(size=512):
    across, down = DIAL_GRID
    sheet = Image.new("RGB", (across * size, down * size))
    for index, (name, k) in enumerate(DIALS):
        item = CONTROLS[name][k]
        big = Image.new("RGB", (2 * size, 2 * size), (13, 14, 15))
        pen = ImageDraw.Draw(big)
        middle = size
        reach = size * 0.90
        spot = lambda share, r: (middle + r * math.sin(math.radians(-135 + 270 * share)), middle - r * math.cos(math.radians(-135 + 270 * share)))
        signed = item["label"].endswith("RATE")
        for a, b, colour in ((0.0, 0.12, (206, 44, 26)), (0.12, 0.25, (226, 160, 30)), (0.25, 0.8, (66, 176, 88)), (0.8, 0.9, (226, 160, 30)), (0.9, 1.0, (206, 44, 26))) if not signed else ((0.4, 0.6, (66, 176, 88)),):
            pen.arc((middle - reach, middle - reach, middle + reach, middle + reach), 135 + 270 * a, 135 + 270 * b, fill=colour, width=22)
        for step in range(51):
            share, major, half = step / 50, step % 10 == 0, step % 5 == 0
            pen.line((*spot(share, reach - 26), *spot(share, reach - (94 if major else 70 if half else 52))), fill=INK, width=11 if major else 6)
            if major:
                value = item["top"] * (2 * share - 1 if signed else share)
                pen.text(spot(share, reach - 158), f"{value:g}", font=font(84), fill=INK, anchor="mm")
        pen.text((middle, middle + size * 0.42), item["unit"], font=font(78), fill=INK, anchor="mm")
        sheet.paste(big.resize((size, size), Image.LANCZOS), (index % across * size, index // across * size))
    sheet.save(OUT / "console_dials.png")


def ball(w=1536, h=768):
    """An attitude ball: light above the horizon, dark below, with its lines of pitch and heading."""
    sheet = Image.new("RGB", (w, h), (16, 17, 19))
    pen = ImageDraw.Draw(sheet)
    pen.rectangle((0, 0, w, h // 2), fill=(206, 208, 204))
    for k in range(-8, 9):
        y = h / 2 - k * 10 / 180 * h
        ink = (24, 25, 27) if k > 0 else (214, 216, 212)
        pen.line((0, y, w, y), fill=ink, width=3 if k % 3 else 5)
        for m in range(12):
            if k and k % 3 == 0:
                pen.text((m * w / 12 + w / 24, y), str(abs(k) * 10), font=font(26), fill=ink, anchor="mm", stroke_width=5, stroke_fill=(206, 208, 204) if k > 0 else (16, 17, 19))
    for m in range(36):
        x = m / 36 * w
        pen.line((x, h * 0.06, x, h / 2), fill=(24, 25, 27), width=4 if m % 3 == 0 else 2), pen.line((x, h / 2, x, h * 0.94), fill=(214, 216, 212), width=4 if m % 3 == 0 else 2)
    pen.rectangle((0, h / 2 - 5, w, h / 2 + 5), fill=(214, 96, 24))
    for end in (0, h):
        pen.rectangle((0, end - 34, w, end + 34), fill=(176, 30, 20))
    sheet.save(OUT / "console_ball.png")


def warnings():
    w, h = 300, 128
    for side, tiles in enumerate(WARNINGS):
        sheet = Image.new("RGB", (5 * w, 2 * h), (4, 4, 5))
        pen = ImageDraw.Draw(sheet)
        for k, (words, lit) in enumerate(tiles):
            x, y = k % 5 * w, k // 5 * h
            on = lit != OFF
            pen.rounded_rectangle((x + 8, y + 8, x + w - 8, y + h - 8), 9, fill=tuple(int(c * 0.85) for c in GLOW[lit]) if on else (23, 25, 28))
            lit_text(pen, (x, y, x + w, y + h), words, (6, 12, 8) if on else (78, 84, 90), 47)
        sheet.save(OUT / f"console_warnings{side}.png")
    sign = Image.new("RGB", (1400, 168), (5, 7, 10))
    pen = ImageDraw.Draw(sign)
    face = font(150, SANS_ROUND)
    wide = [pen.textlength(c, font=face) + 34 for c in "GRAVITY"]
    x = 700 - sum(wide) / 2 + 17
    for letter, step in zip("GRAVITY", wide):
        pen.text((x, 86), letter, font=face, fill=(228, 240, 255), anchor="lm")
        x += step
    sign.save(OUT / "console_sign.png")


if __name__ == "__main__":
    for seed, name in enumerate(PANELS):
        panel(name, seed + 1)
    keys(), readouts(), dials(), ball(), warnings()
