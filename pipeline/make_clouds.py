"""Grows the clouds of heaven: what is cloud, how much sun gets into it and how much sky it sees, near the suite and out to where the towers stand.

uv run --no-project --with torch,numpy,pillow python pipeline/make_clouds.py [noise mid near far]
"""

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

sys.path.append(str(Path(__file__).parent))
from heaven_plan import *

ROOT = Path(__file__).resolve().parent.parent
OUT, BUILD = ROOT / "public" / "heaven", ROOT / "build"
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
REACH = {"near": 4.0, "mid": 48.0, "vast": 400.0}
"""How far from a cloud's edge the stored distance still counts."""
CHUNK = 1 << 20
sun = torch.tensor(SUN, device=DEV)


def dice(cell, salt=0.0):
    p = torch.frac(cell * torch.tensor([0.1031, 0.1030, 0.0973], device=DEV) + salt)
    p = p + (p * (p[..., [1, 0, 2]] + 33.33)).sum(-1, keepdim=True)
    return torch.frac((p[..., [0, 0, 1]] + p[..., [1, 0, 0]]) * p[..., [2, 1, 0]])


CORNERS = torch.tensor([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)], dtype=torch.float32, device=DEV)


def billow(p, wrap=0):
    """Round heaps, 1 on their tops and 0 in the creases between them."""
    cell, best = torch.floor(p), torch.full(p.shape[:-1], 9.0, device=DEV)
    for corner in CORNERS:
        there = cell + corner
        spot = there + 0.15 + 0.7 * dice(torch.remainder(there, wrap) if wrap else there)
        best = torch.minimum(best, ((spot - p) ** 2).sum(-1))
    return 1 - best.sqrt().clamp(max=1.1) / 1.1


def heaps(p, octaves, wrap=0):
    total, weight, whole = 0, 0.5, 0
    for k in range(octaves):
        total, whole = total + weight * billow(p, wrap * 2**k), whole + weight
        p, weight = p * 2 + (0 if wrap else 11.7), weight * 0.5
    return total / whole


def tower(rng, u, v, base, tall, wide):
    """A cumulus as a stack of swelling heads, each with smaller heads on its shoulders."""
    balls, lean = [], rng.uniform(0, math.tau)
    stories = max(3, round(tall / (wide * 0.62)))
    for k in range(stories):
        t = k / (stories - 1)
        size = wide * (1.05 - 0.55 * t) * rng.uniform(0.85, 1.12)
        drift = wide * 0.35 * t
        at = (u + drift * math.cos(lean) + rng.uniform(-0.25, 0.25) * wide, v + drift * math.sin(lean) + rng.uniform(-0.25, 0.25) * wide, base + tall * t - size * 0.4 * t)
        balls.append((*at, size))
        for _ in range(9):
            turn, rise = rng.uniform(0, math.tau), rng.uniform(-0.25, 0.95)
            flat = math.sqrt(max(0, 1 - rise * rise))
            small = size * rng.uniform(0.32, 0.58)
            reach = size * 0.86
            child = (at[0] + reach * flat * math.cos(turn), at[1] + reach * flat * math.sin(turn), at[2] + reach * rise)
            balls.append((*child, small))
            for _ in range(2):
                a, b = rng.uniform(0, math.tau), rng.uniform(0, 0.95)
                c = math.sqrt(1 - b * b)
                balls.append((child[0] + small * 0.85 * c * math.cos(a), child[1] + small * 0.85 * c * math.sin(a), child[2] + small * 0.85 * b, small * rng.uniform(0.35, 0.6)))
    return balls


def towers():
    rng = random.Random(12)
    around = math.degrees(math.atan2(SUN[1], SUN[0]))
    stand = [(34, 330, 190, 74), (52, 470, 245, 95), (76, 300, 120, 56), (104, 420, 230, 88), (132, 250, 110, 50), (158, 520, 260, 105), (192, 340, 150, 66), (222, 560, 235, 98), (-64, 260, 105, 50), (-88, 470, 215, 90), (-112, 330, 130, 60), (-140, 610, 240, 96), (12, 640, 150, 96), (-14, 560, 90, 80), (around - 16, 640, 105, 88), (around + 13, 520, 82, 66), (-50, 640, 190, 90)]
    balls = []
    for turn, away, tall, wide in stand:
        a = math.radians(turn)
        balls += tower(rng, CENTRE[0] + away * math.cos(a), away * math.sin(a), -80, tall + 80, wide)
    u, v, z = SHRINE
    balls += [(u, v, z - 17.5, 17), (u + 9, v - 7, z - 22, 15), (u - 11, v + 6, z - 23, 14), (u + 2, v + 12, z - 25, 13), (u - 3, v - 13, z - 27, 14), (u, v, z - 40, 25), (u + 6, v + 3, z - 66, 34)]
    for _ in range(26):
        a, away = rng.uniform(0, math.tau), rng.uniform(75, 420)
        size = rng.uniform(7, 20)
        at = (CENTRE[0] + away * math.cos(a), away * math.sin(a), rng.uniform(-45, 55))
        if math.dist(at, SHRINE) < 60:
            continue
        for _ in range(9):
            balls.append((at[0] + rng.gauss(0, size), at[1] + rng.gauss(0, size), at[2] + rng.gauss(0, size * 0.22), size * rng.uniform(0.35, 0.8)))
    return torch.tensor(balls, dtype=torch.float32, device=DEV)


def smooth_low(a, b, k):
    h = (0.5 + 0.5 * (b - a) / k).clamp(0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def paved(p):
    """How far outside the marble a spot is, seen from above, and how high the marble stands there."""
    u, v = p[..., 0], p[..., 1]
    away = torch.hypot(u - CENTRE[0], v - CENTRE[1]) - (RADIUS + STEPS * TREAD)
    high = torch.where(away < 0, FLOOR - FLOOR * ((away + STEPS * TREAD) / (STEPS * TREAD)).clamp(0, 1), 0.0)
    for (u0, v0), (u1, v1), half in (((-0.4, 0), (CENTRE[0] - 6, 0), CAUSEWAY[1]), *PATHS):
        along = torch.stack((u.clamp(min(u0, u1), max(u0, u1)) - u, v.clamp(min(v0, v1), max(v0, v1)) - v))
        away = torch.minimum(away, torch.maximum(along[0].abs(), along[1].abs()) - half if u0 == u1 else torch.maximum(along[0].abs(), (v - v0).abs() - half))
    for (cu, cv), radius in ((BATH, BATH_RADIUS + 0.55), (LANDING, LANDING_RADIUS)):
        away = torch.minimum(away, torch.hypot(u - cu, v - cv) - radius)
    return away, high


def summit(p, fine):
    """The cloud under the suite. Its top is a meadow of low heaps that lap at the marble."""
    u, v, z = p.unbind(-1)
    out, turn = torch.hypot(u - 12.0, v), torch.atan2(v, u - 12.0)
    rim = 25.5 + 3.2 * torch.sin(2 * turn + 0.7) + 2.2 * torch.sin(3 * turn + 2.1) - 9.5 * torch.exp(-(((turn + 1.45) / 0.42) ** 2))
    wide = rim + (-z).clamp(min=0) * 0.42 + 9.5 * heaps(p / 15.0, 3 if fine else 2) - 4.5
    flat = torch.stack((u, v, torch.zeros_like(u)), -1)
    away, high = paved(p)
    lying = 1.55 * heaps(flat / 5.0 + 3.1, 2 if fine else 1) ** 1.5 + 0.85 * heaps(flat / 1.9 + 9.4, 2) ** 1.3 - 0.86
    lying = lying + 1.9 * torch.exp(-(((out - rim + 5) / 4.5) ** 2)) * heaps(flat / 7.3 + 5, 1)
    by = torch.exp(-((away.clamp(min=0) / 1.1) ** 2))
    top = torch.where(away < 0, high - 0.16 - 1.4 * (-away).clamp(0, 1), lying * (1 - by) + (0.02 + 0.34 * heaps(flat / 0.9 + 2.2, 2)) * by)
    side, above = (out - wide) * 0.86, z - top
    return torch.maximum(side, above) + (4.0 - (side - above).abs()).clamp(min=0) ** 2 / 16


BALLS = towers()


def cloud(p, fine=False):
    """Distance to the nearest cloud, less than nothing inside."""
    u, v, z = p.unbind(-1)
    flat = torch.stack((u, v, torch.zeros_like(u)), -1)
    deck = (z + 74 - 26 * heaps(flat / 150 + 4.4, 3) - 9 * heaps(p / 46 + 1.9, 2)) * 0.75
    heads = torch.full(u.shape, 1e4, device=DEV)
    for part in BALLS.split(64):
        gap = (p[..., None, :] - part[:, :3]).norm(dim=-1) - part[:, 3]
        heads = smooth_low(heads, gap.min(-1).values, 5.0)
    lumps = 13 * heaps(p / 44 + 7.7, 3) - 4
    solid = smooth_low(deck, heads - lumps, 10.0)
    return smooth_low(solid, summit(p, fine), 3.0)


def lattice(box, shrink=1):
    axes = [torch.arange(n // shrink, device=DEV, dtype=torch.float32) for n in box["cells"]]
    w, v, u = torch.meshgrid(axes[2], axes[1], axes[0], indexing="ij")
    size = [s / (n // shrink) for s, n in zip(box["size"], box["cells"])]
    return torch.stack([start + (k + 0.5) * s for start, k, s in zip(box["from"], (u, v, w), size)], -1)


def over(points, work, chunk=CHUNK):
    flat = points.reshape(-1, 3)
    return torch.cat([work(part) for part in flat.split(chunk)]).reshape(points.shape[:-1])


def sample(field, box, p, outside=0.0):
    low, size = (torch.tensor(box[k], device=DEV) for k in ("from", "size"))
    at = (p - low) / size * 2 - 1
    inside = (at.abs() <= 1).all(-1)
    got = F.grid_sample(field[None, None], at[None, None, None], mode="bilinear", padding_mode="border", align_corners=False)[0, 0, 0, 0]
    return torch.where(inside, got, torch.full_like(got, outside) if isinstance(outside, float) else outside)


def depth_along(points, thick, box, way, steps, first, growth, beyond=None):
    """How much cloud lies between each spot and the sky in one direction."""
    def march(p):
        total, gone, stride = torch.zeros(len(p), device=DEV), 0.0, first
        for _ in range(steps):
            there = p + way * (gone + stride * 0.5)
            here = sample(thick, box, there)
            total += here * stride
            gone, stride = gone + stride, stride * growth
        return total + (beyond(p + way * gone) if beyond else 0)
    return over(points, march, 1 << 21)


SKYWARD = [torch.tensor((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)), device=DEV) for t, a in ((0, 0), *((0.8, k / 5 * math.tau) for k in range(5)), *((1.35, (k + 0.5) / 5 * math.tau) for k in range(5)))]


def marble(p):
    """What of the building stands between the sun and the cloud."""
    u, v, z = p.unbind(-1)
    solid = torch.zeros_like(u)
    for k in range(COLUMNS):
        cu, cv = column(k)
        solid = torch.maximum(solid, ((0.34 - torch.hypot(u - cu, v - cv)) / 0.25 + 0.5).clamp(0, 1) * (z < FLOOR + TALL) * (z > 0))
    ring = (torch.hypot(u - CENTRE[0], v) - RING).abs()
    return torch.maximum(solid, (ring < 0.5) * (z > FLOOR + TALL) * (z < FLOOR + TALL + 0.9)).float()


def light(points, sdf, box, thickness, shrink, sunward, skyward, blocked=None, beyond=None):
    lumped = (0.5 - sdf / sunward["soft"]).clamp(0, 1) * thickness
    small = F.avg_pool3d(lumped[None, None], shrink)[0, 0] if shrink > 1 else lumped
    if blocked is not None:
        lumped = torch.maximum(lumped, blocked * 6)
    direct = depth_along(points, lumped, box, sun, sunward["steps"], sunward["first"], sunward["growth"], beyond)
    coarse = lattice(box, 2)
    sky = torch.zeros(coarse.shape[:-1], device=DEV)
    for way in SKYWARD:
        sky += torch.exp(-0.55 * depth_along(coarse, small, box, way, skyward["steps"], skyward["first"], skyward["growth"])) / len(SKYWARD)
    sky = F.interpolate(sky[None, None], size=points.shape[:-1], mode="trilinear", align_corners=False)[0, 0]
    return direct, sky


def save(name, shape, direct, sky, across, folder=OUT):
    """Slices side by side, and the three things known about each of them one below another."""
    sheets = []
    for field in (shape, torch.exp(-0.22 * direct), sky):
        layers = (field.clamp(0, 1) * 255).round().byte().cpu().numpy()
        deep, tall, wide = layers.shape
        rows = deep // across
        sheets.append(layers.reshape(rows, across, tall, wide).transpose(0, 2, 1, 3).reshape(rows * tall, across * wide))
    OUT.mkdir(parents=True, exist_ok=True)
    for kind, sheet in zip(("shape", "sun", "sky"), sheets):
        Image.fromarray(sheet).save(folder / f"{name}_{kind}.webp", quality=94 if kind == "shape" else 90, method=5)


def noise():
    n = 128
    axis = torch.arange(n, device=DEV, dtype=torch.float32) / n
    w, v, u = torch.meshgrid(axis, axis, axis, indexing="ij")
    p = torch.stack((u, v, w), -1)
    fields = [over(p, lambda q: heaps(q * 4, 3, 4)), over(p, lambda q: heaps(q * 9, 3, 9))]
    stretch = lambda f: (f - f.quantile(0.002) if f.numel() < 1e7 else f - f.min()) / (f.max() - f.min())
    for name, field in zip(("lumps", "wisps"), fields):
        field = stretch(field)
        layers = (field.clamp(0, 1) * 255).round().byte().cpu().numpy()
        Image.fromarray(layers.reshape(8, 16, n, n).transpose(0, 2, 1, 3).reshape(8 * n, 16 * n)).save(OUT / f"{name}.webp", quality=88, method=5)
        print("@@", name, float(field.mean()), float(field.std()))


def mid():
    points = lattice(MID)
    sdf = over(points, cloud, 1 << 18)
    direct, sky = light(points, sdf, MID, 0.075, 2, {"soft": 7.0, "steps": 64, "first": 3.0, "growth": 1.035}, {"steps": 18, "first": 6.0, "growth": 1.18})
    torch.save((sdf.cpu(), direct.cpu()), BUILD / "heaven_mid.pt")
    save("mid", 0.5 - sdf / (2 * REACH["mid"]), direct, sky, 16)


def near():
    points = lattice(NEAR)
    sdf = over(points, lambda p: cloud(p, True), 1 << 18)
    far_sdf, far_direct = torch.load(BUILD / "heaven_mid.pt")
    beyond = far_direct.to(DEV)
    direct, sky = light(points, sdf, NEAR, 0.9, 2, {"soft": 0.8, "steps": 48, "first": 0.16, "growth": 1.05}, {"steps": 16, "first": 0.3, "growth": 1.22}, over(points, marble), lambda p: 0.35 * sample(beyond, MID, p))
    save("near", 0.5 - sdf / (2 * REACH["near"]), direct, sky, 16)
    tops = points[..., 2].clone()
    tops[sdf > 0] = -50
    ground = tops.max(0).values
    ground = F.avg_pool2d(ground[None, None], 5, 1, 2)[0, 0]
    small = F.avg_pool2d(ground[None, None], 2)[0, 0].cpu().numpy()
    (OUT / "ground.json").write_text(json.dumps({"from": NEAR["from"][:2], "cell": 0.5, "wide": small.shape[1], "high": [round(float(x), 2) for x in small.ravel()]}))


VAST = {"from": (-9000.0, -9000.0, -400.0), "size": (18000.0, 18000.0, 2400.0), "cells": (384, 384, 80)}


def expanse(p):
    """Clouds to the horizon, too far off for anyone to fly to."""
    u, v, z = p.unbind(-1)
    flat = torch.stack((u, v, torch.zeros_like(u)), -1)
    deck = (z + 300 - 190 * heaps(flat / 1300 + 2.4, 2) - 120 * heaps(p / 380 + 1.9, 2)) * 0.7
    heads = torch.full(u.shape, 1e5, device=DEV)
    for part in FAR_BALLS.split(64):
        heads = smooth_low(heads, ((p[..., None, :] - part[:, :3]).norm(dim=-1) - part[:, 3]).min(-1).values, 40.0)
    return smooth_low(deck, heads - 130 * heaps(p / 300 + 7.7, 3) + 45, 60.0)


def far():
    """Clouds beyond what can be flown to. paint_horizon.mjs looks at them from the suite, once, all the way about."""
    global FAR_BALLS
    rng, balls, away_from = random.Random(5), [], math.atan2(SUN[1], SUN[0])
    for _ in range(150):
        turn, away = rng.uniform(0, math.tau), 1500 + 7000 * rng.random() ** 0.7
        tall = rng.choice((420, 600, 800, 1100, 1500)) * rng.uniform(0.8, 1.2)
        close = abs(math.remainder(turn - away_from, math.tau)) < 0.33
        if close:
            tall = min(tall, away * 0.12)
        if away < 2600 and tall > 1100:
            continue
        balls += tower(rng, away * math.cos(turn), away * math.sin(turn), -260, tall + 160, (tall + 160) * rng.uniform(0.24, 0.40))
    FAR_BALLS = torch.tensor(balls, dtype=torch.float32, device=DEV)
    points = lattice(VAST)
    sdf = over(points, expanse, 1 << 17)
    direct, sky = light(points, sdf, VAST, 0.012, 2, {"soft": 45.0, "steps": 48, "first": 25.0, "growth": 1.05}, {"steps": 14, "first": 40.0, "growth": 1.25})
    save("vast", 0.5 - sdf / (2 * REACH["vast"]), direct, sky, 16, BUILD)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("noise", "mid", "near", "far"):
        globals()[name]()
        print("@@ done", name, flush=True)
