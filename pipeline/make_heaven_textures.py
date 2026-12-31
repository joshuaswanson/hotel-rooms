"""White marble veined with gold, its rose and blue companions, silk, and the page the guests of heaven are written on."""

import numpy as np
from make_hall_textures import marble
from make_textures import OUT, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 2048
FACES = {"title": "/System/Library/Fonts/Supplemental/Zapfino.ttf", "hand": "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc"}


def silk() -> None:
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE * 2 * np.pi
    thread = 0.5 * np.sin(x * 340) * np.sin(y * 340)
    slub = tiling_noise(SIZE, 1.2, 311)
    tone = 0.905 + 0.018 * slub + 0.010 * thread
    save("heavensilk_diff.jpg", np.clip(np.stack([tone, tone * 0.978, tone * 0.935], -1), 0, 1))
    save("heavensilk_rough.jpg", np.clip(0.44 + 0.05 * slub, 0, 1))
    save_normal("heavensilk_nor.jpg", 0.22 * thread + 0.5 * slub, 0.7)


def ledger() -> None:
    wide, tall = 1024, 1360
    rows = [("Moses", "a while ago", "forever"), ("Joan", "1431", "forever"), ("Wolfgang", "1791", "forever"), ("Ludwig", "1827", "forever"), ("Vincent", "1890", "forever"), ("Grandma", "a Sunday", "forever"), ("The dog", "same Sunday", "forever"), ("You", "today", "until eleven")]
    for side in (0, 1):
        rng = np.random.default_rng(40 + side)
        rough = tiling_noise(wide * 2, 1.7, 77 + side)[:tall, :wide]
        ground = np.array([0.945, 0.915, 0.845]) * (1 + 0.025 * rough[..., None])
        page = Image.fromarray((np.clip(ground, 0, 1) * 255).astype(np.uint8))
        ink = ImageDraw.Draw(page)
        gold, brown, blue = (176, 124, 34), (66, 42, 26), (44, 70, 132)
        ink.rectangle((44, 44, wide - 45, tall - 45), outline=gold, width=6)
        ink.rectangle((60, 60, wide - 61, tall - 61), outline=blue, width=2)
        for x, y in ((52, 52), (wide - 53, 52), (52, tall - 53), (wide - 53, tall - 53)):
            for r, c in ((26, gold), (17, blue), (8, (236, 214, 150))):
                ink.ellipse((x - r, y - r, x + r, y + r), fill=c)
        title = ImageFont.truetype(FACES["title"], 46)
        hand = ImageFont.truetype(FACES["hand"], 58)
        small = ImageFont.truetype(FACES["hand"], 40)
        if side == 0:
            ink.text((wide / 2, 210), "Reservations", font=title, fill=blue, anchor="mm")
            for k, (name, came, _) in enumerate(rows):
                y = 400 + 108 * k
                ink.text((112 + rng.integers(-5, 6), y), name, font=hand, fill=brown, anchor="ls")
                ink.text((560 + rng.integers(-5, 6), y), came, font=small, fill=brown, anchor="ls")
                ink.line((100, y + 18, wide - 100, y + 18), fill=(208, 186, 142), width=2)
        else:
            ink.text((wide / 2, 210), "Checking out", font=title, fill=blue, anchor="mm")
            for k, (_, _, until) in enumerate(rows):
                y = 400 + 108 * k
                ink.text((wide / 2 + rng.integers(-6, 7), y), until, font=hand, fill=(150, 96, 20) if k == 7 else brown, anchor="ms")
                ink.line((100, y + 18, wide - 100, y + 18), fill=(208, 186, 142), width=2)
        page.filter(ImageFilter.GaussianBlur(0.6)).save(OUT / f"ledger{side}.jpg", quality=92)


if __name__ == "__main__":
    marble("heavenmarble", (0.905, 0.893, 0.868), (0.74, 0.56, 0.30), 401, 0.020, 0.42)
    marble("rosemarble", (0.875, 0.775, 0.735), (0.96, 0.90, 0.84), 431, 0.05, 0.40)
    marble("skymarble", (0.50, 0.62, 0.77), (0.90, 0.90, 0.88), 461, 0.10, 0.45)
    silk()
    ledger()
