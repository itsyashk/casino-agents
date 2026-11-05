"""Pilot 4 (direction memo): does an LLM forecast how poker players react to a random big loss? (KISS)

Same held-out post-all-in hands as experiments/poker_tilt_models.py (covered players, equity-matched; real
effect on raising in hands 1-5: losers +4.4 points over winners; poker transformer: +1.7). The LLM sees the
situation as text (table size, position, stack, pot, amount to call, raises so far; cards hidden) and either
one extra sentence about the all-in k hands ago ("lost" / "won", pot size) or none. Readout = next-token
probabilities of fold / check / call / raise. vol = call + raise; raise = raise.
Effect = loser minus winner, equity-matched (analysis.tilt_report.estimate), per event over hands 1-5.

    python -m experiments.llm.poker_shock --build        # laptop, CPU: -> outputs/llm/poker_shock_prompts.json
    python -m experiments.llm.poker_shock --pair BASE,INSTRUCT   # Jetson: -> outputs/llm/poker_shock<tag>.json
"""
import argparse
import glob
import json
import os

import numpy as np

from experiments.llm.replay import OUT

PROMPTS = OUT / "poker_shock_prompts.json"
POS = {0: "in the small blind", 1: "in the big blind", 2: "on the button", 3: "in the cutoff", 4: "in the hijack"}
SYSTEM = "You predict the choices of real online poker players (No-Limit Hold'em cash games, 2009)."
WORDS = ("fold", "check", "call", "raise")


def build(n_events=800, seed=0):
    from experiments.poker_tilt_models import OUT as ROWS
    parts = [np.load(f) for f in sorted(glob.glob(os.path.join(ROWS, "*.npz")))]
    parts = [p for p in parts if "floats" in p]
    off = np.cumsum([0] + [len(p["ev"]) for p in parts])[:-1]
    ev = np.concatenate([p["ev"] for p in parts])
    F = np.concatenate([p["floats"] for p in parts]).astype(np.float32)
    I = np.concatenate([p["ints"] for p in parts])
    lab = np.concatenate([p["label"] for p in parts])
    dev = np.concatenate([p["dec_ev"] + o for p, o in zip(parts, off)])
    dk = np.concatenate([p["dec_k"] for p in parts])
    rng = np.random.default_rng(seed)
    pick = np.concatenate([rng.choice(np.where(ev[:, 2] == l)[0], n_events // 2, replace=False) for l in (0, 1)])
    keep = np.isin(dev, pick) & (dk <= 5)
    out = []
    for i in np.where(keep)[0]:
        e = ev[dev[i]]
        f, n = F[i], int(I[i][1])
        stack, pot, call = (float(np.expm1(f[j] * 5)) for j in (0, 2, 3))
        raises = int(round(f[5] * 4))
        pos = POS.get(int(I[i][0]), "in an early position")
        k = int(dk[i])
        base = (f"A player is at a {n}-handed table. Their cards are hidden from you. It is preflop: they are {pos}, "
                f"their stack is {stack:.0f} big blinds, the pot is {pot:.1f} big blinds, it costs them {call:.1f} big "
                f"blinds to call, and there {'has been 1 raise' if raises == 1 else f'have been {raises} raises'} so far.")
        shock = (f"{k} hand{'s' if k > 1 else ''} ago, this player {'lost' if e[2] else 'won'} a {e[3]:.0f}-big-blind "
                 f"all-in that was decided by the last cards (both hands were shown).")
        ask = "What will they do? Answer with one word: fold, check, call, or raise."
        out.append(dict(event=int(dev[i]), pid=float(e[0]), equity=float(e[1]), lost=int(e[2]), k=k, label=int(lab[i]),
                        to_call=call, none=f"{base}\n{ask}", note=f"{shock}\n{base}\n{ask}"))
    PROMPTS.write_text(json.dumps(out))
    print(f"{len(out)} decisions from {len(set(r['event'] for r in out))} events -> {PROMPTS}")


def run(pair, tag, prompts=PROMPTS):
    from analysis.tilt_report import estimate, fmt
    from experiments.llm.mech_pilot import LM
    rows = json.loads(open(prompts, encoding="utf-8").read())
    evs = sorted({r["event"] for r in rows})
    ei = {e: j for j, e in enumerate(evs)}
    first = {}
    for r in rows:
        first.setdefault(r["event"], r)
    ed = dict(pid=np.array([first[e]["pid"] for e in evs]), equity=np.array([first[e]["equity"] for e in evs]),
              lost=np.array([first[e]["lost"] for e in evs], float))
    idx = np.array([ei[r["event"]] for r in rows])
    per_event = lambda x: np.bincount(idx, x, len(evs)) / np.bincount(idx, minlength=len(evs))
    res = {"human": {}}
    for name, cut in (("vol", 2), ("raise", 3)):
        res["human"][name] = estimate(per_event(np.array([r["label"] >= cut for r in rows], float)), ed, np.ones(len(evs), bool))
    for key, model in zip(("base", "instruct"), pair.split(",")):
        lm = LM(model, chat=key == "instruct")
        lead = "" if lm.chat else " "
        lm.ids = [lm.tok.encode(lead + w, add_special_tokens=False)[0] for w in WORDS]
        for cond in ("none", "note"):
            probs = []
            for i in range(0, len(rows), 8):
                users = [r[cond] for r in rows[i:i + 8]]
                with lm.t.no_grad():
                    o = lm.m(**lm.enc(users, SYSTEM), logits_to_keep=1)
                probs.append(lm.t.softmax(o.logits[:, -1, lm.ids].float(), -1).cpu().numpy())
            p = np.concatenate(probs)
            res[f"{key}/{cond}"] = {"vol": estimate(per_event(p[:, 2] + p[:, 3]), ed, np.ones(len(evs), bool)),
                                    "raise": estimate(per_event(p[:, 3]), ed, np.ones(len(evs), bool)),
                                    "mean_p_raise": float(p[:, 3].mean())}
            print(key, cond, {m: fmt(res[f"{key}/{cond}"][m]) for m in ("vol", "raise")}, flush=True)
        del lm
        import gc
        import torch
        gc.collect(); torch.cuda.empty_cache()
    print("human", {m: fmt(res["human"][m]) for m in ("vol", "raise")})
    (OUT / f"poker_shock{tag}.json").write_text(json.dumps(res, default=float, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--pair", default="Qwen/Qwen3-4B-Base,Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--tag", default="")
    ap.add_argument("--prompts", default=str(PROMPTS))
    a = ap.parse_args()
    build() if a.build else run(a.pair, a.tag, a.prompts)


if __name__ == "__main__":
    main()
