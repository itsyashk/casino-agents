#!/usr/bin/env python3
"""Full inventory check against goals.md sizes."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    expected: list[tuple[Path, tuple[int, int], str]] = []

    for name in [
        "baseline",
        "gru",
        "transformer",
        "llm",
        "llm_deliberate",
        "human_replay",
        "player",
    ]:
        expected.append((ROOT / "characters" / f"char_{name}.png", (112, 96), "char"))
        expected.append((ROOT / "characters" / f"char_{name}_react.png", (96, 32), "react"))

    furn = {
        "poker_table/POKER_TABLE.png": (96, 64),
        "blackjack_table/BLACKJACK_TABLE.png": (80, 48),
        "roulette_table/ROULETTE_SPIN_0.png": (96, 48),
        "roulette_table/ROULETTE_SPIN_1.png": (96, 48),
        "roulette_table/ROULETTE_SPIN_2.png": (96, 48),
        "roulette_table/ROULETTE_SPIN_3.png": (96, 48),
        "roulette_table/ROULETTE_STOPPED.png": (96, 48),
        "slot_machine/SLOT_IDLE.png": (16, 32),
        "slot_machine/SLOT_SPIN_0.png": (16, 32),
        "slot_machine/SLOT_SPIN_1.png": (16, 32),
        "slot_machine/SLOT_SPIN_2.png": (16, 32),
        "slot_machine/SLOT_WIN.png": (16, 32),
        "slot_machine/SLOT_NEAR_MISS.png": (16, 32),
        "slot_machine/SLOT_LOSS.png": (16, 32),
        "dealer_stand/DEALER_IDLE_0.png": (16, 32),
        "dealer_stand/DEALER_IDLE_1.png": (16, 32),
        "casino_chair/CASINO_CHAIR_FRONT.png": (16, 16),
        "casino_chair/CASINO_CHAIR_BACK.png": (16, 16),
        "casino_chair/CASINO_CHAIR_SIDE.png": (16, 16),
        "cashier_cage/CASHIER_CAGE.png": (48, 32),
        "exit_door/EXIT_DOOR_CLOSED.png": (16, 32),
        "exit_door/EXIT_DOOR_OPEN.png": (16, 32),
        "plant/PLANT.png": (16, 32),
        "neon_sign/NEON_CASINO_ON.png": (48, 16),
        "neon_sign/NEON_CASINO_OFF.png": (48, 16),
        "rope_barrier/ROPE_BARRIER.png": (32, 16),
        "carpet_rug/CARPET_RUG.png": (32, 32),
    }
    for rel, size in furn.items():
        expected.append((ROOT / "furniture" / rel, size, "furniture"))

    for name in [
        "carpet_a",
        "carpet_b",
        "carpet_c",
        "wood_floor",
        "wall_top",
        "wall_front",
        "wall_corner_l",
        "wall_corner_r",
    ]:
        expected.append((ROOT / "tiles" / f"{name}.png", (16, 16), "tile"))

    ui = {
        "bubble_thinking.png": (16, 16),
        "bubble_bet.png": (32, 16),
        "status_win.png": (8, 8),
        "status_loss.png": (8, 8),
        "status_tilt.png": (8, 8),
        "status_near_miss.png": (8, 8),
        "status_leaving.png": (8, 8),
        "status_broke.png": (8, 8),
        "drone_dice.png": (8, 8),
        "drone_heart.png": (8, 8),
        "drone_memory.png": (8, 8),
        "drone_risk.png": (8, 8),
        "chip_white.png": (8, 8),
        "chip_red.png": (8, 8),
        "chip_green.png": (8, 8),
        "chip_black.png": (8, 8),
        "chip_purple.png": (8, 8),
        "chip_stack.png": (16, 16),
        "card_back.png": (8, 12),
        "card_face_blank.png": (8, 12),
        "bankroll_bar.png": (32, 4),
        "title_logo.png": (128, 32),
        "prompt_e.png": (8, 8),
    }
    for name, size in ui.items():
        expected.append((ROOT / "ui" / name, size, "ui"))

    ok = miss = bad = 0
    print("=== FILE CHECKLIST ===")
    for path, size, kind in expected:
        rel = path.relative_to(ROOT)
        if not path.exists():
            print(f"MISSING  [{kind}] {rel}")
            miss += 1
            continue
        im = Image.open(path)
        if im.size != size:
            print(f"BADSIZE  [{kind}] {rel} got {im.size} want {size}")
            bad += 1
        else:
            print(f"OK       [{kind}] {rel} {im.size}")
            ok += 1

    print("\n=== MANIFESTS ===")
    for d in sorted((ROOT / "furniture").iterdir()):
        if not d.is_dir():
            continue
        m = d / "manifest.json"
        if not m.exists():
            print(f"MISSING  {d.name}/manifest.json")
            miss += 1
            continue
        data = json.loads(m.read_text(encoding="utf-8"))
        print(f"OK       {d.name}/manifest.json  id={data.get('id')} type={data.get('type')}")

    print("\n=== CHAR GRID (opaque px / 16x32 cell, row1 front) ===")
    for name in [
        "baseline",
        "gru",
        "transformer",
        "llm",
        "llm_deliberate",
        "human_replay",
        "player",
    ]:
        im = Image.open(ROOT / "characters" / f"char_{name}.png")
        px = im.load()
        counts = [
            sum(
                1
                for y in range(32)
                for x in range(c * 16, (c + 1) * 16)
                if px[x, y][3] > 0
            )
            for c in range(7)
        ]
        print(f"  char_{name}: {counts}")

    print(f"\nTOTAL ok={ok} missing={miss} badsize={bad} expected={len(expected)}")


if __name__ == "__main__":
    main()
