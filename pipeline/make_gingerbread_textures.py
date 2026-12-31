"""Everything in the gingerbread house that is baked, boiled, piped or pulled: crumb, crust, sugar and chocolate, and what is written on it."""

# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///

import math

import numpy as np
from guests import NUMBERS
from make_textures import OUT, blend, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

FONTS = "/System/Library/Fonts/Supplemental/"
SWEETS = {"cherry": "#c40f24", "orange": "#ee6a08", "lemon": "#f2bd12", "lime": "#4f9e1c", "grape": "#6d2a92", "rose": "#e8568a", "sky": "#2f8fc4"}
rng = np.random.default_rng(1812)


def spread(size, count, low, high, seed, soft=0.35):
    """Round spots that wrap at the edges, each from 0 at its rim to 1 in the middle."""
    dice, field = np.random.default_rng(seed), np.zeros((size, size))
    for _ in range(count):
        r = low * (high / low) ** (dice.random() ** 2.2)
        x, y, squash, turn = dice.random() * size, dice.random() * size, dice.uniform(0.6, 1), dice.uniform(0, math.pi)
        reach = int(r / 0.6) + 2
        ys, xs = np.mgrid[-reach : reach + 1, -reach : reach + 1]
        a, b = xs * math.cos(turn) + ys * math.sin(turn), (ys * math.cos(turn) - xs * math.sin(turn)) / squash
        spot = np.clip((1 - np.hypot(a, b) / r) / soft, 0, 1)
        rows, columns = (int(y) + ys) % size, (int(x) + xs) % size
        field[rows, columns] = np.maximum(field[rows, columns], spot)
    return field


def cracks(size, cells, width, seed):
    """Lines between cells, thinner here and there until they are gone."""
    dice = np.random.default_rng(seed)
    points = dice.random((cells, 2)) * size
    tiled = np.concatenate([points + (dx * size, dy * size) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    from scipy.spatial import cKDTree

    y, x = np.mgrid[:size, :size].astype(float)
    warp = [9 * tiling_noise(size, 1.3, seed + k, 2) for k in (1, 2)]
    near = cKDTree(tiled).query(np.stack([(x + warp[0]).ravel(), (y + warp[1]).ravel()], -1), k=2)[0]
    gap = (near[:, 1] - near[:, 0]).reshape(size, size)
    strength = np.clip(0.2 + 0.9 * tiling_noise(size, 1.6, seed + 5, 2), 0, 1)
    return np.clip(1 - gap / width, 0, 1) * strength


def crust(name, tone, dark, seed, flour=0.0, size=2048):
    """Gingerbread, close to: a dry skin over open crumb, with burst bubbles, spice, and a little flour left from the board."""
    fine, mottled, cloudy = tiling_noise(size, 0.55, seed, 40), tiling_noise(size, 1.25, seed + 1, 5), tiling_noise(size, 1.7, seed + 2)
    pores = np.maximum(spread(size, 5200, 1.5, 6, seed + 3), spread(size, 240, 6, 17, seed + 4, 0.5) * 0.8)
    blisters = ndimage.gaussian_filter(spread(size, 170, 16, 52, seed + 5, 0.8), 3, mode="wrap")
    spice, sugar = spread(size, 2600, 0.9, 2.8, seed + 6), spread(size, 900, 0.8, 1.9, seed + 7)
    split = cracks(size, 60, 3.0, seed + 8)
    heat = np.clip(0.42 + 0.17 * cloudy + 0.10 * mottled, 0, 1)
    colour = blend(np.ones((size, size, 3)) * rgb(tone), rgb(dark), heat)
    colour = colour * (1 + 0.055 * fine + 0.05 * mottled + 0.10 * blisters)[..., None]
    colour = blend(colour, rgb(dark) * 0.42, np.clip(0.72 * pores + 0.8 * split, 0, 0.9))
    colour = blend(colour, rgb("#331606"), 0.75 * spice)
    colour = blend(colour, rgb("#e9c48c"), 0.55 * sugar)
    dust = np.clip(flour * (0.5 + 0.9 * tiling_noise(size, 1.5, seed + 9, 2)), 0, 0.55) * (1 - pores)
    colour = blend(colour, rgb("#ead9bd"), dust)
    save(f"{name}_diff.jpg", colour)
    save_normal(f"{name}_nor.jpg", 0.55 * fine + 0.7 * mottled + 2.6 * blisters - 5.0 * pores - 6.0 * split + 0.9 * sugar, 0.42)
    save(f"{name}_rough.jpg", np.clip(0.74 + 0.05 * fine - 0.10 * blisters + 0.14 * dust, 0, 1))


def royal():
    """Royal icing: smooth where it ran, with a bubble or two, and dull as it dries."""
    size = 1024
    soft, fine = tiling_noise(size, 1.5, 31, 3), tiling_noise(size, 0.4, 32, 60)
    pits = spread(size, 260, 1.4, 4, 33)
    save("royalicing_diff.jpg", np.ones((size, size, 3)) * rgb("#f6f0e4") * (0.965 + 0.018 * soft + 0.006 * fine - 0.12 * pits)[..., None])
    save_normal("royalicing_nor.jpg", 1.5 * soft + 0.12 * fine - 2.5 * pits, 0.5)
    save("royalicing_rough.jpg", np.clip(0.40 + 0.05 * soft + 0.03 * fine, 0, 1))


def wafer():
    """A waffle iron's squares pressed into golden batter, five centimetres to a square."""
    size, across = 2048, 8
    y, x = np.mgrid[:size, :size] / size * across
    side = np.maximum(np.abs(x % 1 - 0.5), np.abs(y % 1 - 0.5)) * 2
    wall = np.clip((side - 0.60) / 0.24, 0, 1)
    rib = wall * wall * (3 - 2 * wall)
    fine, cloudy = tiling_noise(size, 0.5, 41, 30), tiling_noise(size, 1.5, 42, 2)
    cell = np.random.default_rng(43).normal(size=(across, across))[np.floor(y).astype(int), np.floor(x).astype(int)]
    pores = spread(size, 2600, 1.3, 4.6, 44)
    brown = np.clip(0.30 + 0.34 * rib + 0.13 * cloudy + 0.07 * cell, 0, 1)
    colour = blend(np.ones((size, size, 3)) * rgb("#e7b468"), rgb("#a65f21"), brown) * (1 + 0.05 * fine - 0.25 * pores)[..., None]
    save("waferbiscuit_diff.jpg", colour)
    save_normal("waferbiscuit_nor.jpg", 22 * rib + 0.4 * fine - 2 * pores, 0.38)
    save("waferbiscuit_rough.jpg", np.clip(0.66 + 0.05 * fine, 0, 1))


def pulled(name, bands, seed=51):
    """Stripes that climb round a boiled stick once for every turn of the picture; `bands` are (start, width, colour)."""
    size = 1024
    y, x = np.mgrid[:size, :size] / size
    drawn = (x + y + 0.0035 * tiling_noise(size, 1.4, seed, 2)) % 1
    colour = np.ones((size, size, 3)) * rgb("#f7efe6")
    for start, width, tone in bands:
        edge = np.clip((width / 2 - np.abs((drawn - start + 0.5) % 1 - 0.5)) / 0.006, 0, 1)
        colour = blend(colour, rgb(tone), edge)
    streak = ndimage.gaussian_filter1d(np.random.default_rng(seed).normal(size=(size, size)), 3, axis=0, mode="wrap")
    save(f"{name}_diff.jpg", colour * (1 + 0.02 * tiling_noise(size, 1.3, seed + 1, 2) + 0.02 * streak)[..., None])
    save_normal(f"{name}_nor.jpg", 0.5 * tiling_noise(size, 1.4, seed + 2, 3) + 0.25 * streak, 0.35)
    save(f"{name}_rough.jpg", np.clip(0.16 + 0.03 * tiling_noise(size, 1.2, seed + 3, 4), 0.05, 1))


def chocolate(name, tone, bloom, seed):
    size = 1024
    flow = tiling_noise(size, 1.9, seed, 2)
    swirl = np.sin(flow * 5 + tiling_noise(size, 1.6, seed + 1, 2))
    fine, scuffs = tiling_noise(size, 0.5, seed + 2, 40), spread(size, 160, 1.0, 3.2, seed + 3)
    colour = np.ones((size, size, 3)) * rgb(tone) * (1 + 0.07 * swirl + 0.03 * fine)[..., None]
    colour = blend(colour, rgb("#d8b896"), np.clip(bloom * (0.4 + tiling_noise(size, 1.3, seed + 4, 3)), 0, 0.3) + 0.25 * scuffs)
    save(f"{name}_diff.jpg", colour)
    save_normal(f"{name}_nor.jpg", 0.8 * swirl + 0.10 * fine + 0.6 * scuffs, 0.35)
    save(f"{name}_rough.jpg", np.clip(0.27 + 0.05 * swirl + 0.03 * fine + 0.25 * scuffs, 0, 1))


def sugared(name, tone, seed):
    """A jelly rolled in caster sugar: clear colour between white grains."""
    size = 512
    grain = ndimage.gaussian_filter(np.random.default_rng(seed).normal(size=(size, size)), 1.1, mode="wrap")
    grain /= grain.std()
    crystals = np.clip(0.5 + 1.1 * (grain - 0.35 + 0.22 * tiling_noise(size, 1.2, seed + 1, 3)), 0, 1)
    colour = blend(np.ones((size, size, 3)) * rgb(tone), 0.55 * rgb(tone) + 0.45 * np.ones(3), 0.85 * crystals)
    save(f"gumdrop{name}_diff.jpg", colour)
    save_normal(f"gumdrop{name}_nor.jpg", 2.6 * crystals, 0.9)
    save(f"gumdrop{name}_rough.jpg", np.clip(0.30 + 0.34 * crystals, 0, 1))


def sponge():
    size = 1024
    holes = np.maximum(spread(size, 2600, 2, 9, 71, 0.6), spread(size, 160, 9, 22, 72, 0.6))
    fine = tiling_noise(size, 0.7, 73, 20)
    colour = blend(np.ones((size, size, 3)) * rgb("#f3cf7c"), rgb("#b97b2b"), 0.75 * holes) * (1 + 0.05 * fine)[..., None]
    save("spongecake_diff.jpg", colour), save_normal("spongecake_nor.jpg", fine - 7 * holes, 0.5), save("spongecake_rough.jpg", np.full((64, 64, 3), 0.92))


def pretzel():
    size = 1024
    fine, cloudy = tiling_noise(size, 0.8, 81, 12), tiling_noise(size, 1.6, 82, 2)
    split = cracks(size, 40, 5, 83)
    colour = blend(np.ones((size, size, 3)) * rgb("#a45a1c"), rgb("#5e2a0b"), np.clip(0.45 + 0.22 * cloudy, 0, 1)) * (1 + 0.05 * fine)[..., None]
    colour = blend(colour, rgb("#e3b679"), 0.9 * split)
    save("pretzelcrust_diff.jpg", colour), save_normal("pretzelcrust_nor.jpg", 0.8 * fine + 2 * cloudy - 3 * split, 0.4), save("pretzelcrust_rough.jpg", np.clip(0.28 + 0.03 * fine + 0.5 * split, 0, 1))


def sour_belts():
    """The runner: seven sour belts laid side by side, thick with sugar. Across the picture is across the floor."""
    wide, high = 1024, 2048
    colours = [SWEETS[k] for k in ("cherry", "orange", "lemon", "lime", "sky", "grape", "rose")]
    x = np.mgrid[:high, :wide][1] / wide * 7
    lane, across = np.floor(x).astype(int) % 7, x % 1
    ridge = np.abs(np.sin(across * math.pi * 6)) ** 0.5
    colour = np.array([rgb(c) for c in colours])[lane] * (0.80 + 0.20 * ridge)[..., None]
    grain = ndimage.gaussian_filter(rng.normal(size=(high, wide)), 0.9, mode="wrap")
    grain = np.clip(0.42 + 0.9 * grain / grain.std() * 0.5, 0, 1)
    seam = np.clip(1 - np.minimum(across, 1 - across) / 0.025, 0, 1)
    colour = blend(colour, np.ones(3) * 0.96, 0.42 * grain)
    colour = blend(colour, rgb("#2a0d08"), 0.85 * seam)
    save("sourbelt_diff.jpg", colour), save_normal("sourbelt_nor.jpg", 3 * ridge + 1.5 * grain - 7 * seam, 0.6), save("sourbelt_rough.jpg", np.clip(0.5 + 0.3 * grain, 0, 1))


def coconut():
    """Desiccated coconut, dyed green and raked over the garden."""
    size, field = 1024, np.zeros((1024, 1024))
    tone = np.zeros((size, size))
    canvas, shade = Image.new("L", (size * 2, size * 2), 0), Image.new("L", (size * 2, size * 2), 110)
    d, s = ImageDraw.Draw(canvas), ImageDraw.Draw(shade)
    for _ in range(9000):
        x, y, a, r = rng.random() * size * 2, rng.random() * size * 2, rng.random() * math.tau, rng.uniform(18, 52)
        high, light = int(rng.uniform(90, 255)), int(rng.uniform(60, 255))
        for ox in (-2 * size, 0, 2 * size):
            for oy in (-2 * size, 0, 2 * size):
                ends = [(x + ox - r * math.cos(a), y + oy - r * math.sin(a)), (x + ox + r * math.cos(a), y + oy + r * math.sin(a))]
                if any(-60 < p < 2 * size + 60 for p in (ends[0][0],)) and any(-60 < p < 2 * size + 60 for p in (ends[0][1],)):
                    d.line(ends, fill=high, width=7), s.line(ends, fill=light, width=7)
    field, tone = (np.asarray(c.resize((size, size), Image.LANCZOS)).astype(float) / 255 for c in (canvas, shade))
    colour = blend(np.ones((size, size, 3)) * rgb("#3f7a1f"), rgb("#b4d267"), np.clip(tone, 0, 1)) * (0.45 + 0.6 * field)[..., None]
    save("coconutgrass_diff.jpg", colour), save_normal("coconutgrass_nor.jpg", 6 * field, 0.5), save("coconutgrass_rough.jpg", np.full((64, 64, 3), 0.86))


def floss():
    size = 1024
    fibre = ndimage.gaussian_filter(rng.normal(size=(size, size)), (0.8, 9), mode="wrap") + ndimage.gaussian_filter(rng.normal(size=(size, size)), (9, 0.8), mode="wrap")
    fibre = fibre / fibre.std() + 1.2 * tiling_noise(size, 1.3, 91, 4)
    save("candyfloss_diff.jpg", np.ones((size, size, 3)) * np.clip(0.88 + 0.06 * fibre, 0, 1)[..., None]), save_normal("candyfloss_nor.jpg", fibre, 1.0), save("candyfloss_rough.jpg", np.full((64, 64, 3), 0.97))


def lolly():
    """A boiled-sugar disc seen face on: two ropes wound into a spiral, in four flavours side by side."""
    size = 1024
    y, x = (np.mgrid[:size, :size] / size - 0.5) * 2
    r, a = np.hypot(x, y), np.arctan2(y, x) / math.tau
    for k, (one, two, three) in enumerate(((SWEETS["cherry"], "#f8efe6", SWEETS["rose"]), (SWEETS["orange"], SWEETS["lemon"], "#f8efe6"), (SWEETS["sky"], "#f8efe6", SWEETS["lime"]), (SWEETS["grape"], SWEETS["rose"], "#f8efe6"))):
        lane = (r * 3.4 - a) % 1 * 3
        colours, which = [rgb(c) for c in (one, two, three)], np.floor(lane).astype(int) % 3
        colour, edge = np.array(colours)[which], np.minimum(lane % 1, 1 - lane % 1)
        colour = colour * (0.72 + 0.28 * np.clip(edge / 0.22, 0, 1) ** 0.5)[..., None] * (1 + 0.03 * tiling_noise(size, 1.3, 95 + k, 2))[..., None]
        Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8)).save(OUT / f"lolly{k}.jpg", quality=92)


def written(name, size, ground, lines, border=None):
    """Lettering on a wrapper or a card."""
    page = Image.new("RGB", size, ground)
    d = ImageDraw.Draw(page)
    if border:
        for inset, width in ((22, 9), (44, 3)):
            d.rounded_rectangle([inset, inset, size[0] - inset, size[1] - inset], radius=34, outline=border, width=width)
    for text, x, y, font, tall, tone in lines:
        d.text((x, y), text, font=ImageFont.truetype(FONTS + font, tall), fill=tone, anchor="mm", align="center", spacing=tall * 0.35)
    grain = rng.normal(0, 2.4, (size[1], size[0], 1))
    Image.fromarray((np.asarray(page.filter(ImageFilter.GaussianBlur(0.5)), float) + grain).clip(0, 255).astype(np.uint8)).save(OUT / f"{name}.jpg", quality=93)


def wrapper():
    gold, deep = "#d9ab4e", "#5a1026"
    written("chocolatebar", (1536, 1024), deep, [("Chocolaterie du Bois", 768, 210, "Apple Chancery.ttf", 92, gold), ("CHOCOLAT", 768, 470, "Didot.ttc", 236, "#f7ead2"), (f"à la noisette · No. {NUMBERS['gingerbread']}", 768, 690, "Apple Chancery.ttf", 88, gold), ("52 % cacao      net 180 kg", 768, 850, "Didot.ttc", 58, "#f7ead2")], gold)


def recipe():
    ink = "#4a2412"
    written("gingerrecipe", (1024, 1400), "#f1e2c2", [
        ("Gingerbread House", 512, 150, "Apple Chancery.ttf", 104, "#8c1420"),
        ("(for one witch, or two guests)", 512, 240, "Apple Chancery.ttf", 48, ink),
        ("Flour, four hundredweight\nMolasses, a barrel\nButter, all there is\nGinger, cloves and cinnamon\nEggs, 612\nSugar for the windows\nIcing to hold it together", 512, 620, "Apple Chancery.ttf", 62, ink),
        ("Bake the walls until they sound\nhollow when knocked.\nGuests may eat the furniture.\nPlease leave the roof.", 512, 1130, "Apple Chancery.ttf", 56, "#8c1420"),
    ], "#b98a3a")


JOBS = [
    lambda: crust("bakedginger", "#c07c40", "#945324", 100, 0.10), lambda: crust("darkginger", "#9c5a2a", "#643312", 120), lambda: crust("shortcrust", "#e2b36c", "#b87a34", 140, 0.14, 1024),
    royal, wafer, sponge, pretzel, sour_belts, coconut, floss, lolly, wrapper, recipe,
    lambda: pulled("peppermint", ((0.0, 0.36, "#c4101f"), (0.36, 0.035, "#c4101f"), (0.64, 0.035, "#c4101f"))),
    lambda: pulled("rosemint", ((0.0, 0.34, "#ea6f9c"), (0.5, 0.10, "#8fcfae"))),
    lambda: chocolate("milkchoc", "#6b3518", 0.05, 61), lambda: chocolate("darkchoc", "#2c120a", 0.04, 65), lambda: chocolate("whitechoc", "#f0dcb4", 0.0, 68),
    *(lambda n=name, t=tone, k=k: sugared(n, t, 200 + 9 * k) for k, (name, tone) in enumerate(SWEETS.items())),
]

if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(6) as pool:
        for done in [pool.submit(job) for job in JOBS]:
            done.result()
