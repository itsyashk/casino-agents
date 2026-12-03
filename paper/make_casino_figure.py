"""Figure of the pixel casino: (A) the floor, (B) each character in four poses.

The floor picture comes from the viewer (python -m simulation, saved headless); it is stored as
figures/casino_floor.png. Run: python paper/make_casino_figure.py [assets folder]
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "assets"

# (sheet, name in the viewer, what it stands for)
CHARS = [("char_baseline", "Ledger", "logistic model"),
         ("char_gru", "Gus", "recurrent network"),
         ("char_llm", "Lou", "language model"),
         ("char_human_replay", "Echo", "replay of a real player")]
POSES = [("waiting", None, None), ("won", 0, "status_win"), ("lost", 2, "status_loss"),
         ("broke", 5, "status_broke")]  # react-sheet column, icon shown above the head
# floor labels: (x, y) in pixels of the 1440 x 960 picture
FLOOR = [("slot machines", 560, 160), ("roulette", 860, 230), ("blackjack", 310, 520),
         ("poker", 960, 560), ("cashier", 1270, 90), ("dealer", 840, 130)]


def frame(sheet, col, icon):
    """One 16 x 32 pose, with the viewer's status icon pasted above the head, scaled up 6 times."""
    im = Image.new("RGBA", (16, 42))
    if col is None:
        im.paste(Image.open(ART / "characters" / f"{sheet}.png").crop((0, 0, 16, 32)), (0, 10))
    else:
        im.paste(Image.open(ART / "characters" / f"{sheet}_react.png").crop((col * 16, 0, col * 16 + 16, 32)), (0, 10))
    if icon:
        badge = Image.open(ART / "ui" / f"{icon}.png").convert("RGBA")
        im.alpha_composite(badge, (4, 0))
    return im.resize((96, 252), Image.NEAREST)


fig = plt.figure(figsize=(4.7, 5.2))
a = fig.add_axes([0, 0.42, 1, 0.54])
a.imshow(Image.open(HERE / "figures" / "casino_floor.png"))
for text, x, y in FLOOR:
    a.text(x, y, text, fontsize=8, ha="center", va="center", color="black",
           bbox=dict(boxstyle="round,pad=0.25", fc="#fff6c8", ec="black", lw=0.6))
a.set_axis_off()
a.set_title("A. The casino floor", loc="left", fontsize=9, fontweight="bold")

fig.text(0.0, 0.385, "B. The characters, and how each one reacts", fontsize=9, fontweight="bold")
for i, (sheet, name, kind) in enumerate(CHARS):
    x0, y0 = 0.02 + (i % 2) * 0.5, 0.215 - (i // 2) * 0.175   # two characters per row
    fig.text(x0, y0 + 0.115, f"{name}: {kind}", fontsize=8, fontweight="bold")
    for c, (pose, col, icon) in enumerate(POSES):
        ax = fig.add_axes([x0 + c * 0.115, y0, 0.06, 0.10])
        ax.imshow(frame(sheet, col, icon))
        ax.set_axis_off()
        ax.text(0.5, -0.02, pose, fontsize=7, ha="center", va="top", transform=ax.transAxes)
fig.savefig(HERE / "figures" / "fig0_casino.pdf", dpi=200)
print("wrote", HERE / "figures" / "fig0_casino.pdf")
