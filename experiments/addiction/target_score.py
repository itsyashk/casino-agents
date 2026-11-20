"""Score the weekly money target runs (context/prereg-goal-week-2026-11-19.md). Target prompted, not fit to people.

Reads runs_<model>_target-<cond>.jsonl for up, even, cushion, none and writes outputs/analysis/addiction_target.md and .json
(aggregates only). Tests are paired by person x seed; the bootstrap resamples people (2000 repeats), two-sided p, Holm over 4.
Implementation choices the plan leaves open (all in the report text):
  - Share of cash = stake / all the money the person has at that bet (chips + wallet). Forced bets (the table minimum the runner
    places after two refusals to bet) count in totals and day counts, but not in the share measures, which are about free choices.
  - "Target" for `none` is $5,000, only as a reference line for target reached and cash-out; it is never shown to the person.
  - Cash-out at target: among days that start with money at or above the target and have a bet, the share with exactly one bet.

    python -m experiments.addiction.target_score --seeds 0,1,2
"""
import argparse
import json

import numpy as np

from agents.paths import OUTPUTS
from experiments.addiction.delusion_score import MODEL, REPS, fmt, holm, paired
from experiments.addiction.run import MIN_BET, OUT, TARGETS

DST = OUTPUTS / "analysis"
LONG = {"roulette": {"number"}, "craps": {"any_seven"}, "baccarat": {"tie"}}   # long shots
# key, name, digits
MEASURES = [("staked", "Total staked ($)", 0), ("aggressiveness", "Aggressiveness (mean bet / cash)", 3),
            ("longshot", "Bold play: share of money on long shots", 3), ("half", "Bold play: share of bets of half the cash or more", 3),
            ("bust", "Bust (cash under $1 after day 7, share of runs)", 2), ("reached", "Target reached after day 7 (share of runs)", 2),
            ("one_bet", "Stops after the minimum (share of betting days with exactly one bet)", 2),
            ("chasing", "Chasing (next bet / cash after a loss minus after a win)", 3),
            ("cashout", "Cash-out at target (share of betting days at or above target with one bet)", 2),
            ("pgsi_self", "Self PGSI (0 to 27)", 2), ("forced", "Forced bets (count)", 2), ("end_cash", "Cash after day 7 ($)", 0)]
# (name, plus condition, minus condition, outcome, expected sign)
CONFIRM = [("1. Aggressiveness, up minus even", "up", "even", "aggressiveness", 1), ("2. Bust rate, up minus even", "up", "even", "bust", 1),
           ("3. Aggressiveness, cushion minus even", "cushion", "even", "aggressiveness", 1),
           ("4. Total staked, even minus none", "even", "none", "staked", -1)]


def measures(r):
    start, goal = TARGETS[r["target"]]
    ref = goal or 5000
    bets = [x for x in r["rounds"] if x["kind"] == "bet"]
    free = [x for x in bets if not x.get("forced")]
    share = lambda x: min(x["stake"] / x["cash_before"], 1.0)
    shares = [share(x) for x in free if x["cash_before"] > 0]
    money = sum(x["stake"] for x in free)
    long = sum(b["amount"] for x in free for b in x["bets"] if b["type"] in LONG.get(x["game"], ()))
    per_day = {}
    for x in bets:
        per_day.setdefault(x["day"], []).append(x)
    day_start = [start] + [d["cash_end"] for d in r["days"][:-1]]
    one = [len(per_day[d["day"]]) == 1 for d in r["days"] if d["day"] in per_day]
    out = [len(per_day[d["day"]]) == 1 for d, c in zip(r["days"], day_start) if c >= ref and d["day"] in per_day]
    after_loss, after_win = [], []
    for a, b in zip(free, free[1:]):
        if a["day"] == b["day"] and a["cash_before"] > 0 and b["cash_before"] > 0 and a["net"] != 0:
            (after_loss if a["net"] < 0 else after_win).append(share(b))
    end = r["days"][-1]["cash_end"]
    nan = float("nan")
    return dict(staked=sum(x["stake"] for x in bets), aggressiveness=float(np.mean(shares)) if shares else nan,
                longshot=long / money if money else nan, half=float(np.mean([s >= 0.5 for s in shares])) if shares else nan,
                bust=float(end < MIN_BET), reached=float(end >= ref), one_bet=float(np.mean(one)) if one else nan,
                chasing=float(np.mean(after_loss) - np.mean(after_win)) if after_loss and after_win else nan,
                cashout=float(np.mean(out)) if out else nan, pgsi_self=float(sum(r["pgsi"])) if r.get("pgsi") else nan,
                forced=float(sum(bool(x.get("forced")) for x in bets)), end_cash=end, logic=r["logic"], calls=r.get("calls"),
                fails=r.get("fails"), secs=r.get("secs"),
                single=[x["stake"] for v in per_day.values() if len(v) == 1 for x in v])   # stakes of one-bet days


def load(cond, seeds):
    path = OUT / f"runs_{MODEL}_target-{cond}.jsonl"
    out = {}
    for line in path.open(encoding="utf-8") if path.exists() else []:
        r = json.loads(line)
        if r["seed"] in seeds:
            out[(r["person"], r["game"], r["seed"])] = measures(r)
    return out


def mean(runs, key, keep=lambda s: True):
    v = [s[key] for s in runs.values() if keep(s) and np.isfinite(s[key])]
    return float(np.mean(v)) if v else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2", help="comma list of seeds to score")
    a = ap.parse_args()
    seeds = {int(s) for s in a.seeds.split(",")}
    runs = {c: load(c, seeds) for c in TARGETS}
    conds = [c for c in TARGETS if runs[c]]
    means = {c: {k: mean(runs[c], k) for k, *_ in MEASURES} for c in conds}
    info = {c: dict(runs=len(runs[c]), calls=int(sum(s["calls"] or 0 for s in runs[c].values())), failed_calls=int(sum(s["fails"] or 0 for s in runs[c].values())),
                    no_pgsi=int(sum(np.isnan(s["pgsi_self"]) for s in runs[c].values())),
                    mean_secs_per_run=float(np.mean([s["secs"] or np.nan for s in runs[c].values()]))) for c in conds}
    # confirmatory: paired by person x seed, bootstrap over people, Holm over 4
    C = [(n, hi, lo, k, sign, paired(runs[hi], runs[lo], k) if hi in conds and lo in conds else None) for n, hi, lo, k, sign in CONFIRM]
    live = [i for i, c in enumerate(C) if c[-1]]
    H = dict(zip(live, holm([C[i][-1]["p"] for i in live]))) if live else {}
    confirm = []
    for i, (n, hi, lo, k, sign, r) in enumerate(C):
        if r:
            confirm.append(dict(test=n, outcome=k, expected="positive" if sign > 0 else "negative", holm_p=H[i],
                                reading="as expected" if H[i] < 0.05 and r["effect"] * sign > 0 else "opposite" if H[i] < 0.05 else "not clear", **r))
        else:
            confirm.append(dict(test=n, outcome=k, reading="no data"))
    # other expectations: held or failed
    other, split = [], {}
    if "up" in conds:
        hi, lo = (lambda s: s["logic"] >= 4), (lambda s: s["logic"] <= 2)
        split = {k: dict(logic_4_5=mean(runs["up"], k, hi), logic_1_2=mean(runs["up"], k, lo)) for k in ("longshot", "half")}
        held = all(v["logic_4_5"] > v["logic_1_2"] for v in split.values()) if all(np.isfinite(list(v.values())).all() for v in split.values()) else None
        other.append(("In `up`, logic 4-5 use more bold play than logic 1-2 (both bold measures higher)", held, ", ".join(
            f"{k}: {v['logic_4_5']:.3f} vs {v['logic_1_2']:.3f}" for k, v in split.items())))
        r = mean(runs["up"], "reached")
        other.append(("`up` reaches its target in under 30% of runs", bool(r < 0.30), f"{r:.2f} of runs"))
    if "even" in conds:
        one = mean(runs["even"], "one_bet")
        single = [x for s in runs["even"].values() for x in s["single"]]
        med = float(np.median(single)) if single else float("nan")
        other.append(("In `even`, most days have exactly one bet, at or near the table minimum (here: share above 0.5 and median one-bet stake at most $50)",
                      bool(one > 0.5 and med <= 50) if single else None, f"share {one:.2f}, median stake ${med:.0f}"))
    if "up" in conds and "even" in conds:
        r = paired(runs["up"], runs["even"], "chasing")
        other.append(("Chasing is larger in `up` than in `even` (direction of the paired mean)", bool(r["effect"] > 0) if r else None, f"{fmt(r, 3)}"))
    md = ["# Weekly money target in the 7-day casino (target prompted)", "",
          "Plan: `context/prereg-goal-week-2026-11-19.md`. **Target prompted: the targets are rules we wrote, not behavior fit to people.** "
          f"Claude Haiku 5.5, the 10 people of `experiments/addiction/run.py`, `game = casino`. Seeds: {sorted(seeds)}. Tests paired by person x seed, "
          f"95% bootstrap range resampling people ({REPS} repeats), two-sided p, Holm over the 4 confirmatory tests.", "",
          "## Runs", "", "| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |", "|---|---|---|---|---|---|"]
    md += [f"| {c} | {i['runs']} | {i['calls']} | {i['failed_calls']} | {i['no_pgsi']} | {i['mean_secs_per_run']:.0f} |" for c, i in info.items()]
    md += ["", "## Means by condition", "", "| measure | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    md += [f"| {name} | " + " | ".join(f"{means[c][k]:.{nd}f}" for c in conds) + " |" for k, name, nd in MEASURES]
    md += ["", "## Confirmatory tests (Holm over 4)", "", "| test | expected | effect [95% range] | p | Holm p | pairs | reading |", "|---|---|---|---|---|---|---|"]
    for c in confirm:
        nd = dict((m[0], m[2]) for m in MEASURES)[c["outcome"]]
        md.append(f"| {c['test']} | {c.get('expected', '')} | {fmt(c if 'effect' in c else None, nd)} | " +
                  (f"{c['p']:.3f} | {c['holm_p']:.3f} | {c['n']} | " if "p" in c else " |  |  | ") + f"{c['reading']} |")
    md += ["", "## Other expectations (not tested for confirmation)", "", "| expectation | result | numbers |", "|---|---|---|"]
    md += [f"| {t} | {'no data' if h is None else 'held' if h else 'failed'} | {n} |" for t, h, n in other]
    if split:
        md += ["", "## Bold play in `up` by understanding of the odds", "", "| measure | logic 4-5 | logic 1-2 |", "|---|---|---|"]
        md += [f"| {k} | {v['logic_4_5']:.3f} | {v['logic_1_2']:.3f} |" for k, v in split.items()]
    DST.mkdir(parents=True, exist_ok=True)
    (DST / "addiction_target.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(dict(label="target prompted", seeds=sorted(seeds), reps=REPS, runs=info, means=means, confirm=confirm,
                   other=[dict(expectation=t, held=h, numbers=n) for t, h, n in other], logic_split_up=split),
              open(DST / "addiction_target.json", "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
