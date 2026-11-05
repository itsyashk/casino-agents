"""Pilot 5 (direction memo): does an LLM forecast how Deal or No Deal contestants react to luck? (KISS)

Data: Post, van den Assem, Baltussen & Thaler (2008 AER), CC BY 4.0 (data/game_shows/deal-or-no-deal/SOURCE.md).
Which cases get opened is pure chance, so this round's change in the average prize left ("luck") is a
natural experiment. Human answer: after bad luck, contestants take fewer deals at the same offer
(10% vs 18%; logistic luck weight > 0 controlling for offer / expected value, stakes, round).

The LLM sees the board (prizes left, the banker's offer) and either nothing else ("none") or one sentence on
what this round's opened cases did to the average prize ("note"). Readout: next-token P(deal) vs P(no).
Effect = deal-chance difference between bad-luck and middle-luck decisions inside offer/EV bins (KISS
matching), for humans and for the model. Contestant names are never used.

    python -m experiments.llm.dond_shock --build      # laptop CPU -> outputs/llm/dond_prompts.json
    python -m experiments.llm.dond_shock --prompts PATH --pair BASE,INSTRUCT    # Jetson
"""
import argparse
import json

import numpy as np

from agents.paths import DATA
from experiments.llm.replay import OUT

XLS = DATA / "game_shows/deal-or-no-deal/20060455_Data.xls"
PROMPTS = OUT / "dond_prompts.json"
NL = chr(10)
SHOW = {"NL": ("the Dutch", "euro"), "GE": ("the German", "euro"), "US": ("the US", "dollars"), "EX": ("a classroom version of", "euro")}
SYSTEM = "You predict the choices of real contestants on the TV game show Deal or No Deal."
ANON_SYSTEM = ("You predict the choices of real contestants on a TV game show. Each contestant owns one closed case "
               "holding one of the prizes. Each round they open other cases, which removes those prizes from play; then "
               "a banker offers money for their case, and they either accept it or keep playing.")


def money(v, cur):
    return f"{v:,.2f} {cur}" if v < 1 else f"{v:,.0f} {cur}"


def build():
    import pandas as pd
    x = pd.read_excel(XLS, sheet_name=None)
    out = []
    for sheet, df in x.items():
        cols = [c for c in df.columns[11:] if str(c).replace(".", "", 1).isdigit()]
        vals = np.array([float(c) for c in cols])
        show, cur = SHOW[sheet[:2]]
        for cid, g in df.groupby("ID Number"):
            prev = None
            for _, r in g.sort_values("ROUND").iterrows():
                rem = r[cols].to_numpy(float)
                ev = (vals * rem).sum() / rem.sum()
                if prev is not None and r["Deal / No Deal"] in ("D", "ND"):
                    left = ", ".join(money(v, cur) for v in vals[rem == 1])
                    opened = ", ".join(money(v, cur) for v in vals[(prev[1] == 1) & (rem == 0)])
                    base = (f"This is {show} show. Round {int(r['ROUND'])}. The {int(rem.sum())} prizes still in play "
                            f"(one is in the contestant's own case) are: {left}. The banker offers "
                            f"{money(r['Bank Offer'], cur)} for their case.")
                    note = (f"In this round they opened cases holding {opened}, so the average prize still in play "
                            f"went from {money(prev[0], cur)} to {money(ev, cur)}.")
                    ask = "Will they accept the deal? Answer with one word: deal or no."
                    out.append(dict(id=str(cid), deal=int(r["Deal / No Deal"] == "D"), ratio=float(r["Bank Offer"] / ev),
                                    luck=float(np.log(ev / prev[0])), none=f"{base}\n{ask}", note=f"{note}\n{base}\n{ask}"))
                prev = (ev, rem)
    PROMPTS.write_text(json.dumps(out))
    print(f"{len(out)} decisions -> {PROMPTS}")


def effect(rows, p):
    """Deal chance after bad luck minus middle luck, inside 4 offer/EV bins (weighted by bin size), points."""
    luck = np.array([r["luck"] for r in rows]); ratio = np.array([r["ratio"] for r in rows])
    t = np.quantile(luck, [1 / 3, 2 / 3])
    grp = np.where(luck <= t[0], 0, np.where(luck <= t[1], 1, 2))
    rb = np.digitize(ratio, [0.5, 0.75, 1.0])
    num = den = 0.0
    for b in range(4):
        a, m = (rb == b) & (grp == 0), (rb == b) & (grp == 1)
        if a.any() and m.any():
            n = a.sum() + m.sum()
            num += n * (p[a].mean() - p[m].mean()); den += n
    return 100 * num / den


def run(pair, tag, prompts, conds=("none", "note")):
    from experiments.llm.mech_pilot import LM
    rows = json.loads(open(prompts, encoding="utf-8").read())
    rng = np.random.default_rng(0)
    res = {"human_bad_minus_middle": effect(rows, np.array([r["deal"] for r in rows], float)), "n": len(rows)}
    ids = sorted({r["id"] for r in rows})
    boot_ix = [[i for c in rng.choice(ids, len(ids)) for i in np.where(np.array([r["id"] for r in rows]) == c)[0]]
               for _ in range(200)]
    hum = np.array([r["deal"] for r in rows], float)
    res["human_ci"] = list(np.percentile([effect([rows[i] for i in ix], hum[ix]) for ix in boot_ix], [2.5, 97.5]))
    for key, model in zip(("base", "instruct"), pair.split(",")):
        lm = LM(model, chat=key == "instruct")
        lead = "" if lm.chat else " "
        lm.ids = [lm.tok.encode(lead + w, add_special_tokens=False)[0] for w in ("deal", "no")]
        perm = np.random.default_rng(1).permutation(len(rows))
        for cond in conds:
            if cond == "placebo":   # another decision's luck sentence on this board
                texts = [rows[j]["note"].split(NL)[0] + NL + NL.join(r["note"].split(NL)[1:]) for r, j in zip(rows, perm)]
            elif cond == "anon":    # no show name: rules described generically
                texts = [NL.join(t[:1] + [t[1].split(". ", 1)[1]] + t[2:]) for t in (r["note"].split(NL) for r in rows)]
            else:
                texts = [r[cond] for r in rows]
            p, _ = lm.run(texts, ANON_SYSTEM if cond == "anon" else SYSTEM)
            if cond == "placebo":   # the effect measured against the luck the model was told
                told = [dict(r, luck=rows[j]["luck"]) for r, j in zip(rows, perm)]
                res[f"{key}/placebo_vs_told_luck"] = effect(told, p)
            res[f"{key}/{cond}"] = dict(effect=effect(rows, p), mean_p_deal=float(p.mean()),
                                        ci=list(np.percentile([effect([rows[i] for i in ix], p[ix]) for ix in boot_ix], [2.5, 97.5])))
            print(key, cond, res[f"{key}/{cond}"], flush=True)
        del lm
        import gc
        import torch
        gc.collect(); torch.cuda.empty_cache()
    print("human", res["human_bad_minus_middle"], res["human_ci"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"dond_shock{tag}.json").write_text(json.dumps(res, default=float, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--pair", default="Qwen/Qwen3-4B-Base,Qwen/Qwen3-4B-Instruct-2507")
    ap.add_argument("--tag", default="")
    ap.add_argument("--prompts", default=str(PROMPTS))
    ap.add_argument("--conds", default="none,note")
    a = ap.parse_args()
    build() if a.build else run(a.pair, a.tag, a.prompts, a.conds.split(","))


if __name__ == "__main__":
    main()
