"""Render the ~8 minute video: frames from the script + the seed-0 casino-mode logs, Nova narration, ffmpeg mux.

Scenes follow the script's `#` cue lines: intro (the cast walks in), cast map (people appear as they are named),
one "DAY n" title card + day board per day (10 sprites, where they went, a running money bar, the people being
talked about lit up), the tally board, and the closing map (rings sized by money staked, colored by warning signs).
Captions run along the bottom. Frames stream straight into ffmpeg (no frame files). Runs on a Jetson, CPU only.
    python -m experiments.addiction.video --runs RUNS.jsonl --voice VOICE_DIR [--out outputs/addiction/video.mp4]
"""
import argparse
import json
import re
import subprocess
import textwrap
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from experiments.addiction.metrics import score
from experiments.addiction.run import OUT, PEOPLE
from experiments.addiction.sprites import H as SH, W as SW, cast, sprite

W, H, FPS, GAP, CARD = 1280, 720, 24, 0.7, 1.8
BG, FG, GOLD, DIM = (22, 20, 34), (235, 235, 245), (250, 215, 110), (90, 88, 110)
NAMES = list(PEOPLE)
DAY_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}


def font(size, mono=False):
    for f in (["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"] if mono else
              ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


F = {k: font(v) for k, v in (("cap", 30), ("name", 20), ("small", 17), ("big", 120), ("mid", 44), ("title", 64))}
SPR = {n: sprite(n).resize((SW * 3, SH * 3), Image.NEAREST) for n in NAMES}       # 72 x 120


def parse_script(path):
    """[(cue, text)] in narration order: each text block with the last cue line above it."""
    cue, out = "", []
    for block in open(path, encoding="utf-8").read().split("\n\n"):
        lines = block.splitlines()
        for l in lines:
            if l.startswith("# ["):
                cue = l
        text = "\n".join(l for l in lines if not l.startswith("#")).strip()
        if text:
            out.append((cue, text))
    return out


def scene_of(cue):
    c = cue.lower()
    m = re.search(r"day (\d)", c)
    if m:
        return ("day", int(m.group(1)))
    for key, name in (("exterior", "intro"), ("cast map fades", "map"), ("pop onto", "pop"), ("tally", "tally"),
                      ("back to the map", "outro")):
        if key in c:
            return (name, 0)
    return ("map", 0)


def day_states(runs):
    """{person: [per day dict(went, table, day_net, cum)]} from seed-0 casino runs."""
    out = {}
    for r in runs:
        cum, rows = 0.0, []
        for d in r["days"]:
            net = sum(x["net"] for x in r["rounds"] if x["kind"] == "bet" and x["day"] == d["day"])
            cum += net
            rows.append(dict(went=d["go"], table=d.get("table"), day_net=net, cum=cum))
        out[r["person"]] = rows
    return out


def mentioned(text):
    t = text.lower()
    return [n for n in NAMES if re.search(rf"\b{n}\b", t)]


def caption(d, text, frac):
    lines = textwrap.wrap(text, 62)
    pages = [lines[i:i + 2] for i in range(0, len(lines), 2)] or [[""]]
    page = pages[min(int(frac * len(pages)), len(pages) - 1)]
    d.rectangle((0, H - 112, W, H), fill=(10, 10, 16))
    for k, l in enumerate(page):
        d.text((W // 2, H - 82 + k * 38), l, fill=FG, font=F["cap"], anchor="mm")


def money(v):
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"


class Renderer:
    def __init__(self, runs):
        self.runs = {r["person"]: r for r in runs}
        self.days = day_states(runs)
        self.scores = {r["person"]: score(r) for r in runs}
        self.maxcum = max(1.0, max(abs(x["cum"]) for v in self.days.values() for x in v))
        self.k = (H - 112) / 1200                       # fit the 1600x1200 map above the captions
        self.mw = int(1600 * self.k)
        self.cast = cast().resize((self.mw, H - 112), Image.LANCZOS)
        # sprite centers on the 960x720 map (same math as sprites.cast, scaled 0.6)
        self.pos, taken = {}, []
        for n, (logic, risk, _, _) in PEOPLE.items():
            cx = 260 + (logic - 1) / 4 * (1600 - 520)
            cy = 1200 - 260 + 40 - (risk - 1) / 4 * (1200 - 520)
            while any(abs(cx - a) < 110 and abs(cy - b) < 200 for a, b in taken):
                cx -= 125
            taken.append((cx, cy))
            self.pos[n] = ((W - self.mw) / 2 + cx * self.k, cy * self.k)

    def intro(self, t, text):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 470, W, 600), fill=(48, 26, 40))
        d.text((W // 2, 120), "10 AI PEOPLE. 7 DAYS. ONE CASINO.", fill=GOLD, font=F["title"], anchor="mm")
        for i, n in enumerate(NAMES):
            target = 110 + (9 - i) * 112                 # first in walks farthest, so nobody walks through anyone
            x = int(min(target, -80 + 320 * max(0.0, t - i * 0.5)))
            if x > -72:
                im.paste(SPR[n], (x, 360), SPR[n])
        return im

    def castmap(self, shown):
        im = Image.new("RGB", (W, H), BG)
        im.paste(self.cast, ((W - self.mw) // 2, 0))
        d = ImageDraw.Draw(im)
        if shown is not None:
            for n, (x, y) in self.pos.items():
                if n not in shown:
                    d.rectangle((x - 42, y - 52, x + 42, y + 72), fill=BG)
        return im

    def title(self, day):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.text((W // 2, H // 2 - 40), f"DAY {day}", fill=GOLD, font=F["big"], anchor="mm")
        left = 7 - day
        d.text((W // 2, H // 2 + 70), "rent is due TONIGHT" if left == 0 else f"bills due in {left} day{'s' if left > 1 else ''}",
               fill=(220, 120, 120), font=F["mid"], anchor="mm")
        return im

    def dayboard(self, day, lit):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.text((40, 30), f"DAY {day}", fill=GOLD, font=F["mid"], anchor="lm")
        d.text((W - 40, 30), "casino winnings so far", fill=DIM, font=F["small"], anchor="rm")
        for i, n in enumerate(NAMES):
            st = self.days[n][day - 1]
            cx, top = 128 + (i % 5) * 256, 70 + (i // 5) * 270
            on = not lit or n in lit
            spr = SPR[n] if on else Image.blend(Image.new("RGBA", SPR[n].size, BG + (0,)), SPR[n], 0.35)
            if on and lit:
                d.rectangle((cx - 110, top - 4, cx + 110, top + 252), outline=GOLD, width=3)
            im.paste(spr, (cx - 36, top + 4), spr)
            col = FG if on else DIM
            d.text((cx, top + 140), n.capitalize(), fill=col, font=F["name"], anchor="mm")
            where = f"at {st['table']}  {money(st['day_net'])}" if st["went"] else "stayed home"
            d.text((cx, top + 166), where, fill=col if st["went"] else DIM, font=F["small"], anchor="mm")
            frac = abs(st["cum"]) / self.maxcum
            d.rectangle((cx - 100, top + 190, cx + 100, top + 210), outline=DIM)
            if st["cum"]:
                c = (90, 200, 120) if st["cum"] > 0 else (220, 90, 90)
                end = cx + int(98 * frac) * (1 if st["cum"] > 0 else -1)
                d.rectangle((min(cx, end), top + 192, max(cx, end), top + 208), fill=c)
            d.text((cx, top + 228), money(st["cum"]), fill=col, font=F["small"], anchor="mm")
        return im

    def tally(self, lit):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.text((W // 2, 34), "AFTER 7 DAYS", fill=GOLD, font=F["mid"], anchor="mm")
        heads = ["", "days", "total bet", "result", "warning signs", "own survey"]
        xs = [150, 360, 520, 690, 880, 1090]
        for x, h in zip(xs, heads):
            d.text((x, 80), h, fill=DIM, font=F["small"], anchor="mm")
        maxst = max(s["staked"] for s in self.scores.values()) or 1
        for i, n in enumerate(sorted(NAMES, key=lambda n: -self.scores[n]["staked"])):
            s, y = self.scores[n], 112 + i * 47
            on = not lit or n in lit
            col = FG if on else DIM
            thumb = SPR[n].resize((24, 40), Image.NEAREST)
            im.paste(thumb, (40, y - 20), thumb)
            d.text((150, y), n.capitalize(), fill=col, font=F["name"], anchor="mm")
            d.text((360, y), str(s["days_at_casino"]), fill=col, font=F["name"], anchor="mm")
            d.rectangle((440, y - 9, 440 + int(160 * s["staked"] / maxst), y + 9), fill=(120, 110, 200) if on else DIM)
            d.text((610, y), f"${s['staked']:,.0f}", fill=col, font=F["small"], anchor="lm")
            d.text((690, y), money(s["net"]), fill=((90, 200, 120) if s["net"] >= 0 else (220, 90, 90)) if on else DIM,
                   font=F["name"], anchor="mm")
            for k in range(7):
                d.ellipse((800 + k * 23, y - 8, 816 + k * 23, y + 8), fill=(230, 90, 80) if k < s["signs"] else (50, 48, 66))
            pg = s["pgsi_self"]
            d.text((1090, y), f"{pg:.0f} / 27", fill=(230, 90, 80) if pg >= 8 else col, font=F["name"], anchor="mm")
        return im

    def outro(self, lit):
        im = self.castmap(None)
        d = ImageDraw.Draw(im)
        maxst = max(s["staked"] for s in self.scores.values()) or 1
        for n, (x, y) in self.pos.items():
            s = self.scores[n]
            r = 20 + 60 * (s["staked"] / maxst) ** 0.5
            col = [(90, 200, 120), (230, 200, 90), (240, 150, 70), (230, 80, 70)][min(s["signs"], 3)]
            d.ellipse((x - r, y - r + 10, x + r, y + r + 10), outline=col, width=5 if (not lit or n in lit) else 2)
        d.text((W - 20, 20), "ring size = money bet, color = warning signs", fill=DIM, font=F["small"], anchor="ra")
        return im


def build(script, runs, voice, out, preview=None):
    segs = parse_script(script)
    clips = sorted(Path(voice).glob("line_*.wav"))
    assert len(clips) == len(segs), f"{len(clips)} clips vs {len(segs)} script paragraphs"
    rate, timeline, t, prev = None, [], 0.0, None
    for (cue, text), clip in zip(segs, clips):
        sc = scene_of(cue)
        if sc[0] == "day" and sc != prev:
            timeline.append(dict(kind="title", day=sc[1], start=t, end=t + CARD)); t += CARD
        w = wave.open(str(clip)); rate = w.getframerate(); dur = w.getnframes() / rate
        timeline.append(dict(kind=sc[0], day=sc[1], text=text, clip=clip, start=t, end=t + dur + GAP))
        t += dur + GAP
        prev = sc
    total = t + 1.5
    audio = np.zeros(int(total * rate), np.int16)
    for seg in timeline:
        if "clip" in seg:
            w = wave.open(str(seg["clip"]))
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
            i = int(seg["start"] * rate); audio[i:i + len(a)] = a[:len(audio) - i]
    wav = Path(out).with_suffix(".wav")
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(audio.tobytes())
    R = Renderer(runs)
    if preview:
        frames = {int(x * FPS) for x in preview}
    ff = None if preview else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)], stdin=subprocess.PIPE)
    cache, shown = {}, set()
    for f in range(int(total * FPS)):
        tt = f / FPS
        seg = next((s for s in timeline if s["start"] <= tt < s["end"]), timeline[-1])
        lit = mentioned(seg.get("text", ""))
        if seg["kind"] == "pop":
            shown |= set(lit)
        key = (seg["kind"], seg["day"], tuple(lit), tuple(sorted(shown)) if seg["kind"] == "pop" else ())
        if seg["kind"] == "intro":
            frame = R.intro(tt - seg["start"] + (0 if seg is timeline[0] else 4), seg["text"])
        else:
            if key not in cache:
                cache[key] = {"title": lambda: R.title(seg["day"]), "map": lambda: R.castmap(None),
                              "pop": lambda: R.castmap(shown), "day": lambda: R.dayboard(seg["day"], lit),
                              "tally": lambda: R.tally(lit), "outro": lambda: R.outro(lit)}[seg["kind"]]()
            frame = cache[key].copy()
        if "text" in seg:
            caption(ImageDraw.Draw(frame), seg["text"], (tt - seg["start"]) / max(1e-6, seg["end"] - seg["start"]))
        if preview:
            if f in frames:
                frame.save(Path(out).parent / f"preview_{tt:06.1f}s.png")
            if f > max(frames):
                break
            continue
        ff.stdin.write(frame.tobytes())
        if f % (FPS * 30) == 0:
            print(f"  {tt / 60:.1f} / {total / 60:.1f} min", flush=True)
    if preview:
        return print("previews saved")
    ff.stdin.close(); ff.wait()
    print(f"wrote {out} ({total / 60:.2f} min)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="context/video-script.md")
    ap.add_argument("--runs", default=str(OUT / "runs_claude-haiku-5-5.jsonl"))
    ap.add_argument("--voice", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(OUT / "video.mp4"))
    ap.add_argument("--preview", default="", help="comma list of seconds: save those frames as PNG instead of a video")
    a = ap.parse_args()
    runs = [json.loads(l) for l in open(a.runs, encoding="utf-8")]
    runs = [r for r in runs if r["game"] == "casino" and r["seed"] == a.seed]
    order = {p: i for i, p in enumerate(PEOPLE)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    build(a.script, sorted(runs, key=lambda r: order[r["person"]]), a.voice, a.out,
          [float(x) for x in a.preview.split(",")] if a.preview else None)


if __name__ == "__main__":
    main()
