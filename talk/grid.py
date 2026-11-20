"""Tile slide PNGs into labeled grids of 6 (3x2) for review."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(sys.argv[1]); files = sorted(d.glob("s*.png"))
for g in range(0, len(files), 6):
    ims = [Image.open(f).resize((800, 450)) for f in files[g:g + 6]]
    sheet = Image.new("RGB", (1620, 1390), "#888888")
    for i, im in enumerate(ims):
        x, y = 10 + (i % 2) * 810, 10 + (i // 2) * 460
        sheet.paste(im, (x, y)); ImageDraw.Draw(sheet).text((x + 6, y + 4), files[g + i].stem, fill="red")
    sheet.save(d / f"grid{g // 6 + 1}.png")
print(len(files))
