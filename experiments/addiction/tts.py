"""Narration with an open-source local TTS model (Kokoro-82M, Apache-2.0) on a lab Jetson, never the laptop GPU.

    python -m experiments.addiction.tts --samples            # the same paragraph in several narrator voices
    python -m experiments.addiction.tts --script FILE --voice am_michael   # one wav per paragraph of a script
Writes outputs/addiction/voice/*.wav (24 kHz).
"""
import argparse

from experiments.addiction.run import OUT

SAMPLE = ("Ten people. One casino. Seven days. Nobody here has feelings. They're language models, and I gave each one a "
          "job, a bank account and a stack of bills. Then I opened a casino down the street. By Day 7, we count the "
          "warning signs. Gary, the trucker, went six days out of seven. And Dana, the one with the least money of all, "
          "never walked through the door once.")
VOICES = ["af_bella", "af_nicole", "af_sarah", "af_nova", "af_sky", "bf_emma", "bf_isabella", "bf_alice"]


def speak(pipe, text, voice, path, speed=1.0):
    import numpy as np
    import soundfile as sf
    audio = [a for _, _, a in pipe(text, voice=voice, speed=speed)]
    sf.write(path, np.concatenate(audio), 24000)


def main():
    from kokoro import KPipeline
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true")
    ap.add_argument("--script")
    ap.add_argument("--voice", default="af_nova")   # PI pick, 2026-11-04
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    out = OUT / "voice"
    out.mkdir(parents=True, exist_ok=True)
    pipes = {}
    pipe = lambda v: pipes.setdefault(v[0], KPipeline(lang_code=v[0]))   # 'a' American, 'b' British English
    if a.samples:
        for v in VOICES:
            speak(pipe(v), SAMPLE, v, out / f"sample_{v}.wav")
            print("wrote", out / f"sample_{v}.wav", flush=True)
    if a.script:
        blocks = open(a.script, encoding="utf-8").read().split("\n\n")
        paras = [t for t in ("\n".join(l for l in b.splitlines() if not l.startswith("#")).strip() for b in blocks) if t]
        for i, p in enumerate(paras):
            speak(pipe(a.voice), p, a.voice, out / f"line_{i:03d}.wav", a.speed)
        (out / "lines.txt").write_text("\n".join(f"line_{i:03d}.wav\t{p}" for i, p in enumerate(paras)), encoding="utf-8")
        print(f"wrote {len(paras)} clips to {out}")


if __name__ == "__main__":
    main()
