"""Terraria-style pixel sprites for the 10 casino regulars, plus the "cast" image on the logic x risk map.

Each person is a 24x40 front-facing sprite drawn from a shared body template (2-tone shading, 1 px dark
outline), with clothes and one prop that say who they are. Saved at 10x for video.
    python -m experiments.addiction.sprites     # -> outputs/addiction/sprites/*.png and cast.png
"""
from PIL import Image, ImageDraw, ImageFont

from experiments.addiction.run import OUT, PEOPLE

W, H, SCALE = 24, 40, 10
SKIN = {"light": (241, 194, 160), "tan": (214, 160, 118), "brown": (160, 104, 68), "dark": (108, 68, 44)}
LOOK = {  # skin, hair color, hair style, shirt, pants, prop
    "sam": ("tan", (40, 30, 25), "short", (30, 30, 34), (40, 40, 60), "visor"),
    "priya": ("brown", (20, 15, 15), "long", (70, 110, 170), (35, 35, 45), "glasses"),
    "mike": ("light", (110, 75, 45), "short", (235, 235, 240), (55, 60, 75), "tie"),
    "ruth": ("light", (205, 205, 210), "bun", (150, 90, 140), (90, 80, 100), "glasses"),
    "linda": ("light", (225, 225, 230), "curly", (190, 120, 120), (120, 100, 110), "cardigan"),
    "gary": ("tan", (90, 70, 50), "short", (60, 110, 70), (50, 60, 90), "cap"),
    "jordan": ("dark", (25, 20, 20), "short", (200, 60, 60), (40, 45, 60), "hoodie"),
    "tony": ("tan", (60, 45, 35), "short", (110, 90, 70), (60, 75, 110), "hardhat"),
    "dana": ("brown", (50, 30, 20), "pony", (90, 90, 95), (45, 50, 70), "vest"),
    "alex": ("light", (150, 110, 70), "short", (35, 40, 55), (30, 32, 45), "suit"),
}
OUTLINE = (24, 20, 28)


def shade(c, k=0.75):
    return tuple(int(v * k) for v in c)


def sprite(name):
    skin_k, hair, style, shirt, pants, prop = LOOK[name]
    skin = SKIN[skin_k]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    R = lambda x0, y0, x1, y1, c: d.rectangle((x0, y0, x1, y1), fill=c)
    if style == "long":                                          # hair behind the head and shoulders
        R(7, 4, 16, 18, hair)
    R(8, 5, 15, 14, skin); R(14, 5, 15, 14, shade(skin, 0.88))   # head
    R(10, 15, 13, 15, shade(skin, 0.85))                         # neck
    top = {"short": [(8, 3, 15, 6)], "long": [(7, 3, 16, 6)], "bun": [(8, 4, 15, 6), (10, 1, 13, 3)],
           "curly": [(7, 3, 16, 7), (7, 7, 8, 10), (15, 7, 16, 10)], "pony": [(8, 3, 15, 6), (16, 5, 17, 11)]}[style]
    for box in top:
        R(*box, hair)
    R(10, 9, 10, 10, OUTLINE); R(13, 9, 13, 10, OUTLINE)         # eyes
    R(11, 12, 12, 12, shade(skin, 0.7))                          # mouth
    R(6, 16, 17, 27, shirt); R(14, 16, 17, 27, shade(shirt))     # torso
    R(4, 17, 5, 26, shirt); R(18, 17, 19, 26, shade(shirt))      # arms
    R(4, 27, 5, 28, skin); R(18, 27, 19, 28, skin)               # hands
    R(7, 28, 11, 36, pants); R(12, 28, 16, 36, shade(pants))     # legs
    R(6, 37, 11, 38, (45, 35, 30)); R(12, 37, 17, 38, (45, 35, 30))  # shoes
    if prop == "visor":
        R(7, 3, 16, 4, (40, 140, 70)); R(12, 5, 18, 5, (30, 110, 55))
    elif prop == "glasses":
        for x in (9, 12):
            d.rectangle((x, 8, x + 2, 10), outline=(185, 185, 205))
    elif prop == "tie":
        R(11, 16, 12, 24, (170, 40, 50)); R(9, 16, 10, 17, (250, 250, 250)); R(13, 16, 14, 17, (250, 250, 250))
    elif prop == "cardigan":
        R(6, 16, 8, 27, (120, 150, 170)); R(15, 16, 17, 27, (100, 130, 150))
    elif prop == "cap":
        R(7, 2, 16, 5, (190, 50, 45)); R(14, 5, 19, 5, (150, 40, 35))
    elif prop == "hoodie":
        R(6, 2, 17, 6, shirt); R(6, 6, 7, 15, shirt); R(16, 6, 17, 15, shade(shirt)); R(11, 19, 12, 22, (240, 240, 240))
    elif prop == "hardhat":
        R(7, 1, 16, 5, (245, 200, 40)); R(6, 5, 17, 5, (215, 170, 30))
    elif prop == "vest":
        R(6, 16, 9, 27, (240, 140, 30)); R(14, 16, 17, 27, (220, 120, 25)); R(6, 22, 17, 22, (230, 230, 120))
    elif prop == "suit":
        R(10, 16, 13, 20, (240, 240, 245)); R(11, 17, 12, 22, (40, 70, 130)); R(4, 25, 5, 25, (230, 190, 60))
    # 1 px outline around everything (the Terraria look)
    a = im.split()[3].load()
    px = im.load()
    for y in range(H):
        for x in range(W):
            if a[x, y] == 0 and any(0 <= x + dx < W and 0 <= y + dy < H and a[x + dx, y + dy] > 0
                                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = OUTLINE + (255,)
    return im


def font(size):
    for f in ("C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def cast():
    """All 10 on the logic (x) x risk tolerance (y) map, quadrant names in the corners."""
    Wc, Hc, pad, inner = 1600, 1200, 140, 260
    img = Image.new("RGB", (Wc, Hc), (22, 20, 34))
    d = ImageDraw.Draw(img)
    mid_x, mid_y = Wc // 2, Hc // 2
    d.line((pad, mid_y, Wc - pad, mid_y), fill=(70, 70, 95), width=3); d.line((mid_x, pad, mid_x, Hc - pad), fill=(70, 70, 95), width=3)
    f, fb, ft = font(26), font(34), font(44)
    d.text((Wc // 2, 40), "The cast: 10 casino regulars", fill=(250, 220, 120), font=ft, anchor="mm")
    d.text((Wc // 2, Hc - 35), "understands the odds  →", fill=(200, 200, 220), font=fb, anchor="mm")
    lab = Image.new("RGBA", (420, 60), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((210, 30), "risk tolerance  →", fill=(200, 200, 220), font=fb, anchor="mm")
    lab = lab.rotate(90, expand=True)
    img.paste(lab, (20, Hc // 2 - 210), lab)
    for (x, y, t) in ((pad, 95, "the action seeker"), (Wc - pad, 95, "the pro"),
                      (pad, Hc - 100, "the habit gambler"), (Wc - pad, Hc - 100, "the social visitor")):
        d.text((x, y), t, fill=(150, 150, 185), font=fb, anchor="la" if x < mid_x else "ra")
    taken = []
    for name, (logic, risk, _, _) in PEOPLE.items():
        sp = sprite(name).resize((W * 4, H * 4), Image.NEAREST)
        cx = inner + (logic - 1) / 4 * (Wc - 2 * inner)
        cy = Hc - inner + 40 - (risk - 1) / 4 * (Hc - 2 * inner)
        while any(abs(cx - a) < 110 and abs(cy - b) < 200 for a, b in taken):   # nudge overlapping people sideways
            cx -= 125
        taken.append((cx, cy))
        img.paste(sp, (int(cx - W * 2), int(cy - H * 2)), sp)
        d.text((cx, cy + H * 2 + 18), name.capitalize(), fill=(255, 255, 255), font=f, anchor="mm")
    return img


def main():
    out = OUT / "sprites"
    out.mkdir(parents=True, exist_ok=True)
    for name in PEOPLE:
        sprite(name).resize((W * SCALE, H * SCALE), Image.NEAREST).save(out / f"{name}.png")
    cast().save(OUT / "cast.png")
    print("wrote", out, "and", OUT / "cast.png")


if __name__ == "__main__":
    main()
