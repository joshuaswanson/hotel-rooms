"""Marble floors of interlocking animals, cut with a chisel's bevel and engraved, and one that grows from plain hexagons into lizards."""

import math

import numpy as np
from make_textures import OUT, save, save_normal, tiling_noise
from PIL import Image, ImageDraw
from scipy import ndimage
from tessellate import THIRD, Tiling, turn

STONES = {
    "ivory": ((0.86, 0.82, 0.73), (0.60, 0.53, 0.43)),
    "jet": ((0.075, 0.075, 0.082), (0.52, 0.50, 0.46)),
    "verde": ((0.155, 0.235, 0.190), (0.52, 0.60, 0.50)),
    "rosso": ((0.46, 0.165, 0.105), (0.78, 0.55, 0.44)),
    "giallo": ((0.72, 0.52, 0.27), (0.42, 0.25, 0.12)),
    "bardiglio": ((0.36, 0.41, 0.46), (0.68, 0.71, 0.73)),
}
STONES |= {"holly": ((0.68, 0.55, 0.36), (0.50, 0.38, 0.22)), "ebony": ((0.050, 0.040, 0.034), (0.16, 0.12, 0.09)), "pear": ((0.40, 0.215, 0.115), (0.26, 0.13, 0.06)), "sheet": ((0.80, 0.77, 0.69), (0.78, 0.75, 0.67)), "lead": ((0.60, 0.58, 0.53), (0.58, 0.56, 0.51)), "graphite": ((0.36, 0.35, 0.33), (0.34, 0.33, 0.31))}
PALE = ((0.80, 0.785, 0.745), (0.70, 0.685, 0.65), (0.60, 0.59, 0.565))
SLAB = 2048


def slab():
    """How strongly veined a sawn face of marble is, and how cloudy."""
    field = tiling_noise(SLAB, 2.6, 301) + 0.5 * tiling_noise(SLAB, 1.9, 302)
    vein = np.exp(-np.abs(field) / (np.hypot(*np.gradient(field)) + 1e-4) / 2.6) * np.clip(0.4 + 0.6 * tiling_noise(SLAB, 1.8, 303), 0, 1)
    fine = tiling_noise(SLAB, 2.2, 304, 6)
    return np.clip(vein + 0.45 * np.exp(-np.abs(fine) / (np.hypot(*np.gradient(fine)) + 1e-4) / 1.5) * np.clip(tiling_noise(SLAB, 1.7, 305), 0, 1), 0, 1).astype(np.float32), tiling_noise(SLAB, 1.7, 306).astype(np.float32)


VEINS, CLOUDS = slab()


def key_of(z):
    """The same number for the same tile in whichever picture it lies."""
    return (round(z.real * 50) * 73 + round(z.imag * 50) * 1021) % 4096


class Sheet:
    """A picture of part of the floor, `wide` by `tall` metres from its bottom left corner `at`."""

    def __init__(self, at, wide, tall, density, wraps):
        self.at, self.scale, self.wraps, self.over = at, density, wraps, 2
        self.size = round(wide * density), round(tall * density)
        big = (self.size[0] * 2, self.size[1] * 2)
        self.tiles, self.cuts, self.tint = Image.new("I", big, 0), Image.new("L", big, 0), []
        self.fill, self.cut = ImageDraw.Draw(self.tiles), ImageDraw.Draw(self.cuts)
        self.count, self.keys = 0, [0]

    def spots(self, z):
        q = (np.atleast_1d(z) - self.at) * self.scale * 2
        return list(zip(q.real, self.size[1] * 2 - q.imag))

    def lay(self, outline, colour, lines=(), dots=(), deep=255, key=0):
        points = self.spots(outline)
        if max(p[0] for p in points) < 0 or max(p[1] for p in points) < 0 or min(p[0] for p in points) > self.size[0] * 2 or min(p[1] for p in points) > self.size[1] * 2:
            return
        self.count += 1
        self.tint.append(colour)
        self.keys.append(key)
        self.fill.polygon(points, fill=self.count)
        if deep < 6:
            return
        for wide, line in lines:
            self.cut.line(self.spots(line), fill=deep, width=max(2, round(wide * self.scale * 2)), joint="curve")
        for r, spot in dots:
            (x, y), r = self.spots(spot)[0], r * self.scale * 2
            self.cut.ellipse((x - r, y - r, x + r, y + r), fill=deep)

    def finish(self, name):
        tiles, mode = np.asarray(self.tiles), "wrap" if self.wraps else "nearest"
        edge = np.zeros(tiles.shape, bool)
        for axis in (0, 1):
            edge |= tiles != np.roll(tiles, 1, axis)
        if not self.wraps:
            edge[0], edge[:, 0] = False, False
        pad = 24
        away = ndimage.distance_transform_edt(~np.pad(edge, pad, mode="wrap" if self.wraps else "edge"))[pad:-pad, pad:-pad] / (2 * self.scale) * 1000
        rng = np.random.default_rng(5)
        h, w = tiles.shape
        y, x = np.mgrid[0:h, 0:w]
        k = np.array(self.keys)[tiles]
        x, y = x + round(self.at.real * self.scale * 2), y - round(self.at.imag * self.scale * 2)
        shift, flip = rng.integers(0, SLAB, (4096, 2)), rng.random(4096)
        half = 1 if self.scale > 700 else 2
        ys, xs = (y * half // 2 + shift[k, 0]) % SLAB, (x * half // 2 + shift[k, 1]) % SLAB
        swap = flip[k] > 0.5
        ys, xs = np.where(swap, xs, ys), np.where(swap, ys, xs)
        vein, cloud = VEINS[ys, xs], CLOUDS[ys, xs]
        ground = np.array([(0.1, 0.1, 0.1)] + [c[0] for c in self.tint], np.float32)[tiles]
        marked = np.array([(0.1, 0.1, 0.1)] + [c[1] for c in self.tint], np.float32)[tiles]
        shade = 1 + 0.05 * (rng.random(4096)[k] - 0.5) * 2 + 0.045 * cloud
        colour = ground * shade[..., None]
        colour += (marked - colour) * (0.42 * vein)[..., None]
        cut = ndimage.gaussian_filter(np.asarray(self.cuts, np.float32) / 255, 0.8, mode=mode)
        light = ground.mean(-1) > 0.3
        ink = np.where(light[..., None], ground * 0.16, ground + (0.80 - ground) * 0.66)
        colour += (ink - colour) * (0.92 * cut)[..., None]
        joint = np.clip(1.35 - away / 0.9, 0, 1)
        colour += (np.array((0.13, 0.12, 0.105), np.float32) - colour) * (0.9 * joint)[..., None]
        bevel = np.clip(away / 3.2, 0, 1)
        height = np.sqrt(np.clip(1 - (1 - bevel) ** 2, 0, 1)) * 1.7 - 0.8 * cut
        rough = 0.17 + 0.05 * vein + 0.02 * cloud + 0.55 * joint + 0.38 * cut
        small = lambda a: a.reshape(h // 2, 2, w // 2, 2, *a.shape[2:]).mean((1, 3))
        save(f"{name}_diff.jpg", np.clip(small(colour), 0, 1))
        save(f"{name}_rough.jpg", np.clip(small(rough), 0, 1))
        save_normal(f"{name}_nor.jpg", small(height).astype(np.float64), self.scale / 1000 * 0.8)
        print(name, self.size)


def inlay(name, beast, size, stones, across):
    """`size` is the length of the animal's own unit in metres, `across` how many times the pattern goes into the picture's width."""
    tiling = Tiling(beast, size)
    bend = tiling.shear(2.6 * size)
    wide, tall = tiling.oblong
    sheet = Sheet(0j, wide * across, tall, 2048 / max(wide * across, tall), True)
    for by, shift, colour in tiling.over(1.5 * math.hypot(wide * across, tall)):
        put = lambda z: bend(z * by + shift)
        centre = put(tiling.outline).mean()
        centre = complex(centre.real % (wide * across), centre.imag % tall)
        sheet.lay(put(tiling.outline), STONES[stones[colour]], [(w, put(line)) for w, line in tiling.lines], [(r, put(d)) for r, d in tiling.dots], key=key_of(centre))
    sheet.finish(name)
    return wide * across, tall


GROW = (1.0, 5.2)


def grown(z):
    """How much of a lizard the floor is there. It starts plain at the hotel's door."""
    u = z.real + 0.5 * math.sin(z.imag * 1.3) + 0.35 * math.sin(z.imag * 2.9 + 1)
    t = min(max((u - GROW[0]) / (GROW[1] - GROW[0]), 0), 1)
    return t * t * (3 - 2 * t)


def development(name, at, wide, tall, density):
    tiling = Tiling("lizard", LIZARD)
    bend = tiling.shear(2.6 * LIZARD)
    a, b, c = tiling.split
    t, n = tiling.outline, len(tiling.outline)
    centres = tiling.centres
    corners = [(0, a, 0), (2 * a, b, 1), (2 * a + 2 * b, c, 2)]
    middle = sum(centres) / 3
    sheet = Sheet(at, wide, tall, density, False)
    square = [centres[k] - middle for k in range(3)]
    plain = {}
    for k in range(3):
        plain[k] = middle - square[(k + 1) % 3]
    for by, shift, colour in tiling.over(16):
        put = lambda z: z * by + shift
        if not (-1.5 < bend(put(middle)).real - at.real < wide + 1.5 and -1.5 < bend(put(middle)).imag - at.imag < tall + 1.5):
            continue
        outline = []
        for start, count, k in corners:
            first, centre, last = put(t[start]), put(centres[k]), put(t[(start + 2 * count) % n])
            flat_first, flat_last = put(plain[k]), put(plain[(k + 1) % 3])
            for j in range(2 * count):
                early = j < count
                edge, share = (flat_first, 1 - j / count) if early else (flat_last, j / count - 1)
                g = grown(bend(edge))
                straight = centre + (edge - centre) * share
                outline.append(straight + (put(t[start + j]) - straight) * g)
        g = grown(bend(put(middle)))
        mix = [tuple(np.array(PALE[colour][:3]) * (1 - g) + np.array(STONES[STONE_OF["lizard"][colour]][0]) * g), STONES[STONE_OF["lizard"][colour]][1]]
        deep = int(255 * min(max((g - 0.42) / 0.45, 0), 1))
        sheet.lay(bend(np.array(outline)), mix, [(w, bend(put(line))) for w, line in tiling.lines], [(r, bend(put(d))) for r, d in tiling.dots], deep, key_of(bend(put(middle))))
    sheet.finish(name)


STONE_OF = {"lizard": ("ivory", "verde", "rosso")}

if __name__ == "__main__":
    import json

    sizes = {
        "tilelizard": inlay("tilelizard", "lizard", LIZARD, STONE_OF["lizard"], 2),
        "tilegoose": inlay("tilegoose", "goose", 0.74, ("ivory", "jet", "bardiglio"), 1),
        "tilefish": inlay("tilefish", "fish", 0.62, ("bardiglio", "ivory", "giallo"), 1),
        "tilenewt": inlay("tilenewt", "newt", 0.60, ("ivory", "jet", "rosso"), 1),
        "tileswan": inlay("tileswan", "swan", 0.40, ("ivory", "jet", "bardiglio"), 1),
        "marquetry": inlay("marquetry", "swan", 0.40, ("holly", "ebony", "pear"), 1),
        "drawnlizard": inlay("drawnlizard", "lizard", LIZARD, ("sheet", "lead", "graphite"), 2),
        "tilegecko": inlay("tilegecko", "gecko", 0.60, ("giallo", "verde", "ivory"), 1),
    }
    (OUT / "halltiles.json").write_text(json.dumps(sizes))
    for k in range(2):
        development(f"tilegrow{k}", complex(0, -4.2 + 4.2 * k), 5.6, 4.2, 4096 / 5.6)
