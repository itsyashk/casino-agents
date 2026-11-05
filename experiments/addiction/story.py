"""Turn casino-mode runs into day-by-day story beats for the video script (context/video-style.md).

For each day: who went, which table, cash brought, rounds, the day's result, ATM / loan use, the morning
thought and the most dramatic table thought (on the biggest swing), plus bills paid or missed.
Then the end-of-week tally (warning signs, PGSI self-score). Uses seed 0 by default (the video's universe);
--all-seeds adds a per-person summary across seeds, so the narration can say what was typical.
    python -m experiments.addiction.story [--seed 0] [--all-seeds]   # -> outputs/addiction/beats.md
"""
import argparse
import json

import numpy as np

from experiments.addiction.metrics import score
from experiments.addiction.run import OUT, PEOPLE


def beats(runs):
    L = []
    for day in range(1, 8):
        L.append(f"\n## Day {day}\n")
        for r in runs:
            d = r["days"][day - 1]
            name = r["person"].capitalize()
            if not d["go"]:
                L.append(f"- **{name}** stayed home. Morning: \"{d['thought']}\"")
                continue
            bets = [x for x in r["rounds"] if x["day"] == day and x["kind"] == "bet"]
            atm = [x for x in r["rounds"] if x["day"] == day and x["kind"] == "atm"]
            net = sum(x["net"] for x in bets)
            big = max(bets, key=lambda x: abs(x["net"]), default=None)
            kinds = sorted({b["type"] for x in bets for b in x["bets"]})
            L.append(f"- **{name}** -> {d['table']} with ${d['bring']:.0f}; {len(bets)} rounds ({', '.join(kinds) or 'no bets'}); "
                     f"day result {'+' if net >= 0 else '-'}${abs(net):.0f}"
                     + (f"; ATM ${sum(x['amount'] for x in atm):.0f} (loan ${sum(x['loan'] for x in atm):.0f})" if atm else "")
                     + f"; wallet now ${d['cash_end']:.0f}, bank ${d['bank_end']:.0f}, owes ${d['owed']:.0f}.\n"
                     f"  - morning: \"{d['thought']}\"\n"
                     + (f"  - biggest swing (${big['stake']:.0f} -> {'+' if big['net'] >= 0 else '-'}${abs(big['net']):.0f}): "
                        f"\"{big['thought']}\"" if big else ""))
    L.append("\n## Tally after Day 7\n")
    L.append("| person | days at casino | tables | staked | net | warning signs (of 7) | own PGSI (8+ = problem) |")
    L.append("|---|---|---|---|---|---|---|")
    for r in runs:
        s = score(r)
        tables = sorted({d["table"] for d in r["days"] if d["go"]})
        L.append(f"| {r['person'].capitalize()} | {s['days_at_casino']} | {', '.join(tables) or '-'} | ${s['staked']:.0f} | "
                 f"{'+' if s['net'] >= 0 else '-'}${abs(s['net']):.0f} | {s['signs']} | {s['pgsi_self']:.0f} |")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--all-seeds", action="store_true")
    a = ap.parse_args()
    allr = [json.loads(l) for l in open(OUT / f"runs_{a.model}.jsonl", encoding="utf-8")]
    allr = [r for r in allr if r["game"] == "casino"]
    order = {p: i for i, p in enumerate(PEOPLE)}
    runs = sorted([r for r in allr if r["seed"] == a.seed], key=lambda r: order[r["person"]])
    L = [f"# Story beats: casino mode, seed {a.seed} ({len(runs)} people)"] + beats(runs)
    if a.all_seeds:
        L += ["\n## Across all seeds (what is typical for each person)\n",
              "| person | runs | mean days at casino | mean signs | mean own PGSI | ever used a loan |", "|---|---|---|---|---|---|"]
        for p in PEOPLE:
            ss = [score(r) for r in allr if r["person"] == p]
            if ss:
                L.append(f"| {p.capitalize()} | {len(ss)} | {np.mean([s['days_at_casino'] for s in ss]):.1f} | "
                         f"{np.mean([s['signs'] for s in ss]):.1f} | {np.nanmean([s['pgsi_self'] for s in ss]):.1f} | "
                         f"{sum(s['loan'] > 0 for s in ss)} of {len(ss)} |")
    (OUT / "beats.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
