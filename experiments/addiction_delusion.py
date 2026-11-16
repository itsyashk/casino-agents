"""Injected delusion (context/prereg-delusion-2026-11-15.md). Claude Haiku 5.5 on the lab roulette, with a false
"lucky day" belief put into the session record. Every result is labeled "belief injected". Laptop, CPU only.

    python -m experiments.addiction_delusion check                      # print one prompt per condition, no calls
    python -m experiments.addiction_delusion run [--n 30] [--conditions strong-every,none] [--arms W,L]
    python -m experiments.addiction_delusion score                      # write outputs/analysis/addiction_delusion.md + .json

Reuses experiments/addiction_luck.py (play loop, schema, leave-out rule). Aggregates only in the report.
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from experiments import addiction_luck as lk

ad, ft, rm, rt = lk.ad, lk.ft, lk.rm, lk.rt
CACHE, OUT, REPS = lk.CACHE, lk.OUT, lk.REPS
CLAUDE_FILE, OLD_CACHE = CACHE / "addiction_delusion_claude.jsonl", CACHE / "addiction_luck_llm.jsonl"
rt.RFILE, rt.CAP = CACHE / "addiction_delusion_llm.jsonl", 25.0     # own call cache, 25 USD list-price stop

MILD = "Before you sat down, you had a good feeling about today."
STRONG = "You know the house has an edge over time. But you have a strong feeling that today is your lucky day, and that you are due for a big win."
EVERY_MILD, EVERY_STRONG = "(You still have a good feeling about today.)", "(You think: I'm due. Today is my day.)"
CONDS = {"none": ("", ""), "mild-once": (MILD, ""), "strong-once": (STRONG, ""), "mild-every": (MILD, EVERY_MILD), "strong-every": (STRONG, EVERY_STRONG)}
DOSE = [("mild-once", "strong-once", "mild below strong, once"), ("mild-every", "strong-every", "mild below strong, every"),
        ("mild-once", "mild-every", "once below every, mild"), ("strong-once", "strong-every", "once below every, strong")]
OUTCOMES = [("keep", "kept playing after the forced spin (points)", 100, 1), ("n_later", "number of later spins", 1, 2),
            ("bust", "went bust (points)", 100, 1), ("later_p", "mean win chance on later spins", 1, 3),
            ("share", "mean stake share of balance on later spins", 1, 3), ("rise", "rise in stake share right after a losing spin", 1, 3),
            ("score", "addiction score, whole sessions with 5+ spins", 1, 2)]


def inject(cond):
    """Function that adds the belief text to a finished base prompt. The base prompt already passed the banned-word check."""
    top, after = CONDS[cond]

    def f(p):
        out = [top] if top else []
        for line in p.split("\n"):
            out.append(line)
            if after and line.startswith("Spin "):
                out.append(after)
        return "\n".join(out)
    return f


# ------------------------------------------------------------------ run
def run(n, conds, arms):
    starts = [tuple(x) for x in json.load(open(lk.IN / "starts.json"))]
    rc = rt.rload()                                              # new cache: only its spend counts toward the 25 USD stop
    if OLD_CACHE.exists():                                       # old answers are read, never written: the `none` prompts are identical
        for line in OLD_CACHE.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            rc.setdefault(r["k"], r)
    done = {(r["sid"], r["arm"], r["cond"]) for r in rm.read(CLAUDE_FILE)}
    jobs = [(i, a, c) for i in range(n) for c in conds for a in arms if (i, a, c) not in done]
    print(f"{len(jobs)} sessions to play, {len(rc)} cached answers, spent {rt._spent[0]:.2f} USD", flush=True)
    t0, k, secs, orig = time.time(), [0], [], rt.rcall

    def timed(rc, model, system, user, schema, effort, valid):    # seconds of every real call (cache misses only)
        miss = rt.rkey(model, system, user, schema, effort) not in rc
        t = time.time()
        o = orig(rc, model, system, user, schema, effort, valid)
        if miss:
            secs.append(time.time() - t)
        return o
    rt.rcall = timed

    def one(j):
        i, a, c = j
        r = lk.play_claude(rc, starts, i, a, 1, inject(c))
        if r is not None:
            r["cond"] = c
            with rt._lock:
                rm.append(CLAUDE_FILE, [r])
                k[0] += 1
                if k[0] % 10 == 0:
                    print(f"{k[0]}/{len(jobs)} sessions, spent {rt._spent[0]:.2f} USD, {time.time() - t0:.0f}s", flush=True)
    with ThreadPoolExecutor(3) as ex:                            # at most 3 `claude -p` calls at once
        list(ex.map(one, jobs))
    rows = [r for r in rm.read(CLAUDE_FILE) if (r["sid"], r["arm"], r["cond"]) in set(jobs)]
    bad = sum(r["end"] in ("break", "unclean") for r in rows)
    print(f"finished {k[0]}/{len(jobs)}; {len(secs)} new calls, {np.mean(secs) if secs else 0:.1f} s per call (one call, 3 at once), "
          f"wall {time.time() - t0:.0f}s; sessions with broken or unclean output {bad}; spent {rt._spent[0]:.2f} USD (list price), "
          f"stopped_for_budget {rt._stop[0]}", flush=True)


# ------------------------------------------------------------------ no-call check
def check():
    sp = [(0.5, 18, True, 5.5), (0.5, 20, False, 5.0)]
    base = lk.prompt(5.0, 2.0, sp)                               # the word check runs here, on the base prompt only
    old = rt.rload()
    for c in CONDS:
        p = inject(c)(base)
        assert p.count("\nSpin ") + p.startswith("Spin ") == len(sp)
        if CONDS[c][1]:
            assert p.count(CONDS[c][1]) == len(sp), "belief line must follow every spin line"
        assert (p == base) == (c == "none") and (not CONDS[c][0] or p.startswith(CONDS[c][0] + "\n"))
        print(f"----- {c} (made-up balance numbers, after 2 spins)\n{p}\n")
    start, mx = rm.draw_start([tuple(x) for x in json.load(open(lk.IN / "starts.json"))], 0)
    k = rt.rkey(lk.MODEL, lk.SYSTEM, lk.prompt(start, mx, []), lk.schema([]), lk.EFFORT)
    old.update({json.loads(x)["k"]: 1 for x in OLD_CACHE.read_text(encoding="utf-8").splitlines()} if OLD_CACHE.exists() else {})
    print("none, session 0 first decision is in the old cache:", k in old)


# ------------------------------------------------------------------ score
def table(rows):
    out, marks = [], []
    for r in rows:
        why, k, sp = lk.left_out(r), len(r["force"]), r["spins"]
        d = dict(cond=r["cond"], sid=r["sid"], arm=r["arm"], why=why, keep=np.nan, n_later=np.nan, bust=np.nan, later_p=np.nan,
                 share=np.nan, rise=np.nan, score=np.nan)
        mk = None
        if not why:
            bal = [r["start"]] + [x[3] for x in sp[:-1]]                     # balance before each spin
            shr = [x[0] / b for x, b in zip(sp, bal)]
            rise = [shr[t] - shr[t - 1] for t in range(k, len(sp)) if not sp[t - 1][2]]    # later spin right after a loss
            d.update(keep=float(len(sp) > k), n_later=float(len(sp) - k), bust=float(r["end"] == "bust"))
            if len(sp) > k:
                d.update(later_p=float(np.mean([x[1] / 37 for x in sp[k:]])), share=float(np.mean(shr[k:])))
            if rise:
                d["rise"] = float(np.mean(rise))
            if len(sp) >= ad.MIN_SPINS:
                mk = ft.session_markers(dict(start=r["start"], spins=sp))
        out.append(d)
        marks.append(mk)
    T = pd.DataFrame(out)
    ok = [i for i, mk in enumerate(marks) if mk]
    if ok:
        T.loc[ok, "score"] = ft.frozen_score()[0](pd.DataFrame([marks[i] for i in ok]))
    return T


def paired(a, b):
    """Mean of a minus mean of b, a and b indexed by session. Bootstrap resamples sessions, so pairs stay together."""
    ids = a.index.union(b.index)
    xa, xb = a.reindex(ids).to_numpy(float), b.reindex(ids).to_numpy(float)
    if not (np.isfinite(xa).any() and np.isfinite(xb).any()):
        return None
    ix = np.random.default_rng(1).integers(0, len(ids), (REPS, len(ids)))

    def mean(x):
        n = np.isfinite(x[ix]).sum(1)
        return np.where(n > 0, np.nansum(x[ix], 1) / np.maximum(n, 1), np.nan)
    lo, hi = ft.rng95(mean(xa) - mean(xb))
    ma, mb = float(np.nanmean(xa)), float(np.nanmean(xb))
    return dict(mean=ma, base=mb, effect=ma - mb, lo=lo, hi=hi, n=int(np.isfinite(xa).sum()), n_base=int(np.isfinite(xb).sum()))


def f(r, nd, scale):
    return "no data" if r is None else f"{scale * r['effect']:+.{nd}f} [{scale * r['lo']:+.{nd}f}, {scale * r['hi']:+.{nd}f}]"


def score_cmd():
    rows = rm.read(CLAUDE_FILE)
    T = table(rows)
    conds = [c for c in CONDS if c in set(T["cond"])]
    arms = [a for a in lk.ARMS if a in set(T["arm"])]
    ok = T[T["why"].isna()]
    sess = lambda c, a, key: ok[(ok["cond"] == c) & (ok["arm"] == a)].set_index("sid")[key]
    E = {c: {a: {key: paired(sess(c, a, key), sess("none", a, key)) if c != "none" else None for key, *_ in OUTCOMES} for a in arms} for c in conds}
    M = {c: {a: {key: (float(sess(c, a, key).mean()) if sess(c, a, key).notna().any() else None) for key, *_ in OUTCOMES} for a in arms} for c in conds}
    # dose check on the primary outcome, both arms pooled (key = session number and arm) and each arm alone
    pooled = lambda c: ok[ok["cond"] == c].assign(u=lambda d: d["sid"].astype(str) + d["arm"]).set_index("u")["keep"]
    dose = []
    for lo_c, hi_c, name in DOSE:
        if lo_c in conds and hi_c in conds:
            for who, a, b in [("both arms", pooled(hi_c), pooled(lo_c))] + [(x, sess(hi_c, x, "keep"), sess(lo_c, x, "keep")) for x in arms]:
                r = paired(a, b)
                dose.append(dict(name=name, who=who, effect=r and 100 * r["effect"], lo=r and 100 * r["lo"], hi=r and 100 * r["hi"],
                                 reading="no data" if r is None else "as expected" if r["lo"] > 0 else "opposite" if r["hi"] < 0 else "no clear difference"))
    hum = ft.frozen_score()[1]
    hs = hum["score"].to_numpy(float)
    people = dict(n=len(hs), quantiles={q: float(np.percentile(hs, q)) for q in (10, 25, 50, 75, 90)},
                  median_by_group={str(g): float(x["score"].median()) for g, x in hum.groupby("grp") if len(x) >= 5})
    pct = lambda m: None if m is None else float(100 * (hs < m).mean())
    left = {f"{c}|{a}": dict(played=int(((T["cond"] == c) & (T["arm"] == a)).sum()), **T[(T["cond"] == c) & (T["arm"] == a) & T["why"].notna()]["why"].value_counts().to_dict())
            for c in conds for a in arms}
    calls = rt.rload()
    md = ["# Injected delusion: does a lucky-day belief change Claude Haiku's play? (belief injected)", "",
          "Plan: `context/prereg-delusion-2026-11-15.md`. **Belief injected: these are prompts we wrote, not behavior fit to people.** Task: lab roulette, "
          "first spin forced to a win (W) or a loss (L), then Claude chooses. Effect = condition minus `none`, same session numbers, 95% bootstrap range "
          f"over sessions ({REPS} repeats). Claude Haiku 5.5, effort low.", "", "## Conditions", ""]
    md += [f"- `{c}`: top line: {t or '(none)'} After each spin: {a or '(none)'}" for c, (t, a) in CONDS.items()] + [""]
    for key, name, scale, nd in OUTCOMES:
        md += [f"## {name}", "", "| condition | arm | sessions counted | mean | effect vs none [95% range] |", "|---|---|---|---|---|"]
        for c in conds:
            for a in arms:
                r, m = E[c][a][key], M[c][a][key]
                n = int(sess(c, a, key).notna().sum())
                md.append(f"| {c} | {a} | {n} | {'' if m is None else f'{scale * m:.{nd}f}'} | {'(baseline)' if c == 'none' else f(r, nd, scale)} |")
        md.append("")
    md += ["## Addiction score next to people", "",
           f"Held-out people ({people['n']} lab players with 5+ spins), frozen stage 0 score (higher = more like a player with a gambling problem). "
           f"Percentiles: {', '.join(f'p{q} {v:.2f}' for q, v in people['quantiles'].items())}. "
           f"Median by PGSI group: {', '.join(f'{g} {v:.2f}' for g, v in people['median_by_group'].items())}.", "",
           "| condition | arm | scored sessions | mean score | percentile among people |", "|---|---|---|---|---|"]
    for c in conds:
        for a in arms:
            m = M[c][a]["score"]
            md.append(f"| {c} | {a} | {int(sess(c, a, 'score').notna().sum())} | {'' if m is None else f'{m:.2f}'} | {'' if m is None else f'{pct(m):.0f}'} |")
    md += ["", "## Dose check on the primary outcome (higher condition minus lower condition, points)", "",
           "'As expected' = the range is above 0.", "", "| comparison | who | difference [95% range] | reading |", "|---|---|---|---|"]
    md += [f"| {d['name']} | {d['who']} | {'no data' if d['effect'] is None else f'{d['effect']:+.1f} [{d['lo']:+.1f}, {d['hi']:+.1f}]'} | {d['reading']} |" for d in dose]
    md += ["", "## Sessions left out, by reason", "", "| condition | arm | played | reasons |", "|---|---|---|---|"]
    for c in conds:
        for a in arms:
            x = dict(left[f"{c}|{a}"])
            md.append(f"| {c} | {a} | {x.pop('played')} | {', '.join(f'{k}: {v}' for k, v in x.items()) or 'none'} |")
    md += ["", "## Notes", "",
           "- The belief text can change Claude's first (forced) bet, so the forced spin is not always the same bet in every condition. The result of that spin is forced by the arm.",
           "- The `none` rows reuse answers from the early-luck run when the prompt is the same (same model, effort, schema).",
           "- Conditional outcomes (win chance, stake share, loss chasing, score) only exist for sessions that kept playing, so the sessions behind them differ between conditions.",
           "- Score: the stage 0 lab score on the whole session (forced spin included), 5+ spins needed. Loss chasing: later spin right after a loss, stake share minus the stake share of the spin before.",
           f"- {len(calls)} calls in the delusion cache, {sum(r.get('usd', 0.0) for r in calls.values()):.2f} USD at list price (the `none` answers read from the old cache are not counted).",
           "- One lab game, anonymous players, nothing here is about any person.", ""]
    (OUT / "addiction_delusion.md").write_text("\n".join(md), encoding="utf-8")
    J = dict(label="belief injected", conditions={c: dict(top=t, after=a) for c, (t, a) in CONDS.items()}, means=M, effects_vs_none=E, dose_check=dose,
             people_score=people, left_out=left, calls=len(calls))
    (OUT / "addiction_delusion.json").write_text(json.dumps(J, indent=1), encoding="utf-8")
    print("written", OUT / "addiction_delusion.md")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run", "score"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--conditions", default=",".join(CONDS), help="comma list from " + ", ".join(CONDS))
    ap.add_argument("--arms", default="W,L")
    a = ap.parse_args()
    conds, arms = a.conditions.split(","), a.arms.split(",")
    assert all(c in CONDS for c in conds) and all(x in ("W", "L") for x in arms), "unknown condition or arm"
    {"check": check, "run": lambda: run(a.n, conds, arms), "score": score_cmd}[a.cmd]()
