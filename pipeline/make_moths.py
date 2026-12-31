"""Museum photographs of rainforest moths, cut out for the ones that fly and laid out for the ones that are pinned.

Needs opencv: uv run --no-project --with opencv-python-headless,numpy,pillow python pipeline/make_moths.py
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from fetch_assets import ASSETS, get
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = ASSETS.parent
ETH, YALE = "https://nahima.ethz.ch/api/v1/eas/download", "https://images.collections.yale.edu/iiif/2/ypm:{}/full/!1920,1920/0/default.jpg"
# name: address, the part of the photograph to use, wingspan in centimetres, what the label says
MOTHS = {
    "rothschildia": (f"{ETH}/825262/0e6ab538fff29165e84973d650ab2ac79c7de475b5551aa12d8d3cb767334919/original.jpg", None, 11, "Rothschildia lebeau"),
    "morpho": ("https://media01.symbiota.org/media/ecdysis/DMNS_Ento/ZE.137/ZE.137508%20Nymphalidae%20Morpho%20menelaus%20dorsal.jpg", None, 13, "Morpho menelaus"),
    "witch": (f"{ETH}/821145/c3a809d30b8f3f041830165651e5bd0c742066528ce6a42f6a44cfa7c20d542f/original.jpg", None, 15, "Ascalapha odorata"),
    "agrippina": (f"{ETH}/817858/43836cd0e1c5891902c7cea1d0ab83764943aa7b2d97c12e01d0eee6cca153f7/original.jpg", None, 27, "Thysania agrippina"),
    "zenobia": (f"{ETH}/857034/910ee5d880c7f69adcd24636a35e65a72168002037ba028fb793e611d3cdad05/original.jpg", None, 12, "Thysania zenobia"),
    "eumorpha": ("https://data.nhm.ac.uk/media/677017df-2b80-4b0f-b387-8a4f4b9c25fe", (0, 0.215, 0.82, 0.93), 9.5, "Eumorpha fasciatus"),
    "tersa": (f"{ETH}/859320/78aa712cb61f74841fa1290293086378d8db5557f93f4f77223e7c6b9bcfba0c/original.jpg", None, 7.5, "Xylophanes tersa"),
    "metzli": ("https://media01.symbiota.org/media/scan/DMNS_Ento/ZE117/ZE117912-dorsal_1581538391_lg.jpg", (0, 0, 1, 0.9), 10, "Automeris metzli"),
    "eacles": (f"{ETH}/851995/44a47f920d22c034cddc72ae223a403b8e38a3691a272eb2c8f8f9d5578bdb8a/original.jpg", None, 13, "Eacles imperialis"),
    "urania": (f"{ETH}/810269/08b453b69c8f8fe81484b031e5ef75af423b3109541ce53d9a65b712c939ada9/original.jpg", None, 8, "Urania fulgens"),
    "utetheisa": (f"{ETH}/858455/969696a39b70b41188e46fb854061b942aa8d55c642914d6c8a793038a82057c/original.jpg", None, 4.5, "Utetheisa ornatrix"),
    "hypercompe": (f"{ETH}/880034/3544e22668aca12f542da628716649eb2d5b8efc1cd8a4aa9689c6a423b5aa83/original.jpg", None, 7, "Hypercompe scribonia"),
    "protambulyx": (YALE.format("ba86ea9a-a72b-4cb8-a755-e19309208776"), None, 11, "Protambulyx strigilis"),
    "arsenura": (f"{ETH}/870953/4f01f8678d9430f5678c0285b1cd2242f0a5d7c06fe08eb3aeaf5271a47c9162/original.jpg", None, 12, "Arsenura armida"),
    "composia": (YALE.format("dcc697e1-8623-44a4-9569-7cebe44d75df"), None, 5.5, "Composia fidelissima"),
    "io": (f"{ETH}/839515/6a5b89aa25e359e8f26c4a275795e77cd61f2621523065aaf05e79f6040ed7e9/original.jpg", None, 7.5, "Automeris io"),
}
# Backgrounds that show between the wings, by how grey and how light they are.
SHOWS_THROUGH = {"metzli": (5, 105), "eumorpha": (4, 205), "morpho": (9, 150)}
BOARDS = {"a": (1, ["agrippina"]), "b": (2, ["rothschildia", "eacles", "arsenura", "metzli"]), "c": (3, ["eumorpha", "utetheisa", "tersa", "protambulyx", "composia", "hypercompe"]), "d": (2, ["morpho", "witch", "io", "urania", "zenobia", "eumorpha"])}
CELL, DENSITY = 512, 42


def patches(mask):
    return cv2.connectedComponentsWithStats(mask.astype(np.uint8))[:3]


def cut(name):
    raw = ASSETS / "station" / "raw" / f"{name}.jpg"
    get(MOTHS[name][0], raw)
    image = cv2.imread(str(raw))
    height, width = image.shape[:2]
    if crop := MOTHS[name][1]:
        image = image[int(crop[1] * height) : int(crop[3] * height), int(crop[0] * width) : int(crop[2] * width)]
    shrink = min(1, 1400 / max(image.shape[:2]))
    image = cv2.resize(image, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
    height, width = image.shape[:2]
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    rim = np.ones((height, width), bool)
    border = max(6, width // 80)
    rim[border:-border, border:-border] = False
    y, x = np.mgrid[0:height, 0:width] / np.array([height, width])[:, None, None] - 0.5
    terms = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1)
    backdrop = terms @ np.linalg.lstsq(terms[rim], lab[rim], rcond=None)[0]
    apart = np.linalg.norm((lab - backdrop) * [0.7, 1.4, 1.4], axis=-1)
    mask = np.full((height, width), cv2.GC_PR_BGD, np.uint8)
    mask[apart > 16], mask[apart > 38], mask[(apart < 5) | rim] = cv2.GC_PR_FGD, cv2.GC_FGD, cv2.GC_BGD
    cv2.grabCut(image, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    solid = cv2.morphologyEx(((mask == 1) | (mask == 3)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if name in SHOWS_THROUGH:
        grey, light = SHOWS_THROUGH[name]
        plain = (np.linalg.norm((lab - backdrop)[..., 1:], axis=-1) < grey) & (lab[..., 0] > light)
        count, label, stats = patches(cv2.morphologyEx(plain.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)))
        for k in range(1, count):
            if stats[k, 4] > 0.0015 * width * height:
                solid[label == k] = 0
    _, label, stats = patches(solid)
    solid = (label == 1 + np.argmax(stats[1:, 4])).astype(np.uint8)
    count, label, stats = patches(1 - solid)
    for k in range(1, count):
        if stats[k, 4] < (0.0008 if name in SHOWS_THROUGH else 0.004) * width * height:
            solid[label == k] = 1
    alpha = cv2.GaussianBlur(cv2.erode(solid, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)
    core = (alpha > 0.9).astype(np.uint8)
    _, nearest = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    index = np.zeros(nearest.max() + 1, int)
    ys, xs = np.nonzero(core)
    index[nearest[ys, xs]] = ys * width + xs
    colour = image.reshape(-1, 3)[index[nearest]]
    left, top, wide, tall = cv2.boundingRect(solid)
    box = colour[top : top + tall, left : left + wide], (alpha * 255).astype(np.uint8)[top : top + tall, left : left + wide]
    return np.dstack(box)[..., [2, 1, 0, 3]]


def body_line(picture):
    """The column about which the wings mirror each other best."""
    small = cv2.resize(picture[..., 3], (200, 120), interpolation=cv2.INTER_AREA).astype(float)
    def differs(c):
        reach = min(c, 200 - c)
        return np.abs(small[:, c - reach : c] - small[:, c : c + reach][:, ::-1]).sum() + small[:, : c - reach].sum() + small[:, c + reach :].sum()
    return min(range(70, 130), key=differs) / 200


def atlas(pictures):
    """Each moth centred on its body, filling the width of its cell."""
    sheet, sizes = np.zeros((4 * CELL, 4 * CELL, 4), np.uint8), []
    for index, (name, picture) in enumerate(pictures.items()):
        height, width = picture.shape[:2]
        middle = body_line(picture) * width
        half = max(middle, width - middle, height / 2) + 6
        fit = CELL / 2 / half
        placed = cv2.warpAffine(picture, np.float32([[fit, 0, CELL / 2 - middle * fit], [0, fit, CELL / 2 - height / 2 * fit]]), (CELL, CELL), flags=cv2.INTER_AREA)
        row, column = divmod(index, 4)
        sheet[row * CELL : (row + 1) * CELL, column * CELL : (column + 1) * CELL] = placed
        sizes.append(round(MOTHS[name][2] / 100 * 2 * half / width, 4))
    return sheet, sizes


def board(columns, names, pictures):
    serif = ImageFont.truetype("/System/Library/Fonts/Supplemental/Baskerville.ttc", 25)
    small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Baskerville.ttc", 17)
    chance = np.random.default_rng(len(names))
    cells = []
    for name in names:
        picture = Image.fromarray(pictures[name])
        scale = MOTHS[name][2] * DENSITY / picture.width
        cells.append(picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.LANCZOS))
    wide = [max(c.width for c in cells[k::columns]) + 70 for k in range(columns)]
    tall = [max(c.height for c in cells[k : k + columns]) + 130 for k in range(0, len(cells), columns)]
    paper = Image.new("RGB", (sum(wide) + 60, sum(tall) + 60), (214, 203, 178))
    mottle = Image.fromarray((128 + 16 * chance.standard_normal((paper.height // 24, paper.width // 24))).clip(0, 255).astype(np.uint8)).resize(paper.size, Image.BICUBIC)
    paper = Image.blend(paper, Image.merge("RGB", [mottle] * 3), 0.10)
    draw = ImageDraw.Draw(paper)
    for k, (name, picture) in enumerate(zip(names, cells)):
        row, column = divmod(k, columns)
        x = 30 + sum(wide[:column]) + (wide[column] - picture.width) // 2
        y = 34 + sum(tall[:row]) + (tall[row] - 100 - picture.height) // 2
        for shift, blur, strength in ((16, 12, 0.55), (5, 4, 0.5)):
            shade = Image.new("L", paper.size, 0)
            shade.paste(picture.getchannel("A").point(lambda a: int(a * strength)), (x + shift // 2, y + shift))
            paper.paste((46, 36, 24), mask=shade.filter(ImageFilter.GaussianBlur(blur)))
        paper.paste(picture, (x, y), picture)
        text, below = MOTHS[name][3], 34 + sum(tall[: row + 1]) - 78
        middle = 30 + sum(wide[:column]) + wide[column] // 2 + int(chance.integers(-6, 6))
        width = max(150, draw.textlength(text, serif) + 26)
        draw.rectangle((middle - width / 2 + 3, below + 4, middle + width / 2 + 3, below + 60), fill=(150, 138, 112))
        draw.rectangle((middle - width / 2, below, middle + width / 2, below + 56), fill=(238, 231, 212), outline=(120, 104, 80))
        draw.text((middle, below + 19), text, fill=(38, 28, 20), font=serif, anchor="mm")
        draw.text((middle, below + 42), f"{chance.integers(2, 28)}.{['ii', 'iii', 'x', 'xi'][chance.integers(4)]}.{chance.integers(1931, 1958)}", fill=(70, 54, 38), font=small, anchor="mm")
    return paper


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        pictures = dict(zip(MOTHS, pool.map(cut, MOTHS)))
    sheet, sizes = atlas(pictures)
    folder = ROOT / "public" / "station"
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(folder / "moths.webp", quality=88, method=6, exact=True)
    (folder / "moths.json").write_text(json.dumps(sizes))
    for letter, (columns, names) in BOARDS.items():
        picture = board(columns, names, pictures)
        picture.save(ROOT / "assets" / "generated" / f"specimens_{letter}.jpg", quality=92)
        print(letter, picture.size)
