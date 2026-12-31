"""Stained concrete, painted steel, ash, and everything printed, stencilled or scratched in the bunker."""

import math

import numpy as np
from make_textures import OUT, SCANS, aged_paper, rgb, save, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

RNG = np.random.default_rng(105)
FONTS = "/System/Library/Fonts/Supplemental/"
DIN, IMPACT, TYPED, HAND, CHALK = (FONTS + name for name in ("DIN Condensed Bold.ttf", "Impact.ttf", "AmericanTypewriter.ttc", "Bradley Hand Bold.ttf", "Chalkduster.ttf"))
font = lambda path, size: ImageFont.truetype(path, size)


def scan(name):
    return np.asarray(Image.open(SCANS / f"{name}_diff.jpg").convert("RGB")).astype(float) / 255


def surface(name, source, colours):
    save(f"{name}_diff.jpg", np.clip(colours, 0, 1))
    for channel in ("nor", "rough"):
        (OUT / f"{name}_{channel}.jpg").write_bytes((SCANS / f"{source}_{channel}.jpg").read_bytes())


def surfaces():
    concrete = scan("concrete_wall_006")
    grey = concrete.mean(-1, keepdims=True)
    surface("bunkerconcrete", "concrete_wall_006", (0.45 * concrete + 0.55 * grey * rgb("#fffaf0")) ** 0.8 * 1.38)
    floor = scan("damaged_concrete_floor")
    surface("bunkerfloor", "damaged_concrete_floor", (0.3 * floor + 0.7 * floor.mean(-1, keepdims=True) * rgb("#f4f1ea")) ** 0.85 * 1.32)
    sheet = scan("rusty_metal_sheet")
    rust = np.clip((sheet[..., :1] - sheet[..., 2:3] - 0.17) * 4.0, 0, 1)
    tone = sheet.mean(-1, keepdims=True) / sheet.mean()
    surface("vaultgreen", "rusty_metal_sheet", rgb("#9db09a") * tone * (1 - rust) + sheet * rgb("#d9b08c") * rust)
    surface("vaultsteel", "rusty_metal_sheet", rgb("#5d6468") * tone * (1 - rust) + sheet * rgb("#b8805c") * rust * 0.9)
    burnt = scan("burned_ground_01")
    soil = np.asarray(Image.open(SCANS / "dry_ground_01_diff.jpg").convert("RGB").resize(burnt.shape[1::-1])).astype(float) / 255
    drift = np.clip(tiling_noise(burnt.shape[0], 1.9, 105)[..., None] * 0.7 + 0.2, 0, 1)
    ash = 0.62 * burnt.mean(-1, keepdims=True) * rgb("#f0eeea") + 0.18 * burnt
    surface("ashground", "burned_ground_01", ash * (1 - 0.6 * drift) + soil.mean(-1, keepdims=True) * rgb("#d8d5cf") * 0.62 * drift)
    road = scan("road_damaged")
    surface("ashroad", "road_damaged", (road.mean(-1, keepdims=True) * rgb("#e4e2de")) ** 0.9 * 0.95)
    bark = np.asarray(Image.open(SCANS / "bark_willow_diff.jpg").convert("RGB")).astype(float) / 255
    surface("charred", "bark_willow", (bark.mean(-1, keepdims=True) * rgb("#dcd9d6")) ** 1.1 * 1.5)


def worn(image, amount=0.5, seed=0):
    """Paint that has flaked and faded; what is missing becomes see-through."""
    pixels = np.asarray(image.convert("RGBA")).astype(float) / 255
    rng = np.random.default_rng(seed)
    high, wide = pixels.shape[:2]
    field = sum(ndimage.gaussian_filter(rng.standard_normal((high, wide)), s) * s for s in (1.2, 4, 14))
    field = (field - field.mean()) / field.std()
    pixels[..., 3] *= np.clip((field + 2.4 - 2.2 * amount) * 2.2, 0, 1)
    return Image.fromarray((pixels * 255).astype(np.uint8))


def ragrug(wide=3072, tall=2196, coils=17):
    """Strips torn from worn-out clothes, plaited and wound into an oval."""
    rng = np.random.default_rng(411)
    y, x = np.mgrid[0:tall, 0:wide].astype(float)
    x, y = (x + 0.5 - wide / 2) / (tall / 2), (y + 0.5 - tall / 2) / (tall / 2)
    straight = wide / tall - 1
    past = np.maximum(np.abs(x) - straight, 0)
    out = np.hypot(past, y)
    wound = np.clip(out, 0, 0.9999) * coils
    coil, across = np.floor(wound), wound % 1 - 0.5
    ring = (coil + 0.5) / coils
    quarter = np.pi / 2 * ring
    turn = np.arctan2(y, np.sign(x) * past) % (2 * np.pi)
    turn = np.where((x > 0) & (turn > np.pi), turn - 2 * np.pi, turn)
    along = np.where(x > straight, turn * ring, np.where(x < -straight, turn * ring + 2 * straight, np.where(y > 0, quarter + straight - x, 3 * quarter + 3 * straight + x)))
    whole = 4 * quarter + 4 * straight
    along = along / whole * np.round(whole / 0.345)
    cloths = [rgb(c) for c in ("#59604a", "#3f4a5a", "#8a8474", "#6e4236", "#4a4d3a", "#a39a85", "#34383c", "#75684a", "#5d6a74")]
    picks = [rng.permutation(len(cloths))[:3] for _ in range(coils + 1)]
    height, tone, strand = np.zeros_like(out), np.zeros((tall, wide, 3)), np.zeros_like(out)
    for k in range(3):
        phase = 2 * np.pi * (along + k / 3 + coil * 0.37)
        middle, over = 0.27 * np.sin(phase), 0.5 + 0.5 * np.cos(2 * phase)
        apart = (across - middle) / 0.235
        swell = np.sqrt(np.clip(1 - apart**2, 0, 1)) * (0.55 + 0.45 * over)
        colours = np.stack([cloths[picks[int(c)][k]] for c in range(coils + 1)])[coil.astype(int)]
        higher = swell > height
        height, strand = np.where(higher, swell, height), np.where(higher, apart * 9 + phase * 1.3 + k * 5, strand)
        tone = np.where(higher[..., None], colours, tone)
    fine = tiling_noise(4096, 0.7, 7)[:tall, :wide]
    threads = 0.5 + 0.5 * np.sin(strand * 4.2 + fine)
    worn_ = np.clip(tiling_noise(4096, 2.1, 12)[:tall, :wide] * 0.8 + 0.35, 0, 1)
    dusty = rgb("#7d776a")
    colour = tone * (0.46 + 0.86 * height[..., None]) * (0.88 + 0.16 * threads[..., None]) * (1 + 0.05 * fine[..., None])
    colour = colour * (1 - 0.22 * worn_[..., None]) + dusty * 0.22 * worn_[..., None] * (0.4 + 0.6 * height[..., None])
    relief = ndimage.gaussian_filter(height + 0.05 * threads, 1.2)
    dy, dx = np.gradient(relief * 16)
    normal = np.stack([-dx, dy, np.ones_like(dx)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    save("ragrug_diff.jpg", np.clip(colour, 0, 1))
    save("ragrug_nor.jpg", normal * 0.5 + 0.5)
    save("ragrug_rough.jpg", np.repeat((0.86 + 0.1 * (1 - height))[..., None], 3, -1))


def trefoil(d, x, y, r, ink):
    for k in range(3):
        a = -90 + 120 * k + 60
        d.pieslice((x - r, y - r, x + r, y + r), a - 30, a + 30, fill=ink)


def centred(d, x, y, words, face, ink):
    d.text((x, y), words, font=face, fill=ink, anchor="mm")


def signs():
    yellow, black = (208, 158, 28), (20, 19, 17)
    shelter = Image.new("RGB", (1024, 1280), yellow)
    d = ImageDraw.Draw(shelter)
    d.rounded_rectangle((26, 26, 998, 1254), 40, outline=black, width=12)
    d.ellipse((132, 80, 892, 840), fill=black)
    trefoil(d, 512, 460, 330, yellow)
    d.ellipse((452, 400, 572, 520), fill=black), d.ellipse((474, 422, 550, 498), fill=yellow)
    centred(d, 512, 960, "SHELTER", font(IMPACT, 210), black)
    centred(d, 512, 1140, "CAPACITY  2", font(DIN, 140), black)
    rng = np.random.default_rng(5)
    pixels = np.asarray(shelter.filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255
    stain = ndimage.gaussian_filter(rng.standard_normal(pixels.shape[:2]), (60, 5)) * 60
    chips = ndimage.gaussian_filter(rng.standard_normal(pixels.shape[:2]), 5) * 18 > 1.9
    pixels = pixels * (0.86 + 0.10 * np.clip(stain, -1, 1))[..., None] * rgb("#e6dccb")
    pixels[chips] = rgb("#5b3822") * (0.8 + 0.4 * rng.random((chips.sum(), 1)))
    save("sheltersign.jpg", np.clip(pixels, 0, 1))

    def stencil(name, wide, high, lines, ink=(226, 220, 200), amount=0.5, seed=1, arrow=False):
        image = Image.new("RGBA", (wide, high), (*ink, 0))
        d = ImageDraw.Draw(image)
        for y, size, words in lines:
            centred(d, wide / 2, y, words, font(DIN, size), (*ink, 235))
            box = d.textbbox((wide / 2, y), words, font=font(DIN, size), anchor="mm")
            for x in range(int(box[0]) + size // 3, int(box[2]), int(size * 0.44)):
                d.rectangle((x, box[1], x + max(3, size // 40), box[3]), fill=(*ink, 0))
        if arrow:
            d.line((wide - 70, high * 0.8, wide - 70, high * 0.3), fill=(*ink, 235), width=20), d.polygon(((wide - 112, high * 0.42), (wide - 70, high * 0.14), (wide - 28, high * 0.42)), fill=(*ink, 235))
        worn(image, amount, seed).save(OUT / f"{name}.png")

    stencil("sealed", 1024, 512, [(130, 190, "KEEP SEALED"), (330, 120, "TEST THE AIR FIRST")], (222, 200, 120), 0.45, 3)
    stencil("exit", 900, 256, [(128, 190, "SURFACE")], (222, 200, 120), 0.4, 6, arrow=True)
    hazard = np.zeros((128, 1024, 3))
    x, y = np.meshgrid(np.arange(1024), np.arange(128))
    band = ((x + y) // 64) % 2
    grime = 0.75 + 0.25 * np.clip(ndimage.gaussian_filter(np.random.default_rng(8).standard_normal((128, 1024)), 9) * 22, -1, 1)
    hazard[:] = np.where(band[..., None], rgb("#c3921f"), rgb("#1b1a18")) * grime[..., None]
    save("hazardband.jpg", np.clip(hazard, 0, 1))


def tally():
    """Four hundred and eleven days, five at a time."""
    image = Image.new("RGBA", (2048, 1024), (225, 222, 212, 0))
    d = ImageDraw.Draw(image)
    rng = np.random.default_rng(411)
    ink = lambda: (226, 223, 213, int(rng.uniform(150, 235)))
    for k in range(411):
        group, stroke = divmod(k, 5)
        column, row = group % 17, group // 17
        x, y = 60 + column * 116 + rng.normal(0, 2), 60 + row * 185 + rng.normal(0, 3)
        if stroke < 4:
            x += stroke * 19 + rng.normal(0, 1.6)
            d.line((x, y, x + rng.normal(0, 4), y + 118 + rng.normal(0, 7)), fill=ink(), width=int(rng.integers(4, 8)))
        else:
            d.line((x - 12, y + 100 + rng.normal(0, 6), x + 74, y + 18 + rng.normal(0, 6)), fill=ink(), width=int(rng.integers(4, 8)))
    worn(image.filter(ImageFilter.GaussianBlur(0.9)), 0.3, 9).save(OUT / "tally.png")


def papers():
    ink, red, pencil = (38, 36, 44), (150, 28, 22), (70, 68, 70)
    wide, high = 1536, 1100
    paper = Image.new("RGB", (wide, high), (206, 196, 168))
    rng = np.random.default_rng(12)
    field = ndimage.gaussian_filter(rng.standard_normal((high, wide)), 70)
    field /= np.abs(field).max()
    steps = np.floor(field * 9)
    edges = (np.abs(np.diff(steps, axis=0, prepend=steps[:1])) + np.abs(np.diff(steps, axis=1, prepend=steps[:, :1]))) > 0
    base = np.asarray(paper).astype(float)
    base[field < -0.42] = base[field < -0.42] * 0.55 + np.array([120, 146, 156]) * 0.45
    base[field > 0.3] = base[field > 0.3] * 0.8 + np.array([150, 158, 112]) * 0.2
    base[edges] = base[edges] * 0.6 + np.array([140, 100, 66]) * 0.4
    paper = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(paper)
    for x in range(0, wide, 128):
        d.line((x, 0, x, high), fill=(150, 140, 120), width=1)
    for y in range(0, high, 128):
        d.line((0, y, wide, y), fill=(150, 140, 120), width=1)
    route = [(90, 980), (260, 860), (430, 830), (560, 690), (760, 640), (900, 520), (1130, 470), (1250, 330), (1480, 250)]
    d.line(route, fill=(128, 66, 48), width=9, joint="curve"), d.line(route, fill=(214, 186, 150), width=4, joint="curve")
    for x, y in ((430, 830), (900, 520), (1250, 330)):
        d.line((x - 22, y - 22, x + 22, y + 22), fill=red, width=8), d.line((x - 22, y + 22, x + 22, y - 22), fill=red, width=8)
    d.ellipse((735, 615, 785, 665), outline=red, width=7)
    d.ellipse((340, 200, 720, 520), outline=red, width=6)
    for x, y, words in ((800, 650, "us"), (420, 330, "no water"), (930, 540, "burnt"), (1000, 780, "deer? (Oct)"), (1160, 250, "bridge down"), (1330, 200, "the coast")):
        d.text((x, y), words, font=font(HAND, 52), fill=red if x != 800 else ink)
    save("survivalmap.jpg", aged_paper(paper, 12))

    def sheet(name, title, rows, typed=True, size=(720, 960), seed=0):
        page = Image.new("RGB", size, (214, 207, 184))
        d = ImageDraw.Draw(page)
        d.text((48, 40), title, font=font(TYPED, 46), fill=ink)
        d.line((48, 104, size[0] - 48, 104), fill=ink, width=3)
        chance = np.random.default_rng(seed)
        for k, (left, right, crossed) in enumerate(rows):
            y = 128 + k * 52
            d.text((52, y), left, font=font(TYPED if typed else HAND, 34 if typed else 42), fill=ink if typed else pencil)
            d.text((size[0] - 60, y), right, font=font(HAND, 44), fill=red if crossed else pencil, anchor="ra")
            if crossed:
                d.line((48, y + 22 + chance.normal(0, 3), size[0] - 150, y + 24 + chance.normal(0, 3)), fill=red, width=4)
        pixels = np.asarray(page.filter(ImageFilter.GaussianBlur(0.6))).astype(float) / 255
        mottled = ndimage.gaussian_filter(chance.standard_normal(size[::-1]), 40) * 45
        save(f"{name}.jpg", np.clip(pixels * (0.95 + 0.05 * np.clip(mottled, -1, 1))[..., None], 0, 1))

    sheet("stocksheet", "STORES", [("Beans", "61", 0), ("Tomatoes", "38", 0), ("Sardines", "112", 0), ("Milk, long life", "9", 0), ("Peaches", "0", 1), ("Rice, kg", "14", 0), ("Water, l", "790", 0), ("Diesel, l", "46", 0), ("Filters", "2", 0), ("Batteries", "23", 0), ("Coffee", "0", 1), ("Candles", "31", 0), ("Matches", "4 boxes", 0)], seed=2)
    sheet("radiolog", "RADIO 6.925 MHz", [("day 3    voices, many", "", 0), ("day 19   same recording", "", 0), ("day 88   music!!", "", 0), ("day 89   nothing", "", 0), ("day 140  counting", "", 0), ("day 141  counting", "", 0), ("day 202  counting", "", 0), ("day 317  a child, laughing", "", 0), ("day 318  nothing", "", 0), ("day 410  someone knocked", "", 1)], typed=False, seed=3)
    sheet("airrules", "BEFORE YOU OPEN", [("1  Mask on", "", 0), ("2  Read the counter", "", 0), ("3  Look at the screen", "", 0), ("4  Listen at the door", "", 0), ("5  Turn the wheel", "", 0), ("6  Don't stay long", "", 0)], seed=4, size=(720, 540))


def labels():
    """Six tins' worth of label, one above the other, each going once round."""
    atlas = Image.new("RGB", (1024, 6 * 256))
    d = ImageDraw.Draw(atlas)
    designs = (("BEANS", "in tomato sauce", "#a8321f", "#f0dfb0"), ("PEACHES", "in syrup", "#d98a2b", "#fdf3d8"), ("PEAS", "garden", "#3f6b3a", "#f2ecd2"), ("CORN", "sweet", "#d9b23a", "#4a2f16"), ("STEW", "beef & barley", "#5a3420", "#ecd9b4"), ("SOUP", "chicken", "#27476b", "#f1e8d2"))
    for k, (name, below, ground, ink) in enumerate(designs):
        y = 256 * k
        d.rectangle((0, y, 1024, y + 256), fill=ground)
        d.rectangle((0, y + 14, 1024, y + 24), fill=ink), d.rectangle((0, y + 232, 1024, y + 242), fill=ink)
        for x in (256, 768):
            d.ellipse((x - 190, y + 36, x + 190, y + 220), outline=ink, width=5)
            centred(d, x, y + 112, name, font(IMPACT, 88), ink), centred(d, x, y + 182, below, font(TYPED, 34), ink)
    grime = 0.86 + 0.14 * np.clip(ndimage.gaussian_filter(RNG.standard_normal((1536, 1024)), 12) * 24, -1, 1)
    save("tinlabels.jpg", np.asarray(atlas).astype(float) / 255 * grime[..., None])
    dial = Image.new("RGB", (512, 512), (226, 221, 204))
    d = ImageDraw.Draw(dial)
    d.ellipse((6, 6, 506, 506), outline=(30, 30, 30), width=8)
    d.arc((60, 60, 452, 452), 10, 45, fill=(170, 30, 24), width=26)
    for k in range(11):
        a = math.radians(135 + 27 * k)
        d.line((256 + 196 * math.cos(a), 256 + 196 * math.sin(a), 256 + 158 * math.cos(a), 256 + 158 * math.sin(a)), fill=(25, 25, 25), width=7)
        centred(d, 256 + 122 * math.cos(a), 256 + 122 * math.sin(a), str(k), font(DIN, 50), (25, 25, 25))
    centred(d, 256, 372, "bar", font(DIN, 46), (25, 25, 25))
    d.line((256 - 18, 256 + 34, 256 + 70, 256 - 130), fill=(170, 30, 24), width=9), d.ellipse((234, 234, 278, 278), fill=(25, 25, 25))
    save("gaugedial.jpg", np.asarray(dial.filter(ImageFilter.GaussianBlur(0.7))).astype(float) / 255 * rgb("#ece2cc"))


if __name__ == "__main__":
    surfaces(), signs(), tally(), papers(), labels(), ragrug()
