"""Loads the pixel art in assets/ (read-only) into pygame surfaces at 1x. The window scales everything up."""
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent / "assets"
DIRS = ("down", "up", "right")        # sheet rows; left = mirrored right


def load(path):
    return pygame.image.load(str(path)).convert_alpha()


class Art:
    def __init__(self):
        # Every furniture/tile/ui png by lowercase file stem, e.g. "slot_win", "carpet_a", "status_tilt".
        self.img = {p.stem.lower(): load(p) for d in ("furniture/*", "tiles", "ui") for p in ROOT.glob(f"{d}/*.png")}
        self.chars = {}

    def char(self, file):
        """{"down"|"up"|"right"|"left": [7 frames], "react": [6 frames]} for a 112x96 sheet + its *_react.png."""
        if file not in self.chars:
            sheet = load(ROOT / "characters" / file)
            frames = {d: [sheet.subsurface((c * 16, r * 32, 16, 32)) for c in range(7)] for r, d in enumerate(DIRS)}
            frames["left"] = [pygame.transform.flip(f, True, False) for f in frames["right"]]
            react = load(ROOT / "characters" / file.replace(".png", "_react.png"))
            frames["react"] = [react.subsurface((c * 16, 0, 16, 32)) for c in range(6)]
            self.chars[file] = frames
        return self.chars[file]
