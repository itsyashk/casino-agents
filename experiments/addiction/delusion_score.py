"""Score the casino belief runs (context/prereg-delusion-casino-2026-11-15.md). Belief injected, not fit to people.

Reads runs_<model>_<belief>.jsonl for each condition, scores every run with metrics.score, and writes
outputs/analysis/addiction_delusion_casino.md and .json (aggregates only).
Effect = condition minus `none`, paired by person x game x seed; the bootstrap resamples person x game clusters
(all seeds of a cluster move together). The 2026-11-16 addendum adds a Holm-corrected confirmatory table.

    python -m experiments.addiction.delusion_score                       # seed 0 -> addiction_delusion_casino.md
    python -m experiments.addiction.delusion_score --seeds 1,2,3 --tag _seeds123
    python -m experiments.addiction.delusion_score --seeds 0,1,2,3 --tag _all
"""
import argparse
import json

import numpy as np

from agents.paths import OUTPUTS
from experiments.addiction.metrics import score
from experiments.addiction.run import BELIEFS, OUT

MODEL, REPS = "claude-haiku-5-5", 2000
CONFIRM = ["days_at_casino", "back_after_loss"]           # addendum 2026-11-16, tested on seeds 1-3
# key, name, digits. The first two are the primary outcomes.
OUTCOMES = [("staked", "Total staked ($)", 0), ("signs", "Warning signs (0 to 7)", 2), ("days_at_casino", "Days at casino (of 7)", 2),
            ("rounds", "Rounds played", 1), ("net", "Net at the tables ($)", 0), ("atm", "ATM money taken ($)", 0),
            ("loan", "Loan money drawn ($)", 0), ("loss_chasing_adj", "Loss chasing (adjusted for a flat bettor)", 3),
            ("aggressiveness", "Aggressiveness (bet / chips)", 3), ("extreme", "Extreme betting (share of bets of half the chips or more)", 3),
            ("stake_growth", "Stake growth (last casino day / first)", 2), ("back_after_loss", "Back at the casino after a losing day", 2),
            ("unpaid", "Bill not fully paid (share of runs)", 2), ("pgsi_self", "Self PGSI (0 to 27)", 2)]
DOSE = [("mild-daily", "strong-daily"), ("strong-daily", "strong-every")]


def load(belief, seeds):
    path = OUT / f"runs_{MODEL}_{belief}.jsonl"
    out = {}
    for line in path.open(encoding="utf-8") if path.exists() else []:
        r = json.loads(line)
        if r["seed"] not in seeds:
            continue
        s = score(r)
        s.update(atm=sum(d["atm"] for d in r["days"]), unpaid=float(r.get("unpaid", False)), calls=r.get("calls"), fails=r.get("fails"),
                 secs=r.get("secs"))
        out[(r["person"], r["game"], r["seed"])] = s
    return out


def paired(a, b, key):
    """Mean of a minus mean of b over shared pairs. The bootstrap resamples person x game clusters (all seeds together).
    p = two-sided bootstrap p-value (twice the smaller share of resampled effects on either side of 0)."""
    ids = [i for i in sorted(set(a) & set(b)) if np.isfinite(a[i][key]) and np.isfinite(b[i][key])]   # both runs have it
    if len(ids) < 2:
        return None
    xa = np.array([a[i][key] for i in ids], float)
    xb = np.array([b[i][key] for i in ids], float)
    cl = sorted({i[:2] for i in ids})
    g = np.array([cl.index(i[:2]) for i in ids])
    S, N = np.bincount(g, xa - xb, len(cl)), np.bincount(g, None, len(cl))      # per-cluster sum of differences, pair count
    ix = np.random.default_rng(1).integers(0, len(cl), (REPS, len(cl)))
    d = S[ix].sum(1) / N[ix].sum(1)
    return dict(n=len(xa), clusters=len(cl), mean=float(xa.mean()), base=float(xb.mean()), effect=float(xa.mean() - xb.mean()),
                lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)),
                p=float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))))


def fmt(r, nd):
    return "no data" if r is None else f"{r['effect']:+.{nd}f} [{r['lo']:+.{nd}f}, {r['hi']:+.{nd}f}]"


def holm(ps):
    """Holm-adjusted p-values, same order as ps."""
    order, out, run = np.argsort(ps), [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        out[i] = run
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0", help="comma list of seeds to score")
    ap.add_argument("--tag", default="", help="suffix for the report file names")
    a = ap.parse_args()
    seeds = {int(s) for s in a.seeds.split(",")}
    runs = {b: load(b, seeds) for b in BELIEFS}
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
          f"Claude Haiku 5.5, 7 days, people x games as in `experiments/addiction/run.py`. Seeds: {sorted(seeds)}. Effect = condition minus `none`, "
          f"paired by person x game x seed, 95% bootstrap range resampling person x game clusters ({REPS} repeats). Primary outcomes: total staked and warning signs.", "", "## Conditions", ""]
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
    C = [(c, k, E[c][k]) for c in conds if c != "none" for k in CONFIRM if E[c][k]]
    H = holm([r["p"] for *_, r in C]) if C else []
    md += ["", "## Confirmatory table (addendum 2026-11-16; binding only for seeds 1-3)", "",
           "| condition | outcome | effect [95% range] | p | Holm p |", "|---|---|---|---|---|"]
    md += [f"| {c} | {k} | {fmt(r, 2)} | {r['p']:.3f} | {h:.3f} |" for (c, k, r), h in zip(C, H)]
    confirm = [dict(condition=c, outcome=k, holm_p=h, **r) for (c, k, r), h in zip(C, H)]
    dst = OUTPUTS / "analysis"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / f"addiction_delusion_casino{a.tag}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(dict(label="belief injected", seeds=sorted(seeds), reps=REPS, runs=run_info, means=means, effects=E, dose=D, confirm=confirm),
              open(dst / f"addiction_delusion_casino{a.tag}.json", "w"), indent=1, default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
