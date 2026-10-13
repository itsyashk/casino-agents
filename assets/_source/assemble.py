#!/usr/bin/env python3
"""Assemble all CasinoAgents assets from generated sources."""

from __future__ import annotations

import json
import importlib.util
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "_source"
GEN = Path(r"C:\Users\yashk\.cursor\projects\C-Users-yashk-Github-casino-agents\assets")
CHAR = ROOT / "characters"
FURN = ROOT / "furniture"
TILES = ROOT / "tiles"
UI = ROOT / "ui"

spec = importlib.util.spec_from_file_location("pp", SRC / "postprocess.py")
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)


def load_gen(stem: str) -> Image.Image:
    for ext in (".jpg", ".png", ".jpeg", ".webp"):
        p = GEN / f"{stem}{ext}"
        if p.exists():
            return Image.open(p).convert("RGBA")
    raise FileNotFoundError(stem)


def save_source(img: Image.Image, name: str, tw: int, th: int, scale: int = 8) -> Path:
    path = SRC / name
    img.resize((tw * scale, th * scale), Image.Resampling.NEAREST).save(path, "PNG")
    return path


def process_to(img: Image.Image, out: Path, tw: int, th: int, src_name: str | None = None) -> None:
    src_path = save_source(img, src_name or out.name, tw, th)
    pp.process(src_path, out, tw, th)


def slice_strip(img: Image.Image, n: int, fw: int, fh: int) -> list[Image.Image]:
    strip = img.resize((fw * n, fh), Image.Resampling.NEAREST)
    return [strip.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(n)]


def write_manifest(folder: Path, data: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def do_characters() -> None:
    """(Re)build every character sheet from the raw generator JPG."""
    CHAR.mkdir(parents=True, exist_ok=True)
    sheets = [
        ("char_baseline_source", "char_baseline.png", 112, 96),
        ("char_gru_source", "char_gru.png", 112, 96),
        ("char_transformer_source", "char_transformer.png", 112, 96),
        ("char_llm_source", "char_llm.png", 112, 96),
        ("char_llm_deliberate_source", "char_llm_deliberate.png", 112, 96),
        ("char_human_replay_source", "char_human_replay.png", 112, 96),
        ("char_player_source", "char_player.png", 112, 96),
        ("char_baseline_react_source", "char_baseline_react.png", 96, 32),
        ("char_gru_react_source", "char_gru_react.png", 96, 32),
        ("char_transformer_react_source", "char_transformer_react.png", 96, 32),
        ("char_llm_react_source", "char_llm_react.png", 96, 32),
        ("char_llm_deliberate_react_source", "char_llm_deliberate_react.png", 96, 32),
        ("char_human_replay_react_source", "char_human_replay_react.png", 96, 32),
        ("char_player_react_source", "char_player_react.png", 96, 32),
    ]
    for stem, out, w, h in sheets:
        # Prefer original generator file (not previously keyed/quantized source)
        process_to(load_gen(stem), CHAR / out, w, h, src_name=out)


def do_furniture() -> None:
    # --- Poker table (static) ---
    d = FURN / "poker_table"
    process_to(load_gen("poker_table_source"), d / "POKER_TABLE.png", 96, 64)
    write_manifest(
        d,
        {
            "id": "POKER_TABLE",
            "name": "Poker Table",
            "category": "tables",
            "type": "asset",
            "file": "POKER_TABLE.png",
            "width": 96,
            "height": 64,
            "footprintW": 6,
            "footprintH": 4,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )

    # --- Blackjack ---
    d = FURN / "blackjack_table"
    process_to(load_gen("blackjack_table_source"), d / "BLACKJACK_TABLE.png", 80, 48)
    write_manifest(
        d,
        {
            "id": "BLACKJACK_TABLE",
            "name": "Blackjack Table",
            "category": "tables",
            "type": "asset",
            "file": "BLACKJACK_TABLE.png",
            "width": 80,
            "height": 48,
            "footprintW": 5,
            "footprintH": 3,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )

    # --- Roulette animation (5 frames @ 96x48) ---
    d = FURN / "roulette_table"
    d.mkdir(parents=True, exist_ok=True)
    frames = slice_strip(load_gen("roulette_table_source"), 5, 96, 48)
    names = [
        "ROULETTE_SPIN_0.png",
        "ROULETTE_SPIN_1.png",
        "ROULETTE_SPIN_2.png",
        "ROULETTE_SPIN_3.png",
        "ROULETTE_STOPPED.png",
    ]
    members = []
    for i, (fr, name) in enumerate(zip(frames, names)):
        process_to(fr, d / name, 96, 48, src_name=f"roulette_{name}")
        if i < 4:
            members.append(
                {
                    "type": "asset",
                    "id": f"ROULETTE_SPIN_{i}",
                    "file": name,
                    "width": 96,
                    "height": 48,
                    "footprintW": 6,
                    "footprintH": 3,
                    "frame": i,
                }
            )
        else:
            members.append(
                {
                    "type": "asset",
                    "id": "ROULETTE_STOPPED",
                    "file": name,
                    "width": 96,
                    "height": 48,
                    "footprintW": 6,
                    "footprintH": 3,
                    "state": "off",
                }
            )
    write_manifest(
        d,
        {
            "id": "ROULETTE_TABLE",
            "name": "Roulette Table",
            "category": "tables",
            "type": "group",
            "groupType": "animation",
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
            "members": members,
        },
    )

    # --- Slot machine (7 frames @ 16x32) ---
    d = FURN / "slot_machine"
    d.mkdir(parents=True, exist_ok=True)
    slot_names = [
        "SLOT_IDLE.png",
        "SLOT_SPIN_0.png",
        "SLOT_SPIN_1.png",
        "SLOT_SPIN_2.png",
        "SLOT_WIN.png",
        "SLOT_NEAR_MISS.png",
        "SLOT_LOSS.png",
    ]
    slot_frames = slice_strip(load_gen("slot_machine_source"), 7, 16, 32)
    slot_members = []
    for i, (fr, name) in enumerate(zip(slot_frames, slot_names)):
        process_to(fr, d / name, 16, 32, src_name=f"slot_{name}")
        entry = {
            "type": "asset",
            "id": name.replace(".png", ""),
            "file": name,
            "width": 16,
            "height": 32,
            "footprintW": 1,
            "footprintH": 1,
        }
        if i == 0:
            entry["state"] = "off"
        elif 1 <= i <= 3:
            entry["frame"] = i - 1
        else:
            entry["state"] = {4: "win", 5: "near_miss", 6: "loss"}[i]
        slot_members.append(entry)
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
            "members": slot_members,
        },
    )

    # --- Dealer idle x2 ---
    d = FURN / "dealer_stand"
    d.mkdir(parents=True, exist_ok=True)
    dealer_frames = slice_strip(load_gen("dealer_stand_source"), 2, 16, 32)
    for i, fr in enumerate(dealer_frames):
        process_to(fr, d / f"DEALER_IDLE_{i}.png", 16, 32, src_name=f"dealer_idle_{i}.png")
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

    # --- Casino chair 3-way ---
    d = FURN / "casino_chair"
    d.mkdir(parents=True, exist_ok=True)
    orients = ["FRONT", "BACK", "SIDE"]
    chair_frames = slice_strip(load_gen("casino_chair_source"), 3, 16, 16)
    for name, fr in zip(orients, chair_frames):
        process_to(fr, d / f"CASINO_CHAIR_{name}.png", 16, 16, src_name=f"chair_{name}.png")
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
                    "id": f"CASINO_CHAIR_{o}",
                    "file": f"CASINO_CHAIR_{o}.png",
                    "width": 16,
                    "height": 16,
                    "footprintW": 1,
                    "footprintH": 1,
                    "orientation": o.lower(),
                    **({"mirrorSide": True} if o == "SIDE" else {}),
                }
                for o in orients
            ],
        },
    )

    # --- Cashier cage ---
    d = FURN / "cashier_cage"
    process_to(load_gen("cashier_cage_source"), d / "CASHIER_CAGE.png", 48, 32)
    write_manifest(
        d,
        {
            "id": "CASHIER_CAGE",
            "name": "Cashier Cage",
            "category": "decor",
            "type": "asset",
            "file": "CASHIER_CAGE.png",
            "width": 48,
            "height": 32,
            "footprintW": 3,
            "footprintH": 2,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )

    # --- Exit door closed/open ---
    d = FURN / "exit_door"
    d.mkdir(parents=True, exist_ok=True)
    door_frames = slice_strip(load_gen("exit_door_source"), 2, 16, 32)
    for state, fr in zip(("CLOSED", "OPEN"), door_frames):
        process_to(fr, d / f"EXIT_DOOR_{state}.png", 16, 32, src_name=f"exit_{state}.png")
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

    # --- Decor set: plant, neonx2, rope, rug ---
    decor = load_gen("decor_set_source").resize((320, 64), Image.Resampling.NEAREST)
    # five equal slots across
    slots = [decor.crop((i * 64, 0, (i + 1) * 64, 64)) for i in range(5)]

    d = FURN / "plant"
    process_to(slots[0], d / "PLANT.png", 16, 32)
    write_manifest(
        d,
        {
            "id": "PLANT",
            "name": "Plant",
            "category": "decor",
            "type": "asset",
            "file": "PLANT.png",
            "width": 16,
            "height": 32,
            "footprintW": 1,
            "footprintH": 1,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )

    d = FURN / "neon_sign"
    d.mkdir(parents=True, exist_ok=True)
    try:
        neon_frames = slice_strip(load_gen("neon_sign_source"), 2, 48, 16)
        process_to(neon_frames[0], d / "NEON_CASINO_ON.png", 48, 16, src_name="neon_on.png")
        process_to(neon_frames[1], d / "NEON_CASINO_OFF.png", 48, 16, src_name="neon_off.png")
    except FileNotFoundError:
        process_to(slots[1], d / "NEON_CASINO_ON.png", 48, 16, src_name="neon_on.png")
        process_to(slots[2], d / "NEON_CASINO_OFF.png", 48, 16, src_name="neon_off.png")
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

    d = FURN / "rope_barrier"
    process_to(slots[3], d / "ROPE_BARRIER.png", 32, 16)
    write_manifest(
        d,
        {
            "id": "ROPE_BARRIER",
            "name": "Rope Barrier",
            "category": "decor",
            "type": "asset",
            "file": "ROPE_BARRIER.png",
            "width": 32,
            "height": 16,
            "footprintW": 2,
            "footprintH": 1,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )

    d = FURN / "carpet_rug"
    process_to(slots[4], d / "CARPET_RUG.png", 32, 32)
    write_manifest(
        d,
        {
            "id": "CARPET_RUG",
            "name": "Carpet Rug",
            "category": "decor",
            "type": "asset",
            "file": "CARPET_RUG.png",
            "width": 32,
            "height": 32,
            "footprintW": 2,
            "footprintH": 2,
            "canPlaceOnWalls": False,
            "canPlaceOnSurfaces": False,
            "backgroundTiles": 0,
        },
    )


def do_tiles() -> None:
    TILES.mkdir(parents=True, exist_ok=True)
    sheet = load_gen("tiles_source").resize((128, 16), Image.Resampling.NEAREST)
    names = [
        "carpet_a.png",
        "carpet_b.png",
        "carpet_c.png",
        "wood_floor.png",
        "wall_top.png",
        "wall_front.png",
        "wall_corner_l.png",
        "wall_corner_r.png",
    ]
    for i, name in enumerate(names):
        tile = sheet.crop((i * 16, 0, (i + 1) * 16, 16))
        process_to(tile, TILES / name, 16, 16, src_name=f"tile_{name}")


def do_ui() -> None:
    UI.mkdir(parents=True, exist_ok=True)
    # Title logo
    process_to(load_gen("title_logo_source"), UI / "title_logo.png", 128, 32)

    # From icon sheet: layout as a rough grid and crop known targets.
    # We'll generate clean procedural icons for tiny sizes (more reliable than slicing AI mush).
    _make_ui_procedural()


def _px(img: Image.Image, pixels: list[tuple[int, int, tuple[int, int, int]]]) -> None:
    for x, y, c in pixels:
        if 0 <= x < img.width and 0 <= y < img.height:
            img.putpixel((x, y), (*c, 255))


def _outline_blob(img: Image.Image, fill: tuple[int, int, int], cells: set[tuple[int, int]], outline=(0x18, 0x14, 0x25)) -> None:
    for x, y in cells:
        img.putpixel((x, y), (*fill, 255))
    for x, y in cells:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in cells and 0 <= nx < img.width and 0 <= ny < img.height:
                if img.getpixel((nx, ny))[3] == 0:
                    img.putpixel((nx, ny), (*outline, 255))


def _make_ui_procedural() -> None:
    """Crisp ENDESGA-32 UI at exact sizes (tiny icons need hand pixels)."""
    INK = (0x18, 0x14, 0x25)
    GOLD = (0xFE, 0xAE, 0x34)
    YEL = (0xFE, 0xE7, 0x61)
    RED = (0xE4, 0x3B, 0x44)
    CYAN = (0x2C, 0xE8, 0xF5)
    WHITE = (0xFF, 0xFF, 0xFF)
    GRAY = (0x8B, 0x9B, 0xB4)
    PINK = (0xB5, 0x50, 0x88)
    GREEN = (0x63, 0xC7, 0x4D)
    PURP = (0x68, 0x38, 0x6C)
    BLUE = (0x00, 0x99, 0xDB)
    SKIN = (0xE8, 0xB7, 0x96)

    # speech thinking 16x16
    b = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x in range(2, 14):
        for y in range(2, 10):
            b.putpixel((x, y), (*WHITE, 255))
    for x in range(2, 14):
        b.putpixel((x, 1), (*INK, 255))
        b.putpixel((x, 10), (*INK, 255))
    for y in range(2, 10):
        b.putpixel((1, y), (*INK, 255))
        b.putpixel((14, y), (*INK, 255))
    for x, y in ((4, 12), (5, 13), (3, 14)):
        b.putpixel((x, y), (*INK, 255))
    for x in (5, 8, 11):
        b.putpixel((x, 5), (*INK, 255))
        b.putpixel((x, 6), (*INK, 255))
    b.save(UI / "bubble_thinking.png")

    # bet bubble 32x16 empty
    b = Image.new("RGBA", (32, 16), (0, 0, 0, 0))
    for x in range(2, 30):
        for y in range(2, 11):
            b.putpixel((x, y), (*WHITE, 255))
    for x in range(2, 30):
        b.putpixel((x, 1), (*INK, 255))
        b.putpixel((x, 11), (*INK, 255))
    for y in range(2, 11):
        b.putpixel((1, y), (*INK, 255))
        b.putpixel((30, y), (*INK, 255))
    for x, y in ((6, 13), (7, 14), (5, 14)):
        b.putpixel((x, y), (*INK, 255))
    b.save(UI / "bubble_bet.png")

    def icon8(name: str, draw_fn) -> None:
        im = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        draw_fn(im)
        im.save(UI / name)

    def sparkle(im):
        for x, y in ((3, 1), (3, 2), (2, 3), (3, 3), (4, 3), (3, 4), (3, 5), (1, 3), (5, 3)):
            im.putpixel((x, y), (*YEL, 255))
        im.putpixel((3, 3), (*GOLD, 255))

    def sweat(im):
        for x, y in ((3, 1), (2, 2), (3, 2), (4, 2), (2, 3), (3, 3), (4, 3), (3, 4)):
            im.putpixel((x, y), (*CYAN, 255))
        im.putpixel((3, 5), (*BLUE, 255))

    def flame(im):
        for x, y, c in [
            (3, 6, RED),
            (2, 5, RED),
            (3, 5, GOLD),
            (4, 5, RED),
            (2, 4, GOLD),
            (3, 4, YEL),
            (4, 4, GOLD),
            (3, 3, YEL),
            (3, 2, GOLD),
            (2, 3, RED),
            (4, 3, RED),
        ]:
            im.putpixel((x, y), (*c, 255))

    def bang(im):
        for y in range(1, 5):
            im.putpixel((3, y), (*YEL, 255))
            im.putpixel((4, y), (*YEL, 255))
        im.putpixel((3, 6), (*YEL, 255))
        im.putpixel((4, 6), (*YEL, 255))

    def leave(im):
        for y in range(1, 7):
            im.putpixel((1, y), (*GRAY, 255))
            im.putpixel((2, y), (*GRAY, 255))
        for x, y in ((4, 3), (5, 3), (6, 3), (5, 2), (5, 4)):
            im.putpixel((x, y), (*CYAN, 255))

    def wallet(im):
        for x in range(1, 7):
            for y in range(2, 6):
                im.putpixel((x, y), (*PURP, 255))
        im.putpixel((2, 3), (*INK, 255))
        im.putpixel((5, 3), (*INK, 255))

    icon8("status_win.png", sparkle)
    icon8("status_loss.png", sweat)
    icon8("status_tilt.png", flame)
    icon8("status_near_miss.png", bang)
    icon8("status_leaving.png", leave)
    icon8("status_broke.png", wallet)

    # interact prompt E
    def prompt_e(im):
        for x in range(1, 7):
            for y in range(1, 7):
                im.putpixel((x, y), (*GOLD, 255))
        for x, y in [(2, 2), (3, 2), (4, 2), (2, 3), (2, 4), (3, 4), (2, 5), (3, 5), (4, 5)]:
            im.putpixel((x, y), (*INK, 255))

    icon8("prompt_e.png", prompt_e)

    # advisor drones
    def drone(im, accent):
        for x in range(1, 7):
            for y in range(1, 7):
                im.putpixel((x, y), (*GRAY, 255))
        im.putpixel((2, 2), (*accent, 255))
        im.putpixel((5, 2), (*accent, 255))
        im.putpixel((3, 4), (*CYAN, 255))
        im.putpixel((4, 4), (*CYAN, 255))

    icon8("drone_dice.png", lambda im: (drone(im, RED), im.putpixel((3, 3), (*WHITE, 255)), im.putpixel((4, 5), (*WHITE, 255))))
    icon8("drone_heart.png", lambda im: (drone(im, PINK), [im.putpixel((x, y), (*PINK, 255)) for x, y in ((3, 3), (4, 3), (3, 4), (4, 4))]))
    icon8("drone_memory.png", lambda im: (drone(im, GOLD), [im.putpixel((x, y), (*YEL, 255)) for x, y in ((2, 3), (3, 3), (4, 3), (5, 3), (2, 5), (3, 5), (4, 5))]))
    icon8("drone_risk.png", lambda im: (drone(im, BLUE), [im.putpixel((x, y), (*BLUE, 255)) for x, y in ((3, 2), (4, 2), (2, 3), (5, 3), (2, 4), (5, 4), (3, 5), (4, 5))]))

    # chips
    chip_colors = {
        "chip_white.png": WHITE,
        "chip_red.png": RED,
        "chip_green.png": GREEN,
        "chip_black.png": INK,
        "chip_purple.png": PURP,
    }
    for name, col in chip_colors.items():
        im = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        for x in range(2, 6):
            for y in range(2, 6):
                im.putpixel((x, y), (*col, 255))
        for x, y in ((3, 1), (4, 1), (1, 3), (1, 4), (6, 3), (6, 4), (3, 6), (4, 6)):
            im.putpixel((x, y), (*col, 255))
        accent = WHITE if col == INK else GRAY
        im.putpixel((3, 3), (*accent, 255))
        im.save(UI / name)

    # chip stack 16x16
    stack = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for i, col in enumerate((WHITE, RED, GREEN, INK, PURP)):
        y0 = 12 - i * 2
        for x in range(4, 12):
            stack.putpixel((x, y0), (*col, 255))
            stack.putpixel((x, y0 + 1), (*col, 255))
    stack.save(UI / "chip_stack.png")

    # cards
    back = Image.new("RGBA", (8, 12), (0, 0, 0, 0))
    for x in range(1, 7):
        for y in range(1, 11):
            back.putpixel((x, y), (*BLUE, 255))
    for x in range(1, 7):
        back.putpixel((x, 0), (*INK, 255))
        back.putpixel((x, 11), (*INK, 255))
    for y in range(1, 11):
        back.putpixel((0, y), (*INK, 255))
        back.putpixel((7, y), (*INK, 255))
    for x, y in ((2, 3), (3, 4), (4, 5), (5, 6), (3, 6), (4, 4)):
        back.putpixel((x, y), (*CYAN, 255))
    back.save(UI / "card_back.png")

    face = Image.new("RGBA", (8, 12), (0, 0, 0, 0))
    for x in range(1, 7):
        for y in range(1, 11):
            face.putpixel((x, y), (*WHITE, 255))
    for x in range(1, 7):
        face.putpixel((x, 0), (*INK, 255))
        face.putpixel((x, 11), (*INK, 255))
    for y in range(1, 11):
        face.putpixel((0, y), (*INK, 255))
        face.putpixel((7, y), (*INK, 255))
    face.save(UI / "card_face_blank.png")

    # bankroll bar 32x4
    bar = Image.new("RGBA", (32, 4), (0, 0, 0, 0))
    for x in range(32):
        bar.putpixel((x, 0), (*INK, 255))
        bar.putpixel((x, 3), (*INK, 255))
    for y in range(4):
        bar.putpixel((0, y), (*INK, 255))
        bar.putpixel((31, y), (*INK, 255))
    for x in range(1, 31):
        for y in range(1, 3):
            bar.putpixel((x, y), (*GRAY, 80))
    # solid empty interior
    for x in range(1, 31):
        for y in range(1, 3):
            bar.putpixel((x, y), (0x26, 0x2B, 0x44, 255))
    bar.save(UI / "bankroll_bar.png")

    # Also keep AI title; re-quantize via pp already done.
    # Optional: store raw UI sheet source for reference
    try:
        ui_raw = load_gen("ui_icons_source")
        save_source(ui_raw, "ui_icons_sheet.png", 128, 96, scale=4)
    except FileNotFoundError:
        pass


def verify() -> None:
    expected = {
        CHAR / "char_baseline.png": (112, 96),
        CHAR / "char_gru.png": (112, 96),
        CHAR / "char_transformer.png": (112, 96),
        CHAR / "char_llm.png": (112, 96),
        CHAR / "char_llm_deliberate.png": (112, 96),
        CHAR / "char_human_replay.png": (112, 96),
        CHAR / "char_player.png": (112, 96),
        CHAR / "char_baseline_react.png": (96, 32),
        CHAR / "char_gru_react.png": (96, 32),
        CHAR / "char_transformer_react.png": (96, 32),
        CHAR / "char_llm_react.png": (96, 32),
        CHAR / "char_llm_deliberate_react.png": (96, 32),
        CHAR / "char_human_replay_react.png": (96, 32),
        CHAR / "char_player_react.png": (96, 32),
        FURN / "poker_table" / "POKER_TABLE.png": (96, 64),
        FURN / "blackjack_table" / "BLACKJACK_TABLE.png": (80, 48),
        FURN / "roulette_table" / "ROULETTE_SPIN_0.png": (96, 48),
        FURN / "roulette_table" / "ROULETTE_STOPPED.png": (96, 48),
        FURN / "slot_machine" / "SLOT_IDLE.png": (16, 32),
        FURN / "slot_machine" / "SLOT_WIN.png": (16, 32),
        FURN / "dealer_stand" / "DEALER_IDLE_0.png": (16, 32),
        FURN / "casino_chair" / "CASINO_CHAIR_FRONT.png": (16, 16),
        FURN / "cashier_cage" / "CASHIER_CAGE.png": (48, 32),
        FURN / "exit_door" / "EXIT_DOOR_CLOSED.png": (16, 32),
        FURN / "plant" / "PLANT.png": (16, 32),
        FURN / "neon_sign" / "NEON_CASINO_ON.png": (48, 16),
        FURN / "rope_barrier" / "ROPE_BARRIER.png": (32, 16),
        FURN / "carpet_rug" / "CARPET_RUG.png": (32, 32),
        TILES / "carpet_a.png": (16, 16),
        TILES / "wood_floor.png": (16, 16),
        TILES / "wall_front.png": (16, 16),
        UI / "bubble_thinking.png": (16, 16),
        UI / "bubble_bet.png": (32, 16),
        UI / "status_win.png": (8, 8),
        UI / "status_tilt.png": (8, 8),
        UI / "drone_dice.png": (8, 8),
        UI / "chip_red.png": (8, 8),
        UI / "chip_stack.png": (16, 16),
        UI / "card_back.png": (8, 12),
        UI / "card_face_blank.png": (8, 12),
        UI / "bankroll_bar.png": (32, 4),
        UI / "title_logo.png": (128, 32),
        UI / "prompt_e.png": (8, 8),
    }
    print("\n=== CHECKLIST ===")
    ok = miss = bad = 0
    for path, size in expected.items():
        if not path.exists():
            print(f"MISSING  {path.relative_to(ROOT)}")
            miss += 1
            continue
        im = Image.open(path)
        if im.size != size:
            print(f"BAD SIZE {path.relative_to(ROOT)} got {im.size} want {size}")
            bad += 1
        else:
            print(f"OK       {path.relative_to(ROOT)} {im.size}")
            ok += 1
    # manifests
    for folder in sorted(FURN.iterdir()):
        if folder.is_dir():
            m = folder / "manifest.json"
            print(("OK       " if m.exists() else "MISSING  ") + str(m.relative_to(ROOT)))
    print(f"\n{ok} ok, {miss} missing, {bad} bad size")


def main() -> None:
    print("characters...")
    do_characters()
    print("furniture...")
    do_furniture()
    print("tiles...")
    do_tiles()
    print("ui...")
    do_ui()
    verify()


if __name__ == "__main__":
    main()
