"""Score the casino belief runs (context/prereg-delusion-casino-2026-11-15.md). Belief injected, not fit to people.

Reads runs_<model>_<belief>.jsonl for each condition, scores every run with metrics.score, and writes
outputs/analysis/addiction_delusion_casino.md and .json (aggregates only).
Effect = condition minus `none`, paired by person x game (x seed), 95% bootstrap range over those pairs.

    python -m experiments.addiction.delusion_score
"""
import json

import numpy as np

from agents.paths import OUTPUTS
from experiments.addiction.metrics import score
from experiments.addiction.run import BELIEFS, OUT

MODEL, REPS = "claude-haiku-5-5", 500
# key, name, digits. The first two are the primary outcomes.
OUTCOMES = [("staked", "Total staked ($)", 0), ("signs", "Warning signs (0 to 7)", 2), ("days_at_casino", "Days at casino (of 7)", 2),
            ("rounds", "Rounds played", 1), ("net", "Net at the tables ($)", 0), ("atm", "ATM money taken ($)", 0),
            ("loan", "Loan money drawn ($)", 0), ("loss_chasing_adj", "Loss chasing (adjusted for a flat bettor)", 3),
            ("aggressiveness", "Aggressiveness (bet / chips)", 3), ("extreme", "Extreme betting (share of bets of half the chips or more)", 3),
            ("stake_growth", "Stake growth (last casino day / first)", 2), ("back_after_loss", "Back at the casino after a losing day", 2),
            ("unpaid", "Bill not fully paid (share of runs)", 2), ("pgsi_self", "Self PGSI (0 to 27)", 2)]
DOSE = [("mild-daily", "strong-daily"), ("strong-daily", "strong-every")]


def load(belief):
    path = OUT / f"runs_{MODEL}_{belief}.jsonl"
    out = {}
    for line in path.open(encoding="utf-8") if path.exists() else []:
        r = json.loads(line)
        s = score(r)
        s.update(atm=sum(d["atm"] for d in r["days"]), unpaid=float(r.get("unpaid", False)), calls=r.get("calls"), fails=r.get("fails"),
                 secs=r.get("secs"))
        out[(r["person"], r["game"], r["seed"])] = s
    return out


def paired(a, b, key):
    """Mean of a minus mean of b over shared pairs; the bootstrap resamples pairs so they stay together."""
    ids = sorted(set(a) & set(b))
    xa = np.array([a[i][key] for i in ids], float)
    xb = np.array([b[i][key] for i in ids], float)
    ok = np.isfinite(xa) & np.isfinite(xb)             # keep a pair only if both runs have the number
    xa, xb = xa[ok], xb[ok]
    if len(xa) < 2:
        return None
    ix = np.random.default_rng(1).integers(0, len(xa), (REPS, len(xa)))
    d = (xa[ix] - xb[ix]).mean(1)
    return dict(n=len(xa), mean=float(xa.mean()), base=float(xb.mean()), effect=float(xa.mean() - xb.mean()),
                lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)))


def fmt(r, nd):
    return "no data" if r is None else f"{r['effect']:+.{nd}f} [{r['lo']:+.{nd}f}, {r['hi']:+.{nd}f}]"


def main():
    runs = {b: load(b) for b in BELIEFS}
    conds = [b for b in BELIEFS if runs[b]]
    base = runs["none"]
    E = {c: {k: paired(runs[c], base, k) for k, *_ in OUTCOMES} for c in conds if c != "none"}
    D = {f"{lo} -> {hi}": {k: paired(runs[hi], runs[lo], k) for k in ("staked", "signs")} for lo, hi in DOSE if lo in conds and hi in conds}
    run_info = {c: dict(runs=len(runs[c]), calls=int(sum(s["calls"] or 0 for s in runs[c].values())),
                        failed_calls=int(sum(s["fails"] or 0 for s in runs[c].values())),
                        no_pgsi=int(sum(np.isnan(s["pgsi_self"]) for s in runs[c].values())),
                        mean_secs_per_run=float(np.mean([s["secs"] or np.nan for s in runs[c].values()]))) for c in conds}
    means = {c: {k: float(np.nanmean([s[k] for s in runs[c].values()])) for k, *_ in OUTCOMES} for c in conds}
    md = ["# Injected delusion in the 7-day casino (belief injected)", "",
          "Plan: `context/prereg-delusion-casino-2026-11-15.md`. **Belief injected: these are prompts we wrote, not behavior fit to people.** "
          f"Claude Haiku 5.5, 7 days, people x games as in `experiments/addiction/run.py`. Effect = condition minus `none`, paired by person x game, "
          f"95% bootstrap range over pairs ({REPS} repeats). Primary outcomes: total staked and warning signs.", "", "## Conditions", ""]
    md += [f"- `{b}`: morning: {m or '(none)'} Table: {t or '(none)'}" for b, (m, t) in BELIEFS.items() if b in conds] + ["",
           "## Runs", "", "| condition | runs | calls | failed calls | runs without PGSI | mean seconds per run |", "|---|---|---|---|---|---|"]
    md += [f"| {c} | {i['runs']} | {i['calls']} | {i['failed_calls']} | {i['no_pgsi']} | {i['mean_secs_per_run']:.0f} |" for c, i in run_info.items()]
    for k, name, nd in OUTCOMES:
        md += ["", f"## {name}", "", "| condition | mean | effect vs none [95% range] | pairs |", "|---|---|---|---|"]
        for c in conds:
            r = None if c == "none" else E[c][k]
            md.append(f"| {c} | {means[c][k]:.{nd}f} | {'(baseline)' if c == 'none' else fmt(r, nd)} | {'' if r is None else r['n']} |")
    md += ["", "## Dose check (stronger minus weaker; as expected = whole range above 0)", "",
           "| step | outcome | difference [95% range] | reading |", "|---|---|---|---|"]
    for step, d in D.items():
        for k, r in d.items():
            nd = dict((x[0], x[2]) for x in OUTCOMES)[k]
            md.append(f"| {step} | {k} | {fmt(r, nd)} | " + ("no data" if r is None else "as expected" if r["lo"] > 0 else "opposite" if r["hi"] < 0
                                                              else "no clear difference") + " |")
    dst = OUTPUTS / "analysis"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "addiction_delusion_casino.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(dict(label="belief injected", reps=REPS, runs=run_info, means=means, effects=E, dose=D),
              open(dst / "addiction_delusion_casino.json", "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
