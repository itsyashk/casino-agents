#!/usr/bin/env python3
"""Hand-pixel tiny furniture that AI strip-slicing mangled."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FURN = ROOT / "furniture"

INK = (0x18, 0x14, 0x25)
GOLD = (0xFE, 0xAE, 0x34)
YEL = (0xFE, 0xE7, 0x61)
RED = (0xE4, 0x3B, 0x44)
PINK = (0xF6, 0x75, 0x7A)
CYAN = (0x2C, 0xE8, 0xF5)
WHITE = (0xFF, 0xFF, 0xFF)
GRAY = (0x8B, 0x9B, 0xB4)
DGRAY = (0x3A, 0x44, 0x66)
NAVY = (0x26, 0x2B, 0x44)
GREEN = (0x3E, 0x89, 0x48)
DGREEN = (0x26, 0x5C, 0x42)
WOOD = (0x73, 0x3E, 0x39)
CREAM = (0xEA, 0xD4, 0xAA)
PURP = (0x68, 0x38, 0x6C)


def new(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def put(im: Image.Image, x: int, y: int, c: tuple[int, int, int]) -> None:
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), (*c, 255))


def fill(im: Image.Image, x0: int, y0: int, x1: int, y1: int, c: tuple[int, int, int]) -> None:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(im, x, y, c)


def rect_outline(im: Image.Image, x0: int, y0: int, x1: int, y1: int, c: tuple[int, int, int] = INK) -> None:
    for x in range(x0, x1 + 1):
        put(im, x, y0, c)
        put(im, x, y1, c)
    for y in range(y0, y1 + 1):
        put(im, x0, y, c)
        put(im, x1, y, c)


def write_manifest(folder: Path, data: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def draw_slot(mode: str) -> Image.Image:
    im = new(16, 32)
    # cabinet body
    fill(im, 3, 4, 12, 28, NAVY)
    fill(im, 4, 5, 11, 27, DGRAY)
    rect_outline(im, 3, 4, 12, 28, INK)
    # neon top
    fill(im, 4, 2, 11, 3, PINK if mode != "loss" else PURP)
    put(im, 7, 1, CYAN)
    put(im, 8, 1, CYAN)
    # reel window
    fill(im, 5, 8, 10, 16, INK)
    fill(im, 5, 8, 10, 16, CREAM)
    rect_outline(im, 5, 8, 10, 16, INK)
    # three reels
    symbols = {
        "idle": (RED, GOLD, GREEN),
        "spin0": (GRAY, GRAY, GRAY),
        "spin1": (CYAN, GRAY, PINK),
        "spin2": (GRAY, YEL, GRAY),
        "win": (GOLD, GOLD, GOLD),
        "near": (GOLD, GOLD, RED),
        "loss": (RED, GREEN, CYAN),
    }[mode]
    xs = (5, 7, 9)
    for x, col in zip(xs, symbols):
        if mode.startswith("spin"):
            fill(im, x, 9, x + 1, 15, DGRAY)
            put(im, x, 11, col)
            put(im, x, 13, WHITE)
        else:
            fill(im, x, 10, x + 1, 14, col)
            put(im, x, 12, WHITE if col != WHITE else INK)
    # lever
    put(im, 13, 10, WOOD)
    put(im, 13, 11, WOOD)
    put(im, 13, 12, RED if mode != "spin1" else GOLD)
    # base / payout tray
    fill(im, 5, 20, 10, 22, GOLD)
    rect_outline(im, 5, 20, 10, 22, INK)
    if mode == "win":
        for x, y in ((2, 6), (13, 6), (1, 12), (14, 14), (7, 0), (10, 3)):
            put(im, x, y, YEL)
    return im


def draw_door(open_: bool) -> Image.Image:
    im = new(16, 32)
    # frame
    fill(im, 2, 2, 13, 30, WOOD)
    rect_outline(im, 2, 2, 13, 30, INK)
    if open_:
        # dark doorway
        fill(im, 4, 4, 11, 28, INK)
        # open door panel swung right
        fill(im, 11, 4, 14, 28, WOOD)
        fill(im, 12, 5, 13, 27, DGRAY)
        put(im, 12, 16, GOLD)  # handle
    else:
        fill(im, 4, 4, 11, 28, DGRAY)
        fill(im, 5, 5, 10, 27, NAVY)
        # EXIT light
        fill(im, 5, 6, 10, 9, RED)
        for x in range(6, 10):
            put(im, x, 7, YEL)
        put(im, 9, 16, GOLD)  # handle
        put(im, 9, 17, GOLD)
    return im


def draw_neon(on: bool) -> Image.Image:
    im = new(48, 16)
    # backplate
    fill(im, 1, 2, 46, 13, INK)
    rect_outline(im, 1, 2, 46, 13, DGRAY)
    # letters C A S I N O as blocky pixels
    glow = (CYAN if on else DGRAY)
    accent = (PINK if on else PURP)
    # simple 5-letter-ish blocks spelling feel of CASINO
    letters = [
        (3, glow),
        (10, accent),
        (17, glow),
        (24, accent),
        (31, glow),
        (38, accent),
    ]
    for x0, col in letters:
        fill(im, x0, 5, x0 + 4, 10, col)
        if on:
            put(im, x0 + 2, 4, WHITE)
            put(im, x0 + 2, 11, WHITE)
    if on:
        for x in (2, 45, 8, 40):
            put(im, x, 1, PINK)
            put(im, x, 14, CYAN)
    return im


def draw_chair(orient: str) -> Image.Image:
    im = new(16, 16)
    if orient == "front":
        fill(im, 4, 5, 11, 9, RED)
        fill(im, 5, 3, 10, 5, RED)
        rect_outline(im, 4, 3, 11, 9, INK)
        # legs
        put(im, 5, 10, GOLD)
        put(im, 5, 11, GOLD)
        put(im, 10, 10, GOLD)
        put(im, 10, 11, GOLD)
        put(im, 5, 12, WOOD)
        put(im, 10, 12, WOOD)
    elif orient == "back":
        fill(im, 4, 4, 11, 10, RED)
        fill(im, 5, 2, 10, 4, DGRAY)  # backrest
        rect_outline(im, 4, 2, 11, 10, INK)
        put(im, 5, 11, GOLD)
        put(im, 10, 11, GOLD)
        put(im, 5, 12, WOOD)
        put(im, 10, 12, WOOD)
    else:  # side
        fill(im, 5, 4, 10, 9, RED)
        fill(im, 9, 3, 11, 8, DGRAY)
        rect_outline(im, 5, 3, 11, 9, INK)
        put(im, 6, 10, GOLD)
        put(im, 6, 11, WOOD)
        put(im, 10, 10, GOLD)
        put(im, 10, 11, WOOD)
    return im


def draw_dealer(frame: int) -> Image.Image:
    im = new(16, 32)
    # head
    fill(im, 5, 4, 10, 9, (0xE8, 0xB7, 0x96))
    fill(im, 5, 3, 10, 4, INK)  # hair/visor
    fill(im, 4, 3, 11, 4, GOLD)  # visor band
    put(im, 6, 6, INK)
    put(im, 9, 6, INK)
    # body vest
    fill(im, 4, 10, 11, 18, INK)
    fill(im, 5, 10, 10, 17, NAVY)
    fill(im, 7, 10, 8, 14, WHITE)  # shirt
    put(im, 7, 11, RED)  # bow
    put(im, 8, 11, RED)
    # arms
    ax = 3 if frame == 0 else 4
    fill(im, ax, 12, ax + 1, 16, (0xE8, 0xB7, 0x96))
    fill(im, 12 - (ax - 3), 12, 13 - (ax - 3), 16, (0xE8, 0xB7, 0x96))
    # legs
    ly = 1 if frame == 0 else 0
    fill(im, 5, 19, 7, 26 + ly, DGRAY)
    fill(im, 8, 19, 10, 26 + (1 - ly), DGRAY)
    put(im, 6, 27 + ly, INK)
    put(im, 9, 27 + (1 - ly), INK)
    # outline-ish feet shadow
    put(im, 6, 29, INK)
    put(im, 9, 29, INK)
    return im


def main() -> None:
    # slots
    d = FURN / "slot_machine"
    d.mkdir(parents=True, exist_ok=True)
    mapping = [
        ("SLOT_IDLE.png", "idle", "off"),
        ("SLOT_SPIN_0.png", "spin0", 0),
        ("SLOT_SPIN_1.png", "spin1", 1),
        ("SLOT_SPIN_2.png", "spin2", 2),
        ("SLOT_WIN.png", "win", "win"),
        ("SLOT_NEAR_MISS.png", "near", "near_miss"),
        ("SLOT_LOSS.png", "loss", "loss"),
    ]
    members = []
    for fname, mode, tag in mapping:
        draw_slot(mode).save(d / fname)
        entry = {
            "type": "asset",
            "id": fname.replace(".png", ""),
            "file": fname,
            "width": 16,
            "height": 32,
            "footprintW": 1,
            "footprintH": 1,
        }
        if isinstance(tag, int):
            entry["frame"] = tag
        else:
            entry["state"] = tag
        members.append(entry)
    write_manifest(
        d,
        {
            "id": "SLOT_MACHINE",
            "name": "Slot Machine",
            "category": "machines",
            "type": "group",
            "groupType": "animation",
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 1,
            "members": members,
        },
    )

    # doors
    d = FURN / "exit_door"
    d.mkdir(parents=True, exist_ok=True)
    draw_door(False).save(d / "EXIT_DOOR_CLOSED.png")
    draw_door(True).save(d / "EXIT_DOOR_OPEN.png")
    write_manifest(
        d,
        {
            "id": "EXIT_DOOR",
            "name": "Exit Door",
            "category": "decor",
            "type": "group",
            "groupType": "state",
            "canPlaceOnWalls": True,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
            "members": [
                {
                    "type": "asset",
                    "id": "EXIT_DOOR_CLOSED",
                    "file": "EXIT_DOOR_CLOSED.png",
                    "width": 16,
                    "height": 32,
                    "footprintW": 1,
                    "footprintH": 1,
                    "state": "off",
                },
                {
                    "type": "asset",
                    "id": "EXIT_DOOR_OPEN",
                    "file": "EXIT_DOOR_OPEN.png",
                    "width": 16,
                    "height": 32,
                    "footprintW": 1,
                    "footprintH": 1,
                    "state": "on",
                },
            ],
        },
    )

    # neon
    d = FURN / "neon_sign"
    d.mkdir(parents=True, exist_ok=True)
    draw_neon(True).save(d / "NEON_CASINO_ON.png")
    draw_neon(False).save(d / "NEON_CASINO_OFF.png")
    write_manifest(
        d,
        {
            "id": "NEON_CASINO",
            "name": "Neon CASINO Sign",
            "category": "decor",
            "type": "group",
            "groupType": "animation",
            "canPlaceOnWalls": True,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
            "members": [
                {
                    "type": "asset",
                    "id": "NEON_CASINO_ON",
                    "file": "NEON_CASINO_ON.png",
                    "width": 48,
                    "height": 16,
                    "footprintW": 3,
                    "footprintH": 1,
                    "frame": 0,
                },
                {
                    "type": "asset",
                    "id": "NEON_CASINO_OFF",
                    "file": "NEON_CASINO_OFF.png",
                    "width": 48,
                    "height": 16,
                    "footprintW": 3,
                    "footprintH": 1,
                    "frame": 1,
                },
            ],
        },
    )

    # chairs
    d = FURN / "casino_chair"
    d.mkdir(parents=True, exist_ok=True)
    for o in ("front", "back", "side"):
        draw_chair(o).save(d / f"CASINO_CHAIR_{o.upper()}.png")
    write_manifest(
        d,
        {
            "id": "CASINO_CHAIR",
            "name": "Casino Chair",
            "category": "chairs",
            "type": "group",
            "groupType": "rotation",
            "rotationScheme": "3-way-mirror",
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
            "members": [
                {
                    "type": "asset",
                    "id": f"CASINO_CHAIR_{o.upper()}",
                    "file": f"CASINO_CHAIR_{o.upper()}.png",
                    "width": 16,
                    "height": 16,
                    "footprintW": 1,
                    "footprintH": 1,
                    "orientation": o,
                    **({"mirrorSide": True} if o == "side" else {}),
                }
                for o in ("front", "back", "side")
            ],
        },
    )

    # dealer
    d = FURN / "dealer_stand"
    d.mkdir(parents=True, exist_ok=True)
    draw_dealer(0).save(d / "DEALER_IDLE_0.png")
    draw_dealer(1).save(d / "DEALER_IDLE_1.png")
    write_manifest(
        d,
        {
            "id": "DEALER_STAND",
            "name": "Dealer / Croupier",
            "category": "npcs",
            "type": "group",
            "groupType": "animation",
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
            "members": [
                {
                    "type": "asset",
                    "id": f"DEALER_IDLE_{i}",
                    "file": f"DEALER_IDLE_{i}.png",
                    "width": 16,
                    "height": 32,
                    "footprintW": 1,
                    "footprintH": 1,
                    "frame": i,
                }
                for i in range(2)
            ],
        },
    )

    # also procedural plant + rope if needed later — keep AI ones for now
    print("drew slot/door/neon/chair/dealer")


if __name__ == "__main__":
    main()
