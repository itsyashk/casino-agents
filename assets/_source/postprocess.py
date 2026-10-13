#!/usr/bin/env python3
"""Downscale → ENDESGA 32 quantize → magenta chroma-key → save PNG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

# https://lospec.com/palette-list/endesga-32
ENDESGA_32 = [
    (0xBE, 0x4A, 0x2F),
    (0xD7, 0x76, 0x43),
    (0xEA, 0xD4, 0xAA),
    (0xE4, 0xA6, 0x72),
    (0xB8, 0x6F, 0x50),
    (0x73, 0x3E, 0x39),
    (0x3E, 0x27, 0x31),
    (0xA2, 0x26, 0x33),
    (0xE4, 0x3B, 0x44),
    (0xF7, 0x76, 0x22),
    (0xFE, 0xAE, 0x34),
    (0xFE, 0xE7, 0x61),
    (0x63, 0xC7, 0x4D),
    (0x3E, 0x89, 0x48),
    (0x26, 0x5C, 0x42),
    (0x19, 0x3C, 0x3E),
    (0x12, 0x4E, 0x89),
    (0x00, 0x99, 0xDB),
    (0x2C, 0xE8, 0xF5),
    (0xFF, 0xFF, 0xFF),
    (0xC0, 0xCB, 0xDC),
    (0x8B, 0x9B, 0xB4),
    (0x5A, 0x69, 0x88),
    (0x3A, 0x44, 0x66),
    (0x26, 0x2B, 0x44),
    (0x18, 0x14, 0x25),
    (0xFF, 0x00, 0x44),
    (0x68, 0x38, 0x6C),
    (0xB5, 0x50, 0x88),
    (0xF6, 0x75, 0x7A),
    (0xE8, 0xB7, 0x96),
    (0xC2, 0x85, 0x69),
]

MAGENTA = (255, 0, 255)
# Generators often miss pure #FF00FF; also key near hot pink / fuchsia.
CHROMA_KEYS = [
    (255, 0, 255),
    (213, 11, 97),
    (255, 0, 128),
    (255, 0, 68),
]


def color_dist2(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def sample_chroma(img: Image.Image) -> list[tuple[int, int, int]]:
    """Corner-sample background colors + known magenta keys."""
    w, h = img.size
    samples = [
        img.getpixel((0, 0))[:3],
        img.getpixel((w - 1, 0))[:3],
        img.getpixel((0, h - 1))[:3],
        img.getpixel((w - 1, h - 1))[:3],
        img.getpixel((w // 2, 0))[:3],
        img.getpixel((0, h // 2))[:3],
    ]
    keys = list(CHROMA_KEYS)
    for s in samples:
        # Only treat high-saturation pink/magenta-ish corners as chroma
        r, g, b = s
        if r >= 160 and g <= 120 and b >= 40 and r >= g + 40:
            keys.append(s)
    return keys


def is_chroma(r: int, g: int, b: int, keys: list[tuple[int, int, int]], thresh2: int = 70**2) -> bool:
    if r >= 200 and b >= 200 and g <= 90:
        return True
    for key in keys:
        if color_dist2((r, g, b), key) <= thresh2:
            return True
    return False


def nearest_palette_rgb(r: int, g: int, b: int) -> tuple[int, int, int]:
    best = ENDESGA_32[0]
    best_d = 1 << 30
    for pr, pg, pb in ENDESGA_32:
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < best_d:
            best_d = d
            best = (pr, pg, pb)
    return best


def fit_to_multiple(img: Image.Image, tw: int, th: int) -> Image.Image:
    """Resize source to the nearest integer scale ≥1 of (tw, th)."""
    w, h = img.size
    sx = max(1, round(w / tw))
    sy = max(1, round(h / th))
    scale = max(1, min(sx, sy))
    return img.resize((tw * scale, th * scale), Image.Resampling.NEAREST)


def process(src: Path, dst: Path, tw: int, th: int) -> None:
    img = Image.open(src).convert("RGBA")
    keys = sample_chroma(img)
    # Key at full res first (cleaner edges), then downscale
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]
            if a < 128 or is_chroma(r, g, b, keys):
                pixels[x, y] = (0, 0, 0, 0)
    img = fit_to_multiple(img, tw, th)
    img = img.resize((tw, th), Image.Resampling.NEAREST)

    pixels = img.load()
    for y in range(th):
        for x in range(tw):
            r, g, b, a = pixels[x, y]
            if a < 128 or is_chroma(r, g, b, keys, thresh2=55**2):
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pr, pg, pb = nearest_palette_rgb(r, g, b)
                pixels[x, y] = (pr, pg, pb, 255)

    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst, "PNG")
    print(f"OK {dst} ({tw}x{th})")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("dst", type=Path)
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    args = p.parse_args()
    if not args.src.is_file():
        print(f"missing source: {args.src}", file=sys.stderr)
        return 1
    process(args.src, args.dst, args.width, args.height)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
