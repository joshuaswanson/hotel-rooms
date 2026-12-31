"""Paper, cloth and stone for the Paris apartment and its street: toile de Jouy, limestone, zinc, lit windows, ironwork, and the card of a gentleman burglar."""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT, FOUND = ROOT / "assets" / "generated", ROOT / "assets" / "france"
FONTS = "/System/Library/Fonts/Supplemental/"
rng = np.random.default_rng(1889)


def save(name, pixels):
    Image.fromarray((np.clip(pixels, 0, 1) * 255).astype(np.uint8)).save(OUT / name, quality=93)


def cloud(shape, *scales, seed=0):
    """Noise that repeats at its edges, about -1 to 1."""
    chance, total = np.random.default_rng(seed), 0
    for size, share in scales:
        field = ndimage.gaussian_filter(chance.standard_normal(shape), size, mode="wrap")
        total = total + share * field / field.std()
    return total / sum(share for _, share in scales) / 2


def surface(name, colour, height, rough, steep=3.0):
    dy, dx = (np.roll(height, -1, a) - np.roll(height, 1, a) for a in (0, 1))
    normal = np.stack([-dx * steep, dy * steep, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save(f"{name}_diff.jpg", colour), save(f"{name}_nor.jpg", normal * 0.5 + 0.5), save(f"{name}_rough.jpg", np.repeat(rough[..., None], 3, -1))


def toile():
    """The hunt, printed in blue on cream, with its edges faded into one another so that it repeats."""
    found = np.asarray(Image.open(FOUND / "toile2.jpg").convert("L"), np.float32)[22:484, 40:728] / 255
    found = np.asarray(Image.fromarray((found * 255).astype(np.uint8)).resize((1376, 924), Image.LANCZOS), np.float32) / 255
    light = ndimage.gaussian_filter(found, 60)
    ink = np.clip((light * 1.02 - found) * 3.4 + 0.04, 0, 1)
    m = 96
    ramp = np.linspace(0, 1, m)
    ink[:, :m] = ink[:, :m] * ramp + ink[:, -m:] * (1 - ramp)
    ink = ink[:, :-m]
    ink[:m] = ink[:m] * ramp[:, None] + ink[-m:] * (1 - ramp[:, None])
    ink = ink[:-m]
    ink = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).resize((1536, 1024), Image.LANCZOS), np.float32) / 255
    y, x = np.mgrid[:1024, :1536]
    weave = 0.5 + 0.25 * (np.sin(x * math.pi / 2) + np.sin(y * math.pi / 2))
    cream, blue = np.array((0.86, 0.815, 0.70)), np.array((0.085, 0.17, 0.36))
    colour = (cream + (blue - cream) * ink[..., None]) * (0.95 + 0.07 * weave)[..., None]
    surface("toile", colour, weave * 0.25, np.full(ink.shape, 0.86), 1.2)


def limestone():
    """Courses of cream Paris stone with fine joints, and what the rain has left on them."""
    high = wide = 2048
    height, tone = np.ones((high, wide)), np.zeros((high, wide))
    courses, y, x = 6, *np.mgrid[:high, :wide]
    tall, long = high / courses, wide / 3
    for row in range(courses):
        off = (row % 2) * long / 2
        a, b = round(row * tall), round((row + 1) * tall)
        height[a : a + 5] = 0.0
        for k in range(3):
            left = round(off + k * long) % wide
            columns = np.arange(left, left + round(long)) % wide
            tone[a:b, columns] = rng.normal(0, 1)
            height[a:b, np.arange(left, left + 5) % wide] = 0.0
    grain = cloud((high, wide), (1.2, 1.0), (5, 0.7), seed=2)
    stain = cloud((high, wide), (60, 1.0), (16, 0.5), seed=3)
    streak = ndimage.gaussian_filter(np.random.default_rng(5).standard_normal((high, wide)), (90, 5), mode="wrap")
    streak /= streak.std()
    base = np.array((0.74, 0.675, 0.565))
    value = 1 + 0.045 * tone + 0.05 * grain + 0.09 * stain - 0.05 * np.clip(streak, 0, 3)
    joint = ndimage.gaussian_filter(height, 1.2, mode="wrap")
    surface("parisstone", base * (value * (0.62 + 0.38 * joint))[..., None], joint * 1.5 + 0.12 * grain, np.clip(0.86 + 0.05 * grain, 0, 1), 2.2)


def zinc():
    """Sheets of zinc with standing seams, gone dull and blotched."""
    high, wide = 1024, 1024
    x = np.arange(wide) % 256
    seam = np.exp(-(((x - 128) / 7.0) ** 2))[None].repeat(high, 0)
    y = np.arange(high) % 512
    lap = np.exp(-(((y - 40) / 3.0) ** 2))[:, None]
    stain = cloud((high, wide), (40, 1.0), (9, 0.7), (2, 0.3), seed=7)
    base = np.array((0.36, 0.40, 0.44))
    surface("zinc", base * (1 + 0.20 * stain + 0.12 * seam - 0.18 * lap)[..., None], seam * 5 + lap * 0.8 + 0.12 * stain, np.clip(0.42 + 0.14 * stain, 0.2, 0.8), 1.5)


def panes():
    """Eight tall windows from outside: some dark with the sky in them, some lit, with curtains drawn back, chandeliers and lampshades. The alpha says how much of it is lamplight."""
    w, h = 256, 512
    sheet, glow = Image.new("RGB", (w * 8, h)), Image.new("L", (w * 8, h))
    lit = {1: ((255, 176, 92), 0.95), 3: ((255, 150, 66), 0.75), 4: ((255, 196, 120), 1.0), 6: ((250, 168, 90), 0.55)}
    for k in range(8):
        tone, power = lit.get(k, ((40, 48, 62), 0))
        room = np.zeros((h, w, 3), np.float32)
        yy, xx = np.mgrid[:h, :w] / np.array([h, w]).reshape(2, 1, 1)
        if power:
            fall = 0.42 + 0.58 * np.exp(-(((yy - 0.25) / 0.33) ** 2) - ((xx - 0.5 - 0.1 * (k - 3)) / 0.42) ** 2)
            room[:] = np.array(tone) * (fall * power)[..., None]
            room[int(h * 0.80) :] *= 0.55
        else:
            room[:] = np.array((26, 33, 47)) * (0.5 + 0.9 * (1 - yy))[..., None]
        picture = Image.fromarray(room.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(picture)
        if k == 1:
            d.line([w * 0.5, 0, w * 0.5, h * 0.16], fill=(90, 60, 30), width=2)
            for a in range(9):
                x = w * (0.5 + 0.17 * math.cos(a / 8 * math.pi)); d.ellipse([x - 5, h * 0.19 - 12, x + 5, h * 0.19 + 2], fill=(255, 244, 214))
            d.rectangle([w * 0.62, h * 0.36, w * 0.80, h * 0.52], fill=(120, 74, 40), outline=(210, 150, 70), width=4)
        if k == 3:
            d.polygon([(w * 0.62, h * 0.50), (w * 0.82, h * 0.50), (w * 0.77, h * 0.40), (w * 0.67, h * 0.40)], fill=(255, 226, 160)), d.rectangle([w * 0.71, h * 0.50, w * 0.73, h * 0.62], fill=(70, 40, 20)), d.rectangle([w * 0.5, h * 0.62, w, h * 0.65], fill=(70, 38, 20))
        if k == 4:
            for s in range(5):
                d.rectangle([w * 0.18, h * (0.20 + s * 0.11), w * 0.82, h * (0.205 + s * 0.11)], fill=(96, 56, 30))
                x = w * 0.19
                while x < w * 0.80:
                    t = rng.uniform(4, 10); d.rectangle([x, h * (0.20 + s * 0.11) - rng.uniform(28, 44), x + t - 1, h * (0.20 + s * 0.11)], fill=tuple(int(c) for c in rng.uniform((90, 40, 20), (190, 120, 70)))); x += t
        soft = np.asarray(picture.filter(ImageFilter.GaussianBlur(2.2)), np.float32)
        cloth = 0.86 + 0.14 * np.sin(xx * 95 + 2.5 * np.sin(yy * 4))
        drawn = {0: 0.0, 1: 0.20, 2: 0.24, 3: 0.24, 4: 0.13, 5: 0.5, 6: 0.5, 7: 0.16}[k]
        edge = drawn * (1 - 0.25 * np.sin(math.pi * np.clip(yy * 1.1, 0, 1)))
        veil = (np.minimum(xx, 1 - xx) < edge)[..., None]
        cream = np.array((232, 214, 184)) if power else np.array((92, 96, 104))
        soft = np.where(veil, (soft.mean((0, 1)) * 0.6 + cream * (0.45 * power + 0.42)) * cloth[..., None], soft)
        sheet.paste(Image.fromarray(soft.clip(0, 255).astype(np.uint8)), (k * w, 0)), glow.paste(int(255 * min(power * 1.0, 1)), (k * w, 0, (k + 1) * w, h))
    sheet.save(OUT / "parispanes.png")
    lamps = Image.composite(sheet, Image.new("RGB", sheet.size), glow.point(lambda x: 255 if x else 0))
    lamps.save(OUT / "parislights.png")


def ironwork():
    """One pitch of balcony railing, black on nothing: scrolls between two rails."""
    size, over = 512, 2
    n = size * over
    mask = Image.new("L", (n, n))
    d = ImageDraw.Draw(mask)
    p = lambda x, y: (x * n, (1 - y) * n)
    t = round(0.024 * n)
    for y, w in ((0.97, 0.055), (0.90, 0.026), (0.10, 0.026), (0.03, 0.03)):
        d.line([p(0, y), p(1, y)], fill=255, width=round(w * n))
    for x in (0.0, 0.5, 1.0):
        d.line([p(x, 0.03), p(x, 0.97)], fill=255, width=t)

    def curl(cx, cy, r, start, turns, way):
        pts = [p(cx + r * (1 - 0.80 * s) * math.cos(start + way * s * turns * math.tau), cy + r * (1 - 0.80 * s) * math.sin(start + way * s * turns * math.tau)) for s in np.linspace(0, 1, 70)]
        d.line(pts, fill=255, width=t, joint="curve")
        d.ellipse([pts[-1][0] - t, pts[-1][1] - t, pts[-1][0] + t, pts[-1][1] + t], fill=255)

    for middle in (0.25, 0.75):
        for s in (-1, 1):
            curl(middle + s * 0.115, 0.76, 0.115, math.pi / 2 - s * math.pi / 2, 1.15, s)
            curl(middle + s * 0.115, 0.24, 0.115, -math.pi / 2 + s * math.pi / 2 + math.pi, 1.15, -s)
            d.line([p(middle + s * 0.0, 0.76), p(middle + s * 0.13, 0.5), p(middle, 0.24)], fill=255, width=t, joint="curve")
        d.ellipse([*p(middle - 0.055, 0.565), *p(middle + 0.055, 0.435)], outline=255, width=t)
    for x in (0.0, 0.5, 1.0):
        d.ellipse([*p(x - 0.03, 0.53), *p(x + 0.03, 0.47)], fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    iron = Image.merge("RGBA", (*[Image.new("L", mask.size, c) for c in (20, 21, 24)], mask))
    iron.save(OUT / "ironwork.png")


def shopfronts():
    """What hangs over the shops: gilt letters on painted boards."""
    names = (("BOULANGERIE", (92, 20, 24)), ("CAFÉ DE LA TOUR", (110, 14, 20)), ("FROMAGERIE", (20, 48, 66)), ("FLEURISTE", (24, 58, 40)), ("LIBRAIRIE", (26, 34, 52)), ("PHARMACIE", (16, 66, 48)), ("ANTIQUITÉS", (44, 30, 24)), ("VINS & LIQUEURS", (60, 16, 34)))
    board = Image.new("RGB", (1024, 128 * len(names)))
    for k, (name, colour) in enumerate(names):
        strip = Image.new("RGB", (1024, 128), colour)
        d = ImageDraw.Draw(strip)
        d.rectangle([10, 10, 1013, 117], outline=(190, 148, 74), width=3)
        face = ImageFont.truetype(FONTS + "Didot.ttc", 82)
        wide = sum(d.textlength(c, font=face) + 12 for c in name)
        x = 512 - wide / 2
        for c in name:
            d.text((x, 64), c, font=face, fill=(244, 206, 128), anchor="lm"); x += d.textlength(c, font=face) + 12
        board.paste(strip, (0, 128 * k))
    board.save(OUT / "shopsigns.png")
    w, h = 512, 512
    window = Image.new("RGB", (w * 4, h))
    for k in range(4):
        yy, xx = np.mgrid[:h, :w] / h
        tone = ((255, 190, 110), (255, 170, 84), (255, 206, 140), (240, 226, 190))[k]
        room = np.array(tone) * (0.35 + 0.65 * np.exp(-(((yy - 0.15) / 0.5) ** 2)))[..., None]
        picture = Image.fromarray(room.astype(np.uint8))
        d = ImageDraw.Draw(picture)
        for s in range(4):
            y = h * (0.38 + 0.165 * s)
            d.rectangle([0, y, w, y + 7], fill=(100, 58, 28))
            x = 8
            while x < w - 20:
                t, tall = rng.uniform(16, 44), rng.uniform(18, 58)
                colour = [(214, 146, 62), (150, 84, 40), (196, 62, 46), (92, 120, 60), (230, 206, 150), (120, 40, 60)][rng.integers(6)]
                (d.ellipse if k % 2 else d.rectangle)([x, y - tall, x + t, y], fill=tuple(int(c * rng.uniform(0.7, 1.05)) for c in colour)); x += t + rng.uniform(3, 12)
        window.paste(picture.filter(ImageFilter.GaussianBlur(1.6)), (k * w, 0))
    window.save(OUT / "shopwindows.png")


def script(name, size):
    return ImageFont.truetype(FONTS + name, size)


def papers():
    """A visiting card, the label of a good year, and the packing paper with its rubber stamps."""
    card = Image.new("RGB", (760, 440), (240, 233, 216))
    d = ImageDraw.Draw(card)
    d.text((380, 178), "Arsène Lupin", font=script("SnellRoundhand.ttc", 104), fill=(24, 20, 22), anchor="mm")
    d.line([250, 254, 510, 254], fill=(120, 96, 60), width=2)
    d.text((380, 300), "GENTLEMAN-CAMBRIOLEUR", font=script("Didot.ttc", 30), fill=(40, 34, 34), anchor="mm")
    card.save(OUT / "lupincard.png")
    label = Image.new("RGB", (512, 640), (236, 226, 200))
    d = ImageDraw.Draw(label)
    d.rectangle([16, 16, 495, 623], outline=(120, 90, 40), width=4)
    d.rectangle([140, 90, 372, 250], outline=(70, 56, 44), width=3)
    for x in (152, 206, 260, 314):
        d.polygon([(x, 150), (x + 22, 110), (x + 44, 150)], outline=(70, 56, 44)), d.rectangle([x, 150, x + 44, 244], outline=(70, 56, 44))
    for y, text, face, size, ink in ((330, "Château", "SnellRoundhand.ttc", 74, (110, 16, 28)), (412, "BEL-AIR", "Didot.ttc", 66, (40, 30, 26)), (486, "GRAND VIN DE BORDEAUX", "Didot.ttc", 26, (60, 46, 36)), (560, "1961", "Didot.ttc", 58, (120, 90, 40))):
        d.text((256, y), text, font=script(face, size), fill=ink, anchor="mm")
    label.save(OUT / "winelabel.png")
    wide, high = 1024, 1024
    fold = cloud((high, wide), (90, 1.0), (24, 0.8), (3, 0.35), seed=12)
    crease = np.abs(cloud((high, wide), (46, 1.0), seed=14)) < 0.012
    colour = np.array((0.47, 0.335, 0.20)) * (1 + 0.16 * fold - 0.12 * ndimage.gaussian_filter(crease.astype(float), 1.5))[..., None]
    surface("kraft", colour, fold * 5, np.full((high, wide), 0.8), 1.2)


def cabochons():
    """White marble octagons with small black squares set between them."""
    n, cell = 1024, 512
    y, x = np.mgrid[:n, :n]
    warp = cloud((n, n), (60, 1.0), (14, 0.35), seed=21)
    vein = np.abs(np.sin((x + 2 * y) / n * math.tau + 5.5 * warp)) + 0.30 * np.clip(cloud((n, n), (50, 1.0), seed=23) + 0.4, 0, 1)
    white = np.array((0.80, 0.785, 0.75)) * (1 - 0.30 * np.exp(-((vein / 0.07) ** 2)) + 0.05 * cloud((n, n), (40, 1), seed=22))[..., None]
    fx, fy = (x % cell) - cell / 2, (y % cell) - cell / 2
    corner = (cell / 2 - np.abs(fx)) + (cell / 2 - np.abs(fy))
    black = np.array((0.025, 0.025, 0.03)) * (1 + 1.2 * np.exp(-((vein / 0.05) ** 2)))[..., None]
    joint = np.minimum(np.where(corner > 96, np.minimum(cell / 2 - np.abs(fx), cell / 2 - np.abs(fy)), 99), np.abs(corner - 96) / 1.4)
    line = np.clip(joint / 2.5, 0, 1)
    colour = np.where((corner < 96)[..., None], black, white) * (0.45 + 0.55 * line)[..., None]
    surface("cabochon", colour, line * 0.7, np.full((n, n), 0.16), 1.0)


def pillar():
    """Posters pasted side by side round an advertising column."""
    sheet = Image.new("RGB", (2048, 1024), (24, 52, 40))
    x = 20
    for name, wide in (("chatnoir", 620), ("galette", 660), ("terrace", 690)):
        poster = Image.open(FOUND / f"{name}.jpg").convert("RGB")
        tall = min(980, round(wide * poster.height / poster.width))
        sheet.paste(poster.resize((wide, tall), Image.LANCZOS), (x, (1024 - tall) // 2)); x += wide + 18
    sheet.save(OUT / "morris.png")


def painting():
    """The view from the window as somebody on the balcony saw it last week, half finished. Needs the view itself."""
    source = ROOT / "build" / "paris_study.png"
    if not source.exists():
        return
    view = np.asarray(Image.open(source).convert("RGB").resize((900, 1125), Image.LANCZOS), np.float32) / 255
    view = np.clip((view - 0.02) * 1.25, 0, 1) ** 0.9
    high, wide = view.shape[:2]
    canvas = Image.new("RGB", (wide, high), (206, 190, 160))
    d = ImageDraw.Draw(canvas)
    grey = ndimage.gaussian_filter(view.mean(-1), 3)
    dy, dx = np.gradient(grey)
    chance = np.random.default_rng(4)
    for size, count in ((34, 2600), (18, 7000), (9, 15000), (5, 16000)):
        blurred = ndimage.gaussian_filter(view, (size * 0.35, size * 0.35, 0))
        for _ in range(count):
            x, y = chance.uniform(0, wide), chance.uniform(0, high * 0.985)
            i, j = min(int(y), high - 1), min(int(x), wide - 1)
            if y > high * (0.86 + 0.05 * math.sin(x * 0.012)) + chance.normal(0, 30) or (size < 10 and abs(dx[i, j]) + abs(dy[i, j]) < 0.004 and chance.random() < 0.7):
                continue
            turn = math.atan2(dy[i, j], dx[i, j]) + math.pi / 2 if abs(dx[i, j]) + abs(dy[i, j]) > 0.004 else chance.normal(0.15, 0.35)
            tone = np.clip(blurred[i, j] * chance.normal(1, 0.10) + chance.normal(0, 0.025, 3), 0, 1)
            long = size * chance.uniform(0.7, 1.6)
            a, b = math.cos(turn) * long, math.sin(turn) * long
            d.line([x - a, y - b, x + a, y + b], fill=tuple(int(c * 255) for c in tone), width=max(2, round(size * 0.55)))
    canvas.save(OUT / "study.png")


if __name__ == "__main__":
    toile(), limestone(), zinc(), panes(), ironwork(), shopfronts(), papers(), cabochons(), pillar(), painting()
