#!/usr/bin/env python3
"""Seamless-ish 16x16 casino tiles in ENDESGA 32."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TILES = ROOT / "tiles"

INK = (0x18, 0x14, 0x25)
RED = (0xA2, 0x26, 0x33)
DRED = (0x3E, 0x27, 0x31)
GOLD = (0xFE, 0xAE, 0x34)
CREAM = (0xEA, 0xD4, 0xAA)
WOOD = (0xB8, 0x6F, 0x50)
DWOOD = (0x73, 0x3E, 0x39)
GRAY = (0x5A, 0x69, 0x88)
DGRAY = (0x3A, 0x44, 0x66)
NAVY = (0x26, 0x2B, 0x44)
PINK = (0xB5, 0x50, 0x88)


def new() -> Image.Image:
    return Image.new("RGBA", (16, 16), (0, 0, 0, 0))


def put(im, x, y, c):
    im.putpixel((x % 16, y % 16), (*c, 255))


def fill(im, c):
    for y in range(16):
        for x in range(16):
            put(im, x, y, c)


def carpet_a():
    im = new()
    fill(im, DRED)
    for y in range(16):
        for x in range(16):
            if (x + y) % 4 == 0:
                put(im, x, y, RED)
            if (x - y) % 8 == 0:
                put(im, x, y, GOLD)
    return im


def carpet_b():
    im = new()
    fill(im, NAVY)
    for y in range(0, 16, 4):
        for x in range(16):
            put(im, x, y, PINK)
            put(im, x, y + 1, DGRAY)
    for x in range(0, 16, 4):
        for y in range(16):
            if im.getpixel((x, y))[0:3] == NAVY:
                put(im, x, y, GRAY)
    return im


def carpet_c():
    im = new()
    fill(im, DRED)
    for y in range(2, 16, 4):
        for x in range(2, 16, 4):
            put(im, x, y, GOLD)
            put(im, x + 1, y, CREAM)
    return im


def wood_floor():
    im = new()
    fill(im, WOOD)
    for y in range(16):
        shade = DWOOD if (y // 4) % 2 == 0 else WOOD
        for x in range(16):
            put(im, x, y, shade)
        put(im, (y * 3) % 16, y, DWOOD)
    for x in range(16):
        put(im, x, 3, DWOOD)
        put(im, x, 7, DWOOD)
        put(im, x, 11, DWOOD)
        put(im, x, 15, DWOOD)
    return im


def wall_top():
    im = new()
    fill(im, NAVY)
    for x in range(16):
        put(im, x, 14, INK)
        put(im, x, 15, INK)
        put(im, x, 0, GRAY)
    return im


def wall_front():
    im = new()
    fill(im, CREAM)
    for y in range(16):
        put(im, 0, y, WOOD)
        put(im, 15, y, WOOD)
    for x in range(16):
        put(im, x, 0, WOOD)
        put(im, x, 15, DWOOD)
    # stripe
    for x in range(2, 14):
        put(im, x, 6, RED)
        put(im, x, 7, RED)
    return im


def wall_corner(left: bool):
    im = wall_front()
    if left:
        for y in range(16):
            put(im, 0, y, INK)
            put(im, 1, y, NAVY)
    else:
        for y in range(16):
            put(im, 15, y, INK)
            put(im, 14, y, NAVY)
    return im


def main() -> None:
    TILES.mkdir(parents=True, exist_ok=True)
    carpet_a().save(TILES / "carpet_a.png")
    carpet_b().save(TILES / "carpet_b.png")
    carpet_c().save(TILES / "carpet_c.png")
    wood_floor().save(TILES / "wood_floor.png")
    wall_top().save(TILES / "wall_top.png")
    wall_front().save(TILES / "wall_front.png")
    wall_corner(True).save(TILES / "wall_corner_l.png")
    wall_corner(False).save(TILES / "wall_corner_r.png")
    print("tiles ok")


if __name__ == "__main__":
    main()
