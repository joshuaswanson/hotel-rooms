"""Paint the hideout's rotting walls, ceiling and floor, and the papers left behind in it."""

# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///

import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from make_textures import SCANS, blend, rgb, save, save_normal, tiling_noise
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from ruin_plan import CAVE_IN, DEPTH, HALF, HOLES, TALL, floorboards, hole
from scipy import ndimage

DENSITY = 568
HAND = str(Path(__file__).resolve().parent.parent / "assets/press/handwriting.ttf")
BLOOD = np.array([0.105, 0.012, 0.008])


def field(shape, falloff, seed, cell=1.0, origin=(0, 0)):
    """Noise covering any rectangle; neighbours sharing a seed join when `origin` is their first pixel in the whole surface."""
    side = 1024
    y, x = np.mgrid[origin[0] : origin[0] + shape[0], origin[1] : origin[1] + shape[1]].astype(np.float32) / cell
    look = lambda tag, down, along: ndimage.map_coordinates(tiling_noise(side, falloff, tag), [down % side, along % side], order=1, mode="wrap")
    return (look(seed, y, x) + look(seed + 7919, 0.788 * y + 0.391 * x, 0.788 * x - 0.391 * y)) / math.sqrt(2)


def scan(name, shape, metres, channel="diff", origin=(0, 0)):
    image = Image.open(SCANS / f"{name}_{channel}.jpg").convert("RGB")
    size = round(metres * DENSITY)
    tile = np.asarray(image.resize((size, size), Image.LANCZOS)).astype(np.float32) / 255
    tile = np.roll(tile, (-origin[0], -origin[1]), axis=(0, 1))
    return np.tile(tile, (shape[0] // size + 1, shape[1] // size + 1, 1))[: shape[0], : shape[1]]


def step(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def ink(shape, draw_fn, blur=0.0):
    canvas = Image.new("L", (shape[1], shape[0]), 0)
    draw_fn(ImageDraw.Draw(canvas))
    return np.asarray(canvas.filter(ImageFilter.GaussianBlur(blur)) if blur else canvas).astype(np.float32) / 255


def paper(shape, u, z):
    """Faded damask: ogee trellis with a flower in each diamond, on tea-brown stripes."""
    ground, figure, line = rgb("#8d8a6c"), rgb("#6f7359"), rgb("#a39a78")
    w, h = 0.27, 0.42
    row = np.floor(z / (h / 2))
    a = ((u / w + 0.5 * (row % 2)) % 1) - 0.5
    b = ((z / (h / 2)) % 1) - 0.5
    ogee = np.abs(np.abs(a) + 0.5 * np.abs(b) - 0.36 + 0.03 * np.sin(b * 12.6))
    r, t = np.hypot(a * w, b * h * 0.42), np.arctan2(b * h * 0.42, a * w)
    petals = step(0.004, -0.004, r - 0.05 * (0.68 + 0.32 * np.cos(6 * t)))
    heart = step(0.003, -0.003, r - 0.013)
    leaves = step(0.004, -0.004, np.abs(r - 0.068) - 0.006 * (1 + np.cos(4 * t + 0.8)))
    colour = np.broadcast_to(ground, (*shape, 3)).copy()
    colour *= (0.94 + 0.06 * np.sign(np.sin(u / w * math.tau)))[..., None]
    for mask, tone in ((step(0.05, 0.028, ogee), figure), (step(0.018, 0.008, ogee), line), (leaves, figure), (petals, rgb("#7c5f4c")), (heart, line)):
        colour = blend(colour, tone, mask * 0.85)
    return colour


def drips(shape, starts, length, seed, width=2.2):
    rng = random.Random(seed)
    def draw(pen):
        for x, y in starts:
            run, w = length * rng.uniform(0.2, 1) ** 1.6, width * rng.uniform(0.5, 1.2)
            sway = rng.uniform(0, 9)
            last = max(24, round(run / 1.5))
            points = [(x + 1.5 * math.sin(3.1 * k / last + sway), y + run * k / last) for k in range(last + 1)]
            for k, (px, py) in enumerate(points):
                r = w * (1 - 0.55 * k / last) + (w * 0.55 if k == last else 0)
                pen.ellipse((px - r, py - r, px + r, py + r * 1.4), fill=255)
            pen.line(points, fill=255, width=max(1, round(w)))
    return ink(shape, draw, 0.7)


STROKES = {
    "S": [((0.86, 0.13), (0.55, -0.03), (0.16, 0.17), (0.3, 0.42), (0.72, 0.58), (0.8, 0.86), (0.4, 1.04), (0.02, 0.83))],
    "T": [((-0.06, 0.07), (0.5, 0.02), (1.06, -0.05)), ((0.53, -0.04), (0.47, 0.5), (0.55, 1.13))],
    "A": [((0.52, -0.08), (0.27, 0.5), (-0.03, 1.07)), ((0.5, -0.04), (0.72, 0.5), (0.98, 1.12)), ((0.1, 0.69), (0.5, 0.62), (0.96, 0.6))],
    "Y": [((-0.02, -0.05), (0.24, 0.26), (0.5, 0.52)), ((1.02, -0.1), (0.7, 0.34), (0.3, 1.16))],
    "Q": [((0.6, 0.0), (0.14, 0.14), (0.0, 0.58), (0.3, 0.98), (0.78, 0.86), (0.94, 0.4), (0.68, 0.05), (0.42, 0.04)), ((0.52, 0.66), (0.8, 0.93), (1.14, 1.22))],
    "U": [((0.03, -0.07), (0.02, 0.5), (0.16, 0.92), (0.52, 1.02), (0.84, 0.82), (0.93, 0.4), (0.96, -0.1))],
    "I": [((0.55, -0.06), (0.44, 0.5), (0.52, 1.1))],
    "E": [((0.12, -0.05), (0.06, 0.5), (0.1, 1.06)), ((0.04, 0.03), (0.5, 0.0), (0.98, -0.07)), ((0.06, 0.5), (0.42, 0.5), (0.76, 0.43)), ((0.04, 1.02), (0.5, 1.0), (1.02, 1.07))],
}
"""Capitals as the hand makes them, across and down a unit box."""


def smeared(shape, words, seed, dripping):
    """Words dragged on to a wall with wet fingers. Each is (text, (across, top), tall)."""
    rng, starts = random.Random(seed), []
    wet = Image.new("L", (shape[1], shape[0]), 0)
    pen = ImageDraw.Draw(wet)

    def along(points, t):
        t *= len(points) - 1
        k = min(int(t), len(points) - 2)
        p0, p1, p2, p3 = (points[max(0, min(len(points) - 1, k + d))] for d in (-1, 0, 1, 2))
        f = t - k
        return [0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3) for a, b, c, d in zip(p0, p1, p2, p3)]

    for text, (across, top), tall in words:
        x, high = across * DENSITY, tall * DENSITY
        for mark in text:
            size, wide = high * rng.uniform(0.9, 1.16), high * (0.2 if mark == "I" else rng.uniform(0.46, 0.58))
            y, lean = shape[0] - top * DENSITY + rng.uniform(-0.07, 0.07) * high, rng.uniform(-0.12, 0.1)
            for stroke in STROKES[mark]:
                points = [(x + px * wide - lean * py * size + rng.uniform(-0.02, 0.02) * high, y + py * size + rng.uniform(-0.02, 0.02) * high) for px, py in stroke]
                fingers = [(offset * 0.03 * high, rng.uniform(0.013, 0.021) * high, rng.uniform(0.0, 0.07), rng.uniform(0.86, 1.03), rng.uniform(0, 9)) for offset in (-1.05, -0.1, 0.95)]
                steps = 260
                for i in range(steps):
                    t = i / (steps - 1)
                    (ax, ay), (bx, by) = along(points, max(0, t - 0.01)), along(points, min(1, t + 0.01))
                    far = math.hypot(bx - ax, by - ay) or 1
                    nx, ny = -(by - ay) / far, (bx - ax) / far
                    for offset, thick, begin, end, phase in fingers:
                        if not begin <= t <= end:
                            continue
                        press = (1.25 - 0.62 * t) * (0.82 + 0.18 * math.sin(t * 17 + phase)) * min(1, (end - t) / 0.12 + 0.18)
                        spread = offset * (1 + 0.35 * math.sin(t * 5 + phase))
                        cx, cy, r = (ax + bx) / 2 + nx * spread, (ay + by) / 2 + ny * spread, thick * press
                        pen.ellipse((cx - r, cy - r, cx + r, cy + r), fill=round(255 * (1 - 0.42 * t)))
                for _ in range(rng.choice((1, 2, 2, 3))):
                    starts.append(tuple(along(points, rng.uniform(0.02, 0.7))))
            for _ in range(rng.randint(3, 8)):
                angle, away, r = rng.uniform(0, 6.28), high * rng.uniform(0.1, 0.75), high * rng.uniform(0.002, 0.011)
                cx, cy = x + wide / 2 + away * math.cos(angle), y + size / 2 + away * math.sin(angle)
                pen.ellipse((cx - r, cy - r * 1.3, cx + r, cy + r * 1.3), fill=230)
            x += wide + high * rng.uniform(0.13, 0.2)
    solid = np.asarray(wet.filter(ImageFilter.GaussianBlur(1.1))).astype(np.float32) / 255
    dry = field(shape, 0.8, seed + 40, 0.45)
    painted = step(0.2, 0.55, solid + 0.13 * dry * (1.25 - solid)) * (0.62 + 0.38 * solid)
    return np.maximum(painted, drips(shape, starts, dripping * DENSITY, seed, 2.8) * 0.92)


def tallies(shape, at, count, seed):
    """Days scratched into the wall in fives."""
    rng = random.Random(seed)
    def draw(pen):
        for day in range(count):
            five, one = divmod(day, 5)
            column, row = five % 6, five // 6
            x = (at[0] + column * 0.135 + (0.023 * one if one < 4 else -0.012)) * DENSITY
            y = shape[0] - (at[1] - row * 0.125) * DENSITY
            j = lambda: rng.uniform(-3, 3)
            if one < 4:
                pen.line([(x + j(), y + j()), (x + j(), y - 0.082 * DENSITY + j())], fill=255, width=4)
            else:
                pen.line([(x + j(), y - 0.014 * DENSITY + j()), (x + 0.105 * DENSITY + j(), y - 0.068 * DENSITY + j())], fill=255, width=4)
    return ink(shape, draw, 0.6)


def rot(colour, height, shape, metres, seed, origin):
    """Water, soot, mould and dirt, shared by every surface."""
    u, z = metres
    big, mid, fine = field(shape, 1.9, seed, 1.4, origin), field(shape, 1.4, seed + 1, 0.9, origin), field(shape, 0.8, seed + 2, 0.6, origin)
    reach = 0.38 + 0.34 * field((1, shape[1]), 1.6, seed + 3, 1.2, origin)[0] + 0.1 * field((1, shape[1]), 1.0, seed + 4, 0.4, origin)[0]
    fall = (TALL - z) - np.maximum(reach, 0.04)[None, :] * 1.5
    level = fall + 0.05 * mid
    wet = step(0.06, -0.1, level)
    ring = np.exp(-((level / 0.022) ** 2)) + 0.6 * np.exp(-(((level + 0.13) / 0.018) ** 2))
    colour = colour * (1 - (0.34 * wet)[..., None] * np.array([0.6, 0.85, 1.15]))
    colour = blend(colour, rgb("#5a3f21"), np.clip(ring * 0.5, 0, 0.55))
    streak = np.asarray(ndimage.uniform_filter1d(field(shape, 0.9, seed + 6, 0.45, origin), 260, axis=0, mode="nearest"))
    colour *= (1 - 0.32 * step(0.28, 0.85, streak) * step(2.3, 0.2, TALL - z))[..., None]
    low = step(0.5, 0.0, z + 0.1 * mid)
    colour = blend(colour, rgb("#2a251b"), 0.62 * low)
    spots = step(0.9, 1.7, fine + 0.8 * mid) * step(0.2, 1.1, big + 0.9 * low + 0.6 * wet)
    colour = blend(colour, rgb("#1b1f17"), 0.85 * spots)
    colour = colour * (0.92 + 0.08 * mid)[..., None]
    return np.clip(colour, 0.004, 1), height - 0.02 * fine


def wall(name, start, length, seed, holes=(), art=None):
    shape = (round(TALL * DENSITY), round(length * DENSITY))
    origin = (0, round(start * DENSITY))
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32)
    u, z = start + (x + 0.5) / DENSITY, TALL - (y + 0.5) / DENSITY
    ragged = field(shape, 1.5, seed + 11, 0.8, origin)
    crumb = field(shape, 0.9, seed + 12, 0.5, origin)
    plaster = scan("white_rough_plaster", shape, 1.7, origin=origin) * rgb("#a89f8d") * 1.15
    cracks = np.abs(field(shape, 1.75, seed + 13, 0.7, origin))
    crack = step(0.055, 0.0, cracks) * step(0.1, 0.9, field(shape, 1.8, seed + 14, 1.5, origin))
    plaster = plaster * (1 - 0.72 * crack[..., None])
    under = step(0.55, 0.75, field(shape, 1.8, seed + 15, 1.3, origin) + 0.12 * crumb)
    plaster = blend(plaster, rgb("#5f5648"), 0.6 * under)

    strip, across = np.floor(u / 0.53), (u / 0.53) % 1
    kept = np.full(shape, True)
    height = np.zeros(shape, np.float32)
    for index in np.unique(strip):
        mine, rng = strip == index, np.random.default_rng((seed, int(index)))
        torn, lean, hang = rng.random(), rng.uniform(-0.5, 0.5), rng.uniform(0.35, 2.4)
        if torn < 0.42:
            kept &= ~(mine & (z > TALL - hang + lean * (across - 0.5) * 1.5 + 0.12 * ragged))
        elif torn < 0.58:
            kept &= ~(mine & (z < 0.35 + 0.5 * hang * (1 - np.abs(across - 0.5)) + 0.1 * ragged))
    kept &= ~(ragged + 0.5 * field(shape, 1.9, seed + 16, 1.7, origin) > 1.55)
    seam = np.minimum(across, 1 - across) * 0.53
    kept &= ~(seam < 0.012 + 0.012 * ragged)
    for centre, radius, tag, squash in holes:
        ring = [((a - start) * DENSITY, shape[0] - b * DENSITY) for a, b in hole(centre, radius * 1.34, tag, squash=squash)]
        kept &= ~(ink(shape, lambda pen: pen.polygon(ring, fill=255)) + 0.12 * ragged > 0.5)
    soft = ndimage.gaussian_filter(kept.astype(np.float32), 0.9)
    colour = blend(plaster, paper(shape, u, z) * (0.9 + 0.1 * scan("white_plaster_02", shape, 1.2, origin=origin).mean(-1, keepdims=True)), soft)
    lifted = soft - ndimage.gaussian_filter(soft, 9)
    colour *= (1 - 0.65 * np.clip(-lifted, 0, 1) * (1 - soft) - 0.0)[..., None]
    colour = blend(colour, rgb("#b9b096"), 0.75 * np.clip(soft * (1 - ndimage.gaussian_filter(kept.astype(np.float32), 5)) * 1.6, 0, 1))
    height = 0.55 * soft + 0.05 * crumb * (1 - soft) - 0.5 * crack * (1 - soft) - 0.05 * np.exp(-((seam / 0.003) ** 2))
    colour, height = rot(colour, height, shape, (u, z), seed + 20, origin)
    if art:
        colour = art(colour, shape, u, z) if name.startswith(("ruinleft", "ruinnear")) else art(colour[:, ::-1], shape, u[:, ::-1], z)[:, ::-1]
    save(f"{name}_diff.jpg", colour * 0.92, 90)
    save_normal(f"{name}_nor.jpg", ndimage.gaussian_filter(height, 0.6), 1.5)
    save(f"{name}_rough.jpg", np.repeat((0.9 - 0.14 * soft + 0.04 * crumb)[..., None], 3, -1), 85)
    print(name, shape)


def ghosts(colour, frames, u, z):
    """Clean paper where pictures used to hang."""
    for u0, u1, z0, z1 in frames:
        inside = step(-0.004, 0.004, np.minimum(np.minimum(u - u0, u1 - u), np.minimum(z - z0, z1 - z)))
        colour = colour * (1 + 0.26 * inside)[..., None]
        edge = np.exp(-((np.maximum(np.maximum(u0 - u, u - u1), np.maximum(z0 - z, z - z1)) / 0.012) ** 2)) * (1 - inside)
        colour = colour * (1 - 0.35 * edge)[..., None]
    return colour


def handprint(shape, at, turn, seed, drag=0.0):
    rng = random.Random(seed)
    size = 0.092 * DENSITY
    cx, cy = at[0] * DENSITY, shape[0] - at[1] * DENSITY
    c, s = math.cos(turn), math.sin(turn)
    spot = lambda a, b: (cx + size * (a * c - b * s), cy + size * (a * s + b * c))
    def draw(pen):
        def dab(a, b, r, tone):
            for k in range(1 + round(drag * 46)):
                x, y = spot(a, b)
                q = k / max(1, round(drag * 46))
                y, r_ = y + q * drag * DENSITY, r * (1 - 0.6 * q)
                pen.ellipse((x - r_ * size, y - r_ * size, x + r_ * size, y + r_ * size), fill=round(tone * (1 - 0.85 * q)) if k else tone)
        dab(0, 0.25, 0.36, 215), dab(0.06, 0.02, 0.36, 235)
        for finger, (a, reach) in enumerate(((-0.33, 0.95), (-0.11, 1.1), (0.12, 1.05), (0.34, 0.85))):
            for t in np.linspace(0.3, 1, 9):
                dab(a * (0.8 + 0.6 * t), -reach * t, 0.092, 240 if finger != rng.randrange(4) else 130)
        for t in np.linspace(0, 1, 7):
            dab(-0.4 - 0.3 * t, 0.12 - 0.42 * t, 0.1, 225)
    return ink(shape, draw, 1.1) * step(-1.3, 0.1, field(shape, 1.0, seed + 70, 0.45))


def quiet(colour, shape, u, z):
    """The far half of the right-hand wall, whose picture runs backwards."""
    end, dried = u[0, 0], np.array([0.05, 0.007, 0.005])
    words = smeared(shape, (("STAY", (end - 6.45, 2.42), 0.44), ("QUIET", (end - 6.62, 1.86), 0.42)), 11, 0.62)
    colour = blend(colour, dried, 0.95 * words)
    for spot, turn, drag in (((end - 4.62, 1.36), 0.25, 0.4), ((end - 4.42, 1.5), -0.2, 0.22)):
        colour = blend(colour, BLOOD, 0.85 * handprint(shape, spot, turn, round(spot[0] * 9), drag))
    return colour


def days(colour, shape, u, z):
    """The near half of the right-hand wall, over the bed."""
    colour = ghosts(colour, ((1.62, 1.98, 1.3, 1.78),), u, z)
    return blend(colour, rgb("#d2cbb8") * 0.95, 0.85 * tallies(shape, (u[0, 0] - 3.28, 1.1), 83, 5))


def table_wall(colour, shape, u, z):
    return ghosts(colour, ((0.75, 1.2, 1.35, 1.95),), u, z)


def beside_exit(colour, shape, u, z):
    """The far wall, painted as (v from the right)."""
    return blend(colour, BLOOD, 0.8 * handprint(shape, (HALF + 1.2, 1.42), -0.35, 12, 0.5))


def ceiling(quarter):
    i, j = quarter
    length, width = DEPTH / 2, HALF
    shape = (round(width * DENSITY), round(length * DENSITY))
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32)
    u, v = i * length + (x + 0.5) / DENSITY, -HALF + j * width + width - (y + 0.5) / DENSITY
    origin = ((1 - j) * shape[0], i * shape[1])
    noise_ = lambda falloff, tag, cell: field(shape, falloff, 300 + tag, cell, origin)
    colour = scan("white_rough_plaster", shape, 1.7, origin=origin) * rgb("#a8a294") * 1.12
    crack = step(0.04, 0.0, np.abs(noise_(1.75, 1, 0.8))) * step(0.0, 0.8, noise_(1.8, 2, 1.5))
    gone = step(1.05, 1.15, noise_(1.6, 3, 0.9))
    colour = blend(colour * (1 - 0.75 * crack[..., None]), rgb("#5d5446"), 0.85 * gone)
    wobble = 0.16 * noise_(1.8, 4, 1.1) + 0.05 * noise_(1.2, 5, 0.6)
    for (cu, cv), reach in (((CAVE_IN[0], CAVE_IN[1]), 1.75), ((5.9, 1.9), 0.9), ((4.2, -0.6), 0.55), ((6.8, -2.6), 0.7)):
        level = np.hypot(u - cu, v - cv) - reach + wobble
        colour = colour * (1 - (0.3 * step(0.05, -0.35, level))[..., None] * np.array([0.5, 0.85, 1.25]))
        ring = np.exp(-((level / 0.02) ** 2)) + 0.6 * np.exp(-(((level + 0.16) / 0.015) ** 2)) + 0.4 * np.exp(-(((level + 0.31) / 0.013) ** 2))
        colour = blend(colour, rgb("#523717"), np.clip(0.55 * ring, 0, 0.6))
    colour = blend(colour, rgb("#1b1f17"), 0.8 * step(1.1, 1.9, noise_(0.9, 7, 0.6) + 0.7 * noise_(1.7, 8, 1.2)))
    save(f"ruinceiling{i}{j}_diff.jpg", np.clip(colour, 0.004, 1) * 0.9, 90)
    save_normal(f"ruinceiling{i}{j}_nor.jpg", ndimage.gaussian_filter(-0.5 * crack - 0.7 * gone + 0.05 * noise_(0.9, 9, 0.5), 0.7), 1.4)
    save(f"ruinceiling{i}{j}_rough.jpg", np.full((64, 64, 3), 0.92), 85)
    print("ceiling", quarter)


def floor(quarter):
    i, j = quarter
    length, width = DEPTH / 2, HALF
    shape = (round(width * DENSITY), round(length * DENSITY))
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32)
    u, v = i * length + (x + 0.5) / DENSITY, -HALF + j * width + width - (y + 0.5) / DENSITY
    grain = np.asarray(Image.open(SCANS / "old_wood_floor_diff.jpg").convert("RGB")).astype(np.float32) / 255
    colour = np.zeros((*shape, 3), np.float32)
    rng = np.random.default_rng(4)
    for v0, v1, boards in floorboards():
        for u0, u1, shade, fate in boards:
            shift, source = rng.integers(0, 2048, 2), grain
            here = (v >= v0) & (v < v1) & (u >= u0) & (u < u1)
            if not here.any():
                continue
            row = ((v[here] - v0) * 900 + shift[0]).astype(int) % source.shape[0]
            column = (u[here] * 900 + shift[1]).astype(int) % source.shape[1]
            colour[here] = source[row, column] * shade
    colour = colour * rgb("#cdbfa8") * 1.2
    at = lambda falloff, seed, cell: field(shape, falloff, seed, cell, ((1 - j) * shape[0], i * shape[1]))
    dust, grit = at(1.7, 500, 1.6), at(0.8, 501, 0.6)
    edge = np.minimum(np.minimum(u, DEPTH - u), HALF - np.abs(v))
    thick = np.clip(0.36 + 0.2 * dust + 0.34 * np.exp(-edge / 0.5) + 0.5 * np.exp(-((np.hypot(u - CAVE_IN[0], v - CAVE_IN[1]) / 1.4) ** 2)), 0, 0.86)
    trodden = np.exp(-((np.abs(v - 0.35 * np.sin(u)) / 0.42) ** 2))
    thick *= 1 - 0.55 * trodden
    colour = blend(colour, rgb("#8b8172") * 0.9, thick * (0.86 + 0.14 * grit).clip(0, 1))
    smear = np.exp(-(((v + 1.5 - 0.28 * np.sin((u - 4.2) * 1.3)) / (0.13 + 0.03 * dust)) ** 2)) * step(4.1, 4.7, u) * step(7.2, 6.9, u)
    smear *= step(-1.0, 0.9, np.asarray(ndimage.uniform_filter1d(at(0.7, 502, 0.5), 80, axis=1)) * 3 + 0.6)
    pool = step(0.03, -0.03, np.hypot(u - 4.25, (v + 1.42) * 1.25) - 0.2 + 0.09 * dust + 0.03 * grit)
    colour = blend(colour, BLOOD * 0.8, np.clip(0.66 * smear + 0.82 * pool, 0, 0.84))
    save(f"ruinfloor{i}{j}_diff.jpg", np.clip(colour, 0.004, 1), 90)
    save_normal(f"ruinfloor{i}{j}_nor.jpg", ndimage.gaussian_filter(colour.mean(-1), 0.7), 2.6)
    save(f"ruinfloor{i}{j}_rough.jpg", np.repeat((0.62 + 0.3 * thick - 0.2 * pool)[..., None], 3, -1), 85)
    print("floor", quarter)


def aged(size, seed, tone="#cbbf9f"):
    shape = (size[1], size[0])
    colour = np.broadcast_to(rgb(tone), (*shape, 3)) * (0.95 + 0.05 * field(shape, 1.4, seed, 0.9))[..., None]
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]]
    rim = np.minimum(np.minimum(x, size[0] - x), np.minimum(y, size[1] - y)) / min(size)
    colour = blend(colour, rgb("#7d6238"), 0.5 * np.exp(-rim / 0.05) + 0.25 * step(0.7, 1.4, field(shape, 1.8, seed + 1, 1.2)))
    for k in (1, 2, 3):
        fold = np.exp(-(((x - size[0] * k / 4) / 1.6) ** 2)) + (np.exp(-(((y - size[1] / 2) / 1.6) ** 2)) if k == 2 else 0)
        colour = colour * (1 - 0.18 * fold)[..., None]
    return colour


def handwrite(pen, at, text, size, rng, thick=1):
    """One line in a hurried hand: words drift off the line and change size a little."""
    x, y = at
    slope = rng.uniform(-0.025, 0.012)
    for word in text.split(" "):
        face = ImageFont.truetype(HAND, round(size * rng.uniform(0.94, 1.06)))
        pen.text((x, y + slope * (x - at[0]) + rng.uniform(-0.05, 0.05) * size), word, font=face, fill=round(255 * rng.uniform(0.82, 1)), stroke_width=thick, anchor="ls")
        x += pen.textlength(word, font=face) + size * rng.uniform(0.3, 0.44)


def town_map():
    size = (1500, 1100)
    colour = aged(size, 610, "#c9c3a6")
    shape = (size[1], size[0])
    rng = random.Random(9)
    def lines(count, width):
        def draw(pen):
            for _ in range(count):
                x, y, t = rng.uniform(0, size[0]), rng.uniform(0, size[1]), rng.choice((0.12, 0.12 + math.pi / 2)) + rng.gauss(0, 0.05)
                run = rng.uniform(300, 1700)
                points = [(x + run * s * math.cos(t + 0.2 * s), y + run * s * math.sin(t + 0.2 * s)) for s in np.linspace(-0.5, 0.5, 12)]
                pen.line(points, fill=255, width=width)
        return ink(shape, draw, 0.6)
    river = ink(shape, lambda pen: pen.line([(x, 760 + 130 * math.sin(x / 210) + 0.12 * x) for x in range(-20, 1520, 12)], fill=255, width=58, joint="curve"), 1)
    park = ink(shape, lambda pen: [pen.polygon([(x + 90 * math.cos(k) * rng.uniform(0.7, 1.4), y + 70 * math.sin(k) * rng.uniform(0.7, 1.4)) for k in np.linspace(0, 6.28, 9)], fill=255) for x, y in ((320, 260), (1130, 380), (860, 960))], 1)
    small, big = lines(70, 3), lines(12, 9)
    colour = blend(blend(colour, rgb("#97a585"), 0.6 * park), rgb("#7f9ba0"), 0.7 * river)
    colour = blend(blend(colour, rgb("#7d735f"), 0.75 * small), rgb("#a5533a"), 0.7 * big)
    red = np.array([0.55, 0.03, 0.02])
    def notes(pen):
        for x, y in ((240, 330), (480, 860), (930, 250), (1250, 760), (1080, 520), (700, 930), (350, 610)):
            pen.line([(x - 34, y - 30), (x + 32, y + 34)], fill=255, width=11), pen.line([(x + 30, y - 34), (x - 32, y + 30)], fill=255, width=11)
        for r in (62, 67):
            pen.ellipse((730 - r * 1.2, 560 - r, 730 + r * 1.2, 560 + r), outline=255, width=6)
        for at, words in (((822, 628), "us"), ((985, 215), "overrun"), ((92, 440), "no water"), ((1125, 905), "army gone"), ((540, 80), "boats?")):
            handwrite(pen, at, words, 58, rng, 3)
        route = [(730, 495), (760, 400), (690, 300), (760, 190), (720, 70)]
        for a, b in zip(route, route[1:]):
            for k in range(0, 10, 2):
                pen.line([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (k / 10, k / 10 + 0.12)], fill=255, width=9)
    colour = blend(colour, red, 0.86 * ink(shape, notes, 0.8))
    save("townmap.jpg", colour, 91)


def notes():
    texts = (
        ["day 83", "water  2 days", "beans 3  peaches 2", "batteries  none", "candles  4"],
        ["1. no lights by the window", "2. whisper", "3. dont open for voices", "4. no fires after dark"],
        ["ch 9", "6am  static", "noon  static", "6pm  music??  4 sec"],
    )
    for index, lines in enumerate(texts):
        size, shape, rng = (1040, 1400), (1400, 1040), random.Random(90 + index)
        colour = aged(size, 760 + index, "#d3cbb4")
        rules = ink(shape, lambda p: [p.line([(40, y), (1000, y)], fill=255, width=3) for y in range(200, 1380, 104)])
        colour = blend(colour, rgb("#7f95a8"), 0.4 * rules)
        written = ink(shape, lambda pen: [handwrite(pen, (rng.uniform(62, 92), 294 + 104 * k), line, 76, rng) for k, line in enumerate(lines)], 0.7)
        colour = blend(colour, rgb("#1b2140"), 0.9 * written)
        save(f"note{index}.jpg", colour, 91)


def mattress():
    size = 1024
    shape = (size, size)
    y, x = np.mgrid[0:size, 0:size] / size
    colour = np.broadcast_to(rgb("#a39b86"), (*shape, 3)).copy()
    stripe = np.abs(((x * 14) % 1) - 0.5)
    colour = blend(colour, rgb("#5d6673"), 0.8 * step(0.09, 0.06, stripe) + 0.6 * step(0.02, 0.01, np.abs(stripe - 0.16)))
    for seed in (850, 851, 852):
        level = tiling_noise(size, 2.0, seed) - 0.7
        colour = colour * (1 - (0.35 * step(0, 0.25, level))[..., None] * np.array([0.5, 0.9, 1.3]))
        colour = blend(colour, rgb("#5b4120"), 0.5 * np.exp(-((level / 0.05) ** 2)))
    weave = tiling_noise(size, 0.2, 860)
    save("ticking_diff.jpg", colour * (0.95 + 0.05 * weave)[..., None], 91)
    save_normal("ticking_nor.jpg", weave * 0.06 + 0.4 * tiling_noise(size, 1.6, 861), 0.5)
    save("ticking_rough.jpg", np.full((64, 64, 3), 0.95), 85)


def job(task):
    kind, options = task
    globals()[kind](*options)


FAR = 2 * HALF / 2
TASKS = [
    ("wall", ("ruinleft0", 0, DEPTH / 2, 100, HOLES["left"][:1], table_wall)), ("wall", ("ruinleft1", DEPTH / 2, DEPTH / 2, 100, HOLES["left"][1:])),
    ("wall", ("ruinright0", 0, DEPTH / 2, 160, HOLES["right"][1:2], days)), ("wall", ("ruinright1", DEPTH / 2, DEPTH / 2, 160, (HOLES["right"][0], HOLES["right"][2]), quiet)),
    ("wall", ("ruinfar0", 0, FAR, 220, (), beside_exit)), ("wall", ("ruinfar1", FAR, FAR, 220)), ("wall", ("ruinnear0", 0, FAR, 250)), ("wall", ("ruinnear1", FAR, FAR, 250)),
    *[("ceiling", ((i, j),)) for i in (0, 1) for j in (0, 1)], *[("floor", ((i, j),)) for i in (0, 1) for j in (0, 1)],
    ("town_map", ()), ("notes", ()), ("mattress", ()),
]

if __name__ == "__main__":
    chosen = [task for task in TASKS if len(sys.argv) < 2 or any(word in f"{task[0]} {task[1]}" for word in sys.argv[1:])]
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(job, chosen))
