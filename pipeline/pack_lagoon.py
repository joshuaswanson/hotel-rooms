# /// script
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""Grade the two beach skies and turn them so the sea lies in the middle of the picture.

Writes build/lagoon_*.hdr for Blender to light with, and public/lagoon/*.webp for the browser.
"""

import math
import shutil
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SKY, BUILD, TARGET = ROOT / "assets" / "sky", ROOT / "build", ROOT / "public" / "lagoon"
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
AFTERNOON, SUNSET = 40.0, 11.0


def turned(name, degrees):
    """Roll the panorama until its sun stands `degrees` to the right of straight out to sea."""
    image = cv2.imread(str(SKY / name), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    sun = np.unravel_index((image[: len(image) // 2] @ LUMA).argmax(), image.shape[:2])[1]
    return np.roll(image, round(image.shape[1] * (0.5 + degrees / 360)) - sun, 1)


def saturate(image, amount):
    grey = (image @ LUMA)[..., None]
    return np.maximum(grey + (image - grey) * amount, 0)


def noon():
    image = turned("lagoon_noon.hdr", AFTERNOON)
    image = image / (1 + (image @ LUMA)[..., None] / 5)
    return saturate(image, 1.35) * np.array([0.92, 1.03, 1.08], np.float32)


def dusk():
    image = turned("lagoon_sunset.hdr", SUNSET)
    grey = (image @ LUMA)[..., None]
    image = saturate(image / grey * (grey * 0.42) ** 1.4, 1.9)
    lift = (0.5 - (np.arange(len(image)) + 0.5) / len(image)) * math.pi
    glow = np.exp(-((lift / 0.42) ** 2))[:, None, None]
    warm = np.array([1.5, 0.92, 0.62], np.float32)
    cool = np.array([0.92, 0.86, 1.02], np.float32)
    image = image * (cool + (warm - cool) * glow)
    return image / (1 + (image @ LUMA)[..., None] / 7)


def save(name, image, below):
    half = len(image) // 2
    coded = (image[:half] / (1 + image[:half])) ** (1 / 2.2)
    cv2.imwrite(str(TARGET / f"{name}.webp"), (coded[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 93])
    whole = image.astype(np.float32)
    whole[half:] = np.array(below, np.float32)
    cv2.imwrite(str(BUILD / f"lagoon_{name}.hdr"), cv2.resize(whole, (2048, 1024), interpolation=cv2.INTER_AREA)[..., ::-1])
    print("@@", name, "mean", image[:half].mean((0, 1)).round(3), (TARGET / f"{name}.webp").stat().st_size // 1024, "KB")


def sand():
    for kind, quality in (("diff", 86), ("nor", 90)):
        tile = cv2.imread(str(BUILD.parent / "assets" / "generated" / f"coralsand_{kind}.jpg"))
        cv2.imwrite(str(TARGET / f"sand_{kind}.webp"), cv2.resize(tile, (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, quality])


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    save("noon", noon(), (0.10, 0.26, 0.30))
    save("dusk", dusk(), (0.16, 0.10, 0.10))
    sand()


main()
